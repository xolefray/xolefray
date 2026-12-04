"""critters.py - Milo's dog, the toy car (with a driver seat), helmet birds + the falling-bird gag, helmet crate.

CONTRACT (names fixed by briefs/BRIEF.md)
    dog_items(pose) -> [items]            ~32-38 items
    dog_head(pose)  -> (x,y,z)            world point just above the top of the head (spinner / overlay anchor)
    dog_collar(pose) -> (x,y,z)           (extra) world point on the collar front (the leash clips on here)
    dog_frozen(pose=None) -> pose         (extra) the S16 "frozen in Low Power Mode" preset (merge your pos/yaw)
    leash(a, b, sag=0.35) -> [items]      (extra) thin red leash (props.rope) from a hand to the collar
    DOG                                   sizes / local landmarks (see below)

    car_items(pos, yaw=0, roll=0.0, pitch=0.0, color=(226,48,48), t=0.0, spin=0.0) -> [items]   ~60 items
    car_driver_pose(pos, yaw=0, roll=0.0, pitch=0.0, wave=None, t=0.0, head_yaw=0.0, **extra) -> avatar pose
    car_rest_y(roll=0.0, pitch=0.0) -> height of the car's pivot above the ground for that roll/pitch
    car_matrix(pos, yaw=0, roll=0.0, pitch=0.0) -> 4x4 car local -> world (ground contact solved)
    car_point(pos, yaw, roll, pitch, local_xyz) -> world xyz of a car-local point (e.g. CAR['window'])
    car_window_cam(pos, yaw=0, roll=0, pitch=0, dist=7.5, ahead=2.6, up=0.3, fov=36) -> cam looking in through
                                          the open driver window at any roll (the deadpan close-up)
    CAR                                   sizes / local landmarks (see below)

    helmet_bird(pos, rot=(0,0,0), t=0.0, flap=None, helmet=True, scale=1.0, squash=1.0, dizzy=0.0, **kw)
                                          props 'bird' + tiny white bike helmet. 25 items (+3 with dizzy)
    bird_drop(t, start, ground_y=0.08, seed=0, helmet=False, yaw=0.0, vel=(0,0,0), g=G_DROP, scale=1.0)
                                          -> dict(pos, rot, flap, squash, dizzy, landed, phase, kw)
    bird_drop_time(start, ground_y=0.08, g=G_DROP) -> seconds after t=0 when it first hits the ground
    drop_items(t, start, ground_y=0.08, seed=0, helmet=False, scale=1.0, **kw) -> [items]   (convenience)
    helmet(m=None, pos=None, rot=(0,0,0), scale=1.0, accent=None, straps=True) -> [items]   8 items
    helmet_crate(pos, yaw=0, n=12, hscale=2.0, seed=0) -> [items]

UNITS: Y up, 1 unit ~ 1 stud, avatar 5.2 tall, yaw 0 faces +Z. Everything is a pure function of its inputs.

=================================================================== MILO'S DOG
LOCAL FRAME: origin = ground point under the middle of the body; +Z = the dog's forward (nose); +Y up.
    Body 1.12 wide x 0.9 tall x 1.75 long (y 0.83..1.73). Head 1.0 x 0.86 x 0.86, head top y ~2.27, ears to
    ~2.3; nose tip z ~1.75, tail tip z ~ -1.25: overall ~3.0 long, ~2.3 tall, ~1.2 wide. Standing next to Milo
    (5.2) the head top sits a little above his hip line (y 2.0): knee-to-hip high.
POSE KEYS (all optional)
    pos (x,y,z) ground point;  yaw / pitch / roll (deg, engine order, about the ground point);  scale=1.0
    walk=None|phase   trot cycle in cycles (diagonal pairs). One cycle advances DOG['stride'] = 1.25 units:
                      move pos forward by stride * d(phase) so the paws do not skate (~2 cycles/s = brisk trot).
    bark=0..1         mouth opens (jaw drops ~34 deg), head throws up, body jolts back + front lifts, ears perk
    wag=phase         tail wag (cycles; ~3-4 cycles/s happy). The tail holds the pose of that phase when frozen.
    sit=0..1          rump down, hind legs folded forward, front legs straight (0 stand .. 1 sitting)
    paw=0..1          the dog's +X front paw lifts forward (1 = held up, horizontal-ish)
    head_yaw (+ toward +X), head_pitch (+ = nose down)   blink=0..1   tongue=0..1 (happy pant, tongue out)
    frozen=False      Low Power Mode freeze: blank flat grey 'loading' disc eyes, no blink, tongue hidden.
                      Rigidity is yours: keep every key constant while frozen (dog_frozen() gives the S16 pose:
                      mid-bark, mouth open, paw up, tail stuck mid-wag).
    desat=0..1        optional grey-plastic tint (0 = full colour)
    color / color2    optional main brown / dark-brown ear colours
RECIPES
    beside Milo:  A.avatar_items('milo', {'pos': (0,0,0)}) + dog_items({'pos': (2.6, 0, 0.6), 'yaw': -20})
                  camera e.g. {'pos': (1.6, 2.4, 11), 'target': (1.4, 2.2, 0), 'fov': 40} (both full figure)
    frozen close-up: dog_items(dog_frozen({'pos': P, 'yaw': Y})); spinner overlay at project(cam, dog_head(..))
                  moved up ~60 px. Cam ~ 6.5 from the dog at head height looking slightly down reads at 1080.
    walked on a leash: hand = A.hand_matrix(st, pose, 'r')[:3, 3]; leash(hand, dog_collar(dog_pose))

=================================================================== THE CAR
LOCAL FRAME (roll = pitch = 0): origin = ground point under the middle of the car; +Z = forward (headlights),
    +Y up, +X = DRIVER side (open window). 4.9 wide (5.5 over the wheels/mirrors) x 8.6 long over the bumpers
    x 5.75 tall. Wheels r = CAR['wheel_r'] = 1.0 at x +-2.35, z +-2.55. Beltline (window sill) y 3.02, roof
    underside 5.36. Open driver window: z -2.7 .. 1.4, y 3.02 .. 5.36 on the +X side (no glass; the glass is
    rolled down into the door). Other windows are pale tinted see-through glass.
ROLL / PITCH: the body rotates about its middle (0, CAR['pivot_y'], 0) and is lifted so its lowest point
    (tyres, mirrors, roof...) rests exactly on pos y: car_rest_y(roll, pitch) is that lift. roll +90 = lying on
    its passenger side with the driver window facing the SKY; roll -90 = on the driver side (window hidden);
    roll 180 = on its roof (driver hangs upside down, window still on the side +X). Rolling the car through
    0 -> 360 makes the pivot rise and fall like a tumbling block, so pos stays on the ground the whole time.
    For a 'rolls sideways' move, translate pos along the car's -X (for increasing roll) about 1.4 units per
    45 deg of roll (the half-perimeter of the body section) so it looks like it tumbles instead of skidding.
spin = wheel rotation in degrees (forward rolling: spin = distance / wheel_r in radians -> degrees).
t = seconds: tiny idle jiggle of the antenna-free body is NOT applied (keeps the deadpan shots dead still).
DRIVER: car_driver_pose(...) -> pose dict for avatar.avatar_items(style, pose); seated on the driver seat
    (CAR['seat']), follows the car's roll/pitch rigidly (uses the avatar 'pivot' key), boots off, left fist
    on the wheel, right ('r' = +X = window side) arm out of the window. wave=None -> a small sad wave driven
    by t; wave=0..1 sets it by hand; wave=False keeps the arm on the sill (no wave).
    head_yaw: + turns the face toward the window (+X). 50..75 makes the face read in a window-side close-up.
    Extra kwargs (face, blink, look, mouth...) are merged into the pose.
    RECIPE: items = car_items(P, Y, roll=R) + A.avatar_items('steve', car_driver_pose(P, Y, roll=R, t=t,
            head_yaw=60, face='deadpan'))
    DEADPAN CLOSE-UP on its roof (roll 180): cam = car_window_cam(P, Y, 180) with head_yaw ~60 -> the upside-down
    face sits mid-frame ~250 px tall at 1080x1920, the waving arm sticks out behind it (final_car_closeup_1080.png).
    The wave arm goes out of the window BACKWARD (toward the rear) on purpose: any forward/upward wave covers the
    face from a front-3/4 window camera.

=================================================================== HELMET BIRDS
helmet_bird: pos = the bird's feet (props 'bird' origin), rot = (yaw, pitch, roll), beak toward +Z.
    flap = phase|None (None = perched, wings folded), helmet=True adds the tiny white bicycle helmet with a
    chin strap, squash = y scale about the feet (volume kept; 0.55 = flattened by a bonk), dizzy 0..1 = little
    yellow stars orbiting over the head (t animates them). **kw go to props 'bird' (look, tilt, hop, color,
    perched) plus accent=(r,g,b) for the helmet stripe. The bird is ~0.55 long at scale 1: use scale 2..3 in
    mediums so it reads (the helmet scales with it).
bird_drop(t, start, ...) is the S08 gag as a pure function of t (seconds relative to the cue `s08_drop`):
    t < 0      flying: wings beating (4 beats/s), gentle bob; pos = start + vel * t (vel = flight velocity).
    0..0.07    STALL: wings snap rigid up, it hangs in the air (cartoon beat).
    then       drops straight down like a rock (g = G_DROP = 70 u/s^2, slight tumble, no sideways drift)
    landed     BONK at bird_drop_time(): squash 0.55, one small bounce (0.25 * scale high; helmet: 0.9 * scale and
               it comes down upright and sits up pleased, chest out, head cocked), then sits dazed (dizzy -> 1,
               head lolling) -- the helmeted one does not get dizzy.
    Returns dict(pos, rot, flap, squash, dizzy, landed (bool), phase ('fly'|'stall'|'fall'|'bounce'|'sit'),
    kw (extra bird kwargs: tilt, look)). Feed it to helmet_bird(..., helmet=<same flag as the drop>), or call
    drop_items(). Sound sync: bonk time = cue + bird_drop_time(start, ground_y) (bounce lands ~0.2-0.45 s later,
    see bird_bounce_time()).
helmet: origin = centre of the helmet's bottom rim, +Z = front (visor), +Y up. 0.33 wide x 0.4 long x 0.19 tall at scale 1
    (sized for the scale-1 bird). HELD by an avatar (mayor handing one out):
        H = A.hand_matrix(st, pose, 'r');   pose arm_r = (70, 8)  (arm reaching forward, slightly out)
        helmet(m=props.held_m(H, (yaw, 0, 0), (0, 0.5, 0.0)), scale=2.0)   # sits on top of the fist
    (offset (0, 0.5, 0) = the fist's top face when the arm points forward; use the bird's scale for `scale`).
helmet_crate: origin = ground under the crate centre, front (+Z) carries the stencil "BIRD HELMETS". 2.1 wide x
    1.25 tall x 1.5 deep (top of the helmet heap ~2.1), helmets at hscale (default 2.0 = matches birds at scale 2).
    Stand the mayor at crate pos + rot(yaw) * (2.4, 0, 0.3) facing the camera; his hand height ~2.3 is above the
    heap. One RNG per helmet seeded from (seed, i): the first k helmets never move when n grows.
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m

# ----------------------------------------------------------------- tiny builder helpers
_TEX = {}


def _box(m, size, col, bevel=True, **kw):
    it = {'kind': 'box', 'size': tuple(float(s) for s in size), 'color': tuple(int(c) for c in col),
          'bevel': bevel, 'm': m}
    it.update(kw)
    return it


def _cyl(m, r, h, col, seg=16, **kw):
    it = {'kind': 'cyl', 'radius': float(r), 'height': float(h), 'segments': int(seg),
          'color': tuple(int(c) for c in col), 'm': m}
    it.update(kw)
    return it


def _rcyl(m, r, h, rr, col, seg=20, **kw):
    it = {'kind': 'rcyl', 'radius': float(r), 'height': float(h), 'round': float(rr), 'segments': int(seg),
          'color': tuple(int(c) for c in col), 'm': m}
    it.update(kw)
    return it


def _sph(m, r, col, **kw):
    it = {'kind': 'sphere', 'radius': float(r), 'color': tuple(int(c) for c in col), 'm': m}
    it.update(kw)
    return it


def _pt(M, p=(0.0, 0.0, 0.0)):
    v = np.asarray(M, float) @ np.array([p[0], p[1], p[2], 1.0])
    return float(v[0]), float(v[1]), float(v[2])


def _mix(a, b, k):
    return tuple(int(round(float(x) + (float(y) - float(x)) * k)) for x, y in zip(a, b))


def _clamp(x, a=0.0, b=1.0):
    return max(a, min(b, float(x)))


def _smooth(x):
    x = _clamp(x)
    return x * x * (3 - 2 * x)


def _seg_m(a, b):
    """Matrix whose local +Y runs from a to b (centre at the midpoint), + the length."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = float(np.linalg.norm(d))
    y = d / (L + 1e-12)
    ref = np.array([1.0, 0, 0]) if abs(y[0]) < 0.9 else np.array([0, 0, 1.0])
    z = np.cross(ref, y)
    z /= np.linalg.norm(z)
    x = np.cross(y, z)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, (a + b) / 2
    return M, L


def _desat(items, k):
    if k <= 0:
        return items
    for it in items:
        c = it.get('color')
        if c is None:
            continue
        g = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
        g = 0.75 * g + 0.25 * 170
        it['color'] = _mix(c, (g, g, g), k)
    return items


# =================================================================== MILO'S DOG
DOG_BROWN = (176, 108, 58)
DOG_BROWN_DK = (118, 68, 36)
DOG_BROWN_LT = (204, 140, 84)
DOG_WHITE = (252, 248, 238)
DOG_CREAM = (244, 232, 210)
DOG_NOSE = (34, 26, 30)
DOG_EYE = (20, 16, 22)
DOG_GREY = (168, 172, 184)       # blank 'loading' eyes
DOG_GREY_DK = (118, 122, 134)
DOG_MOUTH = (118, 30, 46)
DOG_TONGUE = (240, 106, 122)
COLLAR = (226, 36, 44)
TAG = (255, 200, 40)

DOG = {
    'height': 2.3, 'length': 3.0, 'width': 1.2, 'stride': 1.25,
    'body': (1.12, 0.9, 1.75), 'body_y': 1.28,
    'neck': (0.0, 1.62, 0.70),        # neck pivot (head yaw/pitch act here)
    'head_c': (0.0, 0.26, 0.24),       # head centre relative to the neck pivot
    'head': (1.0, 0.86, 0.86),
    'collar': (0.0, 1.52, 0.98),      # collar front (leash ring) in dog space (standing)
    'hips': {'fl': (0.33, 1.0, 0.56), 'fr': (-0.33, 1.0, 0.56), 'bl': (0.33, 1.0, -0.6), 'br': (-0.33, 1.0, -0.6)},
}

_DOG_DEFAULT = {'pos': (0.0, 0.0, 0.0), 'yaw': 0.0, 'pitch': 0.0, 'roll': 0.0, 'scale': 1.0, 'walk': None,
                'bark': 0.0, 'wag': 0.0, 'sit': 0.0, 'paw': 0.0, 'head_yaw': 0.0, 'head_pitch': 0.0,
                'frozen': False, 'blink': 0.0, 'tongue': 0.0, 'desat': 0.0, 'color': None, 'color2': None}


def _dog_norm(pose):
    p = dict(_DOG_DEFAULT)
    p.update(pose or {})
    return p


def dog_frozen(pose=None):
    """The S16 freeze: rigid mid-bark, mouth open, +X front paw stuck up, tail stuck mid-wag, grey loading eyes.
    Keys in `pose` override the preset (pass pos / yaw / scale)."""
    p = {'bark': 1.0, 'paw': 1.0, 'wag': 0.22, 'frozen': True, 'head_pitch': 4.0, 'head_yaw': 8.0,
         'walk': None, 'sit': 0.0, 'blink': 0.0}
    p.update(pose or {})
    return p


def _dog_root(p):
    s = float(p['scale'])
    return mat_trs(p['pos'], (p['yaw'], p['pitch'], p['roll'])) @ scale_m(s)


def _dog_motion(p):
    """-> dict with body matrix D (dog space), per-leg swing/lift, head extra pitch, ear flop, tail tilt."""
    w = p['walk']
    bark = _clamp(p['bark'])
    sit = _smooth(p['sit'])
    paw = _smooth(p['paw'])
    if w is not None and sit < 0.5:
        ph = 2 * math.pi * float(w)
        s, c = math.sin(ph), math.cos(ph)
        a = 26.0 * s * (1 - sit)
        la = 0.2 * max(0.0, c) * (1 - sit)       # pair A (fl + br) is in the air while swinging forward
        lb = 0.2 * max(0.0, -c) * (1 - sit)
        swing = {'fl': a, 'br': a, 'fr': -a, 'bl': -a}
        lift = {'fl': la, 'br': la, 'fr': lb, 'bl': lb}
        bob = 0.05 * abs(c) * (1 - sit)
        hbob = 3.0 * math.sin(2 * ph)
        roll = 2.0 * s
        ear = 10.0 * math.sin(2 * ph + 0.8)
    else:
        swing = {'fl': 0.0, 'br': 0.0, 'fr': 0.0, 'bl': 0.0}
        lift = {'fl': 0.0, 'br': 0.0, 'fr': 0.0, 'bl': 0.0}
        bob, hbob, roll, ear = 0.0, 0.0, 0.0, 0.0
    # sit: rotate nose-up about the rear bottom edge of the body and drop the rump
    sa = 28.0 * sit
    piv = (0.0, 0.83, -0.86)
    D = (trans(0, bob - 0.7 * sit, 0)
         @ trans(*piv) @ rot_x(-sa) @ trans(-piv[0], -piv[1], -piv[2]))
    # bark jolt: whole body pops back and the front rears a little
    if bark > 0:
        pv2 = (0.0, 1.0, -0.6)
        D = (D @ trans(0, 0.05 * bark, -0.1 * bark)
             @ trans(*pv2) @ rot_x(-7.0 * bark) @ trans(-pv2[0], -pv2[1], -pv2[2]))
    # paw up: weight shifts to the other side
    D = D @ rot_z(-3.0 * paw + roll)
    swing['bl'] += 62.0 * sit
    swing['br'] += 62.0 * sit
    swing['fl'] += -6.0 * sit
    swing['fr'] += -6.0 * sit
    return {'D': D, 'swing': swing, 'lift': lift, 'hpitch': hbob + 20.0 * sit - 8.0 * bark,
            'ear': ear + 12.0 * bark, 'tail_tilt': 50.0 - 55.0 * sit - 10.0 * bark, 'paw': paw, 'bark': bark}


def _dog_head_frame(p, R, mo):
    nx, ny, nz = DOG['neck']
    hc = DOG['head_c']
    N = (R @ mo['D'] @ trans(nx, ny, nz) @ rot_y(float(p['head_yaw']))
         @ rot_x(float(p['head_pitch']) + mo['hpitch']))
    return N, N @ trans(*hc)


def _dog_leg(R, D, key, swing, lift, raised, col, paw_col):
    hx, hy, hz = DOG['hips'][key]
    hip = D @ np.array([hx, hy, hz, 1.0])
    out = []
    if raised > 0:
        # raised paw: swings forward up to ~78 deg, fixed length, reaches toward the chest front
        ang = swing + (58.0 - swing) * raised
        L = 0.8
    else:
        ang = swing
        h = max(0.25, float(hip[1]) - lift)
        L = min(1.35, max(0.5, h / max(0.25, math.cos(math.radians(ang)))))
    Lm = trans(float(hip[0]), float(hip[1]), float(hip[2])) @ rot_x(-ang)
    out.append(_box(R @ Lm @ trans(0, -(L - 0.12) / 2, 0), (0.36, L - 0.1, 0.38), col))
    if raised > 0.5:
        out.append(_box(R @ Lm @ trans(0, -L + 0.1, 0.0), (0.4, 0.2, 0.4), paw_col))
    else:
        out.append(_box(R @ Lm @ trans(0, -L + 0.09, 0.05), (0.42, 0.18, 0.5), paw_col))
    return out


def dog_items(pose=None):
    p = _dog_norm(pose)
    R = _dog_root(p)
    mo = _dog_motion(p)
    D = R @ mo['D']
    brown = tuple(p['color'] or DOG_BROWN)
    dark = tuple(p['color2'] or DOG_BROWN_DK)
    frozen = bool(p['frozen'])
    bark = mo['bark']
    items = []
    # --- body: brown block, white chest bib, white belly, darker saddle spot
    bw, bh, bl = DOG['body']
    by = DOG['body_y']
    items.append(_box(D @ trans(0, by, -0.05), (bw, bh, bl), brown))
    items.append(_box(D @ trans(0, by - 0.12, 0.79), (bw * 0.78, bh * 0.66, 0.1), DOG_WHITE))
    items.append(_box(D @ trans(0, by - bh / 2 + 0.03, 0.05), (bw * 0.82, 0.1, bl * 0.8), DOG_WHITE))
    items.append(_box(D @ trans(0.12, by + bh / 2 - 0.025, -0.32) @ rot_y(8), (0.7, 0.08, 0.66), dark,
                      bevel=False))
    # --- legs (built in dog space so the planted paws always reach the ground)
    for key in ('fl', 'fr', 'bl', 'br'):
        raised = mo['paw'] if key == 'fl' else 0.0
        items += _dog_leg(R, mo['D'], key, mo['swing'][key], mo['lift'][key], raised, brown, DOG_WHITE)
    # --- tail: stubby block + white tip, wagging about the vertical
    wag = 34.0 * math.sin(2 * math.pi * float(p['wag']))
    T = D @ trans(0, 1.6, -0.86) @ rot_y(wag) @ rot_x(mo['tail_tilt'])
    items.append(_box(T @ trans(0, 0, -0.24), (0.18, 0.18, 0.5), brown))
    items.append(_box(T @ trans(0, 0, -0.52), (0.2, 0.2, 0.16), DOG_WHITE))
    # --- neck + collar
    N, H = _dog_head_frame(p, R, mo)
    nx, ny, nz = DOG['neck']
    items.append(_box(D @ trans(nx, ny - 0.06, nz + 0.02), (0.62, 0.52, 0.56), brown))
    C = D @ trans(nx, ny - 0.1, nz + 0.06)
    items.append(_box(C, (0.72, 0.16, 0.68), COLLAR))
    items.append(_cyl(C @ trans(0, -0.13, 0.36) @ rot_x(90), 0.08, 0.04, TAG, seg=10))
    # --- head
    hw, hh, hd = DOG['head']
    items.append(_box(H, (hw, hh, hd), brown))
    items.append(_box(H @ trans(0, 0.1, hd / 2 + 0.005), (0.2, 0.5, 0.02), DOG_WHITE, bevel=False))   # blaze
    # snout (upper jaw) + nose
    items.append(_box(H @ trans(0, -0.22, hd / 2 + 0.16), (0.56, 0.28, 0.4), DOG_CREAM))
    items.append(_box(H @ trans(0, -0.12, hd / 2 + 0.37), (0.24, 0.13, 0.08), DOG_NOSE))
    # lower jaw hinged at the back of the snout
    jaw = 34.0 * bark
    J = H @ trans(0, -0.36, hd / 2 - 0.02) @ rot_x(jaw)
    items.append(_box(J @ trans(0, -0.06, 0.2), (0.52, 0.13, 0.42), DOG_CREAM))
    if bark > 0.05:
        items.append(_box(H @ trans(0, -0.37, hd / 2 + 0.16), (0.46, 0.07, 0.36), DOG_MOUTH, bevel=False))
        items.append(_box(J @ trans(0, 0.01, 0.18), (0.32, 0.03, 0.3), DOG_TONGUE, bevel=False))
    elif p['tongue'] > 0.02 and not frozen:
        k = _clamp(p['tongue'])
        items.append(_box(H @ trans(0.06, -0.38 - 0.1 * k, hd / 2 + 0.3) @ rot_x(-70 * k), (0.18, 0.04, 0.28),
                          DOG_TONGUE, bevel=False))
    # eyes: black dots with a highlight, or flat grey 'loading' discs when frozen
    ez = hd / 2 + 0.005
    for sx in (-1, 1):
        ex, ey = sx * 0.26, 0.17
        if frozen:
            items.append(_cyl(H @ trans(ex, ey, ez) @ rot_x(90), 0.15, 0.035, DOG_GREY_DK, seg=18))
            items.append(_cyl(H @ trans(ex, ey, ez + 0.012) @ rot_x(90), 0.125, 0.035, DOG_GREY, seg=18,
                              unlit=True))
        else:
            items.append(_sph(H @ trans(ex, ey, ez) @ scale_m(1.0, 1.15, 0.45), 0.115, DOG_EYE))
            items.append(_sph(H @ trans(ex + 0.035, ey + 0.045, ez + 0.04), 0.03, (255, 255, 255), unlit=True))
            b = _clamp(p['blink'])
            if b > 0.03:
                lh = 0.24 * b
                items.append(_box(H @ trans(ex, ey + 0.12 - lh / 2, ez + 0.03), (0.26, lh, 0.04), brown,
                                  bevel=False))
    # floppy ears hinged at the top corners of the head
    for sx in (-1, 1):
        E = H @ trans(sx * (hw / 2 + 0.02), hh / 2 - 0.08, -0.06) @ rot_z(sx * (12.0 + mo['ear']))
        items.append(_box(E @ trans(sx * 0.06, -0.28, 0), (0.18, 0.62, 0.42), dark))
    return _desat(items, _clamp(p['desat']))


def dog_head(pose=None):
    """World point just above the top of the head (centre), for overlays (the loading spinner)."""
    p = _dog_norm(pose)
    mo = _dog_motion(p)
    _, H = _dog_head_frame(p, _dog_root(p), mo)
    return _pt(H, (0.0, DOG['head'][1] / 2 + 0.06, 0.0))


def dog_collar(pose=None):
    """World point on the front of the collar (leash ring)."""
    p = _dog_norm(pose)
    mo = _dog_motion(p)
    nx, ny, nz = DOG['neck']
    return _pt(_dog_root(p) @ mo['D'], (nx, ny - 0.22, nz + 0.42))


def leash(a, b, sag=0.35, color=(226, 40, 60), thick=0.06):
    """Thin leash from a (hand) to b (collar), props.rope."""
    import props
    return props.rope(a, b, sag=sag, color=color, thick=thick, segments=8)


# =================================================================== THE CAR
CAR_TIRE = (40, 40, 48)
CAR_HUB = (222, 226, 234)
CAR_CHROME = (206, 212, 224)
CAR_DARK = (46, 44, 56)
CAR_GLASS = (176, 222, 250)
CAR_LIGHT = (255, 248, 200)
CAR_TAIL = (255, 60, 60)
CAR_SEAT = (70, 84, 120)
CAR_INT = (66, 62, 78)

CAR = {
    'width': 4.9, 'length': 8.6, 'height': 5.75, 'wheel_r': 1.0, 'wheel_x': 2.35, 'wheel_z': 2.55,
    'belt_y': 3.02, 'roof_y': 5.36, 'pivot_y': 2.9,
    'seat': (0.3, 0.97, -0.7),          # car-local point under the driver's hips (thigh underside)
    'window': (2.3, 4.25, -0.55),       # car-local centre of the open driver window (camera target)
    'driver_head': (0.3, 4.27, -0.7),   # approx head centre of a seated scale-1.06 driver
}
_WX, _WZ, _WR = CAR['wheel_x'], CAR['wheel_z'], CAR['wheel_r']


def _car_hull():
    pts = []
    for x in (-2.45, 2.45):
        for y in (0.82, 3.02):
            for z in (-4.0, 4.0):
                pts.append((x, y, z))
    for x in (-2.5, 2.5):
        for y in (0.75, 1.25):
            for z in (-4.3, 4.3):
                pts.append((x, y, z))
    for x in (-2.3, 2.3):
        for z in (-2.85, 1.15):
            pts.append((x, 5.74, z))
    for x in (-2.85, 2.85):
        pts.append((x, 3.45, 1.55))
        pts.append((x, 3.1, 1.55))
    for sx in (-1, 1):
        for sz in (-1, 1):
            for k in range(16):
                a = 2 * math.pi * k / 16
                for x in (sx * (_WX + 0.4), sx * (_WX - 0.4)):
                    pts.append((x, _WR + _WR * math.cos(a), sz * _WZ + _WR * math.sin(a)))
    return np.array([list(p) + [1.0] for p in pts]).T


_HULL = _car_hull()


def car_rest_y(roll=0.0, pitch=0.0):
    """Height of the car's pivot (0, pivot_y, 0) above the ground when rolled/pitched (lowest point on y=0)."""
    Rm = mat_trs((0, 0, 0), (0.0, float(pitch), float(roll))) @ trans(0, -CAR['pivot_y'], 0)
    return float(-np.min((Rm @ _HULL)[1]))


def car_matrix(pos, yaw=0.0, roll=0.0, pitch=0.0):
    """4x4: car-local -> world, with the ground contact solved (lowest point on pos y)."""
    px, py, pz = pos
    h = car_rest_y(roll, pitch)
    return mat_trs((px, py + h, pz), (float(yaw), float(pitch), float(roll))) @ trans(0, -CAR['pivot_y'], 0)


def car_point(pos, yaw=0.0, roll=0.0, pitch=0.0, local=(0.0, 0.0, 0.0)):
    return _pt(car_matrix(pos, yaw, roll, pitch), local)


def _car_tex_plate():
    key = 'car_plate'
    if key in _TEX:
        return _TEX[key]
    im = Image.new('RGBA', (220, 84), (250, 250, 244, 255))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([3, 3, 216, 80], 10, outline=(60, 70, 110, 255), width=5)
    for i, w in enumerate((40, 26, 40, 34)):          # abstract blocky 'characters' (no readable text)
        x = 26 + i * 46
        d.rounded_rectangle([x, 22, x + w, 62], 5, fill=(60, 70, 110, 255))
    _TEX[key] = im
    return im


def car_items(pos, yaw=0.0, roll=0.0, pitch=0.0, color=(226, 48, 48), t=0.0, spin=0.0):
    """Chunky toy hatchback. See the module docstring (CAR) for the frame, sizes and the driver."""
    M = car_matrix(pos, yaw, roll, pitch)
    col = tuple(int(c) for c in color)
    lo = _mix(col, (40, 10, 20), 0.28)
    hi = _mix(col, (255, 255, 255), 0.18)
    cream = (250, 244, 228)
    it = []

    def B(size, p, c, rot=(0, 0, 0), **kw):
        it.append(_box(M @ mat_trs(p, rot), size, c, **kw))

    def S(a, b, w, d, c, **kw):           # box spanning a -> b (local Y along the segment)
        Ms, L = _seg_m(a, b)
        it.append(_box(M @ Ms, (w, L, d), c, **kw))

    # ---- lower body: two stacked slabs (soft stepped silhouette) + cream side stripe
    B((4.9, 1.56, 8.0), (0, 1.6, 0), col)
    B((4.72, 0.68, 7.72), (0, 2.68, 0.0), col)
    for sx in (-1, 1):
        B((0.04, 0.2, 7.3), (sx * 2.46, 2.3, 0.0), cream, bevel=False)
        B((0.06, 0.22, 7.8), (sx * 2.44, 0.92, 0.0), lo, bevel=False)          # dark rocker skirt
    # ---- wheel wells (dark discs on the body side) + wheels
    for sx in (-1, 1):
        for sz in (-1, 1):
            it.append(_cyl(M @ trans(sx * 2.465, _WR, sz * _WZ) @ rot_z(90), 1.2, 0.04, CAR_DARK, seg=20,
                           cast=False))
            W = M @ trans(sx * _WX, _WR, sz * _WZ) @ rot_x(float(spin)) @ rot_z(90)
            it.append(_rcyl(W, _WR, 0.8, 0.26, CAR_TIRE, seg=22))
            yo = -sx * 0.41                      # outer face along the wheel's local Y (rot_z(90): +Y -> -X)
            it.append(_cyl(W @ trans(0, yo * 0.99, 0), 0.52, 0.04, CAR_HUB, seg=18))
            it.append(_box(W @ trans(0, yo * 1.04, 0), (0.86, 0.04, 0.2), _mix(CAR_HUB, (90, 96, 110), 0.5),
                           bevel=False))
            it.append(_cyl(W @ trans(0, yo * 1.08, 0), 0.2, 0.05, col, seg=12))
    # ---- bumpers, grille, lights, plate
    B((5.0, 0.52, 0.5), (0, 1.02, 4.05), CAR_CHROME)
    B((5.0, 0.52, 0.5), (0, 1.02, -4.05), CAR_CHROME)
    B((2.0, 0.46, 0.08), (0, 1.72, 4.01), CAR_DARK)
    for sx in (-1, 1):
        it.append(_cyl(M @ trans(sx * 1.62, 2.12, 4.0) @ rot_x(90), 0.5, 0.06, CAR_CHROME, seg=20))
        it.append(_cyl(M @ trans(sx * 1.62, 2.12, 4.04) @ rot_x(90), 0.4, 0.06, CAR_LIGHT, seg=20, emit=0.55))
        B((0.62, 0.42, 0.08), (sx * 1.82, 2.3, -4.0), CAR_TAIL, emit=0.3)
    it.append({'kind': 'quad', 'size': (1.1, 0.42), 'img': _car_tex_plate(), 'tex_key': 'car_plate',
               'cast': False, 'm': M @ trans(0, 1.58, -4.03) @ rot_y(180)})
    # ---- doors: seam lines + handles (both sides), side mirrors
    for sx in (-1, 1):
        for z in (1.55, -2.15):
            B((0.05, 2.0, 0.06), (sx * 2.455, 1.98, z), lo, bevel=False)
        B((0.1, 0.12, 0.48), (sx * 2.48, 2.62, -1.65), CAR_CHROME)
        S((sx * 2.36, 3.02, 1.62), (sx * 2.66, 3.22, 1.58), 0.14, 0.14, CAR_DARK)
        B((0.3, 0.34, 0.46), (sx * 2.78, 3.3, 1.55), col)
    # ---- cabin: roof, pillars, glass
    B((4.6, 0.38, 3.96), (0, 5.55, -0.85), col)
    B((4.0, 0.06, 3.3), (0, 5.75, -0.85), hi, bevel=False)
    for sx in (-1, 1):
        S((sx * 2.25, 3.0, 2.05), (sx * 2.18, 5.42, 1.0), 0.32, 0.34, col)     # A pillars
        S((sx * 2.25, 3.0, -3.65), (sx * 2.18, 5.42, -2.66), 0.32, 0.9, col)    # C pillars
    S((-2.22, 3.0, -0.75), (-2.2, 5.4, -0.75), 0.28, 0.3, col)                  # passenger B pillar
    glass = dict(alpha=0.32, cast=False, bevel=False)
    S((0, 3.0, 2.0), (0, 5.4, 0.98), 4.1, 0.05, CAR_GLASS, **glass)            # windshield
    S((0, 3.0, -3.62), (0, 5.4, -2.64), 4.1, 0.05, CAR_GLASS, **glass)         # hatch glass
    B((0.05, 2.36, 4.6), (-2.2, 4.2, -0.82), CAR_GLASS, **glass)               # passenger windows
    # driver window glass rolled down: just its top edge shows above the sill
    B((0.08, 0.08, 3.5), (2.3, 3.07, -0.65), _mix(CAR_GLASS, (255, 255, 255), 0.3), bevel=False)
    # ---- interior: dark floor, dash, seat back + headrest, steering wheel
    sx_, sy_, sz_ = CAR['seat']
    B((4.3, 0.04, 5.6), (0, 3.04, -0.85), CAR_INT, bevel=False, cast=False)
    B((4.3, 0.6, 0.8), (0, 3.3, 1.55), CAR_DARK)
    B((2.2, 1.0, 0.42), (sx_, 3.5, sz_ - 1.05), CAR_SEAT)
    Wm = M @ trans(sx_, 3.55, 0.95) @ rot_x(70)
    it.append(_rcyl(Wm, 0.5, 0.12, 0.05, (30, 30, 36), seg=18))
    it.append(_cyl(Wm @ trans(0, 0.05, 0), 0.16, 0.06, CAR_CHROME, seg=12))
    return it


def car_window_cam(pos, yaw=0.0, roll=0.0, pitch=0.0, dist=7.5, ahead=2.6, up=0.3, fov=36.0):
    """Camera looking IN through the open driver window (follows the roll: works on the side / on the roof).
    dist = distance out along the window normal, ahead = shift toward the car's front (3/4 so the face, turned
    with head_yaw ~55-65, reads and the waving arm falls behind it), up = world-up shift."""
    M = car_matrix(pos, yaw, roll, pitch)
    n = M[:3, :3] @ np.array([1.0, 0.0, 0.0])
    f = M[:3, :3] @ np.array([0.0, 0.0, 1.0])
    tgt = np.array(_pt(M, CAR['window']))
    cp = tgt + n * float(dist) + f * float(ahead) + np.array([0.0, float(up), 0.0])
    return {'pos': tuple(float(x) for x in cp), 'target': tuple(float(x) for x in tgt), 'fov': float(fov)}


def car_driver_pose(pos, yaw=0.0, roll=0.0, pitch=0.0, wave=None, t=0.0, head_yaw=0.0, **extra):
    """Pose dict for avatar.avatar_items(style, pose): seated on the driver seat, rigidly following the car.
    wave: None = small sad wave animated by t; 0..1 = arm angle by hand; False = arm resting on the sill."""
    import avatar as A
    seat = car_point(pos, yaw, roll, pitch, (CAR['seat'][0], CAR['seat'][1] + 0.02, CAR['seat'][2]))
    if wave is False:
        arm_r = (12.0, 52.0)
    else:
        if wave is None:
            k = 0.5 + 0.5 * math.sin(2 * math.pi * 1.1 * float(t))
        else:
            k = _clamp(wave)
        arm_r = (-72.0 + 8.0 * k, 40.0 + 16.0 * k)     # out of the window, back: keeps clear of the face
    p = {'pos': seat, 'yaw': float(yaw), 'pitch': float(pitch), 'roll': float(roll),
         'pivot': (0.0, A.SEAT_Y, 0.0), 'leg_l': (90.0, 3.0), 'leg_r': (90.0, 3.0),
         'arm_l': (62.0, -14.0), 'arm_r': arm_r, 'head_yaw': float(head_yaw), 'bend': 0.0,
         'ground': False, 'boots': None, 'backpack': False}
    p.update(extra)
    return p


# =================================================================== HELMET BIRDS
HELMET_WHITE = (252, 252, 250)
HELMET_SHADE = (214, 220, 232)
HELMET_STRAP = (52, 54, 66)
HELMET_ACCENTS = ((236, 52, 64), (40, 140, 240), (255, 196, 30), (60, 190, 90), (250, 120, 30), (170, 90, 230))
G_DROP = 70.0
HELMET_ON_HEAD = 0.16      # helmet rim height in the bird's head frame (head box top = 0.215)
STALL = 0.07


def _helmet_local(M, accent=(236, 52, 64), straps=True, chin=True, inner=False):
    """Helmet in a frame whose origin = centre of the bottom rim, +Y up, +Z front. Sized for a scale-1 bird."""
    acc = tuple(accent)
    vent = (64, 68, 86)
    it = [_rcyl(M @ trans(0, 0.09, -0.01) @ scale_m(1.0, 1.0, 1.2), 0.165, 0.18, 0.09, HELMET_WHITE, seg=20),
          # accent stripe over the crown, flanked by two dark vent slots
          _box(M @ trans(0, 0.172, -0.02), (0.06, 0.03, 0.3), acc, bevel=False),
          _box(M @ trans(0.072, 0.168, -0.03) @ rot_z(-24), (0.03, 0.03, 0.2), vent, bevel=False),
          _box(M @ trans(-0.072, 0.168, -0.03) @ rot_z(24), (0.03, 0.03, 0.2), vent, bevel=False),
          # little visor peak at the front, tucked into the shell
          _box(M @ trans(0, 0.06, 0.17) @ rot_x(18), (0.2, 0.024, 0.09), acc, bevel=False)]
    if inner:
        it.append(_cyl(M @ trans(0, -0.002, -0.01) @ scale_m(1.0, 1.0, 1.16), 0.14, 0.01, (60, 62, 76), seg=16,
                       cast=False))
    if straps:
        for sx in (-1, 1):
            it.append(_box(M @ trans(sx * 0.14, -0.1, 0.03) @ rot_x(-12), (0.02, 0.21, 0.03), HELMET_STRAP,
                           bevel=False))
        if chin:
            it.append(_box(M @ trans(0, -0.2, 0.055), (0.3, 0.024, 0.035), HELMET_STRAP, bevel=False))
    return it


def helmet(m=None, pos=None, rot=(0, 0, 0), scale=1.0, accent=None, straps=True):
    """A tiny white bicycle crash helmet (standalone: dark inside, straps dangling).
    Origin = centre of the bottom rim, +Y up, +Z = visor (front). 0.39 long x 0.34 wide x 0.17 tall at scale 1."""
    if m is not None:
        M = np.asarray(m, float).reshape(4, 4)
    else:
        M = mat_trs(pos if pos is not None else (0, 0, 0), rot or (0, 0, 0))
    M = M @ scale_m(float(scale))
    return _helmet_local(M, accent or HELMET_ACCENTS[0], straps=straps, chin=False, inner=True)


def _star_img():
    key = 'dizzy_star'
    if key in _TEX:
        return _TEX[key]
    N, k = 96, 4
    im = Image.new('RGBA', (N * k, N * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = N * k / 2
    pts = []
    for i in range(10):
        r = (0.46 if i % 2 == 0 else 0.2) * N * k
        a = math.pi * i / 5 - math.pi / 2
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon(pts, fill=(255, 214, 40, 255), outline=(150, 90, 10, 255), width=4 * k)
    im = im.resize((N, N), Image.LANCZOS)
    _TEX[key] = im
    return im


def _bird_head_m(Mb, flap, perched, hop, look, tilt):
    """Replicates props._bird's head frame: returns the head-local frame (head box centre at (0,0.1,0.03))."""
    flying = flap is not None and not perched
    leg = 0.1 if not flying else 0.05
    hy = 0.3 * math.sin(math.pi * hop)
    sq = 1.0 - 0.12 * math.sin(math.pi * hop * 2) if hop > 0 else 1.0
    return (Mb @ trans(0, leg + hy, 0) @ scale_m(1.0, sq, 1.0) @ rot_x(-8 if not flying else 6)
            @ trans(0, 0.3, 0.1) @ rot_y(look) @ rot_z(tilt))


def helmet_bird(pos, rot=(0, 0, 0), t=0.0, flap=None, helmet=True, scale=1.0, squash=1.0, dizzy=0.0, **kw):
    """props 'bird' (feet origin, beak +Z) + a tiny white bike helmet with a chin strap; dizzy stars orbit."""
    import props
    accent = kw.pop('accent', HELMET_ACCENTS[0])
    sq = max(0.3, float(squash))
    sw = 1.0 / math.sqrt(sq)
    Mb = mat_trs(pos, rot) @ scale_m(float(scale)) @ scale_m(sw, sq, sw)
    perched = bool(kw.get('perched', flap is None))
    bkw = dict(kw)
    items = props.prop('bird', m=Mb, flap=flap, **bkw)
    Hd = _bird_head_m(Mb, flap, perched, float(kw.get('hop', 0.0)), float(kw.get('look', 0.0)),
                      float(kw.get('tilt', 0.0)))
    if helmet:
        # the strap covers the blush cheeks: drop them (keeps the count down)
        items = [i for i in items if not (i['kind'] == 'sphere' and tuple(i['color']) == (255, 140, 120))]
        items += _helmet_local(Hd @ trans(0, HELMET_ON_HEAD, 0.02), accent)
    dz = _clamp(dizzy)
    if dz > 0.02:
        img = _star_img()
        top = np.asarray(Hd @ trans(0, 0.42 if helmet else 0.36, 0), float)
        s = float(scale)
        for i in range(3):
            a = 2 * math.pi * (i / 3.0 + 0.9 * float(t))
            p = top @ np.array([0.24 * math.cos(a), 0.03 * math.sin(2 * a), 0.24 * math.sin(a), 1.0])
            items.append({'kind': 'quad', 'billboard': True, 'pos': tuple(float(x) for x in p[:3]),
                          'size': 0.17 * s * dz, 'img': img, 'tex_key': 'dizzy_star', 'unlit': True,
                          'cast': False, 'emit': 0.5, 'roll': 40.0 * t + 120 * i})
    return items


def bird_drop_time(start, ground_y=0.08, g=G_DROP):
    """Seconds after t=0 (the cue) when a bird dropped from `start` first hits ground_y."""
    h = max(0.0, float(start[1]) - float(ground_y))
    return STALL + math.sqrt(2.0 * h / g)


def bird_bounce_time(helmet=False, scale=1.0, g=G_DROP):
    """Duration of the single bounce after the bonk (second, softer touch-down = bonk + this)."""
    hb = (0.9 if helmet else 0.25) * float(scale)
    return 2.0 * math.sqrt(2.0 * hb / g)


def bird_drop(t, start, ground_y=0.08, seed=0, helmet=False, yaw=0.0, vel=(0.0, 0.0, 0.0), g=G_DROP,
              scale=1.0):
    """Pure function of t (seconds relative to the drop cue). See the module docstring."""
    t = float(t)
    rnd = random.Random(int(seed) * 7919 + 17)
    ph0 = rnd.random()               # flap phase
    bob_ph = rnd.random()
    tum_dir = rnd.choice((-1.0, 1.0))
    tum_amp = rnd.uniform(16.0, 30.0)
    loll_ph = rnd.random()
    sx, sy, sz = (float(v) for v in start)
    yaw = float(yaw)
    out = {'flap': None, 'squash': 1.0, 'dizzy': 0.0, 'landed': False, 'kw': {}}
    if t < 0:
        bob = 0.08 * scale * math.sin(2 * math.pi * (1.3 * t + bob_ph))
        # fade the bob to zero right at t=0 so the stall starts exactly at `start`
        bob *= _clamp(-t / 0.15)
        out.update(pos=(sx + vel[0] * t, sy + vel[1] * t + bob, sz + vel[2] * t), rot=(yaw, 0.0, 0.0),
                   flap=ph0 + 4.0 * t, phase='fly')
        return out
    if t < STALL:
        out.update(pos=(sx, sy, sz), rot=(yaw, 0.0, 0.0), flap=0.25, phase='stall')
        return out
    T = bird_drop_time(start, ground_y, g) - STALL
    u = t - STALL
    if u < T:
        y = sy - 0.5 * g * u * u
        k = u / T if T > 0 else 1.0
        tum = tum_amp * math.sin(math.pi * k)
        out.update(pos=(sx, y, sz), rot=(yaw, tum * 0.6, tum_dir * tum), flap=0.25,
                   squash=1.0 + 0.12 * k, phase='fall')
        return out
    # ---- landed
    tl = u - T
    out['landed'] = True
    hb = (0.9 if helmet else 0.25) * scale
    Tb = 2.0 * math.sqrt(2.0 * hb / g)
    if tl < Tb:
        y = ground_y + max(0.0, hb * 4 * (tl / Tb) * (1 - tl / Tb))
        sq = 1.0 - 0.45 * math.exp(-tl / 0.035)
        spin = (40.0 if not helmet else 0.0) * math.sin(math.pi * tl / Tb) * tum_dir
        out.update(pos=(sx, y, sz), rot=(yaw, 0.0, spin), flap=None, squash=sq, phase='bounce',
                   kw={'tilt': 0.0, 'look': 0.0})
        if helmet:
            out['flap'] = 0.25 + 1.5 * tl / Tb      # flaps happily on the way up
        return out
    ts = tl - Tb
    sq = 1.0 - 0.22 * math.exp(-ts / 0.04) * math.cos(min(math.pi, ts * 30))
    if helmet:
        # sits up pleased: chest out, head cocked, one proud little nod
        e = _smooth(ts / 0.25)
        out.update(pos=(sx, ground_y, sz), rot=(yaw, -10.0 * e, 0.0), squash=sq, phase='sit',
                   kw={'tilt': 14.0 * e + 4.0 * math.sin(2 * math.pi * 0.6 * ts) * e, 'look': -8.0 * e})
    else:
        dz = _smooth(ts / 0.2)
        loll = math.sin(2 * math.pi * (0.7 * ts + loll_ph))
        out.update(pos=(sx, ground_y, sz), rot=(yaw, 6.0 * dz, 8.0 * dz * loll), squash=sq * (1 - 0.06 * dz),
                   dizzy=dz, phase='sit', kw={'tilt': 22.0 * dz * loll, 'look': 12.0 * dz * math.cos(
                       2 * math.pi * (0.7 * ts + loll_ph))})
    return out


def drop_items(t, start, ground_y=0.08, seed=0, helmet=False, scale=1.0, accent=None, **kw):
    """helmet_bird for bird_drop(t, ...) in one call. kw: yaw, vel, g, color."""
    color = kw.pop('color', None)
    d = bird_drop(t, start, ground_y, seed, helmet=helmet, scale=scale, **kw)
    bkw = dict(d['kw'])
    if color is not None:
        bkw['color'] = color
    if accent is not None:
        bkw['accent'] = accent
    return helmet_bird(d['pos'], d['rot'], t=t, flap=d['flap'], helmet=helmet, scale=scale, squash=d['squash'],
                       dizzy=d['dizzy'], **bkw)


# ----------------------------------------------------------------- helmet crate
KRAFT = (204, 150, 94)
KRAFT_HI = (226, 178, 120)
KRAFT_LO = (164, 112, 64)
KRAFT_IN = (72, 48, 30)
CRATE = {'w': 2.1, 'h': 1.25, 'd': 1.5}


def _font(size):
    for name in ('DejaVuSans-Bold.ttf', 'DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _crate_img(face):
    key = ('crate', face)
    if key in _TEX:
        return _TEX[key]
    W, H = (416, 240) if face == 'front' else (288, 240)
    k = 3
    im = Image.new('RGB', (W * k, H * k), KRAFT)
    d = ImageDraw.Draw(im, 'RGBA')
    for x in range(0, W * k, 11 * k):
        d.rectangle([x, 0, x + 2 * k, H * k], fill=KRAFT_LO + (60,))
    for i in range(6):
        a = int(70 * (1 - i / 6))
        d.rectangle([i * 3 * k, i * 3 * k, W * k - i * 3 * k, H * k - i * 3 * k], outline=KRAFT_LO + (a,), width=3 * k)
    ink = (110, 54, 30, 255)
    if face == 'front':
        f = _font(46 * k)
        for j, txt in enumerate(('BIRD', 'HELMETS')):
            tw = d.textlength(txt, font=f)
            d.text(((W * k - tw) / 2, (42 + 70 * j) * k), txt, font=f, fill=ink)
        # little helmet icon above the text
        cx, cy = W * k / 2, 30 * k
        d.chord([cx - 34 * k, cy - 22 * k, cx + 34 * k, cy + 26 * k], 180, 360, fill=ink)
        d.rectangle([cx - 40 * k, cy + 1 * k, cx + 40 * k, cy + 5 * k], fill=ink)
        d.text((W * k * 0.06, H * k * 0.83), '1 PER BIRD', font=_font(16 * k), fill=ink)
    else:
        cx, cy = W * k / 2, H * k * 0.42
        d.rounded_rectangle([cx - 70 * k, cy - 14 * k, cx + 70 * k, cy + 14 * k], 14 * k, fill=(46, 30, 18, 255))
        d.text((W * k * 0.28, H * k * 0.66), 'FRAGILE', font=_font(26 * k), fill=ink)
    im = im.convert('RGBA').resize((W, H), Image.LANCZOS)
    _TEX[key] = im
    return im


def helmet_crate(pos, yaw=0.0, n=12, hscale=2.0, seed=0):
    """Open cardboard crate overflowing with tiny helmets. See the module docstring."""
    G = mat_trs(pos, (float(yaw), 0, 0))
    W, Hh, D = CRATE['w'], CRATE['h'], CRATE['d']
    T = 0.1
    it = []
    fimg, simg = _crate_img('front'), _crate_img('side')
    for sz in (-1, 1):
        it.append({'kind': 'box', 'size': (W, Hh, T), 'color': KRAFT, 'bevel': False,
                   'tex': {'front': fimg, 'back': fimg} if sz > 0 else {'back': fimg},
                   'tex_key': ('crate_fb', sz), 'm': G @ trans(0, Hh / 2, sz * (D / 2 - T / 2))})
    for sx in (-1, 1):
        it.append({'kind': 'box', 'size': (T, Hh, D - 2 * T), 'color': KRAFT, 'bevel': False,
                   'tex': {'right' if sx > 0 else 'left': simg}, 'tex_key': ('crate_s', sx),
                   'm': G @ trans(sx * (W / 2 - T / 2), Hh / 2, 0)})
    it.append(_box(G @ trans(0, Hh - 0.25, 0), (W - 2 * T, 0.04, D - 2 * T), KRAFT_IN, bevel=False))
    # flaps folded outward and drooping
    for sz in (-1, 1):
        it.append(_box(G @ trans(0, Hh, sz * D / 2) @ rot_x(sz * 38) @ trans(0, 0, sz * 0.34),
                       (W - 0.04, 0.06, 0.68), KRAFT_HI, bevel=False))
    for sx in (-1, 1):
        it.append(_box(G @ trans(sx * W / 2, Hh, 0) @ rot_z(-sx * 42) @ trans(sx * 0.28, 0, 0),
                       (0.56, 0.06, D - 0.1), KRAFT_HI, bevel=False))
    # helmets: a mound on top, plus spill-over on the ground when n > 12
    hs = float(hscale)
    for i in range(int(n)):
        rnd = random.Random(int(seed) * 100003 + i * 7919 + 1)
        u, v, a_yaw, a_tilt, a_roll, cidx, dy = (rnd.random(), rnd.random(), rnd.uniform(-180, 180),
                                                 rnd.uniform(-25, 25), rnd.uniform(-30, 30),
                                                 rnd.randrange(len(HELMET_ACCENTS)), rnd.uniform(-0.04, 0.06))
        if i < 6:            # first layer, just over the rim
            gx, gz = ((i % 3) - 1.0) * 0.62, (-0.33 if i < 3 else 0.33)
            x, y, z = gx + (u - 0.5) * 0.1, Hh - 0.08 + dy, gz + (v - 0.5) * 0.1
        elif i < 10:         # second layer
            j = i - 6
            x, y, z = ((j % 2) - 0.5) * 0.6 + (u - 0.5) * 0.1, Hh + 0.22 + dy, (-0.18 if j < 2 else 0.2) + (v - 0.5) * 0.1
        elif i < 12:         # crown of the heap
            x, y, z = (i - 10.5) * 0.5, Hh + 0.5, 0.05 * (i - 10)
            a_tilt, a_roll = 10.0 * (i - 10.5), -12.0 * (i - 10.5)
        else:                # spilled on the ground in front / beside
            j = i - 12
            ang = -0.9 + 0.55 * j + (u - 0.5) * 0.3
            r = 1.45 + 0.35 * v
            x, y, z = r * math.sin(ang), 0.0, r * math.cos(ang) * 0.7 + 0.35
            a_tilt, a_roll = rnd.uniform(-8, 8), rnd.uniform(-8, 8)
        Mh = G @ trans(x, y, z) @ mat_trs((0, 0, 0), (a_yaw, a_tilt, a_roll)) @ scale_m(hs)
        if i >= 12:
            Mh = Mh @ trans(0, 0.02, 0)
        it += _helmet_local(Mh, HELMET_ACCENTS[cidx], straps=(i % 4 == 0), chin=False)
    return it
