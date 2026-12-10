"""S10 - THE TRANSFORMATION (dusk, red wash). Animator C.
b1  A  medium: Sam's dad stops dead-centre between the rails, face snaps to VOID on "pretending" (zoom punch).
    B  3/4 side: limbs snap backward on `crack`, he pitches over and slams chest-first onto the ties (SLAM).
    C  rail-level close: on `rip` the vest splits, 12 ribs fan out, stab the ties and hoist him; void face rises.
b2  D  low on the rails: the rib-crawler skitters at the lens, sparks off both rails (`sparks`).
    E  on `skitter`: fast tracking alongside at rail height, crawler gains on the lens.
"""
import math
from timing import CUT, CUE
from blk import core as C, rig, sets, fx, looks
from blk.sets import TIE_Z, RAIL_X, RAIL_TOP

NAME = 'S10'
T0 = CUT['S10'][0]
FRAMES = round((CUT['S10'][1] - T0) * 30)
LOOK = 'dusk'

# ---- timing (all from cues) ---------------------------------------------------------------------------------
T_VOID, T_CRACK, T_RIP = CUE['void'], CUE['crack'], CUE['rip']
T_B2, T_SKIT = CUE['s10_b2'], CUE['skitter']
CUT_B = T_CRACK - 0.40            # cut to the side angle just before the crack
FALL0 = T_CRACK + 0.32            # starts to topple
SLAM = T_CRACK + 0.58             # chest hits the ties
CUT_C = T_RIP - 0.16              # cut to rail level just before the rip

# ---- placements / cameras (director may nudge) -------------------------------------------------------------
DAD_Y = 20.0                      # where he stops (feet), facing +Y (toward the fleeing boys / camera)
WALK_FROM = 17.6
CAM_A = dict(loc=(1.3, DAD_Y + 11.0, 5.0), tgt=(0.0, DAD_Y, 5.15), lens=30.0, punch=1.22)
CAM_B = dict(loc=(10.5, DAD_Y + 9.0, 3.6), tgt=(0.0, DAD_Y + 1.2, 2.5), tgt_end=(0.0, DAD_Y + 3.6, 1.6), lens=22.0)
CAM_C = dict(loc=(7.0, DAD_Y + 10.0, 1.6), tgt=(0.0, DAD_Y + 3.9, 2.0), lens=26.0, tilt=1.6)
CAM_D = dict(loc=(0.9, 66.0, 2.2), tgt=(0.0, 46.0, 4.3), lens=30.0)
D_Y0, D_SPEED = 33.0, 8.0         # crawler feet y at b2, studs/s toward the lens
E_SPEED = 22.0                    # crawler speed in the tracking setup
CAM_E = dict(off=(6.0, 12.5, 1.6), off_end=(5.0, 9.5, 1.5), lens=22.0, tz=3.9)
S = {}


def build():
    looks.apply('dusk')
    sets.rail_line(-40, 260, density=0.8, seed=11)
    S['dad'] = rig.Avatar('sams_dad')
    S['rc'] = fx.RibCrawler(S['dad'])
    for i, k in enumerate(SPARK_KEYS):
        S[k] = fx.Sparks(k, n=110, rate=260.0, seed=1 + 4 * i)
    S['snow'] = fx.Snow(center=(0, 30, 7), half=(14, 18, 8), n=1100, size=0.055, seed=21)
    S['red'] = C.light('red_wash', 'POINT', (6.0, DAD_Y + 14.0, 9.0), 2600.0, (255, 40, 28), radius=2.0, shadow=False)
    S['key'] = C.light('cold_key', 'AREA', (-6.0, DAD_Y + 12.0, 10.0), 900.0, (190, 205, 255), target=(0, DAD_Y + 2, 2),
                       shadow=False)
    S['cam'] = C.camera(lens=30)


def _punch(g, t0, base, k):
    """Zoom punch: focal up by k over 4 frames, small overshoot, settle."""
    if g < t0:
        return base
    u = (g - t0) / (4 / 30)
    if u < 1:
        return base * (1 + (k - 1) * 1.12 * rig.ease(u))
    return base * (1 + (k - 1) * (1 + 0.12 * math.exp(-(g - t0 - 4 / 30) * 9)))


def _jit(g, a, f=61.0):
    return a * (math.sin(g * f) * 0.6 + math.sin(g * f * 0.61 + 1.3) * 0.4)


def _shake(g, t0, amp, decay=7.0):
    if g < t0:
        return (0, 0, 0)
    k = amp * math.exp(-(g - t0) * decay)
    sx, sy, sz = C.shake(g, 1.0, 23.0, 3)
    return (sx * k, sy * k, sz * k)


def _dad_b1(g):
    """Setups A/B: walk, stop, void, crack, fall, slam. Returns pose dict."""
    tw = (g - T0)
    walk_u = rig.ramp(g, T0, T0 + 1.15)
    y = rig.lerp(WALK_FROM, DAD_Y, walk_u)
    p = dict(rig.mimic_stand(g), pos=(0, y, TIE_Z), yaw=180, fill=0.35, face='gentle_smile', blink=0.0)
    if walk_u < 1:
        p.update(rig.mimic_walk(tw))
    # wrong, slow head tilt while he stares
    p['head_roll'] = 10 * rig.ramp(g, T0 + 1.2, T_VOID)
    p['head_pitch'] = -3
    if g >= T_VOID:
        p['face'] = 'void'
        p['mouth'] = 3
        p['head_roll'] = 10 - 14 * rig.ramp(g, T_VOID, T_VOID + 0.1) + 4 * rig.ramp(g, T_VOID + 0.1, T_VOID + 0.25)
    # tremor before the crack
    if g >= CUT_B and g < T_CRACK:
        p['head_roll'] += _jit(g, 3.0 * rig.ramp(g, CUT_B, T_CRACK))
        p['arm_r'] = (_jit(g + 1, 4), 0); p['arm_l'] = (_jit(g + 2, 4), 0)
    if g >= T_CRACK:
        u = (g - T_CRACK) / (3 / 30)
        snap = rig.ease(u) * (1.0 + 0.15 * math.exp(-max(0, g - T_CRACK - 0.1) * 10) * (u >= 1))
        p['arm_r'] = (-150 * snap, 38 * snap, 0); p['arm_l'] = (-150 * snap, 38 * snap, 0)
        p['leg_r'] = (-38 * snap, 8 * snap); p['leg_l'] = (-38 * snap, 8 * snap)
        p['bend'] = 28 * snap
        p['head_pitch'] = -45 * snap
        p['head_roll'] = 22 * snap + _jit(g, 2.5)
        p['lift'] = -0.25 * snap
        if g >= FALL0:
            fu = min(1.0, (g - FALL0) / (SLAM - FALL0))
            e = fu ** 2.2
            p['pitch'] = 90 * e
            p['bend'] = 28 * (1 - e)
            p['head_pitch'] = -45 * (1 - e)
            p['lift'] = -0.25 * (1 - e) + 0.5 * e
            p['leg_r'] = (-38 - 17 * e, 8 + 12 * e); p['leg_l'] = (-38 - 17 * e, 8 + 12 * e)
            p['arm_r'] = (-150 + 10 * e, 38); p['arm_l'] = (-150 + 10 * e, 38)
        if g >= SLAM:
            b = 0.18 * math.exp(-(g - SLAM) * 9) * abs(math.sin((g - SLAM) * 26))
            p['lift'] = 0.5 + b
            p['pitch'] = 90
            p['head_roll'] = 0
            p['head_pitch'] = 0
    return p


def _dad_c(g):
    """Setup C: lying face-down -> rip: split, ribs fan + stab, body hoisted, void face comes up."""
    rise = rig.ramp(g, T_RIP + 0.04, T_RIP + 0.42)
    over = 0.25 * math.exp(-max(0.0, g - T_RIP - 0.42) * 8) * (g > T_RIP + 0.42)
    lift = 0.5 + (2.6 - 0.5) * rise + over
    p = dict(pos=(0, DAD_Y, TIE_Z), yaw=180, pitch=90, lift=lift + _jit(g, 0.04 * rise), bend=0,
             head_pitch=-75 * rig.ramp(g, T_RIP + 0.15, T_RIP + 0.5), head_roll=_jit(g, 3 * rise, 37),
             arm_r=(-140, 35), arm_l=(-140, 35), leg_r=(-55, 20), leg_l=(-55, 20),
             split=min(1.0, (g - T_RIP) / (3 / 30)) if g >= T_RIP else 0.0, face='void', mouth=3, fill=0.4, blink=0)
    u = (g - T_RIP) / 0.28
    fan = 0.0 if g < T_RIP else (rig.ease(u) * 1.12 if u < 1 else 1.0 + 0.12 * math.exp(-(g - T_RIP - 0.28) * 10))
    return p, fan


def _crawler(g, y, speed):
    p = dict(fx.crawler_pose(g, speed=speed, jitter=1.4), pos=(_jit(g, 0.22, 43), y, TIE_Z), yaw=180, fill=0.45, mouth=3)
    return p


SPARK_KEYS = ('sp_r0', 'sp_l0', 'sp_r1', 'sp_l1')


def _sparks(g, y_front, v, k=1.0):
    for i, key in enumerate(SPARK_KEYS):
        s = -1 if i % 2 == 0 else 1
        y = y_front - 2.2 * (i // 2)
        S[key].update(g, (s * RAIL_X, y, RAIL_TOP), k, vel=(0, v, 0), spread=0.9, back=(0, -1, 0))


def _sparks_off():
    for key in SPARK_KEYS:
        S[key].update(0.0, (0, 0, -50), 0.0)


def pose(t):
    g = T0 + t
    dad, cam = S['dad'], S['cam']
    S['red'].location = (6.0, DAD_Y + 14.0, 9.0)
    if g < CUT_C:
        _sparks_off()
        S['rc'].update(g, 0.0)
        dad.pose(_dad_b1(g))
        if g < CUT_B:                                                         # A
            push = rig.ramp(g, T0, CUT_B) * 0.9
            lx, ly, lz = CAM_A['loc']
            sx, sy, sz = _shake(g, T_VOID, 0.06, 6)
            C.aim(cam, (lx + sx, ly - push + sy, lz + sz), CAM_A['tgt'], lens=_punch(g, T_VOID, CAM_A['lens'], CAM_A['punch']))
        else:                                                                 # B
            sx, sy, sz = _shake(g, T_CRACK, 0.10, 9)
            s2 = _shake(g, SLAM, 0.35, 6)
            lx, ly, lz = CAM_B['loc']
            fol = rig.ease(min(1.0, max(0.0, (g - FALL0) / (SLAM + 0.08 - FALL0))) ** 1.5)
            C.aim(cam, (lx + sx + s2[0], ly + sy + s2[1], lz + sz + s2[2]), rig.lerp(CAM_B['tgt'], CAM_B['tgt_end'], fol),
                  lens=_punch(g, T_CRACK, CAM_B['lens'], 1.15))
    elif g < T_B2:                                                            # C
        _sparks_off()
        p, fan = _dad_c(g)
        dad.pose(p)
        S['rc'].update(g, fan, scuttle=0.25 * rig.ramp(g, T_RIP + 0.5, T_RIP + 0.8), speed=0.6)
        sx, sy, sz = _shake(g, T_RIP, 0.16, 6)
        lx, ly, lz = CAM_C['loc']
        tx, ty, tz = CAM_C['tgt']
        C.aim(cam, (lx + sx, ly + sy, lz + sz), (tx, ty, tz + CAM_C['tilt'] * rig.ramp(g, T_RIP + 0.05, T_RIP + 0.5)), lens=CAM_C['lens'])
    elif g < T_SKIT:                                                          # D
        tq = math.floor((g - T_B2) * 20) / 20                                 # jittery 20 Hz advance
        y = D_Y0 + D_SPEED * tq
        dad.pose(_crawler(g, y, 1.8))
        S['rc'].update(g, 1.0, scuttle=1.0, speed=1.8)
        _sparks(g, y + 3.4, D_SPEED, 1.0)
        sx, sy, sz = C.shake(g, 0.03, 9.0, 2)
        lx, ly, lz = CAM_D['loc']
        C.aim(cam, (lx + sx, ly + sy, lz + sz), CAM_D['tgt'], lens=_punch(g, T_B2, CAM_D['lens'], 1.18))
    else:                                                                     # E
        te = g - T_SKIT
        tq = math.floor(te * 24) / 24
        y = 80.0 + E_SPEED * te + 0.35 * math.sin(tq * 40)
        dad.pose(_crawler(g, y, 2.4))
        S['rc'].update(g, 1.0, scuttle=1.2, speed=2.4)
        _sparks(g, y + 3.4, E_SPEED, 1.0)
        k = rig.ramp(g, T_SKIT, CUT['S10'][1])
        ox, oy, oz = rig.lerp(CAM_E['off'], CAM_E['off_end'], k)
        cy = 80.0 + E_SPEED * te
        sx, sy, sz = C.shake(g, 0.08, 13.0, 4)
        C.aim(cam, (ox + sx, cy + oy + sy, oz + sz), (0, cy + 3.6, CAM_E['tz']), lens=_punch(g, T_SKIT, CAM_E['lens'], 1.2))
        S['red'].location = (6.0, cy + 14.0, 9.0)
    if g >= T_B2 and g < T_SKIT:
        S['red'].location = (6.0, CAM_D['loc'][1] - 4, 9.0)
    S['key'].location = (cam.location.x - 7.0, cam.location.y + 2.0, 10.0)
    C.point_at(S['key'], (dad.root.location.x, dad.root.location.y + 2, 2.0))
    S['snow'].update(g, center=(cam.location.x * 0.5, cam.location.y - 10, 6), cam=cam, near=4.0)


def probes():
    d = S['dad']
    return {'dad_chest': d.chest(), 'dad_foot': d.foot('r'), 'dad_hand': d.hand('r')}
