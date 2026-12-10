"""shots_c.py - ACT C "the voice": S09 (Tessa's transformation), S10 (the voice), S11 (the mistake),
S12 (the countdown, night).  Owner: ANIMATOR C.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT (sub-beat splits are fractions between two
cues, never typed times).  Cameras and placements are module-level constants so the director can nudge them.

BRIDGE ANGLE (continuity with act D):  the leaf starts rising at CUE['chains']:
    u = max(0, g - CUE['chains'])
    leaf_angle(g) = LEAF_RATE * u + LEAF_LURCH * (1 - exp(-u / LEAF_TAU))      (LEAF_RATE 1.6 deg/s, LURCH 2.0,
    TAU 0.6)  ->  ~15.0 deg at the end of S12, rising 1.6 deg/s.
FOG WALL in S12 (front z): FOG12_A (60) until s12_b3, then creeps to FOG12_B (30) at the end of S12 (smoothstep):
    fog12(g) = 60 - 30 * smooth((g - CUE['s12_b3']) / (CUT['S12'][1] - CUE['s12_b3']))
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from world import look
from engine import project
import avatar as A
import cast
import horror as HR
import set_harbor as H
import set_bridge as B

F = 1.0 / FPS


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
    """0 before t=0, reaches 1 at t=dur (ease-in-out), small overshoot that settles over `settle` s."""
    if t <= 0:
        return 0.0
    if t < dur:
        return smooth(t / dur)
    u = t - dur
    return 1.0 + over * math.exp(-u / settle * 3.0) * math.sin(2 * math.pi * u / settle * 0.9)


def punch_fov(fov, t, amt=0.22, dur=4 * F):
    """fov punch-in by amt (fraction) over dur with overshoot; holds."""
    if t <= 0:
        return fov
    return fov * (1 - amt * snap(t, dur, over=0.10, settle=0.35))


def shake(cam, t, amp=0.12, dur=0.3, freq=21.0, seed=0.0):
    if t < 0 or t > dur:
        return cam
    k = (1 - t / dur) ** 2 * amp
    dx = k * math.sin(2 * math.pi * freq * t + seed)
    dy = k * math.sin(2 * math.pi * freq * 1.3 * t + 1.7 + seed)
    c = dict(cam)
    c['pos'] = add(cam['pos'], (dx, dy, 0))
    c['target'] = add(cam['target'], (dx, dy, 0))
    return c


def blink_at(t, period=3.1, phase=0.0, dur=0.16):
    u = (t + phase) % period
    return math.sin(math.pi * u / dur) if u < dur else 0.0


def face_px(cam, style, pose):
    """(x, y, head height px) of the head block (same measure as tools/probe.face_px)."""
    hc = A.head_center(style, pose)
    k = 0.6 * float(pose.get('scale', 1.0)) * float(cast.STYLES[style].get('scale') or 1.0)
    c = project(cam, hc)
    a = project(cam, (hc[0], hc[1] + k, hc[2]))
    b = project(cam, (hc[0], hc[1] - k, hc[2]))
    return round(c[0]), round(c[1]), round(abs(a[1] - b[1]))


def hair_px(cam, style, pose):
    """(x, y, 0) of the hair top (must stay below the caption band)."""
    return pt_px(cam, A.head_top(style, pose), 0)


def pt_px(cam, p, size=0):
    q = project(cam, p)
    return round(q[0]), round(q[1]), size


def frame(cam, items, kind, center, radius=30, dbg=None, **kw):
    fr = {'cam': cam, 'items': items, **look(kind, center=center, radius=radius, **kw)}
    if dbg is not None:
        fr['_dbg'] = dbg
    return fr


def cut(sid):
    return CUT[sid][0]


def split(a, b, f):
    """a fraction f of the way between two cue times."""
    return a + (b - a) * f


# ================================================================== S09 THE TRANSFORMATION (overcast)
TESSA_POS = (-0.9, 0.0, 331.0)           # act B: she stood at z 338.6; she has walked a few units forward, beside
                                         # the (dead) lamp post at z 332 (-X side); lit lamps start at z 324 ahead
TESSA_YAW = 180.0
LAMP09 = 332.0
FOG09 = 345.0                            # act B fog front
DEAD09 = 332.0                           # act B: every lamp at z >= 332 is dead
TESSA_HEAD0 = 4.6                        # head centre height without neck

# b1 medium close, eye level, following the head up as the neck creeps
CAM_S09_A = {'dist': 8.6, 'x': 0.5, 'fov': 33.0, 'drop': 0.42}
# b2a LOW ANGLE wide: Tessa + the lamp post, the neck stretching above the lamp heads
CAM_S09_B = {'pos': (2.6, 0.7, 311.4), 'target': (-0.6, 6.0, 331.0), 'fov': 56.0}
# b2b her face up above the lamps (jaw drop), camera high on her eye line
CAM_S09_C = {'off': (1.2, 1.0, -8.0), 'aim': (0.0, 0.3, 0.0), 'fov': 50.0}
# b2c the charge (same low angle, pulled back)
CAM_S09_D = {'pos': (2.6, 0.7, 309.4), 'target': (-0.6, 6.0, 331.0), 'fov': 58.0}


def tessa_k(g):
    crack = CUE['crack']
    if g < crack - 3 * F:
        return 0.0
    if g < crack:
        return 0.15 * ease_in((g - (crack - 3 * F)) / (3 * F))
    st = CUE['sfx_stretch']
    b2 = CUE['s09_b2']
    sq = CUE['squelch']
    if g < st:
        return 0.15
    if g < b2:
        return lerp(0.15, 0.40, smooth((g - st) / (b2 - st)) * 0.6 + 0.4 * (g - st) / (b2 - st))
    if g < sq - F:
        u = (g - b2) / (sq - F - b2)
        return lerp(0.40, 0.8, 0.5 * u + 0.5 * smooth(u))
    return lerp(0.8, 1.0, smooth((g - (sq - F)) / (4 * F)))


def tessa_pose(g, charge_t=None, k=None):
    k = tessa_k(g) if k is None else k
    base = {'pos': TESSA_POS, 'yaw': TESSA_YAW}
    p = HR.tessa_transform(base, k)
    p['soak'] = 1.0
    if charge_t is not None:
        z = TESSA_POS[2] - HR.JITTER_SPEED * (charge_t - 0.06 * (1 - math.exp(-charge_t / 0.06)))
        p = HR.jitter_run(dict(p, pos=(TESSA_POS[0], 0.0, z)), charge_t, speed=1.0)
        p['head_roll'] = 18.0 + (p['head_roll'] - 30.0) * 0.5
    return p


def s09_set(cam, t, z0=300.0, z1=380.0):
    return (H.causeway_items(z0, z1, lamps_dead_from=DEAD09, t=t, cam=cam) + H.water_items(cam, t)
            + H.fog_wall_items(FOG09, t)
            + H.haze_items(cam, t, 0.8))


def s09(t, g):
    if g < CUE['s09_b2']:
        p = tessa_pose(g)
        hc = A.head_center('tessa', p)
        c = CAM_S09_A
        ty = hc[1] + c['drop'] * 1.0
        cam = {'pos': (TESSA_POS[0] + c['x'], ty - 0.1, TESSA_POS[2] - c['dist'] + 0.25 * t),
               'target': (hc[0], ty, hc[2]), 'fov': c['fov']}
        cam = shake(cam, g - CUE['crack'], amp=0.08, dur=0.25)
        items = s09_set(cam, t, 310, 360) + A.avatar_items('tessa', p) + HR.drips_items('tessa', p, t)
        return frame(cam, items, 'overcast', TESSA_POS, 20, {'tessa': face_px(cam, 'tessa', p)})
    if g < CUE['squelch'] - 2 * F:
        p = tessa_pose(g)
        tb = g - CUE['s09_b2']
        cam = dict(CAM_S09_B)
        cam['pos'] = add(cam['pos'], (0.0, -0.06 * tb, 0.25 * tb))
        items = s09_set(cam, t, 300, 360) + A.avatar_items('tessa', p) + HR.drips_items('tessa', p, t)
        lamp = H.lamp_bulb(LAMP09)
        return frame(cam, items, 'overcast', TESSA_POS, 20,
                     {'tessa': face_px(cam, 'tessa', p), 'lamp': pt_px(cam, lamp, 10)})
    if g < CUE['shriek']:
        p = tessa_pose(g)
        p['head_pitch'] = 8.0
        ts = g - CUE['squelch']
        hc = A.head_center('tessa', dict(p, jaw=0.0))
        c = CAM_S09_C
        fov = c['fov'] * (1 - 0.04 * clamp((ts) / 1.4))
        cam = {'pos': add(hc, c['off']), 'target': add(hc, c['aim']), 'fov': punch_fov(fov, ts + 2 * F, 0.12)}
        cam = shake(cam, ts, amp=0.06, dur=0.3)
        items = s09_set(cam, t, 315, 360) + A.avatar_items('tessa', p) + HR.drips_items('tessa', p, t)
        return frame(cam, items, 'overcast', TESSA_POS, 20,
                     {'tessa': face_px(cam, 'tessa', p), 'lamp': pt_px(cam, H.lamp_bulb(LAMP09), 10)})
    tc = g - CUE['shriek']
    p = tessa_pose(g, charge_t=tc, k=1.0)
    cam = shake(dict(CAM_S09_D), tc, amp=0.1, dur=0.6, freq=17)
    items = s09_set(cam, t, 296, 360) + A.avatar_items('tessa', p)
    return frame(cam, items, 'overcast', p['pos'], 20, {'tessa': face_px(cam, 'tessa', p)})


# ================================================================== S10 THE VOICE (overcast, near silence)
ELI10_Z0 = 300.0                         # Eli's feet z at the S10 cut; runs toward the town at RUN_SPEED
ELI_X = -1.3
FOG10_BEHIND = 16.0                      # fog wall front this far behind Eli
CAM_S10_A = {'side': 6.6, 'y': 4.95, 'ty': 5.32, 'fov': 36.0, 'front': -6.4, 'lead': -0.4}                   # tight side profile from the +X side
CAM_S10_B = {'off': (-4.6, 0.1, -2.3), 'aim': (0.5, 0.88, 0.3), 'fov': 50.0}   # ear / side of head
CAM_S10_C = {'dist': 9.2, 'x': 0.25, 'fov0': 34.0, 'fov1': 31.0, 'drop': -0.72}       # eyes


def eli10_z(g):
    return ELI10_Z0 - HR.RUN_SPEED * 0.85 * (g - cut('S10'))


def eli_run_pose(z, t, face, **kw):
    p = HR.run_pose({'pos': (ELI_X, 0.0, z), 'yaw': 180.0, 'face': face}, t, speed=0.85)
    p.update(kw)
    return p


def run_set(cam, t, zc, fogz, back=40.0, fwd=30.0, haze=1.0, dead=None):
    return (H.causeway_items(zc - fwd, zc + back, lamps_dead_from=dead, t=t, cam=cam) + H.water_items(cam, t)
            + H.fog_wall_items(fogz, t) + H.haze_items(cam, t, haze))


def s10(t, g):
    z = eli10_z(g)
    fogz = z + FOG10_BEHIND
    if g < CUE['s10_b2']:
        p = eli_run_pose(z, t, 'panic_furrow', sweat=2)
        hc = A.head_center('eli', p)
        c = CAM_S10_A
        cam = {'pos': (ELI_X + c['side'], c['y'], z + c['front']), 'target': (ELI_X, c['ty'], z + c['lead']), 'fov': c['fov']}
        items = run_set(cam, t, z, fogz) + A.avatar_items('eli', p)
        return frame(cam, items, 'overcast', p['pos'], 20, {'eli': face_px(cam, 'eli', p), 'hair': hair_px(cam, 'eli', p)})
    if g < CUE['s10_b3']:
        tb = g - CUE['s10_b2']
        p = eli_run_pose(z, t, 'dread', sweat=3, look=(0.9, 0.0), head_yaw=-6.0 * smooth(tb / 0.6))
        hc = A.head_center('eli', p)
        c = CAM_S10_B
        hcs = (hc[0], 4.6 + 0.35 * (hc[1] - 4.6), hc[2])          # damp the run bob: claustrophobic, steady
        cam = {'pos': add(hcs, c['off']), 'target': add(hcs, c['aim']), 'fov': c['fov'] * (1 - 0.05 * tb)}
        items = run_set(cam, t, z, fogz, back=60, fwd=6) + A.avatar_items('eli', p)
        return frame(cam, items, 'overcast', p['pos'], 20, {'eli': face_px(cam, 'eli', p), 'hair': hair_px(cam, 'eli', p)})
    tb = g - CUE['s10_b3']
    tw = g - CUE['whisper']
    wide = snap(tw, 3 * F, over=0.15)
    face = 'shocked' if tw >= 0 else 'dread'
    lk = (lerp(0.55, 0.95, wide), lerp(-0.1, 0.05, wide))
    p = eli_run_pose(z, t, face, sweat=3, look=lk, head_yaw=lerp(-4.0, -14.0, wide),
                     blink=blink_at(tb, 2.6, 1.9) if tw < 0 else 0.0)
    hc = A.head_center('eli', p)
    c = CAM_S10_C
    hcs = (hc[0], 4.6 + 0.3 * (hc[1] - 4.6), hc[2])
    T = CUT['S10'][1] - CUE['s10_b3']
    fov = lerp(c['fov0'], c['fov1'], tb / T)
    fov = punch_fov(fov, tw, 0.06)
    ty = hcs[1] - c['drop']
    cam = {'pos': (hcs[0] + c['x'], ty + 0.05, hcs[2] - c['dist']), 'target': (hcs[0], ty, hcs[2]), 'fov': fov}
    items = run_set(cam, t, z, fogz, back=60, fwd=8) + A.avatar_items('eli', p)
    return frame(cam, items, 'overcast', p['pos'], 20, {'eli': face_px(cam, 'eli', p), 'hair': hair_px(cam, 'eli', p)})


# ================================================================== S11 THE MISTAKE (overcast)
ELI11_Z0 = 262.0                         # Eli's feet z at the S11 cut
CALEB_BEHIND = 3.3                       # "ten feet behind"
CAM_S11_A = {'off': (1.6, 0.5, 9.0), 'aim': (0.2, 0.48, 0.0), 'fov': 38.0}   # behind Eli (Caleb's side)
CALEB_YAW = 180.0
# b2: Eli's POV back at Caleb, full figure in the fog; slow push
CAM_S11_B = {'dist0': 12.5, 'dist1': 10.5, 'y': 4.6, 'x': 0.4, 'aim_y': 5.22, 'fov': 40.0}
# b3: his face, micro-zoom on 'stare'
CAM_S11_C = {'dist': 11.0, 'x': 0.15, 'aim_dy': 0.66, 'fov0': 31.0, 'fov1': 30.0, 'punch': 0.22}


def eli11_z(g):
    return ELI11_Z0 - HR.RUN_SPEED * 0.85 * (g - cut('S11'))


def caleb_pos():
    zs = eli11_z(CUE['sting'])
    return (ELI_X + 0.1, 0.0, zs + CALEB_BEHIND)


def caleb_pose(g):
    tb = g - CUE['s11_b2']
    return {'pos': caleb_pos(), 'yaw': CALEB_YAW, 'face': 'uncanny_grin', 'soak': 1.0, 'wet': True,
            'barefoot': True, 'head_roll': 9.0 + 2.0 * smooth(tb / 5.0), 'head_pitch': -2.0,
            'arm_l': (2, 3), 'arm_r': (2, 3), 'blink_white': True}


def s11(t, g):
    if g < CUE['s11_b2']:
        z = eli11_z(g)
        ts = g - CUE['sting']
        k = snap(ts + 2 * F, 4 * F, over=0.1, settle=0.25)
        p = eli_run_pose(z, t, 'shocked' if ts > 2 * F else 'dread', sweat=3,
                         head_yaw=-128.0 * k, head_pitch=-6.0 * k, look=(lerp(0.0, -0.9, k), 0.0))
        hc = A.head_center('eli', p)
        hcs = (hc[0], 4.6 + 0.3 * (hc[1] - 4.6), hc[2])
        c = CAM_S11_A
        cam = {'pos': add(hcs, c['off']), 'target': add(hcs, c['aim']), 'fov': c['fov']}
        cam = shake(cam, ts, amp=0.05, dur=0.2)
        items = run_set(cam, t, z, z + 18.0, back=30, fwd=50) + A.avatar_items('eli', p)
        return frame(cam, items, 'overcast', p['pos'], 20, {'eli': face_px(cam, 'eli', p), 'hair': hair_px(cam, 'eli', p)})
    p = caleb_pose(g)
    cp = p['pos']
    fogz = cp[2] + 2.2
    hc = A.head_center('caleb', p)
    if g < CUE['s11_b3']:
        tb = g - CUE['s11_b2']
        c = CAM_S11_B
        u = smooth(tb / (CUE['s11_b3'] - CUE['s11_b2']))
        d = lerp(c['dist0'], c['dist1'], u)
        cam = {'pos': (cp[0] + c['x'], c['y'], cp[2] - d), 'target': (cp[0], c['aim_y'], cp[2]), 'fov': c['fov']}
        items = (H.causeway_items(cp[2] - d - 5, cp[2] + 40, t=t, cam=cam) + H.water_items(cam, g)
                 + H.fog_wall_items(fogz, g, dense=1.1) + H.haze_items(cam, g, 1.4)
                 + A.avatar_items('caleb', p) + HR.drips_items('caleb', p, g))
        return frame(cam, items, 'overcast', cp, 18, {'caleb': face_px(cam, 'caleb', p), 'hair': hair_px(cam, 'caleb', p),
                                                     'feet': pt_px(cam, cp, 0)})
    tb = g - CUE['s11_b3']
    ts = g - CUE['stare']
    c = CAM_S11_C
    fov = lerp(c['fov0'], c['fov1'], smooth(clamp(tb / (CUE['stare'] - CUE['s11_b3']))))
    fov = punch_fov(fov, ts, c['punch'], dur=4 * F)
    eye = (hc[0], hc[1] + c['aim_dy'], hc[2])
    cam = {'pos': (eye[0] + c['x'], eye[1] + 0.05, eye[2] - c['dist']), 'target': eye, 'fov': fov}
    items = (H.causeway_items(cp[2] - c['dist'] - 3, cp[2] + 30, t=t, cam=cam) + H.water_items(cam, g)
             + H.fog_wall_items(fogz, g, dense=1.1) + H.haze_items(cam, g, 1.0)
             + A.avatar_items('caleb', p) + HR.drips_items('caleb', p, g))
    return frame(cam, items, 'overcast', cp, 18, {'caleb': face_px(cam, 'caleb', p), 'hair': hair_px(cam, 'caleb', p)})


# ================================================================== S12 THE COUNTDOWN (night)
LEAF_RATE, LEAF_LURCH, LEAF_TAU = 1.6, 2.0, 0.6
FOG12_A, FOG12_B = 60.0, 30.0
FILL = 0.8


def leaf_angle(g):
    u = max(0.0, g - CUE['chains'])
    return LEAF_RATE * u + LEAF_LURCH * (1 - math.exp(-u / LEAF_TAU))


def fog12(g):
    b3 = CUE['s12_b3']
    return FOG12_A - (FOG12_A - FOG12_B) * smooth((g - b3) / (CUT['S12'][1] - b3))


# b1: from the leaf, the boys sprinting at the lens, spot cones over the fog behind them
CAM_S12_A = {'pos': (0.4, 4.2, 15.0), 'target': (0.0, 4.4, 40.0), 'fov': 28.0}
BOYS12_A_Z = 44.0                        # feet z at the S12 cut (they close to ~37 by b2)
# b2a gears (CAMS['gears_close']), b2b deck rise (CAMS['deck_rise'] with the boys running into it)
CAM_S12_B = dict(B.CAMS['gears_close'])
GEAR_CHEAT = 8.0                         # gears_close only: the gear train is shown turning 8x the leaf angle
CAM_S12_C = dict(B.CAMS['deck_rise'])
BOYS12_C_Z = 26.0
# b3 the slip, side view from the +X side over the water
CAM_S12_D = {'pos': (12.0, 6.0, 25.0), 'target': (0.7, 3.8, 25.7), 'fov': 56.0}
MARCUS_FEET = (0.7, 0.0, 28.6)          # supine: feet toward the fog (+Z), head toward the bridge
ELI_KNEEL = (-3.0, 0.0, 24.7)          # kneeling at Marcus's left side, facing him (+X)
ELI_KNEEL_YAW = 90.0
# b4a: side two-shot from over the water (+X): Eli skids back and kneels at Marcus's side, grabs his wrist
CAM_S12_E = {'pos': (11.0, 3.5, 27.5), 'target': (-1.2, 3.8, 24.4), 'fov': 58.0}
# b4b: insert over Marcus's body down his legs to the fog wall: the pale hand shoots out and clamps the ankle
CAM_S12_F = {'pos': (2.0, 3.5, 22.5), 'target': (1.0, 0.5, 31.0), 'fov': 38.0}


def night_set(cam, t, g, z0, z1, spot=1.0, plaza=False, tower=True, haze=0.6):
    a = leaf_angle(g)
    items = B.bridge_items(a, t, spot=spot, cam=cam)
    if tower:
        items += B.tower_items(t, cam=cam)
    if plaza:
        items += B.plaza_items(t, cam=cam)
    items += H.causeway_items(z0, z1, lamps_dead_from=72.0, t=t, cam=cam) + H.water_items(cam, t)
    items += H.fog_wall_items(fog12(g), t) + H.haze_items(cam, t, haze)
    return items


def runner(style, x, z, t, face, ph=0.0, **kw):
    p = HR.run_pose({'pos': (x, 0.0, z), 'yaw': 180.0, 'face': face, 'fill': FILL}, t + ph)
    p.update(kw)
    return p


def marcus_fall(g):
    """running -> slip at CUE['slip'] -> supine at MARCUS_FEET (spinning half-turn so the feet end toward the fog)."""
    ts = g - CUE['slip']
    if ts < 0:
        z = MARCUS_FEET[2] - 2.0 + HR.RUN_SPEED * 0.8 * (-ts)
        return runner('marcus', MARCUS_FEET[0], z, g, 'panic_furrow', 0.27)
    d = 9 * F
    u = clamp(ts / d)
    k = u * u
    bounce = 0.0
    if ts > d:
        v = ts - d
        bounce = 0.18 * math.exp(-v * 9) * abs(math.sin(v * 22))
    yaw = lerp(180.0, 360.0, smooth(clamp(ts / (7 * F))))
    p = {'pos': (MARCUS_FEET[0], 0.0, MARCUS_FEET[2] - 2.0 * (1 - ease_out(u))), 'yaw': yaw,
         'pitch': -90.0 * k, 'roll': 0.0, 'face': 'scream' if ts < 0.5 else 'panic_furrow', 'fill': FILL,
         'arm_l': lerp((40, 40), (24, 46), u), 'arm_r': lerp((40, 40), (24, 46), u),
         'leg_l': (lerp(30, 4, u), 8), 'leg_r': (lerp(60, 10, u), 8), 'lift': bounce, 'ground': True,
         'head_pitch': lerp(0, -25, u)}
    return p


def marcus_lying(g, reach=1.0):
    tb = g - CUE['s12_b4']
    p = A.lie_back({'pos': MARCUS_FEET, 'yaw': 0.0, 'face': 'panic_furrow', 'fill': FILL})
    p['arm_r'] = (12, 34)
    p['arm_l'] = (lerp(150, 92, reach), lerp(30, 38, reach))        # raised to Eli's grip
    p['head_pitch'] = lerp(-30.0, 28.0, smooth((g - split(CUE['s12_b4'], CUE['grab'], 0.62)) / 0.25))
    p['look'] = (0.0, 0.6)
    p['leg_l'] = (4 + 3 * math.sin(tb * 7.0), 10)
    p['leg_r'] = (6 + 3 * math.sin(tb * 6.0 + 1.0), 8)
    return p


def eli_kneel(g):
    """skids back from the lip side, turns to face Marcus (+X) and drops to a kneel at his left side, both hands
    on Marcus's raised left wrist."""
    tb = g - CUE['s12_b4']
    u = smooth(tb / 0.35)
    z = lerp(ELI_KNEEL[2] - 2.2, ELI_KNEEL[2], ease_out(tb / 0.4))
    yaw = lerp(180.0, ELI_KNEEL_YAW, u)
    kn = smooth((tb - 0.35) / 0.3)
    p = A.skid({'pos': (ELI_KNEEL[0], 0.0, z), 'yaw': yaw, 'face': 'yell', 'fill': FILL}, 1.0 - kn)
    if kn > 0:
        p = A.crouch(dict(p, pitch=0.0), kn)
        grab = smooth((tb - 0.6) / 0.25)
        p['arm_r'] = (lerp(36, 72, grab), lerp(-18, -12, grab))
        p['arm_l'] = (lerp(42, 72, grab), lerp(-22, -12, grab))
        p['face'] = 'strain' if grab > 0.5 else 'yell'
        p['head_pitch'] = lerp(-26, -12, grab)
        p['blink'] = 0.0
    return p


def s12(t, g):
    if g < CUE['s12_b2']:
        tb = g - cut('S12')
        z = BOYS12_A_Z - HR.RUN_SPEED * tb
        e = runner('eli', -1.3, z, g, 'panic_furrow', 0.0)
        m = runner('marcus', 1.3, z + 1.6, g, 'panic', 0.27)
        cam = shake(dict(CAM_S12_A), tb, amp=0.08, dur=0.4)
        items = night_set(cam, t, g, 20, 120, tower=False) + A.avatar_items('eli', e) + A.avatar_items('marcus', m)
        return frame(cam, items, 'night', e['pos'], 24, {'eli': face_px(cam, 'eli', e),
                                                         'marcus': face_px(cam, 'marcus', m)})
    split_b2 = split(CUE['chains'], CUE['s12_b3'], 0.42)          # on "drawbridge"
    if g < split_b2:
        cam = shake(dict(CAM_S12_B), g - CUE['chains'], amp=0.06, dur=0.4)
        a = leaf_angle(g) * GEAR_CHEAT
        items = (B.bridge_items(a, t, spot=1.0, cam=cam) + B.tower_items(t, cam=cam) + B.plaza_items(t, cam=cam))
        return frame(cam, items, 'night', (-6.0, 0.0, -4.0), 24)
    if g < CUE['s12_b3']:
        tb = g - split_b2
        z = BOYS12_C_Z - HR.RUN_SPEED * 0.3 * tb
        e = runner('eli', -1.3, z - 1.0, g, 'panic_furrow', 0.0)
        m = runner('marcus', 1.3, z, g, 'panic', 0.27)
        cam = dict(CAM_S12_C)
        items = night_set(cam, t, g, 20, 70, plaza=True) + A.avatar_items('eli', e) + A.avatar_items('marcus', m)
        return frame(cam, items, 'night', (0, 0, 22), 28, {'lip': pt_px(cam, B.bridge_lip(leaf_angle(g)), 0)})
    if g < CUE['s12_b4']:
        m = marcus_fall(g)
        ts = g - CUE['slip']
        cam = shake(dict(CAM_S12_D), ts - 9 * F, amp=0.1, dur=0.3)
        ez = MARCUS_FEET[2] - 4.0 - HR.RUN_SPEED * 0.8 * (g - CUE['slip'])
        items = night_set(cam, t, g, 20, 70) + A.avatar_items('marcus', m)
        dbg = {'marcus': face_px(cam, 'marcus', m)}
        return frame(cam, items, 'night', MARCUS_FEET, 24, dbg)
    split_b4 = split(CUE['s12_b4'], CUE['grab'], 0.5)            # ~ "something pale"
    m = marcus_lying(g)
    e = eli_kneel(g)
    if g < split_b4:
        cam = dict(CAM_S12_E)
        items = night_set(cam, t, g, 20, 50, plaza=True) + A.avatar_items('marcus', m) + A.avatar_items('eli', e)
        return frame(cam, items, 'night', (0, 0, 24), 24, {'eli': face_px(cam, 'eli', e),
                                                           'marcus': face_px(cam, 'marcus', m)})
    tb = g - split_b4
    cam = dict(CAM_S12_F)
    cam['pos'] = add(cam['pos'], (0.0, -0.05 * tb, 0.12 * tb))
    cam = shake(cam, g - CUE['grab'], amp=0.1, dur=0.35)
    items = night_set(cam, t, g, 20, 80, tower=False) + A.avatar_items('marcus', m)
    ankle = A._pt(A.foot_matrix('marcus', m, 'r'), 0, 1.1, 0)
    k = hand_k(g)
    dbg = {'ankle': pt_px(cam, ankle, 0)}
    if k > 0:
        start = (MARCUS_FEET[0] + 0.6, 0.9, fog12(CUE['grab']) + 2.5)
        items += [dict(it, emit=max(it.get('emit', 0.0), 0.45)) for it in HR.pale_hand_items(start, ankle, k, g)]
    return frame(cam, items, 'night', (0, 0, 25), 24, dbg)


def hand_k(g):
    """0 until 'pale' (~ 0.38 of the way from the b4 split to grab), fingers creep, then the arm SHOOTS and
    reaches k = 1.0 exactly on CUE['grab']."""
    sp = split(CUE['s12_b4'], CUE['grab'], 0.5)
    a = split(sp, CUE['grab'], 0.18)
    b = split(sp, CUE['grab'], 0.48)
    if g < a:
        return 0.0
    if g < b:
        return 0.06 * smooth((g - a) / (b - a))
    if g >= CUE['grab']:
        return 1.0
    u = (g - b) / (CUE['grab'] - b)
    return lerp(0.06, 1.0, u ** 1.6)


SHOTS = {'S09': s09, 'S10': s10, 'S11': s11, 'S12': s12}
