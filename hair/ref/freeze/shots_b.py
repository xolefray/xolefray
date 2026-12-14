"""shots_b.py - ACT B, S04-S06: flashbang -> ice cube, the UN raft + glacier + dancing bears, July melt.
Owner: ANIMATOR B.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  Cameras / placements are module-level
constants (CAM_*, *_OFF, *_FOV, *_HXY ...) so the director can nudge them.  fr['_dbg'] carries measured faces.

Setups
    S04 A  cut              frozen store, Milo 3/4 medium (brow icicles, frost .3): the flashbang arcs in past the
                            lens, its pin pings off ON fx_s04_pin, it slows to a slo-mo hang beside his face; ON
                            fx_s04_puff one casual puff (small frost jet) hits it, zoom punch
    S04 B  puff+FB_CUT_B    close on the hanging flashbang beside his face: frost creeps over it, the translucent
                            ice cube POPS around it (flashbang_ice k 0->1) on s04_b3, it starts to drop
    S04 C  CUE_C            high medium: the cube falls past him and CLINKS on the tiles ON fx_s04_clink (bounce,
                            chips, sparkle, small shake), Milo looks down at it
    S04 D  s04_b4           "Fuck." worried close-up, dead still
    S05 A  cut (scratch)    ARCTIC close, Milo faces us (glacier side behind): worried -> brows SNAP up excited on
                            fx_s05_scratch with a zoom punch
    S05 B  s05_b2           raft_wide: Milo alone on the tiny raft, slow push, punch on w_caps
    S05 C  s05_b3           medium-close: iced latte held up big, straw to his lips ON fx_s05_slurp
    S05 D  s05_b4           raft_wide-ish: inhale (anticipation), huge frost breath from fx_s05_gust, ON
                            fx_s05_gust_peak the glacier SLAMS out (0->1), white flash + heavy shake
    S05 E  s05_b6           glacier_wide (reframed: raft high enough, nothing under the band): hold, slow drift
    S05 F  s05_b7           on the slab: three polar bears POP in (staggered) and flail-dance (scale 1.15)
    S05 G  s05_b8           Milo turns to us, SMUG, glacier + dancing bears behind him, brass sparkle
    S06 A  cut              same close: worried (glacier behind), "Wait, fuck"
    S06 B  s06_b2           OVERHEAD (heat_look): sun beams down, the slab melts (0->1) from fx_s06_sizzle
    S06 C  MELT_CLOSE       low 3/4 on the last floe: ONE annoyed polar bear glares up at the sun
    S06 D  s06_b3           "Perfect." snap to grin_wide, slow push-in under fx_s06_riser (face >= 450 px)
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project
import toon
import props_fz as PF
import set_gas as S
import set_arctic as A
from set_gas import GAS
from set_arctic import ARCTIC

F = 1.0 / FPS
MILO = 'milo'

# ================================================================== placements + cameras (director-tweakable)
_MHG = GAS['milo_head']                         # (8.5, 4.72, -15.2) Milo's head in the store
# S04 A: 3/4 medium from his front-left, the flashbang arrives past the lens from the door side
S04A_OFF = (-2.6, 0.55, 6.6)                    # camera offset from his head
S04A_FOV = 44.0
S04A_HXY = (640, 560)                           # his head lands here
FB_HANG_XY = (300, 520)                         # where the flashbang hangs on S04 A's screen
FB_HANG_DEPTH = 4.6                             # ... at this distance from the S04 A lens
FB_ENTRY_XY = (-260, 330)                       # off-screen upper-left of S04 A where the arc starts
FB_ENTRY_DEPTH = 9.0
FB_APEX = 0.5
FB_SCALE = 1.5
FB_K_PIN = 0.50                                 # path fraction at fx_s04_pin (enters the frame then)
FB_K_PUFF = 0.975                               # path fraction at fx_s04_puff (slo-mo hang)
S04A_PUNCH = 0.14
# S04 B: close on the freezing flashbang (his face screen-right)
FB_CUT_B = 0.26                                 # s after fx_s04_puff
S04B_OFF = (0.0, 0.5, 6.9)                    # camera offset from the flashbang hang point
S04B_FOV = 44.0
S04B_FBXY = (310, 560)
FB_FREEZE = (0.10, 0.55)                        # flashbang_ice k 0->1 window: (s after puff, duration)
FB_DROP_T = 0.56                                # fall time to the tiles (lands ON fx_s04_clink)
S04C_CUT = 0.30                                 # s before fx_s04_clink: cut to the floor view
# S04 C: high medium, the cube lands at his feet
S04C_OFF = (-1.0, -0.2, 8.0)                    # from the landing point (floor-level lens)
S04C_FOV = (62.0, 59.0)                         # slow push from the cut to clink + 0.4
S04C_LXY = (470, 935)                           # landing point on screen
FB_SLIDE = 3.0                                  # after the clink the cube skids this far toward the lens
FB_SLIDE_T = 0.6
# S04 D: "Fuck." close
S04D_OFF = (-0.5, 0.1, 4.6)
S04D_FOV = 40.0
S04D_HXY = (540, 600)

# Arctic: Milo on the raft
_MHA = tuple(float(v) for v in toon.head_center(MILO, {'pos': ARCTIC['raft'], 'yaw': 0.0}))
# close, Milo turned to face +Z (us); glacier / bears behind him
CLOSE_OFF = (1.25, 0.45, 7.0)
CLOSE_FOV = 40.0
CLOSE_HXY = (540, 560)
S05A_PUNCH = 0.16
# S05 B: raft wide
CAM_S05B = dict(A.CAMS['raft_wide'])
S05B2_LEAD = 0.18                               # cut to the tighter 3/4 this long before w_caps (on 'ice')
S05B2_OFF = (7.6, 1.0, -5.2)                    # camera offset from his head (3/4 front, icebergs behind)
S05B2_FOV = 40.0
S05B2_HXY = (470, 520)
S05B_PUSH = 0.10
# S05 C: latte medium-close (Milo faces -Z: camera on the glacier side)
S05C_OFF = (2.4, -0.9, -6.6)
S05C_FOV = 44.0
S05C_HXY = (520, 400)
# S05 D: exhale (3/4 from the side, the glacier grows into screen-left/back)
S05D_POS = (12.0, 9.0, -5.0)
S05D_FOV = 56.0
S05D_HXY = (220, 320)
S05D_HOLD = 0.15                                # the burst holds this long past s05_b6 before glacier_wide
GL_GROW = (0.0, 0.45)                          # glacier: starts this long before gust_peak, then grows to 1 in ...
# S05 E: glacier wide, reframed (raft high enough: nothing under the caption band but sea/ice)
CAM_S05E = {'pos': (3.0, 11.97, 26.89), 'target': (0.0, 0.0, -6.0), 'fov': 58}
# S05 F: bears on the slab
S05F_YAW, S05F_EL, S05F_DIST = -10.0, 9.0, 24.5   # camera around the bears' centre
S05F_FOV = 56.0
BEAR_IN = 1.6                                   # bears 0/1 moved this far toward the group centre (fit the frame)
BEAR_SCALE = 1.15
BEAR_POP = [0.0, 0.10, 0.21]                    # s after s05_b7 each bear pops
BEAR_PHASE = [0.0, 0.37, 0.71]
# S05 G / S06 A, D share CLOSE_*; S06 D push
S06D_FOV = (40.0, 28.0)
# S06 B: overhead melt
CAM_S06B = dict(A.CAMS['overhead'])
MELT_T = 0.75                                   # melt 0->1 duration from fx_s06_sizzle
MELT_CLOSE = 0.62                               # s after sizzle: cut to the floe close
# S06 C: floe + annoyed bear, low 3/4
S06C_OFF = (2.0, 3.6, 8.0)                      # from the bear's head
S06C_FOV = 46.0
S06C_HXY = (560, 700)
SUN_C_XY = (230, 300)                           # sun position on the S06 C screen
SUN_C_DEPTH = 9.0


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


def punch(t, amt=0.18, dur=4 * F, over=0.25):
    return 1.0 - amt * snap(t, dur, over, 0.25)


def shake(cam, t, amp=0.15, dur=0.25, freq=19.0, seed=0.0, roll=1.5):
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


def shake_screen(cam, t, px=20.0, dur=0.25, freq=17.0, seed=0.0, roll=1.2):
    d = float(np.linalg.norm(np.array(cam['target'], float) - np.array(cam['pos'], float)))
    upp = 2 * d * math.tan(math.radians(cam['fov'] / 2)) / 1920.0
    return shake(cam, t, amp=px * upp, dur=dur, freq=freq, seed=seed, roll=roll)


def blink_at(t, period=3.0, phase=0.0):
    u = (t + phase) % period
    return math.sin(math.pi * u / 0.16) if u < 0.16 else 0.0


def head_px(cam, style, pose):
    M, size = toon.part_matrices(style, pose)['head']
    hc = (float(M[0][3]), float(M[1][3]), float(M[2][3]))
    k = 0.5 * float(size[1])
    c = project(cam, hc)
    a = project(cam, (hc[0], hc[1] + k, hc[2]))
    b = project(cam, (hc[0], hc[1] - k, hc[2]))
    return round(c[0]), round(c[1]), round(abs(a[1] - b[1]))


def pt_px(cam, xyz, size=30):
    p = project(cam, tuple(float(v) for v in xyz))
    return round(p[0]), round(p[1]), size


def size_px(cam, xyz, r):
    """(x, y, screen diameter) of a sphere of world radius r at xyz."""
    c = project(cam, tuple(float(v) for v in xyz))
    a = project(cam, (float(xyz[0]), float(xyz[1]) + r, float(xyz[2])))
    return round(c[0]), round(c[1]), round(2 * abs(c[1] - a[1]))


def _basis(cam):
    pos = np.array(cam['pos'], float)
    fwd = np.array(cam['target'], float) - pos
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, (0.0, 1.0, 0.0))
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return pos, fwd, right, up


def unproject(cam, xy, depth):
    """Screen point (px) at view depth -> world point (no roll)."""
    pos, fwd, right, up = _basis(cam)
    th = math.tan(math.radians(cam['fov'] / 2))
    nx = (xy[0] / 540.0 - 1.0) * th * (1080 / 1920)
    ny = (1.0 - xy[1] / 960.0) * th
    return tuple(float(v) for v in pos + depth * (fwd + right * nx + up * ny))


def framed(pos, head, fov, hxy=(540, 600)):
    """Camera at pos with fov, aimed so that world point `head` lands at screen hxy."""
    pos = np.array(pos, float)
    head = np.array(head, float)
    fwd = head - pos
    fwd /= np.linalg.norm(fwd)
    e1 = np.cross(fwd, (0.0, 1.0, 0.0))
    if np.linalg.norm(e1) < 1e-3:
        e1 = np.cross(fwd, (1.0, 0.0, 0.0))
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(e1, fwd)
    dist = float(np.linalg.norm(head - pos))
    h = 0.01 * dist
    ab = np.zeros(2)

    def cam_of(v):
        return {'pos': tuple(float(x) for x in pos), 'target': tuple(float(x) for x in head + e1 * v[0] + e2 * v[1]),
                'fov': fov}

    def scr(v):
        x, y, _d = project(cam_of(v), tuple(head))
        return np.array([x, y], float)

    want = np.array(hxy, float)
    for _ in range(4):
        f0 = scr(ab)
        J = np.stack([(scr(ab + np.array([h, 0])) - f0) / h, (scr(ab + np.array([0, h])) - f0) / h], axis=1)
        try:
            ab = ab + np.linalg.solve(J, want - f0)
        except np.linalg.LinAlgError:
            break
    return cam_of(ab)


def fx(name, xy, t, **kw):
    d = {'kind': 'fx', 'name': name, 'xy': (int(xy[0]), int(xy[1])), 't': t}
    d.update(kw)
    return d


def flash_ov(t, color='white', alpha=0.8):
    return {'kind': 'fx', 'name': 'flash', 'xy': (540, 700), 't': t, 'color': color, 'alpha': alpha,
            'clip_band': False}


def yaw_to(pos, yaw, target):
    dx = target[0] - pos[0]
    dz = target[2] - pos[2]
    a = math.degrees(math.atan2(dx, dz)) - yaw
    a = (a + 180.0) % 360.0 - 180.0
    return max(-70.0, min(70.0, a))


# ================================================================== S04: the frozen store
MILO_FROST_S04 = 0.1
SKIN_WARM = 0.9                                # blend of the frozen key light toward the warm store key


def gas_look_s04(center=None, radius=14):
    """gas_look(1) with a warm-ish key so Milo's skin reads as skin in the frozen store."""
    lk = S.gas_look(1, center=center if center is not None else GAS['milo'], radius=radius)
    li = dict(lk['light'])
    for key, warm in (('color', (255, 226, 190)), ('ambient_color', (236, 222, 214))):
        c = li[key]
        li[key] = tuple(int(round(a + (b - a) * SKIN_WARM)) for a, b in zip(c, warm))
    lk['light'] = li
    po = dict(lk['post'])
    po['grade'] = tuple(int(round(a + (b - a) * 0.6)) for a, b in zip(po['grade'], (250, 246, 240)))
    lk['post'] = po
    return lk


def milo_gas(g, extra=None):
    p = {'pos': GAS['milo'], 'yaw': 0.0, 'face': 'deadpan', 'brow_icicles': 1.0, 'frost': MILO_FROST_S04,
         'lift': 0.012 * math.sin(g * 2.3), 'blink': blink_at(g, 3.1, 0.7)}
    if extra:
        p.update(extra)
    return p


CAM_S04A = framed(add(_MHG, S04A_OFF), _MHG, S04A_FOV, S04A_HXY)
FB_HANG = unproject(CAM_S04A, FB_HANG_XY, FB_HANG_DEPTH)
FB_START = unproject(CAM_S04A, FB_ENTRY_XY, FB_ENTRY_DEPTH)
_FB_LAND = (FB_HANG[0], 0.5 * 0.66 * FB_SCALE + 0.02, FB_HANG[2])


def fb_path(k):
    a, b = np.array(FB_START, float), np.array(FB_HANG, float)
    p = a + (b - a) * k
    p[1] += FB_APEX * 4 * k * (1 - k)
    return tuple(float(v) for v in p)


def fb_state(g):
    """-> (pos, rot, ice_k, clink_t, pin) of the flashbang at global g."""
    t0, tp, tq = CUT['S04'][0], CUE['fx_s04_pin'], CUE['fx_s04_puff']
    tc = CUE['fx_s04_clink']
    fz0 = tq + FB_FREEZE[0]
    ice = clamp((g - fz0) / FB_FREEZE[1])
    tdrop = tc - FB_DROP_T
    if g < tp:
        k = FB_K_PIN * (g - t0) / (tp - t0)
    elif g < tq:
        u = (g - tp) / (tq - tp)
        k = FB_K_PIN + (FB_K_PUFF - FB_K_PIN) * (1 - (1 - u) ** 2.2)
    else:
        u = clamp((g - tq) / (tdrop - tq))
        k = FB_K_PUFF + (1.0 - FB_K_PUFF) * (1 - (1 - u) ** 2)
    spin = 520.0 * (min(g, tq) - t0) + 60.0 * max(0.0, min(g, tdrop) - tq)
    rot = (spin * 0.35, 20.0, spin)
    clink = None
    if g < tdrop:
        pos = fb_path(k)
    elif g < tc:
        u = (g - tdrop) / FB_DROP_T
        top = np.array(FB_HANG, float)
        pos = tuple(top + (np.array(_FB_LAND) - top) * (u * u))
        rot = (rot[0] + 90 * u * u, rot[1], rot[2] + 60 * u)
    else:
        tb = g - tc
        clink = tb
        hop = 0.0
        for st, d, h in ((0.0, 0.26, 0.42), (0.26, 0.15, 0.13), (0.41, 0.08, 0.035)):
            if st <= tb < st + d:
                hop = h * 4 * ((tb - st) / d) * (1 - (tb - st) / d)
        last = rot
        d = np.array([S04C_OFF[0], 0.0, S04C_OFF[2]], float)
        d /= np.linalg.norm(d)
        sl = FB_SLIDE * ease_out(tb / FB_SLIDE_T, 2.2)
        pos = add(_FB_LAND, (d[0] * sl, hop, d[2] * sl))
        rot = (last[0] + 90 + 15 * math.exp(-6 * tb) * math.sin(tb * 30), 0.0, 0.0)
        rot = (round(rot[0] / 90.0) * 90.0 + 12.0 * math.exp(-5 * tb) * math.sin(tb * 26), 0.0, 0.0)
    return pos, rot, ice, clink, g < tp


def fb_items(g):
    pos, rot, ice, clink, pin = fb_state(g)
    if ice <= 0:
        tq = CUE['fx_s04_puff']
        tint = 0.0 if g < tq else 0.5 * clamp((g - tq) / 0.25)
        it = PF.flashbang(pos, rot, scale=FB_SCALE, pin=pin, tint=tint)
    else:
        it = PF.flashbang_ice(pos, rot, k=ice, scale=FB_SCALE, clink=clink, seed=4)
    # the pin ring pinging off (after fx_s04_pin)
    tp = g - CUE['fx_s04_pin']
    if 0 <= tp < 0.7:
        p0 = np.array(fb_path(FB_K_PIN), float)
        q = p0 + np.array([-1.6, 3.2, 1.4]) * tp - np.array([0, 6.0 * tp * tp, 0])
        for i in range(8):
            a0, a1 = 2 * math.pi * i / 8, 2 * math.pi * (i + 1) / 8
            r = 0.13 * FB_SCALE
            ang = tp * 900
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            pa = (r * math.cos(a0), r * math.sin(a0) * ca, r * math.sin(a0) * sa)
            pb = (r * math.cos(a1), r * math.sin(a1) * ca, r * math.sin(a1) * sa)
            c = q + (np.array(pa) + np.array(pb)) / 2
            it.append({'kind': 'sphere', 'radius': 0.03 * FB_SCALE, 'pos': tuple(float(v) for v in c),
                       'color': (236, 204, 90), 'emit': 0.3})
    return it


def gas_bg(g):
    return S.gas_items(g, frozen=1.0, doors=1.0, soda_t=4.0)


def _s04_milo_a(g):
    """Unfazed: eyes track the incoming flashbang, head turns to it, casual puff on fx_s04_puff."""
    pos, _r, _i, _c, _p = fb_state(g)
    tq = g - CUE['fx_s04_puff']
    hy = yaw_to(GAS['milo'], 0.0, pos) * 0.6
    look_x = clamp(-(pos[0] - GAS['milo'][0]) / 3.0, -0.9, 0.9) * -1
    extra = {'head_yaw': hy, 'look': (look_x * 0.5, 0.2), 'face': 'deadpan'}
    if tq > -0.22:                                   # anticipation: small breath in (head back)
        extra['head_pitch'] = -5.0 * math.sin(math.pi * clamp((tq + 0.22) / 0.22) / 2) if tq < 0 else 0.0
    if 0 <= tq < 0.55:
        extra['face'] = 'shocked' if tq < 0.0 else 'deadpan'
        extra['mouth'] = 0.5 * math.sin(math.pi * clamp(tq / 0.55))
        extra['head_pitch'] = 3.0 * math.sin(math.pi * clamp(tq / 0.55))
        extra['blink'] = 0.0
    return milo_gas(g, extra)


def _puff_items(g, p):
    tq = g - CUE['fx_s04_puff']
    if tq < 0 or tq > 0.75:
        return []
    o = np.array(toon.mouth_point(MILO, p, out=0.1), float)
    tgt = np.array(fb_state(min(g, CUE['fx_s04_puff'] + 0.2))[0], float)
    d = tgt - o
    L = float(np.linalg.norm(d))
    pw = math.sin(math.pi * clamp(tq / 0.75)) ** 0.6
    return PF.frost_jet(tuple(o), tuple(d), tq, power=0.55 * pw + 0.05, length=L * 1.05, size=0.32, spread=0.16,
                        n=10, seed=3)


def s04(t, g):
    if g < CUE['fx_s04_puff'] + FB_CUT_B:
        return _s04_a(g)
    if g < CUE['fx_s04_clink'] - S04C_CUT:
        return _s04_b(g)
    if g < CUE['s04_b4']:
        return _s04_c(g)
    return _s04_d(g)


def _s04_a(g):
    p = _s04_milo_a(g)
    cam = dict(CAM_S04A)
    t0 = CUT['S04'][0]
    cam['fov'] = S04A_FOV * (1 - 0.04 * smooth((g - t0) / 1.2)) * punch(g - CUE['fx_s04_puff'], S04A_PUNCH)
    items = gas_bg(g) + toon.avatar_items(MILO, p) + fb_items(g) + _puff_items(g, p)
    ov = []
    tp = g - CUE['fx_s04_pin']
    if tp >= 0:
        q = pt_px(cam, fb_path(FB_K_PIN))
        ov.append(fx('pop', (q[0] - 30, q[1] - 60), tp, size=70))
    pos = fb_state(g)[0]
    fr = {'cam': cam, 'items': items, **gas_look_s04(radius=14), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p), 'flashbang': size_px(cam, pos, 0.2 * FB_SCALE)}
    return fr


def _s04_b(g):
    tq = g - CUE['fx_s04_puff']
    p = _s04_milo_a(g)
    p['face'] = 'deadpan'
    p['look'] = (-0.6, 0.1)
    cam = framed(add(FB_HANG, S04B_OFF), FB_HANG, S04B_FOV, S04B_FBXY)
    tb = g - CUE['s04_b3']
    cam['fov'] = S04B_FOV * (1 - 0.06 * smooth((g - CUE['fx_s04_puff']) / 1.0)) * punch(
        g - (CUE['fx_s04_puff'] + FB_FREEZE[0] + 0.25), 0.08)
    items = gas_bg(g) + toon.avatar_items(MILO, p) + fb_items(g) + _puff_items(g, p)
    ov = []
    ti = g - (CUE['fx_s04_puff'] + FB_FREEZE[0] + 0.25)
    if ti >= 0:
        q = pt_px(cam, fb_state(g)[0])
        ov.append(fx('sparkle', (q[0] + 40, q[1] - 40), ti, size=150, n=3))
    pos = fb_state(g)[0]
    fr = {'cam': cam, 'items': items, **gas_look_s04(radius=12), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p), 'cube': size_px(cam, pos, 0.33 * FB_SCALE)}
    return fr


def _s04_c(g):
    tc = g - CUE['fx_s04_clink']
    land = _FB_LAND
    p = milo_gas(g, {'face': 'deadpan', 'look': (-0.3, -0.9), 'head_pitch': 14.0,
                     'head_yaw': yaw_to(GAS['milo'], 0.0, land) * 0.5})
    cam = framed(add(land, S04C_OFF), land, S04C_FOV[0], S04C_LXY)
    cam['fov'] = lerp(S04C_FOV[0], S04C_FOV[1], smooth((g - (CUE['fx_s04_clink'] - S04C_CUT)) / (S04C_CUT + 0.4)))
    if tc >= 0:
        cam = shake_screen(cam, tc, px=9, dur=0.2, freq=22)
    items = gas_bg(g) + toon.avatar_items(MILO, p) + fb_items(g)
    ov = []
    if tc >= 0:
        q = pt_px(cam, land)
        ov.append(fx('pop', (q[0], q[1] + 10), tc, size=130))
        q2 = pt_px(cam, fb_state(g)[0])
        ov.append(fx('sparkle', (q2[0] + 60, q2[1] - 90), tc, size=130, n=3))
    pos = fb_state(g)[0]
    fr = {'cam': cam, 'items': items, **gas_look_s04(radius=14), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p), 'cube': size_px(cam, pos, 0.33 * FB_SCALE)}
    return fr


def _s04_d(g):
    # dead still: no breathing, no blink
    p = {'pos': GAS['milo'], 'yaw': 0.0, 'face': 'worried', 'brow_icicles': 1.0, 'frost': MILO_FROST_S04,
         'look': (-0.15, -0.35), 'head_pitch': 6.0, 'head_yaw': -8.0}
    cam = framed(add(_MHG, S04D_OFF), _MHG, S04D_FOV, S04D_HXY)
    items = gas_bg(CUE['s04_b4']) + toon.avatar_items(MILO, p) + fb_items(CUE['s04_b4'])
    fr = {'cam': cam, 'items': items, **gas_look_s04(radius=12), 'overlay': []}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p)}
    return fr


# ================================================================== arctic helpers
def look_front(lk):
    """Key light flipped to travel -Z (front-lights Milo when he faces +Z toward the close cam)."""
    lk = dict(lk)
    li = dict(lk['light'])
    d = li['dir']
    li['dir'] = (d[0], d[1], -d[2])
    lk['light'] = li
    return lk


def milo_raft(g, yaw, extra=None):
    p = {'pos': ARCTIC['raft'], 'yaw': yaw, 'face': 'neutral', 'frost': 0.12,
         'lift': 0.012 * math.sin(g * 2.3), 'blink': blink_at(g, 3.2, 0.3),
         'arm_l': (4, 6), 'arm_r': (4, 6)}
    if extra:
        p.update(extra)
    return p


def _bear_spots():
    P = [np.array(p, float) for p, _y in ARCTIC['bears']]
    c = np.mean(P, axis=0)
    out = []
    for i, (p, (_q, yaw)) in enumerate(zip(P, ARCTIC['bears'])):
        if i < 2:
            d = (c - p) * np.array([1.0, 0.0, 1.0])
            p = p + d / np.linalg.norm(d) * BEAR_IN
        out.append((tuple(float(v) for v in p), yaw))
    return out


BEARS = _bear_spots()
_BC = np.mean([np.array(p) for p, _y in BEARS], axis=0) + np.array([0.0, 2.5, 0.0])
_a, _e = math.radians(S05F_YAW), math.radians(S05F_EL)
CAM_S05F = {'pos': tuple(float(v) for v in _BC + S05F_DIST * np.array([math.sin(_a) * math.cos(_e), math.sin(_e),
                                                                        math.cos(_a) * math.cos(_e)])),
            'target': tuple(float(v) for v in _BC + np.array([0.6, -1.6, 0.0])), 'fov': S05F_FOV}


BEAR_YAW_OFF = [12.0, -14.0, 0.0]              # each bear faces the camera, plus this


def bear_items(g, k_pop=None, face_to=None):
    out = []
    t7 = g - CUE['s05_b7']
    for i, (p, yaw) in enumerate(BEARS):
        if face_to is not None:
            yaw = math.degrees(math.atan2(face_to[0] - p[0], face_to[2] - p[2])) + BEAR_YAW_OFF[i]
        tp = t7 - BEAR_POP[i]
        if k_pop is not None and tp < 0:
            continue
        sc = BEAR_SCALE * (snap(tp, 4 * F, 0.28, 0.3) if k_pop is not None else 1.0)
        if sc < 0.03:
            continue
        out += PF.polar_bear(p, yaw, dance=max(0.0, tp), scale=sc, phase=BEAR_PHASE[i])
    return out


def _close_cam(fov=CLOSE_FOV, hxy=CLOSE_HXY):
    return framed(add(_MHA, CLOSE_OFF), _MHA, fov, hxy)


# ================================================================== S05
def s05(t, g):
    if g < CUE['s05_b2']:
        return _s05_a(g)
    if g < CUE['s05_b3']:
        return _s05_b(g)
    if g < CUE['s05_b4']:
        return _s05_c(g)
    if g < CUE['s05_b6'] + S05D_HOLD:
        return _s05_d(g)
    if g < CUE['s05_b7']:
        return _s05_e(g)
    if g < CUE['s05_b8']:
        return _s05_f(g)
    return _s05_g(g)


def _s05_a(g):
    ts = g - CUE['fx_s05_scratch']
    k = snap(ts - 2 * F, 3 * F, 0.3, 0.3)
    face = 'worried' if ts < 2 * F else 'excited'
    p = milo_raft(g, 0.0, {'face': face, 'head_pitch': -6.0 * k, 'look': (0.0, 0.25 * k),
                           'blink': 0.0 if ts < 0.6 else blink_at(g, 3.2, 0.3)})
    if ts >= 2 * F:
        p['arm_r'], p['elbow_r'] = (lerp(4, 60, k), 14 * k), 90 * k      # finger-up "I know!" arm
        p['hand_r'] = 'thumb' if k > 0.5 else None
    cam = _close_cam()
    cam['fov'] = CLOSE_FOV * punch(ts - 2 * F, S05A_PUNCH) * (1 - 0.04 * smooth((g - CUE['s05_b1']) / 0.8))
    items = A.arctic_items(g, 0.0) + toon.avatar_items(MILO, p)
    ov = []
    if ts >= 2 * F:
        hp = head_px(cam, MILO, p)
        ov.append(fx('pop', (hp[0] + 170, hp[1] - 150), ts - 2 * F, size=110))
    fr = {'cam': cam, 'items': items, **look_front(A.arctic_look(radius=12)), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p)}
    return fr


def _s05_b(g):
    tb = g - CUE['s05_b2']
    p = milo_raft(g, 180.0, {'face': 'happy', 'head_pitch': -3.0})
    # tiny salute-ish wave on "hires you"
    tw = g - CUE['w_un']
    if tw > 0:
        k = snap(tw, 4 * F, 0.15, 0.3)
        p['arm_r'], p['elbow_r'] = (lerp(4, 70, k), 10), 80 * k
    t2 = g - (CUE['w_caps'] - S05B2_LEAD)
    if t2 < 0:
        cam = dict(CAM_S05B)
        cam['pos'] = lerp(CAM_S05B['pos'], CAM_S05B['target'], S05B_PUSH * smooth(tb / 1.6))
    else:
        cam = framed(add(_MHA, S05B2_OFF), _MHA, S05B2_FOV, S05B2_HXY)
        cam['fov'] = S05B2_FOV * (1 - 0.05 * smooth(t2 / 0.66))
    items = A.arctic_items(g, 0.0) + toon.avatar_items(MILO, p)
    fr = {'cam': cam, 'items': items, **A.arctic_look(radius=16), 'overlay': []}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p)}
    return fr


def _s05_c(g):
    tb = g - CUE['s05_b3']
    ts = g - CUE['fx_s05_slurp']
    k = smooth((g - (CUE['fx_s05_slurp'] - 0.3)) / 0.3)
    p = milo_raft(g, 180.0, {'face': 'deadpan', 'look': (0.0, -0.35 * (1 - k))})
    if ts > 0:
        p['face'] = 'eyes_shut' if ts < 0.35 else 'happy'
    p = toon.drink(p, 'r', 0.5 + 0.5 * k, MILO)
    cam = framed(add(_MHA, S05C_OFF), _MHA, S05C_FOV, S05C_HXY)
    cam['fov'] = S05C_FOV * (1 - 0.05 * smooth(tb / 0.9))
    items = A.arctic_items(g, 0.0) + toon.avatar_items(MILO, p) + PF.latte_in_hand(MILO, p, 'r', scale=1.25)
    ov = []
    if ts >= 0:
        mp = pt_px(cam, toon.mouth_point(MILO, p))
        ov.append(fx('pop', (mp[0] - 140, mp[1] - 40), ts, size=80))
    hm = toon.hand_upright(MILO, p, 'r')
    fr = {'cam': cam, 'items': items, **A.arctic_look(radius=12), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p), 'latte': size_px(cam, np.asarray(hm)[:3, 3], 0.5)}
    return fr


def _glacier_k(g):
    t0 = CUE['fx_s05_gust_peak'] - GL_GROW[0]
    u = (g - t0) / GL_GROW[1]
    if u <= 0:
        return 0.0
    return clamp(ease_out(u, 3) * 1.0)


def _s05_d(g):
    tb = g - CUE['s05_b4']
    tg = g - CUE['fx_s05_gust']
    tpk = g - CUE['fx_s05_gust_peak']
    inhale = smooth(tb / 0.45) * (1 - smooth(tg / 0.12)) if tg < 0.2 else 0.0
    blow = smooth(tg / 0.15) if tg > 0 else 0.0
    p = milo_raft(g, 180.0, {'face': 'eyes_wide' if tg < 0 else 'scream'})
    p['head_pitch'] = -12.0 * inhale + 6.0 * blow
    p['bend'] = -6.0 * inhale + 10.0 * blow
    p['arm_l'], p['arm_r'] = (10 - 25 * blow, 18 * inhale + 30 * blow), (10 - 25 * blow, 18 * inhale + 30 * blow)
    p['lift'] = 0.05 * inhale
    gk = _glacier_k(g)
    cam = framed(S05D_POS, _MHA, S05D_FOV, S05D_HXY)
    cam['fov'] = S05D_FOV * punch(tg, 0.10) * (1 + 0.10 * snap(tpk, 4 * F, 0.2, 0.3) if tpk > 0 else 1.0)
    if tpk >= 0:
        cam = shake_screen(cam, tpk, px=34, dur=0.5, freq=18)
    elif tg >= 0:
        cam = shake_screen(cam, tg, px=6, dur=1.0, freq=25, seed=1.0, roll=0.4)
    items = A.arctic_items(g, gk) + toon.avatar_items(MILO, p)
    if tg > 0:
        pw = blow * (1.0 if tpk < 0.15 else max(0.3, 1 - (tpk - 0.15) / 0.4))
        items += A.breath_items(g, pw)
        items += PF.frost_breath(MILO, p, tg, power=1.6 * pw + 0.2, spread=0.28, n=16)
    ov = []
    if tpk >= 0:
        ov.append(flash_ov(tpk, alpha=0.55))
        ov.append(fx('speed', (540, 700), tpk, dir='radial', strength=0.6 * max(0.0, 1 - tpk / 0.35)))
    fr = {'cam': cam, 'items': items, **A.arctic_look(center=(0, 0, -6), radius=30), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p)}
    return fr


def _s05_e(g):
    tb = g - CUE['s05_b6']
    p = milo_raft(g, 180.0, {'face': 'happy', 'arm_l': (150, 20), 'arm_r': (150, 20)})
    cam = dict(CAM_S05E)
    cam['pos'] = add(CAM_S05E['pos'], (0.0, -1.2 * smooth(tb / 0.8), -1.0 * smooth(tb / 0.8)))
    gk = _glacier_k(g)
    items = A.arctic_items(g, gk) + toon.avatar_items(MILO, p)
    fr = {'cam': cam, 'items': items, **A.arctic_look(center=(0, 0, -13), radius=36), 'overlay': []}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p), 'ridge': pt_px(cam, (0, 6, -28), 40)}
    return fr


def _s05_f(g):
    tb = g - CUE['s05_b7']
    cam = dict(CAM_S05F)
    cam['fov'] = CAM_S05F['fov'] * (1 - 0.03 * smooth(tb / 1.3))
    items = A.arctic_items(g, 1.0) + bear_items(g, k_pop=True, face_to=cam['pos'])
    ov = []
    dbg = {}
    for i, (bp, yaw) in enumerate(BEARS):
        tp = tb - BEAR_POP[i]
        hp = add(bp, (0.0, 4.2 * BEAR_SCALE, 0.0))
        q = size_px(cam, hp, 0.55 * BEAR_SCALE)
        dbg[f'bear{i}'] = q
        if tp >= 0:
            ov.append(fx('pop', (q[0], q[1] + 60), tp, size=160))
    fr = {'cam': cam, 'items': items, **look_front(A.arctic_look(center=(0, 0, -19), radius=24)), 'overlay': ov}
    fr['_dbg'] = dbg
    return fr


def _s05_g(g):
    tb = g - CUE['s05_b8']
    k = snap(tb + 3 * F, 4 * F, 0.15, 0.3)
    p = milo_raft(g, 0.0, {'face': 'confident', 'head_pitch': -4.0 * k, 'head_roll': 0.0, 'look': (0.0, 0.0),
                           'blink': 0.0, 'arm_l': (-8, 30 * k), 'arm_r': (-8, 30 * k), 'elbow_l': 70 * k,
                           'elbow_r': 70 * k})
    cam = _close_cam(CLOSE_FOV * 1.12, (540, 560))
    cam['fov'] = cam['fov'] * (1 - 0.06 * smooth(tb / 0.65))
    items = A.arctic_items(g, 1.0) + toon.avatar_items(MILO, p) + bear_items(g, face_to=cam['pos'])
    ov = []
    tbr = g - CUE['fx_s05_brass']
    if tbr >= 0:
        hp = head_px(cam, MILO, p)
        ov.append(fx('sparkle', (hp[0] + int(0.85 * hp[2]), hp[1] - int(0.3 * hp[2])), tbr, size=110, n=3))
        ov.append(fx('pop', (hp[0] + int(0.95 * hp[2]), hp[1] - int(0.45 * hp[2])), tbr, size=110))
    fr = {'cam': cam, 'items': items, **look_front(A.arctic_look(center=ARCTIC['raft'], radius=30)), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p)}
    return fr


# ================================================================== S06
def s06(t, g):
    if g < CUE['s06_b2']:
        return _s06_a(g)
    if g < CUE['fx_s06_sizzle'] + MELT_CLOSE:
        return _s06_b(g)
    if g < CUE['s06_b3']:
        return _s06_c(g)
    return _s06_d(g)


def _melt(g):
    return smooth((g - CUE['fx_s06_sizzle']) / MELT_T)


def _s06_a(g):
    tb = g - CUT['S06'][0]
    tf = g - CUE['w_fuck6']
    p = milo_raft(g, 0.0, {'face': 'worried', 'look': (0.25, 0.3), 'head_yaw': 0.0, 'blink': 0.0})
    if tf > 0:
        k = snap(tf, 3 * F, 0.2, 0.2)
        p['head_yaw'] = 10.0 * k
        p['look'] = (-0.6 * k, 0.45)
    cam = _close_cam(CLOSE_FOV * 0.92, (540, 580))
    cam['fov'] = cam['fov'] * punch(tf, 0.07)
    items = A.arctic_items(g, 1.0) + toon.avatar_items(MILO, p) + bear_items(g, face_to=cam['pos'])
    lk = look_front(A.arctic_look(center=ARCTIC['raft'], radius=30))
    lk['sky'] = dict(A.HEAT_SKY) if tb > 0.4 else lk['sky']            # the July sky creeping in
    fr = {'cam': cam, 'items': items, **lk, 'overlay': []}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p)}
    return fr


def _bears_melting(g, m):
    """Bears 0, 1 slip off and sink as their plates melt; bear 2 sits on the future floe (lowered to it)."""
    out = []
    for i, (p, yaw) in enumerate(BEARS):
        if i == 2:
            y = lerp(p[1], ARCTIC['floe'][1], smooth(m / 0.8))
            pose = {'stand': 1.0 - smooth((m - 0.3) / 0.5)}
            out += PF.polar_bear((p[0], y, p[2]), lerp(yaw, ARCTIC['floe_bear'][1], m), pose=pose,
                                 face='annoyed' if m > 0.3 else 'neutral', scale=BEAR_SCALE,
                                 dance=None if m > 0.05 else g, phase=BEAR_PHASE[i])
            continue
        s = smooth((m - 0.1 * i) / 0.55)
        if s >= 1:
            continue
        q = (p[0], p[1] - 5.5 * s * s, p[2])
        out += PF.polar_bear(q, yaw, pose={'roll': 25 * s, 'arm_l': (150, 30), 'arm_r': (150, 30)},
                             face='annoyed', scale=BEAR_SCALE)
    return out


def _s06_b(g):
    tb = g - CUE['s06_b2']
    m = _melt(g)
    ts = g - CUE['fx_s06_sizzle']
    cam = dict(CAM_S06B)
    cam['fov'] = CAM_S06B['fov'] * (1 - 0.08 * smooth(tb / 1.3))
    if ts >= 0:
        k = (1 - ts / 0.6) ** 2 if ts < 0.6 else 0.0
        dx = 0.12 * k * math.sin(ts * 150.0)
        cam['pos'] = add(cam['pos'], (dx, 0, 0))
        cam['target'] = add(cam['target'], (dx, 0, 0))
    sr = 0.9 * (1 + 0.06 * math.sin(g * 9.0))
    items = A.arctic_items(g, 1.0, melt=m, raft=False) + A.sun_items(r=sr, t=g) + _bears_melting(g, m)
    ov = []
    sp = pt_px(cam, ARCTIC['sun'], 0)
    fr = {'cam': cam, 'items': items, **A.heat_look(center=ARCTIC['floe'], radius=34), 'overlay': ov}
    fr['_dbg'] = {'sun': size_px(cam, ARCTIC['sun'], sr * 1.6), 'floe': pt_px(cam, ARCTIC['floe'], 60), 'sun_c': sp}
    return fr


def _bear_c_pose():
    fp, yaw = ARCTIC['floe_bear']
    return fp, yaw


_FP = ARCTIC['floe_bear'][0]
_C_DIR = np.array(S06C_OFF, float) / np.linalg.norm(S06C_OFF)
BEAR_C_YAW = math.degrees(math.atan2(_C_DIR[0], _C_DIR[2]))          # the floe bear faces the camera
_fw = np.array([math.sin(math.radians(BEAR_C_YAW)), 0.0, math.cos(math.radians(BEAR_C_YAW))])
_BEAR_HEAD = tuple(float(v) for v in np.array(_FP) + _fw * 2.0 * BEAR_SCALE + np.array([0, 2.0 * BEAR_SCALE, 0]))
CAM_S06C = framed(add(_BEAR_HEAD, S06C_OFF), _BEAR_HEAD, S06C_FOV, S06C_HXY)
SUN_C = unproject(CAM_S06C, SUN_C_XY, SUN_C_DEPTH)


def _s06_c(g):
    tb = g - (CUE['fx_s06_sizzle'] + MELT_CLOSE)
    k = snap(tb - 0.15, 4 * F, 0.2, 0.3)
    # annoyed glare: head snaps up toward the sun, then back at us
    pose = {'stand': 0.0, 'head_pitch': -8.0 - 6.0 * k, 'head_yaw': 0.0, 'head_roll': -6.0 * k}
    cam = dict(CAM_S06C)
    cam['fov'] = S06C_FOV * (1 - 0.06 * smooth(tb / 0.7))
    facing = tuple(float(v) for v in np.array(cam['pos']) - np.array(SUN_C))
    items = A.arctic_items(g, 1.0, melt=1.0, raft=False)
    items += A.sun_items(SUN_C, r=0.45 * (1 + 0.05 * math.sin(g * 9.0)), t=g, beams_to=_FP, facing=facing)
    items += PF.polar_bear(_FP, BEAR_C_YAW, pose=pose, face='annoyed', scale=BEAR_SCALE)
    fr = {'cam': cam, 'items': items, **look_front(A.heat_look(center=_FP, radius=14)), 'overlay': []}
    fr['_dbg'] = {'bear_head': size_px(cam, _BEAR_HEAD, 0.6 * BEAR_SCALE), 'sun': size_px(cam, SUN_C, 1.5)}
    return fr


def _s06_d(g):
    tp = g - CUE['w_perfect']
    tr = g - CUE['fx_s06_riser']
    face = 'grin_wide' if tp >= 2 * F else 'worried'
    k = snap(tp - 2 * F, 3 * F, 0.25, 0.25)
    p = milo_raft(g, 0.0, {'face': face, 'blink': 0.0, 'head_pitch': -5.0 * k, 'lift': 0.0})
    end = CUT['S06'][1]
    u = smooth(clamp((g - CUE['s06_b4']) / (end - CUE['s06_b4'] - 0.15)))
    fov = lerp(S06D_FOV[0], S06D_FOV[1], 0.12 * k + 0.88 * u)
    cam = _close_cam(fov, (540, lerp(600, 560, u)))
    if tr > 0:
        cam['roll'] = 0.5 * min(1.0, tr / 1.5) * math.sin(g * 40.0)
    items = A.arctic_items(g, 1.0, melt=1.0) + toon.avatar_items(MILO, p)
    ov = []
    if tr > 0:
        hm = np.asarray(toon.head_matrix(MILO, p), float)
        for sx, ph in ((-toon.EYE_X, 0.0), (toon.EYE_X, 0.35)):
            e = hm @ np.array([sx + 0.03, toon.EYE_Y + 0.03, 0.33, 1.0])
            ep = pt_px(cam, e[:3])
            ov.append(fx('sparkle', (ep[0], ep[1]), tr + ph, size=40 + 30 * min(1.0, tr), n=1))
    fr = {'cam': cam, 'items': items, **look_front(A.heat_look(center=ARCTIC['raft'], radius=14)), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p)}
    return fr


SHOTS = {'S04': s04, 'S05': s05, 'S06': s06}
