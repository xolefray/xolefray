"""set_sky.py - sky / light presets, clouds, Vince's floating mansion, blimp, storm cloud,
golden cloud island and moon.  Owner: SKY agent.

CONTRACT (fixed names)
    SKY_DAY, SKY_GOLD, SKY_NIGHT, SKY_SPACE        frame['sky'] dicts {'top','horizon','bottom','stars','glow'}
    LIGHT_DAY, LIGHT_GOLD, LIGHT_NIGHT, LIGHT_SPACE frame['light'] dicts (dir, ambient, key, color, ambient_color)
    POST_DAY, POST_GOLD, POST_SPACE                 suggested frame['post'] dicts
    FOG_DAY, FOG_GOLD, FOG_SPACE                    suggested frame['fog'] dicts (optional)
    mix(a, b, k) -> dict                            blend two sky dicts or two light dicts (k 0..1)
    cloud(pos, size=1.0, seed=0, tint=(255,255,255), flat=False) -> items        (11-13 items)
    cloud_layer(y, seed, area=(x0,x1,z0,z1), n=20, tint=..., size=(lo,hi)) -> items (cached)
    mansion_items(pos=(30,45,-40), yaw=0) -> items (cached);  MANSION(pos, yaw) -> landmarks dict
    blimp_items(pos, yaw=0, t=0.0, hatch=1.0) -> items;        BLIMP(pos, yaw) -> landmarks dict
    storm_cloud_items(pos, t=0.0, zap=0.0, size=1.0) -> items
    island_items(pos=(0,400,0), rays=True, t=0.0) -> items;    ISLAND(pos) -> landmarks dict
    moon_items(pos, radius, phase='full') -> items   phase 'full' | 'crescent' | 'day'
    moon_rider(pos, radius, toward=(0,0,1)) -> world point just in front of the lit face (tiny figure's feet)

All landmark dicts hold world (x,y,z) tuples, lists of them, or camera dicts {'pos','target','fov'}.

WORLD (Y up, avatar 5.2 tall, ground y=0, street along X near z=+6, houses on the -Z side)
    Default mansion pos (30,45,-40): lawn top at y=45, behind the houses on the -Z side, right of
    the street centre. Four gold chains run from its slab to anchor blocks on the ground at y=0.
    Golden island default pos (0,400,0): walkable top surface at y=400.

RECIPES (see also the bottom of this file: STANDARD_WORLD)
    Low cloud layers with the town:  cloud_layer(32, 1, (-160,160,-220,-40), 14)  (behind the houses)
                                     cloud_layer(58, 2, (-200,200,-300,-60), 18)
                                     cloud_layer(85, 3, (-260,260,-380,-80), 18, size=(1.4,2.4))
    Loot: props.loot_field(seed, center=(0,40,-30), size=(60,25,30), n, t) floats between the
          32 and 58 layers, in front of the mansion; S02 b2 tilt-up from the street sees it.
    S09 (rooftops -> blimp): rooftops y 0-14, clouds at 32 / 58 / 85, seagulls y 20-40, storm cloud
          y~60, blimp y~75 (pos (0,75,-30) with BLIMP(...)['side_cam']).
    S11 -> S12 vertical journey: town y=0 -> cloud layers 32/58/85 -> gold high layers
          cloud_layer(160, 4, tint=GOLD_TINT), cloud_layer(250, 5, tint=GOLD_TINT) -> island y=400.
          Sky blends with height: mix(SKY_GOLD, SKY_SPACE, clamp((y-150)/250, 0, 1)).
    S17 b1 (fall): reverse: start at y~380 under the island, pass gold layers 250/160 (tinted), then
          white layers 85/58/32; sky mix(SKY_GOLD, SKY_DAY, k) with k = clamp((250-y)/200, 0, 1).
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from engine import mat_trs, rot_x, rot_y, rot_z, scale_m, trans

# ================================================================ palette
WHITE = (255, 255, 255)
CL_TOP = (255, 255, 255)
CL_MID = (238, 242, 255)
CL_LOW = (214, 220, 250)       # pale blue-lilac underside
GOLD_TINT = (255, 214, 140)    # tint for golden clouds
PEACH_TINT = (255, 200, 170)

GOLD = (255, 198, 40)
GOLD_D = (226, 150, 24)
GOLD_L = (255, 228, 110)
MARBLE = (252, 250, 244)
MARBLE_D = (232, 228, 220)
GLASS = (110, 196, 255)
GRASS = (104, 214, 84)
GRASS_D = (78, 182, 66)
ROCK = (196, 150, 104)
ROCK_D = (164, 118, 82)
CASH = (72, 196, 84)
CASH_D = (46, 150, 60)
CASH_BAND = (250, 250, 236)

# ================================================================ sky / light presets
SKY_DAY = {
    'top': (38, 118, 236), 'horizon': (176, 222, 255), 'bottom': (206, 234, 255), 'stars': 0.0,
    'glow': {'dir': (0.45, 0.75, 0.5), 'color': (255, 250, 222), 'size': 14.0, 'strength': 0.35},
}
SKY_GOLD = {
    'top': (168, 96, 178), 'horizon': (255, 132, 46), 'bottom': (255, 184, 80), 'stars': 0.12,
    'glow': {'dir': (0.0, 0.12, -1.0), 'color': (255, 168, 70), 'size': 12.0, 'strength': 0.5},
}
SKY_NIGHT = {
    'top': (30, 54, 146), 'horizon': (88, 128, 222), 'bottom': (104, 140, 226), 'stars': 0.45,
    'glow': {'dir': (0.35, 0.7, -1.0), 'color': (170, 196, 255), 'size': 7.0, 'strength': 0.25},
}
SKY_SPACE = {
    'top': (8, 8, 34), 'horizon': (118, 54, 150), 'bottom': (255, 178, 70), 'stars': 1.0,
    'glow': {'dir': (0.0, -1.0, 0.0), 'color': (255, 160, 70), 'size': 40.0, 'strength': 0.35},
}

LIGHT_DAY = {'dir': (-0.4, -1.0, -0.5), 'ambient': 0.62, 'key': 0.45,
             'color': (255, 246, 226), 'ambient_color': (236, 244, 255)}
LIGHT_GOLD = {'dir': (-0.55, -0.5, -0.65), 'ambient': 0.64, 'key': 0.5,
              'color': (255, 196, 116), 'ambient_color': (255, 214, 196)}
LIGHT_NIGHT = {'dir': (0.3, -0.8, -0.8), 'ambient': 0.78, 'key': 0.36,
               'color': (222, 232, 255), 'ambient_color': (232, 236, 255)}
LIGHT_SPACE = {'dir': (0.2, 0.35, -1.0), 'ambient': 0.68, 'key': 0.4,
               'color': (255, 200, 120), 'ambient_color': (238, 230, 255)}

POST_DAY = {'bloom': 0.12, 'vignette': 0.08, 'grade': (255, 255, 255), 'saturation': 1.08}
POST_GOLD = {'bloom': 0.25, 'vignette': 0.12, 'grade': (255, 244, 228), 'saturation': 1.1}
POST_SPACE = {'bloom': 0.25, 'vignette': 0.15, 'grade': (255, 250, 245), 'saturation': 1.1}
POST_NIGHT = {'bloom': 0.25, 'vignette': 0.12, 'grade': (240, 246, 255), 'saturation': 1.05}

FOG_DAY = {'color': (190, 226, 255), 'start': 120.0, 'end': 600.0, 'max': 0.55}
FOG_GOLD = {'color': (255, 176, 96), 'start': 120.0, 'end': 600.0, 'max': 0.5}
FOG_SPACE = {'color': (255, 186, 100), 'start': 150.0, 'end': 700.0, 'max': 0.35}


_COLOR_KEYS = ('top', 'horizon', 'bottom', 'color', 'ambient_color', 'grade')


def _hsv_lerp(a, b, k):
    """Colour blend through hue (blue -> gold passes through pink/magenta instead of grey)."""
    import colorsys
    ha, sa, va = colorsys.rgb_to_hsv(*[x / 255.0 for x in a])
    hb, sb, vb = colorsys.rgb_to_hsv(*[x / 255.0 for x in b])
    if sa < 0.12 or sb < 0.12:       # near-greys: plain RGB blend
        return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))
    d = (hb - ha) % 1.0               # forward hue distance
    if d > 0.5 and not (0.45 < d < 0.55):
        d -= 1.0
    elif 0.45 <= d <= 0.55:           # ambiguous (opposite hues): go through magenta
        d = d if (ha > 0.5) else d - 1.0
    h = (ha + d * k) % 1.0
    s = sa + (sb - sa) * k
    v = va + (vb - va) * k
    rgb = tuple(x + (y - x) * k for x, y in zip(a, b))
    hs = colorsys.hsv_to_rgb(h, s, v)
    # half hue path, half straight rgb: warm sunrise pinks without neon or grey
    return tuple(0.5 * c * 255.0 + 0.5 * r for c, r in zip(hs, rgb))


def _lerp(a, b, k, key=None):
    if key in _COLOR_KEYS and isinstance(a, (tuple, list)) and isinstance(b, (tuple, list)) and len(a) == len(b) == 3:
        return _hsv_lerp(a, b, k)
    if isinstance(a, dict) and isinstance(b, dict):
        out = {}
        for key in set(a) | set(b):
            if key in a and key in b:
                out[key] = _lerp(a[key], b[key], k, key)
            else:
                out[key] = a[key] if key in a else b[key]
        return out
    if isinstance(a, (tuple, list)) and isinstance(b, (tuple, list)) and len(a) == len(b):
        return tuple(_lerp(x, y, k) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return float(a) + (float(b) - float(a)) * k
    return b if k >= 0.5 else a


def mix(a, b, k):
    """Blend two sky dicts or two light dicts (also post / fog dicts). k=0 -> a, k=1 -> b.
    Accepts a plain (r,g,b) sky too (treated as a flat sky)."""
    k = max(0.0, min(1.0, float(k)))

    def as_sky(s):
        if isinstance(s, (tuple, list)):
            return {'top': tuple(s), 'horizon': tuple(s), 'bottom': tuple(s), 'stars': 0.0}
        return s
    a, b = as_sky(a), as_sky(b)
    out = _lerp(a, b, k)
    if 'glow' in a and 'glow' not in b:
        out['glow'] = dict(a['glow'], strength=a['glow']['strength'] * (1 - k))
    if 'glow' in b and 'glow' not in a:
        out['glow'] = dict(b['glow'], strength=b['glow']['strength'] * k)
    return out


# ================================================================ item helpers
def _c(col):
    return tuple(int(max(0, min(255, round(v)))) for v in col[:3])


def _tint(col, tint):
    if tint is None:
        return _c(col)
    return _c([c * t / 255.0 for c, t in zip(col, tint)])


def _mixc(a, b, k):
    return _c([x + (y - x) * k for x, y in zip(a, b)])


def _it(kind, m, color, emit=None, **kw):
    d = {'kind': kind, 'm': m, 'color': _c(color)}
    if emit:
        d['emit'] = float(emit)
    d.update(kw)
    return d


def _box(M, size, pos, color, rot=(0, 0, 0), emit=None, bevel=True, **kw):
    return _it('box', M @ mat_trs(pos, rot), color, emit, size=tuple(float(s) for s in size), bevel=bevel, **kw)


def _sph(M, r, pos, color, sc=(1, 1, 1), emit=None, **kw):
    return _it('sphere', M @ trans(*pos) @ scale_m(*sc), color, emit, radius=float(r), **kw)


def _cyl(M, r, h, pos, color, rot=(0, 0, 0), seg=16, emit=None, **kw):
    return _it('cyl', M @ mat_trs(pos, rot), color, emit, radius=float(r), height=float(h), segments=seg, **kw)


def _rcyl(M, r, h, pos, color, rnd=0.3, rot=(0, 0, 0), sc=(1, 1, 1), seg=20, emit=None, **kw):
    return _it('rcyl', M @ mat_trs(pos, rot) @ scale_m(*sc), color, emit, radius=float(r), height=float(h),
               round=float(rnd), segments=seg, **kw)


def _align(a, b):
    """Matrix at a whose local +Y points toward b. Returns (M, length)."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    d = b - a
    L = float(np.linalg.norm(d))
    y = d / max(L, 1e-9)
    ref = np.array([0, 0, 1.0]) if abs(y[2]) < 0.9 else np.array([1.0, 0, 0])
    x = np.cross(y, ref)
    x /= np.linalg.norm(x)
    z = np.cross(x, y)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, a
    return M, L


def _pt(M, p):
    v = M @ np.array([p[0], p[1], p[2], 1.0])
    return (float(v[0]), float(v[1]), float(v[2]))


# ---------------------------------------------------------------- glow / beam images
_IMG = {}


def _glow_img(color=(255, 230, 150), key='glow'):
    k = ('glow', key, tuple(color))
    if k not in _IMG:
        S = 128
        yy, xx = np.mgrid[0:S, 0:S].astype(float)
        r = np.sqrt((xx - S / 2 + 0.5) ** 2 + (yy - S / 2 + 0.5) ** 2) / (S / 2)
        a = np.clip(1 - r, 0, 1) ** 2.2
        arr = np.zeros((S, S, 4), np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = color
        arr[..., 3] = (a * 255).astype(np.uint8)
        _IMG[k] = Image.fromarray(arr, 'RGBA')
    return _IMG[k]


def _beam_img(color=(255, 236, 170)):
    k = ('beam', tuple(color))
    if k not in _IMG:
        W, H = 64, 256
        yy, xx = np.mgrid[0:H, 0:W].astype(float)
        v = 1 - yy / (H - 1)                 # 1 at the top row of the image ... 0 at the bottom
        up = 1 - v                           # quad local +Y = image top; we want bright at the base
        up = yy / (H - 1)                    # 0 top .. 1 bottom (base)
        across = np.abs(xx - (W - 1) / 2) / ((W - 1) / 2)
        base_fade = np.clip((1 - up) / 0.12, 0, 1)
        a = (np.clip(1 - across, 0, 1) ** 1.8) * (up ** 1.6) * base_fade * 0.85
        arr = np.zeros((H, W, 4), np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = color
        arr[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
        _IMG[k] = Image.fromarray(arr, 'RGBA')
    return _IMG[k]


def _glow_bb(pos, size, color=(255, 230, 150), alpha=1.0, key='glow'):
    return {'kind': 'quad', 'size': (float(size), float(size)), 'img': _glow_img(color, key),
            'tex_key': ('sky_glow', key, tuple(color)), 'pos': tuple(pos), 'rot': (0, 0, 0),
            'billboard': True, 'blend': 'add', 'unlit': True, 'emit': 1.0, 'cast': False,
            'alpha': float(alpha), 'color': _c(color)}


# ================================================================ clouds
def cloud(pos, size=1.0, seed=0, tint=(255, 255, 255), flat=False, yaw=None, emit=0.16, alpha=None):
    """One fluffy blocky cumulus, ~11*size wide, ~6*size tall (flat: ~15 wide, ~3.5 tall).
    pos = centre of the flat base. Bright white top, two pale blue-lilac lower tones, slightly self-lit.
    13 items (flat: 10)."""
    rng = random.Random(1000 + int(seed) * 7919)
    s = float(size)
    if yaw is None:
        yaw = rng.uniform(0, 360)
    M = trans(*pos) @ rot_y(yaw)
    top, mid, low = _tint(CL_TOP, tint), _tint(CL_MID, tint), _tint(CL_LOW, tint)
    if tint is not None and tuple(tint) != (255, 255, 255):
        # golden clouds: lower tones drift to peach-pink rather than muddy
        mid = _mixc(mid, (255, 196, 160), 0.25)
        low = _mixc(low, (246, 166, 156), 0.4)
    ex = {}
    if alpha is not None:
        ex['alpha'] = alpha
    W = (15.0 if flat else 11.0) * s
    D = (8.5 if flat else 7.0) * s
    fy = 0.6 if flat else 1.0          # vertical squash for flat clouds
    items = []
    # flat base slab (the underside)
    items.append(_rcyl(M, 0.5, 1.0, (0, 0.6 * s, 0), low, rnd=0.45, sc=(W * 0.9, 1.2 * s, D * 0.85),
                       emit=emit, **ex))
    # bottom row of puffs (mid tone), on an ellipse
    for i in range(5):
        a = 2 * math.pi * (i + rng.uniform(-0.15, 0.15)) / 5 + 0.3
        r = rng.uniform(1.6, 2.0) * s
        items.append(_sph(M, r, (math.cos(a) * W * 0.32, 1.35 * s, math.sin(a) * D * 0.28), mid,
                          sc=(1.15, 0.8, 1.0), emit=emit, **ex))
    # middle row (white)
    for k, x in enumerate((-0.28, 0.0, 0.28)):
        r = rng.uniform(2.0, 2.4) * s
        items.append(_sph(M, r, ((x + rng.uniform(-0.04, 0.04)) * W, (2.5 + rng.uniform(-0.2, 0.3)) * s * fy,
                                 rng.uniform(-1.0, 1.0) * s), top, sc=(1.05, 0.9, 1.0), emit=emit, **ex))
    if not flat:
        # crown, set back a little so it does not read as one big ball
        cx = rng.uniform(-0.12, 0.12) * W
        items.append(_sph(M, rng.uniform(2.2, 2.6) * s, (cx, 3.9 * s, -0.8 * s), top, emit=emit, **ex))
        # cauliflower bumps on the shoulders
        for sx in (-1, 1):
            items.append(_sph(M, rng.uniform(1.1, 1.5) * s, (cx + sx * rng.uniform(2.6, 3.4) * s,
                                                            (3.3 + rng.uniform(-0.3, 0.4)) * s,
                                                            rng.uniform(-0.6, 0.9) * s), top, emit=emit, **ex))
        # a side lump so the silhouette is asymmetric
        sx = W * 0.45 * (1 if rng.random() < 0.5 else -1)
        items.append(_sph(M, 1.25 * s, (sx, 1.2 * s, rng.uniform(-1, 1) * s), mid, emit=emit, **ex))
    else:
        items.append(_sph(M, 1.6 * s, (W * 0.38 * (1 if rng.random() < 0.5 else -1), 1.6 * s, 0), top, sc=(1.2, 0.75, 1),
                          emit=emit, **ex))
    return items


_CACHE = {}


def cloud_layer(y, seed, area=(-150, 150, -250, -50), n=20, tint=(255, 255, 255), size=(1.0, 2.0), flat_frac=0.3):
    """n clouds scattered over area (x0, x1, z0, z1) at height y (+-15% of the size). Cached."""
    key = ('layer', round(float(y), 3), int(seed), tuple(float(a) for a in area), int(n),
           tuple(tint) if tint is not None else None, tuple(size), float(flat_frac))
    if key not in _CACHE:
        rng = random.Random(int(seed) * 104729 + 17)
        x0, x1, z0, z1 = area
        items = []
        placed = []
        for i in range(int(n)):
            sz = rng.uniform(*size)
            for _try in range(12):
                p = (rng.uniform(x0, x1), float(y) + rng.uniform(-1.5, 1.5) * sz, rng.uniform(z0, z1))
                if all((p[0] - q[0]) ** 2 + (p[2] - q[2]) ** 2 > (6 * (sz + qs)) ** 2 for q, qs in placed):
                    break
            placed.append((p, sz))
            items += cloud(p, sz, seed=seed * 100 + i, tint=tint, flat=rng.random() < flat_frac)
        _CACHE[key] = items
    return _CACHE[key]


# ================================================================ chains (own builder; thick, alternating links)
def gold_chain(a, b, link=3.0, width=1.8, thick=0.46, color=GOLD, emit=0.15):
    """Chunky straight chain of alternating 4-box links from a to b (world points). ~4 items per link."""
    A, L = _align(a, b)
    step = link - 2 * thick - 0.12
    n = max(1, int(L / step))
    step = L / n
    out = []
    cd = _mixc(color, (200, 120, 20), 0.35)
    for i in range(n):
        F = A @ trans(0, (i + 0.5) * step, 0) @ rot_y(90.0 * (i % 2))
        col = color if i % 2 == 0 else cd
        side = link - thick
        for sx in (-1, 1):   # long bars along Y
            out.append(_box(F, (thick, side, thick), (sx * (width - thick) / 2, 0, 0), col, emit=emit))
        for sy in (-1, 1):   # end bars
            out.append(_box(F, (width, thick, thick), (0, sy * (link - thick) / 2, 0), col, emit=emit))
    return out


# ================================================================ mansion
_MANSION_W = 26.0      # main block width (x)
_MANSION_D = 16.0      # main block depth (z)
_MANSION_Z = -2.0      # main block centre z (local)
_FLOOR_H = 6.5
_BALC_Y = 6.8          # balcony floor top (local)
_BALC_FRONT = 13.8     # local z of the balcony front edge (rail line); overhangs the lawn lip so up-shots see it
_COL_Z = 11.2
_LAWN_CZ, _LAWN_RX, _LAWN_RZ = -4.0, 23.0, 16.5
_BALC_W = 13.0
_CHAIN_TOP_LOCAL = [(-16.0, -2.9, 5.0), (16.0, -2.9, 5.0), (-15.0, -2.9, -14.0), (15.0, -2.9, -14.0)]
_CHAIN_GROUND_OFF = [(-30.0, 14.0), (30.0, 14.0), (-27.0, -26.0), (27.0, -26.0)]   # local (x,z) at world y=0


def _mansion_M(pos, yaw):
    return trans(*pos) @ rot_y(yaw)


def _window(M, x, y, z, w=1.8, h=3.6, side='front'):
    out = []
    if side == 'front':
        out.append(_box(M, (w + 0.5, h + 0.5, 0.3), (x, y, z + 0.1), GOLD, emit=0.1))
        out.append(_box(M, (w, h, 0.3), (x, y, z + 0.22), GLASS, emit=0.25, bevel=False))
        out.append(_box(M, (w, 0.16, 0.36), (x, y + h * 0.18, z + 0.25), GOLD_L, bevel=False))
    else:  # side == 'left'/'right' : face is +-X
        sgn = 1 if side == 'right' else -1
        out.append(_box(M, (0.3, h + 0.5, w + 0.5), (x + 0.1 * sgn, y, z), GOLD, emit=0.1))
        out.append(_box(M, (0.3, h, w), (x + 0.22 * sgn, y, z), GLASS, emit=0.25, bevel=False))
    return out


def _mansion_build(pos, yaw):
    M = _mansion_M(pos, yaw)
    out = []
    # ---- floating lawn slab, gold trim, inverted rock, cloud puffs
    out.append(_rcyl(M, 1.0, 2.4, (0, -1.2, _LAWN_CZ), GRASS, rnd=0.5, sc=(_LAWN_RX, 1, _LAWN_RZ), seg=28))
    out.append(_rcyl(M, 1.0, 0.7, (0, -2.4, _LAWN_CZ), GOLD, rnd=0.3, sc=(_LAWN_RX + 0.4, 1, _LAWN_RZ + 0.4), seg=28, emit=0.15))
    for i, (r, h, y, col) in enumerate([(19.0, 3.0, -4.2, ROCK), (14.5, 3.0, -7.0, ROCK_D),
                                        (9.5, 3.0, -9.8, ROCK), (4.8, 3.0, -12.4, ROCK_D)]):
        out.append(_rcyl(M, 1.0, h, (0, y, _LAWN_CZ), col, rnd=0.8, sc=(r, 1, r * 0.75), seg=10))
    out.append(_rcyl(M, 1.6, 2.0, (0, -14.4, _LAWN_CZ), GOLD, rnd=0.6, seg=10, emit=0.2))   # gold tip
    rng = random.Random(7)
    for i in range(7):
        a = 2 * math.pi * i / 7 + 0.3
        out += cloud(_pt(M, (math.cos(a) * 17.0, -6.5 + rng.uniform(-1, 1), _LAWN_CZ + math.sin(a) * 12.5)),
                     size=1.15 + 0.3 * rng.random(), seed=40 + i, yaw=yaw + rng.uniform(0, 360))
    # ---- front path + lawn dressing
    out.append(_box(M, (5.0, 0.12, 5.0), (0, 0.06, 9.0), MARBLE_D, bevel=False))
    for sx in (-1, 1):
        for zz in (7.6, 10.2):
            out.append(_sph(M, 1.0, (sx * 8.4, 0.9, zz), GRASS_D, sc=(1, 1.1, 1)))     # topiary balls
            out.append(_cyl(M, 0.75, 0.9, (sx * 8.4, 0.45, zz), GOLD, seg=10, emit=0.1))  # gold planters
        # gold lamp posts
        out.append(_cyl(M, 0.18, 4.0, (sx * 10.8, 2.0, 9.0), GOLD_D, seg=8))
        out.append(_sph(M, 0.6, (sx * 10.8, 4.3, 9.0), (255, 244, 190), emit=0.8))
    # fountain on the right lawn
    out.append(_cyl(M, 1.9, 0.8, (15.5, 0.4, 5.6), MARBLE, seg=18))
    out.append(_cyl(M, 1.55, 0.2, (15.5, 0.78, 5.6), (90, 190, 255), seg=18, emit=0.2))
    out.append(_cyl(M, 0.35, 2.0, (15.5, 1.6, 5.6), GOLD, seg=10, emit=0.1))
    out.append(_sph(M, 0.7, (15.5, 2.8, 5.6), GOLD_L, emit=0.2))
    # ---- side wings (one tall storey + gold parapet)
    zc, W, D = _MANSION_Z, _MANSION_W, _MANSION_D
    for sx in (-1, 1):
        wx = sx * (W / 2 + 4.5)
        out.append(_box(M, (9.0, 8.6, 12.0), (wx, 4.3, zc - 1.0), MARBLE))
        out.append(_box(M, (9.6, 0.6, 12.6), (wx, 0.3, zc - 1.0), GOLD, emit=0.1))
        out.append(_box(M, (9.6, 0.7, 12.6), (wx, 8.95, zc - 1.0), GOLD, emit=0.12))
        out.append(_box(M, (8.2, 1.2, 11.2), (wx, 9.9, zc - 1.0), GOLD_D))
        for k in (-1, 1):
            out += _window(M, wx + k * 2.2, 4.3, zc - 1.0 + 6.0, w=1.7, h=4.6)
        out += _window(M, wx + sx * 4.5, 4.3, zc - 1.0, w=1.7, h=4.6, side='right' if sx > 0 else 'left')
        for k in (-1, 1):   # gold urns on the parapet corners
            out.append(_sph(M, 0.6, (wx + k * 3.8, 10.9, zc + 4.6), GOLD_L, emit=0.2))
    # ---- main block: two floors
    H = 2 * _FLOOR_H
    out.append(_box(M, (W, H, D), (0, H / 2, zc), MARBLE))
    out.append(_box(M, (W + 0.8, 0.7, D + 0.8), (0, 0.35, zc), GOLD, emit=0.1))           # plinth
    out.append(_box(M, (W + 0.6, 0.5, D + 0.6), (0, _FLOOR_H, zc), GOLD_L, emit=0.1))     # floor band
    out.append(_box(M, (W + 1.2, 0.9, D + 1.2), (0, H + 0.2, zc), GOLD, emit=0.12))       # cornice
    # corner pilasters
    for sx in (-1, 1):
        for sz in (-1, 1):
            out.append(_box(M, (1.2, H, 1.2), (sx * (W / 2), H / 2, zc + sz * D / 2), MARBLE_D))
    fz = zc + D / 2       # front face z
    # front windows: 2 floors x 4 (skipping the door / balcony door bay)
    for fy in (3.2, 3.2 + _FLOOR_H + 0.2):
        for xx in (-10.0, -6.5, 6.5, 10.0):
            out += _window(M, xx, fy, fz, w=1.9, h=4.0)
    # side windows on the main block
    for sx in (-1, 1):
        for fy in (3.2, 9.6):
            for zz in (zc - 3.5, zc + 3.5):
                out += _window(M, sx * W / 2, fy, zz, w=2.0, h=3.6, side='right' if sx > 0 else 'left')
    # big front door (gold) and the balcony french door (glass)
    out.append(_box(M, (4.6, 5.6, 0.4), (0, 2.8, fz + 0.1), GOLD_D))
    out.append(_box(M, (3.8, 5.0, 0.4), (0, 2.5, fz + 0.2), GOLD, emit=0.15))
    out.append(_box(M, (0.14, 4.6, 0.46), (0, 2.5, fz + 0.24), GOLD_D, bevel=False))
    for sx in (-1, 1):
        out.append(_sph(M, 0.2, (sx * 0.45, 2.6, fz + 0.48), GOLD_L, emit=0.3))
    out.append(_box(M, (5.0, 5.4, 0.4), (0, _BALC_Y + 2.7, fz + 0.1), GOLD, emit=0.1))
    out.append(_box(M, (4.2, 5.0, 0.4), (0, _BALC_Y + 2.5, fz + 0.2), GLASS, emit=0.3, bevel=False))
    out.append(_box(M, (0.2, 5.0, 0.5), (0, _BALC_Y + 2.5, fz + 0.25), GOLD_L, bevel=False))
    # ---- portico: balcony slab on four columns
    bz0, bz1 = fz, _BALC_FRONT
    bzc = (bz0 + bz1) / 2
    out.append(_box(M, (_BALC_W, 0.8, bz1 - bz0), (0, _BALC_Y - 0.4, bzc), MARBLE))
    out.append(_box(M, (_BALC_W + 0.5, 0.45, bz1 - bz0 + 0.3), (0, _BALC_Y - 0.95, bzc), GOLD, emit=0.12))
    for xx in (-5.6, -2.0, 2.0, 5.6):
        out.append(_cyl(M, 0.55, _BALC_Y - 1.6, (xx, (_BALC_Y - 1.2) / 2 + 0.25, _COL_Z), MARBLE, seg=14))
        out.append(_box(M, (1.5, 0.45, 1.5), (xx, _BALC_Y - 1.45, _COL_Z), GOLD, emit=0.1))   # capital
        out.append(_box(M, (1.5, 0.5, 1.5), (xx, 0.25, _COL_Z), GOLD_D))                     # base
    # gold railing around the balcony (front + two sides)
    ry0, rh = _BALC_Y, 1.5
    out.append(_box(M, (_BALC_W, 0.32, 0.42), (0, ry0 + rh, bz1 - 0.25), GOLD_L, emit=0.2))
    for sx in (-1, 1):
        out.append(_box(M, (0.42, 0.32, bz1 - bz0), (sx * (_BALC_W / 2 - 0.21), ry0 + rh, bzc), GOLD_L, emit=0.2))
    nb = 13
    for i in range(nb):
        xx = -_BALC_W / 2 + 0.3 + i * (_BALC_W - 0.6) / (nb - 1)
        out.append(_cyl(M, 0.13, rh, (xx, ry0 + rh / 2, bz1 - 0.25), GOLD, seg=8, emit=0.15))
    for sx in (-1, 1):
        for j in range(4):
            zz = bz0 + 0.6 + j * (bz1 - bz0 - 1.0) / 3
            out.append(_cyl(M, 0.13, rh, (sx * (_BALC_W / 2 - 0.21), ry0 + rh / 2, zz), GOLD, seg=8, emit=0.15))
        out.append(_sph(M, 0.38, (sx * (_BALC_W / 2 - 0.21), ry0 + rh + 0.35, bz1 - 0.25), GOLD_L, emit=0.3))
    # ---- stepped gold roof + dome
    for i, (w, d, h) in enumerate([(W + 0.4, D + 0.4, 1.3), (W - 3.6, D - 3.6, 1.3), (W - 7.6, D - 7.6, 1.3),
                                   (W - 11.6, D - 10.6, 1.2)]):
        out.append(_box(M, (w, h, d), (0, H + 0.65 + 0.2 + i * 1.3, zc), GOLD if i % 2 == 0 else GOLD_D,
                        emit=0.1))
    ytop = H + 0.85 + 4 * 1.3 - 0.1
    out.append(_cyl(M, 3.2, 2.0, (0, ytop + 1.0, zc), MARBLE, seg=16))
    for k in range(8):
        a = 2 * math.pi * k / 8
        out.append(_box(M, (0.5, 1.6, 0.5), (math.cos(a) * 3.2, ytop + 1.0, zc + math.sin(a) * 3.2), GOLD, emit=0.1))
    out.append(_sph(M, 3.3, (0, ytop + 2.0, zc), GOLD, sc=(1, 0.9, 1), emit=0.2))
    out.append(_cyl(M, 0.2, 2.6, (0, ytop + 5.9, zc), GOLD_D, seg=8))
    out.append(_sph(M, 0.6, (0, ytop + 7.3, zc), GOLD_L, emit=0.5))
    # pediment-ish crest over the balcony door
    out.append(_box(M, (8.0, 1.2, 0.6), (0, H + 1.2, fz + 0.4), GOLD_L, emit=0.15))
    out.append(_box(M, (4.4, 1.0, 0.6), (0, H + 2.2, fz + 0.4), GOLD_L, emit=0.15))
    out.append(_sph(M, 0.7, (0, H + 3.2, fz + 0.4), GOLD, emit=0.3))
    # ---- chains + ground anchors
    lm = MANSION(pos, yaw)
    for a, b in zip(lm['chain_tops'], lm['chain_bottoms']):
        out += _anchor_items(b, a)
        out.append(_it('cyl', _align(a, b)[0] @ trans(0, 0.2, 0) @ rot_x(90), GOLD_D, 0.15,
                       radius=1.1, height=0.5, segments=12))   # ring plate at the slab
        out += gold_chain(a, b)
    return out


def _anchor_items(b, a):
    """Chunky anchor block on the ground at b (y=0); chain arrives from a."""
    M = trans(b[0], 0, b[2]) @ rot_y(math.degrees(math.atan2(a[0] - b[0], a[2] - b[2])))
    return [
        _box(M, (5.0, 2.4, 5.0), (0, 1.2, 0), (150, 156, 170)),
        _box(M, (5.4, 0.5, 5.4), (0, 2.5, 0), GOLD, emit=0.12),
        _box(M, (3.6, 1.0, 3.6), (0, 3.2, 0), (170, 176, 190)),
        _rcyl(M, 1.0, 0.6, (0, 4.0, 0), GOLD_D, rnd=0.25, emit=0.1),
    ]


def mansion_items(pos=(30, 45, -40), yaw=0):
    """Vince's floating white-and-gold mansion. pos = lawn-top centre (front faces +Z at yaw 0). Cached."""
    key = ('mansion', tuple(round(float(v), 3) for v in pos), round(float(yaw), 3))
    if key not in _CACHE:
        _CACHE[key] = _mansion_build(tuple(float(v) for v in pos), float(yaw))
    return _CACHE[key]


def MANSION(pos=(30, 45, -40), yaw=0):
    """World landmarks for mansion_items(pos, yaw)."""
    pos = tuple(float(v) for v in pos)
    M = _mansion_M(pos, yaw)
    P = lambda x, y, z: _pt(M, (x, y, z))
    tops = [P(*c) for c in _CHAIN_TOP_LOCAL]
    bottoms = []
    for (x, z) in _CHAIN_GROUND_OFF:
        q = P(x, 0, z)
        bottoms.append((q[0], 4.3, q[2]))     # top of the anchor block ring
    fz = _MANSION_Z + _MANSION_D / 2
    rail_z = _BALC_FRONT - 0.25
    lm = {
        'pos': pos,
        'yaw': float(yaw),
        'lawn_y': pos[1],
        'balcony': P(0.0, _BALC_Y, rail_z - 1.3),          # feet, facing the rail (+Z), hands can reach it
        'balcony_lean': P(0.0, _BALC_Y, rail_z - 0.85),       # leaning on the rail (S05 b3, S06 b4)
        'balcony_left': P(-4.0, _BALC_Y, rail_z - 1.3),
        'balcony_right': P(4.0, _BALC_Y, rail_z - 1.3),
        'balcony_rail': P(1.6, _BALC_Y + 1.5 + 0.16, rail_z),   # top of the rail (diamond sits here)
        'balcony_floor_y': pos[1] + _BALC_Y,
        'door': P(0.0, 0.0, fz + 0.5),
        'dome_top': P(0.0, 2 * _FLOOR_H + 13.0, _MANSION_Z),
        'underside': P(0.0, -14.4, _LAWN_CZ),
        'chain_tops': tops,
        'chain_bottoms': bottoms,
    }
    # cameras (world)
    b = lm['balcony']
    lm['boots_cam'] = {'pos': P(6.1, _BALC_Y + 1.3, rail_z - 0.3), 'target': P(0.0, _BALC_Y + 0.8, rail_z - 1.3),
                       'fov': 56}
    lm['hero_cam'] = {'pos': P(2.0, _BALC_Y + 2.4, rail_z + 11.0), 'target': P(0.0, _BALC_Y + 4.9, rail_z - 1.0),
                      'fov': 40}
    lm['wide_cam'] = {'pos': P(-14.0, -16.0, 78.0), 'target': P(0.0, 2.0, 0.0), 'fov': 50}
    lm['low_cam'] = {'pos': (pos[0] - 14.0, 2.0, pos[2] + 52.0), 'target': P(0.0, 4.0, 0.0), 'fov': 56}
    lm['balcony_up_cam'] = {'pos': P(0.0, _BALC_Y - 26.0, rail_z + 26.0),          # 45 deg up-shot, face readable
                            'target': P(0.0, _BALC_Y + 3.6, rail_z - 0.85), 'fov': 30}
    lm['yard_up_cam'] = {'pos': (pos[0], 2.5, pos[2] + rail_z + 22.0),              # true worm's-eye from a yard
                         'target': P(0.0, _BALC_Y + 3.4, rail_z - 0.85), 'fov': 20}
    bt = bottoms[0]
    side = P(-12.0, 0, 30.0)
    lm['crane_start'] = {'pos': (side[0], 2.5, side[2]), 'target': (bt[0], bt[1] + 10.0, bt[2]), 'fov': 55}
    lm['crane_mid_target'] = tops[0]
    lm['crane_end'] = {'pos': P(-5.0, _BALC_Y + 1.5, rail_z + 22.0), 'target': P(0.0, _BALC_Y + 3.0, rail_z - 1.0),
                       'fov': 40}
    return lm


def crane_cam(lm, k):
    """S05 b1 crane: k 0..1. The camera rises from street level beside the front-left chain anchor to
    the balcony; the aim travels up the chain (anchor -> slab) then settles on the balcony. Eased."""
    k = max(0.0, min(1.0, float(k)))
    e = k * k * (3 - 2 * k)
    a, b = lm['crane_start'], lm['crane_end']
    pos = _lerp(a['pos'], b['pos'], e)
    if e < 0.6:
        tgt = _lerp(a['target'], lm['crane_mid_target'], e / 0.6)
    else:
        tgt = _lerp(lm['crane_mid_target'], b['target'], (e - 0.6) / 0.4)
    return {'pos': tuple(pos), 'target': tuple(tgt), 'fov': _lerp(a['fov'], b['fov'], e)}


# ================================================================ blimp
BL_BLUE = (52, 132, 240)
BL_BLUE_D = (34, 96, 200)
BL_WHITE = (250, 252, 255)
BL_LEN = 44.0
BL_R = 8.5


def _cash_stack(M, pos, rot=(0, 0, 0)):
    F = M @ mat_trs(pos, rot)
    return [_box(F, (1.3, 0.55, 0.7), (0, 0, 0), CASH),
            _box(F, (0.36, 0.6, 0.74), (0, 0, 0), CASH_BAND, bevel=False)]


def _blimp_M(pos, yaw):
    return trans(*pos) @ rot_y(yaw)


def blimp_items(pos, yaw=0, t=0.0, hatch=1.0):
    """Big friendly blue-and-white striped blimp. Nose toward local +X; the gondola's open hatch faces
    local +Z (toward a camera on the +Z side at yaw 0). hatch 0 closed .. 1 open (door folds down)."""
    M = _blimp_M(pos, yaw)
    out = []
    bob = 0.4 * math.sin(t * 1.3)
    E = M @ trans(0, bob, 0)
    # envelope as stacked rounded slices along X (ellipsoid profile), alternating blue / white bands
    n = 7
    half = BL_LEN / 2
    SP = 0.62                      # banded middle spans +-SP*half; the rest are tapered caps
    for i in range(n):
        x0 = -half * SP + i * (BL_LEN * SP) / n
        w = BL_LEN * SP / n
        xc = x0 + w / 2
        u = xc / half
        r = BL_R * math.sqrt(max(0.05, 1 - u * u))
        col = BL_BLUE if i % 2 == 0 else BL_WHITE
        out.append(_rcyl(E, r, w + 0.02, (xc, 0, 0), col, rnd=min(0.6, w * 0.3), rot=(0, 0, 90), seg=24, emit=0.05))
    # nose and tail caps
    xn = half * SP
    rn = BL_R * math.sqrt(max(0.05, 1 - (xn / half) ** 2))
    out.append(_sph(E, 1.0, (xn - 0.2, 0, 0), BL_WHITE, sc=(half - xn + 1.0, rn * 1.0, rn * 1.0)))
    xt = -half * SP
    rt = BL_R * math.sqrt(max(0.05, 1 - (xt / half) ** 2))
    out.append(_sph(E, 1.0, (xt + 0.2, 0, 0), BL_BLUE, sc=(half + xt + 1.6, rt, rt)))
    out.append(_sph(E, 0.9, (xn + (half - xn) * 0.95, 0, 0), BL_BLUE_D))           # nose button
    # fins (tail at -X): top, bottom, left, right
    fx = -half * 0.8
    for ang in (0, 90, 180, 270):
        F = E @ trans(fx, 0, 0) @ rot_x(ang)
        out.append(_box(F, (6.5, 6.0, 0.7), (-1.0, rt * 0.55 + 3.0, 0), BL_BLUE_D, rot=(0, 0, 18)))
        out.append(_box(F, (2.6, 4.6, 0.8), (-3.0, rt * 0.55 + 3.6, 0), BL_WHITE, rot=(0, 0, 18)))
    # gondola under the middle
    gy = -BL_R - 1.6
    G = E @ trans(0, gy, 0)
    out.append(_cyl(E, 0.25, 2.0, (-3.0, -BL_R - 0.1, 0), (200, 206, 220), seg=6))
    out.append(_cyl(E, 0.25, 2.0, (3.0, -BL_R - 0.1, 0), (200, 206, 220), seg=6))
    gw, gh, gd = 11.0, 3.4, 4.6
    out.append(_box(G, (gw, gh, gd), (0, 0, 0), BL_WHITE))
    out.append(_box(G, (gw + 0.3, 0.5, gd + 0.3), (0, -gh / 2 + 0.1, 0), BL_BLUE, emit=0.05))
    out.append(_box(G, (gw + 0.3, 0.4, gd + 0.3), (0, gh / 2 - 0.1, 0), BL_BLUE_D))
    out.append(_sph(G, 1.0, (gw / 2, 0, 0), BL_WHITE, sc=(1.6, gh / 2, gd / 2)))       # rounded nose of gondola
    # windows along the +Z side and the -Z side, plus the hatch opening on +Z
    for sz in (1, -1):
        for xx in (3.4, 4.9, -4.2):
            if sz > 0 and xx < 0:
                continue
            out.append(_box(G, (1.1, 1.1, 0.2), (xx, 0.4, sz * (gd / 2 + 0.02)), (60, 120, 210), emit=0.2, bevel=False))
    hx, hw, hh = -1.6, 4.4, 2.5
    out.append(_box(G, (hw, hh, 0.3), (hx, 0.05, gd / 2 - 0.05), (40, 60, 90), bevel=False))   # dark interior
    out.append(_box(G, (hw + 0.4, 0.3, 0.3), (hx, hh / 2 + 0.2, gd / 2 + 0.05), BL_BLUE_D))
    out.append(_box(G, (0.3, hh + 0.4, 0.3), (hx - hw / 2 - 0.15, 0.05, gd / 2 + 0.05), BL_BLUE_D))
    out.append(_box(G, (0.3, hh + 0.4, 0.3), (hx + hw / 2 + 0.15, 0.05, gd / 2 + 0.05), BL_BLUE_D))
    # hatch door hinged at the bottom edge, folds down/out with hatch
    ang = 100.0 * max(0.0, min(1.0, hatch))
    Hm = G @ trans(hx, -hh / 2 + 0.05, gd / 2 + 0.2) @ rot_x(ang)
    out.append(_box(Hm, (hw, hh, 0.25), (0, hh / 2, 0), BL_BLUE))
    out.append(_box(Hm, (hw - 0.8, hh - 0.8, 0.3), (0, hh / 2, 0.02), BL_WHITE, bevel=False))
    # cash stacks stuffed into the hatch (spilling over the sill)
    if hatch > 0.05:
        rng = random.Random(5)
        for row in range(3):
            for col in range(3):
                xx = hx - 1.3 + col * 1.35 + rng.uniform(-0.1, 0.1)
                yy = -hh / 2 + 0.45 + row * 0.6
                out += _cash_stack(G, (xx, yy, gd / 2 - 0.1 + rng.uniform(0, 0.3)), (rng.uniform(-12, 12), 0, 0))
        for k in range(3):
            out += _cash_stack(G, (hx - 1.0 + k * 1.1, -hh / 2 + 0.25, gd / 2 + 0.75), (rng.uniform(-30, 30), 0, rng.uniform(-8, 8)))
    # propellers at the gondola rear
    for sz in (1, -1):
        P = G @ trans(-gw / 2 - 0.5, 0.3, sz * (gd / 2 + 0.6))
        out.append(_cyl(P, 0.35, 1.2, (0.3, 0, 0), (200, 206, 220), rot=(0, 0, 90), seg=8))
        spin = (t * 900.0) % 360
        for b in (0, 90):
            out.append(_box(P @ rot_x(spin + b), (0.15, 2.6, 0.4), (-0.4, 0, 0), (60, 70, 90)))
    return out


def unproject(cam, px, py, depth, w=1080, h=1920):
    """World point seen at pixel (px, py) of a 1080x1920 frame, `depth` units in front of the camera."""
    from engine import look_at
    pos = np.asarray(cam['pos'], float)
    f = np.asarray(cam['target'], float) - pos
    V = look_at(cam['pos'], cam['target'], roll=cam.get('roll', 0.0))
    Rm = V[:3, :3]                      # rows: right, up, -forward
    t = math.tan(math.radians(cam.get('fov', 40.0)) / 2)
    nx = (px / w) * 2 - 1
    ny = 1 - (py / h) * 2
    d_cam = np.array([nx * t * (w / h), ny * t, -1.0])
    p = pos + Rm.T @ (d_cam * depth)
    return tuple(float(v) for v in p)


def BLIMP(pos, yaw=0):
    """Landmarks. 'raid_cam' is the S09 hatch-raid setup: 3/4 view from the nose side, nose big on the right,
    envelope receding to the left, Milo at the hatch in the subject zone, clear sky upper-left where
    'behind_upper_left' sits (projects to ~x 225, y 330 px; a 5.2 avatar there is ~95 px tall)."""
    pos = tuple(float(v) for v in pos)
    M = _blimp_M(pos, yaw)
    P = lambda x, y, z: _pt(M, (x, y, z))
    gy = -BL_R - 1.6
    lm = {
        'pos': pos,
        'hatch': P(-1.6, gy + 0.2, 4.6 / 2 + 0.9),            # hands grab here (just outside the opening)
        'grab_stand': P(-1.6, gy - 3.6, 4.6 / 2 + 2.3),       # Milo's feet (floating, yaw+180 faces the hatch)
        'gondola': P(0, gy, 0),
        'nose': P(BL_LEN / 2, 0, 0),
        'tail': P(-BL_LEN / 2, 0, 0),
    }
    lm['raid_cam'] = {'pos': P(30.0, gy - 14.0, 24.0), 'target': P(-1.6, gy + 2.7, 3.2), 'fov': 50}
    lm['side_cam'] = {'pos': P(-2.0, gy + 2.0, 62.0), 'target': P(-1.0, gy + 6.0, 0.0), 'fov': 50}
    lm['hatch_cam'] = {'pos': P(2.5, gy + 1.0, 17.0), 'target': P(-1.6, gy - 0.6, 2.0), 'fov': 42}
    lm['below_cam'] = {'pos': P(10.0, gy - 40.0, 26.0), 'target': P(0.0, 0.0, 0.0), 'fov': 55}
    lm['behind_upper_left'] = unproject(lm['raid_cam'], 225, 330, 110.0)
    return lm


# ================================================================ storm cloud
ST_TOP = (128, 140, 186)
ST_MID = (92, 102, 148)
ST_LOW = (66, 74, 116)
BOLT = (255, 250, 170)


def _bolt_points(seed, length):
    rng = random.Random(seed)
    pts = [(0.0, 0.0)]
    y = 0.0
    x = 0.0
    k = 0
    while y > -length:
        y -= rng.uniform(1.6, 2.6)
        x += (1 if k % 2 == 0 else -1) * rng.uniform(1.0, 1.8)
        pts.append((x, max(y, -length)))
        k += 1
    return pts


def storm_cloud_items(pos, t=0.0, zap=0.0, size=1.0, seed=3, bolt_len=14.0):
    """Dark blue-grey angry cloud. pos = base centre. zap 0..1 shows the lightning bolt (and flashes
    the cloud). The bolt starts under the cloud and points straight down, bolt_len*size long."""
    s = float(size)
    zap = max(0.0, min(1.0, float(zap)))
    rng = random.Random(seed)
    M = trans(*pos) @ rot_y(rng.uniform(-20, 20))
    fl = zap * 0.5
    top = _mixc(ST_TOP, (230, 236, 255), fl)
    mid = _mixc(ST_MID, (200, 210, 255), fl * 0.8)
    low = _mixc(ST_LOW, (180, 190, 240), fl * 0.6)
    out = []
    W, D = 15.0 * s, 9.0 * s
    out.append(_rcyl(M, 0.5, 1.0, (0, 0.7 * s, 0), low, rnd=0.45, sc=(W, 1.8 * s, D), emit=0.1 + fl))
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.2
        r = rng.uniform(2.2, 3.0) * s
        out.append(_sph(M, r, (math.cos(a) * W * 0.33, 1.8 * s, math.sin(a) * D * 0.3), mid, sc=(1.15, 0.8, 1),
                        emit=0.1 + fl))
    for i in range(4):
        x = (i - 1.5) * W * 0.18 + rng.uniform(-0.6, 0.6) * s
        out.append(_sph(M, rng.uniform(2.8, 3.4) * s, (x, 3.4 * s, rng.uniform(-0.8, 0.8) * s), top,
                        sc=(1, 0.85, 1), emit=0.12 + fl))
    out.append(_sph(M, 3.2 * s, (rng.uniform(-1, 1) * s, 5.0 * s, 0), top, emit=0.12 + fl))
    # angry brow ridge: two dark tilted slabs on the front, reads as a scowl from the front
    for sx in (-1, 1):
        out.append(_box(M, (4.0 * s, 0.9 * s, 1.0 * s), (sx * 2.6 * s, 3.6 * s, D * 0.42), (46, 52, 86),
                        rot=(0, 0, -sx * 16)))
    # rain streaks (pale blue, falling, looping)
    for i in range(16):
        rx = rng.uniform(-W * 0.4, W * 0.4)
        rz = rng.uniform(-D * 0.35, D * 0.35)
        ph = (rng.random() + t * 1.6) % 1.0
        yy = -ph * 10.0 * s
        out.append(_box(M, (0.12, 1.4, 0.12), (rx, yy, rz), (170, 200, 255), bevel=False, alpha=0.6,
                        rot=(0, 0, 8), cast=False))
    if zap > 0.01:
        pts = _bolt_points(seed * 31 + 7, bolt_len * s)
        for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
            a = (M[0, 3] + 0, 0, 0)
            A, L = _align(_pt(M, (x0, y0, D * 0.15)), _pt(M, (x1, y1, D * 0.15)))
            out.append(_it('box', A @ trans(0, L / 2, 0), BOLT, 1.0, size=(0.95 * s, L + 0.5 * s, 0.95 * s),
                           bevel=False, unlit=True, alpha=zap, cast=False))
            out.append(_it('box', A @ trans(0, L / 2, 0), WHITE, 1.0, size=(0.4 * s, L + 0.3 * s, 1.05 * s),
                           bevel=False, unlit=True, alpha=zap, cast=False))
        mid_pt = pts[len(pts) // 2]
        out.append(_glow_bb(_pt(M, (mid_pt[0], mid_pt[1], D * 0.2)), 9 * s, (255, 245, 170), alpha=0.5 * zap,
                            key='bolt'))
        end = pts[-1]
        out.append(_glow_bb(_pt(M, (end[0], end[1], D * 0.2)), 4 * s, (255, 255, 220), alpha=0.8 * zap, key='bolt_end'))
    return out


def storm_bolt_tip(pos, size=1.0, seed=3, bolt_len=14.0):
    """World point at the lower end of the storm cloud's bolt (same args as storm_cloud_items)."""
    rng = random.Random(seed)
    M = trans(*pos) @ rot_y(rng.uniform(-20, 20))
    pts = _bolt_points(seed * 31 + 7, bolt_len * float(size))
    return _pt(M, (pts[-1][0], pts[-1][1], 9.0 * size * 0.15))


# ================================================================ golden cloud island
ISL_TOP = (255, 192, 58)
ISL_HI = (255, 206, 92)
ISL_RIM = (255, 198, 100)
ISL_MID = (246, 170, 92)
ISL_LOW = (255, 190, 112)
ISL_DEEP = (255, 184, 118)
ISL_R = 13.0


def _island_static(pos):
    key = ('island', tuple(round(float(v), 3) for v in pos))
    if key in _CACHE:
        return _CACHE[key]
    M = trans(*pos)
    rng = random.Random(11)
    out = []
    # walkable top: flat rounded disc, top exactly at local y=0 (flat radius ~12)
    out.append(_rcyl(M, ISL_R, 2.0, (0, -1.0, 0), ISL_TOP, rnd=0.9, seg=32, emit=0.38))
    # rim puffs (outside the walking radius)
    n = 16
    for i in range(n):
        a = 2 * math.pi * i / n + rng.uniform(-0.08, 0.08)
        r = rng.uniform(1.7, 2.5)
        R = ISL_R - 0.2
        out.append(_sph(M, r, (math.cos(a) * R, -0.9 + rng.uniform(-0.3, 0.3), math.sin(a) * R), ISL_RIM,
                        sc=(1.15, 0.8, 1.15), emit=0.3))
    # underside: flat cloud base (reads as a cloud from below) with scalloped lobes around it
    out.append(_rcyl(M, 11.8, 3.0, (0, -3.4, 0), ISL_MID, rnd=1.2, seg=28, emit=0.12))
    for i in range(10):
        a = 2 * math.pi * (i + 0.5) / 10 + rng.uniform(-0.08, 0.08)
        out.append(_sph(M, rng.uniform(3.4, 4.2), (math.cos(a) * 10.8, -2.9 + rng.uniform(-0.4, 0.4), math.sin(a) * 10.8),
                        ISL_MID if i % 2 else ISL_RIM, sc=(1.25, 0.55, 1.25), emit=0.12))
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.25
        out.append(_sph(M, rng.uniform(3.4, 3.9), (math.cos(a) * 6.4, -5.0 + rng.uniform(-0.3, 0.3), math.sin(a) * 6.4),
                        ISL_LOW, sc=(1.35, 0.45, 1.35), emit=0.2))
    out.append(_rcyl(M, 5.5, 1.4, (0.4, -5.4, -0.3), ISL_DEEP, rnd=0.6, seg=20, emit=0.25))
    # vault pedestal: puffier cloud in the centre-back
    vx, vz = 0.0, -3.0
    out.append(_rcyl(M, 2.6, 1.2, (vx, 0.0, vz), ISL_HI, rnd=0.55, seg=24, emit=0.25))
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.4
        out.append(_sph(M, 0.95, (vx + math.cos(a) * 2.6, 0.15, vz + math.sin(a) * 2.6), ISL_RIM, emit=0.22))
    # a few detached golden wisps drifting off the rim
    for (x, y, z, s, sd) in [(-19.0, -4.0, 6.0, 0.55, 1), (20.0, -2.0, -4.0, 0.6, 2), (-14.0, -8.0, -14.0, 0.7, 3),
                             (16.0, -9.0, 12.0, 0.5, 4)]:
        out += cloud(_pt(M, (x, y, z)), s, seed=200 + sd, tint=GOLD_TINT, emit=0.2)
    _CACHE[key] = out
    return out


def _island_rays(pos, t, strength=1.0):
    """Fan of soft additive beams rising from behind the vault spot (back hemisphere), plus a halo."""
    M = trans(*pos)
    out = []
    base = (0.0, 0.4, -4.6)
    img = _beam_img((255, 232, 160))
    n = 9
    for i in range(n):
        u = i / (n - 1) - 0.5                  # -0.5 .. 0.5
        spread = u * 110.0                     # sideways fan (deg)
        tilt = 10.0 + 22.0 * abs(u) * 2        # lean outward more at the sides
        back = -12.0 - 8.0 * ((i * 7) % 3)     # lean away from the front
        pulse = (0.15 + 0.06 * math.sin(t * 1.7 + i * 1.3)) * strength
        H = 44.0 + 14 * ((i * 37) % 5) / 4.0
        Wd = 3.4 + 1.4 * (i % 3)
        for yaw in (0.0, 90.0):
            F = M @ trans(*base) @ rot_z(-spread * 0.5 - math.copysign(tilt, u) * 0.3) @ rot_x(back) @ rot_y(yaw)
            out.append({'kind': 'quad', 'size': (Wd, H), 'img': img, 'tex_key': ('sky_beam',),
                        'm': F @ trans(0, H / 2, 0), 'blend': 'add', 'unlit': True, 'emit': 1.0, 'cast': False,
                        'alpha': pulse, 'color': (255, 232, 160)})
    out.append(_glow_bb(_pt(M, (0.0, 2.0, -3.6)), 9.0, (255, 226, 140), alpha=0.3 * strength, key='vault'))
    return out


def island_halo(pos=(0, 400, 0), size=90.0, alpha=0.5):
    """Big soft additive glow sprite centred on the island: use for distant views (S10 from below/from town)
    so the island reads radiant against the sky. Do not use in close-ups."""
    return [_glow_bb(pos, size, (255, 210, 120), alpha=alpha, key='island_halo')]


def island_items(pos=(0, 400, 0), rays=True, t=0.0, ray_strength=1.0):
    """Golden cloud island at the edge of space. Walkable flat top at pos[1] (local y=0), radius ~12
    flat (26 across with the rim puffs). The vault is NOT included: place props.prop('vault') at
    ISLAND(pos)['vault_spot']. ray_strength: 1 for shots on/near the island, ~2.5 for distant views
    (S10 from below / from town, together with island_halo(pos))."""
    out = list(_island_static(tuple(float(v) for v in pos)))
    if rays:
        out += _island_rays(pos, t, ray_strength)
    return out


def ISLAND(pos=(0, 400, 0)):
    pos = tuple(float(v) for v in pos)
    P = lambda x, y, z: (pos[0] + x, pos[1] + y, pos[2] + z)
    lm = {
        'pos': pos,
        'surface_y': pos[1],
        'radius': ISL_R,
        'walk_radius': 10.5,
        'vault_spot': P(0.0, 0.6, -3.0),       # top of the puffy pedestal (vault base centre)
        'vince_land': P(-5.8, 0.0, 1.5),
        'milo_land': P(5.8, 0.0, 1.5),
        'edge': P(9.5, 0.0, 6.0),              # rim point to drift off from (+X/+Z front-right)
        'kevin_path_a': P(4.6, 0.0, 3.6),      # by Milo's fallen backpack
        'kevin_path_b': P(-4.7, 0.0, 2.6),     # at Vince's right boot
        'beam_base': P(0.0, 0.4, -4.6),
    }
    lm['wide'] = {'pos': P(0.8, 12.5, 44.0), 'target': P(0.8, 2.2, -1.0), 'fov': 46}
    lm['low_boots'] = {'pos': P(0.4, 0.6, 9.5), 'target': P(-5.3, 1.0, 2.0), 'fov': 46}
    lm['up_into_space'] = {'pos': P(0.0, 1.2, 12.0), 'target': P(0.0, 40.0, -10.0), 'fov': 62}
    lm['from_below'] = {'pos': P(0.0, -95.0, 175.0), 'target': P(0.0, 10.0, -3.0), 'fov': 30}
    lm['from_town'] = {'pos': (pos[0], 3.0, pos[2] + 360.0), 'target': P(0.0, 8.0, 0.0), 'fov': 14}
    return lm


# ================================================================ moon
MOON_C = (236, 240, 255)
MOON_CR = (204, 212, 240)
MOON_RIM = (250, 252, 255)


def moon_items(pos, radius, phase='full', toward=(0, 0, 1)):
    """Chunky moon. phase 'full' (cool white, craters, soft halo), 'crescent' (chunky arc of spheres),
    'day' (pale blue-white moon for blue skies; opaque, low glow). Craters face `toward` (the camera side)."""
    R = float(radius)
    pos = tuple(float(v) for v in pos)
    out = []
    if phase == 'crescent':
        n = 13
        for i in range(n):
            u = i / (n - 1)
            a = math.radians(-120 + 240 * u)
            rr = R * (0.1 + 0.26 * math.sin(math.pi * u) ** 0.8)
            p = (pos[0] - math.cos(a) * R * 0.72 + R * 0.15, pos[1] + math.sin(a) * R * 0.72, pos[2])
            out.append(_it('sphere', trans(*p), MOON_C, 0.4, radius=rr))
        out.append(_glow_bb(pos, R * 2.6, (200, 215, 255), alpha=0.25, key='moon'))
        return out
    day = phase == 'day'
    col = (230, 240, 255) if day else MOON_C
    em = 0.45 if day else 0.38
    out.append(_it('sphere', trans(*pos), col, em, radius=R))
    f = np.asarray(toward, float)
    f /= np.linalg.norm(f)
    ref = np.array([0, 1.0, 0]) if abs(f[1]) < 0.9 else np.array([1.0, 0, 0])
    ex_ = np.cross(ref, f)
    ex_ /= np.linalg.norm(ex_)
    ey = np.cross(f, ex_)
    crc = (210, 224, 250) if day else (186, 196, 232)
    rimc = (226, 238, 255) if day else MOON_RIM
    for (u, v, cr) in [(-0.35, 0.3, 0.24), (0.3, 0.42, 0.15), (0.12, -0.25, 0.2), (-0.45, -0.32, 0.12),
                       (0.48, -0.05, 0.12), (-0.05, 0.62, 0.09), (0.28, -0.6, 0.1)]:
        w = math.sqrt(max(0.0, 1 - u * u - v * v))
        nrm = ex_ * u + ey * v + f * w
        c = np.asarray(pos) + nrm * R * 0.99
        A, _ = _align(tuple(c - nrm), tuple(c))
        out.append(_it('cyl', A @ trans(0, -0.01 * R, 0), rimc, em, radius=cr * R * 1.2, height=0.08 * R, segments=16))
        out.append(_it('cyl', A, crc, em * 0.5, radius=cr * R, height=0.1 * R, segments=16))
    out.append(_glow_bb(pos, R * (2.6 if not day else 2.3), (200, 215, 255) if not day else (240, 248, 255),
                        alpha=0.4 if not day else 0.18, key='moon' if not day else 'moonday'))
    return out


def moon_rider(pos, radius, toward=(0, 0, 1)):
    """World point (feet of a tiny floating figure) just in front of the moon's lit face, slightly
    left of and below centre so the figure silhouettes against the bright disc."""
    f = np.asarray(toward, float)
    f /= np.linalg.norm(f)
    R = float(radius)
    p = np.asarray(pos, float) + f * R * 1.25 + np.array([-0.18 * R, -0.35 * R, 0.0])
    return tuple(float(v) for v in p)


# ================================================================ standard world recipe
STANDARD_WORLD = {
    'cloud_layers_town': [dict(y=32, seed=1, area=(-160, 160, -220, -40), n=14),
                          dict(y=58, seed=2, area=(-200, 200, -300, -60), n=18),
                          dict(y=85, seed=3, area=(-260, 260, -380, -80), n=18, size=(1.4, 2.4))],
    'cloud_layers_gold': [dict(y=160, seed=4, area=(-200, 200, -200, 200), n=22, tint=GOLD_TINT, size=(1.4, 2.6)),
                          dict(y=250, seed=5, area=(-200, 200, -200, 200), n=20, tint=GOLD_TINT, size=(1.6, 3.0))],
    'mansion_pos': (30, 45, -40),
    'island_pos': (0, 400, 0),
    'loot_center': (0, 40, -30),
    'loot_size': (60, 25, 30),
    'blimp_pos': (0, 75, -30),
    'storm_pos': (-25, 60, -10),
    'moon_night': ((-30, 140, -260), 18),     # S03 b3 (pos, radius); camera ~125 units from the moon -> 110 px rider
    'moon_day': ((40, 160, -300), 18),        # S17 b4
}


def sky_for_height(y, base='gold'):
    """Sky for the vertical journey: base 'gold' blends GOLD -> SPACE from y 150 to 400;
    base 'day' blends DAY -> GOLD from y 90 to 250 (use for S17 b1 falling)."""
    if base == 'day':
        return mix(SKY_DAY, SKY_GOLD, (y - 90.0) / 160.0)
    return mix(SKY_GOLD, SKY_SPACE, (y - 150.0) / 250.0)
