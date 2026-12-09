"""shots_c.py - ACT C, S07-S09: the passenger, 4 AM, the trap.
Owner: ANIMATOR C.  Pure functions of (t, g); every sync point comes from timing.CUE / CUT.
Every camera / placement is a module-level constant so the director can nudge a frame.  fr['_dbg'] = probe data.

Setups
    S07 A  cut            hallway 3/4 track: the neon leg marches, Milo dragged face-down behind like luggage (deadpan)
    S07 B  s07_b2         tower exterior: slow drift, then the push-in to the lit window ON fx_s07_whoosh
    S07 C  s07_b3         apartment: the leg points its toe at an empty spot, the brass desk POPS in ON fx_s07_brass,
                          kneecap brows go smug
    S08 A  cut            lunge cam, clock 4:00 top-right: aggressive lunges, each rep bottoms on a thump of
                          fx_s08_lunges, Milo's upper half flops; punch on w_four8
    S08 B  s08_b2         rug close: Milo face-down crying, blue tear cubes from fx_s08_sob
    S09 A  cut            bathroom NIGHT: tight phone-lit scheming face, bass-pulse throb (fx_s09_pulse)
    S09 B  s09_b2         tile-level: his hand pushes the glowing phone toward the toilet (fx_s09_slide); the leg's
                          kneecap brows swivel 'curious' toward the glow
    S09 C  s09_b3         the trap: phone glides to the toilet base, chime flare ON fx_s09_chime, the leg leans in
                          -> FINAL FREEZE at CUE['freeze']
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project, trans, rot_x, rot_y, rot_z, mat_trs, scale_m
import toon as T
import props_leg as PL
import set_launch as SL
import set_tower as TW
import set_bath as B

F = 1.0 / FPS
MB = 'milo_boxers'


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


def knee_px(c, pose, style=MB):
    """Kneecap brow centre on screen + ~size of the brow pair (0.5 units)."""
    return pt_px(c, T.knee_point(style, pose, 'r'), 0.5)


def fx(name, t, **kw):
    d = {'kind': 'fx', 'name': name, 't': float(t)}
    d.update(kw)
    return d


def _awake(g, brows='angry', vibe=0.12, **kw):
    d = {'leg_r_state': 'awake', 'leg_r_k': 1.0, 'knee_r_brows': brows, 'leg_vibe': vibe, 'leg_t': g}
    d.update(kw)
    return d


# ---- hero contrast (director pass, same recipe as shots_a S03 D/E): tame the rig halo, low bloom, vignette,
#      ambient x0.72, darker set behind the white leg -> leg edges + kneecap brows read crisp.
HALO_K = 0.22
HERO_BLOOM, HERO_VIG, HERO_AMB = 0.08, 0.55, 0.72
SET_TINT = 0.74


def hero_items(items, halo=HALO_K):
    out = []
    for it in items:
        if it.get('tex_key') == ('avatar_glow',) and it.get('color') == T.LG_GLOW_COL:
            it = dict(it, alpha=float(it.get('alpha', 1.0)) * halo)
        out.append(it)
    return out


def tint(items, k):
    out = []
    for it in items:
        c = it.get('color')
        if it.get('blend') != 'add' and not it.get('unlit') and isinstance(c, (tuple, list)) and len(c) == 3:
            it = dict(it, color=tuple(int(v * k) for v in c))
        out.append(it)
    return out


def neon(items, emit):
    """Make the awake leg self-lit (exempt from a tinted night key)."""
    out = []
    for it in items:
        c = it.get('color')
        if it.get('emit') == 0.3 and isinstance(c, tuple) and c[0] >= 225 and c[2] >= 250:
            it = dict(it, emit=emit, color=(250, 254, 255))
        out.append(it)
    return out


def hero_look(lk, bloom=HERO_BLOOM, vig=HERO_VIG, amb=HERO_AMB):
    lk = dict(lk)
    lk['post'] = dict(lk['post'], bloom=bloom, vignette=vig)
    lk['light'] = dict(lk['light'], ambient=lk['light']['ambient'] * amb)
    return lk


# ================================================================== S07  the passenger
TWL = TW.TOWER
APZ = TW.APZ
HALL_X0 = -31.0                        # hip x at the cut (walking +x down the hallway)
HALL_Z = APZ - 1.0
HALL_SPEED = 1.15
HALL_STRIDE = 1.5
HALL_CAM_OFF = (5.0, 4.8, -2.2)         # high front 3/4: he is dragged on his back, face up -> upright deadpan
HALL_FOV = 47.0
HALL_HXY = (610, 400)
HALL_FACE_SIDE = 1.0
HALL_KTURN = 0.0                       # kneecap face swivel toward the lens
HALL_ROLL = 180.0                        # extra drag_roll (180 = dragged on his back, face up)
HALL_HEAD = (0.0, 35.0)                       # (head_yaw, head_pitch) override on the dragged body

TOWER_PRE = 0.12                       # push fraction reached by the whoosh (slow drift before)

APT_LEG = (2.0, 0.0, APZ - 5.6)        # the smug leg, beside the desk spot
APT_LEG_YAW = 62.0                     # 3/4 toward the desk (+x) and the camera
APT_CAM_POS = (-3.6, 4.0, APZ + 3.6)
APT_KXY = (420, 820)                   # where the smug kneecap sits on screen
APT_FOV = 54.0


def _hall_pose(g):
    tw = g - CUT['S07'][0]
    q = _awake(g, 'angry', vibe=0.08, face='deadpan', face_side=HALL_FACE_SIDE,
               blink=blink_at(tw, 3.4, 2.6))
    x = HALL_X0 + T.leg_walk_dist(tw, HALL_SPEED, HALL_STRIDE)
    q.update(pos=(x, 0.0, HALL_Z), yaw=90.0)
    p = T.leg_walk(q, tw, speed=HALL_SPEED, stride=HALL_STRIDE, crouch=0.45, style=MB)
    if HALL_HEAD is not None:
        p['head_yaw'], p['head_pitch'] = HALL_HEAD
    p['knee_r_turn'] = HALL_KTURN
    p['drag_roll'] = float(p.get('drag_roll') or 0.0) + HALL_ROLL
    return p, x


def _s07_a(g):
    """b1: 'Now you're legally a passenger.' - deadpan luggage drag down the hallway."""
    p, x = _hall_pose(g)
    # camera rides at a constant offset from the hip (smooth), aimed at the head
    hip = np.array([x, 0.0, HALL_Z])
    h = np.array(T.head_center(MB, p))
    # nominal head point: the head's average offset from the hip (rides smoothly with the hip, no gait bob)
    off = np.mean([np.array(T.head_center(MB, _hall_pose(CUT['S07'][0] + k * 0.11)[0]))
                   - np.array([_hall_pose(CUT['S07'][0] + k * 0.11)[1], 0.0, HALL_Z]) for k in range(8)], axis=0)
    base = np.array([x, 0.0, HALL_Z]) + off
    c = aim(add(base, HALL_CAM_OFF), tuple(base), HALL_FOV, HALL_HXY)
    items = tint(TW.apartment_items(g), SET_TINT) + hero_items(T.avatar_items(MB, p))
    fr = {'cam': c, 'items': items, **hero_look(TW.apartment_look(center=tuple(hip), radius=9))}
    fr['_dbg'] = {'milo': face_px(c, MB, p), 'knee': knee_px(c, p)}
    return fr


def _s07_b(g):
    """b2: 'It moves you to a high-rise' - tower exterior, push in on the whoosh."""
    tb = g - CUE['s07_b2']
    tw = g - CUE['fx_s07_whoosh']
    if tw < 0:
        k = TOWER_PRE * smooth(tb / (CUE['fx_s07_whoosh'] - CUE['s07_b2']))
    else:
        k = TOWER_PRE + (1 - TOWER_PRE) * ease_out(tw / 0.55)
    c = TW.tower_push(k)
    ov = []
    if 0 <= tw < 0.6:
        ov.append(fx('speed', tw, dir='radial', xy=pt_px(c, TWL['lit_window']), strength=0.7 * (1 - tw / 0.6)))
    fr = {'cam': c, 'items': TW.tower_items(g), **TW.tower_look(), 'overlay': ov}
    fr['_dbg'] = {'window': pt_px(c, TWL['lit_window'], 1.6)}
    return fr


def _apt_leg(g):
    tb = g - CUE['s07_b3']
    tp = g - CUE['fx_s07_brass']
    pt = snap(tb, 4 * F, 0.15) * (1 - smooth((tp - 0.25) / 0.2))
    brows = 'neutral' if tp < 0 else 'smug'
    q = _awake(g, brows, vibe=0.1, pos=APT_LEG, yaw=APT_LEG_YAW, face='deadpan', face_side=1.0,
               blink=blink_at(tb, 3.0, 1.0))
    if tp > 0:
        q['knee_brow_pop'] = clamp(tp / 0.2)
    return T.leg_podium(q, clamp(pt))


_APT_AIM = None


def _s07_c(g):
    """b3: 'buys a standing desk,' - the desk POPS in ON fx_s07_brass; the leg goes smug."""
    tp = g - CUE['fx_s07_brass']
    p = _apt_leg(g)
    global _APT_AIM
    if _APT_AIM is None:
        _APT_AIM = tuple(float(v) for v in T.knee_point(MB, _apt_leg(CUE['s07_b3'] - 0.01), 'r'))
    desk = clamp(tp / 0.35) if tp > 0 else 0.0
    c = aim(APT_CAM_POS, _APT_AIM, APT_FOV, APT_KXY)
    c = zoom(c, punch(tp, 4 * F, 0.14) + punch(g - CUE['w_desk'], 4 * F, 0.06))
    c = shake_px(c, tp, 14, 0.3)
    ov = []
    if tp > 0:
        ov.append(fx('pop', tp, xy=pt_px(c, (TWL['desk'][0], 2.6, TWL['desk'][2])), size=180))
    items = tint(TW.apartment_items(g, desk=desk), SET_TINT) + hero_items(T.avatar_items(MB, p))
    fr = {'cam': c, 'items': items, **hero_look(TW.apartment_look(center=APT_LEG, radius=12)), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MB, p), 'knee': knee_px(c, p),
                  'desk': pt_px(c, (TWL['desk'][0], TWL['desk_top'], TWL['desk'][2]), 3.3)}
    return fr


def s07(t, g):
    if g < CUE['s07_b2']:
        return _s07_a(g)
    if g < CUE['s07_b3']:
        return _s07_b(g)
    return _s07_c(g)


# ================================================================== S08  4 AM lunges, tear cubes
LUNGE_POS = TWL['lunge']
LUNGE_YAW = 20.0
LUNGE_THUMPS = (0.06, 0.56, 1.10, 1.74)   # bottoms of the reps, s after fx_s08_lunges (thumps in lunges.mp3)
LUNGE_CAM_POS = (2.3, 0.35, APZ - 0.7)  # floor-level, close: knee big, the 4:00 clock looms at the top edge
LUNGE_AIM = (2.9, 1.4, APZ - 3.9)       # the lunging knee (mid rep)
LUNGE_HXY = (470, 600)
LUNGE_FOV = 64

CRY_POS = (TWL['cry'][0], 0.0, TWL['cry'][2])
CRY_CAM_OFF = (0.9, 0.8, 5.4)           # from the head
CRY_FOV = 40.0
CRY_HXY = (520, 640)


def _lunge_phase(g):
    """Rep phase (in reps) so that the bottom (u = 0.22) lands on each thump."""
    tl = g - CUE['fx_s08_lunges']
    th = LUNGE_THUMPS
    if tl <= th[0]:
        n = (tl - th[0]) / (th[1] - th[0])
    elif tl >= th[-1]:
        n = len(th) - 1 + (tl - th[-1]) / (th[-1] - th[-2])
    else:
        i = max(j for j in range(len(th)) if th[j] <= tl)
        n = i + (tl - th[i]) / (th[i + 1] - th[i])
    return n + 0.22


def _s08_a(g):
    """b1: lunges at 4 A.M. - each rep bottoms on a thump, Milo flops."""
    n = _lunge_phase(g)
    q = _awake(g, 'angry', vibe=0.25, pos=LUNGE_POS, yaw=LUNGE_YAW, face='defeated', face_side=1.0)
    p = T.leg_lunge(q, n / 1.5, rate=1.5, depth=1.0, style=MB)
    # punch ON w_four8 zooms about the knee (re-aimed), so nothing drifts off frame
    c = aim(LUNGE_CAM_POS, LUNGE_AIM, LUNGE_FOV * (1 - punch(g - CUE['w_four8'], 4 * F, 0.10)), LUNGE_HXY)
    tl = g - CUE['fx_s08_lunges']
    for th in LUNGE_THUMPS:
        c = shake_px(c, tl - th, 9, 0.2, seed=th)
    items = tint(TW.apartment_items(g), SET_TINT) + hero_items(T.avatar_items(MB, p))
    fr = {'cam': c, 'items': items, **hero_look(TW.apartment_look(center=LUNGE_POS, radius=10))}
    fr['_dbg'] = {'milo': face_px(c, MB, p), 'knee': knee_px(c, p),
                  'clock': pt_px(c, TWL['clock'], 2 * TWL['clock_r'])}
    return fr


def _cry_pose(g):
    ts = g - CUE['s08_b2']
    q = T.face_down_cry({'pos': CRY_POS, 'yaw': 90.0}, ts, face_side=-1.0)
    return q


def _s08_b(g):
    """b2: 'while you cry into the carpet' - face down on the rug, tear cubes ON fx_s08_sob."""
    p = _cry_pose(g)
    h = T.head_center(MB, p)
    c = aim(add(TWL['cry_head'], CRY_CAM_OFF), h, CRY_FOV, CRY_HXY)
    c = zoom(c, 0.06 * smooth((g - CUE['s08_b2']) / 1.3))
    ts = g - CUE['fx_s08_sob']
    items = TW.apartment_items(g) + T.avatar_items(MB, p)
    if ts > 0:
        items += PL.tears_from_eyes(MB, p, ts, floor=0.05, rate=9.0, size=0.12)
    fr = {'cam': c, 'items': items, **TW.apartment_look(center=TWL['cry_head'], radius=6)}
    fr['_dbg'] = {'milo': face_px(c, MB, p)}
    return fr


def s08(t, g):
    if g < CUE['s08_b2']:
        return _s08_a(g)
    return _s08_b(g)


# ================================================================== S09  the trap
# Milo SITS on the night tiles left of the toilet, facing the camera; his neon right leg (screen-right) strains
# sideways toward the bait like a dog on a leash.  (Prone slide_phone was tried: with the body pointing at the
# toilet his face can't read in the same frame as the open toilet; seated keeps the face upright and high.)
BTH = B.BATH
SIT09 = (-1.7, 0.0, 1.6)                # floor point under his hips
SIT09_YAW = 0.0                          # facing the front-left camera
PHONE_START = (0.3, 0.0, 0.9)             # under his right hand when the push starts
PHONE_END = (0.8, 0.0, -2.3)             # the left foot of the toilet pedestal
GLOW = (150, 215, 255)
PHONE_SCALE = 2.2
LEG09_EMIT = 0.85                        # neon leg self-lit: pops white against the blue night
POOL09 = 4.6                             # glow pool size on the tiles
LEG09_REST = (110.0, 12.0, 95.0)         # leg_r fwd, side, knee: knee up beside him
LEG09_ARM = (-28.0, 22.0)
LEG09_LEAN = (150.0, 60.0, 20.0)         # straight neon leg stretched out toward the bait
LIGHT09 = (-0.45, 0.3, -0.85)           # phone-glow key (travels from low-front up into his face)

FACE09_OFF = (-0.7, -0.35, 3.6)        # tight face cam from the head (b1)
FACE09_FOV = 40.0
FACE09_HXY = (520, 560)

LOW09_POS = (0.6, 0.6, 6.2)
LOW09_HXY = (250, 250)
LOW09_FOV = 80.0

FIN09_POS = (-2.0, 3.6, 4.6)             # b3 / FREEZE: front-left, raised: face left-high, open toilet + glowing phone right
FIN09_FOV = 72.0
FIN09_HXY = (300, 420)
B3_STRAIN = 0.5


NIGHT_BLOOM = 0.45
NIGHT_BLOOM_BC = 0.12                    # b2/b3: low bloom so the neon leg + brows keep their edges


def _night_look(center, key=0.9, bloom=None):
    """bath_look('night') + a cool phone-glow key light so the night face reads (no point lights exist)."""
    lk = B.bath_look('night', center=center, radius=10)
    li = dict(lk['light'])
    li.update(dir=LIGHT09, key=key, color=(190, 228, 255), ambient=0.46, ambient_color=(100, 122, 210))
    lk['light'] = li
    lk['post'] = dict(lk['post'], bloom=NIGHT_BLOOM if bloom is None else bloom)
    lk['shadows'] = dict(lk['shadows'], strength=0.16)
    return lk


def _sit09(g, lean=0.0, brows='angry', turn=0.0, pop=1.0, head_yaw=0.0, face='scheming'):
    """Sitting on the tiles, left leg loosely bent, the neon right leg out to the side (lean 0 tucked .. 1 stretched
    toward the phone, toes hovering - it can't quite reach)."""
    q = _awake(g, brows, vibe=0.07, pos=SIT09, yaw=SIT09_YAW, face=face)
    q = T.sit(q, seat_y=0.45)
    q.update(leg_l=(96, 16), knee_l=40, leg_r=LEG09_REST[:2], knee_r=LEG09_REST[2], bend=-6,
             arm_l=(-28, 22), elbow_l=8, arm_r=LEG09_ARM, elbow_r=12, head_yaw=head_yaw,
             knee_r_turn=turn, knee_brow_pop=pop, blink=blink_at(g, 3.3, 0.4))
    if lean > 0:
        lr = lerp(LEG09_REST, LEG09_LEAN, lean)
        q.update(leg_r=(lr[0], lr[1]), knee_r=lr[2], ankle_r=30 * clamp(lean))
    return q


def phone_pos(k):
    return lerp(PHONE_START, PHONE_END, clamp(k))


def _phone_floor(g, p, flare=0.0):
    items = PL.phone_on_floor(p, yaw=-40.0, scroll=g, night=1, glow=1.0 + flare, scale=PHONE_SCALE)
    items.append({'kind': 'quad', 'size': (POOL09, POOL09), 'img': SL.P._radial('glow', GLOW),
                  'tex_key': ('sl_glow', GLOW), 'm': trans(p[0], 0.03, p[2]) @ rot_x(-90), 'blend': 'add',
                  'unlit': True, 'alpha': 0.85 + 0.15 * flare, 'cast': False, 'emit': 1.0})
    items.append(SL.sprite(add(p, (0, 0.3, 0)), 2.2 + 2.6 * flare, GLOW, 0.6 + 0.4 * flare))
    return items


def _slide_k(g):
    """0 until fx_s09_slide, then glides to 1 exactly at the chime (decelerating)."""
    a, b = CUE['fx_s09_slide'], CUE['fx_s09_chime']
    u = clamp((g - a) / (b - a))
    return 1 - (1 - u) ** 2.2


def _hand_push(q, k, g):
    """Right hand down on the phone (k <= ~0.3 of the glide), then stays reaching after it."""
    ph = phone_pos(min(k, 0.22))
    return T.reach(dict(q, bend=24), 'r', add(ph, (-0.18, 0.22, 0.12)), MB)


def _s09_a(g):
    """b1: 'There's only one way to end this.' - tight scheming face lit by the phone in his hand, bass throb."""
    tc = g - CUT['S09'][0]
    q = _sit09(g, 0.0, brows='neutral')
    q = T.hold_phone(q, 'r', prop=False)
    q['head_pitch'] = 8
    q['face'] = 'scheming'
    h = T.head_center(MB, q)
    c = aim(add(h, FACE09_OFF), h, FACE09_FOV, FACE09_HXY)
    tp = g - CUE['fx_s09_pulse']
    thr = 0.0
    for t0, a in ((0.0, 0.07), (0.17, 0.06), (0.62, 0.035), (1.1, 0.025)):
        x = tp - t0
        if x > 0:
            thr += a * math.sin(math.pi * min(1.0, x / 0.14)) * math.exp(-max(0.0, x - 0.07) * 7)
    c = zoom(c, 0.05 * smooth(tc / 1.4) + thr)
    items = B.bath_items(g, 'night') + T.avatar_items(MB, q) + T.phone_items(MB, q, 'r', glow=1.2)
    fr = {'cam': c, 'items': items, **_night_look(h)}
    fr['_dbg'] = {'milo': face_px(c, MB, q)}
    return fr


def _s09_b(g):
    """b2: 'You just gotta trick it back' - his hand pushes the phone; the leg's brows swivel to the glow."""
    k = _slide_k(g)
    tr = g - CUE['w_trick']
    q = _sit09(g, 0.25 * smooth(tr / 0.4), brows='neutral' if tr < 0 else 'curious',
               turn=-35.0 * smooth(tr / 0.25), pop=clamp(tr / 0.2) if tr > 0 else 1.0, head_yaw=40)
    q = _hand_push(q, k, g)
    c = aim(LOW09_POS, _low_aim(), LOW09_FOV, LOW09_HXY)
    items = B.bath_items(g, 'night') + hero_items(neon(T.avatar_items(MB, q), LEG09_EMIT), 0.15) + _phone_floor(g, phone_pos(k))
    fr = {'cam': c, 'items': items, **_night_look(T.head_center(MB, q), bloom=NIGHT_BLOOM_BC)}
    fr['_dbg'] = {'milo': face_px(c, MB, q), 'knee': knee_px(c, q), 'phone': pt_px(c, phone_pos(k), 0.4)}
    return fr


_LOW_CACHE = []


def _low_aim():
    """Fixed b2 aim: the head of the pushing pose (bend + head_yaw move it off the rest pose)."""
    if not _LOW_CACHE:
        g0 = CUE['w_trick']
        q = _hand_push(_sit09(g0, 0.0, brows='neutral', head_yaw=40), 0.22, g0)
        _LOW_CACHE.append(tuple(float(v) for v in T.head_center(MB, q)))
    return _LOW_CACHE[0]


def _s09_c(g):
    """b3: 'onto a fucking toilet.' - the phone stops at the toilet base, chime flare, the leg strains toward it,
    Milo turns his scheming face to us -> FINAL FREEZE."""
    g = min(g, CUE['freeze'])
    k = _slide_k(g)
    tc = g - CUE['fx_s09_chime']
    s = snap(tc - 2 * F, 4 * F, 0.2) if tc > 2 * F else 0.0
    flare = math.exp(-tc * 6.0) if tc > 0 else 0.0
    strain = 0.25 + B3_STRAIN * smooth((g - CUE['s09_b3']) / 0.15)      # leg already straining toward the glow
    q = _sit09(g, strain + (1 - strain) * s, brows='curious', turn=-35.0, head_yaw=lerp(40.0, 4.0, clamp(s)))
    # (no hand push in b3: the phone glides on by itself; the reaching bend put his head into the lens)
    h = T.head_center(MB, q)
    c = cam(FIN09_POS, (0, 0, 0), FIN09_FOV)
    c = aim(FIN09_POS, BTH['head'] if False else _FIN_AIM, FIN09_FOV, FIN09_HXY)
    ov = []
    if tc > 0:
        ov.append(fx('sparkle', tc, xy=pt_px(c, add(PHONE_END, (0, 0.5, 0))), size=60, n=3))
    items = B.bath_items(g, 'night') + hero_items(neon(T.avatar_items(MB, q), LEG09_EMIT), 0.15) + _phone_floor(g, phone_pos(k), flare)
    fr = {'cam': c, 'items': items, **_night_look(h, bloom=NIGHT_BLOOM_BC), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(c, MB, q), 'knee': knee_px(c, q), 'phone': pt_px(c, phone_pos(k), 0.4),
                  'bowl': pt_px(c, BTH['bowl'], 1.4)}
    return fr


_LOW_AIM = tuple(float(v) for v in T.head_center(MB, _sit09(0.0)))
_FIN_AIM = tuple(float(v) for v in T.head_center(MB, _sit09(0.0)))      # fixed aim (camera dead still)


def s09(t, g):
    if g < CUE['s09_b2']:
        return _s09_a(g)
    if g < CUE['s09_b3']:
        return _s09_b(g)
    return _s09_c(g)


SHOTS = {'S07': s07, 'S08': s08, 'S09': s09}
