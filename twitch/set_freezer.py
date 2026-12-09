"""set_freezer.py - BRAIN FREEZE film: the WALK-IN MEAT FREEZER (S07 timelapse).  Low-poly, FLAT-SHADED, faceted
(engine 'mesh' items: chamfered panels, n-gon frusta, convex-hull meat sides), cold blue fluorescent light.

CONTRACT
    freezer_items(t=0.0, frost=0.0, rate=0.0, month0=0, fog=True) -> [items]   fresh list (~600-900 items):
            cached room (riveted frosted-metal wall panels, diamond-plate floor, ceiling + cold tube lights,
            meat rails with 8 swaying faceted meat sides on hooks, wire shelves with frosted boxes, the heavy
            door with a big chrome handle, a small steel blender stand) + the WALL CALENDAR (rate = pages/s
            torn off and flying toward the camera; 0 = still; month0 = first month index 0..11) + floor fog
            wisps drifting with t + FROST BUILD-UP: frost 0..1 whitens walls/meat/shelves, grows icicles on the
            rails / shelf edges / ceiling, rime spikes along the wall bases and frosts the floor.
    calendar_items(t, rate=12.0, month0=0, center=FREEZER['calendar']) -> [items]  the calendar alone (port of
            set_ss.calendar_items; same month pages via set_ss._cal_page).  Page n leaves at n/rate s.
    freezer_look(frost=0.0, center=None, radius=16, strength=None) -> look dict (cold blue; whiter with frost).
    FREEZER landmarks, CAMS: wide, medium, close, calendar.

LAYOUT (Y up, floor y 0; room x -9..9, z -12 (back) .. 7 (front, open toward the camera), ceiling y 9.5)
    Milo stands centre-back facing the camera (+Z): FREEZER['milo'] = (0, 0, -4.5), yaw 0.
    Calendar on the back wall up-left of him: FREEZER['calendar'] (-2.9, 6.1, -11.65) (page plane faces +Z).
    Blender stand (steel table, top y 2.9) to his right: FREEZER['blender_stand'] = (2.6, 2.9, -4.2) (top centre).
    Door in the back wall on the right: FREEZER['door'] (4.6, 0, -11.8), handle at FREEZER['handle'].
    Meat rails along both sides (x +-4.8, y 8.6), 4 meat sides each.  Wire shelves along the side walls,
    front halves (z -1..5); foreground crates at (-3.6, 2.4) / (3.4, 2.8).
RECIPES
    S07 timelapse: frost = clamp(t / T); items = freezer_items(t, frost=frost, rate=8) +
        toon.avatar_items('milo', dict(pos=FREEZER['milo'], yaw=0, frost=frost, ...shiver...)) + blender prop;
        {'cam': CAMS['medium'], **freezer_look(frost)}.
CAVEATS
    The front (z 7) is open (no wall) - keep cameras at z < 16 looking -Z.  Calendar pages fly +Z (toward the
    cameras); at rate 8+ about 12 pages are in the air (quads, cheap); pages fly LEFT (-X) and toward the camera, away from Milo.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m
import set_launch as SL
import toon
from set_gas import Bucket

I4 = np.eye(4)
G = SL.G
cbox_geo, frus_geo, rock_geo, _hull, sprite = SL.cbox_geo, SL.frus_geo, SL.rock_geo, SL._hull, SL.sprite

XW, Z0, Z1, CEIL = 9.0, -12.0, 7.0, 9.5
RAIL_X, RAIL_Y = 4.8, 8.6

WALL = (150, 172, 196)
WALL_D = (118, 140, 166)
STEEL = (190, 200, 212)
STEEL_D = (100, 110, 126)
FLOOR = (120, 132, 148)
MEAT = (196, 64, 66)
MEAT_D = (150, 40, 48)
FAT = (246, 226, 214)
BONE = (240, 236, 222)
CARD = (196, 150, 100)
FROST = (236, 246, 255)
FROST_D = (180, 214, 240)

_C = {}
_TEX = {}


def _rng(*k):
    return np.random.default_rng([5151] + [int(v) & 0x7fffffff for v in k])


def _mix(a, b, k):
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def _cl(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def _ss(e0, e1, x):
    u = _cl((x - e0) / (e1 - e0))
    return u * u * (3 - 2 * u)


def _tex(key, fn):
    if key not in _TEX:
        _TEX[key] = fn()
    return _TEX[key]


def _floor_tex(lv):
    def f():
        N = 256
        k = lv / 4.0
        base = _mix(FLOOR, FROST_D, k * 0.8)
        im = Image.new('RGBA', (N, N), base + (255,))
        d = ImageDraw.Draw(im)
        hi = _mix((160, 172, 186), FROST, k * 0.8)
        for j in range(8):
            for i in range(8):
                x, y = i * 32 + (16 if j % 2 else 0), j * 32
                d.polygon([(x, y + 4), (x + 10, y + 12), (x + 6, y + 16), (x - 4, y + 8)], fill=hi + (255,))
        d.rectangle((0, 0, N - 1, N - 1), outline=_mix((90, 100, 116), FROST_D, k) + (255,), width=3)
        if lv:
            r = _rng(9, lv)
            for q in range(int(18 * k)):
                x, y = r.uniform(0, N), r.uniform(0, N)
                rr = r.uniform(10, 40)
                d.ellipse((x - rr, y - rr * 0.6, x + rr, y + rr * 0.6), fill=FROST + (int(110 * k),))
        return im
    return _tex(('ffloor', lv), f)


def _sign_img(text, bg, fg, W=512, H=128):
    import set_gas
    return set_gas._text_img(('fsign', text), W, H, text, bg, fg)


# ================================================================ meat side
def _meat_geo(seed):
    key = ('fmeat', seed)
    if key in SL._GEO:
        return SL._GEO[key]
    r = _rng(seed, 1)
    pts = []
    # a long tapered lumpy side: rings along -Y (hangs from the hook at y 0)
    rings = [(-0.2, 0.32, 0.22), (-0.9, 0.78, 0.48), (-1.8, 0.95, 0.56), (-2.7, 0.88, 0.52), (-3.5, 0.62, 0.4),
             (-4.1, 0.3, 0.24)]
    for y, rx, rz in rings:
        for i in range(7):
            a = 2 * math.pi * i / 7 + r.uniform(-0.2, 0.2)
            pts.append((rx * math.cos(a) * r.uniform(0.88, 1.1), y + r.uniform(-0.12, 0.12),
                        rz * math.sin(a) * r.uniform(0.85, 1.1)))
    return _hull(key, pts)


def _meat(g, pos, seed, sway):
    M = trans(*pos) @ rot_y(seed * 37.0) @ rot_z(sway) @ rot_x(sway * 0.5)
    m = G(M, g.items)
    m.strut((0, 0.9, 0), (0, 0.0, 0), 0.05, STEEL_D, n=5)                     # hook stem
    m.mesh(frus_geo(6, 0.14, 0.14, 0.08), (0, 0.95, 0), STEEL, rot=(0, 0, 90))  # roller
    m.mesh(_meat_geo(seed), (0, -0.05, 0), MEAT)
    m.mesh(_meat_geo(seed + 50), (0, -0.25, 0.08), FAT, M=trans(0.05, -0.2, 0.1) @ scale_m(0.86, 0.9, 0.9))
    m.mesh(_meat_geo(seed), (0, 0, 0), MEAT_D, M=trans(-0.06, -0.15, 0.06) @ scale_m(0.92, 0.95, 0.95))
    m.mesh(frus_geo(6, 0.12, 0.17, 0.7), (0, -4.3, 0), BONE)                    # shank bone
    m.mesh(rock_geo(seed, 0, 0.1, (0.2, 0.16, 0.2)), (0, -4.65, 0), BONE)


# ================================================================ static room
def _static():
    if 'static' in _C:
        return _C['static']
    out = []
    g = G(items=out)
    # floor chunks (frost texture per level, swapped in freezer_items)
    # walls: vertical riveted panels
    r = _rng(3, 3)
    def panel_wall(axis, fixed, a0, a1, inward):
        n = int(round((a1 - a0) / 2.0))
        w = (a1 - a0) / n
        for i in range(n):
            c = a0 + (i + 0.5) * w
            col = _mix(WALL, WALL_D, 0.25 * (i % 2) + r.uniform(0, 0.12))
            if axis == 'z':        # back wall at z = fixed
                g.cbox((w - 0.06, CEIL, 0.3), (c, CEIL / 2, fixed), col, ch=0.08, cast=False, wall=True)
                B = Bucket(('fw', axis, fixed, i), (c, CEIL / 2, fixed))
                for y in (0.4, 3.2, 6.2, CEIL - 0.4):
                    B.cbox(I4, (w - 0.02, 0.18, 0.14), (c, y, fixed + inward * 0.18), WALL_D, ch=0.05)
                    for xx in (-w / 2 + 0.25, -w / 4, 0, w / 4, w / 2 - 0.25):
                        B.add(frus_geo(6, 0.07, 0.05, 0.08), mat_trs((c + xx, y, fixed + inward * 0.27), (0, 90, 0)),
                              STEEL)
                B.emit(out, wall=True, cast=False)
            else:                  # side wall at x = fixed
                g.cbox((0.3, CEIL, w - 0.06), (fixed, CEIL / 2, c), col, ch=0.08, cast=False, wall=True)
                B = Bucket(('fw', axis, fixed, i), (fixed, CEIL / 2, c))
                for y in (0.4, 3.2, 6.2, CEIL - 0.4):
                    B.cbox(I4, (0.14, 0.18, w - 0.02), (fixed + inward * 0.18, y, c), WALL_D, ch=0.05)
                    for zz in (-w / 2 + 0.25, 0, w / 2 - 0.25):
                        B.add(frus_geo(6, 0.07, 0.05, 0.08), mat_trs((fixed + inward * 0.27, y, c + zz), (0, 0, 90)),
                              STEEL)
                B.emit(out, wall=True, cast=False)
    panel_wall('z', Z0 - 0.15, -XW, XW, 1)
    panel_wall('x', -XW - 0.15, Z0, Z1, 1)
    panel_wall('x', XW + 0.15, Z0, Z1, -1)
    # ceiling + cold tube lights
    for zc in np.arange(Z0, Z1, 4.75):
        g.cbox((2 * XW + 0.6, 0.3, 4.7), (0, CEIL + 0.15, zc + 2.375), WALL, ch=0.05, cast=False, emit=0.2, wall=True)
    for x in (-3.0, 3.0):
        for z in (-8.0, -1.5, 4.5):
            g.cbox((0.5, 0.2, 4.0), (x, CEIL - 0.1, z), STEEL_D, ch=0.05, cast=False)
            g.mesh(frus_geo(6, 0.13, 0.13, 3.7), (x, CEIL - 0.3, z), (210, 236, 255), rot=(0, 90, 0), emit=1.0,
                   cast=False, light=True)
            g.box((0.3, 0.06, 0.3), (x, CEIL - 0.08, z - 2.0), STEEL_D)
    # meat rails
    for s in (-1, 1):
        x = s * RAIL_X
        g.cbox((0.25, 0.3, Z1 - Z0 - 1.0), (x, RAIL_Y, (Z0 + Z1) / 2 - 0.5), STEEL, ch=0.06, rail=True)
        for z in (-10.0, -5.0, 0.0, 5.0):
            g.strut((x, RAIL_Y, z), (x, CEIL, z), 0.06, STEEL_D, n=5)
    # wire shelves (front halves of the side walls) with frosted boxes
    for s in (-1, 1):
        x = s * (XW - 0.9)
        zc = 2.2
        L = 6.0
        for y in (0.4, 2.0, 3.6, 5.2):
            g.cbox((1.5, 0.08, L), (x, y, zc), STEEL, ch=0.03, shelf=True)
            for k in range(6):
                g.box((1.5, 0.03, 0.03), (x, y + 0.05, zc - L / 2 + k * L / 5), STEEL_D)
        for zz in (zc - L / 2, zc + L / 2):
            for xx in (-0.7, 0.7):
                g.strut((x + xx, 0, zz), (x + xx, 5.8, zz), 0.05, STEEL_D, n=5)
        rr = _rng(11, s)
        for y in (0.44, 2.04, 3.64):
            z = zc - L / 2 + 0.3
            while z < zc + L / 2 - 0.6:
                w = rr.uniform(0.7, 1.2)
                h = rr.uniform(0.6, 1.2)
                col = CARD if rr.random() < 0.7 else (220, 220, 226)
                g.cbox((1.2, h, w), (x, y + h / 2, z + w / 2), _mix(col, (160, 120, 80), rr.uniform(0, 0.3)),
                       ch=0.05, rot=(rr.uniform(-6, 6), 0, 0), box=True)
                z += w + 0.1
    # door (back wall, right): frame, thick insulated leaf, big handle, strip window, sign
    dx, dz = 4.6, Z0 + 0.1
    g.cbox((4.0, 7.6, 0.5), (dx, 3.8, dz), STEEL_D, ch=0.12, cast=False)
    g.cbox((3.4, 7.0, 0.45), (dx, 3.5, dz + 0.25), (206, 214, 224), ch=0.18, door=True)
    g.cbox((0.9, 1.3, 0.1), (dx - 0.6, 5.2, dz + 0.5), (40, 60, 90), ch=0.04, emit=0.2)
    for y in (1.4, 5.6):
        g.cbox((0.9, 0.5, 0.3), (dx - 1.45, y, dz + 0.55), STEEL, ch=0.08)                # hinges
    hx = dx + 1.1
    g.cbox((0.5, 0.6, 0.3), (hx, 3.9, dz + 0.55), STEEL, ch=0.08)
    g.cbox((0.5, 0.6, 0.3), (hx, 2.7, dz + 0.55), STEEL, ch=0.08)
    g.cbox((0.32, 1.6, 0.32), (hx + 0.05, 3.3, dz + 0.95), (236, 240, 246), ch=0.1)      # big chrome handle
    g.cbox((0.28, 0.25, 0.5), (hx + 0.05, 3.95, dz + 0.75), (236, 240, 246), ch=0.06)
    g.cbox((0.28, 0.25, 0.5), (hx + 0.05, 2.65, dz + 0.75), (236, 240, 246), ch=0.06)
    out.append({'kind': 'quad', 'size': (2.6, 0.65), 'img': _sign_img('KEEP CLOSED  -20 F', (230, 50, 50), (255, 255, 255)),
                'tex_key': ('fsign', 'keep'), 'm': trans(dx, 6.4, dz + 0.5), 'cast': False})
    # blender stand: small steel table + a dry-ice cooler under it
    bx, bz = FREEZER_BASE['blender_stand']
    T = G(trans(bx, 0, bz), out)
    T.cbox((1.6, 0.12, 1.3), (0, 2.84, 0), STEEL, ch=0.04)
    for sx in (-0.65, 0.65):
        for sz in (-0.5, 0.5):
            T.strut((sx, 0, sz), (sx, 2.8, sz), 0.05, STEEL_D, n=5)
    T.cbox((1.4, 0.06, 1.1), (0, 0.9, 0), STEEL_D, ch=0.02)
    T.cbox((1.2, 0.8, 0.9), (0, 1.33, 0), (240, 240, 244), ch=0.08)                     # dry-ice cooler
    T.cbox((1.24, 0.14, 0.94), (0, 1.78, 0), (60, 140, 220), ch=0.05)
    # foreground crates of frozen goods (frame the wide)
    for (x, z, yaw, n) in ((-3.6, 2.4, 12, 3), (-2.4, 3.6, -20, 1), (3.4, 2.8, -8, 2)):
        rr = _rng(int(x * 10), int(z * 10))
        y = 0.0
        for k in range(n):
            w, h = rr.uniform(1.4, 1.9), rr.uniform(0.9, 1.3)
            col = _mix(CARD, (170, 120, 80), rr.uniform(0, 0.4)) if k % 2 == 0 else (226, 228, 232)
            g.cbox((w, h, w * 0.8), (x + rr.uniform(-0.1, 0.1), y + h / 2, z), col, rot=(yaw + rr.uniform(-12, 12), 0, 0),
                   ch=0.07, box=True)
            g.cbox((w * 0.6, 0.06, 0.05), (x, y + h * 0.65, z + w * 0.4 + 0.01), (200, 40, 40), rot=(yaw, 0, 0), ch=0.02,
                   box=True)
            y += h
    _C['static'] = out
    return out


def _meats(t, frost):
    if 'meat_spots' not in _C:
        sp = []
        for s in (-1, 1):
            for i, z in enumerate((-6.0, -3.6, -1.2, 1.2)):
                sp.append(((s * RAIL_X, RAIL_Y - 0.15, z), 7 + i + (0 if s < 0 else 10)))
        _C['meat_spots'] = sp
    out = []
    g = G(items=out)
    for (p, seed) in _C['meat_spots']:
        sway = 3.0 * math.sin(t * 1.3 + seed)
        _meat(g, (p[0], p[1] - 0.95, p[2]), seed, sway)
    return out


# ================================================================ calendar (port of set_ss.calendar_items)
CAL_W, CAL_H = 3.0, 3.5


def calendar_items(t, rate=12.0, month0=0, center=None):
    import set_ss
    cx, cy, cz = FREEZER['calendar'] if center is None else center
    out = []
    out.append({'kind': 'box', 'size': (CAL_W + 0.4, CAL_H + 0.7, 0.14), 'color': (200, 60, 70), 'bevel': True,
                'm': trans(cx, cy + 0.2, cz - 0.16), 'cast': False})
    out.append({'kind': 'box', 'size': (CAL_W + 0.24, 0.4, 0.18), 'color': (40, 40, 56), 'bevel': True,
                'm': trans(cx, cy + CAL_H / 2 + 0.2, cz - 0.02), 'cast': False})
    for k in range(5):
        out.append({'kind': 'cyl', 'radius': 0.08, 'height': 0.4, 'segments': 6, 'color': (220, 224, 230),
                    'm': trans(cx - 0.96 + k * 0.48, cy + CAL_H / 2 + 0.08, cz + 0.05) @ rot_z(90) @ rot_x(90),
                    'cast': False})
    if rate <= 0 or t < 0:
        cur, gone = 0, []
    else:
        nleft = int(math.floor(t * rate)) + 1
        cur = nleft
        first = max(0, int(math.floor((t - 1.4) * rate)))
        gone = list(range(first, nleft))
    out.append({'kind': 'box', 'size': (CAL_W, CAL_H, 0.1), 'color': (240, 240, 236), 'bevel': False,
                'm': trans(cx, cy, cz - 0.05), 'cast': False})
    m = (month0 + cur) % 12
    out.append({'kind': 'quad', 'size': (CAL_W, CAL_H), 'img': set_ss._cal_page(m), 'tex_key': ('calpage', m),
                'm': trans(cx, cy, cz + 0.02), 'cast': False})
    for n in gone:
        tau = t - n / rate
        if tau < 0:
            continue
        r = _rng(4242, n)
        vx, vy, vz, spin, flip, wob, wph, roll0 = (-r.uniform(3.0, 6.0), r.uniform(0.4, 1.8), r.uniform(0.8, 2.0),
                                                     r.uniform(-260, 260), r.uniform(200, 520), r.uniform(0.3, 0.9),
                                                     r.uniform(0, 6.28), r.uniform(-20, 20))
        mm = (month0 + n) % 12
        if tau < 0.12:
            a = tau / 0.12 * 70
            M = trans(cx, cy + CAL_H / 2, cz + 0.04) @ rot_x(-a) @ trans(0, -CAL_H / 2, 0)
        else:
            u = tau - 0.12
            px = cx + vx * u + wob * math.sin(5.0 * u + wph)
            py = cy + vy * u - 1.1 * u * u + 0.4 * math.sin(7.0 * u + wph)
            pz = cz + 0.3 + vz * u
            M = (trans(px, py, pz) @ rot_y(spin * u) @ rot_x(-70 - flip * u) @ rot_z(roll0 + 40 * math.sin(6 * u + wph))
                 @ scale_m(0.85))
        out.append({'kind': 'quad', 'size': (CAL_W, CAL_H), 'img': set_ss._cal_page(mm), 'tex_key': ('calpage', mm),
                    'm': M, 'cast': False})
    return out


# ================================================================ frost
def _frost_item(it, k):
    if k <= 0.01 or it.get('blend') == 'add' or it.get('light') or it.get('nofrost'):
        return it
    c = it.get('color')
    if c is None:
        return it
    it = dict(it)
    a = 0.7 if (it.get('wall') or it.get('box') or it.get('shelf') or it.get('rail') or it.get('door')) else 0.55
    lum = (c[0] * 0.3 + c[1] * 0.55 + c[2] * 0.15) / 255
    it['color'] = _mix(c, _mix(FROST_D, FROST, _cl(0.3 + lum)), a * k)
    return it


def _icicle_spots():
    if 'ic' in _C:
        return _C['ic']
    r = _rng(66, 2)
    sp = []
    for s in (-1, 1):
        z = Z0 + 0.8
        while z < Z1 - 1.0:
            sp.append(((s * RAIL_X, RAIL_Y - 0.15, z), r.uniform(0.3, 0.9)))
            z += r.uniform(0.4, 0.8)
        for y in (2.0, 3.6, 5.2):
            z = -0.7
            while z < 5.1:
                sp.append(((s * (XW - 1.65), y - 0.04, z), r.uniform(0.15, 0.45)))
                z += r.uniform(0.35, 0.6)
    for i in range(40):
        sp.append(((r.uniform(-XW + 0.5, XW - 0.5), CEIL, r.uniform(Z0 + 0.5, Z1 - 0.5)), r.uniform(0.3, 1.1)))
    x = -XW + 0.4
    while x < XW - 0.4:
        sp.append(((x, CEIL - 0.4, Z0 + 0.1), r.uniform(0.3, 0.9)))
        x += r.uniform(0.4, 0.8)
    _C['ic'] = sp
    return sp


def _icicles(frost):
    out = []
    for i, (p, L) in enumerate(_icicle_spots()):
        g = _ss(0.15 + 0.5 * ((i * 0.618) % 1.0) * 0.6, 1.0, frost)
        if g <= 0.02:
            continue
        h = L * g
        M = trans(p[0], p[1] - h / 2, p[2]) @ rot_y(i * 47.0) @ rot_x(180) @ scale_m(1, h, 1)
        out.append(SL._mi(frus_geo(5, 0.06 + 0.08 * L, 0.0, 1.0), M, FROST, emit=0.3, cast=False))
    return out


def _rime(frost):
    """Spiky rime clusters along the wall bases + corners (grow with frost)."""
    if 'rime' not in _C:
        r = _rng(77, 7)
        sp = []
        x = -XW + 0.4
        while x < XW - 0.4:
            if not (2.6 < x < 6.6):                      # not in front of the door
                sp.append((x, Z0 + 0.35, r.uniform(0.35, 0.8)))
            x += r.uniform(0.6, 1.1)
        for s in (-1, 1):
            z = Z0 + 0.6
            while z < -1.2:
                sp.append((s * (XW - 0.35), z, r.uniform(0.35, 0.8)))
                z += r.uniform(0.6, 1.1)
        _C['rime'] = sp
    out = []
    for i, (x, z, s) in enumerate(_C['rime']):
        g = _ss(0.2 + 0.4 * ((i * 0.37) % 1.0), 1.0, frost)
        if g <= 0.02:
            continue
        r = _rng(900, i)
        for j in range(3):
            a = r.uniform(0, 360)
            tilt = r.uniform(0, 35)
            h = s * g * r.uniform(0.7, 1.3) * 1.4
            M = trans(x, 0, z) @ rot_y(a) @ rot_z(tilt) @ trans(0, h / 2 - 0.05, 0) @ scale_m(1, h, 1)
            out.append(SL._mi(frus_geo(5, s * 0.28 * g + 0.02, 0.0, 1.0), M, _mix(FROST, FROST_D, 0.3 * j), emit=0.25,
                              cast=False))
    return out


def _fog(t, frost):
    """Low drifting fog wisps (alpha faceted pancakes) over the floor."""
    out = []
    n = 14
    for i in range(n):
        r = _rng(31, i)
        x0, z0 = r.uniform(-XW + 1, XW - 1), r.uniform(Z0 + 1, Z1 - 1)
        sp = r.uniform(0.15, 0.4)
        x = (x0 + sp * t + XW) % (2 * XW - 2) - XW + 1
        z = z0 + 0.6 * math.sin(t * 0.3 + i)
        s = r.uniform(1.6, 3.2)
        M = trans(x, 0.25 + 0.1 * (i % 3), z) @ rot_y(i * 40 + t * 8) @ scale_m(s * 1.6, 0.35, s)
        out.append(SL._mi(rock_geo(400 + i % 5, 1, 0.2), M, (230, 242, 255),
                          alpha=0.22 + 0.12 * frost, emit=0.4, cast=False, nofrost=True))
    return out


def freezer_items(t=0.0, frost=0.0, rate=0.0, month0=0, fog=True):
    frost = _cl(float(frost))
    items = list(_static()) + _meats(t, frost)
    if frost > 0:
        items = [_frost_item(it, frost) for it in items]
        items += _icicles(frost) + _rime(frost)
    lv = int(round(frost * 4))
    for x in np.arange(-XW, XW, 6.0):
        for z in np.arange(Z0, Z1, 6.4):
            items.append({'kind': 'box', 'size': (6.0, 0.2, 6.4), 'color': FLOOR, 'bevel': False,
                          'm': trans(x + 3.0, -0.1, z + 3.2), 'cast': False, 'tex': {'top': _floor_tex(lv)},
                          'tex_key': ('ffl', lv)})
    items += calendar_items(t, rate, month0)
    if frost > 0.05:                                     # frost rim around the calendar
        cx, cy, cz = FREEZER['calendar']
        items.append(SL._mi(cbox_geo(CAL_W + 0.7, 0.18, 0.3), trans(cx, cy + CAL_H / 2 + 0.68, cz - 0.05),
                            _mix(WALL, FROST, frost), cast=False))
    if fog:
        items += _fog(t, frost)
    return items


# ================================================================ landmarks / look / cams
FREEZER_BASE = {'blender_stand': (2.6, -4.2)}
FREEZER = {
    'milo': (0.0, 0.0, -4.5), 'milo_yaw': 0.0,
    'calendar': (-2.9, 6.1, Z0 + 0.35),
    'blender_stand': (2.6, 2.9, -4.2),
    'door': (4.6, 0.0, Z0 + 0.2),
    'handle': (5.75, 3.3, Z0 + 1.05),
    'floor_y': 0.0, 'ceil_y': CEIL,
}
FREEZER['milo_head'] = tuple(float(v) for v in toon.head_center('milo', {'pos': FREEZER['milo'], 'yaw': 0.0}))
FREEZER['mouth'] = tuple(float(v) for v in toon.mouth_point('milo', {'pos': FREEZER['milo'], 'yaw': 0.0}, out=0.2))

SKY = {'top': (20, 30, 50), 'horizon': (40, 60, 90), 'bottom': (20, 30, 50)}
LIGHT_0 = {'dir': (0.2, -1.0, -0.45), 'ambient': 0.6, 'key': 0.5, 'color': (206, 230, 255),
           'ambient_color': (170, 200, 240)}
LIGHT_1 = {'dir': (0.2, -1.0, -0.45), 'ambient': 0.66, 'key': 0.5, 'color': (230, 244, 255),
           'ambient_color': (200, 224, 250)}
POST_0 = {'bloom': 0.45, 'vignette': 0.34, 'grade': (222, 236, 255), 'saturation': 1.08}
POST_1 = {'bloom': 0.55, 'vignette': 0.3, 'grade': (232, 244, 255), 'saturation': 1.0}


def freezer_look(frost=0.0, center=None, radius=16, strength=None):
    import set_gas
    k = _cl(float(frost))
    return {'sky': dict(SKY), 'light': set_gas._blend(LIGHT_0, LIGHT_1, k), 'post': set_gas._blend(POST_0, POST_1, k),
            'fog': {'color': (200, 224, 250), 'start': 14.0, 'end': 60.0, 'max': 0.2 + 0.1 * k},
            'shadows': {'strength': 0.36 if strength is None else strength, 'radius': radius, 'soft': 1.3,
                        'center': tuple(center) if center is not None else FREEZER['milo']}}


_MH = FREEZER['milo_head']
CAMS = {
    'wide': {'pos': (0.8, 7.0, 10.0), 'target': (0.0, 1.4, -8.0), 'fov': 64},
    'medium': {'pos': (0.6, 5.2, 3.6), 'target': (-0.8, 3.7, -6.0), 'fov': 54},
    'close': {'pos': (_MH[0] + 0.6, _MH[1] - 0.1, _MH[2] + 5.4), 'target': (_MH[0], _MH[1] - 1.0, _MH[2]), 'fov': 38},
    'calendar': {'pos': (-1.2, 5.0, 0.0), 'target': (-2.9, 5.2, Z0), 'fov': 50},
}


if __name__ == '__main__':
    import time
    t0 = time.time()
    a = freezer_items(0.3, rate=8)
    print('freezer', len(a), f'{time.time() - t0:.2f}s')
    print('frost 1', len(freezer_items(2.3, frost=1, rate=8)))
