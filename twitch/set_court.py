"""set_court.py - LEG film S06: the COURTROOM.  Low-poly, flat-shaded faceted set (merged 'mesh' items per colour),
warm toy look: honey-wood paneling, cream upper walls, teal-green carpet runner, tall bright windows with light
shafts, two generic flags (no real seals), gold scales emblem.  Also hosts the small shared mesh KIT used by
set_tower.py and set_montage.py (Kit, img cache, text helpers).

CONTRACT
    court_items(t=0.0, gavel_t_slam=None, easel=True) -> [items]  fresh list (~190 items):
            cached static room + the animated gavel (gavel_items(t, gavel_t_slam)).  gavel_t_slam=None -> the
            gavel rests on its sound block.  easel=False drops the evidence easel.
    gavel_items(t, t_slam=None) -> [items]   gavel + round sound block on the bench.  Before t_slam the gavel is
            raised (hand-held angle ~75 deg, small anticipation lift in the last 0.3 s), SLAMS flat at t_slam
            (head on the block), rebounds 12 deg and settles by t_slam+0.18.  A white impact flash + 6 wood
            chips for ~0.2 s after t_slam.  None -> resting on the block, no flash.
    gavel_grip(t, t_slam=None) -> (x,y,z)    world point of the handle grip (for toon.reach of the judge's hand).
    easel_items() -> [items]                 the evidence easel alone (already in court_items when easel=True).
    court_look(center=None, radius=22) -> look dict (warm daylight interior).
    COURT (landmarks), CAMS: wide, podium, bench_low, defendant, door.

LAYOUT  (Y up, floor y 0, avatar 5.3 tall; room x -13..13, z -14 (bench wall) .. 16 (doors), ceiling 13)
    Judge's bench: raised dais (y 0..3.4, z -14..-8) + tall wood bench, front face z -7.9, top y 4.7
        (x -4.6..4.6).  Judge sits at COURT['judge'] (0, 0, -10.0) yaw 0, toon.sit(pose, seat_y=
        COURT['judge_seat_y'] (5.02)): chest + arms above the bench top.  Gavel block COURT['block'] (1.9, 4.8,
        -8.5) by the judge's 'r' hand (+x = screen right in the front cams); toon.reach(pose, 'r', gavel_grip(t, ts)).
    Flags at x +-6.4 (generic teal/gold + maroon/white), gold scales emblem on the back wall (y 10).
    Witness stand x -7.6, z -6.8 (box top y 3.4, inner floor y 1.0), seat COURT['witness'] (sit seat_y 2.4).
    PODIUM (short lectern, top y 2.3) at COURT['podium'] (0, 0, -1.4) facing the bench; the LEG stands beside it
        at COURT['podium_leg'] (-1.25, 0, -1.2) yaw 180 (facing the bench / the podium cam).
    Evidence EASEL at COURT['easel'] (-3.3, 0, -2.6) facing the podium cam: drawing of a green bottle with a red X,
        board centre COURT['easel_board'].  Point the toe at it.
    Defendant table x 3.2..8.2 at z 1.6 (top y 2.55); Milo sits at COURT['defendant'] (5.6, 0, 3.2) yaw 180,
        toon.sit(pose, seat_y=1.75); wrists rest on the table near COURT['cuffs'].
    Bar rail z 6 (gate at x -1.2..1.2); gallery pews (4 rows each side) z 7.5..13.5, aisle x -1.4..1.4.
    Tall windows: left wall x -13 (3) + right wall x 13 (3), y 4..11.5; doors on the back wall z 16.
RECIPES
    S06 b2 wide:  court_items(t) + leg + dragged milo (COURT['entry_path'] door -> podium); cam CAMS['wide'].
    S06 b3:       court_items(t) + leg at COURT['podium_leg'] (tiny glasses) + milo slumped at the defendant
                  table; cam CAMS['podium'] (leg big at frame left-centre, easel right).
    S06 b4:       court_items(t, gavel_t_slam=ts) + judge toon.sit at COURT['judge']; cam CAMS['bench_low'];
                  shake on ts; then CAMS['defendant'] for the cuffs.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m
import set_launch as SL

I4 = np.eye(4)
cbox_geo, frus_geo, rock_geo, _hull, sprite, _align_y = (SL.cbox_geo, SL.frus_geo, SL.rock_geo, SL._hull,
                                                         SL.sprite, SL._align_y)


# ================================================================ shared helpers (also used by tower / montage)
def rng(*k):
    return np.random.default_rng([6161] + [int(v) & 0x7fffffff for v in k])


def mix(a, b, k):
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def sh(c, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in c)


def cl(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ss(e0, e1, x):
    u = cl((x - e0) / (e1 - e0))
    return u * u * (3 - 2 * u)


def pop(k, over=0.22):
    """0..1 -> scale with a springy overshoot (0 at k<=0, 1 at k>=1, peaks ~1+over around k 0.55)."""
    if k <= 0:
        return 0.0
    if k >= 1:
        return 1.0
    return float(1 - math.exp(-6.0 * k) * math.cos(9.5 * k))


_FONTS = {'black': ['/usr/share/fonts/opentype/inter/InterDisplay-Black.otf',
                    '/usr/share/fonts/opentype/inter/Inter-Black.otf',
                    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'],
          'bold': ['/usr/share/fonts/opentype/inter/Inter-Bold.otf',
                   '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'],
          'reg': ['/usr/share/fonts/opentype/inter/Inter-Medium.otf',
                  '/usr/share/fonts/opentype/inter/Inter-Regular.otf',
                  '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf']}
_FC = {}


def font(n, w='black'):
    k = (int(n), w)
    if k not in _FC:
        for p in _FONTS[w]:
            try:
                _FC[k] = ImageFont.truetype(p, int(n))
                break
            except OSError:
                pass
        else:
            _FC[k] = ImageFont.load_default()
    return _FC[k]


_TEX = {}


def tex(key, fn):
    if key not in _TEX:
        _TEX[key] = fn()
    return _TEX[key]


def c4(c, a=255):
    return (int(c[0]), int(c[1]), int(c[2]), a)


def fit_font(d, text, W, size, w='black'):
    s = int(size)
    f = font(s, w)
    while d.textlength(text, font=f) > W and s > 8:
        s -= 2
        f = font(s, w)
    return f


class Kit:
    """Collect faceted geometry; build() merges it into ONE mesh item per (colour, flags) bucket (verts relative to
    the bucket centre).  Alpha geometry and extra items (quads, sprites) pass through unmerged."""

    def __init__(self, name):
        self.name = name
        self.parts = {}
        self.items = []

    def add(self, geo, M, color, **fl):
        col = tuple(int(c) for c in color[:3])
        if fl.get('alpha') is not None and fl['alpha'] < 1:
            it = SL._mi(geo, M, col)
            it.update(fl)
            self.items.append(it)
            return
        self.parts.setdefault((col, tuple(sorted(fl.items()))), []).append((geo, np.asarray(M, float)))

    def cbox(self, size, pos, color, rot=(0, 0, 0), ch=None, M=None, **fl):
        self.add(cbox_geo(*size, ch=ch), (I4 if M is None else M) @ mat_trs(pos, rot), color, **fl)

    def frus(self, n, r0, r1, h, pos, color, rot=(0, 0, 0), sq=1.0, M=None, **fl):
        self.add(frus_geo(n, r0, r1, h, sq), (I4 if M is None else M) @ mat_trs(pos, rot), color, **fl)

    def strut(self, a, b, r, color, n=6, r1=None, M=None, **fl):
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = float(np.linalg.norm(b - a))
        Mw = trans(*((a + b) / 2)) @ _align_y(b - a)
        self.add(frus_geo(n, r, r if r1 is None else r1, L), (I4 if M is None else M) @ Mw, color, **fl)

    def rock(self, seed, pos, size, color, rot=(0, 0, 0), n_sub=0, jit=0.14, M=None, **fl):
        self.add(rock_geo(seed, n_sub, jit), (I4 if M is None else M) @ mat_trs(pos, rot, size), color, **fl)

    def quad(self, size, M, img, key, **kw):
        it = {'kind': 'quad', 'size': tuple(float(s) for s in size), 'img': img, 'tex_key': key,
              'm': np.asarray(M, float), 'cast': False}
        it.update(kw)
        self.items.append(it)

    def item(self, it):
        self.items.append(it)

    def build(self):
        out = []
        for i, ((col, fl), parts) in enumerate(sorted(self.parts.items(), key=lambda kv: repr(kv[0]))):
            key = ('kit', self.name, col, fl)
            g = SL._GEO.get(key)
            if g is None:
                V, F = [], []
                for (gk, gv, gf), M in parts:
                    v = (np.c_[gv, np.ones(len(gv))] @ M.T)[:, :3]
                    o = len(V)
                    V.extend(v.tolist())
                    F.extend([[o + j for j in face] for face in gf])
                V = np.asarray(V, float)
                c = (V.min(0) + V.max(0)) / 2
                g = (key, V - c, F, c)
                SL._GEO[key] = g
            k, V, F, c = g
            it = {'kind': 'mesh', 'verts': V, 'faces': F, 'mesh_key': ('kitm',) + tuple(k[1:2]) + (i,) + (col,),
                  'm': trans(*c), 'color': col}
            it.update(dict(fl))
            out.append(it)
        return out + self.items


def text_img(key, W, H, text, bg, fg, size=None, w='black', outline=None, border=None, radius=0):
    def f():
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        if bg is not None:
            d.rounded_rectangle((0, 0, W - 1, H - 1), radius=radius, fill=c4(bg))
        fn = fit_font(d, text, W * 0.9, size or H * 0.62, w)
        kw = {}
        if outline:
            kw = {'stroke_width': max(2, fn.size // 12), 'stroke_fill': c4(outline)}
        d.text((W / 2, H / 2), text, font=fn, fill=c4(fg), anchor='mm', **kw)
        if border:
            d.rounded_rectangle((3, 3, W - 4, H - 4), radius=radius, outline=c4(border), width=max(4, H // 16))
        return im
    return tex(('txt', key), f)


def flat_quad(size, pos, rot, img, key, **kw):
    it = {'kind': 'quad', 'size': tuple(float(s) for s in size), 'img': img, 'tex_key': key,
          'm': mat_trs(pos, rot), 'cast': False}
    it.update(kw)
    return it


# ================================================================ palette
WOOD = (190, 112, 58)
WOOD_L = (222, 150, 84)
WOOD_D = (128, 70, 38)
WOOD_DD = (92, 48, 28)
CREAM = (246, 232, 204)
CREAM_D = (222, 204, 170)
CARPET = (24, 140, 128)
CARPET_D = (16, 108, 100)
GOLD = (246, 190, 52)
GOLD_D = (196, 140, 30)
LEATHER = (150, 36, 44)
LEATHER_D = (110, 24, 32)
INK = (34, 30, 40)
STEEL = (184, 188, 196)
SKYWIN = (150, 220, 255)
WHITE = (250, 248, 242)

X0, X1, Z0, Z1, CEIL = -13.0, 13.0, -14.0, 16.0, 13.0
BENCH_Z = -7.9            # bench front face
BENCH_TOP = 4.7
DAIS_H = 3.4
POD = (0.0, 0.0, -1.4)
POD_TOP = 2.3
EASEL_Y = 3.1       # evidence board centre height (low: the plaintiff is a leg)

_C = {}


# ================================================================ textures
def _floor_img():
    def f():
        W, H = 1040, 1200
        im = Image.new('RGBA', (W, H), c4(WOOD_L))
        d = ImageDraw.Draw(im)
        r = rng(1, 1)
        pw = 40
        for i in range(W // pw):
            off = int(r.integers(0, 300))
            y = -off
            while y < H:
                L = int(r.integers(180, 360))
                col = mix(WOOD_L, (236, 172, 104), r.uniform(0, 1)) if r.random() < 0.7 else mix(WOOD_L, WOOD, 0.4)
                d.rectangle((i * pw, y, i * pw + pw - 1, y + L - 1), fill=c4(col))
                d.line((i * pw, y + L - 1, i * pw + pw, y + L - 1), fill=c4(sh(col, 0.8)), width=3)
                y += L
            d.line((i * pw, 0, i * pw, H), fill=c4(sh(WOOD_L, 0.78)), width=3)
        return im
    return tex('cfloor', f)


def _carpet_img():
    def f():
        W, H = 256, 1024
        im = Image.new('RGBA', (W, H), c4(CARPET))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, W - 1, H - 1), outline=c4(GOLD), width=12)
        d.rectangle((22, 22, W - 23, H - 23), outline=c4(CARPET_D), width=6)
        for y in range(80, H - 40, 120):
            d.polygon([(W / 2, y - 26), (W / 2 + 26, y), (W / 2, y + 26), (W / 2 - 26, y)], fill=c4(CARPET_D))
        return im
    return tex('ccarpet', f)


def _flag_img(kind):
    def f():
        W, H = 400, 600
        if kind == 0:   # teal with a gold band + a gold star
            im = Image.new('RGBA', (W, H), c4((20, 120, 170)))
            d = ImageDraw.Draw(im)
            d.rectangle((0, H * 0.62, W, H * 0.74), fill=c4(GOLD))
            cx, cy, R = W / 2, H * 0.32, 90
            pts = []
            for i in range(10):
                a = -math.pi / 2 + i * math.pi / 5
                rr = R if i % 2 == 0 else R * 0.42
                pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
            d.polygon(pts, fill=c4(GOLD))
        else:           # maroon / white halves with a gold chevron
            im = Image.new('RGBA', (W, H), c4((150, 30, 50)))
            d = ImageDraw.Draw(im)
            d.rectangle((0, H * 0.5, W, H), fill=c4((246, 240, 230)))
            d.polygon([(0, H * 0.36), (W / 2, H * 0.6), (W, H * 0.36), (W, H * 0.46), (W / 2, H * 0.7),
                       (0, H * 0.46)], fill=c4(GOLD))
        d.rectangle((0, H - 30, W, H), fill=c4(GOLD_D))      # fringe
        for x in range(0, W, 20):
            d.line((x, H - 30, x + 10, H), fill=c4(GOLD), width=6)
        return im
    return tex(('cflag', kind), f)


def _evidence_img():
    def f():
        W, H = 600, 760
        im = Image.new('RGBA', (W, H), c4((252, 250, 244)))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, W - 1, H - 1), outline=c4((210, 206, 196)), width=8)
        d.text((W / 2, 70), 'EXHIBIT A', font=font(78), fill=c4(INK), anchor='mm')
        # crayon-ish green bottle
        cx, top = W / 2, 160
        bottle = [(cx - 40, top), (cx + 40, top), (cx + 44, top + 80), (cx + 120, top + 170), (cx + 130, top + 520),
                  (cx - 130, top + 520), (cx - 120, top + 170), (cx - 44, top + 80)]
        d.polygon(bottle, fill=c4((70, 220, 90)), outline=c4((20, 110, 40)))
        d.line(bottle + [bottle[0]], fill=c4((20, 110, 40)), width=10)
        d.rectangle((cx - 50, top - 46, cx + 50, top + 6), fill=c4((30, 120, 60)))
        d.rectangle((cx - 100, top + 270, cx + 100, top + 420), fill=c4((250, 250, 240)))
        # moon + Zzz on the label (generic sleepy medicine)
        d.ellipse((cx - 80, top + 300, cx - 10, top + 380), fill=c4((70, 90, 200)))
        d.ellipse((cx - 62, top + 292, cx + 6, top + 364), fill=c4((250, 250, 240)))
        d.text((cx + 45, top + 345), 'Zz', font=font(56), fill=c4((70, 90, 200)), anchor='mm')
        for i in range(5):                       # glow lines
            a = math.radians(-30 - i * 30)
            d.line((cx + 170 * math.cos(a), top + 300 + 220 * math.sin(a), cx + 220 * math.cos(a),
                    top + 300 + 270 * math.sin(a)), fill=c4((110, 240, 120)), width=10)
        # big red X
        for (a, b) in (((60, 200), (W - 60, H - 40)), ((W - 60, 200), (60, H - 40))):
            d.line((a, b), fill=c4((230, 30, 36)), width=46)
        return im
    return tex('cevidence', f)


def _plate_img():
    return text_img('cjudge', 512, 120, 'JUDGE', GOLD, WOOD_DD, radius=10, border=GOLD_D)


def _window_img():
    def f():
        W, H = 128, 320
        im = Image.new('RGBA', (W, H), c4(SKYWIN))
        d = ImageDraw.Draw(im)
        for y in range(H):
            k = y / H
            d.line((0, y, W, y), fill=c4(mix((120, 196, 255), (220, 246, 255), k)))
        d.ellipse((10, 200, 80, 240), fill=c4((255, 255, 255)))
        d.ellipse((40, 190, 120, 236), fill=c4((255, 255, 255)))
        return im
    return tex('cwin', f)


def _shaft_img():
    def f():
        W, H = 64, 256
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        a = np.zeros((H, W, 4), np.uint8)
        y = np.linspace(1, 0, H)[:, None]
        x = np.linspace(-1, 1, W)[None, :]
        al = (y ** 1.2) * (1 - np.abs(x) ** 3)
        a[..., 0], a[..., 1], a[..., 2] = 255, 246, 220
        a[..., 3] = (al * 255).astype(np.uint8)
        return Image.fromarray(a, 'RGBA')
    return tex('cshaft', f)


# ================================================================ pieces
def _room(k):
    # floor (textured box), carpet runner centre aisle -> bench
    k.item({'kind': 'box', 'size': (X1 - X0, 0.2, Z1 - Z0), 'color': WOOD_L, 'bevel': False,
            'm': trans(0, -0.1, (Z0 + Z1) / 2), 'tex': {'top': _floor_img()}, 'tex_key': 'cfloorb', 'cast': False})
    k.item({'kind': 'quad', 'size': (2.6, 20.0), 'img': _carpet_img(), 'tex_key': 'ccarpet',
            'm': trans(0, 0.012, 5.0) @ rot_x(-90), 'cast': False, 'decal': True})
    # walls: wainscot (y 0..3.6, wood with raised panels) + cream upper, crown moulding
    def wall(a, b, fixed, axis, inward, windows=()):
        L = b - a
        c = (a + b) / 2
        if axis == 'z':
            P = lambda u, y, d: (u, y, fixed + inward * d)
            S = lambda su, sy, sd: (su, sy, sd)
        else:
            P = lambda u, y, d: (fixed + inward * d, y, u)
            S = lambda su, sy, sd: (sd, sy, su)
        k.cbox(S(L, CEIL, 0.4), P(c, CEIL / 2, -0.2), CREAM, ch=0.05, cast=False)
        k.cbox(S(L, 3.6, 0.3), P(c, 1.8, 0.05), WOOD, ch=0.06, cast=False)
        k.cbox(S(L, 0.25, 0.42), P(c, 3.65, 0.1), WOOD_D, ch=0.06, cast=False)
        k.cbox(S(L, 0.5, 0.36), P(c, 0.25, 0.12), WOOD_DD, ch=0.06, cast=False)
        n = max(1, int(L / 2.6))
        for i in range(n):
            u = a + (i + 0.5) * L / n
            k.cbox(S(L / n - 0.6, 2.2, 0.12), P(u, 1.95, 0.22), WOOD_L, ch=0.08, cast=False)
        k.cbox(S(L, 0.5, 0.5), P(c, CEIL - 0.3, 0.1), CREAM_D, ch=0.12, cast=False)
        k.cbox(S(L, 0.25, 0.3), P(c, CEIL - 0.75, 0.1), GOLD_D, ch=0.06, cast=False)
        for (u0, u1) in windows:      # tall window: frame, glass (emissive sky), mullions, sill, light shaft
            uc, w = (u0 + u1) / 2, u1 - u0
            k.cbox(S(w + 0.6, 0.4, 0.6), P(uc, 4.0, 0.25), WOOD_D, ch=0.08, cast=False)
            k.cbox(S(w + 0.6, 0.5, 0.5), P(uc, 11.7, 0.2), WOOD_D, ch=0.08, cast=False)
            for uu in (u0, u1):
                k.cbox(S(0.3, 7.8, 0.4), P(uu, 7.9, 0.2), WOOD_D, ch=0.06, cast=False)
            k.cbox(S(0.12, 7.4, 0.2), P(uc, 7.9, 0.12), WHITE, ch=0.03, cast=False)
            for y in (6.2, 8.6, 10.6):
                k.cbox(S(w, 0.12, 0.2), P(uc, y, 0.12), WHITE, ch=0.03, cast=False)
            yaw = 0 if axis == 'z' else (90 if inward > 0 else -90)
            if axis == 'z' and inward < 0:
                yaw = 180
            k.quad((w, 7.4), trans(*P(uc, 7.9, 0.02)) @ rot_y(yaw), _window_img(), 'cwin', emit=1.0, unlit=True)
    wall(X0, X1, Z0, 'z', 1)
    wall(X0, X1, Z1, 'z', -1)
    wins = ((-11.0, -8.0), (-3.5, -0.5), (4.5, 7.5))
    wall(Z0, Z1, X0, 'x', 1, windows=wins)
    wall(Z0, Z1, X1, 'x', -1, windows=wins)
    # sun shafts from the left windows (additive slanted quads) toward the floor
    for (u0, u1) in wins:
        uc = (u0 + u1) / 2
        M = trans(X0 + 3.4, 5.2, uc + 0.6) @ rot_y(90) @ rot_x(-38)
        k.item({'kind': 'quad', 'size': (3.2, 11.0), 'img': _shaft_img(), 'tex_key': 'cshaft', 'm': M,
                'unlit': True, 'cast': False, 'alpha': 0.22, 'blend': 'add', 'color': (255, 246, 220)})
    # back doors (z 16): double doors
    for s in (-1, 1):
        k.cbox((2.2, 6.8, 0.3), (s * 1.15, 3.4, Z1 - 0.35), WOOD_D, ch=0.08)
        k.cbox((1.6, 2.6, 0.1), (s * 1.15, 4.8, Z1 - 0.55), WOOD, ch=0.06)
        k.cbox((1.6, 2.2, 0.1), (s * 1.15, 1.8, Z1 - 0.55), WOOD, ch=0.06)
        k.cbox((0.16, 0.9, 0.2), (s * 0.3, 3.5, Z1 - 0.6), GOLD, ch=0.04)
    k.cbox((5.2, 0.6, 0.5), (0, 7.1, Z1 - 0.4), WOOD_DD, ch=0.1)
    # ceiling: coffers + pendant drum lights
    k.cbox((X1 - X0, 0.3, Z1 - Z0), (0, CEIL + 0.15, (Z0 + Z1) / 2), CREAM, ch=0.04, cast=False, emit=0.15)
    for x in (-6.5, 0.0, 6.5):
        k.cbox((0.5, 0.6, Z1 - Z0), (x, CEIL - 0.3, (Z0 + Z1) / 2), CREAM_D, ch=0.08, cast=False)
    for z in np.arange(Z0 + 5, Z1, 5.0):
        k.cbox((X1 - X0, 0.6, 0.5), (0, CEIL - 0.3, z), CREAM_D, ch=0.08, cast=False)
    for x in (-3.25, 3.25):
        for z in (-9.5, -2.0, 5.5, 12.0):
            k.strut((x, CEIL, z), (x, 10.6, z), 0.04, GOLD_D, n=4, cast=False)
            k.frus(8, 0.75, 0.6, 0.7, (x, 10.3, z), (255, 244, 208), emit=0.9, cast=False)
            k.frus(8, 0.3, 0.78, 0.18, (x, 10.7, z), GOLD, cast=False)


def _bench(k):
    # dais
    k.cbox((11.0, DAIS_H, 6.2), (0, DAIS_H / 2, -11.0), WOOD_D, ch=0.1)
    for s in (-1, 1):            # side steps up to the dais
        for i in range(3):
            h = DAIS_H * (i + 1) / 4
            k.cbox((1.0, h, 2.4), (s * (6.0 + (2 - i) * 1.0), h / 2, -9.4), WOOD, ch=0.06)
    # judge chair: tall leather back
    k.cbox((2.4, 0.5, 2.0), (0, DAIS_H + 1.35, -10.4), LEATHER, ch=0.18)
    k.cbox((2.6, 5.2, 0.6), (0, DAIS_H + 2.9, -11.6), LEATHER, ch=0.25)
    k.cbox((2.9, 0.4, 0.8), (0, DAIS_H + 5.55, -11.6), LEATHER_D, ch=0.15)
    for s in (-1, 1):
        k.cbox((0.35, 0.3, 1.8), (s * 1.3, DAIS_H + 2.3, -10.6), LEATHER_D, ch=0.1)
        k.strut((s * 1.3, DAIS_H + 1.4, -10.3), (s * 1.3, DAIS_H + 2.2, -10.3), 0.08, GOLD_D, n=5)
    k.frus(6, 0.25, 0.25, 1.1, (0, DAIS_H + 0.6, -10.4), INK)
    # the bench: front face z BENCH_Z, top BENCH_TOP
    W = 9.2
    zc = BENCH_Z - 0.9
    k.cbox((W, BENCH_TOP - 0.2, 1.6), (0, (BENCH_TOP - 0.2) / 2, zc), WOOD, ch=0.12)
    k.cbox((W + 0.6, 0.3, 2.2), (0, BENCH_TOP - 0.05, zc - 0.1), WOOD_D, ch=0.1)          # top slab
    k.cbox((W + 0.3, 0.6, 1.8), (0, 0.3, zc + 0.05), WOOD_DD, ch=0.1)                    # plinth
    for i in range(4):                                                                     # raised panels
        x = -W / 2 + (i + 0.5) * W / 4
        k.cbox((W / 4 - 0.7, 3.0, 0.15), (x, 2.35, BENCH_Z + 0.02), WOOD_L, ch=0.1)
        k.cbox((W / 4 - 1.3, 2.4, 0.1), (x, 2.35, BENCH_Z + 0.1), WOOD, ch=0.08)
    k.cbox((W + 0.4, 0.22, 0.3), (0, 4.3, BENCH_Z + 0.08), GOLD_D, ch=0.05)
    k.quad((3.0, 0.7), trans(0, 4.66, BENCH_Z + 0.12), _plate_img(), 'cjudge', emit=0.15)
    # papers + pen holder + mic on the bench top
    k.cbox((1.3, 0.05, 1.0), (-1.6, BENCH_TOP + 0.13, zc - 0.1), WHITE, rot=(8, 0, 0), ch=0.01)
    k.cbox((1.2, 0.05, 0.9), (-1.4, BENCH_TOP + 0.17, zc - 0.05), (236, 236, 228), rot=(-6, 0, 0), ch=0.01)
    k.frus(6, 0.2, 0.2, 0.08, (-3.4, BENCH_TOP + 0.14, zc), INK)
    k.strut((-3.4, BENCH_TOP + 0.15, zc), (-3.1, BENCH_TOP + 0.9, zc + 0.5), 0.03, INK, n=4)
    k.frus(6, 0.08, 0.08, 0.3, (-3.08, BENCH_TOP + 0.93, zc + 0.55), INK, rot=(0, 60, 0))
    # back wall: tall wood panel, gold scales emblem, flags
    k.cbox((12.0, 12.4, 0.3), (0, 6.2, Z0 + 0.3), WOOD_D, ch=0.1, cast=False)
    for x in (-4.5, 4.5):
        k.cbox((0.7, 12.4, 0.5), (x, 6.2, Z0 + 0.45), WOOD_DD, ch=0.12, cast=False)
    k.frus(16, 2.1, 2.1, 0.25, (0, 10.1, Z0 + 0.55), WOOD_DD, rot=(0, 90, 0), cast=False)
    k.frus(16, 1.85, 1.85, 0.2, (0, 10.1, Z0 + 0.7), (32, 90, 120), rot=(0, 90, 0), cast=False)
    # scales of justice (generic, gold)
    zf = Z0 + 0.9
    k.strut((0, 8.7, zf), (0, 11.3, zf), 0.07, GOLD, n=5, emit=0.25)
    k.frus(8, 0.5, 0.2, 0.25, (0, 8.75, zf), GOLD, emit=0.25)
    k.strut((-1.2, 11.0, zf), (1.2, 11.0, zf), 0.06, GOLD, n=5, emit=0.25)
    k.frus(8, 0.12, 0.12, 0.2, (0, 11.4, zf), GOLD, emit=0.25)
    for s in (-1, 1):
        for d in (-1, 1):
            k.strut((s * 1.2, 11.0, zf), (s * 1.2 + d * 0.42, 9.85, zf), 0.025, GOLD, n=4, emit=0.25)
        k.frus(8, 0.15, 0.5, 0.18, (s * 1.2, 9.8, zf), GOLD, emit=0.25)
    # flags on poles at x +-6.4
    for i, s in enumerate((-1, 1)):
        x = s * 6.4
        k.frus(8, 0.35, 0.45, 0.4, (x, 0.2, -11.5), GOLD_D)
        k.strut((x, 0.3, -11.5), (x, 10.2, -11.5), 0.07, GOLD_D, n=6)
        k.rock(3 + i, (x, 10.4, -11.5), (0.28, 0.4, 0.28), GOLD, emit=0.3)
        img = _flag_img(i)
        nfold = 4
        wf = 2.6 / nfold
        for j in range(nfold):        # draped flag: alternating folded slices hanging beside the pole
            sub = img.crop((j * img.width // nfold, 0, (j + 1) * img.width // nfold, img.height))
            key = ('cflagslice', i, j)
            simg = tex(key, lambda sub=sub: sub)
            ang = 28 if j % 2 == 0 else -28
            xx = x - s * (0.25 + (j + 0.5) * wf * 0.88)
            M = trans(xx, 6.6, -11.5 + (0.12 if j % 2 == 0 else -0.06)) @ rot_y(ang * s)
            k.quad((wf, 6.2), M, simg, key)
            k.quad((wf, 6.2), M @ rot_y(180), simg, key)
    # clerk desk (lower, beside the bench, right side x 6..9)
    k.cbox((3.2, 3.2, 1.4), (7.9, 1.6, -7.6), WOOD, ch=0.1)
    k.cbox((3.5, 0.2, 1.7), (7.9, 3.25, -7.6), WOOD_D, ch=0.06)
    k.cbox((2.6, 2.0, 0.12), (7.9, 1.7, -6.88), WOOD_L, ch=0.06)
    k.cbox((0.9, 0.6, 0.7), (8.4, 3.65, -7.8), INK, rot=(0, -20, 0), ch=0.05)


def _witness(k):
    M = trans(-7.6, 0, -6.8) @ rot_y(30)
    k.cbox((3.6, 1.0, 3.2), (0, 0.5, 0), WOOD_D, ch=0.1, M=M)
    k.cbox((3.6, 2.4, 0.25), (0, 2.2, 1.5), WOOD, ch=0.08, M=M)          # front wall
    k.cbox((0.25, 2.4, 3.2), (-1.7, 2.2, 0), WOOD, ch=0.08, M=M)
    k.cbox((0.25, 2.4, 3.2), (1.7, 2.2, 0), WOOD, ch=0.08, M=M)
    k.cbox((3.9, 0.22, 0.5), (0, 3.45, 1.5), WOOD_D, ch=0.06, M=M)
    for xx in (-1.7, 1.7):
        k.cbox((0.5, 0.22, 3.4), (xx, 3.45, 0), WOOD_D, ch=0.06, M=M)
    k.cbox((2.6, 1.6, 0.12), (0, 2.1, 1.65), WOOD_L, ch=0.06, M=M)
    k.cbox((1.5, 0.25, 1.4), (0, 2.25, -0.4), LEATHER, ch=0.1, M=M)        # chair seat
    k.cbox((1.6, 2.2, 0.3), (0, 3.4, -1.1), LEATHER, ch=0.12, M=M)
    k.strut((0.9, 3.5, 1.5), (0.5, 4.3, 1.0), 0.03, INK, n=4, M=M)
    k.frus(6, 0.08, 0.08, 0.3, (0.45, 4.35, 0.95), INK, M=M)


def _podium(k):
    x, _, z = POD
    M = trans(x, 0, z) @ rot_y(180)        # local +Z = toward the bench (-Z world)
    k.cbox((1.7, 0.25, 1.3), (0, 0.12, 0), WOOD_DD, ch=0.08, M=M)
    k.add(_hull(('cpod',), [(-0.7, 0.2, -0.45), (0.7, 0.2, -0.45), (-0.7, 0.2, 0.45), (0.7, 0.2, 0.45),
                             (-0.85, POD_TOP - 0.2, -0.6), (0.85, POD_TOP - 0.2, -0.6), (-0.85, POD_TOP, 0.55),
                             (0.85, POD_TOP, 0.55)]), M, WOOD)
    k.add(_hull(('cpodtop',), [(-1.0, POD_TOP - 0.25, -0.75), (1.0, POD_TOP - 0.25, -0.75), (-1.0, POD_TOP, 0.65),
                                (1.0, POD_TOP, 0.65), (-1.0, POD_TOP - 0.1, -0.75), (1.0, POD_TOP - 0.1, -0.75),
                                (-1.0, POD_TOP + 0.15, 0.65), (1.0, POD_TOP + 0.15, 0.65)]), M, WOOD_D)
    k.cbox((1.2, 1.1, 0.1), (0, 1.2, -0.56), WOOD_L, ch=0.05, M=M)
    k.frus(16, 0.33, 0.33, 0.06, (0, 1.2, -0.62), GOLD, rot=(0, 90, 0), M=M, emit=0.2)
    k.strut((0.55, POD_TOP + 0.05, 0.3), (0.35, POD_TOP + 0.75, -0.05), 0.03, INK, n=4, M=M)
    k.frus(6, 0.08, 0.07, 0.3, (0.33, POD_TOP + 0.8, -0.12), INK, rot=(0, 70, 0), M=M)
    k.cbox((0.9, 0.04, 0.7), (-0.2, POD_TOP + 0.06, 0.0), WHITE, rot=(-9, 8, 0), ch=0.01, M=M)


def _tables(k):
    # defendant table (right, x 3.2..8.2) + plaintiff table (left)
    for cx, chairs in ((5.7, (4.4, 5.6, 7.0)), (-7.4, (-8.3, -6.5))):
        k.cbox((5.0, 0.2, 2.2), (cx, 2.5, 1.6), WOOD_D, ch=0.06)
        k.cbox((4.6, 2.1, 0.12), (cx, 1.3, 0.6), WOOD, ch=0.04)                        # modesty panel
        for sx in (-2.3, 2.3):
            for sz in (0.7, 2.5):
                k.cbox((0.2, 2.4, 0.2), (cx + sx, 1.2, sz), WOOD_DD, ch=0.05)
        for chx in chairs:          # chairs on +z side facing -z
            k.cbox((1.3, 0.22, 1.2), (chx, 1.6, 3.3), LEATHER, ch=0.08)
            k.cbox((1.3, 1.9, 0.22), (chx, 2.6, 3.95), LEATHER, ch=0.08)
            for sx in (-0.5, 0.5):
                for sz in (2.85, 3.8):
                    k.strut((chx + sx, 0, sz), (chx + sx, 1.5, sz), 0.05, INK, n=4)
    # paperwork / folders / water jug on the defendant table
    k.cbox((1.2, 0.08, 0.9), (4.4, 2.64, 1.5), (250, 214, 90), rot=(0, 12, 0), ch=0.02)
    k.cbox((1.1, 0.05, 0.85), (7.2, 2.63, 1.4), WHITE, rot=(0, -8, 0), ch=0.01)
    k.frus(8, 0.22, 0.26, 0.7, (3.6, 2.95, 1.9), (190, 230, 250), alpha=0.6, cast=False)
    k.frus(8, 0.15, 0.13, 0.35, (-6.0, 2.78, 1.7), WHITE)
    k.cbox((1.4, 0.1, 1.0), (-8.0, 2.65, 1.5), (90, 140, 230), rot=(0, -10, 0), ch=0.02)


def _gallery(k):
    # bar rail z 6 with spindles + swinging gate gap at |x| < 1.2
    for s in (-1, 1):
        a, b = s * 1.3, s * 12.8
        c, L = (a + b) / 2, abs(b - a)
        k.cbox((L, 0.3, 0.45), (c, 3.0, 6.0), WOOD_D, ch=0.08)
        k.cbox((L, 0.3, 0.35), (c, 0.2, 6.0), WOOD_D, ch=0.08)
        n = int(L / 0.55)
        for i in range(n):
            x = min(a, b) + (i + 0.5) * L / n
            k.frus(6, 0.08, 0.1, 2.6, (x, 1.6, 6.0), WOOD_L)
        k.cbox((0.4, 3.4, 0.5), (a, 1.7, 6.0), WOOD_DD, ch=0.08)
        k.rock(11 + (s > 0), (a, 3.55, 6.0), (0.3, 0.25, 0.3), GOLD)
    # pews: 4 rows each side, z 7.6 .. 13.6, facing -Z
    for row in range(4):
        z = 7.8 + row * 1.9
        for s in (-1, 1):
            a, b = s * 1.6, s * 11.5
            c, L = (a + b) / 2, abs(b - a)
            k.cbox((L, 0.25, 1.1), (c, 1.5, z + 0.1), WOOD, ch=0.08)               # seat
            k.cbox((L, 1.9, 0.22), (c, 2.4, z + 0.7), WOOD, ch=0.08)               # back
            k.cbox((L + 0.1, 0.18, 0.4), (c, 3.38, z + 0.7), WOOD_D, ch=0.06)
            for ex in (a, b):
                k.cbox((0.22, 3.2, 1.4), (ex, 1.6, z + 0.35), WOOD_D, ch=0.1)
                k.rock(20 + row * 2 + (s > 0), (ex, 3.3, z + 0.35), (0.2, 0.2, 0.2), WOOD_DD)


def easel_items():
    if 'easel' in _C:
        return list(_C['easel'])
    k = Kit('easel')
    x, _, z = COURT['easel']
    M = trans(x, 0, z) @ rot_y(COURT['easel_yaw'])          # local +Z = board facing
    for s in (-1, 1):
        k.strut((s * 0.9, 0, 0.35), (s * 0.15, EASEL_Y + 2.2, -0.1), 0.07, WOOD_D, n=5, M=M)
    k.strut((0, 0, -1.3), (0, EASEL_Y + 2.0, -0.15), 0.06, WOOD_D, n=5, M=M)
    by = EASEL_Y
    k.cbox((2.6, 0.18, 0.4), (0, by - 1.7, 0.18), WOOD_D, ch=0.05, M=M)                    # ledge
    k.cbox((2.5, 3.2, 0.12), (0, by, 0.12), WHITE, rot=(-8, 0, 0), ch=0.03, M=M)          # board backing
    k.quad((2.36, 2.98), M @ mat_trs((0, by, 0.2), (0, -8, 0)), _evidence_img(), 'cevidence', emit=0.12)
    for s in (-1, 1):           # tape corners
        k.cbox((0.35, 0.12, 0.02), (s * 1.08, by + 1.43, 0.03), (250, 220, 120), rot=(-8, 0, 30 * s), ch=0.01, M=M)
    _C['easel'] = k.build()
    return list(_C['easel'])


def _static():
    if 'static' in _C:
        return _C['static']
    k = Kit('court')
    _room(k)
    _bench(k)
    _witness(k)
    _podium(k)
    _tables(k)
    _gallery(k)
    items = k.build()
    _C['static'] = items
    return items


# ================================================================ gavel
BLOCK = (1.9, BENCH_TOP + 0.1, BENCH_Z - 0.6)     # beside the judge's 'r' hand (+x = screen right in front cams)
G_LEN = 1.15          # grip -> head centre
G_HEAD_R = 0.24


def _gavel_angle(t, t_slam):
    """degrees the handle is raised above horizontal (0 = head on the block)."""
    if t_slam is None:
        return None
    u = t - t_slam
    if u < -0.3:
        return 62.0 + 3.0 * math.sin(t * 3.0)
    if u < -0.08:              # anticipation: lift higher
        return 62.0 + 26.0 * ss(-0.3, -0.12, u)
    if u < 0:                  # SNAP down (3 frames)
        return 88.0 * (1 - ss(-0.08, 0.0, u)) ** 1.5
    if u < 0.06:
        return 12.0 * math.sin(math.pi * u / 0.06)
    if u < 0.16:
        return 3.0 * math.sin(math.pi * (u - 0.06) / 0.1)
    return 0.0


def _gavel_M(t, t_slam):
    a = _gavel_angle(t, t_slam)
    bx, by, bz = BLOCK
    hy = by + 0.16 + G_HEAD_R          # head centre height when resting on the block
    if a is None:                      # lying on the block, handle toward the judge's right (+x), slightly back
        return trans(bx, by + 0.16 + 0.17, bz) @ rot_y(180.0 + 25.0), 'rest'
    grip = np.array([bx - G_LEN, hy, bz])
    # frame origin = head centre, local +x = toward the grip; rotating about the grip raises the head
    return trans(*grip) @ rot_z(a) @ trans(G_LEN, 0, 0) @ rot_y(180.0), 'held'


def gavel_grip(t, t_slam=None):
    M, mode = _gavel_M(t, t_slam)
    p = M @ np.array([G_LEN if mode == 'held' else 0.95, 0, 0, 1.0])
    return tuple(float(v) for v in p[:3])


def gavel_items(t=0.0, t_slam=None):
    out = []
    bx, by, bz = BLOCK
    # sound block (static)
    out.append(SL._mi(frus_geo(10, 0.55, 0.5, 0.16), trans(bx, by + 0.08, bz), WOOD_DD))
    out.append(SL._mi(frus_geo(10, 0.42, 0.42, 0.04), trans(bx, by + 0.17, bz), WOOD_D))
    M, mode = _gavel_M(t, t_slam)
    # head: 8-gon barrel along Z with gold bands; handle along +X from the head
    H = M @ rot_x(90)
    out.append(SL._mi(frus_geo(8, G_HEAD_R, G_HEAD_R, 0.85), H, WOOD_D))
    for dz in (-0.3, 0.3):
        out.append(SL._mi(frus_geo(8, G_HEAD_R + 0.025, G_HEAD_R + 0.025, 0.07), H @ trans(0, dz, 0), GOLD))
    for dz in (-0.44, 0.44):
        out.append(SL._mi(frus_geo(8, G_HEAD_R * 0.9, G_HEAD_R * 0.9, 0.04), H @ trans(0, dz, 0), WOOD_DD))
    Hd = M @ trans(G_LEN * 0.55, 0, 0) @ rot_z(90)
    out.append(SL._mi(frus_geo(6, 0.07, 0.085, G_LEN * 0.95), Hd, WOOD_D))
    out.append(SL._mi(frus_geo(6, 0.1, 0.1, 0.1), M @ trans(G_LEN + 0.0, 0, 0) @ rot_z(90), GOLD))
    if t_slam is not None:
        u = t - t_slam
        if 0 <= u < 0.22:
            k = 1 - u / 0.22
            hp = (bx, by + 0.25, bz)
            out.append(sprite(hp, 3.2 * (0.6 + u * 3), (255, 250, 220), 0.95 * k, 'glow'))
            out.append(sprite(hp, 1.4, (255, 255, 255), k, 'glow'))
            r = rng(77, int(t_slam * 1000))
            for i in range(6):
                a = 2 * math.pi * i / 6 + r.uniform(-0.3, 0.3)
                sp = r.uniform(2.0, 3.5)
                p = (bx + math.cos(a) * sp * u, by + 0.3 + 5.0 * u - 14 * u * u, bz + math.sin(a) * sp * u)
                out.append(SL._mi(cbox_geo(0.1, 0.06, 0.16), mat_trs(p, (a * 57, u * 900, 0)), WOOD_L))
            # impact ring
            ring = 0.4 + u * 9.0
            out.append({'kind': 'cyl', 'radius': ring, 'height': 0.02, 'segments': 20, 'color': (255, 255, 240),
                        'pos': (bx, by + 0.2, bz), 'alpha': 0.5 * k, 'blend': 'add', 'unlit': True, 'cast': False})
    return out


# ================================================================ main entry
def court_items(t=0.0, gavel_t_slam=None, easel=True):
    out = list(_static())
    out += gavel_items(t, gavel_t_slam)
    if easel:
        out += easel_items()
    # dust motes drifting in the sun shafts
    for i in range(10):
        r = rng(300, i)
        x = X0 + 2.0 + r.uniform(0, 4.0)
        z = r.uniform(-12, 8)
        y = 2.0 + ((r.uniform(0, 8) + t * 0.25) % 8.0)
        out.append(sprite((x + 0.3 * math.sin(t + i), y, z), 0.22, (255, 240, 200), 0.5, 'glow'))
    return out


# ================================================================ landmarks
COURT = {
    'judge': (0.0, 0.0, -10.0), 'judge_yaw': 0.0, 'judge_seat_y': DAIS_H + 1.62,
    'block': BLOCK,
    'bench_top': BENCH_TOP, 'bench_front_z': BENCH_Z,
    'witness': (-7.6, 0.0, -7.0), 'witness_yaw': 30.0, 'witness_seat_y': 2.4,
    'podium': POD, 'podium_top': POD_TOP, 'podium_yaw': 180.0,
    'podium_leg': (-1.25, 0.0, -1.2), 'podium_leg_yaw': 180.0,
    'easel': (-3.3, 0.0, 1.2), 'easel_yaw': 150.0,
    'defendant': (5.6, 0.0, 3.2), 'defendant_yaw': 180.0, 'defendant_seat_y': 1.75,
    'cuffs': (5.6, 2.7, 1.3),
    'plaintiff_table': (-7.4, 2.6, 1.6),
    'door': (0.0, 0.0, 15.0),
    'entry_path': [(0.0, 0.0, 14.5), (0.0, 0.0, 6.5), (0.0, 0.0, 1.0), (-1.25, 0.0, -1.2)],
    'gallery_seats': [(s * (3.0 + i * 2.2), 0.0, 7.9 + row * 1.9) for row in range(4) for s in (-1, 1)
                      for i in range(3)],     # sit seat_y 1.62, yaw 180
    'gallery_seat_y': 1.62,
    'bailiff': (-3.0, 0.0, -6.2), 'bailiff_yaw': 160.0,
    'floor_y': 0.0,
}
_e = np.array(COURT['easel'])
_ey = math.radians(COURT['easel_yaw'])
COURT['easel_board'] = (float(_e[0] + math.sin(_ey) * 0.2), EASEL_Y, float(_e[2] + math.cos(_ey) * 0.2))


# ================================================================ look
def court_look(center=None, radius=22):
    return {'sky': {'top': (120, 190, 250), 'horizon': (220, 240, 255), 'bottom': (200, 220, 240)},
            'light': {'dir': (0.55, -1.0, -0.35), 'ambient': 0.64, 'key': 0.46, 'color': (255, 236, 200),
                      'ambient_color': (255, 236, 214)},
            'shadows': {'strength': 0.36, 'radius': radius, 'soft': 1.2,
                        'center': tuple(center) if center is not None else (0.0, 0.0, -2.0)},
            'post': {'bloom': 0.32, 'vignette': 0.24, 'grade': (255, 246, 230), 'saturation': 1.14}}


# ================================================================ cameras
CAMS = {
    'wide': {'pos': (3.2, 9.2, 15.2), 'target': (0.0, 3.6, -6.0), 'fov': 62},
    'podium': {'pos': (0.9, 2.3, -7.0), 'target': (-1.8, 1.1, -0.4), 'fov': 46},
    'bench_low': {'pos': (1.5, 3.3, -2.8), 'target': (0.9, 5.7, -9.6), 'fov': 46},
    'defendant': {'pos': (5.2, 4.3, -1.6), 'target': (5.6, 3.3, 3.0), 'fov': 42},
    'door': {'pos': (-2.6, 4.6, 4.0), 'target': (0.0, 2.4, 14.0), 'fov': 56},
}


if __name__ == '__main__':
    import time
    t0 = time.time()
    a = court_items(0.3)
    print('court', len(a), f'{time.time() - t0:.2f}s')
    t0 = time.time()
    a = court_items(0.4, 0.4)
    print('court2', len(a), f'{time.time() - t0:.3f}s')
