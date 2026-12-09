"""shots_b.py - ACT B: S04 (SWAT arrives, fried van, "Fuck."), S05 (the power-plant idea, socks + rug + wire = BOOM,
the city lights up, "Genius."), S06 (the socks disintegrate, "Perfect.").  Owner: ANIMATOR B.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  No state, no unseeded randomness.
Every camera / placement is a module-level constant so the director can nudge a frame.
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from world import look
import toon as A
import fx_ss as FX
import props_ss as PS
import set_city as SC
import set_ss as SS
from engine import project

F = 1.0 / FPS
CITY = SC.CITY
POWER = SS.POWER

# ================================================================== constants (nudge here)
# ---- S04 street (blackout)
VAN_X0 = 20.0                                   # van x at the siren (S04 cut); stops at CITY['van_stop']
VAN_STOP = CITY['van_stop']
VAN_YAW = 180.0
MILO_S04 = CITY['van_milo']                     # (8, 0, 9)
MILO_S04_YAW = 32.0                             # 3/4 between the van (+X) and the camera (+Z)
VAN_DOOR = (VAN_STOP[0] + 3.35, 0.75, VAN_STOP[2])     # rear door sill (world)
# SWAT landing spots: a diagonal staggered in depth (nearest the camera first), facing Milo
SWAT_SPOTS = [(11.0, 0.0, 10.6), (12.6, 0.0, 7.9), (14.8, 0.0, 10.4), (17.2, 0.0, 8.0)]   # b1 (CAM_S04_B)
SWAT_SPOTS_C = [(11.6, 0.0, 8.7), (13.0, 0.0, 7.9), (20.0, 0.0, 11.0), (21.5, 0.0, 9.5)]   # b2: two kneel by the cab, two off right  # b2: two advanced on Milo
SWAT_STYLES = ['swat2', 'swat1', 'swat3', 'swat4']
CAM_S04_A = {'pos': (3.6, 3.0, 17.6), 'target': (12.0, 2.5, 6.0), 'fov': 60}       # van screeches in (pans with it)
S04_A_PAN = 0.0                                # camera x lead at the cut (eases to 0 on the stop)
CAM_S04_B = {'pos': (2.0, 12.0, 19.5), 'target': (15.3, 1.7, 7.6), 'fov': 38}   # high: depth stagger reads vertically       # SWAT hop out (depth)
CAM_S04_C = {'pos': (3.5, 3.6, 16.5), 'target': (12.5, 2.4, 6.0), 'fov': 56}       # Milo + van, the fry
S04_FACE_DIST = 6.6                             # S04 b3 / S05 b1 close-up distance from the head
S04_FACE_FOV = 34
MILO_S04_CLOSE_YAW = -52.0                      # faces the camera, the smoking van behind him

# ---- power station
RUG = POWER['rug']
RUG_YAW = POWER['yaw']['rug']
RUG_LIFT = 0.4                                  # stand ON the shag (tuft tips ~0.6), so the socks show
CAM_S05_WIDE = {'pos': (3.4, 6.0, -584.5), 'target': (-1.6, 3.3, -598.5), 'fov': 50}
CAM_S05_FEET = {'pos': (-0.7, 2.5, -593.2), 'target': (-1.9, 0.55, -597.6), 'fov': 34}
CAM_S05_TOUCH = {'pos': (1.5, 4.2, -588.0), 'target': (-0.6, 3.0, -597.0), 'fov': 40}
CAM_S05_MED = {'pos': (-0.2, 4.6, -585.5), 'target': (-1.4, 3.6, -597.6), 'fov': 40}
CAM_SKY = {'pos': (-62.0, 30.0, 7.0), 'target': (30.0, 10.0, 7.0), 'fov': 56}
CAM_SKY_END = {'pos': (-54.0, 34.0, 7.0), 'target': (30.0, 12.0, 7.0), 'fov': 52}
S06_FACE_DIST = 6.4
S06_FACE_FOV = 34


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


def snap(t, dur=4 * F, over=0.12):
    """0 -> 1 over dur frames with a small overshoot, then settles (pose snaps)."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return (1 + over) * (1 - (1 - u) ** 2)
    u = t - dur
    return 1.0 + over * math.exp(-u * 14.0) * math.cos(u * 30.0)


def spring(t, freq=3.0, damp=5.0):
    if t < 0:
        return 0.0
    return math.exp(-damp * t) * math.cos(2 * math.pi * freq * t)


def shake(cam, t, amp=0.15, dur=0.25, freq=22.0, seed=0.0):
    if t < 0 or t > dur:
        return cam
    k = (1 - t / dur) ** 2 * amp
    dx = k * math.sin(2 * math.pi * freq * t + seed)
    dy = k * math.sin(2 * math.pi * freq * 1.3 * t + 1.7 + seed)
    c = dict(cam)
    c['pos'] = add(cam['pos'], (dx, dy, 0))
    c['target'] = add(cam['target'], (dx, dy, 0))
    return c


def zpunch(cam, t, amt=0.2, dur=4 * F):
    """fov punch-in by amt (fraction) over dur with overshoot; t since the punch."""
    if t <= 0:
        return cam
    c = dict(cam)
    c['fov'] = cam['fov'] * (1 - amt * snap(t, dur, 0.15))
    return c


def blink_at(t, period=3.1, phase=0.0):
    u = (t + phase) % period
    if u < 0.16:
        return math.sin(math.pi * u / 0.16)
    return 0.0


def face_px(cam, style, pose):
    """(x, y of the head centre, head height px) - same measure as tools/probe.py."""
    M, size = A.part_matrices(style, pose)['head']
    hc = (float(M[0][3]), float(M[1][3]), float(M[2][3]))
    k = 0.5 * float(size[1])
    c = project(cam, hc)
    a = project(cam, (hc[0], hc[1] + k, hc[2])); b = project(cam, (hc[0], hc[1] - k, hc[2]))
    return round(c[0]), round(c[1]), round(abs(a[1] - b[1]))


def pt_px(cam, p, size_w=1.0):
    c = project(cam, p)
    e = project(cam, (p[0], p[1] + size_w * 0.5, p[2]))
    return round(c[0]), round(c[1]), round(2 * abs(c[1] - e[1]))


def yaw_to(a, b):
    return math.degrees(math.atan2(b[0] - a[0], b[2] - a[2]))


def face_cam(head, yaw, dist, fov, up=0.0, drop=0.55, side=0.0):
    """Camera in front of a head (yaw = where the face points), looking slightly below the head so it sits high."""
    r = math.radians(yaw + side)
    d = np.array([math.sin(r), 0.0, math.cos(r)])
    pos = np.array(head, float) + d * dist + np.array([0.0, up, 0.0])
    tgt = np.array(head, float) - np.array([0.0, drop, 0.0])
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in tgt), 'fov': float(fov)}


def hand_pt(style, pose, side, out=0.2):
    H = A.hand_matrix(style, pose, side)
    return tuple(H[:3, 3] - out * H[:3, 1])


def milo_spiked(pose):
    st = FX.spiked_style('milo')
    return A.avatar_items(st, pose) + FX.spike_hair('milo', pose)


def frame(cam, items, lk, ov=None, dbg=None):
    fr = {'cam': cam, 'items': items, **lk, 'overlay': [o for o in (ov or []) if o]}
    if dbg:
        fr['_dbg'] = dbg
    return fr


def fx_ov(name, xy, t, **kw):
    d = {'kind': 'fx', 'name': name, 'xy': xy, 't': t}
    d.update(kw)
    return d


# ================================================================== S04 street pieces
def van_state(g):
    """-> (pos, pitch, charred, doors_open, lights)"""
    a, stop = CUT['S04'][0], CUE['fx_s04_stop']
    u = clamp((g - a) / (stop - a))
    x = VAN_STOP[0] + (VAN_X0 - VAN_STOP[0]) * (1 - u) ** 2.2
    pitch = 0.0
    if g < stop:
        pitch = -2.5 * smooth((g - (stop - 0.25)) / 0.25)            # braking: nose dips
    else:
        pitch = -6.0 * spring(g - stop, 2.6, 5.5)                    # nose dip + rock back on the stop
    doors = smooth((g - CUE['fx_s04_door1']) / (5 * F))
    ch = smooth((g - CUE['fx_s04_sizzle']) / (6 * F))
    return (x, 0.0, VAN_STOP[2]), pitch, ch, doors


def van_items(g, with_glow=True):
    pos, pitch, ch, doors = van_state(g)
    items = PS.prop('van', pos=pos, rot=(VAN_YAW, pitch, 0), charred=ch, doors_open=doors)
    if with_glow and ch < 0.95:
        lit = 1.0 - ch
        # headlights (cab nose at -X) + flashing light bar
        for sz in (1, -1):
            items.append(FX._sprite((pos[0] - 3.4, 0.95, pos[2] + sz * 0.85), 2.4, (255, 244, 200), 0.75 * lit))
        ph = int(g * 8) % 2
        items.append(FX._sprite((pos[0] + 0.95, 3.35, pos[2]), 2.6, (255, 50, 50), (0.9 if ph else 0.35) * lit))
        items.append(FX._sprite((pos[0] - 0.15, 3.35, pos[2]), 2.6, (60, 120, 255), (0.35 if ph else 0.9) * lit))
    return items


def swat_pose(i, g, spots=None):
    """SWAT i hops out of the rear doors (staggered), lands with a squash, snaps to a brace on door2."""
    st = SWAT_STYLES[i]
    spot = (spots or SWAT_SPOTS)[i]
    t0 = CUE['fx_s04_door1'] + 0.06 + 0.06 * i
    hop = 0.24
    yaw_end = yaw_to(spot, MILO_S04)
    face = 'angry'
    if g < t0:
        return None
    if g < t0 + hop:
        u = (g - t0) / hop
        door = (VAN_DOOR[0], 0.0, VAN_DOOR[2] + (0.5 if i % 2 else -0.5))
        ctl = (max(VAN_DOOR[0], spot[0]) + 1.2, 0.0, max(VAN_DOOR[2] + 3.0, spot[2] + 1.0))   # out past the rear first
        p = lerp(lerp(door, ctl, u), lerp(ctl, spot, u), u)
        lift = VAN_DOOR[1] * (1 - u) + 1.4 * math.sin(math.pi * u)
        pose = {'pos': (p[0], 0.0, p[2]), 'yaw': lerp(90.0, yaw_end, u), 'lift': lift, 'face': face,
                'leg_l': (20, 0), 'leg_r': (-10, 0), 'knee_l': 30, 'knee_r': 20,
                'arm_l': (30, 20), 'arm_r': (30, 20), 'elbow_l': 30, 'elbow_r': 30}
        return st, pose
    tl = g - (t0 + hop)
    sq = 1.0 - 0.14 * spring(tl, 4.0, 9.0) if tl < 0.4 else 1.0
    pose = {'pos': spot, 'yaw': yaw_end, 'face': face, 'squash': sq, 'blink': blink_at(g, 3.3, i * 0.9)}
    k = snap(g - CUE['fx_s04_door2'], 4 * F)
    if spots is SWAT_SPOTS_C and i < 2:                    # b2: kneeling aim by the cab (keeps the van side clear)
        pose = A.crouch(pose, 0.75)
        pose.update(arm_l=(80, -12), arm_r=(86, -6), elbow_l=26, elbow_r=20, face='angry', yaw=yaw_end)
        tf = g - CUE['fx_s04_sizzle']
        if tf >= 0:
            fk = min(snap(tf, 3 * F, 0.2), 1.1)
            pose.update(face='shocked', arm_l=(150 * fk, 30), arm_r=(150 * fk, 30), elbow_l=20, elbow_r=20,
                        pitch=-12 * fk, head_pitch=-12)
        return st, pose
    # brace / aim: arms forward, elbows bent, feet apart, slight crouch
    pose.update(arm_l=(lerp(20, 70, clamp(k, 0, 1.2)), -14), arm_r=(lerp(20, 76, clamp(k, 0, 1.2)), -8),
                elbow_l=60 * k, elbow_r=50 * k, leg_l=(-14 * k, 10 * k), leg_r=(18 * k, 6 * k),
                knee_l=16 * k, knee_r=24 * k, bend=10 * k, ground=True)
    # flinch on the sizzle: jump back, shocked
    tf = g - CUE['fx_s04_sizzle']
    if tf >= 0:
        fk = snap(tf, 3 * F, 0.2)
        pose.update(face='shocked', lift=0.5 * max(0.0, math.sin(min(math.pi, tf / 0.3 * math.pi))),
                    arm_l=(140 * min(fk, 1.1), 30), arm_r=(140 * min(fk, 1.1), 30), elbow_l=20, elbow_r=20,
                    bend=-8 * fk, head_pitch=-10)
    return st, pose


def swat_items(g, spots=None):
    out = []
    for i in range(4):
        sp = swat_pose(i, g, spots)
        if sp:
            out += A.avatar_items(*sp)
    return out


def milo_s04_pose(g):
    pose = {'pos': MILO_S04, 'yaw': MILO_S04_YAW, 'face': 'deadpan', 'blink': blink_at(g, 2.9, 0.4)}
    # head follows the arriving van
    pos, _, _, _ = van_state(g)
    pose['head_yaw'] = -22.0 + 30.0 * clamp((pos[0] - VAN_STOP[0]) / 20, 0, 1)
    ts = g - CUE['w_hands'] + 0.32                         # hands snap up during "raise your hands"
    if ts > 0:
        k = snap(ts, 4 * F)
        pose = A.surrender(pose, k)
        pose['face'] = 'deadpan'
        pose['blink'] = blink_at(g, 2.9, 0.4)
    if g >= CUE['fx_s04_sizzle']:
        pose['face'] = 'shocked' if g < CUE['fx_s04_sizzle'] + 0.35 else 'worried'
    return pose


def street_items():
    return list(SC.city_items('blackout'))


def fry_fx(g, mpose, cam_seed=0):
    """Finger bolts + sparks into the van, black puffs, after the sizzle."""
    out = []
    tz = g - CUE['fx_s04_sizzle']
    tf = g - CUE['w_fry']
    st = FX.spiked_style('milo')
    hl, hr = hand_pt(st, mpose, 'l', -0.1), hand_pt(st, mpose, 'r', -0.1)
    if tf >= 0 and tz < 0:                                 # anticipation: fingertips crackle
        out += FX.arcs(add(hr, (0, 0.25, 0)), g, seed=11, n=3, radius=0.35, k=0.7)
        out += FX.arcs(add(hl, (0, 0.25, 0)), g, seed=12, n=3, radius=0.35, k=0.7)
    if 0 <= tz < 0.5:
        k = 1.0 if tz < 0.3 else 1 - (tz - 0.3) / 0.2
        vp, _, _, _ = van_state(g)
        tg = [(vp[0] - 1.0, 2.4, vp[2] + 1.4), (vp[0] + 0.8, 3.1, vp[2] + 0.6), (vp[0] + 2.0, 1.8, vp[2] + 1.4)]
        # all from the hand on the van side (screen right in CAM_S04_C), starting a little off it toward the van,
        # so no bolt crosses his face
        hv = hl if project(CAM_S04_C, hl)[0] > project(CAM_S04_C, hr)[0] else hr
        src = add(hv, (0.45, 0.1, -0.35))
        out += FX.bolt(src, tg[0], g, seed=21, width=0.09, branches=1, k=k)
        out += FX.bolt(src, tg[1], g, seed=22, width=0.09, branches=1, k=k)
        out += FX.bolt(src, tg[2], g, seed=23, width=0.07, branches=0, k=k)
        for j, p in enumerate(tg):
            out += FX.sparks(p, tz, seed=30 + j, n=10, speed=7.0)
    if tz >= 0:
        vp, _, _, _ = van_state(g)
        for j in range(8):                                 # black puffs popping off the van, then rolling smoke
            ts = tz - 0.05 * j if j < 4 else (tz - 0.25 - 0.3 * (j - 4))
            out += FX.puff((vp[0] - 2.0 + 1.3 * (j % 4), 3.0 + 0.3 * (j % 2), vp[2] + 0.4 * ((j % 3) - 1)), ts,
                           seed=40 + j, size=1.3, color=(52, 50, 54))
    return out


def van_smoke(g, base, n=6, period=0.35, size=1.5):
    """Rolling dark smoke from the charred van (deterministic cycle)."""
    out = []
    tz = g - CUE['fx_s04_sizzle']
    if tz < 0:
        return out
    for j in range(n):
        ts = (tz + j * period) % (n * period * 0.6) if tz > 0.6 else tz - j * 0.08
        out += FX.puff(add(base, (0.6 * math.sin(j * 2.1), 0.0, 0.5 * math.cos(j * 1.7))), ts,
                       seed=60 + j, size=size, color=(70, 68, 72))
    return out


# ================================================================== S04
def _s04_a(t, g):
    """b1a: the SWAT van screeches in (headlights, light bar), nose dip on the stop; Milo deadpan left."""
    vp, _, _, _ = van_state(g)
    cam = dict(CAM_S04_A)
    trk = clamp((vp[0] - VAN_STOP[0]) / (VAN_X0 - VAN_STOP[0]))
    cam['target'] = add(cam['target'], (S04_A_PAN * trk, 0, 0))
    cam = shake(cam, g - CUE['fx_s04_stop'], 0.10, 0.25)
    mp = milo_s04_pose(g)
    items = street_items() + van_items(g) + milo_spiked(mp)
    ov = []
    ts = g - CUE['fx_s04_stop']
    if ts >= 0:
        ov.append(fx_ov('dust', tuple(round(v) for v in project(cam, (VAN_STOP[0] - 2.5, 0, VAN_STOP[2] + 1.4))[:2]),
                        ts, size=200))
    else:
        ov.append(fx_ov('speed', (540, 900), g - CUT['S04'][0], dir='radial', strength=0.5))
    lp = (vp[0] - 1.5, 2.05, vp[2] + 1.43)
    return frame(cam, items, look('night', center=MILO_S04, radius=26), ov,
                 {'milo': face_px(cam, 'milo', mp), 'SWATtxt': pt_px(cam, lp, 0.94)})


def _s04_b(t, g):
    """b1b: rear doors open, four SWAT hop out staggered in depth, brace on door2."""
    cam = dict(CAM_S04_B)
    tb = g - CUE['fx_s04_door1']
    cam['pos'] = add(cam['pos'], (0.5 * smooth(tb / 0.7), 0, 0))
    cam = zpunch(cam, g - CUE['fx_s04_door2'], 0.12)
    mp = milo_s04_pose(g)
    items = street_items() + van_items(g) + swat_items(g) + milo_spiked(mp)
    dbg = {'milo': face_px(cam, 'milo', mp)}
    for i in range(4):
        sp = swat_pose(i, g)
        if sp:
            dbg['swat%d' % i] = face_px(cam, sp[0], sp[1])
    vp, _, _, _ = van_state(g)
    dbg['SWATtxt'] = pt_px(cam, (vp[0] - 1.5, 2.05, vp[2] + 1.43), 0.94)
    return frame(cam, items, look('night', center=(14, 0, 8), radius=26), [], dbg)


def _s04_c(t, g):
    """b2: Milo raises his hands, finger bolts fry the van black on the sizzle, SWAT flinch."""
    cam = dict(CAM_S04_C)
    tb = g - CUE['s04_b2']
    cam['pos'] = add(cam['pos'], (0, 0, -0.9 * smooth(tb / 2.0)))
    cam = zpunch(cam, g - CUE['fx_s04_sizzle'], 0.08)
    cam = shake(cam, g - CUE['fx_s04_sizzle'], 0.16, 0.3)
    mp = milo_s04_pose(g)
    items = street_items() + van_items(g) + swat_items(g, SWAT_SPOTS_C) + milo_spiked(mp) + fry_fx(g, mp)
    vp, _, _, _ = van_state(g)
    items += van_smoke(g, (vp[0], 3.2, vp[2]), n=4)
    ov = []
    tz = g - CUE['fx_s04_sizzle']
    if tz >= 0:
        ov.append(fx_ov('flash', (540, 960), tz, color=(160, 240, 255), alpha=0.6))
    dbg = {'milo': face_px(cam, 'milo', mp), 'SWATtxt': pt_px(cam, (vp[0] - 1.5, 2.05, vp[2] + 1.43), 0.94),
           'handR': pt_px(cam, hand_pt('milo', mp, 'r'), 0.3)}
    for i in (0, 1):
        sp = swat_pose(i, g, SWAT_SPOTS_C)
        dbg['swat%d' % i] = face_px(cam, sp[0], sp[1])
    return frame(cam, items, look('night', center=MILO_S04, radius=26), ov, dbg)


def close_pose(g, face):
    return {'pos': MILO_S04, 'yaw': MILO_S04_CLOSE_YAW, 'face': face, 'arm_l': (12, 8), 'arm_r': (12, 8),
            'elbow_l': 10, 'elbow_r': 10}


def close_cam(pose, dist=S04_FACE_DIST, fov=S04_FACE_FOV):
    st = FX.spiked_style('milo')
    hc = A.head_center(st, pose)
    return face_cam(hc, MILO_S04_CLOSE_YAW, dist, fov, up=0.25, drop=0.75, side=8.0)


def _close_items(g, pose):
    vp, _, _, _ = van_state(g)
    items = list(SC.city_items_near(MILO_S04, 40, 'blackout')) + van_items(g) + milo_spiked(pose)
    items += van_smoke(g, (vp[0], 3.2, vp[2]), n=6, size=1.8)
    return items


def _s04_d(t, g):
    """b3 "Fuck.": dead-still close-up, worried brows, the charred van smoking behind."""
    pose = close_pose(g, 'worried')
    cam = close_cam(pose)
    return frame(cam, _close_items(g, pose), look('night', center=MILO_S04, radius=20), [],
                 {'milo': face_px(cam, 'milo', pose)})


def s04(t, g):
    if g < CUE['fx_s04_door1']:
        return _s04_a(t, g)
    if g < CUE['s04_b2']:
        return _s04_b(t, g)
    if g < CUE['s04_b3']:
        return _s04_c(t, g)
    return _s04_d(t, g)


# ================================================================== S05
def _s05_a(t, g):
    """b1 "Wait - I know": same close-up, brows snap to excited on the cut, zoom punch."""
    pose = close_pose(g, 'excited')
    pose['head_pitch'] = -4
    pose['blink'] = 0.0
    cam = close_cam(pose)
    cam = zpunch(cam, g - CUT['S05'][0], 0.18)
    fp = face_px(cam, 'milo', pose)
    ov = [fx_ov('pop', (min(900, fp[0] + 300), max(260, fp[1] - 280)), g - CUT['S05'][0], size=150)]
    return frame(cam, _close_items(g, pose), look('night', center=MILO_S04, radius=20), ov,
                 {'milo': face_px(cam, 'milo', pose)})


def rug_pose(g, face='smug', **kw):
    p = {'pos': RUG, 'yaw': RUG_YAW, 'face': face, 'blink': blink_at(g, 2.7, 0.3), 'lift': RUG_LIFT}
    p.update(kw)
    return p


def _thin_rug(items, cam, keep=0.9):
    """Feet close-ups: drop the shag tufts between the camera and the feet (they read as giant crystals up close)."""
    f = np.array(RUG, float)
    d = np.array(cam['pos'], float) - f
    d[1] = 0.0
    d /= np.linalg.norm(d) + 1e-9
    out = []
    for it in items:
        if it.get('mesh_key') == 'ss_tuft':
            m = it['m']
            if (m[0][3] - f[0]) * d[0] + (m[2][3] - f[2]) * d[2] > keep:
                continue
        out.append(it)
    return out


def power_frame(cam, items, g, ov=None, dbg=None, center=RUG, thin=False):
    base = SS.power_items(g)
    if thin:
        base = _thin_rug(base, cam)
    return frame(cam, base + items, SS.power_look(center=center, radius=18), ov, dbg)


def _s05_b(t, g):
    """b2 "hired as the city's power plant": the hall, Milo in socks on the rug, arms crossed; punch on "plant"."""
    tb = g - CUE['s05_b2']
    cam = dict(CAM_S05_WIDE)
    k = smooth(tb / 1.4)
    cam['pos'] = lerp(cam['pos'], add(cam['pos'], (-1.0, -0.6, -2.5)), k)
    cam = zpunch(cam, g - CUE['w_plant'], 0.2)
    pose = A.arms_crossed(rug_pose(g, 'smug'))
    pose['head_pitch'] = -6
    ov = []
    tp = g - CUE['w_plant']
    if tp >= 0:
        fp = face_px(cam, 'milo_socks', pose)
        ov.append(fx_ov('sparkle', (fp[0] + 80, fp[1] - 60), tp, size=70))
    return power_frame(cam, A.avatar_items('milo_socks', pose), g, ov,
                       {'milo': face_px(cam, 'milo_socks', pose)})


def _s05_c(t, g):
    """b3 "Wool socks, shag rug": low feet cam, socks shuffling furiously in place, static sparks off the rug."""
    tb = g - CUE['s05_b3']
    cam = dict(CAM_S05_FEET)
    cam = zpunch(cam, g - CUE['w_rug'], 0.12)
    pose = A.walk(rug_pose(g, 'excited'), tb, speed=5.5, amp=0.3)
    pose['bend'] = 6
    items = A.avatar_items('milo_socks', pose)
    fx = []
    for j in range(10):                                    # sparks every ~0.13 s, alternating feet
        te = tb - 0.13 * j
        if te < 0:
            continue
        side = 'l' if j % 2 else 'r'
        Fm = A.foot_matrix('milo_socks', pose, side)
        fp = tuple(Fm[:3, 3] + np.array([0, 0.15, 0]))
        fx += FX.sparks(fp, te % 1.3, seed=80 + j, n=8, speed=4.5, dir=(0, 1, 0.3))
    for side, sd in (('l', 91), ('r', 92)):
        Fm = A.foot_matrix('milo_socks', pose, side)
        fx += FX.arcs(tuple(Fm[:3, 3] + np.array([0, 0.1, 0])), g, seed=sd, n=3, radius=0.5, k=0.45)
    dbg = {}
    for side in ('l', 'r'):
        Fm = A.foot_matrix('milo_socks', pose, side)
        dbg['sock_' + side] = pt_px(cam, tuple(Fm[:3, 3] + np.array([0, 0.15, 0])), 0.6)
    return power_frame(cam, items + fx, g, [], dbg, thin=True)


def touch_arm(g):
    """arm_r (fwd, side) for the reach: hang -> wind-up by "wire" -> creep -> contact on the BOOM."""
    a0 = (8.0, 6.0)
    wind = (56.0, 14.0)
    near = (66.0, 18.0)
    hit = tuple(SS.TOUCH_POSE['arm_r'])
    if g < CUE['w_wire5']:
        return lerp(a0, wind, snap(g - CUE['s05_b4'], 5 * F, 0.06) if g > CUE['s05_b4'] else 0.0)
    if g < CUE['fx_s05_boom'] - 3 * F:
        return lerp(wind, near, smooth((g - CUE['w_wire5']) / (CUE['fx_s05_boom'] - 3 * F - CUE['w_wire5'])))
    return lerp(near, hit, clamp((g - (CUE['fx_s05_boom'] - 3 * F)) / (3 * F)))


def _s05_d(t, g):
    """b4 "touch a wire - boom": finger creeps to the copper tip, contact + BOOM on fx_s05_boom."""
    tb = g - CUE['fx_s05_boom']
    cam = dict(CAM_S05_TOUCH)
    cam = zpunch(cam, tb, -0.12, 3 * F) if tb > 0 else cam
    cam = shake(cam, tb, 0.35, 0.45)
    face = 'excited' if tb < 0 else 'shocked'
    pose = rug_pose(g, face, arm_r=touch_arm(g), head_yaw=8)
    if tb >= 0:
        pose['bend'] = -4 * spring(tb, 3, 4)
    tip = POWER['wire_tip']
    use_xray = 0 <= tb < 0.2 and int(tb * 30) % 2 == 0
    items = FX.xray_items('milo_socks', pose, 1.0, g) if use_xray else A.avatar_items('milo_socks', pose)
    fx = []
    tsp = g - CUE['fx_s05_spark']
    if tsp >= 0 and tb < 0:
        fx += FX.arcs(tip, g, seed=101, n=4, radius=0.45, k=0.9)
        fx += FX.sparks(tip, tsp % 0.25, seed=102 + int(tsp / 0.25), n=6, speed=3.5)
    if tb >= 0:
        top = add(tip, (0.0, 13.0, 0.0))
        k = 1.0 if tb < 0.35 else max(0.0, 1 - (tb - 0.35) / 0.25)
        fx += FX.bolt(tip, top, g, seed=111, width=0.5, branches=3, k=k)
        fx += FX.sparks(tip, tb, seed=112, n=22, speed=11.0)
        fx += FX.shockwave((RUG[0], 0.15, RUG[2]), tb, radius=10.0)
        fx += FX.arcs(tip, g, seed=113, n=6, radius=1.0, k=k)
    ov = []
    if tb >= 0:
        ov.append(fx_ov('flash', (540, 960), tb, color='white', alpha=0.95))
        ov.append(fx_ov('shock', tuple(round(v) for v in project(cam, tip)[:2]), tb, size=420))
    return power_frame(cam, items + fx, g, ov,
                       {'milo': face_px(cam, 'milo_socks', pose), 'tip': pt_px(cam, tip, 0.4),
                        'hand': pt_px(cam, hand_pt('milo_socks', pose, 'r'), 0.4)})


def _s05_e(t, g):
    """b5 "Free electricity for everyone": the blackout city lights up gold in a wave (choir / hum)."""
    tb = g - CUE['fx_s05_choir']
    k = smooth(tb / (CUE['w_everyone'] - CUE['fx_s05_choir'] + 0.15))
    u = smooth((g - CUE['s05_b5']) / (CUE['s05_b6'] - CUE['s05_b5']))
    cam = {'pos': lerp(CAM_SKY['pos'], CAM_SKY_END['pos'], u), 'target': lerp(CAM_SKY['target'], CAM_SKY_END['target'], u),
           'fov': lerp(CAM_SKY['fov'], CAM_SKY_END['fov'], u)}
    items = SC.city_wave(k)
    ov = [fx_ov('flash', (540, 960), g - CUE['fx_s05_hum'], color='gold', alpha=0.45)]
    if k > 0.6:
        ov.append(fx_ov('vignette_gold', (540, 960), tb, strength=0.6 * (k - 0.6) / 0.4))
    return frame(cam, items, look('night', center=(4, 0, 7), radius=60), ov, {})


def _s05_f(t, g):
    """b6 "Genius.": Milo medium on the rug, smug grin, ding sparkle."""
    tb = g - CUE['s05_b6']
    cam = dict(CAM_S05_MED)
    cam = zpunch(cam, tb, 0.1)
    pose = A.arms_crossed(rug_pose(g, 'smug', head_pitch=-8, head_yaw=10))
    fp = face_px(cam, 'milo_socks', pose)
    ov = [fx_ov('sparkle', (fp[0] + 70, fp[1] - 70), tb, size=90, n=3)]
    return power_frame(cam, A.avatar_items('milo_socks', pose), g, ov, {'milo': fp})


def s05(t, g):
    if g < CUE['s05_b2']:
        return _s05_a(t, g)
    if g < CUE['s05_b3']:
        return _s05_b(t, g)
    if g < CUE['s05_b4']:
        return _s05_c(t, g)
    if g < CUE['s05_b5']:
        return _s05_d(t, g)
    if g < CUE['s05_b6']:
        return _s05_e(t, g)
    return _s05_f(t, g)


# ================================================================== S06
BARE = dict(A.TOON_STYLES['milo'], name='milo_bare', shoes=A.SKIN, shoe_kind='sneaker')


def milo_feet_items(pose, gone_l, gone_r):
    """milo_socks with each sock swapped for a bare foot once it has crumbled (leg items: 4 per sock leg, 3 bare)."""
    sk = A.avatar_items('milo_socks', pose)
    if not (gone_l or gone_r):
        return sk
    br = A.avatar_items(BARE, pose)
    left = br[0:3] if gone_l else sk[0:4]
    right = br[3:6] if gone_r else sk[4:8]
    return left + right + sk[8:]


def sock_fx(g, pose):
    out = []
    for side, cue, sd in (('l', 'fx_s06_poof1', 0), ('r', 'fx_s06_poof2', 1)):
        tp = g - CUE[cue]
        if tp < -0.25:
            continue
        Fm = A.foot_matrix('milo_socks', pose, side)
        fp = tuple(Fm[:3, 3])
        if tp < 0:                                         # the sock trembles and greys a little before it goes
            out += FX.arcs(add(fp, (0, 0.2, 0)), g, seed=120 + sd, n=2, radius=0.3, k=0.5)
            continue
        out += FX.puff(add(fp, (0, 0.35, 0.1)), tp, seed=130 + sd, size=0.55, color=(170, 168, 166))
        out += FX.puff(add(fp, (0.3, 0.7, 0.0)), tp - 0.12, seed=132 + sd, size=0.45, color=(150, 148, 148))
        k = clamp(tp / 0.25)
        out += PS.prop('sock_dust', pos=add(fp, (0.25 if side == 'r' else -0.25, 0.15, 0.45)), rot=(sd * 40, 0, 0),
                       scale=0.75, k=k, t=g)
    return out


def _s06_a(t, g):
    """b1 "Wait, fuck - the socks disintegrate": medium -> tilt down to the socks, they crumble on poof1 / poof2."""
    tb = g - CUE['s06_b1']
    u = smooth((g - (CUE['w_socks6'] - 0.45)) / 0.4)
    cam = {'pos': lerp(CAM_S05_MED['pos'], CAM_S05_FEET['pos'], u),
           'target': lerp(CAM_S05_MED['target'], CAM_S05_FEET['target'], u),
           'fov': lerp(CAM_S05_MED['fov'], CAM_S05_FEET['fov'], u)}
    cam = shake(cam, g - CUE['fx_s06_poof1'], 0.05, 0.2)
    cam = shake(cam, g - CUE['fx_s06_poof2'], 0.05, 0.2, seed=1.3)
    face = 'smug' if g < CUE['s06_b1'] else 'worried'
    ks = snap(tb, 4 * F)
    pose = rug_pose(g, face, head_pitch=lerp(-8, 14, clamp(ks)), head_yaw=10)
    pose = A.arms_crossed(pose) if tb < 0.0 else dict(pose, arm_l=(lerp(70, 10, clamp(ks)), 10),
                                                       arm_r=(lerp(70, 10, clamp(ks)), 10), elbow_l=20, elbow_r=20)
    gl, gr = g >= CUE['fx_s06_poof1'] + 3 * F, g >= CUE['fx_s06_poof2'] + 3 * F
    items = milo_feet_items(pose, gl, gr) + sock_fx(g, pose)
    dbg = {'milo': face_px(cam, 'milo_socks', pose)}
    for side in ('l', 'r'):
        Fm = A.foot_matrix('milo_socks', pose, side)
        dbg['sock_' + side] = pt_px(cam, tuple(Fm[:3, 3] + np.array([0, 0.15, 0])), 0.6)
    return power_frame(cam, items, g, [], dbg, thin=u > 0.5)


def face_pose_s06(g, face, **kw):
    p = rug_pose(g, face, **kw)
    return p


def s06_face_cam(pose, dist=S06_FACE_DIST, fov=S06_FACE_FOV):
    hc = A.head_center('milo_socks', pose)
    return face_cam(hc, RUG_YAW, dist, fov, up=0.2, drop=0.75, side=-12.0)


def _s06_b(t, g):
    """b1 tail (on "ten"): quick cut up to the worried face, sweat drops."""
    tb = g - CUE['w_ten']
    pose = face_pose_s06(g, 'worried', head_pitch=4, arm_l=(10, 10), arm_r=(10, 10))
    cam = s06_face_cam(pose, S06_FACE_DIST + 0.6)
    cam = zpunch(cam, tb, 0.1)
    fp = face_px(cam, 'milo_socks', pose)
    ov = [fx_ov('sweatdrops', (fp[0] + 120, fp[1] - 90), tb, size=90, n=3)]
    return power_frame(cam, A.avatar_items(BARE, pose), g, ov, {'milo': fp})


def _s06_c(t, g):
    """b2 "Perfect.": big face, wide grin, eyes narrowed, slow push-in under the riser, cyan glint in the eyes."""
    tb = g - CUE['s06_b2']
    pose = face_pose_s06(g, 'smug', head_pitch=-4, arm_l=(10, 10), arm_r=(10, 10))
    pose['blink'] = 0.0
    tr = g - CUE['fx_s06_riser']
    dist = S06_FACE_DIST - 0.9 * smooth(tb / 0.4) * 0 - 0.9 * smooth(tr / (CUT['S06'][1] - CUE['fx_s06_riser']))
    cam = s06_face_cam(pose, dist)
    cam = zpunch(cam, tb, 0.12)
    items = A.avatar_items(BARE, pose)
    hc = A.head_center('milo_socks', pose)
    fx = []
    if tr >= 0:
        # cyan glint by each eye (a little off the face, at eye height), crackle behind the head
        r = math.radians(RUG_YAW)
        fwd = np.array([math.sin(r), 0, math.cos(r)]); right = np.array([math.cos(r), 0, -math.sin(r)])
        gl = 0.5 + 0.5 * math.sin(tr * 9.0)
        for s in (-1, 1):
            p = np.array(hc) + fwd * 0.62 + right * 0.2 * s + np.array([0, 0.08, 0])
            fx.append(FX._sprite(tuple(p), 0.12 + 0.06 * gl, FX.CYAN, 0.45 + 0.3 * gl))
        fx += FX.arcs(tuple(np.array(hc) - fwd * 1.6 + np.array([0, 0.2, 0])), g, seed=140, n=4, radius=1.0,
                      k=smooth(tr / 0.8))
    fp = face_px(cam, 'milo_socks', pose)
    ov = []
    tg = g - CUE['w_voltage']
    if tg >= 0:
        ov.append(fx_ov('sparkle', (fp[0] + 110, fp[1] - 40), tg, size=60, n=2))
    return power_frame(cam, items + fx, g, ov, {'milo': fp})


def s06(t, g):
    if g < CUE['w_ten']:
        return _s06_a(t, g)
    if g < CUE['s06_b2']:
        return _s06_b(t, g)
    return _s06_c(t, g)


SHOTS = {'S04': s04, 'S05': s05, 'S06': s06}
