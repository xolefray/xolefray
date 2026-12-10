"""props_fog.py - causeway props for "The Fog Horn" (owner: PROPS agent).

CONTRACT (names fixed by briefs/BRIEF.md; same placement convention as props.prop / props_misc.py)
    prop(name, m=None, pos=None, rot=(0,0,0), scale=1.0, t=0.0, **kw) -> [engine items]
        placement: a 4x4 'm' OR pos + rot (yaw, pitch, roll) [+ uniform or (sx,sy,sz) scale].
        Origin and axes per prop (see PROPS). +Y up, front = +Z. 't' (seconds) is accepted for animation hooks.
    PROP_NAMES                                          tuple of every name prop() accepts

    Importing this module registers these names in props.py's builder table (setdefault, like props_pt.py),
    so avatar pose['prop_r'] / ['prop_l'] = {'name': 'red_flashlight', ...} works. Import it before any avatar
    holds one of these props (avatar falls back to a grey box if the name is unknown).

PROPS (sizes in world units; avatar = 5.2 tall, head ~1.2 wide, fist ~1 wide)
    crab_cage     boxy wire-mesh crab trap 1.6 wide x 1.0 tall x 1.0 deep: dark-green frame and bar grid on every
                  face, wooden base slats, rope tied to a top corner. origin = bottom centre.
                  kw open=0..1 swings the lattice top door up (hinged at the back edge; 1 = stands upright).
    rope_coil     thick tan rope coiled flat, 1.24 across, 4 stacked rings + a loose tail. origin = bottom centre.
    red_flashlight  chunky blocky torch 0.86 long: red body, black grip rings, black bezel, big red lens.
                  origin = grip (lower third of the body); lens points along the prop's +Y.
                  kw on=1 (lens emit + red glow sprite; 0 = dark lens), beam=0..1 (soft additive red cone
                  forward from the lens, length 3.0).
                  HELD (lens forward when the arm hangs): pose['prop_r'] = {'name': 'red_flashlight',
                    'rot': (0, 90, 0), 'offset': (0, 0, 0)}. Arm forward (arm_r (90, 0)): rot (0, 0, 180).
    rifle         dark bolt-action rifle 3.35 long: walnut stock and fore-end, dark steel receiver, barrel, iron
                  sights, bolt handle. origin = grip (trigger area); barrel along +Y, stock toward -Y, sight on +Z.
                  HELD, arm forward (arm_r (90, 0)): pose['prop_r'] = {'name': 'rifle', 'rot': (0, 0, 180),
                  'offset': (0, 0, 0)} (barrel forward, sight up, stock back toward the shoulder).
    lever         steel gate lever on a 1.2 square base plate, handle 1.6 with a red ball knob, pivot on the base
                  (axis X). kw k=0..1: 0 handle up, 1 pulled down and forward. origin = bottom centre.
    trap_crate    1.2 cube wooden crate (plank slats, corner posts), a coiled rope on top with a loose end over
                  the front, two round orange floats on the lid. origin = bottom centre.

SHEET / TEST: tests/props/sheet.py -> tests/props/props_sheet.png (every prop) and tests/props/held.png
(milo holding the flashlight and the rifle).
"""
import math

from engine import trans, rot_x, rot_z, mat_trs
import props as P
from props import _B, _place, _xf, _clamp

# ----------------------------------------------------------------- palette
TRAP_GREEN = (44, 92, 62)           # wire-mesh bars
TRAP_GREEN_LO = (28, 64, 44)        # frame posts and rails
SLAT = (170, 116, 64)               # base slats and crate planks
SLAT_LO = (120, 78, 40)             # crate corners, dark wood
ROPE = (202, 166, 110)
ROPE_LO = (168, 130, 84)
RED = (216, 30, 36)
RED_BEZEL = (176, 18, 24)
BLACK = (30, 30, 36)
LENS = (255, 74, 60)
STEEL = (128, 136, 148)
STEEL_HI = (184, 190, 202)
STEEL_LO = (84, 90, 102)
GUN = (62, 66, 76)
GUN_LO = (40, 42, 50)
WALNUT = (128, 74, 36)
WALNUT_HI = (158, 102, 54)
KNOB = (230, 36, 36)
ORANGE = (255, 124, 26)
WHITE = (250, 250, 252)
CRATE = (186, 132, 74)
CRATE_LO = (134, 90, 48)

PROP_NAMES = ('crab_cage', 'rope_coil', 'red_flashlight', 'rifle', 'lever', 'trap_crate')


# ----------------------------------------------------------------- helpers
def _tube_local(B, pts, r, colors):
    """Rope/tube through LOCAL points (transformed to world with B.M)."""
    return P._tube([_xf(B.M, p) for p in pts], r, colors)


# ----------------------------------------------------------------- crab_cage
def _crab_cage(B, t, kw):
    op = _clamp(float(kw.get('open', 0.0)))
    W, H, D = 1.6, 1.0, 1.0
    hw, hd = W / 2, D / 2
    bar = 0.03
    base_y = 0.14                       # bottom rails sit above the slats
    # wooden base slats along X, and two runners along Z underneath the frame
    for z in (-0.36, 0.0, 0.36):
        B.box((W + 0.12, 0.1, 0.16), (0, 0.05, z), SLAT, bevel=False)
    for x in (-0.66, 0.66):
        B.box((0.2, 0.1, D + 0.12), (x, 0.05, 0), SLAT_LO, bevel=False)
    # frame: four corner posts + bottom and top rails
    for sx in (-1, 1):
        for sz in (-1, 1):
            B.box((0.08, H, 0.08), (sx * hw, H / 2, sz * hd), TRAP_GREEN_LO, bevel=False)
    for sz in (-1, 1):
        B.box((W, 0.08, 0.08), (0, base_y, sz * hd), TRAP_GREEN_LO, bevel=False)
        B.box((W, 0.08, 0.08), (0, H - 0.04, sz * hd), TRAP_GREEN_LO, bevel=False)
    for sx in (-1, 1):
        B.box((0.08, 0.08, D), (sx * hw, base_y, 0), TRAP_GREEN_LO, bevel=False)
        B.box((0.08, 0.08, D), (sx * hw, H - 0.04, 0), TRAP_GREEN_LO, bevel=False)
    # wire-mesh grid on the front and back (x-bars every 0.2, y-bars at 3 heights)
    ymid = (base_y + H) / 2
    gh = H - base_y
    for sz in (-1, 1):
        z = sz * hd
        for i in range(-3, 4):
            B.box((bar, gh, bar), (i * 0.2, ymid, z), TRAP_GREEN, bevel=False)
        for y in (0.36, 0.58, 0.80):
            B.box((W, bar, bar), (0, y, z), TRAP_GREEN, bevel=False)
    # side faces (z-bars every 0.2, y-bars at 3 heights)
    for sx in (-1, 1):
        x = sx * hw
        for i in range(-2, 3):
            B.box((bar, gh, bar), (x, ymid, i * 0.2), TRAP_GREEN, bevel=False)
        for y in (0.36, 0.58, 0.80):
            B.box((bar, bar, D), (x, y, 0), TRAP_GREEN, bevel=False)
    # top door: lattice panel in its own frame, hinged on the back top edge (local z = 0 at the hinge)
    door = B.sub(trans(0, H, -hd) @ rot_x(-100.0 * op))
    for sx in (-1, 1):
        door.box((0.06, 0.06, D), (sx * (hw - 0.03), 0.0, hd), TRAP_GREEN_LO, bevel=False)
    door.box((W, 0.06, 0.06), (0, 0.0, 0.03), TRAP_GREEN_LO, bevel=False)          # hinge edge
    door.box((W, 0.06, 0.06), (0, 0.0, D - 0.03), TRAP_GREEN_LO, bevel=False)      # free edge
    for i in range(-3, 4):
        door.box((bar, bar, D), (i * 0.2, 0.0, hd), TRAP_GREEN, bevel=False)
    for z in (0.25, 0.5, 0.75):
        door.box((W, bar, bar), (0, 0.0, z), TRAP_GREEN, bevel=False)
    door.box((0.14, 0.07, 0.1), (0, 0.04, D - 0.02), BLACK, bevel=False)           # latch hook
    # rope tied to the front-right top corner post, trailing out and down
    knot = (hw, H + 0.06, hd - 0.05)
    pts = [knot, (hw + 0.06, H + 0.45, hd - 0.1), (hw + 0.28, H + 0.7, hd - 0.3),
           (hw + 0.48, H + 0.3, hd - 0.42), (hw + 0.58, H - 0.2, hd - 0.5)]
    B.items.extend(_tube_local(B, pts, 0.03, [ROPE, ROPE_LO]))
    B.sph(0.05, knot, ROPE_LO)


# ----------------------------------------------------------------- rope_coil
def _rope_coil(B, t, kw):
    R = 0.5
    r = 0.12
    rings = 4
    tops = []
    for k in range(rings):
        y = r + 2 * r * k                   # rings touch: 0.24 apart for r 0.12
        col = (ROPE, ROPE_LO)[k % 2]
        cx, cz = 0.02 * k, -0.01 * k         # each turn sits a touch off the last: reads as a coil
        pts = []
        for i in range(17):
            a = 2 * math.pi * i / 16
            pts.append((cx + R * math.cos(a), y + 0.02 * math.sin(2 * a), cz + R * 0.94 * math.sin(a)))
        B.items.extend(_tube_local(B, pts, r, [col]))
        tops.append((pts[0], y))
    # loose tail trailing off the top turn, down to the ground
    y_top = r + 2 * r * (rings - 1)
    tail = [(R, y_top, 0.0), (R + 0.28, y_top + 0.02, 0.14), (R + 0.52, y_top - 0.02, 0.10),
            (R + 0.66, 0.5, 0.26), (R + 0.72, r, 0.42)]
    B.items.extend(_tube_local(B, tail, r * 0.9, [ROPE_LO, ROPE]))


# ----------------------------------------------------------------- red_flashlight
FL_LENS_Y = 0.84


def _red_flashlight(B, t, kw):
    on = _clamp(float(kw.get('on', 1.0)))
    beam = _clamp(float(kw.get('beam', 0.0)))
    # butt cap and grip zone (red body with two black grip rings)
    B.rcyl(0.17, 0.07, (0, 0.035, 0), BLACK, rnd=0.03, seg=18)
    B.rcyl(0.22, 0.42, (0, 0.28, 0), RED, rnd=0.05, seg=20)
    for y in (0.13, 0.42):
        B.rcyl(0.236, 0.06, (0, y, 0), BLACK, rnd=0.02, seg=20)
    # upper body (red) and the black bezel the lens sits in
    B.rcyl(0.21, 0.22, (0, 0.61, 0), RED, rnd=0.05, seg=20)
    B.rcyl(0.27, 0.12, (0, 0.74, 0), BLACK, rnd=0.03, seg=22)
    # the big lens: emissive, so it reads as a light even in shade
    B.cyl(0.2, 0.05, (0, FL_LENS_Y, 0), LENS, seg=18, emit=0.5 + 0.5 * on)
    if on > 0.0:
        B.items.append(_glow_item(B, FL_LENS_Y + 0.05, 0.9, (255, 56, 48), on))
    if beam > 0.0:
        # two nested cones: apex at the lens, base 3 units forward (cone apex is local +h/2, so flip about X)
        L = 3.0
        for rad, a in ((0.42, 0.20), (0.95, 0.09)):
            B._add({'kind': 'cone', 'radius': rad, 'height': L, 'segments': 16, 'color': (255, 40, 40),
                    'unlit': True, 'blend': 'add', 'alpha': a * beam, 'cast': False,
                    'm': B.M @ trans(0, FL_LENS_Y + L / 2, 0) @ rot_x(180.0)})


def _glow_item(B, y, radius, color, strength):
    """Glow sprite in front of the lens. Built from the world position so it follows the held transform."""
    return P.glow(_xf(B.M, (0, y, 0)), radius, color, strength=strength, blend='fx')


# ----------------------------------------------------------------- rifle
def _rifle(B, t, kw):
    # chunky walnut stock behind the grip (toward -Y), tall cheek comb, dark butt plate
    B.box((0.3, 0.9, 0.44), (0, -0.5, -0.02), WALNUT, bevel=True)
    B.box((0.22, 0.26, 0.3), (0, -0.14, 0.1), WALNUT_HI, bevel=True)
    B.box((0.34, 0.12, 0.5), (0, -1.0, -0.02), GUN_LO, bevel=False)
    # pistol grip: a wooden lump under the receiver, trigger guard in front of it
    B.box((0.24, 0.38, 0.3), (0, -0.14, -0.14), WALNUT_HI, bevel=True)
    B.box((0.04, 0.1, 0.06), (0, 0.03, -0.12), BLACK, bevel=False)
    # steel receiver, bolt handle on the right side
    B.box((0.27, 0.56, 0.32), (0, 0.14, 0.02), GUN, bevel=True)
    B.cyl(0.045, 0.2, (0.17, 0.24, 0.04), STEEL_HI, rot=(0, 0, 90), seg=10)
    B.sph(0.07, (0.28, 0.24, 0.04), STEEL_HI)
    # wooden fore-end under the barrel
    B.box((0.3, 0.8, 0.26), (0, 1.0, -0.08), WALNUT, bevel=True)
    # barrel along +Y, muzzle, iron sights (rear block on the receiver, front post on the barrel)
    B.cyl(0.06, 1.8, (0, 1.3, 0.06), GUN, seg=12)
    B.cyl(0.11, 0.16, (0, 2.25, 0.06), GUN_LO, seg=12)
    B.box((0.12, 0.12, 0.08), (0, 0.5, 0.24), GUN_LO, bevel=False)
    B.box((0.04, 0.12, 0.1), (0, 2.1, 0.18), GUN_LO, bevel=False)


# ----------------------------------------------------------------- lever
def _lever(B, t, kw):
    k = _clamp(float(kw.get('k', 0.0)))
    # base plate, notched quadrant plate behind the handle, pivot housing along X
    B.box((1.2, 0.2, 1.2), (0, 0.1, 0), STEEL_LO, bevel=True)
    B.box((0.7, 1.1, 0.06), (0, 0.75, -0.2), STEEL, bevel=False)
    for y in (0.5, 0.75, 1.0):
        B.box((0.74, 0.04, 0.08), (0, y, -0.2), GUN_LO, bevel=False)
    B.cyl(0.2, 0.9, (0, 0.4, 0), STEEL, rot=(0, 0, 90), seg=16)
    # the handle: rotates about the pivot (axis X); positive pitch tips the top forward (+Z), so pulled-down
    # is a positive angle
    L = B.sub(trans(0, 0.4, 0) @ rot_x(95.0 * k))
    L.cyl(0.07, 1.6, (0, 0.8, 0), STEEL_HI, seg=12)
    L.cyl(0.1, 0.12, (0, 1.5, 0), STEEL_LO, seg=12)
    L.sph(0.17, (0, 1.6, 0), KNOB)


# ----------------------------------------------------------------- trap_crate
def _trap_crate(B, t, kw):
    S = 1.2
    h = S / 2
    B.box((S, S, S), (0, h, 0), CRATE_LO, bevel=True)
    # plank slats proud of each face, three boards per face with gaps
    for y in (0.22, 0.6, 0.98):
        for sz in (-1, 1):
            B.box((S, 0.3, 0.06), (0, y, sz * (h + 0.02)), CRATE, bevel=False)
        for sx in (-1, 1):
            B.box((0.06, 0.3, S), (sx * (h + 0.02), y, 0), CRATE, bevel=False)
    # corner posts
    for sx in (-1, 1):
        for sz in (-1, 1):
            B.box((0.14, S, 0.14), (sx * (h - 0.07), h, sz * (h - 0.07)), SLAT_LO, bevel=False)
    top = S + 0.04
    # a coiled rope on the lid (two offset loops) with a loose end over the front edge
    for k, (cx, cz) in enumerate(((-0.2, -0.15), (-0.18, -0.13))):
        pts = []
        for i in range(17):
            a = 2 * math.pi * i / 16
            pts.append((cx + 0.27 * math.cos(a), top + 0.05 + 0.02 * k, cz + 0.24 * math.sin(a)))
        B.items.extend(_tube_local(B, pts, 0.035, [ROPE, ROPE_LO]))
    tail = [(0.1, top + 0.05, 0.1), (0.35, top + 0.05, 0.5), (0.62, top - 0.1, 0.66),
            (0.7, top - 0.5, 0.7), (0.74, 0.1, 0.78)]
    B.items.extend(_tube_local(B, tail, 0.035, [ROPE_LO, ROPE]))
    # two round orange floats on the lid: orange disc, white band, dark hole
    for (x, z) in ((0.3, -0.25), (-0.42, 0.3)):
        B.rcyl(0.28, 0.16, (x, top + 0.08, z), ORANGE, rnd=0.05, seg=20)
        B.rcyl(0.29, 0.05, (x, top + 0.08, z), WHITE, rnd=0.01, seg=20)
        B.cyl(0.12, 0.2, (x, top + 0.08, z), (34, 34, 40), seg=14)


# ----------------------------------------------------------------- dispatch + registration
_BUILDERS = {
    'crab_cage': _crab_cage, 'rope_coil': _rope_coil, 'red_flashlight': _red_flashlight,
    'rifle': _rifle, 'lever': _lever, 'trap_crate': _trap_crate,
}
assert set(_BUILDERS) == set(PROP_NAMES)


def prop(name, m=None, pos=None, rot=(0, 0, 0), scale=1.0, t=0.0, **kw):
    """Items for prop `name` placed by 4x4 m or pos/rot(yaw,pitch,roll), scaled. See module docstring."""
    if name not in _BUILDERS:
        raise ValueError('unknown prop %r (have %s)' % (name, ', '.join(PROP_NAMES)))
    B = _B(_place(m, pos, rot, scale))
    _BUILDERS[name](B, float(t), kw)
    return B.items


# avatar held props call props.prop(name, ...): make our names available there (runtime only, like props_pt).
for _n, _f in _BUILDERS.items():
    P._BUILDERS.setdefault(_n, _f)
