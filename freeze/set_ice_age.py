"""set_ice_age.py - BRAIN FREEZE film: the HEATWAVE PACIFIC + helicopter (S08), EARTH turned into a cue ball by a
cyan shockwave (S08), and the FROZEN CITY street with the ICE THRONE (S09).  Low-poly, FLAT-SHADED, faceted
(engine 'mesh' items via set_launch's kit, merged per colour + cached).  Icicles / shards / spikes all reuse
set_arctic's ONE spike mesh (set_arctic.spike_geo).

CONTRACT
    pacific_items(t=0.0, steam=1.0, heli=True) -> [items]
        steaming blue Pacific (faceted animated water + wobbling steam wisps, steam 0..1), far haze islands, and
        (heli=True) the rescue helicopter hovering at PACIFIC['heli'] with its hoist cable down to PACIFIC['hook']
        and a small hanging crew PLATFORM (floor top = PACIFIC['platform_y']).  Milo + 2 crew are NOT included:
            toon.avatar_items('milo', dict(pose, pos=PACIFIC['milo'][0], yaw=PACIFIC['milo'][1], ground=False))
              (arms up gripping the cable: arm_l/arm_r ~ (180, +-8); his mitts reach PACIFIC['hook'])
            for pos, yaw in PACIFIC['crew']: toon.avatar_items(parka_style, dict(pose, pos=pos, yaw=yaw))
        ~240 items.
    helicopter_items(pos, rot=(0,0,0), t=0.0, scale=1.0, door=1.0, m=None) -> items   red/white rescue chopper.
        Origin = cabin floor centre, +Z = nose, +X = the open side door + hoist boom (boom pulley at HELI_PULLEY,
        local).  t spins the main + tail rotors (blade blur disc).  ~45 items.
    heli_cable(a, b, sag=0.0, r=0.06) -> items   dark cable between two world points.
    earth_freeze(t=0.0, k=0.0, spin=True) -> items   low-poly Earth from space; a blinding CYAN shockwave ring sweeps
        across the globe from the Pacific point (EARTH_FZ['pacific']), turning every facet behind it to white ice
        (fresh ice glows cyan right behind the ring).  k 0..0.78 = ring sweep, 0.78..1 = the ice smooths over into a
        glossy white CUE BALL (k=1: smooth white sphere + specular highlight).  Stars + flash included.
    frozen_city_items(t=0.0, snow_n=220) -> items   frozen downtown street: faceted buildings with snow caps +
        icicles, frosted windows, ice-encased cars, frozen hydrant, icy streetlights, snow drifts, the ICE THRONE
        at ICEAGE['throne'] and falling snow.  Static part cached.  ~250-500 items.
    ice_throne_items(pos=ICEAGE['throne'], rot=(90,0,0)) -> items   faceted ice throne (steps, seat, tall spiky
        backrest crown, armrests).  Origin = base centre on the ground, +Z = the way the sitter faces.
    throne_seat(pos, rot) -> (seat xyz, yaw) for toon.sit(dict(pos=seat, yaw=yaw), seat_y=seat[1]).
    snow(t, center, radius=26, height=22, n=220, seed=3) -> falling faceted snowflakes (deterministic loop).
    car_iced_items(pos, yaw, color), hydrant_items(pos, yaw)   standalone pieces.
    pacific_look(center, radius), space look = set_space.space_look(), iceage_look(center, radius).
LANDMARKS
    PACIFIC: center, heli (world pos), heli_rot, hook, milo (feet pos, yaw) dangling, crew [(pos, yaw)] x2 on the
        platform facing Milo's head, platform (centre of floor top), platform_y, face (Milo's head centre).
    EARTH_FZ: center, r, pacific (world point on the surface), pacific_n (unit normal).
    ICEAGE: throne (base), throne_yaw 90 (faces +X, down the street toward the camera), seat (pos for toon.sit),
        seat_y, face (Milo's head centre when seated), mammoths [(start, end)] x2 (feet-level path points along the
        two lanes, walking toward +X; ~6 units clear either side), hydrant, cars [(pos, yaw)].
CAMS  heli_wide (whole chopper + cable + Milo + crew + steaming sea), heli_crew (Milo's face + crew + blender,
    skids above), earth (globe centred y ~650), street_wide (throne + mammoth lanes + iced cars down the street),
    throne_medium (seated Milo, face y ~300-700, street behind).
LAYOUT  Pacific centre (3000, 0, 0), sea y 0; heli floor y ~22.  Earth (0, 12000, 0) r 24.  City at the origin:
    road along X (z -6..6, y 0), sidewalks z +-6..10.5 (top y 0.2), building fronts z = +-10.5, street x -140..40.
    Mammoth lanes z +-4.5 (clear of the throne, which is ~5.6 wide at x 0); iced cars sit on the sidewalks.
"""
import math

import numpy as np

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m
import set_launch as SL
from set_launch import _GEO, _hull, _merge, _mi, _unit, _rng, _align_y, sprite, frus_geo, rock_geo, cbox_geo, G
import set_space as SP
import set_arctic as AR
from set_arctic import spike_geo, spike_m, spike, _spike_part, ICE_W, ICE_1, ICE_2, ICE_C, ICE_D, SNOW

try:
    import fx_ss as FX
except Exception:
    FX = None

_C = {}
CYAN = (90, 230, 255)
CYAN_L = (190, 246, 255)


# ================================================================ merge helper
class Batch:
    """Collect (V, F, M) parts per colour (+ per extra-kwargs) -> one merged mesh item per colour."""

    def __init__(self, key):
        self.key = key
        self.parts = {}

    def add(self, g, M, color, **kw):
        k = (tuple(int(c) for c in color), tuple(sorted(kw.items())))
        self.parts.setdefault(k, []).append((g[1], g[2], np.asarray(M, float)))

    def cbox(self, size, pos, color, rot=(0, 0, 0), ch=None, M0=None, **kw):
        M = mat_trs(pos, rot)
        if M0 is not None:
            M = M0 @ M
        self.add(cbox_geo(*size, ch=ch), M, color, **kw)

    def spike(self, base, tip, r, color, roll=0.0, M0=None, **kw):
        M = spike_m(base, tip, r, roll)
        if M0 is not None:
            M = M0 @ M
        self.add(spike_geo(), M, color, **kw)

    def items(self):
        out = []
        for i, ((col, kw), pl) in enumerate(sorted(self.parts.items(), key=lambda x: str(x[0]))):
            g = _merge((self.key, i, col), pl)
            out.append(_mi(g, np.eye(4), col, **dict(kw)))
        return out


def _pt(M, p):
    return tuple(float(v) for v in (np.asarray(M) @ np.array([p[0], p[1], p[2], 1.0]))[:3])


# ================================================================ PACIFIC
PAC_C = np.array([3000.0, 0.0, 0.0])
HELI_ROT = (24.0, 0.0, 0.0)
HELI_POS = PAC_C + np.array([0.0, 22.0, 0.0])
HELI_PULLEY = (3.9, 4.15, 0.9)        # local: end of the hoist boom over the open door
HOOK_DROP = 6.6                       # cable length below the pulley
PLATFORM_LOCAL = (0.7, None, 0.5)     # floor centre (x, -, z); y derived from Milo's head height

RED = (222, 58, 46)
RED_D = (176, 40, 36)
WHITE = (244, 244, 240)
GLASS = (46, 70, 112)
GLASS_L = (96, 140, 196)
DARK = (44, 46, 58)
STEEL = (170, 178, 192)
STEEL_D = (98, 104, 120)
YEL = (255, 204, 40)


def _heli_body_geo():
    key = ('fz_heli_body',)
    if key in _GEO:
        return _GEO[key]
    rings = [  # (z, half-width, y0, y1)
        (5.7, 0.6, 1.4, 2.4), (5.0, 1.5, 0.5, 3.2), (3.6, 2.1, 0.0, 4.0), (0.5, 2.3, -0.1, 4.6),
        (-2.6, 2.2, 0.0, 4.5), (-4.2, 1.5, 0.6, 4.0), (-5.2, 0.8, 1.8, 3.6)]
    pts = []
    for z, w, y0, y1 in rings:
        for a in range(8):
            ang = 2 * math.pi * (a + 0.5) / 8
            x = w * math.sin(ang)
            y = (y0 + y1) / 2 + (y1 - y0) / 2 * math.cos(ang) * 1.08
            y = max(y0, min(y1, y))
            pts.append((x, y, z))
    return _hull(key, pts)


def _heli_glass_geo():
    key = ('fz_heli_glass',)
    if key in _GEO:
        return _GEO[key]
    pts = [(0.0, 2.15, 5.95), (-0.75, 2.0, 5.75), (0.75, 2.0, 5.75), (-1.55, 1.9, 5.05), (1.55, 1.9, 5.05),
           (-1.75, 3.35, 4.3), (1.75, 3.35, 4.3), (-1.2, 3.95, 3.2), (1.2, 3.95, 3.2), (0.0, 3.4, 4.75),
           (-1.9, 2.0, 3.6), (1.9, 2.0, 3.6), (0.0, 2.3, 3.4)]
    return _hull(key, pts)


def helicopter_items(pos=None, rot=HELI_ROT, t=0.0, scale=1.0, door=1.0, m=None):
    if m is None:
        pos = HELI_POS if pos is None else pos
        m = mat_trs(pos, rot) @ scale_m(scale)
    g = G(m)
    g.mesh(_heli_body_geo(), color=RED)
    g.mesh(_heli_glass_geo(), color=GLASS, rim=0.0)
    # white belly stripe + nose band
    g.cbox((4.62, 0.55, 7.6), (0, 1.25, 0.1), WHITE, ch=0.2)
    # side windows (rear) + the open door recess on +X
    for sx in (-1, 1):
        g.cbox((0.12, 1.0, 1.3), (sx * 2.22, 3.2, -1.8), GLASS_L)
    g.cbox((0.2, 3.3, 3.1), (2.2, 2.05, 0.9), DARK)          # open door hole
    g.cbox((0.16, 3.2, 2.9), (2.42, 2.1, -2.2 - 0.6 * (1 - door)), RED_D)   # door slid back
    g.cbox((0.12, 0.2, 3.3), (2.3, 3.75, 0.9), STEEL_D)      # door rail
    # tail boom, fin, stabiliser
    g.strut((0, 3.0, -4.6), (0, 3.6, -13.8), 0.85, RED, n=6, r1=0.38)
    g.cbox((0.25, 3.0, 1.6), (0, 4.9, -13.6), RED_D, rot=(0, -18, 0))
    g.cbox((3.2, 0.18, 0.9), (0, 3.6, -12.6), WHITE)
    g.cbox((0.28, 0.5, 1.2), (0, 3.6, -13.6), WHITE)
    # engine hump + mast
    g.cbox((2.6, 0.9, 4.2), (0, 4.75, -0.8), WHITE, ch=0.3)
    g.frus(6, 0.32, 0.22, 1.0, (0, 5.6, -0.3), STEEL_D)
    # skids
    for sx in (-1, 1):
        g.strut((sx * 1.6, 0.1, 2.2), (sx * 2.6, -1.4, 2.2), 0.12, STEEL_D)
        g.strut((sx * 1.6, 0.1, -2.0), (sx * 2.6, -1.4, -2.0), 0.12, STEEL_D)
        g.strut((sx * 2.6, -1.45, -3.6), (sx * 2.6, -1.45, 3.4), 0.15, STEEL)
        g.strut((sx * 2.6, -1.45, 3.4), (sx * 2.6, -1.0, 4.4), 0.15, STEEL)
    # hoist boom over the door
    px, py, pz = HELI_PULLEY
    g.strut((2.1, 4.3, pz), (px, py + 0.25, pz), 0.12, STEEL)
    g.frus(8, 0.26, 0.26, 0.16, (px, py, pz), YEL, rot=(0, 0, 90))
    # main rotor
    ang = (t * 360 * 1.7) % 90.0
    hub = (0, 6.15, -0.3)
    g.frus(6, 0.42, 0.3, 0.35, hub, STEEL_D)
    for i in range(4):
        a = ang + 90 * i
        Mb = trans(*hub) @ rot_y(a) @ trans(0, 0.12, 4.6)
        g.items.append(_mi(cbox_geo(0.75, 0.1, 8.4), g.M @ Mb, DARK))
    disc = frus_geo(16, 9.2, 9.2, 0.05)
    g.items.append(_mi(disc, g.M @ trans(hub[0], hub[1] + 0.12, hub[2]), (220, 230, 240), alpha=0.16, cast=False))
    # tail rotor (on +X side of the fin)
    Mt = trans(0.35, 4.9, -13.7) @ rot_z(90) @ rot_y(ang * 3)
    for i in range(2):
        g.items.append(_mi(cbox_geo(0.35, 0.06, 2.6), g.M @ Mt @ rot_y(90 * i), DARK))
    g.items.append(_mi(frus_geo(12, 1.4, 1.4, 0.03), g.M @ Mt, (220, 230, 240), alpha=0.18, cast=False))
    # beacon
    g.frus(6, 0.14, 0.1, 0.2, (0, 4.4, -13.8 + 0.2), (255, 60, 60), emit=1.0 if (t * 2) % 1 < 0.5 else 0.2)
    return g.items


def heli_cable(a, b, sag=0.0, r=0.055, color=(36, 36, 44)):
    g = G()
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = 6 if sag else 1
    pts = []
    for i in range(n + 1):
        u = i / n
        p = a + (b - a) * u
        p[1] -= sag * 4 * u * (1 - u)
        pts.append(p)
    for p, q in zip(pts[:-1], pts[1:]):
        g.strut(p, q, r, color, n=5, cast=False)
    return g.items


def _pac_landmarks():
    M = mat_trs(HELI_POS, HELI_ROT)
    pul = np.array(_pt(M, HELI_PULLEY))
    hook = pul - np.array([0, HOOK_DROP, 0])
    feet = hook - np.array([0, 5.75, 0])
    face = feet + np.array([0, 4.64, 0])
    plat_y = float(face[1] - 4.0)
    yaw = HELI_ROT[0]
    # platform under the cabin: local x 1.1, its floor in world y plat_y
    pc_local = np.array([PLATFORM_LOCAL[0], 0.0, PLATFORM_LOCAL[2]])
    pc = np.array(_pt(M, pc_local))
    pc[1] = plat_y
    # crew stand at the platform edge nearest Milo, facing his head
    ex = np.array(_pt(M, (1, 0, 0))) - np.array(_pt(M, (0, 0, 0)))
    ez = np.array(_pt(M, (0, 0, 1))) - np.array(_pt(M, (0, 0, 0)))
    crew = []
    for dz, dx in ((0.95, 0.95), (-0.85, 1.05)):
        p = pc + ex * dx + ez * dz
        p[1] = plat_y
        d = face - p
        cy = math.degrees(math.atan2(d[0], d[2]))
        crew.append((tuple(round(float(v), 3) for v in p), round(cy, 1)))
    return {'hook': tuple(float(v) for v in hook), 'milo': (tuple(float(v) for v in feet), yaw - 25.0),
            'face': tuple(float(v) for v in face), 'platform': tuple(float(v) for v in pc), 'platform_y': plat_y,
            'crew': crew, 'pulley': tuple(float(v) for v in pul), 'ex': ex, 'ez': ez}


_PL = _pac_landmarks()


def _platform_items():
    """Small hanging work platform (steel grate floor, yellow rails on the far sides, 4 cables to the skids)."""
    key = ('fz_platform',)
    if key in _C:
        return _C[key]
    M = mat_trs(HELI_POS, HELI_ROT)
    pc = np.array(_PL['platform'])
    yaw = HELI_ROT[0]
    P = trans(*pc) @ rot_y(yaw)
    g = G(P)
    W, D = 2.6, 3.6                           # local x (toward Milo = +x), z
    g.cbox((W, 0.22, D), (0, -0.11, 0), STEEL_D, ch=0.06)
    g.cbox((W - 0.25, 0.04, D - 0.25), (0, 0.01, 0), (126, 132, 146))
    for x in (-W / 2 + 0.06,):
        g.strut((x, 0, -D / 2), (x, 1.2, -D / 2), 0.05, YEL)
        g.strut((x, 0, D / 2), (x, 1.2, D / 2), 0.05, YEL)
        g.strut((x, 1.2, -D / 2), (x, 1.2, D / 2), 0.05, YEL)
    for z in (-D / 2 + 0.05, D / 2 - 0.05):
        g.strut((-W / 2, 1.2, z), (W / 2 - 0.3, 1.2, z), 0.05, YEL)
        g.strut((W / 2 - 0.3, 0, z), (W / 2 - 0.3, 1.2, z), 0.05, YEL)
    items = g.items
    # cables from the platform corners up to the skid rails
    for sx, sz in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        c = _pt(P, (sx * (W / 2 - 0.1), 0.0, sz * (D / 2 - 0.1)))
        top = _pt(M, (sx * 2.6, -1.45, sz * 1.9))
        items += heli_cable(c, top, r=0.035)
    _C[key] = items
    return items


def _hook_items():
    g = G()
    pul = np.array(_PL['pulley'])
    hook = np.array(_PL['hook'])
    out = heli_cable(pul, hook + np.array([0, 0.25, 0]), r=0.05)
    g.frus(6, 0.16, 0.12, 0.4, hook + np.array([0, 0.45, 0]), YEL)
    g.cbox((0.12, 0.45, 0.32), hook + np.array([0, 0.05, 0]), STEEL_D)
    return out + g.items


def _steam_blobs():
    key = ('fz_steamg',)
    if key in _C:
        return _C[key]
    _C[key] = [rock_geo(900 + i, 1, 0.18, (1.0, 0.75, 1.0)) for i in range(3)]
    return _C[key]


def steam_items(t, steam=1.0, center=PAC_C, n=26, area=(90.0, 70.0), z0=-80.0, seed=5):
    """Wobbling, rising steam wisps over the water (loop 3.2 s each, staggered)."""
    out = []
    if steam <= 0.01:
        return out
    r = _rng(seed, 1)
    geos = _steam_blobs()
    for i in range(n):
        x = center[0] + r.uniform(-area[0] / 2, area[0] / 2)
        z = center[2] + z0 + r.uniform(0, area[1])
        per = r.uniform(2.6, 3.8)
        ph = (t / per + r.uniform(0, 1)) % 1.0
        base_s = r.uniform(1.0, 2.2)
        for j in range(3):
            u = (ph + j * 0.18) % 1.0
            y = 0.3 + u * 9.0 * base_s
            wob = math.sin(u * 6.0 + i) * 0.8 * u * base_s
            s = base_s * (0.5 + 0.9 * u)
            a = steam * 0.22 * math.sin(math.pi * u) ** 0.8
            if a < 0.03:
                continue
            M = trans(x + wob, y, z + 0.4 * math.cos(u * 5 + i)) @ rot_y(i * 40 + u * 60) @ scale_m(s * 0.75, s * 2.0, s * 0.75)
            out.append(_mi(geos[(i + j) % 3], M, (246, 248, 252), alpha=a, cast=False, unlit=True))
    return out


def _haze(steam, n=14, seed=9):
    """Low steam haze hugging the water: big soft additive sprites."""
    out = []
    if steam <= 0.01:
        return out
    r = _rng(seed, 2)
    for i in range(n):
        p = PAC_C + np.array([r.uniform(-45, 45), r.uniform(0.8, 2.5), r.uniform(-90, 10)])
        out.append(sprite(p, r.uniform(16, 30), (255, 255, 255), 0.22 * steam))
    return out


def _haze_islands():
    key = ('fz_islands',)
    if key in _C:
        return _C[key]
    b = Batch('fz_isl')
    r = _rng(88, 1)
    for i in range(6):
        a = math.radians(-150 + i * 22 + r.uniform(-6, 6))
        d = r.uniform(220, 360)
        x, z = PAC_C[0] + d * math.sin(a), PAC_C[2] - d * abs(math.cos(a))
        s = r.uniform(14, 30)
        g = rock_geo(950 + i, 1, 0.22, (1.6, 0.45, 1.0))
        b.add(g, trans(x, -s * 0.1, z) @ rot_y(r.uniform(0, 360)) @ scale_m(s), (120, 160, 110), cast=False)
    _C[key] = b.items()
    return _C[key]


def pacific_items(t=0.0, steam=1.0, heli=True):
    out = AR.sea_items(tuple(PAC_C), t, AR.SEA_PACIFIC, amp=0.3, key='pacific', seed=11)
    out += _haze_islands()
    out += steam_items(t, steam)
    out += _haze(steam)
    if heli:
        out += helicopter_items(HELI_POS, HELI_ROT, t)
        out += _hook_items()
        out += _platform_items()
        # rotor downwash ring on the water
        hp = np.array(_PL['hook'])
        out.append(sprite((hp[0], 0.4, hp[2]), 18.0, (230, 245, 255), 0.25))
    return out


PACIFIC = {'center': tuple(float(v) for v in PAC_C), 'heli': tuple(float(v) for v in HELI_POS), 'heli_rot': HELI_ROT,
           'hook': _PL['hook'], 'milo': _PL['milo'], 'crew': _PL['crew'], 'platform': _PL['platform'],
           'platform_y': _PL['platform_y'], 'face': _PL['face'], 'pulley': _PL['pulley']}


def pacific_look(center=None, radius=30, strength=0.3):
    return {'sky': {'top': (120, 170, 226), 'horizon': (255, 220, 168), 'bottom': (236, 200, 160),
                    'glow': {'dir': (0.4, 0.5, -0.7), 'color': (255, 236, 170), 'size': 9, 'strength': 0.85}},
            'light': {'dir': (0.3, -1.0, -0.55), 'ambient': 0.66, 'key': 0.55, 'color': (255, 236, 200),
                      'ambient_color': (255, 236, 220)},
            'post': {'bloom': 0.35, 'vignette': 0.22, 'grade': (255, 246, 232), 'saturation': 1.1},
            'fog': {'color': (255, 222, 184), 'start': 40.0, 'end': 320.0, 'max': 0.8},
            'shadows': {'strength': strength, 'radius': radius,
                        'center': tuple(center if center is not None else PACIFIC['face'])}}


# ================================================================ EARTH -> CUE BALL
FE_C = np.array([0.0, 12000.0, 0.0])
FE_R = 24.0
FE_ROT = (25.0, 0.0, 0.0)
PAC_LOCAL = _unit((0.031, 0.045, 0.997))       # an ocean facet (Pacific) facing the camera, right of centre
TQ = 48                                        # ring sweep quantisation


def _fe_M(t, spin):
    return mat_trs(tuple(FE_C), (FE_ROT[0] + (3.0 * t if spin else 0.0), 0, 0), (FE_R, FE_R, FE_R))


def _theta(tq):
    """Ring angle from the Pacific point; eased so the sweep across the visible face takes most of the time."""
    return math.pi * (tq / TQ) ** 1.8


def _earth_fz_groups(tq):
    th = _theta(tq)
    base = SP._sphere_base(3, 21, 0.018)

    def col(fi, n):
        r = _rng(22, fi)
        ang = math.acos(max(-1.0, min(1.0, float(np.dot(n, PAC_LOCAL)))))
        if tq > 0 and ang < th:
            if ang > th - 0.16:
                return CYAN_L if r.random() < 0.6 else (150, 236, 255)
            return [(244, 249, 255), (226, 240, 252), (236, 245, 255), (212, 232, 250)][int(r.integers(0, 4))]
        polar = abs(n[1]) > 0.9 + 0.03 * math.sin(n[0] * 7)
        if polar:
            return [(242, 248, 255), (214, 234, 252)][int(r.integers(0, 2))]
        land, kind = SP._land(n)
        if land:
            if kind == 'd':
                return (226, 196, 112) if r.random() < 0.7 else (206, 172, 96)
            return (100, 196, 84) if r.random() < 0.6 else (72, 170, 76)
        return (40, 126, 232) if r.random() < 0.7 else (54, 144, 244)
    return SP._grouped(('earth_fz', tq), base, col)


def _ring_geo(tq, width, lift, key):
    gk = ('fz_ring', tq, round(width, 3), round(lift, 3), key)
    if gk in _GEO:
        return _GEO[gk]
    th = _theta(tq)
    P = PAC_LOCAL
    e1 = _unit(np.cross(P, (0, 1, 0)))
    e2 = np.cross(P, e1)
    N = 96
    V, F = [], []
    for i in range(N):
        ph = 2 * math.pi * i / N
        d = math.cos(ph) * e1 + math.sin(ph) * e2
        for j, (dt, rr) in enumerate(((-width, 1.0 + lift * 0.3), (0.0, 1.0 + lift), (width, 1.0 + lift * 0.3))):
            a = max(0.0, th + dt)
            V.append(tuple((math.cos(a) * P + math.sin(a) * d) * rr))
    for i in range(N):
        a, b = i * 3, ((i + 1) % N) * 3
        for j in range(2):
            F.append([a + j, b + j, b + j + 1, a + j + 1])
            F.append([a + j, a + j + 1, b + j + 1, b + j])     # both sides (additive, no culling worries)
    g = (gk, np.array(V), F)
    _GEO[gk] = g
    return g


def earth_freeze(t=0.0, k=0.0, spin=True, stars=True):
    k = max(0.0, min(1.0, float(k)))
    ks = min(1.0, k / 0.78)
    tq = int(round(ks * TQ))
    M = _fe_M(t, spin)
    out = SP._planet(_earth_fz_groups(tq), M, cast=False)
    if k < 0.6:
        out.append(_mi(SP._clouds(), M, (250, 252, 255), cast=False))
    Pw = np.array(_pt(M, PAC_LOCAL))                       # world point on the surface
    Pn = _unit(Pw - FE_C)
    # the ring: wide cyan glow band + bright white core (additive)
    if 0 < tq < TQ:
        fade = min(1.0, (1 - ks) * 6)
        out.append(_mi(_ring_geo(tq, 0.11, 0.05, 'glow'), M, CYAN, blend='add', unlit=True, emit=1.0,
                       alpha=0.85 * fade, cast=False))
        out.append(_mi(_ring_geo(tq, 0.035, 0.07, 'core'), M, (240, 255, 255), blend='add', unlit=True, emit=1.0,
                       alpha=1.0 * fade, cast=False))
    # blast flash at the Pacific
    if k < 0.25:
        a = 1 - k / 0.25
        out.append(sprite(Pw + Pn * 2, 30 + 90 * (1 - a), (220, 250, 255), a))
        out.append(sprite(Pw + Pn * 2, 14 + 30 * (1 - a), (255, 255, 255), a))
    # atmosphere: blue -> icy cyan -> white
    atm = SL._mix((80, 160, 255), (190, 240, 255), ks)
    out.append(sprite(tuple(FE_C), FE_R * 2.75, atm, 0.5 + 0.2 * ks))
    # cue ball: smooth glossy sphere fades in over the facets
    if k > 0.78:
        c = (k - 0.78) / 0.22
        out.append({'kind': 'sphere', 'radius': FE_R * 1.045, 'pos': tuple(FE_C), 'color': (236, 240, 248),
                    'alpha': min(1.0, c * 1.3), 'cast': False, 'rim': 0.3})
        hp = FE_C + _unit(SP.SUN_DIR + np.array([0, 0, 1.0])) * FE_R * 1.06
        out.append(sprite(hp, FE_R * 0.45, (255, 255, 255), 0.95 * c))
        out.append(sprite(hp, FE_R * 0.16, (255, 255, 255), 1.0 * c))
    if stars:
        out += SP.stars_items(tuple(FE_C), 900, 60, seed=9)
    return out


EARTH_FZ = {'center': tuple(float(v) for v in FE_C), 'r': FE_R,
            'pacific': _pt(_fe_M(0, False), PAC_LOCAL),
            'pacific_n': tuple(float(v) for v in _unit(np.array(_pt(_fe_M(0, False), PAC_LOCAL)) - FE_C))}


# ================================================================ FROZEN CITY
ROAD_Z = 6.0
SW_Z = 10.5
SW_Y = 0.2
X0, X1 = -140.0, 40.0
ROAD_C = (178, 192, 214)
SIDEWALK_C = (214, 224, 238)
FACADES = [(150, 92, 96), (204, 196, 188), (110, 140, 160), (186, 160, 132), (140, 120, 150), (176, 108, 90),
           (226, 214, 196), (120, 130, 150)]
WIN = (52, 76, 112)
WIN_FROST = (170, 204, 232)
THRONE_POS = (0.0, 0.0, 0.0)
THRONE_YAW = 90.0


def _building(b, x0, x1, side, h, col, r):
    """One faceted building: body, plinth, windows with snowy sills + icicles, roof snow cap + icicles."""
    zf = SW_Z * side
    D = 14.0
    cx = (x0 + x1) / 2
    W = x1 - x0
    cz = zf + side * D / 2
    b.cbox((W - 0.3, h, D), (cx, h / 2, cz), col, ch=0.35)
    b.cbox((W, 0.8, D + 0.3), (cx, 0.4, cz), SL._sh(col, 0.8), ch=0.15)
    # ground-floor shop glass + awning with snow
    gw = W - 3.0
    b.cbox((gw, 3.2, 0.25), (cx, 2.4, zf - side * 0.05), WIN, ch=0.08)
    b.cbox((gw + 0.4, 0.3, 1.8), (cx, 4.3, zf - side * 0.9), SL._sh(col, 0.7), rot=(0, side * -10, 0), ch=0.08)
    b.cbox((gw + 0.5, 0.35, 1.9), (cx, 4.6, zf - side * 0.9), SNOW, rot=(0, side * -10, 0), ch=0.15)
    for i in range(int(gw / 1.6)):
        if r.random() < 0.7:
            x = cx - gw / 2 + 0.6 + i * 1.6 + r.uniform(-0.2, 0.2)
            L = r.uniform(0.5, 1.4)
            b.spike((x, 4.35, zf - side * 1.75), (x, 4.35 - L, zf - side * 1.75), 0.12, ICE_C)
    # upper windows
    floors = int((h - 6.0) / 3.4)
    ncol = max(2, int(W / 3.2))
    for f in range(floors):
        y = 7.6 + f * 3.4
        for c in range(ncol):
            x = cx - W / 2 + W * (c + 0.5) / ncol
            fr = r.random() < 0.35
            b.cbox((1.5, 2.0, 0.2), (x, y, zf - side * 0.02), WIN_FROST if fr else WIN, ch=0.05)
            b.cbox((1.9, 0.22, 0.6), (x, y - 1.1, zf - side * 0.2), SNOW, ch=0.08)
            if r.random() < 0.55:
                for j in range(int(r.integers(1, 4))):
                    xx = x + r.uniform(-0.7, 0.7)
                    L = r.uniform(0.4, 1.3)
                    b.spike((xx, y - 1.2, zf - side * 0.35), (xx, y - 1.2 - L, zf - side * 0.35), 0.09, ICE_C)
    # roof: snow cap + cornice icicles
    b.cbox((W + 0.2, 0.7, D + 0.4), (cx, h + 0.2, cz), SNOW, ch=0.3)
    for i in range(3):
        g = rock_geo(1000 + int(r.integers(0, 6)), 0, 0.15, (1.0, 0.35, 0.8))
        b.add(g, trans(cx + r.uniform(-W / 3, W / 3), h + 0.5, cz + r.uniform(-3, 3)) @ scale_m(r.uniform(1.4, 2.6)),
              SNOW)
    n_ic = int(W / 0.9)
    for i in range(n_ic):
        if r.random() < 0.75:
            x = x0 + 0.4 + i * (W - 0.8) / max(1, n_ic - 1)
            L = r.uniform(0.6, 2.6)
            b.spike((x, h - 0.1, zf - side * 0.25), (x + r.uniform(-0.1, 0.1), h - 0.1 - L, zf - side * 0.25),
                    r.uniform(0.12, 0.22), ICE_1 if i % 3 else ICE_C)


def _car_geo(seed):
    key = ('fz_car', seed)
    if key in _GEO:
        return _GEO[key]
    pts = []
    for x in (-2.3, 2.3):
        for z in (-1.05, 1.05):
            pts += [(x, 0.45, z), (x * 0.97, 1.25, z * 0.97)]
    pts += [(2.45, 0.8, 0.9), (2.45, 0.8, -0.9), (-2.45, 0.85, 0.9), (-2.45, 0.85, -0.9)]
    body = _hull(key, pts)
    return body


def _cabin_geo():
    key = ('fz_cabin',)
    if key in _GEO:
        return _GEO[key]
    pts = []
    for (x, y, w) in ((-1.4, 1.2, 0.98), (1.0, 1.2, 0.98), (-1.0, 2.05, 0.82), (0.45, 2.05, 0.82)):
        pts += [(x, y, w), (x, y, -w)]
    return _hull(key, pts)


def _shell_geo(seed):
    key = ('fz_shell', seed)
    if key in _GEO:
        return _GEO[key]
    r = _rng(seed, 7)
    pts = []
    for i in range(26):
        a = r.uniform(0, 2 * math.pi)
        y = r.uniform(0.15, 2.7)
        rx = 2.75 * (1 - max(0, y - 1.6) * 0.35)
        rz = 1.4 * (1 - max(0, y - 1.6) * 0.3)
        pts.append((rx * math.cos(a) * r.uniform(0.9, 1.1), y, rz * math.sin(a) * r.uniform(0.9, 1.1)))
    pts += [(0.0, 2.75, 0.0), (-0.6, 2.6, 0.3), (2.8, 0.1, 0.0), (-2.8, 0.1, 0.0)]
    return _hull(key, pts)


def car_iced_items(pos, yaw=0.0, color=(60, 110, 220), seed=0, b=None):
    """Toy car (front = local +X) frozen inside a faceted translucent ice shell with spikes + roof snow."""
    own = b is None
    if own:
        b = Batch(('fz_carb', seed, tuple(np.round(pos, 2)), yaw))
    M = mat_trs(pos, (yaw, 0, 0))
    b.add(_car_geo(0), M, color)
    b.add(_cabin_geo(), M, SL._sh(color, 0.92))
    for sx in (-1.6, 1.6):
        for sz in (-1.0, 1.0):
            b.add(frus_geo(8, 0.42, 0.42, 0.3), M @ trans(sx, 0.42, sz) @ rot_x(90), (36, 38, 46))
    for sz in (-0.95, 0.95):
        b.add(cbox_geo(0.12, 0.6, 1.5), M @ trans(-0.2, 1.62, sz * 0.9) @ rot_x(sz * 10), (40, 60, 90))
    b.add(cbox_geo(1.6, 0.35, 1.5), M @ trans(-0.2, 2.15, 0), SNOW)
    r = _rng(seed, 3)
    for i in range(5):
        x = r.uniform(-2.0, 2.0)
        z = r.choice([-1.25, 1.25])
        bb = (x, r.uniform(1.6, 2.2), z)
        b.spike(bb, (x + r.uniform(-0.3, 0.3), bb[1] + r.uniform(0.6, 1.3), z * 1.35), 0.22, ICE_C, M0=M)
    for i in range(6):
        x = r.uniform(-2.3, 2.3)
        z = r.choice([-1.35, 1.35])
        b.spike((x, 1.0, z), (x, 1.0 - r.uniform(0.4, 0.8), z), 0.12, ICE_1, M0=M)
    out = b.items() if own else []
    shell = _mi(_shell_geo(seed % 4), M, (176, 226, 248), alpha=0.42, cast=False, emit=0.1)
    out.append(shell)
    return out


def hydrant_items(pos, yaw=0.0):
    g = G(mat_trs(pos, (yaw, 0, 0)))
    red = (214, 46, 40)
    g.frus(8, 0.42, 0.42, 0.25, (0, 0.12, 0), SL._sh(red, 0.8))
    g.frus(8, 0.32, 0.3, 1.1, (0, 0.8, 0), red)
    g.frus(8, 0.36, 0.14, 0.45, (0, 1.55, 0), red)
    for s in (-1, 1):
        g.frus(6, 0.14, 0.14, 0.35, (s * 0.38, 0.95, 0), (238, 190, 60), rot=(0, 0, 90))
    g.mesh(_hull(('fz_hyd_shell',), [(0.55 * math.cos(a), y, 0.55 * math.sin(a)) for a in np.linspace(0, 6, 7)
                                       for y in (0.0, 1.5)] + [(0, 2.05, 0), (0.15, 1.9, 0.2)]),
           color=(176, 226, 248), alpha=0.45, cast=False)
    for a in range(5):
        aa = a * 1.25
        g.mesh(spike_geo(), M=spike_m((0.5 * math.cos(aa), 1.3, 0.5 * math.sin(aa)),
                                      (0.62 * math.cos(aa), 0.6, 0.62 * math.sin(aa)), 0.12), color=ICE_C)
    g.mesh(spike_geo(), M=spike_m((0, 1.9, 0), (0.1, 2.7, 0.05), 0.2), color=ICE_1)
    return g.items


def _streetlight(b, x, side, r):
    z = side * (ROAD_Z + 0.9)
    b.add(frus_geo(6, 0.16, 0.12, 8.0), trans(x, 4.2, z), (70, 80, 96))
    b.add(frus_geo(6, 0.1, 0.1, 2.2), trans(x, 8.1, z - side * 1.0) @ rot_x(90), (70, 80, 96))
    b.cbox((0.8, 0.35, 1.0), (x, 8.0, z - side * 2.0), (90, 100, 118))
    b.cbox((0.9, 0.2, 1.1), (x, 8.3, z - side * 2.0), SNOW)
    for i in range(4):
        L = r.uniform(0.5, 1.5)
        zz = z - side * (0.3 + i * 0.5)
        b.spike((x, 7.95, zz), (x, 7.95 - L, zz), 0.1, ICE_C)


def _drift(b, x, z, s, r, sq=(1.0, 0.3, 0.7)):
    g = rock_geo(1100 + int(r.integers(0, 8)), 1, 0.12, sq)
    b.add(g, trans(x, SW_Y * 0.5, z) @ rot_y(r.uniform(0, 360)) @ scale_m(s), SNOW, cast=False)


CARS = [((-12.0, SW_Y, 8.0), -8.0, (60, 110, 220)), ((-24.0, SW_Y, -8.1), 172.0, (226, 70, 52)),
        ((-38.0, SW_Y, 8.1), 4.0, (250, 196, 50)), ((9.0, SW_Y, -8.2), 186.0, (70, 170, 110)),
        ((-55.0, SW_Y, -8.0), 176.0, (240, 240, 236)), ((15.0, SW_Y, 8.2), -10.0, (150, 80, 180))]
HYDRANT = (-4.0, SW_Y, -7.6)
MAMMOTH_PATHS = [((-70.0, 0.0, 4.5), (-4.0, 0.0, 4.5)), ((-88.0, 0.0, -4.5), (-12.0, 0.0, -4.5))]


def _city_static():
    key = ('fz_city',)
    if key in _C:
        return _C[key]
    r = _rng(2026, 12)
    b = Batch('fz_city_b')
    # ground: road, sidewalks, kerbs, far ground
    L = X1 - X0
    b.cbox((L, 0.2, 2 * ROAD_Z), ((X0 + X1) / 2, -0.1, 0), ROAD_C, ch=0.02, cast=False)
    for s in (-1, 1):
        b.cbox((L, 0.4, SW_Z - ROAD_Z + 6), ((X0 + X1) / 2, 0.0, s * (ROAD_Z + (SW_Z - ROAD_Z + 6) / 2)),
               SIDEWALK_C, ch=0.08, cast=False)
        b.cbox((L, 0.42, 0.35), ((X0 + X1) / 2, 0.01, s * ROAD_Z), (236, 242, 250), ch=0.08, cast=False)
    # packed-snow ridges along the lanes (low, wide)
    for z in (-4.5, 4.5):
        for i in range(9):
            x = X0 + 12 + i * 19 + r.uniform(-4, 4)
            b.add(rock_geo(1200 + i % 5, 0, 0.2, (1.0, 0.1, 0.35)), trans(x, 0.0, z + r.uniform(-0.3, 0.3))
                  @ scale_m(r.uniform(2.5, 4.0), 1.0, 1.6), (232, 240, 250), cast=False)
    # buildings both sides
    for side in (-1, 1):
        x = X0
        i = 0
        while x < X1:
            W = r.uniform(9, 15)
            h = r.uniform(12, 26) if abs(x) > 30 else r.uniform(14, 22)
            col = FACADES[(i * 3 + (side > 0)) % len(FACADES)]
            _building(b, x, x + W - 0.4, side, h, col, r)
            x += W
            i += 1
        # far towers behind
        for j in range(6):
            xx = X0 + 20 + j * 32 + r.uniform(-8, 8)
            hh = r.uniform(30, 55)
            b.cbox((12, hh, 12), (xx, hh / 2, side * (SW_Z + 24)), SL._sh(FACADES[j % 8], 0.85), ch=0.5)
            b.cbox((12.3, 0.8, 12.3), (xx, hh + 0.2, side * (SW_Z + 24)), SNOW, ch=0.3)
    # street end: a block across the far end
    b.cbox((10, 40, 60), (X0 - 6, 20, 0), (150, 160, 178), ch=0.6)
    # streetlights + drifts
    for k, x in enumerate(range(int(X0) + 14, int(X1), 24)):
        _streetlight(b, x + 0.0, 1 if k % 2 else -1, r)
    for i in range(46):
        side = 1 if i % 2 else -1
        x = X0 + r.uniform(0, L)
        _drift(b, x, side * r.uniform(SW_Z - 1.6, SW_Z - 0.4), r.uniform(1.4, 2.6), r)
    for i in range(18):
        x = X0 + r.uniform(0, L)
        _drift(b, x, r.choice([-1, 1]) * r.uniform(ROAD_Z - 0.6, ROAD_Z + 0.4), r.uniform(1.0, 1.8), r,
               (1.6, 0.3, 0.6))
    items = b.items()
    for i, (p, yaw, col) in enumerate(CARS):
        items += car_iced_items(p, yaw, col, seed=i)
    items += hydrant_items(HYDRANT, 20.0)
    _C[key] = items
    return items


_FLAKE = None


def snow(t, center=(0, 0, 0), radius=26.0, height=22.0, n=220, seed=3, speed=2.2, size=0.11):
    """Falling faceted snowflakes in a box around center (loops; deterministic in t)."""
    g = SL.rock_geo(1300, 0, 0.2, (1.0, 0.45, 1.0))
    r = _rng(seed, 4)
    cx, cy, cz = center
    out = []
    for i in range(n):
        x0 = r.uniform(-radius, radius)
        z0 = r.uniform(-radius, radius)
        ph = r.uniform(0, height)
        y = height - ((t * speed * r.uniform(0.7, 1.3) + ph) % height)
        x = x0 + math.sin(t * 1.3 + i) * 0.4
        z = z0 + math.cos(t * 1.1 + i * 0.7) * 0.4
        s = size * r.uniform(0.7, 1.5)
        out.append(_mi(g, trans(cx + x, cy + y, cz + z) @ rot_y(i * 37 + t * 90) @ rot_x(i * 13) @ scale_m(s),
                       (250, 252, 255), cast=False, emit=0.35))
    return out


# ---------------------------------------------------------------- ice throne
def _throne_static():
    key = ('fz_throne',)
    if key in _C:
        return _C[key]
    b = Batch('fz_throne_b')
    r = _rng(77, 7)
    I = np.eye(4)

    def hullbox(k, sx, sy, sz, y0, z0=0.0, jit=0.08, taper=1.0):
        pts = []
        for X in (-1, 1):
            for Z in (-1, 1):
                pts.append((X * sx / 2 + r.uniform(-jit, jit), y0 + r.uniform(-jit, 0), z0 + Z * sz / 2 + r.uniform(-jit, jit)))
                pts.append((X * sx / 2 * taper + r.uniform(-jit, jit), y0 + sy + r.uniform(-jit, jit),
                            z0 + Z * sz / 2 * taper + r.uniform(-jit, jit)))
        return _hull(('fz_thr', k), pts)
    b.add(hullbox('step0', 5.6, 0.45, 5.0, 0.0, 0.2), I, ICE_2)
    b.add(hullbox('step1', 4.6, 0.4, 4.0, 0.42, 0.0), I, ICE_1)
    b.add(hullbox('seat', 2.7, 1.45, 2.0, 0.8, 0.1, taper=0.97), I, ICE_W)
    b.add(hullbox('cush', 2.5, 0.12, 1.8, 2.22, 0.15, jit=0.03), I, (170, 226, 250))
    # backrest = a cluster of three faceted crystal slabs (chamfered, pointed tops)
    def crystal(k, w, h, d, apex, ch=0.22):
        pts = []
        for X in (-1, 1):
            for Z in (-1, 1):
                for y in (0.0, h):
                    pts += [(X * (w / 2 - ch), y, Z * d / 2), (X * w / 2, y, Z * (d / 2 - ch))]
        pts += [(0.0, h + apex, 0.0), (-w * 0.2, h + apex * 0.6, d * 0.3), (w * 0.2, h + apex * 0.55, -d * 0.3)]
        return _hull(('fz_thr', k), pts)
    b.add(crystal('bc', 2.3, 4.6, 0.6, 1.9), trans(0, 0.8, -1.3), ICE_1)
    b.add(crystal('bs', 1.3, 3.4, 0.55, 1.3), trans(-1.3, 0.8, -1.25) @ rot_z(9) @ rot_y(-12), ICE_W)
    b.add(crystal('bs', 1.3, 3.4, 0.55, 1.3), trans(1.3, 0.8, -1.25) @ rot_z(-9) @ rot_y(12), ICE_2)
    b.add(crystal('bf', 1.2, 2.6, 0.3, 0.8), trans(0, 2.4, -0.95), (186, 234, 255))
    # crown of spikes fanning out behind/above the backrest (the ONE spike mesh)
    for i in range(11):
        a = math.radians(-75 + i * 15)
        L = 3.4 + 2.4 * math.cos(a) ** 2 + r.uniform(-0.4, 0.4)
        base = np.array([math.sin(a) * 1.0, 5.0 + math.cos(a) * 0.8, -1.55])
        tip = base + np.array([math.sin(a) * L * 0.75, math.cos(a) * L, -0.3])
        b.spike(base, tip, 0.5 + 0.15 * math.cos(a), ICE_C if i % 2 else ICE_W, roll=i * 31)
    # armrests with spike tips
    for s in (-1, 1):
        b.add(hullbox('arm%d' % s, 0.55, 1.0, 2.2, 2.2, 0.0, taper=0.9), trans(s * 1.55, 0, 0), ICE_2)
        b.spike((s * 1.55, 3.1, 1.0), (s * 1.75, 4.2, 1.35), 0.28, ICE_C)
        b.spike((s * 1.55, 3.1, -0.6), (s * 1.9, 3.9, -0.7), 0.22, ICE_W)
    # base shards
    for i in range(10):
        a = 2 * math.pi * i / 10 + r.uniform(-0.2, 0.2)
        base = np.array([math.cos(a) * 2.6, 0.2, math.sin(a) * 2.4 + 0.2])
        if base[2] > 1.5 and abs(base[0]) < 1.8:
            continue                          # keep the front of the steps clear for his feet
        tip = base + np.array([math.cos(a) * 0.6, r.uniform(0.9, 1.8), math.sin(a) * 0.6])
        b.spike(base, tip, 0.32, ICE_C if i % 2 else ICE_1, roll=i * 19)
    _C[key] = b
    return b


THRONE_SEAT_LOCAL = (0.0, 2.27, 0.25)


def ice_throne_items(pos=THRONE_POS, rot=(THRONE_YAW, 0, 0)):
    b = _throne_static()
    M = mat_trs(pos, rot)
    out = []
    for i, ((col, kw), pl) in enumerate(sorted(b.parts.items(), key=lambda x: str(x[0]))):
        g = _merge(('fz_throne_m', i, col), pl)
        out.append(_mi(g, M, col, emit=0.08, **dict(kw)))
    out.append(sprite(_pt(M, (0, 4.5, -1.2)), 9.0, (170, 235, 255), 0.25))
    return out


def throne_seat(pos=THRONE_POS, rot=(THRONE_YAW, 0, 0)):
    p = _pt(mat_trs(pos, rot), THRONE_SEAT_LOCAL)
    return p, float(rot[0])


def frozen_city_items(t=0.0, snow_n=220, throne=True):
    out = list(_city_static())
    if throne:
        out += ice_throne_items()
    if snow_n:
        out += snow(t, (0.0, 0.0, 0.0), 26.0, 22.0, snow_n)
    return out


_seat, _syaw = throne_seat()
ICEAGE = {'throne': THRONE_POS, 'throne_yaw': THRONE_YAW, 'seat': _seat, 'seat_y': _seat[1],
          'face': (_seat[0], _seat[1] + 0.02 + 4.64 - 2.36, _seat[2]),
          'mammoths': MAMMOTH_PATHS, 'hydrant': HYDRANT, 'cars': [(p, y) for p, y, _c in CARS]}

_PF = np.array(PACIFIC['face'])
_E = FE_C
_F = np.array(ICEAGE['face'])
CAMS = {
    'heli_wide': {'pos': tuple(_PF + np.array([-9.0, 6.0, 44.0])), 'target': tuple(_PF + np.array([-2.5, -1.9, 0.0])),
                  'fov': 44},
    'heli_crew': {'pos': tuple(_PF + np.array([-2.6, 0.9, 9.0])), 'target': tuple(_PF + np.array([-1.0, -1.3, 0.0])),
                  'fov': 46},
    'earth': {'pos': tuple(_E + np.array([0.0, -8.0, 160.0])), 'target': tuple(_E + np.array([0.0, -16.0, 0.0])),
              'fov': 42},
    'street_wide': {'pos': (34.0, 12.0, 1.2), 'target': (-12.0, -1.2, 0.0), 'fov': 46},
    'throne_medium': {'pos': tuple(_F + np.array([6.4, -0.2, 4.6])), 'target': tuple(_F + np.array([0.0, -1.3, 0.3])),
                      'fov': 40},
}


def iceage_look(center=None, radius=30, strength=0.25):
    return {'sky': {'top': (126, 150, 190), 'horizon': (206, 216, 232), 'bottom': (190, 204, 224)},
            'light': {'dir': (-0.35, -1.0, -0.45), 'ambient': 0.72, 'key': 0.4, 'color': (236, 244, 255),
                      'ambient_color': (226, 232, 252)},
            'post': {'bloom': 0.25, 'vignette': 0.24, 'grade': (240, 246, 255), 'saturation': 1.0},
            'fog': {'color': (206, 216, 232), 'start': 25.0, 'end': 170.0, 'max': 0.75},
            'shadows': {'strength': strength, 'radius': radius,
                        'center': tuple(center if center is not None else ICEAGE['throne'])}}


def earth_look():
    return SP.space_look()


if __name__ == '__main__':
    import time
    for name, fn in (('pacific', lambda: pacific_items(0.3)), ('earth0', lambda: earth_freeze(0, 0.0)),
                     ('earth.5', lambda: earth_freeze(0, 0.5)), ('earth1', lambda: earth_freeze(0, 1.0)),
                     ('city', lambda: frozen_city_items(0.3))):
        t0 = time.time()
        it = fn()
        print(name, len(it), f'{time.time() - t0:.2f}s')
    print(PACIFIC)
    print(ICEAGE)
