r"""shots_a.py - ACT A, S01-S03: the bathroom.  Scroll on the toilet -> right leg drains grey -> noodle fold ->
faceplant into the tub -> alarm panic -> quadruple espresso on the kneecap -> ENLIGHTENMENT (neon leg, angry knee
brows) -> door kicked off its hinges -> the leg marches out dragging limp Milo into daylight.
Owner: ANIMATOR A.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  Cameras / placements are module-level
constants so the director can nudge.  fr['_dbg'] carries measured faces / kneecaps for tools/probe.py.

Setups
    S01 A  cut          medium on Milo slumped on the toilet, phone glowing in his face, thumb flicking, slow push
    S01 B  s01_b2       close on the RIGHT LEG: drains skin -> grey (leg_r_k), zzz rising, push-in
    S01 C  s01_b3       full figure standing: grey leg NOODLE-folds on fx_s01_deflate, arms windmill
    S01 D  s01_b4       tub cam: teeters, dives on w_dead, head in the tub ON fx_s01_thud_peak, shake, legs kick
    S02 A  cut          snap-zoom onto PANICKED face (/ \), red alarm clock ringing behind him (fx_s02_alarm)
    S02 B  s02_b2       medium on the tub edge, glaring down at the grey leg
    S02 C  s02_b3       3/4: x4 mug hoisted over the knee (punch on w_quadruple), tips, stream ON fx_s02_pour
    S02 D  s02_b4       close on the grey kneecap under the stream: splash + steam + sparkle ON fx_s02_sizzle
    S03 A  cut          extreme close on the stained grey kneecap, dead still
    S03 B  s03_b2       same: one twitch + glint on w_wake
    S03 C  s03_b3       rumble builds -> ON fx_s03_powerup neon snap, glow rays behind the knee, brows POP angry
    S03 D  s03_b4       door cam: the neon leg chambers, KICKS ON fx_s03_door_peak, door blasts out, shake
    S03 E  s03_b5       3/4 from the leg's right: marches (stomps) through the door dragging limp Milo into daylight
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project
import toon
import props_leg as PL
import set_bath as B
from set_bath import BATH

F = 1.0 / FPS
MB = 'milo_boxers'
SEAT = BATH['seat']
EDGE = BATH['tub_edge']

# ================================================================== cameras / placements (director-tweakable)
# (offset from the subject point, fov or (fov0, fov1), screen spot of the subject point)
S01A_OFF, S01A_FOV, S01A_HXY = (-1.6, 0.8, 10.5), (36.0, 32.0), (540, 470)
S01B_OFF, S01B_FOV, S01B_KXY = (0.9, 0.2, 4.6), (40.0, 35.0), (480, 470)
FACE_GLOW = 0.3                              # blue phone-glow sprite in front of his face (S01 A)
MUG_ABOVE = 0.65                             # mug height above the knee (S02 C)
STAND = (2.3, 0.0, -1.2)                     # where he stands up (between the toilet and the tub corner)
S01C_OFF, S01C_FOV, S01C_HXY = (-0.8, -0.8, 15.0), 34.0, (520, 330)
DIVE_YAW = 128.0                             # faces the tub corner, dives diagonally over the front rim
S01D_POS, S01D_AIM, S01D_AXY, S01D_FOV = (8.6, 5.0, 7.4), (3.9, 2.2, -2.4), (580, 860), 64.0
S02A_OFF, S02A_FOV, S02A_HXY = (-0.5, 0.25, 4.6), (72.0, 44.0, 42.0), (480, 660)
ALARM_CLOCK = (6.75, 5.25, -4.45)             # our own ringing clock on the wall upper-left of his head
S02B_OFF, S02B_FOV, S02B_HXY = (-1.2, 0.8, 11.5), (36.0, 34.0), (520, 380)
S02C_OFF, S02C_FOV, S02C_HXY = (3.4, 2.4, 10.4), (40.0, 36.0), (440, 300)
S02D_OFF, S02D_FOV, S02D_KXY = (-0.7, 1.3, 3.3), (34.0, 31.0), (520, 720)
S03A_DIST, S03A_FOV, S03A_KXY = 2.8, 30.0, (530, 600)
S03C_FOV = (30.0, 26.0, 40.0)
POWER_BLOOM, POWER_RAYS = 0.12, 0.5          # power-up close: post bloom, rig knee rays
GLOW_SIZE, GLOW_CORE = 0.38, 0.12           # glow_rays behind the knee (kept small: the close frame whites out)                # push during the rumble, then a wider pop on the power-up
KICK_POS = (-4.0, 0.0, -3.0)
KICK_DRAG_YAW = 0.0                          # the limp body trails straight back (+Z = screen left in the side cam)                 # the leg's hip ground point in front of the door
S03E_DIST, S03E_UP, S03E_LEAD, S03E_FOV, S03E_HXY = 12.0, 0.7, 0.3, 40.0, (720, 700)   # OUTSIDE, side-on from the leg's LEFT (face_side -1)
WIDE_RAYS = 0.15                             # rig's knee rays in the wider kick/march shots (1 washes the leg out)
S03E_FOLLOW = 0.85                           # camera rides along at this fraction of the leg speed
S03E_CULL_SET = 4.5                          # ... and set pieces (the street tree) this close
S03E_CULL = 7.0                              # drop flying door bits this close to the outside lens
EXIT_A, EXIT_B = (-4.4, 0.0, -5.0), (-11.0, 0.0, -9.6)   # out of the doorway, angling off left along the pavement   # the march line: out through the door (x -4.7)
STAIN_SIZE = 0.3                             # S03 close-ups: the leftover coffee stain on the kneecap
STAIN_IN = -0.1                              # stain/splash sits this far in from the brow plane
WALK_SPEED, WALK_STRIDE, WALK_CROUCH = 1.55, 1.6, 0.6


# ================================================================== helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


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


def shake(cam, t, amp=0.15, dur=0.3, freq=19.0, seed=0.0, roll=1.5):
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


def vib(g, amp, seed=0.0):
    n = math.floor(g * FPS + 1e-6)
    return amp * math.sin(n * 2.399 + seed) * math.cos(n * 1.13 + 2 * seed)


def head_px(cam, pose, style=MB):
    M, size = toon.part_matrices(style, pose)['head']
    hc = (float(M[0][3]), float(M[1][3]), float(M[2][3]))
    k = 0.5 * float(size[1])
    c = project(cam, hc)
    a = project(cam, (hc[0], hc[1] + k, hc[2]))
    b = project(cam, (hc[0], hc[1] - k, hc[2]))
    return round(c[0]), round(c[1]), round(abs(a[1] - b[1]))


def knee_px(cam, pose, style=MB, span=0.36):
    """kneecap 'face' (brows + cap, ~0.36 across) on screen: (x, y, px)."""
    kp = np.array(toon.knee_point(style, pose, 'r'), float)
    K = toon.knee_matrix(style, pose, 'r')
    ax = K[:3, 0] / (np.linalg.norm(K[:3, 0]) + 1e-9)
    c = project(cam, tuple(kp))
    a = project(cam, tuple(kp + ax * span / 2))
    b = project(cam, tuple(kp - ax * span / 2))
    return round(c[0]), round(c[1]), round(math.hypot(a[0] - b[0], a[1] - b[1]))


def pt_px(cam, xyz, size=30):
    p = project(cam, tuple(float(v) for v in xyz))
    return round(p[0]), round(p[1]), size


def framed(pos, aim, fov, hxy=(540, 600)):
    """Camera at pos, fov, aimed so that world point `aim` lands at screen hxy."""
    cam = {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in aim), 'fov': fov}
    fwd = np.array(aim, float) - np.array(pos, float)
    dist = float(np.linalg.norm(fwd))
    fwd /= dist
    right = np.cross(fwd, (0.0, 1.0, 0.0))
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    tgt = np.array(aim, float)
    upp = dist * math.tan(math.radians(fov / 2)) / 960.0
    for _ in range(3):
        cam['target'] = tuple(float(v) for v in tgt)
        x, y, _d = project(cam, aim)
        tgt = tgt + right * (x - hxy[0]) * upp - up * (y - hxy[1]) * upp
    cam['target'] = tuple(float(v) for v in tgt)
    return cam


def speed_ov(t, xy, dur=0.3, strength=1.0):
    if 0 <= t < dur:
        return [{'kind': 'fx', 'name': 'speed', 'xy': xy, 't': t, 'dir': 'radial', 'strength': strength * (1 - t / dur)}]
    return []


def cull_near(items, pos, r):
    """drop items whose centre is within r of pos (flying door bits right in front of a lens)."""
    p = np.array(pos, float)
    out = []
    for it in items:
        if it.get('m') is not None:
            c = np.asarray(it['m'], float).reshape(4, 4)[:3, 3]
        else:
            c = np.array(it.get('pos', (1e3, 1e3, 1e3)), float)
        if float(np.linalg.norm(c - p)) >= r:
            out.append(it)
    return out


def look(center, radius=12, mode='day'):
    return B.bath_look(mode, center=center, radius=radius)


def glow_sprite(pos, size, col, alpha):
    return PL._glow(pos, size, col, alpha)


# ================================================================== poses
def toilet_pose(g, extra=None):
    p = {'pos': SEAT, 'yaw': 0.0, 'face': 'deadpan', 'blink': blink_at(g, 3.1, 0.7)}
    if extra:
        p.update(extra)
    q = toon.sit_toilet_scroll(p, g, seat_y=BATH['seat_y'], style=MB)
    q['lift'] = q.get('lift', 0.0) + 0.015 * math.sin(g * 2.1)
    return q


def edge_pose(g, extra=None):
    p = {'pos': EDGE, 'yaw': 0.0, 'face': 'angry', 'leg_r_state': 'asleep', 'leg_r_k': 1.0,
         'blink': blink_at(g, 2.8, 0.3)}
    if extra:
        p.update(extra)
    q = toon.sit(p, seat_y=BATH['tub_edge_y'])
    q['lift'] = q.get('lift', 0.0) + 0.012 * math.sin(g * 2.3)
    return q


# ================================================================== S01
def s01(t, g):
    if g < CUE['s01_b2']:
        return _s01_scroll(g)
    if g < CUE['s01_b3']:
        return _s01_leg(g)
    if g < CUE['s01_b4']:
        return _s01_fold(g)
    return _s01_dive(g)


def _s01_scroll(g):
    t0 = CUT['S01'][0]
    u = smooth((g - t0) / (CUE['s01_b2'] - t0))
    p = toilet_pose(g)
    hc = toon.head_center(MB, p)
    cam = framed(add(hc, add(S01A_OFF, (0.3 * u, 0, -0.4 * u))), hc, lerp(S01A_FOV[0], S01A_FOV[1], u), S01A_HXY)
    ph = PL.smartphone_in_hand(MB, p, 'r', scroll=g - CUE['fx_s01_scroll'], night=0.7)
    ph += toon.phone_items(MB, p, 'r', glow=0.0, t=g)[-1:]          # the flicking thumb
    ph.append(glow_sprite(add(hc, (0.0, -0.25, 0.6)), 2.6, (150, 210, 255), FACE_GLOW))
    fr = {'cam': cam, 'items': B.bath_items(g) + toon.avatar_items(MB, p) + ph, **look(SEAT)}
    fr['_dbg'] = {'milo': head_px(cam, p), 'phone': pt_px(cam, toon.phone_frame(MB, p, 'r')[:3, 3], 90)}
    return fr


def _s01_leg(g):
    tb = g - CUE['s01_b2']
    dur = CUE['s01_b3'] - CUE['s01_b2']
    k = smooth((g - CUE['w_leg1']) / (CUE['w_asleep'] - CUE['w_leg1'] + 0.1))
    p = toilet_pose(g, {'leg_r_state': 'asleep', 'leg_r_k': k})
    kp = toon.knee_point(MB, p, 'r')
    u = smooth(tb / dur)
    cam = framed(add(kp, add(S01B_OFF, (0, 0, -0.5 * u))), kp, lerp(S01B_FOV[0], S01B_FOV[1], u), S01B_KXY)
    items = B.bath_items(g) + toon.avatar_items(MB, p)
    items += PL.smartphone_in_hand(MB, p, 'r', scroll=g, night=0.5)
    if k > 0.3:
        za = add(kp, (0.3, 0.05, 0.4))
        items += PL.zzz(za, g - CUE['w_leg1'], n=3, size=0.32 * smooth((k - 0.3) / 0.4), period=1.6)
    fr = {'cam': cam, 'items': items, **look(kp, 8)}
    fr['_dbg'] = {'knee': knee_px(cam, p), 'milo': head_px(cam, p)}
    return fr


def _stand_pose(g, fold, extra=None):
    p = {'pos': STAND, 'yaw': 0.0, 'face': 'panicked', 'leg_r_state': 'asleep', 'leg_r_k': 1.0, 'ground': True,
         'leg_r_fold': fold, 'blink': 0.0}
    if extra:
        p.update(extra)
    return toon.stand_wobble(p, g, amp=0.4 + 0.8 * clamp(fold))


def _s01_fold(g):
    td = g - CUE['fx_s01_deflate']
    fold = snap(td, 4 * F, 0.18, 0.35)
    p = _stand_pose(g, fold, {'head_pitch': 14.0 * snap(td - 0.1, 3 * F, 0.2)})
    hc = toon.head_center(MB, (_stand_pose(CUE['s01_b3'], 0.0)))
    cam = framed(add(hc, S01C_OFF), hc, S01C_FOV - 2.0 * smooth((g - CUE['s01_b3']) / 1.0), S01C_HXY)
    items = B.bath_items(g) + toon.avatar_items(MB, p)
    ov = []
    tw = g - CUE['w_tingling']
    if tw >= 0:
        hp = head_px(cam, p)
        ov.append({'kind': 'fx', 'name': 'sweatdrops', 'xy': (hp[0] + 60, hp[1] - 60), 't': tw % 0.7, 'size': 80})
    fr = {'cam': cam, 'items': items, **look(STAND), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, p), 'knee': knee_px(cam, p)}
    return fr


def _dive_pose(g, k, kick_t, extra=None):
    """faceplant_tub anchored at the feet early (topple) and at the tub floor late (head lands in the tub)."""
    base = {'pos': (0.0, 0.0, 0.0), 'yaw': DIVE_YAW, 'face': 'panicked', 'leg_r_state': 'asleep', 'leg_r_k': 1.0,
            'leg_r_fold': 0.6 * (1 - k), 'blink': 0.0}
    if extra:
        base.update(extra)
    q0 = toon.faceplant_tub(base, k, kick_t)
    feet = 0.5 * (np.array(toon.toe_point(MB, q0, 'l')) + np.array(toon.toe_point(MB, q0, 'r')))
    stand_pos = np.array(STAND) - feet + np.array([0.0, 0.0, 0.0])
    tub = np.array(BATH['tub_in']) + np.array([0.0, -0.2, 0.15])
    w = smooth((k - 0.25) / 0.7)
    pos = (1 - w) * stand_pos + w * tub
    q0['pos'] = tuple(float(v) for v in pos)
    return q0


def _s01_dive(g):
    tb = g - CUE['s01_b4']
    td0 = CUE['w_dead'] + 0.12
    th = g - CUE['fx_s01_thud_peak']
    if g < td0:
        k = 0.06 + 0.05 * math.sin(tb * 9.0)               # teetering on the noodle
    elif th < 0:
        u = (g - td0) / (CUE['fx_s01_thud_peak'] - td0)
        k = 0.1 + 0.9 * u * u                              # accelerating dive
    else:
        k = 1.0 - 0.06 * math.exp(-th * 8) * math.cos(th * 30)   # bounce on landing
    p = _dive_pose(g, k, max(0.0, th) * 1.5)
    cam = shake(framed(S01D_POS, S01D_AIM, S01D_FOV, S01D_AXY), th, 0.35, 0.45, 17.0)
    items = B.bath_items(g) + toon.avatar_items(MB, p)
    ov = []
    if th >= 0:
        lp = pt_px(cam, BATH['tub_in'])
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': (lp[0], lp[1] - 60), 't': th, 'size': 200})
        ov.append({'kind': 'fx', 'name': 'stars', 'xy': (lp[0], lp[1] - 120), 't': th, 'size': 160})
        items += B.dust_puff(add(BATH['tub_in'], (0, 0.4, 0.8)), th, scale=0.8, seed=3, color=(220, 240, 255))
    fr = {'cam': cam, 'items': items, **look(BATH['tub'], 14), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, p), 'feet': pt_px(cam, toon.toe_point(MB, p, 'r'), 60)}
    return fr


# ================================================================== S02
def s02(t, g):
    if g < CUE['s02_b2']:
        return _s02_alarm(g)
    if g < CUE['s02_b3']:
        return _s02_glare(g)
    if g < CUE['s02_b4']:
        return _s02_mug(g)
    return _s02_splash(g)


def _s02_alarm(g):
    t0 = CUT['S02'][0]
    tb = g - t0
    ta = g - CUE['fx_s02_alarm']
    z = snap(tb, 4 * F, 0.10, 0.25)
    fov = lerp(lerp(S02A_FOV[0], S02A_FOV[1], z), S02A_FOV[2], smooth((tb - 0.2) / 0.6))
    p = edge_pose(g, {'face': 'panicked', 'blink': 0.0, 'head_roll': vib(g, 2.5, 0.3),
                      'head_yaw': vib(g, 3.0, 1.1), 'head_pitch': -4.0})
    hc = toon.head_center(MB, p)
    cam = framed(add(BATH['tub_edge_head'], S02A_OFF), BATH['tub_edge_head'], fov, S02A_HXY)
    on = 1.0 if math.sin(max(ta, 0.0) * 2 * math.pi * 4.0) > -0.2 else 0.0
    items = B.bath_items(g, alarm=on if ta >= 0 else 0.0) + toon.avatar_items(MB, p)
    jit = (vib(g, 0.05, 0.5), vib(g, 0.05, 2.2), 0.0) if ta >= 0 else (0, 0, 0)
    items += PL.wall_clock(add(ALARM_CLOCK, jit), scale=0.62, time='7:52', alarm=1.0 if ta >= 0 else 0.0,
                           t=max(ta, 0.0), bells=True)
    if ta >= 0:
        items += PL.alarm_flash(add(ALARM_CLOCK, (0, 0, -0.15)), ta, size=0.7)
    ov = speed_ov(tb, S02A_HXY, 0.35)
    if ta >= 0:
        ov.append({'kind': 'fx', 'name': 'sweatdrops', 'xy': (S02A_HXY[0] + 170, S02A_HXY[1] - 120), 't': ta % 0.7,
                   'size': 110})
    fr = {'cam': cam, 'items': items, **look(EDGE), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, p), 'clock': pt_px(cam, ALARM_CLOCK, 150)}
    return fr


def _s02_glare(g):
    tb = g - CUE['s02_b2']
    u = smooth(tb / (CUE['s02_b3'] - CUE['s02_b2']))
    tw = g - CUE['w_walking']
    p = edge_pose(g, {'face': 'angry', 'head_pitch': 24.0 + 6 * snap(tw, 3 * F, 0.3), 'head_yaw': 8.0,
                      'arm_l': (12, 10), 'arm_r': (12, 10), 'elbow_l': 30, 'elbow_r': 30})
    hc = BATH['tub_edge_head']
    cam = framed(add(hc, add(S02B_OFF, (0, 0, -0.6 * u))), hc, lerp(S02B_FOV[0], S02B_FOV[1], u), S02B_HXY)
    kp = toon.knee_point(MB, p, 'r')
    items = B.bath_items(g) + toon.avatar_items(MB, p) + PL.zzz(add(kp, (0.3, 0.2, 0.3)), g, n=3, size=0.3,
                                                                    period=1.8)
    fr = {'cam': cam, 'items': items, **look(EDGE)}
    fr['_dbg'] = {'milo': head_px(cam, p), 'knee': knee_px(cam, p)}
    return fr


def _mug_k(g):
    """tip progress: hoisted upright, small back-tilt anticipation, then tips ON fx_s02_pour."""
    tp = g - CUE['fx_s02_pour']
    if tp < -0.25:
        return -0.06 * smooth((g - CUE['w_quadruple']) / 0.3)
    return -0.06 + 1.06 * smooth((tp + 0.25) / 0.3)


def _mug_scene(g, p, tilt_k):
    tp = g - CUE['fx_s02_pour']
    tilt = 125.0 * max(0.0, tilt_k)
    if tp < -0.05:
        return PL.espresso_mug_in_hand(MB, p, 'r', tilt=max(0.0, tilt), t=g, level=1.0, steam=0.45)
    sk = smooth((tp + 0.05) / 0.12)
    return PL.mug_pour(MB, p, 'r', target=knee_skin(p)[0], t=g, tilt=tilt, k=sk, level=0.6)


def _s02_mug(g):
    tb = g - CUE['s02_b3']
    tq = g - CUE['w_quadruple']
    up = snap(tb, 4 * F, 0.15, 0.3)
    k = _mug_k(g)
    p = edge_pose(g, {'face': 'angry', 'head_pitch': 22.0, 'blink': 0.0})
    p = toon.tip_mug(p, max(0.0, k), MB, above=MUG_ABOVE * (0.5 + 0.5 * up))
    hc = BATH['tub_edge_head']
    fov = lerp(S02C_FOV[0], S02C_FOV[1], snap(tq, 3 * F, 0.15, 0.25))
    cam = framed(add(hc, S02C_OFF), hc, fov, S02C_HXY)
    items = B.bath_items(g) + toon.avatar_items(MB, p) + _mug_scene(g, p, k)
    tp = g - CUE['fx_s02_pour']
    kp, nrm = knee_skin(p)
    if tp >= 0.12:
        items += PL.coffee_splash(kp, tp - 0.12, normal=nrm, size=0.4, seed=1, steam_s=1.5)
    ov = speed_ov(tq, (S02C_HXY[0] - 60, S02C_HXY[1] + 250), 0.25, 0.7)
    fr = {'cam': cam, 'items': items, **look(EDGE), 'overlay': ov}
    mug = PL.mug_frame(MB, p, 'r', 125.0 * max(0.0, k))[:3, 3]
    fr['_dbg'] = {'milo': head_px(cam, p), 'mug': pt_px(cam, mug, 140), 'knee': knee_px(cam, p)}
    return fr


def _s02_splash(g):
    tb = g - CUE['s02_b4']
    ts = g - CUE['fx_s02_sizzle']
    p = edge_pose(g, {'face': 'angry', 'head_pitch': 22.0, 'blink': 0.0})
    pour_on = ts < 0.45
    p = toon.tip_mug(p, 1.0 if pour_on else 1.0 - smooth((ts - 0.45) / 0.25), MB)
    kp, nrm = knee_skin(p)
    u = smooth(tb / 0.9)
    fov = lerp(S02D_FOV[0], S02D_FOV[1], u) - 3.0 * snap(ts, 3 * F, 0.2, 0.25)
    cam = shake(framed(add(kp, S02D_OFF), kp, fov, S02D_KXY), ts, 0.05, 0.3, 21.0)
    items = B.bath_items(g) + toon.avatar_items(MB, p)
    if pour_on:
        items += PL.mug_pour(MB, p, 'r', target=kp, t=g, tilt=125.0, k=1.0, level=0.5)
    else:
        items += PL.espresso_mug_in_hand(MB, p, 'r', tilt=125.0 * (1.0 - smooth((ts - 0.45) / 0.25)), t=g, level=0.2,
                                         steam=0.5)
    # the stream has been landing since the pour: a small running splash, then the big sizzle burst
    items += PL.coffee_splash(kp, (g - CUE['fx_s02_pour']) % 0.6 if ts < 0 else 1.2, normal=nrm, size=0.3, seed=2,
                              stain=True, steam_s=0.0)
    items += PL.coffee_splash(kp, ts, normal=nrm, size=0.5, seed=4, steam_s=5.0)
    ov = []
    if ts >= 0:
        kx = knee_px(cam, p)
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': (kx[0], kx[1] - 40), 't': ts, 'size': 170})
        ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': (kx[0] + 30, kx[1] - 150), 't': ts, 'size': 120, 'n': 3})
    fr = {'cam': cam, 'items': items, **look(kp, 8), 'overlay': ov}
    fr['_dbg'] = {'knee': knee_px(cam, p), 'milo': head_px(cam, p)}
    return fr


# ================================================================== S03
def s03(t, g):
    if g < CUE['s03_b2']:
        return _s03_knee(g, 'still')
    if g < CUE['s03_b3']:
        return _s03_knee(g, 'twitch')
    if g < CUE['s03_b4']:
        return _s03_power(g)
    if g < CUE['s03_b5']:
        return _s03_kick(g)
    return _s03_march(g)


def _knee_base(g, extra=None):
    p = edge_pose(g, {'face': 'deadpan', 'head_pitch': 20.0, 'arm_r': (14, 8), 'elbow_r': 30, 'arm_l': (12, 10),
                      'elbow_l': 30})
    p['lift'] = 0.0
    if extra:
        p.update(extra)
    return p


KNEE_REF = None


def _knee_cam(fov, kxy=S03A_KXY):
    global KNEE_REF
    if KNEE_REF is None:
        KNEE_REF = toon.knee_point(MB, _knee_base(0.0), 'r')
    K = toon.knee_matrix(MB, _knee_base(0.0), 'r')
    z = K[:3, 2] / np.linalg.norm(K[:3, 2])
    pos = np.array(KNEE_REF) + z * S03A_DIST + np.array([0.15, 0.25, 0.0])
    return framed(tuple(pos), KNEE_REF, fov, kxy)


def knee_skin(p):
    """point on the kneecap skin + its outward normal (the brows float KNEE_FACE_Z in front of the joint)."""
    K = toon.knee_matrix(MB, p, 'r')
    z = K[:3, 2] / np.linalg.norm(K[:3, 2])
    return toon.knee_point(MB, p, 'r', out=STAIN_IN), tuple(z)


def _stain(p, g):
    kp, nrm = knee_skin(p)
    return PL.coffee_splash(kp, g - CUE['fx_s02_sizzle'], normal=nrm, size=STAIN_SIZE, seed=4, steam_s=1.6)


def _s03_knee(g, mode):
    tw = g - CUE['w_wake']
    ex = {}
    ov = []
    if mode == 'twitch' and tw >= 0:
        jerk = math.exp(-tw * 10) * math.sin(tw * 45)
        ex = {'leg_vibe': 0.7 * math.exp(-tw * 8), 'leg_t': g, 'leg_r_k': 1.0 - 0.15 * max(0.0, math.exp(-tw * 6))}
        ex['knee_r'] = None
    p = _knee_base(g, {k: v for k, v in ex.items() if v is not None})
    if mode == 'twitch' and tw >= 0:
        lr = p.get('leg_r', (90.0, 0.0))
        p['leg_r'] = (lr[0] + 7.0 * math.exp(-tw * 10) * math.sin(tw * 45), lr[1])
    cam = _knee_cam(S03A_FOV)
    items = B.bath_items(g) + toon.avatar_items(MB, p) + _stain(p, g)
    if mode == 'twitch' and tw >= 0:
        kx = knee_px(cam, p)
        ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': (kx[0] + 90, kx[1] - 70), 't': tw, 'size': 90, 'n': 1})
    fr = {'cam': cam, 'items': items, **look(KNEE_REF, 6), 'overlay': ov}
    fr['_dbg'] = {'knee': knee_px(cam, p)}
    return fr


def _s03_power(g):
    tb = g - CUE['s03_b3']
    tp = g - CUE['fx_s03_powerup']
    if tp < 0:
        r = smooth(tb / (CUE['fx_s03_powerup'] - CUE['s03_b3']))
        p = _knee_base(g, {'leg_vibe': 0.15 + 0.45 * r, 'leg_t': g, 'leg_r_state': 'asleep', 'leg_r_k': 1.0})
        fov = lerp(S03C_FOV[0], S03C_FOV[1], r)
        items = []
        if r > 0.5:                                      # glints leak out of the grey skin
            items += PL.glow_rays(add(toon.knee_point(MB, p, 'r'), (0.25, 0.2, -0.5)), tb, size=0.25 * r,
                                  k=0.5 * r, core=0.2)
    else:
        a = snap(tp, 3 * F, 0.15, 0.25)
        p = _knee_base(g, {'leg_r_state': 'awake', 'leg_r_k': clamp(a), 'leg_vibe': 1.0 - 0.4 * smooth(tp / 0.6),
                           'leg_t': g, 'leg_rays': POWER_RAYS, 'knee_r_brows': 'angry',
                           'knee_brow_pop': clamp((tp - 0.03) / 0.2), 'face': 'shocked'})
        fov = lerp(S03C_FOV[1], S03C_FOV[2], snap(tp, 4 * F, 0.12, 0.3))
        kp = np.array(toon.knee_point(MB, p, 'r'))
        K = toon.knee_matrix(MB, p, 'r')
        behind = kp - K[:3, 2] / np.linalg.norm(K[:3, 2]) * 0.5
        items = PL.glow_rays(tuple(behind), tp, size=GLOW_SIZE, k=1.0, core=GLOW_CORE)
    cam = _knee_cam(fov, (S03A_KXY[0], S03A_KXY[1] - (40 if tp >= 0 else 0)))
    if tp < 0:
        cam = shake(cam, 0.05, 0.02 * smooth(tb / 1.0), 1.0, 23.0)
    else:
        cam = shake(cam, tp, 0.12, 0.5, 23.0)
    items = B.bath_items(g) + toon.avatar_items(MB, p) + (_stain(p, g) if tp < 0 else []) + items
    ov = []
    if tp >= 0:
        ov.append({'kind': 'fx', 'name': 'flash', 'xy': (540, 600), 't': tp, 'color': 'white', 'alpha': 0.7})
        ov.append({'kind': 'fx', 'name': 'speed', 'xy': S03A_KXY, 't': tp, 'dir': 'radial',
                   'strength': 1.0 - 0.6 * smooth(tp / 0.6)})
    lk = look(KNEE_REF, 6)
    if tp >= 0:                                      # tame the bloom so the neon leg + brows keep their shape
        lk['post'] = dict(lk['post'], bloom=POWER_BLOOM, vignette=0.4)
    fr = {'cam': cam, 'items': items, **lk, 'overlay': ov}
    fr['_dbg'] = {'knee': knee_px(cam, p)}
    return fr


# ---------------------------------------------------------------- the awake leg (drag mode)
def awake(extra=None):
    p = {'leg_r_state': 'awake', 'leg_r_k': 1.0, 'knee_r_brows': 'angry', 'leg_rays': WIDE_RAYS, 'face': 'deadpan',
         'face_side': 1.0}
    if extra:
        p.update(extra)
    return p


# ---- S03 D/E hero contrast (director pass): tame the rig's halo, darken what sits behind the white leg
HALO_K = 0.22                                # rig halo-sprite alpha scale on the awake leg in D/E
DOOR_TINT = 0.55                             # door wood darkened behind the kicking leg
HERO_BLOOM, HERO_VIG, HERO_AMB = 0.08, 0.55, 0.72   # post bloom, vignette, ambient scale in D/E
# S03 D mule kick: the leg faces the camera with its back to the door, chambers its knee up at us, then
# BACK-kicks the door ON fx_s03_door_peak; the limp body hangs off to the side (screen right).
KICK_HIP = (-4.2, 0.0, -2.9)
KICK_YAW, KICK_BODY_YAW = 180.0, -70.0        # faces the door; body hangs off to -X (away from the lens)
KICK_CHAMBER = (0.45, 1.0)                   # foot target (fwd, up) while the knee is cocked at the lens
S03D_AIM, S03D_OFF, S03D_FOV, S03D_KXY = (0.0, 1.6, -0.6), (3.7, 0.2, 2.6), (50.0, 46.0), (430, 640)   # inside: chamber
KICK_CUT = -1.0                              # (outside reveal tried; the flying door + dust hid the leg) -> stay inside
S03D2_POS, S03D2_FOV, S03D2_KXY = (-1.4, 1.9, -10.6), 29.0, (540, 560)   # OUTSIDE, front-right: the door blasts
KICK_TURN_IN, KICK_TURN_OUT = -120.0, 0.0     # knee-face swivel: toward the inside cam / natural (faces outside)   # aim = hip + AIM
# S03 E: front 3/4 tracking cam ahead-left of the marching leg (its knee face leads), body dragged behind
S03E_FRONT, S03E_SIDE, S03E_HEIGHT, S03E_FOV2, S03E_KXY2 = 7.4, 4.6, 5.2, 30.0, (560, 640)
SET_TINT_E = 0.72                            # darken the pavement / wall behind the white leg in E


def hero_items(items, door=1.0):
    out = []
    for it in items:
        if it.get('tex_key') == ('avatar_glow',) and it.get('color') == toon.LG_GLOW_COL:
            it = dict(it, alpha=float(it.get('alpha', 1.0)) * HALO_K)
        out.append(it)
    return out


def tint(items, k):
    out = []
    for it in items:
        c = it.get('color')
        if it.get('blend') != 'add' and isinstance(c, (tuple, list)) and len(c) == 3:
            it = dict(it, color=tuple(int(v * k) for v in c))
        out.append(it)
    return out


def hero_look(center, radius):
    lk = look(center, radius)
    lk['post'] = dict(lk['post'], bloom=HERO_BLOOM, vignette=HERO_VIG)
    lk['light'] = dict(lk['light'], ambient=lk['light']['ambient'] * HERO_AMB)
    return lk


def _kick_pose(g, turn=None):
    """stand (vibrating) -> chamber the knee up toward the lens from w_kicks -> SNAP a back-kick into the door."""
    tk = g - CUE['fx_s03_door_peak']
    p = awake({'pos': KICK_HIP, 'yaw': KICK_YAW, 'leg_vibe': 0.3, 'leg_t': g, 'drag_yaw': KICK_BODY_YAW,
               'face_side': -1.0, 'knee_r_turn': KICK_TURN_IN if turn is None else turn})
    q = toon.leg_walk(p, 0.0, speed=0.0, crouch=0.55)
    ch = snap(g - CUE['w_kicks'], 0.3, 0.1, 0.3)          # chamber: knee up at us
    if tk < -4 * F:
        z, y = KICK_CHAMBER[0] * ch, KICK_CHAMBER[1] * ch + vib(g, 0.03, 1.0)
    elif tk < 0:
        u = (tk + 4 * F) / (4 * F)
        z, y = lerp(KICK_CHAMBER[0], 2.25, u * u), lerp(KICK_CHAMBER[1], 1.8, u)
    else:
        rec = smooth((tk - 0.3) / 0.35)
        z, y = lerp(2.25, 0.0, rec), lerp(1.8, 0.0, rec)
    gp = np.array(KICK_HIP, float)
    fwd = np.array([math.sin(math.radians(KICK_YAW)), 0.0, math.cos(math.radians(KICK_YAW))])
    q = toon.leg_ik(q, 'r', tuple(gp + fwd * z + np.array([0.0, y, 0.0])), MB)
    return toon.drag_floor(q, MB)


_KC = None


def _s03_kick(g):
    global _KC
    tb = g - CUE['s03_b4']
    tk = g - CUE['fx_s03_door_peak']
    TK = CUE['fx_s03_door_peak']
    inside = tk < -KICK_CUT
    p = _kick_pose(g, KICK_TURN_IN if inside else KICK_TURN_OUT)
    if _KC is None:
        _KC = (add(KICK_HIP, S03D_AIM), toon.knee_point(MB, _kick_pose(TK, KICK_TURN_OUT), 'r'))
    if inside:
        fov = lerp(S03D_FOV[0], S03D_FOV[1], smooth(tb / 1.0)) + 7.0 * snap(tk, 3 * F, 0.15, 0.3) * (tk >= 0)
        cam = framed(add(_KC[0], S03D_OFF), _KC[0], fov, S03D_KXY)
    else:
        cam = framed(S03D2_POS, _KC[1], S03D2_FOV + 6.0 * snap(tk, 3 * F, 0.15, 0.3) * (tk >= 0), S03D2_KXY)
    cam = shake(cam, tk, 0.3, 0.6, 16.0, roll=3.0)
    items = B.bath_items(g, door=False) + tint(B.door_items(g, TK), DOOR_TINT)
    items += hero_items(toon.avatar_items(MB, p))
    if tk >= 0:
        items += PL.splinters(toon.toe_point(MB, p, 'r'), tk, dir=(0.0, 0.3, -1.0), n=16, size=0.9, seed=3)
    ov = []
    if tk >= 0:
        tp = pt_px(cam, toon.toe_point(MB, p, 'r'))
        ov.append({'kind': 'fx', 'name': 'flash', 'xy': (540, 600), 't': tk, 'color': 'white', 'alpha': 0.45})
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': (tp[0], tp[1]), 't': tk, 'size': 220})
        ov += speed_ov(tk, (tp[0], tp[1]), 0.3, 0.8)
    fr = {'cam': cam, 'items': items, **hero_look(KICK_HIP, 14), 'overlay': ov}
    fr['_dbg'] = {'knee': knee_px(cam, p), 'milo': head_px(cam, p), 'toe': pt_px(cam, toon.toe_point(MB, p, 'r'), 60)}
    return fr


def _march_dir():
    d = np.array(EXIT_B, float) - np.array(EXIT_A, float)
    return d / np.linalg.norm(d)


def _march_pose(g):
    tm = max(0.0, g - CUE['fx_s03_stomps'])
    d = _march_dir()
    yaw = math.degrees(math.atan2(d[0], d[2]))
    pos = np.array(EXIT_A, float) + d * toon.leg_walk_dist(tm, WALK_SPEED, WALK_STRIDE)
    p = awake({'pos': tuple(float(v) for v in pos), 'yaw': yaw, 'leg_vibe': 0.2, 'leg_t': g, 'face': 'deadpan',
               'face_side': -1.0, 'blink': 0.0})
    return toon.leg_walk(p, tm, speed=WALK_SPEED, stride=WALK_STRIDE, crouch=WALK_CROUCH), pos


def _s03_march(g):
    tm = max(0.0, g - CUE['fx_s03_stomps'])
    p, pos = _march_pose(g)
    d = _march_dir()
    left = np.array([-d[2], 0.0, d[0]])
    hip = np.array(pos, float) + np.array([0.0, 1.4, 0.0])
    cp = hip + d * S03E_FRONT + left * S03E_SIDE + np.array([0.0, S03E_HEIGHT - 1.4, 0.0])
    kp = np.array(toon.knee_point(MB, p, 'r'))
    aim = 0.5 * (hip + kp)
    cam = framed(tuple(cp), tuple(aim), S03E_FOV2, S03E_KXY2)
    n = math.floor(tm * WALK_SPEED + 1e-6)                # stomp n plants at fx_s03_stomps + n / speed
    ts = tm - n / WALK_SPEED
    cam = shake(cam, ts, 0.09, 0.18, 18.0, roll=0.8)
    TK = CUE['fx_s03_door_peak']
    items = tint(cull_near(B.bath_items(g, t_kick=TK, door=False), cam['pos'], S03E_CULL_SET), SET_TINT_E)
    door = [it for it in B.door_items(g, TK) if float(it.get('alpha', 1.0)) >= 0.99]   # no door dust over the leg
    items += cull_near(tint(door, DOOR_TINT), cam['pos'], S03E_CULL)
    items += hero_items(toon.avatar_items(MB, p))
    pp, _ = _march_pose(CUE['fx_s03_stomps'] + n / WALK_SPEED)
    items += PL.dust_puff(toon.toe_point(MB, pp, 'r'), ts, size=0.5, seed=n)
    lk = hero_look(tuple(pos), 18)
    fr = {'cam': cam, 'items': items, **lk}
    fr['_dbg'] = {'knee': knee_px(cam, p), 'milo': head_px(cam, p)}
    return fr


SHOTS = {'S01': s01, 'S02': s02, 'S03': s03}
