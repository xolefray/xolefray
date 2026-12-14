"""set_grocery.py - TWITCH film: the bright SUPERMARKET (ACT A, S01-S04 b1) + its PARKING LOT (S04 b2-b5).
Low-poly, FLAT-SHADED, faceted (set_launch mesh kit, merged per colour with set_gas.Bucket), bright saturated toy
palette, generic signage only ("GROCERY", aisle numbers, DAIRY / YOGURT / PRODUCE).  No brands.

CONTRACT (see briefs/API_TWITCH_grocery.md)
    grocery_items(t=0, doors=0.0, t_crash=None, cam=None, outside=True) -> [items]
    grocery_look(center=None, radius=26)
    parking_items(t=0, doors=0.0, cam=None, inside=True) -> [items]
    parking_look(center=None, radius=40)
    doors_k(t, t_open=None, t_close=None, dur=0.45) -> 0..1      sliding automatic doors
    yogurt_burst(tau, origin=None) -> [items]                        cups + splats + glass, tau = s since impact
    car_items(pos, yaw=0, color=..., kind='sedan'|'suv', seed=0) -> [items]
    cull(items, cam) -> [items]     frustum cull (used by the *_items cam= argument)
    aisle_cam(z, x=None), missile_cam(k)
    GROCERY, PARKING (landmarks), CAMS
"""
import math

import numpy as np

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m
import set_launch as SL
from set_gas import Bucket, _text_img

I4 = np.eye(4)
G = SL.G
cbox_geo, frus_geo, rock_geo, _hull, sprite = SL.cbox_geo, SL.frus_geo, SL.rock_geo, SL._hull, SL.sprite

# ---------------------------------------------------------------- dimensions (Y up, avatar 5.3 tall)
X0, X1, Z0, Z1, CEIL = -22.0, 22.0, -32.0, 14.0, 11.0
GOND_X = (-16.0, -9.0, -2.0)
GOND_Z = (-21.0, -2.0)
GOND_W = 2.6
GOND_TOP = 7.2
SHELF_Y = (0.45, 1.55, 2.65, 3.75, 4.85, 5.95)
FR_X0, FR_X1, FR_ZG = -20.0, 8.0, Z0 + 2.4      # dairy fridge doors x range, glass plane z
FR_DW = 2.0
MILK_X1 = -4.0                                   # milk doors x -20..-4, yogurt -4..8
FR_Y0, FR_Y1 = 0.8, 7.3
DOOR_X0, DOOR_X1, DOOR_H = 6.0, 12.0, 8.0        # entrance opening in the front wall
SIDEWALK_Y, CURB_Z = 0.35, 20.5

# ---------------------------------------------------------------- palette
WALL = (252, 244, 214)
WALL_D = (232, 220, 186)
GREEN = (52, 178, 96)
GREEN_D = (30, 130, 70)
ORANGE = (255, 138, 30)
RED = (232, 50, 50)
RED_D = (176, 30, 36)
BLUE = (36, 110, 225)
BLUE_D = (24, 70, 170)
YEL = (255, 206, 40)
WHITE = (248, 248, 244)
SHELF = (236, 238, 242)
STEEL = (190, 196, 206)
STEEL_D = (110, 118, 132)
DARK = (48, 50, 60)
WOOD = (196, 136, 76)
WOOD_D = (150, 98, 54)
GLASS = (190, 228, 250)
BANANA = (255, 214, 40)
BANANA_D = (220, 170, 20)
TILE_A = (248, 248, 244)
TILE_B = (214, 230, 238)
PROD = [(232, 52, 48), (255, 200, 40), (250, 128, 30), (46, 110, 220), (60, 170, 80), (150, 70, 190),
        (246, 110, 160), (40, 180, 200), (250, 240, 230), (130, 200, 60), (200, 40, 110)]
YOG = [(255, 140, 180), (250, 250, 250), (255, 220, 90), (180, 130, 230), (140, 230, 190), (255, 170, 120),
       (120, 190, 255)]
CAR_COLS = [(230, 60, 50), (50, 120, 230), (255, 200, 50), (90, 200, 120), (240, 240, 240), (250, 140, 40),
            (160, 90, 210)]
ASPH = (86, 90, 104)
PAINT = (250, 250, 246)

_C = {}


def _rng(*k):
    return np.random.default_rng([7171] + [int(v) & 0x7fffffff for v in k])


def _mix(a, b, k):
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def _sh(c, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in c)


def _cl(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def _ss(e0, e1, x):
    u = _cl((x - e0) / (e1 - e0))
    return u * u * (3 - 2 * u)


def _sign(key, text, bg, fg, W=512, H=128, outline=None, border=None, size=None):
    return _text_img(('gro', key), W, H, text, bg, fg, outline=outline, border=border, size=size)


def _quad(out, size, M, img, key, **kw):
    it = {'kind': 'quad', 'size': tuple(float(s) for s in size), 'img': img, 'tex_key': ('gro', key), 'm': M,
          'cast': False}
    it.update(kw)
    out.append(it)
    return it


# ================================================================ textures
def _tex(key, fn):
    if key not in _C:
        _C[key] = fn()
    return _C[key]


def _floor_tex():
    """8x8-unit chunk: 4x4 glossy tiles (2 units), soft diagonal sheen."""
    def f():
        from PIL import Image, ImageDraw
        N = 256
        im = Image.new('RGBA', (N, N))
        d = ImageDraw.Draw(im)
        c = N // 4
        for i in range(4):
            for j in range(4):
                base = TILE_A if (i + j) % 2 == 0 else TILE_B
                d.rectangle((i * c, j * c, i * c + c - 1, j * c + c - 1), fill=base + (255,))
                d.rectangle((i * c, j * c, i * c + c - 1, j * c + c - 1), outline=_sh(base, 0.88) + (255,), width=2)
                # glossy glint: two thin white facets in the tile corner
                d.polygon([(i * c + 6, j * c + 6), (i * c + 30, j * c + 6), (i * c + 6, j * c + 30)],
                          fill=(255, 255, 255, 255))
        return im
    return _tex('floor_tex', f)


def _walk_tex():
    def f():
        from PIL import Image, ImageDraw
        N = 256
        im = Image.new('RGBA', (N, N), (214, 210, 200, 255))
        d = ImageDraw.Draw(im)
        for k in range(0, N, 64):
            d.line((k, 0, k, N), fill=(170, 166, 158, 255), width=3)
            d.line((0, k, N, k), fill=(170, 166, 158, 255), width=3)
        return im
    return _tex('walk_tex', f)


def _poster(key, lines, bg, fg, W=256, H=340):
    def f():
        from PIL import Image, ImageDraw
        from set_gas import _font
        im = Image.new('RGBA', (W, H), bg + (255,))
        d = ImageDraw.Draw(im)
        d.rectangle((8, 8, W - 9, H - 9), outline=fg + (255,), width=10)
        d.multiline_text((W / 2, H / 2), lines, font=_font(int(W * 0.24)), fill=fg + (255,), anchor='mm',
                         align='center', spacing=6, stroke_width=3, stroke_fill=(30, 30, 40, 255))
        return im
    return _tex(('poster', key), f)


def _aisle_img(n, sub):
    def f():
        from PIL import Image, ImageDraw
        from set_gas import _font
        W, H = 512, 300
        im = Image.new('RGBA', (W, H), BLUE + (255,))
        d = ImageDraw.Draw(im)
        d.rectangle((6, 6, W - 7, H - 7), outline=WHITE + (255,), width=10)
        d.ellipse((W / 2 - 95, 22, W / 2 + 95, 212), fill=YEL + (255,))
        d.text((W / 2, 120), str(n), font=_font(150), fill=BLUE_D + (255,), anchor='mm')
        d.text((W / 2, 254), sub, font=_font(52), fill=WHITE + (255,), anchor='mm')
        return im
    return _tex(('aisle', n), f)


# ================================================================ goods on a shelf
def bx_geo(sx, sy, sz):
    """Plain 12-triangle box (cheap goods; the chamfered cbox is 44 tris)."""
    sx, sy, sz = round(sx, 2), round(sy, 2), round(sz, 2)
    return _hull(('gro_bx', sx, sy, sz), [(X * sx / 2, Y * sy / 2, Z * sz / 2) for X in (-1, 1) for Y in (-1, 1)
                                         for Z in (-1, 1)])


def _bx(B, M, size, pos, color):
    B.add(bx_geo(*size), M @ trans(*pos), color)


def _goods_row(B, M, sl, y, r, depth=1.05, z0=0.0, pal=PROD):
    """One shelf board (local X along the shelf, local +Z toward the aisle) filled with facings."""
    _bx(B, M, (sl - 0.04, 0.08, depth), (0, y, z0 + depth / 2), SHELF)
    _bx(B, M, (sl - 0.04, 0.2, 0.05), (0, y - 0.03, z0 + depth + 0.02), (250, 250, 250))   # price strip
    x = -sl / 2 + 0.06
    while x < sl / 2 - 0.35:
        kind = int(r.integers(0, 5))
        col = pal[int(r.integers(0, len(pal)))]
        nf = int(r.integers(2, 5))
        w, h = {0: (0.5, 0.9), 1: (0.36, 0.5), 2: (0.36, 0.78), 3: (0.42, 0.55), 4: (0.62, 0.6)}[kind]
        nf = max(1, min(nf, int((sl / 2 - 0.3 - x) / (w + 0.03)) + 1))
        run = nf * (w + 0.03) - 0.03
        if kind in (0, 4):     # boxes: ONE merged block per facing run + a label per facing (fewer edges)
            dep, zc = (0.7, 0.55) if kind == 0 else (0.75, 0.52)
            _bx(B, M, (run, h, dep), (x + run / 2, y + 0.04 + h / 2, z0 + zc), col)
            for i in range(nf):
                xc = x + i * (w + 0.03) + w / 2
                if kind == 0:
                    _bx(B, M, (w * 0.72, h * 0.34, 0.04), (xc, y + 0.04 + h * 0.6, z0 + 0.92),
                        YEL if col != YEL else RED)
                else:
                    _bx(B, M, (w * 0.8, 0.12, 0.04), (xc, y + 0.04 + h * 0.75, z0 + 0.91), WHITE)
        else:
            for i in range(nf):
                xc = x + i * (w + 0.03) + w / 2
                if kind == 1:      # cans
                    B.add(frus_geo(5, 0.17, 0.17, h), M @ trans(xc, y + 0.04 + h / 2, z0 + 0.82), col)
                    B.add(frus_geo(5, 0.175, 0.175, 0.2), M @ trans(xc, y + 0.3, z0 + 0.82), WHITE)
                elif kind == 2:    # bottles
                    B.add(frus_geo(5, 0.16, 0.14, h), M @ trans(xc, y + 0.04 + h / 2, z0 + 0.8), col)
                    B.add(frus_geo(5, 0.07, 0.06, 0.18), M @ trans(xc, y + 0.04 + h + 0.09, z0 + 0.8), WHITE)
                else:              # jars
                    B.add(frus_geo(5, 0.19, 0.19, h), M @ trans(xc, y + 0.04 + h / 2, z0 + 0.78), col)
                    B.add(frus_geo(5, 0.17, 0.17, 0.12), M @ trans(xc, y + 0.04 + h + 0.06, z0 + 0.78), RED_D)
        x += run + 0.03


def _gondola(out, gx, gi):
    z0, z1 = GOND_Z
    L = z1 - z0
    zc = (z0 + z1) / 2
    g = G(items=out)
    g.cbox((0.25, GOND_TOP, L), (gx, GOND_TOP / 2, zc), STEEL, ch=0.06)
    g.cbox((GOND_W, 0.42, L), (gx, 0.21, zc), BLUE_D, ch=0.08)
    g.cbox((GOND_W + 0.2, 0.25, L + 0.2), (gx, GOND_TOP, zc), BLUE, ch=0.08)
    for zz in (z0, z1):
        g.cbox((GOND_W, GOND_TOP, 0.2), (gx, GOND_TOP / 2, zz), STEEL, ch=0.05)
    # end caps: promo display bins + sale sign
    for s, zz in ((-1, z0), (1, z1)):
        g.cbox((GOND_W - 0.1, 1.4, 1.0), (gx, 0.7, zz + s * 0.6), RED if gi % 2 else ORANGE, ch=0.1)
        B = Bucket(('gro_cap', gi, s), (gx, 2.0, zz + s * 0.6))
        r = _rng(gi, s, 99)
        for j in range(5):
            B.cbox(I4, (0.44, 0.7, 0.4), (gx - 0.9 + j * 0.45, 1.75, zz + s * 0.55), PROD[int(r.integers(0, 11))],
                   ch=0.04)
        B.emit(out)
        img = _poster(('cap', gi % 3), ['SALE\n2 FOR 1', 'NEW!\nLOW\nPRICE', 'SALE\n$1'][gi % 3],
                      [YEL, RED, YEL][gi % 3], [RED, WHITE, BLUE_D][gi % 3])
        _quad(out, (2.0, 2.6), trans(gx, 4.0, zz + s * 0.11) @ rot_y(0 if s > 0 else 180), img, ('cap', gi % 3))
    nseg = 5
    sl = L / nseg
    for s in (-1, 1):
        B = Bucket(('gro_gond', gi, s), (gx + s * GOND_W * 0.3, 3.4, zc))
        for si in range(nseg):
            zc2 = z0 + (si + 0.5) * sl
            M = trans(gx, 0, zc2) @ rot_y(90 * s)
            r = _rng(gi, s + 5, si)
            for y in SHELF_Y:
                _goods_row(B, M, sl, y, r, depth=1.1, z0=0.12)
        B.emit(out, cast=False)


def _wall_shelf(out):
    """Left wall (x = X0) shelving facing +X."""
    z0, z1 = -24.0, -1.0
    L = z1 - z0
    g = G(items=out)
    g.cbox((0.3, 7.6, L), (X0 + 0.15, 3.8, (z0 + z1) / 2), STEEL, ch=0.05)
    g.cbox((1.4, 0.42, L), (X0 + 0.7, 0.21, (z0 + z1) / 2), BLUE_D, ch=0.06)
    nseg = 5
    sl = L / nseg
    B = Bucket(('gro_wall',), (X0 + 0.8, 3.4, (z0 + z1) / 2))
    for si in range(nseg):
        zc = z0 + (si + 0.5) * sl
        M = trans(X0 + 0.3, 0, zc) @ rot_y(90)
        r = _rng(77, si)
        for y in SHELF_Y:
            _goods_row(B, M, sl, y, r, depth=1.1, z0=0.0)
    B.emit(out, cast=False)


# ================================================================ dairy fridge wall
def _milk_jug(B, x, y, z, col_cap):
    B.add(cbox_geo(0.52, 0.8, 0.52, ch=0.1), trans(x, y + 0.44, z), WHITE)
    B.add(bx_geo(0.18, 0.26, 0.18), trans(x, y + 0.97, z), col_cap)
    B.add(bx_geo(0.54, 0.26, 0.54), trans(x, y + 0.42, z), col_cap)


def _carton(B, x, y, z, col):
    B.add(bx_geo(0.42, 0.75, 0.42), trans(x, y + 0.4, z), WHITE)
    B.add(bx_geo(0.44, 0.3, 0.44), trans(x, y + 0.36, z), col)
    B.add(_hull(('gro_cartop',), [(-0.21, 0, -0.21), (0.21, 0, -0.21), (-0.21, 0, 0.21), (0.21, 0, 0.21),
                                  (-0.21, 0.22, 0), (0.21, 0.22, 0)]), trans(x, y + 0.78, z), WHITE)


def _yog_cup(B, x, y, z, col):
    B.add(frus_geo(5, 0.15, 0.19, 0.34), trans(x, y + 0.17, z), col)
    B.add(frus_geo(5, 0.2, 0.2, 0.04), trans(x, y + 0.36, z), _mix(col, WHITE, 0.5))


def _fridge(out):
    g = G(items=out)
    W = FR_X1 - FR_X0
    xc = (FR_X0 + FR_X1) / 2
    zc = (Z0 + FR_ZG) / 2
    D = FR_ZG - Z0 + 0.2
    g.cbox((W + 0.6, 0.3, D), (xc, FR_Y1 + 0.35, zc - 0.1), STEEL_D, ch=0.05)          # top (open shell:
    g.cbox((W + 0.6, FR_Y0, D), (xc, FR_Y0 / 2, zc - 0.1), STEEL_D, ch=0.05)           #  goods stay visible)
    g.cbox((W + 0.6, FR_Y1 + 0.5, 0.2), (xc, (FR_Y1 + 0.5) / 2, Z0 + 0.1), STEEL_D, ch=0.05)
    for sx in (FR_X0 - 0.2, FR_X1 + 0.2):
        g.cbox((0.3, FR_Y1 + 0.5, D), (sx, (FR_Y1 + 0.5) / 2, zc - 0.1), STEEL_D, ch=0.05)
    g.cbox((W + 0.6, 1.0, D), (xc, FR_Y1 + 1.0, zc - 0.1), STEEL_D, ch=0.05)
    g.cbox((W + 0.8, 0.8, 0.4), (xc, 0.4, FR_ZG + 0.1), DARK, ch=0.05)
    # header band + signs
    g.cbox((W + 0.8, 1.6, 0.6), (xc, 8.4, FR_ZG + 0.05), BLUE, ch=0.12)
    _quad(out, (10.0, 1.3), trans((FR_X0 + MILK_X1) / 2, 8.4, FR_ZG + 0.37), _sign('milk', 'MILK', BLUE, WHITE,
          W=640, H=128), 'milk')
    _quad(out, (9.0, 1.3), trans((MILK_X1 + FR_X1) / 2, 8.4, FR_ZG + 0.37),
          _sign('yog', 'YOGURT', BLUE, (255, 230, 90), W=640, H=128), 'yog')
    # big DAIRY sign on the wall above
    g.cbox((14.0, 2.4, 0.3), (xc, 10.0 - 0.1, Z0 + 0.3), WHITE, ch=0.1, cast=False)
    _quad(out, (13.4, 2.1), trans(xc, 9.9, Z0 + 0.47), _sign('dairy', 'DAIRY', WHITE, BLUE_D, W=768, H=128,
          border=(120, 190, 255)), 'dairy')
    n = int(round(W / FR_DW))
    for i in range(n):
        x0 = FR_X0 + i * FR_DW
        xm = x0 + FR_DW / 2
        milk = xm < MILK_X1
        g.cbox((FR_DW - 0.15, FR_Y1 - FR_Y0, 0.1), (xm, (FR_Y0 + FR_Y1) / 2, Z0 + 0.25), (250, 252, 255),
               emit=0.6, cast=False)
        if i % 4 == 0:
            B = Bucket(('gro_fr', i // 4), (x0 + FR_DW * 2, 4.0, Z0 + 1.3))
        r = _rng(55, i)
        for li, y in enumerate((0.9, 2.5, 4.1, 5.7)):
            _bx(B, I4, (FR_DW - 0.15, 0.07, 1.9), (xm, y, Z0 + 1.3), (214, 222, 232))
            _bx(B, I4, (FR_DW - 0.15, 0.16, 0.05), (xm, y - 0.02, FR_ZG - 0.25), YEL if li % 2 else WHITE)
            if milk:
                cap = [(40, 110, 230), (230, 50, 50), (60, 180, 80), (250, 170, 30)][int(r.integers(0, 4))]
                if li >= 2:
                    for k in range(3):
                        _milk_jug(B, x0 + 0.38 + k * 0.62, y + 0.04, FR_ZG - 0.75, cap)
                else:
                    for k in range(4):
                        _carton(B, x0 + 0.3 + k * 0.47, y + 0.04, FR_ZG - 0.65, cap)
            else:
                col = YOG[int(r.integers(0, len(YOG)))]
                for k in range(5):
                    if k == 3:
                        col = YOG[int(r.integers(0, len(YOG)))]
                    xx = x0 + 0.24 + k * 0.38
                    _yog_cup(B, xx, y + 0.04, FR_ZG - 0.55, col)
                    _yog_cup(B, xx, y + 0.42, FR_ZG - 0.55, col)
        if i % 4 == 3 or i == n - 1:
            B.emit(out, cast=False)
        # frame + glass + handle
        g.cbox((0.16, FR_Y1 - FR_Y0 + 0.4, 0.22), (x0 + 0.08, (FR_Y0 + FR_Y1) / 2, FR_ZG), DARK, ch=0.04)
        g.cbox((FR_DW, 0.2, 0.22), (xm, FR_Y0 - 0.05, FR_ZG), DARK, ch=0.04)
        g.cbox((FR_DW, 0.2, 0.22), (xm, FR_Y1 + 0.05, FR_ZG), DARK, ch=0.04)
        g.cbox((0.12, 2.6, 0.14), (x0 + FR_DW - 0.35, 3.9, FR_ZG + 0.2), (230, 234, 240), ch=0.03)
        out.append({'kind': 'box', 'size': (FR_DW - 0.2, FR_Y1 - FR_Y0, 0.04), 'color': (210, 236, 252),
                    'bevel': False, 'm': trans(xm, (FR_Y0 + FR_Y1) / 2, FR_ZG), 'alpha': 0.18, 'cast': False,
                    'emit': 0.15, 'yogdoor': i})
        # glass glint stripe
        out.append({'kind': 'box', 'size': (0.18, FR_Y1 - FR_Y0 - 0.6, 0.02), 'color': (255, 255, 255),
                    'bevel': False, 'm': trans(xm - 0.4, (FR_Y0 + FR_Y1) / 2, FR_ZG + 0.04) @ rot_z(18),
                    'alpha': 0.35, 'cast': False, 'unlit': True, 'yogdoor': i})
    g.cbox((0.16, FR_Y1 - FR_Y0 + 0.4, 0.22), (FR_X1, (FR_Y0 + FR_Y1) / 2, FR_ZG), DARK, ch=0.04)


# ================================================================ produce
def _banana_geo(seed):
    """A faceted banana HAND (4-5 curved fingers joined at a stem), local: lies on +Y, length along X."""
    key = ('gro_ban', seed)
    if key in SL._GEO:
        return SL._GEO[key]
    r = _rng(seed, 3)
    parts = []
    nf = 4 + int(r.integers(0, 2))
    for f in range(nf):
        a = (f - (nf - 1) / 2) * 0.32
        pts = []
        prev = None
        for i in range(4):
            u = i / 3.0
            x = 0.15 + u * 1.15
            y = 0.18 + 0.55 * (u - 0.45) ** 2 * 1.6 - 0.05
            z = math.sin(a) * x * 0.9
            rad = 0.13 * (1 - 0.45 * abs(u - 0.45))
            pts.append((x, y, z, rad))
        for i in range(3):
            p, q = pts[i], pts[i + 1]
            seg = []
            for (x, y, z, rr) in (p, q):
                for k in range(5):
                    t = 2 * math.pi * k / 5
                    seg.append((x, y + rr * math.cos(t), z + rr * math.sin(t)))
            parts.append(_hull(('gro_bseg', seed, f, i), seg))
    V, F = [], []
    for (_, gv, gf) in parts:
        o = len(V)
        V.extend(np.asarray(gv).tolist())
        F.extend([[o + j for j in fc] for fc in gf])
    stem = cbox_geo(0.22, 0.22, 0.5, ch=0.04)
    o = len(V)
    V.extend((np.asarray(stem[1]) + np.array([0.08, 0.25, 0])).tolist())
    F.extend([[o + j for j in fc] for fc in stem[2]])
    g = (key, np.asarray(V, float), F)
    SL._GEO[key] = g
    return g


def _banana_stand(out):
    """Tiered wooden banana display x 5..11, z -27.6..-22.4; bunches face -X (toward the banana guy)."""
    g = G(items=out)
    x0, x1, z0, z1 = 5.0, 11.0, -27.6, -22.4
    zc = (z0 + z1) / 2
    for i, (h, xx) in enumerate(((1.6, 5.8), (2.6, 7.4), (3.6, 9.0), (4.4, 10.4))):
        g.cbox((1.7, h, z1 - z0), (xx, h / 2, zc), WOOD if i % 2 == 0 else WOOD_D, ch=0.1)
        for zz in np.arange(z0 + 0.3, z1, 1.1):
            g.cbox((1.72, 0.12, 0.1), (xx, h * 0.5, zz), WOOD_D, ch=0.02)
    g.cbox((0.4, 7.4, 0.4), (11.4, 3.7, zc), WOOD_D, ch=0.05)
    g.cbox((6.6, 1.4, 0.3), (8.2, 7.6, zc), YEL, ch=0.1)
    _quad(out, (6.2, 1.15), trans(8.2, 7.6, zc) @ rot_y(-90) @ trans(0, 0, 0.0) @ rot_y(0), _sign('ban', 'BANANAS!',
          YEL, (110, 70, 20), W=640, H=128), 'ban')
    _quad(out, (6.2, 1.15), trans(8.2 - 0.0, 7.6, zc + 0.16), _sign('ban', 'BANANAS!', YEL, (110, 70, 20), W=640,
          H=128), 'ban')
    _quad(out, (6.2, 1.15), trans(8.2, 7.6, zc - 0.16) @ rot_y(180), _sign('ban', 'BANANAS!', YEL, (110, 70, 20),
          W=640, H=128), 'ban')
    B = Bucket(('gro_bananas',), (8.0, 3.0, zc))
    r = _rng(31, 1)
    for i, (h, xx) in enumerate(((1.6, 5.8), (2.6, 7.4), (3.6, 9.0), (4.4, 10.4))):
        for zz in np.arange(z0 + 0.5, z1 - 0.3, 0.75):
            for dx in (-0.45, 0.25):
                gm = _banana_geo(int(r.integers(0, 6)))
                M = trans(xx + dx, h - 0.05, zz + r.uniform(-0.1, 0.1)) @ rot_y(180 + r.uniform(-25, 25)) @ \
                    rot_x(r.uniform(-12, 12)) @ scale_m(0.9)
                B.add(gm, M, BANANA if r.random() < 0.8 else BANANA_D)
    B.emit(out, cast=False)
    # banana poster on the stand front
    _quad(out, (1.5, 1.3), trans(4.93, 0.9, zc) @ rot_y(-90), _sign('banp', '29c', RED, WHITE, W=256, H=200,
          border=YEL), 'banp')


def _produce(out):
    """Slanted produce bins (apples, oranges, limes, melons, tomatoes) x 13..20, plus the PRODUCE wall."""
    g = G(items=out)
    fruits = [((228, 40, 40), 0.36), ((255, 140, 20), 0.36), ((120, 200, 50), 0.3), ((150, 210, 90), 0.6),
              ((240, 60, 50), 0.32), ((150, 60, 170), 0.28), ((255, 220, 60), 0.34), ((60, 160, 60), 0.4)]
    k = 0
    for bx in (15.0, 19.8):
        for bz in (-24.0, -17.0, -10.0):
            g.cbox((3.6, 2.6, 5.6), (bx, 1.3, bz), GREEN_D, ch=0.12)
            g.cbox((3.8, 0.3, 5.8), (bx, 2.65, bz), WOOD, ch=0.06)
            g.cbox((0.3, 3.4, 5.6), (bx + (1.9 if bx > 17 else -1.9), 4.0 - 0.6, bz), WOOD_D, ch=0.06)
            B = Bucket(('gro_prod', k), (bx, 3.0, bz))
            for half, dz in ((0, -1.4), (1, 1.4)):
                col, rad = fruits[(2 * k + half) % len(fruits)]
                r = _rng(41, k, half)
                for ix in range(int(3.2 / (rad * 1.9))):
                    for iz in range(int(2.6 / (rad * 1.9))):
                        x = bx - 1.6 + rad + ix * rad * 1.9
                        z = bz + dz - 1.2 + rad + iz * rad * 1.9
                        tilt = (x - bx) * 0.25 * (-1 if bx > 17 else 1)
                        y = 2.8 + rad * 0.8 + max(0.0, tilt) + r.uniform(0, 0.08)
                        B.add(rock_geo(int(r.integers(0, 4)), 0, 0.08, (rad, rad * 0.92, rad)), trans(x, y, z),
                              col if r.random() < 0.85 else _sh(col, 0.85))
            B.emit(out, cast=False)
            k += 1
    # back produce wall (x 8..22 at the back): green misted rack
    g.cbox((13.4, 5.6, 2.2), (15.2, 2.8, Z0 + 1.1), GREEN_D, ch=0.12)
    B = Bucket(('gro_greens',), (15.2, 3.4, Z0 + 2.0))
    r = _rng(12, 12)
    for y in (1.2, 2.6, 4.0):
        B.cbox(I4, (13.2, 0.2, 1.6), (15.2, y, Z0 + 1.6), WOOD, ch=0.04)
        for x in np.arange(9.0, 21.5, 0.6):
            col = [(70, 190, 70), (40, 150, 60), (130, 210, 70), (240, 120, 30), (200, 40, 70)][int(r.integers(0, 5))]
            B.add(rock_geo(int(r.integers(0, 4)), 0, 0.12, (0.34, 0.3, 0.34)), trans(x, y + 0.4, Z0 + 1.9), col)
    B.emit(out, cast=False)
    # PRODUCE sign + green awning stripe
    g.cbox((13.6, 0.9, 1.4), (15.2, 6.3, Z0 + 2.2), GREEN, ch=0.1)
    for i in range(9):
        g.cbox((1.5, 0.2, 1.5), (9.2 + i * 1.5, 6.9, Z0 + 2.4), WHITE if i % 2 else GREEN, rot=(-25, 0, 0), ch=0.03)
    g.cbox((12.0, 2.0, 0.3), (15.2, 9.3, Z0 + 0.3), GREEN, ch=0.1, cast=False)
    _quad(out, (11.4, 1.7), trans(15.2, 9.3, Z0 + 0.47), _sign('produce', 'PRODUCE', GREEN, WHITE, W=768, H=128),
          'produce')
    # hanging PRODUCE sign over the bins
    g.strut((16.5, CEIL, -17.0), (16.5, 9.4, -17.0), 0.04, DARK, n=4, cast=False)
    g.cbox((5.6, 1.4, 0.2), (16.5, 8.7, -17.0), GREEN, ch=0.08, cast=False)
    for s in (-1, 1):
        _quad(out, (5.2, 1.1), trans(16.5, 8.7, -17.0 + s * 0.11) @ rot_y(0 if s > 0 else 180),
              _sign('produce2', 'FRESH PRODUCE', GREEN, WHITE, W=640, H=128), 'produce2')


# ================================================================ front end: checkouts, carts, entrance
def cart_geo_items(B, M, handle=RED):
    """A shopping cart into Bucket B under local frame M (front = +Z, ~2.4 long, handle at -Z)."""
    st = STEEL
    B.cbox(M, (1.6, 1.3, 0.08), (0, 2.25, 1.0), st, ch=0.02)            # front
    B.cbox(M, (1.9, 1.4, 0.08), (0, 2.3, -1.0), st, ch=0.02)            # back gate
    for s in (-1, 1):
        B.cbox(M, (0.08, 1.35, 2.0), (s * 0.85, 2.28, 0), st, ch=0.02)  # sides
        B.cbox(M, (0.1, 1.5, 0.1), (s * 0.75, 0.85, -0.9), STEEL_D, rot=(15, 0, 0), ch=0.02)
        B.cbox(M, (0.1, 1.5, 0.1), (s * 0.65, 0.85, 0.9), STEEL_D, rot=(-10, 0, 0), ch=0.02)
        for zz in (-1.0, 1.0):
            B.add(frus_geo(6, 0.16, 0.16, 0.12), M @ trans(s * 0.7, 0.18, zz) @ rot_z(90), DARK)
    B.cbox(M, (1.6, 0.1, 2.0), (0, 1.6, 0), STEEL_D, ch=0.02)          # basket floor
    B.cbox(M, (1.4, 0.08, 1.8), (0, 0.4, 0), STEEL_D, ch=0.02)          # bottom rack
    for k in (-0.5, 0.0, 0.5):                                          # wire hints
        B.cbox(M, (0.04, 1.3, 2.02), (k, 2.28, 0), STEEL_D, ch=0.01)
    B.cbox(M, (2.0, 0.16, 0.16), (0, 3.05, -1.25), handle, ch=0.04)    # handle
    B.cbox(M, (1.6, 0.14, 0.4), (0, 2.95, -1.05), handle, ch=0.03)


def _checkouts(out):
    g = G(items=out)
    for i, x in enumerate((-18.0, -12.0, -6.0)):
        zc = 5.5
        g.cbox((1.7, 2.6, 6.0), (x, 1.3, zc), BLUE, ch=0.12)
        g.cbox((1.9, 0.14, 6.2), (x, 2.66, zc), WHITE, ch=0.04)
        g.cbox((1.3, 0.08, 4.6), (x, 2.76, zc - 0.6), DARK, ch=0.02)                 # belt
        g.cbox((1.75, 0.3, 6.04), (x, 2.2, zc), YEL, ch=0.03)
        R = G(trans(x + 0.3, 2.73, zc + 2.2) @ rot_y(-90), out)
        R.cbox((1.2, 0.4, 1.0), (0, 0.2, 0), DARK, ch=0.08)
        R.cbox((0.2, 0.8, 0.2), (0, 0.8, -0.3), DARK, ch=0.04)
        R.cbox((1.0, 0.7, 0.12), (0, 1.4, -0.25), (30, 30, 36), rot=(0, 15, 0), ch=0.04)
        g.strut((x - 0.6, 2.7, zc - 2.8), (x - 0.6, 8.4, zc - 2.8), 0.08, STEEL_D, n=6)
        g.cbox((1.3, 1.3, 0.3), (x - 0.6, 8.9, zc - 2.8), GREEN, ch=0.1)
        for s in (-1, 1):
            _quad(out, (1.0, 1.0), trans(x - 0.6, 8.9, zc - 2.8 + s * 0.16) @ rot_y(0 if s > 0 else 180),
                  _sign('lane%d' % i, str(i + 1), GREEN, WHITE, W=128, H=128), 'lane%d' % i, emit=0.4)
        # candy rack + magazines
        B = Bucket(('gro_candy', i), (x - 1.6, 1.6, zc + 1.0))
        r = _rng(8, i)
        B.cbox(I4, (0.5, 3.0, 2.2), (x - 1.25, 1.5, zc + 1.0), STEEL_D, ch=0.05)
        for y in (0.6, 1.3, 2.0, 2.7):
            for k in range(5):
                B.cbox(I4, (0.25, 0.45, 0.36), (x - 1.6, y + 0.22, zc + 0.2 + k * 0.4), PROD[int(r.integers(0, 11))],
                       ch=0.03)
        B.emit(out, cast=False)


def _carts_row(out, key, x0, z, n, yaw, dx):
    B = Bucket(('gro_carts', key), (x0 + dx * n / 2, 1.6, z))
    for i in range(n):
        cart_geo_items(B, trans(x0 + i * dx, 0, z) @ rot_y(yaw))
    B.emit(out)


def _entrance_in(out):
    g = G(items=out)
    # floor mat
    g.cbox((7.0, 0.06, 4.0), (9.0, 0.03, 11.8), (60, 70, 90), ch=0.02, cast=False)
    # interior GROCERY sign above the doors (faces -Z, into the store)
    g.cbox((9.0, 1.8, 0.3), (9.0, 9.4, Z1 - 0.45), RED, ch=0.12, cast=False)
    _quad(out, (8.6, 1.5), trans(9.0, 9.4, Z1 - 0.62) @ rot_y(180), _sign('groc_in', 'GROCERY', RED, WHITE, W=768,
          H=128, outline=RED_D), 'groc_in', emit=0.3)
    # nested carts (left of the doors) + basket stack
    _carts_row(out, 'in', 15.0, 10.8, 4, 90.0, 1.0)
    B = Bucket(('gro_baskets',), (4.0, 1.0, 11.0))
    for k in range(6):
        y = 0.05 + k * 0.3
        B.cbox(I4, (1.5, 0.5, 1.0), (3.6, y + 0.25, 11.3), RED, ch=0.06)
        B.cbox(I4, (1.3, 0.1, 0.8), (3.6, y + 0.5, 11.3), RED_D, ch=0.02)
    B.emit(out)
    # neon-green energy drink end display (generic, bolt sign)
    B = Bucket(('gro_energy',), (-1.0, 1.5, 9.5))
    B.cbox(I4, (3.2, 0.5, 2.0), (-1.0, 0.25, 9.5), DARK, ch=0.05)
    for row in range(4):
        n = 6 - row
        for i in range(n):
            for dz in (-0.35, 0.35):
                p = (-1.0 + (i - (n - 1) / 2) * 0.5, 0.5 + row * 0.62 + 0.3, 9.5 + dz)
                B.add(frus_geo(8, 0.22, 0.22, 0.6), trans(*p), (120, 255, 60))
                B.add(frus_geo(8, 0.225, 0.225, 0.18), trans(p[0], p[1] + 0.05, p[2]), (30, 30, 40))
    B.emit(out, emit=0.12)
    g.strut((0.8, 0, 9.5), (0.8, 4.6, 9.5), 0.04, DARK, n=4)
    for s in (-1, 1):
        _quad(out, (1.8, 0.9), trans(0.8, 4.8, 9.5 + s * 0.03) @ rot_y(0 if s > 0 else 180),
              _sign('nrg', 'ENERGY 4/$5', (120, 255, 60), (20, 40, 20), W=256, H=128), 'nrg')


# ================================================================ shell: floor, walls, ceiling, lights
def _shell(out):
    g = G(items=out)
    ft = _floor_tex()
    for x in np.arange(X0, X1, 8.0):
        for z in np.arange(Z0, Z1, 8.0):
            w = min(8.0, X1 - x)
            d = min(8.0, Z1 - z)
            out.append({'kind': 'box', 'size': (w, 0.2, d), 'color': TILE_A, 'bevel': False,
                        'm': trans(x + w / 2, -0.1, z + d / 2), 'cast': False, 'tex': {'top': ft},
                        'tex_key': ('gro', 'floor'), 'emit': 0.08})
    # walls: cream with green base + orange top band
    def wall(size, pos, inward):
        g.cbox(size, pos, WALL, ch=0.05, cast=False)
        sx, sy, sz = size
        if sx > sz:
            g.cbox((sx, 1.2, 0.5), (pos[0], 0.6, pos[2] + inward * 0.1), GREEN, ch=0.06, cast=False)
            g.cbox((sx, 0.5, 0.5), (pos[0], CEIL - 0.5, pos[2] + inward * 0.1), ORANGE, ch=0.06, cast=False)
        else:
            g.cbox((0.5, 1.2, sz), (pos[0] + inward * 0.1, 0.6, pos[2]), GREEN, ch=0.06, cast=False)
            g.cbox((0.5, 0.5, sz), (pos[0] + inward * 0.1, CEIL - 0.5, pos[2]), ORANGE, ch=0.06, cast=False)
    for a in np.arange(X0, X1, 11.0):
        wall((11.0, CEIL, 0.4), (a + 5.5, CEIL / 2, Z0 - 0.2), 1)
    for a in np.arange(Z0, Z1, 11.5):
        wall((0.4, CEIL, 11.5), (X0 - 0.2, CEIL / 2, a + 5.75), 1)
        wall((0.4, CEIL, 11.5), (X1 + 0.2, CEIL / 2, a + 5.75), -1)
    # department sign on the right wall
    _quad(out, (8.0, 1.6), trans(X1 - 0.02, 9.2, -6.0) @ rot_y(-90), _sign('fresh', 'FRESH FRUIT', ORANGE, WHITE,
          W=640, H=128), 'fresh')
    _quad(out, (8.0, 1.6), trans(X0 + 0.02, 9.2, -12.0) @ rot_y(90), _sign('pantry', 'PANTRY', ORANGE, WHITE,
          W=640, H=128), 'pantry')
    # ceiling chunks + light strips over every aisle
    for x in np.arange(X0, X1, 11.0):
        for z in np.arange(Z0, Z1, 11.5):
            out.append({'kind': 'box', 'size': (11.0, 0.3, 11.5), 'color': (238, 240, 244), 'bevel': False,
                        'm': trans(x + 5.5, CEIL + 0.15, z + 5.75), 'cast': False, 'emit': 0.3, 'ceiling': True})
    for x in (-19.0, -12.5, -5.5, 2.5, 9.5, 16.5):
        B = Bucket(('gro_lights', x), (x, CEIL - 0.3, -9.0))
        Bh = Bucket(('gro_lighth', x), (x, CEIL - 0.2, -9.0))
        for z in np.arange(Z0 + 3.0, Z1 - 1.0, 5.0):
            B.cbox(I4, (0.9, 0.16, 4.2), (x, CEIL - 0.45, z + 2.1), (255, 255, 250), ch=0.04)
            Bh.cbox(I4, (1.2, 0.2, 4.4), (x, CEIL - 0.3, z + 2.1), STEEL, ch=0.04)
        B.emit(out, emit=1.0, cast=False, ceiling=True)
        Bh.emit(out, cast=False, ceiling=True)
    # glossy floor: soft additive light reflections under the strips (fake gloss)
    for x in (-19.0, -12.5, -5.5, 2.5, 9.5, 16.5):
        for z in np.arange(Z0 + 3.0, Z1 - 1.0, 5.0):
            out.append({'kind': 'quad', 'size': (0.9, 3.6), 'img': SL.P._radial('glow', (255, 255, 255)),
                        'tex_key': ('sl_glow', (255, 255, 255)), 'm': trans(x, 0.02, z + 2.1) @ rot_x(-90),
                        'unlit': True, 'cast': False, 'emit': 1.0, 'alpha': 0.28, 'blend': 'add'})
    # aisle number signs (double-sided, hanging, face +/-Z)
    subs = ['CEREAL', 'SNACKS', 'CANNED', 'DRINKS']
    for i, x in enumerate((-19.0, -12.5, -5.5, 2.4)):
        zc = -11.0 if i < 3 else -5.0
        g.strut((x - 1.2, CEIL, zc), (x - 1.2, 9.6, zc), 0.03, DARK, n=4, cast=False)
        g.strut((x + 1.2, CEIL, zc), (x + 1.2, 9.6, zc), 0.03, DARK, n=4, cast=False)
        g.cbox((3.4, 2.0, 0.16), (x, 8.7, zc), BLUE, ch=0.06, cast=False)
        img = _aisle_img(i + 1, subs[i])
        for s in (-1, 1):
            _quad(out, (3.3, 1.94), trans(x, 8.7, zc + s * 0.09) @ rot_y(0 if s > 0 else 180), img, ('aisle', i))
    # front wall (z = Z1): windows + door opening
    zf = Z1 + 0.2
    g.cbox((X1 - X0 + 0.8, CEIL - DOOR_H, 0.5), (0, (CEIL + DOOR_H) / 2, zf), WALL, ch=0.06, cast=False)
    for (a, b) in ((X0, DOOR_X0 - 3.0), (DOOR_X1 + 3.0, X1)):
        g.cbox((b - a, 1.0, 0.5), ((a + b) / 2, 0.5, zf), GREEN, ch=0.06, cast=False)
        n = max(1, int(round((b - a) / 5.0)))
        for i in range(n + 1):
            x = a + (b - a) * i / n
            g.cbox((0.3, DOOR_H - 1.0, 0.4), (x, (1.0 + DOOR_H) / 2, zf), DARK, ch=0.05, cast=False)
        out.append({'kind': 'box', 'size': (b - a, DOOR_H - 1.0, 0.05), 'color': (196, 228, 250), 'bevel': False,
                    'm': trans((a + b) / 2, (1.0 + DOOR_H) / 2, zf), 'alpha': 0.14, 'cast': False})


# ================================================================ sliding doors
def doors_k(t, t_open=None, t_close=None, dur=0.45):
    """0..1 open fraction. t_open/t_close absolute times (None = never). Closed by default (both None -> 0)."""
    k = 0.0
    if t_open is not None:
        k = _ss(t_open, t_open + dur, t)
    if t_close is not None and t >= t_close:
        k = k * (1.0 - _ss(t_close, t_close + dur, t))
    return k


def doors_items(k=0.0):
    """Entrance: 2 sliding glass leaves (x 6..12) slide apart behind 2 fixed sidelites; header + sensor."""
    out = []
    g = G(items=out)
    zf = Z1 + 0.2
    hw = (DOOR_X1 - DOOR_X0) / 2
    xc = (DOOR_X0 + DOOR_X1) / 2
    for s in (-1, 1):
        # fixed sidelite
        fx = xc + s * (hw + 1.5)
        g.cbox((3.0, 0.3, 0.3), (fx, 0.15, zf + 0.25), STEEL_D, ch=0.04)
        g.cbox((0.3, DOOR_H, 0.35), (xc + s * (hw + 3.0), DOOR_H / 2, zf + 0.25), STEEL_D, ch=0.04)
        out.append({'kind': 'box', 'size': (2.8, DOOR_H - 0.4, 0.05), 'color': GLASS, 'bevel': False,
                    'm': trans(fx, DOOR_H / 2, zf + 0.25), 'alpha': 0.2, 'cast': False})
        # sliding leaf
        lx = xc + s * (hw / 2 + 2.8 * k)
        L = G(trans(lx, 0, zf - 0.05), out)
        L.cbox((hw, 0.28, 0.22), (0, 0.14, 0), (210, 214, 222), ch=0.04)
        L.cbox((hw, 0.22, 0.22), (0, DOOR_H - 0.5, 0), (210, 214, 222), ch=0.04)
        L.cbox((0.2, DOOR_H - 0.4, 0.22), (s * (-hw / 2 + 0.1), (DOOR_H - 0.4) / 2, 0), (210, 214, 222), ch=0.04)
        L.cbox((0.2, DOOR_H - 0.4, 0.22), (s * (hw / 2 - 0.1), (DOOR_H - 0.4) / 2, 0), (210, 214, 222), ch=0.04)
        out.append({'kind': 'box', 'size': (hw - 0.3, DOOR_H - 0.9, 0.05), 'color': GLASS, 'bevel': False,
                    'm': trans(lx, DOOR_H / 2 - 0.2, zf - 0.05), 'alpha': 0.24, 'cast': False, 'emit': 0.1})
        out.append({'kind': 'box', 'size': (0.2, DOOR_H - 2.0, 0.02), 'color': (255, 255, 255), 'bevel': False,
                    'm': trans(lx - 0.6, DOOR_H / 2, zf - 0.02) @ rot_z(20), 'alpha': 0.4, 'cast': False,
                    'unlit': True})
        # stickers: green dot strip at eye level
        L.cbox((hw - 0.4, 0.14, 0.24), (0, 4.0, 0), GREEN, ch=0.03)
    g.cbox((DOOR_X1 - DOOR_X0 + 6.6, 0.7, 0.8), (xc, DOOR_H + 0.05, zf + 0.25), STEEL_D, ch=0.08)
    g.cbox((0.8, 0.3, 0.4), (xc, DOOR_H - 0.4, zf + 0.75), DARK, ch=0.06)
    out.append(sprite((xc + 0.25, DOOR_H - 0.4, zf + 1.0), 0.35, (255, 60, 40) if k < 0.05 else (60, 255, 90), 0.9))
    return out


# ================================================================ yogurt impact
def yogurt_burst(tau, origin=None):
    """Cups explode out of the yogurt fridge toward +Z (into the store); splats; glass bits. tau s since impact."""
    if tau is None or tau < 0:
        return []
    o = np.array(GROCERY['impact'] if origin is None else origin, float)
    out = []
    g_ = 30.0
    cup = frus_geo(6, 0.15, 0.19, 0.34)
    lid = frus_geo(6, 0.2, 0.2, 0.04)
    for i in range(46):
        r = _rng(901, i)
        col = YOG[i % len(YOG)]
        v = np.array([r.uniform(-7, 7), r.uniform(2, 11), r.uniform(3, 13)])
        p0 = o + np.array([r.uniform(-1.4, 1.4), r.uniform(-2.0, 2.4), -0.6])
        tt = float(tau)
        tl = (v[1] + math.sqrt(v[1] ** 2 + 2 * g_ * max(0.0, p0[1] - 0.2))) / g_
        if tt < tl:
            p = p0 + v * tt + np.array([0, -0.5 * g_ * tt * tt, 0])
            R = rot_x(r.uniform(0, 360) + 900 * tt) @ rot_z(r.uniform(0, 360) + 600 * tt)
        else:
            u = tt - tl
            p = p0 + v * tl * np.array([1, 0, 1]) + v * np.array([1, 0, 1]) * 0.25 * (1 - math.exp(-4 * u))
            p[1] = 0.2
            R = rot_y(r.uniform(0, 360)) @ rot_z(90)
        M = trans(*p) @ R
        out.append(SL._mi(cup, M, col))
        out.append(SL._mi(lid, M @ trans(0, 0.19, 0), _mix(col, WHITE, 0.5)))
    # splats: grow fast on the floor and on the glass
    k = _ss(0.0, 0.25, tau)
    if k > 0:
        for i in range(14):
            r = _rng(902, i)
            col = _mix(YOG[i % len(YOG)], WHITE, 0.3)
            if i < 6:   # on the fridge front
                p = o + np.array([r.uniform(-2.5, 2.5), r.uniform(-2.5, 2.5), 0.3])
                M = trans(*p) @ rot_x(90) @ rot_y(r.uniform(0, 360))
            else:
                d = _ss(0.2, 0.9, tau)
                p = np.array([o[0] + r.uniform(-4, 4), 0.03, o[2] + 1.5 + r.uniform(0, 7) * (0.4 + 0.6 * d)])
                M = trans(*p) @ rot_y(r.uniform(0, 360))
            s = r.uniform(0.6, 1.4) * k
            pts = []
            for j in range(9):
                a = 2 * math.pi * j / 9
                rr = s * (0.7 + 0.5 * ((j * 7 + i) % 3) / 2)
                pts += [(rr * math.cos(a), 0, rr * math.sin(a)), (rr * math.cos(a) * 0.8, 0.06, rr * math.sin(a) * 0.8)]
            out.append(SL._mi(_hull(('gro_splat', i, round(s, 2)), pts), M, col, cast=False))
    # glass shards
    for i in range(22):
        r = _rng(903, i)
        v = np.array([r.uniform(-5, 5), r.uniform(1, 7), r.uniform(4, 12)])
        p = o + np.array([r.uniform(-1, 1), r.uniform(-2, 2), 0.2]) + v * tau + np.array([0, -15 * tau * tau, 0])
        p[1] = max(0.05, p[1])
        s = r.uniform(0.2, 0.5)
        tri = np.array([(0, s, 0), (-s * 0.7, -s * 0.5, 0), (s * 0.6, -s * 0.6, 0), (0, s, 0.03),
                        (-s * 0.7, -s * 0.5, 0.03), (s * 0.6, -s * 0.6, 0.03)])
        Rr = rot_y(r.uniform(0, 360) + 500 * tau) @ rot_x(r.uniform(0, 360) + 700 * tau) if p[1] > 0.06 else rot_x(90)
        out.append(SL._mi(_hull(('gro_shard', i), tri), trans(*p) @ Rr, (220, 240, 255), alpha=0.6, emit=0.3,
                          cast=False))
    if tau < 0.35:
        out.append(sprite(tuple(o + np.array([0, 0, 0.8])), 7.0 * (0.5 + tau * 2), (255, 255, 255), 0.8 * (1 - tau / 0.35)))
    return out


# ================================================================ exterior: facade, sidewalk, parking lot, cars
def car_items(pos, yaw=0.0, color=(230, 60, 50), kind='sedan', seed=0, M=None):
    """Toy faceted car, front = local +Z. sedan ~11 long x 5 wide x 4.2 tall; suv ~12.4 x 5.6 x 5.6."""
    key = ('gro_car', kind, tuple(color))
    out = []
    B = Bucket(key, (0, 0, 0))
    if key not in _C:
        suv = kind == 'suv'
        L, W = (12.4, 5.6) if suv else (11.0, 5.0)
        hb = 2.6 if suv else 2.0
        y0 = 0.9
        B.cbox(I4, (W, hb, L), (0, y0 + hb / 2, 0), color, ch=0.35)
        # cabin (faceted hull)
        top = y0 + hb + (2.4 if suv else 1.9)
        cf, cb = (L * 0.32, -L * 0.46) if suv else (L * 0.18, -L * 0.3)
        tf, tb = (cf - 1.0, cb + 0.2) if suv else (cf - 1.6, cb + 1.2)
        cab = _hull(('gro_cab', kind), [(sx * W * 0.47, y0 + hb, cf) for sx in (-1, 1)] +
                    [(sx * W * 0.47, y0 + hb, cb) for sx in (-1, 1)] +
                    [(sx * W * 0.42, top, tf) for sx in (-1, 1)] + [(sx * W * 0.42, top, tb) for sx in (-1, 1)])
        B.add(cab, I4, color)
        glass = (40, 50, 70) if suv else (120, 170, 210)
        win = _hull(('gro_win', kind), [(sx * W * 0.48, y0 + hb + 0.25, cf - 0.15) for sx in (-1, 1)] +
                    [(sx * W * 0.48, y0 + hb + 0.25, cb + 0.15) for sx in (-1, 1)] +
                    [(sx * W * 0.43, top - 0.3, tf - 0.1) for sx in (-1, 1)] +
                    [(sx * W * 0.43, top - 0.3, tb + 0.1) for sx in (-1, 1)])
        B.add(win, I4, glass)
        B.add(cbox_geo(W * 0.96, 0.25, (tf - tb) - 0.2, ch=0.08), trans(0, top + 0.02, (tf + tb) / 2), color)
        # pillars between windows
        B.cbox(I4, (W * 0.98, 2.0 if suv else 1.5, 0.3), (0, y0 + hb + (1.1 if suv else 0.8), (cf + cb) / 2 + 0.5),
               color, ch=0.05)
        # bumpers, lights, grille
        trim = (40, 40, 46) if not suv else (25, 25, 30)
        B.cbox(I4, (W + 0.1, 0.6, 0.5), (0, y0 + 0.3, L / 2), trim, ch=0.12)
        B.cbox(I4, (W + 0.1, 0.6, 0.5), (0, y0 + 0.3, -L / 2), trim, ch=0.12)
        for sx in (-1, 1):
            B.cbox(I4, (1.0, 0.5, 0.1), (sx * (W / 2 - 0.8), y0 + hb - 0.5, L / 2 + 0.02), (255, 250, 210), ch=0.05)
            B.cbox(I4, (0.9, 0.45, 0.1), (sx * (W / 2 - 0.75), y0 + hb - 0.5, -L / 2 - 0.02), (230, 40, 40), ch=0.05)
            for zz in (L * 0.32, -L * 0.32):
                B.add(frus_geo(8, 0.95 if suv else 0.85, 0.95 if suv else 0.85, 0.8), trans(sx * (W / 2 - 0.3),
                      0.95 if suv else 0.85, zz) @ rot_z(90), (28, 28, 32))
                B.add(frus_geo(8, 0.45, 0.45, 0.84), trans(sx * (W / 2 - 0.3), 0.95 if suv else 0.85, zz) @ rot_z(90),
                      (190, 194, 204))
            B.cbox(I4, (0.25, 0.12, 0.6), (sx * (W / 2 + 0.05), y0 + hb + 0.1, cf - 0.4), trim, ch=0.03)  # mirror
            if suv:      # side door seams + handles
                for zz in (1.2, -2.0):
                    B.cbox(I4, (0.05, hb + 1.8, 0.08), (sx * (W / 2 + 0.01), y0 + (hb + 1.8) / 2, zz), (15, 15, 18),
                           ch=0.01)
                    B.cbox(I4, (0.08, 0.12, 0.6), (sx * (W / 2 + 0.03), y0 + hb - 0.4, zz - 0.8), (170, 170, 180),
                           ch=0.02)
        B.cbox(I4, (W * 0.5, 0.5, 0.08), (0, y0 + hb - 0.6, L / 2 + 0.03), trim if not suv else (140, 140, 150),
               ch=0.03)
        tmp = []
        B.emit(tmp)
        _C[key] = tmp
    Mw = M if M is not None else trans(*pos) @ rot_y(yaw)
    for it in _C[key]:
        it2 = dict(it)
        it2['m'] = Mw @ it['m']
        out.append(it2)
    return out


def _lamp(out, x, z):
    g = G(items=out)
    g.cbox((1.2, 1.0, 1.2), (x, 0.5, z), (220, 216, 206), ch=0.1)
    g.strut((x, 1.0, z), (x, 18.0, z), 0.22, STEEL_D, n=6, r1=0.16)
    for s in (-1, 1):
        g.cbox((3.2, 0.3, 0.5), (x + s * 1.6, 18.0, z), STEEL_D, ch=0.05)
        g.cbox((1.4, 0.35, 0.9), (x + s * 3.0, 17.85, z), (250, 250, 236), ch=0.06, emit=0.5)


def _tree(out, x, z, s=1.0, seed=0):
    g = G(items=out)
    g.frus(6, 0.35 * s, 0.25 * s, 3.0 * s, (x, 1.5 * s, z), (130, 86, 52))
    r = _rng(seed, 77)
    for k in range(3):
        g.mesh(rock_geo(int(r.integers(0, 4)), 1, 0.12, (2.2 * s, 2.0 * s, 2.2 * s)),
               (x + r.uniform(-0.8, 0.8) * s, (3.8 + k * 1.3) * s, z + r.uniform(-0.8, 0.8) * s),
               [(70, 180, 80), (50, 150, 70), (110, 200, 80)][k])


def _facade(out):
    g = G(items=out)
    zf = Z1 + 0.45
    H = 14.0
    # main wall (outside face), left of and right of the entrance tower
    for (a, b) in ((X0 - 0.6, DOOR_X0 - 3.3), (DOOR_X1 + 3.3, X1 + 0.6)):
        c = (a + b) / 2
        g.cbox((b - a, H - DOOR_H, 0.6), (c, (H + DOOR_H) / 2, zf), WALL, ch=0.08)
        g.cbox((b - a, 1.0, 0.7), (c, 0.5, zf + 0.05), GREEN_D, ch=0.06)
        g.cbox((b - a + 0.2, 0.9, 0.9), (c, H - 0.2, zf + 0.1), GREEN, ch=0.1)
        g.cbox((b - a, 0.5, 0.8), (c, DOOR_H + 0.5, zf + 0.05), ORANGE, ch=0.06)
        n = max(1, int(round((b - a) / 5.0)))
        for i in range(n + 1):
            x = a + (b - a) * i / n
            g.cbox((0.5, DOOR_H - 1.0, 0.6), (x, (1.0 + DOOR_H) / 2, zf + 0.05), (70, 76, 90), ch=0.06)
    # window posters (outside, face +Z)
    posters = [('fresh', 'FRESH\nFRUIT', GREEN, WHITE), ('sale', 'BIG\nSALE', RED, YEL), ('milkp', 'MILK\n$2', BLUE,
               WHITE), ('banp2', 'BANANAS\n29c', YEL, RED_D), ('open', 'OPEN\n24H', ORANGE, WHITE)]
    for k, x in enumerate((-18.5, -12.0, -3.0, 17.0, 20.5)):
        key, txt, bg, fg = posters[k]
        out.append({'kind': 'box', 'size': (2.6, 3.4, 0.04), 'color': WALL_D, 'bevel': False, 'cast': False,
                    'm': trans(x, 3.6, zf + 0.32), 'tex': {'front': _poster(('ext', key), txt, bg, fg)},
                    'tex_key': ('gro', 'ext', key)})   # box: the back reads blank from inside (no mirrored text)
    # entrance tower + big GROCERY sign
    xc = (DOOR_X0 + DOOR_X1) / 2
    g.cbox((DOOR_X1 - DOOR_X0 + 7.0, 18.0 - DOOR_H - 0.4, 1.2), (xc, (18.0 + DOOR_H + 0.4) / 2, zf + 0.3), RED,
           ch=0.15)
    g.cbox((DOOR_X1 - DOOR_X0 + 7.6, 0.6, 1.6), (xc, 18.1, zf + 0.3), RED_D, ch=0.1)
    for s in (-1, 1):
        g.cbox((0.9, 18.0, 1.4), (xc + s * (DOOR_X1 - DOOR_X0 + 6.6) / 2, 9.0, zf + 0.3), RED_D, ch=0.12)
    g.cbox((12.0, 3.2, 0.4), (xc, 14.6, zf + 1.0), WHITE, ch=0.15)
    _quad(out, (11.6, 2.9), trans(xc, 14.6, zf + 1.22), _sign('groc', 'GROCERY', WHITE, RED, W=1024, H=256,
          outline=YEL), 'groc', emit=0.25)
    # canopy over the doors
    g.cbox((DOOR_X1 - DOOR_X0 + 7.0, 0.6, 3.2), (xc, 9.6, zf + 1.7), GREEN, ch=0.12)
    for i in range(10):
        g.cbox(((DOOR_X1 - DOOR_X0 + 7.0) / 10, 0.9, 0.3), (DOOR_X0 - 3.5 + (i + 0.5) * 1.3, 9.1, zf + 3.25),
               WHITE if i % 2 else GREEN, ch=0.04)
    # roofline parapet behind
    g.cbox((X1 - X0 + 2, 1.5, 46.0), (0, H + 0.2, -9.0), (200, 196, 186), ch=0.1, cast=False)


def _lot(out):
    g = G(items=out)
    # asphalt + sidewalk + curb
    g.box((240, 0.2, 150), (0, -0.1, 95), ASPH, cast=False)
    wt = _walk_tex()
    for x in np.arange(-48, 48, 8.0):
        out.append({'kind': 'box', 'size': (8.0, SIDEWALK_Y, CURB_Z - Z1 - 0.4), 'color': (214, 210, 200),
                    'bevel': False, 'm': trans(x + 4.0, SIDEWALK_Y / 2, (Z1 + 0.4 + CURB_Z) / 2), 'cast': False,
                    'tex': {'top': wt}, 'tex_key': ('gro', 'walk')})
    g.cbox((96, SIDEWALK_Y + 0.05, 0.6), (0, (SIDEWALK_Y + 0.05) / 2, CURB_Z), (236, 232, 222), ch=0.08, cast=False)
    g.cbox((22, SIDEWALK_Y + 0.07, 0.62), (9, (SIDEWALK_Y + 0.07) / 2, CURB_Z + 0.01), RED, ch=0.08, cast=False)
    # bollards
    for x in (1.0, 3.5):
        g.frus(8, 0.35, 0.35, 2.6, (x, SIDEWALK_Y + 1.3, CURB_Z - 1.2), YEL)
        g.frus(8, 0.36, 0.0, 0.4, (x, SIDEWALK_Y + 2.8, CURB_Z - 1.2), YEL)
    # planters with shrubs along the facade
    for x in (-17.0, -7.0):
        g.cbox((4.0, 1.4, 2.0), (x, SIDEWALK_Y + 0.7, Z1 + 1.8), (200, 120, 80), ch=0.1)
        g.mesh(rock_geo(2, 1, 0.12, (1.9, 1.0, 0.9)), (x, SIDEWALK_Y + 1.9, Z1 + 1.8), (60, 170, 80))
    # painted lines: fire-lane hatch, stall rows
    B = Bucket(('gro_lines',), (0, 0.02, 45))
    for x in np.arange(-56.0, 57.0, 7.0):
        for (za, zb) in ((33.0, 45.0), (58.0, 70.0)):
            B.cbox(I4, (0.3, 0.04, zb - za), (x, 0.02, (za + zb) / 2), PAINT, ch=0.01)
    for z in (45.0, 58.0):
        B.cbox(I4, (113.0, 0.04, 0.3), (0, 0.02, z), PAINT, ch=0.01)
    for i in range(10):                                       # crosswalk to the door
        B.cbox(I4, (0.9, 0.04, 11.0), (4.5 + i * 1.0 * 1.0 + (i * 0.0), 0.02, 26.5), PAINT if i % 2 == 0 else ASPH,
               ch=0.01)
    for x in np.arange(-40, 40, 6.0):                         # lane arrows hint: dashes down the drive lane
        if 2 < x < 16:
            continue
        B.cbox(I4, (2.6, 0.04, 0.3), (x, 0.02, 27.0), (250, 220, 70), ch=0.01)
    B.emit(out, cast=False)
    # parked cars
    r = _rng(5, 5)
    spots = [(-52.5, 39), (-45.5, 39), (-31.5, 39), (-24.5, 39), (-10.5, 39), (24.5, 39), (31.5, 39), (45.5, 39),
             (-38.5, 64), (-17.5, 64), (-3.5, 64), (10.5, 64), (17.5, 64), (38.5, 64), (52.5, 64)]
    for i, (x, z) in enumerate(spots):
        yaw = 180.0 if z < 50 else 0.0
        col = CAR_COLS[i % len(CAR_COLS)]
        out += car_items((x, 0, z + r.uniform(-0.6, 0.6)), yaw + r.uniform(-4, 4), col,
                         kind='suv' if i % 5 == 3 else 'sedan')
    # cart corral (in a stall at x -3.5, row 1) with carts
    cx, cz = -3.5, 39.0
    for s in (-1, 1):
        g.cbox((0.25, 3.2, 11.0), (cx + s * 2.4, 1.6, cz), STEEL, ch=0.05)
        g.cbox((0.3, 0.3, 11.2), (cx + s * 2.4, 3.3, cz), BLUE, ch=0.06)
    g.cbox((5.0, 0.3, 0.3), (cx, 3.3, cz + 5.5), BLUE, ch=0.06)
    g.cbox((4.4, 1.4, 0.2), (cx, 4.3, cz + 5.5), BLUE, ch=0.06)
    _quad(out, (4.0, 1.1), trans(cx, 4.3, cz + 5.62), _sign('carts', 'CARTS', BLUE, WHITE, W=384, H=110), 'carts')
    _quad(out, (4.0, 1.1), trans(cx, 4.3, cz + 5.38) @ rot_y(180), _sign('carts', 'CARTS', BLUE, WHITE, W=384, H=110),
          'carts')
    B = Bucket(('gro_carts', 'corral'), (cx, 1.6, cz))
    for i in range(5):
        cart_geo_items(B, trans(cx, 0, cz - 3.5 + i * 1.0) @ rot_y(180.0))
    B.emit(out)
    # a stray cart near the doors
    B = Bucket(('gro_carts', 'stray'), (17.5, 1.6, 24.0))
    cart_geo_items(B, trans(17.5, 0, 24.0) @ rot_y(-35))
    B.emit(out)
    # lamps + tree islands
    for x in (-35.0, 0.0, 35.0):
        _lamp(out, x, 51.5)
    for i, x in enumerate((-60.0, -28.0, 28.0, 60.0)):
        g.cbox((5.0, 0.6, 12.0), (x, 0.3, 51.5), (210, 206, 196), ch=0.1)
        _tree(out, x, 51.5, 1.3, seed=i)
    # backdrop: road + low hills + far trees + other shops
    g.box((240, 0.05, 6), (0, 0.02, 80), (70, 74, 86), cast=False)
    for x in np.arange(-100, 101, 10):
        g.box((4, 0.06, 0.3), (x, 0.04, 80), YEL, cast=False)
    for i in range(14):
        r2 = _rng(99, i)
        _tree(out, -95 + i * 15 + r2.uniform(-4, 4), 90 + r2.uniform(0, 6), r2.uniform(1.4, 2.0), seed=40 + i)
    for i in range(6):
        r2 = _rng(98, i)
        h = r2.uniform(8, 16)
        g.cbox((20, h, 10), (-90 + i * 36, h / 2, 112), CAR_COLS[i % 7], ch=0.3, cast=False)
        g.cbox((21, 1.2, 11), (-90 + i * 36, h + 0.6, 112), WHITE, ch=0.2, cast=False)
    for i in range(8):
        g.mesh(rock_geo(i % 4, 1, 0.1, (40, 14, 18)), (-150 + i * 45, -3, 150), (120, 200, 120), cast=False)


# ================================================================ static caches + culling
def _bounds(items):
    C = np.zeros((len(items), 3))
    R = np.zeros(len(items))
    for i, it in enumerate(items):
        m = it.get('m')
        if m is not None:
            m = np.asarray(m, float)
            c = m[:3, 3]
            sc = float(np.max(np.linalg.norm(m[:3, :3], axis=0)))
        else:
            c = np.asarray(it.get('pos', (0, 0, 0)), float)
            sc = 1.0
        k = it['kind']
        if k == 'mesh':
            V = np.asarray(it['verts'], float)
            lo, hi = V.min(0), V.max(0)
            cl = (lo + hi) / 2
            if m is not None:
                c = (m @ np.r_[cl, 1.0])[:3]
            r = float(np.linalg.norm(hi - lo)) / 2 * sc
        elif k in ('box',):
            r = float(np.linalg.norm(it['size'])) / 2 * sc
        elif k == 'quad':
            s = it['size']
            r = float(np.hypot(*s) if isinstance(s, (tuple, list)) else s) / 2 * sc
        else:
            r = 6.0
        C[i] = c
        R[i] = r
    return C, R


def _build():
    if 'ins' in _C:
        return
    ins = []
    _shell(ins)
    for it in ins:
        it['shell'] = True
    for i, x in enumerate(GOND_X):
        _gondola(ins, x, i)
    _wall_shelf(ins)
    _fridge(ins)
    _banana_stand(ins)
    _produce(ins)
    _checkouts(ins)
    _entrance_in(ins)
    outs = []
    _facade(outs)
    _lot(outs)
    _C['ins'], _C['outs'] = ins, outs
    _C['ins_b'], _C['outs_b'] = _bounds(ins), _bounds(outs)


def _cam_keep(bounds, cam, aspect=1080 / 1920, far=400.0):
    C, R = bounds
    eye = np.asarray(cam['pos'], float)
    tgt = np.asarray(cam['target'], float)
    f = tgt - eye
    f /= np.linalg.norm(f)
    up0 = np.array([0, 1.0, 0])
    rt = np.cross(f, up0)
    rt /= np.linalg.norm(rt) + 1e-9
    up = np.cross(rt, f)
    d = C - eye
    z = d @ f
    x = d @ rt
    y = d @ up
    tv = math.tan(math.radians(cam.get('fov', 40.0)) / 2) * 1.08
    th = tv * aspect
    return ((z > -R) & (z < far + R) & (np.abs(x) <= z * th + R * math.sqrt(1 + th * th)) &
            (np.abs(y) <= z * tv + R * math.sqrt(1 + tv * tv)))


def cull(items, cam, aspect=1080 / 1920):
    """Frustum-cull any item list for a camera (bounds computed on the fly)."""
    keep = _cam_keep(_bounds(items), cam, aspect)
    return [it for it, k in zip(items, keep) if k]


def _static_for(which, cam):
    _build()
    items, b = _C[which], _C[which + '_b']
    if cam is None:
        return list(items)
    keep = _cam_keep(b, cam)
    return [it for it, k in zip(items, keep) if k]


def grocery_items(t=0.0, doors=0.0, t_crash=None, cam=None, outside=True, ceiling=True):
    """Supermarket interior. doors = 0..1 (use doors_k). t_crash = absolute time of the yogurt-fridge impact.
    cam = the frame's camera dict -> frustum culled (recommended). outside=True adds the parking lot (seen
    through the glass doors / windows)."""
    items = _static_for('ins', cam)
    if not ceiling:
        items = [it for it in items if not it.get('ceiling')]
    if t_crash is not None and t >= t_crash:
        items = [it for it in items if it.get('yogdoor') != GROCERY['impact_door']]
        items += yogurt_burst(t - t_crash)
    items += doors_items(doors)
    if outside:
        items += _static_for('outs', cam)
    return items


def _zc(it):
    m = it.get('m')
    return float(np.asarray(m)[2, 3]) if m is not None else float(it.get('pos', (0, 0, 0))[2])


def parking_items(t=0.0, doors=0.0, cam=None, inside=True):
    """Exterior: store front (GROCERY sign, glass doors, canopy), sidewalk, parking lot, cars, cart corral."""
    items = _static_for('outs', cam)
    items += doors_items(doors)
    if inside:      # the store seen through the glass: shell + the front half only (cheap)
        items += [it for it in _static_for('ins', cam) if it.get('shell') or _zc(it) > -9.0]
    return items


# ================================================================ looks
SKY = {'top': (70, 150, 240), 'horizon': (200, 232, 255), 'bottom': (120, 130, 150)}
LIGHT_IN = {'dir': (0.15, -1.0, 0.3), 'ambient': 0.74, 'key': 0.34, 'color': (255, 252, 240),
            'ambient_color': (246, 250, 255)}
POST_IN = {'bloom': 0.38, 'vignette': 0.18, 'grade': (252, 252, 248), 'saturation': 1.18}
LIGHT_OUT = {'dir': (-0.45, -1.0, 0.55), 'ambient': 0.62, 'key': 0.5, 'color': (255, 244, 214),
             'ambient_color': (220, 236, 255)}
POST_OUT = {'bloom': 0.3, 'vignette': 0.2, 'grade': (255, 250, 240), 'saturation': 1.16}
FOG_OUT = {'color': (200, 230, 255), 'start': 70.0, 'end': 240.0, 'max': 0.5}


def grocery_look(center=None, radius=11, strength=None):
    return {'sky': dict(SKY), 'light': dict(LIGHT_IN), 'post': dict(POST_IN),
            'shadows': {'strength': 0.28 if strength is None else strength, 'radius': radius, 'soft': 1.3,
                        'center': tuple(center) if center is not None else GROCERY['aisle_mid']}}


def parking_look(center=None, radius=40, strength=None):
    return {'sky': dict(SKY), 'light': dict(LIGHT_OUT), 'post': dict(POST_OUT), 'fog': dict(FOG_OUT),
            'shadows': {'strength': 0.38 if strength is None else strength, 'radius': radius, 'soft': 1.1,
                        'center': tuple(center) if center is not None else PARKING['milo_exit']}}


# ================================================================ landmarks
GROCERY = {
    'milo_entry': (9.0, 0.0, 9.0), 'milo_entry_yaw': 180.0,      # just inside the doors, facing into the store
    'aisle': -5.5,                                               # x of the main aisle (aisle 3)
    'aisle_mid': (-5.5, 0.0, -11.5),
    'aisle_walk': ((-5.5, 0.0, 2.0), (-5.5, 0.0, -21.0)),       # walk path, yaw 180 (toward the dairy wall)
    'milo_dairy': (-5.0, 0.0, -22.2), 'milo_dairy_yaw': 200.0,   # aisle end, facing the biker
    'biker_spot': (-8.0, 0.0, -27.0), 'biker_yaw': 20.0,         # in front of the MILK doors
    'milk_door': (-9.0, 3.5, FR_ZG),
    'cop_spot': (3.5, 0.0, -22.2), 'cop_yaw': -110.0,            # faces Milo; spear direction = yaw 180 (-Z)
    'banana_guy_spot': (3.5, 0.0, -26.4), 'banana_guy_yaw': 90.0,  # faces the bananas (+X), fridge behind him
    'bananas': (5.8, 1.6, -25.0),
    'yogurt_fridge': (2.0, 3.5, FR_ZG),
    'impact': (3.5, 3.4, FR_ZG), 'impact_door': 11,              # door x 2..4 (index 11) loses its glass
    'missile': ((3.5, 2.4, -22.2), (3.5, 2.4, FR_ZG + 0.4)),     # cop -> fridge line (7.4 units), y = body height
    'doors': ((DOOR_X0 + DOOR_X1) / 2, 0.0, Z1 + 0.2),
    'checkout': (-12.0, 0.0, 5.5),
    'riot_area': ((-6.0, 0.0, -24.0), (12.0, 0.0, -14.0)),       # open floor for flailing shoppers
    'floor_y': 0.0, 'ceil_y': CEIL,
}
PARKING = {
    'doors': GROCERY['doors'],
    'milo_exit': (9.0, SIDEWALK_Y, 18.6), 'milo_exit_yaw': 0.0,  # on the sidewalk, facing the lot
    'exit_path': ((9.0, 0.0, 10.0), (9.0, SIDEWALK_Y, 18.6)),
    'suv_stop': (8.0, 0.0, 25.6), 'suv_yaw': 90.0,              # drives +X along the lane; door side faces the store
    'suv_path': ((-45.0, 0.0, 27.0), (8.0, 0.0, 25.6)),
    'suv_door': (8.0, 3.2, 22.8),                                # side door (store side)
    'sidewalk_y': SIDEWALK_Y, 'curb_z': CURB_Z,
    'corral': (-3.5, 0.0, 39.0),
}


# ================================================================ cameras
def aisle_cam(z, x=None, dist=9.0, height=5.6, fov=46):
    """Cam ahead of a walker at z in the aisle (walking -Z toward the dairy wall), looking back at him."""
    x = GROCERY['aisle'] if x is None else x
    return {'pos': (x + 0.6, height, z - dist), 'target': (x, 3.0, z + 2.0), 'fov': fov}


def missile_cam(k=0.5):
    """3/4 side track along the cop -> fridge spear line, k 0 (cop) .. 1 (fridge)."""
    a, b = (np.array(p, float) for p in GROCERY['missile'])
    p = a + (b - a) * _cl(k)
    return {'pos': (float(p[0]) - 9.5, 7.8, float(p[2]) + 4.5), 'target': (float(p[0]) + 0.5, 2.6, float(p[2]) - 1.0),
            'fov': 50}


_E = GROCERY['milo_entry']
_X = PARKING['milo_exit']
CAMS = {
    # S01
    'entrance': {'pos': (8.4, 5.0, -2.0), 'target': (9.0, 4.0, 10.0), 'fov': 44},
    'entrance_face': {'pos': (8.9, 4.8, 5.6), 'target': (9.0, 4.65, 9.0), 'fov': 30},
    # S02
    'aisle_walk': aisle_cam(-7.0),
    'aisle_wide': {'pos': (-5.2, 7.2, 1.0), 'target': (-5.8, 2.6, -26.0), 'fov': 50},
    'two_shot': {'pos': (-4.4, 6.3, -14.0), 'target': (-7.0, 3.8, -26.5), 'fov': 46},
    'biker_close': {'pos': (-6.3, 6.6, -20.2), 'target': (-8.0, 6.1, -27.0), 'fov': 38},
    # S03
    'milo_face': {'pos': (-5.6, 4.8, -25.4), 'target': (-5.0, 4.6, -22.2), 'fov': 34},
    'cop_medium': {'pos': (0.8, 5.0, -15.2), 'target': (3.4, 3.5, -23.0), 'fov': 42},
    'missile': missile_cam(0.5),
    'yogurt_impact': {'pos': (-0.6, 4.4, -21.9), 'target': (3.2, 3.0, -29.5), 'fov': 50},
    # S04
    'riot_wide': {'pos': (19.0, 10.0, -3.0), 'target': (-2.0, 1.5, -25.0), 'fov': 60},
    'door_inside': {'pos': (5.5, 5.0, -1.0), 'target': (9.0, 3.6, 14.0), 'fov': 50},
    'door_exit': {'pos': (13.0, 3.4, 37.0), 'target': (9.0, 7.0, 15.0), 'fov': 44},
    'tape_close': {'pos': (_X[0] + 0.5, _X[1] + 4.7, _X[2] + 3.6), 'target': (_X[0], _X[1] + 4.3, _X[2]),
                   'fov': 36},
    'parking_low': {'pos': (_X[0] + 1.8, 0.8, _X[2] + 8.6), 'target': (_X[0], 7.2, _X[2] - 1.5), 'fov': 54},
    'suv_two': {'pos': (25.0, 4.6, 15.4), 'target': (10.6, 3.4, 21.0), 'fov': 50},
    'parking_wide': {'pos': (-6.0, 14.0, 62.0), 'target': (8.0, 4.0, 18.0), 'fov': 50},
}


if __name__ == '__main__':
    import time
    t0 = time.time()
    a = grocery_items(0.3)
    print('grocery', len(a), f'{time.time() - t0:.2f}s')
    for k, c in CAMS.items():
        print(k, len(grocery_items(0.3, cam=c)))
