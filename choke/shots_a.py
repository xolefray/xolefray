r"""shots_a.py - ACT A, S01-S03: the date.  Candlelit two-shot -> record scratch, eyes HUGE -> wrong-pipe cutaway ->
deadpan "Not food. Just saliva." -> mouth clamp, cheeks puff, EGGPLANT purple, tear cubes, vibrate, lawnmower ->
date screams + flips back -> busboy missiles spear the waiter through the dessert cart -> panic / \ -> cold \ / (ego).
Owner: ANIMATOR A.  Pure functions of (t, g); every sync point comes from timing.CUE / CUT.

Setups
    S01 A  cut              two-shot: Milo stiff smile / date coy, candles flicker, violin notes, slow push-in
    S01 B  fx_s01_scratch   HARD CUT Milo close: eyes snap HUGE mid-smile (snap fx), gasp jolt ON fx_s01_gasp
    S01 C  CUTAWAY_IN       wrong-pipe cutaway (props_ch.cutaway_scene), ~1.0 s around "spit"
    S01 D  CUTAWAY_OUT      DEAD STILL tight two-shot: Milo frozen, eyes huge; date oblivious, sipping wine
    S02 A  cut              snap zoom onto Milo: he CLAMPS his mouth (half puff)
    S02 B  s02_b2           straight-on ECU: cheeks PUFF full ON fx_s02_grunt (jolt + punch)
    S02 C  s02_b3           medium close in the chair: purple ramp ON w_purple, tear cubes ON w_tears, vibrate
    S02 D  s02_b4           date close: oblivious -> notices (shocked)
    S02 E  MOWER_CUT        Milo ECU, MAX vibrate ON fx_s02_mower (punch, strain marks, vibrate lines)
    S03 A  cut              date close: inhale, then SCREAM (scream_big) ON fx_s03_scream
    S03 B  FLIP_CUT         wider: the date flips backward out of her chair (cut before the floor)
    S03 C  s03_b2           busboy track: two busboy missiles flying down the aisle at the lens
    S03 D  IMPACT_CUT       cart side: spear-tackle, waiter flung through the dessert cart ON fx_s03_crash_peak
    S03 E  s03_b3           close on purple Milo, panic / \ brows, trembling
    S03 F  s03_b4           lower straight-on close; brows SNAP cold \ / ON fx_s03_pulse, vibrate stops, push-in
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project, trans
import toon as T
import props_ch as C
import props_tw as TW
import set_restaurant as S
from set_restaurant import REST

F = 1.0 / FPS
MS = 'milo_suit'
DT = 'date'
WT = 'waiter'
BB = T.BUSBOYS

# ================================================================== placements / cameras (director-tweakable)
SEAT_Y = REST['seat_y']
TOP = REST['table_top']
HT = REST['hero_table']
MILO_SEAT, MILO_YAW = REST['milo_seat'], REST['milo_yaw']
DATE_SEAT, DATE_YAW = REST['date_seat'], REST['date_yaw']
SETTING_TOP = (HT[0], TOP, 5.94)                 # plates in front of each diner (props_ch.table_setting)
SETTING_YAW = 90.0                                # place +1 -> +X (date), -1 -> -X (Milo)
SETTING_SPREAD = 0.68
BASKET_POS = REST['breadsticks']
BASKET_SCALE = 0.72                               # the full-size basket hid both faces in the two-shot
CANDLE_GLOW = 0.45
CLEAN_GLOW = (-4.8, 2.9, 5.85)                    # warm glow where the candles were (close-ups)
CART = REST['dessert_cart']
T_CRASH = CUE['fx_s03_crash_peak']

# S01
S01A_POS, S01A_AIM, S01A_FOV, S01A_AXY = (-5.0, 5.3, 16.0), (-5.0, 4.0, 5.4), (40.5, 39.5), (505, 600)
NOTES_XY = (505, 600)
S01B_D, S01B_SIDE, S01B_UP, S01B_FOV, S01B_HXY = 6.2, 0.0, 0.35, (32.0, 29.0), (520, 600)
S01B_YAWOFF = 10.0                               # camera yaw relative to Milo's facing (toward the lens side)
T_CUT_IN = CUE['w_spit'] - 0.05                   # cutaway in
T_CUT_OUT = T_CUT_IN + 1.0                        # cutaway out
S01D_POS, S01D_AIM, S01D_FOV, S01D_AXY = (-5.1, 4.9, 15.4), (-5.0, 3.95, 5.4), 43.0, (508, 590)
# S02
S02A_D, S02A_FOV, S02A_HXY = (7.5, 5.6), (34.0, 30.0), (520, 600)
S02B_D, S02B_YAWOFF, S02B_FOV, S02B_HXY = 6.4, 12.0, 30.0, (520, 640)
S02C_D, S02C_YAWOFF, S02C_UP, S02C_FOV, S02C_HXY = 7.6, 6.0, 0.0, (34.0, 30.0), (520, 560)
S02D_D, S02D_YAWOFF, S02D_FOV, S02D_HXY = 6.2, 14.0, 30.0, (520, 600)
T_NOTICE = CUE['s02_b4'] + 0.35                    # date stops sipping and notices
MOWER_CUT = CUE['fx_s02_mower'] - 0.42
S02E_D, S02E_YAWOFF, S02E_FOV, S02E_HXY = 6.0, 10.0, 34.0, (520, 600)
# S03
S03A_D, S03A_YAWOFF, S03A_FOV, S03A_HXY = 6.4, 14.0, 31.0, (520, 600)
FLIP_CUT = CUE['fx_s03_scream'] + 0.62
FLIP_T0 = FLIP_CUT + 0.12                          # chair-flip starts
FLIP_DUR = 0.7
S03B_YAWOFF, S03B_D, S03B_UP, S03B_FOV, S03B_AXY = 55.0, 9.0, 1.2, 34.0, (520, 640)
S03B_FOLLOW = 0.88
S03B_AIM = (-2.0, 3.3, 4.0)
FLIP_K = 0.6
FLIP_CLEAR = (0.35, 0.0, 1.5)                     # world offset over the flip (clears the chair)
BUSBOY_X = (3.45, 4.55)
FLY_Y = 2.55
BUSBOY_REST_Y = 1.7                                # they end piled on the wreck, not flat on the floor
FLY_Z0, FLY_Z1 = -13.0, 3.15                       # missile centre z at the s03_b2 cue / at the hit
T_HIT = T_CRASH - 0.2                              # busboys' fists reach the waiter
IMPACT_CUT = CUE['s03_b2'] + 0.72
WAITER = REST['waiter_spot']
WAITER_FLY = ((4.0, 2.65, 6.3), (3.7, 2.9, 7.9), (3.0, 9.5, 10.5))   # stand, cart (peak), exit
WAITER_YAW_D = -55.0                               # faces the crash camera
WAITER_TL = 0.42                                   # s from the crash until he leaves the frame
S03C_S = (0.12, 0.5)                               # busboy_cam s over the track setup
S03C_TGT = (0.4, 0.0, 0.0)
CRASH_C = (4.0, 3.2, 6.4)                          # orbit centre of the crash camera
S03D_A, S03D_D, S03D_Y, S03D_FOV, S03D_AXY = 36.0, 10.5, 4.4, 48.0, (450, 690)
S03E_D, S03E_YAWOFF, S03E_FOV, S03E_HXY = (6.0, 5.4), 8.0, 30.0, (520, 600)
S03F_D, S03F_YAWOFF, S03F_UP, S03F_FOV, S03F_HXY = (6.2, 5.8), 13.0, -0.5, (30.0, 28.0), (520, 640)
PURPLE_S03 = 0.8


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


def punch(t, amt=0.18, dur=4 * F, settle=0.35):
    """fov multiplier: quick zoom-in by amt with a small overshoot, settling at (1 - amt*0.8)."""
    if t <= 0:
        return 1.0
    return 1.0 - amt * 0.8 * snap(t, dur, 0.25, settle)


def blink_at(t, period=3.0, phase=0.0):
    u = (t + phase) % period
    return math.sin(math.pi * u / 0.16) if u < 0.16 else 0.0


def head_px(cam, pose, style=MS):
    M, size = T.part_matrices(style, pose)['head']
    hc = (float(M[0][3]), float(M[1][3]), float(M[2][3]))
    k = 0.5 * float(size[1])
    c = project(cam, hc)
    a = project(cam, (hc[0], hc[1] + k, hc[2]))
    b = project(cam, (hc[0], hc[1] - k, hc[2]))
    return round(c[0]), round(c[1]), round(abs(a[1] - b[1]))


def pt_px(cam, xyz, size=30):
    p = project(cam, tuple(float(v) for v in xyz))
    return round(p[0]), round(p[1]), size


def framed(pos, aim, fov, hxy=(540, 600), roll=0.0):
    """Camera at pos, fov, aimed so that world point `aim` lands at screen hxy."""
    cam = {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in aim), 'fov': fov}
    if roll:
        cam['roll'] = roll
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


def orbit(center, yaw, dist, up=0.0, side=0.0):
    """point `dist` in front of a character with yaw (deg), `side` to its screen-right, `up` higher."""
    a = math.radians(yaw)
    f = (math.sin(a), 0.0, math.cos(a))
    r = (-math.cos(a), 0.0, math.sin(a))
    return (center[0] + f[0] * dist + r[0] * side, center[1] + up, center[2] + f[2] * dist + r[2] * side)


def ov_fx(name, xy, t, **kw):
    d = {'kind': 'fx', 'name': name, 'xy': tuple(int(v) for v in xy), 't': t}
    d.update(kw)
    return d


def speed_ov(t, xy, dur=0.3, strength=1.0, mode='radial'):
    if 0 <= t < dur:
        return [ov_fx('speed', xy, t, dir=mode, strength=strength * (1 - t / dur))]
    return []


def look(g, center):
    return S.restaurant_look('candle', g, center=center, radius=14)


def room(g, cam, clean=False):
    """dining room (hero dressing + cart supplied here), candle setting, breadsticks, the dessert cart (crash).
    clean=True (Milo close-ups): plates only, candles + wine glasses cheated out of frame (they crossed his chin
    and the caption band); a warm candle glow stays where the candles were."""
    items = S.restaurant_items(g, cam=cam, hero=False, cart=False)
    if clean:
        for sd in (-1, 1):
            items += C.plate((SETTING_TOP[0] + sd * SETTING_SPREAD, TOP, SETTING_TOP[2]))
        items.append(S.sprite(CLEAN_GLOW, 2.6 * C.candle_flicker(g, 3), (255, 180, 90), 0.3))
    else:
        items += C.table_setting(SETTING_TOP, SETTING_YAW, g, spread=SETTING_SPREAD, wine=(0.55, 0.6),
                                 candle_on=False)
        for (cx, cy, cz), sc, sd, h in zip(REST['candles'], (1.0, 0.85), (3, 7), (0.7, 0.5)):
            items += C.candle((cx, cy, cz), g, scale=sc, seed=sd, glow=CANDLE_GLOW, h=h)
    items += C.breadstick_basket(BASKET_POS, (0, 15, 0), BASKET_SCALE)
    items += C.dessert_crash(g - T_CRASH, CART, dir=(0, 0, 1), floor=0.0, size=1.0, seed=4)
    return items


def head_cam(style, pose, yaw_off, dist, fov, hxy, up=0.0, side=0.0):
    """camera in front of a seated character (yaw + yaw_off), aimed so the head centre lands at hxy."""
    hc = T.head_center(style, pose)
    return framed(orbit(hc, pose['yaw'] + yaw_off, dist, up, side), hc, fov, hxy)


# ================================================================== poses
def milo_pose(g, face='happy', extra=None, blink=True):
    p = {'pos': MILO_SEAT, 'yaw': MILO_YAW, 'face': face, 'blink': blink_at(g, 3.1, 0.4) if blink else 0.0}
    if extra:
        p.update(extra)
    q = T.date_sit(p, seat_y=SEAT_Y, table_y=TOP, style=MS)
    q['lift'] = float(q.get('lift', 0.0) or 0.0) + 0.012 * math.sin(g * 2.1)
    return q


def milo_rest():
    """the un-jittered seated pose (camera anchor, so the camera never follows the vibrate)."""
    return T.date_sit({'pos': MILO_SEAT, 'yaw': MILO_YAW}, seat_y=SEAT_Y, table_y=TOP, style=MS)


def date_pose(g, face='coy', extra=None, sip=0.0):
    p = {'pos': DATE_SEAT, 'yaw': DATE_YAW, 'face': face, 'blink': blink_at(g, 2.7, 1.3)}
    if extra:
        p.update(extra)
    q = T.date_sit(p, seat_y=SEAT_Y, table_y=TOP, style=DT)
    if sip > 0:
        mp = np.array(T.mouth_point(DT, q, out=0.0))
        hw = np.array(T.hand_world(DT, q, 'r'))
        tgt = mp + np.array([0.0, -0.78, 0.0]) + 0.35 * np.array([math.sin(math.radians(DATE_YAW)), 0,
                                                                   math.cos(math.radians(DATE_YAW))])
        q = T.reach(q, 'r', tuple(hw + (tgt - hw) * sip), DT)
        q['head_pitch'] = float(q.get('head_pitch', 0.0) or 0.0) - 8 * sip
    q['lift'] = float(q.get('lift', 0.0) or 0.0) + 0.012 * math.sin(g * 1.8 + 1.0)
    return q


def held_wine(q, sip):
    M = T.hand_upright(DT, q, 'r', tilt=30 * sip) @ trans(0, -0.18, 0.05)
    return C.wine_glass(m=M, wine=0.45)


def choke_fx(cam, p, g, t, tears=True, amp=1.0, strain=True):
    """tear cubes (spawned at the jittered eyes), strain ticks, vibrate lines on the torso."""
    out = []
    if tears:
        out += C.tears_spray(t, T.eye_points(MS, p), floor=0.0, size=0.15, seed=2)
    hc = T.head_center(MS, p)
    if strain:
        out += C.strain_marks(hc, g, size=0.78, cam=cam['pos'], gap=110)
    if amp > 0:
        body = add(p['pos'], (0.0, SEAT_Y + 1.0, 0.0))
        out += C.vibrate_lines(body, g, height=1.6, width=1.25, cam=cam['pos'], size=0.9 * min(1.0, amp))
    return out


# ================================================================== S01
def s01(t, g):
    if g < CUE['fx_s01_scratch']:
        return _s01_a(g)
    if g < T_CUT_IN:
        return _s01_b(g)
    if g < T_CUT_OUT:
        return _s01_c(g)
    return _s01_d(g)


def _s01_a(g):
    u = smooth(g / CUE['fx_s01_scratch'])
    cam = framed(S01A_POS, S01A_AIM, lerp(*S01A_FOV, u), S01A_AXY)
    # stiff smiles; Milo gives a tiny stiff nod, the date a coy head tilt
    pm = milo_pose(g, 'happy', {'head_pitch': 3.0 * math.sin(g * 2.4), 'look': (0.5, 0.0)})
    pd = date_pose(g, 'coy', {'head_roll': 6.0 * math.sin(g * 1.6 + 0.4), 'look': (-0.5, 0.05)})
    items = room(g, cam) + T.avatar_items(MS, pm) + T.avatar_items(DT, pd)
    ov = [ov_fx('notes', NOTES_XY, g - CUE['fx_s01_violin'], size=62, n=6, spread=230, rise=330)]
    fr = {'cam': cam, 'items': items, **look(g, HT), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, pm), 'date': head_px(cam, pd, DT)}
    return fr


def _s01_b(g):
    ts = g - CUE['fx_s01_scratch']
    tg = g - CUE['fx_s01_gasp']
    huge = clamp(snap(ts, 3 * F, 0.15, 0.2), 0, 1.15)
    ex = {'eyes_huge': huge, 'blink': 0.0, 'look': (0.0, 0.0)}
    face = 'happy'
    if tg >= 0:                                   # gasp: head snaps back, mouth pops open
        face = 'shocked'
        ex['head_pitch'] = -7.0 * snap(tg, 3 * F, 0.3, 0.25)
        ex['lift'] = 0.06 * snap(tg, 3 * F, 0.3, 0.25)
    pm = milo_pose(g, face, ex, blink=False)
    rest = milo_rest()
    u = smooth(ts / (T_CUT_IN - CUE['fx_s01_scratch']))
    fov = lerp(*S01B_FOV, u) * (punch(tg, 0.08, 3 * F) if tg >= 0 else 1.0)
    cam = head_cam(MS, rest, S01B_YAWOFF, S01B_D, fov, S01B_HXY, S01B_UP)
    cam['roll'] = 4.0 * math.exp(-ts * 6) * math.sin(ts * 50)        # record-scratch jolt
    cam = shake(cam, tg, 0.05, 0.22, 20.0)
    items = room(g, cam, clean=True) + T.avatar_items(MS, pm)
    hp = head_px(cam, pm)
    ov = [ov_fx('snap', (hp[0] + 0.55 * hp[2], hp[1] - 0.45 * hp[2]), ts, size=110)]
    if tg >= 0:
        ov.append(ov_fx('sweatdrops', (hp[0] - 0.5 * hp[2], hp[1] - 0.45 * hp[2]), tg, size=80))
    fr = {'cam': cam, 'items': items, **look(g, MILO_SEAT), 'overlay': ov}
    fr['_dbg'] = {'milo': hp}
    return fr


def _s01_c(g):
    fr = dict(C.cutaway_scene(g - T_CUT_IN))
    fr['overlay'] = []
    fr['_dbg'] = {'badge': (540, 640, 760)}
    return fr


def _s01_d(g):
    cam = framed(S01D_POS, S01D_AIM, S01D_FOV, S01D_AXY)          # DEAD STILL deadpan
    pm = milo_pose(g, 'happy', {'eyes_huge': 1.0, 'blink': 0.0, 'look': (0.0, 0.0)}, blink=False)
    pm['lift'] = 0.0
    td = g - T_CUT_OUT
    sip = smooth((td - 0.05) / 0.35) * (1 - smooth((td - 0.85) / 0.25))
    pd = date_pose(g, 'coy', {'look': (0.0, -0.2)}, sip=sip)
    pd['blink'] = 1.0 if 0.25 < td < 0.75 else 0.0                # eyes closed, savouring the wine
    items = room(g, cam) + T.avatar_items(MS, pm) + T.avatar_items(DT, pd) + held_wine(pd, sip)
    fr = {'cam': cam, 'items': items, **look(g, HT), 'overlay': []}
    fr['_dbg'] = {'milo': head_px(cam, pm), 'date': head_px(cam, pd, DT)}
    return fr


# ================================================================== S02
def s02(t, g):
    if g < CUE['s02_b2']:
        return _s02_a(g)
    if g < CUE['s02_b3']:
        return _s02_b(g)
    if g < CUE['s02_b4']:
        return _s02_c(g)
    if g < MOWER_CUT:
        return _s02_d(g)
    return _s02_e(g)


def _s02_a(g):
    t0 = CUT['S02'][0]
    ts = g - t0
    k = snap(ts, 4 * F, 0.1, 0.3)
    clampk = 0.55 * snap(g - (CUE['s02_b1'] + 0.55), 3 * F, 0.2, 0.25)
    pm = milo_pose(g, 'worried', {'eyes_huge': 1.0, 'blink': 0.0, 'mouth_clamp': clampk}, blink=False)
    if clampk > 0:
        pm['head_pitch'] = float(pm.get('head_pitch', 0.0)) + 4.0 * math.exp(-(g - CUE['s02_b1'] - 0.55) * 8)
    d = lerp(S02A_D[0], S02A_D[1], clamp(k, 0, 1.1))
    fov = lerp(*S02A_FOV, smooth(ts / 1.8))
    cam = head_cam(MS, milo_rest(), S01B_YAWOFF, d, fov, S02A_HXY, 0.3)
    items = room(g, cam, clean=True) + T.avatar_items(MS, pm)
    hp = head_px(cam, pm)
    ov = speed_ov(ts, (hp[0], hp[1]), 0.25, 0.8)
    fr = {'cam': cam, 'items': items, **look(g, MILO_SEAT), 'overlay': ov}
    fr['_dbg'] = {'milo': hp}
    return fr


def _s02_b(g):
    tg = g - CUE['fx_s02_grunt']
    puff = 0.55 + 0.45 * clamp(snap(tg, 3 * F, 0.25, 0.3), 0, 1.25)
    ck = 0.18 * smooth(tg / 0.5) if tg >= 0 else 0.0
    pm = milo_pose(g, 'worried', dict(T.choke_face(ck, 'worried', 1.0, puff), blink=0.0), blink=False)
    if tg >= 0:
        pm = T.apply_vibrate(pm, g, 0.25 * math.exp(-tg * 3), 16.0)
        pm['head_pitch'] = float(pm.get('head_pitch', 0.0)) + 5.0 * math.exp(-tg * 7) * math.sin(tg * 40)
    fov = S02B_FOV * (1 - 0.03 * smooth((g - CUE['s02_b2']) / 1.0)) * (punch(tg, 0.12) if tg >= 0 else 1.0)
    cam = head_cam(MS, milo_rest(), S02B_YAWOFF, S02B_D, fov, S02B_HXY, 0.25)
    cam = shake(cam, tg, 0.05, 0.25, 18.0)
    items = room(g, cam, clean=True) + T.avatar_items(MS, pm)
    hp = head_px(cam, pm)
    ov = []
    if tg >= 0:
        ov.append(ov_fx('pop', (hp[0] + 0.62 * hp[2], hp[1] + 0.15 * hp[2]), tg, size=120))
        ov.append(ov_fx('pop', (hp[0] - 0.62 * hp[2], hp[1] + 0.15 * hp[2]), tg, size=120))
        items += C.strain_marks(T.head_center(MS, pm), g, size=0.75, cam=cam['pos'], gap=110)
    fr = {'cam': cam, 'items': items, **look(g, MILO_SEAT), 'overlay': ov}
    fr['_dbg'] = {'milo': hp}
    return fr


def _purple(g):
    return smooth((g - (CUE['w_purple'] - 0.08)) / 0.4)


def _s02_c(g):
    tb = g - CUE['s02_b3']
    ck = 0.18 + 0.82 * _purple(g)
    amp = 0.35 + 0.65 * smooth((g - CUE['w_purple']) / 0.3)
    pm = milo_pose(g, 'worried', dict(T.choke_face(ck, 'worried', 1.0, 1.0), blink=0.0), blink=False)
    pm = T.apply_vibrate(pm, g, amp, 15.0)
    u = smooth(tb / (CUE['s02_b4'] - CUE['s02_b3']))
    ttear = g - CUE['w_tears']
    fov = lerp(*S02C_FOV, u) * (punch(ttear, 0.08) if ttear >= 0 else 1.0)
    cam = head_cam(MS, milo_rest(), S02C_YAWOFF, S02C_D, fov, S02C_HXY, S02C_UP)
    items = room(g, cam, clean=True) + T.avatar_items(MS, pm)
    items += choke_fx(cam, pm, g, ttear, tears=ttear >= 0, amp=amp, strain=True)
    if ck > 0.5:
        items += C.purple_steam(T.head_top(MS, pm), g, size=0.9, k=smooth((ck - 0.5) / 0.4))
    hp = head_px(cam, pm)
    ov = []
    tp = g - CUE['w_purple']
    if tp >= 0:
        ov += speed_ov(tp, (hp[0], hp[1]), 0.3, 0.6)
    fr = {'cam': cam, 'items': items, **look(g, MILO_SEAT), 'overlay': ov}
    fr['_dbg'] = {'milo': hp}
    return fr


def _s02_d(g):
    tn = g - T_NOTICE
    if tn < 0:
        sip = smooth((g - CUE['s02_b4'] + 0.05) / 0.25)
        pd = date_pose(g, 'coy', {'look': (0.0, -0.25)}, sip=sip)
        pd['blink'] = 1.0 if g - CUE['s02_b4'] > 0.1 else 0.0
    else:
        k = snap(tn, 3 * F, 0.3, 0.25)
        sip = 1 - smooth(tn / 0.25)
        pd = date_pose(g, 'shocked', {'look': (-0.7, 0.0), 'head_yaw': -10 * clamp(k, 0, 1.2), 'blink': 0.0,
                                      'head_pitch': -6 * clamp(k, 0, 1.2)}, sip=sip)
    rest = T.date_sit({'pos': DATE_SEAT, 'yaw': DATE_YAW}, seat_y=SEAT_Y, table_y=TOP, style=DT)
    fov = S02D_FOV * (punch(tn, 0.1) if tn >= 0 else 1.0)
    cam = head_cam(DT, rest, S02D_YAWOFF, S02D_D, fov, S02D_HXY, 0.3)
    items = room(g, cam) + T.avatar_items(DT, pd) + held_wine(pd, sip)
    # Milo vibrating at the frame edge is not drawn here: one subject (she hears the wheeze)
    hp = head_px(cam, pd, DT)
    ov = []
    if tn >= 0:
        ov.append(ov_fx('pop', (hp[0] - 0.6 * hp[2], hp[1] - 0.5 * hp[2]), tn, size=110))
    fr = {'cam': cam, 'items': items, **look(g, DATE_SEAT), 'overlay': ov}
    fr['_dbg'] = {'date': hp}
    return fr


def _s02_e(g):
    tm = g - CUE['fx_s02_mower']
    amp = 1.0 if tm < 0 else 1.0 + 0.6 * math.exp(-tm * 1.5)
    pm = milo_pose(g, 'worried', dict(T.choke_face(1.0, 'worried', 1.0, 1.0), blink=0.0), blink=False)
    hz = 15.0 if tm < 0 else 24.0                                     # sputtering lawnmower
    pm = T.apply_vibrate(pm, g, amp, hz)
    fov = S02E_FOV * (1 - 0.03 * smooth((g - MOWER_CUT) / 0.6)) * (punch(tm, 0.15) if tm >= 0 else 1.0)
    cam = head_cam(MS, milo_rest(), S02E_YAWOFF, S02E_D, fov, S02E_HXY, 0.2)
    if tm >= 0:
        cam = shake(cam, tm % 0.25, 0.05, 0.22, 22.0, seed=math.floor(tm / 0.25))
    items = room(g, cam, clean=True) + T.avatar_items(MS, pm)
    items += choke_fx(cam, pm, g, g - CUE['w_tears'], tears=True, amp=amp, strain=True)
    items += C.purple_steam(T.head_top(MS, pm), g, size=0.9, k=1.0)
    hp = head_px(cam, pm)
    ov = []
    if tm >= 0:
        ov += speed_ov(tm, (hp[0], hp[1]), 0.3, 0.6)
    fr = {'cam': cam, 'items': items, **look(g, MILO_SEAT), 'overlay': ov}
    fr['_dbg'] = {'milo': hp}
    return fr


# ================================================================== S03
def s03(t, g):
    if g < FLIP_CUT:
        return _s03_a(g)
    if g < CUE['s03_b2']:
        return _s03_b(g)
    if g < IMPACT_CUT:
        return _s03_c(g)
    if g < CUE['s03_b3']:
        return _s03_d(g)
    if g < CUE['s03_b4']:
        return _s03_e(g)
    return _s03_f(g)


def _date_rest():
    return T.date_sit({'pos': DATE_SEAT, 'yaw': DATE_YAW}, seat_y=SEAT_Y, table_y=TOP, style=DT)


def _s03_a(g):
    tsc = g - CUE['fx_s03_scream']
    if tsc < 0:                                   # inhale: leans back, eyes wide
        k = smooth((g - CUT['S03'][0]) / 0.3)
        pd = date_pose(g, 'shocked', {'look': (-0.6, 0.0), 'head_pitch': -6 * k, 'blink': 0.0})
    else:
        k = snap(tsc, 3 * F, 0.25, 0.25)
        pd = date_pose(g, 'scream_big', {'look': (0.0, 0.0), 'blink': 0.0, 'head_pitch': -10 * clamp(k, 0, 1.2),
                                         'head_roll': 3 * math.sin(tsc * 30)})
        a = clamp(k, 0, 1.15)
        pd.update(arm_l=(lerp(20, 150, a), 30), arm_r=(lerp(20, 150, a), 30), elbow_l=10, elbow_r=10,
                  hand_l=None, hand_r=None)
    fov = S03A_FOV * (punch(tsc, 0.14) if tsc >= 0 else 1.0)
    cam = head_cam(DT, _date_rest(), S03A_YAWOFF, S03A_D, fov, S03A_HXY, 0.3)
    cam = shake(cam, tsc, 0.06, 0.3, 21.0)
    items = room(g, cam) + T.avatar_items(DT, pd)
    hp = head_px(cam, pd, DT)
    ov = []
    if tsc >= 0:
        ov += speed_ov(tsc, (hp[0], hp[1]), 0.35, 0.7)
    fr = {'cam': cam, 'items': items, **look(g, DATE_SEAT), 'overlay': ov}
    fr['_dbg'] = {'date': hp}
    return fr


def _s03_b(g):
    tf = g - FLIP_T0
    k = clamp(tf / FLIP_DUR) if tf > 0 else 0.0
    k = 1 - (1 - k) ** 1.6
    k *= FLIP_K
    base = {'pos': DATE_SEAT, 'yaw': DATE_YAW, 'blink': 0.0, 'head_roll': 4 * math.sin(g * 31)}
    if tf <= 0:
        pd = date_pose(g, 'scream_big', {'blink': 0.0})
        pd.update(arm_l=(150, 30), arm_r=(150, 30), elbow_l=10, elbow_r=10, hand_l=None, hand_r=None)
    else:
        # cheat: she clears the (static) set chair by launching toward the lens side, not through its back
        e = smooth(k / FLIP_K)
        base['pos'] = add(DATE_SEAT, tuple(v * e for v in FLIP_CLEAR))
        pd = T.flip_back(base, k, seat_y=SEAT_Y, style=DT)
        w = math.sin(g * 26)                       # rigid arms waving
        pd['arm_l'] = (pd['arm_l'][0] + 14 * w, pd['arm_l'][1])
        pd['arm_r'] = (pd['arm_r'][0] - 14 * w, pd['arm_r'][1])
    h0 = T.head_center(DT, _date_rest())
    aim = lerp(h0, T.head_center(DT, pd), S03B_FOLLOW)            # the camera pans after her head
    cam = framed(orbit(h0, DATE_YAW + S03B_YAWOFF, S03B_D, S03B_UP), aim, S03B_FOV, S03B_AXY)
    cam = shake(cam, g - FLIP_CUT, 0.05, 0.25, 18.0)
    items = room(g, cam) + T.avatar_items(DT, pd)
    fr = {'cam': cam, 'items': items, **look(g, DATE_SEAT), 'overlay': []}
    fr['_dbg'] = {'date': head_px(cam, pd, DT)}
    return fr


def _busboy_z(g):
    """missile centre z: launched before the cue, constant speed down the aisle to the hit, then a slide."""
    t0 = CUE['s03_b2']
    if g <= T_HIT:
        return lerp(FLY_Z0, FLY_Z1, (g - t0) / (T_HIT - t0))
    th = g - T_HIT
    return FLY_Z1 + 1.2 * (1 - math.exp(-th * 4.0))


def _busboy_poses(g):
    out = []
    th = g - T_HIT
    for i, (st, x) in enumerate(zip(BB, BUSBOY_X)):
        z = _busboy_z(g) + (0.25 if i else 0.0)
        y = FLY_Y + 0.08 * math.sin(g * 9 + i * 2)
        if th > 0:                                 # drop to a belly slide
            y = lerp(FLY_Y, BUSBOY_REST_Y, smooth(th / 0.55) ** 1.5)
        p = T.missile({'yaw': 0.0, 'face': 'grit', 'blink': 0.0}, center=(x, y, z))
        p['roll'] = 6.0 * math.sin(g * 11 + i)
        out.append((st, p))
    return out


def _waiter_pose(g):
    th = g - T_HIT
    if th < -0.3:
        return {'pos': WAITER, 'yaw': WAITER_YAW_D, 'face': 'polite', 'blink': blink_at(g, 2.6, 0.2),
                'arm_r': (80, 10), 'elbow_r': 80, 'head_yaw': 0.0}
    if th < 0:                                    # hears them coming: shocked face to the lens
        k = snap(th + 0.3, 3 * F, 0.2, 0.2)
        return {'pos': WAITER, 'yaw': WAITER_YAW_D, 'face': 'shocked', 'blink': 0.0, 'head_yaw': 0.0,
                'arm_l': (60 * k, 40), 'arm_r': (60 * k, 40), 'elbow_l': 30, 'elbow_r': 30}
    tp = T_CRASH - T_HIT
    if th < tp:                                   # speared: carried backward, leaning back, into the cart
        e = smooth(th / tp)
        p = T.plank({'yaw': WAITER_YAW_D, 'face': 'shocked', 'blink': 0.0}, pitch=-38 * e,
                    center=lerp(WAITER_FLY[0], WAITER_FLY[1], e))
        p.update(arm_l=(150, 40), arm_r=(150, 40), elbow_l=20, elbow_r=20, leg_l=(30 * e, 6), leg_r=(10, 6))
        return p
    # through the cart: tumbling up and out of the top of the frame
    ta = th - tp
    u = clamp(ta / WAITER_TL)
    c = (lerp(WAITER_FLY[1][0], WAITER_FLY[2][0], u), WAITER_FLY[1][1] + (WAITER_FLY[2][1] - WAITER_FLY[1][1]) * u ** 1.2,
         lerp(WAITER_FLY[1][2], WAITER_FLY[2][2], u))
    p = T.flung({'yaw': WAITER_YAW_D, 'blink': 0.0}, ta, center=c, spin=0.5)
    p['face'] = 'scream'
    return p


def _s03_c(g):
    u = (g - CUE['s03_b2']) / (IMPACT_CUT - CUE['s03_b2'])
    cam = S.busboy_cam(lerp(*S03C_S, smooth(u) * 0.5 + 0.5 * u))
    cam = dict(cam)
    cam['target'] = add(cam['target'], S03C_TGT)
    cam['roll'] = -4.0
    items = S.restaurant_items(g, cam=cam, hero=False, cart=False)
    items += C.dessert_crash(g - T_CRASH, CART, dir=(0, 0, 1), floor=0.0, size=1.0, seed=4)
    dbg = {}
    for st, p in _busboy_poses(g):
        items += T.avatar_items(st, p)
        dbg[st] = head_px(cam, p, st)
    pw = _waiter_pose(g)
    items += T.avatar_items(WT, pw)
    ov = [ov_fx('speed', (520, 620), 0.0, dir='radial', strength=0.8)]
    fr = {'cam': cam, 'items': items, **look(g, (4.0, 0.0, _busboy_z(g))), 'overlay': ov}
    fr['_dbg'] = dbg
    return fr


def _s03_d(g):
    th = g - T_HIT
    tc = g - T_CRASH
    a = math.radians(S03D_A)
    pos = (CRASH_C[0] - S03D_D * math.sin(a), S03D_Y, CRASH_C[2] + S03D_D * math.cos(a))
    cam = framed(pos, CRASH_C, S03D_FOV * (punch(tc, 0.12) if tc >= 0 else 1.0), S03D_AXY)
    cam = shake(cam, tc, 0.22, 0.45, 19.0, roll=2.5)
    cam = shake(cam, th, 0.06, 0.15, 21.0, seed=1.0)
    items = room(g, cam)
    dbg = {}
    for st, p in _busboy_poses(g):
        items += T.avatar_items(st, p)
        dbg[st] = head_px(cam, p, st)
    pw = _waiter_pose(g)
    if g < T_CRASH + WAITER_TL:
        items += T.avatar_items(WT, pw)
    dbg['waiter'] = head_px(cam, pw, WT)
    if tc >= 0:
        items += TW.impact_star((CART[0], 3.0, CART[2] - 0.4), tc, size=1.4, life=0.55)
    ov = []
    if tc >= 0:
        ov.append(ov_fx('flash', (540, 700), tc, color='white', alpha=0.55))
        cp = pt_px(cam, (CART[0], 2.2, CART[2]))
        ov.append(ov_fx('stars', (cp[0], cp[1] - 120), tc, size=150))
    if 0 <= th < 0.3:
        ov += speed_ov(th, (520, 620), 0.25, 0.7)
    fr = {'cam': cam, 'items': items, **look(g, CART), 'overlay': ov}
    dbg['cart'] = pt_px(cam, (CART[0], 2.0, CART[2]), 200)
    fr['_dbg'] = dbg
    return fr


def _s03_e(g):
    tb = g - CUE['s03_b3']
    pm = milo_pose(g, 'worried', dict(T.choke_face(PURPLE_S03, 'worried', 1.0, 1.0), blink=0.0), blink=False)
    pm = T.apply_vibrate(pm, g, 0.3, 13.0)
    u = smooth(tb / (CUE['s03_b4'] - CUE['s03_b3']))
    cam = head_cam(MS, milo_rest(), S03E_YAWOFF, lerp(*S03E_D, u), S03E_FOV, S03E_HXY, 0.25)
    items = room(g, cam, clean=True) + T.avatar_items(MS, pm)
    items += C.strain_marks(T.head_center(MS, pm), g, size=0.75, cam=cam['pos'], gap=110)
    items += C.tears_spray(tb + 2.0, T.eye_points(MS, pm), rate=8.0, floor=0.0, size=0.13, seed=5)
    hp = head_px(cam, pm)
    ov = [ov_fx('sweatdrops', (hp[0] + 0.55 * hp[2], hp[1] - 0.5 * hp[2]), (tb % 0.7), size=80)]
    fr = {'cam': cam, 'items': items, **look(g, MILO_SEAT), 'overlay': ov}
    fr['_dbg'] = {'milo': hp}
    return fr


def _s03_f(g):
    te = g - CUE['fx_s03_pulse']
    tb = g - CUE['s03_b4']
    if te < 0:
        pm = milo_pose(g, 'worried', dict(T.choke_face(PURPLE_S03, 'worried', 1.0, 1.0), blink=0.0), blink=False)
        pm = T.apply_vibrate(pm, g, 0.3, 13.0)
    else:                                         # ego takes the wheel: cold \ /, dead still
        k = clamp(snap(te, 3 * F, 0.25, 0.25), 0, 1.25)
        pm = milo_pose(g, 'cold', dict(T.choke_face(PURPLE_S03 * (1 - 0.5 * smooth(te / 0.6)), 'cold', 0.0, 0.0),
                                       blink=0.0), blink=False)
        pm['head_pitch'] = float(pm.get('head_pitch', 0.0)) + 5.0 * k       # chin down, menacing
        pm['lift'] = 0.0
    u = smooth(tb / (CUT['S03'][1] - CUE['s03_b4']))
    pi = smooth(te / 0.9) if te >= 0 else 0.0
    fov = lerp(*S03F_FOV, 0.25 * u + 0.75 * pi) * (punch(te, 0.08) if te >= 0 else 1.0)
    cam = head_cam(MS, milo_rest(), S03F_YAWOFF, lerp(*S03F_D, 0.3 * u + 0.7 * pi), fov, S03F_HXY, S03F_UP)
    items = room(g, cam, clean=True) + T.avatar_items(MS, pm)
    hp = head_px(cam, pm)
    ov = []
    if te < 0:
        items += C.strain_marks(T.head_center(MS, pm), g, size=0.75, cam=cam['pos'], gap=110)
    else:
        ov += speed_ov(te, (hp[0], hp[1]), 0.35, 0.8)
    lk = look(g, MILO_SEAT)
    if te >= 0:                                   # the room cools and darkens around him
        k = smooth(te / 0.4)
        lk = dict(lk)
        lk['post'] = dict(lk['post'], vignette=0.3 + 0.12 * k, saturation=1.14 - 0.06 * k, bloom=0.12)
        lk['light'] = dict(lk['light'], ambient=0.66, key=0.55)
    fr = {'cam': cam, 'items': items, **lk, 'overlay': ov}
    fr['_dbg'] = {'milo': hp}
    return fr


SHOTS = {'S01': s01, 'S02': s02, 'S03': s03}
