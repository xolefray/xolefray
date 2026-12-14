"""props_tw.py - faceted props + FX for "Why does your eye randomly start twitching?" (low-poly, flat-shaded).

Every function returns a list of engine items and is a pure function of its arguments (t in seconds since the
event, k = progress 0..1; seeded RNG per object, never hash()). World units: a toon person is ~5.3 tall.
`m=` (a 4x4) overrides pos/rot; `scale` multiplies. Props never call toon landmarks: pass a hand / mouth frame
or world point in. No logos or brand names anywhere (generic words only: MILK, CEREAL, ...).
See briefs/API_TWITCH_props.md for the digest; sheet: python3 tests/props/twitch_props_sheet.py

PROPS   energy_can, energy_cans_group, milk_carton, banana, banana_bunch, banana_swallow, yogurt_cup, cereal_box,
        shopping_basket, napkin_tape, black_suv, suv_door_point, grab_arms, yacht, sea, briefcase, cash_stack,
        flagpole_flag, water_bottle, roses_bouquet, golf_club, big_suitcase
FX      milk_burst, yogurt_explosion, flying_boxes, tire_smoke, skid_marks, explosion, blinker_arrow,
        blinker_cue, click_ring, blush_glow, impact_star, door_splinters
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m
import toon as T
import props as P
import fx_ss as FX
import props_leg as PL
from props_leg import (_rng, _v, _unit, _clamp, _mix, _M, _pt, _sc, _mesh, _gem, _bar, _flat, _tquad, _bb, _glow,
                       _blob, _frame_to, _seg_frame, _font, _cache, _ease_out, _back, dust_puff)

# ----------------------------------------------------------------- palette
CAN_G = (60, 235, 70)
CAN_G_D = (20, 120, 40)
ALU = (205, 212, 222)
ALU_D = (130, 136, 148)
MILK_W = (250, 250, 248)
MILK_B = (40, 120, 235)
MILK_SH = (226, 234, 245)
BAN_Y = (255, 222, 50)
BAN_Y2 = (240, 196, 30)
BAN_TIP = (92, 64, 30)
BAN_STEM = (120, 150, 50)
YOG = [(255, 90, 160), (90, 220, 170), (255, 210, 50), (80, 170, 255), (180, 110, 255), (255, 140, 50)]
CEREAL = [(235, 50, 50), (40, 120, 240), (255, 196, 30), (150, 70, 220)]
BASKET = (220, 36, 50)
BASKET_D = (150, 20, 34)
NAPKIN = (22, 22, 26)
TAPE_G = (168, 172, 178)
SUV = (26, 28, 34)
SUV_HI = (58, 62, 74)
GLASS_T = (36, 46, 64)
TIRE = (18, 18, 20)
HUB = (150, 156, 166)
HULL = (250, 250, 252)
HULL_B = (30, 60, 140)
WIN_B = (40, 70, 120)
SEA = (40, 140, 220)
SEA_HI = (120, 200, 250)
FIRE_Y = (255, 236, 80)
FIRE_O = (255, 140, 20)
FIRE_R = (230, 50, 20)
SMOKE = (70, 66, 70)
CASE = (60, 40, 30)
CASE_D = (36, 24, 18)
GOLD = (240, 190, 60)
CASH = (70, 170, 70)
CASH_L = (170, 230, 150)
FLAG_R = (220, 30, 40)
POLE = (196, 200, 210)
WATER = (90, 170, 255)
WATER_D = (30, 90, 220)
ROSE = (215, 20, 40)
ROSE_D = (140, 8, 24)
LEAF = (50, 160, 60)
PAPER = (120, 210, 120)
RIBBON = (255, 120, 180)
STEEL = (200, 206, 216)
SUITCASE = (120, 30, 50)
ARROW = (255, 140, 0)
ARROW_HI = (255, 200, 60)
BLUSH = (255, 110, 170)
INK = (24, 22, 28)


def _loft(key, rings, shape=('ngon', 8), caps=(True, True)):
    return T._loft(('tw',) + (key if isinstance(key, tuple) else (key,)), rings, shape=shape, caps=caps)


def _box(M, size, color, bevel=True, **kw):
    it = {'kind': 'box', 'size': tuple(float(s) for s in size), 'color': tuple(int(c) for c in color[:3]),
          'bevel': bevel, 'm': M}
    it.update(kw)
    return it


def _rloft(key, rings):
    """Faceted closed mesh through rings of explicit 3D points (equal counts, convex overall). Cached."""
    key = ('tw_rl',) + (key if isinstance(key, tuple) else (key,))
    g = T._GEO.get(key)
    if g is not None:
        return g
    n = len(rings[0])
    verts = [p for r in rings for p in r]
    faces = []
    for j in range(len(rings) - 1):
        for i in range(n):
            faces.append([j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i])
    faces.append(list(range(n)))
    faces.append([(len(rings) - 1) * n + i for i in range(n)])
    g = T._orient(key, verts, faces)
    T._GEO[key] = g
    return g


def _extrude(key, prof, w):
    """Convex 2D profile [(x, y)] extruded along z (-w/2..w/2)."""
    return _rloft(('ex', key), [[(x, y, -w / 2) for x, y in prof], [(x, y, w / 2) for x, y in prof]])


def _disc(M, r, color, **kw):
    return T._mesh(T._disc_geo(), M @ scale_m(r, r, 0.01), color, **kw)


def _floor_disc(p, r, color, rz=None, yaw=0.0, lift=0.012, **kw):
    rz = r if rz is None else rz
    return T._mesh(T._disc_geo(), trans(p[0], p[1] + lift, p[2]) @ rot_y(yaw) @ rot_x(-90) @ scale_m(r, rz, 0.01),
                   color, cast=False, **kw)


def _ballistic(p0, v, t, g, floor, rest_h=0.0):
    """Position at t and (landed?, t_land) for a ballistic point that stops on y = floor + rest_h."""
    h = p0[1] - (floor + rest_h)
    tl = (v[1] + math.sqrt(max(0.0, v[1] ** 2 + 2 * g * max(0.0, h)))) / g
    tt = min(t, tl)
    q = p0 + v * tt + np.array([0, -0.5 * g * tt * tt, 0])
    if t >= tl:
        q[1] = floor + rest_h
    return q, t >= tl, tl


def _sheet_img(key, size, draw):
    def make():
        im = Image.new('RGBA', size, (0, 0, 0, 0))
        draw(ImageDraw.Draw(im), im)
        return im
    return _cache(('tw', key), make)


def _bolt_poly(cx, cy, s):
    return [(cx + x * s, cy + y * s) for x, y in
            ((0.15, -1.0), (-0.55, 0.12), (-0.05, 0.12), (-0.25, 1.0), (0.55, -0.2), (0.05, -0.2), (0.35, -1.0))]


# ================================================================= energy can
def _bolt_img():
    def d(dr, im):
        dr.polygon(_bolt_poly(64, 128, 118), fill=(20, 24, 20, 255))
        dr.polygon(_bolt_poly(64, 128, 96), fill=(255, 240, 60, 255))
    return _sheet_img('bolt', (128, 256), d)


def energy_can(pos=None, rot=(0, 0, 0), scale=1.0, m=None, state='closed', crush=1.0):
    """Neon-green can 0.72 tall (origin = centre, axis +Y), black/yellow bolt on 3 sides.
    state 'closed' | 'open' (tab up + dark mouth) | 'crushed' (crush 0..1 squashes + crumples it)."""
    M = _M(pos, rot, scale, m)
    r, h = 0.25, 0.36
    out = []
    if state == 'crushed':
        k = round(_clamp(crush), 2)
        hh = h * (1 - 0.45 * k)
        tw = 14 * k
        M = M @ rot_z(tw * 0.5)
        rings = [(-hh, r * 0.92, r * 0.92), (-hh + 0.06, r, r), (-hh * 0.35, r * (1 + 0.16 * k), r * (1 - 0.25 * k), 0.05 * k, 0),
                 (hh * 0.3, r * (1 - 0.22 * k), r * (1 + 0.18 * k), -0.05 * k, 0.03 * k), (hh - 0.06, r, r), (hh, r * 0.82, r * 0.82)]
        out.append(_mesh(_loft(('can_c', k), rings, ('rib', 10, 1 - 0.18 * k)), M, CAN_G))
        out.append(_mesh(_loft(('canrim_c', k), [(hh - 0.005, r * 0.83, r * 0.83), (hh + 0.03, r * 0.8, r * 0.8)], ('ngon', 10)), M, ALU))
        out.append(_tquad(M @ trans(0, -hh * 0.1, r * 1.12) @ rot_z(-8 * k), 0.24, 0.48 * (1 - 0.35 * k), _bolt_img(), 'tw_bolt'))
        out.append(_tquad(M @ rot_y(180) @ trans(0, -hh * 0.1, r * 1.12) @ rot_z(10 * k), 0.24, 0.48 * (1 - 0.35 * k), _bolt_img(), 'tw_bolt'))
        return out
    out.append(_mesh(_loft('can', [(-h, r * 0.86, r * 0.86), (-h + 0.04, r, r), (h - 0.05, r, r), (h, r * 0.84, r * 0.84)],
                           ('ngon', 10)), M, CAN_G))
    out.append(_mesh(_loft('canbot', [(-h - 0.012, r * 0.8, r * 0.8), (-h + 0.02, r * 0.87, r * 0.87)], ('ngon', 10)), M, ALU))
    out.append(_mesh(_loft('cantop', [(h - 0.01, r * 0.85, r * 0.85), (h + 0.03, r * 0.82, r * 0.82)], ('ngon', 10)), M, ALU))
    out.append(_mesh(_loft('canband', [(-h + 0.06, r * 1.01, r * 1.01), (-h + 0.12, r * 1.01, r * 1.01)], ('ngon', 10)), M, CAN_G_D))
    for yaw in (0, 120, 240):
        out.append(_tquad(M @ rot_y(yaw) @ trans(0, 0.02, r * 0.985), 0.2, 0.42, _bolt_img(), 'tw_bolt'))
    if state == 'open':
        out.append(_mesh(_loft('canhole', [(h + 0.025, 0.07, 0.045, 0, 0.1), (h + 0.035, 0.07, 0.045, 0, 0.1)], ('ngon', 6)), M, INK))
        out.append(_box(M @ trans(0, h + 0.07, -0.05) @ rot_x(-60), (0.1, 0.03, 0.16), ALU_D, bevel=False))
    else:
        out.append(_box(M @ trans(0, h + 0.04, -0.03), (0.1, 0.02, 0.15), ALU_D, bevel=False))
    return out


def energy_cans_group(pos, n=4, radius=0.9, scale=1.0, seed=0, crushed=(), open_=(), floor=None):
    """n cans around pos (on the floor y = pos[1] unless floor given), facing outward with random yaw/tilt.
    crushed / open_ = indices of crushed (lying) / open cans."""
    p = _v(pos)
    fy = p[1] if floor is None else floor
    out = []
    for i in range(n):
        r = _rng(seed, 3, i)
        a = 2 * math.pi * i / n + r.uniform(-0.3, 0.3) + 0.4
        q = p + np.array([math.cos(a) * radius, 0, math.sin(a) * radius])
        if i in crushed:
            out += energy_can((q[0], fy + 0.25 * scale, q[2]), (r.uniform(0, 360), 0, 90), scale, state='crushed')
        else:
            out += energy_can((q[0], fy + 0.38 * scale, q[2]), (r.uniform(-40, 40) - math.degrees(a) + 90, 0, r.uniform(-4, 4)),
                              scale, state='open' if i in open_ else 'closed')
    return out


# ================================================================= milk
def _milk_img():
    def d(dr, im):
        dr.rectangle((0, 0, 200, 220), fill=MILK_W + (255,))
        dr.rectangle((0, 60, 200, 160), fill=MILK_B + (255,))
        dr.text((100, 112), 'MILK', font=_font(54), fill=(255, 255, 255), anchor='mm')
        for x in (30, 100, 170):
            dr.ellipse((x - 14, 22, x + 14, 46), fill=MILK_B + (255,))
        dr.rectangle((0, 196, 200, 220), fill=MILK_B + (255,))
    return _sheet_img('milk', (200, 220), d)


def _gable_geo():
    w = 0.25
    return _rloft('gable', [[(-w, 0.0, -w), (w, 0.0, -w), (w, 0.0, w), (-w, 0.0, w)],
                            [(-0.02, 0.24, -w), (0.02, 0.24, -w), (0.02, 0.24, w), (-0.02, 0.24, w)]])


def milk_carton(pos=None, rot=(0, 0, 0), scale=1.0, m=None, squash=0.0):
    """Gable-top carton 0.95 tall, origin = bottom centre, label faces +-Z. squash 0..1 flattens it (burst)."""
    M = _M(pos, rot, scale, m)
    sq = _clamp(squash)
    M = M @ scale_m(1 + 0.5 * sq, 1 - 0.6 * sq, 1 + 0.5 * sq)
    out = [_box(M @ trans(0, 0.33, 0), (0.5, 0.66, 0.5), MILK_W),
           _mesh(_gable_geo(), M @ trans(0, 0.66, 0), MILK_SH),
           _box(M @ trans(0, 0.93, 0), (0.06, 0.08, 0.5), MILK_W, bevel=False),
           _box(M @ trans(0, 0.72, 0.18), (0.12, 0.05, 0.12), MILK_B)]
    for yaw in (0, 180, 90):
        out.append(_tquad(M @ rot_y(yaw) @ trans(0, 0.33, 0.256), 0.46, 0.5, _milk_img(), 'tw_milk'))
    return out


def milk_burst(pos, t, size=1.0, seed=0, carton=True, yaw=0.0):
    """Carton hits the floor at pos (floor point) at t=0: carton squashes + tips, white crown splash, flying
    droplets (0.9 s), a puddle that spreads and stays. t < 0 -> []."""
    if t < 0:
        return []
    p = _v(pos)
    out = []
    if carton:
        sq = _clamp(t / 0.08)
        tilt = 70 * _ease_out((t - 0.05) / 0.3) if t > 0.05 else 0
        out += milk_carton(m=trans(*p) @ rot_y(yaw) @ rot_z(tilt) @ scale_m(size), squash=0.55 * sq)
    # puddle
    g = _ease_out(t / 0.6)
    out.append(_floor_disc(p + np.array([0.25 * size, 0, 0.1 * size]), 1.25 * size * g, MILK_W, rz=1.0 * size * g, yaw=yaw + 20))
    for i in range(6):
        r = _rng(seed, 21, i)
        a = 2 * math.pi * i / 6 + r.uniform(-0.3, 0.3)
        d = size * r.uniform(0.9, 1.5) * g
        out.append(_floor_disc(p + np.array([math.cos(a) * d, 0, math.sin(a) * d]), size * r.uniform(0.18, 0.32) * g,
                               MILK_W, lift=0.014))
    # crown spikes
    if t < 0.4:
        u = t / 0.4
        hgt = size * 1.4 * math.sin(math.pi * min(1.0, u * 1.2))
        for i in range(12):
            a = 2 * math.pi * (i + 0.5) / 12
            lat = np.array([math.cos(a), 0, math.sin(a)])
            base = p + lat * size * (0.35 + 0.6 * u) + np.array([0, 0.05, 0])
            tip = base + _unit(np.array([0, 1.0, 0]) + lat * 0.8) * hgt * (0.7 + 0.3 * (i % 2))
            out.append(_bar(np.eye(4), base, tip, size * 0.09 * (1 - 0.5 * u) + 0.01, MILK_W if i % 2 else MILK_SH, n=5))
            out.append(_gem(trans(*tip), size * 0.11 * (1 - 0.4 * u), MILK_W))
        # central blob
        out.append(_gem(trans(*(p + np.array([0, 0.3 * size * math.sin(math.pi * u), 0]))) @ rot_y(30),
                        (size * 0.6 * (1 - u), size * 0.4 * (1 - u) + 0.02, size * 0.6 * (1 - u)), MILK_W))
    # droplets
    if t < 1.0:
        for i in range(18):
            r = _rng(seed, 23, i)
            a = r.uniform(0, 2 * math.pi)
            v = np.array([math.cos(a) * r.uniform(1.5, 4.0), r.uniform(4.0, 8.0), math.sin(a) * r.uniform(1.5, 4.0)]) * size
            q, land, _ = _ballistic(p + np.array([0, 0.2 * size, 0]), v, t, 18.0 * size, p[1])
            if land:
                continue
            rr = size * r.uniform(0.06, 0.12)
            out.append(_gem(trans(*q) @ rot_y(i * 40), (rr, rr * 1.3, rr), MILK_W))
    if t < 0.08:
        out.append(_glow(p + np.array([0, 0.4 * size, 0]), 3.0 * size, (255, 255, 255), 1 - t / 0.08))
    return out


# ================================================================= bananas
def _banana_geo(peeled=False):
    rings = []
    n = 9
    for i in range(n):
        u = i / (n - 1)
        y = -0.4 + 0.8 * u
        bend = 0.22 * (1 - (2 * u - 1) ** 2)
        rr = 0.085 * math.sin(math.pi * (0.08 + 0.84 * u)) ** 0.6 + 0.012
        rings.append((y, rr, rr, bend, 0))
    return _loft(('banana', peeled), rings, ('ngon', 5))


def banana(pos=None, rot=(0, 0, 0), scale=1.0, m=None, peeled=False):
    """One banana 0.8 long along local Y, curving toward +X, origin = middle. peeled -> pale cream flesh."""
    M = _M(pos, rot, scale, m)
    col = (250, 240, 200) if peeled else BAN_Y
    out = [_mesh(_banana_geo(), M, col)]
    if not peeled:
        out.append(_bar(M, (0.0, 0.38, 0), (-0.02, 0.5, 0), 0.03, BAN_STEM, n=5))
        out.append(_gem(M @ trans(0.0, -0.41, 0), 0.03, BAN_TIP))
        out.append(_mesh(_loft('banstripe', [(-0.2, 0.012, 0.09, 0.17, 0), (0.2, 0.012, 0.09, 0.17, 0)], ('ngon', 4)),
                         M @ trans(0.012, 0, 0), BAN_Y2))
    return out


def banana_bunch(pos=None, rot=(0, 0, 0), scale=1.0, m=None, n=5):
    """Hand of n bananas fanned around a brown crown at the origin (stems up, fruit curling down/out)."""
    M = _M(pos, rot, scale, m)
    out = [_bar(M, (0, -0.02, 0), (0, 0.22, 0), 0.07, BAN_STEM, n=6), _gem(M @ trans(0, 0.24, 0), 0.06, BAN_TIP)]
    for i in range(n):
        a = -50 + 100 * i / max(1, n - 1)
        out += banana(m=M @ rot_y(a) @ trans(0, -0.05, 0.08) @ rot_x(160) @ rot_z(-90) @ trans(0, -0.45, 0))
    return out


def banana_swallow(mouth, k, fwd=(0, 0, 1), scale=1.0, up=(0, 1, 0)):
    """Whole banana gulped like a pelican: mouth = world mouth point, fwd = face direction (head tipped back:
    pass the tilted face normal). k 0..1: banana slides in stem-first along -fwd, shrinking inside the head."""
    k = _clamp(k)
    if k >= 0.98:
        return []
    F = _frame_to(mouth, fwd, up)
    L = 0.8 * scale
    d = (0.45 - 1.05 * k) * L          # centre distance out of the mouth
    s = scale * (1 - 0.55 * max(0.0, k - 0.5) / 0.5)
    return banana(m=F @ trans(0, 0, d) @ rot_x(90) @ rot_z(180) @ scale_m(s))


# ================================================================= yogurt + cereal
def yogurt_cup(pos=None, rot=(0, 0, 0), scale=1.0, m=None, color=0, lid=True):
    """Bright tapered cup 0.42 tall (origin = bottom centre), colour band + foil lid. color = index or rgb."""
    M = _M(pos, rot, scale, m)
    c = YOG[color % len(YOG)] if isinstance(color, int) else color
    out = [_mesh(_loft('yog', [(0, 0.15, 0.15), (0.4, 0.21, 0.21), (0.42, 0.225, 0.225)], ('ngon', 8)), M, (252, 252, 250)),
           _mesh(_loft('yogband', [(0.1, 0.168, 0.168), (0.3, 0.198, 0.198)], ('ngon', 8)), M @ scale_m(1.04, 1, 1.04), c)]
    if lid:
        out.append(_mesh(_loft('yoglid', [(0.42, 0.23, 0.23), (0.45, 0.23, 0.23)], ('ngon', 8)), M, _mix(c, (255, 255, 255), 0.35)))
    else:
        out.append(_disc(M @ trans(0, 0.4, 0) @ rot_x(-90), 0.19, _mix(c, (255, 255, 255), 0.6)))
    return out


def _yog_splat(p, r, c, yaw):
    out = [_floor_disc(p, r, c, rz=r * 0.8, yaw=yaw)]
    for i in range(4):
        a = math.radians(yaw + i * 90 + 30)
        out.append(_floor_disc(p + np.array([math.cos(a) * r * 1.2, 0, math.sin(a) * r * 1.2]), r * 0.3, c, lift=0.014))
    return out


def yogurt_explosion(t, origin, dir=(0, 0, 1), n=36, size=1.0, seed=0, floor=0.0, spread=1.0, wall=None):
    """Dozens of cups blast out of origin (a fridge shelf point) along dir at t=0: flash + spinning cups that
    land and rest, yogurt globs, splats on the floor. wall = (point, normal) adds splats on a wall plane."""
    if t < 0:
        return []
    o = _v(origin)
    d = _unit(dir)
    e1, e2 = FX._perp(d)
    g = 16.0
    out = []
    for i in range(n):
        r = _rng(seed, 41, i)
        v = (d * r.uniform(3, 9) + e1 * r.uniform(-5, 5) * spread + e2 * r.uniform(-3, 3) * spread) * size + \
            np.array([0, r.uniform(3, 9) * size, 0])
        p0 = o + e1 * r.uniform(-0.8, 0.8) * size + np.array([0, r.uniform(-0.6, 0.6) * size, 0])
        q, land, tl = _ballistic(p0, v, t, g, floor)
        col = i % len(YOG)
        if land:
            R = rot_y(r.uniform(0, 360)) @ rot_x(90 if i % 3 else 0)
            q = q + np.array([0, 0.22 * size if i % 3 else 0, 0])
        else:
            R = rot_y(r.uniform(0, 360) + 700 * t) @ rot_x(r.uniform(300, 900) * t)
        out += yogurt_cup(m=trans(*q) @ R @ trans(0, -0.2, 0) @ scale_m(size * r.uniform(0.9, 1.15)), color=col, lid=bool(i % 4))
        if land and i % 2 == 0:
            gs = _ease_out((t - tl) / 0.15)
            out += _yog_splat(np.array([q[0], floor, q[2]]) + d * 0.3 * size, size * r.uniform(0.35, 0.6) * gs,
                              _mix(YOG[col], (255, 255, 255), 0.3), r.uniform(0, 360))
    # globs
    if t < 1.2:
        for i in range(16):
            r = _rng(seed, 43, i)
            v = (d * r.uniform(2, 7) + e1 * r.uniform(-6, 6) + e2 * r.uniform(-4, 4)) * size + np.array([0, r.uniform(4, 10) * size, 0])
            q, land, _ = _ballistic(o, v, t, g, floor)
            if not land:
                rr = size * r.uniform(0.1, 0.2)
                out.append(_gem(trans(*q) @ rot_y(i * 33), (rr, rr * 0.8, rr), _mix(YOG[i % 6], (255, 255, 255), 0.45)))
    if wall is not None and t > 0.1:
        wp, wn = _v(wall[0]), _unit(wall[1])
        F = _frame_to(wp, wn)
        gs = _ease_out((t - 0.1) / 0.12)
        for i in range(7):
            r = _rng(seed, 47, i)
            c = _pt(F, r.uniform(-3, 3) * size, r.uniform(-1.2, 2.0) * size, 0.02)
            rr = size * r.uniform(0.3, 0.6) * gs
            col = _mix(YOG[i % 6], (255, 255, 255), 0.3)
            out.append(_disc(trans(*c) @ PL.F_rot(F) @ rot_z(r.uniform(0, 90)), rr, col, cast=False))
            for j in range(3):
                a = r.uniform(0, 2 * math.pi)
                cj = c + (F[:3, 0] * math.cos(a) + F[:3, 1] * math.sin(a)) * rr * r.uniform(1.2, 1.6)
                out.append(_disc(trans(*cj) @ PL.F_rot(F), rr * r.uniform(0.2, 0.35), col, cast=False))
            out.append(_bar(np.eye(4), c - F[:3, 1] * rr * 0.5 + F[:3, 2] * 0.01, c - F[:3, 1] * rr * (1.4 + 0.8 * gs) + F[:3, 2] * 0.01,
                            rr * 0.12, col, n=4, cast=False))   # drip
    if t < 0.12:
        out.append(_glow(o, 6 * size, (255, 250, 240), 1 - t / 0.12))
    if t < 1.2:
        out += FX.puff(o, t, seed=seed, size=1.2 * size, color=(250, 245, 250))
    return out


_CEREAL_NAMES = ['CRUNCH', 'O-RINGS', 'FLAKES', 'POPS']


def _cereal_img(i):
    c = CEREAL[i % 4]
    def d(dr, im):
        dr.rectangle((0, 0, 200, 280), fill=c + (255,))
        dr.rectangle((0, 0, 200, 70), fill=_mix(c, (255, 255, 255), 0.25) + (255,))
        dr.text((100, 38), _CEREAL_NAMES[i % 4], font=_font(36 if len(_CEREAL_NAMES[i % 4]) < 7 else 30), fill=(255, 255, 255),
                anchor='mm', stroke_width=3, stroke_fill=INK)
        dr.ellipse((30, 150, 170, 250), fill=(255, 255, 255, 255), outline=INK + (255,), width=4)
        dr.chord((30, 150, 170, 250), 0, 180, fill=(250, 250, 255, 255))
        ring = [(255, 200, 40), (255, 90, 60), (90, 200, 90), (200, 120, 255), (60, 170, 255)]
        for k in range(9):
            x = 52 + (k % 5) * 24 + (k // 5) * 12
            y = 160 + (k // 5) * 22
            dr.ellipse((x - 12, y - 12, x + 12, y + 12), fill=ring[(k + i) % 5] + (255,), outline=INK + (255,), width=2)
            dr.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(255, 255, 255, 255))
        dr.polygon([(150, 80), (162, 108), (192, 110), (168, 128), (176, 156), (150, 140), (124, 156), (132, 128),
                    (108, 110), (138, 108)], fill=(255, 230, 60, 255), outline=INK + (255,))
    return _sheet_img(('cereal', i % 4), (200, 280), d)


def cereal_box(pos=None, rot=(0, 0, 0), scale=1.0, m=None, kind=0):
    """Colourful generic cereal box 0.78 x 1.1 x 0.3, origin = centre, art on +-Z. kind 0..3 = colourway."""
    M = _M(pos, rot, scale, m)
    c = CEREAL[kind % 4]
    out = [_box(M, (0.78, 1.1, 0.3), c)]
    for yaw in (0, 180):
        out.append(_tquad(M @ rot_y(yaw) @ trans(0, 0, 0.152), 0.74, 1.04, _cereal_img(kind), ('tw_cereal', kind % 4)))
    return out


def flying_boxes(t, origin, dir=(0, 0, 1), n=8, size=1.0, seed=0, floor=0.0, spread=1.0, spill=True):
    """Riot: cereal boxes hurled out of origin along dir at t=0, tumbling, then lying on the floor; spill bits."""
    if t < 0:
        return []
    o = _v(origin)
    d = _unit(dir)
    e1, e2 = FX._perp(d)
    out = []
    for i in range(n):
        r = _rng(seed, 51, i)
        t0 = r.uniform(0, 0.5)
        tt = t - t0
        if tt < 0:
            continue
        v = (d * r.uniform(3, 7) + e1 * r.uniform(-4, 4) * spread) * size + np.array([0, r.uniform(5, 9) * size, 0])
        p0 = o + e1 * r.uniform(-1.5, 1.5) * size + e2 * r.uniform(-0.3, 0.3) * size
        q, land, tl = _ballistic(p0, v, tt, 16.0, floor, 0.15 * size)
        if land:
            R = rot_y(r.uniform(0, 360)) @ rot_x(-90)
        else:
            R = rot_y(r.uniform(0, 360) + 300 * tt) @ rot_x(r.uniform(-700, 700) * tt) @ rot_z(r.uniform(-400, 400) * tt)
        out += cereal_box(m=trans(*q) @ R @ scale_m(size), kind=i)
        if spill:
            for j in range(4):
                rj = _rng(seed, 53, i, j)
                lag = 0.06 * (j + 1)
                if tt - lag < 0:
                    continue
                if land and tt - tl > 0.5:
                    a = rj.uniform(0, 2 * math.pi)
                    qq = np.array([q[0] + math.cos(a) * rj.uniform(0.3, 0.9) * size, floor + 0.04, q[2] + math.sin(a) * rj.uniform(0.3, 0.9)])
                else:
                    qq, _l, _t = _ballistic(p0, v * rj.uniform(0.8, 1.0), tt - lag, 16.0, floor, 0.04)
                out.append(_gem(trans(*qq) @ rot_y(j * 50), (0.07 * size, 0.04 * size, 0.07 * size),
                                ((255, 200, 40), (255, 90, 60), (90, 200, 90), (200, 120, 255))[j]))
    return out


# ================================================================= basket / napkin
def shopping_basket(pos=None, rot=(0, 0, 0), scale=1.0, m=None, handles_up=1.0, contents=()):
    """Red plastic basket 1.2 x 0.55 x 0.8 (origin = bottom centre) with slot rows and two black handles.
    handles_up 0..1 (0 = folded down). contents: any of 'cans', 'milk', 'banana', 'cereal', 'yogurt'."""
    M = _M(pos, rot, scale, m)
    W, H, D, th = 1.2, 0.55, 0.8, 0.05
    out = [_box(M @ trans(0, 0.03, 0), (W - 0.1, 0.06, D - 0.1), BASKET_D)]
    for sx, sz, w, dd in ((0, 1, W, th), (0, -1, W, th), (1, 0, th, D), (-1, 0, th, D)):
        c = trans(sx * (W / 2 - th / 2), H / 2, sz * (D / 2 - th / 2))
        out.append(_box(M @ c, (w, H, dd), BASKET))
        out.append(_box(M @ trans(sx * (W / 2 - th / 2), H - 0.03, sz * (D / 2 - th / 2)),
                        (w + 0.04 * abs(sz) + 0.02, 0.07, dd + 0.04 * abs(sx) + 0.02), BASKET_D))
        for row in range(2):                       # dark slots
            y = 0.17 + row * 0.18
            for col in range(5 if sz else 3):
                along = (col - (2 if sz else 1)) * (0.2 if sz else 0.22)
                pt = (along, y, sz * (D / 2 + 0.003)) if sz else (sx * (W / 2 + 0.003), y, along)
                sz3 = (0.13, 0.07, 0.01) if sz else (0.01, 0.07, 0.13)
                out.append(_box(M @ trans(*pt), sz3, (60, 10, 20), bevel=False, cast=False))
    a = (1 - _clamp(handles_up)) * 70
    for sx in (-1, 1):
        Hm = M @ trans(0, H, 0) @ rot_x(sx * a)
        pts = [(-0.35, 0, sx * D * 0.42), (-0.3, 0.28, sx * D * 0.32), (0.3, 0.28, sx * D * 0.32), (0.35, 0, sx * D * 0.42)]
        for p0, p1 in zip(pts[:-1], pts[1:]):
            out.append(_bar(Hm, p0, p1, 0.035, (30, 30, 34), n=6))
    cont = set(contents)
    if 'cans' in cont:
        out += energy_can(m=M @ trans(-0.35, 0.4, 0.1) @ rot_z(10), scale=0.7)
        out += energy_can(m=M @ trans(-0.15, 0.4, -0.15) @ rot_z(-6), scale=0.7)
    if 'milk' in cont:
        out += milk_carton(m=M @ trans(0.32, 0.06, 0.05) @ rot_y(20), scale=0.75)
    if 'banana' in cont:
        out += banana_bunch(m=M @ trans(0.0, 0.62, 0.15) @ rot_x(-20), scale=0.75)
    if 'cereal' in cont:
        out += cereal_box(m=M @ trans(-0.05, 0.6, -0.15) @ rot_x(-8), scale=0.7, kind=1)
    if 'yogurt' in cont:
        out += yogurt_cup(m=M @ trans(0.05, 0.06, 0.2), scale=0.9, color=0)
    return out


def napkin_tape(pos=None, rot=(0, 0, 0), scale=1.0, m=None, k=0.0):
    """Black napkin square (0.36) with a grey duct-tape strip across it, face +Z, origin = centre.
    k 0..1 = being slapped on: tape ends bend back (-Z) to wrap the head. Before: hold it with m = a hand frame."""
    M = _M(pos, rot, scale, m)
    k = _clamp(k)
    out = [_box(M, (0.36, 0.36, 0.015), NAPKIN, bevel=False)]
    T0 = M @ rot_z(-14) @ trans(0, 0, 0.012)
    out.append(_box(T0, (0.4, 0.1, 0.01), TAPE_G, bevel=False))
    for s in (-1, 1):
        E = T0 @ trans(s * 0.2, 0, 0) @ rot_y(-s * 60 * k)
        out.append(_box(E @ trans(s * 0.055, 0, 0), (0.11, 0.1, 0.01), _mix(TAPE_G, (255, 255, 255), 0.12), bevel=False))
    out.append(_box(T0 @ trans(-0.06, 0.02, 0.006), (0.14, 0.016, 0.004), (210, 212, 218), bevel=False))
    return out


# ================================================================= black SUV
SUV_L, SUV_W = 13.0, 5.6


def black_suv(pos=(0, 0, 0), yaw=0.0, scale=1.0, k_skid=0.0, door_open=0.0, t=0.0, wheel_spin=None):
    """Sleek blocky black SUV, nose along local +X, sliding side door on the +Z flank (faces the camera with
    yaw 0 and a camera at +Z). 13 long, 5.6 wide, ~5.3 tall (origin = ground centre).
    k_skid 0..1 = sideways skid lean (body rolls ~7 deg away from +Z, dips), door_open 0..1 slides the door
    back toward -X (1 = fully open, show the dark cabin). Pair with tire_smoke / skid_marks / suv_door_point."""
    M = trans(*pos) @ rot_y(yaw) @ scale_m(scale)
    ks = _clamp(k_skid)
    B = M @ trans(0, 0.15 * ks, 0) @ rot_x(-7 * ks) @ rot_z(2 * ks * math.sin(t * 30))
    out = []
    L, W = SUV_L, SUV_W
    hx = L / 2
    low = [(-hx, 0.9), (hx - 0.3, 0.9), (hx, 1.4), (hx, 2.5), (hx - 2.8, 2.9), (-hx, 2.95), (-hx - 0.1, 1.4)]
    out.append(_mesh(_extrude('suvlow', low, W), B, SUV))
    cab = [(-hx + 0.1, 2.9), (hx - 2.9, 2.9), (hx - 4.6, 4.75), (-hx + 0.6, 4.8)]
    out.append(_mesh(_extrude('suvcab', cab, W * 0.9), B, SUV))
    # tinted windows: slightly proud of the cab sides + windshield
    win = [(-hx + 0.7, 3.05), (hx - 3.15, 3.05), (hx - 4.65, 4.55), (-hx + 1.0, 4.6)]
    out.append(_mesh(_extrude('suvwin', win, W * 0.9 + 0.06), B, GLASS_T, rim=0.4))
    ws = [(hx - 3.0, 3.0), (hx - 2.86, 2.95), (hx - 4.53, 4.72), (hx - 4.7, 4.7)]
    out.append(_mesh(_extrude('suvws', ws, W * 0.84), B, GLASS_T))
    for z in (1, -1):                         # pillars split the side glass + glints
        for x in (-hx + 3.7, 0.9):
            out.append(_box(B @ trans(x, 3.8, z * (W * 0.45 + 0.05)), (0.35, 1.6, 0.04), SUV, bevel=False))
        for x in (-3.6, 0.0, 2.8):
            out.append(_box(B @ trans(x, 3.8, z * (W * 0.45 + 0.06)) @ rot_z(-35), (0.18, 1.6, 0.01), (90, 104, 128),
                            bevel=False, cast=False))
    # roof rails, bumpers, lights, grille, mirrors
    for z in (1, -1):
        out.append(_box(B @ trans(-0.6, 4.88, z * W * 0.36), (L * 0.6, 0.14, 0.14), SUV_HI))
        out.append(_box(B @ trans(hx - 3.0, 3.3, z * (W * 0.46 + 0.25)), (0.4, 0.35, 0.45), SUV))
        out.append(_box(B @ trans(hx - 0.02, 2.2, z * W * 0.36), (0.12, 0.35, 0.9), (255, 255, 230), emit=0.8))
        out.append(_box(B @ trans(-hx - 0.04, 2.5, z * W * 0.4), (0.1, 0.6, 0.45), (230, 20, 30), emit=0.6))
    out.append(_box(B @ trans(hx + 0.02, 1.85, 0), (0.08, 0.7, W * 0.42), (14, 14, 16), bevel=False))
    for y in (1.65, 1.85, 2.05):
        out.append(_box(B @ trans(hx + 0.07, y, 0), (0.04, 0.06, W * 0.4), SUV_HI, bevel=False))
    out.append(_box(B @ trans(hx - 0.1, 1.05, 0), (0.5, 0.4, W * 0.98), (12, 12, 14)))
    out.append(_box(B @ trans(-hx + 0.1, 1.05, 0), (0.5, 0.4, W * 0.98), (12, 12, 14)))
    # side sill + door seams (+Z flank)
    zf = W / 2
    for z in (1, -1):
        out.append(_box(B @ trans(0, 1.05, z * (zf + 0.03)), (L * 0.66, 0.3, 0.06), (12, 12, 14), bevel=False))
        out.append(_box(B @ trans(hx - 4.0, 2.0, z * (zf + 0.02)), (0.04, 1.8, 0.02), (8, 8, 10), bevel=False))
    # sliding door: x span [-1.2, 1.6]; opening shows the dark cabin
    dk = _clamp(door_open)
    dw = 2.9
    d0x = 0.2
    if dk > 0.01:
        out.append(_box(B @ trans(d0x, 3.0, zf - 0.05), (dw - 0.1, 3.6, 0.08), (10, 10, 14), bevel=False, cast=False))
    out_off = 0.18 * min(1.0, dk * 5)
    Dm = B @ trans(d0x - dw * 0.92 * dk, 0, zf + out_off)
    out.append(_box(Dm @ trans(0, 2.0, 0.03), (dw, 2.1, 0.1), SUV))
    out.append(_box(Dm @ trans(0, 3.85, 0.05), (dw - 0.2, 1.5, 0.06), GLASS_T))
    out.append(_box(Dm @ trans(0, 3.85, 0.09) @ rot_z(-35), (0.18, 1.4, 0.01), (90, 104, 128), bevel=False, cast=False))
    out.append(_box(Dm @ trans(dw / 2 - 0.4, 2.6, 0.1), (0.5, 0.1, 0.08), SUV_HI))
    # wheels
    spin = (wheel_spin if wheel_spin is not None else 0.0)
    for x in (hx - 2.4, -hx + 2.3):
        for z in (1, -1):
            Wm = M @ trans(x, 1.05, z * (W / 2 - 0.25)) @ rot_x(90)
            out.append({'kind': 'cyl', 'radius': 1.05, 'height': 0.7, 'segments': 8, 'color': TIRE, 'm': Wm @ rot_y(spin)})
            out.append({'kind': 'cyl', 'radius': 0.55, 'height': 0.74, 'segments': 6, 'color': HUB, 'm': Wm @ rot_y(spin)})
            out.append(_box(B @ trans(x, 2.05, z * (W / 2 + 0.03)), (2.6, 0.2, 0.06), (12, 12, 14), bevel=False))
    return out


def suv_door_point(pos=(0, 0, 0), yaw=0.0, scale=1.0, k_skid=0.0):
    """World centre of the open side-door gap (y ~2.9 up, on the +Z flank) for the yank / arms."""
    M = trans(*pos) @ rot_y(yaw) @ scale_m(scale) @ trans(0, 0.15 * k_skid, 0) @ rot_x(-7 * k_skid)
    return _pt(M, 0.2, 2.9, SUV_W / 2)


def grab_arms(door, target, k=1.0, spread=0.6, sleeve=(44, 46, 58)):
    """Two black-suited arms reaching out of a door point toward target (a world point, e.g. Milo's chest).
    k 0..1 = extension (1 = hands at target). Sleeves, white cuffs, skin mitts."""
    a, b = _v(door), _v(target)
    out = []
    d = b - a
    side = _unit(np.cross(d, [0, 1, 0]))
    for s in (-1, 1):
        a2 = a + side * s * spread * 0.6 + np.array([0, s * 0.15, 0])
        h = a2 + (b + side * s * spread * 0.35 + np.array([0, 0.25 * s, 0]) - a2) * _clamp(k)
        cuff = a2 + (h - a2) * 0.86
        out.append(_bar(np.eye(4), a2 - (h - a2) * 0.2, cuff, 0.2, sleeve, n=6))
        out.append(_bar(np.eye(4), cuff, cuff + _unit(h - a2) * 0.12, 0.17, (250, 250, 250), n=6))
        out.append(_gem(trans(*h) @ rot_y(30 * s), (0.2, 0.17, 0.2), T.SKIN))
    return out


def tire_smoke(points, t, size=1.0, seed=0, rate=6.0, drift=(0, 0, 0), life=1.0, k=1.0):
    """Grey-white faceted puffs streaming from one point or a list (tyre contact points); t = shot time.
    k fades the emission. ~3 items per puff."""
    pts = [points] if np.ndim(points) == 1 else points
    out = []
    if k <= 0:
        return out
    dv = _v(drift)
    for j, p in enumerate(pts):
        p = _v(p)
        n0 = int(math.floor((t - life) * rate))
        for n in range(max(0, n0), int(math.floor(t * rate)) + 1):
            te = n / rate
            age = t - te
            if age < 0 or age > life:
                continue
            r = _rng(seed, 61, j, n)
            u = age / life
            q = p + dv * age + np.array([r.uniform(-0.4, 0.4), 0.3 + 1.6 * u, r.uniform(-0.4, 0.4)]) * size
            rad = size * (0.35 + 0.9 * _ease_out(u)) * (1 - 0.4 * u)
            out += _blob(q, rad, _mix((245, 245, 248), (190, 188, 192), u), alpha=min(1.0, 1.6 * (1 - u)) * k,
                         roll=r.uniform(0, 90), emit=0.35)
    return out


def skid_marks(p0, p1, width=0.7, k=1.0, gap=4.0):
    """Two dark rubber stripes on the floor from p0 to p1 (k = how far drawn), gap = track width."""
    a, b = _v(p0), _v(p1)
    b = a + (b - a) * _clamp(k)
    d = b - a
    L = float(np.linalg.norm(d))
    if L < 0.05:
        return []
    yaw = -math.degrees(math.atan2(d[2], d[0]))
    side = _unit(np.cross(d, [0, 1, 0]))
    out = []
    for s in (-1, 1):
        c = (a + b) / 2 + side * s * gap / 2
        out.append(_box(trans(c[0], a[1] + 0.012, c[2]) @ rot_y(yaw), (L, 0.01, width), (30, 30, 34), bevel=False,
                        cast=False, alpha=0.85))
    return out


# ================================================================= explosion
def explosion(pos, t, size=1.0, seed=0, smoke=True):
    """Big faceted cartoon EXPLOSION: white flash, yellow->orange->red fireball gems, spike shards, shock ring,
    dark debris and a rising smoke column (life ~2.2 s). size 1 = ~4 units across at peak. ~60-90 items."""
    if t < 0 or t > 2.4:
        return []
    p = _v(pos)
    out = []
    if t < 0.1:
        out.append(_glow(p, 16 * size, (255, 255, 240), 1 - t / 0.1))
    if t < 0.6:
        out.append(_glow(p, 11 * size * _ease_out(t / 0.15), FIRE_O, 0.8 * (1 - t / 0.6)))
    # fireball gems
    for i in range(16):
        r = _rng(seed, 71, i)
        d = _unit((r.gauss(0, 1), abs(r.gauss(0, 1)) * 0.9 + 0.2, r.gauss(0, 1)))
        grow = _ease_out(t / 0.22)
        q = p + d * size * (0.5 + 1.5 * grow + 0.5 * t) + np.array([0, 1.2 * size * t * t, 0])
        if t < 0.75:
            ph = t / 0.75
            col = FIRE_Y if ph < 0.25 + 0.15 * (i % 3) else (FIRE_O if ph < 0.6 + 0.1 * (i % 2) else FIRE_R)
            rad = size * r.uniform(0.9, 1.45) * grow * (1 - 0.35 * ph)
            out.append(_gem(trans(*q) @ rot_y(r.uniform(0, 360) + t * 90) @ rot_x(r.uniform(0, 90)), rad, col,
                            unlit=True, emit=1.0, cast=False))
        elif smoke:
            u = (t - 0.75) / 1.65
            q = q + np.array([0, 2.2 * size * u, 0])
            rad = size * r.uniform(0.8, 1.2) * (1 - 0.6 * u)
            if rad > 0.02 and i % 4 != 3:
                out += _blob(q, rad, _mix((90, 80, 76), (150, 148, 150), u), alpha=1 - u * u, roll=i * 37, emit=0.15)
    # core
    if t < 0.4:
        out.append(_gem(trans(*p) @ rot_y(t * 200), size * 1.2 * _ease_out(t / 0.12) * (1 - t / 0.4) + 0.01,
                        (255, 255, 210), unlit=True, emit=1.0, cast=False))
    # spike shards
    if t < 0.42:
        u = t / 0.42
        sc = size * (1.4 + 2.2 * _ease_out(min(1, u * 2.2))) * (1 - max(0.0, u - 0.55) / 0.45 * 0.9)
        for i in range(14):
            r = _rng(seed, 73, i)
            a = 2 * math.pi * i / 14 + r.uniform(-0.15, 0.15)
            d = _unit((math.cos(a), math.sin(a) * 0.85 + 0.15, r.uniform(-0.5, 0.5)))   # star in the view plane-ish
            ln = sc * (1.25 if i % 2 == 0 else 0.8) * r.uniform(0.9, 1.1)
            Mm, _l = FX._seg_m(p, p + d * ln)
            col = (FIRE_Y, FIRE_O, FIRE_R, (255, 255, 230))[i % 4]
            out.append({'kind': 'cone', 'radius': ln * 0.17, 'height': ln, 'segments': 4, 'color': col,
                        'm': Mm, 'emit': 1.0, 'unlit': True, 'cast': False})
    # shock ring
    if t < 0.5:
        u = t / 0.5
        out.append(_glow(p, size * (3 + 12 * _ease_out(u)), (255, 230, 180), 0.9 * (1 - u), kind='ring'))
    # debris
    if t < 1.6:
        for i in range(10):
            r = _rng(seed, 75, i)
            d = _unit((r.gauss(0, 1), abs(r.gauss(0, 1)) + 0.5, r.gauss(0, 1)))
            q = p + d * size * r.uniform(5, 9) * t + np.array([0, -7 * size * t * t, 0])
            bs = size * r.uniform(0.2, 0.4)
            out.append(_box(mat_trs(tuple(q), (r.uniform(0, 360) + 600 * t, 400 * t, 0)), (bs, bs * 0.4, bs * 1.4),
                            (40, 38, 42) if i % 2 else (110, 70, 40), bevel=False, cast=False))
            if t < 1.0 and i % 2 == 0:
                out.append(_glow(q, size * 0.7, FIRE_O, 0.7 * (1 - t)))
    # embers
    if t < 1.0:
        for i in range(8):
            r = _rng(seed, 77, i)
            d = _unit((r.gauss(0, 1), abs(r.gauss(0, 1)) + 0.4, r.gauss(0, 1)))
            q = p + d * size * 7 * t
            out.append(_glow(q, size * 0.6, FIRE_Y, 1 - t, kind='sparkle', roll=i * 30))
    return out


# ================================================================= yacht + sea
def _hull_geo():
    return _rloft('hull', _HULL)


def _hull_ring_at(y, grow=1.0):
    k, d = _HULL
    u = (y - k[0][1]) / (d[0][1] - k[0][1])
    return [((a[0] + (b[0] - a[0]) * u) * (1 + 0.004 * grow), y, (a[2] + (b[2] - a[2]) * u) * (1 + 0.03 * grow))
            for a, b in zip(k, d)]


def yacht(pos=(0, 0, 0), yaw=0.0, scale=1.0, t_explode=None, t=0.0, seed=0, boom=True):
    """White blocky motor yacht ~20 long (bow +X), waterline at pos y, navy stripe, stacked cabins with dark
    window bands, radar mast. t = bobbing time. t_explode (s since the boom): cabins fly off, the hull splits
    and sinks, explosion() at the deck (if boom). Pair with sea()."""
    M = trans(*pos) @ rot_y(yaw) @ scale_m(scale)
    te = -1.0 if t_explode is None else t_explode
    bob = trans(0, 0.15 * math.sin(t * 1.7), 0) @ rot_x(1.5 * math.sin(t * 1.3)) @ rot_z(1.0 * math.sin(t * 1.1))
    B = M @ bob
    out = []
    parts = [  # (frame offset, items-fn)
        ('cab1', (-1.5, 2.45, 0), lambda F: [_box(F, (9.0, 1.7, 3.2), HULL), _box(F @ trans(0.3, 0.1, 0), (7.4, 0.55, 3.26), WIN_B)]),
        ('cab2', (-2.6, 3.9, 0), lambda F: [_box(F, (5.8, 1.3, 2.8), HULL), _box(F @ trans(0.4, 0.05, 0), (4.6, 0.45, 2.86), WIN_B)]),
        ('mast', (-3.4, 5.1, 0), lambda F: [_box(F, (1.4, 0.18, 0.18), (210, 214, 222)), _bar(F, (0, 0, 0), (0, 1.4, 0), 0.08, (210, 214, 222), n=6),
                                         _box(F @ trans(0, 1.45, 0), (1.2, 0.12, 0.3), (40, 44, 54))]),
        ('ws', (2.7, 2.2, 0), lambda F: [_box(F @ rot_z(35), (0.12, 1.0, 3.0), WIN_B)]),
        ('rail', (6.5, 1.85, 0), lambda F: [_box(F @ trans(0, 0, z), (5.5, 0.08, 0.08), (220, 224, 232)) for z in (1.6, -1.6)]),
    ]
    if te < 0:
        out.append(_mesh(_hull_geo(), B, HULL))
        out.append(_mesh(_rloft('hullstripe', [_hull_ring_at(0.45), _hull_ring_at(0.85)]), B, HULL_B))
        out.append(_box(B @ trans(-0.5, 1.65, 0), (17.0, 0.1, 3.6), (226, 196, 150), bevel=False))
        for _n, off, fn in parts:
            out += fn(B @ trans(*off))
        return out
    # wrecked: hull halves tip + sink, parts fly
    sink = 1.8 * _ease_out(te / 2.5)
    for s in (1, -1):
        Hs = M @ trans(s * 0.6 * _ease_out(te / 0.4), -sink, 0) @ rot_z(s * 18 * _ease_out(te / 0.6))
        geo = _rloft(('hullhalf', s), [[(x if x * s > 0 else 0, y, z) for x, y, z in ring] for ring in _HULL])
        out.append(_mesh(geo, Hs, _mix(HULL, (60, 56, 56), min(1.0, te * 2))))
    for i, (_n, off, fn) in enumerate(parts):
        r = _rng(seed, 81, i)
        v = np.array([r.uniform(-6, 6), r.uniform(10, 16), r.uniform(-5, 5)])
        q, land, _ = _ballistic(_v(off), v, te, 14.0, -3.0)
        if land:
            continue
        F = B @ trans(*q) @ rot_x(r.uniform(-300, 300) * te) @ rot_z(r.uniform(-300, 300) * te)
        for it in fn(F):
            it = dict(it)
            it['color'] = _mix(it['color'], (50, 46, 46), min(1.0, te * 1.5))
            out.append(it)
    if te < 3.0:
        out += tire_smoke([_pt(M, 0, 1.0, 0)], te + 1.0, size=2.2, seed=seed + 2, rate=3, life=1.6, k=1 - te / 3.0) \
            if te > 0.8 else []
    if boom:
        out += explosion(_pt(M, -0.5, 3.0, 0), te, size=2.4 * scale, seed=seed)
        if te < 1.4:                         # water splash columns
            for i in range(6):
                a = 2 * math.pi * i / 6
                hgt = 5 * math.sin(math.pi * te / 1.4) * scale
                base = _pt(M, math.cos(a) * 8, 0, math.sin(a) * 3)
                out.append(_bar(np.eye(4), base, base + np.array([0, hgt, 0]), 0.6 * scale, (235, 245, 255), n=6))
                out.append(_gem(trans(*(base + np.array([0, hgt, 0]))), 0.9 * scale, (255, 255, 255)))
    return out


_L, _W = 10.0, 1.9
_HULL = [
    [(_L - 1.2, -0.6, 0), (_L - 3.6, -0.6, _W * 0.45), (_L - 6, -0.6, _W * 0.6), (-_L + 0.6, -0.4, _W * 0.7),
     (-_L + 0.6, -0.4, -_W * 0.7), (_L - 6, -0.6, -_W * 0.6), (_L - 3.6, -0.6, -_W * 0.45)],
    [(_L, 1.6, 0), (_L - 3.0, 1.6, _W * 0.85), (_L - 6, 1.6, _W), (-_L, 1.6, _W), (-_L, 1.6, -_W), (_L - 6, 1.6, -_W),
     (_L - 3.0, 1.6, -_W * 0.85)]]


def sea(pos=(0, 0, 0), size=60.0, t=0.0, seed=0, n=40, foam=None):
    """Flat faceted sea: a big blue slab (top at pos y) + bobbing light-blue wave facets; foam = (point, radius)
    adds a white foam ring (e.g. around the yacht)."""
    p = _v(pos)
    out = [_box(trans(p[0], p[1] - 0.25, p[2]), (size, 0.5, size), SEA, bevel=False, cast=False)]
    for i in range(n):
        r = _rng(seed, 91, i)
        x, z = r.uniform(-0.5, 0.5) * size, r.uniform(-0.5, 0.2) * size
        h = 0.25 + 0.2 * math.sin(t * 2.0 + i)
        out.append(_mesh(_loft('wave', [(0, 1.0, 0.4), (1.0, 0.05, 0.05)], ('ngon', 4)),
                         trans(p[0] + x + 0.6 * math.sin(t + i), p[1] - 0.05, p[2] + z) @ rot_y(45 + r.uniform(-10, 10)) @ scale_m(r.uniform(0.8, 1.6), h, r.uniform(1.5, 3)),
                         SEA_HI if i % 3 else (230, 245, 255), cast=False))
    if foam is not None:
        fp, fr = _v(foam[0]), foam[1]
        for i in range(14):
            a = 2 * math.pi * i / 14 + t * 0.2
            q = fp + np.array([math.cos(a) * fr, 0.05, math.sin(a) * fr * 0.45])
            out.append(_gem(trans(*q) @ rot_y(i * 40) @ scale_m(1, 0.3, 1), 0.7 + 0.15 * math.sin(t * 3 + i), (245, 250, 255), cast=False))
    return out


# ================================================================= briefcase / cash
def cash_stack(pos=None, rot=(0, 0, 0), scale=1.0, m=None):
    """Green bill brick 0.5 x 0.14 x 0.24 with a white paper band (origin = bottom centre)."""
    M = _M(pos, rot, scale, m)
    return [_box(M @ trans(0, 0.07, 0), (0.5, 0.14, 0.24), CASH),
            _box(M @ trans(0, 0.142, 0), (0.46, 0.006, 0.2), CASH_L, bevel=False),
            _box(M @ trans(0, 0.07, 0), (0.1, 0.15, 0.25), (250, 250, 240), bevel=False)]


def briefcase(pos=None, rot=(0, 0, 0), scale=1.0, m=None, open_k=0.0):
    """Dark leather briefcase 1.4 x 1.0 x 0.32 standing on its bottom edge (origin = bottom centre, front +Z,
    handle on top, gold latches). open_k 0..1: lay-flat convention -> case lies on its back (front up +Y) and the
    lid swings open about the back hinge showing 2x3 green cash stacks. Use open_k=0 for carrying."""
    M = _M(pos, rot, scale, m)
    W, H, D = 1.4, 1.0, 0.32
    out = []
    if open_k <= 0:
        out.append(_box(M @ trans(0, H / 2, 0), (W, H, D), CASE))
        out.append(_box(M @ trans(0, H / 2, 0), (W + 0.02, 0.05, D + 0.02), CASE_D, bevel=False))
        for x in (-0.4, 0.4):
            out.append(_box(M @ trans(x, H - 0.12, D / 2 + 0.02), (0.14, 0.1, 0.04), GOLD))
            out.append(_bar(M, (x * 0.5, H, 0), (x * 0.5, H + 0.15, 0), 0.04, CASE_D, n=6))
        out.append(_box(M @ trans(0, H + 0.17, 0), (0.48, 0.08, 0.1), CASE_D))
        return out
    k = _clamp(open_k)
    # lying flat: bottom shell, D thick, footprint W x H
    out.append(_box(M @ trans(0, D * 0.3, 0), (W, D * 0.6, H), CASE))
    out.append(_box(M @ trans(0, D * 0.6 - 0.01, 0), (W - 0.1, 0.02, H - 0.1), (120, 30, 40), bevel=False))
    for i in range(4):
        for j in range(2):
            out += cash_stack(m=M @ trans(-0.48 + 0.32 * i, D * 0.6, -0.2 + 0.4 * j) @ rot_y(90 + (i - 1.5) * 4))
    Lh = M @ trans(0, D * 0.6, -H / 2) @ rot_x(-105 * k)
    out.append(_box(Lh @ trans(0, D * 0.2, H / 2), (W, D * 0.4, H), CASE))
    out.append(_box(Lh @ trans(0, -0.005, H / 2), (W - 0.1, 0.02, H - 0.1), (120, 30, 40), bevel=False))
    for x in (-0.4, 0.4):
        out.append(_box(M @ trans(x, D * 0.45, H / 2 + 0.02), (0.14, 0.1, 0.04), GOLD))
    out.append(_box(M @ trans(0, D * 0.35, H / 2 + 0.12), (0.48, 0.08, 0.1), CASE_D))
    if k > 0.6:
        for i in range(4):
            out.append(_glow(_pt(M, -0.5 + 0.33 * i, D + 0.3, 0.1 * (i % 2)), 0.5, (200, 255, 180), 0.8 * (k - 0.6) / 0.4,
                             kind='sparkle', roll=i * 20))
    return out


# ================================================================= flag
def _maple(dr, cx, cy, s, fill):
    pts = [(0, -1.0), (0.18, -0.62), (0.42, -0.72), (0.36, -0.3), (0.72, -0.45), (0.62, -0.18), (0.9, -0.05),
           (0.5, 0.28), (0.58, 0.48), (0.1, 0.4), (0.08, 0.9), (-0.08, 0.9), (-0.1, 0.4), (-0.58, 0.48), (-0.5, 0.28),
           (-0.9, -0.05), (-0.62, -0.18), (-0.72, -0.45), (-0.36, -0.3), (-0.42, -0.72), (-0.18, -0.62)]
    dr.polygon([(cx + x * s, cy + y * s) for x, y in pts], fill=fill)


def _flag_full(kind):
    def d(dr, im):
        W, H = 384, 192
        dr.rectangle((0, 0, W, H), fill=(255, 255, 255, 255))
        dr.rectangle((0, 0, 96, H), fill=FLAG_R + (255,))
        dr.rectangle((W - 96, 0, W, H), fill=FLAG_R + (255,))
        cx, cy = W // 2, H // 2
        if kind == 'maple':
            _maple(dr, cx, cy + 4, 80, FLAG_R + (255,))
        elif kind == 'eye':
            dr.ellipse((cx - 86, cy - 54, cx + 86, cy + 54), fill=(255, 255, 255, 255), outline=INK + (255,), width=8)
            dr.ellipse((cx - 40, cy - 40, cx + 40, cy + 40), fill=(60, 140, 230, 255), outline=INK + (255,), width=6)
            dr.ellipse((cx - 20, cy - 20, cx + 20, cy + 20), fill=INK + (255,))
            dr.ellipse((cx + 4, cy - 22, cx + 18, cy - 8), fill=(255, 255, 255, 255))
        else:   # wink: closed lid arc + lashes
            dr.arc((cx - 86, cy - 70, cx + 86, cy + 40), 20, 160, fill=INK + (255,), width=14)
            for a in (40, 65, 90, 115, 140):
                ra = math.radians(a)
                x0, y0 = cx + 86 * math.cos(ra), (cy - 15) + 55 * math.sin(ra)
                dr.line((x0, y0, x0 + 26 * math.cos(ra), y0 + 26 * math.sin(ra)), fill=INK + (255,), width=10)
            dr.line((cx - 120, cy - 60, cx - 60, cy - 72), fill=INK + (255,), width=12)
    return _sheet_img(('flagfull', kind), (384, 192), d)


def _flag_slice(kind, i, n):
    def make():
        full = _flag_full(kind)
        w = full.width // n
        return full.crop((i * w, 0, (i + 1) * w, full.height))
    return _cache(('tw', 'flagsl', kind, i, n), make)


def flagpole_flag(pos=(0, 0, 0), t_swap=None, wave=0.0, scale=1.0, height=12.0, yaw=0.0, n=8, wink_t=None):
    """Grey flagpole (height, gold ball) with a 4.6 x 2.3 waving flag on local +X (faces +-Z). wave = time.
    t_swap = s since the swap: maple-leaf flag spins edge-on (0.3 s) and comes back as the ONE-BIG-EYE flag,
    which winks (eye shut 0.45-0.75 s after the swap, and every 1.6 s; or pass wink_t as an explicit 0/1)."""
    M = trans(*pos) @ rot_y(yaw) @ scale_m(scale)
    out = [_bar(M, (0, 0, 0), (0, height, 0), 0.12, POLE, n=8),
           _gem(M @ trans(0, height + 0.2, 0), 0.25, GOLD),
           _mesh(_loft('flagbase', [(0, 0.6, 0.6), (0.3, 0.45, 0.45)], ('ngon', 8)), M, (150, 154, 164))]
    kind = 'maple'
    sx = 1.0
    if t_swap is not None and t_swap >= 0:
        u = t_swap / 0.3
        if u < 1:
            sx = abs(math.cos(math.pi * u))
            kind = 'maple' if u < 0.5 else 'eye'
        else:
            kind = 'eye'
        if wink_t is not None:
            if wink_t >= 0.5 and kind == 'eye':
                kind = 'wink'
        elif kind == 'eye':
            ph = (t_swap - 0.45) % 1.6
            if t_swap >= 0.45 and ph < 0.3:
                kind = 'wink'
        if t_swap < 0.45:
            c = _pt(M, 2.3, height - 1.2, 0)
            out.append(_glow(c, 6 * (1 - t_swap / 0.45) + 1, (255, 255, 230), 0.8 * (1 - t_swap / 0.45), kind='sparkle'))
            out.append(_glow(c, 8 * _ease_out(t_swap / 0.45), (255, 255, 255), 0.6 * (1 - t_swap / 0.45), kind='ring'))
    FW, FH = 4.6, 2.3
    sw = FW / n
    x0 = 0.12
    z_prev = 0.0
    ang_prev = 0.0
    xs = x0
    for i in range(n):
        u0 = i / n
        um = (i + 0.5) / n
        amp = 0.45 * um
        z = amp * math.sin(wave * 6.0 - um * 5.0)
        dz = 0.45 * ((i + 1) / n) * math.sin(wave * 6.0 - (i + 1) / n * 5.0) - 0.45 * u0 * math.sin(wave * 6.0 - u0 * 5.0)
        ang = math.degrees(math.atan2(dz, sw))
        F = M @ trans(x0 + (xs - x0) * sx, height - 0.2 - FH / 2, z * sx) @ rot_y(-ang) @ scale_m(sx, 1, 1)
        img = _flag_slice(kind, i, n)
        out.append({'kind': 'quad', 'size': (sw * 1.03, FH), 'img': img, 'tex_key': ('tw_flag', kind, i, n),
                    'm': F @ trans(sw / 2, 0.06 * math.sin(wave * 6.0 - um * 5.0), 0), 'emit': 0.15})
        xs += sw * math.cos(math.radians(ang))
    return out


# ================================================================= bottle / roses / club / suitcase
def _drop_img():
    def d(dr, im):
        dr.rectangle((0, 0, 160, 120), fill=(255, 255, 255, 255))
        dr.polygon([(80, 14), (104, 60), (56, 60)], fill=WATER_D + (255,))
        dr.ellipse((54, 40, 106, 100), fill=WATER_D + (255,))
        dr.ellipse((66, 60, 78, 74), fill=(200, 230, 255, 255))
    return _sheet_img('drop', (160, 120), d)


def water_bottle(pos=None, rot=(0, 0, 0), scale=1.0, m=None, level=1.0, squish=0.0):
    """Blue ribbed water bottle 0.9 tall (origin = centre, cap +Y), white label with a drop.
    level 0..1 water, squish 0..1 crumples the middle (chugging)."""
    M = _M(pos, rot, scale, m)
    q = round(_clamp(squish), 2)
    w = 1 - 0.35 * q
    body = [(-0.45, 0.17, 0.17), (-0.4, 0.2, 0.2), (-0.15, 0.2 * w, 0.2 * (1 - 0.1 * q)), (0.05, 0.19 * w, 0.21 * w),
            (0.18, 0.2, 0.2), (0.3, 0.12, 0.12), (0.36, 0.08, 0.08)]
    out = [_mesh(_loft(('wbot', q), body, ('rib', 12, 0.9)), M, WATER, alpha=0.55, cast=False, emit=0.15)]
    lv = _clamp(level)
    if lv > 0.02:
        yt = -0.42 + 0.68 * lv
        out.append(_mesh(_loft(('wcore', round(lv, 2), q), [(-0.42, 0.17, 0.17), (yt, 0.17 * (w if yt > -0.15 else 1), 0.17)],
                               ('ngon', 8)), M, (60, 140, 250), emit=0.2))
    out.append(_mesh(_loft('wcap', [(0.34, 0.09, 0.09), (0.46, 0.09, 0.09)], ('rib', 12, 0.85)), M, WATER_D))
    out.append(_mesh(_loft(('wlab', q), [(-0.2, 0.205 * (1 - 0.3 * q), 0.205), (0.0, 0.205 * (1 - 0.3 * q), 0.205)], ('ngon', 10)),
                     M, (250, 252, 255)))
    out.append(_tquad(M @ trans(0, -0.1, 0.206), 0.24, 0.18, _drop_img(), 'tw_drop'))
    return out


def roses_bouquet(pos=None, rot=(0, 0, 0), scale=1.0, m=None, n=7, t=0.0):
    """Bouquet 1.5 tall: green paper cone (origin = grip at the narrow bottom, opening +Y), n blocky red roses
    with dark centres, leaves, a pink ribbon bow. t = tiny jiggle."""
    M = _M(pos, rot, scale, m)
    out = [_mesh(_loft('paper', [(-0.15, 0.06, 0.06), (0.95, 0.5, 0.5, 0, 0.05)], ('ngon', 7)), M, PAPER),
           _mesh(_loft('paperin', [(0.5, 0.29, 0.29, 0, 0.03), (0.96, 0.47, 0.47, 0, 0.04)], ('ngon', 7)), M, (90, 180, 90)),
           _gem(M @ trans(0, 0.15, 0.14), (0.13, 0.09, 0.07), RIBBON)]
    for s in (-1, 1):
        out.append(_gem(M @ trans(s * 0.13, 0.17, 0.12) @ rot_z(s * 30), (0.11, 0.06, 0.04), RIBBON))
        out.append(_bar(M, (s * 0.02, 0.12, 0.12), (s * 0.08, -0.12, 0.15), 0.025, RIBBON, n=4))
    for i in range(n):
        r = _rng(7, i)
        a = 2 * math.pi * i / max(1, n - 1)
        rr = 0.0 if i == 0 else 0.25
        c = (math.cos(a) * rr, 1.12 + (0.1 if i == 0 else r.uniform(-0.06, 0.04)), math.sin(a) * rr * 0.9)
        j = 3 * math.sin(t * 6 + i)
        R = M @ trans(*c) @ rot_y(r.uniform(0, 360)) @ rot_z(j)
        out.append(_gem(R @ scale_m(1, 0.85, 1), 0.17, ROSE))
        out.append(_gem(R @ trans(0, 0.08, 0) @ rot_y(36) @ scale_m(1, 0.7, 1), 0.11, ROSE_D))
        out.append(_gem(R @ trans(0, 0.12, 0) @ scale_m(1, 0.7, 1), 0.06, (250, 60, 80)))
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        out.append(_mesh(_loft('leaf', [(0, 0.01, 0.01), (0.12, 0.08, 0.02), (0.3, 0.01, 0.01)], ('ngon', 4)),
                         M @ trans(math.cos(a) * 0.38, 0.92, math.sin(a) * 0.38) @ rot_y(-math.degrees(a)) @ rot_z(-60),
                         LEAF))
    return out


def golf_club(pos=None, rot=(0, 0, 0), scale=1.0, m=None):
    """Driver 3.0 long: origin = grip top, shaft down -Y, steel head at the bottom with its face toward +Z."""
    M = _M(pos, rot, scale, m)
    return [_bar(M, (0, 0, 0), (0, -0.8, 0), 0.07, (30, 30, 34), n=6),
            _bar(M, (0, -0.8, 0), (0, -2.85, 0), 0.035, STEEL, n=6),
            _mesh(_loft('clubhead', [(-0.16, 0.14, 0.1), (0.0, 0.2, 0.16), (0.12, 0.17, 0.12), (0.16, 0.1, 0.07)], ('ngon', 6)),
                  M @ trans(0.12, -2.95, 0) @ rot_z(90), (60, 64, 76)),
            _box(M @ trans(0.12, -2.95, 0.12), (0.3, 0.2, 0.03), STEEL, bevel=False)]


def big_suitcase(pos=None, rot=(0, 0, 0), scale=1.0, m=None, color=SUITCASE, handle_up=1.0):
    """Oversized hard-shell suitcase 1.6 x 2.3 x 0.8 (origin = bottom centre, front +Z), vertical ribs, corner
    wheels, telescoping handle (handle_up 0..1)."""
    M = _M(pos, rot, scale, m)
    W, H, D = 1.6, 2.3, 0.8
    out = [_box(M @ trans(0, 0.15 + H / 2, 0), (W, H, D), color),
           _box(M @ trans(0, 0.15 + H / 2, 0), (W + 0.04, H + 0.02, 0.08), _mix(color, (0, 0, 0), 0.4), bevel=False)]
    for x in (-0.45, 0, 0.45):
        out.append(_box(M @ trans(x, 0.15 + H / 2, D / 2 + 0.02), (0.14, H - 0.2, 0.06), _mix(color, (255, 255, 255), 0.18)))
    for x in (-W / 2 + 0.15, W / 2 - 0.15):
        for z in (-D / 2 + 0.12, D / 2 - 0.12):
            out.append({'kind': 'cyl', 'radius': 0.12, 'height': 0.1, 'segments': 6, 'color': (30, 30, 34),
                        'm': M @ trans(x, 0.12, z) @ rot_z(90)})
    hu = _clamp(handle_up) * 0.9
    for x in (-0.3, 0.3):
        out.append(_bar(M, (x, 0.15 + H - 0.1, -D / 2 + 0.1), (x, 0.15 + H + hu, -D / 2 + 0.1), 0.04, STEEL, n=6))
    out.append(_box(M @ trans(0, 0.15 + H + hu + 0.04, -D / 2 + 0.1), (0.75, 0.1, 0.12), (30, 30, 34)))
    out.append(_box(M @ trans(0, 0.15 + H + 0.05, 0.05), (0.5, 0.08, 0.12), (30, 30, 34)))
    return out


# ================================================================= twitch FX
def _arrow_img(lit):
    def d(dr, im):
        W, H = 256, 192
        base = ARROW if lit else (170, 92, 30)
        hi = ARROW_HI if lit else (200, 120, 50)
        pts = [(12, 62), (132, 62), (132, 12), (244, 96), (132, 180), (132, 130), (12, 130)]
        dr.polygon(pts, fill=INK + (255,))
        inner = [(30, 78), (148, 78), (148, 48), (214, 96), (148, 144), (148, 114), (30, 114)]
        dr.polygon(inner, fill=base + (255,))
        dr.polygon([(30, 78), (148, 78), (148, 48), (180, 72), (160, 90), (30, 90)], fill=hi + (255,))
    return _sheet_img(('arrow', lit), (256, 192), d)


def blinker_arrow(pos, on=1.0, size=1.0, dir=1, off_alpha=0.0):
    """The ORANGE car-blinker arrow: chunky black-outlined orange arrow billboard facing the camera.
    on 0..1 = lit (bright + hot glow + flare); at on=0 it shows only if off_alpha > 0 (dim amber).
    dir = +1 points screen-right, -1 screen-left. size = arrow width in world units (~0.5 beside a face)."""
    on = _clamp(on)
    p = _v(pos)
    out = []
    roll = 0.0 if dir >= 0 else 180.0
    if on > 0.02:
        out.append(_glow(p, 2.2 * size, (255, 150, 30), 0.6 * on))
        out.append(_glow(p, 1.2 * size, (255, 220, 120), 0.4 * on))
        out.append(_bb(p, size, size * 0.75, _arrow_img(True), 'tw_arrow1', alpha=1.0, roll=roll, add=False) |
                   {'emit': 0.6 + 0.4 * on, 'unlit': True})
    elif off_alpha > 0:
        out.append(_bb(p, size, size * 0.75, _arrow_img(False), 'tw_arrow0', alpha=off_alpha, roll=roll, add=False) |
                   {'emit': 0.3, 'unlit': True})
    return out


def blinker_cue(pos, dt, size=1.0, dir=1, hold=0.13, fade=0.08):
    """blinker_arrow driven by dt = seconds since a tw cue: full on for `hold`, quick fade, pop scale on attack."""
    if dt < 0 or dt > hold + fade:
        return []
    on = 1.0 if dt < hold else 1 - (dt - hold) / fade
    pop = 1.0 + 0.25 * max(0.0, 1 - dt / 0.06)
    return blinker_arrow(pos, on, size * pop, dir)


def click_ring(pos, t, size=1.0, n=10, cam=None, color=(255, 240, 200)):
    """Twitch 'click' FX: n short radial tick lines shooting out from pos for 0.25 s + tiny flash.
    cam = camera position (world) so the ring lies in the screen plane (default: faces +Z)."""
    if t < 0 or t > 0.25:
        return []
    p = _v(pos)
    F = _frame_to(p, (_v(cam) - p) if cam is not None else (0, 0, 1))
    u = t / 0.25
    out = []
    r0 = size * (0.35 + 0.6 * _ease_out(u))
    L = size * 0.32 * (1 - u) + 0.02
    for i in range(n):
        a = 2 * math.pi * i / n + 0.2
        c = _pt(F, math.cos(a) * (r0 + L / 2), math.sin(a) * (r0 + L / 2), 0)
        out.append(FX._add({'kind': 'box', 'size': (size * 0.06, L, size * 0.02), 'color': color,
                            'm': trans(*c) @ PL.F_rot(F) @ rot_z(math.degrees(a) - 90)}, 1 - u * 0.7))
    if t < 0.06:
        out.append(_glow(p, size * 0.9, (255, 255, 255), 1 - t / 0.06))
    return out


def _heart_img(col):
    def d(dr, im):
        dr.ellipse((8, 14, 66, 72), fill=col + (255,), outline=(255, 255, 255, 255), width=6)
        dr.ellipse((62, 14, 120, 72), fill=col + (255,), outline=(255, 255, 255, 255), width=6)
        dr.polygon([(12, 56), (116, 56), (64, 118)], fill=col + (255,))
        dr.line((12, 56, 64, 118), fill=(255, 255, 255, 255), width=6)
        dr.line((116, 56, 64, 118), fill=(255, 255, 255, 255), width=6)
        dr.ellipse((14, 20, 60, 66), fill=col + (255,))
        dr.ellipse((68, 20, 114, 66), fill=col + (255,))
        dr.polygon([(20, 58), (108, 58), (64, 108)], fill=col + (255,))
        dr.ellipse((28, 30, 44, 44), fill=(255, 220, 240, 255))
    return _sheet_img(('heart', col), (128, 128), d)


def blush_glow(pos, t, size=1.0, n=4, seed=0, k=1.0):
    """Tiny pink hearts + sparkles floating up around pos (a cheek / face point), looping; k fades."""
    if k <= 0:
        return []
    p = _v(pos)
    out = [_glow(p, 1.4 * size, BLUSH, 0.35 * k)]
    for i in range(n):
        r = _rng(seed, 101, i)
        u = (t * 0.7 + i / n + r.random() * 0.2) % 1.0
        q = p + np.array([r.uniform(-0.6, 0.6) * size + 0.12 * math.sin(t * 4 + i), (0.1 + 1.0 * u) * size, 0.15 * size])
        a = math.sin(math.pi * u) * k
        s = size * (0.22 + 0.1 * math.sin(t * 9 + i)) * (0.6 + 0.4 * _back(u / 0.25))
        out.append(_bb(q, s, s, _heart_img(BLUSH), 'tw_heart', alpha=a, roll=15 * math.sin(t * 5 + i), add=False) |
                   {'emit': 0.5, 'unlit': True})
        out.append(_glow(q + np.array([0.15 * size, 0.1 * size, 0]), 0.25 * size, (255, 220, 240), a * (0.5 + 0.5 * math.sin(t * 13 + i)),
                         kind='sparkle', roll=i * 30))
    return out


def _star_img(col):
    def d(dr, im):
        cx, cy, n = 128, 128, 10
        def pts(R, r):
            o = []
            for i in range(2 * n):
                a = math.pi * i / n - math.pi / 2
                rr = R if i % 2 == 0 else r
                rr *= 1.0 if i % 4 else 0.86
                o.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
            return o
        dr.polygon(pts(124, 62), fill=INK + (255,))
        dr.polygon(pts(108, 54), fill=col + (255,))
        dr.polygon(pts(64, 34), fill=(255, 255, 255, 255))
    return _sheet_img(('star', col), (256, 256), d)


def impact_star(pos, t, size=1.0, color=(255, 220, 40), life=0.35, roll=0.0):
    """Comic impact star (black-outlined jagged yellow burst with white core) popping at pos for `life` s."""
    if t < 0 or t > life:
        return []
    u = t / life
    s = size * 2.0 * _back(u / 0.35, 3.0) * (1 - 0.3 * max(0.0, u - 0.6) / 0.4)
    out = [_bb(pos, s, s, _star_img(color), ('tw_star', color), alpha=1.0 if u < 0.75 else (1 - u) / 0.25,
               roll=roll + 20 * u, add=False) | {'emit': 0.7, 'unlit': True}]
    if t < 0.08:
        out.append(_glow(pos, 3 * size, (255, 255, 230), 1 - t / 0.08))
    return out


def door_splinters(pos, t, dir=(0, 0, 1), size=1.2, seed=0, floor=0.0, n=26, star=True):
    """Kicked-in door burst: props_leg.splinters (wood shards that stay on the floor + dust + flash) plus an
    impact_star at the hit point."""
    out = PL.splinters(pos, t, dir=dir, n=n, size=size, seed=seed, floor=floor)
    if star:
        out += impact_star(_v(pos) - _unit(dir) * 0.3, t, size=1.6 * size)
    return out
