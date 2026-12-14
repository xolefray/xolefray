"""set_bedroom.py - Milo's bright, cosy kid's bedroom (S08 mirror bootcamp).

CONTRACT
    items = bedroom_items(cut=None)    # static list (cached): room + furniture + the MIRROR WORLD behind the mirror
                                       # cut: None | 'front' | 'left' | 'right' omits that wall (+ its reflection)
                                       # for cameras placed outside the room. All CAMS below are INSIDE: cut=None.
    ROOM                               # landmarks (world xyz) + ROOM['yaw'][name] + numbers (ceiling_y, mirror_z ...)
    CAMS                               # 'mirror_ots', 'mirror_side', 'ceiling_bonk', 'bed_kevin' (+ extras)
    mirror_pose(pose) -> pose          # pose of Milo's reflection: draw avatar_items(style, mirror_pose(pose)) too
    mirror_items(items) -> items       # exact geometric reflection of ANY item list (Kevin, props, fx positions)
    mirror_point(xyz) -> xyz
    ROOM_LIGHT                         # suggested frame['light'] for this room (soft, mostly top-down)

ROOM (Y up, floor y=0): interior x -7..7, z -6..6, ceiling underside y = 9.0.  Walls 0.4 thick.
    Back wall (z -6.4..-6.0) holds the big standing MIRROR. Window on the left wall (x=-7), bed along the right
    wall (x=+7), desk under the window, shelves on the back wall right of the mirror, round rug in the middle.

THE MIRROR
    The mirror lies in the plane z = MIRROR_Z = -6.0 (the inner face of the back wall), opening
    x -4.4..0.2 (centre x = -2.1), y 0.55..8.55, with a chunky wooden frame and a faint blue-white glass quad
    (alpha 0.12) in the plane.  Behind it a real mirrored duplicate of the whole room is built: every room item
    reflected through z -> 2*MIRROR_Z - z (i.e. z' = -12 - z).  The duplicate lives at z -18..-6, behind the back
    wall, so it is only seen through the opening.
    To show a character's reflection, ALSO draw the reflected character:
        items += avatar.avatar_items('milo', pose) + avatar.avatar_items('milo', mirror_pose(pose))
    mirror_pose: pos (x, y, z) -> (x, y, -12 - z); yaw -> 180 - yaw; roll, head_yaw negated; left/right arms,
    legs and props swapped.  (Face decal stays unflipped - symmetric faces read correctly.)  For non-avatar items
    use mirror_items(items) (Kevin on the bed, props, fx). Anything that is NOT reflected is simply invisible in the
    mirror, so you may skip reflecting things that the camera cannot see through the frame.

POSES
    Facing the mirror: pose = {'pos': ROOM['mirror_stand'], 'yaw': 180}  (back to the usual camera, face to mirror)
    Float: add 'lift' (or raise pos y) by 1.0 / 2.5.  Ceiling bonk: lift = ROOM['bonk_lift'] (3.29 for milo:
    hair top touches the ceiling; head cylinder top then at 8.49).  ROOM['bonk_lift_head'] = 3.80 would put the
    bare head cylinder top on the ceiling (hair sinks into it) - use bonk_lift for the pinned hold, overshoot to
    ~3.5 for one frame on impact.
    Kevin on the bed: creatures.turtle_items({'pos': ROOM['bed_top'], 'yaw': ROOM['yaw']['bed_top']}).
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m

# ---------------------------------------------------------------- geometry
X0, X1 = -7.0, 7.0
Z0, Z1 = -6.0, 6.0
CEIL = 9.0
WT = 0.4                    # wall thickness
MIRROR_Z = Z0               # mirror plane
MX0, MX1 = -4.4, 0.2        # mirror opening x
MY0, MY1 = 0.55, 8.55       # mirror opening y
MCX = (MX0 + MX1) / 2

# ---------------------------------------------------------------- palette
WALL_C = (190, 222, 250)
WALL_ACCENT = (255, 226, 150)       # back wall (mirror wall) accent colour
FLOOR_C = (214, 160, 104)
CEIL_C = (252, 252, 248)
SKIRT_C = (252, 252, 248)
FRAME_C = (176, 112, 62)
FRAME_HI = (210, 146, 86)
BED_C = (246, 246, 240)
BLANKET = (150, 104, 226)
BLANKET_HI = (182, 146, 246)
PILLOW = (255, 255, 255)
DESK_C = (250, 250, 246)
CHAIR_C = (240, 86, 80)
RUG_C = (255, 196, 64)
RUG_RING = (255, 140, 60)
SHELF_C = (255, 255, 250)
BOOKS = [(230, 70, 70), (60, 140, 230), (255, 200, 50), (80, 190, 110), (170, 100, 220), (255, 140, 60)]
TROPHY = (255, 200, 40)
CURTAIN = (255, 150, 120)


def _B(out, size, pos, color, rot=(0, 0, 0), bevel=True, **kw):
    it = {'kind': 'box', 'size': tuple(size), 'm': mat_trs(pos, rot), 'color': tuple(color), 'bevel': bevel}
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


# ---------------------------------------------------------------- textures (shapes only, no text)
_TEX = {}
_CLEAR = Image.new('RGBA', (2, 2), (0, 0, 0, 0))   # unused faces get this (engine instancing workaround)


def _tex_floor():
    if 'floor' not in _TEX:
        W, H = 1024, 1024
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        n = 12                               # planks run along X
        rng = np.random.default_rng(2)
        for i in range(n):
            y0 = i * H / n
            d.rectangle([0, y0, W, y0 + 3], fill=(120, 70, 30, 90))
            off = float(rng.uniform(0, W))
            for k in range(3):
                x = (off + k * W / 2.5) % W
                d.rectangle([x, y0, x + 3, y0 + H / n], fill=(120, 70, 30, 70))
            if i % 2:
                d.rectangle([0, y0 + 4, W, y0 + H / n], fill=(255, 230, 190, 22))
        _TEX['floor'] = im
    return _TEX['floor']


def _tex_window():
    if 'window' not in _TEX:
        W, H = 256, 256
        im = Image.new('RGBA', (W, H), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        for y in range(H):
            k = y / H
            c = (int(120 + 90 * k), int(190 + 45 * k), 255, 255)
            d.line([(0, y), (W, y)], fill=c)
        for (cx, cy, r) in [(80, 150, 34), (118, 136, 44), (160, 152, 32), (200, 70, 20), (226, 64, 26)]:
            d.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.8], fill=(255, 255, 255, 255))
        d.rectangle([0, 214, W, H], fill=(120, 200, 100, 255))           # far lawn / hill
        d.ellipse([150, 180, 260, 250], fill=(76, 170, 80, 255))         # tree
        _TEX['window'] = im
    return _TEX['window']


def _tex_poster(kind):
    key = ('poster', kind)
    if key not in _TEX:
        W, H = 192, 256
        bg = {'rocket': (40, 50, 110), 'planet': (255, 120, 90), 'stripes': (80, 200, 180)}[kind]
        im = Image.new('RGBA', (W, H), bg + (255,))
        d = ImageDraw.Draw(im)
        if kind == 'rocket':
            for (x, y) in [(20, 30), (160, 50), (40, 200), (150, 210), (100, 20), (30, 120)]:
                d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=(255, 255, 220, 255))
            d.polygon([(96, 40), (126, 110), (126, 180), (66, 180), (66, 110)], fill=(240, 240, 250, 255))
            d.ellipse([84, 100, 108, 124], fill=(90, 190, 255, 255))
            d.polygon([(66, 150), (40, 190), (66, 180)], fill=(240, 70, 70, 255))
            d.polygon([(126, 150), (152, 190), (126, 180)], fill=(240, 70, 70, 255))
            d.polygon([(76, 180), (96, 230), (116, 180)], fill=(255, 190, 40, 255))
        elif kind == 'planet':
            d.ellipse([46, 70, 146, 170], fill=(255, 220, 90, 255))
            d.ellipse([20, 105, 172, 135], outline=(255, 255, 255, 255), width=8)
            d.ellipse([30, 190, 60, 220], fill=(255, 255, 255, 255))
        else:
            for i in range(5):
                d.rectangle([0, 30 + i * 46, W, 50 + i * 46], fill=(255, 250, 230, 255))
            d.ellipse([60, 90, 132, 162], fill=(255, 90, 120, 255))
        d.rectangle([0, 0, W - 1, H - 1], outline=(255, 255, 255, 255), width=8)
        _TEX[key] = im
    return _TEX[key]


def _quad(out, size, pos, rot, img, key, **kw):
    it = {'kind': 'quad', 'size': tuple(size), 'm': mat_trs(pos, rot), 'img': img, 'tex_key': key}
    it.update(kw)
    out.append(it)
    return it


# ---------------------------------------------------------------- room
def _shell(cut):
    out = []
    w, d = X1 - X0, Z1 - Z0
    cx, cz = (X0 + X1) / 2, (Z0 + Z1) / 2
    f = _B(out, (w, 0.3, d), (cx, -0.15, cz), FLOOR_C, bevel=False, cast=False)
    f['tex'] = {k: (_tex_floor() if k == 'top' else _CLEAR) for k in ('front', 'back', 'left', 'right', 'top', 'bottom')}
    f['tex_key'] = 'bed_floor'
    _B(out, (w, 0.3, d), (cx, CEIL + 0.15, cz), CEIL_C, bevel=False, cast=False)
    if cut != 'left':
        _left_wall(out)
    if cut != 'right':
        _B(out, (WT, CEIL, d), (X1 + WT / 2, CEIL / 2, cz), WALL_C, bevel=False, cast=False)
        _B(out, (0.12, 0.6, d), (X1 - 0.06, 0.3, cz), SKIRT_C, bevel=False, cast=False)
    if cut != 'front':
        _B(out, (w + 2 * WT, CEIL, WT), (cx, CEIL / 2, Z1 + WT / 2), WALL_C, bevel=False, cast=False)
        _B(out, (w, 0.6, 0.12), (cx, 0.3, Z1 - 0.06), SKIRT_C, bevel=False, cast=False)
        _B(out, (2.6, 6.2, 0.2), (-3.2, 3.1, Z1 - 0.1), (250, 250, 246), cast=False)          # door to the hall
        _B(out, (2.0, 5.6, 0.12), (-3.2, 2.9, Z1 - 0.22), (120, 180, 240), cast=False)
        _S(out, 0.16, (-2.5, 2.9, Z1 - 0.35), (250, 200, 70))
    # ceiling light
    _C(out, 1.2, 0.3, (0.0, CEIL - 0.15, 0.0), (255, 252, 236), seg=24, emit=0.9, cast=False)
    _C(out, 1.4, 0.08, (0.0, CEIL - 0.04, 0.0), (240, 240, 236), seg=24, cast=False)
    return out


def _left_wall(out):
    """Left wall (x=-7) with the daylight window (z 0.4..4.0, y 3.0..7.2)."""
    wz0, wz1, wy0, wy1 = 0.4, 4.0, 3.0, 7.2
    x = X0 - WT / 2
    for (z0, z1) in ((Z0, wz0), (wz1, Z1)):
        _B(out, (WT, CEIL, z1 - z0), (x, CEIL / 2, (z0 + z1) / 2), WALL_C, bevel=False, cast=False)
    _B(out, (WT, wy0, wz1 - wz0), (x, wy0 / 2, (wz0 + wz1) / 2), WALL_C, bevel=False, cast=False)
    _B(out, (WT, CEIL - wy1, wz1 - wz0), (x, (CEIL + wy1) / 2, (wz0 + wz1) / 2), WALL_C, bevel=False, cast=False)
    _B(out, (0.12, 0.6, Z1 - Z0), (X0 + 0.06, 0.3, 0.0), SKIRT_C, bevel=False, cast=False)
    # daylight view (unlit picture just outside), frame and cross bars, sill, curtains
    _quad(out, (wz1 - wz0 + 0.4, wy1 - wy0 + 0.4), (X0 - WT - 0.05, (wy0 + wy1) / 2, (wz0 + wz1) / 2), (90, 0, 0),
          _tex_window(), 'bed_window', unlit=True, emit=0.6, cast=False)
    cz, cy = (wz0 + wz1) / 2, (wy0 + wy1) / 2
    for (sz, sy, pz, py) in [(wz1 - wz0 + 0.5, 0.3, cz, wy1 + 0.05), (wz1 - wz0 + 0.5, 0.3, cz, wy0 - 0.05),
                             (0.3, wy1 - wy0, wz0 - 0.05, cy), (0.3, wy1 - wy0, wz1 + 0.05, cy),
                             (0.16, wy1 - wy0, cz, cy), (wz1 - wz0, 0.16, cz, cy)]:
        _B(out, (0.3, sy, sz), (X0 + 0.05, py, pz), (255, 255, 252), cast=False)
    _B(out, (0.7, 0.22, wz1 - wz0 + 1.0), (X0 + 0.3, wy0 - 0.25, cz), (255, 255, 252))
    for z in (wz0 - 0.75, wz1 + 0.75):
        _B(out, (0.3, wy1 - wy0 + 1.6, 1.2), (X0 + 0.3, (wy0 + wy1) / 2 + 0.2, z), CURTAIN, cast=False)
    _C(out, 0.07, wz1 - wz0 + 3.2, (X0 + 0.35, wy1 + 1.0, cz), (180, 120, 70), rot=(0, 90, 0), seg=8, cast=False)


def _back_wall(out):
    """Back wall (z -6.4..-6.0) with the mirror opening, frame and glass. NOT reflected."""
    z = Z0 - WT / 2
    xa, xb = X0 - WT, X1 + WT
    _B(out, (MX0 - xa, CEIL, WT), ((xa + MX0) / 2, CEIL / 2, z), WALL_ACCENT, bevel=False, cast=False)
    _B(out, (xb - MX1, CEIL, WT), ((MX1 + xb) / 2, CEIL / 2, z), WALL_ACCENT, bevel=False, cast=False)
    _B(out, (MX1 - MX0, CEIL - MY1, WT), (MCX, (CEIL + MY1) / 2, z), WALL_ACCENT, bevel=False, cast=False)
    _B(out, (MX1 - MX0, MY0, WT), (MCX, MY0 / 2, z), WALL_ACCENT, bevel=False, cast=False)
    _B(out, (MX0 - X0, 0.6, 0.12), ((X0 + MX0) / 2, 0.3, Z0 + 0.06), SKIRT_C, bevel=False, cast=False)
    _B(out, (X1 - MX1, 0.6, 0.12), ((MX1 + X1) / 2, 0.3, Z0 + 0.06), SKIRT_C, bevel=False, cast=False)
    # chunky wooden frame (stands proud of the wall into the room)
    fw, fd = 0.5, 0.5
    fz = Z0 + fd / 2 - 0.1
    _B(out, (MX1 - MX0 + 2 * fw, fw, fd), (MCX, MY1 + fw / 2, fz), FRAME_C)
    _B(out, (MX1 - MX0 + 2 * fw, fw, fd), (MCX, MY0 - fw / 2 + 0.02, fz), FRAME_C)
    _B(out, (fw, MY1 - MY0 + 2 * fw, fd), (MX0 - fw / 2, (MY0 + MY1) / 2, fz), FRAME_C)
    _B(out, (fw, MY1 - MY0 + 2 * fw, fd), (MX1 + fw / 2, (MY0 + MY1) / 2, fz), FRAME_C)
    _B(out, (MX1 - MX0 + 1.4, 0.28, 0.7), (MCX, MY1 + fw + 0.14, fz + 0.1), FRAME_HI)        # crown moulding
    for x in (MX0 - 0.1, MX1 + 0.1):                                                         # little feet
        _B(out, (0.7, 0.3, 0.9), (x, 0.15, Z0 + 0.4), FRAME_HI)
    # faint glass in the mirror plane (+ two soft highlight streaks)
    _B(out, (MX1 - MX0, MY1 - MY0, 0.02), (MCX, (MY0 + MY1) / 2, MIRROR_Z + 0.01), (226, 240, 255),
       bevel=False, alpha=0.12, cast=False)
    for (dx, wdt) in ((-1.2, 0.35), (-0.5, 0.14)):
        _B(out, (wdt, MY1 - MY0 - 0.4, 0.02), (MCX + dx, (MY0 + MY1) / 2, MIRROR_Z + 0.03), (255, 255, 255),
           bevel=False, alpha=0.10, cast=False, rot=(0, 0, -18))
    return out


def _furniture():
    out = []
    # --- bed along the right wall, headboard at the front wall
    bx0, bx1, bz0, bz1 = 3.2, 7.0, -0.6, 5.8
    bxc, bzc = (bx0 + bx1) / 2, (bz0 + bz1) / 2
    _B(out, (bx1 - bx0, 1.1, bz1 - bz0), (bxc, 0.75, bzc), BED_C)                      # base
    for (x, z) in ((bx0 + 0.25, bz0 + 0.25), (bx1 - 0.25, bz0 + 0.25)):
        _B(out, (0.4, 0.3, 0.4), (x, 0.15, z), (220, 220, 214))
    _B(out, (bx1 - bx0 - 0.1, 0.6, bz1 - bz0 - 0.1), (bxc, 1.6, bzc), (255, 255, 255))   # mattress
    _B(out, (bx1 - bx0 + 0.1, 0.4, 4.6), (bxc, 2.02, bz0 + 2.25), BLANKET)              # blanket
    _B(out, (bx1 - bx0 + 0.12, 0.42, 0.5), (bxc, 2.03, bz0 + 4.6), BLANKET_HI)          # folded edge
    _B(out, (2.6, 0.55, 1.2), (bxc, 2.1, bz1 - 0.8), PILLOW)
    _B(out, (bx1 - bx0, 3.6, 0.4), (bxc, 1.8, bz1 + 0.0), BED_C)                        # headboard
    _B(out, (bx1 - bx0, 1.8, 0.35), (bxc, 0.9, bz0 - 0.1), BED_C)                       # footboard
    # nightstand
    _B(out, (1.8, 2.0, 1.6), (bx0 - 1.2, 1.0, bz1 - 0.9), (255, 214, 120))
    _C(out, 0.3, 0.3, (bx0 - 1.2, 2.15, bz1 - 0.9), (80, 170, 230), seg=12)
    _S(out, 0.55, (bx0 - 1.2, 2.75, bz1 - 0.9), (255, 250, 210), emit=0.5)
    # --- desk under the window (left wall) + chair
    dz0, dz1 = -0.4, 4.8
    _B(out, (2.4, 0.3, dz1 - dz0), (X0 + 1.2, 3.0, (dz0 + dz1) / 2), DESK_C)
    for z in (dz0 + 0.2, dz1 - 0.2):
        _B(out, (2.2, 2.85, 0.3), (X0 + 1.2, 1.42, z), DESK_C)
    _B(out, (1.6, 1.0, 1.1), (X0 + 1.0, 3.65, 3.6), (60, 64, 80))                     # blank tablet stand / screen
    _B(out, (1.0, 0.4, 0.5), (X0 + 1.4, 3.35, 0.8), (255, 120, 140))                    # pencil box
    _C(out, 0.28, 0.7, (X0 + 0.9, 3.5, 0.2), (80, 190, 120), seg=12)                    # cup
    _B(out, (1.6, 0.3, 1.6), (X0 + 3.1, 1.9, 2.2), CHAIR_C)
    _B(out, (0.3, 2.0, 1.6), (X0 + 3.85, 2.9, 2.2), CHAIR_C)
    _C(out, 0.12, 1.8, (X0 + 3.1, 0.9, 2.2), (70, 74, 86), seg=8)
    _C(out, 0.7, 0.12, (X0 + 3.1, 0.06, 2.2), (70, 74, 86), seg=12)
    # --- shelves on the back wall right of the mirror
    for sy in (4.4, 6.2):
        _B(out, (4.4, 0.22, 1.0), (4.2, sy, Z0 + 0.5), SHELF_C)
    rng = np.random.default_rng(4)
    x = 2.3
    for i in range(6):
        h = float(rng.uniform(0.9, 1.3))
        _B(out, (0.36, h, 0.8), (x, 4.51 + h / 2, Z0 + 0.5), BOOKS[i % len(BOOKS)])
        x += 0.42
    _B(out, (0.9, 0.18, 0.7), (5.8, 4.6, Z0 + 0.5), (230, 70, 70))
    # trophies on the top shelf
    for (tx, s) in ((2.8, 1.0), (4.0, 1.25), (5.3, 0.9)):
        _B(out, (0.6 * s, 0.3 * s, 0.6 * s), (tx, 6.31 + 0.15 * s, Z0 + 0.5), (250, 250, 246))
        _C(out, 0.08 * s, 0.4 * s, (tx, 6.31 + 0.5 * s, Z0 + 0.5), TROPHY, seg=8, emit=0.15)
        _C(out, 0.3 * s, 0.5 * s, (tx, 6.31 + 0.95 * s, Z0 + 0.5), TROPHY, seg=14, emit=0.15)
    # toy chest under the shelves
    _B(out, (3.2, 1.6, 1.6), (4.6, 0.8, Z0 + 1.0), (70, 160, 230))
    _B(out, (3.3, 0.3, 1.7), (4.6, 1.7, Z0 + 1.0), (255, 200, 60))
    _S(out, 0.55, (3.5, 2.4, Z0 + 1.0), (255, 90, 90))                                  # ball on the chest
    # --- round rug
    _C(out, 3.2, 0.06, (-1.0, 0.03, 0.6), RUG_C, seg=32, cast=False)
    _C(out, 2.3, 0.07, (-1.0, 0.035, 0.6), RUG_RING, seg=32, cast=False)
    _C(out, 1.2, 0.08, (-1.0, 0.04, 0.6), (255, 240, 200), seg=32, cast=False)
    # --- posters (shapes only)
    _quad(out, (2.1, 2.8), (X0 + 0.03, 6.2, -2.8), (90, 0, 0), _tex_poster('rocket'), 'p_rocket', cast=False)
    _quad(out, (1.8, 2.4), (X1 - 0.03, 6.0, 1.8), (-90, 0, 0), _tex_poster('planet'), 'p_planet', cast=False)
    _quad(out, (1.8, 2.4), (5.8, 5.4, Z1 - 0.03), (180, 0, 0), _tex_poster('stripes'), 'p_stripes', cast=False)
    # --- potted plant in the front-left corner, beanbag
    _C(out, 0.6, 1.2, (X0 + 0.9, 0.6, Z1 - 0.9), (230, 110, 70), seg=14)
    _S(out, 1.0, (X0 + 0.9, 1.9, Z1 - 0.9), (70, 170, 80))
    _S(out, 0.7, (X0 + 1.3, 2.6, Z1 - 1.1), (96, 190, 90))
    _S(out, 1.3, (-5.2, 0.9, -4.3), (255, 140, 180))                                    # beanbag
    return out


# ---------------------------------------------------------------- reflection helpers
_RF = trans(0, 0, 2 * MIRROR_Z) @ np.diag([1.0, 1.0, -1.0, 1.0])


def mirror_point(p):
    return (float(p[0]), float(p[1]), float(2 * MIRROR_Z - p[2]))


def mirror_items(items):
    """Exact reflection of engine items through the mirror plane z = MIRROR_Z (works for any kind)."""
    out = []
    for it in items:
        r = dict(it)
        if it.get('billboard'):
            if it.get('m') is not None:
                m = np.asarray(it['m'], float).copy()
                m[2, 3] = 2 * MIRROR_Z - m[2, 3]
                r['m'] = m
            else:
                r['pos'] = mirror_point(it.get('pos', (0, 0, 0)))
            out.append(r)
            continue
        if it.get('m') is not None:
            M = np.asarray(it['m'], float).reshape(4, 4)
        else:
            M = mat_trs(it.get('pos', (0, 0, 0)), it.get('rot', (0, 0, 0)))
        r.pop('pos', None)
        r.pop('rot', None)
        r['m'] = _RF @ M
        out.append(r)
    return out


def _swap(p, a, b):
    va, vb = p.get(a), p.get(b)
    if a in p or b in p:
        p[b], p[a] = va, vb
        for k in (a, b):
            if p[k] is None:
                del p[k]


def mirror_pose(pose):
    """Pose of the reflection of an avatar pose (see module docstring)."""
    p = dict(pose or {})
    x, y, z = p.get('pos', (0.0, 0.0, 0.0))
    p['pos'] = (x, y, 2 * MIRROR_Z - z)
    p['yaw'] = 180.0 - float(p.get('yaw', 0.0))
    if 'roll' in p:
        p['roll'] = -float(p['roll'])
    if 'head_yaw' in p:
        p['head_yaw'] = -float(p['head_yaw'])
    _swap(p, 'arm_l', 'arm_r')
    _swap(p, 'leg_l', 'leg_r')
    _swap(p, 'prop_l', 'prop_r')
    return p


# ---------------------------------------------------------------- landmarks, cams
ROOM = {
    'mirror_stand': (-2.1, 0.0, -2.8),   # Milo's feet, facing the mirror (yaw 180); reflection at z -9.2
    'mirror_center': (MCX, (MY0 + MY1) / 2, MIRROR_Z),
    'bed_top': (5.1, 2.22, 0.9),         # top of the blanket near the foot of the bed (Kevin sits here)
    'bed_sit': (3.6, 2.2, 2.2),          # edge of the bed for a sitting avatar
    'window': (X0, 5.1, 2.2),
    'desk': (X0 + 1.2, 3.15, 2.2),
    'room_center': (0.0, 0.0, 0.0),
    'ceiling_y': CEIL,                   # ceiling underside (number)
    'mirror_z': MIRROR_Z,                # mirror plane z (number)
    'bonk_lift': CEIL - 5.71,            # = 3.29: milo's hair top touches the ceiling (head_top() - 0.12 gap)
    'bonk_lift_head': CEIL - 5.2,        # = 3.80: bare head-cylinder top on the ceiling
    'floor_y': 0.0,
}
ROOM['yaw'] = {'mirror_stand': 180.0, 'bed_top': -60.0, 'bed_sit': -90.0}

ROOM_LIGHT = {'dir': (0.25, -1.0, -0.3), 'ambient': 0.68, 'key': 0.4,
              'color': (255, 248, 232), 'ambient_color': (240, 246, 255)}

CAMS = {
    # over Milo's right shoulder (he faces the mirror at mirror_stand): his back 3/4 on screen left, the
    # reflection's face near frame centre (~330 px tall at 1080x1920 for a standing Milo)
    'mirror_ots': {'pos': (0.3, 5.3, 3.6), 'target': (-2.5, 4.75, -9.2), 'fov': 30},
    # the other side (from above the desk): Milo's back-left 3/4 on screen right, reflection through the frame
    'mirror_side': {'pos': (-6.0, 4.9, -0.4), 'target': (-2.6, 4.3, -6.0), 'fov': 50},
    # low angle up at Milo pinned under the ceiling, from near the mirror (he faces this camera)
    'ceiling_bonk': {'pos': (0.4, 1.5, 5.5), 'target': (-1.9, 7.3, -2.8), 'fov': 60},
    # Kevin on the bed (cut-in)
    'bed_kevin': {'pos': (-0.8, 4.8, 4.8), 'target': (5.1, 2.6, 0.9), 'fov': 40},
    # wide room establishing view from the front-right corner (over the bed)
    'room_wide': {'pos': (6.0, 7.8, 5.4), 'target': (-2.0, 2.8, -3.2), 'fov': 62},
}

_CACHE = {}


def bedroom_items(cut=None):
    """Room + furniture + mirror world. Cached per cut. Do not mutate (copy with list(...))."""
    key = cut
    if key not in _CACHE:
        room = _shell(cut) + _furniture()
        full = room if cut is None else _shell(None) + _furniture()     # the reflection always shows the full room
        _CACHE[key] = room + _back_wall([]) + mirror_items(full)
    return _CACHE[key]


if __name__ == '__main__':
    print(len(bedroom_items()))
