r"""shots_a.py - ACT A, S01-S03: the heist.  Bloodshot gamer drops a glowing pad -> whip-pan -> masked Milo
kicks the jewelry door -> hammer BOINGS off reinforced glass -> BONK into his own skull (bump) -> alarm ->
grabs ONE 50% OFF watch and bolts -> street run, 2 wanted stars -> waddle behind the red dumpster ->
crouches in a tiny bush, dead still.
Owner: ANIMATOR A.  Pure functions of (t, g); every sync point comes from timing.CUE / CUT.

Setups
    S01 A  cut (frame 0)     gamer close: glowing pad already falling from his hands, bloodshot stare, push-in;
                             WHIP_OUT: camera whips right (speed lines)
    S01 B  s01_b2            exterior low wide: whip lands on the JEWELRY facade, masked Milo struts to the door
    S01 C  KICK_CUT          reverse low angle from inside: chamber, KICK ON fx_s01_kick (door bursts in), cocky
                             hold, punch-in on "brain-dead"
    S02 A  cut               over the display case: hammer raised, smug; swing ON fx_s02_boing_peak (BOING, wobble)
    S02 B  GLASS_CUT         low on the intact glass: hammer quivering on it, his stunned face above
    S02 C  s02_b3            face medium-close: hammer trembles, rebounds into the forehead ON fx_s02_bonk_peak
                             (bump pops, bonk stars, shake, punch), dazed
    S02 D  fx_s02_alarm      insert up at the ceiling beacon: spins, red flood
    S02 E  GRAB_CUT          50% OFF stand: snatches ONE watch, bolts at the lens ON fx_s02_sprint
    S03 A  cut               street run, watch up; 2 wanted stars pop ON fx_s03_ding, smug
    S03 B  s03_b2            back lot: waddles behind the red dumpster
    S03 C  s03_b3            tiny bush: drops into the crouch (rustle), butt high, slow push
    S03 D  fx_s03_crickets   tighter, DEAD STILL deadpan hold
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project, trans
import toon as T
import props_hx as H
import set_heist as S
from set_heist import HEIST as HX

F = 1.0 / FPS
GM = 'milo_gamer'
RB = 'milo_robber'

# ================================================================== placements / cameras (director-tweakable)
# S01 A: gamer close
GAMER_SEAT, GAMER_YAW, GAMER_SEAT_Y = HX['gamer_seat'], HX['gamer_yaw'], HX['gamer_seat_y']
CAM_S01A_POS = (-399.35, 3.85, -4.4)
CAM_S01A_FOV = (60.0, 54.0)                        # slow push over the beat
CAM_S01A_HXY = (520, 400)
PAD_SCALE = 0.5
PAD_YAW, PAD_TILT, PAD_ROLL = 8.0, 62.0, 14.0           # buttons face up + toward the lens at frame 0
PAD_SPIN = (140.0, 70.0)                           # deg/s tumble (x, z)
PAD_T0 = 0.03                                      # the pad has been falling this long at frame 0
PAD_VEL = (0.15, 1.6, -2.2)                         # world: toward the camera (-Z), a little up
WHIP_OUT = CUE['s01_b2'] - 5 * F                   # whip starts (camera pans right)
WHIP_DEG = 75.0
# S01 B: exterior establishing
CAM_S01B = {'pos': (-4.2, 0.9, 20.5), 'target': (0.2, 5.6, 10.8), 'fov': 62}
WHIP_IN_DEG = -45.0
STRUT_A, STRUT_B = (-1.6, 0.35, 15.0), HX['store_kick_stand']
KICK_CUT = CUE['fx_s01_kick'] - 0.32
# S01 C: inside, low, looking out through the door
CAM_S01C_POS = (-3.0, 1.4, 3.6)
CAM_S01C_FOV = 56.0
CAM_S01C_HXY = (540, 560)
T_KICK = CUE['fx_s01_kick']
T_BRAIN = T_KICK + 0.95                            # punch-in on "brain-dead"
# S02
CASE_SCALE = 1.1
CASE_GLASS_TOP = 3.25 * CASE_SCALE
HAM_SCALE = 0.9                                    # prop scale in the fist
ROB_CASE = HX['robber_case']
ROB_YAW = 180.0
T_BOING = CUE['fx_s02_boing_peak']
T_BONK = CUE['fx_s02_bonk_peak']
T_ALARM = CUE['fx_s02_alarm']
T_SPRINT = CUE['fx_s02_sprint']
K_HOLD, K_COCK = 0.14, 0.0                         # hammer held high / cocked back before the swing
SWING_DUR = 0.26                                   # accelerating swing ending ON the boing peak
WIND_T0 = CUE['s02_b1'] + 0.55                     # wind-up (hammer cocks back) starts
CAM_S02A_POS = (1.8, 5.4, -7.8)
CAM_S02A_FOV = 58.0
CAM_S02A_HXY = (520, 570)
GLASS_CUT = T_BOING + 0.62
CAM_S02B_POS = (1.2, 3.95, -5.8)
CAM_S02B_FOV = 42.0
CAM_S02B_HXY = (470, 400)
CAM_S02C_D, CAM_S02C_YAWOFF, CAM_S02C_UP, CAM_S02C_FOV, CAM_S02C_HXY = 8.0, -12.0, 1.0, 38.0, (520, 540)
REBOUND_DUR = 3 * F
HAM_DROP = 0.32                                    # s after the bonk: the hammer slips off the face and drops
REB_K0 = 0.3                                       # rebound starts part-way (skips the below-glass start)
ALARM_POS = HX['alarm']
CAM_S02D_POS = (-2.4, 4.6, 8.6)
CAM_S02D_AIM = (0.0, 10.4, 2.5)
CAM_S02D_FOV = 52.0
CAM_S02D_AXY = (540, 480)
GRAB_CUT = T_ALARM + 0.72
SALE_POS = (2.25, 0.0, 5.6)                         # moved right of the set landmark (side-by-side grab)
SALE_YAW = 160.0                                   # board + sign turned toward the grab camera
GRAB_SPOT = (3.5, 0.0, 5.0)                        # Milo beside the stand (his right hand reaches it)
GRAB_YAW = 185.0
WATCH_SCALE = 2.1
WATCH_SCALE_RUN = 1.7                              # S03 run: smaller so it stays under the HUD stars
T_GRAB = GRAB_CUT + 0.32                           # the watch leaves the board
RUN_END = (0.3, 0.0, 10.8)                         # he exits past the lens
CAM_S02E_POS = (4.6, 4.7, -2.8)
CAM_S02E_AIM = (4.7, 4.3, 5.3)
CAM_S02E_FOV = 50.0
CAM_S02E_AXY = (520, 560)
# S03
T_DING = CUE['fx_s03_ding']
RUN_S = (0.474, 0.52)                              # camera stays between two street lamps
CAM_S03A_OFF = (6.0, 4.6, 8.6)                     # tracking cam offset from the runner's feet
CAM_S03A_AIMOFF = (0.0, 4.6, 0.0)
CAM_S03A_FOV = 36.0
CAM_S03A_HXY = (430, 660)
DUMP_POS = (HX['dumpster'][0], 0.0, HX['dumpster'][2])
DUMP_SCALE = 1.55
WADDLE_A = (802.0, 0.0, 4.2)
WADDLE_B = (798.4, 0.0, 1.0)
WADDLE_YAW = -25.0
CAM_S03B = {'pos': (806.0, 5.2, 17.5), 'target': (798.2, 2.6, 1.0), 'fov': 37}
BUSH = HX['bush']
BUSH_YAW = 70.0                                    # body faces +X (profile to the lens: butt high to screen-left)
BUSH_SCALE = 1.0
BUSH_HIP = 0.72                                    # bush top as a fraction of his hip height: butt pokes out above
CROUCH_HEAD_YAW = -45.0
SQ_LEG, SQ_KNEE, SQ_BEND, SQ_PITCH, SQ_HEAD_PITCH = 72.0, 95.0, 20.0, 26.0, -40.0
CAM_S03C_AZ, CAM_S03C_D, CAM_S03C_Y = 5.0, 11.0, 2.6   # azimuth (deg, yaw-style) / distance / height
CAM_S03C_FOV = (54.0, 50.0)
CAM_S03C_AXY = (470, 740)
T_CRICK = CUE['fx_s03_crickets']
CAM_S03D_AZ, CAM_S03D_D, CAM_S03D_Y = 14.0, 8.2, 3.0
CAM_S03D_FOV = 58.0
CAM_S03D_AXY = (460, 640)
CRICK_BLINK = T_CRICK + 0.9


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


def head_px(cam, pose, style=RB):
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


def pan(cam, deg):
    """rotate the camera's view direction around world Y by deg (positive = pan to screen-right)."""
    p = np.array(cam['pos'], float)
    d = np.array(cam['target'], float) - p
    a = math.radians(-deg)
    c, s = math.cos(a), math.sin(a)
    d2 = np.array([c * d[0] + s * d[2], d[1], -s * d[0] + c * d[2]])
    out = dict(cam)
    out['target'] = tuple(float(v) for v in p + d2)
    return out


def orbit(center, yaw, dist, up=0.0, side=0.0):
    a = math.radians(yaw)
    f = (math.sin(a), 0.0, math.cos(a))
    r = (-math.cos(a), 0.0, math.sin(a))
    return (center[0] + f[0] * dist + r[0] * side, center[1] + up, center[2] + f[2] * dist + r[2] * side)


def ov_fx(name, xy, t, **kw):
    d = {'kind': 'fx', 'name': name, 'xy': tuple(int(v) for v in xy), 't': t}
    d.update(kw)
    return d


def with_fov(cam, mult):
    c = dict(cam)
    c['fov'] = cam['fov'] * mult
    return c


def breathe(q, g, ph=0.0, amp=0.012):
    q['lift'] = float(q.get('lift', 0.0) or 0.0) + amp * math.sin(g * 2.2 + ph)
    return q


def hammer_items(q, scale=HAM_SCALE):
    return H.claw_hammer(T.hammer_frame(RB, q), scale=scale)


def hud(g):
    """2 wanted stars: dark slots at the cut, star 1 pops ON the ding, star 2 right behind it, then blink."""
    td = g - T_DING
    if td < 0:
        return [H.wanted_stars(0, t=g)]
    if td < 0.12:
        return [H.wanted_stars(1, t=g, new_t=td)]
    return [H.wanted_stars(2, t=g, new_t=td - 0.12)]


# ================================================================== S01
def s01(t, g):
    if g < CUE['s01_b2']:
        return _s01_a(g)
    if g < KICK_CUT:
        return _s01_b(g)
    return _s01_c(g)


HOLD_RAISE = (0.0, 0.45, -0.3)                    # pad held up high toward the screen (world offset)


def raised_hold(q):
    q = T.controller_hold(q, style=GM)
    for sd in ('l', 'r'):
        q = T.reach(q, sd, add(T.hand_world(GM, q, sd), HOLD_RAISE), GM)
    return q


def gamer_pose(g):
    p = {'pos': GAMER_SEAT, 'yaw': GAMER_YAW, 'face': 'deadpan', 'bloodshot': 1.0,
         'look': (0.06 * math.sin(g * 23.0) if 0.9 < g < 1.25 else 0.0, -0.25),       # twitchy eyes
         'blink': 0.0, 'head_pitch': 4.0}
    q = T.sit(p, seat_y=GAMER_SEAT_Y)
    q = raised_hold(q)
    # hands frozen in the holding claw, drifting a touch apart (the pad slipped out)
    sp = 4.0 + 4.0 * smooth(g / 0.4)
    al, ar = q['arm_l'], q['arm_r']
    q['arm_l'] = (al[0] - 4.0, al[1] + sp)
    q['arm_r'] = (ar[0] - 4.0, ar[1] + sp)
    q['hand_l'] = q['hand_r'] = None
    return breathe(q, g, 0.3, 0.008)


def _s01_a(g):
    q = gamer_pose(g)
    hc = T.head_center(GM, q)
    u = smooth(g / WHIP_OUT)
    cam = framed(CAM_S01A_POS, hc, lerp(*CAM_S01A_FOV, u), CAM_S01A_HXY)
    ov = []
    tw = g - WHIP_OUT
    if tw >= 0:
        cam = pan(cam, WHIP_DEG * (tw / (5 * F)) ** 2)
        ov.append(ov_fx('speed', (540, 700), tw, dir='radial', strength=1.0))
    items = S.gamer_items(g, cam=cam) + T.avatar_items(GM, q)
    rest = raised_hold(T.sit({'pos': GAMER_SEAT, 'yaw': GAMER_YAW}, seat_y=GAMER_SEAT_Y))
    p0 = T.controller_frame(GM, rest)[:3, 3]
    M = pad_matrix(g, p0)
    items += H.game_controller(m=M, scale=PAD_SCALE, glow=1.0, t=g)
    lk = S.gamer_look(g)
    pc = M[:3, 3]
    a = project(cam, tuple(pc - M[:3, 0] * 0.575 * PAD_SCALE))
    b = project(cam, tuple(pc + M[:3, 0] * 0.575 * PAD_SCALE))
    c = project(cam, tuple(pc))
    tf = g + PAD_T0
    if tf < 0.45 and c[1] < 1900:                  # falling streaks around the pad (motion read)
        ov.insert(0, ov_fx('gravity', (c[0], c[1] + 120), tf, w=int(abs(b[0] - a[0]) * 1.7), h=460,
                           strength=0.6))
    fr = {'cam': cam, 'items': items, **lk, 'overlay': ov}
    pad_now = pc
    fr['_dbg'] = {'gamer': head_px(cam, q, GM), 'pad': (round(c[0]), round(c[1]), round(math.hypot(b[0] - a[0], b[1] - a[1])))}
    return fr


def pad_matrix(g, p0):
    """the dropped pad: ballistic from the hands, face tilted up toward the lens (d-pad + buttons read),
    slow tumble; rests flat on the floor."""
    from engine import rot_x, rot_y, rot_z
    tf = g + PAD_T0
    v = np.array(PAD_VEL)
    p = np.array(p0) + v * tf + np.array([0.0, -15.0 * tf * tf, 0.0])
    fl = HX['controller_drop'][1] + 0.12
    if p[1] <= fl:
        p[1] = fl
        return trans(*p) @ rot_y(200.0) @ scale_eye()
    return trans(*p) @ rot_y(180.0 + PAD_YAW) @ rot_x(PAD_TILT + PAD_SPIN[0] * tf) @ rot_z(PAD_ROLL + PAD_SPIN[1] * tf)


def scale_eye():
    return np.eye(4)


def strut_pose(g):
    """masked Milo strutting up to the door, hammer high (door_kick arms over a walk)."""
    u = clamp((g - CUE['s01_b2']) / (KICK_CUT - CUE['s01_b2'] - 0.05))
    pos = lerp(STRUT_A, STRUT_B, smooth(u) * 0.6 + u * 0.4)
    yaw = lerp(150.0, 180.0, smooth(u))
    p = {'pos': pos, 'yaw': yaw, 'face': 'smug', 'blink': 0.0}
    q = T.walk(p, g - CUE['s01_b2'], speed=1.8, amp=1.2)
    k0 = T.door_kick({}, 0.0)
    for key in ('arm_r', 'elbow_r', 'hand_r', 'hammer_dir', 'hammer_strike', 'arm_l', 'elbow_l'):
        q[key] = k0[key]
    return q


def _s01_b(g):
    tw = g - CUE['s01_b2']
    cam = dict(CAM_S01B)
    k = clamp(tw / (5 * F))
    cam = pan(cam, WHIP_IN_DEG * (1 - k) ** 2 - 4.0 * math.sin(math.pi * k) * (k < 1))
    q = strut_pose(g)
    items = S.store_items(g, cam=cam, door=0.0, alarm=0.0, hero_case=False, sale=False, beacon=False)
    items += _store_props(g, cam, alarm_on=0.0)
    items += T.avatar_items(RB, q) + hammer_items(q)
    ov = []
    if tw < 0.3:
        ov.append(ov_fx('speed', (540, 700), tw, dir='radial', strength=1.0 - tw / 0.3))
    fr = {'cam': cam, 'items': items, **S.store_look('outside', g), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, q), 'sign': pt_px(cam, (0.0, 9.3, 10.0), 200)}
    return fr


def kick_k(g):
    """door_kick k: stand -> chamber (k .3 at T_KICK-3F) -> SNAP (k .45 ON the cue) -> slow hold toward 1."""
    c0 = T_KICK - 0.38
    c1 = T_KICK - 3 * F
    if g < c0:
        return 0.0
    if g < c1:
        return 0.3 * smooth((g - c0) / (c1 - c0))
    if g < T_KICK:
        return 0.3 + 0.15 * ((g - c1) / (T_KICK - c1)) ** 2
    return 0.45 + 0.4 * smooth((g - T_KICK) / 1.4)


def kick_pose(g):
    k = kick_k(g)
    tk = g - T_KICK
    face = 'smug' if tk < 0 else 'grin_smug'
    p = {'pos': HX['store_kick_stand'], 'yaw': HX['kick_yaw'], 'face': face, 'blink': blink_at(g, 2.6, 0.5),
         'mask_tilt': -13.0 + (5.0 * math.exp(-tk * 6) * math.sin(tk * 30) if tk > 0 else 0.0)}
    q = T.door_kick(p, k)
    if tk > 0.5:                                    # cocky head tilt, then hold
        q['head_roll'] = 9.0 * smooth((tk - 0.5) / 0.15)
        q['head_pitch'] = float(q.get('head_pitch', 0.0) or 0.0) - 6.0 * smooth((tk - 0.5) / 0.15)
    return breathe(q, g, 1.0)


def _s01_c(g):
    q = kick_pose(g)
    rest = T.door_kick({'pos': HX['store_kick_stand'], 'yaw': HX['kick_yaw']}, 0.0)
    hc = T.head_center(RB, rest)
    tk = g - T_KICK
    cam = framed(CAM_S01C_POS, hc, CAM_S01C_FOV, CAM_S01C_HXY)
    m = punch(tk, 0.16) * punch(g - T_BRAIN, 0.14)
    cam = with_fov(cam, m)
    cam = shake(cam, tk, amp=0.12, dur=0.28)
    door = S.door_k(g, T_KICK)
    items = S.store_items(g, cam=cam, door=door, alarm=0.0, hero_case=False, sale=False, beacon=False)
    items += _store_props(g, cam, alarm_on=0.0)
    items += T.avatar_items(RB, q) + hammer_items(q)
    ov = []
    if 0 <= tk < 0.4:
        ov.append(ov_fx('pop', pt_px(cam, HX['kick_contact'])[:2], tk, size=150))
        ov.append(ov_fx('speed', (520, 600), tk, dir='radial', strength=0.8 * (1 - tk / 0.4)))
    fr = {'cam': cam, 'items': items, **S.store_look('inside', g), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, q), 'hammer': pt_px(cam, T.hammer_head(RB, q), 80)}
    return fr


# ================================================================== S02
def _hit_k():
    """swing k where the hammer face reaches the case glass top (bisection; constant)."""
    lo, hi = 0.5, 1.0
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        q = T.hammer_swing({'pos': ROB_CASE, 'yaw': ROB_YAW}, mid)
        y = H.hammer_head_point(T.hammer_frame(RB, q), HAM_SCALE)[1]
        if y > CASE_GLASS_TOP:
            lo = mid
        else:
            hi = mid
    q = T.hammer_swing({'pos': ROB_CASE, 'yaw': ROB_YAW}, lo)
    return lo, tuple(float(v) for v in H.hammer_head_point(T.hammer_frame(RB, q), HAM_SCALE))


K_HIT, HIT_PT = _hit_k()
CASE_POS = (0.0, 0.0, HIT_PT[2])


def _store_props(g, cam, alarm_on=0.0, t_boing=None, taken=None, t_take=0.0, sale=True):
    out = H.display_case(CASE_POS, 0.0, CASE_SCALE, t_boing=t_boing, hit=HIT_PT if t_boing is not None else None)
    if sale:                                       # cheated out of the case setups (it sat cut at the frame edge)
        out += H.sale_stand(SALE_POS, SALE_YAW, 1.0, taken=taken, t=t_take)
    out += H.alarm_light(ALARM_POS, g, scale=1.6, on=alarm_on, cam=cam['pos'] if cam else None)
    return out


def case_pose(g):
    """robber at the case: smug wind-up -> swing (hit ON the boing peak) -> hammer quivering on the glass ->
    rebound into the forehead ON the bonk peak."""
    base = {'pos': ROB_CASE, 'yaw': ROB_YAW, 'blink': blink_at(g, 2.8, 0.2)}
    tb = g - T_BOING
    if tb < 0:
        if g < T_BOING - SWING_DUR:
            w = smooth((g - WIND_T0) / 0.5)          # cock the hammer back (anticipation)
            k = K_HOLD + (K_COCK - K_HOLD) * w + 0.02 * math.sin(g * 4.0) * (1 - w)
            q = T.hammer_swing(dict(base, face='smug', look=(0.25, -0.1)), k)
            q['head_pitch'] = float(q.get('head_pitch', 0.0)) - 4.0 * w + 2.0 * math.sin(g * 3.0)
            q['head_roll'] = 6.0 * (1 - w)
            return breathe(q, g)
        u = (g - (T_BOING - SWING_DUR)) / SWING_DUR
        return T.hammer_swing(dict(base, face='confident'), K_COCK + (K_HIT - K_COCK) * u * u)
    tr = g - T_BONK
    if tr < -REBOUND_DUR:
        # BOING: hammer jolts back up off the glass, quivering; he stares at the intact glass
        jolt = 0.16 * math.exp(-tb * 7.0) * abs(math.sin(tb * 2 * math.pi * 3.5))
        trem = 0.03 * math.sin(g * 2 * math.pi * 9.0) if g > CUE['s02_b3'] + 0.3 else 0.0
        face = 'shocked' if tb < 0.5 else 'deadpan'
        q = T.hammer_swing(dict(base, face=face, look=(0.0, -0.6), blink=0.0), K_HIT - jolt - abs(trem))
        return q
    if tr >= HAM_DROP:
        return dazed_pose(g, 'shocked' if tr < HAM_DROP + 0.25 else 'deadpan')
    k = REB_K0 + (1 - REB_K0) * clamp((tr + REBOUND_DUR) / REBOUND_DUR)
    face = 'eyes_squeeze' if 0 <= tr < 0.28 else ('shocked' if tr >= 0.28 else 'shocked')
    bump = 0.0 if tr < 0 else (min(1.0, tr / (4 * F)))
    if tr >= 0 and bump < 1.0 and 0.4 <= bump <= 0.8:
        bump = 0.85 if bump > 0.6 else 0.3
    q = T.hammer_rebound(dict(base, face=face, bump=bump, mask_tilt=-13.0 + (8.0 if tr > 0 else 0.0),
                              look=(0.0, 0.5)), k)
    return q


def _s02_frame(g, cam, q, dbg_extra=None, ov=None, t_boing=None):
    items = S.store_items(g, cam=cam, door=0.93, alarm=0.0, hero_case=False, sale=False, beacon=False)
    items += _store_props(g, cam, 0.0, t_boing=t_boing, sale=False)
    items += T.avatar_items(RB, q) + (hammer_items(q) if 'hammer_dir' in q else dropped_hammer(g))
    fr = {'cam': cam, 'items': items, **S.store_look('inside', g), 'overlay': ov or []}
    fr['_dbg'] = {'milo': head_px(cam, q)}
    if dbg_extra:
        fr['_dbg'].update(dbg_extra)
    return fr


def s02(t, g):
    if g < GLASS_CUT:
        return _s02_a(g)
    if g < CUE['s02_b3']:
        return _s02_b(g)
    if g < T_ALARM:
        return _s02_c(g)
    if g < GRAB_CUT:
        return _s02_d(g)
    return _s02_e(g)


def _s02_a(g):
    q = case_pose(g)
    rest = T.hammer_swing({'pos': ROB_CASE, 'yaw': ROB_YAW}, 0.0)
    hc = T.head_center(RB, rest)
    tb = g - T_BOING
    cam = framed(CAM_S02A_POS, hc, CAM_S02A_FOV * (1.0 - 0.06 * smooth((g - CUT['S02'][0]) / 1.4)), CAM_S02A_HXY)
    cam = with_fov(cam, punch(tb, 0.15))
    cam = shake(cam, tb, amp=0.1, dur=0.3)
    ov = []
    if 0 <= tb < 0.4:
        ov.append(ov_fx('shock', pt_px(cam, HIT_PT)[:2], tb, size=260, flat=0.5))
        ov.append(ov_fx('pop', pt_px(cam, HIT_PT)[:2], tb, size=170))
    return _s02_frame(g, cam, q, {'hit': pt_px(cam, HIT_PT, 120)}, ov, t_boing=tb if tb >= 0 else None)


def _s02_b(g):
    q = case_pose(g)
    rest = T.hammer_swing({'pos': ROB_CASE, 'yaw': ROB_YAW}, K_HIT)
    hc = T.head_center(RB, rest)
    u = smooth((g - GLASS_CUT) / (CUE['s02_b3'] - GLASS_CUT))
    cam = framed(lerp(CAM_S02B_POS, add(CAM_S02B_POS, (0.1, 0.0, 0.25)), u), hc, CAM_S02B_FOV, CAM_S02B_HXY)
    return _s02_frame(g, cam, q, {'hit': pt_px(cam, HIT_PT, 120)}, t_boing=g - T_BOING)


def _s02_c(g):
    q = case_pose(g)
    hc = lerp(T.head_center(RB, case_pose(T_BONK - 0.3)), T.head_center(RB, case_pose(T_BONK + 0.3)), 0.5)
    tr = g - T_BONK
    u = smooth((g - CUE['s02_b3']) / (T_BONK - CUE['s02_b3']))
    pos = orbit(hc, ROB_YAW + CAM_S02C_YAWOFF, CAM_S02C_D - 0.6 * u, CAM_S02C_UP)
    cam = framed(pos, hc, CAM_S02C_FOV, CAM_S02C_HXY)
    cam = with_fov(cam, punch(tr, 0.2))
    cam = shake(cam, tr, amp=0.2, dur=0.4, roll=3.0)
    ov = []
    items_extra = []
    if tr >= 0:
        hcq = T.head_center(RB, q)
        items_extra = H.bonk_fx(hcq, tr, size=0.75, n=5, cam=cam['pos'],
                                hit=add(T.head_top(RB, case_pose(T_BONK)), (0.0, 0.25, 0.0)))
        if tr < 0.18:
            ov.append(ov_fx('flash', (540, 600), tr, color='white', alpha=0.5))
    fr = _s02_frame(g, cam, q, ov=ov, t_boing=None)
    fr['items'] += items_extra
    if 'hammer_dir' in q:
        fr['_dbg']['hammer'] = pt_px(cam, T.hammer_head(RB, q), 80)
    return fr


def dazed_pose(g, face='shocked'):
    """after the bonk: hammer gone, arms dropped, knees buckled, head wobbling, mask knocked straighter."""
    td = g - T_BONK - HAM_DROP
    p = {'pos': ROB_CASE, 'yaw': ROB_YAW, 'face': face, 'bump': 1.0, 'mask_tilt': -5.0, 'blink': 0.0,
         'look': (0.35 * math.sin(g * 7.0), 0.15), 'head_roll': 8.0 * math.sin(g * 5.0), 'head_pitch': -6.0,
         'arm_l': (8.0, 18.0), 'arm_r': (8.0, 18.0), 'elbow_l': 20.0, 'elbow_r': 20.0,
         'knee_l': 26.0, 'knee_r': 26.0, 'leg_l': (14.0, 6.0), 'leg_r': (-8.0, 6.0), 'bend': -4.0 * snap(td, 3 * F)}
    return breathe(p, g)


def dropped_hammer(g):
    """the hammer falling off the face after the bonk (ballistic, out of frame in ~0.3 s)."""
    td = g - T_BONK - HAM_DROP
    if td < 0 or td > 0.6:
        return []
    q = case_pose(T_BONK + HAM_DROP - 0.01)
    M = T.hammer_frame(RB, q)
    p0 = M[:3, 3]
    p = p0 + np.array([0.6 * td, 1.2 * td - 15.0 * td * td, -0.8 * td])
    from engine import rot_x
    M2 = trans(*p) @ np.array(M) @ rot_x(-500 * td)
    M2[:3, 3] = p
    return H.claw_hammer(m=M2, scale=HAM_SCALE)


def _s02_d(g):
    """beacon insert: low angle up at the ceiling beacon, it spins up red ON the alarm; showroom below."""
    ta = g - T_ALARM
    cam = framed(CAM_S02D_POS, CAM_S02D_AIM, CAM_S02D_FOV, CAM_S02D_AXY)
    cam = with_fov(cam, punch(ta, 0.14))
    cam = shake(cam, ta, amp=0.06, dur=0.25)
    items = S.store_items(g, cam=cam, door=0.93, alarm=0.0, hero_case=False, sale=False, beacon=False)
    items += _store_props(g, cam, alarm_on=1.0)
    lk = H.alarm_look(S.store_look('inside', g), ta, 1.0)
    ov = []
    if 0 <= ta < 0.2:
        ov.append(ov_fx('flash', (540, 600), ta, color=(255, 60, 60), alpha=0.5))
    fr = {'cam': cam, 'items': items, **lk, 'overlay': ov}
    fr['_dbg'] = {'beacon': pt_px(cam, add(ALARM_POS, (0, -0.4, 0)), 200)}
    return fr


def grab_pose(g):
    tg = g - T_GRAB
    ts = g - T_SPRINT
    base = {'bump': 1.0, 'mask_tilt': -5.0}
    if ts < 0:
        p = dict(base, pos=GRAB_SPOT, yaw=GRAB_YAW, face='shocked' if tg < 0 else 'smug',
                 blink=0.0 if tg < 0.2 else blink_at(g, 2.0, 0.3), look=(0.6, -0.4) if tg < 0 else (0.0, 0.0))
        q = T.walk(p, 0.0, amp=0.0)
        q['bend'] = 8.0
        wt = watch_slot_world()
        if tg < 0:                                  # reach for the watch
            k = smooth((g - GRAB_CUT) / (T_GRAB - GRAB_CUT))
            hw0 = np.array(T.hand_world(RB, q, 'r'))
            q = T.reach(q, 'r', tuple(hw0 + (np.array(wt) - hw0) * k), RB)
        else:                                       # snatched: fist up, looking at it, then BOLT
            q = T.grab_run(q, 0.0)
            q['leg_l'] = q['leg_r'] = (0.0, 2.0)
            q['knee_l'] = q['knee_r'] = 10.0
            q['lift'] = 0.0
            q['arm_r'] = (128.0 * snap(tg, 3 * F, 0.08, 0.2), 10.0)
            q['elbow_r'] = 40.0
            q['head_pitch'] = -8.0
        return breathe(q, g)
    u = clamp(ts / (CUT['S02'][1] - T_SPRINT))
    pos = lerp(GRAB_SPOT, RUN_END, u)
    yaw = math.degrees(math.atan2(RUN_END[0] - GRAB_SPOT[0], RUN_END[2] - GRAB_SPOT[2]))
    p = dict(base, pos=pos, yaw=yaw, face='grin_smug', blink=0.0)
    q = T.grab_run(p, ts, speed=2.8)
    return q


def watch_slot_world():
    """world point of the front-middle watch (index 2) on the sale board."""
    import set_heist  # noqa
    from engine import rot_y, rot_x
    M = trans(*SALE_POS) @ rot_y(SALE_YAW) @ trans(0, 2.25, 0.05) @ rot_x(35) @ trans(0.55, 0.07, -0.27)
    return tuple(float(v) for v in M[:3, 3])


def sign_world():
    from engine import rot_y
    M = trans(*SALE_POS) @ rot_y(SALE_YAW) @ trans(0.75, 3.95, -0.36)
    return tuple(float(v) for v in M[:3, 3])


def _s02_e(g):
    q = grab_pose(g)
    tg = g - T_GRAB
    ts = g - T_SPRINT
    cam = framed(CAM_S02E_POS, lerp(T.head_center(RB, grab_pose(T_GRAB - 0.1)), sign_world(), 0.5), CAM_S02E_FOV,
                 CAM_S02E_AXY)
    cam = with_fov(cam, punch(tg, 0.1) * (1 + 0.08 * smooth(ts / 0.5) if ts > 0 else 1.0))
    taken = 2 if tg >= 0 else None
    items = S.store_items(g, cam=cam, door=0.93, alarm=0.0, hero_case=False, sale=False, beacon=False)
    items += H.display_case(CASE_POS, 0.0, CASE_SCALE)
    items += H.sale_stand(SALE_POS, SALE_YAW, 1.0, taken=taken, t=max(0.0, tg))
    items += H.alarm_light(ALARM_POS, g, scale=1.6, on=1.0, cam=cam['pos'])
    items += T.avatar_items(RB, q)
    if tg >= 0:
        items += H.plastic_watch(m=T.hand_upright(RB, q, 'r') @ trans(0, 0.15, 0), scale=WATCH_SCALE, color=2)
    lk = H.alarm_look(S.store_look('inside', g), g - T_ALARM, 1.0)
    ov = []
    if 0 <= tg < 0.35:
        ov.append(ov_fx('sparkle', pt_px(cam, T.hand_world(RB, q, 'r'))[:2], tg, size=70, n=3))
    if ts >= 0:
        ov.append(ov_fx('speed', (520, 600), ts, dir='radial', strength=0.7))
    fr = {'cam': cam, 'items': items, **lk, 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, q), 'sign': pt_px(cam, sign_world(), 160),
                  'watch': pt_px(cam, T.hand_world(RB, q, 'r'), 60)}
    return fr


# ================================================================== S03
def s03(t, g):
    if g < CUE['s03_b2']:
        return _s03_a(g)
    if g < CUE['s03_b3']:
        return _s03_b(g)
    if g < T_CRICK:
        return _s03_c(g)
    return _s03_d(g)


def _s03_a(g):
    a, b = CUT['S03'][0], CUE['s03_b2']
    s = lerp(RUN_S[0], RUN_S[1], (g - a) / (b - a))
    feet = S.run_pt(s)
    td = g - T_DING
    face = 'smug' if g < CUE['fx_s03_siren'] else 'grin_smug'
    p = {'pos': feet, 'yaw': HX['run_yaw'] - 25.0, 'face': face, 'bump': 1.0, 'mask_tilt': -10.0,
         'blink': blink_at(g, 2.5, 0.7), 'look': (0.5, 0.0) if td > 0.1 else (0.0, 0.0)}
    q = T.grab_run(p, g - a, speed=2.4)
    q['arm_r'] = (100.0, 8.0)                      # watch held up at head height, clear of the HUD
    q['elbow_r'] = 50.0
    q['head_yaw'] = -20.0
    cam = framed(add(feet, CAM_S03A_OFF), add(feet, CAM_S03A_AIMOFF), CAM_S03A_FOV, CAM_S03A_HXY)
    cam = with_fov(cam, punch(td, 0.1))
    items = S.street_items(g, cam=cam) + T.avatar_items(RB, q)
    items += H.plastic_watch(m=T.hand_upright(RB, q, 'r') @ trans(0, 0.15, 0), scale=WATCH_SCALE_RUN, color=2)
    fr = {'cam': cam, 'items': items, **S.street_look(g, center=feet), 'overlay': hud(g)}
    fr['_dbg'] = {'milo': head_px(cam, q)}
    return fr


def _s03_b(g):
    tb = g - CUE['s03_b2']
    dur = CUE['s03_b3'] - CUE['s03_b2']
    pos = lerp(WADDLE_A, WADDLE_B, tb / dur)
    p = {'pos': pos, 'yaw': WADDLE_YAW, 'face': 'shocked', 'bump': 1.0, 'mask_tilt': -10.0,
         'look': (0.6, 0.2), 'blink': 0.0}
    q = T.waddle(p, tb, speed=3.0)
    q['head_pitch'] = -8.0
    cam = dict(CAM_S03B)
    cam['pos'] = add(cam['pos'], (-0.8 * smooth(tb / dur), 0, 0))
    items = S.lot_items(g, cam=cam, dumpster=False, bush=False)
    items += H.fast_food_dumpster(DUMP_POS, 0.0, DUMP_SCALE)
    items += H.tiny_bush(BUSH, BUSH_SCALE, g)
    items += T.avatar_items(RB, q)
    fr = {'cam': cam, 'items': items, **S.lot_look('night', g, center=pos), 'overlay': hud(g)}
    fr['_dbg'] = {'milo': head_px(cam, q), 'dumpster': pt_px(cam, add(DUMP_POS, (0, 2.0, 0)), 200)}
    return fr


def squat_pose(k=1.0, t=0.0):
    """squatting INSIDE the tiny bush: deep squat, torso upright-ish and hunched, butt pushed back above the
    leaves, fists hugging the knees, head swung to the lens (deadpan)."""
    k = float(k)
    p = {'pos': BUSH, 'yaw': BUSH_YAW, 'face': 'deadpan', 'bump': 1.0, 'mask_tilt': -10.0, 'blink': 0.0,
         'look': (-0.25, 0.0), 'ground': True,
         'leg_l': (SQ_LEG * k, 10 * k), 'leg_r': (SQ_LEG * k, 10 * k), 'knee_l': SQ_KNEE * k, 'knee_r': SQ_KNEE * k,
         'bend': SQ_BEND * k + 1.0 * math.sin(2 * math.pi * 0.6 * t), 'pitch': SQ_PITCH * k,
         'head_pitch': SQ_HEAD_PITCH * k, 'head_yaw': CROUCH_HEAD_YAW * k,
         'arm_l': (20 * k, 10), 'arm_r': (20 * k, 10), 'elbow_l': 30 * k, 'elbow_r': 30 * k,
         'hand_l': 'fist', 'hand_r': 'fist'}
    if k > 0.3:
        for sd in ('l', 'r'):
            kp = np.array(T.knee_point(RB, p, sd))
            hw = np.array(T.hand_world(RB, p, sd))
            u = clamp((k - 0.3) / 0.7)
            p = T.reach(p, sd, tuple(hw + (kp + np.array([0.0, 0.1, 0.0]) - hw) * u), RB)
    return p


def crouch_pose(g, still=False):
    tc = g - CUE['s03_b3']
    k = clamp(snap(tc, 5 * F, 0.1, 0.25), 0.0, 1.08)
    return squat_pose(k, 0.0 if still else tc)


def _bush_spot():
    """bush centre between his knees and feet, sized to reach just under the hips (rest pose; constant)."""
    q = squat_pose(1.0)
    kl, kr = T.knee_point(RB, q, 'l'), T.knee_point(RB, q, 'r')
    hy = T.hip_point(RB, q, 'l')[1]
    c = ((kl[0] + kr[0]) / 4 + BUSH[0] / 2, BUSH[1], (kl[2] + kr[2]) / 4 + BUSH[2] / 2)
    return c, max(0.6, (hy - BUSH[1]) * BUSH_HIP / BUSH_SCALE)


def _bush_frame(g, cam, q, rustle=0.0):
    items = S.lot_items(g, cam=cam, dumpster=False, bush=False)
    items += H.fast_food_dumpster(DUMP_POS, 0.0, DUMP_SCALE)
    bc, bh = BUSH_SPOT
    items += H.tiny_bush(bc, BUSH_SCALE, g, rustle=rustle, seed=2, h=bh)
    items += T.avatar_items(RB, q)
    fr = {'cam': cam, 'items': items, **S.lot_look('night', g, center=BUSH), 'overlay': hud(g)}
    hl, hr = T.hip_point(RB, q, 'l'), T.hip_point(RB, q, 'r')
    fr['_dbg'] = {'milo': head_px(cam, q), 'butt': pt_px(cam, ((hl[0] + hr[0]) / 2, (hl[1] + hr[1]) / 2,
                                                              (hl[2] + hr[2]) / 2), 150),
                  'bush': pt_px(cam, add(bc, (0, 0.5 * bh, 0)), 150)}
    return fr


def _s03_c(g):
    tc = g - CUE['s03_b3']
    q = crouch_pose(g)
    rest = crouch_pose(CUE['s03_b3'] + 2.0, still=True)
    hc = T.head_center(RB, rest)
    aim = lerp(hc, BUSH, 0.45)
    u = smooth(tc / (T_CRICK - CUE['s03_b3']))
    pos = orbit(aim, CAM_S03C_AZ, CAM_S03C_D)
    cam = framed((pos[0], CAM_S03C_Y, pos[2]), aim, lerp(*CAM_S03C_FOV, u), CAM_S03C_AXY)
    rustle = clamp(1.0 - tc / 0.6) if tc >= 0 else 0.0
    return _bush_frame(g, cam, q, rustle)


def _s03_d(g):
    q = crouch_pose(g, still=True)
    q['blink'] = blink_at(g - CRICK_BLINK, 100.0, 0.0) if g >= CRICK_BLINK else 0.0
    rest = crouch_pose(CUE['s03_b3'] + 2.0, still=True)
    hc = T.head_center(RB, rest)
    aim = lerp(hc, BUSH, 0.3)
    pos = orbit(aim, CAM_S03D_AZ, CAM_S03D_D)
    cam = framed((pos[0], CAM_S03D_Y, pos[2]), aim, CAM_S03D_FOV, CAM_S03D_AXY)
    return _bush_frame(g, cam, q, 0.0)


BUSH_SPOT = _bush_spot()

SHOTS = {'S01': s01, 'S02': s02, 'S03': s03}
