"""set_storm.py - the purple STORM WALL closing in on the town, the storm / twilight looks, and the collapsing
toy apartment TOWER with its golden chest rain.  Owner: STORM agent.

CONTRACT (names fixed by briefs/BRIEF.md)
    STORM_X = 34.0
    wall_x(z) -> x                       the wall's ground line (gentle static wave, x 33.2..35.0 near the street)
    inside(xyz) -> bool                  True when the point is inside the storm (x > wall_x(z))
    storm_items(t, cam=None) -> [items]  the wall: towering (75 tall, fades out above ~55) translucent violet /
                                         magenta curtain along Z (z -130..130), 3 translucent layers (a static
                                         veil + two swirl-band layers drifting in opposite directions), slowly
                                         turning spiral swirls, a bright glowing rim + glow line at the ground,
                                         rising wisps and floating square motes.  Pure function of (t, cam).
                                         cam (optional, the frame's camera dict) only moves the WINDOW where the
                                         small motes / wisps are generated (world-anchored lattice, faded at the
                                         window edge: no sliding, no popping).  116-120 items.
    storm_look(k=1.0, center=None, radius=30) -> look dict   inside-the-storm day (k = tint 0..1 over 'day')
    twilight_look(center=None, radius=30) -> look dict       S07-S09 twilight near the wall
    STORM      landmarks (world xyz, y = standing surface) + STORM['yaw'][name]
    CAMS       suggested cameras {'pos','target','fov'}
    tower_items(k, t=0.0) -> [items]     apartment tower, k 0 standing .. 1 collapsed rubble (k > 1 ok: dust fades)
    chest_rain(k, t, n=24, seed=5, detail='kit') -> [items]   golden chests flying out of the tower onto the
                                         street ('cheap' = 7-box look-alike chest, ~5x fewer items)
    chest_state(k, i, seed=5) -> (M, visible, landed_since)    per-chest world matrix (for custom props)
    TOWER      {'pos','height','size','street_spot','yaw','cam', ...}
    tower_time(k) -> seconds;  TOWER_SECONDS = 1.5  (k=1 is 1.5 s after the start of the tilt)

LOOKS / WHERE
    S01 (inside the storm, day):  **look('storm', center=STORM['guy'])**  (= storm_look(1.0, ...)).
    S03 b1 tower (outside, day):  look('day', center=TOWER['street_spot'], radius=40)
    S03 b2 neighbour lawn (outside, day): look('day', ...) + storm_items(t, cam) as the looming backdrop.
    S07-S09 (storm edge, twilight): **look('twilight', center=...)** (= twilight_look(...)).
    Always add storm_items(t, cam) to frames where the wall can be in view (it is cheap); it does not cast.

THE WALL (technique)
    Curtain quads are 'decal': True translucent quads: they blend but never write depth, so glows, holograms
    and fx behind the wall still show through it, and things in front are never clipped by it.  Each layer is a
    chain of chords on the wall curve (no seams).  The swirl bands use horizontally periodic textures and slide
    along the curve by exactly whole periods: seamless and pop-free for any t.  Motes / wisps live on a world
    lattice (one numpy RNG per lattice cell, seeded (seed, cell)), each with a fade-in / fade-out life cycle.

STANDING (pose = {'pos': STORM[name], 'yaw': STORM['yaw'][name]}); yaw 90 faces +X, -90 faces -X.
    guy         S01: "that guy" (blondie) stands on the road inside the storm, facing the chest (3/4 to hook cam)
    guy_chest   the golden chest he smashes (prop origin = bottom centre), rot=(STORM['yaw']['guy_chest'],0,0)
    jumped      centre of his squad's fight dust-cloud, ~7 behind him (still inside the storm)
    jumped_spots 3 stand / launch points around 'jumped' (stu1, stu5, stu8)
    edge_street S07: Milo on the road just outside the wall, facing the camera (-X)
    edge_squad  3 spots for carry1 / stu6 / stu10 (same row, other side of the frame), facing -X
    edge_helmets 3 ground points where each teammate's helmet drops (in front of each edge_squad spot)
    alley       S08/S09: the rusty chest spot on the far-side sidewalk at the wall's foot (chest origin)
    alley_trash the trash can (origin bottom centre) just behind the chest (wall side), dressing only
    alley_milo  Milo standing behind Kevin, looking down at him (S09 b2: yaw STORM['yaw']['alley_milo_reverse'])
    alley_kevin_from  Kevin's start point on the sidewalk; he waddles along +X (yaw 90) to 'alley_kevin_hit'
    alley_kevin_hit   Kevin's pos when his head bonks the chest (head front touches the chest side)
    alley_token where the token floats after the pop (in front of Milo's chest in alley_reverse; coin scale ~1.6)
    lawn        S03 b2 neighbour stand point for CAMS['lawn_backdrop']
    For alley_pop give Kevin head_yaw ~ +50 (turns his face toward the road-side camera).
"""
import math

import numpy as np
from PIL import Image

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m

STORM_X = 34.0
Z0, Z1 = -130.0, 130.0          # wall extent along Z
WALL_H = 75.0                   # curtain quad height (alpha fades out from ~55)
SEG = 20.0                      # chord length of the curtain layers

# ------------------------------------------------------------------ palette (toy-bright violet / magenta)
VIOLET = (150, 70, 240)
VIOLET_DEEP = (112, 48, 214)
MAGENTA = (236, 84, 226)
PINK_HOT = (255, 120, 236)
LILAC = (236, 186, 255)
WHITE_PINK = (255, 222, 255)


def _c(col):
    return tuple(int(max(0, min(255, round(v)))) for v in col[:3])


def _mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b))


# ------------------------------------------------------------------ wall curve
def wall_x(z):
    """x of the wall's ground line at z (static gentle wave; ~33.3..35.0 across the town)."""
    z = float(z)
    return STORM_X + 0.75 * math.sin(z * 0.045 + 0.6) + 0.4 * math.sin(z * 0.11 + 1.7)


def inside(p):
    return float(p[0]) > wall_x(float(p[2]))


def _wall_pt(z, off=0.0):
    """Point on the wall line at z, pushed `off` toward +X (inside)."""
    return np.array([wall_x(z) + off, 0.0, float(z)])


def _chord_m(z_a, z_b, off, y_c, roll=0.0):
    """Rotation+translation of a quad spanning the chord z_a..z_b (x on the curve + off), centred at height y_c.
    Local X runs along the chord (toward +Z), local Y up, local Z = normal (toward -X, the outside)."""
    a, b = _wall_pt(z_a, off), _wall_pt(z_b, off)
    d = b - a
    L = float(np.linalg.norm(d))
    X = d / L
    Y = np.array([0.0, 1.0, 0.0])
    Zn = np.cross(X, Y)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = X, Y, Zn
    M[:3, 3] = (a + b) / 2 + Y * y_c
    if roll:
        M = M @ rot_z(roll)
    return M, L


# ------------------------------------------------------------------ textures (numpy, cached)
_TEX = {}


def _grid(W, H):
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    u = (xx + 0.5) / W              # 0..1 left -> right
    hb = 1.0 - (yy + 0.5) / H       # 0 bottom .. 1 top
    return u, hb


def _ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


PAD = 1.0 / 16.0               # transparent rows added below a wall texture (fraction of its content height):
                                # the quad reaches that far below ground, so REPEAT-wrap bilinear / mip bleeding
                                # never draws the bright foot row as a thin line along the quad's top edge


def _rgba(rgb, a, pad=False):
    a = np.array(a, float)
    if pad:
        a[0, :] = 0.0                                   # clean top row
    arr = np.dstack([np.clip(rgb, 0, 255), np.clip(a * 255.0, 0, 255)]).astype(np.uint8)
    if pad:
        H, W = arr.shape[:2]
        pb = int(round(H * PAD))
        arr = np.concatenate([arr, np.zeros((pb, W, 4), np.uint8)], axis=0)
        arr[-pb:, :, :3] = arr[-pb - 1, :, :3]
    return Image.fromarray(arr, 'RGBA')


def _vquad(za, zb, off, y0, hc, img, key, alpha, **kw):
    """Vertical wall quad on the chord za..zb whose texture CONTENT spans y0..y0+hc (padded texture: the quad
    extends hc*PAD below y0)."""
    total = hc * (1.0 + PAD)
    M, L = _chord_m(za, zb, off, y0 - hc * PAD + total / 2)
    return _quad(M, (L, total), img, key, alpha, **kw)


def _tex_veil():
    """Static base curtain: hot magenta at the foot, violet body, billowing soft top. Periodic in u."""
    if 'veil' in _TEX:
        return _TEX['veil']
    W, H = 256, 512
    u, hb = _grid(W, H)
    tp = 2 * math.pi
    top = 0.74 + 0.05 * np.sin(tp * 2 * u + 0.4) + 0.03 * np.sin(tp * 5 * u + 1.3)
    a = 0.60 - 0.20 * _ss(0.0, 0.55, hb)
    a = a + 0.20 * np.exp(-hb / 0.035)                     # dense glowing foot
    a = a * (1.0 - _ss(top - 0.2, top, hb))
    # slow vertical folds (curtain pleats)
    fold = 0.5 + 0.5 * np.sin(tp * 3 * u + 1.2 * np.sin(tp * u) + hb * 2.0)
    a = a * (0.8 + 0.25 * fold)
    k = _ss(0.0, 0.45, hb)[..., None]
    base = np.array(MAGENTA, float) * (1 - k) + np.array(VIOLET, float) * k
    top_k = _ss(0.45, 0.8, hb)[..., None]
    base = base * (1 - top_k) + np.array((150, 96, 250), float) * top_k
    base = base * (0.8 + 0.3 * fold[..., None])
    foot = np.exp(-hb / 0.02)[..., None]
    base = base * (1 - foot) + np.array(PINK_HOT, float) * foot
    _TEX['veil'] = _rgba(base, a, pad=True)
    return _TEX['veil']


def _tex_bands(kind):
    """Swirling diagonal streak bands (periodic in u). kind 'a' leans right, 'b' leans left."""
    key = ('bands', kind)
    if key in _TEX:
        return _TEX[key]
    W, H = 256, 512
    u, hb = _grid(W, H)
    tp = 2 * math.pi
    if kind == 'a':
        ph = tp * (2 * u + 1.6 * hb) + 1.4 * np.sin(tp * (u - 0.8 * hb))
        col_a, col_b = LILAC, PINK_HOT
    else:
        ph = tp * (3 * u - 2.2 * hb) + 1.1 * np.sin(tp * (2 * u + 0.6 * hb) + 0.7)
        col_a, col_b = (200, 150, 255), MAGENTA
    f = 0.5 + 0.5 * np.sin(ph)
    streak = _ss(0.55, 0.95, f)
    fine = 0.5 + 0.5 * np.sin(ph * 3 + 0.5)
    a = (0.62 * streak + 0.15 * fine * streak)
    env = (1.0 - _ss(0.5, 0.78, hb)) * (0.55 + 0.45 * _ss(0.0, 0.12, hb))
    a = a * env
    k = _ss(0.6, 1.0, f)[..., None]
    rgb = np.array(col_b, float) * (1 - k) + np.array(col_a, float) * k
    core = _ss(0.9, 1.0, f)[..., None]
    rgb = rgb * (1 - core) + np.array(WHITE_PINK, float) * core
    _TEX[key] = _rgba(rgb, a, pad=True)
    return _TEX[key]


def _tex_rim():
    """Additive glow sheet at the ground line: white-pink core at the bottom fading up. Periodic in u."""
    if 'rim' in _TEX:
        return _TEX['rim']
    W, H = 128, 128
    u, hb = _grid(W, H)
    tp = 2 * math.pi
    flick = 0.8 + 0.2 * np.sin(tp * 4 * u) * np.sin(tp * 7 * u + 1.0)
    a = (np.exp(-hb / 0.22) * 0.9 + np.exp(-hb / 0.05) * 0.6) * flick
    a = a * (1 - _ss(0.8, 1.0, hb))
    k = np.exp(-hb / 0.12)[..., None]
    rgb = np.array(PINK_HOT, float) * (1 - k) + np.array(WHITE_PINK, float) * k
    _TEX['rim'] = _rgba(rgb, np.clip(a, 0, 1), pad=True)
    return _TEX['rim']


def _tex_line():
    """Ground glow line (horizontal quad): bright across the centre, soft sides. Periodic in u."""
    if 'line' in _TEX:
        return _TEX['line']
    W, H = 64, 64
    u, hb = _grid(W, H)
    v = (hb - 0.5) * 2
    a = np.exp(-(v / 0.32) ** 2) * 0.85 + np.exp(-(v / 0.08) ** 2) * 0.5
    k = np.exp(-(v / 0.15) ** 2)[..., None]
    rgb = np.array(MAGENTA, float) * (1 - k) + np.array(WHITE_PINK, float) * k
    _TEX['line'] = _rgba(rgb, np.clip(a, 0, 1))
    return _TEX['line']


def _tex_spiral():
    """Additive 3-arm swirl disc."""
    if 'spiral' in _TEX:
        return _TEX['spiral']
    N = 256
    yy, xx = np.mgrid[0:N, 0:N].astype(float)
    x = (xx + 0.5) / N * 2 - 1
    y = (yy + 0.5) / N * 2 - 1
    r = np.sqrt(x * x + y * y)
    th = np.arctan2(y, x)
    s = 0.5 + 0.5 * np.cos(3 * (th - 3.2 * np.log(r + 0.08)))
    arms = _ss(0.55, 0.95, s)
    env = _ss(0.05, 0.3, r) * (1 - _ss(0.6, 1.0, r))
    a = arms * env * 0.9
    k = (1 - _ss(0.2, 0.9, r))[..., None]
    rgb = np.array(PINK_HOT, float) * (1 - k) + np.array(WHITE_PINK, float) * k
    _TEX['spiral'] = _rgba(rgb, a)
    return _TEX['spiral']


def _tex_wisp():
    """Soft S-curved smoke ribbon (taller than wide), transparent ends."""
    if 'wisp' in _TEX:
        return _TEX['wisp']
    W, H = 64, 256
    u, hb = _grid(W, H)
    tp = 2 * math.pi
    xc = 0.5 + 0.2 * np.sin(tp * hb * 1.1 + 0.3)
    wdt = 0.07 + 0.08 * np.sin(math.pi * hb)
    a = np.exp(-((u - xc) / wdt) ** 2) * np.sin(math.pi * hb) ** 1.3
    a = a * _ss(0.0, 0.2, u) * _ss(0.0, 0.2, 1.0 - u)       # no hard quad edges
    rgb = np.zeros(u.shape + (3,)) + np.array(LILAC, float)
    _TEX['wisp'] = _rgba(rgb, a * 0.9)
    return _TEX['wisp']


def _tex_mote():
    """Soft glowing square."""
    if 'mote' in _TEX:
        return _TEX['mote']
    N = 64
    yy, xx = np.mgrid[0:N, 0:N].astype(float)
    x = (xx + 0.5) / N * 2 - 1
    y = (yy + 0.5) / N * 2 - 1
    m = np.maximum(np.abs(x), np.abs(y))
    r = np.sqrt(x * x + y * y)
    sq = 1 - _ss(0.42, 0.52, m)
    halo = np.clip(1 - r, 0, 1) ** 2 * 0.45
    a = np.clip(sq + halo, 0, 1)
    k = (1 - _ss(0.0, 0.5, m))[..., None]
    rgb = np.array(PINK_HOT, float) * (1 - k) + np.array(WHITE_PINK, float) * k
    _TEX['mote'] = _rgba(rgb, a)
    return _TEX['mote']


# ------------------------------------------------------------------ the wall
def _quad(M, size, img, key, alpha, decal=False, add=False, emit=0.0):
    it = {'kind': 'quad', 'size': size, 'img': img, 'tex_key': ('storm', key), 'm': M, 'unlit': True,
          'cast': False, 'alpha': float(alpha)}
    if decal:
        it['decal'] = True
    if add:
        it['blend'] = 'add'
    if emit:
        it['emit'] = float(emit)
    return it


_STATIC = {}


def _static_wall():
    """Static veil + ground rim + ground glow line (cached). Returned items are shared: never mutate."""
    if 'wall' in _STATIC:
        return _STATIC['wall']
    out = []
    n = int(round((Z1 - Z0) / SEG))
    veil = _tex_veil()
    rim = _tex_rim()
    line = _tex_line()
    for j in range(n):
        za, zb = Z0 + j * SEG, Z0 + (j + 1) * SEG
        out.append(_vquad(za, zb, 0.9, 0.0, WALL_H, veil, 'veil', 1.0, decal=True, emit=0.08))
        out.append(_vquad(za, zb, 0.0, 0.0, 7.2, rim, 'rim', 0.7, add=True))
        M, L = _chord_m(za, zb, 0.0, 0.0)
        M = M @ trans(0, 0.14, 0) @ rot_x(-90)
        out.append(_quad(M, (L, 3.4), line, 'line', 0.9, add=True))
    _STATIC['wall'] = out
    return out


def _focus_z(cam):
    """z on the wall the camera is looking at (or nearest to), for the mote / wisp window."""
    if not cam:
        return 7.0
    p = np.asarray(cam['pos'], float)
    tg = np.asarray(cam.get('target', p + np.array([1.0, 0, 0])), float)
    d = tg - p
    z = None
    if abs(d[0]) > 1e-4:
        s = (STORM_X - p[0]) / d[0]
        if s > 0:
            z = p[2] + s * d[2]
            z = max(p[2] - 45.0, min(p[2] + 45.0, z))
    if z is None:
        dz = d[2] / max(1e-6, math.hypot(d[0], d[2]))
        z = p[2] + dz * 18.0
    return max(Z0 + 12, min(Z1 - 12, float(z)))


def _cell_params(kind, j, n_draw):
    key = (kind, j)
    hit = _CELL.get(key)
    if hit is None:
        rng = np.random.default_rng([{'mote': 11, 'wisp': 23}[kind], j + 100000])
        hit = rng.random(n_draw)
        _CELL[key] = hit
    return hit


_CELL = {}


def _window_fade(z, zc, half):
    d = abs(z - zc) / half
    return float(max(0.0, min(1.0, (1.0 - d) / 0.3)))


def storm_items(t, cam=None):
    """The storm wall at time t (seconds). Fresh list each call (static parts are shared dicts: do not mutate)."""
    t = float(t)
    out = list(_static_wall())
    # --- two swirl-band layers drifting along the curve in opposite directions (whole-period wrap = seamless)
    for kind, off, speed, alpha, emit in (('a', -0.4, 1.7, 0.85, 0.25), ('b', 1.9, -1.05, 0.8, 0.2)):
        img = _tex_bands(kind)
        o = (speed * t) % SEG
        n = int(round((Z1 - Z0) / SEG))
        for j in range(-1, n):
            za = Z0 + j * SEG + o
            zb = za + SEG
            if zb <= Z0 or za >= Z1:
                continue
            out.append(_vquad(za, zb, off, 0.0, WALL_H * 0.88, img, 'bands_' + kind, alpha, decal=True, emit=emit))
    # --- slowly turning spiral swirls in the wall plane (world-fixed along z)
    spi = _tex_spiral()
    for j in range(12):
        zc = Z0 + 11.0 + j * 21.5
        y = 16.0 + 14.0 * ((j * 7) % 5) / 4.0
        r = 9.0 + 3.0 * ((j * 3) % 4)
        spin = (11.0 + 3.0 * (j % 3)) * (1 if j % 2 == 0 else -1)
        M, L = _chord_m(zc - 1.0, zc + 1.0, 0.5 if j % 2 else 1.4, y, roll=spin * t + 37.0 * j)
        out.append(_quad(M, (2 * r, 2 * r), spi, 'spiral', 0.22 + 0.06 * (j % 2), add=True))
    # --- rising wisps + floating square motes around the focus point (world lattice, fading life cycles)
    zc = _focus_z(cam)
    wisp = _tex_wisp()
    half = 34.0
    step = 5.0
    for j in range(int(math.floor((zc - half) / step)), int(math.ceil((zc + half) / step)) + 1):
        z = j * step
        wf = _window_fade(z, zc, half)
        if wf <= 0.0:
            continue
        r = _cell_params('wisp', j, 6)
        period = 5.0 + 3.0 * r[0]
        ph = (t / period + r[1]) % 1.0
        a = math.sin(math.pi * ph) ** 1.5 * wf
        if a < 0.02:
            continue
        side = -1.6 if r[2] < 0.5 else 1.8
        zz = z + (r[3] - 0.5) * step * 0.8
        y = 2.0 + 26.0 * ph + 10.0 * r[4]
        h = 9.0 + 6.0 * r[5]
        M, L = _chord_m(zz - 0.5, zz + 0.5, side, y, roll=(r[4] - 0.5) * 50.0)
        out.append(_quad(M, (h * 0.32, h), wisp, 'wisp', 0.55 * a, add=True))
    mote = _tex_mote()
    half = 26.0
    step = 1.9
    for j in range(int(math.floor((zc - half) / step)), int(math.ceil((zc + half) / step)) + 1):
        z = j * step
        wf = _window_fade(z, zc, half)
        if wf <= 0.0:
            continue
        r = _cell_params('mote', j, 7)
        period = 4.0 + 3.0 * r[0]
        ph = (t / period + r[1]) % 1.0
        a = math.sin(math.pi * ph) ** 1.2 * wf
        if a < 0.03:
            continue
        x = wall_x(z) + (r[2] - 0.45) * 9.0
        y = 0.6 + 9.0 * ph + 4.0 * r[3]
        zz = z + 0.9 * math.sin(2 * math.pi * ph + 6.0 * r[4])
        s = 0.28 + 0.42 * r[5]
        out.append({'kind': 'quad', 'billboard': True, 'pos': (x, y, zz), 'size': s, 'img': mote,
                    'tex_key': ('storm', 'mote'), 'unlit': True, 'cast': False, 'alpha': 0.9 * a,
                    'blend': 'add', 'roll': 40.0 * t * (1 if r[6] < 0.5 else -1) + 90 * r[6]})
    return out


# ------------------------------------------------------------------ looks
def _blend(a, b, k):
    import set_sky as S
    return S.mix(a, b, k)


def storm_look(k=1.0, center=None, radius=30):
    """Inside the storm in daylight: purple sky, violet ambient, warm-white key (faces stay bright), purple haze.
    k = 0 -> plain day look, 1 -> full storm tint."""
    import set_sky as S
    k = max(0.0, min(1.0, float(k)))
    sky = {'top': (92, 46, 196), 'horizon': (226, 150, 250), 'bottom': (200, 128, 240), 'stars': 0.0,
           'glow': {'dir': (0.45, 0.75, 0.5), 'color': (255, 214, 250), 'size': 14.0, 'strength': 0.3}}
    light = {'dir': (-0.4, -1.0, -0.5), 'ambient': 0.66, 'key': 0.48,
             'color': (255, 236, 246), 'ambient_color': (226, 200, 255)}
    post = {'bloom': 0.28, 'vignette': 0.14, 'grade': (252, 242, 255), 'saturation': 1.14}
    fog = {'color': (196, 126, 240), 'start': 16.0, 'end': 140.0, 'max': 0.5}
    d = {'sky': _blend(S.SKY_DAY, sky, k), 'light': _blend(S.LIGHT_DAY, light, k),
         'post': _blend(S.POST_DAY, post, k), 'fog': _blend(S.FOG_DAY, fog, k)}
    sh = {'strength': 0.34, 'radius': radius}
    if center is not None:
        sh['center'] = tuple(center)
    d['shadows'] = sh
    return d


def twilight_look(center=None, radius=30):
    """S07-S09: deep blue-violet sky with a warm horizon (sunset toward -X, behind the usual edge cameras),
    warm front key, lavender ambient (purple-tinted shadow sides), purple haze, generous bloom."""
    sky = {'top': (40, 36, 128), 'horizon': (255, 156, 128), 'bottom': (214, 128, 170), 'stars': 0.3,
           'glow': {'dir': (-1.0, 0.1, -0.25), 'color': (255, 190, 130), 'size': 10.0, 'strength': 0.6}}
    light = {'dir': (0.62, -0.62, -0.3), 'ambient': 0.64, 'key': 0.5,
             'color': (255, 204, 170), 'ambient_color': (204, 178, 255)}
    post = {'bloom': 0.38, 'vignette': 0.2, 'grade': (255, 242, 250), 'saturation': 1.16}
    fog = {'color': (170, 110, 210), 'start': 40.0, 'end': 220.0, 'max': 0.5}
    sh = {'strength': 0.38, 'radius': radius}
    if center is not None:
        sh['center'] = tuple(center)
    return {'sky': sky, 'light': light, 'post': post, 'fog': fog, 'shadows': sh}


# ------------------------------------------------------------------ landmarks + cameras
def _r(v):
    return tuple(round(float(x), 3) for x in v)


_ALLEY_Z = 13.15
_ALLEY_X = round(wall_x(_ALLEY_Z) - 1.7, 2)

STORM = {
    # S01: the guy on the road inside the storm; the chest 1.9 in front of him (toward the hook camera)
    'guy': (39.5, 0.0, 6.4),
    'guy_chest': (40.0, 0.0, 8.25),
    # his squad's fight cloud ~7 behind him (seen from hook_wide), on the sidewalk just inside the wall
    'jumped': (36.4, 0.0, 0.6),
    # S07: storm edge street (outside, twilight). Milo screen-left, squad screen-right (edge_medium)
    'edge_street': (26.8, 0.0, 3.0),
    'edge_squad': [(28.6, 0.0, 6.7), (27.3, 0.0, 8.9), (28.8, 0.0, 11.0)],
    # S08/S09: far-side sidewalk at the wall's foot (sidewalk top y 0.08)
    'alley': (_ALLEY_X, 0.08, _ALLEY_Z),  # chest origin (bottom centre)
    'alley_trash': (_ALLEY_X + 0.85, 0.08, 13.95),
    'alley_milo': (31.25, 0.0, 15.9),
    'alley_kevin_from': (_ALLEY_X - 9.0, 0.08, 12.75),
    'alley_kevin_hit': (_ALLEY_X - 2.8, 0.08, 12.75),
}
STORM['jumped_spots'] = [(35.6, 0.0, -0.4), (37.4, 0.0, 0.2), (35.9, 0.0, 1.9)]
STORM['edge_helmets'] = [(p[0] - 1.2, 0.0, p[2] - 0.2) for p in STORM['edge_squad']]
STORM['alley_token'] = (28.3, 3.3, 11.4)
STORM['yaw'] = {
    'guy': 15.0, 'guy_chest': 38.0, 'jumped': 30.0, 'jumped_spots': [20.0, 60.0, 0.0],
    'edge_street': -96.0, 'edge_squad': [-84.0, -96.0, -108.0],
    'alley': -131.0, 'alley_trash': 0.0, 'alley_milo': -163.0, 'alley_milo_reverse': -146.0,
    'alley_kevin_from': 90.0, 'alley_kevin_hit': 90.0,
}

CAMS = {
    # S01 b1 hook: inside the storm, guy 3/4 swinging onto the chest, the wall crossing behind him
    'hook_guy': {'pos': (49.0, 4.2, 19.4), 'target': (39.4, 4.6, 5.4), 'fov': 40},
    # S01 b3: wider, guy in the foreground third, squad being tossed ~7 behind him, the wall behind them
    'hook_wide': {'pos': (48.6, 4.2, 18.8), 'target': (37.6, 3.8, 2.8), 'fov': 44},
    # S07: medium wide on the road just outside the wall; Milo left, squad right, wall glowing behind
    'edge_medium': {'pos': (0.0, 4.4, 7.2), 'target': (28.0, 4.6, 6.6), 'fov': 44},
    # S08: low angle from across the road: Kevin waddles in from screen-right to the rusty chest (screen-left,
    # trash can behind it) at the wall's foot; Milo medium behind him (face ~y 870)
    'alley_low': {'pos': (16.1, 1.2, -1.4), 'target': (23.0, 2.31, 5.75), 'fov': 42},
    # S09 b1 pop: side-on to Kevin (head_yaw ~+50) bonking the chest, light column rising, Milo cut at right
    'alley_pop': {'pos': (28.2, 2.6, 2.0), 'target': (32.4, 1.7, 13.0), 'fov': 42},
    # S09 b2 reverse: medium on Milo (pose yaw STORM['yaw']['alley_milo_reverse']), token floating between
    'alley_reverse': {'pos': (23.5, 3.9, 4.2), 'target': (31.25, 4.0, 15.9), 'fov': 42},
    # S03 b2: the neighbour's lawn with the wall looming behind (looks +X / -Z across the lawn)
    'lawn_backdrop': {'pos': (14.5, 4.0, 5.5), 'target': (27.0, 7.2, -8.0), 'fov': 44},
}
STORM['lawn'] = (23.6, 0.0, -4.6)          # S03 b2 neighbour stand point for CAMS['lawn_backdrop']
STORM['yaw']['lawn'] = -70.0


# ================================================================== TOWER
TOWER_SECONDS = 1.5           # k = 1 is this many seconds after the tilt starts
K_BREAK = 0.22                # k at which the tower breaks apart
N_ST = 12                     # storeys
ST_H = 3.4                    # storey height
TW, TD = 11.0, 11.0           # footprint
G_TOWER = 75.0                # cartoon gravity for chunks
G_CHEST = 60.0                # gravity for the flying chests

WALL_C = (255, 214, 124)      # butter yellow
WALL_C2 = (250, 196, 104)
TRIM_C = (255, 248, 236)
RAIL_C = (240, 104, 110)      # coral railings
ROOF_C = (240, 104, 110)
GLASS_C = (150, 210, 248)
DUST_C = (238, 226, 204)

TOWER = {
    'pos': (-72.0, 0.0, -9.0),          # base centre (ground)
    'size': (TW, N_ST * ST_H, TD),
    'height': N_ST * ST_H + 4.5,       # incl. rooftop tank / antenna
    'street_spot': (-42.3, 0.0, 9.1),  # Vince stands here (road), 3/4 toward CAMS['tower']
    'yaw': 0.0,                         # the tower front (balconies) faces +Z (the street)
}
TOWER['street_yaw'] = 48.0
CAMS['tower'] = {'pos': (-36.0, 2.0, 15.5), 'target': (-62.0, 16.5, -4.2), 'fov': 66}
TOWER['cam'] = CAMS['tower']
TOWER['chest_center'] = (-48.0, 0.0, 8.6)     # centre of the chest landing zone (around Vince, never on him)
TOWER['chest_axes'] = ((0.512, 0.0, -0.859), (-0.859, 0.0, -0.512))   # (screen-right, depth) of CAMS['tower']


def tower_time(k):
    return float(k) * TOWER_SECONDS


def _tex_facade(n_cols, w, key):
    """Two storeys of a facade: n_cols window columns, white frames, a floor band between storeys."""
    k = ('facade', n_cols, key)
    if k in _TEX:
        return _TEX[k]
    ppu = 24
    W, H = int(w * ppu), int(2 * ST_H * ppu)
    arr = np.zeros((H, W, 4), np.uint8)
    arr[..., :3] = WALL_C
    arr[..., 3] = 255
    for s in range(2):
        y0 = int(s * ST_H * ppu)
        arr[y0:y0 + int(0.32 * ppu), :, :3] = WALL_C2          # floor band (top of each storey in image)
        cw = W / n_cols
        for c in range(n_cols):
            cx = (c + 0.5) * cw
            ww, wh = 1.5 * ppu, 1.9 * ppu
            x0, x1 = int(cx - ww / 2), int(cx + ww / 2)
            ya, yb = int(y0 + 0.75 * ppu), int(y0 + 0.75 * ppu + wh)
            arr[ya - 4:yb + 4, x0 - 4:x1 + 4, :3] = TRIM_C
            arr[ya:yb, x0:x1, :3] = GLASS_C
            arr[ya:ya + int(wh * 0.45), x0 + 3:x0 + int(ww * 0.35), :3] = (196, 232, 252)   # glint
            arr[(ya + yb) // 2 - 2:(ya + yb) // 2 + 2, x0:x1, :3] = TRIM_C               # mullion
    im = Image.fromarray(arr, 'RGBA')
    _TEX[k] = im
    return im


def _piece_local(i, side):
    """Items of tower piece i (storeys 2i, 2i+1), half `side` (-1 left / +1 right), in the piece's local frame
    (origin = piece centre). Cached."""
    key = ('piece', i, side)
    if key in _STATIC:
        return _STATIC[key]
    hw, h = TW / 2, 2 * ST_H
    items = []
    front = _tex_facade(2, hw, 'f')
    sidet = _tex_facade(4, TD, 's')
    tex = {'front': front, 'back': front, 'left': sidet, 'right': sidet,
           'top': Image.new('RGBA', (2, 2), WALL_C2 + (255,)), 'bottom': Image.new('RGBA', (2, 2), WALL_C2 + (255,))}
    items.append({'kind': 'box', 'size': (hw - 0.04, h - 0.04, TD), 'm': np.eye(4), 'color': WALL_C, 'bevel': True,
                  'tex': tex, 'tex_key': ('tower_half',)})
    # corner pilaster (outer edge) in white
    items.append({'kind': 'box', 'size': (0.5, h, 0.5), 'm': trans(side * (hw / 2 - 0.05), 0, TD / 2 + 0.05),
                  'color': TRIM_C, 'bevel': True})
    for s in range(2):
        yb = -h / 2 + s * ST_H + 0.75 - 0.25
        bx = -side * 0.0
        items.append({'kind': 'box', 'size': (3.6, 0.3, 1.5), 'm': trans(bx, yb, TD / 2 + 0.75), 'color': TRIM_C,
                      'bevel': True})
        items.append({'kind': 'box', 'size': (3.6, 1.0, 0.16), 'm': trans(bx, yb + 0.65, TD / 2 + 1.45),
                      'color': RAIL_C, 'bevel': True})
    if i == N_ST // 2 - 1:      # roof extras on the top pieces
        items.append({'kind': 'box', 'size': (hw, 0.8, TD), 'm': trans(0, h / 2 + 0.4, 0), 'color': ROOF_C,
                      'bevel': True})
        if side < 0:
            items.append({'kind': 'cyl', 'radius': 1.3, 'height': 2.6, 'segments': 14,
                          'm': trans(-0.6, h / 2 + 2.1, -1.5), 'color': (120, 190, 220)})
            items.append({'kind': 'cone', 'radius': 1.45, 'height': 1.0, 'segments': 14,
                          'm': trans(-0.6, h / 2 + 3.9, -1.5), 'color': ROOF_C})
        else:
            items.append({'kind': 'cyl', 'radius': 0.12, 'height': 4.0, 'segments': 8,
                          'm': trans(1.2, h / 2 + 2.4, 1.0), 'color': TRIM_C})
            items.append({'kind': 'sphere', 'radius': 0.32, 'm': trans(1.2, h / 2 + 4.5, 1.0),
                          'color': (255, 80, 90), 'emit': 0.5})
    if i == 0:                  # ground-floor entrance: door + awning (on the right half)
        if side > 0:
            items.append({'kind': 'box', 'size': (2.4, 3.0, 0.2), 'm': trans(-1.2, -h / 2 + 1.5, TD / 2 + 0.05),
                          'color': (70, 150, 220), 'bevel': True})
            items.append({'kind': 'box', 'size': (3.4, 0.3, 1.6), 'm': trans(-1.2, -h / 2 + 3.3, TD / 2 + 0.8),
                          'color': RAIL_C, 'bevel': True})
    _STATIC[key] = items
    return items


def _pieces():
    """Per piece: (i, side, rest-local centre, piece params from its own RNG). Cached."""
    if 'pieces' in _STATIC:
        return _STATIC['pieces']
    out = []
    for i in range(N_ST // 2):
        for side in (-1, 1):
            idx = i * 2 + (0 if side < 0 else 1)
            rng = np.random.default_rng([91, idx])
            r = rng.random(8)            # all draws unconditional
            out.append((i, side, idx, r))
    _STATIC['pieces'] = out
    return out


def _smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _tilt_m(k):
    """Whole-tower matrix during the tilt beat (pivot = front-bottom edge), world space."""
    bx, by, bz = TOWER['pos']
    u = _smooth(k / K_BREAK) if K_BREAK > 0 else 1.0
    shudder = math.sin(k * 95.0) * 0.9 * (1 - u) * min(1.0, k / 0.04)
    ang = 10.0 * u + shudder                     # leans toward the street (+Z)
    lean_roll = 2.5 * u
    return trans(bx, by, bz + TD / 2) @ rot_x(ang) @ rot_z(-lean_roll) @ trans(0, 0, -TD / 2)


def _piece_motion(i, side, r, k):
    """World matrix of a piece at collapse progress k."""
    h = 2 * ST_H
    c_local = np.array([side * TW / 4, h / 2 + i * h, 0.0, 1.0])
    if k <= K_BREAK:
        Mt = _tilt_m(max(0.0, k))
        return Mt @ trans(*c_local[:3])
    # start state = tilt pose at K_BREAK
    Mt = _tilt_m(K_BREAK)
    M0 = Mt @ trans(*c_local[:3])
    p0 = M0[:3, 3].copy()
    tau = (k - K_BREAK) * TOWER_SECONDS
    # per-piece launch: lower pieces collapse first (cartoon pancake), outward toward the street + sideways
    delay = 0.02 * i + 0.05 * r[0]
    s = max(0.0, tau - delay)
    vx = side * (0.8 + 1.6 * r[1]) + (r[2] - 0.5) * 1.0
    vz = 1.2 + 0.4 * i * (0.8 + 0.6 * r[3])
    vy = 1.0 + 1.5 * r[4]
    # rest pose: piece lying in the rubble heap
    tumble = (70.0 + 30.0 * r[5]) * (1 if r[6] < 0.5 else -1) if i > 0 else 10.0 * (r[5] - 0.5)
    rest_pitch = 80.0 + 20 * r[7] if i > 1 else (20.0 + 15.0 * r[7] if i == 1 else 6.0)
    # landing time: fall from p0 to the rest height
    thick = TW / 4 if i > 1 else h / 2
    heap = max(0.0, 7.0 - 0.9 * i) * 0.35
    y_rest = 0.6 * thick + heap * (1 if i > 1 else 0) - (1.2 if i == 0 else 0.0)
    drop = p0[1] - y_rest
    disc = vy * vy + 2 * G_TOWER * max(0.0, drop)
    t_land = (vy + math.sqrt(disc)) / G_TOWER
    sl = min(s, t_land)
    x = p0[0] + vx * sl
    z = p0[2] + vz * sl
    y = p0[1] + vy * sl - 0.5 * G_TOWER * sl * sl
    u = sl / t_land if t_land > 1e-6 else 1.0
    ue = u * u
    pitch0 = 10.0
    pitch = pitch0 + (rest_pitch - pitch0) * ue
    roll = -2.5 * (1 - ue) + tumble * ue
    yaw = side * 12.0 * r[2] * ue
    if s > t_land:                  # landed: one small bounce then rest
        b = s - t_land
        if b < 0.22:
            y = y_rest + 0.9 * math.sin(math.pi * b / 0.22) * (0.5 + 0.5 * r[4])
        else:
            y = y_rest
    else:
        y = max(y, y_rest)
    return mat_trs((x, y, z), (yaw, pitch, roll))


def _dust_img():
    import props as P
    return P._radial('puff', DUST_C)


def _dust(pos, size, alpha, roll):
    return {'kind': 'quad', 'billboard': True, 'pos': tuple(float(v) for v in pos), 'size': float(size),
            'img': _dust_img(), 'tex_key': ('fx_puff', DUST_C), 'unlit': True, 'cast': False,
            'alpha': float(max(0.0, min(1.0, alpha))), 'roll': float(roll)}


def tower_items(k, t=0.0):
    """Apartment tower at collapse progress k (0 standing .. 1 rubble; k > 1 = rubble, dust settling out by 1.8).
    Deterministic: one RNG per piece seeded (91, piece index). Fresh list (shared local items are copied)."""
    k = float(k)
    t = float(t)
    out = []
    for (i, side, idx, r) in _pieces():
        if k <= 0.0:
            Mw = trans(*TOWER['pos']) @ trans(side * TW / 4, ST_H + i * 2 * ST_H, 0)
        else:
            Mw = _piece_motion(i, side, r, k)
        for it in _piece_local(i, side):
            d = dict(it)
            d['m'] = Mw @ it['m']
            out.append(d)
    if k <= 0.0:
        return out
    # --- dust skirt: puffs bursting out of the base during the tilt, a rolling cloud as pieces land
    bx, _, bz = TOWER['pos']
    tau = k * TOWER_SECONDS
    late = max(0.0, min(1.0, (k - 1.0) / 0.8))
    for j in range(10):
        a = 2 * math.pi * j / 10 + 0.3
        rr = 6.5 + 1.5 * (j % 3)
        grow = _smooth((k - 0.05 - 0.01 * j) / 0.7)
        if grow <= 0.0:
            continue
        rad = rr + 5.0 * grow
        p = (bx + math.cos(a) * rad, 1.2 + 3.5 * grow + 0.8 * (j % 2), bz + math.sin(a) * rad * 0.9 + 3.0 * grow)
        size = 4.0 + 9.0 * grow + 1.5 * (j % 3)
        al = 0.85 * min(1.0, grow * 3.0) * (1.0 - late)
        out.append(_dust(p, size, al, 30 * j + 20 * tau))
    # high dust where the pieces break apart
    if K_BREAK < k < 1.2:
        u = (k - K_BREAK) / (1.2 - K_BREAK)
        for j in range(4):
            y = 8.0 + 9.0 * j
            al = math.sin(math.pi * u) * 0.6
            p = (bx + (j - 1.5) * 3.0, y - 6.0 * u * (j + 1) * 0.5, bz + TD / 2 + 1.0 + 2.0 * u)
            out.append(_dust(p, 6.0 + 5.0 * u, al, 50 * j + 30 * tau))
    return out


# ------------------------------------------------------------------ chest rain
def _cheap_chest_local():
    """A 7-item look-alike of props 'chest' (1.6 x 1.5 x 1.05, origin bottom centre) for the rain. Cached."""
    if 'chest' in _STATIC:
        return _STATIC['chest']
    import props as P
    W, H, D = 1.6, 0.92, 1.05
    WOOD, WOOD_HI = P.WOOD, P.WOOD_HI
    G, GH, GL = P.GOLD, P.GOLD_HI, P.GOLD_LO
    e = 0.35
    it = [
        {'kind': 'box', 'size': (W, H, D), 'm': trans(0, H / 2, 0), 'color': WOOD, 'bevel': True},
        {'kind': 'box', 'size': (W + 0.06, 0.14, D + 0.06), 'm': trans(0, H - 0.05, 0), 'color': GL, 'bevel': True,
         'emit': e},
        {'kind': 'rcyl', 'radius': D / 2, 'height': W - 0.04, 'round': 0.08, 'segments': 12,
         'm': trans(0, H, 0) @ rot_z(90), 'color': WOOD_HI},
        {'kind': 'box', 'size': (0.2, H + 0.55, D + 0.08), 'm': trans(-W / 2 + 0.16, H / 2 + 0.26, 0), 'color': G,
         'bevel': True, 'emit': e},
        {'kind': 'box', 'size': (0.2, H + 0.55, D + 0.08), 'm': trans(W / 2 - 0.16, H / 2 + 0.26, 0), 'color': G,
         'bevel': True, 'emit': e},
        {'kind': 'box', 'size': (0.36, 0.4, 0.1), 'm': trans(0, H, D / 2 + 0.04), 'color': GH, 'bevel': True,
         'emit': e},
        {'kind': 'box', 'size': (W + 0.04, 0.1, D + 0.04), 'm': trans(0, 0.05, 0), 'color': GL, 'bevel': True,
         'emit': e},
    ]
    _STATIC['chest'] = it
    return it


def _chest_path(seed, i):
    """Deterministic flight plan of chest i (one RNG seeded (seed, i), 11 unconditional draws). Cached."""
    key = ('cpath', seed, i)
    if key in _CELL:
        return _CELL[key]
    rng = np.random.default_rng([int(seed), int(i)])
    r = rng.random(11)
    bx, _, bz = TOWER['pos']
    launch = 0.4 * r[0]                                 # seconds after the break
    sx = bx + (r[1] - 0.5) * (TW - 1.5)
    sy = 8.0 + 22.0 * r[2]
    sz = bz + TD / 2 + 2.5 + 2.0 * r[2]                 # roughly the tilted front face
    cx, _, cz = TOWER['chest_center']
    vxs, _, vzs = TOWER['street_spot']
    (ax, _, az), (bx2, _, bz2) = TOWER['chest_axes']
    u = (r[3] - 0.5) * 9.0                              # across the frame
    w = -2.0 + 9.0 * r[4]                               # depth (away from the camera)
    lx = cx + u * ax + w * bx2
    lz = cz + u * az + w * bz2
    vy0 = 4.0 + 6.0 * r[5]
    T = (vy0 + math.sqrt(vy0 * vy0 + 2 * G_CHEST * sy)) / G_CHEST
    vx, vz = (lx - sx) / T, (lz - sz) / T
    e = 0.32 + 0.12 * r[6]
    v_imp = vy0 - G_CHEST * T                           # negative
    b1 = 2 * e * (-v_imp) / G_CHEST
    b2 = e * b1
    hx, hz = 0.2 * vx, 0.2 * vz
    # bounce landing spots; keep the whole path off Vince (deterministic radial push, no extra draws)
    pts = [(lx, lz), (lx + hx * b1, lz + hz * b1), (lx + hx * b1 + 0.5 * hx * b2, lz + hz * b1 + 0.5 * hz * b2)]
    push = 0.0
    for (px, pz) in pts:
        d = math.hypot(px - vxs, pz - vzs)
        if d < 2.0:
            push = max(push, 2.0 - d + 0.3)
    if push > 0.0:
        dx, dz = lx - vxs, lz - vzs
        n = math.hypot(dx, dz) or 1.0
        lx += dx / n * push
        lz += dz / n * push
        vx, vz = (lx - sx) / T, (lz - sz) / T
        hx, hz = 0.2 * vx, 0.2 * vz
    turns_p = (1 + int(r[7] * 2)) * (1 if r[8] < 0.5 else -1)    # whole flips -> lands upright
    turns_r = int(r[9] * 2) * (1 if r[8] >= 0.5 else -1)
    yaw0 = 360.0 * r[10]
    yaw_spin = (r[7] - 0.5) * 300.0
    p = dict(launch=launch, s=(sx, sy, sz), v=(vx, vy0, vz), T=T, e=e, b1=b1, b2=b2, h=(hx, hz),
             l=(lx, lz), tp=turns_p, tr=turns_r, yaw0=yaw0, yaw_spin=yaw_spin)
    _CELL[key] = p
    return p


def chest_state(k, i, seed=5):
    """(world 4x4 of chest i's origin, visible, landed_since_seconds or None) at progress k."""
    p = _chest_path(seed, i)
    tau = (float(k) - K_BREAK) * TOWER_SECONDS - p['launch']
    if tau < 0:
        return None, False, None
    sx, sy, sz = p['s']
    vx, vy, vz = p['v']
    T = p['T']
    yaw_f = p['yaw0'] + p['yaw_spin'] * T
    if tau < T:
        x, y, z = sx + vx * tau, sy + vy * tau - 0.5 * G_CHEST * tau * tau, sz + vz * tau
        u = tau / T
        pitch = 360.0 * p['tp'] * u
        roll = 360.0 * p['tr'] * u
        yaw = p['yaw0'] + p['yaw_spin'] * tau
        # small scale-in so the chest does not appear from nothing inside the wall
        sc = min(1.0, 0.4 + tau / 0.12)
        M = mat_trs((x, y + 0.75, z), (yaw, pitch, roll)) @ trans(0, -0.75, 0) @ scale_m(sc)
        return M, True, None
    s = tau - T
    lx, lz = p['l']
    hx, hz = p['h']
    b1, b2 = p['b1'], p['b2']
    vb1 = 0.5 * G_CHEST * b1
    if s < b1:
        y = vb1 * s - 0.5 * G_CHEST * s * s
        x, z = lx + hx * s, lz + hz * s
        wob = 14.0 * math.sin(math.pi * s / b1)
    elif s < b1 + b2:
        q = s - b1
        vb2 = 0.5 * G_CHEST * b2
        y = vb2 * q - 0.5 * G_CHEST * q * q
        x, z = lx + hx * b1 + 0.5 * hx * q, lz + hz * b1 + 0.5 * hz * q
        wob = -7.0 * math.sin(math.pi * q / max(b2, 1e-6))
    else:
        q = s - b1 - b2
        y = 0.0
        x, z = lx + hx * b1 + 0.5 * hx * b2, lz + hz * b1 + 0.5 * hz * b2
        wob = 4.0 * math.exp(-q * 6.0) * math.sin(q * 30.0)
    M = mat_trs((x, max(0.0, y), z), (yaw_f, 0.0, wob))
    return M, True, s


def chest_rain(k, t, n=24, seed=5, detail='kit'):
    """Golden chests tumbling out of the collapsing tower and bouncing on the street around
    TOWER['chest_center'] (never on TOWER['street_spot']).  k = the tower's collapse progress (same k as
    tower_items; chests launch after K_BREAK, land k ~0.6-1.2, all at rest by k ~1.45: keep k running past 1).
    detail 'kit' (default: props.prop('chest'), 45 items each) or 'cheap' (7-item look-alike, for far shots).
    Each chest: one numpy RNG seeded (seed, i), 11 unconditional draws; chests are whole flips in the air so
    they land upright (no snap).  + one soft gold glow and a landing dust puff per chest."""
    import props as P
    out = []
    for i in range(int(n)):
        M, vis, landed = chest_state(k, i, seed)
        if not vis:
            continue
        if detail == 'kit':
            out.extend(P.prop('chest', m=M))
        else:
            for it in _cheap_chest_local():
                d = dict(it)
                d['m'] = M @ it['m']
                out.append(d)
        c = M[:3, 3] + M[:3, 1] * 0.8
        out.append(P.glow(tuple(c), 1.1, (255, 200, 80), strength=0.55, blend='add'))
        if landed is not None and landed < 0.6:
            u = landed / 0.6
            out.append(_dust((M[0, 3], 0.5 + 0.6 * u, M[2, 3]), 1.6 + 2.2 * u, 0.7 * (1 - u), 40 * i))
    return out
