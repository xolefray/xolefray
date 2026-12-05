"""props_food.py - FOOD props for "In This Town, Everything Stops at 99%" (owner: FOOD agent).

CONTRACT (names fixed by briefs/BRIEF.md; same placement convention as props.prop)
    prop(name, m=None, pos=None, rot=(0,0,0), scale=1.0, t=0.0, **kw) -> [engine items]
        placement: a 4x4 'm' OR pos + rot (yaw, pitch, roll) [+ uniform or (sx,sy,sz) scale]. +Y up, front +Z.
    PROP_NAMES = ('cake', 'cake_splat', 'cake_tray', 'picnic_table', 'vending', 'chip_bag', 'cobweb')
    Importing this module also registers these names in props' builder table (avatar prop_r/prop_l works).
    Every function is a pure function of its arguments (one numpy RNG per object seeded (seed, index, salt),
    unconditional draws). Static parts are cached templates; you always get FRESH item dicts, except
    chip_flood(k=1) which returns a fresh LIST of cached dicts (do not mutate the dicts).

PROPS (sizes in world units; avatar 5.2 tall)
    cake         TEN-tier white wedding cake, origin = centre of the base (sits on the tray top). Tiers r 1.95 ->
                 0.645, 0.8 -> 0.69 tall (stack 7.46) + topper (gold-stick pink heart + blocky bride & groom)
                 -> ~8.8 tall. Each tier: pastel pearl border, pearl swags, a cascade of 25 pastel roses
                 spiralling down the front. kw wobble=t (s) jelly wobble, tiers out of phase (pure fn of t),
                 amp=1.0, lean=deg (stack bends toward -X, more at the top), tilt=deg (whole cake tips about its
                 -X base edge), topper=True, roses=True. ~1130 items (mostly instanced pearls; cheap).
                 cake_frames(tilt, lean, wobble, amp) -> (10 tier frames, top frame) local 4x4s;
                 cake_top(m|pos,rot, tilt, lean, wobble) -> world perch point on the top tier (for 'bird').
    cake_splat   the toppled cake: tiers shingled like fallen dominoes along the table and cascading off its end
                 onto the grass, icing heaped on each, a gooey frosting mass, broken sponge chunks (yellow sponge
                 + white icing + pink filling), roses scattered, the topper stuck in the grass, flying droplets
                 mid-way. kw k=0..1 (0 = the tipped cake at tilt 60 / lean 24, exactly cake_rig's k=0.55 state;
                 1 = settled), dir=(x,z) fall direction (default (-1,0)), table_end (distance to the table end
                 along dir), floor (table surface y rel. origin, default -0.44), drop (table surface -> ground,
                 2.96), table_w (half width). ~1250-1400 items.
    cake_tray    silver round tray r 2.3 x 0.14, beaded rim, origin = TOP centre (where the cake sits). 43 items.
    picnic_table wooden picnic table 7.6 x 3.4 (along X), top 2.9 (+0.06 white tablecloth -> 2.96), benches
                 both sides (seat 1.72), pastel lace hem + pastel bunting pennants round the cloth. Origin = ground
                 centre. 76 items.
    vending      glowing RED snack machine 3.4 wide x 6.2 tall x 2.0 deep, origin ground centre of the footprint,
                 front +Z. "SNACKS" header with bulbs, lit window (5 rows x 4 spirals of dimmer bags/candy bars),
                 coin panel + keypad + display, dispenser flap. kw stuck=True (ONE big bright yellow bag, 1.3x,
                 hanging by its top-left corner from row 3 col 1, tilted; stuck_bag_point(pos, yaw, swing) = its
                 centre), swing=t (bag sways; None = still), shake=t (machine rattles/rocks; None/False = off;
                 also swings the bag), shake_amp=1.0, burst=k 0..1 (glass + door frame blow out: door swings open
                 on its left hinge and hangs, 28 glass shards, flash + smoke puffs; a few snacks left).
                 window_center(pos, yaw) -> chip_burst origin. ~121 items (burst ~150).
    chip_bag     chunky foil bag 0.72 x 0.9 x 0.26, origin = centre, front (+Z) label: starburst + chip, wavy
                 band, foil sheen, no text. kw color 0..5 (red, yellow, blue, green, orange, purple), lod 0 (15
                 items, ribbed crimps) | 1 (3) | 2 (1 textured box, crimps painted), emit.
    cobweb       grey-white cobweb quad (textured, dark under-stroke so it reads on white): kw kind='corner'
                 (origin = the corner, fan toward +X/+Y) | 'full' (origin centre), size=1.0.

HELPERS
    cake_rig(pos, yaw, k, t, style='baker', face=None, bird=False) -> {'items', 'pose', 'style', 'base',
                 'table_top', 'gap_point', 'tray', 'top', 'm'}
        THE HOOK. Local frame: table along X, the baker at the +X end facing -X, fists gripping the tray rim;
        cake centre at local x 1.2; tray bottom 0.3 ABOVE the tablecloth (GAP). items = table + tray + tray
        shadow + cake/splat (NOT the baker: render A.avatar_items(r['style'], r['pose']) yourself, override
        face/mouth/sweat as you like). The pose is solved (arm angles + feet) so the fists stay on the tray.
        k 0..0.3: hanging + wobbling, lean 3 -> 23 deg, wobble amp grows, arms tremble (t); 'top' = bird perch
        (bird=True adds 3 deg of dip). k 0.3..0.55: the stack tips off the tray toward -X (tilt 0 -> 60), the
        baker lunges. k 0.55..1: cake_splat (heap across the table end + grass); the tray stays level in his
        fists (empty). Default face 'panic' (k<0.6) / 'shocked'; sweat 3. If the style is missing, 'town5'.
        Recipe S01: rig = cake_rig(FOOD['picnic'], FOOD['yaw']['picnic'], k, t); items = rig['items'] +
        A.avatar_items(rig['style'], dict(rig['pose'], mouth=world.yell(g))) + picnic_dressing();
        bird: P.prop('bird', pos=rig['top'], rot=(yaw+200,0,0), perched=True, scale=1.4).
        Splat timing: k 0.25 -> 1 in ~0.35 s; the heap settles by k 1.
    picnic_dressing(pos=None, yaw=None) -> two white poles with pastel balloon bunches + a sagging pennant
        string behind the table (~95 items, cached).
    chip_burst(pos, t, n=60, seed=1, yaw=0, floor=None, spread=1, speed=1) -> bags blasting out of the window
        toward +Z (rotated by yaw), ballistic g=15, tumbling, land and slide on floor (default pos y - 3.3).
        3 items per bag (lod 1). pos = window_center(machine pos).
    chip_flood(x0, x1, k, t, seed=3) -> Main Street (road + both sidewalks, z -0.5..15) between x0 and x1
        buried: a jittered grid of big bags (scale 1.5-2.3, fronts up/toward the street camera) on a
        golden "loose chips" core; a wave front sweeps from the hero sidewalk toward +Z (camera side) with a
        crest; bags near the front roll (t). flood_height(x, z, k, x0, x1) -> surface y (stand stu5 on it).
        x0..x1 = -34..16: 685 items at k=1 (cached), build < 0.03 s.
    cobwebbed(style, pose, t=0, spider=True) -> 41 items: corner webs between head side and shoulder (front +
        back), a web over each shoulder top drooping down the arm, sagging silk strands, a tiny black spider on
        a thread under the right arm (sways with t). Uses avatar matrices: works for any pose / yaw / bend.
    sneeze_pose(pos=None, yaw=None, k=0) -> frozen mid-sneeze (k=0: leaning back, head tipped back, right arm
        half up, 'eyes_shut', flush) .. ACHOO (k=1: snapped forward, 'scream').
    sneeze_origin(style, pose) -> (pos, dir) in front of the face (dir kept near level).
    sneeze_gust(pos, dir, t, length=16, spread=22, seed=5) -> cartoon hurricane: translucent wind cone (apex at
        the nose), 44 white/blue speed streaks, 3 rotating swirl spirals, billowing puffs, droplets, a flash +
        puff at the nose. Peaks at 0.15 s, holds, fades out by 1.6 s. ~170 items at peak.

LANDMARKS  FOOD[name] world xyz, FOOD['yaw'][name] (checked by render against set_town)
    picnic (-12, 0, -58) yaw 30: park behind Grandma's fence; pond (-20,-62) and trees (-2,-58), (-8,-66) clear;
        the heap lands ~(-17, 0, -55). baker ~(-7.56, 0, -60.56) (use rig['pose']).
    vending (2.5, 0.08, 0.9): Milo's sidewalk, back on the lawn edge (front z 1.9). The brief's (-11, 1.3) sits
        on the lamp post at x -10.8, so it moved here (mailbox -6.2, path -4..-2, hydrant 11.6 all clear).
    vend_guy (2.5, 0.08, 2.85) yaw 180 (in front), vend_guy_side (-1.6, 0.08, 0.25) yaw 90 (arms ~(82,-4) grip
        the left side; keeps the window clear for the camera). sneezer (7.6, 0.08, 1.5) yaw -35.
    vending2 (-16.5, 0.08, 0.9), vending3 (-27, 0.08, 0.9) (Grandma's sidewalk). flood_x (-34, 16).
CAMS (dicts {'pos','target','fov'}, verified in tests/food/sheet.py; px at 1080x1920)
    cake_wide  frame 0: face ~(742,1203), gap ~(520,1406), topper ~y 330 (rises through the caption band).
    cake_gap   extreme close on the gap (front rim), gap ~ (575, 967).   cake_face  baker face ~(780,1290),
               ~210 px, the cake towering up-left (top ~y 280).          cake_splat  heap + baker with empty tray.
    vend, vend_bag (stuck bag ~(748,845)), sneezer (face ~(594,865), ~220 px), sneeze_gust, flood.
PERF (1080x1920, town included): frame 0 2084 items 0.63 s; splat 0.61 s; flood k=1 1771 items 0.82 s.
Sheets: python3 tests/food/sheet.py [cake vend flood sneeze] [--big] -> tests/food/sheet_*.png
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m, blob_shadow
import props as P
from props import _B, _place, _xf, _v, _unit, _basis, _clamp, _lerp

PROP_NAMES = ('cake', 'cake_splat', 'cake_tray', 'picnic_table', 'vending', 'chip_bag', 'cobweb')


# =================================================================== small helpers
def _rng(seed, i, salt):
    return np.random.default_rng([int(seed) & 0xFFFFFFFF, int(i) & 0xFFFFFFFF, int(salt)])


def _ease(x):
    x = _clamp(x)
    return x * x * (3 - 2 * x)


def _smooth(a, b, x):
    return _ease((x - a) / (b - a)) if b != a else float(x >= a)


def _inst(templ, M, **over):
    """Fresh copies of template items (built in a local frame) placed by 4x4 M."""
    M = np.asarray(M, float)
    out = []
    for it in templ:
        d = dict(it)
        d['m'] = M @ it['m']
        if over:
            d.update(over)
        out.append(d)
    return out


def _templ(fn, *a):
    """Build a template list with an identity builder."""
    B = _B(np.eye(4))
    fn(B, *a)
    return B.items


_TCACHE = {}


def _cached(key, fn, *a):
    v = _TCACHE.get(key)
    if v is None:
        v = _templ(fn, *a)
        _TCACHE[key] = v
    return v


_FONT = {}


def _font(size):
    f = _FONT.get(size)
    if f is None:
        try:
            f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', size)
        except Exception:
            f = ImageFont.load_default()
        _FONT[size] = f
    return f


_TEX = {}

# =================================================================== palette
WHITE_ICING = (253, 251, 247)
WHITE_ICING2 = (248, 244, 238)
PEARL = (255, 252, 246)
PASTELS = [(255, 176, 200), (172, 226, 206), (206, 186, 250), (170, 210, 252), (255, 210, 168)]
ROSE_COLS = [(255, 150, 180), (255, 196, 160), (255, 246, 240), (214, 182, 252), (255, 128, 160)]
LEAF = (110, 190, 110)
SILVER, SILVER_HI, SILVER_LO = (204, 210, 222), (236, 240, 248), (150, 156, 170)
WOOD, WOOD_HI, WOOD_LO = (176, 112, 62), (204, 140, 84), (130, 80, 44)
CLOTH = (252, 252, 250)
SPONGE = (250, 222, 150)
BAG_COLS = [(232, 48, 52), (255, 204, 28), (44, 118, 232), (54, 182, 78), (255, 136, 26), (150, 76, 224)]
VEND_RED, VEND_RED_HI, VEND_RED_LO = (226, 36, 46), (250, 84, 90), (166, 20, 30)


# =================================================================== CAKE
N_TIERS = 10
R0, R_STEP = 1.95, 0.145
TIER_R = [R0 - R_STEP * i for i in range(N_TIERS)]            # 1.95 .. 0.645
TIER_H = [0.8 - 0.012 * i for i in range(N_TIERS)]            # 0.80 .. 0.69
TIER_Y = [sum(TIER_H[:i]) for i in range(N_TIERS)]            # bottom of each tier (unbent)
CAKE_H = sum(TIER_H)                                           # 7.46 (topper adds ~1.35)
TRAY_R, TRAY_T = 2.3, 0.14
_LEAN_W = np.array([(i / 9.0) ** 1.4 for i in range(N_TIERS)])
_LEAN_W = _LEAN_W / _LEAN_W.sum()


def _tier(B, i):
    r, h = TIER_R[i], TIER_H[i]
    col = WHITE_ICING if i % 2 == 0 else WHITE_ICING2
    past = PASTELS[i % len(PASTELS)]
    B.rcyl(r, h, (0, h / 2, 0), col, rnd=0.09, seg=40)
    # bottom bead border (pastel pearls)
    rb = 0.065 + 0.012 * r
    n = max(14, int(2 * math.pi * r / (2.05 * rb)))
    for k in range(n):
        a = 2 * math.pi * (k + 0.5 * (i % 2)) / n
        B.sph(rb, (math.sin(a) * (r + 0.01), rb * 0.85, math.cos(a) * (r + 0.01)), past)
    # swags: piped pearl garlands hanging from the top edge + a dot at each join
    ns = max(6, int(round(2 * math.pi * r / 0.95)))
    light = _lerp(past, (255, 255, 255), 0.35)
    for s in range(ns):
        a0 = 2 * math.pi * s / ns + 0.3 * i
        a1 = a0 + 2 * math.pi / ns
        for j in range(1, 6):
            u = j / 6.0
            a = a0 + (a1 - a0) * u
            y = h - 0.12 - 0.26 * math.sin(math.pi * u)
            B.sph(0.045, (math.sin(a) * (r + 0.02), y, math.cos(a) * (r + 0.02)), light)
        B.sph(0.075, (math.sin(a0) * (r + 0.03), h - 0.12, math.cos(a0) * (r + 0.03)), past)


def _rose(B, col):
    B.sph(0.17, (0, 0.11, 0), col, sc=(1, 0.8, 1))
    B.sph(0.1, (0, 0.2, 0), _lerp(col, (200, 60, 110), 0.18), sc=(1, 0.7, 1))
    B.sph(0.09, (0.17, 0.05, 0.06), LEAF, sc=(1.4, 0.45, 0.8), rot=(30, 0, 0))
    B.sph(0.09, (-0.15, 0.05, -0.08), LEAF, sc=(1.4, 0.45, 0.8), rot=(-40, 0, 0))


def _rose_spots():
    """(tier, angle_deg, radius, colour idx) of the cascade of roses spiralling down the front."""
    out = []
    for i in range(N_TIERS - 1):
        th = 60.0 - i * 21.0
        rr = (TIER_R[i] + TIER_R[i + 1]) / 2 + 0.03
        for j, d in enumerate((-13.0, 0.0, 13.0)):
            if i < 2 and j == 0:
                continue
            out.append((i, th + d, rr, (i * 3 + j) % len(ROSE_COLS)))
    return out


ROSE_SPOTS = _rose_spots()


def _topper(B):
    # heart on a gold stick
    G = (255, 200, 60)
    B.cyl(0.04, 0.9, (0, 0.45, -0.18), G, seg=8)
    H = B.sub(trans(0, 1.05, -0.18) @ scale_m(1, 1, 0.45))
    pink = (255, 96, 140)
    H.sph(0.2, (-0.15, 0.08, 0), pink, emit=0.12)
    H.sph(0.2, (0.15, 0.08, 0), pink, emit=0.12)
    H._add({'kind': 'cone', 'radius': 0.29, 'height': 0.42, 'segments': 4, 'color': pink, 'emit': 0.12,
            'm': H.M @ trans(0, -0.13, 0) @ rot_x(180) @ rot_y(45) @ scale_m(1.0, 1.0, 1.0)})
    # mini couple (blocky)
    gm = B.sub(trans(0.17, 0, 0.12))
    for sx in (-1, 1):
        gm.box((0.1, 0.26, 0.12), (sx * 0.06, 0.13, 0), (34, 34, 44), bevel=False)
    gm.box((0.26, 0.26, 0.16), (0, 0.39, 0), (34, 34, 44))
    gm.box((0.08, 0.2, 0.02), (0, 0.42, 0.08), (255, 255, 255), bevel=False)
    gm.sph(0.11, (0, 0.62, 0), (250, 222, 190))
    gm.box((0.2, 0.06, 0.2), (0, 0.71, -0.01), (70, 46, 30), bevel=False)
    bm = B.sub(trans(-0.17, 0, 0.12))
    bm._add({'kind': 'cone', 'radius': 0.19, 'height': 0.4, 'segments': 10, 'color': (255, 255, 255),
             'm': bm.M @ trans(0, 0.2, 0)})
    bm.box((0.2, 0.18, 0.13), (0, 0.46, 0), (255, 255, 255))
    bm.sph(0.105, (0, 0.63, 0), (250, 222, 190))
    bm.sph(0.12, (0, 0.62, -0.06), (255, 255, 255), sc=(1.15, 1.25, 0.6))
    bm.sph(0.05, (0, 0.47, 0.12), (255, 150, 180))       # tiny bouquet


def _tier_templ(i):
    return _cached(('tier', i), _tier, i)


def _rose_templ(c):
    return _cached(('rose', c), _rose, ROSE_COLS[c])


def _topper_templ():
    return _cached(('topper',), _topper)


def cake_frames(tilt=0.0, lean=0.0, wobble=None, amp=1.0):
    """Local 4x4 frames (cake origin = base centre) of each tier bottom + the top-surface frame.
    tilt: deg, whole cake tips about its -X base edge (toward -X). lean: deg, the stack bends toward -X
    (more at the top). wobble: time (s) or None. -> (frames[10], top_frame)"""
    F = trans(-R0, 0, 0) @ rot_z(tilt) @ trans(R0, 0, 0)
    frames = []
    for i in range(N_TIERS):
        if i > 0:
            F = F @ trans(0, TIER_H[i - 1], 0)
        a = lean * _LEAN_W[i]
        b = 0.0
        dx = dz = 0.0
        if wobble is not None and i > 0:
            w = float(wobble)
            g = amp * (0.55 + 0.11 * i)
            a += g * 1.6 * math.sin(2 * math.pi * 1.55 * w - 0.62 * i)
            b += g * 1.1 * math.sin(2 * math.pi * 1.2 * w - 0.5 * i + 1.1)
            dx = amp * 0.018 * i / 9 * math.sin(2 * math.pi * 1.55 * w - 0.62 * i - 0.9)
            dz = amp * 0.012 * i / 9 * math.sin(2 * math.pi * 1.2 * w - 0.5 * i + 0.3)
        F = F @ trans(dx, 0, dz) @ rot_z(a) @ rot_x(b)
        frames.append(F)
    top = F @ trans(0, TIER_H[-1], 0)
    return frames, top


def _cake_items(M, tilt=0.0, lean=0.0, wobble=None, amp=1.0, topper=True, roses=True):
    frames, top = cake_frames(tilt, lean, wobble, amp)
    out = []
    for i, F in enumerate(frames):
        out += _inst(_tier_templ(i), M @ F)
    if roses:
        for (i, th, rr, c) in ROSE_SPOTS:
            a = math.radians(th)
            Ml = M @ frames[i] @ trans(math.sin(a) * rr, TIER_H[i] - 0.03, math.cos(a) * rr) @ rot_y(th) @ rot_x(18)
            out += _inst(_rose_templ(c), Ml)
    if topper:
        out += _inst(_topper_templ(), M @ top)
    return out


def _cake(B, t, kw):
    w = kw.get('wobble', None)
    B.items.extend(_cake_items(B.M, float(kw.get('tilt', 0.0)), float(kw.get('lean', 0.0)),
                               None if w is None else float(w), float(kw.get('amp', 1.0)),
                               topper=kw.get('topper', True), roses=kw.get('roses', True)))


def cake_top(m=None, pos=None, rot=(0, 0, 0), scale=1.0, tilt=0.0, lean=0.0, wobble=None, amp=1.0, dx=0.28, dz=0.3):
    """World xyz on the top tier's surface (in front of the topper) for perching the bird."""
    M = _place(m, pos, rot, scale)
    _, top = cake_frames(tilt, lean, wobble, amp)
    return tuple(float(v) for v in _xf(M @ top, (dx, 0.0, dz)))


# ---- tray
def _tray(B, t, kw):
    R = float(kw.get('radius', TRAY_R))
    B.rcyl(R, TRAY_T, (0, -TRAY_T / 2, 0), SILVER, rnd=0.05, seg=44, emit=0.12)
    B.rcyl(R + 0.06, 0.07, (0, -0.035, 0), SILVER_HI, rnd=0.03, seg=44, emit=0.2)
    B.cyl(R - 0.25, 0.012, (0, 0.002, 0), (220, 226, 236), seg=40, emit=0.15)
    n = 40
    for k in range(n):
        a = 2 * math.pi * k / n
        B.sph(0.045, (math.sin(a) * (R + 0.08), -0.04, math.cos(a) * (R + 0.08)), SILVER_HI, emit=0.2)


# ---- splat
def _splat_layout():
    """Hand-placed heap (local frame: fall toward -X, origin = cake base centre at the tray top).
    surf: 'table' (tablecloth) | 'ground'; extra = height above that surface the tier rests on."""
    T, G = 'table', 'ground'
    # a toppled tower: tiers shingled like fallen dominoes along the table, cascading off its end onto the
    # grass (the small top tiers + topper furthest away)
    spec = [  # (x, z, surf, extra, yaw, roll, sq)
        (-3.3, 0.2, T, 0.0, 10, 14, 0.82),
        (-4.3, 0.5, T, 0.45, -15, 26, 0.84),
        (-5.6, 0.9, G, 0.9, 20, 58, 0.88),
        (-6.4, 0.6, G, 0.0, -10, 22, 0.84),
        (-7.2, 1.2, G, 0.4, 25, 30, 0.86),
        (-7.9, 0.7, G, 0.65, -20, 34, 0.86),
        (-8.6, 1.4, G, 0.5, 35, 28, 0.88),
        (-9.2, 0.9, G, 0.55, -30, 36, 0.88),
        (-9.8, 1.5, G, 0.35, 40, 30, 0.9),
        (-10.3, 1.1, G, 0.3, -45, 40, 0.9),
    ]
    out = []
    for i, (x, z, surf, extra, yaw, roll, sq) in enumerate(spec):
        out.append({'x': x, 'z': z, 'surf': surf, 'extra': extra, 'yaw': yaw, 'roll': roll, 'sq': sq,
                    'delay': 0.035 * (9 - i) if i > 1 else 0.05 * i})
    return out


SPLAT = _splat_layout()


def _splat_blobs(seed=11):
    out = []
    for j in range(26):
        g = _rng(seed, j, 17)
        u = g.uniform(0, 1, 6)
        out.append((-2.4 - 8.6 * u[0], -1.4 + 4.2 * u[1], 0.2 + 0.32 * u[2], u[3], 0.4 + 0.7 * u[4], u[5]))
    return out


SPLAT_BLOBS = _splat_blobs()


def _splat_items(M, k, table_end=4.0, floor=-0.44, drop=2.9, tilt0=60.0, lean0=24.0, table_w=1.95):
    """cake_splat in local frame M (fall toward local -X)."""
    k = _clamp(k)
    frames0, top0 = cake_frames(tilt0, lean0, None)
    ground = floor - drop
    out = []
    landed = []
    for i, L in enumerate(SPLAT):
        r, h = TIER_R[i], TIER_H[i]
        yfl = floor if L['surf'] == 'table' else ground
        dur = 0.5 if L['surf'] == 'table' else 0.66
        u = _clamp((k - L['delay']) / dur)
        S = frames0[i]
        s_pos = S[:3, 3] + S[:3, 1] * (h / 2)                    # tier centre at the start
        th = math.radians(L['roll'])
        half = (h / 2 * abs(math.cos(th)) + r * abs(math.sin(th))) * L['sq']
        e_pos = _v((L['x'], yfl + L['extra'] + half, L['z']))
        # path: horizontal ease-out, vertical with a small hop then gravity
        ue = 1 - (1 - u) ** 1.6
        pos = s_pos + (e_pos - s_pos) * ue
        pos[1] = s_pos[1] + (e_pos[1] - s_pos[1]) * (u ** 1.8) + 0.9 * math.sin(math.pi * u) * (1 - u)
        # rotation: from start tilt (approx) to end roll
        start_roll = tilt0 + lean0 * float(_LEAN_W[: i + 1].sum())
        roll = start_roll + (L['roll'] - start_roll) * _ease(u)
        yaw = L['yaw'] * _ease(u)
        # squash on landing with a small bounce
        land = _clamp((u - 0.82) / 0.18)
        sq = 1.0 + (L['sq'] - 1.0) * land
        if 0 < land < 1:
            sq -= 0.12 * math.sin(math.pi * land)
        spread = 1.0 / math.sqrt(max(sq, 0.3)) * (1.0 + 0.12 * land)
        Rm = rot_y(yaw) @ rot_z(roll)
        # squash along WORLD vertical after rotation: S_world = diag(spread, sq, spread)
        Mt = trans(*pos) @ scale_m(spread, sq, spread) @ Rm @ trans(0, -h / 2, 0)
        out += _inst(_tier_templ(i), M @ Mt)
        if land > 0:
            # smashed icing heaped on the tier top (breaks the clean disc)
            for j in range(3):
                q = _rng(15, i * 3 + j, 2).uniform(0, 1, 5)
                br = (0.16 + 0.16 * r) * _ease(land) * (0.8 + 0.5 * q[2])
                a = 2 * math.pi * q[0]
                rr = r * 0.55 * q[1]
                col = WHITE_ICING if q[3] < 0.75 else PASTELS[(i + j) % len(PASTELS)]
                out.append({'kind': 'sphere', 'radius': 1.0, 'color': col,
                            'm': M @ Mt @ trans(math.sin(a) * rr, h + 0.02, math.cos(a) * rr) @ rot_y(q[4] * 180)
                            @ scale_m(br * 1.3, br * 0.45, br)})
        if u >= 0.82:
            landed.append((i, e_pos, yfl, land))
    # roses scatter: fly off and land on table/grass
    for j, (i, th, rr, c) in enumerate(ROSE_SPOTS):
        g = _rng(12, j, 5)
        q = g.uniform(0, 1, 5)
        F = frames0[i]
        a = math.radians(th)
        sp = _xf(F, (math.sin(a) * rr, TIER_H[i], math.cos(a) * rr))
        ex = -2.4 - 8.6 * q[0]
        ez = -1.4 + 4.2 * q[1]
        on_t = abs(ex) < table_end - 0.1 and abs(ez) < table_w
        ey = floor if on_t else ground
        u = _clamp((k - 0.05 - 0.25 * q[2]) / 0.55)
        p = _v(sp) + (_v((ex, ey, ez)) - _v(sp)) * (1 - (1 - u) ** 1.5)
        p[1] = sp[1] + (ey - sp[1]) * u ** 1.7 + 1.2 * math.sin(math.pi * u) * (1 - u) * q[3]
        rr_ = 360 * q[4] * u
        out += _inst(_rose_templ(c), M @ trans(*p) @ rot_y(rr_) @ rot_z(70 * u * (q[3] - 0.5)))
    # topper: tumbles and sticks in the grass beyond the heap, tilted
    tp = _xf(top0, (0, 0, 0))
    ex, ez = -11.6, 1.2
    u = _clamp((k - 0.0) / 0.7)
    p = _v(tp) + (_v((ex, ground - 0.25, ez)) - _v(tp)) * (1 - (1 - u) ** 1.4)
    p[1] = tp[1] + (ground - 0.25 - tp[1]) * u ** 1.6 + 1.0 * math.sin(math.pi * u) * (1 - u)
    rz = (tilt0 + lean0) + (35 - (tilt0 + lean0)) * _ease(u) + 300 * u * (1 - u)
    out += _inst(_topper_templ(), M @ trans(*p) @ rot_z(rz))
    # frosting splats on table + grass (grow when landing), smears
    blob_k = _clamp((k - 0.35) / 0.4)
    if blob_k > 0:
        for j, (bx, bz, br, ph, ln, pc) in enumerate(SPLAT_BLOBS):
            on_t = abs(bx) < table_end - 0.15 and abs(bz) < table_w
            y = floor if on_t else ground
            gk = _ease(_clamp(blob_k * 1.6 - ph * 0.6))
            if gk <= 0:
                continue
            col = WHITE_ICING if pc < 0.7 else PASTELS[j % len(PASTELS)]
            out.append({'kind': 'sphere', 'radius': 1.0, 'color': col,
                        'm': M @ trans(bx, y + 0.02, bz) @ rot_y(ph * 180) @ scale_m(br * gk * (1 + ln), br * 0.35 * gk,
                                                                                   br * gk)})
    # gooey frosting mass the tiers settle into (on the table, over its end, on the grass)
    gk_all = _clamp((k - 0.4) / 0.45)
    if gk_all > 0:
        for j in range(13):
            q = _rng(16, j, 3).uniform(0, 1, 5)
            gx = -2.7 - 8.0 * j / 12.0 + 0.3 * (q[0] - 0.5)
            gz = 0.6 + 1.6 * (q[1] - 0.5)
            on_t = abs(gx) < table_end - 0.4 and abs(gz) < table_w
            y = floor if on_t else ground
            gk = _ease(_clamp(gk_all * 1.4 - 0.4 * j / 12.0))
            if gk <= 0:
                continue
            rad = (1.0 + 0.7 * q[2]) * (1.2 - 0.4 * j / 12.0)
            col = (250, 247, 240) if j % 4 else _lerp(PASTELS[j % 5], (255, 255, 255), 0.45)
            out.append({'kind': 'sphere', 'radius': 1.0, 'color': col,
                        'm': M @ trans(gx, y, gz) @ rot_y(q[3] * 180) @ scale_m(rad * 1.25 * gk, rad * (0.45 + 0.25 * q[4]) * gk,
                                                                            rad * gk)})
    # broken cake chunks (sponge inside + icing face) so the heap reads as CAKE
    ck = _clamp((k - 0.3) / 0.45)
    if ck > 0:
        for j in range(22):
            g = _rng(14, j, 4)
            q = g.uniform(0, 1, 8)
            bx, bz = -2.6 - 8.4 * q[0], -1.4 + 4.2 * q[1]
            on_t = abs(bx) < table_end - 0.15 and abs(bz) < table_w
            y = floor if on_t else ground
            gk = _ease(_clamp(ck * 1.5 - q[2] * 0.5))
            if gk <= 0:
                continue
            sz = (0.35 + 0.35 * q[3]) * gk
            Mc = M @ trans(bx, y + sz * 0.35, bz) @ rot_y(q[4] * 360) @ rot_x(25 * (q[5] - 0.5)) @ rot_z(30 * (q[6] - 0.5))
            out.append({'kind': 'box', 'size': (sz, sz * 0.75, sz * 0.9), 'color': SPONGE, 'bevel': True, 'm': Mc})
            out.append({'kind': 'box', 'size': (sz * 1.04, sz * 0.18, sz * 0.94), 'color': WHITE_ICING, 'bevel': True,
                        'm': Mc @ trans(0, sz * 0.4, 0)})
            out.append({'kind': 'box', 'size': (sz * 1.02, sz * 0.08, sz * 0.92), 'color': (255, 214, 226), 'bevel': False,
                        'm': Mc @ trans(0, 0.0, 0)})
    # flying frosting droplets (mid splat)
    if 0.25 < k < 0.95:
        for j in range(18):
            g = _rng(13, j, 9)
            q = g.uniform(0, 1, 6)
            t0 = 0.3 + 0.2 * q[0]
            tt = (k - t0) / 0.45
            if not (0 < tt < 1):
                continue
            src = _v((-2.6 - 1.5 * q[1], floor + 0.8, (q[2] - 0.5) * 1.5))
            vel = _v((-3 * q[3] - 0.5, 4.5 + 3 * q[4], (q[5] - 0.5) * 6))
            p = src + vel * tt * 0.8 + _v((0, -9.0 * (tt * 0.8) ** 2, 0))
            if p[1] < ground:
                continue
            out.append({'kind': 'sphere', 'radius': 0.09 + 0.08 * q[4], 'color': WHITE_ICING,
                        'm': M @ trans(*p) @ scale_m(1, 1.25, 1)})
    return out


def _cake_splat(B, t, kw):
    k = float(kw.get('k', 1.0))
    d = kw.get('dir', (-1.0, 0.0))
    # rot_y(yaw) maps local -X to (-cos yaw, 0, sin yaw); want (dx, dz)
    yaw = math.degrees(math.atan2(float(d[1]), -float(d[0])))
    B.items.extend(_splat_items(B.M @ rot_y(yaw), k, float(kw.get('table_end', 4.0)), float(kw.get('floor', -0.44)),
                                float(kw.get('drop', 2.9))))


# =================================================================== PICNIC TABLE
TABLE_L, TABLE_W, TABLE_TOP = 7.6, 3.4, 2.9
BUNT = [(255, 150, 186), (150, 214, 255), (255, 222, 120), (176, 230, 170), (214, 176, 255)]


def _picnic_table(B):
    top = TABLE_TOP
    # planks
    for j in range(4):
        z = -TABLE_W / 2 + TABLE_W / 8 + j * TABLE_W / 4
        B.box((TABLE_L, 0.22, TABLE_W / 4 - 0.06), (0, top - 0.11, z), WOOD if j % 2 else WOOD_HI)
    # A-frame legs + braces
    for sx in (-1, 1):
        x = sx * (TABLE_L / 2 - 1.0)
        for sz in (-1, 1):
            B.box((0.3, 3.4, 0.36), (x, top / 2 - 0.12, sz * 1.0), WOOD_LO, rot=(0, -sz * 30, 0))
        B.box((0.28, 0.28, 5.0), (x, 1.5, 0), WOOD_LO)
        B.box((0.3, 0.26, TABLE_W - 0.4), (x, top - 0.33, 0), WOOD_LO)
    B.box((TABLE_L - 2.2, 0.24, 0.24), (0, 1.0, 0), WOOD_LO, rot=(0, 0, 0))
    # benches
    for sz in (-1, 1):
        B.box((TABLE_L, 0.2, 0.95), (0, 1.62, sz * 2.45), WOOD_HI)
        B.box((TABLE_L, 0.2, 0.08), (0, 1.5, sz * 2.45 + 0.4), WOOD_LO, bevel=False)
    # tablecloth: top + drape on all sides
    cl = 0.06
    ow, od = TABLE_L + 0.5, TABLE_W + 0.5
    B.box((ow, cl, od), (0, top + cl / 2, 0), CLOTH, bevel=False)
    drop = 0.62
    B.box((ow, drop, 0.05), (0, top - drop / 2 + cl, od / 2), CLOTH, bevel=False)
    B.box((ow, drop, 0.05), (0, top - drop / 2 + cl, -od / 2), CLOTH, bevel=False)
    B.box((0.05, drop, od), (ow / 2, top - drop / 2 + cl, 0), CLOTH, bevel=False)
    B.box((0.05, drop, od), (-ow / 2, top - drop / 2 + cl, 0), CLOTH, bevel=False)
    # lace hem band (pastel pink)
    hy = top - drop + cl + 0.06
    for sz in (-1, 1):
        B.box((ow + 0.02, 0.1, 0.07), (0, hy, sz * od / 2), (255, 196, 214), bevel=False)
    for sx in (-1, 1):
        B.box((0.07, 0.1, od + 0.02), (sx * ow / 2, hy, 0), (255, 196, 214), bevel=False)
    # bunting pennants hanging from the top edge (front, back and the two ends)
    pw, ph = 0.42, 0.46
    def run(p0, p1, nrm):
        p0, p1 = _v(p0), _v(p1)
        L = np.linalg.norm(p1 - p0)
        n = int(L / (pw + 0.05))
        d = (p1 - p0) / L
        for k in range(n):
            c = p0 + d * ((k + 0.5) * L / n)
            a = c - d * pw / 2 + nrm * 0.03
            b = c + d * pw / 2 + nrm * 0.03
            tip = c + _v((0, -ph, 0)) + nrm * 0.03
            B.tri(a, b, tip, BUNT[k % len(BUNT)])
    yb = top + cl - 0.04
    run((-ow / 2, yb, od / 2 + 0.03), (ow / 2, yb, od / 2 + 0.03), _v((0, 0, 1)))
    run((ow / 2, yb, -od / 2 - 0.03), (-ow / 2, yb, -od / 2 - 0.03), _v((0, 0, -1)))
    run((ow / 2 + 0.03, yb, od / 2), (ow / 2 + 0.03, yb, -od / 2), _v((1, 0, 0)))
    run((-ow / 2 - 0.03, yb, -od / 2), (-ow / 2 - 0.03, yb, od / 2), _v((-1, 0, 0)))


def _picnic(B, t, kw):
    B.items.extend(_inst(_cached(('table',), _picnic_table), B.M))


# =================================================================== CHIP BAG
BAG_W, BAG_H, BAG_D = 0.72, 0.9, 0.26


def _bag_img(ci, crimps=True):
    key = ('bag', ci, crimps)
    im = _TEX.get(key)
    if im is not None:
        return im
    W, H = 144, 180
    S = 2
    base = BAG_COLS[ci % 6]
    im = Image.new('RGBA', (W * S, H * S), base + (255,))
    d = ImageDraw.Draw(im)
    hi = _lerp(base, (255, 255, 255), 0.45)
    lo = _lerp(base, (0, 0, 0), 0.25)
    # foil sheen: diagonal light band
    d.polygon([(0, 30 * S), (40 * S, 0), (70 * S, 0), (0, 70 * S)], fill=hi + (120,))
    # wavy stripe across
    acc = BAG_COLS[(ci + 3) % 6] if ci != 1 else (232, 48, 52)
    pts = [(x * S, (118 + 8 * math.sin(x / 18.0)) * S) for x in range(0, W + 1, 4)]
    pts2 = [(x * S, (140 + 8 * math.sin(x / 18.0 + 1)) * S) for x in range(W, -1, -4)]
    d.polygon(pts + pts2, fill=acc + (255,))
    # starburst + chip
    cx, cy, R = 72 * S, 74 * S, 44 * S
    star = []
    for j in range(24):
        a = 2 * math.pi * j / 24
        rr = R if j % 2 == 0 else R * 0.78
        star.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(star, fill=(255, 255, 255, 255))
    d.ellipse([cx - 30 * S, cy - 22 * S, cx + 30 * S, cy + 22 * S], fill=(255, 206, 70, 255),
              outline=(214, 150, 30, 255), width=3 * S)
    d.ellipse([cx - 18 * S, cy - 12 * S, cx + 8 * S, cy + 2 * S], fill=(255, 232, 140, 255))
    for (px, py) in ((-8, 8), (10, -4), (16, 10)):
        d.ellipse([cx + (px - 2) * S, cy + (py - 2) * S, cx + (px + 2) * S, cy + (py + 2) * S], fill=(214, 140, 30, 255))
    # crimped ends
    if crimps:
        for y0 in (0, H - 16):
            d.rectangle([0, y0 * S, W * S, (y0 + 16) * S], fill=lo + (255,))
            for x in range(0, W, 6):
                d.line([(x * S, y0 * S), (x * S, (y0 + 16) * S)], fill=hi + (255,), width=S)
    im = im.resize((W, H), Image.LANCZOS)
    _TEX[key] = im
    return im


def _bag_side_img(ci):
    key = ('bagside', ci)
    im = _TEX.get(key)
    if im is None:
        base = BAG_COLS[ci % 6]
        im = Image.new('RGBA', (16, 64), _lerp(base, (0, 0, 0), 0.1) + (255,))
        _TEX[key] = im
    return im


def _bag(B, ci, lod, dim=1.0, emit=None):
    base = BAG_COLS[ci % 6]
    if dim != 1.0:
        base = tuple(int(c * dim) for c in base)
    if lod >= 2:
        img = _bag_img(ci, True)
        B._add({'kind': 'box', 'size': (BAG_W, BAG_H, BAG_D), 'bevel': True, 'color': base,
                'tex': {'front': img, 'back': img}, 'tex_key': ('food_bag', ci, 2), 'm': B.M @ np.eye(4)}, emit)
        return
    img = _bag_img(ci, False)
    bh = BAG_H - 0.2
    B._add({'kind': 'box', 'size': (BAG_W, bh, BAG_D), 'bevel': True, 'color': base,
            'tex': {'front': img, 'back': img}, 'tex_key': ('food_bag', ci, 0), 'm': B.M @ np.eye(4)}, emit)
    lo = _lerp(base, (0, 0, 0), 0.2)
    for sy in (-1, 1):
        B.box((BAG_W + 0.04, 0.12, 0.07), (0, sy * (bh / 2 + 0.05), 0), lo, bevel=False, emit=emit)
    if lod == 0:
        hi = _lerp(base, (255, 255, 255), 0.4)
        for sy in (-1, 1):
            for x in np.linspace(-BAG_W / 2 + 0.06, BAG_W / 2 - 0.06, 6):
                B.box((0.02, 0.1, 0.075), (float(x), sy * (bh / 2 + 0.05), 0), hi, bevel=False, emit=emit)


def _chip_bag(B, t, kw):
    ci = int(kw.get('color', 0)) % 6
    lod = int(kw.get('lod', 0))
    B.items.extend(_inst(_cached(('bag', ci, lod), _bag, ci, lod), B.M,
                         **({'emit': float(kw['emit'])} if kw.get('emit') else {})))


def _bag_t(ci, lod=2):
    return _cached(('bag', ci, lod), _bag, ci, lod)


# =================================================================== VENDING MACHINE
VW, VH, VD = 3.4, 6.2, 2.0
WIN_X0, WIN_X1, WIN_Y0, WIN_Y1 = -1.55, 0.5, 1.6, 5.25
ROWS_Y = [1.95, 2.62, 3.29, 3.96, 4.63]
COLS_X = [-1.3, -0.78, -0.26, 0.24]
STUCK_ROW, STUCK_COL = 3, 1                 # the stuck bag hangs from this spiral (row 3 of 0..4, col 1)
INSIDE_BACK = (176, 200, 226)


def _ring_img():
    key = ('coil',)
    im = _TEX.get(key)
    if im is None:
        N = 128
        im = Image.new('RGBA', (N * 2, N * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for k in range(3):
            o = 14 + k * 3
            d.ellipse([o * 2, o * 2 + k * 8, (N - o) * 2, (N - o) * 2 + k * 8 - 8], outline=(200, 206, 216, 255),
                      width=7)
        im = im.resize((N, N), Image.LANCZOS)
        _TEX[key] = im
    return im


def _glass_img():
    key = ('vglass',)
    im = _TEX.get(key)
    if im is None:
        W, H = 128, 224
        im = Image.new('RGBA', (W, H), (200, 230, 255, 40))
        d = ImageDraw.Draw(im)
        d.polygon([(10, H), (40, H), (W, 60), (W, 30)], fill=(255, 255, 255, 90))
        d.polygon([(52, H), (62, H), (W, 110), (W, 96)], fill=(255, 255, 255, 70))
        d.polygon([(0, 70), (0, 40), (40, 0), (55, 0)], fill=(255, 255, 255, 60))
        _TEX[key] = im
    return im


def _sign_img():
    key = ('vsign',)
    im = _TEX.get(key)
    if im is None:
        W, H = 512, 128
        im = Image.new('RGBA', (W, H), (255, 236, 120, 255))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([6, 6, W - 6, H - 6], 20, outline=(255, 255, 255, 255), width=8)
        f = _font(86)
        txt = 'SNACKS'
        bb = d.textbbox((0, 0), txt, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        x, y = (W - tw) / 2 - bb[0], (H - th) / 2 - bb[1]
        d.text((x, y), txt, font=f, fill=(200, 20, 34, 255), stroke_width=5, stroke_fill=(255, 255, 255, 255))
        _TEX[key] = im
    return im


def _vend_static(B):
    """Cabinet without the window panel (door), glass and snacks. Local: origin ground centre, front +Z."""
    zf = VD / 2
    # plinth + body
    B.box((VW - 0.2, 0.3, VD - 0.2), (0, 0.15, 0), (50, 50, 60))
    # body built from panels around the window opening so the recess is open
    B.box((VW, VH - 0.3, VD - 0.6), (0, 0.3 + (VH - 0.3) / 2, -0.3), VEND_RED, emit=0.06)       # back block
    sideL = WIN_X0 - (-VW / 2)
    B.box((sideL, VH - 0.3, 0.6), (-VW / 2 + sideL / 2, 0.3 + (VH - 0.3) / 2, zf - 0.3), VEND_RED, emit=0.06)
    B.box((VW / 2 - WIN_X1, VH - 0.3, 0.6), ((VW / 2 + WIN_X1) / 2, 0.3 + (VH - 0.3) / 2, zf - 0.3), VEND_RED,
          emit=0.06)
    B.box((WIN_X1 - WIN_X0, WIN_Y0 - 0.3, 0.6), ((WIN_X0 + WIN_X1) / 2, 0.3 + (WIN_Y0 - 0.3) / 2, zf - 0.3),
          VEND_RED, emit=0.06)
    B.box((WIN_X1 - WIN_X0, VH - WIN_Y1, 0.6), ((WIN_X0 + WIN_X1) / 2, (VH + WIN_Y1) / 2, zf - 0.3), VEND_RED,
          emit=0.06)
    # rounded top cap + side trims
    B.box((VW + 0.12, 0.22, VD + 0.12), (0, VH + 0.05, 0), VEND_RED_LO)
    for sx in (-1, 1):
        B.box((0.12, VH - 0.2, VD + 0.06), (sx * (VW / 2 + 0.02), 0.2 + (VH - 0.2) / 2, 0), VEND_RED_HI, emit=0.06)
    # header sign
    img = _sign_img()
    B._add({'kind': 'box', 'size': (VW - 0.3, 0.6, 0.1), 'bevel': False, 'color': (255, 236, 120),
            'tex': {'front': img}, 'tex_key': ('vsign',), 'emit': 0.35, 'm': B.M @ trans(0, 5.68, zf + 0.04)})
    for k in range(9):
        x = -VW / 2 + 0.25 + k * (VW - 0.5) / 8
        B.sph(0.07, (x, 6.06, zf + 0.06), (255, 250, 210), emit=0.9)
    # window recess interior (lit)
    d_in = 1.4
    zb = zf - d_in
    B.box((WIN_X1 - WIN_X0, WIN_Y1 - WIN_Y0, 0.06), ((WIN_X0 + WIN_X1) / 2, (WIN_Y0 + WIN_Y1) / 2, zb), INSIDE_BACK,
          bevel=False, emit=0.55)
    for x in (WIN_X0, WIN_X1):
        B.box((0.04, WIN_Y1 - WIN_Y0, d_in), (x, (WIN_Y0 + WIN_Y1) / 2, zf - d_in / 2), (236, 240, 248), bevel=False,
              emit=0.4)
    B.box((WIN_X1 - WIN_X0, 0.04, d_in), ((WIN_X0 + WIN_X1) / 2, WIN_Y1, zf - d_in / 2), (250, 250, 255), bevel=False,
          emit=0.9)
    B.box((WIN_X1 - WIN_X0, 0.04, d_in), ((WIN_X0 + WIN_X1) / 2, WIN_Y0, zf - d_in / 2), (120, 126, 140), bevel=False)
    # shelves + coils (rings seen end-on)
    ring = _ring_img()
    for ry in ROWS_Y:
        B.box((WIN_X1 - WIN_X0 - 0.06, 0.05, d_in - 0.1), ((WIN_X0 + WIN_X1) / 2, ry - 0.3, zf - d_in / 2 - 0.05),
              (150, 156, 170), bevel=False, emit=0.2)
        B.box((WIN_X1 - WIN_X0 - 0.06, 0.08, 0.04), ((WIN_X0 + WIN_X1) / 2, ry - 0.3, zf - 0.17),
              (226, 230, 238), bevel=False, emit=0.3)
        for cx in COLS_X:
            B._add({'kind': 'quad', 'size': (0.44, 0.44), 'img': ring, 'tex_key': ('coil',), 'emit': 0.4,
                    'cast': False, 'm': B.M @ trans(cx, ry - 0.03, zf - 0.22)})
    # coin panel (right column)
    px = (WIN_X1 + VW / 2) / 2
    B.box((0.8, 2.4, 0.08), (px, 3.6, zf + 0.04), (44, 46, 56))
    B.box((0.6, 0.32, 0.04), (px, 4.5, zf + 0.09), (90, 230, 140), bevel=False, emit=0.8)
    for r_ in range(4):
        for c_ in range(3):
            B.box((0.14, 0.12, 0.05), (px - 0.18 + c_ * 0.18, 4.05 - r_ * 0.2, zf + 0.1), (220, 224, 232), bevel=False,
                  emit=0.2)
    B.box((0.12, 0.3, 0.05), (px - 0.15, 3.0, zf + 0.1), (180, 184, 196), bevel=False)
    B.box((0.06, 0.2, 0.06), (px - 0.15, 3.0, zf + 0.12), (20, 20, 24), bevel=False)
    B.box((0.5, 0.08, 0.05), (px + 0.05, 2.7, zf + 0.1), (20, 20, 24), bevel=False)
    B.box((0.36, 0.36, 0.1), (px, 2.25, zf + 0.06), (160, 166, 178))
    # dispenser flap
    fx = (WIN_X0 + WIN_X1) / 2
    B.box((WIN_X1 - WIN_X0 - 0.2, 0.72, 0.1), (fx, 0.95, zf + 0.02), (28, 28, 34), bevel=False)
    B.box((WIN_X1 - WIN_X0 - 0.3, 0.6, 0.06), (fx, 0.98, zf + 0.06), (70, 74, 86), rot=(0, -8, 0))
    B.box((WIN_X1 - WIN_X0 - 0.4, 0.08, 0.04), (fx, 1.18, zf + 0.1), (140, 146, 160), bevel=False)


def _vend_snacks(B, burst=False):
    """Rows of dimmer snacks behind the glass (the stuck bag excluded)."""
    zf = VD / 2
    for r, ry in enumerate(ROWS_Y):
        for c, cx in enumerate(COLS_X):
            if r == STUCK_ROW and c == STUCK_COL:
                continue
            ci = (r * 2 + c * 3) % 6
            if (r + c) % 3 == 2:          # candy bar
                col = _lerp(BAG_COLS[(ci + 2) % 6], (40, 40, 60), 0.2)
                B.box((0.42, 0.5, 0.1), (cx, ry - 0.03, zf - 0.45), col, rot=(0, -10, 0))
                B.box((0.3, 0.12, 0.11), (cx, ry + 0.02, zf - 0.45), (255, 255, 255), rot=(0, -10, 0), bevel=False)
            else:
                S = B.sub(trans(cx, ry - 0.0, zf - 0.5) @ rot_x(-8) @ scale_m(0.6))
                S.items.extend(_inst(_bag_t(ci, 2), S.M))


def _door_frame(B):
    """The front window frame (the door that blows out) in a frame whose origin is the left hinge."""
    w = WIN_X1 - WIN_X0 + 0.16
    h = WIN_Y1 - WIN_Y0 + 0.16
    t = 0.12
    B.box((w, t, 0.12), (w / 2, h / 2 - t / 2, 0), (240, 242, 248), emit=0.15)
    B.box((w, t, 0.12), (w / 2, -h / 2 + t / 2, 0), (240, 242, 248), emit=0.15)
    B.box((t, h, 0.12), (t / 2, 0, 0), (240, 242, 248), emit=0.15)
    B.box((t, h, 0.12), (w - t / 2, 0, 0), (240, 242, 248), emit=0.15)


def _glass_quad(M):
    return {'kind': 'quad', 'size': (WIN_X1 - WIN_X0, WIN_Y1 - WIN_Y0), 'img': _glass_img(), 'tex_key': ('vglass',),
            'cast': False, 'unlit': True, 'alpha': 0.9, 'm': M}


def stuck_bag_m(swing=0.0, amp=1.0, scale=1.3):
    """Local (machine frame) 4x4 of the stuck bag hanging by its top-left corner from the stuck spiral."""
    zf = VD / 2
    hook = _v((COLS_X[STUCK_COL] + 0.16, ROWS_Y[STUCK_ROW] - 0.12, zf - 0.17))
    cw, ch = BAG_W * scale / 2, BAG_H * scale / 2
    base = math.degrees(math.atan2(-ch, cw))           # corner -> centre direction (in bag XY)
    want = -72.0 + 7.0 * amp * math.sin(2 * math.pi * 0.85 * swing) + 2.0 * amp * math.sin(2 * math.pi * 2.1 * swing)
    roll = want - base
    pitch = -14.0 + 4.0 * amp * math.sin(2 * math.pi * 0.85 * swing + 1.2)
    return trans(*hook) @ rot_x(pitch) @ rot_z(roll) @ trans(cw, -ch, 0.0) @ scale_m(scale)


def _vending(B, t, kw):
    stuck = kw.get('stuck', True)
    swing = kw.get('swing', None)
    shake = kw.get('shake', None)
    burst = _clamp(float(kw.get('burst', 0.0) or 0.0))
    amp = float(kw.get('shake_amp', 1.0))
    M = B.M
    if shake is not None and shake is not False:
        s = float(shake)
        ang = amp * (2.4 * math.sin(2 * math.pi * 6.3 * s) + 1.2 * math.sin(2 * math.pi * 10.7 * s + 1.3))
        tw = amp * 1.4 * math.sin(2 * math.pi * 4.1 * s + 0.4)
        lift = abs(math.sin(math.radians(ang))) * VW / 2
        M = M @ trans(0.04 * amp * math.sin(2 * math.pi * 8.9 * s), lift, 0) @ rot_y(tw) @ rot_z(ang)
        if swing is None:
            swing = s * 1.6
    out = B.items
    out += _inst(_cached(('vend_static',), _vend_static), M)
    zf = VD / 2
    if burst <= 0.0:
        out += _inst(_cached(('vend_snacks',), _vend_snacks), M)
        out += _inst(_cached(('vend_door',), _door_frame), M @ trans(WIN_X0 - 0.08, (WIN_Y0 + WIN_Y1) / 2, zf + 0.06))
        out.append(_glass_quad(M @ trans((WIN_X0 + WIN_X1) / 2, (WIN_Y0 + WIN_Y1) / 2, zf + 0.05)))
        if stuck:
            sw = 0.0 if swing is None else float(swing)
            sa = 1.0 if swing is not None else 0.0
            out += _inst(_bag_t(1, 0), M @ stuck_bag_m(sw, sa), emit=0.18)
        out.append(P.glow(_xf(M, ((WIN_X0 + WIN_X1) / 2, (WIN_Y0 + WIN_Y1) / 2, zf + 0.3)), 1.6, (200, 230, 255), 0.25))
        return
    # ---- burst: door swings out on its left hinge and hangs, glass shards fly, a few snacks remain
    tb = burst * 1.2
    sw = _ease(_clamp(burst / 0.35))
    hang = _ease(_clamp((burst - 0.2) / 0.5))
    Md = M @ trans(WIN_X0 - 0.08, (WIN_Y0 + WIN_Y1) / 2, zf + 0.06) @ rot_y(-118 * sw + 6 * math.sin(9 * tb) * (1 - hang)) \
        @ rot_z(-14 * hang) @ trans(0, -0.25 * hang, 0)
    out += _inst(_cached(('vend_door',), _door_frame), Md)
    # leftovers: a few snacks still on the spirals, toppled
    for j, (r, c) in enumerate(((0, 0), (1, 3), (4, 2), (2, 0))):
        g = _rng(31, j, 1)
        q = g.uniform(-1, 1, 3)
        Ml = M @ trans(COLS_X[c], ROWS_Y[r] - 0.12, zf - 0.5) @ rot_z(70 * q[0]) @ rot_x(30 * q[1]) @ scale_m(0.6)
        out += _inst(_bag_t((j * 2 + 1) % 6, 2), Ml)
    # glass shards
    for j in range(28):
        g = _rng(32, j, 2)
        q = g.uniform(0, 1, 9)
        p0 = _v((WIN_X0 + (WIN_X1 - WIN_X0) * q[0], WIN_Y0 + (WIN_Y1 - WIN_Y0) * q[1], zf + 0.05))
        v = _v(((q[2] - 0.5) * 7, 1.5 + 4 * q[3], 5 + 7 * q[4]))
        tt = tb
        p = p0 + v * tt + _v((0, -0.5 * 16 * tt * tt, 0))
        if p[1] < 0.03:
            # rest on the ground where it landed (approx)
            disc = v[1] ** 2 + 2 * 16 * (p0[1] - 0.03)
            tl = (v[1] + math.sqrt(max(disc, 0))) / 16
            p = p0 + v * tl
            p[1] = 0.03
            rot = (q[5] * 360, 90, 0)
        else:
            rot = (q[5] * 360 + 400 * tt * q[6], q[7] * 360 + 500 * tt, 0)
        s = 0.18 + 0.25 * q[8]
        Ml = trans(*p) @ mat_trs((0, 0, 0), rot)
        Bs = _B(M @ Ml)
        Bs.tri((-s / 2, -s / 2, 0), (s / 2, -s * 0.3, 0), (0, s / 2, 0), (200, 234, 255), unlit=True, alpha=0.75,
               cast=False, emit=0.5)
        out += Bs.items
    if tb < 0.25:
        k = 1 - tb / 0.25
        out.append(P.glow(_xf(M, ((WIN_X0 + WIN_X1) / 2, 3.4, zf + 0.6)), 3.5 * (0.6 + 0.6 * (1 - k)), (255, 236, 170), k))
    for j in range(3):
        out += P.puff(_xf(M, (-1.0 + 0.9 * j, 2.4 + 1.2 * j, zf + 0.8 + 0.3 * j)), 1.6, tb - 0.04 * j,
                      color=(236, 232, 226))


# =================================================================== CHIP BURST / FLOOD
def chip_burst(pos, t, n=60, seed=1, yaw=0.0, floor=None, spread=1.0, speed=1.0):
    """Bags blasting out of a machine front toward +Z (rotated by yaw). pos = centre of the machine window
    (world); floor = ground y (default pos y - 3.3). One RNG per bag; t = seconds since the burst."""
    if t < 0:
        return []
    p0 = _v(pos)
    fl = (p0[1] - 3.3) if floor is None else float(floor)
    R = rot_y(yaw)[:3, :3]
    g_ = 15.0
    out = []
    for i in range(int(n)):
        g = _rng(seed, i, 41)
        q = g.uniform(0, 1, 14)
        d = 0.18 * q[0]
        tt = t - d
        if tt <= 0:
            continue
        off = _v(((q[1] - 0.5) * 1.8, (q[2] - 0.5) * 3.0, 0.0))
        v = _v(((q[3] - 0.5) * 9.0 * spread, 2.0 + 6.5 * q[4], (6.0 + 9.0 * q[5]) * speed))
        p_start = off
        y0 = p0[1] + off[1]
        disc = v[1] ** 2 + 2 * g_ * (y0 - fl - 0.15)
        tl = (v[1] + math.sqrt(max(disc, 0.0))) / g_
        spin = _v(((q[6] - 0.5) * 1400, (q[7] - 0.5) * 900, (q[8] - 0.5) * 1400))
        r0 = _v((q[9] * 360, q[10] * 360, q[11] * 360))
        sc = 0.9 + 0.55 * q[12]
        if tt < tl:
            pl = p_start + v * tt + _v((0, -0.5 * g_ * tt * tt, 0))
            rot = r0 + spin * tt
            Ml = mat_trs((0, 0, 0), tuple(rot))
        else:
            land = p_start + v * tl + _v((0, -0.5 * g_ * tl * tl, 0))
            tau = tt - tl
            slide = (1 - math.exp(-4.0 * tau)) / 4.0
            pl = land + _v((v[0], 0, v[2])) * slide * 0.5
            pl[1] = fl - p0[1] + 0.13 * sc
            Ml = rot_y(r0[1] + spin[1] * tl * 0.3) @ rot_x(-90 if q[13] > 0.5 else 90)
        wp = p0 + R @ pl
        ci = int(q[13] * 600) % 6
        out += _inst(_bag_t(ci, 1), trans(*wp) @ rot_y(yaw) @ Ml @ scale_m(sc))
    return out


_FLOOD = {}


def _flood_layout(x0, x1, seed):
    key = (round(x0, 3), round(x1, 3), seed)
    L = _FLOOD.get(key)
    if L is not None:
        return L
    area = (x1 - x0) * 15.0
    n = int(min(640, max(80, area * 1.6)))
    bags = []
    D = 15.5
    nx = max(1, int(round(math.sqrt(n * (x1 - x0) / D))))
    nz = max(1, n // nx)
    n = nx * nz
    for i in range(n):
        g = _rng(seed, i, 53)
        q = g.uniform(0, 1, 10)
        q[0] = ((i % nx) + 0.15 + 0.7 * q[0]) / nx          # jittered grid: even coverage, no holes
        q[1] = ((i // nx) + 0.15 + 0.7 * q[1]) / nz
        # rot = (pitch, roll, yaw): fronts mostly face up / toward the street camera (+Z)
        bags.append({'x': x0 + (x1 - x0) * q[0], 'z': -0.5 + 15.5 * q[1], 'dy': q[2],
                     'rot': (-10 - 70 * q[3], (q[4] - 0.5) * 120, (q[5] - 0.5) * 110), 'sc': 1.5 + 0.8 * q[6],
                     'ci': int(q[7] * 6) % 6, 'ph': q[8], 'spin': q[9]})
    # sort far->near isn't needed; keep index order
    _FLOOD[key] = bags
    return bags


def flood_height(x, z, k, x0, x1):
    """Surface height of the chip mountain at (x, z) for progress k (0..1)."""
    k = _clamp(k)
    zs, ze = 0.0, 15.0
    zn = (z - zs) / (ze - zs)
    # final mountain: tall ridge over the road (z ~ 6), sloping onto both sidewalks; lumpy
    ridge = 8.5 * math.exp(-((z - 6.0) / 6.2) ** 2) + 1.2
    lump = 0.9 * math.sin(x * 0.55 + 1.3) * math.sin(z * 0.7) + 0.6 * math.sin(x * 0.23 + z * 0.4)
    ex = min(1.0, (x - x0) / 3.0, (x1 - x) / 3.0)
    H = max(0.0, (ridge + lump) * (0.55 + 0.45 * max(ex, 0.0)))
    # wave: front travels from the hero sidewalk (z 0) toward +Z; crest bump at the front
    front = -0.2 + 1.35 * k
    grow = _clamp((front - zn) / 0.35)
    crest = 2.2 * math.exp(-((zn - front + 0.12) / 0.12) ** 2) * (1 - k) * (k > 0.02)
    return H * _ease(grow) * (0.35 + 0.65 * k) + crest * grow


def chip_flood(x0, x1, k, t, seed=3):
    """Main Street (road z 3..11, both sidewalks) between x0 and x1 buried in chip bags. k 0..1. <= 900 items."""
    k = _clamp(k)
    if k <= 0:
        return []
    key = ('flood_full', round(x0, 3), round(x1, 3), seed)
    if k >= 1.0 and key in _FLOOD:
        return list(_FLOOD[key])
    bags = _flood_layout(x0, x1, seed)
    out = []
    # golden "loose chips" core mound: a grid of flattened spheres following the surface
    for gx in np.arange(x0 + 1.5, x1 - 1.0, 4.5):
        for gz in (1.0, 4.5, 8.0, 11.5, 14.0):
            h = flood_height(gx, gz, k, x0, x1)
            if h < 0.3:
                continue
            out.append({'kind': 'sphere', 'radius': 1.0, 'color': (242, 190, 64), 'cast': False,
                        'm': trans(gx, -0.3, gz) @ scale_m(3.0, max(h - 1.0, 0.2), 2.4)})
    for i, b in enumerate(bags):
        h = flood_height(b['x'], b['z'], k, x0, x1)
        if h < 0.25:
            continue
        y = h - 0.3 - 0.55 * b['dy']
        # bags near the moving front tumble/roll toward +Z
        zn = b['z'] / 15.0
        front = -0.2 + 1.35 * k
        act = _clamp(1 - (front - zn) / 0.45) if k < 1 else 0.0
        rot = b['rot']
        roll = rot[0] + act * (300 * t * (0.6 + b['spin']) + 140 * b['ph'])
        Ml = trans(b['x'], y, b['z'] + 0.6 * act) @ rot_y(rot[2]) @ rot_x(roll) @ rot_z(rot[1]) @ scale_m(b['sc'])
        out += _inst(_bag_t(b['ci'], 2), Ml)
    if k >= 1.0:
        _FLOOD[key] = out
        return list(out)
    return out


# =================================================================== COBWEBS
def _web_img(kind='corner'):
    key = ('web', kind)
    im = _TEX.get(key)
    if im is not None:
        return im
    N, S = 256, 3
    im = Image.new('RGBA', (N * S, N * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = (238, 240, 246, 235)
    if kind == 'corner':
        cx, cy = 6 * S, (N - 6) * S
        angs = [math.radians(a) for a in (2, 16, 31, 46, 60, 74, 88)]
        R = (N - 14) * S
        ends = [(cx + R * (0.92 + 0.08 * ((j * 7) % 3)) * math.cos(a), cy - R * (0.92 + 0.08 * ((j * 5) % 3)) * math.sin(a))
                for j, a in enumerate(angs)]
    else:
        cx, cy = N / 2 * S, N / 2 * S
        angs = [2 * math.pi * j / 11 + 0.1 * math.sin(j * 3) for j in range(11)]
        R = (N / 2 - 8) * S
        ends = [(cx + R * (0.85 + 0.15 * ((j * 7) % 3) / 2) * math.cos(a), cy - R * (0.85 + 0.15 * ((j * 5) % 3) / 2) * math.sin(a))
                for j, a in enumerate(angs)]
    for e in ends:
        d.line([(cx, cy), e], fill=col, width=3 * S)
    rings = 7
    segs = len(ends) - (1 if kind == 'corner' else 0)
    for r in range(1, rings + 1):
        f = r / (rings + 0.6)
        for j in range(segs):
            a = ends[j]
            b = ends[(j + 1) % len(ends)]
            pa = (cx + (a[0] - cx) * f, cy + (a[1] - cy) * f)
            pb = (cx + (b[0] - cx) * f, cy + (b[1] - cy) * f)
            mid = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
            ctrl = (mid[0] + (cx - mid[0]) * 0.18, mid[1] + (cy - mid[1]) * 0.18)
            pts = []
            for s in range(9):
                u = s / 8
                x = (1 - u) ** 2 * pa[0] + 2 * u * (1 - u) * ctrl[0] + u * u * pb[0]
                y = (1 - u) ** 2 * pa[1] + 2 * u * (1 - u) * ctrl[1] + u * u * pb[1]
                pts.append((x, y))
            if (r * 3 + j) % 11 == 5:
                pts = pts[:5]                 # a broken strand
            d.line(pts, fill=col, width=2 * S + (1 if r % 2 else 0))
    # dusty haze
    hz = Image.new('RGBA', im.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(hz)
    if kind == 'corner':
        hd.pieslice([cx - R * 0.8, cy - R * 0.8, cx + R * 0.8, cy + R * 0.8], -90, 0, fill=(225, 228, 236, 46))
    else:
        hd.ellipse([cx - R * 0.7, cy - R * 0.7, cx + R * 0.7, cy + R * 0.7], fill=(225, 228, 236, 40))
    hz = hz.filter(ImageFilter.GaussianBlur(14 * S))
    im = Image.alpha_composite(hz, im)
    # dark under-stroke so it reads on white/bright clothes
    sh = im.split()[3].filter(ImageFilter.GaussianBlur(2 * S)).point(lambda v: int(v * 0.45))
    dark = Image.new('RGBA', im.size, (60, 64, 78, 0))
    dark.putalpha(sh)
    im = Image.alpha_composite(dark, im)
    im = im.resize((N, N), Image.LANCZOS)
    _TEX[key] = im
    return im


def _web_quad(o, X, Y, kind='corner', alpha=0.95):
    """Textured web parallelogram: o = the web's corner (texture bottom-left), X/Y = edge vectors (world)."""
    o, X, Y = _v(o), _v(X), _v(Y)
    Z = _unit(np.cross(X, Y))
    M = _basis(o + X / 2 + Y / 2, X, Y, Z)
    return {'kind': 'quad', 'size': (1.0, 1.0), 'img': _web_img(kind), 'tex_key': ('web', kind), 'unlit': True,
            'cast': False, 'alpha': alpha, 'emit': 0.3, 'm': M}


def _cobweb(B, t, kw):
    kind = kw.get('kind', 'corner')
    s = float(kw.get('size', 1.0))
    o = _xf(B.M, (0, 0, 0))
    X = _xf(B.M, (s, 0, 0)) - o
    Y = _xf(B.M, (0, s, 0)) - o
    if kind == 'full':
        o = o - X / 2 - Y / 2
    B.items.append(_web_quad(o, X, Y, kind))


def _spider(pos, t=0.0):
    p = _v(pos)
    out = []
    Bk = (28, 26, 34)
    B = _B(trans(*p) @ rot_y(20 + 15 * math.sin(t * 1.3)))
    B.sph(0.13, (0, 0.02, -0.05), Bk, sc=(1, 0.9, 1.15))
    B.sph(0.08, (0, 0.0, 0.11), Bk)
    for sx in (-1, 1):
        B.sph(0.028, (sx * 0.035, 0.04, 0.18), (255, 255, 255), unlit=True)
        B.sph(0.014, (sx * 0.035, 0.04, 0.2), (0, 0, 0), unlit=True)
        for j in range(4):
            a = -45 + j * 30
            B.box((0.2, 0.025, 0.025), (sx * 0.14, -0.02, 0.06 - j * 0.06), Bk, rot=(sx * a * 0.6, 0, -sx * 35),
                  bevel=False)
    return B.items


def cobwebbed(style, pose, t=0.0, spider=True):
    """Cobwebs draped on both shoulders (corner webs between head side and shoulder, a web over each shoulder
    top), one sagging strand from head to shoulder and a tiny spider on a thread. Any pose (avatar matrices)."""
    import avatar as A
    st, p = A._resolve(style, pose)
    U = A._root(p) @ A._upper(p)
    Hm = U @ A._head_local(p)
    out = []
    for side, sign in (('r', 1.0), ('l', -1.0)):
        Ab = A._arm_base(p, side)
        corner = _v(A._pt(U, sign * 0.68, 4.0, 0.42))
        tip = _v(A._pt(Ab, sign * 0.5, -0.05, 0.42))
        head = _v(A._pt(Hm, sign * 0.6, 0.15, 0.25))
        # vertical corner web (front plane) neck -> shoulder tip / head side
        out.append(_web_quad(corner, tip - corner, head - corner, 'corner'))
        # back one too (seen from behind / side)
        cb = _v(A._pt(U, sign * 0.68, 4.0, -0.42))
        tb_ = _v(A._pt(Ab, sign * 0.5, -0.05, -0.42))
        hb = _v(A._pt(Hm, sign * 0.6, 0.15, -0.25))
        out.append(_web_quad(cb, tb_ - cb, hb - cb, 'corner', 0.8))
        # web over the shoulder top, drooping off the front edge of the arm
        a0 = _v(A._pt(Ab, -sign * 0.45, 0.02, 0.5))
        a1 = _v(A._pt(Ab, sign * 0.52, 0.02, 0.5))
        dn = _v(A._pt(Ab, sign * 0.52, -1.0, 0.53))
        out.append(_web_quad(dn, a0 - a1, a1 - dn, 'corner', 0.9))
        # strands: head -> shoulder tip (sagging), and one across the arm
        out += _strand(head + _v((0, 0, 0.02)), tip + _v((0, 0, 0.02)), 0.35, 0.016)
        out += _strand(_v(A._pt(Hm, sign * 0.55, 0.45, 0.0)), _v(A._pt(Ab, sign * 0.5, -0.6, 0.0)), 0.3, 0.013)
    if spider:
        Ab = A._arm_base(p, 'r')
        cands = [_v(A._pt(Ab, x, -1.3, z)) for (x, z) in ((0.5, 0), (-0.5, 0), (0, 0.5), (0, -0.5))]
        top = min(cands, key=lambda c: c[1])
        L = 1.1 + 0.06 * math.sin(t * 2.0)
        sp = top + _v((0.04 * math.sin(t * 1.7), -L, 0.0))
        out += _strand(top, sp + _v((0, 0.1, 0)), 0.0, 0.01, n=1)
        out += _spider(sp, t)
    return out


def _strand(a, b, sag, r, n=5):
    """Thin silk thread a -> b drooping by sag (n cylinders, no shadow)."""
    a, b = _v(a), _v(b)
    pts = [a + (b - a) * (j / n) + _v((0, -sag * math.sin(math.pi * j / n), 0)) for j in range(n + 1)]
    out = []
    for j in range(n):
        Ms, L = _seg(pts[j], pts[j + 1])
        out.append({'kind': 'cyl', 'radius': r, 'height': L + r, 'segments': 5, 'color': (240, 242, 248),
                    'emit': 0.35, 'cast': False, 'm': Ms})
    return out


# =================================================================== SNEEZE GUST
def _gust_env(t):
    if t < 0 or t > 1.6:
        return 0.0
    if t < 0.15:
        return _ease(t / 0.15)
    if t < 0.8:
        return 1.0
    return 1 - _ease((t - 0.8) / 0.8)


def sneeze_gust(pos, dir, t, length=16.0, spread=22.0, seed=5):
    """Cartoon hurricane sneeze blasting from pos along dir. t = s since the ACHOO (peak 0.15, gone 1.6)."""
    e = _gust_env(t)
    if e <= 0:
        return []
    p0 = _v(pos)
    X = _unit(_v(dir))
    ref = _v((0, 1, 0)) if abs(X[1]) < 0.9 else _v((1, 0, 0))
    Y = _unit(np.cross(X, ref))
    Z = np.cross(X, Y)
    tan = math.tan(math.radians(spread))
    out = []
    reach = length * _ease(_clamp(t / 0.22))

    def at(s, phi, rr):
        rad = 0.25 + tan * s * rr
        return p0 + X * s + (Y * math.cos(phi) + Z * math.sin(phi)) * rad
    # translucent wind cone (apex at the nose) - the silhouette of the blast
    Lc = max(reach, 0.5)
    for (ang, al, col) in ((spread * 1.0, 0.3, (214, 236, 255)), (spread * 0.55, 0.32, (250, 252, 255))):
        rad = math.tan(math.radians(ang)) * Lc + 0.3
        Mc = _basis(p0 + X * (Lc / 2), Y, -X, np.cross(Y, -X))      # local +Y = -dir: apex (at +h/2) at the nose
        out.append({'kind': 'cone', 'radius': rad, 'height': Lc, 'segments': 28, 'color': col, 'alpha': al * e,
                    'unlit': True, 'cast': False, 'emit': 0.4, 'm': Mc})
    # blast ring + flash at the nose
    if t < 0.4:
        k = 1 - t / 0.4
        out.append(P.glow(p0 + X * 0.6, 1.4 + 2.0 * (1 - k), (220, 240, 255), 0.9 * k))
    out += P.puff(p0 + X * 0.8, 2.2, min(t * 1.3, 0.9), color=(244, 250, 255))
    # wind streaks
    for i in range(44):
        g = _rng(seed, i, 61)
        q = g.uniform(0, 1, 6)
        phi = 2 * math.pi * q[0]
        rr = 0.25 + 0.85 * q[1]
        ln = 2.0 + 3.0 * q[2]
        sp = 22 + 14 * q[3]
        s = (q[4] * length + sp * t) % (length + ln)
        if s - ln > reach:
            continue
        a = at(max(s - ln, 0.0), phi, rr)
        b = at(min(s, reach), phi, rr)
        fade = e * (1 - _clamp((s - length * 0.75) / (length * 0.3)))
        if fade <= 0.02:
            continue
        col = (255, 255, 255) if i % 3 else (170, 214, 255)
        out += P.trail(a, b, 0.3 + 0.3 * q[5], col, alpha=min(1.0, fade * 1.2))
    # swirl spirals (the hurricane)
    for h in range(3):
        ph0 = 2 * math.pi * h / 3
        prev = None
        for j in range(12):
            s = 0.8 + j * reach / 12.5
            phi = ph0 + s * 0.55 - t * 9.0
            q_ = at(s, phi, 0.75)
            if prev is not None:
                out += P.trail(prev, q_, 0.22 + 0.035 * j, (236, 246, 255), fade=False, alpha=e * (1 - j / 13))[:1]
            prev = q_
    # puffs streaming outward
    img = P._radial('puff', (240, 248, 255))
    for i in range(18):
        g = _rng(seed, i, 67)
        q = g.uniform(0, 1, 4)
        s = (q[0] * length + 15 * t) % length
        if s > reach:
            continue
        c = at(s, 2 * math.pi * q[1], 0.5 * q[2])
        sz = 1.6 + 0.45 * s
        out.append(P._bb(c, sz, img, ('fx_puff', (240, 248, 255)), roll=90 * q[3] + 40 * t,
                         alpha=e * 0.85 * (1 - s / length) ** 0.7, blend=None, emit=0.3))
    # droplets
    for i in range(26):
        g = _rng(seed, i, 71)
        q = g.uniform(0, 1, 6)
        t0 = 0.25 * q[0]
        tt = t - t0
        if tt <= 0 or tt > 1.2:
            continue
        phi = 2 * math.pi * q[1]
        d = _unit(X + (Y * math.cos(phi) + Z * math.sin(phi)) * tan * q[2] * 1.3)
        v = d * (13 + 9 * q[3])
        pp = p0 + X * 0.4 + v * tt + _v((0, -4.9 * tt * tt, 0))
        out.append({'kind': 'sphere', 'radius': 0.06 + 0.06 * q[4], 'color': (140, 200, 255), 'emit': 0.35,
                    'cast': False, 'm': trans(*pp) @ scale_m(1, 1, 1)})
    return out


# =================================================================== CAKE RIG (the S01 gag)
GAP = 0.3                       # the ONE INCH (exaggerated): tray bottom above the tablecloth
CLOTH_TOP = TABLE_TOP + 0.06    # 2.96
TRAY_TOP = CLOTH_TOP + GAP + TRAY_T      # 3.40  (= cake origin height while held)
RIG_CX = 1.2                    # cake centre along the table (local +X = the baker's end)
_STYLE_FALLBACK = 'town5'


def _style_ok(style):
    try:
        import avatar as A
        A._style(style)
        return style
    except Exception:
        return _STYLE_FALLBACK


def _solve_grip(style, base, targets, iters=14):
    """Adjust arm (fwd, side) of both arms and the feet x so the fists reach targets (local frame)."""
    import avatar as A
    pose = dict(base)
    for side, tgt in (('r', targets['r']), ('l', targets['l'])):
        fwd, sd = pose['arm_' + side]
        for _ in range(iters):
            pose['arm_' + side] = (fwd, sd)
            h = A.hand_matrix(style, pose, side)[:3, 3]
            ey = tgt[1] - h[1]
            pose['arm_' + side] = (fwd + 2.0, sd)
            h2 = A.hand_matrix(style, pose, side)[:3, 3]
            pose['arm_' + side] = (fwd, sd + 2.0)
            h3 = A.hand_matrix(style, pose, side)[:3, 3]
            J = np.array([[(h2[1] - h[1]) / 2.0, (h3[1] - h[1]) / 2.0],
                          [(h2[2] - h[2]) / 2.0, (h3[2] - h[2]) / 2.0]])
            e = np.array([ey, tgt[2] - h[2]])
            try:
                dlt = np.linalg.solve(J, e)
            except np.linalg.LinAlgError:
                break
            dlt = np.clip(dlt, -15, 15)
            fwd, sd = fwd + float(dlt[0]), sd + float(dlt[1])
            if abs(e[0]) + abs(e[1]) < 0.004:
                break
        pose['arm_' + side] = (fwd, sd)
    return pose


def cake_rig(pos=(0.0, 0.0, 0.0), yaw=0.0, k=0.0, t=0.0, style='baker', face=None, bird=False):
    """THE HOOK. Table + tray + cake held ONE INCH (0.3) above the tablecloth by the baker at the table's +X end
    (local frame; yaw rotates the whole rig about pos = table centre on the ground).
    k: 0 hanging/wobbling (lean grows to k 0.3), 0.3..0.55 the stack tips off the tray toward -X, 0.55..1 splat.
    -> {'items' (table, tray, cake/splat; NOT the baker), 'pose' (baker pose, world), 'base', 'table_top',
        'gap_point', 'top' (bird perch on the top tier, None after k 0.3), 'tray' (tray top centre), 'm' (rig 4x4)}"""
    import avatar as A
    k = _clamp(float(k))
    st = _style_ok(style)
    M = mat_trs(pos, (yaw, 0, 0))
    tr_y = TRAY_TOP + 0.018 * math.sin(2 * math.pi * 7.3 * t) * (1 if k < 0.55 else 0.3)
    Mtray = M @ trans(RIG_CX, tr_y, 0)
    items = list(_inst(_cached(('table',), _picnic_table), M))
    items += _inst(_cached(('tray',), _templ_tray), Mtray)
    items.append(blob_shadow(tuple(_xf(M, (RIG_CX, CLOTH_TOP + 0.005, 0))), TRAY_R * 0.92, 0.42))
    top = None
    s1 = _clamp(k / 0.3)
    if k < 0.3:
        lean = 3.0 + 20.0 * _ease(s1) + (3.0 if bird else 0.0)
        amp = 1.0 + 0.7 * s1
        Mc = Mtray
        items += _cake_items(Mc, 0.0, lean, t, amp)
        _, tf = cake_frames(0.0, lean, t, amp)
        top = tuple(float(v) for v in _xf(Mc @ tf, (0.28, 0.0, 0.3)))
    elif k < 0.55:
        u = _ease((k - 0.3) / 0.25)
        Mc = Mtray @ trans(-0.6 * u, 0, 0)
        items += _cake_items(Mc, 60.0 * u, 23.0 + 1.0 * u, t, 1.7 * (1 - u))
    else:
        k2 = (k - 0.55) / 0.45
        Mc = M @ trans(RIG_CX - 0.6, TRAY_TOP, 0)
        te = (RIG_CX - 0.6) + TABLE_L / 2 + 0.25
        items += _splat_items(Mc, k2, table_end=te, floor=-(GAP + TRAY_T), drop=CLOTH_TOP, tilt0=60.0, lean0=24.0,
                              table_w=TABLE_W / 2 + 0.25)
    # baker: stands at the +X end facing -X, leaning in, fists on the tray rim
    gx = RIG_CX + TRAY_R - 0.15
    lunge = _ease(_clamp((k - 0.25) / 0.3))
    trem = 1.6 * math.sin(2 * math.pi * 8.1 * t) if k < 0.6 else 0.0
    bend = 8.0 + 5 * s1 + 12 * lunge + trem * 0.3
    base = {'pos': (gx + 2.0, 0.0, 0.0), 'yaw': -90.0, 'bend': bend,
            'arm_l': (60.0, -12.0), 'arm_r': (60.0, -12.0), 'leg_l': (16.0 * lunge, 0), 'leg_r': (-12.0 * lunge, 0),
            'head_pitch': -0.7 * bend - 6.0, 'head_yaw': 18.0 * (1 - lunge), 'face': face or ('panic' if k < 0.6 else 'shocked'),
            'sweat': 3, 'look': (0.0, 0.5)}
    if 'boots' not in base and st == _STYLE_FALLBACK:
        base['boots'] = None
    # local-frame solve (pose yaw is local here; converted to world below)
    tgt = {'r': (gx, tr_y - TRAY_T / 2 + 0.05, -0.7), 'l': (gx, tr_y - TRAY_T / 2 + 0.05, 0.7)}
    # hand side naming: facing -X, the character's 'r' (+X body side) points to local +Z... compute both
    pl = dict(base)
    hr = A.hand_matrix(st, pl, 'r')[:3, 3]
    if hr[2] > 0:
        tgt = {'r': tgt['l'], 'l': tgt['r']}
    # move feet so the reach is right: iterate feet x a couple of times
    for _ in range(3):
        pl = _solve_grip(st, pl, tgt)
        hx = 0.5 * (A.hand_matrix(st, pl, 'r')[0, 3] + A.hand_matrix(st, pl, 'l')[0, 3])
        pl['pos'] = (pl['pos'][0] + (gx - hx), 0.0, 0.0)
    pl = _solve_grip(st, pl, tgt)
    # to world
    fp = _xf(M, pl['pos'])
    pose = dict(pl)
    pose['pos'] = tuple(float(v) for v in fp)
    pose['yaw'] = pl['yaw'] + yaw
    return {'items': items, 'pose': pose, 'style': st,
            'base': tuple(float(v) for v in _xf(M, (RIG_CX, TRAY_TOP, 0))),
            'table_top': tuple(float(v) for v in _xf(M, (0, CLOTH_TOP, 0))),
            'gap_point': tuple(float(v) for v in _xf(M, (RIG_CX, CLOTH_TOP + GAP / 2, TRAY_R * 0.92))),
            'tray': tuple(float(v) for v in _xf(Mtray, (0, 0, 0))), 'top': top, 'm': M}


def _templ_tray(B):
    _tray(B, 0.0, {})


# =================================================================== PICNIC DRESSING + LANDMARKS
def _dressing(B):
    poles = [(-7.8, -3.6), (9.4, -3.2)]
    tops = []
    for (x, z) in poles:
        B.cyl(0.14, 7.6, (x, 3.8, z), (250, 250, 246), seg=10)
        B.sph(0.24, (x, 7.7, z), (255, 200, 60), emit=0.15)
        tops.append(_v((x, 7.3, z)))
        # balloon bunch tied to the pole
        for j, (dx, dy, dz) in enumerate(((0.5, 8.6, 0.2), (-0.3, 8.9, -0.1), (0.15, 9.4, 0.3))):
            col = PASTELS[(j + int(x)) % len(PASTELS)]
            B.sph(0.42, (x + dx, dy, z + dz), col, sc=(1, 1.15, 1), emit=0.08)
            B.cyl(0.012, dy - 0.45 - 7.3, (x + dx, (dy - 0.45 + 7.3) / 2, z + dz), (240, 240, 240), seg=4)
    a, b = tops
    n = 22
    for k in range(n + 1):
        u = k / n
        p = a + (b - a) * u + _v((0, -1.0 * math.sin(math.pi * u), 0))
        if k < n:
            u2 = (k + 1) / n
            p2 = a + (b - a) * u2 + _v((0, -1.0 * math.sin(math.pi * u2), 0))
            mid = (p + p2) / 2
            B.tri(p + _v((0, 0, 0.02)), p2 + _v((0, 0, 0.02)), mid + _v((0, -0.62, 0.02)), BUNT[k % len(BUNT)])
    for k in range(n):
        u, u2 = k / n, (k + 1) / n
        p = a + (b - a) * u + _v((0, -1.0 * math.sin(math.pi * u), 0))
        p2 = a + (b - a) * u2 + _v((0, -1.0 * math.sin(math.pi * u2), 0))
        Mseg, L = _seg(p, p2)
        B.items.append({'kind': 'cyl', 'radius': 0.025, 'height': L, 'segments': 5, 'color': (250, 250, 250),
                        'm': B.M @ Mseg})


def _seg(a, b):
    a, b = _v(a), _v(b)
    d = b - a
    L = float(np.linalg.norm(d))
    y = d / (L + 1e-12)
    ref = _v((0, 0, 1)) if abs(y[2]) < 0.9 else _v((1, 0, 0))
    x = _unit(np.cross(y, ref))
    z = np.cross(x, y)
    return _basis((a + b) / 2, x, y, z), L


def picnic_dressing(pos=None, yaw=None):
    """Party dressing behind the picnic table (rig frame): two white poles with pastel balloon bunches and a
    sagging string of pastel pennants ~6 high behind the cake (reads in CAMS['cake_wide']). ~95 items, cached."""
    pos = FOOD['picnic'] if pos is None else pos
    yaw = FOOD['yaw']['picnic'] if yaw is None else yaw
    return _inst(_cached(('dressing',), _dressing), mat_trs(pos, (yaw, 0, 0)))


SW_Y = 0.08
FOOD = {
    'picnic': (-12.0, 0.0, -58.0),            # cake_rig pos: table centre on the park grass (yaw 30)
    'baker': (-7.56, 0.0, -60.56),            # where cake_rig stands him at k=0 (approx; use rig['pose'])
    'vending': (2.5, SW_Y, 0.9),              # hero machine: Milo's sidewalk, back on the lawn edge, front z 1.9
    'vend_guy': (2.5, SW_Y, 2.85),            # stand point in front of the machine (yaw 180 = facing it)
    'vend_guy_side': (-1.6, SW_Y, 0.25),      # at its left side, gripping the side panel (yaw 90)
    'sneezer': (7.6, SW_Y, 1.5),              # 5.1 units +X along the sidewalk
    'vending2': (-16.5, SW_Y, 0.9),           # Grandma's sidewalk
    'vending3': (-27.0, SW_Y, 0.9),           # Grandma's sidewalk, west end
    'flood_x': (-34.0, 16.0),                 # chip_flood(x0, x1, ...) span used by CAMS['flood']
}
FOOD['yaw'] = {'picnic': 30.0, 'baker': -60.0, 'vending': 0.0, 'vend_guy': 180.0, 'vend_guy_side': 90.0,
               'sneezer': -35.0, 'vending2': 0.0, 'vending3': 0.0}


def window_center(pos, yaw=0.0):
    """World xyz of a vending machine's window centre (chip_burst origin)."""
    return tuple(float(v) for v in _xf(mat_trs(pos, (yaw, 0, 0)), ((WIN_X0 + WIN_X1) / 2, (WIN_Y0 + WIN_Y1) / 2, VD / 2)))


def stuck_bag_point(pos, yaw=0.0, swing=0.0):
    """World xyz of the stuck bag's centre (for the 99% sticker / punch-in)."""
    M = mat_trs(pos, (yaw, 0, 0)) @ stuck_bag_m(swing, 1.0)
    return tuple(float(v) for v in _xf(M, (0, 0, 0)))


def sneeze_pose(pos=None, yaw=None, k=0.0):
    """The sneezer frozen leaning back mid-sneeze (k=0) .. snapped forward ACHOO (k=1). Faces: set 'face'."""
    pos = FOOD['sneezer'] if pos is None else pos
    yaw = FOOD['yaw']['sneezer'] if yaw is None else yaw
    k = _clamp(k)
    return {'pos': tuple(pos), 'yaw': yaw, 'bend': -12 + 30 * k, 'head_pitch': -32 + 24 * k,
            'arm_r': (70 - 50 * k, 25 - 10 * k), 'arm_l': (20 - 5 * k, 10), 'face': 'eyes_shut' if k < 0.5 else 'scream',
            'flush': 0.6 * (1 - k), 'leg_l': (6 * k, 0), 'leg_r': (-6 * k, 0)}


def sneeze_origin(style, pose):
    """-> (pos, dir) for sneeze_gust: just in front of the face, along the face direction."""
    M, s = P._head_m(style, pose)
    d = _v(M[:3, 2]).copy()
    d[1] = max(min(d[1], 0.1), -0.12)          # keep the blast roughly level (it travels down the street)
    d = _unit(d)
    return tuple(float(v) for v in (M[:3, 3] + d * 0.75 * s - M[:3, 1] * 0.15 * s)), tuple(float(v) for v in d)


CAMS = {
    # frame 0 (S01 b1): whole cake + tray + gap + baker (face ~ (745, 1205) px, gap ~ (520, 1405) px); the cake
    # rises through the caption band, topper ~ y 300. Low camera (y 3.6) so the gap shows sky/grass through it.
    'cake_wide': {'pos': (-10.6, 3.6, -43.6), 'target': (-9.6, 6.6, -59.5), 'fov': 52},
    # b3: extreme close on the one-inch gap at the tray's front rim (gap ~ screen centre)
    'cake_gap': {'pos': (-9.0, 3.3, -51.9), 'target': (-9.95, 3.12, -56.75), 'fov': 30},
    # drop1: the baker's face big, the top-heavy cake swaying over him (low, looking up)
    'cake_face': {'pos': (-6.8, 3.07, -51.47), 'target': (-9.3, 7.0, -60.97), 'fov': 62},
    # the splat aftermath: baker with the empty tray + the heap across the table end and the grass
    'cake_splat': {'pos': (-24.0, 7.0, -41.0), 'target': (-12.5, 3.5, -57.5), 'fov': 54},
    # S02 b3: the red machine + a guy shaking it (stand him at FOOD['vend_guy_side'])
    'vend': {'pos': (1.8, 4.3, 14.8), 'target': (1.0, 3.2, 0.9), 'fov': 42},
    # punch-in on the stuck bag behind the glass
    'vend_bag': {'pos': (1.75, 3.35, 5.2), 'target': (1.9, 3.05, 1.2), 'fov': 40},
    # S02 b4: the frozen sneezer + cobwebs (medium)
    'sneezer': {'pos': (4.6, 4.97, 13.5), 'target': (7.6, 4.0, 1.5), 'fov': 44},
    # S10 b2: the ACHOO from the front-left: the gust blasts toward/past the camera down the street
    'sneeze_gust': {'pos': (0.0, 4.0, 22.0), 'target': (4.5, 4.5, 5.93), 'fov': 50},
    # S10 b1: street view of the chip mountain (far lawn, elevated)
    'flood': {'pos': (12.0, 11.0, 22.0), 'target': (-8.0, 4.0, 4.0), 'fov': 54},
}


# =================================================================== builders / prop()
_BUILDERS = {
    'cake': _cake,
    'cake_splat': _cake_splat,
    'cake_tray': _tray,
    'picnic_table': _picnic,
    'vending': _vending,
    'chip_bag': _chip_bag,
    'cobweb': _cobweb,
}
assert set(_BUILDERS) == set(PROP_NAMES)


def prop(name, m=None, pos=None, rot=(0, 0, 0), scale=1.0, t=0.0, **kw):
    """Items for prop `name` (see module docstring), placed by 4x4 m or pos/rot(yaw,pitch,roll), scaled."""
    if name not in _BUILDERS:
        if name in P.PROP_NAMES:
            return P.prop(name, m=m, pos=pos, rot=rot, scale=scale, t=t, **kw)
        raise ValueError('unknown prop %r (have %s)' % (name, ', '.join(PROP_NAMES)))
    B = _B(_place(m, pos, rot, scale))
    _BUILDERS[name](B, float(t), kw)
    return B.items


for _n, _f in _BUILDERS.items():
    P._BUILDERS.setdefault(_n, _f)
