r"""shots_a.py - ACT A, S01-S03: the supermarket.  Dead-eyed Milo + four energy cans -> the LEFT eye starts
blinking like a broken turn signal -> stiff aisle walk -> rapid-fire winks at the giant biker -> blush, milk splat,
"Midnight." -> panic scrunch -> the NOT A COP cop catches a twitch, nods, radio -> human missile spears the banana
guy into the yogurt fridge.
Owner: ANIMATOR A.  Pure functions of (t, g); every sync point comes from timing.CUE / CUT.

Setups
    S01 A  cut            entrance: Milo rigid, dead-eyed, 4 neon cans at his feet, can crushed in hand ON fx_s01_crack
    S01 B  s01_b2         snap-zoom onto the face; lid tremor, then full squish + orange arrow + click on tw_01..05
    S02 A  cut            aisle 3 medium: stiff "act normal" walk with the red basket, eyes darting
    S02 B  s02_b2         two-shot Milo (left) / giant biker at MILK (right); winks tw_06..09, punch on the scratch
    S02 C  s02_b3         close on the biker: blush SNAPS on fx_s02_sax; carton drops, camera tilts, burst ON splat
    S02 D  s02_b4         tilt up from the puddle into the biker leaning in coy, whisper flap on "Midnight"
    S03 A  cut            Milo close: SCRUNCH on fx_s03_gasp, zoom punch, sweat
    S03 B  s03_b2         two-shot Milo / cop: twitch tw_10 straight at him, cop narrows eyes + grave nod
    S03 C  w_cop          cop medium (NOT A COP): nod, hand to the earpiece ON fx_s03_radio, punch
    S03 D  s03_b3         cop crouches (grit) and launches horizontal
    S03 E  S03E_CUT       side view: missile spears the banana guy into the yogurt fridge ON fx_s03_crash_peak
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project
import toon
import props_tw as TW
import set_grocery as S
from set_grocery import GROCERY

F = 1.0 / FPS
MT = 'milo_tired'
BK = 'biker'
CP = 'cop_undercover'
BG = 'banana_guy'

TW_S01 = [CUE['tw_%02d' % i] for i in range(1, 6)]
TW_S02 = [CUE['tw_%02d' % i] for i in range(6, 10)]
TW_S03 = [CUE['tw_10']]

# ================================================================== placements / cameras (director-tweakable)
# S01
MILO_S01 = GROCERY['milo_entry']                 # (9, 0, 9) just inside the doors
MILO_S01_YAW = 180.0                             # faces into the store (-Z), toward the camera
CANS_SCALE, CANS_R = 1.45, 1.3
CANS_POS = (MILO_S01[0] - 0.2, 0.0, MILO_S01[2] - 2.4)    # a little toward the lens: below the caption band
S01A_OFF, S01A_FOV, S01A_HXY = (0.9, -0.4, -15.5), (34.0, 31.0), (520, 450)
S01B_OFF, S01B_FOV, S01B_HXY = (0.35, 0.05, -6.4), 30.0, (560, 560)
ARROW_SIZE = 0.45
ARROW_GAP = 0.62
GLOW_K = 0.5                                     # shrink the arrow's additive halo (glow wash on the face)
# S02
WALK_A, WALK_B = (-5.5, 0.0, -5.0), (-5.5, 0.0, -8.8)
S02A_OFF, S02A_FOV, S02A_HXY = (0.9, 0.6, -12.0), 34.0, (520, 390)
MILO_S02 = (-6.4, 0.0, -20.2)
MILO_S02_YAW = 40.0
BIKER_S02 = (-4.4, 0.0, -26.0)
BIKER_S02_YAW = -15.0
S02B_POS, S02B_AIM, S02B_FOV, S02B_AXY = (-5.6, 5.2, -11.8), (-5.4, 4.6, -22.0), 40.0, (600, 680)
S02C_D, S02C_UP, S02C_SIDE, S02C_FOV, S02C_HXY = 7.5, 0.2, -0.3, 46.0, (520, 420)
S02C_FLOOR_FOV, S02C_FLOOR_HXY = 40.0, (520, 760)
S02D_D, S02D_FOV, S02D_HXY = 7.5, (46.0, 40.0), (500, 470)
S02D_SIDE, WHISPER_K = -1.8, 0.45
MILK_SCALE = 1.25
# S03
MILO_S03 = (-0.2, 0.0, -19.6)
MILO_S03_YAW = 40.0
COP_B = (2.2, 0.0, -23.6)            # cheated closer for the two-shot / medium
COP_YAW_C = 5.0
COP = GROCERY['cop_spot']                        # (3.5, 0, -22.2)
COP_YAW_B = -40.0
S03A_D, S03A_FOV, S03A_HXY = 7.0, (32.0, 26.0), (540, 560)
S03B_POS, S03B_AIM, S03B_FOV, S03B_AXY = (0.5, 5.0, -10.0), (0.9, 4.4, -21.5), 40.0, (540, 560)
S03C_D, S03C_FOV, S03C_HXY = 10.5, (34.0, 30.0), (540, 400)
S03D_OFF, S03D_FOV, S03D_HXY = (-5.9, 4.0, -6.0), 46.0, (600, 480)
# S03 E side-on missile: camera perpendicular to the spear line (+X side, banana stand culled), mid-body height
LINE_X = 3.5
SIDE_D, SIDE_Y, SIDE_AIMY, SIDE_FOV, SIDE_AXY = 17.0, 3.1, 2.9, 52.0, (540, 640)
SIDE_Z = (-24.4, -26.5)                          # camera pans along the line from takeoff to the glass
CULL_BOX = (4.4, 24.0, -29.0, -19.5)             # x0, x1, z0, z1
BANANA_E = (3.5, 0.0, -27.4)                     # in front of the yogurt glass, facing the lens
BANANA_LOOK = 60.0                               # startled head turn toward the incoming cop (screen-left)
FLY_Z0, FLY_Y = -21.0, 2.9
BANANA_YAW_E = -70.0                             # faces the lens / the incoming cop in the side view
BANANA = GROCERY['banana_guy_spot']              # (3.5, 0, -26.4)
T_LAUNCH = CUE['s03_b3'] + 0.62                  # leaves the ground (cut to the side view)
S03E_CUT = T_LAUNCH
T_HIT = CUE['fx_s03_crash_peak'] - 0.36          # cop meets banana guy
T_CRASH = CUE['fx_s03_crash_peak']               # banana guy hits the yogurt glass (cups explode)
COP_LAUNCH = (3.5, 0.0, -18.8)                   # cheated back up the aisle for a longer flight
HIT_Z = -27.4 + 2.55                             # missile CENTRE when his fists reach the banana guy
STOP_Z = GROCERY['impact'][2] + 2.75            # missile centre when the banana guy hits the glass
IMPACT = GROCERY['impact']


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


def vib(g, amp, seed=0.0):
    n = math.floor(g * FPS + 1e-6)
    return amp * math.sin(n * 2.399 + seed) * math.cos(n * 1.13 + 2 * seed)


def head_px(cam, pose, style=MT):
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
    r = (-math.cos(a), 0.0, math.sin(a))       # screen-right when looking at the character's face
    return (center[0] + f[0] * dist + r[0] * side, center[1] + up, center[2] + f[2] * dist + r[2] * side)


def yaw_to(a, b):
    return math.degrees(math.atan2(b[0] - a[0], b[2] - a[2]))


def speed_ov(t, xy, dur=0.3, strength=1.0, mode='radial'):
    if 0 <= t < dur:
        return [{'kind': 'fx', 'name': 'speed', 'xy': xy, 't': t, 'dir': mode, 'strength': strength * (1 - t / dur)}]
    return []


def look(center, radius=11):
    return S.grocery_look(center, radius)


def set_items(g, cam, t_crash=None):
    return S.grocery_items(g, cam=cam, t_crash=t_crash)


# ------------------------------------------------------------------ the twitch (the star)
def last_cue(g, cues):
    past = [c for c in cues if c <= g + 1e-6]
    return past[-1] if past else None


def twitch_pose(p, g, cues, amp=5.0):
    """eye_l_squish fully shut on each cue + head jolt."""
    sq = toon.twitch_k(g, cues)
    p['eye_l_squish'] = max(float(p.get('eye_l_squish', 0.0) or 0.0), sq)
    p['head_pitch'] = float(p.get('head_pitch', 0.0) or 0.0) + toon.twitch_jolt(g, cues, amp)
    p['head_yaw'] = float(p.get('head_yaw', 0.0) or 0.0) - 0.5 * toon.twitch_jolt(g, cues, amp)
    return p


def twitch_fx(st, p, cam, g, cues, size=ARROW_SIZE, idle=0.0, ring=1.0):
    """orange blinker arrow beside the LEFT eye (lit on each cue, dim `idle` between) + click ring."""
    bp = toon.blinker_point(st, p, 'l', gap=ARROW_GAP)
    eye = toon.eye_world(st, p, 'l')
    d = 1 if project(cam, bp)[0] > project(cam, eye)[0] else -1
    c = last_cue(g, cues)
    out = []
    dt = (g - c) if c is not None else -1.0
    lit = TW.blinker_cue(bp, dt, size, d) if c is not None else []
    if lit:
        out += [dict(it, size=(it['size'][0] * GLOW_K, it['size'][1] * GLOW_K), alpha=it['alpha'] * 0.75)
                if str(it.get('tex_key', ''))[:10] == "('fxss_glo" else it for it in lit]
    elif idle > 0:
        out += TW.blinker_arrow(bp, 0.0, size, d, off_alpha=idle)
    if c is not None and ring > 0:
        rp = toon.blinker_point(st, p, 'l', gap=ARROW_GAP + 0.25 * size)
        out += TW.click_ring(rp, dt, size * 0.75 * ring, cam=cam['pos'])
    return out, bp


# ================================================================== poses
def milo_pose(pos, yaw, g, extra=None, phase=0.0):
    p = {'pos': pos, 'yaw': yaw, 'face': 'deadpan', 'eye_bags': 1.0, 'blink': blink_at(g, 3.2, phase)}
    if extra:
        p.update(extra)
    p['lift'] = float(p.get('lift', 0.0) or 0.0) + 0.012 * math.sin(g * 2.2 + phase)
    return p


# ================================================================== S01
def s01(t, g):
    if g < CUE['s01_b2']:
        return _s01_a(g)
    return _s01_b(g)


def _s01_pose(g, extra=None):
    p = milo_pose(MILO_S01, MILO_S01_YAW, g, {'blink': 0.0, 'arm_r': (52.0, 6.0), 'elbow_r': 62.0,
                                              'hand_r': 'fist', 'arm_l': (0.0, 4.0)}, 0.0)
    # dead-eyed: one slow heavy blink in the hold
    u = (g - 0.9) / 0.5
    if 0 <= u < 1:
        p['blink'] = math.sin(math.pi * u)
    if extra:
        p.update(extra)
    return p


def _held_can(p, g):
    tc = g - CUE['fx_s01_crack']
    M = toon.hand_upright(MT, p, 'r')
    if tc < 0:
        return TW.energy_can(m=M @ _sc(CANS_SCALE * 0.85), state='open')
    k = snap(tc, 3 * F, 0.2, 0.2)
    return TW.energy_can(m=M @ _sc(CANS_SCALE * 0.85), state='crushed', crush=clamp(k))


def _sc(s):
    return np.diag([s, s, s, 1.0])


def _s01_a(g):
    tc = g - CUE['fx_s01_crack']
    p = _s01_pose(g)
    if tc >= 0:      # squeeze jolt on the crush
        p['head_pitch'] = 3.0 * math.exp(-tc * 10) * math.sin(tc * 40)
    hc = toon.head_center(MT, _s01_pose(0.0))
    u = smooth(g / CUE['s01_b2'])
    cam = framed(add(hc, add(S01A_OFF, (0, 0, 1.2 * u))), hc, lerp(S01A_FOV[0], S01A_FOV[1], u), S01A_HXY)
    cam = shake(cam, tc, 0.06, 0.2, 21.0)
    items = set_items(g, cam) + toon.avatar_items(MT, p) + _held_can(p, g)
    items += TW.energy_cans_group(CANS_POS, n=4, radius=CANS_R, scale=CANS_SCALE, seed=3, crushed=(2,), open_=(0, 3))
    ov = []
    hw = pt_px(cam, toon.hand_world(MT, p, 'r'), 120)
    if tc >= 0:
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': (hw[0] + 40, hw[1] - 30), 't': tc, 'size': 150})
    fr = {'cam': cam, 'items': items, **look(MILO_S01), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, p), 'can_hand': hw,
                  'cans': pt_px(cam, add(CANS_POS, (0, 0.6, 0)), 80)}
    return fr


def _s01_b(g):
    tb = g - CUE['s01_b2']
    p = _s01_pose(g, {'blink': 0.0})
    # "starts": lid tremor builds before the first full twitch
    if g < TW_S01[0] - 2 * F:
        ramp = smooth((g - CUE['s01_b2'] - 0.25) / 0.5)
        p['eye_l_squish'] = ramp * (0.12 + 0.12 * (0.5 + 0.5 * math.sin(g * 47.0)))
    p = twitch_pose(p, g, TW_S01, 5.0)
    p['brows'] = None
    hc0 = toon.head_center(MT, _s01_pose(0.0))
    k = snap(tb, 4 * F, 0.1, 0.3)
    ua = smooth(1.0)
    posA = add(hc0, add(S01A_OFF, (0, 0, 1.2 * ua)))
    posB = add(hc0, S01B_OFF)
    pos = lerp(posA, posB, clamp(k, 0, 1.1))
    c = last_cue(g, TW_S01)
    bump = punch(g - c, 0.04, 2 * F, 0.15) if c is not None else 1.0
    drift = 1.0 - 0.04 * smooth((g - CUE['s01_b2']) / 2.4)
    fov = lerp(S01A_FOV[1], S01B_FOV, clamp(k, 0, 1.0)) * bump * drift
    hxy = lerp(S01A_HXY, S01B_HXY, clamp(k))
    cam = framed(pos, hc0, fov, hxy)
    items = set_items(g, cam) + toon.avatar_items(MT, p) + _held_can(p, g)
    fx, bp = twitch_fx(MT, p, cam, g, TW_S01, ARROW_SIZE, idle=0.35 if g >= TW_S01[0] else 0.0)
    items += fx
    ov = speed_ov(tb, (S01B_HXY[0], S01B_HXY[1]), 0.22, 0.8)
    fr = {'cam': cam, 'items': items, **look(MILO_S01), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, p), 'arrow': pt_px(cam, bp, 60)}
    return fr


# ================================================================== S02
def s02(t, g):
    if g < CUE['s02_b2']:
        return _s02_a(g)
    if g < CUE['s02_b3']:
        return _s02_b(g)
    if g < CUE['s02_b4']:
        return _s02_c(g)
    return _s02_d(g)


def _basket(p, contents=('cans', 'banana', 'cereal')):
    M = toon.hand_upright(MT, p, 'l') @ toon.trans(0, -0.83, 0)
    return TW.shopping_basket(m=M, contents=contents)


def _walk_pose(g):
    t0 = CUT['S02'][0]
    u = (g - t0) / (CUE['s02_b2'] - t0)
    pos = lerp(WALK_A, WALK_B, u)
    dart = math.sin((g - t0) * 3.1)
    look_x = 0.55 if dart > 0.3 else (-0.55 if dart < -0.3 else 0.0)
    p = milo_pose(pos, 180.0, g, {'look': (look_x, 0.0), 'head_yaw': 6.0 * look_x})
    q = toon.stiff_walk(p, g - t0, speed=1.15, basket=True)
    q['head_yaw'] = 6.0 * look_x
    return q


def _s02_a(g):
    p = _walk_pose(g)
    t0 = CUT['S02'][0]
    hc = toon.head_center(MT, p)
    hc_s = (WALK_A[0], hc[1], hc[2])
    cam = framed(add(hc_s, S02A_OFF), hc_s, S02A_FOV - 2.0 * smooth((g - t0) / 1.8), S02A_HXY)
    items = set_items(g, cam) + toon.avatar_items(MT, p) + _basket(p)
    fr = {'cam': cam, 'items': items, **look(p['pos']), 'overlay': []}
    fr['_dbg'] = {'milo': head_px(cam, p), 'basket': pt_px(cam, toon.hand_world(MT, p, 'l'), 90)}
    return fr


def _biker_pose(g, extra=None):
    p = {'pos': BIKER_S02, 'yaw': BIKER_S02_YAW, 'face': 'deadpan', 'blink': blink_at(g, 2.9, 1.1),
         'arm_r': (48.0, 4.0), 'elbow_r': 70.0, 'hand_r': 'fist'}
    if extra:
        p.update(extra)
    p['lift'] = float(p.get('lift', 0.0) or 0.0) + 0.015 * math.sin(g * 1.9 + 0.5)
    return p


def _held_milk(p, extra_m=None):
    M = toon.hand_upright(BK, p, 'r') @ toon.trans(0, -0.5 * MILK_SCALE, 0.05) @ _sc(MILK_SCALE)
    return TW.milk_carton(m=M)


def _s02_b(g):
    ts = g - CUE['fx_s02_scratch']
    pm = milo_pose(MILO_S02, MILO_S02_YAW, g, {'look': (0.4, 0.1)}, 0.4)
    # frozen stare before the winks, eyebrows up a touch on the scratch
    pm = twitch_pose(pm, g, TW_S02, 5.0)
    hb_turn = snap(ts, 3 * F, 0.25, 0.25)
    pb = _biker_pose(g, {'head_yaw': lerp(-35.0, -6.0, clamp(hb_turn, 0, 1.2)),
                         'face': 'shocked' if ts >= 0 else 'deadpan'})
    if ts >= 0:
        pb['blink'] = 0.0
    cam = framed(S02B_POS, S02B_AIM, S02B_FOV * punch(ts, 0.1), S02B_AXY)
    items = set_items(g, cam) + toon.avatar_items(MT, pm)
    items += toon.avatar_items(BK, pb) + _held_milk(pb)
    fx, bp = twitch_fx(MT, pm, cam, g, TW_S02, 0.55)
    items += fx
    ov = []
    if ts >= 0:
        hb = head_px(cam, pb, BK)
        ov += speed_ov(ts, (hb[0], hb[1]), 0.25, 0.4)
    fr = {'cam': cam, 'items': items, **look(lerp(MILO_S02, BIKER_S02, 0.5), 12), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, pm), 'biker': head_px(cam, pb, BK), 'arrow': pt_px(cam, bp, 60)}
    return fr


T_DROP = CUE['fx_s02_splat'] - 0.42


def _milk_fall(pb, g):
    """falling carton: (items, floor point)"""
    M0 = toon.hand_upright(BK, pb, 'r') @ toon.trans(0, -0.5 * MILK_SCALE, 0.05)
    p0 = M0[:3, 3]
    floor = (float(p0[0]), 0.0, float(p0[2]) + 0.25)
    td = g - T_DROP
    if td < 0:
        return TW.milk_carton(m=M0 @ _sc(MILK_SCALE)), floor
    if g >= CUE['fx_s02_splat']:
        return [], floor
    u = td / (CUE['fx_s02_splat'] - T_DROP)
    y = float(p0[1]) + (0.0 - float(p0[1])) * u * u
    M = toon.trans(float(p0[0]), y, float(p0[2]) + 0.25 * u) @ toon.rot_y(BIKER_S02_YAW) @ toon.rot_z(25 * u) @ _sc(MILK_SCALE)
    return TW.milk_carton(m=M), floor


def _biker_close_pose(g):
    tsx = g - CUE['fx_s02_sax']
    kb = clamp((g - CUE['fx_s02_sax']) / 0.15)
    p = _biker_pose(g, {'face': 'shocked' if tsx < 0 else 'coy', 'blush': kb, 'head_yaw': -6.0})
    if tsx >= 0:
        p['head_pitch'] = 4.0 * snap(tsx, 3 * F, 0.3)
        p['blink'] = 0.0
    if g >= T_DROP:
        p['hand_r'] = 'open'
        r = snap(g - T_DROP, 3 * F, 0.2)
        p['arm_r'] = (48.0 - 8.0 * r, 4.0)
    return p


def _s02_c(g):
    p = _biker_close_pose(g)
    hc0 = toon.head_center(BK, _biker_pose(CUE['s02_b3'], {'head_yaw': -6.0}))
    camF = framed(orbit(hc0, BIKER_S02_YAW, S02C_D, S02C_UP, S02C_SIDE), hc0, S02C_FOV, S02C_HXY)
    milk, floor = _milk_fall(p, g)
    fl_pos = orbit(floor, BIKER_S02_YAW, 6.0, 3.6, -0.4)
    camL = framed(fl_pos, add(floor, (0, 0.4, 0)), S02C_FLOOR_FOV, S02C_FLOOR_HXY)
    kt = smooth((g - (T_DROP + 0.08)) / 0.3)
    cam = {'pos': lerp(camF['pos'], camL['pos'], kt), 'target': lerp(camF['target'], camL['target'], kt),
           'fov': lerp(camF['fov'], camL['fov'], kt)}
    tsp = g - CUE['fx_s02_splat']
    cam = shake(cam, tsp, 0.08, 0.25, 20.0)
    tsx = g - CUE['fx_s02_sax']
    cam['fov'] *= punch(tsx, 0.1) if kt <= 0 else 1.0
    items = set_items(g, cam) + toon.avatar_items(BK, p) + milk
    items += TW.milk_burst(floor, tsp, size=1.2, seed=5, yaw=BIKER_S02_YAW)
    if tsx >= 0 and kt < 0.9:
        items += TW.blush_glow(toon.eye_world(BK, p, 'r', out=0.3), tsx, 0.6, n=4, seed=2, k=clamp(tsx / 0.2))
    ov = []
    if tsp >= 0:
        fp = pt_px(cam, floor)
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': (fp[0], fp[1] - 40), 't': tsp, 'size': 220})
    fr = {'cam': cam, 'items': items, **look(BIKER_S02, 10), 'overlay': ov}
    fr['_dbg'] = {'biker': head_px(cam, p, BK), 'milk': pt_px(cam, floor, 120)}
    return fr


def _s02_d(g):
    tb = g - CUE['s02_b4']
    tm = g - CUE['w_midnight']
    k = snap(tb - 0.12, 5 * F, 0.12, 0.3)
    m = 0.0
    if 0 <= tm < 0.5:
        m = 0.65 * abs(math.sin(math.pi * tm / 0.25))
    p = _biker_pose(g, {'face': 'coy', 'blush': 1.0, 'mouth_open': m, 'blink': 0.0, 'hand_r': 'open',
                        'arm_r': (40.0, 4.0), 'head_yaw': -6.0})
    p = toon.whisper(p, WHISPER_K * clamp(k, 0, 1.1), BK, 'r')
    hc0 = toon.head_center(BK, toon.whisper(_biker_pose(0.0, {'head_yaw': -6.0, 'arm_r': (40.0, 4.0)}), WHISPER_K, BK, 'r'))
    u = smooth(tb / (CUT['S02'][1] - CUE['s02_b4']))
    camF = framed(orbit(hc0, BIKER_S02_YAW, S02D_D - 0.6 * u, 0.0, S02D_SIDE), hc0,
                  lerp(S02D_FOV[0], S02D_FOV[1], u), S02D_HXY)
    # opens on the milk puddle and tilts up into the face
    floor = _milk_fall(_biker_close_pose(CUE['s02_b3']), CUE['s02_b3'])[1]
    camL = framed(orbit(floor, BIKER_S02_YAW, 6.0, 3.6, -0.4), add(floor, (0, 0.4, 0)), S02C_FLOOR_FOV,
                  S02C_FLOOR_HXY)
    kt = smooth(tb / 0.28)
    cam = {'pos': lerp(camL['pos'], camF['pos'], kt), 'target': lerp(camL['target'], camF['target'], kt),
           'fov': lerp(camL['fov'], camF['fov'], kt)}
    items = set_items(g, cam) + toon.avatar_items(BK, p)
    items += TW.milk_burst(floor, g - CUE['fx_s02_splat'], size=1.2, seed=5, yaw=BIKER_S02_YAW)
    items += TW.blush_glow(toon.eye_world(BK, p, 'r', out=0.3), g - CUE['fx_s02_sax'], 0.6, n=4, seed=2, k=0.8)
    fr = {'cam': cam, 'items': items, **look(BIKER_S02, 10), 'overlay': []}
    fr['_dbg'] = {'biker': head_px(cam, p, BK)}
    return fr


# ================================================================== S03
def s03(t, g):
    if g < CUE['s03_b2']:
        return _s03_a(g)
    if g < CUE['w_cop']:
        return _s03_b(g)
    if g < CUE['s03_b3']:
        return _s03_c(g)
    if g < S03E_CUT:
        return _s03_d(g)
    return _s03_e(g)


def _s03_a(g):
    tg = g - CUE['fx_s03_gasp']
    p = milo_pose(MILO_S03, MILO_S03_YAW, g, {'face': 'nervous' if tg < 0 else 'scrunch', 'blink': 0.0,
                                              'mouth_open': 0.3}, 0.2)
    if tg >= 0:
        p['head_pitch'] = 6.0 * (1 - snap(tg, 3 * F, 0.3)) + vib(g, 1.6)
        p['head_yaw'] = vib(g, 2.2, 1.3)
    hc0 = toon.head_center(MT, milo_pose(MILO_S03, MILO_S03_YAW, 0.0))
    u = smooth((g - CUT['S03'][0]) / 1.2)
    fov = lerp(S03A_FOV[0], S03A_FOV[1], 0.0) * punch(tg, 0.2) * (1 - 0.04 * u)
    cam = framed(orbit(hc0, MILO_S03_YAW, S03A_D, 0.1, 0.3), hc0, fov, S03A_HXY)
    cam = shake(cam, tg, 0.05, 0.3, 22.0)
    items = set_items(g, cam) + toon.avatar_items(MT, p)
    ov = []
    if tg >= 0:
        hp = head_px(cam, p)
        ov.append({'kind': 'fx', 'name': 'sweatdrops', 'xy': (hp[0] + int(hp[2] * 0.55), hp[1] - int(hp[2] * 0.4)),
                   't': tg % 0.7, 'size': 130})
    fr = {'cam': cam, 'items': items, **look(MILO_S03, 10), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, p)}
    return fr


def _cop_pose(g, yaw, extra=None, pos=COP):
    p = {'pos': pos, 'yaw': yaw, 'face': 'deadpan', 'blink': blink_at(g, 3.4, 0.6)}
    if extra:
        p.update(extra)
    return p


def _s03_b(g):
    tt = g - CUE['tw_10']
    pm = milo_pose(MILO_S03, MILO_S03_YAW, g, {'face': 'scrunch' if tt < 0.35 else 'nervous', 'blink': 0.0,
                                                'mouth_open': 0.4}, 0.2)
    pm = twitch_pose(pm, g, TW_S03, 9.0)
    pm['roll'] = 4.0 * math.exp(-max(0.0, tt) * 6) * math.sin(max(0.0, tt) * 30)
    kn = clamp((g - (CUE['tw_10'] + 0.55)) / 0.75)
    pc = _cop_pose(g, COP_YAW_B, pos=COP_B, extra={'face': 'angry' if tt > 0.25 else 'deadpan', 'blink': 0.0 if tt > 0.25 else blink_at(g, 3.4)})
    pc = toon.nod(pc, k=kn, amp=16.0)
    cam = framed(S03B_POS, S03B_AIM, S03B_FOV * (1 - 0.03 * smooth(tt / 1.4)), S03B_AXY)
    items = set_items(g, cam) + toon.avatar_items(MT, pm) + toon.avatar_items(CP, pc)
    fx, bp = twitch_fx(MT, pm, cam, g, TW_S03, 0.6)
    items += fx
    fr = {'cam': cam, 'items': items, **look(lerp(MILO_S03, COP_B, 0.5), 12), 'overlay': []}
    fr['_dbg'] = {'milo': head_px(cam, pm), 'cop': head_px(cam, pc, CP), 'arrow': pt_px(cam, bp, 60)}
    return fr


def _ear_pose(p, k):
    st = CP
    tgt = toon.mouth_point(st, p, out=0.0)
    hc = toon.head_center(st, p)
    # the cop's own right ear: beside the head, a little forward
    a = math.radians(p['yaw'])
    r = (math.cos(a), 0.0, -math.sin(a))
    ear = (hc[0] + r[0] * 0.62, hc[1] - 0.05, hc[2] + r[2] * 0.62)
    q = toon._reach_k(p, 'r', ear, st, k)
    q['hand_r'] = 'open'
    return q


def _s03_c(g):
    tb = g - CUE['w_cop']
    tr = g - CUE['fx_s03_radio']
    kn = clamp((tb - 0.15) / 0.7)
    pc = _cop_pose(g, COP_YAW_C, {'face': 'angry', 'blink': blink_at(g, 3.0, 2.0)}, COP_B)
    pc = toon.nod(pc, k=kn, amp=15.0)
    if tr > -0.12:
        pc = _ear_pose(pc, snap(tr + 0.12, 3 * F, 0.15))
        if tr >= 0:
            pc['face'] = 'grit'
    hc0 = toon.head_center(CP, _cop_pose(0.0, COP_YAW_C, pos=COP_B))
    u = smooth(tb / 1.5)
    fov = lerp(S03C_FOV[0], S03C_FOV[1], u) * punch(tr, 0.18)
    cam = framed(orbit(hc0, COP_YAW_C, S03C_D, -0.6, -0.4), hc0, fov, S03C_HXY)
    items = set_items(g, cam) + toon.avatar_items(CP, pc)
    if tr >= 0:
        ear = toon.hand_world(CP, pc, 'r')
        items += TW.click_ring(ear, tr % 0.25 if tr < 0.75 else 1.0, 0.55, cam=cam['pos'], color=(140, 255, 170))
    fr = {'cam': cam, 'items': items, **look(COP_B, 10), 'overlay': []}
    fr['_dbg'] = {'cop': head_px(cam, pc, CP), 'shirt': pt_px(cam, add(COP_B, (0, 3.3, 0)), 80)}
    return fr


def _cop_flight_center(g):
    """missile body centre along the spear line (-Z): takeoff, fists meet the banana guy at T_HIT, carry him
    into the glass by T_CRASH, then drop face-down in front of the fridge."""
    if g < T_HIT:
        u = clamp((g - T_LAUNCH) / (T_HIT - T_LAUNCH))
        z = FLY_Z0 + (HIT_Z - FLY_Z0) * u
        y = FLY_Y - 0.9 * (1 - smooth(u / 0.18))
        return (LINE_X, y, z)
    if g < T_CRASH:
        u = (g - T_HIT) / (T_CRASH - T_HIT)
        return (LINE_X, FLY_Y + 0.15 * math.sin(math.pi * u), HIT_Z + (STOP_Z - HIT_Z) * u)
    u = clamp((g - T_CRASH) / 0.4)
    return (LINE_X, max(0.65, FLY_Y - (FLY_Y - 0.65) * u * u), STOP_Z + 0.5 * u)


def _s03_d(g):
    tb = g - CUE['s03_b3']
    tl = g - T_LAUNCH
    if tl < 0:
        k = smooth(tb / 0.3)
        pc = _cop_pose(g, 180.0, {'face': 'grit', 'blink': 0.0, 'bend': 28.0 * k, 'knee_l': 45.0 * k,
                                  'knee_r': 45.0 * k, 'arm_l': (-40.0 * k, 10.0), 'arm_r': (-40.0 * k, 10.0),
                                  'elbow_l': 20.0, 'elbow_r': 20.0, 'head_pitch': -18.0 * k, 'lift': -0.45 * k,
                                  'hand_l': 'fist', 'hand_r': 'fist'}, COP_LAUNCH)
    else:
        pc = toon.missile(_cop_pose(g, 180.0, {'blink': 0.0}), center=_cop_flight_center(g), k=clamp(tl / (3 * F)))
    aim = add(COP_LAUNCH, (0, 4.3, 0))
    cam = framed(add(COP_LAUNCH, S03D_OFF), aim, S03D_FOV * (1 - 0.06 * smooth(tb / 0.5)), S03D_HXY)
    items = set_items(g, cam) + toon.avatar_items(CP, pc)
    ov = speed_ov(tl, S03D_HXY, 0.3, 1.0)
    fr = {'cam': cam, 'items': items, **look(COP_LAUNCH, 10), 'overlay': ov}
    fr['_dbg'] = {'cop': head_px(cam, pc, CP)}
    return fr


def _banana_center(g):
    """speared: carried on the cop's fists into the glass, then stuck in the broken door."""
    a = np.array([LINE_X, 2.7, BANANA_E[2]])
    b = np.array([LINE_X, IMPACT[1], IMPACT[2] + 0.35])
    if g < T_CRASH:
        u = clamp((g - T_HIT) / (T_CRASH - T_HIT))
        c = a + (b - a) * u
        return tuple(float(v) for v in c)
    u = clamp((g - T_CRASH) / 0.45)
    return tuple(float(v) for v in b + np.array([0.0, -0.3 * u * u, -0.35 * u]))


def _banana_pose(g):
    th = g - T_HIT
    if th < 0:
        lk = snap(g - (T_HIT - 0.42), 3 * F, 0.2)
        return {'pos': BANANA_E, 'yaw': 90.0, 'face': 'shocked' if lk > 0.5 else 'neutral',
                'blink': 0.0 if lk > 0.5 else blink_at(g, 2.7, 0.4),
                'arm_r': (62.0 + 20.0 * lk, 8.0), 'elbow_r': 45.0 - 25.0 * lk, 'hand_r': 'fist',
                'arm_l': (10.0 + 50.0 * lk, 25.0 * lk), 'elbow_l': 30.0 * lk,
                'head_yaw': BANANA_LOOK * lk, 'lift': 0.25 * math.sin(math.pi * clamp((g - (T_HIT - 0.42)) / 0.25))}
    tf = min(th, T_CRASH - T_HIT + 0.05)
    return toon.flung({'yaw': 90.0}, tf, center=_banana_center(g), spin=0.45)


def _banana_bunch(pb, g):
    th = g - T_HIT
    if th < 0:
        M = toon.hand_upright(BG, pb, 'r') @ toon.trans(0, 0.1, 0.1)
        return TW.banana_bunch(m=M, n=5)
    u = clamp(th / 0.9)
    pos = (LINE_X + 0.8 * u, 4.6 + 2.6 * u - 4.0 * u * u, BANANA_E[2] - 1.0 * u)
    return TW.banana_bunch(pos=(pos[0], max(0.2, pos[1]), pos[2]), rot=(200 * u, 90 * u, 140 * u))


def _side_cull(items):
    """drop the banana stand + produce bins between the side camera and the spear line (floor, ceiling, glows kept)."""
    out = []
    for it in items:
        tk = it.get('tex_key')
        if it.get('ceiling') or (isinstance(tk, tuple) and len(tk) > 1 and tk[1] == 'floor') or \
                (isinstance(tk, tuple) and tk[0] == 'sl_glow'):
            out.append(it)
            continue
        m = it.get('m')
        c = np.asarray(m, float).reshape(4, 4)[:3, 3] if m is not None else np.array(it.get('pos', (0, 99, 0)), float)
        if CULL_BOX[0] < c[0] < CULL_BOX[1] and CULL_BOX[2] < c[2] < CULL_BOX[3] and c[1] < 9.5:
            continue
        out.append(it)
    return out


def _streaks(g, center):
    """horizontal white motion streaks trailing behind the missile (world boxes along +Z)."""
    out = []
    if g >= T_CRASH:
        return out
    for i in range(9):
        r = np.random.default_rng((77, i))
        dy, dx, L, ph = r.uniform(-0.9, 0.9), r.uniform(-0.6, 0.6), r.uniform(1.6, 3.4), r.uniform(0, 1)
        u = ((g - T_LAUNCH) * 3.0 + ph) % 1.0
        z = center[2] + 2.6 + 0.4 + u * 2.5 + L / 2
        a = 0.75 * math.sin(math.pi * u) * clamp((g - T_LAUNCH) / 0.06)
        out.append(TW.FX._add({'kind': 'box', 'size': (0.05, 0.05, L), 'color': (255, 255, 255),
                            'm': toon.trans(center[0] + dx, center[1] + dy, z)}, a))
    return out


def _s03_e(g):
    tc = g - T_CRASH
    th = g - T_HIT
    tl = g - T_LAUNCH
    cc = _cop_flight_center(g)
    pc = toon.missile(_cop_pose(g, 180.0, {'blink': 0.0}), center=cc, k=clamp(0.55 + tl / (4 * F)))
    pc['face'] = 'grit'
    pb = _banana_pose(g)
    u = smooth((g - T_LAUNCH) / (T_CRASH - T_LAUNCH))
    zc = lerp(SIDE_Z[0], SIDE_Z[1], u)
    cam = framed((LINE_X + SIDE_D, SIDE_Y, zc), (LINE_X, SIDE_AIMY, zc), SIDE_FOV, SIDE_AXY)
    if tc >= 0:
        cam = shake(cam, tc, 0.32, 0.55, 17.0, roll=2.5)
    cam = shake(cam, th, 0.12, 0.2, 23.0, 1.1)
    items = _side_cull(set_items(g, cam, t_crash=T_CRASH)) + toon.avatar_items(CP, pc) + toon.avatar_items(BG, pb)
    items += _banana_bunch(pb, g) + _streaks(g, cc)
    imp = (IMPACT[0], IMPACT[1], IMPACT[2] + 0.6)
    items += TW.impact_star(add(imp, (0.6, 0.6, 0.3)), tc, 1.4, life=0.45)
    if tc >= 0:
        items += TW.yogurt_explosion(tc, imp, dir=(0.45, 0.45, 1.0), n=26, size=1.1, seed=7, floor=0.0, spread=1.2,
                                     wall=((IMPACT[0], IMPACT[1], IMPACT[2] + 0.05), (0, 0, 1)))
    if th >= 0:
        items += TW.impact_star((LINE_X + 0.8, 3.2, HIT_Z - 2.7), th, 0.7, color=(255, 255, 255), life=0.22)
    ov = []
    ip = pt_px(cam, imp)
    if tc >= 0:
        ov.append({'kind': 'fx', 'name': 'flash', 't': tc, 'alpha': 0.6})
        ov.append({'kind': 'fx', 'name': 'stars', 'xy': (ip[0] - 60, ip[1] - 120), 't': tc, 'size': 200})
    fr = {'cam': cam, 'items': items, **look((LINE_X, 0, -26.0), 11), 'overlay': ov}
    fr['_dbg'] = {'cop': head_px(cam, pc, CP), 'banana': head_px(cam, pb, BG), 'impact': pt_px(cam, imp, 200),
                  'cop_mid': pt_px(cam, cc, 60)}
    return fr


SHOTS = {'S01': s01, 'S02': s02, 'S03': s03}
