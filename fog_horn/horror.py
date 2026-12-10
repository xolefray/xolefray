"""horror.py - The Fog Horn: mimic / body-horror pose helpers and items (CAST agent). Pure functions of their
arguments, deterministic (no hash(), no global RNG; per-object RNGs are seeded from constants).

    import avatar as A, horror as HR
    pose = HR.mimic_pose({'pos': p, 'yaw': 180}, t, phase=0.3)            # tilted, barefoot, white blink
    # soaking-wet comes from the mimic STYLES ('soak' style key); for Caleb in S11 add soak=1 to the pose.
    items = A.avatar_items('tessa', pose) + HR.drips_items('tessa', pose, t)

POSE HELPERS (all return a NEW pose dict; keys already in `base` survive unless the helper must own them)
    mimic_pose(base, t, phase=0.0, tilt=45)   stiff slow barefoot walk (0.5 strides/s), head rolled `tilt`, arms
                                             hanging dead, soaked, white blink every ~4 s. Advance pos MIMIC_SPEED
                                             units/s along yaw (or keep pos fixed for standing: pass t constant).
    tessa_transform(base, k)                 k 0..1: 0 tilted girl (tilt_smile) .. 0.10-0.15 head SNAPS upright,
                                             face -> 'void' .. 0.2-0.8 neck stretches 0 -> TESSA_NECK (9) .. 0.8-1
                                             jaw drops 0 -> 1. Head tips down to stare at the camera as it rises.
    jitter_run(base, t, speed=1.0)           sped-up twitchy charge: limb_stretch 1.3, 3.2 Hz cycle, arms reaching
                                             forward, frame-stepped jitter (12 fps) on head/roll, auto-grounded. Advance
                                             JITTER_SPEED * speed units/s.
    run_pose(base, t, speed=1.0)             classic stiff R6 sprint (1.9 Hz): legs +-50, arms +-62 opposite, lean
                                             10, auto-grounded (lowest foot on pos y). Advance RUN_SPEED * speed units/s.
    hug_waist(small_pose, big_pose, small_style='toby', big_style='eli', lean=0.0) -> small pose
                                             places the small one in front of big, facing him, arms around his
                                             waist, face tipped up toward him. lean 1 = leaning back at arm's
                                             length (films the upturned face). Big arms e.g. (40, -18).
    hold_back(adult_base, child_pose, adult_style='mom', child_style='toby') -> adult pose
                                             adult stands behind the child (same yaw), leaning back, BOTH fists on
                                             the child's chest. Child recipe: STRAIN_POSE keys (lean + reaching
                                             arms) + face 'cry_open'.
    aim_rifle(base, down=35)                 one-armed (right) aim `down` degrees below horizontal, head tipped
                                             along the barrel, lean over the rail, face flat_serious. prop_r = the
                                             props_fog 'rifle' when props_fog.py exists (else None: add
                                             {'name': 'rifle', 'module': 'props_fog', 'rot': RIFLE_ROT} yourself).
    point_up(base, side='r')                 rigid warning arm straight up (fwd 176), other arm hanging, chin up,
                                             face flat_serious (unless base sets a face).
ITEM HELPERS
    pale_hand_items(start, end, k, t=0.0)    elongated pale-grey blocky arm shooting from start (inside the fog)
                                             toward end (an ankle); k 0..1 extension (ease it yourself or not: the
                                             helper eases); fingers splay open and CLAMP around end at k >= 0.9.
    drips_items(style, pose, t)              falling water drips off a wet avatar (sleeves, hem, chin, hair ends),
                                             each on its own loop; pure function of t.
"""
import math

import numpy as np

import avatar as A
from engine import mat_trs, rot_x, rot_y, rot_z, trans

MIMIC_SPEED = 0.9        # units/s for mimic_pose's walk
RUN_SPEED = 10.0         # units/s for run_pose at speed=1
JITTER_SPEED = 12.0      # units/s for jitter_run at speed=1
TESSA_NECK = 9.0
PALE = (206, 212, 214)
PALE_DK = (168, 176, 182)
NAIL = (120, 128, 136)
RIFLE_ROT = (0, 0, 180)  # props_fog rifle (barrel +Y): barrel out along the aimed arm, sight up
STRAIN_POSE = {'bend': 16, 'arm_l': (84, 14), 'arm_r': (96, 8), 'head_pitch': -14, 'leg_l': (-14, 4),
               'leg_r': (18, 4)}


def _with(base, **kw):
    p = dict(base or {})
    p.update(kw)
    return p


def _keep(base, **kw):
    p = dict(kw)
    p.update(base or {})
    return p


def _noise(i, k=0):
    """Deterministic 0..1 noise for integer i (classic shader hash, NOT python hash())."""
    v = math.sin(i * 12.9898 + k * 78.233) * 43758.5453
    return v - math.floor(v)


def _smooth(a, b, x):
    if b == a:
        return 1.0 if x >= b else 0.0
    u = max(0.0, min(1.0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


# ----------------------------------------------------------------- mimics
def mimic_pose(base, t, phase=0.0, tilt=45):
    """Stiff slow barefoot walk: legs +-17 rigid, arms hanging dead with a tiny lag sway, head rolled `tilt`
    (+ a slow 3 deg drift), slight body roll per step, soaked, white blink every ~4 s."""
    a = 2 * math.pi * (0.5 * t + phase)
    s = math.sin(a)
    b = dict(base or {})
    blink_ph = (t + phase * 3.1) % 4.1
    blink = max(0.0, 1.0 - abs(blink_ph - 0.12) / 0.12) if blink_ph < 0.24 else 0.0
    p = _with(b, leg_l=(17 * s, 2), leg_r=(-17 * s, 2),
              arm_l=(3 + 3 * math.sin(a - 0.8), 3), arm_r=(3 - 3 * math.sin(a - 0.8), 3),
              roll=float(b.get('roll', 0.0)) + 2.5 * s, bend=2.0,
              head_roll=float(tilt) + 3.0 * math.sin(0.37 * t + phase * 5.0),
              head_pitch=float(b.get('head_pitch', 4.0)),
              lift=float(b.get('lift', 0.0)) + 0.04 * abs(s),
              barefoot=True, wet=b.get('wet', False), blink_white=True,
              blink=b.get('blink', blink))
    return p


def tessa_transform(base, k):
    """Tessa's transformation, k 0..1 (see module doc). Feet stay planted; arms drop and stretch slightly."""
    k = max(0.0, min(1.0, float(k)))
    b = dict(base or {})
    snap = _smooth(0.08, 0.15, k) ** 2                       # accelerating snap upright
    neck = TESSA_NECK * _smooth(0.2, 0.8, k)
    jaw = _smooth(0.8, 1.0, k)
    face = 'tilt_smile' if k < 0.12 else 'void'
    return _with(b, head_roll=45.0 * (1 - snap), neck=neck, jaw=jaw, face=b.get('face_override', face),
                 head_pitch=4.0 + 22.0 * _smooth(0.3, 0.8, k), limb_stretch=1.0 + 0.12 * _smooth(0.4, 1.0, k),
                 arm_l=(4, 6 + 6 * jaw), arm_r=(4, 6 + 6 * jaw), bend=-4 * _smooth(0.2, 0.8, k),
                 barefoot=True, blink_white=True)


def jitter_run(base, t, speed=1.0):
    """Sped-up twitchy charge with stretched limbs: big rigid leg swings, arms thrust forward and clawing,
    frame-stepped jitter (12 fps) on head roll/yaw and body roll, the head kept tilted."""
    a = 2 * math.pi * 3.2 * speed * t
    s = math.sin(a)
    f = int(math.floor(t * 12.0))
    n1, n2, n3 = _noise(f, 1) - 0.5, _noise(f, 2) - 0.5, _noise(f, 3) - 0.5
    b = dict(base or {})
    return _with(b, leg_l=(58 * s, 6), leg_r=(-58 * s, 6),
                 arm_l=(98 + 40 * math.sin(a + 2.4) + 30 * n1, 14), arm_r=(98 + 40 * math.sin(a + 0.7) - 30 * n2, 14),
                 bend=22 + 8 * n3, roll=float(b.get('roll', 0.0)) + 14 * n1,
                 head_roll=float(b.get('head_roll', 30.0)) + 30 * n2, head_yaw=20 * n3, head_pitch=-10 + 16 * n1,
                 limb_stretch=max(1.3, float(b.get('limb_stretch', 1.3))), barefoot=True,
                 ground=True)


def run_pose(base, t, speed=1.0):
    """Classic stiff R6 sprint loop: legs +-50, arms +-62 opposite (slightly out), lean 10, bounce."""
    a = 2 * math.pi * 1.9 * speed * t
    s = math.sin(a)
    b = dict(base or {})
    return _with(b, leg_l=(50 * s, 0), leg_r=(-50 * s, 0), arm_l=(-62 * s, 8), arm_r=(62 * s, 8),
                 bend=10, ground=True)


# ----------------------------------------------------------------- two-person staging
def _local_in(style, pose, world_pt):
    """World point -> unscaled upper-body coordinates of (style, pose) (frame used by avatar._arm_aim)."""
    st, p = A._resolve(style, pose)
    M = A._root(p) @ A._upper(p)
    v = np.linalg.inv(M) @ np.array([world_pt[0], world_pt[1], world_pt[2], 1.0])
    return v[:3]


def hug_waist(small_pose, big_pose, small_style='toby', big_style='eli', lean=0.0):
    """Small one in front of big, facing him, arms around his waist, face tipped up at him.
    lean 0 = pressed against him; 1 = leaning back at arm's length so the upturned face can be filmed
    (S15 close-up: lean ~1, head_pitch -40..-60, camera over big's shoulder)."""
    bp = dict(big_pose or {})
    yaw = float(bp.get('yaw', 0.0))
    _sb, pb = A._resolve(big_style, bp)
    _ss, ps = A._resolve(small_style, small_pose or {})
    bs, ss = pb['_s'], ps['_s']
    fwd = np.array([math.sin(math.radians(yaw)), 0.0, math.cos(math.radians(yaw))])
    bx = np.array(bp.get('pos', (0.0, 0.0, 0.0)), float)
    lean = max(0.0, min(1.0, float(lean)))
    d = 0.5 * bs + 0.5 * ss + 0.06 * bs + 0.36 * ss + 0.55 * lean * ss   # torso half-depths + gap
    pos = bx + fwd * d
    q = _with(small_pose, pos=tuple(float(v) for v in pos), yaw=yaw + 180.0, bend=6.0 - 18.0 * lean,
              head_pitch=float((small_pose or {}).get('head_pitch', -26.0)))
    # fists meet behind big's waist: aim at points beside his hips, a little behind his back (big's frame;
    # small faces big, so small's 'l' side is big's +X side)
    Ub = A._root(pb) @ A._upper(pb)
    for side, sx in (('l', 1.0), ('r', -1.0)):
        tgt_world = A._pt(Ub, sx * 0.9, 2.6, -0.2)
        loc = _local_in(small_style, q, tgt_world)
        q['arm_' + side] = A._arm_aim(side, loc)
    return q


def hold_back(adult_base, child_pose, adult_style='mom', child_style='toby'):
    """Adult behind a straining child (same yaw), leaning back, both fists clamped on the child's chest."""
    cp = dict(child_pose or {})
    yaw = float(cp.get('yaw', 0.0))
    _sc, pc = A._resolve(child_style, cp)
    _sa, pa0 = A._resolve(adult_style, adult_base or {})
    cs, as_ = pc['_s'], pa0['_s']
    fwd = np.array([math.sin(math.radians(yaw)), 0.0, math.cos(math.radians(yaw))])
    cx = np.array(cp.get('pos', (0.0, 0.0, 0.0)), float)
    pos = cx - fwd * (0.5 * cs + 0.5 * as_ + 0.45 * as_)
    q = _with(adult_base, pos=tuple(float(v) for v in pos), yaw=yaw, bend=8.0, pitch=-6.0,
              head_pitch=float((adult_base or {}).get('head_pitch', 14.0)))
    q = _keep(q, face='panic_furrow')
    st, p = A._resolve(child_style, cp)
    U = A._root(p) @ A._upper(p)
    for side, sx in (('l', -0.55), ('r', 0.55)):
        chest = A._pt(U, sx, 3.15, 0.55)                    # child's chest front
        loc = _local_in(adult_style, q, chest)
        q['arm_' + side] = A._arm_aim(side, loc)
    return q


# ----------------------------------------------------------------- Vance + Marcus
def _rifle_prop():
    try:
        import importlib.util
        if importlib.util.find_spec('props_fog') is None:
            return None
    except Exception:
        return None
    return {'name': 'rifle', 'module': 'props_fog', 'rot': RIFLE_ROT}


def aim_rifle(base, down=35):
    """One-armed rifle aim (right arm) pointing `down` degrees below horizontal (35 = from the tower rail
    down at the plaza), leaning over, head tipped along the barrel. prop_r = props_fog rifle if available."""
    b = dict(base or {})
    q = _with(b, arm_r=(90.0 - float(down), -4.0), bend=10.0, head_pitch=0.6 * float(down), head_yaw=8.0,
              arm_l=(0.0, 0.0))
    if 'prop_r' not in b:
        q['prop_r'] = _rifle_prop()
    return _keep(q, face='flat_serious')


def point_up(base, side='r'):
    """Rigid raised warning arm straight up, the other hanging, chin up a touch."""
    o = 'l' if side == 'r' else 'r'
    q = _with(base, head_pitch=-6.0, bend=-2.0, **{'arm_' + side: (176.0, 4.0), 'arm_' + o: (2.0, 3.0)})
    return _keep(q, face='flat_serious')


# ----------------------------------------------------------------- items
def _box(m, size, col, **kw):
    it = {'kind': 'box', 'size': tuple(size), 'color': tuple(col), 'bevel': True, 'm': m}
    it.update(kw)
    return it


def _seg(a, b, w, col):
    M, L = A._seg_m(a, b)
    return _box(M, (w, max(L, 0.01), w * 0.9), col)


def pale_hand_items(start, end, k, t=0.0, radius=0.55):
    """Elongated pale-grey blocky arm + hand shooting from start toward end. k 0..1 (eased internally): the
    hand reaches end at k=1; fingers open while flying; from k 0.85 the hand turns across the limb, the palm
    lands on top of it (radius = limb half-thickness above end) and the long fingers wrap down around it.
    For a lying figure aim end at the shin just above the shoe: A._pt(A.foot_matrix(st, pose, 'r'), 0, 1.1, 0)."""
    k = max(0.0, min(1.0, float(k)))
    e = 1 - (1 - k) ** 3                                    # fast shot, slows into the grab
    S = np.array(start, float)
    E = np.array(end, float)
    D = E - S
    L = float(np.linalg.norm(D)) + 1e-9
    d = D / L
    side = np.cross(d, [0.0, 1.0, 0.0])
    if np.linalg.norm(side) < 1e-6:
        side = np.array([1.0, 0, 0])
    side /= np.linalg.norm(side)
    up = np.cross(side, d)
    clamp = _smooth(0.85, 1.0, k)
    # the palm lands ON TOP of the ankle (end = leg centre) and the fingers curl down over the far side
    wrist = S + D * e - d * (0.75 - 0.5 * clamp) + up * ((radius + 0.12) * clamp)
    out = []
    n = 6                                                   # jointed segments with a slow snake wobble
    pts = []
    for i in range(n + 1):
        u = i / n
        w = math.sin(u * math.pi) * (0.35 + 0.25 * math.sin(2.1 * t + u * 4.0)) * (1 - 0.6 * clamp)
        pts.append(S + (wrist - S) * u + up * w * 0.6 + side * w * 0.3 * math.sin(1.3 * t + 1.0))
    for i in range(n):
        out.append(_seg(pts[i], pts[i + 1], 0.5 - 0.03 * i, PALE if i % 2 else PALE_DK))
        out.append({'kind': 'sphere', 'radius': 0.26, 'color': PALE_DK, 'm': trans(*pts[i + 1])})
    # hand frame: Y = reach dir, X = side, Z = up
    H = np.eye(4)
    H[:3, 0], H[:3, 1], H[:3, 2], H[:3, 3] = side, d, up, wrist
    H = H @ trans(0, 0.25 * clamp, 0) @ rot_z(85 * clamp) @ trans(0, -0.3 * clamp, 0)   # turn across the limb
    out.append(_box(H @ trans(0, 0.3, 0), (0.78, 0.62, 0.22), PALE))         # palm
    for j, x in enumerate((-0.3, -0.1, 0.1, 0.3)):
        spread = (1 - clamp) * (x * 50)
        f1 = H @ trans(x, 0.58, 0.0) @ rot_z(-spread) @ rot_x(-35 * clamp)   # long fingers, curling down
        l1 = 0.62 + 0.1 * (j in (1, 2))
        out.append(_box(f1 @ trans(0, l1 / 2, 0), (0.1, l1, 0.1), PALE))
        f2 = f1 @ trans(0, l1, 0) @ rot_x(-75 * clamp)
        out.append(_box(f2 @ trans(0, 0.32, 0), (0.09, 0.64, 0.09), PALE))
        f3 = f2 @ trans(0, 0.64, 0) @ rot_x(-50 * clamp)
        out.append(_box(f3 @ trans(0, 0.2, 0), (0.08, 0.4, 0.08), PALE))
        out.append(_box(f3 @ trans(0, 0.42, 0), (0.09, 0.07, 0.09), NAIL))
    th = H @ trans(-0.42, 0.18, 0) @ rot_z(50 - 40 * clamp) @ rot_x(-70 * clamp)   # thumb hooks under the near side
    out.append(_box(th @ trans(0, 0.36, 0), (0.11, 0.72, 0.11), PALE))
    return out


def drips_items(style, pose, t):
    """Small falling drips off a wet avatar: from the fingertips, the coat hem, the chin and hair ends.
    Each drip falls on its own loop (period 0.7-1.3 s, seeded from constants); pure function of t."""
    st, p = A._resolve(style, pose or {})
    U = A._root(p) @ A._upper(p)
    hm = U @ A._head_local(p)
    s = p['_s']
    srcs = []
    for side in ('l', 'r'):
        if side == 'l' and p.get('no_arm_l'):
            continue
        H = A._arm_base(p, side)
        srcs += [A._pt(H, x, -A._limb_len(p) - 0.08, 0.1) for x in (-0.22, 0.2)]
    srcs += [A._pt(U, x, 1.88, 0.42) for x in (-0.7, 0.1, 0.62)]
    srcs += [A._pt(hm, 0.05, -0.7, 0.42), A._pt(hm, -0.55, -0.74, 0.1), A._pt(hm, 0.55, -0.74, 0.1)]
    rng = np.random.RandomState(4711)                      # one RNG, constant seed
    floor_y = float(p['pos'][1])
    out = []
    for i, src in enumerate(srcs):
        per = 0.7 + 0.6 * rng.rand()
        off = rng.rand() * per
        u = ((t + off) % per) / per
        fall = u * per
        y = src[1] - 0.5 * 26.0 * fall * fall
        if y < floor_y:
            continue
        L = 0.08 + 0.18 * min(1.0, fall * 3)
        out.append({'kind': 'box', 'size': (0.06 * s, L * s, 0.06 * s), 'color': (176, 206, 228), 'bevel': False,
                    'pos': (src[0], y, src[2]), 'rot': (0, 0, 0), 'emit': 0.3, 'cast': False, 'alpha': 0.85})
    return out
