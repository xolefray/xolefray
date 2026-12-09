"""shots_b.py - ACT B, S04-S06: the street drag, the Thursday montage, court.
Owner: ANIMATOR B.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  Cameras / placements are module-level
constants so the director can nudge them.  fr['_dbg'] carries measured faces / kneecap faces / props.
The right leg is ALWAYS awake here (neon, kneecap brows); the rest of Milo ('milo_boxers') is a limp ragdoll.

Setups
    S04 A  cut          street tracking 3/4 front: the striding leg (angry brows) drags face-down Milo, boxers up
    S04 B  s04_b2       low head-level track: his face scrapes the asphalt (dust trail); the head veers into the
                        curb and BONKS ON fx_s04_bonk (dust_puff 0.5, stars, shake), bounces off
    S04 C  s04_b3       sprint_cam: leg_sprint, the body flaps like a flag, speed lines; kick + punch ON fx_s04_sprint
    S04 D  s04_b4       cafe, over the counter: polite brows, the foot lies on the counter and slides the card
                        to the barista (leg_toe_slide + card_at_toes); Milo slumped on the floor; bell ON fx_s04_bell
    S05 A  cut          THURSDAY calendar flips (whoosh)
    S05 B  s05_b2       phone profile pops (knee in a tie), shutter flash ON fx_s05_shutter, chip ON fx_s05_pop
    S05 C  s05_b3       sunrise jog: the leg (tie) jogs, Milo bouncing behind, huge orange sun
    S05 D  s05_b4       caution tape: Milo's LEFT leg alone behind the tape, sad kneecap brows (droop on w_left)
    S05 E  s05_b5       Milo's defeated face on the floor, sad-trombone sags from fx_s05_trombone
    S06 A  cut          bathroom: Milo swings up and reaches the glowing green bottle toward the knee; ON
                        fx_s06_scratch the brows snap round and GLARE at him (knee_r_turn), he freezes
    S06 B  s06_b2       courtroom wide: the leg drags him down the aisle toward the podium, judge on the bench
    S06 C  s06_b3       podium: tiny glasses, smug brows; ON w_toxic the toe points at the evidence easel
    S06 D  s06_b4       bench_low: the judge raises and SLAMS the gavel ON fx_s06_gavel_peak (impact, shake)
    S06 E  CUT_E        defendant table: Milo slumped, his own leg up on the table (glasses, smug); handcuffs
                        snap shut ON fx_s06_cuffs
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project, trans, rot_y
import toon
import props_leg as PL
import set_street as ST
import set_montage as MT
import set_court as CT
import set_bath as BA

F = 1.0 / FPS
MB = 'milo_boxers'
STREET, CAFE, MONT, COURT, BATH = ST.STREET, ST.CAFE, MT.MONT, CT.COURT, BA.BATH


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
    """fov multiplier: 1 -> 1-amt with overshoot (zoom punch)."""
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


def shake_px(cam, t, px=20.0, dur=0.25, freq=17.0, seed=0.0, roll=1.2):
    d = float(np.linalg.norm(np.array(cam['target'], float) - np.array(cam['pos'], float)))
    upp = 2 * d * math.tan(math.radians(cam['fov'] / 2)) / 1920.0
    return shake(cam, t, amp=px * upp, dur=dur, freq=freq, seed=seed, roll=roll)


def with_fov(cam, k):
    c = dict(cam)
    c['fov'] = cam['fov'] * k
    return c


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


KNEE_W = 0.45                                   # world width of the kneecap face (brows span ~0.35 + margin)


def knee_px(cam, style, pose, side='r'):
    """(x, y, px) of the kneecap face: screen size of KNEE_W at the brow centre."""
    p = toon.knee_point(style, pose, side)
    c = project(cam, p)
    pos = np.array(cam['pos'], float)
    fwd = np.array(cam['target'], float) - pos
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, (0.0, 1.0, 0.0))
    right /= np.linalg.norm(right)
    a = project(cam, tuple(np.array(p) + right * KNEE_W / 2))
    b = project(cam, tuple(np.array(p) - right * KNEE_W / 2))
    return round(c[0]), round(c[1]), round(math.hypot(a[0] - b[0], a[1] - b[1]))


def pt_px(cam, xyz, size=40):
    p = project(cam, tuple(float(v) for v in xyz))
    return round(p[0]), round(p[1]), size


def framed(pos, aim, fov, hxy=(540, 600)):
    """Camera at pos with fov, aimed so that world point `aim` lands at screen hxy."""
    pos = np.array(pos, float)
    aim = np.array(aim, float)
    fwd = aim - pos
    fwd /= np.linalg.norm(fwd)
    e1 = np.cross(fwd, (0.0, 1.0, 0.0))
    if np.linalg.norm(e1) < 1e-3:
        e1 = np.cross(fwd, (1.0, 0.0, 0.0))
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(e1, fwd)
    dist = float(np.linalg.norm(aim - pos))
    h = 0.01 * dist
    ab = np.zeros(2)

    def cam_of(v):
        return {'pos': tuple(float(x) for x in pos), 'target': tuple(float(x) for x in aim + e1 * v[0] + e2 * v[1]),
                'fov': fov}

    def scr(v):
        x, y, _d = project(cam_of(v), tuple(aim))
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
    return {'kind': 'fx', 'name': 'flash', 'xy': (540, 700), 't': t, 'color': color, 'alpha': alpha}


def xform(items, M):
    """Copy items with M applied to their matrices (kit items are cached: never mutate)."""
    out = []
    for it in items:
        d = dict(it)
        if 'm' in d and d['m'] is not None:
            d['m'] = M @ np.asarray(d['m'], float)
        elif 'pos' in d:
            p = M @ np.array(list(d['pos']) + [1.0])
            d['pos'] = tuple(float(v) for v in p[:3])
        out.append(d)
    return out


# ---- director pass: hero contrast (same recipe as shots_a S03 D/E) + clean court air
S04A_TINT, S06A_TINT, CAFE_TINT, COURT_TINT = 0.8, 0.62, 0.72, 0.78
HALO_K = 0.22                                   # rig halo-sprite alpha scale on the awake leg
HERO_BLOOM, HERO_VIG, HERO_AMB = 0.08, 0.55, 0.72
COURT_BLOOM, COURT_HAZE = 0.1, 0.2              # court: post bloom, alpha scale of sun shafts + dust motes
COURT_GRADE = (252, 250, 248)


def hero(items):
    """Tame the awake leg's halo sprite so the white leg + black kneecap brows keep their shape."""
    out = []
    for it in items:
        if it.get('tex_key') == ('avatar_glow',) and it.get('color') == toon.LG_GLOW_COL:
            it = dict(it, alpha=float(it.get('alpha', 1.0)) * HALO_K)
        out.append(it)
    return out


def tint(items, k):
    """Darken (non-additive) set items that sit behind the white leg."""
    out = []
    for it in items:
        c = it.get('color')
        if it.get('blend') != 'add' and isinstance(c, (tuple, list)) and len(c) == 3:
            it = dict(it, color=tuple(int(v * k) for v in c))
        out.append(it)
    return out


def hero_look(lk, amb=HERO_AMB, vig=HERO_VIG, bloom=HERO_BLOOM):
    lk = dict(lk)
    lk['post'] = dict(lk['post'], bloom=bloom, vignette=vig)
    lk['light'] = dict(lk['light'], ambient=lk['light']['ambient'] * amb)
    return lk


def clean_court(items):
    """Court set items with the additive sun shafts + glow dust motes thinned out (they read as pink fog)."""
    out = []
    for it in items:
        if it.get('tex_key') == 'cshaft' or (it.get('blend') == 'add' and it.get('kind') != 'fx'
                                             and it.get('tex_key') != ('avatar_glow',)):
            it = dict(it, alpha=float(it.get('alpha', 1.0)) * COURT_HAZE)
        out.append(it)
    return out


def court_look(center, radius, hero_leg=False):
    lk = CT.court_look(center=center, radius=radius)
    lk['post'] = dict(lk['post'], bloom=COURT_BLOOM, grade=COURT_GRADE, saturation=1.1)
    if hero_leg:
        lk = hero_look(lk, bloom=COURT_BLOOM * 0.8)
    return lk


def awake(g, brows='angry', **kw):
    """Base pose keys of the awake right leg."""
    p = {'leg_r_state': 'awake', 'knee_r_brows': brows, 'leg_vibe': 0.12, 'leg_t': g, 'face': 'defeated',
         'blink': blink_at(g, 2.7, 0.3)}
    p.update(kw)
    return p


def mb(pose):
    return toon.avatar_items(MB, pose)


# ================================================================== S04: street + cafe
# --- A: tracking 3/4 front on the striding leg
S04A_X0 = -2.0                                  # leg x at the cut (street x)
S04A_SPEED, S04A_STRIDE = 1.45, 1.6
S04A_LANE = 1.9
S04A_OFF = (7.6, 2.6, 4.6)                      # cam offset from the leg's ground point
S04A_AIM = (-0.4, 1.4, 0.0)                     # aim offset from the leg's ground point
S04A_FOV = 48.0
S04A_HXY = (540, 700)
S04A_PUSH = 0.12                                # fov push over the setup
S04A_PUNCH = 0.14                               # zoom punch on w_boxers


def _walk_pose(g, t0, x0, z, speed, stride, extra=None, face_side=-1.0, tilt=132.0):
    t = g - t0
    x = x0 + toon.leg_walk_dist(t, speed, stride)
    base = awake(g, face_side=face_side, **(extra or {}))
    base.update(pos=(x, 0.0, z), yaw=90.0)
    return toon.leg_walk(base, t, speed=speed, stride=stride, tilt=tilt), x


def _s04a(g):
    t0 = CUT['S04'][0]
    p, x = _walk_pose(g, t0, S04A_X0, S04A_LANE, S04A_SPEED, S04A_STRIDE, {'face': 'defeated'})
    xl = S04A_X0 + toon.leg_walk_dist(g - t0, S04A_SPEED, S04A_STRIDE)
    gp = (xl, 0.0, S04A_LANE)
    k = smooth((g - t0) / (CUE['s04_b2'] - t0))
    cam = framed(add(gp, S04A_OFF), add(gp, S04A_AIM), S04A_FOV * (1 - S04A_PUSH * k), S04A_HXY)
    cam = with_fov(cam, punch(g - CUE['w_boxers'], S04A_PUNCH))
    hc = toon.head_center(MB, p)
    items = tint(ST.street_items(g, near=(xl, 0.0), radius=60), S04A_TINT) + hero(mb(p))
    items += ST.scrape_dust(g - t0, (hc[0] - 0.3, 0.05, hc[2]), rate=8.0, scale=0.22)
    fr = {'cam': cam, 'items': items, **hero_look(ST.street_look(center=(xl - 2.0, 0, S04A_LANE), radius=16)),
          'overlay': []}
    fr['_dbg'] = {'knee': knee_px(cam, MB, p), 'milo': head_px(cam, MB, p)}
    return fr


# --- B: head-level track; the head veers into the curb and bonks ON fx_s04_bonk
S04B_SPEED, S04B_STRIDE = 1.45, 1.6
S04B_LANE = 1.25                                # leg lane while scraping
S04B_VEER = 0.62                                # lane shift toward the curb at the bonk (head reaches z ~0.3)
S04B_VEER_IN = 0.45                             # s of veer before the bonk
S04B_CAM_OFF = (0.9, 0.9, 5.4)                  # cam offset from the (linear) head point
S04B_AIM_OFF = (-0.3, 0.0, 0.0)
S04B_FOV = 46.0
S04B_HXY = (470, 760)
S04B_ROLL = -22.0
S04B_ARM_SIDE = 30.0                            # arms hang off his face (down, not past the head)
S04B_ARM_DROOP = 95.0                               # dutch the low cam so the sideways face reads
S04B_PUNCH = 0.18
S04B_DUST = 0.5


def _s04b_lane(g):
    tb = g - CUE['fx_s04_bonk']
    if tb < -S04B_VEER_IN:
        return S04B_LANE
    if tb < 0:
        return S04B_LANE - S04B_VEER * smooth((tb + S04B_VEER_IN) / S04B_VEER_IN) ** 1.5
    return S04B_LANE - S04B_VEER + (S04B_VEER + 0.15) * ease_out(tb / 0.35, 2) - 0.15 * smooth((tb - 0.35) / 0.6)


def _s04b_pose(g, x_leg):
    t0 = CUE['s04_b2']
    tb = g - CUE['fx_s04_bonk']
    extra = {'face': 'defeated'}
    if tb >= 0:                                 # bonk: head snaps up, face goes shocked, roll kick
        j = math.exp(-7 * tb) * math.sin(tb * 26)
        extra.update(face='shocked' if tb < 0.5 else 'defeated', head_pitch_add=0.0)
    p = awake(g, face_side=-1.0, **extra)
    p.update(pos=(x_leg, 0.0, _s04b_lane(g)), yaw=90.0)
    q = toon.leg_walk(p, g - t0, speed=S04B_SPEED, stride=S04B_STRIDE)
    q['drag_limp'] = dict(q['drag_limp'], arm_side=S04B_ARM_SIDE, arm_droop=S04B_ARM_DROOP)
    q = toon.drag_floor(q, MB)
    if tb >= 0:
        q['head_pitch'] = float(q.get('head_pitch', 0.0)) - 34 * math.exp(-6 * tb) * abs(math.sin(tb * 18 + 0.4))
        q['drag_roll'] = float(q.get('drag_roll', 0.0)) - 14 * math.exp(-5 * tb) * math.sin(tb * 20)
    q.pop('head_pitch_add', None)
    return q


def _s04b_xoff():
    """head x - leg x at the bonk (so the head lands on STREET['bonk'] x at fx_s04_bonk)."""
    g = CUE['fx_s04_bonk']
    q = _s04b_pose(g, 0.0)
    return float(toon.head_center(MB, q)[0])


_S04B_DX = None


def _s04b(g):
    global _S04B_DX
    if _S04B_DX is None:
        _S04B_DX = _s04b_xoff()
    v = S04B_SPEED * S04B_STRIDE
    tb = g - CUE['fx_s04_bonk']
    hx = STREET['bonk'][0] + 0.15 + v * tb      # linear head x (cam follows this, never the jitter)
    x_leg = hx - _S04B_DX
    q = _s04b_pose(g, x_leg)
    hc = toon.head_center(MB, q)
    hl = (hx, 1.0, 0.6)
    cam = framed(add(hl, S04B_CAM_OFF), add(hc, S04B_AIM_OFF), S04B_FOV, S04B_HXY)
    cam['roll'] = S04B_ROLL
    cam = with_fov(cam, punch(tb, S04B_PUNCH))
    cam = shake_px(cam, tb, px=26, dur=0.35)
    items = ST.street_items(g, near=(hx, 0.5), radius=40) + mb(q)
    if tb < 0.05:
        items += ST.scrape_dust(g - CUE['s04_b2'], (hc[0] - 0.2, 0.05, hc[2]), rate=10.0, scale=0.3)
    bp = (STREET['bonk'][0], STREET['bonk'][1] + 0.05, 0.2)
    if tb >= 0:
        items += ST.dust_puff(bp, tb, scale=S04B_DUST, seed=3)
        items += ST.dust_puff(add(bp, (0.4, -0.2, 0.3)), tb - 0.05, scale=S04B_DUST * 0.7, seed=5)
    ov = []
    hp = project(cam, tuple(hc))
    if tb >= 0:
        ov.append(fx('stars', (hp[0], hp[1] - 120), tb, size=150))
        bpx = project(cam, add(bp, (-0.9, 0.0, -0.2)))
        ov.append(fx('pop', (bpx[0], bpx[1]), tb, size=120))
    fr = {'cam': cam, 'items': items, **ST.street_look(center=(hx, 0, 0.8), radius=10), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, MB, q), 'bonk': pt_px(cam, bp)}
    return fr


# --- C: sprint
S04C_X0 = 44.0
S04C_SPEED, S04C_STRIDE = 2.6, 2.1
S04C_BOOST = 1.25                               # speed multiplier after fx_s04_sprint
S04C_LANE = 2.2
S04C_OFF = (6.8, 1.9, 3.0)                      # cam offset from the leg ground point (ahead, low, to the side)
S04C_AIM = (-2.2, 1.9, -0.3)
S04C_FOV = 52.0
S04C_HXY = (520, 840)
S04C_PUNCH = 0.2


def _s04c_x(g):
    t = g - CUE['s04_b3']
    ts = CUE['fx_s04_sprint'] - CUE['s04_b3']
    v = S04C_SPEED * S04C_STRIDE
    if t < ts:
        return S04C_X0 + v * t, t
    return S04C_X0 + v * ts + v * S04C_BOOST * (t - ts), ts + S04C_BOOST * (t - ts)


def _s04c(g):
    x, tg = _s04c_x(g)
    p = awake(g, face='shocked', face_side=-1.0)
    p.update(pos=(x, 0.0, S04C_LANE), yaw=90.0)
    q = toon.leg_sprint(p, tg, speed=S04C_SPEED, stride=S04C_STRIDE)
    gp = (x, 0.0, S04C_LANE)
    ts = g - CUE['fx_s04_sprint']
    cam = framed(add(gp, S04C_OFF), add(gp, S04C_AIM), S04C_FOV, S04C_HXY)
    cam = with_fov(cam, punch(ts, S04C_PUNCH) * punch(g - CUE['w_runs'], 0.1))
    items = ST.street_items(g, near=(x, 0.5), radius=70) + mb(q)
    hip = toon.hip_point(MB, q, 'r')
    items += PL.speed_lines(add(hip, (-0.5, 0.0, 0.0)), (1, 0, 0), g, n=16, length=3.5, radius=1.8, alpha=0.6)
    strength = 0.55 + 0.45 * clamp(ts / 0.15) if ts > -10 else 0.55
    ov = [fx('speed', (540, 640), g - CUE['s04_b3'], dir='radial', strength=strength)]
    if ts >= 0:
        ov.append(fx('dust', project(cam, toon.toe_point(MB, q, 'r'))[:2], ts, size=160))
    fr = {'cam': cam, 'items': items, **ST.street_look(center=(x - 2, 0, S04C_LANE), radius=16), 'overlay': ov}
    fr['_dbg'] = {'knee': knee_px(cam, MB, q), 'milo': head_px(cam, MB, q)}
    return fr


# --- D: cafe card slide.  D1 (s04_b4): 3/4 from the customer side: the leg props itself over the counter (pointed
#     toes, the podium cheat; Milo hangs head-down off the hip) and slides the card toward the barista.
#     D2 (fx_s04_bell): high over the barista's shoulder: polite brows, the card arrives toward the lens.
S04D_Z0 = -301.9                                # leg ground z at k 0 (toes on the counter's near edge)
S04D_X = 0.3
S04D_LIFT = 1.24                                # hip raised so the pointed toes sit on the counter top
S04D_SLIDE = (0.1, 0.5, 0.8)                    # card slide k 0->1: (s after s04_b4, duration, distance)
S04D_CARD = 1.4                                 # card scale (reads on the cream counter)
S04D1_OFF = (1.2, 1.3, 2.0)                     # D1 cam rides behind-right-above the kneecap (barista beyond)
S04D1_FOV = 56.0
S04D1_HXY = (600, 960)
S04D2_CAM_POS = (0.8, 7.0, -306.2)
S04D2_FOV = 56.0
S04D2_HXY = (520, 330)
BARISTA_POS = (-1.3, 0.0, -306.6)
BARISTA_YAW = 35.0
BARISTA_BEND = 28.0


def _s04d_pose(g):
    t = g - CUE['s04_b4']
    k = smooth((t - S04D_SLIDE[0]) / S04D_SLIDE[1])
    up = snap(t, 4 * F, 0.15)
    p = awake(g, brows='polite', face='defeated', leg_vibe=0.04)
    p.update(pos=(S04D_X, 0.0, S04D_Z0 - S04D_SLIDE[2] * k), yaw=180.0, lift=S04D_LIFT * up - 0.3 * (1 - up))
    q = toon.leg_podium(p, point=0.4 + 0.6 * up, t=g)
    tb = g - CUE['fx_s04_bell']
    if 0 < tb:                                  # polite little brow "nod" on the bell
        q['knee_brow_pop'] = 0.7 + 0.3 * clamp(tb / 0.2)
    return q


_S04D_KP = None


def _s04d(g):
    global _S04D_KP
    t = g - CUE['s04_b4']
    tb = g - CUE['fx_s04_bell']
    q = _s04d_pose(g)
    if _S04D_KP is None:
        _S04D_KP = toon.knee_point(MB, _s04d_pose(CUE['s04_b4'] + 0.5), 'r')
    bar = {'pos': BARISTA_POS, 'yaw': BARISTA_YAW, 'face': 'neutral', 'blink': blink_at(g, 2.3, 1.1),
           'bend': BARISTA_BEND, 'head_pitch': 12.0}     # leans in over the counter to look at the card
    if tb > 0.1:
        bar['face'] = 'shocked'
    items = (tint(ST.cafe_items(g, door=0.0, t_bell=CUE['fx_s04_bell']), CAFE_TINT) + hero(mb(q))
             + toon.avatar_items('barista', bar)
             + PL.card_at_toes(MB, q, 'r', scale=S04D_CARD))
    if tb < 0:
        kq = toon.knee_point(MB, q, 'r')
        ka = (kq[0], _S04D_KP[1], kq[2])           # dolly with the slide, ignore the lift
        cam = framed(add(ka, S04D1_OFF), ka, S04D1_FOV * (1 - 0.05 * smooth(t / 0.6)), S04D1_HXY)
    else:
        cam = framed(S04D2_CAM_POS, _S04D_KP, S04D2_FOV * (1 - 0.07 * smooth(tb / 0.8)), S04D2_HXY)
    ov = []
    if tb >= 0:
        cp = project(cam, toon.toe_point(MB, q, 'r'))
        ov.append(fx('sparkle', (cp[0] + 120, cp[1] + 40), tb, size=80, n=3))
    fr = {'cam': cam, 'items': items, **hero_look(ST.cafe_look(center=(S04D_X, 0, -303.5), radius=12)), 'overlay': ov}
    fr['_dbg'] = {'knee': knee_px(cam, MB, q), 'milo': head_px(cam, MB, q), 'barista': head_px(cam, 'barista', bar),
                  'card': pt_px(cam, toon.toe_point(MB, q, 'r'), 60)}
    return fr


def s04(t, g):
    if g < CUE['s04_b2']:
        return _s04a(g)
    if g < CUE['s04_b3']:
        return _s04b(g)
    if g < CUE['s04_b4']:
        return _s04c(g)
    return _s04d(g)


# ================================================================== S05: montage
S05A_LEAD = 0.15                                # calendar time at the cut (THURSDAY lands ~0.16 s later)
S05A_RATE = 10.0
S05A_ZOOM = 1.1                                 # fov factor on CAMS['cal'] (keeps the header below y 200)


def _s05a(g):
    t = g - CUT['S05'][0]
    cam = with_fov(MT.CAMS['cal'], S05A_ZOOM - 0.04 * smooth(t / 0.65))
    cam = with_fov(cam, punch(t - 0.17, 0.08))
    items = MT.calendar_items(t + S05A_LEAD, rate=S05A_RATE)
    fr = {'cam': cam, 'items': items, **MT.cal_look(), 'overlay': []}
    fr['_dbg'] = {}
    return fr


S05B_PUNCH = 0.06
S05B_HOLD = 0.42                                # the phone holds this long past fx_s05_pop (chip readable)


def _s05b(g):
    t0 = CUE['s05_b2']
    u = g - t0
    items = MT.phone_items(u, chip_t=CUE['fx_s05_pop'] - t0) + MT.phone_flash(g - CUE['fx_s05_shutter'])
    cam = with_fov(MT.CAMS['phone'], punch(g - CUE['fx_s05_pop'], S05B_PUNCH))
    ov = []
    if g >= CUE['fx_s05_pop']:
        ov.append(fx('sparkle', (760, 1000), g - CUE['fx_s05_pop'], size=60, n=3))
    fr = {'cam': cam, 'items': items, **MT.phone_look(), 'overlay': ov}
    fr['_dbg'] = {}
    return fr


# --- C: sunrise jog
S05C_X0 = -1.6                                  # leg x at the cut (tree gap at x ~0: the sun reads)
S05C_SPEED, S05C_STRIDE = 1.9, 1.5
S05C_OFF = (1.0, 2.2, 7.6)                      # cam offset from the leg+body centre (low: the sun above him)
S05C_AIM = (0.0, 1.4, 0.0)
S05C_FOV = 62.0
S05C_CAM_DX = -0.7                              # jog_track follows this point (leg x + DX: leg + body centred)
S05C_HXY = (540, 880)


def _s05c(g):
    t = g - CUE['fx_s05_pop'] - S05B_HOLD
    x = S05C_X0 + toon.leg_walk_dist(t, S05C_SPEED, S05C_STRIDE)
    z = MONT['jog'][2] + MT._path_z(x)
    p = awake(g, brows='smug', face='defeated', knee_r_tie=True, face_side=-1.0)
    p.update(pos=(x, 0.0, z), yaw=90.0)
    q = toon.leg_walk(p, t, speed=S05C_SPEED, stride=S05C_STRIDE, crouch=0.35, step_h=1.0, tilt=118.0)
    c = (x + S05C_CAM_DX, 0.0, z)
    cam = framed(add(c, S05C_OFF), add(c, S05C_AIM), S05C_FOV, S05C_HXY)
    items = MT.jog_items(g) + mb(q)
    fr = {'cam': cam, 'items': items, **MT.jog_look(), 'overlay': []}
    fr['_dbg'] = {'knee': knee_px(cam, MB, q), 'milo': head_px(cam, MB, q)}
    return fr


# --- D: caution tape, the LEFT leg alone (right leg filtered out of the frame)
S05D_CAM_OFF = (0.4, -0.25, 5.4)                 # from the left kneecap
S05D_FOV = 44.0
S05D_HXY = (520, 560)
S05D_PUSH = 0.03
S05D_PUNCH = 0.07


def _no_right_leg(items, pose):
    """Drop the right leg's items (bare leg + boxer leg + glow) from a standing figure at yaw 0 (+X = right)."""
    x0 = float(pose['pos'][0])
    out = []
    for it in items:
        m = it.get('m')
        if m is not None:
            m = np.asarray(m, float)
            x, y = m[0, 3], m[1, 3]
            if x > x0 + 0.1 and y < toon.HIP_Y + 0.05:
                continue
        out.append(it)
    return out


def _s05d_pose(g):
    tl = g - CUE['w_left']
    p = {'pos': MONT['tape_leg'], 'yaw': 0.0, 'face': 'sad', 'leg_r_state': 'awake', 'leg_l': (0.0, 4.0),
         'leg_r': (0.0, 10.0), 'knee_l_brows': 'sad', 'knee_l': 4.0}
    p['knee_l_turn'] = 0.0
    if tl > 0:                                  # extra droop: the knee sags, brows sink
        p['knee_l'] = 4.0 + 10.0 * snap(tl, 5 * F, 0.2)
        p['lift'] = -0.06 * snap(tl, 5 * F, 0.2)
    return p


_S05D_KP = None


def _s05d(g):
    global _S05D_KP
    t = g - CUE['s05_b4']
    p = _s05d_pose(g)
    if _S05D_KP is None:
        _S05D_KP = toon.knee_point(MB, _s05d_pose(CUE['s05_b4']), 'l')
    kp = _S05D_KP
    cam = framed(add(kp, S05D_CAM_OFF), kp, S05D_FOV * (1 - S05D_PUSH * smooth(t / 1.7)), S05D_HXY)
    cam = with_fov(cam, punch(g - CUE['w_left'], S05D_PUNCH))
    items = MT.tape_items(g) + _no_right_leg(mb(p), p)
    fr = {'cam': cam, 'items': items, **MT.tape_look(), 'overlay': []}
    fr['_dbg'] = {'knee_l': knee_px(cam, MB, p, 'l')}
    return fr


# --- E: defeated face on the floor, sad trombone
S05E_POS = (MONT['tape'][0] - 0.6, 0.0, MONT['tape'][2] + 1.8)
S05E_CAM_OFF = (0.4, 0.55, 4.6)                 # from his head (face side)
S05E_FOV = 40.0
S05E_HXY = (520, 700)
S05E_ROLL = -45.0                                # dutch so the sideways face reads; +5 deg per trombone "wah"
TROMBONE_STEPS = (0.0, 0.3, 0.6, 0.95)          # s after fx_s05_trombone: each "wah" sags the face


def _s05e_pose(g):
    tt = g - CUE['fx_s05_trombone']
    sag = 0.0
    for i, s in enumerate(TROMBONE_STEPS):
        sag += snap(tt - s, 4 * F, 0.3) * (1.0 if i < 3 else 1.6)
    p = toon.face_down_cry({'pos': S05E_POS, 'yaw': -90.0, 'leg_r_state': 'awake', 'face': 'defeated'}, 0.0, 1.0)
    p['face'] = 'defeated'
    p['head_pitch'] = float(p.get('head_pitch', 0.0)) + 3.0 * sag
    p['blink'] = clamp(0.12 * sag) if tt > 0 else blink_at(g, 2.5)
    p['roll'] = 0.0
    p['lift'] = 0.0
    return p


_S05E_HC = None


def _s05e(g):
    global _S05E_HC
    t = g - CUE['s05_b5']
    p = _s05e_pose(g)
    if _S05E_HC is None:
        _S05E_HC = tuple(toon.head_center(MB, _s05e_pose(CUE['s05_b5'])))
    hc = _S05E_HC
    tt = g - CUE['fx_s05_trombone']
    sag = sum(snap(tt - s_, 4 * F, 0.3) for s_ in TROMBONE_STEPS)
    cam = framed(add(hc, S05E_CAM_OFF), hc, S05E_FOV * (1 - 0.05 * smooth(t / 1.6) - 0.03 * sag), S05E_HXY)
    cam['roll'] = S05E_ROLL - 4.0 * sag
    items = MT.tape_items(g) + mb(p)
    fr = {'cam': cam, 'items': items, **MT.tape_look(), 'overlay': []}
    fr['_dbg'] = {'milo': head_px(cam, MB, p)}
    return fr


def s05(t, g):
    if g < CUE['s05_b2']:
        return _s05a(g)
    if g < CUE['fx_s05_pop'] + S05B_HOLD:
        return _s05b(g)
    if g < CUE['s05_b4']:
        return _s05c(g)
    if g < CUE['s05_b5']:
        return _s05d(g)
    return _s05e(g)


# ================================================================== S06: green bottle, court
# --- A: bathroom, the bottle and the glare
S06A_POS = (-0.6, 0.0, 1.2)                     # leg ground point in the bathroom (door gone, daylight)
S06A_YAW = 0.0
S06A_REACH = (0.05, 0.62)                       # reach_down k 0->1: (s after the cut, duration)
S06A_CAM_POS = (1.8, 3.0, 8.4)                  # A1: front 3/4 two-shot (his head above his own knee)
S06A_AIM = (-0.7, 2.7, 2.4)
S06A_FOV = 50.0
S06A_HXY = (540, 500)
S06A2_OFF = (1.5, 1.2, 4.9)                     # A2 (ON fx_s06_scratch): close on the glaring knee + the bottle
S06A2_AIM_OFF = (0.3, 0.15, 0.0)               # aim = kneecap + this
S06A2_FOV = 36.0
S06A2_HXY = (540, 640)
S06A_BOTTLE_OFF = (0.75, 0.35, 0.25)            # the hand (bottle) stops beside the kneecap, not over it
S06A_TURN = 40.0                                # knee_r_turn of the glare
S06A_PUNCH = 0.16


_S06A_KNEE = (-0.6033, 1.4475, 2.3692)          # knee_point of the reach pose (measured)


def _s06a(g):
    t = g - CUT['S06'][0]
    ts = g - CUE['fx_s06_scratch']
    k = smooth((t - S06A_REACH[0]) / S06A_REACH[1])
    if ts >= 0:                                 # he freezes, then pulls back a hair
        k = 1.0 - 0.08 * smooth(ts / 0.3)
    p = awake(g, brows='neutral', face='scheming')
    p.update(pos=S06A_POS, yaw=S06A_YAW)
    q = toon.leg_walk(p, 0.0, speed=0.0)
    q = toon.reach_down(q, k, MB, 'r', target=add(_S06A_KNEE, S06A_BOTTLE_OFF))
    if ts >= 0:
        q['knee_r_brows'] = 'angry'
        q['knee_r_turn'] = S06A_TURN * snap(ts, 3 * F, 0.15)
        q['knee_brow_pop'] = None
        q['face'] = 'panicked'
    items = (tint(BA.bath_items(g, t_kick=CUE['fx_s03_door_peak']), S06A_TINT) + hero(mb(q))
             + PL.green_bottle_in_hand(MB, q, 'r'))
    if ts < 0:
        cam = framed(S06A_CAM_POS, S06A_AIM, S06A_FOV * (1 - 0.08 * smooth(t / 0.85)), S06A_HXY)
    else:
        cam = framed(add(_S06A_KNEE, S06A2_OFF), add(_S06A_KNEE, S06A2_AIM_OFF), S06A2_FOV * punch(ts, S06A_PUNCH),
                     S06A2_HXY)
        cam = shake_px(cam, ts, px=12, dur=0.18)
    ov = []
    if ts >= 0:
        kp = project(cam, toon.knee_point(MB, q, 'r'))
        ov.append(fx('snap', (kp[0] + 250, kp[1] - 340), ts, size=110))
    fr = {'cam': cam, 'items': items, **hero_look(BA.bath_look(center=S06A_POS, radius=12)), 'overlay': ov}
    fr['_dbg'] = {'knee': knee_px(cam, MB, q), 'milo': head_px(cam, MB, q)}
    return fr


# --- judge (shared)
def judge_pose(g, t_slam=None):
    p = toon.sit({'pos': COURT['judge'], 'yaw': 0.0, 'face': 'angry', 'blink': blink_at(g, 3.1, 0.5)},
                 seat_y=COURT['judge_seat_y'])
    if t_slam is not None:
        p = toon.reach(p, 'r', CT.gavel_grip(g, t_slam), 'judge')
    return p


# --- B: courtroom wide, drag down the aisle
S06B_Z0 = 4.4                                   # leg z at the cut (aisle)
S06B_SPEED, S06B_STRIDE = 1.5, 1.6
S06B_CAM_POS = (-0.6, 2.8, 14.6)               # from the gallery back-left: aisle, leg, bench + judge beyond
S06B_AIM = (0.0, 7.49, -10.12)      # the judge's head
S06B_FOV = 60.0
S06B_HXY = (520, 300)
S06B_TURN = 110.0                               # the knee glances back at us while it marches


def _s06b(g):
    t = g - CUE['s06_b2']
    z = S06B_Z0 - toon.leg_walk_dist(t, S06B_SPEED, S06B_STRIDE)
    p = awake(g, brows='angry', face='defeated', knee_r_turn=S06B_TURN, face_side=1.0)
    p.update(pos=(0.0, 0.0, z), yaw=180.0)
    q = toon.leg_walk(p, t, speed=S06B_SPEED, stride=S06B_STRIDE)
    jp = judge_pose(g)
    items = clean_court(CT.court_items(g, easel=False)) + mb(q) + toon.avatar_items('judge', jp)
    cam = framed(S06B_CAM_POS, S06B_AIM, S06B_FOV * (1 - 0.06 * smooth(t / 1.0)), S06B_HXY)
    fr = {'cam': cam, 'items': items, **court_look(center=(0, 0, z - 2), radius=20), 'overlay': []}
    fr['_dbg'] = {'knee': knee_px(cam, MB, q), 'milo': head_px(cam, MB, q), 'judge': head_px(cam, 'judge', jp)}
    return fr


# --- C: podium.  C1 (s06_b3): close on the kneecap: tiny glasses + tie, smug brows ("proves").  C2 (S06C2_CUT
#     after w_toxic): the leg swings round and points its toe at the (re-placed) evidence easel.
S06C_POS = COURT['podium_leg']
S06C_EASEL = (-2.65, 0.0, 0.86)                 # easel re-placed BEHIND the leg (from the podium cam), board to the lens
S06C_EASEL_YAW = 175.0
S06C2_CUT = 0.12                                # s after w_toxic: cut to the pointing two-shot
S06C1_OFF = (0.5, 0.45, -3.6)                   # C1 cam from the kneecap (the leg faces -Z, the bench)
S06C1_FOV = 40.0
S06C1_HXY = (520, 640)
S06C2_OFF = (0.5, 0.0, -3.6)                    # C2: same side as C1, a touch lower; whip-zoom out to show the board
S06C2_FOV = (40.0, 52.0, 0.25)                  # fov from, to, seconds
S06C2_KXY = (620, 940)                          # knee low-right, X'd bottle board above-left behind it
S06C_POINT = 0.6
S06C_TURN = -115.0                             # knee_r_turn while pointing (glasses + brows stay toward the lens)


def _easel_moved():
    ox, _, oz = COURT['easel']
    Mo = trans(ox, 0, oz) @ rot_y(COURT['easel_yaw'])
    Mn = trans(S06C_EASEL[0], 0, S06C_EASEL[2]) @ rot_y(S06C_EASEL_YAW)
    return xform(CT.easel_items(), Mn @ np.linalg.inv(Mo))


def _s06c_pose(g, k):
    dx, dz = S06C_EASEL[0] - S06C_POS[0], S06C_EASEL[2] - S06C_POS[2]
    yaw_e = math.degrees(math.atan2(dx, dz)) % 360.0
    p = awake(g, brows='smug', face='defeated', knee_r_glasses=True, knee_r_tie=True, leg_vibe=0.05)
    p.update(pos=S06C_POS, yaw=lerp(180.0, yaw_e, k))
    q = toon.leg_podium(p, point=k, t=g)
    q['knee_r_turn'] = S06C_TURN * k / S06C_POINT
    q['lift'] = float(q.get('lift', 0.0)) + 0.04 * math.sin(g * 3.0)
    return q


_S06C_KP = None


def _s06c(g):
    global _S06C_KP
    t = g - CUE['s06_b3']
    tc = g - CUE['w_toxic'] - S06C2_CUT
    if _S06C_KP is None:
        _S06C_KP = toon.knee_point(MB, _s06c_pose(CUE['s06_b3'], 0.0), 'r')
    kp = _S06C_KP
    items = clean_court(CT.court_items(g, easel=False)) + _easel_moved()
    if tc < 0:
        q = _s06c_pose(g, 0.0)
        q['knee_r_brows'] = 'smug' if (t % 0.9) < 0.6 else 'polite'      # smug little brow wiggle
        cam = framed(add(kp, S06C1_OFF), kp, S06C1_FOV * (1 - 0.08 * smooth(t / 0.6)), S06C1_HXY)
    else:
        k = S06C_POINT * snap(tc, 5 * F, 0.15)
        q = _s06c_pose(g, k)
        q['knee_r_brows'] = 'angry'
        kq = toon.knee_point(MB, q, 'r')
        fov = lerp(S06C2_FOV[0], S06C2_FOV[1], ease_out(clamp(tc / S06C2_FOV[2])))
        cam = framed(add(kp, S06C2_OFF), kq, fov, S06C2_KXY)
        cam = with_fov(cam, punch(g - CUE['w_roommate'], 0.1))
    items += hero(mb(q))
    fr = {'cam': cam, 'items': items, **court_look(center=S06C_POS, radius=12, hero_leg=True), 'overlay': []}
    fr['_dbg'] = {'knee': knee_px(cam, MB, q), 'board': pt_px(cam, add(S06C_EASEL, (0, 3.1, 0)), 80)}
    return fr


# --- D: the gavel
S06D_CAM = dict(CT.CAMS['bench_low'])
S06D_SHAKE = 34


def _s06d(g):
    ts = CUE['fx_s06_gavel_peak']
    u = g - ts
    jp = judge_pose(g, ts)
    if u > 0:
        jp['face'] = 'angry'
    items = clean_court(CT.court_items(g, gavel_t_slam=ts)) + toon.avatar_items('judge', jp)
    if u >= 0:
        bp = add(COURT['block'], (0, 0.25, 0))
        items += PL.gavel_impact(bp, u, size=1.2)
    cam = with_fov(S06D_CAM, 1 - 0.07 * smooth((g - CUE['s06_b4']) / 0.7))
    cam = with_fov(cam, punch(u, 0.15))
    cam = shake_px(cam, u, px=S06D_SHAKE, dur=0.35)
    ov = []
    if u >= 0:
        ov.append(fx('shock', project(cam, COURT['block'])[:2], u, size=220, flat=0.4))
        ov.append(flash_ov(u, alpha=0.5))
    fr = {'cam': cam, 'items': items, **court_look(center=COURT['block'], radius=10), 'overlay': ov}
    fr['_dbg'] = {'judge': head_px(cam, 'judge', jp)}
    return fr


# --- E: defendant table, cuffs; his own leg up on the table, smug
S06E_CUT = 0.5                                  # s after the gavel peak
S06E_POS = (5.4, 0.0, 2.9)                      # he stands behind the defendant table
S06E_LEG_R = (130.0, -16.0)                      # his own leg props itself up on the defendant table
S06E_KNEE_R = 75.0
S06E_WRISTS = (5.15, 3.9, 2.3)                # cuffed wrists held up in front of his chest
S06E_CAM_POS = (5.95, 4.72, -1.22)             # low-ish front: smug kneecap (glasses + tie) under the cuffed wrists
S06E_AIM = (5.35, 3.72, 2.18)                   # knee-wrists midpoint
S06E_FOV = 56.0
S06E_HXY = (540, 740)


def _s06e_pose(g):
    p = {'pos': S06E_POS, 'yaw': 180.0, 'face': 'defeated', 'blink': blink_at(g, 2.6, 0.4)}
    p.update(leg_r_state='awake', knee_r_brows='smug', knee_r_glasses=True, knee_r_tie=True, leg_vibe=0.05, leg_t=g)
    p['leg_r'] = S06E_LEG_R
    p['knee_r'] = S06E_KNEE_R
    p['bend'] = -8.0
    p['head_pitch'] = 10.0
    c = S06E_WRISTS
    p = toon.reach(p, 'l', (c[0] + 0.15, c[1], c[2]), MB)
    p = toon.reach(p, 'r', (c[0] - 0.15, c[1], c[2]), MB)
    p['hand_l'] = p['hand_r'] = 'fist'
    return p


def _s06e(g):
    tc = g - CUE['fx_s06_cuffs']
    p = _s06e_pose(g)
    if tc >= 0:
        p['face'] = 'defeated'
    k = snap(tc, 3 * F, 0.1) if tc > -10 else 0.0
    items = clean_court(CT.court_items(g)) + hero(mb(p)) + PL.handcuffs_on_wrists(MB, p, k=k)
    cam = framed(S06E_CAM_POS, S06E_AIM, S06E_FOV, S06E_HXY)
    cam = with_fov(cam, punch(tc, 0.05))
    cam = shake_px(cam, tc, px=10, dur=0.15)
    ov = []
    if tc >= 0:
        hp = project(cam, toon.hand_matrix(MB, p, 'r')[:3, 3])
        ov.append(fx('pop', hp[:2], tc, size=120))
    fr = {'cam': cam, 'items': items, **court_look(center=COURT['defendant'], radius=10, hero_leg=True), 'overlay': ov}
    fr['_dbg'] = {'milo': head_px(cam, MB, p), 'knee': knee_px(cam, MB, p)}
    return fr


def s06(t, g):
    if g < CUE['s06_b2']:
        return _s06a(g)
    if g < CUE['s06_b3']:
        return _s06b(g)
    if g < CUE['s06_b4']:
        return _s06c(g)
    if g < CUE['fx_s06_gavel_peak'] + S06E_CUT:
        return _s06d(g)
    return _s06e(g)


SHOTS = {'S04': s04, 'S05': s05, 'S06': s06}
