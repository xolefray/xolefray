"""set_school.py - bright, blocky school hallway (S01-S10). Original generic design.

CONTRACT
    items = hall_items(doors=0.0, locker=1.0)   # static part cached (never mutate it); per call only the two
                                                # exit-door leaves (doors 0..1 swing OUTWARD, 0 = closed) and
                                                # Milo's locker door (locker 0..1, 1 = wide open, the default)
    HALL                                        # landmarks (world xyz, floor y=0) + HALL['yaw'][name] + numbers
    CAMS                                        # suggested cameras {'pos','target','fov'} (all inside the hall)
    HALL_LOOK                                   # {'sky','light','post','shadows'} bright flat interior lighting
    hall_look(center=None, radius=20, strength=None) -> HALL_LOOK copy with the shadow map centred on the subject

LAYOUT (Y up, floor y=0, 1 unit ~ 1 stud, avatar 5.2 tall)
    The MAIN HALL runs along Z. Yaw 0 faces +Z = back toward the START of the hall; yaw 180 faces the EXIT.
        walls (inner faces) x = -8 / +8 (16 wide); blue lockers stand against both walls, 1.4 deep, so the
        locker fronts are at x = -6.6 (LEFT side, lockers face +X) and x = +6.6 (RIGHT side, lockers face -X):
        clear floor x -6.6..6.6.  Locker top y 6.6; a calm teal band 6.6..8.0, orange stripe 8.0..8.5, cream
        wall above; ceiling underside y 11.5 (light panels every 8 units down the middle).
        z = +8   START wall (mural + double doors), z = -88  hall opens into the LOBBY.
    SIDE CORRIDOR (start, left): x -24..-8, z -6.6..+8.  Its south wall (z=-8) carries lockers facing +Z whose
        fronts (z=-6.6) meet the end of the main left bank at the outside CORNER (x=-6.6, z=-6.6) -> corner_peek.
    LOBBY: x -16..16, z -88..-104, same ceiling.  Far wall z = -104 is the GLASS EXIT WALL: double doors
        x -4..4 (two 4-wide leaves, hinges at x=-4 and x=+4, swing outward to -Z), glass side lights x +-4..+-7,
        transom up to y 10.  Green glowing exit sign (arrow, no text) above.  Sunny lawn, a path, trees and
        sky outside (z < -104.6).  Warm light spill on the lobby floor in front of the glass.
    Left wall (x=-8), z:   -6.6..-22.6 lockers | -24..-29 classroom door A | -30..-46 lockers (teacher) |
                           -48 water fountain | -50..-66 lockers | -69 classroom door C | -72..-88 lockers
    Right wall (x=+8), z:  +6 bin, poster | 0..-22.4 lockers (MILO's = the 9th, centre z=-13.6) |
                           -27 notice board | -35 classroom door B | -38..-54 lockers | -56 clock, bin,
                           wet-floor sign | -58..-74 lockers | -77 classroom door D | -80..-88 lockers
    Pennant strings cross the hall at z -20, -52, -84 (y ~9.4-10.4, high above the badge zone).

STANDING (every landmark is on the floor, y = 0):  pose = {'pos': HALL[name], 'yaw': HALL['yaw'][name]}
    milo_locker : Milo just +Z of his OPEN locker (right wall, locker centre z=-13.6, a real cavity with shelf,
                  books, photo, backpack).  The door is hinged on its -Z edge and swings into the hall.  yaw -78 =
                  facing across the hall toward locker_medium (which looks +X at the wall): Milo screen right, the
                  open cavity screen left of him, the door at the left edge.  HALL['milo_locker_door'] = opening.
    corner_peek : back flat against the side-corridor lockers (yaw 180 = facing the exit / away from the cam),
                  right next to the corner.  To peek down the hall turn the head toward +X: facing -Z the 'r'
                  side is -X, so use head_yaw NEGATIVE (e.g. -35) or roll/bend toward +X.  For S04 (back to the
                  lockers, face to camera) use HALL['back_to_lockers'] with yaw 0.
    teacher_spot: teacher stands 3 units off the LEFT lockers facing +X (yaw 90), lecturing two students at
                  HALL['student_a'] / HALL['student_b'] (yaw -100 / -75).  Her heels are at x ~ -4.1.
    crawl_a -> crawl_b: Milo's crawl line along the base of the LEFT lockers, x = -5.5 (a prone body ~2 wide
                  fills x -6.5..-4.5, between the locker plinth and the teacher's heels), z -31 -> -45,
                  crawl yaw 180 (head toward the exit).  floor_low looks back at his face from z -52.
    box_a -> box_b: shuffle path for the cardboard box through the crowd (x 2.4, z -47 -> -72, yaw 180); crowd
                  pairs lean on the right lockers (x 5.4) and rings stand at x ~ -3, so the 3-wide box fits.
    exit_stand  : 3 units in front of the glass doors (z -101), facing them (yaw 180).
    ambush      : (0, 0, -93.5) in the lobby, 10.5 units before the doors.  yaw 180 = Milo faces the doors and
                  the ambush_medium camera (which stands just inside the glass looking back up the hall).
                  HALL['kevin_ambush'] (2.3, 0, -93) yaw -160 stands beside him (screen left in ambush_medium).
    singers     : 20 points (inner row 9 at r=5.0, outer row 11 at r=7.4) in a semicircle on the HALL side of
                  'ambush' (z > -95), open toward the doors / the ambush_medium camera; each yaw faces 'ambush'.
    crowd_spots : 30 (x, 0, z) points along the hall in chatty little groups; HALL['yaw']['crowd_spots'] is a
                  list of the same length (they face each other).
    carry_a -> carry_b: the carried-plank path down the middle toward the camera (x 0, z -40 -> -22, yaw 0).
                  Two carriers side by side at x = +-2.7 hold the plank kid across X between them.  NOTE the
                  path crosses the teacher scene (z -36..-40): do not use both in one shot.
    door_center : centre of the closed double door at floor level (0, 0, -104).

SHADOWS / LIGHT: the ceiling, walls, bands, light panels and pennants carry 'cast': False, so the shadow map
    only sees lockers, furniture and characters (soft contact shadows on the tiled floor, no blacked-out room).
    Use hall_look(center=subject_feet) (radius ~18-24) for every shot.  The key light travels down and toward
    -Z (toward the exit), so shadows fall slightly toward the doors and faces turned to +Z cameras are lit.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from engine import mat_trs, trans, rot_y

# ---------------------------------------------------------------- dimensions
XW = 8.0                    # main-hall wall inner faces at +-XW
WT = 0.4                    # wall thickness
LD = 1.4                    # locker depth
XL = XW - LD                # locker front plane |x| = 6.6
LH = 6.6                    # locker top
CEIL = 11.5                 # ceiling underside
Z_START = 8.0               # start wall inner face
Z_LOBBY = -88.0             # main hall -> lobby
Z_DOOR = -104.0             # glass exit wall inner face (door plane)
XLOB = 16.0                 # lobby half width
SIDE_X = -24.0              # side corridor end wall
SIDE_Z = -6.6               # side corridor locker fronts (south side)
LW = 1.6                    # locker width
DOOR_HALF = 4.0             # exit double door half width (each leaf 4 wide)
DOOR_H = 8.0
GLASS_HALF = 7.0            # glass wall half width (with side lights)
GLASS_TOP = 10.0
MILO_LOCKER_Z = -13.6

# ---------------------------------------------------------------- palette
FLOOR_A = (248, 234, 204)
FLOOR_B = (228, 160, 104)
CEIL_C = (246, 246, 240)
WALL_C = (255, 248, 224)          # cream
BAND_C = (104, 186, 178)          # calm mid-tone teal band above the lockers (behind badges)
STRIPE_C = (255, 146, 58)
STRIPE2_C = (255, 208, 70)
SKIRT_C = (92, 120, 170)
LOCK_C = (50, 112, 226)           # locker doors
LOCK_BODY = (34, 78, 176)
LOCK_CAP = (40, 92, 196)
LOCK_PLINTH = (44, 52, 84)
HANDLE_C = (222, 228, 238)
FRAME_C = (250, 250, 246)
WOOD_C = (226, 156, 86)
GLASS_C = (196, 234, 255)
METAL_C = (200, 208, 220)
LOBBY_WALL = (255, 220, 130)      # warm yellow lobby
EXIT_GREEN = (40, 220, 110)
GRASS_C = (110, 214, 84)
PATH_C = (238, 230, 214)
LEAF = [(74, 188, 82), (96, 206, 88), (62, 168, 84)]
TRUNK = (150, 102, 64)
PAPER = [(255, 120, 130), (255, 216, 80), (120, 200, 255), (150, 230, 140), (210, 150, 255), (255, 170, 90),
         (255, 255, 255)]
PENNANT = [(255, 90, 90), (255, 200, 50), (70, 170, 255), (110, 210, 110), (190, 120, 240), (255, 150, 60)]
DOOR_COLS = [(255, 186, 64), (90, 196, 150), (240, 104, 104), (150, 140, 240)]


# ---------------------------------------------------------------- item helpers
def _B(out, size, pos, color, rot=(0, 0, 0), bevel=True, **kw):
    it = {'kind': 'box', 'size': tuple(float(s) for s in size), 'm': mat_trs(pos, rot), 'color': tuple(color),
          'bevel': bevel}
    it.update(kw)
    out.append(it)
    return it


def _C(out, r, h, pos, color, rot=(0, 0, 0), seg=18, **kw):
    it = {'kind': 'cyl', 'radius': r, 'height': h, 'segments': seg, 'm': mat_trs(pos, rot), 'color': tuple(color)}
    it.update(kw)
    out.append(it)
    return it


def _S(out, r, pos, color, **kw):
    it = {'kind': 'sphere', 'radius': r, 'm': trans(*pos), 'color': tuple(color)}
    it.update(kw)
    out.append(it)
    return it


def _Q(out, size, pos, rot, img, key, **kw):
    it = {'kind': 'quad', 'size': tuple(size), 'm': mat_trs(pos, rot), 'img': img, 'tex_key': key}
    it.update(kw)
    out.append(it)
    return it


def _rng(seed, i):
    return np.random.default_rng([int(seed), int(i)])


# ---------------------------------------------------------------- textures (shapes only, no text)
_TEX = {}


def _tex_floor():
    """16 x 16 world units: 8 x 8 two-tone checker tiles (2 units) with grout and a soft gloss sheen."""
    if 'floor' not in _TEX:
        N, px = 8, 128
        W = N * px
        im = Image.new('RGBA', (W, W), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        for i in range(N):
            for j in range(N):
                c = FLOOR_A if (i + j) % 2 == 0 else FLOOR_B
                x0, y0 = i * px, j * px
                d.rectangle([x0, y0, x0 + px, y0 + px], fill=c + (255,))
                # gloss: a lighter top-left bevel and a soft diagonal sheen per tile
                hi = tuple(min(255, int(v + 16)) for v in c)
                d.rectangle([x0 + 4, y0 + 4, x0 + px - 5, y0 + 12], fill=hi + (255,))
                d.rectangle([x0 + 4, y0 + 4, x0 + 12, y0 + px - 5], fill=hi + (255,))
                lo = tuple(int(v * 0.93) for v in c)
                d.rectangle([x0 + 4, y0 + px - 12, x0 + px - 5, y0 + px - 5], fill=lo + (255,))
                d.rectangle([x0 + px - 12, y0 + 4, x0 + px - 5, y0 + px - 5], fill=lo + (255,))
        for k in range(N + 1):                                  # grout
            d.rectangle([k * px - 2, 0, k * px + 1, W], fill=(206, 186, 160, 255))
            d.rectangle([0, k * px - 2, W, k * px + 1], fill=(206, 186, 160, 255))
        _TEX['floor'] = im
    return _TEX['floor']


def _tex_ceiling():
    """16 x 16 world units of drop-ceiling tiles (2 units) with soft grid lines."""
    if 'ceil' not in _TEX:
        N, px = 8, 64
        W = N * px
        im = Image.new('RGBA', (W, W), (236, 236, 236, 255))
        d = ImageDraw.Draw(im)
        for k in range(N + 1):
            d.rectangle([k * px - 2, 0, k * px + 1, W], fill=(204, 208, 216, 255))
            d.rectangle([0, k * px - 2, W, k * px + 1], fill=(204, 208, 216, 255))
        _TEX['ceil'] = im
    return _TEX['ceil']


def _tex_locker_overlay(n, seed, milo_i=None):
    """Transparent overlay for a bank of n lockers: vents, number plates (plain blocks), a few stickers."""
    key = ('lock', n, seed, milo_i)
    if key not in _TEX:
        ppu = 50                                    # pixels per world unit
        W, H = int(round(n * LW * ppu)), int(round(LH * ppu))
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        vent = (24, 54, 140, 235)

        def Y(y):                                   # world height -> pixel row
            return H - y * ppu

        for i in range(n):
            if i == milo_i:
                continue
            r = _rng(seed, i)
            s_kind, s_col, s_y, s_x = r.integers(0, 9), r.integers(0, len(PAPER) - 1), r.uniform(2.0, 4.4), \
                r.uniform(0.35, 0.75)
            x0 = i * LW * ppu
            cx = x0 + LW * ppu / 2
            for k in range(4):                      # top vents (small, quiet)
                yy = Y(6.05 - k * 0.16)
                d.rectangle([cx - 22, yy, cx + 22, yy + 3], fill=vent)
            for k in range(4):                      # bottom vents
                yy = Y(1.25 - k * 0.16)
                d.rectangle([cx - 22, yy, cx + 22, yy + 3], fill=vent)
            d.rectangle([cx - 12, Y(5.25), cx + 12, Y(5.0)], fill=(236, 240, 248, 255))   # number plate
            d.rectangle([cx - 12, Y(5.25), cx + 12, Y(5.0)], outline=(150, 160, 190, 255), width=1)
            if s_kind < 3:                          # a few lockers carry a little sticker
                col = PAPER[int(s_col)] + (255,)
                sx, sy = x0 + s_x * LW * ppu, Y(s_y)
                if s_kind == 0:
                    d.ellipse([sx - 8, sy - 8, sx + 8, sy + 8], fill=col, outline=(255, 255, 255, 255), width=2)
                elif s_kind == 1:
                    pts = []
                    for a in range(10):
                        rr = 10 if a % 2 == 0 else 4.5
                        ang = math.pi / 2 + a * math.pi / 5
                        pts.append((sx + rr * math.cos(ang), sy - rr * math.sin(ang)))
                    d.polygon(pts, fill=col)
                else:
                    d.rounded_rectangle([sx - 9, sy - 6, sx + 9, sy + 6], 3, fill=col,
                                        outline=(255, 255, 255, 255), width=2)
        _TEX[key] = im
    return _TEX[key]


def _tex_exit_sign():
    if 'exit' not in _TEX:
        W, H = 192, 96
        im = Image.new('RGBA', (W, H), EXIT_GREEN + (255,))
        d = ImageDraw.Draw(im)
        d.rectangle([3, 3, W - 4, H - 4], outline=(220, 255, 230, 255), width=5)
        # simple right-pointing arrow (no figure, no text)
        d.rectangle([44, 40, 120, 56], fill=(255, 255, 255, 255))
        d.polygon([(112, 22), (152, 48), (112, 74)], fill=(255, 255, 255, 255))
        _TEX['exit'] = im
    return _TEX['exit']


def _tex_soft(kind):
    """Soft additive / decal shapes: 'spill' (warm light pool), 'gloss' (floor reflection of a light panel),
    'beam' (vertical light shaft)."""
    key = ('soft', kind)
    if key not in _TEX:
        if kind == 'spill':
            W, H = 256, 256
            im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            # three pane-shaped pools (side light, doors, side light) fading away from the glass (top = glass)
            for (x0, x1) in ((8, 64), (72, 184), (192, 248)):
                for y in range(H):
                    a = int(255 * (1 - y / H) ** 1.6)
                    d.line([(x0 + y * 0.12 * (x0 - 128) / 128, y), (x1 + y * 0.12 * (x1 - 128) / 128, y)],
                           fill=(255, 226, 160, a))
            im = im.filter(ImageFilter.GaussianBlur(7))
        elif kind == 'gloss':
            W, H = 64, 256
            im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            d.rounded_rectangle([14, 20, W - 14, H - 20], 18, fill=(255, 255, 255, 255))
            im = im.filter(ImageFilter.GaussianBlur(10))
        else:  # beam
            W, H = 64, 256
            im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            px = im.load()
            for y in range(H):
                for x in range(W):
                    e = 1.0 - abs(x - W / 2) / (W / 2)
                    px[x, y] = (255, 236, 190, int(255 * e * e * (1 - y / H) ** 0.8))
        _TEX[key] = im
    return _TEX[key]


def _tex_mural():
    if 'mural' not in _TEX:
        W, H = 512, 224
        im = Image.new('RGBA', (W, H), (120, 200, 240, 255))
        d = ImageDraw.Draw(im)
        for i, c in enumerate([(255, 96, 96), (255, 170, 60), (255, 226, 80), (110, 210, 110), (80, 160, 255)]):
            r = 190 - i * 22
            d.ellipse([W / 2 - r, H - 20 - r, W / 2 + r, H - 20 + r], outline=c + (255,), width=22)
        d.rectangle([0, H - 30, W, H], fill=(110, 200, 100, 255))
        for (x, y, r) in [(70, 60, 18), (430, 50, 22), (120, 150, 12), (400, 140, 14), (40, 120, 10)]:
            pts = []
            for a in range(10):
                rr = r if a % 2 == 0 else r * 0.45
                ang = math.pi / 2 + a * math.pi / 5
                pts.append((x + rr * math.cos(ang), y - rr * math.sin(ang)))
            d.polygon(pts, fill=(255, 250, 220, 255))
        d.rectangle([0, 0, W - 1, H - 1], outline=(255, 255, 255, 255), width=8)
        _TEX['mural'] = im
    return _TEX['mural']


def _tex_poster(kind):
    key = ('poster', kind)
    if key not in _TEX:
        W, H = 160, 220
        bg = {0: (255, 120, 140), 1: (90, 190, 255), 2: (255, 206, 70), 3: (150, 120, 240)}[kind]
        im = Image.new('RGBA', (W, H), bg + (255,))
        d = ImageDraw.Draw(im)
        if kind == 0:
            d.ellipse([40, 40, 120, 120], fill=(255, 240, 200, 255))
            for i in range(3):
                d.rectangle([30, 145 + i * 22, 130 - i * 20, 157 + i * 22], fill=(255, 255, 255, 255))
        elif kind == 1:
            d.polygon([(80, 30), (130, 120), (30, 120)], fill=(255, 255, 255, 255))
            d.rectangle([30, 150, 130, 190], fill=(255, 220, 80, 255))
        elif kind == 2:
            for i in range(4):
                d.ellipse([20 + i * 30, 50 + (i % 2) * 30, 70 + i * 30, 100 + (i % 2) * 30],
                          fill=PENNANT[i] + (255,))
            d.rectangle([30, 160, 130, 176], fill=(255, 255, 255, 255))
        else:
            d.rectangle([30, 40, 130, 130], fill=(255, 210, 90, 255))
            d.ellipse([55, 60, 105, 110], fill=(255, 120, 120, 255))
            d.rectangle([30, 160, 130, 172], fill=(255, 255, 255, 255))
        d.rectangle([0, 0, W - 1, H - 1], outline=(255, 255, 255, 255), width=8)
        _TEX[key] = im
    return _TEX[key]


# ---------------------------------------------------------------- shell: floor, ceiling, walls
def _floor_ceiling(out):
    tiles = [(0.0, z) for z in (0.0, -16.0, -32.0, -48.0, -64.0, -80.0)]
    tiles += [(-16.0, 0.0), (-8.0, -96.0), (8.0, -96.0)]
    for (cx, cz) in tiles:
        _Q(out, (16.0, 16.0), (cx, 0.0, cz), (0, -90, 0), _tex_floor(), 'hall_floor', cast=False)
        _Q(out, (16.0, 16.0), (cx, CEIL, cz), (0, 90, 0), _tex_ceiling(), 'hall_ceil', cast=False, unlit=True)
    # solid slabs under the floor / above the ceiling (no gaps when seen at grazing angles)
    _B(out, (48.0, 0.3, 116.0), (-4.0, -0.16, -48.0), FLOOR_A, bevel=False, cast=False)
    _B(out, (48.0, 0.3, 116.0), (-4.0, CEIL + 0.16, -48.0), CEIL_C, bevel=False, cast=False)
    # ceiling light panels: one row down the main hall, two in the lobby, one in the side corridor
    spots = [(0.0, z) for z in np.arange(4.0, -86.0, -8.0)] + [(-16.0, 0.0)]
    spots += [(x, z) for x in (-8.0, 8.0) for z in (-92.0, -100.0)] + [(0.0, -96.0)]
    for (x, z) in spots:
        _B(out, (2.4, 0.16, 4.4), (x, CEIL - 0.07, z), (214, 218, 226), bevel=False, cast=False, unlit=True)
        _B(out, (2.0, 0.1, 4.0), (x, CEIL - 0.17, z), (255, 253, 240), bevel=False, emit=0.95, cast=False)
        if -86.0 < z < 6.0 and x == 0.0:
            # glossy floor: a soft reflection of the panel on the tiles
            _Q(out, (2.4, 6.0), (x, 0.012, z), (0, -90, 0), _tex_soft('gloss'), 'hall_gloss', alpha=0.22,
               unlit=True, cast=False, decal=True)


def _wall_x(out, x, z0, z1, side, color=WALL_C, band=True, top=CEIL):
    """A wall slab in the plane x (inner face) from z0 to z1 (z0 > z1). side = +1 if the room is at +X."""
    zc, dz = (z0 + z1) / 2, abs(z0 - z1)
    _B(out, (WT, top, dz), (x - side * WT / 2, top / 2, zc), color, bevel=False, cast=False, emit=0.5)
    if band:
        _bands_x(out, x, z0, z1, side)


def _bands_x(out, x, z0, z1, side):
    zc, dz = (z0 + z1) / 2, abs(z0 - z1)
    _B(out, (0.06, 1.4, dz), (x + side * 0.03, LH + 0.7, zc), BAND_C, bevel=False, cast=False)
    _B(out, (0.14, 0.5, dz), (x + side * 0.07, 8.25, zc), STRIPE_C, bevel=False, cast=False)
    _B(out, (0.1, 0.16, dz), (x + side * 0.05, 8.72, zc), STRIPE2_C, bevel=False, cast=False)


def _wall_z(out, z, x0, x1, side, color=WALL_C, band=True, top=CEIL):
    """Wall in the plane z (inner face) from x0 to x1. side = +1 if the room is at +Z."""
    xc, dx = (x0 + x1) / 2, abs(x1 - x0)
    _B(out, (dx, top, WT), (xc, top / 2, z - side * WT / 2), color, bevel=False, cast=False, emit=0.5)
    if band:
        _bands_z(out, z, x0, x1, side)


def _bands_z(out, z, x0, x1, side):
    xc, dx = (x0 + x1) / 2, abs(x1 - x0)
    _B(out, (dx, 1.4, 0.06), (xc, LH + 0.7, z + side * 0.03), BAND_C, bevel=False, cast=False)
    _B(out, (dx, 0.5, 0.14), (xc, 8.25, z + side * 0.07), STRIPE_C, bevel=False, cast=False)
    _B(out, (dx, 0.16, 0.1), (xc, 8.72, z + side * 0.05), STRIPE2_C, bevel=False, cast=False)


def _skirt_x(out, x, z0, z1, side):
    _B(out, (0.12, 0.5, abs(z0 - z1)), (x + side * 0.06, 0.25, (z0 + z1) / 2), SKIRT_C, bevel=False, cast=False)


def _walls(out):
    # main hall
    _wall_x(out, -XW, SIDE_Z - 1.4, Z_LOBBY, +1)          # left wall (from the corner block to the lobby)
    _wall_x(out, XW, Z_START, Z_LOBBY, -1)                # right wall
    # start wall (z=+8) across the main hall and the side corridor
    _wall_z(out, Z_START, SIDE_X, XW, -1)
    # side corridor: south wall (behind its lockers) and end wall
    _wall_z(out, SIDE_Z - LD, SIDE_X, -XW, +1)
    _wall_x(out, SIDE_X, Z_START, SIDE_Z - LD, +1)
    # lobby: the short walls either side of the hall mouth, side walls, glass wall surround
    _wall_z(out, Z_LOBBY, -XLOB, -XW - WT, -1, color=LOBBY_WALL)
    _wall_z(out, Z_LOBBY, XW + WT, XLOB, -1, color=LOBBY_WALL)
    _wall_x(out, -XLOB, Z_LOBBY, Z_DOOR, +1, color=LOBBY_WALL)
    _wall_x(out, XLOB, Z_LOBBY, Z_DOOR, -1, color=LOBBY_WALL)
    for (x0, x1) in ((-XLOB, -GLASS_HALF - 0.4), (GLASS_HALF + 0.4, XLOB)):
        _wall_z(out, Z_DOOR, x0, x1, +1, color=LOBBY_WALL)
    _B(out, (2 * GLASS_HALF + 0.8, CEIL - GLASS_TOP - 0.4, WT), (0, (CEIL + GLASS_TOP + 0.4) / 2, Z_DOOR - WT / 2),
       LOBBY_WALL, bevel=False, cast=False)
    # skirting where no lockers stand
    _skirt_x(out, -XLOB, Z_LOBBY, Z_DOOR, +1)
    _skirt_x(out, XLOB, Z_LOBBY, Z_DOOR, -1)
    _B(out, (XLOB - XW - WT, 0.5, 0.12), (-(XLOB + XW + WT) / 2, 0.25, Z_LOBBY - 0.06), SKIRT_C, bevel=False,
       cast=False)
    _B(out, (XLOB - XW - WT, 0.5, 0.12), ((XLOB + XW + WT) / 2, 0.25, Z_LOBBY - 0.06), SKIRT_C, bevel=False,
       cast=False)
    for (x0, x1) in ((-XLOB, -GLASS_HALF - 0.4), (GLASS_HALF + 0.4, XLOB)):
        _B(out, (x1 - x0, 0.5, 0.12), ((x0 + x1) / 2, 0.25, Z_DOOR + 0.06), SKIRT_C, bevel=False, cast=False)
    # hall-mouth pilasters (the hall end frames the lobby)
    for s in (-1, 1):
        _B(out, (0.8, CEIL, 0.8), (s * (XW + 0.1), CEIL / 2, Z_LOBBY - 0.2), FRAME_C, cast=False)


# ---------------------------------------------------------------- lockers
def _bank(out, side, z0, n, seed, milo_i=None):
    """Bank of n lockers against the wall x = side*XW, starting at z0 and running toward -Z.
    side -1 = left wall (fronts at x=-6.6 face +X), +1 = right wall (fronts at x=+6.6 face -X)."""
    L = n * LW
    zc = z0 - L / 2
    xf = side * XL                                   # front plane
    xb = side * (XL + LD / 2)                        # body centre
    if milo_i is None:
        _B(out, (LD, LH, L), (xb, LH / 2, zc), LOCK_BODY, bevel=False)
    else:                                            # leave a real cavity for Milo's locker
        for (i0, i1) in ((0, milo_i), (milo_i + 1, n)):
            if i1 > i0:
                _B(out, (LD, LH, (i1 - i0) * LW), (xb, LH / 2, z0 - (i0 + i1) / 2 * LW), LOCK_BODY, bevel=False)
    _B(out, (LD + 0.16, 0.24, L + 0.1), (xb - side * 0.08, LH + 0.12, zc), LOCK_CAP, cast=False)
    _B(out, (0.1, 0.44, L), (xf - side * 0.0, 0.22, zc), LOCK_PLINTH, bevel=False, cast=False)
    for i in range(n):
        if i == milo_i:
            continue
        z = z0 - (i + 0.5) * LW
        _B(out, (0.2, LH - 0.7, LW - 0.09), (xf - side * 0.08, 0.5 + (LH - 0.7) / 2 + 0.05, z), LOCK_C)
        # chunky handle near the free (-Z) edge
        _B(out, (0.16, 0.7, 0.18), (xf - side * 0.26, 3.3, z - LW / 2 + 0.3), HANDLE_C)
    # overlay: vents, number plates, stickers (decal just in front of the doors)
    img = _tex_locker_overlay(n, seed, milo_i)
    yaw = -90.0 if side > 0 else 90.0
    _Q(out, (L, LH), (xf - side * 0.19, LH / 2, zc), (yaw, 0, 0), img, ('hall_lock', n, seed, milo_i),
       cast=False, decal=True)


def _bank_z(out, z, x0, n, seed):
    """Bank of lockers against the side corridor's south wall: fronts at z (face +Z), from x0 toward -X."""
    L = n * LW
    xc = x0 - L / 2
    _B(out, (L, LH, LD), (xc, LH / 2, z - LD / 2), LOCK_BODY, bevel=False)
    _B(out, (L + 0.1, 0.24, LD + 0.16), (xc, LH + 0.12, z - LD / 2 + 0.08), LOCK_CAP, cast=False)
    _B(out, (L, 0.44, 0.1), (xc, 0.22, z), LOCK_PLINTH, bevel=False, cast=False)
    for i in range(n):
        x = x0 - (i + 0.5) * LW
        _B(out, (LW - 0.09, LH - 0.7, 0.2), (x, 0.5 + (LH - 0.7) / 2 + 0.05, z + 0.08), LOCK_C)
        _B(out, (0.18, 0.7, 0.16), (x + LW / 2 - 0.3, 3.3, z + 0.26), HANDLE_C)
    _Q(out, (L, LH), (xc, LH / 2, z + 0.19), (0, 0, 0), _tex_locker_overlay(n, seed), ('hall_lock', n, seed, None),
       cast=False, decal=True)


def _end_panel(out, x, z, side_x):
    """Chunky end panel closing a bank of wall lockers (bank fronts at x, ending at z)."""
    _B(out, (LD + 0.1, LH + 0.24, 0.24), (x + side_x * (LD / 2 - 0.05), (LH + 0.24) / 2, z), LOCK_CAP)


def _lockers(out):
    # left wall (fronts x=-6.6)
    _bank(out, -1, SIDE_Z, 10, 11)                 # -6.6 .. -22.6   (corner bank)
    _bank(out, -1, -30.0, 10, 12)                  # -30 .. -46      (teacher)
    _bank(out, -1, -50.0, 10, 13)                  # -50 .. -66
    _bank(out, -1, -72.0, 10, 14)                  # -72 .. -88
    # right wall (fronts x=+6.6)
    _bank(out, 1, 0.0, 14, 21, milo_i=8)           # 0 .. -22.4      (Milo's locker = index 8, z -13.6)
    _bank(out, 1, -38.0, 10, 22)                   # -38 .. -54
    _bank(out, 1, -58.0, 10, 23)                   # -58 .. -74
    _bank(out, 1, -80.0, 5, 24)                    # -80 .. -88
    # side corridor south wall (fronts z=-6.6, face +Z): from the corner toward the corridor end
    _bank_z(out, SIDE_Z, -XW, 9, 31)               # x -8 .. -22.4
    # end panels where banks stop
    for (z, s) in ((-22.6, -1), (-30.0, -1), (-46.0, -1), (-50.0, -1), (-66.0, -1), (-72.0, -1)):
        _B(out, (LD + 0.16, LH + 0.24, 0.2), (-XL - LD / 2 + 0.08, (LH + 0.24) / 2, z), LOCK_CAP)
    for z in (0.0, -22.4, -38.0, -54.0, -58.0, -74.0, -80.0):
        _B(out, (LD + 0.16, LH + 0.24, 0.2), (XL + LD / 2 - 0.08, (LH + 0.24) / 2, z), LOCK_CAP)
    # the CORNER: a chunky rounded post where the side-corridor bank meets the main left bank
    _B(out, (0.5, LH + 0.24, 0.5), (-XL + 0.05, (LH + 0.24) / 2, SIDE_Z + 0.05), LOCK_CAP)
    # Milo's locker cavity (index 8 of the right bank 0..-22.4)
    z0, z1 = MILO_LOCKER_Z + LW / 2, MILO_LOCKER_Z - LW / 2
    zc = MILO_LOCKER_Z
    cav = (86, 120, 196)
    _B(out, (0.1, LH, LW), (XW - 0.05, LH / 2, zc), (70, 100, 180), bevel=False, cast=False)    # back
    _B(out, (LD, 0.5, LW), (XL + LD / 2, 0.25, zc), cav, bevel=False, cast=False)                # floor
    _B(out, (LD, 0.12, LW), (XL + LD / 2, LH - 0.06, zc), cav, bevel=False, cast=False)          # roof
    for dz in (-1, 1):
        _B(out, (LD, LH, 0.06), (XL + LD / 2, LH / 2, zc + dz * (LW / 2 - 0.03)), cav, bevel=False, cast=False)
    _B(out, (1.0, 0.12, LW - 0.3), (XL + 0.56, 4.9, zc), (220, 226, 240), cast=False)       # shelf
    for k, c in enumerate(((255, 90, 90), (80, 200, 120), (255, 200, 60))):                 # books on the shelf
        _B(out, (0.7, 0.55 - 0.08 * k, 0.16), (XL + 0.5, 5.25 - 0.04 * k, zc - 0.45 + 0.2 * k), c, cast=False)
    _B(out, (0.04, 0.9, 0.7), (XW - 0.12, 3.9, zc + 0.1), (255, 150, 190), cast=False)      # photo / doodle
    _B(out, (0.8, 1.6, 1.1), (XL + 0.6, 1.3, zc), (250, 120, 70), cast=False)               # backpack lump
    _B(out, (0.5, 0.5, 0.9), (XL + 0.45, 2.3, zc), (255, 160, 100), cast=False)
    _C(out, 0.06, LW - 0.3, (XL + 0.6, 5.85, zc), METAL_C, rot=(0, 90, 0), seg=8, cast=False)   # coat rod


def _milo_locker_door(out, k):
    """Milo's locker door, hinged on its -Z edge; k 0 = closed, 1 = open ~105 deg into the hall."""
    ang = -105.0 * max(0.0, min(1.0, k))
    hz = MILO_LOCKER_Z - LW / 2 + 0.02
    hx = XL - 0.08
    H = trans(hx, 0, hz) @ rot_y(ang)
    door = LW - 0.09
    out.append({'kind': 'box', 'size': (0.2, LH - 0.7, door), 'color': LOCK_C, 'bevel': True,
                'm': H @ trans(0, 0.5 + (LH - 0.7) / 2 + 0.05, door / 2)})
    out.append({'kind': 'box', 'size': (0.16, 0.7, 0.18), 'color': HANDLE_C, 'bevel': True,
                'm': H @ trans(-0.18, 3.3, door - 0.3)})
    # little coloured sticker + vents on the door's outer face (3D, so they swing with it)
    out.append({'kind': 'box', 'size': (0.04, 0.34, 0.34), 'color': (255, 90, 110), 'bevel': True,
                'm': H @ trans(-0.11, 2.4, door / 2), 'cast': False})
    for j in range(3):
        out.append({'kind': 'box', 'size': (0.03, 0.06, 0.9), 'color': (24, 54, 140), 'bevel': False,
                    'm': H @ trans(-0.105, 6.0 - j * 0.16, door / 2), 'cast': False})


# ---------------------------------------------------------------- wall furniture
def _classroom_door(out, side, zc, color):
    """Door in the wall x = side*XW, centred at zc, facing the hall."""
    x = side * XW
    s = -side                                      # direction into the hall
    _B(out, (0.3, 7.8, 0.35), (x + s * 0.15, 3.9, zc - 2.0), FRAME_C, cast=False)
    _B(out, (0.3, 7.8, 0.35), (x + s * 0.15, 3.9, zc + 2.0), FRAME_C, cast=False)
    _B(out, (0.3, 0.4, 4.35), (x + s * 0.15, 7.6, zc), FRAME_C, cast=False)
    _B(out, (0.16, 7.4, 3.6), (x + s * 0.08, 3.7, zc), color, cast=False)
    _B(out, (0.1, 2.2, 1.6), (x + s * 0.17, 5.0, zc + 0.6), GLASS_C, emit=0.35, cast=False)   # window
    _B(out, (0.14, 2.4, 0.16), (x + s * 0.18, 5.0, zc + 1.48), FRAME_C, cast=False)
    _B(out, (0.14, 2.4, 0.16), (x + s * 0.18, 5.0, zc - 0.28), FRAME_C, cast=False)
    _B(out, (0.14, 0.16, 1.9), (x + s * 0.18, 6.15, zc + 0.6), FRAME_C, cast=False)
    _B(out, (0.14, 0.16, 1.9), (x + s * 0.18, 3.85, zc + 0.6), FRAME_C, cast=False)
    _B(out, (0.3, 0.2, 0.7), (x + s * 0.3, 3.4, zc - 1.25), METAL_C)                         # lever handle
    _B(out, (0.1, 0.9, 0.9), (x + s * 0.06, 5.6, zc + 2.9), color, cast=False)                # room plate
    _skirt_x(out, x, zc + 3.0, zc + 2.2, s)
    _skirt_x(out, x, zc - 2.2, zc - 3.0, s)


def _notice_board(out, side, zc, seed):
    x = side * XW
    s = -side
    _B(out, (0.22, 3.4, 5.4), (x + s * 0.11, 4.6, zc), FRAME_C, cast=False)
    _B(out, (0.1, 3.0, 5.0), (x + s * 0.2, 4.6, zc), (206, 156, 104), bevel=False, cast=False)
    for i in range(9):
        r = _rng(seed, i)
        col = PAPER[int(r.integers(0, len(PAPER)))]
        w, h = float(r.uniform(0.8, 1.2)), float(r.uniform(0.7, 1.1))
        zz = zc - 2.0 + (i % 3) * 1.65 + float(r.uniform(-0.15, 0.15))
        yy = 5.5 - (i // 3) * 0.95 + float(r.uniform(-0.08, 0.08))
        _B(out, (0.04, h, w), (x + s * 0.27, yy, zz), col, rot=(0, float(r.uniform(-6, 6)), 0), bevel=False,
           cast=False)
        _S(out, 0.07, (x + s * 0.31, yy + h / 2 - 0.12, zz), PENNANT[i % 6], cast=False, seg=8)
    _skirt_x(out, x, zc + 3.6, zc - 3.6, s)


def _fountain(out, side, zc):
    x = side * XW
    s = -side
    _B(out, (0.08, 2.4, 2.6), (x + s * 0.04, 2.6, zc), (170, 220, 236), bevel=False, cast=False)   # splash tiles
    _B(out, (1.1, 0.9, 1.8), (x + s * 0.55, 2.9, zc), METAL_C)
    _B(out, (0.9, 0.12, 1.4), (x + s * 0.6, 3.36, zc), (230, 236, 244))
    _B(out, (0.5, 1.6, 0.6), (x + s * 0.3, 1.2, zc), (176, 184, 198))
    _C(out, 0.07, 0.3, (x + s * 0.5, 3.5, zc + 0.4), (120, 130, 150), seg=8)
    _skirt_x(out, x, zc + 2.0, zc - 2.0, s)


def _clock(out, side, zc, y=9.9):
    x = side * XW
    s = -side
    _C(out, 0.85, 0.2, (x + s * 0.12, y, zc), (255, 255, 252), rot=(0, 0, 90), seg=24, cast=False)
    _C(out, 0.95, 0.14, (x + s * 0.07, y, zc), (240, 80, 70), rot=(0, 0, 90), seg=24, cast=False)
    _B(out, (0.04, 0.55, 0.1), (x + s * 0.24, y + 0.22, zc), (40, 40, 60), bevel=False, cast=False)
    _B(out, (0.04, 0.1, 0.42), (x + s * 0.25, y, zc - 0.17), (40, 40, 60), bevel=False, cast=False)


def _bin(out, pos, color=(80, 190, 120)):
    x, _, z = pos
    _C(out, 0.6, 1.6, (x, 0.8, z), color, seg=16)
    _C(out, 0.66, 0.16, (x, 1.62, z), tuple(int(c * 0.85) for c in color), seg=16)


def _wet_sign(out, pos, yaw=0.0):
    """Yellow folding A-frame caution sign (a simple slip zig-zag stripe, no text)."""
    x, _, z = pos
    M = mat_trs((x, 0, z), (yaw, 0, 0))
    for sgn in (-1, 1):
        P = M @ trans(0, 0, sgn * 0.32) @ mat_trs((0, 1.05, 0), (0, sgn * 14, 0))
        out.append({'kind': 'box', 'size': (1.1, 2.15, 0.08), 'color': (255, 214, 40), 'bevel': True, 'm': P})
        out.append({'kind': 'box', 'size': (0.7, 0.14, 0.02), 'color': (40, 40, 50), 'bevel': False,
                    'm': P @ mat_trs((0, 0.35, sgn * 0.05), (0, 0, 20)), 'cast': False})
        out.append({'kind': 'box', 'size': (0.7, 0.14, 0.02), 'color': (40, 40, 50), 'bevel': False,
                    'm': P @ mat_trs((0, 0.05, sgn * 0.05), (0, 0, -20)), 'cast': False})
    out.append({'kind': 'box', 'size': (1.2, 0.16, 0.24), 'color': (255, 190, 30), 'bevel': True,
                'm': M @ trans(0, 2.14, 0)})


def _pennants(out, z, y=10.2, n=9, x0=-XW + 0.3, x1=XW - 0.3, sag=0.8, seed=0):
    """A string of triangle pennants across the hall at z (faces +-Z)."""
    xs = np.linspace(x0, x1, 40)

    def ys(x):
        t = (x - x0) / (x1 - x0)
        return y - sag * 4 * t * (1 - t)

    # string as a few straight segments
    pts = [(x, ys(x)) for x in np.linspace(x0, x1, 7)]
    for (a, b) in zip(pts[:-1], pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        _B(out, (L, 0.05, 0.05), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z), (250, 250, 250),
           rot=(0, 0, math.degrees(math.atan2(dy, dx))), bevel=False, cast=False)
    for i in range(n):
        x = x0 + (i + 0.5) * (x1 - x0) / n
        col = PENNANT[(i + seed) % len(PENNANT)]
        # prism: triangle cross-section in local YZ, extruded along local X -> yaw 90 puts the triangle in XY
        out.append({'kind': 'prism', 'size': (0.06, 1.0, 0.95), 'color': col,
                    'm': mat_trs((x, ys(x) - 0.5, z), (90, 0, 180)), 'cast': False})
    _ = xs


def _poster(out, side, zc, kind, y=4.6, w=1.6):
    x = side * XW
    s = -side
    yaw = -90.0 if side > 0 else 90.0
    _Q(out, (w, w * 1.375), (x + s * 0.03, y, zc), (yaw, 0, 0), _tex_poster(kind), ('hall_poster', kind),
       cast=False)


def _furniture(out):
    # ---- left wall (x=-8)
    _classroom_door(out, -1, -26.3, DOOR_COLS[0])          # A  (between -22.6 and -30)
    _fountain(out, -1, -48.0)
    _classroom_door(out, -1, -69.0, DOOR_COLS[1])          # C
    _skirt_x(out, -XW, -46.0, -50.0, +1)
    # ---- right wall (x=+8)
    _bin(out, (7.0, 0, 6.2), (80, 190, 120))
    _poster(out, 1, 3.4, 0)
    _skirt_x(out, XW, Z_START, 0.0, -1)
    _notice_board(out, 1, -27.0, 5)
    _skirt_x(out, XW, -22.4, -23.4, -1)
    _classroom_door(out, 1, -35.0, DOOR_COLS[2])           # B
    _clock(out, 1, -56.0)
    _bin(out, (7.1, 0, -55.0), (255, 140, 60))
    _poster(out, 1, -56.6, 2, y=4.4, w=1.4)
    _skirt_x(out, XW, -54.0, -58.0, -1)
    _wet_sign(out, (4.9, 0, -57.2), yaw=-70.0)
    _classroom_door(out, 1, -77.0, DOOR_COLS[3])           # D
    # second clock over the left side
    _clock(out, -1, -38.0)
    # ---- pennant strings
    _pennants(out, -20.0, seed=0)
    _pennants(out, -52.0, seed=2)
    _pennants(out, -84.0, seed=4, y=10.4)
    # ---- start wall (z=+8): mural + double doors to the gym, poster in the side corridor
    _Q(out, (10.0, 4.4), (-0.5, 6.6, Z_START - 0.03), (180, 0, 0), _tex_mural(), 'hall_mural', cast=False)
    for (xc, col) in ((-6.0 + 0.0, (240, 90, 90)),):
        _B(out, (5.2, 8.0, 0.3), (xc - 0.4, 4.0, Z_START - 0.15), FRAME_C, cast=False)
        for dx in (-1.2, 1.2):
            _B(out, (2.3, 7.6, 0.2), (xc - 0.4 + dx, 3.8, Z_START - 0.3), col, cast=False)
            _C(out, 0.5, 0.06, (xc - 0.4 + dx, 5.4, Z_START - 0.42), GLASS_C, rot=(0, 90, 0), seg=18, emit=0.35,
               cast=False)
    _B(out, (2 * XW, 0.5, 0.12), (0, 0.25, Z_START - 0.06), SKIRT_C, bevel=False, cast=False)
    _bin(out, (5.0, 0, 6.6), (90, 150, 255))
    _Q(out, (1.6, 2.2), (-14.0, 4.6, Z_START - 0.03), (180, 0, 0), _tex_poster(1), ('hall_poster', 1), cast=False)
    _Q(out, (1.6, 2.2), (-18.5, 4.6, Z_START - 0.03), (180, 0, 0), _tex_poster(3), ('hall_poster', 3), cast=False)
    _B(out, (0.3, 7.8, 5.0), (SIDE_X + 0.15, 3.9, 0.6), FRAME_C, cast=False)        # corridor end doors
    for dz in (-1.15, 1.15):
        _B(out, (0.2, 7.4, 2.2), (SIDE_X + 0.3, 3.7, 0.6 + dz), (90, 196, 150), cast=False)
    _B(out, (0.12, 0.5, Z_START - SIDE_Z + LD), (SIDE_X + 0.06, 0.25, (Z_START + SIDE_Z - LD) / 2), SKIRT_C,
       bevel=False, cast=False)
    _B(out, (-XW - SIDE_X, 0.5, 0.12), ((SIDE_X - XW) / 2, 0.25, Z_START - 0.06), SKIRT_C, bevel=False, cast=False)


def _lobby(out):
    # trophy case on the left lobby wall
    x = -XLOB
    zc = -96.0
    _B(out, (1.6, 1.6, 6.0), (x + 0.8, 0.8, zc), WOOD_C)
    _B(out, (1.6, 0.3, 6.0), (x + 0.8, 6.3, zc), WOOD_C, cast=False)
    _B(out, (0.1, 4.6, 6.0), (x + 0.05, 3.9, zc), (90, 70, 140), bevel=False, cast=False)
    for sy in (3.4,):
        _B(out, (1.4, 0.1, 5.8), (x + 0.75, sy, zc), (240, 246, 255), bevel=False, cast=False)
    for k, (tz, s, y0) in enumerate([(-98.2, 1.0, 1.6), (-96.6, 1.3, 1.6), (-94.6, 0.9, 1.6),
                                     (-97.6, 0.8, 3.45), (-95.4, 1.0, 3.45)]):
        _B(out, (0.5 * s, 0.3 * s, 0.5 * s), (x + 0.8, y0 + 0.15 * s, tz), (250, 250, 246), cast=False)
        _C(out, 0.07 * s, 0.4 * s, (x + 0.8, y0 + 0.5 * s, tz), (255, 196, 40), seg=8, emit=0.2, cast=False)
        _C(out, 0.28 * s, 0.5 * s, (x + 0.8, y0 + 0.95 * s, tz), (255, 196, 40), seg=14, emit=0.2, cast=False)
    _B(out, (1.5, 4.6, 5.9), (x + 0.82, 3.9, zc), (210, 236, 255), bevel=False, alpha=0.18, cast=False)
    for dz in (-3.0, 3.0):
        _B(out, (1.6, 6.2, 0.2), (x + 0.8, 3.1, zc + dz), WOOD_C, cast=False)
    # benches + plant on the right lobby wall
    for bz in (-93.0, -99.0):
        _B(out, (1.4, 0.3, 3.6), (XLOB - 0.9, 1.6, bz), WOOD_C)
        for dz in (-1.4, 1.4):
            _B(out, (1.0, 1.5, 0.3), (XLOB - 0.9, 0.75, bz + dz), (90, 100, 130))
    _C(out, 0.7, 1.4, (XLOB - 1.2, 0.7, -96.0), (240, 110, 70), seg=14)
    _S(out, 1.1, (XLOB - 1.2, 2.2, -96.0), (70, 176, 84))
    _S(out, 0.8, (XLOB - 1.5, 3.1, -96.3), (96, 196, 92))
    # big round school crest (shapes only) + posters on the lobby side walls
    _C(out, 1.6, 0.2, (XLOB - 0.1, 7.6, -96.0), (70, 120, 230), rot=(0, 0, 90), seg=28, cast=False)
    _C(out, 1.2, 0.24, (XLOB - 0.1, 7.6, -96.0), (255, 206, 60), rot=(0, 0, 90), seg=28, cast=False)
    _B(out, (0.3, 0.9, 0.9), (XLOB - 0.2, 7.6, -96.0), (255, 255, 255), rot=(0, 45, 0), cast=False)
    _Q(out, (1.6, 2.2), (-XLOB + 0.03, 7.6, -90.5), (90, 0, 0), _tex_poster(2), ('hall_poster', 2), cast=False)
    # lobby back wall either side of the glass: posters
    _Q(out, (1.8, 2.5), (-11.5, 4.6, Z_DOOR + 0.03), (0, 0, 0), _tex_poster(0), ('hall_poster', 0), cast=False)
    _Q(out, (1.8, 2.5), (11.5, 4.6, Z_DOOR + 0.03), (0, 0, 0), _tex_poster(3), ('hall_poster', 3), cast=False)
    # doormat
    _B(out, (8.6, 0.05, 3.0), (0, 0.025, Z_DOOR + 1.7), (110, 124, 160), bevel=False, cast=False)
    # warm light spill on the floor + soft light shafts through the glass
    _Q(out, (16.0, 14.0), (0, 0.03, Z_DOOR + 7.0), (0, -90, 0), _tex_soft('spill'), 'hall_spill',
       blend='add', alpha=0.95, cast=False)
    for (x, w) in ((-5.5, 2.6), (-1.9, 3.4), (1.9, 3.4), (5.5, 2.6)):
        _Q(out, (w, 11.0), (x, 4.6, Z_DOOR + 3.2), (0, -38, 0), _tex_soft('beam'), 'hall_beam',
           blend='add', alpha=0.10, cast=False)


# ---------------------------------------------------------------- glass exit wall + exterior
def _glass_wall(out):
    z = Z_DOOR
    # mullions / frame (aluminium, chunky)
    for x in (-GLASS_HALF - 0.2, -DOOR_HALF - 0.15, DOOR_HALF + 0.15, GLASS_HALF + 0.2):
        _B(out, (0.4, GLASS_TOP, 0.5), (x, GLASS_TOP / 2, z - 0.25), METAL_C, cast=False)
    _B(out, (2 * GLASS_HALF + 0.8, 0.4, 0.5), (0, GLASS_TOP + 0.0, z - 0.25), METAL_C, cast=False)
    _B(out, (2 * GLASS_HALF + 0.8, 0.35, 0.5), (0, DOOR_H + 0.18, z - 0.25), METAL_C, cast=False)
    for s in (-1, 1):
        xc = s * (DOOR_HALF + GLASS_HALF) / 2
        w = GLASS_HALF - DOOR_HALF - 0.3
        _B(out, (w, 0.5, 0.5), (xc, 0.25, z - 0.25), METAL_C, cast=False)                       # sill
        _B(out, (w, 0.16, 0.3), (xc, 4.2, z - 0.25), METAL_C, cast=False)                       # mid rail
        _B(out, (w, DOOR_H - 0.5, 0.06), (xc, (DOOR_H + 0.5) / 2, z - 0.3), GLASS_C, bevel=False,
           alpha=0.14, cast=False)
        _B(out, (0.25, 3.0, 0.03), (xc - 0.5, 5.6, z - 0.24), (255, 255, 255), rot=(0, 0, -25),
           bevel=False, alpha=0.18, cast=False)
    # transom glass
    _B(out, (2 * GLASS_HALF, GLASS_TOP - DOOR_H - 0.4, 0.06), (0, (GLASS_TOP + DOOR_H + 0.35) / 2, z - 0.3),
       GLASS_C, bevel=False, alpha=0.14, cast=False)
    # exit sign above the doors (glowing green box, white arrow, no text)
    _B(out, (2.4, 1.2, 0.4), (0, GLASS_TOP + 0.75, z + 0.2), (250, 250, 250))
    _Q(out, (2.2, 1.0), (0, GLASS_TOP + 0.75, z + 0.42), (0, 0, 0), _tex_exit_sign(), 'hall_exit',
       unlit=True, emit=1.0, cast=False)


def _door_leaves(out, k):
    """Two glass leaves, hinges at x=-4 / +4, swinging OUTWARD (toward -Z) by k*85 degrees."""
    ang = 85.0 * max(0.0, min(1.0, k))
    z = Z_DOOR - 0.25
    w = DOOR_HALF - 0.05
    for s in (-1, 1):
        hx = s * DOOR_HALF
        H = trans(hx, 0, z) @ rot_y(-s * ang)        # left leaf (+ang), right leaf (-ang) -> both open to -Z
        def P(lx, y, lz=0.0):
            return H @ trans(-s * lx, y, lz)
        def box(size, lx, y, col, lz=0.0, **kw):
            it = {'kind': 'box', 'size': size, 'color': col, 'bevel': True, 'm': P(lx, y, lz)}
            it.update(kw)
            out.append(it)
        box((0.36, DOOR_H, 0.3), 0.18, DOOR_H / 2, METAL_C)                # hinge stile
        box((0.36, DOOR_H, 0.3), w - 0.18, DOOR_H / 2, METAL_C)            # meeting stile
        box((w, 0.5, 0.3), w / 2, 0.25, METAL_C)                           # bottom rail (kick plate)
        box((w, 0.36, 0.3), w / 2, DOOR_H - 0.18, METAL_C)                 # top rail
        box((w - 0.6, DOOR_H - 0.86, 0.05), w / 2, DOOR_H / 2 + 0.07, GLASS_C, bevel=False, alpha=0.16,
            cast=False)
        box((0.22, 2.6, 0.03), w / 2 - 0.4, 5.5, (255, 255, 255), bevel=False, alpha=0.2, cast=False)
        # push bar on the hall side (+Z), with two brackets
        box((w - 1.0, 0.3, 0.3), w / 2, 3.5, (236, 240, 248), lz=0.42)
        for bx in (0.7, w - 0.7):
            box((0.2, 0.3, 0.3), bx, 3.5, (150, 160, 176), lz=0.22)


def _tree(out, x, z, s=1.0, v=0):
    _B(out, (0.9 * s, 3.4 * s, 0.9 * s), (x, 1.7 * s, z), TRUNK, emit=0.12)
    c = LEAF[v % len(LEAF)]
    _B(out, (4.6 * s, 3.2 * s, 4.6 * s), (x, 4.6 * s, z), c, emit=0.18)
    _B(out, (3.2 * s, 2.2 * s, 3.2 * s), (x + 0.3 * s, 6.9 * s, z - 0.2 * s), LEAF[(v + 1) % 3], emit=0.18)


def _exterior(out):
    z0 = Z_DOOR - 0.6
    # lawn, path, step, hedges
    _B(out, (420.0, 0.4, 400.0), (0, -0.22, z0 - 200.0), GRASS_C, bevel=False, emit=0.18)
    _B(out, (12.0, 0.4, 3.0), (0, -0.18, z0 - 1.5), PATH_C, bevel=False, emit=0.15)            # landing
    _B(out, (5.0, 0.4, 60.0), (0, -0.19, z0 - 33.0), PATH_C, bevel=False, emit=0.15)           # path
    for s in (-1, 1):
        for k in range(5):
            _B(out, (1.6, 1.2, 4.0), (s * 4.2, 0.6, z0 - 8.0 - k * 7.0), (66, 170, 76), emit=0.15)
        _S(out, 0.35, (s * 4.2, 1.35, z0 - 5.4), (255, 120, 160), emit=0.2)
    # a few trees, a bench, a distant hedge line and a far school wing
    for (x, z, s, v) in ((-11, -116, 1.1, 0), (12, -114, 1.0, 1), (-20, -132, 1.3, 2), (22, -136, 1.2, 0),
                         (-6, -150, 1.2, 1), (9, -158, 1.4, 2), (-32, -150, 1.4, 1), (34, -160, 1.5, 2)):
        _tree(out, x, z, s, v)
    _B(out, (3.6, 0.3, 1.2), (8.5, 1.6, -122.0), WOOD_C, emit=0.15)
    _B(out, (3.6, 1.2, 0.3), (8.5, 2.3, -122.6), WOOD_C, emit=0.15)
    for dx in (-1.5, 1.5):
        _B(out, (0.3, 1.5, 1.0), (8.5 + dx, 0.75, -122.0), (90, 100, 130), emit=0.1)
    _B(out, (200.0, 2.0, 3.0), (0, 1.0, -185.0), (70, 170, 80), emit=0.2)
    _B(out, (40.0, 14.0, 12.0), (-40, 7.0, -200.0), (255, 200, 150), emit=0.25)                 # far wing
    _B(out, (40.0, 1.0, 12.6), (-40, 14.3, -200.0), (230, 120, 90), emit=0.25)


# ---------------------------------------------------------------- landmarks
def _semicircle(c, r_in=5.0, r_out=7.4):
    """20 points around c on the hall side (+Z), open toward -Z; yaw faces c."""
    pts, yaws = [], []
    for (r, n, a0, a1) in ((r_in, 9, -80.0, 80.0), (r_out, 11, -86.0, 86.0)):
        for i in range(n):
            a = math.radians(a0 + (a1 - a0) * i / (n - 1))
            x, z = c[0] + r * math.sin(a), c[2] + r * math.cos(a)
            pts.append((round(x, 3), 0.0, round(z, 3)))
            yaws.append(round(math.degrees(math.atan2(c[0] - x, c[2] - z)), 2))
    return pts, yaws


def _crowd():
    """30 points in chatty little groups along the hall.  Kept clear: the carry lane (|x| < 4.6, z -20..-42 holds
    only wall-side pairs), the box lane (x 0.4..4.4, z -46..-72) and the teacher scene (x < -1.5, z -33..-43)."""
    groups = [  # (x, z, n, kind)   kind 'ring' = facing each other round a centre, 'wall' = pair along the lockers
        (-3.0, -15.5, 2, 'ring'), (2.6, -18.5, 3, 'ring'),
        (5.4, -26.0, 2, 'wall'), (-5.4, -27.5, 2, 'wall'), (5.4, -44.0, 2, 'wall'),
        (-3.0, -49.5, 3, 'ring'), (5.4, -51.0, 2, 'wall'), (-3.2, -56.5, 2, 'ring'),
        (5.4, -62.5, 2, 'wall'), (-3.4, -64.5, 3, 'ring'), (5.4, -69.5, 2, 'wall'),
        (-0.8, -76.0, 3, 'ring'), (3.8, -80.5, 2, 'ring')]
    pts, yaws = [], []
    for gi, (gx, gz, n, kind) in enumerate(groups):
        r = _rng(77, gi)
        a0, jx, jz, jy = (float(v) for v in (r.uniform(0, 360), r.uniform(-0.2, 0.2), r.uniform(-0.2, 0.2),
                                              r.uniform(-15, 15)))
        for k in range(n):
            if kind == 'wall':
                # leaning on the lockers side by side, backs to the wall, turned toward each other
                x, z = gx, gz + (k - 0.5) * 2.7
                base = -90.0 if gx > 0 else 90.0
                yaw = base + (15.0 if k == 0 else -15.0) * (1 if gx > 0 else -1)
            else:
                rad = 1.6 if n == 2 else 1.9
                a = math.radians(a0 + k * 360.0 / n)
                x = gx + rad * math.sin(a) + jx
                z = gz + rad * math.cos(a) + jz
                yaw = math.degrees(math.atan2(gx - x, gz - z)) + jy
                x = max(-XL + 2.0, min(XL - 2.0, x))   # body (arms incl.) clear of the lockers
            pts.append((round(x, 3), 0.0, round(z, 3)))
            yaws.append(round((yaw + 180.0) % 360.0 - 180.0, 2))
    return pts, yaws


AMBUSH = (0.0, 0.0, -93.5)
_SING, _SING_YAW = _semicircle(AMBUSH)
_CROWD, _CROWD_YAW = _crowd()

HALL = {
    'milo_locker': (4.9, 0.0, -11.3),
    'milo_locker_door': (XL, 0.0, MILO_LOCKER_Z),        # centre of his locker opening at floor level
    'corner_peek': (-7.7, 0.0, -5.5),
    'back_to_lockers': (-5.95, 0.0, -14.0),        # back flat against the left (corner) bank, facing +X
    'hall_mid': (0.0, 0.0, -44.0),
    'teacher_spot': (-3.6, 0.0, -38.0),
    'student_a': (-0.2, 0.0, -36.6),
    'student_b': (-0.4, 0.0, -39.6),
    'crawl_a': (-5.5, 0.0, -31.0),
    'crawl_b': (-5.5, 0.0, -45.0),
    'box_a': (2.4, 0.0, -47.0),
    'box_b': (2.4, 0.0, -72.0),
    'exit_stand': (0.0, 0.0, Z_DOOR + 3.0),
    'ambush': AMBUSH,
    'kevin_ambush': (2.3, 0.0, -93.0),
    'carry_a': (0.0, 0.0, -40.0),
    'carry_b': (0.0, 0.0, -22.0),
    'door_center': (0.0, 0.0, Z_DOOR),
    'exit_sign': (0.0, GLASS_TOP + 0.75, Z_DOOR + 0.42),
    'singers': _SING,
    'crowd_spots': _CROWD,
    # numbers
    'floor_y': 0.0,
    'width': 2 * XW,                 # wall to wall in the main hall
    'clear_width': 2 * XL,           # locker front to locker front
    'ceiling_y': CEIL,
    'locker_depth': LD,
    'locker_top_y': LH,
    'locker_front_x': XL,            # +-: left fronts at -6.6, right fronts at +6.6
    'locker_width': LW,
    'z_start': Z_START, 'z_lobby': Z_LOBBY, 'z_door': Z_DOOR, 'lobby_half_width': XLOB,
    'door_half_width': DOOR_HALF, 'door_height': DOOR_H,
    'axis': 'main hall along Z: start wall z=+8 (yaw 0 faces it), exit glass doors at z=-104 (yaw 180 faces '
            'them); x<0 = LEFT wall (lockers face +X), x>0 = RIGHT wall (lockers face -X, Milo\'s locker)',
}
HALL['yaw'] = {
    'milo_locker': -78.0, 'corner_peek': 180.0, 'back_to_lockers': 90.0, 'hall_mid': 0.0,
    'teacher_spot': 90.0, 'student_a': -105.0, 'student_b': -75.0,
    'crawl_a': 180.0, 'crawl_b': 180.0, 'box_a': 180.0, 'box_b': 180.0,
    'exit_stand': 180.0, 'ambush': 180.0, 'kevin_ambush': -160.0,
    'carry_a': 0.0, 'carry_b': 0.0, 'door_center': 0.0,
    'singers': _SING_YAW, 'crowd_spots': _CROWD_YAW,
}

# ---------------------------------------------------------------- cameras (all inside, 9:16)
CAMS = {
    'carry_front': {'pos': (0.5, 4.8, -9.0), 'target': (0.0, 5.2, -40.0), 'fov': 40},
    'locker_medium': {'pos': (-5.8, 5.0, -12.0), 'target': (5.4, 5.3, -12.5), 'fov': 40},
    'corner_ots': {'pos': (-7.0, 5.4, 4.5), 'target': (-4.0, 5.6, -40.0), 'fov': 44},
    'floor_low': {'pos': (-4.0, 1.0, -54.0), 'target': (-4.2, 4.6, -38.0), 'fov': 52},
    'box_side': {'pos': (-6.1, 4.4, -60.0), 'target': (2.4, 5.4, -60.0), 'fov': 60},
    'door_low': {'pos': (0.8, 1.6, -91.0), 'target': (0.0, 5.6, -104.0), 'fov': 60},
    'ambush_medium': {'pos': (1.2, 5.0, -103.2), 'target': (0.9, 5.8, -88.0), 'fov': 50},
    'crowd_wide': {'pos': (0.0, 8.4, -4.0), 'target': (0.0, 4.4, -60.0), 'fov': 50},
    'ambush_wide': {'pos': (9.0, 9.4, -102.5), 'target': (-0.5, 2.6, -90.0), 'fov': 56},
}

# ---------------------------------------------------------------- look
HALL_SKY = {'top': (52, 132, 240), 'horizon': (180, 226, 255), 'bottom': (200, 232, 255), 'stars': 0.0,
            'glow': {'dir': (0.2, 0.5, -1.0), 'color': (255, 250, 222), 'size': 12.0, 'strength': 0.35}}
HALL_LIGHT = {'dir': (-0.08, -1.0, -0.42), 'ambient': 0.72, 'key': 0.36,
              'color': (255, 248, 232), 'ambient_color': (246, 246, 255)}
HALL_POST = {'bloom': 0.2, 'vignette': 0.06, 'grade': (255, 253, 248), 'saturation': 1.12}
HALL_LOOK = {'sky': HALL_SKY, 'light': HALL_LIGHT, 'post': HALL_POST,
             'shadows': {'strength': 0.42, 'radius': 20, 'soft': 1.3}}


def hall_look(center=None, radius=20, strength=None):
    d = {'sky': dict(HALL_SKY), 'light': dict(HALL_LIGHT), 'post': dict(HALL_POST),
         'shadows': dict(HALL_LOOK['shadows'], radius=radius)}
    if center is not None:
        d['shadows']['center'] = tuple(center)
    if strength is not None:
        d['shadows']['strength'] = strength
    return d


# ---------------------------------------------------------------- public API
_CACHE = {}


def _static():
    if 'static' not in _CACHE:
        out = []
        _floor_ceiling(out)
        _walls(out)
        _lockers(out)
        _furniture(out)
        _lobby(out)
        _glass_wall(out)
        _exterior(out)
        _CACHE['static'] = out
    return _CACHE['static']


def hall_items(doors=0.0, locker=1.0):
    """Whole hallway. Static part cached; returns a NEW list each call (the cached items themselves must not be
    mutated). doors 0..1 swings both exit leaves outward; locker 0..1 opens Milo's locker door (1 = open)."""
    out = list(_static())
    _door_leaves(out, float(doors))
    _milo_locker_door(out, float(locker))
    return out


if __name__ == '__main__':
    print(len(hall_items()), 'items')
