"""avatar.py - blocky R6-style avatar rig, comic face decals, clothes, boots, backpack, held props.

CONTRACT
    items = avatar_items(style, pose)       # list of engine items (world space)
    hc    = head_center(style, pose)        # world xyz of the head centre
    top   = head_top(style, pose)           # world xyz just above the top of the head (hair included)
    H = hand_matrix(style, pose, 'r'|'l')   # 4x4 rigid (no scale). Origin = fist centre. +Y = back up the arm
                                            #   toward the shoulder. +Z = character forward when the arm hangs
                                            #   (it follows the arm when raised). +X = Y x Z.
    F = foot_matrix(style, pose, 'r'|'l')   # 4x4 rigid. Origin = sole centre (bottom of the leg block, under
                                            #   the ankle). +Y = up the leg toward the hip. +Z = toe direction
                                            #   (character forward when standing). Boots are built on this.
    B = back_matrix(style, pose)            # 4x4 rigid. Origin = centre of the torso's back surface.
                                            #   Axes = the upper body's axes: +Y up the spine, +Z = character
                                            #   forward (INTO the body), +X = the 'r' side. A backpack extends to -Z.
    P = pack_top(style, pose)               # 4x4 rigid. Origin = centre of the backpack's open top (rim level),
                                            #   offset 0.32 toward the 'r' side so Kevin peeks out beside Milo's
                                            #   head. +Y = up out of the pack, +Z = character forward, +X = 'r' side.
                                            #   Follows 'pack_sag'. Valid even when no pack is worn.
    hug_point(style, pose, size=2.2)        # world xyz where a hugged object's centre sits (use with hug_front)
    overhead_point(style, pose, size=2.2)   # world xyz of an object's centre held overhead (hoist_overhead)
    ring_point(style, pose, side)           # world xyz of the rope ring on a worn boot's outer side
    boot_items(kind, m, side='r')           # 'iron' | 'gold' boot built on a foot matrix m (m may include scale)
    backpack_items(m, open_top=True)        # backpack built on a back matrix m (pack extends toward -Z of m)
    face_image(expr, blush, sweat, skin, look, blink, mouth, shades, glasses, moustache) -> 256x256 RGBA

style: dict from cast.STYLES (or a cast key string such as 'milo').
pose: dict, see DEFAULT_POSE. Angles in degrees. Any key may be omitted.
    pos (x,y,z) feet point; yaw/pitch/roll whole body about the feet (engine order: yaw, then pitch about
    local X (+ tips the top forward), then roll); lift (extra world Y); bend (upper body about the hip line,
    + = lean forward); head_yaw (+ turns toward +X... i.e. the 'r' side), head_pitch (+ = look down);
    arm_l/arm_r (fwd, side): fwd 0 hanging, 90 straight forward, 180 straight up, -40 swung back;
    side > 0 swings outward, < 0 inward across the chest. leg_l/leg_r (fwd, side) or a number (fwd).
    face (expression, default = style['face']), blush, sweat (0-3), scale (multiplies style['scale']),
    look (dx, dy) -1..1 pupils (+dx toward the 'r' side = screen-right when facing camera, +dy up),
    blink 0..1, mouth 0..1 (open amount for 'talk', default 0.6),
    prop_r/prop_l: props.py name or {'name', 'rot':(yaw,pitch,roll), 'offset':(x,y,z), 'scale':s, plus any
    extra props.prop kwargs e.g. 't'}. Placed at hand_matrix @ T(offset) @ R(rot); default rot (0,90,0) maps
    the prop's +Y to the hand's +Z (points forward when the arm hangs, UP when the arm points forward).
    boots (None|'iron'|'gold', overrides style), backpack (bool), pack_sag 0..1, shades (bool),
    glow 0..1 (gold lie-glow halo + emit), squash (1 = none, 0.85 = squashed about the feet),
    ground (True: auto-lift so the lowest body point rests on pos y; used by lie_back/belly_flop/sit_ground).
'r' = the +X side of the body (screen-right when the character faces the camera).

SOCIAL-BATTERY ADDITIONS
    pose keys: desat 0..1 (frozen grey plastic look, whole avatar incl. face; held props untouched),
               flush 0..1 (overheated red head, auto-blush >= 0.35),
               pivot (x,y,z) body-frame point that pos/yaw/pitch/roll act about (default None = feet).
    faces: 'off' (power-off grey dots, honours mouth), 'squint', 'hopeful', 'tired_laugh', 'sing', 'pinpoint',
           'soft_smile' (Maya default), 'sly_grin' (Kevin default). Style keys 'lashes' (bool), 'cheeks' (rgb).
    head_peak(style, pose, gap) -> world point straight above the head centre at the highest head/hair point
           (badge anchor that also works for lying / carried / tipped bodies).
    helpers: freeze, frozen_wave, plank, walk, carry_plank, crawl, crouch, sit, tip_over, hide_face, cup_shout,
             point_at, clap, sneak, skid, hold_phone, back_to_wall  (see each docstring, end of file).

FOG HORN (horror) ADDITIONS - all default to "no change"; helpers live in horror.py
    pose keys: head_roll deg (head tilts sideways about the neck, + toward the 'r' shoulder; the pivot rises
                 ROLL_LIFT*|sin| so a 90 deg head rests ON the shoulder with a neck stub; works with head_yaw /
                 head_pitch; head_center/head_top/head_peak return the rolled position),
               neck 0..N (extra neck length: a skin-coloured blocky column, ridged when long, lifts the head),
               jaw 0..1(.5) (unhinged jaw: tall pitch-black void hinged under the eyes, JAW_LEN*jaw long, cheek
                 strips, chin block at the bottom, 5 pale wet finger-prongs inside; pair with face 'void'),
               limb_stretch 1.0.. (arms + legs longer along their length; feet stay on pos; hand/foot matrices
                 follow), barefoot (bool: skin feet, overrides boots), no_arm_l (bool, also a style key: no left
                 arm, empty sleeve folded + pinned to the torso side), fill 0..1 (flat extra light = emit
                 FILL_EMIT*fill on every part so faces read at night), blink_white (bool: blink lids drawn white),
               soak 0..1 (also a style key: SOAKING wet - clothes/hair darker, colder, desaturated, water beads
                 at fingertips/hem/chin/hair; skin stays pale). The old 'wet' key is unchanged (hair flattened +
                 darker, two drops); use wet=True + soak=1 for the full drenched look.
    faces: 'dread', 'gasp', 'panic_furrow', 'flat_serious', 'void', 'uncanny_grin' (never blinks),
           'deadpan_smile', 'cry_open', 'tilt_smile', 'blank_stare', 'relieved_smile'.
    style keys: 'freckles' (bool), 'scarf' {'color', 'stripe'} (torso-fixed: stays put when the neck stretches),
           'no_arm_l', 'soak', 'barefoot'.
    held props: prop spec key 'module' (e.g. 'props_fog') picks the prop module (default 'props').

Body frame (before root pose): feet at y=0, legs 1x2x1 each, torso 2x2x1, arms 1x2x1,
head rounded cylinder r=0.62 h=1.2 centred at y=4.6. Hips at y=2, shoulders at y=4.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m

HEAD_C = 4.6          # head centre height (body frame)
HEAD_R = 0.62
HEAD_H = 1.2
HEAD_ROUND = 0.22
HIP_Y = 2.0
NECK_Y = 4.0
HEAD_TOP_GAP = 0.12   # head_top() sits this far above the highest hair point
FIST_Y = -1.8         # fist centre along the arm (shoulder frame)
ROLL_LIFT = 0.55      # head pivot rise at head_roll 90 (head rests ON the shoulder, a neck stub shows)
SKIN = (250, 222, 190)

DEFAULT_POSE = {
    'pos': (0.0, 0.0, 0.0), 'yaw': 0.0, 'pitch': 0.0, 'roll': 0.0, 'lift': 0.0,
    'bend': 0.0, 'head_yaw': 0.0, 'head_pitch': 0.0,
    'arm_l': (0.0, 0.0), 'arm_r': (0.0, 0.0), 'leg_l': 0.0, 'leg_r': 0.0,
    'face': None, 'blush': False, 'sweat': 0,
    'prop_r': None, 'prop_l': None, 'scale': 1.0, 'wet': False,
    'look': (0.0, 0.0), 'blink': 0.0, 'mouth': None,
    'squash': 1.0, 'glow': 0.0, 'pack_sag': 0.0, 'ground': False,
    'desat': 0.0, 'flush': 0.0, 'pivot': None,
    # Fog Horn (horror) additions - every default = no change
    'head_roll': 0.0, 'neck': 0.0, 'jaw': 0.0, 'limb_stretch': 1.0, 'barefoot': False, 'no_arm_l': False,
    'fill': 0.0, 'blink_white': False, 'soak': 0.0,
}

EXPRESSIONS = ('neutral', 'happy', 'smile_big', 'panic', 'shy_xo', 'zen', 'deadpan', 'evil_grin',
               'shocked', 'nervous_smile', 'horrified', 'stunned', 'relieved', 'raised_brow',
               'talk', 'smug', 'stern', 'bored', 'dizzy', 'determined', 'laugh', 'scream', 'strain',
               'yell', 'eyes_shut', 'wave_smile',
               'off', 'squint', 'hopeful', 'tired_laugh', 'sing', 'pinpoint', 'soft_smile', 'sly_grin',
               # Fog Horn (horror)
               'dread', 'gasp', 'panic_furrow', 'flat_serious', 'void', 'uncanny_grin', 'deadpan_smile',
               'cry_open', 'tilt_smile', 'blank_stare', 'relieved_smile')

# expression -> (eye kind, mouth kind, brow kind)
_EXPR = {
    'neutral': ('oval', 'flat_small', 'soft'),
    'happy': ('arc_up', 'd', 'soft_up'),
    'smile_big': ('happy_open', 'd_big', 'up'),
    'panic': ('wide_white', 'wobble', 'worried'),
    'shy_xo': ('xo', 'squiggle', 'worried'),
    'zen': ('arc_down', 'zen', 'soft'),
    'deadpan': ('deadpan', 'flat', 'flat'),
    'evil_grin': ('evil', 'grin', 'angry'),
    'shocked': ('pinpoint', 'o', 'up'),
    'nervous_smile': ('wide_dot', 'stiff', 'worried'),
    'horrified': ('pinpoint', 'wavy', 'worried'),
    'stunned': ('blank', 'flat_small', 'up'),
    'relieved': ('arc_down', 'small_smile', 'worried_soft'),
    'raised_brow': ('oval', 'flat', 'one_up'),
    'talk': ('oval', 'talk', 'soft'),
    'smug': ('smug', 'smirk', 'smug'),
    'stern': ('narrow', 'thin_frown', 'stern'),
    'bored': ('bored', 'tiny_flat', 'flat'),
    'dizzy': ('spiral', 'wobble_open', 'worried'),
    'determined': ('determined', 'firm', 'angry'),
    'laugh': ('laugh', 'laugh', 'up'),
    'scream': ('scream', 'scream', 'up_high'),
    'strain': ('squeeze', 'clench', 'angry'),
    'yell': ('yell', 'yell', 'up_high'),
    'eyes_shut': ('squeeze', 'small', 'scrunch'),
    'wave_smile': ('happy_open', 'wave_smile', 'up'),
    # social-battery film
    'off': ('off', 'off', None),                 # frozen at 0 %: grey power-off dots, honours 'mouth'
    'squint': ('squint', 'flat_small', 'stern'),  # narrowed spy eyes
    'hopeful': ('sparkle', 'hope', 'worried_soft'),
    'tired_laugh': ('crinkle', 'soft_open', 'worried_soft'),
    'sing': ('laugh', 'sing', 'up'),
    'pinpoint': ('pin', 'tiny_o', 'up_high'),     # tiny pupils, shock
    'soft_smile': ('oval', 'small_smile', 'soft_up'),
    'sly_grin': ('smug', 'grin', 'smug'),
    # Fog Horn (horror)
    'dread': ('wide_dot', 'dread_wave', 'worried'),      # wide eyes, squiggly wavy mouth
    'gasp': ('wide_white', 'gasp_o', 'up'),              # small round o
    'panic_furrow': ('wide_dot', 'grimace', 'furrow'),   # furrowed panic, teeth showing
    'flat_serious': ('level', 'flat', 'stern'),          # dead serious flat line, brows down
    'void': ('hole', 'hole', None),                      # hollow black eye sockets + black mouth hole
    'uncanny_grin': ('wide_pin', 'uncanny', None),       # unblinking wide dead grin, pinpoint pupils
    'deadpan_smile': ('doll', 'thin_wide', None),        # Caleb: flat black doll eyes, too-wide thin smile
    'cry_open': ('squeeze', 'cry', 'worried'),           # crying, open mouth, tear streaks
    'tilt_smile': ('calm', 'small_smile', 'soft_up'),    # mimic gentle half-lidded smile
    'blank_stare': ('dead', 'tiny_flat', None),          # Baker twins: blank, no shine
    'relieved_smile': ('arc_down', 'soft_open', 'worried_soft'),
}
_NO_BLINK = ('uncanny_grin',)                 # never blinks
_DEAD_RINGS = ('uncanny_grin', 'deadpan_smile', 'blank_stare', 'void')   # faint shadow arcs under the eyes
LID_WHITE = (236, 238, 242)                   # pose blink_white: mimic eyelids are white
FRECKLE = (178, 108, 74, 235)
# back-compat tables (old code read these)
_EYES = {k: v[0] for k, v in _EXPR.items()}
_MOUTH = {k: v[1] for k, v in _EXPR.items()}


# ----------------------------------------------------------------- small maths
def _pair(v):
    if isinstance(v, (tuple, list)):
        return float(v[0]), float(v[1])
    return float(v), 0.0


def _style(style):
    if isinstance(style, str):
        from cast import STYLES
        return STYLES[style]
    return style or {}


def _rigid(M):
    """Remove scale/shear from a 4x4 (keeps origin; Gram-Schmidt Y, then Z, X = Y x Z)."""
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


def _seg_m(a, b):
    """Matrix whose local +Y runs from a to b (centre at the midpoint) and the length."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = float(np.linalg.norm(d))
    y = d / (L + 1e-12)
    ref = np.array([0, 0, 1.0]) if abs(y[2]) < 0.9 else np.array([1.0, 0, 0])
    x = np.cross(y, ref)
    x /= np.linalg.norm(x)
    z = np.cross(x, y)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, (a + b) / 2
    return M, L


# ----------------------------------------------------------------- pose resolution
def _resolve(style, pose):
    """-> (st, p) with every pose key filled and style-dependent overrides resolved."""
    st = _style(style)
    p = dict(DEFAULT_POSE)
    p.update(pose or {})
    for k in ('arm_l', 'arm_r', 'leg_l', 'leg_r'):
        p[k] = _pair(p[k])
    for k in ('boots', 'backpack', 'shades'):
        if k not in (pose or {}):
            p[k] = st.get(k)
    p['boots'] = p['boots'] or None
    p['backpack'] = bool(p['backpack'])
    p['shades'] = bool(p['shades'])
    if not p.get('face'):
        p['face'] = st.get('face', 'neutral')
    for k in ('no_arm_l', 'soak', 'barefoot'):
        if k not in (pose or {}) and st.get(k) is not None:
            p[k] = st.get(k)
    p['_s'] = float(st.get('scale', 1.0)) * float(p['scale'])
    p['_hs'] = float(st.get('head_scale', 1.0))
    p['_shift'] = 0.0
    if p.get('ground'):
        p['_shift'] = _ground_shift(st, p)
    return st, p


def _root(p):
    px, py, pz = p['pos']
    s = p.get('_s', float(p['scale']))
    q = float(p.get('squash', 1.0) or 1.0)
    w = 1.0 / math.sqrt(max(q, 0.2))
    ls = float(p.get('limb_stretch', 1.0) or 1.0)
    if ls != 1.0:              # stretched legs: raise the body so the soles stay on pos
        py = py + 2.0 * (ls - 1.0) * s
    M = (mat_trs((px, py + p['lift'] + p.get('_shift', 0.0), pz), (p['yaw'], p['pitch'], p['roll']), (s, s, s))
         @ scale_m(w, q, w))
    pv = p.get('pivot')
    if pv is not None:          # pos/yaw/pitch/roll act about this body-frame point instead of the feet
        M = M @ trans(-float(pv[0]), -float(pv[1]), -float(pv[2]))
    return M


def _upper(p):
    return trans(0, HIP_Y, 0) @ rot_x(p['bend']) @ trans(0, -HIP_Y, 0)


def _neck_rise(p):
    """Extra height of the head pivot above the shoulders: 'neck' + the lift a rolled head needs to rest on
    the shoulder instead of sinking into it (0 for the default pose)."""
    nk = max(0.0, float(p.get('neck', 0.0) or 0.0))
    rl = float(p.get('head_roll', 0.0) or 0.0)
    if rl:
        nk += ROLL_LIFT * abs(math.sin(math.radians(rl))) * p.get('_hs', 1.0)
    return nk


def _head_local(p):
    """Head transform in upper-body space (head centre included; head_scale about the neck).
    Fog Horn: 'neck' raises the head pivot, 'head_roll' tilts the head sideways about it (+ toward 'r')."""
    hs = p.get('_hs', 1.0)
    rl = float(p.get('head_roll', 0.0) or 0.0)
    rise = _neck_rise(p)
    if not rl and not rise:
        return (trans(0, NECK_Y, 0) @ rot_y(p['head_yaw']) @ rot_x(p['head_pitch']) @ scale_m(hs)
                @ trans(0, HEAD_C - NECK_Y, 0))
    return (trans(0, NECK_Y + rise, 0) @ rot_y(p['head_yaw']) @ rot_x(p['head_pitch']) @ rot_z(-rl)
            @ scale_m(hs) @ trans(0, HEAD_C - NECK_Y, 0))


def _leg_m(p, side):
    sign = -1.0 if side == 'l' else 1.0
    fwd, sd = p['leg_' + side]
    return _root(p) @ trans(0.5 * sign, HIP_Y, 0) @ rot_x(-fwd) @ rot_z(sign * sd)


def _ls(p):
    return float(p.get('limb_stretch', 1.0) or 1.0)


def _limb_len(p):
    """Arm / leg block length (2 unless 'limb_stretch')."""
    ls = _ls(p)
    return 2.0 if ls == 1.0 else 2.0 * ls


def _fist_y(p):
    ls = _ls(p)
    return FIST_Y if ls == 1.0 else FIST_Y - 2.0 * (ls - 1.0)


def _arm_base(p, side):
    """Shoulder frame (arm hangs along -Y from here)."""
    sign = -1.0 if side == 'l' else 1.0
    fwd, sd = p['arm_' + side]
    return _root(p) @ _upper(p) @ trans(1.5 * sign, NECK_Y, 0) @ rot_x(-fwd) @ rot_z(sign * sd)


def _box_corners(M, size, c=(0, 0, 0)):
    sx, sy, sz = size
    out = []
    for x in (-sx / 2, sx / 2):
        for y in (-sy / 2, sy / 2):
            for z in (-sz / 2, sz / 2):
                out.append(M @ np.array([c[0] + x, c[1] + y, c[2] + z, 1.0]))
    return out


def _ground_shift(st, p):
    """World-Y shift that puts the lowest point of the built geometry (body, clothes, boots, pack,
    held props; not face/glow quads) on pos y."""
    q = dict(p)
    q['_shift'] = 0.0
    q['ground'] = False
    q['glow'] = 0.0
    lo = 1e9
    for it in _build(st, q):
        k = it['kind']
        M = np.asarray(it['m'], float)
        if k == 'box':
            pts = _box_corners(M, it['size'])
        elif k == 'sphere':
            pts = _box_corners(M, (2 * it['radius'],) * 3)
        elif k in ('rcyl', 'cyl'):
            pts = _box_corners(M, (2 * it['radius'], it['height'], 2 * it['radius']))
        else:
            continue
        lo = min(lo, min(v[1] for v in pts))
    return float(p['pos'][1]) - float(lo) + 0.02


# ----------------------------------------------------------------- hair
def _B(size, pos, rot=(0, 0, 0), c=None):
    return {'k': 'box', 's': size, 'p': pos, 'r': rot, 'c': c}


def _S(radius, pos, c=None):
    return {'k': 'sphere', 'r': radius, 'p': pos, 'c': c}


def _hair_blocks(style, wet):
    hair = style.get('hair', {})
    blocks = hair.get('blocks', [])
    out = []
    for b in blocks:
        b = dict(b)
        if wet and b.get('k', 'box') == 'box':
            sx, sy, sz = b['s']
            b['s'] = (sx, sy * 0.85, sz)
            px, py, pz = b['p']
            b['p'] = (px, py - 0.05, pz)
        out.append(b)
    return out


def _hair_top_local(style, wet):
    top = HEAD_H * 0.5
    for b in _hair_blocks(style, wet):
        if b.get('k', 'box') == 'sphere':
            top = max(top, b['p'][1] + b['r'])
            continue
        M = trans(*b['p']) @ mat_trs((0, 0, 0), b.get('r', (0, 0, 0)))
        for v in _box_corners(M, b['s']):
            top = max(top, v[1])
    return top


# ----------------------------------------------------------------- fonts / drawing helpers
_FONT_CACHE = {}


def _font(size, bold=True):
    key = (size, bold)
    if key not in _FONT_CACHE:
        f = None
        for name in (['DejaVuSans-Bold.ttf'] if bold else []) + ['DejaVuSans.ttf']:
            try:
                f = ImageFont.truetype(name, size)
                break
            except OSError:
                continue
        _FONT_CACHE[key] = f or ImageFont.load_default(size)
    return _FONT_CACHE[key]


K = 4          # supersample factor for face drawing
INK = (30, 18, 32, 255)
WHITE = (255, 255, 255, 255)
PINK = (255, 104, 128, 255)
MOUTH_IN = (120, 26, 44, 255)
OUT_W = 6      # outline width (256 space)


def _bx(cx, cy, rx, ry):
    return ((cx - rx) * K, (cy - ry) * K, (cx + rx) * K, (cy + ry) * K)


def _pts(points):
    return [(x * K, y * K) for x, y in points]


def _layer():
    return Image.new('RGBA', (256 * K, 256 * K), (0, 0, 0, 0))


def _thick(d, pts, w, col=INK):
    """Polyline with round caps and joints."""
    P = _pts(pts)
    d.line(P, fill=col, width=int(w * K), joint='curve')
    r = w * K / 2
    for (x, y) in (P[0], P[-1]):
        d.ellipse((x - r, y - r, x + r, y + r), fill=col)


def _ell_pts(cx, cy, rx, ry, n=48, wob=0.0, wf=5, ph=0.0, a0=0.0, a1=2 * math.pi):
    out = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        r = 1 + wob * math.sin(wf * a + ph)
        out.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    return out


def _masked(canvas, mask_poly, paint):
    """paint(draw) onto a layer, keep only the inside of mask_poly (256-space points), composite."""
    L = _layer()
    paint(ImageDraw.Draw(L))
    M = Image.new('L', L.size, 0)
    ImageDraw.Draw(M).polygon(_pts(mask_poly), fill=255)
    a = L.getchannel('A')
    L.putalpha(Image.fromarray(np.minimum(np.asarray(a), np.asarray(M)).astype(np.uint8)))
    canvas.alpha_composite(L)


# ----------------------------------------------------------------- eyes
EYE_X = (84, 172)
EYE_Y = 104
MOUTH_Y = 182

# sclera eyes: rx, ry, pupil rx, pupil ry, top lid frac, lid tilt (deg, + = inner end lower), bottom lid frac
_SCLERA = {
    'oval': (24, 30, 16, 21, 0.0, 0, 0.0),
    'happy_open': (24, 29, 16, 20, 0.0, 0, 0.30),
    'wide_white': (29, 35, 8, 9, 0.0, 0, 0.0),
    'wide_dot': (28, 34, 11, 12, 0.0, 0, 0.0),
    'pinpoint': (30, 36, 4.5, 4.5, 0.0, 0, 0.0),
    'blank': (28, 34, 0, 0, 0.0, 0, 0.0),
    'scream': (33, 40, 4.5, 5, 0.0, 0, 0.0),
    'yell': (27, 33, 12, 14, 0.0, 0, 0.0),
    'deadpan': (25, 29, 15, 18, 0.50, 0, 0.0),
    'smug': (25, 29, 15, 18, 0.52, -10, 0.12),
    'bored': (25, 29, 15, 18, 0.56, 0, 0.0),
    'narrow': (26, 27, 14, 16, 0.42, 14, 0.24),
    'determined': (24, 29, 15, 19, 0.30, 18, 0.0),
    'squint': (27, 27, 12, 15, 0.50, 12, 0.36),
    'sparkle': (27, 33, 19, 23, 0.0, 0, 0.0),
    'pin': (31, 37, 3.2, 3.2, 0.0, 0, 0.0),
    # Fog Horn
    'level': (25, 29, 14, 17, 0.36, 0, 0.14),      # flat_serious: level heavy lids
    'calm': (24, 28, 14, 17, 0.40, -6, 0.0),       # tilt_smile: half-lidded gentle
    'dead': (27, 32, 10, 11, 0.0, 0, 0.0),         # blank_stare: no shine
    'wide_pin': (27, 35, 3.8, 3.8, 0.0, 0, 0.0),   # uncanny_grin: huge white, tiny dead pupils
}
_NO_SHINE = ('dead', 'wide_pin')
_PUPIL_DROP = {'bored': 4, 'deadpan': 3}
OFF_DOT = (120, 124, 134, 255)     # 'off' eyes: flat grey power-off dots
OFF_RIM = (84, 88, 98, 255)


def _sclera_eye(canvas, kind, cx, cy, side, look, blink, skin):
    rx, ry, prx, pry, lid, tilt, blid = _SCLERA[kind]
    lx, ly = look
    L = _layer()
    d = ImageDraw.Draw(L)
    d.ellipse(_bx(cx, cy, rx + OUT_W * 0.5, ry + OUT_W * 0.5), fill=INK)
    d.ellipse(_bx(cx, cy, rx - OUT_W * 0.5, ry - OUT_W * 0.5), fill=WHITE)
    if prx > 0:
        mx = max(0.0, rx - OUT_W * 0.5 - prx - 1)
        my = max(0.0, ry - OUT_W * 0.5 - pry - 1)
        px = cx + lx * mx
        py = cy - ly * my + _PUPIL_DROP.get(kind, 0)
        d.ellipse(_bx(px, py, prx, pry), fill=INK)
        if kind in _NO_SHINE:
            pass
        elif kind == 'sparkle':      # big glossy pupil, two round highlights and a 4-point star glint
            d.ellipse(_bx(px - prx * 0.36, py - pry * 0.42, prx * 0.40, prx * 0.40), fill=WHITE)
            d.ellipse(_bx(px + prx * 0.42, py + pry * 0.38, prx * 0.20, prx * 0.20), fill=WHITE)
            sx, sy, r = px + prx * 0.42, py - pry * 0.40, prx * 0.42
            d.polygon(_pts([(sx, sy - r), (sx + r * 0.22, sy - r * 0.22), (sx + r, sy), (sx + r * 0.22, sy + r * 0.22),
                            (sx, sy + r), (sx - r * 0.22, sy + r * 0.22), (sx - r, sy), (sx - r * 0.22, sy - r * 0.22)]),
                      fill=WHITE)
        elif prx >= 8:
            d.ellipse(_bx(px - prx * 0.38, py - pry * 0.42, prx * 0.36, prx * 0.36), fill=WHITE)
            d.ellipse(_bx(px + prx * 0.40, py + pry * 0.40, prx * 0.16, prx * 0.16), fill=WHITE)
        else:
            d.ellipse(_bx(px - 1.5, py - 1.5, 1.4, 1.4), fill=WHITE)
    canvas.alpha_composite(L)
    # lids
    top = max(lid, blink)
    inner = 1.0 if side == 'l' else -1.0
    slope = math.tan(math.radians(tilt)) * inner if blink < lid + 0.01 else 0.0
    R = rx + OUT_W * 0.5 + 3
    Ry = ry + OUT_W * 0.5 + 3
    mask = _ell_pts(cx, cy, R, Ry, 40)
    if top > 0.02:
        y0 = cy - Ry + 2 * Ry * min(top, 1.0)
        if top >= 0.97:
            y0 = cy + 2

        def lidf(x):
            return y0 + slope * (x - cx)
        poly = [(cx - R - 4, cy - Ry - 20), (cx + R + 4, cy - Ry - 20),
                (cx + R + 4, lidf(cx + R + 4)), (cx - R - 4, lidf(cx - R - 4))]
        sk = tuple(skin) + (255,)

        def paint(dd):
            dd.polygon(_pts(poly), fill=sk)
            dd.line(_pts([(cx - R - 4, lidf(cx - R - 4)), (cx + R + 4, lidf(cx + R + 4))]), fill=INK,
                    width=int(OUT_W * 1.5 * K))
        _masked(canvas, mask, paint)
        if top >= 0.97:   # closed: a soft downward arc reads better than a straight line
            d2 = ImageDraw.Draw(canvas)
            d2.arc(_bx(cx, cy - 6, rx, 12), 20, 160, fill=INK, width=int(OUT_W * 1.4 * K))
    if blid > 0.02:
        yb = cy + Ry - 2 * Ry * blid

        def paint2(dd):
            dd.ellipse(_bx(cx, yb + Ry * 1.6, R * 1.5, Ry * 1.6), fill=tuple(skin) + (255,))
            dd.arc(_bx(cx, yb + Ry * 1.6, R * 1.5, Ry * 1.6), 200, 340, fill=INK, width=int(OUT_W * 1.2 * K))
        _masked(canvas, mask, paint2)


def _eye(canvas, kind, cx, cy, side, look=(0, 0), blink=0.0, skin=SKIN):
    if kind in _SCLERA:
        _sclera_eye(canvas, kind, cx, cy, side, look, blink, skin)
        return
    d = ImageDraw.Draw(canvas)
    s = 1 if side == 'l' else -1
    if kind == 'arc_up':
        d.arc(_bx(cx, cy + 8, 22, 22), 200, 340, fill=INK, width=11 * K)
    elif kind == 'laugh':
        d.arc(_bx(cx, cy + 10, 25, 25), 195, 345, fill=INK, width=13 * K)
    elif kind == 'arc_down':
        d.arc(_bx(cx, cy - 6, 22, 18), 20, 160, fill=INK, width=10 * K)
    elif kind == 'evil':
        d.polygon(_pts([(cx - 26 * s, cy - 2), (cx + 24 * s, cy - 14), (cx + 24 * s, cy + 6),
                        (cx - 26 * s, cy + 10)]), fill=INK)
        d.ellipse(_bx(cx + 6 * s, cy - 1, 4, 4), fill=WHITE)
    elif kind == 'xo':
        _thick(d, [(cx - 15 * s, cy - 18), (cx + 13 * s, cy), (cx - 15 * s, cy + 18)], 11)
    elif kind == 'squeeze':
        _thick(d, [(cx - 18 * s, cy - 16), (cx + 14 * s, cy + 1), (cx - 18 * s, cy + 16)], 11)
        _thick(d, [(cx + 22 * s, cy - 22), (cx + 30 * s, cy - 28)], 5)
        _thick(d, [(cx + 22 * s, cy + 20), (cx + 30 * s, cy + 26)], 5)
    elif kind == 'spiral':
        pts = []
        for i in range(90):
            a = i * 0.26 * (1 if side == 'l' else -1)
            r = 2 + i * 0.30
            pts.append((cx + r * math.cos(a), cy + r * 1.1 * math.sin(a)))
        _thick(d, pts, 6)
    elif kind == 'soft':
        d.ellipse(_bx(cx, cy, 16, 18), fill=INK)
        d.ellipse(_bx(cx - 5, cy - 7, 5, 5), fill=WHITE)
    elif kind == 'off':          # power-off dot: flat grey disc, no pupil, no highlight
        d.ellipse(_bx(cx, cy + 2, 19, 19), fill=OFF_RIM)
        d.ellipse(_bx(cx, cy + 2, 14.5, 14.5), fill=OFF_DOT)
    elif kind == 'hole':         # void: recessed black socket
        d.ellipse(_bx(cx, cy + 2, 27, 35), fill=tuple(int(v * 0.55) for v in skin[:3]) + (255,))
        d.ellipse(_bx(cx, cy + 4, 21, 29), fill=(6, 5, 8, 255))
    elif kind == 'doll':         # deadpan_smile: flat black doll eye, heavy level lid, no shine
        d.ellipse(_bx(cx, cy + 3, 20, 23), fill=(10, 8, 12, 255))
        _masked(canvas, _ell_pts(cx, cy + 3, 21, 24, 40), lambda dd: dd.rectangle(_bx(cx, cy - 22, 30, 16),
                                                                                     fill=tuple(skin[:3]) + (255,)))
        d = ImageDraw.Draw(canvas)
        _thick(d, [(cx - 23, cy - 5), (cx + 23, cy - 5)], 7)
    elif kind == 'crinkle':      # tired happy: soft closed arc + two crow's-feet ticks at the outer corner
        d.arc(_bx(cx, cy + 12, 22, 18), 200, 340, fill=INK, width=10 * K)
        o = -s
        _thick(d, [(cx + o * 25, cy + 4), (cx + o * 33, cy + 1)], 5)
        _thick(d, [(cx + o * 24, cy + 12), (cx + o * 32, cy + 15)], 5)
    else:
        raise ValueError(kind)


# ----------------------------------------------------------------- brows
def _brow(d, kind, cx, cy, side, top):
    """top = y of the eye's top edge. side 'l' = left of the image (inner = +x)."""
    if kind is None:
        return
    s = 1 if side == 'l' else -1      # +s points toward the face centre
    y = top - 13
    w = 9
    if kind == 'soft':
        pts = [(cx - 18 * s, y + 3), (cx, y - 2), (cx + 18 * s, y + 2)]
    elif kind == 'soft_up':
        pts = [(cx - 18 * s, y), (cx, y - 6), (cx + 18 * s, y - 2)]
    elif kind == 'up':
        pts = [(cx - 19 * s, y - 4), (cx, y - 12), (cx + 19 * s, y - 6)]
    elif kind == 'up_high':
        pts = [(cx - 20 * s, y - 2), (cx - 2 * s, y - 13), (cx + 18 * s, y - 7)]
        w = 10
    elif kind == 'worried':
        pts = [(cx - 20 * s, y + 6), (cx + 4 * s, y - 2), (cx + 19 * s, y - 12)]
    elif kind == 'worried_soft':
        pts = [(cx - 18 * s, y + 3), (cx + 18 * s, y - 6)]
    elif kind == 'angry':
        pts = [(cx - 20 * s, y - 8), (cx + 18 * s, y + 9)]
        w = 11
    elif kind == 'scrunch':
        pts = [(cx - 20 * s, y + 2), (cx + 18 * s, y + 12)]
        w = 10
    elif kind == 'flat':
        pts = [(cx - 19 * s, y + 3), (cx + 19 * s, y + 3)]
    elif kind == 'stern':
        pts = [(cx - 22 * s, y + 4), (cx + 20 * s, y + 11)]
        w = 12
    elif kind == 'smug':
        if side == 'l':
            pts = [(cx - 19, y + 4), (cx + 19, y + 6)]
        else:
            pts = [(cx + 19, y - 4), (cx, y - 14), (cx - 18, y - 9)]
    elif kind == 'furrow':       # panic_furrow: steep worried brows pinched together
        pts = [(cx - 21 * s, y + 4), (cx + 2 * s, y - 2), (cx + 20 * s, y - 15)]
        w = 11
    elif kind == 'one_up':
        if side == 'l':
            pts = [(cx - 19, y + 4), (cx + 19, y + 4)]
        else:
            pts = [(cx + 20, y - 6), (cx, y - 20), (cx - 18, y - 12)]
    else:
        raise ValueError(kind)
    _thick(d, pts, w)


def _lashes(canvas, kind, cx, cy, side, blink=0.0):
    """Two short lash flicks at the outer upper corner of an eye (outer = away from the face centre)."""
    d = ImageDraw.Draw(canvas)
    o = -1 if side == 'l' else 1          # outer direction in image x
    if kind in _SCLERA:
        rx, ry, _a, _b, lid, _t, _bl = _SCLERA[kind]
        top = max(lid, blink)
        if top >= 0.97:
            ex, ey = cx + o * rx * 0.95, cy + 2
        else:
            ang = math.radians(-35 - 40 * top)
            ex, ey = cx + o * (rx + 1) * math.cos(ang), cy + (ry + 1) * math.sin(ang) + 2 * ry * top * 0.5
    elif kind == 'off':
        ex, ey = cx + o * 15, cy - 8
    else:
        ex, ey = cx + o * 22, cy - 2
    _thick(d, [(ex, ey), (ex + o * 11, ey - 9)], 6)
    _thick(d, [(ex - o * 4, ey - 6), (ex + o * 4, ey - 17)], 5)


def _eye_top(kind):
    if kind in _SCLERA:
        rx, ry, _a, _b, lid, _t, _bl = _SCLERA[kind]
        return EYE_Y - ry + 2 * ry * lid * 0.5
    return EYE_Y - 24


# ----------------------------------------------------------------- mouths
def _open_mouth(canvas, poly, teeth_top=0.0, teeth_bot=0.0, tongue=None, inner=MOUTH_IN, tooth_lines=0):
    ys = [p[1] for p in poly]
    xs = [p[0] for p in poly]
    y0, y1 = min(ys), max(ys)
    x0, x1 = min(xs), max(xs)

    def paint(d):
        d.rectangle(_bx((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 + 4, (y1 - y0) / 2 + 4), fill=inner)
        if tongue:
            tx, ty, trx, tr_y = tongue
            d.ellipse(_bx(tx, ty, trx, tr_y), fill=PINK)
            d.line(_pts([(tx, ty - tr_y * 0.5), (tx, ty + tr_y * 0.2)]), fill=(200, 60, 90, 255), width=3 * K)
        if teeth_top > 0:
            d.rectangle(_bx((x0 + x1) / 2, y0, (x1 - x0) / 2 + 4, (y1 - y0) * teeth_top), fill=WHITE)
        if teeth_bot > 0:
            d.rectangle(_bx((x0 + x1) / 2, y1, (x1 - x0) / 2 + 4, (y1 - y0) * teeth_bot), fill=WHITE)
        if tooth_lines:
            for i in range(1, tooth_lines):
                x = x0 + (x1 - x0) * i / tooth_lines
                d.line(_pts([(x, y0 - 2), (x, y1 + 2)]), fill=(150, 150, 165, 255), width=3 * K)
            d.line(_pts([(x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)]), fill=(150, 150, 165, 255), width=3 * K)
    _masked(canvas, poly, paint)
    d = ImageDraw.Draw(canvas)
    d.line(_pts(poly + [poly[0]]), fill=INK, width=OUT_W * K, joint='curve')


def _mouth(canvas, kind, amount=0.6):
    d = ImageDraw.Draw(canvas)
    cx, cy = 128, MOUTH_Y
    if kind == 'flat_small':
        _thick(d, [(110, cy), (146, cy)], 8)
    elif kind == 'flat':
        _thick(d, [(100, cy), (156, cy)], 8)
    elif kind == 'tiny_flat':
        _thick(d, [(116, cy + 2), (138, cy + 2)], 7)
    elif kind == 'small':
        _thick(d, [(112, cy + 2), (120, cy - 2), (128, cy + 2), (136, cy - 2), (144, cy + 2)], 7)
    elif kind == 'small_smile':
        d.arc(_bx(cx, cy - 8, 20, 12), 20, 160, fill=INK, width=8 * K)
    elif kind == 'zen':
        d.arc(_bx(cx, cy - 10, 24, 12), 25, 155, fill=INK, width=8 * K)
    elif kind == 'squiggle':
        pts = [(98 + i * 2.0, cy + 5 * math.sin(i * 0.9)) for i in range(31)]
        _thick(d, pts, 7)
    elif kind == 'smirk':
        _thick(d, [(104, cy + 4), (126, cy + 4), (146, cy - 2), (160, cy - 12)], 8)
        _thick(d, [(158, cy - 18), (163, cy - 8)], 5)
    elif kind == 'thin_frown':
        d.arc(_bx(cx, cy + 14, 28, 14), 205, 335, fill=INK, width=8 * K)
    elif kind == 'firm':
        _thick(d, [(102, cy + 6), (112, cy), (144, cy), (154, cy + 6)], 9)
    elif kind == 'stiff':      # nervous grimace-smile with gritted teeth
        poly = [(88, cy - 10)] + [(88 + i * 8, cy - 6 + 4 * math.sin(math.pi * i / 10)) for i in range(1, 10)] + \
               [(168, cy - 10), (164, cy + 6)] + [(164 - i * 8, cy + 12 + 2 * math.sin(math.pi * i / 9)) for i in range(1, 9)] + \
               [(92, cy + 6)]
        _open_mouth(canvas, poly, teeth_top=1.0, inner=WHITE, tooth_lines=6)
    elif kind == 'clench':
        poly = [(84, cy - 6), (172, cy - 6), (168, cy + 18), (88, cy + 18)]
        _open_mouth(canvas, poly, teeth_top=1.0, inner=WHITE, tooth_lines=7)
    elif kind == 'd':
        poly = [(96, cy - 10), (128, cy - 8), (160, cy - 10)] + [(cx + 32 * math.cos(a), cy - 10 + 30 * math.sin(a))
                                                                 for a in np.linspace(0.05, math.pi - 0.05, 20)]
        _open_mouth(canvas, poly, tongue=(cx, cy + 14, 18, 10))
    elif kind == 'wave_smile':
        poly = [(92, cy - 12), (128, cy - 9), (164, cy - 12)] + [(cx + 36 * math.cos(a), cy - 12 + 32 * math.sin(a))
                                                                 for a in np.linspace(0.05, math.pi - 0.05, 20)]
        _open_mouth(canvas, poly, teeth_top=0.18, tongue=(cx, cy + 14, 20, 10))
    elif kind == 'd_big':
        poly = [(84, cy - 16), (128, cy - 12), (172, cy - 16)] + [(cx + 44 * math.cos(a), cy - 16 + 40 * math.sin(a))
                                                                  for a in np.linspace(0.05, math.pi - 0.05, 24)]
        _open_mouth(canvas, poly, teeth_top=0.22, tongue=(cx, cy + 16, 24, 12))
    elif kind == 'laugh':
        poly = [(78, cy - 20), (128, cy - 14), (178, cy - 20)] + [(cx + 50 * math.cos(a), cy - 20 + 50 * math.sin(a))
                                                                  for a in np.linspace(0.05, math.pi - 0.05, 26)]
        _open_mouth(canvas, poly, teeth_top=0.18, tongue=(cx, cy + 20, 28, 15))
    elif kind == 'grin':
        poly = [(76, cy - 16), (128, cy - 6), (180, cy - 16)] + [(cx + 52 * math.cos(a), cy - 14 + 30 * math.sin(a))
                                                                 for a in np.linspace(0.05, math.pi - 0.05, 22)]
        _open_mouth(canvas, poly, teeth_top=1.0, inner=WHITE, tooth_lines=8)
    elif kind == 'o':
        _open_mouth(canvas, _ell_pts(cx, cy + 4, 15, 20, 32)[:-1])
    elif kind == 'talk':
        a = max(0.0, min(1.0, amount))
        rx, ry = 22 + 8 * a, 5 + 21 * a
        _open_mouth(canvas, _ell_pts(cx, cy + 2, rx, ry, 32)[:-1], teeth_top=0.2 if a > 0.45 else 0.0,
                    tongue=(cx, cy + 2 + ry * 0.75, rx * 0.6, ry * 0.45) if a > 0.25 else None)
    elif kind == 'scream':
        poly = _ell_pts(cx, cy + 10, 36, 44, 36, wob=0.03, wf=7)[:-1]
        _open_mouth(canvas, poly, teeth_top=0.14, tongue=(cx, cy + 40, 24, 14))
    elif kind == 'yell':
        poly = [(78, cy - 18), (128, cy - 22), (178, cy - 18), (164, cy + 30), (128, cy + 36), (92, cy + 30)]
        _open_mouth(canvas, poly, teeth_top=0.16, tongue=(cx, cy + 22, 24, 13))
    elif kind == 'wobble':
        _open_mouth(canvas, _ell_pts(cx, cy + 4, 26, 30, 40, wob=0.09, wf=6, ph=0.7)[:-1], tongue=(cx, cy + 22, 14, 8))
    elif kind == 'wobble_open':
        _open_mouth(canvas, _ell_pts(cx + 4, cy + 2, 24, 18, 40, wob=0.12, wf=5, ph=0.3)[:-1],
                    tongue=(cx + 12, cy + 14, 13, 9))
    elif kind == 'wavy':
        top = [(92 + i * 4, cy - 6 + 4 * math.sin(i * 1.3)) for i in range(19)]
        poly = top + [(164, cy + 22), (92, cy + 22)]
        _open_mouth(canvas, poly, teeth_bot=0.25)
    elif kind == 'off':          # frozen: tiny neutral line, or open mid-word (amount > 0) - no tongue motion
        a = max(0.0, min(1.0, amount))
        if a <= 0.06:
            _thick(d, [(116, cy + 2), (140, cy + 2)], 7)
        else:
            rx, ry = 13 + 9 * a, 4 + 17 * a
            _open_mouth(canvas, _ell_pts(cx, cy + 2, rx, ry, 32)[:-1],
                        tongue=(cx, cy + 2 + ry * 0.7, rx * 0.55, ry * 0.4) if a > 0.3 else None)
    elif kind == 'hope':         # small open smile
        poly = [(106, cy - 8), (128, cy - 6), (150, cy - 8)] + [(cx + 22 * math.cos(a), cy - 8 + 20 * math.sin(a))
                                                                for a in np.linspace(0.05, math.pi - 0.05, 18)]
        _open_mouth(canvas, poly, tongue=(cx, cy + 8, 12, 7))
    elif kind == 'soft_open':    # wide soft laughing smile, a little tired
        poly = [(90, cy - 10), (128, cy - 4), (166, cy - 10)] + [(cx + 38 * math.cos(a), cy - 9 + 24 * math.sin(a))
                                                                 for a in np.linspace(0.05, math.pi - 0.05, 22)]
        _open_mouth(canvas, poly, teeth_top=0.16, tongue=(cx, cy + 10, 18, 8))
    elif kind == 'sing':         # big round open singing mouth
        poly = _ell_pts(cx, cy + 6, 27, 34, 40)[:-1]
        _open_mouth(canvas, poly, teeth_top=0.12, tongue=(cx, cy + 30, 18, 11))
    elif kind == 'tiny_o':
        _open_mouth(canvas, _ell_pts(cx, cy + 2, 9, 12, 28)[:-1])
    # ---- Fog Horn
    elif kind == 'dread_wave':   # long trembling squiggle
        _thick(d, [(84 + i * 2.95, cy + 2 + 6 * math.sin(i * 0.78)) for i in range(31)], 8)
    elif kind == 'gasp_o':
        _open_mouth(canvas, _ell_pts(cx, cy + 4, 12, 16, 28)[:-1])
    elif kind == 'grimace':      # panic: wide open, both rows of teeth
        poly = [(82, cy - 12), (128, cy - 9), (174, cy - 12), (164, cy + 24), (128, cy + 28), (92, cy + 24)]
        _open_mouth(canvas, poly, teeth_top=0.3, teeth_bot=0.24)
    elif kind == 'hole':         # void mouth: tall black hole in a shaded rim
        d.ellipse(_bx(cx, cy + 4, 25, 36), fill=(int(SKIN[0] * 0.5), int(SKIN[1] * 0.5), int(SKIN[2] * 0.5), 140))
        d.ellipse(_bx(cx, cy + 6, 19, 30), fill=(6, 5, 8, 255))
    elif kind == 'uncanny':      # too-wide dead grin: crescent full of small even teeth
        _uncanny_mouth(canvas, cy)
    elif kind == 'thin_wide':    # too-wide thin closed smile, flat middle, corners hooked up
        pts = [(x, cy + 2 - 17 * ((x - 128) / 82.0) ** 4) for x in np.linspace(46, 210, 34)]
        _thick(d, pts, 6)
        _thick(d, [(46, cy - 15), (40, cy - 22)], 4)
        _thick(d, [(210, cy - 15), (216, cy - 22)], 4)
    elif kind == 'cry':          # open wail, downturned
        poly = [(84, cy + 10), (104, cy - 6), (128, cy - 12), (152, cy - 6), (172, cy + 10),
                (162, cy + 30), (128, cy + 38), (94, cy + 30)]
        _open_mouth(canvas, poly, teeth_top=0.12, tongue=(cx, cy + 30, 20, 10))
    else:
        raise ValueError(kind)


def _uncanny_mouth(canvas, cy):
    x0, x1, cx = 24.0, 232.0, 128.0
    hw = (x1 - x0) / 2
    xs = np.linspace(x0, x1, 40)

    def top(x):
        u = (x - cx) / hw
        return cy - 40 + 30 * (1 - u * u)

    def bot(x):
        u = min(1.0, abs((x - cx) / hw))
        return cy - 40 + 66 * (1 - u * u) ** 0.75
    poly = [(x, top(x)) for x in xs] + [(x, bot(x)) for x in xs[::-1]]

    def paint(dd):
        dd.rectangle(_bx(cx, cy, 120, 60), fill=(34, 6, 12, 255))
        up = [(x, top(x) - 4) for x in xs] + [(x, top(x) + 10) for x in xs[::-1]]
        lo = [(x, bot(x) + 4) for x in xs] + [(x, bot(x) - 8) for x in xs[::-1]]
        dd.polygon(_pts(up), fill=(244, 240, 226, 255))
        dd.polygon(_pts(lo), fill=(236, 230, 214, 255))
        for x in np.arange(x0 + 6, x1, 7.0):
            dd.line(_pts([(x, top(x) - 2), (x, top(x) + 10)]), fill=(110, 100, 96, 255), width=2 * K)
            dd.line(_pts([(x + 3.5, bot(x) - 8), (x + 3.5, bot(x) + 2)]), fill=(110, 100, 96, 255), width=2 * K)
    _masked(canvas, poly, paint)
    d = ImageDraw.Draw(canvas)
    d.line(_pts(poly + [poly[0]]), fill=INK, width=OUT_W * K, joint='curve')
    for sgn in (-1, 1):                     # deep cheek creases hooking up at the corners
        ex = cx + sgn * hw
        _thick(d, [(ex - sgn * 2, cy - 38), (ex + sgn * 3, cy - 52), (ex + sgn * 1, cy - 66)], 5)
        _thick(d, [(ex - sgn * 14, cy - 12), (ex - sgn * 6, cy + 2)], 4)


def _face_extras_pre(d, expr, skin, freckles):
    if expr in _DEAD_RINGS:                # sunken, sleepless rings under the eyes
        for cx in EYE_X:
            d.arc(_bx(cx, EYE_Y + 8, 33, 38), 30, 150, fill=(84, 70, 100, 165), width=8 * K)
    if freckles:
        for sgn in (-1, 1):
            for (x, y, r) in ((34, 148, 3.6), (48, 141, 3.2), (44, 156, 3.0), (60, 150, 3.4), (28, 158, 2.8)):
                xx = 128 + sgn * (128 - x)
                d.ellipse(_bx(xx, y, r, r), fill=FRECKLE)


def _face_extras_post(canvas, expr):
    d = ImageDraw.Draw(canvas)
    if expr == 'cry_open':                 # tear streaks running down both cheeks
        for i, cx in enumerate(EYE_X):
            sgn = -1 if i == 0 else 1
            pts = [(cx + sgn * (6 + 3 * math.sin(t * 0.5)), EYE_Y + 22 + t * 5) for t in range(0, 22)]
            _thick(d, pts, 11, (110, 190, 250, 225))
            _thick(d, pts, 4, (220, 244, 255, 235))
    if expr == 'panic_furrow':             # crease between the brows
        _thick(d, [(122, EYE_Y - 52), (124, EYE_Y - 40)], 4)
        _thick(d, [(134, EYE_Y - 52), (132, EYE_Y - 40)], 4)


def _drop(d, cx, cy, s):
    d.ellipse(_bx(cx, cy + s * 0.35, s * 0.5, s * 0.5), fill=(120, 200, 255, 255), outline=(30, 80, 140, 255), width=3 * K)
    d.polygon(_pts([(cx - s * 0.45, cy + s * 0.2), (cx, cy - s * 0.75), (cx + s * 0.45, cy + s * 0.2)]),
              fill=(120, 200, 255, 255))
    d.ellipse(_bx(cx - s * 0.15, cy + s * 0.2, s * 0.12, s * 0.16), fill=WHITE)


def _vein(d, cx, cy):
    red = (225, 40, 50, 255)
    for ang in (45, 135, 225, 315):
        a = math.radians(ang)
        x, y = cx + 11 * math.cos(a), cy + 11 * math.sin(a)
        d.arc(_bx(x, y, 9, 9), ang + 90, ang + 270, fill=red, width=5 * K)


def _shades(canvas):
    d = ImageDraw.Draw(canvas)
    lens = (24, 26, 36, 255)
    for cx in EYE_X:
        d.rounded_rectangle(_bx(cx, EYE_Y + 2, 36, 25), radius=12 * K, fill=lens, outline=INK, width=4 * K)
    _thick(d, [(EYE_X[0] + 34, EYE_Y - 8), (128, EYE_Y - 12), (EYE_X[1] - 34, EYE_Y - 8)], 7, lens)
    _thick(d, [(EYE_X[0] - 36, EYE_Y - 10), (26, EYE_Y - 14)], 7, lens)
    _thick(d, [(EYE_X[1] + 36, EYE_Y - 10), (230, EYE_Y - 14)], 7, lens)
    for cx in EYE_X:   # glints
        _thick(d, [(cx - 22, EYE_Y + 8), (cx - 8, EYE_Y - 12)], 6, (255, 255, 255, 235))
        _thick(d, [(cx - 6, EYE_Y + 12), (cx + 2, EYE_Y + 1)], 4, (255, 255, 255, 200))


def _glasses_round(canvas, col=(70, 40, 80, 255)):
    d = ImageDraw.Draw(canvas)
    for cx in EYE_X:
        d.ellipse(_bx(cx, EYE_Y, 33, 33), fill=(230, 245, 255, 60), outline=col, width=6 * K)
        d.arc(_bx(cx, EYE_Y, 25, 25), 200, 250, fill=(255, 255, 255, 230), width=4 * K)
    _thick(d, [(EYE_X[0] + 33, EYE_Y - 4), (128, EYE_Y - 10), (EYE_X[1] - 33, EYE_Y - 4)], 5, col)
    _thick(d, [(EYE_X[0] - 33, EYE_Y - 4), (26, EYE_Y - 8)], 5, col)
    _thick(d, [(EYE_X[1] + 33, EYE_Y - 4), (230, EYE_Y - 8)], 5, col)


def _moustache(canvas, col):
    d = ImageDraw.Draw(canvas)
    c = tuple(col) + (255,)
    cy = MOUTH_Y - 20
    for s in (-1, 1):
        pts = [(128, cy - 6)] + [(128 + s * (6 + 40 * t), cy - 6 + 4 * t + 10 * t * t) for t in np.linspace(0, 1, 10)] + \
              [(128 + s * 50, cy + 12)] + [(128 + s * (46 - 40 * t), cy + 12 - 2 * t) for t in np.linspace(0, 1, 10)]
        d.polygon(_pts(pts), fill=c)
        d.line(_pts(pts + [pts[0]]), fill=INK, width=4 * K, joint='curve')


_FACE_CACHE = {}


def _q(v, n):
    return round(float(v) * n) / n


def face_image(expr='neutral', blush=False, sweat=0, skin=SKIN, look=(0, 0), blink=0.0, mouth=None,
               shades=False, glasses=None, moustache=None, lashes=False, cheeks=None, blink_white=False,
               freckles=False):
    """256x256 RGBA face decal (transparent background, drawn at 4x and downsampled). Cached.
    lashes: two little lash flicks at each eye's outer corner. cheeks: (r,g,b) soft permanent cheek tint.
    'off' (frozen): mouth None/0 = tiny flat line, mouth > 0 = open frozen mid-word."""
    if expr not in _EXPR:
        raise ValueError('unknown expression %r' % expr)
    look = (_q(look[0], 4), _q(look[1], 4))
    blink = _q(blink, 8)
    mouth = None if mouth is None else _q(mouth, 8)
    skin = tuple(int(c) for c in skin[:3])
    key = (expr, bool(blush), int(sweat), skin, look, blink, mouth, bool(shades), glasses,
           tuple(moustache) if moustache else None, bool(lashes), tuple(cheeks) if cheeks else None)
    if blink_white or freckles:
        key = key + ('bw', bool(blink_white), 'frk', bool(freckles))
    if key in _FACE_CACHE:
        return _FACE_CACHE[key]
    eyes, mk, brow = _EXPR[expr]
    if eyes == 'off' or expr in _NO_BLINK:
        blink = 0.0      # a switched-off / uncanny face never blinks
    canvas = _layer()
    d = ImageDraw.Draw(canvas)
    if expr in _DEAD_RINGS or freckles:
        _face_extras_pre(d, expr, skin, freckles)
    lid_col = LID_WHITE if (blink_white and blink > 0.02) else skin
    if cheeks and not (blush or expr in ('strain',)):
        for cx in (52, 204):
            d.ellipse(_bx(cx, 146, 20, 11), fill=tuple(cheeks[:3]) + (96,))
    if blush or expr in ('strain',):
        for cx in (48, 208):
            d.ellipse(_bx(cx, 148, 22, 12), fill=(255, 100, 120, 150))
    for side, cx in (('l', EYE_X[0]), ('r', EYE_X[1])):
        if not shades:
            _eye(canvas, eyes, cx, EYE_Y, side, look, blink, lid_col)
            if lashes:
                _lashes(canvas, eyes, cx, EYE_Y, side, blink)
    if glasses == 'round':
        _glasses_round(canvas)
    if shades:
        _shades(canvas)
    d = ImageDraw.Draw(canvas)
    for side, cx in (('l', EYE_X[0]), ('r', EYE_X[1])):
        top = _eye_top(eyes) if not shades else EYE_Y - 26
        top = min(top, EYE_Y - 22)
        _brow(d, brow, cx, EYE_Y, side, top)
    _mouth(canvas, mk, (0.0 if mk == 'off' else 0.6) if mouth is None else mouth)
    if moustache:
        _moustache(canvas, moustache)
    d = ImageDraw.Draw(canvas)
    if expr == 'strain':
        _vein(d, 196, 62)
    if expr in ('cry_open', 'panic_furrow'):
        _face_extras_post(canvas, expr)
        d = ImageDraw.Draw(canvas)
    for pos in [(218, 72), (40, 80), (228, 120)][:int(sweat)]:
        _drop(d, pos[0], pos[1], 26)
    img = canvas.resize((256, 256), Image.LANCZOS)
    _FACE_CACHE[key] = img
    return img


# ----------------------------------------------------------------- face on the curved head
FACE_W = 1.2          # decal width/height in head units


def _face_items(img, key, hm, emit=0.0, skin=SKIN):
    """The face decal: one flat quad just in front of the head (seam-free). Features stay within +-0.33
    of the centre, where the cylinder is within ~0.1 of the quad, so 3/4 views still sit well."""
    it = {'kind': 'quad', 'size': (FACE_W, FACE_W), 'img': img, 'tex_key': ('face',) + key,
          'm': hm @ trans(0, 0, HEAD_R + 0.012), 'cast': False}
    if emit:
        it['emit'] = emit
    return [it]


# ----------------------------------------------------------------- clothing textures
_TEX_CACHE = {}
PX = 128   # texture pixels per unit


def _c4(c, a=255):
    return tuple(int(v) for v in c[:3]) + (a,)


def _shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def _face_sizes(size):
    sx, sy, sz = size
    return {'front': (sx, sy), 'back': (sx, sy), 'left': (sz, sy), 'right': (sz, sy),
            'top': (sx, sz), 'bottom': (sx, sz)}


def _flower(d, x, y, r, petal, centre):
    for k in range(5):
        a = 2 * math.pi * k / 5
        d.ellipse((x + r * math.cos(a) - r * 0.62, y + r * math.sin(a) - r * 0.62,
                   x + r * math.cos(a) + r * 0.62, y + r * math.sin(a) + r * 0.62), fill=_c4(petal))
    d.ellipse((x - r * 0.5, y - r * 0.5, x + r * 0.5, y + r * 0.5), fill=_c4(centre))


def _all_over(d, w, h, feat, face):
    kind = feat[0]
    if kind == 'stripes':          # ('stripes', colour, period_units, width_units)
        col, per, wid = feat[1], feat[2], feat[3]
        if face in ('top', 'bottom'):
            return
        y = h - per * PX * 0.5
        while y > -per * PX:
            d.rectangle((0, y - wid * PX / 2, w, y + wid * PX / 2), fill=_c4(col))
            y -= per * PX
    elif kind == 'dots':           # ('dots', colour, radius_units, spacing_units)
        col, r, sp = feat[1], feat[2] * PX, feat[3] * PX
        j = 0
        y = sp * 0.5
        while y < h + sp:
            x = sp * 0.5 + (sp * 0.5 if j % 2 else 0)
            while x < w + sp:
                d.ellipse((x - r, y - r, x + r, y + r), fill=_c4(col))
                x += sp
            y += sp * 0.8
            j += 1
    elif kind == 'flowers':        # ('flowers', petal, centre, size_units, spacing_units)
        petal, centre, r, sp = feat[1], feat[2], feat[3] * PX, feat[4] * PX
        j = 0
        y = sp * 0.45
        while y < h + sp:
            x = sp * 0.4 + (sp * 0.5 if j % 2 else 0)
            while x < w + sp:
                _flower(d, x, y, r, petal, centre)
                x += sp
            y += sp * 0.85
            j += 1
    elif kind == 'plaid':          # ('plaid', colour, period_units)
        col, per = feat[1], feat[2] * PX
        x = per * 0.3
        while x < w:
            d.rectangle((x, 0, x + per * 0.22, h), fill=_c4(col, 120))
            x += per
        y = per * 0.3
        while y < h:
            d.rectangle((0, y, w, y + per * 0.22), fill=_c4(col, 120))
            y += per


def _torso_feature(d, w, h, feat, face, st):
    """Garment features on the torso faces (w,h pixels; 2x2 front/back, 1x2 sides)."""
    kind = feat[0]
    cx = w / 2
    if kind in ('stripes', 'dots', 'flowers', 'plaid'):
        _all_over(d, w, h, feat, face)
    elif kind == 'band':           # ('band', colour, y_from_bottom_units, height_units) all around
        col, y0, hh = feat[1], feat[2], feat[3]
        if face not in ('top', 'bottom'):
            d.rectangle((0, h - (y0 + hh) * PX, w, h - y0 * PX), fill=_c4(col))
    elif kind == 'hoodie' and face == 'front':     # ('hoodie', strings, pocket)
        s_col, p_col = feat[1], feat[2]
        d.polygon([(cx - 70, h - 18), (cx + 70, h - 18), (cx + 52, h - 100), (cx - 52, h - 100)], fill=_c4(p_col))
        d.line([(cx - 52, h - 100), (cx - 70, h - 18)], fill=_c4(_shade(p_col, 0.75)), width=5)
        d.line([(cx + 52, h - 100), (cx + 70, h - 18)], fill=_c4(_shade(p_col, 0.75)), width=5)
        d.ellipse((cx - 34, -14, cx + 34, 30), fill=_c4(_shade(st['shirt'], 0.72)))
        for sx in (-18, 18):
            d.rectangle((cx + sx - 5, 12, cx + sx + 5, 92), fill=_c4(s_col))
            d.ellipse((cx + sx - 8, 86, cx + sx + 8, 104), fill=_c4(s_col))
    elif kind == 'varsity' and face in ('front', 'back'):   # ('varsity', colour) chest band of two stripes
        col = feat[1]
        for y in (h * 0.30, h * 0.30 + 22):
            d.rectangle((0, y, w, y + 10), fill=_c4(col))
    elif kind == 'jacket' and face == 'front':     # ('jacket', lapel, inner)
        lap, inner = feat[1], feat[2]
        d.polygon([(cx - 40, 0), (cx + 40, 0), (cx, h * 0.62)], fill=_c4(inner))
        d.polygon([(cx - 40, 0), (cx - 64, 0), (cx - 12, h * 0.66), (cx, h * 0.62)], fill=_c4(lap))
        d.polygon([(cx + 40, 0), (cx + 64, 0), (cx + 12, h * 0.66), (cx, h * 0.62)], fill=_c4(lap))
        d.line([(cx, h * 0.64), (cx, h)], fill=_c4(lap), width=6)
        for y in (h * 0.74, h * 0.88):
            d.ellipse((cx - 22, y - 8, cx - 6, y + 8), fill=_c4(lap))
        d.rectangle((0, h - 14, w, h), fill=_c4(lap))
    elif kind == 'jacket' and face == 'back':      # gold crown across the back
        lap = feat[1]
        y0 = h * 0.32
        pts = [(cx - 70, y0 + 60), (cx - 70, y0), (cx - 35, y0 + 30), (cx, y0 - 14), (cx + 35, y0 + 30),
               (cx + 70, y0), (cx + 70, y0 + 60)]
        d.polygon(pts, fill=_c4(lap))
        for x in (cx - 70, cx, cx + 70):
            d.ellipse((x - 10, (y0 - 14 if x == cx else y0) - 10, x + 10, (y0 - 14 if x == cx else y0) + 10), fill=_c4(lap))
        d.rectangle((cx - 70, y0 + 70, cx + 70, y0 + 82), fill=_c4(lap))
        d.rectangle((0, h - 14, w, h), fill=_c4(lap))
    elif kind == 'chain' and face == 'front':      # ('chain', colour) gold chain + medallion
        col = feat[1]
        for i in range(15):
            t = i / 14
            a = math.pi * t
            x = cx - 54 * math.cos(a)
            y = 8 + 90 * math.sin(a)
            d.ellipse((x - 9, y - 7, x + 9, y + 7), outline=_c4(_shade(col, 0.7)), width=4, fill=_c4(col))
        d.ellipse((cx - 20, 92, cx + 20, 132), fill=_c4(col), outline=_c4(_shade(col, 0.6)), width=5)
        d.text((cx, 112), '$', font=_font(28), fill=_c4(_shade(col, 0.55)), anchor='mm')
    elif kind == 'cardigan' and face == 'front':   # ('cardigan', edge, button, collar)
        edge, btn, collar = feat[1], feat[2], feat[3]
        d.rectangle((cx - 9, 0, cx + 9, h), fill=_c4(edge))
        for y in np.linspace(h * 0.25, h * 0.85, 4):
            d.ellipse((cx - 9, y - 9, cx + 9, y + 9), fill=_c4(btn), outline=_c4(_shade(btn, 0.6)), width=2)
        if collar:
            d.polygon([(cx - 62, 0), (cx, 0), (cx - 6, 34), (cx - 44, 40)], fill=_c4(collar))
            d.polygon([(cx + 62, 0), (cx, 0), (cx + 6, 34), (cx + 44, 40)], fill=_c4(collar))
        d.rectangle((0, h - 16, w, h), fill=_c4(edge))
    elif kind == 'robe' and face == 'front':       # ('robe', trim, chest)
        trim, chest = feat[1], feat[2]
        d.polygon([(cx - 46, 0), (cx + 46, 0), (cx, h * 0.58)], fill=_c4(chest))
        for s in (-1, 1):
            d.polygon([(cx + s * 46, 0), (cx + s * 76, 0), (cx + s * 10, h * 0.70), (cx, h * 0.58)], fill=_c4(trim))
        for (x, y) in ((cx - 12, 30), (cx + 8, 50), (cx - 4, 70), (cx + 14, 22)):    # chest hair tufts
            d.arc((x - 6, y - 4, x + 6, y + 6), 200, 340, fill=_c4((90, 60, 40)), width=3)
    elif kind == 'robe' and face == 'back':
        d.rectangle((cx - 70, 0, cx + 70, 18), fill=_c4(feat[1]))
    elif kind == 'belt':           # ('belt', colour, y_from_bottom_units, knot)
        col, y0 = feat[1], feat[2]
        if face not in ('top', 'bottom'):
            d.rectangle((0, h - (y0 + 0.2) * PX, w, h - y0 * PX), fill=_c4(col))
            if face == 'front' and len(feat) > 3 and feat[3]:
                yy = h - (y0 + 0.1) * PX
                d.ellipse((cx + 22, yy - 14, cx + 50, yy + 14), fill=_c4(col), outline=_c4(_shade(col, 0.7)), width=3)
                d.polygon([(cx + 30, yy), (cx + 22, yy + 60), (cx + 36, yy + 60)], fill=_c4(col))
                d.polygon([(cx + 40, yy), (cx + 52, yy + 54), (cx + 64, yy + 50)], fill=_c4(col))
    elif kind == 'overalls':       # ('overalls', denim, button)
        den, btn = feat[1], feat[2]
        if face == 'front':
            d.rectangle((cx - 62, h * 0.32, cx + 62, h), fill=_c4(den))
            d.rectangle((cx - 30, h * 0.45, cx + 30, h * 0.65), outline=_c4(_shade(den, 0.7)), width=4)
            for s in (-1, 1):
                d.rectangle((cx + s * 54 - 14, 0, cx + s * 54 + 14, h * 0.36), fill=_c4(den))
                d.ellipse((cx + s * 54 - 10, h * 0.30, cx + s * 54 + 10, h * 0.30 + 20), fill=_c4(btn))
            d.rectangle((0, h * 0.82, w, h), fill=_c4(den))
        elif face == 'back':
            d.polygon([(cx - 68, 0), (cx - 40, 0), (cx + 40, h * 0.6), (cx + 12, h * 0.6)], fill=_c4(den))
            d.polygon([(cx + 68, 0), (cx + 40, 0), (cx - 40, h * 0.6), (cx - 12, h * 0.6)], fill=_c4(den))
            d.rectangle((0, h * 0.58, w, h), fill=_c4(den))
        elif face in ('left', 'right'):
            d.rectangle((0, h * 0.58, w, h), fill=_c4(den))
    elif kind == 'vest':           # ('vest', vest colour, diamond colour)
        vc, dc = feat[1], feat[2]
        if face == 'front':
            d.rectangle((0, 0, w, h), fill=_c4(vc))
            d.polygon([(cx - 44, 0), (cx + 44, 0), (cx, 96)], fill=_c4(st['shirt']))
            d.polygon([(cx - 10, 0), (cx + 10, 0), (cx + 8, 40), (cx, 56), (cx - 8, 40)], fill=_c4(feat[3] if len(feat) > 3 else (200, 40, 50)))
            for y in (150, 205):
                for x in (cx - 60, cx, cx + 60):
                    d.polygon([(x, y - 22), (x + 22, y), (x, y + 22), (x - 22, y)], fill=_c4(dc))
        elif face in ('back', 'left', 'right'):
            d.rectangle((0, 0, w, h), fill=_c4(vc))
    elif kind == 'collar' and face == 'front':     # ('collar', colour)
        col = feat[1]
        d.polygon([(cx - 60, 0), (cx, 0), (cx - 4, 30), (cx - 46, 36)], fill=_c4(col))
        d.polygon([(cx + 60, 0), (cx, 0), (cx + 4, 30), (cx + 46, 36)], fill=_c4(col))
    elif kind == 'logo' and face == 'front':       # ('logo', shape, colour)
        shape, col = feat[1], feat[2]
        if shape == 'star':
            pts = []
            for i in range(10):
                a = -math.pi / 2 + math.pi * i / 5
                r = 52 if i % 2 == 0 else 22
                pts.append((cx + r * math.cos(a), h * 0.52 + r * math.sin(a)))
            d.polygon(pts, fill=_c4(col), outline=_c4((255, 255, 255)), width=5)
        elif shape == 'heart':
            y = h * 0.5
            d.ellipse((cx - 44, y - 34, cx, y + 6), fill=_c4(col))
            d.ellipse((cx, y - 34, cx + 44, y + 6), fill=_c4(col))
            d.polygon([(cx - 42, y - 6), (cx + 42, y - 6), (cx, y + 44)], fill=_c4(col))
        elif shape == 'bolt':
            pts = [(cx + 10, h * 0.2), (cx - 40, h * 0.55), (cx - 4, h * 0.55), (cx - 18, h * 0.85),
                   (cx + 40, h * 0.45), (cx + 4, h * 0.45), (cx + 24, h * 0.2)]
            d.polygon(pts, fill=_c4(col))
        elif shape == 'number':
            d.text((cx, h * 0.52), str(feat[3]), font=_font(110), fill=_c4(col), anchor='mm',
                   stroke_width=5, stroke_fill=(255, 255, 255, 255))
    elif kind == 'apron' and face == 'front':
        col = feat[1]
        d.rectangle((cx - 66, h * 0.35, cx + 66, h), fill=_c4(col))
        d.rectangle((cx - 30, h * 0.6, cx + 30, h * 0.8), outline=_c4(_shade(col, 0.7)), width=4)


def _limb_feature(d, w, h, feat, face, part, st):
    kind = feat[0]
    if kind in ('stripes', 'dots', 'flowers', 'plaid'):
        lim = h - 0.4 * PX if part == 'arm' else h
        _all_over(d, w, int(lim), feat, face)
    elif kind == 'cuff' and face not in ('top', 'bottom'):      # ('cuff', colour)
        y = h - 0.40 * PX
        d.rectangle((0, y - 16, w, y), fill=_c4(feat[1]))
    elif kind == 'seam' and face in ('left', 'right'):           # jeans side seam
        d.line((w / 2, 0, w / 2, h), fill=_c4(feat[1]), width=4)
    elif kind == 'pocket' and face == 'front':
        d.arc((-30, -30, w * 0.6, 50), 0, 90, fill=_c4(feat[1]), width=4)
    elif kind == 'hem' and face not in ('top', 'bottom'):        # ('hem', colour, y_from_bottom_units, h)
        y0, hh = feat[2], feat[3]
        d.rectangle((0, h - (y0 + hh) * PX, w, h - y0 * PX), fill=_c4(feat[1]))
    elif kind == 'band' and face not in ('top', 'bottom'):
        y0, hh = feat[2], feat[3]
        d.rectangle((0, h - (y0 + hh) * PX, w, h - y0 * PX), fill=_c4(feat[1]))
    elif kind == 'pleats' and face not in ('top', 'bottom'):     # ('pleats', colour, spacing_units)
        sp = feat[2] * PX
        x = sp * 0.5
        while x < w:
            d.line((x, h * 0.18, x, h), fill=_c4(feat[1]), width=5)
            x += sp


def _texture(st, part, size, feats, hand=False):
    """Per-face RGBA textures for a body box. Cached per (style name, part)."""
    key = (st.get('name', id(st)), part, repr(feats), hand, tuple(st.get('skin', SKIN)))
    hit = _TEX_CACHE.get(key)
    if hit is not None:
        return hit
    tex = {}
    for face, (fw, fh) in _face_sizes(size).items():
        w, h = max(8, int(fw * PX)), max(8, int(fh * PX))
        img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        for f in feats:
            if part == 'torso':
                _torso_feature(d, w, h, f, face, st)
            else:
                _limb_feature(d, w, h, f, face, part, st)
        if hand:
            skin = _c4(st.get('hand', st.get('skin', SKIN)))
            if face == 'bottom':
                d.rectangle((0, 0, w, h), fill=skin)
            elif face != 'top':
                d.rectangle((0, h - 0.40 * PX, w, h), fill=skin)
                d.rectangle((0, h - 0.40 * PX - 6, w, h - 0.40 * PX), fill=_c4(_shade(st.get('sleeve', (200, 200, 200)), 0.8)))
        tex[face] = img
    _TEX_CACHE[key] = (tex, ('tex',) + key)
    return _TEX_CACHE[key]


def _shoe_tex(st, kind):
    key = ('shoe', kind, tuple(st.get('shoes', (240, 240, 240))), tuple(st.get('sole', (0, 0, 0))))
    hit = _TEX_CACHE.get(key)
    if hit:
        return hit
    tex = {}
    sole = st.get('sole', _shade(st.get('shoes', (240, 240, 240)), 0.55))
    for face, (fw, fh) in _face_sizes((1.04, 0.48, 1.2)).items():
        w, h = max(8, int(fw * PX)), max(8, int(fh * PX))
        img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        if kind == 'sneaker':
            if face not in ('top', 'bottom'):
                d.rectangle((0, h - 16, w, h), fill=_c4(sole))
            if face == 'top':
                for y in (h * 0.35, h * 0.52, h * 0.69):
                    d.line((w * 0.3, y, w * 0.7, y), fill=_c4(_shade(st.get('shoes'), 0.6)), width=5)
            if face in ('left', 'right'):
                d.arc((w * 0.15, h * 0.1, w * 0.85, h * 1.2), 200, 340, fill=_c4(st.get('shoe_mark', sole)), width=6)
        elif kind == 'bare' and face == 'front':
            for i in range(5):
                x = w * (0.14 + 0.18 * i)
                d.ellipse((x - 7, 2, x + 7, 16), fill=_c4(_shade(st.get('skin', SKIN), 0.85)))
        tex[face] = img
    _TEX_CACHE[key] = (tex, key)
    return _TEX_CACHE[key]


# ----------------------------------------------------------------- generic item makers
def _box(m, size, col, bevel=True, tex=None, emit=0.0):
    it = {'kind': 'box', 'size': tuple(size), 'color': tuple(col), 'bevel': bevel, 'm': m}
    if tex:
        it['tex'], it['tex_key'] = tex
    if emit:
        it['emit'] = emit
    return it


def _limb_box(m, size, col, bevel=True):
    return {'kind': 'box', 'size': size, 'color': col, 'bevel': bevel, 'm': m}


def _seg_box(a, b, w, d, col, emit=0.0):
    M, L = _seg_m(a, b)
    return _box(M, (w, max(L, 0.01), d), col, emit=emit)


# ----------------------------------------------------------------- boots
IRON = (96, 100, 110)
IRON_DK = (58, 60, 68)
IRON_LT = (170, 176, 186)
GOLD = (255, 196, 40)
GOLD_DK = (214, 140, 20)
GOLD_LT = (255, 236, 140)


def _ring(m, c, r, thick, col, emit=0.0, n=10, axis='x'):
    """Ring of n small boxes around centre c (local to m) in the plane normal to axis."""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        if axis == 'x':
            p = (c[0], c[1] + r * math.sin(a), c[2] + r * math.cos(a))
            rot = (0, -math.degrees(a), 0)
            M = m @ trans(*p) @ rot_x(-math.degrees(a))
        else:
            p = (c[0] + r * math.cos(a), c[1] + r * math.sin(a), c[2])
            M = m @ trans(*p) @ rot_z(math.degrees(a))
        seg = 2 * math.pi * r / n * 1.15
        out.append(_box(M, (thick, seg, thick) if axis == 'x' else (thick, seg, thick), col, emit=emit))
    return out


def boot_items(kind, m, side='r'):
    """A chunky boot built on a foot matrix m (origin = sole centre, +Y up the leg, +Z toes; m may carry the
    wearer's scale). kind 'iron': dark-grey riveted boot, thick sole, rope ring on the outer (+X for 'r') side.
    kind 'gold': oversized gleaming gold anchor boot with a thick strap + buckle and a short chain, emit 0.25.
    Loose boots: pass any matrix (e.g. mat_trs(pos, (yaw,0,0))) - the sole sits on m's origin."""
    s = 1.0 if side != 'l' else -1.0
    out = []
    if kind == 'iron':
        m = m @ trans(s * 0.08, 0, 0)
        out.append(_box(m @ trans(0, 0.14, 0.14), (1.16, 0.28, 1.5), IRON_DK))             # thick sole
        out.append(_box(m @ trans(0, 0.7, -0.02), (1.1, 0.9, 1.08), IRON))                 # shaft
        out.append({'kind': 'rcyl', 'radius': 0.36, 'height': 1.08, 'round': 0.12, 'segments': 16,
                    'color': IRON, 'm': m @ trans(0, 0.5, 0.5) @ rot_z(90)})                # rounded toe cap
        out.append(_box(m @ trans(0, 1.18, -0.02), (1.2, 0.16, 1.18), IRON_DK))            # top rim
        out.append(_box(m @ trans(0, 0.36, -0.02), (1.14, 0.08, 1.14), IRON_DK, bevel=False))   # welt band
        for (x, y, z) in ((0.56, 0.78, 0.3), (0.56, 0.78, -0.3), (-0.56, 0.78, 0.3), (-0.56, 0.78, -0.3),
                          (0.3, 0.98, 0.56), (-0.3, 0.98, 0.56), (0.3, 0.98, -0.6), (-0.3, 0.98, -0.6),
                          (0.0, 0.56, 0.8), (0.32, 0.56, 0.8), (-0.32, 0.56, 0.8)):
            out.append({'kind': 'sphere', 'radius': 0.07, 'color': IRON_LT, 'm': m @ trans(x, y, z)})
        out.append(_box(m @ trans(s * 0.58, 0.66, 0.0), (0.1, 0.3, 0.3), IRON_DK))          # ring mount
        out += _ring(m, (s * 0.66, 0.66, 0.0), 0.2, 0.08, IRON_LT, n=10, axis='x')
    elif kind == 'gold':
        e = 0.25
        m = m @ trans(s * 0.14, 0, 0)
        out.append(_box(m @ trans(0, 0.18, 0.2), (1.3, 0.36, 1.9), GOLD_DK, emit=e))           # sole
        out.append(_box(m @ trans(0, 0.98, -0.06), (1.24, 1.34, 1.3), GOLD, emit=e))           # shaft
        out.append({'kind': 'rcyl', 'radius': 0.44, 'height': 1.22, 'round': 0.16, 'segments': 18, 'emit': e,
                    'color': GOLD, 'm': m @ trans(0, 0.6, 0.62) @ rot_z(90)})                # rounded toe
        out.append({'kind': 'quad', 'size': (0.7, 0.7), 'img': _anchor_img(), 'tex_key': ('anchor_emblem',),
                    'm': m @ trans(0, 1.38, 0.6), 'emit': e, 'cast': False})              # anchor emblem
        out.append(_box(m @ trans(0, 0.66, 1.04), (0.9, 0.3, 0.06), GOLD_LT, emit=e, bevel=False))  # toe shine
        out.append(_box(m @ trans(0, 1.74, -0.06), (1.46, 0.28, 1.52), GOLD_LT, emit=e))      # flared cuff
        out.append(_box(m @ trans(0, 0.98, -0.06), (1.32, 0.3, 1.38), GOLD_DK, emit=e))       # ankle strap
        out.append(_box(m @ trans(s * 0.3, 0.98, 0.66), (0.42, 0.42, 0.08), GOLD_LT, emit=e))  # buckle
        out.append(_box(m @ trans(s * 0.3, 0.98, 0.7), (0.2, 0.2, 0.06), GOLD_DK, emit=e))
        out.append(_box(m @ trans(0, 0.08, -0.62), (1.2, 0.16, 0.5), GOLD_DK, emit=e))         # heel
        # short chain hanging from the strap (outer side)
        for i in range(3):
            y = 0.86 - 0.24 * i
            M = m @ trans(s * 0.76, y, 0.1) @ (rot_y(90) if i % 2 else np.eye(4))
            out += _ring(M, (0, 0, 0), 0.11, 0.06, GOLD_LT, emit=e, n=8, axis='x')
    else:
        raise ValueError('unknown boot %r' % kind)
    return out


_ANCHOR = None


def _anchor_img():
    global _ANCHOR
    if _ANCHOR is None:
        S = 128
        img = Image.new('RGBA', (S * 2, S * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        c = (176, 104, 10, 255)
        d.ellipse((S - 22, 20, S + 22, 64), outline=c, width=12)
        d.rectangle((S - 9, 60, S + 9, 210), fill=c)
        d.rectangle((S - 52, 86, S + 52, 102), fill=c)
        d.arc((S - 84, 110, S + 84, 222), 10, 170, fill=c, width=16)
        for sx in (-1, 1):
            x = S + sx * 80
            d.polygon([(x, 150), (x - sx * 24, 168), (x + sx * 10, 186)], fill=c)
        _ANCHOR = img.resize((S, S), Image.LANCZOS)
    return _ANCHOR


# ----------------------------------------------------------------- backpack
PACK = (36, 60, 140)
PACK_LT = (80, 130, 220)
PACK_DK = (20, 30, 70)
PACK_IN = (14, 18, 40)
PACK_W, PACK_D = 1.8, 0.95
PACK_RIM = 0.95       # rim top height above the back-frame origin
PEEK_X = 0.32         # pack_top offset toward the 'r' side


def backpack_items(m, open_top=True):
    """Dark-blue chunky backpack on a back matrix m (origin = where the pack touches the back, +Y up,
    pack extends toward -Z). Open top with a dark interior, lighter flap folded open on the outer face,
    front pocket, side pockets. m may carry scale."""
    out = []
    zc = -PACK_D / 2 - 0.02
    out.append(_box(m @ trans(0, -0.2, zc), (PACK_W, 1.7, PACK_D), PACK))                # body (y -1.05..0.65)
    t = 0.13
    yr = (0.65 + PACK_RIM) / 2
    hr = PACK_RIM - 0.65
    out.append(_box(m @ trans(0, yr, zc + PACK_D / 2 - t / 2), (PACK_W, hr, t), PACK))   # rim walls
    out.append(_box(m @ trans(0, yr, zc - PACK_D / 2 + t / 2), (PACK_W, hr, t), PACK))
    for sx in (-1, 1):
        out.append(_box(m @ trans(sx * (PACK_W / 2 - t / 2), yr, zc), (t, hr, PACK_D), PACK))
    out.append(_box(m @ trans(0, PACK_RIM + 0.04, zc), (PACK_W + 0.06, 0.1, PACK_D + 0.06), PACK_LT))  # rolled lip
    if open_top:
        out.append(_box(m @ trans(0, PACK_RIM - 0.02, zc), (PACK_W + 0.08, 0.1, PACK_D + 0.08), PACK_LT))
        out = out[:-1]
        out.append(_box(m @ trans(0, 0.66, zc), (PACK_W - 2 * t, 0.04, PACK_D - 2 * t), PACK_IN, bevel=False))
    # opened flap hanging down the outer face
    zo = zc - PACK_D / 2
    out.append(_box(m @ trans(0, 0.55, zo - 0.06), (1.56, 0.86, 0.12), PACK_LT))
    out.append(_box(m @ trans(0, 0.17, zo - 0.13), (0.3, 0.16, 0.06), (230, 230, 240)))     # buckle
    out.append(_box(m @ trans(0, -0.62, zo - 0.1), (1.3, 0.62, 0.2), PACK_LT))              # pocket
    out.append(_box(m @ trans(0, -0.36, zo - 0.21), (1.1, 0.05, 0.03), PACK_DK, bevel=False))  # zip
    for sx in (-1, 1):
        out.append(_box(m @ trans(sx * (PACK_W / 2 + 0.08), -0.5, zc), (0.18, 0.7, 0.7), PACK_LT))
    return out


# ----------------------------------------------------------------- glow halo
_GLOW_IMG = None


def _glow_img():
    global _GLOW_IMG
    if _GLOW_IMG is None:
        S = 128
        y, x = np.mgrid[0:S, 0:S]
        r = np.sqrt((x - S / 2 + 0.5) ** 2 + (y - S / 2 + 0.5) ** 2) / (S / 2)
        a = np.clip(1 - r, 0, 1) ** 1.6
        img = np.zeros((S, S, 4), np.uint8)
        img[..., 0] = 255
        img[..., 1] = (215 + 40 * a).astype(np.uint8)
        img[..., 2] = (90 + 120 * a ** 2).astype(np.uint8)
        img[..., 3] = (a * 235).astype(np.uint8)
        _GLOW_IMG = Image.fromarray(img, 'RGBA')
    return _GLOW_IMG


# ----------------------------------------------------------------- held props
def _prop_spec(spec):
    if isinstance(spec, str):
        return {'name': spec}
    return dict(spec)


def _held_prop(spec, H):
    sp = _prop_spec(spec)
    name = sp.pop('name', None)
    rot = sp.pop('rot', (0, 90, 0))
    off = sp.pop('offset', (0, 0, 0))
    sc = sp.pop('scale', 1.0)
    M = H @ trans(*off) @ mat_trs((0, 0, 0), rot)
    mod = sp.pop('module', 'props')       # Fog Horn: {'module': 'props_fog'} picks another prop module
    try:
        import importlib
        props = importlib.import_module(mod)
        fn = getattr(props, 'prop')
        out = fn(name, m=M, scale=sc, **sp)
        if out:
            return list(out)
    except Exception:
        pass
    # fallback: small grey box standing on the grip point
    return [_box(M @ trans(0, 0.35 * sc, 0), (0.4 * sc, 0.7 * sc, 0.4 * sc), (150, 150, 158))]


# ----------------------------------------------------------------- main API
def _pack_frame(p):
    """Scaled matrix of the backpack mount, with pack_sag applied (world-down offset, upright)."""
    U = _root(p) @ _upper(p)
    Mb = U @ trans(0, 3.0, -0.5)
    sag = max(0.0, min(3.0, float(p.get('pack_sag', 0.0) or 0.0)))
    k = min(1.0, sag)
    if sag <= 0:
        return Mb
    s = p['_s']
    R = Mb[:3, :3] / s
    yaw = math.atan2(R[0, 2], R[2, 2])
    Rup = rot_y(math.degrees(yaw))[:3, :3]
    Rm = R * (1 - k) + Rup * k
    u, _sv, vt = np.linalg.svd(Rm)
    Rn = u @ vt
    back = Mb[:3, :3] @ np.array([0, 0, -0.35 * k])
    out = np.eye(4)
    out[:3, :3] = Rn * s
    out[:3, 3] = Mb[:3, 3] + np.array([0, -1.6 * sag * s, 0]) + back
    return out


def _skirt_items(st, p, R):
    sk = st.get('skirt')
    if not sk:
        return []
    fl = 0.5 * (p['leg_l'][0] + p['leg_r'][0])
    top, bot = float(sk.get('top', 2.15)), float(sk.get('bottom', 0.6))
    flare = float(sk.get('flare', 0.15))
    col = sk['color']
    M = R @ trans(0, HIP_Y, 0) @ rot_x(-fl * 0.92)
    out = []
    hh = top - bot
    mid = HIP_Y - bot
    feats = sk.get('pat', [])
    w = 2.06 + flare
    out.append(_box(M @ trans(0, (top - HIP_Y) - hh * 0.5, 0), (w, hh, 1.08 + flare * 0.6), col,
                    tex=_texture(st, 'skirt', (w, hh, 1.08 + flare * 0.6), feats + sk.get('hem', []))
                    if (feats or sk.get('hem')) else None))
    return out


def avatar_items(style, pose=None):
    st, p = _resolve(style, pose)
    return _build(st, p)


# ----------------------------------------------------------------- frozen (desat) / overheated (flush)
DESAT_AMT = 0.62               # saturation removed at desat=1 (62 %)
DESAT_GREY = (214, 216, 222)   # ... and blended this far toward a light plastic grey
DESAT_LIFT = 0.16
FLUSH_COL = (255, 92, 78)
_DESAT_CACHE = {}


def _desat_c(c, k):
    r, g, b = (float(v) for v in c[:3])
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    a, w = DESAT_AMT * k, DESAT_LIFT * k
    out = []
    for v, gr in zip((r, g, b), DESAT_GREY):
        v = v + (lum - v) * a
        out.append(int(round(max(0.0, min(255.0, v + (gr - v) * w)))))
    return tuple(out)


def _desat_img(img, k):
    a = np.asarray(img.convert('RGBA')).astype(np.float32)
    rgb = a[..., :3]
    lum = (rgb @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
    rgb = rgb + (lum - rgb) * (DESAT_AMT * k)
    rgb = rgb + (np.array(DESAT_GREY, np.float32) - rgb) * (DESAT_LIFT * k)
    a[..., :3] = np.clip(rgb, 0, 255)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def _desat_item(it, k):
    """Greyed copy of an avatar item (colour, box textures, quad image; texture keys extended)."""
    it = dict(it)
    if 'color' in it:
        it['color'] = _desat_c(it['color'], k)
    if it.get('tex') is not None and it.get('tex_key') is not None:
        key = ('desat', k, it['tex_key'])
        hit = _DESAT_CACHE.get(key)
        if hit is None:
            hit = {f: _desat_img(im, k) for f, im in it['tex'].items()}
            _DESAT_CACHE[key] = hit
        it['tex'], it['tex_key'] = hit, key
    if it.get('kind') == 'quad' and it.get('img') is not None and it.get('tex_key') is not None:
        key = ('desat', k, it['tex_key'])
        hit = _DESAT_CACHE.get(key)
        if hit is None:
            hit = _desat_img(it['img'], k)
            _DESAT_CACHE[key] = hit
        it['img'], it['tex_key'] = hit, key
    return it


def _flush_skin(skin, f):
    f = max(0.0, min(1.0, float(f or 0.0)))
    if f <= 0:
        return tuple(int(v) for v in skin[:3])
    k = 0.72 * f
    return tuple(int(round(s + (c - s) * k)) for s, c in zip(skin[:3], FLUSH_COL))


# ================================================================= Fog Horn (horror) body parts
FILL_EMIT = 0.42            # emit at fill=1 (flat extra light so faces read at night)
SOAK_DARK = 0.22            # colour darkening at soak=1 ...
SOAK_DESAT = 0.30           # ... saturation removed ...
SOAK_COOL = (150, 170, 190)  # ... and blended a little toward this cold grey-blue
SOAK_COOL_K = 0.12
NECK_W = 0.72
JAW_LEN = 2.3               # void mouth length at jaw=1 (head units) - reaches the collarbone with a normal neck
VOID = (4, 4, 8)
PRONG = (222, 226, 220)
_SOAK_CACHE = {}


def _soak_c(c, k):
    r, g, b = (float(v) for v in c[:3])
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    out = []
    for v, cc in zip((r, g, b), SOAK_COOL):
        v = v + (lum - v) * SOAK_DESAT * k
        v = v + (cc - v) * SOAK_COOL_K * k
        v *= 1 - SOAK_DARK * k
        out.append(int(round(max(0.0, min(255.0, v)))))
    return tuple(out)


def _soak_img(img, k):
    a = np.asarray(img.convert('RGBA')).astype(np.float32)
    rgb = a[..., :3]
    lum = (rgb @ np.array([0.299, 0.587, 0.114], np.float32))[..., None]
    rgb = rgb + (lum - rgb) * (SOAK_DESAT * k)
    rgb = rgb + (np.array(SOAK_COOL, np.float32) - rgb) * (SOAK_COOL_K * k)
    rgb = rgb * (1 - SOAK_DARK * k)
    a[..., :3] = np.clip(rgb, 0, 255)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def _soak_item(it, k):
    """Soaking-wet copy of an avatar item: darker, colder, less saturated (box textures too)."""
    it = dict(it)
    if it.get('wet_skip'):
        return it
    if 'color' in it:
        it['color'] = _soak_c(it['color'], k)
    if it.get('tex') is not None and it.get('tex_key') is not None:
        key = ('soak', k, it['tex_key'])
        hit = _SOAK_CACHE.get(key)
        if hit is None:
            hit = {f: _soak_img(im, k) for f, im in it['tex'].items()}
            _SOAK_CACHE[key] = hit
        it['tex'], it['tex_key'] = hit, key
    return it


def _drop_item(m, r, k):
    return {'kind': 'sphere', 'radius': r, 'color': (176, 206, 228), 'm': m, 'emit': 0.25 * k, 'cast': False,
            'wet_skip': True}


def _soak_drops(st, p, U, hm, k):
    """Static water beads hanging off a soaked avatar (fingertips, coat hem, chin, hair ends).
    Falling drips: horror.drips_items."""
    s = p['_s']
    out = []
    for side in ('l', 'r'):
        if side == 'l' and p.get('no_arm_l'):
            continue
        H = _arm_base(p, side)
        for dx in (-0.22, 0.2):
            out.append(_drop_item(H @ trans(dx, -_limb_len(p) - 0.06, 0.12), 0.07, k))
    for x in (-0.7, 0.1, 0.62):
        out.append(_drop_item(U @ trans(x, 1.9, 0.42), 0.075, k))
    out.append(_drop_item(hm @ trans(0.05, -0.68, 0.42), 0.07, k))
    for x in (-0.55, 0.55):
        out.append(_drop_item(hm @ trans(x, -0.72, 0.1), 0.06, k))
    return out


def _empty_sleeve_items(st, U):
    """No left arm: the empty sleeve folded up and pinned flat against the torso's left side + a shoulder stub."""
    sl = _shade(st['sleeve'], 0.9)
    out = [_box(U @ trans(-1.12, 3.72, 0), (0.36, 0.62, 0.9), st['sleeve']),                 # shoulder stub
           _box(U @ trans(-1.07, 2.95, 0.04), (0.16, 1.5, 0.62), sl),                      # flat folded sleeve
           _box(U @ trans(-1.1, 2.3, 0.04), (0.2, 0.22, 0.66), _shade(st['sleeve'], 0.75)),  # folded cuff
           _box(U @ trans(-1.19, 2.62, 0.2), (0.04, 0.42, 0.06), (196, 198, 204), bevel=False),  # safety pin
           {'kind': 'sphere', 'radius': 0.05, 'color': (196, 198, 204), 'm': U @ trans(-1.19, 2.84, 0.2)}]
    return out


def _neck_items(p, U, rise, col):
    """Neck column from the shoulders up to the (raised / rolled) head pivot; ridged when long."""
    hs = p.get('_hs', 1.0)
    w = NECK_W * hs
    top = NECK_Y + rise + 0.18
    bot = NECK_Y - 0.2
    N = U @ rot_y(p['head_yaw']) if p['head_yaw'] else U
    out = [dict(_box(N @ trans(0, (top + bot) / 2, 0), (w, top - bot, w), col), wet_skip=True)]
    if rise > 1.4:
        n = int(rise / 0.95)
        dk = _shade(col, 0.82)
        for i in range(1, n + 1):
            y = NECK_Y + rise * i / (n + 1)
            out.append(dict(_box(N @ trans(0, y, 0), (w * 1.1, 0.12, w * 1.1), dk, bevel=False), wet_skip=True))
    return out


def _scarf_items(sc, U):
    """Striped scarf wrapped round the base of the neck with one tail hanging down the front (torso-fixed:
    it stays on the shoulders when the neck stretches). sc = {'color', 'stripe'}."""
    c, k = sc['color'], sc.get('stripe', (200, 200, 200))
    out = [_box(U @ trans(0, 4.12, 0.02), (1.36, 0.42, 1.16), c)]
    for y in (4.02, 4.22):
        out.append(_box(U @ trans(0, y, 0.02), (1.38, 0.08, 1.18), k, bevel=False))
    T = U @ trans(-0.46, 3.98, 0.6) @ rot_z(-6) @ rot_x(8)
    out.append(_box(T @ trans(0, -0.68, 0), (0.48, 1.36, 0.14), c))
    for y in (-0.3, -0.62, -0.94):
        out.append(_box(T @ trans(0, y, 0), (0.5, 0.1, 0.16), k, bevel=False))
    for i, x in enumerate((-0.16, 0.0, 0.16)):
        out.append(_box(T @ trans(x, -1.44 - 0.03 * (i % 2), 0), (0.08, 0.18, 0.08), c, bevel=False))
    return out


def _jaw_items(hm, jaw, skin):
    """Unhinged jaw (head frame hm): a tall pitch-black void drops from under the eyes toward the chest,
    framed by stretched cheek strips, the chin block hinged at the bottom, pale wet finger-prongs inside."""
    out = []
    L = JAW_LEN * jaw
    yt = -0.06
    yb = yt - L
    zc = HEAD_R - 0.2
    out.append({'kind': 'box', 'size': (0.64, L + 0.02, 0.52), 'color': VOID, 'bevel': False, 'unlit': True,
                'm': hm @ trans(0, (yt + yb) / 2, zc + 0.02), 'wet_skip': True})
    for x in (-0.39, 0.39):                                                     # stretched cheek flesh
        out.append(dict(_box(hm @ trans(x, (yt + yb) / 2 - 0.02, zc - 0.02), (0.16, L + 0.06, 0.46), skin), wet_skip=True))
    out.append(dict(_box(hm @ trans(0, yb - 0.14, zc + 0.04 + 0.1 * jaw) @ rot_x(10 * jaw), (0.96, 0.3, 0.62), skin),
                    wet_skip=True))
    dk = _shade(skin, 0.7)
    out.append(_box(hm @ trans(0, yb + 0.03, zc + 0.3 + 0.1 * jaw), (0.6, 0.05, 0.06), dk, bevel=False))   # lip line
    if jaw > 0.2:
        fl = 0.62 * min(1.0, (jaw - 0.2) / 0.6) + 0.06
        for i, (x, yf, ang, rz) in enumerate(((-0.2, 0.62, 58, 14), (-0.08, 0.42, 74, 5), (0.04, 0.74, 66, -3),
                                              (0.15, 0.5, 80, -10), (0.22, 0.3, 62, -18))):
            base = hm @ trans(x, yt - L * yf, zc - 0.05) @ rot_z(rz) @ rot_x(ang)
            out.append(_box(base @ trans(0, fl / 2, 0), (0.085, fl, 0.085), PRONG))
            out.append(_box(base @ trans(0, fl * 0.62, 0.0) @ rot_x(-28) @ trans(0, fl * 0.3, 0),
                            (0.075, fl * 0.55, 0.075), PRONG))
            out.append({'kind': 'sphere', 'radius': 0.035, 'color': (190, 215, 235), 'emit': 0.3, 'cast': False,
                        'm': base @ trans(0.04, fl * 0.5, 0.05), 'wet_skip': True})
    return out


def _build(st, p):
    R = _root(p)
    U = R @ _upper(p)
    s = p['_s']
    glow = float(p.get('glow', 0.0) or 0.0)
    emit = 0.3 * glow
    items = []
    prop_ids = set()

    # legs (not affected by bend)
    pants_len = float(st.get('pants_len', 2.0))
    leg_feats = st.get('leg_pat', [])
    boots = p['boots']
    bare = st.get('feet') == 'bare'
    if p.get('barefoot'):
        bare, boots = True, None
    LL = _limb_len(p)
    dL = 0.0 if LL == 2.0 else LL - 2.0
    for side in ('l', 'r'):
        lm = _leg_m(p, side)
        if LL != 2.0:          # limb_stretch: long legs (texture stretched along the leg)
            if pants_len >= 2.0:
                tex = _texture(st, 'leg', (1, 2, 1), leg_feats) if leg_feats else None
                items.append(_box(lm @ trans(0, -LL / 2, 0), (1, LL, 1), st['pants'], tex=tex))
            else:
                L = pants_len
                items.append(_box(lm @ trans(0, -L / 2, 0), (1, L, 1), st['pants']))
                items.append(_box(lm @ trans(0, -(L + (LL - L) / 2), 0), (1, LL - L, 1), st['lower']))
        elif pants_len >= 2.0:
            tex = _texture(st, 'leg', (1, 2, 1), leg_feats) if leg_feats else None
            items.append(_box(lm @ trans(0, -1.0, 0), (1, 2, 1), st['pants'], tex=tex))
        else:
            L = pants_len
            items.append(_box(lm @ trans(0, -L / 2, 0), (1, L, 1), st['pants']))
            items.append(_box(lm @ trans(0, -(L + (2 - L) / 2), 0), (1, 2 - L, 1), st['lower']))
        if boots:
            items += boot_items(boots, lm @ trans(0, -LL, 0), side)
        elif bare:
            items.append(_box(lm @ trans(0, -1.8 - dL, 0.16), (1.02, 0.4, 1.2), st.get('skin', SKIN),
                              tex=_shoe_tex(st, 'bare')))
        else:
            items.append(_box(lm @ trans(0, -1.74 - dL, 0.2), (1.04, 0.48, 1.2), st['shoes'],
                              tex=_shoe_tex(st, st.get('shoe_kind', 'sneaker'))))
    items += _skirt_items(st, p, R)

    # torso
    tm = U @ trans(0, 3.0, 0)
    tfeats = st.get('torso_pat', [])
    items.append(_box(tm, (2, 2, 1), st['shirt'], tex=_texture(st, 'torso', (2, 2, 1), tfeats) if tfeats else None))
    if st.get('collar'):
        c = st['collar']
        items.append(_box(U @ trans(0, 3.86, 0.5), (0.9, 0.3, 0.08), c))
        items.append(_box(U @ trans(0, 2.75, 0.5), (0.42, 1.5, 0.05), c))
    if st.get('print'):
        from_print = _print_image(st['print'], st.get('print_color', (0, 0, 0)))
        items.append({'kind': 'quad', 'size': (1.5, 1.5), 'img': from_print, 'm': U @ trans(0, 3.0, 0.52),
                      'tex_key': ('print', st['print'], tuple(st.get('print_color', (0, 0, 0))))})
    if st.get('hood'):
        hc = st['hood']
        items.append(_box(U @ trans(0, 3.78, -0.66) @ rot_x(-14), (1.56, 0.72, 0.38), hc))
        items.append(_box(U @ trans(0, 4.12, -0.6) @ rot_x(-14), (1.2, 0.08, 0.2), _shade(hc, 0.6), bevel=False))
        items.append(_box(U @ trans(0, 4.06, 0.0), (1.5, 0.16, 1.06), hc))       # neck band
    if st.get('lapels_3d'):
        pass

    # arms + held props
    arm_feats = st.get('arm_pat', [])
    arm_tex = _texture(st, 'arm', (1, 2, 1), arm_feats, hand=True)
    for side in ('l', 'r'):
        if side == 'l' and p.get('no_arm_l'):
            items += _empty_sleeve_items(st, U)
            continue
        ab = _arm_base(p, side)
        if LL != 2.0:
            items.append(_box(ab @ trans(0, -LL / 2, 0), (1, LL, 1), st['sleeve'], tex=arm_tex))
        else:
            items.append(_box(ab @ trans(0, -1.0, 0), (1, 2, 1), st['sleeve'], tex=arm_tex))
        for i, sc in enumerate(st.get('stripes') or []):
            items.append(_box(ab @ trans(0, -1.24 - 0.2 * i, 0), (1.06, 0.12, 1.06), sc))
        if st.get('shoulder_pad'):
            items.append(_box(ab @ trans(0, -0.12, 0), (1.08, 0.24, 1.08), st['shoulder_pad']))
        prop = p.get('prop_' + side)
        if prop:
            pit = _held_prop(prop, hand_matrix(st, p, side))
            prop_ids.update(id(x) for x in pit)
            items.extend(pit)

    # backpack (+ straps)
    if p['backpack']:
        Mp = _pack_frame(p)
        items += backpack_items(Mp)
        for sx in (-0.55, 0.55):
            items.append(_box(U @ trans(sx, 3.12, 0.55), (0.3, 1.68, 0.1), PACK_DK))            # front straps
            items.append(_box(U @ trans(sx, 4.04, 0.0), (0.34, 0.1, 1.12), PACK_DK))            # over shoulder
            items.append(_box(U @ trans(sx, 2.4, 0.61), (0.24, 0.14, 0.06), (220, 220, 230)))   # buckle
            a = _pt(U, sx, 4.0, -0.52)
            b = _pt(Mp, sx, PACK_RIM - 0.1, -0.12)
            items.append(_seg_box(a, b, 0.3 * s, 0.08 * s, PACK_DK))
            a2 = _pt(U, sx * 1.1, 2.2, -0.52)
            b2 = _pt(Mp, sx * 1.2, -0.95, -0.15)
            items.append(_seg_box(a2, b2, 0.24 * s, 0.08 * s, PACK_DK))

    # head + face + hair
    hm = U @ _head_local(p)
    wet = bool(p['wet'])
    flush = _q(max(0.0, min(1.0, float(p.get('flush', 0.0) or 0.0))), 16)
    head_col = _flush_skin(st.get('skin', SKIN), flush)
    rise = _neck_rise(p)
    if rise > 0:
        items += _neck_items(p, U, rise, head_col)
    if st.get('scarf'):
        items += _scarf_items(st['scarf'], U)
    jaw = max(0.0, min(1.5, float(p.get('jaw', 0.0) or 0.0)))
    if jaw > 0:
        items += _jaw_items(hm, jaw, head_col)
    items.append({'kind': 'rcyl', 'radius': HEAD_R, 'height': HEAD_H, 'round': HEAD_ROUND, 'segments': 24,
                  'color': head_col, 'm': hm})
    shades = p['shades']
    blush = bool(p['blush']) or flush >= 0.35
    lashes = bool(st.get('lashes'))
    cheeks = tuple(st['cheeks']) if st.get('cheeks') else None
    bw = bool(p.get('blink_white'))
    frk = bool(st.get('freckles'))
    fimg = face_image(p['face'], blush, p['sweat'], head_col, p.get('look', (0, 0)), p.get('blink', 0.0),
                      p.get('mouth'), shades, st.get('glasses'), st.get('moustache'), lashes=lashes, cheeks=cheeks,
                      blink_white=bw, freckles=frk)
    fkey = (p['face'], blush, int(p['sweat']), tuple(head_col),
            (_q(p['look'][0], 4), _q(p['look'][1], 4)), _q(p.get('blink', 0) or 0, 8),
            None if p.get('mouth') is None else _q(p['mouth'], 8), shades, st.get('glasses'),
            tuple(st['moustache']) if st.get('moustache') else None)
    if lashes or cheeks:
        fkey = fkey + (lashes, cheeks)
    if bw or frk:
        fkey = fkey + ('bw', bw, 'frk', frk)
    items.extend(_face_items(fimg, fkey, hm, skin=head_col))
    hair = st.get('hair', {})
    hcol = tuple(int(v * 0.6) for v in hair.get('color', (90, 60, 40))) if wet else hair.get('color', (90, 60, 40))
    soak = _q(max(0.0, min(1.0, float(p.get('soak', 0.0) or 0.0))), 16)
    if soak > 0 and not wet:
        hcol = tuple(int(v * (1 - 0.35 * soak)) for v in hcol)
    for b in _hair_blocks(st, wet):
        bc = b.get('c') or hcol
        if b.get('k', 'box') == 'sphere':
            items.append({'kind': 'sphere', 'radius': b['r'], 'color': bc, 'm': hm @ trans(*b['p'])})
        else:
            items.append({'kind': 'box', 'size': b['s'], 'color': bc, 'bevel': True,
                          'm': hm @ trans(*b['p']) @ mat_trs((0, 0, 0), b.get('r', (0, 0, 0)))})
    if wet:
        for x in (-0.56, 0.56):
            items.append({'kind': 'sphere', 'radius': 0.09, 'color': (60, 150, 255), 'm': hm @ trans(x, -0.2, 0.25)})

    if glow > 0:
        for it in items:
            if it.get('kind') != 'quad':
                it['emit'] = max(float(it.get('emit', 0.0)), emit)
        c = _pt(U, 0, 2.9, -0.9)
        size = (7.5 + 2.0 * glow) * s
        items.append({'kind': 'quad', 'size': (size, size), 'img': _glow_img(), 'tex_key': ('avatar_glow',),
                      'm': trans(*c) @ rot_y(p['yaw']), 'billboard': True, 'blend': 'add', 'unlit': True,
                      'alpha': min(1.0, 0.85 * glow), 'cast': False, 'emit': 1.0})
    ds = _q(max(0.0, min(1.0, float(p.get('desat', 0.0) or 0.0))), 16)
    if ds > 0:
        items = [it if (id(it) in prop_ids or it.get('blend') == 'add') else _desat_item(it, ds) for it in items]
    if soak > 0:
        items = [it if (id(it) in prop_ids or it.get('blend') == 'add' or it.get('kind') in ('quad', 'rcyl'))
                 else _soak_item(it, soak) for it in items]
        items += _soak_drops(st, p, U, hm, soak)
    fill = max(0.0, min(1.0, float(p.get('fill', 0.0) or 0.0)))
    if fill > 0:
        fe = FILL_EMIT * fill
        out = []
        for it in items:
            if it.get('blend') != 'add':
                it = dict(it)
                it['emit'] = max(float(it.get('emit', 0.0) or 0.0), fe)
            out.append(it)
        items = out
    return items


def head_center(style, pose=None):
    st, p = _resolve(style, pose)
    return _pt(_root(p) @ _upper(p) @ _head_local(p), 0, 0, 0)


def head_top(style, pose=None):
    """World point just above the top-centre of the head, following all pose transforms and the hair."""
    st, p = _resolve(style, pose)
    top_local = _hair_top_local(st, bool(p['wet'])) + HEAD_TOP_GAP
    return _pt(_root(p) @ _upper(p) @ _head_local(p), 0, top_local, 0)


def hand_matrix(style, pose=None, side='r'):
    """Rigid 4x4 of the fist: origin = fist centre, +Y back up the arm toward the shoulder,
    +Z = character forward when the arm hangs, +X = Y x Z."""
    st, p = (style, pose) if (isinstance(pose, dict) and '_s' in pose) else _resolve(style, pose)
    return _rigid(_arm_base(p, side) @ trans(0, _fist_y(p), 0))


def foot_matrix(style, pose=None, side='r'):
    """Rigid 4x4 of the sole centre: +Y up the leg, +Z toes (forward when standing)."""
    st, p = _resolve(style, pose)
    return _rigid(_leg_m(p, side) @ trans(0, -_limb_len(p), 0))


def back_matrix(style, pose=None):
    """Rigid 4x4 at the centre of the torso's back surface; axes = upper-body axes (+Z forward)."""
    st, p = _resolve(style, pose)
    return _rigid(_root(p) @ _upper(p) @ trans(0, 3.0, -0.5))


def pack_top(style, pose=None):
    """Rigid 4x4 at the backpack's open top (rim level, PEEK_X toward the 'r' side), +Y up out of the pack,
    +Z = character forward. Follows pack_sag."""
    st, p = _resolve(style, pose)
    return _rigid(_pack_frame(p) @ trans(PEEK_X, PACK_RIM, -PACK_D / 2 - 0.02))


def ring_point(style, pose=None, side='r'):
    """World xyz of the rope ring on the outer side of a worn iron boot (or the outer ankle if gold/none)."""
    st, p = _resolve(style, pose)
    s = 1.0 if side != 'l' else -1.0
    m = _leg_m(p, side) @ trans(0, -_limb_len(p), 0)
    if p['boots'] == 'gold':
        return _pt(m, s * 0.9, 0.5, 0.1)
    return _pt(m, s * 0.74, 0.66, 0.0)


def hug_point(style, pose=None, size=2.2):
    """World xyz for the centre of a hugged object of the given size (use with hug_front)."""
    st, p = _resolve(style, pose)
    U = _root(p) @ _upper(p)
    return _pt(U, 0, 3.0, 0.5 + size * 0.5 + 0.05)


def overhead_point(style, pose=None, size=2.2):
    """World xyz for the centre of an object held overhead between both fists (use with hoist_overhead)."""
    st, p = _resolve(style, pose)
    a = np.array(_pt(_arm_base(p, 'l'), 0, _fist_y(p) - 0.2, 0))
    b = np.array(_pt(_arm_base(p, 'r'), 0, _fist_y(p) - 0.2, 0))
    c = (a + b) / 2
    up = (_root(p) @ _upper(p))[:3, 1]
    up = up / np.linalg.norm(up)
    c = c + up * (size * 0.5 - 0.2) * p['_s']
    return float(c[0]), float(c[1]), float(c[2])


# ----------------------------------------------------------------- printed graphics (legacy)
_PRINT_CACHE = {}


def _print_image(kind, color):
    key = (kind, tuple(color))
    if key in _PRINT_CACHE:
        return _PRINT_CACHE[key]
    S = 512
    img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if kind == 'lightning':
        pts = [(300, 40), (150, 290), (250, 290), (190, 480), (370, 210), (270, 210), (340, 40)]
        d.polygon(pts, fill=tuple(color) + (255,))
    img = img.resize((256, 256), Image.LANCZOS)
    _PRINT_CACHE[key] = img
    return img


# ----------------------------------------------------------------- pose helpers
# Convention: arm (fwd, side). fwd 0 = hanging, 90 = straight forward, 180 = straight up.
# side > 0 = outward for both arms, side < 0 = inward (across the chest).
def _with(pose, **kw):
    p = dict(pose or {})
    p.update(kw)
    return p


def clutch_chest(pose=None):
    """Both forearms forward and angled inward so the hands meet at the chest."""
    return _with(pose, arm_l=(70, -35), arm_r=(70, -35))


def point_up(pose=None, k=1.0):
    """Right arm raised: k=0 hanging, k=1 straight up (fwd 180)."""
    return _with(pose, arm_r=(180.0 * float(k), 0.0))


SIT_LIFT = -1.35  # tuned: lowest leg point (hip - 0.5) sits 0.15 above the floor (no z-fighting)


def sit_cross(pose=None):
    """Sitting on the floor with legs spread forward (~25 deg outward). Hips are lowered
    so the thighs and shins rest above the floor plane (no legs under the floor)."""
    return _with(pose, leg_l=(90, 25), leg_r=(90, 25), lift=SIT_LIFT)


def arms_crossed(pose=None):
    """Rigid arms angled across the chest so the fists overlap in front: reads as crossed arms."""
    return _with(pose, arm_l=(62, -48), arm_r=(54, -40))


def shrug(pose=None, k=1.0):
    """Small shrug: both arms out ~25 deg to the sides and slightly forward, head tilted."""
    return _with(pose, arm_l=(14 * k, 26 * k), arm_r=(14 * k, 26 * k), head_pitch=-4 * k, roll=0)


def wave(pose=None, t=0.0, side='r', speed=2.2):
    """One arm raised high and waving side to side (about 2 waves per second)."""
    sw = 22 * math.sin(2 * math.pi * speed * t)
    kw = {'arm_' + side: (160, 18 + sw)}
    return _with(pose, **kw)


def float_idle(pose=None, t=0.0):
    """Gentle hover: bob 0.15 at 0.5 Hz, slight roll sway, relaxed dangling limbs."""
    ph = 2 * math.pi * 0.5 * t
    base = dict(pose or {})
    return _with(base, lift=float(base.get('lift', 0.0)) + 0.15 * math.sin(ph),
                 roll=float(base.get('roll', 0.0)) + 3.0 * math.sin(ph * 0.7 + 1.0),
                 arm_l=(8 + 4 * math.sin(ph + 0.5), 14), arm_r=(6 + 4 * math.sin(ph + 1.7), 14),
                 leg_l=(6 + 5 * math.sin(ph + 0.3), 4), leg_r=(-4 + 5 * math.sin(ph + 2.0), 4))


def rocket_up(pose=None, t=0.0, fist=True):
    """Blasting upward: one fist punched straight up (fist=True) or both arms pinned back; legs trailing
    together with a small flutter, slight wobble."""
    w = math.sin(2 * math.pi * 3.0 * t)
    base = dict(pose or {})
    kw = dict(leg_l=(-8 + 4 * w, 4), leg_r=(-14 - 4 * w, 4), roll=float(base.get('roll', 0.0)) + 3 * w,
              pitch=float(base.get('pitch', 0.0)) - 4)
    if fist:
        kw.update(arm_r=(178, 4), arm_l=(-30, 16))
    else:
        kw.update(arm_r=(-38, 20), arm_l=(-38, 20))
    return _with(base, **kw)


def flail(pose=None, t=0.0, speed=1.6):
    """Panicked windmilling arms (opposite phase) and bicycling legs."""
    a = 2 * math.pi * speed * t
    return _with(pose, arm_r=(90 + 85 * math.sin(a), 30 + 20 * math.cos(a)),
                 arm_l=(90 + 85 * math.sin(a + math.pi), 30 + 20 * math.cos(a + 1.0)),
                 leg_r=(28 * math.sin(a * 1.3), 10), leg_l=(28 * math.sin(a * 1.3 + math.pi), 10),
                 head_yaw=8 * math.sin(a * 0.9), roll=6 * math.sin(a * 0.5))


def lie_back(pose=None):
    """Flat on the back on the surface at pos (face up, feet toward +Z of yaw). Auto-grounded."""
    return _with(pose, pitch=-90, roll=0, arm_l=(0, 24), arm_r=(0, 24), leg_l=(0, 8), leg_r=(0, 8),
                 bend=0, head_pitch=0, ground=True)


def belly_flop(pose=None):
    """Flat on the belly (face down) with arms spread forward-out. Auto-grounded."""
    return _with(pose, pitch=90, roll=0, arm_l=(150, 30), arm_r=(150, 30), leg_l=(0, 10), leg_r=(0, 10),
                 head_pitch=-30, bend=0, ground=True)


def sit_ground(pose=None):
    """Hips on the ground, both legs straight forward, hands resting slightly back. Auto-grounded."""
    return _with(pose, leg_l=(90, 6), leg_r=(90, 6), arm_l=(-18, 14), arm_r=(-18, 14), pitch=0, ground=True)


def run(pose=None, t=0.0, speed=1.6):
    """Run cycle: legs +-40, arms opposite +-45, slight forward lean and bounce."""
    a = 2 * math.pi * speed * t
    base = dict(pose or {})
    return _with(base, leg_l=(40 * math.sin(a), 0), leg_r=(-40 * math.sin(a), 0),
                 arm_l=(-45 * math.sin(a), 6), arm_r=(45 * math.sin(a), 6), bend=8,
                 lift=float(base.get('lift', 0.0)) + 0.12 * abs(math.sin(a)))


def kick_boots(pose=None, t=0.0, speed=2.0):
    """Alternating high kicks (kicking off boots): one leg flicks forward-up while the other stands."""
    a = 2 * math.pi * speed * t
    k = max(0.0, math.sin(a))
    k2 = max(0.0, -math.sin(a))
    return _with(pose, leg_r=(70 * k, 0), leg_l=(70 * k2, 0), arm_l=(30 * k, 30), arm_r=(30 * k2, 30),
                 bend=-6)


def hug_front(pose=None):
    """Both arms straight forward and slightly inward to hold a big (~2.2) object against the chest.
    Object centre: hug_point(style, pose, size)."""
    return _with(pose, arm_l=(78, -6), arm_r=(78, -6))


def hoist_overhead(pose=None):
    """Both arms straight up, slightly outward, to hold an object above the head (overhead_point)."""
    return _with(pose, arm_l=(172, 12), arm_r=(172, 12), head_pitch=-12)


# ================================================================= social-battery film: landmarks + pose helpers
PLANK_C = 2.7      # body-frame height of the body's middle (pivot used by plank/carry: pos = body centre)
SEAT_Y = HIP_Y - 0.5   # body-frame height of the thigh underside when the legs are swung forward (sit)


def head_peak(style, pose=None, gap=HEAD_TOP_GAP):
    """World xyz straight ABOVE the head centre at the height of the highest head/hair point (+gap).
    Same as head_top for an upright head; for lying / tipped / carried bodies it is the natural badge
    anchor (head_top follows the head's own up axis, which is horizontal there)."""
    st, p = _resolve(style, pose)
    hm = _root(p) @ _upper(p) @ _head_local(p)
    pts = _box_corners(hm, (2 * HEAD_R, HEAD_H, 2 * HEAD_R))
    for b in _hair_blocks(st, bool(p['wet'])):
        if b.get('k', 'box') == 'sphere':
            c = hm @ np.array(list(b['p']) + [1.0])
            pts.append(c + np.array([0, b['r'] * p['_s'] * p['_hs'], 0, 0]))
        else:
            pts += _box_corners(hm @ trans(*b['p']) @ mat_trs((0, 0, 0), b.get('r', (0, 0, 0))), b['s'])
    top = max(float(v[1]) for v in pts)
    c = _pt(hm, 0, 0, 0)
    return c[0], top + gap * p['_s'], c[2]


def _arm_aim(side, target):
    """(fwd, side) angles that point the arm of `side` from its shoulder toward target (upper-body frame,
    unscaled body units: x 'r'+, y up, z forward). The arm is rigid: the fist ends 1.8 from the shoulder."""
    sign = -1.0 if side == 'l' else 1.0
    d = np.array(target, float) - np.array((1.5 * sign, NECK_Y, 0.0))
    d /= (np.linalg.norm(d) + 1e-12)
    sd = math.degrees(math.asin(max(-1.0, min(1.0, sign * d[0]))))
    f = math.degrees(math.atan2(d[2], -d[1]))
    return (f, sd)


def _keep(pose, **kw):
    """Like _with, but keys already present in pose win (used for faces / props a helper only suggests)."""
    p = dict(kw)
    p.update(pose or {})
    return p


def freeze(pose=None, k=1.0, mouth=None):
    """0 % FROZEN look on top of any pose: face 'off' (grey power-off dots), desat k. The body pose is untouched
    (freeze whatever pose the character had). mouth > 0 keeps the mouth open mid-word."""
    kw = dict(face='off', desat=float(k))
    if mouth is not None:
        kw['mouth'] = mouth
    return _with(pose, **kw)


def frozen_wave(pose=None, side='r', frozen=True, mouth=0.45):
    """Mid-wave arm stuck half-raised (fwd 128, out 24), other arm hanging, leaning slightly forward, head
    tipped a touch: the 'Hey Maya, sorry I'm-' statue. frozen=True also applies freeze() (face 'off',
    desat 1, mouth open mid-word)."""
    o = 'l' if side == 'r' else 'r'
    p = _with(pose, pitch=float((pose or {}).get('pitch', 0.0)) + 5.0, bend=4,
              head_pitch=-4, head_yaw=0, leg_l=(0, 2), leg_r=(0, 2),
              **{'arm_' + side: (128, 24), 'arm_' + o: (6, 6)})
    return freeze(p, 1.0, mouth) if frozen else p


def plank(pose=None, pitch=90, roll=0, y=None, center=None):
    """Rigid straight body: arms flat at the sides, legs straight together, no bend, head straight.
    pitch +90 = horizontal FACE DOWN (head toward the yaw direction), -90 = FACE UP (head toward -yaw dir),
    0 = standing statue. roll tips it sideways about its own long axis.
      center=(x,y,z): pivot at the body's middle (PLANK_C) and pos = that world point (use for carrying).
      y=h:            pivot at the body's middle, pos x/z = body centre, lowest point rests on height h.
      neither:        rotates about the feet at pos (a statue toppling over as one rigid piece)."""
    kw = dict(pitch=float(pitch), roll=float(roll), bend=0.0, head_pitch=0.0, head_yaw=0.0,
              arm_l=(0.0, 3.0), arm_r=(0.0, 3.0), leg_l=(0.0, 0.0), leg_r=(0.0, 0.0), squash=1.0)
    if center is not None:
        kw.update(pivot=(0.0, PLANK_C, 0.0), pos=tuple(float(v) for v in center), ground=False)
    elif y is not None:
        px, _py, pz = (pose or {}).get('pos', (0.0, 0.0, 0.0))
        kw.update(pivot=(0.0, PLANK_C, 0.0), pos=(float(px), float(y), float(pz)), ground=True)
    return _with(pose, **kw)


def walk(pose=None, t=0.0, speed=1.1, amp=1.0):
    """Relaxed walk cycle: legs +-28, arms opposite +-22, small bounce (speed = strides per second)."""
    a = 2 * math.pi * speed * t
    base = dict(pose or {})
    return _with(base, leg_l=(28 * amp * math.sin(a), 0), leg_r=(-28 * amp * math.sin(a), 0),
                 arm_l=(-22 * amp * math.sin(a), 5), arm_r=(22 * amp * math.sin(a), 5),
                 lift=float(base.get('lift', 0.0)) + 0.07 * amp * abs(math.sin(a)))


def carry_plank(pos, yaw=0.0, t=0.0, style_a='carry1', style_b='carry2', plank_style='blondie',
                face_up=True, head_first=True, walk_speed=1.1, walking=True, plank_pose=None):
    """Two movers carrying a rigid frozen kid like a plank / a couch.
    pos = floor point under the middle of the carried body; both carriers face yaw (the walk direction)
    and walk in step (opposite phase). a = carrier at the HEAD end, b = carrier at the FEET end.
    head_first=True: the head end leads (carrier a in front, arms swung back; b behind, arms forward).
    The plank rests on the carriers' fists (about waist / underarm height, body centre ~3.3 above the floor),
    face up (face_up=True) and stiff. Returns (pose_a, pose_b, pose_plank) - render with
    avatar_items(style_a, pose_a), avatar_items(style_b, pose_b), avatar_items(plank_style, pose_plank).
    plank_pose: extra keys for the carried kid (default: freeze()). Move pos along (sin yaw, 0, cos yaw)
    at about 1.25 * walk_speed units/s for matching footfalls."""
    d = np.array([math.sin(math.radians(yaw)), 0.0, math.cos(math.radians(yaw))])
    x0 = np.array([float(pos[0]), float(pos[1]), float(pos[2])])
    a_ph = 2 * math.pi * walk_speed * t
    sgn = 1.0 if head_first else -1.0
    lead = dict(arm_l=(-38, -16), arm_r=(-38, -16))      # arms swung back, slightly inward
    trail = dict(arm_l=(44, -16), arm_r=(44, -16))       # arms forward, slightly inward
    REACH = 3.75                                          # carrier root distance from the body centre

    def mover(sty, sgn_pos, arms, phase):
        q = dict(pos=tuple(x0 + d * sgn_pos * REACH), yaw=float(yaw), face='smile_big')
        if walking:
            q = walk(q, t + phase, walk_speed, 0.85)
        q.update(arms)
        return q
    pa = mover(style_a, sgn, lead if head_first else trail, 0.0)
    pb = mover(style_b, -sgn, trail if head_first else lead, 0.5 / max(walk_speed, 1e-6))
    fists = [np.array(hand_matrix(s, q, sd)[:3, 3]) for s, q in ((style_a, pa), (style_b, pb)) for sd in 'lr']
    fy = float(np.mean([f[1] for f in fists]))
    c = x0.copy()
    c[1] = fy + 0.78          # fist half-depth (~0.3) + torso half-depth (0.5), sunk a hair into the grip
    head_dir = d * sgn       # where the head points
    pyaw = math.degrees(math.atan2(head_dir[0], head_dir[2]))
    if face_up:
        pk = plank(None, pitch=-90, center=tuple(c))
        pk['yaw'] = pyaw + 180.0
    else:
        pk = plank(None, pitch=90, center=tuple(c))
        pk['yaw'] = pyaw
    pk = freeze(pk, 1.0) if plank_pose is None else _with(pk, **plank_pose)
    return pa, pb, pk


def crawl(pose=None, t=0.0, speed=1.1):
    """Prone army crawl: belly on the floor (auto-grounded at pos y), head lifted so the face looks ahead,
    arms reaching forward in alternation, legs frog-kicking in alternation. Travels head-first along the
    yaw direction (sin yaw, 0, cos yaw); move pos ~0.9 * speed units/s. The face is readable from a low
    camera in front (e.g. eye height 0.6-1.2, a few units ahead of the head)."""
    a = 2 * math.pi * speed * t
    s, c = math.sin(a), math.cos(a)
    return _with(pose, pitch=90.0, roll=5.0 * s, bend=0.0, head_pitch=-64.0, head_yaw=6.0 * s,
                 arm_l=(170 + 8 * s, 16 + 22 * max(0.0, -s)), arm_r=(170 - 8 * s, 16 + 22 * max(0.0, s)),
                 leg_l=(-4 - 6 * max(0.0, -c), 10 + 16 * max(0.0, s)), leg_r=(-4 - 6 * max(0.0, c), 10 + 16 * max(0.0, -s)),
                 ground=True)


def crouch(pose=None, k=1.0):
    """Low sneaky huddle: legs split front/back (rigid R6 lunge) so the hips drop, upper body hunched forward,
    head up, arms tucked in front. k 0..1 blends from standing. Auto-grounded (feet on pos y)."""
    k = float(k)
    return _with(pose, leg_l=(46 * k, 8 * k), leg_r=(-40 * k, 8 * k), bend=34 * k, head_pitch=-26 * k,
                 arm_l=(42 * k, -22 * k), arm_r=(36 * k, -18 * k), ground=True)


def sit(pose=None, seat_y=1.6):
    """Seated on a bench / ledge whose top is at world height seat_y: thighs on the seat, legs straight
    forward (R6 sit), hands resting beside the thighs, upright. pos x/z = the point on the seat under the
    middle of the hips (the bottom spans +-0.5 around it, legs reach ~2.6 forward along yaw). Exact and
    stable (no auto-ground), honours style scale. Combine freely with arms/head/face keys afterwards."""
    px, _py, pz = (pose or {}).get('pos', (0.0, 0.0, 0.0))
    return _with(pose, leg_l=(90, 3), leg_r=(90, 3), arm_l=(22, 4), arm_r=(22, 4), bend=0.0,
                 pitch=0.0, roll=0.0, pivot=(0.0, SEAT_Y, 0.0), pos=(float(px), float(seat_y) + 0.02, float(pz)),
                 ground=False)


def tip_over(pose=None, k=0.0, seat_y=1.6, side='r'):
    """A seated person goes rigid and tips sideways (toward `side`, 'r' = +X side) onto the bench seat.
    k=0 is exactly sit(pose, seat_y); k=1 lies on the side along the bench, legs still sticking straight
    out forward over the front edge (a toppled action figure). Rotation = 90*k about the outer-bottom edge of
    the thigh, then auto-grounded on seat_y (the body ends resting on its shoulder/arm). Ease k yourself
    (k = u*u for a falling feel, a small overshoot/bounce on landing reads well). The bench must extend
    ~4.6 units to that side of the seat point."""
    k = max(0.0, min(1.0, float(k)))
    s = 1.0 if side == 'r' else -1.0
    base = sit(pose, seat_y)
    px, py, pz = base['pos']
    yaw = math.radians(float(base.get('yaw', 0.0)))
    off = (s * 1.0 * math.cos(yaw), -s * 1.0 * math.sin(yaw))       # body +X in world (yaw about Y)
    return _with(base, roll=-s * 90.0 * k, pivot=(s * 1.0, SEAT_Y, 0.0),
                 pos=(px + off[0], float(seat_y), pz + off[1]), ground=True)


def hide_face(pose=None):
    """Both fists clamped over the face (eyes covered), head ducked a little, shoulders hunched."""
    return _with(pose, arm_l=_arm_aim('l', (-0.34, 4.66, 1.6)), arm_r=_arm_aim('r', (0.34, 4.66, 1.6)),
                 head_pitch=8, bend=8)


def cup_shout(pose=None, side='r'):
    """One fist cupped beside the mouth, the other arm flung out a little, leaning back to yell.
    Suggests face 'yell' (an explicit pose['face'] wins)."""
    s = 1.0 if side == 'r' else -1.0
    o = 'l' if side == 'r' else 'r'
    return _keep(_with(pose, bend=-8, head_pitch=-10, **{'arm_' + side: _arm_aim(side, (s * 1.12, 4.36, 1.6)),
                                                         'arm_' + o: (24, 26)}), face='yell')


def point_at(pose=None, side='r', yaw=0.0, pitch=0.0):
    """Stiff arm pointing. yaw = direction relative to the body (+ toward the 'r' side, 0 = straight ahead),
    pitch + = up. The head turns part-way toward the point."""
    s = 1.0 if side == 'r' else -1.0
    yr, pr = math.radians(yaw), math.radians(pitch)
    dvec = np.array([math.sin(yr) * math.cos(pr), math.sin(pr), math.cos(yr) * math.cos(pr)])
    tgt = np.array((1.5 * s, NECK_Y, 0.0)) + dvec * 3.0
    return _with(pose, head_yaw=0.55 * float(yaw), head_pitch=-0.35 * float(pitch),
                 **{'arm_' + side: _arm_aim(side, tgt)})


def clap(pose=None, t=0.0, rate=2.2, sway=1.0):
    """Clapping loop (rate claps per second): stiff arms forward, fists slap together in front of the chest
    (contact when |sin(pi*rate*t)| = 0), small happy body sway. Pair with face 'sing' / 'laugh' / 'smile_big'."""
    o = abs(math.sin(math.pi * rate * t)) ** 0.7
    sw = math.sin(math.pi * rate * t * 0.5)
    base = dict(pose or {})
    return _with(base, arm_l=(74 + 8 * o, -34 + 30 * o), arm_r=(74 + 8 * o, -34 + 30 * o),
                 roll=float(base.get('roll', 0.0)) + 2.5 * sway * sw, head_pitch=-4,
                 lift=float(base.get('lift', 0.0)) + 0.05 * (1 - o))


def sneak(pose=None, t=0.0, speed=0.8):
    """Exaggerated cartoon tiptoe: one stiff leg lifts high forward while the other stands, hunched forward,
    both arms raised in front like paws, head scanning left/right. Move pos ~0.9 * speed units/s."""
    a = 2 * math.pi * speed * t
    s = math.sin(a)
    base = dict(pose or {})
    return _with(base, leg_l=(40 * max(0.0, s), 4), leg_r=(40 * max(0.0, -s), 4), bend=18,
                 arm_l=(96 + 10 * s, -14), arm_r=(96 - 10 * s, -14), head_pitch=-10,
                 head_yaw=24 * math.sin(a * 0.5), lift=float(base.get('lift', 0.0)) + 0.1 * abs(s))


def skid(pose=None, k=1.0):
    """Braking skid: leaning back hard, front ('r') leg braced forward, arms thrown forward/out for balance.
    k 0..1 blends from standing. Auto-grounded."""
    k = float(k)
    return _with(pose, pitch=-18 * k, leg_r=(38 * k, 4 * k), leg_l=(-6 * k, 4 * k), bend=-6 * k,
                 arm_l=(104 * k, 36 * k), arm_r=(96 * k, 30 * k), head_pitch=6 * k, ground=True)


def hold_phone(pose=None, side='r', prop=True):
    """Arm raised so the fist holds a phone up in front of the face, head tipped down to read it.
    prop=True adds {'name':'phone'} in that hand unless pose already has prop_<side>."""
    s = 1.0 if side == 'r' else -1.0
    p = _with(pose, head_pitch=26, **{'arm_' + side: _arm_aim(side, (s * 0.35, 2.9, 2.7))})
    if prop and not (pose or {}).get('prop_' + side):
        p['prop_' + side] = {'name': 'phone', 'rot': (0, 90, 0), 'offset': (0, 0, 0.0)}
    return p


def back_to_wall(pose=None, side='r'):
    """Flattened against a wall behind the character (-Z): arms spread out flat against it, heels together,
    chin up, head turned sideways to peek toward `side` ('r' = +X). Put pos 0.55 in front of the wall."""
    hy = 72.0 if side == 'r' else -72.0
    return _with(pose, arm_l=(-6, 40), arm_r=(-6, 40), leg_l=(0, 3), leg_r=(0, 3), pitch=-2, bend=-3,
                 head_yaw=hy, head_pitch=-6)
