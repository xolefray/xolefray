"""set_launch.py - SNEEZE film: the NASA LAUNCHPAD (S05/S06) and the STADIUM-SIZED launchpad (S08), plus the hero
props that live there.  Low-poly, FLAT-SHADED, faceted (chamfered boxes, tapered n-gon struts, convex-hull rocks)
like set_ss / set_city / toon.  Every faceted piece is an engine 'mesh' (cached by mesh_key, instanced).

CONTRACT
    launchpad_items(t=0.0, lights=0.0) -> [items]   fresh list: cached pad + cradle bed + gantry tower + cables +
                                    flood lights + hills + ground, and the animated bits (beacons).  ~290 items.
                                    lights 0..1 turns the flood-light banks on (glow).  Milo / satellite / tech /
                                    feather are NOT included (add them, see recipes).
    stadium_items(t=0.0, lights=1.0) -> [items]     the stadium bowl, crowd, giant floodlight masts, launch platform,
                                    big bed, probe launch arm.  ~490 items.  Milo / clamp / probe / workers NOT included.
    satellite_items(pos=(0,0,0), rot=(0,0,0), t=0.0, scale=1.0, m=None) -> items
                                    boxy gold-foil satellite, solar wings (span 4.6), dish + antenna.  Local frame:
                                    origin = centre of the bottom mount plate, +Y = dish / flight direction, wings
                                    along X.  m (4x4, overrides pos/rot) is used for the forehead placement.
    sat_on_face(style, pose, scale=0.62) -> 4x4      satellite placement on the forehead (base on the hairline,
                                    +Y = out of the face).  satellite_items(m=sat_on_face(st, pose), t=t)
    head_strap(style, pose, color=YEL) -> items      the strap band around the head that holds the satellite.
    sat_launch(tt, style='milo', pose=None) -> 4x4   satellite matrix tt seconds after the sneeze: shoots up from
                                    the forehead (accelerating, slight spin; ~60 units up after 1.2 s).
    feather_items(pos, rot=(0,0,0), wiggle_t=0.0, length=3.2) -> items   giant white feather, faceted vane.
                                    Origin = quill grip, local +Y = toward the tip; vane flat in local XY (faces +Z).
                                    wiggle_t animates a tickling bend (quantised to 17 cached shapes).
    feather_to(grip, tip, wiggle_t=0.0, roll=0.0) -> items   feather from the hand point to a target (length = dist).
    blueprint_items(pos, rot=(0,0,0), size=(2.6, 1.8)) -> items  blue blueprint sheet facing local +Z: grid, tiny
                                    solar system (sun + orbits + planets, "YOU ARE HERE" Earth) and a BIG arrow
                                    pointing off past the outer orbit.  Origin = sheet centre.
    blueprint_hold(style, pose) -> (pos, rot)        sheet placement held up by both hands (use BLUEPRINT_POSE).
    probe_items(pos=(0,0,0), rot=(0,0,0), t=0.0, scale=1.0, m=None) -> items   sleek faceted deep-space probe:
                                    white faceted body + nose, gold band, dish, long antenna boom, fins.
                                    Origin = base (engine bell), +Y = nose.  Length ~3.4 * scale.
    clamp_items(pos=(0,0,0), rot=(0,0,0), open=0.0, valve_angle=0.0, scale=1.0, m=None, nose=True) -> items
                                    giant red nose VISE CLAMP.  Origin = nose centre, +Z out of the face, +Y toward
                                    the top of the head, +X across the nose -> the screw + big VALVE WHEEL sit on +X
                                    (wheel radius 0.62*scale, its axis = X).  open 0..1 swings the jaws apart;
                                    valve_angle (deg) spins the wheel.  nose=True adds a small skin-coloured nose.
    clamp_on_nose(style, pose, scale=None, side=+1) -> 4x4   clamp placement on a toon head (scale defaults to the
                                    head size; side -1 puts the wheel on the head's other side).
    head_point(style, pose, x, y, dz=0.0) -> (x,y,z)  world point on the face surface (head-local x/y, toon units).
    LAUNCH, STADIUM   landmarks (see below);  MILO_BED_POSE, TECH_POSE, BLUEPRINT_POSE, MILO_STADIUM_POSE,
                      WORKER_POSE, MILO_BIG (style dict: milo with the big head), WORKER_STYLES, TECH_STYLE
    CAMS   'pad_wide', 'pad_face', 'pad_launch' (top-down: the satellite blasts off toward the lens),
           'pad_sky' (low, looking up: satellite shrinking into the sky by the tower), 'stadium_wide',
           'stadium_valve' (top-down, rolled so his face is upright: wheel + workers + face), 'stadium_low'
    launch_look(center=None, radius=24)   bright day;  stadium_look(center=None, radius=40)  floodlit dusk.

LAUNCHPAD  (around the origin; grass y 0, concrete pad top y 0.6, radius 18)
    Cradle bed along X (x -3.6..3.6), mattress top y 2.5.  Milo lies face-up, head toward -X:
        toon.avatar_items('milo', MILO_BED_POSE)          (= lie_back at LAUNCH['milo_bed'], yaw 90)
        satellite_items(m=LAUNCH['sat_m'], t=t) + head_strap('milo', MILO_BED_POSE)
    Technician on the far side of the bed (-Z) beside Milo's chest, right hand over his chest:
        toon.avatar_items(TECH_STYLE, TECH_POSE) + feather_to(LAUNCH['feather_grip'], LAUNCH['tickle'], wiggle_t=t,
                                                              roll=-50)   (roll -50 = vane faces the pad_face cam)
    The gantry tower is behind-left (x -10, z -11), its swing arm + umbilicals drop to a junction box.
    Launch: replace the satellite matrix with sat_launch(tt) (tt = s since ACHOO); cams 'pad_launch' (tt 0..0.5)
        and 'pad_sky' (tt 0.6..1.1).  fx_ss.puff(LAUNCH['nose'], tt, size=1.6) for the sneeze smoke.
    S06 blueprint: technician at LAUNCH['tech_bp'] (yaw LAUNCH['yaw']['tech_bp']) with BLUEPRINT_POSE;
        pos, rot = blueprint_hold(TECH_STYLE, pose); blueprint_items(pos, rot)  (cam: your own close-up).
STADIUM  (around STADIUM['center'] = (1000, 0, 0))
    Round launch platform r 14 (top y 1.2), bowl of stands r 46..112 rising to y 40, crowd, 6 floodlight masts
    (y 64).  Milo lies on the big bed, head toward -X, HEAD SCALE 2.6 (MILO_BIG):
        toon.avatar_items(MILO_BIG, MILO_STADIUM_POSE)
        clamp_items(m=STADIUM['clamp_m'], open=k, valve_angle=a)     (wheel toward +Z = the camera side)
        probe_items(m=STADIUM['probe_m'], t=t)                         (in the cradle ring of the launch arm)
        for (p, yaw), st in zip(STADIUM['workers'], WORKER_STYLES):
            toon.avatar_items(st, dict(WORKER_POSE, pos=p, yaw=yaw))   (two at the wheel, one waiting behind)
    Sprint away: run them toward STADIUM['run_to'][i] with toon.run / toon.flail.
    STADIUM['nose'] = blast origin; STADIUM['blast_dir'] = (0,1,0).
CAVEATS
    The toon head has no nose: clamp_items(nose=True) adds one; the pad feather tip targets LAUNCH['nose'].
    WORKER_STYLES / TECH_STYLE fall back to hazmat styles if toon lacks 'worker1..3' / 'tech'.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import ConvexHull

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m
import props as P
import toon
import world

I4 = np.eye(4)

# ---------------------------------------------------------------- palette
WHITE = (246, 246, 242)
OFFWHITE = (228, 226, 218)
INK = (30, 30, 44)
CONCRETE = (206, 202, 192)
CONCRETE_D = (168, 164, 156)
ASPHALT = (92, 96, 108)
GRASS = (122, 190, 84)
GRASS_D = (96, 168, 74)
NASA_RED = (220, 74, 46)
NASA_RED_D = (178, 56, 38)
STEEL = (178, 186, 198)
STEEL_D = (110, 118, 134)
YEL = (255, 204, 32)
GOLD = (236, 176, 48)
GOLD_L = (255, 214, 96)
GOLD_D = (196, 134, 30)
PANEL = (40, 70, 160)
PANEL_L = (90, 130, 220)
RED = (226, 40, 40)
RED_D = (168, 26, 30)
BLUE = (60, 120, 230)
MATTRESS = (240, 132, 52)
MATTRESS_D = (214, 104, 40)
SKIN = toon.SKIN


def _rng(*keys):
    return np.random.default_rng([int(k) & 0xffffffff for k in keys])


def _sh(c, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in c)


def _mix(a, b, k):
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def _unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def _align_y(d):
    """Rotation (4x4) taking local +Y onto direction d."""
    d = _unit(d)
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


def _frame(x, y, z, o):
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, o
    return M


def _pt(M, p):
    return tuple(float(v) for v in (M @ np.array([p[0], p[1], p[2], 1.0]))[:3])


def _r(x, n=3):
    return round(float(x), n)


# ================================================================ faceted mesh kit
_GEO = {}


def _hull(key, pts):
    """Convex hull of pts -> (key, V, F) with outward-wound triangles (coplanar facets shade as one)."""
    g = _GEO.get(key)
    if g is not None:
        return g
    Pp = np.asarray(pts, float)
    h = ConvexHull(Pp)
    F = []
    for simp, eq in zip(h.simplices, h.equations):
        a, b, c = Pp[simp]
        n = np.cross(b - a, c - a)
        F.append([int(simp[0]), int(simp[1]), int(simp[2])] if np.dot(n, eq[:3]) > 0
                 else [int(simp[0]), int(simp[2]), int(simp[1])])
    g = (key, Pp, F)
    _GEO[key] = g
    return g


def _merge(key, parts):
    """Merge [(V, F, M4)] into one geometry (one colour)."""
    g = _GEO.get(key)
    if g is not None:
        return g
    V, F = [], []
    for v, f, M in parts:
        v = np.asarray(v, float)
        if M is not None:
            v = (np.c_[v, np.ones(len(v))] @ np.asarray(M).T)[:, :3]
        o = len(V)
        V.extend(v.tolist())
        F.extend([[o + i for i in face] for face in f])
    g = (key, np.asarray(V, float), F)
    _GEO[key] = g
    return g


def cbox_geo(sx, sy, sz, ch=None):
    sx, sy, sz = _r(sx), _r(sy), _r(sz)
    if ch is None:
        ch = min(sx, sy, sz) * 0.16
    ch = _r(min(ch, min(sx, sy, sz) * 0.45))
    a, b, c = sx / 2, sy / 2, sz / 2
    pts = []
    for X in (-1, 1):
        for Y in (-1, 1):
            for Z in (-1, 1):
                pts += [(X * (a - ch), Y * b, Z * c), (X * a, Y * (b - ch), Z * c), (X * a, Y * b, Z * (c - ch))]
    return _hull(('cbox', sx, sy, sz, ch), pts)


def frus_geo(n, r0, r1, h, sq=1.0, off=True):
    """n-gon prism/frustum along Y (centred), bottom radius r0, top r1; sq squashes Z; flat face toward +Z."""
    r0, r1, h, sq = _r(r0), _r(r1), _r(h), _r(sq)
    key = ('frus', n, r0, r1, h, sq, off)
    if key in _GEO:
        return _GEO[key]
    o = math.pi / n if off else 0.0
    pts = []
    for y, r in ((-h / 2, r0), (h / 2, r1)):
        for i in range(n):
            a = o + 2 * math.pi * i / n
            if r < 1e-4:
                pts.append((0.0, y, 0.0))
                break
            pts.append((r * math.sin(a), y, r * sq * math.cos(a)))
    return _hull(key, pts)


def ico_points(n_sub=1):
    t_ = (1 + 5 ** 0.5) / 2
    V = [(-1, t_, 0), (1, t_, 0), (-1, -t_, 0), (1, -t_, 0), (0, -1, t_), (0, 1, t_), (0, -1, -t_), (0, 1, -t_),
         (t_, 0, -1), (t_, 0, 1), (-t_, 0, -1), (-t_, 0, 1)]
    V = [_unit(v) for v in V]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
         (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
         (8, 6, 7), (9, 8, 1)]
    for _ in range(n_sub):
        cache = {}
        NF = []

        def mid(i, j):
            k = (min(i, j), max(i, j))
            if k not in cache:
                V.append(_unit(V[i] + V[j]))
                cache[k] = len(V) - 1
            return cache[k]
        for (a, b, c) in F:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            NF += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        F = NF
    return np.array(V), [list(f) for f in F]


def rock_geo(seed, n_sub=1, jit=0.12, sq=(1, 1, 1)):
    key = ('rock', seed, n_sub, _r(jit), tuple(_r(s) for s in sq))
    if key in _GEO:
        return _GEO[key]
    V, _F = ico_points(n_sub)
    r = _rng(seed, 5)
    pts = [tuple(v * (1 + r.uniform(-jit, jit)) * np.array(sq)) for v in V]
    return _hull(key, pts)


def _mi(g, m, color, **kw):
    key, V, F = g
    it = {'kind': 'mesh', 'verts': V, 'faces': F, 'mesh_key': ('sl',) + tuple(key), 'm': np.asarray(m, float),
          'color': tuple(int(c) for c in color[:3])}
    it.update(kw)
    return it


class G:
    """Item collector in a local frame M (M may carry a uniform scale)."""

    def __init__(self, M=None, items=None, **extra):
        self.M = I4 if M is None else np.asarray(M, float)
        self.items = [] if items is None else items
        self.extra = extra

    def sub(self, Ml, **extra):
        e = dict(self.extra)
        e.update(extra)
        return G(self.M @ Ml, self.items, **e)

    def _add(self, it, kw):
        e = dict(self.extra)
        e.update(kw)
        it.update(e)
        self.items.append(it)
        return it

    def mesh(self, g, pos=(0, 0, 0), color=WHITE, rot=(0, 0, 0), M=None, **kw):
        m = self.M @ (M if M is not None else mat_trs(pos, rot))
        return self._add(_mi(g, m, color), kw)

    def cbox(self, size, pos, color, rot=(0, 0, 0), ch=None, **kw):
        return self.mesh(cbox_geo(*size, ch=ch), pos, color, rot, **kw)

    def box(self, size, pos, color, rot=(0, 0, 0), **kw):
        return self._add({'kind': 'box', 'size': tuple(float(s) for s in size), 'color': tuple(color),
                          'bevel': False, 'm': self.M @ mat_trs(pos, rot)}, kw)

    def frus(self, n, r0, r1, h, pos, color, rot=(0, 0, 0), sq=1.0, **kw):
        return self.mesh(frus_geo(n, r0, r1, h, sq), pos, color, rot, **kw)

    def strut(self, a, b, r, color, n=6, r1=None, **kw):
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = float(np.linalg.norm(b - a))
        M = trans(*((a + b) / 2)) @ _align_y(b - a)
        return self.mesh(frus_geo(n, r, r if r1 is None else r1, L), color=color, M=M, **kw)

    def beam(self, a, b, w, color, **kw):
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = float(np.linalg.norm(b - a))
        return self._add({'kind': 'box', 'size': (float(w), L, float(w)), 'bevel': False, 'color': tuple(color),
                          'm': self.M @ trans(*((a + b) / 2)) @ _align_y(b - a)}, kw)

    def quad(self, size, pos, img, key, rot=(0, 0, 0), **kw):
        return self._add({'kind': 'quad', 'size': tuple(float(s) for s in size), 'img': img, 'tex_key': key,
                          'm': self.M @ mat_trs(pos, rot)}, kw)

    def pt(self, p):
        return _pt(self.M, p)


def sprite(pos, size, color, alpha=1.0, kind='glow'):
    col = tuple(int(c) for c in color)
    return {'kind': 'quad', 'billboard': True, 'pos': tuple(float(x) for x in pos), 'size': (float(size), float(size)),
            'img': P._radial(kind, col), 'tex_key': ('sl_' + kind, col), 'unlit': True, 'cast': False,
            'emit': 1.0, 'alpha': float(max(0.0, min(1.0, alpha))), 'blend': 'add'}


def _cable(g, a, b, sag, r, color, n=10):
    a, b = np.asarray(a, float), np.asarray(b, float)
    pts = []
    for i in range(n + 1):
        u = i / n
        p = a + (b - a) * u
        p[1] -= sag * 4 * u * (1 - u)
        pts.append(p)
    for i in range(n):
        g.strut(pts[i], pts[i + 1] + (pts[i + 1] - pts[i]) * 0.04, r, color, n=5)


# ================================================================ textures
_TEX = {}
_FONT_PATHS = ['/usr/share/fonts/opentype/inter/InterDisplay-Black.otf',
               '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']


def _font(n):
    for p in _FONT_PATHS:
        try:
            return ImageFont.truetype(p, n)
        except OSError:
            pass
    return ImageFont.load_default()


def _tex(key, fn):
    if key not in _TEX:
        _TEX[key] = fn()
    return _TEX[key]


def _c4(c, a=255):
    return (int(c[0]), int(c[1]), int(c[2]), a)


def _cells_img():
    def f():
        W, H = 512, 256
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for i in range(1, 8):
            d.line([(i * W / 8, 0), (i * W / 8, H)], fill=(170, 200, 255, 200), width=5)
        for j in range(1, 4):
            d.line([(0, j * H / 4), (W, j * H / 4)], fill=(170, 200, 255, 200), width=5)
        d.rectangle((0, 0, W - 1, H - 1), outline=(210, 214, 226, 255), width=10)
        return im
    return _tex('cells', f)


def _hazard_img(n=10):
    def f():
        W, H = 512, 64
        im = Image.new('RGBA', (W, H), _c4(YEL))
        d = ImageDraw.Draw(im)
        st = W / n
        for i in range(-2, n + 3):
            x = i * st
            d.polygon([(x, H), (x + st / 2, H), (x + st / 2 + H, 0), (x + H, 0)], fill=_c4(INK))
        return im
    return _tex(('haz', n), f)


def _pad_mark_img():
    """Painted launch mark on the concrete: yellow ring + cross + big 'LC-1'."""
    def f():
        S = 1024
        im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse((40, 40, S - 40, S - 40), outline=_c4(YEL), width=34)
        d.ellipse((150, 150, S - 150, S - 150), outline=(255, 255, 255, 200), width=10)
        for k in range(16):
            a = 2 * math.pi * k / 16
            r0, r1 = 410, 470
            d.line([(S / 2 + r0 * math.cos(a), S / 2 + r0 * math.sin(a)), (S / 2 + r1 * math.cos(a), S / 2 + r1 * math.sin(a))],
                   fill=_c4(YEL), width=18)
        return im
    return _tex('padmark', f)


def _blueprint_img():
    def f():
        W, H = 1040, 720
        bg = (34, 96, 196)
        ln = (214, 234, 255)
        im = Image.new('RGBA', (W, H), _c4(bg))
        d = ImageDraw.Draw(im)
        for x in range(0, W, 40):
            d.line([(x, 0), (x, H)], fill=(70, 130, 220, 255), width=2)
        for y in range(0, H, 40):
            d.line([(0, y), (W, y)], fill=(70, 130, 220, 255), width=2)
        d.rectangle((14, 14, W - 15, H - 15), outline=_c4(ln), width=8)
        d.rectangle((30, 30, W - 31, H - 31), outline=_c4(ln), width=3)
        # tiny solar system (left)
        cx, cy = 250, 380
        d.ellipse((cx - 26, cy - 26, cx + 26, cy + 26), fill=_c4((255, 214, 60)), outline=_c4(ln), width=4)
        planets = [(56, 8, (240, 240, 255), 30), (82, 11, (120, 200, 255), 200), (110, 9, (255, 120, 90), 120),
                   (150, 18, (255, 220, 160), 300), (186, 15, (255, 236, 190), 60), (214, 11, ln, 240)]
        for i, (r, pr, col, ang) in enumerate(planets):
            d.ellipse((cx - r, cy - r * 0.72, cx + r, cy + r * 0.72), outline=_c4(ln), width=3)
            a = math.radians(ang)
            px, py = cx + r * math.cos(a), cy + r * 0.72 * math.sin(a)
            d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=_c4(col), outline=_c4(ln), width=2)
        # Earth marker + label
        a = math.radians(200)
        ex, ey = cx + 82 * math.cos(a), cy + 82 * 0.72 * math.sin(a)
        d.line([(ex, ey), (ex - 70, ey - 120)], fill=_c4(ln), width=3)
        d.text((ex - 150, ey - 168), 'YOU', font=_font(34), fill=_c4(ln))
        # BIG arrow from the system out past the edge (right)
        ax0, ay0 = cx + 40, cy - 20
        pts = []
        for i in range(25):
            u = i / 24
            pts.append((ax0 + u * 600, ay0 - 230 * math.sin(u * math.pi * 0.62) + 40 * u))
        red = (255, 70, 60)
        for i in range(len(pts) - 1):
            w = int(18 + 18 * i / 24)
            d.line([pts[i], pts[i + 1]], fill=_c4(red), width=w)
        tx, ty = pts[-1]
        px_, py_ = pts[-3]
        ang = math.atan2(ty - py_, tx - px_)
        L, Wd = 110, 78
        tip = (tx + L * 0.6 * math.cos(ang), ty + L * 0.6 * math.sin(ang))
        bl = (tx - L * 0.4 * math.cos(ang) + Wd * math.sin(ang), ty - L * 0.4 * math.sin(ang) - Wd * math.cos(ang))
        br = (tx - L * 0.4 * math.cos(ang) - Wd * math.sin(ang), ty - L * 0.4 * math.sin(ang) + Wd * math.cos(ang))
        d.polygon([tip, bl, br], fill=_c4(red))
        # dashed "edge of the solar system" line
        for y in range(70, H - 60, 36):
            d.line([(560, y), (560, y + 18)], fill=_c4(ln), width=5)
        d.text((60, 52), 'DEEP SPACE PROBE', font=_font(46), fill=_c4(ln))
        d.text((W - 300, H - 92), 'MK-1  ACHOO', font=_font(36), fill=_c4(ln))
        return im
    return _tex('blueprint', f)


# ================================================================ face helpers (toon rig)
def _head_frame(style, pose):
    M, size = toon.part_matrices(style, pose)['head']
    k = size[1] / 0.95 * toon.HEAD_K
    return M, k


def _front_z(y):
    try:
        return toon._front_z(y)
    except Exception:
        ys = [r[0] for r in toon.HEAD_RINGS]
        zs = [r[2] for r in toon.HEAD_RINGS]
        return float(np.interp(y, ys, zs))


def head_point(style, pose, x, y, dz=0.0):
    """World point on the face surface at head-local (x, y) (toon head units, eyes y 0.045, mouth -0.205)."""
    M, k = _head_frame(style, pose)
    return _pt(M, (x * k, y * k, (_front_z(y) + dz) * k))


NOSE_Y = -0.095


def sat_on_face(style, pose, scale=0.52):
    """Satellite matrix: base on the forehead / hairline, +Y out of the face, +Z toward the top of the head."""
    M, k = _head_frame(style, pose)
    y = 0.37
    o = _pt(M, (0.0, y * k, (_front_z(y) - 0.01) * k))
    X, Y, Z = M[:3, 0], M[:3, 2], M[:3, 1]
    return _frame(X, Y, Z, o) @ scale_m(scale)


def head_strap(style, pose, color=YEL):
    """A band around the head at the forehead (holds the satellite)."""
    M, k = _head_frame(style, pose)
    n = 12
    y0, y1 = 0.27, 0.37
    rx = 0.29 * 1.04
    rz = 0.31 * 1.04
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((rx * math.sin(a), rz * math.cos(a)))
    out = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        L = math.hypot(b[0] - a[0], b[1] - a[1]) * 1.06
        ang = math.degrees(math.atan2(b[0] - a[0], b[1] - a[1]))
        Ml = trans(mid[0] * k, (y0 + y1) / 2 * k, mid[1] * k) @ rot_y(ang)
        out.append(_mi(cbox_geo(0.04 * k, (y1 - y0) * k, L * k, ch=0.01 * k), M @ Ml, color))
    return out


# ================================================================ SATELLITE
def satellite_items(pos=(0, 0, 0), rot=(0, 0, 0), t=0.0, scale=1.0, m=None):
    M = np.asarray(m, float) if m is not None else mat_trs(pos, rot, (scale, scale, scale))
    g = G(M, cast=True)
    # mount plate + body
    g.cbox((1.0, 0.12, 0.9), (0, 0.06, 0), STEEL_D)
    g.cbox((1.0, 0.9, 0.86), (0, 0.58, 0), GOLD, ch=0.1)
    # crinkled foil facets on the visible faces
    for i, (x, y, z, sx, sy) in enumerate([(-0.22, 0.42, 0.435, 0.42, 0.34), (0.2, 0.74, 0.435, 0.44, 0.3),
                                           (0.24, 0.38, 0.435, 0.36, 0.2), (-0.2, 0.8, 0.435, 0.4, 0.18)]):
        g.mesh(rock_geo(40 + i, 0, 0.3, (sx / 2, sy / 2, 0.03)), (x, y, z), GOLD_L if i % 2 else GOLD_D)
        g.mesh(rock_geo(50 + i, 0, 0.3, (sx / 2, sy / 2, 0.03)), (-x, y, -z), GOLD_D if i % 2 else GOLD_L)
    g.cbox((0.9, 0.1, 0.78), (0, 1.07, 0), OFFWHITE)
    # wings: struts + panels (two each side)
    for s in (-1, 1):
        g.strut((s * 0.5, 0.6, 0), (s * 0.82, 0.6, 0), 0.05, STEEL, n=6)
        for j in range(2):
            cx = s * (1.27 + j * 0.92)
            g.cbox((0.86, 0.05, 0.64), (cx, 0.6, 0), PANEL, ch=0.02)
            g.quad((0.86, 0.64), (cx, 0.629, 0), _cells_img(), 'sl_cells', rot=(0, -90, 0), cast=False)
            g.quad((0.86, 0.64), (cx, 0.571, 0), _cells_img(), 'sl_cells', rot=(0, 90, 0), cast=False)
    # dish on top
    g.strut((0, 1.1, 0), (0, 1.34, 0), 0.06, STEEL)
    dsh = g.sub(trans(0, 1.42, 0) @ rot_x(-14))
    dsh.frus(10, 0.12, 0.56, 0.2, (0, 0, 0), WHITE)
    dsh.frus(10, 0.5, 0.5, 0.02, (0, 0.105, 0), (214, 214, 220))
    dsh.strut((0, 0.1, 0), (0, 0.5, 0), 0.025, STEEL_D)
    dsh.frus(6, 0.06, 0.02, 0.08, (0, 0.52, 0), WHITE)
    # whip antenna + blinking light
    g.strut((0.36, 1.1, -0.3), (0.5, 1.9, -0.36), 0.018, STEEL_D, n=4)
    on = (math.sin(t * 6.0) > 0.0)
    g.frus(6, 0.05, 0.05, 0.05, (0.5, 1.92, -0.36), (255, 60, 50) if on else (140, 40, 40),
           emit=0.9 if on else 0.0)
    # thruster nozzles on the sides
    for s in (-1, 1):
        g.frus(6, 0.06, 0.1, 0.14, (s * 0.3, 0.98, 0.43), STEEL_D, rot=(0, 90, 0))
    return g.items


def sat_launch(tt, style='milo', pose=None):
    """Satellite matrix tt s after the sneeze: shoots straight up off the forehead, accelerating + spinning."""
    pose = MILO_BED_POSE if pose is None else pose
    M0 = sat_on_face(style, pose)
    tt = max(0.0, float(tt))
    up = 5.0 * tt + 38.0 * tt * tt
    T = trans(0, up, 0) @ M0
    o = T[:3, 3].copy()
    R = rot_y(260.0 * tt) @ rot_x(-18.0 * min(1.0, tt * 2))
    out = T.copy()
    out[:3, :3] = R[:3, :3] @ T[:3, :3]
    out[:3, 3] = o
    return out


# ================================================================ FEATHER
def _feather_geo(length, bend, width=1.0):
    key = ('feather', _r(length, 2), _r(bend, 3), _r(width, 2))
    if key in _GEO:
        return _GEO[key]
    n = 16
    y0 = 0.16 * length          # bare quill
    V, F = [], []

    def curve(u):               # bend of the shaft (x offset, z arch) along u 0..1; the tip stays near the axis
        return bend * 0.9 * math.sin(math.pi * 0.85 * u) * u, 0.1 * width * math.sin(math.pi * u)

    def add_tri(a, b, c):
        F.append([a, b, c])
    for side in (-1, 1):
        rows = []
        for i in range(n + 1):
            u = i / n
            y = y0 + (length - y0) * u
            bx, bz = curve(u)
            w = 0.5 * width * (math.sin(min(1.0, u * 1.15) * math.pi) ** 0.7) * (1.0 - 0.15 * u)
            notch = 0.65 if (i % 4 == 2 and 0.1 < u < 0.9) else 1.0
            ex = bx + side * w * notch
            ey = y + w * 0.45 * notch
            c_top = (bx, y, bz + 0.04)
            e_top = (ex, ey, bz + 0.16 * width * notch)
            c_bot = (bx, y, bz - 0.015)
            e_bot = (ex, ey, bz + 0.16 * width * notch - 0.03)
            rows.append((c_top, e_top, c_bot, e_bot))
        for i in range(n):
            a, b = rows[i], rows[i + 1]
            o = len(V)
            V.extend([a[0], a[1], b[0], b[1], a[2], a[3], b[2], b[3]])
            if side > 0:
                add_tri(o + 0, o + 1, o + 3); add_tri(o + 0, o + 3, o + 2)
                add_tri(o + 4, o + 6, o + 7); add_tri(o + 4, o + 7, o + 5)
            else:
                add_tri(o + 0, o + 3, o + 1); add_tri(o + 0, o + 2, o + 3)
                add_tri(o + 4, o + 7, o + 6); add_tri(o + 4, o + 5, o + 7)
            # outer edge wall
            add_tri(o + 1, o + 5, o + 7) if side > 0 else add_tri(o + 1, o + 7, o + 5)
            add_tri(o + 1, o + 7, o + 3) if side > 0 else add_tri(o + 1, o + 3, o + 7)
    g = (key, np.array(V, float), F)
    _GEO[key] = g
    return g


def feather_items(pos, rot=(0, 0, 0), wiggle_t=0.0, length=3.2, m=None, width=1.0):
    M = np.asarray(m, float) if m is not None else mat_trs(pos, rot)
    bend = round(math.sin(wiggle_t * 2 * math.pi * 3.2) * 8) / 8 * 0.28
    out = [_mi(_feather_geo(length, bend, width), M, WHITE, rim=0.2)]
    g = G(M)
    g.strut((0, -0.12, 0), (0, 0.16 * length + 0.2, 0), 0.035, OFFWHITE, n=6, r1=0.03)
    g.strut((0, 0.16 * length, 0.04), (bend * 0.9 * math.sin(math.pi * 0.85) * 0.98, length * 0.99, 0.03), 0.03,
            (236, 232, 222), n=5, r1=0.008)
    return out + g.items


def feather_to(grip, tip, wiggle_t=0.0, roll=0.0, min_len=2.8, width=0.85):
    """Feather whose tip touches `tip`, held at `grip` (if grip-tip < min_len the quill extends behind the hand)."""
    a, b = np.asarray(grip, float), np.asarray(tip, float)
    d = _unit(b - a)
    L = max(float(np.linalg.norm(b - a)), min_len)
    a = b - d * L
    M = trans(*a) @ _align_y(d) @ rot_y(roll)
    return feather_items(None, m=M, wiggle_t=wiggle_t, length=L, width=width)


# ================================================================ BLUEPRINT
def blueprint_items(pos, rot=(0, 0, 0), size=(2.6, 1.8)):
    W, H = size
    img = _blueprint_img()
    g = G(mat_trs(pos, rot))
    n = 3
    iw = img.size[0]
    for i in range(n):         # three panels with a slight bow (paper sheet), each a slice of the texture
        x0 = -W / 2 + W * i / n
        cx = x0 + W / (2 * n)
        ang = (i - 1) * 9.0
        z = -abs(i - 1) * 0.06
        sl = _tex(('bp_slice', i), lambda i=i: img.crop((int(iw * i / n), 0, int(iw * (i + 1) / n), img.size[1])))
        g.cbox((W / n * 1.005, H, 0.02), (cx, 0, z - 0.012), (240, 244, 250), rot=(ang, 0, 0), ch=0.005)
        g.quad((W / n * 1.005, H), (cx, 0, z), sl, ('sl_bp', i), rot=(ang, 0, 0), unlit=False)
    return g.items


BLUEPRINT_POSE = {'arm_l': (84, -16), 'arm_r': (84, -16), 'elbow_l': 26, 'elbow_r': 26, 'face': 'excited',
                  'head_pitch': -4}


def blueprint_hold(style, pose):
    a = toon.hand_matrix(style, pose, 'l')[:3, 3]
    b = toon.hand_matrix(style, pose, 'r')[:3, 3]
    c = (a + b) / 2
    yaw = float(pose.get('yaw', 0.0))
    f = np.array([math.sin(math.radians(yaw)), 0.0, math.cos(math.radians(yaw))])
    p = c + np.array([0.0, -0.84, 0.0]) + f * 0.12        # sheet hangs from the two hands (top corners)
    return tuple(float(v) for v in p), (yaw, -4.0, 0.0)


# ================================================================ PROBE
def probe_items(pos=(0, 0, 0), rot=(0, 0, 0), t=0.0, scale=1.0, m=None):
    M = np.asarray(m, float) if m is not None else mat_trs(pos, rot, (scale, scale, scale))
    g = G(M)
    g.frus(8, 0.34, 0.24, 0.3, (0, 0.15, 0), STEEL_D)                 # engine bell
    g.frus(8, 0.42, 0.46, 0.7, (0, 0.65, 0), WHITE)
    g.frus(8, 0.47, 0.47, 0.42, (0, 1.21, 0), GOLD)                   # gold foil band
    for i in range(4):
        a = i * 90 + 22.5
        g.mesh(rock_geo(60 + i, 0, 0.25, (0.14, 0.16, 0.03)), (0.47 * math.sin(math.radians(a)), 1.2,
               0.47 * math.cos(math.radians(a))), GOLD_L, rot=(a, 0, 0))
    g.frus(8, 0.46, 0.38, 0.9, (0, 1.87, 0), WHITE)
    g.frus(8, 0.38, 0.0, 1.1, (0, 2.87, 0), WHITE)                    # nose cone
    g.frus(8, 0.39, 0.39, 0.08, (0, 2.34, 0), (60, 64, 84))
    for i in range(3):                                                # fins
        a = i * 120
        g.sub(rot_y(a)).mesh(_hull(('fin',), [(0, 0, 0.4), (0, 0, 0.82), (0, 0.9, 0.42), (0.03, 0, 0.4),
                                              (0.03, 0, 0.82), (0.03, 0.9, 0.42)]), (0, 0.05, 0), NASA_RED)
    d = g.sub(trans(0, 1.6, -0.46) @ rot_x(-80))                      # side dish
    d.strut((0, -0.05, 0), (0, 0.25, 0), 0.05, STEEL)
    d.frus(10, 0.1, 0.5, 0.18, (0, 0.33, 0), WHITE)
    d.strut((0, 0.33, 0), (0, 0.7, 0), 0.02, STEEL_D)
    g.strut((0.44, 1.0, 0), (1.6, 0.55, 0), 0.025, STEEL_D, n=4)       # long antenna boom
    g.frus(6, 0.06, 0.04, 0.16, (1.65, 0.53, 0), WHITE, rot=(0, 0, 70))
    g.strut((-0.4, 1.9, 0.0), (-0.8, 3.3, 0.0), 0.016, STEEL_D, n=4)
    on = (math.sin(t * 5.0) > 0.2)
    g.frus(6, 0.05, 0.05, 0.05, (-0.8, 3.33, 0.0), (60, 255, 120) if on else (40, 110, 60), emit=0.9 if on else 0.0)
    return g.items


# ================================================================ NOSE CLAMP
WHEEL_C = (1.62, 0.0, 0.5)      # valve wheel centre in clamp units
WHEEL_R = 0.5


def clamp_items(pos=(0, 0, 0), rot=(0, 0, 0), open=0.0, valve_angle=0.0, scale=1.0, m=None, nose=True,
                skin=SKIN):
    """Giant red locking vise-grip on the nose (see module docstring for the frame)."""
    M = np.asarray(m, float) if m is not None else mat_trs(pos, rot, (scale, scale, scale))
    g = G(M)
    k = max(0.0, min(1.0, float(open)))
    if nose:
        g.mesh(_hull(('nose2',), [(-0.05, 0.08, -0.1), (0.05, 0.08, -0.1), (0, 0.1, 0.0), (-0.08, -0.09, -0.1),
                                  (0.08, -0.09, -0.1), (-0.06, -0.1, 0.04), (0.06, -0.1, 0.04), (0, -0.06, 0.08)]),
               (0, 0, 0), skin)
    gap = 0.115 + 0.3 * k
    # jaws: chunky red blocks pinching the nose from both sides, grey serrated pads inside
    for s_ in (-1, 1):
        x = s_ * gap
        j = g.sub(trans(x, 0, 0.02) @ rot_y(s_ * 30 * k))
        j.cbox((0.05, 0.15, 0.18), (0, 0, 0), (84, 88, 100), ch=0.012)
        j.cbox((0.13, 0.19, 0.26), (s_ * 0.085, 0, 0.03), RED, ch=0.03)
    # upper jaw bridge (from the -X jaw over the nose tip to the body) and the two handles
    lj = (-gap - 0.08, 0.0, 0.14)
    g.strut(lj, (-gap - 0.04, -0.02, 0.24), 0.055, RED, n=6)
    g.strut((-gap - 0.04, -0.02, 0.24), (0.3, 0.0, 0.3), 0.06, RED, n=6)
    g.cbox((0.3, 0.28, 0.26), (0.36, 0, 0.27), RED_D, ch=0.05)              # pivot housing
    g.frus(8, 0.07, 0.07, 0.3, (0.36, 0, 0.27), STEEL, rot=(0, 0, 0))       # pivot pin (axis Y)
    g.strut((0.45, 0.02, 0.3), (1.2, 0.0, 0.48), 0.085, RED, n=6)         # upper handle
    g.strut((gap + 0.12, -0.04, 0.12), (0.4, -0.08, 0.2), 0.075, RED, n=6)
    g.strut((0.45, -0.1, 0.22), (1.16, -0.24, 0.4), 0.085, RED, n=6)      # lower handle
    g.strut((0.75, 0.05, 0.36), (0.8, -0.13, 0.3), 0.03, STEEL_D, n=5)    # release lever link
    g.cbox((0.26, 0.42, 0.3), (1.24, -0.03, 0.47), RED_D, ch=0.06)         # screw housing
    # threaded screw along +X out to the valve wheel
    g.strut((1.3, -0.03, 0.5), (WHEEL_C[0], WHEEL_C[1], WHEEL_C[2]), 0.045, STEEL, n=8)
    for i in range(4):
        g.frus(8, 0.065, 0.065, 0.025, (1.4 + i * 0.05, -0.0, 0.5), STEEL_D, rot=(0, 0, 90))
    wv = g.sub(trans(*WHEEL_C) @ rot_z(-90) @ rot_y(valve_angle))          # local Y = wheel axis (+X)
    wv.frus(8, 0.1, 0.1, 0.12, (0, 0, 0), STEEL_D)
    wv.frus(8, 0.06, 0.06, 0.08, (0, 0.09, 0), RED)
    n = 12
    rim = [(WHEEL_R * math.cos(2 * math.pi * i / n), 0.0, WHEEL_R * math.sin(2 * math.pi * i / n)) for i in range(n)]
    for i in range(n):
        wv.strut(rim[i], rim[(i + 1) % n], 0.045, RED, n=6)
    for i in range(4):
        a = 2 * math.pi * (i + 0.5) / 4
        wv.strut((0, 0, 0), (WHEEL_R * math.cos(a), 0, WHEEL_R * math.sin(a)), 0.032, RED_D, n=6)
    for i in range(0, n, 3):                                    # yellow grip knobs (show the spin)
        wv.frus(6, 0.065, 0.065, 0.1, rim[i], YEL)
    return g.items


def clamp_on_nose(style, pose, scale=None, side=1):
    M, k = _head_frame(style, pose)
    o = _pt(M, (0.0, NOSE_Y * k, (_front_z(NOSE_Y) + 0.04) * k))
    X, Y, Z = M[:3, 0] * side, M[:3, 1], M[:3, 2]
    if side < 0:
        Y = -Y
    s = k * 0.85 if scale is None else scale
    return _frame(X, Y, Z, o) @ scale_m(s)


# ================================================================ LAUNCHPAD
PAD_Y = 0.6
PAD_R = 18.0
BED_TOP = 2.5
BED_X = (-3.6, 3.6)
TOWER = (-10.0, -11.0)
TOWER_H = 30.0
FLOODS = [(13.0, -13.0, -135.0), (-17.0, 2.0, 100.0), (16.0, 10.0, -60.0)]   # (x, z, yaw facing the pad)


def _hills(g, seed, n, r0, r1, h0, h1, cols, skip=None):
    rr = _rng(seed, 0)
    for i in range(n):
        a = 2 * math.pi * (i + rr.uniform(-0.3, 0.3)) / n
        R = rr.uniform(r0, r1)
        x, z = R * math.cos(a), R * math.sin(a)
        if skip and skip(x, z):
            continue
        w = rr.uniform(0.18, 0.3) * R
        h = rr.uniform(h0, h1)
        geo = rock_geo(seed * 100 + i, 1, 0.18, (w, h, w * 0.6))
        g.mesh(geo, (x, -h * 0.1, z), cols[i % len(cols)], rot=(math.degrees(-a) + 90, 0, 0), cast=False)


def _gantry(g):
    x0, z0 = TOWER
    w = 3.4
    hw = w / 2
    corners = [(-hw, -hw), (hw, -hw), (hw, hw), (-hw, hw)]
    t = g.sub(trans(x0, PAD_Y, z0))
    t.cbox((w + 1.6, 0.8, w + 1.6), (0, 0.4, 0), CONCRETE_D)
    bay = 3.0
    nb = int(TOWER_H / bay)
    for cx, cz in corners:
        t.beam((cx, 0.8, cz), (cx, TOWER_H, cz), 0.3, NASA_RED)
    for b in range(nb + 1):
        y = 0.8 + b * (TOWER_H - 0.8) / nb
        col = WHITE if b in (nb - 1, nb) else NASA_RED
        for i in range(4):
            a, c = corners[i], corners[(i + 1) % 4]
            t.beam((a[0], y, a[1]), (c[0], y, c[1]), 0.22, col)
        if b < nb:
            y1 = 0.8 + (b + 1) * (TOWER_H - 0.8) / nb
            for i in range(4):
                a, c = corners[i], corners[(i + 1) % 4]
                if b % 2:
                    a, c = c, a
                t.beam((a[0], y, a[1]), (c[0], y1, c[1]), 0.14, NASA_RED_D)
    # platforms + roof + lightning mast
    for y in (9.0, 18.0):
        t.cbox((w + 1.2, 0.25, w + 1.2), (0, y, 0), STEEL_D)
    t.cbox((w + 0.8, 0.5, w + 0.8), (0, TOWER_H + 0.25, 0), WHITE)
    t.strut((0, TOWER_H + 0.5, 0), (0, TOWER_H + 7.0, 0), 0.16, STEEL, n=6, r1=0.06)
    # swing arm out to the bed (toward +x, +z)
    tgt = np.array([-3.0, 0.0, -1.5]) - np.array([x0, 0.0, z0])
    ang = math.degrees(math.atan2(tgt[0], tgt[2]))
    L = float(np.hypot(tgt[0], tgt[2])) - 3.2
    arm = t.sub(trans(0, 7.4, 0) @ rot_y(ang))
    for s in (-1, 1):
        arm.beam((s * 0.45, 0, 0.5), (s * 0.45, 0, L), 0.2, NASA_RED)
        arm.beam((s * 0.45, 1.3, 0.5), (s * 0.45, 0.4, L), 0.16, NASA_RED)
    for i in range(int(L / 1.6)):
        z = 1.0 + i * 1.6
        arm.beam((-0.45, 0, z), (0.45, 0, z), 0.12, NASA_RED_D)
        arm.beam((-0.45, 0, z), (0.45, 0.9, z + 1.2), 0.1, NASA_RED_D)
    arm.cbox((1.4, 0.5, 0.8), (0, -0.2, L), STEEL_D)
    end = arm.pt((0, -0.4, L))
    return end


def _flood(g, x, z, yaw, h=14.0, lit=False):
    f = g.sub(trans(x, 0, z) @ rot_y(yaw))
    hd = f.sub(trans(0, h + 0.6, 0.3) @ rot_x(18))
    if not lit:
        f.cbox((1.6, 0.6, 1.6), (0, 0.3, 0), CONCRETE_D)
        f.frus(8, 0.36, 0.2, h, (0, h / 2 + 0.6, 0), STEEL)
        hd.cbox((4.2, 2.4, 0.5), (0, 0.9, 0), (70, 76, 92))
        hd.beam((-2.1, 2.1, 0), (2.1, 2.1, 0), 0.12, STEEL_D)
    for i in range(3):
        for j in range(2):
            p = (-1.4 + i * 1.4, 0.35 + j * 1.1, 0.3 if lit else 0.28)
            hd.cbox((1.14 if lit else 1.12, 0.86 if lit else 0.84, 0.16), p, (255, 250, 228) if lit else (226, 230, 236),
                    emit=0.8 if lit else 0.0, cast=False)
    return [hd.pt((-1.4 + i * 1.4, 0.35 + j * 1.1, 0.5)) for i in range(3) for j in range(2)]


def _bed(g, cx, cz, top, L=7.2, W=2.3, hazard=True):
    """Cradle bed along X: trestle legs + steel tray + blue mattress + head block + yellow straps."""
    b = g.sub(trans(cx, 0, cz))
    base = top - 0.95
    for x in (-L / 2 + 0.6, L / 2 - 0.6):
        for z in (-W / 2 + 0.3, W / 2 - 0.3):
            b.frus(6, 0.2, 0.14, base, (x, base / 2, z), STEEL_D)
        b.beam((x, 0.4, -W / 2 + 0.3), (x, base - 0.1, W / 2 - 0.3), 0.12, STEEL_D)
        b.beam((x, base - 0.1, -W / 2 + 0.3), (x, 0.4, W / 2 - 0.3), 0.12, STEEL_D)
    b.cbox((L, 0.36, W), (0, base + 0.18, 0), STEEL, ch=0.08)
    if hazard:
        for s in (-1, 1):
            b.quad((L - 0.2, 0.26), (0, base + 0.18, s * (W / 2 + 0.005)), _hazard_img(14), 'sl_haz14',
                   rot=(0 if s > 0 else 180, 0, 0), cast=False)
    b.cbox((L - 0.2, top - base - 0.36, W - 0.2), (0, (base + 0.36 + top) / 2, 0), MATTRESS, ch=0.14)
    # side rails
    for s in (-1, 1):
        b.strut((-L / 2 + 0.2, top + 0.05, s * (W / 2 - 0.02)), (L / 2 - 0.2, top + 0.05, s * (W / 2 - 0.02)), 0.07,
                STEEL_D, n=6)


def _straps(g, cx, cz, top, xs, W=2.3, col=YEL, h=0.62):
    for x in xs:
        for s in (-1, 1):
            g.cbox((0.32, h, 0.08), (cx + x, top + h / 2 - 0.05, cz + s * (W / 2 - 0.06)), col, ch=0.03)
        g.cbox((0.3, 0.08, W - 0.1), (cx + x, top + h, cz), col, ch=0.03)


_LP_CACHE = {}


def _launch_static():
    if 'pad' in _LP_CACHE:
        return _LP_CACHE['pad']
    g = G()
    # ground + roads + pad
    g.box((1400, 2.0, 1400), (0, -1.0, 0), GRASS, cast=False)
    g.box((8.0, 0.1, 300), (0, 0.04, 170), ASPHALT, cast=False)
    g.box((300, 0.1, 6.0), (160, 0.045, -30), ASPHALT, cast=False)
    g.frus(16, PAD_R + 1.2, PAD_R, PAD_Y, (0, PAD_Y / 2, 0), CONCRETE)
    g.quad((PAD_R * 1.7, PAD_R * 1.7), (0, PAD_Y + 0.01, 0), _pad_mark_img(), 'sl_padmark', rot=(0, -90, 0),
           cast=False, decal=True)
    # flame trench behind the bed
    g.cbox((3.0, 0.2, 10.0), (6.5, PAD_Y - 0.05, -7.5), (70, 72, 80), ch=0.05)
    for i in range(5):
        g.cbox((3.2, 0.3, 0.3), (6.5, PAD_Y + 0.05, -11.8 + i * 2.1), STEEL_D)
    # the cradle bed (head toward -X) + straps
    _bed(g, 0.0, 0.0, BED_TOP)
    _straps(g, 0.0, 0.0, BED_TOP, xs=(0.2, 2.2), h=0.5)
    # gantry tower + umbilicals
    end = _gantry(g)
    sat_top = np.array(LAUNCH_HEAD) + np.array([0.0, 1.6, 0.0])
    for i, (dx, dz, sag, col) in enumerate([(-0.4, 0.0, 1.6, INK), (0.0, 0.3, 2.2, (60, 60, 70)),
                                            (0.4, -0.2, 1.2, (230, 120, 40))]):
        a = np.array(end) + np.array([dx, 0, dz])
        b = np.array([-7.0 + i * 0.6, PAD_Y + 1.0, -3.4 - i * 0.3])
        _cable(g, a, b, sag, 0.07, col, n=9)
    jb = g.sub(trans(-6.4, PAD_Y, -3.8) @ rot_y(30))                 # umbilical junction box
    jb.cbox((2.2, 1.6, 1.4), (0, 0.8, 0), STEEL, ch=0.12)
    jb.quad((2.0, 0.3), (0, 1.25, 0.71), _hazard_img(8), 'sl_haz8', cast=False)
    _cable(g, (-5.6, PAD_Y + 0.5, -3.2), (-3.4, BED_TOP - 0.3, -1.15), 0.6, 0.08, INK, n=6)
    # fuel tanks + hut
    for i, (x, z) in enumerate([(-34, -30), (-42, -24)]):
        g.mesh(rock_geo(7, 2, 0.0), (x, 4.2, z), WHITE, M=trans(x, 4.2, z) @ scale_m(4.0))
        for s in (-1, 1):
            g.frus(6, 0.3, 0.3, 2.5, (x + s * 2, 1.2, z), STEEL_D)
    hut = g.sub(trans(26, 0, -24) @ rot_y(-30))
    hut.cbox((9, 4.2, 6), (0, 2.1, 0), WHITE, ch=0.2)
    hut.cbox((9.4, 0.5, 6.4), (0, 4.4, 0), STEEL_D)
    for i in range(3):
        hut.cbox((1.6, 1.1, 0.1), (-3 + i * 3, 2.6, 3.02), (90, 160, 230))
    hut.cbox((1.2, 2.4, 0.1), (3.4, 1.2, 3.02), NASA_RED)
    # hills (two rings) + a few faceted trees near the edge
    _hills(g, 3, 16, 170, 230, 18, 42, [(110, 176, 92), (96, 160, 90), (128, 188, 98)])
    _hills(g, 4, 12, 300, 380, 40, 80, [(120, 160, 140), (104, 150, 134)])
    rr = _rng(9, 1)
    for i in range(26):
        a = rr.uniform(0, 2 * math.pi)
        R = rr.uniform(40, 120)
        x, z = R * math.cos(a), R * math.sin(a)
        if z > 20 and abs(x) < 30:
            continue
        s = rr.uniform(0.8, 1.5)
        g.frus(6, 0.3 * s, 0.24 * s, 1.6 * s, (x, 0.8 * s, z), (128, 88, 58))
        g.mesh(rock_geo(200 + i % 5, 0, 0.15, (1.6 * s, 2.6 * s, 1.6 * s)), (x, 3.6 * s, z),
               [(70, 160, 72), (88, 176, 80), (60, 146, 76)][i % 3])
    for x, z, yaw in FLOODS:
        _flood(g, x, z, yaw, lit=False)
    _LP_CACHE['pad'] = g.items
    _LP_CACHE['lamps'] = None
    return g.items


def _flood_lamps():
    if _LP_CACHE.get('lamps_on') is None:
        g = G()
        pts = []
        for x, z, yaw in FLOODS:
            pts += _flood(g, x, z, yaw, lit=True)
        _LP_CACHE['lamps_on'] = (g.items, pts)
    return _LP_CACHE['lamps_on']


def launchpad_items(t=0.0, lights=0.0):
    out = list(_launch_static())
    on = math.sin(t * 2 * math.pi * 0.8) > 0
    top = (TOWER[0], PAD_Y + TOWER_H + 7.2, TOWER[1])
    out.append({'kind': 'sphere', 'radius': 0.28, 'pos': top, 'color': (255, 60, 40) if on else (120, 40, 40),
                'emit': 1.0 if on else 0.0, 'cast': False})
    if on:
        out.append(sprite(top, 3.0, (255, 80, 60), 0.8))
    if lights > 0:
        items, pts = _flood_lamps()
        out += items
        for p in pts:
            out.append(sprite(p, 5.0, (255, 246, 210), 0.5 * lights))
    return out


# ---------------------------------------------------------------- launchpad poses / landmarks
MILO_BED = (2.7, BED_TOP, 0.0)
MILO_BED_POSE = toon.lie_back({'pos': MILO_BED, 'yaw': 90.0, 'face': 'neutral'})
LAUNCH_HEAD = toon.head_center('milo', MILO_BED_POSE)
TECH_STYLE = 'tech' if 'tech' in toon.TOON_STYLES else 'hazmat1'
WORKER_STYLES = (['worker1', 'worker2', 'worker3'] if 'worker1' in toon.TOON_STYLES
                 else ['hazmat2', 'hazmat1', 'hazmat2'])


def _tech_pose():
    """Technician on the far side of the bed (-Z) beside Milo's shoulder, facing the bed, right arm bent forward
    over the face; the feather bridges hand -> nose."""
    hx, hy, hz = LAUNCH_HEAD
    return {'pos': (hx + 2.0, PAD_Y, hz - 2.2), 'yaw': -28.0, 'arm_r': (48, -10), 'elbow_r': 64,
            'arm_l': (22, 6), 'elbow_l': 40, 'bend': 14, 'face': 'smug', 'head_pitch': 24, 'head_yaw': -10}


TECH_POSE = _tech_pose()
_NOSE = head_point('milo', MILO_BED_POSE, 0.0, NOSE_Y, 0.04)
_TICKLE = tuple(np.array(_NOSE) + np.array([0.0, 0.06, -0.1]))
_GRIP = tuple(toon.hand_matrix(TECH_STYLE, TECH_POSE, 'r')[:3, 3])
LAUNCH = {
    'center': (0.0, 0.0, 0.0),
    'pad_y': PAD_Y,
    'milo_bed': MILO_BED,                       # Milo's 'pos' (feet end) for lie_back, yaw 90 -> head toward -X
    'head': LAUNCH_HEAD,                        # head centre when lying
    'nose': _NOSE,                              # sneeze origin (nose point on the face)
    'tickle': _TICKLE,                          # feather tip target (beside the nose, toward the tech)
    'sat_m': sat_on_face('milo', MILO_BED_POSE),
    'sat_on_face': tuple(sat_on_face('milo', MILO_BED_POSE)[:3, 3]),
    'tech': TECH_POSE['pos'],                   # technician feet (beside his face, far side of the bed)
    'feather_grip': _GRIP,
    'tech_bp': (LAUNCH_HEAD[0] - 2.4, PAD_Y, LAUNCH_HEAD[2] + 4.2),
    'tower': (TOWER[0], PAD_Y, TOWER[1]),
    'tower_top': (TOWER[0], PAD_Y + TOWER_H + 7.2, TOWER[1]),
    'sky_up': (LAUNCH_HEAD[0], LAUNCH_HEAD[1] + 80.0, LAUNCH_HEAD[2]),
}
LAUNCH['yaw'] = {'milo_bed': 90.0, 'tech': TECH_POSE['yaw'], 'tech_bp': 20.0}


# ================================================================ STADIUM
SC = np.array([1000.0, 0.0, 0.0])
PLAT_R = 14.0
PLAT_Y = 1.2
S_BED_TOP = PLAT_Y + 0.9
HEAD_SCALE = 2.6
STAND_R0, STAND_R1, STAND_H = 46.0, 112.0, 40.0
MASTS = 6
MAST_H = 64.0
MILO_BIG = dict(toon.TOON_STYLES['milo'], name='milo_big', head_scale=HEAD_SCALE)


def _stadium_pose():
    base = toon.lie_back({'pos': (SC[0] + 2.8, S_BED_TOP, SC[2]), 'yaw': 90.0, 'face': 'excited'})
    base['arm_l'] = (0, 14)
    base['arm_r'] = (0, 14)
    # ground=True would rest the huge head on the bed and float the body: keep the body on the mattress instead.
    base['ground'] = False
    pm = toon.part_matrices(MILO_BIG, dict(base, pos=(base['pos'][0], 0.0, base['pos'][2])))
    lo = 1e9
    for name, (M, (sx, sy, sz)) in pm.items():
        if name in ('head', 'neck'):
            continue
        for x in (-sx / 2, sx / 2):
            for y in (-sy / 2, sy / 2):
                for z in (-sz / 2, sz / 2):
                    lo = min(lo, (M @ np.array([x, y, z, 1.0]))[1])
    base['pos'] = (base['pos'][0], S_BED_TOP - lo + 0.02, base['pos'][2])
    return base


MILO_STADIUM_POSE = _stadium_pose()
S_HEAD = toon.head_center(MILO_BIG, MILO_STADIUM_POSE)
_HM, _HK = _head_frame(MILO_BIG, MILO_STADIUM_POSE)
_HEAD_LOW = S_HEAD[1] - 0.36 * _HK          # lowest point of the head (back of the skull)
CLAMP_M = clamp_on_nose(MILO_BIG, MILO_STADIUM_POSE, side=-1)
S_NOSE = tuple(CLAMP_M[:3, 3])
_WHEEL = _pt(CLAMP_M, WHEEL_C)
PROBE_SCALE = 1.5
PROBE_BASE = (S_NOSE[0], S_NOSE[1] + 3.0, S_NOSE[2])
PROBE_M = mat_trs(PROBE_BASE, (90, 0, 0), (PROBE_SCALE,) * 3)
WORKER_POSE = {'arm_l': (84, -8), 'arm_r': (84, -8), 'elbow_l': 20, 'elbow_r': 20, 'bend': 10, 'face': 'angry'}


def _workers():
    """Three workers around the valve wheel (wheel axis = world +Z here): two at the rim, one behind."""
    wx, wy, wz = _WHEEL
    r = WHEEL_R * float(np.linalg.norm(CLAMP_M[:3, 0]))
    return [((wx - r - 1.2, PLAT_Y, wz + 0.3), 90.0), ((wx + 0.2, PLAT_Y, wz + r + 1.25), 180.0),
            ((wx - 1.6, PLAT_Y, wz + 3.4), 150.0)]


def _mast(g, ang, lit):
    R = STAND_R1 - 4
    x, z = R * math.cos(ang), R * math.sin(ang)
    yaw = math.degrees(math.atan2(-x, -z))
    m = g.sub(trans(x, 0, z) @ rot_y(yaw))
    hd = m.sub(trans(0, MAST_H, 0.6) @ rot_x(28))
    if not lit:
        m.frus(6, 1.6, 0.8, MAST_H, (0, MAST_H / 2, 0), (196, 200, 210))
        hd.cbox((14, 8, 1.2), (0, 3.2, 0), (60, 64, 80))
    pts = []
    for i in range(4):
        for j in range(3):
            p = (-5.1 + i * 3.4, 0.6 + j * 2.6, 0.66 if lit else 0.62)
            hd.cbox((2.84, 2.04, 0.4) if lit else (2.8, 2.0, 0.4), p, (255, 250, 230) if lit else (210, 214, 222), emit=1.0 if lit else 0.0,
                    cast=False)
            pts.append(hd.pt((p[0], p[1], 1.6)))
    return pts


_ST_CACHE = {}


def _stadium_static():
    if 'st' in _ST_CACHE:
        return _ST_CACHE['st']
    g = G(trans(*SC))
    g.box((1600, 2.0, 1600), (0, -1.0, 0), (90, 120, 80), cast=False)
    g.frus(32, STAND_R0, STAND_R0, 0.3, (0, 0.15, 0), (110, 170, 90))                 # field
    g.quad((STAND_R0 * 1.6, STAND_R0 * 1.6), (0, 0.31, 0), _pad_mark_img(), 'sl_padmark', rot=(0, -90, 0),
           cast=False, decal=True)
    g.frus(24, PLAT_R + 1.0, PLAT_R, PLAT_Y, (0, PLAT_Y / 2, 0), CONCRETE)               # launch platform
    seg = 24
    for i in range(seg):                                                               # hazard ring
        a = 2 * math.pi * (i + 0.5) / seg
        g.cbox((PLAT_R * 2 * math.pi / seg * 0.92, 0.06, 0.8),
               ((PLAT_R - 0.6) * math.cos(a), PLAT_Y + 0.03, (PLAT_R - 0.6) * math.sin(a)),
               YEL if i % 2 else INK, rot=(math.degrees(-a) + 90, 0, 0), ch=0.02, cast=False)
    # bowl of stands: NS segments x tiers
    NS = 28
    tiers = 6
    cols = [(220, 60, 60), (240, 240, 240), (60, 110, 220)]
    crowd = {c: [] for c in range(4)}
    rr = _rng(77, 0)
    for i in range(NS):
        a0 = 2 * math.pi * i / NS
        a1 = 2 * math.pi * (i + 1) / NS
        for j in range(tiers):
            r0 = STAND_R0 + (STAND_R1 - STAND_R0) * j / tiers
            r1 = STAND_R0 + (STAND_R1 - STAND_R0) * (j + 1) / tiers
            y0 = 3.0 + STAND_H * j / tiers
            y1 = 3.0 + STAND_H * (j + 1) / tiers
            pts = []
            for a in (a0, a1):
                for r in (r0, r1):
                    pts += [(r * math.cos(a), 0.0, r * math.sin(a)), (r * math.cos(a), y1 if r == r1 else y0, r * math.sin(a))]
            pts += [(r1 * math.cos(a0), y1, r1 * math.sin(a0)), (r1 * math.cos(a1), y1, r1 * math.sin(a1))]
            pts += [(r0 * math.cos(a0) * 1.0, y0, r0 * math.sin(a0)), (r0 * math.cos(a1), y0, r0 * math.sin(a1))]
            # step block: front face at r0 up to y0, tread to r1 at y1
            q = [(r0 * math.cos(a0), 0, r0 * math.sin(a0)), (r0 * math.cos(a1), 0, r0 * math.sin(a1)),
                 (r1 * math.cos(a0), 0, r1 * math.sin(a0)), (r1 * math.cos(a1), 0, r1 * math.sin(a1)),
                 (r0 * math.cos(a0), y0, r0 * math.sin(a0)), (r0 * math.cos(a1), y0, r0 * math.sin(a1)),
                 (r1 * math.cos(a0), y1, r1 * math.sin(a0)), (r1 * math.cos(a1), y1, r1 * math.sin(a1))]
            col = (198, 200, 208) if (i + j) % 2 == 0 else (184, 186, 196)
            g.mesh(_hull(('stand', i, j), q), (0, 0, 0), col, cast=False)
            # crowd: little heads on the tread
            for kk in range(7):
                u = rr.uniform(0.1, 0.9)
                v = rr.uniform(0.2, 0.8)
                a = a0 + (a1 - a0) * u
                r = r0 + (r1 - r0) * v
                y = y0 + (y1 - y0) * v
                crowd[int(rr.integers(0, 4))].append((r * math.cos(a), y + 0.9, r * math.sin(a)))
    cv, cf = frus_geo(5, 0.8, 0.55, 1.6)[1:]
    ccols = [(250, 210, 60), (236, 76, 70), (70, 140, 240), (246, 246, 246)]
    for c, pts in crowd.items():
        geo = _merge(('crowd', c), [(cv, cf, trans(*p)) for p in pts])
        g.mesh(geo, (0, 0, 0), ccols[c], cast=False)
    # rim wall + canopy
    for i in range(NS):
        a0 = 2 * math.pi * i / NS
        a1 = 2 * math.pi * (i + 1) / NS
        r = STAND_R1
        q = []
        for a in (a0, a1):
            for rr_ in (r - 1.0, r + 1.0):
                q += [(rr_ * math.cos(a), 0, rr_ * math.sin(a)), (rr_ * math.cos(a), STAND_H + 9, rr_ * math.sin(a))]
        g.mesh(_hull(('rim', i), q), (0, 0, 0), (200, 204, 214), cast=False)
        c = []
        for a in (a0, a1):
            for rr_, yy in ((r + 1.0, STAND_H + 9), (r - 16, STAND_H + 12), (r + 1.0, STAND_H + 10), (r - 16, STAND_H + 12.6)):
                c.append((rr_ * math.cos(a), yy, rr_ * math.sin(a)))
        g.mesh(_hull(('canopy', i), c), (0, 0, 0), WHITE if i % 2 else (230, 232, 238), cast=False)
    for i in range(MASTS):
        _mast(g, 2 * math.pi * (i + 0.5) / MASTS, False)
    # the big bed
    lx = SC[0]
    b = G(trans(*SC))
    _bed(b, 0.0, 0.0, S_BED_TOP, L=8.6, W=3.2)
    _straps(b, 0.0, 0.0, S_BED_TOP, xs=(1.2, 3.0), W=3.2, h=0.62)
    g.items += b.items
    # head cradle block under the big head (the head is lower than the mattress)
    hx = S_HEAD[0] - SC[0]
    g.cbox((2.6, max(0.3, _HEAD_LOW - PLAT_Y + 0.05), 3.2), (hx - 0.3, (PLAT_Y + _HEAD_LOW + 0.05) / 2, 0),
           MATTRESS, ch=0.2)
    # probe launch arm: a lattice post beyond the top of his head + a boom reaching over to a cradle ring
    pb = np.array(PROBE_BASE) - SC
    post = np.array([pb[0] - 4.2, PLAT_Y, pb[2] - 1.2])
    top_y = pb[1] + 1.4
    g.cbox((1.6, 0.4, 1.6), post + np.array([0, 0.2, 0]), STEEL_D)
    for dx in (-0.45, 0.45):
        for dz in (-0.45, 0.45):
            g.beam(post + np.array([dx, 0.3, dz]), np.array([post[0] + dx, top_y + 0.3, post[2] + dz]), 0.2, NASA_RED)
    for i in range(int((top_y - PLAT_Y) / 1.2)):
        y = PLAT_Y + 0.6 + i * 1.2
        for (ax, az), (bx, bz) in (((-0.45, -0.45), (0.45, 0.45)), ((0.45, -0.45), (-0.45, 0.45))):
            g.beam((post[0] + ax, y, post[2] + az), (post[0] + bx, y + 1.2, post[2] + bz), 0.1, NASA_RED_D)
    g.cbox((1.3, 0.3, 1.3), (post[0], top_y + 0.45, post[2]), STEEL_D)
    arm_a = np.array([post[0], top_y, post[2]])
    arm_b = np.array([pb[0] - 0.9, top_y, pb[2] - 0.35])
    for dy in (0.0, -0.7):
        g.beam(arm_a + np.array([0, dy, 0]), arm_b + np.array([0, dy * 0.4, 0]), 0.2, NASA_RED)
    for i in range(4):
        u0, u1 = i / 4, (i + 1) / 4
        pa = arm_a + (arm_b - arm_a) * u0 + np.array([0, 0.0, 0])
        pb_ = arm_a + (arm_b - arm_a) * u1 + np.array([0, -0.7 + 0.42 * u1, 0])
        g.beam(pa, pb_, 0.1, NASA_RED_D)
    n = 10
    for i in range(n):                                                  # cradle ring around the probe
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        r = 0.78 * PROBE_SCALE
        g.strut((pb[0] + r * math.cos(a0), top_y - 0.35, pb[2] + r * math.sin(a0)),
                (pb[0] + r * math.cos(a1), top_y - 0.35, pb[2] + r * math.sin(a1)), 0.09, STEEL_D, n=5)
    # service carts / crates on the platform
    for i, (x, z) in enumerate([(9.0, -8.0), (-9.5, -6.5), (7.5, 9.5)]):
        g.cbox((2.2, 1.4, 1.6), (x, PLAT_Y + 0.7, z), [YEL, STEEL, NASA_RED][i], ch=0.12)
    _ST_CACHE['st'] = g.items
    return g.items


def _stadium_lamps():
    if 'lamps' not in _ST_CACHE:
        g = G(trans(*SC))
        pts = []
        for i in range(MASTS):
            pts += _mast(g, 2 * math.pi * (i + 0.5) / MASTS, True)
        _ST_CACHE['lamps'] = (g.items, pts)
    return _ST_CACHE['lamps']


def stadium_items(t=0.0, lights=1.0):
    out = list(_stadium_static())
    if lights > 0:
        items, pts = _stadium_lamps()
        out += items
        for i, p in enumerate(pts):
            if i % 3 == 1:
                out.append(sprite(p, 22.0, (255, 246, 214), 0.55 * lights))
    on = math.sin(t * 2 * math.pi * 1.2) > 0
    for i, (x, z) in enumerate([(PLAT_R - 0.4, 0), (-PLAT_R + 0.4, 0), (0, PLAT_R - 0.4), (0, -PLAT_R + 0.4)]):
        p = (SC[0] + x, PLAT_Y + 0.4, SC[2] + z)
        lit = on if i % 2 else not on
        out.append({'kind': 'sphere', 'radius': 0.3, 'pos': p, 'color': (255, 140, 30) if lit else (110, 70, 40),
                    'emit': 1.0 if lit else 0.0, 'cast': False})
        if lit:
            out.append(sprite(p, 3.0, (255, 160, 60), 0.8))
    return out


STADIUM = {
    'center': tuple(SC),
    'plat_y': PLAT_Y,
    'milo': MILO_STADIUM_POSE['pos'],            # 'pos' for MILO_STADIUM_POSE (lie_back, yaw 90, ground False)
    'head': S_HEAD,
    'nose': S_NOSE,                              # blast origin
    'blast_dir': (0.0, 1.0, 0.0),
    'clamp_m': CLAMP_M,
    'wheel': _WHEEL,                             # valve wheel centre (axis world +Z)
    'probe_m': PROBE_M,
    'probe_base': PROBE_BASE,
    'workers': _workers(),                       # [(pos, yaw)] x 3
    'head_scale': HEAD_SCALE,
    'run_to': [(SC[0] + 6, PLAT_Y, SC[2] + 26), (SC[0] - 8, PLAT_Y, SC[2] + 24), (SC[0] + 16, PLAT_Y, SC[2] + 20)],
}

# ================================================================ cameras + looks
_H = np.array(LAUNCH_HEAD)
_SH = np.array(S_HEAD)
CAMS = {
    'pad_wide': {'pos': (8.5, 4.6, 15.5), 'target': (-3.0, 6.6, -3.0), 'fov': 54},
    'pad_face': {'pos': tuple(_H + np.array([5.2, 6.2, -1.6])), 'target': tuple(_H + np.array([0.9, 0.2, -0.75])),
                 'fov': 44},
    'pad_launch': {'pos': tuple(_H + np.array([0.9, 13.0, -0.1])), 'target': tuple(_H + np.array([-0.4, 0.0, -0.1])),
                   'fov': 46},
    'pad_sky': {'pos': tuple(_H + np.array([4.4, 1.5, 1.3])), 'target': tuple(_H + np.array([-1.2, 12.0, -0.4])),
                'fov': 62},
    'stadium_wide': {'pos': tuple(SC + np.array([14.0, 14.0, -42.0])), 'target': tuple(SC + np.array([-1.0, 5.0, 2.0])),
                     'fov': 58},
    'stadium_valve': {'pos': tuple(_SH + np.array([1.9, 12.0, 8.4])), 'target': tuple(_SH + np.array([1.1, 0.8, 1.9])),
                      'fov': 48, 'roll': -90},
    'stadium_low': {'pos': tuple(_SH + np.array([4.0, 0.4, -9.0])), 'target': tuple(_SH + np.array([-0.5, 9.0, 0.0])),
                    'fov': 64},
}

LAUNCH_SKY = {'top': (64, 142, 245), 'horizon': (196, 230, 255), 'bottom': (160, 206, 240),
              'glow': {'dir': (0.5, 0.6, 0.6), 'color': (255, 248, 220), 'size': 4, 'strength': 0.5}}
LAUNCH_LIGHT = {'dir': (0.5, -1.0, -0.45), 'ambient': 0.64, 'key': 0.46, 'color': (255, 250, 238),
                'ambient_color': (236, 242, 255)}
LAUNCH_POST = {'bloom': 0.3, 'vignette': 0.16, 'saturation': 1.1, 'grade': (255, 253, 248)}
LAUNCH_FOG = {'color': (196, 230, 255), 'start': 60.0, 'end': 380.0, 'max': 0.6}


def launch_look(center=None, radius=24, strength=0.36):
    sh = {'strength': strength, 'radius': radius, 'center': tuple(center if center is not None else LAUNCH_HEAD)}
    return {'sky': dict(LAUNCH_SKY), 'light': dict(LAUNCH_LIGHT), 'post': dict(LAUNCH_POST), 'fog': dict(LAUNCH_FOG),
            'shadows': sh}


STADIUM_SKY = {'top': (40, 40, 110), 'horizon': (255, 150, 110), 'bottom': (120, 80, 100), 'stars': 0.35,
               'glow': {'dir': (-0.3, 0.08, -1.0), 'color': (255, 190, 120), 'size': 7, 'strength': 0.7}}
STADIUM_LIGHT = {'dir': (0.25, -1.0, -0.5), 'ambient': 0.6, 'key': 0.56, 'color': (255, 244, 226),
                 'ambient_color': (200, 190, 236)}
STADIUM_POST = {'bloom': 0.5, 'vignette': 0.26, 'grade': (255, 246, 240), 'saturation': 1.14}
STADIUM_FOG = {'color': (200, 130, 130), 'start': 90.0, 'end': 600.0, 'max': 0.5}


def stadium_look(center=None, radius=40, strength=0.42):
    sh = {'strength': strength, 'radius': radius, 'center': tuple(center if center is not None else S_HEAD)}
    return {'sky': dict(STADIUM_SKY), 'light': dict(STADIUM_LIGHT), 'post': dict(STADIUM_POST),
            'fog': dict(STADIUM_FOG), 'shadows': sh}
