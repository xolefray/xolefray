"""shots_a.py - ACT A, S01-S03: doorknob zap + skeleton flash, the semigenius pole slap, the bolt that kills the
block, the cop launched into the hedge.  Owner: ANIMATOR A.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  All cameras / placements are module-level
constants (CAM_*, MILO_*) so the director can nudge them.  fr['_dbg'] carries measured faces (probe.py).
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from world import look, blend
from engine import project, trans, rot_x, rot_y, rot_z
import toon
import fx_ss as FX
import set_city as SC
from set_city import CITY

F = 1.0 / FPS
SPK = FX.spiked_style('milo')          # Milo with the hair removed (spike_hair goes on top)
COP_NOHAT = dict(toon.TOON_STYLES['cop'], hat=None)

# ================================================================== placements + cameras (director-tweakable)
# S01 b1: hand creeping to the brass knob, crackle already jumping on frame 0
MILO_S01A = {'pos': CITY['door_stand'], 'yaw': 235.0}
CAM_S01A = {'pos': (-5.59, 2.46, -1.2), 'target': (-0.59, 3.0, -0.39), 'fov': 51}
# S01 b2: blown back off the door, facing us: the skeleton flash
MILO_S01B = {'pos': (0.55, CITY['door_stand'][1], 1.25), 'yaw': 12.0}
CAM_S01B = {'pos': (-0.9, 3.9, 12.6), 'target': (0.45, 2.75, 1.0), 'fov': 40}
# S02 b1: angry close-up (snap zoom on the whoosh)
MILO_S02A = {'pos': (CITY['pole_stand'][0], CITY['pole_stand'][1], CITY['pole_stand'][2]), 'yaw': 18.0}
CAM_S02A = {'pos': (2.9, 4.7, 9.4), 'target': (2.85, 4.62, 1.9), 'fov': 52}
S02A_FOV_END = 31.0
S02A_HEAD_Y = 660            # screen y the head centre is held at through the snap zoom
# S02 b2: profile-ish slap on the hero streetlight, full pole visible
MILO_S02B = {'pos': CITY['pole_stand'], 'yaw': CITY['yaw']['pole_stand']}
CAM_S02B = {'pos': (10.5, 3.8, 8.0), 'target': (3.8, 4.5, 1.9), 'fov': 60}
# S03 b1: A = close, the bolt erupts from his hands past the camera; B (from w_shoots) = over the shoulder, the
# bolt crosses the street diagonally into the transformer
CAM_S03A = {'pos': (8.5, 4.0, -1.0), 'target': (3.6, 3.65, 2.2), 'fov': 48}
CAM_S03A2 = {'pos': (-4.58, 6.5, -0.01), 'target': (5.4, 3.02, 4.16), 'fov': 66.3}
MILO_S03A = {'pos': CITY['pole_stand'], 'yaw': 90.0}
# S03 b2: blackout wide
CAM_S03B = {'pos': (-6.6, 7.6, -0.6), 'target': (5.6, 3.6, 4.6), 'fov': 72}   # wider over-the-shoulder: block + sky
# S03 b3: cop grabs Milo's shoulder (night medium two-shot)
MILO_S03C = {'pos': (CITY['pole_stand'][0] - 0.4, CITY['pole_stand'][1], 0.9), 'yaw': 8.0}
COP_S03C = (CITY['pole_stand'][0] + 1.0, CITY['pole_stand'][1], 0.7)     # on Milo's right (+X, screen right)
CAM_S03C = {'pos': (3.4, 4.5, 13.0), 'target': (3.0, 3.85, 0.8), 'fov': 38}
# S03 b4: launch arc into the hedge, hold on the legs
CAM_S03D = {'pos': (-29.66, 5.41, 14.58), 'target': (-21.98, 4.78, 11.81), 'fov': 20}   # telephoto down the sidewalk
CAM_S03E = {'pos': (11.2, 3.4, 14.5), 'target': (12.2, 3.1, 0.9), 'fov': 40}   # the hedge, from "bush"
COP_HEDGE = (12.4, 2.45, 0.95)        # cop body middle when stuck in the hedge (head down, legs up)
COP_HEDGE_PITCH = 172.0


# ================================================================== helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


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


def fidx(g):
    return int(math.floor(g * FPS + 1e-6))


def shake(cam, t, amp=0.15, dur=0.25, freq=19.0, seed=0.0, roll=1.5):
    """Deterministic camera shake (t = seconds since the hit)."""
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


def multi_shake(cam, g, hits):
    for (cue_t, amp, dur, seed) in hits:
        cam = shake(cam, g - cue_t, amp, dur, seed=seed)
    return cam


def blink_at(t, period=3.0, phase=0.0):
    u = (t + phase) % period
    return math.sin(math.pi * u / 0.16) if u < 0.16 else 0.0


def head_px(cam, style, pose):
    """(x, y, head height px) from part_matrices (same as tools/probe.face_px)."""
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


def to_local(pose, w):
    """world point -> body-local (relative to pos, yaw removed)."""
    p = np.asarray(w, float) - np.asarray(pose['pos'], float)
    y = math.radians(pose.get('yaw', 0.0))
    c, s = math.cos(y), math.sin(y)
    # rot_y(yaw) maps local -> world: x' = c x + s z, z' = -s x + c z  -> inverse
    return (c * p[0] - s * p[2], p[1], s * p[0] + c * p[2])


def aim(pose, side, world_pt):
    """arm angles (fwd, side) pointing the straight arm `side` at world_pt."""
    loc = to_local(pose, world_pt)
    return toon._arm_aim(side, loc)


def fingertip(style, pose, side='r', ext=0.2):
    M = np.asarray(toon.hand_matrix(style, pose, side))
    return tuple((M @ np.array([0.0, -ext, 0.0, 1.0]))[:3])


def hand_pt(style, pose, side='r'):
    M = np.asarray(toon.hand_matrix(style, pose, side))
    return tuple(M[:3, 3])


def milo(pose, xray=False, spiked=True, t=0.0):
    st = SPK if spiked else 'milo'
    if xray:
        out = FX.xray_items(st, pose, 1.0, t)
    else:
        out = toon.avatar_items(st, pose)
    if spiked:
        out = out + FX.spike_hair('milo', pose)
    return out


# ---------------------------------------------------------------- city pieces that move (pole sway, hedge shake)
_SPLIT = {}


def _xyz(it):
    if 'm' in it:
        m = np.asarray(it['m'])
        return m[:3, 3]
    return np.asarray(it.get('pos', (0, 0, 0)), float)


def _is_pole(p):
    return abs(p[0] - SC.HERO_POLE[0]) < 0.6 and 0.5 < p[2] < 4.2 and p[1] > 0.5


def _is_hedge(p):
    return SC.HEDGE_X0 - 0.2 < p[0] < SC.HEDGE_X1 + 0.2 and 0.0 < p[2] < 1.8 and 1.2 < p[1] < 3.0


def city_split(time):
    """-> (static items, pole items, hedge items) for this time. Cached; never mutate."""
    if time not in _SPLIT:
        rest, pole, hedge = [], [], []
        for it in SC.city_items(time):
            p = _xyz(it)
            if _is_pole(p):
                pole.append(it)
            elif _is_hedge(p):
                hedge.append(it)
            else:
                rest.append(it)
        _SPLIT[time] = (rest, pole, hedge)
    return _SPLIT[time]


def _movem(it, M):
    o = dict(it)
    if 'm' in it:
        o['m'] = M @ np.asarray(it['m'])
    else:
        from engine import mat_trs
        o['m'] = M @ mat_trs(it.get('pos', (0, 0, 0)), it.get('rot', (0, 0, 0)))
        o.pop('pos', None)
        o.pop('rot', None)
    return o


def city(time, pole_sway=0.0, hedge_jolt=(0.0, 0.0, 0.0), pole_axis='x'):
    rest, pole, hedge = city_split(time)
    out = list(rest)
    if abs(pole_sway) > 1e-4:
        b = SC.HERO_POLE
        M = trans(b[0], b[1], b[2]) @ (rot_z(pole_sway) if pole_axis == 'x' else rot_x(pole_sway)) @ trans(-b[0], -b[1], -b[2])
        out += [_movem(i, M) for i in pole]
    else:
        out += pole
    if any(abs(v) > 1e-4 for v in hedge_jolt):
        M = trans(*hedge_jolt)
        out += [_movem(i, M) for i in hedge]
    else:
        out += hedge
    return out


def flash_ov(t, color=(200, 245, 255), alpha=0.85):
    return {'kind': 'fx', 'name': 'flash', 'xy': (540, 700), 't': t, 'color': color, 'alpha': alpha, 'clip_band': False}


DAY = look('day', center=CITY['door_stand'], radius=26)
NIGHT = look('night', center=CITY['door_stand'], radius=26)


def lk(name, center, radius=26, **kw):
    return look(name, center=center, radius=radius, **kw)


# ================================================================== S01
def s01(t, g):
    if g < CUE['fx_s01_zap']:
        return _s01_knob(g)
    return _s01_xray(g)


def _s01_knob(g):
    """Frame 0: close on the knob + fingertip with the crackle, Milo's face big and high. Hand creeps in."""
    tz = CUE['fx_s01_zap']
    u = clamp((g - CUT['S01'][0]) / (tz - CUT['S01'][0]))      # 0 .. 1 toward contact
    gap = 0.42 * (1 - u) ** 1.4 + 0.02
    knob = CITY['doorknob']
    p = dict(MILO_S01A, face='neutral', head_pitch=6, head_yaw=-8, look=(-0.35, -0.25),
             blink=blink_at(g, 3.0, 1.4), arm_l=(4, 6), elbow_l=10)
    # aim the right arm at the knob, then back the hand off by `gap` along the arm via a small elbow bend
    yr = math.radians(p['yaw'])
    p['pos'] = add(p['pos'], (-math.sin(yr) * gap, 0.0, -math.cos(yr) * gap))
    p['arm_r'] = aim(p, 'r', knob)
    p['elbow_r'] = 4
    # brows creep up as the crackle grows (worried on the last third)
    if u > 0.62:
        p['face'] = 'worried'
    tip = fingertip('milo', p, 'r', 0.16)
    tq = g - CUT['S01'][0]
    items = city('day') + toon.avatar_items('milo', p)
    kk = 0.55 + 0.45 * u
    items += FX.arcs(knob, tq, seed=3, n=4, radius=0.32 + 0.1 * u, k=kk)
    items += FX.arcs(tip, tq + 0.5, seed=8, n=3, radius=0.22, k=kk * 0.8)
    items += FX.bolt(tip, (knob[0] + 0.1, knob[1], knob[2] + 0.08), tq, seed=11, width=0.035 + 0.03 * u, jag=1.4,
                     branches=1, k=kk)
    cam = dict(CAM_S01A)
    cam['fov'] = CAM_S01A['fov'] - 3.0 * smooth(u)                 # slow push toward the contact
    fr = {'cam': cam, 'items': items, **lk('day', MILO_S01A['pos'], 18)}
    fr['_dbg'] = {'milo': head_px(cam, 'milo', p), 'knob': pt_px(cam, knob), 'tip': pt_px(cam, tip)}
    return fr


# flicker pattern from the zap: list of (start, end) frames (relative to the zap frame) where the SKELETON shows
def _xray_frames():
    on = []
    n = 0
    # 1.05 .. ~2.2: 2-3 frame alternation
    pat = [3, 2, 2, 3, 2, 2, 3, 2, 2, 2, 3, 2, 2, 3]
    s = True
    for d in pat:
        if s:
            on.append((n, n + d))
        n += d
        s = not s
    return on


_XRAY_ON = _xray_frames()


def xray_state(g):
    """-> (xray on?, seconds since this skeleton burst started or None)."""
    zf = fidx(CUE['fx_s01_zap'] + 1e-4)
    n = fidx(g) - zf
    for a, b in _XRAY_ON:
        if a <= n < b:
            return True, (n - a) * F
    sk = CUE['w_skeleton']
    if sk <= g < sk + 0.30:                       # "skeleton": skeleton wins, steady
        return True, g - sk
    if sk + 0.30 <= g < CUE['fx_s01_flash']:       # quick flutter into the flash
        k = fidx(g) - fidx(sk + 0.30)
        return (k % 4) < 2, ((k % 4) * F if (k % 4) < 2 else None)
    fl = CUE['fx_s01_flash']
    if fl <= g < fl + 0.30:                        # "flashes": skeleton + biggest flash
        return True, g - fl
    if fl + 0.30 <= g < fl + 0.40:
        return (fidx(g) % 2) == 0, None
    return False, None


def _s01_xray(g):
    tz = g - CUE['fx_s01_zap']
    on, since = xray_state(g)
    end_calm = CUE['fx_s01_flash'] + 0.40
    calm = g >= end_calm
    n = fidx(g)
    rng = np.random.default_rng([101, n])
    jit = rng.uniform(-1, 1, 6)
    k_in = snap(tz, 3 * F, 0.15)
    if not calm:
        p = dict(MILO_S01B, face='scream' if on else 'shocked',
                 arm_l=(55 * k_in + 6 * jit[0], 62 * k_in + 6 * jit[1]),
                 arm_r=(55 * k_in + 6 * jit[2], 62 * k_in + 6 * jit[3]),
                 elbow_l=8, elbow_r=8, leg_l=(0, 10 * k_in), leg_r=(0, 10 * k_in),
                 head_pitch=-10 * k_in + 3 * jit[4], roll=2.5 * jit[5], lift=0.08 * abs(jit[0]))
    else:
        tc = g - end_calm
        a = 1 - smooth(tc / 0.18)
        p = dict(MILO_S01B, face='shocked', arm_l=(30 * a + 4, 20 * a + 8), arm_r=(30 * a + 4, 20 * a + 8),
                 elbow_l=6, elbow_r=6, leg_l=(0, 4), leg_r=(0, 4), head_pitch=-3, blink=blink_at(tc, 9.0, 8.7))
    items = city('day') + milo(p, xray=on, spiked=True, t=tz)
    if not calm and on:
        items += FX.arcs(add(toon.head_center(SPK, p), (0, 0.2, 0)), tz, seed=21, n=3, radius=0.9, k=0.8)
    # smoke after the flash: two puffs off the hair + a hand
    if g >= CUE['fx_s01_flash'] + 0.15:
        ts = g - CUE['fx_s01_flash'] - 0.15
        hc = toon.head_center(SPK, p)
        items += FX.puff(add(hc, (0.15, 0.9 + 0.5 * ts, 0.0)), ts, seed=5, size=0.55, color=(150, 150, 156))
        items += FX.puff(add(hc, (-0.35, 0.7 + 0.4 * ts, 0.1)), ts - 0.12, seed=6, size=0.4, color=(170, 170, 176))
    # look: day, darkened + cooled on skeleton frames so the bones pop
    if on:
        L = lk('night', p['pos'])
        L['sky'] = dict(L['sky'], top=(6, 14, 50), horizon=(20, 40, 100), bottom=(20, 40, 100), stars=0.0)
        L['light'] = dict(L['light'], ambient=0.5, key=0.25)
        L['post'] = dict(L['post'], bloom=0.45, grade=(120, 150, 215), vignette=0.35)
    else:
        L = lk('day', p['pos'])
    cam = dict(CAM_S01B)
    cam['fov'] = CAM_S01B['fov'] * (1 - 0.06 * smooth((g - CUE['w_skeleton']) / 0.12)) * (1 - 0.05 * smooth((g - CUE['fx_s01_flash']) / 0.1))
    cam = multi_shake(cam, g, [(CUE['fx_s01_zap'], 0.35, 0.45, 0.0), (CUE['w_skeleton'], 0.2, 0.25, 1.0),
                               (CUE['fx_s01_flash'], 0.25, 0.4, 2.0)])
    ov = []
    if on and since is not None and since < 0.2:
        strong = abs(g - CUE['fx_s01_zap']) < 0.1 or abs(g - CUE['fx_s01_flash']) < 0.25 or abs(g - CUE['w_skeleton']) < 0.2
        ov.append(flash_ov(since, color=(150, 230, 255), alpha=0.42 if strong else 0.22))
    fr = {'cam': cam, 'items': items, **L, 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, SPK, p)}
    return fr


# ================================================================== S02
def s02(t, g):
    if g < CUE['fx_s02_clang'] - 0.27:
        return _s02_face(g)
    return _s02_pole(g)


def _s02_face(g):
    tw = g - CUE['fx_s02_whoosh']
    z = snap(tw, 4 * F, 0.10, 0.25)
    fov = lerp(CAM_S02A['fov'], S02A_FOV_END, z)
    fov *= 1 - 0.05 * smooth((g - CUE['w_semigenius']) / 0.8)           # tiny push on "semigenius"
    p = dict(MILO_S02A, face='angry', head_pitch=-3, look=(0.0, 0.0), arm_l=(2, 6), arm_r=(2, 6),
             blink=blink_at(g - CUE['fx_s02_whoosh'], 2.6, 1.9))
    # small head tilt snap on "semigenius"
    p['roll'] = -3.0 * snap(g - CUE['w_semigenius'], 3 * F, 0.2)
    items = city('day') + milo(p)
    # keep the head centre at S02A_HEAD_Y while the fov snaps: aim the camera below the head
    hc = np.array(toon.head_center(SPK, p))
    cp = np.array(CAM_S02A['pos'])
    dist = float(np.linalg.norm(hc - cp))
    dy = dist * math.tan(math.radians(fov / 2)) * (960 - S02A_HEAD_Y) / 960.0
    cam = dict(CAM_S02A, fov=fov, target=tuple(hc - np.array([0.0, dy, 0.0])))
    fr = {'cam': cam, 'items': items, **lk('day', p['pos'], 20)}
    ov = []
    if 0 <= tw < 0.3:
        ov.append({'kind': 'fx', 'name': 'speed', 'xy': (520, 640), 't': tw, 'dir': 'radial', 'strength': 1.0 - tw / 0.3})
    fr['overlay'] = ov
    fr['_dbg'] = {'milo': head_px(cam, SPK, p)}
    return fr


def _s02_pole(g):
    tc = g - CUE['fx_s02_clang']
    p = dict(MILO_S02B, face='angry', head_pitch=-2, blink=blink_at(g, 2.7, 0.4))
    hit = CITY['pole_hit']
    if tc < 0:                                          # wind-up: both arms swing back (4-5 frames), hold
        k = snap(tc + 0.27, 5 * F, 0.12)
        p.update(arm_l=(-45 * k, 8 * k), arm_r=(-45 * k, 8 * k), elbow_l=12 * k, elbow_r=12 * k, bend=-6 * k,
                 head_pitch=-4)
    else:
        k = snap(tc, 2 * F, 0.06, 0.15)
        p['arm_l'] = lerp((-45, 8), aim(p, 'l', add(hit, (0, 0.1, -0.15))), k)
        p['arm_r'] = lerp((-45, 8), aim(p, 'r', add(hit, (0, -0.1, 0.15))), k)
        p.update(elbow_l=4, elbow_r=4, bend=6 * k)
        if tc > 0.05:
            p['face'] = 'angry' if tc < 0.9 else 'excited'
    sway = 0.0
    if tc >= 0:
        sway = -2.6 * math.exp(-3.2 * tc) * math.sin(2 * math.pi * 3.2 * tc)
    items = city('day', pole_sway=sway, pole_axis='x') + milo(p)
    ov = []
    if tc >= 0:
        # arcs crawl up the pole: a head of crackle climbing from the hands to the lamp
        b = SC.HERO_POLE
        for i in range(3):
            y = hit[1] + (7.6 - hit[1]) * clamp((tc - 0.08 * i) / 0.9)
            if tc - 0.08 * i > 0:
                items += FX.arcs((b[0], y, b[2]), tc + i * 0.3, seed=40 + i, n=3, radius=0.55, k=0.9)
        items += FX.arcs(hit, tc, seed=31, n=5, radius=0.7, k=1.0)
        items += FX.sparks(hit, tc, seed=4, n=14, speed=7.0)
        for side in ('l', 'r'):
            items += FX.arcs(hand_pt(SPK, p, side), tc + 0.2, seed=50 + (side == 'r'), n=2, radius=0.3, k=0.8)
        if tc < 0.2:
            ov.append(flash_ov(tc, alpha=0.6))
    cam = dict(CAM_S02B)
    cam = multi_shake(cam, g, [(CUE['fx_s02_clang'], 0.3, 0.35, 0.5), (CUE['w_drain'], 0.08, 0.3, 1.5)])
    fr = {'cam': cam, 'items': items, **lk('day', p['pos'], 22), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, SPK, p), 'hit': pt_px(cam, hit), 'lamp': pt_px(cam, CITY['pole_lamp'])}
    return fr


# ================================================================== S03
S03_OTS = 0.5      # the over-the-shoulder setup starts halfway between the crack and "hand"


def s03(t, g):
    if g < CUE['fx_s03_transformer']:
        return _s03_bolt(g)
    if g < CUE['s03_b3']:
        return _s03_blackout(g)
    if g < CUE['fx_s03_launch']:
        return _s03_grab(g)
    return _s03_launch(g)


def _slap_pose(face='angry'):
    p = dict(MILO_S03A, face=face, bend=6)
    hit = CITY['pole_hit']
    p['arm_l'] = aim(p, 'l', add(hit, (0, 0.1, -0.15)))
    p['arm_r'] = aim(p, 'r', add(hit, (0, -0.1, 0.15)))
    p.update(elbow_l=4, elbow_r=4)
    return p


def _s03_bolt(g):
    tb = g - CUE['fx_s03_crack']
    p = _slap_pose('scream' if tb >= 0 else 'angry')
    n = fidx(g)
    jit = np.random.default_rng([303, n]).uniform(-1, 1, 3)
    p['roll'] = 1.5 * jit[0]
    p['head_pitch'] = -6 + 2 * jit[1]
    hit = CITY['pole_hit']
    T = CITY['transformer']
    items = city('day') + milo(p, t=g)
    if tb >= 0:
        grow = ease_out(tb / (3 * F))
        b = lerp(hit, T, grow)
        close = g < lerp(CUE['fx_s03_crack'], CUE['w_hand'], S03_OTS)
        if close:      # the bolt passes close to this camera: thin strands, small glow (no wash over the face)
            main, brs = FX._bolt_pts(hit, b, 7, FX._step(tb), 1.15, 2)
            items += FX._strand(main, 0.1, 1.0, FX.CYAN, glow_size=3.0, glow_alpha=0.15)
            for bp in brs:
                items += FX._strand(bp, 0.06, 0.9, FX.CYAN, taper=0.6, glow_size=3.0, glow_alpha=0.12)
        else:
            items += FX.bolt(hit, b, tb, seed=7, width=0.34, jag=1.15, branches=3, k=1.0)
            items += FX.bolt(add(hit, (0, 0.2, 0)), b, tb + 0.5, seed=9, width=0.14, jag=1.6, branches=1, k=0.7)
        items += FX.arcs(hit, tb, seed=12, n=5, radius=0.9, k=1.0)
        if grow >= 1:
            items += FX.arcs(T, tb, seed=13, n=5, radius=1.1, k=1.0)
    L = lk('day', p['pos'], 24)
    if tb >= 0:
        L = blend(L, lk('night', p['pos'], 24), 0.35 + 0.25 * math.exp(-tb * 3))
        L['post'] = dict(L['post'], bloom=0.4)
    t_ots = lerp(CUE['fx_s03_crack'], CUE['w_hand'], S03_OTS)
    tt = g - CUE['fx_s03_transformer']
    if g < t_ots:
        cam = dict(CAM_S03A)
        cam['fov'] = CAM_S03A['fov'] * (1 - 0.05 * smooth((g - CUE['fx_s03_crack']) / 0.7))
    else:
        cam = dict(CAM_S03A2)
        cam['fov'] = CAM_S03A2['fov'] * (1 - 0.07 * smooth((g - t_ots) / 1.0))
        if tt >= 0:                                      # the transformer blows (still day, power dies next cut)
            items += FX.sparks(T, tt, seed=17, n=24, speed=10.0)
            items += FX.puff(add(T, (0, 0.4, 0)), tt - 0.03, seed=3, size=1.2, color=(150, 150, 160))
    cam = multi_shake(cam, g, [(CUE['fx_s03_crack'], 0.3, 0.4, 0.3), (CUE['w_hand'], 0.12, 0.25, 0.9),
                               (CUE['fx_s03_transformer'], 0.3, 0.3, 0.4)])
    ov = []
    if 0 <= tb < 0.2:
        ov.append(flash_ov(tb, alpha=0.8))
    if 0 <= tt < 0.15:
        ov.append(flash_ov(tt, color=(255, 255, 255), alpha=0.6))
    fr = {'cam': cam, 'items': items, **L, 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, SPK, p), 'hands': pt_px(cam, hit), 'transformer': pt_px(cam, T, 60)}
    return fr


def _s03_blackout(g):
    tt = g - CUE['fx_s03_transformer']
    kb = smooth((g - CUE['fx_s03_powerdown']) / (5 * F))                  # day -> night over 5 frames
    p = _slap_pose('shocked')
    a = smooth(tt / 0.25)
    p.update(arm_l=lerp(p['arm_l'], (10, 12), a), arm_r=lerp(p['arm_r'], (10, 12), a), bend=0, yaw=90.0,
             head_pitch=-6, blink=blink_at(tt, 9, 8.9))
    T = CITY['transformer']
    items = city('blackout' if kb >= 0.5 else 'day') + milo(p)
    kbolt = 1 - smooth(tt / 0.2)
    if kbolt > 0:
        items += FX.bolt(CITY['pole_hit'], T, tt, seed=7, width=0.34, branches=3, k=kbolt)
    items += FX.sparks(T, tt, seed=17, n=24, speed=10.0)
    items += FX.sparks(T, tt - 0.18, seed=18, n=16, speed=8.0)
    items += FX.puff(add(T, (0, 0.4, 0)), tt - 0.05, seed=3, size=1.4, color=(120, 120, 130))
    items += FX.arcs(T, tt, seed=19, n=4, radius=1.0, k=1 - smooth(tt / 0.8))
    L = blend(lk('day', p['pos'], 30), lk('night', p['pos'], 30), kb)
    if kb > 0:
        N = _night(p['pos'], 30)
        L = blend(lk('day', p['pos'], 30), N, kb)
    cam = dict(CAM_S03B)
    push = smooth((g - CUE['fx_s03_powerdown']) / 1.3)
    cam['fov'] = CAM_S03B['fov'] * (1 - 0.1 * push)
    cam = multi_shake(cam, g, [(CUE['fx_s03_powerdown'], 0.15, 0.3, 0.2)])
    ov = []
    fr = {'cam': cam, 'items': items, **L, 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, SPK, p), 'transformer': pt_px(cam, T, 60)}
    return fr


def _night(center, radius=24):
    L = lk('night', center, radius)
    L['light'] = dict(L['light'], ambient=0.62)
    L['post'] = dict(L['post'], grade=(205, 215, 250), vignette=0.25)
    L['sky'] = dict(L['sky'], stars=0.7, top=(14, 26, 82), horizon=(46, 70, 150), bottom=(52, 76, 156))
    return L


def _cop_hat_items(base_items, M):
    """Hat pieces of the cop (police cap meshes) moved by world matrix M."""
    out = []
    for it in base_items:
        k = it.get('mesh_key')
        if k and len(k) > 1 and k[1] in ('capband', 'capcrown', 'brim', 'capbadge'):
            out.append(_movem(it, M))
    return out


def _milo_grabbed(g):
    p = dict(MILO_S03C, face='deadpan', arm_l=(3, 6), arm_r=(3, 6), blink=blink_at(g, 2.9, 0.7))
    return p


def _cop_grab_pose(g):
    tg = g - CUE['fx_s03_grab']
    mp = _milo_grabbed(g)
    shoulder = toon.part_matrices(SPK, mp)['upper_arm_l'][0]
    sh = (float(shoulder[0][3]), float(shoulder[1][3]) + 0.25, float(shoulder[2][3]))
    enter = smooth((g - CUE['s03_b3']) / (CUE['fx_s03_grab'] - 4 * F - CUE['s03_b3']))
    pos = lerp(add(COP_S03C, (2.2, 0, 0.5)), COP_S03C, enter)
    c = {'pos': pos, 'yaw': -80.0, 'face': 'angry', 'head_yaw': 20}
    if enter < 1:
        c = toon.walk(c, g, 1.8, 0.9)
    c['arm_l'] = lerp((40, 6), aim(c, 'l', sh), smooth((tg + 4 * F) / (4 * F)))
    c['elbow_l'] = 6
    return c, sh


def _s03_grab(g):
    tg = g - CUE['fx_s03_grab']
    tz = g - CUE['fx_s03_stiffzap']
    mp = _milo_grabbed(g)
    c, sh = _cop_grab_pose(g)
    hat_lift = None
    cop_x = False
    if tz >= 0:                                   # STIFF AS A BOARD
        n = fidx(g)
        jit = np.random.default_rng([331, n]).uniform(-1, 1, 3)
        k = snap(tz, 2 * F, 0.15)
        c.update(face='shocked', bend=0, head_yaw=0, head_pitch=-4, arm_r=(0, 2), elbow_r=0, leg_l=(0, 0),
                 leg_r=(0, 0), knee_l=0, knee_r=0, roll=1.5 * jit[0], lift=0.05 * abs(jit[1]))
        c['pos'] = add(c['pos'], (0.04 * jit[2], 0, 0))
        cop_x = tz < 5 * F and (fidx(g) - fidx(CUE['fx_s03_stiffzap'])) % 2 == 0
        hat_lift = tz
        mp['face'] = 'deadpan'
    cop_style = COP_NOHAT if hat_lift is not None else 'cop'
    full = toon.avatar_items('cop', c)
    if cop_x:
        items_c = FX.xray_items(COP_NOHAT, c, 1.0, tz)
    else:
        items_c = toon.avatar_items(cop_style, c)
    if hat_lift is not None:
        hc = toon.head_center('cop', c)
        up = 3.2 * hat_lift - 4.9 * hat_lift ** 2 + 0.35
        M = trans(hc[0] + 0.6 * hat_lift, hc[1] + up, hc[2]) @ rot_z(260 * hat_lift) @ trans(-hc[0], -hc[1], -hc[2])
        items_c += _cop_hat_items(full, M)
    items = city('blackout') + milo(mp) + items_c
    if tg >= 0:
        items += FX.arcs(sh, tg, seed=61, n=4, radius=0.5, k=1.0)
    if tz >= 0:
        items += FX.arcs(add(toon.head_center('cop', c), (0.0, 0.9, 0.0)), tz, seed=62, n=3, radius=0.6, k=0.9)
        items += FX.sparks(sh, tz, seed=63, n=10, speed=6)
    L = _night(mp['pos'])
    cam = dict(CAM_S03C)
    cam = multi_shake(cam, g, [(CUE['fx_s03_grab'], 0.08, 0.2, 0.1), (CUE['fx_s03_stiffzap'], 0.22, 0.35, 0.6)])
    ov = []
    if 0 <= tz < 0.15:
        ov.append(flash_ov(tz, alpha=0.5))
    fr = {'cam': cam, 'items': items, **L, 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, SPK, mp), 'cop': head_px(cam, 'cop', c)}
    return fr


def _cop_flight(g):
    """-> (cop pose, landed?) for the launch arc: stiff plank from beside Milo into the hedge."""
    tl = g - CUE['fx_s03_launch']
    dur = CUE['fx_s03_bush'] - CUE['fx_s03_launch']
    u = clamp(tl / dur)
    start = add(COP_S03C, (0, toon.PLANK_C, 0))
    end = COP_HEDGE
    x = lerp(start[0], end[0], u)
    z = lerp(start[2], end[2], u)
    y = lerp(start[1], end[1], u) + 3.0 * 4 * u * (1 - u)
    pitch = lerp(0.0, COP_HEDGE_PITCH + 360.0, smooth(u) ** 1.3)
    c = toon.plank({'yaw': 90.0, 'face': 'shocked'}, pitch=pitch, center=(x, y, z))
    return c, tl >= dur


def _s03_launch(g):
    tl = g - CUE['fx_s03_launch']
    tb = g - CUE['fx_s03_bush']
    mp = _milo_grabbed(g)
    mp['face'] = 'deadpan'
    mp['head_yaw'] = 30 * smooth(tl / 0.3)
    c, landed = _cop_flight(g)
    if landed:
        wob = 6 * math.exp(-5 * tb) * math.sin(2 * math.pi * 4 * tb)
        c = toon.plank({'yaw': 0.0, 'face': 'shocked'}, pitch=COP_HEDGE_PITCH + wob, center=COP_HEDGE)
        sp = 16 * snap(tb, 3 * F, 0.3)            # stiff legs flop into a V on impact
        c.update(leg_l=(0.0, sp), leg_r=(0.0, sp))
    jolt = (0.0, 0.0, 0.0)
    if tb >= 0:
        a = 0.18 * math.exp(-6 * tb)
        jolt = (a * math.sin(2 * math.pi * 7 * tb), -a * 0.6 * abs(math.sin(2 * math.pi * 7 * tb)), 0.0)
    items = city('blackout', hedge_jolt=jolt) + milo(mp) + toon.avatar_items(COP_NOHAT, c)
    # hat still tumbling from the grab, lands on the sidewalk
    hc0 = toon.head_center('cop', _cop_grab_pose(CUE['fx_s03_stiffzap'])[0])
    th = g - CUE['fx_s03_stiffzap']
    yh = max(0.15 - hc0[1], 3.2 * th - 4.9 * th ** 2 + 0.35)
    full = toon.avatar_items('cop', _cop_grab_pose(CUE['fx_s03_stiffzap'])[0])
    M = trans(hc0[0] + 0.6 * min(th, 1.0), hc0[1] + yh, hc0[2]) @ rot_z(260 * min(th, 1.05)) @ trans(-hc0[0], -hc0[1], -hc0[2])
    items += _cop_hat_items(full, M)
    if tl < 0.25:
        items += FX.sparks(add(COP_S03C, (0, 3.5, 0)), tl, seed=71, n=14, speed=8)
    if tb >= 0:
        items += _leaves(COP_HEDGE, tb)
        items += FX.puff(add(COP_HEDGE, (0, 0.4, 0.6)), tb, seed=9, size=1.1, color=(110, 190, 90))
    hedge_cam = g >= CUE['w_bush']
    L = _night(COP_HEDGE if hedge_cam else mp['pos'], 26)
    if not hedge_cam:                               # same two-shot: the cop rockets out of frame, Milo deadpan
        cam = dict(CAM_S03C)
    else:
        cam = dict(CAM_S03E)
        if tb >= 0:                                 # push in on the legs sticking out
            k = smooth(tb / 0.35)
            cam['fov'] = lerp(CAM_S03E['fov'], 31.0, k)
            cam['target'] = lerp(CAM_S03E['target'], add(COP_HEDGE, (0.0, 1.0, 0.0)), k)
    cam = multi_shake(cam, g, [(CUE['fx_s03_launch'], 0.15, 0.25, 0.3), (CUE['fx_s03_bush'], 0.3, 0.35, 1.2)])
    ov = []
    if 0 <= tl < 0.35:
        ov.append({'kind': 'fx', 'name': 'speed', 'xy': (700, 600), 't': tl, 'dir': 'radial', 'strength': 0.6})
    if 0 <= tb < 0.4:
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': tuple(project(cam, COP_HEDGE)[:2]), 't': tb, 'size': 220})
    fr = {'cam': cam, 'items': items, **L, 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, SPK, mp), 'cop': head_px(cam, COP_NOHAT, c),
                  'feet': pt_px(cam, toon.foot_matrix(COP_NOHAT, c, 'l')[:3, 3])}
    return fr


_LEAF = [(70, 170, 72), (92, 188, 80), (50, 140, 60), (120, 200, 90)]


def _leaves(pos, t, n=22):
    out = []
    if t < 0 or t > 1.2:
        return out
    for i in range(n):
        r = np.random.default_rng([777, i])
        v = r.uniform(-1, 1, 3)
        sp = r.uniform(3.0, 6.5)
        d = np.array([v[0] * 1.2, abs(v[1]) * 1.3 + 0.6, v[2] * 0.8 + 0.5])
        d = d / np.linalg.norm(d)
        spin = r.uniform(-700, 700, 2)
        col = _LEAF[int(r.integers(0, 4))]
        sz = r.uniform(0.18, 0.32)
        drag = 1 - math.exp(-2.5 * t)
        p = np.array(pos) + d * sp * drag / 2.5 - np.array([0, 1.6 * t * t, 0])
        a = clamp(1.3 - t)
        out.append({'kind': 'box', 'size': (sz, 0.03, sz * 0.6), 'color': col, 'bevel': False, 'cast': False,
                    'm': trans(*p) @ rot_y(spin[0] * t) @ rot_x(spin[1] * t), 'alpha': a})
    return out


SHOTS = {'S01': s01, 'S02': s02, 'S03': s03}
