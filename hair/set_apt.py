"""set_apt.py - HAIR film S01, S03-S06: Milo's APARTMENT.  BEDROOM (morning), BATHROOM VANITY (big mirror),
LIVING ROOM (low ceiling, exposed wooden BEAM over Milo, sag + hole spots).  Low-poly, flat-shaded faceted geometry
merged per colour (set_court.Kit, cached), saturated toy palette, bright daylight.  No brands, no text but "7:00".

CONTRACT
    bed_items(t=0.0, cam=None, blanket=True) -> [items]   bedroom (BO offset); blanket covers a sitting Milo's legs.
    bed_look(t=0.0) -> look                                 warm morning light from the window.
    bath_items(t=0.0, cam=None) -> [items]                  bathroom vanity: sink, faucet, toothbrush cup, MIRROR
            opening in the wall z = BATH x-plane; the 'mirror' cam sits BEHIND the mirror plane looking +Z through it
            (glass faint + glare streaks), so Milo facing the mirror (yaw 180) is shot as his reflection.
    bath_look(t=0.0) -> look
    living_items(t=0.0, cam=None, tilt=0.0, hole=0, door=0.0) -> [items]   living room.  tilt = degrees the whole
            room rolls about Z through APT['tilt_pivot'] (the BOOM: ~2-4 deg); hole 0/1 opens the ceiling hole with
            ragged drywall teeth, shaft + lit upstairs bathroom + floor debris; door 0..1 opens the hallway door.
    living_look(t=0.0, center=None, radius=22) -> look      bright daylight, faces (+Z) front-lit.
    tilt_m(deg) -> 4x4      the matrix living_items applies; left-multiply your actor/prop items with tilt_items.
    tilt_items(items, deg) -> items (copies)
LANDMARKS  APT dict (world coords), CAMS dict (name -> cam).  Floor y 0, avatar 5.3, yaw 0 faces +Z (the cams).
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, trans, rot_x, rot_y, rot_z
import set_court as SC
import set_launch as SL

Kit, rng, mix, sh, cl, ss, tex, c4, font = SC.Kit, SC.rng, SC.mix, SC.sh, SC.cl, SC.ss, SC.tex, SC.c4, SC.font
sprite = SL.sprite
I4 = np.eye(4)
_C = {}

# ================================================================ palette
WALL = (250, 222, 158)       # living: butter yellow (Milo's blue tee pops)
WALL_D = (226, 190, 120)
TRIM = (252, 250, 244)
CEIL = (246, 240, 228)
FLOOR = (214, 150, 86)
FLOOR_D = (186, 120, 64)
BEAM = (150, 88, 44)
BEAM_D = (112, 62, 30)
BEAM_L = (184, 116, 62)
COUCH = (232, 92, 82)
COUCH_D = (196, 66, 64)
RUG_A = (44, 70, 150)
RUG_B = (255, 196, 64)
DOOR = (34, 164, 176)
DOOR_D = (22, 120, 132)
BRASS = (250, 200, 70)
WALNUT = (120, 72, 44)
INK = (28, 28, 36)
SKY_T = (110, 186, 255)
SKY_H = (200, 236, 255)
GREEN = (92, 196, 96)
PINK_INS = (255, 150, 180)
TILE = (150, 222, 214)
TILE_D = (110, 190, 186)
LAV = (214, 200, 248)
LAV_D = (172, 154, 222)
BED_Y = (255, 186, 72)
BED_O = (255, 140, 60)
WHITE = (248, 248, 250)
CHROME = (206, 214, 226)

# ================================================================ layout
# living room at the origin
LX0, LX1, LZ0, LZ1 = -9.0, 9.0, -5.0, 32.0      # no front wall: cams sit at +Z looking -Z
BEAM_UND = 6.4                                   # beam underside (standing Milo's spike tip touches it)
BEAM_W, BEAM_H = 0.9, 0.75
CEIL_Y = BEAM_UND + BEAM_H                       # 7.15 drywall underside
SLAB = 0.35
BEAM_Z = 0.0
JOISTS_Z = (-3.6,)                               # secondary beam (behind, smaller)
MILO = (0.0, 0.0, 0.0)
HX0, HX1, HZ0, HZ1 = -3.75, -1.2, 0.7, 3.0      # ceiling hole rectangle (in FRONT of the beam: visible)
HOLE_C = ((HX0 + HX1) / 2, (HZ0 + HZ1) / 2)
UP_Y = CEIL_Y + 0.95                             # upstairs floor top
SAG = (0.5, CEIL_Y, 1.45)
COUCH_C = (-4.0, 0.0, -2.9)                     # couch footprint centre (back against the back wall)
DOOR_X0, DOOR_X1, DOOR_H = 1.75, 3.95, 6.15
WIN_B = (-5.5, -2.1, 3.3, 5.9)                   # back-wall window x0, x1, y0, y1 (over the couch)
WIN_L = (1.0, 5.0, 2.6, 5.7)                     # left-wall window z0, z1, y0, y1
TV_C = (6.2, 0.0, -4.0)
TV_YAW = -18.0
# bedroom
BO = np.array([-200.0, 0.0, 0.0])
BX0, BX1, BZ0, BZ1, BCEIL = -6.0, 6.0, -5.0, 14.0, 8.0
BED_X, BED_W, BED_L, MATT_Y = -0.6, 4.0, 6.6, 1.95
# bathroom
AO = np.array([200.0, 0.0, 0.0])
AX0, AX1, AZ1, ACEIL = -5.0, 5.0, 10.0, 8.4
MIR = (-2.3, 2.3, 3.2, 7.9)                      # mirror opening x0, x1, y0, y1 in the plane z = 0
VAN_D, VAN_Y = 2.0, 3.05                         # vanity depth (z 0..2), counter top


def _o(o, p):
    return (float(o[0] + p[0]), float(o[1] + p[1]), float(o[2] + p[2]))


def _cam(pos, target, fov, roll=0.0):
    d = {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in target), 'fov': float(fov)}
    if roll:
        d['roll'] = float(roll)
    return d


# ================================================================ textures
def _floor_img():
    def f():
        W, H = 1024, 1536
        im = Image.new('RGBA', (W, H), c4(FLOOR))
        d = ImageDraw.Draw(im)
        r = rng(7101)
        pw = 64
        for i in range(W // pw):
            y = -r.uniform(0, 300)
            while y < H:
                L = r.uniform(220, 420)
                c = mix(FLOOR, FLOOR_D if r.random() < 0.5 else (232, 172, 104), r.uniform(0.1, 0.5))
                d.rectangle((i * pw + 2, y + 2, i * pw + pw - 3, y + L - 3), fill=c4(c))
                y += L
        return im
    return tex('apt_floor', f)


def _rug_img():
    def f():
        W, H = 720, 480
        im = Image.new('RGBA', (W, H), c4(RUG_A))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((18, 18, W - 19, H - 19), 28, outline=c4(RUG_B), width=14)
        for i in range(6):
            cx = 100 + i * 104
            for cy in (170, 310):
                d.polygon([(cx, cy - 46), (cx + 40, cy), (cx, cy + 46), (cx - 40, cy)],
                          fill=c4(RUG_B if (i + (cy > 200)) % 2 else (240, 90, 110)))
        return im
    return tex('apt_rug', f)


def _view_img(kind):
    """sunny outside view for a window: sky gradient, puffy clouds, toy buildings / trees."""
    def f():
        W, H = 512, 384
        a = np.zeros((H, W, 4), np.uint8)
        y = np.linspace(0, 1, H)[:, None]
        top, hor = (np.array(SKY_T), np.array(SKY_H)) if kind != 'morning' else \
            (np.array((150, 190, 255)), np.array((255, 214, 170)))
        a[..., :3] = (top * (1 - y) + hor * y)[:, None, :].astype(np.uint8).reshape(H, 1, 3)
        a[..., 3] = 255
        im = Image.fromarray(a, 'RGBA')
        d = ImageDraw.Draw(im)
        r = rng(7200, len(kind))
        if kind == 'morning':
            d.ellipse((330, 190, 430, 290), fill=(255, 246, 200, 255))
        for _ in range(4):
            x, yy = r.uniform(0, W), r.uniform(30, 150)
            for k in range(3):
                d.ellipse((x + k * 34 - 40, yy - 22 - (k == 1) * 14, x + k * 34 + 20, yy + 18), fill=(255, 255, 255, 255))
        x = -10
        while x < W:
            w = r.uniform(50, 110)
            h = r.uniform(110, 230)
            c = [(244, 150, 120), (140, 170, 230), (250, 210, 120), (170, 210, 170)][int(r.integers(0, 4))]
            d.rectangle((x, H - h, x + w, H), fill=c4(c))
            for wy in range(int(H - h + 14), H - 10, 30):
                for wx in range(int(x + 10), int(x + w - 14), 24):
                    d.rectangle((wx, wy, wx + 12, wy + 16), fill=c4(mix(c, (255, 255, 255), 0.55)))
            x += w + r.uniform(4, 16)
        for _ in range(5):
            x = r.uniform(0, W)
            d.ellipse((x - 34, H - 90, x + 34, H - 20), fill=c4(GREEN))
        return im
    return tex(('apt_view', kind), f)


def _tile_img(key, base, grout, n=(6, 6)):
    def f():
        W, H = 384, 384
        im = Image.new('RGBA', (W, H), c4(grout))
        d = ImageDraw.Draw(im)
        tw, th = W // n[0], H // n[1]
        for i in range(n[0]):
            for j in range(n[1]):
                c = base if (i + j) % 2 else mix(base, (255, 255, 255), 0.18)
                d.rectangle((i * tw + 3, j * th + 3, i * tw + tw - 4, j * th + th - 4), fill=c4(c))
        return im
    return tex(('apt_tile', key), f)


def _poster_img(kind):
    def f():
        W, H = 300, 400
        if kind == 'mtn':
            im = Image.new('RGBA', (W, H), c4((255, 236, 200)))
            d = ImageDraw.Draw(im)
            d.ellipse((180, 60, 260, 140), fill=c4((255, 120, 80)))
            d.polygon([(0, 330), (110, 150), (210, 330)], fill=c4((60, 120, 200)))
            d.polygon([(110, 330), (210, 200), (300, 330)], fill=c4((90, 170, 230)))
            d.rectangle((0, 330, W, H), fill=c4(GREEN))
        else:
            im = Image.new('RGBA', (W, H), c4((40, 50, 110)))
            d = ImageDraw.Draw(im)
            for i, c in enumerate([(255, 90, 120), (255, 200, 70), (90, 220, 200)]):
                d.ellipse((40 + i * 40, 60 + i * 90, 200 + i * 30, 220 + i * 90), fill=c4(c))
        d.rectangle((0, 0, W - 1, H - 1), outline=c4(WHITE), width=14)
        return im
    return tex(('apt_poster', kind), f)


def _tv_img(k):
    def f():
        W, H = 320, 190
        im = Image.new('RGBA', (W, H), c4((60, 150, 255)))
        d = ImageDraw.Draw(im)
        cols = [(255, 120, 90), (255, 220, 80), (110, 230, 140), (200, 120, 255)]
        d.rectangle((0, 120, W, H), fill=c4((90, 200, 110)))
        d.ellipse((30 + k * 40, 40, 110 + k * 40, 120), fill=c4(cols[k]))
        d.ellipse((220, 20, 280, 80), fill=c4((255, 240, 160)))
        return im
    return tex(('apt_tv', k), f)


def _clock_img():
    return SC.text_img('apt_clock', 200, 90, '7:00', (20, 20, 26), (255, 70, 70), size=70)


def _shaft_img():
    def f():
        W, H = 64, 256
        a = np.zeros((H, W, 4), np.uint8)
        x = np.abs(np.linspace(-1, 1, W))[None, :]
        y = np.linspace(0, 1, H)[:, None]
        al = np.clip(1 - x ** 2, 0, 1) * (1 - y) ** 1.2
        a[..., 0], a[..., 1], a[..., 2] = 255, 244, 210
        a[..., 3] = (al * 255).astype(np.uint8)
        return Image.fromarray(a, 'RGBA')
    return tex('apt_shaft', f)


# ================================================================ builders
def _wall(k, axis, fixed, u0, u1, y0, y1, th, color, holes=(), o=(0, 0, 0)):
    """wall slab spanning u (x if axis 'x' else z) u0..u1, y0..y1, centred on `fixed` (z or x), thickness th,
    with rectangular through-openings [(a0, a1, b0, b1)] (u range, y range; non-overlapping in u)."""
    def B(a0, a1, b0, b1):
        if a1 - a0 < 1e-3 or b1 - b0 < 1e-3:
            return
        cu, cy = (a0 + a1) / 2, (b0 + b1) / 2
        if axis == 'x':
            k.cbox((a1 - a0, b1 - b0, th), _o(o, (cu, cy, fixed)), color, ch=0.02)
        else:
            k.cbox((th, b1 - b0, a1 - a0), _o(o, (fixed, cy, cu)), color, ch=0.02)
    u = u0
    for a0, a1, b0, b1 in sorted(holes):
        B(u, a0, y0, y1)
        B(a0, a1, y0, b0)
        B(a0, a1, b1, y1)
        u = a1
    B(u, u1, y0, y1)


def _window(k, axis, fixed, a0, a1, b0, b1, inward, view, o=(0, 0, 0)):
    """white trim, sill, mullion cross, faint glass and an outside view quad set 4 units out."""
    w, h = a1 - a0, b1 - b0
    cu, cy = (a0 + a1) / 2, (b0 + b1) / 2
    s = inward

    def P(u, y, n):
        return _o(o, (u, y, fixed + n * s)) if axis == 'x' else _o(o, (fixed + n * s, y, u))

    def S(du, dy, dn):
        return (du, dy, dn) if axis == 'x' else (dn, dy, du)
    for y in (b0, b1):
        k.cbox(S(w + 0.5, 0.25, 0.5), P(cu, y, 0.05), TRIM, ch=0.04)
    for u in (a0, a1):
        k.cbox(S(0.25, h + 0.5, 0.5), P(u, cy, 0.05), TRIM, ch=0.04)
    k.cbox(S(w + 0.9, 0.18, 0.6), P(cu, b0 - 0.05, 0.35), TRIM, ch=0.04)        # sill
    k.cbox(S(0.12, h, 0.12), P(cu, cy, -0.1), TRIM, ch=0.02)
    k.cbox(S(w, 0.12, 0.12), P(cu, cy + 0.2, -0.1), TRIM, ch=0.02)
    yaw = (0.0 if s > 0 else 180.0) if axis == 'x' else (90.0 if s > 0 else -90.0)
    pv = P(cu, cy + 0.4, -6.0)
    k.quad((w * 3.2, h * 3.0), mat_trs(pv, (yaw, 0, 0)), _view_img(view), ('apt_view', view), unlit=True)


def _frame_pic(k, pos, yaw, size, kind):
    M = mat_trs(pos, (yaw, 0, 0))
    k.cbox((size[0] + 0.24, size[1] + 0.24, 0.12), (0, 0, 0), WALNUT, M=M, ch=0.03)
    k.quad(size, M @ trans(0, 0, 0.07), _poster_img(kind), ('apt_poster', kind))


def _couch(k, c):
    x, _, z = c
    W, D = 4.2, 2.1
    k.cbox((W, 1.1, D), (x, 0.85, z), COUCH_D, ch=0.12)
    for i in range(3):
        cx = x - W / 2 + 0.25 + (i + 0.5) * (W - 0.5) / 3
        k.cbox(((W - 0.5) / 3 - 0.06, 0.45, D - 0.55), (cx, 1.6, z + 0.25), COUCH, ch=0.14)
        k.cbox(((W - 0.5) / 3 - 0.06, 1.35, 0.55), (cx, 2.25, z - D / 2 + 0.4), COUCH, ch=0.16, rot=(0, -8, 0))
    for sx in (-1, 1):
        k.cbox((0.42, 1.75, D), (x + sx * (W / 2 - 0.12), 1.2, z), COUCH_D, ch=0.14)
    for sx in (-1, 1):
        for sz in (-1, 1):
            k.frus(4, 0.1, 0.07, 0.3, (x + sx * (W / 2 - 0.3), 0.15, z + sz * (D / 2 - 0.25)), WALNUT)
    k.cbox((0.9, 0.8, 0.3), (x - 1.15, 2.05, z + 0.0), (255, 200, 70), rot=(12, -14, 6), ch=0.12)    # throw pillow
    k.cbox((0.8, 0.75, 0.3), (x + 1.25, 2.0, z + 0.0), (80, 190, 210), rot=(-10, -14, -6), ch=0.12)


def _living_static():
    k = Kit('apt_living')
    # floor + rug
    k.cbox((LX1 - LX0, 0.4, LZ1 - LZ0), (0, -0.2, (LZ0 + LZ1) / 2), FLOOR_D, ch=0.02)
    k.quad((LX1 - LX0, LZ1 - LZ0), mat_trs((0, 0.005, (LZ0 + LZ1) / 2), (0, -90, 0)), _floor_img(), 'apt_floor')
    k.quad((8.4, 5.6), mat_trs((-2.2, 0.03, -0.9), (0, -90, 0)), _rug_img(), 'apt_rug')
    # walls
    _wall(k, 'x', LZ0 - 0.2, LX0 - 0.4, LX1 + 0.4, 0, CEIL_Y + 0.1, 0.4, WALL,
          holes=[(WIN_B[0], WIN_B[1], WIN_B[2], WIN_B[3]), (DOOR_X0, DOOR_X1, 0.0, DOOR_H)])
    _wall(k, 'z', LX0 - 0.2, LZ0, LZ1, 0, CEIL_Y + 0.1, 0.4, WALL, holes=[WIN_L])
    _wall(k, 'z', LX1 + 0.2, LZ0, LZ1, 0, CEIL_Y + 0.1, 0.4, WALL)
    # baseboards + crown trim
    for (sx, sz, px, pz) in (((LX1 - LX0), 0.12, 0, LZ0 + 0.06), (0.12, LZ1 - LZ0, LX0 + 0.06, (LZ0 + LZ1) / 2),
                             (0.12, LZ1 - LZ0, LX1 - 0.06, (LZ0 + LZ1) / 2)):
        k.cbox((sx, 0.45, sz), (px, 0.22, pz), TRIM, ch=0.03)
    # wall stripe (chair rail) for depth
    k.cbox((LX1 - LX0, 0.16, 0.14), (0, 2.4, LZ0 + 0.07), WALL_D, ch=0.03)
    _window(k, 'x', LZ0, WIN_B[0], WIN_B[1], WIN_B[2], WIN_B[3], 1, 'day')
    _window(k, 'z', LX0, WIN_L[0], WIN_L[1], WIN_L[2], WIN_L[3], 1, 'day')
    # door frame + hallway
    dc = (DOOR_X0 + DOOR_X1) / 2
    for x in (DOOR_X0 - 0.12, DOOR_X1 + 0.12):
        k.cbox((0.26, DOOR_H + 0.2, 0.6), (x, (DOOR_H + 0.2) / 2, LZ0 - 0.15), TRIM, ch=0.04)
    k.cbox((DOOR_X1 - DOOR_X0 + 0.5, 0.26, 0.6), (dc, DOOR_H + 0.12, LZ0 - 0.15), TRIM, ch=0.04)
    hz0, hz1 = LZ0 - 6.0, LZ0 - 0.4
    k.cbox((7.0, 0.3, 6.0), (dc, -0.15, (hz0 + hz1) / 2), (150, 140, 170), ch=0.02)
    k.cbox((7.0, 0.3, 6.0), (dc, CEIL_Y + 0.15, (hz0 + hz1) / 2), CEIL, ch=0.02)
    k.cbox((0.3, CEIL_Y, 6.0), (dc - 3.4, CEIL_Y / 2, (hz0 + hz1) / 2), (190, 220, 200), ch=0.02)
    k.cbox((0.3, CEIL_Y, 6.0), (dc + 3.4, CEIL_Y / 2, (hz0 + hz1) / 2), (190, 220, 200), ch=0.02)
    k.cbox((7.0, CEIL_Y, 0.3), (dc, CEIL_Y / 2, hz0), (176, 210, 190), ch=0.02)
    k.cbox((1.9, 5.6, 0.12), (dc - 1.0, 2.8, hz0 + 0.2), (170, 90, 70), ch=0.04)          # neighbour door
    k.frus(8, 0.35, 0.5, 0.3, (dc, CEIL_Y - 0.2, hz0 + 3.0), (255, 248, 220), emit=0.9)  # hall lamp
    # ceiling (hole region filled separately)
    zc = (LZ0 + LZ1) / 2
    yc = CEIL_Y + SLAB / 2
    k.cbox((HX0 - LX0 + 0.4, SLAB, LZ1 - LZ0), ((LX0 - 0.4 + HX0) / 2, yc, zc), CEIL, ch=0.02, emit=0.3)
    k.cbox((LX1 + 0.4 - HX1, SLAB, LZ1 - LZ0), ((LX1 + 0.4 + HX1) / 2, yc, zc), CEIL, ch=0.02, emit=0.3)
    k.cbox((HX1 - HX0, SLAB, HZ0 - LZ0), (HOLE_C[0], yc, (LZ0 + HZ0) / 2), CEIL, ch=0.02, emit=0.3)
    k.cbox((HX1 - HX0, SLAB, LZ1 - HZ1), (HOLE_C[0], yc, (LZ1 + HZ1) / 2), CEIL, ch=0.02, emit=0.3)
    # HERO beam (runs along X right over Milo) + secondary joists
    k.cbox((LX1 - LX0, BEAM_H, BEAM_W), (0, BEAM_UND + BEAM_H / 2, BEAM_Z), BEAM, ch=0.08)
    for x in (-6.0, -3.0, 3.0, 6.0):                                       # wood grain notches on the hero beam
        k.cbox((0.9, 0.06, BEAM_W + 0.02), (x + 0.4, BEAM_UND + 0.28, BEAM_Z), BEAM_D, ch=0.01)
    for x in (LX0 + 0.3, LX1 - 0.3):                                       # corbels at the walls
        k.cbox((0.6, 1.2, BEAM_W + 0.2), (x, BEAM_UND - 0.3, BEAM_Z), BEAM_D, ch=0.06)
    for z in JOISTS_Z:
        k.cbox((LX1 - LX0, 0.5, 0.6), (0, CEIL_Y - 0.25, z), BEAM_L, ch=0.06)
    # ceiling light (front of room, away from the sag)
    k.frus(8, 0.7, 0.9, 0.35, (3.4, CEIL_Y - 0.18, 5.0), (255, 250, 226), emit=0.85)
    # couch, floor lamp, plant
    _couch(k, COUCH_C)
    lx, lz = -7.7, -3.9
    k.frus(6, 0.45, 0.45, 0.12, (lx, 0.06, lz), INK)
    k.strut((lx, 0.1, lz), (lx, 4.3, lz), 0.07, INK)
    k.frus(8, 0.85, 0.5, 0.95, (lx, 4.5, lz), (255, 236, 170), emit=0.6)
    px, pz = -6.5, -4.3
    k.frus(7, 0.45, 0.6, 1.0, (px, 0.5, pz), (230, 110, 70))
    for i in range(7):
        a = i / 7 * 360
        k.cbox((0.35, 1.4, 0.08), (px + 0.3 * math.sin(math.radians(a)), 1.7, pz + 0.3 * math.cos(math.radians(a))),
               GREEN if i % 2 else (60, 160, 80), rot=(a, 28, 0), ch=0.03)
    # TV stand + TV
    M = mat_trs(TV_C, (TV_YAW, 0, 0))
    k.cbox((3.6, 1.5, 1.3), (0, 0.85, 0), WALNUT, M=M, ch=0.08)
    k.cbox((3.3, 0.08, 1.2), (0, 0.55, 0.06), sh(WALNUT, 0.7), M=M, ch=0.02)
    for sx in (-1, 1):
        k.frus(4, 0.1, 0.08, 0.2, (sx * 1.5, 0.1, 0.0), INK, M=M)
    k.cbox((0.5, 0.3, 0.4), (0, 1.75, 0), INK, M=M, ch=0.05)
    k.cbox((3.3, 1.95, 0.22), (0, 2.95, 0), INK, M=M, ch=0.06)
    # wall pictures + shelf
    _frame_pic(k, (-7.4, 4.4, LZ0 + 0.08), 0.0, (1.5, 2.0), 'mtn')
    _frame_pic(k, (LX1 - 0.08, 4.2, 5.5), -90.0, (1.6, 2.1), 'dots')
    k.cbox((2.4, 0.14, 0.7), (6.2, 5.3, LZ0 + 0.35), WALNUT, ch=0.03)
    for i, c in enumerate([(255, 90, 110), (90, 200, 230), (255, 210, 80), (130, 220, 120)]):
        k.cbox((0.32, 0.9 - 0.1 * (i % 2), 0.5), (5.4 + i * 0.36, 5.82 - 0.05 * (i % 2), LZ0 + 0.35), c, ch=0.03)
    # coat hooks + mat by the door
    k.cbox((2.2, 0.06, 1.2), (dc, 0.04, LZ0 + 0.8), (120, 90, 70), ch=0.02)
    return k.build()


def _door_items(door):
    k = Kit('apt_door_%d' % int(round(door * 20)))
    w = DOOR_X1 - DOOR_X0
    a = -95.0 * cl(door)
    M = trans(DOOR_X0 + 0.05, 0, LZ0 - 0.15) @ rot_y(a)
    k.cbox((w - 0.1, DOOR_H - 0.05, 0.2), (w / 2 - 0.05, (DOOR_H - 0.05) / 2, 0), DOOR, M=M, ch=0.05)
    for y in (1.6, 4.3):
        k.cbox((w - 0.7, 1.9, 0.06), (w / 2 - 0.05, y, 0.12), DOOR_D, M=M, ch=0.03)
    k.frus(8, 0.13, 0.13, 0.22, (w - 0.35, 3.0, 0.2), BRASS, rot=(0, 90, 0), M=M)
    k.cbox((0.5, 0.35, 0.05), (w / 2, 5.4, 0.12), BRASS, M=M, ch=0.02)                     # number plate
    return k.build()


def _hole_items():
    """ragged drywall teeth around the hole rectangle, shaft lining, broken lath, upstairs bathroom, debris."""
    k = Kit('apt_hole')
    r = rng(7301)
    y = CEIL_Y
    edges = [((HX0, HZ0), (HX1, HZ0), (0, 1)), ((HX1, HZ0), (HX1, HZ1), (-1, 0)),
             ((HX1, HZ1), (HX0, HZ1), (0, -1)), ((HX0, HZ1), (HX0, HZ0), (1, 0))]
    for (a, b, n) in edges:
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        m = int(L / 0.42) + 1
        yaw = math.degrees(math.atan2(n[0], n[1]))
        for i in range(m):
            u = (i + r.uniform(0.1, 0.9)) / m
            px, pz = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
            ln = r.uniform(0.2, 0.5)
            wd = r.uniform(0.35, 0.7)
            pitch = r.uniform(12, 48)
            M = trans(px - n[0] * 0.08, y + 0.12, pz - n[1] * 0.08) @ rot_y(yaw + r.uniform(-25, 25)) @ rot_x(pitch)
            k.frus(3, wd / 2, 0.03, ln * 1.6, (0, 0, ln * 0.8), CEIL if r.random() < 0.7 else (232, 222, 204),
                   rot=(0, 90, 0), sq=0.4, M=M)
            if r.random() < 0.35:                                            # torn paper face, darker
                k.cbox((wd * 0.6, 0.05, ln * 0.6), (0, -0.1, ln * 0.4), (210, 196, 170), M=M, ch=0.01)
    # shaft lining (dark cavity, joist ends, insulation)
    y0, y1 = CEIL_Y + 0.05, UP_Y
    hc, hy = HOLE_C, (y0 + y1) / 2
    for sx in (-1, 1):
        x = HX0 - 0.1 if sx < 0 else HX1 + 0.1
        k.cbox((0.2, y1 - y0, HZ1 - HZ0 + 0.4), (x, hy, hc[1]), (176, 124, 80), ch=0.02)
    for sz in (-1, 1):
        z = HZ0 - 0.1 if sz < 0 else HZ1 + 0.1
        k.cbox((HX1 - HX0 + 0.4, y1 - y0, 0.2), (hc[0], hy, z), (160, 110, 70), ch=0.02)
    for i in range(5):
        x = HX0 + 0.1 + r.uniform(0, HX1 - HX0 - 0.2)
        z = HZ0 + 0.05 if i % 2 else HZ1 - 0.05
        k.rock(7310 + i, (x, hy + r.uniform(-0.1, 0.2), z), (0.2, 0.16, 0.16), PINK_INS)
    for i, z in enumerate((HZ0 + 0.5, HZ1 - 0.6)):                          # snapped joist stubs
        L = r.uniform(0.5, 0.9)
        k.cbox((L, 0.4, 0.35), (HX0 + L / 2 - 0.05, y0 + 0.55, z), BEAM_L, rot=(0, 0, -14), ch=0.04)
        k.cbox((L * 0.8, 0.4, 0.35), (HX1 - L * 0.4 + 0.05, y0 + 0.5, z + 0.2), BEAM_L, rot=(0, 0, 18), ch=0.04)
    # broken water pipe stub
    k.strut((HX1 + 0.05, UP_Y - 0.1, HZ1 - 0.4), (HX1 - 0.45, UP_Y - 0.55, HZ1 - 0.4), 0.09, CHROME)
    # upstairs bathroom (only seen through the hole)
    ux0, ux1, uz0, uz1 = HX0 - 3.5, HX1 + 3.5, HZ0 - 3.5, HZ1 + 3.5
    top = UP_Y + 6.5
    ucx, ucz = (ux0 + ux1) / 2, (uz0 + uz1) / 2
    for sx in (-1, 1):
        x = ux0 if sx < 0 else ux1
        k.quad((uz1 - uz0, top - UP_Y), mat_trs((x, (UP_Y + top) / 2, ucz), (90 if sx < 0 else -90, 0, 0)),
               _tile_img('up', (170, 210, 250), (240, 246, 255)), ('apt_tile', 'up', sx))
    for sz in (-1, 1):
        z = uz0 if sz < 0 else uz1
        k.quad((ux1 - ux0, top - UP_Y), mat_trs((ucx, (UP_Y + top) / 2, z), (0 if sz < 0 else 180, 0, 0)),
               _tile_img('up', (170, 210, 250), (240, 246, 255)), ('apt_tile', 'up', 'z', sz))
    k.cbox((ux1 - ux0, 0.2, uz1 - uz0), (ucx, top + 0.1, ucz), (236, 240, 250), ch=0.02)
    k.frus(8, 0.8, 0.9, 0.3, (hc[0], top - 0.15, hc[1]), (255, 252, 230), emit=1.0)
    k.cbox((2.4, 0.12, 0.12), (hc[0], UP_Y + 3.6, uz0 + 0.12), CHROME, ch=0.02)              # towel bar + towel
    k.cbox((1.4, 1.8, 0.1), (hc[0], UP_Y + 2.8, uz0 + 0.2), (255, 120, 150), ch=0.03)
    # plaster debris on the floor (ring left clear for the toilet landing)
    for i in range(16):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(1.25, 2.3)
        s = r.uniform(0.12, 0.32)
        k.rock(7330 + i, (hc[0] + d * math.cos(a), s * 0.4, hc[1] + d * math.sin(a) * 0.8), (s, s * 0.6, s),
               CEIL if i % 3 else (220, 210, 190), rot=(r.uniform(0, 360), 0, 0))
    return k.build()


def _plug_items():
    k = Kit('apt_plug')
    k.cbox((HX1 - HX0 + 0.02, SLAB, HZ1 - HZ0 + 0.02), (HOLE_C[0], CEIL_Y + SLAB / 2, HOLE_C[1]), CEIL, ch=0.0, emit=0.3)
    return k.build()


def _living_anim(t):
    k = int(t * 0.8) % 4
    M = mat_trs(TV_C, (TV_YAW, 0, 0)) @ trans(0, 2.97, 0.12)
    out = [{'kind': 'quad', 'size': (3.0, 1.7), 'img': _tv_img(k), 'tex_key': ('apt_tv', k), 'm': M, 'unlit': True,
            'emit': 0.4, 'cast': False}]
    # sun shafts from the windows (additive, gentle breathing)
    b = 0.16 + 0.03 * math.sin(t * 1.3)
    cx = (WIN_B[0] + WIN_B[1]) / 2
    out.append({'kind': 'quad', 'size': (3.2, 6.5), 'img': _shaft_img(), 'tex_key': 'apt_shaft',
                'm': mat_trs((cx + 0.6, 2.5, LZ0 + 2.6), (0, -55, 0)) @ trans(0, 0, 0), 'blend': 'add', 'alpha': b,
                'cast': False})
    zc = (WIN_L[0] + WIN_L[1]) / 2
    out.append({'kind': 'quad', 'size': (3.8, 7.0), 'img': _shaft_img(), 'tex_key': 'apt_shaft',
                'm': mat_trs((LX0 + 2.6, 2.4, zc), (90, -55, 0)), 'blend': 'add', 'alpha': b * 0.9, 'cast': False})
    return out


def _hole_light(t):
    """warm light + plaster dust pouring down through the open hole (additive, breathing)."""
    out = []
    out.append(sprite((HOLE_C[0], UP_Y + 0.3, HOLE_C[1]), 3.4, (255, 246, 210), alpha=0.55))
    for i in range(10):
        r = rng(7350, i)
        y = CEIL_Y - ((t * r.uniform(0.6, 1.2) + r.uniform(0, 1)) % 1.0) * CEIL_Y
        out.append(sprite((HOLE_C[0] + r.uniform(-1.0, 1.0), y, HOLE_C[1] + r.uniform(-0.8, 0.8)), 0.18,
                          (255, 250, 236), alpha=0.5))
    return out


def tilt_m(deg):
    if not deg:
        return I4
    p = APT['tilt_pivot']
    return trans(*p) @ rot_z(float(deg)) @ trans(-p[0], -p[1], -p[2])


def tilt_items(items, deg):
    if not deg:
        return list(items)
    T = tilt_m(deg)
    out = []
    for it in items:
        n = dict(it)
        if n.get('billboard'):
            p = np.asarray(n.get('pos', np.asarray(n.get('m', I4))[:3, 3]), float)
            n['pos'] = tuple((T @ np.r_[p[:3], 1.0])[:3])
            n.pop('m', None)
        else:
            m = n.pop('m', None)
            if m is None:
                m = mat_trs(n.pop('pos', (0, 0, 0)), n.pop('rot', (0, 0, 0)))
            n['m'] = T @ np.asarray(m, float)
        out.append(n)
    return out


def living_items(t=0.0, cam=None, tilt=0.0, hole=0, door=0.0):
    if 'liv' not in _C:
        _C['liv'] = _living_static()
        _C['hole'] = _hole_items()
        _C['plug'] = _plug_items()
    dk = int(round(cl(door) * 20))
    if ('door', dk) not in _C:
        _C[('door', dk)] = _door_items(dk / 20)
    items = _C['liv'] + (_C['hole'] if hole else _C['plug']) + _C[('door', dk)] + _living_anim(t)
    if hole:
        items = items + _hole_light(t)
    return tilt_items(items, tilt) if tilt else list(items)


def living_look(t=0.0, center=None, radius=22):
    return {'sky': {'top': SKY_T, 'horizon': SKY_H},
            'light': {'dir': (0.42, -0.8, -0.62), 'ambient': 0.7, 'key': 0.42, 'color': (255, 246, 226),
                      'ambient_color': (250, 244, 255)},
            'shadows': {'strength': 0.32, 'radius': radius, 'soft': 1.4,
                        'center': tuple(center) if center is not None else (0.0, 0.0, 0.5)},
            'post': {'bloom': 0.2, 'vignette': 0.12, 'grade': (255, 251, 244), 'saturation': 1.1}}


# ================================================================ bedroom
def _bed_static():
    k = Kit('apt_bed')
    o = BO
    _wall(k, 'x', BZ0 - 0.2, BX0 - 0.4, BX1 + 0.4, 0, BCEIL, 0.4, LAV, holes=[(2.2, 5.0, 3.0, 6.4)], o=o)
    _wall(k, 'z', BX0 - 0.2, BZ0, BZ1, 0, BCEIL, 0.4, LAV, o=o)
    _wall(k, 'z', BX1 + 0.2, BZ0, BZ1, 0, BCEIL, 0.4, LAV, o=o)
    k.cbox((BX1 - BX0, 0.4, BZ1 - BZ0), _o(o, (0, -0.2, (BZ0 + BZ1) / 2)), FLOOR_D, ch=0.02)
    k.quad((BX1 - BX0, BZ1 - BZ0), mat_trs(_o(o, (0, 0.005, (BZ0 + BZ1) / 2)), (0, -90, 0)), _floor_img(), 'apt_floor')
    k.cbox((BX1 - BX0 + 0.8, 0.3, BZ1 - BZ0), _o(o, (0, BCEIL + 0.15, (BZ0 + BZ1) / 2)), CEIL, ch=0.02)
    k.cbox((BX1 - BX0, 0.4, 0.12), _o(o, (0, 0.2, BZ0 + 0.06)), TRIM, ch=0.03)
    _window(k, 'x', BZ0, 2.2, 5.0, 3.0, 6.4, 1, 'morning', o=o)
    for sx in (-1, 1):                                                       # curtains
        k.cbox((0.6, 4.4, 0.18), _o(o, (3.6 + sx * 1.85, 4.6, BZ0 + 0.4)), (255, 120, 140), ch=0.08)
    k.strut(_o(o, (1.6, 6.85, BZ0 + 0.35)), _o(o, (5.6, 6.85, BZ0 + 0.35)), 0.06, WALNUT)
    # bed: frame, headboard, mattress, pillow
    z0 = BZ0 + 0.05
    zc = z0 + BED_L / 2
    k.cbox((BED_W + 0.3, 0.9, BED_L), _o(o, (BED_X, 0.65, zc)), WALNUT, ch=0.08)
    for sx in (-1, 1):
        k.frus(4, 0.14, 0.12, 0.25, _o(o, (BED_X + sx * (BED_W / 2 - 0.1), 0.12, z0 + 0.2)), WALNUT)
        k.frus(4, 0.14, 0.12, 0.25, _o(o, (BED_X + sx * (BED_W / 2 - 0.1), 0.12, z0 + BED_L - 0.2)), WALNUT)
    k.cbox((BED_W + 0.5, 3.8, 0.35), _o(o, (BED_X, 1.9, z0 + 0.15)), (150, 92, 54), ch=0.1)
    k.cbox((BED_W - 0.4, 2.0, 0.1), _o(o, (BED_X, 2.6, z0 + 0.35)), (186, 120, 70), ch=0.05)
    k.cbox((BED_W, MATT_Y - 1.1, BED_L - 0.4), _o(o, (BED_X, (MATT_Y + 1.1) / 2, zc + 0.15)), WHITE, ch=0.14)
    k.cbox((BED_W - 0.6, 0.6, 1.3), _o(o, (BED_X, MATT_Y + 0.3, z0 + 1.15)), WHITE, rot=(0, -18, 0), ch=0.24)
    # nightstand + lamp + clock
    nx, nz = BED_X + BED_W / 2 + 1.1, z0 + 0.9
    k.cbox((1.6, 1.9, 1.4), _o(o, (nx, 0.95, nz)), (120, 200, 210), ch=0.08)
    k.cbox((1.3, 0.6, 0.06), _o(o, (nx, 1.2, nz + 0.72)), (90, 170, 186), ch=0.03)
    k.frus(8, 0.08, 0.08, 0.1, _o(o, (nx, 1.2, nz + 0.78)), BRASS, rot=(0, 90, 0))
    k.frus(6, 0.32, 0.22, 0.25, _o(o, (nx - 0.3, 2.02, nz - 0.2)), BRASS)
    k.strut(_o(o, (nx - 0.3, 2.1, nz - 0.2)), _o(o, (nx - 0.3, 2.9, nz - 0.2)), 0.05, BRASS)
    k.frus(8, 0.55, 0.32, 0.6, _o(o, (nx - 0.3, 3.15, nz - 0.2)), (255, 240, 180), emit=0.5)
    k.cbox((0.85, 0.5, 0.4), _o(o, (nx + 0.35, 2.15, nz + 0.25)), (255, 90, 90), rot=(-15, 0, 0), ch=0.06)
    Mc = mat_trs(_o(o, (nx + 0.35, 2.15, nz + 0.25)), (-15, 0, 0)) @ trans(0, 0.0, 0.21)
    k.quad((0.66, 0.3), Mc, _clock_img(), 'apt_clock', unlit=True)
    # poster, rug, dresser
    _frame_pic(k, _o(o, (-3.9, 4.6, BZ0 + 0.08)), 0.0, (1.7, 2.2), 'dots')
    k.quad((5.0, 3.4), mat_trs(_o(o, (BED_X + 0.5, 0.02, z0 + BED_L + 1.6)), (0, -90, 0)), _rug_img(), 'apt_rug')
    k.cbox((0.9, 2.6, 2.6), _o(o, (BX0 + 0.5, 1.3, 2.6)), (255, 170, 90), ch=0.08)
    return k.build()


def _blanket():
    k = Kit('apt_blanket')
    o = BO
    z0 = BZ0 + 0.05
    z1 = z0 + BED_L - 0.1
    za = z0 + 2.15
    k.cbox((BED_W + 0.2, 0.55, z1 - za), _o(o, (BED_X, MATT_Y + 0.27, (za + z1) / 2)), BED_Y, ch=0.16)
    k.cbox((BED_W + 0.24, 0.3, 0.6), _o(o, (BED_X, MATT_Y + 0.5, za + 0.3)), WHITE, ch=0.12)     # fold
    for i in range(3):
        k.cbox((BED_W + 0.24, 0.57, 0.35), _o(o, (BED_X, MATT_Y + 0.28, za + 1.2 + i * 1.1)), BED_O, ch=0.1)
    k.cbox((BED_W - 0.4, 0.95, 1.6), _o(o, (BED_X, MATT_Y + 0.45, z1 - 1.3)), BED_Y, ch=0.4)        # feet hump
    for sx in (-1, 1):
        k.cbox((0.12, 1.1, z1 - za), _o(o, (BED_X + sx * (BED_W / 2 + 0.1), MATT_Y - 0.25, (za + z1) / 2)), BED_Y,
               ch=0.05)
    return k.build()


def bed_items(t=0.0, cam=None, blanket=True):
    if 'bed' not in _C:
        _C['bed'] = _bed_static()
        _C['blanket'] = _blanket()
    out = list(_C['bed']) + (_C['blanket'] if blanket else [])
    b = 0.2 + 0.04 * math.sin(t * 1.1)
    out.append({'kind': 'quad', 'size': (3.6, 8.0), 'img': _shaft_img(), 'tex_key': 'apt_shaft',
                'm': mat_trs(_o(BO, (2.6, 3.4, BZ0 + 3.1)), (18, -52, 0)), 'blend': 'add', 'alpha': b, 'cast': False})
    for i in range(9):                                                       # dust motes in the sunbeam
        r = rng(7400, i)
        ph = r.uniform(0, 6.28)
        p = (2.0 + r.uniform(-0.8, 1.6) + 0.15 * math.sin(t * 0.7 + ph), 2.8 + r.uniform(0, 2.4) + 0.12 * math.sin(t * 0.5 + ph * 2),
             BZ0 + 2.0 + r.uniform(0, 2.5))
        out.append(sprite(_o(BO, p), 0.14, (255, 244, 200), alpha=0.55))
    return out


def bed_look(t=0.0):
    return {'sky': {'top': (150, 190, 255), 'horizon': (255, 214, 170)},
            'light': {'dir': (-0.45, -0.75, -0.45), 'ambient': 0.72, 'key': 0.48, 'color': (255, 226, 180),
                      'ambient_color': (236, 226, 255)},
            'shadows': {'strength': 0.3, 'radius': 14, 'soft': 1.4, 'center': APT['bed_sit']},
            'post': {'bloom': 0.24, 'vignette': 0.14, 'grade': (255, 246, 232), 'saturation': 1.1}}


# ================================================================ bathroom
def _bath_static():
    k = Kit('apt_bath')
    o = AO
    tile = _tile_img('bath', TILE, (244, 250, 250))
    # mirror wall z 0 (opening = the mirror), room on +Z
    _wall(k, 'x', -0.2, AX0 - 0.4, AX1 + 0.4, 0, ACEIL, 0.4, TILE_D, holes=[MIR], o=o)
    _wall(k, 'z', AX0 - 0.2, 0, AZ1, 0, ACEIL, 0.4, TILE_D, o=o)
    _wall(k, 'z', AX1 + 0.2, 0, AZ1, 0, ACEIL, 0.4, TILE_D, o=o)
    _wall(k, 'x', AZ1 + 0.2, AX0 - 0.4, AX1 + 0.4, 0, ACEIL, 0.4, TILE_D, o=o)
    k.quad((AX1 - AX0, ACEIL), mat_trs(_o(o, (0, ACEIL / 2, AZ1 - 0.01)), (180, 0, 0)), tile, ('apt_tile', 'bath', 1))
    k.quad((AZ1, ACEIL), mat_trs(_o(o, (AX0 + 0.01, ACEIL / 2, AZ1 / 2)), (90, 0, 0)), tile, ('apt_tile', 'bath', 2))
    k.quad((AZ1, ACEIL), mat_trs(_o(o, (AX1 - 0.01, ACEIL / 2, AZ1 / 2)), (-90, 0, 0)), tile, ('apt_tile', 'bath', 3))
    k.cbox((AX1 - AX0, 0.3, AZ1), _o(o, (0, -0.15, AZ1 / 2)), (236, 240, 246), ch=0.02)
    k.quad((AX1 - AX0, AZ1), mat_trs(_o(o, (0, 0.005, AZ1 / 2)), (0, -90, 0)),
           _tile_img('bfloor', (250, 250, 252), (190, 200, 214), (8, 8)), 'apt_bfloor')
    k.cbox((AX1 - AX0 + 0.8, 0.3, AZ1 + 0.4), _o(o, (0, ACEIL + 0.15, AZ1 / 2)), CEIL, ch=0.02)
    # mirror frame (protrudes both sides so it reads from the cam behind the plane)
    x0, x1, y0, y1 = MIR
    for y in (y0, y1):
        k.cbox((x1 - x0 + 0.6, 0.3, 0.9), _o(o, (0, y, -0.2)), WHITE, ch=0.06)
    for x in (x0, x1):
        k.cbox((0.3, y1 - y0 + 0.6, 0.9), _o(o, (x, (y0 + y1) / 2, -0.2)), WHITE, ch=0.06)
    # vanity light bar above the mirror
    k.cbox((x1 - x0, 0.35, 0.3), _o(o, (0, y1 + 0.42, 0.15)), CHROME, ch=0.05)
    for i in range(4):
        k.frus(8, 0.2, 0.2, 0.3, _o(o, (x0 + 0.6 + i * (x1 - x0 - 1.2) / 3, y1 + 0.42, 0.35)), (255, 250, 230),
               rot=(0, 90, 0), emit=1.0)
    # vanity cabinet + counter + basin + faucet
    k.cbox((5.4, VAN_Y - 0.2, VAN_D), _o(o, (0, (VAN_Y - 0.2) / 2, VAN_D / 2)), (40, 150, 170), ch=0.08)
    for sx in (-1, 1):
        k.cbox((2.4, 2.0, 0.06), _o(o, (sx * 1.33, 1.35, VAN_D + 0.02)), (30, 124, 144), ch=0.03)
        k.frus(6, 0.07, 0.07, 0.6, _o(o, (sx * 0.3, 1.9, VAN_D + 0.1)), CHROME, rot=(0, 0, 0))
    k.cbox((5.6, 0.22, VAN_D + 0.2), _o(o, (0, VAN_Y - 0.1, VAN_D / 2)), WHITE, ch=0.05)
    k.frus(10, 0.65, 0.95, 0.5, _o(o, (0, VAN_Y + 0.25, 1.05)), WHITE)
    k.frus(10, 0.78, 0.78, 0.05, _o(o, (0, VAN_Y + 0.48, 1.05)), (200, 226, 240))
    k.strut(_o(o, (0, VAN_Y, 0.3)), _o(o, (0, VAN_Y + 1.0, 0.3)), 0.11, CHROME)
    k.strut(_o(o, (0, VAN_Y + 0.95, 0.3)), _o(o, (0, VAN_Y + 0.95, 0.85)), 0.09, CHROME)
    for sx in (-1, 1):
        k.frus(6, 0.12, 0.12, 0.25, _o(o, (sx * 0.45, VAN_Y + 0.15, 0.3)), CHROME)
    # toothbrush cup + soap
    cx, cz = -1.8, 0.7
    k.frus(8, 0.26, 0.3, 0.7, _o(o, (cx, VAN_Y + 0.35, cz)), (255, 120, 150))
    for i, (c, a) in enumerate((((60, 140, 255), 14), ((90, 220, 120), -12))):
        k.cbox((0.09, 1.0, 0.09), _o(o, (cx + 0.08 * (1 - 2 * i), VAN_Y + 0.95, cz)), c, rot=(0, 0, a), ch=0.02)
        k.cbox((0.12, 0.22, 0.14), _o(o, (cx + 0.08 * (1 - 2 * i) - a * 0.009, VAN_Y + 1.45, cz)), WHITE, rot=(0, 0, a))
    k.frus(6, 0.25, 0.22, 0.6, _o(o, (1.8, VAN_Y + 0.3, 0.7)), (255, 210, 80))
    k.frus(6, 0.06, 0.06, 0.25, _o(o, (1.8, VAN_Y + 0.72, 0.7)), WHITE)
    # back wall: shower curtain + rod, towel ring; side wall: towel bar
    k.strut(_o(o, (AX0, 7.4, 7.2)), _o(o, (AX1, 7.4, 7.2)), 0.07, CHROME)
    for i in range(9):
        x = AX0 + 0.3 + i * (AX1 - AX0 - 0.6) / 8
        k.cbox(((AX1 - AX0) / 9 + 0.05, 6.2, 0.15), _o(o, (x, 4.25, 7.2 + 0.12 * (i % 2))),
               (255, 210, 70) if i % 2 else (255, 186, 50), ch=0.05)
    k.strut(_o(o, (AX1 - 0.1, 4.6, 3.0)), _o(o, (AX1 - 0.1, 4.6, 5.6)), 0.07, CHROME)
    k.cbox((0.12, 2.3, 2.0), _o(o, (AX1 - 0.18, 3.6, 4.3)), (255, 110, 140), ch=0.04)
    k.cbox((0.12, 2.0, 1.8), _o(o, (AX0 + 0.18, 3.8, 4.4)), (110, 160, 255), ch=0.04)
    k.strut(_o(o, (AX0 + 0.1, 4.8, 3.4)), _o(o, (AX0 + 0.1, 4.8, 5.4)), 0.07, CHROME)
    k.cbox((2.6, 0.06, 1.6), _o(o, (0, 0.04, 4.0)), (120, 200, 255), ch=0.02)              # bath mat
    return k.build()


def _mirror_glass(t):
    """faint glass + diagonal glare streaks in the mirror plane, facing the cam behind it (-Z)."""
    x0, x1, y0, y1 = MIR
    c = _o(AO, (0, (y0 + y1) / 2, -0.05))
    out = []
    for i, (dx, w) in enumerate(((-1.2, 0.5), (-0.45, 0.22), (1.55, 0.35))):
        out.append({'kind': 'quad', 'size': (w, (y1 - y0) * 1.2), 'img': SC.tex('apt_streak', _streak),
                    'tex_key': 'apt_streak',
                    'm': mat_trs(_o(AO, (dx, (y0 + y1) / 2, -0.06)), (180, 0, -28)), 'blend': 'add',
                    'alpha': 0.1 if i != 1 else 0.07, 'cast': False})
    return out


def _streak():
    W, H = 64, 256
    a = np.zeros((H, W, 4), np.uint8)
    x = np.abs(np.linspace(-1, 1, W))[None, :]
    y = np.linspace(-1, 1, H)[:, None]
    al = np.clip(1 - x ** 4, 0, 1) * np.clip(1 - np.abs(y) ** 6, 0, 1)
    a[..., :3] = 255
    a[..., 3] = (al * 255).astype(np.uint8)
    return Image.fromarray(a, 'RGBA')


def bath_items(t=0.0, cam=None):
    if 'bath' not in _C:
        _C['bath'] = _bath_static()
    return list(_C['bath']) + _mirror_glass(t)


def bath_look(t=0.0):
    return {'sky': (200, 236, 240),
            'light': {'dir': (0.25, -0.75, -0.62), 'ambient': 0.72, 'key': 0.4, 'color': (255, 250, 236),
                      'ambient_color': (240, 250, 255)},
            'shadows': {'strength': 0.28, 'radius': 12, 'soft': 1.4, 'center': APT['mirror_spot']},
            'post': {'bloom': 0.2, 'vignette': 0.12, 'grade': (252, 255, 255), 'saturation': 1.08}}


# ================================================================ landmarks
_HEAD = 4.72            # toon milo standing head centre y
APT = {
    # bedroom
    'bed_sit': _o(BO, (BED_X, 0.0, BZ0 + 2.25)), 'bed_seat_y': MATT_Y, 'bed_yaw': 0.0,
    'pillow': _o(BO, (BED_X, MATT_Y + 0.3, BZ0 + 1.2)), 'nightstand': _o(BO, (BED_X + BED_W / 2 + 1.1, 1.9, BZ0 + 0.95)),
    'bed_window': _o(BO, (3.6, 4.7, BZ0)),
    # bathroom
    'mirror_spot': _o(AO, (0.0, 0.0, 2.9)), 'mirror_yaw': 180.0, 'mirror_plane_z': 0.0,
    'mirror_rect': {'x': (float(AO[0] + MIR[0]), float(AO[0] + MIR[1])), 'y': (MIR[2], MIR[3])},
    'sink': _o(AO, (0.0, VAN_Y + 0.5, 1.05)), 'counter_y': VAN_Y, 'toothbrush_cup': _o(AO, (-1.8, VAN_Y, 0.7)),
    # living room
    'beam_spot': MILO, 'milo_yaw': 0.0, 'beam_underside_y': BEAM_UND, 'beam_z': BEAM_Z, 'beam_width': BEAM_W,
    'ceiling_y': CEIL_Y,
    'spike_tip': (0.0, BEAM_UND, 0.2),           # where the cowlick tip meets the beam (standing Milo)
    'bolt_zone': {'center': (0.0, BEAM_UND + 0.3, 0.0), 'x': (-0.45, 0.45)},
    'sag_spot': SAG, 'sag_radius': 1.5,
    'hole_spot': (HOLE_C[0], 0.0, HOLE_C[1]), 'hole_rect': {'x': (HX0, HX1), 'z': (HZ0, HZ1), 'y': CEIL_Y},
    'hole_top_y': UP_Y,
    'toilet_spot': (HOLE_C[0], 0.0, HOLE_C[1]), 'toilet_yaw': 15.0,
    'couch': (COUCH_C[0], 1.6, COUCH_C[2] + 0.3), 'couch_seat_y': 1.85, 'couch_yaw': 0.0,
    'door': ((DOOR_X0 + DOOR_X1) / 2, 0.0, LZ0), 'door_out': ((DOOR_X0 + DOOR_X1) / 2, 0.0, LZ0 - 3.0),
    'door_in': ((DOOR_X0 + DOOR_X1) / 2, 0.0, LZ0 + 1.2),
    'landlord_spot': (2.1, 0.0, 1.0), 'landlord_yaw': -115.0,
    'inspector_spot': (2.0, 0.0, 1.3), 'inspector_yaw': -110.0,
    'chute_spot': (1.6, 0.0, 1.8),
    'tv': (TV_C[0], 2.95, TV_C[2]), 'tilt_pivot': (0.0, 0.0, 0.0),
    'room': {'x': (LX0, LX1), 'z': (LZ0, LZ1), 'ceiling': CEIL_Y},
}

_H = (0.0, _HEAD, 0.0)
_bs = APT['bed_sit']
_bh = (_bs[0], 4.30, _bs[2] - 0.11)          # sitting head centre (toon.sit seat_y 1.95)
_mh = (AO[0], _HEAD, 2.9)
CAMS = {
    'bed_close': _cam((_bh[0] - 5.0, 5.5, _bh[2] + 7.4), (_bh[0] + 0.4, 3.75, _bh[2]), 36),
    'bed_wide': _cam((_bh[0] + 1.0, 5.4, _bh[2] + 15.0), (_bh[0] + 1.2, 2.6, _bh[2]), 44),
    'mirror': _cam((AO[0] + 0.2, 4.5, 2.9 - 8.95), (AO[0], 4.11, 2.9), 36),
    'living_wide': _cam((1.2, 4.0, 18.5), (-0.2, 1.35, 0.0), 40),
    'sag_up': _cam((2.2, 2.3, 6.8), (0.0, 6.6, 0.6), 50),
    'feet_close': _cam((1.9, 2.4, 6.6), (0.0, -0.15, 0.0), 40),
    'beam_close': _cam((2.4, 4.4, 9.9), (0.0, 4.86, 0.0), 36),
    'squint_close': _cam((0.3, 4.75, 9.0), (0.0, 4.42, 0.0), 30),
    'hole_drop': _cam((-0.8, 2.6, 9.6), (-1.55, 4.5, 1.2), 52),
    'inspector_two': _cam((-0.4, 4.4, 10.7), (1.15, 3.66, 0.4), 40),
    'final_pull': _cam((1.0, 4.2, 23.8), (-0.4, 0.45, 0.0), 42),
    'eyes_tight': _cam((0.0, 4.95, 8.5), (0.0, 4.62, 0.0), 22),
}
