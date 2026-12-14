"""props_hr.py - faceted props + FX for "What happens if you sleep with wet hair?" (low-poly, flat-shaded).

Every function returns a list of engine items and is a pure function of its arguments (t = seconds since the
event, k = progress 0..1; seeded RNG, never hash()). Person ~5.3 tall. `m=` (4x4) overrides pos/rot; `scale`
multiplies. Props never call toon landmarks: pass hand frames (T.hand_upright), world points and the COWLICK
FRAME (4x4 at the spike base on the forehead, +Y up the spike, +Z forward) in. No brands, no bank names.
Reused (import them directly): props_hx claw_hammer/hammer_head_point/clang_fx/bonk_fx/sparkle_particles,
props_leg smartphone/dust_puff/splinters/speed_lines, props_tw impact_star/explosion, props_ch slap_impact.
See briefs/API_HAIR_props.md; sheet: python3 tests/props/hair_props_sheet.py

PROPS  comb, sedan, sedan_lift_point, wheel_prop, impact_wrench, atm_machine, atm_seam_point, hair_sign, fridge,
       ceiling_sag, toilet, bill_20, concrete_chute, concrete_block, power_drill, drill_tip, bolts, mallet,
       mallet_head_point, approved_sticker, rent_notice, clipboard, ceiling_hole
FX     comb_snap, hammer_shatter, gleam_fx, cash_fountain, drywall_burst, ring_waves, ring_shake, dust_burst
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine import rot_x, rot_y, rot_z, trans, scale_m
import toon as T
import fx_ss as FX
import props_hx as H
from props_leg import (_rng, _v, _unit, _clamp, _mix, _M, _pt, _sc, _gem, _bar, _bb, _glow, _frame_to,
                       _seg_frame, _font, _cache, _back, _ease_out, _tquad, _blob)
from props_tw import _box, _extrude, _ballistic, impact_star
from props_hx import _cyl, _add, _twinkle_img

# ----------------------------------------------------------------- palette
INK = (24, 22, 28)
COMB = (40, 120, 255)
COMB_D = (20, 70, 200)
STEEL = (196, 204, 216)
STEEL_D = (120, 128, 142)
WOOD = (150, 92, 50)
SILVER = (200, 206, 216)
SILVER_D = (146, 152, 166)
CARGLASS = (120, 170, 210)
RUBBER = (30, 30, 36)
ATM = (150, 158, 170)
ATM_D = (70, 76, 88)
SCREEN = (60, 170, 255)
CASH = (70, 180, 80)
CASH_L = (170, 235, 150)
CASH_D = (36, 120, 50)
CARD = (196, 150, 96)
CARD_D = (160, 116, 70)
FRIDGE = (246, 248, 252)
FRIDGE_S = (214, 222, 232)
DRYWALL = (238, 234, 222)
STAIN = (128, 84, 40)
STAIN_L = (196, 156, 100)
WATER = (150, 120, 70)
PORC = (250, 250, 252)
PORC_S = (222, 228, 238)
CONC = (156, 156, 160)
CONC_D = (118, 118, 124)
CONC_W = (128, 130, 136)
DRILL_Y = (255, 200, 20)
DRILL_D = (40, 40, 46)
BOLT = (214, 220, 230)
GREEN = (40, 200, 80)
GREEN_D = (20, 140, 50)
RED_P = (230, 40, 46)
BOARD = (176, 120, 66)
DUST = (214, 196, 160)
ORANGE = (255, 120, 30)

FONT_B = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FONT_M = '/usr/share/fonts/truetype/freefont/FreeSansBoldOblique.ttf'


def _img(key, size, draw):
    def make():
        im = Image.new('RGBA', size, (0, 0, 0, 0))
        draw(ImageDraw.Draw(im), im)
        return im
    return _cache(('hr', key), make)


def _two(M, w, h, img, key, off=0.012, **kw):
    kw.setdefault('unlit', True)
    kw.setdefault('emit', 0.15)
    return [_tquad(M @ trans(0, 0, off), w, h, img, key, **kw),
            _tquad(M @ trans(0, 0, -off) @ rot_y(180), w, h, img, key, **kw)]


def _HM(hand_frame, pos, rot, scale, m):
    return _v(hand_frame) @ scale_m(scale) if hand_frame is not None else _M(pos, rot, scale, m)


def _tumble(r, t, rate=700):
    return rot_y(r.uniform(-rate, rate) * t) @ rot_x(r.uniform(-rate, rate) * t) @ rot_z(r.uniform(-rate, rate) * t)


def _shard(M, r, color, **kw):
    """Flat faceted polygon shard (squashed icosahedron)."""
    return _gem(M, (r, r * 0.35, r * 0.8), color, **kw)


# ================================================================= S01 comb
def _comb_part(M, x0, x1, handle=False):
    """Comb from x0..x1 along local X (spine y 0..0.14, teeth hang toward -Y, thin in Z)."""
    out = []
    if handle:
        hx0 = x0
        x0 = max(x0, 0.32)
        if x0 > hx0:
            out.append(_box(M @ trans((hx0 + x0) / 2, -0.02, 0), (x0 - hx0, 0.22, 0.08), COMB_D))
    if x1 > x0:
        out.append(_box(M @ trans((x0 + x1) / 2, 0.06, 0), (x1 - x0, 0.14, 0.07), COMB))
        n = max(1, int((x1 - x0) / 0.08))
        for i in range(n):
            x = x0 + (i + 0.5) * (x1 - x0) / n
            out.append(_box(M @ trans(x, -0.12, 0), (0.042, 0.26, 0.05), COMB, bevel=False))
    return out


def comb(hand_frame=None, pos=None, rot=(0, 0, 0), scale=1.0, m=None):
    """Blue plastic comb 1.25 long, flat in the local XY plane (broad face +-Z): origin = grip (dark handle in the
    fist), spine along +X, teeth hang toward local -Y. With T.hand_upright it sticks out sideways with its face to
    the camera; rotate (e.g. @ rot_x(90)) to rake the teeth into the spike."""
    M = _HM(hand_frame, pos, rot, scale, m)
    return _comb_part(M, -0.15, 1.1, handle=True)


def comb_snap(t, origin, yaw=0.0, scale=1.0, seed=0, floor=None):
    """ON fx_s01_snap. origin = break point (middle of the teeth); comb spine along world X rotated by yaw.
    t<0 -> intact comb; t>=0 the two halves fly apart (left half up-left, right half up-right, spinning), tiny
    blue chips scatter, a white impact star pops (0.3 s). floor = landing height (None = keep falling)."""
    o = _v(origin)
    Y = rot_y(yaw)
    if t < 0:
        return _comb_part(trans(*o) @ Y @ scale_m(scale) @ trans(-0.62, 0, 0), -0.15, 1.1, handle=True)
    out = []
    fl = floor if floor is not None else -1e9
    for side in (-1, 1):
        r = _rng(seed, 11, side)
        v = (Y @ np.array([side * r.uniform(2.5, 3.5), r.uniform(3.5, 5.0), r.uniform(0.5, 1.5), 0]))[:3] * scale
        q, landed, tl = _ballistic(o, v, t, 18.0, fl, rest_h=0.04 * scale)
        tt = min(t, tl)
        R = Y @ rot_z(side * 720 * tt) @ rot_x(300 * tt)
        if landed:
            R = Y @ rot_y(side * 40) @ rot_z(0)
        M = trans(*q) @ R @ scale_m(scale)
        if side < 0:
            out += _comb_part(M @ trans(-0.62, 0, 0), -0.15, 0.6, handle=True)
        else:
            out += _comb_part(M @ trans(-0.62, 0, 0), 0.64, 1.1)
    for i in range(8):
        r = _rng(seed, 12, i)
        v = np.array([r.uniform(-3, 3), r.uniform(1, 5), r.uniform(-1, 3)]) * scale
        q, landed, _ = _ballistic(o, v, t, 18.0, fl, rest_h=0.02)
        if t < 1.2:
            out.append(_shard(trans(*q) @ _tumble(r, 0 if landed else t), 0.07 * scale, COMB if i % 2 else COMB_D))
    out += impact_star(o, t, size=0.5 * scale, color=(255, 255, 255), life=0.3)
    return out


# ================================================================= S01 hammer shatter
def _hammer_handle(M):
    return [_bar(M, (0, -0.22, 0), (0, 1.25, 0), 0.075, WOOD, n=6),
            _bar(M, (0, -0.24, 0), (0, 0.26, 0), 0.095, (200, 40, 40), n=6),
            _gem(M @ trans(0, 1.25, 0), (0.1, 0.06, 0.1), (190, 130, 80))]


def hammer_shatter(t, hand_frame, scale=1.0, seed=0, origin=None, floor=None, dir=None):
    """ON fx_s01_shatter. t<0 -> the whole props_hx.claw_hammer in the hand. t>=0 -> the handle (splintered top)
    stays in the hand while the steel head bursts into ~18 polygon shards from origin (default =
    hammer_head_point; pass the FIXED world point at impact so shards don't follow the swing) + white flash,
    impact star, orange sparks. dir = main burst direction (default world up+back from the face)."""
    M = _v(hand_frame) @ scale_m(scale)
    if t < 0:
        return H.claw_hammer(hand_frame, scale=scale)
    out = _hammer_handle(M)
    o = _v(origin) if origin is not None else _pt(M, 0, 1.33, 0.1)
    d = _unit(dir) if dir is not None else np.array([0.0, 0.6, -0.4])
    fl = floor if floor is not None else -1e9
    if t < 2.5:
        for i in range(18):
            r = _rng(seed, 21, i)
            v = (d * r.uniform(2, 5) + np.array([r.gauss(0, 1), r.gauss(0, 0.8) + 1.0, r.gauss(0, 1)]) * 3.2) * scale
            q, landed, tl = _ballistic(o, v, t, 16.0, fl, rest_h=0.03)
            R = _tumble(r, min(t, tl))
            col = (STEEL, STEEL_D, (230, 236, 246), (150, 158, 172))[i % 4]
            out.append(_shard(trans(*q) @ R, r.uniform(0.12, 0.24) * scale, col, emit=0.15))
    out += impact_star(o, t, size=0.7 * scale, color=(255, 255, 255), life=0.3)
    if t < 0.12:
        out.append(_glow(o, 3.5 * scale, (255, 255, 240), 1 - t / 0.12))
    if t < 0.5:
        for i in range(10):
            r = _rng(seed, 22, i)
            v = np.array([r.uniform(-5, 5), r.uniform(1, 6), r.uniform(-4, 4)]) * scale
            q = o + v * t + np.array([0, -12 * t * t, 0])
            out.append(_glow(q, 0.3 * scale, (255, 200, 80), 1 - t / 0.5))
    return out


# ================================================================= gleam
def _streak_img():
    def d(dr, im):
        W, Hh = 256, 64
        for i in range(32, 0, -1):
            a = int(255 * (1 - i / 32) ** 1.5)
            dr.ellipse((128 - 4 * i, 32 - i, 128 + 4 * i, 32 + i), fill=(255, 255, 255, a))
    return _img('streak', (256, 64), d)


def gleam_fx(t, p0, p1, dur=0.3, size=1.0, cam=None):
    """Metallic glint: a white streak sweeps p0 -> p1 in `dur` s (ease-in-out, short trail), then a 4-point star
    sparkle pops at p1 (spins + shrinks, 0.45 s). ON fx_s01_shing: p0 = spike base, p1 = spike tip. cam = camera
    position (orients the streak along the segment on screen; else billboards)."""
    if t < 0 or t > dur + 0.5:
        return []
    a, b = _v(p0), _v(p1)
    out = []
    if t <= dur:
        u = t / dur
        u = u * u * (3 - 2 * u)
        for j, (lag, al) in enumerate(((0.0, 1.0), (0.08, 0.55), (0.16, 0.3))):
            q = a + (b - a) * max(0.0, u - lag)
            out.append(_glow(q, 0.9 * size * (1 - 0.25 * j), (255, 255, 255), al))
        q = a + (b - a) * u
        d = b - a
        if cam is not None:
            F = _frame_to(q, _v(cam) - q, up=d)
            out.append(_add(_tquad(F @ rot_z(90), 1.6 * size, 0.4 * size, _streak_img(), 'hr_streak'), 1.0))
        out.append(_glow(q, 1.6 * size, (190, 230, 255), 0.6))
    v = t - dur * 0.85
    if v > 0:
        s = size * 1.6 * _back(min(1.0, v / 0.1), 3.0) * max(0.0, 1 - max(0.0, v - 0.2) / 0.3)
        if s > 0.02:
            out.append(_bb(b, s, s, _twinkle_img(), 'hx_twinkle', roll=v * 200))
            out.append(_glow(b, s * 1.4, (200, 235, 255), 0.6))
    return out


# ================================================================= S02 sedan
SEDAN_W = 4.6          # body width (local Z); length 11.6 (nose +X), roof 4.4


def _wheel(M, r, k_spin=0.0, w=0.75):
    ang = math.degrees(k_spin / r)
    out = [_cyl(M @ rot_x(90), r, w, RUBBER, seg=10),
           _cyl(M @ trans(0, 0, w / 2 + 0.01) @ rot_z(-ang) @ rot_x(90), r * 0.58, 0.04, SILVER, seg=8)]
    for i in range(5):
        out.append(_gem(M @ rot_z(-ang + i * 72) @ trans(r * 0.33, 0, w / 2 + 0.04), 0.06, SILVER_D))
    out.append(_cyl(M @ trans(0, 0, w / 2 + 0.05) @ rot_x(90), 0.12, 0.06, SILVER_D, seg=6))
    return out


def wheel_prop(pos=None, rot=(0, 0, 0), scale=1.0, m=None, spare=False):
    """Loose car wheel (r 1.0, 0.75 wide, axis local Z, origin = hub centre). spare=True: a skinny spare
    (0.45 wide, grey steel rim, yellow-dot sticker). Lying flat: rot=(90, 0, 0)."""
    M = _M(pos, rot, scale, m)
    if not spare:
        return _wheel(M, 1.0)
    return [_cyl(M @ rot_x(90), 0.95, 0.45, RUBBER, seg=10),
            _cyl(M @ trans(0, 0, 0.24) @ rot_x(90), 0.55, 0.03, (150, 150, 156), seg=8),
            _cyl(M @ trans(0, 0, 0.27) @ rot_x(90), 0.16, 0.05, (110, 110, 118), seg=6),
            _cyl(M @ trans(0.32, 0.18, 0.27) @ rot_x(90), 0.08, 0.02, (255, 220, 30), seg=6, emit=0.3)]


def _sedan_frame(pos, yaw, scale, lift, axis):
    B = trans(*_v(pos)) @ rot_y(yaw) @ scale_m(scale)
    if lift <= 0:
        return B
    if axis == 'front':
        ang = math.degrees(math.asin(_clamp(lift / 7.5, 0, 0.9)))
        return B @ trans(-3.6, 0, 0) @ rot_z(ang) @ trans(3.6, 0, 0)
    ang = math.degrees(math.asin(_clamp(lift / SEDAN_W, 0, 0.9)))
    return B @ trans(0, 0, SEDAN_W / 2) @ rot_x(-ang) @ trans(0, 0, -SEDAN_W / 2)


def sedan_lift_point(pos=(0, 0, 0), yaw=0.0, scale=1.0, lift=0.0, axis='front'):
    """World point under the sill where the spike pushes: axis 'side' = middle of the -Z rocker (y 0.75),
    'front' = under the front bumper."""
    B = _sedan_frame(pos, yaw, scale, lift, axis)
    return _pt(B, 5.75, 0.7, 0) if axis == 'front' else _pt(B, 0.4, 0.75, -SEDAN_W / 2)


def sedan(t=0.0, lift=0.0, wheel_off=False, pos=(0, 0, 0), yaw=0.0, scale=1.0, axis='front', k_spin=0.0, bounce=0.0):
    """Boxy silver 3-box sedan, 11.6 long (nose +X) x 4.6 wide x 4.4 tall, no badge, plain plate. lift = world
    height the nose rises (axis 'front' = spike under the front bumper, pivots on the rear axle; ~2.6 = 3 ft) or
    the -Z side rises (axis 'side', pivots on the +Z wheels). wheel_off: the front -Z wheel is gone (brake disc + lug studs show). bounce jiggles with t."""
    B = _sedan_frame(pos, yaw, scale, lift, axis) @ trans(0, bounce * 0.06 * math.sin(t * 24), 0)
    W = SEDAN_W
    prof = [(-5.8, 0.75), (5.8, 0.75), (5.85, 1.5), (5.6, 2.2), (2.3, 2.45), (-3.2, 2.45), (-5.7, 2.35), (-5.85, 1.6)]
    out = [T._mesh(_extrude('hr_sedan', prof, W), B, SILVER)]
    out.append(_box(B @ trans(4.0, 2.42, 0), (3.2, 0.06, W - 0.4), SILVER_D, bevel=False))   # hood seam
    cab = [(2.3, 2.45), (1.0, 4.35), (-1.9, 4.35), (-3.3, 2.45)]
    out.append(T._mesh(_extrude('hr_cab', cab, W - 0.5), B, SILVER))
    gl = dict(cast=False, emit=0.15)
    for sz in (-1, 1):
        z = sz * (W - 0.5) / 2
        win = _extrude('hr_sw', [(2.0, 2.6), (0.95, 4.15), (-1.8, 4.15), (-3.05, 2.6)], 0.04)
        out.append(T._mesh(win, B @ trans(0, 0, z + sz * 0.02), CARGLASS, **gl))
        out.append(_box(B @ trans(-0.45, 3.37, z + sz * 0.05), (0.14, 1.6, 0.06), SILVER_D))       # B pillar
        out.append(_box(B @ trans(0.2, 1.6, sz * (W / 2 + 0.01)), (0.05, 1.5, 0.02), SILVER_D, bevel=False))  # door seams
        out.append(_box(B @ trans(-3.0, 1.6, sz * (W / 2 + 0.01)), (0.05, 1.5, 0.02), SILVER_D, bevel=False))
        for hx in (-0.3, -3.5):
            out.append(_box(B @ trans(hx + 0.2, 2.05, sz * (W / 2 + 0.03)), (0.45, 0.1, 0.06), INK))
        out.append(_box(B @ trans(2.3, 2.55, sz * (W / 2 - 0.1)), (0.35, 0.25, 0.25), SILVER_D))  # mirror
        out.append(_box(B @ trans(5.85, 1.75, sz * 1.6), (0.08, 0.35, 0.8), (255, 250, 210), emit=0.7))
        out.append(_box(B @ trans(-5.88, 1.85, sz * 1.65), (0.08, 0.4, 0.6), (230, 30, 30), emit=0.5))
    for (p, q), sx in (((cab[0], cab[1]), 1), ((cab[2], cab[3]), -1)):
        ang = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        out.append(_box(B @ trans((p[0] + q[0]) / 2 + sx * 0.03, (p[1] + q[1]) / 2 + 0.03, 0) @ rot_z(ang),
                        (L - 0.2, 0.04, W - 0.8), CARGLASS, bevel=False, **gl))
    out.append(_box(B @ trans(5.9, 1.0, 0), (0.2, 0.4, W + 0.1), (80, 82, 92)))             # bumpers
    out.append(_box(B @ trans(-5.9, 1.0, 0), (0.2, 0.4, W + 0.1), (80, 82, 92)))
    out.append(_box(B @ trans(5.88, 1.55, 0), (0.06, 0.4, 1.8), INK, bevel=False))           # grille (no badge)
    out.append(_box(B @ trans(-5.97, 1.55, 0), (0.03, 0.42, 1.1), (250, 250, 240), bevel=False))  # blank plate
    for x in (3.7, -3.6):
        for sz in (-1, 1):
            out.append(_box(B @ trans(x, 1.0, sz * (W / 2 + 0.005)), (2.5, 0.5, 0.02), (40, 40, 46), bevel=False))
            if wheel_off and x > 0 and sz < 0:
                Wm = B @ trans(x, 1.0, -W / 2 + 0.25)
                out.append(_cyl(Wm @ rot_x(90), 0.6, 0.12, (170, 90, 60), seg=10))
                out.append(_cyl(Wm @ trans(0, 0, -0.1) @ rot_x(90), 0.3, 0.3, STEEL_D, seg=8))
                for i in range(5):
                    out.append(_bar(Wm @ rot_z(i * 72), (0.28, 0, 0.0), (0.28, 0, -0.32), 0.04, STEEL))
                continue
            out += _wheel(B @ trans(x, 1.0, sz * (W / 2 - 0.3)) @ (rot_y(180) if sz < 0 else np.eye(4)), 1.0, k_spin)
    return out


def impact_wrench(hand_frame=None, pos=None, rot=(0, 0, 0), scale=1.0, m=None, t=0.0, rev=0.0):
    """Red/black pneumatic impact wrench: origin = grip in the fist, body above (+Y), socket +Z (0.95 out).
    rev 0..1 spins the socket with a blur disc (fx_s02_wrench)."""
    M = _HM(hand_frame, pos, rot, scale, m)
    out = [_box(M @ trans(0, 0, -0.02) @ rot_x(-12), (0.22, 0.6, 0.26), INK),
           _box(M @ trans(0, 0.42, 0.15), (0.32, 0.36, 0.78), (220, 40, 40)),
           _cyl(M @ trans(0, 0.42, 0.6) @ rot_x(90), 0.15, 0.2, (150, 150, 160), seg=8),
           _cyl(M @ trans(0, 0.42, 0.8) @ rot_x(90) @ rot_y(t * 3000 * rev), 0.1, 0.32, STEEL_D, seg=6),
           _box(M @ trans(0, 0.15, 0.13), (0.08, 0.14, 0.08), (255, 210, 40)),
           _bar(M, (0, -0.32, -0.05), (0, -0.55, -0.15), 0.06, (40, 120, 255))]
    if rev > 0:
        out.append(_add(_cyl(M @ trans(0, 0.42, 0.9) @ rot_x(90), 0.17, 0.02, (220, 230, 255), seg=10), 0.18 * rev))
    return out


# ================================================================= S02 ATM
def _atm_screen_img():
    def d(dr, im):
        dr.rectangle((0, 0, 256, 192), fill=(40, 110, 230, 255))
        dr.rectangle((0, 0, 256, 34), fill=(20, 70, 170, 255))
        dr.text((128, 17), 'WELCOME', font=ImageFont.truetype(FONT_B, 22), fill=(255, 255, 255, 255), anchor='mm')
        for i, y in enumerate((58, 98, 138)):
            dr.rounded_rectangle((18, y, 110, y + 28), 6, fill=(255, 255, 255, 255))
            dr.rounded_rectangle((146, y, 238, y + 28), 6, fill=(255, 255, 255, 255))
            dr.rectangle((30, y + 11, 90, y + 17), fill=(120, 150, 200, 255))
            dr.rectangle((158, y + 11, 220, y + 17), fill=(120, 150, 200, 255))
    return _img('atmscr', (256, 192), d)


ATM_SEAM = (0.0, 4.25, 0.62)    # local seam point (top of the front panel)


def atm_seam_point(pos=(0, 0, 0), yaw=0.0, scale=1.0):
    """World point of the top seam of the front panel (jam the spike tip here)."""
    return _pt(trans(*_v(pos)) @ rot_y(yaw) @ scale_m(scale), *ATM_SEAM)


def atm_machine(k_pry=0.0, pos=(0, 0, 0), yaw=0.0, scale=1.0, t=0.0, wall=True):
    """Wall ATM (front +Z, pos = floor point on the wall face): grey steel surround 2.6 x 3.0 from y 1.6 to 4.6,
    a front panel with blue WELCOME screen, 12-key keypad, card slot (green light), cash slot. No bank name.
    k_pry: 0..0.25 the panel pries open from the top seam (tilts 25 deg), 0.25..1 it falls off forward, flips
    and lands flat on the floor (pos y). Behind: dark interior with green cash stacks. wall=True adds a brick
    wall patch."""
    M = trans(*_v(pos)) @ rot_y(yaw) @ scale_m(scale)
    out = []
    if wall:
        out.append(_box(M @ trans(0, 3.2, -0.25), (6.0, 6.4, 0.5), (190, 110, 80), bevel=False))
        for j in range(10):
            for i in range(5):
                x = -2.4 + i * 1.2 + (0.6 if j % 2 else 0)
                if abs(x) < 1.9 and 1.2 < j * 0.62 + 0.3 < 5.0:
                    continue
                if abs(x) > 2.9:
                    continue
                out.append(_box(M @ trans(x, 0.3 + j * 0.62, 0.005), (1.1, 0.54, 0.02), (205, 125, 92), bevel=False))
    out.append(_box(M @ trans(0, 3.1, 0.2), (3.0, 3.4, 0.5), ATM))
    out.append(_box(M @ trans(0, 4.7, 0.55), (3.2, 0.3, 0.9), ATM_D))                # hood
    out.append(_box(M @ trans(0, 3.0, 0.46), (2.5, 2.6, 0.04), (26, 28, 34), bevel=False))  # recess
    for i in range(3):
        for j in range(2):
            out.append(_box(M @ trans(-0.65 + 0.65 * i, 2.35 + 0.8 * j, 0.42), (0.55, 0.6, 0.12), CASH))
            out.append(_box(M @ trans(-0.65 + 0.65 * i, 2.35 + 0.8 * j, 0.49), (0.18, 0.62, 0.02), CASH_L, bevel=False))
    k = _clamp(k_pry)
    if k < 0.25:
        hy, hz, ang = 1.75, 0.5, 25 * _ease_out(k / 0.25)
    else:
        u = (k - 0.25) / 0.75
        hy = 1.75 + (0.2 - 1.75) * u * u
        hz = 0.5 + 1.6 * u
        ang = 25 + 65 * min(1.0, u * 1.3)
        if u > 0.85:
            ang = 90 + 6 * math.sin((u - 0.85) / 0.15 * math.pi)       # small bounce on landing
    P = M @ trans(0, hy, hz) @ rot_x(ang) @ trans(0, -1.75, -0.5)
    out += _atm_panel(P, t)
    return out


def _atm_panel(P, t):
    out = [_box(P @ trans(0, 3.0, 0.55), (2.6, 2.5, 0.12), (176, 184, 196))]
    out.append(_box(P @ trans(0, 3.62, 0.62), (1.7, 1.05, 0.04), (30, 34, 44), bevel=False))
    out.append(_tquad(P @ trans(0, 3.62, 0.65), 1.55, 1.0, _atm_screen_img(), 'hr_atmscr', unlit=True, emit=0.6))
    out.append(_box(P @ trans(0, 2.55, 0.66) @ rot_x(-20), (1.0, 0.75, 0.08), ATM_D))
    for r_ in range(4):
        for c in range(3):
            col = (230, 230, 236)
            if c == 2 and r_ < 3:
                col = ((230, 60, 50), (250, 200, 40), (60, 190, 80))[r_]
            out.append(_box(P @ trans(-0.3 + 0.3 * c, 2.8 - 0.17 * r_, 0.72 + 0.06 * r_) @ rot_x(-20),
                            (0.22, 0.12, 0.05), col))
    out.append(_box(P @ trans(0.95, 2.7, 0.63), (0.4, 0.1, 0.06), INK, bevel=False))      # card slot
    out.append(_box(P @ trans(0.95, 2.85, 0.63), (0.4, 0.05, 0.04), (60, 255, 100), unlit=True, emit=1.0, bevel=False))
    out.append(_box(P @ trans(0, 2.0, 0.63), (1.4, 0.12, 0.06), INK, bevel=False))        # cash slot
    return out


def _bill_flat(M, s=1.0, crumple=0.0):
    return [_box(M, (0.62 * s, 0.012, 0.28 * s), CASH, bevel=False, cast=False),
            _box(M @ trans(0, 0.009, 0), (0.18 * s, 0.01, 0.2 * s), CASH_L, bevel=False, cast=False)]


def cash_fountain(t, origin, dir=(0, 0.6, 1), n=40, floor=0.0, seed=0, size=1.0, dur=1.0, speed=7.0):
    """ON fx_s02_cash: green bill rectangles spray from origin along dir (emitted over `dur` s, cone spread),
    then flutter down (sway + spin, slow fall) and rest on `floor`. t = s since the panel came off. ~2 items/bill."""
    if t < 0:
        return []
    o = _v(origin)
    d = _unit(dir)
    e1, e2 = FX._perp(d)
    out = []
    for i in range(n):
        r = _rng(seed, 31, i)
        te = r.uniform(0, dur)
        u = t - te
        if u < 0:
            continue
        v = (d + e1 * r.uniform(-0.5, 0.5) + e2 * r.uniform(-0.5, 0.5)) * speed * r.uniform(0.7, 1.2) * size
        # ballistic launch for 0.35 s, then a drag-limited flutter descent
        tb = 0.35
        uu = min(u, tb)
        q = o + v * uu + np.array([0, -9.0 * uu * uu, 0])
        vb = v + np.array([0, -18.0 * uu, 0])
        if u > tb:
            w = u - tb
            q = q + vb * 0.25 * (1 - math.exp(-w * 4)) + np.array([0, -1.6 * size * w, 0])
            q = q + np.array([math.sin(w * 5 + i) * 0.5 * size, 0, math.cos(w * 4 + i) * 0.3 * size])
        rest = q[1] <= floor + 0.02
        if rest:
            q[1] = floor + 0.02 + 0.004 * (i % 5)
            R = rot_y(r.uniform(0, 360))
        else:
            R = rot_y(r.uniform(0, 360) + 200 * u) @ rot_x(40 * math.sin(u * 7 + i)) @ rot_z(r.uniform(-40, 40) + 300 * u * (i % 2))
        out += _bill_flat(trans(*q) @ R, 1.4 * size)
    return out


# ================================================================= S02 sign
def _sign_img():
    def d(dr, im):
        W, Hh = 512, 384
        dr.polygon([(6, 10), (500, 4), (506, 372), (14, 378)], fill=CARD + (255,))
        dr.polygon([(420, 4), (500, 4), (506, 70)], fill=CARD_D + (255,))
        dr.line([(30, 120), (480, 112)], fill=CARD_D + (255,), width=3)
        f = ImageFont.truetype(FONT_M, 104)
        for (txt, y, rot) in (('HAIR', 82, -3), ('FOR HIRE', 196, 2)):
            tile = Image.new('RGBA', (512, 150), (0, 0, 0, 0))
            ImageDraw.Draw(tile).text((256, 75), txt, font=f, fill=(20, 20, 26, 255), anchor='mm')
            tile = tile.rotate(rot, resample=Image.BICUBIC)
            im.alpha_composite(tile, (0, y - 75))
        dr.line([(70, 290), (440, 284)], fill=(220, 30, 40, 255), width=10)
        dr.polygon([(440, 300), (470, 330), (430, 345), (448, 325)], fill=(220, 30, 40, 255))
        dr.polygon([(250, 300), (268, 368), (232, 368)], fill=(80, 80, 96, 255))        # tiny cowlick doodle
    return _img('sign', (512, 384), d)


def hair_sign(pos=None, rot=(0, 0, 0), scale=1.0, m=None, stick=True):
    """Cardboard sign 2.4 x 1.8, hand-markered "HAIR FOR HIRE" (red underline + tiny spike doodle), facing +Z.
    origin = bottom of the stake (stick=True; sign centre at y 2.5) or the sign centre (stick=False)."""
    M = _M(pos, rot, scale, m)
    S = M @ trans(0, 2.5, 0) if stick else M
    out = [_box(S, (2.3, 1.7, 0.04), CARD_D, bevel=False)]
    out += _two(S, 2.4, 1.8, _sign_img(), 'hr_sign', off=0.03, unlit=False, emit=0.25)
    if stick:
        out.append(_box(M @ trans(0, 1.0, -0.1), (0.14, 3.1, 0.08), WOOD))
    return out


# ================================================================= S02 fridge
FRIDGE_SIZE = (2.4, 5.0, 2.2)


def fridge(t=0.0, spin=0.0, pos=(0, 0, 0), scale=1.0, wobble=1.0, balance=True):
    """Giant white faceted fridge 2.4 x 5.0 x 2.2 (doors +Z; freezer door on top, silver bar handles).
    balance=True: it stands on its bottom front-right (+X,+Z) CORNER at pos (= spike tip), centre of mass straight above, and
    turns `spin` degrees about the vertical through that point; wobble*t adds a tiny teeter. balance=False: on
    its feet, pos = floor centre."""
    w, h, d = FRIDGE_SIZE
    if balance:
        v = np.array([-w / 2, h / 2, -d / 2])            # front-right bottom corner -> centre of mass
        y = _unit(v)
        x = _unit(np.cross(y, np.array([0, 0, 1.0])))
        z = np.cross(x, y)
        A = np.eye(4)
        A[:3, 0], A[:3, 1], A[:3, 2] = x, y, z            # local frame where v is up
        Rinv = A.T
        tw = wobble * 3.0 * math.sin(t * 5.3)
        B = trans(*_v(pos)) @ rot_y(spin) @ rot_z(tw) @ rot_x(0.6 * tw) @ scale_m(scale) @ Rinv @ \
            trans(-w / 2, 0, -d / 2)
    else:
        B = trans(*_v(pos)) @ rot_y(spin) @ scale_m(scale)
    out = [_box(B @ trans(0, h / 2, -0.05), (w, h, d - 0.1), FRIDGE),
           _box(B @ trans(0, h * 0.36, d / 2 - 0.02), (w - 0.06, h * 0.68, 0.14), FRIDGE),
           _box(B @ trans(0, h * 0.85, d / 2 - 0.02), (w - 0.06, h * 0.28, 0.14), FRIDGE),
           _box(B @ trans(0, h * 0.715, d / 2 + 0.03), (w - 0.1, 0.04, 0.06), FRIDGE_S, bevel=False),
           _box(B @ trans(0, 0.12, d / 2 - 0.05), (w - 0.2, 0.18, 0.12), (60, 64, 74), bevel=False)]
    for y0, y1 in ((h * 0.45, h * 0.65), (h * 0.76, h * 0.86)):
        out.append(_bar(B, (w / 2 - 0.3, y0, d / 2 + 0.2), (w / 2 - 0.3, y1, d / 2 + 0.2), 0.06, SILVER, n=6))
        for yy in (y0, y1):
            out.append(_bar(B, (w / 2 - 0.3, yy, d / 2 + 0.05), (w / 2 - 0.3, yy, d / 2 + 0.2), 0.04, SILVER, n=4))
    for (mx, my, mc) in ((-0.6, h * 0.55, (255, 80, 80)), (-0.2, h * 0.5, (255, 210, 40)), (-0.5, h * 0.43, (60, 160, 255))):
        out.append(_gem(B @ trans(mx, my, d / 2 + 0.08), (0.11, 0.11, 0.05), mc))
    out.append(_box(B @ trans(-0.35, h * 0.36, d / 2 + 0.07), (0.5, 0.65, 0.01), (255, 255, 250), bevel=False))  # note
    return out


# ================================================================= S03 ceiling
def ceiling_sag(k=1.0, t=0.0, pos=(0, 8, 0), size=4.0, yaw=0.0, seed=0, drips=True, fall=6.0):
    """Drywall ceiling patch bulging DOWN from pos (= ceiling underside point), diameter `size`. k 0..1 = sag
    depth (0.32*size at k=1) + a slow groan wobble with t. Faceted bands: drywall rim, dark brown stain ring,
    tan inner, darker centre; flat stain halo + cracks around it. drips: brown water drops fall `fall` units from
    the low point (0.55 s period). Draw it on (or just below) your ceiling plane."""
    p = _v(pos)
    M = trans(*p) @ rot_y(yaw)
    k = _clamp(k)
    D = size * 0.32 * k * (1 + 0.04 * math.sin(t * 3.1))
    R = size / 2
    out = [dict(T._mesh(T._disc_geo(), M @ trans(0, -0.012, 0) @ rot_x(90) @ scale_m(R * 1.35, R * 1.35, 0.01),
                        STAIN_L), cast=False, alpha=0.35)]
    out.append(dict(T._mesh(T._disc_geo(), M @ trans(0, -0.02, 0) @ rot_x(90) @ scale_m(R * 1.12, R * 1.12, 0.01),
                            STAIN), cast=False, alpha=0.3))
    rings = [(0.0, 1.0), (0.28, 0.88), (0.5, 0.74), (0.72, 0.55), (0.9, 0.3), (1.0, 0.06)]
    cols = (DRYWALL, (226, 214, 190), STAIN, STAIN_L, (172, 124, 70))
    for i in range(5):
        y0, r0 = rings[i]
        y1, r1 = rings[i + 1]
        g = T._loft(('hr_sag', i, round(k, 2)), [(-y0 * D - 0.001, r0 * R, r0 * R), (-y1 * D, r1 * R, r1 * R)],
                    shape=('ngon', 10))
        out.append(T._mesh(g, M, cols[i], cast=False, emit=0.25))
    rr = _rng(seed, 41)
    for i in range(5):
        a = rr.uniform(0, 360)
        L = R * rr.uniform(0.4, 0.8)
        out.append(_box(M @ rot_y(a) @ trans(R * 1.05 + L / 2, -0.03, 0) @ rot_y(rr.uniform(-15, 15)),
                        (L, 0.02, 0.05), (110, 80, 50), bevel=False, cast=False))
    if drips and k > 0.3:
        low = p + np.array([0, -D, 0])
        per = 0.55
        for j in range(2):
            ph = (t + j * per / 2) / per
            u = (ph % 1.0) * per
            if u < 0.18:
                s = u / 0.18
                out.append(_gem(trans(*(low + np.array([0, -0.08 * s, 0]))) @ scale_m(1, 1.4, 1), 0.13 * (0.4 + 0.6 * s), WATER))
            else:
                w = u - 0.18
                y = 0.5 * 26 * w * w
                if y < fall:
                    out.append(_gem(trans(*(low + np.array([0, -0.12 - y, 0]))) @ scale_m(0.8, 1.8, 0.8), 0.13, WATER))
    return out


def ceiling_hole(pos=(0, 8, 0), size=3.0, seed=0):
    """Ragged dark hole in the ceiling (just below pos) with torn drywall edge teeth - after drywall_burst."""
    p = _v(pos)
    out = [dict(T._mesh(T._disc_geo(), trans(p[0], p[1] - 0.03, p[2]) @ rot_x(90) @ scale_m(size / 2, size / 2, 0.01),
                        (34, 28, 26)), cast=False, unlit=True)]
    for i in range(12):
        r = _rng(seed, 51, i)
        a = i * 30 + r.uniform(-8, 8)
        out.append(_box(trans(*p) @ rot_y(a) @ trans(size / 2, -0.06 - r.uniform(0, 0.15), 0) @ rot_z(r.uniform(-30, 10)),
                        (r.uniform(0.25, 0.5), 0.08, r.uniform(0.3, 0.6)), DRYWALL, bevel=False))
    return out


def drywall_burst(t, origin, size=1.0, floor=0.0, seed=0, n=18, hole=True):
    """ON fx_s04_crash: drywall slabs (white face, grey core) + chunks blast DOWN from origin (ceiling point),
    tumble and land on `floor`; white flash, impact star, big off-white dust puffs + a dust shower. hole=True also
    draws ceiling_hole at origin. ~90 items at peak."""
    if t < 0:
        return []
    o = _v(origin)
    out = ceiling_hole(o, 3.2 * size, seed) if hole else []
    for i in range(n):
        r = _rng(seed, 52, i)
        v = np.array([r.gauss(0, 1) * 3.0, -r.uniform(1, 5), r.gauss(0, 1) * 3.0]) * size
        q, landed, tl = _ballistic(o + np.array([0, -0.2, 0]), v, t, 20.0, floor, rest_h=0.05)
        R = _tumble(r, min(t, tl), 500) if not landed else rot_y(r.uniform(0, 360)) @ rot_x(r.uniform(-8, 8))
        sx, sz = r.uniform(0.3, 0.8) * size, r.uniform(0.3, 0.7) * size
        if i % 3 == 2:
            out.append(_shard(trans(*q) @ R, 0.22 * size, (210, 206, 196)))
        else:
            G = trans(*q) @ R
            out.append(_box(G, (sx, 0.1 * size, sz), (200, 198, 192), bevel=False))
            out.append(_box(G @ trans(0, -0.055 * size, 0), (sx, 0.02, sz), DRYWALL, bevel=False))
    out += impact_star(o + np.array([0, -0.5, 0]), t, size=1.2 * size, color=(255, 255, 255))
    if t < 0.12:
        out.append(_glow(o, 6 * size, (255, 255, 240), 1 - t / 0.12))
    for j in range(4):
        tj = t - j * 0.06
        if 0 <= tj < 1.2:
            a = j * 1.7
            q = o + np.array([math.cos(a) * 0.9, -0.8 - 1.4 * j * 0.5 - 2.0 * tj, math.sin(a) * 0.9]) * size
            out += FX.puff(q, tj, seed=seed + j, size=1.4 * size, color=(236, 232, 222))
    if t < 2.0:
        for i in range(14):
            r = _rng(seed, 53, i)
            u = (t * 1.3 + r.random()) % 1.0
            q = o + np.array([r.uniform(-1.4, 1.4), -u * 6, r.uniform(-1.4, 1.4)]) * size
            if q[1] > floor:
                out.append(_gem(trans(*q), 0.04 * size, (225, 220, 210)))
    return out


# ================================================================= toilet
TOILET_SEAT = 1.55     # seat top above pos


def toilet(pos=(0, 0, 0), yaw=0.0, scale=1.0, lid=1.0, flush_t=None):
    """Cheap porcelain toilet (front +Z, tank at -Z): faceted bowl, white seat (top at TOILET_SEAT), lid up
    (lid 1) or down (0), tank + chrome handle. flush_t = s since flush: blue water swirls in the bowl (1.2 s).
    Sit: T.sit({'pos': (x, 0, z + 0.2), 'yaw': yaw}, seat_y=pos.y + TOILET_SEAT)."""
    M = trans(*_v(pos)) @ rot_y(yaw) @ scale_m(scale)
    out = [T._mesh(T._loft('hr_tbase', [(0.0, 0.42, 0.55), (0.75, 0.3, 0.42), (1.05, 0.5, 0.66)], shape=('ngon', 8)),
                   M @ trans(0, 0, 0.15), PORC),
           T._mesh(T._loft('hr_tbowl', [(1.05, 0.62, 0.82), (1.45, 0.72, 0.92)], shape=('ngon', 10)),
                   M @ trans(0, 0, 0.15), PORC),
           T._mesh(T._loft('hr_tseat', [(1.45, 0.75, 0.95), (1.55, 0.75, 0.95)], shape=('ngon', 10)),
                   M @ trans(0, 0, 0.15), (242, 242, 236)),
           T._mesh(T._disc_geo(), M @ trans(0, 1.56, 0.2) @ rot_x(-90) @ scale_m(0.5, 0.68, 0.01), (120, 190, 240),
                   cast=False),
           _box(M @ trans(0, 2.15, -0.75), (1.4, 1.3, 0.55), PORC),
           _box(M @ trans(0, 2.84, -0.75), (1.5, 0.12, 0.65), PORC_S),
           _box(M @ trans(-0.55, 2.55, -0.45), (0.3, 0.07, 0.07), STEEL, emit=0.2)]
    L = M @ trans(0, 1.56, -0.62) @ rot_x(-95 * _clamp(lid))
    out.append(T._mesh(T._loft('hr_tlid', [(0.0, 0.72, 0.9), (0.07, 0.7, 0.88)], shape=('ngon', 10)),
                       L @ trans(0, 0, 0.82) @ rot_x(0), (242, 242, 236)))
    if flush_t is not None and 0 <= flush_t < 1.2:
        u = flush_t / 1.2
        for i in range(3):
            a = flush_t * 720 + i * 120
            out.append(_box(M @ trans(0, 1.575, 0.2) @ rot_y(a) @ trans(0.25 * (1 - u), 0, 0) @ rot_y(20),
                            (0.35, 0.01, 0.06), (255, 255, 255), unlit=True, cast=False, bevel=False))
    return out


# ================================================================= S03 $20, concrete
def _bill_img():
    def d(dr, im):
        W, Hh = 512, 220
        dr.rectangle((0, 0, W, Hh), fill=CASH + (255,))
        dr.rectangle((10, 10, W - 10, Hh - 10), outline=CASH_D + (255,), width=6)
        dr.ellipse((176, 30, 336, 190), fill=CASH_L + (255,), outline=CASH_D + (255,), width=5)
        dr.text((256, 112), '$20', font=ImageFont.truetype(FONT_B, 74), fill=(20, 80, 30, 255), anchor='mm')
        for x, y in ((50, 46), (W - 50, Hh - 46)):
            dr.text((x, y), '20', font=ImageFont.truetype(FONT_B, 40), fill=(230, 255, 220, 255), anchor='mm')
        for x in (70, W - 120):
            dr.rectangle((x, 140 if x < 200 else 40, x + 50, 150 if x < 200 else 50), fill=CASH_D + (255,))
    return _img('bill', (512, 220), d)


def _bill_tile(i, j, nx, ny):
    def make():
        im = _bill_img()
        W, Hh = im.size
        return im.crop((i * W // nx, (ny - 1 - j) * Hh // ny, (i + 1) * W // nx, (ny - j) * Hh // ny))
    return _cache(('hr_billt', i, j, nx, ny), make)


def bill_20(hand_frame=None, pos=None, rot=(0, 0, 0), scale=1.0, m=None, crumple=0.0, seed=0, t=0.0, wave=0.0):
    """Green "$20" bill 1.3 x 0.56 (oversized for reading), local XY plane facing +Z, readable both sides.
    origin = bottom-edge centre (pinched in the fist), bill sticks up +Y. crumple 0..1 = faceted crinkle (3x2
    tiles tilt + shrink). wave 0..1 flaps it with t (fx_s03_rustle)."""
    M = _HM(hand_frame, pos, rot, scale, m)
    if wave:
        M = M @ rot_z(14 * wave * math.sin(t * 18)) @ rot_x(10 * wave * math.sin(t * 11))
    W, Hh, nx, ny = 1.3, 0.56, 3, 2
    c = _clamp(crumple)
    sh = 1 - 0.3 * c
    out = []
    for i in range(nx):
        for j in range(ny):
            r = _rng(seed, 61, i, j)
            cx = (-W / 2 + (i + 0.5) * W / nx) * sh
            cy = ((j + 0.5) * Hh / ny) * sh
            R = rot_x(r.uniform(-40, 40) * c) @ rot_y(r.uniform(-45, 45) * c) @ rot_z(r.uniform(-15, 15) * c)
            G = M @ trans(cx, cy, r.uniform(-0.08, 0.08) * c) @ R
            img = _bill_tile(i, j, nx, ny)
            out += _two(G, W / nx * 1.02, Hh / ny * 1.02, img, ('hr_billt', i, j), off=0.004, unlit=False, emit=0.3)
    return out


def concrete_chute(t, src, dst, k=1.0, width=1.0, seed=0, drop=2.2):
    """Grey steel chute (U trough, ribbed, orange end hoop) from src (high end) down to a lip `drop` above dst,
    wet concrete sliding in it, and a lumpy pour falling from the lip onto dst. k 0..1 = pour amount (0 = dry
    chute only; ramp it in 0.1 s ON fx_s03_splorch). t animates the flow."""
    a = _v(src)
    b = _v(dst)
    hz = b - a
    hz[1] = 0
    lip = b + np.array([0, drop, 0]) - _unit(hz) * 0.6 * width
    F, L = _seg_frame(a, lip)
    # orient trough so its opening faces world-up as much as possible
    yv = _unit(lip - a)
    xv = _unit(np.cross(yv, np.array([0, 1.0, 0])))
    if np.linalg.norm(np.cross(yv, np.array([0, 1.0, 0]))) < 1e-3:
        xv = np.array([1.0, 0, 0])
    zv = np.cross(xv, yv)
    if zv[1] < 0:
        xv, zv = -xv, -zv
    F = np.eye(4)
    F[:3, 0], F[:3, 1], F[:3, 2], F[:3, 3] = xv, yv, zv, a
    w = 0.9 * width
    out = [_box(F @ trans(0, L / 2, -0.05), (w, L, 0.08), (120, 124, 132)),
           _box(F @ trans(-w / 2, L / 2, 0.15), (0.08, L, 0.45), (150, 154, 162)),
           _box(F @ trans(w / 2, L / 2, 0.15), (0.08, L, 0.45), (150, 154, 162))]
    for i in range(int(L / 1.0)):
        out.append(_box(F @ trans(0, 0.5 + i, -0.12), (w + 0.2, 0.08, 0.1), (100, 104, 112), bevel=False))
    out.append(_box(F @ trans(0, L - 0.05, 0.12), (w + 0.25, 0.12, 0.55), ORANGE))
    k = _clamp(k)
    if k > 0:
        for i in range(6):
            u = ((t * 1.6 + i / 6) % 1.0)
            out += _blob(_pt(F, ((i * 37) % 7 - 3) * 0.05 * w, u * L, 0.08), 0.17 * w * k, CONC_W, roll=i * 40, emit=0.15)
        for i in range(14):
            r = _rng(seed, 71, i)
            u = (t * 2.2 + i / 14) % 1.0
            q = lip + (b - lip) * u + np.array([r.uniform(-0.15, 0.15), 0, r.uniform(-0.15, 0.15)]) * width
            q[1] = lip[1] - (lip[1] - b[1]) * u * u
            out += _blob(q, (0.17 + 0.07 * r.random()) * width * k, CONC_W if i % 3 else CONC_D, roll=r.uniform(0, 90) + t * 200, emit=0.15)
        out += _blob(b + np.array([0, 0.1, 0]), 0.5 * width * k, CONC_W, roll=t * 60)
    return out


def concrete_block(k=1.0, pos=(0, 0, 0), size=(2.4, 1.3, 2.0), yaw=0.0, seed=0):
    """Wet concrete -> neat grey block over the feet. pos = floor centre (between the sneakers). k 0..0.5: a lumpy
    wet mound spreads and rises; 0.5..1: it firms up into a crisp bevelled block (size, top at size[1]) with a
    few aggregate specks; k=1 = final block (hold it for the rest of the film)."""
    M = trans(*_v(pos)) @ rot_y(yaw)
    k = _clamp(k)
    sx, sy, sz = size
    out = []
    if k < 0.75:
        a = _clamp(k / 0.5)
        out.append(dict(T._mesh(T._disc_geo(), M @ trans(0, 0.02, 0) @ rot_x(-90) @ scale_m(0.6 * sx * a + 0.01, 0.6 * sz * a + 0.01, 0.01),
                                CONC_W), cast=False))
        fade = 1 - _clamp((k - 0.5) / 0.25)
        for i in range(9):
            r = _rng(seed, 81, i)
            x, z = r.uniform(-0.45, 0.45) * sx, r.uniform(-0.45, 0.45) * sz
            rad = (0.24 + 0.14 * r.random()) * min(sx, sz) * a * (0.4 + 0.6 * fade)
            if rad > 0.02:
                out += _blob(_pt(M, x, rad * 0.5 + sy * 0.25 * a * (1 - fade), z), rad, CONC_W, roll=r.uniform(0, 90), emit=0.15)
    if k > 0.5:
        h = sy * _ease_out((k - 0.5) / 0.5)
        if h > 0.02:
            col = _mix(CONC_W, CONC, _clamp((k - 0.5) / 0.5))
            out.append(_box(M @ trans(0, h / 2, 0), (sx, h, sz), col))
            if k > 0.9:
                for i in range(10):
                    r = _rng(seed, 82, i)
                    face = i % 3
                    if face == 0:
                        p = (r.uniform(-0.45, 0.45) * sx, h + 0.005, r.uniform(-0.45, 0.45) * sz)
                    elif face == 1:
                        p = (r.uniform(-0.45, 0.45) * sx, r.uniform(0.15, 0.85) * h, sz / 2 + 0.005)
                    else:
                        p = (sx / 2 + 0.005, r.uniform(0.15, 0.85) * h, r.uniform(-0.45, 0.45) * sz)
                    out.append(_gem(M @ trans(*p), (0.06, 0.03, 0.05), CONC_D))
    return out


# ================================================================= S03 drill + bolts
def power_drill(hand_frame=None, pos=None, rot=(0, 0, 0), scale=1.0, m=None, t=0.0, rev=0.0):
    """Yellow cordless drill: origin = grip in the fist (black grip down to a battery), body above (+Y), chuck +
    long silver bit along +Z (tip 1.45 out). rev 0..1 = spinning bit (twist facets) + blur disc + rev ticks."""
    M = _HM(hand_frame, pos, rot, scale, m)
    out = [_box(M @ trans(0, -0.05, -0.05) @ rot_x(-10), (0.24, 0.62, 0.28), DRILL_D),
           _box(M @ trans(0, -0.45, -0.1), (0.36, 0.22, 0.5), DRILL_D),
           _box(M @ trans(0, -0.33, -0.1), (0.34, 0.06, 0.46), DRILL_Y, bevel=False),
           _box(M @ trans(0, 0.42, -0.05), (0.34, 0.4, 0.85), DRILL_Y),
           _box(M @ trans(0, 0.42, -0.5), (0.3, 0.3, 0.12), DRILL_D),
           _box(M @ trans(0, 0.2, 0.13), (0.1, 0.12, 0.1), DRILL_D),
           _cyl(M @ trans(0, 0.42, 0.48) @ rot_x(90), 0.15, 0.25, DRILL_D, seg=8)]
    spin = t * 2400 * rev
    B = M @ trans(0, 0.42, 0.6) @ rot_x(90)
    out.append(_cyl(B @ trans(0, 0.08, 0) @ rot_y(spin), 0.1, 0.18, STEEL_D, seg=6))
    for i in range(4):
        out.append(_box(B @ trans(0, 0.25 + 0.17 * i, 0) @ rot_y(spin + i * 45), (0.1, 0.17, 0.04), STEEL, bevel=False))
    out.append(_cyl(B @ trans(0, 0.88, 0), 0.035, 0.12, STEEL, seg=6))
    if rev > 0:
        out.append(_add(_cyl(B @ trans(0, 0.5, 0), 0.13, 0.7, (255, 255, 255), seg=8), 0.25 * rev))
        for i in range(3):
            a = math.radians(i * 120 + t * 900)
            q = _pt(M, 0.45 * math.cos(a), 0.42 + 0.45 * math.sin(a), 0.1)
            out.append(_glow(q, 0.25, (255, 240, 160), 0.6 * rev))
    return out


def drill_tip(hand_frame, scale=1.0):
    """World point of the drill bit tip."""
    return _pt(_v(hand_frame) @ scale_m(scale), 0, 0.42, 1.48)


BOLT_YS = (0.42, 0.58, 0.74, 0.9)


def bolts(k_list, cowlick_frame, h=2.4, scale=1.0, dir=(0, 0.12, -1), ys=BOLT_YS, xs=(-0.08, 0.08, -0.08, 0.08),
          travel=1.6, seed=0):
    """Four giant silver hex bolts driven through the spike into the beam (fx_s03_drill, one pop each).
    cowlick_frame = 4x4 at the spike base (+Y up the spike, +Z forward), h = spike height; bolt i sits at
    local (xs[i], ys[i]*h, 0) and drives along `dir` (local; default straight back, slightly up: dress the
    set so the beam's front face sits just behind the upper spike). k_list[i]:
    None/<0 = not there, 0..1 = spinning in from `travel` out, 1 = seated (head flush + washer), k>1 = (k-1) is
    s since seated: impact star + sparks + a puff of hair-dust for 0.35 s. Pass e.g. k=(t-t_i)/0.25 + 0 clipped
    to 1, then 1 + (t - t_i - 0.25) for the pop."""
    C = _v(cowlick_frame)
    d = _unit(dir)
    out = []
    for i, k in enumerate(k_list):
        if k is None or k < 0:
            continue
        kk = min(1.0, k)
        base = _pt(np.eye(4), xs[i % len(xs)], ys[i % len(ys)] * h, 0)
        p = base - d * (travel * (1 - _ease_out(kk)) * scale)
        F = C @ _frame_to(p, d) @ rot_z((1 - kk) * 900 + i * 17)
        s = scale
        out.append(_cyl(F @ trans(0, 0, -0.32 * s) @ rot_x(90), 0.2 * s, 0.16 * s, BOLT, seg=6, emit=0.15))
        out.append(_cyl(F @ trans(0, 0, -0.22 * s) @ rot_x(90), 0.25 * s, 0.04 * s, SILVER_D, seg=10))
        out.append(_cyl(F @ trans(0, 0, -0.41 * s) @ rot_x(90), 0.08 * s, 0.03 * s, (235, 240, 248), seg=6, emit=0.3))
        if kk < 1:
            out.append(_cyl(F @ trans(0, 0, 0.6 * s) @ rot_x(90), 0.09 * s, 1.6 * s, STEEL_D, seg=6))
            for j in range(4):
                out.append(_cyl(F @ trans(0, 0, (0.0 + 0.35 * j) * s) @ rot_x(90), 0.11 * s, 0.05 * s, BOLT, seg=6))
        if k > 1:
            pt = k - 1
            hp = _pt(F, 0, 0, -0.45 * s)
            out += impact_star(hp, pt, size=0.55 * s, color=(255, 255, 255), life=0.3)
            if pt < 0.35:
                for j in range(6):
                    r = _rng(seed, 91, i, j)
                    v = np.array([r.uniform(-3, 3), r.uniform(0, 4), r.uniform(-3, 3)]) * s
                    out.append(_glow(hp + v * pt + np.array([0, -8 * pt * pt, 0]), 0.25 * s, (255, 210, 90), 1 - pt / 0.35))
    return out


# ================================================================= S05 inspector
def mallet(hand_frame=None, pos=None, rot=(0, 0, 0), scale=1.0, m=None):
    """Tiny metal mallet 0.75 long: origin = grip, handle +Y (black grip, steel shaft), small steel head (axis
    local X, faces +-X) at y 0.68. mallet_head_point -> the +X face."""
    M = _HM(hand_frame, pos, rot, scale, m)
    return [_bar(M, (0, -0.12, 0), (0, 0.62, 0), 0.03, STEEL_D, n=6),
            _bar(M, (0, -0.14, 0), (0, 0.14, 0), 0.05, INK, n=6),
            _cyl(M @ trans(0, 0.68, 0) @ rot_z(90), 0.08, 0.3, STEEL, seg=8, emit=0.2),
            _cyl(M @ trans(0.16, 0.68, 0) @ rot_z(90), 0.085, 0.03, (235, 240, 250), seg=8, emit=0.3)]


def mallet_head_point(hand_frame, scale=1.0):
    return _pt(_v(hand_frame) @ scale_m(scale), 0.18, 0.68, 0)


def _ringwave_img():
    def d(dr, im):
        for w, a in ((22, 70), (12, 160), (5, 255)):
            dr.ellipse((14 - w / 2 + 10, 14 - w / 2 + 10, 242 + w / 2 - 10, 242 + w / 2 - 10), outline=(255, 255, 255, a), width=int(w))
    return _img('ringw', (256, 256), d)


def ring_waves(t, origin, size=1.0, n=4, period=0.14, life=0.7, color=(255, 230, 120), cam=None):
    """ON fx_s05_ping: bell ring - n concentric outlined rings expand from origin (one every `period` s, each
    grows 0.3 -> 3*size and fades over `life`), a white flash, and twinkles on the first ring. Billboards (or
    facing cam). Pair with ring_shake(t) on the spike."""
    if t < 0:
        return []
    o = _v(origin)
    out = []
    for i in range(n):
        u = (t - i * period) / life
        if 0 <= u < 1:
            s = size * (0.3 + 2.7 * _ease_out(u))
            out.append(_bb(o, s, s, _ringwave_img(), 'hr_ringw', alpha=(1 - u) ** 1.2) | {'color': color})
            if i == 0:
                out.append(_glow(o, s * 0.8, color, 0.35 * (1 - u)))
    if t < 0.08:
        out.append(_glow(o, 2.0 * size, (255, 255, 255), 1 - t / 0.08))
    if t < 0.6:
        for j in range(4):
            a = math.radians(45 + 90 * j)
            rr = size * (0.5 + 2.0 * _ease_out(t / 0.6))
            out.append(_bb(o + np.array([math.cos(a) * rr, math.sin(a) * rr, 0]), 0.5 * size * (1 - t / 0.6),
                           0.5 * size * (1 - t / 0.6), _twinkle_img(), 'hx_twinkle', roll=t * 300))
    return out


def ring_shake(t, amp=4.0, hz=22.0, decay=4.0):
    """Bell vibration angle in degrees for the spike (rot_z at the base) after a tap; 0 for t<0."""
    if t < 0:
        return 0.0
    return amp * math.exp(-t * decay) * math.sin(t * 2 * math.pi * hz)


def _sticker_img():
    def d(dr, im):
        W, Hh = 512, 256
        dr.rounded_rectangle((4, 4, W - 4, Hh - 4), 40, fill=(255, 255, 255, 255))
        dr.rounded_rectangle((16, 16, W - 16, Hh - 16), 30, fill=GREEN + (255,))
        dr.rounded_rectangle((30, 30, W - 30, Hh - 30), 22, outline=(255, 255, 255, 255), width=5)
        dr.line([(60, 128), (88, 160), (136, 92)], fill=(255, 255, 255, 255), width=18, joint='curve')
        dr.text((322, 130), 'APPROVED', font=ImageFont.truetype(FONT_B, 54), fill=(255, 255, 255, 255), anchor='mm')
    return _img('sticker', (512, 256), d)


def approved_sticker(pos=None, rot=(0, 0, 0), scale=1.0, m=None, t=None):
    """Green rounded APPROVED permit sticker 1.0 x 0.5 (white border, check mark), face +Z. t = s since slapped:
    squash pop (0.1 s). Reference only - the rig draws the face version."""
    M = _M(pos, rot, scale, m)
    if t is not None:
        if t < 0:
            return []
        s = 1 + 0.25 * max(0.0, 1 - t / 0.1)
        M = M @ scale_m(s, 1 / s, 1)
    return [_box(M @ trans(0, 0, -0.01), (0.98, 0.48, 0.02), GREEN_D, bevel=False),
            _tquad(M @ trans(0, 0, 0.002), 1.0, 0.5, _sticker_img(), 'hr_sticker', unlit=True, emit=0.3)]


def _notice_img():
    def d(dr, im):
        W, Hh = 256, 340
        dr.rectangle((0, 0, W, Hh), fill=RED_P + (255,))
        dr.rectangle((8, 8, W - 8, Hh - 8), outline=(255, 230, 220, 255), width=4)
        f = ImageFont.truetype(FONT_B, 50)
        dr.text((128, 48), 'RENT', font=f, fill=(255, 255, 255, 255), anchor='mm')
        dr.text((128, 100), 'INCREASE', font=ImageFont.truetype(FONT_B, 36), fill=(255, 255, 255, 255), anchor='mm')
        dr.polygon([(128, 128), (150, 160), (138, 160), (138, 186), (118, 186), (118, 160), (106, 160)],
                   fill=(255, 230, 60, 255))
        for i in range(6):
            dr.rectangle((30, 205 + 20 * i, 226 - (i % 3) * 30, 213 + 20 * i), fill=(255, 190, 180, 255))
    return _img('notice', (256, 340), d)


def rent_notice(k_slide=1.0, pocket_world=(0, 0, 0), yaw=0.0, scale=1.0, tilt=8.0, pocket_color=None):
    """Red "RENT INCREASE" notice 0.5 x 0.66 (bold white text on the top third, yellow up-arrow). pocket_world =
    world point of the shirt-pocket opening (top centre) or a 4x4 frame there (+Y up, +Z out of the chest);
    with a point, yaw turns it to face the chest direction. k_slide 0..1: slides down from 0.9 above into the
    pocket; at 1 the top ~0.3 (RENT INCREASE) sticks out. pocket_color = shirt colour -> also draws a pocket
    patch 0.6 x 0.48 in front (hides the tucked part) if the rig's shirt has none."""
    P = _v(pocket_world)
    F = P if P.shape == (4, 4) else trans(*P) @ rot_y(yaw)
    k = _clamp(k_slide)
    y = 0.9 * (1 - _ease_out(k)) - 0.66 + 0.38
    G = F @ scale_m(scale) @ trans(0, y + 0.33, 0.03) @ rot_z(tilt * (1 - 0.5 * k))
    out = _two(G, 0.5, 0.66, _notice_img(), 'hr_notice', off=0.005, unlit=False, emit=0.3)
    if pocket_color is not None:
        Pk = F @ scale_m(scale)
        out += [_box(Pk @ trans(0, -0.24, 0.07), (0.6, 0.48, 0.03), pocket_color),
                _box(Pk @ trans(0, -0.015, 0.088), (0.6, 0.03, 0.02), _mix(pocket_color, INK, 0.3), bevel=False)]
    return out


def _clip_img():
    def d(dr, im):
        W, Hh = 256, 320
        dr.rectangle((0, 0, W, Hh), fill=(252, 252, 248, 255))
        dr.text((128, 34), 'INSPECTION', font=ImageFont.truetype(FONT_B, 28), fill=INK + (255,), anchor='mm')
        for i in range(6):
            y = 80 + i * 38
            dr.rectangle((22, y, 46, y + 24), outline=INK + (255,), width=3)
            dr.line([(26, y + 12), (34, y + 20), (46, y + 2)], fill=GREEN_D + (255,), width=5)
            dr.rectangle((60, y + 8, 220 - (i % 2) * 40, y + 16), fill=(160, 166, 178, 255))
    return _img('clip', (256, 320), d)


def clipboard(pos=None, rot=(0, 0, 0), scale=1.0, m=None, t_click=None):
    """Brown clipboard 0.9 x 1.2 (face +Z, top +Y): white INSPECTION checklist with green ticks, steel clip.
    origin = board centre. t_click = s since the click: the clip snaps (lever flips, 0.12 s) + tiny white tick."""
    M = _M(pos, rot, scale, m)
    out = [_box(M, (0.9, 1.2, 0.05), BOARD),
           _tquad(M @ trans(0, -0.05, 0.03), 0.78, 0.98, _clip_img(), 'hr_clip', unlit=True, emit=0.15),
           _box(M @ trans(0, 0.55, 0.05), (0.42, 0.14, 0.06), STEEL, emit=0.15)]
    ang = 0.0
    if t_click is not None and 0 <= t_click < 0.3:
        ang = 35 * math.sin(min(1.0, t_click / 0.12) * math.pi)
    out.append(_box(M @ trans(0, 0.62, 0.09) @ rot_x(-ang) @ trans(0, 0.06, 0), (0.3, 0.14, 0.03), STEEL_D))
    if t_click is not None and 0 <= t_click < 0.25:
        out += impact_star(_pt(M, 0, 0.72, 0.15), t_click, size=0.25, color=(255, 255, 255), life=0.25)
    return out


# ================================================================= S04 building shift
def dust_burst(t, origin, width=12.0, size=3.0, dir=(1, 0, 0), seed=0, n=8):
    """ON fx_s04_boom (exterior jerk): a line of tan dust clouds bursts along the building base (origin = base
    centre on the ground, `width` along dir), clouds roll outward/sideways, pebbles + facade chips fly, a flat
    shock ring races out. ~70 items. Combine with a camera shake + the building offset."""
    if t < 0 or t > 1.6:
        return []
    o = _v(origin)
    d = _unit(dir)
    e = np.cross(d, np.array([0, 1.0, 0]))
    out = []
    for i in range(n):
        f = (i / max(1, n - 1) - 0.5) * width
        r = _rng(seed, 101, i)
        tj = t - r.uniform(0, 0.08)
        q = o + d * f + e * r.uniform(0.3, 1.0) + d * 2.0 * size * _ease_out(max(0, tj) / 1.2) * np.sign(f or 1) * 0.3
        out += FX.puff(q + np.array([0, 0.3 * size, 0]), max(0.0, tj), seed=seed + i, size=size * r.uniform(0.8, 1.2),
                       color=DUST)
    for i in range(14):
        r = _rng(seed, 102, i)
        f = r.uniform(-0.5, 0.5) * width
        v = np.array([r.uniform(-3, 3), r.uniform(3, 8), 0]) + e * r.uniform(1, 4)
        q, landed, _ = _ballistic(o + d * f + np.array([0, r.uniform(0.5, 4), 0]), v * size * 0.5, t, 16.0, o[1], 0.05)
        out.append(_shard(trans(*q) @ _tumble(r, t), 0.12 * size, (170, 120, 90) if i % 2 else (150, 140, 120)))
    if t < 0.7:
        out += FX.shockwave(o, t, radius=width * 0.8)
    return out
