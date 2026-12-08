"""shots_b.py - ACT B, S04-S06: SWAT, the nostril cannon, NASA booster, the probe idea.  Owner: ANIMATOR B.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  Cameras / placements are module-level
constants (CAM_*, *_OFF, *_FOV ...) so the director can nudge them.  fr['_dbg'] carries measured faces (probe.py).

Setups
    S04 A  cut              inside, toward the back doors: thud, doors KICKED on fx_s04_doors, 4 SWAT burst in
                            staggered in depth and snap to aim; zoom punch on w_doors
    S04 B  s04_b2           close on Milo (taped, head back to normal, red fading, pinching): ONE finger lifts
                            off the nostril on w_unplug (anticipation squint)
    S04 C  s04_b3           same close: ON fx_s04_aircannon white nostril blast + shockwave ring, flash, shake
    S04 D  aircannon+0.40   EXTERIOR from the church steps: shockwave bursts out past the lens, the van flips
                            and tumbles end over end up over the treeline (fx_s04_vantumble), shrinking away
    S04 E  s04_b4           "Fuck." dead-still close-up, worried
    S05 A  cut (scratch)    flat bright 'idea' backdrop close-up (milo, no tape): worried -> brows SNAP excited
    S05 B  s05_b2           launchpad wide-ish: Milo lying on the cradle, tower, technician; slow push + punch
    S05 C  s05_b3           top-down face medium: satellite slams onto his forehead + strap, deadpan thumbs-up
    S05 D  s05_b4           same: feather tickle on fx_s05_tickle, face crinkles, head twitches, push-in
    S05 E  fx_s05_sneeze_peak  pad_launch: flash, heavy shake, nose blast, satellite rockets toward the lens
    S05 F  s05_b6           Mars: satellite streaks in, BONK on fx_s05_bonk, hold
    S05 G  s05_b7           pad from the feet: smug Milo + technician clapping; sparkle + push on fx_s05_brass
    S06 A  cut (whoosh)     top-down close-up: worried
    S06 B  s06_b2           technician holds up the BLUEPRINT (big, readable), punch on w_probe6
    S06 C  s06_b3           top-down close-up: SNAP to grin_wide on "Perfect", slow push under fx_s06_riser
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project, mat_trs, trans
import toon
import props_sn as SN
import props_ss
import fx_ss
import set_church as C
import set_launch as L
import set_space as S
from set_church import CHURCH, EXT

F = 1.0 / FPS
MB = 'milo_black'
MILO = 'milo'
MI = CHURCH['milo_index']
TECH = L.TECH_STYLE

# ================================================================== placements + cameras (director-tweakable)
_MH = tuple(float(v) for v in toon.head_center(MB, C.milo_pose()))       # (3.1, 3.82, -7.69)
# S04 A: inside, looking at the back doors
CAM_S04A = {'pos': (0.3, 6.8, -3.4), 'target': (0.0, 2.7, 12.0), 'fov': 50}
S04A_PUNCH = 0.12                               # fov fraction removed by the w_doors punch
SWAT_SPOTS = [(-0.8, 0.0, 12.4), (0.95, 0.0, 11.2), (-1.4, 0.0, 9.6), (1.5, 0.0, 8.3)]
SWAT_ENTER = [0.10, 0.0, 0.22, 0.14]            # s after the kick each one appears in the doorway
SWAT_RUN = 0.42                                 # s from the doorway to the spot
# S04 B/C: close on Milo (offset from his head, his head held at HXY)
S04B_OFF = (-0.6, 0.25, -5.7)
S04B_FOV = 40.0
S04B_HXY = (540, 600)
S04_TINT = (0.35, 0.18)                         # head_tint at b2 start -> b4
# S04 C: profile from the aisle for the blast (his face looks screen-left)
S04C_OFF = (-3.5, 0.5, -1.9)
S04C_FOV = 60.0
S04C_HXY = (720, 600)
# S04 D: exterior from the church steps toward the van and the treeline
CAM_S04D_POS = (30.0, 11.0, 30.0)                # side-on across the road: the van's lettered side faces us
CAM_S04D_AIM0 = (1.5, 2.5, 27.6)                # van left of centre, church corner on the right                # framing the van before it lifts
S04D_FOV = (54.0, 46.0)
S04D_AIM_MIN_Y = 11.0
S04D_LAG = 0.8                                 # camera follows the van with this much of its offset
S04D_DELAY = 0.12                               # s after the cut the shockwave reaches the van
VAN_K_MID = (19.6, 0.55)                        # (global s, k): the readable part of the arc ends here
VAN_K_END = 0.80                                # k at s04_b4 (dropping behind the treeline)
# S04 E: "Fuck." dead-still close-up
S04E_OFF = (-0.35, 0.15, -4.3)
S04E_FOV = 40.0
S04E_HXY = (540, 600)
# S05 A: idea close-up on a flat bright backdrop
IDEA_POS = (500.0, 0.0, 0.0)
S05A_OFF = (0.0, -0.2, 3.6)
S05A_FOV = 50.0
S05A_HXY = (540, 620)
IDEA_SKY = {'top': (255, 196, 64), 'horizon': (255, 236, 150), 'bottom': (255, 214, 110)}
# S05 B: launchpad wide-ish
CAM_S05B_P0 = (5.0, 4.5, 10.0)
CAM_S05B_P1 = (4.5, 4.35, 9.1)
S05B_HXY = (330, 860)
S05B_FOV = 50.0
# S05 C/D: top-down face medium (pad_face-like)
CAM_S05C = dict(L.CAMS['pad_face'])
S05D_PUSH = 0.16                                # fov fraction removed across the tickle
# S05 G: from the feet end, Milo's face upright + the technician at the head end
FEATHER_GRIP = (-1.35, 4.4, -2.7)             # tech's hand: the feather comes in from the side, off the face
FEATHER_ROLL = 40.0
TECH_TICKLE = (0.4, 0.6, -3.7)                 # S05 b4 technician (a step back so his hair is not the frame)
TECH_AWAY = (1.4, 0.6, -4.4)                   # S05 b3: technician stands back, out of the top-down frame
TECH_CLAP = {'pos': (-3.9, 0.6, -1.5), 'yaw': 72.0}
TECH_CROUCH = 0.8
S05G_OFF = (6.5, 6.0, 1.6)
S05G_FOV = 44.0
S05G_HXY = (430, 950)
S05E_OFF = (5.0, 4.2, 0.8)                      # from his feet, 40 deg up: squeezed face upright, satellite exits the top
S05E_FOV = 46.0
S05E_HXY = (540, 900)
S05E_FOLLOW = 0.0                               # camera holds on his face; the satellite leaves the top
# S06 A / C: top-down close-up on the face
S06_UP = 6.2                                    # camera height above the face
S06A_FOV = 36.0
S06A_WHIP = 0.6                                 # world units the whip-pan starts off
S06C_FOV = (40.0, 27.0)                         # push-in from -> to
# S06 B: blueprint
BP_CAM_DIR = (2.7, 0.6, 7.4)
BP_DIST = 9.4
BP_HXY = (520, 790)
BP_FOV = 42.0
BP_ARM = 70.0                                   # arm raise: sheet top stays under his chin


# ================================================================== helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x, p=3):
    x = clamp(x)
    return 1 - (1 - x) ** p


def ease_in(x, p=2.2):
    return clamp(x) ** p


def lerp(a, b, k):
    if isinstance(a, (tuple, list, np.ndarray)):
        return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))
    return a + (b - a) * k


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def snap(t, dur=4 * F, over=0.12, settle=0.3):
    """0 -> 1 in `dur` with an overshoot, settled by dur + settle."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return (1 + over) * (1 - (1 - u) ** 2)
    u = (t - dur) / settle
    if u >= 1:
        return 1.0
    return 1 + over * math.exp(-3 * u) * math.cos(math.pi * 1.5 * u) * (1 - u)


def punch(t, amt=0.18, dur=4 * F, over=0.25):
    """fov multiplier for a zoom punch at t=0 (down by amt over dur with a small overshoot)."""
    return 1.0 - amt * snap(t, dur, over, 0.25)


def shake(cam, t, amp=0.15, dur=0.25, freq=19.0, seed=0.0, roll=1.5):
    if t < 0 or t > dur:
        return cam
    k = (1 - t / dur) ** 2
    dx = k * amp * math.sin(2 * math.pi * freq * t + seed)
    dy = k * amp * math.sin(2 * math.pi * freq * 1.31 * t + 1.7 + seed)
    c = dict(cam)
    c['pos'] = add(cam['pos'], (dx, dy, 0))
    c['target'] = add(cam['target'], (dx * 0.6, dy * 0.6, 0))
    c['roll'] = cam.get('roll', 0.0) + k * roll * math.sin(2 * math.pi * freq * 0.83 * t + seed * 2)
    return c


def shake_screen(cam, t, px=20.0, dur=0.25, freq=17.0, seed=0.0, roll=1.2):
    """Shake whose amplitude is in screen pixels (scaled by the target distance + fov)."""
    d = float(np.linalg.norm(np.array(cam['target'], float) - np.array(cam['pos'], float)))
    upp = 2 * d * math.tan(math.radians(cam['fov'] / 2)) / 1920.0
    return shake(cam, t, amp=px * upp, dur=dur, freq=freq, seed=seed, roll=roll)


def blink_at(t, period=3.0, phase=0.0):
    u = (t + phase) % period
    return math.sin(math.pi * u / 0.16) if u < 0.16 else 0.0


def vib(g, amp, seed=0.0):
    """Deterministic jitter (frame-quantised)."""
    n = math.floor(g * FPS + 1e-6)
    return amp * math.sin(n * 2.399 + seed) * math.cos(n * 1.13 + 2 * seed)


def head_px(cam, style, pose):
    M, size = toon.part_matrices(style, pose)['head']
    hc = (float(M[0][3]), float(M[1][3]), float(M[2][3]))
    k = 0.5 * float(size[1])
    c = project(cam, hc)
    a = project(cam, (hc[0], hc[1] + k, hc[2]))
    b = project(cam, (hc[0], hc[1] - k, hc[2]))
    return round(c[0]), round(c[1]), round(abs(a[1] - b[1]))


def head_px_any(cam, style, pose):
    """Head size measured along the head's own up axis (works for lying / top-down shots)."""
    M, size = toon.part_matrices(style, pose)['head']
    M = np.asarray(M, float)
    hc = M[:3, 3]
    up = M[:3, 1] / np.linalg.norm(M[:3, 1])
    k = 0.5 * float(size[1])
    c = project(cam, tuple(hc))
    a = project(cam, tuple(hc + up * k))
    b = project(cam, tuple(hc - up * k))
    return round(c[0]), round(c[1]), round(math.hypot(a[0] - b[0], a[1] - b[1]))


def pt_px(cam, xyz, size=30):
    p = project(cam, tuple(float(v) for v in xyz))
    return round(p[0]), round(p[1]), size


def framed(pos, head, fov, hxy=(540, 600), roll=0.0):
    """Camera at pos, fov, aimed so that world point `head` lands at screen hxy (Newton on the aim point; works
    for top-down views too)."""
    pos = np.array(pos, float)
    head = np.array(head, float)
    fwd = head - pos
    fwd /= np.linalg.norm(fwd)
    e1 = np.cross(fwd, (0.0, 1.0, 0.0))
    if np.linalg.norm(e1) < 1e-3:
        e1 = np.cross(fwd, (1.0, 0.0, 0.0))
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(e1, fwd)
    dist = float(np.linalg.norm(head - pos))
    h = 0.01 * dist
    ab = np.zeros(2)

    def cam_of(v):
        c = {'pos': tuple(float(x) for x in pos), 'target': tuple(float(x) for x in head + e1 * v[0] + e2 * v[1]),
             'fov': fov}
        if roll:
            c['roll'] = roll
        return c

    def scr(v):
        x, y, _d = project(cam_of(v), tuple(head))
        return np.array([x, y], float)

    want = np.array(hxy, float)
    for _ in range(4):
        f0 = scr(ab)
        J = np.stack([(scr(ab + np.array([h, 0])) - f0) / h, (scr(ab + np.array([0, h])) - f0) / h], axis=1)
        try:
            ab = ab + np.linalg.solve(J, want - f0)
        except np.linalg.LinAlgError:
            break
    return cam_of(ab)


def fx(name, xy, t, **kw):
    d = {'kind': 'fx', 'name': name, 'xy': (int(xy[0]), int(xy[1])), 't': t}
    d.update(kw)
    return d


def flash_ov(t, color='white', alpha=0.8):
    return {'kind': 'fx', 'name': 'flash', 'xy': (540, 700), 't': t, 'color': color, 'alpha': alpha,
            'clip_band': False}


def look_in(center=None, radius=14):
    return C.church_look('in', center=center if center is not None else CHURCH['milo_seat'], radius=radius)


# ================================================================== church people
_IDX = [i for i in range(len(CHURCH['seats'])) if i != MI]


def yaw_to(p, target):
    dx = target[0] - p['pos'][0]
    dz = target[2] - p['pos'][2]
    a = math.degrees(math.atan2(dx, dz)) - p.get('yaw', 0.0)
    a = (a + 180.0) % 360.0 - 180.0
    return max(-75.0, min(75.0, a))


def mourner_set(g, cam, stare=0.0, face=None, target=None, clear=None):
    """Seated mourners (culled for cam), each breathing on its own phase; stare 0..1 turns heads to Milo."""
    out = []
    target = target if target is not None else _MH
    for i, (st, p) in zip(_IDX, C.mourner_poses(g)):
        pos = p['pos']
        if cam is not None:
            px, py, dep = project(cam, (pos[0], pos[1] + 2.4, pos[2]))
            if dep <= 0 or px < -500 or px > 1580 or py < -500 or py > 2820:
                continue
            if clear is not None and dep < clear - 0.5:          # nobody between the lens and Milo
                continue
        r = np.random.default_rng([78, i])
        ph = float(r.uniform(0, 10))
        p['lift'] = 0.015 * math.sin(g * 2.1 + ph)
        p['blink'] = blink_at(g, float(r.uniform(2.6, 4.0)), ph)
        if stare > 0:
            p['head_yaw'] = lerp(p.get('head_yaw', 0.0), yaw_to(p, target), stare)
            p['face'] = face or 'shocked'
        out += toon.avatar_items(st, p)
    return out


def church_bg(g, cam, stare=0.0, face=None):
    dm = project(cam, _MH)[2]
    return C.church_items(g, broken=0.45, casket=False, doors=1.0) + mourner_set(g, cam, stare, face, clear=dm)


def milo_church(g, extra=None):
    p = C.milo_pose()
    p['lift'] = 0.012 * math.sin(g * 2.3)
    p['blink'] = blink_at(g, 3.1, 0.7)
    if extra:
        p.update(extra)
    return p


def finger_items(style, pose, lift):
    """A little index finger on the pinching fist; lift 0 (on the nostril) .. 1 (raised off it)."""
    hm = np.asarray(toon.hand_matrix(style, pose, 'r'), float)
    nose = np.asarray(toon.nose_point(style, pose, out=0.06), float)
    hp = hm[:3, 3]
    up = np.asarray(toon.head_matrix(style, pose), float)[:3, 1]
    up /= np.linalg.norm(up)
    fwd = np.asarray(toon.face_forward(style, pose), float)
    # base of the finger: the top of the fist, toward the nose
    base = hp + up * 0.07 + (nose - hp) * 0.35
    hcn = np.asarray(toon.head_center(style, pose), float)
    side = hp - hcn
    side = side - up * side.dot(up) - fwd * side.dot(fwd)
    side = side / (np.linalg.norm(side) + 1e-9)
    d0 = (nose + up * 0.02 - base)
    d0 /= np.linalg.norm(d0)
    d1 = up * 0.45 + side * 0.8 + fwd * 0.35
    d1 /= np.linalg.norm(d1)
    d = d0 * (1 - lift) + d1 * lift
    d /= np.linalg.norm(d)
    L_ = 0.19
    c = base + d * L_ / 2
    y = d
    x = np.cross(y, fwd)
    if np.linalg.norm(x) < 1e-6:
        x = np.array([1.0, 0, 0])
    x /= np.linalg.norm(x)
    z = np.cross(x, y)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, c
    skin = toon._style(style).get('skin', (232, 190, 150)) if hasattr(toon, '_style') else (232, 190, 150)
    return [{'kind': 'box', 'size': (0.075, L_, 0.075), 'm': M, 'color': tuple(skin), 'bevel': True}]


# ================================================================== S04
def s04(t, g):
    if g < CUE['s04_b2']:
        return _s04_doors(g)
    if g < CUE['s04_b3']:
        return _s04_close(g)
    if g < CUE['fx_s04_aircannon'] + S04C_HOLD:
        return _s04_blast(g)
    if g < CUE['s04_b4']:
        return _s04_van(g)
    return _s04_fuck(g)


S04C_HOLD = 0.50                                # s the blast close-up holds after the air cannon


def _swat_pose(i, g):
    tk = CUE['fx_s04_doors']
    spot = SWAT_SPOTS[i]
    te = g - tk - SWAT_ENTER[i]
    start = (spot[0] * 0.35, 0.0, 17.6)
    sgn = 1 if spot[0] > 0 else -1
    if te < 0:
        return None
    u = clamp(te / SWAT_RUN)
    k = ease_out(u, 2.2)
    pos = lerp(start, spot, k)
    yaw = 180.0 + (1 - k) * -sgn * 12.0
    if u < 1:
        p = toon.run({'pos': pos, 'yaw': yaw, 'face': 'angry'}, t=te, speed=2.0)
        p['bend'] = 14
        p['arm_r'], p['elbow_r'] = (70, -8), 30
        p['arm_l'], p['elbow_l'] = (66, 22), 50
        return p
    ts = te - SWAT_RUN
    sk = snap(ts, 3 * F, 0.15, 0.25)
    p = {'pos': pos, 'yaw': 180.0 + sgn * 4.0, 'face': 'angry',
         'arm_r': (84 * sk, -6), 'elbow_r': 8, 'arm_l': (78 * sk, 24 * sk), 'elbow_l': 42 * sk,
         'leg_l': (14, 4), 'leg_r': (-10, -4), 'bend': 6 * sk, 'head_pitch': 4,
         'lift': 0.02 * math.sin(g * 3.0 + i)}
    p['blink'] = blink_at(g, 2.7 + 0.4 * i, i * 0.9)
    return p


def _gun_items(style, pose):
    hm = np.asarray(toon.hand_matrix(style, pose, 'r'), float)
    M = hm @ trans(0.0, -0.05, 0.0)
    out = [{'kind': 'box', 'size': (0.14, 0.95, 0.2), 'm': M @ trans(0, -0.18, 0), 'color': (30, 32, 36)},
           {'kind': 'box', 'size': (0.1, 0.12, 0.34), 'm': M @ trans(0, 0.0, -0.14), 'color': (40, 42, 46)}]
    return out


def _s04_doors(g):
    tk = CUE['fx_s04_doors']
    tb = g - tk
    cam = dict(CAM_S04A)
    # slow creep in, then the punch on "doors"
    cam['pos'] = add(cam['pos'], (0.0, 0.0, 0.6 * smooth((g - CUT['S04'][0]) / 1.6)))
    cam['fov'] = CAM_S04A['fov'] * punch(g - CUE['w_doors'], S04A_PUNCH)
    if tb < 0:                                     # pre-kick: two thuds rattle the closed doors
        th = [tk - 0.38, tk - 0.2]
        d = 0.0
        for x in th:
            u = g - x
            if 0 <= u < 0.15:
                d = max(d, 0.035 * math.sin(math.pi * u / 0.15))
        doors, dt = d, None
        for x in th:
            cam = shake_screen(cam, g - x, px=6, dur=0.12)
    else:
        doors, dt = C.door_kick(tb), tb
        cam = shake_screen(cam, tb, px=22, dur=0.28)
        cam = shake_screen(cam, g - CUE['w_doors'], px=8, dur=0.15, seed=2)
    items = C.church_items(g, broken=0.45, casket=False, doors=doors, door_t=dt)
    items += C.church_exterior_items(g, doors=None)
    dbg = {}
    for i, st in enumerate(toon.SWATS):
        p = _swat_pose(i, g)
        if p is None:
            continue
        items += toon.avatar_items(st, p) + _gun_items(st, p)
        dbg[st] = head_px(cam, st, p)
    ov = []
    if tb >= 0:
        ov.append(fx('pop', (540, 380), tb, size=200))
    fr = {'cam': cam, 'items': items, **look_in(center=(0, 0, 10), radius=16), 'overlay': ov}
    fr['_dbg'] = dbg
    return fr


def _milo_s04(g):
    """Milo in S04 B-C: normal head, red fading, taped, pinching; one finger lifts on w_unplug."""
    tb = g - CUE['s04_b2']
    tint = lerp(S04_TINT[0], S04_TINT[1], smooth(tb / 3.2))
    tu = g - CUE['w_unplug']
    tc = g - CUE['fx_s04_aircannon']
    face = 'confident'
    look = (0.0, 0.0)
    if tu > -0.25 and tu < 0.0:
        face = 'deadpan'                           # tiny anticipation squint
    if tc >= 0:
        face = 'eyes_squeeze'
    extra = {'head_tint': tint, 'face': face, 'look': look}
    # head: a tiny dip of anticipation before the lift, then knocked back by the blast
    hp = 0.0
    if -0.25 < tu < 0.4:
        hp += 4.0 * math.sin(math.pi * clamp((tu + 0.25) / 0.65))
    if tc >= 0:
        hp -= 6.0 * snap(tc, 2 * F, 0.3, 0.3)
        extra['lift'] = 0.0
    extra['head_pitch'] = hp
    p = milo_church(g, extra)
    p = toon.pinch_nose(p, MB, 'r', 1.0)
    lift = snap(tu, 3 * F, 0.2, 0.2) if tu > 0 else 0.0
    return p, lift


def _s04_close(g):
    p, lift = _milo_s04(g)
    tc = g - CUE['fx_s04_aircannon']
    tb = g - CUE['s04_b2']
    off = add(S04B_OFF, (0.0, 0.0, 0.25 * smooth(tb / 1.5)))       # slow push
    cam = framed(add(_MH, off), _MH, S04B_FOV, S04B_HXY)
    if tc >= 0:
        cam = shake_screen(cam, tc, px=26, dur=0.35, freq=21)
        cam['fov'] = cam['fov'] * (1 + 0.12 * snap(tc, 3 * F, 0.2, 0.2))      # blown back a bit
    items = church_bg(g, cam, stare=0.0) + toon.avatar_items(MB, p) + SN.tape_on_mouth(MB, p, 1.0)
    items += finger_items(MB, p, lift)
    ov = []
    if tc >= 0:
        items += SN.nostril_blast(MB, p, tc, power=1.6, length=9)
        nz = np.asarray(toon.nose_point(MB, p, out=0.1), float)
        fw = np.asarray(toon.face_forward(MB, p), float)
        items += SN.shockwave_ring(tuple(nz + fw * 0.8), tuple(fw), tc, radius_max=5.5, life=0.45)
        ov.append(flash_ov(tc, alpha=0.85))
    if 0 <= g - CUE['w_unplug'] < 0.4:
        nz = pt_px(cam, toon.nose_point(MB, p, out=0.2))
        ov.append(fx('pop', (nz[0] - 190, nz[1] - 60), g - CUE['w_unplug'], size=80))
    fr = {'cam': cam, 'items': items, **look_in(), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, MB, p), 'nose': pt_px(cam, toon.nose_point(MB, p), 40)}
    return fr


def _s04_blast(g):
    """Profile from the aisle: squint, then ON fx_s04_aircannon the nostril cannon fires across the frame."""
    p, lift = _milo_s04(g)
    tc = g - CUE['fx_s04_aircannon']
    cam = framed(add(_MH, S04C_OFF), _MH, S04C_FOV, S04C_HXY)
    if tc >= 0:
        cam = shake_screen(cam, tc, px=28, dur=0.4, freq=21)
        cam['fov'] = cam['fov'] * (1 + 0.10 * snap(tc, 3 * F, 0.2, 0.2))
    items = church_bg(g, cam) + toon.avatar_items(MB, p) + SN.tape_on_mouth(MB, p, 1.0)
    items += finger_items(MB, p, lift)
    ov = []
    if tc >= 0:
        items += SN.nostril_blast(MB, p, tc, power=1.5, length=9)
        nz = np.asarray(toon.nose_point(MB, p, out=0.1), float)
        fw = np.asarray(toon.face_forward(MB, p), float)
        for j, dl in enumerate((0.0, 0.12)):
            items += SN.shockwave_ring(tuple(nz + fw * (1.2 + 3.0 * j)), tuple(fw), tc - dl, radius_max=1.6 + 1.2 * j,
                                       life=0.5, seed=j)
        for j in range(4):
            items += fx_ss.puff(tuple(nz + fw * (2.5 + 2.2 * j)), tc - 0.03 * j, seed=11 + j, size=0.7 + 0.25 * j)
        ov.append(flash_ov(tc, alpha=0.5))
    fr = {'cam': cam, 'items': items, **look_in(), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, MB, p)}
    return fr


def van_k(g):
    t0 = CUE['fx_s04_aircannon'] + S04C_HOLD + S04D_DELAY
    tm, km = VAN_K_MID
    if g <= tm:
        u = clamp((g - t0) / (tm - t0))
        return km * (0.35 * ease_out(u, 3.0) + 0.65 * u)          # a violent kick, then a steady climb
    u = clamp((g - tm) / (CUE['s04_b4'] - tm))
    return km + (VAN_K_END - km) * ease_in(u, 1.3)


def _s04_van(g):
    t0 = CUE['fx_s04_aircannon'] + S04C_HOLD
    tt = g - t0
    tl = tt - S04D_DELAY                       # since the van lifts
    k = van_k(g)
    # fast early, slowing high up: remap k for the arc (the helper is linear in k)
    pos, rot = C.van_tumble(k)
    vc = add(pos, (0.0, 1.2, 0.0))
    aim = lerp(CAM_S04D_AIM0, vc, S04D_LAG * smooth(tl / 0.3) if tl > 0 else 0.0)
    if tl > 0.5:
        aim = (aim[0], max(aim[1], S04D_AIM_MIN_Y), aim[2])        # never tilt down into the trees
    fov = lerp(S04D_FOV[0], S04D_FOV[1], smooth(tl / 1.5))
    cam = {'pos': CAM_S04D_POS, 'target': aim, 'fov': fov}
    cam = shake_screen(cam, tt - S04D_DELAY, px=24, dur=0.35)
    cam = shake_screen(cam, g - CUE['fx_s04_vantumble'], px=10, dur=0.25, seed=1.3)
    items = C.church_exterior_items(g, van=False, doors=1.0) + props_ss.prop('van', pos=pos, rot=rot, t=g)
    # shockwave from the doors racing past the lens
    items += SN.shockwave_ring((0.0, 2.4, 17.0), (0, 0.05, 1), tt + 0.1, radius_max=16, life=0.6)
    if tl >= 0:
        items += fx_ss.puff(EXT['van'], tl, seed=1, size=2.4)
        items += fx_ss.puff(add(EXT['van'], (-2.0, 0, 1.0)), tl - 0.05, seed=2, size=2.0)
        items += fx_ss.puff(add(EXT['van'], (2.5, 0, -0.5)), tl - 0.1, seed=3, size=1.8)
        items += fx_ss.puff(add(EXT['van'], (0.5, 0, -2.5)), tl - 0.02, seed=5, size=2.2)
        items += SN.shockwave_ring(add(EXT['van'], (0, 0.3, 0)), (0, 1, 0), tl, radius_max=9, life=0.55, seed=4)
    ov = []
    if tt < 0.2:
        ov.append(flash_ov(tt, alpha=0.35))
    vp = pt_px(cam, vc, 0)
    ov.append(fx('speed', (vp[0], vp[1]), tt, dir='radial', strength=max(0.0, 1 - tt / 0.8)))
    fr = {'cam': cam, 'items': items, **C.church_look('out', center=EXT['van'], radius=40), 'overlay': ov}
    # van size on screen: project its two ends
    a = project(cam, add(pos, (-3.0, 1.2, 0)))
    b = project(cam, add(pos, (3.0, 1.2, 0)))
    fr['_dbg'] = {'van': (vp[0], vp[1], round(math.hypot(a[0] - b[0], a[1] - b[1])))}
    return fr


def _s04_fuck(g):
    p = milo_church(g, {'head_tint': S04_TINT[1], 'face': 'worried', 'lift': 0.0, 'blink': 0.0})
    cam = framed(add(_MH, S04E_OFF), _MH, S04E_FOV, S04E_HXY)
    items = church_bg(CUE['s04_b4'], cam, stare=1.0, face='shocked') + toon.avatar_items(MB, p)
    items += SN.tape_on_mouth(MB, p, 1.0)
    fr = {'cam': cam, 'items': items, **look_in(), 'overlay': []}
    fr['_dbg'] = {'milo': head_px(cam, MB, p)}
    return fr


# ================================================================== S05
def s05(t, g):
    if g < CUE['s05_b2']:
        return _s05_idea(g)
    if g < CUE['s05_b3']:
        return _s05_pad(g)
    if g < CUE['fx_s05_sneeze_peak']:
        return _s05_face(g)
    if g < CUE['s05_b6']:
        return _s05_launch(g)
    if g < CUE['s05_b7']:
        return _s05_mars(g)
    return _s05_genius(g)


def _idea_pose(g):
    ts = g - CUE['fx_s05_scratch']
    tw = g - (CUE['fx_s05_scratch'] + 0.12)
    p = {'pos': IDEA_POS, 'yaw': 0.0, 'face': 'worried' if tw < 0 else 'excited',
         'lift': 0.01 * math.sin(g * 2.4), 'blink': 0.0}
    # brows snap: head pops up a touch
    p['head_pitch'] = -6.0 * snap(tw, 3 * F, 0.4, 0.25) if tw > 0 else 0.0
    if g > CUE['w_wait5'] + 0.05:
        p['blink'] = blink_at(g, 3.0, 0.3)
    k = g - CUE['w_know'] if 'w_know' in CUE else -1
    return p


def _s05_idea(g):
    p = _idea_pose(g)
    hc = toon.head_center(MILO, {'pos': IDEA_POS, 'yaw': 0.0})
    tw = g - (CUE['fx_s05_scratch'] + 0.12)
    fov = S05A_FOV * punch(tw, 0.14) * (1 - 0.06 * smooth((g - CUT['S05'][0]) / 1.2))
    cam = framed(add(hc, S05A_OFF), hc, fov, S05A_HXY)
    cam = shake_screen(cam, g - CUE['fx_s05_scratch'], px=10, dur=0.15)
    items = toon.avatar_items(MILO, p)
    ov = []
    if tw > 0:
        hp = head_px(cam, MILO, p)
        ov.append(fx('sparkle', (hp[0] + int(hp[2] * 0.7), hp[1] - int(hp[2] * 0.6)), tw, size=90, n=3))
        ov.append(fx('speed', (hp[0], hp[1]), tw, dir='radial', strength=max(0.0, 0.9 - tw * 1.2)))
    fr = {'cam': cam, 'items': items, 'sky': dict(IDEA_SKY),
          'light': {'dir': (-0.3, -0.6, -0.8), 'ambient': 0.66, 'key': 0.44},
          'post': {'bloom': 0.25, 'vignette': 0.25, 'saturation': 1.1}, 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p)}
    return fr


def bed_pose(g, face='neutral', extra=None):
    p = dict(L.MILO_BED_POSE)
    p['face'] = face
    p['blink'] = blink_at(g, 3.3, 0.4)
    p['lift'] = 0.0
    if extra:
        p.update(extra)
    return p


def tech_idle(g, extra=None):
    p = dict(L.TECH_POSE)
    p.update({'arm_r': (8, -8), 'elbow_r': 14, 'arm_l': (8, 8), 'elbow_l': 14, 'face': 'neutral',
              'blink': blink_at(g, 2.9, 1.1), 'lift': 0.012 * math.sin(g * 2.0)})
    if extra:
        p.update(extra)
    return p


def pad_cast(g, mp, sat_m=None, strap=True, tech=None, feather=None):
    items = toon.avatar_items(MILO, mp)
    if strap:
        items += L.head_strap(MILO, mp)
    if sat_m is not None:
        items += L.satellite_items(m=sat_m, t=g)
    if tech is not None:
        items += toon.avatar_items(TECH, tech)
    if feather is not None:
        hm = np.asarray(toon.hand_matrix(TECH, tech, 'r'), float)
        items += L.feather_to(tuple(hm[:3, 3]), feather[0], wiggle_t=feather[1], roll=FEATHER_ROLL)
    return items


def _s05_pad(g):
    tb = g - CUE['s05_b2']
    u = smooth(tb / (CUE['s05_b3'] - CUE['s05_b2']))
    mp = bed_pose(g, 'confident')
    hc = toon.head_center(MILO, mp)
    cam = framed(lerp(CAM_S05B_P0, CAM_S05B_P1, u), hc, S05B_FOV, S05B_HXY)
    cam['fov'] *= punch(g - CUE['w_rocket'], 0.15)
    tp = tech_idle(g, {'face': 'happy'})
    tp = toon.thumbs_up(tp, 'l', snap(g - CUE['w_booster'], 4 * F, 0.15) if g > CUE['w_booster'] else 0.0)
    items = L.launchpad_items(g) + pad_cast(g, mp, strap=False, tech=tp)
    fr = {'cam': cam, 'items': items, **L.launch_look(radius=20), 'overlay': []}
    fr['_dbg'] = {'milo': head_px_any(cam, MILO, mp), 'tech': head_px(cam, TECH, tp)}
    return fr


def _sat_strap_m(g, mp):
    """Satellite slams down on the forehead on w_satellite (from screen-top)."""
    M = np.asarray(L.sat_on_face(MILO, mp), float)
    td = g - CUE['w_satellite']
    if td >= 0:
        return M, True
    u = clamp((g - CUE['s05_b3']) / (CUE['w_satellite'] - CUE['s05_b3']))
    k = 1 - ease_in(u, 2.0)
    out = M.copy()
    out[:3, 3] = M[:3, 3] + np.array([-3.0, 3.5, 0.0]) * k
    return out, False


def _s05_face(g):
    tb = g - CUE['s05_b3']
    tick = g - CUE['fx_s05_tickle']
    tsn = g - CUE['fx_s05_sneeze']
    peak = CUE['fx_s05_sneeze_peak']
    face = 'deadpan'
    extra = {}
    if g >= CUE['s05_b4']:
        face = 'neutral'
    if tick > 0.08:
        face = 'eyes_squeeze'
        extra['head_yaw'] = 5.0 * math.sin(tick * 30) * min(1.0, tick / 0.2)
    if tsn > 0:                                     # "ah-": head cranes back, building
        a = ease_in(clamp(tsn / (peak - CUE['fx_s05_sneeze'])), 1.6)
        extra['head_pitch'] = -14.0 * a + vib(g, 2.0 * a)
        face = 'eyes_squeeze' if a > 0.35 else 'shocked'
    mp = bed_pose(g, face, extra)
    tu = g - CUE['w_face5']
    kd = 1.0 - smooth((g - CUE['s05_b4']) / 0.2)          # thumb comes down as the feather arrives
    if kd > 0 and tu > -0.1:
        k = snap(tu + 0.1, 4 * F, 0.15) * kd
        ch = np.asarray(toon.head_center(MILO, mp), float) + np.array([1.35, 0.0, 0.05])
        q = toon.reach(mp, 'l', tuple(ch + np.array([0.0, 1.25 * k, 0.0])), MILO)
        q['hand_l'] = 'thumb' if k > 0.3 else 'fist'
        mp = q
    sat_m, landed = _sat_strap_m(g, mp)
    cam = dict(CAM_S05C)
    if g >= CUE['s05_b4']:
        cam['fov'] = CAM_S05C['fov'] * (1 - S05D_PUSH * smooth((g - CUE['s05_b4']) / 0.9)) \
            * punch(tick, 0.08)
    td = g - CUE['w_satellite']
    cam = shake_screen(cam, td, px=12, dur=0.18)
    feather = None
    tp = tech_idle(g, {'face': 'neutral', 'head_pitch': 24, 'pos': TECH_AWAY})
    if g >= CUE['s05_b4']:
        tp = dict(L.TECH_POSE, blink=blink_at(g, 2.9, 1.1), face='smug', pos=TECH_TICKLE)
        tp = toon.reach(tp, 'r', add(FEATHER_GRIP, (0.0, 0.05 * math.sin(max(0.0, tick) * 26), 0.0)), TECH)
        tip = np.asarray(L.LAUNCH['tickle'], float)
        wig = 0.0
        if tick > 0:
            wig = tick
            tip = tip + np.array([0.0, 0.04 * math.sin(tick * 40), 0.12 * math.sin(tick * 26)])
        else:
            u = clamp((g - CUE['s05_b4']) / 0.25)
            tip = tip + np.array([1.4, 1.0, -1.2]) * (1 - ease_out(u))
        feather = (tuple(tip), wig)
    items = L.launchpad_items(g) + pad_cast(g, mp, sat_m=sat_m, strap=landed, tech=tp, feather=feather)
    ov = []
    if 0 <= td < 0.4:
        sp = pt_px(cam, sat_m[:3, 3])
        ov.append(fx('pop', (sp[0], sp[1]), td, size=120))
    if 0 <= tick < 0.6:
        nz = pt_px(cam, L.LAUNCH['nose'])
        ov.append(fx('sweatdrops', (nz[0] - 170, nz[1] - 140), tick, size=70, n=3))
    fr = {'cam': cam, 'items': items, **L.launch_look(radius=12), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px_any(cam, MILO, mp), 'sat': pt_px(cam, sat_m[:3, 3], 60)}
    return fr


def _s05_launch(g):
    tt = g - CUE['fx_s05_sneeze_peak']
    mp = bed_pose(g, 'eyes_squeeze', {'head_pitch': -10.0 * (1 - snap(tt, 3 * F, 0.3)), 'blink': 0.0})
    hc = np.asarray(toon.head_center(MILO, mp), float)
    Ms = L.sat_launch(tt)
    sp = Ms[:3, 3]
    cam = framed(tuple(hc + np.array(S05E_OFF)), hc, S05E_FOV, S05E_HXY)
    # tilt up after the satellite
    tgt = np.asarray(cam['target'], float)
    rise = max(0.0, float(sp[1]) - float(hc[1]) - 2.0)
    cam['target'] = tuple(tgt + np.array([0.0, S05E_FOLLOW * rise * smooth(tt / 0.25), 0.0]))
    cam = shake_screen(cam, tt, px=32, dur=0.45, freq=22, roll=3.0)
    cam = shake_screen(cam, g - CUE['fx_s05_rocket'], px=12, dur=0.2, seed=2)
    tp = tech_idle(g, {'face': 'shocked', 'head_pitch': -20, 'pos': TECH_AWAY})
    items = L.launchpad_items(g) + pad_cast(g, mp, sat_m=Ms, strap=True, tech=tp)
    # nose blast without the travelling rings (they would sit over his face from this angle)
    nz = np.asarray(toon.nose_point(MILO, mp, out=0.05), float)
    fw = np.asarray(toon.face_forward(MILO, mp), float)
    hs = toon.head_size(MILO, mp)
    items += SN.jet(tuple(nz), tuple(fw), tt, power=1.3, length=7.0, size=0.5 * hs, seed=50, n=12, spread=0.18,
                    rate=2.4)
    for j in range(1, 7):                       # smoke trail left behind the satellite (above his head only)
        tj = tt - 0.07 * j
        if tj > 0 and L.sat_launch(tj)[1, 3] > hc[1] + 2.2:
            pj = L.sat_launch(tj)[:3, 3]
            items += fx_ss.puff(tuple(pj), 0.07 * j + 0.05, seed=20 + j, size=0.6 + 0.08 * j)
    ov = [flash_ov(tt, alpha=0.7)]
    spx = pt_px(cam, sp, 60)
    if tt > 0.05:
        ov.append(fx('speed', (spx[0], spx[1]), tt, dir='up', strength=0.5))
    fr = {'cam': cam, 'items': items, **L.launch_look(radius=20), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px_any(cam, MILO, mp), 'sat': spx}
    return fr


def _s05_mars(g):
    t0 = CUE['s05_b6']
    bt = CUE['fx_s05_bonk'] - t0
    ts = g - t0
    cam = dict(S.CAMS['mars'])
    tb = g - CUE['fx_s05_bonk']
    cam = shake_screen(cam, tb, px=22, dur=0.3)
    if tb >= 0:
        cam['fov'] = cam['fov'] * punch(tb, 0.10)
    items = S.space_scene(ts, 'mars', bonk_t=bt)
    ov = []
    if tb >= 0:
        hit = pt_px(cam, S.MARS['hit'])
        ov.append(fx('stars', (hit[0], hit[1] - 40), tb, size=170))
        ov.append(fx('pop', (hit[0], hit[1]), tb, size=160))
    fr = {'cam': cam, 'items': items, **S.SPACE_LOOK, 'overlay': ov}
    M, _hit = S.sat_bonk(ts, bt)
    fr['_dbg'] = {'sat': pt_px(cam, M[:3, 3], 60), 'mars': pt_px(cam, S.MARS['center'], 0)}
    return fr


def _s05_genius(g):
    tb = g - CUE['s05_b7']
    tbr = g - CUE['fx_s05_brass']
    mp = bed_pose(g, 'confident', {'head_yaw': 0.0})
    tp = dict(L.TECH_POSE)
    tp.update(TECH_CLAP)
    tp = toon.crouch(tp, TECH_CROUCH)
    tp = toon.clap(tp, t=max(0.0, tb - 0.15), rate=2.6)
    tp.update({'face': 'excited', 'blink': blink_at(g, 2.6, 0.5)})
    hc = np.asarray(toon.head_center(MILO, mp), float)
    cam = framed(tuple(hc + np.array(S05G_OFF)), tuple(hc), S05G_FOV, S05G_HXY)
    cam['fov'] = cam['fov'] * (1 - 0.035 * smooth(tb / 1.6)) * (punch(tbr, 0.08) if tbr > 0 else 1.0)
    items = L.launchpad_items(g) + pad_cast(g, mp, strap=True, tech=tp)
    ov = []
    if tbr >= 0:
        hp = head_px_any(cam, MILO, mp)
        ov.append(fx('sparkle', (hp[0] - int(hp[2] * 1.0), hp[1] - int(hp[2] * 0.3)), tbr, size=100, n=3))
    fr = {'cam': cam, 'items': items, **L.launch_look(radius=14), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px_any(cam, MILO, mp), 'tech': head_px(cam, TECH, tp)}
    return fr


# ================================================================== S06
def _topdown_cam(mp, fov, hxy=(540, 600), up=S06_UP):
    hc = np.asarray(toon.head_center(MILO, mp), float)
    # above the face, slightly toward the feet so the face reads upright (screen-up = top of the head = -X)
    pos = hc + np.array([0.9, up, 0.0])
    return framed(pos, hc, fov, hxy)


def s06(t, g):
    if g < CUE['s06_b2']:
        return _s06_worried(g)
    if g < CUE['s06_b3']:
        return _s06_blueprint(g)
    return _s06_grin(g)


def _s06_worried(g):
    tb = g - CUT['S06'][0]
    mp = bed_pose(g, 'worried', {'look': (0.0, 0.0)})
    w = 1 - snap(tb, 4 * F, 0.12, 0.25)            # whip-pan in from screen right
    cam = _topdown_cam(mp, S06A_FOV * (1 - 0.04 * smooth(tb / 0.8)))
    sh = np.array([0.0, 0.0, S06A_WHIP * w])          # whip-pan: slide the camera sideways (no rotation)
    cam['pos'] = tuple(np.asarray(cam['pos']) + sh)
    cam['target'] = tuple(np.asarray(cam['target']) + sh)
    items = L.launchpad_items(g) + pad_cast(g, mp, strap=True)
    ov = [fx('speed', (540, 600), tb, dir='radial', strength=max(0.0, 1 - tb / 0.3))]
    fr = {'cam': cam, 'items': items, **L.launch_look(radius=10), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px_any(cam, MILO, mp)}
    return fr


def _s06_blueprint(g):
    tb = g - CUE['s06_b2']
    pose = dict(L.BLUEPRINT_POSE, pos=L.LAUNCH['tech_bp'], yaw=L.LAUNCH['yaw']['tech_bp'])
    k = 0.75 + 0.25 * snap(tb, 4 * F, 0.15, 0.25)
    pose['arm_l'] = (BP_ARM * k, -16)
    pose['arm_r'] = (BP_ARM * k, -16)
    pose['blink'] = blink_at(g, 2.5, 0.2)
    pose['lift'] = 0.01 * math.sin(g * 2.5)
    talk = CUE['w_launch6'] < g < CUE['w_probe6'] + 0.3
    pose['face'] = 'excited'
    if talk:
        pose['mouth'] = 0.7 if int(g * 9) % 2 == 0 else 0.15
    pos, rot = L.blueprint_hold(TECH, pose)
    bp_c = add(pos, (0, 0, 0))
    bpref = add(L.blueprint_hold(TECH, dict(pose, arm_l=(BP_ARM, -16), arm_r=(BP_ARM, -16)))[0], (0, 0, 0))
    dv = np.array(BP_CAM_DIR, float)
    dv = dv / np.linalg.norm(dv) * BP_DIST
    cam = framed(add(bpref, dv), bpref, BP_FOV, BP_HXY)
    cam['fov'] = BP_FOV * (1 - 0.05 * smooth(tb / 1.6)) * punch(g - CUE['w_probe6'], 0.07)
    items = L.launchpad_items(g) + toon.avatar_items(TECH, pose) + L.blueprint_items(pos, rot)
    ov = []
    tp = g - CUE['w_probe6']
    if tp >= 0:
        # little twinkle at the arrow tip (right edge of the sheet)
        yaw = math.radians(rot[0])
        right = np.array([math.cos(yaw), 0.0, -math.sin(yaw)])
        tip = np.asarray(pos) + right * 1.05 + np.array([0, 0.35, 0])
        tpx = pt_px(cam, tip)
        ov.append(fx('sparkle', (tpx[0], tpx[1]), tp, size=70, n=2))
    fr = {'cam': cam, 'items': items, **L.launch_look(center=L.LAUNCH['tech_bp'], radius=10), 'overlay': ov}
    yaw = math.radians(rot[0])
    right = np.array([math.cos(yaw), 0.0, -math.sin(yaw)])
    c = np.asarray(pos)
    a = project(cam, tuple(c - right * 1.3 + np.array([0, 0.9, 0])))
    b = project(cam, tuple(c + right * 1.3 - np.array([0, 0.9, 0])))
    fr['_dbg'] = {'tech': head_px(cam, TECH, pose), 'bp_tl': (a[0], a[1], 0), 'bp_br': (b[0], b[1], 0),
                  'bp_w': (abs(b[0] - a[0]), abs(b[1] - a[1]))}
    return fr


def _s06_grin(g):
    tp = g - CUE['w_perfect']
    tr = g - CUE['fx_s06_riser']
    face = 'grin_wide' if tp >= 2 * F else 'worried'
    mp = bed_pose(g, face, {'blink': 0.0 if tp > 0 else blink_at(g, 3.3, 0.4)})
    k = snap(tp, 3 * F, 0.2, 0.2)
    mp['head_pitch'] = -5.0 * k
    end = CUT['S06'][1]
    u = smooth(clamp((g - CUE['s06_b4']) / (end - CUE['s06_b4'] - 0.1)))
    fov = lerp(S06C_FOV[0], S06C_FOV[1], 0.18 * k + 0.82 * u)
    cam = _topdown_cam(mp, fov)
    if tr > 0:
        cam = shake(cam, 0.05, amp=0.004 * min(1.0, tr / 1.5), dur=1.0, freq=0, roll=0)
        cam['roll'] = cam.get('roll', 0.0) + vib(g, 0.6 * min(1.0, tr / 1.6))
    items = L.launchpad_items(g) + pad_cast(g, mp, strap=True)
    ov = []
    if tr > 0:
        hm = np.asarray(toon.head_matrix(MILO, mp), float)
        for sx, ph in ((-toon.EYE_X, 0.0), (toon.EYE_X, 0.35)):
            e = hm @ np.array([sx + 0.03, toon.EYE_Y + 0.03, 0.33, 1.0])
            ep = pt_px(cam, e[:3])
            ov.append(fx('sparkle', (ep[0], ep[1]), tr + ph, size=40 + 30 * min(1.0, tr), n=1))
    fr = {'cam': cam, 'items': items, **L.launch_look(radius=10), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px_any(cam, MILO, mp)}
    return fr


SHOTS = {'S04': s04, 'S05': s05, 'S06': s06}
