"""shots_a.py - ACT A of "The Fog Horn": S01 (the rule: horn, drawbridge, fire, the fog wall), S02 (the crisis),
S03 (Eli & Marcus), S04 (Marcus's rule).  Owner: ANIMATOR A.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT (and audio/words.json for mouth flaps).
No state, no unseeded randomness.  Every camera / placement is a module-level constant (nudge them here).

Workaround (reported): avatar has no "serious face with an open talking mouth", and the 'flat' mouth of
'flat_serious' ignores pose['mouth'].  We register one extra expression in avatar._EXPR at import
('serious_talk' = level eyes + talk mouth + stern brows); it is additive and changes nothing else.
"""
import json
import math
import os

import numpy as np

from timing import CUT, CUE, FPS
import timing
from world import look
import avatar as A
import cast
import props_fog as PF                    # registers the fog props (rope coil) before any avatar uses them
import set_harbor as H
import set_bridge as B
import horror as HR
from engine import project, mat_trs

A._EXPR.setdefault('serious_talk', ('level', 'talk', 'stern'))

F = 1.0 / FPS
HB = H.HARBOR
BR = B.BRIDGE

# ------------------------------------------------------------------ words (mouth flaps on quoted lines)
with open(os.path.join(os.path.dirname(os.path.abspath(timing.__file__)), 'audio', 'words.json')) as _f:
    _WORDS = json.load(_f)
# Marcus's quoted words in S04 (everything but the narrator's "he says")
MARCUS_WORDS = [(w['s'], w['e']) for w in _WORDS if w['shot'] == 'S04' and w['w'].lower() not in ('he', 'says')]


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


def sub(a, b):
    return tuple(float(x) - float(y) for x, y in zip(a, b))


def scl(a, k):
    return tuple(float(x) * k for x in a)


def snap(t, dur=4 * F, over=0.12, settle=0.3):
    """0 before t=0 -> 1 over `dur` with an overshoot of `over`, settling within `settle` s."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return (1 + over) * (1 - (1 - u) ** 2)
    u = t - dur
    return 1.0 + over * math.exp(-u / settle * 4.0) * math.cos(2 * math.pi * u / settle * 0.9)


def bump(t, dur):
    if t < 0 or t > dur:
        return 0.0
    return math.sin(math.pi * t / dur)


def shake(cam, t, amp=0.15, dur=0.3, freq=21.0, seed=0.0, roll=0.0):
    if t < 0 or t > dur:
        return cam
    k = (1 - t / dur) ** 2
    dx = k * amp * math.sin(2 * math.pi * freq * t + seed)
    dy = k * amp * math.sin(2 * math.pi * freq * 1.31 * t + 1.7 + seed)
    c = dict(cam)
    c['pos'] = add(cam['pos'], (dx, dy, 0))
    c['target'] = add(cam['target'], (dx, dy, 0))
    if roll:
        c['roll'] = float(cam.get('roll', 0.0)) + k * roll * math.sin(2 * math.pi * freq * 0.7 * t + seed)
    return c


def blink_at(t, period=3.1, phase=0.0):
    u = (t + phase) % period
    return math.sin(math.pi * u / 0.16) if u < 0.16 else 0.0


def breathe(t, period=3.4, phase=0.0):
    return math.sin(2 * math.pi * (t / period + phase))


def cam_of(pos, target, fov, roll=0.0):
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in target), 'fov': float(fov),
            'roll': float(roll)}


def cam_lerp(c0, c1, k):
    return cam_of(lerp(c0['pos'], c1['pos'], k), lerp(c0['target'], c1['target'], k),
                  lerp(c0['fov'], c1['fov'], k), lerp(c0.get('roll', 0.0), c1.get('roll', 0.0), k))


def aim(pos, subj, sx, sy, fov, roll=0.0):
    """Camera at pos with `subj` landing at screen px (sx, sy) (solved numerically)."""
    tg = np.array(subj, float)
    p = np.array(pos, float)
    for _ in range(12):
        c = cam_of(pos, tg, fov, roll)
        x, y, _d = project(c, subj)
        f = tg - p
        dist = np.linalg.norm(f)
        f /= dist
        r = np.cross(f, (0, 1, 0))
        r /= np.linalg.norm(r)
        u = np.cross(r, f)
        s = 2 * dist * math.tan(math.radians(fov) / 2) / 1920.0
        tg = tg + r * (x - sx) * s - u * (y - sy) * s
    return cam_of(pos, tuple(float(v) for v in tg), fov, roll)


def face_px(cam, style, pose):
    """(x, y, head height px) of the head block, hair not counted (same as tools/probe.face_px)."""
    hc = A.head_center(style, pose)
    k = 0.6 * float(pose.get('scale', 1.0)) * float(cast.STYLES[style].get('scale') or 1.0)
    c = project(cam, hc)
    a = project(cam, (hc[0], hc[1] + k, hc[2]))
    b = project(cam, (hc[0], hc[1] - k, hc[2]))
    return round(c[0]), round(c[1]), round(abs(a[1] - b[1]))


def pt_px(cam, xyz, size=0):
    c = project(cam, xyz)
    return round(c[0]), round(c[1]), size


def hair_top_y(cam, style, pose):
    return round(project(cam, A.head_top(style, pose))[1])


def talk_mouth(g, words):
    """-> mouth open amount (0..1) while a word is spoken, else None."""
    for s, e in words:
        if s <= g < e:
            d = max(e - s, 0.08)
            n = 2 if d > 0.26 else 1
            u = (g - s) / d
            return 0.15 + 0.45 * abs(math.sin(math.pi * u * n))
    return None


def yaw_to(a, b):
    return math.degrees(math.atan2(b[0] - a[0], b[2] - a[2])) % 360.0


def fwd(yaw):
    r = math.radians(yaw)
    return (math.sin(r), 0.0, math.cos(r))


def right(yaw):
    r = math.radians(yaw)
    return (math.cos(r), 0.0, -math.sin(r))


def pier_fog_z(g):
    """The fog wall creeps in during S02-S04 (436 at the S02 cut -> ~430 at the end of S04)."""
    return H.FOG_Z['s02'] - FOG_CREEP * max(0.0, g - CUT['S02'][0])


def mouth_face(g, words, closed='flat_serious', open_='serious_talk'):
    m = talk_mouth(g, words)
    return (open_, m) if m is not None else (closed, None)


# ------------------------------------------------------------------ the far-end work spot (shared S02-S04)
FOG_CREEP = 0.6                                   # units/s the fog wall advances during S02-S04
COIL_REST = (0.2, 0.0, 410.6)                     # where the tossed rope coil rests (between Marcus and Eli)
CAGES_COIL = (3.0, 0.0, 409.0)                    # cages_items' own coil (removed: ours replaces it)
ELI_SPOT = HB['trap_spot']
MAR_SPOT = HB['marcus_spot']
ELI_TO_MAR = yaw_to(ELI_SPOT, MAR_SPOT)          # ~46: Eli facing Marcus (S04)
MAR_TO_ELI = yaw_to(MAR_SPOT, ELI_SPOT)          # ~226: Marcus facing Eli (S03 end, S04)


def _loc(it):
    return tuple(np.round(np.asarray(it['m'])[:3, 3] if 'm' in it else np.asarray(it['pos']), 3))


_CAGES = {}


def cages_no_coil():
    """cages_items() without its rope coil (our coil is animated: held, tossed, then resting at COIL_REST)."""
    if 'c' not in _CAGES:
        coil = set(_loc(i) for i in PF.prop('rope_coil', pos=CAGES_COIL))
        _CAGES['c'] = [i for i in H.cages_items(0.0) if _loc(i) not in coil]
    return list(_CAGES['c'])


def coil_items(pos, rot=(0, 0, 0)):
    return PF.prop('rope_coil', pos=pos, rot=rot)


def held_coil_pos(pose):
    """Coil (origin = bottom centre) held in both fists in front of the chest."""
    hr = A.hand_matrix('marcus', pose, 'r')[:3, 3]
    hl = A.hand_matrix('marcus', pose, 'l')[:3, 3]
    m = (hr + hl) / 2
    return (float(m[0]), float(m[1]) - 0.8, float(m[2]))


def no_lamps(items):
    """Drop everything above the railings (lamp posts, heads, bulbs, glows) from a causeway chunk."""
    return [i for i in items if _loc(i)[1] < 1.4]


def pier_items(cam, g, z0, z1, water=True, haze=0.6, cages=True, coil=True, fog=True):
    t = g
    items = H.causeway_items(z0, z1, t=t, cam=cam)
    if water:
        items += H.water_items(cam, t)
    if fog:
        items += H.fog_wall_items(pier_fog_z(g), t)
    if haze:
        items += H.haze_items(cam, t, haze)
    if cages:
        items += cages_no_coil()
    if coil:
        items += coil_items(COIL_REST)
    return items


# ================================================================== S01 THE RULE
# b1: the fog horn, three blasts, a camera shake on each.  Horn blasts as long as the sound (audio build).
HORN_BLASTS = (('horn1', CUE['horn2'] - CUE['horn1'] - 0.08), ('horn2', CUE['horn3'] - CUE['horn2'] - 0.06),
               ('horn3', 1.9))
CAM_S01_HORN = aim((4.6, 3.4, 20.0), (12.75, 21.6, -2.7), 520, 1120, 31.0)
CAM_S01_HORN_FOV1 = 28.5                          # slow push over the beat
HORN_PUNCH = 0.9                                 # fov multiplier on horn2 / horn3


def horn_env(g):
    v = 0.0
    for cue, dur in HORN_BLASTS:
        u = g - CUE[cue]
        if 0 <= u < dur:
            v = max(v, min(1.0, u / (2 * F) if cue != 'horn1' else 1.0) * (1.0 - smooth((u - dur + 0.2) / 0.2)))
    return v


def _s01_b1(g):
    t = g - CUT['S01'][0]
    k = smooth(t / (CUE['s01_b2'] - CUT['S01'][0]))
    cam = cam_of(CAM_S01_HORN['pos'], CAM_S01_HORN['target'], lerp(CAM_S01_HORN['fov'], CAM_S01_HORN_FOV1, k))
    for cue in ('horn2', 'horn3'):
        if g >= CUE[cue]:
            cam['fov'] *= lerp(1.0, HORN_PUNCH, snap(g - CUE[cue], 3 * F, 0.15, 0.3))
    for i, (cue, dur) in enumerate(HORN_BLASTS):
        cam = shake(cam, g - CUE[cue], amp=0.35 if i == 0 else 0.28, dur=min(dur, 0.7), freq=17.0, seed=i * 1.3,
                    roll=1.6)
    h = horn_env(g)
    tt = g + 0.35                                 # rings already travelling on frame 0
    items = B.tower_items(tt, horn=h, cam=cam) + B.bridge_items(0.0, tt, cam=cam) + H.haze_items(cam, tt, 1.2)
    fr = {'cam': cam, 'items': items, **look('overcast', center=(11, 19, -5), radius=30)}
    fr['_dbg'] = {'horn_mouth': pt_px(cam, B.horn_mouth(tt, h), 0), 'horn_pivot': pt_px(cam, B.HORN_PIVOT, 0)}
    return fr


# b2: the drawbridge + cliff town; chains_tease = a small judder of the leaf + chains.
CAM_S01_BRIDGE0 = cam_of((-22.0, 14.0, 48.0), (2.0, 8.0, -16.0), 50.0)
CAM_S01_BRIDGE1 = cam_of((-19.5, 13.2, 46.0), (2.0, 7.6, -16.0), 47.0)


def _s01_b2(g):
    t = g - CUE['s01_b2']
    k = smooth(t / (CUE['s01_b3'] - CUE['s01_b2']))
    cam = cam_lerp(CAM_S01_BRIDGE0, CAM_S01_BRIDGE1, k)
    tc = g - CUE['chains_tease']
    ang = 1.4 * bump(tc, 0.16) + 0.6 * bump(tc - 0.2, 0.14) + 0.25 * bump(tc - 0.38, 0.12)
    cam = shake(cam, tc, amp=0.12, dur=0.45, freq=19.0, seed=0.4)
    h = horn_env(g)
    items = (B.bridge_items(ang, g, cam=cam) + B.tower_items(g, horn=h, cam=cam) + B.plaza_items(g, cam=cam)
             + H.causeway_items(20, 70, t=g, cam=cam) + H.water_items(cam, g) + H.haze_items(cam, g, 1.0))
    fr = {'cam': cam, 'items': items, **look('overcast', center=(0, 0, 0), radius=40)}
    fr['_dbg'] = {'lip': pt_px(cam, B.bridge_lip(ang), 0), 'hinge': pt_px(cam, BR['hinge'], 0),
                  'horn': pt_px(cam, B.horn_mouth(g, h), 0)}
    return fr


# b3: fire cannons roar over the bridge on fire1 (fire_wide: from the plaza through the gantry portal).
CAM_S01_FIRE0 = cam_of((0.0, 7.4, -30.0), (0.0, 6.0, 14.0), 56.0)
CAM_S01_FIRE1 = cam_of((0.0, 7.0, -25.5), (0.0, 6.0, 14.0), 54.0)
FIRE_PUNCH = 0.82


def _s01_b3(g):
    t = g - CUE['s01_b3']
    k = smooth(t / (CUE['s01_b4'] - CUE['s01_b3']))
    cam = cam_lerp(CAM_S01_FIRE0, CAM_S01_FIRE1, k)
    tf = g - CUE['fire1']
    fire = 0.0 if tf < 0 else min(1.0, tf / (3 * F))
    if tf >= 0:
        cam['fov'] *= lerp(1.0, FIRE_PUNCH, snap(tf, 3 * F, 0.15, 0.35))
    cam = shake(cam, tf, amp=0.22, dur=0.5, freq=18.0, seed=2.0, roll=1.2)
    items = (B.bridge_items(0.0, g, fire=fire, cam=cam) + B.tower_items(g, cam=cam) + B.plaza_items(g, cam=cam)
             + H.causeway_items(20, 150, t=g, cam=cam) + H.water_items(cam, g)
             + H.fog_wall_items(H.FOG_Z['s01'], g))
    if fire > 0:
        items += B.fire_glow_items(g, fire, z=H.FOG_Z['s01'])
    fr = {'cam': cam, 'items': items, **look('overcast', center=(0, 0, 4), radius=36)}
    fr['_dbg'] = {'cannon_l': pt_px(cam, BR['cannon_l'], 0), 'cannon_r': pt_px(cam, BR['cannon_r'], 0),
                  'lip': pt_px(cam, B.bridge_lip(0), 0)}
    return fr


# b4: the fog wall, tall dark tilted silhouettes barely visible inside it; slow push-in.
FOG_S01 = H.FOG_Z['s01']
CAM_S01_FOG0 = aim((0.5, 3.0, FOG_S01 - 42.0), (0.0, 6.6, FOG_S01 + 2), 540, 1000, 40.0)
CAM_S01_FOG1 = aim((0.4, 3.0, FOG_S01 - 33.0), (0.0, 6.6, FOG_S01 + 2), 540, 1010, 38.0)
# (style, x, depth into the wall, scale, tilt, phase)
GHOSTS = (('baker1', -2.3, 0.05, 1.08, 42, 0.0), ('halvorsen', 0.3, 1.9, 1.0, -48, 0.4),
          ('baker2', 2.5, 0.10, 1.12, 50, 0.7))
GHOST_DENSE = 0.62
GHOST_COL = (46, 50, 58)


def silhouette(items, col=GHOST_COL):
    """Flat dark shape of an avatar: no face decal, no drips, no textures."""
    out = []
    for it in items:
        if it['kind'] == 'quad' or it.get('emit'):
            continue
        q = {k: v for k, v in it.items() if k not in ('tex', 'tex_key')}
        q['color'] = col
        out.append(q)
    return out


def _s01_b4(g):
    t = g - CUE['s01_b4']
    k = smooth(t / (CUT['S01'][1] - CUE['s01_b4']))
    cam = cam_lerp(CAM_S01_FOG0, CAM_S01_FOG1, k)
    items = (H.causeway_items(FOG_S01 - 44, FOG_S01 + 20, t=g, cam=cam) + H.water_items(cam, g)
             + H.fog_wall_items(FOG_S01, g, dense=GHOST_DENSE) + H.haze_items(cam, g, 0.8))
    dbg = {}
    for i, (st, x, dz, sc, tilt, ph) in enumerate(GHOSTS):
        base = {'pos': (x, 0.0, FOG_S01 + dz), 'yaw': 180.0, 'scale': sc, 'limb_stretch': 1.15}
        p = HR.mimic_pose(base, 0.35 * g, phase=ph, tilt=tilt)
        items += silhouette(A.avatar_items(st, p))
        dbg['ghost%d' % i] = face_px(cam, st, p)
    fr = {'cam': cam, 'items': items, **look('overcast', center=(0, 0, FOG_S01 - 10), radius=40)}
    fr['_dbg'] = dbg
    return fr


def s01(t, g):
    if g < CUE['s01_b2']:
        return _s01_b1(g)
    if g < CUE['s01_b3']:
        return _s01_b2(g)
    if g < CUE['s01_b4']:
        return _s01_b3(g)
    return _s01_b4(g)


# ================================================================== S02 THE CRISIS
# b1: tight close-up, Eli snaps his head up on `snap` (neutral -> dread).
ELI_S02 = {'pos': ELI_SPOT, 'yaw': 180.0}
CAM_S02_CU0 = aim(add(ELI_SPOT, (-1.2, 4.2, -9.4)), add(ELI_SPOT, (0, 4.6, 0)), 520, 1200, 30.0)
CAM_S02_CU1 = aim(add(ELI_SPOT, (-1.1, 4.2, -8.7)), add(ELI_SPOT, (0, 4.6, 0)), 520, 1200, 30.0)


def eli_snap_pose(g):
    ts = g - CUE['snap']
    k = snap(ts, 3 * F, 0.18, 0.3)
    p = dict(ELI_S02)
    p['head_pitch'] = lerp(30.0, -8.0, k)
    p['bend'] = lerp(8.0, -2.0, k)
    p['face'] = 'dread' if ts >= F else 'neutral'
    p['look'] = (0.0, lerp(-0.6, 0.35, clamp(k)))
    p['arm_l'] = (lerp(40, 10, clamp(k)), 4)
    p['arm_r'] = (lerp(40, 10, clamp(k)), 4)
    p['sweat'] = 1 if ts > 0.5 else 0
    return p


def _s02_b1(g):
    t = g - CUT['S02'][0]
    k = smooth(t / (CUE['s02_b2'] - CUT['S02'][0]))
    cam = cam_lerp(CAM_S02_CU0, CAM_S02_CU1, k)
    cam = shake(cam, g - CUE['snap'], amp=0.05, dur=0.25, freq=20.0)
    p = eli_snap_pose(g)
    items = pier_items(cam, g, 395, 420, haze=0.3) + A.avatar_items('eli', p)
    fr = {'cam': cam, 'items': items, **look('overcast', center=ELI_SPOT, radius=20)}
    fr['_dbg'] = {'eli': face_px(cam, 'eli', p), 'eli_hairtop': (0, hair_top_y(cam, 'eli', p))}
    return fr


# b2: the aerial straight down the causeway into the fog wall; the boys tiny among the cages; slow drift.
CAM_S02_AIR0 = cam_of((4.0, 48.0, 318.0), (0.0, 0.0, 414.0), 40.0)
CAM_S02_AIR1 = cam_of((3.2, 46.5, 322.0), (0.0, 0.0, 415.0), 38.5)
MAR_HOLD = {'arm_l': (72, -16), 'arm_r': (72, -16)}


def marcus_holding(base):
    p = dict(base, **MAR_HOLD)
    return p, coil_items(held_coil_pos(p), rot=(p['yaw'], 70, 0))


def _s02_b2(g):
    t = g - CUE['s02_b2']
    k = smooth(t / (CUT['S02'][1] - CUE['s02_b2']))
    cam = cam_lerp(CAM_S02_AIR0, CAM_S02_AIR1, k)
    ep = dict(ELI_S02, face='dread', head_yaw=-25)
    mp, coil = marcus_holding({'pos': MAR_SPOT, 'yaw': 200.0, 'head_yaw': 20})
    items = (pier_items(cam, g, 290, 420, haze=0, coil=False) + coil + A.avatar_items('eli', ep)
             + A.avatar_items('marcus', mp))
    fr = {'cam': cam, 'items': items, **look('overcast', center=ELI_SPOT, radius=26, fog_k=0.55)}
    fr['_dbg'] = {'eli': face_px(cam, 'eli', ep), 'marcus': face_px(cam, 'marcus', mp)}
    return fr


def s02(t, g):
    if g < CUE['s02_b2']:
        return _s02_b1(g)
    return _s02_b2(g)


# ================================================================== S03 ELI & MARCUS
# b1: medium on Eli beside the crab cages ("I'm Eli.").
ELI_S03 = {'pos': ELI_SPOT, 'yaw': 180.0}
CAM_S03_ELI0 = aim(add(ELI_SPOT, (-1.5, 3.8, -16.5)), add(ELI_SPOT, (0, 4.6, 0)), 640, 1060, 32.0)
CAM_S03_ELI1 = aim(add(ELI_SPOT, (-1.45, 3.8, -15.8)), add(ELI_SPOT, (0, 4.6, 0)), 640, 1060, 32.0)


def _s03_b1(g):
    t = g - CUT['S03'][0]
    k = smooth(t / (CUE['s03_b2'] - CUT['S03'][0]))
    cam = cam_lerp(CAM_S03_ELI0, CAM_S03_ELI1, k)
    tb = g - CUE['s03_b1']
    p = dict(ELI_S03, face='neutral', head_pitch=-4 + 6 * bump(tb - 0.1, 0.35), blink=blink_at(t, 3.0, 2.7),
             arm_l=(4, 3), arm_r=(4, 3), bend=0.8 * breathe(t))
    # cheat: Marcus (standing just behind Eli's shoulder from this angle) is left out of this 0.7 s single
    items = pier_items(cam, g, 375, 420, haze=0.5, coil=False) + A.avatar_items('eli', p)
    fr = {'cam': cam, 'items': items, **look('overcast', center=ELI_SPOT, radius=22)}
    fr['_dbg'] = {'eli': face_px(cam, 'eli', p), 'eli_hairtop': (0, hair_top_y(cam, 'eli', p)),
                  'eli_feet': pt_px(cam, ELI_SPOT, 0)}
    return fr


# b2: medium on Marcus tossing the rope coil down (lands on rope_thud), then turning to face Eli.
CAM_S03_MAR0 = aim(add(MAR_SPOT, (-7.6, 5.8, -21.0)), add(MAR_SPOT, (0, 4.6, 0)), 470, 900, 33.0)
CAM_S03_MAR1 = aim(add(MAR_SPOT, (-6.6, 5.3, -18.0)), add(MAR_SPOT, (0, 4.6, 0)), 480, 990, 31.0)
S03_NO_LAMPS_BEFORE = 404.0                       # cheat: no lamp posts between this camera and Marcus
S03_PUSH = (0.85, 1.6)                            # push-in window (s after the beat) once the coil has landed
MAR_YAW0 = 196.0


def marcus_toss(g):
    """-> (pose, coil items) for S03 b2: throw from the cut, coil lands on rope_thud, turn to Eli after."""
    tb = g - CUE['s03_b2']
    tl = g - CUE['rope_thud']
    T = CUE['rope_thud'] - CUE['s03_b2']
    # arms: chest -> swing down (throw) -> hang
    a = ease_out(tb / 0.12)
    fwd_a = lerp(80.0, 26.0, a) if tb < 0.3 else lerp(26.0, 4.0, smooth((tb - 0.3) / 0.25))
    side = lerp(-16.0, 4.0, a)
    # turn toward Eli: head first, body 2 frames later, overshoot + settle
    kh = snap(tl - 0.16, 4 * F, 0.12, 0.3)
    kb = snap(tl - 0.16 - 2 * F, 5 * F, 0.1, 0.35)
    yaw = lerp(MAR_YAW0, MAR_TO_ELI, kb)
    p = {'pos': MAR_SPOT, 'yaw': yaw, 'arm_l': (fwd_a, side), 'arm_r': (fwd_a, side),
         'bend': 10.0 * bump(tb, 0.36) + 0.8 * breathe(tb), 'head_pitch': 14.0 * bump(tb, 0.5),
         'head_yaw': (MAR_TO_ELI - MAR_YAW0) * (kh - kb) * 0.8,
         'face': 'flat_serious' if tl > 0.3 else 'neutral', 'blink': blink_at(tb, 2.9, 1.9)}
    if tb < 0:
        return marcus_holding(dict(p, **{'yaw': MAR_YAW0}))
    # coil: from the fists (release at the cut) down onto the deck at rope_thud, a tiny hop, rest
    p0 = held_coil_pos(dict(p, arm_l=(80.0, -16.0), arm_r=(80.0, -16.0)))
    if tl < 0:
        u = clamp(tb / T)
        x = lerp(p0[0], COIL_REST[0], ease_out(u * 1.1))
        z = lerp(p0[2], COIL_REST[2], ease_out(u * 1.1))
        y = p0[1] * (1 - u ** 1.6)
        coil = coil_items((x, y, z), rot=(lerp(MAR_YAW0, MAR_YAW0 + 40, u), lerp(70, 0, u), 0))
    else:
        hop = 0.14 * bump(tl, 0.16)
        coil = coil_items(add(COIL_REST, (0, hop, 0)), rot=(MAR_YAW0 + 40, 4 * bump(tl, 0.16), 0))
    return p, coil


def _s03_b2(g):
    t = g - CUE['s03_b2']
    k = smooth((t - S03_PUSH[0]) / S03_PUSH[1])
    cam = cam_lerp(CAM_S03_MAR0, CAM_S03_MAR1, k)
    cam = shake(cam, g - CUE['rope_thud'], amp=0.06, dur=0.2, freq=22.0)
    p, coil = marcus_toss(g)
    tl = g - CUE['rope_thud']
    ep = dict(ELI_S03, face='dread', head_yaw=lerp(0.0, -62.0, snap(tl - 0.05, 4 * F, 0.1, 0.3)),
              blink=blink_at(t, 3.1, 1.2), bend=0.8 * breathe(t, phase=0.3))
    items = (no_lamps(H.causeway_items(372, S03_NO_LAMPS_BEFORE - 1, t=g, cam=cam))
             + pier_items(cam, g, S03_NO_LAMPS_BEFORE, 420, haze=0.5, coil=False) + coil + A.avatar_items('marcus', p))
    # cheat: Eli (who would stand in front of Marcus's shoulder from here) is left out; Marcus turns to him
    # off screen right
    fr = {'cam': cam, 'items': items, **look('overcast', center=MAR_SPOT, radius=22)}
    fr['_dbg'] = {'marcus': face_px(cam, 'marcus', p), 'mar_hairtop': (0, hair_top_y(cam, 'marcus', p)),
                  'coil_rest': pt_px(cam, COIL_REST, 0), 'eli': face_px(cam, 'eli', ep),
                  'mar_feet': pt_px(cam, MAR_SPOT, 0),
                  'eli_shoulder': pt_px(cam, add(ELI_SPOT, add(scl(right(ELI_TO_MAR), 2.0), (0, 4.0, 0))), 0)}
    return fr


def s03(t, g):
    if g < CUE['s03_b2']:
        return _s03_b1(g)
    return _s03_b2(g)


# ================================================================== S04 THE RULE (Chekhov)
ELI_S04 = {'pos': ELI_SPOT, 'yaw': ELI_TO_MAR}


ARM_DOWN_AT = [w['e'] for w in _WORDS if w['shot'] == 'S04' and w['w'] == 'behind'][0] + 0.05


def marcus_rule(g):
    """Marcus facing Eli, one rigid arm up (horror.point_up), flat_serious, mouth flap on his quoted words."""
    tr = g - CUE['creak']
    face, m = mouth_face(g, MARCUS_WORDS)
    base = {'pos': MAR_SPOT, 'yaw': MAR_TO_ELI, 'face': face, 'blink': blink_at(g, 3.3, 0.4)}
    if m is not None:
        base['mouth'] = m
    p = HR.point_up(base, side='l')
    k = snap(tr + 4 * F, 5 * F, 0.06, 0.35)                       # rising from the cut, locks on creak
    kd = smooth((g - ARM_DOWN_AT) / 0.3)                           # lowered after "...from behind,"
    p['arm_l'] = (lerp(lerp(20.0, 176.0, k), 4.0, kd), lerp(4.0, 3.0, kd) + 75.0 * bump(kd, 1.0))   # down the side
    if kd > 0:
        p['head_pitch'] = lerp(p.get('head_pitch', 0.0), 2.0, kd)
    p['face'] = face
    return p


# b1: over Eli's shoulder onto Marcus raising one rigid arm; cue creak.
_OTS_EYE = add(add(ELI_SPOT, scl(fwd(ELI_TO_MAR), -5.6)), add(scl(right(ELI_TO_MAR), 3.5), (0, 5.6, 0)))
CAM_S04_OTS0 = aim(_OTS_EYE, add(MAR_SPOT, (0, 4.6, 0)), 540, 1210, 46.0)
CAM_S04_OTS1 = aim(add(_OTS_EYE, scl(fwd(ELI_TO_MAR), 0.8)), add(MAR_SPOT, (0, 4.6, 0)), 540, 1210, 44.0)


def _s04_b1(g):
    t = g - CUT['S04'][0]
    k = smooth(t / (CUE['s04_b2'] - CUT['S04'][0]))
    cam = cam_lerp(CAM_S04_OTS0, CAM_S04_OTS1, k)
    cam = shake(cam, g - CUE['creak'], amp=0.03, dur=0.2)
    mp = marcus_rule(g)
    ep = dict(ELI_S04, face='dread', blink=blink_at(t, 3.6, 1.0))
    items = pier_items(cam, g, 395, 420, haze=0.5) + A.avatar_items('marcus', mp) + A.avatar_items('eli', ep)
    fr = {'cam': cam, 'items': items, **look('overcast', center=MAR_SPOT, radius=22)}
    fr['_dbg'] = {'marcus': face_px(cam, 'marcus', mp), 'mar_hand': pt_px(cam, A.hand_matrix('marcus', mp, 'l')[:3, 3], 0),
                  'eli_head': face_px(cam, 'eli', ep)}
    return fr


# b2: closer on Marcus, dead serious, mouth flap on "don't look back"; cue piano.
_CU_EYE = add(add(ELI_SPOT, scl(fwd(ELI_TO_MAR), -5.0)), add(scl(right(ELI_TO_MAR), -0.6), (0, 4.0, 0)))
CAM_S04_MCU0 = aim(_CU_EYE, add(MAR_SPOT, (0, 4.6, 0)), 520, 1180, 30.0)
CAM_S04_MCU1 = aim(add(_CU_EYE, scl(fwd(ELI_TO_MAR), 0.5)), add(MAR_SPOT, (0, 4.6, 0)), 520, 1180, 30.0)


def _s04_b2(g):
    t = g - CUE['s04_b2']
    k = smooth(t / (CUE['s04_b3'] - CUE['s04_b2']))
    cam = cam_lerp(CAM_S04_MCU0, CAM_S04_MCU1, k)
    mp = marcus_rule(g)
    mp['head_pitch'] = mp.get('head_pitch', 0) + 4.0
    items = pier_items(cam, g, 400, 420, haze=0.2) + A.avatar_items('marcus', mp)
    fr = {'cam': cam, 'items': items, **look('overcast', center=MAR_SPOT, radius=20)}
    fr['_dbg'] = {'marcus': face_px(cam, 'marcus', mp), 'mar_hairtop': (0, hair_top_y(cam, 'marcus', mp))}
    return fr


# b3: tight close-up on Eli's wide uneasy eyes, slow push-in to the end of the line.
_ECU_EYE = add(add(ELI_SPOT, scl(fwd(ELI_TO_MAR), 10.2)), add(scl(right(ELI_TO_MAR), -1.2), (0, 5.6, 0)))
CAM_S04_ECU0 = aim(_ECU_EYE, add(ELI_SPOT, (0, 4.6, 0)), 520, 1230, 30.0)
CAM_S04_ECU1 = aim(add(_ECU_EYE, scl(fwd(ELI_TO_MAR), -1.3)), add(ELI_SPOT, (0, 4.6, 0)), 520, 1260, 30.0)


def _s04_b3(g):
    t = g - CUE['s04_b3']
    k = smooth(t / (CUT['S04'][1] - CUE['s04_b3']))
    cam = cam_lerp(CAM_S04_ECU0, CAM_S04_ECU1, k)
    eyes_back = smooth((t - 1.2) / 0.12)                                # eyes flick sideways ("who's waiting")
    p = dict(ELI_S04, face='dread', blink=blink_at(t, 9.0, 8.4), look=(lerp(0.0, -0.75, eyes_back), 0.1),
             head_pitch=-2.0, head_yaw=lerp(0.0, -6.0, eyes_back), sweat=1)
    items = pier_items(cam, g, 300, 420, haze=0.2, fog=False, water=True) + A.avatar_items('eli', p)
    fr = {'cam': cam, 'items': items, **look('overcast', center=ELI_SPOT, radius=20)}
    fr['_dbg'] = {'eli': face_px(cam, 'eli', p), 'eli_hairtop': (0, hair_top_y(cam, 'eli', p))}
    return fr


def s04(t, g):
    if g < CUE['s04_b2']:
        return _s04_b1(g)
    if g < CUE['s04_b3']:
        return _s04_b2(g)
    return _s04_b3(g)


SHOTS = {'S01': s01, 'S02': s02, 'S03': s03, 'S04': s04}
