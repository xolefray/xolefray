"""set_arctic.py - BRAIN FREEZE film: the ARCTIC sea (S05 raft + glacier, S06 overhead melt).  Low-poly, FLAT-SHADED,
faceted (engine 'mesh' items built with set_launch's mesh kit, cached + instanced).  Also the shared ICE KIT used by
set_ice_age.py: ONE spiky low-poly cone mesh (spike_geo) scaled for every icicle / ice shard / glacier spike /
frost-breath shard, the faceted animated sea (sea_items) and the low-poly sun (sun_items).

CONTRACT
    arctic_items(t=0.0, glacier=0.0, melt=0.0, sea=True, sky=True) -> [items]
        open Arctic sea (dark-blue facets, gentle animated waves), distant icebergs, the tiny wooden RAFT at
        ARCTIC['raft'] (Milo stands there, faces -Z), and the massive jagged white GLACIER SLAB:
        glacier 0..1 = how far it has formed (grows from in front of the raft out along -Z, the frontier pops up
        in spiky chunks), melt 0..1 shrinks it to a slushy puddle with ONE small floe left (ARCTIC['floe']).
        Cached per 1/40 of glacier / melt.  ~150-300 items.  No cast (bears / Milo are added by the caller).
    breath_items(t, k=1.0, origin=ARCTIC['mouth'], target=None) -> items   spiky frost breath: white/cyan shards +
        puffs streaming from the mouth toward the glacier frontier (k 0..1 = strength; use while glacier grows).
    sun_items(pos=ARCTIC['sun'], r=2.6, t=0.0, beams_to=ARCTIC['floe'], facing=(0,1,0)) -> items
        bright yellow low-poly SUN (faceted ball + ring of spike rays facing `facing`) + soft additive beams
        down to `beams_to` (None = no beams).  Default placement sits in the upper-left corner of CAMS['overhead'].
    bear_stand_in(pos, yaw=0, color=WHITE) -> items   crude faceted polar-bear stand-in (lookdev only; the real
        bears are props_fz's).
    spike_geo() / spike(base, tip, r, color, roll=0, **kw) -> the ONE spike mesh / an item from base to tip.
    sea_items(center, t, palette=SEA_ARCTIC, amp=0.22, reach=700, key='arctic') -> faceted animated water.
    arctic_look(center=None, radius=30) cold bright day;  heat_look(center=None, radius=30) "July": warm + bright.
LANDMARKS  ARCTIC: raft (Milo's feet, raft top y 0.42), milo_yaw 180, mouth, glacier_origin, bears [(pos, yaw)] x3
    (pos = glacier top at glacier=1), floe (centre of the last floe, top y), floe_bear (pos, yaw) for melt=1,
    sun (default sun position, for CAMS overhead), sun_close (for overhead_close), raft_size.
CAMS  raft_wide (raft + Milo + sea, glacier to the left), glacier_wide (over Milo's shoulder: the slab + 3 bears),
    overhead (straight down on the melting floe, sun + beams in the upper-left corner: sun_items() default),
    overhead_close (same, low: the last floe + one bear; sun_items(ARCTIC['sun_close'], r=0.45)),
    milo_close (face ~y 300-700).
LAYOUT  sea level y 0; raft centre (0,0,0) 3.2 x 3.0; glacier from z -1.8 to about z -42, up to +-15 wide,
    top ~1.3-2.4, jagged spike ridge at the far end; icebergs on a ring r 140-320.
"""
import math

import numpy as np
from scipy.spatial import Delaunay

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m
import set_launch as SL
from set_launch import G, _GEO, _hull, _merge, _mi, _unit, _rng, _align_y, sprite, frus_geo, rock_geo, cbox_geo

try:
    import fx_ss as FX
except Exception:
    FX = None

# ---------------------------------------------------------------- palette
ICE_W = (242, 248, 253)
ICE_1 = (224, 240, 251)
ICE_2 = (200, 228, 247)
ICE_C = (150, 214, 245)        # cyan shard
ICE_D = (112, 176, 222)        # deep shard
SNOW = (248, 250, 255)
WOOD = (150, 96, 52)
WOOD_L = (178, 122, 70)
WOOD_D = (112, 68, 36)
ROPE = (214, 186, 120)
WHITE = (246, 246, 244)
SUN_Y = (255, 222, 60)
SUN_O = (255, 176, 40)

SEA_ARCTIC = [(30, 84, 156), (40, 104, 182), (22, 68, 132)]       # base, light facets, dark facets
SEA_PACIFIC = [(34, 130, 214), (62, 160, 232), (24, 104, 188)]
SLUSH = (150, 210, 236)

# ================================================================ THE spike (one mesh for every icicle/shard/spike)
_SPIKE_R = [1.0, 0.78, 0.95, 0.7, 0.9]


def spike_geo():
    """Base (irregular pentagon, radius ~1) at y=0, apex at y=1 (slightly off-centre) -> faceted shard."""
    key = ('fz_spike',)
    if key in _GEO:
        return _GEO[key]
    pts = []
    for i, rr in enumerate(_SPIKE_R):
        a = 2 * math.pi * i / 5 + 0.2
        pts.append((rr * math.sin(a), 0.0, rr * math.cos(a)))
    pts.append((0.0, 0.33, 0.0))          # never used as a vertex if inside; keeps hull well formed
    pts.append((0.07, 1.0, 0.05))
    return _hull(key, pts)


def spike_m(base, tip, r, roll=0.0):
    base, tip = np.asarray(base, float), np.asarray(tip, float)
    L = float(np.linalg.norm(tip - base))
    return trans(*base) @ _align_y(tip - base) @ rot_y(roll) @ scale_m(r, L, r)


def spike(base, tip, r, color=ICE_C, roll=0.0, **kw):
    return _mi(spike_geo(), spike_m(base, tip, r, roll), color, **kw)


def _spike_part(base, tip, r, roll=0.0):
    g = spike_geo()
    return (g[1], g[2], spike_m(base, tip, r, roll))


# ================================================================ SEA
_SEA = {}


def _sea_base(reach, seed):
    key = ('seabase', reach, seed)
    if key in _SEA:
        return _SEA[key]
    r = _rng(seed, 1)
    pts = [(0.0, 0.0)]
    rad = 1.2
    while rad < reach:
        step = 1.7 + rad * 0.11
        n = max(7, int(2 * math.pi * rad / step))
        off = r.uniform(0, 2 * math.pi)
        for i in range(n):
            a = off + 2 * math.pi * (i + r.uniform(-0.3, 0.3)) / n
            rr = rad + r.uniform(-0.3, 0.3) * step
            pts.append((rr * math.cos(a), rr * math.sin(a)))
        rad += step
    P = np.array(pts)
    tri = Delaunay(P).simplices
    F = []
    for a, b, c in tri:
        # counter-clockwise seen from above (+Y): cross((b-a),(c-a)).y > 0  with y-up and xz plane
        ax, az = P[a]
        bx, bz = P[b]
        cx, cz = P[c]
        ny = (bz - az) * (cx - ax) - (bx - ax) * (cz - az)
        F.append([int(a), int(b), int(c)] if ny > 0 else [int(a), int(c), int(b)])
    groups = [[], [], []]
    for i, f in enumerate(F):
        u = r.random()
        groups[0 if u < 0.7 else (1 if u < 0.86 else 2)].append(f)
    _SEA[key] = (P, groups)
    return _SEA[key]


SEA_STEPS = 24        # animation states per wave period
SEA_PERIOD = 3.0


def _sea_geo(key, reach, seed, amp, step):
    gk = ('sea', key, reach, seed, round(amp, 3), step)
    if gk in _GEO:
        return _GEO[gk]
    P, groups = _sea_base(reach, seed)
    ph = 2 * math.pi * step / SEA_STEPS
    x, z = P[:, 0], P[:, 1]
    d = np.hypot(x, z)
    fade = np.clip(1.0 - (d - 60.0) / 120.0, 0.0, 1.0)
    y = amp * (0.55 * np.sin(0.33 * x + 0.21 * z + ph) + 0.45 * np.sin(-0.18 * x + 0.41 * z + 2 * ph + 1.3)
               + 0.25 * np.sin(0.61 * x - 0.52 * z - ph + 0.4)) * fade
    V = np.c_[x, y, z]
    res = []
    for gi, fs in enumerate(groups):
        res.append(((gk, gi), V, fs))
    _GEO[gk] = res
    return res


def sea_items(center=(0, 0, 0), t=0.0, palette=SEA_ARCTIC, amp=0.22, reach=700.0, key='arctic', seed=7, y=0.0):
    step = int(round((t % SEA_PERIOD) / SEA_PERIOD * SEA_STEPS)) % SEA_STEPS
    gs = _sea_geo(key, reach, seed, amp, step)
    M = trans(center[0], y, center[2])
    return [_mi(g, M, palette[i], cast=False) for i, g in enumerate(gs)]


# ================================================================ icebergs (far ring)
def _bergs_static():
    key = ('fz_bergs',)
    if key in _SEA:
        return _SEA[key]
    r = _rng(77, 2)
    parts = {0: [], 1: [], 2: []}
    for i in range(14):
        a = 2 * math.pi * i / 14 + r.uniform(-0.15, 0.15)
        if math.cos(a) > 0.82:           # keep the +X/+Z camera-side ring thinner
            continue
        d = r.uniform(140, 320)
        x, z = d * math.cos(a), d * math.sin(a)
        s = r.uniform(7, 16)
        g = rock_geo(500 + i, 0, 0.28, (1.4, r.uniform(0.6, 1.1), 1.0))
        M = trans(x, s * 0.25, z) @ rot_y(r.uniform(0, 360)) @ scale_m(s)
        parts[i % 3].append((g[1], g[2], M))
        for j in range(int(r.integers(1, 4))):        # a couple of spike peaks
            b = np.array([x + r.uniform(-0.5, 0.5) * s, s * 0.5, z + r.uniform(-0.4, 0.4) * s])
            tip = b + np.array([r.uniform(-0.3, 0.3) * s, r.uniform(0.6, 1.1) * s, 0.0])
            parts[(i + j) % 3].append(_spike_part(b, tip, s * r.uniform(0.3, 0.45), r.uniform(0, 90)))
    cols = [ICE_W, ICE_1, ICE_2]
    out = []
    for k, pl in parts.items():
        if pl:
            out.append(_mi(_merge(('fz_bergs', k), pl), np.eye(4), cols[k], cast=False))
    _SEA[key] = out
    return out


# ================================================================ RAFT
RAFT_TOP = 0.42
RAFT_W, RAFT_D = 3.2, 3.0


def _raft_static():
    key = ('fz_raft',)
    if key in _SEA:
        return _SEA[key]
    g = G()
    n = 6
    r = _rng(31, 1)
    for i in range(n):
        z = -RAFT_D / 2 + RAFT_D * (i + 0.5) / n
        rr = 0.27
        L = RAFT_W + r.uniform(-0.25, 0.25)
        c = [WOOD, WOOD_L, WOOD][i % 3]
        g.mesh(frus_geo(7, rr, rr * 0.93, L), pos=(r.uniform(-0.1, 0.1), RAFT_TOP - rr, z), color=c, rot=(0, 0, 90),
               cast=False)
        for sx in (-1, 1):                        # log end caps (lighter cut wood)
            g.mesh(frus_geo(7, rr * 0.8, rr * 0.8, 0.04), pos=(sx * L / 2 + r.uniform(-0.1, 0.1) * 0, RAFT_TOP - rr, z),
                   color=(222, 176, 112), rot=(0, 0, 90), cast=False)
    for x in (-1.05, 1.05):                       # rope lashings
        g.cbox((0.16, 0.07, RAFT_D + 0.1), (x, RAFT_TOP - 0.02, 0), ROPE, cast=False)
    # little blue flag on a pole at the back-right corner + a paddle
    g.strut((1.3, RAFT_TOP, 1.2), (1.3, RAFT_TOP + 3.2, 1.2), 0.05, WOOD_D, cast=False)
    g.cbox((0.04, 0.7, 1.05), (1.3, RAFT_TOP + 2.75, 0.68), (110, 180, 240), cast=False)
    g.strut((-1.4, RAFT_TOP + 0.05, 1.0), (0.2, RAFT_TOP + 0.05, 1.35), 0.05, WOOD_D, cast=False)
    g.cbox((0.7, 0.06, 0.32), (0.45, RAFT_TOP + 0.05, 1.42), WOOD_L, rot=(13, 0, 0), cast=False)
    # foam ring where the raft meets the water
    for i in range(10):
        a = 2 * math.pi * i / 10
        g.mesh(rock_geo(600 + i % 4, 0, 0.2, (1.0, 0.25, 0.7)), pos=(1.85 * math.cos(a), 0.02, 1.75 * math.sin(a)),
               color=(230, 244, 252), rot=(math.degrees(-a), 0, 0), cast=False)
    _SEA[key] = g.items
    return g.items


# ================================================================ GLACIER
G_ORIGIN = np.array([0.0, 0.0, -1.9])        # breath frontier starts here (in front of the raft)
G_LEN = 40.0
CELL = 3.0


def _halfw(u):
    if u < 0:
        return 0.0
    e = max(0.0, min(1.0, (u - 3.0) / 14.0))
    w = 3.0 + 11.0 * e * e * (3 - 2 * e)
    if u > G_LEN - 8:
        w *= max(0.25, 1 - (u - (G_LEN - 8)) / 10.0)
    return w + 1.2 * math.sin(u * 0.7) + 0.8 * math.sin(u * 1.9 + 1)


def _top_h(u):
    return 1.35 + 0.028 * u


BEAR_UV = [(15.0, -6.0, 200.0), (13.0, 5.5, 140.0), (22.5, 0.4, 175.0)]     # (u, v, yaw)
FLOE_UV = (22.5, 0.4)


def _uv2xz(u, v):
    return float(G_ORIGIN[0] + v), float(G_ORIGIN[2] - u)


def _flat_near_bears(u, v):
    for bu, bv, _ in BEAR_UV:
        if (u - bu) ** 2 + (v - bv) ** 2 < 3.0 ** 2:
            return True
    return False


def _chunks():
    """Static list of glacier plates: a Voronoi tiling of the slab outline (convex plates with faceted tops and
    hairline cracks), dicts with hull geo (local to the plate centroid), u, v, x, z, d, top, per (on the rim),
    out (outward xz direction for rim shards), col, seed."""
    key = ('fz_chunks',)
    if key in _SEA:
        return _SEA[key]
    from scipy.spatial import Voronoi
    r = _rng(41, 4)
    seeds = []
    tries = 0
    while tries < 6000:                          # dart-throwing: irregular plates of mixed size
        tries += 1
        u, v = r.uniform(-6, G_LEN + 6), r.uniform(-22, 22)
        md = 2.6 + 2.2 * r.random()
        if all((u - a) ** 2 + (v - b) ** 2 > md * md for a, b in seeds):
            seeds.append((u, v))
    for bu, bv, _ in BEAR_UV:                    # a broad flat plate under every bear
        seeds = [s for s in seeds if (s[0] - bu) ** 2 + (s[1] - bv) ** 2 > 3.2 ** 2]
        seeds.append((bu, bv))
    S = np.array(seeds)
    vor = Voronoi(S)
    inside = [(0.3 < u < G_LEN and abs(v) < _halfw(u)) for u, v in S]
    nbrs = {i: [] for i in range(len(S))}
    for a, b in vor.ridge_points:
        nbrs[a].append(b)
        nbrs[b].append(a)
    out = []
    for i, (u, v) in enumerate(S):
        if not inside[i]:
            continue
        reg = vor.regions[vor.point_region[i]]
        if -1 in reg or not reg:
            continue
        poly = vor.vertices[reg]
        cen = poly.mean(axis=0)
        flat = _flat_near_bears(cen[0], cen[1])
        th = _top_h(cen[0]) + (0.0 if flat else r.uniform(-0.25, 0.4))
        tilt = (0.0, 0.0) if flat else (r.uniform(-0.06, 0.06), r.uniform(-0.06, 0.06))
        pts = []
        for p in poly:
            q = cen + (p - cen) * 0.985 - _unit(p - cen) * 0.06     # hairline crack between plates
            du, dv = q - cen
            y = th + tilt[0] * du + tilt[1] * dv
            # local xz: x = v, z = -u
            pts.append((dv, y, -du))
            pts.append((dv * 1.06, -1.6, -du * 1.06))
        if not flat:
            for _j in range(int(r.integers(1, 3))):
                pts.append((r.uniform(-0.9, 0.9), th + r.uniform(0.25, 0.75), r.uniform(-0.9, 0.9)))
        g = _hull(('fz_plate', len(out)), pts)
        missing = [S[j] for j in nbrs[i] if not inside[j]]
        per = bool(missing)
        ov = np.zeros(2)
        for mp in missing:
            ov += _unit(mp - S[i])
        ou = (ov[1], -ov[0]) if per else (0.0, 0.0)          # (x, z) outward
        x, z = _uv2xz(cen[0], cen[1])
        out.append({'g': g, 'u': float(cen[0]), 'v': float(cen[1]), 'x': x, 'z': z,
                    'd': math.hypot(cen[0], cen[1] * 0.75), 'top': th, 'per': per,
                    'out': np.array([ou[0], 0.0, ou[1]]) if per else None,
                    'col': int(r.integers(0, 3)), 'seed': len(out), 'flat': flat})
    _SEA[key] = out
    return out


def _spikes_for(c):
    """Spike parts (base, tip, r, colour idx) owned by a chunk (relative to the chunk centre, at full size)."""
    r = _rng(43, c['seed'])
    res = []
    if c['per']:
        # jagged edge shards jutting outward + up
        outv = _unit(c['out'])
        for j in range(int(r.integers(2, 4))):
            b = np.array([r.uniform(-1.2, 1.2), c['top'] - 0.5, r.uniform(-1.2, 1.2)]) + outv * 1.4
            L = r.uniform(1.6, 3.6)
            dirv = _unit(outv * r.uniform(0.5, 1.1) + np.array([r.uniform(-0.3, 0.3), 1.0, r.uniform(-0.3, 0.3)]))
            res.append((b, b + dirv * L, r.uniform(0.45, 0.8), j % 2))
    elif not c['flat'] and r.random() < 0.3:
        b = np.array([r.uniform(-0.6, 0.6), c['top'] - 0.2, r.uniform(-0.6, 0.6)])
        L = r.uniform(0.8, 1.9)
        dirv = _unit(np.array([r.uniform(-0.5, 0.5), 1.0, r.uniform(-0.5, 0.5)]))
        res.append((b, b + dirv * L, r.uniform(0.35, 0.6), int(r.integers(0, 2))))
    if c['u'] > G_LEN - 11 and not c['flat']:
        # the big jagged back ridge: tall spikes (the "glacier" silhouette)
        for j in range(int(r.integers(1, 3))):
            b = np.array([r.uniform(-1, 1), c['top'] - 0.6, r.uniform(-1, 1)])
            L = r.uniform(4.0, 9.0) * (0.6 + 0.4 * (1 - abs(c['v']) / 15))
            dirv = _unit(np.array([r.uniform(-0.25, 0.25), 1.0, r.uniform(-0.35, 0.05)]))
            res.append((b, b + dirv * L, r.uniform(1.2, 2.1), int(r.integers(0, 2))))
    return res


_FLOE_C = None


def _floe_geo():
    key = ('fz_floe',)
    if key in _GEO:
        return _GEO[key]
    r = _rng(47, 1)
    pts = []
    for i in range(8):
        a = 2 * math.pi * i / 8 + r.uniform(-0.15, 0.15)
        rr = 2.2 * r.uniform(0.85, 1.1)
        pts.append((rr * math.cos(a), 0.62 + r.uniform(-0.05, 0.08), rr * math.sin(a)))
        pts.append((rr * 1.1 * math.cos(a), -0.9, rr * 1.1 * math.sin(a)))
    return _hull(key, pts)


FLOE_TOP = 0.62
GQ = 40


def _glacier_state(kq, mq):
    key = ('fz_glacier', kq, mq)
    if key in _SEA:
        return _SEA[key]
    k = kq / GQ
    m = mq / GQ
    chunks = _chunks()
    Dmax = max(c['d'] for c in chunks) + 1.0
    front = k * (Dmax + 3.0)
    fx, fz = _uv2xz(*FLOE_UV)
    dmax_f = max(math.hypot(c['x'] - fx, c['z'] - fz) for c in chunks) + 1.0
    keep_r = (1 - m) ** 1.3 * dmax_f
    parts = {i: [] for i in range(3)}
    sp = {0: [], 1: []}
    puddle_r = 0.0
    sink = 0.9 * m
    for c in chunks:
        s = max(0.0, min(1.0, (front - c['d']) / 3.0))
        if s <= 0.02:
            continue
        df = math.hypot(c['x'] - fx, c['z'] - fz)
        if m > 0:
            if df > keep_r or m >= 0.97:
                continue
            ms = min(1.0, (keep_r - df) / 4.0)
            s *= max(0.35, ms)
            puddle_r = max(puddle_r, df + 3.5)
        sy = s * (1 - 0.55 * m)
        M = trans(c['x'], -0.05 - sink * 0.4, c['z']) @ rot_y(0) @ scale_m(0.55 + 0.45 * s, max(0.05, sy), 0.55 + 0.45 * s)
        parts[c['col']].append((c['g'][1], c['g'][2], M))
        ss = s * max(0.0, 1 - m * 1.6)
        if ss > 0.05:
            for b0, t0, rr, ci in _spikes_for(c):
                b0, t0 = np.asarray(b0), np.asarray(t0)
                base = np.array([b0[0], b0[1] * sy, b0[2]])
                tip = base + (t0 - b0) * ss
                base = base + np.array([c['x'], -0.05 - sink * 0.4, c['z']])
                tip = tip + np.array([c['x'], -0.05 - sink * 0.4, c['z']])
                sp[ci].append(_spike_part(base, tip, rr * (0.5 + 0.5 * ss), c['seed'] * 37 % 90))
    cols = [ICE_W, ICE_1, ICE_2]
    items = []
    for i, pl in parts.items():
        if pl:
            items.append(_mi(_merge(('fz_gl', kq, mq, i), pl), np.eye(4), cols[i], cast=True))
    for i, pl in sp.items():
        if pl:
            items.append(_mi(_merge(('fz_gs', kq, mq, i), pl), np.eye(4), [ICE_C, ICE_1][i], cast=True))
    if m > 0:
        # the floe that survives
        fs = min(1.0, m * 3.0)
        Mf = trans(fx, 0.0, fz) @ scale_m(1.0, fs, 1.0)
        items.append(_mi(_floe_geo(), Mf, (168, 214, 244), cast=True))
        items.append(spike((fx + 1.3, FLOE_TOP * fs - 0.1, fz - 0.9), (fx + 1.6, FLOE_TOP * fs + 0.9 * fs, fz - 1.2),
                           0.35, ICE_C))
        pr = max(puddle_r, 4.6 + 10 * (1 - m))
        items += _slush(fx, fz, pr, m)
    _SEA[key] = items
    return items


def _slush(x, z, R, m):
    """Pale melt-water puddle on the sea: a faceted translucent disc + floating slush bits."""
    out = []
    n = 14
    r = _rng(53, 1)
    pts = [(0.0, 0.0, 0.0)]
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = R * r.uniform(0.85, 1.08)
        pts.append((rr * math.cos(a), 0.0, rr * math.sin(a)))
    V = np.array(pts)
    F = [[0, 1 + (i + 1) % n, 1 + i] for i in range(n)]
    key = ('fz_slush', round(R, 1))
    out.append({'kind': 'mesh', 'verts': V, 'faces': F, 'mesh_key': key, 'm': trans(x, 0.32, z),
                'color': SLUSH, 'alpha': 0.55 + 0.25 * m, 'cast': False, 'unlit': True})
    for i in range(9):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(3.0, R * 0.85)
        s = r.uniform(0.35, 0.8)
        out.append(_mi(rock_geo(700 + i % 5, 0, 0.25, (1.0, 0.3, 0.8)), trans(x + d * math.cos(a), 0.3, z + d * math.sin(a))
                       @ rot_y(r.uniform(0, 360)) @ scale_m(s), ICE_1, cast=False))
    return out


def glacier_items(glacier=1.0, melt=0.0):
    kq = int(round(max(0.0, min(1.0, glacier)) * GQ))
    mq = int(round(max(0.0, min(1.0, melt)) * GQ))
    if kq == 0:
        return []
    return list(_glacier_state(kq, mq))


# ================================================================ breath
def breath_items(t, k=1.0, origin=None, target=None, n=22):
    """Spiky frost breath: shards + small puffs streaming from origin toward target (loops every 0.6 s)."""
    origin = np.asarray(ARCTIC['mouth'] if origin is None else origin, float)
    target = np.asarray((G_ORIGIN[0], 1.2, G_ORIGIN[2] - 8) if target is None else target, float)
    out = []
    if k <= 0.01:
        return out
    d = target - origin
    L = float(np.linalg.norm(d))
    dn = d / L
    e1 = _unit(np.cross(dn, (0, 1, 0)))
    e2 = np.cross(e1, dn)
    r = _rng(61, 0)
    for i in range(n):
        ph = (t / 0.6 + i / n) % 1.0
        spread = 0.15 + 2.2 * ph
        a = r.uniform(0, 2 * math.pi)
        rr = r.uniform(0.2, 1.0) * spread
        p = origin + dn * (L * ph) + (e1 * math.cos(a) + e2 * math.sin(a)) * rr
        s = (0.18 + 0.5 * ph) * k
        tip = p + dn * s * 3.0 + (e1 * math.cos(a) + e2 * math.sin(a)) * s * 0.6
        out.append(spike(p, tip, s * 0.5, [ICE_W, ICE_C, ICE_1][i % 3], roll=i * 47, cast=False,
                         emit=0.25))
    out.append(sprite(origin + dn * 0.6, 1.6 * k, (210, 245, 255), 0.6 * k))
    if FX is not None:
        for j in range(3):
            q = origin + dn * (0.6 + 1.8 * j)
            out += FX.puff(q, ((t / 0.9) + j / 3) % 1.0, seed=20 + j, size=(0.3 + 0.22 * j) * k, color=(236, 248, 255))
    return out


# ================================================================ sun
def _sun_ray_parts():
    key = ('fz_sunrays',)
    if key in _GEO:
        return _GEO[key]
    parts = []
    for i in range(12):
        a = 2 * math.pi * i / 12
        L = 1.0 if i % 2 == 0 else 0.7
        b = np.array([1.12 * math.cos(a), 0.0, 1.12 * math.sin(a)])
        tip = b * (1 + L / 1.12)
        parts.append(_spike_part(b, tip, 0.32, 0))
    g = _merge(key, parts)
    return g


def _sun_ball():
    key = ('fz_sunball',)
    if key in _GEO:
        return _GEO[key]
    V, F = SL.ico_points(1)
    r = _rng(63, 1)
    V = V * (1 + r.uniform(-0.04, 0.04, len(V)))[:, None]
    return _hull(key, V)


def sun_items(pos=None, r=0.9, t=0.0, beams_to=None, facing=(0, 1, 0), beams=True):
    pos = np.asarray(ARCTIC['sun'] if pos is None else pos, float)
    if beams_to is None and beams:
        beams_to = ARCTIC['floe']
    out = []
    M = trans(*pos) @ scale_m(r)
    out.append(_mi(_sun_ball(), M, SUN_Y, emit=0.75, cast=False))
    R = trans(*pos) @ _align_y(facing) @ rot_y(8 * t) @ scale_m(r)
    out.append(_mi(_sun_ray_parts(), R, SUN_O, emit=0.7, cast=False))
    out.append(sprite(pos, r * 5.0, (255, 230, 120), 0.75))
    out.append(sprite(pos, r * 11.0, (255, 200, 90), 0.3))
    if beams and beams_to is not None:
        tgt = np.asarray(beams_to, float)
        d = tgt - pos
        L = float(np.linalg.norm(d))
        e1 = _unit(np.cross(d, (0, 0, 1)))
        e2 = _unit(np.cross(d, e1))
        for i in range(5):
            a = 2 * math.pi * i / 5 + 0.3
            off = (e1 * math.cos(a) + e2 * math.sin(a)) * (2.2 + 0.8 * (i % 2))
            b = pos + d * 0.08
            e = tgt + off
            dd = e - b
            LL = float(np.linalg.norm(dd))
            puls = 0.8 + 0.2 * math.sin(t * 5 + i)
            g = frus_geo(6, r * 0.5, r * (1.3 + 0.4 * (i % 3)), LL)
            out.append(_mi(g, trans(*((b + e) / 2)) @ _align_y(dd), (255, 232, 130), blend='add', unlit=True,
                           emit=1.0, alpha=0.05 * puls, cast=False))
    return out


# ================================================================ bear stand-in (lookdev only)
def bear_stand_in(pos, yaw=0.0, color=WHITE):
    g = G(mat_trs(pos, (yaw, 0, 0)))
    g.mesh(rock_geo(800, 0, 0.08, (1.0, 0.8, 1.6)), pos=(0, 1.6, 0), color=color, rot=(0, 0, 0))
    g.mesh(rock_geo(801, 0, 0.08, (0.62, 0.6, 0.7)), pos=(0, 2.2, 1.8), color=color)
    for x in (-0.6, 0.6):
        for z in (-0.9, 0.9):
            g.frus(6, 0.33, 0.3, 1.3, (x, 0.65, z), color)
    g.frus(5, 0.12, 0.12, 0.05, (0, 2.3, 2.45), (30, 30, 36), rot=(0, 90, 0))
    return g.items


# ================================================================ scene
def arctic_items(t=0.0, glacier=0.0, melt=0.0, sea=True, sky=True, raft=True):
    out = []
    if sea:
        out += sea_items((0, 0, 0), t, SEA_ARCTIC, amp=0.22, key='arctic')
    if sky:
        out += _bergs_static()
    if raft:
        out += _raft_static()
    out += glacier_items(glacier, melt)
    return out


# ================================================================ landmarks
def _bear_spot(i):
    u, v, yaw = BEAR_UV[i]
    x, z = _uv2xz(u, v)
    return (x, round(_top_h(u) - 0.05, 3), z), yaw


_fx, _fz = _uv2xz(*FLOE_UV)
ARCTIC = {
    'raft': (0.0, RAFT_TOP, 0.0),
    'milo_yaw': 180.0,
    'mouth': (0.0, RAFT_TOP + 4.42, -0.33),
    'raft_size': (RAFT_W, RAFT_D),
    'glacier_origin': tuple(float(x) for x in G_ORIGIN),
    'bears': [_bear_spot(i) for i in range(3)],
    'floe': (_fx, FLOE_TOP, _fz),
    'floe_bear': ((_fx, FLOE_TOP, _fz), 160.0),
    'sun': (_fx - 2.5, 26.0, _fz - 4.9),          # in the upper-left corner of CAMS['overhead'] (r 0.9)
    'sun_close': (_fx - 1.05, 13.0, _fz - 2.45),   # same for CAMS['overhead_close'] (r 0.45)
}

_RA = np.array(ARCTIC['raft'])
CAMS = {
    'raft_wide': {'pos': (14.0, 5.8, -7.5), 'target': (-0.6, 2.0, -1.4), 'fov': 44},
    'glacier_wide': {'pos': (4.0, 40.0, 9.0), 'target': (0.0, -2.0, -18.0), 'fov': 56},
    'overhead': {'pos': (_fx, 46.0, _fz + 0.01), 'target': (_fx, 0.0, _fz), 'fov': 40},
    'overhead_close': {'pos': (_fx + 0.3, 24.0, _fz + 0.01), 'target': (_fx + 0.3, 0.0, _fz), 'fov': 40},
    'milo_close': {'pos': (2.3, 5.5, -7.2), 'target': (0.25, 3.85, 0.0), 'fov': 36},
}


# ================================================================ looks
ARCTIC_SKY = {'top': (70, 140, 228), 'horizon': (214, 236, 250), 'bottom': (170, 210, 240),
              'glow': {'dir': (0.5, 0.35, -0.8), 'color': (255, 250, 230), 'size': 5, 'strength': 0.5}}
ARCTIC_LIGHT = {'dir': (-0.5, -1.0, 0.6), 'ambient': 0.64, 'key': 0.5, 'color': (255, 248, 236),
                'ambient_color': (236, 242, 255)}
ARCTIC_POST = {'bloom': 0.3, 'vignette': 0.2, 'grade': (246, 252, 255), 'saturation': 1.1}
ARCTIC_FOG = {'color': (214, 236, 250), 'start': 60.0, 'end': 420.0, 'max': 0.75}

HEAT_SKY = {'top': (60, 140, 240), 'horizon': (255, 236, 186), 'bottom': (240, 210, 160),
            'glow': {'dir': (-0.3, 0.6, -0.5), 'color': (255, 236, 150), 'size': 10, 'strength': 0.9}}
HEAT_LIGHT = {'dir': (0.35, -1.0, 0.45), 'ambient': 0.66, 'key': 0.6, 'color': (255, 246, 226),
              'ambient_color': (255, 236, 214)}
HEAT_POST = {'bloom': 0.3, 'vignette': 0.2, 'grade': (255, 250, 242), 'saturation': 1.14}
HEAT_FOG = {'color': (255, 232, 190), 'start': 60.0, 'end': 400.0, 'max': 0.7}


def _look(sky, light, post, fog, center, radius, strength):
    return {'sky': dict(sky), 'light': dict(light), 'post': dict(post), 'fog': dict(fog),
            'shadows': {'strength': strength, 'radius': radius,
                        'center': tuple(center if center is not None else ARCTIC['raft'])}}


def arctic_look(center=None, radius=30, strength=0.34):
    return _look(ARCTIC_SKY, ARCTIC_LIGHT, ARCTIC_POST, ARCTIC_FOG, center, radius, strength)


def heat_look(center=None, radius=30, strength=0.36):
    return _look(HEAT_SKY, HEAT_LIGHT, HEAT_POST, HEAT_FOG, center, radius, strength)


if __name__ == '__main__':
    import time
    for g_, m_ in ((0, 0), (0.5, 0), (1, 0), (1, 0.5), (1, 1)):
        t0 = time.time()
        it = arctic_items(0.3, g_, m_)
        print(g_, m_, len(it), f'{time.time() - t0:.2f}s')
    print(ARCTIC)
