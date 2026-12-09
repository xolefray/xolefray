"""set_bath.py - LEG film: Milo's small BATHROOM (S01-S03, ending S09).  Low-poly, FLAT-SHADED, faceted (engine
'mesh' items from the set_launch kit: chamfered boxes, n-gon frusta, convex hulls), saturated toy colours:
aqua wall tiles, butter-yellow upper walls, blue/white checker floor, white toilet + clawfoot tub, orange wood door.

CONTRACT
    bath_items(t=0.0, mode='day', t_kick=None, alarm=0.0, clock=(7, 52), door=True, outside=True) -> [items]
            fresh list (~260 items): cached room (walls, tiles, floor, ceiling + lamp, toilet with the LID UP and
            seat ring, tank, clawfoot tub + faucet + shower curtain + rubber duck, pedestal sink + mirror + vanity
            light, towels, toilet-paper roll, bath mat, frosted window, wall clock) + the door (door_items) +
            (day) a sunny outside beyond the door.  mode 'night' = lamps off, moon-blue window.
            alarm 0..1 = the wall clock AND the little twin-bell alarm clock on the tank lid (BATH['tank_clock'],
            right beside his seated head) flash red with shake lines + a red glow (blink: alarm=(sin(t*30)>0)).
            clock = (hour, minute) on the wall clock.  door=False leaves the door out (add door_items yourself).
    door_items(t=0.0, t_kick=None, open=0.0) -> [items]   the wooden door.  t_kick = time of the kick (same clock
            as t): from t_kick the door BLASTS off its hinges outward (-Z) into the daylight, flips flat, lands and
            slides ~15 units; 2 planks + hinge plates + 34 splinters fly (some back into the room toward the
            cams), a dust burst + a daylight shaft pours in through the empty frame.  open 0..1 = normal swing
            (inward, 0..95 deg) when not kicked.
    door_kick_k(t, t_kick) -> 0..1   how far the blast has progressed (0 before, ~1 after 0.6 s) (for shake etc.)
    phone_items(pos, yaw=0.0, glow=1.0, screen='on') -> [items]   phone lying FLAT screen-up on the floor at pos
            (y = floor), glowing: emissive screen + additive halo + a glow pool on the tiles (for S09).
    phone_slide_pos(k) -> (x, y, z)   point along BATH['phone_slide'] (k 0 = his hand, 1 = the toilet base).
    clock_items(hour, minute, alarm=0.0, center=BATH['clock'], scale=1.0) -> [items]   one clock (scale<1 adds feet).
    dust_puff(pos, tau, scale=1.0, seed=0, color=(236,226,206), n=7) -> [items]   faceted dust burst (tau = s
            since the hit, gone by ~0.9 s) + hopping grit.  Also used by set_street (curb bonks).
    bath_look(mode='day', center=None, radius=14, strength=None) -> look dict ('day' warm bright | 'night' dim blue).
    BATH landmarks, CAMS: wide, medium, knee, tub, tub_edge, door, low, face, face_alarm, clock.

LAYOUT (Y up, floor y 0, avatar 5.3 tall; room x -7..9, back wall z -5 (inner face), front OPEN at z 7, ceiling 9.6)
    Back wall, left to right: DOOR x -6.1..-3.3 (centre -4.7, h 7.0, opens to the sunny outside at z < -5.4),
    pedestal SINK x -1.6 (basin top y 2.9) + mirror above (y 4.6..7.4), hand-towel ring x -0.25, TOILET at
    x 1.4 (tank against the wall, lid UP leaning on the tank, seat ring top y 1.47, bowl centre z -2.65),
    wall clock above the tank (1.4, 7.5), CLAWFOOT TUB x 3.3..8.9, z -5..-2.1 (rim top y 2.15, inside floor
    y 0.75) with faucet at the right end, shower curtain bunched at x ~8.5, frosted window above (6.1, 6.5).
    Right wall x 9: big bath towel on a bar (z -0.5).  Bath mat in front of the tub.  The floor between the
    front and the toilet is clear (S09 phone slide).
RECIPES
    S01 b1 seated:  pose = toon.sit({'pos': BATH['seat'], 'yaw': 0}, seat_y=BATH['seat_y']) (+ hold_phone);
                    {'cam': CAMS['medium'], 'items': bath_items(t) + toon.avatar_items('milo', pose), **bath_look()}
    S01 b2 knee:    CAMS['knee'] frames BATH['knee_r'] (right knee of that seated pose) big and centred.
    S01 b4 tub:     faceplant: head ~BATH['tub_in'] (inside, bottom y 0.75), legs up over the front rim; CAMS['tub'].
    S02 b1:         bath_items(t, alarm=...); CAMS['face_alarm'] (seated head ~540 px at y ~720, red tank clock
                    upper right) or CAMS['face'] (head ~850 px, tight).
    S02 b2-b4:      sit on the tub rim: toon.sit({'pos': BATH['tub_edge'], 'yaw': 0}, seat_y=BATH['tub_edge_y']);
                    CAMS['tub_edge'] (knee: BATH['tub_edge_knee_r']).
    S03 b4 kick:    bath_items(t, t_kick=TK) (door blasts at TK); CAMS['door']; leg exits along BATH['exit_path'].
    S09 night:      bath_items(t, 'night', door=True) + phone_items(phone_slide_pos(k)) ; bath_look('night');
                    CAMS['low'] (tile level toward the open toilet; the phone slides from bottom-left to the base).
CAVEATS
    Front is open (no wall at z 7): keep cams at z < 14.  Ceiling is cast=False (the key light comes through it).
    No point lights in the engine: the phone 'glow' is emissive + additive sprites; put the face close to it.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m
import set_launch as SL
import props as P
import toon
from set_gas import Bucket, _text_img, _blend, _font

I4 = np.eye(4)
G = SL.G
cbox_geo, frus_geo, rock_geo, _hull, sprite = SL.cbox_geo, SL.frus_geo, SL.rock_geo, SL._hull, SL.sprite

# ---------------------------------------------------------------- dimensions
X0, X1, Z0, Z1, CEIL = -7.0, 9.0, -5.0, 7.0, 9.6
WT = 0.4                      # wall thickness
TILE_H = 4.2                  # wainscot height
DOOR_X0, DOOR_X1, DOOR_H = -6.1, -3.3, 7.0
DOOR_CX = (DOOR_X0 + DOOR_X1) / 2
DOOR_W = DOOR_X1 - DOOR_X0 - 0.12
DOOR_T = 0.22
SINK_X = -1.6
TX, TZ = 1.4, -2.95           # toilet bowl centre
SEAT_TOP = 1.47
TUB_X0, TUB_X1, TUB_Z0, TUB_Z1 = 3.3, 8.9, -4.95, -2.1
TUB_RIM = 2.15
TUB_FLOOR = 0.75
TUB_LIFT = 0.45               # clawfeet

# ---------------------------------------------------------------- palette
TILE_A = (96, 206, 214)
TILE_B = (70, 178, 196)
GROUT = (226, 246, 246)
PAINT = (255, 226, 130)
PAINT_D = (236, 200, 104)
FLOOR_A = (246, 248, 250)
FLOOR_B = (60, 110, 210)
PORC = (250, 250, 252)
PORC_D = (214, 222, 232)
CHROME = (214, 222, 232)
CHROME_D = (130, 140, 156)
WOOD = (214, 128, 60)
WOOD_D = (170, 92, 42)
WOOD_L = (236, 160, 86)
TRIM = (252, 252, 248)
BRASS = (246, 190, 60)
TOWEL = (255, 110, 150)
TOWEL_D = (226, 80, 124)
TOWEL2 = (120, 200, 110)
CURTAIN = (190, 120, 240)
CURTAIN_D = (150, 90, 210)
WATER = (150, 210, 240)
DUCK = (255, 212, 40)
MAT = (255, 150, 90)
TUB_OUT = (255, 140, 170)
INK = (34, 30, 44)

_C = {}
_TEX = {}


def _rng(*k):
    return np.random.default_rng([6161] + [int(v) & 0x7fffffff for v in k])


def _mix(a, b, k):
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def _sh(c, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in c)


def _cl(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def _ss(e0, e1, x):
    u = _cl((x - e0) / (e1 - e0))
    return u * u * (3 - 2 * u)


def _tex(key, fn):
    if key not in _TEX:
        _TEX[key] = fn()
    return _TEX[key]


def _c4(c, a=255):
    return (int(c[0]), int(c[1]), int(c[2]), a)


# ================================================================ shared geometry helpers
def ring_geo(n, rx, rz, w, h, key=None):
    """Flat oval ring (toilet seat / donut): n convex hull segments merged; outer radii rx/rz, band width w,
    height h, centred at the origin in the XZ plane."""
    key = key or ('bring', n, round(rx, 3), round(rz, 3), round(w, 3), round(h, 3))
    if key in SL._GEO:
        return SL._GEO[key]
    parts = []
    for i in range(n):
        pts = []
        for a in (2 * math.pi * i / n, 2 * math.pi * (i + 1) / n):
            for r in (0.0, w):
                for y in (-h / 2, h / 2):
                    sh = 0.93 if (y > 0 and r == 0) else 1.0      # soft top outer edge
                    pts.append(((rx - r) * math.cos(a) * sh, y, (rz - r) * math.sin(a) * sh))
        g = _hull(key + ('seg', i), pts)
        parts.append((g[1], g[2], None))
    return SL._merge(key, parts)


def oval_geo(rings, n=10, key=None):
    """Convex hull through oval rings [(y, rx, rz, cz)]."""
    key = key or ('boval', n, tuple(tuple(round(v, 3) for v in r) for r in rings))
    pts = []
    for (y, rx, rz, cz) in rings:
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            pts.append((rx * math.cos(a), y, cz + rz * math.sin(a)))
    return _hull(key, pts)


def _ballistic(p0, v, tau, g=26.0, rest=0.35, fric=0.55, floor=0.0, nb=3):
    """Closed-form-ish ballistic point with a few damped bounces on y=floor, then sliding to rest."""
    p = np.array(p0, float)
    v = np.array(v, float)
    t = float(tau)
    for _ in range(nb + 1):
        # time to hit the floor: p.y + v.y t - g/2 t^2 = floor
        a, b, c = -0.5 * g, v[1], p[1] - floor
        disc = b * b - 4 * a * c
        th = (-b - math.sqrt(max(0.0, disc))) / (2 * a) if disc >= 0 else 1e9
        if th <= 1e-4:
            th = 1e9 if v[1] > 0 else 0.0
        if t < th:
            q = p + v * t
            q[1] = p[1] + v[1] * t - 0.5 * g * t * t
            return q, False
        p = p + v * th
        p[1] = floor
        vy = -(v[1] - g * th) * rest
        v = np.array([v[0] * fric, vy, v[2] * fric])
        t -= th
        if vy < 0.8:
            break
    # slide out on the floor with linear decel
    sp = math.hypot(v[0], v[2])
    if sp > 1e-6:
        dec = 14.0
        ts = min(t, sp / dec)
        d = sp * ts - 0.5 * dec * ts * ts
        p[0] += v[0] / sp * d
        p[2] += v[2] / sp * d
    p[1] = floor
    return p, True


def dust_puff(pos, tau, scale=1.0, seed=0, color=(236, 226, 206), n=7, alpha=0.75):
    """Faceted dust burst at pos (tau = s since the impact; gone by ~0.9 s) + a few hopping grit bits."""
    out = []
    if tau < 0 or tau > 1.0:
        return out
    r = _rng(77, seed)
    life = 0.9
    u = tau / life
    for i in range(n):
        a = r.uniform(0, 2 * math.pi)
        el = r.uniform(0.15, 0.9)
        sp = r.uniform(1.6, 3.4) * scale
        d = sp * (1 - math.exp(-tau * 5.0)) / 5.0 * 4.0
        p = (pos[0] + math.cos(a) * math.cos(el) * d, pos[1] + math.sin(el) * d * 0.8 + 0.25 * scale * u,
             pos[2] + math.sin(a) * math.cos(el) * d)
        s = scale * r.uniform(0.35, 0.6) * (0.5 + 1.3 * _ss(0, 0.35, tau))
        al = alpha * (1 - _ss(0.25, 1.0, u))
        if al <= 0.02:
            continue
        M = trans(*p) @ rot_y(r.uniform(0, 360) + 90 * tau) @ scale_m(s, s * 0.8, s)
        out.append(SL._mi(rock_geo(500 + i % 6, 1, 0.22), M, _mix(color, (255, 255, 255), 0.15 * (i % 3)),
                          alpha=al, cast=False, emit=0.15))
    for i in range(5):
        a = r.uniform(0, 2 * math.pi)
        v = (math.cos(a) * r.uniform(2, 5) * scale, r.uniform(3, 6) * scale, math.sin(a) * r.uniform(2, 5) * scale)
        q, _ = _ballistic(pos, v, tau, g=30.0, floor=pos[1] - 0.05 * scale)
        s = 0.09 * scale
        out.append(SL._mi(rock_geo(520 + i, 0, 0.2), trans(*q) @ rot_y(i * 70 + 500 * tau) @ scale_m(s, s, s),
                          _sh(color, 0.7), cast=False))
    return out


# ================================================================ textures
def _tile_img(w, h, tile, ca, cb, grout, key, checker=False, border=None, ppu=48):
    def f():
        W, H = max(8, int(round(w * ppu))), max(8, int(round(h * ppu)))
        im = Image.new('RGBA', (W, H), _c4(grout))
        d = ImageDraw.Draw(im)
        nx, ny = int(math.ceil(w / tile)), int(math.ceil(h / tile))
        g = max(2, int(ppu * 0.05))
        for j in range(ny):
            for i in range(nx):
                x0, y1 = i * tile * ppu, H - j * tile * ppu
                c = (ca if (i + j) % 2 == 0 else cb) if checker else _mix(ca, cb, ((i * 7 + j * 3) % 5) / 8.0)
                d.rectangle((x0 + g, y1 - tile * ppu + g, x0 + tile * ppu - g, y1 - g), fill=_c4(c))
                if not checker:       # glossy glint on each tile
                    d.polygon([(x0 + g + 4, y1 - tile * ppu + g + 4), (x0 + tile * ppu * 0.45, y1 - tile * ppu + g + 4),
                               (x0 + g + 4, y1 - tile * ppu * 0.55)], fill=_c4(_mix(c, (255, 255, 255), 0.25)))
        if border:
            d.rectangle((0, 0, W, int(ppu * 0.28)), fill=_c4(border))
        return im
    return _tex(key, f)


def _paint_img(w, h, key):
    def f():
        W, H = max(8, int(w * 16)), max(8, int(h * 16))
        im = Image.new('RGBA', (W, H), _c4(PAINT))
        d = ImageDraw.Draw(im)
        for x in range(0, W, 24):                     # faint wallpaper stripes
            d.rectangle((x, 0, x + 9, H), fill=_c4(_mix(PAINT, PAINT_D, 0.35)))
        return im
    return _tex(key, f)


def _mirror_img(mode):
    def f():
        W, H = 200, 260
        top, bot = ((190, 230, 255), (150, 200, 240)) if mode == 'day' else ((40, 60, 110), (24, 36, 80))
        im = Image.new('RGBA', (W, H))
        d = ImageDraw.Draw(im)
        for y in range(H):
            d.line((0, y, W, y), fill=_c4(_mix(top, bot, y / H)))
        hi = (255, 255, 255, 170) if mode == 'day' else (150, 180, 255, 90)
        d.polygon([(30, H), (70, H), (180, 0), (140, 0)], fill=hi)
        d.polygon([(90, H), (104, H), (200, 30), (200, 0)], fill=hi)
        return im
    return _tex(('bmirror', mode), f)


def _window_img(mode):
    def f():
        W, H = 160, 128
        c = (255, 250, 226) if mode == 'day' else (90, 130, 230)
        im = Image.new('RGBA', (W, H), _c4(c))
        d = ImageDraw.Draw(im)
        r = _rng(3, 1)
        for i in range(40):                        # pebbled frosted glass
            x, y, s = r.uniform(0, W), r.uniform(0, H), r.uniform(4, 10)
            d.ellipse((x - s, y - s, x + s, y + s), fill=_c4(_mix(c, (255, 255, 255) if mode == 'day' else (140, 170, 255), 0.5)))
        if mode == 'night':
            d.ellipse((96, 18, 136, 58), fill=_c4((236, 240, 255)))
        d.rectangle((W // 2 - 4, 0, W // 2 + 4, H), fill=_c4(TRIM))
        d.rectangle((0, H // 2 - 4, W, H // 2 + 4), fill=_c4(TRIM))
        return im
    return _tex(('bwin', mode), f)


def _clock_img(alarm_on):
    def f():
        N = 256
        im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        face = (255, 70, 70) if alarm_on else (255, 255, 250)
        d.ellipse((4, 4, N - 4, N - 4), fill=_c4(face))
        fn = _font(34)
        for h in range(1, 13):
            a = math.radians(h * 30)
            x, y = N / 2 + 96 * math.sin(a), N / 2 - 96 * math.cos(a)
            if h % 3 == 0:
                d.text((x, y), str(h), font=fn, fill=_c4(INK if not alarm_on else (255, 255, 255)), anchor='mm')
            else:
                d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=_c4(INK if not alarm_on else (255, 230, 230)))
        return im
    return _tex(('bclock', alarm_on), f)


# ================================================================ pieces
def _toilet(g):
    """Toilet at (TX, 0, TZ): pedestal + bowl + seat ring (down) + LID UP against the tank + tank."""
    T = g.sub(trans(TX, 0, 0))
    T.mesh(oval_geo([(0.0, 0.62, 0.66, -0.05), (0.95, 0.46, 0.48, -0.15)], 10), (0, 0, TZ), PORC)       # pedestal
    T.mesh(oval_geo([(0.75, 0.6, 0.6, -0.1), (1.12, 0.94, 0.9, 0.0), (1.34, 0.96, 0.92, 0.0)], 12),
           (0, 0, TZ), PORC)                                                                         # bowl
    T.mesh(oval_geo([(1.335, 0.6, 0.58, 0.05), (1.345, 0.6, 0.58, 0.05)], 12), (0, 0, TZ), WATER, emit=0.1)
    T.mesh(ring_geo(14, 0.98, 0.95, 0.34, 0.12), (0, SEAT_TOP - 0.06, TZ + 0.01), PORC_D)              # seat ring
    T.cbox((1.1, 0.75, 1.1), (0, 1.0, -3.75), PORC, ch=0.12)                                         # neck to tank
    # lid UP: oval slab hinged at the back of the seat, leaning on the tank
    lid = oval_geo([(-0.06, 0.94, 0.98, 0.98), (0.06, 0.92, 0.96, 0.98)], 12)
    T.mesh(lid, M=trans(0, SEAT_TOP + 0.02, -3.82) @ rot_x(-101), color=PORC_D)
    T.cbox((0.5, 0.18, 0.16), (-0.45, SEAT_TOP + 0.02, -3.85), CHROME, ch=0.05)
    T.cbox((0.5, 0.18, 0.16), (0.45, SEAT_TOP + 0.02, -3.85), CHROME, ch=0.05)
    # tank
    T.cbox((2.3, 2.2, 0.95), (0, 3.0, -4.5), PORC, ch=0.18)
    T.cbox((2.5, 0.24, 1.15), (0, 4.2, -4.46), PORC_D, ch=0.1)
    T.cbox((0.5, 0.16, 0.2), (-0.72, 3.65, -3.98), CHROME, ch=0.05)                                 # flush lever
    T.cbox((0.2, 0.2, 0.2), (-0.95, 3.65, -4.0), CHROME_D, ch=0.05)
    # supply pipe
    T.strut((0.95, 0.6, -4.95), (0.95, 2.0, -4.95), 0.06, CHROME_D, n=6)


def _tub(g):
    """Clawfoot tub (rim top TUB_RIM) built from walls around a cavity, on 4 brass feet."""
    cx, cz = (TUB_X0 + TUB_X1) / 2, (TUB_Z0 + TUB_Z1) / 2
    L, W = TUB_X1 - TUB_X0, TUB_Z1 - TUB_Z0
    H = TUB_RIM - TUB_LIFT
    yc = TUB_LIFT + H / 2
    B = Bucket(('btub',), (cx, yc, cz))
    th = 0.38
    B.cbox(I4, (L, H, th), (cx, yc, TUB_Z1 - th / 2), PORC, ch=0.16)              # front wall
    B.cbox(I4, (L - 0.3, H - 0.45, 0.06), (cx, yc - 0.05, TUB_Z1 + 0.01), TUB_OUT, ch=0.03)   # painted apron
    B.cbox(I4, (L, H, th), (cx, yc, TUB_Z0 + th / 2), PORC, ch=0.16)              # back wall
    for sx, x in ((-1, TUB_X0 + th / 2), (1, TUB_X1 - th / 2)):
        B.cbox(I4, (th, H, W), (x, yc, cz), PORC, ch=0.16)
        B.cbox(I4, (0.06, H - 0.45, W - 0.3), (x + sx * (th / 2 + 0.01), yc - 0.05, cz), TUB_OUT, ch=0.03)
    B.cbox(I4, (L - 0.2, 0.5, W - 0.2), (cx, TUB_LIFT + 0.05, cz), PORC, ch=0.2)  # rounded bottom
    # thick rolled rim
    B.cbox(I4, (L + 0.24, 0.24, 0.5), (cx, TUB_RIM - 0.08, TUB_Z1 - 0.2), PORC_D, ch=0.1)
    B.cbox(I4, (L + 0.24, 0.24, 0.5), (cx, TUB_RIM - 0.08, TUB_Z0 + 0.2), PORC_D, ch=0.1)
    for x in (TUB_X0 + 0.15, TUB_X1 - 0.15):
        B.cbox(I4, (0.5, 0.24, W + 0.2), (x, TUB_RIM - 0.08, cz), PORC_D, ch=0.1)
    # inner floor (lighter blue-white)
    B.cbox(I4, (L - 0.8, 0.06, W - 0.8), (cx, TUB_FLOOR, cz), (220, 236, 250), ch=0.02)
    B.emit(g.items)
    for x in (TUB_X0 + 0.55, TUB_X1 - 0.55):
        for z in (TUB_Z0 + 0.45, TUB_Z1 - 0.45):
            g.mesh(frus_geo(6, 0.26, 0.14, 0.5), (x, 0.25, z), BRASS)
            g.mesh(rock_geo(31, 0, 0.1, (0.3, 0.16, 0.34)), (x, 0.1, z + 0.08), BRASS)
    # faucet at the right end + knobs
    fx = TUB_X1 - 0.35
    g.strut((fx, TUB_RIM, cz), (fx, TUB_RIM + 0.9, cz), 0.09, CHROME, n=6)
    g.strut((fx, TUB_RIM + 0.9, cz), (fx - 0.6, TUB_RIM + 0.75, cz), 0.08, CHROME, n=6)
    for dz, col in ((-0.45, (230, 60, 60)), (0.45, (60, 120, 230))):
        g.mesh(frus_geo(6, 0.14, 0.14, 0.25), (fx, TUB_RIM + 0.25, cz + dz), col)
    # rubber duck on the front rim, left end
    dx, dz, dy = TUB_X1 - 1.6, TUB_Z1 - 0.2, TUB_RIM + 0.04
    g.mesh(rock_geo(41, 1, 0.05, (0.42, 0.34, 0.32)), (dx, dy + 0.3, dz), DUCK)
    g.mesh(rock_geo(42, 1, 0.05, (0.26, 0.26, 0.26)), (dx + 0.22, dy + 0.75, dz), DUCK)
    g.mesh(frus_geo(4, 0.12, 0.02, 0.24), (dx + 0.5, dy + 0.72, dz), (255, 130, 40), rot=(0, 0, -90))
    g.cbox((0.06, 0.07, 0.02), (dx + 0.34, dy + 0.84, dz + 0.22), INK, ch=0.01)
    # shower curtain rod + bunched curtain (right end)
    ry = 8.5
    g.strut((TUB_X0 - 0.1, ry, TUB_Z1 + 0.05), (X1, ry, TUB_Z1 + 0.05), 0.06, CHROME, n=6)
    g.strut((TUB_X0 - 0.1, ry, TUB_Z1 + 0.05), (TUB_X0 - 0.1, ry, Z0), 0.06, CHROME, n=6)
    for i in range(6):
        x = 7.6 + i * 0.25
        col = CURTAIN if i % 2 == 0 else CURTAIN_D
        g.mesh(frus_geo(5, 0.2, 0.14, 5.4), (x, ry - 2.8, TUB_Z1 + 0.05 - 0.1 * (i % 2)), col, rot=(0, 2 * (i - 3), 0))
    for i in range(8):
        g.mesh(frus_geo(6, 0.09, 0.09, 0.05), (7.5 + i * 0.2, ry, TUB_Z1 + 0.05), CHROME, rot=(0, 0, 90))


def _sink(g):
    x, z = SINK_X, Z0
    g.mesh(frus_geo(8, 0.36, 0.26, 2.4), (x, 1.2, z + 0.75), PORC, sq=0.8)
    g.mesh(oval_geo([(2.35, 0.55, 0.45, 0.0), (2.95, 1.0, 0.82, 0.0)], 10), (x, 0, z + 0.9), PORC)
    g.mesh(oval_geo([(2.94, 0.62, 0.5, 0.0), (2.955, 0.62, 0.5, 0.0)], 10), (x, 0, z + 0.98), (200, 226, 244))
    g.strut((x, 2.95, z + 0.2), (x, 3.45, z + 0.2), 0.08, CHROME, n=6)
    g.strut((x, 3.45, z + 0.2), (x, 3.35, z + 0.65), 0.07, CHROME, n=6)
    for dx, col in ((-0.45, (230, 60, 60)), (0.45, (60, 120, 230))):
        g.mesh(frus_geo(6, 0.11, 0.11, 0.2), (x + dx, 3.05, z + 0.22), col)
    # toothbrush cup + soap on a little glass shelf under the mirror
    g.cbox((1.8, 0.08, 0.45), (x, 4.25, z + 0.25), (200, 236, 246), ch=0.03)
    g.mesh(frus_geo(6, 0.16, 0.2, 0.45), (x - 0.5, 4.52, z + 0.25), (60, 200, 170))
    g.strut((x - 0.55, 4.6, z + 0.25), (x - 0.65, 5.15, z + 0.28), 0.04, (255, 90, 90), n=4)
    g.strut((x - 0.45, 4.6, z + 0.25), (x - 0.35, 5.1, z + 0.3), 0.04, (60, 140, 255), n=4)
    g.cbox((0.4, 0.2, 0.26), (x + 0.45, 4.4, z + 0.25), (255, 170, 200), ch=0.08)


def _walls(out, mode):
    g = G(items=out)
    wc = _mix(PAINT, (60, 70, 130), 0.0)
    # back wall: segments around the door opening (outer slabs) - solid colour behind the tile/paint quads
    zb = Z0 - WT / 2
    for (a, b) in ((X0 - WT, DOOR_X0 - 0.25), (DOOR_X1 + 0.25, X1 + WT)):
        g.box((b - a, CEIL, WT), ((a + b) / 2, CEIL / 2, zb), PAINT, cast=False)
    g.box((DOOR_X1 - DOOR_X0 + 0.5, CEIL - DOOR_H - 0.25, WT), (DOOR_CX, (CEIL + DOOR_H + 0.25) / 2, zb), PAINT,
          cast=False)
    for x in (X0 - WT / 2, X1 + WT / 2):
        g.box((WT, CEIL, Z1 - Z0 + 2 * WT), (x, CEIL / 2, (Z0 + Z1) / 2), PAINT, cast=False)
    # tile + paint quads (back: segment by segment so the door opening stays open)
    def back_quads(a, b):
        w = b - a
        xc = (a + b) / 2
        out.append({'kind': 'quad', 'size': (w, TILE_H), 'img': _tile_img(w, TILE_H, 0.7, TILE_A, TILE_B, GROUT,
                    ('btile', round(w, 2)), border=(40, 120, 170)), 'tex_key': ('btile', round(w, 2)),
                    'm': trans(xc, TILE_H / 2, Z0 + 0.012), 'cast': False})
        out.append({'kind': 'quad', 'size': (w, CEIL - TILE_H), 'img': _paint_img(w, CEIL - TILE_H, ('bpaint', round(w, 2))),
                    'tex_key': ('bpaint', round(w, 2)), 'm': trans(xc, (CEIL + TILE_H) / 2, Z0 + 0.012), 'cast': False})
    back_quads(X0, DOOR_X0 - 0.25)
    back_quads(DOOR_X1 + 0.25, X1)
    w = DOOR_X1 - DOOR_X0 + 0.5
    out.append({'kind': 'quad', 'size': (w, CEIL - DOOR_H - 0.25), 'img': _paint_img(w, CEIL - DOOR_H, ('bpaint', 'top')),
                'tex_key': ('bpaint', 'top'), 'm': trans(DOOR_CX, (CEIL + DOOR_H + 0.25) / 2, Z0 + 0.012), 'cast': False})
    for x, yaw in ((X0 + 0.012, 90), (X1 - 0.012, -90)):
        wl = Z1 - Z0
        out.append({'kind': 'quad', 'size': (wl, TILE_H), 'img': _tile_img(wl, TILE_H, 0.7, TILE_A, TILE_B, GROUT,
                    ('btile', 'side'), border=(40, 120, 170)), 'tex_key': ('btile', 'side'),
                    'm': trans(x, TILE_H / 2, (Z0 + Z1) / 2) @ rot_y(yaw), 'cast': False})
        out.append({'kind': 'quad', 'size': (wl, CEIL - TILE_H), 'img': _paint_img(wl, CEIL - TILE_H, ('bpaint', 'side')),
                    'tex_key': ('bpaint', 'side'), 'm': trans(x, (CEIL + TILE_H) / 2, (Z0 + Z1) / 2) @ rot_y(yaw),
                    'cast': False})
    # skirting + tile cap rail
    for (a, b) in ((X0, DOOR_X0 - 0.25), (DOOR_X1 + 0.25, X1)):
        g.cbox((b - a, 0.18, 0.14), ((a + b) / 2, TILE_H, Z0 + 0.07), (40, 120, 170), ch=0.04, cast=False)
    for x in (X0 + 0.07, X1 - 0.07):
        g.cbox((0.14, 0.18, Z1 - Z0), (x, TILE_H, (Z0 + Z1) / 2), (40, 120, 170), ch=0.04, cast=False)
    # floor (checker) + ceiling
    fw, fd = X1 - X0, Z1 - Z0 + 6
    g.box((fw + 2 * WT, 0.3, fd), ((X0 + X1) / 2, -0.15, (Z0 + Z1 + 6) / 2), FLOOR_A, cast=False)
    out.append({'kind': 'quad', 'size': (fw, fd), 'img': _tile_img(fw, fd, 1.0, FLOOR_A, FLOOR_B, (200, 210, 226),
                ('bfloor',), checker=True, ppu=40), 'tex_key': ('bfloor',),
                'm': trans((X0 + X1) / 2, 0.006, (Z0 + Z1 + 6) / 2) @ rot_x(-90), 'cast': False})
    g.box((fw + 2 * WT, 0.3, Z1 - Z0 + 2 * WT), ((X0 + X1) / 2, CEIL + 0.15, (Z0 + Z1) / 2), (250, 246, 236),
          cast=False)
    # door frame (trim) - stays; jagged splinters added by door_items after the kick
    for x in (DOOR_X0 - 0.12, DOOR_X1 + 0.12):
        g.cbox((0.3, DOOR_H + 0.25, 0.55), (x, (DOOR_H + 0.25) / 2, Z0 - 0.1), TRIM, ch=0.07, cast=False)
    g.cbox((DOOR_X1 - DOOR_X0 + 0.6, 0.3, 0.55), (DOOR_CX, DOOR_H + 0.12, Z0 - 0.1), TRIM, ch=0.07, cast=False)
    g.box((DOOR_X1 - DOOR_X0, 0.06, 0.6), (DOOR_CX, 0.03, Z0 - 0.15), (190, 150, 110), cast=False)   # threshold


def _fixtures(out, mode):
    g = G(items=out)
    night = mode == 'night'
    _toilet(g)
    _tub(g)
    _sink(g)
    # mirror + frame + vanity light bar
    x = SINK_X
    g.cbox((2.3, 3.0, 0.16), (x, 6.0, Z0 + 0.08), (60, 170, 190), ch=0.08)
    out.append({'kind': 'quad', 'size': (2.0, 2.7), 'img': _mirror_img(mode), 'tex_key': ('bmirror', mode),
                'm': trans(x, 6.0, Z0 + 0.17), 'cast': False, 'unlit': not night, 'emit': 0.0 if night else 0.25})
    g.cbox((2.4, 0.3, 0.3), (x, 7.75, Z0 + 0.2), CHROME_D, ch=0.06)
    for i in range(3):
        g.mesh(rock_geo(60 + i, 1, 0.0, (0.2, 0.2, 0.2)), (x - 0.75 + 0.75 * i, 7.75, Z0 + 0.45),
               (255, 246, 210) if not night else (110, 110, 120), emit=0.0 if night else 1.0, cast=False)
    # frosted window above the tub
    wx, wy = 6.1, 6.5
    g.cbox((2.4, 1.9, 0.2), (wx, wy, Z0 + 0.06), TRIM, ch=0.06)
    out.append({'kind': 'quad', 'size': (2.0, 1.55), 'img': _window_img(mode), 'tex_key': ('bwin', mode),
                'm': trans(wx, wy, Z0 + 0.17), 'cast': False, 'unlit': True, 'emit': 0.6 if not night else 0.5})
    g.cbox((2.6, 0.14, 0.4), (wx, wy - 1.0, Z0 + 0.2), TRIM, ch=0.04)
    g.mesh(frus_geo(6, 0.2, 0.26, 0.45), (wx - 0.7, wy - 0.7, Z0 + 0.22), (255, 120, 60))   # little plant pot
    for i in range(4):
        g.mesh(rock_geo(70 + i, 0, 0.15, (0.18, 0.32, 0.18)), (wx - 0.75 + 0.12 * (i - 1.5), wy - 0.25, Z0 + 0.22),
               (70, 190, 90), rot=(i * 40, 0, (i - 1.5) * 14))
    # hand towel ring between sink and toilet
    tx = -0.25
    g.mesh(ring_geo(10, 0.32, 0.32, 0.07, 0.07), M=trans(tx, 4.75, Z0 + 0.25) @ rot_x(90), color=CHROME)
    g.cbox((0.7, 1.3, 0.16), (tx, 4.05, Z0 + 0.3), TOWEL, ch=0.12)
    g.cbox((0.72, 0.14, 0.18), (tx, 3.6, Z0 + 0.31), TOWEL_D, ch=0.05)
    # toilet paper holder (left of the toilet, low)
    px = TX - 1.6
    g.cbox((0.3, 0.3, 0.3), (px, 2.3, Z0 + 0.15), CHROME, ch=0.06)
    g.mesh(frus_geo(10, 0.34, 0.34, 0.55), (px, 2.05, Z0 + 0.5), (255, 255, 255), rot=(0, 0, 90))
    g.cbox((0.5, 0.9, 0.04), (px, 1.65, Z0 + 0.85), (250, 250, 250), ch=0.01, rot=(0, -8, 0))
    # big bath towel on a bar on the right wall
    g.strut((X1 - 0.25, 5.2, -1.6), (X1 - 0.25, 5.2, 0.8), 0.06, CHROME, n=6)
    g.cbox((0.24, 3.0, 2.0), (X1 - 0.3, 3.85, -0.4), TOWEL2, ch=0.12)
    g.cbox((0.26, 0.2, 2.02), (X1 - 0.31, 3.0, -0.4), (250, 250, 240), ch=0.06)
    # bath mat + small round rug
    g.cbox((3.4, 0.06, 1.6), (6.0, 0.03, -1.0), MAT, ch=0.02, cast=False)
    for i in range(6):
        g.cbox((0.1, 0.07, 1.6), (4.5 + 0.6 * i, 0.04, -1.0), _sh(MAT, 0.85), ch=0.01, cast=False)
    g.mesh(frus_geo(12, 1.2, 1.2, 0.05), (-3.2, 0.03, 1.8), (255, 200, 80), cast=False)
    # small trash can + plunger (comedy) by the toilet
    g.mesh(frus_geo(8, 0.34, 0.42, 0.9), (-0.45, 0.45, Z0 + 0.7), (90, 190, 120))
    g.strut((3.0, 0.0, -1.0), (2.9, 2.0, -1.2), 0.05, WOOD_D, n=5)
    g.mesh(frus_geo(8, 0.36, 0.18, 0.35), (3.0, 0.16, -1.0), (220, 40, 50))
    # ceiling lamp (flush dome)
    lc = (255, 246, 220) if not night else (120, 124, 140)
    g.mesh(frus_geo(10, 1.1, 0.7, 0.4), (1.0, CEIL - 0.2, 0.5), lc, emit=0.0 if night else 1.0, cast=False)
    g.mesh(frus_geo(10, 0.7, 0.7, 0.1), (1.0, CEIL - 0.42, 0.5), lc, emit=0.0 if night else 1.0, cast=False)


def _outside(out):
    """Sunny scrap of street beyond the door (day only): pavement, kerb, road, two toy facades, a tree."""
    g = G(items=out)
    g.box((40, 0.3, 40), (-4.0, -0.15, -26.0), (214, 210, 200), cast=False)
    g.box((40, 0.05, 10), (-4.0, 0.0, -22.0), (96, 100, 114), cast=False)
    for x in np.arange(-22, 16, 4.5):
        g.box((1.6, 0.06, 0.25), (x, 0.03, -22.0), (255, 214, 60), cast=False)
    cols = [(226, 92, 70), (110, 170, 230), (250, 200, 80), (150, 110, 200)]
    for i, x in enumerate(np.arange(-24, 18, 9.0)):
        h = 14 + 5 * ((i * 3) % 4)
        g.cbox((8.4, h, 6), (x, h / 2, -33.0), cols[i % 4], ch=0.2, cast=False)
        for fy in np.arange(4.0, h - 2, 3.4):
            for fx in (-2.4, 0, 2.4):
                g.box((1.3, 1.6, 0.1), (x + fx, fy, -29.95), (170, 220, 255), cast=False)
    for x in (-10.0, 2.0):
        g.strut((x, 0, -16.5), (x, 3.2, -16.5), 0.25, (128, 88, 58), n=6)
        g.mesh(rock_geo(88 + int(x), 1, 0.12, (2.0, 1.9, 2.0)), (x, 4.6, -16.5), (80, 180, 80))


def _static(mode):
    key = ('static', mode)
    if key not in _C:
        out = []
        _walls(out, mode)
        _fixtures(out, mode)
        if mode == 'day':
            _outside(out)
        _C[key] = out
    return _C[key]


# ================================================================ clock
def clock_items(hour=7, minute=52, alarm=0.0, center=None, scale=1.0):
    cx, cy, cz = BATH['clock'] if center is None else center
    on = alarm > 0.5
    out = []
    g = G(trans(cx, cy, cz) @ scale_m(scale) @ trans(-cx, -cy, -cz), items=out)
    if scale != 1.0:                                   # standing alarm clock: little feet
        for sx in (-1, 1):
            g.mesh(frus_geo(5, 0.12, 0.08, 0.35), (cx + sx * 0.55, cy - 0.98, cz + 0.11), INK, rot=(0, 0, sx * 20))
    g.mesh(frus_geo(12, 0.95, 0.95, 0.22), (cx, cy, cz + 0.11), (230, 60, 60) if on else (60, 110, 210),
           rot=(0, 90, 0), emit=0.6 * alarm)
    out.append({'kind': 'quad', 'size': (1.62 * scale, 1.62 * scale), 'img': _clock_img(on), 'tex_key': ('bclock', on),
                'm': trans(cx, cy, cz + 0.23 * scale), 'cast': False, 'emit': 0.8 * alarm})
    for ang, L, w in ((((hour % 12) + minute / 60.0) * 30, 0.45, 0.09), (minute * 6, 0.68, 0.06)):
        M = trans(cx, cy, cz + 0.26 * scale) @ rot_z(-ang) @ trans(0, L * scale / 2, 0) @ scale_m(scale)
        out.append(SL._mi(cbox_geo(w, L, 0.03, ch=0.01), M, INK if not on else (255, 255, 255), cast=False))
    for sx in (-1, 1):                                 # twin bells on top (alarm clock read)
        g.mesh(frus_geo(8, 0.34, 0.12, 0.3), (cx + sx * 0.55, cy + 0.98, cz + 0.11), BRASS, rot=(0, 0, -sx * 28))
    if alarm > 0.02:
        out.append(sprite((cx, cy, cz + 0.5 * scale), 5.0 * scale, (255, 40, 40), alpha=0.55 * alarm))
        # shake lines
        for sx in (-1, 1):
            for j in range(3):
                a = math.radians(sx * (30 + 20 * j))
                p = (cx + scale * (sx * 1.35 * abs(math.sin(a)) + sx * 0.25), cy + scale * 0.9 * math.cos(a), cz + 0.3 * scale)
                out.append(SL._mi(cbox_geo(0.08, 0.5, 0.03, ch=0.01), trans(*p) @ rot_z(-math.degrees(a)) @ scale_m(scale),
                                  (255, 60, 60), emit=1.0 * alarm, cast=False))
    return out


# ================================================================ door
def _door_leaf(g, M, col=WOOD, planks=True):
    """Door leaf in local frame M (origin = leaf centre)."""
    d = g.sub(M)
    d.cbox((DOOR_W, DOOR_H - 0.06, DOOR_T), (0, 0, 0), col, ch=0.06)
    for (px, py) in ((-0.62, 1.5), (0.62, 1.5), (-0.62, -1.5), (0.62, -1.5)):
        for s in (1, -1):
            d.cbox((0.95, 2.3, 0.1), (px, py, s * (DOOR_T / 2 + 0.02)), WOOD_L, ch=0.05)
    for s in (1, -1):
        d.mesh(rock_geo(91, 1, 0.0, (0.16, 0.16, 0.16)), (DOOR_W / 2 - 0.35, -0.3, s * (DOOR_T / 2 + 0.18)), BRASS)
        d.cbox((0.12, 0.12, 0.2), (DOOR_W / 2 - 0.35, -0.3, s * (DOOR_T / 2 + 0.06)), BRASS, ch=0.03)
    # a little hanging sign on the inside ("knock!" style, generic)
    d.cbox((0.9, 0.5, 0.05), (0, 2.4, DOOR_T / 2 + 0.06), (255, 255, 255), ch=0.02)
    d.cbox((0.6, 0.1, 0.06), (0, 2.44, DOOR_T / 2 + 0.07), (60, 150, 230), ch=0.02)


def door_kick_k(t, t_kick):
    if t_kick is None or t < t_kick:
        return 0.0
    return _ss(0.0, 0.6, t - t_kick)


def door_items(t=0.0, t_kick=None, open=0.0):
    out = []
    g = G(items=out)
    zc = Z0 - 0.1
    hx = DOOR_X0 + 0.06                                 # hinge line (left side)
    if t_kick is None or t < t_kick:
        a = 95.0 * _cl(open)
        M = trans(hx, DOOR_H / 2, zc) @ rot_y(a) @ trans(DOOR_W / 2, 0, 0)
        _door_leaf(g, M)
        for y in (1.2, DOOR_H - 1.2):
            g.cbox((0.12, 0.6, 0.3), (hx - 0.04, y, zc), CHROME_D, ch=0.03)
        return out
    tau = t - t_kick
    # -- main slab: blasts outward (-Z), flips flat on its back, lands, slides
    flip = 92.0 * _ss(0.0, 0.42, tau)
    zz = zc - 15.0 * (1 - math.exp(-tau * 2.1))
    yb = DOOR_H / 2 + 2.6 * tau - 16.0 * tau * tau
    lo = DOOR_T / 2 + 0.02 + (DOOR_H / 2) * abs(math.cos(math.radians(flip)))
    bounce = 0.35 * abs(math.sin(tau * 14.0)) * math.exp(-tau * 6.0) if yb < lo else 0.0
    y = max(yb, lo) + bounce
    xx = DOOR_CX + 0.8 * (1 - math.exp(-tau * 2.0))
    M = trans(xx, y, zz) @ rot_y(12.0 * _ss(0, 0.8, tau)) @ rot_x(-flip) @ rot_z(6 * _ss(0, 0.5, tau))
    _door_leaf(g, M)
    # -- two planks ripped off the hinge edge + hinge plates + knob
    r = _rng(17, 1)
    for i in range(2):
        v = (r.uniform(-4, -1.5), r.uniform(5, 9), r.uniform(-14, -8))
        p0 = (hx + 0.2 + 0.25 * i, 2.0 + 3.0 * i, zc)
        q, rest = _ballistic(p0, v, tau, g=24.0, rest=0.3, floor=0.12)
        sp = 1 - math.exp(-tau * 3.0) if not rest else 1.0
        M = trans(*q) @ rot_y(r.uniform(-40, 40) * sp) @ rot_x(r.uniform(60, 110) * sp) @ rot_z(r.uniform(-90, 90) * sp)
        g.mesh(cbox_geo(0.34, 3.0, 0.16, ch=0.04), M=M, color=WOOD_D if i else WOOD)
    for i, y0 in enumerate((1.2, DOOR_H - 1.2)):
        v = (r.uniform(-3, 3), r.uniform(4, 8), r.uniform(-12, 4))
        q, _ = _ballistic((hx, y0, zc), v, tau, g=26.0, floor=0.06)
        g.mesh(cbox_geo(0.14, 0.6, 0.3, ch=0.03), M=trans(*q) @ rot_x(700 * min(tau, 0.6)) @ rot_z(300 * min(tau, 0.6)),
               color=CHROME_D)
    # -- splinters (30% fly back into the room toward the cameras)
    for i in range(34):
        rr = _rng(19, i)
        back = rr.random() < 0.3
        sp = rr.uniform(6, 16)
        a = rr.uniform(-1.1, 1.1)
        el = rr.uniform(-0.1, 0.9)
        dz = 1.0 if back else -1.0
        v = (math.sin(a) * sp * 0.8, math.sin(el) * sp * 0.7 + 2.0, dz * math.cos(a) * sp)
        p0 = (DOOR_CX + rr.uniform(-1.3, 1.3), rr.uniform(0.8, 6.0), zc + dz * 0.2)
        q, rest = _ballistic(p0, v, tau, g=24.0, rest=0.3, floor=0.04)
        L = rr.uniform(0.6, 1.4)
        spin = 1.0 if not rest else 0.0
        tt = min(tau, 0.9)
        M = (trans(*q) @ rot_y(rr.uniform(0, 360) + spin * 500 * tt) @ rot_x(rr.uniform(0, 360) + spin * 800 * tt)
             @ (rot_z(90) if rest else I4))
        g.mesh(frus_geo(4, rr.uniform(0.09, 0.17), 0.0, L), M=M, color=(WOOD, WOOD_L, WOOD_D)[i % 3], cast=False)
    # -- jagged leftovers on the frame + hinge stubs
    for i, y0 in enumerate((0.8, 1.6, 2.9, 4.4, 5.6, 6.5)):
        rr = _rng(23, i)
        g.mesh(frus_geo(3, 0.1, 0.0, rr.uniform(0.3, 0.6)), (hx + 0.06, y0, zc), WOOD_L, rot=(90, 0, -90 + rr.uniform(-25, 25)))
        g.mesh(frus_geo(3, 0.1, 0.0, rr.uniform(0.3, 0.6)), (DOOR_X1 - 0.06, y0 + 0.3, zc), WOOD_L,
               rot=(-90, 0, 90 + rr.uniform(-25, 25)))
    # -- dust burst in the frame + daylight shaft into the room
    out.extend(dust_puff((DOOR_CX, 0.6, zc + 0.9), tau, scale=1.1, seed=5, color=(250, 236, 210), n=7, alpha=0.6))
    out.extend(dust_puff((DOOR_CX - 1.2, 3.6, zc + 0.3), tau - 0.04, scale=0.8, seed=6, color=(255, 240, 214), n=5, alpha=0.55))
    k = _ss(0.0, 0.25, tau)
    if k > 0:
        out.append({'kind': 'quad', 'size': (DOOR_W + 0.4, 7.5), 'img': _shaft_img(), 'tex_key': ('bshaft',),
                    'm': trans(DOOR_CX + 0.4, 0.02, Z0 + 3.7) @ rot_x(-90), 'blend': 'add', 'unlit': True,
                    'alpha': 0.55 * k, 'cast': False, 'emit': 1.0})
        out.append(sprite((DOOR_CX, 3.2, Z0 - 1.0), 9.0, (255, 244, 210), alpha=0.5 * k))
    return out


def _shaft_img():
    def f():
        W, H = 64, 256
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        a = np.zeros((H, W, 4), np.uint8)
        y = np.linspace(1, 0, H)[:, None]
        x = np.abs(np.linspace(-1, 1, W))[None, :]
        al = (y ** 0.7) * np.clip(1.15 - x ** 4, 0, 1)
        a[..., 0], a[..., 1], a[..., 2] = 255, 244, 200
        a[..., 3] = (al * 255).astype(np.uint8)
        return Image.fromarray(a, 'RGBA')
    return _tex('bshaft', f)


# ================================================================ phone (S09)
def phone_items(pos, yaw=0.0, glow=1.0, screen='on'):
    x, y, z = pos
    M = trans(x, y + P.PHONE_D / 2, z) @ rot_y(yaw) @ rot_x(-90) @ trans(0, -(P.PHONE_H / 2 - P.PHONE_GRIP), 0)
    out = list(P.prop('phone', m=M, screen=screen, color='navy'))
    if glow > 0:
        col = (150, 210, 255)
        out.append(sprite((x, y + 0.5, z), 3.2, col, alpha=0.7 * glow))
        out.append(sprite((x, y + 0.3, z), 1.4, (230, 245, 255), alpha=0.8 * glow))
        out.append({'kind': 'quad', 'size': (5.0, 5.0), 'img': P._radial('glow', col), 'tex_key': ('sl_glow', col),
                    'm': trans(x, y + 0.02, z) @ rot_x(-90), 'blend': 'add', 'unlit': True, 'alpha': 0.75 * glow,
                    'cast': False, 'emit': 1.0})
    return out


def phone_slide_pos(k):
    a, b = (np.array(p, float) for p in BATH['phone_slide'])
    k = _cl(k)
    return tuple(float(v) for v in a + (b - a) * k)


# ================================================================ main entry
def bath_items(t=0.0, mode='day', t_kick=None, alarm=0.0, clock=(7, 52), door=True, outside=True):
    mode = 'night' if mode == 'night' else 'day'
    items = list(_static(mode))
    if not outside and mode == 'day':
        items = items[:len(_static_no_out())]
    items += clock_items(clock[0], clock[1], alarm)
    items += clock_items(clock[0], clock[1], alarm, center=BATH['tank_clock'], scale=0.5)
    if door:
        items += door_items(t, t_kick)
    return items


def _static_no_out():
    key = ('static_no', 'day')
    if key not in _C:
        out = []
        _walls(out, 'day')
        _fixtures(out, 'day')
        _C[key] = out
    return _C[key]


# ================================================================ looks
SKY_DAY = {'top': (70, 150, 245), 'horizon': (200, 232, 255), 'bottom': (180, 210, 240)}
SKY_NIGHT = {'top': (8, 12, 30), 'horizon': (20, 30, 70), 'bottom': (10, 14, 30), 'stars': 0.6}
LIGHT_DAY = {'dir': (0.35, -1.0, -0.55), 'ambient': 0.66, 'key': 0.44, 'color': (255, 246, 226),
             'ambient_color': (255, 244, 232)}
LIGHT_NIGHT = {'dir': (-0.3, -1.0, -0.4), 'ambient': 0.42, 'key': 0.3, 'color': (120, 150, 255),
               'ambient_color': (96, 120, 210)}
POST_DAY = {'bloom': 0.38, 'vignette': 0.24, 'grade': (255, 250, 240), 'saturation': 1.14}
POST_NIGHT = {'bloom': 0.7, 'vignette': 0.48, 'grade': (190, 210, 255), 'saturation': 1.1}


def bath_look(mode='day', center=None, radius=14, strength=None):
    night = mode == 'night'
    return {'sky': dict(SKY_NIGHT if night else SKY_DAY), 'light': dict(LIGHT_NIGHT if night else LIGHT_DAY),
            'post': dict(POST_NIGHT if night else POST_DAY),
            'shadows': {'strength': (0.3 if night else 0.32) if strength is None else strength, 'radius': radius,
                        'soft': 1.3, 'center': tuple(center) if center is not None else BATH['seat']}}


# ================================================================ landmarks / cams
BATH = {
    'seat': (TX, SEAT_TOP, TZ - 0.05), 'seat_y': SEAT_TOP, 'yaw': 0.0,
    'toilet': (TX, 0.0, TZ), 'toilet_base': (TX, 0.0, TZ + 0.62), 'bowl': (TX, 1.35, TZ),
    'tank': (TX, 3.0, -4.5),
    'tub': ((TUB_X0 + TUB_X1) / 2, TUB_FLOOR, (TUB_Z0 + TUB_Z1) / 2),
    'tub_in': (TUB_X0 + 2.0, TUB_FLOOR + 0.35, (TUB_Z0 + TUB_Z1) / 2),
    'tub_rim': (TUB_X0, TUB_X1, TUB_Z1, TUB_RIM),
    'tub_edge': (5.6, TUB_RIM, TUB_Z1 - 0.15), 'tub_edge_y': TUB_RIM,
    'sink': (SINK_X, 2.95, Z0 + 0.9), 'mirror': (SINK_X, 6.0, Z0 + 0.17),
    'door': (DOOR_CX, 0.0, Z0 - 0.1), 'door_hinge': (DOOR_X0 + 0.06, 0.0, Z0 - 0.1),
    'exit_path': [(TX + 0.2, 0.0, -0.8), (DOOR_CX + 0.3, 0.0, -1.6), (DOOR_CX, 0.0, Z0 + 0.4), (DOOR_CX, 0.0, -9.0),
                  (DOOR_CX + 2.0, 0.0, -18.0)],
    'clock': (TX, 7.45, Z0 + 0.02),
    'tank_clock': (TX + 0.78, 4.32 + 0.6, -4.35),
    'phone_slide': ((-0.9, 0.0, 3.4), (TX - 0.1, 0.0, TZ + 1.3)),
    'floor_front': (0.0, 0.0, 3.5),
    'window': (6.1, 6.5, Z0 + 0.17),
    'floor_y': 0.0, 'ceil_y': CEIL,
}


def _seated(pos):
    return toon.sit({'pos': pos, 'yaw': 0.0}, seat_y=pos[1])


def _knee(style, pose, side='r'):
    pm = toon.part_matrices(style, pose)
    M, s = pm['thigh_' + side]
    c = M[:3, 3] - M[:3, 1] * s[1] / 2
    return tuple(float(v) for v in c)


_SP = _seated(BATH['seat'])
BATH['head'] = tuple(float(v) for v in toon.head_center('milo', _SP))
BATH['knee_r'] = _knee('milo', _SP)
_TP = _seated(BATH['tub_edge'])
BATH['tub_edge_head'] = tuple(float(v) for v in toon.head_center('milo', _TP))
BATH['tub_edge_knee_r'] = _knee('milo', _TP)

_H = BATH['head']
_K = BATH['knee_r']
_TK = BATH['tub_edge_knee_r']
CAMS = {
    'wide': {'pos': (1.6, 6.4, 13.0), 'target': (1.0, 3.2, -4.0), 'fov': 62},
    'medium': {'pos': (_H[0] - 0.6, _H[1] + 0.5, _H[2] + 9.0), 'target': (_H[0] + 0.2, _H[1] - 1.1, _H[2]), 'fov': 50},
    'knee': {'pos': (_K[0] + 1.2, _K[1] + 1.0, _K[2] + 3.4), 'target': (_K[0] - 0.05, _K[1] - 0.25, _K[2]), 'fov': 30},
    'tub': {'pos': (4.6, 6.0, 8.6), 'target': (5.6, 0.4, -3.4), 'fov': 54},
    'tub_edge': {'pos': (5.0, 4.6, 7.6), 'target': (5.7, 3.0, -2.2), 'fov': 54},
    'door': {'pos': (-1.2, 4.2, 5.6), 'target': (-4.6, 3.0, -6.0), 'fov': 56},
    'low': {'pos': (-1.6, 0.55, 6.2), 'target': (TX - 0.2, 1.3, TZ), 'fov': 54},
    'face_alarm': {'pos': (_H[0] - 0.2, _H[1] + 0.3, _H[2] + 7.0), 'target': (_H[0] + 0.3, _H[1] - 0.6, _H[2]),
                   'fov': 38},
    'face': {'pos': (_H[0] + 0.2, _H[1] + 0.05, _H[2] + 4.4), 'target': (_H[0], _H[1] - 0.9, _H[2]), 'fov': 36},
    'clock': {'pos': (TX, 6.5, 2.0), 'target': (TX, 7.2, Z0), 'fov': 40},
}


if __name__ == '__main__':
    import time
    t0 = time.time()
    a = bath_items(0.3)
    print('bath day', len(a), f'{time.time() - t0:.2f}s')
    print('kick', len(bath_items(0.5, t_kick=0.3)), 'night', len(bath_items(0, 'night')))
    print({k: v for k, v in BATH.items() if k in ('head', 'knee_r', 'tub_edge_knee_r')})
