"""shots_d.py - ACT D, the ending: S13 (the sacrifice + the jump), S14 (the hug + the alarm), S15 (the twist,
the final freeze = the thumbnail).  Owner: ANIMATOR D.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  No state, no randomness.
Every camera and placement is a module-level constant so the director can nudge a frame.
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from world import look
from engine import project
import avatar as A
import horror as H
import props_fog  # noqa: F401  (registers red_flashlight / rifle for avatar prop_r)
import set_bridge as B
import set_harbor as HB

F = 1.0 / FPS
BR = B.BRIDGE
FOG13 = 30.0                     # act C's fog front at the end of S12 (shots_c FOG12_B)

FLASH = {'name': 'red_flashlight', 'module': 'props_fog', 'rot': (0, 90, 0), 'on': 1}        # arm hanging
FLASH_FWD = {'name': 'red_flashlight', 'module': 'props_fog', 'rot': (0, 0, 180), 'on': 1}   # arm forward


# ------------------------------------------------------------------ small helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x)
    return x * x * x


def lerp(a, b, k):
    if isinstance(a, (tuple, list)):
        return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))
    return a + (b - a) * k


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def snap(t, dur=4 * F, over=0.12, settle=0.3):
    """0 before t=0 -> 1 over `dur` with an overshoot of `over`, settling over `settle` s."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return (1 + over) * (1 - (1 - u) ** 2)
    u = (t - dur) / settle
    if u >= 1:
        return 1.0
    return 1 + over * (1 - u) ** 2 * math.cos(math.pi * 1.5 * u)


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


def blink(t, period=3.1, phase=0.0, dur=0.16):
    u = (t + phase) % period
    return math.sin(math.pi * u / dur) if u < dur else 0.0


def cam_lerp(a, b, k):
    c = {'pos': lerp(a['pos'], b['pos'], k), 'target': lerp(a['target'], b['target'], k),
         'fov': lerp(a['fov'], b['fov'], k)}
    if 'roll' in a or 'roll' in b:
        c['roll'] = lerp(a.get('roll', 0.0), b.get('roll', 0.0), k)
    return c


def zoom(cam, k):
    c = dict(cam)
    c['fov'] = cam['fov'] * (1 - k)
    return c


def face_px(cam, style, pose):
    """(x, y of the head centre, head block height px) - same measure as tools/probe.face_px."""
    import cast
    hc = A.head_center(style, pose)
    k = 0.6 * float(pose.get('scale', 1.0)) * float(cast.STYLES[style].get('scale') or 1.0)
    c = project(cam, hc)
    a = project(cam, (hc[0], hc[1] + k, hc[2]))
    b = project(cam, (hc[0], hc[1] - k, hc[2]))
    return round(c[0]), round(c[1]), round(abs(a[1] - b[1]))


def aim_dir(subject, d, dist, fov, sx=505, sy=1050):
    """camera at subject + d*dist looking back at it, framed so the subject lands at screen (sx, sy)."""
    d = np.array(d, float)
    d /= np.linalg.norm(d)
    s = np.array(subject, float)
    pos = s + d * dist
    ppu = 1920 / (2 * dist * math.tan(math.radians(fov) / 2))
    f = -d
    r = np.cross(f, [0.0, 1.0, 0.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    tgt = s + u * ((sy - 960) / ppu) + r * ((540 - sx) / ppu)
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in tgt), 'fov': fov}


def aim(subject, yaw, pitch, dist, fov, sx=505, sy=1050):
    """yaw: compass direction from the subject to the camera (0 = camera on the +Z side), pitch: elevation."""
    y, p = math.radians(yaw), math.radians(pitch)
    return aim_dir(subject, (math.sin(y) * math.cos(p), math.sin(p), math.cos(y) * math.cos(p)), dist, fov, sx, sy)


def with_prop(style, pose, spec):
    """avatar + a held props_fog prop added by hand (avatar's auto-ground breaks on props_fog items)."""
    from engine import mat_trs
    items = A.avatar_items(style, pose)
    M = A.hand_matrix(style, pose, 'r') @ mat_trs((0, 0, 0), spec.get('rot', (0, 90, 0)))
    kw = {k: v for k, v in spec.items() if k not in ('name', 'module', 'rot')}
    return items + props_fog.prop(spec['name'], m=M, **kw)


def pt_px(cam, xyz, size=0):
    p = project(cam, xyz)
    return round(p[0]), round(p[1]), size


def flap(g, words):
    """mouth 0..1 flapping inside the given (start, end) word spans."""
    for s, e in words:
        if s <= g < e:
            u = (g - s) / max(e - s, 1e-3)
            return 0.25 + 0.75 * abs(math.sin(math.pi * 2.0 * u + 0.3))
    return 0.0


def night(center, radius=30, red=0.0, **kw):
    """the act's night look; red 0..1 tints the key + ambient toward the alarm red."""
    lk = look('night', center=center, radius=radius, **kw)
    if red > 0:
        L = dict(lk['light'])
        L['color'] = lerp(L['color'], (255, 70, 60), red)
        L['ambient_color'] = lerp(L['ambient_color'], (190, 70, 80), 0.75 * red)
        L['key'] = L['key'] * (1 + 0.6 * red)
        lk = dict(lk, light=L)
    return lk


def drop_near(items, cam_pos, r):
    """remove avatar parts within r of the camera (POV shots: the viewer's own head)."""
    cp = np.array(cam_pos, float)
    out = []
    for it in items:
        m = it.get('m')
        if m is not None and np.linalg.norm(np.asarray(m)[:3, 3] - cp) < r:
            continue
        out.append(it)
    return out


# ------------------------------------------------------------------ the bridge angle (continuity with act C)
A_RATE = 1.6          # deg/s: act C's leaf_angle (shots_c: LEAF_RATE 1.6, LURCH 2.0, TAU 0.6), ~15 deg at the cut
A_LURCH, A_TAU = 2.0, 0.6
A_SLAM = 33.0         # lip angle when Eli catches it (lip at y ~9, z ~17.4: a big cartoon leap reaches it)


def bridge_angle(g):
    c, s13, slam, b4 = CUE['chains'], CUT['S13'][0], CUE['slam'], CUE['s13_b4']
    if g < c:
        return 0.0
    if g < s13:
        u = g - c
        return A_RATE * u + A_LURCH * (1 - math.exp(-u / A_TAU))
    u0 = s13 - c
    a0 = A_RATE * u0 + A_LURCH * (1 - math.exp(-u0 / A_TAU))
    if g < slam:
        T = slam - s13
        acc = (A_SLAM - a0 - A_RATE * T) / (T * T)
        d = g - s13
        return a0 + A_RATE * d + acc * d * d
    if g < b4:
        u = (g - slam) / (b4 - slam)
        return A_SLAM + (90.0 - A_SLAM) * (u * u * (1.6 - 0.6 * u))
    return 90.0


def leaf_lock_bounce(g):
    """tiny settle wobble (deg) after the leaf locks."""
    d = g - CUE['s13_b4']
    if d < 0 or d > 0.5:
        return 0.0
    return -1.2 * math.exp(-8 * d) * math.cos(30 * d)


# ------------------------------------------------------------------ set builders
def causeway_set(cam, g, z0=18, z1=60, fog=FOG13, spot=1.0, wall=True, angle=None):
    a = bridge_angle(g) if angle is None else angle
    it = (B.bridge_items(a, g, spot=spot, cam=cam) + B.tower_items(g, cam=cam)
          + HB.causeway_items(max(z0, 20), z1, t=g, cam=cam) + HB.water_items(cam, g))
    if wall:
        it += HB.fog_wall_items(fog, g)
    return it


def plaza_set(cam, g, angle=90.0, fire=0.0, spot=1.0, alarm=0.0, glow=0.0, causeway=False):
    it = (B.bridge_items(angle, g, fire=fire, spot=spot, alarm=alarm, cam=cam)
          + B.tower_items(g, alarm=alarm, cam=cam) + B.plaza_items(g, cam=cam))
    if glow > 0:
        it += B.fire_glow_items(g, glow, z=FOG13)
    if causeway:
        it += HB.fog_wall_items(FOG13, g)
    return it


def alarm_k(g):
    return 0.0 if g < CUE['klaxon'] else smooth((g - CUE['klaxon']) / 0.12)


def red_pulse(g):
    """0..1 red flash on faces from the rotating beacons (after the klaxon)."""
    return alarm_k(g) * B.alarm_pulse(g)


# ================================================================== S13  THE SACRIFICE & THE JUMP
MARCUS_FEET = (0.7, 0.0, 28.6)              # supine, feet into the fog front, head toward the bridge
ELI_KNEEL = (-3.0, 0.0, 24.7)               # kneeling at Marcus's left side, facing +X
ELI_THROWN = (-3.3, 0.0, 24.0)               # where the shove lands him (sitting)
HAND_START = (1.3, 0.9, 34.6)                 # the pale arm comes out of the fog
MARCUS_BEND = 40.0                           # propped up on his elbows (face reads upright)
CAM_S13_A = aim((-1.2, 3.0, 24.8), 8, 18, 13.0, 46, sx=500, sy=1300)    # from the fog side: both faces + leaf
CAM_S13_JUMP = aim((0.0, 4.2, 20.8), -86, 4, 18.0, 50, sx=505, sy=1020)  # lip_side, closer (Eli enters right)
ELI_SAFE = (0.6, 0.0, -9.6)                  # Eli's feet (lying yaw 180: head toward the leaf)
SAFE_CAM_WIDE = dict(yaw=180, pitch=10, dist=22.0, fov=55, sx=505, sy=1450)
SAFE_CAM = dict(yaw=180, pitch=14, dist=11.0, fov=50, sx=505, sy=1350)      # aimed at Eli's head (b4)
B_CAM = dict(yaw=-12, pitch=12, dist=6.6, fov=42, sx=505, sy=1080)                           # close on Marcus along his gaze
C_ROLL = 0.0
C_CAM = dict(yaw=96, pitch=36, dist=11.5, fov=46, sx=620, sy=1150)                           # over Eli's shoulder at Marcus
S13_SPLIT = CUE['shove'] + 0.75              # A -> B cut inside b1
JUMP_T0 = CUE['slam'] - 0.50                 # take-off


def marcus_pose(g):
    """supine, propped on one elbow toward Eli, the pale hand on his ankle; slides into the fog on 'drag'."""
    ts = g - CUE['shove']
    k = snap(ts, dur=3 * F, over=0.18)
    dg = g - CUE['drag']
    slide = 0.0
    if dg > 0:
        slide = 11.0 * ease_in(dg / 0.45) if dg < 0.45 else 11.0 + 20 * (dg - 0.45)
    tug = 0.25 * smooth((g - CUE['s13_b2']) / 1.2)            # small tugs before the drag
    feet = add(MARCUS_FEET, (0, 0, slide + tug))
    p = A.lie_back({'pos': feet, 'yaw': 0, 'face': 'strain', 'fill': 0.8})
    p['bend'] = MARCUS_BEND + 6 * k
    p['head_pitch'] = -4
    p['head_yaw'] = -30
    # arms: bent wind-up -> shove out toward Eli's chest
    eli_chest = add(ELI_KNEEL, (0.2, 2.6, 0.0))
    loc = H._local_in('marcus', p, eli_chest)
    aim_l = A._arm_aim('l', loc)
    aim_r = A._arm_aim('r', add(loc, (0.6, 0, 0)))
    p['arm_l'] = lerp((92, 38), aim_l, k)          # act C: left arm raised to Eli's grip
    p['arm_r'] = lerp((40, -50), aim_r, k)
    back = smooth((ts - 0.45) / 0.25)                 # after the shove: arms drop back to brace on the deck
    if back > 0:
        p['arm_l'] = lerp(p['arm_l'], (12, 34), back)
        p['arm_r'] = lerp(p['arm_r'], (12, 30), back)
    if g >= CUE['s13_b2']:
        p['face'] = 'yell' if g < CUE['drag'] else 'scream'
        p['mouth'] = max(0.3, flap(g, [(CUE['w_jump'], 66.533), (67.163, 67.971)]))
        p['head_yaw'] = 35                        # yelling (face toward the camera side)
        p['arm_r'] = (12, 30)
        p['arm_l'] = lerp((12, 34), (150, 30), snap(g - CUE['s13_b2'], dur=4 * F, over=0.1))   # far arm: "Jump!"    # "Jump!": points at the bridge
        if dg > 0:
            p['arm_l'] = (150, 25)              # still reaching toward Eli as he goes
            p['arm_r'] = (160, -10)
            p['head_pitch'] = 10
    elif g < CUE['shove']:
        p['face'] = 'strain'
    else:
        p['face'] = 'determined'
    p['blink'] = blink(g, 2.7, 0.4) if p['face'] == 'determined' else 0.0
    return p


def marcus_ankle(p):
    return tuple(A._pt(A.foot_matrix('marcus', p, 'r'), 0, 1.1, 0))


def eli_s13_pose(g):
    ts = g - CUE['shove']
    if ts < 0:
        p = A.crouch({'pos': ELI_KNEEL, 'yaw': 90, 'face': 'panic_furrow', 'fill': 0.8}, 1.0)
        p['bend'] = 12
        p['head_yaw'] = -30
        p['head_pitch'] = 12
        mp = marcus_pose(g)
        wrist = A.hand_matrix('marcus', mp, 'l')[:3, 3]
        loc = H._local_in('eli', p, wrist)
        p['arm_r'] = A._arm_aim('r', loc)
        p['arm_l'] = A._arm_aim('l', add(loc, (0.4, 0, 0)))
        return p
    k = ease_out(ts / 0.32)
    pos = lerp(ELI_KNEEL, ELI_THROWN, k)
    if ts < 0.32:
        p = A.crouch({'pos': pos, 'yaw': 90, 'face': 'shocked', 'fill': 0.8}, 1.0 - k)
        p['pitch'] = -40 * math.sin(math.pi * k)
        p['arm_l'] = (110, 40)
        p['arm_r'] = (110, 40)
        p['ground'] = True
        return p
    p = A.sit_ground({'pos': pos, 'yaw': 90, 'face': 'shocked' if g < CUE['s13_b2'] else 'panic', 'fill': 0.8})
    p['arm_l'] = (-30, 20)
    p['arm_r'] = (60, 10)
    p['head_pitch'] = -4
    return p


def hand_k(g):
    """the pale hand stays clamped on the ankle (it latched in S12)."""
    return 1.0


def _s13_actors(g, t_items):
    mp = marcus_pose(g)
    ep = eli_s13_pose(g)
    items = A.avatar_items('marcus', mp) + A.avatar_items('eli', ep)
    items += H.pale_hand_items(HAND_START, marcus_ankle(mp), hand_k(g), t=t_items)
    return items, mp, ep


def _s13_a(g):
    cam = CAM_S13_A
    ts = g - CUE['shove']
    cam = shake(cam, ts, amp=0.12, dur=0.25)
    cam = zoom(cam, 0.06 * smooth((g - CUT['S13'][0]) / 0.8))
    items, mp, ep = _s13_actors(g, g)
    items += causeway_set(cam, g, z0=20, z1=40, wall=False) + HB.haze_items(cam, g, 0.5)
    fr = {'cam': cam, 'items': items, **night(MARCUS_FEET, 26)}
    fr['_dbg'] = {'marcus': face_px(cam, 'marcus', mp), 'eli': face_px(cam, 'eli', ep),
                  'lip': pt_px(cam, B.bridge_lip(bridge_angle(g)))}
    return fr


def head_normal(style, p):
    _st, _p = A._resolve(style, p)
    HM = A._root(_p) @ A._upper(_p) @ A._head_local(_p)
    n = HM[:3, 2]
    return n / np.linalg.norm(n)


def _cam_b():
    mp = marcus_pose(S13_SPLIT + 0.4)
    return aim(A.head_center('marcus', mp), **B_CAM)


def _cam_c():
    mp = marcus_pose(CUE['s13_b2'] + 0.3)
    c = aim(A.head_center('marcus', mp), **C_CAM)
    c['roll'] = C_ROLL                     # dutch tilt that squares up his propped, turned head
    return c


def _s13_b(g):
    t = g - S13_SPLIT
    CAM_S13_B = _cam_b()
    cam = cam_lerp(CAM_S13_B, zoom(CAM_S13_B, 0.08), smooth(t / 1.0))
    mp = marcus_pose(g)
    items = A.avatar_items('marcus', mp) + H.pale_hand_items(HAND_START, marcus_ankle(mp), 1.0, t=g)
    items += causeway_set(cam, g, z0=20, z1=60, wall=False) + HB.haze_items(cam, g, 0.4)
    fr = {'cam': cam, 'items': items, **night(MARCUS_FEET, 24)}
    fr['_dbg'] = {'marcus': face_px(cam, 'marcus', mp)}
    return fr


def _s13_c(g):
    t = g - CUE['s13_b2']
    CAM_S13_C = _cam_c()
    cam = cam_lerp(CAM_S13_C, zoom(CAM_S13_C, 0.10), snap(t, dur=4 * F, over=0.1))   # punch on "Jump!"
    cam = shake(cam, g - CUE['drag'], amp=0.10, dur=0.3)
    items, mp, ep = _s13_actors(g, g)
    items = A.avatar_items('marcus', mp) + H.pale_hand_items(HAND_START, marcus_ankle(mp), 1.0, t=g)
    items += causeway_set(cam, g, z0=20, z1=60) + HB.haze_items(cam, g, 0.4)
    fr = {'cam': cam, 'items': items, **night(MARCUS_FEET, 24)}
    fr['_dbg'] = {'marcus': face_px(cam, 'marcus', mp)}
    return fr


# ---- the jump (side profile)
JUMP_FOG = 36.0                              # wall pushed back so the swinging camera never enters it
RUN_Z0 = 24.4
RUN_V = 4.4


def _hang_offset(p):
    """feet pos -> mid point between the fists (for hanging on the lip)."""
    hr = A.hand_matrix('eli', p, 'r')[:3, 3]
    hl = A.hand_matrix('eli', p, 'l')[:3, 3]
    m = (hr + hl) / 2
    return tuple(m - np.array(p['pos'], float))


def eli_jump_pose(g):
    t0 = CUE['s13_b3']
    base = {'yaw': 180, 'face': 'determined', 'fill': 0.9}
    if g < JUMP_T0:
        z = max(RUN_Z0 - RUN_V * (g - t0), 20.3)
        p = H.run_pose(dict(base, pos=(0.0, 0.0, z)), g - t0, speed=1.0)
        return p
    z_take = max(RUN_Z0 - RUN_V * (JUMP_T0 - t0), 20.3)
    if g < CUE['slam']:
        u = (g - JUMP_T0) / (CUE['slam'] - JUMP_T0)
        hang = dict(base, pos=(0, 0, 0), arm_l=(178, 6), arm_r=(178, 6), leg_l=(-20, 0), leg_r=(30, 0),
                    face='strain')
        off = _hang_offset(hang)
        lip = B.bridge_lip(bridge_angle(CUE['slam']))
        end = (lip[0] - off[0], lip[1] - off[1] + 0.25, lip[2] - off[2] + 0.45)
        start = (0.0, 0.0, z_take)
        pos = lerp(start, end, u)
        pos = (pos[0], pos[1] + 2.2 * math.sin(math.pi * u), pos[2])
        k = smooth(u * 1.6)
        p = dict(base, pos=pos, arm_l=lerp((-40, 6), (178, 6), k), arm_r=lerp((-40, 6), (178, 6), k),
                 leg_l=lerp((40, 0), (-20, 0), k), leg_r=lerp((-30, 0), (30, 0), k), bend=lerp(20, 0, k),
                 face='determined' if u < 0.6 else 'strain', head_pitch=-20)
        return p
    # hanging on the lip, riding it up; swings over as it locks
    a = bridge_angle(g)
    u = clamp((g - CUE['slam']) / (CUE['s13_b4'] - CUE['slam']))
    p = dict(base, pos=(0, 0, 0), arm_l=(178, 6), arm_r=(178, 6), leg_l=(-10 + 30 * u, 0), leg_r=(25, 0),
             face='strain', head_pitch=-25)
    p['pitch'] = -12 * snap(g - CUE['slam'], dur=3 * F, over=0.5) + 55 * ease_in(u)   # jolt, then swing over
    off = _hang_offset(p)
    lip = B.bridge_lip(a)
    n = B.bridge_deck_m(a)[:3, 1]                  # deck normal (fists sit on the deck side of the lip)
    p['pos'] = (lip[0] - off[0] + 0.25 * n[0], lip[1] - off[1] + 0.25 * n[1], lip[2] - off[2] + 0.25 * n[2])
    return p


def _s13_jump(g):
    ep = eli_jump_pose(g)
    hc = A.head_center('eli', ep)
    # follow Eli up as the leaf carries him (pan left/up, pull back a little)
    follow = smooth((g - JUMP_T0 + 0.15) / 0.5)
    cam2 = aim((0.0, hc[1], hc[2]), -58, 8, 20.0, 54, sx=505, sy=1080)
    cam = cam_lerp(CAM_S13_JUMP, cam2, follow)
    cam = shake(cam, g - CUE['slam'], amp=0.35, dur=0.35, freq=18)
    items = A.avatar_items('eli', ep)
    items += causeway_set(cam, g, z0=20, z1=56, fog=JUMP_FOG) + HB.haze_items(cam, g, 0.5)
    fr = {'cam': cam, 'items': items, **night((0, 0, 20), 30)}
    fr['_dbg'] = {'eli': face_px(cam, 'eli', ep), 'lip': pt_px(cam, B.bridge_lip(bridge_angle(g)))}
    return fr


def eli_safe_pose(g):
    t = g - CUE['s13_b4']
    p = A.lie_back({'pos': ELI_SAFE, 'yaw': 180, 'face': 'relieved', 'fill': 0.9})
    p['bend'] = 22 + 3 * math.sin(2 * math.pi * 1.4 * t)      # heaving breaths
    p['head_pitch'] = 26
    p['arm_l'] = (-10, 30)
    p['arm_r'] = (-10, 30)
    return p


def _s13_safe(g):
    t = g - CUE['s13_b4']
    ep = eli_safe_pose(g)
    hc0 = A.head_center('eli', eli_safe_pose(CUE['s13_b4']))
    cam = cam_lerp(aim(hc0, **SAFE_CAM_WIDE), aim(hc0, **SAFE_CAM), smooth((t - 0.1) / 0.9))   # fire, then push in
    cam = shake(cam, t, amp=0.18, dur=0.35)
    fire = smooth(t / 0.15)
    items = A.avatar_items('eli', ep)
    items += plaza_set(cam, g, angle=90 + leaf_lock_bounce(g), fire=fire, spot=1.0, glow=fire)
    fr = {'cam': cam, 'items': items, **night(ELI_SAFE, 26)}
    fr['_dbg'] = {'eli': face_px(cam, 'eli', ep)}
    return fr


def s13(t, g):
    if g < S13_SPLIT:
        return _s13_a(g)
    if g < CUE['s13_b2']:
        return _s13_b(g)
    if g < CUE['s13_b3']:
        return _s13_c(g)
    if g < CUE['s13_b4']:
        return _s13_jump(g)
    return _s13_safe(g)


# ================================================================== S14  THE HUG & THE ALARM
ELI_PLAZA = (0.6, 0.0, -7.2)                 # Eli's feet in S14/S15, facing the town (yaw 180)
TOBY_RUN_FROM = (-3.6, 0.0, -11.6)
ELI_HEAD = (0.6, 4.6, -7.2)
ELI_PAT_ARM = (52, -22)                      # hand resting on the boy's head
CAM_S14_HIGH = aim(ELI_HEAD, 165, 32, 12.5, 42, sx=530, sy=1000)
CAM_S14_CLOSE = aim((0.6, 3.9, -7.6), 162, 18, 9.5, 40, sx=505, sy=1260)
CAM_S14_ALARM = aim(ELI_HEAD, 128, -4, 6.2, 50, sx=505, sy=1220)
VANCE_HEAD = (6.3, 18.4, -4.6)
CAM_S14_RAIL = aim(VANCE_HEAD, -100, -35, 13.0, 40, sx=505, sy=1050)
RAIL2_CAM = dict(yaw=-100, pitch=-50, dist=10.0, fov=46, sx=505, sy=1180)   # head + the rifle aimed down at us
RISE_T = CUT['S14'][0] + 0.45                 # Eli gets up from sitting
TOBY_RUN_T = CUE['hug'] - 1.1
TOBY_SPEED = 0.85                            # run_pose speed for the small boy
VANCE_AIM_T = CUE['rifle_click'] - 0.45     # rifle swings up to aim
S14_RAIL_SPLIT = CUE['rifle_click']


def eli_plaza_pose(g, face=None):
    """Eli in S14-S15: sits up -> stands bent catching his breath -> hugged (arms around the boy)."""
    t = g - CUT['S14'][0]
    base = {'pos': ELI_PLAZA, 'yaw': 180, 'fill': 0.9}
    if g < RISE_T:
        p = A.sit_ground(dict(base, face='relieved'))
        p['bend'] = 12 + 4 * math.sin(2 * math.pi * 1.3 * t)
        p['head_pitch'] = -18
        p['arm_l'] = (-24, 14)
        p['arm_r'] = (-24, 14)
        return p
    k = smooth((g - RISE_T) / 0.32)
    if k < 1:
        p = dict(base, face='relieved', leg_l=(90 * (1 - k), 6), leg_r=(90 * (1 - k), 6),
                 arm_l=(lerp(-18, 30, k), 14), arm_r=(lerp(-18, 30, k), 14), bend=lerp(18, 30, k), ground=True)
        return p
    hk = snap(g - CUE['hug'], dur=4 * F, over=0.2)
    breath = math.sin(2 * math.pi * 1.2 * t)
    p = dict(base, face='relieved' if g < CUE['hug'] else 'relieved_smile')
    p['bend'] = lerp(28 + 3 * breath, -6, hk)
    p['arm_l'] = lerp((34, -10), (40, -20), hk)
    p['arm_r'] = lerp((34, -10), (36, -16), hk)
    p['head_pitch'] = lerp(-22, 12, hk)
    p['blink'] = blink(g, 2.9, 0.7)
    if g >= CUE['s14_b2']:
        # hand on Toby's head (warm)
        p['arm_r'] = lerp((36, -16), ELI_PAT_ARM, smooth((g - CUE['s14_b2']) / 0.15))
        p['head_pitch'] = 6
        p['blink'] = 0.0
        p['face'] = 'relieved_smile'
    if g >= CUE['klaxon']:
        kk = snap(g - CUE['klaxon'] - 0.08, dur=4 * F, over=0.15)
        p['face'] = 'gasp' if g < CUE['klaxon'] + 0.9 else 'dread'
        p['head_pitch'] = lerp(16, -24, kk)
        p['head_yaw'] = lerp(0, -45, kk)          # toward the tower (screen ... +X side)
        p['look'] = (-0.4 * kk, 0.6 * kk)
        p['blink'] = 0.0
    if face:
        p['face'] = face
    return p


def toby_hug_pose(g, eli=None, lean=0.0, face='soft_smile', **kw):
    ep = eli if eli is not None else {'pos': ELI_PLAZA, 'yaw': 180}
    sp = dict({'face': face, 'fill': 0.9, 'prop_r': FLASH, 'head_pitch': 10}, **kw)
    return H.hug_waist(sp, ep, lean=lean)


def toby_items(p):
    if p.get('prop_r') is None:
        return with_prop('toby', p, FLASH)
    return A.avatar_items('toby', p)


def toby_s14_pose(g, ep):
    if g < CUE['hug']:
        u = clamp((g - TOBY_RUN_T) / (CUE['hug'] - TOBY_RUN_T))
        hug = toby_hug_pose(g, ep)
        pos = lerp(TOBY_RUN_FROM, hug['pos'], u)
        yaw = math.degrees(math.atan2(hug['pos'][0] - TOBY_RUN_FROM[0], hug['pos'][2] - TOBY_RUN_FROM[2]))
        p = H.run_pose({'pos': pos, 'yaw': yaw, 'face': 'soft_smile', 'fill': 0.9},
                       g - TOBY_RUN_T, speed=TOBY_SPEED)
        return p
    hk = snap(g - CUE['hug'], dur=3 * F, over=0.2)
    p = toby_hug_pose(g, {'pos': ELI_PLAZA, 'yaw': 180})
    p['head_pitch'] = lerp(-10, 14, hk)      # face pressed into Eli's jacket
    return p


MOM_CROUCH = 1.0 
MOM_SHIFT = (1.45, 0.0, 0.25)
MOM_BEND = 38.0
MOM_GRIP_Y = 2.2                          # fists on the boy's belly (arms stay under his face)
                          # Mom crouched behind the boy: faces side by side


def family_behind(g):
    """the REAL Toby held by Mom behind the barrier (S14 onward, background of wide plaza shots)."""
    tp = dict(H.STRAIN_POSE, pos=BR['toby_wait'], yaw=0, face='cry_open', fill=0.7, prop_r=FLASH_FWD)
    sway = 3 * math.sin(2 * math.pi * 1.7 * g)
    tp['bend'] = H.STRAIN_POSE['bend'] + sway
    base = A.crouch({'face': 'panic_furrow', 'fill': 0.7}, MOM_CROUCH)
    base.pop('arm_l'); base.pop('arm_r')
    mp = H.hold_back(base, tp)
    mp['pos'] = add(mp['pos'], MOM_SHIFT)
    mp['bend'] = MOM_BEND
    mp['pitch'] = 0.0
    mp['head_yaw'] = -14
    mp['head_pitch'] = -4
    mp['blink'] = blink(g, 2.6, 0.9)
    # re-aim both fists on the boy's chest after the shift
    st, pc = A._resolve('toby', tp)
    U = A._root(pc) @ A._upper(pc)
    for side, sx in (('l', -0.7), ('r', 0.7)):
        chest = A._pt(U, sx, MOM_GRIP_Y, 0.45)
        mp['arm_' + side] = A._arm_aim(side, H._local_in('mom', mp, chest))
    return tp, mp


def _s14_high(g):
    t = g - CUT['S14'][0]
    cam = cam_lerp(CAM_S14_HIGH, zoom(CAM_S14_HIGH, 0.1), smooth(t / 3.0))
    ep = eli_plaza_pose(g)
    items = A.avatar_items('eli', ep)
    dbg = {'eli': face_px(cam, 'eli', ep)}
    if g >= TOBY_RUN_T:
        tp = toby_s14_pose(g, ep)
        items += toby_items(tp)
        dbg['toby'] = face_px(cam, 'toby', tp)
    items += plaza_set(cam, g, fire=0.35, spot=1.0, glow=0.6)
    fr = {'cam': cam, 'items': items, **night(ELI_PLAZA, 24)}
    fr['_dbg'] = dbg
    return fr


def _s14_close(g):
    t = g - CUE['s14_b2']
    cam = cam_lerp(CAM_S14_CLOSE, zoom(CAM_S14_CLOSE, 0.05), smooth(t / 0.8))
    ep = eli_plaza_pose(g)
    tp = toby_s14_pose(g, ep)
    items = A.avatar_items('eli', ep) + toby_items(tp)
    items += plaza_set(cam, g, fire=0.3, spot=1.0, glow=0.5)
    fr = {'cam': cam, 'items': items, **night(ELI_PLAZA, 20)}
    fr['_dbg'] = {'eli': face_px(cam, 'eli', ep), 'toby': face_px(cam, 'toby', tp)}
    return fr


def _s14_alarm(g):
    t = g - CUE['s14_b3']
    cam = cam_lerp(CAM_S14_ALARM, zoom(CAM_S14_ALARM, 0.05), smooth(t / 2.0))
    cam = cam_lerp(cam, zoom(cam, 0.16), snap(g - CUE['klaxon'], dur=4 * F, over=0.12))
    ep = eli_plaza_pose(g)
    tp = toby_s14_pose(g, ep)
    al = alarm_k(g)
    items = A.avatar_items('eli', ep) + A.avatar_items('toby', tp)
    items += plaza_set(cam, g, fire=0.2, spot=1.0, alarm=al, glow=0.4)
    fr = {'cam': cam, 'items': items, **night(ELI_PLAZA, 22, red=0.8 * red_pulse(g))}
    fr['_dbg'] = {'eli': face_px(cam, 'eli', ep), 'toby': face_px(cam, 'toby', tp)}
    return fr


def vance_pose(g):
    u = smooth((g - VANCE_AIM_T) / 0.3)
    down = lerp(72, 52, u)
    p = H.aim_rifle({'pos': BR['tower_rail'], 'yaw': -90, 'fill': 0.8}, down=down)
    p['bend'] = 20
    p['blink'] = blink(g, 3.3, 1.0) if g < VANCE_AIM_T else 0.0
    if g < VANCE_AIM_T:
        p['arm_r'] = (20, -4)              # rifle low, staring down at the plaza
        p['head_pitch'] = 40
    return p


def _s14_rail(g):
    t = g - CUE['s14_b4']
    cam = cam_lerp(CAM_S14_RAIL, zoom(CAM_S14_RAIL, 0.12), smooth(t / 2.8))
    vp = vance_pose(g)
    items = A.avatar_items('vance_keeper', vp)
    items += plaza_set(cam, g, spot=1.0, alarm=1.0)
    fr = {'cam': cam, 'items': items, **night(BR['tower_rail'], 22, red=0.5 * red_pulse(g))}
    fr['_dbg'] = {'vance': face_px(cam, 'vance_keeper', vp)}
    return fr


def rifle_muzzle(p):
    from engine import mat_trs
    M = A.hand_matrix('vance_keeper', p, 'r') @ mat_trs((0, 0, 0), H.RIFLE_ROT)
    return tuple(A._pt(M, 0, 2.6, 0))


def _cam_rail2():
    """Eli's view up the barrel: camera on the rifle's line (offset a little so the gun is not across his face)."""
    vp = vance_pose(CUE['rifle_click'])
    mid = lerp(A.head_center('vance_keeper', vp), rifle_muzzle(vp), 0.5)
    return aim(mid, **RAIL2_CAM)


def _s14_rail2(g):
    t = g - S14_RAIL_SPLIT
    CAM_S14_RAIL2 = _cam_rail2()

    cam = cam_lerp(CAM_S14_RAIL2, zoom(CAM_S14_RAIL2, 0.2), snap(t, dur=4 * F, over=0.1))
    cam = shake(cam, t, amp=0.06, dur=0.2)
    vp = vance_pose(g)
    items = A.avatar_items('vance_keeper', vp)
    items += plaza_set(cam, g, spot=1.0, alarm=1.0)
    fr = {'cam': cam, 'items': items, **night(BR['tower_rail'], 22, red=0.6 * red_pulse(g))}
    fr['_dbg'] = {'vance': face_px(cam, 'vance_keeper', vp), 'muzzle': pt_px(cam, rifle_muzzle(vp))}
    return fr


def s14(t, g):
    if g < CUE['s14_b2']:
        return _s14_high(g)
    if g < CUE['s14_b3']:
        return _s14_close(g)
    if g < CUE['s14_b4']:
        return _s14_alarm(g)
    if g < S14_RAIL_SPLIT:
        return _s14_rail(g)
    return _s14_rail2(g)


# ================================================================== S15  THE TWIST
S15_SHOCK_END = CUT['S15'][0] + 0.66
CAM_S15_ELI = aim(ELI_HEAD, 182, 3, 10.0, 40, sx=505, sy=1150)
FAMILY_MID = (-1.6, 3.4, -23.6)
CAM_S15_BARRIER = aim(FAMILY_MID, 8, 6, 14.0, 38, sx=505, sy=1150)
CAM_S15_TOBY = aim((-1.6, 3.1, -22.5), 30, 4, 10.5, 36, sx=380, sy=1290)
ROLL_START = CUE['s15_b3'] + 0.3
ROLL_PRE = 82.0                               # deg reached at 'silence' (the slow part)
POV_DIST = 5.6                               # camera distance along the face normal (b3)
POV_DIST_B4 = 5.0                            # closer for the grin / the freeze


def fake_toby_pose(g):
    """the fake Toby hugging Eli, leaning back to look up at him; head rolls slowly then CLICKS to 90."""
    if g < ROLL_START:
        roll = 0.0
    elif g < CUE['silence']:
        roll = ROLL_PRE * smooth((g - ROLL_START) / (CUE['silence'] - ROLL_START)) ** 1.1
    elif g < CUE['click']:
        roll = ROLL_PRE
    else:
        roll = ROLL_PRE + (90 - ROLL_PRE) * snap(g - CUE['click'], dur=2 * F, over=0.25, settle=0.18)
    face = 'blank_stare'
    if g >= CUE['w_smile']:
        face = 'uncanny_grin'
    p = toby_hug_pose(g, {'pos': ELI_PLAZA, 'yaw': 180}, lean=1.0, face=face, head_pitch=-45, head_roll=roll,
                      fill=0.55, blink_white=True)
    if g >= CUE['silence2']:
        # "You looked back": the grin does not move; the head ticks stiffly on each word (dead puppet talk)
        p['head_pitch'] = -45 + 4 * flap(g, [(94.155, 94.259), (94.259, 94.516), (CUE['w_back'], 94.928)])
    return p


def _pov_cam(p, dist, fov=40):
    hc = np.array(A.head_center('toby', p))
    _st, _p = A._resolve('toby', p)
    HM = A._root(_p) @ A._upper(_p) @ A._head_local(_p)
    n = HM[:3, 2] / np.linalg.norm(HM[:3, 2])
    return {'pos': tuple(hc + n * dist), 'target': tuple(hc), 'fov': fov, 'roll': 0}


def _pov_base(dist, rolls, fov, sx, sy):
    """camera along the boy's face normal, fixed (so the roll reads as motion in frame), centred on the mean
    head position over `rolls`."""
    ps = [toby_hug_pose(0, {'pos': ELI_PLAZA, 'yaw': 180}, lean=1.0, face='blank_stare', head_pitch=-45,
                        head_roll=r) for r in rolls]
    hc = np.mean([A.head_center('toby', p) for p in ps], axis=0)
    return aim_dir(hc, head_normal('toby', ps[-1]), dist, fov, sx, sy)


CAM_S15_POV = _pov_base(POV_DIST, (0, 85), 40, 470, 1150)
CAM_S15_POV2 = _pov_base(POV_DIST_B4, (90,), 40, 450, 1215)


def _s15_eli(g):
    t = g - CUT['S15'][0]
    k = snap(t - 2 * F, dur=3 * F, over=0.2)
    cam = cam_lerp(CAM_S15_ELI, zoom(CAM_S15_ELI, 0.12), k)
    ep = eli_plaza_pose(g, face='shocked')
    ep['head_pitch'] = lerp(-24, 2, k)          # snaps from Vance up on the rail to the barrier
    ep['head_yaw'] = lerp(-45, 0, k)
    ep['look'] = (0.2, -0.1)
    tp = toby_hug_pose(g, {'pos': ELI_PLAZA, 'yaw': 180})
    items = A.avatar_items('eli', ep) + A.avatar_items('toby', tp)
    items += plaza_set(cam, g, fire=0.2, spot=1.0, alarm=1.0, glow=0.4)
    fr = {'cam': cam, 'items': items, **night(ELI_PLAZA, 20, red=0.8 * red_pulse(g))}
    fr['_dbg'] = {'eli': face_px(cam, 'eli', ep)}
    return fr


def _s15_barrier(g):
    t = g - S15_SHOCK_END
    cam = cam_lerp(CAM_S15_BARRIER, zoom(CAM_S15_BARRIER, 0.08), smooth(t / 2.8))
    tp, mp = family_behind(g)
    items = A.avatar_items('toby', tp) + A.avatar_items('mom', mp)
    items += plaza_set(cam, g, spot=1.0, alarm=1.0)
    fr = {'cam': cam, 'items': items, **night(BR['toby_wait'], 18, red=0.5 * red_pulse(g))}
    fr['_dbg'] = {'toby': face_px(cam, 'toby', tp), 'mom': face_px(cam, 'mom', mp)}
    return fr


def _s15_toby(g):
    t = g - CUE['s15_b2']
    cam = cam_lerp(CAM_S15_TOBY, zoom(CAM_S15_TOBY, 0.18), snap(g - CUE['realization'], dur=4 * F, over=0.1))
    cam = cam_lerp(cam, zoom(cam, 0.05), smooth(t / 2.0))
    tp, mp = family_behind(g)
    items = A.avatar_items('toby', tp) + A.avatar_items('mom', mp)
    items += plaza_set(cam, g, spot=1.0, alarm=1.0)
    fr = {'cam': cam, 'items': items, **night(BR['toby_wait'], 18, red=0.4 * red_pulse(g))}
    lens = A.hand_matrix('toby', tp, 'r')[:3, 3]
    fr['_dbg'] = {'toby': face_px(cam, 'toby', tp), 'mom': face_px(cam, 'mom', mp),
                  'flashlight': pt_px(cam, lens, 0)}
    return fr


def _pov_frame(g, cam, red):
    tp = fake_toby_pose(g)
    items = A.avatar_items('toby', tp)
    ep = {'pos': ELI_PLAZA, 'yaw': 180, 'arm_l': (40, -20), 'arm_r': (36, -16), 'bend': -6, 'fill': 0.6}
    items += [it for it in A.avatar_items('eli', ep)
              if it.get('m') is None or np.asarray(it['m'])[1, 3] < 4.05]      # Eli's own head is the camera
    items += plaza_set(cam, g, spot=0.0, alarm=1.0)
    lk = night(A.head_center('toby', tp), 10, red=red)
    if red > 0.5:                                    # hard red key on the face, the plaza falls off dark
        L = dict(lk['light'])
        L['ambient_color'] = lerp(L['ambient_color'], (70, 24, 40), red)
        L['ambient'] = L['ambient'] * (1 - 0.25 * red)
        L['dir'] = (-0.55, -0.6, 0.55)
        lk = dict(lk, light=L, post=dict(lk['post'], vignette=0.5))
    fr = {'cam': cam, 'items': items, **lk}
    fr['_dbg'] = {'toby': face_px(cam, 'toby', tp)}
    return fr


def _s15_pov(g):
    t = g - CUE['s15_b3']
    cam = cam_lerp(CAM_S15_POV, zoom(CAM_S15_POV, 0.08), smooth(t / (CUE['silence'] - CUE['s15_b3'])))
    cam = shake(cam, g - CUE['click'], amp=0.03, dur=0.18, freq=26)
    return _pov_frame(g, cam, 0.35 * red_pulse(g))


def _s15_grin(g):
    t = g - CUE['s15_b4']
    cam = cam_lerp(CAM_S15_POV2, zoom(CAM_S15_POV2, 0.04), smooth(t / 1.5))
    cam = cam_lerp(cam, zoom(cam, 0.08), snap(g - CUE['w_smile'], dur=3 * F, over=0.15))
    cam = cam_lerp(cam, zoom(cam, 0.06), snap(g - CUE['boom'], dur=3 * F, over=0.2, settle=0.25))
    cam = shake(cam, g - CUE['boom'], amp=0.05, dur=0.3, freq=20)
    red = 0.4 * red_pulse(g)
    if g >= CUE['w_smile']:
        red = max(red, 0.9 * math.exp(-(g - CUE['w_smile']) * 2.5))      # the flash on the grin
    if g >= CUE['boom'] - 0.02:
        red = 1.0                                                          # held red for the freeze
    return _pov_frame(g, cam, red)


def s15(t, g):
    if g < S15_SHOCK_END:
        return _s15_eli(g)
    if g < CUE['s15_b2']:
        return _s15_barrier(g)
    if g < CUE['s15_b3']:
        return _s15_toby(g)
    if g < CUE['s15_b4']:
        return _s15_pov(g)
    return _s15_grin(g)


SHOTS = {'S13': s13, 'S14': s14, 'S15': s15}
