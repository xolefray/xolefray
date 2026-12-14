"""shots_c.py - ACT C, S06-S08: witness protection + Ohio.
Owner: ANIMATOR C.  Pure functions of (t, g); every sync point comes from timing.CUE / CUT.
Every camera / placement is a module-level constant so the director can nudge a frame.  fr['_dbg'] = probe data.

Setups
    S06 A  cut              folder slap: the fed slams the red NEW IDENTITY folder ON fx_s06_thud (punch + shake)
    S06 B  s06_b2           Milo nervous close vs the dark mirror: glances at the fed, GULP + eyes_huge ON fx_s06_gulp
    S06 C  s06_b3           medium: stiff shrug, then furious scribbling with the giant pen (fx_s06_scribble)
    S06 D  STAMP_CUT        top-down insert: fist + rubber stamp slam ON fx_s06_stamp_peak, APPROVED held
    S07 A  cut              Ohio basement establish: OHIO calendar + bulb, Milo tiny in his chair: DEAD STILL
    S07 B  s07_b2           mustache close (hoodie + crooked mustache_big), punch on "mustache", it slips on "Ohio"
    S07 C  s07_b3           glass set: handler sets the water glass on the box ON fx_s07_clink
    S08 A  cut              Milo stares at the glass (glass big in the foreground), inhales
    S08 B  s08_b2           choke close: INSTANT purple + clamp + eyes_huge + vibrate + tear cubes ON fx_s08_wheeze
    S08 C  s08_b3           action: handler kicks the chair back ON fx_s08_chair, dives into a tactical crouch,
                            two pistols cocked ON fx_s08_cock (punch)
    S08 D  SINK_CUT         faucet insert: the drip + both barrels aimed at it ("on the sink")
    S08 E  s08_b4           FINAL: handler crouched aiming at the faucet, purple Milo tipped behind; "They found us."
                            -> held from CUE['freeze']
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project, trans, rot_x, rot_y, rot_z
import toon as T
import props_ch as C
import set_safehouse as S

F = 1.0 / FPS
MS = 'milo_suit'
MH = 'milo_hoodie'
FED = 'fed'
HD = 'handler'
I = S.INTERRO
B = S.BASE
CAMS = S.CAMS


# ================================================================== helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def lerp(a, b, k):
    if isinstance(a, (tuple, list, np.ndarray)):
        return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))
    return a + (b - a) * k


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def snap(t, dur=4 * F, amt=0.12):
    """0 -> 1 in `dur` with a small overshoot, then settles (pose snaps)."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return (1 + amt) * (1 - (1 - u) ** 2)
    u = t - dur
    return 1.0 + amt * math.exp(-u * 12.0) * math.cos(u * 30.0)


def punch(t, dur=4 * F, amt=0.2):
    return amt * snap(t, dur, 0.15) if t > 0 else 0.0


def cam(pos, target, fov):
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in target), 'fov': float(fov)}


def zoom(c, k):
    d = dict(c)
    d['fov'] = c['fov'] * (1 - k)
    return d


def _axes(c):
    f = np.array(c['target'], float) - np.array(c['pos'], float)
    d = float(np.linalg.norm(f))
    f /= d
    r = np.cross(f, (0.0, 1.0, 0.0))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return r, u, d


def aim(pos, pt, fov, xy):
    """Camera at pos with fov whose target is solved so that world point pt lands on screen xy."""
    c = cam(pos, pt, fov)
    for _ in range(6):
        p = project(c, pt)
        r, u, d = _axes(c)
        k = 2 * d * math.tan(math.radians(c['fov']) / 2) / 1920.0
        dx, dy = p[0] - xy[0], p[1] - xy[1]
        c['target'] = tuple(np.array(c['target']) + r * dx * k - u * dy * k)
    return c


def shake_px(c, t, amp_px, dur, freq=19.0, seed=0.0):
    if t < 0 or t > dur:
        return c
    r, u, d = _axes(c)
    k = 2 * d * math.tan(math.radians(c['fov']) / 2) / 1920.0
    a = (1 - t / dur) ** 1.5 * amp_px * k
    dx = a * (math.sin(2 * math.pi * freq * t + seed) * 0.75 + 0.25 * math.sin(2 * math.pi * freq * 2.3 * t + 2.1))
    dy = a * (math.cos(2 * math.pi * freq * 1.31 * t + 1.7 + seed) * 0.75 + 0.25 * math.sin(2 * math.pi * freq * 1.9 * t))
    off = r * dx + u * dy
    d2 = dict(c)
    d2['pos'] = tuple(np.array(c['pos']) + off)
    d2['target'] = tuple(np.array(c['target']) + off)
    return d2


def blink_at(t, period=3.1, phase=0.0, dur=0.16):
    u = (t + phase) % period
    return math.sin(math.pi * u / dur) if u < dur else 0.0


def face_px(c, style, pose):
    """(x, y, size): head centre on screen + head height measured along the HEAD's own up axis (works lying down)."""
    M, size = T.part_matrices(style, pose)['head']
    M = np.array(M)
    hc = M[:3, 3]
    up = M[:3, 1] / (np.linalg.norm(M[:3, 1]) + 1e-9)
    k = 0.5 * float(size[1])
    p = project(c, tuple(hc))
    a = project(c, tuple(hc + up * k))
    b = project(c, tuple(hc - up * k))
    return (round(p[0]), round(p[1]), round(math.hypot(a[0] - b[0], a[1] - b[1])))


def pt_px(c, xyz, size_units=0.0):
    p = project(c, xyz)
    if size_units:
        q = project(c, add(xyz, (0, size_units, 0)))
        return (round(p[0]), round(p[1]), round(abs(p[1] - q[1])))
    return (round(p[0]), round(p[1]))


def fx(name, t, **kw):
    d = {'kind': 'fx', 'name': name, 't': float(t)}
    d.update(kw)
    return d


def tint(items, k):
    out = []
    for it in items:
        c = it.get('color')
        if it.get('blend') != 'add' and not it.get('unlit') and isinstance(c, (tuple, list)) and len(c) == 3:
            it = dict(it, color=tuple(int(v * k) for v in c))
        out.append(it)
    return out


def _post(lk, bloom=None, vig=None, amb=1.0, key=1.0):
    lk = dict(lk)
    post = dict(lk['post'])
    if bloom is not None:
        post['bloom'] = bloom
    if vig is not None:
        post['vignette'] = vig
    lk['post'] = post
    lk['light'] = dict(lk['light'], ambient=lk['light']['ambient'] * amb, key=lk['light']['key'] * key)
    return lk


def ilook(center=None, radius=10, face='milo', **kw):
    return _post(S.interro_look(face=face, center=center, radius=radius), **kw)


def blook(center=None, radius=10, face='milo', **kw):
    return _post(S.basement_look(face=face, center=center, radius=radius), **kw)


def flap(g, words, end, rate=0.16, amp=0.7):
    """Mouth flap for a spoken line: words = onset times, end = last word end."""
    if g < words[0] or g > end:
        return 0.0
    w = max(c for c in words if c <= g)
    return amp * abs(math.sin(math.pi * (g - w) / rate))


def slam_to(q, k, style, side, hand, lo, up=(0.45, 5.4, 0.3), bend=24.0):
    """Like toon._slam, but the hand lands on an explicit world point `lo` (k 0 raised -> 1 on lo)."""
    k = max(0.0, k)
    kc = min(1.0, k)
    e = kc * kc
    q = dict(q)
    q['bend'] = float(q.get('bend', 0.0) or 0.0) + bend * e
    q['head_pitch'] = float(q.get('head_pitch', 0.0) or 0.0) + 14 * e
    sg = 1.0 if side == 'r' else -1.0
    hi = np.array(T._body_pt(style, q, sg * up[0], up[1], up[2]))
    lo = np.array(lo, float)
    q = T.reach(q, side, tuple(hi + (lo - hi) * e), style)
    q['hand_' + side] = hand
    return q


# ================================================================== S06  interrogation room
FED_POS = (1.75, 0.0, -2.35)         # standing over Milo's shoulder (screen right), both faces to the lens
FED_YAW = -15.0
FOLDER_LAND = (0.5, I['table_top'], -0.98)     # folder bottom centre after the slap (in front of Milo)
FOLDER_YAW = -4.0
FOLDER_TOP = I['table_top'] + 0.28
SLAP_IN = 3 * F                       # hand slam duration (ends ON the thud)
SLAP_HAND = (0.28, 0.36, 0.1)         # palm on the folder, relative to its bottom centre


def milo_i(**kw):
    q = {'pos': I['milo_seat'], 'yaw': 0.0, 'face': 'worried'}
    q.update(kw)
    q = T.sit(q, seat_y=I['seat_y'])
    q['hand_l'] = q['hand_r'] = None
    return q


def fed_slap(g):
    """Fed pose + folder matrix for the slap (b1)."""
    tt = g - CUE['fx_s06_thud']
    if tt < -SLAP_IN:
        k = 0.0 - 0.06 * smooth((tt + 0.36) / 0.25)        # wind-up: lifts a hair higher
    elif tt < 0:
        k = (tt + SLAP_IN) / SLAP_IN
    else:
        k = 1.0 - 0.08 * smooth((tt - 0.6) / 0.4)           # stays planted on the folder
    q = {'pos': FED_POS, 'yaw': FED_YAW, 'face': 'cold'}
    lo = add(FOLDER_LAND, SLAP_HAND)
    q = slam_to(q, k, FED, 'r', None, lo, up=(0.2, 5.5, 0.55), bend=26.0)
    if tt < 0:
        h = np.array(T.hand_world(FED, q, 'r'))
        fpos = (h[0] - SLAP_HAND[0], max(FOLDER_LAND[1], h[1] - SLAP_HAND[1]), h[2] - SLAP_HAND[2])
        tilt = 18 * (1 - clamp(k))
        M = trans(*fpos) @ rot_y(FOLDER_YAW) @ rot_x(-tilt)
    else:
        M = trans(*FOLDER_LAND) @ rot_y(FOLDER_YAW)
    return q, M


SLAP_CAM_POS = (0.8, 5.4, 6.8)
SLAP_FOV = 40.0
SLAP_AIM_PT = I['milo_head']
SLAP_AIM_XY = (340, 430)
SLAP_PUSH = 0.06


def _s06_a(g):
    """b1: 'Now the feds think a cartel wants you dead.' - folder SLAMMED on the table ON fx_s06_thud."""
    tc = g - CUT['S06'][0]
    tt = g - CUE['fx_s06_thud']
    qf, M = fed_slap(g)
    face = 'worried' if tt < 0 else 'shocked'
    qm = milo_i(face=face, blink=blink_at(tc, 2.7, 1.9))
    if tt > 0:
        qm['head_pitch'] = -5.0 * math.exp(-tt * 6) * math.cos(tt * 25)       # flinch
        qm['bend'] = qm.get('bend', 0.0) - 4.0 * math.exp(-tt * 5)
    c = aim(SLAP_CAM_POS, SLAP_AIM_PT, SLAP_FOV, SLAP_AIM_XY)
    c = zoom(c, SLAP_PUSH * smooth(tc / 1.9) + punch(tt, 3 * F, 0.12))
    c = shake_px(c, tt, 22, 0.3)
    items = S.interro_items(g) + T.avatar_items(MS, qm) + T.avatar_items(FED, qf) \
        + C.new_identity_folder(m=M, slap=1.0)
    ov = []
    if tt >= 0:
        # small, fast ground ring at the folder's near-right corner (away from Milo's face and the label);
        # (no white ring / star / paper slips over the label: it reads from the first frame)
        if tt < 0.2:
            ov.append(fx('shock', tt * 2.0, xy=pt_px(c, add(FOLDER_LAND, (0.75, 0.05, 0.5))), size=120, flat=0.35))
    fr = {'cam': c, 'items': items, **ilook(I['milo_seat'], 10), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MS, qm), 'fed': face_px(c, FED, qf),
                  'folder': pt_px(c, add(FOLDER_LAND, (0, 0.3, 0)), 1.0)}
    return fr


NERV_CAM_POS = (0.45, 4.4, 0.6)
NERV_FOV = 52.0
NERV_HXY = (530, 560)
NERV_PUSH = 0.07
GLANCE = (0.75, 0.05)               # pupils toward the fed (screen right / camera side)
GLANCES = ((0.12, 0.55), (0.95, 1.35))   # (start, end) s after s06_b2 of each sideways glance


def _s06_b(g):
    """b2: 'Way too deep to admit you forgot how to swallow' - nervous glances at the agent, GULP."""
    tb = g - CUE['s06_b2']
    tg = g - CUE['fx_s06_gulp']
    lk = 0.0
    for a, b in GLANCES:
        lk = max(lk, smooth((tb - a) / 0.08) * (1 - smooth((tb - b) / 0.08)))
    q = milo_i(face='nervous', look=(GLANCE[0] * lk, GLANCE[1] * lk), blink=blink_at(tb, 2.9, 2.0))
    q['head_yaw'] = 7.0 * lk
    if tg > -0.1:
        q['face'] = 'nervous'
        q['eyes_huge'] = clamp(snap(tg + 0.1, 3 * F, 0.25), 0, 1.25)
        q['mouth_clamp'] = clamp((tg + 0.1) / 0.06) * (1 - smooth((tg - 0.3) / 0.12))
        q['head_pitch'] = 6.0 * math.sin(math.pi * clamp((tg + 0.05) / 0.3))      # gulp dip
    c = aim(NERV_CAM_POS, I['milo_head'], NERV_FOV, NERV_HXY)
    c = zoom(c, NERV_PUSH * smooth(tb / 2.0) + punch(tg, 3 * F, 0.10))
    items = S.interro_items(g) + T.avatar_items(MS, q)
    ov = []
    if tb > 0.4:
        ov.append(fx('sweatdrops', tb - 0.4, xy=pt_px(c, add(T.head_top(MS, q), (-0.55, -0.35, 0.3))), size=90,
                     loop=True))
    if tg > 0:
        ov.append(fx('pop', tg, xy=pt_px(c, add(T.mouth_point(MS, q), (0.0, -0.55, 0.2))), size=90))
    fr = {'cam': c, 'items': items, **ilook(I['milo_seat'], 8), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MS, q)}
    return fr


# ---- b3: shrug, scribble with the giant pen
PAPER_POS = (-0.95, I['table_top'], -1.0)       # sheet left of the folder (screen left): Milo signs left-handed
PAPER_YAW = 168.0                               # signature line toward Milo
SCRIB_RATE = 7.0
SHRUG_IN = 4 * F
SHRUG_HOLD = 0.08


def milo_scribble(g):
    tb = g - CUE['s06_b3']
    ts = g - CUE['fx_s06_scribble']
    if ts < -SHRUG_HOLD:
        k = clamp(snap(tb, SHRUG_IN, 0.15), 0, 1.15)
        q = milo_i(face='worried', blink=0.0)
        q = T.shrug(q, k)
        q['head_pitch'] = -4.0 * k
        q['brow_up'] = 1.0
        return q, None
    a = 2 * math.pi * SCRIB_RATE * max(0.0, ts)
    q = milo_i(face='cold')
    e = smooth((ts + SHRUG_HOLD) / 0.1)
    q['bend'] = 12.0 * e
    q['head_pitch'] = 4.0 * e                    # face stays to the lens (eyes down at the paper)
    q['look'] = (0.0, -0.8 * e)
    q['head_yaw'] = 3.0 * math.sin(a * 0.5)
    sx = PAPER_POS[0] + 0.1 + 0.16 * math.sin(a)
    sz = PAPER_POS[2] - 0.3 + 0.05 * math.sin(2.13 * a)
    q = T.reach(q, 'l', (sx, PAPER_POS[1] + 0.28, sz), MS)
    q['hand_l'] = 'fist'
    q = T.reach(q, 'r', (0.15, FOLDER_TOP + 0.09, FOLDER_LAND[2] - 0.2), MS)
    q['hand_r'] = None
    return q, ts


SCR_CAM_POS = (-0.8, 6.6, 4.6)
SCR_FOV = 56.0
SCR_HXY = (560, 310)


def _s06_c(g):
    """b3a: 'so you sign' - stiff shrug, then furious scribbling with the giant pen."""
    tb = g - CUE['s06_b3']
    q, ts = milo_scribble(g)
    c = aim(SCR_CAM_POS, I['milo_head'], SCR_FOV, SCR_HXY)
    c = zoom(c, 0.05 * smooth(tb / 1.2) + (punch(ts, 3 * F, 0.06) if ts is not None else 0.0))
    sign = clamp(ts / 0.9) if ts is not None else 0.0
    items = S.interro_items(g) + T.avatar_items(MS, q) \
        + C.new_identity_folder(m=trans(*FOLDER_LAND) @ rot_y(FOLDER_YAW), slap=1.0) \
        + C.paper_sheet(m=trans(*PAPER_POS) @ rot_y(PAPER_YAW), sign=sign)
    ov = []
    if ts is not None:
        Mp = T.pen_frame(MS, q, 'l') @ trans(0, -0.5, 0)
        items += C.giant_pen(m=Mp)
        if ts > 0:
            ov.append(fx('speed', ts, dir='radial', xy=pt_px(c, C.pen_tip(Mp)), strength=0.3))
    fr = {'cam': c, 'items': items, **ilook(I['milo_seat'], 8), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MS, q), 'paper': pt_px(c, PAPER_POS, 0.5)}
    if ts is not None:
        fr['_dbg']['pen'] = pt_px(c, C.pen_tip(Mp), 1.8)
    return fr


# ---- b3b: STAMP insert
STAMP_CUT = CUE['fx_s06_stamp_peak'] - 5 * F
STAMP_IN = 3 * F
STAMP_AT = (FOLDER_LAND[0] + 0.3, FOLDER_TOP, FOLDER_LAND[2] + 0.18)   # APPROVED lands on the folder cover
STAMP_CAM_POS = (0.6, 7.0, 1.9)
STAMP_FOV = 40.0
STAMP_XY = (630, 640)


def fed_stamp(g):
    tp = g - CUE['fx_s06_stamp_peak']
    if tp < -STAMP_IN:
        k = 0.0
    elif tp < 0:
        k = (tp + STAMP_IN) / STAMP_IN
    else:
        k = 1.0 - 0.75 * smooth((tp - 0.03) / 0.12)          # bounces off: the mark is revealed
    q = {'pos': FED_POS, 'yaw': FED_YAW, 'face': 'cold'}
    lo = add(STAMP_AT, (0.0, 0.95 + 0.06, 0.0))               # stamp is 0.95 tall: fist above the rubber
    q = slam_to(q, k, FED, 'r', 'fist', lo, up=(0.35, 5.6, 0.9), bend=26.0)
    return q


def _s06_d(g):
    """b3b: '...Witness Protection' - STAMP ON fx_s06_stamp_peak, APPROVED held on the folder."""
    tp = g - CUE['fx_s06_stamp_peak']
    q = fed_stamp(g)
    c = aim(STAMP_CAM_POS, STAMP_AT, STAMP_FOV, STAMP_XY)
    c = zoom(c, punch(tp, 3 * F, 0.12))
    c = shake_px(c, tp, 24, 0.3)
    h = np.array(T.hand_world(FED, q, 'r'))
    Ms = trans(h[0], h[1] - 0.95 - 0.06, h[2]) @ rot_y(FED_YAW + FOLDER_YAW)
    items = S.interro_items(g) + T.avatar_items(FED, q) \
        + C.new_identity_folder(m=trans(*FOLDER_LAND) @ rot_y(FOLDER_YAW), slap=1.0) \
        + C.paper_sheet(m=trans(*PAPER_POS) @ rot_y(PAPER_YAW), sign=1.0) \
        + C.rubber_stamp(m=Ms, scale=1.0) \
        + C.stamp_mark(m=trans(*STAMP_AT) @ rot_y(FOLDER_YAW), scale=1.35, t=tp)
    ov = []
    if tp >= 0:
        ov.append(fx('pop', tp, xy=pt_px(c, STAMP_AT), size=260))
        ov.append(fx('shock', tp, xy=pt_px(c, STAMP_AT), size=300, flat=0.6))
    fr = {'cam': c, 'items': items, **ilook(STAMP_AT, 8), 'overlay': ov}
    fr['_dbg'] = {'approved': pt_px(c, STAMP_AT, 0.45), 'fist': pt_px(c, tuple(h), 0.5)}
    return fr


def s06(t, g):
    if g < CUE['s06_b2']:
        return _s06_a(g)
    if g < CUE['s06_b3']:
        return _s06_b(g)
    if g < STAMP_CUT:
        return _s06_c(g)
    return _s06_d(g)


# ================================================================== S07  Ohio basement
STILL_T = 0.6                       # frozen bulb sway for the dead-still establish


def chair_m(k, pos, yaw=0.0, piv=0.68):
    """Milo's wooden chair (the set's mesh) at any spot; k tips it back about its rear feet like S.chair_items."""
    k = clamp(k)
    ang = 82.0 * smooth(k)
    return trans(pos[0], 0.0, pos[2]) @ rot_y(yaw) @ trans(0, 0, -piv) @ rot_x(-ang) @ trans(0, 0, piv)


def room_b(t, chair_tip=None, drip_t=None, chair_pos=None, chair_yaw=0.0):
    """Basement set; chair_pos moves Milo's chair (S08 action cheat: closer to the handler and the lens)."""
    if chair_pos is None:
        items = S.basement_items(t, chair_tip=chair_tip, drip=False)
    else:
        items = list(S._basement_static()) + S._bulb_items(t) \
            + S._wrap(S._chair_static(), chair_m(chair_tip or 0.0, chair_pos, chair_yaw))
    return items + S.faucet_drip(t if drip_t is None else drip_t)


def milo_b(**kw):
    q = {'pos': B['chair'], 'yaw': 0.0, 'face': 'deadpan', 'mustache_big': True}
    q.update(kw)
    return T.chair_sit_plain(q, seat_y=B['seat_y'])


EST_CAM_POS = CAMS['establish']['pos']
EST_FOV = 48.0
EST_CAL_XY = (470, 420)               # OHIO calendar high; Milo's face then lands ~y 700


def _s07_a(g):
    """b1: 'Six months later.' - DEAD STILL establish: OHIO calendar, bulb, the chair with Milo."""
    q = milo_b()
    c = aim(EST_CAM_POS, B['calendar'], EST_FOV, EST_CAL_XY)
    items = room_b(STILL_T, drip_t=g) + T.avatar_items(MH, q)
    fr = {'cam': c, 'items': items, **blook(B['chair'], 12)}
    fr['_dbg'] = {'milo': face_px(c, MH, q), 'calendar': pt_px(c, B['calendar'], 1.5)}
    return fr


MUS_CAM = aim(CAMS['mustache_close']['pos'], B['milo_head'], 60.0, (520, 840))
MUS_PUSH = 0.03
MUS_TILT = -9.0
MUS_SLIP = -9.0                      # extra droop on "Ohio"


def _s07_b(g):
    """b2: 'New name, fake mustache, hiding in an Ohio basement' - the mustache, punch, it slips."""
    tb = g - CUE['s07_b2']
    tm = g - CUE['w_mustache']
    to = g - CUE['w_ohio']
    tilt = MUS_TILT + MUS_SLIP * clamp(snap(to, 3 * F, 0.4), 0, 1.4)
    lk = smooth((to + 0.1) / 0.12)
    q = milo_b(blink=blink_at(tb, 2.4, 1.6), mustache_tilt=tilt, look=(-0.2 * lk, 0.75 * lk))
    q['head_pitch'] = -1.5 * math.sin(2 * math.pi * tb / 3.0)
    if to > 0:
        q['head_pitch'] += -4.0 * clamp(snap(to, 3 * F, 0.3), 0, 1.3)
    c = MUS_CAM
    c = zoom(c, MUS_PUSH * smooth(tb / 2.8) + punch(tm, 3 * F, 0.08))
    items = room_b(g) + T.avatar_items(MH, q)
    ov = []
    if tm > 0:
        ov.append(fx('sparkle', tm, xy=pt_px(c, add(T.mouth_point(MH, q), (0.6, 0.0, 0.2))), size=110, n=3))
    fr = {'cam': c, 'items': items, **blook(B['chair'], 8), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MH, q), 'calendar': pt_px(c, B['calendar'], 1.5)}
    return fr


GLASS_IN = 0.55                      # set_down k 0 -> 1 over this, ending ON fx_s07_clink
GS_CUT = CUE['w_water'] - 0.38          # 'glass': cut to the box-level close
GS_CAM_POS = (799.2, 4.4, 6.0)         # C1: handler medium (glass in his hand at the chest)
GS_FOV = 40.0
GS_HXY = (470, 400)
GS2_CAM_POS = (799.3, 3.3, 3.0)      # C2: box level, the glass lands big
GS2_FOV = 42.0
GS2_XY = (500, 720)


def handler_set(g):
    tc = g - CUE['fx_s07_clink']
    k = smooth((tc + GLASS_IN) / GLASS_IN)
    q = {'pos': B['handler_spot'], 'yaw': B['handler_spot_yaw'], 'face': 'deadpan'}
    q = T.set_down(q, k, B['glass_spot'], style=HD)
    return q, k


def glass_items(g, q=None):
    tc = g - CUE['fx_s07_clink']
    if q is not None and tc < 0:
        M = T.hand_upright(HD, q, 'r') @ trans(0, -0.2, 0)
        return C.water_glass(m=M), M
    M = trans(*B['glass_spot'])
    return C.water_glass(m=M, t=tc), M


def box_items():
    return []          # the cardboard-box table is part of basement_items


def _s07_c(g):
    """b3: 'Your handler sets down a glass of water.' - glass on the box ON fx_s07_clink."""
    tb = g - CUE['s07_b3']
    tc = g - CUE['fx_s07_clink']
    qh, k = handler_set(g)
    qm = milo_b(look=(-0.6, -0.3), blink=blink_at(tb, 2.6, 0.4))
    gl, M = glass_items(g, qh)
    if g < GS_CUT:
        hh = T.head_center(HD, {'pos': B['handler_spot'], 'yaw': B['handler_spot_yaw']})
        c = aim(GS_CAM_POS, hh, GS_FOV, GS_HXY)
        c = zoom(c, 0.05 * smooth(tb / 0.8))
    else:
        c = aim(GS2_CAM_POS, add(B['glass_spot'], (0, 0.3, 0)), GS2_FOV, GS2_XY)
        c = zoom(c, 0.04 * smooth((g - GS_CUT) / 0.8) + punch(tc, 3 * F, 0.08))
        c = shake_px(c, tc, 6, 0.15)
    items = room_b(g) + T.avatar_items(MH, qm) + T.avatar_items(HD, qh) + gl
    ov = []
    if tc > 0:
        ov.append(fx('sparkle', tc, xy=pt_px(c, add(B['glass_spot'], (0, 0.5, 0))), size=90, n=3))
    fr = {'cam': c, 'items': items, **blook(B['box'], 10, face='handler'), 'overlay': ov}
    fr['_dbg'] = {'handler': face_px(c, HD, qh), 'glass': pt_px(c, tuple(M[:3, 3]), 0.6)}
    return fr


def s07(t, g):
    if g < CUE['s07_b2']:
        return _s07_a(g)
    if g < CUE['s07_b3']:
        return _s07_b(g)
    return _s07_c(g)


# ================================================================== S08
HANDLER_IDLE = B['handler_spot']


def handler_idle(**kw):
    q = {'pos': HANDLER_IDLE, 'yaw': B['handler_spot_yaw'], 'face': 'deadpan'}
    q.update(kw)
    return q


STARE_CAM_POS = (796.6, 2.4, 1.4)    # low, just past the box corner: the glass is a big foreground prop
STARE_FOV = 76.0
STARE_HXY = (560, 560)                # the 45% point Milo's head -> glass lands here
STARE_MID = tuple(np.array(B['milo_head']) * 0.55 + (np.array(B['glass_spot']) + np.array((0, 0.3, 0))) * 0.45)
STARE_LOOK = (0.75, -0.45)            # pupils down-left at the glass
STARE_YAW = -40.0                     # face turned toward the glass (camera-left)


def _s08_a(g):
    """b1: 'You don't even drink it' - Milo stares at the glass (big, foreground), inhales slightly."""
    tc = g - CUT['S08'][0]
    tin = g - (CUE['s08_b2'] - 0.35)
    q = milo_b(face='deadpan', look=STARE_LOOK)
    q['head_yaw'] = STARE_YAW
    q['head_pitch'] = 10.0 - 6.0 * smooth(tin / 0.3)
    q['bend'] = -3.0 * smooth(tin / 0.3)
    c = aim(STARE_CAM_POS, STARE_MID, STARE_FOV, STARE_HXY)
    c = zoom(c, 0.03 * smooth(tc / 0.9))
    items = room_b(g) + T.avatar_items(MH, q) + C.water_glass(m=trans(*B['glass_spot']))
    fr = {'cam': c, 'items': items, **blook(B['chair'], 8), 'overlay': []}
    fr['_dbg'] = {'milo': face_px(c, MH, q), 'glass': pt_px(c, add(B['glass_spot'], (0, 0.3, 0)), 0.6)}
    return fr


CHOKE_CAM_POS = CAMS['choke_close']['pos']
CHOKE_FOV = 54.0
CHOKE_HXY = (520, 640)
TEAR_FLOOR = 0.0


def milo_choke(g, base=None, amp=1.0):
    q = dict(base if base is not None else milo_b(), **T.choke_face(1.0, 'worried'))
    q['mustache_big'] = True
    return T.apply_vibrate(q, g, amp)


def choke_fx(q, g, t0, c, style=MH, floor=TEAR_FLOOR, tears=True, marks=True, speed=5.5):
    tt = g - t0
    out = []
    if tears:
        out += C.tears_spray(tt, T.eye_points(style, q), speed=speed, floor=floor, size=0.16, fwd=T.face_forward(style, q))
    if marks:
        hc = T.head_center(style, q)
        out += C.strain_marks(hc, tt, size=0.95, cam=c['pos'], gap=110)
        out += C.purple_steam(T.head_top(style, q), tt, size=0.8, k=clamp(tt / 0.2))
    return out


def _s08_b(g):
    """b2: 'you just choke on your spit again' - INSTANT purple ON fx_s08_wheeze (same keyframe as S02)."""
    tb = g - CUE['s08_b2']
    tw = g - CUE['fx_s08_wheeze']
    if tw < 0:
        q = milo_b(face='worried', look=STARE_LOOK)
        q['head_pitch'] = 1.0 - 4.0 * smooth(tb / 0.25)
        q['eyes_huge'] = 0.0
    else:
        q = milo_choke(g)
    c = aim(CHOKE_CAM_POS, B['milo_head'], CHOKE_FOV, CHOKE_HXY)
    c = zoom(c, punch(tw, 3 * F, 0.16) + 0.04 * smooth(tw / 1.0))
    c = shake_px(c, tw, 16, 0.35)
    items = room_b(g) + T.avatar_items(MH, q)
    ov = []
    if tw >= 0:
        items += choke_fx(q, g, CUE['fx_s08_wheeze'], c)
        items += C.vibrate_lines(add(T.head_center(MH, q), (0, -1.9, 0)), tw, height=1.6, width=1.15, cam=c['pos'])
        ov.append(fx('flash', tw, color=(170, 60, 200), alpha=0.35))
    fr = {'cam': c, 'items': items, **blook(B['chair'], 8), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MH, q)}
    return fr


# ---- b3-b4: kick, crouch, aim at the faucet
# Layout (top view): the chair stays at B['chair'] and tips back ON the kick; the handler dives to the far side of
# the rusty sink (behind it, facing the lens) and aims both pistols at the faucet in front of him.  For the final
# setup Milo is cheated onto the floor in front of the junk boxes (slid off the toppled chair), upright, so his
# purple face reads >= 220 px beside the handler.
KICK_T = 'fx_s08_chair'
KICK_POS = (802.6, 0.0, -1.9)         # handler beside the chair (stepped over from the box during the choke)
KICK_YAW = -75.0
TIP_DUR = 0.35                        # chair tip duration from the kick
DIVE_T0 = 0.10                        # s after the kick the dive starts
DIVE_DUR = 0.40                       # lands in the crouch (before fx_s08_cock)
DIVE_LIFT = 0.9
CROUCH_POS = (803.6, 0.0, -4.1)       # beside the sink, faucet in front-right of him: his face + both guns read from the lens
AIM_PITCH = 0.0
DEEP = 0.6                            # extra crouch depth (knees bend further) so his head sits lower in frame
CHIN_TUCK = 40.0
MILO_CURL = 30.0
TIP_BACK = 0.68                       # the set chair's pivot (back feet)
MILO_FLOOR = (802.85, 0.0, -0.9)       # final: slid off the toppled chair, sitting on the floor against the junk box (cheat)
MILO_FLOOR_YAW = 12.0


def tip_k(g):
    return clamp((g - CUE[KICK_T]) / TIP_DUR)


def milo_tipped(g):
    kc = tip_k(g)
    ang = 82.0 * smooth(kc)
    q = dict(milo_b(), **T.choke_face(1.0, 'worried'))
    q = T.tipped_back(q, ang / 90.0, seat_y=B['seat_y'], back=TIP_BACK, style=MH)
    up = smooth((g - CUE[KICK_T] - TIP_DUR) / 0.2)
    q['head_pitch'] = 14 * kc + (CHIN_TUCK - 14) * up
    q['bend'] = MILO_CURL * up
    return T.apply_vibrate(q, g, 0.8)


def milo_floor(g):
    q = dict({'pos': MILO_FLOOR, 'yaw': MILO_FLOOR_YAW, 'mustache_big': True}, **T.choke_face(1.0, 'worried'))
    q = T.sit(q, 0.3)
    q.update(knee_l=12, knee_r=6, leg_l=(78, 10), leg_r=(82, -4), bend=-14, head_pitch=-2,
             arm_l=(20, 40), arm_r=(30, 46), elbow_l=60, elbow_r=50, hand_l=None, hand_r=None)
    return T.apply_vibrate(q, g, 0.7)


def aim_yaw_to(pos, target):
    d = np.array(target) - np.array(pos)
    return math.degrees(math.atan2(d[0], d[2]))


def handler_action(g, face='cold'):
    tk = g - CUE[KICK_T]
    if tk < DIVE_T0:
        q = {'pos': KICK_POS, 'yaw': KICK_YAW, 'face': face}
        a = smooth((tk + 0.2) / 0.12) * (1 - smooth((tk - 0.0) / 0.06)) if tk > -0.2 else 0.0   # knee up
        kk = clamp(snap(tk + 2 * F, 2 * F, 0.2), 0, 1.2) if tk > -2 * F else 0.0              # kick out
        q.update(leg_r=(-10 * a + 85 * kk, 0), knee_r=70 * a * (1 - min(kk, 1)) + 4 * kk, bend=4 * a - 10 * kk,
                 arm_l=(20 * kk, 35), arm_r=(-25 * kk, 35))
        return q
    u = clamp((tk - DIVE_T0) / DIVE_DUR)
    e = smooth(u)
    pos = lerp(KICK_POS, CROUCH_POS, e)
    fy = aim_yaw_to(CROUCH_POS, B['faucet'])
    yaw = lerp(KICK_YAW, fy, smooth(u * 3.0))        # spins toward the sink first: the dive leans away from Milo
    kc = clamp(snap(tk - DIVE_T0 - DIVE_DUR * 0.55, 4 * F, 0.15), 0, 1.15)
    q = {'pos': pos, 'yaw': yaw, 'face': face, 'lift': DIVE_LIFT * math.sin(math.pi * u)}
    if u < 1:
        q['pitch'] = 25.0 * math.sin(math.pi * u)        # diving forward
    q = T.tactical_crouch(q, aim_yaw=fy - yaw, aim_pitch=AIM_PITCH, style=HD, k=clamp(kc))
    d = DEEP * clamp(kc)
    q['knee_l'] = q['knee_l'] + 30 * d
    q['knee_r'] = q['knee_r'] + 22 * d
    q['leg_l'] = (q['leg_l'][0] + 18 * d, q['leg_l'][1])
    q['leg_r'] = (q['leg_r'][0] + 14 * d, q['leg_r'][1])
    if kc > 1:
        q['bend'] = q.get('bend', 0.0) + 8 * (kc - 1) / 0.15
    return q


def pistols(q):
    Ml, Mr = T.pistol_frames(HD, q)
    return C.pistol(Ml, scale=1.3) + C.pistol(Mr, scale=1.3), (Ml, Mr)


def action_frame(g, c, face='cold', mouth=None, final=False, tears=True):
    kc = tip_k(g)
    if final:
        qm = milo_floor(g)
    else:
        qm = milo_tipped(g) if g >= CUE[KICK_T] else milo_choke(g)
    qh = handler_action(g, face)
    if mouth is not None:
        qh['mouth_open'] = mouth
    items = room_b(g, chair_tip=kc) + T.avatar_items(MH, qm) + T.avatar_items(HD, qh)
    items += choke_fx(qm, g, CUE['fx_s08_wheeze'], c, marks=False, tears=tears, speed=3.0 if final else 5.5)
    items += C.purple_steam(T.head_top(MH, qm), g - CUE['fx_s08_wheeze'], size=0.7)
    if g - CUE[KICK_T] >= DIVE_T0 + DIVE_DUR * 0.5:
        gi, _ = pistols(qh)
        items += gi
    items += C.water_glass(m=trans(*B['glass_spot']))
    return items, qm, qh


ACT_CAM_POS = (803.2, 6.4, 8.6)
ACT_FOV = 54.0
ACT_AIM_PT = (801.6, 2.4, -1.6)          # on the kick ...
ACT_AIM_PT2 = (802.9, 2.6, -2.6)         # ... pans with the dive to the crouch + faucet
ACT_AIM_XY = (500, 860)


def _s08_c(g):
    """b3: 'Your handler pulls a gun' - chair kicked back ON fx_s08_chair, dive, tactical crouch, cock ON fx_s08_cock."""
    tk = g - CUE[KICK_T]
    tg = g - CUE['fx_s08_cock']
    c = aim(ACT_CAM_POS, lerp(ACT_AIM_PT, ACT_AIM_PT2, smooth((tk - DIVE_T0) / 0.45)), ACT_FOV, ACT_AIM_XY)
    c = zoom(c, punch(tg, 3 * F, 0.14))
    c = shake_px(c, tk, 18, 0.3)
    items, qm, qh = action_frame(g, c)
    ov = []
    if tk >= TIP_DUR:
        ov.append(fx('dust', tk - TIP_DUR, xy=pt_px(c, add(B['chair'], (0, 0, -2.5))), size=220))
    if tg >= 0:
        _, (Ml, Mr) = pistols(qh)
        for M in (Ml, Mr):
            ov.append(fx('pop', tg, xy=pt_px(c, C.muzzle_point(M, 1.3)), size=80))
    fr = {'cam': c, 'items': items, **blook(CROUCH_POS, 14, face='milo'), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MH, qm), 'handler': face_px(c, HD, qh), 'faucet': pt_px(c, B['faucet'], 0.6)}
    return fr


SINK_CUT = CUE['w_gun'] + 0.10
SINK_CAM_POS = (802.2, 4.6, 1.4)
SINK_FOV = 40.0
SINK_XY = (640, 700)


def _s08_d(g):
    """b3b: '...on the sink' - insert: the dripping faucet with both barrels aimed at it."""
    ts = g - SINK_CUT
    c = aim(SINK_CAM_POS, B['faucet'], SINK_FOV, SINK_XY)
    c = zoom(c, 0.08 * smooth(ts / 0.6) + punch(g - CUE['w_gun'] - 0.4, 3 * F, 0.08))
    items, qm, qh = action_frame(g, c, final=True, tears=False)   # Milo is off-screen: no stray tear cubes over the drip
    fr = {'cam': c, 'items': items, **blook(B['sink'], 8, face='milo'), 'overlay': []}
    _, (Ml, Mr) = pistols(qh)
    fr['_dbg'] = {'faucet': pt_px(c, B['faucet'], 0.6), 'muzzle': pt_px(c, C.muzzle_point(Mr, 1.3), 0.2),
                  'handler': face_px(c, HD, qh)}
    return fr


FIN_CAM_POS = (803.8, 3.7, 7.8)
FIN_FOV = 37.0
FIN_AIM_XY = (540, 560)               # the mean of Milo's face, the handler's face and the faucet lands here
_FIN_AIM = []
WORDS_B4 = ('s08_b4', 'w_found', 'w_us')


def fin_aim_pt():
    if not _FIN_AIM:
        g = CUE['freeze']
        a = np.array(T.head_center(MH, milo_floor(g)))
        b = np.array(T.head_center(HD, handler_action(g)))
        _FIN_AIM.append(tuple((a + b + np.array(B['faucet'])) / 3))
    return _FIN_AIM[0]


def _s08_e(g):
    """b4: '"They found us."' - FINAL: handler aiming at the faucet, purple Milo behind. Held from freeze."""
    g = min(g, CUE['freeze'])
    c = aim(FIN_CAM_POS, fin_aim_pt(), FIN_FOV, FIN_AIM_XY)
    m = flap(g, [CUE[w] for w in WORDS_B4], CUE['freeze'] - 0.04)
    items, qm, qh = action_frame(g, c, face='cold', mouth=m, final=True)
    fr = {'cam': c, 'items': items, **blook(CROUCH_POS, 12, face='milo'), 'overlay': []}
    fr['_dbg'] = {'milo': face_px(c, MH, qm), 'handler': face_px(c, HD, qh), 'faucet': pt_px(c, B['faucet'], 0.6)}
    return fr


def s08(t, g):
    if g < CUE['s08_b2']:
        return _s08_a(g)
    if g < CUE['s08_b3']:
        return _s08_b(g)
    if g < SINK_CUT:
        return _s08_c(g)
    if g < CUE['s08_b4']:
        return _s08_d(g)
    return _s08_e(g)


SHOTS = {'S06': s06, 'S07': s07, 'S08': s08}
