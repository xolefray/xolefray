"""shots_c.py - ACT C, S05-S06: load-bearing (inspector, sticker, rent notice, final zoom).
Owner: ANIMATOR C.  Pure functions of (t, g); every sync point comes from timing.CUE / CUT.
Every camera / placement is a module-level constant so the director can nudge a frame.  fr['_dbg'] = probe data.

State carried in from Act B: living room tilted TILT deg (held), ceiling hole open, Milo milo_biz brace_up at
beam_spot, concrete feet, 4 bolts seated through the spike into the beam; neighbour on the toilet (phone), landlord
near the door.

Setups
    S05 A  cut              3/4 two-shot (re-aimed inspector_two): inspector cocks the tiny mallet, taps the spike
                            ON fx_s05_ping_peak: ring waves + spike vibration, Milo blank
    S05 B  SLAP_CUT         frontal close on Milo: inspector's palm winds up from screen right and slaps the green
                            APPROVED sticker on ON fx_s05_slap_peak (pop, shake, zoom punch); eyes above it after
    S05 C  s05_b3           two-shot again: clipboard CLICK (star) + nod; Milo deadpan
    S05 D  s05_b4           wide full body: concrete feet + bolted hair, neighbour + inspector, slow push
    S06 A  cut / brass      close: proud ^ ^ eyes above the sticker on the brass toot, tiny pop
    S06 B  s06_b2           medium: landlord holds the red RENT INCREASE notice, slides it in ON fx_s06_slide
    S06 C  PULL_CUT         final_pull wide: landlord struts out of the door, neighbour on the toilet by the couch
    S06 D  s06_b3           slow eased zoom to END onto the deadpan eyes above the sticker, bolts up into the beam
"""
import math

import numpy as np

from timing import CUT, CUE, FPS, END
from engine import project, trans, rot_x, rot_y, rot_z, scale_m
import toon as T
import props_hr as HR
import props_leg as PL
import set_apt as S

F = 1.0 / FPS
MB = 'milo_biz'
IN = 'inspector'
LL = 'landlord'
NB = 'neighbor'
A = S.APT

TILT = 2.5                       # building shift held from S04
TIP_Y = S.APT['beam_underside_y'] + 0.15   # the rig's spike is shorter than the set's stand-in: stretch it up into the beam
HOLE = 1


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
    if isinstance(a, (tuple, list, np.ndarray)):
        return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))
    return a + (b - a) * k


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def snap(t, dur=4 * F, amt=0.12):
    """0 -> 1 in `dur` with a small overshoot, then settles."""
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


def tw(p):
    """World point after the room tilt (actors are drawn through tilt_items)."""
    M = S.tilt_m(TILT)
    return tuple(float(v) for v in (np.asarray(M) @ np.r_[np.asarray(p, float)[:3], 1.0])[:3])


def face_px(c, style, pose):
    """(x, y, size): head centre on screen + head height along the head's own up axis (tilted room)."""
    M, size = T.part_matrices(style, pose)['head']
    M = np.asarray(S.tilt_m(TILT)) @ np.array(M)
    hc = M[:3, 3]
    up = M[:3, 1] / (np.linalg.norm(M[:3, 1]) + 1e-9)
    k = 0.5 * float(size[1])
    p = project(c, tuple(hc))
    a = project(c, tuple(hc + up * k))
    b = project(c, tuple(hc - up * k))
    return (round(p[0]), round(p[1]), round(math.hypot(a[0] - b[0], a[1] - b[1])))


def facing(c, style, pose):
    """100 * cos(face direction vs direction to the lens): >= 70 reads."""
    hc = np.array(tw(T.head_center(style, pose)))
    v = np.array(c['pos']) - hc
    v /= np.linalg.norm(v)
    return (round(100 * float(np.dot(np.array(T.face_forward(style, pose)), v))), 0)


def pt_px(c, xyz, size_units=0.0):
    xyz = tw(xyz)
    p = project(c, xyz)
    if size_units:
        q = project(c, add(xyz, (0, size_units, 0)))
        return (round(p[0]), round(p[1]), round(abs(p[1] - q[1])))
    return (round(p[0]), round(p[1]))


def fx(name, t, **kw):
    d = {'kind': 'fx', 'name': name, 't': float(t)}
    d.update(kw)
    return d


def key_from(c, side=0.35):
    r, u, d = _axes(c)
    f = (np.array(c['target'], float) - np.array(c['pos'], float)) / d
    v = f * 0.75 + r * side - np.array([0.0, 1.0, 0.0])
    return tuple(v / np.linalg.norm(v))


def llook(g, c, center=None, radius=16, amb=1.0, key=1.0, bloom=0.1, vig=0.3):
    lk = S.living_look(g, center=center if center is not None else A['beam_spot'], radius=radius)
    lk = {k: (dict(v) if isinstance(v, dict) else v) for k, v in lk.items()}
    lk['light'].update(dir=key_from(c), ambient=lk['light']['ambient'] * amb, key=lk['light']['key'] * key)
    lk['post'].update(bloom=bloom, vignette=vig)
    return lk


# ================================================================== the cast in the room
MILO_POS = A['beam_spot']
BOLT_K = (5.0, 5.0, 5.0, 5.0)        # all seated long ago (no pops)
BOLT_YS = (0.34, 0.52, 0.7, 0.88)       # spread along the (stretched) spike
BOLT_SCALE = 0.6                     # heads smaller so the spike reads between them
NB_TOILET = A['toilet_spot']
NB_YAW = 15.0
INSP_POS = (1.55, 0.0, 0.95)          # beside Milo, front-right, so both faces read from the front-right
INSP_YAW = -35.0
INSP_POS_S06 = (4.3, 0.0, -1.6)       # S06: back-right by the TV, ticking his clipboard
INSP_YAW_S06 = -30.0
LL_DOOR = (4.6, 0.0, -3.2)            # S05: hovering by the door
LL_DOOR_YAW = -140.0
LL_SLIDE = (-1.25, 0.0, 0.6)          # S06 b2: at Milo's pocket side (screen left), turned to Milo + lens
LL_SLIDE_YAW = 40.0
LL_PATH = [(-1.25, 0.0, 0.6), (-1.0, 0.0, -1.6), (2.85, 0.0, -3.6), (2.85, 0.0, -8.0)]
LL_SPEED = 2.6                        # world units / s along the path (smug brisk strut)


def milo_pose(g, face='blank', sticker=True, **kw):
    q = T.brace_up({'pos': MILO_POS, 'yaw': 0.0, 'face': face, 'cowlick': 1, 'concrete_feet': True,
                    'blink': blink_at(g, 3.3, 0.7)}, 1.0)
    if sticker:
        q['sticker'] = True
    q.update(kw)
    st0 = dict(q, cowlick_stretch=1.0)
    b = T.cowlick_frame(MB, st0, 0.0)[:3, 3]
    tip = T.cowlick_tip(MB, st0)
    q['cowlick_stretch'] = (TIP_Y - b[1]) / max(1e-3, tip[1] - b[1])   # tip embedded in the beam (bolted)
    return q


def milo_items(q, bolt_q=None):
    """Milo + the 4 bolts (bolt frame from bolt_q so a vibrating spike leaves the bolts in the beam)."""
    bq = bolt_q if bolt_q is not None else q
    L = T.cowlick_len(MB, bq)
    return T.avatar_items(MB, q) + HR.bolts(BOLT_K, T.cowlick_frame(MB, bq, 0.0), h=L, scale=BOLT_SCALE, ys=BOLT_YS)


def neighbor_items(g):
    q = T.toilet_sit({'pos': (NB_TOILET[0], 0.0, NB_TOILET[2] + 0.2), 'yaw': NB_YAW, 'sweat': 1, 'sweat_t': g,
                      'blink': blink_at(g, 2.3, 1.4)}, seat_y=HR.TOILET_SEAT, t=g)
    return (HR.toilet(NB_TOILET, NB_YAW) + T.avatar_items(NB, q)
            + PL.smartphone(m=T.phone2_frame(NB, q), content='feed', scroll=g * 0.4)), q


def inspector_pose(g, pos=INSP_POS, yaw=INSP_YAW, **kw):
    q = {'pos': pos, 'yaw': yaw, 'face': 'deadpan', 'blink': blink_at(g, 2.9, 0.3)}
    q.update(kw)
    return q


def mallet_items(q):
    return HR.mallet(m=T.mallet_frame(IN, q) @ rot_y(-90) @ scale_m(T.MALLET_L / 0.68))


def landlord_path(d):
    """Point + heading along LL_PATH at distance d."""
    for a, b in zip(LL_PATH[:-1], LL_PATH[1:]):
        seg = math.hypot(b[0] - a[0], b[2] - a[2])
        if d <= seg:
            k = d / seg
            return lerp(a, b, k), math.degrees(math.atan2(b[0] - a[0], b[2] - a[2]))
        d -= seg
    a, b = LL_PATH[-2], LL_PATH[-1]
    return b, math.degrees(math.atan2(b[0] - a[0], b[2] - a[2]))


def room(g, c, door=0.0):
    return S.living_items(g, c, tilt=TILT, hole=HOLE, door=door)


def frame_out(c, g, actors, dbg, ov=(), center=None, **lk):
    return {'cam': c, 'items': room(g, c, lk.pop('door', 0.0)) + S.tilt_items(actors, TILT),
            **llook(g, c, center=center, **lk), 'overlay': list(ov), '_dbg': dbg}


# ================================================================== S05
# ---- A: mallet tap (two-shot, 3/4 from the front-right)
TAP_U = 0.32                           # where on the spike the mallet lands
CAM_5A_POS = (2.8, 4.7, 10.6)
CAM_5A_FOV = 34.0
CAM_5A_PT = (0.0, 4.7, -0.15)          # Milo's head
CAM_5A_XY = (330, 760)
CAM_5A_PUSH = 0.06
TAP_COCK = 0.30                         # s before the ping the cocked hand pulls back further (anticipation)


def tap_target(qm):
    C = T.cowlick_frame(MB, qm, TAP_U)
    hx, hz = T.cowlick_width(MB, qm, TAP_U)
    return tuple(C[:3, 3] + C[:3, 2] * hz * 0.6 + C[:3, 0] * hx * 0.9)


def _s05_a(g):
    tc = g - CUT['S05'][0]
    tp = g - CUE['fx_s05_ping_peak']
    qb = milo_pose(g, sticker=False)
    qm = dict(qb, cowlick_bend=HR.ring_shake(tp, amp=4.0, hz=22.0))
    if tp > 0:
        qm['blink'] = 0.0
    tgt = tap_target(qb)
    if tp < -TAP_COCK:
        k = 0.15 * smooth((tc) / 0.35)
    elif tp < 0:
        u = (tp + TAP_COCK) / TAP_COCK
        k = 0.15 - 0.15 * smooth(u / 0.6) if u < 0.6 else ((u - 0.6) / 0.4) ** 2
    else:
        k = 1.0 - 0.35 * smooth(tp / 0.25)           # bounces off the ringing spike
    qi = T.mallet_tap(inspector_pose(g, head_pitch=-10.0, look=(-0.4, 0.5)), k, target=tgt)
    c = aim(CAM_5A_POS, CAM_5A_PT, CAM_5A_FOV, CAM_5A_XY)
    c = zoom(c, CAM_5A_PUSH * smooth(tc / 1.7) + punch(tp, 3 * F, 0.08))
    c = shake_px(c, tp, 8, 0.35, freq=24)
    actors = milo_items(qm, qb) + T.avatar_items(IN, qi) + mallet_items(qi)
    ov = []
    items_fx = []
    if tp >= 0:
        items_fx = HR.ring_waves(tp, tw(tgt), size=0.55, cam=c)
        ov.append(fx('pop', tp, xy=pt_px(c, tgt), size=70))
    dbg = {'milo': face_px(c, MB, qb), 'insp': face_px(c, IN, qi), 'tip': pt_px(c, T.cowlick_tip(MB, qb)),
           'feet': pt_px(c, MILO_POS), 'fwdM': facing(c, MB, qb), 'fwdI': facing(c, IN, qi)}
    fr = frame_out(c, g, actors, dbg, ov)
    fr['items'] += items_fx
    return fr


# ---- B: the slap (frontal close on Milo; palm from screen right)
SLAP_LEAD = 0.30                        # the close starts this long before the slap peak (wind-up on screen)
CAM_5B_POS = (-2.6, 5.0, 7.9)
CAM_5B_FOV = 33.0
CAM_5B_XY = (400, 720)                  # Milo's head centre on screen
CAM_5B_PUSH = 0.05
SLAP_DUR = 4 * F


def _s05_b(g):
    tb = g - (CUE['fx_s05_slap_peak'] - SLAP_LEAD)
    tp = g - CUE['fx_s05_slap_peak']
    on = tp >= 0
    qm = milo_pose(g, sticker=on, look=(0.3, 0.0) if not on else (0.0, 0.0))
    if on:
        qm['blink'] = 0.0 if tp < 0.6 else blink_at(tp, 3.0, 2.2)
        qm['squash'] = 1.0 - 0.06 * math.exp(-tp * 12) * math.cos(tp * 40)
        qm['head_roll'] = 0.0
    hc = T.head_center(MB, qm)
    nose = T.mouth_point(MB, qm, out=0.12)
    if tp < -SLAP_DUR:
        k = 0.0
    elif tp < 0:
        k = (tp + SLAP_DUR) / SLAP_DUR
    else:
        k = 1.0 - smooth((tp - 0.25) / 0.3)           # palm hangs on it a beat, then pulls away
    qi = T.slap_sticker(inspector_pose(g, head_pitch=-6.0), k, target=nose)
    c = aim(CAM_5B_POS, tw(hc), CAM_5B_FOV, CAM_5B_XY)
    c = zoom(c, CAM_5B_PUSH * smooth(tb / 1.8) + punch(tp, 3 * F, 0.12))
    c = shake_px(c, tp, 16, 0.3)
    actors = milo_items(qm) + T.avatar_items(IN, qi)
    ov = []
    if on:
        ov.append(fx('pop', tp, xy=pt_px(c, add(nose, (0.45, 0.1, 0.2))), size=130))
        ov.append(fx('flash', tp * 2.5, color=(190, 255, 190), alpha=0.35))
    dbg = {'milo': face_px(c, MB, qm), 'tip': pt_px(c, T.cowlick_tip(MB, qm)), 'nose': pt_px(c, nose),
           'insp': face_px(c, IN, qi), 'fwdM': facing(c, MB, qm)}
    return frame_out(c, g, actors, dbg, ov, key=1.1)


# ---- C: clipboard click + nod (two-shot)
CLICK_AT = 0.95                         # s after s05_b3: on "legally"/"load" stress
CAM_5C_POS = (2.6, 4.6, 11.2)
CAM_5C_FOV = 33.0
CAM_5C_PT = (0.0, 4.7, -0.15)
CAM_5C_XY = (330, 770)
CAM_5C_PUSH = 0.05


def _s05_c(g):
    tb = g - CUE['s05_b3']
    tk = tb - CLICK_AT
    qm = milo_pose(g)
    nod = 0.0
    if tk > 0:
        nod = 12.0 * math.sin(clamp(tk / 0.45) * math.pi) * (1.0 if tk < 0.45 else 0.0)
    lift = 1.0
    qi = inspector_pose(g, head_pitch=4.0 + nod, look=(0.3, 0.0))
    # clipboard up at the chest, pen hand (right) clicking the clip
    qi = T._hr_clip_arm(qi, IN)
    qi = T.reach(qi, 'l', T._body_pt(IN, qi, -0.1, 3.05 + 0.95 * lift, 0.6), IN)
    qi['hand_l'] = 'fist'
    CB = T.clipboard_frame(IN, qi)
    clip_pt = CB[:3, 3] + CB[:3, 1] * 0.31 + CB[:3, 2] * 0.05
    qi = T.reach(qi, 'r', tuple(clip_pt + CB[:3, 2] * (0.06 + 0.12 * (1 - smooth(tk / 0.08)) if tk < 0.3 else 0.1)), IN)
    qi['hand_r'] = 'fist'
    c = aim(CAM_5C_POS, CAM_5C_PT, CAM_5C_FOV, CAM_5C_XY)
    c = zoom(c, CAM_5C_PUSH * smooth(tb / 1.74))
    board = HR.clipboard(m=T.clipboard_frame(IN, qi) @ trans(0, 0, 0.03) @ scale_m(0.55),
                         t_click=tk if tk >= 0 else None)
    actors = milo_items(qm) + T.avatar_items(IN, qi) + board
    ov = []
    if tk >= 0:
        ov.append(fx('pop', tk, xy=pt_px(c, add(clip_pt, (0.4, -0.15, 0.0))), size=60))
    dbg = {'milo': face_px(c, MB, qm), 'insp': face_px(c, IN, qi), 'tip': pt_px(c, T.cowlick_tip(MB, qm)),
           'board': pt_px(c, tuple(CB[:3, 3]), 0.66), 'fwdM': facing(c, MB, qm), 'fwdI': facing(c, IN, qi)}
    return frame_out(c, g, actors, dbg, ov)


# ---- D: wide, stuck (concrete feet + bolted hair), slow push
CAM_5D_POS = (-0.6, 4.0, 16.5)
CAM_5D_FOV = 45.0
CAM_5D_PT = (-0.4, 3.4, 0.0)
CAM_5D_XY = (570, 860)
CAM_5D_PUSH = 0.07


def _s05_d(g):
    tb = g - CUE['s05_b4']
    qm = milo_pose(g)
    nb, qn = neighbor_items(g)
    qi = inspector_pose(g, look=(-0.3, 0.0))
    qi = T._hr_clip_arm(qi, IN)
    ql = {'pos': LL_DOOR, 'yaw': LL_DOOR_YAW, 'face': 'smug', 'blink': blink_at(g, 3.4, 2.0)}
    c = aim(CAM_5D_POS, CAM_5D_PT, CAM_5D_FOV, CAM_5D_XY)
    c = zoom(c, CAM_5D_PUSH * smooth(tb / 1.9))
    actors = milo_items(qm) + nb + T.avatar_items(IN, qi) + T.avatar_items(LL, ql)
    dbg = {'milo': face_px(c, MB, qm), 'nb': face_px(c, NB, qn), 'insp': face_px(c, IN, qi),
           'tip': pt_px(c, T.cowlick_tip(MB, qm)), 'feet': pt_px(c, MILO_POS)}
    return frame_out(c, g, actors, dbg, center=(0.0, 0.0, 0.5), radius=20)


def s05(t, g):
    if g < CUE['fx_s05_slap_peak'] - SLAP_LEAD:
        return _s05_a(g)
    if g < CUE['s05_b3']:
        return _s05_b(g)
    if g < CUE['s05_b4']:
        return _s05_c(g)
    return _s05_d(g)


# ================================================================== S06
# ---- A: proud eyes on the brass toot
CAM_6A_POS = (-0.7, 4.6, 8.6)
CAM_6A_FOV = 33.0
CAM_6A_XY = (540, 800)
CAM_6A_PUSH = 0.05
PROUD_HOLD = 0.95                        # s after the toot the eyes go back to blank


def _s06_a(g):
    tc = g - CUT['S06'][0]
    tb = g - CUE['fx_s06_brass']
    proud = 0.0 <= tb < PROUD_HOLD
    qm = milo_pose(g, face='proud' if proud else 'blank')
    if proud:
        qm['blink'] = 0.0
        qm['head_pitch'] = qm.get('head_pitch', 0.0) - 5.0 * snap(tb, 3 * F, 0.3)
    elif tb >= PROUD_HOLD:
        qm['blink'] = 1.0 if tb - PROUD_HOLD < 0.08 else 0.0
    hc = T.head_center(MB, milo_pose(g))
    c = aim(CAM_6A_POS, tw(hc), CAM_6A_FOV, CAM_6A_XY)
    c = zoom(c, CAM_6A_PUSH * smooth(tc / 1.5) + punch(tb, 3 * F, 0.06))
    ov = []
    if tb >= 0:
        ov.append(fx('pop', tb, xy=pt_px(c, add(hc, (0.75, 0.55, 0.0))), size=80))
        ov.append(fx('sparkle', tb, xy=pt_px(c, add(hc, (-0.7, 0.5, 0.0))), size=70))
    dbg = {'milo': face_px(c, MB, qm), 'tip': pt_px(c, T.cowlick_tip(MB, qm)), 'fwdM': facing(c, MB, qm)}
    return frame_out(c, g, milo_items(qm), dbg, ov, key=1.1)


# ---- B: landlord slides the RENT INCREASE notice into the pocket
CAM_6B_POS = (-0.6, 4.3, 10.6)
CAM_6B_FOV = 41.0
CAM_6B_PT = (0.0, 4.7, -0.15)
CAM_6B_XY = (700, 730)
CAM_6B_PUSH = 0.07
LL_IN = 0.35                             # s: landlord sidles in from screen left at the cut
SLIDE_DUR = 0.25
NOTICE_K0 = 0.5                          # held notice starts this far into the slide (clear of the face)
SHIRT = T.HAIR[MB]['shirt']
LEAVE_AT = 0.2                          # s after the slide is done he turns to go
NOTICE_SIDE = 0.27                       # he pinches the notice by its outer edge (text stays clear)


def notice_k(g):
    return NOTICE_K0 + (1 - NOTICE_K0) * clamp((g - CUE['fx_s06_slide']) / SLIDE_DUR) ** 2


def notice_items(k, PF):
    return HR.rent_notice(k, pocket_world=PF, tilt=8.0, pocket_color=SHIRT)


def notice_center_off(k):
    return 0.9 * (1 - ease_out(k)) + 0.05


def _s06_b(g):
    tb = g - CUE['s06_b2']
    ts = g - CUE['fx_s06_slide']
    qm = milo_pose(g, look=(-0.35, -0.2) if ts > 0 else (-0.2, 0.0))
    PF = T.pocket_frame(MB, qm)
    pw = PF[:3, 3]
    k = notice_k(g)
    tl = ts - SLIDE_DUR - LEAVE_AT
    if tl < 0:
        x0 = add(LL_SLIDE, (-1.2 * (1 - ease_out(tb / LL_IN)), 0, 0))
        ql = {'pos': x0, 'yaw': LL_SLIDE_YAW, 'face': 'smug', 'blink': blink_at(g, 3.4, 2.0), 'head_pitch': -6.0}
        if tb < LL_IN:
            ql = T.walk_out(ql, tb, 1.0)
        hold = k < 1.0 or ts < SLIDE_DUR + 0.12
        if hold:
            tgt = pw - PF[:3, 0] * NOTICE_SIDE + PF[:3, 1] * (notice_center_off(k) - 0.06) + PF[:3, 2] * 0.04
            ql = T.pocket_slide(ql, 1.0, target=tuple(tgt))
    else:
        d = LL_SPEED * tl
        p, hd = landlord_path(d)
        ql = T.walk_out({'pos': p, 'yaw': hd, 'face': 'smug', 'blink': 0.0}, tl, 1.3)
    c = aim(CAM_6B_POS, CAM_6B_PT, CAM_6B_FOV, CAM_6B_XY)
    c = zoom(c, CAM_6B_PUSH * smooth(tb / 1.0) + punch(ts - SLIDE_DUR * 0.8, 3 * F, 0.05))
    note = notice_items(k, PF)
    actors = milo_items(qm) + T.avatar_items(LL, ql) + note
    ov = []
    if ts >= SLIDE_DUR * 0.8:
        ov.append(fx('pop', ts - SLIDE_DUR * 0.8, xy=pt_px(c, tuple(pw + PF[:3, 1] * 0.3)), size=70))
    dbg = {'milo': face_px(c, MB, qm), 'll': face_px(c, LL, ql), 'notice': pt_px(c, tuple(pw + PF[:3, 1] * notice_center_off(k)), 0.66),
           'tip': pt_px(c, T.cowlick_tip(MB, qm)), 'fwdM': facing(c, MB, qm), 'fwdL': facing(c, LL, ql)}
    return frame_out(c, g, actors, dbg, ov)


# ---- C: final_pull wide (landlord struts out the door)
PULL_CUT_AFTER = 0.12                    # s after fx_s06_slide (+SLIDE_DUR) -> cut to the wide
LL_CHEAT = 4.8                           # world units the landlord gains across the cut (he's already at the door)
CAM_6C_POS = (1.0, 4.3, 22.5)
CAM_6C_FOV = 36.0
CAM_6C_PT = (-0.4, 3.0, 0.0)
CAM_6C_XY = (520, 690)
CAM_6C_PULL = 0.06


def pull_cut():
    return CUE['fx_s06_slide'] + SLIDE_DUR + PULL_CUT_AFTER


def _s06_c(g):
    tc = g - pull_cut()
    ts = g - CUE['fx_s06_slide']
    qm = milo_pose(g)
    PF = T.pocket_frame(MB, qm)
    tl = ts - SLIDE_DUR - LEAVE_AT
    p, hd = landlord_path(LL_SPEED * tl + LL_CHEAT)
    ql = T.walk_out({'pos': p, 'yaw': hd, 'face': 'smug', 'blink': 0.0}, tl, 1.3)
    nb, qn = neighbor_items(g)
    c = aim(CAM_6C_POS, CAM_6C_PT, CAM_6C_FOV, CAM_6C_XY)
    c = zoom(c, -CAM_6C_PULL * smooth(tc / 0.8))
    actors = milo_items(qm) + notice_items(1.0, PF) + nb + T.avatar_items(LL, ql)   # inspector has left (was half-cut at the edge)
    dbg = {'milo': face_px(c, MB, qm), 'nb': face_px(c, NB, qn), 'll': face_px(c, LL, ql),
           'tip': pt_px(c, T.cowlick_tip(MB, qm)), 'feet': pt_px(c, MILO_POS)}
    return frame_out(c, g, actors, dbg, center=(0.0, 0.0, 0.5), radius=22, door=1.0)


# ---- D: slow zoom to END onto the eyes above the sticker
CAM_6D_POS0 = (0.0, 3.6, 10.0)           # start: whole spike + bolts + beam, face ~300 px
CAM_6D_FOV0 = 30.0
CAM_6D_XY0 = (530, 700)
CAM_6D_POS1 = (0.0, 2.2, 7.0)           # end: eyes high, face >= 500 px, spike + bolts up to the top edge
CAM_6D_FOV1 = 22.0
CAM_6D_XY1 = (535, 610)
BLINK_6D = 0.95                          # one slow deadpan blink (s after s06_b3), before the hold


def _s06_d(g):
    tb = g - CUE['s06_b3']
    dur = END - CUE['s06_b3']
    u = clamp(tb / dur)
    e = 1 - (1 - u) ** 2.2                   # eased: slows into the final frame
    qm = milo_pose(g)
    bt = tb - BLINK_6D
    qm['blink'] = math.sin(math.pi * bt / 0.26) if 0 <= bt < 0.26 else 0.0
    hc = T.head_center(MB, qm)
    c = aim(lerp(CAM_6D_POS0, CAM_6D_POS1, e), tw(hc), lerp(CAM_6D_FOV0, CAM_6D_FOV1, e),
            lerp(CAM_6D_XY0, CAM_6D_XY1, e))
    PF = T.pocket_frame(MB, qm)
    actors = milo_items(qm) + notice_items(1.0, PF)
    dbg = {'milo': face_px(c, MB, qm), 'tip': pt_px(c, T.cowlick_tip(MB, qm)),
           'bolt0': pt_px(c, tuple(T.cowlick_frame(MB, qm, BOLT_YS[0] * T.cowlick_len(MB, qm)/ max(1e-6, T.cowlick_len(MB, qm)))[:3, 3])), 'fwdM': facing(c, MB, qm)}
    return frame_out(c, g, actors, dbg, key=1.05)


def s06(t, g):
    if g < CUE['s06_b2']:
        return _s06_a(g)
    if g < pull_cut():
        return _s06_b(g)
    if g < CUE['s06_b3']:
        return _s06_c(g)
    return _s06_d(g)


SHOTS = {'S05': s05, 'S06': s06}
