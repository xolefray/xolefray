"""creatures.py - Kevin the 40-pound rock-eating turtle, angry sky seagulls, Kevin's pavement dent.

CONTRACT (names are fixed)
    turtle_items(pose) -> [items]
    turtle_mouth(pose) -> (x,y,z)   world point at the front-centre of the mouth seam (between the jaws)
    turtle_head(pose)  -> (x,y,z)   world head centre
    turtle_top(pose)   -> (x,y,z)   world top-centre of the shell (Kevin perch / crown-cam target)
    turtle_in_pack(M, **pose) -> [items]   head + neck + front rim of shell poking out of a backpack opening
    turtle_in_pack_mouth(M, **pose) -> (x,y,z)   (extra) mouth front of the in-pack Kevin (crumbs, gravel)
    turtle_in_pack_head(M, **pose)  -> (x,y,z)   (extra) head centre of the in-pack Kevin (camera targets)
    dent_items(pos, depth=0.25, radius=1.6, cracks=6, seed=0, extra=0) -> [items]
    seagull_items(pose) -> [items]

KEVIN POSE KEYS (all optional)
    pos (x,y,z)  point on the ground under the belly centre      yaw / pitch / roll (deg, engine order)
    scale=1.0    head=1.0 (0 tucked .. 1 out)    head_yaw, head_pitch (deg; +pitch = nose down)
    jaw=0.0 (0..1, lower jaw hinges down ~38 deg)   chew=None (phase in cycles; 1 cycle = 1 chew, ~1.2 s)
    walk=None (phase in cycles; diagonal-pair plod, one cycle = two steps)    blink=0.0 (0 open .. 1 shut)
    crown=False    rock=None|'rock'|'gravel'|'nugget'|'strap'  (held in the mouth)
    squash=1.0 (y scale, volume kept)   sink=0.0 (lowers him into the ground, for the dent)

KEVIN LOCAL FRAME: +Z = his forward (head), +Y up, origin = ground point under the belly centre.
    Shell 2.0 wide (x) x 2.4 long (z), top at y 1.62. Head ~0.86 x 0.72 x 0.80, centre (0, 0.92, 1.65) at head=1.
    Overall nose-to-tail ~3.3. Feet reach x +-1.15.
SEAGULL: body 0.7 x 0.62 x 1.4, pos = body centre, wingspan ~3.2, +Z = beak direction.
"""
import math
import random

import numpy as np

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m

# ----------------------------------------------------------------- palette (0-255)
SKIN = (112, 204, 64)          # leaf green
SKIN_DK = (84, 168, 48)        # lids, toe pads
SKIN_LT = (150, 222, 96)
SHELL_SEAM = (86, 52, 30)      # dark seams / shell body
PLATE = (150, 96, 50)          # plate
PLATE_C = (204, 150, 86)       # lighter plate centre
BELLY = (246, 232, 178)        # cream rim / plastron
NAIL = (250, 244, 214)
EYE = (16, 16, 20)
WHITE = (255, 255, 255)
MOUTH_IN = (110, 34, 44)
TONGUE = (226, 100, 110)
ROCK = (138, 140, 146)
ROCK_DK = (104, 106, 114)
ROCK_LT = (170, 172, 178)
GOLD = (255, 198, 40)
GOLD_DK = (214, 150, 20)
GOLD_LT = (255, 232, 120)
GEM = (230, 40, 60)

ZS = 1.2                       # shell z stretch (circular shell space -> 2.0 x 2.4)
NECK_PIVOT = (0.0, 0.92, 0.9)
HEAD_OUT = (0.0, 0.2, 0.8)   # head centre offset from the neck pivot at head=1
HEAD_IN = (0.0, -0.04, 0.0)  # ... at head=0 (face flush with the shell front)
HW, HUP, HD = 0.94, 0.54, 0.84  # upper head block
JW, JH, JD = 0.88, 0.22, 0.78   # lower jaw block
SEAM_Y = -0.14                 # mouth seam height in head space
HINGE = (0.0, SEAM_Y, -0.36)
JAW_MAX = 38.0


# ----------------------------------------------------------------- tiny helpers
def _box(m, size, col, bevel=True, **kw):
    it = {'kind': 'box', 'size': tuple(float(s) for s in size), 'color': col, 'bevel': bevel, 'm': m}
    it.update(kw)
    return it


def _cyl(m, r, h, col, seg=16, **kw):
    it = {'kind': 'cyl', 'radius': float(r), 'height': float(h), 'segments': int(seg), 'color': col, 'm': m}
    it.update(kw)
    return it


def _rcyl(m, r, h, rr, col, seg=20, **kw):
    it = {'kind': 'rcyl', 'radius': float(r), 'height': float(h), 'round': float(rr), 'segments': int(seg),
          'color': col, 'm': m}
    it.update(kw)
    return it


def _sph(m, r, col, **kw):
    it = {'kind': 'sphere', 'radius': float(r), 'color': col, 'm': m}
    it.update(kw)
    return it


def _pt(M, p=(0, 0, 0)):
    v = M @ np.array([p[0], p[1], p[2], 1.0])
    return float(v[0]), float(v[1]), float(v[2])


def _lerp(a, b, k):
    return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))


def _smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


# ----------------------------------------------------------------- pose
_DEFAULT = {'pos': (0.0, 0.0, 0.0), 'yaw': 0.0, 'pitch': 0.0, 'roll': 0.0, 'scale': 1.0,
            'head': 1.0, 'head_yaw': 0.0, 'head_pitch': 0.0, 'jaw': 0.0, 'chew': None, 'walk': None,
            'blink': 0.0, 'crown': False, 'rock': None, 'squash': 1.0, 'sink': 0.0}


def _norm(pose):
    p = dict(_DEFAULT)
    p.update(pose or {})
    return p


def _walk_state(p):
    """-> (leg swing angles fl, fr, bl, br in deg, leg lifts, body bob, body roll)."""
    w = p['walk']
    if w is None:
        return (0, 0, 0, 0), (0, 0, 0, 0), 0.0, 0.0
    ph = 2 * math.pi * float(w)
    s = math.sin(ph)
    a = 18.0 * s                       # pair A (FL + BR) swings forward when s > 0
    la = 0.14 * max(0.0, s) ** 1.5     # the swinging pair lifts
    lb = 0.14 * max(0.0, -s) ** 1.5
    swing = (a, -a, -a, a)             # fl, fr, bl, br  (B pair is opposite)
    lift = (la, lb, lb, la)
    bob = 0.03 * abs(math.sin(ph))     # tiny heave
    roll = 2.2 * s                     # leans away from the lifted front leg
    return swing, lift, bob, roll


def _chew_state(p):
    """-> (jaw 0..1, jaw side shift, cheek puff 0..1, head nod deg)."""
    jaw = float(p['jaw'])
    c = p['chew']
    if c is None:
        return jaw, 0.0, 0.0, 0.0
    ph = 2 * math.pi * float(c)
    o = 0.5 - 0.5 * math.cos(ph)       # 0 closed .. 1 open .. 0
    j = max(jaw, 0.06 + 0.30 * o)
    side = 0.035 * math.sin(ph)        # slow cow-like grind
    puff = 1.0 - o                     # cheeks bulge as the jaw closes
    nod = 2.5 * math.sin(ph - 0.6)
    return j, side, puff, nod


def _root(p):
    px, py, pz = p['pos']
    s = float(p['scale'])
    sq = max(0.3, float(p['squash']))
    sw = 1.0 / math.sqrt(sq)
    _, _, bob, roll = _walk_state(p)
    return (mat_trs((px, py - float(p['sink']) * s + bob * s, pz), (p['yaw'], p['pitch'], p['roll'] + roll))
            @ scale_m(s * sw, s * sq, s * sw))


def _head_frame(p, R):
    """World matrix of the head centre (upper head box centre is +0.1 y above it... see _head_items)."""
    e = _smooth(float(p['head']))
    _, _, _, nod = _chew_state(p)
    off = _lerp(HEAD_IN, HEAD_OUT, e)
    N = R @ trans(*NECK_PIVOT) @ rot_y(float(p['head_yaw']) * e) @ rot_x(float(p['head_pitch']) * e + nod)
    return N, N @ trans(*off), off


# ----------------------------------------------------------------- shell
def _tile_frame(r, y, a_deg, phi_deg, spin=0.0):
    """Matrix in circular shell space: origin at (r cos phi, y, r sin phi), local Y along the surface normal
    (normal tilted a_deg above horizontal), then spun about that normal."""
    phi = math.radians(phi_deg)
    return (trans(r * math.cos(phi), y, r * math.sin(phi)) @ rot_y(-phi_deg) @ rot_z(-(90.0 - a_deg))
            @ rot_y(spin))


# Shell profile (circular space, revolve about Y): rcyl R=1.0 H=1.32 round=0.56 centred y=0.96
SHELL_R, SHELL_H, SHELL_RR, SHELL_Y = 1.0, 1.32, 0.56, 0.96
_TOP_Y = SHELL_Y + SHELL_H / 2           # 1.62
_ARC_C = (SHELL_R - SHELL_RR, SHELL_Y + SHELL_H / 2 - SHELL_RR)   # (0.44, 1.06)


def _arc_point(a_deg):
    a = math.radians(a_deg)
    return _ARC_C[0] + SHELL_RR * math.cos(a), _ARC_C[1] + SHELL_RR * math.sin(a)


def _hex_plate(F, r, h=0.09, sink=0.0):
    """A plate tile: rounded hex 'pillow' + lighter centre hex, F = tile frame (Y = outward normal).
    The slab is thick and sunk by `sink` so its rounded edges dive into curved surfaces (no lifted edges)."""
    hh = 0.12 + h + sink
    rr = min(0.11, r * 0.35)
    return [_rcyl(F @ trans(0, h - hh / 2, 0), r, hh, rr, PLATE, seg=6),
            _rcyl(F @ trans(0, h - 0.025, 0), r * 0.58, 0.08, 0.035, PLATE_C, seg=6)]


_SHELL_LOCAL = None


def _shell_local():
    """Shell items in turtle space (matrices relative to the root). Cached (static geometry)."""
    global _SHELL_LOCAL
    if _SHELL_LOCAL is not None:
        return _SHELL_LOCAL
    S = scale_m(1.0, 1.0, ZS)
    out = []
    # body of the shell (dark seam colour shows between plates)
    out.append(('rcyl', S @ trans(0, SHELL_Y, 0), dict(r=SHELL_R, h=SHELL_H, rr=SHELL_RR, col=SHELL_SEAM, seg=24)))
    # cream belly rim + plastron
    out.append(('rcyl', S @ trans(0, 0.5, 0), dict(r=1.07, h=0.30, rr=0.13, col=BELLY, seg=24)))
    out.append(('rcyl', S @ trans(0, 0.34, 0), dict(r=0.86, h=0.16, rr=0.07, col=BELLY, seg=20)))
    # central plate on the flat top
    out.append(('hex', S @ trans(0, _TOP_Y - 0.02, 0), dict(r=0.42)))
    # ring of six around it on the shoulder of the dome
    a = 50.0
    rr, yy = _arc_point(a)
    for k in range(6):
        out.append(('hex', S @ _tile_frame(rr, yy, a, 30 + 60 * k, spin=30.0) @ scale_m(0.86, 1, 1),
                    dict(r=0.37, sink=0.14)))
    # marginal scutes: rounded rectangles around the widest band
    a2 = 4.0
    rr2, yy2 = _arc_point(a2)
    n = 14
    for k in range(n):
        phi = 360.0 * k / n + 180.0 / n
        if abs(phi - 90.0) < 20:          # neck notch: no marginal plate over the neck
            continue
        F = S @ _tile_frame(rr2, yy2 - 0.05, a2, phi)
        out.append(('box', F @ trans(0, -0.02, 0), dict(size=(0.3, 0.16, 0.36), col=PLATE)))
        out.append(('box', F @ trans(0.02, 0.06, 0), dict(size=(0.16, 0.05, 0.2), col=PLATE_C)))
    _SHELL_LOCAL = out
    return out


def _shell_items(R):
    items = []
    for kind, M, d in _shell_local():
        W = R @ M
        if kind == 'rcyl':
            items.append(_rcyl(W, d['r'], d['h'], d['rr'], d['col'], seg=d['seg']))
        elif kind == 'hex':
            items.extend(_hex_plate(W, d['r'], sink=d.get('sink', 0.0)))
        elif kind == 'box':
            items.append(_box(W, d['size'], d['col']))
    return items


# ----------------------------------------------------------------- legs, tail
LEGS = {'fl': (0.82, 0.70), 'fr': (-0.82, 0.70), 'bl': (0.82, -0.72), 'br': (-0.82, -0.72)}


def _leg_items(R, p):
    swing, lift, _, _ = _walk_state(p)
    items = []
    for i, key in enumerate(('fl', 'fr', 'bl', 'br')):
        x, z = LEGS[key]
        sx = 1.0 if x > 0 else -1.0
        front = z > 0
        L = (R @ trans(x, 0.52 + lift[i], z) @ rot_y(sx * (-14 if front else 14)) @ rot_x(swing[i]))
        items.append(_box(L @ trans(sx * 0.06, -0.26, 0.04), (0.5, 0.52, 0.58), SKIN))
        # foot pad + three toenails
        items.append(_box(L @ trans(sx * 0.06, -0.46, 0.08), (0.56, 0.14, 0.66), SKIN_DK))
        for t in (-0.16, 0.0, 0.16):
            items.append(_box(L @ trans(sx * 0.06 + t, -0.45, 0.41), (0.1, 0.1, 0.06), NAIL, bevel=False))
    # tiny tail
    items.append(_box(R @ trans(0, 0.5, -1.22) @ rot_x(-18) @ trans(0, 0, -0.14), (0.22, 0.18, 0.34), SKIN))
    items.append(_box(R @ trans(0, 0.5, -1.22) @ rot_x(-28) @ trans(0, -0.02, -0.34), (0.12, 0.12, 0.2), SKIN))
    return items


# ----------------------------------------------------------------- head
def _eye_items(Hm, x, y, z, blink):
    """Dot eye on the face plane at local (x, y, z) facing +Z."""
    items = []
    E = Hm @ trans(x, y, z + 0.01) @ rot_x(90)        # cyl axis -> +Z; stands 0.035 proud of the face
    items.append(_cyl(E, 0.088, 0.05, EYE, seg=16))
    items.append(_cyl(Hm @ trans(x + 0.032, y + 0.036, z + 0.036) @ rot_x(90), 0.025, 0.01, WHITE, seg=8,
                      unlit=True))
    if blink > 0.02:
        b = min(1.0, float(blink))
        hh = 0.20 * b
        items.append(_box(Hm @ trans(x, y + 0.10 - hh / 2, z + 0.05), (0.23, hh, 0.04), SKIN_DK, bevel=False))
        if b > 0.85:
            items.append(_box(Hm @ trans(x, y + 0.10 - hh + 0.012, z + 0.075), (0.2, 0.025, 0.02), EYE,
                              bevel=False))
    return items


def _rock_items(Mm, kind, seed=0):
    """Held object centred on the mouth front Mm (local: +Z out of the mouth, X across)."""
    if not kind:
        return []
    items = []
    if kind == 'rock':
        items.append(_box(Mm @ trans(0, 0, 0.06) @ mat_trs((0, 0, 0), (25, 15, 20)), (0.3, 0.24, 0.26), ROCK))
        items.append(_box(Mm @ trans(0.07, 0.05, 0.1) @ mat_trs((0, 0, 0), (40, -20, 10)), (0.16, 0.14, 0.16),
                          ROCK_LT))
        items.append(_box(Mm @ trans(-0.08, -0.04, 0.12) @ mat_trs((0, 0, 0), (10, 30, -15)), (0.14, 0.12, 0.14),
                          ROCK_DK))
    elif kind == 'gravel':
        rnd = random.Random(7 + seed)
        for i in range(6):
            x = (i - 2.5) * 0.08 + rnd.uniform(-0.02, 0.02)
            items.append(_box(Mm @ trans(x, rnd.uniform(-0.04, 0.04), 0.05 + rnd.uniform(0, 0.06))
                              @ mat_trs((0, 0, 0), (rnd.uniform(0, 90), rnd.uniform(0, 90), 0)),
                              (0.1, 0.09, 0.1), (ROCK, ROCK_DK, ROCK_LT)[i % 3], bevel=False))
    elif kind == 'nugget':
        items.append(_box(Mm @ trans(0, 0, 0.06) @ mat_trs((0, 0, 0), (20, 30, 15)), (0.28, 0.22, 0.24), GOLD))
        items.append(_box(Mm @ trans(0.06, 0.06, 0.1) @ mat_trs((0, 0, 0), (35, -10, 25)), (0.14, 0.12, 0.14),
                          GOLD_LT, emit=0.3))
        items.append(_box(Mm @ trans(-0.07, -0.05, 0.08) @ mat_trs((0, 0, 0), (5, 40, -10)), (0.12, 0.1, 0.12),
                          GOLD_DK))
    elif kind == 'strap':
        # thick gold strap running left-right through the bite, with a darker stitched centre line
        items.append(_box(Mm @ trans(0, 0, -0.02), (1.3, 0.24, 0.09), GOLD))
        items.append(_box(Mm @ trans(0, 0, 0.03), (1.3, 0.05, 0.02), GOLD_DK, bevel=False))
    return items


def _head_items(p, N, Hc, off):
    """N = neck pivot frame, Hc = head centre frame."""
    items = []
    jaw, side, puff, _ = _chew_state(p)
    # neck: from the pivot to the back of the head
    nz = off[2] - HD * 0.3
    if nz > 0.05:
        dy = off[1]
        L = math.hypot(nz, dy)
        ang = math.degrees(math.atan2(dy, nz))
        items.append(_box(N @ rot_x(-ang) @ trans(0, 0, L / 2), (0.6, 0.56, L + 0.2), SKIN))
        # neck wrinkles
        items.append(_box(N @ rot_x(-ang) @ trans(0, 0, L * 0.45), (0.64, 0.6, 0.06), SKIN_DK))
    # upper head
    upc = SEAM_Y + HUP / 2
    items.append(_box(Hc @ trans(0, upc, 0), (HW, HUP, HD), SKIN))
    # brow/top slab for a slightly chunkier forehead silhouette
    items.append(_box(Hc @ trans(0, upc + HUP / 2 - 0.02, -0.06), (HW * 0.8, 0.08, HD * 0.7), SKIN_LT))
    # jaw (hinged at the back of the seam)
    J = Hc @ trans(side, *HINGE[1:]) @ rot_x(JAW_MAX * min(1.0, jaw))
    items.append(_box(J @ trans(0, -JH / 2, JD / 2 + 0.02), (JW, JH, JD), SKIN))
    items.append(_box(J @ trans(0, -JH + 0.015, JD / 2 + 0.02), (JW * 0.86, 0.04, JD * 0.9), BELLY, bevel=False))
    if jaw > 0.02:
        # mouth interior + tongue (only visible with the jaw open)
        items.append(_box(Hc @ trans(0, SEAM_Y - 0.08, 0.0), (HW * 0.8, 0.16, HD * 0.84), MOUTH_IN, bevel=False))
        items.append(_box(J @ trans(0, 0.0, JD / 2 - 0.02), (JW * 0.6, 0.04, JD * 0.6), TONGUE, bevel=False))
    # cheeks (puff while chewing)
    if puff > 0.01:
        for sx in (-1, 1):
            items.append(_sph(Hc @ trans(sx * (HW / 2 - 0.1 + 0.07 * puff), SEAM_Y - 0.07, 0.08)
                              @ scale_m(0.5 + 0.3 * puff, 0.75, 1.2), 0.16, SKIN))
    # face: mouth line, eyes
    fz = HD / 2
    items.append(_box(Hc @ trans(0, SEAM_Y + 0.005, fz + 0.005), (HW * 0.72, 0.035, 0.03), (40, 70, 30),
                      bevel=False))
    for sx in (-1, 1):
        items.extend(_eye_items(Hc, sx * 0.29, 0.13, fz + 0.005, float(p['blink'])))
    # crown
    if p['crown']:
        C = Hc @ trans(0.04, upc + HUP / 2 + 0.06, -0.02) @ rot_z(-8)
        items.append(_cyl(C, 0.24, 0.14, GOLD, seg=10, emit=0.15))
        for k in range(5):
            a = 2 * math.pi * k / 5 + 0.3
            items.append(_box(C @ trans(0.2 * math.cos(a), 0.12, 0.2 * math.sin(a)) @ rot_y(-math.degrees(a))
                              @ rot_x(0) @ rot_z(45), (0.1, 0.1, 0.05), GOLD, bevel=False, emit=0.15))
        items.append(_sph(C @ trans(0, 0.0, 0.235), 0.045, GEM))
    # held thing
    if p['rock']:
        Mm = Hc @ trans(side, SEAM_Y - 0.06 * min(1.0, jaw), fz)
        items.extend(_rock_items(Mm, p['rock']))
    return items


# ----------------------------------------------------------------- public: Kevin
def turtle_items(pose=None):
    p = _norm(pose)
    R = _root(p)
    items = _shell_items(R)
    items += _leg_items(R, p)
    N, Hc, off = _head_frame(p, R)
    items += _head_items(p, N, Hc, off)
    return items


def turtle_head(pose=None):
    p = _norm(pose)
    _, Hc, _ = _head_frame(p, _root(p))
    return _pt(Hc)


def turtle_mouth(pose=None):
    p = _norm(pose)
    _, Hc, _ = _head_frame(p, _root(p))
    jaw = _chew_state(p)[0]
    return _pt(Hc, (0.0, SEAM_Y - 0.06 * min(1.0, jaw), HD / 2 + 0.02))


def turtle_top(pose=None):
    p = _norm(pose)
    return _pt(_root(p), (0.0, _TOP_Y + 0.07, 0.0))


# ----------------------------------------------------------------- Kevin in a backpack
_FACE_YAW = {'back': 180.0, 'front': 0.0, 'side': 90.0, 'left': 90.0, 'right': -90.0}


def _pack_frames(M, p, face, offset=(0.0, 0.0, 0.0), lean=0.0):
    M = np.asarray(M, float).reshape(4, 4)
    s = float(p['scale'])
    yaw = _FACE_YAW.get(face, 180.0) if isinstance(face, str) else float(face)
    B = M @ trans(*offset) @ rot_z(-float(lean)) @ rot_y(yaw) @ scale_m(s)    # +Z = Kevin's forward
    _, _, _, nod = _chew_state(p)
    e = _smooth(float(p['head']))
    N = B @ trans(0, 0.12, 0.05) @ rot_y(float(p['head_yaw'])) @ rot_x(float(p['head_pitch']) + nod)
    off = (0.0, 0.12 + 0.34 * e, 0.12 + 0.2 * e)
    return B, N, N @ trans(*off), off


def turtle_in_pack(M, **pose):
    """M = 4x4 world pose of the pack's top opening (+Y out of the pack, +Z = wearer's forward).
    kw face='back'|'front'|'side'|'left'|'right' (or a yaw in degrees; Kevin's facing in the pack frame),
    offset=(dx,dy,dz) in the pack frame, lean=deg (tilts him toward pack +X, i.e. over the wearer's right
    shoulder; negative = left) + any Kevin pose key (head, head_yaw, head_pitch, jaw, chew, blink, rock,
    crown, scale). Everything below the opening plane is assumed hidden inside the pack."""
    pose = dict(pose)
    face = pose.pop('face', 'back')
    offset = pose.pop('offset', (0.0, 0.0, 0.0))
    lean = pose.pop('lean', 0.0)
    p = _norm(pose)
    B, N, Hc, off = _pack_frames(M, p, face, offset, lean)
    items = []
    # front rim of the shell: Kevin stands upright in the pack, belly toward his forward; the top arc of his
    # shell (brown, marginal plates) and the cream plastron edge show just above the opening behind his neck
    D = B @ trans(0, -0.30, -0.30) @ rot_x(90)          # disc: local Y = Kevin forward
    items.append(_rcyl(D, 0.92, 0.62, 0.26, SHELL_SEAM, seg=22))
    items.append(_rcyl(D @ trans(0, 0.27, 0), 0.8, 0.12, 0.05, BELLY, seg=22))
    for k in range(7):
        ang = 30.0 + 120.0 * k / 6
        a_ = math.radians(ang)
        F = D @ trans(0.9 * math.cos(a_), 0, -0.9 * math.sin(a_)) @ rot_y(ang) @ rot_z(-90)
        items.append(_box(F @ trans(0, -0.03, 0), (0.30, 0.16, 0.5), PLATE))
        items.append(_box(F @ trans(0, 0.03, 0), (0.16, 0.06, 0.28), PLATE_C))
    # front feet hooked over the rim
    for sx in (-1, 1):
        items.append(_box(B @ trans(sx * 0.52, 0.06, 0.3) @ rot_x(-30), (0.32, 0.2, 0.36), SKIN))
        for t in (-0.09, 0.0, 0.09):
            items.append(_box(B @ trans(sx * 0.52 + t, 0.0, 0.47) @ rot_x(-30), (0.06, 0.07, 0.05), NAIL,
                              bevel=False))
    # neck from inside the pack up to the head
    L = math.hypot(off[1], off[2] - 0.2)
    ang = math.degrees(math.atan2(off[2] - 0.2, off[1]))
    items.append(_box(N @ trans(0, -0.25, 0) @ rot_x(ang) @ trans(0, (L + 0.25) / 2, 0), (0.52, L + 0.25, 0.46),
                      SKIN))
    q = dict(p)
    items += _head_items(q, N, Hc, (0.0, 0.0, 0.0))
    return items


def _pack_head(M, pose):
    pose = dict(pose)
    face = pose.pop('face', 'back')
    offset = pose.pop('offset', (0.0, 0.0, 0.0))
    lean = pose.pop('lean', 0.0)
    p = _norm(pose)
    return p, _pack_frames(M, p, face, offset, lean)[2]


def turtle_in_pack_head(M, **pose):
    """World head centre of the in-pack Kevin (same kwargs as turtle_in_pack)."""
    return _pt(_pack_head(M, pose)[1])


def turtle_in_pack_mouth(M, **pose):
    """World mouth front of the in-pack Kevin (same kwargs as turtle_in_pack): gravel crumbs, strap bites."""
    p, Hc = _pack_head(M, pose)
    jaw = _chew_state(p)[0]
    return _pt(Hc, (0.0, SEAM_Y - 0.06 * min(1.0, jaw), HD / 2 + 0.02))


# ----------------------------------------------------------------- pavement dent
PAVE_DK = (70, 70, 78)
PAVE_MID = (112, 112, 120)
PAVE_LIP = (196, 196, 202)


def dent_items(pos, depth=0.25, radius=1.6, cracks=6, seed=0, extra=0, yaw=0.0):
    """Shallow cracked dent decal on flat ground at pos (x, ground y, z). extra = cracks added on top of
    `cracks` (deterministic: the first N cracks never move when extra grows)."""
    x0, y0, z0 = pos
    G = trans(x0, y0, z0) @ rot_y(yaw)
    rnd = random.Random(seed)
    k = max(0.3, min(1.6, depth / 0.25))
    items = []
    # recessed bowl: dark rings stepping down toward the middle (thin, raised a hair above the ground)
    items.append(_cyl(G @ trans(0, 0.004, 0), radius, 0.008, PAVE_MID, seg=18, cast=False))
    items.append(_cyl(G @ trans(0, 0.007, 0), radius * 0.82, 0.008, (92, 92, 100), seg=16, cast=False))
    items.append(_cyl(G @ trans(0, 0.010, 0), radius * 0.62, 0.008, PAVE_DK, seg=14, cast=False))
    # broken lip chunks around the rim (light, tilted)
    n_lip = 11
    for i in range(n_lip):
        a = 2 * math.pi * (i + rnd.uniform(-0.25, 0.25)) / n_lip
        r = radius * rnd.uniform(0.96, 1.06)
        s = rnd.uniform(0.18, 0.32)
        items.append(_box(G @ trans(r * math.cos(a), 0.03 * k, r * math.sin(a)) @ rot_y(-math.degrees(a))
                          @ rot_z(rnd.uniform(10, 25)), (s * 0.7, 0.07 * k, s), PAVE_LIP))
    # cracks: kinked dark slabs radiating outward from the rim
    total = int(cracks) + int(extra)
    for i in range(total):
        a = 2 * math.pi * (i * 0.618034 + rnd.uniform(-0.05, 0.05))
        r0 = radius * 0.9
        L1 = radius * rnd.uniform(0.35, 0.6)
        L2 = radius * rnd.uniform(0.25, 0.5)
        kink = rnd.uniform(-35, 35)
        w = rnd.uniform(0.05, 0.08)
        C0 = G @ rot_y(-math.degrees(a)) @ trans(r0, 0.013, 0)
        items.append(_box(C0 @ trans(L1 / 2, 0, 0), (L1, 0.01, w), PAVE_DK, bevel=False, cast=False))
        C1 = C0 @ trans(L1, 0, 0) @ rot_y(kink)
        items.append(_box(C1 @ trans(L2 / 2 - 0.02, 0, 0), (L2, 0.01, w * 0.7), PAVE_DK, bevel=False, cast=False))
        if rnd.random() < 0.5:
            C2 = C0 @ trans(L1 * 0.6, 0, 0) @ rot_y(-kink * 1.4)
            items.append(_box(C2 @ trans(L2 * 0.3, 0, 0), (L2 * 0.6, 0.01, w * 0.5), PAVE_DK, bevel=False,
                              cast=False))
    # a few pebbles of rubble
    for i in range(5):
        a = rnd.uniform(0, 2 * math.pi)
        r = radius * rnd.uniform(1.05, 1.4)
        items.append(_box(G @ trans(r * math.cos(a), 0.04, r * math.sin(a)) @ rot_y(rnd.uniform(0, 90)),
                          (0.1, 0.08, 0.1), PAVE_LIP if i % 2 else PAVE_MID, bevel=False))
    return items


# ----------------------------------------------------------------- seagull
GULL_W = (250, 250, 252)
GULL_G = (150, 160, 176)
GULL_TIP = (24, 24, 30)
BEAK = (255, 178, 30)
BEAK_DOT = (230, 50, 40)
GULL_FEET = (255, 150, 60)


def seagull_items(pose=None):
    """pose: pos (body centre), yaw, pitch, roll, scale=1.0, flap (phase, cycles), angry=True."""
    p = {'pos': (0, 0, 0), 'yaw': 0.0, 'pitch': 0.0, 'roll': 0.0, 'scale': 1.0, 'flap': 0.0, 'angry': True}
    p.update(pose or {})
    s = float(p['scale'])
    R = mat_trs(p['pos'], (p['yaw'], p['pitch'], p['roll'])) @ scale_m(s)
    items = []
    # body + chest
    items.append(_box(R, (0.7, 0.62, 1.4), GULL_W))
    items.append(_box(R @ trans(0, 0.3, -0.1), (0.66, 0.08, 1.1), GULL_G))          # grey back
    # tail
    items.append(_box(R @ trans(0, 0.08, -0.85) @ rot_x(-10), (0.56, 0.12, 0.5), GULL_W))
    items.append(_box(R @ trans(0, 0.1, -1.08) @ rot_x(-10), (0.5, 0.1, 0.16), GULL_TIP))
    # head
    H = R @ trans(0, 0.42, 0.62)
    items.append(_box(H, (0.56, 0.54, 0.56), GULL_W))
    # beak: chunky wedge
    items.append(_box(H @ trans(0, -0.07, 0.46), (0.22, 0.15, 0.44), BEAK))
    items.append(_box(H @ trans(0, -0.13, 0.66) @ rot_x(35), (0.16, 0.12, 0.12), BEAK))       # hooked tip
    items.append(_box(H @ trans(0, -0.16, 0.42), (0.18, 0.06, 0.3), (240, 150, 20)))         # lower mandible
    items.append(_box(H @ trans(0, -0.19, 0.55), (0.08, 0.05, 0.06), BEAK_DOT, bevel=False))
    # eyes at the front corners + angry brows
    for sx in (-1, 1):
        items.append(_sph(H @ trans(sx * 0.2, 0.08, 0.27), 0.065, EYE))
        items.append(_sph(H @ trans(sx * 0.22, 0.1, 0.3), 0.02, WHITE, unlit=True))
        if p['angry']:
            items.append(_box(H @ trans(sx * 0.2, 0.21, 0.27) @ rot_y(sx * 35) @ rot_z(sx * 30),
                              (0.32, 0.08, 0.1), GULL_TIP, bevel=False))
    # feet tucked back
    for sx in (-1, 1):
        items.append(_box(R @ trans(sx * 0.18, -0.36, -0.35) @ rot_x(40), (0.12, 0.08, 0.3), GULL_FEET, bevel=False))
    # wings: rigid slabs hinged at the shoulder line, flapping about local Z
    f = math.sin(2 * math.pi * float(p['flap']))
    ang = 8.0 + 42.0 * f                     # + = up
    for sx in (-1, 1):
        W = R @ trans(sx * 0.33, 0.22, 0.12) @ rot_z(sx * ang)
        span_in, span_out = 0.82, 0.44
        items.append(_box(W @ trans(sx * span_in / 2, 0.0, 0), (span_in, 0.1, 0.72), GULL_W))
        items.append(_box(W @ trans(sx * span_in / 2, 0.05, -0.02), (span_in, 0.04, 0.7), GULL_G, bevel=False))
        T = W @ trans(sx * span_in, 0, 0) @ rot_z(sx * 10 * f)
        items.append(_box(T @ trans(sx * span_out / 2, 0, -0.06), (span_out, 0.09, 0.56), GULL_TIP))
        items.append(_box(T @ trans(sx * (span_out * 0.55), 0.05, 0.08), (0.12, 0.04, 0.12), WHITE, bevel=False))
    return items
