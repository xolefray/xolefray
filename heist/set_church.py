"""set_church.py - FUNERAL CHURCH for the sneeze film (S01-S04): stone nave with packed wooden pews, a wooden
casket on a draped bier, flowers + candles, a big faceted STAINED-GLASS lancet window over the altar, timber roof
trusses, the back double DOORS; outside: the church front (steps, doors, belfry), a road with the SWAT van and a
low-poly conifer TREELINE across the road. Low-poly, flat-shaded, faceted (chamfered/tapered meshes, jittered
glass facets, stone-block textures), same family as set_city.py / set_ss.py.

CONTRACT
    church_items(t=0.0, broken=0.0, doors=0.0, casket=True, lid=0.0, door_t=None) -> [items]   fresh list:
            cached interior + window(broken) + doors(open) + casket on its stand (casket=False: you draw it
            yourself with casket_items, e.g. when it flies) + flickering candle flames (t).  ~615 items.
    church_mourners(t=0.0, cam=None, skip=None, styles=None, face='sad') -> [items]   toon mourners seated
            in every CHURCH['seats'] slot except Milo's (and any index in `skip`).  cam=camera dict -> seats
            whose head is off-frame / behind the camera are culled (big saving in close shots).  ~38 items each
            (39 seats -> ~1480 items unculled).
    mourner_poses(t=0.0, skip=None, styles=None, face='sad') -> [(style, pose)]   the same, unbuilt (tweak them:
            e.g. heads turning toward Milo: pose['head_yaw'] = ...).
    mourner_styles() -> [style]          'mourner*' styles from toon.TOON_STYLES when they exist, else funeral-
            dressed copies of p1-p8 (dark suits/dresses; dicts, accepted by toon.avatar_items).  Switch = automatic.
    milo_pose(extra=None) -> pose        Milo seated in the hero seat (toon.sit at CHURCH['milo_seat'], yaw 180).
    casket_items(pos=CHURCH['casket'], rot=(0,0,0), lid=0.0, spray=True) -> [items]   pos = BOTTOM CENTRE;
            local frame: long axis = X (6.5 long), 2.5 wide (Z), 2.1 tall closed; lid 0..1 opens (hinge on the
            -Z edge, 95 deg) showing the cream satin lining.  Flower spray rides on the lid.  ~17 items.
    casket_center(pos, rot) -> xyz       body centre (spin a flying casket about this: see recipes).
    stained_glass(broken=0.0, big=True) -> [items]   the altar window (big) in place.  broken 0..1: a jagged
            hole grows from CHURCH['window_hole'] (k 0.35 = casket-sized hole, 1 = only the rim left).
    shards(t, origin=CHURCH['window_hole'], dir=(0,0.25,-1), n=40, speed=14.0, seed=3, ground=None) -> [items]
            flat coloured glass triangles bursting from origin along dir (+spread), spinning, gravity; t = seconds
            since the break (t<0 -> []).  ground=y: shards stop and lie flat at that height.  Deterministic.
    doors_items(open=0.0, t_kick=None, where='in') -> [items]   the double doors in the back wall; open 0..1
            swings both leaves INTO the church (0..100 deg).  t_kick = seconds since the kick -> wood splinters
            fly in from the seam (None = none).  door_kick(t) -> open value for a hard kick (overshoot + bounce).
    church_exterior_items(t=0.0, doors=0.0, van=True, t_kick=None) -> [items]   cached outside + doors + parked
            SWAT van (van=False: draw your own, e.g. van_tumble).  Exterior ground y = -1.0.  ~550 items (+ van).
    van_tumble(k) -> (pos, rot)          the van blown away from the church: k 0..1 arcs from EXT['van'] up over
            the treeline (end-over-end, 2 turns), lands beyond EXT['van_land'].  props_ss.prop('van', pos=, rot=).
    church_look(where='in', glass=1.0, center=None, radius=22, strength=None) -> look dict (sky/light/post/
            shadows[/fog]).  'in' = warm dim interior, key light streaming from the window (+ coloured shafts are
            geometry, in church_items); glass 0..1 scales the colour cast.  'out' = world.look('day').
    CHURCH, EXT                          landmarks (world xyz), see below
    CAMS                                 nave_wide, milo_close, milo_medium, altar, doors, exterior_wide, van_close,
                                         facade

LAYOUT (Y up, floor y 0, one building; avatar 5.3 tall; mourners face -Z = toward the altar, yaw 180)
    Nave inner walls x = +-13, altar (window) wall z = -32, door wall z = +16; walls 14 tall, ridge y 24.
    Chancel platform z -32..-20 (top y 0.9, two steps to z -18.8).  Casket on the draped bier at z -24.
    Window: lancet 9 wide, glass y 6..20.5, glass plane z -32.3.  Side lancets on both side walls.
    Pews: 5 rows (seat z -14, -10.9, -7.8, -4.7, -1.6), banks x 2.2..10.2 (right) and -10.2..-2.2 (left), 4 seats each,
    red carpet aisle x -1.4..1.4.  Open floor z 0..16 behind the pews (SWAT entry).  Pillars x +-11.3.
    Milo = right bank, MIDDLE row, AISLE seat: CHURCH['milo_seat'] = (3.1, 1.45, -7.8).
    Doors: opening x -3..3, y 0..8 (+ arched wooden tympanum to y ~12.2), leaves in the wall at z 16.4.
    Outside: facade z 16.8 facing +Z, 4 steps down to the path (ground y -1.0), road along X at z 26..34,
    grass verge, conifer treeline z 40..66 (tops y 9..17), hills far behind.

RECIPES
    Seated Milo:   toon.avatar_items('milo', milo_pose({'face': 'eyes_shut'}))   (= toon.sit(...) at the seat)
    Mourners:      church_mourners(t, cam=cam)   (+ church_items(t)); frame = {'cam': cam, 'items': ...,
                   **church_look('in', center=CHURCH['milo_seat'])}
    Casket launch: church_items(t, broken=k, casket=False) + casket_items(pos, rot=(90, -35, 0)) (yaw 90 = long axis
                   along the flight, nose up); spin about
                   casket_center: build at pos, the origin is the bottom centre (lift pos by 1.05 when tumbling
                   if you want it to spin about its middle: pos_y = c_y - 1.05).  The hole is CHURCH['window_hole']
                   (path from CHURCH['casket'] up to it ~0.3 s).  At impact: broken 0 -> 0.45 over 2 frames +
                   shards(t - t_hit, CHURCH['window_hole'], dir=(0, 0.3, -1)) (they fly OUT, away from the camera
                   in the altar cam) and shards(..., dir=(0, 0.2, 1), n=16, speed=6, seed=9, ground=0.95) for the
                   few falling inward onto the chancel.
    Doors kicked:  church_items(t, doors=door_kick(t - t_kick), door_t=t - t_kick) + church_exterior_items(t,
                   doors=None) for the street seen through the doorway; SWAT spots CHURCH['swat'] (yaw 180).
    Van blown:     pos, rot = van_tumble(k); church_exterior_items(t, van=False) + props_ss.prop('van', pos=pos, rot=rot);
                   CAMS['exterior_wide'] keeps the whole arc above y 1080.
    Looks:         interior church_look('in', ...); exterior church_look('out', center=EXT['van']).
KNOWN CAVEATS
    Walls/roof never cast shadows (cast False) so the window key light reaches the nave.  The glass is emissive;
    it reads bright even from outside.  Mourners in nave_wide: 39 x ~38 = ~1480 items (frame ~2000 items,
    0.46 s at 1080x1920) - pass cam= to cull.  Exterior + interior can be drawn together (same coordinates), e.g.
    the doorway view; the exterior rear wall has an open window hole (sky shows through unless church_items is
    drawn too).  altar cam: the casket lid top sits at y ~1250 (caption band) so window + casket both fit; the
    casket rises out of it.  exterior_wide is a far wide (van ~70 px) so the whole van_tumble arc stays above
    y 1080; use van_close for the van before the blast.  Lookdev: tests/church/lookdev.py -> views.png.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m, project
import toon

I4 = np.eye(4)
SEED = 777

# ---------------------------------------------------------------- dimensions
XW = 13.0            # inner side walls at x = +-XW
Z_ALT = -32.0        # altar (window) wall inner face
Z_DOOR = 16.0        # door wall inner face
WALL_T = 0.8
WALL_H = 14.0
RIDGE = 24.0
CH_Z = -20.0         # chancel front edge
CH_Y = 0.9           # chancel top
SEAT_Y = 1.45
ROWS_Z = (-14.0, -10.9, -7.8, -4.7, -1.6)
SEAT_X = (3.1, 4.95, 6.8, 8.65)
PEW_X0, PEW_X1 = 2.2, 10.2
PILLAR_X = 11.3
PILLAR_Z = (-26.0, -18.0, -10.0, -2.0, 6.0, 13.6)
WIN_W, WIN_HS, WIN_Y0, WIN_Z = 9.0, 6.7, 6.0, Z_ALT - 0.3
DOOR_W, DOOR_H, DOOR_Z = 6.0, 8.0, Z_DOOR + 0.4
GY = -1.0            # exterior ground
Z_FACADE = Z_DOOR + WALL_T
ROAD_Z0, ROAD_Z1 = 26.0, 34.0

# ---------------------------------------------------------------- palette
STONE = (196, 184, 166)
STONE_L = (220, 210, 192)
STONE_D = (150, 138, 124)
WOOD = (150, 92, 54)
WOOD_D = (104, 62, 38)
WOOD_L = (178, 116, 70)
BEAM = (92, 58, 38)
RED = (176, 32, 40)
GOLD = (236, 186, 70)
GOLD_D = (190, 140, 40)
BRASS = (226, 178, 72)
CLOTH = (244, 240, 228)
BURG = (120, 26, 42)
LEAD = (44, 38, 46)
CASKET = (128, 64, 40)
CASKET_D = (96, 46, 30)
SATIN = (246, 238, 224)
GLASS = [(40, 90, 220), (24, 60, 170), (220, 40, 56), (150, 30, 140), (255, 196, 40), (250, 130, 30),
         (40, 170, 90), (30, 170, 190), (245, 240, 220), (110, 60, 200)]
FLOWERS = [(250, 250, 244), (255, 182, 200), (226, 40, 64), (255, 214, 70), (250, 250, 244), (190, 120, 220)]
LEAF = [(60, 140, 70), (80, 160, 80), (50, 120, 66)]
PINE = [(40, 110, 70), (52, 128, 74), (34, 96, 66), (62, 140, 84)]
GRASS = (110, 176, 84)

_TEX = {}
_C = {}


def _rng(*ids):
    return np.random.default_rng([SEED] + [int(i) & 0x7fffffff for i in ids])


def _sh(c, k):
    return tuple(int(max(0, min(255, v * k))) for v in c)


def _mix(a, b, k):
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def _font(size):
    for p in ('/usr/share/fonts/opentype/inter/InterDisplay-Black.otf',
              '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        try:
            return ImageFont.truetype(p, int(size))
        except OSError:
            continue
    return ImageFont.load_default()


# ---------------------------------------------------------------- item helpers
def _box(out, M, size, pos, color, rot=(0, 0, 0), **kw):
    it = {'kind': 'box', 'size': tuple(float(s) for s in size), 'm': M @ mat_trs(pos, rot),
          'color': tuple(int(c) for c in color), 'bevel': False}
    it.update(kw)
    out.append(it)
    return it


def _tbox(out, M, size, pos, color, faces, key, rot=(0, 0, 0), **kw):
    clear = _tex('clear', lambda: Image.new('RGBA', (2, 2), (0, 0, 0, 0)))
    tex = {f: faces.get(f, clear) for f in ('front', 'back', 'left', 'right', 'top', 'bottom')}
    return _box(out, M, size, pos, color, rot, tex=tex, tex_key=key, **kw)


def _cyl(out, M, r, h, pos, color, rot=(0, 0, 0), seg=8, **kw):
    it = {'kind': 'cyl', 'radius': float(r), 'height': float(h), 'segments': int(seg), 'm': M @ mat_trs(pos, rot),
          'color': tuple(color)}
    it.update(kw)
    out.append(it)
    return it


def _cone(out, M, r, h, pos, color, rot=(0, 0, 0), seg=8, **kw):
    it = {'kind': 'cone', 'radius': float(r), 'height': float(h), 'segments': int(seg),
          'm': M @ mat_trs(pos, rot), 'color': tuple(color)}
    it.update(kw)
    out.append(it)
    return it


def _quad(out, M, size, pos, img, key, rot=(0, 0, 0), **kw):
    it = {'kind': 'quad', 'size': tuple(float(s) for s in size), 'img': img, 'tex_key': key,
          'm': M @ mat_trs(pos, rot), 'cast': False}
    it.update(kw)
    out.append(it)
    return it


def _mesh(out, geo, M, color, **kw):
    key, V, F = geo
    it = {'kind': 'mesh', 'verts': V, 'faces': F, 'mesh_key': ('church',) + tuple(key if isinstance(key, tuple)
                                                                                 else (key,)),
          'm': M, 'color': tuple(int(c) for c in color)}
    it.update(kw)
    out.append(it)
    return it


def _align_y(d):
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


def _bseg(out, a, b, w, color, d=None, **kw):
    """Square beam w x L x (d or w) from a to b (world)."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    L = float(np.linalg.norm(b - a))
    it = {'kind': 'box', 'size': (float(w), L, float(d if d is not None else w)), 'bevel': False,
          'color': tuple(color), 'm': trans(*((a + b) / 2)) @ _align_y(b - a)}
    it.update(kw)
    out.append(it)
    return it


# ---------------------------------------------------------------- mesh geometry
_GEO = {}


def _orient(key, V, F):
    V = np.asarray(V, float)
    c = V.mean(axis=0)
    out = []
    for f in F:
        P = V[f]
        n = np.zeros(3)
        for k in range(1, len(f) - 1):
            n += np.cross(P[k] - P[0], P[k + 1] - P[0])
        if np.dot(n, P.mean(axis=0) - c) < 0:
            f = f[::-1]
        out.append(list(f))
    return (key, V, out)


def _geo(key, fn, orient=True):
    if key not in _GEO:
        V, F = fn()
        _GEO[key] = _orient(key, V, F) if orient else (key, np.asarray(V, float), [list(f) for f in F])
    return _GEO[key]


def _extrude(poly, d, axis='z'):
    """Convex 2D polygon (a, b) extruded by d. axis 'z': (a,b)->(x,y), depth along z; axis 'x': (a,b)->(z,y)."""
    n = len(poly)
    V = []
    for s in (-0.5, 0.5):
        for a, b in poly:
            V.append((a, b, s * d) if axis == 'z' else (s * d, b, a))
    F = [list(range(n)), list(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        F.append([i, j, n + j, n + i])
    return V, F


def _chamf_ring(y, hx, hz, c, cx=0.0, cz=0.0):
    return [(cx + hx - c, y, cz + hz), (cx + hx, y, cz + hz - c), (cx + hx, y, cz - hz + c), (cx + hx - c, y, cz - hz),
            (cx - hx + c, y, cz - hz), (cx - hx, y, cz - hz + c), (cx - hx, y, cz + hz - c), (cx - hx + c, y, cz + hz)]


def _ngon_ring(y, r, n, rz=None, rot=0.0):
    rz = r if rz is None else rz
    return [(r * math.cos(rot + 2 * math.pi * i / n), y, rz * math.sin(rot + 2 * math.pi * i / n)) for i in range(n)]


def _loft(rings, caps=(True, True)):
    n = len(rings[0])
    V = [v for r in rings for v in r]
    F = []
    for j in range(len(rings) - 1):
        for i in range(n):
            F.append([j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i])
    if caps[0]:
        F.append(list(range(n)))
    if caps[1]:
        F.append([(len(rings) - 1) * n + i for i in range(n)])
    return V, F


def _ico_geo():
    def f():
        t = (1 + 5 ** 0.5) / 2
        v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
             (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
        v = [tuple(np.array(p) / np.linalg.norm(p)) for p in v]
        fc = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2],
              [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11],
              [6, 2, 10], [8, 6, 7], [9, 8, 1]]
        return v, fc
    return _geo('ico', f)


def _blob(out, pos, r, color, sq=(1, 1, 1), M=I4, **kw):
    return _mesh(out, _ico_geo(), M @ trans(*pos) @ scale_m(r * sq[0], r * sq[1], r * sq[2]), color, **kw)


def _tri_geo(i):
    """Flat glass / wood shard triangle (3 variants), ~1 unit, a little thickness so it reads edge-on."""
    def f():
        r = _rng(91, i)
        a = [(-0.5, -0.4), (0.5 + r.uniform(-.1, .2), -0.35 + r.uniform(-.1, .1)), (r.uniform(-.3, .3), 0.6)]
        return _extrude(a, 0.05)
    return _geo(('tri', i), f)


# ---------------------------------------------------------------- outlines
def _arch(w, hs, rr=1.0, n=7, cx=0.0, y0=0.0):
    """Pointed (two-centred) arch outline, CCW: bottom-left, bottom-right, springlines, apex. rr = R / w."""
    R = rr * w
    ox = w / 2 - R                        # right arc centre x (left arc mirrored)
    amax = math.acos(-ox / R)             # angle where the right arc reaches x = 0
    pts = [(cx - w / 2, y0), (cx + w / 2, y0)]
    for i in range(n + 1):
        a = amax * i / n
        pts.append((cx + ox + R * math.cos(a), y0 + hs + R * math.sin(a)))
    for i in range(n - 1, -1, -1):
        a = amax * i / n
        pts.append((cx - ox - R * math.cos(a), y0 + hs + R * math.sin(a)))
    # drop duplicate apex
    out = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > 1e-6:
            out.append(p)
    if math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 1e-6:
        out.pop()
    return out


def _arch_top(w, hs, rr):
    R = rr * w
    ox = w / 2 - R
    return hs + math.sqrt(R * R - ox * ox)


def _circle(r, n=16, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _inside(poly, x, y):
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        if (bx - ax) * (y - ay) - (by - ay) * (x - ax) < -1e-9:
            return False
    return True


def _offset(poly, d):
    """Offset a convex CCW polygon outward by d (miter)."""
    n = len(poly)
    P = np.array(poly, float)
    out = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        e1 = (b - a) / (np.linalg.norm(b - a) + 1e-12)
        e2 = (c - b) / (np.linalg.norm(c - b) + 1e-12)
        n1 = np.array([e1[1], -e1[0]])
        n2 = np.array([e2[1], -e2[0]])
        m = n1 + n2
        m /= (np.linalg.norm(m) + 1e-12)
        k = d / max(0.3, float(np.dot(m, n1)))
        out.append(tuple(b + m * k))
    return out


def _ring_frame(poly, w, depth, z0=0.0, recess=0.0):
    """Moulded frame around a convex hole: front face ring (outward w) + inner reveal going back by depth."""
    outer = _offset(poly, w)
    n = len(poly)
    V = [(x, y, z0) for x, y in poly] + [(x, y, z0) for x, y in outer] + [(x, y, z0 - depth) for x, y in poly]
    F = []
    for i in range(n):
        j = (i + 1) % n
        F.append([i, j, n + j, n + i][::-1])            # front ring faces +Z
        F.append([2 * n + i, 2 * n + j, j, i][::-1])    # reveal faces inward
    return V, F


# ---------------------------------------------------------------- textures
def _tex(key, fn):
    if key not in _TEX:
        _TEX[key] = fn()
    return _TEX[key]


def _stone_img(W, H, ppu, seed, base=STONE, holes=(), shape=None, course=1.0):
    """Ashlar stone blocks W x H units, bevel-shaded block edges. holes: polygons (units, y up from bottom) cut out
    (alpha 0); shape: polygon of the wall outline (outside -> alpha 0)."""
    pw, ph = int(W * ppu), int(H * ppu)
    im = Image.new('RGBA', (pw, ph), _sh(base, 0.8) + (255,))
    d = ImageDraw.Draw(im)
    rng = _rng(seed, 1)
    g = max(1, int(ppu * 0.07))
    y = 0.0
    row = 0
    while y < H:
        rh = course * float(rng.uniform(0.85, 1.15))
        x = -float(rng.uniform(0, 1.5))
        while x < W:
            bw = float(rng.uniform(1.3, 2.6)) * course
            k = float(rng.uniform(0.9, 1.08))
            c = _sh(_mix(base, (214, 196, 170), float(rng.uniform(0, 0.4))), k)
            x0, x1 = x * ppu + g, (x + bw) * ppu - g
            y0, y1 = ph - (y + rh) * ppu + g, ph - y * ppu - g
            d.rectangle([x0, y0, x1, y1], fill=c + (255,))
            e = max(1, int(ppu * 0.09))
            d.rectangle([x0, y0, x1, y0 + e], fill=_sh(c, 1.1) + (255,))
            d.rectangle([x0, y1 - e, x1, y1], fill=_sh(c, 0.86) + (255,))
            d.rectangle([x1 - e, y0, x1, y1], fill=_sh(c, 0.9) + (255,))
            x += bw
        y += rh
        row += 1
    if holes or shape:
        mask = Image.new('L', (pw, ph), 255 if shape is None else 0)
        md = ImageDraw.Draw(mask)
        tp = lambda P: [(px * ppu, ph - py * ppu) for px, py in P]
        if shape is not None:
            md.polygon(tp(shape), fill=255)
        for h in holes:
            md.polygon(tp(h), fill=0)
        im.putalpha(mask)
    return im


def _tiles_img():
    def f():
        W, L, ppu = 26, 48, 12
        im = Image.new('RGBA', (W * ppu, L * ppu), (120, 110, 100, 255))
        d = ImageDraw.Draw(im)
        rng = _rng(5, 5)
        s = 2
        for i in range(W // s):
            for j in range(L // s):
                base = (214, 200, 178) if (i + j) % 2 == 0 else (168, 150, 134)
                c = _sh(base, float(rng.uniform(0.93, 1.05)))
                x0, y0 = i * s * ppu + 1, j * s * ppu + 1
                x1, y1 = (i + 1) * s * ppu - 2, (j + 1) * s * ppu - 2
                d.rectangle([x0, y0, x1, y1], fill=c + (255,))
                d.line([x0, y0, x1, y0], fill=_sh(c, 1.08) + (255,), width=2)
        return im
    return _tex('tiles', f)


def _planks_img(W, H, ppu, seed, base=WOOD, vertical=True, pw_u=0.7):
    def f():
        pw, ph = int(W * ppu), int(H * ppu)
        im = Image.new('RGBA', (pw, ph), _sh(base, 0.6) + (255,))
        d = ImageDraw.Draw(im)
        rng = _rng(seed, 2)
        span = W if vertical else H
        n = max(1, int(round(span / pw_u)))
        for i in range(n):
            c = _sh(base, float(rng.uniform(0.86, 1.1)))
            if vertical:
                x0, x1 = i * pw / n + 1, (i + 1) * pw / n - 1
                d.rectangle([x0, 0, x1, ph], fill=c + (255,))
                d.line([x0, 0, x0, ph], fill=_sh(c, 1.12) + (255,), width=max(1, int(ppu * 0.06)))
            else:
                y0, y1 = i * ph / n + 1, (i + 1) * ph / n - 1
                d.rectangle([0, y0, pw, y1], fill=c + (255,))
                d.line([0, y0, pw, y0], fill=_sh(c, 1.12) + (255,), width=max(1, int(ppu * 0.06)))
                x = float(rng.uniform(0, 6)) * ppu
                while x < pw:
                    d.line([x, y0, x, y1], fill=_sh(c, 0.7) + (255,), width=1)
                    x += float(rng.uniform(5, 9)) * ppu
        return im
    return _tex(('planks', W, H, ppu, seed, base, vertical), f)


def _carpet_img():
    def f():
        im = Image.new('RGBA', (64, 640), RED + (255,))
        d = ImageDraw.Draw(im)
        d.rectangle([4, 0, 8, 640], fill=GOLD + (255,))
        d.rectangle([55, 0, 59, 640], fill=GOLD + (255,))
        for y in range(0, 640, 32):
            d.polygon([(32, y + 6), (40, y + 16), (32, y + 26), (24, y + 16)], fill=_sh(RED, 0.8) + (255,))
        return im
    return _tex('carpet', f)


def _altar_front():
    def f():
        im = Image.new('RGBA', (256, 128), CLOTH + (255,))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 256, 14], fill=GOLD + (255,))
        d.rectangle([108, 30, 148, 120], fill=(130, 30, 50, 255))
        d.rectangle([124, 38, 132, 112], fill=GOLD + (255,))
        d.rectangle([110, 56, 146, 64], fill=GOLD + (255,))
        for x in range(0, 256, 16):
            d.polygon([(x, 14), (x + 16, 14), (x + 8, 24)], fill=GOLD + (255,))
        return im
    return _tex('altar_front', f)


def _portrait():
    def f():
        S = 160
        im = Image.new('RGBA', (S, 200), (60, 40, 30, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([10, 10, S - 10, 190], fill=(232, 222, 196, 255))
        d.rectangle([18, 18, S - 18, 182], fill=(150, 186, 210, 255))
        d.polygon([(30, 182), (S - 30, 182), (S - 40, 130), (40, 130)], fill=(60, 64, 84, 255))
        d.polygon([(70, 130), (90, 130), (80, 160)], fill=(240, 240, 240, 255))
        d.rectangle([70, 108, 90, 134], fill=(230, 190, 160, 255))
        d.polygon([(52, 70), (108, 70), (112, 96), (98, 118), (62, 118), (48, 96)], fill=(236, 198, 166, 255))
        d.polygon([(48, 78), (60, 56), (100, 54), (112, 78), (104, 66), (56, 66)], fill=(214, 214, 220, 255))
        d.rectangle([64, 84, 72, 90], fill=(40, 30, 30, 255))
        d.rectangle([88, 84, 96, 90], fill=(40, 30, 30, 255))
        d.line([(66, 104), (80, 109), (94, 104)], fill=(120, 60, 50, 255), width=3)
        d.rectangle([60, 77, 74, 80], fill=(120, 120, 130, 255))
        d.rectangle([86, 77, 100, 80], fill=(120, 120, 130, 255))
        return im
    return _tex('portrait', f)


def _floor_light():
    """Soft coloured blotches (additive) where the window light lands."""
    def f():
        W, H = 256, 384
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        rng = _rng(8, 8)
        for i in range(60):
            c = GLASS[int(rng.integers(0, len(GLASS)))]
            x, y = float(rng.uniform(20, W - 20)), float(rng.uniform(20, H - 20))
            r = float(rng.uniform(14, 34))
            pts = [(x + r * math.cos(a) * rng.uniform(.7, 1.2), y + r * math.sin(a) * rng.uniform(.7, 1.2))
                   for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)]
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(lay).polygon(pts, fill=c + (110,))
            im = Image.alpha_composite(im, lay)
        # fade the edges
        a = np.array(im)
        yy, xx = np.mgrid[0:H, 0:W]
        fx = np.clip(np.minimum(xx, W - 1 - xx) / 50.0, 0, 1)
        fy = np.clip(np.minimum(yy, H - 1 - yy) / 70.0, 0, 1)
        a[..., 3] = (a[..., 3] * fx * fy).astype(np.uint8)
        return Image.fromarray(a)
    return _tex('floorlight', f)


def _glow_img():
    def f():
        S = 64
        yy, xx = np.mgrid[0:S, 0:S]
        r = np.hypot(xx - S / 2 + .5, yy - S / 2 + .5) / (S / 2)
        a = np.clip(1 - r, 0, 1) ** 2
        arr = np.zeros((S, S, 4), np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = 255, 200, 110
        arr[..., 3] = (a * 255).astype(np.uint8)
        return Image.fromarray(arr)
    return _tex('glow', f)


def _slate_img():
    def f():
        W, H = 128, 512
        im = Image.new('RGBA', (W, H), (70, 74, 92, 255))
        d = ImageDraw.Draw(im)
        rng = _rng(4, 4)
        for j in range(0, H, 16):
            off = 0 if (j // 16) % 2 else 10
            for i in range(-off, W, 20):
                c = _sh((86, 92, 112), float(rng.uniform(0.85, 1.1)))
                d.rectangle([i + 1, j + 1, i + 19, j + 15], fill=c + (255,))
                d.line([i + 1, j + 15, i + 19, j + 15], fill=(50, 52, 66, 255), width=2)
        return im
    return _tex('slate', f)


def _sign_img():
    def f():
        im = Image.new('RGBA', (420, 240), (40, 50, 80, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([8, 8, 412, 232], outline=(236, 200, 90, 255), width=6)
        d.text((210, 56), 'ST. AGATHA', font=_font(46), fill=(245, 240, 225, 255), anchor='mm')
        d.text((210, 122), 'FUNERAL TODAY', font=_font(38), fill=(245, 240, 225, 255), anchor='mm')
        d.text((210, 178), 'PLEASE BE QUIET', font=_font(30), fill=(236, 200, 90, 255), anchor='mm')
        return im
    return _tex('sign', f)


def _belfry_img():
    def f():
        im = _stone_img(5, 7, 24, 61).copy()
        d = ImageDraw.Draw(im)
        ppu = 24
        ap = _arch(2.4, 2.2, 0.75, 5, cx=2.5, y0=1.6)
        d.polygon([(x * ppu, (7 - y) * ppu) for x, y in ap], fill=(26, 24, 30, 255))
        d.rectangle([0, int(5.4 * ppu), 5 * ppu, int(5.7 * ppu)], fill=STONE_L + (255,))
        return im
    return _tex('belfry', f)


# ---------------------------------------------------------------- stained glass
def _glass_tris(name, poly, step, seed):
    """Delaunay triangles of a convex outline: (P Nx2, tris Mx3, centroid Mx2, edge flag M)."""
    key = ('gtris', name)
    if key in _TEX:
        return _TEX[key]
    from scipy.spatial import Delaunay
    rng = _rng(seed, 11)
    P = np.array(poly, float)
    pts = []
    for i in range(len(P)):
        a, b = P[i], P[(i + 1) % len(P)]
        L = np.linalg.norm(b - a)
        m = max(1, int(round(L / step)))
        for k in range(m):
            pts.append(a + (b - a) * k / m)
    xs, ys = P[:, 0], P[:, 1]
    for y in np.arange(ys.min() + step * 0.6, ys.max(), step * 0.86):
        for x in np.arange(xs.min() + step * 0.5, xs.max(), step):
            q = np.array([x + (step * 0.5 if int(round(y / step)) % 2 else 0), y]) + rng.uniform(-.28, .28, 2) * step
            if _inside(poly, q[0], q[1]) and min(np.linalg.norm(q - p) for p in pts[:len(P) * 50]) > step * 0.45:
                pts.append(q)
    pts = np.array(pts)
    tri = Delaunay(pts).simplices
    cen = pts[tri].mean(axis=1)
    keep = [i for i in range(len(tri)) if _inside(poly, cen[i][0], cen[i][1])]
    tri, cen = tri[keep], cen[keep]
    nb = len(P)
    nboundary = sum(max(1, int(round(np.linalg.norm(P[(i + 1) % nb] - P[i]) / step))) for i in range(nb))
    edge = np.array([any(v < nboundary for v in t) for t in tri])
    _TEX[key] = (pts, tri, cen, edge)
    return _TEX[key]


def _big_colour(x, y, edge, r):
    """Colour index for the altar window design: border, a golden sun medallion, rays, blue field, green hills."""
    cx, cy = 0.0, WIN_HS + 2.2
    d = math.hypot(x - cx, y - cy)
    if edge:
        return 2 if r < 0.55 else (3 if r < 0.8 else 4)
    if d < 1.2:
        return 4 if r < 0.6 else 8
    if d < 2.3:
        return 5 if r < 0.6 else 4
    if d < 3.0:
        return 2 if r < 0.7 else 3
    if y < 2.6:
        return 6 if r < 0.5 else (7 if r < 0.8 else 0)
    ang = math.degrees(math.atan2(y - cy, x - cx))
    if int((ang + 360) // 30) % 2 == 0 and d < 5.0:
        return 0 if r < 0.7 else 9
    return 1 if r < 0.6 else (0 if r < 0.85 else 9)


def _small_colour(x, y, edge, r, k):
    if edge:
        return (2, 0, 3, 6)[k % 4] if r < 0.7 else 4
    pal = [(0, 1, 9), (2, 3, 4), (6, 7, 0), (5, 4, 2)][k % 4]
    return pal[0] if r < 0.5 else (pal[1] if r < 0.85 else pal[2])


def _window(out, M, name, poly, step, seed, colour_fn, broken=0.0, hole=(0.0, 0.0), hole_r=5.0, emit=0.62,
            frame_w=0.55, depth=0.9, mullions=()):
    """Faceted stained glass in local XY (faces +Z) at M: one mesh per colour + dark lead backing + stone frame."""
    pts, tri, cen, edge = _glass_tris(name, poly, step, seed)
    rng = _rng(seed, 12)
    rv = rng.uniform(0, 1, len(tri))
    jag = rng.uniform(0.55, 1.25, len(tri))
    bq = int(round(max(0.0, min(1.0, broken)) * 20))
    R = bq / 20.0 * hole_r
    alive = np.ones(len(tri), bool)
    if bq > 0:
        dd = np.hypot(cen[:, 0] - hole[0], (cen[:, 1] - hole[1]) * 0.85)
        alive = dd > R * jag
    zj = rng.uniform(-0.05, 0.05, len(pts))
    groups = {}
    for i in np.nonzero(alive)[0]:
        ci = colour_fn(cen[i][0], cen[i][1], bool(edge[i]), float(rv[i]))
        groups.setdefault(ci, []).append(i)
    for ci, idx in sorted(groups.items()):
        def f(idx=idx):
            V, F = [], []
            for i in idx:
                c = cen[i]
                base = len(V)
                for v in tri[i]:
                    p = c + (pts[v] - c) * 0.86
                    V.append((p[0], p[1], 0.04 + zj[v]))
                F.append([base, base + 1, base + 2])
            return V, F
        key = ('glass', name, bq, ci)
        if key not in _GEO:
            V, F = f()
            _GEO[key] = (key, np.array(V, float), [ff if _ccw(V, ff) else ff[::-1] for ff in F])
        col = _sh(GLASS[ci], 1.0)
        _mesh(out, _GEO[key], M, col, emit=emit, cast=False)
    # lead backing (unshrunk triangles), slightly behind
    keyb = ('lead', name, bq)
    if keyb not in _GEO:
        V, F = [], []
        for i in np.nonzero(alive)[0]:
            base = len(V)
            for v in tri[i]:
                V.append((pts[v][0], pts[v][1], -0.02))
            F.append([base, base + 1, base + 2])
        if not V:
            V, F = [(0, 0, 0), (0.001, 0, 0), (0, 0.001, 0)], [[0, 1, 2]]
        _GEO[keyb] = (keyb, np.array(V, float), [ff if _ccw(V, ff) else ff[::-1] for ff in F])
    _mesh(out, _GEO[keyb], M, LEAD, cast=False)
    # stone frame + reveal
    _mesh(out, _geo(('wframe', name), lambda: _ring_frame(poly, frame_w, depth, z0=0.35), False), M, STONE_L,
          cast=False)
    ys = [p[1] for p in poly]
    sill_w = max(p[0] for p in poly) - min(p[0] for p in poly) + 2 * frame_w + 0.4
    _box(out, M, (sill_w, 0.3, 0.9), (0, min(ys) - 0.15, 0.45), STONE_L, cast=False)
    for mx in mullions:                   # stone mullions (break off above the hole)
        top = WIN_HS + 0.3
        if bq > 0:
            lo = hole[1] - R * 0.8
            if abs(mx - hole[0]) < R * 0.9:
                top = min(top, max(0.0, lo))
        if top > 0.2:
            _box(out, M, (0.28, top, 0.34), (mx, top / 2, 0.12), STONE_L, cast=False)
    return out


def _ccw(V, f):
    a, b, c = (np.array(V[i], float) for i in f)
    return float(np.cross(b - a, c - a)[2]) >= 0


WIN_POLY = _arch(WIN_W, WIN_HS, 1.0, 8)
WIN_M = trans(0.0, WIN_Y0, WIN_Z)
WIN_HOLE_L = (0.0, WIN_HS - 0.4)                 # hole centre in window-local coords
SIDE_POLY = _arch(2.4, 4.2, 0.85, 4)
SIDE_Z = (-22.0, -14.0, -6.0, 2.0, 10.0)
SIDE_Y0 = 4.4
ROSE_POLY = _circle(2.3, 14)
ROSE_Y = 19.4


def stained_glass(broken=0.0, big=True):
    """The altar window in place (world). broken 0..1 opens a jagged hole at CHURCH['window_hole']."""
    out = []
    _window(out, WIN_M, 'big', WIN_POLY, 0.95, 21, _big_colour, broken=broken, hole=WIN_HOLE_L, hole_r=6.0,
            mullions=(-1.5, 1.5))
    return out


def shards(t, origin=None, dir=(0.0, 0.25, -1.0), n=40, speed=14.0, seed=3, ground=None, spread=0.45, size=1.0,
           grav=22.0):
    """Flat coloured glass triangles bursting from origin along dir; t = seconds since the break."""
    if t < 0:
        return []
    o = np.asarray(origin if origin is not None else CHURCH['window_hole'], float)
    d = np.asarray(dir, float)
    d = d / (np.linalg.norm(d) + 1e-9)
    u = np.cross(d, [0, 1, 0])
    if np.linalg.norm(u) < 1e-3:
        u = np.array([1.0, 0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(u, d)
    out = []
    for i in range(n):
        r = _rng(seed, 300 + i)
        sp = speed * float(r.uniform(0.55, 1.3))
        vel = d * sp + (u * float(r.normal()) + v * float(r.normal())) * sp * spread
        p0 = o + (u * float(r.uniform(-1.5, 1.5)) + v * float(r.uniform(-1.5, 1.5)))
        tt = float(t)
        p = p0 + vel * tt + np.array([0, -0.5 * grav * tt * tt, 0])
        spin = r.uniform(-900, 900, 3)
        ang = spin * tt
        landed = False
        if ground is not None and p[1] < ground:
            # time of landing
            a, b, c = -0.5 * grav, vel[1], p0[1] - ground
            disc = b * b - 4 * a * c
            tl = (-b - math.sqrt(max(0.0, disc))) / (2 * a) if disc >= 0 else tt
            tl = max(0.0, min(tt, tl))
            p = p0 + vel * tl + np.array([0, -0.5 * grav * tl * tl, 0])
            p[1] = ground + 0.03
            landed = True
        s = size * float(r.uniform(0.35, 1.0))
        if landed:
            R = rot_y(float(r.uniform(0, 360))) @ rot_x(90)
        else:
            R = rot_y(ang[0]) @ rot_x(ang[1]) @ rot_z(ang[2])
        col = GLASS[int(r.integers(0, len(GLASS)))]
        _mesh(out, _tri_geo(i % 3), trans(*p) @ R @ scale_m(s, s, s), col, emit=0.55)
    return out


# ---------------------------------------------------------------- furniture
def _pew_end_geo():
    prof = [(-0.75, 0.0), (0.8, 0.0), (0.8, 3.05), (0.6, 3.35), (0.2, 3.3), (-0.55, 2.0), (-0.75, 1.6)]
    return _geo('pew_end', lambda: _extrude(prof, 0.2, axis='x'))


def _pew(out, x0, x1, z):
    """Pew for people sitting at seat z facing -Z. Seat top y SEAT_Y, backrest behind (+Z)."""
    L = x1 - x0
    cx = (x0 + x1) / 2
    _box(out, I4, (L, 0.16, 1.25), (cx, SEAT_Y - 0.08, z - 0.1), WOOD_L)
    _box(out, I4, (L, 0.1, 0.9), (cx, SEAT_Y - 0.5, z + 0.1), WOOD_D)                  # stretcher
    _box(out, I4, (L, 1.55, 0.16), (cx, SEAT_Y + 0.85, z + 0.62), WOOD, rot=(0, 8, 0))
    _box(out, I4, (L + 0.1, 0.14, 0.36), (cx, SEAT_Y + 1.66, z + 0.76), WOOD_L)        # top rail
    _box(out, I4, (L, 0.1, 0.34), (cx, SEAT_Y + 0.75, z + 0.88), WOOD_D)               # hymnal shelf (row behind)
    for x in (x0, x1):
        _mesh(out, _pew_end_geo(), trans(x, 0, z), WOOD_D)


def _candle_stand(out, x, z, y0=0.0, h=3.6):
    _cone(out, I4, 0.55, 0.5, (x, y0 + 0.25, z), BRASS, seg=6)
    _cyl(out, I4, 0.09, h, (x, y0 + h / 2, z), BRASS, seg=6)
    _cyl(out, I4, 0.32, 0.1, (x, y0 + h, z), BRASS, seg=6)
    _cyl(out, I4, 0.14, 1.0, (x, y0 + h + 0.55, z), (250, 246, 230), seg=6)
    return (x, y0 + h + 1.18, z)


def _bouquet(out, M, r=1.0, seed=0, flat=False):
    rng = _rng(31, seed)
    for i in range(3):
        a = 2 * math.pi * i / 3 + float(rng.uniform(-.3, .3))
        _blob(out, (0.6 * r * math.cos(a), 0.15 * r, 0.6 * r * math.sin(a)), 0.55 * r, LEAF[i % 3], (1.3, 0.5, 1.0),
              M=M @ rot_y(float(rng.uniform(0, 90))))
    n = 7
    for i in range(n):
        a = 2 * math.pi * i / n + float(rng.uniform(-.2, .2))
        rr = 0.5 * r * float(rng.uniform(0.3, 1.0)) if i else 0.0
        _blob(out, (rr * math.cos(a), (0.45 if i else 0.75) * r * (0.6 if flat else 1.0), rr * math.sin(a)),
              0.3 * r * float(rng.uniform(0.85, 1.15)), FLOWERS[int(rng.integers(0, len(FLOWERS)))], M=M)


def _flower_stand(out, x, z, y0, seed):
    _cyl(out, I4, 0.3, 2.2, (x, y0 + 1.1, z), STONE_L, seg=6)
    _cyl(out, I4, 0.55, 0.2, (x, y0 + 0.1, z), STONE_L, seg=6)
    _cone(out, I4, 0.62, 0.8, (x, y0 + 2.5, z), GOLD_D, rot=(0, 0, 180), seg=7)
    _bouquet(out, trans(x, y0 + 2.9, z), r=1.15, seed=seed)


def _wreath(out, M):
    for i in range(12):
        a = 2 * math.pi * i / 12
        p = (1.0 * math.cos(a), 1.0 * math.sin(a), 0)
        _blob(out, p, 0.36, LEAF[i % 3], (1, 1, 0.6), M=M)
        if i % 2 == 0:
            _blob(out, (p[0] * 1.0, p[1] * 1.0, 0.25), 0.2, FLOWERS[(i // 2) % 4], M=M)
    _box(out, M, (0.5, 0.35, 0.1), (0, -1.05, 0.25), (250, 250, 250))


def _easel(out, x, z, y0, yaw, top_fn):
    M = trans(x, y0, z) @ rot_y(yaw)
    for sx in (-0.5, 0.5):
        _box(out, M, (0.12, 4.2, 0.12), (sx, 2.05, 0.0), WOOD_D, rot=(0, -8, 4 * sx * 2))
    _box(out, M, (0.12, 4.0, 0.12), (0, 1.95, -0.55), WOOD_D, rot=(0, 14, 0))
    _box(out, M, (1.4, 0.12, 0.3), (0, 2.0, 0.12), WOOD_D)
    top_fn(M @ trans(0, 3.05, 0.2))


def _truss(out, z):
    w = 0.55
    L, R, top = (-XW, WALL_H - 1.0), (XW, WALL_H - 1.0), (0.0, RIDGE - 0.6)
    _bseg(out, (L[0], L[1], z), (top[0], top[1], z), w, BEAM)
    _bseg(out, (R[0], R[1], z), (top[0], top[1], z), w, BEAM)
    yc = RIDGE - 5.0
    xc = XW * (RIDGE - 0.6 - yc) / (RIDGE - 0.6 - (WALL_H - 1.0))
    _bseg(out, (-xc, yc, z), (xc, yc, z), 0.45, BEAM)
    # arched braces: wall post -> collar (two straight segments = faceted arch)
    for s in (-1, 1):
        a = (s * (XW - 0.2), WALL_H - 3.5, z)
        m = (s * (XW - 3.2), yc - 2.6, z)
        b = (s * (xc - 1.4), yc, z)
        _bseg(out, a, m, 0.42, BEAM)
        _bseg(out, m, b, 0.42, BEAM)
        _box(out, I4, (0.5, 3.6, 0.5), (s * (XW - 0.25), WALL_H - 3.0, z), BEAM)       # wall post
        _box(out, I4, (0.9, 0.5, 0.9), (s * (XW - 0.35), WALL_H - 4.9, z), STONE_L)    # corbel
    _box(out, I4, (0.4, RIDGE - 0.6 - yc, 0.4), (0, (RIDGE - 0.6 + yc) / 2, z), BEAM)


def _pillar(out, x, z):
    _box(out, I4, (1.5, 0.6, 1.5), (x, 0.3, z), STONE_D)
    _cyl(out, I4, 0.62, 0.3, (x, 0.75, z), STONE_L, seg=8)
    _cyl(out, I4, 0.5, WALL_H - 2.1, (x, 0.9 + (WALL_H - 2.1) / 2, z), STONE, seg=8)
    _cone(out, I4, 0.95, 0.9, (x, WALL_H - 1.0, z), STONE_L, rot=(0, 0, 180), seg=8)
    _box(out, I4, (1.6, 0.35, 1.6), (x, WALL_H - 0.38, z), STONE_L)


def _chandelier(out, x, z, y=10.2):
    _cyl(out, I4, 0.05, 23.0 - y, (x, (23.0 + y) / 2, z), (40, 36, 40), seg=4)
    _cyl(out, I4, 1.3, 0.18, (x, y, z), (52, 44, 46), seg=8)
    _cone(out, I4, 0.4, 0.7, (x, y - 0.4, z), (52, 44, 46), rot=(0, 0, 180), seg=8)
    pts = []
    for i in range(6):
        a = 2 * math.pi * i / 6
        p = (x + 1.2 * math.cos(a), y + 0.3, z + 1.2 * math.sin(a))
        _cyl(out, I4, 0.08, 0.45, p, (250, 244, 226), seg=5)
        pts.append((p[0], p[1] + 0.35, p[2]))
    return pts


# ---------------------------------------------------------------- landmarks
def _seats():
    seats = []
    for z in ROWS_Z:
        for s in (-1, 1):
            for x in SEAT_X:
                seats.append(((s * x, SEAT_Y, z), 180.0))
    return seats


CHURCH = {
    'seats': _seats(),                              # [(seat point under the hips (y = seat top), yaw 180)]
    'seat_y': SEAT_Y,
    'milo_seat': (SEAT_X[0], SEAT_Y, ROWS_Z[2]),    # right bank, middle row, aisle seat
    'milo_yaw': 180.0,
    'casket': (0.0, CH_Y + 1.35, -24.0),            # casket bottom centre on the bier (long axis X)
    'stand': (0.0, CH_Y, -24.0),
    'altar': (0.0, CH_Y, -29.5),
    'window_c': (0.0, WIN_Y0 + 7.0, WIN_Z),
    'window_hole': (0.0, WIN_Y0 + WIN_HOLE_L[1], WIN_Z),
    'aisle': [(0.0, 0.0, z) for z in (12.0, 6.0, 0.0, -6.0, -12.0, -17.0)],
    'doors': (0.0, 0.0, DOOR_Z),                    # door opening, bottom centre
    'door_hinges': ((-DOOR_W / 2, 0.0, DOOR_Z), (DOOR_W / 2, 0.0, DOOR_Z)),
    'swat': [(-1.6, 0.0, 11.5), (1.8, 0.0, 10.2), (-3.4, 0.0, 8.6), (3.6, 0.0, 7.6)],   # yaw 180 (into the nave)
    'chancel_y': CH_Y,
    'pulpit': (-8.0, CH_Y, -22.5),
}
CHURCH['milo_index'] = CHURCH['seats'].index((CHURCH['milo_seat'], 180.0))

EXT = {
    'ground_y': GY,
    'facade_z': Z_FACADE,
    'steps_top': (0.0, 0.0, Z_FACADE + 0.2),
    'steps_bottom': (0.0, GY, Z_FACADE + 4.6),
    'doors': (0.0, 0.0, DOOR_Z),
    'van': (1.5, GY, 29.6),                          # bottom centre, nose (cab) toward the church
    'van_yaw': 96.0,
    'van_land': (-14.0, GY + 2.0, 96.0),
    'treeline_z': (40.0, 66.0),
    'tree_top_y': 17.0,
    'road_z': (ROAD_Z0, ROAD_Z1),
    'sign': (-9.5, GY, 23.0),
}


def milo_pose(extra=None):
    p = toon.sit({'pos': CHURCH['milo_seat'], 'yaw': CHURCH['milo_yaw']}, seat_y=SEAT_Y)
    if extra:
        p.update(extra)
    return p


# ---------------------------------------------------------------- interior build (cached)
_CANDLES = []     # flame positions (filled by the static build)


def _interior_static():
    if 'in' in _C:
        return _C['in']
    out = []
    _CANDLES.clear()
    L = Z_DOOR - Z_ALT
    zc = (Z_DOOR + Z_ALT) / 2
    # floor
    _tbox(out, I4, (2 * XW, 0.2, L), (0, -0.1, zc), (190, 176, 156), {'top': _tiles_img()}, 'ch_floor', cast=False)
    _tbox(out, I4, (2.8, 0.04, Z_DOOR - 1.5 - CH_Z), (0, 0.02, (Z_DOOR - 1.5 + CH_Z) / 2), RED,
          {'top': _carpet_img()}, 'ch_carpet', cast=False)
    # side walls (stone, lancet holes)
    for s in (-1, 1):
        holes = [[(((z - Z_ALT) if s > 0 else (Z_DOOR - z)) + x, y + SIDE_Y0) for x, y in SIDE_POLY]
                 for z in SIDE_Z]
        img = _tex(('sidewall', s), lambda holes=holes: _stone_img(L, WALL_H, 14, 40 + s, holes=holes))
        # quad local +X = world -Z*s ... place so image x runs along z
        _quad(out, I4, (L, WALL_H), (s * XW, WALL_H / 2, zc), img, ('ch_side', s), rot=(-90 * s, 0, 0))
        _box(out, I4, (0.6, 0.5, L), (s * (XW - 0.3), 0.25, zc), STONE_D, cast=False)           # plinth
        _box(out, I4, (0.7, 0.45, L), (s * (XW - 0.2), WALL_H - 0.2, zc), STONE_L, cast=False)  # wall plate
        for z in SIDE_Z:
            M = trans(s * (XW + 0.3), SIDE_Y0, z) @ rot_y(-90 * s)
            k = int((z + 30) // 8)
            _window(out, M, ('side', s, z), SIDE_POLY, 0.62, 50 + k + (s > 0) * 7,
                    lambda x, y, e, r, k=k: _small_colour(x, y, e, r, k), emit=0.55, frame_w=0.35, depth=0.6)
    # gable walls: altar (window hole) and door wall (door hole)
    gw = 2 * XW
    shape = [(0, 0), (gw, 0), (gw, WALL_H), (XW, RIDGE + 0.5), (0, WALL_H)]
    hole = [(x + XW, y + WIN_Y0) for x, y in WIN_POLY]
    img = _tex('altarwall', lambda: _stone_img(gw, RIDGE + 0.5, 16, 70, holes=[hole], shape=shape))
    _quad(out, I4, (gw, RIDGE + 0.5), (0, (RIDGE + 0.5) / 2, Z_ALT), img, 'ch_altarwall')
    DOOR_POLY = _arch(DOOR_W, DOOR_H, 0.75, 6)
    dh = [(x + XW, y) for x, y in DOOR_POLY]
    img = _tex('doorwall', lambda: _stone_img(gw, RIDGE + 0.5, 16, 71, holes=[dh], shape=shape))
    _quad(out, I4, (gw, RIDGE + 0.5), (0, (RIDGE + 0.5) / 2, Z_DOOR), img, 'ch_doorwall', rot=(180, 0, 0))
    Md = trans(0, 0, Z_DOOR) @ rot_y(180)
    _mesh(out, _geo('doorframe', lambda: _ring_frame(DOOR_POLY, 0.6, WALL_T, z0=0.12), False), Md, STONE_L,
          cast=False)
    # rose window over the doors (inside)
    _window(out, trans(0, ROSE_Y, Z_DOOR + 0.3) @ rot_y(180), 'rose_in', ROSE_POLY, 0.7, 88,
            lambda x, y, e, r: 2 if e else (4 if math.hypot(x, y) < 0.8 else (0 if r < 0.6 else 9)),
            emit=0.55, frame_w=0.4, depth=0.6)
    # roof: two sloped plank ceilings + purlins + ridge
    ang = math.degrees(math.atan2(RIDGE - WALL_H, XW))
    sl = math.hypot(XW, RIDGE - WALL_H) + 0.8
    for s in (-1, 1):
        img = _planks_img(sl, L, 8, 9, base=(132, 84, 52), vertical=False, pw_u=0.9)
        _tbox(out, I4, (sl, 0.3, L), (s * XW / 2, (WALL_H + RIDGE) / 2 + 0.25, zc), (132, 84, 52),
              {'bottom': img, 'top': img}, ('ch_ceil', s), rot=(0, 0, -s * ang), cast=False)
        for f in (0.33, 0.66):
            _box(out, I4, (0.45, 0.45, L), (s * XW * (1 - f), WALL_H + (RIDGE - WALL_H) * f - 0.1, zc), BEAM,
                 rot=(0, 0, -s * ang), cast=False)
    _box(out, I4, (0.6, 0.6, L), (0, RIDGE - 0.4, zc), BEAM, cast=False)
    for z in PILLAR_Z:
        _truss(out, z)
    for s in (-1, 1):
        for z in PILLAR_Z:
            _pillar(out, s * PILLAR_X, z)
    # chancel
    cl = CH_Z - Z_ALT
    _box(out, I4, (2 * XW, CH_Y, cl), (0, CH_Y / 2, (CH_Z + Z_ALT) / 2), (206, 194, 174), cast=False)
    _box(out, I4, (2 * XW, 0.12, 0.3), (0, CH_Y - 0.06, CH_Z + 0.1), STONE_L, cast=False)
    _box(out, I4, (18, 0.3, 1.2), (0, 0.15, CH_Z + 0.6), STONE_L, cast=False)
    _box(out, I4, (18, 0.3, 0.6), (0, 0.45, CH_Z + 0.3), STONE, cast=False)
    _tbox(out, I4, (2.8, 0.04, cl - 2.5), (0, CH_Y + 0.02, CH_Z - (cl - 2.5) / 2), RED, {'top': _carpet_img()},
          'ch_carpet2', cast=False)
    # altar table
    ax, ay, az = CHURCH['altar']
    _box(out, I4, (6.0, 0.4, 2.0), (ax, ay + 0.2, az), STONE_L)
    _tbox(out, I4, (5.4, 2.0, 1.6), (ax, ay + 1.4, az), CLOTH, {'front': _altar_front()}, 'ch_altar')
    _box(out, I4, (5.8, 0.14, 1.9), (ax, ay + 2.45, az), CLOTH)
    _box(out, I4, (0.22, 2.0, 0.18), (ax, ay + 3.5, az - 0.3), GOLD, emit=0.15)
    _box(out, I4, (1.2, 0.22, 0.18), (ax, ay + 3.9, az - 0.3), GOLD, emit=0.15)
    for x in (-2.2, -1.5, 1.5, 2.2):
        _cyl(out, I4, 0.18, 0.12, (x, ay + 2.58, az), BRASS, seg=6)
        h = 0.9 if abs(x) > 2 else 0.7
        _cyl(out, I4, 0.1, h, (x, ay + 2.64 + h / 2, az), (250, 246, 232), seg=6)
        _CANDLES.append((x, ay + 2.64 + h + 0.14, az))
    # bier with drape
    sx, sy, sz = CHURCH['stand']
    drape = _geo('drape', lambda: _loft([_chamf_ring(0.0, 3.35, 1.35, 0.35), _chamf_ring(0.5, 3.2, 1.25, 0.3),
                                         _chamf_ring(1.35, 3.05, 1.15, 0.15)]))
    _mesh(out, drape, trans(sx, sy, sz), BURG)
    _box(out, I4, (6.2, 0.1, 2.35), (sx, sy + 1.3, sz), GOLD_D)
    # candle stands + flowers + portrait + wreath
    for x in (-5.0, 5.0):
        _CANDLES.append(_candle_stand(out, x, sz - 1.2, CH_Y))
    for x, seed in ((-7.0, 1), (7.0, 2)):
        _flower_stand(out, x, sz + 0.6, CH_Y, seed)
    _easel(out, 4.4, -21.2, CH_Y, -20, lambda M: (_quad(out, M, (1.6, 2.0), (0, 0, 0), _portrait(), 'portrait',
                                                         cast=True)))
    _easel(out, -4.4, -21.2, CH_Y, 20, lambda M: _wreath(out, M @ trans(0, 0.2, 0)))
    # pulpit (lectern)
    px, py, pz = CHURCH['pulpit']
    pul = _geo('pulpit', lambda: _loft([_ngon_ring(0.0, 1.0, 6), _ngon_ring(0.3, 1.1, 6), _ngon_ring(2.6, 1.35, 6),
                                       _ngon_ring(2.9, 1.5, 6)]))
    _mesh(out, pul, trans(px, py, pz), WOOD)
    _box(out, I4, (1.5, 0.12, 1.1), (px, py + 3.1, pz + 0.2), WOOD_D, rot=(0, 18, 0))
    # pews
    for z in ROWS_Z:
        for s in (-1, 1):
            _pew(out, min(s * PEW_X0, s * PEW_X1), max(s * PEW_X0, s * PEW_X1), z)
    # front-row: flowers on the floor at the aisle ends
    for s in (-1, 1):
        _bouquet(out, trans(s * 2.6, 0.0, ROWS_Z[0] - 2.2), r=0.8, seed=5 + s)
    # chandeliers
    for x in (-6.4, 6.4):
        for z in (-12.0, 0.0):
            _CANDLES.extend(_chandelier(out, x, z))
    # window light: coloured shafts (additive) + floor patches
    d = np.array([0.04, -0.6, 0.8])
    d /= np.linalg.norm(d)
    rng = _rng(2, 2)
    for i in range(7):
        x = float(rng.uniform(-3.2, 3.2))
        y = WIN_Y0 + float(rng.uniform(3.5, 10.5))
        a = np.array([x, y, WIN_Z + 0.5])
        b = a + d * (y / -d[1])
        col = GLASS[[0, 4, 2, 6, 9, 5, 1][i]]
        _bseg(out, a, b, float(rng.uniform(1.0, 2.0)), col, d=0.4, blend='add', alpha=0.07, cast=False)
    _quad(out, I4, (10.0, 6.0), (0.0, CH_Y + 0.03, -23.0), _floor_light(), 'floorlight', rot=(0, -90, 0),
          blend='add', alpha=0.55)
    _quad(out, I4, (10.0, 8.0), (0.0, 0.03, -15.0), _floor_light(), 'floorlight', rot=(0, -90, 180),
          blend='add', alpha=0.55)
    _C['in'] = out
    return out


def _flames(t):
    out = []
    g = _glow_img()
    for i, p in enumerate(_CANDLES):
        f = 1.0 + 0.12 * math.sin(t * 13.0 + i * 1.7) + 0.06 * math.sin(t * 23.0 + i)
        _cone(out, I4, 0.07, 0.26 * f, p, (255, 220, 120), seg=5, emit=1.0, cast=False)
        out.append({'kind': 'quad', 'size': 0.9 * f, 'img': g, 'tex_key': 'ch_glow', 'pos': p, 'billboard': True,
                    'blend': 'add', 'alpha': 0.5})
    return out


def church_items(t=0.0, broken=0.0, doors=0.0, casket=True, lid=0.0, door_t=None):
    _interior_static()
    out = list(_C['in'])
    out += stained_glass(broken)
    if doors is not None:
        out += doors_items(doors, door_t)
    if casket:
        out += casket_items(CHURCH['casket'], (0, 0, 0), lid)
    out += _flames(t)
    return out


# ---------------------------------------------------------------- casket
def casket_center(pos=None, rot=(0, 0, 0)):
    pos = CHURCH['casket'] if pos is None else pos
    return tuple((mat_trs(pos, rot) @ np.array([0, 1.05, 0, 1.0]))[:3])


def casket_items(pos=None, rot=(0, 0, 0), lid=0.0, spray=True):
    pos = CHURCH['casket'] if pos is None else pos
    M = mat_trs(pos, rot)
    out = []
    body = _geo('casket_body', lambda: _loft([_chamf_ring(0.0, 3.0, 1.0, 0.25), _chamf_ring(0.25, 3.2, 1.18, 0.3),
                                             _chamf_ring(1.45, 3.2, 1.18, 0.3)]))
    _mesh(out, body, M, CASKET)
    _box(out, M, (6.5, 0.12, 2.42), (0, 1.38, 0), CASKET_D)                   # moulding band
    _box(out, M, (6.0, 0.06, 2.0), (0, 1.47, 0), SATIN)                       # lining (seen when open)
    _box(out, M, (1.0, 0.25, 1.5), (-2.4, 1.55, 0), (255, 250, 240))          # pillow
    for s in (-1, 1):
        _cyl(out, M, 0.07, 5.0, (0, 0.8, s * 1.42), GOLD, rot=(0, 0, 90), seg=6, emit=0.1)
        for x in (-2.2, 0.0, 2.2):
            _box(out, M, (0.16, 0.16, 0.26), (x, 0.8, s * 1.3), GOLD_D)
    a = 95.0 * max(0.0, min(1.0, lid))
    ML = M @ trans(0, 1.45, -1.2) @ rot_x(-a) @ trans(0, 0, 1.2)
    lidg = _geo('casket_lid', lambda: _loft([_chamf_ring(0.0, 3.27, 1.24, 0.3), _chamf_ring(0.2, 3.27, 1.24, 0.3),
                                            _chamf_ring(0.62, 2.95, 0.8, 0.22)]))
    _mesh(out, lidg, ML, CASKET)
    _box(out, ML, (5.2, 0.06, 0.4), (0, 0.63, 0), CASKET_D)
    if spray:
        _bouquet(out, ML @ trans(0.4, 0.62, 0) @ scale_m(1.6, 0.8, 0.9), r=0.9, seed=11, flat=True)
    return out


# ---------------------------------------------------------------- doors
def door_kick(t):
    """Open fraction for a door kicked at t=0: slams to 1.12 in ~0.12 s, bounces off the wall, settles at 1."""
    if t <= 0:
        return 0.0
    if t < 0.12:
        u = t / 0.12
        return 1.12 * (1 - (1 - u) ** 2)
    u = t - 0.12
    return 1.0 + 0.12 * math.exp(-u * 7.0) * math.cos(u * 22.0)


def _leaf(out, M, w, h, flip):
    img = _planks_img(w, h, 24, 17, base=(120, 70, 40), vertical=True, pw_u=0.5)
    _tbox(out, M, (w, h, 0.3), (w / 2 * flip, h / 2, 0), (120, 70, 40), {'front': img, 'back': img},
          ('door_leaf',))
    for y in (1.3, h - 1.3):                                  # iron strap hinges
        _box(out, M, (w * 0.72, 0.22, 0.38), (w * 0.36 * flip, y, 0), (40, 38, 42))
        _box(out, M, (0.34, 0.34, 0.4), (w * 0.72 * flip, y, 0), (40, 38, 42))
    _cyl(out, M, 0.28, 0.08, ((w - 0.45) * flip, h * 0.5, 0.22), (40, 38, 42), rot=(0, 90, 0), seg=8)
    _cyl(out, M, 0.28, 0.08, ((w - 0.45) * flip, h * 0.5, -0.22), (40, 38, 42), rot=(0, 90, 0), seg=8)


def doors_items(open=0.0, t_kick=None, where='in'):
    out = []
    ang = 100.0 * float(open)
    w = DOOR_W / 2
    for side in (-1, 1):
        M = trans(side * w, 0, DOOR_Z) @ rot_y(-side * ang)
        _leaf(out, M, w, DOOR_H, -side)
    # arched tympanum above the leaves (fixed)
    top = _arch(DOOR_W, DOOR_H, 0.75, 6)
    tym = [(x, y) for x, y in top if y >= DOOR_H - 1e-6]
    tym = [(DOOR_W / 2, DOOR_H)] + [p for p in tym if not (abs(p[1] - DOOR_H) < 1e-6)] + [(-DOOR_W / 2, DOOR_H)]
    _mesh(out, _geo('tymp', lambda: _extrude(tym, 0.3)), trans(0, 0, DOOR_Z), (98, 58, 34))
    _box(out, I4, (DOOR_W + 0.2, 0.3, 0.5), (0, DOOR_H + 0.1, DOOR_Z), (70, 44, 30))
    if t_kick is not None and t_kick >= 0:
        for i in range(16):
            r = _rng(77, i)
            v = np.array([r.uniform(-4, 4), r.uniform(1, 6), -r.uniform(8, 16)])
            p0 = np.array([r.uniform(-0.3, 0.3), r.uniform(2.5, 6.0), DOOR_Z])
            tt = float(t_kick)
            p = p0 + v * tt + np.array([0, -11 * tt * tt, 0])
            if p[1] < 0.05:
                p[1] = 0.05
            s = float(r.uniform(0.3, 0.8))
            R = rot_y(float(r.uniform(0, 360)) + 600 * tt) @ rot_x(float(r.uniform(0, 360)) + 800 * tt)
            _box(out, trans(*p) @ R, (0.12 * s * 2, 1.2 * s, 0.12), (0, 0, 0), _sh(WOOD_L, float(r.uniform(.8, 1.1))))
    return out


# ---------------------------------------------------------------- mourners
_DARK = [(30, 30, 36), (26, 28, 44), (44, 40, 46), (20, 20, 24), (38, 34, 52), (52, 46, 50)]


def mourner_styles():
    ms = sorted(k for k in toon.TOON_STYLES if k.startswith('mourner'))
    if ms:
        return ms
    if 'fallback' not in _C:
        out = []
        for i, k in enumerate(['p1', 'p2', 'p3', 'p4', 'p6', 'p7', 'p8', 'p5']):
            st = dict(toon.TOON_STYLES[k])
            st.update(name='church_' + k, shirt=_DARK[i % len(_DARK)], sleeve_len=2.0, pants=(26, 26, 30),
                      shoes=(18, 18, 20), shorts=False, face='sad')
            st.pop('print', None)
            if k in ('p3', 'p8', 'p2', 'p6'):
                st['belt'] = (16, 16, 18)
            out.append(st)
        _C['fallback'] = out
    return _C['fallback']


def mourner_poses(t=0.0, skip=None, styles=None, face='sad'):
    styles = styles or mourner_styles()
    skip = set(skip or ()) | {CHURCH['milo_index']}
    out = []
    for i, (pos, yaw) in enumerate(CHURCH['seats']):
        if i in skip:
            continue
        r = _rng(55, i)
        st = styles[(i * 5 + (i // 8) * 3) % len(styles)]
        p = toon.sit({'pos': pos, 'yaw': yaw + float(r.uniform(-6, 6))}, seat_y=SEAT_Y)
        ph = float(r.uniform(0, 6.28))
        p.update(face=face, head_pitch=float(r.uniform(6, 16)) + 1.5 * math.sin(t * 1.3 + ph),
                 head_yaw=float(r.uniform(-10, 10)), blink=1.0 if ((t * 0.7 + ph) % 3.0) < 0.1 else 0.0)
        kind = int(r.integers(0, 5))
        if kind == 0:      # hands clasped in the lap
            p.update(arm_l=(30, -14), arm_r=(30, -14), elbow_l=50, elbow_r=50)
        elif kind == 1:    # dabbing an eye
            p.update(arm_r=(40, -8), elbow_r=128, head_pitch=14.0)
        out.append((st, p))
    return out


def church_mourners(t=0.0, cam=None, skip=None, styles=None, face='sad', w=1080, h=1920):
    out = []
    for st, p in mourner_poses(t, skip, styles, face):
        if cam is not None:
            hx, hy, hz = p['pos'][0], p['pos'][1] + 2.4, p['pos'][2]
            px, py, dep = project(cam, (hx, hy, hz), w, h)
            if dep <= 0 or px < -500 or px > w + 500 or py < -500 or py > h + 900:
                continue
        out += toon.avatar_items(st, p)
    return out


# ---------------------------------------------------------------- exterior
def _conifer(out, x, z, s, v, y0=GY):
    _cyl(out, I4, 0.35 * s, 2.0 * s, (x, y0 + 1.0 * s, z), (110, 76, 52), seg=5)
    r = _rng(17, v)
    yaw = float(r.uniform(0, 72))
    for k, (rr, hh, yy) in enumerate(((2.6, 4.2, 3.2), (2.1, 3.8, 5.4), (1.5, 3.4, 7.6))):
        col = _sh(PINE[(v + k) % 4], float(r.uniform(0.92, 1.06)))
        _cone(out, I4, rr * s, hh * s, (x, y0 + yy * s, z), col, rot=(yaw + 20 * k, 0, 0), seg=6)


def _round_tree(out, x, z, s, v, y0=GY):
    _cyl(out, I4, 0.3 * s, 3.0 * s, (x, y0 + 1.5 * s, z), (120, 84, 56), seg=5)
    _blob(out, (x, y0 + 4.2 * s, z), 2.2 * s, LEAF[v % 3], (1, 0.9, 1))
    _blob(out, (x + 0.9 * s, y0 + 3.6 * s, z + 0.6 * s), 1.4 * s, LEAF[(v + 1) % 3])


def _hill_geo(seed):
    def f():
        r = _rng(23, seed)
        n = 9
        V = [(0.0, 1.0, 0.0)]
        for i in range(n):
            a = 2 * math.pi * i / n
            rr = float(r.uniform(0.45, 0.6))
            V.append((rr * math.cos(a), float(r.uniform(0.55, 0.75)), rr * math.sin(a)))
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            V.append((math.cos(a), 0.0, math.sin(a)))
        F = []
        for i in range(n):
            F.append([0, 1 + i, 1 + (i + 1) % n])
            F.append([1 + i, 1 + n + i, 1 + (i + 1) % n])
            F.append([1 + n + i, 1 + n + (i + 1) % n, 1 + (i + 1) % n])
        F.append([1 + n + i for i in range(n)])
        return V, F
    return _geo(('hill', seed), f)


def _buttress(out, x, z, yaw, h=9.0):
    g = _geo('buttress', lambda: _loft([_chamf_ring(0.0, 0.8, 1.5, 0.15), _chamf_ring(h * 0.55, 0.8, 1.5, 0.15),
                                       _chamf_ring(h * 0.62, 0.7, 1.05, 0.12), _chamf_ring(h, 0.6, 0.5, 0.1)]))
    _mesh(out, g, trans(x, GY, z) @ rot_y(yaw), STONE_L)


def _exterior_static():
    if 'out' in _C:
        return _C['out']
    out = []
    L = Z_FACADE - (Z_ALT - WALL_T)
    zc = (Z_FACADE + Z_ALT - WALL_T) / 2
    XO = XW + WALL_T
    # ground
    _box(out, I4, (500, 0.2, 400), (0, GY - 0.1, 60), GRASS, cast=False)
    _box(out, I4, (500, 0.06, ROAD_Z1 - ROAD_Z0), (0, GY + 0.03, (ROAD_Z0 + ROAD_Z1) / 2), (88, 92, 104),
         cast=False)
    for zk in (ROAD_Z0 - 0.15, ROAD_Z1 + 0.15):
        _box(out, I4, (500, 0.2, 0.3), (0, GY + 0.1, zk), (230, 228, 220), cast=False)
    for x in range(-120, 121, 8):
        _box(out, I4, (3.6, 0.02, 0.3), (x, GY + 0.07, (ROAD_Z0 + ROAD_Z1) / 2), (250, 220, 70), cast=False)
    _box(out, I4, (500, 0.08, 2.4), (0, GY + 0.04, ROAD_Z0 - 1.5), (206, 202, 192), cast=False)       # sidewalk
    _box(out, I4, (4.0, 0.08, ROAD_Z0 - 2.7 - (Z_FACADE + 4.4)), (0, GY + 0.04,
         (ROAD_Z0 - 2.7 + Z_FACADE + 4.4) / 2), (200, 194, 182), cast=False)                           # path
    _box(out, I4, (2 * XO + 2, 0.5, L + 2), (0, GY + 0.25, zc), STONE_D)                              # plinth
    # steps
    for k in range(4):
        d = 4.4 - 1.1 * k
        _box(out, I4, (11.0 - k * 0.6, 0.25 * (k + 1), d), (0, GY + 0.125 * (k + 1), Z_FACADE + d / 2), STONE_L)
    # side walls
    for s in (-1, 1):
        holes = [[(((Z_FACADE - z) if s > 0 else (z - Z_ALT + WALL_T)) + x, y + SIDE_Y0 - GY) for x, y in SIDE_POLY]
                 for z in SIDE_Z]
        img = _tex(('sidewall_out', s), lambda holes=holes: _stone_img(L, WALL_H - GY, 12, 90 + s, holes=holes))
        _quad(out, I4, (L, WALL_H - GY), (s * XO, (WALL_H + GY) / 2, zc), img, ('ch_side_out', s),
              rot=(90 * s, 0, 0))
        for z in SIDE_Z:
            M = trans(s * (XO - 0.5), SIDE_Y0, z) @ rot_y(90 * s)
            k = int((z + 30) // 8)
            _window(out, M, ('side_out', s, z), SIDE_POLY, 0.62, 50 + k + (s > 0) * 7,
                    lambda x, y, e, r, k=k: _small_colour(x, y, e, r, k), emit=0.3, frame_w=0.35, depth=0.4)
        for z in (-26.0, -18.0, -10.0, -2.0, 6.0):
            _buttress(out, s * (XO + 1.2), z, 90.0, h=10.0)
    # facade + rear gable
    gw = 2 * XO
    H = RIDGE + 1.2 - GY
    shape = [(0, 0), (gw, 0), (gw, WALL_H - GY), (XO, H), (0, WALL_H - GY)]
    DOOR_POLY = _arch(DOOR_W, DOOR_H, 0.75, 6)
    dh = [(x + XO, y - GY) for x, y in DOOR_POLY]
    rose = [(x + XO, y + ROSE_Y - GY) for x, y in ROSE_POLY]
    img = _tex('facade', lambda: _stone_img(gw, H, 14, 95, holes=[dh, rose], shape=shape))
    _quad(out, I4, (gw, H), (0, GY + H / 2, Z_FACADE), img, 'ch_facade')
    hole = [(x + XO, y + WIN_Y0 - GY) for x, y in WIN_POLY]
    img = _tex('rear', lambda: _stone_img(gw, H, 10, 96, holes=[hole], shape=shape))
    _quad(out, I4, (gw, H), (0, GY + H / 2, Z_ALT - WALL_T), img, 'ch_rear', rot=(180, 0, 0))
    _mesh(out, _geo('doorframe_out', lambda: _ring_frame(DOOR_POLY, 0.9, WALL_T, z0=0.25), False), trans(0, 0, Z_FACADE),
          STONE_L)
    _mesh(out, _geo('rose_frame_out', lambda: _ring_frame(ROSE_POLY, 0.5, 0.6, z0=0.2), False), trans(0, ROSE_Y, Z_FACADE),
          STONE_L, cast=False)
    _window(out, trans(0, ROSE_Y, Z_FACADE - 0.3), 'rose_out', ROSE_POLY, 0.7, 88,
            lambda x, y, e, r: 2 if e else (4 if math.hypot(x, y) < 0.8 else (0 if r < 0.6 else 9)),
            emit=0.3, frame_w=0.01, depth=0.01)
    # porch gable over the door
    _mesh(out, _geo('porch', lambda: _extrude([(-4.4, 0), (4.4, 0), (0, 3.2)], 1.0)), trans(0, 13.2, Z_FACADE + 0.5),
          STONE_L)
    for s in (-1, 1):
        _buttress(out, s * (XO - 0.6), Z_FACADE + 1.3, 0.0, h=11.0)
        _box(out, I4, (0.9, 0.9, 0.9), (s * 4.0, 12.8, Z_FACADE + 0.5), STONE_L)
    # roof
    ang = math.degrees(math.atan2(RIDGE - WALL_H, XO))
    sl = math.hypot(XO, RIDGE - WALL_H) + 1.4
    for s in (-1, 1):
        _tbox(out, I4, (sl, 0.5, L + 1.6), (s * XO / 2, (WALL_H + RIDGE) / 2 + 0.7, zc), (78, 84, 104),
              {'top': _slate_img()}, ('ch_roof', s), rot=(0, 0, -s * ang))
    _box(out, I4, (0.8, 0.6, L + 1.8), (0, RIDGE + 1.2, zc), (60, 62, 76))
    # belfry + spire + cross
    bz = Z_FACADE - 3.2
    bimg = _belfry_img()
    _tbox(out, I4, (5.0, 7.0, 5.0), (0, RIDGE + 3.0, bz), STONE, {f: bimg for f in ('front', 'back', 'left', 'right')},
          'belfry')
    _box(out, I4, (5.6, 0.5, 5.6), (0, RIDGE + 6.7, bz), STONE_L)
    _cone(out, I4, 3.9, 10.0, (0, RIDGE + 11.95, bz), (76, 82, 104), rot=(45, 0, 0), seg=4)
    _box(out, I4, (0.3, 2.6, 0.3), (0, RIDGE + 18.0, bz), GOLD, emit=0.2)
    _box(out, I4, (1.5, 0.3, 0.3), (0, RIDGE + 18.4, bz), GOLD, emit=0.2)
    # sign + lamp + graves
    sx, sy, sz = EXT['sign']
    for x in (-2.0, 2.0):
        _box(out, I4, (0.3, 3.2, 0.3), (sx + x, sy + 1.6, sz), WOOD_D)
    _tbox(out, I4, (4.6, 2.6, 0.3), (sx, sy + 3.0, sz), (40, 50, 80), {'front': _sign_img()}, 'ch_sign')
    _box(out, I4, (5.0, 0.3, 0.6), (sx, sy + 4.45, sz), WOOD_D)
    gstone = _geo('grave', lambda: _extrude([(-0.7, 0), (0.7, 0), (0.7, 1.6), (0.4, 2.0), (-0.4, 2.0), (-0.7, 1.6)],
                                            0.3))
    rng = _rng(66, 1)
    for i in range(10):
        s = -1 if i % 2 else 1
        x = s * float(rng.uniform(17, 27))
        z = float(rng.uniform(-20, 12))
        _mesh(out, gstone, trans(x, GY, z) @ rot_y(float(rng.uniform(-12, 12))) @ rot_z(float(rng.uniform(-6, 6))),
              _sh((170, 170, 176), float(rng.uniform(0.85, 1.05))))
    # hedge along the sidewalk (low, faceted)
    for x in list(range(-90, -44, 4)) + list(range(44, 91, 4)):
        _blob(out, (x + 2.0, GY + 0.7, ROAD_Z0 - 3.4), 1.6, LEAF[(x // 4) % 3], (1.3, 0.55, 0.7))
    # treeline across the road
    rng = _rng(70, 2)
    zt0, zt1 = EXT['treeline_z']
    for i in range(46):
        x = -70 + i * 3.2 + float(rng.uniform(-1.2, 1.2))
        z = zt0 + float(rng.uniform(0, 5)) + (i % 3) * 3.0
        s = float(rng.uniform(1.25, 1.75))
        _conifer(out, x, z, s, i)
    for i in range(26):
        x = -80 + i * 6.4 + float(rng.uniform(-2, 2))
        z = zt0 + 12 + float(rng.uniform(0, 12))
        s = float(rng.uniform(1.6, 2.1))
        if i % 3 == 0:
            _round_tree(out, x, z, s * 1.2, i)
        else:
            _conifer(out, x, z, s, i + 7)
    for i in range(8):                               # trees behind / beside the church
        x = (-1 if i % 2 else 1) * float(rng.uniform(30, 45))
        z = float(rng.uniform(-70, -40))
        _round_tree(out, x, z, float(rng.uniform(1.3, 1.8)), i)
    for i, (x, z, sx, sy) in enumerate(((-120, 190, 90, 34), (-10, 230, 110, 46), (110, 200, 90, 38),
                                        (200, 160, 80, 30), (-210, 150, 80, 28), (40, -160, 120, 40))):
        _mesh(out, _hill_geo(i), trans(x, GY, z) @ scale_m(sx, sy, sx * 0.6), _mix(GRASS, (150, 190, 200), 0.35),
              cast=False)
    _C['out'] = out
    return out


def van_tumble(k):
    """(pos, rot) of the van blown away from the church: k 0..1, an arc over the treeline, 2 end-over-end turns."""
    k = max(0.0, min(1.0, float(k)))
    p0 = np.array(EXT['van'], float)
    p1 = np.array(EXT['van_land'], float)
    p = p0 + (p1 - p0) * k
    p[1] += 26.0 * 4 * k * (1 - k)
    roll = -720.0 * k
    return tuple(p), (EXT['van_yaw'], 0.0, roll)


def church_exterior_items(t=0.0, doors=0.0, van=True, t_kick=None):
    out = list(_exterior_static())
    if doors is not None:
        out += doors_items(doors, t_kick, where='out')
    if van:
        import props_ss
        out += props_ss.prop('van', pos=EXT['van'], rot=(EXT['van_yaw'], 0, 0), t=t)
    return out


# ---------------------------------------------------------------- looks
SKY_IN = {'top': (90, 150, 230), 'horizon': (200, 226, 250), 'bottom': (170, 200, 230)}
LIGHT_IN = {'dir': (0.04, -0.6, 0.8), 'ambient': 0.6, 'key': 0.5, 'color': (255, 224, 182),
            'ambient_color': (222, 206, 226)}
POST_IN = {'bloom': 0.45, 'vignette': 0.32, 'grade': (255, 238, 214), 'saturation': 1.12}


def church_look(where='in', glass=1.0, center=None, radius=22, strength=None):
    if where == 'out':
        import world
        return world.look('day', center=center if center is not None else EXT['van'], radius=radius,
                          strength=strength)
    g = max(0.0, min(1.0, float(glass)))
    light = dict(LIGHT_IN)
    light['ambient_color'] = _mix((236, 226, 216), LIGHT_IN['ambient_color'], g)
    light['color'] = _mix((255, 236, 210), LIGHT_IN['color'], g)
    d = {'sky': dict(SKY_IN), 'light': light, 'post': dict(POST_IN),
         'shadows': {'strength': 0.38 if strength is None else strength, 'radius': radius, 'soft': 1.2,
                     'center': tuple(center) if center is not None else CHURCH['milo_seat']}}
    return d


# ---------------------------------------------------------------- cameras
_MH = tuple(float(v) for v in toon.head_center('milo', milo_pose()))     # Milo's seated head centre
CAMS = {
    'nave_wide': {'pos': (5.5, 9.5, 15.0), 'target': (0.0, 6.0, -26.0), 'fov': 58},
    'milo_close': {'pos': (0.9, 4.45, _MH[2] - 5.6), 'target': (_MH[0], _MH[1] - 1.1, _MH[2]), 'fov': 36},
    'milo_medium': {'pos': (-0.6, 6.4, _MH[2] - 6.2), 'target': (_MH[0] + 0.9, _MH[1] - 1.9, _MH[2]), 'fov': 50},
    'altar': {'pos': (0.6, 5.4, -6.0), 'target': (0.0, 7.8, -29.0), 'fov': 60},
    'doors': {'pos': (-1.5, 4.8, -7.0), 'target': (0.0, 4.6, DOOR_Z), 'fov': 50},
    'exterior_wide': {'pos': (48.0, 22.0, -10.0), 'target': (8.0, 4.0, 30.0), 'fov': 68},
    'van_close': {'pos': (10.0, 7.5, 38.5), 'target': (-1.0, 2.4, 22.0), 'fov': 60},
    'facade': {'pos': (6.0, 5.0, 37.5), 'target': (0.0, 11.0, Z_FACADE), 'fov': 58},
}


if __name__ == '__main__':
    import time
    t0 = time.time()
    a = church_items(0.3)
    t1 = time.time()
    print('interior', len(a), 'items', f'{t1 - t0:.2f}s first build')
    print('mourners', len(church_mourners(0.0)))
    t0 = time.time()
    b = church_exterior_items(0.3)
    print('exterior', len(b), 'items', f'{time.time() - t0:.2f}s first build')
