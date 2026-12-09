"""set_ss.py - STATIC SHOCK film sets: POWER STATION interior, NIGHT SUBSTATION exterior, LIVING ROOM with the
carpeted treadmill + flying calendar.  Toy-like, bright, chunky bevelled blocks; original designs, no brands.

CONTRACT (names fixed by briefs/BRIEF.md)
    power_items(t=0.0) -> [items]          fresh list: cached hall + animated bits (blinking lights, dial
                                           needles, spinning flywheels).  ~1330 items (~1100 are faceted rug tufts, instanced mesh).
    substation_items(t=0.0, ground=True) -> [items]   fresh list: cached yard + blinking beacons.  ground=True adds
                                           a dark grass slab (y -0.06); pass ground=False when you also draw
                                           set_town.town_items() (its own slab is at -0.04).  ~870 items.
    living_items(t=0.0, fire=0.0, rate=0.0, month0=0) -> [items]   fresh list: cached room + scrolling carpet
                                           belt (t) + the calendar (calendar_items(t, rate, month0) is INCLUDED,
                                           do NOT add it again) + fire (0..1).  ~280 items (+ 1 per flying page, ~90 with fire).
    calendar_items(t, rate=12.0, month0=0) -> [items]   the wall calendar alone: page n tears off at n/rate s
                                           (rate 0 = static, page 0 showing) and flutters across the room for
                                           ~2.4 s (one RNG per page from (seed, n)).  Page n shows MONTHS[(month0+n)%12].
    POWER_LOOK, SUB_LOOK, LIVING_LOOK      look dicts {'sky','light','post','shadows'(+'fog')} like set_shop.SHOP_LOOK
    power_look(center=None, radius=20), sub_look(center=None, radius=30), living_look(fire=0.0, center=None,
                                           radius=18) -> copies with the shadow map centred on the subject;
                                           living_look blends toward a hot orange fire grade with `fire`.
    POWER, SUB, LIVING                     landmarks (world xyz) + [name]['yaw'][landmark]
    CAMS                                   {'power_wide','power_medium','power_feet','power_touch',
                                            'sub_wide','sub_medium','sub_tap','sub_low',
                                            'living_wide','living_medium','living_calendar'}
                                           also as POWER_CAMS / SUB_CAMS / LIVING_CAMS with short keys
                                           ('wide','medium','feet','touch' / 'wide','medium','tap','low' /
                                            'wide','medium','calendar').
    TOUCH_POSE                             the reach pose used to place the wire tip (see below)

POWER STATION (around (0,0,-600); floor y 0; hall x -16..16, z -624..-582, ceiling 18)
    Back wall: two giant yellow turbine-generators (axis X) on hazard-striped plinths with big dials, gauge
    rows, blinking lights, spinning flywheels; catwalk at y 9; "DANGER HIGH VOLTAGE" sign; clerestory
    windows.  Left: control console with dials + buttons + screens.  Right: switchgear cabinets.  Centre: the
    pink SHAG RUG and, at Milo's right, the terminal post: a thick COPPER CABLE drops from a ceiling clamp into
    the post head; a copper rod with an exposed bright tip points back at Milo's reaching hand.
    POSE: {'pos': POWER['rug'], 'yaw': POWER['yaw']['rug']} (yaw 35: 3/4 toward camera-right).
          Touch: add arm_r=(72, 20) (= TOUCH_POSE): the mitt tip touches POWER['wire_tip'] exactly (computed
          from toon.hand_matrix at import; falls back to avatar.py).  Shuffling: toon.walk(...) in place on
          the rug, keep yaw 35; camera CAMS 'power_feet'.
          Arm wind-up: arm_r=(40..60, 0) puts the fist 0.4-1.0 short of the tip.
    CAMS: wide (whole hall, Milo small on the rug), medium (Milo + rug + cable tip, face ~y 450),
          feet (low, socks on the rug, rug fills the bottom), touch (fist + tip close, face in the top).
SUBSTATION (night, around (220,0,220) on the town ground; town filler houses end at x 95, z 80)
    Gravel yard x 194..248, z 192..246 inside a chain-link fence (gate on the left, x 194, z 216..224).
    Transformers + insulator stacks + steel lattice gantries + bus wires at the back (z 198..212); work
    lights on poles (warm) left and right; a concrete cart path from the gate along z = 220 to the TAP
    pedestal (massive cable terminal, copper lug pointing -X).  The city around is a dark blackout skyline.
    Cart: prop('glass_box', pos=SUB['cart_stop'], rot=(SUB['yaw']['cart_stop'], 0, 0)) -> box front (+Z
          local) faces +X = the tap; the hole's pinky reaches SUB['tap'] (hand height 1.0 cart + 3.3).
          The cart rolls in along +X from the gate: pos = cart_stop + (-s, 0, 0), s 22 -> 0.
    Workers: {'pos': SUB['workers'][i], 'yaw': SUB['yaw']['workers'][i]} (behind the cart, faces 3/4 to camera).
    CAMS: wide (whole yard, the cart path and tap), medium (box + tap), tap (pinky hole to lug close),
          low (hero low angle up at the box, lattice + moon behind).
LIVING ROOM (around (0,0,-900); room x -11..11, z -914..-884, ceiling 10.5)
    Back wall: the big WALL CALENDAR (x -5.6) and a big window (x +5.4) showing a sunny yard; second window
    on the right wall.  Sofa + lamp on the left, TV on a stand at the right, round rug, the CARPETED TREADMILL
    in the middle (yaw 20 toward camera-right; belt top y 0.72).
    COCOON: prop('cocoon', pos=LIVING['tread'], rot=(LIVING['yaw']['tread'], 0, 0), shuffle=t) - faces +Z-ish.
    Milo standing on the belt: {'pos': LIVING['tread'], 'yaw': LIVING['yaw']['tread']}.
    CAMS: wide (treadmill + calendar + window), medium (cocoon on the treadmill, console below the face),
          calendar (calendar fills the frame, pages fly toward the camera).
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m
import props as P
from set_shop import _G as _ShopG, _font, _text, _fit_px, _clear, _c4


class _G(_ShopG):
    """set_shop builder with the low-poly faceted look: hard-edged boxes (no bevel) by default."""

    def sub(self, Ml, **extra):
        e = dict(self.extra)
        e.update(extra)
        return _G(self.M @ Ml, self.items, **e)

    def box(self, size, pos, color, rot=(0, 0, 0), bevel=False, **kw):
        return _ShopG.box(self, size, pos, color, rot, bevel, **kw)

I4 = np.eye(4)

# ---------------------------------------------------------------- palette
WHITE = (250, 250, 246)
INK = (28, 26, 44)
YEL = (255, 204, 32)
YEL_D = (226, 164, 20)
GREY = (150, 158, 172)
GREY_D = (92, 100, 116)
GREY_L = (204, 210, 222)
STEEL = (176, 186, 200)
RED = (232, 48, 52)
GREEN = (60, 210, 90)
BLUE = (60, 150, 255)
COPPER = (214, 118, 54)
COPPER_D = (168, 82, 36)
COPPER_L = (255, 178, 104)
PINK = (255, 92, 196)
PINK_L = (255, 150, 226)
PINK_D = (226, 58, 168)
LIGHT_COLS = [(255, 60, 60), (60, 255, 110), (255, 220, 40), (60, 170, 255)]


def _rng(seed, i):
    return np.random.default_rng([int(seed), int(i)])


def _lerp(a, b, k):
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def _sh(c, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in c)


def _align_y(d):
    """Rotation (4x4) taking local +Y onto unit vector d."""
    d = np.asarray(d, float)
    d = d / (np.linalg.norm(d) + 1e-12)
    y = np.array([0.0, 1.0, 0.0])
    c = float(np.dot(y, d))
    if c > 0.99999:
        return np.eye(4)
    if c < -0.99999:
        return rot_x(180)
    ax = np.cross(y, d)
    s = np.linalg.norm(ax)
    ax /= s
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    R = np.eye(3) + s * K + (1 - c) * (K @ K)
    M = np.eye(4)
    M[:3, :3] = R
    return M


def _seg(out, a, b, r, color, seg=10, **kw):
    """Cylinder from a to b (world)."""
    a = np.asarray(a, float)[:3]
    b = np.asarray(b, float)[:3]
    d = b - a
    L = float(np.linalg.norm(d))
    it = {'kind': 'cyl', 'radius': float(r), 'height': L, 'segments': seg, 'color': tuple(color),
          'm': trans(*((a + b) / 2)) @ _align_y(d)}
    it.update(kw)
    out.append(it)
    return it


def _bseg(out, a, b, w, color, **kw):
    """Square beam (box w x L x w) from a to b."""
    a = np.asarray(a, float)[:3]
    b = np.asarray(b, float)[:3]
    d = b - a
    L = float(np.linalg.norm(d))
    it = {'kind': 'box', 'size': (float(w), L, float(w)), 'bevel': False, 'color': tuple(color),
          'm': trans(*((a + b) / 2)) @ _align_y(d)}
    it.update(kw)
    out.append(it)
    return it


def _bez(p0, p1, p2, p3, n):
    p0, p1, p2, p3 = (np.asarray(p, float) for p in (p0, p1, p2, p3))
    pts = []
    for i in range(n + 1):
        u = i / n
        pts.append((1 - u) ** 3 * p0 + 3 * (1 - u) ** 2 * u * p1 + 3 * (1 - u) * u * u * p2 + u ** 3 * p3)
    return pts


# ================================================================ textures
_TEX = {}


def _tex(key, fn):
    if key not in _TEX:
        _TEX[key] = fn()
    return _TEX[key]


def _hazard(w=512, h=128, n=8, a=YEL, b=INK):
    def f():
        im = Image.new('RGBA', (w, h), _c4(a))
        d = ImageDraw.Draw(im)
        st = w / n
        for i in range(-2, n + 3):
            x = i * st
            d.polygon([(x, h), (x + st / 2, h), (x + st / 2 + h, 0), (x + h, 0)], fill=_c4(b))
        return im
    return _tex(('hazard', w, h, n, a, b), f)


def _dial(kind=0):
    """Round gauge face: white, black ticks, green-yellow-red arc (needle is separate geometry)."""
    def f():
        S = 256
        im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse((4, 4, S - 4, S - 4), fill=_c4(INK))
        d.ellipse((18, 18, S - 18, S - 18), fill=_c4((252, 250, 240)))
        c = S / 2
        cols = [(70, 200, 90), (255, 210, 40), (240, 60, 50)]
        for j, col in enumerate(cols):
            a0, a1 = 135 + 90 * j, 135 + 90 * (j + 1)
            d.arc((34, 34, S - 34, S - 34), a0, a1, fill=_c4(col), width=18)
        for k in range(11):
            a = math.radians(135 + 27 * k)
            r0, r1 = 74, 96
            d.line([(c + r0 * math.cos(a), c + r0 * math.sin(a)), (c + r1 * math.cos(a), c + r1 * math.sin(a))],
                   fill=_c4(INK), width=6)
        if kind == 1:
            _star_bolt(d, c, c + 40, 26, (240, 60, 50))
        return im
    return _tex(('dial', kind), f)


def _tuft_mesh():
    """Faceted shag tuft (unit: ~1 wide, 1 tall, bent tip toward +X), outward-wound faces."""
    if 'tuft' in _TEX:
        return _TEX['tuft']
    n = 5
    V = []
    for k in range(n):
        a = 2 * math.pi * k / n
        V.append((0.42 * math.cos(a), 0.0, 0.42 * math.sin(a)))
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        V.append((0.5 * math.cos(a) + 0.05, 0.5, 0.5 * math.sin(a)))
    V.append((0.16, 1.0, 0.0))
    F = []
    for k in range(n):
        k1 = (k + 1) % n
        F += [[k, k1, n + k], [k1, n + k1, n + k], [n + k, n + k1, 2 * n]]
    Va = np.array(V)
    out = []
    for f in F:
        a, b, c = Va[f[0]], Va[f[1]], Va[f[2]]
        nrm = np.cross(b - a, c - a)
        cen = (a + b + c) / 3 - np.array([0.05, cen_y(a, b, c), 0.0])
        out.append(f if np.dot(nrm, cen) > 0 else [f[0], f[2], f[1]])
    _TEX['tuft'] = (Va, out)
    return _TEX['tuft']


def cen_y(a, b, c):
    return min(0.5, (a[1] + b[1] + c[1]) / 3)


def _tuft(M, color, **kw):
    V, F = _tuft_mesh()
    it = {'kind': 'mesh', 'verts': V, 'faces': F, 'mesh_key': 'ss_tuft', 'color': tuple(color), 'm': M}
    it.update(kw)
    return it


def _star_bolt(d, cx, cy, s, col):
    pts = [(cx - 0.2 * s, cy - s), (cx + 0.55 * s, cy - s), (cx + 0.1 * s, cy - 0.1 * s), (cx + 0.6 * s, cy - 0.1 * s),
           (cx - 0.45 * s, cy + s), (cx - 0.05 * s, cy + 0.15 * s), (cx - 0.55 * s, cy + 0.15 * s)]
    d.polygon(pts, fill=_c4(col), outline=_c4(INK))


def _danger():
    def f():
        W, H = 640, 480
        im = Image.new('RGBA', (W, H), _c4(YEL))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, W - 1, H - 1), outline=_c4(INK), width=22)
        d.rectangle((30, 30, W - 31, 150), fill=_c4(RED))
        _text(d, (W / 2, 92), 'DANGER', _fit_px('DANGER', W - 120, 100, 120), WHITE, outline=INK, ow=4)
        _star_bolt(d, 130, 310, 110, INK)
        _star_bolt(d, 126, 304, 96, YEL)
        _star_bolt(d, 130, 310, 70, INK)
        _text(d, (400, 250), 'HIGH', _fit_px('HIGH', 360, 110, 120), INK)
        _text(d, (400, 370), 'VOLTAGE', _fit_px('VOLTAGE', 380, 100, 110), INK)
        return im
    return _tex('danger', f)


def _floor_power():
    def f():
        n, px = 16, 64
        im = Image.new('RGBA', (n * px, n * px), _c4((124, 142, 162)))
        d = ImageDraw.Draw(im)
        for i in range(n):
            for j in range(n):
                c = (132, 150, 168) if (i + j) % 2 else (120, 138, 158)
                d.rectangle((i * px + 2, j * px + 2, (i + 1) * px - 3, (j + 1) * px - 3), fill=_c4(c))
                for (u, v) in ((10, 10), (px - 12, 10), (10, px - 12), (px - 12, px - 12)):
                    d.ellipse((i * px + u - 3, j * px + v - 3, i * px + u + 3, j * px + v + 3), fill=_c4((104, 116, 140)))
        return im
    return _tex('floor_power', f)


def _wall_power():
    def f():
        W, H = 512, 512
        im = Image.new('RGBA', (W, H), _c4((174, 204, 232)))
        d = ImageDraw.Draw(im)
        for i in range(8):
            x = i * W / 8
            d.rectangle((x, 0, x + 8, H), fill=_c4((146, 178, 214)))
            d.rectangle((x + 8, 0, x + 12, H), fill=_c4((206, 228, 248)))
        return im
    return _tex('wall_power', f)


def _screen(kind):
    def f():
        W, H = 256, 160
        im = Image.new('RGBA', (W, H), _c4((14, 40, 50)))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, W - 1, H - 1), outline=_c4((40, 90, 100)), width=8)
        if kind == 0:   # sine wave
            pts = [(x, H / 2 + 40 * math.sin(x / 18.0)) for x in range(12, W - 12, 3)]
            d.line(pts, fill=_c4((90, 255, 160)), width=6)
            d.line([(12, H / 2), (W - 12, H / 2)], fill=_c4((40, 120, 90)), width=2)
        elif kind == 1:  # bars
            for i in range(7):
                h = [60, 90, 40, 110, 80, 120, 70][i]
                d.rectangle((20 + i * 32, H - 18 - h, 40 + i * 32, H - 18),
                            fill=_c4([(90, 255, 160), (255, 220, 60), (90, 200, 255)][i % 3]))
        else:           # city grid map
            for i in range(6):
                for j in range(4):
                    c = (255, 220, 70) if (i * 3 + j) % 4 else (60, 90, 100)
                    d.rectangle((20 + i * 37, 20 + j * 32, 48 + i * 37, 42 + j * 32), fill=_c4(c))
        return im
    return _tex(('screen', kind), f)


def _shag_tex():
    def f():
        S = 256
        im = Image.new('RGBA', (S, S), _c4(PINK))
        d = ImageDraw.Draw(im)
        r = _rng(91, 0)
        for k in range(900):
            x, y = r.uniform(0, S, 2)
            rad = r.uniform(3, 8)
            c = [PINK_L, PINK_D, (255, 120, 210), PINK][int(r.integers(0, 4))]
            d.ellipse((x - rad, y - rad, x + rad, y + rad), fill=_c4(c))
        return im
    return _tex('shag', f)


def _carpet_tex():
    def f():
        S = 256
        im = Image.new('RGBA', (S, S), _c4((120, 70, 200)))
        d = ImageDraw.Draw(im)
        r = _rng(92, 0)
        for k in range(1100):
            x, y = r.uniform(0, S, 2)
            rad = r.uniform(2, 6)
            c = [(150, 100, 230), (96, 52, 170), (176, 130, 246), (120, 70, 200)][int(r.integers(0, 4))]
            d.ellipse((x - rad, y - rad, x + rad, y + rad), fill=_c4(c))
        return im
    return _tex('carpet', f)


def _chainlink():
    def f():
        W, H = 256, 372
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c = (190, 200, 214, 255)
        st = 32
        for i in range(-14, 12):
            d.line([(i * st, 0), (i * st + H, H)], fill=c, width=3)
            d.line([(i * st, H), (i * st + H, 0)], fill=c, width=3)
        return im
    return _tex('chainlink', f)


def _gravel():
    def f():
        S = 512
        im = Image.new('RGBA', (S, S), _c4((92, 96, 108)))
        d = ImageDraw.Draw(im)
        r = _rng(93, 0)
        for k in range(2600):
            x, y = r.uniform(0, S, 2)
            rad = r.uniform(1.5, 4)
            c = [(120, 124, 136), (74, 78, 90), (140, 142, 150), (100, 104, 116)][int(r.integers(0, 4))]
            d.ellipse((x - rad, y - rad, x + rad, y + rad), fill=_c4(c))
        return im
    return _tex('gravel', f)


def _dark_windows(seed, cols, rows):
    def f():
        W, H = cols * 32, rows * 40
        im = Image.new('RGBA', (W, H), _c4((30, 36, 62)))
        d = ImageDraw.Draw(im)
        r = _rng(seed, 1)
        for i in range(cols):
            for j in range(rows):
                c = (14, 18, 34) if r.uniform() < 0.9 else (40, 48, 80)
                d.rectangle((i * 32 + 7, j * 40 + 8, i * 32 + 25, j * 40 + 32), fill=_c4(c))
        return im
    return _tex(('dwin', seed, cols, rows), f)


def _wood_floor():
    def f():
        W, H = 512, 512
        im = Image.new('RGBA', (W, H), _c4((222, 158, 98)))
        d = ImageDraw.Draw(im)
        r = _rng(94, 0)
        for j in range(16):
            y = j * 32
            off = r.uniform(0, 256)
            c = [(226, 164, 104), (214, 150, 92), (232, 172, 112)][j % 3]
            d.rectangle((0, y, W, y + 32), fill=_c4(c))
            d.line([(0, y), (W, y)], fill=_c4((170, 110, 66)), width=3)
            for k in range(3):
                x = (off + k * 200) % W
                d.line([(x, y), (x, y + 32)], fill=_c4((170, 110, 66)), width=3)
        return im
    return _tex('wood_floor', f)


def _wallpaper():
    def f():
        W, H = 256, 256
        im = Image.new('RGBA', (W, H), _c4((255, 226, 150)))
        d = ImageDraw.Draw(im)
        for i in range(8):
            x = i * 32
            d.rectangle((x, 0, x + 12, H), fill=_c4((255, 236, 178)))
        for i in range(4):
            for j in range(4):
                cx, cy = i * 64 + 26, j * 64 + 32
                d.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), fill=_c4((255, 180, 120)))
        return im
    return _tex('wallpaper', f)


def _yard_view():
    """What the living-room window shows: blue sky, puffy clouds, green hills, a fence and a tree."""
    def f():
        W, H = 512, 448
        im = Image.new('RGBA', (W, H), (0, 0, 0, 255))
        d = ImageDraw.Draw(im)
        for y in range(H):
            k = y / H
            d.line([(0, y), (W, y)], fill=_c4(_lerp((60, 150, 245), (190, 228, 255), min(1, k * 1.4))))
        for (cx, cy, s) in ((120, 90, 1.0), (380, 60, 0.8), (300, 150, 0.6)):
            for dx, dy, r in ((-40, 10, 34), (0, -8, 44), (44, 8, 32), (20, 18, 30), (-20, 20, 28)):
                d.ellipse((cx + dx * s - r * s, cy + dy * s - r * s, cx + dx * s + r * s, cy + dy * s + r * s),
                          fill=_c4(WHITE))
        d.ellipse((-120, 280, 330, 560), fill=_c4((96, 196, 84)))
        d.ellipse((200, 300, 680, 600), fill=_c4((120, 210, 90)))
        d.rectangle((0, 360, W, H), fill=_c4((110, 204, 86)))
        for i in range(0, W, 40):        # white picket fence
            d.rectangle((i + 6, 330, i + 26, 400), fill=_c4(WHITE))
            d.polygon([(i + 6, 330), (i + 16, 318), (i + 26, 330)], fill=_c4(WHITE))
        d.rectangle((0, 350, W, 360), fill=_c4(WHITE))
        d.rectangle((400, 230, 422, 380), fill=_c4((140, 94, 60)))
        d.ellipse((350, 150, 470, 270), fill=_c4((74, 176, 76)))
        d.ellipse((330, 200, 420, 290), fill=_c4((96, 196, 84)))
        return im
    return _tex('yard_view', f)


MONTHS = ('JANUARY', 'FEBRUARY', 'MARCH', 'APRIL', 'MAY', 'JUNE', 'JULY', 'AUGUST', 'SEPTEMBER', 'OCTOBER',
          'NOVEMBER', 'DECEMBER')
MONTH_COLS = [(70, 150, 255), (255, 90, 140), (90, 200, 110), (255, 170, 50), (186, 104, 250), (255, 210, 40),
              (40, 200, 210), (255, 110, 70), (230, 140, 40), (255, 120, 40), (150, 110, 80), (60, 120, 220)]


def _cal_page(m):
    """Month page: coloured picture + month name band on top, 7x5 day grid below."""
    def f():
        W, H = 480, 560
        im = Image.new('RGBA', (W, H), _c4((255, 255, 250)))
        d = ImageDraw.Draw(im)
        col = MONTH_COLS[m]
        d.rectangle((0, 0, W, 210), fill=_c4(_lerp(col, (255, 255, 255), 0.45)))
        # simple picture: hills + sun / snowflake
        d.ellipse((-80, 120, 260, 330), fill=_c4(_lerp(col, (60, 60, 60), 0.25)))
        d.ellipse((180, 140, 560, 360), fill=_c4(col))
        d.ellipse((330, 34, 410, 114), fill=_c4((255, 230, 90)), outline=_c4(INK), width=4)
        d.rectangle((0, 196, W, 284), fill=_c4(col))
        name = MONTHS[m]
        _text(d, (W / 2, 240), name, _fit_px(name, W - 40, 70, 74), WHITE, outline=INK, ow=4)
        gx0, gy0, cw, ch = 24, 298, (W - 48) / 7, 50
        for j in range(5):
            for i in range(7):
                x0, y0 = gx0 + i * cw, gy0 + j * ch
                fill = (255, 236, 236) if i in (0, 6) else (255, 255, 250)
                d.rectangle((x0, y0, x0 + cw, y0 + ch), fill=_c4(fill), outline=_c4((60, 60, 80)), width=3)
                n = j * 7 + i + 1 - (m * 3) % 7
                if 1 <= n <= 30 + (m % 2):
                    _text(d, (x0 + 15, y0 + 15), str(n), 20, INK)
        d.rectangle((0, 0, W - 1, H - 1), outline=_c4((180, 180, 190)), width=3)
        return im
    return _tex(('calpage', m), f)


def _tv_screen():
    def f():
        W, H = 384, 224
        im = Image.new('RGBA', (W, H), _c4((60, 170, 255)))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 150, W, H), fill=_c4((90, 210, 90)))
        d.ellipse((40, 30, 110, 100), fill=_c4((255, 230, 80)))
        d.rectangle((210, 80, 300, 160), fill=_c4((255, 110, 120)))
        d.polygon([(200, 80), (255, 40), (310, 80)], fill=_c4((200, 60, 80)))
        d.rectangle((240, 115, 268, 160), fill=_c4((255, 220, 150)))
        return im
    return _tex('tv', f)


def _frame_pic(k):
    def f():
        W, H = 200, 160
        bg = [(120, 200, 255), (255, 200, 120), (180, 240, 180)][k]
        im = Image.new('RGBA', (W, H), _c4(bg))
        d = ImageDraw.Draw(im)
        if k == 0:
            d.polygon([(0, 160), (80, 50), (150, 160)], fill=_c4((110, 120, 150)))
            d.polygon([(60, 160), (140, 70), (200, 160)], fill=_c4((90, 100, 130)))
            d.polygon([(80, 50), (95, 70), (65, 70)], fill=_c4(WHITE))
        elif k == 1:
            d.ellipse((60, 30, 140, 110), fill=_c4((255, 120, 60)))
            d.rectangle((0, 110, W, H), fill=_c4((70, 140, 230)))
        else:
            d.ellipse((70, 40, 130, 100), fill=_c4((250, 222, 190)))
            d.rectangle((60, 100, 140, 160), fill=_c4(RED))
            d.rectangle((70, 30, 130, 50), fill=_c4((170, 110, 60)))
        return im
    return _tex(('pic', k), f)


# ================================================================ POWER STATION
PC = np.array([0.0, 0.0, -600.0])
PX0, PX1 = -16.0, 16.0
PZ0, PZ1 = -624.0, -566.0
PCEIL = 18.0
RUG_P = (-2.0, 0.14, -597.6)            # Milo's feet (on the rug pile base)
RUG_YAW = 35.0
TOUCH_POSE = {'pos': RUG_P, 'yaw': RUG_YAW, 'arm_r': (72.0, 20.0)}


def _touch_geom():
    """Fist end + reach direction for TOUCH_POSE (computed from the rig, so the recipe is exact)."""
    try:
        import toon as A                   # the film's rig (mitt hands)
        reach = 0.2
    except ImportError:
        import avatar as A
        reach = 0.22
    H = A.hand_matrix('milo', TOUCH_POSE)
    o = H[:3, 3]
    y = H[:3, 1]
    tip = o - reach * y                    # end of the hand (mitt tip / fist face)
    d = -y.copy()
    d[1] = 0.0
    d /= np.linalg.norm(d)
    return tip, d


WIRE_TIP, WIRE_DIR = _touch_geom()


def _turbine(g, x, z, flip):
    """Giant turbine-generator, axis X, centre (x, ., z). Static part."""
    L, R = 11.0, 3.0
    cy = 4.6
    # plinth with hazard band
    g.box((L + 2.0, 1.2, 2 * R + 1.6), (x, 0.6, z), GREY_D)
    g.tbox((L + 2.04, 0.5, 2 * R + 1.64), (x, 0.75, z), YEL, {'front': _hazard(512, 64, 14), 'back': _hazard(512, 64, 14),
           'left': _hazard(256, 64, 7), 'right': _hazard(256, 64, 7)}, 'haz_plinth')
    # feet saddles
    for sx in (-L / 2 + 1.5, L / 2 - 1.5):
        g.box((1.2, 2.2, 2 * R), (x + sx, 2.1, z), GREY)
    # housing: big rounded cylinder (axis X)
    g.rcyl(R, L, (x, cy, z), YEL, rot=(0, 0, 90), rnd=0.5, seg=28)
    # ribs
    for k in range(5):
        sx = -L / 2 + 1.3 + k * (L - 2.6) / 4
        g.cyl(R + 0.14, 0.4, (x + sx, cy, z), YEL_D, rot=(0, 0, 90), seg=28)
    # hazard ring band
    g.cyl(R + 0.08, 0.9, (x, cy, z), INK, rot=(0, 0, 90), seg=28)
    # end caps (grey) + bolt rings
    for s in (-1, 1):
        g.rcyl(R * 0.92, 0.7, (x + s * (L / 2 + 0.2), cy, z), GREY_L, rot=(0, 0, 90), rnd=0.2, seg=28)
        g.cyl(R * 0.45, 0.8, (x + s * (L / 2 + 0.6), cy, z), GREY_D, rot=(0, 0, 90), seg=18)
    # top intake box + pipes to ceiling
    g.box((4.0, 1.4, 2.6), (x, cy + R + 0.5, z), GREY)
    for dz in (-0.7, 0.7):
        g.cyl(0.42, PCEIL - (cy + R + 1.2), (x + (1.0 if flip else -1.0), (cy + R + 1.2 + PCEIL) / 2, z + dz), GREY_L,
              seg=14)
    # big dial on front face + gauge plate
    fz = z + R + 0.05
    g.box((3.4, 3.4, 0.3), (x, cy, fz - 0.4), GREY_L)
    g.quad((3.0, 3.0), (x, cy, fz - 0.22), _dial(1), ('dial', 1), cast=False)
    # name-free label strip + indicator housing
    g.box((5.4, 0.8, 0.4), (x, cy - 2.4, fz - 0.6), INK)
    # side gauge boxes
    for s in (-1, 1):
        g.box((1.6, 1.6, 0.5), (x + s * 3.6, cy + 0.6, fz - 0.65), GREY_L)
        g.quad((1.3, 1.3), (x + s * 3.6, cy + 0.6, fz - 0.38), _dial(0), ('dial', 0), cast=False)


TURB = [(-7.6, -613.5, False), (7.6, -613.5, True)]
DIAL_C = []         # (centre xyz, radius, speed, phase) of needles
for (tx, tz, fl) in TURB:
    fz = tz + 3.0 + 0.05
    DIAL_C.append(((tx, 4.6, fz - 0.15), 1.2, 0.9, tx))
    for s in (-1, 1):
        DIAL_C.append(((tx + s * 3.6, 5.2, fz - 0.33), 0.52, 1.7, tx * s))
LIGHTS_P = []       # (pos, color index, freq, phase, size)


def _power_static():
    g = _G()
    zc = (PZ0 + PZ1) / 2
    W, L = PX1 - PX0, PZ1 - PZ0
    # floor, ceiling, walls
    g.tbox((W + 1, 0.2, L + 1), (0, -0.1, zc), (124, 142, 162), {'top': _floor_power()}, 'floor_power', cast=False)
    # yellow safety walk lines
    for x in (-5.2, 5.2):
        g.box((0.3, 0.02, L - 4), (x, 0.01, zc + 1), YEL, bevel=False, cast=False)
    g.box((W - 2, 0.02, 0.3), (0, 0.01, -606.0), YEL, bevel=False, cast=False)
    g.box((W + 1, 0.4, L + 1), (0, PCEIL + 0.2, zc), (196, 206, 222), bevel=False, cast=False)
    wall = _wall_power()
    g.tbox((W + 1, PCEIL, 0.4), (0, PCEIL / 2, PZ0 - 0.2), (174, 204, 232), {'front': wall}, 'wall_p', cast=False)
    g.tbox((W + 1, PCEIL, 0.4), (0, PCEIL / 2, PZ1 + 0.2), (174, 204, 232), {'back': wall}, 'wall_p', cast=False)
    g.tbox((0.4, PCEIL, L + 1), (PX0 - 0.2, PCEIL / 2, zc), (174, 204, 232), {'right': wall}, 'wall_p', cast=False)
    g.tbox((0.4, PCEIL, L + 1), (PX1 + 0.2, PCEIL / 2, zc), (174, 204, 232), {'left': wall}, 'wall_p', cast=False)
    # skirting hazard bands
    g.tbox((W, 0.7, 0.1), (0, 0.35, PZ0 + 0.05), YEL, {'front': _hazard(1024, 32, 40)}, 'haz_skirt', cast=False)
    for s in (-1, 1):
        g.tbox((0.1, 0.7, L), (s * (PX1 - 0.05), 0.35, zc), YEL,
               {'left' if s > 0 else 'right': _hazard(1024, 32, 40)}, 'haz_skirt', cast=False)
    # clerestory windows (glowing sky strips) on the back wall
    for i in range(6):
        x = -12.5 + i * 5.0
        g.box((3.6, 2.2, 0.2), (x, 15.6, PZ0 + 0.1), (180, 230, 255), bevel=False, emit=0.9, unlit=True, cast=False)
        g.box((3.9, 0.25, 0.4), (x, 14.4, PZ0 + 0.2), GREY_D, bevel=False, cast=False)
    # steel columns (yellow, hazard foot) + roof trusses
    for x in (-15.2, 15.2):
        for z in (-622.6, -610.0, -597.0, -586.0):
            g.box((1.0, PCEIL, 1.0), (x, PCEIL / 2, z), YEL, cast=False)
            g.tbox((1.06, 1.4, 1.06), (x, 0.7, z), YEL, {f: _hazard(128, 128, 3) for f in
                   ('front', 'back', 'left', 'right')}, 'haz_col', cast=False)
    for z in (-620.0, -610.0, -600.0, -590.0):
        g.box((W, 0.7, 0.6), (0, PCEIL - 0.6, z), GREY_D, cast=False)
        for x in (-10.0, 0.0, 10.0):
            g.box((4.4, 0.12, 2.0), (x, PCEIL - 1.0, z + 5.0), (255, 252, 236), bevel=False, emit=1.0, unlit=True,
                  cast=False)
            g.box((4.6, 0.3, 2.2), (x, PCEIL - 0.85, z + 5.0), GREY_D, bevel=False, cast=False)
    # catwalk across the back wall at y 9.5
    cy = 9.5
    g.box((W, 0.35, 2.4), (0, cy, PZ0 + 1.3), GREY)
    g.box((W, 0.25, 0.25), (0, cy + 1.3, PZ0 + 2.4), YEL)
    g.box((W, 0.2, 0.2), (0, cy + 0.7, PZ0 + 2.4), YEL)
    for i in range(17):
        g.box((0.18, 1.3, 0.18), (PX0 + 1 + i * 1.875, cy + 0.65, PZ0 + 2.4), YEL)
    for x in (-11.0, 0.0, 11.0):
        g.box((0.5, cy, 0.5), (x, cy / 2, PZ0 + 2.3), GREY_D)
    # big DANGER sign on the back wall (above the catwalk, centre)
    g.box((6.2, 4.6, 0.3), (0, 13.0, PZ0 + 0.3), INK)
    g.quad((5.8, 4.2), (0, 13.0, PZ0 + 0.5), _danger(), 'danger', cast=False)
    # turbines
    for (tx, tz, fl) in TURB:
        _turbine(g, tx, tz, fl)
    # flywheel housings between the turbines (centre)
    g.box((3.0, 6.0, 4.0), (0, 3.0, -613.5), GREY_L)
    g.tbox((3.04, 0.8, 4.04), (0, 0.4, -613.5), YEL, {'front': _hazard(256, 64, 7)}, 'haz_small')
    # thick cable bundles from the turbines along the floor to the right cabinets
    for k, col in enumerate((COPPER, INK, COPPER_D)):
        pts = _bez((7.6 + 3.5, 1.0 + 0.3 * k, -609.6), (12, 0.4, -606), (13, 0.4, -603), (13.6, 0.5 + 0.3 * k, -596.5), 8)
        for a, b in zip(pts[:-1], pts[1:]):
            _seg(g.items, a, b, 0.24, col, seg=10)
    # switchgear cabinets on the right wall
    for i in range(4):
        z = -606.5 + i * 3.4
        g.box((2.0, 8.2, 3.2), (PX1 - 1.1, 4.1, z), (120, 190, 160))
        g.box((0.12, 7.0, 2.6), (PX1 - 2.15, 4.4, z), (150, 214, 184))
        g.box((0.2, 0.9, 0.3), (PX1 - 2.25, 4.4, z + 1.0), GREY_D)        # handle
        g.box((0.1, 1.2, 1.2), (PX1 - 2.22, 6.6, z), YEL)
        g.quad((1.0, 1.0), (PX1 - 2.29, 6.6, z), _dial(0), ('dial', 0), rot=(-90, 0, 0), cast=False)
        for j in range(3):
            LIGHTS_P.append(((PX1 - 2.25, 2.4, z - 0.8 + j * 0.8), (i + j) % 4, 1.1 + 0.37 * ((i * 3 + j) % 5),
                             0.13 * (i * 7 + j * 3), 0.17))
    # control console on the left
    cx, cz = -10.6, -601.0
    g.box((3.0, 3.0, 7.0), (cx, 1.5, cz), (110, 130, 200))
    g.box((2.8, 0.4, 6.8), (cx + 0.3, 3.05, cz), (140, 160, 226), rot=(0, 0, -18))
    g.box((1.4, 4.4, 7.0), (cx - 1.4, 5.0, cz), (110, 130, 200))
    for k in range(3):
        g.box((0.2, 1.6, 2.0), (cx - 0.62, 5.4, cz - 2.3 + 2.3 * k), INK)
        g.quad((1.8, 1.25), (cx - 0.5, 5.4, cz - 2.3 + 2.3 * k), _screen(k), ('screen', k), rot=(90, 0, 0),
               emit=0.8, unlit=True, cast=False)
    for j in range(6):
        for i in range(2):
            col = [RED, GREEN, YEL, BLUE, (255, 140, 40), WHITE][(i + j) % 6]
            g.cyl(0.2, 0.25, (cx + 0.1 + i * 0.75, 3.35 - i * 0.24, cz - 2.6 + j * 1.04), col, rot=(0, 0, -18),
                  seg=10)
    for k in range(2):
        g.quad((1.1, 1.1), (cx - 0.5, 3.9 + 3.4, cz - 1.6 + 3.2 * k), _dial(0), ('dial', 0), rot=(90, 0, 0),
               cast=False)
        g.box((0.2, 1.3, 1.3), (cx - 0.62, 7.3, cz - 1.6 + 3.2 * k), GREY_L)
    # big red lever
    g.box((0.6, 0.6, 0.6), (cx + 0.6, 3.5, cz + 3.0), GREY_D)
    _seg(g.items, (cx + 0.6, 3.5, cz + 3.0), (cx + 1.2, 5.0, cz + 3.0), 0.12, GREY_L)
    g.sph(0.32, (cx + 1.2, 5.1, cz + 3.0), RED)
    for j in range(8):
        LIGHTS_P.append(((cx - 0.55, 7.8 + (j % 2) * 0.0, cz - 3.0 + j * 0.85), j % 4, 0.9 + 0.31 * (j % 3),
                         0.21 * j, 0.15))
    # indicator rows on the turbines' label strips
    for (tx, tz, fl) in TURB:
        for j in range(6):
            LIGHTS_P.append(((tx - 2.1 + j * 0.84, 4.6 - 2.4, tz + 3.0 - 0.38), j % 4, 1.3 + 0.2 * (j % 3),
                             0.17 * j + tx, 0.2))
    # catwalk beacons
    for x in (-13.0, 13.0):
        LIGHTS_P.append(((x, 12.0, PZ0 + 0.6), 0, 1.0, 0.5 if x > 0 else 0.0, 0.45))

    # ---- the hero terminal: post + copper cable from the ceiling + exposed tip
    tip, d = WIRE_TIP, WIRE_DIR
    head = tip + d * 1.15
    post = np.array([head[0] + d[0] * 0.2, 0.0, head[2] + d[2] * 0.2])
    yaw = math.degrees(math.atan2(-d[0], -d[2]))      # local +Z points back at Milo
    Mp = trans(post[0], 0.0, post[2]) @ rot_y(yaw)
    gp = g.sub(Mp)
    gp.box((1.8, 0.5, 1.8), (0, 0.25, 0), GREY_D)
    gp.tbox((1.4, 1.2, 1.4), (0, 1.1, 0), YEL, {f: _hazard(128, 128, 3) for f in ('front', 'back', 'left', 'right')},
            'haz_col')
    gp.box((1.0, 1.6, 1.0), (0, 2.5, 0), GREY_L)
    hy = tip[1]
    # insulator discs under the head
    for k in range(2):
        gp.cyl(0.55, 0.16, (0, 2.6 + 0.22 * 0 + 0.25 * k + 0.6, 0), (250, 246, 236), seg=14)
    gp.box((1.4, 1.1, 1.4), (0, hy - 0.05 + 0.25, -0.2), GREY)          # terminal head block
    gp.box((1.5, 0.2, 1.5), (0, hy + 0.85, -0.2), YEL_D)
    # small danger plate on the post (faces the camera side)
    gp.quad((1.0, 0.75), (0, 1.1, 0.72), _danger(), 'danger', cast=False)
    # copper rod from the head toward Milo, then the exposed bright tip
    rod0 = head + np.array([0, 0.0, 0]) - d * 0.1
    rod1 = tip + d * 0.42
    _seg(g.items, rod0, rod1, 0.2, COPPER, seg=14)
    _seg(g.items, rod1 - d * 0.1, rod1 + d * 0.05, 0.3, COPPER_D, seg=14)          # crimp collar
    _seg(g.items, rod1, tip + d * 0.08, 0.15, COPPER_L, seg=12, emit=0.35)         # bare copper
    side = np.array([-d[2], 0.0, d[0]])
    for k in range(7):                                                              # splayed bare strands
        a = 2 * math.pi * k / 7
        off = side * math.cos(a) * 0.09 + np.array([0, 1.0, 0]) * math.sin(a) * 0.09
        _seg(g.items, tip + d * 0.1 + off, tip + off * 1.9 - d * 0.04, 0.035, COPPER_L, seg=5, emit=0.5)
    # the THICK COPPER CABLE: ceiling clamp -> big droop -> into the top of the head
    top = np.array([head[0] + 1.6, PCEIL - 0.6, head[2] - 4.5])
    g.box((1.6, 0.8, 1.6), tuple(top + np.array([0, 0.2, 0])), GREY_D)
    g.box((1.0, 0.5, 1.0), tuple(top - np.array([0, 0.4, 0])), YEL)
    entry = np.array([head[0], hy + 0.95, head[2]]) - d * 0.0
    pts = _bez(top - np.array([0, 0.6, 0]), top - np.array([0, 9.0, 0]), entry + np.array([0, 5.0, -0.5]), entry, 16)
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        _seg(g.items, a, b, 0.38, COPPER if i % 2 else (204, 108, 48), seg=14)
        if i % 3 == 1:
            _seg(g.items, a + (b - a) * 0.45, a + (b - a) * 0.6, 0.42, COPPER_D, seg=14)
    _seg(g.items, entry - np.array([0, 0.1, 0]), entry + np.array([0, 0.35, 0]), 0.5, GREY_D, seg=14)

    # ---- the SHAG RUG (base + tufts, one RNG per tuft)
    rx, rz = 3.4, 4.1
    cxr, czr = RUG_P[0] + 0.6, RUG_P[2] + 2.2
    g.tbox((2 * rx, 0.14, 2 * rz), (cxr, 0.07, czr), PINK, {'top': _shag_tex()}, 'shag_base', cast=False)
    cols = [PINK, PINK_L, PINK_D, (255, 120, 210)]
    sp = 0.24
    nx, nz = int(2 * rx / sp), int(2 * rz / sp)
    k = 0
    for i in range(nx + 1):
        for j in range(nz + 1):
            r = _rng(700, k)
            jx, jz, h, yw, pt, rl, ci, s = (r.uniform(-0.1, 0.1), r.uniform(-0.1, 0.1), r.uniform(0.3, 0.5),
                                           r.uniform(0, 90), r.uniform(-30, 30), r.uniform(-30, 30),
                                           int(r.integers(0, 4)), r.uniform(0.09, 0.14))
            k += 1
            x = cxr - rx + i * sp + jx
            z = czr - rz + j * sp + jz
            edge = (i in (0, nx)) or (j in (0, nz))
            g.items.append(_tuft(trans(x, 0.1, z) @ rot_y(yw * 4) @ rot_x(pt) @ rot_z(rl)
                                 @ scale_m(s * 2.6, h * 1.05, s * 2.6), cols[ci], cast=False))
    return g.items


_P_STATIC = None


def _power_anim(t):
    out = []
    for (pos, ci, fr, ph, sz) in LIGHTS_P:
        on = ((t * fr + ph) % 1.0) < 0.55
        col = LIGHT_COLS[ci]
        out.append({'kind': 'sphere', 'radius': sz, 'color': col if on else _sh(col, 0.35),
                    'emit': 1.0 if on else 0.0, 'unlit': on, 'cast': False, 'm': trans(*pos)})
        if on and sz > 0.3:
            out.append(P.glow(pos, sz * 4, col, 0.6))
    for i, (c, r, sp, ph) in enumerate(DIAL_C):
        a = 40 * math.sin(t * sp + ph) + 10 * math.sin(t * sp * 3.1 + ph * 2)
        M = trans(*c) @ rot_z(-a) @ trans(0, r * 0.4, 0)
        out.append({'kind': 'box', 'size': (r * 0.1, r * 0.85, 0.06), 'color': RED, 'bevel': False, 'cast': False,
                    'm': M})
        out.append({'kind': 'cyl', 'radius': r * 0.1, 'height': 0.1, 'segments': 10, 'color': INK, 'cast': False,
                    'm': trans(c[0], c[1], c[2] + 0.04) @ rot_x(90)})
    # flywheels on the turbines' inner end caps (spinning spokes)
    for (tx, tz, fl) in TURB:
        x = tx + (-1 if tx > 0 else 1) * (5.5 + 0.95)
        ang = (t * 360 * 0.8) % 90.0
        for k in range(2):
            out.append({'kind': 'box', 'size': (0.25, 4.4, 0.5), 'color': YEL_D, 'bevel': False,
                        'm': trans(x, 4.6, tz) @ rot_x(ang + 90 * k)})
    return out


def power_items(t=0.0):
    global _P_STATIC
    if _P_STATIC is None:
        _P_STATIC = _power_static()
    return list(_P_STATIC) + _power_anim(t)


POWER = {
    'rug': RUG_P,
    'wire_tip': tuple(float(v) for v in WIRE_TIP),        # fist end of TOUCH_POSE = the copper tip
    'wire_dir': tuple(float(v) for v in WIRE_DIR),        # horizontal direction from the hand into the terminal
    'rug_center': (RUG_P[0] + 0.6, 0.14, RUG_P[2] + 2.2),
    'console': (-10.6, 3.2, -601.0),
    'turbine_l': (-7.6, 4.6, -613.5), 'turbine_r': (7.6, 4.6, -613.5),
    'danger_sign': (0.0, 13.0, PZ0 + 0.5),
    'room': {'x': (PX0, PX1), 'z': (PZ0, PZ1), 'ceiling': PCEIL},
}
POWER['yaw'] = {'rug': RUG_YAW, 'rug_center': RUG_YAW, 'console': -90.0}

def _touch_cam():
    d = WIRE_DIR
    p = np.array([-d[2], 0.0, d[0]])                     # perpendicular to the reach, toward the camera side
    tgt = WIRE_TIP - d * 0.5 + np.array([0.0, -0.45, 0.0])
    v = np.array([-0.25, 0.0, 1.0])
    v /= np.linalg.norm(v)
    pos = tgt + v * 9.0 + np.array([0.0, 1.2, 0.0])
    return {'pos': tuple(round(float(x), 3) for x in pos), 'target': tuple(round(float(x), 3) for x in tgt), 'fov': 36}


POWER_CAMS = {
    'wide': {'pos': (2.0, 11.0, -569.0), 'target': (-0.5, 3.8, -605.0), 'fov': 62},
    'medium': {'pos': (-0.6, 4.4, -584.0), 'target': (-0.9, 3.2, -597.5), 'fov': 41},
    'feet': {'pos': (-0.8, 2.4, -591.5), 'target': (-1.8, 0.2, -597.8), 'fov': 50},
    'touch': _touch_cam(),
}

POWER_SKY = {'top': (210, 226, 240), 'horizon': (210, 226, 240), 'bottom': (200, 214, 230), 'stars': 0.0}
POWER_LIGHT = {'dir': (0.3, -1.0, -0.45), 'ambient': 0.68, 'key': 0.44,
               'color': (255, 248, 232), 'ambient_color': (236, 242, 255)}
POWER_POST = {'bloom': 0.35, 'vignette': 0.12, 'grade': (252, 252, 255), 'saturation': 1.14}
POWER_LOOK = {'sky': POWER_SKY, 'light': POWER_LIGHT, 'post': POWER_POST,
              'shadows': {'strength': 0.4, 'radius': 20, 'soft': 1.2, 'center': RUG_P}}


def power_look(center=None, radius=20, strength=None):
    d = {'sky': dict(POWER_SKY), 'light': dict(POWER_LIGHT), 'post': dict(POWER_POST),
         'shadows': dict(POWER_LOOK['shadows'], radius=radius)}
    if center is not None:
        d['shadows']['center'] = tuple(center)
    if strength is not None:
        d['shadows']['strength'] = strength
    return d


# ================================================================ SUBSTATION
SC = np.array([220.0, 0.0, 220.0])
SX0, SX1, SZ0, SZ1 = 194.0, 248.0, 192.0, 246.0
PAD_Y = 0.15
CART_STOP = (217.4, PAD_Y, 220.0)
CART_YAW = 90.0
BOX_HALF = 1.3
TAP = (CART_STOP[0] + BOX_HALF + 0.45, PAD_Y + 1.0 + 3.3, 220.0)
MOON_DIR = (-0.35, 0.55, -1.0)
WORK_LIGHTS = [(206.0, 226.0), (236.0, 228.0), (228.0, 206.5)]


def _insulator(g, base, h, r=0.34, n=None, col=(236, 232, 222)):
    n = n or max(3, int(h / 0.32))
    x, y, z = base
    g.cyl(r * 0.45, h, (x, y + h / 2, z), _sh(col, 0.85), seg=10)
    for k in range(n):
        g.cyl(r, 0.13, (x, y + 0.2 + k * (h - 0.3) / max(1, n - 1), z), col, seg=12)


def _transformer(g, x, z):
    g.box((7.0, 0.6, 5.0), (x, 0.3, z), (150, 150, 156))
    g.box((5.6, 4.6, 3.6), (x, 2.9, z), (96, 140, 120))
    g.box((5.9, 0.4, 3.9), (x, 5.3, z), (80, 120, 104))
    for s in (-1, 1):                         # radiator fins
        for k in range(6):
            g.box((0.14, 3.6, 1.1), (x - 2.2 + k * 0.88, 2.8, z + s * 2.3), (110, 156, 134), bevel=False)
    g.cyl(1.0, 3.0, (x, 6.6, z - 1.2), (110, 156, 134), rot=(0, 0, 90), seg=16)   # conservator tank
    for k in range(3):
        _insulator(g, (x - 1.6 + k * 1.6, 5.5, z + 0.4), 2.4)
    g.box((1.6, 1.0, 0.1), (x + 1.6, 3.2, z + 1.86), YEL)                         # warning plate
    g.quad((1.4, 0.9), (x + 1.6, 3.2, z + 1.93), _danger(), 'danger', cast=False)


def _lattice(g, x0, x1, z, h=14.0, col=(170, 180, 196)):
    """H-frame gantry: two lattice legs + top beam (thin boxes with X bracing)."""
    for x in (x0, x1):
        for dx in (-0.6, 0.6):
            for dz in (-0.6, 0.6):
                g.box((0.18, h, 0.18), (x + dx, h / 2, z + dz), col, bevel=False)
        for k in range(int(h / 2)):
            y0 = k * 2.0
            for dz in (-0.6, 0.6):
                _bseg(g.items, (x - 0.6, y0, z + dz), (x + 0.6, y0 + 2.0, z + dz), 0.1, col)
                _bseg(g.items, (x + 0.6, y0, z + dz), (x - 0.6, y0 + 2.0, z + dz), 0.1, col)
            for dx in (-0.6, 0.6):
                _bseg(g.items, (x + dx, y0, z - 0.6), (x + dx, y0 + 2.0, z + 0.6), 0.1, col)
    # top truss
    for dy in (-0.5, 0.5):
        for dz in (-0.6, 0.6):
            g.box((x1 - x0 + 1.2, 0.18, 0.18), ((x0 + x1) / 2, h + dy, z + dz), col, bevel=False)
    n = int((x1 - x0) / 1.4)
    for k in range(n):
        xa = x0 + k * (x1 - x0) / n
        xb = x0 + (k + 1) * (x1 - x0) / n
        for dz in (-0.6, 0.6):
            _bseg(g.items, (xa, h - 0.5, z + dz), (xb, h + 0.5, z + dz), 0.1, col)
    for k in range(3):                        # hanging insulator strings
        xi = x0 + (k + 1) * (x1 - x0) / 4
        for i in range(5):
            g.cyl(0.32, 0.12, (xi, h - 1.0 - i * 0.3, z), (236, 232, 222), seg=10)


def _fence(g, a, b, h=6.0, gate=None):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    L = float(np.linalg.norm(b - a))
    d = (b - a) / L
    yaw = math.degrees(math.atan2(d[0], d[2])) - 90.0
    n = max(1, int(round(L / 4.0)))
    img = _chainlink()
    for k in range(n + 1):
        p = a + d * L * k / n
        g.cyl(0.12, h + 0.4, (p[0], (h + 0.4) / 2, p[2]), (160, 170, 186), seg=8)
    for k in range(n):
        p0 = a + d * L * k / n
        p1 = a + d * L * (k + 1) / n
        m = (p0 + p1) / 2
        if gate is not None and abs(float(np.dot(m - a, d)) - gate) < 3.0:
            continue
        seglen = L / n
        g.quad((seglen, h - 0.2), (m[0], h / 2, m[2]), img, 'chainlink', rot=(yaw, 0, 0), cast=False)
        _bseg(g.items, (p0[0], h, p0[2]), (p1[0], h, p1[2]), 0.1, (160, 170, 186))
        # barbed wire: three strands angled outward
        for s in range(3):
            _bseg(g.items, (p0[0], h + 0.25 + s * 0.25, p0[2]), (p1[0], h + 0.25 + s * 0.25, p1[2]), 0.04,
                  (120, 128, 140))


def _sub_static(ground):
    g = _G()
    if ground:
        g.box((1400, 0.2, 1400), (220, -0.16, 220), (34, 52, 46), bevel=False, cast=False)
    # gravel yard + concrete path / pad
    g.tbox((SX1 - SX0, 0.12, SZ1 - SZ0), ((SX0 + SX1) / 2, 0.0, (SZ0 + SZ1) / 2), (92, 96, 108),
           {'top': _gravel()}, 'gravel', bevel=False, cast=False)
    g.box((SX1 - SX0 - 22, 0.2, 6.0), ((SX0 + 0.5 + 222) / 2, 0.05, 220.0), (176, 176, 170), bevel=False, cast=False)
    g.box((10.0, 0.24, 9.0), (222.5, 0.04, 220.0), (190, 188, 180), bevel=False, cast=False)
    for k in range(8):                       # path expansion joints
        g.box((0.08, 0.02, 6.0), (198 + k * 3.0, 0.155, 220.0), (130, 130, 128), bevel=False, cast=False)
    # yellow stop line + hazard edge at the cart stop
    g.tbox((0.5, 0.03, 6.0), (CART_STOP[0] + BOX_HALF + 0.05, 0.16, 220.0), YEL,
           {'top': _hazard(64, 512, 2)}, 'haz_stop', bevel=False, cast=False)
    # fence (gate on the left side around z 220)
    _fence(g, (SX0, 0, SZ0), (SX1, 0, SZ0))
    _fence(g, (SX0, 0, SZ0), (SX0, 0, SZ1), gate=28.0)
    _fence(g, (SX1, 0, SZ0), (SX1, 0, SZ1))
    # gate leaves swung open
    for s in (-1, 1):
        g.quad((4.0, 5.8), (SX0 - 1.6, 3.0, 220.0 + s * 4.6), _chainlink(), 'chainlink', rot=(25 * s, 0, 0),
               cast=False)
    # transformers + lattice + bus wires
    for x in (204.0, 220.0, 236.0):
        _transformer(g, x, 205.0)
    _lattice(g, 198.0, 242.0, 199.0, 15.0)
    _lattice(g, 200.0, 240.0, 212.5, 11.0)
    for x in (209.0, 231.0):                 # free-standing insulator stacks on steel stands
        g.box((1.2, 3.0, 1.2), (x, 1.5, 212.5 + 3.5), (170, 180, 196))
        _insulator(g, (x, 3.0, 216.0), 3.0, r=0.42)
    for k in range(3):                        # sagging bus wires gantry -> gantry
        xa = 198.0 + (k + 1) * 44.0 / 4
        xb = 200.0 + (k + 1) * 40.0 / 4
        pts = _bez((xa, 13.4, 199.0), (xa, 10.8, 204.0), (xb, 9.6, 208.0), (xb, 9.6, 212.5), 6)
        for a, b in zip(pts[:-1], pts[1:]):
            _seg(g.items, a, b, 0.07, (60, 64, 76), seg=6)
    # the TAP: concrete pedestal + steel column + huge insulator + copper lug pointing -X toward the cart
    tx, ty, tz = TAP
    px = tx + 1.7
    g.box((3.0, 1.2, 3.0), (px, 0.6 + PAD_Y, tz), (186, 184, 176))
    g.tbox((3.04, 0.4, 3.04), (px, 1.0 + PAD_Y, tz), YEL, {f: _hazard(256, 32, 6) for f in
           ('front', 'back', 'left', 'right')}, 'haz_ped')
    g.box((1.4, ty - 1.4, 1.4), (px, (ty - 1.4) / 2 + 1.2, tz), (126, 134, 150))
    _insulator(g, (px, ty - 1.2, tz), 2.0, r=0.62, n=6, col=(150, 80, 60))
    g.box((1.8, 1.4, 1.8), (px, ty + 0.0, tz), (120, 126, 140))
    g.box((2.0, 0.25, 2.0), (px, ty + 0.8, tz), YEL)
    _seg(g.items, (px - 0.9, ty, tz), (tx + 0.35, ty, tz), 0.3, COPPER, seg=14)
    _seg(g.items, (tx + 0.55, ty, tz), (tx + 0.25, ty, tz), 0.4, COPPER_D, seg=14)
    _seg(g.items, (tx + 0.3, ty, tz), (tx + 0.05, ty, tz), 0.22, (232, 124, 36), seg=12, emit=0.4)
    g.items.append({'kind': 'sphere', 'radius': 0.17, 'color': (250, 150, 50), 'emit': 0.5, 'm': trans(tx + 0.05, ty, tz)})
    # massive cable: from the transformer bushing overhead, big droop, into the top of the tap
    pts = _bez((220.0, 8.0, 205.4), (221.0, 9.0, 212.0), (px, ty + 6.0, tz - 1.0), (px, ty + 0.9, tz), 12)
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        _seg(g.items, a, b, 0.42, (40, 40, 48) if i % 2 else (52, 52, 60), seg=12)
    g.box((0.9, 0.6, 0.9), (px - 0.2, ty + 0.95 + 0.25, tz), COPPER_D)
    # danger sign on the pedestal (faces camera)
    g.quad((1.4, 1.05), (px, 0.8 + PAD_Y + 0.9 + 0.2, tz + 1.53), _danger(), 'danger', cast=False)
    # work lights on poles: pole + head (emit) + glow + warm ground pool
    for (lx, lz) in WORK_LIGHTS:
        g.cyl(0.18, 9.0, (lx, 4.5, lz), (150, 156, 168), seg=10)
        g.box((1.2, 0.6, 0.6), (lx, 9.0, lz), (60, 64, 76))
        g.box((1.0, 0.5, 0.2), (lx, 8.9, lz + 0.32), (255, 236, 180), emit=1.0, unlit=True, cast=False)
        g.items.append(P.glow((lx, 8.9, lz + 0.6), 2.2, (255, 214, 140), 0.85))
        g.items.append({'kind': 'quad', 'size': (16.0, 16.0), 'img': P._radial('glow', (255, 190, 110)),
                        'tex_key': ('fx_glow', (255, 190, 110)), 'pos': (lx + (220 - lx) * 0.35, 0.2,
                        lz + (220 - lz) * 0.35), 'rot': (0, -90, 0), 'alpha': 0.5, 'blend': 'add', 'unlit': True,
                        'cast': False})
    # blackout city: dark blocks + dark windows in a ring outside the yard
    for k in range(34):
        r = _rng(811, k)
        ang = r.uniform(-1.25, 1.25) * math.pi * 0.5 + math.pi        # mostly behind (toward -Z)
        dist = r.uniform(70, 190)
        w, h, dd = r.uniform(10, 22), r.uniform(10, 44), r.uniform(10, 20)
        shade = r.uniform(0.75, 1.15)
        bx = 220 + dist * math.sin(ang)
        bz = 220 + dist * math.cos(ang)
        cols, rows = max(2, int(w / 3)), max(2, int(h / 3.5))
        img = _dark_windows(k % 6, cols, rows)
        tex = {f: img for f in ('front', 'back', 'left', 'right')}
        g.tbox((w, h, dd), (bx, h / 2 - 0.1, bz), _sh((30, 36, 62), shade), tex, ('dwin', k % 6, cols, rows),
               rot=(math.degrees(ang), 0, 0), cast=False)
        g.box((w * 0.3, 1.6, dd * 0.3), (bx, h + 0.7, bz), _sh((26, 30, 52), shade), rot=(math.degrees(ang), 0, 0),
              cast=False)
    # a dead streetlamp row outside the fence (front-left)
    for k in range(4):
        x = 200.0 + k * 14.0
        g.cyl(0.16, 8.0, (x, 4.0, 254.0), (60, 66, 80), seg=8)
        g.box((1.4, 0.3, 0.5), (x - 0.6, 8.0, 254.0), (60, 66, 80))
    return g.items


_S_STATIC = {}


def substation_items(t=0.0, ground=True):
    key = bool(ground)
    if key not in _S_STATIC:
        _S_STATIC[key] = _sub_static(key)
    out = list(_S_STATIC[key])
    # red aviation beacons on the gantries + amber beacon on the tap (blink)
    for i, (x, y, z) in enumerate(((198.0, 15.8, 199.0), (242.0, 15.8, 199.0), (TAP[0] + 1.7, TAP[1] + 1.1, TAP[2]))):
        on = ((t * 0.9 + 0.37 * i) % 1.0) < 0.5
        col = (255, 60, 50) if i < 2 else (255, 170, 30)
        out.append({'kind': 'sphere', 'radius': 0.28, 'color': col if on else _sh(col, 0.3), 'emit': 1.0 if on else 0,
                    'unlit': on, 'cast': False, 'm': trans(x, y, z)})
        if on:
            out.append(P.glow((x, y, z), 1.4, col, 0.7))
    return out


SUB = {
    'tap': TAP,                                   # copper lug tip (the pinky touches here)
    'cart_stop': CART_STOP,                       # glass-box cart origin (bottom centre) when stopped
    'cart_start': (CART_STOP[0] - 22.0, PAD_Y, 220.0),
    'gate': (SX0, PAD_Y, 220.0),
    'workers': [(CART_STOP[0] - 2.6, PAD_Y, 222.4), (CART_STOP[0] - 2.4, PAD_Y, 217.4)],
    'transformer': (220.0, 3.0, 205.0),
    'yard': {'x': (SX0, SX1), 'z': (SZ0, SZ1)},
    'work_lights': [(x, 8.9, z) for (x, z) in WORK_LIGHTS],
}
SUB['yaw'] = {'tap': -90.0, 'cart_stop': CART_YAW, 'cart_start': CART_YAW, 'gate': 90.0,
              'workers': [55.0, 115.0]}

SUB_CAMS = {
    'wide': {'pos': (224.0, 12.0, 245.0), 'target': (219.0, 3.6, 213.0), 'fov': 60},
    'medium': {'pos': (219.6, 5.4, 233.0), 'target': (218.9, 4.4, 220.0), 'fov': 48},
    'tap': {'pos': (220.2, 5.2, 229.0), 'target': (219.0, 4.1, 220.0), 'fov': 34},
    'low': {'pos': (221.0, 1.2, 230.0), 'target': (219.0, 5.4, 218.0), 'fov': 60},
}

SUB_SKY = {'top': (10, 16, 46), 'horizon': (34, 50, 104), 'bottom': (20, 28, 56), 'stars': 0.85,
           'glow': {'dir': MOON_DIR, 'color': (200, 220, 255), 'size': 3.0, 'strength': 0.7}}
SUB_LIGHT = {'dir': (0.35, -0.8, -0.5), 'ambient': 0.62, 'key': 0.5,
             'color': (184, 204, 255), 'ambient_color': (172, 178, 232)}
SUB_POST = {'bloom': 0.55, 'vignette': 0.28, 'grade': (226, 236, 255), 'saturation': 1.12}
SUB_FOG = {'color': (30, 44, 92), 'start': 50.0, 'end': 260.0, 'max': 0.6}
SUB_LOOK = {'sky': SUB_SKY, 'light': SUB_LIGHT, 'post': SUB_POST, 'fog': SUB_FOG,
            'shadows': {'strength': 0.4, 'radius': 30, 'soft': 1.2, 'center': CART_STOP}}


def sub_look(center=None, radius=30, strength=None):
    d = {'sky': dict(SUB_SKY), 'light': dict(SUB_LIGHT), 'post': dict(SUB_POST), 'fog': dict(SUB_FOG),
         'shadows': dict(SUB_LOOK['shadows'], radius=radius)}
    if center is not None:
        d['shadows']['center'] = tuple(center)
    if strength is not None:
        d['shadows']['strength'] = strength
    return d


# ================================================================ LIVING ROOM
LX0, LX1 = -11.0, 11.0
LZ0, LZ1 = -914.0, -884.0
LCEIL = 10.5
TM_C = (0.6, 0.0, -901.0)        # treadmill centre (floor)
TM_YAW = 32.0
BELT_Y = 0.72
BELT_L, BELT_W = 6.6, 3.2
CAL_C = (-5.8, 5.6, LZ0 + 0.35)  # calendar page centre
CAL_W, CAL_H = 3.8, 4.4
WIN_C = (4.8, 5.4, LZ0)          # back window centre (in the wall plane)
WIN_W, WIN_H = 5.0, 4.6


def _tm_m():
    return trans(*TM_C) @ rot_y(TM_YAW)


def _living_static():
    g = _G()
    zc = (LZ0 + LZ1) / 2
    W, L = LX1 - LX0, LZ1 - LZ0
    g.tbox((W + 1, 0.2, L + 1), (0, -0.1, zc), (222, 158, 98), {'top': _wood_floor()}, 'wood_floor', cast=False)
    g.box((W + 1, 0.4, L + 1), (0, LCEIL + 0.2, zc), (255, 246, 228), bevel=False, cast=False, emit=0.4)
    wp = _wallpaper()
    # back wall with the window opening (4 pieces around it)
    wx0, wx1 = WIN_C[0] - WIN_W / 2, WIN_C[0] + WIN_W / 2
    wy0, wy1 = WIN_C[1] - WIN_H / 2, WIN_C[1] + WIN_H / 2
    bz = LZ0 - 0.2

    def wall_piece(x0, x1, y0, y1):
        g.tbox((x1 - x0, y1 - y0, 0.4), ((x0 + x1) / 2, (y0 + y1) / 2, bz), (255, 226, 150), {'front': wp}, 'wallp',
               cast=False)
    wall_piece(LX0 - 0.5, wx0, 0, LCEIL)
    wall_piece(wx1, LX1 + 0.5, 0, LCEIL)
    wall_piece(wx0, wx1, 0, wy0)
    wall_piece(wx0, wx1, wy1, LCEIL)
    # side walls: right wall has a window opening z -904..-898, y 3..7.4
    g.tbox((0.4, LCEIL, L + 1), (LX0 - 0.2, LCEIL / 2, zc), (255, 226, 150), {'right': wp}, 'wallp', cast=False)
    rz0, rz1, ry0, ry1 = -905.0, -898.5, 3.0, 7.6
    for (z0, z1, y0, y1) in ((LZ0 - 0.5, rz0, 0, LCEIL), (rz1, LZ1 + 0.5, 0, LCEIL), (rz0, rz1, 0, ry0),
                             (rz0, rz1, ry1, LCEIL)):
        g.tbox((0.4, y1 - y0, z1 - z0), (LX1 + 0.2, (y0 + y1) / 2, (z0 + z1) / 2), (255, 226, 150), {'left': wp},
               'wallp', cast=False)
    g.box((W + 1, LCEIL, 0.4), (0, LCEIL / 2, LZ1 + 0.2), (255, 226, 150), bevel=False, cast=False)
    # skirting + crown
    g.box((W, 0.5, 0.12), (0, 0.25, LZ0 + 0.06), WHITE, bevel=False, cast=False)
    g.box((W, 0.3, 0.12), (0, LCEIL - 0.15, LZ0 + 0.06), WHITE, bevel=False, cast=False)
    for s in (-1, 1):
        g.box((0.12, 0.5, L), (s * (LX1 - 0.06), 0.25, zc), WHITE, bevel=False, cast=False)
    # outside views (yard picture planes behind the openings)
    g.quad((WIN_W + 3, WIN_H + 2.6), (WIN_C[0], WIN_C[1], LZ0 - 2.5), _yard_view(), 'yard_view', unlit=True,
           emit=0.6, cast=False)
    g.quad((rz1 - rz0 + 3, ry1 - ry0 + 2.6), (LX1 + 2.5, (ry0 + ry1) / 2, (rz0 + rz1) / 2), _yard_view(), 'yard_view',
           rot=(-90, 0, 0), unlit=True, emit=0.6, cast=False)
    # window frames (white, chunky) + muntins + sills + curtains
    fw = 0.32
    for (x0, x1, y0, y1) in ((wx0, wx1, wy0, wy1),):
        g.box((x1 - x0 + 2 * fw, fw, 0.6), ((x0 + x1) / 2, y0 - fw / 2, LZ0 + 0.1), WHITE)
        g.box((x1 - x0 + 2 * fw, fw, 0.6), ((x0 + x1) / 2, y1 + fw / 2, LZ0 + 0.1), WHITE)
        g.box((fw, y1 - y0, 0.6), (x0 - fw / 2, (y0 + y1) / 2, LZ0 + 0.1), WHITE)
        g.box((fw, y1 - y0, 0.6), (x1 + fw / 2, (y0 + y1) / 2, LZ0 + 0.1), WHITE)
        g.box((0.16, y1 - y0, 0.2), ((x0 + x1) / 2, (y0 + y1) / 2, LZ0 - 0.1), WHITE)
        g.box((x1 - x0, 0.16, 0.2), ((x0 + x1) / 2, (y0 + y1) / 2, LZ0 - 0.1), WHITE)
        g.box((x1 - x0 + 1.0, 0.25, 1.0), ((x0 + x1) / 2, y0 - fw - 0.1, LZ0 + 0.4), WHITE)
        for s in (-1, 1):
            cxx = x0 - 0.7 if s < 0 else x1 + 0.7
            g.box((1.2, y1 - y0 + 1.6, 0.3), (cxx, (y0 + y1) / 2 + 0.3, LZ0 + 0.35), (236, 90, 110))
        g.box((x1 - x0 + 3.6, 0.2, 0.2), ((x0 + x1) / 2, y1 + 1.15, LZ0 + 0.4), (170, 110, 60))
    for (z0, z1, y0, y1) in ((rz0, rz1, ry0, ry1),):
        x = LX1 - 0.1
        g.box((0.6, fw, z1 - z0 + 2 * fw), (x, y0 - fw / 2, (z0 + z1) / 2), WHITE)
        g.box((0.6, fw, z1 - z0 + 2 * fw), (x, y1 + fw / 2, (z0 + z1) / 2), WHITE)
        g.box((0.6, y1 - y0, fw), (x, (y0 + y1) / 2, z0 - fw / 2), WHITE)
        g.box((0.6, y1 - y0, fw), (x, (y0 + y1) / 2, z1 + fw / 2), WHITE)
        g.box((0.2, y1 - y0, 0.16), (x + 0.2, (y0 + y1) / 2, (z0 + z1) / 2), WHITE)
        g.box((1.0, 0.25, z1 - z0 + 1.0), (x - 0.4, y0 - fw - 0.1, (z0 + z1) / 2), WHITE)
    # calendar backing nail + picture frames
    for k, (x, y) in enumerate(((-9.0, 6.6), (-1.6, 7.6))):
        g.box((1.9, 1.6, 0.16), (x, y, LZ0 + 0.1), (170, 110, 60))
        g.quad((1.6, 1.3), (x, y, LZ0 + 0.2), _frame_pic(k), ('pic', k), cast=False)
    # round rug under the treadmill
    g.cyl(5.4, 0.06, (TM_C[0] - 0.4, 0.03, TM_C[2] + 1.2), (70, 190, 200), seg=32, cast=False)
    g.cyl(4.4, 0.07, (TM_C[0] - 0.4, 0.035, TM_C[2] + 1.2), (255, 200, 80), seg=32, cast=False)
    g.cyl(3.4, 0.08, (TM_C[0] - 0.4, 0.04, TM_C[2] + 1.2), (255, 130, 90), seg=32, cast=False)
    # sofa (left, facing +X toward the TV)
    sx, sz = -8.6, -897.0
    gs = g.sub(trans(sx, 0, sz) @ rot_y(90))
    gs.box((6.4, 1.4, 2.8), (0, 0.9, 0), (90, 120, 230))
    gs.box((6.4, 2.6, 0.9), (0, 2.1, -1.2), (76, 104, 210))
    for s in (-1, 1):
        gs.box((0.8, 2.2, 2.8), (s * 3.4, 1.3, 0), (76, 104, 210))
    for s in (-1, 1):
        gs.box((2.9, 0.6, 2.2), (s * 1.48, 1.9, 0.2), (110, 140, 245))
    gs.box((1.2, 1.1, 0.5), (-2.0, 2.6, -0.5), (255, 200, 70), rot=(0, -10, 8))
    gs.box((1.2, 1.1, 0.5), (2.1, 2.6, -0.5), (255, 110, 130), rot=(0, -10, -6))
    for s in (-1, 1):
        for q in (-1, 1):
            gs.box((0.3, 0.3, 0.3), (s * 3.4, 0.15, q * 1.1), (120, 80, 50))
    # floor lamp beside the sofa (front)
    lx, lz = -9.4, -892.0
    g.cyl(0.7, 0.2, (lx, 0.1, lz), (60, 60, 70), seg=14)
    g.cyl(0.1, 6.0, (lx, 3.1, lz), (60, 60, 70), seg=8)
    g.cone(1.1, 1.4, (lx, 6.6, lz), (255, 236, 170), seg=16, emit=0.7)
    g.items.append(P.glow((lx, 6.3, lz), 1.8, (255, 236, 170), 0.5))
    # TV on a stand at the right (facing -X / slightly toward camera)
    tvx, tvz = 8.8, -892.5
    gt = g.sub(trans(tvx, 0, tvz) @ rot_y(-70))
    gt.box((4.4, 1.6, 1.6), (0, 0.8, 0), (150, 100, 70))
    gt.box((4.0, 0.12, 1.3), (0, 0.5, 0.2), (120, 80, 56))
    gt.box((0.5, 0.6, 0.4), (0, 1.9, 0), INK)
    gt.box((4.6, 2.8, 0.3), (0, 3.6, 0), INK)
    gt.quad((4.2, 2.4), (0, 3.6, 0.17), _tv_screen(), 'tv', emit=0.7, unlit=True, cast=False)
    gt.box((1.0, 0.9, 1.0), (-1.4, 2.05, 0), (90, 200, 120))           # plant pot
    gt.sph(0.8, (-1.4, 3.0, 0), (80, 186, 84), sc=(1, 1.1, 1))
    # coffee table
    g.box((3.2, 0.3, 1.8), (-4.4, 1.3, -892.6), (200, 140, 90))
    for s in (-1, 1):
        for q in (-1, 1):
            g.box((0.25, 1.15, 0.25), (-4.4 + s * 1.3, 0.6, -892.6 + q * 0.7), (170, 110, 70))
    g.rcyl(0.3, 0.5, (-4.0, 1.7, -892.6), (255, 255, 255), seg=12)
    # ceiling light
    g.rcyl(1.4, 0.3, (0, LCEIL - 0.15, -897.0), (255, 252, 230), seg=24, emit=1.0, unlit=True, cast=False)

    # ---- treadmill (local: user faces +Z, console at +Z end)
    gm = g.sub(_tm_m())
    hl = BELT_L / 2
    gm.box((BELT_W + 0.9, 0.42, BELT_L + 0.5), (0, 0.33, 0), (60, 64, 80))                 # deck frame
    for s in (-1, 1):
        gm.box((0.45, 0.2, BELT_L + 0.3), (s * (BELT_W / 2 + 0.22), 0.62, 0), (200, 206, 220))  # side rails
        gm.box((0.4, 0.2, 0.4), (s * (BELT_W / 2), 0.1, -hl), (40, 40, 50))
    gm.rcyl(0.36, BELT_W + 0.2, (0, 0.45, -hl - 0.05), (90, 94, 110), rot=(0, 0, 90), seg=14)  # rear roller
    gm.box((BELT_W + 0.9, 0.95, 1.1), (0, 0.55, hl + 0.55), (255, 96, 70))                   # motor hood
    gm.box((BELT_W + 0.95, 0.15, 1.15), (0, 1.05, hl + 0.55), (255, 150, 110))
    # carpet belt surface (static texture under the moving tufts)
    gm.tbox((BELT_W, 0.08, BELT_L), (0, BELT_Y - 0.06, 0), (120, 70, 200), {'top': _carpet_tex()}, 'carpet',
            bevel=False, cast=False)
    # uprights + handrails + console
    for s in (-1, 1):
        _seg(gm.items, gm.M @ np.array([s * (BELT_W / 2 + 0.1), 0.9, hl + 0.7, 1.0]),
             gm.M @ np.array([s * (BELT_W / 2 + 0.1), 3.3, hl + 0.25, 1.0]), 0.16, (200, 206, 220))
        _seg(gm.items, gm.M @ np.array([s * (BELT_W / 2 + 0.1), 3.1, hl + 0.3, 1.0]),
             gm.M @ np.array([s * (BELT_W / 2 + 0.1), 3.1, hl - 2.0, 1.0]), 0.12, (255, 96, 70))
    gm.box((BELT_W + 0.4, 0.22, 0.5), (0, 3.25, hl + 0.25), (200, 206, 220))
    gm.box((2.2, 0.75, 0.45), (0, 3.6, hl + 0.3), (255, 96, 70), rot=(0, -30, 0))
    gm.box((1.4, 0.42, 0.06), (0, 3.62, hl + 0.06), (30, 70, 60), rot=(0, -30, 0), emit=0.6, unlit=True)
    for k, col in enumerate((RED, GREEN, YEL, BLUE)):
        gm.box((0.2, 0.16, 0.1), (-0.95 + k * 0.63, 3.3, hl + 0.06), col, rot=(0, -30, 0))
    return g.items


def _seg_fix(items):
    return items


def _belt(t):
    """Shaggy tufts riding the belt, scrolling toward the back (-Z local) at 2.4 u/s."""
    M = _tm_m()
    out = []
    pitch = 0.42
    n = int(BELT_L / pitch)
    off = (t * 2.4) % pitch
    cols = [(150, 100, 230), (176, 130, 246), (120, 70, 200), (196, 150, 255)]
    for j in range(n):
        z = BELT_L / 2 - 0.2 - ((j * pitch + off) % (n * pitch))
        row = (j - int(math.floor(t * 2.4 / pitch))) % 64          # identity of the row (moves with it)
        for i in range(7):
            r = _rng(931, row * 7 + i)
            jx, h, yw, pt, rl, ci = (r.uniform(-0.08, 0.08), r.uniform(0.16, 0.3), r.uniform(0, 90),
                                     r.uniform(-25, 25), r.uniform(-25, 25), int(r.integers(0, 4)))
            x = -BELT_W / 2 + 0.25 + i * (BELT_W - 0.5) / 6 + jx
            out.append(_tuft(M @ mat_trs((x, BELT_Y - 0.04, z), (yw * 4, pt, rl)) @ scale_m(0.36, h * 1.2, 0.36),
                             cols[ci], cast=False))
    return out


def calendar_items(t, rate=12.0, month0=0):
    """Wall calendar on the living-room back wall + its flying torn pages (see module doc)."""
    out = []
    cx, cy, cz = CAL_C
    # backing board, binding strip, rings, nail
    out.append({'kind': 'box', 'size': (CAL_W + 0.5, CAL_H + 0.9, 0.16), 'color': (200, 60, 70), 'bevel': True,
                'm': trans(cx, cy + 0.25, cz - 0.18), 'cast': False})
    out.append({'kind': 'box', 'size': (CAL_W + 0.3, 0.5, 0.2), 'color': (40, 40, 56), 'bevel': True,
                'm': trans(cx, cy + CAL_H / 2 + 0.25, cz - 0.02), 'cast': False})
    for k in range(5):
        out.append({'kind': 'cyl', 'radius': 0.1, 'height': 0.5, 'segments': 8, 'color': (220, 224, 230),
                    'm': trans(cx - 1.2 + k * 0.6, cy + CAL_H / 2 + 0.1, cz + 0.06) @ rot_z(90) @ rot_x(90),
                    'cast': False})
    if rate <= 0:
        cur = 0
        gone = []
    else:
        nleft = int(math.floor(t * rate)) + 1 if t >= 0 else 0      # pages 0..nleft-1 have left
        cur = nleft
        life = 2.4
        first = max(0, int(math.floor((t - life) * rate)))
        gone = list(range(first, nleft))
    # current page + a thin stack under it
    out.append({'kind': 'box', 'size': (CAL_W, CAL_H, 0.12), 'color': (240, 240, 236), 'bevel': False,
                'm': trans(cx, cy, cz - 0.05), 'cast': False})
    m = (month0 + cur) % 12
    out.append({'kind': 'quad', 'size': (CAL_W, CAL_H), 'img': _cal_page(m), 'tex_key': ('calpage', m),
                'm': trans(cx, cy, cz + 0.02), 'cast': False})
    for n in gone:
        tau = t - n / rate
        if tau < 0:
            continue
        r = _rng(4242, n)
        vx, vy, vz, spin, flip, wob, wph, roll0 = (r.uniform(2.6, 5.2), r.uniform(0.2, 1.4), r.uniform(1.0, 2.6),
                                                     r.uniform(-260, 260), r.uniform(200, 520), r.uniform(0.3, 0.9),
                                                     r.uniform(0, 6.28), r.uniform(-20, 20))
        mm = (month0 + n) % 12
        if tau < 0.12:     # peel: hinge about the top edge, flipping up and out
            a = tau / 0.12 * 70
            M = trans(cx, cy + CAL_H / 2, cz + 0.04) @ rot_x(-a) @ trans(0, -CAL_H / 2, 0)
        else:
            u = tau - 0.12
            px = cx + vx * u + wob * math.sin(5.0 * u + wph)
            py = cy + vy * u - 1.1 * u * u + 0.4 * math.sin(7.0 * u + wph)
            pz = cz + 0.3 + vz * u
            M = (trans(px, py, pz) @ rot_y(spin * u) @ rot_x(-70 - flip * u) @ rot_z(roll0 + 40 * math.sin(6 * u + wph))
                 @ scale_m(0.85))
        out.append({'kind': 'quad', 'size': (CAL_W, CAL_H), 'img': _cal_page(mm), 'tex_key': ('calpage', mm), 'm': M,
                    'cast': False})
    return out


def _fire_items(t, fire):
    if fire <= 0:
        return []
    out = []
    fl = 0.75 + 0.15 * math.sin(t * 17.0) + 0.1 * math.sin(t * 31.0 + 1.3)
    # orange flicker filling the windows (just outside the glass)
    out.append({'kind': 'quad', 'size': (WIN_W + 0.2, WIN_H + 0.2), 'img': P._radial('glow', (255, 130, 30)),
                'tex_key': ('fx_glow', (255, 130, 30)), 'm': trans(WIN_C[0], WIN_C[1], LZ0 - 0.5) @ scale_m(1.8, 1.8, 1),
                'alpha': min(1.0, fire * fl * 1.2), 'blend': 'add', 'unlit': True, 'cast': False})
    out.append({'kind': 'box', 'size': (WIN_W, WIN_H, 0.05), 'color': (255, 120, 30), 'bevel': False,
                'm': trans(WIN_C[0], WIN_C[1], LZ0 - 1.0), 'alpha': min(0.85, fire * 0.85), 'emit': 1.0,
                'unlit': True, 'cast': False})
    out.append({'kind': 'box', 'size': (0.05, 4.6, 6.5), 'color': (255, 120, 30), 'bevel': False,
                'm': trans(LX1 + 1.0, 5.3, -901.75), 'alpha': min(0.85, fire * 0.85), 'emit': 1.0, 'unlit': True,
                'cast': False})
    out.append(P.glow((WIN_C[0], WIN_C[1], LZ0 + 1.0), 6.0 * fire, (255, 150, 60), 0.5 * fire * fl))
    out.append(P.glow((LX1 - 1.0, 5.3, -901.75), 5.0 * fire, (255, 150, 60), 0.45 * fire * fl))
    # flames licking at the window frames (bottom sill + sides + top)
    spots = []
    wx0, wx1 = WIN_C[0] - WIN_W / 2, WIN_C[0] + WIN_W / 2
    wy0, wy1 = WIN_C[1] - WIN_H / 2, WIN_C[1] + WIN_H / 2
    for k in range(7):
        spots.append((wx0 + (k + 0.5) * WIN_W / 7, wy0 - 0.1, LZ0 + 0.25, 1.0))
    for k in range(4):
        spots.append((wx0 - 0.3, wy0 + 0.4 + k * 1.1, LZ0 + 0.3, 0.8))
        spots.append((wx1 + 0.3, wy0 + 0.4 + k * 1.1, LZ0 + 0.3, 0.8))
    for k in range(5):
        spots.append((wx0 + (k + 0.5) * WIN_W / 5, wy1 + 0.2, LZ0 + 0.25, 0.9))
    for k in range(5):
        spots.append((LX1 - 0.2, 2.9, -904.6 + k * 1.5, 0.9))
    for i, (x, y, z, s) in enumerate(spots):
        r = _rng(515, i)
        ph, fr, hs = r.uniform(0, 6.28), r.uniform(9, 15), r.uniform(0.8, 1.3)
        k = fire * s * hs * (0.75 + 0.25 * math.sin(t * fr + ph))
        if k < 0.05:
            continue
        sway = 8 * math.sin(t * fr * 0.6 + ph)
        k *= 1.5
        out.append({'kind': 'cone', 'radius': 0.42 * k, 'height': 1.6 * k, 'segments': 6, 'color': (255, 110, 20),
                    'emit': 1.0, 'unlit': True, 'cast': False,
                    'm': trans(x, y + 0.8 * k, z) @ rot_z(sway)})
        out.append({'kind': 'cone', 'radius': 0.24 * k, 'height': 1.0 * k, 'segments': 6, 'color': (255, 226, 80),
                    'emit': 1.0, 'unlit': True, 'cast': False,
                    'm': trans(x, y + 0.5 * k, z + 0.12) @ rot_z(sway * 1.3)})
    # smoke layer under the ceiling
    out.append({'kind': 'box', 'size': (LX1 - LX0, 1.6 * fire, LZ1 - LZ0), 'color': (70, 62, 64), 'bevel': False,
                'm': trans(0, LCEIL - 0.8 * fire, (LZ0 + LZ1) / 2), 'alpha': 0.55 * fire, 'cast': False})
    for i in range(16):
        r = _rng(616, i)
        x0, z0, rad, sp = r.uniform(LX0, LX1), r.uniform(LZ0, LZ1 - 4), r.uniform(1.2, 2.4), r.uniform(0.3, 0.8)
        x = LX0 + ((x0 - LX0 + t * sp) % (LX1 - LX0))
        out.append({'kind': 'sphere', 'radius': rad, 'color': (90, 82, 84), 'alpha': 0.6 * fire, 'cast': False,
                    'm': trans(x, LCEIL - 0.6 - 0.9 * fire * r.uniform(0.6, 1.0), z0) @ scale_m(1.6, 0.5, 1.2)})
    return out


_L_STATIC = None


def living_items(t=0.0, fire=0.0, rate=0.0, month0=0):
    global _L_STATIC
    if _L_STATIC is None:
        _L_STATIC = _living_static()
    fire = max(0.0, min(1.0, float(fire)))
    return list(_L_STATIC) + _belt(t) + calendar_items(t, rate, month0) + _fire_items(t, fire)


_TREAD = _tm_m() @ np.array([0.0, BELT_Y, -0.6, 1.0])
LIVING = {
    'tread': (float(_TREAD[0]), BELT_Y, float(_TREAD[2])),   # stand point on the belt (cocoon / Milo feet)
    'calendar': CAL_C,
    'window': (WIN_C[0], WIN_C[1], LZ0 + 0.3),
    'window_side': (LX1, 5.3, -901.75),
    'sofa': (-8.0, 1.9, -897.0),
    'tv': (8.8, 3.6, -892.5),
    'room': {'x': (LX0, LX1), 'z': (LZ0, LZ1), 'ceiling': LCEIL},
}
LIVING['yaw'] = {'tread': TM_YAW, 'calendar': 0.0, 'window': 0.0, 'sofa': 90.0, 'tv': -70.0}

LIVING_CAMS = {
    'wide': {'pos': (1.4, 6.6, -886.0), 'target': (0.0, 3.6, -906.0), 'fov': 64},
    'medium': {'pos': (2.2, 5.6, -889.0), 'target': (1.0, 3.4, -901.6), 'fov': 52},
    'calendar': {'pos': (-4.0, 5.2, -901.0), 'target': (-5.4, 4.7, -913.6), 'fov': 42},
}

LIVING_SKY = (255, 240, 214)
LIVING_LIGHT = {'dir': (0.3, -1.0, -0.55), 'ambient': 0.7, 'key': 0.42,
                'color': (255, 246, 226), 'ambient_color': (250, 244, 255)}
LIVING_POST = {'bloom': 0.25, 'vignette': 0.1, 'grade': (255, 252, 246), 'saturation': 1.1}
LIVING_LOOK = {'sky': LIVING_SKY, 'light': LIVING_LIGHT, 'post': LIVING_POST,
               'shadows': {'strength': 0.36, 'radius': 18, 'soft': 1.3, 'center': TM_C}}
_FIRE_LIGHT = {'dir': (0.3, -1.0, -0.55), 'ambient': 0.62, 'key': 0.5,
               'color': (255, 170, 100), 'ambient_color': (255, 200, 170)}
_FIRE_POST = {'bloom': 0.5, 'vignette': 0.3, 'grade': (255, 222, 190), 'saturation': 1.15}


def living_look(fire=0.0, center=None, radius=18, strength=None):
    import set_sky as S
    k = max(0.0, min(1.0, float(fire)))
    d = {'sky': LIVING_SKY, 'light': S.mix(LIVING_LIGHT, _FIRE_LIGHT, k), 'post': S.mix(LIVING_POST, _FIRE_POST, k),
         'shadows': dict(LIVING_LOOK['shadows'], radius=radius)}
    if center is not None:
        d['shadows']['center'] = tuple(center)
    if strength is not None:
        d['shadows']['strength'] = strength
    return d


# ================================================================ cameras (flat dict too)
CAMS = {}
for _n, _d in (('power', POWER_CAMS), ('sub', SUB_CAMS), ('living', LIVING_CAMS)):
    for _k, _v in _d.items():
        CAMS[_n + '_' + _k] = _v


if __name__ == '__main__':
    import time
    for name, fn in (('power', lambda: power_items(0.3)), ('sub', lambda: substation_items(0.3)),
                     ('living', lambda: living_items(0.3, 1.0, 12.0))):
        t0 = time.time()
        a = fn()
        t1 = time.time()
        b = fn()
        print(name, len(a), 'items', f'first {t1 - t0:.2f}s, warm {time.time() - t1:.3f}s')
