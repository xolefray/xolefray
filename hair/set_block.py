"""set_block.py - HAIR film S02 b1-b4 + S04 b2-b3: Milo's BLOCK on a sunny day.
  1. APARTMENT FRONT + CURB: base of the 6-storey brick apartment (stoop, door, canopy, cardboard sign spot),
     sidewalk, tall curb, parking spot for the sedan, the mint CORNER SHOP next door with an ATM recess.
  2. EXTERIOR WIDE: the same building in full (toy colours, windows, fire escape, water tank) on the block;
     shift 0..1 jerks the WHOLE apartment building sideways (-X) with a wobble, neighbours untouched.
  3. STAIRWELL (separate room at x +300): 4 zig-zag flights (U stair), railings, landings, floor signs 1-4,
     skylight; stair_path(s) for the march.
Low-poly, flat-shaded faceted geometry merged per colour (set_court.Kit) in chunks with bounding spheres, culled
by the frame cam.  No brands / bank names: the only words on screen are the hand-drawn "HAIR FOR HIRE" sign.
API digest: briefs/API_HAIR_block.md.  Sheet: tests/block/views.png (python3 tests/block/lookdev.py).

CONTRACT
    block_items(t=0, cam=None, shift=0, sign=True, sedan=True, atm=True) / block_look(t=0, center=None)
        sign/sedan/atm = MY stand-ins (False when props supply them).  shift: see jerk_k.
    building_items(shift=0) -> the apartment building alone (already inside block_items).
    jerk_k(t, t_boom) -> shift 0..~1.1 (6-frame snap, overshoot, damped wobble, settles 1.0)
    building_tilt(shift_now, shift_prev) is folded in: block_items(..., wobble=deg) rocks the building (roll).
    dust_burst(tau, scale=1) -> faceted dust along the building base (tau = s since the boom).
    stair_items(t=0, cam=None) / stair_look(t=0);  stair_path(s) -> ((x, y, z), yaw) for s 0..1
    BLOCK landmarks, CAMS.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, trans, rot_x, rot_y, rot_z
import set_launch as SL
import set_court as SC
import set_restaurant as SR
import set_city as CY
import set_bath as SB

Kit, rng, mix, sh, cl, ss, tex, c4, font = SC.Kit, SC.rng, SC.mix, SC.sh, SC.cl, SC.ss, SC.tex, SC.c4, SC.font
sprite = SL.sprite
fq = SC.flat_quad
_Chunks, _visible = SR._Chunks, SR._visible

# ================================================================ palette
BRICK = (214, 92, 62)
BRICK_D = (178, 70, 50)
TRIM = (252, 236, 200)
TRIM_D = (226, 204, 164)
STONE = (196, 186, 214)
STONE_D = (150, 140, 176)
TEAL = (26, 168, 170)
TEAL_D = (16, 120, 128)
GLASS = (150, 214, 245)
GLASS_D = (96, 160, 214)
FIRE = (44, 112, 96)          # fire escape green
FIRE_D = (30, 80, 70)
CANOPY = (255, 196, 40)
CANOPY_D = (226, 150, 24)
DOOR = (30, 110, 190)
MINT = (120, 214, 190)
MINT_D = (86, 180, 160)
ATM_BLUE = (36, 92, 196)
SIDEWALK = (218, 212, 202)
SIDEWALK_D = (196, 190, 180)
CURB = (240, 238, 232)
ASPH = (84, 88, 104)
ASPH_L = (98, 102, 118)
LINE = (250, 250, 246)
YEL = (255, 206, 50)
DARK = (44, 48, 60)
CARD = (200, 150, 90)
WHITE = (250, 250, 246)
LEAF = [(70, 176, 72), (96, 196, 80), (54, 150, 78)]

SW = 0.4                      # sidewalk / curb top
BZ = -8.0                     # building fronts (face +Z)
AX0, AX1 = -9.0, 9.0          # apartment x extent
DEPTH = 14.0
GF = 8.0                      # ground-floor height (door must clear Milo + spike)
FL = 4.4                      # upper floor height
TOP = SW + GF + 5 * FL        # 30.4 roof line
SHIFT_D = -3.2                # building x displacement at shift 1
SO = (300.0, 0.0, 0.0)        # stairwell offset
_C = {}


def _o(p, off):
    return (p[0] + off[0], p[1] + off[1], p[2] + off[2])


def _xf(items, M):
    out = []
    for it in items:
        it = dict(it)
        if 'm' in it:
            it['m'] = M @ np.asarray(it['m'], float)
        elif 'pos' in it:
            p = M @ np.array([*it['pos'], 1.0])
            it['pos'] = tuple(float(v) for v in p[:3])
        out.append(it)
    return out


def _gather(chunks, cam):
    out = []
    for items, c, r in chunks:
        if _visible(cam, c, r):
            out += items
    return out


# ================================================================ textures
def _brick_img(W, H, key, col=BRICK, ppu=14):
    def f():
        w, h = int(W * ppu), int(H * ppu)
        im = Image.new('RGBA', (w, h), c4(col))
        d = ImageDraw.Draw(im)
        r = rng(7, w, h)
        bh = max(6, int(0.42 * ppu))
        bw = bh * 2.4
        for j, y in enumerate(range(0, h, bh)):
            x = -(j % 2) * bw / 2
            while x < w:
                if r.random() < 0.18:
                    d.rectangle((x + 2, y + 2, x + bw - 2, y + bh - 2), fill=c4(sh(col, r.uniform(0.9, 1.08))))
                x += bw
            d.line((0, y, w, y), fill=c4(sh(col, 0.82)), width=2)
            x = -(j % 2) * bw / 2
            while x < w:
                d.line((x, y, x, y + bh), fill=c4(sh(col, 0.82)), width=2)
                x += bw
        return im
    return tex(('blk_brick', key), f)


def _sign_img():
    """hand-drawn cardboard sign: HAIR FOR HIRE (marker, wobbly)."""
    def f():
        W, H = 640, 440
        im = Image.new('RGBA', (W, H), c4(CARD))
        d = ImageDraw.Draw(im)
        r = rng(3, 3)
        for i in range(9):
            y = int(r.integers(0, H))
            d.line((0, y, W, y + int(r.integers(-8, 8))), fill=c4(sh(CARD, 0.93)), width=3)
        d.polygon([(0, 0), (60, 0), (0, 50)], fill=c4(sh(CARD, 0.85)))
        d.polygon([(W, H), (W - 80, H), (W, H - 40)], fill=c4(sh(CARD, 0.85)))
        ink = (30, 30, 40)
        for txt, y, s, rot in (('HAIR', 120, 150, -3), ('FOR HIRE', 290, 112, 2)):
            lay = Image.new('RGBA', (W, 220), (0, 0, 0, 0))
            dl = ImageDraw.Draw(lay)
            dl.text((W / 2, 110), txt, font=font(s), fill=c4(ink), anchor='mm')
            lay = lay.rotate(rot, resample=Image.BICUBIC)
            im.alpha_composite(lay, (0, y - 110))
        d.line((90, 395, 550, 380), fill=c4((210, 40, 40)), width=12)      # red underline
        d.ellipse((560, 30, 620, 90), outline=c4((210, 40, 40)), width=8)  # doodle
        return im
    return tex('blk_sign', f)


def _floor_num_img(n, col):
    def f():
        W = 256
        im = Image.new('RGBA', (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, W - 1, W - 1), radius=40, fill=c4(col))
        d.rounded_rectangle((14, 14, W - 15, W - 15), radius=30, outline=c4(WHITE), width=10)
        d.text((W / 2, W / 2 + 6), str(n), font=font(200), fill=c4(WHITE), anchor='mm')
        return im
    return tex(('blk_floor', n), f)


def _card_icon_img():
    def f():
        W, H = 300, 200
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((10, 20, W - 10, H - 20), radius=24, fill=c4(WHITE))
        d.rectangle((10, 55, W - 10, 85), fill=c4((30, 40, 70)))
        d.rounded_rectangle((36, 110, 110, 150), radius=8, fill=c4(YEL))
        return im
    return tex('blk_cardicon', f)


def _goods_img():
    """corner-shop window: shelves of colourful generic goods, no text."""
    def f():
        W, H = 520, 300
        im = Image.new('RGBA', (W, H), c4((236, 248, 255)))
        d = ImageDraw.Draw(im)
        r = rng(11, 1)
        cols = [(255, 90, 80), (255, 200, 50), (90, 200, 90), (80, 150, 255), (255, 140, 200), (255, 150, 40)]
        for row, y in enumerate((70, 160, 250)):
            d.rectangle((0, y, W, y + 10), fill=c4((200, 210, 220)))
            x = 10
            while x < W - 20:
                w = int(r.integers(18, 40))
                h = int(r.integers(30, 62))
                c = cols[int(r.integers(0, len(cols)))]
                if r.random() < 0.5:
                    d.rectangle((x, y - h, x + w, y), fill=c4(c))
                    d.rectangle((x, y - h + 8, x + w, y - h + 16), fill=c4(WHITE))
                else:
                    d.ellipse((x, y - w, x + w, y), fill=c4(c))
                x += w + 6
        return im
    return tex('blk_goods', f)


# ================================================================ apartment building (local = world at shift 0)
WIN_X = (-6.6, -2.2, 2.2, 6.6)
CURT = [(255, 120, 150), (255, 210, 80), (130, 200, 255), (180, 140, 255), (255, 160, 90), (140, 220, 140)]


def _window(k, x, y, w=2.4, h=3.0, seed=0, box=False, ac=False):
    """window on the facade plane z = BZ: frame, glass, curtains, sill, lintel (+flower box / AC)."""
    r = rng(21, seed)
    z = BZ
    k.cbox((w + 0.5, h + 0.5, 0.3), (x, y, z + 0.05), TEAL_D, ch=0.04)
    k.cbox((w, h, 0.3), (x, y, z + 0.12), GLASS, emit=0.12)
    k.cbox((0.16, h, 0.12), (x, y, z + 0.28), TEAL)
    k.cbox((w, 0.16, 0.12), (x, y + h * 0.15, z + 0.28), TEAL)
    c = CURT[int(r.integers(0, len(CURT)))]
    if r.random() < 0.75:
        k.cbox((w * 0.28, h * 0.9, 0.08), (x - w * 0.34, y, z + 0.2), c)
        k.cbox((w * 0.28, h * 0.9, 0.08), (x + w * 0.34, y, z + 0.2), c)
    k.cbox((w + 0.9, 0.3, 0.7), (x, y - h / 2 - 0.4, z + 0.3), TRIM, ch=0.05)
    k.cbox((w + 0.8, 0.5, 0.4), (x, y + h / 2 + 0.45, z + 0.2), TRIM, ch=0.05)
    k.cbox((0.5, 0.5, 0.45), (x, y + h / 2 + 0.5, z + 0.25), TRIM_D, ch=0.05)      # keystone
    if box:
        k.cbox((w + 0.2, 0.6, 0.8), (x, y - h / 2 - 0.85, z + 0.55), (170, 100, 60), ch=0.06)
        for i in range(5):
            px = x - w / 2 + 0.25 + i * (w - 0.5) / 4
            k.rock(int(r.integers(0, 99)), (px, y - h / 2 - 0.35, z + 0.6), (0.55, 0.45, 0.5), LEAF[i % 3])
            if i % 2 == 0:
                k.rock(int(r.integers(0, 99)), (px + 0.1, y - h / 2 - 0.1, z + 0.75), (0.28, 0.25, 0.25),
                       [(255, 80, 120), (255, 220, 60), (255, 140, 200)][i % 3])
    if ac:
        k.cbox((1.4, 1.0, 1.0), (x + 0.3, y - h / 2 + 0.55, z + 0.5), (220, 224, 230), ch=0.06)
        k.cbox((1.0, 0.6, 0.05), (x + 0.3, y - h / 2 + 0.55, z + 1.02), (150, 156, 166))


def _ap_body(k, out):
    W = AX1 - AX0
    H = TOP - SW
    k.cbox((W, H, DEPTH), (0, SW + H / 2, BZ - DEPTH / 2), BRICK)
    out.append(fq((W, H - 2.0), (0, SW + 2.0 + (H - 2.0) / 2, BZ + 0.02), (0, 0, 0),
                  _brick_img(W, H - 2.0, 'ap'), ('blk_brick', 'ap')))
    out.append(fq((DEPTH, H - 2.0), (AX1 + 0.02, SW + 2.0 + (H - 2.0) / 2, BZ - DEPTH / 2), (90, 0, 0),
                  _brick_img(DEPTH, H - 2.0, 'aps', BRICK_D), ('blk_brick', 'aps')))
    out.append(fq((DEPTH, H - 2.0), (AX0 - 0.02, SW + 2.0 + (H - 2.0) / 2, BZ - DEPTH / 2), (-90, 0, 0),
                  _brick_img(DEPTH, H - 2.0, 'aps', BRICK_D), ('blk_brick', 'aps')))
    # stone base band + basement grilles
    k.cbox((W + 0.3, 2.0, 0.5), (0, SW + 1.0, BZ + 0.1), STONE, ch=0.05)
    k.cbox((W + 0.4, 0.3, 0.7), (0, SW + 2.1, BZ + 0.15), STONE_D, ch=0.05)
    for x in (-6.4, 5.8):
        k.cbox((2.6, 1.0, 0.2), (x, SW + 1.0, BZ + 0.3), DARK)
        for i in range(5):
            k.cbox((0.08, 1.0, 0.1), (x - 1.0 + i * 0.5, SW + 1.0, BZ + 0.42), (90, 94, 110))
    # floor bands (cream string courses) + quoins
    for f in range(1, 6):
        y = SW + GF + (f - 1) * FL
        k.cbox((W + 0.3, 0.35, 0.45), (0, y - 0.1, BZ + 0.1), TRIM, ch=0.04)
    for sx in (-1, 1):
        for j in range(int(H / 1.4)):
            y = SW + 2.4 + j * 1.4
            if y > TOP - 1.0:
                break
            wq = 1.1 if j % 2 == 0 else 0.7
            k.cbox((wq, 0.6, 0.2), (sx * (W / 2 - wq / 2 + 0.05), y, BZ + 0.08), TRIM_D, ch=0.04)
    # cornice + parapet
    k.cbox((W + 1.2, 0.7, 1.4), (0, TOP - 0.2, BZ + 0.2), TRIM, ch=0.08)
    for i in range(18):
        k.cbox((0.4, 0.4, 0.4), (-W / 2 + 0.5 + i * (W - 1) / 17, TOP - 0.75, BZ + 0.6), TRIM_D)
    k.cbox((W + 0.4, 1.6, DEPTH), (0, TOP + 0.9, BZ - DEPTH / 2), BRICK_D)
    k.cbox((W + 0.8, 0.3, DEPTH + 0.6), (0, TOP + 1.85, BZ - DEPTH / 2), TRIM, ch=0.05)
    # upper windows (5 floors x 4)
    s = 0
    for f in range(5):
        y = SW + GF + f * FL + 2.0
        for i, x in enumerate(WIN_X):
            s += 1
            _window(k, x, y, seed=s, box=(i == 0 and f % 2 == 0) or (i == 1 and f == 3),
                    ac=(i == 1 and f in (1, 4)) or (i == 3 and f == 2))
    # side windows (visible in 3/4 views)
    for f in range(5):
        y = SW + GF + f * FL + 2.0
        for zc in (BZ - 4.0, BZ - 10.0):
            k.cbox((0.2, 2.6, 2.0), (AX1 + 0.08, y, zc), GLASS_D, emit=0.1)
            k.cbox((0.3, 0.3, 2.6), (AX1 + 0.12, y - 1.5, zc), TRIM)
            k.cbox((0.2, 2.6, 2.0), (AX0 - 0.08, y, zc), GLASS_D, emit=0.1)
            k.cbox((0.3, 0.3, 2.6), (AX0 - 0.12, y - 1.5, zc), TRIM)


def _ap_roof(k, out):
    zc = BZ - 8.0
    x = -3.5
    for sx in (-1, 1):
        for sz in (-1, 1):
            k.strut((x + sx * 1.3, TOP + 1.7, zc + sz * 1.3), (x + sx * 1.1, TOP + 4.7, zc + sz * 1.1), 0.14,
                    (110, 80, 60), n=5)
    k.cbox((3.4, 0.3, 3.4), (x, TOP + 4.8, zc), (110, 80, 60))
    k.frus(10, 1.9, 1.9, 3.6, (x, TOP + 6.75, zc), (176, 112, 66))
    for yy in (TOP + 5.6, TOP + 7.6):
        k.frus(10, 1.96, 1.96, 0.18, (x, yy, zc), DARK)
    k.frus(10, 2.1, 0.2, 1.7, (x, TOP + 9.4, zc), (150, 92, 54))
    k.cbox((3.2, 3.2, 3.0), (4.0, TOP + 3.3, BZ - 6.0), (200, 120, 90))
    k.cbox((3.6, 0.3, 3.4), (4.0, TOP + 5.0, BZ - 6.0), TRIM)
    k.strut((6.5, TOP + 1.7, BZ - 3.0), (6.5, TOP + 6.0, BZ - 3.0), 0.07, (150, 154, 166), n=4)
    k.strut((5.7, TOP + 5.2, BZ - 3.0), (7.3, TOP + 5.2, BZ - 3.0), 0.05, (150, 154, 166), n=4)


def _ap_ground(k, out):
    z = BZ
    # recessed entrance + double door
    k.cbox((4.4, 7.0, 0.2), (0, SW + 1.2 + 3.5, z + 0.12), TRIM, ch=0.05)      # surround
    k.cbox((3.6, 6.4, 0.3), (0, SW + 1.2 + 3.2, z + 0.15), (60, 50, 70))
    for sx in (-1, 1):
        x = sx * 0.88
        k.cbox((1.66, 5.2, 0.25), (x, SW + 1.2 + 2.6, z + 0.25), DOOR, ch=0.05)
        k.cbox((1.0, 2.4, 0.1), (x, SW + 1.2 + 3.4, z + 0.4), GLASS, emit=0.15)
        k.cbox((1.2, 0.9, 0.08), (x, SW + 1.2 + 1.0, z + 0.4), sh(DOOR, 0.82))
        k.cbox((0.12, 0.9, 0.18), (sx * 0.2, SW + 1.2 + 2.7, z + 0.46), (246, 196, 62))
    k.cbox((3.5, 1.0, 0.2), (0, SW + 1.2 + 5.75, z + 0.25), GLASS, emit=0.2)    # transom
    for i in range(5):
        k.cbox((0.1, 1.0, 0.1), (-1.4 + i * 0.7, SW + 1.2 + 5.75, z + 0.38), TRIM)
    # canopy (yellow, scalloped)
    cy = SW + 1.2 + 6.65
    k.cbox((5.4, 0.35, 2.4), (0, cy, z + 1.2), CANOPY, ch=0.06)
    k.cbox((5.6, 0.2, 2.5), (0, cy + 0.27, z + 1.2), CANOPY_D)
    for i in range(9):
        k.frus(6, 0.32, 0.0, 0.4, (-2.4 + i * 0.6, cy - 0.37, z + 2.4), CANOPY_D, rot=(0, 180, 0))
    for sx in (-1, 1):
        k.strut((sx * 2.5, cy + 0.2, z + 2.2), (sx * 2.5, cy + 2.0, z + 0.05), 0.06, DARK, n=4)
    # wall lamps
    for sx in (-1, 1):
        k.cbox((0.4, 0.5, 0.3), (sx * 2.7, SW + 6.0, z + 0.2), DARK)
        k.frus(8, 0.32, 0.26, 0.8, (sx * 2.7, SW + 6.55, z + 0.5), (255, 240, 200), emit=0.5)
    # stoop: landing + 3 steps, stone cheeks + black railings + newel globes
    top = SW + 1.2
    k.cbox((5.0, 1.2, 1.7), (0, SW + 0.6, z + 0.85), STONE, ch=0.05)
    k.cbox((5.0, 0.8, 0.8), (0, SW + 0.4, z + 2.1), STONE, ch=0.05)
    k.cbox((5.0, 0.4, 0.8), (0, SW + 0.2, z + 2.9), STONE, ch=0.05)
    for zz, yy in ((z + 1.7, top), (z + 2.5, SW + 0.8), (z + 3.3, SW + 0.4)):
        k.cbox((5.0, 0.08, 0.12), (0, yy - 0.02, zz - 0.04), STONE_D)
    for sx in (-1, 1):
        x = sx * 2.75
        k.cbox((0.5, 1.6, 3.4), (x, SW + 0.8, z + 1.7), STONE_D, ch=0.05)
        k.cbox((0.6, 0.6, 0.6), (x, SW + 1.9, z + 3.2), STONE_D, ch=0.06)
        k.frus(8, 0.12, 0.12, 2.6, (x, SW + 3.2, z + 3.2), DARK)
        k.frus(10, 0.36, 0.36, 0.7, (x, SW + 4.8, z + 3.2), (255, 246, 210), emit=0.45)
        k.strut((x, SW + 4.1, z + 3.2), (x, top + 2.6, z + 0.3), 0.07, DARK, n=5)
        for j in range(4):
            zz = z + 0.6 + j * 0.75
            yb = top if zz < z + 1.7 else SW + 1.6 - 0.25 * j
            k.cbox((0.06, 2.4, 0.06), (x, yb + 1.2, zz), DARK, cast=False)
    # ground-floor windows w/ flower boxes
    for x in (-6.0, 6.0):
        k.cbox((4.0, 4.2, 0.3), (x, SW + 4.6, z + 0.06), TEAL_D, ch=0.04)
        k.cbox((3.5, 3.7, 0.3), (x, SW + 4.6, z + 0.13), GLASS, emit=0.12)
        k.cbox((0.16, 3.7, 0.12), (x, SW + 4.6, z + 0.3), TEAL)
        k.cbox((4.4, 0.35, 0.8), (x, SW + 2.55, z + 0.35), TRIM, ch=0.05)
        k.cbox((4.3, 0.6, 0.4), (x, SW + 6.95, z + 0.2), TRIM, ch=0.05)
        c = CURT[1 if x < 0 else 2]
        k.cbox((1.0, 3.4, 0.08), (x - 1.25, SW + 4.6, z + 0.22), c)
        k.cbox((1.0, 3.4, 0.08), (x + 1.25, SW + 4.6, z + 0.22), c)
    # mailbox + buzzer panel by the door
    k.cbox((0.6, 1.0, 0.2), (2.45, SW + 3.8, z + 0.2), (246, 196, 62), ch=0.04)
    for i in range(3):
        k.cbox((0.12, 0.12, 0.06), (2.45, SW + 3.5 + i * 0.25, z + 0.33), DARK)


def _ap_fire_escape(k, out):
    x0, x1 = 0.9, 8.6
    xc = (x0 + x1) / 2
    zf = BZ + 1.7
    for f in range(5):
        y = SW + GF + f * FL - 0.05
        k.cbox((x1 - x0, 0.14, 1.7), (xc, y, BZ + 0.85), FIRE_D)
        for i in range(9):
            k.cbox((x1 - x0, 0.06, 0.06), (xc, y + 0.1, BZ + 0.2 + i * 0.19), FIRE)
        k.cbox((x1 - x0, 0.1, 0.1), (xc, y + 2.4, zf), FIRE)
        k.cbox((x1 - x0, 0.06, 0.06), (xc, y + 1.2, zf), FIRE)
        for sx in (x0, x1):
            k.cbox((0.1, 0.1, 1.7), (sx, y + 2.4, BZ + 0.85), FIRE)
            k.cbox((0.1, 2.4, 0.1), (sx, y + 1.2, zf), FIRE)
        for i in range(12):
            k.cbox((0.05, 2.4, 0.05), (x0 + 0.6 * (i + 0.5), y + 1.2, zf), FIRE, cast=False)
        for sx in (x0 + 0.1, x1 - 0.1):
            k.strut((sx, y - 0.05, BZ + 1.6), (sx, y - 1.1, BZ + 0.05), 0.06, FIRE_D, n=4)
        if f < 4:      # zig-zag stair to the next platform (alternating), just inside the rail
            a, b = (x0 + 0.6, x1 - 1.6) if f % 2 == 0 else (x1 - 0.6, x0 + 1.6)
            zs = BZ + 1.15
            for sz in (-0.4, 0.4):
                k.strut((a, y + 0.1, zs + sz), (b, y + FL, zs + sz), 0.07, FIRE, n=4)
            for i in range(10):
                u = (i + 0.5) / 10
                k.cbox((0.35, 0.06, 0.9), (a + (b - a) * u, y + 0.1 + FL * u, zs), FIRE_D)
    # raised drop ladder under the first platform
    y = SW + GF - 0.05
    for sx in (x1 - 1.6, x1 - 0.8):
        k.cbox((0.08, 3.4, 0.08), (sx, y - 1.7, zf - 0.1), FIRE)
    for i in range(7):
        k.cbox((0.8, 0.06, 0.06), (x1 - 1.2, y - 0.3 - i * 0.48, zf - 0.1), FIRE)


def _ap_static():
    if 'ap' in _C:
        return _C['ap']
    ch = _Chunks()
    for nm, fn in (('body', _ap_body), ('roof', _ap_roof), ('ground', _ap_ground), ('fire', _ap_fire_escape)):
        k = Kit('blk_ap_' + nm)
        out = []
        fn(k, out)
        ch.add(k.build() + out)
    _C['ap'] = ch.list
    return ch.list


def _shift_m(shift, wobble):
    """building pose: slide -X by SHIFT_D*shift, roll about the base edge by wobble deg."""
    M = trans(SHIFT_D * shift, 0.0, 0.0)
    if wobble:
        piv = AX0 if wobble > 0 else AX1
        M = M @ trans(piv, SW, BZ) @ rot_z(wobble) @ trans(-piv, -SW, -BZ)
    return M


def building_items(shift=0.0, wobble=0.0, cam=None):
    ch = _ap_static()
    if not shift and not wobble:
        return _gather(ch, cam)
    M = _shift_m(shift, wobble)
    out = []
    for items, c, r in ch:
        cc = (M @ np.array([*c, 1.0]))[:3]
        if _visible(cam, cc, r):
            out += _xf(items, M)
    return out


def jerk_k(t, t_boom):
    """shift for the BOOM: 0 before t_boom, 6-frame snap to ~1.12, damped wobble, settles at 1.0."""
    u = t - t_boom
    if u <= 0:
        return 0.0
    if u < 0.2:
        return 1.12 * ss(0.0, 0.2, u)
    v = u - 0.2
    return 1.0 + 0.12 * math.exp(-5.0 * v) * math.cos(16.0 * v)


def jerk_wobble(t, t_boom):
    """matching rock (deg) for block_items(wobble=...): lean into the jerk, ring out."""
    u = t - t_boom
    if u <= 0:
        return 0.0
    return -2.2 * math.sin(min(u, 2.0) * 14.0) * math.exp(-4.0 * u) * ss(0.0, 0.06, u)


# ================================================================ block: ground, neighbours, shop, furniture
def _g_ground(k, out):
    X0, X1 = -70.0, 80.0
    L, xc = X1 - X0, (X0 + X1) / 2
    k.cbox((L, SW, 8.0), (xc, SW / 2, -4.0), SIDEWALK, cast=False)
    for x in np.arange(X0, X1, 3.0):
        k.cbox((0.08, 0.02, 7.4), (float(x), SW + 0.005, -4.3), SIDEWALK_D, cast=False)
    k.cbox((L, 0.02, 0.08), (xc, SW + 0.005, -3.0), SIDEWALK_D, cast=False)
    k.cbox((L, SW + 0.05, 0.7), (xc, (SW + 0.05) / 2, -0.35), CURB, ch=0.06, cast=False)
    k.cbox((L, 0.1, 16.0), (xc, -0.05, 8.0), ASPH, cast=False)
    k.cbox((L, 0.02, 5.4), (xc, 0.005, 2.7), ASPH_L, cast=False)                  # parking lane
    k.cbox((L, 0.03, 0.18), (xc, 0.02, 5.5), LINE, cast=False)
    for dz in (-0.18, 0.18):
        k.cbox((L, 0.03, 0.14), (xc, 0.02, 10.0 + dz), YEL, cast=False)
    for x in np.arange(X0, X1, 6.0):
        k.cbox((3.0, 0.03, 0.16), (float(x), 0.02, 13.0), LINE, cast=False)
    # parking spot T-marks
    for x in (0.0, 11.2):
        k.cbox((0.18, 0.03, 1.8), (x, 0.02, 4.5), LINE, cast=False)
    k.cbox((L, SW + 0.05, 0.7), (xc, (SW + 0.05) / 2, 16.35), CURB, ch=0.06, cast=False)
    k.cbox((L, SW, 6.0), (xc, SW / 2, 19.7), SIDEWALK, cast=False)
    k.cbox((L, 0.6, 0.8), (xc, SW + 0.3, 23.1), (190, 120, 90), ch=0.06)           # low park kerb
    k.cbox((L + 60, 0.3, 120.0), (xc, 0.15, 84.4), (110, 196, 90), cast=False)      # park lawn
    k.cbox((L, 0.32, 3.0), (xc, 0.16, 29.0), (226, 206, 170), cast=False)              # park path
    r = rng(71, 0)
    for x in np.arange(-40.0, 50.0, 7.0):
        x = float(x) + float(r.uniform(-1.5, 1.5))
        z = float(r.uniform(25.0, 27.0))
        k.rock(int(r.integers(0, 99)), (x, 1.0, z), (2.0, 1.6, 1.8), LEAF[int(r.integers(0, 3))])
    for x in (-12.0, 9.0):
        k.cbox((4.0, 0.3, 1.2), (x, 1.5, 31.2), (200, 120, 70), ch=0.05)
        k.cbox((4.0, 1.2, 0.25), (x, 2.2, 31.8), (200, 120, 70), ch=0.05)
        for sx in (-1.6, 1.6):
            k.cbox((0.2, 1.4, 1.0), (x + sx, 0.85, 31.3), DARK)
    # side street at x 24.5..37 (crosswalk + road)
    k.cbox((12.0, 0.12, 30.0), (30.75, SW + 0.02, -15.0), ASPH, cast=False)
    k.cbox((0.7, SW + 0.05, 30.0), (24.4, (SW + 0.05) / 2, -15.0), CURB, cast=False)
    k.cbox((0.7, SW + 0.05, 30.0), (37.1, (SW + 0.05) / 2, -15.0), CURB, cast=False)
    for i in range(6):
        k.cbox((12.0, 0.03, 0.7), (30.75, SW + 0.09, -1.2 - i * 1.3), WHITE, cast=False)
    # alley + pit behind the apartment (revealed by the shift)
    k.cbox((4.0, 0.1, DEPTH), (AX1 - 1.6, SW + 0.02, BZ - DEPTH / 2), (110, 86, 64), cast=False)
    k.cbox((6.0, TOP, 0.4), (AX1 - 2.0, TOP / 2, BZ - DEPTH - 0.3), (90, 80, 96))
    k.cbox((3.5, 0.1, DEPTH), (-10.75, SW + 0.02, BZ - DEPTH / 2), (120, 120, 130), cast=False)
    k.cbox((3.5, 18, 0.4), (-10.75, 9, BZ - DEPTH + 2), (110, 104, 120))


def _g_shop(k, out):
    """mint corner shop next door (x 9.4..24, 2 storeys) with the ATM recess at x 12."""
    x0, x1 = AX1 + 0.4, 24.0
    xc, W = (x0 + x1) / 2, x1 - x0
    H = GF + FL + 1.2
    D = 12.0
    zb = BZ - D / 2
    ax, aw, ah, ad = 12.2, 3.8, 7.0, 1.4
    # wall pieces around the recess
    k.cbox((ax - aw / 2 - x0, H, D), ((x0 + ax - aw / 2) / 2, SW + H / 2, zb), MINT)
    k.cbox((x1 - ax - aw / 2, H, D), ((ax + aw / 2 + x1) / 2, SW + H / 2, zb), MINT)
    k.cbox((aw, H - ah, D), (ax, SW + ah + (H - ah) / 2, zb), MINT)
    k.cbox((aw, ah, D - ad), (ax, SW + ah / 2, zb - ad / 2), MINT)
    # recess: blue back + tiled sides + light strip + surround + overhang w/ card icon
    k.cbox((aw, ah, 0.1), (ax, SW + ah / 2, BZ - ad + 0.05), ATM_BLUE)
    for sx in (-1, 1):
        k.cbox((0.1, ah, ad), (ax + sx * (aw / 2 - 0.05), SW + ah / 2, BZ - ad / 2), (200, 224, 248))
    k.cbox((aw - 0.2, 0.15, 0.6), (ax, SW + ah - 0.1, BZ - ad / 2), (255, 255, 240), emit=0.9)
    k.cbox((aw + 1.0, 0.5, 0.4), (ax, SW + ah + 0.25, BZ + 0.2), ATM_BLUE, ch=0.05)
    for sx in (-1, 1):
        k.cbox((0.5, ah, 0.4), (ax + sx * (aw / 2 + 0.25), SW + ah / 2, BZ + 0.2), ATM_BLUE, ch=0.05)
    k.cbox((aw + 1.6, 1.4, 1.6), (ax, SW + ah + 1.2, BZ + 0.6), (240, 246, 255), ch=0.08)
    out.append(fq((1.8, 1.2), (ax, SW + ah + 1.2, BZ + 1.42), (0, 0, 0), _card_icon_img(), 'blk_cardicon'))
    out.append(SC.flat_quad((aw - 0.4, 3.0), (ax, SW + 0.03, BZ - ad / 2 + 0.6), (0, -90, 0),
                            SL.P._radial('glow', (200, 230, 255)), ('sl_glow', (200, 230, 255)),
                            blend='add', unlit=True, alpha=0.3, decal=True))
    # shop window + awning + door + crates
    wx0, wx1 = 15.0, 21.0
    k.cbox((wx1 - wx0 + 0.5, 5.0, 0.3), ((wx0 + wx1) / 2, SW + 3.6, BZ + 0.05), WHITE, ch=0.04)
    out.append(fq((wx1 - wx0, 4.4), ((wx0 + wx1) / 2, SW + 3.6, BZ + 0.22), (0, 0, 0), _goods_img(), 'blk_goods',
                  emit=0.2))
    k.cbox((wx1 - wx0 + 0.6, 0.4, 0.8), ((wx0 + wx1) / 2, SW + 0.9, BZ + 0.35), MINT_D, ch=0.05)
    k.cbox((2.2, 6.0, 0.3), (22.6, SW + 3.0, BZ + 0.05), WHITE)
    k.cbox((1.8, 5.6, 0.3), (22.6, SW + 2.8, BZ + 0.12), GLASS, emit=0.15)
    n = 10
    for j in range(n):
        x = 14.6 + (j + 0.5) * (x1 - 14.6) / n
        k.cbox(((x1 - 14.6) / n, 0.12, 2.6), (x, SW + 6.9, BZ + 1.2), (230, 50, 60) if j % 2 == 0 else WHITE,
               rot=(0, -22, 0), cast=False)
    k.cbox((x1 - 14.6, 0.5, 0.15), ((14.6 + x1) / 2, SW + 6.25, BZ + 2.4), (230, 50, 60))
    for i, (cx, col) in enumerate(((16.0, (255, 150, 40)), (18.0, (230, 50, 50)), (20.0, (120, 200, 60)))):
        k.cbox((1.8, 1.0, 1.2), (cx, SW + 1.2, BZ + 1.2), (190, 140, 90), ch=0.05)
        k.cbox((0.12, 1.2, 0.12), (cx - 0.7, SW + 0.6, BZ + 1.2), (150, 110, 70))
        k.cbox((0.12, 1.2, 0.12), (cx + 0.7, SW + 0.6, BZ + 1.2), (150, 110, 70))
        for j in range(6):
            k.rock(30 + i * 6 + j, (cx - 0.55 + (j % 3) * 0.55, SW + 1.85 + (j // 3) * 0.2, BZ + 0.95 + (j // 3) * 0.4),
                   (0.42, 0.4, 0.42), col)
    # upper storey windows + cornice
    for x in (11.0, 14.6, 18.2, 21.8):
        k.cbox((2.2, 2.6, 0.25), (x, SW + GF + 2.0, BZ + 0.05), WHITE, ch=0.04)
        k.cbox((1.8, 2.2, 0.25), (x, SW + GF + 2.0, BZ + 0.12), GLASS, emit=0.12)
        k.cbox((2.6, 0.3, 0.5), (x, SW + GF + 0.6, BZ + 0.25), WHITE)
    k.cbox((W + 0.6, 0.6, 0.9), (xc, SW + H, BZ + 0.1), WHITE, ch=0.06)
    k.cbox((W, 0.25, 0.5), (xc, SW + GF - 0.4, BZ + 0.15), WHITE)
    # corner side wall (faces +X) windows
    for zc in (-11.0, -15.0):
        k.cbox((0.25, 2.6, 2.2), (x1 + 0.05, SW + GF + 2.0, zc), GLASS, emit=0.1)


def _g_neighbours(out):
    """left neighbours + far right building via set_city.building (day), lifted onto the sidewalk."""
    raw = []
    CY.building(raw, -27.0, -12.5, BZ, 1, 4, 'stone_p', depth=12.0, seed=5)
    CY.building(raw, -45.0, -27.0, BZ, 1, 5, 'brick2', depth=12.0, seed=6,
                shop={'text': '', 'bg': (40, 120, 200), 'fg': WHITE, 'awn': ((40, 140, 210), WHITE)})
    CY.building(raw, 37.6, 54.0, BZ, 1, 4, 'stone_b', depth=12.0, seed=7)
    CY.building(raw, 54.0, 70.0, BZ, 1, 3, 'brick_or', depth=12.0, seed=8)
    out += SB_lift(raw, SW)


def SB_lift(items, y):
    T = trans(0, y, 0)
    for it in items:
        if it.get('m') is not None:
            it['m'] = T @ np.asarray(it['m'], float)
        elif 'pos' in it:
            p = it['pos']
            it['pos'] = (p[0], p[1] + y, p[2])
    return items


def _g_skyline(k, out):
    r = rng(51, 0)
    cols = [(150, 190, 236), (176, 168, 226), (140, 210, 214), (230, 190, 200), (200, 214, 240)]
    x = -110.0
    while x < 120:
        w = float(r.uniform(10, 18))
        h = float(r.uniform(34, 70))
        c = cols[int(r.integers(0, len(cols)))]
        z = float(r.uniform(-75, -55))
        k.cbox((w, h, 8), (x + w / 2, h / 2, z), c)
        for row in range(int(h / 5)):
            k.cbox((w * 0.8, 0.9, 0.1), (x + w / 2, 4 + row * 5, z + 4.05), sh(c, 0.86))
        if r.random() < 0.4:
            k.cbox((w * 0.5, 3, w * 0.5), (x + w / 2, h + 1.5, z), sh(c, 0.9))
        x += w + float(r.uniform(1, 5))


def _g_furniture(k, out):
    # lamp posts (day, unlit), trees, hydrant, parking meter, bin, bench, bike rack
    for x in (-15.0, 19.5, 44.0):
        k.frus(8, 0.2, 0.14, 11.0, (x, SW + 5.5, -1.1), (60, 70, 90))
        k.frus(8, 0.4, 0.4, 0.8, (x, SW + 0.4, -1.1), (60, 70, 90))
        k.strut((x, SW + 10.8, -1.1), (x, SW + 11.2, 0.6), 0.08, (60, 70, 90), n=5)
        k.frus(8, 0.5, 0.25, 0.6, (x, SW + 11.0, 0.8), (60, 70, 90))
        k.frus(8, 0.34, 0.34, 0.2, (x, SW + 10.65, 0.8), (255, 246, 220))
    tr = []
    for i, x in enumerate((-21.0, -33.0, 28.0 + 15.0, 50.0)):
        CY.city_tree(tr, x, -1.6, s=1.15, v=i, y0=SW)
    out += tr
    # hydrant
    hx = -12.4
    k.frus(8, 0.42, 0.42, 1.3, (hx, SW + 0.65, -1.2), (226, 40, 40))
    k.frus(8, 0.46, 0.2, 0.5, (hx, SW + 1.5, -1.2), (226, 40, 40))
    k.cbox((1.1, 0.3, 0.3), (hx, SW + 0.9, -1.2), (226, 40, 40), ch=0.06)
    k.frus(8, 0.5, 0.5, 0.15, (hx, SW + 0.07, -1.2), (190, 30, 30))
    # parking meter (no text)
    mx = -6.2
    k.frus(6, 0.1, 0.1, 3.2, (mx, SW + 1.6, -1.0), (90, 96, 110))
    k.cbox((0.6, 0.9, 0.45), (mx, SW + 3.5, -1.0), (90, 96, 110), ch=0.1)
    k.cbox((0.4, 0.35, 0.05), (mx, SW + 3.6, -0.76), (180, 230, 210), emit=0.3)
    # bin + bench by the shop corner, potted shrubs by the stoop
    k.frus(8, 0.6, 0.5, 1.9, (13.4 + 4.0, SW + 0.95, -1.2), (40, 130, 100))
    k.frus(8, 0.66, 0.66, 0.15, (17.4, SW + 1.95, -1.2), (30, 100, 80))
    for x in (-3.9, 3.9):
        k.frus(8, 0.6, 0.45, 1.0, (x, SW + 0.5, BZ + 0.8), (230, 120, 60))
        k.rock(int(abs(x) * 10), (x, SW + 1.5, BZ + 0.8), (1.0, 1.0, 1.0), LEAF[0])
    # alley bin on the left (in the 3.5 gap)
    k.cbox((2.0, 2.2, 1.6), (-10.75, SW + 1.1, BZ - 2.0), (40, 110, 160), ch=0.08)


def _block_static():
    if 'block' in _C:
        return _C['block']
    ch = _Chunks()
    for nm, fn in (('ground', _g_ground), ('shop', _g_shop), ('sky', _g_skyline), ('furn', _g_furniture)):
        k = Kit('blk_' + nm)
        out = []
        fn(k, out)
        ch.add(k.build() + out)
    nb = []
    _g_neighbours(nb)
    # split neighbours by x so close cams cull the far ones
    left = [it for it in nb if np.asarray(it.get('m', np.eye(4)))[0, 3] < 10]
    right = [it for it in nb if np.asarray(it.get('m', np.eye(4)))[0, 3] >= 10]
    ch.add(left)
    ch.add(right)
    _C['block'] = ch.list
    return ch.list


# ================================================================ stand-ins (props_hr replaces)
SEDAN = (5.4, 0.0, 2.9)         # centre on the road, faces +X (yaw 90), ~9 long x 4 wide assumed
SEDAN_LEN = 9.0
ATM = (12.2, SW, BZ - 0.2)       # ATM front-face base centre (recess back at z BZ-1.4)
SIGN = (-1.3, SW, BZ + 3.75)


def _sign_stand_in():
    if 'sign' in _C:
        return _C['sign']
    x, y, z = SIGN
    M = trans(x, y, z) @ rot_x(-14)
    k = Kit('blk_sign')
    k.cbox((2.5, 1.8, 0.1), (0, 0.9, 0), CARD, M=M)
    items = k.build()
    it = fq((2.42, 1.72), (0, 0.9, 0.06), (0, 0, 0), _sign_img(), 'blk_sign')
    it['m'] = M @ it['m']
    items.append(it)
    _C['sign'] = items
    return items


def _sedan_stand_in():
    if 'sedan' in _C:
        return _C['sedan']
    k = Kit('blk_sedan')
    M = trans(*SEDAN) @ rot_y(90)          # local +Z = car front
    silver, dk = (196, 204, 216), (60, 66, 80)
    k.cbox((3.9, 1.5, SEDAN_LEN), (0, 1.55, 0), silver, ch=0.15, M=M)
    k.cbox((3.5, 1.3, 4.6), (0, 2.9, -0.4), silver, ch=0.15, M=M)
    k.cbox((3.56, 1.0, 4.2), (0, 2.9, -0.4), (70, 110, 150), M=M)
    k.cbox((4.0, 0.5, 0.4), (0, 1.0, SEDAN_LEN / 2), dk, ch=0.08, M=M)
    k.cbox((4.0, 0.5, 0.4), (0, 1.0, -SEDAN_LEN / 2), dk, ch=0.08, M=M)
    for sx in (-1, 1):
        k.cbox((0.8, 0.4, 0.1), (sx * 1.3, 1.8, SEDAN_LEN / 2 + 0.02), (255, 250, 220), M=M, emit=0.4)
        for sz in (-1, 1):
            k.frus(10, 0.85, 0.85, 0.6, (sx * 1.85, 0.85, sz * 2.9), (34, 34, 40), rot=(0, 0, 90), M=M)
            k.frus(8, 0.45, 0.45, 0.64, (sx * 1.85, 0.85, sz * 2.9), (200, 200, 210), rot=(0, 0, 90), M=M)
    _C['sedan'] = k.build()
    return _C['sedan']


def _atm_stand_in():
    if 'atm' in _C:
        return _C['atm']
    x, y, z = ATM
    k = Kit('blk_atm')
    k.cbox((3.2, 6.2, 1.2), (x, y + 3.1, z - 0.6), (176, 184, 198), ch=0.08)
    k.cbox((2.6, 1.7, 0.1), (x, y + 4.6, z + 0.02), (40, 60, 90), emit=0.3)
    k.cbox((1.4, 0.9, 0.5), (x, y + 3.1, z + 0.2), (130, 138, 152))
    k.cbox((1.6, 0.18, 0.12), (x, y + 2.2, z + 0.05), DARK)
    _C['atm'] = k.build()
    return _C['atm']


# ================================================================ block API
def block_items(t=0.0, cam=None, shift=0.0, wobble=0.0, sign=True, sedan=True, atm=True):
    out = _gather(_block_static(), cam) + building_items(shift, wobble, cam)
    if shift > 0.04:
        out += _crack_items(min(1.0, shift))
    if sign:
        out += _xf(_sign_stand_in(), _shift_m(shift, wobble)) if shift else _sign_stand_in()
    if sedan:
        out += _sedan_stand_in()
    if atm:
        out += _atm_stand_in()
    return out


def _crack_items(k):
    """jagged dark cracks in the sidewalk along the building base + the strip the building slid off."""
    if 'crack' not in _C:
        kk = Kit('blk_crack')
        r = rng(61, 0)
        x = AX0 - 4.0
        z = BZ + 0.4
        while x < AX1 + 2.0:
            nx = x + float(r.uniform(0.8, 1.8))
            nz = BZ + 0.3 + float(r.uniform(0.0, 1.6))
            kk.strut((x, SW + 0.02, z), (nx, SW + 0.02, nz), 0.09, (60, 50, 50), n=4, cast=False)
            if r.random() < 0.5:
                kk.strut((nx, SW + 0.02, nz), (nx + float(r.uniform(-0.5, 0.5)), SW + 0.02, nz + 1.2), 0.06,
                         (60, 50, 50), n=4, cast=False)
            x, z = nx, nz
        _C['crack'] = kk.build()
    return _C['crack']


def dust_burst(tau, scale=1.0, shift=1.0):
    """faceted dust clouds along the building base (tau = s since the boom); gone by ~1 s."""
    out = []
    xs = np.linspace(AX0 - 1.0, AX1 + 1.0, 7) + SHIFT_D * shift
    for i, x in enumerate(xs):
        out += SB.dust_puff((float(x), SW + 0.4, BZ + 0.6), tau, scale=2.4 * scale, seed=i,
                            color=(232, 214, 186), n=6)
    return out


SKY = {'top': (64, 146, 246), 'horizon': (196, 230, 255), 'bottom': (160, 206, 240)}


def block_look(t=0.0, center=None, radius=40):
    return {'sky': dict(SKY),
            'light': {'dir': (0.5, -1.0, -0.62), 'ambient': 0.64, 'key': 0.46, 'color': (255, 248, 230),
                      'ambient_color': (236, 242, 255)},
            'shadows': {'strength': 0.34, 'radius': radius, 'soft': 1.1,
                        'center': tuple(center) if center is not None else (0.0, 0.0, -2.0)},
            'fog': {'color': (196, 230, 255), 'start': 70.0, 'end': 220.0, 'max': 0.5},
            'post': {'bloom': 0.28, 'vignette': 0.18, 'grade': (255, 250, 240), 'saturation': 1.16}}


# ================================================================ STAIRWELL (local coords, offset SO)
FR = 6.5                     # rise per flight
NST = 11                     # risers per flight
RUN = 0.7
FX = NST * RUN / 2           # flights span x -FX..FX (3.85)
LX = 7.6                     # walls at x +-LX
ZF0, ZF1 = -4.6, -0.6        # front band (odd flights, rise +X)
ZB0, ZB1 = -9.6, -5.0        # back band (even flights, rise -X)
ZBACK = -9.9
S_TOP = 4 * FR               # 26
S_CEIL = S_TOP + 14.0
RAIL = (226, 54, 60)
RAIL_D = (170, 36, 44)
WALLS = [(255, 228, 150), (170, 226, 210), (255, 196, 170), (190, 210, 255), (255, 228, 150)]
STEP = (236, 226, 214)
STEP_D = (170, 160, 170)
SLAB = (214, 206, 210)


def _flight(k, i):
    """flight i (0..3): steps + sloped stringer slab + rails."""
    y0 = i * FR
    front = i % 2 == 0
    z0, z1 = (ZF0, ZF1) if front else (ZB0, ZB1)
    zc, D = (z0 + z1) / 2, z1 - z0
    sgn = 1 if front else -1
    for s in range(NST):
        xa = -sgn * FX + sgn * s * RUN
        xm = xa + sgn * RUN / 2
        yt = y0 + (s + 1) * FR / NST
        k.cbox((RUN + 0.02, FR / NST, D), (xm, yt - FR / NST / 2, zc), STEP)
        k.cbox((0.1, 0.06, D), (xa + sgn * RUN - sgn * 0.05, yt + 0.01, zc), STEP_D)
    L = math.hypot(2 * FX, FR)
    a = math.degrees(math.atan2(FR, 2 * FX)) * sgn
    k.cbox((L, 0.5, D), (0, y0 + FR / 2 - 0.5, zc), SLAB, rot=(0, 0, a))
    # rails on both long edges
    for ze in (z0 + 0.12, z1 - 0.12):
        pa = (-sgn * FX, y0 + 2.4, ze)
        pb = (sgn * FX, y0 + FR + 2.4, ze)
        k.strut(pa, pb, 0.11, RAIL, n=6)
        k.strut((pa[0], pa[1] - 1.2, ze), (pb[0], pb[1] - 1.2, ze), 0.05, RAIL_D, n=4)
        for s in range(0, NST, 2):
            xm = -sgn * FX + sgn * (s + 0.5) * RUN
            yt = y0 + (s + 1) * FR / NST
            k.cbox((0.07, 2.4, 0.07), (xm, yt + 1.2, ze), RAIL_D, cast=False)
        for x, yb in ((-sgn * FX, y0), (sgn * FX, y0 + FR)):
            k.cbox((0.24, 2.8, 0.24), (x, yb + 1.4, ze), RAIL, ch=0.05)
            k.cbox((0.36, 0.2, 0.36), (x, yb + 2.85, ze), RAIL_D)


def _landing(k, out, j):
    """landing j (0..4) at y j*FR on the left (even j) or right (odd j)."""
    y = j * FR
    sgn = -1 if j % 2 == 0 else 1
    xc = sgn * (FX + LX) / 2
    w = LX - FX
    if j > 0:
        k.cbox((w, 0.6, ZF1 - ZB0), (xc, y - 0.3, (ZF1 + ZB0) / 2), SLAB)
        k.cbox((w, 0.08, ZF1 - ZB0), (xc, y + 0.01, (ZF1 + ZB0) / 2), (140, 120, 170))
        # front edge railing (camera side)
        ze = ZF1 - 0.12
        k.strut((xc - w / 2, y + 2.4, ze), (xc + w / 2, y + 2.4, ze), 0.11, RAIL, n=6)
        for i in range(6):
            k.cbox((0.07, 2.4, 0.07), (xc - w / 2 + (i + 0.5) * w / 6, y + 1.2, ze), RAIL_D, cast=False)
    # floor sign on the back wall (landings 0..3 = floors 1..4)
    if j < 4:
        col = [(40, 120, 220), (230, 70, 80), (30, 160, 120), (250, 150, 30)][j]
        out.append(fq((2.4, 2.4), (xc, y + 4.0, ZBACK + 0.08), (0, 0, 0), _floor_num_img(j + 1, col),
                      ('blk_floor', j + 1)))
    # apartment door on the side wall
    dx = sgn * (LX - 0.12)
    k.cbox((0.2, 6.2, 3.2), (dx, y + 3.1, -3.2), TRIM_D)
    k.cbox((0.25, 5.8, 2.7), (dx, y + 2.9, -3.2), [DOOR, (150, 80, 200), (40, 150, 110), (230, 110, 40),
                                                     (200, 60, 90)][j])
    k.frus(8, 0.14, 0.14, 0.12, (dx - sgn * 0.15, y + 2.9, -2.2), (246, 196, 62), rot=(0, 0, 90))
    k.cbox((0.1, 0.06, 2.0), (dx - sgn * 0.05, y + 0.04, -3.2), (180, 60, 60))      # doormat edge
    k.cbox((1.2, 0.05, 2.2), (dx - sgn * 0.7, y + 0.03, -3.2), (200, 90, 70), cast=False)


def _s_shell(k, out):
    H = S_CEIL
    k.cbox((2 * LX + 1, 0.4, 14.0), (0, -0.2, -3.0), (196, 150, 110))
    for x in np.arange(-LX, LX, 1.2):
        k.cbox((0.06, 0.02, 14.0), (float(x), 0.01, -3.0), (170, 126, 92), cast=False)
    # walls: per-storey colour bands
    for j in range(5):
        y0 = j * FR
        h = FR if j < 4 else H - S_TOP
        c = WALLS[j]
        k.cbox((2 * LX, h, 0.3), (0, y0 + h / 2, ZBACK - 0.15), c)
        for sx in (-1, 1):
            k.cbox((0.3, h, 14.0), (sx * (LX + 0.15), y0 + h / 2, -3.0), sh(c, 0.92))
        k.cbox((2 * LX, 0.3, 0.1), (0, y0 + 1.6, ZBACK + 0.02), sh(c, 0.8))
    k.cbox((2 * LX + 0.6, 0.6, 14.4), (0, H + 0.3, -3.0), (230, 230, 236))
    # skylight: emissive panel + frame + light shaft
    k.cbox((7.0, 0.2, 5.0), (0, H - 0.05, -4.5), (210, 240, 255), emit=1.0, cast=False)
    for i in range(4):
        k.cbox((0.15, 0.3, 5.2), (-3.5 + i * 7 / 3, H - 0.2, -4.5), (90, 100, 120))
    k.cbox((7.4, 0.3, 0.2), (0, H - 0.2, -2.0), (90, 100, 120))
    k.cbox((7.4, 0.3, 0.2), (0, H - 0.2, -7.0), (90, 100, 120))
    out.append({'kind': 'cyl', 'radius': 3.6, 'height': H - 4.0, 'segments': 8,
                'm': trans(0, (H + 4.0) / 2, -4.5), 'color': (255, 250, 220), 'blend': 'add', 'alpha': 0.07,
                'cast': False, 'unlit': True})
    out.append(sprite((0, H - 1.0, -4.5), 9.0, (230, 246, 255), 0.5))


def _stair_static():
    if 'stair' in _C:
        return _C['stair']
    ch = _Chunks()
    k = Kit('blk_s_shell')
    out = []
    _s_shell(k, out)
    ch.add([it for it in _xf(k.build() + out, trans(*SO))])
    for i in range(4):
        k = Kit('blk_s_fl%d' % i)
        out = []
        _flight(k, i)
        _landing(k, out, i)
        if i == 3:
            _landing(k, out, 4)
        ch.add(_xf(k.build() + out, trans(*SO)))
    _C['stair'] = ch.list
    return ch.list


def stair_items(t=0.0, cam=None):
    return _gather(_stair_static(), cam)


def stair_look(t=0.0, center=None):
    return {'sky': {'top': (200, 230, 255), 'horizon': (240, 236, 220), 'bottom': (220, 210, 200)},
            'light': {'dir': (0.35, -1.0, -0.45), 'ambient': 0.7, 'key': 0.4, 'color': (255, 248, 230),
                      'ambient_color': (255, 244, 236)},
            'shadows': {'strength': 0.3, 'radius': 22, 'soft': 1.3,
                        'center': tuple(center) if center is not None else _o((0.0, 4.0, -3.0), SO)},
            'post': {'bloom': 0.32, 'vignette': 0.2, 'grade': (255, 250, 242), 'saturation': 1.14}}


# march path: floor left -> flight 1 (front, +X) -> right landing -> flight 2 (back, -X) -> ... -> top left
ZFC, ZBC = (ZF0 + ZF1) / 2, (ZB0 + ZB1) / 2
LXC = (FX + LX) / 2


def _path_pts():
    pts = [(-LXC, 0.0, ZFC)]
    for i in range(4):
        y0 = i * FR
        front = i % 2 == 0
        sgn = 1 if front else -1
        z = ZFC if front else ZBC
        pts += [(-sgn * FX, y0, z), (sgn * FX, y0 + FR, z), (sgn * LXC, y0 + FR, z)]
        zn = ZBC if front else ZFC
        if i < 3:
            pts.append((sgn * LXC, y0 + FR, zn))
    return pts


_PP = _path_pts()
_PL = np.cumsum([0.0] + [math.dist(_PP[i], _PP[i + 1]) for i in range(len(_PP) - 1)])


def stair_path(s):
    """s 0..1 over the 4-flight march -> ((x, y, z) WORLD feet point on the tread line, yaw facing travel)."""
    d = cl(s) * _PL[-1]
    i = int(np.searchsorted(_PL, d, side='right') - 1)
    i = min(i, len(_PP) - 2)
    u = (d - _PL[i]) / max(1e-9, _PL[i + 1] - _PL[i])
    a, b = np.array(_PP[i]), np.array(_PP[i + 1])
    p = a + (b - a) * u
    if abs(b[1] - a[1]) > 1e-6:          # on a flight: sit on the tread midline (+ half a riser)
        p[1] = min(max(a[1], b[1]), p[1] + FR / NST / 2)
    dx, dz = b[0] - a[0], b[2] - a[2]
    yaw = math.degrees(math.atan2(dx, dz))
    return _o(tuple(float(v) for v in p), SO), yaw


# ================================================================ landmarks + cams
def _cam(pos, target, fov):
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in target), 'fov': fov}


_bump_x = SEDAN[0] + SEDAN_LEN / 2
BLOCK = {
    'stoop': (0.3, SW + 1.2, BZ + 1.1), 'stoop_yaw': 0.0,             # top landing in front of the door
    'stoop_sidewalk': (0.0, SW, BZ + 4.6),                            # on the sidewalk below the steps
    'door': (0.0, SW + 1.2, BZ + 0.3), 'door_size': (3.6, 6.4),
    'sign_spot': SIGN, 'sign_yaw': 0.0, 'sign_lean_deg': 14.0,
    'sedan_spot': SEDAN, 'sedan_yaw': 90.0, 'sedan_len_assumed': SEDAN_LEN,
    'front_bumper': (_bump_x, 1.0, SEDAN[2]),
    'crouch_spot': (_bump_x + 2.4, 0.0, SEDAN[2]), 'crouch_yaw': -90.0,     # lift_crouch k0 tip -> bumper
    'mechanic_spot': (SEDAN[0] + 2.9, 0.0, SEDAN[2] + 3.6), 'mechanic_yaw': 180.0,    # road-side FRONT wheel
    'wheel_front_road': (SEDAN[0] + 2.9, 0.85, SEDAN[2] + 1.85),
    'atm_spot': ATM, 'atm_recess': (12.2, SW, BZ - 1.4), 'atm_recess_size': (3.8, 7.0, 1.4),
    'atm_stand': (12.2, SW, BZ + 2.3), 'atm_yaw': 180.0, 'atm_seam_y': SW + 3.95,
    'atm_seam': (12.2, SW + 3.95, BZ - 0.2),
    'building_base': (0.0, SW, BZ), 'building_size': (AX1 - AX0, TOP + 2.0, DEPTH), 'shift_dx': SHIFT_D,
    'dust_burst': [(float(x), SW + 0.4, BZ + 0.6) for x in np.linspace(AX0 - 1.0, AX1 + 1.0, 7)],
    'roof_y': TOP + 2.0,
    'stair_path': stair_path, 'stair_start': stair_path(0.0)[0], 'stair_end': stair_path(1.0)[0],
    'stair_flight_rise': FR, 'stair_riser': FR / NST, 'stair_run': RUN, 'stair_steps': NST,
    'stair_flights': [(_o((-(1 if i % 2 == 0 else -1) * FX, i * FR, ZFC if i % 2 == 0 else ZBC), SO),
                       90.0 if i % 2 == 0 else -90.0) for i in range(4)], 'stair_floor_signs': [_o((-LXC if j % 2 == 0 else LXC, j * FR + 4.0, ZBACK), SO)
                                                   for j in range(4)],
}

_m1 = stair_path(0.105)[0]
CAMS = {
    # S02 b1: business beat - Milo on the stoop, door + canopy + cardboard sign
    'front_door': _cam((-0.2, 4.4, BZ + 21.0), (-0.4, 3.9, BZ + 1.5), 40),
    # S02 b2: side 3/4 from the road: Milo crouched at the front bumper, sedan, mechanic at the rear wheel
    'curb_lift': _cam((21.0, 6.0, 23.0), (10.0, 0.8, 3.0), 40),
    'lift_close': _cam((17.5, 3.4, 12.5), (11.4, 2.4, 2.8), 40),
    # S02 b3: Milo's head at the ATM seam, room for the cash fountain (upper left)
    'atm_close': _cam((19.6, 6.2, BZ + 9.5), (11.4, 4.4, BZ + 1.0), 42),
    # S02 b4: stairwell wide, Milo on flight 1 + fridge on the spike (headroom to ~y 15)
    'stairs_wide': _cam((_m1[0] + 4.0, 6.5, 13.5), (_m1[0] - 0.3, 7.4, -3.0), 46),
    # S04 b2-b3: whole building, vertical framing
    'exterior_wide': _cam((-1.0, 18.0, 92.0), (-0.5, 6.8, BZ), 42),
    # S04 b2: base + dust close
    'building_close': _cam((-15.0, 2.4, 13.0), (-3.5, 8.0, BZ), 50),
}


if __name__ == '__main__':
    import time
    for name, f in (('block', block_items), ('stair', stair_items)):
        t0 = time.time()
        a = f(0.5)
        print(name, len(a), f'{time.time() - t0:.2f}s')
