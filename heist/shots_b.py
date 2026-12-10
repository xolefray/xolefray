"""shots_b.py - ACT B, S04-S05: the respray.
Owner: ANIMATOR B.  Pure functions of (t, g); every sync point comes from timing.CUE / CUT.
Every camera / placement is a module-level constant so the director can nudge a frame.  fr['_dbg'] = probe data.

Milo = 'milo_robber' (lopsided ski mask, bump 1 held).  HUD: 2 wanted stars, the 3rd pops ON fx_s04_ding, then 3
blinking through S05.

Setups
    S04 A  cut            back lot, low behind the tiny bush: chopper upper frame (fx_s04_chopper), searchlight
                          sweeps the asphalt, then SLAMS onto his denim butt ON fx_s04_thunk_peak (flash + shake),
                          3rd star + zoom punch ON fx_s04_ding
    S04 B  s04_b2         close from the building side: Milo in the bush, unfazed, smug nod (grin_smug), spotlight
                          behind him
    S04 C  s04_b3         car wash entrance: the dirty silver hatchback fishtails in ON fx_s04_screech (dust,
                          speed lines) toward the CAR WASH $8 tunnel
    S04 D  w_through      inside the tunnel: car creeps toward the lens under spinning blue brushes; foam BURSTS
                          ON fx_s04_wash
    S05 A  cut            exit: car glides out sparkling clean, sparkle burst ON fx_s05_sparkle
    S05 B  "grinning"     driver close through the window: huge grin_smug
    S05 C  fx_s05_scratch INSTANT WIDE pull-back: EIGHT cruisers in a semicircle around the car; bars + police
                          look blast ON fx_s05_sirens_peak
    S05 D  s05_b3         driver close, police light: grin frozen, sweat, 3 stars blinking
"""
import json
import math
import os

import numpy as np

from timing import CUT, CUE, FPS
from engine import project
import toon as T
import props_hx as H
import set_heist as SH
import set_carwash as SW

F = 1.0 / FPS
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audio', 'words.json')) as _f:
    WORDS = json.load(_f)
ROB = 'milo_robber'
HX = SH.HEIST
WX = SW.WASH


def word_t(word, shot):
    for w in WORDS:
        if w['shot'] == shot and w['w'].strip('.,!?—').lower() == word:
            return w['s']
    raise KeyError(word)


W_CLASSIC = word_t('classic', 'S04')
W_THROUGH = word_t('through', 'S04')
W_GRINNING = word_t('grinning', 'S05')
W_FELONY = word_t('felony', 'S05')


# ================================================================== helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x, p=3):
    x = clamp(x)
    return 1 - (1 - x) ** p


def lerp(a, b, k):
    if isinstance(a, (tuple, list, np.ndarray)):
        return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))
    return a + (b - a) * k


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def snap(t, dur=4 * F, amt=0.12):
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


def offset_cam(c, d):
    return {'pos': add(c['pos'], d), 'target': add(c['target'], d), 'fov': c['fov']}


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


def screen_pt(c, xy, d):
    """world point at screen xy, d units in front of camera c."""
    r, u, _ = _axes(c)
    f = np.array(c['target'], float) - np.array(c['pos'], float)
    f /= np.linalg.norm(f)
    k = 2 * math.tan(math.radians(c['fov']) / 2) / 1920.0 * d
    p = np.array(c['pos']) + f * d + r * (xy[0] - 540) * k - u * (xy[1] - 960) * k
    return tuple(float(v) for v in p)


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
    if 'xy' in d:
        d['xy'] = (int(d['xy'][0]), int(d['xy'][1]))
    return d


def keyed(lk, key=None, amb=None, ldir=None, **post):
    """copy of a look with key / ambient scaled, key direction replaced and post keys overridden."""
    lk = {k: (dict(v) if isinstance(v, dict) else v) for k, v in lk.items()}
    if key is not None:
        lk['light']['key'] = lk['light']['key'] * key
    if amb is not None:
        lk['light']['ambient'] = lk['light']['ambient'] * amb
    if ldir is not None:
        lk['light']['dir'] = tuple(ldir)
    lk['post'].update(post)
    return lk


def hud(g):
    """wanted stars: 2 lit (blinking) until fx_s04_ding, then the 3rd pops and all 3 blink."""
    t = g - CUT['S04'][0]
    td = g - CUE['fx_s04_ding']
    if td < 0:
        return H.wanted_stars(2, t=t)
    return H.wanted_stars(3, t=t, new_t=td)


# ================================================================== S04 A: chopper + spotlight on the butt
BUSH = HX['bush']
BUSH_YAW = HX['bush_yaw']
DUMPSTER = HX['dumpster']
DUMPSTER_SCALE = 1.5


def milo_bush(g, face='deadpan', extra=None):
    q = T.bush_crouch({'pos': BUSH, 'yaw': BUSH_YAW, 'face': face, 'bump': 1}, k=1.0, t=g)
    q['blink'] = blink_at(g, 2.9, 0.7)
    if extra:
        q.update(extra)
    return q


def _knees(q):
    a = np.array(T.knee_point(ROB, q, 'l'))
    b = np.array(T.knee_point(ROB, q, 'r'))
    m = (a + b) / 2
    return (float(m[0]), BUSH[1], float(m[2]))


def _butt(q):
    a = np.array(T.hip_point(ROB, q, 'l'))
    b = np.array(T.hip_point(ROB, q, 'r'))
    m = (a + b) / 2
    return tuple(m + np.array([0.0, 0.05, 0.3]))      # yaw 180: behind him = +Z


BUTT = _butt(milo_bush(CUT['S04'][0]))
BUSH_AT = _knees(milo_bush(CUT['S04'][0]))   # the tiny bush goes round his knees; the butt sticks out behind
# A1: low wide (chopper over the lot, searchlight sweeping), A2 (ON fx_s04_thunk_peak): close on the lit butt
WIDE_CAM_OFF = (11.0, -0.9, 8.5)      # camera from the butt: side/back 3/4, low
WIDE_FOV = 54.0
WIDE_BUTT_XY = (560, 900)
CAM_S04_A1 = aim(add(BUTT, WIDE_CAM_OFF), BUTT, WIDE_FOV, WIDE_BUTT_XY)
BUTT_CAM_OFF = (5.2, 0.2, 3.9)        # A2: side/back 3/4 at butt height
BUTT_FOV = 58.0
BUTT_XY = (430, 840)
CAM_S04_A = aim(add(BUTT, BUTT_CAM_OFF), BUTT, BUTT_FOV, BUTT_XY)
HELI_XY = (400, 480)                  # chopper body on screen in A1
HELI_Z = BUSH[2] - 4.5                # hovers over the lot, in front of the building wall
HELI_SCALE = 0.34
HELI_YAW = -150.0
HELI_BANK = 8.0


def _heli_home():
    lo, hi = 2.0, 80.0
    for _ in range(40):
        d = 0.5 * (lo + hi)
        if screen_pt(CAM_S04_A1, HELI_XY, d)[2] > HELI_Z:
            lo = d
        else:
            hi = d
    return screen_pt(CAM_S04_A1, HELI_XY, 0.5 * (lo + hi))


HELI_POS = _heli_home()
SPOT_R = 0.95
SPOT_K = 0.42
SPOT_AIM = (0.0, 0.0, -0.1)          # beam centre a touch low/behind the hips so the disc sits on the denim                         # disc strength on the butt (glow-wash guard)
SNAP_DUR = 0.1                        # beam shoots in, lands ON fx_s04_thunk_peak
SWEEP_A = add(BUSH, (-7.0, 0.36, 3.0))  # search pool sweeps from here toward the bush before the lock
SWEEP_B = add(BUSH, (-2.2, 0.36, 1.6))
DING_PUNCH = 0.15
THUNK_PUNCH = 0.06


BEAM_STOPS = ((0.42, 1.0), (0.55, 0.6), (0.66, 0.3))   # (fraction of the way to the butt, strength): fades out above him
HIT_R = 0.75                          # hard white disc on the denim
HIT_K = 0.85


def spot_beam(src, target, t, k=1.0, radius=1.4):
    """the searchlight beam from src toward target, fading out well before it reaches the body (no additive volume
    over Milo), plus the source flare."""
    out = []
    a, b = np.array(src, float), np.array(target, float)
    for i, (f, al) in enumerate(BEAM_STOPS):
        e = tuple(a + (b - a) * f * ease_out(k))
        for it in H.spotlight_cone(src, e, k=1.0, radius=radius * f, t=t, spot=0.0):
            if it.get('kind') == 'cone':
                it = dict(it, alpha=it['alpha'] * al)
                out.append(it)
            elif i == 0 and it.get('alpha', 1) > 0:
                out.append(it)
    return out


def spot_hit(src, target, c, t):
    """the HIT: a hard white disc + hot core sitting just in front of the denim (toward the lens), a floor pool."""
    out = []
    tg = np.array(target, float)
    to_cam = np.array(c['pos'], float) - tg
    to_cam /= np.linalg.norm(to_cam)
    p = tuple(tg + to_cam * 0.7)
    flick = 0.95 + 0.05 * math.sin(t * 31)
    pop = 1.0
    for it in H.spotlight_cone(src, target, k=1.0, radius=HIT_R, t=t, floor=0.36, spot=1.0, cam=c['pos']):
        if it.get('tex_key') == 'hx_spot':
            out.append(dict(it, pos=p, size=(HIT_R * 1.5 * pop, HIT_R * 1.5 * pop), alpha=HIT_K * flick))
            out.append(dict(it, pos=p, size=(HIT_R * 0.8, HIT_R * 0.8), alpha=0.6 * flick))
        elif it.get('kind') == 'mesh':          # floor pool
            out.append(it)
    return out


def _heli(g):
    tc = g - CUT['S04'][0]
    bob = (0.15 * math.sin(2 * math.pi * 0.7 * tc), 0.2 * math.sin(2 * math.pi * 0.45 * tc + 1.0), 0.0)
    return add(HELI_POS, bob)


def _heli_src(g):
    return H.heli_spot_point(_heli(g), HELI_YAW, scale=HELI_SCALE, bank=HELI_BANK)


def _lot_base(g, c, q, rustle=0.0, heli=True):
    items = SH.lot_items(g, cam=c, dumpster=False, bush=False)
    items += H.fast_food_dumpster(DUMPSTER, 0.0, DUMPSTER_SCALE)
    items += H.tiny_bush(BUSH_AT, t=g, rustle=rustle)
    items += T.avatar_items(ROB, q)
    if heli:
        items += H.helicopter(_heli(g), HELI_YAW, g, scale=HELI_SCALE, bank=HELI_BANK)
    return items


def _s04_a1(g):
    tc = g - CUT['S04'][0]
    tk = g - CUE['fx_s04_thunk_peak']
    q = milo_bush(g)
    c = zoom(CAM_S04_A1, 0.05 * smooth(tc / 0.9))
    c = shake_px(c, g - CUE['fx_s04_chopper'], 5, 0.9, freq=11.0)      # rotor buffet
    items = _lot_base(g, c, q)
    src = _heli_src(g)
    k_lock = clamp((tk + SNAP_DUR) / SNAP_DUR)
    if k_lock <= 0:                       # searching: beam sweeps the asphalt toward the bush
        u = smooth((g - CUE['fx_s04_chopper']) / (CUE['fx_s04_thunk'] - CUE['fx_s04_chopper'] - 0.12))
        items += H.spotlight_cone(src, lerp(SWEEP_A, SWEEP_B, u), k=1.0, radius=1.7, t=g, floor=0.36, spot=0.0,
                                  cam=c['pos'])     # on the empty asphalt: full beam is fine
    else:                                 # the SNAP onto the butt (0.1 s before the cut)
        items += spot_beam(src, add(BUTT, SPOT_AIM), g, k=k_lock)
    lk = keyed(SH.lot_look('night', g, center=BUSH), bloom=0.2)
    fr = {'cam': c, 'items': items, **lk, 'overlay': [hud(g)]}
    fr['_dbg'] = {'butt': pt_px(c, BUTT, 1.0), 'heli': pt_px(c, _heli(g), 4.0)}
    return fr


def _s04_a(g):
    tk = g - CUE['fx_s04_thunk_peak']
    td = g - CUE['fx_s04_ding']
    q = milo_bush(g)
    j = math.exp(-tk * 7) * math.sin(tk * 34)          # flinch: butt clenches, mask jolts
    q['bend'] = q['bend'] + 6 * j
    q['mask_tilt'] = -13 - 6 * math.exp(-tk * 6)
    c = zoom(CAM_S04_A, 0.03 * smooth(tk / 2.0) + punch(tk, 3 * F, THUNK_PUNCH) + punch(td, 4 * F, DING_PUNCH))
    c = shake_px(c, tk, 26, 0.4)
    items = _lot_base(g, c, q, rustle=clamp(math.exp(-tk * 4)), heli=False)     # chopper above frame
    items += spot_beam(_heli_src(g), add(BUTT, SPOT_AIM), g)
    items += spot_hit(_heli_src(g), add(BUTT, SPOT_AIM), c, g)
    lk = keyed(SH.lot_look('spot', g, center=BUSH), amb=0.72, bloom=0.1, vignette=0.55)
    bp = project(c, BUTT)
    ov = [hud(g), fx('flash', tk, color='white', alpha=0.45), fx('shock', tk, xy=(bp[0], bp[1]), size=260)]
    if td > 0:
        ov.append(fx('pop', td, xy=(700, 230), size=120))
    fr = {'cam': c, 'items': items, **lk, 'overlay': ov}
    fr['_dbg'] = {'butt': pt_px(c, BUTT, 1.0)}
    return fr


# ================================================================== S04 B: smug nod in the bush
SMUG_DIST = 6.2
SMUG_YAW = 200.0                      # world yaw of the camera seen from his head (he faces 180 = -Z)
SMUG_UP = 0.2
SMUG_FOV = 36.0
SMUG_XY = (500, 620)
NOD_AMP = 16.0                        # deg, one smug nod on "classic"
SMUG_LDIR = (0.35, -0.75, 0.6)        # key travels toward +Z: lights the face looking -Z


def _smug_pose(g):
    tn = g - W_CLASSIC + 0.08
    nod = 0.0
    if tn > 0:
        nod = NOD_AMP * math.sin(math.pi * clamp(tn / 0.42)) - 3.0 * math.exp(-max(0.0, tn - 0.42) * 8) * (tn > 0.42)
    tb = g - CUE['s04_b2']
    q = milo_bush(g, face='grin_smug', extra={'mask_tilt': -15})
    q['head_pitch'] = q['head_pitch'] + nod - 4.0 * ease_out(tb / 0.15)
    q['head_yaw'] = q.get('head_yaw', 0.0) + 8.0
    q['look'] = (0.15, 0.05)
    q['blink'] = blink_at(g, 3.3, 1.9)
    return q


def _smug_cam():
    q = _smug_pose(CUE['s04_b2'])
    hc = np.array(T.head_center(ROB, q))
    a = math.radians(SMUG_YAW)
    pos = hc + np.array([math.sin(a) * SMUG_DIST, SMUG_UP, math.cos(a) * SMUG_DIST])
    return aim(pos, tuple(hc), SMUG_FOV, SMUG_XY)


CAM_S04_B = _smug_cam()


def _s04_b(g):
    tb = g - CUE['s04_b2']
    q = _smug_pose(g)
    c = zoom(CAM_S04_B, 0.06 * smooth(tb / 1.4))
    items = SH.lot_items(g, cam=c, dumpster=False, bush=False)
    items += H.tiny_bush(BUSH_AT, t=g) + T.avatar_items(ROB, q)
    items += spot_beam(_heli_src(g), add(BUTT, SPOT_AIM), g)
    lk = keyed(SH.lot_look('spot', g, center=BUSH), key=1.15, amb=0.9, ldir=SMUG_LDIR, bloom=0.12, vignette=0.5)
    fr = {'cam': c, 'items': items, **lk, 'overlay': [hud(g)]}
    fr['_dbg'] = {'milo': face_px(c, ROB, q)}
    return fr


# ================================================================== car helpers
CAR_YAW = -90.0                       # hatchback nose +X -> yaw -90 drives +Z


def driver(car_pos, car_yaw, face='grin_smug', steer=0.0, extra=None, g=0.0):
    sp = H.hatchback_seat(car_pos, car_yaw)
    q = T.drive({'pos': (sp[0], 0.0, sp[2]), 'yaw': car_yaw + 90.0, 'face': face, 'bump': 1}, seat_y=sp[1],
                steer=steer)
    q['blink'] = blink_at(g, 3.0, 0.4)
    if extra:
        q.update(extra)
    return q


def car_items(car_pos, car_yaw, g, q, **kw):
    return (H.hatchback(car_pos, car_yaw, t=g, wheel=False, **kw) + T.avatar_items(ROB, q)
            + H.steering_wheel(T.wheel_frame(ROB, q)))


# ================================================================== S04 C: screech into the wash
ENT_Z0 = -38.0                        # car origin z at the screech
ENT_Z1 = -15.0                        # car origin z at the cut to the tunnel
ENT_X0 = 3.5                          # swings in from the right
ENT_CAM_POS = (12.0, 3.0, -54.0)
ENT_FOV = 60.0
CAM_S04_C = aim(ENT_CAM_POS, (0.0, 2.4, -24.0), ENT_FOV, (545, 880))
SCREECH_PUNCH = 0.12
FISHTAIL = 16.0                       # deg


def _ent_car(g):
    ts = g - CUE['fx_s04_screech']
    u = clamp((g - CUE['s04_b3'] + 0.1) / (W_THROUGH - CUE['s04_b3'] + 0.1))
    k = ease_out(u, 2)
    z = lerp(ENT_Z0, ENT_Z1, k)
    x = ENT_X0 * (1 - smooth(u * 1.4))
    yaw = CAR_YAW + (FISHTAIL * math.exp(-max(ts, 0) * 2.6) * math.cos(max(ts, 0) * 9.0) if ts > -0.1 else FISHTAIL)
    return (x, 0.0, z), yaw, (z - ENT_Z0)


def _s04_c(g):
    ts = g - CUE['fx_s04_screech']
    pos, yaw, dist = _ent_car(g)
    q = driver(pos, yaw, face='grin_smug', steer=-25.0 * math.exp(-max(ts, 0) * 3), g=g)
    c = zoom(CAM_S04_C, punch(ts, 3 * F, SCREECH_PUNCH))
    c = shake_px(c, ts, 14, 0.5)
    items = SW.wash_items(g, cam=c)
    items += car_items(pos, yaw, g, q, k_spin=dist, dirt=0.9, bounce=0.6)
    items += H.car_wash_brushes(BRUSH_A, 0.0, g, width=BRUSH_W, height=BRUSH_H, frame=False)
    lk = SW.wash_look('night', g, face='back', center=pos)
    ov = [hud(g)]
    if ts > -0.05:
        ov.append(fx('speed', ts, dir='radial', xy=(470, 700), strength=0.7 * clamp(1.2 - ts)))
        for i, off in enumerate(((2.0, 0.3, -4.8), (-2.0, 0.3, -4.8))):
            wp = project(c, add(pos, off))
            ov.append(fx('dust', (ts * 1.3) % 0.6, xy=(wp[0], wp[1]), size=220))
    fr = {'cam': c, 'items': items, **lk, 'overlay': ov}
    fr['_dbg'] = {'car': pt_px(c, add(pos, (0, 2.4, 0)), 4.6), 'milo': face_px(c, ROB, q)}
    return fr


# ================================================================== S04 D: inside the tunnel, foam
BRUSH_W = 7.0
BRUSH_H = 7.0
BRUSH_A = (0.0, 0.0, -7.0)
BRUSH_B = (0.0, 0.0, 5.0)
TUN_Z0 = -6.0                         # car origin z at the cut
TUN_V = 2.2                           # units/s creeping toward the lens
TUN_CAM_POS = (1.6, 5.6, 7.4)
TUN_FOV = 46.0
TUN_XY = (520, 560)                   # driver head at mid-setup


def _tun_cam():
    tm = 0.5 * (CUE['fx_s04_wash'] - W_THROUGH)
    q = driver((0.0, 0.0, TUN_Z0 + TUN_V * tm), CAR_YAW, extra={'head_yaw': 6.0})
    return aim(TUN_CAM_POS, T.head_center(ROB, q), TUN_FOV, TUN_XY)


CAM_S04_D = _tun_cam()
WASH_PUNCH = 0.14


def _s04_d(g):
    tb = g - W_THROUGH
    tw = g - CUE['fx_s04_wash']
    pos = (0.0, 0.0, TUN_Z0 + TUN_V * tb)
    q = driver(pos, CAR_YAW, face='grin_smug', g=g, extra={'head_yaw': 6.0})
    spin = 1.0 + 1.2 * smooth(tw / 0.2)
    c = zoom(CAM_S04_D, 0.05 * smooth(tb / 1.2) + punch(tw, 3 * F, WASH_PUNCH))
    c = shake_px(c, tw, 10, 0.35)
    items = SW.wash_items(g, cam=c)
    foam = 0.25 + 0.75 * ease_out(tw / 0.25) if tw > 0 else 0.25
    items += car_items(pos, CAR_YAW, g, q, k_spin=TUN_V * tb, dirt=0.9 * (1 - 0.5 * clamp(tw / 0.5)), bounce=0.3)
    items += H.car_foam(pos, CAR_YAW, k=0.15 + 0.85 * ease_out(tw / 0.3) if tw > 0 else 0.15)
    items += H.car_wash_brushes(BRUSH_A, 0.0, g * spin, width=BRUSH_W, height=BRUSH_H, frame=False)
    items += H.car_wash_brushes(BRUSH_B, 0.0, g * spin, width=BRUSH_W, height=BRUSH_H, frame=False)
    items += H.foam_jets((0, 0, -1.5), 0.0, g, width=9.6, k=foam)
    lk = keyed(SW.wash_look('tunnel', g, center=pos), key=1.35, amb=1.08, bloom=0.2)
    ov = [hud(g)]
    if tw > 0:
        ov.append(fx('pop', tw, xy=(850, 760), size=180))
    fr = {'cam': c, 'items': items, **lk, 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, ROB, q), 'car': pt_px(c, add(pos, (0, 2.4, 0)), 4.6)}
    return fr


def s04(t, g):
    if g < CUE['fx_s04_thunk_peak']:
        return _s04_a1(g)
    if g < CUE['s04_b2']:
        return _s04_a(g)
    if g < CUE['s04_b3']:
        return _s04_b(g)
    if g < W_THROUGH:
        return _s04_c(g)
    return _s04_d(g)


# ================================================================== S05 A: sparkling exit
EXIT_Z0 = 10.0                        # car origin z at the cut
EXIT_Z1 = 18.0                        # at the driver cut
EXIT_CAM_OFF = (8.5, 5.0, 17.0)       # camera from the car origin (tracks it at EXIT_TRACK)
EXIT_FOV = 44.0
EXIT_XY = (500, 820)                  # car centre (y 3) on screen
EXIT_TRACK = 1.0
CAM_S05_A = aim(add((0.0, 0.0, EXIT_Z1), EXIT_CAM_OFF), (0.0, 3.0, EXIT_Z1), EXIT_FOV, EXIT_XY)
DRIVER_CUT = W_GRINNING - 0.15
SPARKLE_PUNCH = 0.12


def _exit_pos(g):
    u = clamp((g - CUT['S05'][0]) / (DRIVER_CUT - CUT['S05'][0]))
    return (0.0, 0.0, lerp(EXIT_Z0, EXIT_Z1, ease_out(u, 2)))


def _sparkle_k(g):
    ts = g - CUE['fx_s05_sparkle']
    return 0.45 if ts < 0 else 0.45 + 0.55 * snap(ts, 3 * F, 0.2)


def _s05_a(g):
    ts = g - CUE['fx_s05_sparkle']
    pos = _exit_pos(g)
    q = driver(pos, CAR_YAW, face='grin_smug', g=g, extra={'head_yaw': 22.0})
    c = offset_cam(CAM_S05_A, (0, 0, EXIT_TRACK * (pos[2] - EXIT_Z1)))
    c = zoom(c, 0.05 * smooth((g - CUT['S05'][0]) / 1.0) + punch(ts, 3 * F, SPARKLE_PUNCH))
    items = SW.wash_items(g, cam=c)
    sk = _sparkle_k(g)
    items += car_items(pos, CAR_YAW, g, q, k_spin=pos[2], sparkle=min(1.0, sk))
    items += H.sparkle_particles(g, add(pos, (0, 3.0, 1.0)), n=int(8 + 10 * clamp(ts * 4)), area=(5.5, 2.6, 9.0),
                                 size=0.6 + 0.4 * clamp(ts * 4), seed=5, rate=2.0)
    lk = keyed(SW.wash_look('night', g, face='front', center=pos), bloom=0.2)
    ov = [hud(g)]
    if ts > 0:
        hp_ = project(c, add(pos, (0, 2.6, 3.5)))
        ov.append(fx('sparkle', ts, xy=(hp_[0], hp_[1]), size=260, n=4))
        ov.append(fx('flash', ts, color='white', alpha=0.3))
    fr = {'cam': c, 'items': items, **lk, 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, ROB, q), 'car': pt_px(c, add(pos, (0, 2.4, 0)), 4.6)}
    return fr


# ================================================================== S05 B / D: driver close
DRV_DIST = 7.0
DRV_FOV = 36.0
DRV_XY = (500, 640)
DRV_HEAD_YAW = -6.0                   # face toward the lens
DRV_CAM_YAW = -14.0                    # camera through the windshield, a touch to the driver side
DRV_CAM_UP = 0.5


def _drv_cam(pos, dist=DRV_DIST, fov=DRV_FOV, xy=DRV_XY):
    q = driver(pos, CAR_YAW, extra={'head_yaw': DRV_HEAD_YAW})
    hc = np.array(T.head_center(ROB, q))
    a = math.radians(DRV_CAM_YAW)
    pos = hc + np.array([math.sin(a) * dist, DRV_CAM_UP, math.cos(a) * dist])
    return aim(tuple(pos), tuple(hc), fov, xy)


STOP_POS = WX['car_stop']
CAM_S05_B = _drv_cam(STOP_POS)
GRIN_PUNCH = 0.1


def _s05_b(g):
    tb = g - DRIVER_CUT
    # car rolls the last bit to the stop; the camera rides with it
    dz = -1.2 * (1 - ease_out(tb / 0.5, 2))
    pos = add(STOP_POS, (0, 0, dz))
    q = driver(pos, CAR_YAW, face='grin_smug', g=g, extra={'head_yaw': DRV_HEAD_YAW, 'look': (0.3, 0.0)})
    q['head_pitch'] = q.get('head_pitch', 0.0) - 6.0 * snap(tb, 4 * F, 0.3)
    q['blink'] = 0.0
    c = offset_cam(CAM_S05_B, (0, 0, dz))
    c = zoom(c, punch(tb - 0.02, 4 * F, GRIN_PUNCH))
    items = SW.wash_items(g, cam=c)
    items += car_items(pos, CAR_YAW, g, q, sparkle=1.0)
    items += H.sparkle_particles(g, add(pos, (0.0, 2.9, 5.0)), n=8, area=(4.0, 0.6, 2.5), size=0.3, seed=7,
                                 rate=2.2)
    lk = keyed(SW.wash_look('night', g, face='front', center=pos), key=1.7, amb=1.1, bloom=0.14)
    fr = {'cam': c, 'items': items, **lk, 'overlay': [hud(g)]}
    fr['_dbg'] = {'milo': face_px(c, ROB, q)}
    return fr


# ================================================================== S05 C: the pull-back, eight cruisers
CRUISERS = WX['cruiser_slots']
WIDE_AZ, WIDE_EL, WIDE_D, WIDE_FOV, WIDE_XY = 4.0, 18.0, 44.0, 70.0, (520, 660)


def _wide_cam():
    a, e = math.radians(WIDE_AZ), math.radians(WIDE_EL)
    pos = np.array(STOP_POS) + np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)]) * WIDE_D
    return aim(tuple(pos), add(STOP_POS, (0, 1, 0)), WIDE_FOV, WIDE_XY)


CAM_S05_C = _wide_cam()
PULL_IN = 0.3                        # starts this much tighter (fov) and snaps out in PULL_DUR
PULL_DUR = 0.22
SIREN_PUNCH = 0.08


def _s05_c(g):
    ts = g - CUE['fx_s05_scratch']
    tp = g - CUE['fx_s05_sirens_peak']
    on = 1.0 if tp >= 0 else 0.0
    c = zoom(CAM_S05_C, PULL_IN * (1 - ease_out(ts / PULL_DUR, 3)) + punch(tp, 3 * F, SIREN_PUNCH)
             + 0.03 * smooth(tp / 0.8))
    c = shake_px(c, tp, 12, 0.4)
    q = driver(STOP_POS, CAR_YAW, face='grin_smug', g=g, extra={'head_yaw': DRV_HEAD_YAW})
    items = SW.wash_items(g, cam=c, police=on)
    items += car_items(STOP_POS, CAR_YAW, g, q, sparkle=1.0)
    for i, s in enumerate(CRUISERS):
        items += H.cruiser(s['pos'], s['yaw'] - 90.0, g, lights=on, phase=0.13 * (i % 2))
    lk = SW.wash_look('police' if on else 'night', g, face='front', police=on, center=STOP_POS, radius=34)
    ov = [hud(g)]
    if tp >= 0:
        ov.append(fx('flash', tp, color=(255, 60, 60), alpha=0.4))
        ov.append(fx('flash', tp - 0.12, color=(60, 90, 255), alpha=0.35))
    fr = {'cam': c, 'items': items, **lk, 'overlay': ov}
    dbg = {'car': pt_px(c, add(STOP_POS, (0, 2.4, 0)), 4.6)}
    for i, s in enumerate(CRUISERS):
        dbg['cr%d' % i] = pt_px(c, add(s['pos'], (0, 2.0, 0)), 4.6)
    fr['_dbg'] = dbg
    return fr


# ================================================================== S05 D: frozen grin, sweat
CAM_S05_D = _drv_cam(STOP_POS, dist=7.4, fov=34.0, xy=(500, 640))
FELONY_PUNCH = 0.1


def _s05_d(g):
    tb = g - CUE['s05_b3']
    q = driver(STOP_POS, CAR_YAW, face='grin_smug', g=g,
               extra={'head_yaw': DRV_HEAD_YAW, 'sweat': 1, 'sweat_t': tb, 'look': (0.45, 0.05),
                      'mask_tilt': -13 + 2.0 * math.sin(tb * 30) * math.exp(-tb * 3)})
    q['blink'] = 0.0
    c = zoom(CAM_S05_D, 0.08 * smooth(tb / 1.8) + punch(g - W_FELONY, 4 * F, FELONY_PUNCH))
    items = SW.wash_items(g, cam=c, police=1.0)
    items += car_items(STOP_POS, CAR_YAW, g, q, sparkle=0.0)
    lk = keyed(SW.wash_look('police', g, face='front', police=1.0, center=STOP_POS), key=1.75, amb=1.1, bloom=0.16,
               vignette=0.45)
    hc = project(c, T.head_center(ROB, q))
    ov = [hud(g), fx('sweatdrops', tb % 0.7, xy=(hc[0] + 150, hc[1] - 120), size=90, n=2)]
    fr = {'cam': c, 'items': items, **lk, 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, ROB, q)}
    return fr


def s05(t, g):
    if g < DRIVER_CUT:
        return _s05_a(g)
    if g < CUE['fx_s05_scratch']:
        return _s05_b(g)
    if g < CUE['s05_b3']:
        return _s05_c(g)
    return _s05_d(g)


SHOTS = {'S04': s04, 'S05': s05}
