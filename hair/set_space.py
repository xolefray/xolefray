"""set_space.py - SNEEZE film: deep-space sets.  MARS + the satellite BONK (S05), the MILKY WAY as a flat glowing
spiral galaxy with the probe zipping out of it (S08), EARTH knocked backwards out of orbit like a billiard ball
(S08) and ICY EARTH (S09).  Low-poly, flat-shaded facets (icosphere meshes grouped by colour, lit by the key
light so the terminator reads facet by facet), glowing additive bits.  Built on set_launch's mesh kit.

CONTRACT
    space_scene(t, scene='mars', **state) -> [items]     everything for one sub-scene:
        scene='mars'    state: bonk_t=1.0 (time the satellite hits), sat_scale=2.2
                        satellite flies in from the lower right, BONKs Mars at MARS['hit'] at t = bonk_t
                        (white star burst + dust puff + a little Mars wobble), then tumbles away.
        scene='galaxy'  state: probe=0..1 (0 = at its start inside the disc, 1 = flown past the camera side),
                        spin=0.0 (deg, slow galaxy rotation if you want it)
        scene='earth'   state: recoil=0..1 (Earth knocked back along SPACE_EARTH['recoil_dir']),
                        blast_t=None (s since the blast: flash + ring + puffs at the far side),
                        ice=0..1, moon=True, orbit=True (dashed orbit line Earth is knocked off), sun=False
        Each scene also gets a sparkle-star backdrop; use SPACE_LOOK (or space_look()) for sky stars + light.
    mars_items(pos=MARS['center'], r=MARS_R, rot=(0,0,0)) -> items     faceted red Mars, dented craters, ice cap
    earth_items(pos=EARTH['center'], rot=(0,0,0), ice=0.0, r=EARTH_R, clouds=True) -> items
        faceted blue/green Earth; ice 0..1 freezes it from the poles down (flat white / pale-blue facets +
        ice shards); ice=1 = fully frozen.  Cached per 0.05 of ice.
    galaxy_items(center=GALAXY['center'], t=0.0, spin=0.0) -> items   flat spiral galaxy (glowing faceted chunks)
    sun_items(pos, r=30) -> items      glowing faceted sun + halo
    stars_items(center, radius=900, n=60, seed=1) -> items   twinkly sparkle sprites on a far shell (cached)
    earth_recoil_pos(k) -> (x,y,z)     Earth centre for recoil k (eased in the caller as you like)
    sat_bonk(t, bonk_t) -> (4x4, hit)  satellite matrix at time t and whether it has hit (for your own FX)
    probe_path(k) -> (pos, 4x4)        probe matrix for the galaxy shot
    MARS, GALAXY, SPACE_EARTH          landmarks;  CAMS 'mars', 'galaxy', 'earth_recoil', 'earth_ice'
    SPACE_LOOK / space_look(stars=1.0)  space look (fx_ss.SPACE_LOOK colours, key light from the upper left)
LAYOUT (far apart, never rendered together):  Mars (0, 3000, 0) r 24;  galaxy (0, 6000, 0) r 170 (disc tilted
    ~62 deg toward camera);  Earth (0, 9000, 0) r 24 (recoils up-left + away by up to 80 units).
FRAMING: subjects are kept in y 250-1080 (captions sit at 1105-1330).
"""
import math

import numpy as np

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m
import props as P
import set_launch as SL
from set_launch import G, _GEO, _hull, _mi, _unit, _rng, sprite, frus_geo, rock_geo, ico_points

try:
    import fx_ss as FX
except Exception:            # fx module is owned by another agent; keep working without it
    FX = None

# ---------------------------------------------------------------- layout
MARS_C = np.array([0.0, 3000.0, 0.0])
MARS_R = 24.0
GAL_C = np.array([0.0, 6000.0, 0.0])
GAL_R = 170.0
GAL_TILT = -48.0                       # disc pitch (deg)
EARTH_C = np.array([0.0, 9000.0, 0.0])
EARTH_R = 24.0
SUN_DIR = _unit((-0.75, 0.45, 0.5))     # toward the sun (upper left, in front)


def _q(c, step=6):
    return tuple(int(min(255, max(0, round(v / step) * step))) for v in c)


# ================================================================ faceted planet kit
def _sphere_base(n_sub, jit_key, jitter, dent=None):
    """Icosphere verts (with per-vertex radial jitter + optional crater dents) and outward faces."""
    key = ('sph', n_sub, jit_key)
    if key in _GEO:
        return _GEO[key]
    V, F = ico_points(n_sub)
    r = _rng(jit_key, 3)
    rad = 1.0 + r.uniform(-jitter, jitter, len(V))
    if dent is not None:
        rad = rad - np.array([dent(v) for v in V])
    V = V * rad[:, None]
    out = []
    for f in F:
        a, b, c = V[f[0]], V[f[1]], V[f[2]]
        n = np.cross(b - a, c - a)
        out.append(list(f) if np.dot(n, a + b + c) > 0 else [f[0], f[2], f[1]])
    g = (key, V, out)
    _GEO[key] = g
    return g


def _grouped(key, base, colfn):
    """-> [(geo, colour)] one mesh per facet colour."""
    if key in _GEO:
        return _GEO[key]
    bkey, V, F = base
    groups = {}
    for fi, f in enumerate(F):
        n = _unit(V[f[0]] + V[f[1]] + V[f[2]])
        c = _q(colfn(fi, n))
        groups.setdefault(c, []).append(f)
    res = []
    for c, fs in groups.items():
        res.append(((key, c), V, fs))
    _GEO[key] = res
    return res


def _planet(groups, M, **kw):
    return [_mi(g, M, g[0][1], **kw) for g in groups]


# ---------------------------------------------------------------- MARS
_CRATERS = [((-0.45, 0.35, 0.82), 0.30, 0.07), ((0.35, -0.25, 0.9), 0.22, 0.06), ((0.05, 0.55, 0.83), 0.16, 0.05),
            ((-0.2, -0.55, 0.8), 0.2, 0.06), ((0.7, 0.35, 0.6), 0.18, 0.05), ((-0.8, -0.1, 0.55), 0.17, 0.05),
            ((0.25, 0.05, 0.97), 0.1, 0.04), ((0.5, -0.7, 0.5), 0.15, 0.05), ((-0.5, 0.75, -0.4), 0.2, 0.06),
            ((0.6, 0.2, -0.75), 0.25, 0.06)]
_CR = [(_unit(d), math.cos(rr), dp) for d, rr, dp in _CRATERS]


def _crater_amt(v):
    n = _unit(v)
    best = 0.0
    for d, cmin, dp in _CR:
        c = float(np.dot(n, d))
        if c > cmin:
            u = (c - cmin) / (1 - cmin)          # 0 at the rim .. 1 at the centre
            best = max(best, dp * min(1.0, u * 2.2))
    return best


def _crater_rim(n):
    for d, cmin, dp in _CR:
        c = float(np.dot(n, d))
        w = (1 - cmin) * 0.35
        if cmin - w < c <= cmin + w * 0.2:
            return True
    return False


def mars_items(pos=None, r=MARS_R, rot=(0, 0, 0)):
    pos = tuple(MARS_C) if pos is None else pos
    base = _sphere_base(3, 11, 0.025, dent=_crater_amt)

    def col(fi, n):
        rr = _rng(12, fi)
        if n[1] > 0.9:
            return (244, 236, 230)
        if _crater_amt(n) > 0.015:
            return (136, 52, 38)
        if _crater_rim(n):
            return (240, 146, 96)
        band = 0.5 + 0.5 * math.sin(n[1] * 6.0 + n[0] * 2.5 + n[2] * 1.5)
        if rr.random() < 0.12:
            return (222, 116, 70)
        return (206, 90, 54) if band > 0.45 else (186, 74, 46)
    groups = _grouped(('mars_g',), base, col)
    M = mat_trs(pos, rot, (r, r, r))
    out = _planet(groups, M, cast=False)
    out.append(sprite(pos, r * 2.7, (255, 120, 70), 0.28))
    return out


# ---------------------------------------------------------------- EARTH
_CONT = [((-0.7, 0.35, 0.6), 32, 'g'), ((-0.3, -0.25, 0.9), 22, 'g'), ((-0.9, -0.3, 0.2), 18, 'd'),
         ((0.3, 0.45, 0.85), 24, 'g'), ((0.6, -0.4, 0.7), 20, 'g'), ((0.85, 0.3, 0.3), 22, 'd'),
         ((-0.4, 0.85, -0.2), 18, 'g'), ((0.5, 0.1, -0.85), 26, 'g'), ((-0.6, -0.6, -0.5), 20, 'g')]


def _land(n):
    best, kind = -1.0, None
    for d, deg, kd in _CONT:
        dd = float(np.dot(n, _unit(d)))
        wob = 0.05 * math.sin(n[0] * 9.1 + n[1] * 4.3) + 0.04 * math.sin(n[2] * 11.7 - n[0] * 6.1)
        m = dd - math.cos(math.radians(deg)) + wob
        if m > best:
            best, kind = m, kd
    return best > 0, kind


def _ice_level(fi, n):
    """0 (freezes first: poles) .. 1 (last: equator)."""
    r = _rng(31, fi)
    return max(0.0, min(1.0, 1.05 - abs(float(n[1])) * 1.1 + r.uniform(-0.12, 0.12)))


def _earth_groups(iq):
    base = _sphere_base(3, 21, 0.018)
    k = iq / 20.0

    def col(fi, n):
        r = _rng(22, fi)
        polar = abs(n[1]) > 0.9 + 0.03 * math.sin(n[0] * 7)
        if polar or k >= 0.999 or _ice_level(fi, n) * 0.95 < k:
            return [(242, 248, 255), (214, 234, 252), (228, 240, 254), (196, 222, 246)][int(r.integers(0, 4))]
        land, kind = _land(n)
        if land:
            if kind == 'd':
                return (226, 196, 112) if r.random() < 0.7 else (206, 172, 96)
            return (100, 196, 84) if r.random() < 0.6 else (72, 170, 76)
        return (40, 126, 232) if r.random() < 0.7 else (54, 144, 244)
    return _grouped(('earth_g', iq), base, col)


def _shards(iq):
    key = ('shards', iq)
    if key in _GEO:
        return _GEO[key]
    r = _rng(41, 0)
    parts_a, parts_b = [], []
    k = iq / 20.0
    for i in range(70):
        n = _unit(r.normal(size=3))
        lvl = _ice_level(1000 + i, n)
        if lvl >= k * 1.05 - 0.05 or k < 0.3:
            continue
        h = r.uniform(0.06, 0.16) * min(1.0, (k - lvl) * 3 + 0.3)
        g = frus_geo(4, 0.035, 0.0, h)
        M = trans(*(n * (1.0 + h * 0.3))) @ SL._align_y(n) @ rot_y(r.uniform(0, 90)) @ trans(0, h / 2 - h * 0.3, 0)
        (parts_a if i % 2 else parts_b).append((g[1], g[2], M))
    res = []
    if parts_a:
        res.append((SL._merge(('shard_a', iq), parts_a), (236, 246, 255)))
    if parts_b:
        res.append((SL._merge(('shard_b', iq), parts_b), (186, 218, 248)))
    _GEO[key] = res
    return res


def _clouds():
    if ('eclouds',) in _GEO:
        return _GEO[('eclouds',)]
    r = _rng(51, 0)
    parts = []
    for i in range(16):
        n = _unit(r.normal(size=3))
        e1 = _unit(np.cross(n, (0, 1, 0)) if abs(n[1]) < 0.9 else np.cross(n, (1, 0, 0)))
        for j in range(3):
            g = rock_geo(300 + (i * 3 + j) % 7, 0, 0.2, (0.07, 0.025, 0.05))
            q = n * 1.035 + e1 * (j - 1) * 0.08
            M = trans(*q) @ SL._align_y(n) @ scale_m(1.3 if j == 1 else 1.0)
            parts.append((g[1], g[2], M))
    g = SL._merge(('eclouds',), parts)
    _GEO[('eclouds',)] = g
    return g


def earth_items(pos=None, rot=(0, 0, 0), ice=0.0, r=EARTH_R, clouds=True):
    pos = tuple(EARTH_C) if pos is None else tuple(pos)
    iq = int(round(max(0.0, min(1.0, float(ice))) * 20))
    M = mat_trs(pos, rot, (r, r, r))
    out = _planet(_earth_groups(iq), M, cast=False)
    for g, c in _shards(iq):
        out.append(_mi(g, M, c, cast=False))
    if clouds:
        out.append(_mi(_clouds(), M, (250, 252, 255), cast=False))
    atm = (80, 160, 255) if iq < 10 else (190, 225, 255)
    out.append(sprite(pos, r * 2.75, atm, 0.5))
    return out


def moon_items(pos, r=6.5):
    base = _sphere_base(2, 61, 0.05)

    def col(fi, n):
        rr = _rng(62, fi)
        return (206, 208, 220) if rr.random() < 0.6 else (176, 180, 196)
    return _planet(_grouped(('moon_g',), base, col), mat_trs(pos, (0, 0, 0), (r, r, r)), cast=False)


def sun_items(pos, r=30.0):
    base = _sphere_base(2, 71, 0.03)

    def col(fi, n):
        rr = _rng(72, fi)
        return (255, 236, 120) if rr.random() < 0.6 else (255, 200, 80)
    out = _planet(_grouped(('sun_g',), base, col), mat_trs(pos, (0, 0, 0), (r, r, r)), unlit=True, emit=1.0,
                  cast=False)
    out.append(sprite(pos, r * 3.2, (255, 220, 120), 0.9))
    out.append(sprite(pos, r * 7.0, (255, 170, 80), 0.35))
    return out


# ---------------------------------------------------------------- stars backdrop
_STARS = {}


def stars_items(center, radius=900.0, n=60, seed=1):
    key = (tuple(np.round(center, 1)), radius, n, seed)
    if key not in _STARS:
        r = _rng(seed, 9)
        out = []
        for i in range(n):
            d = _unit(r.normal(size=3))
            if d[2] > 0.6:          # keep them mostly behind the subjects (cameras sit on +Z)
                d[2] = -d[2]
            p = np.asarray(center) + d * radius
            s = r.uniform(5, 14) * radius / 900
            col = [(255, 255, 255), (200, 220, 255), (255, 230, 200)][i % 3]
            out.append(sprite(p, s, col, r.uniform(0.5, 1.0), kind='sparkle'))
        _STARS[key] = out
    return list(_STARS[key])


# ================================================================ MARS BONK
MARS_HIT_N = _unit((0.42, -0.18, 0.89))           # hit point normal (lower right, facing the camera)
MARS_HIT = MARS_C + MARS_HIT_N * MARS_R
_IN_DIR = _unit((0.85, -0.42, 0.3))               # satellite comes FROM this direction (lower right, near camera)
_OUT_DIR = _unit((0.85, 0.35, 0.4))                # tumbles away up-right after the bonk


def sat_bonk(t, bonk_t=1.0, speed=60.0, scale=3.0):
    """Satellite matrix at t: flies along -_IN_DIR into MARS_HIT, reaches it at bonk_t, then tumbles away."""
    dt = float(t) - float(bonk_t)
    front = MARS_HIT + MARS_HIT_N * 1.4 * scale
    if dt < 0:
        p = front + _IN_DIR * speed * (-dt)
        R = SL._align_y(-_IN_DIR) @ rot_y(25)
        hit = False
    else:
        p = front + _OUT_DIR * (14.0 * dt + 2.0 * dt * dt) + MARS_HIT_N * 3.0 * min(dt, 0.3)
        R = SL._align_y(-_IN_DIR) @ rot_x(-400 * dt) @ rot_z(260 * dt)
        hit = True
    return trans(*p) @ R @ scale_m(scale), hit


def _bonk_fx(dt):
    out = []
    if dt < 0 or dt > 1.4:
        return out
    c = MARS_HIT + MARS_HIT_N * 1.0
    if dt < 0.22:
        k = 1 - dt / 0.22
        out.append(sprite(c, 26 * (0.6 + 0.6 * (1 - k)), (255, 255, 240), k))
        out.append(sprite(c, 60 * (1 - k * 0.5), (255, 200, 140), 0.6 * k))
    # cartoon star burst: flat faceted 4-point stars flying out along the surface
    e1 = _unit(np.cross(MARS_HIT_N, (0, 1, 0)))
    e2 = np.cross(MARS_HIT_N, e1)
    for i in range(7):
        a = 2 * math.pi * i / 7 + 0.3
        d = e1 * math.cos(a) + e2 * math.sin(a) + MARS_HIT_N * 0.6
        q = c + _unit(d) * (4 + 30 * (1 - (1 - min(1.0, dt / 0.9)) ** 2))
        al = max(0.0, 1 - dt / 1.1)
        out.append(sprite(q, 7.0 * al + 1, (255, 240, 150), al, kind='sparkle'))
    if FX is not None:
        for j in range(3):
            out += FX.puff(c + e1 * (j - 1) * 3.5, dt * 0.9, seed=70 + j, size=4.5, color=(226, 140, 96))
    return out


def _mars_scene(t, bonk_t=1.0, sat_scale=3.0):
    dt = t - bonk_t
    wob = np.zeros(3)
    if dt > 0:
        wob = -MARS_HIT_N * 1.2 * math.exp(-dt * 4) * math.sin(dt * 30)
    out = mars_items(tuple(MARS_C + wob))
    M, _hit = sat_bonk(t, bonk_t, scale=sat_scale)
    out += SL.satellite_items(m=M, t=t)
    out += _bonk_fx(dt)
    out += stars_items(tuple(MARS_C), 900, 50, seed=3)
    out += sun_items(tuple(MARS_C + SUN_DIR * 1400), 40)
    return out


# ================================================================ GALAXY
_GAL_ROT = rot_x(GAL_TILT) @ rot_z(8)


def _gal_static():
    if 'gal' in _STARS:
        return _STARS['gal']
    r = _rng(81, 0)
    cols = [(255, 244, 214), (190, 210, 255), (150, 180, 255), (255, 170, 226), (210, 160, 255)]
    parts = {i: [] for i in range(len(cols))}
    octa = _hull(('octa',), [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)])
    tetra = _hull(('tetra',), [(1, 0.2, 1), (-1, -0.3, 1), (0, 0.4, -1.2), (0.2, 1.1, 0.1)])
    glows = []
    arms = 4
    for a in range(arms):
        th0 = 2 * math.pi * a / arms
        for i in range(200):
            u = (i + r.uniform(0, 1)) / 200            # 0 core .. 1 rim
            rad = 16 + GAL_R * (u ** 0.9)
            th = th0 + 3.6 * u + r.normal(0, 0.07 + 0.05 * u)
            x = rad * math.cos(th) + r.normal(0, 2 + 5 * u)
            z = rad * math.sin(th) + r.normal(0, 2 + 5 * u)
            y = r.normal(0, 1.5)
            s = r.uniform(1.6, 3.6) * (1.4 - u * 0.5)
            ci = 0 if u < 0.15 else int(r.choice([1, 1, 2, 3, 4, 1]))
            geo = octa if r.random() < 0.6 else tetra
            M = trans(x, y, z) @ rot_y(r.uniform(0, 360)) @ rot_x(r.uniform(0, 360)) @ scale_m(s, s * 0.6, s)
            parts[ci].append((geo[1], geo[2], M))
            if i % 12 == 0:
                glows.append(((x, y, z), 40 + 26 * (1 - u), cols[ci]))
    for i in range(160):                         # bulge
        d = _unit(r.normal(size=3)) * r.uniform(0, 26) * np.array([1, 0.45, 1])
        s = r.uniform(1.2, 3.0)
        M = trans(*d) @ rot_y(r.uniform(0, 360)) @ rot_x(r.uniform(0, 360)) @ scale_m(s)
        parts[0].append((octa[1], octa[2], M))
    items = []
    for ci, pl in parts.items():
        if pl:
            g = SL._merge(('galaxy', ci), pl)
            items.append((g, cols[ci]))
    _STARS['gal'] = (items, glows)
    return _STARS['gal']


def galaxy_items(center=None, t=0.0, spin=0.0):
    center = GAL_C if center is None else np.asarray(center, float)
    items, glows = _gal_static()
    B = trans(*center) @ _GAL_ROT @ rot_y(spin)
    out = [_mi(g, B, c, unlit=True, emit=0.6, cast=False) for g, c in items]
    # flat glowing disc under the chunks + core glare
    disc = {'kind': 'quad', 'size': (GAL_R * 2.6, GAL_R * 2.6), 'img': P._radial('glow', (120, 140, 255)),
            'tex_key': ('sl_glow', (120, 140, 255)), 'm': B @ rot_x(-90), 'blend': 'add', 'unlit': True,
            'emit': 1.0, 'cast': False, 'alpha': 0.3}
    out.append(disc)
    out.append(dict(disc, size=(GAL_R * 0.9, GAL_R * 0.9), img=P._radial('glow', (255, 220, 170)),
                    tex_key=('sl_glow', (255, 220, 170)), alpha=0.5))
    for p, s, c in glows:
        out.append(sprite(tuple((B @ np.array([p[0], p[1], p[2], 1.0]))[:3]), s, c, 0.14))
    out.append(sprite(tuple(center), 60, (255, 236, 200), 0.55))
    return out


GAL_CAM_POS = GAL_C + np.array([60.0, -150.0, 760.0])
PROBE_START = GAL_C + (_GAL_ROT @ np.array([80.0, 0.0, 95.0, 0.0]))[:3]    # "you are here" in an outer arm
_fwd = _unit(GAL_C - GAL_CAM_POS)
_rgt = _unit(np.cross(_fwd, (0, 1, 0)))
_upv = np.cross(_rgt, _fwd)
PROBE_END = GAL_CAM_POS + _fwd * 300.0 + _rgt * 110.0 - _upv * 75.0        # zips out to the lower right, in profile


def probe_path(k, scale=14.0):
    k = max(0.0, min(1.0, float(k)))
    e = k * k * (3 - 2 * k) * 0.3 + k ** 2.2 * 0.7
    p = PROBE_START + (PROBE_END - PROBE_START) * e
    d = PROBE_END - PROBE_START
    M = trans(*p) @ SL._align_y(d) @ rot_y(140 * k) @ scale_m(scale)
    return tuple(p), M


def _probe_trail(k, scale=14.0):
    out = []
    if k <= 0.01:
        return out
    p, M = probe_path(k, scale)
    p = np.array(p)
    d = _unit(PROBE_END - PROBE_START)
    e1 = _unit(np.cross(d, (0, 1, 0)))
    e2 = np.cross(d, e1)
    L = min(160.0, 20 + 260 * k)
    for i in range(7):                          # speed streaks behind the probe
        a = 2 * math.pi * i / 7
        off = (e1 * math.cos(a) + e2 * math.sin(a)) * scale * 0.9
        a_ = p + off - d * scale * 0.5
        b_ = a_ - d * L * (0.6 + 0.4 * ((i * 37) % 10) / 10)
        Mseg = trans(*((a_ + b_) / 2)) @ SL._align_y(b_ - a_)
        out.append({'kind': 'box', 'size': (0.6, float(np.linalg.norm(b_ - a_)), 0.6), 'color': (190, 220, 255),
                    'm': Mseg, 'blend': 'add', 'unlit': True, 'emit': 1.0, 'cast': False, 'alpha': 0.5})
    out.append(sprite(p - d * scale * 0.2, scale * 4.0, (140, 200, 255), 0.9))
    out.append(sprite(p - d * scale * 0.2, scale * 1.6, (255, 255, 255), 1.0))
    return out


def _galaxy_scene(t, probe=0.0, spin=0.0, probe_scale=14.0):
    out = galaxy_items(GAL_C, t, spin)
    pos, M = probe_path(probe, probe_scale)
    out += SL.probe_items(m=M, t=t)
    out += _probe_trail(probe, probe_scale)
    out += stars_items(tuple(GAL_C), 1100, 70, seed=5)
    return out


# ================================================================ EARTH RECOIL / ICE
RECOIL_DIR = _unit((-0.5, 0.78, -0.38))
RECOIL_DIST = 84.0
BLAST_N = -RECOIL_DIR                         # the blast leaves from the opposite side of Earth
MOON_P = EARTH_C + np.array([32.0, 30.0, -20.0])


def earth_recoil_pos(k):
    k = max(0.0, float(k))
    return tuple(EARTH_C + RECOIL_DIR * RECOIL_DIST * k)


def _orbit_dashes():
    if 'orbit' in _STARS:
        return _STARS['orbit']
    # a big orbit circle (around a far sun on -X) passing through EARTH_C, drawn as dashes
    R = 420.0
    sc = EARTH_C + np.array([-R * 0.94, 0.0, -R * 0.34])
    out = []
    n = 220
    for i in range(n):
        if i % 2:
            continue
        a0 = 2 * math.pi * i / n
        a1 = 2 * math.pi * (i + 1) / n
        u = _unit(EARTH_C - sc)
        v = np.array([-u[2], 0.0, u[0]])
        p0 = sc + R * (u * math.cos(a0) + v * math.sin(a0))
        p1 = sc + R * (u * math.cos(a1) + v * math.sin(a1))
        if np.linalg.norm(p0 - EARTH_C) > 200:
            continue
        M = trans(*((p0 + p1) / 2)) @ SL._align_y(p1 - p0)
        out.append({'kind': 'box', 'size': (0.7, float(np.linalg.norm(p1 - p0)), 0.7), 'color': (150, 200, 255),
                    'm': M, 'blend': 'add', 'unlit': True, 'emit': 1.0, 'cast': False, 'alpha': 0.55})
    _STARS['orbit'] = out
    return out


def _blast_fx(pos, dt):
    out = []
    if dt is None or dt < 0 or dt > 2.0:
        return out
    p = np.asarray(pos) + BLAST_N * EARTH_R
    if dt < 0.25:
        k = 1 - dt / 0.25
        out.append(sprite(p, 50 * (1.4 - k * 0.4), (255, 255, 255), k))
    rr = 6 + 60 * (1 - (1 - min(1.0, dt / 1.2)) ** 2)
    out.append({'kind': 'quad', 'size': (2.5 * rr, 2.5 * rr), 'img': P._radial('ring', (230, 245, 255)),
                'tex_key': ('sl_ring', (230, 245, 255)), 'm': trans(*p) @ SL._align_y(BLAST_N) @ rot_x(-90),
                'blend': 'add', 'unlit': True, 'emit': 1.0, 'cast': False, 'alpha': max(0.0, 1 - dt / 1.2)})
    if FX is not None:
        e1 = _unit(np.cross(BLAST_N, (0, 1, 0)))
        for j in range(4):
            q = p + BLAST_N * (6 + 10 * j) * min(1.0, dt * 2) + e1 * (j % 2 - 0.5) * 6
            out += FX.puff(q, min(1.19, dt * 0.8), seed=90 + j, size=9 - j, color=(244, 246, 252))
    return out


def _recoil_streaks(pos, k):
    out = []
    if k <= 0.02:
        return out
    p = np.asarray(pos)
    e1 = _unit(np.cross(RECOIL_DIR, (0, 0, 1)))
    e2 = np.cross(RECOIL_DIR, e1)
    for i in range(6):
        a = 2 * math.pi * i / 6 + 0.4
        off = (e1 * math.cos(a) + e2 * math.sin(a)) * EARTH_R * 0.85
        a_ = p + off
        b_ = a_ - RECOIL_DIR * min(RECOIL_DIST * k, 60) * (0.7 + 0.3 * (i % 3) / 2)
        M = trans(*((a_ + b_) / 2)) @ SL._align_y(b_ - a_)
        out.append({'kind': 'box', 'size': (0.8, float(np.linalg.norm(b_ - a_)), 0.8), 'color': (220, 236, 255),
                    'm': M, 'blend': 'add', 'unlit': True, 'emit': 1.0, 'cast': False, 'alpha': 0.55})
    return out


def _earth_scene(t, recoil=0.0, blast_t=None, ice=0.0, moon=True, orbit=True, sun=False, spin=True):
    pos = earth_recoil_pos(recoil)
    rot = (25.0 + (8.0 * t if spin else 0.0) + 160.0 * recoil, 0.0, 12.0 * recoil)
    out = earth_items(pos, rot, ice=ice)
    if moon:
        out += moon_items(tuple(MOON_P))
    if orbit:
        out += _orbit_dashes()
    out += _blast_fx(EARTH_C + RECOIL_DIR * 0.0, blast_t)
    out += _recoil_streaks(pos, recoil)
    if sun:
        out += sun_items(tuple(EARTH_C + SUN_DIR * 1200), 60)
    out += stars_items(tuple(EARTH_C), 900, 60, seed=7)
    return out


# ================================================================ public
def space_scene(t, scene='mars', **state):
    if scene == 'mars':
        return _mars_scene(t, **state)
    if scene == 'galaxy':
        return _galaxy_scene(t, **state)
    if scene == 'earth':
        return _earth_scene(t, **state)
    raise ValueError(scene)


MARS = {'center': tuple(MARS_C), 'r': MARS_R, 'hit': tuple(MARS_HIT), 'hit_n': tuple(MARS_HIT_N),
        'sat_from': tuple(_IN_DIR), 'sat_out': tuple(_OUT_DIR)}
GALAXY = {'center': tuple(GAL_C), 'r': GAL_R, 'probe_start': tuple(PROBE_START), 'probe_end': tuple(PROBE_END)}
SPACE_EARTH = {'center': tuple(EARTH_C), 'r': EARTH_R, 'recoil_dir': tuple(RECOIL_DIR), 'recoil_dist': RECOIL_DIST,
               'blast_point': tuple(EARTH_C + BLAST_N * EARTH_R), 'moon': tuple(MOON_P)}

_E = EARTH_C
CAMS = {
    'mars': {'pos': tuple(MARS_C + np.array([20.0, -26.0, 175.0])), 'target': tuple(MARS_C + np.array([-6.0, -26.0, 0.0])),
             'fov': 44},
    'galaxy': {'pos': tuple(GAL_CAM_POS), 'target': tuple(GAL_C + np.array([10.0, -95.0, 0.0])), 'fov': 50},
    'earth_recoil': {'pos': tuple(_E + np.array([-6.0, 10.0, 260.0])), 'target': tuple(_E + np.array([-22.0, -18.0, 0.0])),
                     'fov': 46},
    'earth_ice': {'pos': tuple(_E + np.array([0.0, -6.0, 140.0])), 'target': tuple(_E + np.array([0.0, -18.0, 0.0])),
                  'fov': 44},
}


def space_look(stars=1.0):
    base = FX.SPACE_LOOK if FX is not None else {
        'sky': {'top': (6, 6, 26), 'horizon': (18, 14, 52), 'bottom': (10, 8, 34), 'stars': 1.0},
        'post': {'bloom': 0.55, 'vignette': 0.22, 'grade': (250, 250, 255), 'saturation': 1.12}}
    d = {'sky': dict(base['sky'], stars=stars), 'post': dict(base['post'])}
    d['light'] = {'dir': tuple(float(x) for x in -SUN_DIR), 'ambient': 0.42, 'key': 0.75, 'color': (255, 246, 230),
                  'ambient_color': (170, 180, 255)}
    return d


SPACE_LOOK = space_look()
