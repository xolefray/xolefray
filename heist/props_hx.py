"""props_hx.py - faceted props, FX and game HUD for "When you play way too much GTA 6" (low-poly, flat-shaded).

Every function returns a list of engine items and is a pure function of its arguments (t = seconds since the
event, k = progress 0..1; seeded RNG, never hash()). Person ~5.3 tall. `m=` (4x4) overrides pos/rot; `scale`
multiplies. Props never call toon landmarks: pass hand frames (T.hand_upright) / world points in.
No brands, no logos, no game branding. See briefs/API_HEIST_props.md; sheet: tests/props/heist_props_sheet.py

PROPS  game_controller, controller_fall, claw_hammer, display_case, case_wobble, sale_stand, plastic_watch,
       alarm_light, alarm_lights, alarm_look, fast_food_dumpster, tiny_bush, helicopter, rotor, heli_spot_point,
       hatchback, hatchback_seat, car_wash_brushes, cruiser, candy_bar, cell_door, cell_door_k, metal_bunk, taser
FX     bonk_fx, spotlight_cone, foam_jets, car_foam, sparkle_particles, taser_wires, zap_arcs, clang_fx
HUD    wanted_stars, hp_bar (overlay dicts; importing this module registers them in overlay._FX)
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import rot_x, rot_y, rot_z, trans, scale_m
import toon as T
import fx_ss as FX
import props_leg as PL
import props_tw as TW
import props_ch as C
from props_leg import (_rng, _v, _unit, _clamp, _mix, _M, _pt, _sc, _gem, _bar, _bb, _glow, _frame_to,
                       _seg_frame, _font, _cache, _back, _ease_out, F_rot)
from props_tw import _box, _disc, _floor_disc, _ballistic, _extrude, impact_star

# ----------------------------------------------------------------- palette
INK = (24, 22, 28)
PAD = (52, 48, 74)
PAD_D = (34, 32, 50)
NEON_C = (60, 240, 255)
NEON_M = (255, 60, 220)
WOOD = (150, 92, 50)
WOOD_D = (110, 64, 34)
BRASS = (236, 188, 70)
VELVET = (120, 20, 60)
GLASS = (200, 235, 255)
STEEL = (178, 186, 198)
STEEL_D = (112, 120, 134)
RUBBER = (36, 36, 42)
RED = (220, 34, 40)
RED_D = (150, 18, 26)
ALARM = (255, 36, 30)
LEAF = (70, 190, 60)
LEAF_D = (40, 140, 50)
SILVER = (196, 202, 212)
SILVER_D = (150, 156, 168)
PRIMER = (132, 124, 122)
RUST = (170, 90, 50)
DIRT = (140, 118, 86)
CARGLASS = (130, 175, 210)
BRUSH = (40, 110, 255)
BRUSH_L = (110, 180, 255)
FOAM = (255, 255, 255)
COP_BLK = (30, 32, 40)
COP_WHT = (244, 246, 250)
HELI = (34, 54, 120)
YELLOW = (255, 220, 30)
ZAP = (170, 225, 255)
CHOC = (72, 38, 20)
CHOC_L = (140, 84, 48)
WRAP = (118, 72, 42)
WRAP_L = (196, 150, 96)
BARS = (130, 136, 146)
BARS_D = (90, 94, 104)
WATCH_COLS = [(255, 90, 170), (120, 230, 60), (60, 200, 255), (255, 150, 30), (170, 90, 255), (255, 230, 40)]
GEMS = [(80, 230, 255), (255, 50, 90), (60, 240, 120), (200, 120, 255), (255, 255, 255)]


def _img(key, size, draw):
    def make():
        im = Image.new('RGBA', size, (0, 0, 0, 0))
        draw(ImageDraw.Draw(im), im)
        return im
    return _cache(('hx', key), make)


def _ss(key, size, draw, s=3):
    """Supersampled sprite (drawn at s x then downsampled)."""
    def make():
        big = Image.new('RGBA', (size[0] * s, size[1] * s), (0, 0, 0, 0))
        draw(ImageDraw.Draw(big), s)
        return big.resize(size, Image.LANCZOS)
    return _cache(('hxss', key), make)


def _add(it, alpha=1.0):
    it.update({'blend': 'add', 'unlit': True, 'emit': 1.0, 'cast': False, 'alpha': float(_clamp(alpha))})
    return it


def _cyl(M, r, h, color, seg=10, **kw):
    it = {'kind': 'cyl', 'radius': float(r), 'height': float(h), 'segments': seg, 'color': tuple(color), 'm': M}
    it.update(kw)
    return it


def _star_poly(cx, cy, R, r, n=5, rot=0.0):
    return [(cx + (R if i % 2 == 0 else r) * math.cos(rot - math.pi / 2 + i * math.pi / n),
             cy + (R if i % 2 == 0 else r) * math.sin(rot - math.pi / 2 + i * math.pi / n)) for i in range(2 * n)]


def _facet_star(d, cx, cy, R, s, light=(255, 238, 90), dark=(246, 178, 16), ink=INK, rin=0.48, line=0.11):
    """Chunky 5-point star, ink outline, two-tone facets (each point split light/dark)."""
    d.polygon(_star_poly(cx, cy, R + line * R, (R + line * R) * rin * 1.08), fill=ink + (255,))
    P = _star_poly(cx, cy, R, R * rin)
    for i in range(10):
        d.polygon([(cx, cy), P[i], P[(i + 1) % 10]], fill=(light if i % 2 == 0 else dark) + (255,))
    d.polygon([(cx - R * 0.22, cy - R * 0.5), (cx - R * 0.08, cy - R * 0.62), (cx - R * 0.02, cy - R * 0.34)],
              fill=(255, 255, 240, 230))


def _star_img():
    return _ss('star', (128, 128), lambda d, s: _facet_star(d, 64 * s, 66 * s, 52 * s, s))


def _bird_img():
    def dr(d, s):
        k = s
        d.ellipse((22 * k, 40 * k, 104 * k, 106 * k), fill=INK + (255,))
        d.ellipse((28 * k, 46 * k, 98 * k, 100 * k), fill=(90, 190, 255, 255))
        d.ellipse((60 * k, 22 * k, 112 * k, 74 * k), fill=INK + (255,))
        d.ellipse((66 * k, 28 * k, 106 * k, 68 * k), fill=(90, 190, 255, 255))
        d.polygon([(104 * k, 40 * k), (126 * k, 50 * k), (102 * k, 58 * k)], fill=(255, 150, 20, 255), outline=INK + (255,))
        d.polygon([(40 * k, 64 * k), (14 * k, 36 * k), (70 * k, 58 * k)], fill=(40, 130, 230, 255), outline=INK + (255,))
        d.ellipse((80 * k, 36 * k, 96 * k, 52 * k), fill=(255, 255, 255, 255))
        d.ellipse((86 * k, 40 * k, 94 * k, 50 * k), fill=INK + (255,))
        d.polygon([(28 * k, 74 * k), (4 * k, 66 * k), (8 * k, 86 * k)], fill=(40, 130, 230, 255), outline=INK + (255,))
    return _ss('bird', (128, 128), dr)


def _twinkle_img():
    def dr(d, s):
        c = 64 * s
        for L, w, col in ((62, 12, (170, 230, 255, 255)), (54, 7, (255, 255, 255, 255))):
            P = []
            for i in range(8):
                a = -math.pi / 2 + i * math.pi / 4
                rr = (L if i % 2 == 0 else w) * s
                P.append((c + rr * math.cos(a), c + rr * math.sin(a)))
            d.polygon(P, fill=col)
    return _ss('twinkle', (128, 128), dr)


# ================================================================= S01 controller
def game_controller(pos=None, rot=(0, 0, 0), scale=1.0, m=None, glow=1.0, t=0.0):
    """Chunky generic game pad, 1.15 wide (local X), buttons up (+Y), front edge +Z. Neon cyan/magenta glowing
    edges (glow 0..1 pulses gently with t). Origin = body centre. No logo."""
    M = _M(pos, rot, scale, m)
    pul = glow * (0.85 + 0.15 * math.sin(t * 6.0))
    out = [_box(M, (0.78, 0.2, 0.46), PAD)]
    for sx in (-1, 1):
        G = M @ trans(sx * 0.38, -0.04, -0.12) @ rot_y(sx * 18) @ rot_x(-14)
        out.append(_gem(G, (0.2, 0.14, 0.34), (66, 62, 92)))
        out.append(_box(M @ trans(sx * 0.3, 0.1, 0.24), (0.22, 0.05, 0.05), PAD_D))          # shoulder button
        out.append(_add(_box(M @ trans(sx * 0.39, 0.0, 0.235) @ rot_y(-sx * 10), (0.26, 0.05, 0.03),
                             NEON_C if sx < 0 else NEON_M, bevel=False), 0.95 * pul))
        out.append(_add(_box(G @ trans(sx * 0.17, 0.03, -0.02), (0.03, 0.04, 0.34), NEON_C if sx < 0 else NEON_M,
                             bevel=False), 0.95 * pul))
    out.append(_add(_box(M @ trans(0, -0.02, 0.235), (0.5, 0.04, 0.03), NEON_C, bevel=False), 0.95 * pul))
    out.append(_add(_box(M @ trans(0, 0.105, 0.06), (0.16, 0.012, 0.05), NEON_M, bevel=False), pul))
    D = M @ trans(-0.26, 0.11, 0.06)
    out += [_box(D, (0.17, 0.035, 0.055), INK, bevel=False), _box(D, (0.055, 0.035, 0.17), INK, bevel=False)]
    for (dx, dz), c in zip(((0.26, -0.03), (0.26, 0.15), (0.17, 0.06), (0.35, 0.06)),
                           ((80, 220, 90), (255, 70, 70), (70, 140, 255), (255, 210, 40))):
        out.append(_cyl(M @ trans(dx, 0.115, dz), 0.04, 0.04, c, seg=8, emit=0.35))
    for sx in (-0.13, 0.13):
        S = M @ trans(sx, 0.12, -0.12)
        out += [_cyl(S, 0.035, 0.08, RUBBER, seg=6), _cyl(S @ trans(0, 0.05, 0), 0.07, 0.03, (70, 70, 84), seg=8)]
    if glow > 0:
        out.append(_glow(_pt(M, 0, 0, 0.1), 2.0 * _sc(M), NEON_C, 0.35 * pul))
        out.append(_glow(_pt(M, 0.3, 0, 0.0), 1.2 * _sc(M), NEON_M, 0.3 * pul))
    return out


def controller_fall(t, pos, floor=0.0, yaw=0.0, scale=1.0, seed=0, glow=1.0, vel=(0.6, 1.5, 0.8)):
    """The dropped pad: falls from pos (t=0 = release), tumbling, hits `floor`, one small bounce, rests flat."""
    p0 = _v(pos)
    r = _rng(seed, 7)
    v = _v(vel)
    g = 30.0
    q, landed, tl = _ballistic(p0, v, max(0.0, t), g, floor, rest_h=0.11 * scale)
    if not landed:
        ang = (r.uniform(300, 420) * t, r.uniform(-120, 120) * t, r.uniform(150, 260) * t)
        R = rot_y(yaw + ang[1]) @ rot_x(ang[0]) @ rot_z(ang[2])
    else:
        u = t - tl
        h = 0.5 * scale * max(0.0, math.sin(min(u / 0.22, 1.0) * math.pi)) if u < 0.22 else 0.0
        wob = 12 * math.exp(-u * 8) * math.sin(u * 40)
        q = q + np.array([0.0, h, 0.0])
        R = rot_y(yaw + 30) @ rot_x(wob) @ rot_z(wob * 0.5)
    return game_controller(m=trans(*q) @ R, scale=scale, glow=glow, t=t)


# ================================================================= S01-S02 heist
def claw_hammer(hand_frame=None, pos=None, rot=(0, 0, 0), scale=1.0, m=None):
    """Claw hammer, 1.5 long. Origin = grip in the fist, handle +Y, head at y 1.32: striking face +Z, claw -Z.
    hand_frame = T.hand_upright(style, pose, side) (tilt it so +Z hits the target)."""
    M = _v(hand_frame) @ scale_m(scale) if hand_frame is not None else _M(pos, rot, scale, m)
    out = [_bar(M, (0, -0.22, 0), (0, 1.25, 0), 0.075, WOOD, n=6),
           _bar(M, (0, -0.24, 0), (0, 0.26, 0), 0.095, (200, 40, 40), n=6),
           _box(M @ trans(0, 1.33, 0.1), (0.2, 0.22, 0.42), STEEL_D),
           _cyl(M @ trans(0, 1.33, 0.38) @ rot_x(90), 0.13, 0.16, STEEL, seg=8)]
    for sx in (-1, 1):
        out.append(_box(M @ trans(sx * 0.045, 1.38, -0.22) @ rot_x(-30), (0.07, 0.11, 0.32), STEEL_D))
        out.append(_box(M @ trans(sx * 0.045, 1.28, -0.42) @ rot_x(-62), (0.06, 0.08, 0.2), STEEL_D))
    return out


def hammer_head_point(hand_frame, scale=1.0):
    """World point of the striking face (for bonk/boing FX)."""
    return _pt(_v(hand_frame) @ scale_m(scale), 0, 1.33, 0.46)


def case_wobble(t):
    """BOING wobble of the reinforced glass: returns a (damped 7 Hz) value about -1..1 (0 before t=0 / after ~0.9 s)."""
    if t < 0 or t > 0.9:
        return 0.0
    return math.exp(-t * 5.0) * math.sin(t * 2 * math.pi * 7.0)


CASE_TOP = 2.3       # display_case: glass bottom / velvet height above pos (glass top at 3.25)


def display_case(pos=(0, 0, 0), yaw=0.0, scale=1.0, t_boing=None, hit=None, seed=0):
    """Jewelry display case 2.6 x 3.25 x 1.4: dark wood base with brass trim, red velvet pad with rings, a gold
    necklace and big faceted gems, a glass box on top (brass corner posts, white glints). t_boing = s since the
    hammer hit: the glass squash-wobbles (case_wobble) and, with hit (world point on the glass), an impact star
    + white ring. Glass front = +Z."""
    M = trans(*_v(pos)) @ rot_y(yaw) @ scale_m(scale)
    out = [_box(M @ trans(0, 1.1, 0), (2.6, 2.2, 1.4), WOOD_D),
           _box(M @ trans(0, 1.15, 0.71), (2.3, 1.7, 0.04), WOOD, bevel=False),
           _box(M @ trans(0, 2.22, 0), (2.7, 0.12, 1.5), BRASS, emit=0.15),
           _box(M @ trans(0, 0.06, 0), (2.7, 0.12, 1.5), BRASS, emit=0.15),
           _box(M @ trans(0, 2.32, 0), (2.4, 0.08, 1.2), VELVET)]
    r = _rng(seed, 3)
    for i in range(4):
        x = -0.85 + i * 0.55
        c = GEMS[i % len(GEMS)]
        out.append(_gem(M @ trans(x, 2.5, 0.25 - 0.18 * (i % 2)) @ rot_y(r.uniform(0, 90)), (0.15, 0.13, 0.15), c, emit=0.45))
        out.append(_cyl(M @ trans(x, 2.38, 0.25 - 0.18 * (i % 2)), 0.1, 0.06, BRASS, seg=8, emit=0.25))
    for j in range(9):
        a = math.pi * j / 8
        out.append(_gem(M @ trans(-0.4 * math.cos(a), 2.39, -0.1 - 0.32 * math.sin(a)), 0.045, BRASS, emit=0.35))
    out.append(_gem(M @ trans(0, 2.42, -0.48) @ rot_y(45), (0.12, 0.08, 0.12), GEMS[1], emit=0.5))
    w = case_wobble(t_boing) if t_boing is not None else 0.0
    G = M @ trans(0, 2.28, 0) @ rot_z(2.5 * w) @ scale_m(1 + 0.05 * w, 1 - 0.09 * w, 1 + 0.05 * w)
    out.append(_box(G @ trans(0, 0.47, 0), (2.44, 0.94, 1.24), GLASS, bevel=False, alpha=0.22, emit=0.2, cast=False))
    for sx in (-1, 1):
        for sz in (-1, 1):
            out.append(_box(G @ trans(sx * 1.2, 0.47, sz * 0.6), (0.06, 0.96, 0.06), BRASS, emit=0.2))
        out.append(_box(G @ trans(0, 0.95, sx * 0.6), (2.46, 0.05, 0.05), BRASS, emit=0.2))
    for gx, gw in ((-0.55, 0.16), (-0.25, 0.07), (0.6, 0.12)):
        out.append(_box(G @ trans(gx, 0.5, 0.63) @ rot_z(-35), (gw, 0.8, 0.005), (255, 255, 255), unlit=True,
                        alpha=0.55, cast=False, bevel=False))
        out.append(_box(G @ trans(gx + 0.1, 0.951, 0.1) @ rot_y(-35), (gw, 0.005, 0.9), (255, 255, 255), unlit=True,
                        alpha=0.45, cast=False, bevel=False))
    if t_boing is not None and hit is not None and 0 <= t_boing < 0.5:
        out += impact_star(hit, t_boing, size=0.5, color=(255, 255, 255))
        u = t_boing / 0.5
        out.append(_glow(hit, 0.4 + 2.2 * u, (220, 245, 255), 0.9 * (1 - u), kind='ring'))
    return out


def plastic_watch(pos=None, rot=(0, 0, 0), scale=1.0, m=None, color=0):
    """Cheap plastic watch, face on local +Z (radius 0.13), strap along Y (0.75). color = index or rgb."""
    M = _M(pos, rot, scale, m)
    c = WATCH_COLS[color % len(WATCH_COLS)] if isinstance(color, int) else color
    return [_box(M @ trans(0, 0, -0.01), (0.15, 0.75, 0.04), c),
            _cyl(M @ rot_x(90), 0.15, 0.08, c, seg=8),
            _cyl(M @ trans(0, 0, 0.042) @ rot_x(90), 0.11, 0.01, (255, 255, 255), seg=8, emit=0.2),
            _box(M @ trans(0, 0.035, 0.05) , (0.018, 0.08, 0.01), INK, bevel=False),
            _box(M @ trans(0.03, 0, 0.05) @ rot_z(90), (0.018, 0.06, 0.01), INK, bevel=False),
            _box(M @ trans(0.16, 0, 0), (0.05, 0.04, 0.04), _mix(c, INK, 0.3))]


def _sale_img():
    def dr(d, s):
        W = 256 * s
        c = W / 2
        P = _star_poly(c, c, 124 * s, 98 * s, n=14, rot=0.1)
        d.polygon(P, fill=INK + (255,))
        d.polygon(_star_poly(c, c, 116 * s, 92 * s, n=14, rot=0.1), fill=(255, 220, 30, 255))
        d.ellipse((c - 86 * s, c - 86 * s, c + 86 * s, c + 86 * s), fill=(230, 30, 40, 255))
        d.text((c, c - 22 * s), '50%', font=_font(74 * s), fill=(255, 255, 255, 255), anchor='mm',
               stroke_width=4 * s, stroke_fill=INK + (255,))
        d.text((c, c + 44 * s), 'OFF', font=_font(56 * s), fill=(255, 230, 40, 255), anchor='mm',
               stroke_width=4 * s, stroke_fill=INK + (255,))
    return _ss('sale', (256, 256), dr, s=2)


def sale_stand(pos=(0, 0, 0), yaw=0.0, scale=1.0, taken=None, t=0.0):
    """Little white pedestal (tray top at y 2.0) with 6 cheap plastic watches on a tilted black board and a big
    red/yellow "50% OFF" starburst sign (1.7 across, centre y ~3.9) on a pole. Front = +Z. taken = index of
    the grabbed watch (0..5; 2 = front middle) -> left empty, sign wobbles with t."""
    M = trans(*_v(pos)) @ rot_y(yaw) @ scale_m(scale)
    out = [_cyl(M @ trans(0, 0.06, 0), 0.6, 0.12, (240, 240, 244), seg=8),
           _cyl(M @ trans(0, 1.0, 0), 0.16, 1.9, (240, 240, 244), seg=8),
           _box(M @ trans(0, 1.95, 0), (1.7, 0.1, 1.1), (250, 250, 252))]
    B = M @ trans(0, 2.25, 0.05) @ rot_x(35)
    out.append(_box(B, (1.75, 0.08, 1.15), (40, 40, 70)))
    for i in range(6):
        if taken is not None and i == taken:
            continue
        x, z = (-0.55 + 0.55 * (i % 3)), (-0.27 if i < 3 else 0.27)
        out += plastic_watch(m=B @ trans(x, 0.07, z) @ rot_x(-90) @ rot_z(90 + 10 * (i % 2) - 5), scale=1.35, color=i)
    out.append(_bar(M, (0.75, 1.95, -0.4), (0.75, 3.3, -0.4), 0.04, STEEL_D, n=4))
    wob = 6 * math.sin(t * 9) * math.exp(-max(0.0, t) * 2) if taken is not None else 0.0
    S = M @ trans(0.75, 3.95, -0.36) @ rot_z(wob) @ rot_y(-12)
    out += C._two_sided(S, 1.7, 1.7, _sale_img(), 'hx_sale', unlit=True, emit=0.25)
    return out


# ================================================================= alarm
def alarm_lights(t, rpm=90.0, cam_dir=(0, 0, 1)):
    """Rotating-beacon level for lighting: {'color', 'level' 0.25..1 (peaks twice per turn when a beam faces
    cam_dir), 'angle' deg}. Feed alarm_look / use the colour for a tint."""
    ang = (t * rpm / 60.0 * 360.0) % 360.0
    a = math.radians(ang)
    cd = _unit(cam_dir)
    face = max(abs(math.cos(a) * cd[0] + -math.sin(a) * cd[2]), 0.0)
    lv = 0.25 + 0.75 * face ** 4
    return {'color': ALARM, 'level': lv, 'angle': ang}


def alarm_look(lk, t, k=1.0, rpm=90.0):
    """Copy of a world.look dict pulsed red by the beacon (ambient/key tint + grade + bloom). k = strength."""
    al = alarm_lights(t, rpm)
    d = {kk: (dict(v) if isinstance(v, dict) else v) for kk, v in lk.items()}
    lv = al['level'] * k
    li = dict(d.get('light') or {})
    li['ambient_color'] = _mix(li.get('ambient_color', (255, 255, 255)), (255, 90, 80), 0.6 * lv)
    li['color'] = _mix(li.get('color', (255, 255, 255)), (255, 70, 60), 0.7 * lv)
    d['light'] = li
    po = dict(d.get('post') or {})
    po['grade'] = _mix(po.get('grade', (255, 255, 255)), (255, 150, 140), 0.55 * lv)
    po['bloom'] = max(po.get('bloom', 0.2), 0.35 * k)
    d['post'] = po
    return d


def alarm_light(pos, t, scale=1.0, on=1.0, rpm=90.0, beam=5.0, ceiling=True, cam=None):
    """Red rotating beacon (0.7 wide): grey base, red faceted dome with a spinning reflector, two sweeping red
    additive beams (length `beam`) and a glow that flares when a beam points at `cam`. ceiling=True hangs it
    (dome down, pos = ceiling point); False = sits on pos. Use alarm_look/alarm_lights for the room tint."""
    up = -1.0 if ceiling else 1.0
    M = trans(*_v(pos)) @ scale_m(scale)
    ang = (t * rpm / 60.0 * 360.0) % 360.0
    out = [_cyl(M @ trans(0, up * 0.08, 0), 0.38, 0.16, (70, 70, 80), seg=8),
           _gem(M @ trans(0, up * 0.36, 0), (0.3, 0.32, 0.3), _mix(RED_D, ALARM, on), alpha=0.85, emit=0.3 + 0.6 * on,
                cast=False)]
    if on <= 0:
        return out
    c = _pt(M, 0, up * 0.36, 0)
    out.append(_box(trans(*c) @ rot_y(ang) @ scale_m(scale), (0.4, 0.22, 0.05), (255, 230, 200), unlit=True))
    for k2 in (0, 180):
        B = trans(*c) @ rot_y(ang + k2) @ scale_m(scale) @ trans(beam / 2, 0, 0) @ rot_z(90)
        out.append(_add({'kind': 'cone', 'radius': 0.55 * beam / 5.0, 'height': beam, 'segments': 10,
                         'color': ALARM, 'm': B}, 0.16 * on))
    lv = alarm_lights(t, rpm, cam_dir=(_v(cam) - c) if cam is not None else (0, 0, 1))['level']
    out.append(_glow(c, 2.4 * scale * (0.6 + 0.8 * lv), ALARM, on * (0.4 + 0.5 * lv)))
    out.append(_glow(c, 0.8 * scale, (255, 220, 200), on * 0.8 * lv))
    return out


# ================================================================= bonk
def bonk_fx(head_c, t, size=1.0, n=5, cam=None, hit=None, rps=1.3):
    """Cartoon dizzy halo: yellow faceted stars + little blue birdies circling above the head (pops in 0.15 s,
    loops). head_c = T.head_center; size ~ head radius (0.6-0.8). hit = forehead point -> big impact star for
    the first 0.35 s. Ring sits 0.75*size above head_c, radius 1.25*size (tilted toward cam)."""
    if t < 0:
        return []
    p = _v(head_c) + np.array([0, 0.75 * size, 0])
    pop = _back(_clamp(t / 0.15))
    out = []
    tilt_toward = _unit(_v(cam) - p) if cam is not None else np.array([0, 0, 1.0])
    tz = np.array([tilt_toward[0], 0, tilt_toward[2]])
    tz = _unit(tz) if np.linalg.norm(tz) > 1e-6 else np.array([0, 0, 1.0])
    tx = np.cross([0, 1, 0], tz)
    for i in range(n):
        a = 2 * math.pi * (i / n + t * rps)
        q = p + 1.25 * size * pop * (math.cos(a) * tx + math.sin(a) * tz) + np.array([0, 0.18 * size * math.sin(a), 0])
        bird = i % 2 == 1
        s = size * (0.55 if bird else 0.48) * pop
        it = _bb(q, s, s, _bird_img() if bird else _star_img(), 'hx_bird' if bird else 'hx_star', add=False,
                 roll=0 if bird else 25 * math.sin(t * 8 + i))
        it.update({'emit': 0.6, 'unlit': True})
        out.append(it)
    if hit is not None:
        out += impact_star(hit, t, size=0.55 * size)
    return out


# ================================================================= S03 back lot
def fast_food_dumpster(pos=(0, 0, 0), yaw=0.0, scale=1.0, lid=0.0):
    """Red steel dumpster 3.4 x 2.1 x 1.9, two black plastic lids (lid 0..1 opens the left one), side bars,
    casters, a black trash bag peeking out. Front = +Z. No text."""
    M = trans(*_v(pos)) @ rot_y(yaw) @ scale_m(scale)
    prof = [(-0.95, 0.25), (0.8, 0.25), (0.95, 2.0), (-0.95, 2.0)]
    body = _extrude('dumpster', [(z, y) for z, y in prof], 3.2)
    out = [T._mesh(body, M @ rot_y(90), RED),
           _box(M @ trans(0, 1.95, -0.0), (3.35, 0.14, 1.95), RED_D),
           _box(M @ trans(0, 0.9, 0.9) @ rot_x(5), (2.9, 0.12, 0.08), RED_D)]
    for sx in (-1, 1):
        out.append(_box(M @ trans(sx * 1.66, 1.15, 0), (0.1, 0.2, 1.6), (60, 60, 66)))
        for sz in (-1, 1):
            out.append(_cyl(M @ trans(sx * 1.35, 0.14, sz * 0.65) @ rot_x(90), 0.13, 0.1, RUBBER, seg=6))
    out.append(_gem(M @ trans(-0.6, 2.05, 0.1), (0.55, 0.3, 0.45), (40, 44, 40)))
    for i, sx in enumerate((-0.8, 0.8)):
        a = -100 * _clamp(lid) if i == 0 else 4
        L = M @ trans(sx, 2.04, -0.95) @ rot_x(a)
        out.append(_box(L @ trans(0, 0.04, 0.98), (1.58, 0.08, 2.0), (26, 26, 30)))
    return out


def tiny_bush(pos=(0, 0, 0), scale=1.0, t=0.0, rustle=0.0, seed=0, h=1.15):
    """Minuscule faceted shrub (~1.7 wide, h tall at scale 1): clumped green gems + 16 pointy leaves; rustle 0..1
    shakes it (with t) and sheds 3 leaves. pos = ground centre."""
    p = _v(pos)
    out = [_floor_disc(p, 0.95 * scale, (92, 70, 46))]
    r = _rng(seed, 11)
    sh = rustle * 4 * math.sin(t * 38)
    M = trans(*p) @ scale_m(scale) @ rot_z(sh) @ rot_x(sh * 0.6)
    for i in range(7):
        a = i * 2 * math.pi / 7 + r.uniform(-0.3, 0.3)
        rr = 0.42 if i else 0.0
        y = (0.45 if i else 0.72) * h
        out.append(_gem(M @ trans(rr * math.cos(a), y, rr * math.sin(a)) @ rot_y(r.uniform(0, 180)),
                        (r.uniform(0.38, 0.5), 0.42 * h, r.uniform(0.38, 0.5)), LEAF if i % 2 else LEAF_D))
    for i in range(16):
        a = r.uniform(0, 2 * math.pi)
        el = r.uniform(5, 60)
        d = np.array([math.cos(a) * math.cos(math.radians(el)), math.sin(math.radians(el)), math.sin(a) * math.cos(math.radians(el))])
        q = np.array([0, 0.5 * h, 0]) + d * np.array([0.78, 0.6 * h, 0.78])
        F = _frame_to((0, 0, 0), d)
        out.append(_gem(M @ trans(*q) @ F_rot(F) @ rot_z(r.uniform(0, 90)), (0.14, 0.04, 0.22),
                        (110, 215, 80) if i % 3 else LEAF_D))
    if rustle > 0:
        for i in range(3):
            u = (t * 0.9 + i / 3) % 1.0
            q = p + np.array([(i - 1) * 0.5 + 0.3 * math.sin(u * 9 + i), (h + 0.3 - 1.4 * u) * scale, 0.5])
            out.append(_gem(trans(*q) @ rot_z(u * 400 + i * 60), (0.1 * scale, 0.025, 0.16 * scale), (120, 220, 80),
                            alpha=float(1 - u)))
    return out


# ================================================================= S04 helicopter + spotlight
def rotor(t, rpm=420.0):
    """Main rotor angle in degrees (pure function of t). Tail rotor spins 3x."""
    return (t * rpm / 60.0 * 360.0) % 360.0


HELI_S = 2.0         # base scale of the helicopter geometry


def helicopter(pos=(0, 0, 0), yaw=0.0, t=0.0, scale=1.0, bank=0.0, light=1.0):
    """Generic police chopper, ~15 long incl. tail, rotor 23 across, body 4 tall (nose +X; pos = body centre): navy body, white belly band, tinted bubble canopy,
    tail boom + fin + spinning tail rotor, skids, 4-blade main rotor (rotor(t)) with a soft blur disc, red/white
    nav blinkers and a searchlight under the nose (heli_spot_point). No text."""
    M = trans(*_v(pos)) @ rot_y(yaw) @ rot_x(bank) @ scale_m(scale * HELI_S)
    body = T._loft(('hx', 'heli'), [(-1.5, 0.55, 0.55), (-0.6, 0.95, 0.85), (0.6, 1.0, 0.9), (1.4, 0.8, 0.75),
                                    (1.95, 0.35, 0.4)], shape=('ngon', 8))
    B = M @ rot_z(-90)
    out = [T._mesh(body, B, HELI),
           _box(M @ trans(0.1, -0.55, 0), (2.6, 0.3, 1.72), (240, 242, 248)),
           _gem(M @ trans(1.15, 0.2, 0), (0.85, 0.62, 0.8), (70, 110, 160), emit=0.15),
           _bar(M, (-1.3, 0.25, 0), (-5.6, 0.6, 0), 0.22, HELI, n=6),
           _box(M @ trans(-5.6, 1.1, 0) @ rot_z(-15), (0.6, 1.2, 0.1), HELI),
           _box(M @ trans(-5.3, 0.6, 0), (0.12, 0.08, 1.5), HELI),
           _bar(M, (0, 0.9, 0), (0, 1.35, 0), 0.12, (60, 64, 72), n=6),
           _box(M @ trans(-0.3, 0.92, 0), (1.4, 0.3, 0.9), (30, 40, 80))]
    for sz in (-1, 1):
        out.append(_bar(M, (-1.5, -1.45, sz * 0.9), (1.7, -1.45, sz * 0.9), 0.07, (40, 42, 48), n=5))
        for x in (-0.8, 0.8):
            out.append(_bar(M, (x, -0.8, sz * 0.55), (x, -1.45, sz * 0.9), 0.05, (40, 42, 48), n=4))
    ang = rotor(t)
    for i in range(4):
        R = M @ trans(0, 1.4, 0) @ rot_y(ang + 90 * i)
        out.append(_box(R @ trans(2.9, 0, 0), (5.6, 0.05, 0.36), (40, 42, 48), bevel=False, alpha=0.7, cast=False))
    out.append({'kind': 'cyl', 'radius': 5.8, 'height': 0.02, 'segments': 24, 'color': (120, 125, 140),
                'm': M @ trans(0, 1.4, 0), 'alpha': 0.22, 'cast': False, 'unlit': True})
    TR = M @ trans(-5.6, 1.2, 0.12) @ rot_z(rotor(t, 1300))
    out += [_box(TR, (1.4, 0.12, 0.03), (40, 42, 48), bevel=False), _box(TR @ rot_z(90), (1.4, 0.12, 0.03), (40, 42, 48), bevel=False)]
    blink = (t * 1.5) % 1.0 < 0.15
    out.append(_glow(_pt(M, -5.9, 1.6, 0), 0.8, (255, 40, 40) if blink else (120, 20, 20), 0.9 if blink else 0.3))
    sp = heli_spot_point(m=M)
    out.append(_cyl(trans(*sp) @ scale_m(_sc(M)), 0.22, 0.3, (60, 62, 70), seg=8))
    if light > 0:
        out.append(_glow(sp, 1.6 * _sc(M), (255, 255, 240), 0.9 * light))
    return out


def heli_spot_point(pos=(0, 0, 0), yaw=0.0, scale=1.0, bank=0.0, m=None):
    """World position of the chopper searchlight (source for spotlight_cone)."""
    M = m if m is not None else trans(*_v(pos)) @ rot_y(yaw) @ rot_x(bank) @ scale_m(scale * HELI_S)
    return _pt(M, 1.3, -0.95, 0)


def _spot_img():
    def dr(d, im):
        N = 128
        a = np.zeros((N, N), np.uint8)
        yy, xx = np.mgrid[0:N, 0:N]
        rr = np.hypot(xx - N / 2 + 0.5, yy - N / 2 + 0.5) / (N / 2)
        a = np.clip((1.0 - rr) / 0.12, 0, 1) * (0.75 + 0.25 * np.clip(1 - rr / 0.7, 0, 1))
        arr = np.zeros((N, N, 4), np.uint8)
        arr[..., :3] = 255
        arr[..., 3] = (a * 255).astype(np.uint8)
        im.paste(Image.fromarray(arr, 'RGBA'))
    return _img('spot', (128, 128), dr)


def spotlight_cone(src, target, k=1.0, radius=1.6, t=0.0, floor=None, spot=1.0, cam=None):
    """Harsh white volumetric searchlight: 3 nested additive cones src->target (radius at the target) + a bright
    disc ON the target (spot 0..1; keep <=0.6 on faces; pass cam so it sits in front of the target) + flare. k 0..1 = the SNAP: the beam shoots
    from src to target over k and the spot flashes in. floor = y of the ground -> a pool of light where the beam
    lands behind the target."""
    if k <= 0:
        return []
    a, b = _v(src), _v(target)
    k = _clamp(k)
    e = a + (b - a) * _ease_out(k)
    F, L = _seg_frame(a, e)
    out = []
    flick = 0.94 + 0.06 * math.sin(t * 31)
    for rr, al in ((1.0, 0.09), (0.72, 0.09), (0.42, 0.12)):
        Mc = F @ trans(0, L / 2, 0) @ rot_x(180)
        out.append(_add({'kind': 'cone', 'radius': radius * rr * _ease_out(k), 'height': L, 'segments': 16,
                         'color': (255, 255, 245), 'm': Mc}, al * flick))
    out.append(_glow(a, 3.0, (255, 255, 240), 0.95))
    if k > 0.6:
        s = _clamp((k - 0.6) / 0.4)
        d = _unit(b - a)
        sp = b + (_unit(_v(cam) - b) if cam is not None else -d) * 1.2
        pop = 1.0 + 0.25 * (1 - s)
        out.append(_bb(sp, radius * 1.6 * pop, radius * 1.6 * pop, _spot_img(), 'hx_spot', alpha=0.5 * spot * s * flick))
        out.append(_glow(sp, radius * 2.6, (255, 255, 235), 0.3 * spot * s))
        if floor is not None and d[1] < -0.05:
            u = (floor - b[1]) / d[1]
            fp = b + d * max(0.0, u)
            stretch = 1.0 / max(0.3, abs(d[1]))
            out.append(_add(_floor_disc(fp, radius * 1.1, (255, 255, 240), rz=radius * 1.1 * min(stretch, 2.5),
                                        yaw=math.degrees(math.atan2(d[0], d[2]))), 0.35 * s))
    return out


# ================================================================= S04-S05 car
def _car_wheels(M, xs, zs, r, k_spin, hub=(170, 176, 186)):
    out = []
    ang = math.degrees(k_spin / r)
    for x in xs:
        for sz in (-1, 1):
            W = M @ trans(x, r, sz * zs) @ rot_x(90)
            out.append(_cyl(W, r, 0.32, RUBBER, seg=10))
            out.append(_cyl(M @ trans(x, r, sz * (zs + 0.03)) @ rot_x(90), r + 0.12, 0.02, (22, 22, 26), seg=10,
                            cast=False))
            H = M @ trans(x, r, sz * (zs + 0.17)) @ rot_z(-ang)
            out.append(_cyl(H @ rot_x(90), r * 0.55, 0.03, hub, seg=8))
            out.append(_box(H, (r * 1.0, 0.07, 0.02), INK, bevel=False, cast=False))
    return out


CAR = 2.2            # base scale of hatchback / cruiser geometry (toy proportions vs a 5.3-tall person)
SEAT = (-0.3, 0.75, -0.42)       # hatchback driver hip point (local, before CAR)


def hatchback_seat(pos=(0, 0, 0), yaw=0.0, scale=1.0):
    """World hip point of the driver seat. Milo: T.drive({'pos': (x, 0, z), 'yaw': yaw + 90}, seat_y=y)."""
    return _pt(trans(*_v(pos)) @ rot_y(yaw) @ scale_m(scale * CAR), *SEAT)


def steering_wheel(m, scale=1.0):
    """Dark steering wheel on a frame (e.g. T.wheel_frame(style, pose)): rim in the local XY plane."""
    M = _v(m) @ scale_m(scale)
    return [_cyl(M @ rot_x(90), 0.55, 0.1, INK, seg=10), _cyl(M @ rot_x(90), 0.16, 0.14, (70, 70, 80), seg=6),
            _box(M, (1.0, 0.1, 0.06), INK, bevel=False)]


def hatchback(pos=(0, 0, 0), yaw=0.0, t=0.0, scale=1.0, k_spin=0.0, dirt=0.0, sparkle=0.0, door=0.0, seed=0,
              bounce=0.0, wheel=True):
    """Beat-up silver hatchback, 10.6 long x 4.4 wide x 5.1 tall (nose +X, driver side -Z). Hollow cabin (roof,
    pillars, see-through glass, dark interior, seats, wheel) so a driver at hatchback_seat reads chest-up. Dents
    (dark facets), grey primer patches, rust spot, crooked bumper, NO badge. k_spin = distance rolled (world);
    dirt 0..1 = grime tint + brown splotches; sparkle 0..1 = clean white shine + glints + sparkle_particles;
    door 0..1 swings the driver door open; bounce adds a suspension jiggle with t; wheel=False hides the
    built-in steering wheel (then draw steering_wheel(T.wheel_frame(...)))."""
    sc = scale * CAR
    jig = bounce * 0.05 * math.sin(t * 22)
    M = trans(*_v(pos)) @ rot_y(yaw) @ scale_m(sc)
    Bd = M @ trans(0, jig, 0) @ rot_z(bounce * 1.5 * math.sin(t * 17))
    body_c = _mix(SILVER, DIRT, 0.5 * dirt)
    body_c = _mix(body_c, (240, 246, 255), 0.65 * sparkle)
    em = 0.3 * sparkle
    prof = [(-2.35, 0.35), (2.25, 0.35), (2.4, 0.6), (2.35, 0.95), (1.0, 1.2), (-2.2, 1.22), (-2.4, 0.9)]
    out = [T._mesh(_extrude('hatch', prof, 2.0), Bd, body_c, emit=em)]
    out.append(_box(Bd @ trans(-0.6, 1.23, 0), (3.1, 0.02, 1.76), (54, 54, 64), bevel=False))
    A, Bp, Cp, D = (0.95, 1.2), (0.0, 2.3), (-1.7, 2.3), (-2.15, 1.22)
    gl = dict(alpha=0.22, cast=False, emit=0.2)
    out.append(_box(Bd @ trans(-0.85, 2.33, 0), (1.95, 0.1, 1.84), body_c, emit=em))
    for sz in (-1, 1):
        z = sz * 0.88
        out.append(_bar(Bd, (A[0], A[1], z), (Bp[0], Bp[1], z), 0.06, body_c, n=4, emit=em))
        out.append(_bar(Bd, (Cp[0], Cp[1], z), (D[0], D[1], z), 0.09, body_c, n=4, emit=em))
        out.append(_bar(Bd, (-0.95, 1.2, z), (-0.95, 2.3, z), 0.06, body_c, n=4, emit=em))
        rear = _extrude('hatch_rw3', [(-0.95, 1.22), (-0.95, 2.27), (-1.67, 2.27), (-2.1, 1.24)], 0.02)
        out.append(T._mesh(rear, Bd @ trans(0, 0, z), CARGLASS, **gl))
        if sz > 0:
            front = _extrude('hatch_fw3', [(0.9, 1.22), (0.03, 2.27), (-0.93, 2.27), (-0.93, 1.22)], 0.02)
            out.append(T._mesh(front, Bd @ trans(0, 0, z), CARGLASS, **gl))
    for (p, q), al in (((A, Bp), 0.2), ((D, Cp), 0.4)):
        ang, L = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])), math.hypot(q[0] - p[0], q[1] - p[1])
        out.append(_box(Bd @ trans((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0) @ rot_z(ang), (L, 0.02, 1.72), CARGLASS,
                        bevel=False, alpha=al, cast=False, emit=0.15))
    for sz in (-1, 1):
        out.append(_box(Bd @ trans(-0.8, 1.6, sz * 0.45) @ rot_z(-12), (0.16, 0.8, 0.62), (70, 70, 84)))
    out.append(_box(Bd @ trans(-1.9, 1.5, 0), (0.18, 0.6, 1.6), (70, 70, 84)))
    if wheel:
        out += steering_wheel(Bd @ trans(0.45, 1.6, -0.42) @ rot_y(90) @ rot_x(-30), scale=0.45)
    hd = -72 * _clamp(door)
    Dm = Bd @ trans(0.95, 0, -1.0) @ rot_y(hd)
    out.append(_box(Dm @ trans(-0.95, 0.8, -0.03), (1.9, 0.78, 0.07), body_c, emit=em))
    out.append(_box(Dm @ trans(-1.65, 0.98, -0.08), (0.22, 0.05, 0.05), INK))
    dwin = _extrude('hatch_dw3', [(-0.05, 1.22), (-0.92, 2.27), (-1.88, 2.27), (-1.88, 1.22)], 0.02)
    out.append(T._mesh(dwin, Dm @ trans(0, 0, 0.1), CARGLASS, **gl))
    out.append(_bar(Dm, (-1.9, 1.2, 0.1), (-1.9, 2.27, 0.1), 0.05, body_c, n=4))
    if door > 0.02:
        out.append(_box(Bd @ trans(0.0, 0.8, -1.012), (1.88, 0.72, 0.01), (60, 60, 70), bevel=False, cast=False))
    out.append(_gem(Bd @ trans(-1.6, 0.75, -1.0) @ scale_m(0.4, 0.22, 0.05), 1.0, SILVER_D))
    out.append(_gem(Bd @ trans(1.7, 0.8, 1.0) @ scale_m(0.3, 0.18, 0.05), 1.0, SILVER_D))
    out.append(_gem(Bd @ trans(-2.3, 0.85, 0.5) @ scale_m(0.05, 0.16, 0.28), 1.0, SILVER_D))
    out.append(_box(Bd @ trans(1.75, 1.08, -0.55) @ rot_z(-10), (0.8, 0.012, 0.7), PRIMER, bevel=False))
    out.append(_box(Bd @ trans(1.85, 0.72, -1.005), (0.75, 0.45, 0.012), PRIMER, bevel=False))
    out.append(_box(Bd @ trans(1.6, 0.7, 1.005), (0.6, 0.35, 0.012), PRIMER, bevel=False))
    out.append(_box(Bd @ trans(-1.9, 0.55, 1.005), (0.22, 0.16, 0.012), RUST, bevel=False))
    out.append(_box(Bd @ trans(2.42, 0.45, 0) @ rot_z(4) @ rot_y(3), (0.16, 0.22, 2.04), (70, 72, 80)))
    out.append(_box(Bd @ trans(-2.42, 0.48, 0), (0.14, 0.2, 2.02), (70, 72, 80)))
    out.append(_box(Bd @ trans(2.4, 0.78, 0), (0.04, 0.16, 0.8), INK, bevel=False))
    for sz in (-1, 1):
        out.append(_box(Bd @ trans(2.38, 0.85, sz * 0.72), (0.06, 0.16, 0.36), (255, 250, 210), emit=0.7))
        out.append(_box(Bd @ trans(-2.38, 1.0, sz * 0.78), (0.06, 0.26, 0.26), (230, 30, 30), emit=0.5))
    if dirt > 0:
        r = _rng(seed, 21)
        for i in range(12):
            sz = 1 if i % 2 else -1
            out.append(_box(Bd @ trans(r.uniform(-2.1, 2.1), r.uniform(0.42, 1.0), sz * 1.008) @ rot_z(r.uniform(0, 90)),
                            (r.uniform(0.25, 0.6), r.uniform(0.15, 0.35), 0.01), (96, 74, 46), bevel=False,
                            alpha=float(0.9 * dirt), cast=False))
        for i in range(4):
            out.append(_box(Bd @ trans(r.uniform(1.2, 2.2), 1.1, r.uniform(-0.7, 0.7)) @ rot_z(-10) @ rot_y(r.uniform(0, 90))
                            @ trans(0, 0.03, 0), (0.4, 0.01, 0.3), (96, 74, 46), bevel=False, alpha=float(0.8 * dirt), cast=False))
    out += _car_wheels(Bd, (1.5, -1.5), 0.9, 0.45, k_spin / sc)
    if sparkle > 0:
        for gx, gy, gz in ((0.5, 1.7, 0.87), (-1.2, 1.8, 0.89)):
            out.append(_box(Bd @ trans(gx, gy, gz) @ rot_z(-40), (0.1, 0.8, 0.01), (255, 255, 255), unlit=True,
                            alpha=0.7 * sparkle, cast=False, bevel=False))
        out += sparkle_particles(t, _pt(Bd, 0, 1.5, 0), n=int(5 + 11 * sparkle), area=(5.2 * sc, 1.8 * sc, 2.6 * sc),
                                 size=0.75 * sc * sparkle, seed=seed)
    return out


def sparkle_particles(t, origin, n=10, area=(3.0, 1.5, 2.0), size=0.5, seed=0, rate=1.6, alpha=1.0):
    """Looping white/cyan 4-point twinkles popping inside a box (area = full extents) around origin, drifting up."""
    o = _v(origin)
    out = []
    for i in range(n):
        r = _rng(seed, 41, i)
        cyc = t * rate + r.random()
        u = cyc % 1.0
        rr = _rng(seed, 42, i, int(math.floor(cyc)))
        q = o + np.array([rr.uniform(-.5, .5) * area[0], rr.uniform(-.5, .5) * area[1] + 0.4 * u, rr.uniform(-.5, .5) * area[2]])
        s = size * math.sin(u * math.pi) * rr.uniform(0.6, 1.2)
        if s > 0.02:
            out.append(_bb(q, s, s, _twinkle_img(), 'hx_twinkle', alpha=alpha, roll=u * 90))
    return out


def _foam_puff(q, r, col, alpha=1.0):
    """Bubbly foam clump: 3 overlapping low-poly spheres."""
    out = []
    for dx, dy, dz, rr in ((0, 0, 0, 1.0), (0.7, -0.2, 0.2, 0.7), (-0.6, -0.25, -0.1, 0.65)):
        it = {'kind': 'sphere', 'radius': float(r * rr), 'color': col, 'emit': 0.35, 'cast': False,
              'm': trans(q[0] + dx * r, q[1] + dy * r, q[2] + dz * r)}
        if alpha < 0.99:
            it['alpha'] = float(alpha)
        out.append(it)
    return out


def car_wash_brushes(pos=(0, 0, 0), yaw=0.0, t=0.0, width=10.0, height=7.0, spin=1.0, frame=True):
    """Car wash gantry for the CAR-scaled cars: two fat vertical spinning blue bristle rollers at x = +-width/2
    (local) and one horizontal roller across the top (y ~ height). spin = rev/s multiplier. The car drives
    through along local Z. frame adds grey steel posts + beam."""
    M = trans(*_v(pos)) @ rot_y(yaw)
    ang = t * spin * 360.0 * 1.5
    out = []

    def roller(R, L, a):
        o = [_cyl(R, 0.7, L, BRUSH, seg=10)]
        ns = 4
        for j in range(ns):
            y = -L / 2 + (j + 0.5) * L / ns
            for i in range(10):
                F = R @ trans(0, y, 0) @ rot_y(a + i * 36 + j * 18) @ trans(0.95, 0, 0) @ rot_z(8)
                o.append(_box(F, (0.75, L / ns * 0.92, 0.2), BRUSH_L if (i + j) % 2 else (70, 140, 255), bevel=False))
        return o
    for sx in (-1, 1):
        out += roller(M @ trans(sx * width / 2, height * 0.47, 0), height * 0.88, sx * ang)
    out += roller(M @ trans(0, height + 0.3, 0) @ rot_z(90), width - 2.6, ang)
    if frame:
        for sx in (-1, 1):
            out.append(_box(M @ trans(sx * (width / 2 + 1.6), (height + 2.0) / 2, 0), (0.5, height + 2.0, 0.5), STEEL_D))
        out.append(_box(M @ trans(0, height + 1.75, 0), (width + 3.7, 0.5, 0.6), STEEL_D))
    return out


def foam_jets(pos=(0, 0, 0), yaw=0.0, t=0.0, width=10.0, height=5.5, k=1.0, seed=0, z=1.8):
    """Pastel foam spraying from two side nozzle bars (at x = +-width/2, local z) inward + foam heaps on the
    floor. Loops with t; k 0..1 = amount."""
    M = trans(*_v(pos)) @ rot_y(yaw)
    out = []
    cols = (FOAM, (255, 205, 235), (205, 232, 255))
    for sx in (-1, 1):
        out.append(_box(M @ trans(sx * width / 2, height / 2 + 0.3, z), (0.25, height, 0.25), (60, 140, 230)))
        for i in range(int(12 * k)):
            r = _rng(seed, 51, i, sx)
            u = (t * 1.3 + r.random()) % 1.0
            y0 = r.uniform(1.0, height)
            x = sx * (width / 2 - 0.3 - u * width * 0.35)
            q = _pt(M, x, y0 - 3.0 * u * u, z + r.uniform(-0.5, 0.5))
            out += _foam_puff(q, 0.25 + 0.3 * u, cols[i % 3], alpha=1.0 if u < 0.75 else (1 - u) / 0.25)
    for i in range(int(7 * k)):
        r = _rng(seed, 52, i)
        q = _pt(M, r.uniform(-width / 2, width / 2), 0.0, r.uniform(-3, 4))
        out += _foam_puff((q[0], 0.2, q[2]), r.uniform(0.4, 0.7), cols[i % 3])
    return out


def car_foam(pos=(0, 0, 0), yaw=0.0, k=1.0, scale=1.0, seed=0):
    """Foam heaped on a hatchback at (pos, yaw, scale): k 0..1 grows bubbly clumps over roof, hood and sides."""
    if k <= 0:
        return []
    sc = scale * CAR
    M = trans(*_v(pos)) @ rot_y(yaw) @ scale_m(sc)
    out = []
    cols = (FOAM, (255, 210, 240), (210, 235, 255))
    for i in range(12):
        r = _rng(seed, 61, i)
        x = r.uniform(-2.1, 2.0)
        y = 2.4 if -1.7 < x < 0.0 else (1.3 if x > 0.0 else 1.35)
        q = _pt(M, x, y, r.uniform(-0.8, 0.8))
        out += _foam_puff(q, 0.42 * k * sc * r.uniform(0.7, 1.1), cols[i % 3])
    return out


# ================================================================= S05 cruiser
def cruiser(pos=(0, 0, 0), yaw=0.0, t=0.0, lights=1.0, scale=1.0, k_spin=0.0, phase=0.0, headlights=True):
    """Generic police cruiser 12.3 long x 4.6 wide x ~4.7 tall to the light bar (nose +X): black body, white
    doors + plain blue stripe, dark glass cabin, push bar, props_ch.light_bar on the roof strobing with
    police_lights(t+phase) when lights > 0 (lights scales the glow). ~40 items, 8 at once is fine. No text."""
    sc = scale * CAR
    M = trans(*_v(pos)) @ rot_y(yaw) @ scale_m(sc)
    prof = [(-2.7, 0.38), (2.6, 0.38), (2.75, 0.65), (2.7, 1.05), (1.1, 1.22), (-1.6, 1.25), (-2.7, 1.12), (-2.8, 0.7)]
    cab = [(1.05, 1.2), (0.2, 1.95), (-1.25, 1.95), (-1.9, 1.24)]
    out = [T._mesh(_extrude('cruiser', prof, 2.1), M, COP_BLK),
           T._mesh(_extrude('cruiser_cab', cab, 1.86), M, (44, 58, 84), emit=0.1),
           _box(M @ trans(-0.52, 1.98, 0), (1.5, 0.08, 1.9), COP_WHT)]
    for sz in (-1, 1):
        out.append(_box(M @ trans(-0.25, 0.85, sz * 1.055), (2.6, 0.66, 0.02), COP_WHT, bevel=False))
        out.append(_box(M @ trans(-0.25, 0.68, sz * 1.068), (2.6, 0.08, 0.01), (40, 90, 230), bevel=False, emit=0.2))
        out.append(_box(M @ trans(-0.4, 1.58, sz * 0.94), (0.08, 0.7, 0.02), COP_BLK, bevel=False))
        out.append(_box(M @ trans(2.72, 0.88, sz * 0.72), (0.06, 0.16, 0.38), (255, 250, 220),
                        emit=0.9 if headlights else 0.2))
        out.append(_box(M @ trans(-2.78, 1.0, sz * 0.8), (0.06, 0.2, 0.3), (230, 30, 30), emit=0.5))
    out.append(_box(M @ trans(2.95, 0.7, 0), (0.1, 0.55, 1.5), (20, 20, 24)))
    out.append(_box(M @ trans(2.85, 0.92, 0), (0.25, 0.08, 1.5), (20, 20, 24)))
    out += _car_wheels(M, (1.65, -1.65), 0.95, 0.46, k_spin / sc, hub=(200, 204, 212))
    if lights > 0:
        out += C.light_bar(pos=_pt(M, -0.5, 2.0, 0), yaw=yaw + 90, t=t + phase, scale=0.95 * sc, glow=lights)
    else:
        out.append(_box(M @ trans(-0.5, 2.1, 0), (0.5, 0.16, 1.9), INK))
    if headlights and lights > 0:
        for sz in (-1, 1):
            out.append(_glow(_pt(M, 2.85, 0.88, sz * 0.72), 1.4 * sc, (255, 250, 220), 0.6))
    return out


# ================================================================= S06 taser / candy
def taser(hand_frame=None, pos=None, rot=(0, 0, 0), scale=1.0, m=None):
    """Chunky yellow/black stun gun, grip in the fist, barrel +Z. taser_muzzle(M) = cartridge front."""
    M = _v(hand_frame) @ scale_m(scale) if hand_frame is not None else _M(pos, rot, scale, m)
    return [_box(M @ trans(0, 0.2, 0.2), (0.16, 0.2, 0.62), YELLOW),
            _box(M @ trans(0, 0.2, 0.53), (0.18, 0.22, 0.08), INK),
            _box(M @ rot_x(14) @ trans(0, -0.05, -0.02), (0.14, 0.36, 0.18), INK)]


def taser_muzzle(M, scale=1.0):
    return _pt(_v(M) @ scale_m(scale), 0, 0.2, 0.58)


def _bolt(a, b, t_q, seed, n=5, jit=0.18, w=0.05, color=ZAP):
    a, b = _v(a), _v(b)
    r = _rng(seed, t_q)
    d = b - a
    side = _unit(np.cross(d, [0.3, 1, 0.2]))
    side2 = _unit(np.cross(d, side))
    pts = [a]
    for i in range(1, n):
        pts.append(a + d * i / n + side * r.uniform(-jit, jit) + side2 * r.uniform(-jit, jit))
    pts.append(b)
    out = []
    for p, q in zip(pts[:-1], pts[1:]):
        F, L = _seg_frame(p, q)
        out.append(_add(_box(F @ trans(0, L / 2, 0), (w, L, w), color, bevel=False), 1.0))
        out.append(_add(_box(F @ trans(0, L / 2, 0), (w * 0.4, L, w * 0.4), (255, 255, 255), bevel=False), 1.0))
    return out


def taser_wires(p0, p1, t, seed=0, spread=0.45, fly=0.08):
    """Two yellow taser wires from p0 (taser_muzzle) to two probes around p1 (spread apart, perpendicular),
    shooting out over `fly` s, slight sag + jitter, then blue-white crackle bolts and sparks at the probes and
    pulses running down the wires (15 Hz flicker). t = s since the shot."""
    if t < 0:
        return []
    a, b = _v(p0), _v(p1)
    d = b - a
    side = _unit(np.cross(d, [0, 1, 0]))
    k = _clamp(t / fly)
    tq = int(t * 15)
    out = []
    for j, sgn in enumerate((-1, 1)):
        e = b + side * sgn * spread / 2 + np.array([0, sgn * 0.12, 0])
        pts = []
        N = 8
        for i in range(N + 1):
            u = i / N * k
            q = a + (e - a) * u
            q = q + np.array([0, -0.25 * np.linalg.norm(e - a) * 0.15 * math.sin(math.pi * u), 0])
            q = q + side * 0.03 * math.sin(t * 60 + i * 2 + j) * (1 if 0 < i < N else 0)
            pts.append(q)
        for p, q in zip(pts[:-1], pts[1:]):
            F, L = _seg_frame(p, q)
            out.append(_box(F @ trans(0, L / 2, 0), (0.035, L, 0.035), YELLOW, bevel=False, unlit=True, emit=0.6,
                            cast=False))
        if k >= 1:
            out.append(_gem(trans(*e), 0.06, (60, 60, 70)))
            out += zap_arcs(e, t, size=0.55, n=3, seed=seed + j)
            u = (t * 4 + j * 0.5) % 1.0
            out.append(_glow(a + (e - a) * u, 0.5, ZAP, 0.8))
    return out


def zap_arcs(center, t, size=1.0, n=4, seed=0, hz=15.0):
    """Flickering blue-white zigzag lightning bolts radiating from/around center + a blue glow (electrocution).
    Use around the tased body too (size ~2, n 5-6)."""
    c = _v(center)
    tq = int(t * hz)
    r = _rng(seed, 77, tq)
    out = [_glow(c, 1.5 * size, (110, 180, 255), 0.45 + 0.3 * r.random())]
    for i in range(n):
        a = r.uniform(0, 2 * math.pi)
        el = r.uniform(-0.6, 1.0)
        dv = np.array([math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el)])
        out += _bolt(c + dv * 0.25 * size, c + dv * size * r.uniform(0.6, 1.0), tq, seed * 31 + i, n=6,
                     jit=0.12 * size, w=0.035 * math.sqrt(max(0.3, size)))
    return out


def candy_bar(pos=None, rot=(0, 0, 0), scale=1.0, m=None, melt=1.0, bite=0.0, t=0.0):
    """Melted chocolate bar 0.95 long: plain brown wrapper (tan stripe, torn zigzag edge, NO text) from the
    origin (grip) up local +Y to 0.45, then chocolate segments that droop toward WORLD-down by melt 0..1 with a
    hanging drip. bite 0..1 shortens the exposed part. Hand: m = T.hand_upright(...) (tilt it)."""
    M = _M(pos, rot, scale, m)
    out = [_box(M @ trans(0, 0.2, 0), (0.3, 0.5, 0.13), WRAP),
           _box(M @ trans(0, 0.25, 0), (0.305, 0.1, 0.135), WRAP_L, bevel=False),
           _box(M @ trans(0, -0.07, 0), (0.24, 0.06, 0.1), _mix(WRAP, INK, 0.25))]
    for i in range(5):
        out.append(_box(M @ trans(-0.12 + i * 0.06, 0.46, 0) @ rot_z(45), (0.06, 0.06, 0.14), WRAP, bevel=False))
    Rl = np.linalg.inv(M[:3, :3] / _sc(M))
    down = Rl @ np.array([0, -1.0, 0])
    nseg = max(1, int(round(5 * (1 - 0.8 * bite))))
    p = np.array([0, 0.42, 0.0])
    dirv = np.array([0, 1.0, 0])
    L = 0.11
    for i in range(nseg):
        dirv = _unit(dirv + down * 0.45 * melt * (i + 1) / 5)
        q = p + dirv * L
        F, _ = _seg_frame(p, q)
        Fl = np.eye(4)
        Fl[:3, :3] = F[:3, :3]
        Fl[:3, 3] = (p + q) / 2
        out.append(_box(M @ Fl, (0.27 - 0.015 * i, L * 1.3, 0.12 - 0.01 * (i % 2)), CHOC if i % 2 else (92, 52, 30),
                        bevel=False))
        p = q
    if melt > 0.2:
        dl = 0.08 + 0.12 * melt * (0.8 + 0.2 * math.sin(t * 5))
        out.append(_gem(M @ trans(*(p + down * dl)), (0.05, dl, 0.05), CHOC))
    return out


# ================================================================= S07 jail
def cell_door_k(t, dur=0.16):
    """Slam progress for cell_door from t = s since the slam started: accelerating slide to 1 at dur, then a
    small rattle rebound (k slightly < 1) over 0.3 s."""
    if t <= 0:
        return 0.0
    if t < dur:
        return (t / dur) ** 2
    u = t - dur
    return 1.0 - 0.03 * math.exp(-u * 12) * abs(math.sin(u * 40))


def cell_door(pos=(0, 0, 0), yaw=0.0, k_close=1.0, scale=1.0, w=3.6, h=6.4, t=0.0, wall=True):
    """Grey barred jail door w x h sliding along local X: k 0 = open (slid to -X behind the wall), 1 = shut on
    pos (door centre). Frame posts + top track, 8 round bars, 2 crossbars, lock box. Rattles briefly after a slam
    (pass the same t). wall adds grey cinder-block walls either side. Front (cell outside) = +Z."""
    M = trans(*_v(pos)) @ rot_y(yaw) @ scale_m(scale)
    x = -(1 - _clamp(k_close)) * w * 0.98
    rat = 0.02 * math.sin(t * 70) * math.exp(-max(0.0, t - 0.16) * 10) if k_close > 0.95 else 0.0
    D = M @ trans(x + rat, 0, 0)
    out = [_box(M @ trans(w / 2 + 0.15, h / 2, 0), (0.3, h, 0.4), BARS_D),
           _box(M @ trans(-w / 2 - 0.15, h / 2, 0), (0.3, h, 0.4), BARS_D),
           _box(M @ trans(-w / 2, h + 0.2, 0), (2 * w + 0.6, 0.4, 0.5), BARS_D)]
    out += [_box(D @ trans(0, h - 0.12, 0), (w, 0.18, 0.18), BARS),
            _box(D @ trans(0, 0.12, 0), (w, 0.18, 0.18), BARS),
            _box(D @ trans(0, h * 0.38, 0), (w, 0.14, 0.12), BARS),
            _box(D @ trans(0, h * 0.72, 0), (w, 0.14, 0.12), BARS),
            _box(D @ trans(-w / 2 + 0.07, h / 2, 0), (0.14, h, 0.16), BARS),
            _box(D @ trans(w / 2 - 0.07, h / 2, 0), (0.14, h, 0.16), BARS),
            _box(D @ trans(w / 2 - 0.4, h * 0.45, 0.02), (0.5, 0.6, 0.24), BARS_D),
            _box(D @ trans(w / 2 - 0.4, h * 0.45, 0.145), (0.06, 0.16, 0.01), INK, bevel=False)]
    for i in range(8):
        bx = -w / 2 + (i + 0.5) * w / 8
        out.append(_cyl(D @ trans(bx, h / 2, 0), 0.055, h, BARS, seg=6))
    if wall:
        for sx in (-1, 1):
            out.append(_box(M @ trans(sx * (w / 2 + 0.3 + 2.0), h / 2 + 0.2, -0.2), (4.0, h + 0.4, 0.5), (168, 170, 176)))
    return out


def clang_fx(pos, t, size=1.0, seed=0):
    """Metal CLANG: white-yellow impact star + orange sparks flying (0.5 s). pos = latch point."""
    if t < 0 or t > 0.6:
        return []
    out = impact_star(pos, t, size=size, color=(255, 255, 255))
    p = _v(pos)
    for i in range(10):
        r = _rng(seed, 88, i)
        v = np.array([r.uniform(-4, 4), r.uniform(1, 5), r.uniform(0.5, 4)]) * size
        q = p + v * t + np.array([0, -12 * t * t, 0])
        out.append(_glow(q, 0.35 * size, (255, 200, 80), 1 - t / 0.6))
    return out


BUNK_TOP = 1.75      # metal_bunk mattress top above pos


def metal_bunk(pos=(0, 0, 0), yaw=0.0, scale=1.0):
    """Steel wall bunk 5.6 long (local X) x 2.0 deep: plate on two wall brackets + chains, thin grey-white
    mattress (top at BUNK_TOP) and a flat pillow at +X. Wall side = -Z."""
    M = trans(*_v(pos)) @ rot_y(yaw) @ scale_m(scale)
    out = [_box(M @ trans(0, 1.4, 0), (5.6, 0.12, 2.0), STEEL),
           _box(M @ trans(0, 1.3, 0.97), (5.6, 0.25, 0.06), STEEL_D),
           _box(M @ trans(0, 1.57, 0), (5.3, 0.22, 1.8), (214, 214, 206)),
           _box(M @ trans(2.1, 1.76, 0), (0.9, 0.18, 1.3), (240, 240, 236))]
    for sx in (-1, 1):
        out.append(_box(M @ trans(sx * 2.3, 0.9, -0.85) @ rot_x(-45), (0.12, 1.3, 0.12), STEEL_D))
        out.append(_bar(M, (sx * 2.6, 1.45, 0.9), (sx * 2.6, 4.0, -1.0), 0.035, STEEL_D, n=4))
    return out


# ================================================================= HUD (2D overlays)
HUD_KINDS = ('hud_wanted', 'hud_hp')


def wanted_stars(n_on, n_total=5, t=0.0, blink=True, new_t=None, xy=(930, 230), size=64, gap=2):
    """Overlay dict: generic WANTED stars, right-aligned (xy = right edge x, centre y in 1080x1920 ref px;
    5 stars span x ~602-930, ~76 px tall). Stars 0..n_on-1 lit (left to right), the rest dark slots. new_t = s since the
    newest star (index n_on-1) was lit: < 0 -> still dark; 0..0.25 pop + white flash ring; then it blinks
    white/yellow until 1.2 s. blink=True: all lit stars flash yellow<->white at 2 Hz (wanted / searching).
    t = shot time (drives blink). Append to the frame's 'overlay' list."""
    return {'kind': 'fx', 'name': 'hud_wanted', 't': float(t), 'n_on': int(n_on), 'n_total': int(n_total),
            'blink': bool(blink), 'new_t': new_t, 'xy': tuple(xy), 'size': size, 'gap': gap}


def hp_bar(level, t=0.0, xy=None, world=None, cam=None, w=340, drop_t=None, label='HP', dy=-80):
    """Overlay dict: generic red HP bar w x 46 ref px with a dark frame and a plain "HP" tag on its left.
    Position: xy (bar centre, ref px) OR world point + cam (projected, then shifted dy px). level 0..1 fill;
    level <= 0.25 flashes the frame red (3 Hz), 0 = FLAT EMPTY dark trough with a pulsing red outline.
    drop_t = s since a last 1-pixel sliver of health dropped: it shows 0..0.15 s, then falls out and fades."""
    if xy is None:
        if world is not None and cam is not None:
            from engine import project
            x, y, d = project(cam, tuple(_v(world)), 1080, 1920)
            xy = (x, y + dy) if d > 0 else (-999, -999)
        else:
            xy = (540, 900)
    return {'kind': 'fx', 'name': 'hud_hp', 't': float(t), 'level': float(level), 'xy': tuple(xy), 'w': w,
            'drop_t': drop_t, 'label': label}


def _star_sprite(px, state):
    """state: 'on' | 'off' | 'white'."""
    def dr(d, s):
        c = px * s / 2
        R = px * s * 0.46
        if state == 'off':
            d.polygon(_star_poly(c, c, R * 1.12, R * 1.12 * 0.52), fill=(20, 20, 26, 230))
            d.polygon(_star_poly(c, c, R * 0.92, R * 0.92 * 0.5), fill=(70, 70, 84, 200))
        elif state == 'white':
            _facet_star(d, c, c, R, s, light=(255, 255, 255), dark=(255, 246, 190))
        else:
            _facet_star(d, c, c, R, s)
    return _ss(('hudstar', px, state), (px, px), dr, s=3)


def _paste(img, spr, cx, cy, sc=1.0, alpha=1.0):
    if sc != 1.0:
        spr = spr.resize((max(1, int(spr.width * sc)), max(1, int(spr.height * sc))), Image.LANCZOS)
    if alpha < 1.0:
        a = spr.getchannel('A').point(lambda v: int(v * alpha))
        spr = spr.copy()
        spr.putalpha(a)
    img.paste(spr, (int(round(cx - spr.width / 2)), int(round(cy - spr.height / 2))), spr)


def _fx_wanted(o, k, img):
    img = img.convert('RGBA') if img.mode != 'RGBA' else img
    t = float(o.get('t', 0.0))
    n_on, n = int(o.get('n_on', 0)), int(o.get('n_total', 5))
    size, gap = o.get('size', 64), o.get('gap', 2)
    xr, yc = o.get('xy', (930, 230))
    new_t = o.get('new_t')
    px = max(8, int(round(size * 1.25 * k)))
    pitch = (size + gap) * k
    for i in range(n):
        cx = xr * k - (n - 1 - i) * pitch - size * k / 2
        cy = yc * k
        lit = i < n_on
        sc, state = 1.0, 'on' if lit else 'off'
        if lit and new_t is not None and i == n_on - 1:
            if new_t < 0:
                state = 'off'
            elif new_t < 0.25:
                sc = _back(new_t / 0.25, 3.0) * 1.0 + 0.0001
                state = 'white' if new_t < 0.08 else 'on'
                u = new_t / 0.25
                d = ImageDraw.Draw(img)
                rr = size * k * (0.4 + 0.9 * u)
                d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(255, 255, 255, int(255 * (1 - u))),
                          width=max(1, int(6 * k * (1 - u) + 1)))
            elif new_t < 1.2:
                state = 'white' if int(new_t * 8) % 2 == 0 else 'on'
        if lit and state == 'on' and o.get('blink', True) and int(t * 4) % 2 == 1:
            state = 'white'
        _paste(img, _star_sprite(px, 'off'), cx, cy)
        if state != 'off':
            _paste(img, _star_sprite(px, state), cx, cy, sc=max(0.05, sc))
    return img.convert('RGB')


def _fx_hp(o, k, img):
    img = img.convert('RGBA') if img.mode != 'RGBA' else img
    t = float(o.get('t', 0.0))
    lv = _clamp(float(o.get('level', 0.0)))
    cx, cy = o.get('xy', (540, 900))
    W, H = o.get('w', 340) * k, 52 * k
    lab = 80 * k
    x0, y0 = cx * k - W / 2, cy * k - H / 2
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    low = lv <= 0.25
    fl = (int(t * 6) % 2 == 0) if low else False
    rim = (255, 60, 60, 255) if fl else (255, 255, 255, 255)
    sh = 5 * k
    d.rounded_rectangle((x0 - lab + sh, y0 + sh, x0 + W + sh, y0 + H + sh), radius=10 * k, fill=(0, 0, 0, 110))
    d.rounded_rectangle((x0 - lab, y0, x0 + W, y0 + H), radius=10 * k, fill=INK + (255,))
    d.rounded_rectangle((x0 - lab + 3 * k, y0 + 3 * k, x0 + W - 3 * k, y0 + H - 3 * k), radius=8 * k, outline=rim,
                        width=max(1, int(3 * k)))
    d.text((x0 - lab / 2 + 2 * k, y0 + H / 2), o.get('label', 'HP'), font=_font(34 * k), fill=(255, 255, 255, 255),
           anchor='mm')
    ix0, iy0, ix1, iy1 = x0 + 8 * k, y0 + 9 * k, x0 + W - 9 * k, y0 + H - 9 * k
    d.rectangle((ix0, iy0, ix1, iy1), fill=(58, 16, 22, 255))
    fw = (ix1 - ix0) * lv
    if fw > 0.5:
        d.rectangle((ix0, iy0, ix0 + fw, iy1), fill=(230, 32, 40, 255))
        d.rectangle((ix0, iy0, ix0 + fw, iy0 + (iy1 - iy0) * 0.35), fill=(255, 110, 110, 255))
    dt = o.get('drop_t')
    if dt is not None and dt >= 0:
        sw = max(2, int(4 * k))
        if dt < 0.15:
            d.rectangle((ix0, iy0, ix0 + sw, iy1), fill=(255, 40, 50, 255))
        elif dt < 0.9:
            u = (dt - 0.15) / 0.75
            yy = iy0 + 160 * k * u * u
            d.rectangle((ix0, yy, ix0 + sw, yy + (iy1 - iy0)), fill=(255, 40, 50, int(255 * (1 - u))))
    if lv <= 0.0:
        a = int(140 + 115 * (0.5 + 0.5 * math.sin(t * 2 * math.pi * 2.5)))
        d.rounded_rectangle((x0 - 2 * k, y0 - 2 * k, x0 + W + 2 * k, y0 + H + 2 * k), radius=11 * k,
                            outline=(255, 40, 40, a), width=max(1, int(4 * k)))
    img = Image.alpha_composite(img, lay)
    return img.convert('RGB')


def draw_hud(img, overlays):
    """Draw only this module's HUD overlay dicts onto img (for tests / manual use). Normal path: the dicts go in
    the frame's 'overlay' list and overlay.draw_overlays dispatches them (registered below)."""
    k = img.width / 1080.0
    for o in overlays:
        fn = {'hud_wanted': _fx_wanted, 'hud_hp': _fx_hp}.get(o.get('name'))
        if fn:
            img = fn(o, k, img)
    return img


try:                                    # register the HUD with the kit overlay dispatcher (no file edit)
    import overlay as _OV
    _OV._FX.setdefault('hud_wanted', _fx_wanted)
    _OV._FX.setdefault('hud_hp', _fx_hp)
except Exception:                       # pragma: no cover
    pass
