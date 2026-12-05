"""shots_a.py - ACT A (the hook): S01 cake + drop1, S02 Milo / download / vending / sneezer, S03 crowd -> sky bar.
Owner: ANIMATOR A.  Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  All cameras and
placements are module-level constants so the director can nudge a frame without re-running the animator.
"""
import math

from timing import CUT, CUE, FPS
from world import look
import world
import avatar as A
import props as P
import props_food as F
import bar99 as B
import set_town as T
import cast
from engine import project

FR = 1.0 / FPS
TITLE = 'EVERYTHING STOPS AT 99%'


# ------------------------------------------------------------------ helpers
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


def punch(t, dur=4 * FR, amt=1.0, settle=0.35):
    """0 before t=0; snaps to amt over `dur` with a small overshoot, then settles."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return amt * 1.12 * (1 - (1 - u) ** 2)
    u = t - dur
    return amt * (1.0 + 0.12 * math.exp(-u / settle * 4.0) * math.cos(2 * math.pi * u / settle * 0.8))


def step_snap(t, dur=4 * FR):
    """0 -> 1 snap with overshoot (for lurches / steps)."""
    if t <= 0:
        return 0.0
    if t < dur:
        return 1.15 * ease_out(t / dur)
    u = t - dur
    return 1.0 + 0.15 * math.exp(-u * 9.0) * math.cos(u * 18.0)


def blink_at(t, period=3.1, phase=0.0):
    u = (t + phase) % period
    return math.sin(math.pi * u / 0.16) if u < 0.16 else 0.0


def cam_of(pos, target, fov, roll=0.0):
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in target), 'fov': float(fov),
            'roll': float(roll)}


def cam_lerp(a, b, k):
    return cam_of(lerp(a['pos'], b['pos'], k), lerp(a['target'], b['target'], k), lerp(a['fov'], b['fov'], k))


def cam_toward(cam, pt, k):
    """dolly the camera position a fraction k toward a world point (target unchanged)."""
    return cam_of(lerp(cam['pos'], pt, k), cam['target'], cam['fov'])


def cam_zoom(cam, k):
    return cam_of(cam['pos'], cam['target'], cam['fov'] * (1.0 - k))


def cam_shake(cam, d):
    dx, dy = d
    return cam_of(add(cam['pos'], (dx, dy, 0)), add(cam['target'], (dx, dy, 0)), cam['fov'])


def face_px(cam, style, pose):
    """(x, y, head block px) - same measure as tools/probe.py."""
    hc = A.head_center(style, pose)
    k = 0.6 * float(pose.get('scale', 1.0)) * float(cast.STYLES[style].get('scale') or 1.0)
    c = project(cam, hc)
    a = project(cam, (hc[0], hc[1] + k, hc[2]))
    b = project(cam, (hc[0], hc[1] - k, hc[2]))
    return (round(c[0]), round(c[1]), round(abs(a[1] - b[1])))


def hair_top(cam, style, pose):
    return round(project(cam, A.head_top(style, pose))[1])


def pt_px(cam, xyz, size=0):
    p = project(cam, xyz)
    return (round(p[0]), round(p[1]), size)


def sticker(cam, world_pos, t, w=320, dx=0, dy=-140, pct=99, pointer=True, **kw):
    """99% bar sticker offset (dx, dy) px from a projected world point; kept out of the caption band and
    inside the safe area.  pointer=True draws the tail toward the point."""
    p = project(cam, world_pos)
    if p[2] <= 0:
        return None
    W, H = B.sticker_size(w, kw.get('label'))
    cx = clamp(p[0] + dx, 62 + W / 2, 948 - W / 2)
    cy = p[1] + dy
    if cy + H / 2 > 474 and cy - H / 2 < 706:                     # out of the caption band
        cy = 474 - H / 2 if cy < 590 else 706 + H / 2
    cy = clamp(cy, 172 + H / 2, 1596 - H / 2)
    o = {'kind': 'bar', 'xy': (round(cx), round(cy)), 'w': w, 'pct': pct, 't': t}
    if pointer:
        o['pointer'] = (round(p[0]), round(p[1]))
    o.update(kw)
    return o


def town():
    return list(T.town_items())


_PARK = []


def town_park():
    """S01 cameras all look into the park (-Z) from z > -55: drop the town items behind them (z > -44),
    keep big ground / road slabs.  Cached; returns a fresh list."""
    if not _PARK:
        for it in T.town_items():
            z = it['m'][2][3] if 'm' in it else it.get('pos', (0, 0, -99))[2]
            big = max(it.get('size', (0,)) if isinstance(it.get('size'), (tuple, list)) else (0,)) > 30
            if z < -44 or big:
                _PARK.append(it)
    return list(_PARK)


# ================================================================== S01 - the cake
PIC_POS, PIC_YAW = F.FOOD['picnic'], F.FOOD['yaw']['picnic']
_R0 = F.cake_rig(PIC_POS, PIC_YAW, 0.0, 0.0)
BAKER_HC = A.head_center('baker', _R0['pose'])
GAP = _R0['gap_point']
DRESS = F.picnic_dressing()

# b1 frame 0: low, on his face side, the cake towering up-left (perch near the title), gap + tray visible
CAM_S01_A = cam_of((-7.3, 1.75, -48.4), (-9.0, 7.1, -60.6), 51.0)
CAM_S01_A_PUSH = 0.06                       # fraction of the way to the head over b1 (micro push-in)
BIRD_FROM = (-5.0, 15.0, -54.0)             # off the top-right, flutters down onto the top tier
# b2: closer on the baker (face >= 240)
CAM_S01_B = cam_of((-8.675, 7.362, -50.462), (-7.844, 5.956, -60.834), 46.0)   # from above the arms: face clear
# b3: the gap
CAM_S01_C = dict(F.CAMS['cake_gap'])
# drop1: close-up, cake looming up-left
CAM_S01_D = cam_of((-8.406, 6.534, -53.541), (-8.738, 6.096, -61.723), 58.0)   # above the arms, cake looming left
CAM_S01_D_STEP = 0.06                       # dolly toward the head per ALMOST
# aftermath
CAM_S01_E = cam_of((-19.4, 6.6, -46.6), (-8.7, 3.4, -62.0), 47.0)   # heap + baker with empty tray


def _bird(g):
    """bird items + whether it has landed."""
    tb = g - CUE['s01_bird']
    yaw = PIC_YAW + 200
    top = _R0['top']
    if tb >= 0:
        hop = clamp(1 - tb / 0.25) if tb < 0.25 else 0.0
        return P.prop('bird', pos=add(top, (0, 0.12 * math.sin(math.pi * hop), 0)), rot=(yaw, 0, 0),
                      perched=True, scale=1.5, look=10 * math.sin(g * 2.3)), True
    k = clamp(1 + tb / 0.8)                  # flight starts 0.8 s before landing
    if k <= 0:
        return [], False
    p = lerp(BIRD_FROM, add(top, (0, 0.15, 0)), smooth(k))
    p = add(p, (0, 0.8 * math.sin(math.pi * k), 0))
    return P.prop('bird', pos=p, rot=(yaw - 40, 0, 0), flap=g * 7.0, scale=1.5), False


def _baker(rig, **kw):
    pose = dict(rig['pose'])
    pose.update(kw)
    return pose


def _s01_b1(t, g):
    rig = F.cake_rig(PIC_POS, PIC_YAW, 0.0, g, bird=g >= CUE['s01_bird'])
    k = smooth(g / (CUE['s01_b2'] - CUT['S01'][0]))
    cam = cam_toward(CAM_S01_A, BAKER_HC, CAM_S01_A_PUSH * k)
    cam = cam_zoom(cam, 0.03 * k)
    bird, landed = _bird(g)
    pose = _baker(rig, face='panic', sweat=3, look=(-0.6, 0.6), blink=blink_at(g, 2.7, 1.9))
    items = town_park() + rig['items'] + DRESS + bird + A.avatar_items('baker', pose)
    ov = [{'kind': 'title', 't': g, 'text': TITLE, 'y': 310},
          sticker(cam, rig['gap_point'], g, w=310, dx=60, dy=-200)]   # above the gap, on the lower tiers
    fr = {'cam': cam, 'items': items, **look('day', center=F.FOOD['baker'], radius=22), 'overlay': ov}
    fr['_dbg'] = {'baker': face_px(cam, 'baker', pose), 'gap': pt_px(cam, rig['gap_point']),
                  'perch': pt_px(cam, rig['top']), 'hairtop': (hair_top(cam, 'baker', pose), 0)}
    return fr


def _s01_b2(t, g):
    tb = g - CUE['s01_b2']
    rig = F.cake_rig(PIC_POS, PIC_YAW, 0.02, g, bird=True)
    cam = cam_toward(CAM_S01_B, BAKER_HC, 0.05 * smooth(tb / 1.6))
    pose = _baker(rig, face='panic', sweat=3, look=(-0.8, 0.7), blink=blink_at(tb, 2.9, 0.5))
    bird, _ = _bird(g)
    items = town_park() + rig['items'] + DRESS + bird + A.avatar_items('baker', pose)
    fx, fy, fs = face_px(cam, 'baker', pose)
    ov = [{'kind': 'arrow', 'xy': (fx + fs * 0.62, fy - fs * 0.55), 't': tb, 'angle': 220, 'size': 210}]
    fr = {'cam': cam, 'items': items, **look('day', center=F.FOOD['baker'], radius=22), 'overlay': ov}
    fr['_dbg'] = {'baker': (fx, fy, fs), 'gap': pt_px(cam, rig['gap_point']),
                  'hairtop': (hair_top(cam, 'baker', pose), 0)}
    return fr


def _s01_b3(t, g):
    tb = g - CUE['s01_b3']
    ti = g - CUE['s01_inch']
    rig = F.cake_rig(PIC_POS, PIC_YAW, 0.03, g, bird=True)
    cam = cam_toward(CAM_S01_C, rig['gap_point'], 0.04 * smooth(tb / 1.4))
    cam = cam_zoom(cam, 0.18 * punch(ti))
    items = town_park() + rig['items'] + DRESS
    ov = [sticker(cam, rig['gap_point'], tb, w=420, dx=0, dy=300)]
    fr = {'cam': cam, 'items': items, **look('day', center=F.FOOD['baker'], radius=22), 'overlay': ov}
    fr['_dbg'] = {'gap': pt_px(cam, rig['gap_point'])}
    return fr


S01_K_TIP = 0.22                             # already leaning on the cut to the wide
S01_K_HIT = 0.88                             # cake_rig k at which the tiers reach the ground


def _drop_k(g):
    """cake k (v2): tips on s01_fall, hits the ground ON s01_splat, settled 0.25 s later."""
    tf = g - CUE['s01_fall']
    if tf <= 0:
        return 0.03
    T = CUE['s01_splat'] - CUE['s01_fall']
    if tf < T:
        return lerp(S01_K_TIP, S01_K_HIT, (tf / T) ** 1.5)
    return lerp(S01_K_HIT, 1.0, ease_out((tf - T) / 0.25))


# v2 (Brian): the cake falls FIRST (wide), he gasps at the heap, THEN the yell plays in close-up on "AH!".
_R1 = F.cake_rig(PIC_POS, PIC_YAW, 1.0, 0.0)
BAKER_HC1 = A.head_center('baker', _R1['pose'])                 # his head once the tray is empty
CAM_S01_Y_K = 0.50                                              # yell close-up = the aftermath camera pushed in on axis
CAM_S01_Y_TGT = (0.0, 1.45, 0.0)                                # aim above the head: hat top stays under the caption
CAM_S01_Y_FOV = 50.0
CAM_S01_Y_STEP = 0.03                                           # dolly toward the head per ALMOST
S01_YELL_PITCH = -34.0                                          # chin up: the face turns to the lens
CAM_S01_Y_DY = -1.3                                             # camera lowered to about head height


def _cam_yell():
    return cam_of(add(lerp(CAM_S01_E['pos'], BAKER_HC1, CAM_S01_Y_K), (0, CAM_S01_Y_DY, 0)),
                  add(BAKER_HC1, CAM_S01_Y_TGT), CAM_S01_Y_FOV)


def _s01_drop(t, g):
    """the yell, from drop1_w1: close-up, empty tray, a lurch on each ALMOST, stunned hold after the clip."""
    tw = g - CUE['drop1_w1']
    te = g - CUE['drop1_end']
    rig = F.cake_rig(PIC_POS, PIC_YAW, 1.0, g, bird=False)
    steps = sum(step_snap(g - CUE[c], 4 * FR) for c in ('drop1_w2', 'drop1_w3', 'drop1_w4'))
    cam = cam_toward(_cam_yell(), BAKER_HC1, CAM_S01_Y_STEP * steps + 0.02 * smooth(tw / 1.0))
    lurch = sum(punch(g - CUE[c]) for c in ('drop1_w2', 'drop1_w3', 'drop1_w4'))
    if te < 0:
        pose = _baker(rig, face=world.yell_face(g), mouth=world.yell_mouth(g), sweat=3, head_pitch=S01_YELL_PITCH,
                      look=(-0.3, 0.2))
        pose['bend'] = pose.get('bend', 0) + 3.0 * lurch
        sx, sy = world.yell_shake(g, 0.05)
        pose['pos'] = add(pose['pos'], (sx, 0, sy * 0.5))
        cam = cam_shake(cam, world.yell_shake(g, 0.06))
    else:                                                 # the clip is over: dead still, staring at the heap
        k = smooth(te / 0.15)
        pose = _baker(rig, face='stunned', sweat=2, head_pitch=S01_YELL_PITCH + 8 * k, look=(-0.4, -0.6))
        pose['bend'] = pose.get('bend', 0) + 3.0 * lurch
    items = town_park() + rig['items'] + DRESS + A.avatar_items('baker', pose)
    fr = {'cam': cam, 'items': items, **look('day', center=F.FOOD['baker'], radius=22), 'overlay': []}
    fr['_dbg'] = {'baker': face_px(cam, 'baker', pose), 'hairtop': (hair_top(cam, 'baker', pose), 0)}
    return fr


def _s01_after(t, g):
    """s01_fall .. drop1_w1: the cake goes over (wide), splat ON s01_splat, then the gasp at the heap."""
    tf = g - CUE['s01_fall']
    ts = g - CUE['s01_splat']
    td = g - CUE['drop1']
    rig = F.cake_rig(PIC_POS, PIC_YAW, _drop_k(g), g, bird=False)
    if td < 0:
        pose = _baker(rig, face='shocked', sweat=2, look=(-0.6, -0.4))
    else:                                                 # the gasp: eyes wide, lean back, sharp inhale
        pose = _baker(rig, face='pinpoint' if td < 0.4 else 'horrified', sweat=3,
                      head_pitch=-14 * smooth(td / 0.25), look=(-0.6, -0.5))
        pose['bend'] = pose.get('bend', 0) - 7 * smooth(td / 0.25)
    cam = cam_toward(CAM_S01_E, BAKER_HC1, 0.05 * smooth(ts / 1.0))
    items = town_park() + rig['items'] + DRESS + A.avatar_items('baker', pose)
    if tf < 0.9:                                          # the bird flaps off as the cake goes over
        bp = add(_R0['top'], (-3.0 * tf, 6.0 * tf, 2.5 * tf))
        items += P.prop('bird', pos=bp, rot=(PIC_YAW + 140, 0, 0), flap=g * 9, scale=1.5)
    if 0 <= ts < 0.3:
        cam = cam_shake(cam, (0.12 * math.sin(ts * 70) * (1 - ts / 0.3), 0.06 * math.sin(ts * 53) * (1 - ts / 0.3)))
    fr = {'cam': cam, 'items': items, **look('day', center=F.FOOD['baker'], radius=24), 'overlay': []}
    fr['_dbg'] = {'baker': face_px(cam, 'baker', pose)}
    return fr


def s01(t, g):
    if g < CUE['s01_b2']:
        return _s01_b1(t, g)
    if g < CUE['s01_b3']:
        return _s01_b2(t, g)
    if g < CUE['s01_fall']:
        return _s01_b3(t, g)
    if g < CUE['drop1_w1']:
        return _s01_after(t, g)
    return _s01_drop(t, g)


# ================================================================== S02
# b1: Milo walks toward camera along his sidewalk (+X), the camera backs up with him
MILO_S02_FROM = (-3.0, 0.0, -7.2)            # down his front path toward the street camera
MILO_S02_SPEED = 0.85                         # units / s along +Z
CAM_S02_A_OFF = ((-1.368, 5.057, 13.02), (0.001, 4.888, -0.01), 36.0)   # (pos, target) offsets from Milo's feet, fov
# b2: Milo holds the phone up, card fills the lower middle
MILO_S02_B = (-3.0, 0.0, -4.2)
CAM_S02_B = cam_of((-1.781, 5.516, 13.254), (-2.999, 4.29, -4.163), 39.0)
CARD_S02 = {'xy': (540, 1300), 'w': 780}
# b3: vending machine + stu5 shaking it from the side
VEND = F.FOOD['vending']
VEND_YAW = F.FOOD['yaw']['vending']
STU_S02 = F.FOOD['vend_guy_side']
CAM_S02_C = cam_of((1.59, 5.04, 14.99), (1.05, 4.41, 0.9), 54.1)   # SNACKS header just BELOW the band
CAM_S02_C2 = dict(F.CAMS['vend_bag'])
# b4: the sneezer
SNZ = F.FOOD['sneezer']
SNZ_YAW = F.FOOD['yaw']['sneezer']
CAM_S02_D = cam_of((4.774, 4.945, 12.864), (8.08, 4.413, 0.769), 44.0)
CAM_S02_D2 = cam_of((5.546, 4.836, 10.071), (8.08, 4.365, 0.782), 44.0)     # punch on "2021" (face stays below the band)
STK_S02_D = (560, 330)                       # the sneezer's 99% bar, in the sky strip above the band


def _milo_walk_pos(g):
    tb = g - CUT['S02'][0]
    return add(MILO_S02_FROM, (0, 0, MILO_S02_SPEED * tb))


def _s02_b1(t, g):
    tm = g - CUE['s02_minds']
    feet = _milo_walk_pos(g)
    pose = A.walk({'pos': feet, 'yaw': 0, 'face': 'deadpan'}, t=g, speed=0.9, amp=0.55)
    pose['blink'] = max(blink_at(g, 3.0, 2.2), 0.0)
    if tm > -0.15:                                        # thumb back over the shoulder on "minds"
        k = step_snap(tm + 0.15, 5 * FR)
        pose = A.point_at(pose, side='r', yaw=165, pitch=62 * min(k, 1.0))
        pose['face'] = 'deadpan'
        pose['head_yaw'] = 0
    po, to, fov = CAM_S02_A_OFF
    cam = cam_of(add(feet, po), add(feet, to), fov)
    items = town() + A.avatar_items('milo', pose)
    fr = {'cam': cam, 'items': items, **look('day', center=feet, radius=24), 'overlay': []}
    fr['_dbg'] = {'milo': face_px(cam, 'milo', pose), 'hairtop': (hair_top(cam, 'milo', pose), 0),
                  'feet': pt_px(cam, feet)}
    return fr


def _s02_b2(t, g):
    tb = g - CUE['s02_b2']
    pose = A.hold_phone({'pos': MILO_S02_B, 'yaw': 0, 'face': 'deadpan'}, side='r')
    pose['head_pitch'] = 2
    pose['look'] = (0, 0)
    pose['blink'] = blink_at(tb, 2.6, 0.4)
    cam = cam_toward(CAM_S02_B, A.head_center('milo', pose), 0.04 * smooth(tb / 1.7))
    items = town() + A.avatar_items('milo', pose)
    card = {'kind': 'download', 'xy': CARD_S02['xy'], 't': tb, 'w': CARD_S02['w']}
    if g >= CUE['s02_buzz']:
        card['buzz'] = g - CUE['s02_buzz']
    fr = {'cam': cam, 'items': items, **look('day', center=MILO_S02_B, radius=20), 'overlay': [card]}
    fr['_dbg'] = {'milo': face_px(cam, 'milo', pose), 'hairtop': (hair_top(cam, 'milo', pose), 0),
                  'card': (CARD_S02['xy'][0], CARD_S02['xy'][1], CARD_S02['w'])}
    return fr


def _s02_b3(t, g):
    tb = g - CUE['s02_b3']
    tr = g - CUE['s02_rattle']
    tc = g - CUE['s02_corner']
    shake = tr if tr >= 0 else None
    mach = F.prop('vending', pos=VEND, rot=(VEND_YAW, 0, 0), stuck=True, swing=g, shake=shake)
    rk = 1.0 if tr >= 0 else 0.0
    sh = math.sin(tr * 31.0) * rk if tr >= 0 else 0.0
    pose = {'pos': add(STU_S02, (0.05 * sh, 0, 0)), 'yaw': 90, 'arm_l': (82 + 6 * sh, -4),
            'arm_r': (82 - 6 * sh, -4), 'bend': 6 + 3 * sh, 'leg_l': (14, 0), 'leg_r': (-18, 0),
            'head_yaw': -35, 'head_pitch': 4 * sh, 'face': 'strain' if tr >= 0 else 'determined',
            'sweat': 3 if tr >= 0 else 1}
    kz = smooth(tc / 0.13) if tc > -0.02 else 0.0           # punch-in to the stuck bag on "corner"
    cam = cam_toward(CAM_S02_C, (1.0, 3.4, 0.9), 0.04 * smooth(tb / 2.5))
    if kz > 0:
        cam = cam_lerp(cam, CAM_S02_C2, kz)
        cam = cam_zoom(cam, 0.06 * (punch(tc - 0.13) - 1.0) if tc > 0.13 else 0.0)
    if tr >= 0:
        cam = cam_shake(cam, (0.03 * math.sin(tr * 40), 0.02 * math.sin(tr * 53)))
    items = town() + mach + A.avatar_items('stu5', pose)
    bag = F.stuck_bag_point(VEND, VEND_YAW, g)
    ov = []
    if kz >= 1:
        ov.append(sticker(cam, bag, tc, w=330, dx=-450, dy=470))
    fr = {'cam': cam, 'items': items, **look('day', center=VEND, radius=20), 'overlay': ov}
    fr['_dbg'] = {'stu5': face_px(cam, 'stu5', pose), 'bag': pt_px(cam, bag),
                  'snacks': pt_px(cam, add(VEND, (0, 5.85, 1.0)))}
    return fr


def _s02_b4(t, g):
    tb = g - CUE['s02_b4']
    t2 = g - CUE['s02_2021']
    pose = F.sneeze_pose(SNZ, SNZ_YAW, 0.0)
    pose['flush'] = 0.7
    tw = tb - 0.75                                         # one small twitch ("ah... ah...")
    tw_k = math.sin(math.pi * tw / 0.22) if 0 <= tw < 0.22 else 0.0
    pose['head_pitch'] = pose.get('head_pitch', 0) - 7 * tw_k
    pose['bend'] = pose.get('bend', 0) - 3 * tw_k
    items = town() + F.prop('vending', pos=VEND, rot=(VEND_YAW, 0, 0), stuck=True, swing=g)
    items += A.avatar_items('sneezer', pose) + F.cobwebbed('sneezer', pose, g)
    items += P.prop('nest', m=P.on_head('sneezer', pose))
    cam = cam_toward(CAM_S02_D, A.head_center('sneezer', pose), 0.04 * smooth(tb / 1.5))
    if t2 > 0:                                             # punch to the cobwebs
        cam = cam_lerp(cam, CAM_S02_D2, punch(t2))
    ov = [{'kind': 'bar', 'xy': STK_S02_D, 'w': 320, 'pct': 99, 't': tb}]
    fr = {'cam': cam, 'items': items, **look('day', center=SNZ, radius=20), 'overlay': ov}
    fr['_dbg'] = {'sneezer': face_px(cam, 'sneezer', pose), 'hairtop': (hair_top(cam, 'sneezer', pose), 0)}
    return fr


def s02(t, g):
    if g < CUE['s02_b2']:
        return _s02_b1(t, g)
    if g < CUE['s02_b3']:
        return _s02_b2(t, g)
    if g < CUE['s02_b4']:
        return _s02_b3(t, g)
    return _s02_b4(t, g)


# ================================================================== S03 - crowd -> giant sky bar
CAM_S03_CROWD = cam_of((2.15, 10.5, 23.5), (2.15, 2.6, 0.0), 44.0)   # above the heads: rows climb up the frame
CAM_S03_SKY = dict(B.CAMS['sky'])
S03_TILT = (0.2, 0.88)                       # tilt start / end, seconds into the shot
# townspeople staggered in depth (front two, middle one, back three), 3/4 back views, heads tipped back
CROWD = [('t1', (1.0, 0.0, 11.4), 135), ('milo', (3.3, 0.0, 11.8), 225), ('t4', (2.2, 0.0, 8.4), 170),
         ('t5', (-0.1, 0.0, 6.2), 150), ('t6', (4.3, 0.0, 6.0), 210), ('t2', (1.9, 0.0, 3.0), 185)]


def s03(t, g):
    k = smooth((t - S03_TILT[0]) / (S03_TILT[1] - S03_TILT[0]))
    cam = cam_lerp(CAM_S03_CROWD, CAM_S03_SKY, k)
    tg = g - CUE['s03_glitch']
    gl = clamp(1 - tg / 0.35) if tg >= 0 else 0.0
    th = g - CUE['s03_hundred']
    pct = 99.0 + 0.8 * (math.sin(math.pi * th / 0.7) if 0 <= th < 0.7 else 0.0)
    if 0.7 <= th < 0.8:
        gl = max(gl, 0.6)
    tbk = g - CUE['s03_breaks']
    if tbk > 0:
        cam = cam_zoom(cam, 0.12 * punch(tbk))
    items = town() + B.sky_bar(pct, g, glitch=gl)
    dbg = {}
    for i, (st, p, yaw) in enumerate(CROWD):
        ph = 0.9 * i
        pose = {'pos': p, 'yaw': yaw, 'head_pitch': -35 - 4 * math.sin(g * 1.3 + ph),
                'face': ('stunned', 'deadpan', 'shocked', 'stunned', 'shocked', 'stunned')[i],
                'blink': blink_at(g, 2.9 + 0.3 * i, ph), 'bend': -4}
        items += A.avatar_items(st, pose)
        if k < 0.3:
            dbg[st] = face_px(cam, st, pose)
    dbg['bar'] = pt_px(cam, B.SKY['pos'])
    fr = {'cam': cam, 'items': items, **look('day', center=(1.0, 0, 7.0), radius=30), 'overlay': [], '_dbg': dbg}
    return fr


SHOTS = {'S01': s01, 'S02': s02, 'S03': s03}
