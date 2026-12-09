"""shots_c.py - ACT C, S07-S09: the year-long sneeze (apartment: pepper, clamp, timelapse, pollen, "Good"), launch
day in the stadium (aim, valve, BOOM, galaxy, Earth recoil) and the ending (icy Earth, Milo in the ice cube, the
frozen bystander's thumbs-up, the final freeze).
Owner: ANIMATOR C.  Pure functions of (t, g); every sync point comes from timing.CUE / CUT.
Every camera / placement is a module-level constant so the director can nudge a frame.  fr['_dbg'] = probe data.

Setups
    S07 A  cut              apartment medium: Milo rigid on a chair behind a plate of pepper; SNORT on fx_s07_snort
    S07 B  fx_s07_ratchet   close: the red vise clamp slams onto his nose, six ratchet jerks, eyes squeeze
    S07 C  s07_b3           timelapse wide: calendar (left) pages fly, window (right) day/night, head swells, vibrating
    S07 D  s07_b4           window + giant head: pollen clouds swirl outside, specks drift in
    S07 E  s07_b5           dead-still close on the boulder head: deadpan "Good"
    S08 A  cut              stadium wide (launch day), slow push
    S08 B  s08_b2           side profile: the head tilts back, face + probe aimed at the sky
    S08 C  s08_b3           valve: workers spin the wheel (fx_s08_valve), clamp opens, they sprint away flailing
    S08 D  fx_s08_boom      BOOM: white flash, shockwave ring, shake, probe up a white pillar, head back to normal
    S08 E  s08_b5           galaxy: the probe zips out (fx_s08_probe)
    S08 F  s08_b6           Earth recoils like a billiard ball on fx_s08_billiard
    S09 A  cut              icy Earth (crackle)
    S09 B  w_freezing/space ground wide: icy plain, star sky, wind, Milo frozen in the cube, bystander behind
    S09 C  s09_b2           two-shot: Milo blinks; the frozen bystander's stiff thumbs-up ON fx_s09_blessyou
    S09 D  s09_b3           push to the medium-close, deadpan smile -> FINAL FREEZE at CUE['freeze']
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project, trans, rot_x, rot_y, rot_z, mat_trs, scale_m
import toon as T
import props as P
import props_sn as SN
import set_ss as SS
import set_launch as L
import set_space as S

F = 1.0 / FPS
LIV = SS.LIVING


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
        k = 2 * d * math.tan(math.radians(c['fov']) / 2) / 1920.0      # world units per px at the target depth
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


# ================================================================== S07  the year-long sneeze (apartment)
CHAIR = (-0.6, 0.0, -906.0)            # seat centre under his hips (Milo faces +Z, toward the camera)
SEAT_Y = 1.6
TABLE = (-0.2, 0.0, -903.1)            # little side table in front of his knees
TABLE_TOP = 2.85
PEPPER_POS = (-0.2, TABLE_TOP, -903.0)
PEPPER_SCALE = 1.35
CHAIR_COL = (196, 70, 62)
TABLE_COL = (120, 84, 160)
# head growth across S07 (head_scale at the end of each beat)
HS_B2, HS_B3, HS_B4, HS_B5 = 1.35, 2.75, 3.3, 3.5
CLAMP_SIZE = 1.15                     # props_sn.clamp_on_nose size (head-relative)
N_CLICKS = 6
CLICK_DT = 0.17                        # ratchet click spacing (sound: six clicks in ~1.1 s)

# cameras (aimed so the head lands on the given screen point)
S07A_POS = (1.3, 4.0, -896.5)
S07A_FOV = (40.0, 35.0)               # slow push during b1
S07A_HXY = (560, 470)
S07B_POS = (1.2, 4.6, -900.8)
S07B_FOV = 36.0
S07B_HXY = (520, 600)
S07C_POS = (-0.3, 5.6, -889.5)
S07C_FOV = 64.0
S07C_HXY = (490, 700)               # where the (b3 start) head centre lands
S07C_REF = (CHAIR[0], 4.3, CHAIR[2])
S07D_POS = (-4.6, 5.2, -892.5)
S07D_FOV = 48.0
S07D_HXY = (340, 760)                  # head centre (window to its right)
S07E_POS = (0.1, 5.7, -896.0)
S07E_FOV = 56.0
S07E_HXY = (540, 640)

POLLEN_OUT = ((LIV['window'][0] - 5.5, LIV['window'][0] + 5.5), (3.4, 8.0), (-916.3, -914.6))
POLLEN_IN = ((LIV['window'][0] - 3.2, LIV['window'][0] + 2.0), (4.0, 7.2), (-913.0, -910.5))

_APT = None


def _apt_static():
    """The living room without the treadmill (and its belt) + Milo's chair and a little table."""
    global _APT
    if _APT is not None:
        return _APT
    if SS._L_STATIC is None:
        SS.living_items(0.0)
    inv = np.linalg.inv(SS._tm_m())
    keep = []
    for it in SS._L_STATIC:
        m = it.get('m')
        if m is not None and it.get('kind') != 'quad':
            o = np.asarray(m, float)[:3, 3]
            lo = inv @ np.array([o[0], o[1], o[2], 1.0])
            big = max(it.get('size', (0, 0, 0))) > 9 if 'size' in it else False
            rug = it.get('kind') == 'cyl' and float(it.get('radius', 0)) > 3
            if not big and not rug and abs(lo[0]) < 2.8 and -4.4 < lo[2] < 5.0 and o[1] < 4.3:
                continue
        keep.append(it)
    ch = []
    cx, _, cz = CHAIR
    ch.append({'kind': 'box', 'size': (1.7, 0.22, 1.6), 'color': CHAIR_COL, 'm': trans(cx, SEAT_Y - 0.11, cz - 0.15)})
    ch.append({'kind': 'box', 'size': (1.7, 2.6, 0.22), 'color': CHAIR_COL, 'm': trans(cx, SEAT_Y + 1.1, cz - 1.0)})
    ch.append({'kind': 'box', 'size': (1.9, 0.26, 0.3), 'color': (226, 96, 84), 'm': trans(cx, SEAT_Y + 2.45, cz - 1.0)})
    for sx in (-1, 1):
        for sz in (-1, 1):
            ch.append({'kind': 'box', 'size': (0.18, SEAT_Y - 0.2, 0.18), 'color': (150, 52, 48),
                       'm': trans(cx + sx * 0.7, (SEAT_Y - 0.2) / 2, cz - 0.15 + sz * 0.65)})
    tx, _, tz = TABLE
    ch.append({'kind': 'box', 'size': (2.2, 0.18, 1.3), 'color': TABLE_COL, 'm': trans(tx, TABLE_TOP - 0.09, tz)})
    ch.append({'kind': 'cyl', 'radius': 0.16, 'height': TABLE_TOP - 0.2, 'segments': 8, 'color': (90, 60, 120),
               'm': trans(tx, (TABLE_TOP - 0.2) / 2 + 0.1, tz)})
    ch.append({'kind': 'cyl', 'radius': 0.7, 'height': 0.12, 'segments': 10, 'color': (90, 60, 120),
               'm': trans(tx, 0.06, tz)})
    _APT = keep + ch
    return _APT


def _apt_items(t_cal=0.0, rate=0.0, month0=0, table=False):
    it = list(_apt_static())
    if not table:
        it = it[:-3]                                       # the little table goes once the pepper is gone
    return it + SS.calendar_items(t_cal, rate, month0)


def _hs07(g):
    """Head scale over S07 (1 -> 3.5), stepped up by each ratchet click in b2."""
    if g < CUE['fx_s07_ratchet']:
        return 1.0
    if g < CUE['s07_b3']:
        tr = g - CUE['fx_s07_ratchet']
        n = min(N_CLICKS, int(tr / CLICK_DT) + 1)
        return 1.0 + (HS_B2 - 1.0) * (n - 1 + smooth((tr - (n - 1) * CLICK_DT) / 0.08)) / N_CLICKS
    if g < CUE['s07_b4']:
        return lerp(HS_B2, HS_B3, smooth((g - CUE['s07_b3']) / (CUE['s07_b4'] - CUE['s07_b3'])) * 0.85
                    + 0.15 * (g - CUE['s07_b3']) / (CUE['s07_b4'] - CUE['s07_b3']))
    if g < CUE['s07_b5']:
        return lerp(HS_B3, HS_B4, ease_out((g - CUE['s07_b4']) / (CUE['s07_b5'] - CUE['s07_b4'])))
    return HS_B5


def _tint07(hs):
    return clamp((hs - 1.0) / (HS_B5 - 1.0)) ** 0.8


def _vib(g, amp):
    """Rigid high-frequency vibration offset (x, y, z) + roll."""
    if amp <= 0:
        return (0.0, 0.0, 0.0), 0.0
    a = 2 * math.pi * g
    return ((amp * (0.7 * math.sin(a * 23.0) + 0.3 * math.sin(a * 37.0 + 1.0)),
             amp * 0.4 * math.sin(a * 29.0 + 0.5), 0.0), amp * 18 * math.sin(a * 17.0 + 2.0))


def _milo07(g, face='deadpan', hs=None, vib=0.0, **kw):
    hs = _hs07(g) if hs is None else hs
    (dx, dy, dz), rl = _vib(g, vib)
    base = {'pos': CHAIR, 'yaw': 0.0, 'face': face, 'head_scale': hs, 'head_tint': _tint07(hs)}
    p = T.sit(base, seat_y=SEAT_Y)
    p['pos'] = add(p['pos'], (dx, dy, dz))
    p.update(arm_l=(30, 4), arm_r=(30, 4), elbow_l=40, elbow_r=40, bend=0.0, roll=rl)    # rigid, hands on knees
    p.update(kw)
    return p


def _clamp_items(p, open_=0.0, valve=0.0, M=None):
    items = SN.clamp_on_nose('milo', p, open=open_, valve_angle=valve, size=CLAMP_SIZE)
    return _moved(items, M) if M is not None else items


def _night_window(nk):
    """Navy night sky (+ moon glow) in the back window, 0..1."""
    if nk <= 0.01:
        return []
    wc = SS.WIN_C
    return [{'kind': 'box', 'size': (SS.WIN_W + 2.6, SS.WIN_H + 2.2, 0.05), 'color': (18, 24, 66), 'unlit': True,
             'cast': False, 'alpha': 0.94 * nk, 'm': trans(wc[0], wc[1], SS.LZ0 - 1.2)},
            {'kind': 'box', 'size': (0.05, 4.8, 6.8), 'color': (18, 24, 66), 'unlit': True, 'cast': False,
             'alpha': 0.94 * nk, 'm': trans(SS.LX1 + 0.6, 5.3, -901.75)},
            P.glow((wc[0] + 1.3, wc[1] + 1.1, SS.LZ0 - 1.0), 0.8, (240, 244, 255), 0.9 * nk)]


def _night_k(g):
    tf = g - CUE['fx_s07_flips']
    if tf <= 0:
        return 0.0, tf
    ph = tf * 2.4                                           # day/night cycles per second during the timelapse
    return clamp(0.5 - 0.8 * math.cos(2 * math.pi * ph)), tf


def _apt_look(nk=0.0, center=CHAIR, radius=12):
    lk = SS.living_look(0.0, center=center, radius=radius)
    if nk > 0:
        lk['light'] = dict(lk['light'], ambient=lk['light']['ambient'] * (1 - 0.28 * nk),
                           key=lk['light']['key'] * (1 - 0.5 * nk))
        lk['post'] = dict(lk['post'], grade=lerp((255, 252, 246), (190, 202, 255), nk))
    return lk


def _s07_a(g):
    """b1: pepper snort, medium."""
    t0 = CUT['S07'][0]
    ts = g - CUE['fx_s07_snort']
    k = smooth(ts / 0.8) if ts > 0 else 0.0
    face = 'deadpan' if ts < 0 else ('eyes_squeeze' if ts < 0.9 else 'shocked')
    lean = 10 * smooth((g - t0) / 0.25) * (1 - smooth(ts / 0.2)) if ts < 0.25 else 0.0
    jolt = -8 * snap(ts - 0.75, 3 * F, 0.3) * (1 - smooth((ts - 0.95) / 0.3)) if ts > 0.75 else 0.0
    p = _milo07(g, face=face, head_pitch=lean + jolt, blink=blink_at(g - t0, 2.6, 2.2))
    if ts > 0.9:
        p['look'] = (0.0, 0.4)
    tgt = T.nose_point('milo', p, out=0.04)
    u = smooth((g - t0) / (CUE['fx_s07_ratchet'] - t0))
    fov = lerp(S07A_FOV[0], S07A_FOV[1], u)
    c = aim(S07A_POS, T.head_center('milo', p), fov, S07A_HXY)
    c = zoom(c, punch(g - CUE['w_pepper'], 4 * F, 0.12))
    items = _apt_items(table=True) + T.avatar_items('milo', p) + SN.pepper_pile(PEPPER_POS, k, target=tgt, scale=PEPPER_SCALE)
    fr = {'cam': c, 'items': items, **_apt_look()}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'pepper': pt_px(c, PEPPER_POS, 0.6)}
    return fr


def _s07_b(g):
    """b2: the clamp slams on (fx_s07_ratchet), six ratchet jerks."""
    tr = g - CUE['fx_s07_ratchet']
    n = min(N_CLICKS, int(max(0.0, tr) / CLICK_DT) + 1)
    tc = tr - (n - 1) * CLICK_DT                      # time since the latest click
    jerk = math.exp(-tc * 22) * math.sin(tc * 60) if tr > 0 else 0.0
    p = _milo07(g, face='eyes_squeeze', head_pitch=-4 * jerk, head_yaw=3 * jerk)
    # clamp flies in from screen right over 3 frames, jaws snap shut on contact
    fly = 1 - ease_out(tr / (3 * F))
    off = trans(2.6 * fly, 0.5 * fly, 0.6 * fly)
    items = _apt_items() + T.avatar_items('milo', p) + \
        _clamp_items(p, open_=0.9 * fly, valve=-35 * (n - 1) - 35 * smooth(tc / 0.06), M=off)
    c = aim(S07B_POS, T.head_center('milo', p), S07B_FOV * (1 + 0.04 * smooth(tr / 1.2)), S07B_HXY)
    c = shake_px(c, tr, 18, 0.2)
    c = shake_px(c, tc, 6 if n > 1 else 0, 0.08, seed=n)
    ov = [fx('pop', tr, xy=pt_px(c, T.nose_point('milo', p)), size=150)] if 0 <= tr < 0.35 else []
    fr = {'cam': c, 'items': items, **_apt_look(), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'clamp': pt_px(c, T.nose_point('milo', p), 0.3)}
    return fr


def _s07_c(g):
    """b3: timelapse wide."""
    tb = g - CUE['s07_b3']
    nk, tf = _night_k(g)
    vib = 0.02 + 0.03 * smooth(tb / 1.5)
    p = _milo07(g, face='eyes_squeeze', vib=vib)
    c = aim(add(S07C_POS, (0.0, -0.2, -1.4 * smooth(tb / 2.1))), S07C_REF, S07C_FOV, S07C_HXY)
    c = zoom(c, punch(g - CUE['w_year7'], 4 * F, 0.12))
    rum = 4 + 6 * smooth(tb / 2.0)
    c = shake_px(c, (g * 7.3) % 0.25, rum, 1.0, freq=13.0)
    items = _apt_items(max(0.0, tf), 14.0 if tf > 0 else 0.0, 0) + T.avatar_items('milo', p) + \
        _clamp_items(p, valve=0) + _night_window(nk)
    fr = {'cam': c, 'items': items, **_apt_look(nk, radius=16)}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'calendar': pt_px(c, SS.CAL_C, SS.CAL_H / 2),
                  'window': pt_px(c, LIV['window'], SS.WIN_H / 2)}
    return fr


def _s07_d(g):
    """b4: pollen outside the window, the boulder head in the foreground."""
    tb = g - CUE['s07_b4']
    nk = 0.0
    p = _milo07(g, face='eyes_squeeze', vib=0.04, head_yaw=-6)
    c = aim(add(S07D_POS, (0.5 * smooth(tb / 1.1), 0, -0.6 * smooth(tb / 1.1))), T.head_center('milo', p),
            S07D_FOV, S07D_HXY)
    c = zoom(c, punch(g - CUE['w_hits'], 4 * F, 0.07))
    c = shake_px(c, (g * 7.3) % 0.25, 7, 1.0, freq=13.0)
    tc = g - CUE['fx_s07_flips']
    items = _apt_items(0.0, 0.0, 0) + T.avatar_items('milo', p) + _clamp_items(p) + _night_window(nk)
    items += SN.pollen_clouds(g * 1.4, region=POLLEN_OUT, n=26, scale=1.15)
    items += SN.pollen_clouds(g * 1.1 + 3.0, region=POLLEN_IN, n=7, seed=29, scale=0.55)
    fr = {'cam': c, 'items': items, **_apt_look(radius=16)}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'window': pt_px(c, LIV['window'], SS.WIN_H / 2)}
    return fr


def _s07_e(g):
    """b5: "Good - extra thrust." Dead still; only a tiny vibration of the head."""
    p = _milo07(g, face='deadpan', vib=0.012)
    p['look'] = (0.0, 0.0)
    pc = _milo07(CUE['s07_b5'], face='deadpan')          # camera solved once on the still pose
    c = aim(S07E_POS, T.head_center('milo', pc), S07E_FOV, S07E_HXY)
    items = _apt_items(0.0, 0.0, 0) + T.avatar_items('milo', p) + _clamp_items(p)
    items += SN.pollen_clouds(g * 1.4, region=POLLEN_OUT, n=26, scale=1.15)
    items += SN.pollen_clouds(g * 1.1 + 3.0, region=POLLEN_IN, n=7, seed=29, scale=0.55)
    fr = {'cam': c, 'items': items, **_apt_look(radius=12)}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p)}
    return fr


def s07(t, g):
    if g < CUE['fx_s07_ratchet']:
        return _s07_a(g)
    if g < CUE['s07_b3']:
        return _s07_b(g)
    if g < CUE['s07_b4']:
        return _s07_c(g)
    if g < CUE['s07_b5']:
        return _s07_d(g)
    return _s07_e(g)


# ================================================================== S08  launch day, BOOM, galaxy, Earth
ST = L.STADIUM
BIG = L.MILO_BIG
SMALL = dict(L.MILO_BIG, head_scale=1.0)
_CL0 = np.asarray(ST['clamp_m'], float)
_PR_REL = np.linalg.inv(_CL0) @ np.asarray(ST['probe_m'], float)      # probe relative to the clamp frame
HEAD = np.array(ST['head'], float)
NOSE = np.array(ST['nose'], float)
TILT0 = 38.0                         # head_pitch before "aim" (chin toward the chest -> face toward camera/feet)
S08A_CAM0 = cam((1021.0, 15.0, -14.0), (998.5, 3.2, 1.0), 46)     # high 3/4 from the feet side
S08A_CAM1 = cam((1018.0, 13.5, -11.5), (998.3, 3.4, 1.0), 42)
S08B_POS = (1005.0, 18.5, 1.5)        # the SKY's point of view: straight down onto the face, probe toward the lens
S08B_FOV = 52.0
S08B_HXY = (540, 860)
CAM_S08_VALVE = cam((1001.0, 18.0, 9.5), (999.5, 3.0, 2.7), 58, roll=-90)   # top-down, screen-up = his head
S08D_POS = (999.5, 7.5, -12.5)        # BOOM: low 3/4, floor ring reads as a ring, stands behind
S08D_HXY = (470, 940)
S08D_FOV = 66.0
BOOM_BIG_S = 0.3                      # giant head held this long into the blast, then snaps back
BOOM_RING_R = 34.0
BOOM_SHAKE_PX = 34
BOOM_SHAKE_DUR = 8 * F
PROBE_FRAC0, PROBE_FRAC1 = 0.08, 0.96
PROBE_GLOW = 60.0                     # glow sprite on the tiny probe (world units at the galaxy)
CAM_S08_GALAXY = dict(S.CAMS['galaxy'])
CAM_S08_EARTH = dict(S.CAMS['earth_recoil'], target=add(S.CAMS['earth_recoil']['target'], (0.0, 10.0, 0.0)))
RECOIL_MAX = 0.95


def _milo08(g, big=True, tilt=0.0, face='excited', **kw):
    p = dict(L.MILO_STADIUM_POSE, face=face, head_pitch=tilt, blink=blink_at(g, 2.4, 0.9))
    p.update(kw)
    return (BIG if big else SMALL), p


def _rig08(st, p, open_=0.0, valve=0.0, probe=True, t=0.0):
    """Big head + clamp + probe following the head (head_pitch)."""
    M = L.clamp_on_nose(st, p, side=-1)       # side -1 = the STADIUM clamp_m frame (wheel on +Z)
    items = T.avatar_items(st, p) + L.clamp_items(m=M, open=open_, valve_angle=valve)
    if probe:
        items += L.probe_items(m=M @ _PR_REL, t=t)
    return items, M


def _workers(g, mode='hold', tv=0.0, tr=0.0):
    out = []
    for i, ((pos, yaw), st) in enumerate(zip(ST['workers'], L.WORKER_STYLES)):
        if mode == 'hold' or tr <= 0:
            ph = 2 * math.pi * 2.2 * max(0.0, tv) + i * 2.1
            sp = 1.0 if tv > 0 else 0.0
            p = dict(L.WORKER_POSE, pos=pos, yaw=yaw,
                     arm_l=(84 + 14 * sp * math.sin(ph), -8 + 10 * sp * math.cos(ph)),
                     arm_r=(84 - 14 * sp * math.sin(ph), -8 - 10 * sp * math.cos(ph)),
                     face='angry' if tv <= 0 else 'scream', blink=blink_at(g, 2.7, i))
            out += T.avatar_items(st, p)
            continue
        # sprint away flailing (turn toward run_to in 3 frames, accelerate)
        dst = np.array(ST['run_to'][i], float)
        p0 = np.array(pos, float)
        d = dst - p0
        dyaw = math.degrees(math.atan2(d[0], d[2]))
        turn = smooth(tr / (3 * F))
        yw = yaw + ((dyaw - yaw + 180) % 360 - 180) * turn
        s = 0.5 * 9.0 * tr * tr if tr < 0.35 else 0.5 * 9.0 * 0.35 ** 2 + 3.2 * (tr - 0.35) + 0.0
        s = min(s, float(np.linalg.norm(d)))
        q = p0 + d / np.linalg.norm(d) * s
        p = T.flail({'pos': tuple(q), 'yaw': yw, 'face': 'scream', 'bend': 12}, tr + i * 0.21, speed=2.6)
        p['lift'] = 0.18 * abs(math.sin(2 * math.pi * 2.6 * (tr + i * 0.21)))
        out += T.avatar_items(st, p)
    return out


def _s08_a(g):
    """b1: stadium wide, launch day."""
    t0 = CUT['S08'][0]
    u = smooth((g - t0) / (CUE['s08_b2'] - t0))
    c = cam(lerp(S08A_CAM0['pos'], S08A_CAM1['pos'], u), lerp(S08A_CAM0['target'], S08A_CAM1['target'], u),
            lerp(S08A_CAM0['fov'], S08A_CAM1['fov'], u))
    c = zoom(c, punch(g - CUE['w_launch8'], 4 * F, 0.1))
    st, p = _milo08(g, tilt=TILT0, face='eyes_squeeze')
    rig, _ = _rig08(st, p, t=g)
    items = L.stadium_items(g) + rig + _workers(g)
    fr = {'cam': c, 'items': items, **L.stadium_look(center=ST['milo'], radius=40)}
    fr['_dbg'] = {'milo': face_px(c, st, p), 'probe': pt_px(c, ST['probe_base'], 3.0)}
    return fr


def _s08_b(g):
    """b2: they aim his face at the sky (head tips back on w_aim, hydraulic snap)."""
    ta = g - CUE['w_aim']
    k = snap(ta - 0.05, 8 * F, 0.12) if ta > 0.05 else 0.0
    st, p = _milo08(g, tilt=TILT0 * (1 - k), face='eyes_squeeze' if k < 0.9 else 'confident')
    rig, M = _rig08(st, p, t=g)
    c = aim(add(S08B_POS, (0.0, 0.0, -0.8 * smooth((g - CUE['s08_b2']) / 1.1))), HEAD, S08B_FOV, S08B_HXY)
    c = shake_px(c, ta - 0.05 - 8 * F, 10, 0.18)
    items = L.stadium_items(g) + rig + _workers(g)
    fr = {'cam': c, 'items': items, **L.stadium_look(center=ST['milo'], radius=20)}
    fr['_dbg'] = {'milo': face_px(c, st, p), 'probe_tip': pt_px(c, (M @ _PR_REL @ np.array([0, 3.4, 0, 1]))[:3])}
    return fr


def _s08_c(g):
    """b3: valve spin + jaws open, workers sprint away."""
    tv = g - CUE['fx_s08_valve']
    tr = g - CUE['w_clamp8'] + 0.12
    valve = 0.0 if tv < 0 else 720 * ease_in(min(tv, 0.5) / 0.5) * 0.5 + max(0.0, tv - 0.5) * 900
    open_ = 0.0 if tv < 0 else clamp((tv - 0.15) / 0.5) * 0.85
    st, p = _milo08(g, face='confident' if tv < 0.4 else 'eyes_squeeze')
    rig, M = _rig08(st, p, open_=open_, valve=valve, t=g)
    c = CAM_S08_VALVE
    c = zoom(c, punch(tv, 4 * F, 0.12))
    c = shake_px(c, (g * 9.1) % 0.3, 4 + 10 * clamp(tv / 0.6), 1.0, freq=17.0) if tv > 0 else c
    items = L.stadium_items(g) + rig + _workers(g, 'run' if tr > 0 else 'hold', tv, tr)
    ov = [fx('sweatdrops', tr, xy=pt_px(c, ST['workers'][1][0]), size=90)] if 0 < tr < 0.6 else []
    fr = {'cam': c, 'items': items, **L.stadium_look(center=ST['milo'], radius=20), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, st, p), 'wheel': pt_px(c, ST['wheel'], 0.8)}
    for i, (pos, _y) in enumerate(ST['workers']):
        fr['_dbg']['w%d' % i] = face_px(c, L.WORKER_STYLES[i], {'pos': pos})
    return fr


def _s08_d(g):
    """b4: BOOM. Giant red head for BOOM_BIG_S, then it snaps back to normal mid-blast; white cone + puffs erupt
    straight up from the nose carrying the probe; a floor-level white ring races across the stadium; workers tumble."""
    tb = g - CUE['fx_s08_boom']
    ks = smooth((tb - BOOM_BIG_S) / (3 * F))
    hs = lerp(L.STADIUM['head_scale'] * 1.06, 1.0, ks) if tb < BOOM_BIG_S + 3 * F else \
        1.0 - 0.12 * math.exp(-(tb - BOOM_BIG_S - 3 * F) * 14) * math.cos((tb - BOOM_BIG_S) * 40)
    st = dict(L.MILO_BIG, head_scale=hs)
    _s, p = _milo08(g, face='eyes_squeeze' if ks < 0.5 else 'shocked', tilt=0.0,
                    head_tint=0.9 * (1 - ks))
    p['blink'] = 0.0
    nose = np.array(T.nose_point(st, p), float)
    items = L.stadium_items(g) + T.avatar_items(st, p)
    up = np.array([0.0, 1.0, 0.0])
    yb = nose[1] + 3.0 + 12.0 * tb + 45.0 * tb * tb             # probe base, riding the top of the pillar
    H = max(2.0, yb - nose[1] - 0.2)                          # pillar height
    rad = 0.35 + 0.1 * H                                      # cone opens upward
    items.append({'kind': 'cone', 'radius': rad, 'height': H, 'segments': 9, 'color': (255, 255, 255),
                  'emit': 0.85, 'alpha': 0.92, 'cast': False, 'm': trans(*(nose + up * (H / 2))) @ rot_x(180)})
    items.append({'kind': 'cone', 'radius': rad * 0.6, 'height': H * 0.9, 'segments': 9, 'color': (210, 236, 255),
                  'emit': 1.0, 'alpha': 0.7, 'cast': False, 'm': trans(*(nose + up * (H * 0.45))) @ rot_x(180)})
    items += SN.jet(nose + up * 0.3, (0, 1, 0), tb, power=2.4, length=H * 0.75, size=1.4, n=26, spread=0.08,
                    rate=2.4, seed=5)
    # probe riding the top of the pillar
    Mp = trans(nose[0], yb, nose[2]) @ rot_y(200 * tb) @ scale_m(1.6)
    items += L.probe_items(m=Mp, t=g)
    # floor ring across the stadium + a second ring up the column
    items += SN.shockwave_ring((nose[0], ST['plat_y'] + 0.3, nose[2]), (0, 1, 0), tb, radius_max=BOOM_RING_R,
                               life=0.7)
    items += SN.shockwave_ring(nose + up * 5.0, (0, 1, 0), tb - 0.05, radius_max=12.0, life=0.5, seed=2)
    items.append(L.sprite(nose + up * 1.0, 5.0 * (1 - smooth(tb / 0.15)) + 2.5, (255, 255, 255),
                          0.85 * (1 - smooth(tb / 0.25))))
    # workers tumbling through the air, blown outward
    for i, ((pos, yaw), wst) in enumerate(zip(ST['workers'], L.WORKER_STYLES)):
        tr = g - CUE['w_clamp8'] + 0.12
        d = np.array(ST['run_to'][i], float) - np.array(pos, float)
        d /= np.linalg.norm(d)
        q = np.array(pos, float) + d * (2.5 + 3.2 * tr + 16.0 * ease_out(tb / 0.5))
        q[1] = ST['plat_y'] + 5.5 * math.sin(math.pi * clamp(tb / 0.75)) + 0.4
        wp = T.flail({'pos': tuple(q), 'yaw': yaw + 140 * tb * (1 if i % 2 else -1), 'face': 'scream',
                      'roll': (300 + 60 * i) * tb, 'pitch': -120 * tb, 'pivot': (0.0, 2.7, 0.0), 'ground': False},
                     tb + i * 0.2, speed=3.0)
        items += T.avatar_items(wst, wp)
    c = aim(S08D_POS, T.head_center(L.MILO_BIG, p), S08D_FOV, S08D_HXY)
    c = zoom(c, -0.1 * (1 - ease_out(tb / 0.3)))           # blown back a touch, then settles
    c = shake_px(c, tb, BOOM_SHAKE_PX, BOOM_SHAKE_DUR, freq=11.0)
    ov = [flash(tb, 'white', 0.95), fx('speed', tb, dir='up', strength=0.8 - 0.6 * smooth(tb / 0.7))]
    fr = {'cam': c, 'items': items, **L.stadium_look(center=ST['milo'], radius=40), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, st, p), 'probe': pt_px(c, (nose[0], yb, nose[2]), 3.0),
                  'ring': pt_px(c, (nose[0] + BOOM_RING_R * 0.6, ST['plat_y'], nose[2]))}
    return fr


def _probe_k(g):
    tz = g - CUE['fx_s08_probe']
    if tz < 0:
        return PROBE_FRAC0 + 0.06 * smooth((g - CUE['s08_b5']) / (CUE['fx_s08_probe'] - CUE['s08_b5']))
    return lerp(PROBE_FRAC0 + 0.06, PROBE_FRAC1, ease_in(clamp(tz / 0.55)) * 0.4 + 0.6 * smooth(tz / 0.55))


def _s08_e(g):
    """b5: the probe leaves the Milky Way."""
    tb = g - CUE['s08_b5']
    c = CAM_S08_GALAXY
    c = cam(c['pos'], c['target'], c['fov'] * (1 - 0.06 * smooth(tb / 1.2)))
    tz = g - CUE['fx_s08_probe']
    c = zoom(c, punch(tz, 3 * F, 0.08))
    items = S.space_scene(g, 'galaxy', probe=_probe_k(g), spin=8.0 * tb)
    ppos, _m = S.probe_path(_probe_k(g))
    items.append(L.sprite(ppos, PROBE_GLOW, (255, 236, 190), 0.95))
    items.append(L.sprite(ppos, PROBE_GLOW * 0.45, (255, 255, 255), 1.0))
    ov = [fx('speed', tz, dir='radial', strength=0.6 * (1 - smooth((tz - 0.3) / 0.4)))] if tz > 0 else []
    fr = {'cam': c, 'items': items, **S.SPACE_LOOK, 'overlay': ov}
    pos, _m = S.probe_path(_probe_k(g))
    fr['_dbg'] = {'probe': pt_px(c, pos, 3.0), 'galaxy': pt_px(c, S.GALAXY['center'], S.GALAXY['r'] * 0.3)}
    return fr


def _s08_f(g):
    """b6: Earth knocked out of orbit like a billiard ball."""
    tk = g - CUE['fx_s08_billiard']
    k = RECOIL_MAX * (ease_out(tk / 0.9) if tk > 0 else 0.0)
    c = dict(CAM_S08_EARTH)
    c = zoom(c, punch(tk, 3 * F, 0.12))
    c = shake_px(c, tk, 26, 7 * F, freq=12.0)
    items = S.space_scene(g, 'earth', recoil=k, blast_t=tk if tk > 0 else -1.0)
    items = _cull_band(items, c)
    ov = [flash(tk, 'white', 0.6), fx('speed', tk, dir='radial', strength=0.7 * (1 - smooth((tk - 0.4) / 0.5)))] \
        if tk > 0 else []
    fr = {'cam': c, 'items': items, **S.SPACE_LOOK, 'overlay': ov}
    E = np.array(S.SPACE_EARTH['center']) + np.array(S.SPACE_EARTH['recoil_dir']) * S.SPACE_EARTH['recoil_dist'] * k
    fr['_dbg'] = {'earth': pt_px(c, tuple(E), S.SPACE_EARTH['r'])}
    return fr


BAND_CULL = (1080, 1345)


def _cull_band(items, c):
    """Drop small loose items (blast puffs) whose centre projects into the caption band."""
    out = []
    for it in items:
        m = it.get('m')
        if m is not None and it.get('kind') in ('cyl', 'cone'):
            o = np.asarray(m, float)[:3, 3]
            y = project(c, tuple(o))[1]
            if BAND_CULL[0] - 40 < y < BAND_CULL[1]:
                continue
        out.append(it)
    return out


def s08(t, g):
    if g < CUE['s08_b2']:
        return _s08_a(g)
    if g < CUE['s08_b3']:
        return _s08_b(g)
    if g < CUE['fx_s08_boom']:
        return _s08_c(g)
    if g < CUE['s08_b5']:
        return _s08_d(g)
    if g < CUE['s08_b6']:
        return _s08_e(g)
    return _s08_f(g)


# ================================================================== S09  frozen Earth, the ending
ICE_C = np.array([-3000.0, 0.0, 0.0])
MILO09 = (float(ICE_C[0]), 0.0, float(ICE_C[2]))
MILO09_YAW = 0.0
BYST = 'mourner1'                      # old man with the fedora, from the funeral
BYST_POS = (float(ICE_C[0]) + 3.3, 0.0, float(ICE_C[2]) - 5.5)
BYST_YAW = -60.0                       # turned toward Milo
BYST_HAND = 'r'                        # the fist out front, toward the lens
CUBE_PAD = 0.22
CUBE_TOP_PAD = 0.16
CUBE_W = 1.45                          # snug block so the bystander reads beside it in the close
CAM_S09_EARTH = dict(S.CAMS['earth_ice'])
S09B_POS = (ICE_C[0] + 2.0, 3.6, 17.0)     # ground wide
S09B_FOV = 46.0
S09B_HXY = (470, 760)
S09C_POS = (ICE_C[0] - 1.5, 4.7, 10.0)     # two-shot
S09C_FOV = 40.0
S09C_HXY = (340, 650)
S09D_POS0 = (ICE_C[0] - 1.2, 4.9, 9.0)     # final push start ...
S09D_POS1 = (ICE_C[0] - 1.0, 4.85, 6.2)   # ... and the freeze frame
S09D_FOV = (40.0, 39.0)
S09D_HXY0 = (400, 650)
S09D_HXY1 = (350, 650)
SKY09 = {'top': (3, 5, 22), 'horizon': (20, 32, 86), 'bottom': (18, 28, 78), 'stars': 1.0}
LIGHT09 = {'dir': (0.45, -0.8, -0.55), 'ambient': 0.44, 'key': 0.78, 'color': (255, 252, 246),
           'ambient_color': (140, 170, 255)}
POST09 = {'bloom': 0.3, 'vignette': 0.26, 'grade': (255, 255, 255), 'saturation': 1.18}
FROST09 = 0.45                         # cold tint, but tee / skin / hair still read
CUBE_ALPHA = (0.08, 0.28, 0.24)        # front pane, back pane, side panes (kit: 0.26 / 0.5 / 0.42)

_ICE_STATIC = None


def _ice_static():
    global _ICE_STATIC
    if _ICE_STATIC is not None:
        return _ICE_STATIC
    out = SN.ice_sheet(tuple(ICE_C), (180.0, 180.0), n=18)
    r = _rng(901)
    # faceted snow mounds + ice ridges at mid / far distance (clear of the cast area)
    for i in range(34):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(9.0, 70.0)
        x, z = ICE_C[0] + math.cos(a) * d, ICE_C[2] - abs(math.sin(a)) * d - 4.0
        if abs(x - ICE_C[0]) < 6 and z > ICE_C[2] - 12:
            continue
        s = r.uniform(1.2, 4.0) * (1 + d / 50)
        col = (226, 238, 250) if i % 3 else (196, 222, 246)
        g = L.rock_geo(100 + i, 1, 0.2, (1.0, r.uniform(0.35, 0.7), 1.0))
        out.append(L._mi(g, mat_trs((x, -0.2 * s, z), (r.uniform(0, 90), 0, 0), (s, s, s)), col, cast=True))
    # ice spikes / shards
    for i in range(26):
        a = r.uniform(0.1, math.pi - 0.1)
        d = r.uniform(7.0, 40.0)
        x, z = ICE_C[0] + math.cos(a) * d * 1.3, ICE_C[2] - math.sin(a) * d - 3.0
        h = r.uniform(1.2, 4.5)
        out.append({'kind': 'cone', 'radius': h * 0.22, 'height': h, 'segments': 5,
                    'color': (170, 214, 246) if i % 2 else (210, 236, 255), 'alpha': 0.92, 'emit': 0.15,
                    'm': mat_trs((x, h / 2, z), (r.uniform(0, 90), r.uniform(-14, 14), r.uniform(-14, 14)))})
    # small snow lumps near the cast
    for i in range(14):
        x = ICE_C[0] + r.uniform(-7, 7)
        z = ICE_C[2] + r.uniform(-10, 4)
        if abs(x - ICE_C[0]) < 2.2 and abs(z - ICE_C[2]) < 2.2:
            continue
        if abs(x - BYST_POS[0]) < 1.2 and abs(z - BYST_POS[2]) < 1.2:
            continue
        s = r.uniform(0.3, 0.8)
        g = L.rock_geo(300 + i, 1, 0.25, (1.0, 0.5, 1.0))
        out.append(L._mi(g, mat_trs((x, 0.0, z), (r.uniform(0, 90), 0, 0), (s, s, s)), (238, 246, 255)))
    _ICE_STATIC = out
    return out


def _snow(c, t, n=70, seed=7, k=1.0, avoid=()):
    """Wind-blown snow streaks in front of the camera (thin white slivers racing to screen right)."""
    if k <= 0:
        return []
    r, u, d = _axes(c)
    f = (np.array(c['target']) - np.array(c['pos'])) / d
    P0 = np.array(c['pos'])
    out = []
    for i in range(n):
        q = _rng(seed, i)
        dep = q.uniform(3.0, 22.0)
        half_w = dep * math.tan(math.radians(c['fov']) / 2) * 0.5625 * 1.3
        sp = q.uniform(14, 26)
        x0 = q.uniform(-half_w, half_w)
        x = -half_w + ((x0 + half_w + sp * t) % (2 * half_w))
        y = q.uniform(-1.0, 1.0) * dep * math.tan(math.radians(c['fov']) / 2)
        p = P0 + f * dep + r * x + u * (y - 0.15 * x)
        L_ = q.uniform(0.3, 0.9) * dep * 0.06
        M = np.eye(4)
        M[:3, 0] = r
        M[:3, 1] = u
        M[:3, 2] = -f
        M[:3, 3] = p
        sx, sy = project(c, tuple(p))[:2]
        if any((sx - ax) ** 2 + (sy - ay) ** 2 < ar * ar for ax, ay, ar in avoid):
            continue                                         # keep streaks off the faces
        out.append({'kind': 'box', 'size': (L_, 0.012 * dep ** 0.6, 0.01), 'color': (250, 252, 255), 'unlit': True,
                    'cast': False, 'alpha': 0.55 * k * q.uniform(0.5, 1.0), 'm': M @ rot_z(-8)})
    return out


def _faces(c, p, pb):
    a = face_px(c, 'milo', p)
    b = face_px(c, BYST, pb)
    return ((a[0], a[1], a[2] * 0.75), (b[0], b[1], b[2] * 0.75))


def _milo09(g, face='deadpan', blink=0.0):
    return {'pos': MILO09, 'yaw': MILO09_YAW, 'face': face, 'frost': FROST09, 'blink': blink,
            'arm_l': (0, 3), 'arm_r': (0, 3), 'elbow_l': 4, 'elbow_r': 4}


def _cube09(p):
    pos, size = SN.ice_cube_for('milo', p, pad=CUBE_PAD)
    top = T.head_peak('milo', p)[1] + CUBE_TOP_PAD
    return pos, (CUBE_W, top - pos[1], size[2])


def _byst09(g):
    tb = g - CUE['fx_s09_blessyou']
    k = snap(tb, 4 * F, 0.15) if tb > 0 else 0.0
    p = {'pos': BYST_POS, 'yaw': BYST_YAW, 'face': 'deadpan', 'frost': FROST09, 'arm_l': (2, 6), 'arm_r': (2, 6)}
    if k > 0:
        p = T.thumbs_up(p, BYST_HAND, k=min(1.0, k))
        if k > 1.0:                                            # overshoot on the snap: arm a touch higher
            f, a = p['arm_' + BYST_HAND]
            p['arm_' + BYST_HAND] = (f * k, a)
        p['hand_' + BYST_HAND] = 'thumb'
    ms = tb if 0 < tb < 0.62 else -1
    if ms > 0:
        p['mouth'] = 0.45 * abs(math.sin(ms * 2 * math.pi * 3.2))
    return p


def _ice_look(center=MILO09, radius=16):
    return {'sky': dict(SKY09), 'light': dict(LIGHT09), 'post': dict(POST09),
            'shadows': {'strength': 0.5, 'radius': radius, 'soft': 1.3, 'center': tuple(center)}}


def _ice_scene(g, p, pb, crack=0.0):
    pos, size = _cube09(p)
    cube = SN.ice_cube(pos, size, crack=crack, seed=1)
    for i, a in enumerate((CUBE_ALPHA[0], CUBE_ALPHA[1], CUBE_ALPHA[2], CUBE_ALPHA[2])):
        cube[i] = dict(cube[i], alpha=a)                         # less haze on the panes, edges stay bright
    milo = T.avatar_items('milo', p)
    if p.get('face') == 'smile':
        milo = _smile(milo, p)
    return list(_ice_static()) + milo + T.avatar_items(BYST, pb) + cube


def _smile(items, p):
    """Deadpan face with a small closed smile: the 'deadpan' line mouth swapped for a flat bar + two tiny
    upturned corners (toon has no closed-smile mouth)."""
    q = dict(p, face='deadpan')
    out = [it for it in T.avatar_items('milo', q)
           if not (it.get('kind') == 'box' and tuple(it.get('size', ())) == (0.09, 0.014, 0.012))]
    hm = T.head_matrix('milo', q)
    y = T.MOUTH_Y
    ink = (52, 44, 50)

    def bar(x, yy, w, roll):
        z = T._front_z(yy) + 0.008
        return T._flat(hm @ trans(x, yy, z) @ rot_z(roll), (w, 0.015, 0.012), ink, cast=False)
    out += [bar(0, y, 0.066, 0), bar(-0.041, y + 0.007, 0.026, -32), bar(0.041, y + 0.007, 0.026, 32)]
    return out


def _hat_snow(pb):
    hp = T.head_peak(BYST, pb)
    return [{'kind': 'box', 'size': (0.62, 0.1, 0.5), 'color': (246, 250, 255), 'm': trans(hp[0], hp[1] + 0.06, hp[2])}]


def _s09_a(g):
    """icy Earth on the crackle."""
    tc = g - CUT['S09'][0]
    ice = lerp(0.55, 1.0, ease_out(tc / 0.3))
    c = dict(CAM_S09_EARTH)
    c = zoom(c, -0.06 * smooth(tc / 0.8))
    c = shake_px(c, g - CUE['fx_s09_crackle'], 14, 0.25)
    items = S.space_scene(g, 'earth', ice=ice, moon=False, orbit=False)
    ov = [fx('snap', g - CUE['fx_s09_crackle'], xy=pt_px(c, S.SPACE_EARTH['center']), size=260),
          flash(g - CUE['fx_s09_crackle'], (200, 236, 255), 0.5)]
    fr = {'cam': c, 'items': items, **S.SPACE_LOOK, 'overlay': ov}
    fr['_dbg'] = {'earth': pt_px(c, S.SPACE_EARTH['center'], S.SPACE_EARTH['r'])}
    return fr


def _s09_b(g):
    """ground wide."""
    t0 = _cut_ground()
    tb = g - t0
    p = _milo09(g)
    pb = _byst09(g)
    c = aim(add(S09B_POS, (0.4 * smooth(tb / 0.9), -0.2 * smooth(tb / 0.9), -1.2 * smooth(tb / 0.9))),
            T.head_center('milo', p), S09B_FOV, S09B_HXY)
    items = _ice_scene(g, p, pb) + _snow(c, g, 60, avoid=_faces(c, p, pb))
    fr = {'cam': c, 'items': items, **_ice_look(radius=24)}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'byst': face_px(c, BYST, pb)}
    return fr


def _s09_c(g):
    """two-shot: Milo blinks, bystander thumbs-up on fx_s09_blessyou."""
    tb = g - CUE['s09_b2']
    tbl = g - (CUE['w_bless'] - 0.3)
    bl = math.sin(math.pi * tbl / 0.3) if 0 < tbl < 0.3 else 0.0
    p = _milo09(g, blink=bl)
    pb = _byst09(g)
    c = aim(add(S09C_POS, (0.25 * smooth(tb / 2.0), 0.0, -0.7 * smooth(tb / 2.0))), T.head_center('milo', p),
            S09C_FOV, S09C_HXY)
    c = zoom(c, punch(g - CUE['fx_s09_blessyou'], 4 * F, 0.08))
    items = _ice_scene(g, p, pb) + _snow(c, g, 50, avoid=_faces(c, p, pb))
    fr = {'cam': c, 'items': items, **_ice_look(radius=14)}
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'byst': face_px(c, BYST, pb),
                  'thumb': pt_px(c, T.hand_matrix(BYST, pb, BYST_HAND)[:3, 3], 0.25)}
    return fr


def _s09_d(g):
    """push to the medium-close; deadpan smile; the frame at CUE['freeze'] is the final freeze."""
    tb = g - CUE['s09_b3']
    u = ease_out(tb / (CUE['freeze'] - CUE['s09_b3']))
    p = _milo09(g, face='smile' if tb > 0.25 else 'deadpan')
    pb = _byst09(g)
    c = aim(lerp(S09D_POS0, S09D_POS1, u), T.head_center('milo', p), lerp(S09D_FOV[0], S09D_FOV[1], u),
            lerp(S09D_HXY0, S09D_HXY1, u))
    items = _ice_scene(g, p, pb) + _snow(c, min(g, CUE['freeze']), 24, k=0.7, avoid=_faces(c, p, pb))
    fr = {'cam': c, 'items': items, **_ice_look(radius=12)}
    pos, size = _cube09(p)
    fr['_dbg'] = {'milo': face_px(c, 'milo', p), 'byst': face_px(c, BYST, pb),
                  'thumb': pt_px(c, T.hand_matrix(BYST, pb, BYST_HAND)[:3, 3], 0.25),
                  'cube_top': pt_px(c, (pos[0], pos[1] + size[1], pos[2] + size[2] / 2))}
    return fr


def _cut_ground():
    return 0.5 * (CUE['w_freezing'] + CUE['w_space9'])


def s09(t, g):
    if g < _cut_ground():
        return _s09_a(g)
    if g < CUE['s09_b2']:
        return _s09_b(g)
    if g < CUE['s09_b3']:
        return _s09_c(g)
    return _s09_d(g)


SHOTS = {'S07': s07, 'S08': s08, 'S09': s09}
