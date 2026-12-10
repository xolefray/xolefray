"""set_heist.py - HEIST film S01-S04: GAMER CORNER (dark bedroom, glowing monitor), JEWELRY STORE (night exterior
with a kickable glass door + bright white/teal showroom), NIGHT STREET (sidewalk run) and the fast-food BACK LOT
(red dumpster spot, tiny-bush spot on a grass island, open sky for a helicopter).  Low-poly, flat-shaded faceted
geometry merged per colour (set_court.Kit) in chunks with bounding spheres, culled by the camera.  No brands: the
only sign text is "JEWELRY".  API digest: briefs/API_HEIST_street.md.

CONTRACT
    gamer_items(t=0, cam=None)                     / gamer_look(t=0)            monitor glow (cyan key + magenta fill)
    store_items(t=0, cam=None, door=0, alarm=0, hero_case=True, sale=True, beacon=True)
            interior + facade + night street outside (one place, the glass reads both ways).  door 0..1 = kicked
            door swing (inward; use door_k(t, t_kick)).  alarm 0..1 = red beacon sweep (beams + wall/floor washes).
            hero_case / sale / beacon = my stand-ins (False when props_hx supplies them).
    store_look(mode='inside'|'alarm'|'outside', t=0, alarm=1)
    door_open(k) -> door leaf items alone; door_k(t, t_kick) -> 0..~1.05 (snap, overshoot, settle 0.93)
    street_items(t=0, cam=None) / street_look(t=0)            sidewalk run; run_cam(s) tracking cam (s 0..1)
    lot_items(t=0, cam=None, dumpster=True, bush=True, spot=0) / lot_look(mode='night'|'spot', t=0)
    HEIST landmarks, CAMS (every beat S01 b1 .. S04 b1).
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, trans, rot_x, rot_y, rot_z
import set_launch as SL
import set_court as SC
import set_restaurant as SR

Kit, text_img, rng, mix, sh, cl, ss, tex, c4, font = (SC.Kit, SC.text_img, SC.rng, SC.mix, SC.sh, SC.cl, SC.ss,
                                                      SC.tex, SC.c4, SC.font)
sprite = SL.sprite
fq = SC.flat_quad
I4 = np.eye(4)
_Chunks, _gather, _visible = SR._Chunks, SR._gather, SR._visible

# world offsets of the four places (they never share a frame)
GO = (-400.0, 0.0, 0.0)      # gamer corner
SO = (0.0, 0.0, 0.0)         # jewelry store
TO = (400.0, 0.0, 0.0)       # night street
LO = (800.0, 0.0, 0.0)       # fast-food back lot

# ================================================================ palette
INK = (24, 24, 34)
WHITE = (248, 250, 252)
WHITE_D = (220, 228, 234)
TEAL = (26, 168, 170)
TEAL_D = (14, 116, 124)
TEAL_L = (120, 226, 222)
GOLD = (246, 196, 62)
GOLD_D = (196, 140, 36)
CHROME = (206, 214, 226)
GLASS = (190, 236, 250)
PLUM = (78, 46, 104)
PLUM_D = (52, 30, 74)
NAVY = (26, 28, 58)
MAG = (255, 50, 190)
CYAN = (40, 220, 255)
LIME = (130, 255, 60)
F_RED = (222, 46, 38)
F_RED_D = (170, 30, 28)
F_YEL = (255, 192, 36)
F_YEL_D = (226, 156, 24)
GRASS = (70, 170, 70)
GRASS_D = (50, 132, 56)
SIDEWALK = (118, 120, 140)
CURB = (156, 158, 172)
ASPH = (52, 56, 74)
POLE = (40, 44, 60)
SW_Y = 0.35
_C = {}


# ================================================================ helpers
def _o(p, off):
    return (p[0] + off[0], p[1] + off[1], p[2] + off[2])


def _place(items, off):
    if off == (0.0, 0.0, 0.0):
        return items
    T = trans(*off)
    out = []
    for it in items:
        it = dict(it)
        if 'm' in it:
            it['m'] = T @ np.asarray(it['m'], float)
        elif 'pos' in it:
            it['pos'] = _o(it['pos'], off)
        out.append(it)
    return out


def _decal(size, pos, img, key, alpha=0.4, col=None):
    return fq(size, pos, (0, -90, 0), img, key, blend='add', unlit=True, alpha=alpha, decal=True)


def _glow_img(col):
    return SL.P._radial('glow', col)


def _pool(pos, size, col, alpha):
    return fq((size, size), pos, (0, -90, 0), _glow_img(col), ('sl_glow', col), blend='add', unlit=True,
              alpha=alpha, decal=True)


def _wallglow(pos, size, yaw, col, alpha):
    return fq(size, pos, (yaw, 0, 0), _glow_img(col), ('sl_glow', col), blend='add', unlit=True, alpha=alpha)


def _lamp(k, out, x, z, y0=SW_Y, h=10.0, arm=1.4, ad=(0.0, 1.0)):
    """street lamp: pole at (x, z), arm toward ad (dx, dz), warm head + glow + ground pool."""
    k.frus(8, 0.22, 0.15, h, (x, y0 + h / 2, z), POLE)
    k.frus(8, 0.42, 0.42, 0.7, (x, y0 + 0.35, z), POLE)
    hx, hz = x + ad[0] * arm, z + ad[1] * arm
    k.strut((x, y0 + h - 0.3, z), (hx, y0 + h + 0.2, hz), 0.09, POLE, n=5)
    k.frus(8, 0.55, 0.22, 0.6, (hx, y0 + h + 0.1, hz), POLE)
    k.frus(8, 0.36, 0.36, 0.22, (hx, y0 + h - 0.28, hz), (255, 238, 190), emit=1.0, cast=False)
    out.append(sprite((hx, y0 + h - 0.5, hz), 3.4, (255, 214, 150), 0.6))
    out.append(_pool((hx, y0 + 0.03, hz), 9.0, (255, 206, 140), 0.32))


def _can(k, p, col, tip=0.0, yaw=0.0, crush=1.0):
    """energy-drink can (no logo: colour + white band + silver top)."""
    M = trans(*p) @ rot_y(yaw) @ rot_z(tip)
    k.frus(10, 0.19, 0.19 * crush, 0.56, (0, 0.28, 0), col, M=M)
    k.frus(10, 0.195, 0.195 * crush, 0.12, (0, 0.3, 0), WHITE, M=M)
    k.frus(10, 0.16 * crush, 0.14 * crush, 0.05, (0, 0.585, 0), CHROME, M=M)


def _plant(k, p, seed=0, s=1.0):
    x, y, z = p
    k.frus(8, 0.6 * s, 0.75 * s, 1.3 * s, (x, y + 0.65 * s, z), (236, 236, 240))
    r = rng(91, seed)
    for i in range(7):
        a = 2 * math.pi * i / 7 + r.uniform(0, 0.5)
        L = r.uniform(1.6, 2.4) * s
        tip = (x + math.sin(a) * L * 0.8, y + 1.3 * s + L * 0.9, z + math.cos(a) * L * 0.8)
        k.strut((x, y + 1.2 * s, z), tip, 0.22 * s, GRASS if i % 2 else GRASS_D, n=4, r1=0.04)


# ================================================================ textures
def _screen_img():
    """generic open-world crime game: neon city, road, red car, minimap + bars + 2 hollow stars. No text."""
    def f():
        W, H = 640, 368
        a = np.zeros((H, W, 4), np.uint8)
        y = np.linspace(0, 1, H)[:, None]
        top, hor = np.array((70, 30, 150), float), np.array((255, 120, 150), float)
        k = np.clip(y / 0.55, 0, 1) ** 1.4
        rgb = top * (1 - k[..., None]) + hor * k[..., None]
        a[..., :3] = np.broadcast_to(rgb, (H, W, 3)).astype(np.uint8)
        a[..., 3] = 255
        im = Image.fromarray(a, 'RGBA')
        d = ImageDraw.Draw(im)
        d.ellipse((440, 40, 520, 120), fill=c4((255, 230, 140)))
        r = rng(11, 2)
        hz = 200
        x = 0
        while x < W:
            bw = int(r.integers(30, 70))
            bh = int(r.integers(50, 160))
            c = [(40, 20, 90), (60, 26, 110), (30, 30, 80)][int(r.integers(0, 3))]
            d.rectangle((x, hz - bh, x + bw - 3, hz), fill=c4(c))
            for wy in range(hz - bh + 8, hz - 6, 14):
                for wx in range(x + 5, x + bw - 10, 10):
                    if r.random() < 0.5:
                        d.rectangle((wx, wy, wx + 4, wy + 6), fill=c4([CYAN, MAG, (255, 220, 120)][int(r.integers(0, 3))]))
            x += bw
        d.polygon([(0, H), (W, H), (W // 2 + 20, hz), (W // 2 - 20, hz)], fill=c4((50, 46, 80)))
        d.polygon([(0, hz), (W // 2 - 20, hz), (0, H)], fill=c4((40, 90, 80)))
        d.polygon([(W, hz), (W // 2 + 20, hz), (W, H)], fill=c4((40, 90, 80)))
        for i in range(6):
            t0, t1 = (i / 6) ** 1.8, ((i + 0.5) / 6) ** 1.8
            y0, y1 = hz + (H - hz) * t0, hz + (H - hz) * t1
            w0, w1 = 2 + 8 * t0, 2 + 8 * t1
            d.polygon([(W / 2 - w0, y0), (W / 2 + w0, y0), (W / 2 + w1, y1), (W / 2 - w1, y1)],
                      fill=c4((255, 220, 60)))
        # the player's red car from behind
        d.rounded_rectangle((260, 268, 380, 330), radius=10, fill=c4((230, 40, 50)))
        d.rounded_rectangle((280, 244, 360, 276), radius=8, fill=c4((150, 20, 34)))
        d.rectangle((268, 300, 290, 312), fill=c4((255, 240, 160)))
        d.rectangle((350, 300, 372, 312), fill=c4((255, 240, 160)))
        # HUD: minimap + bars + 2 stars
        d.ellipse((16, 250, 116, 350), fill=c4((20, 30, 40)), outline=c4(WHITE), width=4)
        d.line((30, 300, 102, 300), fill=c4((200, 200, 210)), width=5)
        d.line((66, 262, 66, 340), fill=c4((200, 200, 210)), width=5)
        d.polygon([(66, 290), (74, 308), (58, 308)], fill=c4((255, 255, 255)))
        d.rectangle((126, 318, 236, 330), fill=c4((40, 200, 80)))
        d.rectangle((126, 336, 206, 346), fill=c4((60, 140, 255)))
        for i in range(5):
            cx, cy = W - 30 - i * 34, 28
            pts = []
            for j in range(10):
                rr = 14 if j % 2 == 0 else 6
                aa = -math.pi / 2 + j * math.pi / 5
                pts.append((cx + rr * math.cos(aa), cy + rr * math.sin(aa)))
            if i < 2:
                d.polygon(pts, fill=c4((255, 220, 40)), outline=c4(INK))
            else:
                d.polygon(pts, outline=c4((255, 255, 255)))
        return im
    return tex('hx_screen', f)


def _side_screen_img():
    def f():
        W, H = 256, 320
        im = Image.new('RGBA', (W, H), c4((24, 20, 48)))
        d = ImageDraw.Draw(im)
        d.rectangle((10, 10, W - 10, 170), fill=c4((90, 40, 170)))
        d.ellipse((90, 50, 166, 126), fill=c4((255, 180, 120)))
        for i, y in enumerate(range(184, H - 10, 22)):
            d.rounded_rectangle((12, y, 12 + 60 + (i * 37) % 150, y + 12), radius=5,
                                fill=c4([CYAN, MAG, LIME, (255, 220, 120)][i % 4]))
        return im
    return tex('hx_side_screen', f)


def _poster_img(kind):
    def f():
        W, H = 256, 360
        bgs = {'planet': (40, 24, 90), 'swords': (190, 40, 50), 'racer': (255, 120, 60), 'pad': (20, 150, 160),
               'palm': (60, 20, 90)}
        im = Image.new('RGBA', (W, H), c4(bgs[kind]))
        d = ImageDraw.Draw(im)
        if kind == 'planet':
            r = rng(5, 1)
            for _ in range(40):
                x, y = int(r.integers(0, W)), int(r.integers(0, H))
                d.ellipse((x, y, x + 3, y + 3), fill=c4(WHITE))
            d.ellipse((58, 110, 198, 250), fill=c4((255, 140, 60)))
            d.ellipse((20, 160, 236, 200), outline=c4((255, 220, 120)), width=8)
        elif kind == 'swords':
            d.polygon([(128, 90), (200, 130), (190, 250), (128, 300), (66, 250), (56, 130)], fill=c4((240, 200, 70)))
            d.line((50, 70, 206, 300), fill=c4(WHITE), width=14)
            d.line((206, 70, 50, 300), fill=c4(WHITE), width=14)
        elif kind == 'racer':
            for i, c in enumerate([(255, 200, 60), (255, 140, 60), (240, 70, 110), (150, 40, 150)]):
                d.rectangle((0, 160 + i * 30, W, 190 + i * 30), fill=c4(c))
            d.ellipse((70, 60, 186, 176), fill=c4((255, 230, 120)))
            d.rounded_rectangle((40, 260, 220, 310), radius=16, fill=c4(INK))
            d.ellipse((60, 292, 100, 332), fill=c4((30, 30, 30)))
            d.ellipse((160, 292, 200, 332), fill=c4((30, 30, 30)))
        elif kind == 'pad':
            d.rounded_rectangle((40, 120, 216, 240), radius=50, fill=c4(INK))
            d.rectangle((70, 166, 110, 178), fill=c4(WHITE))
            d.rectangle((84, 152, 96, 192), fill=c4(WHITE))
            for (x, y, c) in ((170, 150, LIME), (190, 172, MAG), (150, 172, CYAN), (170, 192, (255, 220, 60))):
                d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=c4(c))
        elif kind == 'palm':
            d.ellipse((60, 90, 196, 226), fill=c4((255, 90, 170)))
            for i in range(5):
                d.rectangle((60, 150 + i * 16, 196, 156 + i * 16), fill=c4((60, 20, 90)))
            d.line((180, 340, 160, 120), fill=c4((20, 10, 30)), width=10)
            for a in range(0, 360, 60):
                d.line((160, 120, 160 + 70 * math.cos(math.radians(a)), 120 + 40 * math.sin(math.radians(a))),
                       fill=c4((20, 10, 30)), width=10)
        d.rectangle((0, 0, W - 1, H - 1), outline=c4(WHITE), width=6)
        return im
    return tex(('hx_poster', kind), f)


def _night_window_img():
    def f():
        W, H = 256, 320
        a = np.zeros((H, W, 4), np.uint8)
        y = np.linspace(0, 1, H)[:, None]
        rgb = np.array((20, 26, 80), float) * (1 - y[..., None]) + np.array((70, 60, 140), float) * y[..., None]
        a[..., :3] = np.broadcast_to(rgb, (H, W, 3)).astype(np.uint8)
        a[..., 3] = 255
        im = Image.fromarray(a, 'RGBA')
        d = ImageDraw.Draw(im)
        d.ellipse((160, 40, 210, 90), fill=c4((250, 246, 220)))
        r = rng(7, 7)
        x = 0
        while x < W:
            bw, bh = int(r.integers(30, 60)), int(r.integers(60, 160))
            d.rectangle((x, H - bh, x + bw - 4, H), fill=c4((26, 24, 56)))
            for wy in range(H - bh + 8, H - 8, 16):
                for wx in range(x + 6, x + bw - 10, 12):
                    if r.random() < 0.35:
                        d.rectangle((wx, wy, wx + 5, wy + 7), fill=c4((255, 210, 120)))
            x += bw
        d.rectangle((W // 2 - 4, 0, W // 2 + 4, H), fill=c4((30, 30, 40)))
        d.rectangle((0, H // 2 - 4, W, H // 2 + 4), fill=c4((30, 30, 40)))
        return im
    return tex('hx_nightwin', f)


def _tile_img():
    def f():
        W, H = 960, 960                      # 24 x 24 units, 40 px / unit, 2-unit tiles
        im = Image.new('RGBA', (W, H), c4(WHITE))
        d = ImageDraw.Draw(im)
        for j in range(12):
            for i in range(12):
                c = (246, 248, 250) if (i + j) % 2 else (226, 234, 240)
                d.rectangle((i * 80, j * 80, i * 80 + 79, j * 80 + 79), fill=c4(c))
        for i in range(13):
            d.line((i * 80, 0, i * 80, H), fill=c4((200, 210, 218)), width=2)
            d.line((0, i * 80, W, i * 80), fill=c4((200, 210, 218)), width=2)
        # teal border + diamond inlay in the middle
        d.rectangle((40, 40, W - 41, H - 41), outline=c4(TEAL), width=14)
        cx, cy = W // 2, int(H * 0.55)
        d.polygon([(cx, cy - 150), (cx + 110, cy), (cx, cy + 150), (cx - 110, cy)], outline=c4(TEAL), width=12)
        d.polygon([(cx, cy - 70), (cx + 50, cy), (cx, cy + 70), (cx - 50, cy)], fill=c4(TEAL_L))
        return im
    return tex('hx_tiles', f)


def _sign_img():
    def f():
        W, H = 1280, 256
        im = Image.new('RGBA', (W, H), c4(NAVY))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((8, 8, W - 9, H - 9), radius=28, outline=c4(GOLD), width=10)
        d.text((W / 2, H / 2 + 6), 'JEWELRY', font=font(176), fill=c4((255, 222, 110)), anchor='mm')
        for x in (120, W - 120):
            y = H / 2
            d.polygon([(x - 50, y - 16), (x - 28, y - 40), (x + 28, y - 40), (x + 50, y - 16), (x, y + 44)],
                      fill=c4((120, 236, 255)))
            d.polygon([(x - 50, y - 16), (x + 50, y - 16), (x, y + 44)], fill=c4((70, 200, 240)))
        return im
    return tex('hx_sign', f)


def _blade_img():
    """vertical blade sign: JEWELRY stacked top to bottom (the only text in the film's sets)."""
    def f():
        W, H = 220, 1000
        im = Image.new('RGBA', (W, H), c4(NAVY))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((6, 6, W - 7, H - 7), radius=24, outline=c4(GOLD), width=9)
        fn = font(118)
        for i, ch in enumerate('JEWELRY'):
            d.text((W / 2, 150 + i * 118), ch, font=fn, fill=c4((255, 222, 110)), anchor='mm')
        x, y = W / 2, 52
        d.polygon([(x - 40, y - 8), (x - 22, y - 28), (x + 22, y - 28), (x + 40, y - 8), (x, y + 34)],
                  fill=c4((120, 236, 255)))
        return im
    return tex('hx_blade', f)


def _shutter_img():
    def f():
        W, H = 256, 256
        im = Image.new('RGBA', (W, H), c4((150, 154, 166)))
        d = ImageDraw.Draw(im)
        for y in range(0, H, 16):
            d.rectangle((0, y, W, y + 5), fill=c4((112, 116, 130)))
            d.line((0, y + 14, W, y + 14), fill=c4((184, 188, 198)), width=2)
        d.rectangle((W // 2 - 20, H - 20, W // 2 + 20, H - 8), fill=c4((80, 84, 96)))
        return im
    return tex('hx_shutter', f)


def _shopwin_img(seed):
    """lit shop window with simple goods silhouettes (no text)."""
    def f():
        W, H = 320, 200
        r = rng(13, seed)
        bg = [(255, 214, 150), (190, 236, 255), (255, 190, 210), (210, 255, 190)][seed % 4]
        im = Image.new('RGBA', (W, H), c4(bg))
        d = ImageDraw.Draw(im)
        for sy in (70, 140):
            d.rectangle((0, sy, W, sy + 8), fill=c4(sh(bg, 0.6)))
            x = 10
            while x < W - 20:
                w = int(r.integers(14, 34))
                h = int(r.integers(20, 52))
                col = [(220, 60, 60), (60, 120, 220), (250, 190, 40), (90, 180, 90), (170, 80, 200)][int(r.integers(0, 5))]
                d.rectangle((x, sy - h, x + w, sy), fill=c4(col))
                x += w + int(r.integers(4, 12))
        return im
    return tex(('hx_shopwin', seed), f)


def _asph_lot_img():
    def f():
        W, H = 1280, 800                 # 64 x 40 units, 20 px/unit, x -32..32, z -8..32 (local lot)
        im = Image.new('RGBA', (W, H), c4(ASPH))
        d = ImageDraw.Draw(im)
        r = rng(17, 4)
        for _ in range(160):
            x, y = int(r.integers(0, W)), int(r.integers(0, H))
            d.ellipse((x, y, x + 6, y + 4), fill=c4(sh(ASPH, r.uniform(0.85, 1.15))))
        # parking stalls along the left (x -30..-14), lane arrows along the drive-thru lane (z -1.5)
        for i in range(5):
            x = 40 + i * 70
            d.rectangle((x, 300, x + 4, 520), fill=c4((236, 236, 240)))
        for i in range(4):
            x = 500 + i * 150
            y = 160
            d.polygon([(x, y - 10), (x + 50, y - 10), (x + 50, y - 26), (x + 84, y), (x + 50, y + 26), (x + 50, y + 10),
                       (x, y + 10)], fill=c4((240, 220, 80)))
        d.rectangle((0, 214, W, 220), fill=c4((240, 220, 80)))
        # oil stains
        for (x, y) in ((260, 230), (700, 380), (930, 600)):
            d.ellipse((x, y, x + 60, y + 30), fill=c4((40, 42, 56)))
        return im
    return tex('hx_lot', f)


def _grass_img():
    def f():
        W, H = 160, 100
        im = Image.new('RGBA', (W, H), c4(GRASS))
        d = ImageDraw.Draw(im)
        r = rng(19, 1)
        for _ in range(120):
            x, y = int(r.integers(0, W)), int(r.integers(0, H))
            d.line((x, y, x + 1, y - 4), fill=c4(GRASS_D if r.random() < 0.5 else (96, 196, 86)), width=2)
        return im
    return tex('hx_grass', f)


def _brick_img(col, key):
    def f():
        W, H = 256, 256
        im = Image.new('RGBA', (W, H), c4(col))
        d = ImageDraw.Draw(im)
        for j, y in enumerate(range(0, H, 21)):
            d.line((0, y, W, y), fill=c4(sh(col, 0.78)), width=3)
            for x in range((j % 2) * 26, W, 52):
                d.line((x, y, x, y + 21), fill=c4(sh(col, 0.78)), width=3)
        return im
    return tex(('hx_brick', key), f)


# ================================================================ GAMER CORNER (local coords, offset GO)
G_SEAT = (0.0, 0.0, -0.4)            # gamer chair centre (facing -Z, toward the monitor)
G_SEAT_Y = 1.95
G_MON = (0.0, 4.75, -5.3)            # monitor centre
G_DESK_Y = 2.75


def _g_room(k, out):
    X0, X1, Z0, Z1, C = -9.0, 9.0, -6.0, 9.0, 10.5
    k.cbox((X1 - X0, 0.2, Z1 - Z0), (0, -0.1, (Z0 + Z1) / 2), (56, 58, 96), cast=False)
    k.frus(16, 3.4, 3.4, 0.06, (0.0, 0.03, -0.6), (104, 58, 150), cast=False)
    wall = (44, 46, 92)
    k.cbox((X1 - X0, C, 0.3), (0, C / 2, Z0 - 0.15), wall)
    k.cbox((0.3, C, Z1 - Z0), (X0 - 0.15, C / 2, (Z0 + Z1) / 2), sh(wall, 1.08))
    k.cbox((0.3, C, Z1 - Z0), (X1 + 0.15, C / 2, (Z0 + Z1) / 2), sh(wall, 1.08))
    k.cbox((X1 - X0, C, 0.3), (0, C / 2, Z1 + 0.15), sh(wall, 1.15))
    k.cbox((X1 - X0, 0.3, Z1 - Z0), (0, C + 0.15, (Z0 + Z1) / 2), (30, 30, 62), cast=False)
    for x0, z0, x1, z1 in ((X0, Z0 + 0.1, X1, Z0 + 0.1), (X0 + 0.1, Z0, X0 + 0.1, Z1), (X0, Z1 - 0.1, X1, Z1 - 0.1),
                           (X1 - 0.1, Z0, X1 - 0.1, Z1)):
        k.strut((x0, 0.3, z0), (x1, 0.3, z1), 0.12, (24, 24, 40), n=4)       # skirting
    # magenta LED cove along the ceiling + behind the desk
    k.cbox((X1 - X0 - 0.4, 0.14, 0.14), (0, C - 0.3, Z0 + 0.2), MAG, emit=1.0, cast=False)
    k.cbox((0.14, 0.14, Z1 - Z0 - 0.4), (X0 + 0.2, C - 0.3, (Z0 + Z1) / 2), MAG, emit=1.0, cast=False)
    k.cbox((0.14, 0.14, Z1 - Z0 - 0.4), (X1 - 0.2, C - 0.3, (Z0 + Z1) / 2), CYAN, emit=1.0, cast=False)
    out.append(_wallglow((0, C - 1.6, Z0 + 0.32), (18.0, 4.0), 0, MAG, 0.35))
    out.append(_wallglow((0, G_MON[1], Z0 + 0.34), (13.0, 8.0), 0, MAG, 0.55))
    # posters (left + rear walls), window with curtains (right wall), door (rear wall)
    for kind, (x, y, z), yaw in (('planet', (X0 + 0.17, 6.2, 1.0), 90), ('swords', (X0 + 0.17, 6.0, 5.4), 90),
                                 ('racer', (-1.6, 6.4, Z1 - 0.17), 180), ('pad', (2.4, 6.1, Z1 - 0.17), 180),
                                 ('palm', (X0 + 0.17, 5.8, -3.2), 90)):
        out.append(fq((2.4, 3.4), (x, y, z), (yaw, 0, 0), _poster_img(kind), ('hx_poster', kind), emit=0.25))
    out.append(fq((3.6, 4.4), (X1 - 0.17, 5.6, 1.5), (-90, 0, 0), _night_window_img(), 'hx_nightwin', emit=0.55))
    k.cbox((0.25, 4.8, 4.0), (X1 - 0.12, 5.6, 1.5), (60, 60, 80), cast=False)
    for s in (-1, 1):
        k.cbox((0.3, 6.4, 1.1), (X1 - 0.35, 5.0, 1.5 + s * 2.4), (90, 40, 110))
    k.cbox((3.2, 7.2, 0.2), (-5.4, 3.6, Z1 - 0.1), (70, 56, 96))
    k.frus(8, 0.14, 0.14, 0.3, (-4.2, 3.5, Z1 - 0.3), GOLD, rot=(0, 90, 0))
    k.cbox((3.0, 0.08, 0.1), (-5.4, 0.06, Z1 - 0.2), (255, 200, 120), emit=1.0, cast=False)
    # bed in the rear-right corner, messy blanket, clothes pile, pizza box
    k.cbox((5.2, 1.2, 7.0), (6.2, 0.6, 5.4), (60, 40, 50))
    k.cbox((5.0, 0.7, 6.8), (6.2, 1.5, 5.4), (230, 230, 240))
    for i, (x, z, s) in enumerate(((5.0, 4.6, 1.6), (6.8, 3.6, 1.5), (7.0, 5.8, 1.3), (5.6, 6.4, 1.2))):
        k.rock(40 + i, (x, 2.0, z), (s * 1.3, 0.6, s), (60, 90, 200) if i % 2 else (80, 110, 220))
    k.cbox((2.4, 0.6, 1.4), (6.4, 2.0, 8.2), WHITE)
    for i, (x, z) in enumerate(((-6.4, 3.6), (-5.6, 4.4), (-7.0, 4.6))):
        k.rock(50 + i, (x, 0.35, z), (1.0, 0.45, 0.8), [(40, 40, 50), (200, 60, 70), (60, 120, 200)][i])
    k.cbox((2.4, 0.18, 2.4), (3.6, 0.09, 2.6), (210, 170, 110), rot=(18, 0, 0))
    k.cbox((2.4, 0.18, 2.4), (3.6, 1.1, 1.55), (220, 180, 120), rot=(18, 70, 0))


def _g_desk(k, out):
    y = G_DESK_Y
    k.cbox((9.6, 0.22, 3.0), (0, y - 0.11, -4.6), (30, 30, 40))
    k.cbox((9.6, 0.12, 0.14), (0, y - 0.2, -3.08), MAG, emit=1.0, cast=False)
    for x in (-4.5, 4.5):
        k.cbox((0.3, y - 0.22, 2.6), (x, (y - 0.22) / 2, -4.6), (22, 22, 30))
    k.cbox((2.4, 2.0, 2.4), (-3.0, 1.0, -4.6), (36, 36, 48))
    # big monitor + stand
    mx, my, mz = G_MON
    k.cbox((5.8, 3.4, 0.26), (mx, my, mz - 0.05), (16, 16, 22))
    k.cbox((0.5, 1.6, 0.3), (mx, y + 0.8, mz - 0.25), (30, 30, 40))
    k.cbox((2.0, 0.12, 1.2), (mx, y + 0.06, mz + 0.1), (30, 30, 40))
    out.append(fq((5.5, 3.12), (mx, my, mz + 0.1), (0, 0, 0), _screen_img(), 'hx_screen', unlit=True, emit=1.0))
    out.append(sprite((mx, my, mz + 0.6), 9.0, (110, 170, 255), 0.35))
    # side monitor (angled)
    M = trans(-4.6, 4.4, -4.9) @ rot_y(28)
    k.cbox((2.4, 2.9, 0.2), (0, 0, -0.05), (16, 16, 22), M=M)
    out.append(fq((2.2, 2.7), (0, 0, 0), (0, 0, 0), _side_screen_img(), 'hx_side_screen', unlit=True, emit=1.0))
    out[-1]['m'] = M @ trans(0, 0, 0.07)
    k.cbox((0.3, 1.4, 0.3), (-4.6, y + 0.7, -5.2), (30, 30, 40))
    # keyboard (rainbow keys), mouse, headset stand
    k.cbox((2.8, 0.14, 0.9), (0.2, y + 0.07, -3.9), (20, 20, 26))
    for i, col in enumerate((MAG, (160, 80, 255), CYAN, LIME, (255, 220, 60), (255, 120, 60))):
        k.cbox((0.42, 0.06, 0.7), (-1.0 + i * 0.47, y + 0.16, -3.9), col, emit=0.9, cast=False)
    k.rock(60, (2.3, y + 0.12, -3.85), (0.32, 0.16, 0.48), (20, 20, 26))
    k.cbox((0.12, 0.04, 0.2), (2.3, y + 0.25, -3.75), CYAN, emit=1.0, cast=False)
    k.frus(8, 0.4, 0.4, 0.08, (3.3, y + 0.04, -5.0), (30, 30, 40))
    k.frus(6, 0.06, 0.06, 1.4, (3.3, y + 0.74, -5.0), (30, 30, 40))
    k.frus(12, 0.6, 0.6, 0.24, (3.3, y + 1.45, -5.0), (40, 40, 52), rot=(0, 0, 90))
    # cans: a wobbly tower on the right, strays, crushed ones on the floor
    cols = (LIME, CYAN, MAG)
    i = 0
    for row, n in enumerate((3, 2, 1)):
        for j in range(n):
            _can(k, (3.6 + (j - (n - 1) / 2) * 0.4, y + row * 0.6, -3.7), cols[i % 3])
            i += 1
    for j, (x, z) in enumerate(((-1.8, -3.5), (-2.4, -4.0), (1.4, -3.4), (-3.6, -3.6))):
        _can(k, (x, y, z), cols[(j + 1) % 3])
    for j, (x, z, a) in enumerate(((1.6, -1.8, 20), (-2.2, 0.8, 70), (2.6, 0.6, 140), (-1.0, -2.6, 200),
                                   (3.2, -2.4, 300))):
        _can(k, (x, 0.19, z), cols[j % 3], tip=90, yaw=a, crush=0.75)


def _g_chair(k, out):
    x, _, z = G_SEAT
    M = trans(x, 0, z) @ rot_y(180)                 # local +Z = sitter forward
    blk, acc = (28, 28, 36), MAG
    k.cbox((2.0, 0.4, 2.0), (0, G_SEAT_Y - 0.2, 0.0), blk, ch=0.12, M=M)
    k.cbox((0.3, 0.3, 1.9), (-0.95, G_SEAT_Y + 0.05, 0.0), acc, ch=0.08, M=M)
    k.cbox((0.3, 0.3, 1.9), (0.95, G_SEAT_Y + 0.05, 0.0), acc, ch=0.08, M=M)
    B = M @ trans(0, G_SEAT_Y + 0.1, -0.95) @ rot_x(-10)
    k.cbox((2.0, 4.0, 0.38), (0, 2.0, 0), blk, ch=0.14, M=B)
    k.cbox((0.42, 3.8, 0.42), (-0.9, 1.95, 0.02), acc, ch=0.1, M=B)
    k.cbox((0.42, 3.8, 0.42), (0.9, 1.95, 0.02), acc, ch=0.1, M=B)
    k.cbox((1.0, 0.5, 0.3), (0, 3.55, 0.25), acc, ch=0.1, M=B)
    for s in (-1, 1):
        k.cbox((0.2, 0.9, 0.2), (s * 1.15, G_SEAT_Y + 0.35, 0.1), blk, M=M)
        k.cbox((0.36, 0.16, 1.2), (s * 1.15, G_SEAT_Y + 0.85, 0.15), blk, ch=0.05, M=M)
    k.frus(8, 0.16, 0.16, G_SEAT_Y - 0.6, (0, (G_SEAT_Y - 0.6) / 2 + 0.3, 0), CHROME, M=M)
    for i in range(5):
        a = 2 * math.pi * i / 5
        k.strut((0, 0.3, 0), (math.sin(a) * 1.1, 0.25, math.cos(a) * 1.1), 0.1, blk, n=4, M=M)
        k.frus(6, 0.14, 0.14, 0.2, (math.sin(a) * 1.1, 0.12, math.cos(a) * 1.1), INK, M=M)


def _gamer_static():
    if 'gamer' in _C:
        return _C['gamer']
    ch = _Chunks()

    def kit(name, fn):
        k = Kit('hxg_' + name)
        out = []
        fn(k, out)
        ch.add(_place(k.build() + out, GO))
    kit('room', _g_room)
    kit('desk', _g_desk)
    kit('chair', _g_chair)
    _C['gamer'] = ch.list
    return ch.list


def gamer_items(t=0.0, cam=None):
    out = _gather(_gamer_static(), cam)
    fl = 0.85 + 0.15 * math.sin(t * 9.0) * math.sin(t * 3.3 + 1.0)     # screen flicker
    out.append(sprite(_o((0, 4.5, -3.6), GO), 7.0, (80, 140, 255), 0.22 * fl))
    return out


def gamer_look(t=0.0):
    fl = 0.95 + 0.05 * math.sin(t * 9.0)
    return {'sky': (10, 10, 24),
            'light': {'dir': (0.22, -0.3, 1.0), 'ambient': 0.38, 'key': 0.95 * fl, 'color': (60, 186, 255),
                      'ambient_color': (236, 70, 214)},
            'shadows': {'strength': 0.3, 'radius': 12, 'soft': 1.4, 'center': _o((0, 0, -1.5), GO)},
            'post': {'bloom': 0.42, 'vignette': 0.38, 'grade': (240, 238, 255), 'saturation': 1.32}}


# ================================================================ JEWELRY STORE (world coords, offset SO = 0)
X0, X1, Z0, ZF, CEIL = -12.0, 12.0, -14.0, 10.0, 11.0
DOOR_W, DOOR_H = 3.6, 7.6
WIN_Y0, WIN_Y1 = 0.9, 8.2
HERO_CASE = (0.0, 0.0, -1.6)
CASE_TOP = 2.5                 # velvet/base top (glass lid on top to 3.7)
CASE_GLASS = 3.7
SALE = (4.8, 0.0, 5.4)
ALARM = (0.0, CEIL, 2.5)


def _case(k, out, c, L, D, yaw=0.0, seed=0, dressed=True):
    M = trans(*c) @ rot_y(yaw)
    k.cbox((L, CASE_TOP - 0.3, D), (0, (CASE_TOP - 0.3) / 2 + 0.3, 0), WHITE, ch=0.06, M=M)
    k.cbox((L - 0.2, 0.3, D - 0.2), (0, 0.15, 0), TEAL_D, M=M)
    k.cbox((L + 0.04, 0.12, D + 0.04), (0, CASE_TOP - 0.06, 0), GOLD, M=M)
    k.cbox((L - 0.3, 0.08, D - 0.3), (0, CASE_TOP + 0.02, 0), TEAL_D, cast=False, M=M)
    hg = CASE_GLASS - CASE_TOP
    for sx in (-1, 1):
        for sz in (-1, 1):
            k.cbox((0.08, hg, 0.08), (sx * (L / 2 - 0.04), CASE_TOP + hg / 2, sz * (D / 2 - 0.04)), CHROME,
                   cast=False, M=M)
    for sz in (-1, 1):
        k.cbox((L, 0.06, 0.08), (0, CASE_GLASS, sz * (D / 2 - 0.04)), CHROME, cast=False, M=M)
    for sx in (-1, 1):
        k.cbox((0.08, 0.06, D), (sx * (L / 2 - 0.04), CASE_GLASS, 0), CHROME, cast=False, M=M)
    k.cbox((L - 0.1, hg, D - 0.1), (0, CASE_TOP + hg / 2, 0), GLASS, M=M, alpha=0.16, cast=False, emit=0.2)
    if not dressed:
        return
    r = rng(30, seed)
    n = max(2, int(L / 0.9))
    for i in range(n):
        x = -L / 2 + 0.5 + (L - 1.0) * (i + 0.5) / n
        for row, z in enumerate((-D * 0.2, D * 0.2)):
            kind = int(r.integers(0, 3))
            if kind == 0:          # ring on a little cushion + gem
                k.cbox((0.42, 0.14, 0.42), (x, CASE_TOP + 0.13, z), (240, 240, 246), ch=0.04, cast=False, M=M)
                k.frus(8, 0.15, 0.15, 0.07, (x, CASE_TOP + 0.28, z), GOLD, rot=(0, 0, 90), cast=False, M=M)
                k.frus(6, 0.08, 0.0, 0.1, (x, CASE_TOP + 0.4, z), CYAN, emit=0.6, cast=False, M=M)
            elif kind == 1:        # watch (disc + band)
                k.frus(10, 0.2, 0.2, 0.06, (x, CASE_TOP + 0.1, z), (220, 224, 232), cast=False, M=M)
                k.frus(10, 0.14, 0.14, 0.07, (x, CASE_TOP + 0.11, z), (30, 40, 70), cast=False, M=M)
                k.cbox((0.16, 0.03, 0.8), (x, CASE_TOP + 0.07, z), GOLD_D, cast=False, M=M)
            else:                  # gold bead necklace (U arc) + pendant gem
                for b in range(7):
                    aa = math.pi * (0.15 + 0.7 * b / 6)
                    k.frus(6, 0.045, 0.045, 0.06, (x + 0.26 * math.cos(aa), CASE_TOP + 0.09,
                                                    z + 0.05 - 0.22 * math.sin(aa)), GOLD, cast=False, M=M)
                k.frus(6, 0.08, 0.0, 0.12, (x, CASE_TOP + 0.12, z - 0.24), (255, 60, 110), emit=0.5,
                       rot=(0, 0, 0), cast=False, M=M)
    for i in range(2):
        p = M @ np.array([r.uniform(-L / 3, L / 3), CASE_TOP + 0.45, r.uniform(-D / 4, D / 4), 1.0])
        out.append(sprite(p[:3], 0.7, (255, 255, 255), 0.55))


def _wall_cab(k, out, M, w=4.0, h=6.0, d=1.1, y0=0.0, seed=0):
    """lit glass-front wall cabinet (local +Z = toward the room)."""
    k.cbox((w, h, d), (0, y0 + h / 2, 0), WHITE, ch=0.05, M=M)
    k.cbox((w + 0.1, 0.18, d + 0.1), (0, y0 + h, 0), GOLD, M=M)
    k.cbox((w - 0.5, h - 1.2, 0.1), (0, y0 + h / 2 + 0.2, -d / 2 + 0.25), TEAL, emit=0.45, M=M)
    r = rng(31, seed)
    for j, sy in enumerate(np.linspace(y0 + 1.3, y0 + h - 1.2, 3)):
        k.cbox((w - 0.5, 0.06, d - 0.4), (0, sy, 0), (230, 250, 255), cast=False, M=M)
        for i in range(4):
            x = -w / 2 + 0.55 + (w - 1.1) * i / 3
            if (i + j) % 2:        # gold necklace ring
                k.frus(10, 0.24, 0.24, 0.04, (x, sy + 0.42, -d / 2 + 0.34), GOLD, rot=(0, 90, 90), cast=False, M=M)
            else:
                k.frus(10, 0.2, 0.2, 0.05, (x, sy + 0.32, -d / 2 + 0.34), (220, 224, 232), rot=(0, 90, 90),
                       cast=False, M=M)
                k.frus(10, 0.14, 0.14, 0.06, (x, sy + 0.32, -d / 2 + 0.34), (30, 40, 80), rot=(0, 90, 90),
                       cast=False, M=M)
    k.cbox((w - 0.3, h - 0.9, 0.06), (0, y0 + h / 2 + 0.1, d / 2 + 0.02), GLASS, alpha=0.14, cast=False, M=M)


def _gem(k, p, s, col, M=None):
    """faceted diamond: crown + pavilion."""
    x, y, z = p
    k.frus(8, s, s * 0.6, s * 0.35, (x, y + s * 0.18, z), col, emit=0.35, M=M)
    k.frus(8, 0.0, s, s * 0.9, (x, y - s * 0.45, z), sh(col, 0.8), emit=0.35, M=M)


def _s_shell(k, out):
    # floor (tiled) + ceiling with recessed lights
    out.append({'kind': 'box', 'size': (X1 - X0, 0.2, ZF - Z0), 'color': WHITE, 'bevel': False,
                'm': trans(0, -0.1, (Z0 + ZF) / 2), 'tex': {'top': _tile_img()}, 'tex_key': 'hx_tiles',
                'cast': False})
    k.cbox((X1 - X0, 0.3, ZF - Z0), (0, CEIL + 0.15, (Z0 + ZF) / 2), (240, 244, 248), cast=False)
    for x in (-8, -2.7, 2.7, 8):
        for z in (-11, -6, -1, 4, 8):
            k.frus(10, 0.5, 0.5, 0.06, (x, CEIL - 0.02, z), (255, 255, 245), emit=1.0, cast=False)
    k.cbox((0.9, 0.1, 0.9), (ALARM[0], CEIL - 0.05, ALARM[2]), (170, 176, 190), cast=False)


def _s_back(k, out):
    W = X1 - X0
    k.cbox((W, 3.2, 0.3), (0, 1.6, Z0 - 0.15), TEAL)
    k.cbox((W, CEIL - 3.2, 0.3), (0, 3.2 + (CEIL - 3.2) / 2, Z0 - 0.15), WHITE)
    k.cbox((W, 0.18, 0.1), (0, 3.25, Z0 + 0.05), GOLD)
    for i, x in enumerate((-7.5, 7.5)):
        _wall_cab(k, out, trans(x, 0, Z0 + 0.6), w=4.4, h=6.6, seed=i)
    # big gem emblem + back-office door + back counter with a plain register
    _gem(k, (0, 8.0, Z0 + 0.5), 1.4, (110, 230, 255))
    out.append(_wallglow((0, 8.0, Z0 + 0.32), (6.5, 6.5), 0, (120, 230, 255), 0.45))
    k.cbox((3.0, 6.8, 0.2), (0, 3.4, Z0 + 0.1), (230, 236, 242))
    k.frus(8, 0.12, 0.12, 0.3, (1.1, 3.3, Z0 + 0.3), GOLD, rot=(0, 90, 0))
    _case(k, out, (0, 0, -9.2), 9.0, 2.2, 0.0, seed=7)
    k.cbox((1.2, 0.9, 1.0), (3.2, CASE_GLASS + 0.45, -9.4), (60, 64, 80), ch=0.08)
    k.cbox((1.0, 0.6, 0.12), (3.2, CASE_GLASS + 1.2, -9.7), (60, 64, 80), rot=(0, -20, 0))
    k.cbox((0.86, 0.46, 0.04), (3.2, CASE_GLASS + 1.2, -9.62), (120, 230, 200), emit=0.6, rot=(0, -20, 0))


def _s_side(k, out, s):
    x = s * X1
    D = ZF - Z0
    zc = (Z0 + ZF) / 2
    k.cbox((0.3, 3.2, D), (x + s * 0.15, 1.6, zc), TEAL)
    k.cbox((0.3, CEIL - 3.2, D), (x + s * 0.15, 3.2 + (CEIL - 3.2) / 2, zc), WHITE)
    k.cbox((0.1, 0.18, D), (x - s * 0.05, 3.25, zc), GOLD)
    yaw = -90 * s
    for i, z in enumerate((-8.5, -1.0)):
        _wall_cab(k, out, trans(x - s * 0.6, 0, z) @ rot_y(yaw), w=4.6, h=6.6, seed=10 + i + (s > 0) * 5)
    # mirror + gold frame between cabinets, plant by the window
    k.cbox((0.1, 4.0, 2.4), (x - s * 0.1, 5.0, -4.75), (200, 230, 245), emit=0.25)
    k.cbox((0.08, 4.3, 2.7), (x - s * 0.06, 5.0, -4.75), GOLD)
    _plant(k, (x - s * 1.3, 0, 7.6), seed=int(s > 0))
    # side cases along the walls (long axis Z)
    _case(k, out, (s * 7.0, 0, -4.0), 6.4, 2.2, 90.0, seed=3 + (s > 0))
    # a security camera dome in the corner
    k.frus(8, 0.4, 0.4, 0.3, (x - s * 0.8, CEIL - 0.2, Z0 + 0.8), (230, 234, 240))
    k.frus(8, 0.34, 0.0, 0.34, (x - s * 0.8, CEIL - 0.5, Z0 + 0.8), INK)


def _s_front_inside(k, out):
    # window display pedestals (busts + necklaces) just inside the glass: read from outside AND inside
    for i, x in enumerate((-9.0, -5.2, 5.2, 9.0)):
        k.cbox((1.4, 2.6, 1.4), (x, 1.3, ZF - 1.4), WHITE, ch=0.05)
        k.cbox((1.5, 0.12, 1.5), (x, 2.62, ZF - 1.4), GOLD)
        k.frus(6, 0.5, 0.25, 1.4, (x, 3.4, ZF - 1.4), TEAL_D)
        k.frus(8, 0.22, 0.2, 0.5, (x, 4.3, ZF - 1.4), TEAL_D)
        k.frus(12, 0.42, 0.42, 0.06, (x, 3.75, ZF - 1.2), GOLD, rot=(0, 0, 75))
        _gem(k, (x, 3.38, ZF - 0.96), 0.18, [(255, 60, 110), (120, 230, 255)][i % 2])
        out.append(sprite((x, 3.6, ZF - 0.9), 1.0, (255, 255, 255), 0.6))
    # round pedestal case with a glass dome (front left) + door mat
    k.frus(10, 1.1, 1.1, 2.6, (-5.6, 1.3, 3.8), WHITE)
    k.frus(10, 1.18, 1.18, 0.12, (-5.6, 2.62, 3.8), GOLD)
    _gem(k, (-5.6, 3.3, 3.8), 0.5, (120, 230, 255))
    k.frus(10, 1.0, 0.7, 1.6, (-5.6, 3.5, 3.8), GLASS, alpha=0.15, cast=False)
    out.append(sprite((-5.6, 3.5, 3.8), 1.6, (200, 250, 255), 0.5))
    k.cbox((4.2, 0.04, 2.4), (0, 0.02, ZF - 1.4), TEAL_D, cast=False)


def _s_facade(k, out):
    zf = ZF                    # glass plane
    zo = ZF + 0.62             # just in front of the outer face of the masonry (zf + 0.6)
    # masonry pillars + kick plate + sign band + upper storey
    for xa, xb in ((-14.0, X0 + 0.4), (X1 - 0.4, 14.0)):
        k.cbox((xb - xa, 13.4, 0.8), ((xa + xb) / 2, 6.7, zf + 0.2), PLUM)
    for xa, xb in ((X0 + 0.4, -DOOR_W / 2 - 0.5), (DOOR_W / 2 + 0.5, X1 - 0.4)):
        k.cbox((xb - xa, WIN_Y0, 0.6), ((xa + xb) / 2, WIN_Y0 / 2, zf + 0.1), PLUM_D)
        k.cbox((xb - xa, 0.16, 0.7), ((xa + xb) / 2, WIN_Y0, zf + 0.15), GOLD)
        k.cbox((xb - xa, 0.2, 0.7), ((xa + xb) / 2, WIN_Y1 + 0.1, zf + 0.15), GOLD)
        k.cbox((xb - xa, WIN_Y1 - WIN_Y0, 0.06), ((xa + xb) / 2, (WIN_Y0 + WIN_Y1) / 2, zf), GLASS, alpha=0.12,
               cast=False, emit=0.3)
        # thin mullion in the middle of each window
        k.cbox((0.16, WIN_Y1 - WIN_Y0, 0.3), ((xa + xb) / 2, (WIN_Y0 + WIN_Y1) / 2, zf + 0.1), GOLD_D)
    for x in (-DOOR_W / 2 - 0.25, DOOR_W / 2 + 0.25):
        k.cbox((0.5, DOOR_H + 0.3, 0.7), (x, (DOOR_H + 0.3) / 2, zf + 0.15), GOLD_D)
    k.cbox((DOOR_W + 1.0, WIN_Y1 + 0.3 - DOOR_H, 0.7), (0, (DOOR_H + WIN_Y1 + 0.3) / 2, zf + 0.15), GOLD_D)
    k.cbox((28.0, 4.6, 0.8), (0, 8.3 + 2.3, zf + 0.2), NAVY)
    k.cbox((28.4, 0.4, 1.2), (0, 13.2, zf + 0.3), PLUM_D)
    out.append(fq((10.0, 2.0), (0, 10.9, zo + 0.05), (0, 0, 0), _sign_img(), 'hx_sign', emit=0.85))
    out.append(sprite((0, 10.9, zo + 0.6), 12.0, (255, 210, 110), 0.22))
    for x in (-10.0, 10.0):
        k.frus(8, 0.3, 0.3, 0.3, (x, 9.4, zo + 0.25), GOLD, rot=(0, 0, 90))
        out.append(sprite((x, 9.4, zo + 0.5), 2.2, (255, 220, 160), 0.5))
    # teal awnings over the two windows
    for xa, xb in ((X0 + 0.6, -DOOR_W / 2 - 0.7), (DOOR_W / 2 + 0.7, X1 - 0.6)):
        w = xb - xa
        n = int(w / 1.2)
        for i in range(n):
            col = TEAL if i % 2 == 0 else WHITE
            k.cbox((w / n, 0.12, 1.5), (xa + (i + 0.5) * w / n, 8.05, zo + 0.7), col, rot=(0, -26, 0), cast=False)
        k.cbox((w, 0.45, 0.1), ((xa + xb) / 2, 7.55, zo + 1.42), TEAL_D, cast=False)
    # upper storey: brick + windows
    k.cbox((28.0, 8.0, 0.8), (0, 17.4, zf + 0.2), (106, 60, 74))
    out.append(fq((28.0, 8.0), (0, 17.4, zo + 0.02), (0, 0, 0), _brick_img((106, 60, 74), 'up'), ('hx_brick', 'up')))
    for i, x in enumerate((-9.0, -3.0, 3.0, 9.0)):
        lit = i in (0, 2)
        k.cbox((2.6, 3.6, 0.1), (x, 17.4, zo + 0.06), (255, 210, 130) if lit else (40, 44, 80), emit=0.7 if lit else 0.0)
        k.cbox((3.0, 0.3, 0.5), (x, 15.4, zo), (200, 190, 180))
    # neighbours: closed shop with roll-down shutter (left), dark brick shop (right)
    k.cbox((16.0, 22.0, 1.0), (-22.0, 11.0, zf + 0.1), (52, 70, 96))
    out.append(fq((10.0, 6.0), (-22.0, 3.6, zf + 0.62), (0, 0, 0), _shutter_img(), 'hx_shutter'))
    k.cbox((11.0, 0.6, 0.8), (-22.0, 6.9, zf + 0.6), (70, 74, 90))
    k.cbox((16.0, 22.0, 1.0), (22.0, 11.0, zf + 0.1), (120, 70, 60))
    out.append(fq((16.0, 22.0), (22.0, 11.0, zf + 0.61), (0, 0, 0), _brick_img((120, 70, 60), 'nb'), ('hx_brick', 'nb')))
    out.append(fq((8.0, 4.4), (22.0, 3.6, zf + 0.64), (0, 0, 0), _shopwin_img(1), ('hx_shopwin', 1), emit=0.5))
    for x in (-25, -19, 19, 25):
        k.cbox((2.4, 3.2, 0.1), (x, 15.0, zf + 0.62), (255, 210, 130) if x in (-19, 25) else (40, 44, 80),
               emit=0.6 if x in (-19, 25) else 0.0)


def _s_outside(k, out):
    zo = ZF + 0.4
    out.append({'kind': 'box', 'size': (100.0, SW_Y, 7.4), 'color': SIDEWALK, 'bevel': False,
                'm': trans(0, SW_Y / 2, zo + 3.3), 'tex': {'top': SR._walk_img()}, 'tex_key': 'r_walkb', 'cast': False})
    k.cbox((100.0, SW_Y + 0.05, 0.6), (0, (SW_Y + 0.05) / 2, zo + 7.3), CURB, ch=0.05, cast=False)
    out.append({'kind': 'box', 'size': (100.0, 0.1, 14.0), 'color': ASPH, 'bevel': False,
                'm': trans(0, -0.05, zo + 14.6), 'tex': {'top': SR._road_img()}, 'tex_key': 'r_roadb', 'cast': False})
    k.cbox((100.0, SW_Y, 6.0), (0, SW_Y / 2, zo + 24.6), SIDEWALK, cast=False)
    k.quad((100.0, 30.0), trans(0, 15.0, zo + 27.6) @ rot_y(180), SR._facade_far_img(), 'r_farfacade', emit=0.25)
    _lamp(k, out, -16.0, zo + 6.6, ad=(0.0, 0.0))
    _lamp(k, out, 17.0, zo + 6.6, ad=(0.0, 0.0))
    k.frus(8, 0.3, 0.3, 1.1, (8.5, SW_Y + 0.55, zo + 6.2), (220, 40, 40))
    k.frus(8, 0.36, 0.2, 0.3, (8.5, SW_Y + 1.2, zo + 6.2), (220, 40, 40))
    k.frus(8, 0.6, 0.55, 2.0, (-9.5, SW_Y + 1.0, zo + 6.0), (40, 90, 70))
    k.cbox((20.0, 0.02, 0.4), (0, SW_Y + 0.01, zo + 0.2), (60, 62, 80), cast=False)
    # warm light spilling out of the store onto the sidewalk
    out.append(fq((24.0, 6.0), (0, SW_Y + 0.03, zo + 3.0), (0, -90, 0), _glow_img((255, 250, 230)),
                  ('sl_glow', (255, 250, 230)), blend='add', unlit=True, alpha=0.35, decal=True))


def door_k(t, t_kick):
    """door swing 0..~1.05 for a kick at t_kick: 0.1 s snap, overshoot, bounce off the stop, settle 0.93."""
    if t_kick is None or t < t_kick:
        return 0.0
    u = t - t_kick
    if u < 0.1:
        return 1.05 * (1 - (1 - u / 0.1) ** 2)
    v = u - 0.1
    return 0.93 + 0.12 * math.exp(-6.0 * v) * math.cos(16.0 * v)


def door_open(k):
    """the glass front door leaf (hinge at x +DOOR_W/2), k 0..1 swings inward ~100 deg (quantised 1/60)."""
    q = round(cl(k, 0.0, 1.1) * 60) / 60.0
    key = 'hxs_door_%d' % int(round(q * 60))
    if key in _C:
        return _C[key]
    kt = Kit(key)
    M = trans(DOOR_W / 2, 0, ZF) @ rot_y(-100.0 * q)
    w, h = DOOR_W - 0.1, DOOR_H - 0.1
    kt.cbox((0.3, h, 0.24), (-0.15, h / 2, 0), GOLD_D, M=M)
    kt.cbox((0.3, h, 0.24), (-w + 0.15, h / 2, 0), GOLD_D, M=M)
    kt.cbox((w, 0.3, 0.24), (-w / 2, 0.15, 0), GOLD_D, M=M)
    kt.cbox((w, 0.7, 0.24), (-w / 2, 0.55, 0), GOLD_D, M=M)
    kt.cbox((w, 0.3, 0.24), (-w / 2, h - 0.15, 0), GOLD_D, M=M)
    kt.cbox((w - 0.5, h - 1.2, 0.06), (-w / 2, h / 2 + 0.3, 0), GLASS, alpha=0.18, cast=False, emit=0.3, M=M)
    for s in (-1, 1):
        kt.strut((-w + 0.6, 3.0, s * 0.3), (-w + 0.6, 4.8, s * 0.3), 0.07, GOLD, n=6, M=M)
    items = kt.build()
    _C[key] = items
    return items


def _store_static():
    if 'store' in _C:
        return _C['store']
    ch = _Chunks()

    def kit(name, fn):
        k = Kit('hxs_' + name)
        out = []
        fn(k, out)
        ch.add(_place(k.build() + out, SO))
    kit('shell', _s_shell)
    kit('back', _s_back)
    kit('left', lambda k, o: _s_side(k, o, -1))
    kit('right', lambda k, o: _s_side(k, o, 1))
    kit('front', _s_front_inside)
    kit('facade', _s_facade)
    kit('outside', _s_outside)
    hk = Kit('hxs_hero')
    ho = []
    _case(hk, ho, HERO_CASE, 5.2, 2.2, 0.0, seed=1)
    sk = Kit('hxs_sale')
    so = []
    x, _, z = SALE
    sk.frus(10, 1.0, 1.0, 0.1, (x, 2.4, z), (230, 40, 50))
    sk.frus(8, 0.12, 0.12, 2.35, (x, 1.2, z), CHROME)
    sk.frus(10, 0.8, 0.8, 0.08, (x, 0.04, z), CHROME)
    sk.frus(8, 0.5, 0.3, 0.6, (x, 2.75, z), WHITE)
    for i in range(6):
        a = 2 * math.pi * i / 6
        sk.frus(10, 0.16, 0.16, 0.06, (x + math.sin(a) * 0.7, 2.5, z + math.cos(a) * 0.7),
                [(255, 90, 180), LIME, CYAN, (255, 220, 60), (160, 90, 255), (255, 130, 60)][i], rot=(0, 0, 0))
    bk = Kit('hxs_beacon')
    bk.frus(10, 0.45, 0.45, 0.25, (ALARM[0], CEIL - 0.2, ALARM[2]), (60, 60, 70))
    _C['store'] = (ch.list, hk.build() + ho, sk.build() + so, bk.build())
    return _C['store']


def _alarm_items(t, alarm, cam):
    """rotating red beacon: two beams sweeping the room + washes where they hit walls/floor."""
    out = []
    if alarm <= 0:
        return out
    th = t * 2 * math.pi * 1.25
    A = np.array([ALARM[0], CEIL - 0.6, ALARM[2]])
    pulse = 0.6 + 0.4 * abs(math.cos(th))
    red = (255, 30, 40)
    out.append({'kind': 'sphere', 'radius': 0.42, 'pos': tuple(A), 'color': red, 'emit': 1.0, 'unlit': True,
                'cast': False})
    out.append(sprite(tuple(A), 4.5, red, 0.9 * alarm))
    for s in (0, math.pi):
        a = th + s
        d = np.array([math.cos(a), -0.32, math.sin(a)])
        d /= np.linalg.norm(d)
        # where does the beam hit? (walls x +-12, z -14..10, floor 0)
        hits = []
        for axis, lim in ((0, X1 if d[0] > 0 else X0), (2, ZF if d[2] > 0 else Z0), (1, 0.0)):
            if abs(d[axis]) > 1e-4:
                tt = (lim - A[axis]) / d[axis]
                if tt > 0:
                    hits.append((tt, axis))
        tt, axis = min(hits)
        P = A + d * tt
        L = min(tt, 22.0)
        Mb = trans(*(A + d * L / 2)) @ SL._align_y(-d)
        out.append({'kind': 'cone', 'radius': 2.6, 'height': L, 'segments': 10, 'm': Mb, 'color': red,
                    'blend': 'add', 'alpha': 0.16 * alarm, 'cast': False})
        if axis == 1:
            out.append(_pool((P[0], 0.03, P[2]), 9.0, red, 0.75 * alarm))
        else:
            yaw = (-90.0 if d[0] > 0 else 90.0) if axis == 0 else (180.0 if d[2] > 0 else 0.0)
            off = -np.sign(d[axis]) * 0.4
            Q = P.copy()
            Q[axis] += off
            out.append(_wallglow(tuple(Q), (10.0, 10.0), yaw, red, 0.7 * alarm))
            out.append(_pool((P[0] - d[0] * 3, 0.03, P[2] - d[2] * 3), 8.0, red, 0.4 * alarm))
    out.append({'kind': 'quad', 'size': (X1 - X0, CEIL), 'color': red, 'm': trans(0, CEIL / 2, Z0 + 0.35),
                'alpha': 0.12 * alarm * pulse, 'blend': 'add', 'unlit': True, 'cast': False})
    return out


def store_items(t=0.0, cam=None, door=0.0, alarm=0.0, hero_case=True, sale=True, beacon=True):
    chunks, hero, sale_it, bcn = _store_static()
    out = _gather(chunks, cam)
    if hero_case:
        out += hero
    if sale:
        out += sale_it
    if beacon:
        out += bcn
    out += door_open(door)
    out += _alarm_items(t, alarm, cam)
    return out


def alarm_k(t):
    """0..1 red pulse of the beacon (1.25 sweeps / s; drive overlay flashes/shake with it)."""
    return abs(math.cos(t * 2 * math.pi * 1.25))


def store_look(mode='inside', t=0.0, alarm=1.0):
    if mode == 'outside':
        return {'sky': {'top': (10, 14, 40), 'horizon': (50, 56, 116), 'bottom': (30, 30, 60), 'stars': 0.6,
                        'twinkle_t': t},
                'light': {'dir': (0.3, -0.75, 0.6), 'ambient': 0.64, 'key': 0.52, 'color': (236, 246, 255),
                          'ambient_color': (190, 196, 244)},
                'shadows': {'strength': 0.32, 'radius': 20, 'soft': 1.3, 'center': (0.0, 0.0, 13.0)},
                'post': {'bloom': 0.34, 'vignette': 0.3, 'grade': (240, 240, 255), 'saturation': 1.18}}
    base = {'sky': {'top': (10, 14, 40), 'horizon': (50, 56, 116), 'bottom': (30, 30, 60), 'stars': 0.4},
            'light': {'dir': (0.22, -1.0, 0.38), 'ambient': 0.7, 'key': 0.42, 'color': (255, 252, 244),
                      'ambient_color': (236, 246, 252)},
            'shadows': {'strength': 0.3, 'radius': 16, 'soft': 1.4, 'center': (0.0, 0.0, -1.0)},
            'post': {'bloom': 0.26, 'vignette': 0.22, 'grade': (246, 252, 255), 'saturation': 1.14}}
    if mode == 'alarm':
        p = alarm_k(t) * cl(alarm)
        base['light'].update({'ambient': 0.6, 'key': 0.46,
                              'color': mix((255, 210, 210), (255, 70, 80), 0.6 * p),
                              'ambient_color': mix((240, 190, 200), (255, 90, 100), 0.55 * p)})
        base['post'] = {'bloom': 0.38, 'vignette': 0.34, 'grade': (255, 240, 240), 'saturation': 1.2}
    return base


# ================================================================ NIGHT STREET (local coords, offset TO)
ST_X0, ST_X1 = -90.0, 90.0
RUN_Z = 3.4


def _t_far(k, out, x0):
    k.quad((100.0, 30.0), trans(x0, 15.0, 28.0) @ rot_y(180), SR._facade_far_img(), 'r_farfacade', emit=0.25)


def _t_shop(k, out, xa, xb, i):
    r = rng(41, i)
    w = xb - xa
    xc = (xa + xb) / 2
    cols = [(62, 84, 140), (120, 64, 90), (60, 120, 110), (140, 96, 60), (84, 66, 130), (50, 100, 150)]
    c = cols[i % len(cols)]
    h = float(r.choice([12.0, 15.0, 18.0]))
    k.cbox((w - 0.1, h, 1.0), (xc, h / 2, -0.5), c)
    k.cbox((w + 0.1, 0.5, 1.4), (xc, h + 0.1, -0.4), sh(c, 0.7))
    k.cbox((w - 0.6, 0.4, 1.3), (xc, 6.4, -0.3), sh(c, 0.75))
    if i % 3 == 1:          # closed: roll-down shutter
        out.append(fq((w - 2.0, 5.2), (xc, 3.0, 0.03), (0, 0, 0), _shutter_img(), 'hx_shutter'))
    else:                   # lit window + door + striped awning
        ww = w - 4.4
        out.append(fq((ww, 4.0), (xc - 1.2, 3.1, 0.04), (0, 0, 0), _shopwin_img(i), ('hx_shopwin', i), emit=0.55))
        k.cbox((ww + 0.3, 0.25, 0.2), (xc - 1.2, 1.0, 0.1), sh(c, 0.6))
        k.cbox((1.8, 5.0, 0.12), (xb - 1.8, 2.5, 0.05), (40, 40, 56))
        k.cbox((1.4, 2.0, 0.14), (xb - 1.8, 3.5, 0.07), (255, 220, 150), emit=0.5)
        ac = [(220, 60, 70), (40, 160, 150), (240, 180, 40), (120, 80, 200)][i % 4]
        n = max(3, int(w / 1.5))
        for j in range(n):
            k.cbox((w / n, 0.12, 2.2), (xa + (j + 0.5) * w / n, 6.0, 1.0), ac if j % 2 == 0 else WHITE, rot=(0, -20, 0),
                   cast=False)
        out.append(fq((w - 2.0, 5.0), (xc, SW_Y + 0.03, 2.4), (0, -90, 0), _glow_img((255, 220, 160)),
                      ('sl_glow', (255, 220, 160)), blend='add', unlit=True, alpha=0.25, decal=True))
    for row in range(int((h - 8) / 3.5)):
        for j in range(max(1, int(w / 4))):
            lit = r.random() < 0.45
            wx = xa + 2.0 + j * (w - 3.0) / max(1, int(w / 4))
            k.cbox((1.8, 2.2, 0.1), (wx + 0.5, 9.2 + row * 3.5, 0.02), (255, 210, 130) if lit else (34, 38, 70),
                   emit=0.6 if lit else 0.0)


def _t_street_furn(k, out, x0, x1, seed):
    r = rng(43, seed)
    for x in np.arange(x0 + 12.0, x1, 24.0):
        _lamp(k, out, float(x), 6.6, ad=(0.0, -0.6))
    for x in np.arange(x0 + 4.0, x1, 24.0):
        x = float(x)
        k.cbox((2.0, 0.1, 2.0), (x, SW_Y + 0.05, 6.0), (60, 48, 40), cast=False)
        k.frus(6, 0.2, 0.15, 3.6, (x, SW_Y + 1.8, 6.0), (100, 70, 50))
        k.rock(int(r.integers(0, 99)), (x, SW_Y + 4.6, 6.0), (1.9, 1.7, 1.9), (54, 140, 80))
        k.rock(int(r.integers(0, 99)), (x + 0.6, SW_Y + 5.4, 6.2), (1.2, 1.1, 1.2), (70, 170, 90))
    for x in np.arange(x0 + 19.0, x1, 48.0):
        x = float(x)
        k.frus(8, 0.3, 0.3, 1.1, (x, SW_Y + 0.55, 6.4), (220, 40, 40))
        k.frus(8, 0.36, 0.2, 0.3, (x, SW_Y + 1.2, 6.4), (220, 40, 40))
        k.frus(8, 0.6, 0.55, 2.0, (x + 3.0, SW_Y + 1.0, 1.0), (40, 90, 70))


def _street_static():
    if 'street' in _C:
        return _C['street']
    ch = _Chunks()

    def kit(name, fn, *a):
        k = Kit('hxt_' + name)
        out = []
        fn(k, out, *a)
        ch.add(_place(k.build() + out, TO))
    for i, x0 in enumerate((-90.0, -30.0, 30.0)):
        kit('ground%d' % i, lambda k, o, x0=x0: _t_ground_part(k, o, x0))
    for i, x0 in enumerate((-100.0, 0.0, 100.0)):
        kit('far%d' % i, _t_far, x0)
    x = ST_X0
    i = 0
    r = rng(42, 0)
    while x < ST_X1:
        w = float(r.choice([12.0, 14.0, 16.0]))
        kit('shop%d' % i, _t_shop, x, x + w, i)
        x += w
        i += 1
    for j, x0 in enumerate(range(-90, 90, 24)):
        kit('furn%d' % j, _t_street_furn, float(x0), float(x0 + 24), j)
    _C['street'] = ch.list
    return ch.list


def _t_ground_part(k, out, x0):
    L = 60.0
    xc = x0 + 30.0
    out.append({'kind': 'box', 'size': (L, SW_Y, 7.0), 'color': SIDEWALK, 'bevel': False,
                'm': trans(xc, SW_Y / 2, 3.5), 'tex': {'top': SR._walk_img()}, 'tex_key': 'r_walkb', 'cast': False})
    k.cbox((L, SW_Y + 0.05, 0.6), (xc, (SW_Y + 0.05) / 2, 7.3), CURB, ch=0.05, cast=False)
    out.append({'kind': 'box', 'size': (L, 0.1, 14.0), 'color': ASPH, 'bevel': False,
                'm': trans(xc, -0.05, 14.6), 'tex': {'top': SR._road_img()}, 'tex_key': 'r_roadb', 'cast': False})
    k.cbox((L, SW_Y, 6.0), (xc, SW_Y / 2, 24.6), SIDEWALK, cast=False)


def street_items(t=0.0, cam=None):
    return _gather(_street_static(), cam)


def street_look(t=0.0, center=None):
    return {'sky': {'top': (10, 14, 40), 'horizon': (50, 56, 116), 'bottom': (30, 30, 60), 'stars': 0.6,
                    'twinkle_t': t},
            'light': {'dir': (-0.5, -0.8, -0.55), 'ambient': 0.64, 'key': 0.5, 'color': (255, 226, 180),
                      'ambient_color': (186, 196, 244)},
            'shadows': {'strength': 0.32, 'radius': 18, 'soft': 1.3,
                        'center': tuple(center) if center is not None else _o((0.0, 0.0, RUN_Z), TO)},
            'post': {'bloom': 0.34, 'vignette': 0.3, 'grade': (240, 240, 255), 'saturation': 1.18}}


def run_pt(s):
    """point on the sidewalk run path at s 0..1 (x -70 -> 70, running +X)."""
    return _o((-70.0 + 140.0 * cl(s), SW_Y, RUN_Z), TO)


def run_cam(s, fov=46):
    """tracking cam ahead-right of the runner (sees his front 3/4); s 0..1 along HEIST['run_path']."""
    p = run_pt(s)
    return {'pos': (p[0] + 8.5, 4.4, p[2] + 11.0), 'target': (p[0] + 1.2, 3.2, p[2] - 0.4), 'fov': fov}


# ================================================================ BACK LOT (local coords, offset LO)
BL_Z = -4.0                       # back wall plane of the fast-food building (faces +Z)
BL_X0, BL_X1 = -16.0, 10.0
BUSH = (2.6, SW_Y, 7.2)           # tiny-bush spot on the grass island (y = grass top)
DUMP = (-5.6, 0.0, -1.7)          # red dumpster spot (centre, against the wall)
BDOOR = (-11.0, 0.0, BL_Z)
DTHRU = (5.2, 3.8, BL_Z)


def _l_ground(k, out):
    out.append({'kind': 'box', 'size': (64.0, 0.1, 40.0), 'color': ASPH, 'bevel': False,
                'm': trans(0, -0.05, 12.0), 'tex': {'top': _asph_lot_img()}, 'tex_key': 'hx_lot', 'cast': False})
    # grass island with curb
    x, _, z = BUSH
    k.cbox((9.0, SW_Y, 5.6), (x, SW_Y / 2, z), CURB, ch=0.08, cast=False)
    out.append({'kind': 'box', 'size': (8.4, 0.06, 5.0), 'color': GRASS, 'bevel': False,
                'm': trans(x, SW_Y + 0.02, z), 'tex': {'top': _grass_img()}, 'tex_key': 'hx_grass', 'cast': False})
    # puddle
    k.frus(12, 1.6, 1.6, 0.02, (-2.0, 0.02, 3.0), (60, 80, 130), cast=False, emit=0.2)


def _l_building(k, out):
    W = BL_X1 - BL_X0
    xc = (BL_X0 + BL_X1) / 2
    zb = BL_Z
    D = 18.0
    k.cbox((W, 3.4, D), (xc, 1.7, zb - D / 2), F_RED)
    k.cbox((W, 4.4, D), (xc, 3.4 + 2.2, zb - D / 2), F_YEL)
    k.cbox((W + 0.2, 0.3, D + 0.2), (xc, 3.45, zb - D / 2), WHITE)
    k.cbox((W + 0.4, 1.1, D + 0.4), (xc, 8.35, zb - D / 2), F_RED_D)
    k.cbox((W + 0.6, 0.2, D + 0.6), (xc, 8.95, zb - D / 2), WHITE)
    # vertical red stripes on the yellow band (generic pattern, no logo)
    for x in np.arange(BL_X0 + 2.0, BL_X1, 4.0):
        k.cbox((0.7, 4.4, 0.08), (float(x), 5.6, zb + 0.04), F_RED, cast=False)
    # roof units
    k.cbox((3.0, 1.6, 2.4), (-9.0, 9.8, zb - 4.0), (170, 176, 190))
    k.cbox((2.0, 1.2, 2.0), (4.0, 9.6, zb - 6.0), (170, 176, 190))
    k.frus(8, 0.4, 0.4, 2.4, (0.0, 10.2, zb - 3.0), (150, 156, 170))
    # back door + caged lamp
    x, _, z = BDOOR
    k.cbox((3.2, 6.6, 0.2), (x, 3.3, z + 0.1), (90, 94, 110))
    k.cbox((2.6, 6.2, 0.14), (x, 3.1, z + 0.22), (150, 156, 172))
    k.cbox((2.2, 0.3, 0.2), (x, 3.0, z + 0.3), (100, 104, 116))
    k.frus(8, 0.5, 0.4, 0.5, (x, 7.4, z + 0.4), (60, 60, 70))
    k.frus(8, 0.32, 0.32, 0.3, (x, 7.1, z + 0.45), (255, 236, 180), emit=1.0, cast=False)
    out.append(sprite((x, 7.0, z + 0.7), 3.0, (255, 214, 150), 0.65))
    out.append(_pool((x, 0.03, z + 2.4), 7.0, (255, 210, 150), 0.35))
    # drive-thru window: lit, ledge, little red canopy, speaker post
    x, y, z = DTHRU
    k.cbox((4.2, 3.0, 0.3), (x, y, z + 0.1), CHROME)
    k.cbox((3.6, 2.4, 0.1), (x, y, z + 0.27), (255, 230, 170), emit=0.8)
    k.cbox((0.12, 2.4, 0.14), (x, y, z + 0.32), CHROME)
    k.cbox((4.4, 0.2, 1.0), (x, y - 1.5, z + 0.5), CHROME)
    k.cbox((5.6, 0.3, 2.6), (x, y + 2.3, z + 1.2), F_RED, rot=(0, -10, 0))
    out.append(sprite((x, y, z + 1.0), 5.0, (255, 220, 150), 0.35))
    out.append(_pool((x, 0.03, z + 3.0), 8.0, (255, 220, 150), 0.3))
    k.frus(6, 0.14, 0.14, 3.4, (12.5, 1.7, -0.6), (60, 60, 70))
    k.cbox((1.2, 1.6, 0.6), (12.5, 3.6, -0.6), (40, 40, 50), ch=0.1)
    k.cbox((0.8, 0.8, 0.1), (12.5, 3.7, -0.28), (90, 90, 110))
    # building side wall (x = BL_X1): plain yellow; neighbour silhouettes beyond
    k.quad((140.0, 34.0), trans(0, 17.0, -48.0), SR._facade_far_img(), 'r_farfacade', emit=0.25)


def _l_props(k, out):
    # crates, grease drum, trash bags, pallet, wooden fence (left), concrete wall (right)
    for i, (x, y, z) in enumerate(((-14.4, 0.0, -2.6), (-14.4, 1.2, -2.6), (-13.0, 0.0, -2.4))):
        k.cbox((1.3, 1.2, 1.3), (x + 0.65, y + 0.6, z), [(220, 60, 60), (60, 110, 210), (240, 180, 40)][i], ch=0.06)
    k.frus(10, 0.8, 0.8, 2.0, (-1.2, 1.0, -3.0), (120, 126, 140))
    k.frus(10, 0.85, 0.85, 0.12, (-1.2, 2.0, -3.0), (90, 96, 110))
    for i, (x, z) in enumerate(((-15.6, 0.2), (-14.8, 1.0), (-16.2, 1.4))):
        k.rock(70 + i, (x, 0.6, z), (0.9, 0.75, 0.8), (36, 36, 44))
    k.cbox((3.0, 0.4, 2.4), (-14.6, 0.2, 3.2), (170, 120, 70), rot=(14, 0, 0))
    for z in np.arange(-3.0, 16.0, 2.0):
        k.cbox((0.3, 5.0, 1.8), (-20.0, 2.5, float(z)), (150, 100, 64) if int(z) % 4 else (136, 90, 56))
    k.cbox((0.4, 0.4, 20.0), (-20.0, 4.2, 6.0), (110, 74, 46))
    k.cbox((0.6, 2.4, 20.0), (19.0, 1.2, 6.0), (140, 140, 156))
    _lamp(k, out, 16.0, 2.0, y0=0.0, h=10.5, arm=2.0, ad=(-0.8, 0.6))


def _l_stand_ins():
    dk = Kit('hxl_dump')
    x, _, z = DUMP
    dk.cbox((5.4, 3.0, 3.2), (x, 1.9, z), (214, 40, 40), ch=0.12)
    dk.cbox((5.6, 0.3, 3.4), (x, 2.2, z), (180, 26, 30), ch=0.06)
    dk.cbox((5.4, 0.25, 3.4), (x, 3.55, z - 0.1), (40, 44, 52), rot=(0, -6, 0), ch=0.05)
    for sx in (-1, 1):
        for sz in (-1, 1):
            dk.frus(8, 0.22, 0.22, 0.3, (x + sx * 2.2, 0.22, z + sz * 1.2), INK, rot=(0, 0, 90))
    bk = Kit('hxl_bush')
    x, y, z = BUSH
    z -= 0.35                     # the bush sits just in front of his feet: his butt pokes out toward +Z
    bk.rock(81, (x, y + 0.5, z), (0.85, 0.6, 0.7), (60, 160, 70))
    bk.rock(82, (x - 0.35, y + 0.7, z + 0.1), (0.55, 0.5, 0.5), (80, 186, 84))
    bk.rock(83, (x + 0.4, y + 0.65, z - 0.1), (0.5, 0.45, 0.5), (50, 140, 64))
    return dk.build(), bk.build()


def _lot_static():
    if 'lot' in _C:
        return _C['lot']
    ch = _Chunks()

    def kit(name, fn):
        k = Kit('hxl_' + name)
        out = []
        fn(k, out)
        ch.add(_place(k.build() + out, LO))
    kit('ground', _l_ground)
    kit('building', _l_building)
    kit('props', _l_props)
    d, b = _l_stand_ins()
    _C['lot'] = (ch.list, _place(d, LO), _place(b, LO))
    return _C['lot']


def lot_items(t=0.0, cam=None, dumpster=True, bush=True, spot=0.0):
    chunks, d, b = _lot_static()
    out = _gather(chunks, cam)
    if dumpster:
        out += d
    if bush:
        out += b
    if spot > 0:
        x, y, z = _o(BUSH, LO)
        out.append(_pool((x, y + 0.05, z + 0.4), 6.0, (255, 255, 240), 0.9 * cl(spot)))
        out.append(_pool((x, y + 0.06, z + 0.4), 3.0, (255, 255, 255), 0.6 * cl(spot)))
    return out


def lot_look(mode='night', t=0.0, center=None):
    L = {'sky': {'top': (10, 14, 40), 'horizon': (54, 58, 120), 'bottom': (30, 30, 60), 'stars': 0.7,
                 'twinkle_t': t},
         'light': {'dir': (-0.35, -0.85, -0.6), 'ambient': 0.62, 'key': 0.5, 'color': (255, 230, 190),
                   'ambient_color': (182, 192, 244)},
         'shadows': {'strength': 0.32, 'radius': 20, 'soft': 1.3,
                     'center': tuple(center) if center is not None else _o((0.0, 0.0, 3.0), LO)},
         'post': {'bloom': 0.34, 'vignette': 0.3, 'grade': (240, 240, 255), 'saturation': 1.18}}
    if mode == 'spot':
        L['light'].update({'ambient': 0.52, 'key': 0.62, 'color': (246, 250, 255), 'dir': (-0.15, -1.0, -0.3)})
        L['post'].update({'bloom': 0.42, 'vignette': 0.38})
    return L


# ================================================================ landmarks + cams
def _ecu(point, dist, fov, yaw, up=0.0, lift=0.0):
    a = math.radians(yaw)
    p = np.asarray(point, float)
    pos = p + np.array([math.sin(a) * dist, up, math.cos(a) * dist])
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in p + np.array([0, lift, 0])),
            'fov': fov}


_BW = _o(BUSH, LO)
HEIST = {
    # gamer corner (sit: toon.sit({'pos': gamer_seat, 'yaw': 180}, seat_y=gamer_seat_y))
    'gamer_seat': _o(G_SEAT, GO), 'gamer_yaw': 180.0, 'gamer_seat_y': G_SEAT_Y,
    'gamer_eyes': _o((0.0, 4.32, -0.55), GO), 'controller_hands': _o((0.0, 3.2, -1.7), GO),
    'controller_drop': _o((0.15, 0.05, -2.0), GO), 'monitor': _o(G_MON, GO), 'desk_y': G_DESK_Y,
    # jewelry store
    'store_door': (0.0, 0.0, ZF), 'door_hinge': (DOOR_W / 2, 0.0, ZF), 'door_size': (DOOR_W, DOOR_H),
    'store_kick_stand': (0.35, SW_Y, 12.4), 'kick_yaw': 180.0, 'kick_contact': (-1.0, 1.9, ZF + 0.1),
    'hero_case': HERO_CASE, 'case_size': (5.2, 2.2), 'case_top': CASE_TOP, 'case_glass_top': CASE_GLASS,
    'hammer_hit': (0.35, CASE_GLASS + 0.02, -1.25), 'robber_case': (0.0, 0.0, 0.55), 'robber_case_yaw': 180.0,
    'sale_stand': SALE, 'sale_top': 2.45, 'alarm': ALARM,
    'exit': (0.0, 0.0, ZF + 1.0), 'grab_path': [(0.0, 0.0, 0.55), (3.0, 0.0, 3.2), (SALE[0] - 1.4, 0.0, SALE[2] + 0.3),
                                                (0.8, 0.0, ZF - 1.4), (0.0, 0.0, ZF + 2.5)],
    # night street run (x -70 -> 70, facing +X = yaw 90)
    'run_path': [run_pt(0.0), run_pt(1.0)], 'run_yaw': 90.0,
    # back lot
    'dumpster': _o(DUMP, LO), 'dumpster_size': (5.4, 3.6, 3.2), 'dumpster_hide': _o((DUMP[0] + 3.8, 0.0, DUMP[2] + 2.6), LO),
    'back_door': _o(BDOOR, LO), 'drive_thru': _o(DTHRU, LO),
    'waddle_path': [_o((-1.0, 0.0, 12.0), LO), _o((-6.5, 0.0, 2.0), LO), _o((DUMP[0] + 3.8, 0.0, DUMP[2] + 2.6), LO),
                    _o((4.0, 0.0, 4.4), LO), _o((BUSH[0], SW_Y, BUSH[2]), LO)],
    'bush': _BW, 'bush_yaw': 180.0, 'butt': (_BW[0], _BW[1] + 1.55, _BW[2] + 0.85),
    'heli_anchor': (_BW[0] - 2.0, 14.0, _BW[2] - 16.0), 'spot_target': (_BW[0], _BW[1] + 1.4, _BW[2] + 0.6),
    'lamp_lot': _o((14.4, 10.0, 3.2), LO),
}

CAMS = {
    # S01 b1: ECU of bloodshot eyes lit by the screen; controller drops through the lower frame
    'gamer_eyes': {'pos': _o((0.6, 4.05, -3.5), GO), 'target': _o((0.0, 3.7, -0.4), GO), 'fov': 40},
    'gamer_wide': {'pos': _o((6.8, 7.0, 6.4), GO), 'target': _o((-0.6, 3.6, -3.0), GO), 'fov': 50},
    # S01 b2: exterior low angle, kick + door + JEWELRY sign
    'door_kick': {'pos': (-5.0, 0.8, 21.0), 'target': (0.0, 5.5, 10.8), 'fov': 68},
    'store_ext': {'pos': (5.0, 6.5, 34.0), 'target': (0.0, 6.5, 10.0), 'fov': 50},
    # S02 b1-b2: hammer on the case, robber face ~3/4 from behind the case
    'case_close': {'pos': (-4.9, 5.3, -5.6), 'target': (0.2, 3.9, -0.2), 'fov': 40},
    # S02 b3: bonk close on the forehead
    'bonk_close': _ecu((0.0, 4.75, 0.45), 4.4, 32, 200.0, up=0.15, lift=-0.35),
    # S02 b4: grab + run, interior toward the exit
    'grab_run': {'pos': (-4.6, 6.2, -6.8), 'target': (2.0, 3.0, 7.4), 'fov': 50},
    'store_wide': {'pos': (9.5, 8.8, 8.6), 'target': (-1.5, 2.4, -6.0), 'fov': 54},
    # S03 b1: street run track (animate run_cam(s))
    'street_run': run_cam(0.5),
    # S03 b2-b3: back lot wide (dumpster left, bush right), bush close
    'backlot_wide': {'pos': _o((-1.2, 7.4, 25.5), LO), 'target': _o((-1.6, 2.6, 1.0), LO), 'fov': 52},
    'bush_close': {'pos': (_BW[0] + 3.9, 2.8, _BW[2] + 6.6), 'target': (_BW[0] - 0.1, 1.9, _BW[2] + 0.2), 'fov': 40},
    # S04 b1: spotlight from above, wide (heli at the top of frame)
    'spot_wide': {'pos': (_BW[0] + 2.4, 1.5, _BW[2] + 17.0), 'target': (_BW[0] - 0.4, 2.0, _BW[2] - 2.0), 'fov': 56},
}


if __name__ == '__main__':
    import time
    for name, f in (('gamer', gamer_items), ('store', store_items), ('street', street_items), ('lot', lot_items)):
        t0 = time.time()
        a = f(0.5)
        print(name, len(a), f'{time.time() - t0:.2f}s')
