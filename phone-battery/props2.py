"""props2.py - second prop set: grocery bag, flashlight, coffee pot, mug, birthday cake, brass telescope,
picnic table, rain puddle, phone charger cable, plus the frozen coffee stream between pot and mug.

CONTRACT
    prop2(name, m=None, pos=None, rot=(0,0,0), scale=1.0, t=0.0, **kw) -> [engine items]
        Same placement as props.prop: a 4x4 'm', or pos + rot (yaw, pitch, roll), + uniform or (sx,sy,sz) scale.
        +Y up, front = +Z, yaw 0 faces +Z. Each prop is <= 40 items. Deterministic (no hash(), seeded RNGs).
    stream(a, b, t=0.0, frozen=True) -> [items]
        World-space thin brown coffee stream from spout point a down to mug point b. frozen=True: motionless
        in mid-air (droplets hang). frozen=False: the droplets slide from a toward b as t (seconds) grows.
    telescope_eye(pos=(0,0,0), rot=(0,0,0), pitch=55, scale=1.0) -> (x, y, z)
        World position of the telescope's eyepiece end (the back of the eyepiece knob), for the same
        pos/rot/pitch/scale you pass to prop2('telescope', ...).
    NAMES                           tuple of the nine prop names prop2 accepts
    POT_SPOUT = (x, y, z)           pouring-lip tip in the coffee_pot's own frame (origin = grip)
    POT_GRIP  = (x, y, z)           the grip point in the coffee_pot's raw build frame (informational)
    TABLE_TOP_Y = 2.2               height of the picnic table's top surface

PROPS (origin, size, kwargs)
    grocery_bag   origin bottom centre. 1.5 wide x 1.3 bag + goods to ~2.6 tall x 1.0 deep.
                  kw spill 0..1: loose goods tip forward out of the mouth (0 = packed).
    flashlight    origin = centre of the handle (grip), points +Z, ~1.5 long, head at +Z.
                  kw color (default yellow), on=False (True: lens emits, soft additive beam to +Z).
    coffee_pot    origin = the grip on the handle (outer -X side of the handle). Glass body hangs toward +X
                  and -Y, spout on +Z, ~1.55 tall from the grip's base. kw fill 0..1 (coffee level).
                  Spout tip: POT_SPOUT.
    mug           origin bottom centre, 0.9 tall, handle on +X. kw fill 0..1 (visible coffee surface).
    cake          origin bottom centre, 2.2 across, ~1.6 tall with candles. Two tiers, pink icing with
                  drips, sprinkles, 5 candles. kw lit=False (True: flames emit and a warm glow).
    telescope     origin = ground under the tripod (3 legs). Tube ~4.2 long, pivot at TELE_PIVOT_Y (5.7),
                  eyepiece ~3.9 above ground, big lens end high. kw pitch (deg above horizontal, default 55).
                  Yaw via rot[0].
    picnic_table  origin = ground centre. Top 5.5 long (X) x 2.4 wide (Z), top surface at TABLE_TOP_Y.
                  Two benches on the +/-Z sides. No kwargs.
    puddle        origin = centre, flat, ~2.4 x 1.6, 0.03 thick. No kwargs.
    cable         origin = grip, the centre of the white plug head. Metal tip on +Z, about 3 units of cable
                  trailing toward -Z and curving down.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m
from props import _B, _place, _tube, _frame_y, _lerp, _clamp, _v, _unit, _xf, glow

NAMES = ('grocery_bag', 'flashlight', 'coffee_pot', 'mug', 'cake', 'telescope', 'picnic_table', 'puddle',
         'cable')

TABLE_TOP_Y = 2.2
POT_GRIP = (-0.86, -0.85, 0.0)          # raw-frame grip point; the prop origin is moved here
POT_SPOUT = (0.86, 0.65, 0.9)           # spout tip relative to the grip (origin): raw (0,-0.2,0.9) - POT_GRIP
TELE_PIVOT_Y = 5.7                      # telescope tube pivot above the ground
TELE_EYE_Z = -2.17                      # eyepiece end on the tube axis (tube-local Z)

# ----------------------------------------------------------------- palette (0-255 RGB)
KRAFT = (204, 150, 94)
KRAFT_HI = (226, 178, 120)
KRAFT_LO = (164, 112, 64)
KRAFT_IN = (72, 48, 30)
BAGUETTE = (226, 156, 72)
BAGUETTE_LO = (180, 108, 44)
CELERY = (150, 210, 110)
LEAF = (70, 168, 72)
LEAF_HI = (110, 200, 90)
CARROT_STEM = (84, 184, 84)
APPLE = (232, 50, 52)
STEM = (96, 62, 30)
MILK = (250, 250, 252)
MILK_BLUE = (60, 120, 230)
ORANGE = (255, 150, 30)

YELLOW = (255, 206, 40)
CHROME = (196, 202, 212)
CHROME_LO = (120, 126, 138)
LENS_OFF = (150, 210, 235)
LENS_ON = (255, 252, 226)
SWITCH = (40, 40, 46)

GLASS = (214, 236, 246)
COFFEE = (58, 30, 12)
COFFEE_HI = (112, 64, 30)
BLACK = (34, 34, 40)

WHITE = (250, 250, 252)
MUG_BAND = (232, 74, 84)

CREAM = (255, 236, 206)
PINK = (255, 130, 176)
PINK_HI = (255, 170, 200)
ICING = (255, 250, 246)
PLATE = (246, 246, 250)
PLATE_LO = (214, 222, 236)
CANDLE_COLS = [(255, 226, 70), (120, 200, 255), (255, 255, 255), (255, 150, 170), (150, 230, 150)]
SPRINKLE_COLS = [(255, 80, 80), (80, 200, 255), (255, 230, 70), (120, 230, 120), (190, 120, 255), (255, 255, 255)]

BRASS = (214, 162, 72)
BRASS_HI = (246, 206, 120)
BRASS_LO = (164, 112, 40)
LENS_BLUE = (150, 214, 246)
RUBBER = (50, 46, 50)

WOOD = (156, 92, 44)
WOOD_HI = (190, 122, 62)
WOOD_LO = (112, 62, 30)

PUD_DARK = (44, 112, 204)
PUD_LIGHT = (86, 168, 240)
PUD_HI = (186, 226, 252)

CABLE = (240, 240, 244)
CABLE_LO = (200, 202, 212)
SILVER = (206, 212, 222)
SILVER_LO = (150, 156, 168)
SLOT = (44, 48, 56)

_IMG = {}


# ----------------------------------------------------------------- small helpers
def _label_img():
    """Cream grocery-bag label with a red band and three brown lines (cached RGBA)."""
    if 'label' not in _IMG:
        N = 128
        im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((8, 16, 120, 112), radius=14, fill=(252, 246, 230, 255), outline=(120, 70, 30, 255),
                            width=5)
        d.rounded_rectangle((8, 16, 120, 44), radius=12, fill=(226, 60, 60, 255))
        for y in (62, 80, 98):
            d.rounded_rectangle((26, y - 5, 102, y + 5), radius=5, fill=(150, 100, 60, 255))
        _IMG['label'] = im
    return _IMG['label']


def _seg(B, p0, d, L, r, col, rnd=None, emit=None):
    """Cylinder (or rounded cylinder) from p0 along unit-ish d, length L. Returns its far end point."""
    d = _unit(d)
    p0 = _v(p0)
    M = _frame_y(p0 + d * (L / 2.0), d)
    if rnd:
        B._add({'kind': 'rcyl', 'radius': float(r), 'height': float(L), 'round': float(rnd), 'segments': 14,
                'color': tuple(col), 'm': B.M @ M}, emit)
    else:
        B._add({'kind': 'cyl', 'radius': float(r), 'height': float(L), 'segments': 14,
                'color': tuple(col), 'm': B.M @ M}, emit)
    return p0 + d * L


def _tube_b(Bf, pts, r, colors, joints=False):
    """props._tube items placed in the builder frame Bf (its M applies to each item)."""
    items = _tube(pts, r, colors, joints=joints)
    for it in items:
        it['m'] = Bf.M @ it['m']
    Bf.items.extend(items)


def _stick(B, a, b, w, col, bevel=True):
    """Square box from a to b (thickness w), for legs and braces."""
    a, b = _v(a), _v(b)
    d = b - a
    L = float(np.linalg.norm(d))
    M = _frame_y((a + b) / 2.0, d)
    B.boxm((w, L, w), M, col, bevel=bevel)


# ----------------------------------------------------------------- grocery bag
def _grocery_bag(B, t, kw):
    k = _clamp(float(kw.get('spill', 0.0)))

    def tilt(d, x):
        """Stalk direction: at spill k it leans out over the front lip (side by x)."""
        side = 0.45 if x > 0 else (-0.45 if x < 0 else 0.0)
        return _unit(_v(d) + k * _v((side, 0.0, 1.0)))

    def nudge(p, x):
        """Round goods (apple, orange, carton) slide out over the front lip."""
        side = 0.25 if x > 0 else (-0.25 if x < 0 else 0.0)
        return _v(p) + k * _v((side, 0.05, 0.4))

    # bag body, rolled top, dark mouth, label
    B.box((1.5, 1.3, 1.0), (0, 0.65, 0), KRAFT)
    B.box((1.54, 0.14, 1.04), (0, 1.3, 0), KRAFT_LO)
    B.box((1.36, 0.02, 0.86), (0, 1.39, 0), KRAFT_IN, bevel=False)
    B._add({'kind': 'quad', 'size': (0.74, 0.46), 'img': _label_img(), 'tex_key': 'bag_label', 'unlit': False,
            'm': B.M @ trans(0, 0.72, 0.505)})

    # baguette: long, out of the top and leaning right
    bp, bd, bL = _v((0.12, 0.72, -0.1)), _unit((0.28, 1.0, 0.12)), 1.95
    bd = tilt(bd, 0.12)
    top = _seg(B, bp, bd, bL, 0.15, BAGUETTE, rnd=0.09)
    for f in (0.42, 0.7):          # two scoring bands
        c = bp + bd * (bL * f)
        B._add({'kind': 'rcyl', 'radius': 0.165, 'height': 0.07, 'round': 0.02, 'segments': 14,
                'color': BAGUETTE_LO, 'm': B.M @ _frame_y(c, bd)})

    # two celery stalks with leafy tops
    for p0, d0, L, x in (((-0.35, 0.8, -0.15), (-0.25, 1.0, -0.05), 1.25, -0.35),
                         ((-0.05, 0.75, 0.2), (-0.45, 1.0, 0.15), 1.1, -0.05)):
        d = tilt(d0, x)
        end = _seg(B, p0, d, L, 0.1, CELERY, rnd=0.04)
        B.sph(0.2, end + d * 0.08, LEAF_HI, sc=(1.0, 0.55, 0.9))

    # carrot tops: two green stalks with leaf clusters
    for p0, d0, L, x in (((0.3, 1.25, -0.25), (0.25, 1.0, -0.2), 0.95, 0.3),
                         ((0.42, 1.2, -0.1), (0.4, 1.0, -0.1), 0.85, 0.42)):
        d = tilt(d0, x)
        end = _seg(B, p0, d, L, 0.075, CARROT_STEM)
        B.sph(0.16, end, LEAF, sc=(1.1, 0.6, 1.0))

    # red apple with stem and leaf
    ap = nudge((0.45, 1.3, 0.1), 0.45)
    B.sph(0.24, ap, APPLE, sc=(1.0, 0.92, 1.0))
    B.cyl(0.03, 0.1, ap + (0, 0.26, 0), STEM)
    B.sph(0.1, ap + (0.09, 0.3, 0), LEAF, sc=(1.6, 0.5, 0.8))

    # milk carton (white, blue gable and band)
    cx, cy, cz = nudge((-0.42, 1.36, 0.08), -0.45)
    B.box((0.46, 0.8, 0.36), (cx, cy, cz), MILK)
    B._add({'kind': 'prism', 'size': (0.46, 0.2, 0.36), 'color': MILK,
            'm': B.M @ mat_trs((cx, cy + 0.5, cz), (0, 0, 0))})
    B.box((0.475, 0.22, 0.375), (cx, cy - 0.1, cz), MILK_BLUE, bevel=False)

    # orange, out of the front of the mouth
    op = nudge((-0.05, 1.42, 0.35), 0.0)
    B.sph(0.27, op, ORANGE)
    B.sph(0.09, op + (0.0, 0.29, 0.0), LEAF, sc=(1.4, 0.5, 1.4))


# ----------------------------------------------------------------- flashlight
def _flashlight(B, t, kw):
    col = tuple(kw.get('color', YELLOW))
    col_lo = _lerp(col, (120, 60, 10), 0.3)
    on = bool(kw.get('on', False))
    # handle along Z, centred on the origin (rot (0,90,0) turns the cylinder axis Y -> Z)
    B.rcyl(0.25, 1.0, (0, 0, 0), col, rot=(0, 90, 0), rnd=0.08, seg=20)
    for z in (-0.3, -0.1, 0.1, 0.3):
        B.rcyl(0.275, 0.07, (0, 0, z), col_lo, rot=(0, 90, 0), rnd=0.02, seg=20)
    B.rcyl(0.3, 0.12, (0, 0, -0.56), CHROME_LO, rot=(0, 90, 0), rnd=0.03, seg=20)     # pommel cap
    B.box((0.14, 0.08, 0.3), (0, 0.27, 0.0), SWITCH, bevel=False)                    # switch on top
    # head
    B.rcyl(0.36, 0.42, (0, 0, 0.71), CHROME, rot=(0, 90, 0), rnd=0.06, seg=24)
    B.rcyl(0.4, 0.08, (0, 0, 0.93), col, rot=(0, 90, 0), rnd=0.03, seg=24)            # coloured bezel
    B.cyl(0.3, 0.04, (0, 0, 0.96), LENS_ON if on else LENS_OFF, rot=(0, 90, 0), seg=24,
          emit=1.0 if on else None)
    if on:
        # soft additive beam: apex at the lens, widening to +Z (cone axis Y -> -Z via rot_x(-90))
        B._add({'kind': 'cone', 'radius': 0.7, 'height': 3.0, 'segments': 20, 'color': (150, 128, 84),
                'alpha': 0.14, 'blend': 'add', 'unlit': True, 'cast': False,
                'm': B.M @ mat_trs((0, 0, 0.98 + 1.5), (0, -90, 0))})
        B.items.append(glow(_xf(B.M, (0, 0, 1.0)), 0.5, (255, 246, 214), strength=0.5))


# ----------------------------------------------------------------- coffee pot (glass carafe)
POT_TRIM = (232, 104, 44)       # warm orange diner-pot plastic (reads better than black)
POT_COFFEE = (104, 58, 30)


def _coffee_pot(B, t, kw):
    fill = _clamp(float(kw.get('fill', 0.6)))
    S = B.sub(trans(-POT_GRIP[0], -POT_GRIP[1], -POT_GRIP[2]))   # raw build frame, origin moved to grip
    S.rcyl(0.48, 0.1, (0, -1.56, 0), POT_TRIM, rnd=0.03, seg=24)                         # base
    S.cyl(0.44, 1.32, (0, -0.9, 0), GLASS, seg=24, alpha=0.45, cast=False)          # glass body
    if fill > 0.02:
        h = 1.05 * fill
        S.cyl(0.452, h, (0, -1.5 + h / 2.0, 0), POT_COFFEE, seg=24, emit=0.12)                        # coffee inside
    S.rcyl(0.5, 0.12, (0, -0.19, 0), POT_TRIM, rnd=0.03, seg=24)                         # black rim / lid
    S.sph(0.13, (0, 0.02, 0), POT_TRIM)                                                  # lid knob
    # black plastic handle: C on the -X side, from body top to body bottom; grip = outermost point
    pts = []
    for i in range(9):
        a = math.radians(90 + 180 * i / 8.0)
        pts.append(_v((-0.44 + 0.42 * math.cos(a), -0.85 + 0.42 * math.sin(a), 0.0)))
    _tube_b(S, pts, 0.085, [POT_TRIM])
    # pouring spout on +Z, tip near the rim
    sp = [(0, -0.5, 0.42), (0, -0.36, 0.64), (0, -0.22, 0.86), (0, -0.2, 0.9)]
    _tube_b(S, [_v(p) for p in sp], 0.085, [POT_TRIM])


# ----------------------------------------------------------------- mug
def _mug(B, t, kw):
    fill = _clamp(float(kw.get('fill', 0.6)))
    R, N, wall, H = 0.45, 14, 0.07, 0.9
    B.rcyl(R, 0.1, (0, 0.05, 0), WHITE, rnd=0.03, seg=24)                             # base
    rr = R - wall / 2.0
    for i in range(N):                                                                # hollow wall of boxes
        a = 2 * math.pi * i / N
        Ml = trans(rr * math.cos(a), 0.1 + (H - 0.1) / 2, rr * math.sin(a)) @ rot_y(math.degrees(math.pi / 2 - a))
        B.boxm((2 * math.pi * rr / N * 1.2, H - 0.1, wall), Ml, WHITE, bevel=False)
    if fill > 0.02:
        y = 0.3 + 0.58 * fill
        B.cyl(R - wall - 0.02, 0.03, (0, y, 0), COFFEE_HI if fill > 0.8 else COFFEE, seg=N)
    B.rcyl(R + 0.006, 0.12, (0, 0.55, 0), MUG_BAND, rnd=0.03, seg=24)                # colour band
    pts = [(0.44, 0.72, 0), (0.64, 0.76, 0), (0.76, 0.62, 0), (0.72, 0.36, 0), (0.56, 0.22, 0), (0.42, 0.24, 0)]
    _tube_b(B, [_v(p) for p in pts], 0.075, [WHITE])


# ----------------------------------------------------------------- birthday cake
def _cake(B, t, kw):
    lit = bool(kw.get('lit', False))
    B.rcyl(1.1, 0.1, (0, 0.05, 0), PLATE, rnd=0.03, seg=28)                           # plate
    B.cyl(0.84, 0.02, (0, 0.11, 0), PLATE_LO, seg=28)
    # tier 1 (wide)
    B.cyl(0.9, 0.55, (0, 0.375, 0), CREAM, seg=28)
    B.cyl(0.915, 0.15, (0, 0.575, 0), PINK, seg=28)                                   # icing band
    B.cyl(0.915, 0.02, (0, 0.66, 0), ICING, seg=28)                                   # top icing
    for i in range(5):                                                                # drips
        a = 2 * math.pi * (i + 0.3) / 5
        x, z = 0.9 * math.cos(a), 0.9 * math.sin(a)
        B.cyl(0.1, 0.22, (x, 0.39, z), PINK_HI, seg=12)
        B.sph(0.12, (x, 0.28, z), PINK_HI)
    # tier 2 (narrow)
    B.cyl(0.6, 0.5, (0, 0.92, 0), CREAM, seg=24)
    B.cyl(0.615, 0.14, (0, 1.07, 0), PINK, seg=24)
    B.cyl(0.615, 0.04, (0, 1.19, 0), ICING, seg=24)
    # sprinkles on the ring of tier 1 (deterministic per index)
    for i in range(8):
        rng = np.random.default_rng((31, i))
        a = 2 * math.pi * i / 8 + rng.uniform(-0.15, 0.15)
        r = 0.77 + rng.uniform(-0.04, 0.04)
        rot = (math.degrees(a) + rng.uniform(-40, 40), 0.0, 0.0)
        col = SPRINKLE_COLS[int(rng.integers(len(SPRINKLE_COLS)))]
        B.box((0.09, 0.025, 0.03), (r * math.cos(a), 0.68, r * math.sin(a)), col, rot=(-math.degrees(a) + 90, 0, 0),
              bevel=False)
    # five candles on the top
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.2
        x, z = 0.3 * math.cos(a), 0.3 * math.sin(a)
        B.cyl(0.045, 0.28, (x, 1.35, z), CANDLE_COLS[i], seg=12)
        if lit:
            B.sph(0.075, (x, 1.55, z), (255, 196, 70), emit=1.0)
        else:
            B.cyl(0.02, 0.06, (x, 1.5, z), (60, 56, 60), seg=8)
    if lit:
        B.items.append(glow(_xf(B.M, (0, 1.45, 0)), 0.8, (255, 200, 120), strength=0.6))


# ----------------------------------------------------------------- telescope
def _telescope(B, t, kw):
    pitch = float(kw.get('pitch', 55.0))
    # yoke, pin and mast (yaw only): origin at the pivot
    Y = B.sub(trans(0, TELE_PIVOT_Y, 0))
    Y.box((0.14, 1.0, 0.9), (0.62, 0, 0), BRASS)
    Y.box((0.14, 1.0, 0.9), (-0.62, 0, 0), BRASS)
    Y.cyl(0.14, 1.36, (0, 0, 0), BRASS_LO, rot=(0, 0, 90), seg=12)
    Y.box((1.4, 0.3, 0.9), (0, -0.5, 0), BRASS_LO)
    Y.box((0.4, 0.8, 0.4), (0, -0.9, 0), WOOD_LO)
    # tube, pitched about X so the objective end rises (tube-local +Z -> up-forward)
    T = B.sub(trans(0, TELE_PIVOT_Y, 0) @ rot_x(-pitch))
    T.rcyl(0.3, 3.3, (0, 0, 0), BRASS, rot=(0, 90, 0), rnd=0.06, seg=20)              # main tube
    T.rcyl(0.33, 0.12, (0, 0, -0.7), BRASS_LO, rot=(0, 90, 0), rnd=0.03, seg=20)
    T.rcyl(0.33, 0.12, (0, 0, 0.7), BRASS_LO, rot=(0, 90, 0), rnd=0.03, seg=20)
    T.rcyl(0.4, 0.5, (0, 0, 1.7), BRASS_HI, rot=(0, 90, 0), rnd=0.08, seg=24)         # objective cell
    T.cyl(0.34, 0.03, (0, 0, 2.0), LENS_BLUE, rot=(0, 90, 0), seg=24, emit=0.3)       # lens
    T.cyl(0.24, 0.6, (0, 0, -1.85), BRASS_LO, rot=(0, 90, 0), seg=20)                  # eyepiece collar
    T.rcyl(0.27, 0.14, (0, 0, -2.1), BRASS_HI, rot=(0, 90, 0), rnd=0.04, seg=20)      # eyepiece knob
    T.sph(0.2, (0.42, 0.0, -0.5), BRASS_LO)                                           # focus knob
    T.cyl(0.09, 1.1, (0.36, 0.3, 0.4), BRASS_LO, rot=(0, 90, 0), seg=12)              # finder scope
    # tripod: three wooden legs from a hub under the mount, rubber feet
    hub = (0, 4.25, 0)
    for a in (30, 150, 270):
        ar = math.radians(a)
        foot = (2.2 * math.sin(ar), 0.0, 2.2 * math.cos(ar))
        _stick(B, hub, foot, 0.24, WOOD)
        B.cyl(0.2, 0.08, (foot[0], 0.04, foot[2]), RUBBER, seg=14)
    B.box((0.6, 0.36, 0.6), (0, 4.25, 0), WOOD_HI)


def telescope_eye(pos=(0, 0, 0), rot=(0, 0, 0), pitch=55, scale=1.0):
    """World xyz of the eyepiece end for prop2('telescope', pos=pos, rot=rot, pitch=pitch, scale=scale)."""
    M = _place(None, pos, rot, scale)
    p = M @ trans(0, TELE_PIVOT_Y, 0) @ rot_x(-float(pitch)) @ np.array([0.0, 0.0, TELE_EYE_Z, 1.0])
    return (float(p[0]), float(p[1]), float(p[2]))


# ----------------------------------------------------------------- picnic table
def _picnic_table(B, t, kw):
    board_y = TABLE_TOP_Y - 0.1                                    # board centre (0.2 thick)
    for i, z in enumerate((-0.9, -0.3, 0.3, 0.9)):
        B.box((5.5, 0.2, 0.5), (0, board_y, z), WOOD if i % 2 == 0 else WOOD_HI)
    for x in (-1.6, 1.6):                                          # trestles: crossbar + two splayed legs
        B.box((0.28, 0.2, 2.2), (x, 1.9, 0), WOOD_LO)
        _stick(B, (x, 1.8, 0.0), (x, 0.0, 1.4), 0.22, WOOD_HI)
        _stick(B, (x, 1.8, 0.0), (x, 0.0, -1.4), 0.22, WOOD_HI)
    for zs in (-1.55, 1.55):                                       # benches: seat + two legs each
        B.box((5.5, 0.14, 0.5), (0, 1.0, zs), WOOD)
        for x in (-2.5, 2.5):
            _stick(B, (x, 0.93, zs), (x, 0.0, zs + 0.4 * (1 if zs > 0 else -1)), 0.22, WOOD_HI)


# ----------------------------------------------------------------- puddle
def _puddle(B, t, kw):
    # every disc gets its own top height so no two coplanar faces z-fight
    outer = [((0.0, 0.0, 0.0), 0.85, 0.030), ((0.6, 0.0, -0.05), 0.6, 0.036),
             ((-0.6, 0.0, 0.05), 0.55, 0.042), ((0.1, 0.0, 0.2), 0.6, 0.048)]
    for (x, y, z), r, top in outer:
        B.cyl(r, top, (x, top / 2, z), PUD_DARK, seg=28, decal=True, cast=False, unlit=True)
    inner = [((0.05, 0, -0.02), 0.6, 0.060), ((0.6, 0, -0.05), 0.33, 0.066), ((0.1, 0, 0.2), 0.42, 0.072)]
    for (x, y, z), r, top in inner:
        B.cyl(r, top, (x, top / 2, z), PUD_LIGHT, seg=28, decal=True, cast=False, unlit=True)
    B.cyl(0.18, 0.09, (-0.35, 0.045, -0.25), PUD_HI, seg=16, decal=True, cast=False, unlit=True)     # highlight
    B.cyl(0.1, 0.095, (-0.28, 0.0475, -0.32), PUD_HI, seg=12, decal=True, cast=False, unlit=True)


# ----------------------------------------------------------------- phone charger cable
def _cable(B, t, kw):
    B.box((0.66, 0.44, 0.7), (0, 0, 0), CABLE, bevel=True)                             # plug head
    B.box((0.5, 0.06, 0.5), (0, 0.25, 0.0), CABLE_LO, bevel=False)                    # seam
    B.rcyl(0.16, 0.36, (0, 0, -0.56), CABLE_LO, rot=(0, 90, 0), rnd=0.05, seg=18)     # strain relief
    B.box((0.42, 0.22, 0.4), (0, 0, 0.55), SILVER, bevel=True)                        # metal tip
    B.box((0.3, 0.1, 0.06), (0, 0, 0.77), SLOT, bevel=False)                          # slot in the tip
    pts = [(0, 0, -0.7), (0, -0.15, -1.25), (0, -0.6, -1.9), (0, -1.2, -2.4), (0, -1.7, -2.75)]
    _tube_b(B, [_v(p) for p in pts], 0.1, [CABLE, CABLE_LO], joints=True)


# ----------------------------------------------------------------- dispatch
_BUILDERS = {
    'grocery_bag': _grocery_bag, 'flashlight': _flashlight, 'coffee_pot': _coffee_pot, 'mug': _mug,
    'cake': _cake, 'telescope': _telescope, 'picnic_table': _picnic_table, 'puddle': _puddle,
    'cable': _cable,
}
assert set(_BUILDERS) == set(NAMES)
assert np.allclose(np.array(POT_SPOUT), np.array((0.0, -0.2, 0.9)) - np.array(POT_GRIP))   # raw tip - grip


def prop2(name, m=None, pos=None, rot=(0, 0, 0), scale=1.0, t=0.0, **kw):
    """Items for prop `name`, placed like props.prop (4x4 m, or pos + rot (yaw,pitch,roll), + scale)."""
    if name not in _BUILDERS:
        raise ValueError('unknown prop %r (have %s)' % (name, ', '.join(NAMES)))
    B = _B(_place(m, pos, rot, scale))
    _BUILDERS[name](B, float(t), kw)
    return B.items


# ----------------------------------------------------------------- coffee stream
def stream(a, b, t=0.0, frozen=True):
    """Thin coffee stream from world point a (spout) to b (mug). Slight outward bow, 6 segments and 3
    fatter droplets. frozen=False: droplets slide from a toward b with time t (seconds)."""
    a, b = _v(a), _v(b)
    d = b - a
    L = float(np.linalg.norm(d))
    if L < 1e-6:
        return []
    if abs(d[0]) + abs(d[2]) > 1e-6:
        perp = _unit(np.array([-d[2], 0.0, d[0]]))
    else:
        perp = np.array([1.0, 0.0, 0.0])
    bow = 0.05 * L

    def P(s):
        return a + d * s + perp * bow * math.sin(math.pi * s)

    N = 6
    pts = [P(i / N) for i in range(N + 1)]
    items = _tube(pts, 0.055, [COFFEE, COFFEE_HI], joints=False)
    for s0 in (0.3, 0.55, 0.78):
        s = s0 + (0.0 if frozen else 0.12 * float(t))
        if s > 0.97:
            continue
        c = P(s)
        items.append({'kind': 'sphere', 'radius': 0.11, 'color': COFFEE,
                      'm': mat_trs(tuple(float(x) for x in c), (0, 0, 0), (1.0, 1.25, 1.0))})
    return items
