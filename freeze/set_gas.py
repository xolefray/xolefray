"""set_gas.py - BRAIN FREEZE film: the GAS-STATION CONVENIENCE STORE (S01-S04).  Low-poly, FLAT-SHADED, faceted
(chamfered boxes, n-gon frusta, convex-hull bags/rocks, all engine 'mesh' items grouped by colour), warm-lit
(cream + red/yellow brand stripes, warm fluorescent panels) so the flash-freeze to glossy cyan ice pops.

CONTRACT
    gas_items(t=0.0, frozen=0.0, freeze_origin=None, doors=0.0, t_kick=None, soda_t=None, outside=True,
              blocks=True, ceiling=True) -> [items]   fresh list, ~1000-1300 items:
            cached store (floor, walls, 3 snack gondolas, wall shelves, coolers, counter + register, slushie
            machine, ceiling panels, windows, outside pumps) + animated bits (slushie drums spin with t) +
            front doors (doors 0..1 open, t_kick = s since the kick -> glass shards) + the soda-can pyramid
            (soda_t = s since the SWAT hit it, None = standing).
            frozen 0..1 = the FLASH-FREEZE as a radial wave from freeze_origin (default GAS['mouth']): every
            item's colour goes to glossy pale-cyan ice by its distance (k = wave_k(pos, frozen, origin)); textures
            get iced too; icicles grow on shelf/counter/cooler edges + ceiling panels, ice spikes burst from the
            floor, floor tiles frost over, and (blocks=True) each gondola / the counter gets a translucent faceted
            ICE BLOCK shell.  frozen=1 -> everything frozen.  ceiling=False drops the ceiling (top-down cams).
    wave_k(pos, frozen, origin=None) -> 0..1    the wave value at a world point: use it for characters, e.g.
            toon.avatar_items('p3', dict(pose, frost=wave_k(GAS['cashier'], frozen)))
    ice(items, frozen, origin=None) -> items     apply the same wave to ANY extra items (props, SWAT, cans ...).
    ice_item(it, k) -> item                      one item to ice (k 0..1).
    frozen_block(lo, hi, k=1.0, seed=0) -> [items]   translucent faceted ice block over the box lo..hi (world
            xyz corners) + glints; k 0..1 grows it.  cashier_block(k) = the block sized for the cashier spot.
    doors_items(open=0.0, t_kick=None) -> [items]   the glass double doors (leaves swing INTO the store, 0..100
            deg) + flying glass + frame bits when t_kick (s since the kick) is given.  door_kick(t) -> open value.
    soda_stack(t_hit=None, origin=GAS['soda_stack'], dir=None) -> [items]   jumbo-can pyramid (5 rows, 2 deep,
            30 cans + 3 two-litre bottles on top).  t_hit = s since the hit -> deterministic bowling-pin scatter
            (fly, tumble, bounce, roll, settle lying down by ~1.6 s).  dir = hit direction (default = slide dir).
    swat_slide_pose(k, lane=0.0, style_yaw=None) -> pose  stiff horizontal SWAT (toon.plank, face down, head
            first) at fraction k 0..1 along GAS['swat_slide']; lane offsets sideways (units).  k=1 = at the stack.
    flashbang_pos(k) -> (x,y,z)   point on the flashbang arc (GAS['flashbang_path']: start -> end, apex +3.2).
    gas_look(frozen=0.0, center=None, radius=24, strength=None) -> look dict (warm interior -> cold cyan).
    GAS (landmarks), CAMS: aisle_wide, milo_close, milo_medium, door, slide, freeze_wide.

LAYOUT  (Y up, floor y 0; avatar 5.3 tall; store x -14..14, z -20 (back) .. 12 (front), ceiling y 10)
    Back wall z -20: COOLERS (6 glass doors, x -13..3.6) + the SLUSHIE counter (x 5..13, top y 3.0) with the
        machine centred at x 8.5 (3 drums: blue, red, blue; drum centres y ~5.3).
    Milo stands in front of the machine facing the store front (+Z, yaw 0): GAS['milo'] = (8.5, 0, -15.2).
    Gondolas (double-sided, 4 shelves, top y 4.6): x centres -8.5, -3.0, 2.5, z -14..-3.  Wall shelves at x -14.
    Cashier counter along Z at x 8.6 (z -6..3, top y 3.1), register on it; cashier behind at GAS['cashier']
        (11.2, 0, -1.5) facing -X (yaw -90); cigarette/lottery wall at x 14.
    Front wall z 12: windows (x -14..1 and 5..14), glass double DOORS x 1..5 (GAS['door'] = (3, 0, 12)).
    Soda pyramid end-cap at GAS['soda_stack'] (-1.6, 0, 1.8) (in front of the middle gondola).
    SWAT slide path GAS['swat_slide'] = [(3.2, 0, 9.5) ... (-1.0, 0, 3.4)] (door -> stack).
    Outside (z > 12): forecourt, canopy (y 11) with lights, 2 pump islands, road, dusk sky.

RECIPES
    S01 sip:      items = gas_items(t) + toon.avatar_items('milo', dict(pos=GAS['milo'], yaw=0, ...));
                  {'cam': CAMS['milo_close'], **gas_look(0, center=GAS['milo'])}
    S03 freeze:   f = clamp((t - t0) / 0.6) (0.5-0.8 s sweep); items = gas_items(t, frozen=f) + milo +
                  toon.avatar_items('p3', dict(cashier_pose, frost=wave_k(GAS['cashier'], f))) +
                  cashier_block(wave_k(GAS['cashier'], f)); look gas_look(f); cam 'freeze_wide' or 'aisle_wide'.
    SWAT kick:    gas_items(t, frozen=1, doors=door_kick(t - tk), t_kick=t - tk) + SWAT at GAS['swat_in']; cam 'door'.
    Slide:        toon.avatar_items('swat1', swat_slide_pose(k)) (+ ice(..., 1) if you want them frosted) +
                  gas_items(t, frozen=1, doors=1, soda_t=t - t_hit); cam 'slide'.
    Flashbang:    props at flashbang_pos(k) (k 0..1), end = GAS['flashbang_path'][1] (in front of Milo).
CAVEATS
    The SWAT and the cashier are NOT frozen by gas_items: use wave_k / ice() yourself.  Ice-block shells are
    alpha items (sorted): keep characters out of them except the cashier block.  Outside items stay unfrozen.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m
import set_launch as SL
import toon

I4 = np.eye(4)
G = SL.G
cbox_geo, frus_geo, rock_geo, _hull, sprite, _align_y = (SL.cbox_geo, SL.frus_geo, SL.rock_geo, SL._hull,
                                                         SL.sprite, SL._align_y)

# ---------------------------------------------------------------- dimensions
X0, X1, Z0, Z1, CEIL = -14.0, 14.0, -20.0, 12.0, 10.0
GOND_X = (-8.5, -3.0, 2.5)
GOND_Z = (-14.0, -3.0)
GOND_W = 2.3
SHELF_Y = (0.45, 1.5, 2.55, 3.6)
GOND_TOP = 4.6
DOOR_X0, DOOR_X1 = 1.0, 5.0
DOOR_H = 7.4
WIN_Y0, WIN_Y1 = 1.2, 8.0
CNT_X, CNT_Z0, CNT_Z1, CNT_TOP = 8.6, -6.0, 3.0, 3.1
SL_CNT_TOP = 3.0
SLUSH_X = 8.5

# ---------------------------------------------------------------- palette (warm)
CREAM = (240, 226, 198)
CREAM_D = (214, 196, 166)
BRAND_R = (214, 46, 40)
BRAND_R_D = (168, 32, 32)
BRAND_Y = (255, 196, 40)
TILE_A = (238, 226, 200)
TILE_B = (176, 92, 70)
STEEL = (184, 188, 196)
STEEL_D = (110, 114, 126)
DARK = (54, 52, 60)
WOOD = (176, 120, 72)
GLASS = (170, 214, 240)
INK = (34, 30, 40)
PROD = [(232, 52, 48), (255, 200, 40), (250, 128, 30), (46, 110, 220), (60, 170, 80), (150, 70, 190),
        (246, 110, 160), (40, 180, 200), (250, 240, 230)]
CAN_COLS = [(220, 40, 44), (40, 100, 220), (60, 170, 70), (250, 150, 30)]
SLUSH_B = (40, 150, 255)
SLUSH_R = (255, 50, 70)

# ice ramp
ICE_D = (64, 136, 210)
ICE_L = (226, 248, 255)
ICE_GLOW = (150, 235, 255)

_C = {}
_TEX = {}


def _rng(*k):
    return np.random.default_rng([4141] + [int(v) & 0x7fffffff for v in k])


def _mix(a, b, k):
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def _sh(c, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in c)


def _cl(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def _ss(e0, e1, x):
    u = _cl((x - e0) / (e1 - e0))
    return u * u * (3 - 2 * u)


def _font(n):
    for p in ('/usr/share/fonts/opentype/inter/InterDisplay-Black.otf',
              '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        try:
            return ImageFont.truetype(p, int(n))
        except OSError:
            pass
    return ImageFont.load_default()


def _tex(key, fn):
    if key not in _TEX:
        _TEX[key] = fn()
    return _TEX[key]


def _c4(c, a=255):
    return (int(c[0]), int(c[1]), int(c[2]), a)


def _text_img(key, W, H, text, bg, fg, outline=None, size=None, border=None):
    def f():
        im = Image.new('RGBA', (W, H), _c4(bg) if bg else (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        s = size or int(H * 0.62)
        fn = _font(s)
        while d.textlength(text, font=fn) > W * 0.9 and s > 8:
            s -= 2
            fn = _font(s)
        kw = {}
        if outline:
            kw = {'stroke_width': max(2, s // 14), 'stroke_fill': _c4(outline)}
        d.text((W / 2, H / 2), text, font=fn, fill=_c4(fg), anchor='mm', **kw)
        if border:
            d.rectangle((3, 3, W - 4, H - 4), outline=_c4(border), width=max(4, H // 16))
        return im
    return _tex(key, f)


# ================================================================ mesh merging (one colour per item)
class Bucket:
    """Collect (geo, M) per colour; emit one merged mesh item per colour, verts relative to `center`."""

    def __init__(self, key, center):
        self.key = key
        self.c = np.asarray(center, float)
        self.parts = {}

    def add(self, geo, M, color):
        self.parts.setdefault(tuple(int(v) for v in color), []).append((geo, np.asarray(M, float)))

    def cbox(self, M, size, pos, color, rot=(0, 0, 0), ch=None):
        self.add(cbox_geo(*size, ch=ch), M @ mat_trs(pos, rot), color)

    def emit(self, out, **kw):
        for ci, (col, parts) in enumerate(sorted(self.parts.items())):
            key = ('gas_m',) + tuple(self.key) + (col,)
            g = SL._GEO.get(key)
            if g is None:
                V, F = [], []
                for (gk, gv, gf), M in parts:
                    v = np.c_[gv, np.ones(len(gv))] @ M.T
                    v = v[:, :3] - self.c
                    o = len(V)
                    V.extend(v.tolist())
                    F.extend([[o + i for i in face] for face in gf])
                g = (key, np.asarray(V, float), F)
                SL._GEO[key] = g
            it = SL._mi(g, trans(*self.c), col)
            it.update(kw)
            out.append(it)
        return out


def _bag_geo(w, h, d):
    w, h, d = round(w, 2), round(h, 2), round(d, 2)
    pts = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            pts += [(sx * w * 0.46, 0.0, sz * d * 0.32), (sx * w * 0.5, h * 0.42, sz * d * 0.5),
                    (sx * w * 0.47, h * 0.8, sz * d * 0.3), (sx * w * 0.5, h, sz * 0.03)]
    pts += [(0, h * 0.5, d * 0.56), (0, h * 0.5, -d * 0.56)]
    return _hull(('gbag', w, h, d), pts)


# ================================================================ textures
def _floor_tex(lv):
    """4x4 checker tiles (1 unit each) for a 4x4 floor chunk; lv 0..4 = frost level."""
    def f():
        N = 256
        im = Image.new('RGBA', (N, N))
        d = ImageDraw.Draw(im)
        c = N // 4
        fk = lv / 4.0
        for i in range(4):
            for j in range(4):
                base = TILE_A if (i + j) % 2 == 0 else TILE_B
                lum = sum(base) / 765
                ice = _mix(ICE_D, ICE_L, 0.35 + 0.75 * lum)
                col = _mix(base, ice, fk)
                d.rectangle((i * c, j * c, i * c + c - 1, j * c + c - 1), fill=_c4(col))
                d.rectangle((i * c, j * c, i * c + c - 1, j * c + c - 1), outline=_c4(_sh(col, 0.86)), width=2)
        if lv:
            r = _rng(91, lv)
            for k in range(int(10 * fk)):      # frost streaks / crystals
                x, y = r.uniform(0, N), r.uniform(0, N)
                a = r.uniform(0, 6.28)
                L = r.uniform(20, 70)
                for b in range(3):
                    aa = a + b * 2.094
                    d.line((x, y, x + L * math.cos(aa), y + L * math.sin(aa)), fill=(250, 254, 255, 200), width=3)
        return im
    return _tex(('gfloor', lv), f)


def _ceil_tex():
    def f():
        N = 128
        im = Image.new('RGBA', (N, N), _c4((232, 226, 212)))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, N - 1, N - 1), outline=_c4((180, 172, 160)), width=4)
        return im
    return _tex('gceil', f)


def _sign_img(key, text, bg, fg, W=512, H=128, outline=None, border=None):
    return _text_img(('gsign', key), W, H, text, bg, fg, outline=outline, border=border)


def _poster_img(k):
    def f():
        W, H = 256, 340
        cols = [((255, 210, 40), (220, 40, 40), 'HOT\nDOGS\n2/$3'), ((40, 120, 230), (255, 255, 255), 'ICE\nCOLD\nSODA'),
                ((220, 40, 40), (255, 220, 60), 'SLUSH\n99c')][k]
        im = Image.new('RGBA', (W, H), _c4(cols[0]))
        d = ImageDraw.Draw(im)
        d.rectangle((8, 8, W - 9, H - 9), outline=_c4(cols[1]), width=10)
        fn = _font(70)
        d.multiline_text((W / 2, H / 2), cols[2], font=fn, fill=_c4(cols[1]), anchor='mm', align='center',
                         spacing=4, stroke_width=3, stroke_fill=_c4(INK))
        return im
    return _tex(('gposter', k), f)


def _cig_img():
    def f():
        W, H = 512, 256
        im = Image.new('RGBA', (W, H), _c4((60, 46, 40)))
        d = ImageDraw.Draw(im)
        r = _rng(5, 5)
        for j in range(5):
            for i in range(14):
                c = PROD[int(r.integers(0, len(PROD)))]
                x0, y0 = 8 + i * 36, 10 + j * 48
                d.rectangle((x0, y0, x0 + 30, y0 + 38), fill=_c4(c))
                d.rectangle((x0, y0 + 24, x0 + 30, y0 + 38), fill=_c4((250, 250, 245)))
        return im
    return _tex('gcig', f)


def _screen_img():
    def f():
        im = Image.new('RGBA', (128, 96), _c4((40, 200, 140)))
        d = ImageDraw.Draw(im)
        d.text((64, 30), '$4.99', font=_font(30), fill=_c4((10, 40, 30)), anchor='mm')
        d.rectangle((10, 60, 118, 70), fill=_c4((10, 60, 40)))
        return im
    return _tex('gscreen', f)


def _ice_img(img, key, lv):
    """Iced copy of a texture (lv 1..2), cached by (key, lv)."""
    kk = ('gice', key, lv)
    if kk in _TEX:
        return _TEX[kk]
    a = np.asarray(img.convert('RGBA')).astype(float)
    lum = (a[..., 0] * 0.3 + a[..., 1] * 0.55 + a[..., 2] * 0.15) / 255.0
    u = np.clip(0.35 + 0.75 * lum, 0, 1)[..., None]
    ice = np.array(ICE_D, float) + (np.array(ICE_L, float) - np.array(ICE_D, float)) * u
    k = 0.55 if lv == 1 else 0.9
    out = a.copy()
    out[..., :3] = a[..., :3] * (1 - k) + ice * k
    im = Image.fromarray(out.clip(0, 255).astype(np.uint8), 'RGBA')
    _TEX[kk] = im
    return im


# ================================================================ freeze wave
def _origin(o):
    return np.asarray(GAS['mouth'] if o is None else o, float)


WAVE_BAND = 5.0
WAVE_REACH = 46.0


def wave_k(pos, frozen, origin=None):
    """0..1 ice amount at world point pos for the freeze wave (front at frozen * WAVE_REACH from origin)."""
    if frozen <= 0:
        return 0.0
    if frozen >= 1:
        return 1.0
    d = float(np.linalg.norm(np.asarray(pos, float) - _origin(origin)))
    return _ss(0.0, 1.0, (frozen * WAVE_REACH - d) / WAVE_BAND)


def _center(it):
    m = it.get('m')
    if m is not None:
        return np.asarray(m)[:3, 3]
    return np.asarray(it.get('pos', (0, 0, 0)), float)


def _ice_col(c, k):
    lum = (c[0] * 0.3 + c[1] * 0.55 + c[2] * 0.15) / 255.0
    ice = _mix(ICE_D, ICE_L, _cl(0.1 + 0.95 * lum))
    return _mix(c, ice, k)


def ice_item(it, k):
    if k <= 0.001 or it.get('noice'):
        return it
    it = dict(it)
    if it.get('blend') == 'add':
        if 'color' in it:
            it['color'] = _mix(it['color'], ICE_GLOW, k)
        return it
    if it.get('color') is not None:
        it['color'] = _ice_col(it['color'], k)
    lv = 0 if k < 0.3 else (1 if k < 0.7 else 2)
    if lv:
        if it.get('img') is not None and not it.get('billboard'):
            it['img'] = _ice_img(it['img'], it.get('tex_key'), lv)
            it['tex_key'] = ('gice', it.get('tex_key'), lv)
        if it.get('tex'):
            tk = it.get('tex_key')
            it['tex'] = {f: (_ice_img(im, (tk, f), lv) if im is not None else None) for f, im in it['tex'].items()}
            it['tex_key'] = ('gice', tk, lv)
    if not it.get('alpha'):
        it['emit'] = max(float(it.get('emit', 0.0)), 0.07 * k)
    return it


def ice(items, frozen, origin=None):
    if frozen <= 0:
        return list(items)
    o = _origin(origin)
    out = []
    for it in items:
        k = 1.0 if frozen >= 1 else wave_k(_center(it), frozen, o)
        out.append(ice_item(it, k))
    return out


# ================================================================ static store
def _gondola(out, gx, gi):
    """Double-sided snack gondola centred x=gx along Z; products merged per (segment, colour)."""
    z0, z1 = GOND_Z
    L = z1 - z0
    g = G(items=out)
    g.cbox((0.25, GOND_TOP, L), (gx, GOND_TOP / 2, (z0 + z1) / 2), CREAM_D, ch=0.06)       # spine
    g.cbox((GOND_W, 0.4, L), (gx, 0.2, (z0 + z1) / 2), BRAND_R_D, ch=0.08)                  # kick base
    g.cbox((GOND_W + 0.2, 0.18, L + 0.2), (gx, GOND_TOP, (z0 + z1) / 2), BRAND_R, ch=0.06)  # top cap
    for zz in (z0, z1):                                                                       # end uprights
        g.cbox((GOND_W, GOND_TOP, 0.18), (gx, GOND_TOP / 2, zz), CREAM_D, ch=0.05)
    out.append({'kind': 'quad', 'size': (1.7, 2.25), 'img': _poster_img(gi % 3), 'tex_key': ('gposter', gi % 3),
                'm': trans(gx, 2.9, z1 + 0.1), 'cast': False})
    g.cbox((GOND_W - 0.1, 1.2, 0.5), (gx, 0.6, z1 + 0.3), BRAND_Y, ch=0.08)                    # end-cap bin
    nseg = 4
    sl = L / nseg
    for s in (-1, 1):
        for si in range(nseg):
            zc = z0 + (si + 0.5) * sl
            xc = gx + s * GOND_W * 0.3
            B = Bucket(('gond', gi, s, si), (xc, 2.2, zc))
            M = trans(gx, 0, zc) @ rot_y(90 * s)            # local +Z = outward (toward the aisle), local X = along
            r = _rng(gi, s + 5, si)
            for li, y in enumerate(SHELF_Y):
                B.cbox(M, (sl - 0.05, 0.08, 1.05), (0, y, 0.62), (236, 232, 222), ch=0.03)     # shelf board
                B.cbox(M, (sl - 0.05, 0.16, 0.05), (0, y - 0.02, 1.16), BRAND_Y if li % 2 else BRAND_R, ch=0.02)
                x = -sl / 2 + 0.08
                kind = int(r.integers(0, 3))
                col0 = PROD[int(r.integers(0, len(PROD)))]
                while x < sl / 2 - 0.3:
                    if kind == 0:      # cereal-ish boxes
                        w, h = r.uniform(0.42, 0.55), r.uniform(0.6, 0.85)
                        col = col0 if r.random() < 0.6 else PROD[int(r.integers(0, len(PROD)))]
                        B.cbox(M, (w, h, 0.75), (x + w / 2, y + 0.04 + h / 2, 0.55), col, ch=0.05)
                        B.cbox(M, (w * 0.7, h * 0.3, 0.04), (x + w / 2, y + 0.04 + h * 0.62, 0.94),
                               (250, 246, 236) if sum(col) < 600 else BRAND_R, ch=0.01)
                    elif kind == 1:    # chip bags
                        w, h = r.uniform(0.48, 0.6), r.uniform(0.7, 0.88)
                        col = col0 if r.random() < 0.7 else PROD[int(r.integers(0, len(PROD)))]
                        for dz in (0.75, 0.38):
                            B.add(_bag_geo(w, h, 0.34), M @ trans(x + w / 2, y + 0.04, dz) @ rot_z(r.uniform(-4, 4)),
                                  col if dz > 0.5 else _sh(col, 0.85))
                    else:              # bottles / cans
                        w, h = 0.3, r.uniform(0.55, 0.8)
                        col = col0
                        for dz in (0.85, 0.5):
                            B.add(frus_geo(6, 0.14, 0.12, h), M @ trans(x + w / 2, y + 0.04 + h / 2, dz), col)
                            B.add(frus_geo(6, 0.06, 0.05, 0.14), M @ trans(x + w / 2, y + 0.04 + h + 0.07, dz),
                                  (250, 250, 250))
                    x += w + 0.04
            B.emit(out)


def _wall_shelf(out):
    """Wall shelving along the left wall (x = X0), facing +X: candy/snacks."""
    z0, z1 = -14.0, 6.0
    L = z1 - z0
    nseg = 5
    sl = L / nseg
    g = G(items=out)
    g.cbox((0.3, 5.4, L), (X0 + 0.15, 2.7, (z0 + z1) / 2), CREAM_D, ch=0.05)
    g.cbox((1.3, 0.4, L), (X0 + 0.65, 0.2, (z0 + z1) / 2), BRAND_R_D, ch=0.06)
    for si in range(nseg):
        zc = z0 + (si + 0.5) * sl
        B = Bucket(('wall', si), (X0 + 0.8, 2.6, zc))
        M = trans(X0 + 0.3, 0, zc) @ rot_y(90)
        r = _rng(77, si)
        for li, y in enumerate((0.45, 1.5, 2.55, 3.6, 4.65)):
            B.cbox(M, (sl - 0.05, 0.08, 1.05), (0, y, 0.52), (236, 232, 222), ch=0.03)
            B.cbox(M, (sl - 0.05, 0.16, 0.05), (0, y - 0.02, 1.05), BRAND_Y if li % 2 else BRAND_R, ch=0.02)
            x = -sl / 2 + 0.08
            col0 = PROD[int(r.integers(0, len(PROD)))]
            while x < sl / 2 - 0.3:
                w, h = r.uniform(0.38, 0.5), r.uniform(0.5, 0.8)
                col = col0 if r.random() < 0.5 else PROD[int(r.integers(0, len(PROD)))]
                if r.random() < 0.5:
                    B.add(_bag_geo(w, h, 0.32), M @ trans(x + w / 2, y + 0.04, 0.6), col)
                else:
                    B.cbox(M, (w, h, 0.6), (x + w / 2, y + 0.04 + h / 2, 0.5), col, ch=0.04)
                x += w + 0.05
        B.emit(out)


def _coolers(out):
    """Back-wall drink coolers: 6 doors (x -13..3.6), lit interior, bottles, glass doors (alpha)."""
    g = G(items=out)
    x0, x1 = -13.0, 3.6
    n = 6
    dw = (x1 - x0) / n
    zf = Z0 + 2.0              # glass plane
    g.cbox((x1 - x0 + 0.6, 8.0, 2.2), ((x0 + x1) / 2, 4.0, Z0 + 0.95), STEEL_D, ch=0.1)   # cabinet shell
    g.cbox((x1 - x0 + 0.8, 1.3, 2.4), ((x0 + x1) / 2, 7.9, Z0 + 1.1), BRAND_R, ch=0.12)  # header
    out.append({'kind': 'quad', 'size': (9.0, 1.0), 'img': _sign_img('cold', 'ICE COLD DRINKS', BRAND_R, (255, 255, 255)),
                'tex_key': ('gsign', 'cold'), 'm': trans((x0 + x1) / 2, 7.9, Z0 + 2.32), 'cast': False})
    for i in range(n):
        xc = x0 + (i + 0.5) * dw
        g.cbox((dw - 0.25, 6.3, 0.1), (xc, 3.95, Z0 + 0.1), (250, 250, 244), emit=0.55, cast=False)  # lit back
        B = Bucket(('cool', i), (xc, 3.9, Z0 + 1.0))
        r = _rng(33, i)
        for li, y in enumerate((1.0, 2.55, 4.1, 5.65)):
            B.cbox(I4, (dw - 0.3, 0.07, 1.5), (xc, y, Z0 + 1.0), (210, 214, 222), ch=0.02)
            col = CAN_COLS[int(r.integers(0, 4))] if r.random() < 0.6 else PROD[int(r.integers(0, len(PROD)))]
            nb = 5
            for b in range(nb):
                bx = xc - (dw - 0.6) / 2 + b * (dw - 0.6) / (nb - 1)
                h = 0.9 if li % 2 == 0 else 0.62
                B.add(frus_geo(6, 0.15, 0.13, h), trans(bx, y + 0.04 + h / 2, Z0 + 1.35), col)
                B.add(frus_geo(6, 0.07, 0.05, 0.2), trans(bx, y + 0.04 + h + 0.1, Z0 + 1.35), _sh(col, 0.7))
        B.emit(out)
        # door frame + glass + handle
        g.cbox((0.16, 6.6, 0.2), (xc - dw / 2 + 0.08, 4.0, zf), DARK, ch=0.04)
        g.cbox((dw, 0.2, 0.2), (xc, 0.75, zf), DARK, ch=0.04)
        g.cbox((dw, 0.2, 0.2), (xc, 7.2, zf), DARK, ch=0.04)
        g.cbox((0.12, 2.0, 0.12), (xc + dw / 2 - 0.4, 4.0, zf + 0.18), (220, 224, 232), ch=0.03)
        out.append({'kind': 'box', 'size': (dw - 0.2, 6.3, 0.04), 'color': (200, 230, 250), 'bevel': False,
                    'm': trans(xc, 3.95, zf), 'alpha': 0.22, 'cast': False, 'emit': 0.1})
    g.cbox((0.16, 6.6, 0.2), (x1, 4.0, zf), DARK, ch=0.04)


def _slushie_static(out):
    """Back counter + the machine body (drums are animated, see _slushie_drums)."""
    g = G(items=out)
    cx, cz = 9.0, Z0 + 1.3
    g.cbox((8.0, SL_CNT_TOP, 2.6), (cx, SL_CNT_TOP / 2, cz), BRAND_R, ch=0.12)                  # counter body
    g.cbox((8.2, 0.12, 2.8), (cx, SL_CNT_TOP + 0.06, cz), (236, 232, 222), ch=0.04)               # top
    g.cbox((8.04, 0.3, 2.64), (cx, 0.15, cz), BRAND_R_D, ch=0.05)
    g.cbox((8.04, 0.2, 0.05), (cx, 2.2, cz + 1.31), BRAND_Y, ch=0.02)
    # cup dispensers + lids at the right end
    for i, (x, h, c) in enumerate([(12.0, 1.4, (250, 250, 250)), (12.5, 1.1, (60, 160, 255)), (11.5, 1.0, BRAND_R)]):
        g.frus(8, 0.22, 0.26, h, (x, SL_CNT_TOP + 0.12 + h / 2, cz + 0.4), c)
    # straws cup
    g.frus(8, 0.2, 0.24, 0.6, (5.8, SL_CNT_TOP + 0.42, cz + 0.4), (220, 220, 230))
    for i in range(6):
        g.strut((5.8 + 0.05 * math.cos(i), SL_CNT_TOP + 0.5, cz + 0.4 + 0.05 * math.sin(i)),
                (5.8 + 0.2 * math.cos(i), SL_CNT_TOP + 1.3, cz + 0.4 + 0.2 * math.sin(i)), 0.025,
                [BRAND_R, (60, 160, 255), BRAND_Y][i % 3], n=4)
    # machine body: base cabinet + back tower + lit header
    mx = SLUSH_X
    mz = Z0 + 1.1
    y0 = SL_CNT_TOP + 0.12
    g.cbox((4.4, 1.2, 2.1), (mx, y0 + 0.6, mz), STEEL, ch=0.12)
    g.cbox((4.4, 3.6, 0.6), (mx, y0 + 1.8, mz - 0.75), STEEL_D, ch=0.1)
    g.cbox((4.6, 0.9, 1.0), (mx, y0 + 3.85, mz - 0.4), (36, 40, 60), ch=0.12)
    out.append({'kind': 'quad', 'size': (4.2, 0.75), 'img': _sign_img('slush', 'SLUSH!', (36, 40, 60), (120, 220, 255),
                outline=(255, 60, 80)), 'tex_key': ('gsign', 'slush'), 'm': trans(mx, y0 + 3.85, mz + 0.115),
                'cast': False, 'emit': 0.9, 'unlit': True})
    g.cbox((4.4, 0.12, 1.0), (mx, y0 + 0.06, mz + 1.4), DARK, ch=0.03)                        # drip tray
    for i in range(3):
        x = mx + (i - 1) * 1.45
        g.cbox((0.35, 0.4, 0.3), (x, y0 + 1.0, mz + 1.15), (60, 60, 70), ch=0.05)               # spout
        g.cbox((0.12, 0.5, 0.12), (x, y0 + 1.35, mz + 1.35), (30, 30, 34), rot=(0, -20, 0), ch=0.03)  # handle
        g.frus(6, 0.08, 0.1, 0.18, (x, y0 + 1.65, mz + 1.45), BRAND_R if i == 1 else (40, 140, 255))


DRUM_COLS = (SLUSH_B, SLUSH_R, SLUSH_B)


def _slushie_drums(t):
    out = []
    g = G(items=out)
    mx = SLUSH_X
    mz = Z0 + 1.1
    y0 = SL_CNT_TOP + 0.12
    for i in range(3):
        x = mx + (i - 1) * 1.45
        yc = y0 + 2.35
        col = DRUM_COLS[i]
        R = trans(x, yc, mz + 0.25) @ rot_x(90)          # local Y = world +Z (toward the front)
        # slush body (faceted, glowing), drum ring + lid
        g.mesh(frus_geo(8, 0.6, 0.56, 1.5), color=col, M=R, emit=0.45)
        ang = (t * 160.0 * (1 if i != 1 else -1)) % 45.0
        for b in range(4):                                 # auger swirl bands rotating about the drum axis
            a = ang + b * 90.0 + 22.5 * (b % 2)
            M = R @ rot_y(a) @ trans(0, 0, 0.6) @ rot_x(-14)
            g.mesh(cbox_geo(0.16, 1.4, 0.06, ch=0.02), color=_mix(col, (255, 255, 255), 0.55), M=M, emit=0.6)
        g.mesh(frus_geo(8, 0.72, 0.7, 1.6), color=(220, 240, 255), M=R @ trans(0, 0.02, 0), alpha=0.22, cast=False)
        g.mesh(frus_geo(8, 0.76, 0.76, 0.16), color=STEEL, M=R @ trans(0, -0.78, 0))
        g.mesh(frus_geo(8, 0.75, 0.75, 0.08), color=_mix(col, (255, 255, 255), 0.3), M=R @ trans(0, 0.8, 0),
               alpha=0.35, emit=0.5, cast=False)
        g.mesh(cbox_geo(1.3, 0.3, 1.5, ch=0.08), color=(240, 240, 244), M=trans(x, yc + 0.82, mz + 0.25))   # hood
        out.append(sprite((x, yc, mz + 1.2), 3.0, col, 0.35))
    return out


def _counter(out):
    """Cashier counter along Z at x CNT_X, register, candy rack, cigarette wall."""
    g = G(items=out)
    zc = (CNT_Z0 + CNT_Z1) / 2
    L = CNT_Z1 - CNT_Z0
    g.cbox((1.8, CNT_TOP, L), (CNT_X, CNT_TOP / 2, zc), BRAND_R, ch=0.14)
    g.cbox((2.3, 0.16, L + 0.3), (CNT_X + 0.15, CNT_TOP + 0.08, zc), (236, 232, 222), ch=0.05)
    g.cbox((1.84, 0.32, L + 0.04), (CNT_X, 0.16, zc), BRAND_R_D, ch=0.05)
    g.cbox((0.05, 0.3, L), (CNT_X - 0.92, 2.2, zc), BRAND_Y, ch=0.02)
    g.cbox((0.05, 0.12, L), (CNT_X - 0.92, 1.85, zc), (255, 255, 255), ch=0.02)
    # return leg toward the wall (z = CNT_Z0 .. side) + back counter
    g.cbox((5.4, CNT_TOP, 1.6), (CNT_X + 2.6, CNT_TOP / 2, CNT_Z0 - 0.3), BRAND_R, ch=0.14)
    g.cbox((5.6, 0.16, 1.9), (CNT_X + 2.6, CNT_TOP + 0.08, CNT_Z0 - 0.3), (236, 232, 222), ch=0.05)
    # register
    rx, rz = CNT_X + 0.15, -0.6
    R = G(trans(rx, CNT_TOP + 0.16, rz) @ rot_y(-90), out)   # local +Z = toward the customer (-X)
    R.cbox((1.4, 0.4, 1.1), (0, 0.2, 0), DARK, ch=0.08)
    R.cbox((1.2, 0.18, 0.5), (0, 0.48, 0.2), (70, 70, 80), rot=(0, -12, 0), ch=0.04)          # keypad
    B = Bucket(('keys',), R.pt((0, 0.6, 0.2)))
    for i in range(4):
        for j in range(3):
            B.cbox(R.M, (0.18, 0.06, 0.1), (-0.35 + i * 0.23, 0.58 - j * 0.03, 0.05 + j * 0.13),
                   (250, 250, 250) if (i + j) % 3 else BRAND_Y, rot=(0, -12, 0), ch=0.02)
    B.emit(out)
    R.cbox((0.25, 0.8, 0.25), (0, 0.8, -0.35), DARK, ch=0.05)
    R.cbox((1.1, 0.75, 0.14), (0, 1.45, -0.3), (30, 30, 36), rot=(0, 15, 0), ch=0.05)
    R.quad((0.95, 0.6), (0, 1.47, -0.2), _screen_img(), 'gscreen', rot=(0, 15, 0), cast=False, emit=0.7, unlit=True)
    R.cbox((0.9, 0.5, 0.06), (0, 1.5, -0.42), BRAND_R, rot=(180, -15, 0), ch=0.03)            # pole sign back
    # candy rack on the customer side of the counter
    C = G(trans(CNT_X - 1.3, 0, 1.4) @ rot_y(-90), out)
    C.cbox((2.4, 2.4, 0.6), (0, 1.2, 0), STEEL_D, ch=0.06)
    B = Bucket(('candy',), C.pt((0, 1.4, 0.3)))
    r = _rng(8, 8)
    for j, y in enumerate((0.55, 1.15, 1.75)):
        for i in range(6):
            col = PROD[int(r.integers(0, len(PROD)))]
            B.cbox(C.M, (0.34, 0.42, 0.2), (-1.0 + i * 0.4, y + 0.21, 0.3), col, ch=0.04)
    B.emit(out)
    # lottery / tip jar / gum on top
    g.frus(8, 0.2, 0.24, 0.5, (CNT_X - 0.4, CNT_TOP + 0.41, 1.9), (210, 236, 250), alpha=0.5, cast=False)
    g.cbox((0.9, 0.5, 0.6), (CNT_X - 0.2, CNT_TOP + 0.41, -3.6), BRAND_Y, ch=0.06)
    # cigarette / lottery wall behind (x = X1)
    g.cbox((0.6, 4.0, 8.0), (X1 - 0.3, 5.2, -1.5), DARK, ch=0.08)
    out.append({'kind': 'quad', 'size': (7.6, 3.6), 'img': _cig_img(), 'tex_key': 'gcig',
                'm': trans(X1 - 0.62, 5.2, -1.5) @ rot_y(-90), 'cast': False})
    g.cbox((0.5, 1.0, 8.0), (X1 - 0.3, 7.8, -1.5), BRAND_Y, ch=0.1)
    out.append({'kind': 'quad', 'size': (7.0, 0.8), 'img': _sign_img('lotto', 'LOTTO * ATM * SMOKES', BRAND_Y, BRAND_R_D),
                'tex_key': ('gsign', 'lotto'), 'm': trans(X1 - 0.57, 7.8, -1.5) @ rot_y(-90), 'cast': False})


def _shell(out):
    """Floor chunks (frost texture swapped per chunk), walls, stripes, ceiling, lights, windows, posters."""
    g = G(items=out)
    # walls (segments so the freeze wave sweeps across them)
    def wall_seg(a, b, z=None, x=None):
        if z is not None:
            L = b - a
            c = (a + b) / 2
            g.cbox((L, CEIL, 0.4), (c, CEIL / 2, z), CREAM, ch=0.05, cast=False)
            g.cbox((L, 1.6, 0.5), (c, 0.8, z + (0.05 if z < 0 else -0.05)), BRAND_R, ch=0.06, cast=False)
            g.cbox((L, 0.3, 0.52), (c, 1.75, z + (0.05 if z < 0 else -0.05)), BRAND_Y, ch=0.06, cast=False)
            g.cbox((L, 0.5, 0.48), (c, CEIL - 0.6, z + (0.05 if z < 0 else -0.05)), BRAND_R, ch=0.06, cast=False)
        else:
            L = b - a
            c = (a + b) / 2
            s = 1 if x < 0 else -1
            g.cbox((0.4, CEIL, L), (x, CEIL / 2, c), CREAM, ch=0.05, cast=False)
            g.cbox((0.5, 1.6, L), (x + s * 0.05, 0.8, c), BRAND_R, ch=0.06, cast=False)
            g.cbox((0.52, 0.3, L), (x + s * 0.05, 1.75, c), BRAND_Y, ch=0.06, cast=False)
            g.cbox((0.48, 0.5, L), (x + s * 0.05, CEIL - 0.6, c), BRAND_R, ch=0.06, cast=False)
    for a in np.arange(X0, X1, 7.0):
        wall_seg(a, a + 7.0, z=Z0 - 0.2)
    for a in np.arange(Z0, Z1, 8.0):
        wall_seg(a, a + 8.0, x=X0 - 0.2)
        wall_seg(a, a + 8.0, x=X1 + 0.2)
    # front wall: posts + header + sill, glass
    zf = Z1 + 0.2
    g.cbox((X1 - X0 + 0.8, CEIL - WIN_Y1, 0.5), (0, (CEIL + WIN_Y1) / 2, zf), CREAM, ch=0.06, cast=False)
    g.cbox((X1 - X0 + 0.8, 0.5, 0.6), (0, WIN_Y1 + 0.25, zf), BRAND_R, ch=0.06, cast=False)
    for (a, b) in ((X0, DOOR_X0), (DOOR_X1, X1)):
        g.cbox((b - a, WIN_Y0, 0.5), ((a + b) / 2, WIN_Y0 / 2, zf), BRAND_R, ch=0.06, cast=False)
        n = max(1, int(round((b - a) / 4.0)))
        for i in range(n + 1):
            x = a + (b - a) * i / n
            g.cbox((0.35, WIN_Y1 - WIN_Y0, 0.4), (x, (WIN_Y0 + WIN_Y1) / 2, zf), DARK, ch=0.05, cast=False)
        out.append({'kind': 'box', 'size': (b - a, WIN_Y1 - WIN_Y0, 0.05), 'color': (190, 210, 240), 'bevel': False,
                    'm': trans((a + b) / 2, (WIN_Y0 + WIN_Y1) / 2, zf), 'alpha': 0.16, 'cast': False})
    g.cbox((0.4, CEIL, 0.5), (DOOR_X0 - 0.2, CEIL / 2, zf), DARK, ch=0.05, cast=False)
    g.cbox((0.4, CEIL, 0.5), (DOOR_X1 + 0.2, CEIL / 2, zf), DARK, ch=0.05, cast=False)
    g.cbox((DOOR_X1 - DOOR_X0 + 0.8, CEIL - DOOR_H, 0.5), ((DOOR_X0 + DOOR_X1) / 2, (CEIL + DOOR_H) / 2, zf),
           DARK, ch=0.05, cast=False)
    # posters + OPEN neon in the windows (seen from inside: face -Z)
    for k, x in enumerate((-11.0, -6.5, 10.5)):
        out.append({'kind': 'quad', 'size': (2.2, 2.9), 'img': _poster_img(k), 'tex_key': ('gposter', k),
                    'm': trans(x, 3.6, zf - 0.08) @ rot_y(180), 'cast': False})
    open_img = _sign_img('open', 'OPEN', None, (255, 70, 80), W=256, H=110, border=(80, 200, 255))
    out.append({'kind': 'quad', 'size': (2.2, 0.95), 'img': open_img, 'tex_key': ('gsign', 'open'),
                'm': trans(7.2, 6.3, zf - 0.1) @ rot_y(180), 'cast': False, 'emit': 1.0, 'unlit': True})
    out.append({'kind': 'quad', 'size': (2.2, 0.95), 'img': open_img, 'tex_key': ('gsign', 'open'),
                'm': trans(7.2, 6.3, zf + 0.1), 'cast': False, 'emit': 1.0, 'unlit': True})
    # ceiling: tile chunks + fluorescent panels
    ct = _ceil_tex()
    for x in np.arange(X0, X1, 7.0):
        for z in np.arange(Z0, Z1, 8.0):
            out.append({'kind': 'box', 'size': (7.0, 0.3, 8.0), 'color': (232, 226, 212), 'bevel': False,
                        'm': trans(x + 3.5, CEIL + 0.15, z + 4.0), 'cast': False, 'emit': 0.25,
                        'tex': {'bottom': ct}, 'tex_key': 'gceilb', 'ceiling': True})
    for x in (-8.5, -3.0, 2.5, 8.5):
        for z in (-15.0, -9.0, -3.0, 3.0, 9.0):
            g.cbox((1.4, 0.18, 3.6), (x, CEIL - 0.08, z), (255, 246, 214), ch=0.05, emit=1.0, cast=False,
                   ceiling=True, panel=True)
            g.cbox((1.7, 0.12, 3.9), (x, CEIL - 0.02, z), STEEL, ch=0.04, cast=False, ceiling=True)
    # hanging aisle signs
    for i, (x, txt) in enumerate(zip(GOND_X, ('CHIPS', 'CANDY', 'SNACKS'))):
        g.strut((x, CEIL, -8.5), (x, 8.3, -8.5), 0.03, DARK, n=4, cast=False)
        g.cbox((0.2, 1.0, 3.2), (x, 7.8, -8.5), BRAND_Y, ch=0.08, cast=False)
        img = _sign_img('aisle%d' % i, txt, BRAND_Y, BRAND_R_D, W=384, H=110)
        for s in (-1, 1):
            out.append({'kind': 'quad', 'size': (3.0, 0.86), 'img': img, 'tex_key': ('gsign', 'aisle%d' % i),
                        'm': trans(x + s * 0.11, 7.8, -8.5) @ rot_y(90 * s), 'cast': False})


def _floor_chunks():
    """[(center xz)] of the 4x4 floor chunks."""
    out = []
    for x in np.arange(X0, X1, 4.0):
        for z in np.arange(Z0, Z1, 4.0):
            out.append((float(x + 2.0), float(z + 2.0)))
    return out


def _floor_items(frozen, origin):
    out = []
    o = _origin(origin)
    for (x, z) in _floor_chunks():
        k = wave_k((x, 0.0, z), frozen, o)
        lv = int(round(k * 4))
        out.append({'kind': 'box', 'size': (4.0, 0.2, 4.0), 'color': TILE_A, 'bevel': False,
                    'm': trans(x, -0.1, z), 'cast': False, 'tex': {'top': _floor_tex(lv)}, 'tex_key': ('gfl', lv),
                    'noice': True})
    return out


def _outside(out):
    """Forecourt, pump islands, canopy, road, far buildings (dusk)."""
    g = G(items=out)
    g.box((200, 0.2, 120), (0, -0.25, 72), (70, 72, 84), cast=False)
    g.box((60, 0.25, 3.0), (0, -0.1, 13.6), (190, 186, 176), cast=False)                     # sidewalk
    for i in range(10):
        g.box((2.5, 0.05, 0.3), (-30 + i * 7, -0.12, 44), (240, 220, 120), cast=False)           # road dashes
    # canopy
    g.cbox((30, 1.2, 12), (0, 11.6, 25), (246, 244, 238), ch=0.2, cast=False)
    g.cbox((30.2, 0.5, 12.2), (0, 11.3, 25), BRAND_R, ch=0.1, cast=False)
    for x in (-8, 8):
        g.cbox((0.8, 11, 0.8), (x, 5.5, 25), (236, 236, 236), ch=0.1)
    for x in (-10, -4, 4, 10):
        for z in (21, 29):
            g.cbox((1.6, 0.1, 1.0), (x, 10.95, z), (255, 250, 230), emit=1.0, cast=False)
    for x in (-8, 8):                                                                          # pump islands
        g.cbox((2.2, 0.4, 8.0), (x, 0.2, 25), (210, 206, 196), ch=0.1)
        for dz in (-2.2, 2.2):
            P = G(trans(x, 0.4, 25 + dz), out)
            P.cbox((1.4, 4.4, 1.0), (0, 2.2, 0), (250, 250, 248), ch=0.12)
            P.cbox((1.5, 1.0, 1.1), (0, 4.4, 0), BRAND_R, ch=0.12)
            P.cbox((0.9, 0.7, 0.05), (0, 3.2, -0.53), (40, 60, 60), ch=0.02, emit=0.4)
            P.cbox((0.3, 0.9, 0.3), (0.5, 2.2, -0.6), DARK, ch=0.04)
            P.cbox((1.42, 0.4, 1.02), (0, 1.0, 0), BRAND_Y, ch=0.05)
    # far buildings + price sign
    r = _rng(12, 12)
    for i in range(9):
        x = -60 + i * 15 + r.uniform(-3, 3)
        h = r.uniform(8, 20)
        g.cbox((12, h, 8), (x, h / 2, 62 + r.uniform(0, 8)), _mix((70, 64, 96), (120, 90, 110), r.random()),
               ch=0.3, cast=False)
    g.cbox((0.6, 14, 0.6), (16, 7, 36), STEEL_D)
    g.cbox((5, 4.5, 0.8), (16, 15, 36), BRAND_R, ch=0.2)
    out.append({'kind': 'quad', 'size': (4.4, 1.6), 'img': _sign_img('price', 'GAS 3.99', (30, 30, 30), (255, 210, 60)),
                'tex_key': ('gsign', 'price'), 'm': trans(16, 14.4, 35.58) @ rot_y(180), 'cast': False, 'emit': 0.9,
                'unlit': True})


def _static():
    if 'static' in _C:
        return _C['static']
    out = []
    _shell(out)
    for i, x in enumerate(GOND_X):
        _gondola(out, x, i)
    _wall_shelf(out)
    _coolers(out)
    _slushie_static(out)
    _counter(out)
    # mats / trash can / hot-dog roller corner
    g = G(items=out)
    g.frus(8, 0.7, 0.8, 2.4, (-12.5, 1.2, 10.4), (60, 120, 80))
    g.frus(8, 0.84, 0.84, 0.2, (-12.5, 2.45, 10.4), DARK)
    ins = list(out)
    outs = []
    _outside(outs)
    for it in outs:
        it['outside'] = True
    _C['static'] = (ins, outs)
    return _C['static']


# ================================================================ icicles / spikes / blocks
def _icicle_spots():
    if 'icicles' in _C:
        return _C['icicles']
    r = _rng(66, 1)
    sp = []
    for x in GOND_X:                       # gondola top caps, both long edges
        for s in (-1, 1):
            z = GOND_Z[0] + 0.3
            while z < GOND_Z[1] - 0.2:
                sp.append(((x + s * (GOND_W / 2 + 0.05), GOND_TOP - 0.05, z), r.uniform(0.3, 0.9)))
                z += r.uniform(0.5, 0.9)
    z = CNT_Z0 + 0.2                        # cashier counter customer edge
    while z < CNT_Z1 - 0.2:
        sp.append(((CNT_X - 1.1, CNT_TOP, z), r.uniform(0.3, 0.8)))
        z += r.uniform(0.45, 0.8)
    x = -12.8                               # cooler header
    while x < 3.4:
        sp.append(((x, 7.25, Z0 + 2.32), r.uniform(0.4, 1.1)))
        x += r.uniform(0.5, 0.9)
    x = 5.2                                 # slushie counter
    while x < 12.8:
        sp.append(((x, SL_CNT_TOP, Z0 + 2.75), r.uniform(0.3, 0.7)))
        x += r.uniform(0.45, 0.8)
    for x in (-8.5, -3.0, 2.5, 8.5):        # ceiling panels
        for z in (-15.0, -9.0, -3.0, 3.0, 9.0):
            for k in range(4):
                sp.append(((x + r.uniform(-0.8, 0.8), CEIL - 0.15, z + r.uniform(-1.9, 1.9)), r.uniform(0.6, 1.6)))
    x = X0 + 0.5                            # front window header
    while x < X1 - 0.5:
        sp.append(((x, WIN_Y1, Z1 - 0.1), r.uniform(0.4, 1.2)))
        x += r.uniform(0.6, 1.1)
    _C['icicles'] = sp
    return sp


def _icicles(frozen, o):
    out = []
    for i, (p, L) in enumerate(_icicle_spots()):
        k = wave_k(p, frozen, o)
        g = _ss(0.25, 1.0, k)
        if g <= 0.02:
            continue
        h = L * g
        r = 0.07 + 0.09 * L
        M = trans(p[0], p[1] - h / 2, p[2]) @ rot_y(i * 47.0) @ rot_x(180) @ scale_m(1.0, h, 1.0)
        out.append(SL._mi(frus_geo(5, r, 0.0, 1.0), M, _mix(ICE_L, (255, 255, 255), 0.3), emit=0.35, cast=False))
    return out


def _spike_cluster(out, p, s, seed, col):
    r = _rng(seed, 3)
    n = 3 + int(r.integers(0, 3))
    for j in range(n):
        a = r.uniform(0, 360)
        tilt = r.uniform(5, 38) if j else r.uniform(0, 8)
        h = s * r.uniform(0.6, 1.2) * (1.4 if j == 0 else 1.0)
        M = trans(*p) @ rot_y(a) @ rot_z(tilt) @ trans(0, h / 2 - 0.05, 0) @ scale_m(1, h, 1)
        out.append(SL._mi(frus_geo(5, s * 0.22, 0.0, 1.0), M, col, emit=0.3, cast=False))


def _floor_spikes(frozen, o):
    if 'spk' not in _C:
        r = _rng(55, 5)
        pts = []
        while len(pts) < 34:
            x, z = r.uniform(X0 + 1, X1 - 1), r.uniform(Z0 + 3, Z1 - 1)
            if any(abs(x - gx) < 1.6 and GOND_Z[0] - 0.3 < z < GOND_Z[1] + 0.3 for gx in GOND_X):
                continue
            if CNT_X - 1.1 < x and CNT_Z0 - 1.2 < z < CNT_Z1:
                continue
            if abs(x - SLUSH_X) < 2.0 and z < -12.0:     # keep Milo's spot clear
                continue
            if -3.5 < x < 5.5 and z > 1.0 or (x < -4.0 and -5 < z < 1):   # slide lane + slide cam clear
                continue
            pts.append((x, z, r.uniform(0.6, 1.4)))
        _C['spk'] = pts
    out = []
    for i, (x, z, s) in enumerate(_C['spk']):
        k = wave_k((x, 0, z), frozen, o)
        g = _ss(0.35, 1.0, k)
        if g <= 0.02:
            continue
        _spike_cluster(out, (x, 0, z), s * g, 900 + i, _mix(ICE_L, ICE_D, 0.25 * (i % 3)))
    return out


def _block_geo(seed, sx, sy, sz):
    key = ('gblock', seed, round(sx, 2), round(sy, 2), round(sz, 2))
    if key in SL._GEO:
        return SL._GEO[key]
    r = _rng(seed, 9)
    pts = []
    for X in (-1, 0, 1):
        for Y in (-1, 0, 1):
            for Z in (-1, 0, 1):
                if (X, Y, Z) == (0, 0, 0):
                    continue
                n = abs(X) + abs(Y) + abs(Z)
                sh = 0.86 if n == 3 else (0.97 if n == 2 else 1.04)
                pts.append((X * sx / 2 * sh * r.uniform(0.94, 1.06), Y * sy / 2 * sh * r.uniform(0.95, 1.04),
                            Z * sz / 2 * sh * r.uniform(0.94, 1.06)))
    return _hull(key, pts)


def frozen_block(lo, hi, k=1.0, seed=0, glints=True):
    """Translucent faceted ice block over the world box lo..hi; k 0..1 grows it in."""
    k = _cl(k)
    if k <= 0.02:
        return []
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    c = (lo + hi) / 2
    s = (hi - lo) * (0.75 + 0.25 * _ss(0, 1, k))
    c2 = c.copy()
    c2[1] = lo[1] + s[1] / 2
    g = _block_geo(seed, *(hi - lo))
    sc = s / (hi - lo)
    M = trans(*c2) @ scale_m(*sc)
    a = 0.34 * _ss(0, 0.6, k)
    out = [SL._mi(g, M, (150, 214, 252), alpha=a, emit=0.25, cast=False, noice=True)]
    if glints and k > 0.6:
        r = _rng(seed, 21)
        for j in range(3):
            p = c2 + (r.uniform(-0.5, 0.5, 3) * s)
            p[1] = c2[1] + s[1] * r.uniform(0.0, 0.48)
            out.append(sprite(tuple(p), 0.9, (220, 250, 255), 0.7 * k, kind='star' if False else 'glow'))
    return out


def _blocks(frozen, o):
    out = []
    for i, x in enumerate(GOND_X):
        zc = (GOND_Z[0] + GOND_Z[1]) / 2
        L = GOND_Z[1] - GOND_Z[0]
        segs = 2
        for s in range(segs):
            z0 = GOND_Z[0] + L * s / segs
            z1 = z0 + L / segs
            k = wave_k((x, 2.3, (z0 + z1) / 2), frozen, o)
            out += frozen_block((x - GOND_W / 2 - 0.35, -0.05, z0 - 0.3 + 0.2 * s), (x + GOND_W / 2 + 0.35, GOND_TOP + 0.55,
                                z1 + 0.3 - 0.2 * (1 - s)), _ss(0.5, 1.0, k), seed=10 + i * 2 + s)
    k = wave_k((CNT_X, 1.5, -1.5), frozen, o)
    out += frozen_block((CNT_X - 1.3, -0.05, CNT_Z0 - 0.3), (CNT_X + 1.2, CNT_TOP + 0.7, CNT_Z1 + 0.3), _ss(0.5, 1.0, k),
                        seed=31)
    return out


def cashier_block(k=1.0):
    p = GAS['cashier']
    return frozen_block((p[0] - 1.5, -0.05, p[2] - 1.4), (p[0] + 1.3, 6.3, p[2] + 1.4), k, seed=40)


# ================================================================ doors
def door_kick(t):
    """Open fraction for doors kicked at t=0: slams to 1.12 in ~0.12 s, bounces, settles at 1."""
    if t <= 0:
        return 0.0
    if t < 0.12:
        u = t / 0.12
        return 1.12 * (1 - (1 - u) ** 2)
    u = t - 0.12
    return 1.0 + 0.12 * math.exp(-u * 7.0) * math.cos(u * 22.0)


def doors_items(open=0.0, t_kick=None):
    out = []
    ang = 100.0 * float(open)
    w = (DOOR_X1 - DOOR_X0) / 2
    zf = Z1 + 0.2
    push = _sign_img('push', 'PUSH', (255, 255, 255), BRAND_R, W=256, H=96)
    for side, hx in ((-1, DOOR_X0), (1, DOOR_X1)):
        M = trans(hx, 0, zf) @ rot_y(side * ang)          # hinges at the jambs; leaves swing into the store (-Z)
        g = G(M, out)
        sx = -side                                       # leaf extends toward the centre
        g.cbox((0.24, DOOR_H, 0.24), (sx * 0.12, DOOR_H / 2, 0), (150, 154, 164), ch=0.05)
        g.cbox((0.24, DOOR_H, 0.24), (sx * (w - 0.12), DOOR_H / 2, 0), (150, 154, 164), ch=0.05)
        g.cbox((w, 0.6, 0.24), (sx * w / 2, 0.3, 0), (150, 154, 164), ch=0.05)
        g.cbox((w, 0.3, 0.24), (sx * w / 2, DOOR_H - 0.15, 0), (150, 154, 164), ch=0.05)
        g.cbox((w - 0.4, 0.14, 0.2), (sx * w / 2, 3.6, -0.22), (210, 214, 222), ch=0.04)          # push bar
        if t_kick is None or t_kick < 0:
            out.append({'kind': 'box', 'size': (w - 0.4, DOOR_H - 0.9, 0.05), 'color': (190, 215, 240), 'bevel': False,
                        'm': M @ trans(sx * w / 2, DOOR_H / 2 + 0.15, 0), 'alpha': 0.2, 'cast': False})
            g.quad((1.0, 0.38), (sx * w / 2, 4.6, -0.04), push, ('gsign', 'push'), rot=(180, 0, 0), cast=False)
        else:                                            # glass blown out: a few jagged shards left in the frame
            r = _rng(71, side)
            for j in range(4):
                y = 0.7 + j * 1.6
                pts = [(sx * 0.2, y, 0), (sx * (0.2 + r.uniform(0.3, 0.9)), y + r.uniform(0.2, 0.6), 0),
                       (sx * 0.2, y + r.uniform(0.8, 1.4), 0)]
                V = np.array(pts + [(p[0], p[1], 0.04) for p in pts])
                out.append(SL._mi(_hull(('gdshard', side, j), V), M, (200, 230, 250), alpha=0.35, cast=False))
    if t_kick is not None and t_kick >= 0:
        tt = float(t_kick)
        for i in range(26):
            r = _rng(77, i)
            v = np.array([r.uniform(-4, 4), r.uniform(1, 6), -r.uniform(6, 15)])
            p0 = np.array([r.uniform(DOOR_X0 + 0.3, DOOR_X1 - 0.3), r.uniform(1.0, 6.5), zf])
            p = p0 + v * tt + np.array([0, -14 * tt * tt, 0])
            if p[1] < 0.04:
                p[1] = 0.04
            s = float(r.uniform(0.25, 0.6))
            R = rot_y(float(r.uniform(0, 360)) + 500 * tt) @ rot_x(float(r.uniform(0, 360)) + 700 * tt)
            if p[1] <= 0.05:
                R = rot_y(float(r.uniform(0, 360))) @ rot_x(90)
            tri = np.array([(0, s, 0), (-s * 0.7, -s * 0.5, 0), (s * 0.6, -s * 0.6, 0), (0, s, 0.03), (-s * 0.7, -s * 0.5, 0.03),
                            (s * 0.6, -s * 0.6, 0.03)])
            out.append(SL._mi(_hull(('gshard', i), tri), trans(*p) @ R, (210, 238, 255), alpha=0.55, emit=0.3,
                              cast=False))
    return out


# ================================================================ soda pyramid
CAN_R, CAN_H = 0.34, 0.95


def _stack_rest(origin):
    """[(pos, kind, color)] cans at rest: 5 rows (front face along X), 2 deep; 3 bottles on top."""
    ox, oy, oz = origin
    out = []
    idx = 0
    for row in range(5):
        n = 5 - row
        for dz in (0, 1):
            for i in range(n):
                x = ox + (i - (n - 1) / 2) * (CAN_R * 2.05)
                y = oy + 0.25 + row * CAN_H + CAN_H / 2
                z = oz + (dz - 0.5) * CAN_R * 2.05
                out.append(((x, y, z), 'can', CAN_COLS[(row + i + dz) % 4]))
                idx += 1
    top = oy + 0.25 + 5 * CAN_H
    for i in range(3):
        out.append(((ox + (i - 1) * 0.6, top + 0.8, oz), 'bottle', [(40, 170, 80), (230, 60, 40), (250, 150, 30)][i]))
    return out


def soda_stack(t_hit=None, origin=None, dir=None):
    origin = GAS['soda_stack'] if origin is None else origin
    if dir is None:
        a, b = np.array(GAS['swat_slide'][-2]), np.array(GAS['swat_slide'][-1])
        dir = b - a
    d = np.asarray(dir, float)
    d[1] = 0
    d /= np.linalg.norm(d) + 1e-9
    out = []
    g = G(items=out)
    ox, oy, oz = origin
    g.cbox((5 * CAN_R * 2.05 + 0.3, 0.25, 2 * CAN_R * 2.05 + 0.3), (ox, oy + 0.125, oz), BRAND_R_D, ch=0.05)   # pallet
    sign = _sign_img('sale', '2 FOR $3', BRAND_Y, BRAND_R_D, W=256, H=110)
    if t_hit is None or t_hit < 0.5:
        g.strut((ox + 2.2, 0, oz), (ox + 2.2, 3.4, oz), 0.04, DARK, n=4)
        g.quad((1.6, 0.7), (ox + 2.2, 3.6, oz + 0.02), sign, ('gsign', 'sale'), cast=False)
        g.quad((1.6, 0.7), (ox + 2.2, 3.6, oz - 0.02), sign, ('gsign', 'sale'), rot=(180, 0, 0), cast=False)
    can_g = frus_geo(8, CAN_R, CAN_R * 0.92, CAN_H)
    band_g = frus_geo(8, CAN_R * 1.02, CAN_R * 1.02, CAN_H * 0.3)
    top_g = frus_geo(8, CAN_R * 0.92, CAN_R * 0.7, 0.08)
    bot_g = frus_geo(6, 0.16, 0.24, 0.9)
    neck_g = frus_geo(6, 0.24, 0.08, 0.4)
    o = np.array(origin, float)
    for i, (p0, kind, col) in enumerate(_stack_rest(origin)):
        p0 = np.array(p0)
        if t_hit is None or t_hit <= 0:
            P, R = p0, I4
        else:
            r = _rng(303, i)
            rel = p0 - o
            hgt = rel[1]
            side = np.array([rel[0], 0, rel[2]])
            v = d * r.uniform(5.0, 11.0) + side * r.uniform(2.0, 5.0) + np.array([r.uniform(-2, 2), 0, r.uniform(-2, 2)])
            v[1] = r.uniform(3.0, 8.0) + hgt * 0.6
            w = r.uniform(-1, 1, 3) * 900
            g_ = 28.0
            # flight 1
            P = p0.copy()
            tt = float(t_hit)
            vy = v[1]
            ground = CAN_R
            t1 = (vy + math.sqrt(vy * vy + 2 * g_ * max(0.0, p0[1] - ground))) / g_
            if tt < t1:
                P = p0 + np.array([v[0] * tt, vy * tt - 0.5 * g_ * tt * tt, v[2] * tt])
                R = rot_y(w[0] * tt * 0.3) @ rot_x(w[1] * tt) @ rot_z(w[2] * tt)
            else:
                P1 = p0 + np.array([v[0] * t1, 0, v[2] * t1])
                vy2 = abs(vy - g_ * t1) * 0.32
                t2 = 2 * vy2 / g_
                u = tt - t1
                hv = np.array([v[0], 0, v[2]]) * 0.55
                if u < t2:
                    P = P1 + hv * u + np.array([0, vy2 * u - 0.5 * g_ * u * u, 0])
                    P[1] = P1[1] * 0 + ground + max(0.0, vy2 * u - 0.5 * g_ * u * u)
                    R = rot_y(w[0] * (t1 + u) * 0.3) @ rot_x(w[1] * (t1 + u * 0.5))
                else:                    # rolling / sliding, decelerating, lying on its side
                    P2 = P1 + hv * t2
                    s = u - t2
                    dec = 2.2
                    dist = (1 - math.exp(-dec * s)) / dec
                    P = P2 + hv * dist
                    P[1] = ground
                    yaw0 = r.uniform(0, 360)
                    R = rot_y(yaw0) @ rot_x(90) @ rot_y(math.degrees(np.linalg.norm(hv) * dist / CAN_R))
            P[0] = _cl(P[0], X0 + 0.5, X1 - 0.5)
            P[2] = _cl(P[2], Z0 + 2.6, Z1 - 0.5)
        M = trans(*P) @ R
        if kind == 'can':
            out.append(SL._mi(can_g, M, col))
            out.append(SL._mi(band_g, M @ trans(0, 0.05, 0), (250, 250, 246)))
            out.append(SL._mi(top_g, M @ trans(0, CAN_H / 2 + 0.04, 0), (200, 204, 212)))
        else:
            out.append(SL._mi(bot_g, M, col, alpha=0.85))
            out.append(SL._mi(neck_g, M @ trans(0, 0.65, 0), col, alpha=0.85))
            out.append(SL._mi(cbox_geo(0.36, 0.3, 0.36), M @ trans(0, 0.05, 0), (250, 250, 246)))
    return out


# ================================================================ landmarks / poses
GAS = {
    'milo': (SLUSH_X, 0.0, -15.2), 'milo_yaw': 0.0,
    'slushie': (SLUSH_X, SL_CNT_TOP + 2.47, Z0 + 1.35),    # centre drum
    'counter': (CNT_X, CNT_TOP + 0.16, -1.5),
    'register': (CNT_X + 0.15, CNT_TOP + 0.16, -0.6),
    'cashier': (11.2, 0.0, -1.5), 'cashier_yaw': -90.0,
    'door': ((DOOR_X0 + DOOR_X1) / 2, 0.0, Z1 + 0.2),
    'swat_in': [(2.0, 0.0, 9.6), (4.0, 0.0, 9.4), (1.0, 0.0, 14.5), (5.0, 0.0, 14.5)],   # yaw 180 (into the store)
    'swat_slide': [(3.2, 0.0, 9.5), (2.2, 0.0, 7.6), (0.9, 0.0, 5.6), (-0.4, 0.0, 4.0)],
    'soda_stack': (-1.6, 0.0, 1.8),
    'aisles': [((x - GOND_W / 2 - 1.6 + 0.0, 0, -8.5)) for x in GOND_X],
    'floor_y': 0.0, 'ceil_y': CEIL,
}
GAS['mouth'] = tuple(float(v) for v in toon.mouth_point('milo', {'pos': GAS['milo'], 'yaw': 0.0}, out=0.2))
GAS['milo_head'] = tuple(float(v) for v in toon.head_center('milo', {'pos': GAS['milo'], 'yaw': 0.0}))
GAS['flashbang_path'] = ((3.0, 6.5, 9.0), (SLUSH_X - 0.3, 4.6, -12.2))


def flashbang_pos(k, apex=3.2):
    a, b = (np.array(p, float) for p in GAS['flashbang_path'])
    k = _cl(k)
    p = a + (b - a) * k
    p[1] += apex * 4 * k * (1 - k)
    return tuple(float(v) for v in p)


def _path_pt(k):
    pts = [np.array(p, float) for p in GAS['swat_slide']]
    seg = [np.linalg.norm(pts[i + 1] - pts[i]) for i in range(len(pts) - 1)]
    L = sum(seg)
    s = _cl(k) * L
    for i, sl in enumerate(seg):
        if s <= sl or i == len(seg) - 1:
            u = s / sl if sl else 0
            return pts[i] + (pts[i + 1] - pts[i]) * min(u, 1.0), pts[i + 1] - pts[i]
        s -= sl


def swat_slide_pose(k, lane=0.0, face='angry'):
    """Stiff horizontal SWAT sliding head-first (face down) at k along GAS['swat_slide']."""
    p, d = _path_pt(k)
    d = d / (np.linalg.norm(d) + 1e-9)
    side = np.array([-d[2], 0, d[0]])
    p = p + side * lane
    yaw = math.degrees(math.atan2(d[0], d[2]))
    base = {'pos': (float(p[0]), 0.0, float(p[2])), 'yaw': yaw, 'face': face}
    return toon.plank(base, pitch=90, center=(float(p[0]), 0.62, float(p[2])))


# ================================================================ main entry
def gas_items(t=0.0, frozen=0.0, freeze_origin=None, doors=0.0, t_kick=None, soda_t=None, outside=True, blocks=True,
              ceiling=True):
    frozen = _cl(float(frozen))
    o = _origin(freeze_origin)
    ins, outs = _static()
    items = list(ins) if ceiling else [it for it in ins if not it.get('ceiling')]
    items += _slushie_drums(t)
    if doors is not None:
        items += doors_items(doors, t_kick)
    items += soda_stack(soda_t)
    # one flickering ceiling panel
    if math.sin(t * 23.0) + math.sin(t * 7.3) > 1.6:
        items.append({'kind': 'box', 'size': (1.5, 0.2, 3.7), 'color': (120, 116, 100), 'bevel': False,
                      'm': trans(-3.0, CEIL - 0.07, 3.0), 'cast': False})
    if frozen > 0:
        items = ice(items, frozen, o)
        items += _icicles(frozen, o)
        items += _floor_spikes(frozen, o)
        if blocks:
            items += _blocks(frozen, o)
    items += _floor_items(frozen, o)
    if outside:
        items += outs
    return items


# ================================================================ look
SKY = {'top': (34, 30, 80), 'horizon': (255, 132, 90), 'bottom': (60, 50, 80),
       'glow': {'dir': (-0.4, 0.05, 1.0), 'color': (255, 170, 110), 'size': 6, 'strength': 0.6}}
SKY_ICE = {'top': (30, 50, 110), 'horizon': (150, 210, 255), 'bottom': (60, 80, 120)}
LIGHT_W = {'dir': (0.25, -1.0, 0.35), 'ambient': 0.64, 'key': 0.46, 'color': (255, 228, 176),
           'ambient_color': (255, 222, 186)}
LIGHT_I = {'dir': (0.25, -1.0, 0.35), 'ambient': 0.56, 'key': 0.56, 'color': (214, 240, 255),
           'ambient_color': (196, 226, 255)}
POST_W = {'bloom': 0.42, 'vignette': 0.26, 'grade': (255, 240, 212), 'saturation': 1.14}
POST_I = {'bloom': 0.45, 'vignette': 0.3, 'grade': (226, 244, 255), 'saturation': 1.12}


def _blend(a, b, k):
    out = {}
    for key in set(a) | set(b):
        va, vb = a.get(key, b.get(key)), b.get(key, a.get(key))
        if isinstance(va, tuple) and len(va) == 3 and isinstance(va[0], int):
            out[key] = _mix(va, vb, k)
        elif isinstance(va, (int, float)) and isinstance(vb, (int, float)):
            out[key] = va + (vb - va) * k
        elif isinstance(va, dict):
            out[key] = va if k < 0.5 else vb
        else:
            out[key] = va if k < 0.5 else vb
    return out


def gas_look(frozen=0.0, center=None, radius=24, strength=None):
    k = _cl(float(frozen))
    return {'sky': _blend(SKY, SKY_ICE, k), 'light': _blend(LIGHT_W, LIGHT_I, k), 'post': _blend(POST_W, POST_I, k),
            'shadows': {'strength': 0.34 if strength is None else strength, 'radius': radius, 'soft': 1.2,
                        'center': tuple(center) if center is not None else GAS['milo']}}


# ================================================================ cameras
_MH = GAS['milo_head']
CAMS = {
    'aisle_wide': {'pos': (-11.5, 8.6, 10.5), 'target': (3.0, 2.6, -14.0), 'fov': 62},
    'milo_close': {'pos': (_MH[0] - 0.7, _MH[1] - 0.15, _MH[2] + 5.6), 'target': (_MH[0], _MH[1] - 1.1, _MH[2]),
                   'fov': 36},
    'milo_medium': {'pos': (_MH[0] - 2.0, _MH[1] + 0.9, _MH[2] + 7.6), 'target': (_MH[0] + 0.2, _MH[1] - 1.5, _MH[2]),
                    'fov': 46},
    'door': {'pos': (5.6, 4.8, -3.2), 'target': (3.0, 3.8, Z1), 'fov': 52},
    'slide': {'pos': (3.7, 1.8, 11.4), 'target': (-1.2, 0.8, 2.0), 'fov': 56},
    'freeze_wide': {'pos': (-12.6, 9.4, 11.0), 'target': (5.0, 0.5, -12.0), 'fov': 70},
}


if __name__ == '__main__':
    import time
    t0 = time.time()
    a = gas_items(0.3)
    print('gas', len(a), f'{time.time() - t0:.2f}s')
    t0 = time.time()
    b = gas_items(0.3, frozen=0.5)
    print('gas frozen .5', len(b), f'{time.time() - t0:.2f}s')
