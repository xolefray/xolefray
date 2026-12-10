"""props_ch.py - faceted props + FX for "Why do you randomly choke on your own saliva?" (low-poly, flat-shaded).

Every function returns a list of engine items and is a pure function of its arguments (t in seconds since the
event, k = progress 0..1; seeded RNG per object, never hash()). World units: a toon person is ~5.3 tall.
`m=` (a 4x4) overrides pos/rot; `scale` multiplies. Props never call toon landmarks: pass hand frames
(e.g. T.hand_upright(...)) or world points (e.g. T.eye_points(...)) in. No brand names (generic words only).
See briefs/API_CHOKE_props.md; sheet: python3 tests/props/choke_props_sheet.py [substring ...]

PROPS   restaurant_table, table_setting, candle, candle_flicker, wine_glass, plate, breadstick_basket, cake,
        dessert_cart, crime_scene_tape, light_bar, giant_butter, stretcher, can_straw, straw_tip,
        new_identity_folder, giant_pen, pen_tip, rubber_stamp, paper_sheet, water_glass, cardboard_box,
        pistol, muzzle_point
FX      dessert_crash, police_lights, police_look, police_flood, slap_impact, scribble, stamp_mark, tears_spray,
        cutaway_image, choke_cutaway, cutaway_scene, purple_steam, strain_marks, anger_vein, vibrate_lines,
        vibrate_offset
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m
import toon as T
import fx_ss as FX
import props_leg as PL
import props_tw as TW
from props_leg import (_rng, _v, _unit, _clamp, _mix, _M, _pt, _sc, _mesh, _gem, _bar, _flat, _tquad, _bb, _glow,
                       _frame_to, _seg_frame, _font, _cache, _ease_out, _back, F_rot)
from props_tw import _box, _disc, _floor_disc, _ballistic, impact_star

# ----------------------------------------------------------------- palette
CLOTH = (250, 248, 242)
CLOTH_D = (214, 210, 204)
WOOD = (120, 70, 40)
PLATE = (252, 252, 250)
PLATE_RIM = (190, 200, 215)
STEEL = (196, 204, 216)
STEEL_D = (120, 128, 140)
GLASS = (210, 236, 255)
WINE = (150, 16, 50)
WAX = (252, 246, 228)
BRASS = (230, 180, 60)
FLAME_Y = (255, 236, 110)
FLAME_O = (255, 150, 30)
WARM = (255, 170, 70)
BREAD = (252, 214, 100)
BREAD_D = (212, 150, 50)
WICKER = (170, 110, 50)
WICKER_D = (120, 72, 32)
SPONGE = (250, 214, 150)
CHOC = (110, 60, 40)
CREAM = (255, 248, 236)
CHERRY = (220, 20, 40)
PINK = (255, 150, 190)
TAPE_Y = (255, 214, 20)
INK = (24, 22, 28)
COP_R = (255, 40, 40)
COP_B = (40, 90, 255)
BUTTER = (255, 222, 96)
BUTTER_D = (236, 190, 60)
WRAP = (250, 250, 246)
WRAP_B = (40, 110, 220)
MATTRESS = (240, 244, 248)
PILLOW = (255, 255, 255)
RAIL = (180, 188, 200)
TIRE = (30, 30, 34)
CAN_G = TW.CAN_G
STRAW_W = (255, 255, 255)
STRAW_G = (40, 200, 90)
FOLDER = (210, 30, 40)
FOLDER_D = (150, 16, 26)
PAPER = (250, 250, 244)
PEN = (30, 80, 210)
GOLD = (240, 190, 60)
STAMP_R = (220, 30, 40)
STAMP_W = (150, 90, 50)
WATER = (120, 190, 255)
BOX = (200, 150, 90)
BOX_D = (160, 112, 64)
BOX_TAPE = (220, 186, 130)
GUN = (52, 54, 62)
GUN_D = (30, 30, 36)
PURPLE = (120, 40, 160)
STEAM_P = (180, 110, 230)
TEAR = PL.TEAR


def _loft(key, rings, shape=('ngon', 8), caps=(True, True)):
    return T._loft(('ch',) + (key if isinstance(key, tuple) else (key,)), rings, shape=shape, caps=caps)


def _img(key, size, draw):
    def make():
        im = Image.new('RGBA', size, (0, 0, 0, 0))
        draw(ImageDraw.Draw(im), im)
        return im
    return _cache(('ch', key), make)


def _two_sided(M, w, h, img, key, off=0.012, **kw):
    """Text quad readable from both sides (the engine draws quads mirrored from behind)."""
    return [_tquad(M @ trans(0, 0, off), w, h, img, key, **kw),
            _tquad(M @ trans(0, 0, -off) @ rot_y(180), w, h, img, key, **kw)]


def _cam_frame(p, cam):
    return _frame_to(p, (_v(cam) - _v(p)) if cam is not None else (0, 0, 1))


# ================================================================= table setting
TABLE_H = 2.45      # tabletop height for restaurant_table


def restaurant_table(pos=(0, 0, 0), yaw=0.0, size=(3.0, 2.2), h=TABLE_H, scale=1.0):
    """Small table with a white tablecloth that drapes to ~0.45 above the floor. pos = floor centre.
    Top surface at y = pos.y + h*scale (use table_setting(top=...) on it)."""
    M = trans(*_v(pos)) @ rot_y(yaw) @ scale_m(scale)
    w, d = size
    out = [_box(M @ trans(0, h - 0.06, 0), (w, 0.12, d), CLOTH),
           _box(M @ trans(0, h - 0.6, 0), (w + 0.08, 1.0, d + 0.08), CLOTH_D, bevel=False),
           _bar(M, (0, 0.05, 0), (0, h - 1.0, 0), 0.14, WOOD, n=6),
           _box(M @ trans(0, 0.05, 0), (1.1, 0.1, 1.1), WOOD)]
    return out


def plate(pos=None, rot=(0, 0, 0), scale=1.0, m=None, r=0.42, food=None):
    """Flat white plate (origin = bottom centre). food: None | 'pasta' | 'steak'."""
    M = _M(pos, rot, scale, m)
    out = [_mesh(_loft('plate', [(0, r * 0.55, r * 0.55), (0.03, r * 0.8, r * 0.8), (0.06, r, r), (0.07, r * 0.96, r * 0.96)],
                       ('ngon', 12)), M, PLATE),
           _mesh(_loft('platerim', [(0.06, r * 1.0, r * 1.0), (0.072, r * 0.82, r * 0.82)], ('ngon', 12)), M, PLATE_RIM)]
    if food == 'pasta':
        out.append(_gem(M @ trans(0, 0.1, 0) @ scale_m(1, 0.45, 1), r * 0.5, (250, 200, 90)))
        out.append(_gem(M @ trans(0.04, 0.17, 0.02) @ scale_m(1, 0.5, 1), r * 0.24, (220, 50, 40)))
    elif food == 'steak':
        out.append(_gem(M @ trans(0, 0.08, 0) @ scale_m(1.3, 0.35, 0.9), r * 0.45, (130, 60, 40)))
    return out


def _fork(M):
    out = [_box(M @ trans(0, 0.012, -0.08), (0.05, 0.02, 0.42), STEEL, bevel=False)]
    for i in (-1, 0, 1):
        out.append(_box(M @ trans(i * 0.03, 0.012, 0.2), (0.018, 0.02, 0.16), STEEL, bevel=False))
    return out


def _knife(M):
    return [_box(M @ trans(0, 0.012, -0.12), (0.05, 0.022, 0.3), STEEL_D, bevel=False),
            _box(M @ trans(0, 0.01, 0.15), (0.075, 0.016, 0.28), STEEL, bevel=False)]


def candle_flicker(t, seed=0):
    """Flame level ~0.75..1.1 (deterministic). Feed it to a warm light/glow if you like."""
    return 0.92 + 0.08 * math.sin(t * 13.0 + seed) + 0.06 * math.sin(t * 29.0 + 2 * seed) + 0.04 * math.sin(t * 47.0 + seed)


def candle(pos=(0, 0, 0), t=0.0, scale=1.0, lit=True, seed=0, glow=1.0, h=0.7):
    """Brass holder + white faceted candle, flickering faceted flame + warm additive glow. pos = base on the table."""
    M = trans(*_v(pos)) @ scale_m(scale)
    s = scale
    out = [_mesh(_loft('cholder', [(0, 0.2, 0.2), (0.05, 0.2, 0.2), (0.08, 0.08, 0.08), (0.22, 0.06, 0.06),
                                   (0.26, 0.12, 0.12), (0.3, 0.12, 0.12)], ('ngon', 8)), M, BRASS, emit=0.15),
           _mesh(_loft(('candle', h), [(0.28, 0.075, 0.075), (0.28 + h, 0.075, 0.075), (0.3 + h, 0.06, 0.06)], ('ngon', 8)),
                 M, WAX, emit=0.25),
           _bar(M, (0, 0.28 + h, 0), (0, 0.36 + h, 0), 0.012, INK, n=4)]
    if lit:
        f = candle_flicker(t, seed)
        sway = 6 * math.sin(t * 9.0 + seed) + 4 * math.sin(t * 23.0)
        F = M @ trans(0, 0.36 + h, 0) @ rot_z(sway) @ scale_m(1, f, 1)
        out.append(_mesh(_loft('flame', [(0, 0.04, 0.04), (0.06, 0.07, 0.07), (0.16, 0.05, 0.05), (0.3, 0.005, 0.005)],
                               ('ngon', 6)), F, FLAME_O, unlit=True, emit=1.0, cast=False))
        out.append(_mesh(_loft('flamein', [(0.01, 0.03, 0.03), (0.06, 0.045, 0.045), (0.18, 0.006, 0.006)], ('ngon', 6)),
                         F @ trans(0, 0, 0.01) @ scale_m(1.05, 1, 1.05), FLAME_Y, unlit=True, emit=1.0, cast=False))
        c = _pt(M, 0, 0.5 + h, 0)
        out.append(_glow(c, 0.9 * s * f, (255, 220, 150), 0.7 * glow))
        out.append(_glow(c, 2.6 * s * f, WARM, 0.35 * glow))
    return out


def wine_glass(pos=None, rot=(0, 0, 0), scale=1.0, m=None, wine=0.6, color=WINE):
    """Faceted wine glass 0.8 tall (origin = bottom of the foot). wine 0..1 = fill of the bowl."""
    M = _M(pos, rot, scale, m)
    out = [_mesh(_loft('wgfoot', [(0, 0.17, 0.17), (0.025, 0.15, 0.15), (0.04, 0.03, 0.03)], ('ngon', 10)), M, GLASS,
                 alpha=0.7, emit=0.3),
           _bar(M, (0, 0.03, 0), (0, 0.36, 0), 0.025, GLASS, n=6, alpha=0.7, emit=0.3),
           _mesh(_loft('wgbowl', [(0.34, 0.02, 0.02), (0.4, 0.13, 0.13), (0.52, 0.19, 0.19), (0.66, 0.18, 0.18), (0.8, 0.15, 0.15)],
                       ('ngon', 10), caps=(True, False)), M, GLASS, alpha=0.35, emit=0.35, cast=False),
           _mesh(_loft('wgrim', [(0.79, 0.152, 0.152), (0.81, 0.15, 0.15)], ('ngon', 10)), M, (255, 255, 255), emit=0.6, alpha=0.8)]
    w = _clamp(wine)
    if w > 0.02:
        yt = 0.37 + 0.33 * w
        rt = 0.13 + 0.07 * min(1.0, (yt - 0.4) / 0.12) if yt > 0.4 else 0.13
        out.append(_mesh(_loft(('wgwine', round(w, 2)), [(0.36, 0.03, 0.03), (0.4, 0.12, 0.12), (yt, min(0.18, rt), min(0.18, rt))],
                               ('ngon', 10)), M, color, emit=0.2))
    return out


def table_setting(top=(0, TABLE_H, 0), yaw=0.0, t=0.0, scale=1.0, places=(1, -1), candle_on=True, wine=(0.6, 0.6),
                  food=None, spread=0.75):
    """Two place settings facing each other across local Z (place +1 = near the +Z edge), each a plate,
    fork (left) + knife (right) and a wine glass; a flickering candle in the middle. top = tabletop centre."""
    M = trans(*_v(top)) @ rot_y(yaw) @ scale_m(scale)
    out = []
    for i, sd in enumerate(places):
        P = M @ trans(0, 0, sd * spread) @ rot_y(0 if sd > 0 else 180)
        out += plate(m=P, food=food)
        out += _fork(P @ trans(-0.6, 0, 0))
        out += _knife(P @ trans(0.6, 0, 0))
        out += wine_glass(m=P @ trans(0.55, 0, -0.5), wine=wine[i % len(wine)])
    if candle_on:
        out += candle(_pt(M, -0.05, 0, 0), t, scale=scale, seed=3)
        out += candle(_pt(M, 0.3, 0, 0.12), t, scale=scale * 0.85, seed=7, h=0.5)
    return out


def breadstick_basket(pos=None, rot=(0, 0, 0), scale=1.0, m=None, n=8, seed=0):
    """Woven wicker basket (origin = bottom, 0.5 tall) with n yellow faceted breadsticks fanned up (~1.3 tall)."""
    M = _M(pos, rot, scale, m)
    out = [_mesh(_loft('bask', [(0, 0.28, 0.2), (0.4, 0.4, 0.3), (0.45, 0.42, 0.32)], ('ngon', 8)), M, WICKER),
           _mesh(_loft('baskband', [(0.1, 0.32, 0.23), (0.18, 0.35, 0.25)], ('ngon', 8)), M @ scale_m(1.03, 1, 1.03), WICKER_D),
           _mesh(_loft('baskband2', [(0.28, 0.37, 0.27), (0.35, 0.39, 0.29)], ('ngon', 8)), M @ scale_m(1.03, 1, 1.03), WICKER_D),
           _mesh(_loft('basknap', [(0.4, 0.39, 0.29), (0.47, 0.36, 0.26)], ('ngon', 8)), M, (230, 60, 60))]
    for i in range(n):
        r = _rng(seed, 5, i)
        a = (i - (n - 1) / 2) / max(1, n - 1)
        b = M @ trans(a * 0.5, 0.1, r.uniform(-0.1, 0.1))
        top = _pt(b, a * 0.55 + r.uniform(-0.05, 0.05), 1.25 + r.uniform(-0.15, 0.1), r.uniform(-0.15, 0.15))
        out.append(_bar(np.eye(4), _pt(b, 0, 0, 0), top, 0.075 * _sc(M), BREAD if i % 3 else BREAD_D, n=6))
        out.append(_gem(trans(*top) @ rot_y(i * 40), 0.06 * _sc(M), BREAD_D))
    return out


# ================================================================= desserts
def cake(pos=None, rot=(0, 0, 0), scale=1.0, m=None, kind=0, squash=0.0):
    """Layer cake (origin = bottom, ~0.5 tall, r 0.36). kind 0 strawberry-cream, 1 chocolate, 2 pink.
    squash 0..1 flattens it into a splat (for the crash)."""
    M = _M(pos, rot, scale, m)
    q = _clamp(squash)
    M = M @ scale_m(1 + 0.8 * q, 1 - 0.75 * q, 1 + 0.8 * q)
    body = (SPONGE, CHOC, PINK)[kind % 3]
    top = (CREAM, (150, 90, 60), CREAM)[kind % 3]
    out = [_mesh(_loft('cake', [(0, 0.36, 0.36), (0.2, 0.36, 0.36)], ('ngon', 10)), M, body),
           _mesh(_loft('cakefill', [(0.2, 0.37, 0.37), (0.25, 0.37, 0.37)], ('ngon', 10)), M, CREAM if kind != 1 else CHOC),
           _mesh(_loft('cake2', [(0.25, 0.36, 0.36), (0.42, 0.36, 0.36)], ('ngon', 10)), M, body),
           _mesh(_loft('caketop', [(0.42, 0.37, 0.37), (0.48, 0.35, 0.35), (0.5, 0.3, 0.3)], ('ngon', 10)), M, top)]
    if q < 0.5:
        for i in range(6):
            a = 2 * math.pi * i / 6
            out.append(_gem(M @ trans(0.27 * math.cos(a), 0.53, 0.27 * math.sin(a)), 0.055, CREAM))
        out.append(_gem(M @ trans(0, 0.6, 0), 0.08, CHERRY))
    return out


def dessert_cart(pos=(0, 0, 0), yaw=0.0, scale=1.0, tip=0.0, loaded=True, tip_dir=1):
    """Chrome two-shelf dessert cart 2.2 x 1.2, shelves at y 1.0 and 2.0, push handle at -X, 4 casters.
    Top: 2 cakes + a stack of plates + glasses; bottom: a cake. tip 0..1 rolls it 90 deg onto its +Z side
    (tip_dir -1 = onto -Z). pos = floor centre. Top shelf world height = 2.0 * scale."""
    k = _back(_clamp(tip), 1.4) if tip > 0 else 0.0
    W, D = 2.2, 1.2
    piv = trans(0, 0, tip_dir * D / 2) @ rot_x(tip_dir * 90 * k) @ trans(0, 0, -tip_dir * D / 2)
    M = trans(*_v(pos)) @ rot_y(yaw) @ scale_m(scale) @ piv
    out = []
    for y in (1.0, 2.0):
        out.append(_box(M @ trans(0, y, 0), (W, 0.08, D), STEEL))
        out.append(_box(M @ trans(0, y + 0.1, D / 2), (W, 0.14, 0.04), BRASS, bevel=False))
        out.append(_box(M @ trans(0, y + 0.1, -D / 2), (W, 0.14, 0.04), BRASS, bevel=False))
    for sx in (-1, 1):
        for sz in (-1, 1):
            out.append(_bar(M, (sx * (W / 2 - 0.06), 0.25, sz * (D / 2 - 0.06)), (sx * (W / 2 - 0.06), 2.05, sz * (D / 2 - 0.06)),
                            0.04, STEEL_D, n=6))
            out.append(_mesh(_loft('caster', [(-0.12, 0.12, 0.05), (0.12, 0.12, 0.05)], ('ngon', 8)),
                             M @ trans(sx * (W / 2 - 0.06), 0.13, sz * (D / 2 - 0.06)) @ rot_z(90), TIRE))
    out.append(_bar(M, (-W / 2 - 0.05, 2.1, -0.45), (-W / 2 - 0.35, 2.6, -0.45), 0.04, STEEL_D))
    out.append(_bar(M, (-W / 2 - 0.05, 2.1, 0.45), (-W / 2 - 0.35, 2.6, 0.45), 0.04, STEEL_D))
    out.append(_bar(M, (-W / 2 - 0.35, 2.6, -0.5), (-W / 2 - 0.35, 2.6, 0.5), 0.05, BRASS))
    if loaded:
        out += cake(m=M @ trans(-0.5, 2.04, 0), kind=0)
        out += cake(m=M @ trans(0.45, 2.04, -0.1), kind=2, scale=0.85)
        for j in range(4):
            out += plate(m=M @ trans(0.6, 2.04 + 0.07 * j, 0.38), r=0.26)
        out += wine_glass(m=M @ trans(0.05, 2.04, 0.35), wine=0.0, scale=0.6)
        out += wine_glass(m=M @ trans(0.95, 2.04, -0.35), wine=0.0, scale=0.6)
        out += cake(m=M @ trans(0.2, 1.04, 0), kind=1, scale=0.95)
    return out


def _splat(p, r, c, yaw, n=5, seed=0):
    out = [_floor_disc(p, r, c, rz=r * 0.75, yaw=yaw)]
    for i in range(n):
        rr = _rng(seed, 9, i)
        a = math.radians(yaw) + 2 * math.pi * i / n + rr.uniform(-0.3, 0.3)
        d = r * rr.uniform(1.1, 1.6)
        out.append(_floor_disc(p + np.array([math.cos(a) * d, 0, math.sin(a) * d]), r * rr.uniform(0.2, 0.38), c, lift=0.016))
    return out


def dessert_crash(t, origin, dir=(0, 0, 1), yaw=0.0, floor=0.0, size=1.0, seed=0, star=True):
    """The cart is speared at t=0: it tips over along dir (0.35 s), 3 cakes + 6 plates + 4 glasses + cream
    globs fly out and smash. Cakes land as squashed splats, plates break into shards, glasses shatter into
    sparkly bits, cream splats stay on the floor. origin = cart floor centre. t<0 = the intact cart."""
    o = _v(origin)
    d = _unit(np.array([dir[0], 0, dir[2]]))
    # cart yaw so that its local +Z = dir
    cy = math.degrees(math.atan2(d[0], d[2]))
    if t < 0:
        return dessert_cart(o, cy, size)
    out = dessert_cart(o + d * 0.4 * size * _ease_out(t / 0.35), cy, size, tip=t / 0.35, loaded=False, tip_dir=1)
    e1 = np.array([d[2], 0, -d[0]])
    g = 18.0
    top = o + np.array([0, 2.1 * size, 0])
    # cakes
    for i in range(3):
        r = _rng(seed, 21, i)
        v = (d * r.uniform(3, 6) + e1 * r.uniform(-3, 3)) * size + np.array([0, r.uniform(5, 8) * size, 0])
        q, land, tl = _ballistic(top + e1 * (i - 1) * 0.6 * size, v, t, g, floor)
        if land:
            k = _ease_out((t - tl) / 0.1)
            out += cake(m=trans(*q) @ rot_y(r.uniform(0, 360)), kind=i, scale=size, squash=0.8 * k)
            out += _splat(np.array([q[0], floor, q[2]]), 0.7 * size * k, (CREAM, CHOC, PINK)[i], r.uniform(0, 360), seed=seed * 7 + i)
        else:
            out += cake(m=trans(*q) @ rot_y(400 * t * (1 if i % 2 else -1)) @ rot_x(r.uniform(200, 500) * t) @ trans(0, -0.25, 0),
                        kind=i, scale=size)
    # plates -> shards
    for i in range(6):
        r = _rng(seed, 23, i)
        v = (d * r.uniform(2, 7) + e1 * r.uniform(-5, 5)) * size + np.array([0, r.uniform(4, 9) * size, 0])
        q, land, tl = _ballistic(top, v, t, g, floor)
        if not land:
            out += plate(m=trans(*q) @ rot_y(r.uniform(0, 360)) @ rot_x(r.uniform(400, 900) * t) @ rot_z(90 * i), r=0.3 * size)
        else:
            for j in range(4):
                rj = _rng(seed, 24, i, j)
                a = 2 * math.pi * j / 4 + rj.uniform(0, 1)
                sp = min(t - tl, 0.2) / 0.2
                pj = np.array([q[0] + math.cos(a) * 0.35 * sp * size, floor + 0.03, q[2] + math.sin(a) * 0.35 * sp * size])
                out.append(_mesh(TW._extrude('shard', [(0, 0), (0.25, 0.05), (0.08, 0.22)], 0.04),
                                 trans(*pj) @ rot_y(math.degrees(a) + rj.uniform(0, 90)) @ rot_x(90) @ scale_m(size),
                                 PLATE if j % 2 else PLATE_RIM))
    # glasses -> shatter
    for i in range(4):
        r = _rng(seed, 25, i)
        v = (d * r.uniform(2, 5) + e1 * r.uniform(-4, 4)) * size + np.array([0, r.uniform(5, 9) * size, 0])
        q, land, tl = _ballistic(top, v, t, g, floor)
        if not land:
            out += wine_glass(m=trans(*q) @ rot_x(r.uniform(300, 800) * t) @ trans(0, -0.4, 0), wine=0.0, scale=0.6 * size)
        else:
            dt = t - tl
            for j in range(7):
                rj = _rng(seed, 26, i, j)
                vj = np.array([rj.uniform(-2.5, 2.5), rj.uniform(1.5, 4), rj.uniform(-2.5, 2.5)]) * size
                qj, _, _ = _ballistic(q, vj, dt, g, floor, 0.02)
                out.append(_gem(trans(*qj) @ rot_y(j * 50) @ scale_m(1, 0.3, 1), 0.06 * size, GLASS, alpha=0.8, emit=0.5))
            if dt < 0.25:
                out.append(_glow(q + np.array([0, 0.2, 0]), 1.0 * size, (220, 240, 255), 1 - dt / 0.25, kind='sparkle', roll=i * 40))
    # cream globs
    for i in range(14):
        r = _rng(seed, 27, i)
        v = (d * r.uniform(2, 8) + e1 * r.uniform(-6, 6)) * size + np.array([0, r.uniform(3, 9) * size, 0])
        q, land, tl = _ballistic(top, v, t, g, floor)
        c = (CREAM, PINK, CHOC, CREAM, CHERRY)[i % 5]
        if not land:
            rr = size * r.uniform(0.1, 0.2)
            out.append(_gem(trans(*q) @ rot_y(i * 37 + 300 * t), (rr, rr * 0.8, rr), c))
        elif i % 2 == 0:
            out += _splat(np.array([q[0], floor, q[2]]), size * r.uniform(0.25, 0.4) * _ease_out((t - tl) / 0.1), c,
                          r.uniform(0, 360), n=3, seed=seed * 11 + i)
    if t < 1.2:
        out += FX.puff(o + np.array([0, 1.6 * size, 0]), t, seed=seed, size=1.3 * size, color=(255, 250, 245))
    if star:
        out += impact_star(o + np.array([0, 2.4 * size, 0]) - d * 0.6 * size, t, size=1.1 * size)
    return out


# ================================================================= crime scene + police
def _tape_img():
    def d(dr, im):
        W, H = 640, 112
        dr.rectangle((0, 0, W, H), fill=TAPE_Y + (255,))
        dr.rectangle((0, 0, W, 9), fill=INK + (255,))
        dr.rectangle((0, H - 9, W, H), fill=INK + (255,))
        dr.text((W / 2, H / 2 + 2), 'CRIME SCENE', font=_font(70), fill=INK + (255,), anchor='mm')
        for x in (14, W - 14):
            dr.polygon([(x - 8, H / 2), (x, H / 2 - 22), (x + 8, H / 2), (x, H / 2 + 22)], fill=INK + (255,))
    return _img('tape', (640, 112), d)


def crime_scene_tape(p0, p1, t_snap=1.0, width=0.42, sag=0.6, flutter=True):
    """Yellow tape with black CRIME SCENE text, readable from both sides. t_snap = s since the snap:
    < 0 nothing; 0..0.08 it shoots from p0 to p1; then it twangs taut (damped sag wobble ~0.4 s) and
    flutters slightly. Text segments are ~5.7*width long."""
    if t_snap < 0:
        return []
    a, b = _v(p0), _v(p1)
    reach = _ease_out(t_snap / 0.08)
    b = a + (b - a) * reach
    L = float(np.linalg.norm(b - a))
    if L < 0.05:
        return []
    seg = width * 5.7
    n = max(1, int(round(L / seg)))
    tt = max(0.0, t_snap - 0.08)
    sg = sag * math.exp(-9 * tt) * math.cos(34 * tt) if reach >= 1 else sag * 0.3 * reach
    x = _unit(b - a)
    out = []

    def P_(u):
        return a + (b - a) * u + np.array([0, -sg * 4 * u * (1 - u), 0])
    for i in range(n):
        u0, u1 = i / n, (i + 1) / n
        q0, q1 = P_(u0), P_(u1)
        xs = _unit(q1 - q0)
        z = _unit(np.cross(xs, [0, 1, 0]))
        y = np.cross(z, xs)
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = xs, y, z, (q0 + q1) / 2
        tw = 7 * math.sin(t_snap * 11 + i * 1.3) if flutter else 0.0
        M = M @ rot_x(tw)
        Ls = float(np.linalg.norm(q1 - q0)) * 1.01
        out.append(_flat(M, (Ls, width, 0.012), TAPE_Y, emit=0.25, cast=False))
        out += _two_sided(M, Ls, width, _tape_img(), 'ch_tape', unlit=True, emit=0.3)
    for p in (a, b):
        out.append(_gem(trans(*p), width * 0.35, (200, 200, 200)))
    return out


def police_lights(t, hz=2.0):
    """Red/blue alternating flash levels for the look/lights. Returns dict:
    red, blue (0..1, sharp double-strobe), color (rgb mix of the two, for light/ambient tints),
    level (max of both), phase (0 red half, 1 blue half)."""
    u = (t * hz) % 1.0
    def strobe(v):     # two quick pulses in each half period (v = 0..1 within the half)
        return 1.0 if v < 0.3 or 0.42 < v < 0.75 else 0.45
    red = strobe(u * 2) if u < 0.5 else 0.12
    blue = strobe((u - 0.5) * 2) if u >= 0.5 else 0.12
    tot = red + blue
    col = tuple(int((COP_R[i] * red + COP_B[i] * blue) / tot) for i in range(3))
    return {'red': red, 'blue': blue, 'color': col, 'level': max(red, blue), 'phase': 0 if u < 0.5 else 1}


def police_look(lk, t, k=1.0, hz=2.0):
    """Copy of a look dict (from world.look) tinted by the police strobe: ambient/key colours and grade swing
    red <-> blue, bloom up. k 0..1 = strength (ramp it on the smash cut)."""
    pl = police_lights(t, hz)
    d = {kk: (dict(v) if isinstance(v, dict) else v) for kk, v in lk.items()}
    c = pl['color']
    lv = pl['level'] * k
    li = dict(d.get('light') or {})
    li['ambient_color'] = _mix(li.get('ambient_color', (255, 255, 255)), c, 0.75 * lv)
    li['color'] = _mix(li.get('color', (255, 255, 255)), c, 0.8 * lv)
    li['ambient'] = li.get('ambient', 0.62) * (1 - 0.2 * k) + 0.15 * lv
    d['light'] = li
    po = dict(d.get('post') or {})
    po['grade'] = _mix(po.get('grade', (255, 255, 255)), _mix(c, (255, 255, 255), 0.4), 0.6 * lv)
    po['bloom'] = max(po.get('bloom', 0.2), 0.35 * k)
    d['post'] = po
    return d


def police_flood(points, t, size=6.0, k=1.0, hz=2.0):
    """Big additive red/blue glow sprites at world points (e.g. window centres): the light pouring in."""
    pl = police_lights(t, hz)
    out = []
    for i, p in enumerate(points):
        swap = i % 2
        r, b = (pl['red'], pl['blue']) if not swap else (pl['blue'], pl['red'])
        if r > 0.3:
            out.append(_glow(_v(p), size, COP_R, 0.8 * r * k))
        if b > 0.3:
            out.append(_glow(_v(p), size, COP_B, 0.9 * b * k))
    return out


def light_bar(pos=(0, 0, 0), yaw=0.0, t=0.0, scale=1.0, hz=2.0, glow=1.0):
    """Police light bar 2.0 long (red dome left, blue right) on a black base, strobing with police_lights.
    pos = bottom centre (put it on a car roof or the floor of a shot)."""
    pl = police_lights(t, hz)
    M = trans(*_v(pos)) @ rot_y(yaw) @ scale_m(scale)
    out = [_box(M @ trans(0, 0.08, 0), (2.0, 0.16, 0.5), INK), _box(M @ trans(0, 0.2, 0), (0.4, 0.14, 0.42), (200, 200, 210))]
    for sx, col, lv in ((-1, COP_R, pl['red']), (1, COP_B, pl['blue'])):
        c = _mix(col, (255, 255, 255), 0.35 * lv)
        D = M @ trans(sx * 0.6, 0.16, 0)
        out.append(_mesh(_loft('ldome', [(0, 0.38, 0.22), (0.18, 0.38, 0.22), (0.3, 0.25, 0.15)], ('ngon', 8)), D,
                         _mix(_mix(col, INK, 0.4), c, lv), emit=0.3 + 0.7 * lv, unlit=lv > 0.5))
        if lv > 0.5:
            p = _pt(D, 0, 0.2, 0)
            out.append(_glow(p, 2.2 * _sc(M), col, 0.8 * glow))
            out.append(_glow(p, 0.9 * _sc(M), (255, 255, 255), 0.6 * glow))
    return out


# ================================================================= chef / stretcher / can
def _butter_img():
    def d(dr, im):
        W, H = 512, 160
        dr.rectangle((0, 0, W, H), fill=WRAP + (255,))
        dr.rectangle((0, 18, W, 34), fill=WRAP_B + (255,))
        dr.rectangle((0, H - 34, W, H - 18), fill=WRAP_B + (255,))
        dr.text((W / 2, H / 2 + 2), 'BUTTER', font=_font(84), fill=WRAP_B + (255,), anchor='mm')
    return _img('butter', (512, 160), d)


def giant_butter(pos=None, rot=(0, 0, 0), scale=1.0, m=None, peel=0.45):
    """Huge yellow butter stick 2.6 long (local X) x 0.75 x 0.75, origin = centre. The white/blue BUTTER
    wrapper covers the +X end; peel 0..1 = how far it is peeled back (a flap hangs off its edge)."""
    M = _M(pos, rot, scale, m)
    L, s = 2.6, 0.75
    pe = _clamp(peel)
    wl = L * (0.85 - 0.45 * pe)              # wrapped length from the +X end
    out = [_box(M, (L, s, s), BUTTER, emit=0.1),
           _box(M @ trans(-L / 2 + 0.02, 0, 0), (0.06, s * 0.9, s * 0.9), BUTTER_D, bevel=False)]
    W = M @ trans(L / 2 - wl / 2 + 0.01, 0, 0)
    out.append(_box(W, (wl + 0.03, s + 0.04, s + 0.04), WRAP, bevel=False))
    for R in (rot_x(0), rot_x(180)):
        out.append(_tquad(W @ R @ trans(0, 0, s / 2 + 0.03), min(wl * 0.95, 1.7), 0.5, _butter_img(), 'ch_butter'))
    out.append(_tquad(W @ rot_x(-90) @ trans(0, 0, s / 2 + 0.03), min(wl * 0.95, 1.7), 0.5, _butter_img(), 'ch_butter'))
    out.append(_flat(M @ trans(L / 2 - wl, s / 2 + 0.02, 0) @ rot_z(35 + 40 * pe) @ trans(-0.25, 0, 0), (0.5, 0.02, s + 0.04), WRAP))
    return out


STRETCHER_TOP = 2.2       # mattress top height


def stretcher(pos=(0, 0, 0), yaw=0.0, scale=1.0, k_roll=0.0, t=0.0, rattle=1.0):
    """Rolling hospital stretcher: long axis local X (pillow/head end at +X, raised backrest), mattress top at
    y ~ STRETCHER_TOP, side rails, X legs, 4 caster wheels. k_roll = distance rolled (world units) -> wheel spin;
    t + rattle add a little rattle. Lay the rider along +X with the back on the backrest (~30 deg)."""
    jit = rattle * 0.02 * math.sin(t * 50.0) if rattle else 0.0
    M = trans(*_v(pos)) @ rot_y(yaw) @ scale_m(scale)
    B = M @ trans(0, jit, 0)
    Lm = 3.6
    out = [_box(B @ trans(0, 1.85, 0), (Lm, 0.12, 1.2), RAIL),
           _box(B @ trans(-0.5, 2.05, 0), (Lm - 1.2, 0.3, 1.05), MATTRESS),
           _box(B @ trans(1.05, 2.0, 0) @ rot_z(30) @ trans(0.55, 0.15, 0), (1.3, 0.3, 1.05), MATTRESS),
           _box(B @ trans(1.05, 2.0, 0) @ rot_z(30) @ trans(1.0, 0.42, 0), (0.45, 0.25, 0.85), PILLOW),
           _box(B @ trans(-0.2, 2.24, 0), (1.8, 0.08, 1.1), (120, 190, 230))]          # blue blanket strip
    for sz in (-1, 1):
        out.append(_bar(B, (-1.7, 2.35, sz * 0.62), (1.0, 2.35, sz * 0.62), 0.035, RAIL))
        for x in (-1.6, -0.3, 0.9):
            out.append(_bar(B, (x, 1.9, sz * 0.62), (x, 2.35, sz * 0.62), 0.03, RAIL))
        out.append(_bar(B, (-1.4, 1.8, sz * 0.45), (1.4, 0.35, sz * 0.45), 0.05, STEEL_D))
        out.append(_bar(B, (1.4, 1.8, sz * 0.45), (-1.4, 0.35, sz * 0.45), 0.05, STEEL_D))
    out.append(_bar(B, (-1.4, 0.35, -0.5), (-1.4, 0.35, 0.5), 0.05, STEEL_D))
    out.append(_bar(B, (1.4, 0.35, -0.5), (1.4, 0.35, 0.5), 0.05, STEEL_D))
    spin = -math.degrees(k_roll / 0.2)
    for sx in (-1.4, 1.4):
        for sz in (-0.5, 0.5):
            out.append(_bar(M, (sx, 0.35, sz), (sx, 0.22, sz), 0.03, STEEL_D))
            W = M @ trans(sx, 0.2, sz) @ rot_z(spin) @ rot_x(90)
            out.append(_mesh(_loft('wheel', [(-0.05, 0.2, 0.2), (0.05, 0.2, 0.2)], ('ngon', 8)), W, TIRE))
            out.append(_box(W @ trans(0, 0.06, 0), (0.08, 0.02, 0.3), STEEL, bevel=False))
    return out


def can_straw(pos=None, rot=(0, 0, 0), scale=1.0, m=None, bend=1.0):
    """Generic green can (props_tw.energy_can geometry, open, no bolt) with a white band + leaf and a white/green
    striped bendy straw. Origin = can centre, axis +Y (0.72 tall). The straw bends toward local -Z (put
    the drinker's mouth there); straw_tip(M) gives the world tip. Hand: m = T.hand_upright(...)."""
    M = _M(pos, rot, scale, m)
    out = [it for it in TW.energy_can(m=M, state='open') if it.get('tex_key') != 'tw_bolt']
    out.append(_mesh(_loft('canwh', [(-0.05, 0.252, 0.252), (0.1, 0.252, 0.252)], ('ngon', 10)), M, (250, 250, 245)))
    for yaw in (0, 180):
        out.append(_gem(M @ rot_y(yaw) @ trans(0, 0.025, 0.255) @ rot_z(30) @ scale_m(1, 0.45, 0.2), 0.09, (30, 140, 50)))
    pts = _straw_pts(bend)
    for i in range(len(pts) - 1):
        out.append(_bar(M, pts[i], pts[i + 1], 0.03, STRAW_W if i % 2 == 0 else STRAW_G, n=6))
    return out


def _straw_pts(bend=1.0):
    b = _clamp(bend)
    pts = [(0, 0.15, 0.03), (0, 0.34, 0.03), (0, 0.48, 0.03), (0, 0.58, 0.03)]
    a0 = 0.0
    p = np.array(pts[-1], float)
    for i in range(4):
        a0 += math.radians(18 * b)
        p = p + np.array([0, math.cos(a0) * 0.06, -math.sin(a0) * 0.06])
        pts.append(tuple(p))
    for i in range(2):
        p = p + np.array([0, math.cos(a0) * 0.13, -math.sin(a0) * 0.13])
        pts.append(tuple(p))
    return pts


def straw_tip(M, bend=1.0):
    """World point of the straw tip for a can_straw placed with matrix M (scale included)."""
    return _pt(_v(M), *_straw_pts(bend)[-1])


# ================================================================= interrogation
def _label_img(text, fg=INK, bg=(255, 255, 255), w=512, h=160, px=72):
    def d(dr, im):
        dr.rectangle((0, 0, w, h), fill=bg + (255,))
        dr.rectangle((6, 6, w - 6, h - 6), outline=fg + (255,), width=6)
        dr.text((w / 2, h / 2 + 2), text, font=_font(px), fill=fg + (255,), anchor='mm')
    return _img(('label', text, fg, bg), (w, h), d)


def new_identity_folder(pos=None, rot=(0, 0, 0), scale=1.0, m=None, slap=1.0, open_=0.0):
    """Thick red folder 1.6 x 0.28 x 1.15 lying flat (origin = bottom centre, label on top facing +Y, read from
    +Z), cream page edges, white NEW IDENTITY label and a CLASSIFIED strip. slap 0..1: 0 = held 1.4 above and
    tilted 25 deg, 1 = slammed flat (ease-in fall, 1-frame squash at the end). Use slap_impact on contact."""
    s = _clamp(slap)
    fall = s * s
    lift = 1.4 * (1 - fall)
    sq = 1 - 0.25 * max(0.0, (s - 0.9) / 0.1)
    M = _M(pos, rot, scale, m) @ trans(0, lift, 0) @ rot_x(-25 * (1 - fall)) @ rot_z(8 * (1 - fall)) @ scale_m(1, sq, 1)
    W, H, D = 1.6, 0.28, 1.15
    out = [_box(M @ trans(0, 0.03, 0), (W, 0.06, D), FOLDER_D),
           _box(M @ trans(0.02, H / 2, 0), (W - 0.1, H - 0.08, D - 0.08), PAPER, bevel=False),
           _box(M @ trans(-W / 2 + 0.03, H / 2, 0), (0.06, H, D), FOLDER_D, bevel=False)]
    T_ = M @ trans(0, H - 0.03, 0) @ trans(-W / 2, 0, 0) @ rot_z(130 * _clamp(open_)) @ trans(W / 2, 0, 0)
    out.append(_box(T_, (W, 0.06, D), FOLDER))
    out.append(_tquad(T_ @ trans(0.05, 0.032, -0.05) @ rot_x(-90), 1.3, 0.42, _label_img('NEW IDENTITY', px=64), 'ch_newid', emit=0.2))
    out.append(_tquad(T_ @ trans(0.05, 0.032, 0.36) @ rot_x(-90), 0.8, 0.16, _label_img('CLASSIFIED', fg=(255, 255, 255),
                                                                                         bg=INK, px=80, h=150), 'ch_class'))
    return out


def slap_impact(pos, t, size=1.0, seed=0):
    """Folder / stamp slam: white flash, flat shock ring, impact star and two flying paper slips (0.5 s)."""
    if t < 0 or t > 0.6:
        return []
    p = _v(pos)
    out = impact_star(p + np.array([0, 0.3 * size, 0]), t, size=0.6 * size)
    u = t / 0.4
    if u < 1:
        out.append(_glow(p + np.array([0, 0.05, 0]), size * (1.0 + 3.0 * _ease_out(u)), (255, 255, 255), 1 - u, kind='ring'))
    for i in range(2):
        r = _rng(seed, 77, i)
        q = p + np.array([(i - 0.5) * 2.2 * t * size, (2.5 * t - 4 * t * t) * size + 0.1, r.uniform(-0.5, 0.5) * t])
        out.append(_flat(trans(*q) @ rot_y(r.uniform(0, 180) + 500 * t) @ rot_x(400 * t), (0.35 * size, 0.01, 0.45 * size), PAPER))
    return out


def paper_sheet(pos=None, rot=(0, 0, 0), scale=1.0, m=None, sign=0.0, seed=0):
    """White sheet 0.85 x 1.1 lying flat (normal +Y, top edge -Z), grey text lines, signature line;
    sign 0..1 draws the scribbled signature."""
    M = _M(pos, rot, scale, m)
    out = [_flat(M @ trans(0, 0.006, 0), (0.85, 0.012, 1.1), PAPER, cast=False)]
    for i in range(7):
        w = 0.62 if i % 3 else 0.44
        out.append(_flat(M @ trans(-0.05 + (0.62 - w) / -2, 0.014, -0.42 + 0.1 * i), (w, 0.006, 0.035), (170, 172, 180), cast=False))
    out.append(_flat(M @ trans(-0.1, 0.014, 0.38), (0.5, 0.006, 0.018), INK, cast=False))
    if sign > 0:
        out += scribble(m=M @ trans(-0.1, 0.018, 0.32), k=sign, w=0.5, seed=seed)
    return out


def scribble(pos=None, rot=(0, 0, 0), scale=1.0, m=None, k=1.0, w=0.5, h=0.12, n=9, seed=0, color=INK):
    """Zigzag pen scribble on a flat surface (normal +Y), drawn left->right as k goes 0..1."""
    M = _M(pos, rot, scale, m)
    pts = []
    for i in range(n + 1):
        r = _rng(seed, 81, i)
        pts.append((-w / 2 + w * i / n, 0, (h / 2 if i % 2 else -h / 2) * r.uniform(0.5, 1.2)))
    out = []
    kk = _clamp(k) * n
    for i in range(int(math.ceil(kk))):
        a = np.array(pts[i])
        b = np.array(pts[i + 1])
        f = min(1.0, kk - i)
        out.append(_bar(M, a, a + (b - a) * f, 0.012, color, n=4, cast=False))
    return out


def giant_pen(pos=None, rot=(0, 0, 0), scale=1.0, m=None):
    """Comically giant pen 1.8 long: origin = nib tip, body along +Y. Blue faceted barrel, gold clip and band,
    white cap end. pen_tip(M) = nib world point. Hand: m = hand_frame @ trans(0,-0.5,0) (grip ~0.5 up)."""
    M = _M(pos, rot, scale, m)
    out = [_mesh(_loft('pennib', [(0, 0.01, 0.01), (0.18, 0.08, 0.08)], ('ngon', 6)), M, GOLD, emit=0.2),
           _mesh(_loft('pengrip', [(0.18, 0.1, 0.1), (0.55, 0.12, 0.12)], ('ngon', 6)), M, INK),
           _mesh(_loft('penbody', [(0.55, 0.13, 0.13), (1.55, 0.13, 0.13), (1.7, 0.12, 0.12)], ('ngon', 6)), M, PEN),
           _mesh(_loft('penband', [(1.3, 0.135, 0.135), (1.36, 0.135, 0.135)], ('ngon', 6)), M, GOLD, emit=0.2),
           _mesh(_loft('pencap', [(1.7, 0.1, 0.1), (1.8, 0.06, 0.06)], ('ngon', 6)), M, (250, 250, 250))]
    out.append(_box(M @ trans(0, 1.45, 0.15), (0.06, 0.45, 0.05), GOLD, emit=0.2))
    return out


def pen_tip(M):
    return _pt(_v(M), 0, 0, 0)


def _stamp_img():
    def d(dr, im):
        W, H = 512, 220
        dr.rounded_rectangle((8, 8, W - 8, H - 8), 18, outline=STAMP_R + (255,), width=16)
        dr.rounded_rectangle((30, 30, W - 30, H - 30), 10, outline=STAMP_R + (255,), width=5)
        dr.text((W / 2, H / 2 + 4), 'APPROVED', font=_font(84), fill=STAMP_R + (255,), anchor='mm')
    return _img('stamp', (512, 220), d)


def rubber_stamp(pos=None, rot=(0, 0, 0), scale=1.0, m=None):
    """Rubber stamp 0.95 tall: origin = rubber face bottom, handle +Y. Red rubber block, wooden neck + round knob."""
    M = _M(pos, rot, scale, m)
    return [_box(M @ trans(0, 0.05, 0), (0.62, 0.1, 0.34), STAMP_R),
            _box(M @ trans(0, 0.16, 0), (0.66, 0.12, 0.38), STAMP_W),
            _mesh(_loft('stneck', [(0.22, 0.09, 0.09), (0.6, 0.06, 0.06), (0.65, 0.09, 0.09)], ('ngon', 8)), M, STAMP_W),
            _mesh(_loft('stknob', [(0.65, 0.12, 0.12), (0.75, 0.2, 0.2), (0.88, 0.18, 0.18), (0.95, 0.1, 0.1)], ('ngon', 8)),
                  M, (200, 40, 40))]


def stamp_mark(pos=None, rot=(0, 0, 0), scale=1.0, m=None, t=1.0):
    """Red APPROVED stamp mark (0.7 x 0.3) printed flat on a surface (normal +Y, reads from +Z), popping in
    at t=0 (scale 1.2 -> 1, 0.08 s). Pair with rubber_stamp + slap_impact."""
    if t < 0:
        return []
    M = _M(pos, rot, scale, m)
    s = 1.0 + 0.2 * max(0.0, 1 - t / 0.08)
    return [_tquad(M @ trans(0, 0.02, 0) @ rot_x(-90) @ rot_z(-8) @ scale_m(s), 0.7, 0.3, _stamp_img(), 'ch_stamp',
                   unlit=True, emit=0.2)]


# ================================================================= basement
def water_glass(pos=None, rot=(0, 0, 0), scale=1.0, m=None, level=0.75, t=None):
    """Clear faceted tumbler 0.6 tall (origin = bottom centre) with light-blue water; t = s since it was set
    down -> the surface wobbles for 0.6 s."""
    M = _M(pos, rot, scale, m)
    out = [_mesh(_loft('wgl', [(0, 0.19, 0.19), (0.06, 0.2, 0.2), (0.6, 0.25, 0.25)], ('ngon', 8), caps=(True, False)),
                 M, GLASS, alpha=0.35, emit=0.35, cast=False),
           _mesh(_loft('wglb', [(0.0, 0.19, 0.19), (0.06, 0.2, 0.2)], ('ngon', 8)), M, GLASS, alpha=0.7, emit=0.4),
           _mesh(_loft('wglrim', [(0.585, 0.25, 0.25), (0.605, 0.252, 0.252)], ('ngon', 8)), M, (255, 255, 255), emit=0.7, alpha=0.85)]
    lv = _clamp(level)
    if lv > 0.02:
        yt = 0.06 + 0.52 * lv
        rt = 0.2 + 0.05 * (yt - 0.06) / 0.54
        out.append(_mesh(_loft(('wglw', round(lv, 2)), [(0.06, 0.19, 0.19), (yt, rt - 0.01, rt - 0.01)], ('ngon', 8)),
                         M, WATER, alpha=0.75, emit=0.3, cast=False))
        wob = 0.0 if t is None or t > 0.6 or t < 0 else 6 * math.sin(t * 30) * (1 - t / 0.6)
        out.append(_disc(M @ trans(0, yt + 0.005, 0) @ rot_z(wob) @ rot_x(-90), rt - 0.015, (200, 235, 255), emit=0.5, cast=False))
    return out


def cardboard_box(pos=None, rot=(0, 0, 0), scale=1.0, m=None, size=(1.9, 1.5, 1.4)):
    """Taped cardboard box (origin = bottom centre), flap seam + tape strip on top, up-arrows on +Z.
    Top surface at y = size[1] (a glass goes there)."""
    M = _M(pos, rot, scale, m)
    w, h, d = size
    out = [_box(M @ trans(0, h / 2, 0), (w, h, d), BOX),
           _flat(M @ trans(0, h + 0.005, 0), (0.03, 0.01, d * 0.98), BOX_D),
           _flat(M @ trans(0, h + 0.01, 0), (0.3, 0.012, d + 0.02), BOX_TAPE),
           _flat(M @ trans(0, h - 0.25, d / 2 + 0.005), (0.3, 0.5, 0.01), BOX_TAPE)]
    for sx in (-0.45, -0.25):
        out.append(_flat(M @ trans(sx * w, h * 0.7, d / 2 + 0.008), (0.05, 0.28, 0.01), INK))
        out.append(_flat(M @ trans(sx * w, h * 0.7 + 0.16, d / 2 + 0.008) @ rot_z(45), (0.13, 0.13, 0.01), INK))
    return out


def pistol(hand_frame=None, pos=None, rot=(0, 0, 0), scale=1.0, m=None):
    """Generic dark-grey blocky pistol (~0.75 long). Origin = grip centre in the fist, barrel along local +Z,
    grip down -Y. Pass hand_frame = T.hand_upright(style, pose, side) (its +Z = body forward) or any frame
    aimed at the target. muzzle_point(M) = barrel tip (M = hand_frame @ scale)."""
    M = _v(hand_frame) @ scale_m(scale) if hand_frame is not None else _M(pos, rot, scale, m)
    return [_box(M @ trans(0, 0.2, 0.18), (0.14, 0.15, 0.7), GUN),
            _box(M @ trans(0, 0.11, 0.18), (0.12, 0.06, 0.6), GUN_D, bevel=False),
            _box(M @ rot_x(12) @ trans(0, -0.05, -0.02), (0.13, 0.36, 0.17), GUN_D),
            _box(M @ trans(0, 0.04, 0.12), (0.03, 0.1, 0.14), GUN_D, bevel=False),
            _box(M @ trans(0, 0.3, 0.5), (0.03, 0.04, 0.04), STEEL_D, bevel=False),
            _box(M @ trans(0, 0.2, 0.535), (0.08, 0.08, 0.02), INK, bevel=False)]


def muzzle_point(M, scale=1.0):
    return _pt(_v(M) @ scale_m(scale), 0, 0.2, 0.55)


# ================================================================= choke FX
def tears_spray(t, eye_world_points, rate=18.0, speed=5.5, up=2.2, floor=0.0, size=0.15, seed=0, fwd=None,
                sweep=1.0, life=1.6):
    """Cartoon SPRINKLER: blue tear cubes (props_leg.tear_cube) blasting hard SIDEWAYS out of each eye, the
    jet sweeping up/down ~6 Hz. eye_world_points = (left, right) (e.g. T.eye_points). Direction per eye =
    away from the other eye (horizontal) + `up`; fwd (face forward) adds a little toward camera. t = shot time."""
    pts = [_v(p) for p in eye_world_points]
    mid = sum(pts) / len(pts)
    f = _unit(fwd) if fwd is not None else np.zeros(3)
    out = []
    for e, fp in enumerate(pts):
        side = fp - mid
        side[1] = 0
        side = _unit(side) if np.linalg.norm(side) > 1e-6 else np.array([(-1, 1)[e % 2], 0.0, 0.0])
        n_now = int(math.floor(t * rate))
        for i in range(max(0, n_now - int(life * rate)), n_now + 1):
            t0 = i / rate
            age = t - t0
            if age < 0:
                continue
            ph = math.sin(t0 * 6 * 2 * math.pi + e) * sweep
            v = side * speed + np.array([0, up + 1.2 * ph, 0]) + f * 0.8
            out += PL.tear_cube(fp + side * 0.05, age, seed=seed * 1000 + e * 100003 + i, vel=v, floor=floor, size=size, life=life)
    return out


# --- cutaway diagram ---------------------------------------------------------------------------------
_CUT_SKIN = T.SKIN
_HAIR = (110, 72, 44)
_AIR = (240, 130, 140)
_FOOD = (246, 178, 110)


def _cut_draw(tq, N):
    """Draw the cutaway at quantized time tq (seconds) on an N x N RGBA canvas (design space 1000)."""
    k = N / 1000.0
    S = lambda *p: tuple(v * k for v in p)
    im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    # badge
    dr.ellipse(S(18, 18, 982, 982), fill=INK + (255,))
    dr.ellipse(S(38, 38, 962, 962), fill=(255, 246, 222, 255))
    lay = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    head = [(300, 260), (340, 170), (440, 120), (560, 120), (650, 170), (700, 250), (712, 320), (760, 380), (730, 405),
            (725, 430), (690, 440), (700, 470), (688, 510), (640, 545), (600, 560), (610, 1000), (360, 1000), (380, 620),
            (330, 540), (300, 450), (290, 360)]
    d.polygon([S(*p) for p in head], fill=_CUT_SKIN + (255,), outline=INK + (255,))
    d.line([S(*p) for p in head + [head[0]]], fill=INK + (255,), width=int(12 * k), joint='curve')
    d.polygon([S(*p) for p in [(296, 330), (300, 250), (340, 165), (440, 112), (565, 112), (655, 165), (690, 215),
                                (600, 200), (520, 215), (440, 260), (380, 330)]], fill=_HAIR + (255,))
    d.ellipse(S(600, 270, 636, 306), fill=INK + (255,))                      # eye
    d.line([S(585, 250), S(650, 240)], fill=INK + (255,), width=int(12 * k))  # brow
    d.ellipse(S(360, 290, 430, 380), fill=_mix(_CUT_SKIN, INK, 0.15) + (255,), outline=INK + (255,), width=int(8 * k))  # ear
    # mouth cavity + throat
    flash = 0.0
    if tq > 0.45:
        flash = 0.5 + 0.5 * math.cos((tq - 0.45) * 2 * math.pi * 5)
    cav = [(712, 425), (640, 410), (560, 420), (500, 470), (470, 540), (620, 540), (600, 500), (650, 470), (705, 455)]
    d.polygon([S(*p) for p in cav], fill=(150, 50, 70, 255))
    # food pipe (back, left) and windpipe (front, right)
    def tube(x0, x1, top, col, rings):
        d.polygon([S(*p) for p in [(x0, top), (x1, top), (x1 + 6, 1000), (x0 - 6, 1000)]], fill=col + (255,))
        d.line([S(x0, top), S(x0 - 6, 1000)], fill=INK + (255,), width=int(10 * k))
        d.line([S(x1, top), S(x1 + 6, 1000)], fill=INK + (255,), width=int(10 * k))
        if rings:
            for y in range(int(top) + 40, 1000, 46):
                d.arc(S(x0 + 4, y - 14, x1 - 4, y + 14), 0, 180, fill=(255, 255, 255, 230), width=int(9 * k))
    tube(440, 520, 520, _FOOD, False)
    air = _mix(_AIR, (255, 30, 30), flash)
    tube(540, 620, 520, air, True)
    d.polygon([S(*p) for p in [(470, 470), (640, 470), (625, 530), (455, 530)]], fill=(150, 50, 70, 255))
    d.line([S(530, 520), S(560, 480)], fill=(255, 120, 150, 255), width=int(14 * k))          # flap (epiglottis)
    # labels
    f = _font(int(58 * k))
    for txt, x in (('FOOD', 330), ('AIR', 715)):
        d.text(S(x, 800), txt, font=f, fill=(255, 255, 255, 255), anchor='mm', stroke_width=int(9 * k), stroke_fill=INK + (255,))
    d.line([S(385, 800), S(440, 800)], fill=INK + (255,), width=int(8 * k))
    d.line([S(625, 800), S(670, 800)], fill=INK + (255,), width=int(8 * k))
    # clip to badge circle
    mask = Image.new('L', (N, N), 0)
    ImageDraw.Draw(mask).ellipse(S(38, 38, 962, 962), fill=255)
    im.paste(lay, (0, 0), Image.composite(lay, Image.new('RGBA', (N, N), (0, 0, 0, 0)), mask).split()[3])
    dr = ImageDraw.Draw(im)
    if flash > 0:
        glow = Image.new('RGBA', (N, N), (0, 0, 0, 0))
        ImageDraw.Draw(glow).rectangle(S(520, 520, 640, 962), fill=(255, 40, 40, int(90 * flash)))
        im.alpha_composite(glow)
    # droplet path
    if tq < 0.12:
        x, y, s = 700, 440, 95 * _back(tq / 0.12)
    elif tq < 0.32:
        u = _ease_out((tq - 0.12) / 0.2)
        x, y, s = 700 + (580 - 700) * u, 440 + (500 - 440) * u, 95
    else:
        u = min(1.0, (tq - 0.32) / 0.5)
        y = 500 + 340 * u
        bnc = abs(math.sin(u * math.pi * 3.5)) * (1 - u)
        x = 580 + (-14 if int(u * 7) % 2 else 14) * bnc * 1.5
        s = 95
    if s > 2:
        sq = 1.0
        pts = []
        for i in range(28):
            a = 2 * math.pi * i / 28
            r = s * 0.48
            px, py = math.cos(a) * r, math.sin(a) * r
            if py < 0:                                    # pointy top
                px *= 1 - (-py / r) ** 1.4 * 0.9
                py *= 1.6
            pts.append(S(x + px, y + py * sq))
        dr.polygon(pts, fill=(40, 120, 255, 255), outline=INK + (255,))
        dr.line(pts + [pts[0]], fill=INK + (255,), width=int(9 * k))
        dr.ellipse(S(x - s * 0.24, y - s * 0.1, x - s * 0.06, y + s * 0.1), fill=(210, 235, 255, 255))
    # red X
    if tq > 0.45:
        sc = _back((tq - 0.45) / 0.15, 3.0)
        cx, cy, L = 700, 640, 120 * sc
        for a, b in (((-1, -1), (1, 1)), ((-1, 1), (1, -1))):
            dr.line([S(cx + a[0] * L * 0.5, cy + a[1] * L * 0.5), S(cx + b[0] * L * 0.5, cy + b[1] * L * 0.5)],
                    fill=INK + (255,), width=int(58 * k * sc))
        for a, b in (((-1, -1), (1, 1)), ((-1, 1), (1, -1))):
            dr.line([S(cx + a[0] * L * 0.5, cy + a[1] * L * 0.5), S(cx + b[0] * L * 0.5, cy + b[1] * L * 0.5)],
                    fill=(235, 20, 30, 255), width=int(36 * k * sc))
        for i in range(5):                        # alarm ticks round the X
            a = math.radians(-150 + i * 30)
            r0, r1 = 120 * sc, 165 * sc
            dr.line([S(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), S(cx + r1 * math.cos(a), cy + r1 * math.sin(a))],
                    fill=(235, 20, 30, 255), width=int(14 * k))
    dr.ellipse(S(18, 18, 982, 982), outline=INK + (255,), width=int(22 * k))
    return im


def cutaway_image(t, size=768):
    """PIL RGBA (size x size) of the WRONG PIPE cutaway badge at t = s since the cutaway started:
    cream circular badge, Milo-skin side head + neck (brown hair, eye, ear), FOOD tube (orange, back) and
    AIR tube (pink, ringed, front). 0-0.12 s a blue droplet pops at the lips, 0.12-0.32 slides to the
    junction, 0.32-0.82 bounces DOWN THE AIR PIPE; from 0.45 a red X pops and the windpipe flashes red (5 Hz).
    Quantized to 1/30 s and cached (after 1.3 s it loops the flash)."""
    if t < 0:
        return None
    if t > 1.3:
        t = 1.1 + ((t - 1.1) % 0.2)
    tq = round(t * 30) / 30.0
    return _cache(('ch_cut', round(tq * 30), int(size)), lambda: _cut_draw(tq, int(size)))


def choke_cutaway(t, pos, size=3.6, pop=True):
    """The cutaway as ONE camera-facing billboard (size world units wide) at pos; pops in over 0.1 s."""
    im = cutaway_image(t)
    if im is None:
        return []
    s = size * (_back(t / 0.12, 2.5) if pop else 1.0)
    return [_bb(pos, s, s, im, ('ch_cut', round(min(t, 99) * 30)), add=False) | {'emit': 1.0, 'unlit': True}]


def cutaway_scene(t, bg=(40, 36, 80)):
    """Complete frame dict for a full-screen cutaway shot: plain backdrop + the badge (~940 px wide, centred
    at y ~ 640 of 1920 so it stays out of the caption band) + a radial burst of rays behind it."""
    cam = {'pos': (0, 0, 10), 'target': (0, 0, 0), 'fov': 40}
    c = (0, 1.25, 0)
    items = choke_cutaway(t, c, 3.6)
    for i in range(12):
        a = i * 30 + 15 * t
        items.append({'kind': 'box', 'size': (0.7, 9.0, 0.01), 'color': _mix(bg, (255, 255, 255), 0.12), 'unlit': True,
                      'cast': False, 'm': trans(0, 1.25, -1) @ rot_z(a) @ trans(0, 4.5, 0) @ scale_m(1, 1, 1)})
    return {'cam': cam, 'items': items, 'sky': bg, 'light': {'dir': (0, -1, -1), 'ambient': 1.0, 'key': 0.0},
            'post': {'bloom': 0.0, 'vignette': 0.2, 'saturation': 1.05}}


# --- strain / steam / vibrate ---------------------------------------------------------------------------
def _vein_img():
    def d(dr, im):
        N = 256
        c = N / 2
        for col, w in ((INK, 34), ((235, 30, 60), 20)):
            for q in range(4):
                a = math.radians(45 + 90 * q)
                ox, oy = c + 62 * math.cos(a), c + 62 * math.sin(a)
                box = (ox - 50, oy - 50, ox + 50, oy + 50)
                start = math.degrees(a) + 180 - 55
                dr.arc(box, start, start + 110, fill=col + (255,), width=w)
    return _img('vein', (256, 256), d)


def anger_vein(pos, t, size=0.45):
    """Classic cross-popping strain vein mark (red, black outline) billboard throbbing at ~5 Hz. Put it at the
    temple / forehead corner, a little toward camera."""
    s = size * (1 + 0.18 * max(0.0, math.sin(t * 2 * math.pi * 5)))
    return [_bb(pos, s, s, _vein_img(), 'ch_vein', add=False) | {'emit': 0.6, 'unlit': True}]


def strain_marks(pos, t, size=1.0, n=8, cam=None, color=(255, 255, 255), rate=7.0, gap=0.0):
    """Pulsing comic strain ticks radiating around a head (screen plane via cam). size = ring radius (~head
    radius 0.6-0.8). gap: degrees of an empty wedge at the bottom (keep it off the chin). Loops at `rate` Hz."""
    p = _v(pos)
    F = _cam_frame(p, cam)
    u = (t * rate) % 1.0
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n + math.pi / n
        deg = math.degrees(a) % 360
        if gap and abs(deg - 270) < gap / 2:
            continue
        ph = (u + (i % 2) * 0.5) % 1.0
        r0 = size * (1.05 + 0.15 * ph)
        L = size * (0.32 * (1 - ph) + 0.1)
        c = _pt(F, math.cos(a) * (r0 + L / 2), math.sin(a) * (r0 + L / 2), 0)
        out.append({'kind': 'box', 'size': (size * 0.09, L, size * 0.02), 'color': INK, 'unlit': True, 'cast': False,
                    'm': trans(*c) @ F_rot(F) @ rot_z(math.degrees(a) - 90) @ scale_m(1.5, 1.15, 1)})
        out.append({'kind': 'box', 'size': (size * 0.09, L, size * 0.02), 'color': color, 'unlit': True, 'cast': False,
                    'emit': 1.0, 'm': trans(*(c + F[:3, 2] * 0.02)) @ F_rot(F) @ rot_z(math.degrees(a) - 90)})
    return out


def purple_steam(pos, t, size=1.0, n=5, seed=0, k=1.0, color=STEAM_P):
    """Looping faceted purple steam puffs shooting up out of the top of the head (pos = crown point), with
    a little side wobble. k 0..1 fades/scales it (ramp it with the purple)."""
    if k <= 0:
        return []
    p = _v(pos)
    out = []
    for i in range(n):
        r = _rng(seed, 91, i)
        u = (t * 1.6 + i / n + r.random() * 0.1) % 1.0
        side = (r.uniform(-0.5, 0.5) + 0.25 * math.sin(u * 6 + i)) * size
        q = p + np.array([side * (0.4 + u), size * (0.1 + 1.6 * u), r.uniform(-0.2, 0.2) * size])
        rad = size * (0.16 + 0.3 * u) * k * (_back(u / 0.2) if u < 0.2 else 1.0)
        a = _clamp((1 - u) / 0.35)
        out += FX._blob(q, rad, _mix(color, (255, 255, 255), 0.3 * u), a, roll=r.uniform(0, 90) + 60 * u, emit=0.35)
    return out


def vibrate_offset(t, amp=0.06, hz=22.0, seed=0):
    """(dx, dy, dz) jitter for a violently vibrating body/torso (add to its root/pos). Deterministic."""
    return (amp * math.sin(t * hz * 2 * math.pi + seed), 0.3 * amp * math.sin(t * hz * 1.7 * 2 * math.pi + 1 + seed),
            0.4 * amp * math.sin(t * hz * 1.3 * 2 * math.pi + 2 + seed))


def vibrate_lines(pos, t, height=2.0, width=1.4, n=3, cam=None, color=INK, size=1.0, hz=12.0):
    """Comic vibration marks: n short ')))'-style tick strokes on each side of a body (pos = body centre),
    flickering at hz. width = half distance between the two columns, height = column spread. Screen plane via cam."""
    p = _v(pos)
    F = _cam_frame(p, cam)
    flick = int(t * hz) % 2
    out = []
    for sx in (-1, 1):
        for i in range(n):
            y = (i - (n - 1) / 2) * height / max(1, n - 1) * 0.8
            L = size * (0.42 if (i + flick) % 2 else 0.3)
            x = sx * (width + 0.12 * size * ((i + flick) % 2))
            for j in range(2):
                c = _pt(F, x + sx * j * 0.16 * size, y - 0.07 * size * j, 0)
                out.append({'kind': 'box', 'size': (L * (1 - 0.3 * j), 0.06 * size, 0.02), 'color': color, 'unlit': True,
                            'cast': False, 'm': trans(*c) @ F_rot(F) @ rot_z(sx * (12 + 10 * flick))})
    return out
