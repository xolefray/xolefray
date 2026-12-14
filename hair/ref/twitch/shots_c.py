"""shots_c.py - ACT C, S06-S08: the stop + the biker.
Owner: ANIMATOR C.  Pure functions of (t, g); every sync point comes from timing.CUE / CUT.
Every camera / placement is a module-level constant so the director can nudge a frame.  fr['_dbg'] = probe data.

Milo = 'milo_tired', seated at the head of the table, EYEPATCH on the rig-LEFT eye (screen-left) throughout.

Setups
    S06 A  cut          wall map lights region by region (map_k 0->1 from fx_s06_map, Toronto ON w_toronto + punch)
    S06 B  s06_b2       chug medium: bottle up, drains + crumples ON fx_s06_glug (patch jolts on a 2.8 Hz rhythm)
    S06 C  s06_b3       pelican low close: head back, banana gone ON fx_s06_gulp
    S06 D  s06_b4       face close: patch still jolting until w_stops, then face snaps 'flat', DEAD STILL to the cut
    S07 A  cut          goons_wide: 40 identical goons leaning in with suitcases / clubs, dead still, micro push-in
    S07 B  s07_b2       nervous ECU: / \\ brows, mouth opening slowly toward "confess" (fx_s07_throat)
    S08 A  cut          doors_wide: the doors EXPLODE inward ON fx_s08_door_peak (shake + flash), biker kick silhouette
    S08 B  peak+0.6 s   medium on the biker marching in with roses, blush glowing
    S08 C  s08_b2       right eye ECU: ONE sharp twitch ON tw_15 (arrow + click ring)
    S08 D  s08_b3       final two-shot: biker grin_wide ON fx_s08_sax + roses + blush, Milo nervous with the right eye
                        stuck mid-twitch (arrow lit) -> FINAL FREEZE at CUE['freeze']
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project, trans, rot_y
import toon as T
import props_tw as TW
import set_mafia as S

F = 1.0 / FPS
MT = 'milo_tired'
BK = 'biker'
WH = S.WAREHOUSE
CAMS = S.CAMS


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
    M, size = T.part_matrices(style, pose)['head']
    hc = (float(M[0][3]), float(M[1][3]), float(M[2][3]))
    k = 0.5 * float(size[1])
    p = project(c, hc)
    a = project(c, (hc[0], hc[1] + k, hc[2]))
    b = project(c, (hc[0], hc[1] - k, hc[2]))
    return (round(p[0]), round(p[1]), round(abs(a[1] - b[1])))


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


def look(center, radius=12, daylight=0.0, face='head', bloom=None, vig=None, amb=1.0):
    lk = S.warehouse_look(center=center, radius=radius, daylight=daylight, face=face)
    post = dict(lk['post'])
    if bloom is not None:
        post['bloom'] = bloom
    if vig is not None:
        post['vignette'] = vig
    lk['post'] = post
    lk['light'] = dict(lk['light'], ambient=lk['light']['ambient'] * amb)
    return lk


# ================================================================== Milo at the head of the table
def milo_base(**kw):
    q = {'pos': WH['head_seat'], 'yaw': WH['head_yaw'], 'eyepatch': True, 'face': 'deadpan'}
    q.update(kw)
    return T.boss_sit(q, seat_y=WH['seat_y'], table_y=WH['table_top'], style=MT)


# 2.8 Hz patch rhythm in S06 b1-b4 (no clicks in the mix here; the patch + arrow keep "blinking")
RHY_HZ = 2.8
RHY0 = 0.12                       # first tick after s06_b1


def rhythm_ticks():
    out = []
    i = 0
    while True:
        tk = CUE['s06_b1'] + RHY0 + i / RHY_HZ
        if tk >= CUE['w_stops'] - 0.05:
            return out
        out.append(tk)
        i += 1


RHY = rhythm_ticks()


def _last_tick(g, ticks):
    past = [c for c in ticks if c - 2 * F <= g]
    return past[-1] if past else None


def patch_twitch(q, g, ticks, jolt=4.0):
    """Drive the covered left eye's squish (the patch jumps with it) + a little head jolt."""
    q = dict(q)
    q['eye_l_squish'] = T.twitch_k(g, ticks)
    q['head_pitch'] = float(q.get('head_pitch', 0.0) or 0.0) + T.twitch_jolt(g, ticks, amp=jolt)
    return q


def arrow_items(st, q, g, ticks, side='l', size=0.5, gap=0.42):
    c = _last_tick(g, ticks)
    if c is None:
        return []
    p = T.blinker_point(st, q, side, gap=gap)
    return TW.blinker_cue(p, g - c, size=size, dir=-1 if side == 'l' else 1)


DUST_K = 0.3                       # director note: door dust + daylight shaft about halved (no white-out)
SHAFT_K = 0.5


def _calm_doors(items):
    out = []
    for it in items:
        tk = it.get('tex_key')
        if it.get('kind') == 'mesh' and it.get('color') == (236, 222, 200) and it.get('alpha') is not None:
            it = dict(it, alpha=it['alpha'] * DUST_K)
        elif it.get('kind') == 'quad' and isinstance(tk, tuple) and tk and tk[0] == 'mshaft' and tk[1] != 'crack':
            it = dict(it, alpha=it.get('alpha', 1.0) * SHAFT_K)
        elif it.get('kind') == 'quad' and tk == ('sl_glow', (255, 246, 220)) and it.get('size', (0,))[0] >= 10:
            it = dict(it, alpha=it.get('alpha', 1.0) * SHAFT_K)
        out.append(it)
    return out


def room(g, map_k=1.0, doors=None, motes=True):
    items = S.warehouse_items(g, doors=doors, map_k=map_k, motes=motes)
    return _calm_doors(items) if doors is not None else items


_SEATED = {}


def seated_mobsters(still=False):
    """20 LOD mobsters in the side chairs, leaning in toward the head of the table (cached; dead still)."""
    if 'items' not in _SEATED:
        out = []
        for i, (p, yaw) in enumerate(WH['side_seats']):
            st = T.MOBSTERS[(i * 3 + 1) % 4]
            hy = SEAT_HEADYAW if yaw > 0 else -SEAT_HEADYAW
            q = T.sit({'pos': p, 'yaw': yaw, 'face': 'deadpan'}, seat_y=WH['seat_y'])
            q.update(bend=14, head_yaw=hy, head_pitch=-8)
            out += T.crowd_items(st, q)
        _SEATED['items'] = out
    return _SEATED['items']


SEAT_HEADYAW = 40.0                # seated mobsters turn their heads toward Milo


# ================================================================== S06
MAP_DUR = 2.09                     # map_k 0 -> 1 over this, from fx_s06_map: Toronto (0.74-0.84) lands on w_toronto
MAP_CAM = CAMS['map']
MAP_AIM_END = 0.35                 # how far the aim drifts toward Toronto by the end
MAP_PUSH = 0.10                    # slow push over the beat
MAP_PUNCH = 0.14                   # zoom punch on "Toronto"


def _s06_a(g):
    """b1: 'Ten minutes later you own three states and Toronto.' - the map lights up region by region."""
    tc = g - CUT['S06'][0]
    mk = S.map_k_at(g, CUE['fx_s06_map'], MAP_DUR)
    tor = S.map_point(*S.TORONTO)
    tgt = lerp(MAP_CAM['target'], tor, MAP_AIM_END * smooth(tc / 2.4))
    c = cam(MAP_CAM['pos'], tgt, MAP_CAM['fov'])
    c = zoom(c, MAP_PUSH * smooth(tc / 2.5) + punch(g - CUE['w_toronto'], 4 * F, MAP_PUNCH))
    c = shake_px(c, g - CUE['w_toronto'], 8, 0.25)
    items = room(g, map_k=mk)          # Milo sits below frame here (his head would only peek at the bottom edge)
    ov = []
    tt = g - CUE['w_toronto']
    if tt > 0:
        ov.append(fx('sparkle', tt, xy=pt_px(c, tor), size=150, n=5))
    fr = {'cam': c, 'items': items, **look(WH['head_seat'], 18), 'overlay': ov}
    fr['_dbg'] = {'toronto': pt_px(c, tor, 1.0)}
    return fr


CHUG_CAM_POS = (-3.0, 4.9, -6.2)   # closer than CAMS['chug']: face big, bottle above
CHUG_FOV = 42.0
CHUG_HXY = (580, 800)
CHUG_DRAIN = 0.42                  # s to drain after the glug


def _chug_pose(g):
    tb = g - CUE['s06_b2']
    tg = g - CUE['fx_s06_glug']
    k = smooth(tb / (CUE['fx_s06_glug'] - CUE['s06_b2'] - 2 * F))
    face = 'deadpan' if tg < -3 * F else 'eyes_shut'
    q = milo_base(face=face)
    q = patch_twitch(q, g, RHY)
    if tg > 0:      # gulping bobs
        q['head_pitch'] = q['head_pitch'] + 3.0 * abs(math.sin(2 * math.pi * 3.2 * tg))
    q = T.chug(q, k, MT)
    return q, k


_CHUG_AIM = []


def _s06_b(g):
    """b2: 'You finally chug water' - the bottle goes up, drains and crumples ON fx_s06_glug."""
    q, k = _chug_pose(g)
    if not _CHUG_AIM:
        _CHUG_AIM.append(T.head_center(MT, milo_base()))
    tg = g - CUE['fx_s06_glug']
    c = aim(CHUG_CAM_POS, _CHUG_AIM[0], CHUG_FOV, CHUG_HXY)
    c = zoom(c, 0.04 * smooth((g - CUE['s06_b2']) / 1.0) + punch(tg, 4 * F, 0.10))
    c = shake_px(c, tg, 6, 0.2)
    lv = 1.0 - smooth(tg / CHUG_DRAIN) if tg > 0 else 1.0
    sq = smooth((tg - 0.05) / (CHUG_DRAIN + 0.05)) if tg > 0 else 0.0
    M = T.bottle_frame(MT, q, k)
    items = room(g) + T.avatar_items(MT, q) + TW.water_bottle(m=M, level=lv, squish=sq) + arrow_items(MT, q, g, RHY)
    fr = {'cam': c, 'items': items, **look(WH['head_seat'], 10)}
    fr['_dbg'] = {'milo': face_px(c, MT, q), 'bottle': pt_px(c, tuple(M[:3, 3]), 0.9)}
    return fr


PEL_CAM_POS = (-1.2, 5.6, -6.2)
PEL_K = 0.72                       # head back ~47 deg: face still turned up toward the lens
PEL_FOV = 44.0
PEL_HXY = (560, 760)
PEL_IN = 4 * F                     # head snaps back over this
SWALLOW_PRE = 0.16                 # banana starts sliding in this long before the gulp


def _pel_pose(g):
    tb = g - CUE['s06_b3']
    tg = g - CUE['fx_s06_gulp']
    k = clamp(snap(tb, PEL_IN, 0.08), 0, 1.08)
    q = milo_base(face='gulp')
    q['mouth'] = 1.0 if tg < 0.05 else lerp(1.0, 0.35, smooth((tg - 0.05) / 0.12))
    q = patch_twitch(q, g, RHY)
    q = T.pelican(q, PEL_K * min(k, 1.0), MT)
    q['head_pitch'] -= 6 * (k - min(k, 1.0)) / 0.08
    return q


_PEL_AIM = []


def _s06_c(g):
    """b3: 'and eat a banana' - head back like a pelican, the banana disappears ON fx_s06_gulp."""
    q = _pel_pose(g)
    if not _PEL_AIM:
        _PEL_AIM.append(T.head_center(MT, _pel_pose(CUE['fx_s06_gulp'] - 0.1)))
    tg = g - CUE['fx_s06_gulp']
    c = aim(PEL_CAM_POS, _PEL_AIM[0], PEL_FOV, PEL_HXY)
    c = zoom(c, punch(tg, 4 * F, 0.12))
    c = shake_px(c, tg, 10, 0.22)
    sk = clamp((tg + SWALLOW_PRE) / SWALLOW_PRE) if tg > -SWALLOW_PRE else 0.0
    mouth = T.mouth_point(MT, q)
    items = room(g) + T.avatar_items(MT, q) + TW.banana_swallow(mouth, sk, T.face_forward(MT, q)) \
        + arrow_items(MT, q, g, RHY)
    ov = []
    fr = {'cam': c, 'items': items, **look(WH['head_seat'], 10), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MT, q), 'mouth': pt_px(c, mouth, 0.5)}
    return fr


FLAT_CAM_POS = (0.25, 4.25, -6.6)
FLAT_FOV = 40.0
FLAT_HXY = (530, 640)
FLAT_T = 0.5                       # fixed room time (motes don't drift: dead still)


_FLAT_AIM = []


def _s06_d(g):
    """b4: 'The twitch stops. Dead silence.' - the patch jolts one last time, ON w_stops the face snaps flat;
    then NOTHING moves until the cut."""
    stopped = g >= CUE['w_stops']
    if not _FLAT_AIM:
        _FLAT_AIM.append(T.head_center(MT, milo_base()))
    if stopped:
        q = milo_base(face='flat')
        arrows = []
    else:
        q = patch_twitch(milo_base(face='deadpan'), g, RHY)
        arrows = arrow_items(MT, q, g, RHY)
    c = aim(FLAT_CAM_POS, _FLAT_AIM[0], FLAT_FOV, FLAT_HXY)
    items = room(FLAT_T, motes=False) + T.avatar_items(MT, q) + arrows
    fr = {'cam': c, 'items': items, **look(WH['head_seat'], 10)}
    fr['_dbg'] = {'milo': face_px(c, MT, q)}
    return fr


def s06(t, g):
    if g < CUE['s06_b2']:
        return _s06_a(g)
    if g < CUE['s06_b3']:
        return _s06_b(g)
    if g < CUE['s06_b4']:
        return _s06_c(g)
    return _s06_d(g)


# ================================================================== S07
GOONS_CAM = {'pos': (-1.0, 6.0, -10.8), 'target': (6.0, 1.5, 3.0), 'fov': 56.0}   # Milo's POV across the right-hand rows
GOONS_PUSH = 0.05                  # micro push-in over the beat
GOON_T = 0.0                       # stare_lean breathing frozen (dead still)
SUIT_COLS = [(40, 40, 46), (120, 30, 34), (52, 60, 80)]
SUIT_SCALE = 0.9
_GOONS = {}


def goon_items():
    """40 standing goons (LOD), each leaning toward Milo with an oversized suitcase or a golf club. Cached."""
    if 'items' not in _GOONS:
        out, heads = [], []
        for i, (p, yaw) in enumerate(WH['goons']):
            st = T.MOBSTERS[i % 4]
            prop = 'club' if (i // 2) % 2 else 'suitcase'
            q = T.stare_lean({'pos': p, 'yaw': yaw, 'face': 'deadpan', 'lod': True}, prop, st, GOON_T)
            out += T.crowd_items(st, q)
            if prop == 'club':
                out += TW.golf_club(m=T.grip_frame(st, q) @ np.diag([1.0, -1.0, -1.0, 1.0]))
            else:
                h = T.hand_world(st, q, 'r')

                out += TW.big_suitcase(m=trans(h[0], h[1] - 2.5 * SUIT_SCALE, h[2]) @ rot_y(yaw + 90),
                                       scale=SUIT_SCALE, color=SUIT_COLS[i % 3], handle_up=0.0)
            heads.append((st, q))
        _GOONS['items'] = out
        _GOONS['heads'] = heads
    return _GOONS['items']


def _s07_a(g):
    """b1: 'Forty armed mobsters stare at you.' - dead still, micro push-in."""
    tc = g - CUT['S07'][0]
    c = zoom(GOONS_CAM, GOONS_PUSH * smooth(tc / (CUE['s07_b2'] - CUT['S07'][0])))
    items = room(FLAT_T, motes=False) + seated_mobsters() + goon_items()
    fr = {'cam': c, 'items': items, **look((0, 0, 3), 24, face='doors')}
    hs = sorted((face_px(c, st, q) for st, q in _GOONS['heads']), key=lambda v: -v[2])
    fr['_dbg'] = {'goon_big': hs[0], 'goon_mid': hs[len(hs) // 2], 'goon_small': hs[-1]}
    return fr


NERV_CAM = CAMS['nervous_ecu']
NERV_PUSH = 0.08


def _s07_b(g):
    """b2: 'You open your mouth to confess' - nervous / \\ brows, the mouth opens slowly."""
    tb = g - CUE['s07_b2']
    tt = g - CUE['fx_s07_throat']
    m = 0.08 + 0.3 * smooth(tb / (CUE['fx_s07_throat'] - CUE['s07_b2']))
    if tt > 0:
        m += 0.35 * smooth(tt / 0.5)
    q = milo_base(face='nervous', mouth_open=m, blink=blink_at(tb, 2.6, 2.2))
    if tt > 0:
        q['head_pitch'] = q.get('head_pitch', 0.0) + 2.0 * math.sin(math.pi * clamp(tt / 0.25))   # throat gulp dip
    c = zoom(NERV_CAM, NERV_PUSH * smooth(tb / 1.8))
    items = room(FLAT_T, motes=False) + T.avatar_items(MT, q)
    ov = []
    if tb > 0.3:
        ov.append(fx('sweat', tb - 0.3, xy=pt_px(c, add(T.head_top(MT, q), (0.55, -0.4, 0.3))), size=110,
                     loop=True))
    fr = {'cam': c, 'items': items, **look(WH['head_seat'], 8), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MT, q)}
    return fr


def s07(t, g):
    if g < CUE['s07_b2']:
        return _s07_a(g)
    return _s07_b(g)


# ================================================================== S08
KICK = 'fx_s08_door_peak'
BACKLIT_K = 0.5
DOORS_CAM = {'pos': (0.0, 6.4, 2.0), 'target': (0.0, 3.6, 21.0), 'fov': 50.0}   # straight down the room
BIKER_KICK_Z = 22.3                # biker just outside the doorway on the kick
BIKER_WALK_T0 = 0.15               # s after the kick he starts marching in
BIKER_SPEED = 3.0                  # units / s
BIKER_STOP_Z = 16.2
MARCH_CUT = 0.9                    # s after the kick: cut to the biker medium
MARCH_CAM_POS = (0.9, 6.4, 9.0)
MARCH_FOV = 40.0
MARCH_HXY = (520, 560)
MARCH_DAY = 0.35


def biker_z(g):
    tk = g - CUE[KICK]
    w = max(0.0, tk - BIKER_WALK_T0)
    return max(BIKER_STOP_Z, BIKER_KICK_Z - BIKER_SPEED * w)


def biker_pose(g, face='coy', grin=False):
    tk = g - CUE[KICK]
    z = biker_z(g)
    q = {'pos': (0.0, 0.0, z), 'yaw': 180.0, 'face': face, 'blush': 1.0, 'blush_glow': 0.6}
    walking = tk > BIKER_WALK_T0 and z > BIKER_STOP_Z + 1e-3
    if tk < BIKER_WALK_T0:          # the kick: right leg out, settling back
        kk = 1.0 - smooth((tk - 0.08) / 0.25) if tk > -0.1 else 0.0
        kk = kk if tk > -0.1 else 0.0
        if -0.1 < tk < 0:
            kk = smooth((tk + 0.1) / 0.1)
        q.update(leg_r=(80 * kk, 0), knee_r=10, bend=-8 * kk)
    elif walking:
        q = T.walk(q, tk - BIKER_WALK_T0, speed=1.5, amp=1.0)
    q = T.hold_roses(q, BK)
    return q


def roses_items(q, t):
    a, b = np.array(T.hand_world(BK, q, 'l')), np.array(T.hand_world(BK, q, 'r'))
    M = T.hand_upright(BK, q, 'r')
    M = np.array(M)
    M[:3, 3] = (a + b) / 2
    return TW.roses_bouquet(m=M, scale=1.35, t=t)


GLOW_K = 0.55                      # blush hearts + glow strength (kept low: no glow wash on the face)


def _biker_fin_all(q, g):
    h = T.head_center(BK, q)
    fwd = np.array(T.face_forward(BK, q))
    return T.avatar_items(BK, q) + fin_roses(q, g) + TW.blush_glow(add(h, fwd * 0.9), g, size=1.1, k=GLOW_K)


def _biker_all(q, g):
    h = T.head_center(BK, q)
    fwd = np.array(T.face_forward(BK, q))
    return T.avatar_items(BK, q) + roses_items(q, g) + TW.blush_glow(add(h, fwd * 0.9), g, size=1.1, k=GLOW_K)


def _s08_a(g):
    """b1a: 'when the biker kicks the door down' - the doors explode inward ON fx_s08_door_peak."""
    tk = g - CUE[KICK]
    tkick = CUE[KICK]
    dk = S.doors_k(g, tkick)
    c = shake_px(DOORS_CAM, tk, 26, 0.45)
    c = zoom(c, punch(tk, 3 * F, 0.12))
    items = room(g, doors=tkick if tk >= 0 else None) + seated_mobsters() + goon_items() + T.avatar_items(MT, milo_base(face='nervous'))
    q = None
    if tk > -0.12:
        q = biker_pose(g)
        items += tint(_biker_all(q, g), BACKLIT_K)     # backlit by the doorway: reads as a dark silhouette
    ov = []
    if tk >= 0:
        ov.append(fx('flash', tk, alpha=0.7))
    fr = {'cam': c, 'items': items, **look((0, 0, 10), 26, daylight=dk * SHAFT_K, face='doors'), 'overlay': ov}
    fr['_dbg'] = {'doors': pt_px(c, (0, 3.9, WH['doors'][2]))}
    if q is not None:
        fr['_dbg']['biker'] = face_px(c, BK, q)
    return fr


_MARCH_AIM = []


def _s08_b(g):
    """b1b: '... holding roses' - the biker marches in, blush glowing, bouquet up."""
    tk = g - CUE[KICK]
    q = biker_pose(g)
    if not _MARCH_AIM:
        _MARCH_AIM.append(T.head_center(BK, biker_pose(CUE[KICK] + MARCH_CUT)))
    c = aim(MARCH_CAM_POS, _MARCH_AIM[0], MARCH_FOV, MARCH_HXY)
    c = zoom(c, punch(g - CUE['w_roses'], 4 * F, 0.10))
    items = room(g, doors=CUE[KICK]) + goon_items() + _biker_all(q, g)
    ov = []
    tr = g - CUE['w_roses']
    if tr > 0:
        ov.append(fx('sparkle', tr, xy=pt_px(c, add(T.hand_world(BK, q, 'r'), (0, 1.6, 0))), size=120, n=4))
    fr = {'cam': c, 'items': items, **look(T.head_center(BK, q), 12, daylight=MARCH_DAY, face='doors',
                                          bloom=0.08, vig=0.5, amb=0.8), 'overlay': ov}
    fr['_dbg'] = {'biker': face_px(c, BK, q),
                  'roses': pt_px(c, add(T.hand_world(BK, q, 'r'), (0, 1.2, 0)), 1.5)}
    return fr


EYE_DIST = 4.0
EYE_FOV = 30.0
EYE_TOWARD = (0.12, 0.02, 1.0)
EYE_HXY = (400, 680)


_EYE_AIM = []


def _s08_c(g):
    """b2: 'Your right eye twitches.' - one sharp squish ON tw_15, arrow + click ring."""
    tw = [CUE['tw_15']]
    td = g - CUE['tw_15']
    q = milo_base(face='nervous', mouth_open=0.25)
    q['eye_r_squish'] = T.twitch_k(g, tw)
    q['head_pitch'] = q.get('head_pitch', 0.0) + T.twitch_jolt(g, tw, amp=5)
    if not _EYE_AIM:
        _EYE_AIM.append(T.eye_world(MT, milo_base(face='nervous', mouth_open=0.25), 'r'))
    e = _EYE_AIM[0]
    tw_dir = np.array(EYE_TOWARD) / np.linalg.norm(EYE_TOWARD)
    c = aim(add(e, tw_dir * EYE_DIST), e, EYE_FOV, EYE_HXY)
    c = zoom(c, 0.05 * smooth((g - CUE['s08_b2']) / 0.5) + punch(td, 3 * F, 0.08))
    c = shake_px(c, td, 10, 0.18)
    bp = T.blinker_point(MT, q, 'r')
    items = room(FLAT_T, doors=CUE[KICK], motes=False) + T.avatar_items(MT, q) \
        + TW.blinker_cue(bp, td, size=0.5, dir=1) \
        + (TW.click_ring(T.eye_world(MT, q, 'r', out=0.05), td + 0.06, size=0.55, cam=c['pos']) if td >= 0 else [])
    fr = {'cam': c, 'items': items, **look(WH['head_seat'], 8, daylight=1.0)}
    fr['_dbg'] = {'milo': face_px(c, MT, q), 'eye': pt_px(c, T.eye_world(MT, q, 'r'), 0.3),
                  'arrow': pt_px(c, bp, 0.5)}
    return fr


FIN_CAM_POS = (0.4, 5.8, -1.0)
FIN_FOV = 30.0
FIN_AIM_XY = (500, 600)            # the midpoint between the two heads lands here
BIKER_FIN = (2.1, -0.8, -13.2)   # sunk 0.8 (feet hidden behind the table) so the faces pair up
BIKER_FIN_YAW = WH['biker_final_yaw']
BIKER_FIN_BEND = 45.0              # leans down beside Milo so the two faces sit close
MILO_FIN_SQUISH = 0.6              # right eye stuck mid-twitch at the freeze


def fin_biker(g):
    ts = g - CUE['fx_s08_sax']
    q = {'pos': BIKER_FIN, 'yaw': BIKER_FIN_YAW, 'face': 'grin_wide' if ts >= 0 else 'coy',
         'blush': 1.0, 'blush_glow': 0.7, 'bend': BIKER_FIN_BEND, 'head_pitch': -30}
    s = snap(ts, 3 * F, 0.3)
    q['head_pitch'] += -6 * (s - min(s, 1.0)) / 0.3 - 4 * min(s, 1.0)
    q['roll'] = 4 * min(s, 1.0)
    q = T.reach(q, 'r', T._body_pt(BK, q, *FIN_ROSE_PT), BK)       # bouquet low on his OUTER (screen-right) side
    q['hand_r'] = 'fist'
    return q


FIN_ROSE_PT = (0.3, 3.75, 0.95)    # biker body-space grip point for the bouquet in the final


def fin_roses(q, t):
    return TW.roses_bouquet(m=T.hand_upright(BK, q, 'r'), scale=FIN_ROSE_SCALE, t=t)


FIN_ROSE_SCALE = 0.85


def fin_milo(g):
    q = milo_base(face='nervous', mouth_open=0.15)
    q['eye_r_squish'] = MILO_FIN_SQUISH
    q['head_yaw'] = 8.0
    return q


_FIN_AIM = []


def _s08_d(g):
    """b3: '"Lock the door."' - the biker's wide grin ON fx_s08_sax; FINAL FREEZE at CUE['freeze']."""
    g = min(g, CUE['freeze'])
    ts = g - CUE['fx_s08_sax']
    qb, qm = fin_biker(g), fin_milo(g)
    if not _FIN_AIM:
        a = np.array(T.head_center(BK, fin_biker(CUE['freeze'])))
        b = np.array(T.head_center(MT, fin_milo(CUE['freeze'])))
        _FIN_AIM.append(tuple((a + b) / 2))
    c = aim(FIN_CAM_POS, _FIN_AIM[0], FIN_FOV, FIN_AIM_XY)
    c = zoom(c, punch(ts, 3 * F, 0.06))
    bp = T.blinker_point(MT, qm, 'r')
    items = room(FLAT_T, doors=CUE[KICK], motes=False) + T.avatar_items(MT, qm) + _biker_fin_all(qb, g)
    ov = []
    fr = {'cam': c, 'items': items, **look(WH['head_seat'], 12, daylight=1.0, bloom=0.1), 'overlay': ov}
    fr['_dbg'] = {'biker': face_px(c, BK, qb), 'milo': face_px(c, MT, qm), 'arrow': pt_px(c, bp, 0.5)}
    return fr


def s08(t, g):
    if g < CUE[KICK] + MARCH_CUT:
        return _s08_a(g)
    if g < CUE['s08_b2']:
        return _s08_b(g)
    if g < CUE['s08_b3']:
        return _s08_c(g)
    return _s08_d(g)


SHOTS = {'S06': s06, 'S07': s07, 'S08': s08}
