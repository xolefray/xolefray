"""set_harbor.py - THE CAUSEWAY: the long straight concrete pier out to sea, its orange streetlamps (that die in a
line), the black-green sea, the white FOG WALL + drifting haze, the crab-cage work spot at the far end, and the
three looks of the film.  Owner: CAUSEWAY agent.

CONTRACT (names fixed by briefs/BRIEF.md)
    causeway_items(z0, z1, lamps_dead_from=None, t=0.0, wet=True, cam=None) -> [items]
        deck (wet dark concrete slabs, cross joints, worn pale centre dashes, light kerbs + dark gutters, pipe
        railings, bollards), piers + crossbeams down to the water, puddles, and the streetlamps for z0..z1 only
        (clamped to the pier z 20..420; the far end z 412-420 gets its end railing + life ring).
        Lamps: one every 8 units ALTERNATING sides (each side every 16), 7.2 tall, the head overhangs the deck.
        A lit lamp = orange emissive bulb + glow billboard + soft halo + faint light cone + warm pool of light on
        the deck + a bright reflection in the puddle under it.  lamps_dead_from = z: every lamp with z >= that is
        OFF (dark bulb, nothing else).  Make them die one by one TOWARD the camera by lowering it over time:
            dead_from = 420 - 8 * n_dead      (or any lamp_z_list() value)
        cam (optional, the frame's camera): chunks > 130 from the camera drop railings / puddles / lamp cones (LOD).
        Static geometry is cached per 16-unit chunk; only lamps are rebuilt per call.  ~30 items per chunk.
    lamp_z_list() -> [z ...]          all 49 lamp z (28, 36, ... 412), ascending
    lamp_side(z) -> -1 | +1           which side of the deck the lamp at z stands on (x sign)
    lamp_bulb(z) -> (x, y, z)         world position of that lamp's bulb (y 6.55)
    lamp_snap_items(pos, t) -> [items]  the spark + flash when a bulb dies; pos = lamp z (number) or a bulb xyz;
                                      t = seconds since it died (flash 0..0.2 s, sparks fall until ~0.7 s, then [])
    water_items(cam, t) -> [items]    dark black-green sea at y = -6: faceted low-poly swell tiles (world lattice
                                      around what the camera sees, so they never slide), a few whitecaps fading in
                                      and out, foam rings round the pier legs, a flat far plane to the horizon.
    fog_wall_items(z_front, t, x_half=40, dense=1.0, tint=(255,255,255)) -> [items]
        the near-solid white fog curtain across the pier, front plane at z_front, extending toward +Z (the sea).
        Stacked LIT translucent decal quads (so the active look shades it: white by day, blue-grey at night)
        + two sliding swirl layers + rolling puffs along the foot and the crest.  Pure function of t.
        Coverage (FEET z; a body's front face is ~0.6 nearer than its feet):  feet < z_front - 0.3 = clear;
        feet z_front+1.2..+2 = a pale ghost silhouette;  feet > z_front+3.5 = gone.  A figure walking out from
        z_front+3 to z_front-1 "steps out of the white".
        dense 0..1.5 scales opacity (0.5 = a thin veil you can see shapes through, e.g. S01 b4 silhouettes).
    haze_items(cam, t, density=1.0) -> [items]   thin drifting mist sheets 4..40 units in front of the camera
                                      (world-anchored, they parallax when the camera moves); each sheet <= ~14 %
                                      opacity, so faces always read through them.  density 0..2.
    cages_items(t=0.0) -> [items]     the far-end work spot (z 400-420): 4 crab cages (one open), rope coil by a
                                      cleat, 2 buckets, a crate, floats.  Uses props_fog.prop('crab_cage' /
                                      'rope_coil') when that module exists, else built-in blocky versions.
    HARBOR    landmarks (world xyz, y = standing surface) + HARBOR['yaw'][name]
    CAMS      cameras {'pos','target','fov'};  track_run_cam(z), pov_back_cam(z), side_run_cam(z) move with the run
    harbor_look(kind, center=None, radius=30, fog=1.0) -> look dict   kind 'overcast' | 'flashback' | 'night'
        fog scales the engine distance fog (0 = none, 0.6 = thinner for long aerials, 1.5 = soup).

WORLD (Y up, deck top y = 0, yaw 0 faces +Z = out to sea, yaw 180 faces the TOWN)
    deck x -4..4 (kerbs at |x| 3.45..4.0, walkable |x| < 3.3), z 20..420; water y = -6.
    Run lanes: Eli x = -1.3, Marcus x = +1.3 (running toward town: yaw 180).

STANDING / RECIPES  (pose = {'pos': HARBOR[name], 'yaw': HARBOR['yaw'][name]})
    trap_spot     Eli at the far end, beside the cages, facing the town/camera (yaw 180).  CAMS['trap_medium'].
    marcus_spot   Marcus 2.6 to Eli's screen-right and 2.5 further out, yaw 200 (3/4 toward Eli + camera).
    rope_toss     where Marcus's rope coil lands (deck point, in front of the cleat).
    cage_drop     where Marcus drops his cage when they start the sprint (S07 b1).
    run_start     both boys start the sprint here (z 398); run toward -Z at ~9 units/s (yaw 180).
    mimic_line    4 spots (z ~ 386) where the mimics step out of the fog wall; use fog_wall_items(FOG_Z['s07'],..)
                  and walk them from z + 2.5 (inside) to z - 2 (out) facing the town (yaw 180), head_roll 45.
    run_mid       (0, 0, 220) the middle of the run (S08-S11); tessa_spot is 9 behind the boys there.
    caleb_spot    Caleb "ten feet behind" Eli: 3.2 behind run_mid on Eli's lane, facing the town (yaw 180).
    bridge_approach (0, 0, 30) the last stretch before the drawbridge lip (z 20).
    FOG_Z = recommended fog_wall front per shot: 's02' 436 (just past the end), 's07' 388 (behind the start),
            's10' 236, 's12' 60, 's13' 26.
"""
import math

import numpy as np
from PIL import Image

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m

# ------------------------------------------------------------------ dimensions
Z_START, Z_END = 20.0, 420.0
DECK_HW = 4.0          # deck half width
KERB_IN = 3.45         # kerb inner edge |x|
WATER_Y = -6.0
CHUNK = 16.0
LAMP_STEP = 8.0
LAMP_Z0 = 28.0
LAMP_H = 7.2           # post top
LAMP_X = 3.72          # post |x| (on the kerb)
BULB_IN = 1.55         # bulb sits this far inboard of the post
BULB_Y = 6.55

# ------------------------------------------------------------------ palette
CONC = (96, 100, 104)          # wet concrete deck
CONC_B = (88, 92, 97)          # alternate slab
CONC_SIDE = (112, 114, 116)    # slab fascia / pier concrete
KERB = (164, 164, 160)
GUTTER = (60, 64, 70)
JOINT = (52, 55, 60)
SEAM = (196, 190, 160)         # worn pale paint
RAIL = (58, 62, 66)
POST = (54, 62, 64)
LAMP_HEAD = (40, 44, 48)
BULB_ON = (255, 168, 64)
BULB_OFF = (70, 68, 64)
GLOW = (255, 150, 50)
PUDDLE = (126, 136, 146)
SEA = (22, 40, 37)
SEA_B = (18, 34, 32)
FOAM = (226, 234, 232)
FOGW = (238, 240, 242)


def _c(col):
    return tuple(int(max(0, min(255, round(v)))) for v in col[:3])


def _ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _box(pos, size, color, rot=(0, 0, 0), bevel=False, **kw):
    it = {'kind': 'box', 'pos': tuple(float(v) for v in pos), 'rot': rot, 'size': tuple(float(v) for v in size),
          'color': color}
    if bevel:
        it['bevel'] = True
    it.update(kw)
    return it


def _hash(*a):
    """Deterministic 0..1 floats from integer keys."""
    rng = np.random.default_rng([abs(int(x)) + 7919 * i for i, x in enumerate(a)] + [12345])
    return rng.random(8)


# ------------------------------------------------------------------ textures (numpy, cached)
_TEX = {}


def _rgba(rgb, a):
    arr = np.dstack([np.clip(rgb, 0, 255), np.clip(np.asarray(a, float) * 255.0, 0, 255)]).astype(np.uint8)
    return Image.fromarray(arr, 'RGBA')


def _grid(W, H):
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    return (xx + 0.5) / W, 1.0 - (yy + 0.5) / H


def _tex_radial(key, col_core, col_edge, power=1.6, core=0.18):
    if key in _TEX:
        return _TEX[key]
    N = 128
    u, v = _grid(N, N)
    r = np.sqrt((u - 0.5) ** 2 + (v - 0.5) ** 2) * 2
    a = np.clip(1 - r, 0, 1) ** power
    k = np.exp(-(r / core) ** 2)[..., None]
    rgb = np.array(col_edge, float) * (1 - k) + np.array(col_core, float) * k
    _TEX[key] = _rgba(rgb, a)
    return _TEX[key]


def _tex_veil(kind):
    """Fog curtain (periodic in u): content spans the quad height; soft billowing top, vertical folds."""
    key = ('veil', kind)
    if key in _TEX:
        return _TEX[key]
    W, H = 256, 256
    u, hb = _grid(W, H)
    tp = 2 * math.pi
    ph = {'a': 0.0, 'b': 1.7, 'c': 3.1, 'd': 4.4}[kind]
    top = 0.80 + 0.06 * np.sin(tp * 2 * u + ph) + 0.035 * np.sin(tp * 5 * u + 2 * ph) + 0.02 * np.sin(tp * 9 * u + ph)
    fold = 0.5 + 0.5 * np.sin(tp * 3 * u + 1.3 * np.sin(tp * u + ph) + hb * 2.5)
    a = 1.0 - _ss(top - 0.22, top, hb)
    a = a * (0.86 + 0.14 * fold)
    rgb = np.zeros(u.shape + (3,)) + np.array(FOGW, float)
    shade = 0.86 + 0.1 * fold + 0.06 * _ss(0.0, 0.8, hb)
    rgb = rgb * shade[..., None]
    _TEX[key] = _rgba(rgb, a)
    return _TEX[key]


def _tex_swirl(kind):
    """Soft swirling cloud bands (periodic in u), light and shadowed lobes."""
    key = ('swirl', kind)
    if key in _TEX:
        return _TEX[key]
    W, H = 256, 256
    u, hb = _grid(W, H)
    tp = 2 * math.pi
    if kind == 'a':
        ph = tp * (2 * u + 1.2 * hb) + 1.6 * np.sin(tp * (u - 0.7 * hb))
    else:
        ph = tp * (3 * u - 1.6 * hb) + 1.2 * np.sin(tp * (2 * u + 0.5 * hb) + 0.7)
    f = 0.5 + 0.5 * np.sin(ph)
    g = 0.5 + 0.5 * np.sin(ph * 0.5 + tp * hb * 2 + 1.1)
    a = _ss(0.35, 0.95, f) * 0.75 + 0.25 * g
    env = (1.0 - _ss(0.62, 0.86, hb)) * _ss(0.0, 0.08, hb)
    a = a * env
    shade = 0.80 + 0.22 * _ss(0.4, 1.0, f)
    rgb = np.array(FOGW, float) * shade[..., None]
    _TEX[key] = _rgba(rgb, np.clip(a, 0, 1))
    return _TEX[key]


def _tex_puff():
    """Soft lumpy cloud ball, lighter top, slightly shadowed bottom (reads as volume)."""
    if 'puff' in _TEX:
        return _TEX['puff']
    N = 128
    u, v = _grid(N, N)
    x, y = u * 2 - 1, v * 2 - 1
    th = np.arctan2(y, x)
    r = np.sqrt(x * x + y * y) / (0.86 + 0.07 * np.sin(5 * th) + 0.05 * np.sin(3 * th + 1.0))
    a = np.clip(1 - _ss(0.15, 1.0, r), 0, 1) ** 1.3
    shade = 0.84 + 0.16 * _ss(-0.8, 0.8, y)
    rgb = np.array(FOGW, float) * shade[..., None]
    _TEX['puff'] = _rgba(rgb, a)
    return _TEX['puff']


def _tex_sheet():
    """Haze sheet: wide soft streak with broken density (for drifting mist)."""
    if 'sheet' in _TEX:
        return _TEX['sheet']
    W, H = 256, 64
    u, v = _grid(W, H)
    tp = 2 * math.pi
    env = np.sin(math.pi * u) ** 1.5 * np.exp(-((v - 0.5) / 0.24) ** 2)
    brk = 0.6 + 0.4 * np.sin(tp * 3 * u + 2 * np.sin(tp * v)) * np.sin(tp * 5 * u + 0.7)
    a = env * np.clip(brk, 0, 1)
    rgb = np.zeros(u.shape + (3,)) + np.array((240, 242, 244), float)
    _TEX['sheet'] = _rgba(rgb, a)
    return _TEX['sheet']


def _tex_pool():
    """Warm pool of lamp light on the deck: elongated soft ellipse (additive)."""
    if 'pool' in _TEX:
        return _TEX['pool']
    N = 128
    u, v = _grid(N, N)
    r = np.sqrt(((u - 0.5) * 2) ** 2 + ((v - 0.5) * 2) ** 2)
    a = np.clip(1 - r, 0, 1) ** 1.4
    rgb = np.zeros(u.shape + (3,)) + np.array((255, 150, 60), float)
    _TEX['pool'] = _rgba(rgb, a)
    return _TEX['pool']


def _tex_streak():
    """Vertical reflection streak (bulb reflection in a puddle), additive."""
    if 'streak' in _TEX:
        return _TEX['streak']
    W, H = 32, 128
    u, v = _grid(W, H)
    a = np.exp(-((u - 0.5) / 0.18) ** 2) * np.sin(math.pi * v) ** 1.2
    rgb = np.zeros(u.shape + (3,)) + np.array((255, 196, 110), float)
    _TEX['streak'] = _rgba(rgb, a)
    return _TEX['streak']


def _tex_foam():
    """Foam ring / whitecap blob."""
    if 'foam' in _TEX:
        return _TEX['foam']
    N = 64
    u, v = _grid(N, N)
    x, y = u * 2 - 1, v * 2 - 1
    th = np.arctan2(y, x)
    r = np.sqrt(x * x + y * y)
    ring = np.exp(-((r - 0.62 - 0.06 * np.sin(6 * th)) / 0.16) ** 2)
    a = np.clip(ring * (0.6 + 0.4 * np.sin(9 * th) ** 2), 0, 1)
    rgb = np.zeros(u.shape + (3,)) + np.array(FOAM, float)
    _TEX['foam'] = _rgba(rgb, a)
    return _TEX['foam']


def _tex_puddle():
    """Irregular wet puddle: glossy sky-grey sheen with a soft rim (lit, decal)."""
    if 'puddle' in _TEX:
        return _TEX['puddle']
    N = 96
    u, v = _grid(N, N)
    x, y = u * 2 - 1, v * 2 - 1
    th = np.arctan2(y, x)
    r = np.sqrt(x * x + y * y) / (0.8 + 0.1 * np.sin(3 * th + 0.4) + 0.07 * np.sin(5 * th + 2.0))
    a = (1 - _ss(0.7, 1.0, r)) * 0.8
    sheen = 0.9 + 0.2 * _ss(-0.6, 0.6, y - 0.3 * x)
    rgb = np.array(PUDDLE, float) * sheen[..., None]
    _TEX['puddle'] = _rgba(rgb, a)
    return _TEX['puddle']


def _puddle(x, z, yaw, sx, sz):
    return _quad(mat_trs((x, 0.03, z), (yaw, -90, 0)), (sx, sz), _tex_puddle(), 'puddle', 0.75, decal=True, lit=True)


def _tex_cap():
    """Whitecap: broken soft foam streak."""
    if 'cap' in _TEX:
        return _TEX['cap']
    W, H = 96, 48
    u, v = _grid(W, H)
    tp = 2 * math.pi
    a = np.sin(math.pi * u) ** 1.2 * np.exp(-((v - 0.5) / 0.28) ** 2)
    a = a * np.clip(0.55 + 0.45 * np.sin(tp * 4 * u + 1.0) * np.sin(tp * 2 * v + 3 * u), 0, 1)
    rgb = np.zeros(u.shape + (3,)) + np.array(FOAM, float)
    _TEX['cap'] = _rgba(rgb, np.clip(a * 1.2, 0, 1))
    return _TEX['cap']


def _tex_apron():
    """Ground-fog apron: alpha rises toward the wall (v = 0 edge), broken soft front edge."""
    if 'apron' in _TEX:
        return _TEX['apron']
    W, H = 256, 64
    u, hb = _grid(W, H)
    tp = 2 * math.pi
    edge = 0.25 * np.sin(tp * 3 * u) + 0.12 * np.sin(tp * 7 * u + 1.0)
    a = _ss(0.0, 1.0, (1.0 - hb) * 1.25 + edge * (1 - hb) - 0.1) ** 1.2
    rgb = np.zeros(u.shape + (3,)) + np.array(FOGW, float)
    _TEX['apron'] = _rgba(rgb, np.clip(a, 0, 1))
    return _TEX['apron']


def _quad(M, size, img, key, alpha, decal=False, add=False, lit=False, billboard=False, pos=None, roll=0.0):
    it = {'kind': 'quad', 'size': size, 'img': img, 'tex_key': ('harbor', key), 'cast': False,
          'alpha': float(alpha)}
    if billboard:
        it['billboard'] = True
        it['pos'] = tuple(float(v) for v in pos)
        if roll:
            it['roll'] = float(roll)
    else:
        it['m'] = M
    if not lit:
        it['unlit'] = True
    if decal:
        it['decal'] = True
    if add:
        it['blend'] = 'add'
    return it


# ------------------------------------------------------------------ lamps
def lamp_z_list():
    n = int((Z_END - 8.0 - LAMP_Z0) / LAMP_STEP) + 1
    return [LAMP_Z0 + LAMP_STEP * i for i in range(n)]


def lamp_side(z):
    i = int(round((float(z) - LAMP_Z0) / LAMP_STEP))
    return -1 if i % 2 == 0 else 1


def lamp_bulb(z):
    s = lamp_side(z)
    return (s * (LAMP_X - BULB_IN), BULB_Y, float(z))


def _lamp_static(z):
    """Post, arm, head, dark bulb housing (cached, opaque, instanced)."""
    key = ('lamp', z)
    if key in _CACHE:
        return _CACHE[key]
    s = lamp_side(z)
    x = s * LAMP_X
    out = [
        _box((x, 0.25, z), (0.62, 0.5, 0.62), POST, bevel=True),                      # base plinth
        {'kind': 'cyl', 'pos': (x, LAMP_H / 2, z), 'radius': 0.15, 'height': LAMP_H, 'segments': 10,
         'color': POST},
        _box((x - s * (BULB_IN / 2 - 0.05), LAMP_H - 0.05, z), (BULB_IN + 0.25, 0.16, 0.18), POST),   # arm
        _box((x - s * BULB_IN, BULB_Y + 0.32, z), (0.9, 0.26, 0.62), LAMP_HEAD, bevel=True),  # shade head
    ]
    _CACHE[key] = out
    return out


def _lamp_light(z, cone=True):
    """Lit bulb + glow + halo + cone + warm pool + puddle reflection (fresh items)."""
    s = lamp_side(z)
    bx, by, bz = lamp_bulb(z)
    glow = _tex_radial('glow', (255, 236, 190), GLOW, power=1.8, core=0.16)
    pool = _tex_pool()
    out = [
        _box((bx, by + 0.08, bz), (0.6, 0.22, 0.42), BULB_ON, emit=1.0, unlit=True, cast=False),
        _quad(None, 2.6, glow, 'glow', 0.95, add=True, billboard=True, pos=(bx, by - 0.05, bz)),
        _quad(None, 5.5, glow, 'glow', 0.16, add=True, billboard=True, pos=(bx, by - 0.4, bz)),
        _quad(mat_trs((s * 0.35, 0.03, bz), (0, -90, 0)), (6.9, 10.0), pool, 'pool', 0.3, add=True),
        _quad(mat_trs((bx - s * 0.1, 0.045, bz - 1.0), (0, -90, 0)), (0.7, 4.2), _tex_streak(), 'streak', 0.7,
              add=True),
    ]
    if cone:
        out.append({'kind': 'cone', 'pos': (bx, by / 2 - 0.05, bz), 'radius': 2.7, 'height': by - 0.2,
                    'segments': 14, 'rot': (0, 180, 0), 'color': (255, 170, 90), 'alpha': 0.07,
                    'blend': 'add', 'cast': False})
    return out


def lamp_snap_items(pos, t):
    """Bulb dying: a hot white-orange flash (0..0.2 s) + 7 sparks that fall and fade (~0.7 s)."""
    t = float(t)
    if t < 0 or t > 0.8:
        return []
    if np.isscalar(pos):
        pos = lamp_bulb(pos)
    bx, by, bz = (float(v) for v in pos)
    out = []
    glow = _tex_radial('flash', (255, 255, 240), (255, 190, 90), power=1.6, core=0.25)
    if t < 0.22:
        k = 1.0 - t / 0.22
        out.append(_quad(None, 3.0 + 6.0 * (1 - k) * k * 2, glow, 'flash', 1.0 * k, add=True, billboard=True,
                         pos=(bx, by, bz)))
    r = _hash(int(bz * 10), 3)
    r2 = _hash(int(bz * 10), 4)
    for i in range(7):
        a = 2 * math.pi * (i / 7.0 + r[i % 8] * 0.3)
        sp = 2.5 + 3.0 * r2[i % 8]
        vx, vz, vy = math.cos(a) * sp, math.sin(a) * sp, 2.0 + 2.5 * r[(i + 3) % 8]
        y = by + vy * t - 0.5 * 30.0 * t * t
        if y < 0.05:
            continue
        fade = max(0.0, 1.0 - t / 0.75)
        out.append(_box((bx + vx * t, y, bz + vz * t), (0.09, 0.09, 0.09), (255, 220, 140), emit=1.0, unlit=True,
                        cast=False, alpha=fade))
    return out


# ------------------------------------------------------------------ deck chunks (cached)
_CACHE = {}


def _chunk_static(ci, lod):
    """Static geometry of chunk ci (z Z_START + 16 ci .. +16). lod 0 full, 1 far (deck/kerbs/piers only)."""
    key = ('chunk', ci, lod)
    if key in _CACHE:
        return _CACHE[key]
    za = Z_START + CHUNK * ci
    zb = za + CHUNK
    zc = (za + zb) / 2
    out = []
    col = CONC if ci % 2 == 0 else CONC_B
    # deck slab (top at y = 0) + fascia band
    out.append(_box((0, -0.5, zc), (2 * DECK_HW, 1.0, CHUNK), col))
    out.append(_box((-DECK_HW - 0.02, -0.55, zc), (0.1, 0.9, CHUNK), CONC_SIDE))
    out.append(_box((DECK_HW + 0.02, -0.55, zc), (0.1, 0.9, CHUNK), CONC_SIDE))
    # kerbs + dark wet gutters
    for s in (-1, 1):
        out.append(_box((s * (KERB_IN + DECK_HW) / 2, 0.16, zc), (DECK_HW - KERB_IN, 0.32, CHUNK - 0.12), KERB))
        out.append(_box((s * (KERB_IN - 0.25), 0.0, zc), (0.5, 0.04, CHUNK), GUTTER))
    # piers: two legs + crossbeam at the chunk start
    for s in (-1, 1):
        out.append({'kind': 'cyl', 'pos': (s * 2.9, (WATER_Y - 2.0 - 1.0) / 2, za), 'radius': 0.75,
                    'height': -WATER_Y + 1.0, 'segments': 10, 'color': CONC_SIDE})
    out.append(_box((0, -1.45, za), (7.4, 0.9, 1.3), CONC_SIDE))
    if lod == 0:
        # cross joints every 8 + worn centre dashes
        for j in range(2):
            zj = za + 8.0 * j
            out.append(_box((0, 0.0, zj), (2 * KERB_IN, 0.05, 0.16), JOINT))
            out.append(_box((0, 0.0, zj + 4.0), (0.2, 0.05, 2.6), SEAM))
        # pipe railing: posts every 4 + top rail + mid rail
        for s in (-1, 1):
            x = s * 3.86
            for j in range(4):
                out.append(_box((x, 0.75, za + 4.0 * j), (0.13, 1.2, 0.13), RAIL))
            out.append(_box((x, 1.36, zc), (0.11, 0.11, CHUNK), RAIL))
            out.append(_box((x, 0.82, zc), (0.08, 0.08, CHUNK), RAIL))
        # bollard every other chunk
        if ci % 2 == 1:
            s = 1 if ci % 4 == 1 else -1
            out.append({'kind': 'rcyl', 'pos': (s * 3.72, 0.62, za + 11.0), 'radius': 0.26, 'height': 0.6,
                        'round': 0.1, 'segments': 12, 'color': (44, 46, 52)})
        # puddles: one under each lamp (catches the glow) + 1-2 random ones
        r = _hash(ci, 1)
        for lz in lamp_z_list():
            if za <= lz < zb:
                s = lamp_side(lz)
                out.append(_puddle(s * 1.9, lz - 0.6 + r[0], 20 * r[1], 2.6 + 0.8 * r[2], 4.4 + 1.2 * r[3]))
        for k in range(1 + int(r[4] > 0.5)):
            q = _hash(ci, 10 + k)
            out.append(_puddle((q[0] - 0.5) * 4.6, za + 2 + 12 * q[1], 90 * q[2], 1.6 + 1.8 * q[3], 2.8 + 2.4 * q[4]))
    _CACHE[key] = out
    return out


def _end_static():
    if 'end' in _CACHE:
        return _CACHE['end']
    z = Z_END
    out = [_box((0, 0.16, z - 0.27), (2 * DECK_HW, 0.32, 0.54), KERB),
           _box((0, -0.55, z + 0.02), (2 * DECK_HW + 0.2, 0.9, 0.1), CONC_SIDE)]
    for j in range(5):
        out.append(_box((-3.86 + j * 1.93, 0.75, z - 0.25), (0.13, 1.2, 0.13), RAIL))
    out.append(_box((0, 1.36, z - 0.25), (2 * 3.86, 0.11, 0.11), RAIL))
    out.append(_box((0, 0.82, z - 0.25), (2 * 3.86, 0.08, 0.08), RAIL))
    # end piers
    for s in (-1, 1):
        out.append({'kind': 'cyl', 'pos': (s * 2.9, (WATER_Y - 3.0) / 2, z - 0.8), 'radius': 0.75,
                    'height': -WATER_Y + 1.0, 'segments': 10, 'color': CONC_SIDE})
    # life ring on a short post (screen-left corner)
    out.append(_box((-3.0, 1.0, z - 0.6), (0.16, 2.0, 0.16), RAIL))
    out.append({'kind': 'rcyl', 'pos': (-3.0, 1.55, z - 0.75), 'rot': (0, 90, 0), 'radius': 0.55, 'height': 0.2,
                'round': 0.09, 'segments': 16, 'color': (236, 96, 40)})
    out.append({'kind': 'rcyl', 'pos': (-3.0, 1.55, z - 0.86), 'rot': (0, 90, 0), 'radius': 0.3, 'height': 0.06,
                'round': 0.02, 'segments': 16, 'color': (40, 44, 48)})
    for a in (0, 90):
        out.append(_box((-3.0, 1.55, z - 0.76), (1.12 if a == 0 else 0.2, 0.2 if a == 0 else 1.12, 0.22),
                        (240, 240, 236)))
    _CACHE['end'] = out
    return out


def causeway_items(z0, z1, lamps_dead_from=None, t=0.0, wet=True, cam=None):
    """The pier between z0 and z1 (clamped to 20..420). Fresh list; cached static dicts are shared: never mutate."""
    z0 = max(Z_START, float(min(z0, z1)))
    z1 = min(Z_END, float(max(z0, z1)))
    out = []
    if z1 <= z0:
        return out
    cp = None if cam is None else np.asarray(cam['pos'], float)
    ci0 = int(math.floor((z0 - Z_START) / CHUNK))
    ci1 = int(math.ceil((z1 - Z_START) / CHUNK))
    for ci in range(max(0, ci0), min(int((Z_END - Z_START) / CHUNK), ci1)):
        zc = Z_START + CHUNK * (ci + 0.5)
        lod = 0
        if cp is not None and abs(zc - cp[2]) > 130.0:
            lod = 1
        items = _chunk_static(ci, lod)
        if not wet:
            items = [i for i in items if i.get('tex_key') != ('harbor', 'puddle')]
        out.extend(items)
    if z1 >= Z_END - 8:
        out.extend(_end_static())
    for lz in lamp_z_list():
        if not (z0 - 4 <= lz <= z1 + 4):
            continue
        out.extend(_lamp_static(lz))
        dead = lamps_dead_from is not None and lz >= float(lamps_dead_from)
        far = cp is not None and abs(lz - cp[2]) > 130.0
        if dead:
            bx, by, bz = lamp_bulb(lz)
            out.append(_box((bx, by + 0.08, bz), (0.6, 0.22, 0.42), BULB_OFF))
        else:
            out.extend(_lamp_light(lz, cone=False))
    return out


# ------------------------------------------------------------------ water
def _swell(x, z, t):
    h = (0.32 * np.sin(0.21 * x + 0.13 * z + 0.9 * t) + 0.22 * np.sin(-0.17 * x + 0.29 * z + 1.25 * t + 1.2)
         + 0.12 * np.sin(0.41 * x - 0.07 * z + 1.7 * t + 2.3))
    hx = (0.32 * 0.21 * np.cos(0.21 * x + 0.13 * z + 0.9 * t) - 0.22 * 0.17 * np.cos(-0.17 * x + 0.29 * z + 1.25 * t + 1.2)
          + 0.12 * 0.41 * np.cos(0.41 * x - 0.07 * z + 1.7 * t + 2.3))
    hz = (0.32 * 0.13 * np.cos(0.21 * x + 0.13 * z + 0.9 * t) + 0.22 * 0.29 * np.cos(-0.17 * x + 0.29 * z + 1.25 * t + 1.2)
          - 0.12 * 0.07 * np.cos(0.41 * x - 0.07 * z + 1.7 * t + 2.3))
    return h, hx, hz


def _view_window(cam, reach=150.0):
    """-> (x0, x1, z0, z1) water rectangle the camera sees (before fog swallows it)."""
    p = np.asarray(cam['pos'], float)
    tg = np.asarray(cam['target'], float)
    d = tg - p
    hd = np.array([d[0], d[2]])
    n = np.linalg.norm(hd)
    hd = hd / n if n > 1e-6 else np.array([0.0, 1.0])
    # how far the view reaches on the water: further when looking down from high up
    far = reach + 0.6 * max(0.0, p[1])
    pts = [p[[0, 2]] - hd * 12.0, p[[0, 2]] + hd * far]
    side = np.array([-hd[1], hd[0]])
    wide = 0.55 * far + 20.0
    corners = [pts[0] + side * 25.0, pts[0] - side * 25.0, pts[1] + side * wide, pts[1] - side * wide]
    xs = [c[0] for c in corners]
    zs = [c[1] for c in corners]
    return min(xs), max(xs), min(zs), max(zs), p, hd, far


def water_items(cam, t):
    """Sea around the pier as seen by cam (fresh list)."""
    t = float(t)
    out = [_box((0, WATER_Y - 0.45, 300), (3000, 0.2, 3000), SEA_B, cast=False)]
    x0, x1, z0, z1, p, hd, far = _view_window(cam)
    # rolling swell: long faceted strips parallel to X (crest lines), staggered per 36-unit run so the crests
    # break up; each strip tilts with the local wave slope (flat-shaded facets catch the key light)
    SW, SL = 3.2, 36.0
    j0, j1 = int(math.floor(z0 / SW)), int(math.ceil(z1 / SW))
    i0, i1 = int(math.floor(x0 / SL)), int(math.ceil(x1 / SL))
    for i in range(i0, i1 + 1):
        ph_i = 1.7 * math.sin(i * 2.3)
        xc = (i + 0.5) * SL
        for j in range(j0, j1 + 1):
            zc = (j + 0.5) * SW
            dx, dz = xc - p[0], zc - p[2]
            if dx * hd[0] + dz * hd[1] < -SL:
                continue
            if abs(xc) < SL and Z_START < zc < Z_END and False:
                continue
            w = 0.36 * zc + 0.8 * t + ph_i
            h = 0.38 * math.sin(w) + 0.12 * math.sin(2.1 * w + 0.5)
            g = 0.36 * (0.38 * math.cos(w) + 0.25 * math.cos(2.1 * w + 0.5))
            pitch = -math.degrees(math.atan(g))
            shade = 0.86 + 0.75 * h
            colr = _c((SEA[0] * shade, SEA[1] * shade, SEA[2] * shade))
            out.append({'kind': 'box', 'pos': (xc, WATER_Y + h - 0.15, zc), 'rot': (0.0, pitch, 0.0),
                        'size': (SL + 0.2, 0.3, SW * 1.08), 'color': colr, 'cast': False})
    # whitecaps: world lattice (cell 14), each lives ~4 s, only in the near window
    foam = _tex_foam()
    step = 14.0
    for i in range(int(math.floor(x0 / step)), int(math.ceil(x1 / step)) + 1):
        for j in range(int(math.floor(z0 / step)), int(math.ceil(z1 / step)) + 1):
            r = _CELLS.get((i, j))
            if r is None:
                r = _CELLS[(i, j)] = _hash(i + 500, j + 500, 9)
            if r[0] > 0.5:
                continue
            x, z = (i + r[1]) * step, (j + r[2]) * step
            if abs(x) < DECK_HW + 1.0 and Z_START < z < Z_END:
                continue
            dx, dz = x - p[0], z - p[2]
            dist = math.hypot(dx, dz)
            if dist > 110 or dx * hd[0] + dz * hd[1] < 0:
                continue
            per = 3.5 + 2.5 * r[3]
            ph = (t / per + r[4]) % 1.0
            a = math.sin(math.pi * ph) ** 2
            if a < 0.05:
                continue
            h, _, _ = _swell(x, z, t)
            M = mat_trs((x, WATER_Y + float(h) + 0.06, z), (r[5] * 180, -90, 0))
            out.append(_quad(M, (3.6 + 2.6 * r[6], 1.8 + 1.0 * r[7]), _tex_cap(), 'cap', 0.95 * a, lit=True))
    # foam rings round the pier legs within reach
    zl0 = max(Z_START, min(z0, z1)) - 1
    zl1 = min(Z_END, max(z0, z1)) + 1
    k0 = int(math.ceil((zl0 - Z_START) / CHUNK))
    k1 = int(math.floor((zl1 - Z_START) / CHUNK))
    for k in range(max(0, k0), min(25, k1) + 1):
        zz = Z_START + CHUNK * k
        if abs(zz - p[2]) > 120 or (zz - p[2]) * hd[1] < -20:
            continue
        for s in (-1, 1):
            h, _, _ = _swell(s * 2.9, zz, t)
            M = mat_trs((s * 2.9, WATER_Y + float(h) + 0.08, zz), (37 * k + 60 * t, -90, 0))
            out.append(_quad(M, 2.8 + 0.25 * math.sin(2.2 * t + k + s), foam, 'foam', 0.6, lit=True))
    return out


_CELLS = {}


# ------------------------------------------------------------------ fog wall
FOG_SEG = 20.0
FOG_Y0 = WATER_Y - 0.5
FOG_H = 52.0


def _wall_quad(xa, xb, z, img, key, alpha, y0=FOG_Y0, h=FOG_H, tint=None):
    M = mat_trs(((xa + xb) / 2, y0 + h / 2, z), (180, 0, 0))
    it = _quad(M, (xb - xa, h), img, key, alpha, decal=True, lit=True)
    if tint is not None:
        it['color'] = tint
    return it


def _dens(a, dense):
    a = max(0.0, min(1.0, a))
    if dense <= 0:
        return 0.0
    return 1.0 - (1.0 - a) ** dense if a < 1.0 else 1.0


def fog_wall_items(z_front, t, x_half=40.0, dense=1.0, tint=(255, 255, 255)):
    """The fog curtain with its front at z_front (fresh list each call)."""
    t = float(t)
    zf = float(z_front)
    xh = float(x_half)
    out = []
    n = int(math.ceil(2 * xh / FOG_SEG))
    xs0 = -n * FOG_SEG / 2
    # static stacked veils (front .. backstop): (dz, texture, alpha)
    layers = (
        (0.0, 'a', 0.82), (1.2, 'b', 0.75), (3.0, 'c', 0.8), (6.0, 'd', 0.9), (11.0, 'a', 0.97), (22.0, 'b', 1.0),
    )
    for dz, kind, a in layers:
        img = _tex_veil(kind)
        aa = _dens(a, dense)
        if aa <= 0.01:
            continue
        hh = FOG_H * (1.0 + 0.12 * (dz / 22.0))
        for j in range(n):
            xa = xs0 + j * FOG_SEG
            out.append(_wall_quad(xa, xa + FOG_SEG, zf + dz, img, 'veil_' + kind, aa, h=hh))
    # ground-fog aprons in front of the foot: over the sea and over the deck (no hard wall/ground line)
    ap = _tex_apron()
    for y, w, L in ((WATER_Y + 0.45, 2 * xh + 20.0, 16.0), (0.07, 2 * DECK_HW + 0.4, 9.0)):
        M = mat_trs((0.0, y, zf - L / 2 + 1.0), (0, -90, 0))
        out.append(_quad(M, (w, L), ap, 'apron', _dens(0.9 if y < 0 else 0.45, dense), decal=True, lit=True))
    # two sliding swirl layers (whole-period wrap: seamless for any t)
    for kind, dz, speed, a in (('a', 0.5, 1.3, 0.55), ('b', 2.2, -0.9, 0.5)):
        img = _tex_swirl(kind)
        aa = _dens(a, dense)
        o = (speed * t) % FOG_SEG
        for j in range(-1, n):
            xa = xs0 + j * FOG_SEG + o
            out.append(_wall_quad(xa, xa + FOG_SEG, zf + dz, img, 'swirl_' + kind, aa, h=FOG_H * 0.92))
    # rolling puffs: along the foot (rolling out a little, life cycles) and along the crest
    puff = _tex_puff()
    step = 6.0
    for i in range(int(-xh / step) - 1, int(xh / step) + 2):
        r = _hash(i + 300, 21)
        per = 7.0 + 4.0 * r[0]
        ph = (t / per + r[1]) % 1.0
        a = math.sin(math.pi * ph) ** 1.3
        x = i * step + (r[2] - 0.5) * step + 1.2 * math.sin(t * 0.3 + i)
        y = FOG_Y0 + 6.5 + 7.0 * r[3] + 1.5 * ph
        z = zf + 0.6 - 1.4 * ph
        sz = 9.0 + 5.0 * r[4]
        out.append(_quad(None, sz, puff, 'puff', _dens(0.42 * a, dense), lit=True, billboard=True, decal=True, pos=(x, y, z),
                         roll=(r[5] - 0.5) * 60 + 8.0 * t * (1 if r[6] < 0.5 else -1)))
        # crest puffs
        r2 = _hash(i + 900, 22)
        yc = FOG_Y0 + FOG_H * 0.74 + 5.0 * r2[0] + 1.2 * math.sin(t * 0.25 + 2 * i)
        xc = i * step + (r2[1] - 0.5) * step + 1.5 * math.sin(t * 0.2 + i * 1.7)
        out.append(_quad(None, 12.0 + 6.0 * r2[2], puff, 'puff', _dens(0.5, dense), lit=True, billboard=True, decal=True,
                         pos=(xc, yc, zf + 2.0 + 6.0 * r2[3]), roll=(r2[4] - 0.5) * 90 + 5.0 * t))
    if tuple(tint) != (255, 255, 255):
        out = [_tinted(it, tint) for it in out]
    return out


def _tinted(it, tint):
    """Copy of an image quad whose texture is multiplied by tint (textures cached per tint)."""
    key = (it['tex_key'], tuple(tint))
    img = _TEX.get(key)
    if img is None:
        arr = np.asarray(it['img'], float).copy()
        arr[..., :3] *= np.array(tint, float) / 255.0
        img = _TEX[key] = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')
    return dict(it, img=img, tex_key=key)


# ------------------------------------------------------------------ haze
def haze_items(cam, t, density=1.0):
    """Thin mist sheets drifting across the view 4..40 units from the camera (world lattice along the view)."""
    t = float(t)
    if density <= 0:
        return []
    p = np.asarray(cam['pos'], float)
    tg = np.asarray(cam['target'], float)
    d = tg - p
    d = d / np.linalg.norm(d)
    img = _tex_sheet()
    out = []
    step = 3.0
    # lattice along the dominant horizontal axis of the view
    axis = 2 if abs(d[2]) >= abs(d[0]) else 0
    lo = p[axis] + (4.0 if d[axis] >= 0 else -40.0)
    hi = p[axis] + (40.0 if d[axis] >= 0 else -4.0)
    for j in range(int(math.floor(lo / step)), int(math.ceil(hi / step)) + 1):
        r = _hash(j + 2000, 31 + axis)
        c = j * step + (r[0] - 0.5) * step
        span = 28.0
        wind = 1.2 + 1.0 * r[1]
        u = ((r[2] * span + wind * t) % span) - span / 2        # lateral drift, wraps
        life = math.sin(math.pi * ((r[2] * span + wind * t) % span) / span)    # fade at the wrap
        pos = [0.0, 0.0, 0.0]
        pos[axis] = c
        other = 0 if axis == 2 else 2
        pos[other] = p[other] + u
        pos[1] = max(0.6, p[1] + (r[3] - 0.6) * 5.0)
        dist = abs(c - p[axis])
        near_fade = _ss(4.0, 12.0, dist) if True else 1.0
        a = 0.14 * float(near_fade) * life * min(2.0, density) * (0.6 + 0.4 * r[4])
        if a < 0.01:
            continue
        w = 9.0 + 7.0 * r[5]
        out.append(_quad(None, (w, w * 0.32), img, 'sheet', a, add=True, billboard=True, pos=tuple(pos),
                         roll=(r[6] - 0.5) * 10))
    return out


# ------------------------------------------------------------------ the far-end work spot
def _cage(pos, yaw=0.0, open_=0.0, tint=(214, 176, 60)):
    """Blocky crab cage ~1.6 x 1.0 x 1.0: yellow-coated frame bars + see-through dark mesh + a float."""
    x, y, z = pos
    M = mat_trs((x, y, z), (yaw, 0, 0))
    out = []

    def b(c, s, col, **kw):
        out.append({'kind': 'box', 'm': M @ trans(*c), 'size': s, 'color': col, **kw})
    L, H, D = 1.6, 1.0, 1.0
    for sx in (-1, 1):
        for sz in (-1, 1):
            b((sx * L / 2, H / 2, sz * D / 2), (0.08, H, 0.08), tint)
        b((sx * L / 2, H, 0), (0.08, 0.08, D), tint)
        b((sx * L / 2, 0.04, 0), (0.08, 0.08, D), tint)
    for sz in (-1, 1):
        b((0, H, sz * D / 2), (L, 0.08, 0.08), tint)
        b((0, 0.04, sz * D / 2), (L, 0.08, 0.08), tint)
    b((0, 0.03, 0), (L - 0.1, 0.05, D - 0.1), (60, 58, 52))
    # mesh walls (translucent dark) with vertical wire bars on the long sides
    b((0, H / 2, 0), (L - 0.06, H - 0.06, D - 0.06), (34, 40, 40), alpha=0.42, cast=False)
    for k in range(1, 6):
        for sz in (-1, 1):
            b((-L / 2 + k * L / 6, H / 2, sz * (D / 2 + 0.01)), (0.03, H, 0.03), (150, 150, 140))
    # door on top (+ open hinge)
    if open_ > 0:
        out.append({'kind': 'box', 'm': M @ trans(0.2, H, -D / 2) @ rot_x(-100 * open_) @ trans(0, 0, D / 4),
                    'size': (0.7, 0.05, D / 2), 'color': tint})
    else:
        b((0.2, H + 0.02, 0), (0.7, 0.05, 0.5), tint)
    # bait bag + float
    b((0, 0.3, 0), (0.25, 0.4, 0.25), (190, 80, 50))
    out.append({'kind': 'sphere', 'm': M @ trans(-L / 2 - 0.25, 0.25, 0.3), 'radius': 0.25, 'color': (236, 96, 40)})
    return out


def _rope_coil(pos):
    x, y, z = pos
    out = []
    for k in range(3):
        out.append({'kind': 'rcyl', 'pos': (x, y + 0.11 + 0.18 * k, z), 'radius': 0.62 - 0.06 * k, 'height': 0.2,
                    'round': 0.09, 'segments': 18, 'color': (196, 160, 104) if k % 2 == 0 else (178, 142, 90)})
    out.append({'kind': 'cyl', 'pos': (x, y + 0.5, z), 'radius': 0.24, 'height': 0.06, 'segments': 12,
                'color': (60, 50, 40)})
    return out


def _bucket(pos, col):
    x, y, z = pos
    return [{'kind': 'cyl', 'pos': (x, y + 0.42, z), 'radius': 0.42, 'height': 0.84, 'segments': 14, 'color': col},
            {'kind': 'cyl', 'pos': (x, y + 0.85, z), 'radius': 0.36, 'height': 0.02, 'segments': 14,
             'color': (40, 50, 50)},
            _box((x, y + 0.88, z), (0.84, 0.04, 0.04), (60, 60, 60))]


def _cleat(pos):
    x, y, z = pos
    return [_box((x, y + 0.12, z), (0.3, 0.24, 0.5), (46, 48, 54), bevel=True),
            _box((x, y + 0.3, z), (0.24, 0.12, 1.1), (46, 48, 54), bevel=True)]


def cages_items(t=0.0):
    """Far-end work spot (cached unless props_fog provides the props)."""
    key = 'cages'
    if key in _CACHE:
        return list(_CACHE[key])
    try:
        import props_fog as PF
    except Exception:
        PF = None
    out = []
    cages = [((-2.5, 0.0, 412.0), 8, 0.0), ((-2.4, 1.02, 411.8), -6, 0.0), ((2.3, 0.0, 413.5), -14, 0.0),
             ((1.7, 0.0, 404.2), 32, 1.0)]
    for pos, yaw, op in cages:
        done = False
        if PF is not None:
            try:
                out += PF.prop('crab_cage', pos=pos, rot=(yaw, 0, 0), open=op)
                done = True
            except Exception:
                done = False
        if not done:
            out += _cage(pos, yaw, op)
    rope = (3.0, 0.0, 409.0)
    done = False
    if PF is not None:
        try:
            out += PF.prop('rope_coil', pos=rope)
            done = True
        except Exception:
            pass
    if not done:
        out += _rope_coil(rope)
    out += _cleat((3.58, 0.32, 407.0))
    out.append(_box((3.25, 0.06, 408.0), (0.14, 0.12, 2.0), (180, 146, 96)))       # rope run to the cleat
    out += _bucket((-2.9, 0.0, 405.6), (236, 110, 40))
    out += _bucket((-1.9, 0.0, 416.2), (222, 226, 224))
    out.append(_box((2.5, 0.45, 417.0), (1.3, 0.9, 1.0), (140, 104, 66), bevel=True))   # crate
    out.append({'kind': 'sphere', 'pos': (2.2, 1.15, 417.0), 'radius': 0.3, 'color': (236, 96, 40)})
    out.append({'kind': 'sphere', 'pos': (2.8, 1.12, 416.8), 'radius': 0.27, 'color': (240, 236, 228)})
    _CACHE[key] = out
    return list(out)


# ------------------------------------------------------------------ landmarks
FOG_Z = {'s01': 150.0, 's02': 436.0, 's03': 436.0, 's07': 388.0, 's10': 236.0, 's12': 60.0, 's13': 26.0}

HARBOR = {
    'trap_spot': (-0.9, 0.0, 407.5),
    'marcus_spot': (1.7, 0.0, 410.0),
    'rope_toss': (2.6, 0.0, 408.4),
    'cage_drop': (1.5, 0.0, 405.0),
    'run_start': (0.0, 0.0, 398.0),
    'eli_lane': -1.3,
    'marcus_lane': 1.3,
    'mimic_line': [(-2.4, 0.0, 386.0), (-0.6, 0.0, 387.5), (1.1, 0.0, 386.5), (2.6, 0.0, 388.0)],
    'run_mid': (0.0, 0.0, 220.0),
    'tessa_spot': (0.4, 0.0, 229.0),
    'caleb_spot': (-1.3, 0.0, 223.2),
    'bridge_approach': (0.0, 0.0, 30.0),
    'far_end': (0.0, 0.0, 420.0),
    'yaw': {'trap_spot': 180.0, 'marcus_spot': 200.0, 'run': 180.0, 'mimic_line': 180.0, 'tessa_spot': 180.0,
            'caleb_spot': 180.0, 'town': 180.0, 'sea': 0.0},
}


def track_run_cam(z, fov=38.0, x=0.0):
    """Camera 21 ahead of runners at z (toward the town), looking back at them; the pier converges behind them."""
    return {'pos': (x + 0.6, 7.5, z - 21.0), 'target': (x, 4.4, z + 1.0), 'fov': fov}


def pov_back_cam(z, fov=46.0):
    """Eli's look back from z: straight down the pier toward the sea / fog, lamps receding."""
    return {'pos': (-1.3, 4.6, z), 'target': (-0.3, 3.2, z + 60.0), 'fov': fov}


def side_run_cam(z, fov=40.0):
    """Side profile tracking (runners at z, lane x ~ -1.3), from beside the railing on the +X side."""
    return {'pos': (9.5, 3.0, z - 1.0), 'target': (-1.0, 2.8, z), 'fov': fov}


CAMS = {
    # S02 b2: high above the pier on the town side looking out along it; boys tiny among the cages at the end,
    # the fog wall (FOG_Z['s02']) beyond.  Use harbor_look('overcast', fog=0.55) so the end is not washed out.
    'aerial_far': {'pos': (4.0, 48.0, 318.0), 'target': (0.0, 0.0, 405.0), 'fov': 40},
    # S03 b1: medium on Eli at trap_spot facing camera, cages screen-left, fog wall behind.
    'trap_medium': {'pos': (0.6, 3.9, 381.5), 'target': (-0.8, 4.3, 407.5), 'fov': 31},
    # S07/S08 run: see track_run_cam(z); this is it at run_mid.
    'track_run': track_run_cam(220.0),
    # S07 b1 / S10: look back down the empty pier from bridge-side (z 120) to the fog.
    'pov_back': pov_back_cam(120.0),
    # S07 b2: wide on the fog wall front, mimics stepping out (from the boys' side, low).
    'mimic_wide': {'pos': (0.5, 3.2, 368.0), 'target': (0.3, 4.2, 388.0), 'fov': 44},
    'side_run': side_run_cam(220.0),
}


# ------------------------------------------------------------------ looks
def harbor_look(kind, center=None, radius=30, fog=1.0):
    """Look dict for 'overcast' | 'flashback' | 'night'."""
    if kind == 'overcast':
        sky = {'top': (176, 184, 192), 'horizon': (224, 228, 231), 'bottom': (214, 219, 222), 'stars': 0.0,
               'glow': {'dir': (0.4, 0.55, 0.6), 'color': (255, 255, 248), 'size': 22.0, 'strength': 0.18}}
        light = {'dir': (0.35, -0.85, 0.42), 'ambient': 0.74, 'key': 0.36,
                 'color': (255, 252, 246), 'ambient_color': (226, 232, 238)}
        post = {'bloom': 0.32, 'vignette': 0.2, 'grade': (250, 252, 255), 'saturation': 0.88}
        fg = {'color': (224, 228, 231), 'start': -20.0, 'end': 200.0, 'max': 0.96}
        st = 0.24
    elif kind == 'flashback':
        sky = {'top': (140, 152, 170), 'horizon': (196, 205, 216), 'bottom': (186, 196, 208), 'stars': 0.0}
        light = {'dir': (0.35, -0.85, 0.42), 'ambient': 0.72, 'key': 0.34,
                 'color': (226, 236, 252), 'ambient_color': (200, 214, 236)}
        post = {'bloom': 0.18, 'vignette': 0.34, 'grade': (228, 238, 255), 'saturation': 0.42}
        fg = {'color': (196, 205, 216), 'start': -25.0, 'end': 170.0, 'max': 0.97}
        st = 0.24
    elif kind == 'night':
        sky = {'top': (6, 10, 30), 'horizon': (30, 42, 72), 'bottom': (24, 34, 58), 'stars': 0.12,
               'glow': {'dir': (-0.3, 0.5, 1.0), 'color': (120, 140, 200), 'size': 10.0, 'strength': 0.2}}
        light = {'dir': (0.25, -0.7, 0.62), 'ambient': 0.56, 'key': 0.5,
                 'color': (176, 196, 244), 'ambient_color': (122, 142, 204)}
        post = {'bloom': 0.38, 'vignette': 0.32, 'grade': (228, 236, 255), 'saturation': 1.0}
        fg = {'color': (30, 42, 70), 'start': -10.0, 'end': 150.0, 'max': 0.94}
        st = 0.3
    else:
        raise ValueError('harbor_look: unknown kind %r' % (kind,))
    d = {'sky': sky, 'light': light, 'post': post}
    fog = float(fog)
    if fog > 0:
        f = dict(fg)
        f['start'] = fg['start'] / fog
        f['end'] = fg['end'] / fog
        f['max'] = min(0.99, fg['max'] * min(1.0, fog ** 0.5))
        d['fog'] = f
    sh = {'strength': st, 'radius': radius, 'soft': 1.8}
    if center is not None:
        sh['center'] = tuple(center)
    d['shadows'] = sh
    return d
