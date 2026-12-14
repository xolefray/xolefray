"""toon.py - LOW-POLY FLAT-SHADED adult avatar rig for static-shock (drop-in for avatar.py).

Look: slim adult proportions (head ~1/6.5 of the 5.2 height), thin skin neck, faceted egg head, tapered
faceted tee torso, short sleeves + bare forearms, faceted jeans, low-poly sneakers, mitt hands, flat hair cap.
Every body part is an engine 'mesh' item (flat-shaded, cached by mesh_key). Face = small painted features
(dark oval eyes, thin floating brows, small mouth) as thin flat pieces on the front facet of the head.

CONTRACT (same names / pose keys / angle conventions as avatar.py; `import toon as avatar` works)
    items = avatar_items(style, pose)       style = key of TOON_STYLES or a dict
    head_center(style, pose), head_top(style, pose), head_peak(style, pose)
    hand_matrix(style, pose, 'r'|'l')       rigid 4x4, origin = mitt centre, +Y back up the forearm toward the
                                            elbow, +Z = character forward when the arm hangs. Follows elbows.
    foot_matrix(style, pose, side)          rigid 4x4, origin = sole centre, +Y up the shin, +Z toes. Follows knees.
    back_matrix(style, pose)                rigid 4x4 at the centre of the upper back, +Z = forward (into body)
    hug_point(style, pose, size), overhead_point(style, pose, size)
    part_matrices(style, pose) -> {name: (M, (sx,sy,sz))} for head, neck, torso, pelvis, upper_arm_l/r,
        fore_arm_l/r, hand_l/r, thigh_l/r, shin_l/r, foot_l/r. M = rigid 4x4 world matrix at the part centre,
        +Y along the part (limbs: from the far end toward the joint it hangs from, i.e. up when standing),
        +Z = character forward; size in world units (style + pose scale included).
pose keys: everything avatar.py has (pos, yaw, pitch, roll, lift, bend, head_yaw, head_pitch, arm_l/arm_r
    (fwd, side), leg_l/leg_r (fwd, side) or number, face, look, blink, mouth, scale, prop_r/prop_l, squash,
    glow, desat, flush, pivot, ground) PLUS elbow_l/elbow_r (deg, 0 straight, + bends the forearm forward/up)
    and knee_l/knee_r (deg, 0 straight, + bends the shin backward). Unknown keys are ignored.
faces: neutral, angry, worried, excited, smug, shocked, deadpan, happy, sad, scream, eyes_shut, talk, plus
    avatar.py names mapped to the nearest one (stern/determined/strain -> angry, panic/horrified/nervous_smile
    -> worried, smile_big/laugh/wave_smile/yell -> excited, evil_grin/sly_grin -> smug, stunned/pinpoint/off ->
    shocked/deadpan ...). mouth 0..1 opens the mouth (talking), blink 0..1, look (dx, dy) -1..1.
styles (TOON_STYLES): milo (hero), milo_socks, cop, swat1..swat4, hazmat1, hazmat2, p1..p8 (townsfolk).
pose helpers: walk, run, flail, wave, float_idle, shrug, freeze, plank (stiff board), sit, tip_over,
    carry_plank, surrender, slap_forward, push_cart, float_pose, point_at, hold_phone, hide_face, crouch,
    lie_back, clap, arms_crossed, hug_front, hoist_overhead (all return pose dicts).

SNEEZE FILM ADDITIONS (all backward compatible; old styles/poses render identically)
    styles: milo_black (Milo in a black suit), mourner1..6 (MOURNERS: 1 old man fedora, 2 woman veil,
        3 man, 4 old woman pearls, 5 man glasses, 6 blonde woman), tech (white lab coat, headset, badge),
        worker1..3 (WORKERS: hi-vis yellow vest + reflective stripes, hard hats yellow/white/orange).
        Style keys: suit{shirt,tie,lapel}, cuffs, skirt+legs, coat, vest{color,stripe}, headset, badge,
        necklace; hats fedora / veil / hardhat.
    pose keys: head_scale (1..4, grows about the neck base), head_tint (0..1 toward red), frost (0..1 icy),
        hand_l/hand_r None|'fist'|'thumb' (thumb always points body-up), twist_l/twist_r (upper-arm twist).
    faces: eyes_squeeze (> < eyes), grin_wide, confident (thick angled brows + closed smirk).
    landmarks: head_matrix, head_size, nose_point(out=), mouth_point(out=), face_forward, ear_points.
    helpers: reach(pose, side, target, style) 2-bone IK (mitt centre to a world point), thumbs_up(pose,
        side, k, both), pinch_nose(pose, style, side, k).

LEG FILM ADDITIONS (backward compatible; see the LEG FILM section at the end + briefs/API_LEG_cast.md)
    styles milo_boxers, milo_robe, barista, judge, bailiff, street1..3; per-leg state (leg_r_state / 'leg_r':
    'asleep'|'awake'), leg_r_fold noodle, ankle_l/r, kneecap brows/tie/glasses, leg_root hip-rooted ragdoll drag,
    faces panicked/scheming/defeated/cry, helpers leg_walk/leg_sprint/leg_lunge/leg_toe_slide/leg_podium/leg_ik.

CHOKE FILM ADDITIONS (backward compatible; see the CHOKE FILM section at the end + briefs/API_CHOKE_cast.md)
    pose keys choke_k (eggplant head), mouth_clamp (puffed cheeks), eyes_huge, sunglasses, mustache_big, earpiece;
    faces cold/dying/smug_shades/scream_big/swear; styles milo_suit, milo_hoodie, date, waiter, busboy1-2, chef,
    fed, fed2, handler, hazmat3-4; helpers vibrate/apply_vibrate/choke_face + choke poses (date_sit ... storm_in).

HEIST FILM ADDITIONS (backward compatible; see the HEIST FILM section at the end + briefs/API_HEIST_cast.md)
    pose keys bloodshot, bump, ski_mask/mask_tilt/mask_up, sweat/sweat_t, handcuffs; faces grin_smug, serene;
    styles milo_gamer, milo_robber, milo_jail, cop1-4; frames controller/hammer/wheel/bar + heist poses.

HAIR FILM ADDITIONS (backward compatible; see the HAIR FILM section at the end + briefs/API_HAIR_cast.md)
    cowlick (steel-sheened faceted spike) + cowlick_bend/stretch, gleam_t, cowlick_frame/tip/width/len; faces blank,
    smug_u, shock_o, squint_grit, panic_big, proud; sticker; concrete_feet; styles milo_pj, milo_biz, landlord,
    mechanic, neighbor, inspector; tool/pocket frames + hair poses (sit_up_bed ... mechanic_crouch).
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m

# ----------------------------------------------------------------- body landmarks (body frame, feet at y=0)
ANKLE_Y = 0.24
KNEE_Y = 1.36
HIP_Y = 2.56
SHOULDER_Y = 3.92
NECK_Y = 3.96
HEAD_C = 4.64
HIP_X = 0.22
SHOULDER_X = 0.62
THIGH_L = HIP_Y - KNEE_Y          # 1.2
SHIN_L = KNEE_Y - ANKLE_Y         # 1.12
UPPER_L = 0.9
FORE_L = 0.8
HAND_C = 0.17                     # wrist -> mitt centre
HEAD_TOP_GAP = 0.1
PLANK_C = 2.7                     # body middle (plank / carry pivot)
SEAT_Y = HIP_Y - 0.2              # thigh underside when the legs swing forward
SKIN = (238, 202, 166)
INK = (44, 32, 30)
FIST_Y = -(UPPER_L + FORE_L + HAND_C)

DEFAULT_POSE = {
    'pos': (0.0, 0.0, 0.0), 'yaw': 0.0, 'pitch': 0.0, 'roll': 0.0, 'lift': 0.0,
    'bend': 0.0, 'head_yaw': 0.0, 'head_pitch': 0.0,
    'arm_l': (0.0, 0.0), 'arm_r': (0.0, 0.0), 'leg_l': 0.0, 'leg_r': 0.0,
    'elbow_l': 0.0, 'elbow_r': 0.0, 'knee_l': 0.0, 'knee_r': 0.0,
    'face': None, 'look': (0.0, 0.0), 'blink': 0.0, 'mouth': None,
    'prop_r': None, 'prop_l': None, 'scale': 1.0, 'squash': 1.0, 'glow': 0.0,
    'desat': 0.0, 'flush': 0.0, 'pivot': None, 'ground': False,
    'twist_l': 0.0, 'twist_r': 0.0, 'head_scale': 1.0, 'head_tint': 0.0, 'frost': 0.0, 'hand_l': None, 'hand_r': None,
    'ice': 0.0, 'head_flash': 0.0, 'brow_icicles': 0.0, 'tongue': None, 'jaw': None,
}


# ----------------------------------------------------------------- mesh building
_GEO = {}


def _ring(y, rx, rz, cx=0.0, cz=0.0, tilt=0.0, shape=('oct', 0.5, 0.55)):
    """Points of one cross-section ring (counter-clockwise seen from +Y). tilt raises the front (+z) edge."""
    if shape[0] == 'oct':
        fx, fz = shape[1], shape[2]
        pts2 = [(fx, 1), (1, fz), (1, -fz), (fx, -1), (-fx, -1), (-1, -fz), (-1, fz), (-fx, 1)]
    elif shape[0] == 'rib':          # star ring: alternating radius -> ribbed knit look when flat shaded
        n = shape[1]
        pts2 = []
        for i in range(n):
            a = 2 * math.pi * i / n
            r = 1.0 if i % 2 == 0 else shape[2]
            pts2.append((r * math.sin(a), r * math.cos(a)))
    else:                            # ('ngon', n): a flat face toward +z
        n = shape[1]
        off = math.pi / n
        pts2 = [(math.sin(off + 2 * math.pi * i / n), math.cos(off + 2 * math.pi * i / n)) for i in range(n)]
    pts2 = pts2[::-1]                # -> counter-clockwise seen from above
    return [(cx + px * rx, y + tilt * pz, cz + pz * rz) for px, pz in pts2]


def _loft(key, rings, shape=('oct', 0.5, 0.55), caps=(True, True)):
    """Closed faceted tube through rings [(y, rx, rz[, cx, cz, tilt])] (any order of y). Cached by key."""
    g = _GEO.get(key)
    if g is not None:
        return g
    R = [_ring(*r, shape=shape) for r in rings]
    n = len(R[0])
    verts = [v for ring in R for v in ring]
    faces = []
    for j in range(len(R) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            c, d = (j + 1) * n + (i + 1) % n, (j + 1) * n + i
            faces.append([a, b, c, d])
    if caps[0]:
        faces.append(list(range(n)))
    if caps[1]:
        faces.append([(len(R) - 1) * n + i for i in range(n)])
    g = _orient(key, verts, faces)
    _GEO[key] = g
    return g


def _orient(key, verts, faces):
    """Wind every face so its normal points away from the mesh centroid (all our pieces are convex-ish)."""
    V = np.asarray(verts, float)
    c = V.mean(axis=0)
    out = []
    for f in faces:
        P = V[f]
        n = np.zeros(3)
        for k in range(1, len(f) - 1):
            n += np.cross(P[k] - P[0], P[k + 1] - P[0])
        if np.dot(n, P.mean(axis=0) - c) < 0:
            f = f[::-1]
        out.append(list(f))
    return (key, V, out)


def _ico(key='ico'):
    g = _GEO.get(key)
    if g is not None:
        return g
    t = (1 + 5 ** 0.5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
         (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    v = [tuple(np.array(p) / np.linalg.norm(p)) for p in v]
    f = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2],
         [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11],
         [6, 2, 10], [8, 6, 7], [9, 8, 1]]
    g = _orient(key, v, f)
    _GEO[key] = g
    return g


def _box_geo():
    return _loft('box', [(-0.5, 0.5, 0.5), (0.5, 0.5, 0.5)], shape=('ngon', 4))


def _mesh(geo, m, color, **kw):
    key, V, F = geo
    it = {'kind': 'mesh', 'verts': V, 'faces': F, 'mesh_key': ('toon',) + (key if isinstance(key, tuple) else (key,)),
          'm': m, 'color': tuple(int(c) for c in color[:3])}
    it.update(kw)
    return it


def _flat(m, size, color, **kw):
    """Hard-edged (unbevelled) box."""
    it = {'kind': 'box', 'size': tuple(size), 'color': tuple(int(c) for c in color[:3]), 'bevel': False, 'm': m}
    it.update(kw)
    return it


def _shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


# ----------------------------------------------------------------- part geometry (local frames)
# head (centre at origin), 0.82 tall
HEAD_RINGS = [(-0.41, 0.14, 0.15), (-0.31, 0.22, 0.245), (-0.11, 0.275, 0.295), (0.14, 0.285, 0.305),
              (0.31, 0.24, 0.27), (0.41, 0.11, 0.13)]
HEAD_TOP = 0.41
HEAD_K = 1.16                     # head mesh scale (face/hair/hats are built in this scaled frame)


def _front_z(y, rings=HEAD_RINGS):
    """z of the head's front flat at height y (local)."""
    ys = [r[0] for r in rings]
    zs = [r[2] for r in rings]
    return float(np.interp(y, ys, zs))


def _head_geo(hs=1.0):
    return _loft(('head',), HEAD_RINGS)


def _hair_cap_geo(k=1.0, front=0.25, back=-0.08, key='hair'):
    """Flat low-poly cap of hair hugging the skull. front/back = hairline height at the front/back."""
    yc, tl = (front + back) / 2, (front - back) / 2
    rings = [(yc, 0.3 * k, 0.322 * k, 0, -0.005, tl),
             (0.3, 0.272 * k, 0.302 * k, 0, -0.01, 0.04),
             (0.42, 0.2 * k, 0.235 * k, 0, -0.02, 0.0),
             (0.475, 0.09 * k, 0.11 * k, 0, -0.03, 0.0)]
    return _loft((key, k, front, back), rings)


def _torso_geo(k=1.0, kz=1.0):
    rings = [(2.44, 0.39 * k, 0.225 * kz), (2.9, 0.4 * k, 0.235 * kz), (3.4, 0.46 * k, 0.255 * kz),
             (3.76, 0.5 * k, 0.265 * kz), (3.96, 0.5 * k, 0.24 * kz), (4.07, 0.22, 0.15)]
    return _loft(('torso', k, kz), rings, shape=('oct', 0.62, 0.6))


def _pelvis_geo(k=1.0):
    return _loft(('pelvis', k), [(2.14, 0.37 * k, 0.215 * k), (2.56, 0.385 * k, 0.22 * k)], shape=('oct', 0.62, 0.6))


def _limb_geo(name, length, r0, r1, n=6, k=1.0, top=0.0):
    """Tapered faceted prism from y=top down to y=-length (radius r0 at the top, r1 at the bottom)."""
    return _loft((name, round(length, 4), round(r0 * k, 4), round(r1 * k, 4), n, top),
                 [(top, r0 * k, r0 * k * 1.05), (-length, r1 * k, r1 * k * 1.05)], shape=('ngon', n))


def _hand_geo(k=1.0):
    return _loft(('hand', k), [(0.02, 0.05 * k, 0.075 * k), (-0.1, 0.06 * k, 0.095 * k),
                               (-0.26, 0.055 * k, 0.085 * k), (-0.33, 0.03 * k, 0.045 * k)], shape=('ngon', 6))


def _shoe_geo(kind='sneaker', k=1.0):
    if kind == 'sock':          # chunky, rounded wool sock foot
        rings = [(0.0, 0.17, 0.31, 0, 0.07), (0.1, 0.19, 0.34, 0, 0.07), (0.22, 0.17, 0.27, 0, 0.04),
                 (0.32, 0.14, 0.16, 0, 0.0)]
        return _loft(('sock', k), [(y, rx * k, rz * k, cx, cz) for y, rx, rz, cx, cz in rings], shape=('ngon', 8))
    if kind == 'boot':
        rings = [(0.0, 0.16, 0.31, 0, 0.08), (0.12, 0.165, 0.32, 0, 0.08), (0.24, 0.15, 0.2, 0, 0.02),
                 (0.62, 0.15, 0.16, 0, 0.0)]
    else:
        rings = [(0.0, 0.14, 0.29, 0, 0.08), (0.08, 0.15, 0.3, 0, 0.08), (0.19, 0.13, 0.23, 0, 0.05),
                 (0.3, 0.1, 0.12, 0, 0.0)]
    return _loft((kind, k), [(y, rx * k, rz * k, cx, cz) for y, rx, rz, cx, cz in rings], shape=('oct', 0.55, 0.5))


# ----------------------------------------------------------------- styles
def _blue_tee():
    return dict(shirt=(66, 150, 240), sleeve_len=0.45, pants=(40, 56, 110), shoes=(246, 246, 248))


TOON_STYLES = {}

MILO = {'name': 'milo', 'skin': SKIN, 'hair': ('side', (110, 72, 44)), 'shirt': (66, 150, 240), 'sleeve_len': 0.6,
        'pants': (40, 56, 110), 'shoes': (246, 246, 248), 'shoe_kind': 'sneaker', 'wristband': (30, 30, 34),
        'face': 'neutral'}
MILO_SOCKS = dict(MILO, name='milo_socks', shoes=(248, 244, 232), shoe_kind='sock', sock_cuff=(236, 230, 214))
COP = {'name': 'cop', 'skin': (232, 186, 150), 'hair': ('short', (70, 48, 34)), 'hat': ('police', (34, 48, 108)),
       'shirt': (40, 58, 128), 'sleeve_len': 2.0, 'pants': (26, 34, 74), 'shoes': (24, 24, 28),
       'belt': (22, 22, 26), 'print': 'police', 'moustache': (86, 56, 38), 'face': 'neutral', 'scale': 1.03}
SWAT_Y = (255, 210, 24)


def _swat(name, skin, scale=1.0, pad=None):
    return {'name': name, 'skin': skin, 'hair': None, 'hat': ('helmet', (28, 28, 32)), 'shirt': SWAT_Y,
            'sleeve_len': 2.0, 'pants': SWAT_Y, 'hands': (24, 24, 28), 'shoes': (24, 24, 28), 'shoe_kind': 'boot',
            'belt': (26, 26, 30), 'print': 'swat', 'puff': 1.22, 'seams': (214, 150, 0), 'pad': pad,
            'face': 'neutral', 'scale': scale}


SWATS = ['swat1', 'swat2', 'swat3', 'swat4']
HAZMATS = ['hazmat1', 'hazmat2']


def _hazmat(name, suit, accent, skin, scale=1.0):
    return {'name': name, 'skin': skin, 'hair': None, 'hat': ('hood', suit), 'shirt': suit, 'sleeve_len': 2.0,
            'pants': suit, 'hands': accent, 'shoes': accent, 'shoe_kind': 'boot', 'print': 'hazmat',
            'puff': 1.16, 'seams': _shade(suit, 0.82), 'face': 'worried', 'scale': scale}


PEOPLE = {
    'p1': {'skin': (196, 140, 100), 'hair': ('long', (40, 28, 24)), 'shirt': (236, 70, 110), 'sleeve_len': 0.4,
           'pants': (60, 70, 90), 'shoes': (250, 250, 250)},                           # young woman, pink tee
    'p2': {'skin': (120, 80, 56), 'hair': ('buzz', (30, 24, 22)), 'shirt': (250, 196, 40), 'sleeve_len': 0.45,
           'pants': (90, 70, 50), 'shoes': (60, 44, 36)},                              # yellow tee, brown pants
    'p3': {'skin': (240, 206, 180), 'hair': ('bald', (200, 200, 206)), 'shirt': (90, 150, 90), 'sleeve_len': 2.0,
           'pants': (150, 140, 120), 'shoes': (90, 60, 44), 'moustache': (210, 210, 214),
           'belt': (80, 56, 40)},                                                     # older man, green sweater
    'p4': {'skin': (226, 186, 160), 'hair': ('bun', (214, 214, 222)), 'shirt': (150, 90, 190), 'sleeve_len': 2.0,
           'pants': (120, 110, 150), 'shoes': (70, 50, 70)},                           # older woman, grey bun
    'p5': {'skin': (210, 160, 120), 'hair': ('spiky', (230, 120, 40)), 'shirt': (240, 110, 40), 'sleeve_len': 0.45,
           'pants': (60, 110, 220), 'shorts': True, 'shoes': (250, 250, 250), 'scale': 0.72,
           'head_scale': 1.18},                                                       # kid, orange tee, shorts
    'p6': {'skin': (170, 116, 80), 'hair': ('curly', (36, 26, 22)), 'shirt': (40, 190, 180), 'sleeve_len': 0.45,
           'pants': (40, 40, 52), 'shoes': (240, 80, 80)},                             # teal tee, curly hair
    'p7': {'skin': (244, 210, 186), 'hair': ('ponytail', (240, 200, 110)), 'shirt': (250, 250, 250),
           'sleeve_len': 0.4, 'pants': (70, 120, 200), 'shoes': (240, 120, 160)},     # blonde ponytail
    'p8': {'skin': (226, 180, 140), 'hair': ('side', (30, 30, 36)), 'shirt': (200, 50, 50), 'sleeve_len': 2.0,
           'pants': (50, 50, 60), 'shoes': (30, 30, 34), 'glasses': True, 'scale': 1.05},  # red shirt, glasses
}
TOON_STYLES.update({'milo': MILO, 'milo_socks': MILO_SOCKS, 'cop': COP,
                    'swat1': _swat('swat1', (210, 160, 120)), 'swat2': _swat('swat2', (120, 80, 56), 1.08),
                    'swat3': _swat('swat3', (236, 196, 166), pad=(120, 128, 140)),
                    'swat4': _swat('swat4', (176, 124, 90), 0.97),
                    'hazmat1': _hazmat('hazmat1', (238, 240, 234), (250, 110, 30), (196, 150, 112)),
                    'hazmat2': _hazmat('hazmat2', (196, 232, 40), (30, 32, 36), (236, 200, 176), 1.03)})
for _k, _v in PEOPLE.items():
    TOON_STYLES[_k] = dict(_v, name=_k, face='neutral')
TOWNSFOLK = list(PEOPLE)

# ---- sneeze film: funeral mourners, NASA technician, hi-vis launchpad workers, Milo in a black suit
SUIT = (34, 34, 40)
SHIRT_W = (244, 244, 240)


def _suit(name, skin, hair, tie=(22, 22, 26), scale=1.0, **kw):
    d = {'name': name, 'skin': skin, 'hair': hair, 'shirt': SUIT, 'sleeve_len': 2.0, 'pants': (30, 30, 36),
         'shoes': (18, 18, 20), 'suit': {'shirt': SHIRT_W, 'tie': tie, 'lapel': (52, 52, 60)}, 'cuffs': SHIRT_W,
         'face': 'sad', 'scale': scale}
    d.update(kw)
    return d


def _dress(name, skin, hair, scale=1.0, **kw):
    d = {'name': name, 'skin': skin, 'hair': hair, 'shirt': SUIT, 'sleeve_len': 2.0, 'pants': SUIT,
         'skirt': SUIT, 'legs': (52, 44, 44), 'shoes': (18, 18, 20), 'face': 'sad', 'scale': scale}
    d.update(kw)
    return d


def _worker(name, skin, hair, shirt, hat, scale=1.0, **kw):
    d = {'name': name, 'skin': skin, 'hair': hair, 'hat': ('hardhat', hat), 'shirt': shirt, 'sleeve_len': 2.0,
         'pants': (52, 66, 104), 'shoes': (96, 66, 40), 'shoe_kind': 'boot', 'hands': (210, 170, 70),
         'vest': {'color': (232, 240, 36), 'stripe': (214, 218, 226)}, 'face': 'neutral', 'scale': scale}
    d.update(kw)
    return d


SNEEZE = {
    'milo_black': dict(_suit('milo_black', SKIN, MILO['hair']), face='neutral', wristband=None),
    'mourner1': _suit('mourner1', (240, 206, 180), ('bald', (200, 200, 206)), moustache=(214, 214, 218),
                      hat=('fedora', (28, 28, 32)), scale=1.02),                          # old man, fedora
    'mourner2': _dress('mourner2', (226, 186, 160), ('bun', (40, 28, 24)), hat=('veil', (20, 20, 24))),  # veil
    'mourner3': _suit('mourner3', (120, 80, 56), ('buzz', (30, 24, 22)), tie=(60, 60, 70), scale=1.05),
    'mourner4': _dress('mourner4', (232, 196, 172), ('bun', (214, 214, 222)), necklace=(250, 250, 244),
                       scale=0.95),                                                        # old woman, pearls
    'mourner5': _suit('mourner5', (196, 140, 100), ('curly', (36, 26, 22)), glasses=True),
    'mourner6': _dress('mourner6', (244, 210, 186), ('long', (240, 200, 110)), legs=(236, 196, 170)),
    'tech': {'name': 'tech', 'skin': (210, 160, 120), 'hair': ('short', (40, 30, 26)), 'shirt': (250, 250, 252),
             'sleeve_len': 2.0, 'pants': (58, 62, 74), 'shoes': (30, 30, 34), 'coat': (250, 250, 252),
             'suit': {'shirt': (150, 200, 240), 'tie': (30, 50, 110), 'lapel': (232, 234, 238)},
             'headset': (40, 42, 48), 'badge': (40, 90, 200), 'glasses': True, 'face': 'neutral'},
    'worker1': _worker('worker1', (210, 160, 120), ('short', (50, 36, 28)), (60, 96, 170), (250, 206, 20)),
    'worker2': _worker('worker2', (120, 80, 56), ('buzz', (30, 24, 22)), (90, 92, 100), (248, 248, 246),
                       scale=1.06),
    'worker3': _worker('worker3', (236, 196, 166), ('ponytail', (150, 80, 40)), (200, 80, 50), (250, 130, 30),
                       scale=0.97),
}
MOURNERS = ['mourner%d' % i for i in range(1, 7)]
WORKERS = ['worker1', 'worker2', 'worker3']
TOON_STYLES.update(SNEEZE)
STYLES = TOON_STYLES


def _style(style):
    if isinstance(style, str):
        return TOON_STYLES[style]
    return style or {}


# ----------------------------------------------------------------- pose resolution / transforms
def _pair(v):
    if isinstance(v, (tuple, list)):
        return float(v[0]), float(v[1])
    return float(v), 0.0


def _resolve(style, pose):
    if isinstance(pose, dict) and '_s' in pose:
        return _style(style), pose
    st = _style(style)
    p = dict(DEFAULT_POSE)
    p.update(pose or {})
    for k in ('leg_l', 'leg_r'):
        if isinstance(p[k], str):                       # leg film: 'leg_r': 'asleep' == 'leg_r_state'
            p[k + '_state'] = p[k]
            p[k] = 0.0
    for k in ('arm_l', 'arm_r', 'leg_l', 'leg_r'):
        p[k] = _pair(p[k])
    for k in ('elbow_l', 'elbow_r', 'knee_l', 'knee_r', 'twist_l', 'twist_r', 'bend', 'head_yaw', 'head_pitch', 'lift'):
        p[k] = float(p.get(k) or 0.0)
    if not p.get('face'):
        p['face'] = st.get('face', 'neutral')
    if p.get('mouth_open') is not None:             # twitch film: speaking / whisper amount
        p['mouth'] = p['mouth_open']
    p['_s'] = float(st.get('scale', 1.0)) * float(p['scale'] or 1.0)
    p['_hs'] = float(st.get('head_scale', 1.0)) * float(p.get('head_scale') or 1.0)
    p['_shift'] = 0.0
    if p.get('ground'):
        p['_shift'] = _ground_shift(st, p)
    return st, p


def _root(p):
    if p.get('leg_root'):
        return _lg_body_root(p)
    px, py, pz = p['pos']
    s = p['_s']
    q = float(p.get('squash', 1.0) or 1.0)
    w = 1.0 / math.sqrt(max(q, 0.2))
    M = (mat_trs((px, py + p['lift'] + p.get('_shift', 0.0), pz), (p['yaw'], p['pitch'], p['roll']), (s, s, s))
         @ scale_m(w, q, w))
    pv = p.get('pivot')
    if pv is not None:
        M = M @ trans(-float(pv[0]), -float(pv[1]), -float(pv[2]))
    return M


def _upper(p):
    return trans(0, HIP_Y, 0) @ rot_x(p['bend']) @ trans(0, -HIP_Y, 0)


def _head_local(p):
    hs = p.get('_hs', 1.0)
    return (trans(0, NECK_Y + 0.2, 0) @ rot_y(p['head_yaw']) @ rot_x(p['head_pitch']) @ scale_m(hs * HEAD_K)
            @ trans(0, HEAD_C - NECK_Y - 0.2, 0))


def _thigh_m(p, side):
    sign = -1.0 if side == 'l' else 1.0
    fwd, sd = p['leg_' + side]
    if (side == 'r' and (p.get('leg_root') or p.get('leg_vibe'))) or p.get('leg_%s_fold' % side):
        return _lg_thigh(p, side, fwd, sd)
    return _root(p) @ trans(HIP_X * sign, HIP_Y, 0) @ rot_x(-fwd) @ rot_z(sign * sd)


def _shin_m(p, side):
    if p.get('leg_%s_fold' % side):
        return _lg_shin_fold(p, side)
    return _thigh_m(p, side) @ trans(0, -THIGH_L, 0) @ rot_x(p['knee_' + side])


def _sole_m(p, side):
    if p.get('ankle_' + side):
        return _shin_m(p, side) @ trans(0, -SHIN_L, 0) @ rot_x(float(p['ankle_' + side])) @ trans(0, -ANKLE_Y, 0)
    return _shin_m(p, side) @ trans(0, -SHIN_L - ANKLE_Y, 0)


def _arm_base(p, side):
    sign = -1.0 if side == 'l' else 1.0
    fwd, sd = p['arm_' + side]
    M = _root(p) @ _upper(p) @ trans(SHOULDER_X * sign, SHOULDER_Y, 0) @ rot_x(-fwd) @ rot_z(sign * sd)
    tw = p.get('twist_' + side, 0.0)
    return M @ rot_y(sign * tw) if tw else M


def _fore_m(p, side):
    return _arm_base(p, side) @ trans(0, -UPPER_L, 0) @ rot_x(-p['elbow_' + side])


def _hand_m(p, side):
    return _fore_m(p, side) @ trans(0, -FORE_L, 0)


def _rigid(M):
    M = np.array(M, float)
    y = M[:3, 1] / (np.linalg.norm(M[:3, 1]) + 1e-12)
    z = M[:3, 2] - y * np.dot(M[:3, 2], y)
    z /= (np.linalg.norm(z) + 1e-12)
    x = np.cross(y, z)
    out = np.eye(4)
    out[:3, 0], out[:3, 1], out[:3, 2], out[:3, 3] = x, y, z, M[:3, 3]
    return out


def _pt(M, x, y, z):
    v = M @ np.array([x, y, z, 1.0])
    return float(v[0]), float(v[1]), float(v[2])


def _parts_local(st, p):
    """(name, scaled 4x4 at the part centre, unscaled size) for the body parts."""
    pf = float(st.get('puff', 1.0))
    U = _root(p) @ _upper(p)
    hm = U @ _head_local(p)
    out = [('head', hm, (0.66, 0.95, 0.71)),
           ('neck', U @ trans(0, NECK_Y + 0.17, 0), (0.2, 0.42, 0.2)),
           ('torso', U @ trans(0, 3.24, 0), (0.98 * pf, 1.6, 0.53 * pf)),
           ('pelvis', _root(p) @ trans(0, 2.41, 0), (0.77 * pf, 0.42, 0.44 * pf))]
    for sd in ('l', 'r'):
        a, f, h = _arm_base(p, sd), _fore_m(p, sd), _hand_m(p, sd)
        out += [('upper_arm_' + sd, a @ trans(0, -UPPER_L / 2, 0), (0.24 * pf, UPPER_L, 0.25 * pf)),
                ('fore_arm_' + sd, f @ trans(0, -FORE_L / 2, 0), (0.19 * pf, FORE_L, 0.2 * pf)),
                ('hand_' + sd, h @ trans(0, -HAND_C, 0), (0.12, 0.34, 0.19))]
        t, s, so = _thigh_m(p, sd), _shin_m(p, sd), _sole_m(p, sd)
        out += [('thigh_' + sd, t @ trans(0, -THIGH_L / 2, 0), (0.36 * pf, THIGH_L, 0.38 * pf)),
                ('shin_' + sd, s @ trans(0, -SHIN_L / 2, 0), (0.27 * pf, SHIN_L, 0.29 * pf)),
                ('foot_' + sd, so @ trans(0, 0.15, 0.08), (0.3, 0.3, 0.6))]
    return out


def part_matrices(style, pose=None):
    st, p = _resolve(style, pose)
    s = p['_s']
    out = {}
    for name, M, size in _parts_local(st, p):
        k = s * (p['_hs'] if name == 'head' else 1.0)
        out[name] = (_rigid(M), tuple(float(v) * k for v in size))
    return out


def _ground_shift(st, p):
    q = dict(p)
    q['_shift'] = 0.0
    lo = 1e9
    for name, M, (sx, sy, sz) in _parts_local(st, q):
        for x in (-sx / 2, sx / 2):
            for y in (-sy / 2, sy / 2):
                for z in (-sz / 2, sz / 2):
                    lo = min(lo, (M @ np.array([x, y, z, 1.0]))[1])
    return float(p['pos'][1]) - float(lo) + 0.02


# ----------------------------------------------------------------- public matrices
def head_center(style, pose=None):
    st, p = _resolve(style, pose)
    return _pt(_root(p) @ _upper(p) @ _head_local(p), 0, 0, 0)


def _top_local(st):
    hat = st.get('hat')
    if hat:
        return {'police': 0.66, 'helmet': 0.56, 'hood': 0.62, 'fedora': 0.66, 'veil': 0.58,
                'hardhat': 0.64, 'cap': 0.58, 'parka_hood': 0.6}.get(hat[0], 0.55)
    hair = st.get('hair')
    if not hair:
        return HEAD_TOP
    return {'spiky': 0.62, 'bun': 0.66, 'curly': 0.6, 'bald': HEAD_TOP}.get(hair[0], 0.5)


def head_top(style, pose=None):
    st, p = _resolve(style, pose)
    return _pt(_root(p) @ _upper(p) @ _head_local(p), 0, _top_local(st) + HEAD_TOP_GAP, 0)


def head_peak(style, pose=None, gap=HEAD_TOP_GAP):
    st, p = _resolve(style, pose)
    hm = _root(p) @ _upper(p) @ _head_local(p)
    t = _top_local(st)
    pts = [_pt(hm, x, y, z) for x in (-0.3, 0.3) for y in (-0.41, t) for z in (-0.32, 0.32)]
    c = _pt(hm, 0, 0, 0)
    return c[0], max(v[1] for v in pts) + gap * p['_s'], c[2]


def hand_matrix(style, pose=None, side='r'):
    st, p = _resolve(style, pose)
    return _rigid(_hand_m(p, side) @ trans(0, -HAND_C, 0))


def foot_matrix(style, pose=None, side='r'):
    st, p = _resolve(style, pose)
    return _rigid(_sole_m(p, side))


def back_matrix(style, pose=None):
    st, p = _resolve(style, pose)
    return _rigid(_root(p) @ _upper(p) @ trans(0, 3.3, -0.25 * float(st.get('puff', 1.0))))


def hug_point(style, pose=None, size=2.2):
    st, p = _resolve(style, pose)
    return _pt(_root(p) @ _upper(p), 0, 3.2, 0.25 + size * 0.5 + 0.05)


def overhead_point(style, pose=None, size=2.2):
    st, p = _resolve(style, pose)
    a = np.array(_pt(hand_matrix(st, p, 'l'), 0, 0, 0))
    b = np.array(_pt(hand_matrix(st, p, 'r'), 0, 0, 0))
    up = (_root(p) @ _upper(p))[:3, 1]
    c = (a + b) / 2 + up / np.linalg.norm(up) * (size * 0.5) * p['_s']
    return float(c[0]), float(c[1]), float(c[2])


# ---- sneeze film: head landmarks (all follow head_scale / head_yaw / head_pitch / body pose)
NOSE_Y = -0.085


def head_matrix(style, pose=None):
    """SCALED 4x4 of the head (local units: head centre at origin, front facet at z~0.3, top ~0.41; includes
    HEAD_K * head_scale). Build anything that must sit on the face in this frame."""
    st, p = _resolve(style, pose)
    return _root(p) @ _upper(p) @ _head_local(p)


def head_size(style, pose=None):
    """World height of the bare head (0.95 * body scale * head scale)."""
    st, p = _resolve(style, pose)
    return 0.82 * HEAD_K * p['_s'] * p['_hs']


def _face_frame(style, pose, y, dz=0.0):
    hm = head_matrix(style, pose)
    pos = _pt(hm, 0.0, y, _front_z(y) + dz)
    fwd = hm[:3, 2] / np.linalg.norm(hm[:3, 2])
    return pos, tuple(float(v) for v in fwd)


def nose_point(style, pose=None, out=0.0):
    """World xyz of the nose (centre of the face between eyes and mouth, on the face surface).
    out = extra distance along the face normal in head-local units (0.1 = a mitt-thickness in front)."""
    return _face_frame(style, pose, NOSE_Y, out)[0]


def mouth_point(style, pose=None, out=0.0):
    return _face_frame(style, pose, MOUTH_Y, out)[0]


def face_forward(style, pose=None):
    """Unit world vector the face looks along."""
    return _face_frame(style, pose, 0.0)[1]


def ear_points(style, pose=None):
    """((pos_l, dir_l), (pos_r, dir_r)) world ear positions on the sides of the head + unit outward directions
    (character left = -X local). For the ear jets."""
    hm = head_matrix(style, pose)
    x = hm[:3, 0] / np.linalg.norm(hm[:3, 0])
    out = []
    for sgn in (-1.0, 1.0):
        out.append((_pt(hm, sgn * 0.29, -0.02, -0.03), tuple(float(v) * sgn for v in x)))
    return tuple(out)


def _arm_solve(side, D):
    """(fwd, sd, elbow, twist) so the mitt centre lands at D = target - shoulder (upper-body frame, unscaled).
    Among the exact solutions it prefers the elbow low and out to the side (natural)."""
    sign = -1.0 if side == 'l' else 1.0
    L1, L2 = UPPER_L, FORE_L + HAND_C
    D = np.asarray(D, float)
    d = float(np.clip(np.linalg.norm(D), abs(L1 - L2) + 0.05, L1 + L2 - 1e-4))
    D = D / (np.linalg.norm(D) + 1e-12) * d
    el = math.acos(max(-1.0, min(1.0, (d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2))))
    vy, vz = -L1 - L2 * math.cos(el), L2 * math.sin(el)

    def evaluate(F, S, W):
        tw = sign * W
        x0, y0, z0 = vz * np.sin(tw), vy + 0 * W, vz * np.cos(tw)        # Ry(tw) v
        zs = sign * S
        x1 = x0 * np.cos(zs) - y0 * np.sin(zs)
        y1 = x0 * np.sin(zs) + y0 * np.cos(zs)
        c, s_ = np.cos(-F), np.sin(-F)
        hx, hy, hz = x1, y1 * c - z0 * s_, y1 * s_ + z0 * c
        ex, ey, ez = L1 * np.sin(zs), -L1 * np.cos(zs) * c, -L1 * np.cos(zs) * s_     # elbow
        err = (hx - D[0]) ** 2 + (hy - D[1]) ** 2 + (hz - D[2]) ** 2
        pref = (ex - 0.14 * sign) ** 2 + (ey + 0.72) ** 2 + (ez - 0.2) ** 2          # elbow low, near the side
        cost = err + 0.01 * pref + 0.0005 * (W / 2.0) ** 2
        return cost
    F, S, W = np.meshgrid(np.radians(np.arange(-90, 211, 4.0)), np.radians(np.arange(-100, 131, 4.0)),
                          np.radians(np.arange(-180, 180, 10.0)), indexing='ij')
    c = evaluate(F, S, W)
    i = np.unravel_index(np.argmin(c), c.shape)
    f0, s0, w0 = F[i], S[i], W[i]
    for step in (0.03, 0.01, 0.003):
        a = step * np.arange(-4, 5)
        F2, S2, W2 = np.meshgrid(f0 + a, s0 + a, w0 + a * 2, indexing='ij')
        c2 = evaluate(F2, S2, W2)
        j = np.unravel_index(np.argmin(c2), c2.shape)
        f0, s0, w0 = F2[j], S2[j], W2[j]
    return math.degrees(f0), math.degrees(s0), math.degrees(el), math.degrees(w0)


def reach(pose, side, target, style='milo'):
    """2-bone IK: returns a copy of pose with arm_<side> / elbow_<side> set so the MITT CENTRE
    (hand_matrix origin) lands on world point target (as close as the arm allows)."""
    st, p = _resolve(style, pose)
    B = _root(p) @ _upper(p)
    T = np.linalg.inv(B) @ np.array([float(v) for v in target] + [1.0])
    sign = -1.0 if side == 'l' else 1.0
    f, sd, el, tw = _arm_solve(side, T[:3] - np.array([SHOULDER_X * sign, SHOULDER_Y, 0.0]))
    return _with(pose, **{'arm_' + side: (f, sd), 'elbow_' + side: el, 'twist_' + side: tw})


def thumbs_up(pose=None, side='r', k=1.0, both=False):
    """Stiff rigid thumbs-up: upper arm slightly forward, forearm level pointing forward, fist with the thumb
    straight up. k 0..1 raises it from hanging. both=True does both hands. Body stays straight."""
    k = max(0.0, min(1.0, float(k)))
    kw = {}
    for sd in (('l', 'r') if both else (side,)):
        sign = -1.0 if sd == 'l' else 1.0
        f, a, el, tw = _arm_solve(sd, np.array([0.3 * sign, -0.5, 0.75]))   # fist out front at chest height
        kw['arm_' + sd] = (f * k, a * k)
        kw['elbow_' + sd] = el * k
        kw['twist_' + sd] = tw * k
        kw['hand_' + sd] = 'thumb' if k > 0.3 else 'fist'
    return _with(pose, **kw)


def pinch_nose(pose=None, style='milo', side='r', k=1.0):
    """Hand clamped on the nose (mitt centre just in front of nose_point; follows head_scale/yaw/pitch).
    k 0..1 blends from the hanging arm."""
    p0 = dict(pose or {})
    tgt = nose_point(style, p0, out=0.1)
    q = reach(p0, side, tgt, style)
    k = max(0.0, min(1.0, float(k)))
    if k < 1.0:
        f, sd = q['arm_' + side]
        a0 = _pair(p0.get('arm_' + side, (0.0, 0.0)))
        q['arm_' + side] = (a0[0] + (f - a0[0]) * k, a0[1] + (sd - a0[1]) * k)
        q['elbow_' + side] = float(p0.get('elbow_' + side, 0.0) or 0.0) * (1 - k) + q['elbow_' + side] * k
        q['twist_' + side] = float(p0.get('twist_' + side, 0.0) or 0.0) * (1 - k) + q['twist_' + side] * k
    q['hand_' + side] = 'fist'
    return q


# ----------------------------------------------------------------- face
# expression -> (eye_w, eye_h, eye_dy, brow (dy_l, ang_l, dy_r, ang_r), mouth kind, mouth width)
# brow angle: + raises the OUTER end (angry \ / = inner ends down) ; mouth kinds: line frown grin open o smirk
_FACE = {
    'neutral': (1.0, 1.0, 0.0, (0.0, 0, 0.0, 0), 'line', 1.0),
    'angry': (1.0, 0.9, -0.004, (-0.012, 22, -0.012, 22), 'frown', 1.0),
    'worried': (0.95, 1.0, 0.0, (0.016, -20, 0.016, -20), 'wobble', 0.8),
    'excited': (1.05, 1.15, 0.004, (0.034, -4, 0.034, -4), 'grin', 1.25),
    'smug': (1.0, 0.62, -0.006, (0.03, -8, -0.006, 6), 'smirk', 1.0),
    'shocked': (1.25, 1.3, 0.006, (0.042, -6, 0.042, -6), 'o', 1.0),
    'deadpan': (1.05, 0.5, -0.008, (-0.006, 0, -0.006, 0), 'line', 0.9),
    'happy': (1.0, 1.0, 0.0, (0.016, -4, 0.016, -4), 'grin', 1.0),
    'sad': (0.95, 0.9, -0.004, (0.01, -22, 0.01, -22), 'frown', 0.8),
    'scream': (1.3, 1.35, 0.008, (0.05, -10, 0.05, -10), 'scream', 1.2),
    'eyes_shut': (1.2, 0.0, -0.004, (-0.004, 6, -0.004, 6), 'line', 0.8),
    'talk': (1.0, 1.0, 0.0, (0.006, 0, 0.006, 0), 'open', 1.0),
    # sneeze film
    'eyes_squeeze': (1.25, -1.0, 0.0, (-0.018, 26, -0.018, 26), 'tight', 1.0),   # > <  eyes, pinched brows
    'grin_wide': (1.2, 1.3, 0.008, (0.05, -10, 0.05, -10), 'grin_wide', 1.0),    # unhinged ear-to-ear grin
    'confident': (1.0, 0.78, -0.004, (0.016, 24, 0.016, 24), 'smirk_line', 1.1),     # thick angled \ / bars
    # freeze film
    'jaw_unhinged': (1.2, 1.25, 0.012, (-0.004, 26, -0.004, 26), 'maw', 1.0),    # angry brows + huge dark maw
    'tongue_out': (1.2, 1.25, 0.006, (0.04, -8, 0.04, -8), 'tongue', 1.0),      # wide eyes, tongue straight out
    'eyes_wide': (1.4, 1.5, 0.01, (0.05, -6, 0.05, -6), 'line', 0.7),           # snapped-wide stare, tiny mouth
}
_BROW_H = {'confident': 0.036, 'eyes_squeeze': 0.03, 'grin_wide': 0.028, 'jaw_unhinged': 0.036}
_ALIAS = {'stern': 'angry', 'determined': 'angry', 'strain': 'angry', 'evil_grin': 'smug', 'sly_grin': 'smug',
          'smirk': 'smug', 'panic': 'worried', 'horrified': 'shocked', 'nervous_smile': 'worried',
          'shy_xo': 'eyes_shut', 'smile_big': 'excited', 'laugh': 'excited', 'wave_smile': 'excited',
          'yell': 'scream', 'sing': 'excited', 'triumphant': 'excited', 'stunned': 'shocked',
          'pinpoint': 'shocked', 'off': 'deadpan', 'bored': 'deadpan', 'zen': 'eyes_shut', 'relieved': 'happy',
          'hopeful': 'worried', 'soft_smile': 'happy', 'tired_laugh': 'happy', 'raised_brow': 'smug',
          'squint': 'deadpan', 'dizzy': 'shocked', 'smug_grin': 'smug', 'squeeze': 'eyes_squeeze',
          'unhinged': 'grin_wide', 'cocky': 'confident', 'maw': 'jaw_unhinged', 'chug': 'jaw_unhinged',
          'tongue': 'tongue_out', 'wide': 'eyes_wide', 'brain_freeze': 'eyes_wide'}
EXPRESSIONS = tuple(_FACE) + tuple(_ALIAS)
EYE_X = 0.086
EYE_Y = 0.045
BROW_Y = 0.128
MOUTH_Y = -0.205
TEETH = (250, 250, 246)


def _disc_geo():
    """Flat 8-gon disc of radius 1, thickness 1, facing +Z."""
    g = _GEO.get('disc')
    if g is None:
        key, V, F = _loft('disc_y', [(-0.5, 1.0, 1.0), (0.5, 1.0, 1.0)], shape=('ngon', 8))
        V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], axis=1)      # axis Y -> Z
        g = _orient('disc', V, F)
        _GEO['disc'] = g
    return g


def _face_items(st, p, hm, plane_z=None):
    """Painted features on the front of the head (plane_z = fixed z for a hood window, else the head facet)."""
    expr = p['face']
    if st.get('hair_film') and expr in _HR_REMAP:    # hair film styles: squint / panic -> new faces
        expr = _HR_REMAP[expr]
    expr = _ALIAS.get(expr, expr)
    ew, eh, edy, (bl, al, br, ar), mk, mw = _FACE.get(expr, _FACE['neutral'])
    mouth = p.get('mouth')
    if mouth is not None and float(mouth) > 0.02 and mk in ('line', 'frown', 'wobble', 'smirk', 'grin', 'smirk_line', 'tight'):
        mk = 'open'
    blink = max(0.0, min(1.0, float(p.get('blink', 0.0) or 0.0)))
    lx, ly = p.get('look', (0.0, 0.0)) or (0.0, 0.0)
    ink = INK
    out = []
    nk = dict(cast=False)

    def z_at(y):
        return (plane_z if plane_z is not None else _front_z(y)) + 0.004

    def place(x, y, dz=0.0, roll=0.0):
        z = z_at(y) + dz
        return hm @ trans(x, y, z) @ rot_z(roll)

    disc = _disc_geo()
    # eyes: small dark vertical ovals (closed -> a short horizontal bar)
    h = 0.07 * eh * (1.0 - blink)
    tw = _tw_any(p)
    ehg = _ck_huge(p)                           # choke film: eyes popped huge (0 = off)
    hse = _hs_eye_kind(st, p, expr)             # heist film: bloodshot / serene closed arcs (None = off)
    hre = _HR_EYES.get(expr)                    # hair film: lid / slit / huge / ^ eyes (None = off)
    for s in (-1, 1):
        x = s * EYE_X + 0.016 * float(lx)
        y = EYE_Y + edy + 0.012 * float(ly)
        if ehg > 0.0:
            out += _ck_eye(place, x, y, s, ehg, blink, lx, ly, nk, disc)
            continue
        if hre:
            out += _hr_eye(hre, place, x, y, s, blink, lx, ly, nk, disc)
            continue
        if hse:
            out += _hs_eye(hse, st, p, place, x, y, s, blink, lx, ly, nk, disc)
            continue
        if tw:                                  # twitch film: eye under the eyepatch / per-eye lid squish
            if _tw_patch_side(p) == s:
                continue
            sq = _tw_squish(p, s)
            if sq > 0.0 and eh >= 0:
                out += _tw_squish_eye(place, x, y, ew, eh, blink, sq, s, ink, nk, disc)
                continue
        if eh < 0:                              # squeezed shut: a tight chevron > <, point toward the nose
            ang = math.degrees(math.atan2(0.022, 0.05))
            for v in (-1, 1):
                out.append(_flat(place(x, y + v * 0.011, 0.006, v * s * ang), (0.062 * ew, 0.016, 0.012), ink, **nk))
            continue
        if h < 0.016:
            out.append(_flat(place(x, y - 0.01, 0.006), (0.052 * ew, 0.014, 0.012), ink, **nk))
        else:
            out.append(_mesh(disc, place(x, y - (0.07 * eh - h) * 0.5) @ scale_m(0.025 * ew, h / 2, 0.012), ink, **nk))
            out.append(_mesh(disc, place(x - 0.007, y + h * 0.18, 0.007) @ scale_m(0.006, 0.006, 0.006),
                             (255, 255, 255), unlit=True, **nk))
    # brows: thin bars floating just in front of the face
    bh = _BROW_H.get(expr, 0.024)
    for s, dy, ang in ((-1, bl, al), (1, br, ar)):
        if tw:                                  # the squished eye's brow clamps down toward it
            sq = _tw_squish(p, s)
            dy, ang = dy - 0.034 * sq, ang + 20 * sq
        if ehg > 0.0:                           # brows ride up over the popped eyes
            dy = dy + 0.05 * ehg
        if hse == 'bloodshot':                  # wide stare: brows up a touch
            dy = dy + 0.022
        out.append(_flat(place(s * (EYE_X + 0.004), BROW_Y + dy + edy * 0.5, 0.02, s * ang),
                         (0.094, bh, 0.016), ink, **nk))
    # mouth
    y = MOUTH_Y
    w = 0.1 * mw
    if p.get('mouth_clamp'):                    # choke film: lips pressed shut (cheek puffs in _ck_head_extras)
        out += _ck_clamp(p, place, ink, nk)
    elif mk == 'line':
        out.append(_flat(place(0, y, 0.004), (w, 0.014, 0.012), ink, **nk))
    elif mk == 'smirk_line':                    # closed lopsided smirk: tilted line, one corner kicked up
        out.append(_flat(place(-0.008, y, 0.004, 6), (w, 0.016, 0.012), ink, **nk))
        out.append(_flat(place(w * 0.5 + 0.004, y + 0.016, 0.004, 40), (0.04, 0.016, 0.012), ink, **nk))
    elif mk == 'tight':                         # lips pressed together hard: short wavy squiggle
        for i, sx in enumerate((-1.5, -0.5, 0.5, 1.5)):
            out.append(_flat(place(sx * w * 0.2, y, 0.004, 22 if i % 2 else -22), (w * 0.24, 0.014, 0.012), ink, **nk))
    elif mk == 'grin_wide':                     # huge rectangular grin, teeth row, corners kicked up
        gw, gh = 0.23, 0.08
        out.append(_flat(place(0, y + 0.004, 0.003), (gw, gh, 0.01), ink, **nk))
        out.append(_flat(place(0, y + 0.004, 0.008), (gw - 0.024, gh - 0.026, 0.01), TEETH, unlit=True, **nk))
        out.append(_flat(place(0, y + 0.004, 0.012), (gw - 0.024, 0.008, 0.006), ink, **nk))
        for i in range(-3, 4):
            out.append(_flat(place(i * 0.029, y + 0.004, 0.012), (0.006, gh - 0.026, 0.006), ink, **nk))
        for s in (-1, 1):
            out.append(_flat(place(s * (gw / 2 + 0.012), y + 0.04, 0.004, s * 58), (0.05, 0.016, 0.012), ink, **nk))
    elif mk in ('maw', 'tongue'):
        out += _fz_mouth(mk, p, place, ink, nk)
    elif mk in ('grit', 'smile', 'gulp'):
        out += _tw_mouth(mk, p, place, ink, nk, w)
    elif mk in ('droop', 'shriek', 'yell'):
        out += _ck_mouth(mk, p, place, ink, nk, w)
    elif mk in ('grin_smug', 'soft_smile'):
        out += _hs_mouth(mk, p, place, ink, nk, w)
    elif mk in _HR_MOUTHS:
        out += _hr_mouth(mk, p, place, ink, nk, w)
    elif mk == 'frown':
        for s in (-1, 1):
            out.append(_flat(place(s * w * 0.25, y - 0.004, 0.004, -s * 14), (w * 0.55, 0.014, 0.012), ink, **nk))
    elif mk == 'wobble':
        out.append(_flat(place(-w * 0.25, y, 0.004, 12), (w * 0.52, 0.013, 0.012), ink, **nk))
        out.append(_flat(place(w * 0.25, y, 0.004, -12), (w * 0.52, 0.013, 0.012), ink, **nk))
    elif mk in ('grin', 'smirk'):
        off = 0.022 if mk == 'smirk' else 0.0
        rl = 7 if mk == 'smirk' else 0
        hh = 0.042 if mk == 'grin' else 0.03
        out.append(_flat(place(off, y + 0.006, 0.003, rl), (w + 0.014, hh + 0.014, 0.01), ink, **nk))
        out.append(_flat(place(off, y + 0.01, 0.008, rl), (w, hh * 0.55, 0.01), TEETH, unlit=True, **nk))
    else:                                       # open / o / scream: small dark shape (+ teeth line)
        m = float(mouth) if mouth is not None else {'o': 0.7, 'scream': 1.0, 'open': 0.5}.get(mk, 0.5)
        hgt = 0.02 + 0.07 * m
        wid = (0.045 if mk == 'o' else 0.08 * mw) + 0.01 * m
        out.append(_mesh(disc, place(0, y - hgt * 0.25, 0.004) @ scale_m(wid / 2, hgt / 2, 0.01), ink, **nk))
        if mk != 'o' and m > 0.3:
            out.append(_flat(place(0, y - hgt * 0.25 + hgt * 0.32, 0.012), (wid * 0.8, 0.014, 0.008), TEETH,
                             unlit=True, **nk))
    if st.get('moustache'):
        mc = st['moustache']
        out.append(_flat(place(0, y + 0.06, 0.012), (0.15, 0.035, 0.02), mc, **nk))
        for s in (-1, 1):
            out.append(_flat(place(s * 0.07, y + 0.045, 0.012, s * 30), (0.05, 0.03, 0.02), mc, **nk))
    if st.get('glasses'):
        for s in (-1, 1):
            cx = s * EYE_X
            for (dx, dy2, sz) in ((0, 0.052, (0.084, 0.012)), (0, -0.045, (0.084, 0.012)),
                                  (0.042, 0, (0.012, 0.1)), (-0.042, 0, (0.012, 0.1))):
                out.append(_flat(place(cx + dx, EYE_Y + dy2, 0.016), sz + (0.012,), (40, 40, 48), **nk))
        out.append(_flat(place(0, EYE_Y + 0.02, 0.016), (0.09, 0.012, 0.012), (40, 40, 48), **nk))
    return out


# ----------------------------------------------------------------- hair / hats
def _fringe_geo():
    """Bald-man horseshoe: a band following the skull round the back and sides (open at the front)."""
    g = _GEO.get('fringe2')
    if g is not None:
        return g
    ys = (-0.21, -0.11, 0.08)
    H = HEAD_RINGS
    rx = [float(np.interp(y, [r[0] for r in H], [r[1] for r in H])) for y in ys]
    rz = [float(np.interp(y, [r[0] for r in H], [r[2] for r in H])) for y in ys]
    arc = [(1, 0.0), (1, -0.55), (0.5, -1), (-0.5, -1), (-1, -0.55), (-1, 0.0)]
    n, m = len(arc), len(ys)
    V = []
    for j in range(m):
        for k in (0.985, 1.07):                         # inner (just under the skin), outer
            for px, pz in arc:
                V.append((px * rx[j] * k, ys[j], pz * rz[j] * k))
    idx = lambda j, o, i: (j * 2 + o) * n + i
    F, W = [], []
    for j in range(m - 1):
        for i in range(n - 1):
            F.append([idx(j, 1, i), idx(j, 1, i + 1), idx(j + 1, 1, i + 1), idx(j + 1, 1, i)]); W.append('out')
            F.append([idx(j, 0, i), idx(j + 1, 0, i), idx(j + 1, 0, i + 1), idx(j, 0, i + 1)]); W.append('in')
    for i in range(n - 1):
        F.append([idx(m - 1, 0, i), idx(m - 1, 1, i), idx(m - 1, 1, i + 1), idx(m - 1, 0, i + 1)]); W.append('up')
        F.append([idx(0, 0, i), idx(0, 0, i + 1), idx(0, 1, i + 1), idx(0, 1, i)]); W.append('down')
    for j in range(m - 1):
        for i in (0, n - 1):
            F.append([idx(j, 0, i), idx(j, 1, i), idx(j + 1, 1, i), idx(j + 1, 0, i)]); W.append('fwd')
    Vn = np.asarray(V, float)
    out = []
    for f, w in zip(F, W):
        P = Vn[f]
        nrm = np.zeros(3)
        for q in range(1, len(f) - 1):
            nrm += np.cross(P[q] - P[0], P[q + 1] - P[0])
        c = P.mean(axis=0)
        rad = np.array([c[0], 0.0, c[2]])
        want = {'out': rad, 'in': -rad, 'up': np.array([0.0, 1.0, 0.0]), 'down': np.array([0.0, -1.0, 0.0]),
                'fwd': np.array([0.0, 0.0, 1.0])}[w]
        out.append(list(f) if np.dot(nrm, want) > 0 else list(f[::-1]))
    g = ('fringe2', Vn, out)
    _GEO['fringe2'] = g
    return g


def _hair_items(st, hm, hs):
    out = []
    hair = st.get('hair')
    if hair and not st.get('hat'):
        kind, col = hair
        hi = _shade(col, 1.18)
        if kind == 'bald':              # horseshoe fringe hugging the back and sides of the skull
            out.append(_mesh(_fringe_geo(), hm, col))
        elif kind == 'combover':        # hair film: fringe + thin strands combed across the bald top
            out += _hr_combover(hm, col)
        elif kind == 'buzz':
            out.append(_mesh(_hair_cap_geo(1.025, 0.27, -0.12, 'buzz'), hm, col))
        else:
            front = 0.29
            out.append(_mesh(_hair_cap_geo(1.045, front, -0.12), hm, col))
            if kind == 'side':          # side-parted flap sweeping across the front
                out.append(_mesh(_loft(('flap',), [(-0.03, 0.2, 0.07), (0.03, 0.18, 0.06)], shape=('oct', 0.6, 0.6)),
                                 hm @ trans(0.05, 0.3, 0.26) @ mat_trs((0, 0, 0), (0, -28, -8)), hi))
            elif kind == 'long':
                out.append(_mesh(_loft(('longback',), [(-0.62, 0.3, 0.1), (0.25, 0.32, 0.12)]),
                                 hm @ trans(0, 0, -0.27), col))
                for s in (-1, 1):
                    out.append(_mesh(_loft(('longside',), [(-0.5, 0.06, 0.15), (0.25, 0.07, 0.2)]),
                                     hm @ trans(s * 0.3, 0, -0.06), col))
            elif kind == 'bun':
                out.append(_mesh(_ico(), hm @ trans(0, 0.5, -0.18) @ scale_m(0.16), col))
            elif kind == 'ponytail':
                out.append(_mesh(_loft(('tail',), [(-0.5, 0.06, 0.07), (0.0, 0.09, 0.1), (0.12, 0.07, 0.08)],
                                       shape=('ngon', 5)), hm @ trans(0, 0.15, -0.36) @ rot_x(-14), col))
                out.append(_flat(hm @ trans(0, 0.24, -0.35), (0.14, 0.05, 0.14), (230, 70, 110)))
            elif kind == 'curly':
                for i, (x, y, z, r) in enumerate([(-0.2, 0.36, 0.08, 0.14), (0.18, 0.38, 0.05, 0.15),
                                                  (0.0, 0.44, -0.12, 0.16), (-0.26, 0.24, -0.16, 0.14),
                                                  (0.27, 0.24, -0.15, 0.14), (0.0, 0.25, -0.3, 0.15)]):
                    out.append(_mesh(_ico(), hm @ trans(x, y, z) @ rot_y(37 * i) @ scale_m(r), col))
            elif kind == 'spiky':
                for i, (x, z, a) in enumerate([(-0.14, 0.12, -24), (0.12, 0.1, 20), (0.0, -0.08, 0),
                                               (-0.18, -0.16, -30), (0.18, -0.16, 30)]):
                    out.append({'kind': 'cone', 'radius': 0.11, 'height': 0.26, 'segments': 4, 'color': hi if i % 2 else col,
                                'm': hm @ trans(x, 0.46, z) @ rot_z(-a) @ rot_x(z * 60)})
    hat = st.get('hat')
    if hat:
        kind, col = hat
        if kind == 'police':
            blk, gold = (20, 20, 24), (255, 200, 54)
            if st.get('hair'):
                out.append(_mesh(_hair_cap_geo(1.04, 0.2, -0.14, 'under'), hm, st['hair'][1]))
            out.append(_mesh(_loft(('capband',), [(0.25, 0.31, 0.33), (0.36, 0.31, 0.33)]), hm, blk))
            out.append(_mesh(_loft(('capcrown',), [(0.33, 0.31, 0.33), (0.5, 0.37, 0.39), (0.58, 0.37, 0.39),
                                                   (0.6, 0.2, 0.22)]), hm @ trans(0, 0, -0.02), col))
            out.append(_mesh(_loft(('brim',), [(-0.012, 0.25, 0.13), (0.012, 0.25, 0.13)], shape=('oct', 0.7, 0.4)),
                             hm @ trans(0, 0.26, 0.36) @ rot_x(18), blk))
            out.append(_mesh(_loft(('capbadge',), [(-0.06, 0.05, 0.012), (0.06, 0.05, 0.012)], shape=('ngon', 6)),
                             hm @ trans(0, 0.43, 0.37) @ rot_x(-12), gold, emit=0.15))
        elif kind == 'helmet':
            out.append(_mesh(_loft(('helmet',), [(0.0, 0.36, 0.37, 0, -0.03, 0.2), (0.36, 0.34, 0.36, 0, -0.03, 0.0),
                                                 (0.5, 0.25, 0.27, 0, -0.03, 0), (0.56, 0.1, 0.12, 0, -0.03, 0)]),
                             hm, col))
            out.append(_mesh(_loft(('nape',), [(-0.34, 0.34, 0.1), (0.05, 0.36, 0.12)]), hm @ trans(0, 0, -0.27), col))
            vis = (40, 70, 110)
            out.append(_flat(hm @ trans(0, 0.09, 0.335), (0.42, 0.16, 0.03), vis, alpha=0.58, cast=False))
            for s in (-1, 1):
                out.append(_flat(hm @ trans(s * 0.27, 0.09, 0.24) @ rot_y(s * 55), (0.16, 0.16, 0.03), vis,
                                 alpha=0.58, cast=False))
            out.append(_flat(hm @ trans(0, 0.18, 0.345), (0.46, 0.025, 0.04), col))
            out.append(_flat(hm @ trans(-0.1, 0.14, 0.352) @ rot_z(-8), (0.14, 0.012, 0.004), (190, 215, 255),
                             unlit=True, alpha=0.8, cast=False))
        elif kind == 'hood':
            out += _hood_items(st, hm, col)
        elif kind in ('cap', 'parka_hood'):
            out += _fz_hat_items(st, hm, kind, col)
        elif kind in ('fedora', 'hardhat', 'veil'):
            if st.get('hair') and st['hair'][0] != 'bald':
                out.append(_mesh(_hair_cap_geo(1.0 if kind == 'hardhat' else 1.04, 0.2, -0.14, 'under'), hm,
                                 st['hair'][1]))
                if st['hair'][0] in ('ponytail', 'long', 'bun') and kind == 'hardhat':
                    out += [it for it in _hair_items(dict(st, hat=None), hm, hs)[1:]]
            elif st.get('hair'):
                out += _hair_items(dict(st, hat=None), hm, hs)
            if kind == 'fedora':
                band = (120, 30, 30) if sum(col) < 150 else (30, 30, 34)
                out.append(_mesh(_loft(('fedcrown',), [(0.22, 0.31, 0.33), (0.46, 0.3, 0.32), (0.58, 0.27, 0.27, 0, 0, 0),
                                                       (0.64, 0.2, 0.2, 0, 0, -0.03)], shape=('oct', 0.6, 0.62)),
                                 hm @ trans(0, 0, -0.02), col))
                out.append(_mesh(_loft(('fedband',), [(0.24, 0.318, 0.338), (0.32, 0.316, 0.336)],
                                       shape=('oct', 0.6, 0.62)), hm @ trans(0, 0, -0.02), band))
                out.append(_mesh(_loft(('fedbrim',), [(-0.012, 0.47, 0.49), (0.012, 0.47, 0.49)], shape=('ngon', 10)),
                                 hm @ trans(0, 0.23, -0.02) @ rot_x(-4), _shade(col, 1.15)))
            elif kind == 'hardhat':
                out.append(_mesh(_loft(('hhdome2',), [(0.14, 0.37, 0.4, 0, -0.01), (0.34, 0.36, 0.39, 0, -0.01),
                                                      (0.52, 0.27, 0.3, 0, -0.01), (0.62, 0.12, 0.14, 0, -0.01)],
                                       shape=('ngon', 10)), hm, col))
                out.append(_mesh(_loft(('hhbrim2',), [(-0.02, 0.43, 0.46, 0, 0.0), (0.02, 0.43, 0.46, 0, 0.0)],
                                       shape=('ngon', 10)), hm @ trans(0, 0.16, 0.04) @ rot_x(-5), col))
            else:                       # veil: small tilted pillbox + sheer black mesh over the eyes
                out.append(_mesh(_loft(('pillbox',), [(0.0, 0.17, 0.17), (0.12, 0.17, 0.17)], shape=('ngon', 8)),
                                 hm @ trans(0.08, 0.44, 0.02) @ rot_z(-14) @ rot_x(-8), col))
                out.append(_mesh(_ico(), hm @ trans(0.22, 0.47, 0.1) @ scale_m(0.06), (60, 60, 66)))
                vc = (14, 14, 18)
                out.append(_flat(hm @ trans(0, 0.15, 0.335) @ rot_x(-8), (0.34, 0.26, 0.01), vc, alpha=0.38,
                                 cast=False))
                for sx in (-1, 1):
                    out.append(_flat(hm @ trans(sx * 0.235, 0.15, 0.25) @ rot_y(sx * 52) @ rot_x(-8),
                                     (0.2, 0.26, 0.01), vc, alpha=0.38, cast=False))
                out.append(_flat(hm @ trans(0, 0.022, 0.318) @ rot_x(-8), (0.34, 0.012, 0.012), vc, alpha=0.8,
                                 cast=False))
    hs_col = st.get('headset')
    if hs_col:                          # band over the head, ear cups, boom mic to the mouth
        top = 0.62 if hat else 0.5
        n = 7
        for i in range(n):
            a = math.pi * i / (n - 1)
            x, y = -0.33 * math.cos(a), 0.02 + (top - 0.02) * math.sin(a)
            out.append(_flat(hm @ trans(x, y, -0.02) @ rot_z(math.degrees(a) - 90 if i not in (0, n - 1) else 0),
                             (0.16, 0.05, 0.06) if 0 < i < n - 1 else (0.05, 0.16, 0.06), hs_col))
        for s in (-1, 1):
            out.append(_mesh(_disc_geo(), hm @ trans(s * 0.31, 0.0, -0.01) @ rot_y(90) @ scale_m(0.12, 0.13, 0.07),
                             _shade(hs_col, 1.3)))
        out.append(_flat(hm @ trans(0.23, -0.16, 0.2) @ rot_y(-48) @ rot_x(-14), (0.024, 0.024, 0.3), (30, 30, 34)))
        out.append(_mesh(_ico(), hm @ trans(0.1, -0.24, 0.32) @ scale_m(0.04), (20, 20, 22)))
    return out


HOOD_Z = 0.42


def _hood_items(st, hm, col):
    rim, filt = (70, 74, 82), (44, 46, 52)
    out = [_mesh(_loft(('hood',), [(-0.48, 0.4, 0.38, 0, -0.04), (-0.1, 0.42, 0.42, 0, -0.04),
                                   (0.3, 0.38, 0.4, 0, -0.04), (0.52, 0.26, 0.3, 0, -0.04),
                                   (0.6, 0.1, 0.14, 0, -0.04)]), hm, col),
           _mesh(_loft(('hoodcape',), [(-0.62, 0.62, 0.36), (-0.42, 0.42, 0.33)], shape=('oct', 0.6, 0.6)),
                 hm @ trans(0, 0, -0.02), col)]
    # window: skin panel (the face behind the glass), frame, glass sheen
    out.append(_flat(hm @ trans(0, -0.02, HOOD_Z - 0.03), (0.42, 0.52, 0.04), st.get('skin', SKIN)))
    for (x, y, sx, sy) in ((0, 0.25, 0.5, 0.05), (0, -0.29, 0.5, 0.05), (-0.235, -0.02, 0.05, 0.58),
                           (0.235, -0.02, 0.05, 0.58)):
        out.append(_flat(hm @ trans(x, y, HOOD_Z), (sx, sy, 0.05), rim))
    out.append(_flat(hm @ trans(0, -0.02, HOOD_Z + 0.03), (0.42, 0.52, 0.01), (200, 230, 255), alpha=0.16,
                     cast=False, unlit=True))
    out.append(_flat(hm @ trans(-0.12, 0.15, HOOD_Z + 0.04) @ rot_z(38), (0.14, 0.014, 0.004), (255, 255, 255),
                     alpha=0.85, unlit=True, cast=False))
    # respirator filter on the chin
    out.append(_mesh(_loft(('filt',), [(-0.1, 0.13, 0.08), (0.1, 0.13, 0.08)], shape=('ngon', 6)),
                     hm @ trans(0, -0.4, HOOD_Z + 0.03) @ rot_x(90), filt))
    out.append(_mesh(_loft(('filt2',), [(-0.05, 0.09, 0.09), (0.05, 0.09, 0.09)], shape=('ngon', 8)),
                     hm @ trans(0, -0.4, HOOD_Z + 0.15) @ rot_x(90), (80, 84, 92)))
    return out


# ----------------------------------------------------------------- chest prints
_PRINTS = {}


def _font(n):
    import avatar
    return avatar._font(n)


def _print_img(kind):
    img = _PRINTS.get(kind)
    if img is not None:
        return img
    S = 256
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if kind == 'swat':
        d.text((S / 2, S * 0.4), 'SWAT', font=_font(60), fill=(20, 20, 24, 255), anchor='mm')
        d.rectangle((20, S * 0.6, S - 20, S * 0.65), fill=(20, 20, 24, 255))
    elif kind == 'police':
        gold, gd = (255, 204, 60, 255), (180, 128, 20, 255)
        cx, cy, r = S * 0.72, S * 0.36, 34
        pts = [(cx - r, cy - r * 0.8), (cx, cy - r * 1.25), (cx + r, cy - r * 0.8), (cx + r * 0.85, cy + r * 0.3),
               (cx, cy + r * 1.2), (cx - r * 0.85, cy + r * 0.3)]
        d.polygon(pts, fill=gold, outline=gd, width=4)
        st = [(cx + (r * (0.55 if i % 2 == 0 else 0.22)) * math.cos(-math.pi / 2 + math.pi * i / 5),
               cy + (r * (0.55 if i % 2 == 0 else 0.22)) * math.sin(-math.pi / 2 + math.pi * i / 5)) for i in range(10)]
        d.polygon(st, fill=(255, 246, 200, 255))
        d.rounded_rectangle((S * 0.12, S * 0.3, S * 0.42, S * 0.4), radius=4, fill=(240, 240, 246, 255))
        d.text((S * 0.27, S * 0.35), 'POLICE', font=_font(18), fill=(20, 28, 70, 255), anchor='mm')
        d.line((S / 2, 0, S / 2, S), fill=(18, 24, 56, 255), width=4)
        for y in (S * 0.55, S * 0.75, S * 0.95):
            d.ellipse((S / 2 - 5, y - 5, S / 2 + 5, y + 5), fill=(200, 210, 230, 255))
    elif kind == 'hazmat':
        d.rectangle((S / 2 - 8, 0, S / 2 + 8, S), fill=(150, 156, 160, 255))
        hx, hy, r = S * 0.74, S * 0.34, 40
        d.regular_polygon((hx, hy, r), 4, rotation=45, fill=(20, 20, 24, 255))
        d.regular_polygon((hx, hy, r * 0.84), 4, rotation=45, fill=(255, 210, 30, 255))
        for k in range(3):
            a0 = -120 + 120 * k
            d.pieslice((hx - r * 0.55, hy - r * 0.55, hx + r * 0.55, hy + r * 0.55), a0, a0 + 60, fill=(20, 20, 24, 255))
        d.ellipse((hx - 6, hy - 6, hx + 6, hy + 6), fill=(20, 20, 24, 255))
    _PRINTS[kind] = img
    return img


# ----------------------------------------------------------------- build
def _limb_col(st, which):
    return st.get(which) or SKIN


def avatar_items(style, pose=None):
    st, p = _resolve(style, pose)
    if p.get('lod'):                    # twitch film: low-detail crowd path (see crowd_items)
        return _tw_crowd(st, p)
    return _build(st, p)


def _build(st, p):
    skin = st.get('skin', SKIN)
    fl = max(0.0, min(1.0, float(p.get('flush', 0.0) or 0.0)))
    if fl > 0:
        skin = tuple(int(a + (b - a) * fl) for a, b in zip(skin, (250, 90, 80)))
    shirt, pants = st.get('shirt', (66, 150, 240)), st.get('pants', (40, 56, 110))
    hands = st.get('hands', skin)
    pf = float(st.get('puff', 1.0))
    seams = st.get('seams')
    sl = float(st.get('sleeve_len', 0.45))
    R = _root(p)
    U = R @ _upper(p)
    items = []
    prop_ids = set()
    # legs
    shorts = bool(st.get('shorts'))
    skirt, coat = st.get('skirt'), st.get('coat')
    for sd in ('l', 'r'):
        t, s, so = _thigh_m(p, sd), _shin_m(p, sd), _sole_m(p, sd)
        if st.get('boxers'):            # leg film: boxer shorts, bare legs + feet, per-leg state
            items += _lg_leg_items(st, p, sd, t, s, so, skin)
            continue
        if skirt:                       # two flared halves that follow the thighs: a skirt standing, a lap seated
            legs = st.get('legs', skin)
            items.append(_mesh(_loft(('skirt',), [(0.04, 0.25, 0.24, 0, 0), (-0.55, 0.29, 0.28, 0, 0.01),
                                                  (-1.08, 0.33, 0.31, 0, 0.02)], shape=('ngon', 7)), t, skirt))
            items.append(_mesh(_limb_geo('thighK', THIGH_L, 0.17, 0.13), t, legs))
            items.append(_mesh(_limb_geo('shin', SHIN_L + 0.04, 0.13, 0.095, top=0.04), s, legs))
        elif shorts:
            items.append(_mesh(_limb_geo('thighS', 0.62, 0.19, 0.175, k=pf, top=0.0), t, pants))
            items.append(_mesh(_limb_geo('thighK', THIGH_L, 0.17, 0.13), t, skin))
            items.append(_mesh(_limb_geo('shin', SHIN_L + 0.04, 0.13, 0.095, top=0.04), s, skin))
        else:
            items.append(_mesh(_limb_geo('thigh', THIGH_L + 0.04, 0.2, 0.15, k=pf, top=0.0), t, pants))
            items.append(_mesh(_limb_geo('shin', SHIN_L + 0.04, 0.155, 0.115, k=pf, top=0.04), s, pants))
        if coat:                        # lab-coat tails down to the knee
            items.append(_mesh(_loft(('coattail',), [(0.04, 0.25, 0.25, 0, -0.01), (-0.98, 0.28, 0.27, 0, -0.02)],
                                     shape=('ngon', 7)), t, coat))
        if st.get('parka'):           # short puffy parka skirt over the hips
            items.append(_mesh(_loft(('parkatail',), [(0.04, 0.27 * pf, 0.27 * pf, 0, -0.01), (-0.42, 0.29 * pf, 0.29 * pf, 0, -0.02)],
                                     shape=('ngon', 7)), t, st['shirt']))
        kind = st.get('shoe_kind', 'sneaker')
        if st.get('barefoot'):          # hair film: bare feet (leg-film foot + toes)
            items += _lg_foot(so, skin, {}, sd)
        else:
            items.append(_mesh(_shoe_geo(kind, 1.0), so, st.get('shoes', (246, 246, 248))))
        if kind == 'sock':
            cuff = st.get('sock_cuff', (236, 230, 214))
            items.append(_mesh(_loft(('sockcuff',), [(0.0, 0.155, 0.16), (0.46, 0.15, 0.155)], shape=('rib', 18, 0.8)),
                               so @ trans(0, 0.24, 0), cuff))
        if seams:
            items.append(_mesh(_limb_geo('seamk', 0.08, 0.17 * pf, 0.17 * pf, n=6), s @ trans(0, 0.04, 0), seams))
    items.append(_mesh(_pelvis_geo(pf), R, pants))
    if st.get('trench'):
        items += _tw_trench_tails(st, p, R)
    if _lg_any_knee(p):
        items += _lg_knee_items(st, p)
    if coat:
        items.append(_mesh(_loft(('coathip',), [(2.12, 0.41, 0.25), (2.6, 0.415, 0.252)], shape=('oct', 0.62, 0.6)),
                           R, coat))
    # torso + neck
    items.append(_mesh(_torso_geo(pf, pf), U, shirt))
    mask = _hs_mask(st, p)              # heist film: ski mask colour (None = off)
    items.append(_mesh(_limb_geo('neck', 0.45, 0.105, 0.115, n=6), U @ trans(0, NECK_Y + 0.42, 0),
                       mask or (_ck_skin(skin, p) if p.get('choke_k') else skin)))
    fz = 0.255 * pf * 1.0
    if st.get('belt'):
        items.append(_mesh(_loft(('belt', pf), [(2.5, 0.372 * pf, 0.232 * pf), (2.62, 0.372 * pf, 0.232 * pf)],
                                 shape=('oct', 0.62, 0.6)), R, st['belt']))
        items.append(_flat(R @ trans(0, 2.56, 0.232 * pf + 0.01), (0.12, 0.09, 0.02), (230, 190, 70)))
    if st.get('print'):
        sz = 0.62 * pf
        items.append({'kind': 'quad', 'size': (sz, sz), 'img': _print_img(st['print']),
                      'tex_key': ('toonprint', st['print']), 'm': U @ trans(0, 3.42, fz + 0.012) @ rot_x(-3)})
    items += _outfit_items(st, U, R)
    if seams:
        items.append(_mesh(_loft(('waistseam', pf), [(2.86, 0.37 * pf, 0.228 * pf), (2.92, 0.37 * pf, 0.228 * pf)],
                                 shape=('oct', 0.62, 0.6)), U, seams))
    # arms
    for sd in ('l', 'r'):
        a, f, h = _arm_base(p, sd), _fore_m(p, sd), _hand_m(p, sd)
        if sl >= 1.5:
            items.append(_mesh(_limb_geo('upperL', UPPER_L + 0.03, 0.15, 0.125, k=pf, top=0.03), a, shirt))
            items.append(_mesh(_limb_geo('foreL', FORE_L + 0.04, 0.115, 0.09, k=pf, top=0.05), f, shirt))
            if seams:
                items.append(_mesh(_limb_geo('seame', 0.07, 0.128 * pf, 0.128 * pf), f @ trans(0, 0.03, 0), seams))
            if st.get('cuffs') and not st.get('hands'):
                items.append(_mesh(_limb_geo('shirtcuff', 0.09, 0.098, 0.098), f @ trans(0, -FORE_L + 0.07, 0),
                                   st['cuffs']))
            if st.get('hands'):
                items.append(_mesh(_limb_geo('cuffL', 0.14, 0.1 * pf + 0.01, 0.1 * pf + 0.01), f @ trans(0, -FORE_L + 0.1, 0),
                                   hands))
            if st.get('parka'):
                items.append(_mesh(_loft(('furcuff',), [(-0.08, 0.15 * pf, 0.15 * pf), (0.08, 0.15 * pf, 0.15 * pf)],
                                         shape=('rib', 14, 0.8)), f @ trans(0, -FORE_L + 0.2, 0), st['parka']['fur']))
        else:
            bk = float(st.get('brawn', 1.0))     # twitch film: thick bare arms (biker)
            items.append(_mesh(_limb_geo('upper', UPPER_L, 0.13, 0.105, k=bk, top=0.0), a, skin))
            items.append(_mesh(_limb_geo('sleeve', UPPER_L * sl + 0.02, 0.17, 0.155, k=bk, top=0.02), a, shirt))
            items.append(_mesh(_limb_geo('fore', FORE_L + 0.04, 0.1, 0.08, k=bk, top=0.05), f, skin))
            if st.get('wristband') and sd == 'l':
                items.append(_mesh(_limb_geo('band', 0.06, 0.092, 0.092), f @ trans(0, -FORE_L + 0.12, 0),
                                   st['wristband']))
        if st.get('pad'):
            items.append(_mesh(_loft(('pad',), [(-0.1, 0.19, 0.2), (0.06, 0.2, 0.21), (0.12, 0.12, 0.13)],
                                     shape=('ngon', 6)), a @ trans(0, -0.02, 0), st['pad']))
        hk = (1.15 if st.get('hands') else 1.0) * float(st.get('brawn', 1.0))
        hv = p.get('hand_' + sd)
        if hv == 'thumb':
            items += _thumb_fist(h, U, hands, hk, sd)
        elif hv == 'fist':
            items.append(_mesh(_fist_geo(hk), h, hands))
        else:
            items.append(_mesh(_hand_geo(hk), h, hands))
        if p.get('handcuffs') and sd == 'r':     # heist film: steel cuffs on both wrists + chain
            items += _hs_cuffs(p)
        prop = p.get('prop_' + sd)
        if prop:
            import avatar
            pit = avatar._held_prop(prop, hand_matrix(st, p, sd))
            prop_ids.update(id(x) for x in pit)
            items.extend(pit)
    # head
    hm = U @ _head_local(p)
    ht = max(0.0, min(1.0, float(p.get('head_tint', 0.0) or 0.0)))
    hskin = tuple(int(a + (b - a) * ht) for a, b in zip(skin, HEAD_RED)) if ht > 0 else skin
    if p.get('choke_k'):
        hskin = _ck_skin(hskin, p)
    head_i0 = len(items)
    items.append(_mesh(_head_geo(), hm, mask or hskin))
    hat = st.get('hat')
    plane = HOOD_Z + 0.002 if (hat and hat[0] == 'hood') else None
    items += _face_items(st, p, hm, plane)
    if not (mask or _hs_mask_up(st, p)):
        items += _hair_items(st, hm, p['_hs'])
    items += _fz_head_extras(st, p, hm, hskin)
    if _tw_any(p) or _tw_style(st) or _ALIAS.get(p['face'], p['face']) == 'scrunch':
        items += _tw_head_extras(st, p, hm, hskin)
    if _ck_any(st, p):
        items += _ck_head_extras(st, p, hm, hskin, U)
    if _hs_any(st, p):
        items += _hs_head_extras(st, p, hm, hskin, U, mask)
    if _hr_any(st, p):
        items += _hr_extras(st, p, hm, hskin, U, R)
    if float(p.get('head_flash') or 0.0) > 0:
        items = items[:head_i0] + _fz_flash(items[head_i0:], st, p, hm)
    glow = float(p.get('glow', 0.0) or 0.0)
    if glow > 0:
        import avatar
        for it in items:
            if it.get('kind') != 'quad':
                it['emit'] = max(float(it.get('emit', 0.0)), 0.3 * glow)
        c = _pt(U, 0, 3.2, -0.6)
        size = (6.5 + 2.0 * glow) * p['_s']
        items.append({'kind': 'quad', 'size': (size, size), 'img': avatar._glow_img(), 'tex_key': ('avatar_glow',),
                      'm': trans(*c), 'billboard': True, 'blend': 'add', 'unlit': True,
                      'alpha': min(1.0, 0.85 * glow), 'cast': False, 'emit': 1.0})
    ds = round(max(0.0, min(1.0, float(p.get('desat', 0.0) or 0.0))) * 16) / 16
    if ds > 0:
        import avatar
        items = [it if (id(it) in prop_ids or it.get('blend') == 'add') else avatar._desat_item(it, ds) for it in items]
    fr = max(0.0, min(1.0, float(p.get('frost', 0.0) or 0.0)))
    if fr > 0:
        items = [it if (id(it) in prop_ids or it.get('blend') == 'add') else _frost_item(it, fr) for it in items]
    ic = max(0.0, min(1.0, float(p.get('ice', 0.0) or 0.0)))
    if ic > 0:
        items = _fz_ice(items, prop_ids, st, p, ic)
    return items


HEAD_RED = (236, 44, 40)
ICE = (198, 232, 252)


def _frost_item(it, k):
    c = it.get('color')
    if c is None:
        return it
    it = dict(it)
    a = 0.22 * k if tuple(c[:3]) == INK else 0.62 * k
    it['color'] = tuple(int(v + (w - v) * a) for v, w in zip(c[:3], ICE))
    return it


def _thumb_fist(h, U, col, hk, side):
    """Unmistakable thumbs-up: chunky faceted fist, 4 curled-finger rolls on the distal face (they face the
    camera when the forearm points at it), short thick thumb off the upper inner corner pointing body-up."""
    Hr = _rigid(h)
    a = -Hr[:3, 1]                                  # distal: out of the fist, away from the elbow
    up = U[:3, 1] / np.linalg.norm(U[:3, 1])
    u = up - a * np.dot(up, a)
    if np.linalg.norm(u) < 0.2:
        u = Hr[:3, 2] - a * np.dot(Hr[:3, 2], a)
    u /= np.linalg.norm(u)
    w = np.cross(u, a)
    body_x = U[:3, 0] / np.linalg.norm(U[:3, 0])
    sgn = 1.0 if side == 'r' else -1.0
    if np.dot(w, body_x) * sgn > 0:                 # w points toward the body midline (thumb side)
        w = -w
    k = 1.22 * hk
    c = Hr[:3, 3] + a * (-0.05 * k) + Hr[:3, 1] * 0.0
    B = np.eye(4)
    B[:3, 0], B[:3, 1], B[:3, 2], B[:3, 3] = -w * sgn * sgn, u, a, c
    if np.linalg.det(B[:3, :3]) < 0:
        B[:3, 0] = -B[:3, 0]
    S = scale_m(k)
    out = [_mesh(_loft(('tfist',), [(-0.1, 0.07, 0.085), (-0.075, 0.09, 0.11), (0.07, 0.09, 0.11),
                                    (0.095, 0.072, 0.088)], shape=('oct', 0.6, 0.6)), B @ S, col)]
    roll = _loft(('troll',), [(-0.082, 0.034, 0.034), (0.082, 0.034, 0.034)], shape=('ngon', 6))
    kn = _shade(col, 0.9)
    for i, y in enumerate((-0.072, -0.026, 0.02, 0.064)):
        out.append(_mesh(roll, B @ S @ trans(-0.004, y, 0.1) @ rot_z(90), kn if i % 2 else col))
    tdir = np.array([0.0, 1.0, 0.0]) * 0.94 + np.array([-1.0, 0.0, 0.0]) * 0.34   # up, slightly outward
    wx = np.dot(B[:3, 0], -w)                       # local x of the thumb side
    tdir[0] *= -np.sign(wx) if wx != 0 else 1.0
    tdir /= np.linalg.norm(tdir)
    base = np.array([0.055 * np.sign(wx if wx else 1.0), 0.07, 0.03])
    T4 = np.eye(4)
    yv = -tdir
    xv = np.cross(yv, [0.0, 0.0, 1.0]); xv /= np.linalg.norm(xv)
    T4[:3, 0], T4[:3, 1], T4[:3, 2], T4[:3, 3] = xv, yv, np.cross(xv, yv), base
    out.append(_mesh(_limb_geo('tthumb', 0.15, 0.05, 0.043, n=6, top=0.0), B @ S @ T4, col))
    out.append(_mesh(_ico(), B @ S @ trans(*(base + tdir * 0.15)) @ scale_m(0.045), col))
    return out


def _fist_geo(k=1.0):
    return _loft(('fist', k), [(0.02, 0.055 * k, 0.08 * k), (-0.07, 0.075 * k, 0.105 * k),
                               (-0.19, 0.072 * k, 0.1 * k), (-0.24, 0.045 * k, 0.065 * k)], shape=('ngon', 6))


_TORSO_FZ = ([2.44, 2.9, 3.4, 3.76, 3.96, 4.07], [0.225, 0.235, 0.255, 0.265, 0.24, 0.15])


def _panel_geo(key, poly, dz=0.012, th=0.014, kz=1.0):
    """Thin slab following the torso front: poly = convex [(x, y)] in the upper-body frame."""
    g = _GEO.get(('panel', key, kz))
    if g is not None:
        return g
    zf = lambda y: float(np.interp(y, _TORSO_FZ[0], _TORSO_FZ[1])) * kz
    n = len(poly)
    V = [(x, y, zf(y) + dz) for x, y in poly] + [(x, y, zf(y) + dz - th) for x, y in poly]
    F = [list(range(n)), list(range(n, 2 * n))] + [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    g = _orient(('panel', key, kz), V, F)
    _GEO[('panel', key, kz)] = g
    return g


def _outfit_items(st, U, R):
    """Suit V (white shirt, tie, lapels, buttons), hi-vis vest, lab-coat pocket/badge, pearl necklace."""
    out = []
    su = st.get('suit')
    if su:
        out.append(_mesh(_panel_geo('vshirt', [(-0.15, 3.98), (0.15, 3.98), (0.0, 3.3)]), U, su['shirt']))
        out.append(_mesh(_panel_geo('knot', [(-0.04, 3.93), (0.04, 3.93), (0.03, 3.85), (-0.03, 3.85)], dz=0.03),
                         U, su['tie']))
        out.append(_mesh(_panel_geo('tie', [(-0.03, 3.86), (0.03, 3.86), (0.05, 3.5), (0.0, 3.42), (-0.05, 3.5)],
                                    dz=0.028), U, su['tie']))
        for sx in (-1, 1):
            out.append(_mesh(_panel_geo(('collar', sx), [(sx * 0.02, 3.98), (sx * 0.15, 3.98), (sx * 0.1, 3.86)]
                                        [::sx], dz=0.024), U, su['shirt']))
            out.append(_mesh(_panel_geo(('lapel', sx), [(sx * 0.15, 3.99), (sx * 0.23, 3.97), (sx * 0.02, 3.24),
                                                        (sx * 0.0, 3.29)][::sx], dz=0.02), U, su['lapel']))
        for y in (3.14, 2.92):
            out.append(_mesh(_disc_geo(), U @ trans(0.03, y, float(np.interp(y, *_TORSO_FZ)) + 0.012)
                             @ scale_m(0.03, 0.03, 0.01), (14, 14, 16)))
    v = st.get('vest')
    if v:
        vc, sc = v['color'], v['stripe']
        rings = [(2.5, 0.41, 0.25), (2.9, 0.418, 0.252), (3.4, 0.478, 0.272), (3.76, 0.52, 0.282), (3.93, 0.5, 0.25)]
        out.append(_mesh(_loft(('vest',), rings, shape=('oct', 0.62, 0.6)), U, vc))
        for y in (2.72, 3.02):
            out.append(_mesh(_loft(('vband', y), [(y - 0.05, 0.43, 0.262), (y + 0.05, 0.435, 0.264)],
                                   shape=('oct', 0.62, 0.6)), U, sc, emit=0.25))
        out.append(_mesh(_panel_geo('vestv', [(-0.13, 3.97), (0.13, 3.97), (0.0, 3.6)], dz=0.03),
                         U, st.get('shirt', (90, 90, 100))))
        for sx in (-1, 1):
            out.append(_mesh(_panel_geo(('vstripe', sx), [(sx * 0.17, 3.95), (sx * 0.25, 3.95), (sx * 0.25, 3.07),
                                                          (sx * 0.17, 3.07)][::sx], dz=0.03), U, sc, emit=0.25))
            out.append(_flat(U @ trans(sx * 0.21, 3.5, -0.29), (0.08, 0.9, 0.02), sc, emit=0.25))
    if st.get('coat'):
        out.append(_mesh(_panel_geo('pocket', [(0.14, 3.6), (0.3, 3.6), (0.3, 3.42), (0.14, 3.42)], dz=0.02),
                         U, _shade(st['coat'], 0.86)))
        out.append(_flat(U @ trans(0.19, 3.64, 0.29), (0.025, 0.14, 0.025), (30, 60, 160)))
    if st.get('badge'):
        out.append(_mesh(_panel_geo('badge', [(-0.3, 3.62), (-0.14, 3.62), (-0.14, 3.42), (-0.3, 3.42)], dz=0.024),
                         U, st['badge']))
        out.append(_mesh(_panel_geo('badge2', [(-0.28, 3.52), (-0.16, 3.52), (-0.16, 3.46), (-0.28, 3.46)], dz=0.03),
                         U, (250, 250, 250)))
    out += _fz_outfit_items(st, U, R)
    if st.get('apron') or st.get('robe') or st.get('boxers'):
        out += _lg_outfit_items(st, U, R)
    if st.get('leather') or st.get('trench') or st.get('sash'):
        out += _tw_outfit_items(st, U, R)
    if any(st.get(k) for k in _CK_OUTFIT):
        out += _ck_outfit_items(st, U, R)
    if any(st.get(k) for k in _HS_OUTFIT):
        out += _hs_outfit_items(st, U, R)
    if any(st.get(k) for k in _HR_OUTFIT):
        out += _hr_outfit_items(st, U, R)
    if st.get('necklace'):
        for i in range(9):
            a = math.radians(-60 + i * 15)
            x, y = 0.17 * math.sin(a), 3.93 - 0.13 * math.cos(a)
            out.append(_mesh(_ico(), U @ trans(x, y, float(np.interp(y, *_TORSO_FZ)) + 0.02) @ scale_m(0.03),
                             st['necklace']))
    return out


# ----------------------------------------------------------------- pose helpers
def _with(pose, **kw):
    p = dict(pose or {})
    p.update(kw)
    return p


def walk(pose=None, t=0.0, speed=1.1, amp=1.0):
    """Walk: legs +-26 with a knee flick on the back-swing, arms opposite +-20 with soft elbows, small bounce."""
    a = 2 * math.pi * speed * t
    s = math.sin(a)
    base = dict(pose or {})
    return _with(base, leg_l=(26 * amp * s, 0), leg_r=(-26 * amp * s, 0),
                 knee_l=8 + 26 * amp * max(0.0, -math.cos(a)), knee_r=8 + 26 * amp * max(0.0, math.cos(a)),
                 arm_l=(-20 * amp * s, 6), arm_r=(20 * amp * s, 6), elbow_l=14, elbow_r=14,
                 lift=float(base.get('lift', 0.0)) + 0.06 * amp * abs(s))


def run(pose=None, t=0.0, speed=1.6):
    """Cartoon run: big leg swings with high back-kicks, pumping bent arms, forward lean."""
    a = 2 * math.pi * speed * t
    s = math.sin(a)
    base = dict(pose or {})
    return _with(base, leg_l=(44 * s, 0), leg_r=(-44 * s, 0),
                 knee_l=20 + 60 * max(0.0, -math.cos(a)), knee_r=20 + 60 * max(0.0, math.cos(a)),
                 arm_l=(-50 * s, 8), arm_r=(50 * s, 8), elbow_l=80, elbow_r=80, bend=10,
                 lift=float(base.get('lift', 0.0)) + 0.14 * abs(s))


def flail(pose=None, t=0.0, speed=1.6):
    a = 2 * math.pi * speed * t
    return _with(pose, arm_r=(90 + 85 * math.sin(a), 30 + 20 * math.cos(a)),
                 arm_l=(90 + 85 * math.sin(a + math.pi), 30 + 20 * math.cos(a + 1.0)),
                 elbow_l=30 + 30 * math.sin(a * 2), elbow_r=30 - 30 * math.sin(a * 2),
                 leg_r=(28 * math.sin(a * 1.3), 10), leg_l=(28 * math.sin(a * 1.3 + math.pi), 10),
                 knee_l=30, knee_r=30, head_yaw=8 * math.sin(a * 0.9), roll=6 * math.sin(a * 0.5))


def wave(pose=None, t=0.0, side='r', speed=2.2):
    sw = 22 * math.sin(2 * math.pi * speed * t)
    return _with(pose, **{'arm_' + side: (150, 20 + sw * 0.4), 'elbow_' + side: 40 + sw})


def shrug(pose=None, k=1.0):
    return _with(pose, arm_l=(10 * k, 22 * k), arm_r=(10 * k, 22 * k), elbow_l=70 * k, elbow_r=70 * k,
                 head_pitch=-4 * k)


def float_idle(pose=None, t=0.0):
    ph = 2 * math.pi * 0.5 * t
    base = dict(pose or {})
    return _with(base, lift=float(base.get('lift', 0.0)) + 0.15 * math.sin(ph),
                 roll=float(base.get('roll', 0.0)) + 2.0 * math.sin(ph * 0.7 + 1.0),
                 arm_l=(4, 10 + 3 * math.sin(ph + 0.5)), arm_r=(4, 10 + 3 * math.sin(ph + 1.7)),
                 leg_l=(4 + 3 * math.sin(ph + 0.3), 3), leg_r=(-2 + 3 * math.sin(ph + 2.0), 3),
                 knee_l=6, knee_r=10)


def float_pose(pose=None, t=0.0):
    """Floating upright, arms hanging straight at the sides (palms in), feet slightly pointed (S09)."""
    return float_idle(_with(pose), t)


def freeze(pose=None, k=1.0, mouth=None):
    kw = dict(face='shocked', desat=float(k))
    if mouth is not None:
        kw['mouth'] = mouth
    return _with(pose, **kw)


def plank(pose=None, pitch=90, roll=0, y=None, center=None):
    """STIFF AS A BOARD: arms pinned to the sides, legs straight together, no bend (avatar.plank semantics).
    pitch +90 face down, -90 face up; center=(x,y,z) pivots about the body middle (mid-air / carried)."""
    kw = dict(pitch=float(pitch), roll=float(roll), bend=0.0, head_pitch=0.0, head_yaw=0.0,
              arm_l=(0.0, 2.0), arm_r=(0.0, 2.0), leg_l=(0.0, 0.0), leg_r=(0.0, 0.0),
              elbow_l=0.0, elbow_r=0.0, knee_l=0.0, knee_r=0.0, squash=1.0)
    if center is not None:
        kw.update(pivot=(0.0, PLANK_C, 0.0), pos=tuple(float(v) for v in center), ground=False)
    elif y is not None:
        px, _py, pz = (pose or {}).get('pos', (0.0, 0.0, 0.0))
        kw.update(pivot=(0.0, PLANK_C, 0.0), pos=(float(px), float(y), float(pz)), ground=True)
    return _with(pose, **kw)


def sit(pose=None, seat_y=1.45):
    """Seated on a bench whose top is at world height seat_y: thighs forward on the seat, knees bent 90 so the
    shins hang down, hands resting on the thighs. pos x/z = seat point under the hips."""
    px, _py, pz = (pose or {}).get('pos', (0.0, 0.0, 0.0))
    return _with(pose, leg_l=(88, 4), leg_r=(88, 4), knee_l=88, knee_r=88, arm_l=(32, 2), arm_r=(32, 2),
                 elbow_l=34, elbow_r=34, bend=-3.0, pitch=0.0, roll=0.0, pivot=(0.0, SEAT_Y, 0.0),
                 pos=(float(px), float(seat_y) + 0.02, float(pz)), ground=False)


def tip_over(pose=None, k=0.0, seat_y=1.45, side='r'):
    """Seated person goes rigid and tips sideways onto the bench (k 0..1), keeping the sitting shape."""
    k = max(0.0, min(1.0, float(k)))
    s = 1.0 if side == 'r' else -1.0
    base = sit(pose, seat_y)
    px, py, pz = base['pos']
    yaw = math.radians(float(base.get('yaw', 0.0)))
    off = (s * 0.45 * math.cos(yaw), -s * 0.45 * math.sin(yaw))
    return _with(base, roll=-s * 90.0 * k, pivot=(s * 0.45, SEAT_Y, 0.0),
                 pos=(px + off[0], float(seat_y), pz + off[1]), ground=k > 0.02)


def surrender(pose=None, k=1.0):
    """Hands up: both upper arms out and raised, elbows bent so the forearms point up (palms forward)."""
    return _with(pose, arm_l=(90 * k, 70 * k), arm_r=(90 * k, 70 * k), elbow_l=95 * k, elbow_r=95 * k,
                 head_pitch=-4 * k)


def slap_forward(pose=None, k=1.0):
    """Both palms slapping forward at chest height (arms straight out, a touch inward)."""
    return _with(pose, arm_l=(84 * k, -8 * k), arm_r=(84 * k, -8 * k), elbow_l=6 * k, elbow_r=6 * k, bend=8 * k)


def push_cart(pose=None, t=0.0, speed=0.9):
    """Leaning into a cart handle at waist height: arms forward, elbows bent, small steps (walk legs)."""
    p = walk(pose, t, speed, 0.6)
    p.update(arm_l=(58, -4), arm_r=(58, -4), elbow_l=30, elbow_r=30, bend=14)
    return p


def _arm_aim(side, target):
    sign = -1.0 if side == 'l' else 1.0
    d = np.array(target, float) - np.array((SHOULDER_X * sign, SHOULDER_Y, 0.0))
    d /= (np.linalg.norm(d) + 1e-12)
    sd = math.degrees(math.asin(max(-1.0, min(1.0, sign * d[0]))))
    f = math.degrees(math.atan2(d[2], -d[1]))
    return (f, sd)


def point_at(pose=None, side='r', yaw=0.0, pitch=0.0):
    s = 1.0 if side == 'r' else -1.0
    yr, pr = math.radians(yaw), math.radians(pitch)
    dvec = np.array([math.sin(yr) * math.cos(pr), math.sin(pr), math.cos(yr) * math.cos(pr)])
    tgt = np.array((SHOULDER_X * s, SHOULDER_Y, 0.0)) + dvec * 3.0
    return _with(pose, head_yaw=0.55 * float(yaw), head_pitch=-0.35 * float(pitch),
                 **{'arm_' + side: _arm_aim(side, tgt), 'elbow_' + side: 0.0})


def hold_phone(pose=None, side='r', prop=True):
    p = _with(pose, head_pitch=24, **{'arm_' + side: (40, -10), 'elbow_' + side: 85})
    if prop and not (pose or {}).get('prop_' + side):
        p['prop_' + side] = {'name': 'phone', 'rot': (0, 90, 0), 'offset': (0, 0, 0.0)}
    return p


def hide_face(pose=None):
    return _with(pose, arm_l=(60, -18), arm_r=(60, -18), elbow_l=120, elbow_r=120, head_pitch=10, bend=8)


def crouch(pose=None, k=1.0):
    k = float(k)
    return _with(pose, leg_l=(70 * k, 8 * k), leg_r=(70 * k, 8 * k), knee_l=120 * k, knee_r=120 * k,
                 bend=30 * k, head_pitch=-24 * k, arm_l=(40 * k, -14 * k), arm_r=(40 * k, -14 * k),
                 elbow_l=50 * k, elbow_r=50 * k, ground=True)


def lie_back(pose=None):
    return _with(pose, pitch=-90, roll=0, arm_l=(0, 18), arm_r=(0, 18), leg_l=(0, 6), leg_r=(0, 6),
                 bend=0, head_pitch=0, ground=True)


def clap(pose=None, t=0.0, rate=2.2):
    o = abs(math.sin(math.pi * rate * t)) ** 0.7
    return _with(pose, arm_l=(60, -20 + 16 * o), arm_r=(60, -20 + 16 * o), elbow_l=60, elbow_r=60, head_pitch=-4)


def arms_crossed(pose=None):
    return _with(pose, arm_l=(30, -12), arm_r=(36, -14), elbow_l=110, elbow_r=104)


def hug_front(pose=None):
    return _with(pose, arm_l=(78, -6), arm_r=(78, -6), elbow_l=20, elbow_r=20)


def hoist_overhead(pose=None):
    return _with(pose, arm_l=(172, 12), arm_r=(172, 12), elbow_l=10, elbow_r=10, head_pitch=-12)


def carry_plank(pos, yaw=0.0, t=0.0, style_a='p2', style_b='p8', plank_style='cop', face_up=True,
                head_first=True, walk_speed=1.1, walking=True, plank_pose=None):
    """Two movers carrying a rigid body like a plank (see avatar.carry_plank). Returns (pose_a, pose_b,
    pose_plank)."""
    d = np.array([math.sin(math.radians(yaw)), 0.0, math.cos(math.radians(yaw))])
    x0 = np.array([float(v) for v in pos])
    sgn = 1.0 if head_first else -1.0
    lead = dict(arm_l=(-30, -14), arm_r=(-30, -14), elbow_l=0, elbow_r=0)
    trail = dict(arm_l=(50, -14), arm_r=(50, -14), elbow_l=10, elbow_r=10)
    REACH = 3.3

    def mover(sgn_pos, arms, phase):
        q = dict(pos=tuple(x0 + d * sgn_pos * REACH), yaw=float(yaw), face='excited')
        if walking:
            q = walk(q, t + phase, walk_speed, 0.8)
        q.update(arms)
        return q
    pa = mover(sgn, lead if head_first else trail, 0.0)
    pb = mover(-sgn, trail if head_first else lead, 0.5 / max(walk_speed, 1e-6))
    fy = float(np.mean([hand_matrix(s, q, sd)[1, 3] for s, q in ((style_a, pa), (style_b, pb)) for sd in 'lr']))
    c = x0.copy()
    c[1] = fy + 0.36
    hd = d * sgn
    pyaw = math.degrees(math.atan2(hd[0], hd[2]))
    pk = plank(None, pitch=-90 if face_up else 90, center=tuple(c))
    pk['yaw'] = pyaw + (180.0 if face_up else 0.0)
    pk = freeze(pk, 0.0) if plank_pose is None else _with(pk, **plank_pose)
    return pa, pb, pk


# =====================================================================================================================
# FREEZE FILM ADDITIONS (brain freeze). All backward compatible: every new key defaults to inert.
#   styles: cashier (gas-station polo + cap + name tag), parka1 / parka2 (orange / red puffy parkas, fur-trimmed
#       hoods, goggles), diplomat (navy suit + light-blue lanyard badge). Style keys: polo, nametag, lanyard,
#       parka{fur}, goggles; hats 'cap', 'parka_hood'.
#   pose keys: ice 0..1 (flash-frozen glossy cyan material, sweeps up from the feet; icicles at >= 0.8),
#       head_flash 0..1 (head goes bright cyan + glow), brow_icicles 0..1 (spikes pop off the brows),
#       tongue 0..1 (tongue length; face tongue_out defaults it to 1), jaw 0..1 (maw drop; jaw_unhinged -> 1).
#   faces: jaw_unhinged (angry \ / brows + huge dark maw, lower jaw dropped), tongue_out, eyes_wide.
#   landmarks: tongue_tip(style, pose), harness_point(style, pose), hand_upright(style, pose, side),
#       chug_frame(style, pose, k).
#   helpers: drink(pose, side, k, style), chug_overhead(pose, k, style), sit_throne(pose, seat_y),
#       dangle(pose, t, sway), shiver(pose, t, amp).  icicle_item(M, length, radius, color) one spiky cone.
# =====================================================================================================================
FZ_ICE_D = (40, 150, 222)
FZ_ICE_L = (190, 242, 255)
FZ_ICE_INK = (18, 52, 100)
FZ_FLASH = (140, 246, 255)
FZ_TONGUE = (236, 104, 128)
FZ_MAW = (58, 14, 22)


def _cashier():
    return {'name': 'cashier', 'skin': (226, 180, 140), 'hair': ('short', (60, 40, 30)), 'hat': ('cap', (200, 36, 36)),
            'shirt': (200, 36, 36), 'sleeve_len': 0.45, 'pants': (150, 128, 92), 'shoes': (40, 36, 34),
            'polo': (150, 24, 24), 'nametag': (250, 250, 246), 'belt': (40, 32, 28), 'face': 'deadpan',
            'cap_logo': (255, 206, 40), 'scale': 0.98}


def _parka(name, col, skin, hair, scale=1.0, lens=(60, 200, 235)):
    return {'name': name, 'skin': skin, 'hair': hair, 'hat': ('parka_hood', col), 'shirt': col, 'sleeve_len': 2.0,
            'pants': (52, 56, 70), 'shoes': (44, 36, 30), 'shoe_kind': 'boot', 'hands': (34, 34, 40), 'puff': 1.22,
            'parka': {'fur': (238, 228, 206), 'quilt': _shade(col, 0.8)}, 'goggles': lens, 'face': 'neutral',
            'scale': scale}


FREEZE = {
    'cashier': _cashier(),
    'parka1': _parka('parka1', (246, 122, 28), (226, 180, 140), ('short', (60, 40, 30)), 1.02),
    'parka2': _parka('parka2', (212, 38, 40), (170, 116, 80), ('short', (30, 24, 22)), 0.98, lens=(250, 170, 40)),
    'diplomat': _suit('diplomat', (232, 194, 166), ('side', (176, 176, 184)), tie=(40, 70, 140), scale=1.02,
                      shirt=(36, 44, 74), pants=(32, 38, 64), lanyard=(110, 184, 236), glasses=True, face='deadpan'),
}
FREEZE['diplomat']['suit'] = {'shirt': SHIRT_W, 'tie': (40, 70, 140), 'lapel': (48, 58, 94)}
PARKAS = ['parka1', 'parka2']
TOON_STYLES.update(FREEZE)


def _ease_back(k, s=2.2):
    k = max(0.0, min(1.0, float(k)))
    return 1 + (s + 1) * (k - 1) ** 3 + s * (k - 1) ** 2


def _lerp3(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


# ---------------------------------------------------------------- icicle: THE one spiky cone mesh
def _icicle_geo(seed=0):
    key = ('icicle', seed % 4)
    g = _GEO.get(key)
    if g is not None:
        return g
    rs = [(1.0, 0.86, 1.0, 0.92, 0.98, 0.84), (0.9, 1.0, 0.82, 1.0, 0.9, 0.96), (1.0, 0.8, 0.95, 0.88, 1.0, 0.9),
          (0.86, 1.0, 0.9, 0.96, 0.82, 1.0)][seed % 4]
    V = []
    for i in range(6):                         # base ring (y=0)
        a = 2 * math.pi * i / 6
        V.append((rs[i] * math.sin(a), 0.0, rs[i] * math.cos(a)))
    for i in range(6):                         # twisted mid ring (y=-0.42) -> crystalline facets
        a = 2 * math.pi * (i + 0.5) / 6
        V.append((0.52 * math.sin(a), -0.42, 0.52 * math.cos(a)))
    V.append((0.0, -1.0, 0.0))
    F = [list(range(6))]
    for i in range(6):
        j = (i + 1) % 6
        F.append([i, j, 6 + i])
        F.append([j, 6 + j, 6 + i])
        F.append([6 + i, 6 + j, 12])
    g = _orient(key, V, F)
    _GEO[key] = g
    return g


def _frame_y(Y, ref=(0.0, 0.0, 1.0)):
    Y = np.asarray(Y, float)
    Y = Y / (np.linalg.norm(Y) + 1e-12)
    r = np.asarray(ref, float)
    if abs(np.dot(r, Y)) > 0.92:
        r = np.array([1.0, 0.0, 0.0])
    X = np.cross(Y, r)
    X /= np.linalg.norm(X)
    Z = np.cross(X, Y)
    R = np.eye(4)
    R[:3, 0], R[:3, 1], R[:3, 2] = X, Y, Z
    return R


def icicle_item(M, length=1.0, radius=0.2, color=FZ_ICE_L, seed=0, **kw):
    """One faceted icicle: base centre at M's origin, pointing along M's -Y, length/radius in M units."""
    kw.setdefault('emit', 0.22)
    return _mesh(_icicle_geo(seed), M @ scale_m(radius, length, radius), color, **kw)


def _icicle_dir(F, base, d, length, radius, color=FZ_ICE_L, seed=0, **kw):
    """Icicle in frame F (any 4x4) at local point base pointing along local direction d."""
    return icicle_item(F @ trans(*base) @ _frame_y(-np.asarray(d, float)), length, radius, color, seed, **kw)


# ---------------------------------------------------------------- face pieces
def _fz_jaw(p):
    j = p.get('jaw')
    if j is None:
        j = 1.0 if _ALIAS.get(p['face'], p['face']) == 'jaw_unhinged' else 0.0
    return max(0.0, min(1.2, float(j)))


def _fz_maw_box(j):
    yt = MOUTH_Y + 0.07
    yb = MOUTH_Y - 0.05 - 0.32 * j
    return yt, yb


def _fz_mouth(mk, p, place, ink, nk):
    out = []
    disc = _disc_geo()

    def L(x, y, z, roll=0.0):
        return place(x, y, z - _front_z(y) - 0.004, roll)
    if mk == 'maw':
        j = _fz_jaw(p)
        yt, yb = _fz_maw_box(j)
        yc, hh = (yt + yb) / 2, (yt - yb) / 2
        hw = 0.135 + 0.03 * j
        zf = _front_z(yt) + 0.012
        out.append(_mesh(disc, L(0, yc, zf) @ scale_m(hw + 0.018, hh + 0.016, 0.01), ink, **nk))
        out.append(_mesh(disc, L(0, yc, zf + 0.006) @ scale_m(hw, hh, 0.01), FZ_MAW, unlit=True, **nk))
        out.append(_mesh(disc, L(0, yc + hh * 0.2, zf + 0.01) @ scale_m(hw * 0.62, hh * 0.55, 0.01), (14, 4, 8),
                         unlit=True, **nk))
        out.append(_mesh(disc, L(0, yb + hh * 0.42, zf + 0.014) @ scale_m(hw * 0.7, hh * 0.3, 0.01), (196, 70, 92),
                         **nk))                                               # tongue lump in the bottom
        for i in range(-2, 3):                                               # blocky upper teeth
            out.append(_flat(L(i * 0.046, yt - 0.03, zf + 0.018), (0.038, 0.05, 0.012), TEETH, unlit=True, **nk))
        for i in (-1, 0, 1):
            out.append(_flat(L(i * 0.05, yb + 0.03, zf + 0.018), (0.04, 0.04, 0.012), TEETH, unlit=True, **nk))
    else:                                                                    # tongue_out: open O around the tongue
        y = MOUTH_Y - 0.02
        zf = _front_z(y) + 0.008
        out.append(_mesh(disc, L(0, y, zf) @ scale_m(0.075, 0.06, 0.01), ink, **nk))
        out.append(_mesh(disc, L(0, y, zf + 0.005) @ scale_m(0.06, 0.046, 0.01), FZ_MAW, unlit=True, **nk))
    return out


def tongue_len(p):
    t = p.get('tongue')
    if t is None:
        t = 1.0 if _ALIAS.get(p['face'], p['face']) == 'tongue_out' else 0.0
    return 0.62 * max(0.0, min(1.0, float(t)))


def _fz_head_extras(st, p, hm, skin):
    out = []
    expr = _ALIAS.get(p['face'], p['face'])
    # lower jaw for the maw
    if expr == 'jaw_unhinged' or p.get('jaw') is not None:
        j = _fz_jaw(p)
        if j > 0.02:
            yt, yb = _fz_maw_box(j)
            zf = _front_z(yt)
            out.append(_mesh(_loft(('fzjaw',), [(-0.06, 0.15, 0.1), (0.05, 0.2, 0.13)], shape=('oct', 0.6, 0.6)),
                             hm @ trans(0, yb - 0.03, zf - 0.1), skin))
            out.append(_flat(hm @ trans(0, (yt + yb) / 2 - 0.02, zf - 0.13), (0.3, yt - yb + 0.04, 0.2), FZ_MAW))
            for s in (-1, 1):                                       # cheek straps holding the jaw on
                out.append(_flat(hm @ trans(s * 0.17, (yt + yb) / 2 - 0.04, zf - 0.11) @ rot_z(s * 6),
                                 (0.06, yt - yb + 0.02, 0.18), skin))
    # tongue
    tl = tongue_len(p)
    if tl > 0.01:
        y0 = MOUTH_Y - 0.03
        T0 = hm @ trans(0, y0, _front_z(y0) - 0.02) @ rot_x(90)
        Lr = round(tl, 3)
        out.append(_mesh(_loft(('fztongue', Lr), [(0.0, 0.075, 0.042), (Lr * 0.4, 0.09, 0.048), (Lr * 0.85, 0.082, 0.042),
                                                 (Lr + 0.02, 0.05, 0.026)], shape=('oct', 0.6, 0.55)), T0, FZ_TONGUE))
        out.append(_flat(T0 @ trans(0, Lr * 0.55 + 0.03, -0.033), (0.012, Lr * 0.8, 0.006), (196, 70, 92)))
    # brow icicles
    bi = max(0.0, min(1.0, float(p.get('brow_icicles') or 0.0)))
    if bi > 0.0:
        ew, eh, edy, (bl, al, br, ar), mk, mw = _FACE.get(expr, _FACE['neutral'])
        g = _ease_back(bi)
        for s, dy, ang in ((-1, bl, al), (1, br, ar)):
            bx, by = s * (EYE_X + 0.004), BROW_Y + dy + edy * 0.5
            zb = _front_z(by) + 0.03
            a = math.radians(s * ang)
            for i, (u, d, L) in enumerate(((-0.9, (s * 0.35, 1.0, 0.55), 0.12), (0.0, (s * 0.15, 1.0, 0.8), 0.18),
                                           (0.9, (s * 0.9, 0.8, 0.45), 0.14))):
                x = bx + s * u * 0.04 * math.cos(a)
                y = by + s * u * 0.04 * math.sin(a)
                out.append(_icicle_dir(hm, (x, y, zb), d, L * g, 0.026 * min(1.0, g + 0.3), seed=i + (s > 0) * 3,
                                       cast=False))
            for i, u in enumerate((-0.5, 0.5)):                     # small hanging drips under the brow
                out.append(_icicle_dir(hm, (bx + u * 0.05, by - 0.012, zb - 0.004), (0, -1, 0.25), 0.05 * g, 0.012,
                                       seed=i, cast=False))
    return out


def tongue_tip(style, pose=None):
    """World point at the tip of the stuck-out tongue (face tongue_out or pose 'tongue')."""
    st, p = _resolve(style, pose)
    hm = _root(p) @ _upper(p) @ _head_local(p)
    y0 = MOUTH_Y - 0.03
    return _pt(hm, 0, y0, _front_z(y0) - 0.02 + tongue_len(p) + 0.02)


def _fz_flash(items, st, p, hm):
    k = max(0.0, min(1.0, float(p.get('head_flash') or 0.0)))
    out = []
    for it in items:
        c = it.get('color')
        if c is None or tuple(c[:3]) == INK or it.get('blend') == 'add':
            out.append(it)
            continue
        it = dict(it)
        it['color'] = _lerp3(c, FZ_FLASH, k ** 0.5)
        it['emit'] = max(float(it.get('emit', 0.0)), 0.85 * k)
        out.append(it)
    import props as _P
    c = _pt(hm, 0, 0.02, 0.05)
    hs = 0.82 * HEAD_K * p['_s'] * p['_hs']
    out.append({'kind': 'quad', 'billboard': True, 'pos': c, 'size': (hs * 2.3 * (0.6 + 0.4 * k),) * 2,
                'img': _P._radial('glow', (80, 220, 255)), 'tex_key': ('fxss_glow', (80, 220, 255)), 'unlit': True,
                'cast': False, 'emit': 1.0, 'alpha': 0.6 * k, 'blend': 'add'})
    return out


# ---------------------------------------------------------------- hats: cap, parka hood (+ fur ring, goggles)
HOOD_C = (0.0, 0.02, -0.05)
HOOD_R = (0.41, 0.53, 0.43)
HOOD_A0 = 54.0                               # half-angle (deg) of the face opening around +Z


def _hood_pt(alpha, beta, k=1.0):
    a, b = math.radians(alpha), math.radians(beta)
    d = (math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a))
    return (HOOD_C[0] + HOOD_R[0] * k * d[0], HOOD_C[1] + HOOD_R[1] * k * d[1], HOOD_C[2] + HOOD_R[2] * k * d[2])


def _parka_hood_geo():
    g = _GEO.get('fzhood')
    if g is not None:
        return g
    al = [HOOD_A0 + (180 - HOOD_A0) * i / 6 for i in range(6)]      # stop short of the back pole (cap it)
    nb = 12
    V = []
    for k in (1.0, 0.9):
        for a in al:
            for j in range(nb):
                V.append(_hood_pt(a, 360.0 * j / nb + 15, k))
    pole_o = len(V); V.append(_hood_pt(180, 0, 1.0))
    pole_i = len(V); V.append(_hood_pt(180, 0, 0.9))
    na = len(al)
    idx = lambda s, i, j: s * na * nb + i * nb + (j % nb)
    F, W = [], []
    for s in (0, 1):
        for i in range(na - 1):
            for j in range(nb):
                F.append([idx(s, i, j), idx(s, i, j + 1), idx(s, i + 1, j + 1), idx(s, i + 1, j)])
                W.append(s)
        for j in range(nb):
            F.append([idx(s, na - 1, j), idx(s, na - 1, j + 1), pole_o if s == 0 else pole_i])
            W.append(s)
    for j in range(nb):                                             # rim
        F.append([idx(0, 0, j), idx(0, 0, j + 1), idx(1, 0, j + 1), idx(1, 0, j)])
        W.append(2)
    Vn = np.asarray(V, float)
    C = np.asarray(HOOD_C)
    out = []
    for f, w in zip(F, W):
        P = Vn[f]
        nrm = np.zeros(3)
        for q in range(1, len(f) - 1):
            nrm += np.cross(P[q] - P[0], P[q + 1] - P[0])
        c = P.mean(axis=0) - C
        want = c if w == 0 else (-c if w == 1 else np.array([0.0, 0.0, 1.0]))
        out.append(list(f) if np.dot(nrm, want) > 0 else list(f[::-1]))
    g = ('fzhood', Vn, out)
    _GEO['fzhood'] = g
    return g


def _fz_hat_items(st, hm, kind, col):
    out = []
    if kind == 'cap':
        if st.get('hair'):
            out.append(_mesh(_hair_cap_geo(1.03, 0.2, -0.14, 'under'), hm, st['hair'][1]))
        out.append(_mesh(_loft(('fzcap',), [(0.16, 0.315, 0.335, 0, -0.01, 0.03), (0.36, 0.305, 0.325, 0, -0.01),
                                            (0.49, 0.21, 0.23, 0, -0.01), (0.55, 0.07, 0.08, 0, -0.01)],
                               shape=('ngon', 10)), hm, col))
        out.append(_mesh(_loft(('fzbrim',), [(-0.022, 0.22, 0.19), (0.022, 0.21, 0.18)], shape=('oct', 0.7, 0.5)),
                         hm @ trans(0, 0.205, 0.37) @ rot_x(16), _shade(col, 0.82)))
        out.append(_mesh(_ico(), hm @ trans(0, 0.555, -0.01) @ scale_m(0.035), _shade(col, 0.8)))
        if st.get('cap_logo'):
            out.append(_flat(hm @ trans(0, 0.37, 0.318) @ rot_x(-22), (0.13, 0.08, 0.012), st['cap_logo'], emit=0.15))
    else:                                                       # puffy parka hood, fur ring round the face, goggles
        out.append(_mesh(_parka_hood_geo(), hm, col))
        fur = (st.get('parka') or {}).get('fur', (238, 228, 206))
        n = 22
        for i in range(n):
            b = 360.0 * i / n
            q = _hood_pt(HOOD_A0 + 1, b, 1.02)
            out.append(_mesh(_ico(), hm @ trans(*q) @ rot_y(31 * i) @ rot_x(17 * i) @ scale_m(0.08, 0.08, 0.06),
                             fur if i % 2 else _shade(fur, 0.92)))
        out.append(_mesh(_loft(('fzcollar',), [(-0.08, 0.3, 0.3), (0.08, 0.32, 0.31)], shape=('ngon', 9)),
                         hm @ trans(0, -0.5, -0.06), col))
        lens = st.get('goggles')
        if lens:
            G = hm @ trans(0, 0.4, 0.235) @ rot_x(-28)
            out.append(_flat(G @ trans(0, 0, -0.01), (0.46, 0.06, 0.03), (30, 30, 34)))
            for s in (-1, 1):
                out.append(_mesh(_loft(('fzgogf',), [(-0.025, 0.1, 0.07), (0.025, 0.1, 0.07)], shape=('oct', 0.7, 0.6)),
                                 G @ trans(s * 0.1, 0, 0.02) @ rot_x(90), (40, 40, 46)))
                out.append(_flat(G @ trans(s * 0.1, 0, 0.05), (0.16, 0.1, 0.012), lens, emit=0.35))
                out.append(_flat(G @ trans(s * 0.1 - 0.03, 0.015, 0.058) @ rot_z(30), (0.05, 0.012, 0.004),
                                 (255, 255, 255), unlit=True))
    return out


# ---------------------------------------------------------------- outfits: polo, name tag, lanyard, parka quilting
def _fz_outfit_items(st, U, R):
    out = []
    pc = st.get('polo')
    if pc:
        for sx in (-1, 1):
            out.append(_mesh(_panel_geo(('polocol', sx), [(sx * 0.03, 4.0), (sx * 0.2, 3.99), (sx * 0.12, 3.8)][::sx],
                                        dz=0.03), U, pc))
        out.append(_mesh(_panel_geo('placket', [(-0.035, 3.94), (0.035, 3.94), (0.035, 3.62), (-0.035, 3.62)], dz=0.02),
                         U, pc))
        for y in (3.86, 3.72):
            out.append(_mesh(_disc_geo(), U @ trans(0, y, float(np.interp(y, *_TORSO_FZ)) + 0.035)
                             @ scale_m(0.02, 0.02, 0.01), (240, 240, 236)))
    if st.get('nametag'):
        out.append(_mesh(_panel_geo('ntag', [(-0.36, 3.66), (-0.12, 3.66), (-0.12, 3.5), (-0.36, 3.5)], dz=0.026),
                         U, st['nametag']))
        out.append(_mesh(_panel_geo('ntag2', [(-0.33, 3.6), (-0.15, 3.6), (-0.15, 3.58), (-0.33, 3.58)], dz=0.032),
                         U, (200, 36, 36)))
        out.append(_mesh(_panel_geo('ntag3', [(-0.32, 3.55), (-0.19, 3.55), (-0.19, 3.53), (-0.32, 3.53)], dz=0.032),
                         U, (40, 40, 44)))
    ly = st.get('lanyard')
    if ly:
        for sx in (-1, 1):
            out.append(_mesh(_panel_geo(('lany', sx), [(sx * 0.21, 3.98), (sx * 0.15, 3.98), (sx * 0.015, 3.36),
                                                       (sx * 0.06, 3.36)][::sx], dz=0.036), U, ly))
        out.append(_mesh(_panel_geo('lbadge', [(-0.12, 3.38), (0.12, 3.38), (0.12, 3.06), (-0.12, 3.06)], dz=0.042),
                         U, ly))
        y = 3.23
        z = float(np.interp(y, *_TORSO_FZ)) + 0.05
        out.append(_mesh(_disc_geo(), U @ trans(0, y, z) @ scale_m(0.075, 0.075, 0.01), (250, 250, 252)))
        out.append(_mesh(_disc_geo(), U @ trans(0, y, z + 0.004) @ scale_m(0.05, 0.05, 0.01), ly))
        out.append(_flat(U @ trans(0, y, z + 0.008), (0.1, 0.012, 0.006), (250, 250, 252)))
        out.append(_flat(U @ trans(0, y, z + 0.008), (0.012, 0.1, 0.006), (250, 250, 252)))
    pk = st.get('parka')
    if pk:
        pf = float(st.get('puff', 1.0))
        q = pk.get('quilt', _shade(st['shirt'], 0.8))
        for y in (2.75, 3.15, 3.55):                                   # puffer quilting bands
            r = float(np.interp(y, [2.44, 2.9, 3.4, 3.76], [0.39, 0.4, 0.46, 0.5]))
            rz = float(np.interp(y, [2.44, 2.9, 3.4, 3.76], [0.225, 0.235, 0.255, 0.265]))
            out.append(_mesh(_loft(('pquilt', y), [(y - 0.025, r * pf + 0.012, rz * pf + 0.012),
                                                   (y + 0.025, r * pf + 0.012, rz * pf + 0.012)],
                                   shape=('oct', 0.62, 0.6)), U, q))
        out.append(_mesh(_loft(('phip',), [(2.1, 0.41 * pf, 0.25 * pf), (2.62, 0.415 * pf, 0.255 * pf)],
                               shape=('oct', 0.62, 0.6)), R, st['shirt']))
        out.append(_mesh(_panel_geo('pzip', [(-0.025, 3.97), (0.025, 3.97), (0.025, 2.5), (-0.025, 2.5)], dz=0.06,
                                    kz=pf), U, (60, 60, 66)))
        out.append(_mesh(_panel_geo('pref', [(-0.42, 3.3), (0.42, 3.3), (0.42, 3.22), (-0.42, 3.22)], dz=0.05, kz=pf),
                         U, (220, 226, 232), emit=0.3))
    return out


# ---------------------------------------------------------------- ice material swap
def _ice_col(c, a):
    c = tuple(c[:3])
    if c == INK:
        tgt = FZ_ICE_INK
    else:
        lum = (0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) / 255.0
        tgt = _lerp3(FZ_ICE_D, FZ_ICE_L, 0.12 + 0.88 * lum ** 1.1)
    return _lerp3(c, tgt, a)


def _fz_ice(items, prop_ids, st, p, k):
    s = p['_s']
    y0 = float(p['pos'][1]) + float(p.get('lift', 0.0)) + p.get('_shift', 0.0)
    H = 5.45 * s * (1.0 + 0.18 * (p['_hs'] - 1.0))
    edge = k * 1.18 - 0.08
    out = []
    for it in items:
        if id(it) in prop_ids or it.get('blend') == 'add' or it.get('color') is None:
            out.append(it)
            continue
        if 'm' in it:
            y = float(np.asarray(it['m'])[1, 3])
        else:
            y = float((it.get('pos') or (0, y0, 0))[1])
        a = max(0.0, min(1.0, (edge - (y - y0) / H) / 0.07))
        if a <= 0:
            out.append(it)
            continue
        it = dict(it)
        it['color'] = _ice_col(it['color'], a)
        it['emit'] = max(float(it.get('emit', 0.0)), 0.12 * a)
        out.append(it)
    if k >= 0.8:
        g = _ease_back((k - 0.8) / 0.2)
        U = _root(p) @ _upper(p)
        hm = U @ _head_local(p)
        kw = dict(cast=False)
        for s_ in (-1, 1):                                          # brows / chin / arms: hanging icicles
            for i, u in enumerate((-0.03, 0.035)):
                out.append(_icicle_dir(hm, (s_ * (EYE_X + u), BROW_Y - 0.02, _front_z(BROW_Y) + 0.02), (0, -1, 0.2),
                                       0.07 * g, 0.018, seed=i, **kw))
        for i, x in enumerate((-0.07, 0.0, 0.07)):
            out.append(_icicle_dir(hm, (x, -0.38, _front_z(-0.38) - 0.02), (0, -1, 0.1), (0.16 if i == 1 else 0.11) * g,
                                   0.035, seed=i + 1, **kw))
        dn = np.array([0.0, -1.0, 0.0])
        for sd in ('l', 'r'):
            F = _fore_m(p, sd)
            A = _arm_base(p, sd)
            for j, (M, yy) in enumerate(((F, -0.25), (F, -0.6), (A, -0.5))):
                base = _pt(M, 0, yy, 0)
                W = trans(*base) @ _frame_y(-dn)
                out.append(icicle_item(W @ trans(0, -0.08 * s, 0), (0.32 - 0.06 * j) * g * s, 0.06 * s, FZ_ICE_L,
                                       seed=j, **kw))
        for (x, y, z, ry, rz_, L) in ((-0.17, 0.2, 0.25, -30, 32, 0.16), (-0.11, 0.24, 0.27, -20, 32, 0.08)):
            out.append(_flat(hm @ trans(x, y, z) @ rot_y(ry) @ rot_z(rz_), (0.03, L, 0.008), (255, 255, 255),
                             unlit=True, alpha=0.85, cast=False))
        fz = float(np.interp(3.5, *_TORSO_FZ)) * float(st.get('puff', 1.0)) + 0.03
        out.append(_flat(U @ trans(-0.24, 3.5, fz) @ rot_z(28), (0.05, 0.42, 0.008), (255, 255, 255), unlit=True,
                         alpha=0.7 * g, cast=False))
        out.append(_flat(U @ trans(-0.12, 3.38, fz) @ rot_z(28), (0.03, 0.2, 0.008), (255, 255, 255), unlit=True,
                         alpha=0.7 * g, cast=False))
    return out


# ---------------------------------------------------------------- landmarks + pose helpers
def harness_point(style, pose=None):
    """World point just above the upper back where a hanging cable clips onto the harness."""
    st, p = _resolve(style, pose)
    return _pt(_root(p) @ _upper(p), 0, 4.05, -0.32 * float(st.get('puff', 1.0)))


def hand_upright(style, pose=None, side='r', tilt=0.0):
    """4x4 at the mitt centre with +Y = body up (tilted `tilt` deg toward the face about body X), +Z = body fwd.
    Use for a cup/jug held upright."""
    st, p = _resolve(style, pose)
    c = _pt(hand_matrix(st, p, side), 0, 0, 0)
    B = _rigid(_root(p) @ _upper(p))
    B[:3, 3] = 0
    M = trans(*c) @ B @ rot_x(-tilt)
    return M


def drink(pose=None, side='r', k=1.0, style='milo'):
    """Cup / straw to the mouth. k 0 = cup held at chest height, 1 = straw tip at the lips (use
    props_fz.slushie_in_hand(style, pose, side) for the cup; it aims its straw at mouth_point)."""
    k = max(0.0, min(1.0, float(k)))
    q = dict(pose or {})
    q.setdefault('head_pitch', -4.0 * k)
    st, p = _resolve(style, q)
    B = _root(p) @ _upper(p)
    sign = -1.0 if side == 'l' else 1.0
    mouth = np.array(mouth_point(st, p, out=0.0))
    fwd = B[:3, 2] / np.linalg.norm(B[:3, 2])
    up = B[:3, 1] / np.linalg.norm(B[:3, 1])
    xa = B[:3, 0] / np.linalg.norm(B[:3, 0])
    s = p['_s']
    near = mouth + (fwd * 0.42 - up * 0.95 + xa * sign * 0.06) * s
    rest = np.array(_pt(B, 0.34 * sign, 3.05, 0.72))
    tgt = rest + (near - rest) * (k * k * (3 - 2 * k))
    return reach(q, side, tuple(tgt), st)


def chug_frame(style, pose=None, k=1.0):
    """4x4 of the gallon jug for chug_overhead: origin = jug body centre, +Y = toward the spout (spout tip at
    local y = JUG_SPOUT). k 0 = jug level in front of the face, spout at the lips; 1 = tipped 137deg, bottom up
    and forward, pouring into the maw."""
    st, p = _resolve(style, pose)
    k = max(0.0, min(1.0, float(k)))
    B = _rigid(_root(p) @ _upper(p))
    fwd, up, xa = B[:3, 2], B[:3, 1], B[:3, 0]
    th = math.radians(95 + 42 * k)
    d = up * math.cos(th) - fwd * math.sin(th)
    s = p['_s']
    tip = np.array(mouth_point(st, p, out=0.12))
    c = tip - d * JUG_SPOUT * s - fwd * (0.15 * (1 - k)) * s
    M = np.eye(4)
    M[:3, 1] = d
    M[:3, 0] = xa
    M[:3, 2] = np.cross(xa, d)
    M[:3, 3] = c
    return M @ scale_m(s)


JUG_SPOUT = 0.95


def chug_overhead(pose=None, k=1.0, style='milo'):
    """Both arms up gripping the oversized jug (props_fz.chug_jug) and tipping it into the jaw_unhinged maw.
    Head tips back. k 0..1 = tilt of the jug."""
    k = max(0.0, min(1.0, float(k)))
    q = dict(pose or {})
    q.setdefault('face', 'jaw_unhinged')
    q['head_pitch'] = float(q.get('head_pitch', 0.0) or 0.0) - 34.0
    q['bend'] = float(q.get('bend', 0.0) or 0.0) - 8.0
    M = chug_frame(style, q, k)
    for sd, sx in (('l', -1.0), ('r', 1.0)):
        q = reach(q, sd, _pt(M, sx * 0.5, -0.1, 0.0), style)
    return q


def sit_throne(pose=None, seat_y=1.45, cup=None):
    """Stiff royal sitting: back straight, knees together, forearms flat on the armrests (cup='r'|'l' lifts that
    hand to hold a cup at chest height)."""
    q = sit(pose, seat_y)
    q.update(leg_l=(88, 1), leg_r=(88, 1), arm_l=(26, 12), arm_r=(26, 12), elbow_l=62, elbow_r=62, bend=0.0,
             head_pitch=0.0, head_yaw=float((pose or {}).get('head_yaw', 0.0) or 0.0))
    if cup in ('l', 'r'):
        q['arm_' + cup] = (24, 4)
        q['elbow_' + cup] = 92
    return q


def dangle(pose=None, t=0.0, sway=1.0):
    """Hanging from a cable by a chest harness: limp arms a little forward, legs dangling with soft knees,
    slow pendulum sway. Use harness_point() for the cable clip."""
    ph = 2 * math.pi * 0.45 * t
    base = dict(pose or {})
    return _with(base, arm_l=(14 + 4 * math.sin(ph + 1), 14), arm_r=(10 + 4 * math.sin(ph + 2), 14),
                 elbow_l=18, elbow_r=22, leg_l=(6 + 5 * math.sin(ph + 0.6), 6), leg_r=(-4 + 5 * math.sin(ph + 2.2), 6),
                 knee_l=14, knee_r=20, head_pitch=6, bend=4,
                 roll=float(base.get('roll', 0.0)) + 4.0 * sway * math.sin(ph),
                 pitch=float(base.get('pitch', 0.0)) + 3.0 * sway * math.sin(ph * 0.7 + 1.0), ground=False)


def shiver(pose=None, t=0.0, amp=1.0):
    """Rigid, hunched, vibrating: arms clamped to the sides, small fast jitter of the whole body + head."""
    f = 2 * math.pi * t
    j1 = math.sin(f * 23.0) + 0.5 * math.sin(f * 37.0 + 1.3)
    j2 = math.sin(f * 29.0 + 0.7) + 0.5 * math.sin(f * 41.0 + 2.1)
    base = dict(pose or {})
    px, py, pz = base.get('pos', (0.0, 0.0, 0.0))
    a = float(amp)
    return _with(base, pos=(px + 0.025 * a * j1, py, pz + 0.012 * a * j2),
                 roll=float(base.get('roll', 0.0)) + 1.1 * a * j2, head_yaw=2.5 * a * j1,
                 arm_l=(8, -4), arm_r=(8, -4), elbow_l=24 + 4 * a * j2, elbow_r=24 - 4 * a * j1, bend=5,
                 leg_l=(0, -1), leg_r=(0, -1), head_pitch=4)


# =====================================================================================================================
# LEG FILM ADDITIONS ("Why does your leg fall asleep on the toilet?"). All backward compatible: every new key is
# inert by default, so old styles / poses build identical items. Digest: briefs/API_LEG_cast.md.
#   styles: milo_boxers (tee + white boxers w/ red hearts, bare legs + feet), milo_robe (+ sad dusty-blue bathrobe),
#       barista (green apron), judge (black robe, white curly hair, glasses), bailiff (tan uniform), street1..3.
#       Style keys: boxers{color,print,band,pattern}, shoe_kind 'bare' (implied by boxers), apron{color,strap},
#       robe{color,belt,tee}.
#   pose keys (per leg, side = l|r): leg_<side>_state 'normal'|'asleep'|'awake' (or 'leg_r': 'asleep'),
#       leg_<side>_k 0..1 blend toward that state, leg_vibe 0..1 + leg_t (s) right-leg vibration,
#       leg_rays 0..1 light rays off the awake knee, leg_<side>_fold 0..1 noodle buckle, ankle_<side> deg,
#       knee_<side>_brows expr|True, knee_brow_pop 0..1, knee_<side>_tie True|col, knee_<side>_glasses True|'low',
#       leg_root True (HIP-ROOTED ragdoll: the right leg is the root, the rest of Milo hangs off its hip) with
#       drag_tilt / drag_roll / drag_yaw.
#   faces: panicked (/ \), scheming (\ / narrowed + smirk), defeated, cry.
#   landmarks: knee_point, knee_matrix, toe_point, hip_point, eye_points, phone_frame (+ phone_items), mug_frame.
#   helpers: leg_ik, leg_walk, leg_sprint, leg_lunge, leg_toe_slide, leg_podium, leg_drag, drag_floor,
#       sit_toilet_scroll, stand_wobble, faceplant_tub, tip_mug, reach_down, cuffed, face_down_cry, slide_phone.
# =====================================================================================================================
LG_ASLEEP = (132, 138, 148)          # dull grey dead-meat skin
LG_AWAKE = (232, 246, 255)           # neon white
LG_GLOW_COL = (190, 236, 255)
LG_HEART = (228, 40, 70)
BOXER_W = (246, 246, 250)

_FACE.update({
    'panicked': (1.3, 1.35, 0.008, (0.046, -30, 0.046, -30), 'o', 1.0),
    'scheming': (1.05, 0.4, -0.008, (-0.022, 30, -0.022, 30), 'smirk_line', 1.0),
    'defeated': (0.95, 0.42, -0.016, (-0.004, -26, -0.004, -26), 'frown', 0.7),
    'cry': (1.25, -1.0, 0.0, (0.03, -28, 0.03, -28), 'open', 1.1),
})
_BROW_H.update({'scheming': 0.036, 'panicked': 0.028, 'cry': 0.028})
_ALIAS.update({'sob': 'cry', 'crying': 'cry', 'scheme': 'scheming', 'narrowed': 'scheming', 'beaten': 'defeated',
               'panicking': 'panicked'})
EXPRESSIONS = tuple(_FACE) + tuple(_ALIAS)


# ---------------------------------------------------------------- styles
def _boxer_milo():
    return dict(MILO, name='milo_boxers', pants=BOXER_W, shoes=SKIN, shoe_kind='bare',
                boxers={'color': BOXER_W, 'print': LG_HEART, 'band': (210, 40, 64), 'pattern': 'hearts'})


LEG = {'milo_boxers': _boxer_milo()}
LEG['milo_robe'] = dict(LEG['milo_boxers'], name='milo_robe', shirt=(150, 170, 198), sleeve_len=2.0,
                        robe={'color': (150, 170, 198), 'belt': (112, 130, 160),
                                                    'tee': MILO['shirt']}, wristband=None, face='defeated')
LEG['barista'] = {'name': 'barista', 'skin': (214, 166, 128), 'hair': ('bun', (60, 36, 26)), 'shirt': (38, 38, 42),
                  'sleeve_len': 0.5, 'pants': (48, 50, 58), 'shoes': (30, 30, 34),
                  'apron': {'color': (36, 120, 84), 'strap': (24, 84, 58)}, 'nametag': (250, 250, 246),
                  'face': 'neutral', 'scale': 0.97}
LEG['judge'] = _dress('judge', (230, 190, 160), ('curly', (240, 240, 244)), scale=1.04, skirt=(20, 20, 24),
                      legs=(26, 26, 30), shirt=(20, 20, 24), glasses=True, face='angry',
                      suit={'shirt': (250, 250, 250), 'tie': (250, 250, 250), 'lapel': (34, 34, 40)})
LEG['bailiff'] = dict(COP, name='bailiff', skin=(176, 124, 90), hair=('buzz', (30, 24, 22)),
                      hat=('police', (64, 52, 36)), shirt=(196, 172, 120), pants=(74, 60, 44), moustache=None,
                      belt=(30, 26, 22), face='deadpan', scale=1.06)
LEG['street1'] = {'name': 'street1', 'skin': (196, 140, 100), 'hair': ('short', (30, 24, 22)),
                  'hat': ('cap', (40, 40, 46)), 'shirt': (70, 160, 90), 'sleeve_len': 2.0, 'pants': (54, 74, 120),
                  'shoes': (240, 240, 240), 'face': 'neutral'}
LEG['street2'] = _dress('street2', (240, 204, 178), ('long', (50, 32, 24)), skirt=(62, 66, 96), shirt=(62, 66, 96),
                        legs=(232, 196, 170), shoes=(150, 30, 40), face='neutral',
                        suit={'shirt': SHIRT_W, 'tie': SHIRT_W, 'lapel': (80, 84, 118)})
LEG['street3'] = {'name': 'street3', 'skin': (226, 186, 160), 'hair': ('bald', (200, 200, 206)),
                  'hat': ('fedora', (96, 70, 46)), 'shirt': (176, 140, 92), 'sleeve_len': 2.0,
                  'coat': (176, 140, 92), 'pants': (70, 64, 60), 'shoes': (60, 40, 30), 'glasses': True,
                  'moustache': (214, 214, 218), 'belt': (100, 76, 50), 'face': 'deadpan', 'scale': 1.02}
STREET = ['street1', 'street2', 'street3']
TOON_STYLES.update(LEG)


# ---------------------------------------------------------------- hip-rooted ragdoll frames
def _lg_leg_frame(p):
    """Right-hip frame in leg_root mode: pos = ground point under the hip, hip at HIP_Y*s + lift above it."""
    px, py, pz = p['pos']
    s = p['_s']
    return (mat_trs((px, py + p['lift'] + p.get('_shift', 0.0), pz), (p['yaw'], p['pitch'], p['roll']), (s, s, s))
            @ trans(0, HIP_Y, 0))


def _lg_body_root(p):
    """The rest of the body hangs off the right hip: facing backward, tipped drag_tilt deg (90 = horizontal behind,
    face down; >90 head lower than the hip), rolled drag_roll about its own long axis, swung drag_yaw."""
    tilt = float(p.get('drag_tilt', 90.0) if p.get('drag_tilt') is not None else 90.0)
    return (_lg_leg_frame(p) @ rot_y(float(p.get('drag_yaw') or 0.0)) @ rot_x(-tilt)
            @ rot_y(180.0 + float(p.get('drag_roll') or 0.0)) @ trans(-HIP_X, -HIP_Y, 0))


def _lg_jitter(p, salt=0.0):
    v = float(p.get('leg_vibe') or 0.0)
    if v <= 0:
        return np.eye(4)
    f = 2 * math.pi * float(p.get('leg_t') or 0.0) + salt
    j1 = math.sin(f * 31.0) + 0.5 * math.sin(f * 47.0 + 1.1)
    j2 = math.sin(f * 37.0 + 0.4) + 0.5 * math.sin(f * 53.0 + 2.3)
    j3 = math.sin(f * 43.0 + 1.7)
    return trans(0.03 * v * j1, 0.015 * v * j3, 0.03 * v * j2) @ rot_x(2.2 * v * j2) @ rot_z(2.2 * v * j1)


def _lg_thigh(p, side, fwd, sd):
    sign = -1.0 if side == 'l' else 1.0
    if side == 'r' and p.get('leg_root'):
        B = _lg_leg_frame(p)
    else:
        B = _root(p) @ trans(HIP_X * sign, HIP_Y, 0)
    if side == 'r':
        B = B @ _lg_jitter(p)
    M = B @ rot_x(-fwd) @ rot_z(sign * sd)
    k = max(0.0, min(1.0, float(p.get('leg_%s_fold' % side) or 0.0)))
    return M @ rot_z(sign * 38 * k) if k > 0 else M


def _lg_shin_fold(p, side):
    """Noodle: thigh kinks outward, shin snaps back the other way (stiff segments, clearly wrong)."""
    k = max(0.0, min(1.0, float(p.get('leg_%s_fold' % side) or 0.0)))
    sign = -1.0 if side == 'l' else 1.0
    T = _thigh_m(p, side)
    return T @ trans(0, -THIGH_L, 0) @ rot_z(-sign * 96 * k) @ rot_x(p['knee_' + side] + 14 * k)


# ---------------------------------------------------------------- legs: boxers, bare skin, state colours
def _lg_state(p, side):
    stt = p.get('leg_%s_state' % side)
    if not stt or stt == 'normal':
        return None, 0.0
    k = p.get('leg_%s_k' % side)
    k = 1.0 if k is None else max(0.0, min(1.0, float(k)))
    return stt, k


def _lg_skin(skin, p, side):
    stt, k = _lg_state(p, side)
    if stt == 'asleep':
        return _lerp3(skin, LG_ASLEEP, k), {}
    if stt == 'awake':
        return _lerp3(skin, LG_AWAKE, k), {'emit': 0.3 * k}
    return tuple(skin[:3]), {}


def _bare_foot_geo():
    rings = [(0.0, 0.125, 0.27, 0, 0.07), (0.07, 0.135, 0.28, 0, 0.07), (0.16, 0.115, 0.19, 0, 0.03),
             (0.3, 0.095, 0.11, 0, 0.0)]
    return _loft(('barefoot',), rings, shape=('oct', 0.6, 0.5))


def _lg_foot(so, col, kw, side):
    out = [_mesh(_bare_foot_geo(), so, col, **kw)]
    sign = -1.0 if side == 'l' else 1.0
    for i, (x, r) in enumerate(((-0.085, 0.052), (-0.03, 0.04), (0.017, 0.036), (0.06, 0.032), (0.098, 0.028))):
        out.append(_mesh(_ico(), so @ trans(x * sign, 0.045, 0.335 - 0.022 * i * i / 4) @ scale_m(r, r * 0.9, r * 1.2),
                         col, **kw))
    return out


def _lg_leg_items(st, p, sd, t, s, so, skin):
    bx = st['boxers']
    col, kw = _lg_skin(skin, p, sd)
    out = []
    bc = bx.get('color', BOXER_W)
    out.append(_mesh(_loft(('boxleg',), [(0.06, 0.225, 0.235), (-0.36, 0.245, 0.255), (-0.7, 0.262, 0.272)],
                           shape=('ngon', 7)), t, bc))
    out.append(_mesh(_loft(('boxhem',), [(-0.64, 0.268, 0.278), (-0.73, 0.268, 0.278)], shape=('ngon', 7)), t,
                     bx.get('band', bc)))
    pat = bx.get('pattern')
    if pat == 'hearts':
        pc = bx.get('print', LG_HEART)
        disc = _disc_geo()
        for i, (y, ang) in enumerate(((-0.16, 0), (-0.2, 103), (-0.22, -103), (-0.46, 51), (-0.46, -51),
                                      (-0.5, 154), (-0.18, 180), (-0.44, -154))):
            r = float(np.interp(-y, [0.0, 0.7], [0.232, 0.258])) * math.cos(math.pi / 7) + 0.008
            H = t @ trans(0, y, 0) @ rot_y(ang) @ trans(0, 0, r)
            for sx in (-1, 1):
                out.append(_mesh(disc, H @ trans(sx * 0.024, 0.01, 0) @ scale_m(0.03, 0.03, 0.01), pc, cast=False))
            out.append(_flat(H @ trans(0, -0.012, 0) @ rot_z(45), (0.044, 0.044, 0.012), pc, cast=False))
    out.append(_mesh(_limb_geo('thighK', THIGH_L, 0.17, 0.13), t, col, **kw))
    out.append(_mesh(_limb_geo('shin', SHIN_L + 0.04, 0.13, 0.095, top=0.04), s, col, **kw))
    out.append(_mesh(_ico(), s @ trans(0, -0.02, 0.1) @ scale_m(0.115, 0.12, 0.085), _shade(col, 1.04), **kw))
    out += _lg_foot(so, col, kw, sd)
    tc = st.get('coat') or (st.get('robe') or {}).get('color')
    if tc:
        out.append(_mesh(_loft(('coattail',), [(0.04, 0.25, 0.25, 0, -0.01), (-0.98, 0.28, 0.27, 0, -0.02)],
                               shape=('ngon', 7)), t, tc))
    stt, k = _lg_state(p, sd)
    if stt == 'awake' and k > 0:
        out += _lg_glow(p, sd, t, s, k)
    return out


def _lg_glow(p, sd, t, s, k):
    """Additive halo sprites along the awake leg (centred behind it so the leg + brows stay crisp) + rays."""
    import avatar
    sc = p['_s']
    out = []
    for M, y, sz in ((t, -0.55, 2.4), (s, 0.0, 2.6), (s, -0.75, 2.0)):
        c = _pt(M, 0, y, -0.25)
        out.append({'kind': 'quad', 'size': (sz * sc, sz * sc), 'img': avatar._glow_img(), 'tex_key': ('avatar_glow',),
                    'm': trans(*c), 'billboard': True, 'blend': 'add', 'unlit': True, 'alpha': 0.55 * k,
                    'cast': False, 'emit': 1.0, 'color': LG_GLOW_COL})
    rays = float(p.get('leg_rays') or 0.0) * k
    if rays > 0 and sd == 'r':
        K = _lg_knee_frame(p, sd)
        tt = float(p.get('leg_t') or 0.0)
        for i in range(12):
            a = i * 30.0 + 7 * math.sin(tt * 3 + i)
            L = (1.4 + 0.6 * ((i * 37) % 5) / 4) * rays
            R_ = K @ trans(0, 0, 0.05) @ rot_z(a) @ trans(0, 0.3 + L / 2, -0.05)
            out.append(_flat(R_, (0.05 + 0.03 * (i % 2), L, 0.02), (255, 250, 220), blend='add', unlit=True,
                             alpha=0.5 * rays, cast=False))
    return out


# ---------------------------------------------------------------- kneecap face + accessories
KNEE_BROWS = {           # (dy_l, ang_l, dy_r, ang_r, thickness); ang + raises the OUTER end (\ / = angry)
    'neutral': (0.0, 0, 0.0, 0, 0.05),
    'angry': (-0.01, 26, -0.01, 26, 0.06),
    'polite': (0.05, -8, 0.05, -8, 0.045),
    'smug': (0.05, -12, -0.015, 12, 0.055),
    'curious': (0.08, -14, -0.005, 6, 0.05),
    'sad': (0.03, -26, 0.03, -26, 0.05),
    'scheming': (-0.03, 32, -0.03, 32, 0.065),
    'shocked': (0.09, -6, 0.09, -6, 0.045),
}
_KNEE_ALIAS = {'glare': 'angry', 'stern': 'angry', 'happy': 'polite', 'friendly': 'polite', 'worried': 'sad',
               'droopy': 'sad', 'evil': 'scheming', 'narrowed': 'scheming', 'surprised': 'shocked'}
KNEE_FACE_Z = 0.235               # brows float this far in front of the knee axis (knee frame units)


def _lg_any_knee(p):
    return any(p.get(k) for k in ('knee_r_brows', 'knee_l_brows', 'knee_r_tie', 'knee_l_tie', 'knee_r_glasses',
                                  'knee_l_glasses'))


def _lg_knee_frame(p, side):
    """Scaled 4x4 at the knee joint, +Z = kneecap front (half-way between thigh and shin), +Y = up the thigh."""
    T = _thigh_m(p, side)
    k = p['knee_' + side]
    tw = float(p.get('knee_%s_turn' % side) or 0.0)
    if p.get('leg_%s_fold' % side):
        K = _lg_shin_fold(p, side) @ rot_x(-k * 0.5)
    else:
        K = T @ trans(0, -THIGH_L, 0) @ rot_x(k * 0.5)
    return K @ rot_y(tw) if tw else K


def _lg_knee_items(st, p):
    out = []
    nk = dict(cast=False)
    for sd in ('l', 'r'):
        K = _lg_knee_frame(p, sd)
        ex = p.get('knee_%s_brows' % sd)
        if ex:
            ex = 'angry' if ex is True else _KNEE_ALIAS.get(ex, ex)
            bl, al, br, ar, th = KNEE_BROWS.get(ex, KNEE_BROWS['neutral'])
            pop = p.get('knee_brow_pop')
            g = 1.0 if pop is None else max(0.0, _ease_back(float(pop)))
            if g > 0.01:
                for sx, dy, ang in ((-1, bl, al), (1, br, ar)):
                    M = K @ trans(sx * 0.1, 0.07 + dy, KNEE_FACE_Z) @ rot_z(sx * ang) @ scale_m(g)
                    out.append(_flat(M, (0.15, th, 0.04), INK, **nk))
        tie = p.get('knee_%s_tie' % sd)
        if tie:
            tc = tie if isinstance(tie, tuple) else (200, 30, 44)
            out.append(_flat(K @ trans(0, -0.12, 0.2), (0.075, 0.06, 0.04), tc, **nk))
            for sx in (-1, 1):            # tiny white collar points
                out.append(_flat(K @ trans(sx * 0.065, -0.1, 0.19) @ rot_z(sx * 35), (0.09, 0.045, 0.025),
                                 (250, 250, 250), **nk))
            out.append(_mesh(_loft(('kneetie',), [(0.0, 0.032, 0.012), (-0.26, 0.06, 0.012), (-0.32, 0.0, 0.012)],
                                   shape=('ngon', 4)), K @ trans(0, -0.14, 0.195) @ rot_x(-6), tc, **nk))
            out.append(_flat(K @ trans(0, -0.27, 0.21) @ rot_z(-35), (0.11, 0.018, 0.01), _shade(tc, 0.7), **nk))
        gl = p.get('knee_%s_glasses' % sd)
        if gl:
            y = -0.035 if gl == 'low' else 0.17
            fc = (30, 30, 36)
            for sx in (-1, 1):
                C = K @ trans(sx * 0.095, y, KNEE_FACE_Z + 0.012)
                out.append(_flat(C, (0.15, 0.085, 0.006), (200, 236, 255), alpha=0.45, unlit=True, **nk))
                for (dx, dy, sz) in ((0, 0.046, (0.165, 0.016)), (0, -0.046, (0.165, 0.016)),
                                     (0.078, 0, (0.016, 0.1)), (-0.078, 0, (0.016, 0.1))):
                    out.append(_flat(C @ trans(dx, dy, 0.004), sz + (0.02,), fc, **nk))
                out.append(_flat(K @ trans(sx * 0.19, y + 0.03, KNEE_FACE_Z - 0.07) @ rot_y(sx * 70),
                                 (0.16, 0.014, 0.014), fc, **nk))
            out.append(_flat(K @ trans(0, y + 0.02, KNEE_FACE_Z + 0.016), (0.04, 0.014, 0.016), fc, **nk))
    return out


# ---------------------------------------------------------------- outfits: boxer waistband, apron, bathrobe
def _lg_outfit_items(st, U, R):
    out = []
    bx = st.get('boxers')
    if bx:
        out.append(_mesh(_loft(('boxband',), [(2.47, 0.392, 0.228), (2.6, 0.392, 0.228)], shape=('oct', 0.62, 0.6)),
                         R, bx.get('band', BOXER_W)))
        out.append(_flat(R @ trans(0, 2.28, 0.226), (0.03, 0.16, 0.02), _shade(bx.get('color', BOXER_W), 0.86)))
    ap = st.get('apron')
    if ap:
        ac = ap['color']
        out.append(_mesh(_panel_geo('apbib', [(-0.27, 3.72), (0.27, 3.72), (0.34, 2.9), (-0.34, 2.9)], dz=0.03), U, ac))
        out.append(_flat(R @ trans(0, 2.05, 0.3) @ rot_x(-4), (0.8, 1.0, 0.03), ac))
        out.append(_flat(R @ trans(0, 1.95, 0.32) @ rot_x(-4), (0.5, 0.26, 0.012), ap.get('strap', ac)))
        for sx in (-1, 1):
            out.append(_mesh(_panel_geo(('apstrap', sx), [(sx * 0.2, 3.99), (sx * 0.27, 3.97), (sx * 0.27, 3.72),
                                                          (sx * 0.2, 3.72)][::sx], dz=0.035), U, ap.get('strap', ac)))
        out.append(_mesh(_loft(('aptie',), [(2.55, 0.405, 0.24), (2.62, 0.405, 0.24)], shape=('oct', 0.62, 0.6)),
                         R, ap.get('strap', ac)))
    rb = st.get('robe')
    if rb:
        rc, bc = rb['color'], rb.get('belt', rb['color'])
        out.append(_mesh(_panel_geo('robev', [(-0.17, 3.98), (0.17, 3.98), (0.0, 3.05)], dz=0.014), U, rb['tee']))
        for sx in (-1, 1):
            out.append(_mesh(_panel_geo(('robesh', sx), [(sx * 0.17, 4.0), (sx * 0.3, 3.98), (sx * 0.06, 3.0),
                                                         (sx * 0.0, 3.05)][::sx], dz=0.028), U, _shade(rc, 1.08)))
        out.append(_mesh(_loft(('robebelt',), [(2.86, 0.41, 0.25), (2.96, 0.41, 0.25)], shape=('oct', 0.62, 0.6)),
                         U, bc))
        out.append(_flat(U @ trans(0.12, 2.9, 0.27), (0.12, 0.1, 0.05), bc))
        for i, sx in enumerate((0.09, 0.15)):
            out.append(_flat(U @ trans(sx, 2.66, 0.27) @ rot_z(8 - 16 * i), (0.06, 0.44, 0.03), bc))
        out.append(_mesh(_loft(('coathip',), [(2.12, 0.41, 0.25), (2.6, 0.415, 0.252)], shape=('oct', 0.62, 0.6)),
                         R, rc))
    return out


# ---------------------------------------------------------------- landmarks
def knee_matrix(style, pose=None, side='r'):
    """Rigid 4x4 at the knee joint: +Z = out of the kneecap (the knee 'face' direction), +Y = up the thigh."""
    st, p = _resolve(style, pose)
    return _rigid(_lg_knee_frame(p, side))


def knee_point(style, pose=None, side='r', out=0.0):
    """World point on the kneecap face (where the brows float); out pushes further off the knee (world units)."""
    st, p = _resolve(style, pose)
    return _pt(_lg_knee_frame(p, side), 0, 0.03, KNEE_FACE_Z + out / p['_s'])


def toe_point(style, pose=None, side='r'):
    """World point at the tip of the toes (sole height)."""
    st, p = _resolve(style, pose)
    return _pt(_sole_m(p, side), 0, 0.03, 0.38)


def hip_point(style, pose=None, side='r'):
    """World hip joint (in leg_root mode the right one is the ROOT)."""
    st, p = _resolve(style, pose)
    if side == 'r' and p.get('leg_root'):
        return _pt(_lg_leg_frame(p), 0, 0, 0)
    sign = -1.0 if side == 'l' else 1.0
    return _pt(_root(p), HIP_X * sign, HIP_Y, 0)


def eye_points(style, pose=None, below=0.06):
    """((x,y,z) left, right) just under each eye on the face surface (tear spawn points)."""
    st, p = _resolve(style, pose)
    hm = _root(p) @ _upper(p) @ _head_local(p)
    y = EYE_Y - below
    return tuple(_pt(hm, s * EYE_X, y, _front_z(y) + 0.02) for s in (-1, 1))


def phone_frame(style, pose=None, side='r'):
    """4x4 of a phone held in the mitt: origin = phone centre, +Z = screen normal aimed at the eyes, +Y = phone up.
    Phone size ~0.42 x 0.78 (see phone_items)."""
    st, p = _resolve(style, pose)
    H = hand_matrix(st, p, side)
    c = np.array(_pt(H, 0, -0.02, 0.0))
    hc = np.array(head_center(st, p))
    B = _rigid(_root(p) @ _upper(p))
    z = hc - c
    z /= (np.linalg.norm(z) + 1e-9)
    up = B[:3, 1]
    y = up - z * np.dot(up, z)
    if np.linalg.norm(y) < 1e-3:
        y = B[:3, 2] - z * np.dot(B[:3, 2], z)
    y /= np.linalg.norm(y)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = np.cross(y, z), y, z, c + z * 0.06 * p['_s']
    return M @ scale_m(p['_s'])


def phone_items(style=None, pose=None, side='r', glow=1.0, t=None, m=None, scale=1.0):
    """Simple faceted phone with a glowing screen (+ a skin thumb flicking up the screen when t is given).
    m = explicit 4x4 (e.g. lying on tiles, screen +Z); else phone_frame(style, pose, side)."""
    M = (phone_frame(style, pose, side) if m is None else np.asarray(m, float)) @ scale_m(scale)
    out = [_flat(M, (0.42, 0.78, 0.06), (30, 32, 40)),
           _flat(M @ trans(0, 0.0, 0.032), (0.36, 0.68, 0.01), (150, 210, 255), unlit=True, emit=glow, cast=False)]
    for i, (y, w) in enumerate(((0.22, 0.26), (0.1, 0.3), (-0.02, 0.22), (-0.14, 0.28))):
        out.append(_flat(M @ trans(-0.02, y, 0.039), (w, 0.05, 0.004), (255, 255, 255), unlit=True, cast=False))
    if glow > 0:
        import avatar
        out.append({'kind': 'quad', 'size': (1.6, 1.6), 'img': avatar._glow_img(), 'tex_key': ('avatar_glow',),
                    'm': M @ trans(0, 0, 0.15), 'billboard': True, 'blend': 'add', 'unlit': True,
                    'alpha': 0.5 * glow, 'cast': False, 'emit': 1.0, 'color': (160, 220, 255)})
    if t is not None and style is not None:
        st, p = _resolve(style, pose)
        u = (float(t) * 2.2) % 1.0
        y = -0.18 + 0.36 * min(1.0, u / 0.35)
        out.append(_mesh(_limb_geo('pthumb', 0.24, 0.045, 0.04, n=6, top=0.0),
                         M @ trans(0.16, y, 0.075) @ rot_z(-60), st.get('skin', SKIN)))
    return out


def mug_frame(style, pose=None, k=0.0, side='r'):
    """4x4 of a mug in the mitt (use with tip_mug): origin = mug centre, +Y = mug up, tipped forward k*125 deg
    about the body X axis. Mug assumed ~0.5 tall, radius 0.24; the lip is at local y=+0.25."""
    st, p = _resolve(style, pose)
    H = hand_matrix(st, p, side)
    B = _rigid(_root(p) @ _upper(p))
    sign = -1.0 if side == 'l' else 1.0
    c = np.array(_pt(H, 0, 0, 0)) - B[:3, 0] * sign * 0.3 * p['_s']
    R = B.copy()
    R[:3, 3] = c
    return R @ rot_x(125.0 * max(0.0, min(1.0, float(k)))) @ scale_m(p['_s'])


# ---------------------------------------------------------------- leg IK
def leg_ik(pose, side, sole, style='milo', flat=True):
    """2-leg-bone IK: put the sole centre on world point `sole` (knee forward). flat=True also sets ankle_<side> so
    the sole stays parallel to the hip frame's ground (the upright leg frame in leg_root mode, else the body
    root). Exact for points in front/behind; sideways offsets are approximate. Returns a new pose."""
    q = dict(pose or {})
    st, p = _resolve(style, q)
    sign = -1.0 if side == 'l' else 1.0
    if side == 'r' and p.get('leg_root'):
        B = _lg_leg_frame(p)
    else:
        B = _root(p) @ trans(HIP_X * sign, HIP_Y, 0)
    tgt = np.array(sole, float)
    v = (np.linalg.inv(B) @ np.append(tgt, 1.0))[:3]
    if flat:
        v = v + np.array([0.0, ANKLE_Y, 0.0])
        a, b = THIGH_L, SHIN_L
    else:
        a, b = THIGH_L, SHIN_L + ANKLE_Y
    d3 = float(np.linalg.norm(v))
    sd = math.degrees(math.asin(max(-0.6, min(0.6, v[0] / max(d3, 1e-6))))) * sign
    d = math.hypot(v[1], v[2])
    d = max(abs(a - b) + 1e-3, min(a + b - 1e-4, d))
    phi = math.degrees(math.atan2(v[2], -v[1]))
    al = math.degrees(math.acos(max(-1, min(1, (a * a + d * d - b * b) / (2 * a * d)))))
    be = math.degrees(math.acos(max(-1, min(1, (b * b + d * d - a * a) / (2 * b * d)))))
    f, g = phi + al, phi - be
    q['leg_' + side] = (f, sd)
    q['knee_' + side] = f - g
    q['ankle_' + side] = g if flat else 0.0
    return q


# ---------------------------------------------------------------- the dragged body
def leg_drag(pose=None, t=0.0, tilt=96.0, flop=1.0, face_side=1.0):
    """Base hip-rooted ragdoll: leg_root on, body trailing behind the right leg face-down, arms trailing past the
    head, left leg hanging, head turned (face_side +1/-1 picks which cheek) so the face reads from the side.
    pos = ground point under the right hip; the right leg is posed separately (leg_walk etc. / leg_ik)."""
    ph = 2 * math.pi * float(t)
    f = float(flop)
    base = dict(pose or {})
    q = _with(base, leg_root=True, drag_tilt=float(tilt), ground=False,
              drag_roll=float(base.get('drag_roll', 0.0) or 0.0) + 4 * f * math.sin(ph * 1.3),
              head_yaw=-62 * float(face_side), head_pitch=-6, bend=-4,
              drag_limp={'ph': ph, 'f': f, 'leg': 66.0, 'leg_amp': 6.0})
    q.setdefault('face', 'deadpan')
    return _lg_apply_limp(q)


def _lg_apply_limp(q, style=None):
    """Ragdoll limbs defined against GRAVITY from the current drag_tilt: arms trail back roughly level past the
    head, left thigh trails back-down (drag_limp['leg'] deg off vertical), knee bent, toes pointed down. With
    style given, the left leg is lifted until its foot clears the floor (it drags, never bears weight)."""
    lp = q.get('drag_limp')
    if not lp:
        return q
    q = dict(q)
    T = float(q.get('drag_tilt', 90.0))
    ph, f = float(lp.get('ph', 0.0)), float(lp.get('f', 1.0))
    a = T + 90.0 - float(lp.get('arm_droop', 18.0))      # arms trail back past the head, drooping
    sa = float(lp.get('arm_side', 12.0))
    eb = float(lp.get('elbow', 10.0))
    q['arm_l'] = (a + 6 * f * math.sin(ph + 0.9), sa + 5 * f * math.sin(ph * 0.7))
    q['arm_r'] = (a + 6 * f * math.sin(ph + 0.4), sa - 3 + 5 * f * math.sin(ph * 0.8 + 1))
    q['elbow_l'] = eb + 8 * f * math.sin(ph + 2)
    q['elbow_r'] = eb - 2 + 8 * f * math.sin(ph + 1)
    d = float(lp.get('leg', 50.0)) + float(lp.get('leg_amp', 6.0)) * f * math.sin(ph + 0.5)
    q['knee_l'] = float(lp.get('knee', 26.0)) + 8 * f * math.sin(ph + 1.5)
    q['ankle_l'] = 65.0
    q['leg_l'] = (T + d, float(lp.get('leg_side', 34.0)))
    if style is not None:
        fy = float(q.get('pos', (0, 0, 0))[1])
        for _ in range(8):
            st, p = _resolve(style, q)
            lo = min(_pt(_sole_m(p, 'l'), 0, 0, z)[1] for z in (-0.2, 0.38))
            if lo >= fy + 0.02 or d >= 88:
                break
            d = min(88.0, d + 6.0)
            q['leg_l'] = (T + d, float(lp.get('leg_side', 34.0)))
    return q


def drag_floor(pose, style='milo_boxers', floor_y=None, margin=0.04):
    """Clamp drag_tilt so no part of the dragged body (all but the right leg) sinks below floor_y (default
    pos y). Returns a new pose with the largest tilt <= the requested one that stays above the floor."""
    q = dict(pose)
    fy = float(q.get('pos', (0, 0, 0))[1]) if floor_y is None else float(floor_y)
    st = _style(style)

    skip = ('thigh_r', 'shin_r', 'foot_r') + (('thigh_l', 'shin_l', 'foot_l') if q.get('drag_limp') else ())

    def low(tilt):
        q2 = dict(q)
        q2['drag_tilt'] = tilt
        q2 = _lg_apply_limp(q2)
        _s, p = _resolve(st, q2)
        lo = 1e9
        for name, M, (sx, sy, sz) in _parts_local(st, p):
            if name in skip:
                continue
            for x in (-sx / 2, sx / 2):
                for y in (-sy / 2, sy / 2):
                    for z in (-sz / 2, sz / 2):
                        lo = min(lo, (M @ np.array([x, y, z, 1.0]))[1])
        return lo
    hi = float(q.get('drag_tilt', 90.0))
    if low(hi) >= fy + margin:
        return _lg_apply_limp(q, st)
    lo_t = min(float(q.get('drag_min', 78.0)), hi)
    for _ in range(12):
        mid = 0.5 * (lo_t + hi)
        if low(mid) >= fy + margin:
            lo_t = mid
        else:
            hi = mid
    q['drag_tilt'] = lo_t
    return _lg_apply_limp(q, st)


def _gait(t, speed, stance):
    u = (float(t) * float(speed)) % 1.0
    return u, u < stance


def leg_walk(pose=None, t=0.0, speed=1.0, stride=1.5, crouch=0.5, step_h=0.75, style='milo_boxers',
             tilt=132.0, floor=True):
    """STIFF MARCH of the awake right leg dragging the limp body. One cycle = one step of `stride` (planted
    stance then a high-knee swing). The hip travels `stride*speed` units/s: advance pos along yaw by
    leg_walk_dist(t, speed, stride) (or keep pos fixed for a treadmill). floor=True clamps the body above
    the ground (head/arms scrape). Returns a pose (leg_root on)."""
    base = dict(pose or {})
    u, st_ = _gait(t, speed, 0.58)
    ph = 2 * math.pi * float(t) * float(speed)
    if st_:
        w = u / 0.58
        z, y = stride * (0.5 - w), 0.0
        lift = -crouch + 0.05 * math.sin(math.pi * w)
    else:
        w = (u - 0.58) / 0.42
        e = w * w * (3 - 2 * w)
        z = stride * (-0.5 + e)
        y = step_h * math.sin(math.pi * w) ** 0.8
        lift = -crouch + 0.12 * math.sin(math.pi * w)
    q = leg_drag(_with(base, lift=float(base.get('lift', 0.0) or 0.0) + lift), t * speed,
                 tilt + 7 * math.sin(2 * ph + 0.8), 1.0, base.get('face_side', 1.0))
    q = _lg_place_foot(q, style, z, y)
    if not st_:
        q['ankle_r'] = q['ankle_r'] + 25 * math.sin(math.pi * w)       # toes point on the swing
    return drag_floor(q, style) if floor else q


def leg_walk_dist(t, speed=1.0, stride=1.5):
    return float(t) * float(speed) * float(stride)


def _lg_place_foot(q, style, z, y):
    st, p = _resolve(style, q)
    L = _lg_leg_frame(p)
    s = p['_s']
    fwd = L[:3, 2] / np.linalg.norm(L[:3, 2])
    gp = np.array([float(v) for v in q.get('pos', (0.0, 0.0, 0.0))])
    return leg_ik(q, 'r', tuple(gp + fwd * z * s + np.array([0.0, y * s, 0.0])), style)


def leg_sprint(pose=None, t=0.0, speed=2.6, stride=2.1, style='milo_boxers'):
    """Four-minute-mile SPRINT: huge leaps, knee pumping high, hip bouncing; the body FLAPS behind like a flag
    (near horizontal, rolling, arms + left leg whipping). Advance pos by leg_walk_dist(t, speed, stride)."""
    base = dict(pose or {})
    u, st_ = _gait(t, speed, 0.38)
    ph = 2 * math.pi * float(t) * float(speed)
    if st_:
        w = u / 0.38
        z, y = stride * (0.45 - 0.9 * w), 0.0
        lift = -0.3 + 0.08 * math.sin(math.pi * w)
    else:
        w = (u - 0.38) / 0.62
        e = w * w * (3 - 2 * w)
        z = stride * (-0.45 + 0.9 * e)
        y = 1.15 * math.sin(math.pi * w) ** 0.7
        lift = -0.3 + 0.45 * math.sin(math.pi * w)
    q = leg_drag(_with(base, lift=float(base.get('lift', 0.0) or 0.0) + lift), t * speed * 0.5, 84.0, 0.0,
                 base.get('face_side', 1.0))
    q['drag_tilt'] = 84 + 14 * math.sin(ph - 1.2)
    q['drag_roll'] = 16 * math.sin(ph * 0.5)
    q['drag_yaw'] = 8 * math.sin(ph * 0.5 + 0.6)
    q['drag_limp'] = {'ph': ph - 1.6, 'f': 2.2, 'leg': 80.0, 'leg_amp': 7.0, 'knee': 16.0, 'arm_droop': 6.0}
    q['bend'] = 6 * math.sin(ph - 1.8)
    q['head_pitch'] = -10 + 10 * math.sin(ph - 2.2)
    q = _lg_place_foot(q, style, z, y)
    if not st_:
        q['ankle_r'] = q['ankle_r'] + 35 * math.sin(math.pi * w)
    return drag_floor(q, style)


def leg_lunge(pose=None, t=0.0, rate=1.5, depth=1.0, style='milo_boxers'):
    """4 AM aggressive LUNGES: the leg snaps down into a deep one-legged lunge and back up (snappy ease, short
    hold at the bottom); the limp upper half flops onto the floor each rep and bounces back."""
    base = dict(pose or {})
    u = (float(t) * float(rate)) % 1.0
    if u < 0.22:
        e = 1 - (1 - u / 0.22) ** 3                       # snap down
    elif u < 0.45:
        e = 1.0                                           # hold low
    elif u < 0.7:
        w = (u - 0.45) / 0.25
        e = 1 - w * w * (3 - 2 * w)                       # drive up
    else:
        e = 0.0
    dd = float(depth)
    lift = -1.05 * dd * e
    ph = 2 * math.pi * u
    q = leg_drag(_with(base, lift=float(base.get('lift', 0.0) or 0.0) + lift), t, 120.0, 0.6,
                 base.get('face_side', 1.0))
    q['drag_tilt'] = 130 - 8 * math.sin(ph)
    q['head_pitch'] = -14 * e
    q = _lg_place_foot(q, style, 0.35 + 0.5 * dd * e, 0.0)
    return drag_floor(q, style)


def leg_toe_slide(pose=None, k=0.0, counter_y=2.75, reach=1.0, hip_y=1.7, style='milo_boxers'):
    """Café beat: hip propped low (hip_y above pos) by the body slumped on the floor behind, the leg lifts its knee
    high and lays the foot flat on a counter top at counter_y, then slides it forward k 0..1 (by 0.8): the toes
    push a card. Card goes at toe_point(...) + a little forward. Counter front edge ~ pos + 0.6 fwd."""
    base = dict(pose or {})
    s = float(_style(style).get('scale', 1.0))
    q = leg_drag(_with(base, lift=hip_y - HIP_Y * s), 0.0, 150.0, 0.0, base.get('face_side', 1.0))
    q.update(arm_l=(150, 40), arm_r=(120, 30), elbow_l=30, elbow_r=50, leg_l=(100, 24), knee_l=90)
    q.pop('drag_limp', None)
    q['ankle_l'] = 0.0
    q['pitch'] = float(base.get('pitch', 0.0) or 0.0)
    q = _lg_place_foot(q, style, 0.75 + 0.8 * float(reach) * max(0.0, min(1.0, float(k))), counter_y)
    return drag_floor(q, style)


def leg_podium(pose=None, point=0.0, t=0.0, style='milo_boxers'):
    """Courtroom: the leg stands TALL and proud (straight, slight chest-out lean back), the body slumped in a heap
    on the floor behind it. point 0..1 raises the leg forward with pointed toes (toward an easel) -- the hip
    stays up (the podium hides the cheat)."""
    base = dict(pose or {})
    k = max(0.0, min(1.0, float(point)))
    q = leg_drag(_with(base, lift=float(base.get('lift', 0.0) or 0.0)), t, 170.0, 0.3, base.get('face_side', 1.0))
    q['pitch'] = float(base.get('pitch', 0.0) or 0.0) - 4.0
    q['leg_r'] = (62 * k, 0.0)
    q['knee_r'] = 8 * k
    q['ankle_r'] = 50 * k
    q.update(bend=24, head_pitch=-20)
    q['drag_limp'] = dict(q['drag_limp'], leg=60.0, arm_droop=55.0, arm_side=60.0, elbow=60.0)
    return drag_floor(q, style)


# ---------------------------------------------------------------- Milo poses
def sit_toilet_scroll(pose=None, t=0.0, seat_y=1.3, style='milo_boxers'):
    """Slumped on the toilet, knees apart, phone held up close to the face (right hand), left forearm on the
    thigh. Thumb flicks with t: draw the phone with phone_items(style, pose, 'r', t=t)."""
    q = sit(pose, seat_y)
    q.update(leg_l=(84, 12), leg_r=(84, 12), knee_l=80, knee_r=80, bend=16, head_pitch=22, arm_l=(36, 8),
             elbow_l=44)
    q.setdefault('face', 'deadpan')
    st, p = _resolve(style, q)
    hc = np.array(head_center(st, p))
    fw = np.array(face_forward(st, p))
    B = _rigid(_root(p) @ _upper(p))
    u = (float(t) * 2.2) % 1.0
    flick = 0.05 * math.sin(math.pi * min(1.0, u / 0.35))
    tgt = hc + fw * 0.95 * p['_s'] - B[:3, 1] * (0.5 - flick) * p['_s'] + B[:3, 0] * 0.08
    return reach(q, 'r', tuple(tgt), st)


def stand_wobble(pose=None, t=0.0, amp=1.0):
    """Standing up on a dead leg: knock-kneed, arms out for balance, wobbling; pair with leg_r_fold."""
    ph = 2 * math.pi * float(t)
    a = float(amp)
    base = dict(pose or {})
    return _with(base, roll=float(base.get('roll', 0.0) or 0.0) + 6 * a * math.sin(ph * 1.7),
                 pitch=float(base.get('pitch', 0.0) or 0.0) + 3 * a * math.sin(ph * 1.1 + 1),
                 arm_l=(20 + 10 * a * math.sin(ph * 2.1), 62 + 14 * a * math.sin(ph * 1.7 + 1)),
                 arm_r=(20 + 10 * a * math.sin(ph * 2.1 + 2), 62 + 14 * a * math.sin(ph * 1.7 + 2.5)),
                 elbow_l=24, elbow_r=24, leg_l=(4, 6), knee_l=12, bend=6 + 4 * a * math.sin(ph * 1.3),
                 head_pitch=8, face=base.get('face') or 'panicked')


def faceplant_tub(pose=None, k=1.0, t=0.0):
    """Face-first dive: rotates about the HEAD TOP, which lands at pos. k 0 upright -> 1 nearly upside-down (head
    in the tub, legs up in a V, kicking with t), arms flung forward past the head."""
    k = max(0.0, min(1.0, float(k)))
    ph = 2 * math.pi * float(t) * 2.0
    base = dict(pose or {})
    return _with(base, pivot=(0.0, 5.3, 0.0), pitch=float(base.get('pitch', 0.0) or 0.0) + 162 * k, ground=False,
                 leg_l=(-12 * k + 8 * k * math.sin(ph), 16 * k), leg_r=(-12 * k + 8 * k * math.sin(ph + 2), 16 * k),
                 knee_l=30 * k + 20 * k * max(0.0, math.sin(ph)), knee_r=30 * k + 20 * k * max(0.0, math.sin(ph + 2)),
                 arm_l=(150 * k, 30 * k), arm_r=(150 * k, 30 * k), elbow_l=20, elbow_r=20, bend=-6 * k,
                 face=base.get('face') or 'shocked')


def tip_mug(pose=None, k=0.0, style='milo_boxers', side='r', above=1.0):
    """Rigid arm holding a mug above the own (right) knee; k 0 upright -> 1 tipped 125 deg so it dumps onto the
    kneecap. Works seated (sit / sit on tub edge) or standing. Draw the mug at mug_frame(style, pose, k)."""
    q = dict(pose or {})
    st, p = _resolve(style, q)
    B = _rigid(_root(p) @ _upper(p))
    kp = np.array(knee_point(st, p, 'r'))
    sign = -1.0 if side == 'l' else 1.0
    tgt = kp + B[:3, 1] * float(above) * p['_s'] - B[:3, 2] * 0.15 * p['_s'] + B[:3, 0] * sign * 0.3 * p['_s']
    q = reach(q, side, tuple(tgt), st)
    q['hand_' + side] = 'fist'
    q.setdefault('head_pitch', 18)
    return q


def reach_down(pose=None, k=1.0, style='milo_boxers', side='r', target=None):
    """Awkward reach toward the right knee (or `target`), k 0 hanging -> 1 hand just above/in front of the
    kneecap. Works in normal AND leg_root (dragged) mode. Hold the bottle at hand_matrix / hand_upright."""
    q = dict(pose or {})
    k = max(0.0, min(1.0, float(k)))
    e0 = k * k * (3 - 2 * k)
    if q.get('leg_root'):                 # dragged: the body swings up behind the hip, turns to face the knee
        q['drag_tilt'] = float(q.get('drag_tilt', 90.0)) * (1 - e0) + 22.0 * e0
        q['drag_roll'] = float(q.get('drag_roll', 0.0) or 0.0) * (1 - e0) + 180.0 * e0
        q['bend'] = 50.0 * e0
        q['head_yaw'] = float(q.get('head_yaw', 0.0) or 0.0) * (1 - e0)
        q['head_pitch'] = 10.0 * e0
        q['leg_l'] = (6.0 * e0 + 70 * (1 - e0), 8.0)
        q['knee_l'] = 20.0
        a0 = q.get('arm_l', (0.0, 0.0))
        a0 = a0 if isinstance(a0, (tuple, list)) else (float(a0), 0.0)
        q['arm_l'] = (a0[0] * (1 - e0) + 30 * e0, a0[1] * (1 - e0) + 20 * e0)
        q['elbow_l'] = 40 * e0
    st, p = _resolve(style, q)
    if target is None:
        target = np.array(knee_point(st, p, 'r', out=0.35))
    target = np.array(target, float)
    rest = np.array(_pt(hand_matrix(st, p, side), 0, 0, 0))
    e = k * k * (3 - 2 * k)
    q = reach(q, side, tuple(rest + (target - rest) * e), st)
    q['head_pitch'] = float(q.get('head_pitch', 0.0) or 0.0) + 14 * e
    return q


def cuffed(pose=None, style='milo_boxers', behind=False):
    """Wrists together (handcuffs): in front of the pelvis, or behind the back. Cuffs at hand_matrix wrists."""
    q = dict(pose or {})
    st, p = _resolve(style, q)
    R = _root(p) @ _upper(p)
    z = -0.5 if behind else 0.5
    for sd, sx in (('l', -1), ('r', 1)):
        q = reach(q, sd, _pt(R, sx * 0.07, 2.55, z), st)
    q['hand_l'] = q['hand_r'] = 'fist'
    return q


def face_down_cry(pose=None, t=0.0, face_side=1.0):
    """Lying face-down on the rug (pos = floor point under the middle), head turned so one cheek is on the rug and
    the face reads from the side (face_side +1/-1), fists by the head, sob shudder with t. Tears: eye_points()."""
    ph = 2 * math.pi * float(t) * 2.4
    base = dict(pose or {})
    px, py, pz = base.get('pos', (0.0, 0.0, 0.0))
    q = plank(base, 90, y=py)
    q.update(head_yaw=78 * float(face_side), head_pitch=16, arm_l=(8, 26), arm_r=(8, 26), elbow_l=20,
             elbow_r=20, leg_l=(0, 6), leg_r=(0, 6), knee_l=12, knee_r=8, hand_l='fist', hand_r='fist',
             roll=1.5 * math.sin(ph), lift=0.03 * max(0.0, math.sin(ph)))
    q['face'] = base.get('face') or 'cry'
    return q


def slide_phone(pose=None, k=0.0):
    """Lying low on the floor (pos = floor point under the middle), head up looking ahead, right arm sliding
    forward along the floor (k 0 bent near the face -> 1 fully extended). Phone: phone_items(m=...) at
    hand_matrix, screen up."""
    k = max(0.0, min(1.0, float(k)))
    base = dict(pose or {})
    px, py, pz = base.get('pos', (0.0, 0.0, 0.0))
    q = plank(base, 88, y=py)
    q.update(head_pitch=-48, arm_r=(172 - 10 * (1 - k), -2), elbow_r=70 * (1 - k), arm_l=(80, 34), elbow_l=95,
             leg_l=(0, 8), leg_r=(0, 4), knee_l=10, knee_r=6)
    q['face'] = base.get('face') or 'scheming'
    return q


# =====================================================================================================================
# TWITCH FILM ADDITIONS (backward compatible: every key below defaults off; see briefs/API_TWITCH_cast.md)
#   pose keys: eye_l_squish / eye_r_squish 0..1 (lid squashes shut, cheek bunches up, brow clamps down),
#       eye_bags 0..1|True, eyepatch True|'l'|'r' (+ patch_jolt 0..1; the patch also jumps with the squish of the
#       covered eye), blush 0..1|True (+ blush_glow 0..1), mustache_fake True|rgb, mouth_open 0..1 (= mouth),
#       lod True (low-detail crowd path, same as crowd_items).
#   style keys: eye_bags rgb, beard rgb, shades True|rgb, mustache_fake rgb, combover rgb, brawn (bare-arm
#       thickness), leather {'color','tee','stud'} open biker vest, trench {'color','tee','print'} open trench coat
#       over a printed tee, sash {'color','trim'}.
#   faces: flat, nervous (/ \ + small O), scrunch (> < hard squint + gritted teeth), coy, gulp (pelican), grit.
#   styles: milo_tired, biker, cop_undercover (+ cop_undercover_nohat), banana_guy, shopper1..3, mob1..4, mayor.
#   helpers: twitch_k, twitch_jolt, eye_world, eye_frame, eye_out, blinker_point, hand_world, grip_frame, bottle_frame,
#       crowd_items, suit_arm (+ suit_arm_hand), poses stiff_walk, sprint, slap_patch, boss_sit, lean_in, missile,
#       flung, flail_throw, chug, pelican, hold_roses, whisper, nod, stare_lean.
# =====================================================================================================================
TW_PINK = (255, 96, 168)
TW_TAPE = (176, 178, 186)
TW_NAPKIN = (22, 22, 26)
TW_BAGS = (150, 104, 132)

_FACE.update({
    'flat': (1.0, 0.86, 0.0, (0.0, 0, 0.0, 0), 'line', 0.8),
    'nervous': (1.18, 1.22, 0.006, (0.05, -30, 0.05, -30), 'o', 0.62),
    'scrunch': (1.4, -1.0, -0.004, (-0.03, 34, -0.03, 34), 'grit', 1.0),
    'coy': (1.0, 0.5, -0.008, (0.036, -16, 0.036, -16), 'smile', 0.75),
    'gulp': (1.3, -1.0, 0.0, (0.04, -10, 0.04, -10), 'gulp', 1.0),
    'grit': (1.15, 1.1, 0.004, (0.0, 24, 0.0, 24), 'grit', 1.0),
})
_BROW_H.update({'nervous': 0.03, 'scrunch': 0.034, 'coy': 0.026, 'grit': 0.032})
_ALIAS.update({'neutral_flat': 'flat', 'blank': 'flat', 'dead_eyed': 'deadpan', 'tired': 'deadpan',
               'anxious': 'nervous', 'confess': 'nervous', 'squint_panic': 'scrunch', 'bashful': 'coy',
               'shy': 'coy', 'pelican': 'gulp', 'grimace': 'grit'})
EXPRESSIONS = tuple(_FACE) + tuple(_ALIAS)


def _tw_any(p):
    return any(p.get(k) for k in ('eye_l_squish', 'eye_r_squish', 'eyepatch', 'eye_bags', 'blush',
                                  'mustache_fake', 'patch_jolt'))


def _tw_style(st):
    return any(st.get(k) for k in ('eye_bags', 'beard', 'shades', 'mustache_fake', 'combover'))


def _tw_squish(p, s):
    v = p.get('eye_l_squish' if s < 0 else 'eye_r_squish')
    return max(0.0, min(1.0, float(v or 0.0)))


def _tw_patch_side(p):
    e = p.get('eyepatch')
    if not e:
        return 0
    return 1 if e in ('r', 'right') else -1


def _tw_squish_eye(place, x, y, ew, eh, blink, sq, s, ink, nk, disc):
    """One eye squashing shut: the open oval loses its top (lid comes down + flattens), a thick lid bar widens on
    top; fully shut = a fat flat bar, a little bowed, with two crow's-feet ticks on the outer side."""
    out = []
    full = 0.07 * eh * (1.0 - blink)
    h = full * (1.0 - sq)
    wid = 0.05 * ew * (1.0 + 0.45 * sq)
    if h > 0.016:
        yb = y - full * 0.5                                    # bottom of the eye stays put, the lid comes down
        out.append(_mesh(disc, place(x, yb + h * 0.5) @ scale_m(0.025 * ew * (1 + 0.25 * sq), h / 2, 0.012), ink, **nk))
        out.append(_flat(place(x, yb + h, 0.008), (wid * 1.1, 0.012 + 0.012 * sq, 0.012), ink, **nk))
    else:
        yl = y - full * 0.32
        for v in (-1, 1):                                      # bowed shut lid (slight down-curve)
            out.append(_flat(place(x + v * wid * 0.3, yl - 0.004, 0.008, -v * 10), (wid * 0.64, 0.03, 0.012), ink, **nk))
        for i, a in enumerate((18, -14)):                      # crow's feet on the outer corner
            out.append(_flat(place(x + s * (wid * 0.62 + 0.016), yl + (0.012 if i == 0 else -0.012), 0.008,
                                   s * a), (0.034, 0.01, 0.01), ink, **nk))
    return out


def _tw_mouth(mk, p, place, ink, nk, w):
    out = []
    y = MOUTH_Y
    if mk == 'grit':                                           # clenched teeth grimace, corners pulled DOWN
        gw, gh = 0.2, 0.07
        out.append(_flat(place(0, y, 0.003), (gw, gh, 0.01), ink, **nk))
        out.append(_flat(place(0, y, 0.008), (gw - 0.024, gh - 0.024, 0.01), TEETH, unlit=True, **nk))
        out.append(_flat(place(0, y, 0.012), (gw - 0.024, 0.008, 0.006), ink, **nk))
        for i in range(-2, 3):
            out.append(_flat(place(i * 0.034, y, 0.012), (0.006, gh - 0.024, 0.006), ink, **nk))
        for s in (-1, 1):
            out.append(_flat(place(s * (gw / 2 + 0.01), y - 0.03, 0.004, -s * 50), (0.045, 0.014, 0.012), ink, **nk))
    elif mk == 'smile':                                        # small closed smile (coy)
        for s in (-1, 1):
            out.append(_flat(place(s * w * 0.26, y + 0.006, 0.004, s * 16), (w * 0.56, 0.015, 0.012), ink, **nk))
    else:                                                      # gulp: huge round open mouth (pelican)
        m = p.get('mouth')
        m = 1.0 if m is None else float(m)
        r = 0.05 + 0.07 * m
        out.append(_mesh(_disc_geo(), place(0, y - 0.02, 0.004) @ scale_m(r * 0.95, r, 0.01), (70, 18, 26), **nk))
        out.append(_mesh(_disc_geo(), place(0, y - 0.02, 0.0) @ scale_m(r * 0.95 + 0.014, r + 0.014, 0.01), ink, **nk))
        out.append(_mesh(_disc_geo(), place(0, y - 0.02 - r * 0.45, 0.008) @ scale_m(r * 0.55, r * 0.3, 0.01),
                         (226, 96, 116), **nk))
    return out


def _tw_head_extras(st, p, hm, skin):
    """Cheek bunch, eye bags, eyepatch, blush, fake mustache, beard, shades, comb-over (head-local frame)."""
    out = []
    nk = dict(cast=False)
    expr = _ALIAS.get(p['face'], p['face'])
    ew, eh, edy, _b, mk, mw = _FACE.get(expr, _FACE['neutral'])
    lx, ly = p.get('look', (0.0, 0.0)) or (0.0, 0.0)
    ps = _tw_patch_side(p)

    def place(x, y, dz=0.0, roll=0.0, yaw=0.0):
        return hm @ trans(x, y, _front_z(y) + 0.004 + dz) @ rot_y(yaw) @ rot_z(roll)
    cheek = _shade(skin, 1.07)
    for s in (-1, 1):
        sq = 1.0 if expr == 'scrunch' else _tw_squish(p, s)
        ex = s * EYE_X + 0.016 * float(lx)
        ey = EYE_Y + edy + 0.012 * float(ly)
        if sq > 0.02 and ps != s:                              # cheek bunches up under the squished eye
            out.append(_mesh(_ico(), place(ex + s * 0.012, ey - 0.085 + 0.02 * sq, -0.012) @
                             scale_m(0.075 * (0.6 + 0.4 * sq), 0.04 * sq + 0.01, 0.03 * sq + 0.006), cheek, **nk))
            out.append(_flat(place(ex, ey - 0.056 + 0.016 * sq, 0.03 * sq, -s * 6), (0.05 + 0.02 * sq, 0.011, 0.01),
                             _shade(skin, 0.72), **nk))
        bags = p.get('eye_bags', None)
        bags = (1.0 if st.get('eye_bags') else 0.0) if bags is None else (1.0 if bags is True else float(bags))
        if bags > 0.01 and ps != s:                            # tired purple crescents under the eyes
            bc = _lerp3(skin, st.get('eye_bags') if isinstance(st.get('eye_bags'), tuple) else TW_BAGS, 0.8 * bags)
            yb = ey - 0.058
            out.append(_flat(place(ex, yb - 0.008, 0.002), (0.05, 0.02, 0.008), bc, **nk))
            for v in (-1, 1):
                out.append(_flat(place(ex + v * 0.03, yb, 0.002, v * 32), (0.03, 0.018, 0.008), bc, **nk))
            out.append(_flat(place(ex, yb - 0.022, 0.004), (0.046, 0.008, 0.008), _shade(bc, 0.82), **nk))
    if ps:                                                     # black napkin square + grey duct-tape strip
        j = max(float(p.get('patch_jolt') or 0.0), _tw_squish(p, ps))
        jy = 0.035 * j
        ex, ey = ps * (EYE_X + 0.012), EYE_Y + 0.004
        P = (hm @ trans(ex, ey + jy, _front_z(ey) + 0.03) @ rot_y(ps * 16) @ rot_z(ps * (-6 + 10 * j))
             @ scale_m(1 + 0.12 * j, 1 - 0.18 * j, 1))
        out.append(_flat(P, (0.2, 0.19, 0.02), TW_NAPKIN, **nk))
        out.append(_flat(P @ trans(-ps * 0.05, 0.05, 0.011) @ rot_z(20), (0.05, 0.008, 0.002), (70, 70, 78), **nk))
        out.append(_flat(P @ trans(0, 0.0, 0.016) @ rot_z(ps * 32), (0.34, 0.056, 0.012), TW_TAPE, **nk))
        for v in (-1, 1):                                      # torn tape ends
            out.append(_flat(P @ trans(0, 0.0, 0.017) @ rot_z(ps * 32) @ trans(v * 0.168, 0.0, 0) @ rot_z(18 * v),
                             (0.02, 0.06, 0.012), _shade(TW_TAPE, 0.86), **nk))
        out.append(_flat(hm @ trans(ps * 0.27, ey + 0.11 + jy, -0.0) @ rot_y(ps * 78) @ rot_z(ps * 26),
                         (0.16, 0.056, 0.012), TW_TAPE, **nk))         # tape continues round the temple
    bl = p.get('blush')
    if bl:
        k = 1.0 if bl is True else max(0.0, float(bl))
        g = _ease_back(min(1.0, k)) if k < 1.0 else 1.0
        for s in (-1, 1):
            out.append(_flat(place(s * 0.15, -0.085, 0.006, s * 4, s * 18) @ scale_m(max(0.0, g)), (0.095, 0.075, 0.012),
                             TW_PINK, unlit=True, emit=0.4, **nk))
        bg = float(p.get('blush_glow') or 0.0)
        if bg > 0:
            import avatar
            for s in (-1, 1):
                out.append({'kind': 'quad', 'size': (0.5, 0.5), 'img': avatar._glow_img(), 'tex_key': ('avatar_glow',),
                            'm': place(s * 0.15, -0.085, 0.06), 'billboard': True, 'blend': 'add', 'unlit': True,
                            'alpha': 0.4 * bg, 'cast': False, 'emit': 1.0, 'color': (255, 120, 190)})
    mf = p.get('mustache_fake') or st.get('mustache_fake')
    if mf:                                                     # blocky stick-on mustache, a little crooked
        mc = mf if isinstance(mf, tuple) else (56, 36, 24)
        y = MOUTH_Y + 0.072
        M = hm @ trans(0.004, y, _front_z(y) + 0.03) @ rot_z(-4)
        out.append(_flat(M, (0.22, 0.06, 0.04), mc, **nk))
        out.append(_flat(M @ trans(0, 0.02, 0.012), (0.2, 0.016, 0.03), _shade(mc, 1.35), **nk))
        for v in (-1, 1):
            out.append(_flat(M @ trans(v * 0.118, -0.024, 0.0) @ rot_z(v * 8), (0.05, 0.065, 0.038), _shade(mc, 0.85),
                             **nk))
    bd = st.get('beard')
    if bd:                                                     # chunky faceted beard (mouth stays visible)
        sh = _shade(bd, 0.86)
        out.append(_mesh(_ico(), hm @ trans(0, -0.42, 0.14) @ scale_m(0.25, 0.22, 0.19), bd))
        out.append(_mesh(_ico(), hm @ trans(0, -0.55, 0.2) @ rot_y(36) @ scale_m(0.15, 0.13, 0.12), sh))
        for s in (-1, 1):
            out.append(_mesh(_ico(), hm @ trans(s * 0.22, -0.25, 0.05) @ rot_z(s * 10) @ scale_m(0.085, 0.2, 0.17),
                             sh if s > 0 else bd))
        y = MOUTH_Y + 0.058
        out.append(_flat(hm @ trans(0, y, _front_z(y) + 0.02), (0.26, 0.05, 0.05), bd, **nk))
        for s in (-1, 1):
            out.append(_flat(hm @ trans(s * 0.135, y - 0.05, _front_z(y) - 0.005) @ rot_z(s * 14), (0.05, 0.12, 0.06),
                             bd, **nk))
    sc = st.get('shades')
    if sc:                                                     # flat black sunglasses with a glint
        col = sc if isinstance(sc, tuple) else (16, 16, 20)
        y = EYE_Y + 0.004
        for s in (-1, 1):
            out.append(_flat(hm @ trans(s * (EYE_X + 0.004), y, _front_z(y) + 0.03) @ rot_y(s * 6),
                             (0.13, 0.085, 0.016), col, **nk))
            out.append(_flat(hm @ trans(s * (EYE_X + 0.004) - 0.03, y + 0.02, _front_z(y) + 0.04) @ rot_z(35),
                             (0.05, 0.01, 0.004), (230, 236, 255), unlit=True, **nk))
            out.append(_flat(hm @ trans(s * 0.29, y + 0.02, 0.06) @ rot_y(s * 90), (0.3, 0.02, 0.016), col, **nk))
        out.append(_flat(hm @ trans(0, y + 0.02, _front_z(y) + 0.03), (0.06, 0.02, 0.016), col, **nk))
    co = st.get('combover')
    if co:                                                     # four thin strands combed over a bald dome
        for i, z in enumerate((0.16, 0.06, -0.04, -0.14)):
            n = 4
            for k in range(n):
                a0, a1 = math.radians(-62 + 30 * k), math.radians(-62 + 30 * (k + 1))
                pts = [(0.3 * math.sin(a), 0.1 + 0.33 * math.cos(a)) for a in (a0, a1)]
                cx, cy = (pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2
                ang = math.degrees(math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0]))
                ln = math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]) + 0.02
                rz = 1.0 - 0.6 * abs(z) / 0.3
                out.append(_flat(hm @ trans(cx * rz, cy, z) @ rot_z(ang), (ln, 0.022, 0.05),
                                 co if (i + k) % 2 else _shade(co, 0.86)))
    return out


# ---------------------------------------------------------------- outfits: biker vest, open trench + print, sash
def _notacop_img():
    img = _PRINTS.get('notacop')
    if img is not None:
        return img
    S = 256
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, S, S), fill=(250, 250, 246, 255))
    d.text((S / 2, S * 0.3), 'NOT A', font=_font(64), fill=(16, 16, 20, 255), anchor='mm')
    d.text((S / 2, S * 0.68), 'COP', font=_font(112), fill=(16, 16, 20, 255), anchor='mm')
    _PRINTS['notacop'] = img
    return img


def _tw_trench_tails(st, p, R):
    tc = st['trench']['color']
    out = [_mesh(_loft(('coathip',), [(2.12, 0.41, 0.25), (2.6, 0.415, 0.252)], shape=('oct', 0.62, 0.6)), R, tc)]
    for sd in ('l', 'r'):
        out.append(_mesh(_loft(('trenchtail',), [(0.04, 0.26, 0.26, 0, -0.01), (-1.05, 0.3, 0.29, 0, -0.03)],
                               shape=('ngon', 7)), _thigh_m(p, sd), tc))
    return out


def _tw_outfit_items(st, U, R):
    out = []
    lv = st.get('leather')
    if lv:
        vc, tee = lv['color'], lv.get('tee', st.get('shirt'))
        rings = [(2.62, 0.415, 0.252), (2.9, 0.42, 0.256), (3.4, 0.48, 0.276), (3.76, 0.52, 0.284), (3.95, 0.5, 0.254)]
        out.append(_mesh(_loft(('lvest',), rings, shape=('oct', 0.62, 0.6)), U, vc))
        out.append(_mesh(_panel_geo('lvtee', [(-0.13, 3.97), (0.13, 3.97), (0.11, 2.62), (-0.11, 2.62)], dz=0.034),
                         U, tee))
        for sx in (-1, 1):
            out.append(_mesh(_panel_geo(('lvlap', sx), [(sx * 0.12, 3.98), (sx * 0.3, 3.97), (sx * 0.2, 3.35),
                                                        (sx * 0.11, 3.3)][::sx], dz=0.045), U, _shade(vc, 1.35)))
            for y in (3.1, 2.85):                              # silver studs / snaps
                out.append(_mesh(_disc_geo(), U @ trans(sx * 0.17, y, float(np.interp(y, *_TORSO_FZ)) + 0.05)
                                 @ scale_m(0.025, 0.025, 0.01), lv.get('stud', (210, 214, 222))))
        out.append(_mesh(_panel_geo('lvpatch', [(0.2, 3.62), (0.36, 3.62), (0.36, 3.5), (0.2, 3.5)], dz=0.05), U,
                         (200, 40, 40)))
    tr = st.get('trench')
    if tr:
        tc, tee = tr['color'], tr.get('tee', SHIRT_W)
        out.append(_mesh(_panel_geo('trtee', [(-0.27, 3.98), (0.27, 3.98), (0.25, 2.6), (-0.25, 2.6)], dz=0.014),
                         U, tee))
        if tr.get('print', True):
            y = 3.42
            out.append({'kind': 'quad', 'size': (0.5, 0.5), 'img': _notacop_img(), 'tex_key': ('toonprint', 'notacop'),
                        'm': U @ trans(0, y, float(np.interp(y, *_TORSO_FZ)) + 0.03) @ rot_x(-3), 'cast': False})
        for sx in (-1, 1):
            out.append(_mesh(_panel_geo(('trlap', sx), [(sx * 0.24, 3.99), (sx * 0.4, 3.95), (sx * 0.34, 3.05),
                                                        (sx * 0.26, 3.02)][::sx], dz=0.04), U, _shade(tc, 1.1)))
            out.append(_mesh(_panel_geo(('trlap2', sx), [(sx * 0.255, 2.98), (sx * 0.34, 2.98), (sx * 0.34, 2.5),
                                                         (sx * 0.255, 2.5)][::sx], dz=0.04), U, _shade(tc, 1.04)))
        for sx in (-1, 1):                                     # belt ends knotted at the sides
            out.append(_flat(U @ trans(sx * 0.38, 2.86, 0.2) @ rot_y(sx * 30), (0.2, 0.09, 0.04), _shade(tc, 0.8)))
    sa = st.get('sash')
    if sa:
        sc, trim = sa['color'], sa.get('trim', (250, 210, 70))
        out.append(_mesh(_panel_geo('sash', [(-0.4, 3.9), (-0.24, 3.98), (0.36, 2.98), (0.22, 2.88)], dz=0.04), U, sc))
        out.append(_mesh(_panel_geo('sasht', [(-0.33, 3.96), (-0.3, 3.97), (0.3, 2.93), (0.27, 2.92)], dz=0.046), U, trim))
        y = 2.98
        out.append(_mesh(_disc_geo(), U @ trans(0.29, y, float(np.interp(y, *_TORSO_FZ)) + 0.06)
                         @ scale_m(0.09, 0.09, 0.02), trim))
        out.append(_mesh(_disc_geo(), U @ trans(0.29, y, float(np.interp(y, *_TORSO_FZ)) + 0.075)
                         @ scale_m(0.05, 0.05, 0.02), sc))
    return out


# ---------------------------------------------------------------- styles
TWITCH = {}
TWITCH['milo_tired'] = dict(MILO, name='milo_tired', eye_bags=TW_BAGS, face='deadpan')
TWITCH['biker'] = {'name': 'biker', 'skin': (222, 170, 130), 'hair': None, 'beard': (92, 58, 36),
                   'shirt': (60, 62, 68), 'sleeve_len': 0.0, 'pants': (58, 86, 140), 'shoes': (44, 32, 26),
                   'shoe_kind': 'boot', 'belt': (30, 24, 20), 'brawn': 1.45, 'puff': 1.14,
                   'leather': {'color': (40, 32, 30), 'tee': (60, 62, 68)}, 'face': 'deadpan', 'scale': 1.35}
TWITCH['cop_undercover'] = {'name': 'cop_undercover', 'skin': (232, 190, 156), 'hair': ('short', (70, 48, 34)),
                            'hat': ('fedora', (150, 116, 74)), 'shirt': (204, 174, 120), 'sleeve_len': 2.0,
                            'pants': (70, 64, 60), 'shoes': (40, 30, 24),
                            'trench': {'color': (204, 174, 120), 'tee': (250, 250, 246)},
                            'mustache_fake': (56, 36, 24), 'face': 'deadpan', 'scale': 1.04}
TWITCH['cop_undercover_nohat'] = dict(TWITCH['cop_undercover'], name='cop_undercover_nohat', hat=None)
TWITCH['banana_guy'] = {'name': 'banana_guy', 'skin': (214, 166, 128), 'hair': ('curly', (40, 28, 22)),
                        'shirt': (252, 214, 50), 'sleeve_len': 0.45, 'pants': (196, 172, 128), 'shorts': True,
                        'shoes': (240, 240, 240), 'glasses': True, 'face': 'neutral', 'scale': 0.97}
TWITCH['shopper1'] = {'name': 'shopper1', 'skin': (244, 210, 186), 'hair': ('ponytail', (200, 120, 60)),
                      'shirt': (236, 120, 150), 'sleeve_len': 2.0, 'pants': (70, 90, 140), 'shoes': (250, 250, 250),
                      'face': 'neutral', 'scale': 0.95}
TWITCH['shopper2'] = {'name': 'shopper2', 'skin': (170, 116, 80), 'hair': ('bald', (40, 34, 30)),
                      'shirt': (90, 150, 200), 'sleeve_len': 0.45, 'pants': (130, 120, 104), 'shoes': (90, 60, 44),
                      'moustache': (40, 34, 30), 'face': 'neutral', 'scale': 1.04}
TWITCH['shopper3'] = {'name': 'shopper3', 'skin': (232, 196, 172), 'hair': ('bun', (214, 214, 222)),
                      'shirt': (150, 100, 190), 'sleeve_len': 2.0, 'pants': (110, 110, 130), 'shoes': (70, 50, 70),
                      'glasses': True, 'face': 'neutral', 'scale': 0.92}
SHOPPERS = ['banana_guy', 'shopper1', 'shopper2', 'shopper3']
_MOB = dict(face='deadpan', cuffs=SHIRT_W)
TWITCH['mob1'] = _suit('mob1', (226, 186, 160), ('short', (34, 28, 26)), hat=('fedora', (24, 24, 28)), **_MOB)
TWITCH['mob2'] = _suit('mob2', (120, 80, 56), ('buzz', (30, 24, 22)), shades=True, scale=1.06, **_MOB)
TWITCH['mob3'] = _suit('mob3', (240, 206, 180), ('bald', (90, 70, 60)), moustache=(70, 50, 40), scale=1.14,
                       **_MOB)
TWITCH['mob4'] = _suit('mob4', (200, 150, 110), ('side', (20, 20, 24)), hat=('fedora', (40, 40, 46)), shades=True,
                       scale=0.98, **_MOB)
MOBSTERS = ['mob1', 'mob2', 'mob3', 'mob4']
TWITCH['mobster'] = dict(TWITCH['mob1'], name='mobster')
TWITCH['mayor'] = _suit('mayor', (240, 200, 176), ('bald', (96, 84, 74)), combover=(96, 84, 74),
                        shirt=(48, 56, 92), pants=(44, 50, 84), tie=(190, 30, 40), cuffs=SHIRT_W,
                        sash={'color': (200, 34, 44), 'trim': (250, 206, 70)}, face='neutral', scale=0.97)
TWITCH['mayor']['suit'] = dict(TWITCH['mayor']['suit'], lapel=(60, 70, 110))
TOON_STYLES.update(TWITCH)


# ---------------------------------------------------------------- twitch timing
def twitch_k(g, cue_times, shut=2 / 30, open=2 / 30, hold=1 / 30):
    """Lid squish 0..1 at time g for a list of twitch click times: ramps shut over `shut` s before each cue, is
    FULLY shut for `hold` s centred on the cue, pops open over `open` s. Feed it to eye_l_squish / eye_r_squish."""
    g = float(g)
    k = 0.0
    for c in cue_times or ():
        c = float(c)
        a, b = c - hold / 2, c + hold / 2
        if a - shut <= g < a:
            u = (g - (a - shut)) / max(shut, 1e-6)
            k = max(k, u * u * (3 - 2 * u))
        elif a <= g <= b:
            return 1.0
        elif b < g < b + open:
            u = (g - b) / max(open, 1e-6)
            k = max(k, 1.0 - u * u * (3 - 2 * u))
    return k


def twitch_jolt(g, cue_times, amp=5.0, decay=0.16):
    """Small head jolt (degrees, add to head_pitch; half of it to roll) kicked on every cue, decaying in `decay` s."""
    v = 0.0
    for c in cue_times or ():
        dt = float(g) - float(c) + 1 / 30
        if 0 <= dt < decay:
            u = dt / decay
            v += amp * math.sin(math.pi * min(1.0, u * 2.2)) * (1 - u)
    return v


# ---------------------------------------------------------------- landmarks
def _side_s(side):
    return -1 if side in ('l', 'left', -1) else 1


def eye_frame(style, pose=None, side='l'):
    """Rigid 4x4 at the centre of an eye on the face surface: +Z out of the face, +Y head up, +X = head +X (the
    rig's right). The outward direction (away from the nose) is eye_out(style, pose, side). Scale-free."""
    st, p = _resolve(style, pose)
    hm = _root(p) @ _upper(p) @ _head_local(p)
    s = _side_s(side)
    expr = _ALIAS.get(p['face'], p['face'])
    edy = _FACE.get(expr, _FACE['neutral'])[2]
    y = EYE_Y + edy
    return _rigid(hm @ trans(s * EYE_X, y, _front_z(y) + 0.02))


def eye_out(style, pose=None, side='l'):
    """Unit world vector from the eye toward the outside of the face (the way the blinker arrow points)."""
    v = eye_frame(style, pose, side)[:3, 0] * _side_s(side)
    return tuple(float(x) for x in v)


def eye_world(style, pose=None, side='l', out=0.0):
    """World xyz of an eye centre (on the face; out = extra world distance along the face normal)."""
    M = eye_frame(style, pose, side)
    return tuple(float(v) for v in M[:3, 3] + M[:3, 2] * float(out))


def blinker_point(style, pose=None, side='l', gap=0.42, up=0.05, out=0.12):
    """World point BESIDE the eye (outside of the face, past the temple) for the orange blinker arrow. gap/up/out
    are world units scaled by the character scale. Point the arrow along eye_out(style, pose, side)."""
    st, p = _resolve(style, pose)
    M = eye_frame(st, p, side)
    k = p['_s'] * p['_hs']
    v = M[:3, 3] + (M[:3, 0] * _side_s(side) * gap + M[:3, 1] * up + M[:3, 2] * out) * k
    return tuple(float(x) for x in v)


def hand_world(style, pose=None, side='r'):
    """World xyz of the mitt centre (grip point for held props). For a 4x4 use hand_matrix / hand_upright."""
    return tuple(float(v) for v in hand_matrix(style, pose, side)[:3, 3])


def grip_frame(style, pose=None):
    """Two-handed grip (golf club, bat): 4x4 at the midpoint between the mitts, +Y from the left hand toward the
    right hand (shaft direction), +Z ~ body forward. Use for stare_lean(prop='club')."""
    st, p = _resolve(style, pose)
    a, b = np.array(hand_world(st, p, 'l')), np.array(hand_world(st, p, 'r'))
    y = b - a
    y /= (np.linalg.norm(y) + 1e-9)
    f = _rigid(_root(p) @ _upper(p))[:3, 2]
    z = f - y * np.dot(f, y)
    z /= (np.linalg.norm(z) + 1e-9)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = np.cross(y, z), y, z, (a + b) / 2
    return M


BOTTLE_L = 0.9


def bottle_frame(style, pose=None, k=1.0):
    """4x4 (scaled by the character) of the water bottle for chug(): origin = bottle centre, +Y toward the cap,
    cap tip at local y = BOTTLE_L/2 sitting in the mouth. k 0..1 = how far it is tipped up."""
    st, p = _resolve(style, pose)
    k = max(0.0, min(1.0, float(k)))
    B = _rigid(_root(p) @ _upper(p))
    up, fwd, xa = B[:3, 1], B[:3, 2], B[:3, 0]
    a = math.radians(70 - 40 * k)                          # base direction from the mouth: forward-up -> up
    base = up * math.cos(a) + fwd * math.sin(a)
    s = p['_s']
    cap = np.array(mouth_point(st, p, out=0.06))
    Y = -base
    M = np.eye(4)
    M[:3, 1] = Y
    M[:3, 0] = xa
    M[:3, 2] = np.cross(xa, Y)
    M[:3, 3] = cap - Y * BOTTLE_L / 2 * s
    return M @ scale_m(s)


# ---------------------------------------------------------------- low-detail crowd path
def crowd_items(style, pose=None):
    """LOW-DETAIL body for crowds (40 mobsters): ~20 items instead of ~40. Same silhouette, pose keys and
    landmarks; face = eyes/brows/mouth bars only, suit = shirt V + tie, hats/shades kept, no prints/hair detail.
    Same as avatar_items(style, dict(pose, lod=True))."""
    st, p = _resolve(style, pose)
    return _tw_crowd(st, p)


def _tw_crowd(st, p):
    skin = st.get('skin', SKIN)
    shirt, pants = st.get('shirt', (66, 150, 240)), st.get('pants', (40, 56, 110))
    pf = float(st.get('puff', 1.0))
    sl = float(st.get('sleeve_len', 0.45))
    nk = dict(cast=False)
    R = _root(p)
    U = R @ _upper(p)
    out = [_mesh(_pelvis_geo(pf), R, pants), _mesh(_torso_geo(pf, pf), U, shirt)]
    for sd in ('l', 'r'):
        t, s, so = _thigh_m(p, sd), _shin_m(p, sd), _sole_m(p, sd)
        out.append(_mesh(_limb_geo('thigh', THIGH_L + 0.04, 0.2, 0.15, k=pf, top=0.0), t, pants))
        out.append(_mesh(_limb_geo('shin', SHIN_L + 0.04, 0.155, 0.115, k=pf, top=0.04), s, pants))
        out.append(_mesh(_shoe_geo(st.get('shoe_kind', 'sneaker') if st.get('shoe_kind') != 'sock' else 'sneaker'),
                         so, st.get('shoes', (246, 246, 248)), **nk))
        a, f, h = _arm_base(p, sd), _fore_m(p, sd), _hand_m(p, sd)
        ac = shirt if sl >= 1.5 else skin
        out.append(_mesh(_limb_geo('upperL', UPPER_L + 0.03, 0.15, 0.125, k=pf, top=0.03), a, ac))
        out.append(_mesh(_limb_geo('foreL', FORE_L + 0.04, 0.115, 0.09, k=pf, top=0.05), f, ac))
        out.append(_mesh(_hand_geo(1.0), h, st.get('hands', skin), **nk))
    su = st.get('suit')
    if su:
        out.append(_mesh(_panel_geo('vshirt', [(-0.15, 3.98), (0.15, 3.98), (0.0, 3.3)]), U, su['shirt'], **nk))
        out.append(_mesh(_panel_geo('tie', [(-0.03, 3.86), (0.03, 3.86), (0.05, 3.5), (0.0, 3.42), (-0.05, 3.5)],
                                    dz=0.028), U, su['tie'], **nk))
    hm = U @ _head_local(p)
    out.append(_mesh(_limb_geo('neck', 0.45, 0.105, 0.115, n=6), U @ trans(0, NECK_Y + 0.42, 0), skin, **nk))
    out.append(_mesh(_head_geo(), hm, skin))
    expr = _ALIAS.get(p['face'], p['face'])
    ew, eh, edy, (bl, al, br, ar), mk, mw = _FACE.get(expr, _FACE['neutral'])

    def place(x, y, dz=0.0, roll=0.0):
        return hm @ trans(x, y, _front_z(y) + 0.006 + dz) @ rot_z(roll)
    if st.get('shades'):
        out.append(_flat(place(0, EYE_Y + 0.004, 0.025), (0.34, 0.085, 0.016), (16, 16, 20), **nk))
    else:
        for s_ in (-1, 1):
            out.append(_flat(place(s_ * EYE_X, EYE_Y + edy, 0.004), (0.05 * ew, max(0.016, 0.07 * max(eh, 0.2)), 0.012),
                             INK, **nk))
    for s_, dy, ang in ((-1, bl, al), (1, br, ar)):
        out.append(_flat(place(s_ * (EYE_X + 0.004), BROW_Y + dy, 0.02, s_ * ang), (0.094, 0.026, 0.016), INK, **nk))
    out.append(_flat(place(0, MOUTH_Y, 0.004), (0.1 * mw, 0.016, 0.012), INK, **nk))
    hat, hair = st.get('hat'), st.get('hair')
    if hat and hat[0] == 'fedora':
        out.append(_mesh(_loft(('fedcrown',), [(0.22, 0.31, 0.33), (0.46, 0.3, 0.32), (0.58, 0.27, 0.27, 0, 0, 0),
                                               (0.64, 0.2, 0.2, 0, 0, -0.03)], shape=('oct', 0.6, 0.62)),
                         hm @ trans(0, 0, -0.02), hat[1]))
        out.append(_mesh(_loft(('fedbrim',), [(-0.012, 0.47, 0.49), (0.012, 0.47, 0.49)], shape=('ngon', 10)),
                         hm @ trans(0, 0.23, -0.02) @ rot_x(-4), _shade(hat[1], 1.15)))
    elif hat:
        out += _hair_items(st, hm, p['_hs'])
    elif hair:
        if hair[0] == 'bald':
            out.append(_mesh(_fringe_geo(), hm, hair[1]))
        else:
            out.append(_mesh(_hair_cap_geo(1.045, 0.29, -0.12), hm, hair[1]))
    return out


# ---------------------------------------------------------------- the lone suited arm (SUV grab)
def suit_arm(m, fwd=0.0, side=0.0, elbow=0.0, grip=0.0, scale=1.0, sleeve=SUIT, skin=(226, 186, 160)):
    """A lone suited arm sticking out of nowhere (the SUV door): m = 4x4 at the shoulder end (the arm hangs along
    local -Y, +Z forward). fwd/side/elbow in deg like arm_r/elbow_r; grip 0 open mitt .. 1 fist. Returns items;
    suit_arm_hand(...) gives the mitt 4x4 (hand_matrix convention) to place what it grabs."""
    A = np.asarray(m, float) @ scale_m(scale) @ rot_x(-fwd) @ rot_z(side)
    F = A @ trans(0, -UPPER_L, 0) @ rot_x(-elbow)
    H = F @ trans(0, -FORE_L, 0)
    out = [_mesh(_limb_geo('upperL', UPPER_L + 0.03, 0.15, 0.125, top=0.03), A, sleeve),
           _mesh(_limb_geo('foreL', FORE_L + 0.04, 0.115, 0.09, top=0.05), F, sleeve),
           _mesh(_limb_geo('shirtcuff', 0.09, 0.098, 0.098), F @ trans(0, -FORE_L + 0.07, 0), SHIRT_W),
           _mesh(_fist_geo() if grip > 0.5 else _hand_geo(), H, skin)]
    return out


def suit_arm_hand(m, fwd=0.0, side=0.0, elbow=0.0, scale=1.0):
    A = np.asarray(m, float) @ scale_m(scale) @ rot_x(-fwd) @ rot_z(side)
    return _rigid(A @ trans(0, -UPPER_L, 0) @ rot_x(-elbow) @ trans(0, -FORE_L - HAND_C, 0))


# ---------------------------------------------------------------- pose helpers
def _body_pt(style, q, x, y, z):
    st, p = _resolve(style, q)
    return _pt(_root(p) @ _upper(p), x, y, z)


def _reach_k(p0, side, tgt, style, k, hand=None):
    q = reach(p0, side, tgt, style)
    k = max(0.0, min(1.0, float(k)))
    if k < 1.0:
        f, sd = q['arm_' + side]
        a0 = _pair(p0.get('arm_' + side, (0.0, 0.0)))
        q['arm_' + side] = (a0[0] + (f - a0[0]) * k, a0[1] + (sd - a0[1]) * k)
        for key in ('elbow_', 'twist_'):
            q[key + side] = float(p0.get(key + side, 0.0) or 0.0) * (1 - k) + q[key + side] * k
    if hand:
        q['hand_' + side] = hand
    return q


def stiff_walk(pose=None, t=0.0, speed=1.0, basket=True):
    """Robot-stiff 'act normal' walk: straight legs +-18, tiny knee, rigid torso with a little roll, right arm swings
    stiff. basket=True: left forearm up at 80 deg, fist at the hip front holding a basket handle (hand_world 'l')."""
    a = 2 * math.pi * speed * float(t)
    s = math.sin(a)
    base = dict(pose or {})
    q = _with(base, leg_l=(18 * s, 0), leg_r=(-18 * s, 0), knee_l=4 + 10 * max(0.0, -math.cos(a)),
              knee_r=4 + 10 * max(0.0, math.cos(a)), arm_r=(16 * s, 5), elbow_r=3, arm_l=(-16 * s, 5), elbow_l=3,
              roll=float(base.get('roll', 0.0) or 0.0) + 2.0 * s, head_pitch=0.0,
              lift=float(base.get('lift', 0.0) or 0.0) + 0.04 * abs(s))
    if basket:
        q.update(arm_l=(6 + 3 * s, 12), elbow_l=80, hand_l='fist')
    return q


def sprint(pose=None, t=0.0, speed=2.4):
    """Flat-out panic sprint: huge strides, high back-kicks, arms pumping, strong forward lean, head up."""
    a = 2 * math.pi * speed * float(t)
    s, c = math.sin(a), math.cos(a)
    base = dict(pose or {})
    return _with(base, leg_l=(58 * s, 0), leg_r=(-58 * s, 0), knee_l=24 + 95 * max(0.0, -c),
                 knee_r=24 + 95 * max(0.0, c), arm_l=(-70 * s, 10), arm_r=(70 * s, 10), elbow_l=95, elbow_r=95,
                 hand_l='fist', hand_r='fist', bend=20, pitch=float(base.get('pitch', 0.0) or 0.0) + 6,
                 head_pitch=-18, lift=float(base.get('lift', 0.0) or 0.0) + 0.22 * abs(s))


def slap_patch(pose=None, k=1.0, style='milo_tired', side='l'):
    """Hand slapped flat over the eye (k 0..1 from hanging): the eyepatch moment. Put 'eyepatch': True on at k>=1."""
    p0 = dict(pose or {})
    st, p = _resolve(style, p0)
    tgt = eye_world(st, p, side, out=0.14 * p['_s'])
    return _reach_k(p0, side, tgt, style, k)


def boss_sit(pose=None, seat_y=1.45, table_y=None, style='milo_tired'):
    """Seated at the head of the table, back straight, hands folded on the table top in front of the chest
    (table_y = world table-top height; default seat_y + 1.0). pos x/z = seat point under the hips."""
    q = sit(pose, seat_y)
    q.update(bend=0.0, head_pitch=0.0)
    ty = float(seat_y) + 1.0 if table_y is None else float(table_y)
    st, p = _resolve(style, q)
    B = _root(p) @ _upper(p)
    for sd, sx in (('l', -0.07), ('r', 0.09)):
        w = np.array(_pt(B, sx, 0.0, 0.85))
        w[1] = ty + 0.12 * p['_s']
        q = reach(q, sd, tuple(w), style)
        q['hand_' + sd] = 'fist'
    return q


def lean_in(pose=None, k=1.0, t=0.0):
    """Mobster leaning in to ask the boss: bent forward, head up to keep eye contact, right hand open and
    gesturing (small bob with t), left arm resting forward. Add mouth_open for the line."""
    k = float(k)
    bob = 6 * math.sin(2 * math.pi * 1.6 * float(t))
    return _with(pose, bend=26 * k, head_pitch=-20 * k, arm_r=(58 * k + bob, -8 * k), elbow_r=55 * k,
                 arm_l=(30 * k, -6 * k), elbow_l=40 * k)


def missile(pose=None, center=None, k=1.0):
    """The cop as a HUMAN MISSILE: body fully horizontal face-down, flying along its yaw (+Z), arms straight forward
    past the head, legs straight together, head tipped back to look where it flies. center = world body middle."""
    k = float(k)
    kw = dict(pitch=90.0 * k, roll=0.0, bend=0.0, head_pitch=-58 * k, head_yaw=0.0,
              arm_l=(176 * k, -4), arm_r=(176 * k, -4), elbow_l=0.0, elbow_r=0.0, hand_l='fist', hand_r='fist',
              leg_l=(-4 * k, 2), leg_r=(-4 * k, 2), knee_l=0.0, knee_r=0.0, ankle_l=50 * k, ankle_r=50 * k,
              face='grit')
    if center is not None:
        kw.update(pivot=(0.0, PLANK_C, 0.0), pos=tuple(float(v) for v in center), ground=False)
    return _with(pose, **kw)


def flung(pose=None, t=0.0, center=None, spin=1.0):
    """Banana guy FLYING: tumbling end over end (spin turns/s about the body X), limbs splayed and flapping, face
    scream. center = world body middle (move it along the arc yourself)."""
    a = 2 * math.pi * float(t)
    kw = dict(pitch=-40 - 360 * spin * float(t), roll=18 * math.sin(a * 1.3), bend=-10,
              arm_l=(150 + 20 * math.sin(a * 5), 70), arm_r=(120 + 25 * math.sin(a * 5 + 1), 80),
              elbow_l=30 + 20 * math.sin(a * 4), elbow_r=40, leg_l=(40 + 15 * math.sin(a * 4), 28),
              leg_r=(-30 + 15 * math.sin(a * 4 + 2), 24), knee_l=50, knee_r=30, head_pitch=-10, face='scream')
    if center is not None:
        kw.update(pivot=(0.0, PLANK_C, 0.0), pos=tuple(float(v) for v in center), ground=False)
    return _with(pose, **kw)


def flail_throw(pose=None, t=0.0, rate=1.4, phase=0.0):
    """Riot shopper: right arm whips overhead and throws forward each cycle (release near the top of the cycle,
    hand_world('r') = the thrown thing), left arm flails, head shakes, knees bent. phase offsets a crowd."""
    u = (float(t) * rate + phase) % 1.0
    a = 2 * math.pi * (float(t) * rate + phase)
    wind = u < 0.55
    arm_r = (200 - 40 * (u / 0.55), 10) if wind else (160 - 150 * ((u - 0.55) / 0.45), -6)
    return _with(pose, arm_r=arm_r, elbow_r=(70 if wind else 10), hand_r='fist',
                 arm_l=(100 + 60 * math.sin(a * 2), 40 + 20 * math.cos(a)), elbow_l=40 + 30 * math.sin(a * 3),
                 leg_l=(12, 8), leg_r=(-10, 8), knee_l=20, knee_r=14, bend=8 + (0 if wind else 14),
                 head_yaw=10 * math.sin(a * 1.7), roll=4 * math.sin(a), face='scream')


riot = flail_throw


def chug(pose=None, k=1.0, style='milo_tired', side='r'):
    """Stiffly downing a water bottle: head tips back 40*k, hand holds the bottle centre with the cap in the mouth.
    Draw the bottle (length BOTTLE_L, radius ~0.13) at bottle_frame(style, pose, k)."""
    k = max(0.0, min(1.0, float(k)))
    q = dict(pose or {})
    q['head_pitch'] = float(q.get('head_pitch', 0.0) or 0.0) - 40 * k
    q['bend'] = float(q.get('bend', 0.0) or 0.0) - 6 * k
    M = bottle_frame(style, q, k)
    q = reach(q, side, _pt(M, 0, -0.08, 0), style)
    q['hand_' + side] = 'fist'
    return q


def pelican(pose=None, k=1.0, style='milo_tired', side='r'):
    """Swallowing a banana WHOLE: head tipped far back (65*k), mouth huge open (face 'gulp', mouth 0..1), hand up
    above the face dangling the banana into it. The banana tip goes at mouth_point(style, pose, out=0.1); the hand
    (hand_world) is 0.8 above it."""
    k = max(0.0, min(1.0, float(k)))
    q = dict(pose or {})
    q['head_pitch'] = float(q.get('head_pitch', 0.0) or 0.0) - 65 * k
    q['bend'] = float(q.get('bend', 0.0) or 0.0) - 10 * k
    q.setdefault('face', 'gulp')
    st, p = _resolve(style, q)
    m = np.array(mouth_point(st, p, out=0.1))
    B = _rigid(_root(p) @ _upper(p))
    tgt = m + (B[:3, 1] * 0.8 + B[:3, 2] * 0.12) * p['_s']
    q = _reach_k(q, side, tuple(tgt), style, k, 'fist')
    return q


def hold_roses(pose=None, style='biker'):
    """Both fists together at mid-chest holding a bouquet upright (stems in the fists). The bouquet base goes at
    the midpoint of hand_world('l') / hand_world('r'); hand_upright(style, pose, 'r') gives an upright 4x4."""
    q = dict(pose or {})
    for sd, sx in (('l', -0.05), ('r', 0.05)):
        q = reach(q, sd, _body_pt(style, q, sx, 3.05, 0.62), style)
        q['hand_' + sd] = 'fist'
    return q


def whisper(pose=None, k=1.0, style='biker', side='r'):
    """Leaning in to whisper: body tips sideways + forward, head cocked, one hand cupped beside the mouth.
    Pair with face 'coy' and mouth_open for the word."""
    k = max(0.0, min(1.0, float(k)))
    sg = -1.0 if side == 'l' else 1.0
    q = _with(pose, bend=12 * k, roll=float((pose or {}).get('roll', 0.0) or 0.0) + sg * 7 * k,
              head_yaw=-sg * 10 * k, head_pitch=6 * k)
    st, p = _resolve(style, q)
    B = _rigid(_root(p) @ _upper(p))
    m = np.array(mouth_point(st, p, out=0.08))
    tgt = m + (B[:3, 0] * sg * 0.2 - B[:3, 1] * 0.06) * p['_s']
    return _reach_k(q, side, tuple(tgt), style, k)


def nod(pose=None, t=None, k=None, amp=14.0, rate=1.6):
    """Grave nod: k 0..1 = one down-and-up nod; or t (seconds) = continuous nodding at `rate` Hz."""
    base = dict(pose or {})
    hp = float(base.get('head_pitch', 0.0) or 0.0)
    if k is not None:
        v = math.sin(math.pi * max(0.0, min(1.0, float(k))))
    else:
        v = max(0.0, math.sin(2 * math.pi * rate * float(t or 0.0)))
    return _with(base, head_pitch=hp + amp * v)


def stare_lean(pose=None, prop='suitcase', style='mob1', t=0.0):
    """Goon leaning forward, staring, chin up. prop='suitcase': right arm hangs a little forward, fist down (the
    suitcase handle at hand_world 'r', case hanging below it); prop='club': both fists together at the right hip,
    shaft angled up over the right shoulder (grip_frame +Y points along the shaft)."""
    br = 0.6 * math.sin(2 * math.pi * 0.3 * float(t))
    q = _with(pose, bend=22 + br, head_pitch=-20, arm_l=(14, 6), elbow_l=10)
    if prop == 'club':
        for sd, (x, y, z) in (('r', (0.3, 2.95, 0.55)), ('l', (0.12, 2.82, 0.5))):
            q = reach(q, sd, _body_pt(style, q, x, y, z), style)
            q['hand_' + sd] = 'fist'
    else:
        q.update(arm_r=(12, 8), elbow_r=6, hand_r='fist')
    return q


# =====================================================================================================================
# CHOKE FILM ADDITIONS (backward compatible: every key below defaults off; see briefs/API_CHOKE_cast.md)
#   pose keys: choke_k 0..1 (head + neck skin -> deep eggplant purple), mouth_clamp True|0..1 (lips pressed shut,
#       cheeks puffed out), eyes_huge True|0..1 (eyes pop to big white discs; <1 pops in with overshoot),
#       sunglasses True|rgb, mustache_big True|rgb (+ mustache_tilt deg), earpiece True.
#   style keys: sunglasses, earpiece, mustache_big, lashes, earrings rgb, lips rgb, neckline rgb (skin V),
#       waistcoat rgb, bowtie rgb, chef_coat {'color','buttons','rows'}, neckerchief rgb, hoodie {'color','string'},
#       hat ('toque', rgb).
#   faces: cold (\ / calculating), dying (droopy, sagging open mouth), smug_shades (smug + sunglasses),
#       scream_big (huge shriek), swear (angry yelling chef).
#   styles: milo_suit, milo_hoodie, date, waiter, busboy1/2, chef, fed, fed2, handler, hazmat3/4 (yellow).
#   helpers: vibrate, apply_vibrate, choke_face, hug_frame, pen_frame, pistol_frames, tip_chair_frame; poses
#       date_sit, flip_back, flop_point, carried, carry_side, stretcher_recline, slap_down, scribble, stamp,
#       set_down, chair_sit_plain, tipped_back, tactical_crouch, storm_in (shrug already exists).
# =====================================================================================================================
CK_PURPLE = (98, 40, 122)
CK_SCLERA = (252, 252, 250)
CK_MOUTH = (90, 16, 30)
CK_TONGUE = (226, 96, 116)
CK_SHADES = (14, 14, 18)
CK_STACHE = (22, 18, 18)

_FACE.update({
    'cold': (1.1, 0.48, -0.006, (-0.018, 28, -0.018, 28), 'line', 0.72),
    'dying': (1.0, 0.42, -0.014, (0.026, -26, 0.026, -26), 'droop', 0.9),
    'smug_shades': (1.0, 0.62, -0.006, (0.034, -8, -0.002, 8), 'smirk', 1.0),
    'scream_big': (1.35, 1.45, 0.012, (0.062, -14, 0.062, -14), 'shriek', 1.0),
    'swear': (1.1, 0.95, -0.004, (-0.016, 28, -0.016, 28), 'yell', 1.0),
})
_BROW_H.update({'cold': 0.036, 'dying': 0.028, 'scream_big': 0.03, 'swear': 0.036, 'smug_shades': 0.03})
_ALIAS.update({'calculating': 'cold', 'ego': 'cold', 'tell_my_mom': 'dying', 'faint': 'dying', 'cool': 'smug_shades',
               'shriek': 'scream_big', 'poisoned': 'scream_big', 'chef_yell': 'swear', 'cuss': 'swear'})
EXPRESSIONS = tuple(_FACE) + tuple(_ALIAS)
_CK_OUTFIT = ('neckline', 'waistcoat', 'bowtie', 'chef_coat', 'neckerchief', 'hoodie')


def _ck_k(v):
    if v is True:
        return 1.0
    return max(0.0, min(1.0, float(v or 0.0)))


def _ck_huge(p):
    v = p.get('eyes_huge')
    if not v:
        return 0.0
    k = _ck_k(v)
    return _ease_back(k) if k < 1.0 else 1.0


def _ck_skin(skin, p):
    return _lerp3(skin, CK_PURPLE, _ck_k(p.get('choke_k')))


def _ck_any(st, p):
    if any(p.get(k) for k in ('choke_k', 'mouth_clamp', 'eyes_huge', 'sunglasses', 'mustache_big', 'earpiece')):
        return True
    if any(st.get(k) for k in ('sunglasses', 'earpiece', 'mustache_big', 'lashes', 'earrings', 'lips')):
        return True
    h = st.get('hat')
    return bool(h and h[0] == 'toque') or _ALIAS.get(p['face'], p['face']) in ('dying', 'smug_shades')


def _ck_eye(place, x, y, s, g, blink, lx, ly, nk, disc):
    """Popped eye: ink rim, big white sclera, small pupil + glint. g = size 0..~1.1 (eased pop)."""
    r = 0.03 + 0.033 * g
    sy = max(0.06, 1.0 - float(blink))
    yy = y + 0.012
    P = place(x + s * 0.006, yy)
    out = [_mesh(disc, P @ trans(0, 0, 0.002) @ scale_m(r + 0.011, (r + 0.011) * sy, 0.01), INK, **nk),
           _mesh(disc, P @ trans(0, 0, 0.008) @ scale_m(r, r * sy, 0.01), CK_SCLERA, unlit=True, **nk)]
    if sy > 0.3:
        pr = r * 0.36
        px, py = 0.35 * r * float(lx), 0.35 * r * float(ly)
        out.append(_mesh(disc, P @ trans(px, py, 0.014) @ scale_m(pr, pr * sy, 0.01), INK, **nk))
        out.append(_mesh(disc, P @ trans(px - pr * 0.4, py + pr * 0.45, 0.019) @ scale_m(pr * 0.35), (255, 255, 255),
                         unlit=True, **nk))
    return out


def _ck_clamp(p, place, ink, nk):
    """Lips pressed hard shut: a fat short bar, tight lip rolls above/below, strain ticks at the corners."""
    k = _ck_k(p.get('mouth_clamp'))
    y = MOUTH_Y + 0.004
    w = 0.13 - 0.03 * k
    out = [_flat(place(0, y, 0.006), (w, 0.022 + 0.01 * k, 0.012), ink, **nk)]
    for v in (-1, 1):
        out.append(_flat(place(0, y + v * 0.026, 0.003), (w * 0.8, 0.012, 0.01), _shade(ink, 1.6), **nk))
        for s in (-1, 1):                                       # corner strain ticks
            out.append(_flat(place(s * (w / 2 + 0.012), y + v * 0.014, 0.005, s * v * 40), (0.03, 0.012, 0.01), ink, **nk))
    return out


def _ck_mouth(mk, p, place, ink, nk, w):
    out = []
    y = MOUTH_Y
    disc = _disc_geo()
    m = p.get('mouth')
    if mk == 'droop':                                           # sagging open mouth, corners down (dying)
        m = 0.45 if m is None else float(m)
        h = 0.03 + 0.07 * m
        out.append(_mesh(disc, place(0, y - h * 0.3, 0.004) @ scale_m(0.05, h / 2, 0.01), CK_MOUTH, **nk))
        out.append(_mesh(disc, place(0, y - h * 0.3, 0.001) @ scale_m(0.062, h / 2 + 0.012, 0.01), ink, **nk))
        for s in (-1, 1):
            out.append(_flat(place(s * 0.07, y - 0.02, 0.004, s * 38), (0.04, 0.013, 0.012), ink, **nk))
    elif mk == 'shriek':                                        # huge screaming mouth: top teeth, tongue
        m = 1.0 if m is None else float(m)
        h, wd = 0.07 + 0.12 * m, 0.13 + 0.06 * m
        yc = y - 0.02 - h * 0.22
        out.append(_mesh(disc, place(0, yc, 0.001) @ scale_m(wd / 2 + 0.014, h / 2 + 0.014, 0.01), ink, **nk))
        out.append(_mesh(disc, place(0, yc, 0.005) @ scale_m(wd / 2, h / 2, 0.01), CK_MOUTH, **nk))
        out.append(_flat(place(0, yc + h * 0.36, 0.01), (wd * 0.7, 0.028, 0.008), TEETH, unlit=True, **nk))
        out.append(_mesh(disc, place(0, yc - h * 0.28, 0.009) @ scale_m(wd * 0.3, h * 0.18, 0.01), CK_TONGUE, **nk))
    else:                                                       # yell: wide trapezoid, both teeth rows, corners down
        m = 0.8 if m is None else float(m)
        h, wd = 0.05 + 0.08 * m, 0.17
        yc = y - h * 0.25
        out.append(_flat(place(0, yc, 0.002), (wd + 0.024, h + 0.024, 0.01), ink, **nk))
        out.append(_flat(place(0, yc, 0.006), (wd, h, 0.01), CK_MOUTH, **nk))
        for v in (-1, 1):
            out.append(_flat(place(0, yc + v * (h / 2 - 0.012), 0.01), (wd - 0.02, 0.022, 0.008), TEETH, unlit=True, **nk))
        for s in (-1, 1):
            out.append(_flat(place(s * (wd / 2 + 0.02), yc - h / 2, 0.004, -s * 50), (0.05, 0.016, 0.012), ink, **nk))
    return out


def _ck_shades(hm, col, nk):
    """Big flat aviator-ish sunglasses with glints, bridge and arms to the ears."""
    out = []
    y = EYE_Y + 0.006
    z = _front_z(y) + 0.036
    disc = _disc_geo()
    for s in (-1, 1):
        L = hm @ trans(s * (EYE_X + 0.012), y, z) @ rot_y(s * 8)
        out.append(_flat(L @ trans(0, 0.024, 0), (0.15, 0.04, 0.016), col, **nk))
        out.append(_mesh(disc, L @ trans(0, -0.004, 0) @ scale_m(0.075, 0.056, 0.008), col, **nk))
        out.append(_flat(L @ trans(-0.03, 0.012, 0.012) @ rot_z(35), (0.06, 0.012, 0.004), (230, 236, 255), unlit=True,
                         **nk))
        out.append(_flat(hm @ trans(s * 0.295, y + 0.024, 0.08) @ rot_y(s * 90), (0.32, 0.02, 0.016), col, **nk))
    out.append(_flat(hm @ trans(0, y + 0.03, z), (0.06, 0.018, 0.016), col, **nk))
    return out


def _ck_head_extras(st, p, hm, skin, U):
    out = []
    nk = dict(cast=False)
    expr = _ALIAS.get(p['face'], p['face'])
    edy = _FACE.get(expr, _FACE['neutral'])[2]

    def place(x, y, dz=0.0, roll=0.0, yaw=0.0):
        return hm @ trans(x, y, _front_z(y) + 0.004 + dz) @ rot_y(yaw) @ rot_z(roll)
    mc = p.get('mouth_clamp')
    if mc:                                                     # PUFFED cheeks (balloons either side of the mouth)
        k = _ck_k(mc)
        pc = _shade(skin, 1.08)
        for s in (-1, 1):
            out.append(_mesh(_ico(), place(s * 0.185, -0.15, -0.05 + 0.03 * k, 0, s * 20) @ rot_y(s * 17) @
                             scale_m(0.06 + 0.055 * k, 0.05 + 0.045 * k, 0.04 + 0.05 * k), pc))
    if expr == 'dying':                                        # heavy droopy lids
        for s in (-1, 1):
            out.append(_flat(place(s * EYE_X, EYE_Y + edy + 0.03, 0.01, -s * 14), (0.072, 0.02, 0.012), INK, **nk))
    sg = p.get('sunglasses') or st.get('sunglasses') or expr == 'smug_shades'
    if sg:
        out += _ck_shades(hm, sg if isinstance(sg, tuple) else CK_SHADES, nk)
    if st.get('lashes'):
        for s in (-1, 1):
            for i, (dx, dy, a) in enumerate(((0.026, 0.034, 40), (0.036, 0.02, 20))):
                out.append(_flat(place(s * (EYE_X + dx), EYE_Y + edy + dy, 0.008, s * a), (0.034, 0.011, 0.01), INK, **nk))
    lp = st.get('lips')
    if lp and not p.get('mouth_clamp'):
        mk = _FACE.get(expr, _FACE['neutral'])[4]
        big = mk in ('shriek', 'yell', 'gulp', 'maw', 'grin_wide', 'grit') or (p.get('mouth') or 0) > 0.02 or \
            mk in ('o', 'open', 'scream', 'droop')
        if not big:
            out.append(_flat(place(0, MOUTH_Y + 0.002, -0.0), (0.12, 0.04, 0.01), lp, **nk))
    er = st.get('earrings')
    if er:
        for s in (-1, 1):
            out.append(_mesh(_ico(), hm @ trans(s * 0.3, -0.13, 0.02) @ scale_m(0.03), er, emit=0.2))
            out.append(_mesh(_ico(), hm @ trans(s * 0.3, -0.2, 0.02) @ scale_m(0.026, 0.04, 0.026), er, emit=0.2))
    mb = p.get('mustache_big') or st.get('mustache_big')
    if mb:                                                     # MASSIVE crooked black fake mustache
        col = mb if isinstance(mb, tuple) else CK_STACHE
        tilt = float(p.get('mustache_tilt', -9.0))
        y = MOUTH_Y + 0.07
        M = hm @ trans(0.022, y, _front_z(y) + 0.05) @ rot_z(tilt)
        hi, lo = _shade(col, 1.9), _shade(col, 0.8)
        out.append(_mesh(_ico(), M @ scale_m(0.17, 0.06, 0.05), col))
        for s in (-1, 1):
            out.append(_mesh(_ico(), M @ trans(s * 0.07, 0.02, 0.01) @ rot_z(s * 12) @ scale_m(0.1, 0.05, 0.045),
                             hi if s < 0 else col))
            out.append(_mesh(_ico(), M @ trans(s * 0.19, -0.035, 0.0) @ rot_z(s * 28) @ scale_m(0.1, 0.06, 0.045),
                             lo if s < 0 else col))
            out.append(_mesh(_ico(), M @ trans(s * 0.29, 0.0, -0.01) @ rot_z(s * 60) @ scale_m(0.06, 0.035, 0.035), col))
        out.append(_flat(M @ trans(0.3, 0.04, -0.005) @ rot_z(70), (0.05, 0.016, 0.01), (236, 226, 200), **nk))  # glue tab
    hat = st.get('hat')
    if hat and hat[0] == 'toque':                              # tall pleated chef's hat
        col = hat[1]
        if st.get('hair') and st['hair'][0] != 'bald':
            out.append(_mesh(_hair_cap_geo(1.04, 0.2, -0.14, 'under'), hm, st['hair'][1]))
        out.append(_mesh(_loft(('toqueband',), [(0.2, 0.31, 0.33, 0, -0.02), (0.38, 0.305, 0.325, 0, -0.02)],
                               shape=('oct', 0.6, 0.62)), hm, _shade(col, 0.95)))
        out.append(_mesh(_loft(('toquetube',), [(0.36, 0.28, 0.3), (0.9, 0.34, 0.35)], shape=('rib', 14, 0.86)),
                         hm @ trans(0, 0, -0.03), col))
        for i, (x, z, r) in enumerate([(0, 0, 0.3), (-0.17, 0.08, 0.2), (0.17, -0.06, 0.21), (0.03, -0.16, 0.2),
                                       (0.0, 0.17, 0.19)]):
            out.append(_mesh(_ico(), hm @ trans(x, 0.97, z - 0.03) @ rot_y(29 * i) @ scale_m(r * 1.25, r * 0.7, r * 1.25),
                             col if i % 2 == 0 else _shade(col, 0.94)))
    if p.get('earpiece') or st.get('earpiece'):                # fed earpiece: bud + coiled clear wire into the collar
        wc = (214, 222, 228)
        out.append(_mesh(_ico(), hm @ trans(0.305, -0.04, 0.02) @ scale_m(0.035), wc))
        pts = [(0.3, -0.07, 0.0), (0.27, -0.2, -0.06), (0.22, -0.34, -0.11), (0.17, -0.46, -0.13)]
        for a, b in zip(pts[:-1], pts[1:]):
            c = [(u + v) / 2 for u, v in zip(a, b)]
            L = math.dist(a, b)
            ang = math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1])))
            out.append(_flat(hm @ trans(*c) @ rot_z(ang), (0.014, L, 0.014), wc, **nk))
        for i in range(3):                                     # coils down the neck to the collar
            yy = 4.12 - 0.1 * i
            out.append(_mesh(_loft(('ckcoil',), [(-0.012, 0.03, 0.03), (0.012, 0.03, 0.03)], shape=('ngon', 6)),
                             U @ trans(0.15, yy, -0.06) @ rot_z(70), wc))
    return out


def _ck_outfit_items(st, U, R):
    out = []
    zf = lambda y: float(np.interp(y, *_TORSO_FZ))
    nl = st.get('neckline')
    if nl:
        out.append(_mesh(_panel_geo('ckneck', [(-0.2, 3.985), (0.2, 3.985), (0.0, 3.64)], dz=0.014), U, nl))
    wc = st.get('waistcoat')
    if wc:
        rings = [(2.48, 0.405, 0.245), (2.9, 0.413, 0.249), (3.4, 0.473, 0.269), (3.76, 0.513, 0.278), (3.93, 0.49, 0.25)]
        out.append(_mesh(_loft(('ckwaist',), rings, shape=('oct', 0.62, 0.6)), U, wc))
        out.append(_mesh(_panel_geo('ckwv', [(-0.22, 3.97), (0.22, 3.97), (0.0, 3.12)], dz=0.032), U, st.get('shirt', SHIRT_W)))
        for y in (3.0, 2.8, 2.6):
            out.append(_mesh(_disc_geo(), U @ trans(0, y, zf(y) + 0.032) @ scale_m(0.026, 0.026, 0.01), (200, 200, 206)))
    bt = st.get('bowtie')
    if bt:
        for sx in (-1, 1):
            out.append(_mesh(_panel_geo(('ckbow', sx), [(sx * 0.02, 3.935), (sx * 0.13, 3.99), (sx * 0.13, 3.86)][::sx],
                                        dz=0.06), U, bt))
        out.append(_mesh(_panel_geo('ckbowk', [(-0.03, 3.96), (0.03, 3.96), (0.03, 3.9), (-0.03, 3.9)], dz=0.068), U,
                         _shade(bt, 1.5)))
    cc = st.get('chef_coat')
    if cc:
        col, bc, rows = cc['color'], cc.get('buttons', (30, 30, 34)), int(cc.get('rows', 2))
        out.append(_mesh(_panel_geo('ckflap', [(-0.06, 3.99), (0.26, 3.96), (0.28, 2.5), (-0.06, 2.5)], dz=0.016), U,
                         _shade(col, 0.93)))
        out.append(_mesh(_loft(('ckcollar',), [(3.95, 0.23, 0.18), (4.1, 0.2, 0.16)], shape=('ngon', 8)), U, _shade(col, 0.96)))
        xs = (0.02, 0.2) if rows == 2 else (0.1,)
        for x in xs:
            for y in (3.72, 3.42, 3.12, 2.82):
                out.append(_mesh(_disc_geo(), U @ trans(x, y, zf(y) + 0.03) @ scale_m(0.03, 0.03, 0.012), bc))
    nc = st.get('neckerchief')
    if nc:
        out.append(_mesh(_panel_geo('cknk', [(-0.13, 4.0), (0.13, 4.0), (0.0, 3.8)], dz=0.05), U, nc))
        out.append(_mesh(_ico(), U @ trans(0, 3.97, zf(3.97) + 0.06) @ scale_m(0.06), _shade(nc, 0.85)))
    hd = st.get('hoodie')
    if hd:
        col = hd['color']
        dk = _shade(col, 0.84)
        out.append(_mesh(_ico(), U @ trans(0, 4.0, -0.2) @ scale_m(0.36, 0.17, 0.17), dk))      # hood bunched at the back
        out.append(_mesh(_loft(('ckhcol',), [(3.92, 0.25, 0.2), (4.06, 0.22, 0.17)], shape=('ngon', 8)), U, dk))
        out.append(_mesh(_panel_geo('ckpocket', [(-0.22, 3.12), (0.22, 3.12), (0.28, 2.7), (-0.28, 2.7)], dz=0.016), U, dk))
        for sx in (-1, 1):
            out.append(_mesh(_panel_geo(('ckstr', sx), [(sx * 0.06, 3.96), (sx * 0.085, 3.96), (sx * 0.085, 3.6),
                                                        (sx * 0.06, 3.6)][::sx], dz=0.02), U, hd.get('string', (240, 240, 236))))
        out.append(_mesh(_loft(('ckhem',), [(2.42, 0.4, 0.236), (2.56, 0.4, 0.236)], shape=('rib', 18, 0.9)), U, dk))
    return out


# ---------------------------------------------------------------- styles
CHOKE = {}
CHOKE['milo_suit'] = _suit('milo_suit', SKIN, MILO['hair'], tie=(178, 28, 46), face='neutral', shirt=(38, 46, 76),
                           pants=(34, 40, 66))
CHOKE['milo_suit']['suit'] = dict(CHOKE['milo_suit']['suit'], lapel=(50, 60, 96))
CHOKE['milo_hoodie'] = dict(MILO, name='milo_hoodie', shirt=(116, 126, 118), sleeve_len=2.0, pants=(62, 74, 106),
                            wristband=None, hoodie={'color': (116, 126, 118), 'string': (240, 240, 236)})
_DS = (236, 196, 170)
CHOKE['date'] = {'name': 'date', 'skin': _DS, 'hair': ('bun', (72, 38, 28)), 'shirt': (208, 24, 46), 'sleeve_len': 0.0,
                 'pants': (208, 24, 46), 'skirt': (208, 24, 46), 'legs': _DS, 'shoes': (170, 16, 36), 'neckline': _DS,
                 'necklace': (250, 214, 96), 'earrings': (250, 206, 80), 'lashes': True, 'lips': (214, 30, 64),
                 'face': 'coy', 'scale': 0.95}
CHOKE['waiter'] = {'name': 'waiter', 'skin': (226, 184, 150), 'hair': ('side', (30, 26, 24)), 'shirt': SHIRT_W,
                   'sleeve_len': 2.0, 'pants': (24, 24, 28), 'shoes': (18, 18, 20), 'waistcoat': (26, 26, 30),
                   'bowtie': (20, 20, 24), 'face': 'neutral'}
_BB = dict(shirt=(248, 248, 244), sleeve_len=2.0, pants=(28, 28, 32), shoes=(20, 20, 22), face='neutral',
           chef_coat={'color': (248, 248, 244), 'buttons': (214, 170, 60), 'rows': 1})
CHOKE['busboy1'] = dict(_BB, name='busboy1', skin=(204, 152, 112), hair=('short', (40, 30, 24)), scale=0.98)
CHOKE['busboy2'] = dict(_BB, name='busboy2', skin=(122, 82, 58), hair=('buzz', (26, 22, 20)), scale=1.05)
CHOKE['chef'] = {'name': 'chef', 'skin': (240, 200, 170), 'hair': ('short', (60, 44, 36)), 'hat': ('toque', (252, 252, 252)),
                 'shirt': (250, 250, 250), 'sleeve_len': 2.0, 'pants': (70, 70, 78), 'shoes': (30, 30, 34),
                 'chef_coat': {'color': (250, 250, 250), 'buttons': (30, 30, 34), 'rows': 2},
                 'neckerchief': (214, 40, 40), 'moustache': (60, 44, 36), 'face': 'swear', 'scale': 1.06}
_FED = dict(face='deadpan', cuffs=SHIRT_W, sunglasses=True, earpiece=True)
CHOKE['fed'] = _suit('fed', (226, 186, 160), ('short', (40, 30, 24)), **_FED)
CHOKE['fed2'] = _suit('fed2', (196, 140, 100), ('bald', (40, 30, 26)), scale=1.04, **_FED)
CHOKE['handler'] = _suit('handler', (150, 104, 76), ('buzz', (28, 24, 22)), scale=1.14, **_FED)
CHOKE['hazmat3'] = _hazmat('hazmat3', (252, 210, 30), (40, 40, 44), (210, 160, 120))
CHOKE['hazmat4'] = _hazmat('hazmat4', (252, 210, 30), (40, 40, 44), (236, 200, 176), 1.05)
FEDS = ['fed', 'fed2', 'handler']
BUSBOYS = ['busboy1', 'busboy2']
HAZMAT_Y = ['hazmat3', 'hazmat4']
TOON_STYLES.update(CHOKE)


# ---------------------------------------------------------------- choke helpers
def choke_face(k=1.0, face='worried', huge=1.0, clamp=1.0):
    """Pose keys of THE purple choke keyframe (S02 / S08): merge into a pose. k = purple amount."""
    return {'choke_k': float(k), 'mouth_clamp': clamp, 'eyes_huge': huge, 'face': face}


def vibrate(g, amp=1.0, hz=14.0):
    """Deterministic violent jitter at time g (s): dict of offsets {'pos': (dx,dy,dz), 'roll','yaw','pitch',
    'head_pitch','head_yaw'} (world units / degrees, amp 1 = 'violent in the chair'). apply_vibrate adds it."""
    a = 2 * math.pi * float(hz) * float(g)
    A = float(amp)
    return {'pos': (0.045 * A * (math.sin(a) + 0.5 * math.sin(2.31 * a + 1.3)) / 1.5,
                    0.018 * A * math.sin(1.73 * a + 0.4), 0.03 * A * math.sin(1.37 * a + 2.1)),
            'roll': 3.0 * A * math.sin(1.19 * a + 0.7), 'yaw': 2.0 * A * math.sin(1.61 * a + 1.9),
            'pitch': 1.5 * A * math.sin(0.83 * a + 2.9),
            'head_pitch': 3.0 * A * math.sin(2.07 * a + 0.3), 'head_yaw': 4.0 * A * math.sin(1.43 * a + 2.6)}


def apply_vibrate(pose, g, amp=1.0, hz=14.0):
    """pose + vibrate(g, amp, hz) (call it LAST, after the pose helper)."""
    q = dict(pose or {})
    v = vibrate(g, amp, hz)
    px, py, pz = q.get('pos', (0.0, 0.0, 0.0))
    q['pos'] = (px + v['pos'][0], py + v['pos'][1], pz + v['pos'][2])
    for k in ('roll', 'yaw', 'pitch', 'head_pitch', 'head_yaw'):
        q[k] = float(q.get(k, 0.0) or 0.0) + v[k]
    return q


def _ck_body(style, q):
    st, p = _resolve(style, q)
    return st, p, _root(p) @ _upper(p)


def hug_frame(style, pose=None, out=0.62):
    """4x4 (unscaled) in front of the chest where a hugged object sits (carried): +Y body up, +Z out of the chest."""
    st, p, B = _ck_body(style, pose)
    M = _rigid(B)
    M[:3, 3] = _pt(B, 0.0, 3.25, out)
    return M


def pen_frame(style, pose=None, side='r'):
    """4x4 at the writing hand: origin = mitt centre, +Y = up the pen shaft (up, tipped back/out), tip at -Y."""
    st, p, B = _ck_body(style, pose)
    Bt = _rigid(B)
    sg = 1.0 if side == 'r' else -1.0
    y = Bt[:3, 1] * 0.9 - Bt[:3, 2] * 0.12 + Bt[:3, 0] * 0.3 * sg
    y /= np.linalg.norm(y)
    z = Bt[:3, 2] - y * np.dot(Bt[:3, 2], y)
    z /= np.linalg.norm(z)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = np.cross(y, z), y, z, hand_world(st, p, side)
    return M


def pistol_frames(style, pose=None):
    """(M_l, M_r): 4x4 at each mitt centre, +Z = aim (barrel) direction, +Y = up. Barrel forward along +Z."""
    st, p, B = _ck_body(style, pose)
    a, b = np.array(hand_world(st, p, 'l')), np.array(hand_world(st, p, 'r'))
    sh = np.array(_pt(B, 0.0, SHOULDER_Y, 0.0))
    z = (a + b) / 2 - sh
    z /= np.linalg.norm(z)
    up = _rigid(B)[:3, 1]
    y = up - z * np.dot(up, z)
    y /= np.linalg.norm(y)
    out = []
    for c in (a, b):
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = np.cross(y, z), y, z, c
        out.append(M)
    return tuple(out)


def tip_chair_frame(pose=None, k=1.0, back=0.55):
    """4x4 of a chair tipping back about its rear feet (for tipped_back / flip_back): origin = the floor point under
    the seat centre of the UPRIGHT chair (local +Y up, +Z the way the sitter faces). pose['pos'] = seat point as for
    sit() (x, z used)."""
    q = pose or {}
    px, _py, pz = q.get('pos', (0.0, 0.0, 0.0))
    yaw = float(q.get('yaw', 0.0) or 0.0)
    return (trans(px, 0.0, pz) @ rot_y(yaw) @ trans(0, 0, -back) @ rot_x(-90.0 * max(0.0, min(1.0, float(k))))
            @ trans(0, 0, back))


def _tip_about_foot(q, seat_y, back, pitch, style, lift=0.0):
    st, p = _resolve(style, q)
    s = p['_s']
    px, _py, pz = (q.get('pos') or (0.0, 0.0, 0.0))
    yaw = math.radians(float(q.get('yaw', 0.0) or 0.0))
    fx, fz = px - back * math.sin(yaw), pz - back * math.cos(yaw)
    q.update(pivot=(0.0, SEAT_Y - (float(seat_y) + 0.02) / s, -back / s), pos=(fx, 0.0, fz), pitch=pitch,
             lift=float(lift), ground=False)
    return q


def date_sit(pose=None, seat_y=1.45, table_y=None, style='date', lean=8.0):
    """Seated at a small table, back straight-ish, forearms on the table, open hands flat in front.
    table_y = world table-top height (default seat_y + 1.0); pos x/z = seat point under the hips (as sit)."""
    q = sit(pose, seat_y)
    q.update(bend=float(lean), head_pitch=-float(lean) * 0.6)
    ty = float(seat_y) + 1.0 if table_y is None else float(table_y)
    st, p, B = _ck_body(style, q)
    for sd, sx in (('l', -0.3), ('r', 0.3)):
        w = np.array(_pt(B, sx, 0.0, 0.95))
        w[1] = ty + 0.07 * p['_s']
        q = reach(q, sd, tuple(w), style)
        q['hand_' + sd] = None
    return q


def flip_back(pose=None, k=1.0, seat_y=1.45, back=0.55, style='date'):
    """Flips BACKWARD out of the chair: k 0 seated -> 1 mid-air on her back, rotated past the floor line about the
    chair's rear feet with an upward arc, arms rigid straight up/over, legs kicking up. Face: scream_big. Draw the
    chair at tip_chair_frame(pose, min(1, 1.4 * k))."""
    k = max(0.0, min(1.0, float(k)))
    q = sit(pose, seat_y)
    e = 1 - (1 - k) ** 2
    q.update(arm_l=(10 + 158 * e, 14), arm_r=(10 + 158 * e, 14), elbow_l=0.0, elbow_r=0.0, hand_l=None, hand_r=None,
             leg_l=(88 + 44 * e, 10), leg_r=(88 + 30 * e, 6), knee_l=88 - 70 * e, knee_r=88 - 50 * e, bend=-10 * e,
             head_pitch=12 * e)
    q.setdefault('face', 'scream_big')
    return _tip_about_foot(q, seat_y, back, -112.0 * e, style, lift=2.0 * math.sin(math.pi * k * 0.8))


def tipped_back(pose=None, k=1.0, seat_y=1.45, back=0.55, style='milo_hoodie'):
    """Still SEATED but the chair tips back about its rear feet (k 0 upright -> 1 chair back on the floor, legs up in
    the air). Arms jerk up a little. Chair: tip_chair_frame(pose, k, back) (pass the same pose/back)."""
    k = max(0.0, min(1.0, float(k)))
    q = sit(pose, seat_y)
    q.update(bend=0.0, arm_l=(32 + 50 * k, 8 + 20 * k), arm_r=(32 + 40 * k, 8 + 26 * k), elbow_l=34 + 20 * k,
             elbow_r=34 + 30 * k, head_pitch=14 * k)
    return _tip_about_foot(q, seat_y, back, -90.0 * k, style)


def flop_point(pose=None, seat_y=1.45, table_y=None, t=0.0, style='milo_suit', tremble=1.0):
    """Slumped forward onto the table, cheek-down-ish with the face looking forward over the cloth, right arm
    stretched out along the table pointing (trembling with t), left arm limp on the cloth. Face 'dying'."""
    ty = float(seat_y) + 1.0 if table_y is None else float(table_y)
    q = sit(pose, seat_y)
    st, p = _resolve(style, q)
    s = p['_s']
    best = None
    for b in range(20, 90, 2):                     # bend until the head sits just on the cloth
        q2 = dict(q, bend=float(b), head_pitch=-48.0)
        y = head_center(style, q2)[1] - 0.42 * s * p['_hs']
        if best is None or abs(y - ty) < best[0]:
            best = (abs(y - ty), b)
    q.update(bend=float(best[1]), head_pitch=-48.0, head_yaw=10.0)
    st, p = _resolve(style, q)
    B = _root(p)
    w = 2 * math.pi * 9.0 * float(t)
    tr = float(tremble)
    tgt = np.array(_pt(B, 0.45, 0.0, 3.0))
    tgt[1] = ty + (0.45 + 0.04 * tr * math.sin(w)) * s
    q = reach(q, 'r', tuple(tgt), style)
    f, sd = q['arm_r']
    q['arm_r'] = (f + 2.5 * tr * math.sin(w * 1.3), sd + 2.0 * tr * math.sin(w * 0.7 + 1))
    q['hand_r'] = 'fist'
    lt = np.array(_pt(B, -0.55, 0.0, 0.7))
    lt[1] = ty + 0.08 * s
    q = reach(q, 'l', tuple(lt), style)
    q.setdefault('face', 'dying')
    return q


def carried(pose=None, center=None, t=0.0, face_up=True, style='chef'):
    """Rigid HORIZONTAL (face up by default), arms hugging a big object to the chest (object at hug_frame), legs
    stiff with a small kick (t). center = world body middle (as plank). Face 'swear' + mouth_open flaps."""
    a = 2 * math.pi * 2.2 * float(t)
    kw = dict(pitch=-90.0 if face_up else 90.0, roll=0.0, bend=0.0, head_pitch=-14.0, head_yaw=0.0,
              arm_l=(62, -30), arm_r=(62, -30), elbow_l=62.0, elbow_r=62.0, twist_l=20.0, twist_r=20.0,
              hand_l=None, hand_r=None, leg_l=(6 + 8 * math.sin(a), 2), leg_r=(6 - 8 * math.sin(a), 2),
              knee_l=6.0, knee_r=6.0)
    q = _with(pose, **kw)
    q.setdefault('face', 'swear')
    if center is not None:
        q.update(pivot=(0.0, PLANK_C, 0.0), pos=tuple(float(v) for v in center), ground=False)
    for sd, sx in (('l', -0.44), ('r', 0.44)):              # mitts clamped on the sides of the hugged object
        q = reach(q, sd, _body_pt(style, q, sx, 3.3, 0.62), style)
        q['hand_' + sd] = None
    return q


def carry_side(pose=None, t=None, style='fed', hip=2.5, out=0.75, speed=1.1):
    """Agent holding ONE END of a horizontal person: both fists together in front at hip height (body y `hip`,
    `out` forward), slight lean back. t given -> walking legs. The carried body's head/feet go at the midpoint of
    hand_world l/r."""
    q = walk(pose, t, speed, 0.7) if t is not None else dict(pose or {})
    q.update(bend=-6.0, head_pitch=0.0)
    for sd, sx in (('l', -0.12), ('r', 0.12)):
        q = reach(q, sd, _body_pt(style, q, sx, hip, out), style)
        q['hand_' + sd] = 'fist'
    return q


def stretcher_recline(pose=None, style='milo_suit', sip=1.0, lean=62.0):
    """Lying back on a stretcher, propped on the LEFT elbow, legs straight out, right hand holding a can to the
    mouth (sip 1) or at the chest (sip 0). pos = point on the stretcher top under the hips (ground=True resolves the
    lowest point onto it). Can: hand_upright(style, pose, 'r', tilt=40*sip); straw tip near mouth_point(out=0.05)."""
    sip = max(0.0, min(1.0, float(sip)))
    lean = float(lean)
    q = _with(pose, pitch=-lean, roll=0.0, bend=8.0, pivot=(0.0, HIP_Y - 0.3, -0.2), head_pitch=lean * 0.55, leg_l=(90 - lean, 2),
              leg_r=(90 - lean + 4, -2), knee_l=4.0, knee_r=10.0, arm_l=(-lean + 4, 16), elbow_l=92.0, hand_l=None,
              ground=True)
    st, p = _resolve(style, q)
    B = _rigid(_root(p) @ _upper(p))
    m = np.array(mouth_point(st, p, out=0.22 * p['_s']))
    rest = np.array(_pt(_root(p) @ _upper(p), 0.15, 3.3, 0.55))
    tgt = rest + (m - B[:3, 1] * 0.2 * p['_s'] - rest) * sip
    q = reach(q, 'r', tuple(tgt), style)
    q['hand_r'] = 'fist'
    q.setdefault('face', 'smug_shades')
    return q


def _slam(pose, k, table_y, style, side, hand, up=(0.45, 5.4, 0.3), down=(0.3, 1.05), bend=24.0):
    k = max(0.0, min(1.0, float(k)))
    e = k * k                                      # accelerating slam
    q = _with(pose, bend=float((pose or {}).get('bend', 0.0) or 0.0) + bend * e, head_pitch=14 * e)
    st, p, B = _ck_body(style, q)
    sg = 1.0 if side == 'r' else -1.0
    hi = np.array(_pt(B, sg * up[0], up[1], up[2]))
    lo = np.array(_pt(_root(p), sg * down[0], 0.0, down[1]))
    lo[1] = float(table_y) + (0.08 if hand is None else 0.14) * p['_s']
    q = reach(q, side, tuple(hi + (lo - hi) * e), style)
    q['hand_' + side] = hand
    return q


def slap_down(pose=None, k=1.0, table_y=2.45, style='fed', side='r'):
    """Fed SLAPS a folder onto the table: k 0 = open hand raised over the shoulder -> 1 = palm flat on the table in
    front (bent over it). The folder goes under hand_world(side) on the table top. Snap k 0->1 in ~3 frames."""
    return _slam(pose, k, table_y, style, side, None)


def stamp(pose=None, k=1.0, table_y=2.45, style='fed', side='r'):
    """Rubber STAMP: k 0 = fist raised high -> 1 = slammed onto the table (stamp handle in the fist, stamp face
    at hand_world - 0.15 up)."""
    return _slam(pose, k, table_y, style, side, 'fist', up=(0.4, 5.8, 0.45), down=(0.2, 1.0), bend=18.0)


def scribble(pose=None, t=0.0, seat_y=1.45, table_y=None, style='milo_suit', rate=6.0):
    """Seated, hunched over paper, right hand scribbling fast (zig-zag with t), left hand pinning the paper,
    head down. Giant pen: pen_frame(style, pose) (+Y up the shaft from the mitt, tip at -Y on the paper)."""
    ty = float(seat_y) + 1.0 if table_y is None else float(table_y)
    q = sit(pose, seat_y)
    q.update(bend=18.0, head_pitch=22.0)
    st, p, B = _ck_body(style, q)
    a = 2 * math.pi * float(rate) * float(t)
    for sd, (x, z) in (('r', (0.18 + 0.1 * math.sin(a), 0.95 + 0.05 * math.sin(2.13 * a))), ('l', (-0.32, 0.9))):
        w = np.array(_pt(B, x, 0.0, z))
        w[1] = ty + (0.2 if sd == 'r' else 0.07) * p['_s']
        q = reach(q, sd, tuple(w), style)
        q['hand_' + sd] = 'fist' if sd == 'r' else None
    return q


def set_down(pose=None, k=1.0, target=(0.0, 2.0, 1.2), style='handler', side='r'):
    """Places a glass: k 0 = held at the chest -> 1 = glass bottom on world `target` (box top), bending over as
    needed. Draw the glass upright at hand_upright(style, pose, side): bottom ~0.2 below the mitt."""
    k = max(0.0, min(1.0, float(k)))
    e = k * k * (3 - 2 * k)
    st, p = _resolve(style, pose or {})
    s = p['_s']
    tgt = np.array(target, float) + np.array([0.0, 0.2 * s, 0.0])
    low = max(0.0, (p['pos'][1] + 3.0 * s - tgt[1]) / s)       # bend more for low targets
    q = _with(pose, bend=min(55.0, 14.0 * low) * e, head_pitch=12 * e, arm_l=(8, 4), elbow_l=10)
    st, p, B = _ck_body(style, q)
    sg = 1.0 if side == 'r' else -1.0
    rest = np.array(_pt(B, sg * 0.3, 3.1, 0.55))
    q = reach(q, side, tuple(rest + (tgt - rest) * e), style)
    q['hand_' + side] = 'fist'
    return q


def chair_sit_plain(pose=None, seat_y=1.45):
    """Upright on a plain wooden chair: back straight, knees together, hands on the thighs (stiff, deadpan)."""
    q = sit(pose, seat_y)
    q.update(bend=0.0, head_pitch=0.0, leg_l=(88, 2), leg_r=(88, 2), arm_l=(26, 3), arm_r=(26, 3), elbow_l=40,
             elbow_r=40)
    return q


def tactical_crouch(pose=None, aim_yaw=0.0, aim_pitch=0.0, style='handler', k=1.0):
    """Stiff tactical crouch: wide bent-knee stance, torso forward, BOTH arms locked out forward at eye level, a
    fist each (pistols at pistol_frames(style, pose): +Z = barrel). aim_yaw/aim_pitch (deg) swing the aim relative
    to the body. ground=True keeps the feet on pos.y."""
    k = max(0.0, min(1.0, float(k)))
    q = _with(pose, leg_l=(62 * k, 16 * k), leg_r=(18 * k, 14 * k), knee_l=78 * k, knee_r=96 * k, ankle_r=-10 * k,
              bend=16 * k, head_pitch=-14 * k, head_yaw=0.6 * float(aim_yaw), ground=True)
    st, p, B = _ck_body(style, q)
    ya, pa = math.radians(float(aim_yaw)), math.radians(float(aim_pitch))
    d = np.array([math.sin(ya) * math.cos(pa), math.sin(pa), math.cos(ya) * math.cos(pa)])
    for sd, sx in (('l', -0.09), ('r', 0.09)):
        side = np.array([math.cos(ya), 0.0, -math.sin(ya)]) * sx
        loc = np.array([0.0, SHOULDER_Y + 0.02, 0.0]) + d * 1.55 + side
        tgt = np.array(_pt(B, *loc))
        rest = np.array(_pt(B, sx * 6, 2.3, 0.3))
        q = reach(q, sd, tuple(rest + (tgt - rest) * k), style)
        q['hand_' + sd] = 'fist'
    return q


def storm_in(pose=None, t=0.0, speed=1.3):
    """Hazmat STRIDE: big purposeful steps, leaning in, fists pumping at chest height, head down. Advance pos along
    the facing by storm_dist(t, speed)."""
    a = 2 * math.pi * float(speed) * float(t)
    s, c = math.sin(a), math.cos(a)
    base = dict(pose or {})
    return _with(base, leg_l=(36 * s, 3), leg_r=(-36 * s, 3), knee_l=10 + 55 * max(0.0, -c),
                 knee_r=10 + 55 * max(0.0, c), arm_l=(-30 * s + 20, 8), arm_r=(30 * s + 20, 8), elbow_l=80, elbow_r=80,
                 hand_l='fist', hand_r='fist', bend=12, head_pitch=-6,
                 lift=float(base.get('lift', 0.0) or 0.0) + 0.07 * abs(s))


def storm_dist(t, speed=1.3):
    """Distance covered by storm_in after t seconds (feet roughly planted)."""
    return 2.0 * 2 * THIGH_L * math.sin(math.radians(36)) * float(speed) * float(t)


# =====================================================================================================================
# HEIST FILM ADDITIONS (backward compatible: every older style/pose builds byte-identical items;
#   tests/cast/heist_digest.py; see briefs/API_HEIST_cast.md)
#   pose keys: bloodshot True|0..1 (red-veined white eyes, dark bags, wide stare), bump 0..1 (chunky red forehead
#       bump, pops with overshoot below 1), ski_mask True|rgb (pose or style) + mask_tilt deg (default -13 = lopsided),
#       mask_up True (mask rolled up into a beanie), sweat True|0..1 + sweat_t (s) (drops slide down the temples),
#       handcuffs True (steel cuffs on both wrists + chain).
#   faces: grin_smug (huge wide toothy smug grin), serene (closed content arcs, soft smile); deadpan exists.
#   style keys: ski_mask, bloodshot, jumpsuit {'color','tee'}, cop_badge rgb (shield badge, placket, name bar, radio).
#   styles: milo_gamer, milo_robber, milo_jail, cop1..cop4 (COPS; text-free uniform).
#   helpers: controller_frame, hammer_frame, hammer_head, wheel_frame, bar_frame; poses controller_hold,
#       thumbs_mash, door_kick, hammer_swing, hammer_rebound, grab_run, waddle, bush_crouch, drive, dive_out, tased,
#       tased_chew, backseat_chill, bunk_sit, cop_aim.
# =====================================================================================================================
HS_MASK = (30, 30, 36)
HS_RIM = (74, 74, 84)
HS_BUMP = (232, 48, 56)
HS_SCLERA = (255, 244, 240)
HS_VEIN = (222, 34, 44)
HS_BAGS = (104, 62, 96)
HS_SWEAT = (120, 206, 255)
HS_STEEL = (200, 206, 216)
HS_ORANGE = (250, 122, 28)
HS_GOLD = (255, 200, 54)
HAMMER_L = 1.05                     # grip -> hammer head centre
WHEEL_R = 0.42

_FACE.update({
    'grin_smug': (1.0, 0.6, -0.006, (0.04, -12, 0.0, 12), 'grin_smug', 1.0),
    'serene': (1.0, 0.0, -0.004, (0.03, -8, 0.03, -8), 'soft_smile', 0.9),
})
_BROW_H.update({'grin_smug': 0.03})
_ALIAS.update({'grin_cocky': 'grin_smug', 'cocky_grin': 'grin_smug', 'blissful': 'serene', 'chill': 'serene',
               'dreamy': 'serene'})
EXPRESSIONS = tuple(_FACE) + tuple(_ALIAS)
_HS_OUTFIT = ('jumpsuit', 'cop_badge')


def _hs_mask_v(st, p):
    return p.get('ski_mask', st.get('ski_mask'))


def _hs_mask(st, p):
    v = _hs_mask_v(st, p)
    if not v or p.get('mask_up'):
        return None
    return tuple(v) if isinstance(v, (tuple, list)) else HS_MASK


def _hs_mask_up(st, p):
    return bool(p.get('mask_up') and _hs_mask_v(st, p))


def _hs_any(st, p):
    return bool(any(p.get(k) for k in ('bump', 'sweat', 'ski_mask', 'mask_up')) or st.get('ski_mask'))


def _hs_eye_kind(st, p, expr):
    if expr == 'serene':
        return 'serene'
    b = p.get('bloodshot', st.get('bloodshot'))
    return 'bloodshot' if b else None


def _hs_eye(kind, st, p, place, x, y, s, blink, lx, ly, nk, disc):
    out = []
    if kind == 'serene' or blink > 0.85:                      # closed content arc: a shallow U
        for v in (-1, 1):
            out.append(_flat(place(x + v * 0.021, y - 0.008, 0.006, v * 24), (0.05, 0.016, 0.012), INK, **nk))
        return out
    b = p.get('bloodshot', st.get('bloodshot'))
    k = 1.0 if b is True else max(0.0, min(1.0, float(b or 0.0)))
    sy = max(0.1, 1.0 - float(blink))
    rx, ry = 0.046, 0.05 * sy
    P = place(x, y + 0.006)
    out.append(_mesh(disc, P @ trans(0, 0, 0.0) @ scale_m(rx + 0.01, ry + 0.01, 0.006), _lerp3(INK, (150, 40, 48), 0.5 * k), **nk))
    out.append(_mesh(disc, P @ trans(0, 0, 0.005) @ scale_m(rx, ry, 0.006), _lerp3(HS_SCLERA, (255, 196, 196), 0.35 * k),
                     unlit=True, **nk))
    for i, a in enumerate((18, 160, 200, 335, 120)):         # red veins creeping in from the rim
        r = math.radians(a)
        L = 0.026 + 0.006 * (i % 2)
        cx, cy = math.cos(r) * (rx - L * 0.45), math.sin(r) * (ry - L * 0.45) * 0.9
        out.append(_flat(P @ trans(cx, cy, 0.009) @ rot_z(a + (14 if i % 2 else -14)), (L, 0.006, 0.004),
                         _lerp3((240, 150, 150), HS_VEIN, k), unlit=True, **nk))
    pr = 0.014
    px, py = 0.4 * rx * float(lx), 0.4 * ry * float(ly)
    out.append(_mesh(disc, P @ trans(px, py, 0.013) @ scale_m(pr, pr * sy, 0.006), INK, **nk))
    out.append(_mesh(disc, P @ trans(px - 0.006, py + 0.006, 0.016) @ scale_m(0.005), (255, 255, 255), unlit=True, **nk))
    out.append(_flat(place(x, y - 0.066, 0.002, -s * 6), (0.1, 0.022, 0.008), _lerp3(_shade(HS_BAGS, 1.2), HS_BAGS, k), **nk))
    out.append(_flat(place(x + s * 0.008, y - 0.088, 0.0, -s * 10), (0.07, 0.014, 0.008), _shade(HS_BAGS, 1.35), **nk))
    return out


def _hs_mouth(mk, p, place, ink, nk, w):
    out = []
    y = MOUTH_Y
    if mk == 'soft_smile':                                     # shallow closed U
        out.append(_flat(place(0, y - 0.006, 0.004), (0.05, 0.014, 0.012), ink, **nk))
        for s in (-1, 1):
            out.append(_flat(place(s * 0.042, y + 0.002, 0.004, s * 26), (0.042, 0.014, 0.012), ink, **nk))
        return out
    gw, gh = 0.27, 0.095                                      # grin_smug: huge, toothy, lopsided (right corner up)
    rl = 5
    out.append(_flat(place(0.01, y + 0.004, 0.003, rl), (gw, gh, 0.01), ink, **nk))
    out.append(_flat(place(0.01, y + 0.006, 0.008, rl), (gw - 0.028, gh - 0.03, 0.01), TEETH, unlit=True, **nk))
    out.append(_flat(place(0.01, y + 0.004, 0.012, rl), (gw - 0.028, 0.008, 0.006), ink, **nk))
    for i in range(-3, 5):
        out.append(_flat(place(0.01 + i * 0.03 - 0.015, y + 0.004 + (i * 0.03 - 0.015) * 0.087, 0.012, rl),
                         (0.006, gh - 0.03, 0.006), ink, **nk))
    out.append(_flat(place(-gw / 2 - 0.004, y + 0.014, 0.004, -50), (0.05, 0.017, 0.012), ink, **nk))
    out.append(_flat(place(gw / 2 + 0.026, y + 0.048, 0.004, 62), (0.07, 0.018, 0.012), ink, **nk))
    return out


def _hs_plane(hm, x, y, dz=0.0, roll=0.0, yaw=0.0):
    """Frame on the face front at (x, y), tilted to follow the head's front slope at y."""
    sl = (_front_z(y + 0.02) - _front_z(y - 0.02)) / 0.04
    return hm @ trans(x, y, _front_z(y) + 0.004 + dz) @ rot_y(yaw) @ rot_x(math.degrees(math.atan(sl))) @ rot_z(roll)


def _hs_rot(x, y, a, c=(0.0, -0.06)):
    r = math.radians(a)
    dx, dy = x - c[0], y - c[1]
    return c[0] + dx * math.cos(r) - dy * math.sin(r), c[1] + dx * math.sin(r) + dy * math.cos(r)


def _hs_mask_items(st, p, hm, skin, col, expr, mk):
    """Ski mask over the (mask-coloured) head: askew skin holes (eyes + mouth) with knit rims, lopsided crown."""
    out = []
    nk = dict(cast=False)
    disc = _disc_geo()
    T = float(p.get('mask_tilt', -13.0))
    rim = _shade(col, 2.2) if sum(col) < 200 else _shade(col, 0.7)
    big = mk in ('grin_smug', 'grin_wide', 'scream', 'shriek', 'yell', 'gulp', 'maw', 'o') or \
        (p.get('mouth') is not None and float(p.get('mouth') or 0) > 0.3)
    for s, (rx, ry) in ((-1, (0.09, 0.086)), (1, (0.1, 0.094))):
        cx, cy = s * (EYE_X + 0.002) + 0.008, 0.082 + s * T * 0.0011
        P = _hs_plane(hm, cx, cy, -0.003, T)
        out.append(_mesh(disc, P @ scale_m(rx + 0.018, ry + 0.018, 0.002), rim, **nk))
        out.append(_mesh(disc, P @ trans(0, 0, 0.0015) @ scale_m(rx, ry, 0.002), skin, **nk))
    mw, mh = (0.17, 0.085) if big else (0.12, 0.062)
    P = _hs_plane(hm, -T * 0.0012, MOUTH_Y - 0.004, -0.003, T * 0.8)
    out.append(_mesh(disc, P @ scale_m(mw + 0.018, mh + 0.016, 0.002), rim, **nk))
    out.append(_mesh(disc, P @ trans(0, 0, 0.0015) @ scale_m(mw, mh, 0.002), skin, **nk))
    hi = _shade(col, 1.35)
    out.append(_mesh(_ico(), hm @ trans(0.07, 0.4, -0.05) @ rot_z(T * 1.4 - 12) @ scale_m(0.21, 0.07, 0.19), hi))
    for i in range(3):                                         # knit ribs round the neck
        out.append(_mesh(_loft(('hsrib',), [(-0.015, 0.15, 0.16), (0.015, 0.15, 0.16)], shape=('rib', 14, 0.9)),
                         hm @ trans(0, -0.44 - 0.05 * i, -0.01) @ scale_m(1.0 + 0.04 * i), hi if i % 2 == 0 else col))
    return out


def _hs_head_extras(st, p, hm, skin, U, mask):
    out = []
    nk = dict(cast=False)
    expr = _ALIAS.get(p['face'], p['face'])
    mk = _FACE.get(expr, _FACE['neutral'])[4]
    if mask:
        out += _hs_mask_items(st, p, hm, skin, mask, expr, mk)
    elif _hs_mask_up(st, p):                                   # rolled up into a lopsided beanie
        v = _hs_mask_v(st, p)
        col = tuple(v) if isinstance(v, (tuple, list)) else HS_MASK
        if st.get('hair'):
            out.append(_mesh(_hair_cap_geo(1.04, 0.2, -0.14, 'under'), hm, st['hair'][1]))
        T = float(p.get('mask_tilt', -13.0))
        out.append(_mesh(_loft(('hsbeanie',), [(0.28, 0.33, 0.35, 0, -0.03), (0.42, 0.3, 0.32, 0, -0.03),
                                               (0.56, 0.2, 0.22, 0, -0.04), (0.64, 0.07, 0.08, 0, -0.04)],
                               shape=('rib', 16, 0.94)), hm @ rot_z(T * 0.6), col))
        out.append(_mesh(_loft(('hsroll',), [(-0.05, 0.35, 0.37, 0, -0.03), (0.05, 0.35, 0.37, 0, -0.03)],
                               shape=('rib', 18, 0.92)), hm @ trans(0, 0.32, 0) @ rot_z(T * 0.6), _shade(col, 1.4)))
    bv = p.get('bump')
    if bv:                                                     # chunky red faceted forehead bump (pops w/ overshoot)
        k = 1.0 if bv is True else max(0.0, min(1.0, float(bv)))
        g = _ease_back(k, 2.6) if k < 1.0 else 1.0
        if g > 0.01:
            y = 0.245
            B = hm @ trans(0.04, y, _front_z(y) - 0.012) @ rot_x(-12)
            out.append(_mesh(_ico(), B @ rot_y(20) @ scale_m(0.095 * g, 0.08 * g, 0.085 * g), HS_BUMP))
            out.append(_mesh(_ico(), B @ trans(0.008 * g, 0.025 * g, 0.06 * g) @ rot_y(47) @ scale_m(0.055 * g), _shade(HS_BUMP, 1.12)))
            out.append(_flat(B @ trans(-0.025 * g, 0.035 * g, 0.105 * g) @ rot_z(35), (0.04 * g, 0.013 * g, 0.006),
                             (255, 236, 236), unlit=True, **nk))
    sw = p.get('sweat')
    if sw:                                                     # sweat drops sliding down both temples
        k = 1.0 if sw is True else max(0.0, min(1.0, float(sw)))
        t = float(p.get('sweat_t', 0.0) or 0.0)
        for i, (s, sz, ph) in enumerate(((1, 1.0, 0.0), (-1, 0.7, 0.45), (1, 0.55, 0.7))):
            u = (t * 0.7 + ph) % 1.0
            y = 0.22 - 0.3 * u - 0.12 * i
            x = s * (0.3 - 0.02 * i)
            r = 0.045 * sz * k
            if r < 0.004:
                continue
            M = hm @ trans(x, y, 0.06 + 0.06 * i) @ rot_y(s * 70)
            out.append(_mesh(_ico(), M @ scale_m(r, r * 1.15, r * 0.8), HS_SWEAT, emit=0.25, **nk))
            out.append({'kind': 'cone', 'radius': r * 0.8, 'height': r * 1.6, 'segments': 5, 'color': HS_SWEAT,
                        'emit': 0.25, 'cast': False, 'm': M @ trans(0, r * 0.7, 0)})
            out.append(_flat(M @ trans(-r * 0.35, r * 0.3, r * 0.75), (r * 0.35, r * 0.5, 0.004), (255, 255, 255),
                             unlit=True, **nk))
    return out


def _hs_cuffs(p):
    """Steel handcuff rings on both wrists + a short chain between them (follows the forearms)."""
    out = []
    ring = _loft(('hscuff',), [(-0.04, 0.125, 0.13), (0.04, 0.125, 0.13)], shape=('ngon', 8))
    W = []
    for sd in ('l', 'r'):
        F = _fore_m(p, sd) @ trans(0, -FORE_L + 0.07, 0)
        out.append(_mesh(ring, F, HS_STEEL, emit=0.1))
        W.append(np.array(_pt(F, 0, 0, 0)))
    a, b = W
    d = b - a
    n = 4
    for i in range(1, n + 1):
        c = a + d * i / (n + 1)
        out.append(_mesh(_ico(), trans(*c) @ rot_z(40 * i) @ scale_m(0.045 * p['_s'], 0.03 * p['_s'], 0.03 * p['_s']),
                         HS_STEEL, emit=0.1))
    return out


def _hs_outfit_items(st, U, R):
    out = []
    zf = lambda y: float(np.interp(y, *_TORSO_FZ))
    js = st.get('jumpsuit')
    if js:                                                     # orange jumpsuit: tee V, collar, placket, pocket, patch
        col, tee = js['color'], js.get('tee', (246, 246, 240))
        dk = _shade(col, 0.8)
        out.append(_mesh(_panel_geo('hsjv', [(-0.17, 3.985), (0.17, 3.985), (0.0, 3.62)], dz=0.014), U, tee))
        for sx in (-1, 1):
            out.append(_mesh(_panel_geo(('hsjcol', sx), [(sx * 0.17, 3.99), (sx * 0.3, 3.97), (sx * 0.05, 3.66),
                                                         (sx * 0.0, 3.62)][::sx], dz=0.022), U, dk))
        out.append(_mesh(_panel_geo('hsjplk', [(-0.018, 3.62), (0.018, 3.62), (0.018, 2.5), (-0.018, 2.5)], dz=0.02), U, dk))
        out.append(_mesh(_panel_geo('hsjpk', [(-0.36, 3.6), (-0.12, 3.6), (-0.12, 3.34), (-0.36, 3.34)], dz=0.02), U, dk))
        out.append(_mesh(_panel_geo('hsjpatch', [(0.12, 3.6), (0.36, 3.6), (0.36, 3.44), (0.12, 3.44)], dz=0.024), U, tee))
        for i, x in enumerate((0.16, 0.21, 0.26, 0.31)):
            out.append(_mesh(_panel_geo(('hsjbar', i), [(x - 0.012, 3.57), (x + 0.012, 3.57), (x + 0.012, 3.47),
                                                        (x - 0.012, 3.47)], dz=0.03), U, (40, 40, 44)))
        for y in (3.4, 3.1, 2.8):
            out.append(_mesh(_disc_geo(), U @ trans(0, y, zf(y) + 0.028) @ scale_m(0.022, 0.022, 0.01), _shade(col, 0.6)))
    cb = st.get('cop_badge')
    if cb:                                                     # text-free uniform: shield badge, placket, name bar, radio
        bc = cb if isinstance(cb, tuple) else HS_GOLD
        dk = _shade(st.get('shirt', (40, 58, 128)), 0.6)
        out.append(_mesh(_panel_geo('hscplk', [(-0.02, 3.93), (0.02, 3.93), (0.02, 2.52), (-0.02, 2.52)], dz=0.016), U, dk))
        for y in (3.7, 3.4, 3.1, 2.8):
            out.append(_mesh(_disc_geo(), U @ trans(0, y, zf(y) + 0.024) @ scale_m(0.024, 0.024, 0.01), (210, 214, 226)))
        for sx in (-1, 1):
            out.append(_mesh(_panel_geo(('hscflap', sx), [(sx * 0.1, 3.62), (sx * 0.36, 3.62), (sx * 0.34, 3.5),
                                                          (sx * 0.12, 3.5)][::sx], dz=0.018), U, dk))
        bx, by = -0.23, 3.76
        out.append(_mesh(_panel_geo('hscbadge', [(bx - 0.09, by + 0.07), (bx, by + 0.11), (bx + 0.09, by + 0.07),
                                                 (bx + 0.075, by - 0.05), (bx, by - 0.12), (bx - 0.075, by - 0.05)],
                                    dz=0.03), U, bc, emit=0.15))
        out.append(_mesh(_panel_geo('hscbadge2', [(bx - 0.04, by + 0.03), (bx + 0.04, by + 0.03), (bx + 0.03, by - 0.04),
                                                  (bx, by - 0.07), (bx - 0.03, by - 0.04)], dz=0.036), U,
                         _shade(bc, 1.18), emit=0.2))
        out.append(_mesh(_panel_geo('hscname', [(0.14, 3.47), (0.32, 3.47), (0.32, 3.41), (0.14, 3.41)], dz=0.024), U,
                         (226, 230, 238)))
        out.append(_flat(U @ trans(0.3, 3.84, zf(3.84) + 0.05) @ rot_x(-8), (0.11, 0.16, 0.07), (24, 24, 28)))
        out.append(_flat(U @ trans(0.33, 3.97, zf(3.84) + 0.05), (0.02, 0.12, 0.02), (24, 24, 28)))
    return out


# ---------------------------------------------------------------- styles
HEIST = {}
HEIST['milo_gamer'] = dict(MILO, name='milo_gamer', hair=('spiky', (110, 72, 44)), shirt=(46, 54, 96), sleeve_len=2.0,
                           pants=(84, 86, 98), wristband=None, hoodie={'color': (46, 54, 96), 'string': (200, 210, 236)},
                           bloodshot=True, face='deadpan')
HEIST['milo_robber'] = dict(MILO, name='milo_robber', shirt=(34, 34, 40), sleeve_len=2.0, pants=(52, 92, 172),
                            shoes=(40, 40, 46), wristband=None, hoodie={'color': (34, 34, 40), 'string': (150, 150, 160)},
                            ski_mask=HS_MASK, face='smug')
HEIST['milo_jail'] = dict(MILO, name='milo_jail', shirt=HS_ORANGE, sleeve_len=0.6, pants=HS_ORANGE,
                          shoes=(236, 236, 232), wristband=None, jumpsuit={'color': HS_ORANGE, 'tee': (246, 246, 240)},
                          face='deadpan')
_COPX = dict(COP, print=None, cop_badge=HS_GOLD, face='deadpan')
HEIST['cop1'] = dict(_COPX, name='cop1')
HEIST['cop2'] = dict(_COPX, name='cop2', skin=(150, 104, 76), hair=('buzz', (28, 24, 22)), moustache=None, scale=1.05)
HEIST['cop3'] = dict(_COPX, name='cop3', skin=(236, 196, 170), hair=('short', (150, 150, 150)), moustache=(170, 170, 170),
                     scale=1.12, puff=1.1)
HEIST['cop4'] = dict(_COPX, name='cop4', skin=(206, 150, 110), hair=('short', (40, 28, 24)), moustache=None, lashes=True,
                     scale=0.97)
COPS = ['cop1', 'cop2', 'cop3', 'cop4']
TOON_STYLES.update(HEIST)


# ---------------------------------------------------------------- frames for props
def _hs_frame(origin, y, zhint):
    y = np.asarray(y, float)
    y /= (np.linalg.norm(y) + 1e-12)
    z = np.asarray(zhint, float) - y * np.dot(zhint, y)
    z /= (np.linalg.norm(z) + 1e-12)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = np.cross(y, z), y, z, origin
    return M


def controller_frame(style, pose=None):
    """4x4 of the game pad between the mitts: origin = midpoint of the mitt centres pushed 0.05 forward, +X toward
    the right hand, +Y body up (pad face toward the eyes is +Y/-Z), +Z body forward. Scale the pad by pose scale."""
    st, p, B = _ck_body(style, pose)
    a, b = np.array(hand_world(st, p, 'l')), np.array(hand_world(st, p, 'r'))
    Br = _rigid(B)
    M = np.eye(4)
    M[:3, :3] = Br[:3, :3]
    M[:3, 3] = (a + b) / 2 + Br[:3, 2] * 0.05 * p['_s'] - Br[:3, 1] * 0.06 * p['_s']
    return M


def hammer_frame(style, pose=None):
    """4x4 of the claw hammer: origin = right mitt (grip), +Y = up the handle toward the head (head centre at local
    y = HAMMER_L * scale), +Z = the striking face direction (claw at -Z)."""
    st, p, B = _ck_body(style, pose)
    Br = _rigid(B)
    d = np.array(p.get('hammer_dir', (0.0, 1.0, 0.0)), float)
    k = np.array(p.get('hammer_strike', (0.0, 0.0, 1.0)), float)
    return _hs_frame(np.array(hand_world(st, p, 'r')), Br[:3, :3] @ d, Br[:3, :3] @ k)


def hammer_head(style, pose=None):
    """World xyz of the hammer head centre (hammer_frame origin + HAMMER_L along +Y)."""
    st, p = _resolve(style, pose)
    M = hammer_frame(st, p)
    return tuple(float(v) for v in M[:3, 3] + M[:3, 1] * HAMMER_L * p['_s'])


def wheel_frame(style, pose=None):
    """4x4 of the steering wheel for drive(): origin = wheel centre, +Y = 12 o'clock, +Z = forward (away from the
    driver, the wheel face is tilted 30 deg back), radius WHEEL_R * scale. Steering column runs along +Z."""
    st, p, B = _ck_body(style, pose)
    return _rigid(B @ trans(0, 3.3, 1.18) @ rot_x(-30))


def bar_frame(style, pose=None, side='r'):
    """4x4 of the candy bar in tased_chew: origin = mitt centre, +Y = toward the mouth (bar tip ~0.3 along +Y),
    +Z ~ the face's forward. Bar ~0.55 long: centre it at local y 0.1."""
    st, p = _resolve(style, pose)
    h = np.array(hand_world(st, p, side))
    m = np.array(mouth_point(st, p))
    return _hs_frame(h, m - h, np.array(face_forward(st, p)))


# ---------------------------------------------------------------- poses
def _hs_hands(q, style, tl, tr, hand=None):
    q = reach(q, 'l', _body_pt(style, q, *tl), style)
    q = reach(q, 'r', _body_pt(style, q, *tr), style)
    q['hand_l'] = q['hand_r'] = hand
    return q


def controller_hold(pose=None, style='milo_gamer', cuffed=False):
    """Both mitts at mid-chest holding a game pad (controller_frame), elbows in, head tipped a touch down.
    cuffed=True: wrists together (handcuffs drawn)."""
    q = _with(pose, head_pitch=float((pose or {}).get('head_pitch', 6.0) or 0.0))
    x = 0.09 if cuffed else 0.2
    q = _hs_hands(q, style, (-x, 3.4, 0.7), (x, 3.4, 0.7), None)
    if cuffed:
        q['handcuffs'] = True
    return q


def thumbs_mash(pose=None, t=0.0, style='milo_jail', cuffed=True, rate=7.0):
    """FAST alternating thumb jabs on an (invisible) pad at the chest: each hand pops up with the thumb out, then
    jabs down as a fist, alternating rate times/s. cuffed=True (default): wrists together + handcuffs."""
    a = 2 * math.pi * float(rate) * float(t) / 2
    ul, ur = max(0.0, math.sin(a)), max(0.0, -math.sin(a))
    x = 0.1 if cuffed else 0.2
    q = dict(pose or {})
    q.setdefault('head_pitch', 4.0)
    q = reach(q, 'l', _body_pt(style, q, -x, 3.36 + 0.09 * ul, 0.72 - 0.03 * ul), style)
    q = reach(q, 'r', _body_pt(style, q, x, 3.36 + 0.09 * ur, 0.72 - 0.03 * ur), style)
    q['hand_l'] = 'thumb' if ul > 0.25 else 'fist'
    q['hand_r'] = 'thumb' if ur > 0.25 else 'fist'
    if cuffed:
        q['handcuffs'] = True
    return q


def _sm(k):
    k = max(0.0, min(1.0, float(k)))
    return k * k * (3 - 2 * k)


def door_kick(pose=None, k=1.0, style='milo_robber'):
    """Cocky DOOR KICK, right leg: k 0..0.3 chamber (knee up high), 0.3..0.45 kick (leg snaps straight forward, body
    leans back), 0.45..1 hold. Right fist raised holding the hammer (hammer_frame), left arm out for balance."""
    k = max(0.0, min(1.0, float(k)))
    c, x = _sm(k / 0.3), _sm((k - 0.3) / 0.15)
    q = _with(pose, leg_r=(78 * c + 14 * x, 4), knee_r=112 * c - 112 * x, leg_l=(-4 * x, 3), knee_l=12 * c,
              ankle_r=-30 * x, bend=-4 * c - 12 * x, head_pitch=6 * x, arm_r=(150 - 10 * x, 14), elbow_r=40 + 10 * x,
              hand_r='fist', arm_l=(-24 - 16 * x, 34), elbow_l=24, hand_l=None,
              hammer_dir=(0.0, 0.8, -0.6), hammer_strike=(0.0, 0.6, 0.8))
    q.setdefault('face', 'smug')
    return q


def hammer_swing(pose=None, k=1.0, style='milo_robber'):
    """Stiff two-hand OVERHEAD swing: k 0 hammer raised up and back over the head -> 1 slammed down in front at
    waist height (bent over a little). Accelerating (k^2 inside). The hammer HEAD lands at hammer_head(style, pose):
    put the glass case top there at k=1."""
    k = max(0.0, min(1.0, float(k)))
    e = k * k
    a = math.radians(-35 + 160 * e)
    g = np.array([0.0, 3.95 + 1.45 * math.cos(a), 1.45 * math.sin(a)])
    q = _with(pose, bend=22 * e, head_pitch=-6 + 18 * e, leg_l=(14, 4), leg_r=(-8, 4), knee_l=10 + 10 * e, knee_r=6,
              hammer_dir=(0.0, math.cos(a), math.sin(a)), hammer_strike=(0.0, -math.sin(a), math.cos(a)))
    q = _hs_hands(q, style, tuple(g + [-0.07, -0.08, 0]), tuple(g + [0.05, 0, 0]), 'fist')
    q.setdefault('face', 'confident')
    return q


def hammer_rebound(pose=None, k=1.0, style='milo_robber'):
    """The BOING: k 0 = end of hammer_swing -> 1 hammer flipped back up, head of the hammer smacked into the
    forehead, head snapped back, body recoiling, knees buckling (k ~3 frames). Bump: pose['bump']."""
    k = max(0.0, min(1.0, float(k)))
    e = 1 - (1 - k) ** 3
    a = math.radians(125)
    g0 = np.array([0.0, 3.95 + 1.45 * math.cos(a), 1.45 * math.sin(a)])
    g1 = np.array([0.04, 4.0, 0.9])
    d0, d1 = np.array([0.0, math.cos(a), math.sin(a)]), np.array([0.0, 0.94, -0.34])
    d = d0 + (d1 - d0) * e
    d /= np.linalg.norm(d)
    st_ = np.array([0.0, -d[2], d[1]])
    g = g0 + (g1 - g0) * e
    q = _with(pose, bend=22 - 32 * e, head_pitch=12 - 40 * e, leg_l=(14 + 6 * e, 6), leg_r=(-8 - 6 * e, 6),
              knee_l=20 + 18 * e, knee_r=6 + 22 * e, hammer_dir=tuple(d), hammer_strike=tuple(st_))
    q = _hs_hands(q, style, tuple(g + [-0.07, -0.08, 0]), tuple(g + [0.05, 0, 0]), 'fist')
    q.setdefault('face', 'shocked')
    return q


def grab_run(pose=None, t=0.0, style='milo_robber', speed=2.6):
    """Cartoony-STIFF getaway sprint holding a tiny thing (the watch) straight up in the right fist
    (hand_world(style, pose, 'r')), left arm pumping stiff, big strides, upright-ish lean."""
    a = 2 * math.pi * float(speed) * float(t)
    s, c = math.sin(a), math.cos(a)
    base = dict(pose or {})
    q = _with(base, leg_l=(52 * s, 2), leg_r=(-52 * s, 2), knee_l=20 + 80 * max(0.0, -c), knee_r=20 + 80 * max(0.0, c),
              arm_r=(168 + 4 * s, 8), elbow_r=4.0, hand_r='fist', arm_l=(-55 * s, 12), elbow_l=18.0, hand_l='fist',
              bend=8, roll=3 * s, head_pitch=-10, lift=float(base.get('lift', 0.0) or 0.0) + 0.2 * abs(s))
    return q


def waddle(pose=None, t=0.0, speed=2.2):
    """Crouched sneaky WADDLE: knees deep, little shuffling steps, side-to-side roll + yaw wobble, fists tucked at
    the chest. ground=True. Advance pos ~0.9 * speed units/s."""
    a = 2 * math.pi * float(speed) * float(t)
    s, c = math.sin(a), math.cos(a)
    base = dict(pose or {})
    return _with(base, leg_l=(58 + 14 * s, 12), leg_r=(58 - 14 * s, 12), knee_l=96 + 14 * s, knee_r=96 - 14 * s,
                 roll=8 * s, yaw=float(base.get('yaw', 0.0) or 0.0) + 5 * c, bend=30, head_pitch=-26,
                 arm_l=(34, 14), arm_r=(34, 14), elbow_l=104, elbow_r=104, hand_l='fist', hand_r='fist',
                 lift=0.05 * abs(c), ground=True)


def bush_crouch(pose=None, k=1.0, t=0.0):
    """Squatting LOW in a tiny bush, BUTT HIGH and sticking back/up, torso folded forward, head craned up to look
    ahead, arms hugging the shins. Dead still (t adds a tiny breathing bob). ground=True. The bush goes round the
    knees at the feet; the backside sticks out behind (-Z)."""
    k = max(0.0, min(1.0, float(k)))
    q = _with(pose, leg_l=(52 * k, 12 * k), leg_r=(52 * k, 12 * k), knee_l=70 * k, knee_r=70 * k,
              ankle_l=-6 * k, ankle_r=-6 * k, bend=60 * k + 1.2 * math.sin(2 * math.pi * 0.6 * float(t)),
              head_pitch=-58 * k, arm_l=(62 * k, 10 * k), arm_r=(62 * k, 10 * k), elbow_l=30 * k, elbow_r=30 * k,
              hand_l='fist', hand_r='fist', pitch=14 * k, ground=True)
    return q


def drive(pose=None, seat_y=1.45, style='milo_robber', steer=0.0):
    """Seated driving: leaning back a touch, both mitts on the wheel at 10 and 2 (steer deg turns them around the
    wheel), legs forward to the pedals. Wheel: wheel_frame(style, pose) (centre, radius WHEEL_R)."""
    q = sit(pose, seat_y)
    q.update(bend=-6.0, leg_l=(76, 6), leg_r=(76, 4), knee_l=58, knee_r=58, head_pitch=4.0)
    W = wheel_frame(style, q)
    st, p = _resolve(style, q)
    for sd, ang in (('l', 60.0), ('r', -60.0)):
        r = math.radians(ang + float(steer))
        tgt = W @ np.array([-math.sin(r) * WHEEL_R * p['_s'], math.cos(r) * WHEEL_R * p['_s'], -0.06, 1.0])
        q = reach(q, sd, tuple(tgt[:3]), style)
        q['hand_' + sd] = 'fist'
    return q


def dive_out(pose=None, k=1.0, center=None):
    """Stiff DIVE out of a car door: k 0 = crouched leaning out -> 1 = fully horizontal face-down, arms straight
    out ahead, legs straight together, head up. Flies along +Z of yaw; center = world body middle (as missile)."""
    k = max(0.0, min(1.0, float(k)))
    e = _sm(k)
    kw = dict(pitch=35 + 55 * e, roll=0.0, bend=20 * (1 - e), head_pitch=-20 - 40 * e, arm_l=(110 + 62 * e, -2),
              arm_r=(110 + 62 * e, -2), elbow_l=30 * (1 - e), elbow_r=30 * (1 - e), hand_l=None, hand_r=None,
              leg_l=(50 * (1 - e) - 4 * e, 3), leg_r=(40 * (1 - e) - 4 * e, 3), knee_l=70 * (1 - e),
              knee_r=60 * (1 - e), ankle_l=40 * e, ankle_r=40 * e)
    q = _with(pose, **kw)
    q.setdefault('face', 'shocked')
    if center is not None:
        q.update(pivot=(0.0, PLANK_C, 0.0), pos=tuple(float(v) for v in center), ground=False)
    return q


def tased(pose=None):
    """TASED: rigid plank lying face up on the ground, arms locked at the sides, fists, legs together, toes up.
    ground=True: pos = floor point at the FEET, the head lies toward local -Z (yaw turns it). Call
    apply_vibrate(q, g) LAST for the buzz. Default face 'grit'."""
    q = _with(pose, pitch=-90.0, roll=0.0, bend=0.0, head_pitch=-6.0, arm_l=(0.0, 3.0), arm_r=(0.0, 3.0),
              elbow_l=0.0, elbow_r=0.0, hand_l='fist', hand_r='fist', leg_l=(0.0, 1.0), leg_r=(0.0, 1.0),
              knee_l=0.0, knee_r=0.0, ankle_l=-20.0, ankle_r=-20.0, ground=True)
    q.setdefault('face', 'grit')
    return q


def tased_chew(pose=None, k=1.0, t=0.0, style='milo_robber', rate=3.0):
    """tased + the RIGHT hand shoving a candy bar into the mouth (k 0 hand at the side -> 1 at the mouth), jaw
    chomping with t (mouth_open flaps). Bar: bar_frame(style, pose). apply_vibrate LAST."""
    q = tased(dict(pose or {}, face=(pose or {}).get('face', 'eyes_wide')))
    st, p = _resolve(style, q)
    m = np.array(mouth_point(st, p, out=0.0))
    U = _rigid(_root(p) @ _upper(p))
    tgt = m + np.array(face_forward(st, p)) * 0.28 * p['_s'] - U[:3, 1] * 0.22 * p['_s'] + U[:3, 0] * 0.1 * p['_s']
    q = _reach_k(q, 'r', tuple(tgt), style, k, 'fist')
    if 'mouth_open' not in (pose or {}):
        q['mouth_open'] = 0.25 + 0.45 * abs(math.sin(math.pi * float(rate) * float(t))) * float(k)
    return q


def backseat_chill(pose=None, seat_y=1.45, style='milo_robber'):
    """Backseat of the cruiser: slouched back, knees apart, hands CUFFED BEHIND the back (handcuffs drawn), head
    tipped back a little, default face 'serene'."""
    q = sit(pose, seat_y)
    q.update(bend=-16.0, leg_l=(80, 12), leg_r=(80, 12), knee_l=74, knee_r=74, head_pitch=-8.0)
    st, p = _resolve(style, q)
    R = _root(p) @ _upper(p)
    for sd, sx in (('l', -1), ('r', 1)):
        q = reach(q, sd, _pt(R, sx * 0.08, 2.7, -0.45), style)
    q['hand_l'] = q['hand_r'] = 'fist'
    q['handcuffs'] = True
    q.setdefault('face', 'serene')
    return q


def bunk_sit(pose=None, seat_y=1.0, t=None, style='milo_jail', cuffed=True, rate=7.0):
    """Sitting on a LOW metal bunk (seat_y), knees high, feet flat on the floor (pos.y = floor... pos x/z = seat
    point), elbows in, thumbs mashing (t given) or holding still (t None). Default face deadpan."""
    q = sit(pose, seat_y)
    q.update(bend=8.0, head_pitch=-4.0)
    st, p = _resolve(style, q)
    R = _root(p)
    fy = float((pose or {}).get('floor_y', 0.0))
    for sd, sx in (('l', -0.3), ('r', 0.3)):
        so = np.array(_pt(R, sx, 0.0, 1.15))
        so[1] = fy
        q = leg_ik(q, sd, tuple(so), style)
    if t is None:
        return controller_hold(q, style, cuffed)
    return thumbs_mash(q, t, style, cuffed, rate)


def cop_aim(pose=None, style='cop1', aim_yaw=0.0, aim_pitch=0.0):
    """Standing two-hand AIM (taser or pistol): staggered stance, both arms locked out at shoulder height, fists
    together. Weapon at pistol_frames(style, pose) (+Z barrel)."""
    q = _with(pose, leg_l=(14, 6), leg_r=(-10, 6), knee_l=10, knee_r=6, bend=4, head_pitch=-2,
              head_yaw=0.6 * float(aim_yaw))
    st, p, B = _ck_body(style, q)
    ya, pa = math.radians(float(aim_yaw)), math.radians(float(aim_pitch))
    d = np.array([math.sin(ya) * math.cos(pa), math.sin(pa), math.cos(ya) * math.cos(pa)])
    for sd, sx in (('l', -0.07), ('r', 0.07)):
        sv = np.array([math.cos(ya), 0.0, -math.sin(ya)]) * sx
        q = reach(q, sd, _pt(B, *(np.array([0.0, SHOULDER_Y - 0.05, 0.0]) + d * 1.6 + sv)), style)
        q['hand_' + sd] = 'fist'
    q.setdefault('face', 'cold')
    return q


# =====================================================================================================================
# HAIR FILM ADDITIONS (backward compatible: every older style/pose builds byte-identical items;
#   tests/cast/hair_digest.py; see briefs/API_HAIR_cast.md)
#   THE COWLICK: pose/style key cowlick 0..1 (grows with overshoot below 1) = one massive jagged faceted steel-sheened
#       spike off the front hairline (~1 head tall); cowlick_bend deg (+ tips it forward), cowlick_stretch (length
#       x), gleam_t 0..1 (bright band + sparkle travelling base -> tip; None = off). cowlick_frame / cowlick_tip /
#       cowlick_width landmarks.
#   faces: blank, smug_u, shock_o, squint_grit, panic_big, proud (on hair-film styles 'squint' -> squint_grit and
#       'panic' -> panic_big; older styles keep the old aliases). sticker True|rgb: green APPROVED permit sticker.
#   styles: milo_pj, milo_biz, landlord, mechanic, neighbor, inspector. style keys: barefoot, pj_bands rgb,
#       overshirt {'tee'}, gut, overalls {'color','strap'}, clipboard, hair ('combover', rgb), hair_film.
#   pose keys: concrete_feet True|0..1. frames: pocket_world/pocket_frame, comb_frame, mallet_frame, bill_frame,
#       drill_frame, notice_frame, wrench_frame, clipboard_frame, phone2_frame, concrete_box.
#   poses: sit_up_bed, comb_up, self_hammer, lift_crouch, pry_lever, march_stairs, brace_up, yank_down,
#       toilet_sit, mallet_tap, slap_sticker, wave_bill, drill_up, pocket_slide, walk_out, mechanic_crouch.
# =====================================================================================================================
HR_STEEL = (196, 210, 232)
HR_GLEAM = (255, 255, 236)
HR_GREEN = (40, 206, 80)
HR_CONCRETE = (150, 150, 146)
HR_BROWN_SUIT = (128, 88, 54)
COWLICK_L = 0.86                    # spike length (head-local units, head is 0.82 tall) at cowlick = 1
COWLICK_W = (0.23, 0.17)             # base half-width x / half-depth z (head-local)
COWLICK_BASE = (0.0, 0.3, 0.17)    # base centre in head-local coords (front hairline, half sunk in the skull)
COWLICK_TILT = -7.0                 # axis tilted back a touch (shark fin)
MALLET_L = 0.5
DRILL_L = 0.95
_HR_OUTFIT = ('overshirt', 'gut', 'overalls')
_HR_REMAP = {'squint': 'squint_grit', 'panic': 'panic_big'}
_FACE.update({
    'blank': (1.0, 1.0, -0.004, (-0.002, 0, -0.002, 0), 'line', 1.05),
    'smug_u': (1.0, 1.0, -0.006, (0.04, -10, -0.002, 6), 'u_smug', 1.0),
    'shock_o': (1.0, 1.0, 0.012, (0.07, -6, 0.07, -6), 'big_o', 1.0),
    'squint_grit': (1.0, 1.0, -0.006, (-0.024, 24, -0.024, 24), 'grit', 1.0),
    'panic_big': (1.0, 1.0, 0.01, (0.06, -26, 0.06, -26), 'panic_o', 1.0),
    'proud': (1.0, 1.0, 0.0, (0.04, -8, 0.04, -8), 'proud', 1.0),
})
_BROW_H.update({'squint_grit': 0.04, 'blank': 0.026, 'smug_u': 0.028})
_ALIAS.update({'deadpan_flat': 'blank', 'smug_genius': 'smug_u', 'shocked_o': 'shock_o', 'grit_squint': 'squint_grit',
               'proud_smile': 'proud'})
EXPRESSIONS = tuple(_FACE) + tuple(_ALIAS)
_HR_EYES = {'blank': ('lid', 0.5, 0), 'smug_u': ('lid', 0.62, -12), 'shock_o': ('huge', 1.0, 0),
            'squint_grit': ('slit', 0, 0), 'panic_big': ('huge', 0.85, 0), 'proud': ('arc', 0, 0)}
_HR_MOUTHS = ('u_smug', 'big_o', 'panic_o', 'proud')


# ---------------------------------------------------------------- face pieces
def _hr_eye(kind, place, x, y, s, blink, lx, ly, nk, disc):
    k, a, ang = kind
    out = []
    if k == 'huge':
        return _ck_eye(place, x, y, s, a, blink, lx, ly, nk, disc)
    if blink > 0.85 or k == 'slit':                            # closed / determined squint: a heavy slanted bar
        out.append(_flat(place(x, y - 0.006, 0.006, s * 12 if k == 'slit' else 0), (0.07, 0.024, 0.012), INK, **nk))
        return out
    if k == 'arc':                                             # proud: happy closed ^ ^ arcs
        for v in (-1, 1):
            out.append(_flat(place(x + v * 0.02, y - 0.002, 0.006, -v * 32), (0.05, 0.02, 0.012), INK, **nk))
        return out
    lid = float(a)                                             # half-lidded: dark eye under a flat lid bar
    h = 0.07 * (1.0 - lid) + 0.012
    px = 0.012 * float(lx)
    out.append(_mesh(disc, place(x + px, y - 0.006 - 0.018 * lid) @ scale_m(0.028, h, 0.012), INK, **nk))
    out.append(_flat(place(x, y + 0.03 - 0.05 * lid, 0.009, s * ang), (0.078, 0.02, 0.012), INK, **nk))
    out.append(_mesh(disc, place(x + px - 0.009, y - 0.012 - 0.012 * lid, 0.011) @ scale_m(0.006, 0.006, 0.006),
                     (255, 255, 255), unlit=True, **nk))
    return out


def _hr_mouth(mk, p, place, ink, nk, w):
    out = []
    y = MOUTH_Y
    if mk == 'u_smug':                                         # smug closed U, thick, a touch lopsided + dimple
        out.append(_flat(place(0.01, y - 0.022, 0.004), (0.11, 0.024, 0.012), ink, **nk))
        for s in (-1, 1):
            out.append(_flat(place(0.01 + s * 0.068, y + 0.008 + (0.008 if s > 0 else 0), 0.004, s * 60),
                             (0.08, 0.024, 0.012), ink, **nk))
        out.append(_flat(place(0.125, y + 0.05, 0.004, -24), (0.03, 0.014, 0.012), ink, **nk))
    elif mk == 'proud':                                        # small upturned closed smile
        out.append(_flat(place(0, y - 0.008, 0.004), (0.06, 0.017, 0.012), ink, **nk))
        for s in (-1, 1):
            out.append(_flat(place(s * 0.04, y + 0.002, 0.004, s * 34), (0.04, 0.017, 0.012), ink, **nk))
    else:                                                      # big_o (shock) / panic_o (wobbly open + teeth)
        m = p.get('mouth')
        m = 1.0 if m is None else max(0.3, float(m))
        if mk == 'big_o':
            rx, ry = 0.058 * m, 0.085 * m
            yc = y - 0.03
        else:
            rx, ry = 0.085 * m, 0.055 * m
            yc = y - 0.016
        out.append(_mesh(_disc_geo(), place(0, yc, 0.0) @ scale_m(rx + 0.012, ry + 0.012, 0.01), ink, **nk))
        out.append(_mesh(_disc_geo(), place(0, yc, 0.004) @ scale_m(rx, ry, 0.01), CK_MOUTH, **nk))
        out.append(_mesh(_disc_geo(), place(0, yc - ry * 0.5, 0.008) @ scale_m(rx * 0.6, ry * 0.32, 0.01),
                         CK_TONGUE, **nk))
        if mk == 'panic_o':
            out.append(_flat(place(0, yc + ry * 0.62, 0.01), (rx * 1.3, 0.018, 0.008), TEETH, unlit=True, **nk))
    return out


def _hr_combover(hm, col):
    out = [_mesh(_fringe_geo(), hm, col)]
    for i, z in enumerate((0.16, 0.08, 0.0, -0.08, -0.16)):
        xs = np.linspace(-0.27, 0.2 - 0.02 * i, 6)
        pts = []
        for x in xs:
            q = 1 - (x / 0.31) ** 2 - (z / 0.33) ** 2
            pts.append((x, 0.1 + 0.345 * math.sqrt(max(0.02, q)) + 0.012, z))
        for a, b in zip(pts[:-1], pts[1:]):
            c = [(a[j] + b[j]) / 2 for j in range(3)]
            ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            L = math.hypot(b[0] - a[0], b[1] - a[1]) + 0.012
            out.append(_flat(hm @ trans(*c) @ rot_z(ang), (L, 0.03, 0.05), _shade(col, 0.75) if i % 2 else col))
    return out


# ---------------------------------------------------------------- the cowlick
def _hr_cowlick_geo():
    """Unit spike (base at origin, apex at y=1, half-width ~1 at the base): jagged stacked hexagonal rings with
    sawtooth ledges, convex leading edge (+z bulge). Returns (dark-facet geo, light steel-facet geo)."""
    g = _GEO.get('hrcowlick')
    if g is not None:
        return g
    rng = np.random.RandomState(7)
    hs = [(-0.1, 0.9), (0.0, 1.0), (0.2, 0.84), (0.21, 0.94), (0.42, 0.68), (0.62, 0.47), (0.63, 0.56), (0.82, 0.28)]
    n = 5
    rings, ctr = [], []
    for j, (h, r) in enumerate(hs):
        tw = math.radians(20 if j % 2 else -16)
        cz = 0.55 * max(0.0, h) * (1 - max(0.0, h))
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n + tw
            rr = r * (0.78 + 0.4 * rng.rand())
            ring.append((math.sin(a) * rr, h, cz + math.cos(a) * rr * 1.0))
        rings.append(ring)
        ctr.append(np.array([0.0, h, cz]))
    V = [v for ring in rings for v in ring] + [(0.0, 1.0, -0.04)]
    apex = len(V) - 1
    Vn = np.asarray(V, float)
    dark, light = [], []

    def wind(f, c):
        P = Vn[f]
        nr = np.zeros(3)
        for k in range(1, len(f) - 1):
            nr += np.cross(P[k] - P[0], P[k + 1] - P[0])
        return list(f) if np.dot(nr, P.mean(axis=0) - c) >= 0 else list(f[::-1])
    for j in range(len(rings) - 1):
        c = (ctr[j] + ctr[j + 1]) / 2
        for i in range(n):
            f = [j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i]
            (light if (i + j) % 3 == 0 else dark).append(wind(f, c))
    j = len(rings) - 1
    for i in range(n):
        f = [j * n + i, j * n + (i + 1) % n, apex]
        (light if (i + (j // 2)) % 3 == 0 else dark).append(wind(f, ctr[j] + np.array([0, 0.05, 0])))
    dark.append(wind(list(range(n)), ctr[0] + np.array([0, 1.0, 0])))
    g = (('hrcowlick_d', Vn, dark), ('hrcowlick_l', Vn, light))
    _GEO['hrcowlick'] = g
    return g


def _hr_cow_k(st, p):
    v = p.get('cowlick', st.get('cowlick'))
    if not v:
        return 0.0
    k = 1.0 if v is True else max(0.0, min(1.0, float(v)))
    return _ease_back(k, 2.4) if k < 1.0 else 1.0


def _hr_cow_m(st, p, hm=None):
    """(A, L, wx, wz): A = head-local->world 4x4 at the cowlick base, +Y along the axis (unscaled spike frame),
    L/wx/wz = length and base half-widths in head-local units (scaled by growth)."""
    if hm is None:
        hm = _root(p) @ _upper(p) @ _head_local(p)
    g = _hr_cow_k(st, p)
    A = hm @ trans(*COWLICK_BASE) @ rot_x(COWLICK_TILT + float(p.get('cowlick_bend', 0.0) or 0.0))
    L = COWLICK_L * g * float(p.get('cowlick_stretch', 1.0) or 1.0)
    wk = min(1.0, 0.35 + 0.65 * g) if g < 1 else 1.0
    return A, L, COWLICK_W[0] * wk, COWLICK_W[1] * wk


def _hr_cowlick_items(st, p, hm):
    g = _hr_cow_k(st, p)
    if g < 0.01:
        return []
    col = st['hair'][1] if st.get('hair') else (110, 72, 44)
    A, L, wx, wz = _hr_cow_m(st, p, hm)
    gd, gl = _hr_cowlick_geo()
    S = A @ scale_m(wx, L, wz)
    base = _lerp3(_shade(col, 0.95), (90, 110, 150), 0.18)
    nc = dict(cast=False)
    out = [_mesh(gd, S, base, **nc), _mesh(gl, S, _lerp3(col, HR_STEEL, 0.8), emit=0.25, **nc)]
    # jagged side shards at the base (bangs fanning out of the spike root)
    for sx, a, ln in ((-1, 30, 0.36), (1, 26, 0.3), (-1, 52, 0.2), (1, 54, 0.22)):
        M = A @ trans(sx * wx * 0.55, L * 0.07, wz * 0.1) @ rot_z(-sx * a) @ rot_y(sx * 25)
        out.append(_mesh(gd, M @ scale_m(wx * 0.5, L * ln, wz * 0.55), base, **nc))
        out.append(_mesh(gl, M @ scale_m(wx * 0.5, L * ln, wz * 0.55), _lerp3(col, HR_STEEL, 0.8), emit=0.25, **nc))
    gt = p.get('gleam_t')
    if gt is not None and 0.0 <= float(gt) <= 1.0:            # glint band travelling base -> tip + sparkle
        u = 0.06 + 0.86 * float(gt)
        r = max(0.12, (1 - u) ** 0.85)
        cz = 0.55 * u * (1 - u) * wz
        nk = dict(cast=False)
        B = A @ trans(0, L * u, cz) @ rot_z(18)
        out.append(_mesh(_loft(('hrgleam',), [(-0.5, 1.0, 1.0), (0.5, 1.0, 1.0)], shape=('ngon', 6)),
                         B @ scale_m(wx * r * 1.3, 0.09, wz * r * 1.3), HR_GLEAM, unlit=True, emit=1.0, **nk))
        F = A @ trans(wx * r * 0.3, L * u, cz + wz * r * 1.35)
        for a, sz in ((0, 0.34), (90, 0.34), (45, 0.16), (135, 0.16)):
            out.append(_flat(F @ rot_z(a), (sz, 0.026, 0.006), (255, 255, 255), unlit=True, emit=1.0, **nk))
    return out


def cowlick_frame(style, pose=None, u=0.0):
    """Rigid world 4x4 on the cowlick axis at fraction u (0 = base at the hairline, 1 = tip): +Y = toward the tip,
    +Z = the face's forward (perpendicular to the axis), +X = the head's right. Follows head pitch/yaw, bend,
    growth. Bolts go along +X / +Z through it; see cowlick_width for its half-thickness at u."""
    st, p = _resolve(style, pose)
    A, L, wx, wz = _hr_cow_m(st, p)
    uu = float(u)
    o = np.array(_pt(A, 0, L * uu, 0.55 * uu * (1 - uu) * wz))
    tip = np.array(_pt(A, 0, L, 0))
    base = np.array(_pt(A, 0, 0, 0))
    y = tip - base if np.linalg.norm(tip - base) > 1e-6 else np.array(A[:3, 1])
    return _hs_frame(o, y, np.array(A[:3, 2]))


def cowlick_tip(style, pose=None):
    """World xyz of the cowlick tip (fridge / bumper / ceiling contact point)."""
    st, p = _resolve(style, pose)
    A, L, wx, wz = _hr_cow_m(st, p)
    return _pt(A, 0, L, 0)


def cowlick_len(style, pose=None):
    """World length base -> tip."""
    st, p = _resolve(style, pose)
    return float(np.linalg.norm(np.array(cowlick_tip(st, p)) - np.array(_pt(_hr_cow_m(st, p)[0], 0, 0, 0))))


def cowlick_width(style, pose=None, u=0.0):
    """(half-width along frame X, half-depth along frame Z) in world units at fraction u (average, the facets are
    jagged +-15%)."""
    st, p = _resolve(style, pose)
    A, L, wx, wz = _hr_cow_m(st, p)
    k = p['_s'] * p['_hs'] * HEAD_K * max(0.0, 1 - float(u)) ** 0.85
    return wx * k, wz * k


# ---------------------------------------------------------------- sticker, concrete, clipboard, pj bands
_HR_IMG = {}


def _hr_sticker_img():
    im = _HR_IMG.get('sticker')
    if im is None:
        from PIL import ImageFont
        W, H = 300, 260
        im = Image.new('RGBA', (W, H), HR_GREEN + (255,))
        d = ImageDraw.Draw(im)
        d.rectangle((8, 8, W - 9, H - 9), outline=(255, 255, 255), width=8)
        d.rectangle((22, 22, W - 23, H - 23), outline=(20, 120, 50), width=4)
        d.line([(110, 70), (140, 104), (196, 42)], fill=(255, 255, 255), width=18)
        try:
            f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 44)
        except Exception:
            f = ImageFont.load_default()
        d.text((W // 2, 170), 'APPROVED', font=f, fill=(255, 255, 255), anchor='mm')
        d.rectangle((40, 206, W - 40, 216), fill=(20, 120, 50))
        _HR_IMG['sticker'] = im
    return im


def _hr_sticker(p, hm):
    v = p.get('sticker')
    col = tuple(v) if isinstance(v, (tuple, list)) else HR_GREEN
    y = -0.15
    P = _hs_plane(hm, 0.0, y, 0.03)
    out = [_flat(P @ trans(0, 0, -0.006), (0.32, 0.27, 0.012), col, cast=False),
           {'kind': 'quad', 'size': (0.32, 0.27), 'img': _hr_sticker_img(), 'tex_key': ('hrsticker',),
            'm': P @ trans(0, 0, 0.002), 'unlit': True, 'cast': False}]
    for sx in (-1, 1):                                         # wings wrapping round the cheeks
        W = P @ trans(sx * 0.16, 0, -0.006) @ rot_y(sx * 42) @ trans(sx * 0.045, 0, 0)
        out.append(_flat(W, (0.095, 0.27, 0.012), _shade(col, 0.92), cast=False))
    return out


def concrete_box(style, pose=None):
    """(centre xyz, size (sx, sy, sz), yaw deg) of the concrete block round both feet (bottom on the lowest sole)."""
    st, p = _resolve(style, pose)
    a = np.array(_pt(_sole_m(p, 'l'), 0, 0, 0.08))
    b = np.array(_pt(_sole_m(p, 'r'), 0, 0, 0.08))
    s = p['_s']
    yaw = float(p.get('yaw', 0.0) or 0.0)
    v = concrete_k(p)
    w = abs((b - a) @ np.array([math.cos(math.radians(yaw)), 0, -math.sin(math.radians(yaw))])) + 0.75 * s
    h = (ANKLE_Y + 0.42) * s * v
    c = (a + b) / 2
    y0 = min(a[1], b[1])
    return (float(c[0]), float(y0 + h / 2), float(c[2])), (float(w), float(h), float(1.0 * s)), yaw


def concrete_k(p):
    v = p.get('concrete_feet')
    if not v:
        return 0.0
    return 1.0 if v is True else max(0.0, min(1.0, float(v)))


def _hr_concrete(st, p):
    c, (w, h, d), yaw = concrete_box(st, p)
    if h < 0.01:
        return []
    M = trans(*c) @ rot_y(yaw)
    geo = _loft(('hrconc',), [(-0.5, 0.5, 0.5), (0.36, 0.5, 0.5), (0.5, 0.44, 0.43)], shape=('oct', 0.8, 0.78))
    out = [_mesh(geo, M @ scale_m(w, h, d), HR_CONCRETE)]
    rng = np.random.RandomState(3)
    for i in range(5):                                         # lumpy faceted drips/chunks on top + sides
        x, z = (rng.rand() - 0.5) * w * 0.8, (rng.rand() - 0.5) * d * 0.7
        r = 0.09 + 0.06 * rng.rand()
        out.append(_mesh(_ico(), M @ trans(x, h * 0.48, z) @ rot_y(40 * i) @ scale_m(r * 1.4, r * 0.6, r),
                         _shade(HR_CONCRETE, 1.08 if i % 2 else 0.92)))
    return out


def clipboard_frame(style, pose=None):
    """4x4 of the inspector's clipboard (0.5 x 0.66 board): origin = board centre, +Y = board up (clip end), +Z =
    the writing face. Held at the left mitt: in front of the belly when the hand is at chest/belly height, at the
    hip (face outward) when the arm hangs."""
    st, p = _resolve(style, pose)
    B = _rigid(_root(p) @ _upper(p))
    h = np.array(hand_world(st, p, 'l'))
    s = p['_s']
    loc = (np.linalg.inv(B) @ np.append(h, 1.0))[:3]
    if loc[1] / s < 2.9 - (p['pos'][1] * 0) and loc[2] < 0.3 * s:   # hanging arm: board at the hip, face out
        return _hs_frame(h + B[:3, 1] * 0.05 * s - B[:3, 0] * 0.06 * s, B[:3, 1], -B[:3, 0]) @ trans(0, 0, 0)
    z = B[:3, 2] * 0.85 + B[:3, 1] * 0.5
    return _hs_frame(h + B[:3, 2] * 0.07 * s + B[:3, 0] * 0.12 * s, B[:3, 1] - z * np.dot(B[:3, 1], z), z)


def _hr_clipboard(st, p):
    M = clipboard_frame(st, p) @ scale_m(p['_s'])
    return [_flat(M, (0.5, 0.66, 0.03), (150, 104, 60)),
            _flat(M @ trans(0, -0.04, 0.018), (0.42, 0.52, 0.01), (250, 250, 246)),
            _flat(M @ trans(0, 0.3, 0.03), (0.2, 0.08, 0.04), (190, 196, 206), emit=0.15)] + \
        [_flat(M @ trans(-0.03 + 0.03 * (i % 2), 0.12 - 0.1 * i, 0.026), (0.3, 0.02, 0.006), (120, 130, 150))
         for i in range(4)]


def _hr_any(st, p):
    return bool(st.get('cowlick') or p.get('cowlick') or p.get('sticker') or p.get('concrete_feet')
                or st.get('clipboard') or st.get('pj_bands') or p.get('gleam_t') is not None)


def _hr_extras(st, p, hm, skin, U, R):
    out = []
    if p.get('sticker'):
        out += _hr_sticker(p, hm)
    out += _hr_cowlick_items(st, p, hm)
    if p.get('concrete_feet'):
        out += _hr_concrete(st, p)
    if st.get('clipboard'):
        out += _hr_clipboard(st, p)
    bc = st.get('pj_bands')
    if bc:                                                     # pyjama pants: contrasting bands + ankle cuffs
        for sd in ('l', 'r'):
            t, s = _thigh_m(p, sd), _shin_m(p, sd)
            for y in (-0.3, -0.75):
                out.append(_mesh(_limb_geo('hrbandT', 0.09, 0.196 - 0.04 * (-y / 1.2), 0.19 - 0.04 * (-y / 1.2)),
                                 t @ trans(0, y + 0.045, 0), bc))
            for y in (-0.35,):
                out.append(_mesh(_limb_geo('hrbandS', 0.09, 0.15, 0.145), s @ trans(0, y + 0.045, 0), bc))
            out.append(_mesh(_limb_geo('hrcuff', 0.12, 0.13, 0.135), s @ trans(0, -SHIN_L + 0.08, 0), bc))
    return out


# ---------------------------------------------------------------- outfits: open shirt + pocket, gut, overalls
def _hr_outfit_items(st, U, R):
    out = []
    zf = lambda y: float(np.interp(y, *_TORSO_FZ))
    os_ = st.get('overshirt')
    if os_:
        sh, tee = st.get('shirt', (60, 150, 140)), os_.get('tee', (246, 246, 240))
        dk, lt = _shade(sh, 0.78), _shade(sh, 1.14)
        out.append(_mesh(_panel_geo('hrtee', [(-0.14, 4.0), (0.14, 4.0), (0.13, 2.46), (-0.13, 2.46)], dz=0.014), U, tee))
        out.append(_mesh(_panel_geo('hrteec', [(-0.13, 4.02), (0.13, 4.02), (0.08, 3.94), (-0.08, 3.94)], dz=0.022), U,
                         _shade(tee, 0.86)))
        for sx in (-1, 1):
            out.append(_mesh(_panel_geo(('hredge', sx), [(sx * 0.13, 3.86), (sx * 0.17, 3.86), (sx * 0.16, 2.46),
                                                        (sx * 0.12, 2.46)][::sx], dz=0.022), U, dk))
            out.append(_mesh(_panel_geo(('hrcol', sx), [(sx * 0.12, 4.0), (sx * 0.34, 3.98), (sx * 0.2, 3.8),
                                                       (sx * 0.14, 3.68)][::sx], dz=0.03), U, lt))
        for y in (3.5, 3.15, 2.8):
            out.append(_mesh(_disc_geo(), U @ trans(0.19, y, zf(y) + 0.026) @ scale_m(0.02, 0.02, 0.01), (240, 240, 236)))
        out.append(_mesh(_panel_geo('hrpk', [(-0.38, 3.66), (-0.2, 3.66), (-0.2, 3.4), (-0.38, 3.4)], dz=0.028), U, dk))
        out.append(_mesh(_panel_geo('hrpkh', [(-0.385, 3.67), (-0.195, 3.67), (-0.195, 3.62), (-0.385, 3.62)],
                                    dz=0.034), U, _shade(sh, 0.6)))
    if st.get('gut'):                                          # pot belly: jacket-brown dome + shirt strip + tie
        su = st.get('suit') or {}
        sh, jc = su.get('shirt', (236, 230, 206)), st.get('shirt', HR_BROWN_SUIT)
        out.append(_mesh(_ico(), U @ trans(0, 2.86, 0.2) @ rot_y(18) @ scale_m(0.42, 0.56, 0.42), jc))
        out.append(_mesh(_ico(), U @ trans(0, 2.9, 0.24) @ scale_m(0.16, 0.5, 0.41), sh))
        out.append(_flat(U @ trans(0.0, 3.26, 0.47) @ rot_x(-48), (0.075, 0.36, 0.014), su.get('tie', (180, 150, 40))))
        for y, z in ((3.0, 0.62), (2.76, 0.62), (2.52, 0.52)):
            out.append(_mesh(_disc_geo(), U @ trans(0.0, y, z) @ scale_m(0.022, 0.022, 0.01), (90, 80, 70)))
        out.append(_mesh(_loft(('hrbelt',), [(2.4, 0.39, 0.3, 0, 0.06), (2.5, 0.39, 0.3, 0, 0.06)],
                               shape=('oct', 0.62, 0.6)), R, (40, 28, 20)))
    ov = st.get('overalls')
    if ov:
        c, sc = ov['color'], ov.get('strap', ov['color'])
        out.append(_mesh(_panel_geo('hrbib', [(-0.27, 3.5), (0.27, 3.5), (0.33, 2.46), (-0.33, 2.46)], dz=0.018), U, c))
        out.append(_mesh(_panel_geo('hrbibp', [(-0.14, 3.36), (0.14, 3.36), (0.14, 3.1), (-0.14, 3.1)], dz=0.026), U,
                         _shade(c, 0.8)))
        for sx in (-1, 1):
            out.append(_mesh(_panel_geo(('hrstrap', sx), [(sx * 0.17, 3.5), (sx * 0.27, 3.5), (sx * 0.32, 3.99),
                                                         (sx * 0.22, 3.99)][::sx], dz=0.02), U, sc))
            out.append(_mesh(_disc_geo(), U @ trans(sx * 0.22, 3.46, zf(3.46) + 0.03) @ scale_m(0.035, 0.035, 0.012),
                             (220, 190, 80), emit=0.15))
            out.append(_flat(U @ trans(sx * 0.2, 3.3, -0.28) @ rot_z(sx * 14), (0.1, 1.3, 0.02), sc))
        out.append(_mesh(_loft(('hrbibback',), [(2.46, 0.4, 0.24), (3.1, 0.415, 0.25)], shape=('oct', 0.62, 0.6)), U, c))
    return out


# ---------------------------------------------------------------- styles
HAIR = {}
_HRM = dict(MILO, hair_film=True, cowlick=1, wristband=None, face='blank')
HAIR['milo_pj'] = dict(_HRM, name='milo_pj', shirt=(150, 196, 232), sleeve_len=0.45, pants=(70, 92, 168),
                       pj_bands=(236, 226, 150), barefoot=True)
HAIR['milo_biz'] = dict(_HRM, name='milo_biz', shirt=(46, 156, 140), sleeve_len=0.55, pants=(52, 92, 172),
                        shoes=(246, 246, 248), overshirt={'tee': (248, 248, 244)})
HAIR['landlord'] = dict(name='landlord', hair_film=True, skin=(234, 192, 160), hair=('combover', (96, 74, 52)),
                        shirt=HR_BROWN_SUIT, sleeve_len=2.0, pants=_shade(HR_BROWN_SUIT, 0.9), shoes=(58, 38, 26),
                        suit={'shirt': (236, 228, 196), 'tie': (196, 156, 40), 'lapel': _shade(HR_BROWN_SUIT, 0.8)},
                        cuffs=(236, 228, 196), gut=True, moustache=(96, 74, 52), face='smug', scale=1.02)
HAIR['mechanic'] = dict(name='mechanic', hair_film=True, skin=(182, 126, 92), hair=('short', (36, 28, 24)),
                        hat=('cap', (210, 52, 40)), shirt=(120, 122, 130), sleeve_len=0.45, pants=(56, 88, 150),
                        shoes=(60, 44, 34), shoe_kind='boot', overalls={'color': (56, 88, 150)}, face='neutral')
HAIR['neighbor'] = dict(name='neighbor', hair_film=True, skin=(242, 208, 182), hair=('curly', (196, 100, 50)),
                        shirt=(246, 206, 70), sleeve_len=0.45, pants=(80, 140, 210), shorts=True, barefoot=True,
                        face='panic_big', scale=0.98)
HAIR['inspector'] = dict(name='inspector', hair_film=True, skin=(198, 142, 102), hair=('short', (40, 30, 26)),
                         hat=('hardhat', (252, 210, 24)), shirt=(236, 236, 230), sleeve_len=2.0, pants=(72, 76, 88),
                         shoes=(96, 66, 40), shoe_kind='boot', vest={'color': (255, 116, 22), 'stripe': (232, 236, 244)},
                         clipboard=True, glasses=True, face='deadpan')
TOON_STYLES.update(HAIR)


# ---------------------------------------------------------------- frames for props
def pocket_frame(style, pose=None):
    """milo_biz chest pocket (wearer's left): 4x4 at the pocket mouth centre, +Y up out of the pocket, +Z out of
    the chest. A notice slid in: put its bottom edge at the origin, sliding along -Y."""
    st, p, B = _ck_body(style, pose)
    zf = float(np.interp(3.66, *_TORSO_FZ))
    return _rigid(B @ trans(-0.29, 3.66, zf + 0.04))


def pocket_world(style, pose=None):
    return tuple(float(v) for v in pocket_frame(style, pose)[:3, 3])


def comb_frame(style, pose=None):
    """comb_up: 4x4 at the right mitt: +Y = the cowlick axis (comb travel), +Z = toward the spike (teeth),
    +X = along the comb. Comb ~0.5 long, 0.12 wide, centred at local z 0.08."""
    st, p = _resolve(style, pose)
    C = cowlick_frame(st, p, 0.4)
    return _hs_frame(np.array(hand_world(st, p, 'r')), C[:3, 1], -C[:3, 2])


def _hr_tool_frame(st, p, side='r', key='tool'):
    _st, _p, B = _ck_body(st, p)
    Br = _rigid(B)
    d = np.array(p.get(key + '_dir', (0.0, 1.0, 0.0)), float)
    k = np.array(p.get(key + '_strike', (0.0, 0.0, 1.0)), float)
    return _hs_frame(np.array(hand_world(st, p, side)), Br[:3, :3] @ d, Br[:3, :3] @ k)


def mallet_frame(style, pose=None):
    """Tiny mallet (mallet_tap): origin = right mitt, +Y up the handle (head centre at MALLET_L * scale), +Z = the
    striking face."""
    st, p = _resolve(style, pose)
    return _hr_tool_frame(st, p, 'r', 'mallet')


def drill_frame(style, pose=None):
    """Drill (drill_up): origin = right mitt (grip), +Y = the bit direction (bit tip at DRILL_L * scale), +Z = the
    drill body's top/back. Put the bolt at the bit tip."""
    st, p = _resolve(style, pose)
    return _hr_tool_frame(st, p, 'r', 'drill')


def bill_frame(style, pose=None):
    """$20 bill (wave_bill) / notice (pocket_slide): origin = right mitt, +Y = body up, +Z = body forward; the bill
    (~0.62 x 0.28) sits at local y 0.18."""
    st, p, B = _ck_body(style, pose)
    Br = _rigid(B)
    return _hs_frame(np.array(hand_world(st, p, 'r')), Br[:3, 1], Br[:3, 2])


notice_frame = bill_frame


def wrench_frame(style, pose=None):
    """Wrench (mechanic_crouch): origin = right mitt, +Y = along the handle toward the jaw (jaw at ~0.55), +Z =
    body forward. The jaw sits on the hub; the handle rotates with t."""
    st, p = _resolve(style, pose)
    return _hr_tool_frame(st, p, 'r', 'wrench')


def phone2_frame(style, pose=None):
    """toilet_sit: phone held in BOTH hands, 4x4 at the midpoint of the mitts, +Z = screen toward the eyes."""
    st, p = _resolve(style, pose)
    c = (np.array(hand_world(st, p, 'l')) + np.array(hand_world(st, p, 'r'))) / 2
    B = _rigid(_root(p) @ _upper(p))
    z = np.array(head_center(st, p)) - c
    return _hs_frame(c + 0.06 * p['_s'] * z / (np.linalg.norm(z) + 1e-9), B[:3, 1], z)


# ---------------------------------------------------------------- poses
def _hr_local(style, q, world):
    st, p, B = _ck_body(style, q)
    return (np.linalg.inv(B) @ np.append(np.asarray(world, float), 1.0))[:3]


def sit_up_bed(pose=None, k=1.0, bed_y=1.5):
    """Rigid SIT-UP in bed: k 0 lying flat on the back (legs straight on the mattress, head toward -Z) -> 1 sitting
    bolt upright (pops with a small overshoot past vertical). bed_y = mattress top; pos x/z = the hips."""
    k = max(0.0, min(1.0, float(k)))
    e = _ease_back(k, 1.4) if k < 1.0 else 1.0
    q = sit(pose, bed_y)
    q.update(leg_l=(90, 3), leg_r=(90, 3), knee_l=0.0, knee_r=0.0, ankle_l=-10.0, ankle_r=-10.0, bend=-90 * (1 - e),
             arm_l=(0.0, 4.0), arm_r=(0.0, 4.0), elbow_l=0.0, elbow_r=0.0, head_pitch=0.0, hand_l=None, hand_r=None)
    q.setdefault('face', 'blank')
    return q


def comb_up(pose=None, k=1.0, style='milo_pj'):
    """Right hand drags a comb UP the cowlick front: k 0 at the base -> 1 as high as the arm reaches (~60%).
    Comb at comb_frame(style, pose). Left arm hangs."""
    k = max(0.0, min(1.0, float(k)))
    q = _with(pose, head_pitch=float((pose or {}).get('head_pitch', -4.0)))
    q.setdefault('face', 'blank')
    st, p = _resolve(style, q)
    u = 0.05 + 0.5 * k
    C = cowlick_frame(st, p, u)
    wx, wz = cowlick_width(st, p, u)
    tgt = C[:3, 3] + C[:3, 2] * (wz + 0.14 * p['_s']) + C[:3, 0] * 0.05 * p['_s']
    q = reach(q, 'r', tuple(tgt), style)
    q['hand_r'] = 'fist'
    return q


def self_hammer(pose=None, k=1.0, style='milo_pj', u=0.55):
    """Swings a hammer onto his OWN cowlick: k 0 hammer raised high in front -> 1 the head strikes the spike's front
    at fraction u (accelerating). hammer_frame / hammer_head work (hammer_dir / hammer_strike stored). Face blank."""
    k = max(0.0, min(1.0, float(k)))
    e = k * k
    q = _with(pose, bend=4 * e, leg_l=(8, 4), leg_r=(-6, 4))
    q.setdefault('face', 'blank')
    st, p = _resolve(style, q)
    C = cowlick_frame(st, p, u)
    wx, wz = cowlick_width(st, p, u)
    P = _hr_local(style, q, C[:3, 3] + C[:3, 2] * wz)
    s = p['_s']
    d1 = np.array([0.0, 0.5, -0.95])
    d1 /= np.linalg.norm(d1)
    a1, a0 = math.atan2(d1[2], d1[1]), math.radians(28)
    a = a0 + (a1 - a0) * e
    d = np.array([0.0, math.cos(a), math.sin(a)])
    h1 = P - d1 * HAMMER_L * s + np.array([0.12, 0, 0])
    h0 = np.array([0.3, 5.0, 0.75]) * np.array([1, s, s])
    h = h0 + (h1 - h0) * e
    q.update(hammer_dir=tuple(d), hammer_strike=(0.0, math.sin(a), -math.cos(a)))
    B = _root(p) @ _upper(p)
    q = reach(q, 'r', _pt(B, *h), style)
    q['hand_r'] = 'fist'
    q.update(arm_l=(10, 8), elbow_l=10.0)
    return q


def lift_crouch(pose=None, k=1.0):
    """Car jack with the bangs: k 0 crouched, back bent, head bowed so the spike points forward under a bumper ->
    1 standing dead straight, head level (the spike vertical carries the load at cowlick_tip). Stiff smoothstep;
    hands on the knees -> rigid at the sides. ground=True."""
    k = max(0.0, min(1.0, float(k)))
    e = 1 - _sm(k)
    q = _with(pose, leg_l=(62 * e, 6), leg_r=(62 * e, 6), knee_l=104 * e, knee_r=104 * e, bend=34 * e,
              head_pitch=58 * e, arm_l=(46 * e, 6), arm_r=(46 * e, 6), elbow_l=20 * e, elbow_r=20 * e,
              ankle_l=-8 * e, ankle_r=-8 * e, hand_l='fist', hand_r='fist', ground=True)
    q.setdefault('face', 'blank')
    return q


def pry_lever(pose=None, k=1.0):
    """ATM pry: k 0 head jammed forward (bent, head down, spike horizontal into a seam, braced stance, hands on
    thighs) -> 1 jerked back (leaning back, chin up, the spike levered up; arms flung back). Ease-out jerk."""
    k = max(0.0, min(1.0, float(k)))
    e = 1 - (1 - k) ** 3
    q = _with(pose, leg_l=(26, 5), leg_r=(-18, 5), knee_l=36 - 20 * e, knee_r=14, bend=30 - 44 * e,
              head_pitch=56 - 76 * e, arm_l=(40 - 70 * e, 10 + 6 * e), arm_r=(40 - 70 * e, 10 + 6 * e),
              elbow_l=24 - 14 * e, elbow_r=24 - 14 * e, hand_l='fist', hand_r='fist', ground=True)
    q.setdefault('face', 'blank')
    return q


def march_stairs(pose=None, t=0.0, speed=0.9, rise=0.62, run=1.0, style='milo_biz'):
    """Stiff stair-climb: pos = the foot of the flight (floor at the first riser), yaw = climbing direction.
    One step per 1/(2*speed) s, foot i lands on tread i (y = i*rise, z = i*run + run/2). Head kept PERFECTLY
    level (fridge on the tip), arms swinging straight. Returns the pose with pos set."""
    base = dict(pose or {})
    px, py, pz = base.get('pos', (0.0, 0.0, 0.0))
    yaw = float(base.get('yaw', 0.0) or 0.0)
    sv = 2 * float(speed) * max(0.0, float(t))
    n, f = int(sv), sv - int(sv)
    fw = np.array([math.sin(math.radians(yaw)), 0.0, math.cos(math.radians(yaw))])
    rise_k = _sm(min(1.0, f / 0.7))
    by = n * rise + rise * rise_k - 0.1
    bz = n * run + run * (0.2 + f) + run * 0.5 - 0.5 * run
    q = _with(base, pos=(px + fw[0] * bz, py + by, pz + fw[2] * bz), bend=5.0, head_pitch=-5.0, pitch=0.0,
              ground=False)
    a = math.sin(math.pi * sv)
    q.update(arm_l=(34 * a, 5), arm_r=(-34 * a, 5), elbow_l=4.0, elbow_r=4.0, hand_l='fist', hand_r='fist')
    q.setdefault('face', 'blank')

    def foot(i):
        z = i * run + run * 0.5
        return np.array([px, py + i * rise, pz]) + fw * z
    lead, trail = ('l', 'r') if (n + 1) % 2 == 0 else ('r', 'l')
    sw = _sm(max(0.0, (f - 0.3) / 0.7))
    a0, a1 = foot(n), foot(n + 2)
    tp = a0 + (a1 - a0) * sw + np.array([0, 1.0, 0]) * 0.9 * math.sin(math.pi * sw) * 1.0
    side = np.array([math.cos(math.radians(yaw)), 0.0, -math.sin(math.radians(yaw))])
    sx = {'l': -0.22, 'r': 0.22}
    q = leg_ik(q, lead, tuple(foot(n + 1) + side * sx[lead]), style)
    q = leg_ik(q, trail, tuple(tp + side * sx[trail]), style)
    return q


def march_pos(t, speed=0.9, rise=0.62, run=1.0):
    """(forward, up) body travel of march_stairs at t (for camera/fridge follow)."""
    sv = 2 * float(speed) * max(0.0, float(t))
    n, f = int(sv), sv - int(sv)
    return n * run + run * (0.2 + f), n * rise + rise * _sm(min(1.0, f / 0.7)) - 0.1


def brace_up(pose=None, k=1.0):
    """Standing rigid: chin up a touch, arms locked at the sides, fists, heels together; the spike points straight
    up (touching the ceiling at cowlick_tip). k blends from relaxed."""
    k = max(0.0, min(1.0, float(k)))
    q = _with(pose, head_pitch=-8 * k, bend=-2 * k, arm_l=(0.0, 3.0), arm_r=(0.0, 3.0), elbow_l=0.0, elbow_r=0.0,
              leg_l=(0.0, 1.5), leg_r=(0.0, 1.5), knee_l=0.0, knee_r=0.0, hand_l='fist', hand_r='fist')
    q.setdefault('face', 'blank')
    return q


def yank_down(pose=None, k=1.0, style='milo_biz', tip_y=None):
    """The YANK: k 0 braced standing -> 1 knees bent, hips dropped, fists clenched pulling down hard at the sides,
    hunched. tip_y (world) given: cowlick_stretch is set so the tip stays pinned at that height (bolted)."""
    k = max(0.0, min(1.0, float(k)))
    e = _sm(k)
    q = _with(pose, leg_l=(32 * e, 8), leg_r=(32 * e, 8), knee_l=62 * e, knee_r=62 * e, ankle_l=-28 * e,
              ankle_r=-28 * e, bend=8 * e, head_pitch=-6 + 4 * e, arm_l=(-14 * e, 10), arm_r=(-14 * e, 10),
              elbow_l=26 * e, elbow_r=26 * e, hand_l='fist', hand_r='fist', ground=True)
    q.setdefault('face', 'squint_grit')
    if tip_y is not None:
        st, p = _resolve(style, dict(q, cowlick_stretch=1.0))
        b = cowlick_frame(st, p, 0.0)[:3, 3]
        t = np.array(cowlick_tip(st, p))
        dy = t[1] - b[1]
        if dy > 1e-3:
            q['cowlick_stretch'] = max(0.5, (float(tip_y) - b[1]) / dy)
    return q


def toilet_sit(pose=None, seat_y=1.3, t=0.0, style='neighbor'):
    """On the toilet: knees together, both hands holding the phone up in front of the chest (phone2_frame),
    jittering with t (panic). Default face panic_big."""
    q = sit(pose, seat_y)
    q.update(leg_l=(84, 3), leg_r=(84, 3), knee_l=86, knee_r=86, bend=6.0, head_pitch=6.0)
    q.setdefault('face', 'panic_big')
    j = 0.02 * math.sin(2 * math.pi * 7 * float(t))
    for sd, sx in (('l', -0.1), ('r', 0.1)):
        q = reach(q, sd, _body_pt(style, q, sx, 3.75 + j, 0.95), style)
        q['hand_' + sd] = 'fist'
    return q


def _hr_clip_arm(q, style):
    q = reach(q, 'l', _body_pt(style, q, -0.12, 3.05, 0.5), style)
    q['hand_l'] = 'fist'
    return q


def mallet_tap(pose=None, k=1.0, target=None, style='inspector'):
    """Tiny mallet TAP: k 0 cocked (mallet tilted back above) -> 1 head on world target (the cowlick); small
    wrist-y move. mallet_frame(style, pose). Left arm holds the clipboard at the belly."""
    k = max(0.0, min(1.0, float(k)))
    e = k * k
    q = _hr_clip_arm(dict(pose or {}), style)
    st, p = _resolve(style, q)
    s = p['_s']
    T = _hr_local(style, q, target) if target is not None else np.array([0.15, 5.0, 1.4])
    a1, a0 = math.radians(80), math.radians(15)
    a = a0 + (a1 - a0) * e
    d1 = np.array([0.0, math.cos(a1), math.sin(a1)])
    h1 = T - d1 * MALLET_L * s
    d = np.array([0.0, math.cos(a), math.sin(a)])
    h = h1 + np.array([0.0, 0.18, -0.12]) * s * (1 - e)
    q.update(mallet_dir=tuple(d), mallet_strike=(0.0, -math.sin(a), math.cos(a)))
    q = reach(q, 'r', _body_pt(style, q, *h), style)
    q['hand_r'] = 'fist'
    q.setdefault('face', 'deadpan')
    return q


def slap_sticker(pose=None, k=1.0, target=None, style='inspector'):
    """Open palm SLAP forward: k 0 hand cocked back by the shoulder -> 1 palm flat on world target (Milo's nose).
    Left arm holds the clipboard."""
    k = max(0.0, min(1.0, float(k)))
    e = _sm(k)
    q = _hr_clip_arm(dict(pose or {}), style)
    T = _hr_local(style, q, target) if target is not None else np.array([0.15, 4.5, 1.6])
    h0 = np.array([0.5, 4.3, 0.2])
    q = reach(q, 'r', _body_pt(style, q, *(h0 + (T - h0) * e)), style)
    q['hand_r'] = None
    q['bend'] = 6 * e
    q.setdefault('face', 'deadpan')
    return q


def wave_bill(pose=None, t=0.0, style='landlord'):
    """Holding a $20 bill up at head height in the right hand, little waggles with t (bill_frame)."""
    w = math.sin(2 * math.pi * 3.0 * float(t))
    q = dict(pose or {})
    q = reach(q, 'r', _body_pt(style, q, 0.5 + 0.08 * w, 4.6, 0.75), style)
    q['hand_r'] = 'fist'
    q.update(arm_l=(8, 6), elbow_l=12.0)
    q.setdefault('face', 'smug')
    return q


def drill_up(pose=None, k=1.0, target=None, style='landlord'):
    """Drill held OVERHEAD pointing straight up (two hands): k 0 at the chest -> 1 bit tip on world target (bolt
    spot in the cowlick / beam); default target above the head. drill_frame(style, pose)."""
    k = max(0.0, min(1.0, float(k)))
    e = _sm(k)
    q = _with(pose, head_pitch=-22 * e)
    st, p = _resolve(style, q)
    s = p['_s']
    T = _hr_local(style, q, target) if target is not None else np.array([0.15, 7.0, 0.7])
    h1 = T - np.array([0, DRILL_L * s, 0])
    h0 = np.array([0.2, 3.4, 0.7])
    h = h0 + (h1 - h0) * e
    q.update(drill_dir=(0.0, 1.0, 0.0), drill_strike=(0.0, 0.0, -1.0))
    q = reach(q, 'r', _body_pt(style, q, *h), style)
    q = reach(q, 'l', _body_pt(style, q, *(h + np.array([-0.14, 0.32 * s, -0.12]))), style)
    q['hand_r'] = q['hand_l'] = 'fist'
    q.setdefault('face', 'smug')
    return q


def pocket_slide(pose=None, k=1.0, target=None, style='landlord'):
    """Slides a notice into a chest pocket: right mitt at world target (pocket_world of Milo) + 0.3 up at k 0 ->
    down at the pocket mouth at k 1. notice_frame(style, pose)."""
    k = max(0.0, min(1.0, float(k)))
    q = dict(pose or {})
    st, p = _resolve(style, q)
    T = _hr_local(style, q, target) if target is not None else np.array([-0.1, 3.66, 1.2])
    q = reach(q, 'r', _body_pt(style, q, *(T + np.array([0, 0.36 * (1 - _sm(k)) + 0.06, 0.06]))), style)
    q['hand_r'] = 'fist'
    q.update(arm_l=(6, 6), elbow_l=10.0)
    q.setdefault('face', 'smug')
    return q


def walk_out(pose=None, t=0.0, speed=1.0):
    """Smug strut out: walk legs (amp .8), chin up, arms swinging stiff. Advance pos by walk_out_dist(t, speed)."""
    q = walk(pose, t, speed, 0.8)
    q.update(head_pitch=-8.0, elbow_l=6.0, elbow_r=6.0)
    q.setdefault('face', 'smug')
    return q


def walk_out_dist(t, speed=1.0):
    return 2 * 2 * (HIP_Y - 0.1) * math.sin(math.radians(26 * 0.8)) * float(speed) * float(t)


def mechanic_crouch(pose=None, t=0.0, hub=None, style='mechanic'):
    """Kneeling on the right knee at a wheel, left foot planted, both hands forward at the hub (world hub, default
    ~1.3 high, 1.3 ahead) turning a wrench with t (wrench_frame). ground=True."""
    q = _with(pose, leg_l=(86, 6), leg_r=(-6, 6), knee_l=92, knee_r=96, ankle_r=-50, ankle_l=6, bend=10,
              head_pitch=4.0, ground=True)
    q.setdefault('face', 'neutral')
    st, p = _resolve(style, q)
    T = _hr_local(style, q, hub) if hub is not None else np.array([0.1, 2.45, 1.3])
    r = math.radians(-60 + 45 * math.sin(2 * math.pi * 1.2 * float(t)))
    d = np.array([math.sin(r), math.cos(r), 0.0])
    q.update(wrench_dir=tuple(-d), wrench_strike=(0.0, 0.0, 1.0))
    q = reach(q, 'r', _body_pt(style, q, *(T + d * 0.55 + np.array([0, 0, -0.08]))), style)
    q = reach(q, 'l', _body_pt(style, q, *(T + np.array([-0.45, 0.1, -0.05]))), style)
    q['hand_r'], q['hand_l'] = 'fist', None
    return q
