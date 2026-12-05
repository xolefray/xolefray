"""props_gym.py - the neighbour's bench-press gag + the rich kids' toy-brick castle (owner: GYM agent).

CONTRACT (names fixed by briefs/BRIEF.md; same placement convention as props.prop / props_pt.prop)
    prop(name, m=None, pos=None, rot=(0,0,0), scale=1.0, t=0.0, **kw) -> [engine items]
        placement: a 4x4 'm' OR pos + rot (yaw, pitch, roll) [+ uniform or (sx,sy,sz) scale]. +Y up, front +Z.
        Unknown names fall through to props.prop / props_pt.prop. Importing this module also registers the
        names below in the kit's props builder table (pose['prop_r'] = {'name': 'brick', ...} works).
    PROP_NAMES = ('bench', 'barbell', 'pickup', 'day_sign', 'loose_arm', 'brick', 'brick_castle', 'drain')
    bench_rig(pos, yaw, k, t, shake=0.0) -> {'items', 'pose', 'bar', 'hooks', 'gap_point', ...}
    stand_after(pos, yaw) -> pose          flex_pose(pose, k=1.0) -> pose      arms_off(style, pose, t, slope_dir)
    GYM (landmarks, GYM['yaw']), CAMS (camera dicts {'pos','target','fov'}), POP2 = 0.16

PROPS (sizes in world units, avatar 5.2 tall; local frame: +Y up, front = +Z)
    bench       black pad on a red steel frame, pad top BENCH_TOP = 1.4, pad 1.3 wide x 3.9 long along local Z
                (head end -Z, feet end +Z) + two red rack uprights at x = +-RACK_X (3.2), z = Z_SH + 0.45 (FEET side of
                the bar line), 5.5 tall, black feet; steel J-hook cups on their -Z faces hold the bar line
                (cup floor underside CUP_Y = 3.70, seat SEAT_Y = 3.79, z = Z_SH = -0.45). No top cross bar (the trucks
                pass there). origin = ground centre under the pad. kw squash=0..1 (pad compressed by PAD_SQ 0.15).
                50 items.
    barbell     steel bar 9.6 long along local X (BAR_HALF 4.8, radius 0.13), knurl rings, thick sleeves, 2 black
                bumper plates per side (r 1.02, red rim band, steel hub) + small red plate + collars. origin = bar
                centre. kw bend=0..1: comically bowed, the ENDS droop 0.95*bend (parabola; bar_y(x, bend) = local
                height of the axis). 33 items.
    pickup      toy pickup ~11.7 long (bumpers incl.) x 4.6 wide x 4.6 tall, front +Z. kw color=(r,g,b) (RED, BLUE
                constants), wheel=deg (spin). Chunky tyres r 1.0 in arch cut-outs with black flares, cab with light-
                blue windows, hood bulge, dark grille + chrome bars, headlights (emit), chrome bumpers + blank plate,
                open bed with dark floor, red tail lights, mirrors, door seams, side stripe, under-chassis (frame
                rails, axles, tank, exhaust) for low angles. No badges. origin = ground centre. Belly (frame-rail
                bottom) BELLY_Y = 0.85, cab roof TRUCK_ROOF = 4.6 (z -0.9..2.3). 111 items.
    day_sign    kraft-cardboard sign 1.7 x 1.15 on a wooden stake (top 2.45), hand-drawn black marker "DAY 4"
                (kw text, drawn as marker strokes: characters 0-9, A, D, S, Y, space), underline, 4 tally marks,
                torn corner, staples, lean (kw lean=deg, default 4). Faces +Z. origin = ground point of the stake.
                5 items. Readable at 150 px wide.
    loose_arm   a detached avatar arm 1 x 2 x 1 (the avatar's own arm texture: skin + red wristband, fist end at -Y),
                shoulder end at +Y with a tank-top-grey band and a round skin-tone peg (r 0.3). kw style='gymbro'
                (string or style dict). origin = centre of the arm block. 4 items.
    brick       ONE 2x4 studded toy brick 0.5 x 0.18 x 0.25 (long along X), 8 studs, kw color (default yellow
                LAST_BRICK_COLOR). origin = centre. 9 items. The castle is built from bricks at CASTLE_BRICK = 2.0
                scale (1.0 x 0.36 x 0.5): the kids' LAST brick = prop('brick', scale=CASTLE_BRICK) (fits the slot).
    brick_castle  kid's castle 5.6 wide x 4.5 tall (pennants to 5.5) x 3.2 deep on a green studded baseplate: blue/
                white walls, red/yellow back corner towers with crenels + red/blue pennants, red/white front
                gatehouse (dark arched gate) crowned by a course of TWO yellow bricks: kw done=False -> the right
                one is MISSING (obvious notch, red studs of the course below showing); done=True fills it.
                One seeded RNG per brick picks its colour. origin = ground centre, front +Z (footprint x +-2.8,
                z -1.85..1.35). CASTLE_SLOT = (0.5, 4.24, 0.75) local centre of the slot. 374 items (383 done),
                cached per done (fresh dict copies returned).
    drain       kerbside storm drain: concrete surround, dark iron frame + 7 bars + cross bar over a black unlit
                pit, wet gutter streak, kerb inlet (dark slot + concrete lintel + jambs) 0.5 behind (-Z) on the kerb
                face. Place origin = grate centre at road level (x, 0, 3.5) yaw 0 (set_town kerb face z = 3.0).
                Grate 1.5 (x) x 0.9 (z). A brick dropped below y = 0 at the origin vanishes "into" it (the road
                slab hides it). 16 items.

THE BENCH GAG  bench_rig(pos, yaw, k, t, shake=0.0)
    Rig frame: origin = bench origin (ground under the pad); bench along local Z, lifter's head toward local -Z,
    feet toward +Z (avatar.lie_back convention); bar along local X over the shoulders (z = Z_SH). In the film:
    pos = GYM['bench'], yaw = GYM['yaw']['bench'] = 180 (head toward the street / camera). Returns dict:
        'items'      bench + rack + bowed barbell + RED pickup balanced crosswise on the bar crest (front toward the
                     lifter's head = the street) + BLUE pickup reversed (yaw +187, bed toward the street) on the red
                     cab roof. 305 items. NOT the lifter: items += avatar.avatar_items('gymbro', rig['pose']).
        'pose'       lifter pose: flat on his back on the pad (pivot = hip back (0,2,-0.5), pitch -90 + bridge),
                     legs angled down to the grass either side of the bench end (leg -66+bridge, splay 14), BOTH ARMS
                     STRAIGHT UP (world-vertical: arm fwd 90 + bridge), the bar runs through both fist centres
                     (x = +-1.56), head_yaw -75 (face turned toward the rig's -X side = the driveway / camera side at
                     yaw 180), face 'strain', sweat 3 (2 at k=1). Override face/mouth/sweat/look freely ('scream' +
                     world.yell for drop2). For an upside-down face from the head end set head_yaw 0, head_pitch -30.
        'bar'        world xyz of the bar centre; 'hooks' world xyz of the local -X hook seat (= world +X at yaw 180,
                     the camera-side hook in every CAM); 'hooks_lr' both; 'gap_point' / 'gap_points' midpoint of the
                     air gap under that hook (put the bar99 'DAY 4' sticker here); 'gap' current air gap (0.35 .. 0);
                     'truck_top' world xyz above the blue truck; 'face' lifter head centre.
    k = 0 STUCK: pad squashed 0.15, bow 1.0, the bar-end top sits exactly GAP = 0.35 below the hook cup underside.
    k = 1 RACKED: the lifter heaves (back bridges 10.8 deg about the hips, solved numerically once), pad springs back,
          bow relaxes to 0.6, the bar sits in the cups. Smooth in between; drop2 "almost" jerks: k 0 -> 0.25 -> 0.
    shake 0..1: tremble (bar + trucks rock, arms quiver) as a pure function of t (13 / 7.3 / 5.1 / 17 Hz).
    Frame cost in the town (town ~753 + rig 305 + lifter ~19 + sign): 1082 items, ~0.2 s at 540x960 and
    ~0.5 s at 1080x1920 (shared machine).

AFTER (S10)
    stand_after(pos, yaw) -> pose  : standing beside the racked bar on the driveway (rig local (-5.4, 0, Z_SH-2.4)
                                     -> world (24.0, 0, -2.75)), in front of the plates, facing the street turned
                                     14 deg toward CAMS['after'], face 'smug', arms relaxed.
    flex_pose(pose, k=1.0) -> pose : both rigid arms raised in a V (FLEX = (18, 118)), face 'laugh' at k=1 (unless a
                                     non-smug face is already set).
    arms_off(style, pose, t, slope_dir, fx=True) -> items
        pose = the body pose at the pop (e.g. flex_pose(stand_after(...))). t = seconds since pop 1 (s10_pop1).
        The RIGHT arm pops at t = 0, the LEFT at t = POP2 = 0.16 (s10_pop2). Body pose keys: arms_pose_keys(t)
        -> {} before 0, {'no_arm_r': True} until POP2, then {'no_arms': True}.
        Each arm leaves its shoulder exactly where the avatar drew it (pop burst + puff at the shoulder), flies up
        and slightly forward while slerping into a horizontal log, lands at ~0.55-0.65 s (dust puff) at the
        lifter's feet line, bounces once (~0.15 s), then ROLLS along slope_dir (unit xz; GYM['driveway_dir'] =
        toward the street) as a tumbling square log (centre bobs), slowing: ~1 unit of roll by t=1.4, ~2.5 by
        t=2.4, ~5 max. From GYM['lifter_stand'] both land on the driveway (x ~22.0 and ~26.1). Deterministic pure
        function of t. 4 items per arm + fx sprites (~50 items at t=0.3, 8 after t ~1.5).
        Uses props billboards: call props.set_camera(cam) once per frame first; fx=False drops the sprites.

LANDMARKS (checked by render against house, garage, path, mailbox, trees, hedges, lamp posts; see sheet_place.png)
    GYM['bench'] (18.6, 0, -5.6) yaw 180: rig origin on the neighbour's lawn between his front path (x 13.2..15.4)
              and the driveway (x 22..28). Bar line z -5.15; trucks span x 16.3..20.9, z -10.7..0.4 (3+ units up);
              plates reach x 23.4 (over the driveway edge, 2.6+ units up); house front z -12.
    'lifter_stand' (24.0, 0, -2.75) yaw 14 on the driveway.   'sign' (16.3, 0, -1.0) yaw 20 (lawn, front-left of
    the stack in bench_wide).   'driveway_top' (25, 0.07, -10.5);  'driveway_dir' (0, 0, 1) (toward the street;
    the driveway meets the sidewalk at z 0.5, the kerb at z 2.7).
    'drain' (-40.5, 0, 3.5) yaw 0 (grate in the road gutter, inlet on the kerb face); 'brick_fall' = the same point.
    'castle' (-43.4, 0.08, 1.45) yaw 0 on the hero sidewalk in front of the lavender lot;
    'kids' [(-39.7, 0.08, 1.9) yaw -25 (richkid1, right of the castle, beside the drain), (-46.9, 0.08, 1.9) yaw 20
    (richkid2, left)].  GYM['yaw'] holds the yaws ('kids' is a list).
CAMS (verified at 540x960 + 1080x1920, tests/gym/sheet_*.png)
    'bench_wide'  3/4 from the far sidewalk: whole stack + rack + lifter (face ~y 1320, near arm up to the bar) +
                  DAY 4 sign (~y 1340), blue truck top ~y 500 (through the caption band, allowed).
    'bench_gap'   between the truck and the driveway-side upright: hook cup above, bar sleeve 0.35 below it.
    'bench_face'  driveway side at face level: sideways screaming face (~600 px) under the bar + truck belly.
    'after'       S10: standing lifter (face ~y 760, ~220 px), plates/trucks behind-left, arms rolling y ~1350-1500.
    'drain'       grate + kerb inlet big, castle corner top-left.   'castle' kids flanking the castle, drain bottom.

Determinism: everything is a pure function of its inputs. The castle uses numpy default_rng([seed, i, salt]) per
brick (2 draws, unconditional); the castle list and the sign texture are cached; every call returns fresh item
dicts (callers may mutate them).
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m
import props as P
from props import _B, _place, _xf, _v, _unit, _clamp

# ----------------------------------------------------------------- palette
RED = (226, 44, 50)
BLUE = (36, 108, 232)
RACK_RED = (220, 40, 44)
RACK_RED_LO = (170, 28, 34)
PAD = (40, 40, 48)
PAD_HI = (62, 62, 72)
BLACK = (30, 30, 36)
STEEL = (178, 184, 196)
STEEL_HI = (214, 220, 230)
STEEL_LO = (120, 126, 140)
TYRE = (36, 36, 42)
HUB = (210, 214, 222)
GLASS = (150, 214, 250)
GLASS_HI = (210, 240, 255)
GRILLE = (54, 56, 66)
HEAD_L = (255, 250, 214)
TAIL_L = (255, 60, 50)
KRAFT = (206, 156, 96)
KRAFT_HI = (226, 182, 122)
KRAFT_LO = (160, 114, 64)
STAKE = (150, 98, 52)
INK = (24, 22, 26)
CONCRETE = (186, 186, 182)
IRON = (74, 78, 90)
PIT = (14, 14, 18)
BRICK_COLS = ((232, 40, 44), (255, 204, 30), (34, 112, 228), (44, 172, 72), (246, 246, 246), (255, 128, 30))
LAST_BRICK_COLOR = (255, 204, 30)
BASEPLATE = (70, 186, 90)

PROP_NAMES = ('bench', 'barbell', 'pickup', 'day_sign', 'loose_arm', 'brick', 'brick_castle', 'drain')

# ----------------------------------------------------------------- bench / bar geometry (see docstring)
BENCH_TOP = 1.4          # pad top at rest
PAD_SQ = 0.15            # pad compression at full load (k=0)
Z_SH = -0.45             # bar line / lifter shoulder line (bench local z)
RACK_X = 3.2             # uprights centre x
RACK_H = 5.5
BAR_R = 0.13
BAR_HALF = 4.8
BOW = 0.95               # end droop at bend=1
BEND0, BEND1 = 1.0, 0.6  # bow at k=0 / k=1
GAP = 0.35               # the "one inch"
CUP_T = 0.09             # hook cup floor thickness
FIST0 = 3.792            # gymbro fist centre height lying flat on the rest pad (measured from avatar.hand_matrix)
Y_C0 = FIST0 - PAD_SQ    # bar centre at k=0


def _droop(x, bend):
    return BOW * bend * (x / BAR_HALF) ** 2


CUP_Y = Y_C0 - _droop(RACK_X, BEND0) + BAR_R + GAP      # cup floor underside (bottom of the hook)
SEAT_Y = CUP_Y + CUP_T                                  # bar bottom rests here when racked
Y_C1 = SEAT_Y + BAR_R + _droop(RACK_X, BEND1)           # bar centre at k=1

BELLY_Y = 0.85           # pickup frame-rail bottom
TRUCK_ROOF = 4.6
CASTLE_BRICK = 2.0
POP2 = 0.16
FLEX = (18.0, 118.0)


def _ease(x):
    x = _clamp(x)
    return x * x * (3 - 2 * x)


def _shade(c, k):
    return tuple(int(_clamp(v * k, 0, 255)) for v in c)


def _mix(a, b, k):
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def _rng(seed, i, salt):
    return np.random.default_rng([int(seed) & 0xFFFFFFFF, int(i) & 0xFFFFFFFF, int(salt)])


def _fresh(items):
    """Shallow-copy every item dict (cached geometry stays untouched)."""
    return [dict(it) for it in items]


def _relocate(items, M):
    """Copies of cached local items placed by world matrix M."""
    out = []
    for it in items:
        d = dict(it)
        if 'm' in d:
            d['m'] = M @ d['m']
        out.append(d)
    return out


# ----------------------------------------------------------------- bench + rack
def _bench(B, t, kw):
    sq = _clamp(float(kw.get('squash', 0.0)))
    top = BENCH_TOP - PAD_SQ * sq
    z0, z1 = Z_SH - 1.5, Z_SH + 2.4        # pad extent
    zc, L = (z0 + z1) / 2, z1 - z0
    pt = 0.45 - PAD_SQ * sq                # pad thickness
    B.box((1.3, pt, L), (0, top - pt / 2, zc), PAD)
    B.box((1.18, 0.05, L - 0.2), (0, top - 0.01, zc), PAD_HI, bevel=False)        # sheen strip on top
    B.box((1.36, 0.08, L + 0.04), (0, top - pt + 0.02, zc), BLACK, bevel=False)   # piping seam
    # red steel frame: spine + two T legs (rubber feet)
    fy = BENCH_TOP - 0.45
    B.box((0.5, 0.22, L - 0.5), (0, fy - 0.11, zc), RACK_RED)
    for zz in (z0 + 0.45, z1 - 0.45):
        B.box((0.36, fy - 0.2, 0.36), (0, (fy - 0.2) / 2 + 0.15, zz), RACK_RED)
        B.box((1.7, 0.2, 0.42), (0, 0.15, zz), RACK_RED_LO)
        for sx in (-0.75, 0.75):
            B.box((0.34, 0.12, 0.5), (sx, 0.06, zz), BLACK)
    # bowed legs hint when squashed: steel brace
    B.box((0.12, 0.12, L - 1.4), (0, 0.55, zc), STEEL_LO)
    # rack uprights
    zr = Z_SH + 0.45          # uprights stand on the FEET side of the bar line; hooks face the head end (-Z)
    for sx in (-1, 1):
        x = sx * RACK_X
        B.box((0.42, RACK_H, 0.42), (x, RACK_H / 2 + 0.1, zr), RACK_RED)
        B.box((0.5, 0.16, 0.5), (x, RACK_H + 0.17, zr), BLACK)                      # cap
        B.box((0.7, 0.22, 2.4), (x, 0.11, zr), BLACK)                                # foot
        for dz in (-1.0, 1.0):
            B.box((0.78, 0.1, 0.36), (x, 0.05, zr + dz), (60, 60, 68))
        for i in range(9):                                                           # adjustment holes
            B.box((0.2, 0.12, 0.02), (x, 1.2 + 0.42 * i, zr - 0.215), (70, 18, 22), bevel=False)
        # J-hook cup: back plate on the upright, floor, front lip (bar line at z = Z_SH)
        B.box((0.46, 0.7, 0.08), (x, CUP_Y + 0.25, zr - 0.25), STEEL)
        B.box((0.46, CUP_T, 0.62), (x, CUP_Y + CUP_T / 2, Z_SH), STEEL_HI)
        B.box((0.46, 0.34, 0.09), (x, CUP_Y + 0.17, Z_SH - 0.3), STEEL)
        B.box((0.5, 0.06, 0.66), (x, CUP_Y - 0.03, Z_SH), STEEL_LO, bevel=False)      # dark underside lip
    # base cross tube under the bench (between the uprights' feet)
    B.box((2 * RACK_X, 0.16, 0.3), (0, 0.08, zr + 1.0), BLACK)


# ----------------------------------------------------------------- barbell
def bar_y(x, bend):
    """Local height of the bar axis at x (centre at 0)."""
    return -_droop(x, bend)


def _barbell(B, t, kw):
    bend = float(kw.get('bend', 0.0))
    n = 12
    xs = np.linspace(-BAR_HALF, BAR_HALF, n + 1)
    pts = [np.array([x, bar_y(x, bend), 0.0]) for x in xs]
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        d = b - a
        Lg = float(np.linalg.norm(d))
        mid = (a + b) / 2
        ang = math.degrees(math.atan2(d[1], d[0]))
        inner = abs(mid[0]) < 3.5
        r = BAR_R if inner else BAR_R * 1.55
        col = STEEL if inner else STEEL_HI
        B.cylm(r, Lg * 1.04, trans(*mid) @ rot_z(ang - 90), col, seg=12)
    # knurl marks + centre ring
    for x in (-2.3, -1.0, 0.0, 1.0, 2.3):
        y = bar_y(x, bend)
        ang = math.degrees(math.atan(-2 * BOW * bend * x / BAR_HALF ** 2))
        B.cylm(BAR_R * 1.06, 0.05, trans(x, y, 0) @ rot_z(ang - 90), STEEL_LO, seg=12)
    # plates + collars on both sleeves
    for sx in (-1, 1):
        for (xx, r, th, col) in ((3.78, 1.02, 0.34, BLACK), (4.16, 1.02, 0.34, BLACK), (4.45, 0.62, 0.18, RACK_RED)):
            x = sx * xx
            y = bar_y(x, bend)
            ang = math.degrees(math.atan(-2 * BOW * bend * x / BAR_HALF ** 2))
            M = trans(x, y, 0) @ rot_z(ang - 90)
            B._add({'kind': 'rcyl', 'radius': r, 'height': th, 'round': 0.08, 'segments': 24, 'color': col,
                    'm': B.M @ M})
            if r > 0.9:
                B.cylm(r * 1.002, th * 0.4, M, RACK_RED, seg=24)                      # red rim band
                B.cylm(0.32, th + 0.04, M, STEEL, seg=14)                             # hub
        x = sx * 3.52
        ang = math.degrees(math.atan(-2 * BOW * bend * x / BAR_HALF ** 2))
        B.cylm(0.26, 0.16, trans(x, bar_y(x, bend), 0) @ rot_z(ang - 90), STEEL_LO, seg=14)   # collar


# ----------------------------------------------------------------- pickup truck
def _wheel(B, x, z, wheel, sx):
    M = trans(x, 1.0, z) @ rot_x(-wheel) @ rot_z(90)
    B._add({'kind': 'rcyl', 'radius': 1.0, 'height': 0.82, 'round': 0.22, 'segments': 22, 'color': TYRE,
            'm': B.M @ M})
    B.cylm(0.56, 0.86, M, HUB, seg=16)
    B.cylm(0.24, 0.9, M, STEEL_LO, seg=10)
    for i in range(5):                                       # lug dots (spin with the wheel)
        a = 2 * math.pi * i / 5
        B.cylm(0.06, 0.9, M @ trans(0.36 * math.cos(a), 0, 0.36 * math.sin(a)), (150, 154, 166), seg=6)
    B.cylm(1.002, 0.5, M, (52, 52, 60), seg=22)                 # tread band (darker centre ring)


def _pickup(B, t, kw):
    col = tuple(kw.get('color', RED))
    hi = _mix(col, (255, 255, 255), 0.25)
    lo = _shade(col, 0.72)
    wheel = float(kw.get('wheel', 0.0))
    W = 2.25
    zf, zr = 3.45, -3.3                  # axle z
    # under-chassis (rests on the bar): frame rails, axles, tank, exhaust
    for sx in (-0.75, 0.75):
        B.box((0.36, 0.34, 9.8), (sx, BELLY_Y + 0.17, 0.0), (44, 44, 52))
    for z in (zf, zr):
        B.cyl(0.16, 3.6, (0, 1.0, z), (60, 60, 70), rot=(0, 0, 90), seg=8)
        B.box((1.2, 0.42, 0.5), (0, 1.0, z), (52, 52, 60))
    B.box((1.0, 0.4, 1.3), (-1.1, 1.0, -1.4), (90, 92, 104))                         # fuel tank
    B.cyl(0.1, 4.0, (0.9, 0.95, -3.0), (110, 112, 120), rot=(0, 90, 0), seg=8)        # exhaust
    B.box((3.9, 0.12, 10.4), (0, 1.12, 0.0), _shade(col, 0.45), bevel=False)          # floor pan
    # wheels
    for z in (zf, zr):
        for sx in (-1, 1):
            _wheel(B, sx * 1.86, z, wheel, sx)
    # lower body: side sills + panels between/outside the wheel arches
    arch = 1.22
    segs = [(zr + arch, zf - arch), (zf + arch, 5.45), (-5.45, zr - arch)]
    for (a, b) in segs:
        B.box((2 * W, 1.6, b - a), (0, 1.2 + 0.8, (a + b) / 2), col)
    for z in (zf, zr):                                       # over-arch panels + black fender flares
        B.box((2 * W, 0.7, 2 * arch), (0, 2.45, z), col)
        B.box((2 * W + 0.12, 0.16, 2 * arch + 0.2), (0, 2.12, z), BLACK)
        for sx in (-1, 1):
            B.box((0.12, 0.95, 0.22), (sx * (W + 0.0), 1.62, z + arch + 0.02), BLACK)
            B.box((0.12, 0.95, 0.22), (sx * (W + 0.0), 1.62, z - arch - 0.02), BLACK)
            B.box((0.06, 1.2, 2 * arch - 0.1), (sx * 1.42, 1.65, z), (30, 30, 36), bevel=False)   # wheel well
    # stripe along the sides (toy decal)
    B.box((2 * W + 0.04, 0.22, 3.6), (0, 2.42, 0.6), hi, bevel=False)
    # hood
    B.box((2 * W - 0.1, 0.5, 3.1), (0, 2.95, 3.85), col)
    B.box((1.6, 0.12, 2.4), (0, 3.22, 3.7), hi)                                       # hood bulge
    # cab
    cz0, cz1 = -0.9, 2.3
    B.box((2 * W - 0.2, 1.45, cz1 - cz0), (0, 2.7 + 0.72, (cz0 + cz1) / 2), col)
    B.box((2 * W - 0.2, 0.3, cz1 - cz0), (0, TRUCK_ROOF - 0.15, (cz0 + cz1) / 2), col)       # roof (flush)
    B.box((2 * W - 0.7, 0.06, cz1 - cz0 - 0.7), (0, TRUCK_ROOF, (cz0 + cz1) / 2), hi, bevel=False)
    # windows: windshield (+Z), rear (-Z), two per side
    B.box((2 * W - 0.6, 1.0, 0.06), (0, 3.62, cz1 + 0.01), GLASS, emit=0.08)
    B.box((0.5, 0.75, 0.07), (-0.9, 3.7, cz1 + 0.03), GLASS_HI, rot=(0, 0, 25), emit=0.2, bevel=False)
    B.box((2 * W - 0.8, 0.8, 0.06), (0, 3.7, cz0 - 0.01), GLASS, emit=0.08)
    for sx in (-1, 1):
        B.box((0.06, 0.95, 1.35), (sx * (W - 0.09), 3.65, 1.45), GLASS, emit=0.08)
        B.box((0.06, 0.95, 1.2), (sx * (W - 0.09), 3.65, -0.1), GLASS, emit=0.08)
        B.box((0.08, 0.95, 0.14), (sx * (W - 0.07), 3.65, 0.67), lo)                  # pillar
        # door seam + handle
        B.box((0.05, 1.5, 0.05), (sx * (W + 0.01), 2.1, 2.25), lo, bevel=False)
        B.box((0.05, 1.5, 0.05), (sx * (W + 0.01), 2.1, -0.85), lo, bevel=False)
        B.box((0.08, 0.1, 0.4), (sx * (W + 0.03), 2.65, 0.5), STEEL_HI)
        # mirror
        B.box((0.36, 0.1, 0.12), (sx * (W + 0.12), 3.2, 2.15), BLACK)
        B.box((0.16, 0.42, 0.5), (sx * (W + 0.34), 3.3, 2.15), BLACK)
    # front: grille, headlights, bumper
    B.box((2.4, 0.9, 0.12), (0, 2.3, 5.47), GRILLE)
    for i in range(3):
        B.box((2.3, 0.08, 0.06), (0, 2.02 + 0.28 * i, 5.55), STEEL_HI, bevel=False)
    for sx in (-1, 1):
        B.box((0.7, 0.55, 0.12), (sx * 1.6, 2.4, 5.47), HEAD_L, emit=0.6)
        B.box((0.5, 0.18, 0.12), (sx * 1.6, 1.95, 5.47), (255, 170, 40), emit=0.4)
    B.box((2 * W + 0.3, 0.55, 0.45), (0, 1.35, 5.6), STEEL_HI)
    B.box((1.2, 0.3, 0.1), (0, 1.35, 5.84), (60, 60, 70), bevel=False)                # plate (blank)
    # bed: walls, floor, tailgate, rails
    bz0, bz1 = -5.45, -1.0
    B.box((2 * W - 0.5, 0.1, bz1 - bz0 - 0.3), (0, 1.95, (bz0 + bz1) / 2), (60, 60, 70), bevel=False)
    for sx in (-1, 1):
        B.box((0.32, 0.65, bz1 - bz0), (sx * (W - 0.16), 2.95, (bz0 + bz1) / 2), col)
        B.box((0.38, 0.1, bz1 - bz0 + 0.04), (sx * (W - 0.16), 3.3, (bz0 + bz1) / 2), BLACK, bevel=False)
    B.box((2 * W, 0.65, 0.3), (0, 2.95, bz1 + 0.05), col)
    B.box((2 * W, 1.95, 0.32), (0, 2.25, bz0 + 0.16), col)                           # tailgate
    B.box((1.4, 0.12, 0.06), (0, 2.75, bz0 - 0.01), STEEL_HI)                         # tailgate handle
    for sx in (-1, 1):
        B.box((0.36, 0.7, 0.12), (sx * 1.88, 2.55, bz0 - 0.02), TAIL_L, emit=0.35)
    B.box((2 * W + 0.2, 0.45, 0.42), (0, 1.3, bz0 - 0.15), STEEL_HI)
    # under-body sills (dark) so the belly reads from below
    B.box((2 * W - 0.1, 0.1, 10.6), (0, 1.17, 0.0), _shade(col, 0.5), bevel=False)


# ----------------------------------------------------------------- DAY 4 sign (marker strokes)
_GLYPH = {   # unit box 0..1 x 0..1 (y down); lists of polylines
    'D': [[(0.1, 0.0), (0.1, 1.0)], [(0.1, 0.0), (0.5, 0.02), (0.85, 0.25), (0.9, 0.5), (0.82, 0.78),
                                      (0.5, 0.98), (0.1, 1.0)]],
    'A': [[(0.05, 1.0), (0.48, 0.0), (0.92, 1.0)], [(0.22, 0.62), (0.76, 0.62)]],
    'Y': [[(0.05, 0.0), (0.5, 0.5), (0.95, 0.0)], [(0.5, 0.5), (0.5, 1.0)]],
    '4': [[(0.68, 1.0), (0.66, 0.0), (0.05, 0.7), (0.98, 0.7)]],
    '1': [[(0.3, 0.2), (0.6, 0.0), (0.6, 1.0)]],
    '2': [[(0.1, 0.25), (0.35, 0.02), (0.7, 0.05), (0.85, 0.3), (0.1, 1.0), (0.92, 1.0)]],
    '3': [[(0.1, 0.1), (0.5, 0.0), (0.85, 0.2), (0.5, 0.48), (0.88, 0.72), (0.5, 1.0), (0.08, 0.9)]],
    '5': [[(0.88, 0.0), (0.2, 0.0), (0.12, 0.45), (0.6, 0.4), (0.9, 0.7), (0.55, 1.0), (0.1, 0.92)]],
    '6': [[(0.8, 0.05), (0.3, 0.2), (0.12, 0.7), (0.4, 1.0), (0.82, 0.8), (0.6, 0.5), (0.15, 0.65)]],
    '7': [[(0.05, 0.0), (0.95, 0.0), (0.35, 1.0)]],
    '8': [[(0.5, 0.48), (0.15, 0.25), (0.5, 0.0), (0.85, 0.25), (0.5, 0.48), (0.12, 0.75), (0.5, 1.0),
           (0.88, 0.75), (0.5, 0.48)]],
    '9': [[(0.85, 0.35), (0.5, 0.5), (0.15, 0.3), (0.5, 0.0), (0.85, 0.3), (0.75, 1.0)]],
    '0': [[(0.5, 0.0), (0.12, 0.3), (0.12, 0.7), (0.5, 1.0), (0.88, 0.7), (0.88, 0.3), (0.5, 0.0)]],
    'S': [[(0.88, 0.12), (0.5, 0.0), (0.12, 0.22), (0.5, 0.5), (0.88, 0.78), (0.5, 1.0), (0.1, 0.88)]],
}
_TEX = {}


def _marker(d, pts, w, col=INK):
    pts = [(float(x), float(y)) for x, y in pts]
    d.line(pts, fill=col, width=int(w), joint='curve')
    r = w / 2.0
    for (x, y) in (pts[0], pts[-1]):
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)


def _sign_img(text):
    key = ('gym_sign', text)
    im = _TEX.get(key)
    if im is not None:
        return im
    Wp, Hp = 512, 346
    im = Image.new('RGBA', (Wp, Hp), KRAFT + (255,))
    d = ImageDraw.Draw(im)
    rng = _rng(4, 0, 77)
    for i in range(0, Wp, 9):                                # corrugation streaks
        d.line([(i, 0), (i, Hp)], fill=KRAFT_HI + (60,) if (i // 9) % 2 else KRAFT_LO + (40,), width=3)
    for _ in range(14):                                      # scuffs / stains
        x, y, r = rng.uniform(0, Wp), rng.uniform(0, Hp), rng.uniform(6, 26)
        d.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=KRAFT_LO + (40,))
    d.rectangle([0, 0, Wp - 1, Hp - 1], outline=KRAFT_LO + (255,), width=8)
    d.polygon([(Wp - 80, 0), (Wp, 0), (Wp, 60)], fill=(0, 0, 0, 0))        # torn corner
    d.line([(Wp - 80, 0), (Wp, 60)], fill=KRAFT_LO + (255,), width=6)
    # text, hand-drawn marker strokes, slight baseline wobble
    chars = [c for c in str(text).upper() if c == ' ' or c in _GLYPH]
    cw, ch, gap = 92, 150, 24
    widths = [0.45 * cw if c == ' ' else cw for c in chars]
    total = sum(widths) + gap * (len(chars) - 1)
    sc = min(1.0, (Wp - 60) / max(total, 1))
    x = (Wp - total * sc) / 2
    y0 = 52
    for i, c in enumerate(chars):
        w = widths[i] * sc
        if c != ' ':
            dy = (i % 2) * 8 - 4
            rot = (-4 + 3 * (i % 3)) * math.pi / 180
            for line in _GLYPH[c]:
                q = []
                for (u, v) in line:
                    px, py = (u - 0.5) * w, (v - 0.5) * ch * sc
                    qx = px * math.cos(rot) - py * math.sin(rot)
                    qy = px * math.sin(rot) + py * math.cos(rot)
                    q.append((x + w / 2 + qx, y0 + ch * sc / 2 + qy + dy))
                _marker(d, q, 26 * sc + 4)
        x += w + gap * sc
    # underline + tally marks
    _marker(d, [(70, 236), (250, 244), (440, 232)], 10)
    for i in range(4):
        _marker(d, [(64 + 26 * i, 268), (60 + 26 * i, 322)], 9)
    _marker(d, [(50, 312), (172, 278)], 8)
    _TEX[key] = im
    return im


def _day_sign(B, t, kw):
    text = kw.get('text', 'DAY 4')
    lean = float(kw.get('lean', 4.0))
    S = B.sub(rot_z(lean))
    S.box((0.13, 2.45, 0.11), (0, 1.22, -0.05), STAKE)
    S.box((0.13, 0.5, 0.11), (0, -0.2, -0.05), _shade(STAKE, 0.8))
    img = _sign_img(text)
    S.box((1.7, 1.15, 0.06), (0, 1.85, 0.03), KRAFT,
          tex={'front': img}, tex_key=('gym_sign', text))
    S.box((0.08, 0.08, 0.03), (-0.55, 2.3, 0.08), (200, 200, 210))                  # staples
    S.box((0.08, 0.08, 0.03), (0.0, 1.38, 0.08), (200, 200, 210))


# ----------------------------------------------------------------- loose arm
def _style(style):
    import avatar as A
    return A._style(style)


def _loose_arm(B, t, kw):
    import avatar as A
    st = _style(kw.get('style', 'gymbro'))
    tex = A._texture(st, 'arm', (1, 2, 1), st.get('arm_pat', []), hand=True)
    B._add(A._box(trans(0, 0, 0), (1, 2, 1), st['sleeve'], tex=tex))
    B.items[-1]['m'] = B.M @ B.items[-1]['m']
    shirt = st.get('shirt', (168, 172, 182))
    B.box((1.05, 0.2, 1.05), (0, 0.9, 0), shirt)                                     # tank-top strap hint
    skin = st.get('skin', A.SKIN)
    B.cyl(0.3, 0.3, (0, 1.12, 0), _shade(skin, 0.9), seg=16)                         # round shoulder peg
    B.cyl(0.33, 0.06, (0, 1.27, 0), _shade(skin, 0.8), seg=16)


# ----------------------------------------------------------------- toy bricks
def _brick_local(B, col, studs=True, s=1.0):
    Lx, Hy, Dz = 0.5 * s, 0.18 * s, 0.25 * s
    B.box((Lx, Hy, Dz), (0, 0, 0), col)
    if studs:
        hi = _mix(col, (255, 255, 255), 0.12)
        for i in range(4):
            for j in range(2):
                B.cyl(0.04 * s, 0.05 * s, ((i - 1.5) * 0.125 * s, Hy / 2 + 0.024 * s, (j - 0.5) * 0.125 * s), hi, seg=10)


def _brick(B, t, kw):
    _brick_local(B, tuple(kw.get('color', LAST_BRICK_COLOR)))


_CASTLE = {}
CB_L, CB_H, CB_D = 0.5 * CASTLE_BRICK, 0.18 * CASTLE_BRICK, 0.25 * CASTLE_BRICK    # 1.0 x 0.36 x 0.5
CASTLE_SLOT = (0.5, 4.24, 0.75)        # local centre of the empty slot (top course, front-right)


def _castle_build(done):
    """Local items (origin ground centre, front +Z). No overlapping bricks: towers sit at the back corners,
    walls between them; front gatehouse tower 2 wide x 1 deep, 12 courses + a crenel course of 2 front bricks
    (the right one is the slot)."""
    global CASTLE_SLOT
    out = []
    B = _B(np.eye(4), out)
    idx = [0]
    RED_, YEL_, BLU_, GRN_, WHT_, ORG_ = BRICK_COLS

    def brick(x, c, z, pal, along='x', half=False, studs=False, col=None):
        i = idx[0]
        idx[0] += 1
        r = _rng(9, i, 31).random(2)
        cc = col or pal[int(r[0] * len(pal)) % len(pal)]
        rot = (0, 0, 0) if along == 'x' else (90, 0, 0)
        y = y0 + c * CB_H
        S = B.sub(mat_trs((x, y + CB_H / 2, z), rot) @ (scale_m(0.5, 1, 1) if half else np.eye(4)))
        _brick_local(S, cc, studs=studs, s=CASTLE_BRICK)

    y0 = 0.1
    B.box((5.6, 0.1, 3.2), (0, 0.05, -0.25), BASEPLATE)
    for i in range(11):
        for j in (0, 6):
            B.cyl(0.07, 0.06, (-2.5 + 0.5 * i, 0.13, -1.75 + 0.5 * j), _shade(BASEPLATE, 1.1), seg=8)
    wall = (BLU_, BLU_, WHT_)
    tower = (RED_, RED_, YEL_)
    gate = (RED_, WHT_)
    # back wall x -1.5..1.5, z -1.0 (span -1.25..-0.75), 7 courses + 2 crenels
    for c in range(7):
        top = c == 6
        if c % 2 == 0:
            for x in (-1.0, 0.0, 1.0):
                brick(x, c, -1.0, wall, studs=top)
        else:
            for x in (-0.5, 0.5):
                brick(x, c, -1.0, wall)
            for x in (-1.25, 1.25):
                brick(x, c, -1.0, wall, half=True)
    for x in (-1.0, 1.0):
        brick(x, 7, -1.0, wall, studs=True)
    # back corner towers x +-2.0 (1.5..2.5), z -1.0 (-1.5..-0.5), 10 courses + 2 crenel halves + pennant
    for sx in (-1, 1):
        cx = sx * 2.0
        for c in range(10):
            top = c == 9
            if c % 2 == 0:
                for z in (-1.25, -0.75):
                    brick(cx, c, z, tower, studs=top)
            else:
                for dx in (-0.25, 0.25):
                    brick(cx + dx, c, -1.0, tower, along='z', studs=top)
        for dx in (-0.25, 0.25):
            brick(cx + dx, 10, -1.25 if dx < 0 else -0.75, tower, along='z', half=True, studs=True)
        fy = y0 + 11 * CB_H
        B.cyl(0.05, 1.4, (cx, fy + 0.7, -1.0), (240, 240, 240), seg=6)
        B.tri((cx, fy + 1.35, -1.0), (cx + 0.75 * sx, fy + 1.15, -1.0), (cx, fy + 0.92, -1.0),
              RED_ if sx > 0 else BLU_, unlit=False, cast=False)
        B.box((0.16, 0.5, 0.04), (cx, y0 + 2.6, -0.48), (30, 24, 30), bevel=False)        # window slit
    # side walls x +-2.0, z -0.5..0.5, 5 courses
    for sx in (-1, 1):
        for c in range(5):
            if c % 2 == 0:
                brick(sx * 2.0, c, 0.0, wall, along='z', studs=(c == 4))
            else:
                for z in (-0.25, 0.25):
                    brick(sx * 2.0, c, z, wall, along='z', half=True, studs=(c == 4))
    # front wall stubs x +-1..+-2.5 at z 0.75, 4 courses
    for sx in (-1, 1):
        for c in range(4):
            top = c == 3
            if c % 2 == 0:
                brick(sx * 1.5, c, 0.75, wall, studs=top)
                brick(sx * 2.25, c, 0.75, wall, half=True, studs=top)
            else:
                brick(sx * 1.25, c, 0.75, wall, half=True, studs=top)
                brick(sx * 2.0, c, 0.75, wall, studs=top)
    # gatehouse: front layer z 0.75, back layer z 0.25, x -1..1, 11 full courses + crenel course
    nfull = 11
    for c in range(nfull):
        top = c == nfull - 1
        if c % 2 == 0:
            for x in (-0.5, 0.5):
                brick(x, c, 0.75, gate, studs=top)
        else:
            brick(0.0, c, 0.75, gate, studs=top)
            for x in (-0.75, 0.75):
                brick(x, c, 0.75, gate, half=True, studs=top)
        for x in (-0.5, 0.5):
            brick(x, c, 0.25, gate, studs=top)
    brick(-0.5, nfull, 0.75, gate, studs=True, col=LAST_BRICK_COLOR)
    if done:
        brick(0.5, nfull, 0.75, gate, studs=True, col=LAST_BRICK_COLOR)
    CASTLE_SLOT = (0.5, y0 + nfull * CB_H + CB_H / 2, 0.75)
    # gate: dark arch on the front face + plank line
    B.box((0.8, 1.15, 0.06), (0, y0 + 0.575, 1.02), (54, 34, 24))
    B.cyl(0.4, 0.06, (0, y0 + 1.15, 1.02), (54, 34, 24), rot=(0, 90, 0), seg=16)
    B.box((0.9, 0.06, 0.02), (0, y0 + 0.5, 1.06), (110, 70, 40), bevel=False)
    return out


def _brick_castle(B, t, kw):
    done = bool(kw.get('done', False))
    if done not in _CASTLE:
        _CASTLE[done] = _castle_build(done)
    B.items.extend(_relocate(_CASTLE[done], B.M))


# ----------------------------------------------------------------- storm drain
def _drain(B, t, kw):
    gw, gd = 1.5, 0.9
    B.box((gw + 0.4, 0.03, gd + 0.3), (0, 0.012, -0.05), CONCRETE, bevel=False, cast=False)
    B.box((gw + 1.4, 0.006, 0.9), (0, 0.004, -0.12), (78, 84, 98), bevel=False, cast=False)   # wet gutter
    B.box((gw, 0.05, gd), (0, 0.03, 0), IRON)
    B.box((gw - 0.2, 0.052, gd - 0.18), (0, 0.032, 0), PIT, unlit=True, bevel=False)
    nb = 7
    for i in range(nb):
        x = -gw / 2 + 0.1 + (gw - 0.2) * (i + 0.5) / nb
        B.box((0.085, 0.05, gd - 0.16), (x, 0.045, 0), (96, 100, 114), bevel=False)
    B.box((gw - 0.2, 0.05, 0.08), (0, 0.045, 0.0), (96, 100, 114), bevel=False)        # cross bar
    # kerb inlet on the kerb face 0.5 behind (-Z): dark opening + concrete lintel + side jambs
    kz = -0.5
    B.box((gw + 0.2, 0.14, 0.06), (0, 0.09, kz + 0.02), PIT, unlit=True, bevel=False)
    B.box((gw + 0.6, 0.08, 0.36), (0, 0.24, kz - 0.12), (226, 224, 218), bevel=False)
    for sx in (-1, 1):
        B.box((0.2, 0.24, 0.32), (sx * (gw / 2 + 0.2), 0.12, kz - 0.12), (226, 224, 218), bevel=False)


_BUILDERS = {'bench': _bench, 'barbell': _barbell, 'pickup': _pickup, 'day_sign': _day_sign,
             'loose_arm': _loose_arm, 'brick': _brick, 'brick_castle': _brick_castle, 'drain': _drain}
assert set(_BUILDERS) == set(PROP_NAMES)


def prop(name, m=None, pos=None, rot=(0, 0, 0), scale=1.0, t=0.0, **kw):
    """Items for prop `name` (see module docstring), placed by 4x4 m or pos/rot(yaw,pitch,roll), scaled."""
    if name not in _BUILDERS:
        try:
            import props_pt as PT
            if name in PT.PROP_NAMES:
                return PT.prop(name, m=m, pos=pos, rot=rot, scale=scale, t=t, **kw)
        except ImportError:
            pass
        return P.prop(name, m=m, pos=pos, rot=rot, scale=scale, t=t, **kw)
    B = _B(_place(m, pos, rot, scale))
    _BUILDERS[name](B, float(t), kw)
    return B.items


for _n, _f in _BUILDERS.items():
    P._BUILDERS.setdefault(_n, _f)


# ----------------------------------------------------------------- the rig
_SOLVE = {}


def _lift_pose(M_root, k, shake=0.0, t=0.0):
    """Lifter pose in rig-local coordinates for progress k (bridge angle a solves the racked height)."""
    a = _bridge(k)
    sq = 1.0 - _ease(k)
    pad = BENCH_TOP - PAD_SQ * sq
    tr = shake * 1.4 * math.sin(2 * math.pi * 17.0 * t)
    p = {'pos': (0.0, pad, Z_SH + 2.0 * 1.04), 'yaw': 0.0, 'pitch': -90.0 + a, 'pivot': (0.0, 2.0, -0.5),
         'arm_l': (90.0 + a, tr), 'arm_r': (90.0 + a, -tr), 'leg_l': (-66.0 + a, 14.0), 'leg_r': (-66.0 + a, 14.0),
         'head_yaw': -75.0, 'face': 'strain', 'sweat': 3 if k < 0.95 else 2, 'ground': False}
    return p


def _fist_local(p, side='r'):
    import avatar as A
    return A.hand_matrix('gymbro', p, side)[:3, 3]


def _bridge(k):
    """Bridge angle (deg) at progress k: 0 at k=0, solved so the bar seats in the cups at k=1."""
    if 'a1' not in _SOLVE:
        lo, hi = 0.0, 25.0
        for _ in range(40):
            mid = (lo + hi) / 2
            p = {'pos': (0.0, BENCH_TOP, Z_SH + 2.08), 'pitch': -90.0 + mid, 'pivot': (0.0, 2.0, -0.5),
                 'arm_r': (90.0 + mid, 0.0), 'arm_l': (90.0 + mid, 0.0), 'leg_l': -66, 'leg_r': -66}
            y = _fist_local(p)[1]
            if y < Y_C1:
                lo = mid
            else:
                hi = mid
        _SOLVE['a1'] = (lo + hi) / 2
    return _SOLVE['a1'] * _ease(k)


def bench_rig(pos, yaw, k, t, shake=0.0):
    """The whole bench-press gag (see module docstring). Lifter not included: use rig['pose']."""
    k = _clamp(float(k))
    t = float(t)
    shake = float(shake)
    Mw = mat_trs(tuple(pos), (float(yaw), 0, 0))
    p = _lift_pose(None, k, shake, t)
    # keep the fists on the bar line z = Z_SH (bridge arcs the shoulders toward the hips)
    f = _fist_local(p)
    p['pos'] = (p['pos'][0], p['pos'][1], p['pos'][2] + (Z_SH - f[2]))
    fr, fl = _fist_local(p, 'r'), _fist_local(p, 'l')
    yc = float((fr[1] + fl[1]) / 2)
    bend = BEND0 + (BEND1 - BEND0) * _ease(k)
    # tremble
    w1 = math.sin(2 * math.pi * 13.0 * t)
    w2 = math.sin(2 * math.pi * 7.3 * t + 1.1)
    w3 = math.sin(2 * math.pi * 5.1 * t + 2.3)
    dy = shake * 0.035 * w1
    yc_s = yc + dy
    items = []
    items += prop('bench', m=Mw, squash=1.0 - _ease(k))
    items += prop('barbell', m=Mw @ trans(0, yc_s, Z_SH) @ rot_z(shake * 0.8 * w2), bend=bend)
    red_y = yc_s + BAR_R - BELLY_Y
    Mred = Mw @ trans(0, red_y, Z_SH) @ rot_y(180.0) @ rot_z(shake * 1.2 * w2) @ rot_x(shake * 0.7 * w3)
    items += prop('pickup', m=Mred, color=RED)
    Mblue = Mred @ trans(0.12, TRUCK_ROOF + 0.02 - BELLY_Y + 0.12, 0.2) @ rot_y(187.0) @ \
        rot_z(-shake * 1.8 * w3 + 1.2) @ rot_x(shake * 1.0 * w1)
    items += prop('pickup', m=Mblue, color=BLUE)
    # world pose
    wp = dict(p)
    wp['pos'] = tuple(_xf(Mw, p['pos']))
    wp['yaw'] = float(yaw)
    gap = (CUP_Y - (yc + bar_y(RACK_X, bend) + BAR_R))
    hooks = [tuple(_xf(Mw, (sx * RACK_X, SEAT_Y, Z_SH))) for sx in (-1, 1)]
    gaps = [tuple(_xf(Mw, (sx * RACK_X, CUP_Y - max(gap, 0.0) / 2, Z_SH))) for sx in (-1, 1)]
    import avatar as A
    return {'items': items, 'pose': wp, 'bar': tuple(_xf(Mw, (0, yc_s, Z_SH))), 'hooks': hooks[0],
            'hooks_lr': hooks, 'gap_point': gaps[0], 'gap_points': gaps, 'gap': max(gap, 0.0),
            'truck_top': tuple(_xf(Mblue, (0, TRUCK_ROOF + 0.3, 0))),
            'face': tuple(A.head_center('gymbro', wp))}


def stand_after(pos, yaw):
    """Lifter standing beside the racked bar on the +X (driveway) side, in front of the plates, facing the
    street turned 12 deg toward a camera on the +X side."""
    Mw = mat_trs(tuple(pos), (float(yaw), 0, 0))
    q = _xf(Mw, (-5.4, 0.0, Z_SH - 2.4))
    return {'pos': (float(q[0]), float(pos[1]), float(q[2])), 'yaw': (float(yaw) + 194.0) % 360.0, 'face': 'smug',
            'arm_l': (0.0, 6.0), 'arm_r': (0.0, 6.0)}


def flex_pose(pose, k=1.0):
    """Both rigid arms raised in a V (double flex). k 0..1 blends from the given arm angles."""
    q = dict(pose or {})
    k = _ease(k)
    for side in ('l', 'r'):
        a0 = q.get('arm_' + side, (0.0, 0.0))
        a0 = a0 if isinstance(a0, (tuple, list)) else (float(a0), 0.0)
        q['arm_' + side] = (a0[0] + (FLEX[0] - a0[0]) * k, a0[1] + (FLEX[1] - a0[1]) * k)
    if k >= 0.99:
        q['face'] = q.get('face', 'laugh') if q.get('face') not in (None, 'smug') else 'laugh'
    return q


def arms_pose_keys(t):
    """Body pose keys for the lifter at t seconds after pop 1."""
    if t < 0:
        return {}
    return {'no_arm_r': True} if t < POP2 else {'no_arms': True}


# ----------------------------------------------------------------- arms_off
def _rot_axis(n, ang):
    n = _unit(n)
    c, s = math.cos(ang), math.sin(ang)
    x, y, z = n
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                     [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def _quat(R):
    m = R
    tr = m[0, 0] + m[1, 1] + m[2, 2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        q = np.array([0.25 * s, (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s])
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2
        q = np.array([(m[2, 1] - m[1, 2]) / s, 0.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s])
    elif m[1, 1] > m[2, 2]:
        s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2
        q = np.array([(m[0, 2] - m[2, 0]) / s, (m[0, 1] + m[1, 0]) / s, 0.25 * s, (m[1, 2] + m[2, 1]) / s])
    else:
        s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2
        q = np.array([(m[1, 0] - m[0, 1]) / s, (m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, 0.25 * s])
    return q / np.linalg.norm(q)


def _qmat(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _slerp(R0, R1, u):
    q0, q1 = _quat(R0), _quat(R1)
    d = float(np.dot(q0, q1))
    if d < 0:
        q1, d = -q1, -d
    if d > 0.9995:
        q = q0 + (q1 - q0) * u
    else:
        th = math.acos(d)
        q = (math.sin((1 - u) * th) * q0 + math.sin(u * th) * q1) / math.sin(th)
    return _qmat(q / np.linalg.norm(q))


G_ARM = 34.0


def _arm_track(c0, R0, s, side, body_x, d, ground, tau):
    """World 4x4 (rigid, origin = arm centre) of one loose arm tau seconds after its pop, + event times."""
    up = np.array([0.0, 1.0, 0.0])
    out = body_x * (1.0 if side == 'r' else -1.0)
    out = _unit(np.array([out[0], 0.0, out[2]]))
    vh = out * (-0.3 if side == 'r' else -0.6) + d * (1.9 if side == 'r' else 1.6)
    vy = 6.2 if side == 'r' else 5.6
    half = 0.5 * s
    n = _unit(np.cross(up, d))                     # roll axis (rolling forward along d)
    # rolling frame F0: long axis (Y) along +-n (whichever is closer to the arm's current Y), front (Z) up
    yax = n if np.dot(R0[:, 1], n) >= 0 else -n
    F0 = np.column_stack([np.cross(yax, up), yax, up])
    r_eff = 0.56 * s
    # first landing: y0 + vy t - g/2 t^2 = ground + half
    y0 = c0[1]
    disc = vy * vy + 2 * G_ARM * (y0 - ground - half)
    t1 = (vy + math.sqrt(max(disc, 0.0))) / G_ARM
    v_d = float(np.dot(vh, d))
    v_l = vh - d * v_d
    spin = 2.0 * 2 * math.pi * (1.0 if side == 'r' else 0.85)
    vy1 = vy - G_ARM * t1
    vb = -vy1 * 0.32                                # bounce
    t2 = t1 + 2 * vb / G_ARM
    v_roll = 2.8 if side == 'r' else 2.4
    T = 1.8

    def s_along(tt):                               # distance along d after the first landing
        if tt <= 0:
            return 0.0
        return v_roll * T * (1 - math.exp(-tt / T))

    def phi(tt):
        if tt <= t1:
            return spin * tt
        return spin * t1 + s_along(tt - t1) / r_eff

    def h(ph):
        a = ph % (math.pi / 2)
        return half * (abs(math.cos(a)) + abs(math.sin(a)))

    ph = phi(tau)
    Rr = _rot_axis(n, ph) @ F0
    if tau <= t1:
        u = _ease(tau / t1) if t1 > 1e-6 else 1.0
        R = _slerp(R0, _rot_axis(n, ph) @ F0, u)
        y = y0 + vy * tau - 0.5 * G_ARM * tau * tau + (h(phi(t1)) - half) * (tau / t1) ** 2
        c = np.array([c0[0], 0.0, c0[2]]) + vh * tau
        c[1] = y
    else:
        R = Rr
        tt = tau - t1
        base = np.array([c0[0], 0.0, c0[2]]) + vh * t1
        lat = v_l * 0.12 * (1 - math.exp(-tt / 0.12))
        c = base + d * s_along(tt) + lat
        hop = 0.0
        if tau < t2:
            u = tau - t1
            hop = vb * u - 0.5 * G_ARM * u * u
        c[1] = ground + h(ph) + max(hop, 0.0)
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = c
    return M, t1, t2


def arms_off(style, pose, t, slope_dir, fx=True):
    """Two loose arms popping off (r at t=0, l at t=POP2), bouncing once and rolling along slope_dir."""
    import avatar as A
    t = float(t)
    if t < 0:
        return []
    st, p = A._resolve(style, pose)
    s = p['_s']
    d = np.array([float(slope_dir[0]), 0.0, float(slope_dir[-1])])
    d = _unit(d)
    ground = float(p['pos'][1])
    root = A._root(p)
    body_x = _unit(root[:3, 0])
    items = []
    for side, t0 in (('r', 0.0), ('l', POP2)):
        tau = t - t0
        if tau < 0:
            continue
        Ma = A._arm_base(p, side) @ trans(0, -1.0, 0)
        R0 = A._rigid(Ma)[:3, :3]
        c0 = Ma[:3, 3].copy()
        M, t1, t2 = _arm_track(c0, R0, s, side, body_x, d, ground, tau)
        items += prop('loose_arm', m=M @ scale_m(s), style=style)
        sh = _xf(Ma, (0, 1.0, 0))
        if fx and tau < 0.6:
            items += P.burst(tuple(sh), tau, n=10, color=(255, 250, 220), speed=5.0)
            items += P.puff(tuple(sh), 1.3, tau)
        if fx and t1 <= tau < t1 + 0.9:
            q = M[:3, 3]
            items += P.puff((float(q[0]), ground + 0.25, float(q[2])), 1.4, tau - t1, color=(214, 204, 180))
    return items


# ----------------------------------------------------------------- landmarks + cameras
GYM = {
    'bench': (18.6, 0.0, -5.6),
    'sign': (16.3, 0.0, -1.0),
    'driveway_top': (25.0, 0.07, -10.5),
    'driveway_dir': (0.0, 0.0, 1.0),
    'drain': (-40.5, 0.0, 3.5),
    'castle': (-43.4, 0.08, 1.45),
    'kids': [(-39.7, 0.08, 1.9), (-46.9, 0.08, 1.9)],
}
GYM['brick_fall'] = GYM['drain']
GYM['yaw'] = {'bench': 180.0, 'sign': 20.0, 'drain': 0.0, 'castle': 0.0, 'kids': [-25.0, 20.0],
              'lifter_stand': 14.0}
GYM['lifter_stand'] = stand_after(GYM['bench'], GYM['yaw']['bench'])['pos']

CAMS = {
    'bench_wide': {'pos': (36.6, 2.3, 12.6), 'target': (17.6, 6.6, -5.15), 'fov': 50},
    'bench_gap': {'pos': (21.3, 3.8, -1.2), 'target': (21.85, 3.5, -5.15), 'fov': 36},
    'bench_face': {'pos': (22.0, 2.4, -2.9), 'target': (18.6, 2.8, -4.7), 'fov': 52},
    'after': {'pos': (27.8, 3.6, 19.0), 'target': (23.5, 2.9, -2.6), 'fov': 32},
    'drain': {'pos': (-40.3, 2.9, 7.0), 'target': (-40.5, 0.2, 3.2), 'fov': 44},
    'castle': {'pos': (-37.4, 3.0, 12.9), 'target': (-42.9, 3.1, 1.5), 'fov': 58},
}
