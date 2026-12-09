"""set_tower.py - LEG film S07-S08: the HIGH-RISE.  (a) EXTERIOR: a tall faceted glass tower at NIGHT against a
city skyline, ONE warm lit window (push-in cam).  (b) INTERIOR: a bright minimalist apartment at 4 AM: floor-to-
ceiling windows onto city lights, white walls, a big teal rug, a tall brass STANDING DESK with a laptop (pops in),
a huge readable wall CLOCK at 4:00, plus a white HALLWAY (S07 b1 walk).  Faceted mesh kit from set_court.Kit.

CONTRACT
    tower_items(t=0.0) -> [items]           exterior: tower (4 faceted setback tiers + crown + spire light),
            skyline (3 depth rows of lit-window blocks), ground plaza, moon; one LIT WINDOW at TOWER['lit_window']
            (warm, glowing).  ~150 items.  Twinkling aircraft light on the spire.
    tower_push(k) -> cam                    exterior push-in, k 0..1 (ease it yourself): CAMS['ext_far'] ->
            CAMS['ext_near'] (lit window big in frame, y ~ 520).
    tower_look() -> look dict (deep-blue night, stars, moonlit key).
    apartment_items(t=0.0, desk=1.0, clock=(4, 0), hall=True) -> [items]   interior (~140 items).
            desk = desk_items(k) pop amount (0 = no desk, 1 = landed; values between = springy pop).
            clock = (hour, minute) the hands show (default 4:00).
    desk_items(k) -> [items]   the standing desk alone, popping in: k 0..1 (k<=0 -> []), scale springs with an
            overshoot from its floor centre + a sparkle burst for k < 0.6.  1 = static.
    clock_items(h=4, m=0) -> [items]          the wall clock (already in apartment_items).
    apartment_look(center=None, radius=16) -> look dict (bright interior, cool night spill).
    TOWER (landmarks), CAMS: ext_far, ext_near, int_wide, lunge, rug, hall, hall_side; hall_track(x) -> cam.

LAYOUT  exterior: tower centred (0, 0, 0), 12 x 12 base, ~110 tall; lit window TOWER['lit_window'] on the +Z
    face (y ~ 62).  Skyline x -160..160, z -60..-260 (behind) + low blocks in front-left/right.
    interior (separate place, around origin of APT = (0, 0, 500)): room x -12..12 (+500 offset in z only),
    floor y 0, ceiling 9.  Back wall (APT z -10): x -12..1.5 glass windows onto the city, x 1.5..12 white wall with
    the CLOCK (TOWER['clock'], radius 1.7, y 6.6).  Standing desk TOWER['desk'] (5.0, 0, apt z -8.2) top y 3.3,
    laptop on it.  Lunge spot TOWER['lunge'] (2.6, 0, apt z -5.0) yaw 90 (lunging toward +x / the desk) or 0.
    Rug TOWER['rug'] (-3.0, 0, apt z -1.0), 9 x 6; crying spot TOWER['cry'] (face-down: toon.plank pitch 90,
    center (x, 0.45, z)).  Doorway on the left wall (x -12, z -1) -> HALLWAY along -x: x -40..-12, z -3..3,
    TOWER['hall_path'] = [(-38, 0, z0), (-14, 0, z0)] walking +x toward the apartment.
RECIPES
    S07 b1 hall:  apartment_items(t) + leg walking along hall_path; cam hall_track(x_leg) (3/4 side follow) or
                  CAMS['hall'] (end-on, walking toward the lens).
    S07 b2 ext:   tower_items(t); cam tower_push(ease(k)); look tower_look().
    S07 b3 desk:  apartment_items(t, desk=clamp((t - t_pop) / 0.35)); cam CAMS['int_wide']; apartment_look().
    S08 b1:       apartment_items(t) + leg lunging at TOWER['lunge']; cam CAMS['lunge'] (clock 4:00 top-right).
    S08 b2:       apartment_items(t) + milo face-down on the rug; cam CAMS['rug'] (head ~ TOWER['cry_head']).
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m
import set_court as K
from set_court import Kit, rng, mix, sh, cl, ss, tex, c4, font, text_img, cbox_geo, frus_geo, sprite
import set_launch as SL

I4 = np.eye(4)

# ================================================================ palette
NIGHT_TOP = (10, 14, 48)
NIGHT_HOR = (60, 60, 140)
GLASS_D = (34, 60, 110)
GLASS_M = (52, 92, 150)
GLASS_L = (90, 150, 210)
WARM = (255, 210, 120)
WHITE = (246, 246, 244)
WALL = (244, 242, 238)
WALL_D = (214, 214, 220)
FLOOR = (214, 178, 136)
FLOOR_D = (190, 150, 108)
RUG = (40, 170, 180)
RUG_D = (24, 126, 140)
BRASS = (230, 176, 60)
BRASS_D = (180, 128, 34)
DESKTOP = (250, 248, 240)
INK = (30, 30, 40)

APZ = 500.0                  # interior z offset (separate place in the same world)
ACEIL = 9.0
_C = {}


# ================================================================ textures
def _bldg_img(seed, cols, rows, lit=0.35, base=(40, 46, 80), win=(255, 214, 130), off=(30, 36, 66)):
    def f():
        cw, rh = 24, 28
        W, H = cols * cw, rows * rh
        im = Image.new('RGBA', (W, H), c4(base))
        d = ImageDraw.Draw(im)
        r = rng(41, seed)
        for j in range(rows):
            for i in range(cols):
                x, y = i * cw + 5, j * rh + 6
                on = r.random() < lit
                c = mix(win, (255, 250, 220), r.uniform(0, 0.5)) if on else off
                if on and r.random() < 0.25:
                    c = (150, 210, 255)
                d.rectangle((x, y, x + cw - 10, y + rh - 12), fill=c4(c))
        return im
    return tex(('tbldg', seed, cols, rows, lit, base), f)


def _tower_img(face, cols, rows, lit_cell=None):
    """Glass curtain wall: dark blue-glass cells with bright mullions, a sheen gradient, a few dim lit cells."""
    def f():
        cw, rh = 32, 40
        W, H = cols * cw, rows * rh
        im = Image.new('RGBA', (W, H), c4((150, 190, 230)))
        d = ImageDraw.Draw(im)
        r = rng(51, face)
        for j in range(rows):
            for i in range(cols):
                k = (i + j * 0.6) / (cols + rows * 0.6)
                c = mix(GLASS_D, GLASS_M, 0.3 + 0.6 * math.sin(k * 6.0 + face) ** 2)
                if r.random() < 0.05:
                    c = (80, 96, 140)
                x, y = i * cw, j * rh
                d.rectangle((x + 3, y + 3, x + cw - 3, y + rh - 3), fill=c4(c))
                if r.random() < 0.3:     # reflection streak
                    d.polygon([(x + 6, y + rh - 4), (x + 14, y + 4), (x + 20, y + 4), (x + 12, y + rh - 4)],
                              fill=c4(mix(c, (170, 210, 255), 0.35)))
        return im
    return tex(('ttower', face, cols, rows), f)


def _city_backdrop_img():
    """Night city panorama seen through the apartment windows (lots of lit windows, a few red beacons)."""
    def f():
        W, H = 1600, 700
        im = Image.new('RGBA', (W, H), c4(NIGHT_TOP))
        d = ImageDraw.Draw(im)
        for y in range(H):
            d.line((0, y, W, y), fill=c4(mix(NIGHT_TOP, (90, 70, 160), (y / H) ** 1.6)))
        r = rng(61, 1)
        for s in range(40):
            x, y = r.uniform(0, W), r.uniform(0, H * 0.35)
            d.ellipse((x - 1.5, y - 1.5, x + 1.5, y + 1.5), fill=(255, 255, 255, 255))
        for layer, (c0, lit, hmin, hmax) in enumerate((((40, 40, 96), 0.25, 200, 460), ((28, 30, 70), 0.4, 120, 360),
                                                       ((18, 20, 48), 0.5, 60, 250))):
            x = -20
            while x < W:
                w = int(r.uniform(50, 130))
                h = int(r.uniform(hmin, hmax))
                top = H - h
                d.rectangle((x, top, x + w, H), fill=c4(c0))
                if r.random() < 0.3:
                    d.rectangle((x + w * 0.4, top - 30, x + w * 0.45, top), fill=c4(c0))
                    d.ellipse((x + w * 0.42 - 4, top - 36, x + w * 0.42 + 4, top - 28), fill=c4((255, 60, 60)))
                for yy in range(top + 10, H - 6, 16):
                    for xx in range(x + 6, x + w - 8, 13):
                        if r.random() < lit:
                            cc = (255, 214, 130) if r.random() < 0.8 else (160, 220, 255)
                            d.rectangle((xx, yy, xx + 6, yy + 8), fill=c4(cc))
                x += w + int(r.uniform(-10, 14))
        return im
    return tex('tcity', f)


def _floor_img():
    def f():
        W, H = 1024, 1024
        im = Image.new('RGBA', (W, H), c4(FLOOR))
        d = ImageDraw.Draw(im)
        r = rng(71, 1)
        pw = 64
        for i in range(W // pw):
            y = -int(r.integers(0, 400))
            while y < H:
                L = int(r.integers(260, 520))
                d.rectangle((i * pw, y, i * pw + pw - 2, y + L - 2), fill=c4(mix(FLOOR, FLOOR_D, r.uniform(0, 0.5))))
                y += L
        return im
    return tex('tfloor', f)


def _rug_img():
    def f():
        W, H = 900, 600
        im = Image.new('RGBA', (W, H), c4(RUG))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, W - 1, H - 1), radius=30, fill=c4(RUG), outline=c4((250, 240, 220)), width=22)
        d.rounded_rectangle((50, 50, W - 51, H - 51), radius=20, outline=c4(RUG_D), width=12)
        for i in range(-4, 12):         # big geometric stripes
            x = i * 90
            d.polygon([(x, 90), (x + 40, 90), (x + 120, H - 90), (x + 80, H - 90)], fill=c4((250, 196, 70)))
        d.rectangle((0, 0, W, 70), fill=c4(RUG))
        d.rectangle((0, H - 70, W, H), fill=c4(RUG))
        d.rounded_rectangle((0, 0, W - 1, H - 1), radius=30, outline=c4((250, 240, 220)), width=22)
        return im
    return tex('trug', f)


def _clock_img(h, m):
    def f():
        N = 512
        im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c = N / 2
        d.ellipse((4, 4, N - 4, N - 4), fill=c4((255, 255, 255)))
        for i in range(60):
            a = math.radians(i * 6 - 90)
            r0 = c - (46 if i % 5 == 0 else 26)
            d.line((c + r0 * math.cos(a), c + r0 * math.sin(a), c + (c - 14) * math.cos(a), c + (c - 14) * math.sin(a)),
                   fill=c4(INK), width=14 if i % 5 == 0 else 4)
        for n in (12, 3, 6, 9):
            a = math.radians(n * 30 - 90)
            d.text((c + (c - 100) * math.cos(a), c + (c - 100) * math.sin(a)), str(n), font=font(76),
                   fill=c4(INK), anchor='mm')
        d.text((c, c + 120), 'A.M.', font=font(40, 'bold'), fill=c4((220, 40, 50)), anchor='mm')
        # hands
        ah = math.radians((h % 12 + m / 60) * 30 - 90)
        am = math.radians(m * 6 - 90)
        d.line((c, c, c + 128 * math.cos(ah), c + 128 * math.sin(ah)), fill=c4(INK), width=30)
        d.line((c, c, c + 190 * math.cos(am), c + 190 * math.sin(am)), fill=c4(INK), width=18)
        d.ellipse((c - 22, c - 22, c + 22, c + 22), fill=c4((220, 40, 50)))
        return im
    return tex(('tclock', h, m), f)


def _laptop_img():
    def f():
        W, H = 320, 200
        im = Image.new('RGBA', (W, H), c4((30, 60, 120)))
        d = ImageDraw.Draw(im)
        for y in range(H):
            d.line((0, y, W, y), fill=c4(mix((60, 120, 230), (130, 200, 255), y / H)))
        d.rectangle((20, 24, 200, 44), fill=c4((255, 255, 255)))
        for j in range(4):           # a bar chart going up
            h = 30 + j * 26
            d.rectangle((30 + j * 46, H - 20 - h, 60 + j * 46, H - 20), fill=c4((255, 214, 60)))
        d.line((30, 150, 90, 120, 140, 130, 210, 60), fill=c4((255, 255, 255)), width=6)
        return im
    return tex('tlaptop', f)


# ================================================================ exterior
TW = 12.0                  # tower base width
TIERS = [(0.0, 48.0, 12.0), (48.0, 76.0, 10.4), (76.0, 98.0, 8.6), (98.0, 108.0, 6.6)]   # (y0, y1, width)
LIT_FLOOR_Y = 62.0


def _tower_static():
    k = Kit('tower')
    # plaza / ground
    k.item({'kind': 'box', 'size': (400, 0.4, 400), 'color': (30, 34, 56), 'bevel': False, 'm': trans(0, -0.2, -80),
            'cast': False})
    k.cbox((24, 0.6, 24), (0, 0.3, 0), (70, 74, 100), ch=0.2)
    for i, (y0, y1, w) in enumerate(TIERS):
        h = y1 - y0
        cols = int(w / 1.6)
        rows = int(h / 2.4)
        # glass box per tier (textured faces), chamfered corner columns + floor bands
        texs = {f: _tower_img(i * 4 + j, cols, rows) for j, f in enumerate(('front', 'back', 'left', 'right'))}
        k.item({'kind': 'box', 'size': (w, h, w), 'color': (255, 255, 255), 'bevel': False,
                'm': trans(0, y0 + h / 2, 0), 'tex': texs, 'tex_key': ('ttier', i), 'emit': 0.12})
        for sx in (-1, 1):
            for sz in (-1, 1):       # chamfered corner fins
                k.frus(4, 0.55, 0.55, h, (sx * w / 2, y0 + h / 2, sz * w / 2), (190, 214, 240), rot=(45, 0, 0),
                       emit=0.12)
        k.cbox((w + 0.8, 0.9, w + 0.8), (0, y1, 0), (200, 220, 245), ch=0.2, emit=0.2)
        for yy in np.arange(y0 + 12, y1 - 2, 12.0):
            k.cbox((w + 0.3, 0.35, w + 0.3), (0, yy, 0), (150, 180, 220), ch=0.1, emit=0.2)
    # crown + spire
    k.frus(4, 3.4, 0.8, 8.0, (0, 112.0, 0), (180, 206, 236), rot=(45, 0, 0), emit=0.35)
    k.strut((0, 115.0, 0), (0, 128.0, 0), 0.25, (200, 210, 230), n=5, r1=0.06)
    # lobby glow at the base
    k.cbox((8.0, 5.0, 0.2), (0, 3.2, TW / 2 + 0.05), (255, 226, 150), ch=0.05, emit=1.0)
    # the ONE lit window (+Z face of tier 1): warm pane + interior hints + glow
    lw = TOWER['lit_window']
    k.cbox((3.0, 2.2, 0.2), (lw[0], lw[1], lw[2] + 0.02), (255, 220, 130), ch=0.04, emit=1.0, unlit=True)
    k.cbox((0.6, 1.4, 0.1), (lw[0] - 0.6, lw[1] - 0.35, lw[2] + 0.14), (190, 130, 70), ch=0.02, emit=0.6)
    k.cbox((3.3, 0.18, 0.3), (lw[0], lw[1] - 1.15, lw[2] + 0.12), (230, 236, 250), ch=0.04, emit=0.3)
    k.item(sprite((lw[0], lw[1], lw[2] + 0.8), 12.0, (255, 190, 90), 0.8, 'glow'))
    # skyline blocks (3 depth rows behind, a few in front corners)
    r = rng(81, 1)
    rows = ((-70.0, 30, 70, 0.45, (44, 52, 92)), (-130.0, 40, 95, 0.35, (34, 40, 78)),
            (-220.0, 50, 120, 0.3, (26, 30, 62)))
    for ri, (z, hmin, hmax, lit, base) in enumerate(rows):
        x = -200.0
        while x < 200:
            w = r.uniform(12, 26)
            d = r.uniform(12, 22)
            h = r.uniform(hmin, hmax) * (0.6 if abs(x) < 20 and ri == 0 else 1.0)
            seed = int(r.integers(0, 6))
            img = _bldg_img(seed + ri * 10, max(2, int(w / 2.2)), max(3, int(h / 3.0)), lit, base)
            k.item({'kind': 'box', 'size': (w, h, d), 'color': (255, 255, 255), 'bevel': False,
                    'm': trans(x + w / 2, h / 2, z + r.uniform(-12, 12)),
                    'tex': {'front': img, 'left': img, 'right': img, 'top': None}, 'tex_key': ('tsky', ri, seed),
                    'emit': 0.35, 'cast': False})
            if r.random() < 0.35:
                k.cbox((w * 0.6, 3.0, d * 0.6), (x + w / 2, h + 1.5, z), sh(base, 0.8), cast=False)
                k.item(sprite((x + w / 2, h + 4.5, z), 2.2, (255, 60, 60), 0.9, 'glow'))
            x += w + r.uniform(2, 8)
    # low foreground blocks left/right (frame the tower)
    for sx, h, z in ((-1, 34, 26), (1, 26, 30), (-1, 20, 50), (1, 40, 58)):
        w = 16
        img = _bldg_img(20 + h, 7, int(h / 3), 0.4, (40, 46, 84))
        k.item({'kind': 'box', 'size': (w, h, 14), 'color': (255, 255, 255), 'bevel': False,
                'm': trans(sx * 26, h / 2, z), 'tex': {'front': img, 'left': img, 'right': img}, 'tex_key': ('tfg', h),
                'emit': 0.3, 'cast': False})
    # moon
    moon = SL._mi(SL.rock_geo(5, 1, 0.05), mat_trs((-70, 170, -320), (0, 0, 0), (14, 14, 14)), (255, 246, 214))
    moon.update(emit=1.0, unlit=True, cast=False)
    k.item(moon)
    k.item(sprite((-70, 170, -318), 70, (200, 210, 255), 0.35, 'glow'))
    return k.build()


def tower_items(t=0.0):
    if 'ext' not in _C:
        _C['ext'] = _tower_static()
    out = list(_C['ext'])
    blink = 1.0 if (t * 1.2) % 1.0 < 0.18 else 0.15
    out.append(sprite((0, 128.4, 0), 3.0, (255, 60, 60), blink, 'glow'))
    # a slow plane light crossing the sky
    out.append(sprite((-120 + (t * 9) % 240, 150, -200), 1.6, (255, 255, 255), 0.8 if (t * 2) % 1 < 0.5 else 0.3,
                      'glow'))
    return out


def tower_look():
    return {'sky': {'top': NIGHT_TOP, 'horizon': (90, 70, 160), 'bottom': (30, 30, 60), 'stars': 0.7},
            'light': {'dir': (0.5, -0.6, -0.7), 'ambient': 0.5, 'key': 0.45, 'color': (180, 200, 255),
                      'ambient_color': (130, 150, 230)},
            'fog': {'color': (60, 54, 130), 'start': 120, 'end': 420, 'max': 0.55},
            'post': {'bloom': 0.55, 'vignette': 0.32, 'grade': (236, 240, 255), 'saturation': 1.2}}


def tower_push(k):
    a, b = CAMS['ext_far'], CAMS['ext_near']
    k = cl(float(k))
    lerp = lambda p, q: tuple(p[i] + (q[i] - p[i]) * k for i in range(3))
    return {'pos': lerp(a['pos'], b['pos']), 'target': lerp(a['target'], b['target']),
            'fov': a['fov'] + (b['fov'] - a['fov']) * k}


# ================================================================ interior
def _apt_static(hall=True):
    k = Kit('apt')
    z = lambda v: APZ + v
    # floor (wood planks) + skirting
    k.item({'kind': 'box', 'size': (24, 0.2, 20), 'color': FLOOR, 'bevel': False, 'm': trans(0, -0.1, z(0)),
            'tex': {'top': _floor_img()}, 'tex_key': 'tfloorb', 'cast': False})
    # ceiling + recessed lights
    k.cbox((24, 0.3, 20), (0, ACEIL + 0.15, z(0)), WHITE, ch=0.04, cast=False, emit=0.3)
    for x in (-7, -1, 5):
        for zz in (-6, 0, 6):
            k.frus(10, 0.42, 0.42, 0.06, (x, ACEIL - 0.02, z(zz)), (255, 248, 230), emit=1.0, cast=False)
    # side walls (white) — left wall has a doorway at z -3..1 (into the hallway)
    def wall_x(x, za, zb, inward):
        L = zb - za
        k.cbox((0.4, ACEIL, L), (x, ACEIL / 2, z((za + zb) / 2)), WALL, ch=0.04, cast=False)
        k.cbox((0.12, 0.4, L), (x + inward * 0.25, 0.2, z((za + zb) / 2)), WALL_D, ch=0.03, cast=False)
    wall_x(-12.2, -10, -3.0, 1)
    wall_x(-12.2, 1.0, 10, 1)
    k.cbox((0.4, ACEIL - 7.0, 4.0), (-12.2, 7.0 + (ACEIL - 7.0) / 2, z(-1.0)), WALL, ch=0.04, cast=False)
    k.cbox((0.6, 0.25, 4.4), (-12.2, 7.0, z(-1.0)), WALL_D, ch=0.04, cast=False)
    wall_x(12.2, -10, 10, -1)
    # back wall: glass windows x -12..1.5, white wall 1.5..12
    zb = -10.2
    k.cbox((10.5, ACEIL, 0.4), (6.75, ACEIL / 2, z(zb)), WALL, ch=0.04, cast=False)
    k.cbox((10.5, 0.4, 0.15), (6.75, 0.2, z(zb + 0.25)), WALL_D, ch=0.03, cast=False)
    k.cbox((13.6, 0.5, 0.5), (-5.25, 0.25, z(zb)), (60, 64, 80), ch=0.05, cast=False)
    k.cbox((13.6, 0.5, 0.5), (-5.25, ACEIL - 0.25, z(zb)), (60, 64, 80), ch=0.05, cast=False)
    for x in np.linspace(-12.0, 1.5, 5):
        k.cbox((0.22, ACEIL, 0.3), (x, ACEIL / 2, z(zb)), (60, 64, 80), ch=0.04, cast=False)
    k.item({'kind': 'quad', 'size': (13.5, ACEIL - 1.0), 'img': _city_backdrop_img(), 'tex_key': 'tcity',
            'm': trans(-5.25, ACEIL / 2, z(zb - 0.3)), 'unlit': True, 'emit': 1.0, 'cast': False})
    k.item({'kind': 'box', 'size': (13.5, ACEIL - 1.0, 0.04), 'color': (180, 210, 255), 'bevel': False,
            'm': trans(-5.25, ACEIL / 2, z(zb + 0.05)), 'alpha': 0.12, 'cast': False})
    # front wall (behind the cameras, only seen in reverse angles)
    k.cbox((24, ACEIL, 0.4), (0, ACEIL / 2, z(10.2)), WALL, ch=0.04, cast=False)
    # floor lamp + plant + low white sofa (left side) + art on the right wall
    k.frus(8, 0.5, 0.6, 0.15, (-10.0, 0.08, z(-8.0)), INK)
    k.strut((-10.0, 0.1, z(-8.0)), (-10.0, 6.0, z(-8.0)), 0.06, INK, n=5)
    k.frus(8, 0.5, 0.9, 1.1, (-10.0, 6.4, z(-8.0)), (255, 236, 190), emit=0.9, cast=False)
    k.item(sprite((-10.0, 6.3, z(-7.6)), 4.0, (255, 220, 150), 0.4, 'glow'))
    k.frus(6, 0.6, 0.45, 1.1, (9.8, 0.55, z(-8.6)), WHITE)
    for i in range(7):
        a = i * 51.4
        k.rock(i + 30, (9.8 + 0.45 * math.cos(math.radians(a)), 1.7 + 0.3 * (i % 3), z(-8.6) + 0.45 * math.sin(math.radians(a))),
               (0.55, 0.9, 0.55), (60, 170, 90) if i % 2 else (40, 140, 80), rot=(a, 20, 0))
    k.cbox((7.0, 1.3, 2.6), (-6.0, 0.95, z(6.5)), WHITE, ch=0.3)                          # sofa
    k.cbox((7.0, 1.8, 0.7), (-6.0, 1.8, z(7.6)), WHITE, ch=0.3)
    for sx in (-3.4, 3.4):
        k.cbox((0.7, 1.7, 2.6), (-6.0 + sx, 1.2, z(6.5)), WALL_D, ch=0.25)
    k.cbox((1.2, 1.0, 0.4), (-7.6, 1.9, z(6.9)), (255, 120, 90), rot=(0, 0, 12), ch=0.15)
    k.cbox((0.12, 3.0, 4.4), (12.0, 5.0, z(-2.0)), INK, ch=0.03)                             # framed art
    k.cbox((0.1, 2.6, 4.0), (11.92, 5.0, z(-2.0)), (255, 200, 60), ch=0.02)
    k.cbox((0.1, 1.4, 1.4), (11.86, 5.3, z(-3.0)), (240, 80, 90), ch=0.02)
    k.cbox((0.1, 1.0, 2.0), (11.86, 4.5, z(-1.2)), (60, 140, 230), ch=0.02)
    # rug (flat, faceted rim slab + texture)
    rx, _, rz = TOWER['rug']
    k.cbox((9.2, 0.08, 6.2), (rx, 0.04, rz), (250, 240, 220), ch=0.03, cast=False)
    k.quad((9.0, 6.0), trans(rx, 0.085, rz) @ rot_x(-90), _rug_img(), 'trug', decal=True)
    # clock is separate (hands change); laptop on the desk via desk_items
    if hall:
        _hallway(k)
    return k.build()


def _hallway(k):
    """White hallway along -x from the apartment's left doorway: x -42..-12, z -4..2 (apartment coords)."""
    z = lambda v: APZ + v
    x0, x1 = -42.0, -12.4
    zc, hw = -1.0, 3.0
    L = x1 - x0
    xc = (x0 + x1) / 2
    k.item({'kind': 'box', 'size': (L, 0.2, 2 * hw), 'color': (200, 196, 190), 'bevel': False,
            'm': trans(xc, -0.1, z(zc)), 'cast': False})
    k.cbox((L, 0.04, 2.6), (xc, 0.02, z(zc)), (220, 60, 70), ch=0.01, cast=False)                 # runner
    k.cbox((L, 0.05, 2.2), (xc, 0.04, z(zc)), (240, 90, 90), ch=0.01, cast=False)
    for s in (-1, 1):
        zz = zc + s * (hw + 0.2)
        k.cbox((L, ACEIL, 0.4), (xc, ACEIL / 2, z(zz)), WALL, ch=0.04, cast=False)
        k.cbox((L, 0.4, 0.15), (xc, 0.2, z(zz - s * 0.25)), WALL_D, ch=0.03, cast=False)
        for i, dx in enumerate(np.arange(x0 + 4.0, x1 - 2.0, 7.0)):
            if s > 0 and i % 2 == 0:
                continue
            k.cbox((2.4, 5.6, 0.2), (dx, 2.8, z(zz - s * 0.2)), (60, 70, 96), ch=0.06)            # doors
            k.cbox((0.4, 0.12, 0.15), (dx + 0.8, 2.8, z(zz - s * 0.33)), BRASS, ch=0.03)
            k.cbox((0.6, 0.3, 0.06), (dx, 6.1, z(zz - s * 0.3)), BRASS, ch=0.02, emit=0.4)
            k.frus(6, 0.35, 0.2, 0.6, (dx + 3.5, 6.2, z(zz - s * 0.3)), (255, 236, 190), emit=1.0, cast=False)
    k.cbox((L, 0.3, 2 * hw + 0.6), (xc, ACEIL + 0.15, z(zc)), WHITE, ch=0.04, cast=False, emit=0.25)
    for dx in np.arange(x0 + 3.0, x1, 6.0):
        k.cbox((1.4, 0.1, 1.4), (dx, ACEIL - 0.05, z(zc)), (255, 250, 236), ch=0.03, emit=1.0, cast=False)
    k.cbox((0.4, ACEIL, 2 * hw + 0.6), (x0 - 0.2, ACEIL / 2, z(zc)), (230, 230, 236), ch=0.04, cast=False)
    k.cbox((0.2, 5.0, 3.0), (x0 + 0.05, 3.0, z(zc)), (255, 210, 90), ch=0.04, emit=0.3)   # end-of-hall window glow


def clock_items(h=4, m=0):
    x, y, zz = TOWER['clock']
    R = TOWER['clock_r']
    out = []
    out.append(SL._mi(frus_geo(16, R + 0.18, R + 0.12, 0.3), trans(x, y, zz + 0.12) @ rot_x(90), INK))
    out.append(SL._mi(frus_geo(16, R + 0.02, R + 0.02, 0.06), trans(x, y, zz + 0.28) @ rot_x(90), (255, 255, 255)))
    out.append({'kind': 'quad', 'size': (2 * R, 2 * R), 'img': _clock_img(int(h), int(m)),
                'tex_key': ('tclock', int(h), int(m)), 'm': trans(x, y, zz + 0.33), 'cast': False, 'emit': 0.25})
    return out


def desk_items(k=1.0):
    """The brass standing desk + laptop + mug, popping in with an overshoot spring (k 0..1)."""
    if k <= 0:
        return []
    if 'desk' not in _C:
        kk = Kit('desk')
        # built around the desk floor centre at the origin; local +Z toward the room
        top = TOWER['desk_top'] - 0.0
        kk.cbox((4.6, 0.22, 2.2), (0, top - 0.11, 0), DESKTOP, ch=0.06)
        kk.cbox((4.7, 0.12, 2.3), (0, top - 0.26, 0), BRASS_D, ch=0.04)
        for sx in (-1.9, 1.9):
            kk.cbox((0.32, top - 0.3, 0.32), (sx, (top - 0.3) / 2, 0), BRASS, ch=0.06)   # telescoping legs
            kk.cbox((0.42, 0.9, 0.42), (sx, 0.9, 0), BRASS_D, ch=0.06)
            kk.cbox((0.5, 0.16, 2.0), (sx, 0.08, 0), BRASS_D, ch=0.05)                    # feet
        kk.cbox((3.4, 0.18, 0.18), (0, 1.2, 0), BRASS_D, ch=0.04)                             # crossbar
        kk.cbox((0.9, 0.2, 0.3), (1.6, top - 0.45, 0.95), (40, 40, 48), ch=0.05)             # height buttons
        kk.cbox((0.18, 0.1, 0.12), (1.45, top - 0.38, 1.1), (90, 220, 120), ch=0.02, emit=0.8)
        # laptop: base + open lid with a glowing screen (faces +Z)
        kk.cbox((1.9, 0.08, 1.3), (-0.4, top + 0.04, 0.2), (200, 204, 214), ch=0.03)
        L = trans(-0.4, top + 0.08, -0.45) @ rot_x(-14)
        kk.cbox((1.9, 1.25, 0.06), (0, 0.62, 0), (180, 184, 196), ch=0.02, M=L)
        kk.quad((1.7, 1.06), L @ trans(0, 0.64, 0.04), _laptop_img(), 'tlaptop', unlit=True, emit=1.0)
        kk.frus(8, 0.2, 0.2, 0.42, (1.3, top + 0.21, 0.2), (255, 90, 70))                    # mug
        kk.cbox((0.08, 0.24, 0.2), (1.53, top + 0.22, 0.2), (255, 90, 70), ch=0.02)
        kk.cbox((0.9, 0.06, 0.7), (1.0, top + 0.03, -0.5), (255, 230, 90), rot=(0, 18, 0), ch=0.01)   # sticky pad
        _C['desk'] = kk.build()
    items = _C['desk']
    s = K.pop(min(1.0, float(k) * 1.0))
    x, y, zz = TOWER['desk']
    M = trans(x, y, zz) @ rot_y(TOWER['desk_yaw'])
    if k >= 1:
        S = M
    else:
        S = M @ scale_m(max(0.02, s), max(0.02, s * (1.0 + 0.25 * math.sin(k * 9.0) * (1 - k))), max(0.02, s))
    out = []
    for it in items:
        it2 = dict(it)
        it2['m'] = S @ np.asarray(it['m'], float)
        out.append(it2)
    if k < 0.6:
        r = rng(91, 1)
        for i in range(10):
            a = 2 * math.pi * i / 10
            d = 1.0 + 5.0 * k
            p = (x + math.cos(a) * d, 2.0 + math.sin(a) * d * 0.7 + 1.0, zz + 1.2)
            out.append(sprite(p, 0.9, (255, 220, 90), (1 - k / 0.6), 'glow'))
    return out


def apartment_items(t=0.0, desk=1.0, clock=(4, 0), hall=True):
    key = ('apt', bool(hall))
    if key not in _C:
        _C[key] = _apt_static(hall)
    out = list(_C[key])
    out += clock_items(*clock)
    out += desk_items(desk)
    # distant blinking beacons through the window (twinkle)
    for i in range(4):
        r = rng(95, i)
        on = (t * r.uniform(0.6, 1.2) + r.uniform(0, 1)) % 1.0 < 0.3
        out.append(sprite((r.uniform(-11, 0.5), r.uniform(3.0, 7.5), APZ - 10.6), 0.5, (255, 70, 70),
                          0.9 if on else 0.2, 'glow'))
    return out


def apartment_look(center=None, radius=16):
    return {'sky': {'top': NIGHT_TOP, 'horizon': (80, 70, 150), 'bottom': (30, 30, 60)},
            'light': {'dir': (-0.35, -1.0, -0.4), 'ambient': 0.66, 'key': 0.42, 'color': (255, 244, 224),
                      'ambient_color': (224, 230, 255)},
            'shadows': {'strength': 0.34, 'radius': radius, 'soft': 1.3,
                        'center': tuple(center) if center is not None else TOWER['lunge']},
            'post': {'bloom': 0.38, 'vignette': 0.26, 'grade': (244, 246, 255), 'saturation': 1.14}}


# ================================================================ landmarks
TOWER = {
    'base': (0.0, 0.0, 0.0),
    'lit_window': (-0.8, LIT_FLOOR_Y, TIERS[1][2] / 2 + 0.05),
    'apt_origin': (0.0, 0.0, APZ),
    'clock': (6.6, 6.5, APZ - 10.0), 'clock_r': 1.7,
    'desk': (5.4, 0.0, APZ - 8.3), 'desk_yaw': 0.0, 'desk_top': 3.3,
    'lunge': (2.4, 0.0, APZ - 5.2), 'lunge_yaw': 90.0,
    'rug': (-3.0, 0.0, APZ - 1.0),
    'cry': (-3.0, 0.0, APZ - 1.0), 'cry_yaw': 90.0,
    'door': (-12.2, 0.0, APZ - 1.0),
    'hall_path': [(-38.0, 0.0, APZ - 1.0), (-14.0, 0.0, APZ - 1.0)],
    'floor_y': 0.0, 'ceil_y': ACEIL,
}
# face-down crying: toon.plank({'pos': cry, 'yaw': cry_yaw}, pitch=90, center=(x, 0.45, z)) -> head toward +x
TOWER['cry_head'] = (TOWER['cry'][0] + 2.02, 0.45, TOWER['cry'][2])


def hall_track(x):
    """3/4 tracking cam for a subject at hallway x (walking +x): slightly ahead, from the far-side wall."""
    zc = APZ - 1.0
    return {'pos': (x + 4.6, 3.6, zc + 2.6), 'target': (x - 0.6, 2.0, zc - 0.3), 'fov': 58}


# ================================================================ cameras
CAMS = {
    'ext_far': {'pos': (18.0, 22.0, 150.0), 'target': (0.0, 56.0, 0.0), 'fov': 50},
    'ext_near': {'pos': (-0.6, 58.0, 30.0), 'target': (-0.8, 61.0, 0.0), 'fov': 36},
    'int_wide': {'pos': (-3.0, 6.6, APZ + 9.0), 'target': (2.0, 2.8, APZ - 7.0), 'fov': 62},
    'lunge': {'pos': (-1.6, 3.6, APZ + 2.0), 'target': (4.0, 3.6, APZ - 8.0), 'fov': 50},
    'rug': {'pos': (TOWER['cry_head'][0] + 0.9, 1.5, TOWER['cry_head'][2] + 4.4),
            'target': (TOWER['cry_head'][0] - 0.05, 0.7, TOWER['cry_head'][2]), 'fov': 40},
    'hall': {'pos': (-13.2, 4.6, APZ - 0.4), 'target': (-30.0, 2.4, APZ - 1.0), 'fov': 50},
    'hall_side': hall_track(-26.0),
}


if __name__ == '__main__':
    import time
    t0 = time.time()
    a = tower_items(0.3)
    print('tower', len(a), f'{time.time() - t0:.2f}s')
    t0 = time.time()
    b = apartment_items(0.3, desk=0.5)
    print('apt', len(b), f'{time.time() - t0:.2f}s')
