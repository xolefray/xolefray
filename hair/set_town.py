"""set_town.py - bright, toy-like blocky suburb (original design).

CONTRACT
    items = town_items(pond=False, time='day')   # static list, cached per (pond, time). time: 'day'|'gold'|'night'
                                                  # (time only tints window glass / lamp bulbs and their 'emit')
    TOWN                                          # landmarks: world (x, y, z) stand points; TOWN['yaw'][name]
    TOWN['mailboxes']  -> list of mailbox ground positions (x, 0, z)
    TOWN['rings']      -> list of world xyz of each mailbox's anchor ring centre (tie ropes here)
    CAMS                                          # suggested camera dicts {'pos','target','fov'}
    mailbox_items(pos, yaw=0, color=...)          # a loose mailbox (same as the town's), ring at ring_point(pos, yaw)
    ring_point(pos, yaw=0) -> xyz

LAYOUT (Y up, ground y=0, 1 unit ~ 1 stud, avatar 5.2 tall)
    Main street runs along X.  Road surface y=0, z 3..11 (centre line z=7).  Raised kerbs (top y 0.22) at
    z 2.7..3.0 and 11.0..11.3.  Sidewalks (top y 0.08) z 0.5..2.7 (house side) and 11.3..13.5 (far side).
    HERO ROW (-Z side of the street, houses face +Z toward the street / usual camera):
        lots 20 wide centred x = -40, -20, 0, +20, +40; front lawns z -12..0.5 (lawn top y=0);
        house fronts at z = -12; backyards z ~ -22..-40 (back fence z=-40).
        x=-40 lavender 2-storey (lawn_a, S01/S02)    x=-20 GRANDMA mint cottage (backyard S04)
        x=  0 MILO sky-blue house, red door          x=+20 NEIGHBOUR peach house + garage (S03)
        x=+40 pink 2-storey
    FAR ROW (+Z side, houses face -Z): fronts at z=24.  Back road z -44..-52 (behind the hero backyards),
    far back road z 50..58, cross streets x +-(52..60).  A small park (no houses) lies behind Grandma's back
    fence (x -42..2, z < -44) so her low-angle hero shot has open sky behind her.
    Filler houses/trees out to x +-95, z -80..80; a 3000 x 3000 green ground slab (top y=-0.04) to the horizon.

MAILBOXES: 8 kerbside mailboxes (5 hero side at z=-0.2 facing +Z, 3 far side at z=14.2 facing -Z).
    Lots -40 (lawn_a) and +20 (neighbour) use props.prop('mailbox_anchor'); the rest are a cheaper look-alike with
    the same silhouette and ring height. TOWN['rings'][i] = props.mailbox_ring(TOWN['mailboxes'][i],
    TOWN['mailbox_yaw'][i]) - tie anchor ropes there (ring y = 1.05). TOWN['lawn_a_ring'] is the S01 one.
ITEMS: ~753 (pond=True ~778). Flat ground pieces carry 'cast': False; windows/bulbs carry 'emit' for gold/night.

STANDING: every landmark already carries the surface height (lawn/road 0.0, sidewalk 0.08, porch 0.5).
    pose = {'pos': TOWN[name], 'yaw': TOWN['yaw'][name]}  (yaw 0 faces +Z = toward the street camera)
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m

# ---------------------------------------------------------------- dimensions
ROAD_Z0, ROAD_Z1 = 3.0, 11.0
ROAD_ZC = 7.0
SW_Y = 0.08                 # sidewalk top
KERB_Y = 0.22               # kerb top
LAWN_Z0, LAWN_Z1 = -12.0, 0.5
HOUSE_FRONT = -12.0
BACK_FENCE_Z = -40.0
FAR_FRONT = 24.0
LOTS = (-40.0, -20.0, 0.0, 20.0, 40.0)
X_MIN, X_MAX = -100.0, 100.0

# ---------------------------------------------------------------- palette
GROUND = (112, 196, 84)
GRASS = {-40: (124, 208, 92), -20: (112, 200, 96), 0: (130, 214, 88), 20: (118, 204, 86), 40: (126, 210, 100)}
ROAD_C = (96, 102, 118)
SIDEWALK_C = (228, 226, 218)
KERB_C = (242, 240, 234)
DIRT = (140, 96, 66)
WHITE = (250, 250, 246)
TRUNK = (138, 94, 60)
LEAF = [(74, 178, 76), (96, 196, 84), (62, 160, 82), (120, 204, 90)]
HEDGE = (66, 156, 74)
FLOWERS = [(255, 92, 124), (255, 210, 60), (255, 255, 255), (186, 112, 240), (255, 150, 60)]
GOLD = (255, 196, 40)
GOLD_DARK = (226, 160, 24)
GOLD_LIGHT = (255, 226, 110)
RED_DOOR = (226, 38, 44)

GLASS = {'day': ((165, 214, 246), 0.0), 'gold': ((255, 214, 140), 0.45), 'night': ((255, 206, 120), 0.9)}
BULB = {'day': ((255, 250, 226), 0.15), 'gold': ((255, 232, 160), 0.8), 'night': ((255, 236, 170), 1.0)}

_TIME = 'day'       # set while building (only window glass / bulbs read it)


# ---------------------------------------------------------------- item helpers
def _box(out, M, size, pos, color, rot=(0, 0, 0), bevel=True, **kw):
    it = {'kind': 'box', 'size': tuple(float(s) for s in size), 'm': M @ mat_trs(pos, rot),
          'color': tuple(color), 'bevel': bevel}
    it.update(kw)
    out.append(it)
    return it


def _cyl(out, M, r, h, pos, color, rot=(0, 0, 0), seg=16, **kw):
    it = {'kind': 'cyl', 'radius': r, 'height': h, 'segments': seg, 'm': M @ mat_trs(pos, rot), 'color': tuple(color)}
    it.update(kw)
    out.append(it)
    return it


def _sph(out, M, r, pos, color, **kw):
    it = {'kind': 'sphere', 'radius': r, 'm': M @ trans(*pos), 'color': tuple(color)}
    it.update(kw)
    out.append(it)
    return it


I4 = np.eye(4)


def _shade(c, k):
    return tuple(int(max(0, min(255, v * k))) for v in c)


# ---------------------------------------------------------------- textures (no text anywhere)
_TEX = {}
_CLEAR = Image.new('RGBA', (2, 2), (0, 0, 0, 0))
_FACES = ('front', 'back', 'left', 'right', 'top', 'bottom')


def _all_faces(tex):
    """Give every face an image (transparent where unused). Workaround: the instanced engine path would otherwise
    draw an untextured face-0 call as a whole box on top of the textured faces."""
    return {f: tex.get(f, _CLEAR) for f in _FACES}


def _tex_road(along=40.0, width=8.0):
    key = ('road', along, width)
    if key not in _TEX:
        W, H = int(min(4096, max(1024, along * 28))), 256
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        ppu_x, ppu_y = W / along, H / width
        # centre dashes: 4 on / 4 off, 0.35 wide
        y0, y1 = H / 2 - 0.18 * ppu_y, H / 2 + 0.18 * ppu_y
        x = 1.0
        while x < along:
            d.rectangle([x * ppu_x, y0, (x + 4.0) * ppu_x, y1], fill=(255, 214, 60, 255))
            x += 8.0
        # white edge lines 0.6 in from each kerb
        for e in (0.6, width - 0.6):
            yy = e * ppu_y
            d.rectangle([0, yy - 0.1 * ppu_y, W, yy + 0.1 * ppu_y], fill=(250, 250, 250, 210))
        # faint asphalt speckle
        rng = np.random.default_rng(3)
        for _ in range(int(W * 0.7)):
            px, py = rng.integers(0, W), rng.integers(0, H)
            v = int(rng.choice([0, 255]))
            d.point((int(px), int(py)), fill=(v, v, v, 26))
        _TEX[key] = im
    return _TEX[key]


def _tex_sidewalk(along=40.0, width=2.2, tile=2.2):
    key = ('sw', along, width, tile)
    if key not in _TEX:
        W, H = int(min(4096, max(1024, along * 30))), 64
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        n = int(round(along / tile))
        for i in range(n + 1):
            x = i * W / n
            d.rectangle([x - 2, 0, x + 2, H], fill=(160, 158, 150, 110))
        d.rectangle([0, 0, W, 3], fill=(170, 168, 160, 110))
        d.rectangle([0, H - 4, W, H], fill=(170, 168, 160, 110))
        _TEX[key] = im
    return _TEX[key]


def _tex_lawn():
    key = ('lawn',)
    if key not in _TEX:
        W, H = 256, 64
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for i in range(0, 8, 2):
            d.rectangle([i * W / 8, 0, (i + 1) * W / 8, H], fill=(255, 255, 210, 26))
        _TEX[key] = im
    return _TEX[key]


def _tex_garage():
    key = ('garage',)
    if key not in _TEX:
        W, H = 256, 256
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for i in range(1, 6):
            y = i * H / 6
            d.rectangle([0, y - 3, W, y + 3], fill=(0, 0, 0, 40))
        for i in range(6):
            y0 = i * H / 6 + 14
            for k in range(4):
                x0 = 14 + k * (W - 28) / 4
                d.rectangle([x0 + 6, y0, x0 + (W - 28) / 4 - 6, y0 + H / 6 - 28], outline=(0, 0, 0, 28), width=3)
        _TEX[key] = im
    return _TEX[key]


def _tex_glass():
    key = ('glass',)
    if key not in _TEX:
        W = 128
        im = Image.new('RGBA', (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.polygon([(18, W), (44, W), (W, 30), (W, 8)], fill=(255, 255, 255, 70))      # shine streak
        d.polygon([(54, W), (62, W), (W, 64), (W, 56)], fill=(255, 255, 255, 50))
        d.rectangle([W / 2 - 5, 0, W / 2 + 5, W], fill=(250, 250, 246, 255))         # mullions
        d.rectangle([0, W / 2 - 5, W, W / 2 + 5], fill=(250, 250, 246, 255))
        _TEX[key] = im
    return _TEX[key]


def _textured_box(out, size, pos, color, img, key, rot=(0, 0, 0), faces=('top',), **kw):
    it = {'kind': 'box', 'size': tuple(size), 'pos': tuple(pos), 'rot': tuple(rot), 'color': tuple(color),
          'bevel': False, 'tex': _all_faces({f: img for f in faces}), 'tex_key': key}
    it.update(kw)
    out.append(it)
    return it


# ---------------------------------------------------------------- building blocks
def _gable_roof(out, Mr, L, S, k, roof_c, wall_c, oh=0.9, oh_end=0.7, thick=0.55, ridge=True):
    """Gable roof in a frame Mr whose origin is the centre of the wall top, ridge along local X.
    L = length along the ridge, S = span (wall to wall across the slopes), k = rise / half-span."""
    h = S / 2 * k
    p = math.atan(k)
    pd = math.degrees(p)
    # attic prism (diamond prism squashed by k; lower half hides inside the walls)
    s = S / math.sqrt(2)
    out.append({'kind': 'box', 'size': (L, s, s), 'color': tuple(wall_c), 'bevel': False,
                'm': Mr @ scale_m(1, k, 1) @ rot_x(45)})
    sl = (S / 2) / math.cos(p)
    length = sl + oh + thick
    for sd in (1, -1):
        mid = np.array([0, h / 2, sd * S / 4])
        dvec = np.array([0, -math.sin(p), sd * math.cos(p)])
        nvec = np.array([0, math.cos(p), sd * math.sin(p)])
        c = mid + dvec * (oh / 2) - dvec * (thick / 2) + nvec * (thick / 2)
        out.append({'kind': 'box', 'size': (L + 2 * oh_end, thick, length), 'color': tuple(roof_c), 'bevel': True,
                    'm': Mr @ mat_trs(tuple(c), (0, sd * pd, 0))})
    if ridge:
        out.append({'kind': 'box', 'size': (L + 2 * oh_end + 0.1, thick * 1.1, thick * 1.6),
                'color': _shade(roof_c, 0.8), 'bevel': True, 'm': Mr @ trans(0, h + thick * 0.75, 0)})
    return h


def _window(out, M, x, y, w, h, frame_c=WHITE, mull=True, sill=True, shutters=None):
    glass_c, emit = GLASS[_TIME]
    _box(out, M, (w + 0.5, h + 0.5, 0.2), (x, y, 0.05), frame_c, bevel=True)
    g = _box(out, M, (w, h, 0.2), (x, y, 0.1), glass_c, bevel=False, cast=False)
    if mull:
        g['tex'] = _all_faces({'front': _tex_glass()})
        g['tex_key'] = 'glass_x'
    if emit:
        g['emit'] = emit
    if sill:
        _box(out, M, (w + 0.9, 0.25, 0.5), (x, y - h / 2 - 0.35, 0.25), frame_c)
    if shutters:
        for sd in (-1, 1):
            _box(out, M, (0.7, h + 0.3, 0.16), (x + sd * (w / 2 + 0.75), y, 0.1), shutters)


def _door(out, M, x, base_y, door_c, w=2.3, h=5.8, frame_c=WHITE, awning=None):
    _box(out, M, (w + 0.6, h + 0.4, 0.2), (x, base_y + (h + 0.4) / 2, 0.05), frame_c)
    _box(out, M, (w, h, 0.2), (x, base_y + h / 2, 0.12), door_c)
    _box(out, M, (w - 0.8, 1.2, 0.08), (x, base_y + h * 0.72, 0.25), _shade(door_c, 1.15), bevel=False)  # panel
    _sph(out, M, 0.17, (x + w / 2 - 0.4, base_y + h * 0.45, 0.32), (250, 200, 70))
    if awning is not None:
        _box(out, M, (w + 1.8, 0.3, 2.0), (x, base_y + h + 0.75, 1.0), awning)


def _porch(out, M, x, width=5.0, depth=2.2, ph=0.5, color=(236, 230, 222)):
    _box(out, M, (width, ph, depth), (x, ph / 2, depth / 2), color, cast=False)
    _box(out, M, (width - 1.0, ph / 2, 0.9), (x, ph / 4, depth + 0.45), _shade(color, 0.95), cast=False)


def _chimney(out, M, x, z, y0, y1, color=(196, 106, 86)):
    _box(out, M, (1.5, y1 - y0, 1.5), (x, (y0 + y1) / 2, z), color)
    _box(out, M, (1.9, 0.4, 1.9), (x, y1 + 0.2, z), _shade(color, 0.75))


def house(out, cx, front_z, facing, spec):
    """Detailed house. spec keys: W, D, wall_h, wall, roof, door, door_x, ridge ('x'|'z'), k, windows
    [(x, y, w, h)], shutters, chimney (x), trim, awning(bool), detail(bool), flowerbed(bool)."""
    M = trans(cx, 0, front_z) @ rot_y(0 if facing > 0 else 180)
    W, D, wh = spec['W'], spec['D'], spec['wall_h']
    wall, roof = spec['wall'], spec['roof']
    trim = spec.get('trim', WHITE)
    detail = spec.get('detail', True)
    _box(out, M, (W, wh, D), (0, wh / 2, -D / 2), wall, bevel=False)
    _box(out, M, (W + 0.3, 0.7, D + 0.3), (0, 0.35, -D / 2), _shade(wall, 0.78), bevel=False)      # foundation band
    if detail:
        _box(out, M, (W + 0.25, 0.35, D + 0.25), (0, wh - 0.18, -D / 2), trim, bevel=False)       # eave trim band
    if spec.get('ridge', 'x') == 'x':
        Mr = M @ trans(0, wh, -D / 2)
        h = _gable_roof(out, Mr, W, D, spec['k'], roof, wall)
    else:
        Mr = M @ trans(0, wh, -D / 2) @ rot_y(90)
        h = _gable_roof(out, Mr, D, W, spec['k'], roof, wall)
    if spec.get('chimney') is not None:
        _chimney(out, M, spec['chimney'], -D * 0.62, wh - 1.0, wh + h + 1.0, spec.get('chim_c', (196, 106, 86)))
    dx = spec['door_x']
    ph = 0.5
    _porch(out, M, dx, ph=ph) if detail else None
    _door(out, M, dx, ph if detail else 0.3, spec['door'], frame_c=trim,
          awning=(roof if spec.get('awning') else None))
    for (x, y, w, h_) in spec['windows']:
        _window(out, M, x, y, w, h_, trim, mull=detail, sill=detail, shutters=spec.get('shutters'))
    if spec.get('flowerbed') and detail:
        # bed along the front wall on the side away from the door
        side = -1 if dx > 0 else 1
        a, b = (side * W / 2 - side * 0.4), (dx + side * 3.0)
        x0, x1 = min(a, b), max(a, b)
        _flowerbed(out, M, (x0 + x1) / 2, 0.9, x1 - x0, seed=int(cx * 7 + 3))
    return M, h


def _flowerbed(out, M, x, z, length, seed=0, depth=1.3):
    _box(out, M, (length, 0.35, depth), (x, 0.17, z), DIRT, cast=False)
    n = max(2, int(length / 1.6))
    rng = np.random.default_rng(abs(int(seed)) + 11)
    for i in range(n):
        fx = x - length / 2 + (i + 0.5) * length / n
        col = FLOWERS[int(rng.integers(0, len(FLOWERS)))]
        _sph(out, M, 0.38, (fx, 0.6, z + float(rng.uniform(-0.25, 0.25))), col)


def simple_house(out, cx, front_z, facing, W, D, wall_h, wall, roof, k=0.8, ridge='x', door=(120, 90, 200), windows=True):
    """Cheap filler house: walls, roof (4 items), door, optional 2 windows."""
    M = trans(cx, 0, front_z) @ rot_y(0 if facing > 0 else 180)
    _box(out, M, (W, wall_h, D), (0, wall_h / 2, -D / 2), wall, bevel=False)
    if ridge == 'x':
        _gable_roof(out, M @ trans(0, wall_h, -D / 2), W, D, k, roof, wall, ridge=windows)
    else:
        _gable_roof(out, M @ trans(0, wall_h, -D / 2) @ rot_y(90), D, W, k, roof, wall, ridge=windows)
    _box(out, M, (2.2, 5.4, 0.3), (-W * 0.2, 2.7, 0.05), door, bevel=False)
    if windows:
        glass_c, emit = GLASS[_TIME]
        g = _box(out, M, (W * 0.38, 2.6, 0.3), (W * 0.2, wall_h * 0.55, 0.05), glass_c, bevel=False, cast=False)
        if emit:
            g['emit'] = emit


def tree(out, x, z, s=1.0, v=0, cheap=False):
    M = I4
    _cyl(out, M, 0.42 * s, 4.4 * s, (x, 2.2 * s, z), TRUNK, seg=10)
    c0 = LEAF[v % len(LEAF)]
    c1 = LEAF[(v + 1) % len(LEAF)]
    _sph(out, M, 2.7 * s, (x, 5.9 * s, z), c0)
    if not cheap:
        _sph(out, M, 1.9 * s, (x + 1.6 * s, 5.0 * s, z + 0.5 * s), c1)
        _sph(out, M, 2.0 * s, (x - 1.4 * s, 5.4 * s, z - 0.6 * s), _shade(c0, 0.92))


def hedge(out, x0, z0, x1, z1, h=2.2, w=1.3):
    L = math.hypot(x1 - x0, z1 - z0)
    yaw = math.degrees(math.atan2(x1 - x0, z1 - z0))
    _box(out, I4, (w, h, L), ((x0 + x1) / 2, h / 2, (z0 + z1) / 2), HEDGE, rot=(yaw, 0, 0))


def picket_fence(out, x0, z0, x1, z1, h=2.7, spacing=0.8, pointy=False, color=WHITE):
    """Picket fence from (x0,z0) to (x1,z1). Pickets 0.42 wide; two rails on the back side."""
    L = math.hypot(x1 - x0, z1 - z0)
    yaw = math.degrees(math.atan2(x1 - x0, z1 - z0))   # local +Z runs along the fence
    M = trans(x0, 0, z0) @ rot_y(yaw)
    for ry in (h * 0.3, h * 0.72):
        _box(out, M, (0.14, 0.3, L), (-0.14, ry, L / 2), _shade(color, 0.93), bevel=False)
    n = int(L / spacing)
    for i in range(n + 1):
        z = i * L / max(n, 1)
        _box(out, M, (0.14, h, 0.42), (0.0, h / 2, z), color)
        if pointy:
            _box(out, M, (0.14, 0.3, 0.3), (0.0, h, z), color, rot=(0, 45, 0), bevel=False)


def board_fence(out, x0, z0, x1, z1, h=2.4, color=WHITE):
    """Cheap solid white fence panel (backyard dividers / distance)."""
    L = math.hypot(x1 - x0, z1 - z0)
    yaw = math.degrees(math.atan2(x1 - x0, z1 - z0))
    _box(out, I4, (0.25, h, L), ((x0 + x1) / 2, h / 2, (z0 + z1) / 2), color, rot=(yaw, 0, 0))


# ---------------------------------------------------------------- mailboxes
# Hero mailboxes (lots -40, 0, +20: the ones ropes are tied to) are props.prop('mailbox_anchor') when props.py is
# importable; the others use a cheap look-alike (same silhouette, same ring height) to stay inside the item budget.
MAILBOX_DX = {-40: 6.8, -20: 6.8, 0: -6.2, 20: -7.4, 40: 6.8}   # mailbox x offset from the lot centre
RING_LOCAL = (0.0, 1.05, 0.34)       # == props.RING: ring centre relative to the mailbox base, yaw 0 (faces +Z)
MAILBOX_COLS = [(60, 120, 226), (230, 62, 66), (56, 170, 120), (250, 190, 40), (150, 90, 210), (240, 120, 170),
                (60, 120, 226), (250, 140, 50)]


def ring_point(pos, yaw=0.0):
    try:
        import props
        return tuple(float(v) for v in props.mailbox_ring(pos, yaw))
    except Exception:
        p = mat_trs(pos, (yaw, 0, 0)) @ np.array([*RING_LOCAL, 1.0])
        return (float(p[0]), float(p[1]), float(p[2]))


def mailbox_items(pos, yaw=0.0, color=(60, 120, 226), cheap=False, ring=True):
    """Kerbside mailbox, base = pos (ground), faces +Z at yaw 0, top ~3.9; anchor ring at ring_point(pos, yaw).
    Uses props.prop('mailbox_anchor') unless cheap=True or props is unavailable."""
    if not cheap:
        try:
            import props
            items = props.prop('mailbox_anchor', pos=pos, rot=(yaw, 0, 0), color=color)
            if items:
                return items
        except Exception:
            pass
    out = []
    M = mat_trs(pos, (yaw, 0, 0))
    _box(out, M, (0.36, 3.0, 0.36), (0, 1.5, 0), (236, 236, 230))                        # post
    _box(out, M, (0.9, 0.12, 1.0), (0, 3.0, 0.1), (196, 196, 190), bevel=False)           # shelf
    _box(out, M, (0.8, 0.45, 1.4), (0, 3.28, 0.1), color)                                  # body
    _cyl(out, M, 0.4, 1.4, (0, 3.5, 0.1), color, rot=(0, 90, 0), seg=16)                  # rounded top
    _box(out, M, (0.05, 0.6, 0.08), (0.43, 3.55, -0.2), (220, 40, 40), bevel=False)        # flag arm
    _box(out, M, (0.05, 0.22, 0.32), (0.43, 3.75, -0.05), (240, 50, 50), bevel=False)      # flag
    rx, ry, rz = RING_LOCAL
    r = 0.22
    for i in range(6 if ring else 0):
        a = 2 * math.pi * i / 6
        _box(out, M, (0.26, 0.07, 0.07), (rx + r * math.cos(a), ry + r * math.sin(a), rz),
             (128, 134, 146), rot=(0, 0, math.degrees(a) + 90), bevel=False)
    return out


def _mailbox(out, pos, yaw, color, cheap, ring=True):
    out.extend(mailbox_items(pos, yaw, color, cheap=cheap, ring=ring))
    return ring_point(pos, yaw)


# ---------------------------------------------------------------- street furniture
def lamp_post(out, x, z, facing=1):
    bulb_c, emit = BULB[_TIME]
    _cyl(out, I4, 0.42, 0.5, (x, 0.25 + SW_Y, z), (60, 66, 80), seg=12)
    _cyl(out, I4, 0.16, 8.6, (x, 4.4, z), (60, 66, 80), seg=10)
    _box(out, I4, (1.0, 0.3, 1.0), (x, 9.0, z), (60, 66, 80))
    b = _sph(out, I4, 0.55, (x, 8.55, z), bulb_c, cast=False)
    if emit:
        b['emit'] = emit


def hydrant(out, x, z):
    c = (232, 52, 46)
    _cyl(out, I4, 0.42, 1.5, (x, 0.75 + SW_Y, z), c, seg=14)
    _sph(out, I4, 0.42, (x, 1.55 + SW_Y, z), c)
    _cyl(out, I4, 0.18, 1.3, (x, 1.0 + SW_Y, z), (250, 220, 60), rot=(0, 0, 90), seg=10)
    _cyl(out, I4, 0.55, 0.18, (x, 0.12 + SW_Y, z), _shade(c, 0.8), seg=14)


# ---------------------------------------------------------------- hero house specs
HOUSES = {
    -40: dict(W=15, D=10, wall_h=13.0, wall=(208, 188, 242), roof=(40, 166, 172), door=(70, 120, 210),
              door_x=3.6, ridge='x', k=0.75, chimney=-4.5, awning=True, flowerbed=True,
              windows=[(-3.8, 3.6, 2.8, 2.8), (-3.8, 9.4, 2.8, 2.6), (3.6, 9.4, 2.8, 2.6)]),
    -20: dict(W=14, D=10, wall_h=8.6, wall=(184, 232, 198), roof=(236, 176, 52), door=(250, 120, 160),
              door_x=-3.0, ridge='z', k=0.85, chimney=4.0, chim_c=(200, 120, 96), flowerbed=True,
              windows=[(3.2, 4.0, 3.4, 2.8)], shutters=(90, 170, 120)),
    0: dict(W=16, D=11, wall_h=13.6, wall=(160, 208, 250), roof=(220, 100, 66), door=RED_DOOR,
            door_x=-3.0, ridge='x', k=0.8, chimney=5.0, awning=True, flowerbed=True,
            windows=[(3.6, 3.7, 3.4, 2.8), (-3.4, 9.6, 2.8, 2.6), (3.6, 9.6, 2.8, 2.6)], shutters=(250, 250, 250)),
    20: dict(W=11, D=10, wall_h=12.4, wall=(255, 198, 152), roof=(40, 160, 172), door=(90, 70, 180),
             door_x=-2.2, ridge='z', k=0.95, chimney=None, flowerbed=False,
             windows=[(2.6, 3.8, 2.4, 2.6), (0.0, 9.0, 3.0, 2.6)]),
    40: dict(W=15, D=10, wall_h=12.6, wall=(250, 186, 206), roof=(96, 116, 200), door=(40, 170, 160),
             door_x=0.0, ridge='x', k=0.7, chimney=-5.0, awning=True, flowerbed=True,
             windows=[(-4.4, 3.7, 2.6, 2.6), (4.4, 3.7, 2.6, 2.6), (-4.4, 9.2, 2.6, 2.4), (4.4, 9.2, 2.6, 2.4)]),
}

FAR_HOUSES = [  # (cx, W, D, wall_h, wall, roof, ridge, k)
    (-50, 14, 10, 12, (255, 236, 176), (220, 100, 66), 'x', 0.8),
    (-30, 13, 10, 9, (196, 226, 250), (236, 176, 52), 'z', 0.9),
    (-10, 15, 10, 12.5, (255, 210, 220), (40, 166, 172), 'x', 0.75),
    (10, 13, 10, 9.5, (214, 240, 190), (220, 100, 66), 'z', 0.9),
    (30, 15, 10, 12, (230, 210, 250), (236, 176, 52), 'x', 0.8),
    (50, 13, 10, 10, (255, 222, 190), (96, 116, 200), 'z', 0.9),
]

WALLS_FILL = [(255, 236, 190), (200, 226, 250), (250, 200, 214), (210, 240, 196), (232, 214, 250), (255, 214, 170)]
ROOFS_FILL = [(220, 100, 66), (40, 160, 172), (236, 176, 52), (96, 116, 200), (200, 84, 84)]


# ---------------------------------------------------------------- pond (S17)
POND_C = (3.6, 0.0, -5.6)


def _kidney(t):
    """Kidney outline, t in [0, 2pi): returns (x, z) offsets (about 3.6 x 2.5 half-extents)."""
    a, b = 3.0, 2.05
    x = a * math.cos(t)
    z = b * math.sin(t)
    # dent on the +Z (camera) side, centre
    dent = 0.7 * math.exp(-((t - math.pi / 2) / 0.55) ** 2)
    z -= dent
    return x, z


def pond_items():
    out = []
    px, _, pz = POND_C
    # gold bed (slightly sunk look) and the bright gold "water"
    for (ox, oz, rx, rz) in [(-1.3, 0.05, 1.75, 1.7), (1.3, 0.05, 1.75, 1.7), (0.0, -0.6, 1.8, 1.2)]:
        out.append({'kind': 'cyl', 'radius': 0.5, 'height': 1.0, 'segments': 24, 'color': (255, 224, 96),
                    'emit': 0.8, 'cast': False,
                    'm': trans(px + ox, 0.24, pz + oz) @ scale_m(2 * rx, 0.12, 2 * rz)})
    # chunky gold rim blocks
    n = 18
    rng = np.random.default_rng(7)
    for i in range(n):
        t0 = 2 * math.pi * i / n
        x, z = _kidney(t0)
        x2, z2 = _kidney(t0 + 0.01)
        yaw = math.degrees(math.atan2(x2 - x, z2 - z))
        col = [GOLD, GOLD_DARK][i % 2]
        hgt = 0.6 + 0.08 * float(rng.uniform())
        out.append({'kind': 'box', 'size': (0.9, hgt, 1.2), 'color': col, 'bevel': True, 'emit': 0.12,
                    'm': trans(px + x * 1.04, hgt / 2, pz + z * 1.04) @ rot_y(yaw)})
    # a few nuggets on the rim
    for (t, s) in [(0.3, 0.5), (2.6, 0.42), (3.9, 0.55), (5.3, 0.38)]:
        x, z = _kidney(t)
        out.append({'kind': 'box', 'size': (s, s * 0.8, s * 0.9), 'color': GOLD_LIGHT, 'bevel': True, 'emit': 0.3,
                    'm': trans(px + x * 1.15, 0.8, pz + z * 1.15) @ mat_trs((0, 0, 0), (t * 40, 20, 15))})
    return out


# ---------------------------------------------------------------- sections
def _ground_and_streets(out):
    out.append({'kind': 'box', 'size': (3000, 0.1, 3000), 'pos': (0, -0.09, 0), 'color': GROUND, 'bevel': False,
                'cast': False})
    road_img = _tex_road()
    sw_img = _tex_sidewalk()
    # main street along X (x -120..120): one long textured slab each for road, sidewalks, kerbs
    L = 240.0
    _textured_box(out, (L, 0.2, 8), (0, -0.1, ROAD_ZC), ROAD_C, _tex_road(along=L), ('road', L, 8.0), cast=False)
    for z0, z1 in ((0.5, 2.7), (11.3, 13.5)):
        _textured_box(out, (L, 0.16, z1 - z0), (0, SW_Y - 0.08, (z0 + z1) / 2), SIDEWALK_C, _tex_sidewalk(along=L),
                      ('sw', L, 2.2, 2.2), cast=False)
    for zc in (2.85, 11.15):
        _box(out, I4, (L, 0.32, 0.3), (0, KERB_Y - 0.16, zc), KERB_C, bevel=False, cast=False)
    # back road (behind the hero backyards) and the far back road
    for zc in (-48.0, 54.0):
        _textured_box(out, (L, 0.2, 8), (0, -0.1, zc), ROAD_C, _tex_road(along=L), ('road', L, 8.0), cast=False)
    # cross streets along Z at x = +-56 (segments end at the X roads to avoid overlap)
    for xc in (-56.0, 56.0):
        for (z0, z1) in ((-120.0, -52.0), (-44.0, 3.0), (11.0, 50.0), (58.0, 120.0)):
            L = z1 - z0
            _textured_box(out, (L, 0.2, 8), (xc, -0.1, (z0 + z1) / 2), ROAD_C, _tex_road(along=L), ('road', L, 8.0),
                          rot=(90, 0, 0), cast=False)


def _hero_row(out, time):
    lawn_img = _tex_lawn()
    for cx in LOTS:
        g = GRASS[int(cx)]
        # front lawn and backyard lawn
        _textured_box(out, (20, 0.1, LAWN_Z1 + 22.0), (cx, -0.05, (LAWN_Z1 - 22.0) / 2), g,
                      lawn_img, ('lawn',), cast=False)
        _textured_box(out, (20, 0.1, 18.0), (cx, -0.05, -31.0), _shade(g, 0.97), lawn_img, ('lawn',),
                      cast=False)
        spec = HOUSES[int(cx)]
        house(out, cx + (-3.5 if cx == 20 else 0.0), HOUSE_FRONT, 1, spec)
        # front path from the porch step to the sidewalk
        dxw = cx + spec['door_x'] + (-3.5 if cx == 20 else 0.0)
        _box(out, I4, (2.2, 0.06, LAWN_Z1 - (HOUSE_FRONT + 3.1)), (dxw, 0.03, (LAWN_Z1 + HOUSE_FRONT + 3.1) / 2),
             (224, 214, 196), bevel=False, cast=False)
    # neighbour garage + driveway (lot +20)
    gx = 25.0
    Mg = trans(gx, 0, HOUSE_FRONT)
    _box(out, Mg, (7.4, 7.2, 9.0), (0, 3.6, -4.5), (255, 198, 152), bevel=False)
    _gable_roof(out, Mg @ trans(0, 7.2, -4.5) @ rot_y(90), 9.0, 7.4, 0.5, (40, 160, 172), (255, 198, 152))
    _box(out, Mg, (6.2, 5.4, 0.2), (0, 2.7, 0.04), WHITE, tex=_all_faces({'front': _tex_garage()}), tex_key='garage_door',
         bevel=False)
    _box(out, I4, (6.0, 0.06, 12.5), (gx, 0.035, (HOUSE_FRONT + LAWN_Z1) / 2), (206, 204, 198), bevel=False, cast=False)
    # front yard boundaries
    picket_fence(out, -10.0, -0.3, -10.0, -11.6, pointy=True)        # Milo | Grandma
    hedge(out, 10.0, -0.6, 10.0, -11.5)                               # Milo | neighbour
    hedge(out, -30.0, -0.6, -30.0, -11.5)                             # Grandma | lot -40
    hedge(out, 30.0, -0.6, 30.0, -11.5)                               # neighbour | lot +40
    hedge(out, -50.0, -0.6, -50.0, -11.5)
    hedge(out, 50.0, -0.6, 50.0, -11.5)
    # backyard dividers + back fence (board fences; Grandma's yard gets pickets below)
    for x in (-50.0, 10.0, 30.0, 50.0):
        board_fence(out, x, -22.5, x, BACK_FENCE_Z)
    board_fence(out, -50.0, BACK_FENCE_Z, -30.0, BACK_FENCE_Z)
    board_fence(out, -10.0, BACK_FENCE_Z, 50.0, BACK_FENCE_Z)
    # Milo's backyard trampoline, neighbour's pool, lot +40 shed, lot -40 veg beds
    _cyl(out, I4, 3.0, 0.3, (3.0, 1.6, -30.0), (40, 50, 70), seg=24)
    _cyl(out, I4, 3.25, 0.2, (3.0, 1.55, -30.0), (60, 140, 230), seg=24)
    for a in range(0, 360, 90):
        _cyl(out, I4, 0.12, 1.5, (3.0 + 3.0 * math.cos(math.radians(a + 45)), 0.75,
                                  -30.0 + 3.0 * math.sin(math.radians(a + 45))), (60, 64, 76), seg=6)
    _box(out, I4, (9.0, 0.5, 6.0), (20.0, 0.2, -31.0), WHITE, bevel=True, cast=False)
    _box(out, I4, (8.0, 0.1, 5.0), (20.0, 0.42, -31.0), (80, 196, 250), bevel=False, cast=False, emit=0.1)
    _box(out, I4, (5.0, 4.0, 4.0), (44.0, 2.0, -34.0), (200, 90, 80))
    _gable_roof(out, trans(44.0, 4.0, -34.0), 5.0, 4.0, 0.6, (250, 250, 246), (200, 90, 80), oh=0.4, oh_end=0.3,
                thick=0.3)
    for i in range(3):
        _box(out, I4, (6.0, 0.5, 1.6), (-40.0, 0.25, -27.0 - i * 3.0), DIRT, cast=False)
        for k in range(3):
            _sph(out, I4, 0.55, (-42.0 + k * 2.0, 0.75, -27.0 - i * 3.0), (70, 170, 70) if i != 1 else (255, 120, 60))


def _grandma_backyard(out):
    """Fenced backyard behind Grandma's cottage (lot x -30..-10, z -22..-40)."""
    picket_fence(out, -30.0, -22.5, -30.0, BACK_FENCE_Z, spacing=1.15)
    picket_fence(out, -10.0, -22.5, -10.0, BACK_FENCE_Z, spacing=1.15)
    picket_fence(out, -30.0, BACK_FENCE_Z, -10.0, BACK_FENCE_Z, spacing=0.95, pointy=True)
    # flower borders along the back fence and both sides
    M = I4
    _flowerbed(out, M, -20.0, BACK_FENCE_Z + 1.1, 18.0, seed=41, depth=1.6)
    _flowerbed(out, trans(-28.9, 0, -31.0) @ rot_y(90), 0.0, 0.0, 14.0, seed=42, depth=1.4)
    _flowerbed(out, trans(-11.1, 0, -31.0) @ rot_y(90), 0.0, 0.0, 14.0, seed=43, depth=1.4)
    # stepping-stone path from the back door
    for i, z in enumerate((-23.6, -25.4, -27.2)):
        _cyl(out, I4, 0.75, 0.08, (-21.6 + 0.3 * (i % 2), 0.04, z), (214, 210, 200), seg=14, cast=False)
    # round paver where the metal bucket goes
    _cyl(out, I4, 1.0, 0.08, (GRANDMA_BUCKET[0], 0.04, GRANDMA_BUCKET[2]), (206, 202, 194), seg=18, cast=False)
    # garden ornament: little bearded garden fellow with a stacked red hat (original)
    gx, gz = -25.6, -34.2
    _box(out, M, (1.0, 1.2, 0.85), (gx, 0.6, gz), (60, 110, 210))
    _box(out, M, (1.1, 0.22, 0.95), (gx, 0.9, gz), (110, 70, 40))                       # belt
    _sph(out, M, 0.46, (gx, 1.55, gz + 0.05), (250, 214, 180))
    _box(out, M, (0.78, 0.62, 0.3), (gx, 1.28, gz + 0.38), WHITE)                      # beard
    _box(out, M, (0.98, 0.3, 0.98), (gx, 1.95, gz), (230, 50, 50))
    _box(out, M, (0.66, 0.34, 0.66), (gx, 2.25, gz), (230, 50, 50))
    _box(out, M, (0.36, 0.36, 0.36), (gx, 2.58, gz), (230, 50, 50))
    _sph(out, M, 0.12, (gx, 1.55, gz + 0.5), (240, 140, 130))                          # nose
    # bird bath
    _cyl(out, M, 0.35, 2.2, (-14.6, 1.1, -34.0), (226, 222, 214), seg=12)
    _cyl(out, M, 1.15, 0.35, (-14.6, 2.3, -34.0), (226, 222, 214), seg=18)
    _cyl(out, M, 0.95, 0.06, (-14.6, 2.46, -34.0), (110, 190, 250), seg=18, cast=False)
    # apple tree in the corner
    tree(out, -13.0, -25.4, s=0.95, v=1)
    for (ax, ay, az) in [(-12.0, 5.3, -23.9), (-14.2, 5.0, -24.2), (-12.6, 6.9, -24.5)]:
        _sph(out, M, 0.3, (ax, ay, az), (236, 52, 56))


def _street_furniture(out):
    rings = []
    boxes = []
    cols = iter(MAILBOX_COLS)
    for cx in LOTS:
        mx = cx + MAILBOX_DX[int(cx)]
        pos = (mx, 0.0, -0.2)
        rings.append(_mailbox(out, pos, 0.0, next(cols), cheap=cx not in (-40, 20)))
        boxes.append(pos)
    for fx in (-30.0, 10.0, 30.0):
        pos = (fx + 6.0, 0.0, 14.2)
        rings.append(_mailbox(out, pos, 180.0, next(cols), cheap=True))
        boxes.append(pos)
    for x in (-49.0, -10.8, 31.0):
        lamp_post(out, x, 2.25)
    for x in (-20.0, 20.0, 49.0):
        lamp_post(out, x, 11.95)
    hydrant(out, 11.6, 2.0)
    return boxes, rings


def _far_row(out):
    lawn_img = _tex_lawn()
    for i, (cx, W, D, wh, wall, roof, ridge, k) in enumerate(FAR_HOUSES):
        g = _shade(GRASS[LOTS[i % 5]], 0.98 + 0.03 * (i % 2))
        _textured_box(out, (20, 0.1, 36.5), (cx, -0.05, 13.5 + 18.25), g, lawn_img, ('lawn',), cast=False)
        simple_house(out, cx, FAR_FRONT, -1, W, D, wh, wall, roof, k=k, ridge=ridge,
                     door=[(226, 70, 70), (70, 120, 210), (60, 170, 120)][i % 3])
        hedge(out, cx + 10.0, 14.4, cx + 10.0, 23.2, h=1.8)
        board_fence(out, cx + 10.0, 34.6, cx + 10.0, 49.5)


def _filler(out):
    """Simple far houses + trees so the town reads from above out to ~190 x 160."""
    rng = np.random.default_rng(5)
    k = 0
    rows = [  # (front_z, facing, xs)
        (-58.0, 1, [-80, 15, 35, 80]),            # across the back road (park at x -42..2 left open)
        (-20.0, 1, [-80, 80]),                     # beyond the cross streets, hero side
        (24.0, -1, [-80, 80]),                     # beyond the cross streets, far side
        (64.0, -1, [-80, -40, -15, 10, 35, 80]),  # across the far back road
    ]
    for (fz, facing, xs) in rows:
        for x in xs:
            wall = WALLS_FILL[k % len(WALLS_FILL)]
            roof = ROOFS_FILL[(k * 2 + 1) % len(ROOFS_FILL)]
            simple_house(out, float(x), fz, facing, 13 + (k % 3), 10, 9 + 3 * (k % 2), wall, roof,
                         k=0.7 + 0.1 * (k % 3), ridge='x' if k % 2 else 'z', windows=False)
            k += 1
    # park behind Grandma: a few trees, a path, a pond
    for (x, z, s) in [(-34, -62, 1.2), (-8, -66, 1.1), (-24, -74, 1.3), (-2, -58, 0.9), (-40, -70, 1.0)]:
        tree(out, x, z, s=s, v=int(rng.integers(0, 4)))
    _cyl(out, I4, 5.0, 0.1, (-20, 0.02, -62), (90, 190, 245), seg=28, cast=False)
    # far scattered trees to the horizon
    for i in range(10):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(95, 170)
        tree(out, float(r * math.cos(a)), float(r * math.sin(a)), s=float(rng.uniform(1.0, 1.6)), v=i, cheap=True)


def _yard_trees(out):
    # front yards and kerb strips
    specs = [(-45.5, -4.5, 1.0, 0), (-25.5, -3.6, 0.9, 1), (8.2, -8.6, 0.85, 2), (13.2, -10.0, 0.8, 3),
             (45.0, -3.4, 1.05, 1),
             # backyards
             (-6.0, -36.0, 1.1, 0), (14.0, -37.0, 0.9, 2), (36.0, -26.0, 1.0, 3), (-46.0, -36.0, 1.1, 1),
             # far row front lawns
             (-44.0, 19.5, 1.0, 2), (-17.0, 21.0, 0.9, 0), (-4.0, 21.0, 1.0, 1), (25.0, 21.0, 0.95, 3),
             (44.0, 18.6, 1.0, 0)]
    for (x, z, s, v) in specs:
        tree(out, x, z, s=s, v=v, cheap=(z > 30 or z < -30))
    # hedge clumps under Milo's front windows
    _box(out, I4, (1.4, 1.4, 1.4), (-8.2, 0.7, -11.0), HEDGE)


# ---------------------------------------------------------------- landmarks
GRANDMA_STAND = (-20.0, 0.0, -30.0)
GRANDMA_BUCKET = (-18.2, 0.0, -29.2)

TOWN = {
    # Milo's house (lot x=0): door at x=-3, porch top y 0.5
    'milo_yard': (3.6, 0.0, -5.6),        # centre of the front lawn (S06, S17 landing). == pond centre
    'milo_door': (-3.0, 0.5, -10.6),      # on the porch just outside the red door
    'yard_cam': (3.6, 2.5, 9.0),          # camera position on the road for the front-yard medium (see CAMS)
    'pond': POND_C,                       # with pond=True: centre of the gold pond (gold surface y ~0.26)
    'pond_side_a': (-0.4, 0.0, -3.9),     # left of the pond (screen left from the street), turned toward camera/pond
    'pond_side_b': (7.6, 0.0, -3.9),      # right of the pond
    # Grandma (lot x=-20): fenced backyard behind her cottage
    'grandma_stand': GRANDMA_STAND,
    'grandma_bucket': GRANDMA_BUCKET,     # bucket spot (paver) by her left foot (screen right in grandma_low)
    'grandma_door': (-23.0, 0.5, -10.6),
    # neighbour (lot x=+20, peach house with garage)
    'neighbor_lawn': (16.0, 0.0, -5.4),
    # sidewalk dent for Kevin (S07): clean pavement tiles, kerb in front, Milo's lawn edge behind
    'kevin_dent': (5.6, SW_Y, 1.6),
    'kevin_milo_feet': (5.0, SW_Y, 0.55),  # Milo standing beside Kevin on the sidewalk
    # street (road surface y=0)
    'street_a': (-8.0, 0.0, 7.0),
    'street_b': (8.0, 0.0, 7.0),
    'street_c': (24.0, 0.0, 7.0),
    'street_crowd': (0.0, 0.0, 7.0),      # centre of a 24 x 7 clear patch of road (x -12..12, z 3.5..10.5)
    # lawn of lot -40: a person rising next to the mailbox at (-33.2, 0, -0.2)
    'lawn_a': (-36.2, 0.0, -3.2),
    'lawn_a2': (-38.8, 0.0, -6.0),        # second person behind (S01 town2)
}
TOWN['yaw'] = {
    'milo_yard': 0.0, 'milo_door': 0.0, 'yard_cam': 0.0, 'pond': 0.0,
    'pond_side_a': 50.0, 'pond_side_b': -50.0,
    'grandma_stand': 0.0, 'grandma_bucket': 0.0, 'grandma_door': 0.0,
    'neighbor_lawn': 0.0, 'kevin_dent': 30.0, 'kevin_milo_feet': -20.0,
    'street_a': 0.0, 'street_b': 0.0, 'street_c': 0.0, 'street_crowd': 0.0,
    'lawn_a': 15.0, 'lawn_a2': 10.0,
}


def _crowd_spots():
    """12 stand points on the road around street_crowd (3 rows x 4, 3 apart)."""
    cx, _, cz = TOWN['street_crowd']
    pts = []
    for r, dz in enumerate((-2.6, 0.2, 2.8)):
        for c in range(4):
            pts.append((cx - 5.0 + c * 3.4 + (1.2 if r == 1 else 0.0), 0.0, cz + dz))
    return pts


TOWN['crowd_spots'] = _crowd_spots()

# mailbox positions/rings are fixed by the layout (filled by _street_furniture; precomputed here for import-time use)
TOWN['mailboxes'] = [(cx + MAILBOX_DX[int(cx)], 0.0, -0.2) for cx in LOTS] + \
                    [(fx + 6.0, 0.0, 14.2) for fx in (-30.0, 10.0, 30.0)]
TOWN['mailbox_yaw'] = [0.0] * 5 + [180.0] * 3
TOWN['rings'] = [ring_point(p, y) for p, y in zip(TOWN['mailboxes'], TOWN['mailbox_yaw'])]
TOWN['lawn_a_mailbox'] = TOWN['mailboxes'][0]
TOWN['lawn_a_ring'] = TOWN['rings'][0]

CAMS = {
    # street-level wide down the street toward Milo's house (from the far sidewalk)
    'street_wide': {'pos': (12.0, 5.0, 20.5), 'target': (0.0, 6.0, -8.0), 'fov': 56},
    # Milo's front yard, medium: avatar at milo_yard ~ 760 px tall at 1080x1920, face ~ 190 px
    'yard_medium': {'pos': TOWN['yard_cam'], 'target': (3.6, 4.4, -5.6), 'fov': 40},
    # pond wide (pond=True): gold pond + both pond sides (pond_side_a / pond_side_b)
    'yard_pond': {'pos': (3.6, 8.5, 16.0), 'target': (3.6, 4.4, -4.6), 'fov': 54},
    # S06 b3 grass-level side view of Milo's sneakers at milo_yard (Milo yaw -90 or 90 = profile)
    'yard_grass_side': {'pos': (3.6, 0.45, 1.2), 'target': (3.6, 0.7, -5.6), 'fov': 36},
    # S04 low-angle hero on Grandma (3/4 from her left-front): fence corner, park trees and sky behind her
    'grandma_low': {'pos': (-14.4, 0.7, -23.6), 'target': (-19.6, 4.2, -30.0), 'fov': 54},
    'grandma_wide': {'pos': (-12.0, 7.0, -23.0), 'target': (-19.4, 1.6, -30.6), 'fov': 54},
    'neighbor': {'pos': (16.0, 3.6, 9.0), 'target': (16.0, 3.6, -5.4), 'fov': 44},
    # S07 pavement-level close-up of Kevin, looking along the sidewalk (-X): kerb + road on the left, Milo's
    # lawn edge on the right, the street of houses receding behind
    'kevin_low': {'pos': (9.4, 0.9, 2.3), 'target': (5.6, 0.9, 1.5), 'fov': 40},
    # S01/S02 lawn_a: a person rising next to the mailbox, lavender house behind
    'lawn_a': {'pos': (-33.0, 3.4, 10.5), 'target': (-35.0, 4.6, -2.5), 'fov': 46},
    'street_crowd': {'pos': (0.0, 4.2, 21.0), 'target': (0.0, 3.4, 7.0), 'fov': 50},
    'look_up': {'pos': (2.0, 1.2, 9.5), 'target': (-1.0, 26.0, -16.0), 'fov': 62},
    # looking down as a riser above Milo's yard sees it
    'above_20': {'pos': (3.6, 20.0, 10.0), 'target': (2.0, 0.0, -10.0), 'fov': 56},
    'above_45': {'pos': (3.6, 45.0, 16.0), 'target': (0.0, 0.0, -12.0), 'fov': 60},
    'above_90': {'pos': (3.6, 90.0, 14.0), 'target': (0.0, 0.0, -6.0), 'fov': 60},
}

# ---------------------------------------------------------------- public API
_CACHE = {}


def town_items(pond=False, time='day'):
    """Static town. Cached per (pond, time). Do not mutate the returned list (copy it: list(town_items()))."""
    global _TIME
    key = (bool(pond), time)
    if key in _CACHE:
        return _CACHE[key]
    if time not in GLASS:
        time = 'day'
    _TIME = time
    out = []
    _ground_and_streets(out)
    _hero_row(out, time)
    _grandma_backyard(out)
    _street_furniture(out)
    _far_row(out)
    _yard_trees(out)
    _filler(out)
    if pond:
        out.extend(pond_items())
    _TIME = 'day'
    _CACHE[key] = out
    return out


if __name__ == '__main__':
    for p in (False, True):
        print('pond', p, len(town_items(pond=p)))
