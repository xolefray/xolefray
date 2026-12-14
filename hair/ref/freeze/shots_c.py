"""shots_c.py - ACT C, S07-S09: the freezer year, the Pacific WHOOSH, the Ice Age ending.
Owner: ANIMATOR C.  Pure functions of (t, g); every sync point comes from timing.CUE / CUT.
Every camera / placement is a module-level constant so the director can nudge a frame.  fr['_dbg'] = probe data.

Setups
    S07 A  cut              freezer wide: the heavy door SLAMS shut behind Milo on w_lock (warm light cut off)
    S07 B  s07_b2           3/4 medium: he tips the smoking blender into his mouth (dry-ice fog pours)
    S07 C  s07_b3           timelapse: calendar pages fly (fx_s07_flips), Milo shivers, frost / ice 0 -> 1
    S07 D  s07_b4           close 3/4: tongue frozen to the blender, whir on fx_s07_blender, punch on w_blender7
    S07 E  s07_b5           dead-still close: deadpan "Good - more surface area"
    S08 A  cut              hot steaming Pacific wide; the chopper swings in with Milo + crew (fx_s08_chopper)
    S08 B  s08_b3           dangle medium: frozen Milo, hands on the hook, harness, parka crew on the platform
    S08 C  s08_b4           crowbar two-shot: POP on fx_s08_crowbar, the blender flies off through open frame
    S08 D  s08_b5           WHOOSH: inhale, ON fx_s08_blizzard_peak violent shake + cyan shockwave ring over the sea
    S08 E  s08_b6           space: the cyan ring sweeps the globe (earth_freeze k 0 -> 1) -> CUE BALL on w_cue
    S09 A  cut              frozen city street: two mammoths stroll past iced cars, Milo small on the throne
    S09 B  s09_b2           throne medium: stiff, deadpan, calm sip ON fx_s09_sip
    S09 C  s09_b3           push to the medium-close, mammoth passing behind -> FINAL FREEZE at CUE['freeze']
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project, trans, rot_x, rot_y, rot_z, mat_trs, scale_m
import toon as T
import props_fz as PF
import fx_ss as FX
import set_launch as SL
import set_freezer as FZ
import set_ice_age as I

F = 1.0 / FPS


# ================================================================== helpers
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
    """fov fraction for a zoom punch at t=0 (fov * (1 - punch))."""
    return amt * snap(t, dur, 0.15) if t > 0 else 0.0


def cam(pos, target, fov, roll=None):
    c = {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in target), 'fov': float(fov)}
    if roll is not None:
        c['roll'] = float(roll)
    return c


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


def aim(pos, pt, fov, xy, roll=None):
    """Camera at pos with fov whose target is solved so that world point pt lands on screen xy."""
    c = cam(pos, pt, fov, roll)
    for _ in range(6):
        p = project(c, pt)
        r, u, d = _axes(c)
        k = 2 * d * math.tan(math.radians(c['fov']) / 2) / 1920.0
        dx, dy = p[0] - xy[0], p[1] - xy[1]
        c['target'] = tuple(np.array(c['target']) + r * dx * k - u * dy * k)
    return c


def shake_px(c, t, amp_px, dur, freq=19.0, seed=0.0, depth=None):
    """Decaying camera shake of about amp_px screen pixels (translation of pos + target)."""
    if t < 0 or t > dur:
        return c
    r, u, d = _axes(c)
    if depth is None:
        depth = d
    k = 2 * depth * math.tan(math.radians(c['fov']) / 2) / 1920.0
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
    """(x, y of the head centre, head height in px) - same measure as tools/probe.py."""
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


def flash(t, color='white', alpha=0.85):
    return fx('flash', t, xy=(540, 960), color=color, alpha=alpha)


def _moved(items, M):
    """Items re-placed by a rigid 4x4 (world) transform."""
    out = []
    for it in items:
        it = dict(it)
        if 'm' in it and it['m'] is not None:
            it['m'] = M @ np.asarray(it['m'], float)
        elif 'pos' in it:
            it['pos'] = tuple((M @ np.array(list(it['pos']) + [1.0]))[:3])
        out.append(it)
    return out


def _rng(*k):
    return np.random.default_rng(list(k))


def _smoke(origin, t, n=9, seed=0, k=1.0, drift=(0.0, -0.6, 0.35), size=0.22, life=1.1, col=(236, 244, 252)):
    """Dry-ice fog: faceted pale puffs rolling out of origin and sinking (looping, deterministic)."""
    out = []
    if k <= 0:
        return out
    o = np.array(origin, float)
    for i in range(n):
        r = _rng(seed, i)
        u = ((t / life) + i / n + r.uniform(0, 0.05)) % 1.0
        side = np.array([r.uniform(-0.5, 0.5), 0.0, r.uniform(-0.3, 0.3)])
        q = o + np.array(drift) * u * 1.6 + side * u + np.array([0, 0.12 * math.sin(u * 3.1), 0])
        a = k * (1 - u) ** 0.8 * 0.85
        out += FX._blob(tuple(q), size * (0.5 + 1.3 * u) * r.uniform(0.8, 1.2), col, alpha=a,
                        roll=r.uniform(0, 90) + 40 * t)
    return out


# ================================================================== S07  the meat freezer year
FZL = FZ.FREEZER
MILO07 = FZL['milo']
DOOR_PIVOT = (2.9, 0.0, -11.42)        # hinge line of the door leaf (swings into the room, toward +Z)
DOOR_OPEN = 96.0                       # deg open at the cut
WARM_OUT = (255, 196, 120)             # the warm corridor light seen through the open door
BLENDER_ON_STAND = (2.6, 2.9, -4.2)

S07A_POS = (-0.6, 5.4, 7.5)            # wide: Milo centre-left, door behind him on the right
S07A_FOV = (58.0, 54.0)
S07A_HXY = (390, 560)
S07B_POS = (4.6, 4.9, 0.2)             # profile from his left: eyes, mouth and the smoking blender all read
S07B_FOV = (52.0, 50.0)
S07B_HXY = (560, 600)
S07B_TILT = (0.0, 0.22)                # chug_frame tilt (low: the blender stays level at his lips, face clear)
S07C_POS = (3.4, 5.6, 4.0)            # timelapse medium: calendar up-left, Milo right of centre
S07C_FOV = 52.0
S07C_HXY = (640, 640)
S07D_POS = (2.6, 4.9, 1.6)             # close 3/4 tongue + blender
S07D_FOV = 40.0
S07D_HXY = (560, 470)
S07E_POS = (3.0, 4.8, 0.0)            # dead-still close from the other side
S07E_FOV = 44.0
S07E_HXY = (600, 480)

_DOOR = {}


def _door_idx():
    """Indices of the door-leaf parts (leaf, window, hinges, handle, sign) in set_freezer's static list."""
    if 'idx' in _DOOR:
        return _DOOR['idx']
    st = FZ._static()
    idx = []
    for i, it in enumerate(st):
        m = it.get('m')
        if m is None or it.get('wall'):
            continue
        o = np.asarray(m, float)[:3, 3]
        if 2.7 < o[0] < 6.6 and -11.8 < o[2] < -10.5 and o[1] < 7.5:
            idx.append(i)
    _DOOR['idx'] = idx
    _DOOR['n'] = len(st)
    return idx


def _freezer(g, frost, rate=0.0, door=0.0):
    """freezer_items with the door leaf swung `door` degrees open (0 = shut).  With rate > 0, g is the time since
    the calendar started flipping (also drives the fog / meat sway)."""
    items = FZ.freezer_items(g, frost=frost, rate=rate, month0=0)
    if door > 0.01:
        idx = _door_idx()
        P = np.array(DOOR_PIVOT)
        M = trans(*P) @ rot_y(-door) @ trans(*(-P))
        for i in idx:
            items[i] = _moved([items[i]], M)[0]
        items.append({'kind': 'box', 'size': (3.3, 6.9, 0.04), 'color': WARM_OUT, 'unlit': True, 'cast': False,
                      'm': trans(4.6, 3.45, -11.62)})
        items.append(SL.sprite((4.6, 3.4, -10.6), 7.0, (255, 190, 110), 0.55 * clamp(door / 40.0)))
    return items


def _door_angle(g):
    tl = g - CUE['w_lock']
    if tl < 0:
        u = clamp((g - CUT['S07'][0]) / (CUE['w_lock'] - CUT['S07'][0]))
        return DOOR_OPEN * (1 - ease_in(u))
    return 5.0 * math.exp(-tl * 10.0) * abs(math.sin(tl * 22.0))


def _frost07(g):
    """Room frost over S07: a whisper in b1-b2, the timelapse ramp in b3, full after."""
    if g < CUE['s07_b3']:
        return 0.06 * clamp((g - CUT['S07'][0]) / (CUE['s07_b3'] - CUT['S07'][0]))
    if g < CUE['s07_b4']:
        u = (g - CUE['fx_s07_flips']) / (CUE['s07_b4'] - CUE['fx_s07_flips'])
        return lerp(0.06, 1.0, smooth(u) * 0.8 + 0.2 * clamp(u))
    return 1.0


def _ice07(g):
    """Milo's skin-to-frost: 0 until the flips, sweeps up from the feet across the timelapse, 1 after."""
    if g < CUE['fx_s07_flips']:
        return 0.0
    if g < CUE['s07_b4']:
        u = (g - CUE['fx_s07_flips']) / (CUE['s07_b4'] - CUE['fx_s07_flips'])
        return 0.98 * clamp(u * 1.05)
    return 1.0


def _s07_a(g):
    """b1: wide, the door slams shut behind him on w_lock."""
    t0 = CUT['S07'][0]
    tl = g - CUE['w_lock']
    door = _door_angle(g)
    face = 'deadpan'
    p = {'pos': MILO07, 'yaw': 0.0, 'face': face, 'blink': blink_at(g - t0, 2.8, 2.2),
         'arm_l': (4, 4), 'arm_r': (4, 4), 'elbow_l': 6, 'elbow_r': 6}
    if tl > 0:                                             # the slam makes him flinch, then a cold shiver sets in
        jolt = snap(tl, 3 * F, 0.3) * (1 - smooth((tl - 0.25) / 0.2))
        p['face'] = 'eyes_squeeze' if tl < 0.32 else 'deadpan'
        p['head_pitch'] = 6 * jolt
        if tl > 0.5:
            p = T.shiver(p, g, amp=0.35)
            p['face'] = 'deadpan'
    fr0 = _frost07(g)
    u = smooth((g - t0) / (CUE['s07_b2'] - t0))
    c = aim(S07A_POS, T.head_center('milo', p), lerp(S07A_FOV[0], S07A_FOV[1], u), S07A_HXY)
    c = zoom(c, punch(g - CUE['w_freezer'], 4 * F, 0.16))
    c = shake_px(c, tl, 26, 0.35)
    items = _freezer(g, fr0, door=door) + T.avatar_items('milo', p) + \
        PF.blender(BLENDER_ON_STAND, (0, -20, 0), spin_t=g, frost=0.2, vibrate=0.6) + \
        _smoke(add(BLENDER_ON_STAND, (0, 1.1, 0)), g, n=6, seed=3, size=0.16)
    if 0 < tl < 0.7:                                       # frost burst puffing out of the door seam
        items += _smoke((5.2, 3.0, -10.9), tl, n=10, seed=11, k=1 - tl / 0.7, drift=(-1.4, 0.4, 1.4), size=0.35,
                        life=0.7)
    fr = {'cam': c, 'items': items, **FZ.freezer_look(fr0)}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'door': pt_px(c, (4.6, 3.5, -11.4), 3.5)}
    return fr


def _blender_drink_M(p, k):
    """Blender held in the chug frame: cap at his lips, tipped by k."""
    M = T.chug_frame('milo', p, k)
    return M @ trans(0, T.JUG_SPOUT - 1.12, 0)


def _s07_b(g):
    """b2: he tips the smoking blender into his mouth."""
    tb = g - CUE['s07_b2']
    k = S07B_TILT[0] + (S07B_TILT[1] - S07B_TILT[0]) * smooth(tb / 0.35)
    p = T.chug_overhead({'pos': MILO07, 'yaw': 0.0}, k, 'milo')
    p['face'] = 'deadpan'
    p['jaw'] = 0.0
    p['blink'] = 0.0
    M = _blender_drink_M(p, k)
    top = (M @ np.array([0, 1.0, 0, 1]))[:3]
    u = smooth(tb / (CUE['s07_b3'] - CUE['s07_b2']))
    c = aim(S07B_POS, T.head_center('milo', p), lerp(S07B_FOV[0], S07B_FOV[1], u), S07B_HXY)
    c = zoom(c, punch(g - CUE['w_dryice'], 4 * F, 0.1))
    fr0 = _frost07(g)
    items = _freezer(g, fr0) + T.avatar_items('milo', p) + PF.blender(m=M, spin_t=g, frost=0.3, vibrate=0.3, level=0.5) + \
        _smoke(tuple(top), g, n=8, seed=5, size=0.13, drift=(0.1, -0.5, 0.9), life=0.9, k=0.7)
    fr = {'cam': c, 'items': items, **FZ.freezer_look(fr0, center=MILO07, radius=10)}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'blender': pt_px(c, tuple(top), 0.5)}
    return fr


def _tongue_pose(g, face='tongue_out', shiver=1.0, ice=1.0):
    p = {'pos': MILO07, 'yaw': 0.0, 'face': face, 'ice': ice}
    if shiver > 0:
        p = T.shiver(p, g, amp=shiver)
    p['face'] = face
    return p


def _s07_c(g):
    """b3: timelapse. calendar pages fly from fx_s07_flips, Milo shivers, everything frosts over."""
    tf = g - CUE['fx_s07_flips']
    ice = _ice07(g)
    p = _tongue_pose(g, 'tongue_out', 1.0, ice)
    fr0 = _frost07(g)
    c = aim(S07C_POS, FZL['milo_head'], S07C_FOV, S07C_HXY)
    c = zoom(c, punch(g - CUE['w_year7'], 4 * F, 0.12))
    c = shake_px(c, tf, 10, 0.25)
    rate = 14.0 if tf > 0 else 0.0
    items = _freezer(tf if tf > 0 else g, fr0, rate=rate) + T.avatar_items('milo', p) + \
        PF.blender_on_tongue('milo', p, spin_t=0.0, frost=max(0.3, fr0))
    fr = {'cam': c, 'items': items, **FZ.freezer_look(fr0)}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'cal': pt_px(c, FZL['calendar'], 1.5)}
    return fr


def _s07_d(g):
    """b4: close - the tongue frozen to the blender, which whirs on fx_s07_blender."""
    tb = g - CUE['s07_b4']
    tw = g - CUE['fx_s07_blender']
    p = _tongue_pose(g, 'tongue_out', 0.6, 1.0)
    spin = max(0.0, tw)
    vib = 1.0 if tw > 0 else 0.0
    u = smooth(tb / (CUE['s07_b5'] - CUE['s07_b4']))
    c = aim(add(S07D_POS, (0.0, 0.0, -0.4 * u)), T.head_center('milo', p), S07D_FOV, S07D_HXY)
    c = zoom(c, punch(g - CUE['w_blender7'], 4 * F, 0.14))
    if tw > 0:
        c = shake_px(c, tw % 0.5, 5, 0.5, freq=31, seed=tw)
    items = _freezer(g, 1.0) + T.avatar_items('milo', p) + PF.blender_on_tongue('milo', p, spin_t=spin * vib, frost=1.0)
    fr = {'cam': c, 'items': items, **FZ.freezer_look(1.0, center=MILO07, radius=8)}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'tongue': pt_px(c, T.tongue_tip('milo', p), 0.3)}
    return fr


def _s07_e(g):
    """b5: dead-still deadpan: 'Good - more surface area.'"""
    tb = g - CUE['s07_b5']
    p = {'pos': MILO07, 'yaw': 0.0, 'face': 'deadpan', 'ice': 1.0, 'tongue': 1.0,
         'blink': blink_at(tb, 9.0, 8.1)}
    c = aim(S07E_POS, T.head_center('milo', p), S07E_FOV, S07E_HXY)
    items = _freezer(CUE['s07_b5'], 1.0) + T.avatar_items('milo', p) + PF.blender_on_tongue('milo', p, frost=1.0)
    fr = {'cam': c, 'items': items, **FZ.freezer_look(1.0, center=MILO07, radius=8)}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'tongue': pt_px(c, T.tongue_tip('milo', p), 0.3)}
    return fr


def s07(t, g):
    if g < CUE['s07_b2']:
        return _s07_a(g)
    if g < CUE['s07_b3']:
        return _s07_b(g)
    if g < CUE['s07_b4']:
        return _s07_c(g)
    if g < CUE['s07_b5']:
        return _s07_d(g)
    return _s07_e(g)


#S08S09
# ================================================================== S08  the Pacific heatwave + WHOOSH + cue ball
PAC = I.PACIFIC
HOOK = np.array(PAC['hook'])
MILO08 = PAC['milo'][0]
MILO08_YAW = 45.0                      # turned 3/4 toward the cameras so his frozen face reads (set: -1)
FACE08 = np.array(PAC['face'])
HELI08 = np.array(PAC['heli'])
CREW2_DOOR = (2.05, 0.45, 0.9)        # heli-local seat point on the open door sill: parka2 sits in the doorway,
                                       # legs out (keeps the two parkas apart: platform + door)


def _crew2_spot():
    M = mat_trs(PAC['heli'], PAC['heli_rot'])
    p = (M @ np.array(list(CREW2_DOOR) + [1.0]))[:3]
    return tuple(float(v) for v in p), float(PAC['heli_rot'][0] + 90.0)


CREW = (('parka1', PAC['crew'][0]), ('parka2', _crew2_spot()))
HELI_IN = np.array([-1.0, -0.6, 11.0])      # world offset of the rig at the cut: big and near camera, right; it settles in by fx_s08_chopper
STEAM08 = 1.7

S08A_POS = tuple(np.array(I.CAMS['heli_wide']['target']) + 0.75 * (np.array(I.CAMS['heli_wide']['pos']) + np.array([0.0, -2.0, 4.0]) - np.array(I.CAMS['heli_wide']['target'])))
S08A_FOV = (46.0, 42.0)
S08A_TGT = tuple(np.array(I.CAMS['heli_wide']['target']) + np.array([0.0, -1.0, 0.0]))
S08B_POS = tuple(FACE08 + np.array([8.5, 3.0, 2.0]))      # dangle medium (sea below, crew left)
S08B_FOV = 44.0
S08B_HXY = (660, 610)
S08C_POS = tuple(FACE08 + np.array([8.0, 1.0, 1.0]))       # crowbar two-shot, open sky / sea on the right
S08C_FOV = 40.0
S08C_HXY = (660, 600)
S08D_POS = tuple(FACE08 + np.array([6.6, -0.7, 1.2]))        # WHOOSH medium-close: face >= 250 px, ring blows out past frame
S08D_FOV = 52.0
S08D_HXY = (640, 560)
CAM_EARTH = dict(I.CAMS['earth'])
RING_CYAN = (0, 222, 255)
RING_DEEP = (0, 96, 190)
RING_CORE = (170, 246, 255)


def _hook_hands(p, style='milo'):
    p = T.reach(p, 'r', tuple(HOOK + np.array([0.12, -0.12, 0.05])), style)
    return T.reach(p, 'l', tuple(HOOK + np.array([-0.12, -0.12, 0.05])), style)


def _milo08(g, face='tongue_out', sway=1.0, **kw):
    p = T.dangle({'pos': MILO08, 'yaw': MILO08_YAW, 'face': face, 'ice': 1.0}, g, sway)
    p.update(kw)
    p['face'] = face
    return _hook_hands(p)


def _blender_M(p, pull=0.0):
    """The same matrix props_fz.blender_on_tongue uses (so the popped blender starts exactly where it was)."""
    tip = np.array(T.tongue_tip('milo', p), float)
    d = np.array(T.face_forward('milo', p), float)
    d[1] = 0
    d = d / (np.linalg.norm(d) + 1e-9)
    base = tip + d * (0.22 + 0.9 * clamp(pull)) - np.array([0, 0.98, 0])
    return PF._upright_at(base, -d) @ rot_y(90)


def _crew_pose(i, g, face='angry', target=None, side='r', lean=0.0, ice=0.0):
    st, (pos, yaw) = CREW[i]
    q = {'pos': pos, 'yaw': yaw, 'face': face, 'bend': lean, 'blink': blink_at(g, 2.7, 0.9 * i), 'ice': ice}
    if i == 1:
        q = T.sit(q, seat_y=pos[1])
        q.update(bend=lean - 6, head_pitch=14, ice=ice, face=face)
    if target is not None:
        q = T.reach(q, side, tuple(target), st)
    return q


def _pac_rig(g, p, crew, extra=()):
    """Heli + hoist + platform (from pacific_items) + Milo + harness + crew + extra items."""
    base = I.pacific_items(g, STEAM08, heli=False)
    full = I.pacific_items(g, STEAM08, heli=True)
    rig = full[len(base):]
    rig += T.avatar_items('milo', p) + PF.harness('milo', p, cable_top=tuple(HOOK))
    for (st, _), q in zip(CREW, crew):
        rig += T.avatar_items(st, q)
    rig += list(extra)
    return base, rig


def _heat08(g, p, crew):
    """Heatwave: warm shimmer rising off the chopper and sweat drops flicking off Milo and the crew."""
    out = _smoke(tuple(HELI08 + np.array([0.0, 1.6, 1.8])), g, n=12, seed=21, k=0.35, drift=(0.0, 1.6, 0.0),
                 size=1.3, life=1.3, col=(255, 244, 222))
    heads = [np.array(T.head_center('milo', p))] + [np.array(T.head_center(CREW[i][0], c)) for i, c in enumerate(crew)]
    for j, h in enumerate(heads):
        for i in range(4):
            r = _rng(40 + j, i)
            u = ((g / 0.7) + i / 4 + r.uniform(0, 0.1)) % 1.0
            d = np.array([r.uniform(-1, 1), 0.0, r.uniform(-1, 1)])
            d = d / (np.linalg.norm(d) + 1e-6)
            q = h + np.array([0, 0.2, 0]) + d * (0.35 + 0.6 * u) + np.array([0, 0.5 * u - 1.6 * u * u, 0])
            out += FX._blob(tuple(q), 0.15, (150, 220, 255), alpha=0.9 * (1 - u), roll=30 * i)
    return out


def _s08_a(g):
    """b1-b2: the steaming Pacific; the chopper swings in with its dangling cargo (fx_s08_chopper)."""
    t0 = CUT['S08'][0]
    u = clamp((g - t0) / (CUE['fx_s08_chopper'] + 0.25 - t0))
    e = ease_out(u)
    off = HELI_IN * (1 - e)
    tr = g - (CUE['fx_s08_chopper'] + 0.25)
    bank = -16.0 * (1 - e) if tr < 0 else 7.0 * math.exp(-tr * 2.5) * math.sin(tr * 7.0)
    M = trans(*(HELI08 + off)) @ rot_z(bank) @ trans(*(-HELI08))
    p = _milo08(g)
    crew = [_crew_pose(0, g, 'worried'), _crew_pose(1, g, 'worried')]
    extra = PF.blender_on_tongue('milo', p, frost=1.0)
    base, rig = _pac_rig(g, p, crew, extra)
    v = smooth((g - t0) / (CUE['s08_b3'] - t0))
    c = cam(S08A_POS, S08A_TGT, lerp(S08A_FOV[0], S08A_FOV[1], v))
    c = zoom(c, punch(g - CUE['w_heatwave'], 4 * F, 0.08))
    items = base + _moved(rig + _heat08(g, p, crew), M)
    fr = {'cam': c, 'items': items, **I.pacific_look(radius=30)}
    pm = dict(p, pos=tuple((M @ np.array(list(MILO08) + [1.0]))[:3]))
    fr['_dbg'] = {'milo': face_px(c, 'milo', pm), 'heli': pt_px(c, tuple(HELI08 + off), 3.0)}
    return fr


def _s08_b(g):
    """b3: dangle medium: frozen Milo, blender on his tongue, hands on the hook; parka crew on the platform."""
    tb = g - CUE['s08_b3']
    p = _milo08(g)
    tip = np.array(T.tongue_tip('milo', p))
    crew = [_crew_pose(0, g, 'angry', tip + np.array([-0.25, -0.35, 0.1]), 'r'),
            _crew_pose(1, g, 'worried')]
    cb = PF.crowbar(m=T.hand_matrix('parka1', crew[0], 'r'))
    extra = PF.blender_on_tongue('milo', p, frost=1.0) + cb
    base, rig = _pac_rig(g, p, crew, extra)
    u = smooth(tb / (CUE['s08_b4'] - CUE['s08_b3']))
    c = aim(S08B_POS, T.head_center('milo', p), S08B_FOV * (1 - 0.05 * u), S08B_HXY)
    c = zoom(c, punch(g - CUE['w_pacific'], 4 * F, 0.08))
    fr = {'cam': c, 'items': base + rig, **I.pacific_look(radius=12)}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'crew1': face_px(c, 'parka1', crew[0]),
                  'crew2': face_px(c, 'parka2', crew[1])}
    return fr


def _s08_c(g):
    """b4: crowbar - POP on fx_s08_crowbar, the blender flies off to screen right through open sky."""
    tp = g - CUE['fx_s08_crowbar']
    p = _milo08(g, sway=0.6)
    tip = np.array(T.tongue_tip('milo', p))
    pull = 0.25 * smooth((g - CUE['s08_b4']) / 0.12) if tp < 0 else 0.25
    lean = 10 * smooth((g - CUE['s08_b4']) / 0.12) if tp < 0 else 10 - 22 * snap(tp, 3 * F, 0.3) * math.exp(-tp * 1.5)
    if tp < 0:
        tgt0 = tip + np.array([-0.25, -0.35, 0.1])
        face0 = 'angry'
    else:
        tgt0 = tip + np.array([-0.45, 0.15, 0.2]) * snap(tp, 3 * F) + np.array([-0.25, -0.35, 0.1])
        face0 = 'shocked'
    crew = [_crew_pose(0, g, face0, tgt0, 'r', lean=lean),
            _crew_pose(1, g, 'shocked' if tp > 0 else 'worried')]
    cb = PF.crowbar(m=T.hand_matrix('parka1', crew[0], 'r'))
    if tp < 0:
        bl = PF.blender(m=_blender_M(p, pull), frost=1.0)
        bpos = (_blender_M(p, pull) @ np.array([0, 0.5, 0, 1]))[:3]
    else:
        M0 = _blender_M(p, 0.25)
        c0 = (M0 @ np.array([0, 0.5, 0, 1]))[:3]
        v = np.array([2.2, 2.6, 2.2])
        bpos = c0 + v * tp + np.array([0, -3.2 * tp * tp, 0])
        R = trans(*bpos) @ rot_z(-620 * tp) @ rot_x(240 * tp) @ trans(*(-c0))
        bl = PF.blender(m=R @ M0, frost=1.0, spin_t=tp)
    base, rig = _pac_rig(g, p, crew, bl + cb)
    c = aim(S08C_POS, T.head_center('milo', p), S08C_FOV, S08C_HXY)
    c = shake_px(c, tp, 22, 0.3)
    ov = []
    if 0 <= tp < 0.4:
        ov.append(fx('pop', tp, xy=pt_px(c, tuple(tip)), size=170))
    fr = {'cam': c, 'items': base + rig, **I.pacific_look(radius=12), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'crew1': face_px(c, 'parka1', crew[0]),
                  'blender': pt_px(c, tuple(bpos), 0.6)}
    return fr


def _ring(center, R, width, color, alpha, n=72, h=0.25, e1=(1.0, 0.0, 0.0), e2=(0.0, 0.0, 1.0)):
    """Faceted ring band in the plane (e1, e2) (default flat on the ground).  Alpha-blended + unlit, so it stays
    CYAN over the bright hazy sky (an additive ring washes to white there)."""
    out = []
    if R <= 0.05 or alpha <= 0.01:
        return out
    c0, e1, e2 = np.array(center, float), np.array(e1, float), np.array(e2, float)
    nrm = np.cross(e1, e2)
    seg = 2 * math.pi * R / n * 1.08
    for i in range(n):
        a = 2 * math.pi * i / n
        rad = math.cos(a) * e1 + math.sin(a) * e2            # radial
        tan = -math.sin(a) * e1 + math.cos(a) * e2           # tangent
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2] = rad, nrm, tan
        M[:3, 3] = c0 + rad * R
        out.append({'kind': 'box', 'size': (width, h, seg), 'color': color, 'unlit': True, 'cast': False,
                    'alpha': alpha, 'emit': 1.0, 'm': M})
    return out


def _whoosh_items(tp, mouth, c):
    """The cyan shockwave: a ring at mouth height + a bigger ring racing over the sea + a cyan core burst."""
    out = []
    if tp < 0:
        return out
    u1 = clamp(tp / 0.75)
    R1 = 2.5 + 67.5 * (1 - (1 - u1) ** 2.2)                # open on frame 1: never a solid disc
    a1 = 0.95 * (1 - u1) ** 0.7
    dc = math.hypot(c['pos'][0] - mouth[0], c['pos'][2] - mouth[2])
    a1 *= clamp((R1 - dc - 1.5) / 3.0)                      # the mouth-level ring shows once it is past the lens (no slab)
    out += _ring(mouth, R1, 0.6 + 3.0 * u1, RING_CYAN, a1 * 0.7, h=0.3)
    out += _ring(mouth, R1 * 0.985, 0.25 + 0.8 * u1, RING_CORE, a1, h=0.2)
    u2 = clamp((tp - 0.06) / 0.85)
    R2 = 110.0 * (1 - (1 - u2) ** 2.0)
    a2 = 0.9 * (1 - u2) ** 0.8
    sea = (mouth[0], 0.6, mouth[2])
    out += _ring(sea, R2 * 1.02, 4.0 + 8.0 * u2, RING_DEEP, a2 * 0.6, n=96, h=0.5)
    out += _ring((sea[0], 0.75, sea[2]), R2, 3.0 + 6.0 * u2, RING_CYAN, a2 * 0.85, n=96, h=0.6)
    out += _ring((sea[0], 0.9, sea[2]), R2 * 0.99, 1.0 + 1.5 * u2, RING_CORE, a2, n=96, h=0.4)
    r, u, _ = _axes(c)                                      # a screen-facing ring bursting out of his mouth
    u3 = clamp(tp / 0.65)
    R3 = 1.1 + 8.4 * (1 - (1 - u3) ** 2.0)                 # already a visible ring around his mouth on frame 1
    a3 = (1 - u3) ** 0.6
    out += _ring(mouth, R3, 0.35 + 1.6 * u3, RING_CYAN, a3 * 0.9, n=64, h=0.3, e1=r, e2=u)
    out += _ring(mouth, R3 * 0.97, 0.15 + 0.5 * u3, RING_CORE, a3, n=64, h=0.2, e1=r, e2=u)
    if tp < 0.45:                                           # the blast core at his mouth (alpha, cyan)
        k = 1 - tp / 0.45
        out.append({'kind': 'quad', 'billboard': True, 'pos': tuple(mouth), 'size': (3.0 * (0.5 + tp), 3.0 * (0.5 + tp)),
                    'img': SL.P._radial('glow', RING_CYAN), 'tex_key': ('c_glow', RING_CYAN), 'unlit': True,
                    'cast': False, 'alpha': 0.7 * k})
    return out


def _s08_d(g):
    """b5: WHOOSH. anticipation inhale, then ON fx_s08_blizzard_peak: shake + cyan shockwave over the sea."""
    tp = g - CUE['fx_s08_blizzard_peak']
    if tp < 0:
        a = smooth((g - CUE['s08_b5']) / (CUE['fx_s08_blizzard_peak'] - CUE['s08_b5']))
        p = _milo08(g, 'eyes_squeeze', sway=0.3, head_pitch=-14 * a)
    else:
        p = _milo08(g, 'jaw_unhinged', sway=0.3, head_pitch=10 * snap(tp, 3 * F, 0.3), jaw=1.0)
    mouth = np.array(T.mouth_point('milo', p, out=0.3))
    ice = clamp((tp - 0.03) / 0.12) if tp > 0 else 0.0
    crew = [_crew_pose(0, g, 'shocked', None, lean=-12 * smooth(tp / 0.15), ice=ice),
            _crew_pose(1, g, 'shocked', None, lean=-12 * smooth(tp / 0.15), ice=ice)]
    extra = []
    if tp >= 0:
        fwd = np.array(T.face_forward('milo', p))
        extra += PF.frost_jet(tuple(mouth), tuple(fwd), tp, power=1.6, length=9.0, size=0.6, spread=0.3, n=12)
    base, rig = _pac_rig(g, p, crew, extra)
    c = aim(S08D_POS, T.head_center('milo', p), S08D_FOV, S08D_HXY)
    if tp >= 0:
        rig += _whoosh_items(tp, tuple(T.mouth_point('milo', p, out=0.05)), c)   # ring centred on his lips
    if tp < 0:
        c = shake_px(c, 0.1, 4, 1.0, freq=27)
    c = shake_px(c, tp, 60, 0.55, freq=17)
    c = zoom(c, -0.12 * snap(tp, 4 * F, 0.2) if tp > 0 else 0.06 * smooth((g - CUE['s08_b5']) / 0.18))
    ov = [flash(tp, RING_CYAN, 0.25)] if tp >= 0 else []
    if tp >= 0:
        ov.append(fx('speed', tp, dir='radial', xy=pt_px(c, tuple(mouth)), strength=max(0.0, 1 - tp / 0.6)))
    fr = {'cam': c, 'items': base + rig, **I.pacific_look(radius=30), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'mouth': pt_px(c, tuple(mouth), 1.0)}
    return fr


def _earth_k(g):
    b6, b7, wc = CUE['s08_b6'], CUE['s08_b7'], CUE['w_cue']
    if g < b7:
        return 0.78 * clamp((g - b6) / (b7 - b6))
    return 0.78 + 0.22 * smooth((g - b7) / (wc - b7))


def _s08_e(g):
    """b6-b7: SPACE - the cyan ring sweeps the globe, Earth -> cue ball (lands on w_cue, held)."""
    tb = g - CUE['s08_b6']
    k = _earth_k(g)
    c = dict(CAM_EARTH)
    c = zoom(c, 0.05 * smooth(tb / 2.5))
    c = zoom(c, punch(g - CUE['w_planet'], 4 * F, 0.06))
    c = zoom(c, punch(g - CUE['w_cue'], 4 * F, 0.14))
    c = shake_px(c, tb, 26, 0.4)
    c = shake_px(c, g - CUE['w_cue'], 14, 0.25, seed=2)
    items = I.earth_freeze(tb, k)
    ov = [flash(tb, RING_CYAN, 0.4)] if tb < 0.2 else []
    if g >= CUE['w_cue']:
        ov.append(fx('sparkle', g - CUE['w_cue'], xy=pt_px(c, add(I.EARTH_FZ['center'], (-9, 9, 20))), size=90))
    fr = {'cam': c, 'items': items, **I.earth_look(), 'overlay': ov}
    fr['_dbg'] = {'earth': pt_px(c, I.EARTH_FZ['center'], I.EARTH_FZ['r'])}
    return fr


def s08(t, g):
    if g < CUE['s08_b3']:
        return _s08_a(g)
    if g < CUE['s08_b4']:
        return _s08_b(g)
    if g < CUE['s08_b5']:
        return _s08_c(g)
    if g < CUE['s08_b6']:
        return _s08_d(g)
    return _s08_e(g)


# ================================================================== S09  Ice Age: the frozen city + the ice throne
IA = I.ICEAGE
THRONE09 = IA['throne']                    # props_fz.ice_throne (open sides, spike crown) replaces the set's crystal
THRONE09_ROT = (90.0, 0.0, 0.0)            # cluster throne: the set one walls in the whole background of the close-up
SEAT09 = (THRONE09[0] + 0.3, 1.45, THRONE09[2])   # hips 0.3 in front of the throne origin (props sheet recipe)
SEAT09_YAW = 90.0
FACE09 = tuple(float(v) for v in T.head_center('milo', T.sit_throne({'pos': SEAT09, 'yaw': SEAT09_YAW}, 1.45, 'r')))
FROST09 = 0.15
MAM_SCALE = 1.5
MAM_SPEED = 2.2 * MAM_SCALE                 # units / s (props_fz: ~2.2 x scale)
MAM_YAW = 90.0                              # walking +X (toward the street_wide camera)
MAM_AT_FREEZE = (-1.0, -25.0)               # x of each mammoth at CUE['freeze'] (lane z +4.5 / -4.5)
MAM_PHASE = (0.0, 0.37)
FINAL_CUP = 0.8                             # drink k held in the final frame (slushie raised beside the chin)

S09A_POS = (22.0, 7.0, 2.0)                 # street wide: throne centre, mammoths flanking, iced cars
S09A_TGT = (-10.0, 2.2, -0.4)
S09A_FOV = (54.0, 50.0)
S09B_POS = tuple(np.array(FACE09) + np.array([6.6, -0.1, 4.3]))     # throne medium (3/4)
S09B_FOV = 40.0
S09B_HXY = (470, 520)
S09C_POS0 = tuple(np.array(FACE09) + np.array([8.2, -0.4, 0.6]))    # final push start ...
S09C_POS1 = tuple(np.array(FACE09) + np.array([6.6, -0.5, 0.0]))   # ... and the freeze frame
S09C_FOV = (40.0, 38.0)
S09C_HXY0 = (400, 500)
S09C_HXY1 = (330, 470)


def _city(g):
    return I.frozen_city_items(g, throne=False) + PF.ice_throne(THRONE09, THRONE09_ROT)


def _mammoths(g):
    out = []
    for i, ((a, b), xf) in enumerate(zip(IA['mammoths'], MAM_AT_FREEZE)):
        x = xf - MAM_SPEED * (CUE['freeze'] - g)
        out += PF.woolly_mammoth((x, 0.0, a[2]), MAM_YAW, walk_t=g + MAM_PHASE[i], scale=MAM_SCALE, seed=i)
    return out


def _mam_pos(i, g):
    a, _ = IA['mammoths'][i]
    return (MAM_AT_FREEZE[i] - MAM_SPEED * (CUE['freeze'] - g), 5.5, a[2])


def _smile(items, p):
    """Deadpan face with a small closed smile: the deadpan line mouth swapped for a flat bar + two tiny upturned
    corners (toon has no closed deadpan smile)."""
    out = [it for it in items if not (it.get('kind') == 'box' and
                                      tuple(round(v, 4) for v in it.get('size', ())) == (0.09, 0.014, 0.012))]
    hm = T.head_matrix('milo', p)
    y = T.MOUTH_Y
    ink = (44, 32, 30)

    def bar(x, yy, w, roll):
        z = T._front_z(yy) + 0.008
        return T._flat(hm @ trans(x, yy, z) @ rot_z(roll), (w, 0.016, 0.012), ink, cast=False)
    return out + [bar(0, y, 0.07, 0), bar(-0.044, y + 0.008, 0.028, -32), bar(0.044, y + 0.008, 0.028, 32)]


def _milo09(g, k=0.0, face='deadpan', blink=0.0):
    p = T.sit_throne({'pos': SEAT09, 'yaw': SEAT09_YAW, 'face': face, 'frost': FROST09, 'blink': blink},
                     seat_y=SEAT09[1], cup='r')
    p = T.drink(p, 'r', k, 'milo')
    p['blink'] = blink
    return p


def _milo09_items(p, smile=False, straw=True):
    it = T.avatar_items('milo', p)
    if smile:
        it = _smile(it, p)
    return it + PF.slushie_in_hand('milo', p, 'r', straw=straw)


def _s09_a(g):
    """b1: 'Welcome back, Ice Age.' - street wide, two mammoths stroll past the iced cars."""
    t0 = CUT['S09'][0]
    u = smooth((g - t0) / (CUE['s09_b2'] - t0))
    p = _milo09(g, blink=blink_at(g - t0, 3.0, 1.0))
    c = cam(add(S09A_POS, (-1.2 * u, -0.2 * u, 0.0)), S09A_TGT, lerp(S09A_FOV[0], S09A_FOV[1], u))
    c = zoom(c, punch(g - CUE['w_ice9'], 4 * F, 0.08))
    items = _city(g) + _milo09_items(p) + _mammoths(g)
    fr = {'cam': c, 'items': items, **I.iceage_look(radius=40)}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'mam1': pt_px(c, _mam_pos(0, g), 3.0), 'mam2': pt_px(c, _mam_pos(1, g), 3.0)}
    return fr


def _sip_k(g):
    ts = g - CUE['fx_s09_sip']
    up = smooth((ts + 0.32) / 0.3)
    down = smooth((ts - 0.42) / 0.3)
    return up * (1 - down)


def _s09_b(g):
    """b2: throne medium - stiff, deadpan, a calm sip ON fx_s09_sip."""
    tb = g - CUE['s09_b2']
    p = _milo09(g, _sip_k(g), blink=blink_at(tb, 2.9, 2.4))
    u = smooth(tb / (CUE['s09_b3'] - CUE['s09_b2']))
    c = aim(add(S09B_POS, (-0.4 * u, 0.0, -0.3 * u)), T.head_center('milo', p), S09B_FOV, S09B_HXY)
    items = _city(g) + _milo09_items(p) + _mammoths(g)
    fr = {'cam': c, 'items': items, **I.iceage_look(center=SEAT09, radius=14)}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'mam2': pt_px(c, _mam_pos(1, g), 3.0)}
    return fr


def _s09_c(g):
    """b3: push to the medium-close; deadpan smile; mammoth behind; the frame at CUE['freeze'] is the thumbnail."""
    tb = g - CUE['s09_b3']
    gg = min(g, CUE['freeze'])
    u = ease_out(tb / (CUE['freeze'] - CUE['s09_b3']))
    p = _milo09(gg, FINAL_CUP * smooth(tb / 0.4), blink=0.0)
    c = aim(lerp(S09C_POS0, S09C_POS1, u), T.head_center('milo', p), lerp(S09C_FOV[0], S09C_FOV[1], u),
            lerp(S09C_HXY0, S09C_HXY1, u))
    items = _city(gg) + _milo09_items(p, smile=tb > 0.2, straw=False) + _mammoths(gg)
    ov = []
    tc = g - CUE['fx_s09_cheer']
    if tc > 0:
        ov.append(fx('sparkle', tc, xy=pt_px(c, add(FACE09, (-0.4, 1.6, -0.6))), size=110, n=3))
    fr = {'cam': c, 'items': items, **I.iceage_look(center=SEAT09, radius=12), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'mam2': pt_px(c, _mam_pos(1, gg), 3.0),
                  'cup': pt_px(c, tuple(np.array(T.hand_matrix('milo', p, 'r'))[:3, 3]), 0.5)}
    return fr


def s09(t, g):
    if g < CUE['s09_b2']:
        return _s09_a(g)
    if g < CUE['s09_b3']:
        return _s09_b(g)
    return _s09_c(g)


SHOTS = {'S07': s07, 'S08': s08, 'S09': s09}
