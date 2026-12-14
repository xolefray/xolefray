"""shots_a.py - ACT A, S01-S03: the funeral.  Milo feels a sneeze, pinches his nose, tapes his mouth, his head
inflates, ear jets launch the casket through the stained-glass window.  Owner: ANIMATOR A.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  All cameras / placements are module-level
constants (CAM_*, *_OFF, *_FOV ...) so the director can nudge them.  fr['_dbg'] carries measured faces (probe.py).

Setups
    S01 A  cut          reverse wide from the chancel, fast push over the pews toward Milo (frame 0 mid-push)
    S01 B  s01_b2       SNAP-ZOOM close-up: sneeze anticipation (worried brows, head tips back in twitches)
    S01 C  s01_b3       close two-shot: the pinch snaps on (w_pinch), eyes squeeze; neighbour glances over
    S02 A  cut          same close two-shot: confident brows; tape roll comes up, strip RIPPED on fx_s02_rip
    S02 B  s02_b2       tight close: the strip SLAPS over his mouth on fx_s02_slap (shake)
    S02 C  s02_b3       medium: rigid thumbs-up (left hand), still pinching, confident
    S03 A  cut          medium front: head inflates 1->3 + red on fx_s03_balloon, camera pulls back, neighbours lean
    S03 B  s03_b2       wider front: EAR JETS on fx_s03_jet, hats / heads blown, shake
    S03 C  s03_b3       altar cam: jets hit the casket, it lifts off the bier, rises (heads follow)
    S03 D  s03_b4       closer on the window: the casket rockets through ON fx_s03_glass, shards, hold on the hole
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project, mat_trs
import toon
import props_sn as SN
import set_church as C
from set_church import CHURCH

F = 1.0 / FPS
MILO = 'milo_black'
MI = CHURCH['milo_index']
NEIGH = 21              # seat right next to Milo (his left, screen left in front cams): mourner4
ACROSS = 16             # across the aisle (his right)
BEHIND = 28             # directly behind him
FRONT = 12              # directly in front of him

# ================================================================== placements + cameras (director-tweakable)
_MH = tuple(float(v) for v in toon.head_center(MILO, C.milo_pose()))       # (3.1, 3.82, -7.69)
# S01 A: reverse wide from the chancel, pushing toward Milo (head held at S01A_HXY on screen)
# frame 0: from behind the casket (lid + flower spray across the lower-middle, above the caption band), packed pews
# behind; Milo in a gap (S01A_SKIP), the only head tilted back sniffing.  Push over the casket to him.
CAM_S01A_P0 = (-1.0, 6.0, -30.5)
CAM_S01A_P1 = (-0.6, 5.7, -16.2)
S01A_FOV = (48.0, 36.0)
S01A_HXY0 = (540, 560)
S01A_HXY1 = (590, 560)
S01A_PUSH = 1.3                    # seconds of the push (eased, already moving on frame 0)
S01A_ARC = 2.2                      # extra camera height mid-push (clears the casket spray)
S01A_SKIP = (4, FRONT)              # the two seats between the casket and Milo (keeps the gap open)
# S01 B: snap-zoom close-up (offset from his head)
S01B_OFF = (-0.9, 0.25, -4.6)
S01B_FOV = (72.0, 49.0, 45.0)       # from, snapped, slow push end
S01B_HXY = (560, 600)
# S01 C / S02 A: close two-shot (neighbour on screen left)
S01C_OFF = (-1.2, 1.0, -6.4)
S01C_FOV = 40.0
S01C_HXY = (540, 560)
THUMB_LOCAL = (-0.1, 0.12, 0.8)  # thumbs-up fist rel. to the left shoulder (body frame), as toon.thumbs_up
PINCH_DX = -0.15                   # pinch fist offset to his right of the nose (x head sizes, world X)
# S02 B: tight close for the slap
S02B_OFF = (0.4, 0.15, -4.4)
S02B_FOV = 44.0
S02B_HXY = (560, 620)
# S02 C: medium, thumbs-up
S02C_OFF = (0.5, 1.3, -6.0)
S02C_FOV = 44.0
S02C_HXY = (565, 470)
# S03 A: inflate (camera pulls back as the head grows)
S03A_OFF0 = (-0.9, 0.5, -6.2)
S03A_OFF1 = (-2.6, 1.9, -10.5)
S03A_FOV = 44.0
S03A_HXY0 = (560, 560)
S03A_HXY1 = (560, 590)
# S03 B: ear jets, wider
S03B_OFF = (-2.7, 1.7, -11.0)
S03B_FOV = 64.0
S03B_HXY = (540, 570)
# S03 C: altar cam (casket + window, casket lifted out of the caption band)
CAM_S03C = {'pos': (0.6, 5.0, -6.5), 'target': (0.0, 5.2, -29.0), 'fov': 62}
# S03 D: closer on the window
CAM_S03D = {'pos': (0.6, 8.0, -12.0), 'target': (0.0, 8.0, -31.0), 'fov': 60}
CAM_S03C_OTS = (7.0, 8.0, -2.0)    # S03 b3 opener: over his shoulder, red head lower-right, jets lead to the casket
S03C_OTS_FOV = 72.0
S03C_OTS_HXY = (380, 760)
S03C_OTS_DUR = 0.45
CASKET_HOVER = (0.0, 6.8, -24.6)    # where the casket hangs on the jets before it rockets
JET_SRC = ((-3.4, 2.2, -10.5), (4.2, 2.4, -10.5))   # jet streams entering the altar cam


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
    if isinstance(a, (tuple, list)):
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


def blink_at(t, period=3.0, phase=0.0):
    u = (t + phase) % period
    return math.sin(math.pi * u / 0.16) if u < 0.16 else 0.0


def vib(g, amp, seed=0.0, hz=23.0):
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


def pt_px(cam, xyz, size=30):
    p = project(cam, tuple(float(v) for v in xyz))
    return round(p[0]), round(p[1]), size


def framed(pos, head, fov, hxy=(540, 600)):
    """Camera at pos, fov, aimed so that world point `head` lands at screen hxy (2 correction passes)."""
    cam = {'pos': tuple(pos), 'target': tuple(head), 'fov': fov}
    fwd = np.array(head, float) - np.array(pos, float)
    dist = float(np.linalg.norm(fwd))
    fwd /= dist
    right = np.cross(fwd, (0.0, 1.0, 0.0))
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    tgt = np.array(head, float)
    upp = dist * math.tan(math.radians(fov / 2)) / 960.0          # world units per pixel at the head
    for _ in range(2):
        cam['target'] = tuple(tgt)
        x, y, _d = project(cam, head)
        tgt = tgt + right * (x - hxy[0]) * upp - up * (y - hxy[1]) * upp
    cam['target'] = tuple(float(v) for v in tgt)
    return cam


def flash_ov(t, color='white', alpha=0.7):
    return {'kind': 'fx', 'name': 'flash', 'xy': (540, 700), 't': t, 'color': color, 'alpha': alpha,
            'clip_band': False}


def look_in(center=None, radius=14):
    return C.church_look('in', center=center if center is not None else CHURCH['milo_seat'], radius=radius)


# ---------------------------------------------------------------- mourners with life
_IDX = [i for i in range(len(CHURCH['seats'])) if i != MI]
_HATKEYS = ('fedcrown', 'fedband', 'fedbrim', 'pillbox')


def yaw_to(p, target):
    """head_yaw (deg, clamped) that turns a pose's head toward a world point."""
    dx = target[0] - p['pos'][0]
    dz = target[2] - p['pos'][2]
    a = math.degrees(math.atan2(dx, dz)) - p.get('yaw', 0.0)
    a = (a + 180.0) % 360.0 - 180.0
    return max(-75.0, min(75.0, a))


def glance(p, k, target=None, pitch=None):
    """blend pose head toward target by k (0..1)."""
    if k <= 0:
        return p
    target = target if target is not None else _MH
    y = yaw_to(p, target)
    p['head_yaw'] = lerp(p.get('head_yaw', 0.0), y, k)
    if pitch is not None:
        p['head_pitch'] = lerp(p.get('head_pitch', 0.0), pitch, k)
    return p


def lean_in(p, k):
    """neighbour leans toward Milo and stares (k 0..1)."""
    p['roll'] = p.get('roll', 0.0) - 15.0 * k
    glance(p, k, pitch=6.0)
    if k > 0.5:
        p['face'] = 'shocked' if p.get('_shock') else 'worried'
    return p


def _is_hat(it):
    mk = it.get('mesh_key')
    return bool(mk) and len(mk) > 1 and mk[1] in _HATKEYS


def mourner_set(g, cam, mods=None, hat_fly=None, skip=()):
    """All seated mourners (culled for cam) with their own breathing / sniffles; mods[i](pose, i) tweaks seat i.
    hat_fly(i, style, pose) -> 4x4 world matrix replacing the hat's head frame, or None (hat stays on)."""
    out = []
    poses = C.mourner_poses(g)
    for i, (st, p) in zip(_IDX, poses):
        if i in skip:
            continue
        pos = p['pos']
        if cam is not None:
            px, py, dep = project(cam, (pos[0], pos[1] + 2.4, pos[2]))
            if dep <= 0 or px < -500 or px > 1580 or py < -500 or py > 2820:
                continue
        r = np.random.default_rng([77, i])
        ph = float(r.uniform(0, 10))
        per = float(r.uniform(3.2, 5.5))
        u = (g + ph) % per
        if i % 3 == 0 and u < 0.35:                      # sniffle: quick head jerk up then back
            p['head_pitch'] = p.get('head_pitch', 0.0) - 7.0 * math.sin(math.pi * u / 0.35)
        p['lift'] = 0.015 * math.sin(g * 2.1 + ph)       # breathing
        if mods and i in mods:
            p = mods[i](p, i) or p
        items = toon.avatar_items(st, p)
        if hat_fly is not None:
            M = hat_fly(i, st, p)
            if M is not None:
                hm = np.asarray(toon.head_matrix(st, p))
                inv = np.linalg.inv(hm)
                keep = []
                for it in items:
                    if _is_hat(it):
                        it = dict(it)
                        it['m'] = M @ inv @ np.asarray(it['m'])
                    keep.append(it)
                items = keep
        out += items
    return out


def milo_items(p, tape=None, jets=None):
    out = toon.avatar_items(MILO, p)
    if tape is not None:
        out += SN.tape_on_mouth(MILO, p, tape)
    if jets is not None:
        out += SN.ear_jets(MILO, p, jets[0], power=jets[1], length=jets[2])
    return out


def base_milo(g, extra=None):
    p = C.milo_pose()
    p['lift'] = 0.012 * math.sin(g * 2.3)
    p['blink'] = blink_at(g, 3.1, 0.7)
    if extra:
        p.update(extra)
    return p


def pinched(p, k=1.0, side='r'):
    """pinch from the side of the nose (PINCH_DX) so the forearm does not cover the mouth / tape."""
    q = toon.pinch_nose(p, MILO, side, 1.0)
    tgt = add(toon.nose_point(MILO, p, out=0.12), (PINCH_DX * toon.head_size(MILO, p), 0.0, 0.0))
    r = toon.reach(p, side, tgt, MILO)
    for key in ('arm_', 'elbow_', 'twist_'):
        q[key + side] = r.get(key + side, q.get(key + side))
    if k < 1.0:
        a0 = p.get('arm_' + side, (0.0, 0.0))
        a0 = a0 if isinstance(a0, (tuple, list)) else (float(a0), 0.0)
        f, sd = q['arm_' + side]
        q['arm_' + side] = (a0[0] + (f - a0[0]) * k, a0[1] + (sd - a0[1]) * k)
        q['elbow_' + side] = float(p.get('elbow_' + side, 0.0) or 0.0) * (1 - k) + q['elbow_' + side] * k
        q['twist_' + side] = float(p.get('twist_' + side, 0.0) or 0.0) * (1 - k) + q['twist_' + side] * k
    q['hand_' + side] = 'fist'
    return q


def pinch_k(g):
    """the pinch snaps on at w_pinch (3 frames, small overshoot)."""
    return min(1.0, snap(g - CUE['w_pinch'] + 2 * F, 3 * F, 0.0, 0.1))


# ================================================================== S01
def s01(t, g):
    if g < CUE['s01_b2']:
        return _s01_wide(g)
    if g < CUE['s01_b3']:
        return _s01_close(g)
    return _s01_pinch(g)


def _s01_wide(g):
    x0 = 0.07
    u = (smooth((g + x0 * S01A_PUSH) / S01A_PUSH) - smooth(x0)) / (1 - smooth(x0))   # frame 0 already moving
    pos = lerp(CAM_S01A_P0, CAM_S01A_P1, u)
    pos = add(pos, (0.0, S01A_ARC * math.sin(math.pi * clamp(u * 1.25)), 0.0))   # hop over the flower spray
    fov = lerp(S01A_FOV[0], S01A_FOV[1], u)
    pos = add(pos, (0.0, 0.0, 0.25 * clamp((g - S01A_PUSH) / 1.0)))   # keep drifting
    # the hook: head tilted back, nose up, little sniffs (everyone else looks down)
    sn = (g * 2.6) % 1.0
    sniff = 4.0 * math.sin(math.pi * sn / 0.18) if sn < 0.18 else 0.0
    p = base_milo(g, {'face': 'worried', 'head_pitch': -22.0 - sniff, 'look': (0.0, 0.5)})
    hc = toon.head_center(MILO, C.milo_pose())
    cam = framed(pos, hc, fov, lerp(S01A_HXY0, S01A_HXY1, u))
    items = C.church_items(g) + mourner_set(g, cam, skip=S01A_SKIP) + milo_items(p)
    fr = {'cam': cam, 'items': items, **look_in(radius=20)}
    cx, cy, cz = CHURCH['casket']
    fr['_dbg'] = {'milo': head_px(cam, MILO, p), 'casket_lid': pt_px(cam, (cx, cy + 2.2, cz), 120)}
    return fr


def _s01_close(g):
    tb = g - CUE['s01_b2']
    z = snap(tb, 4 * F, 0.10, 0.25)
    fov = lerp(S01B_FOV[0], S01B_FOV[1], z)
    fov = lerp(fov, S01B_FOV[2], smooth((tb - 0.2) / 0.8))
    # sneeze anticipation: head tips back in steps (ah.. ah..), brows worried, mouth opening
    tip = (-4.0 * snap(g - CUE['w_sneeze'], 3 * F, 0.3) - 5.0 * snap(g - CUE['w_coming'], 3 * F, 0.3)
           - 7.0 * snap(g - CUE['fx_s01_inhale'], 3 * F, 0.4))
    tw = g - CUE['fx_s01_inhale']
    p = base_milo(g, {'face': 'worried', 'head_pitch': 2.0 + tip, 'blink': 0.0,
                      'look': (0.0, 0.25)})
    if g >= CUE['w_sneeze']:
        p['face'] = 'shocked'
        p['mouth'] = 0.25 + 0.35 * smooth((g - CUE['w_sneeze']) / 0.6)
    if 0 <= tw:
        p['head_roll'] = 0
        p['head_yaw'] = vib(g, 2.0, 1.0)
        p['blink'] = 0.45                                   # eyes narrowing: the sneeze face
    p['flush'] = 0.25 * smooth((g - CUE['w_sneeze']) / 0.8)
    hc = toon.head_center(MILO, C.milo_pose())
    cam = framed(add(hc, S01B_OFF), hc, fov, S01B_HXY)
    items = C.church_items(g) + mourner_set(g, cam, skip=(FRONT,)) + milo_items(p)
    ov = []
    if 0 <= tb < 0.3:
        ov.append({'kind': 'fx', 'name': 'speed', 'xy': (S01B_HXY[0], S01B_HXY[1]), 't': tb, 'dir': 'radial',
                   'strength': 1.0 - tb / 0.3})
    if g >= CUE['w_coming']:
        hp = head_px(cam, MILO, p)
        ov.append({'kind': 'fx', 'name': 'sweatdrops', 'xy': (hp[0] + 40, hp[1] - hp[2] * 0.25),
                   't': g - CUE['w_coming'], 'size': 90, 'n': 2})
    fr = {'cam': cam, 'items': items, **look_in(), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p)}
    return fr


def _neigh_glance(g, t0, hold=1.4, k_amp=1.0):
    """0..1 glance envelope: snaps over at t0, holds, drifts back."""
    a = snap(g - t0, 4 * F, 0.15)
    b = smooth((g - t0 - hold) / 0.35)
    return k_amp * a * (1 - b)


def _two_shot(g, p, extra_items=(), mods=None, fov=None, off=None, hxy=None, hit=None):
    hc = toon.head_center(MILO, C.milo_pose())
    cam = framed(add(hc, off or S01C_OFF), hc, fov or S01C_FOV, hxy or S01C_HXY)
    if hit is not None:
        cam = shake(cam, g - hit[0], hit[1], hit[2])
    items = C.church_items(g) + mourner_set(g, cam, mods, skip=(FRONT,)) + milo_items(p, *extra_items)
    return cam, items


def _s01_pinch(g):
    k = pinch_k(g)
    p = base_milo(g, {'face': 'shocked' if k < 0.5 else 'eyes_squeeze', 'mouth': 0.5 if k < 0.5 else None,
                      'head_pitch': -12.0 + 12.0 * k})
    p = pinched(p, k)
    if k >= 1.0:                                           # straining: tiny vibration
        p['head_yaw'] = vib(g, 1.6, 0.3)
        p['roll'] = vib(g, 0.6, 2.1)
    gl = _neigh_glance(g, CUE['w_pinch'] + 0.15, 3.0)
    gl2 = _neigh_glance(g, CUE['w_nose'] + 0.2, 3.0)
    mods = {NEIGH: lambda q, i: glance(q, gl, pitch=6.0), 29: lambda q, i: glance(q, gl2, pitch=10.0)}
    tb = g - CUE['s01_b3']
    fov = S01C_FOV * (1 - 0.04 * smooth(tb / 1.4))
    cam, items = _two_shot(g, p, mods=mods, fov=fov)
    fr = {'cam': cam, 'items': items, **look_in()}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p), 'neigh': _seat_face(cam, NEIGH, g, mods)}
    return fr


def _seat_face(cam, i, g, mods=None):
    j = _IDX.index(i)
    st, p = C.mourner_poses(g)[j]
    if mods and i in mods:
        p = mods[i](p, i) or p
    return head_px(cam, st, p)


# ================================================================== S02
def _tape_roll_items(hand_M, k_pull, drop_t=None, g=0.0):
    """roll held in the left mitt; after the rip it drops out of frame."""
    M = np.asarray(hand_M)
    pos = tuple(M[:3, 3] + M[:3, 2] * 0.18 - M[:3, 1] * 0.05)
    if drop_t is not None and drop_t > 0:
        pos = add(pos, (0.0, -9.8 * 0.5 * drop_t * drop_t - 1.0 * drop_t, -0.6 * drop_t))
        return SN.duct_tape(pos, (70, 400 * drop_t, 0), k=0.0, scale=1.0)
    return SN.duct_tape(pos, (70, 0, 0), k=k_pull, scale=1.0)


def s02(t, g):
    if g < CUE['s02_b2']:
        return _s02_rip(g)
    if g < CUE['s02_b3']:
        return _s02_slap(g)
    return _s02_thumb(g)


def _s02_left_hand(p, g):
    """Left hand: brings the roll up (w_semigenius), pulls the tail, RIPS a strip on fx_s02_rip."""
    tr = CUE['fx_s02_rip']
    up = snap(g - (CUE['w_semigenius'] + 0.05), 5 * F, 0.1)
    chest = add(toon.head_center(MILO, C.milo_pose()), (0.42, -0.6, -0.95))
    pull = add(chest, (0.15, 0.12, 0.0))
    rip = add(chest, (0.38, 0.62, -0.05))
    if g < tr:
        tgt = lerp(chest, pull, smooth((g - (tr - 0.35)) / 0.3))
    else:
        tgt = lerp(pull, rip, snap(g - tr, 2 * F, 0.2, 0.15))
    q = toon.reach(p, 'l', tgt, MILO)
    if up < 1.0:
        f, sd = q['arm_l']
        q['arm_l'] = (f * up, sd * up)
        q['elbow_l'] = q['elbow_l'] * up
        q['twist_l'] = q.get('twist_l', 0.0) * up
    q['hand_l'] = 'fist'
    return q


def _s02_rip(g):
    tb = g - CUE['s02_b1']
    conf = snap(tb - 0.12, 3 * F, 0.2)
    p = base_milo(g, {'face': 'eyes_squeeze' if conf < 0.5 else 'confident', 'head_pitch': -3.0 * conf})
    p = pinched(p, 1.0)
    p['head_yaw'] = vib(g, 0.8, 0.3) - 6.0 * conf          # cocky little turn to camera
    show_roll = g >= CUE['w_semigenius']
    if show_roll:
        p = _s02_left_hand(p, g)
    gl = _neigh_glance(g, CUE['s02_b1'] - 0.5, 0.6, 1.0)
    mods = {NEIGH: lambda q, i: glance(q, gl, pitch=6.0), 29: lambda q, i: glance(q, gl, pitch=10.0)}
    fov = S01C_FOV * (0.96 - 0.06 * smooth(tb / 1.7))       # tiny push
    cam, items = _two_shot(g, p, mods=mods, fov=fov, hit=(CUE['fx_s02_rip'], 0.05, 0.12))
    if show_roll:
        hm = toon.hand_matrix(MILO, p, 'l')
        tr = g - CUE['fx_s02_rip']
        k_pull = 0.1 + 0.3 * smooth((g - (CUE['fx_s02_rip'] - 0.35)) / 0.3)
        items += _tape_roll_items(hm, k_pull, tr if tr > 0 else None, g)
        if tr >= 0:
            items += _strip_in_hand(hm)
    fr = {'cam': cam, 'items': items, **look_in()}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p)}
    return fr


def _strip_in_hand(hm, flip=False):
    M = np.asarray(hm)
    pos = add(M[:3, 3], (-0.3, 0.16, -0.12))
    return SN.duct_tape(pos, (180, 8, -10), k=1.0, scale=1.2)


def _s02_slap(g):
    ts = g - CUE['fx_s02_slap']
    kt = clamp((ts + 2 * F) / (3 * F))                     # tape lands 1 frame after the slap cue
    p = base_milo(g, {'face': 'shocked' if ts < 0.05 else 'confident', 'head_pitch': 3.0 * snap(ts, 2 * F, 0.5)})
    p = pinched(p, 1.0)
    p['head_yaw'] = -4.0 + vib(g, 0.6, 0.9)
    # left hand presses the strip on (screen-left end), then drops away
    away = smooth((ts - 0.28) / 0.22)
    mp = toon.mouth_point(MILO, p, out=0.12 + 0.45 * (1 - kt))
    hc = toon.head_center(MILO, p)
    press = add(mp, (0.24, -0.02, 0.0))
    rest = add(hc, (0.7, -2.2, -0.4))
    tgt = lerp(press, rest, away)
    p = toon.reach(p, 'l', tgt, MILO)
    p['hand_l'] = None
    if ts > 0.35:
        p['blink'] = blink_at(g, 2.7, 1.0)
    tb = g - CUE['s02_b2']
    fov = S02B_FOV * (1 - 0.05 * smooth(tb / 1.5)) * (1 - 0.04 * snap(ts, 2 * F, 0.3) * (1 - smooth((ts - 0.1) / 0.3)))
    gl = _neigh_glance(g, CUE['fx_s02_slap'] + 0.15, 2.0)
    mods = {NEIGH: lambda q, i: lean_in(q, max(gl, 0.6)), 29: lambda q, i: glance(q, gl, pitch=10.0)}
    cam, items = _two_shot(g, p, (kt,), mods=mods, fov=fov, off=S02B_OFF, hxy=S02B_HXY,
                           hit=(CUE['fx_s02_slap'], 0.07, 3 * F + 0.02))
    ov = []
    if 0 <= ts < 0.3:
        hp = pt_px(cam, toon.mouth_point(MILO, p, 0.2))
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': (hp[0], hp[1]), 't': ts, 'size': 150})
    fr = {'cam': cam, 'items': items, **look_in(), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p), 'tape': pt_px(cam, toon.mouth_point(MILO, p), 60)}
    return fr


def _s02_thumb(g):
    tb = g - CUE['s02_b3']
    k = snap(tb - F, 4 * F, 0.15, 0.2)
    p = base_milo(g, {'face': 'confident', 'head_pitch': -2.0, 'head_yaw': -5.0})
    p = pinched(p, 1.0)
    f, a, el, tw = toon._arm_solve('l', np.array(THUMB_LOCAL))
    p.update(arm_l=(f * k, a * k), elbow_l=el * min(1.0, k), twist_l=tw * min(1.0, k))
    p['hand_l'] = 'thumb' if k > 0.3 else 'fist'
    # rigid little "zero sound" nod on w_zero2
    p['head_pitch'] += 4.0 * math.sin(math.pi * clamp((g - CUE['w_zero2']) / 0.25))
    fov = S02C_FOV * (1 - 0.06 * smooth(tb / 1.5))
    gl = _neigh_glance(g, CUE['s02_b3'] + 0.3, 3.0)
    mods = {NEIGH: lambda q, i: glance(q, gl, pitch=6.0), 29: lambda q, i: glance(q, gl, pitch=10.0),
            ACROSS: lambda q, i: glance(q, _neigh_glance(g, CUE['w_escapes'] - 0.3, 3.0, 0.8))}
    cam, items = _two_shot(g, p, (1.0,), mods=mods, fov=fov, off=S02C_OFF, hxy=S02C_HXY)
    ov = []
    if tb > 0.2:
        hm = np.asarray(toon.hand_matrix(MILO, p, 'l'))
        hp = pt_px(cam, hm[:3, 3] + np.array([0.1, 0.65, 0]))
        ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': (hp[0], hp[1]), 't': tb - 0.2, 'size': 70, 'n': 2})
    fr = {'cam': cam, 'items': items, **look_in(), 'overlay': ov}
    hm = np.asarray(toon.hand_matrix(MILO, p, 'l'))
    fr['_dbg'] = {'milo': head_px(cam, MILO, p), 'thumb': pt_px(cam, hm[:3, 3], 50), 'neigh': _seat_face(cam, NEIGH, g, mods)}
    return fr


# ================================================================== S03
def head_grow(g):
    """head_scale + tint: 1 -> 3 from fx_s03_balloon, eased with little wobbles (latex stretch)."""
    tb = g - CUE['fx_s03_balloon']
    if tb <= 0:
        return 1.0, 0.0
    dur = CUE['w_beach'] + 0.25 - CUE['fx_s03_balloon']
    u = clamp(tb / dur)
    base = 1.0 + 2.0 * (1 - (1 - u) ** 1.6)
    wob = 0.10 * math.sin(tb * 2 * math.pi * 3.2) * (1 - u) * min(1.0, tb / 0.15)
    s = base + wob
    if tb > dur:                                            # final overshoot + settle on "ball"
        v = tb - dur
        s = 3.0 + 0.16 * math.exp(-4.0 * v) * math.sin(v * 2 * math.pi * 2.6)
    tint = smooth(tb / (dur * 0.8))
    return s, tint


def _lean_away(k, sgn, pitch=None):
    def f(q, i):
        q['roll'] = q.get('roll', 0.0) + sgn * 16.0 * k
        q['face'] = 'shocked' if k > 0.3 else q.get('face')
        glance(q, min(1.0, k * 1.3), pitch=-6.0 if pitch is None else pitch)
        return q
    return f


def _s03_milo(g, hs, tint):
    p = base_milo(g, {'face': 'eyes_squeeze', 'head_scale': hs, 'head_tint': tint,
                      'head_yaw': vib(g, 1.2, 0.7), 'roll': vib(g, 0.5, 1.7)})
    if hs < 2.0:
        p = pinched(p, 1.0)
    else:                                                    # arm can't reach: the hand slips, straining
        q = pinched(dict(p, head_scale=2.0), 1.0)
        p.update(arm_r=q['arm_r'], elbow_r=q['elbow_r'] + 6.0 * min(1.0, hs - 2.0), twist_r=q.get('twist_r', 0.0),
                 hand_r='fist')
        f, sd = p['arm_r']
        p['arm_r'] = (f + 10.0 * min(1.0, hs - 2.0) + vib(g, 2.0, 3.3), sd)
    return p


def s03(t, g):
    if g < CUE['s03_b2']:
        return _s03_inflate(g)
    if g < CUE['s03_b3']:
        return _s03_jets(g)
    if g < CUE['s03_b3'] + S03C_OTS_DUR:
        return _s03_ots(g)
    if g < CUE['s03_b4']:
        return _s03_altar(g)
    return _s03_window(g)


def _s03_inflate(g):
    hs, tint = head_grow(g)
    p = _s03_milo(g, hs, tint)
    k = clamp((hs - 1.0) / 2.0)
    u = smooth(k)
    hc0 = toon.head_center(MILO, C.milo_pose())
    hc = toon.head_center(MILO, p)
    aim = lerp(hc0, hc, 0.85)
    cam = framed(add(hc0, lerp(S03A_OFF0, S03A_OFF1, u)), aim, S03A_FOV, lerp(S03A_HXY0, S03A_HXY1, u))
    lean = smooth((hs - 1.5) / 1.2)
    mods = {NEIGH: _lean_away(lean, 1.0), ACROSS: _lean_away(lean * 0.6, -1.0),
            BEHIND: _lean_away(lean * 0.8, 1.0, 10.0), 29: _lean_away(lean * 0.7, 1.0, 10.0)}
    items = C.church_items(g) + mourner_set(g, cam, mods, skip=(FRONT, 4)) + milo_items(p, 1.0)
    fr = {'cam': cam, 'items': items, **look_in(radius=16)}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p), 'neigh': _seat_face(cam, NEIGH, g, mods)}
    return fr


def _hat_blow(g, t0):
    """hats on seats in the jet path fly off along the jet."""
    def f(i, st, p):
        if i not in (17, 18, 23, 14):
            return None
        tt = g - t0 - (0.08 if i in (17, 23) else 0.16)
        if tt <= 0:
            return None
        sgn = -1.0 if p['pos'][0] < 0 else 1.0
        hm = np.asarray(toon.head_matrix(st, p))
        d = (sgn * (7.0 * tt + 3.0 * tt * tt), 3.2 * tt - 2.0 * tt * tt, 0.8 * tt)
        M = mat_trs(add(hm[:3, 3], d), (sgn * 380.0 * tt, 0.0, sgn * -260.0 * tt))
        return M @ np.diag([np.linalg.norm(hm[:3, 0]), np.linalg.norm(hm[:3, 1]), np.linalg.norm(hm[:3, 2]), 1.0])
    return f


def _s03_jets(g):
    hs, tint = head_grow(g)
    tj = g - CUE['fx_s03_jet']
    p = _s03_milo(g, hs, tint)
    p['face'] = 'eyes_squeeze'
    hc0 = toon.head_center(MILO, C.milo_pose())
    hc = toon.head_center(MILO, p)
    tb = g - CUE['s03_b2']
    fov = S03B_FOV * (1 - 0.08 * snap(tj, 3 * F, 0.2)) * (1 - 0.05 * smooth(tb / 1.4))
    cam = framed(add(hc0, S03B_OFF), hc, fov, S03B_HXY)
    cam = shake(cam, tj, 0.22, 0.45, seed=1.0)
    if tj > 0.45:
        cam = shake(cam, 0.05 + (tj % 0.2) * 0.2, 0.04, 0.3, seed=2.0, roll=0.3)   # rumble
    blow = smooth(tj / 0.12) if tj > 0 else 0.0
    mods = {NEIGH: _lean_away(1.0 + 0.6 * blow, 1.0, -2.0), ACROSS: _lean_away(0.6 + 0.8 * blow, -1.0),
            BEHIND: _lean_away(0.9, 1.0, 10.0), 29: _lean_away(0.8, 1.0, 10.0),
            22: _lean_away(blow, 1.0), 17: _lean_away(blow, -1.0)}
    for i in mods:
        f0 = mods[i]
        mods[i] = (lambda f0: (lambda q, i: _hair_shake(f0(q, i), g, blow, i)))(f0)
    jets = (tj, 1.0 + 0.8 * smooth(tj / 0.25), 3.6 * hs * (0.4 + 0.6 * smooth(tj / 0.2))) if tj > 0 else None
    items = C.church_items(g) + mourner_set(g, cam, mods, _hat_blow(g, CUE['fx_s03_jet']), skip=(FRONT, 4)) + milo_items(p, 1.0, jets)
    ov = []
    if 0 <= tj < 0.2:
        ov.append(flash_ov(tj, 'white', 0.35))
    if tj > 0:
        ov.append({'kind': 'fx', 'name': 'speed', 'xy': (540, 520), 't': tj, 'dir': 'radial', 'strength': 0.6})
    fr = {'cam': cam, 'items': items, **look_in(radius=18), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p), 'neigh': _seat_face(cam, NEIGH, g, mods)}
    return fr


def _hair_shake(q, g, blow, i):
    if blow > 0:
        q['head_yaw'] = q.get('head_yaw', 0.0) + 5.0 * blow * math.sin(g * 40.0 + i)
        q['blink'] = 1.0 if blow > 0.5 else q.get('blink', 0.0)
    return q


# ---------------------------------------------------------------- casket flight (shared by S03 C/D)
def casket_state(g):
    """-> (pos, rot, visible).  Lifts on s03_b3, hangs on the jets, rockets into the hole on fx_s03_glass."""
    t0 = CUE['s03_b3'] - 0.12
    tl = CUE['w_casket']
    th = CUE['fx_s03_glass']
    base = CHURCH['casket']
    if g < t0:
        return base, (0, 0, 0), True
    if g < tl:
        u = (g - t0) / (tl - t0)
        lift = ease_out(u, 2.0)
        pos = lerp(base, CASKET_HOVER, lift)
        pos = add(pos, (vib(g, 0.06, 1.0), vib(g, 0.05, 2.0), 0.0))
        rot = (90.0 * smooth(u), -18.0 * lift + vib(g, 3.0, 4.0), vib(g, 4.0, 5.0))
        return pos, rot, True
    hole = CHURCH['window_hole']
    end = add(hole, (0.0, -1.05, 0.0))
    u = (g - tl) / (th - tl)
    if u <= 1.0:
        k = ease_in(u, 2.4)
        pos = lerp(CASKET_HOVER, end, k)
        pos = add(pos, (vib(g, 0.05 * (1 - k), 1.0), 0.0, 0.0))
        rot = (90.0, -18.0 - 22.0 * k, 25.0 * k)
        return pos, rot, True
    ta = g - th                                            # through and away into the sky
    v = 70.0
    pos = add(end, (0.0, 4.0 * ta, -v * ta))
    return pos, (90.0, -40.0, 25.0 + 200 * ta), ta < 0.2


def _broken(g):
    th = CUE['fx_s03_glass']
    if g < th - F:
        return 0.0
    return 0.45 * clamp((g - th + F) / (2 * F))


def _altar_items(g, cam, mods=None):
    pos, rot, vis = casket_state(g)
    th = CUE['fx_s03_glass']
    items = C.church_items(g, broken=_broken(g), casket=False)
    if vis:
        items += C.casket_items(pos, rot=rot)
    tb = g - th
    if tb >= 0:
        items += C.shards(tb, dir=(0, 0.3, -1))
        items += C.shards(tb, dir=(0, 0.2, 1), n=16, speed=6, seed=9, ground=CHURCH['chancel_y'] + 0.05)
    items += mourner_set(g, cam, mods)
    return items, pos


def _heads_follow(g, target):
    def f(q, i):
        q['head_pitch'] = -14.0
        return glance(q, 1.0, target, pitch=-18.0)
    return f


def _altar_jets(g):
    tj = g - CUE['fx_s03_jet']
    pos, rot, vis = casket_state(g)
    cc = C.casket_center(pos, rot)
    out = []
    fade = 1.0 - smooth((g - CUE['w_casket'] - 0.2) / 0.4)
    if fade <= 0:
        return out
    for j, src in enumerate(JET_SRC):
        d = np.array(cc) - np.array(src)
        L = float(np.linalg.norm(d)) * (0.95 * fade)
        out += SN.jet(src, tuple(d), tj, power=1.4, length=L, size=0.8, seed=31 + j, n=22, spread=0.07)
    return out


def aimed_jets(p, g, target, power=1.7):
    """both ear jets bent forward onto target (he aims them)."""
    tj = g - CUE['fx_s03_jet']
    hsz = toon.head_size(MILO, p)
    out = []
    for j, (e, d) in enumerate(toon.ear_points(MILO, p)):
        v = np.array(target, float) - np.array(e, float)
        L = float(np.linalg.norm(v))
        dd = v / L + 0.45 * np.array(d)
        out += SN.jet(e, tuple(dd), tj, power=power, length=L * 0.95, size=0.5 * hsz, seed=41 + j, n=20,
                      spread=0.1)
    return out


def _s03_ots(g):
    hs, tint = head_grow(g)
    p = _s03_milo(g, hs, tint)
    pos, rot, vis = casket_state(g)
    cc = C.casket_center(pos, rot)
    hc = toon.head_center(MILO, p)
    cam = framed(CAM_S03C_OTS, hc, S03C_OTS_FOV * (1 - 0.04 * smooth((g - CUE['s03_b3']) / S03C_OTS_DUR)),
                 S03C_OTS_HXY)
    cam = shake(cam, g - CUE['s03_b3'], 0.10, 0.3, seed=6.0)
    mods = {i: _heads_follow(g, cc) for i in range(40) if i not in (NEIGH, ACROSS)}
    mods[NEIGH] = _lean_away(1.4, 1.0)
    mods[ACROSS] = _lean_away(1.2, -1.0)
    items, _ = _altar_items(g, cam, mods)
    items += milo_items(p, 1.0) + aimed_jets(p, g, cc)
    fr = {'cam': cam, 'items': items, **look_in(radius=20)}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p), 'casket': pt_px(cam, cc, 200)}
    return fr


def _s03_altar(g):
    tb = g - CUE['s03_b3']
    cam = dict(CAM_S03C)
    cam['fov'] = CAM_S03C['fov'] * (1 - 0.05 * smooth(tb / 1.3))
    cam = shake(cam, tb, 0.12, 0.35, seed=3.0)
    cam = shake(cam, g - CUE['w_casket'], 0.10, 0.3, seed=4.0)
    pos, rot, vis = casket_state(g)
    cc = C.casket_center(pos, rot)
    mods = {i: _heads_follow(g, cc) for i in range(40)}
    items, pos = _altar_items(g, cam, mods)
    items += _altar_jets(g)
    fr = {'cam': cam, 'items': items, **C.church_look('in')}
    fr['_dbg'] = {'casket': pt_px(cam, cc, 200), 'hole': pt_px(cam, CHURCH['window_hole'], 200)}
    return fr


def _s03_window(g):
    th = CUE['fx_s03_glass']
    tb = g - CUE['s03_b4']
    cam = dict(CAM_S03D)
    cam['fov'] = CAM_S03D['fov'] * (1 - 0.04 * smooth(tb / 1.4)) * (1 - 0.07 * snap(g - th, 3 * F, 0.25))
    cam = shake(cam, g - th, 0.35, 0.3, seed=5.0, roll=2.5)
    pos, rot, vis = casket_state(g)
    cc = C.casket_center(pos, rot)
    mods = {i: _heads_follow(g, cc if g < th else CHURCH['window_hole']) for i in range(40)}
    items, pos = _altar_items(g, cam, mods)
    ov = []
    if 0 <= g - th < 0.2:
        hp = pt_px(cam, CHURCH['window_hole'])
        ov.append(flash_ov(g - th, 'white', 0.6))
        ov.append({'kind': 'fx', 'name': 'snap', 'xy': (hp[0], hp[1]), 't': g - th, 'size': 200})
    fr = {'cam': cam, 'items': items, **C.church_look('in', glass=1.0 - 0.3 * clamp((g - th) / 0.3)), 'overlay': ov}
    fr['_dbg'] = {'casket': pt_px(cam, cc, 200), 'hole': pt_px(cam, CHURCH['window_hole'], 200)}
    return fr


SHOTS = {'S01': s01, 'S02': s02, 'S03': s03}
