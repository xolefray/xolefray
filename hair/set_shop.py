"""set_shop.py - the ITEM SHOP: toy-like exterior in the park (with the giant "$0 FREE" price-tag sign) and a
separate bright interior room (packed .. completely emptied shelves). Original generic design, no brands.

CONTRACT (names fixed by briefs/BRIEF.md)
    shop_exterior(t=0.0, tag_scale=1.0, tag=True) -> [items]
        Fresh list every call: cached static building + the price tag group (price_tag(tag_scale, t)) + the
        slowly turning sunburst behind it (pure function of t). tag=False leaves the tag out (then add your own
        price_tag(...) for a custom bounce).  ~220 items.  Use with set_town.town_items() + world.town_sky().
    price_tag(scale=1.0, t=0.0, roll=None) -> [items]
        Just the giant yellow "$0 / FREE" tag on the roof sign, scaled about its own centre SHOP['tag'].
        scale = the bounce (e.g. 1.0 -> 1.28 -> 0.92 -> 1.0 over ~0.35 s for the bounce-stamp on s01_free);
        t = seconds (tiny idle sway, +-1.5 deg); roll overrides the tilt (default SHOP['tag_roll'] + sway).
    shop_interior(stock=1.0, t=0.0) -> [items]
        Fresh list every call: cached room shell + the stock-dependent shelves.  stock 1.0 = shelves packed
        with colourful generic loot (crowns, capes on hangers, hats, pickaxes, swords, shields, potions, gems,
        coin stacks, mini chests); 0.0 = completely EMPTIED: bare boards, lighter "dust squares" where items
        stood (on the boards and clean patches on the backboards), a few lonely "$0" tags swinging (t), one
        empty hanger, an empty display case and a crooked "SOLD OUT" sign hanging from the header.
        Item k is on its shelf iff keep[k] < stock (keep[k] fixed per item index, one RNG per item), so values
        between interpolate deterministically and 0 < a < b keeps a subset of b.  Results are cached per
        (rounded stock) except for the swinging tags (cheap, rebuilt per t).
        ~645 items at stock 1, ~355 at stock 0.  Item dicts are shared with the cache: never mutate them.
    SHOP        landmarks (world xyz) + SHOP['yaw'][name] (yaw 0 faces +Z)
    CAMS        suggested cameras {'pos','target','fov'}: 'ext_hero', 'ext_wide', 'ext_side', 'ext_top',
                'int_wide', 'int_medium', 'int_kevin'
    SHOP_LOOK   bright warm interior look {'sky','light','post','shadows'} (director: world.look('shop'))
    shop_look(center=None, radius=18, strength=None) -> SHOP_LOOK copy with the shadow map centred on the subject

EXTERIOR LAYOUT (park behind Grandma's back fence; the back road is z -44..-52)
    Building body x -28.5..-12.5 (centre x = SHOP_X = -20.5), front wall z = -56, back wall z = -69, walls
    9.3 tall on a 0.3 plinth (x -29.6..-11.4, z -55.2..-70); it stands clear of the park trees
    ((-34,-62), (-8,-66), (-24,-74)) whose canopies frame it left/right/behind, and it covers the park pond.
    Front plaza / path z -52..-55.2 to the road.  Faces +Z.  Storefront: display window (left, loot
    silhouettes), double glass door (right, red frame, "OPEN" card), red/white striped awning with scallops,
    two potted topiaries + two glowing kit chests flanking the door.  Above the cornice: the "ITEM SHOP" board
    (magenta, marquee bulbs) and, standing on it, the GIANT price tag (yellow, "$0" + red "FREE" ribbon,
    tilted) with a turning sunburst behind it.  SHOP['token_spot'] = clear sky above the tag.
INTERIOR LAYOUT (far from town, centred near (0, 0, -300); floor y = 0)
    Room x -8.5..8.5 (inner wall faces), z -307 (back wall) .. -281 (front wall), ceiling y 12.4.
    Back wall: three shelf bays 1.4 deep (fronts z -305.6): LEFT x -8.5..-2.9 = cape rail (capes face out)
    over a hat shelf; CENTRE x -2.8..2.8 = 4 boards of crowns / gems / potions / coins; RIGHT x 2.9..8.5 =
    pegboard of pickaxes + swords over a shield / chest shelf.  Shelf boards y 0.7, 2.6, 4.5(centre only),
    6.4(.. side bays differ); unit tops y 8.6.  Header sign "ITEM SHOP" y 9.3..11.5 across the back wall.
    Side walls x = +-8.5 carry 2 shelf bays each (z -306..-296).  Counter + toy register at screen right
    (x 6.6, z -297.5), display pedestal + glass case at screen left (x -6.4, z -297.5).  Checker floor, white
    ceiling with glowing panels, a few "$0" danglers.
STANDING / RECIPES
    S10 cover: Milo pose {'pos': SHOP['milo'], 'yaw': SHOP['yaw']['milo']} (+ hold the phone up in the right
    hand: arm_r=(70,-14), prop_r=props.phone_held(70), head_pitch ~6), Kevin
    {'pos': SHOP['kevin'], 'yaw': SHOP['yaw']['kevin']} at his left (screen-left) foot; cam CAMS['int_medium'].
    The blocked card goes screen-right of the phone (x ~620-900 px, y ~760-1000).  CAMS['int_wide'] for the
    b1 zoom-out (pull from int_medium to int_wide), CAMS['int_kevin'] for b2 (low close on Kevin).
    Exterior S01 b2: CAMS['ext_hero']; the hologram token centre at SHOP['token_spot'] (1.6 across fills
    ~150 px; scale it up to taste, there is clear sky for ~3.5 units).  Bounce: shop_exterior(t, tag_scale=k).
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m
import props as P

I4 = np.eye(4)

# ---------------------------------------------------------------- palette
WHITE = (252, 250, 244)
CREAM = (255, 246, 226)
INK = (30, 26, 70)
RED = (232, 44, 58)
RED_D = (196, 30, 46)
YELLOW = (255, 214, 40)
GOLD = (255, 196, 40)
GOLD_D = (222, 156, 26)
GOLD_L = (255, 230, 120)
MAGENTA = (236, 64, 150)
WALL_X = (98, 110, 238)            # exterior walls: bright periwinkle blue
WALL_X_D = (70, 78, 196)
TRIM = (252, 250, 244)
TEAL = (64, 196, 196)
MINT = (120, 220, 180)
WOOD = (232, 176, 110)
LEAF = (80, 186, 84)

# interior palette
IN_WALL = (255, 238, 204)          # warm cream walls
IN_BACK = (86, 194, 202)           # shelf backboards: calm teal (contrast with caramel hair / red hoodie)
IN_BACK_L = (196, 242, 240)        # clean patch where an item stood
IN_SHELF = (252, 250, 246)         # white shelf boards / uprights
IN_EDGE = (255, 186, 70)           # warm orange shelf lips
IN_PEG = (240, 210, 160)
FLOOR_A = (255, 240, 214)
FLOOR_B = (252, 222, 192)

LOOT_COLS = [(255, 82, 96), (70, 150, 255), (90, 210, 110), (186, 104, 250), (255, 160, 40), (40, 200, 210),
             (255, 110, 190), (255, 214, 40)]


def _rng(seed, i):
    return np.random.default_rng([int(seed), int(i)])


def _lerp(a, b, k):
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def _shade(c, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in c)


# ---------------------------------------------------------------- item builder
class _G:
    """Collects items in a local frame M (M may carry a uniform scale)."""

    def __init__(self, M=None, items=None, **extra):
        self.M = I4 if M is None else M
        self.items = [] if items is None else items
        self.extra = extra

    def sub(self, Ml, **extra):
        e = dict(self.extra)
        e.update(extra)
        return _G(self.M @ Ml, self.items, **e)

    def _add(self, it, kw):
        e = dict(self.extra)
        e.update(kw)
        it.update(e)
        self.items.append(it)
        return it

    def box(self, size, pos, color, rot=(0, 0, 0), bevel=True, **kw):
        return self._add({'kind': 'box', 'size': tuple(float(s) for s in size), 'color': tuple(color),
                          'bevel': bevel, 'm': self.M @ mat_trs(pos, rot)}, kw)

    def cyl(self, r, h, pos, color, rot=(0, 0, 0), seg=16, **kw):
        return self._add({'kind': 'cyl', 'radius': float(r), 'height': float(h), 'segments': int(seg),
                          'color': tuple(color), 'm': self.M @ mat_trs(pos, rot)}, kw)

    def rcyl(self, r, h, pos, color, rot=(0, 0, 0), rnd=0.08, seg=20, **kw):
        return self._add({'kind': 'rcyl', 'radius': float(r), 'height': float(h), 'round': float(rnd),
                          'segments': int(seg), 'color': tuple(color), 'm': self.M @ mat_trs(pos, rot)}, kw)

    def cone(self, r, h, pos, color, rot=(0, 0, 0), seg=12, **kw):
        return self._add({'kind': 'cone', 'radius': float(r), 'height': float(h), 'segments': int(seg),
                          'color': tuple(color), 'm': self.M @ mat_trs(pos, rot)}, kw)

    def sph(self, r, pos, color, sc=(1, 1, 1), **kw):
        return self._add({'kind': 'sphere', 'radius': float(r), 'color': tuple(color),
                          'm': self.M @ mat_trs(pos) @ scale_m(*sc)}, kw)

    def prism(self, size, pos, color, rot=(0, 0, 0), **kw):
        return self._add({'kind': 'prism', 'size': tuple(float(s) for s in size), 'color': tuple(color),
                          'm': self.M @ mat_trs(pos, rot)}, kw)

    def quad(self, size, pos, img, key, rot=(0, 0, 0), **kw):
        return self._add({'kind': 'quad', 'size': tuple(float(s) for s in size), 'img': img, 'tex_key': key,
                          'm': self.M @ mat_trs(pos, rot)}, kw)

    def tbox(self, size, pos, color, faces, key, rot=(0, 0, 0), bevel=False, **kw):
        """Textured box: faces = {'front': img, ...}; missing faces get a transparent texture."""
        tex = {f: faces.get(f, _clear()) for f in ('front', 'back', 'left', 'right', 'top', 'bottom')}
        return self._add({'kind': 'box', 'size': tuple(float(s) for s in size), 'color': tuple(color),
                          'bevel': bevel, 'tex': tex, 'tex_key': key, 'm': self.M @ mat_trs(pos, rot)}, kw)


# ---------------------------------------------------------------- fonts / textures
_TEX = {}
_FONT_PATHS = ['/usr/share/fonts/opentype/inter/InterDisplay-Black.otf',
               '/usr/share/fonts/opentype/inter/Inter-Black.otf',
               '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']
_FONTS = {}


def _font(px):
    px = int(px)
    if px not in _FONTS:
        f = None
        for p in _FONT_PATHS:
            try:
                f = ImageFont.truetype(p, px)
                break
            except Exception:
                continue
        _FONTS[px] = f or ImageFont.load_default()
    return _FONTS[px]


def _clear():
    if 'clear' not in _TEX:
        _TEX['clear'] = Image.new('RGBA', (4, 4), (0, 0, 0, 0))
    return _TEX['clear']


def _c4(c, a=255):
    return (int(c[0]), int(c[1]), int(c[2]), a)


def _text(d, xy, s, px, fill, outline=None, ow=0, anchor='mm', spacing=0):
    f = _font(px)
    if outline is not None and ow > 0:
        d.text(xy, s, font=f, fill=_c4(fill), anchor=anchor, stroke_width=ow, stroke_fill=_c4(outline))
    else:
        d.text(xy, s, font=f, fill=_c4(fill), anchor=anchor)


def _fit_px(s, w, h, px0):
    """Largest font size <= px0 whose text box fits w x h."""
    px = px0
    while px > 8:
        b = _font(px).getbbox(s)
        if b[2] - b[0] <= w and b[3] - b[1] <= h:
            return px
        px -= 4
    return px


def _star(d, cx, cy, r, fill, outline=None, ow=0, n=5, inner=0.45, rot=0.0):
    pts = []
    for i in range(2 * n):
        a = math.pi * i / n - math.pi / 2 + rot
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=_c4(fill))
    if outline is not None:
        d.line(pts + [pts[0]], fill=_c4(outline), width=ow, joint='curve')


def _tex_tag():
    """Front of the giant price tag (rect part): yellow, huge red "$0", red ribbon "FREE"."""
    if 'tag' in _TEX:
        return _TEX['tag']
    W, H = 1040, 600
    im = Image.new('RGBA', (W, H), _c4(YELLOW))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W - 1, H - 1), outline=_c4(INK), width=22)
    d.rectangle((26, 26, W - 27, H - 27), outline=_c4((255, 240, 150)), width=8)
    # $0
    px = _fit_px('$0', 760, 370, 460)
    _text(d, (W * 0.5 + 6, 214 + 8), '$0', px, (150, 20, 34))                   # drop shadow
    _text(d, (W * 0.5, 214), '$0', px, RED, outline=INK, ow=14)
    # FREE ribbon
    ry0, ry1 = 392, 552
    d.polygon([(40, ry0), (W - 40, ry0), (W - 70, (ry0 + ry1) / 2), (W - 40, ry1), (40, ry1), (70, (ry0 + ry1) / 2)],
              fill=_c4(RED), outline=_c4(INK))
    d.line([(40, ry0), (W - 40, ry0)], fill=_c4(INK), width=8)
    d.line([(40, ry1), (W - 40, ry1)], fill=_c4(INK), width=8)
    px = _fit_px('FREE', 560, 140, 170)
    _text(d, (W / 2, (ry0 + ry1) / 2 + 4), 'FREE', px, WHITE, outline=INK, ow=8)
    for sx in (130, W - 130):
        _star(d, sx, (ry0 + ry1) / 2, 44, YELLOW, INK, 5)
    _TEX['tag'] = im
    return im


def _tex_board():
    """'ITEM SHOP' roof board: magenta, white chunky letters, yellow stars."""
    if 'board' in _TEX:
        return _TEX['board']
    W, H = 1400, 300
    im = Image.new('RGBA', (W, H), _c4(MAGENTA))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W - 1, H - 1), outline=_c4(INK), width=16)
    d.rectangle((22, 22, W - 23, H - 23), outline=_c4((255, 150, 200)), width=6)
    px = _fit_px('ITEM SHOP', 1000, 200, 230)
    _text(d, (W / 2 + 6, H / 2 + 8), 'ITEM SHOP', px, (150, 30, 100))
    _text(d, (W / 2, H / 2), 'ITEM SHOP', px, WHITE, outline=INK, ow=10)
    for sx in (95, W - 95):
        _star(d, sx, H / 2, 64, YELLOW, INK, 6)
    _TEX['board'] = im
    return im


def _tex_burst():
    if 'burst' in _TEX:
        return _TEX['burst']
    S = 512
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = S / 2
    n = 16
    for i in range(2 * n):
        a0 = math.pi * i / n
        a1 = a0 + math.pi / n + 0.01
        col = (255, 236, 110, 255) if i % 2 == 0 else (255, 176, 56, 255)
        d.polygon([(c, c), (c + c * math.cos(a0), c + c * math.sin(a0)), (c + c * math.cos(a1), c + c * math.sin(a1))],
                  fill=col)
    # round mask with soft edge
    mask = Image.new('L', (S, S), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse((4, 4, S - 4, S - 4), fill=255)
    im.putalpha(mask)
    _TEX['burst'] = im
    return im


def _tex_window():
    """Display window glass with bold colourful loot silhouettes (crown, sword, gem, potion, shield, cape)."""
    if 'window' in _TEX:
        return _TEX['window']
    W, H = 640, 480
    im = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    for y in range(H):                                   # warm lit interior gradient
        k = y / H
        d.line([(0, y), (W, y)], fill=_c4(_lerp((255, 246, 214), (255, 214, 170), k)))
    # little shelf
    d.rectangle((0, 330, W, 350), fill=_c4((250, 250, 246)))
    d.rectangle((0, 350, W, H), fill=_c4((86, 194, 202)))
    d.rectangle((0, 150, W, 162), fill=_c4((250, 250, 246)))
    # crown (top-left)
    cx, cy = 120, 140
    d.polygon([(cx - 70, cy), (cx - 70, cy - 70), (cx - 35, cy - 35), (cx, cy - 85), (cx + 35, cy - 35), (cx + 70, cy - 70),
               (cx + 70, cy)], fill=_c4(GOLD), outline=_c4(INK))
    d.ellipse((cx - 12, cy - 30, cx + 12, cy - 6), fill=_c4(RED))
    # gem (top-middle)
    gx, gy = 330, 140
    d.polygon([(gx - 55, gy - 60), (gx + 55, gy - 60), (gx + 75, gy - 35), (gx, gy + 5), (gx - 75, gy - 35)],
              fill=_c4((60, 220, 255)), outline=_c4(INK))
    d.polygon([(gx - 55, gy - 60), (gx - 20, gy - 35), (gx + 20, gy - 35), (gx + 55, gy - 60)], fill=_c4((180, 245, 255)))
    # potion (top-right)
    px_, py_ = 520, 140
    d.ellipse((px_ - 52, py_ - 95, px_ + 52, py_), fill=_c4((255, 90, 190)), outline=_c4(INK))
    d.rectangle((px_ - 16, py_ - 125, px_ + 16, py_ - 90), fill=_c4((200, 240, 255)), outline=_c4(INK))
    d.rectangle((px_ - 20, py_ - 140, px_ + 20, py_ - 122), fill=_c4(WOOD))
    # sword (bottom-left, diagonal)
    d.polygon([(70, 320), (90, 300), (230, 180), (245, 165), (240, 190), (110, 330)], fill=_c4((200, 214, 236)),
              outline=_c4(INK))
    d.polygon([(55, 280), (75, 262), (125, 330), (105, 345)], fill=_c4(GOLD), outline=_c4(INK))
    # shield (bottom-middle)
    sx, sy = 330, 230
    d.polygon([(sx - 70, sy - 60), (sx + 70, sy - 60), (sx + 70, sy + 20), (sx, sy + 95), (sx - 70, sy + 20)],
              fill=_c4((240, 60, 70)), outline=_c4(INK))
    d.rectangle((sx - 12, sy - 55, sx + 12, sy + 80), fill=_c4(GOLD))
    d.rectangle((sx - 65, sy - 10, sx + 65, sy + 12), fill=_c4(GOLD))
    # hat (bottom-right, wizard)
    hx, hy = 520, 325
    d.polygon([(hx - 85, hy), (hx + 85, hy), (hx + 10, hy - 150)], fill=_c4((130, 90, 240)), outline=_c4(INK))
    _star(d, hx + 2, hy - 55, 22, YELLOW)
    # "$0" tags under items
    for tx in (120, 330, 520):
        d.rounded_rectangle((tx - 40, 360, tx + 40, 405), 8, fill=_c4(WHITE), outline=_c4(INK), width=3)
        _text(d, (tx, 383), '$0', 30, RED)
    # glass sheen
    sheen = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sheen)
    sd.polygon([(60, H), (200, H), (520, 0), (380, 0)], fill=(255, 255, 255, 70))
    sd.polygon([(250, H), (290, H), (610, 0), (570, 0)], fill=(255, 255, 255, 60))
    im = Image.alpha_composite(im, sheen)
    _TEX['window'] = im
    return im


def _tex_awning(n=10, w=640, h=96, vertical=True):
    key = ('awn', n, w, h, vertical)
    if key in _TEX:
        return _TEX[key]
    im = Image.new('RGBA', (w, h), _c4(WHITE))
    d = ImageDraw.Draw(im)
    if vertical:
        sw = w / n
        for i in range(0, n, 2):
            d.rectangle((i * sw, 0, (i + 1) * sw, h), fill=_c4(RED))
    else:
        sh = h / n
        for i in range(0, n, 2):
            d.rectangle((0, i * sh, w, (i + 1) * sh), fill=_c4(RED))
    _TEX[key] = im
    return im


def _tex_open():
    if 'open' in _TEX:
        return _TEX['open']
    im = Image.new('RGBA', (240, 110), _c4(WHITE))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((3, 3, 236, 106), 14, fill=_c4((70, 200, 110)), outline=_c4(INK), width=6)
    _text(d, (120, 56), 'OPEN', 70, WHITE, outline=INK, ow=4)
    _TEX['open'] = im
    return im


def _tex_small_tag():
    """Little white "$0" price tag with a punched hole (RGBA cut-out)."""
    if 'stag' in _TEX:
        return _TEX['stag']
    W, H = 160, 100
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(4, H / 2), (34, 4), (W - 5, 4), (W - 5, H - 5), (34, H - 5)], fill=_c4(WHITE), outline=_c4(INK))
    d.line([(4, H / 2), (34, 4), (W - 5, 4), (W - 5, H - 5), (34, H - 5), (4, H / 2)], fill=_c4(INK), width=6)
    d.ellipse((20, H / 2 - 8, 36, H / 2 + 8), fill=(0, 0, 0, 0), outline=_c4(INK), width=3)
    _text(d, (96, H / 2 + 2), '$0', 64, RED)
    _TEX['stag'] = im
    return im


def _tex_header():
    """Interior back-wall header: 'ITEM SHOP' on a magenta band with $0 stars."""
    if 'header' in _TEX:
        return _TEX['header']
    W, H = 1600, 220
    im = Image.new('RGBA', (W, H), _c4(MAGENTA))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W - 1, H - 1), outline=_c4(INK), width=12)
    d.rectangle((16, 16, W - 17, H - 17), outline=_c4((255, 150, 200)), width=5)
    px = _fit_px('ITEM SHOP', 900, 150, 170)
    _text(d, (W / 2 + 5, H / 2 + 6), 'ITEM SHOP', px, (150, 30, 100))
    _text(d, (W / 2, H / 2), 'ITEM SHOP', px, WHITE, outline=INK, ow=8)
    for sx in (150, W - 150):
        _star(d, sx, H / 2, 78, YELLOW, INK, 5)
        _text(d, (sx, H / 2 + 8), '$0', 44, RED)
    _TEX['header'] = im
    return im


def _tex_sold_out():
    if 'sold' in _TEX:
        return _TEX['sold']
    W, H = 640, 200
    im = Image.new('RGBA', (W, H), _c4(WHITE))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W - 1, H - 1), fill=_c4(RED), outline=_c4(INK), width=14)
    d.rectangle((20, 20, W - 21, H - 21), outline=_c4(WHITE), width=6)
    px = _fit_px('SOLD OUT', 540, 130, 140)
    _text(d, (W / 2, H / 2 + 4), 'SOLD OUT', px, WHITE, outline=INK, ow=6)
    _TEX['sold'] = im
    return im


def _tex_floor(nx=12, nz=14, px=48):
    key = ('floor', nx, nz)
    if key in _TEX:
        return _TEX[key]
    im = Image.new('RGBA', (nx * px, nz * px), _c4(FLOOR_A))
    d = ImageDraw.Draw(im)
    for i in range(nx):
        for j in range(nz):
            c = FLOOR_A if (i + j) % 2 == 0 else FLOOR_B
            d.rectangle((i * px, j * px, (i + 1) * px - 1, (j + 1) * px - 1), fill=_c4(c))
    for i in range(nx + 1):
        d.line([(i * px, 0), (i * px, nz * px)], fill=_c4((236, 200, 170)), width=2)
    for j in range(nz + 1):
        d.line([(0, j * px), (nx * px, j * px)], fill=_c4((236, 200, 170)), width=2)
    _TEX[key] = im
    return im


def _tex_pegboard(w=560, h=400, nx=14, ny=10):
    key = ('peg', w, h)
    if key in _TEX:
        return _TEX[key]
    im = Image.new('RGBA', (w, h), _c4(IN_BACK))
    d = ImageDraw.Draw(im)
    for i in range(nx):
        for j in range(ny):
            x = (i + 0.5) * w / nx
            y = (j + 0.5) * h / ny
            d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=_c4(_shade(IN_BACK, 0.78)))
    _TEX[key] = im
    return im


def _tex_register():
    if 'reg' in _TEX:
        return _TEX['reg']
    im = Image.new('RGBA', (200, 90), _c4((30, 40, 60)))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 199, 89), outline=_c4(INK), width=6)
    _text(d, (100, 47), '$0.00', 54, (110, 255, 150))
    _TEX['reg'] = im
    return im


def _tex_dangler():
    if 'dang' in _TEX:
        return _TEX['dang']
    S = 200
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    _star(d, S / 2, S / 2 + 6, 94, YELLOW, INK, 6, inner=0.55)
    _text(d, (S / 2, S / 2 + 14), '$0', 66, RED)
    _TEX['dang'] = im
    return im


# ---------------------------------------------------------------- EXTERIOR
SHOP_X = -20.5
FRONT_Z = -56.0
BACK_Z = -69.0
BW = 16.0                     # building width
BH = 9.3                      # wall height above the plinth
PLINTH = 0.3
ROOF_Y = PLINTH + BH          # 9.6
BOARD_W, BOARD_H = 12.0, 3.0
BOARD_Y = ROOF_Y + 0.6 + BOARD_H / 2     # board centre (sits on the cornice)
TAG_W, TAG_H, TAG_D = 8.4, 4.85, 0.7
TAG_POINT = 2.1
TAG_C = (SHOP_X + 0.9, BOARD_Y + BOARD_H / 2 + TAG_H / 2 + 0.55, FRONT_Z + 0.4)
TAG_ROLL = 6.0


def _ext_static():
    g = _G()
    sx, fz, bz = SHOP_X, FRONT_Z, BACK_Z
    zc = (fz + bz) / 2
    D = fz - bz
    # plaza + plinth
    g.box((18.2, PLINTH, 14.8), (sx, PLINTH / 2, zc - 0.2 + 0.6), (236, 226, 210), bevel=True, cast=False)
    g.box((12.0, 0.12, 3.4), (sx, 0.06, -53.6), (238, 230, 214), bevel=False, cast=False)
    for i in range(5):                                   # path pavers to the road
        g.box((3.2, 0.14, 0.5), (sx + 3.8, 0.08, -52.6 - i * 0.65), (214, 204, 190), bevel=False, cast=False)
    # body
    g.box((BW, BH, D), (sx, PLINTH + BH / 2, zc), WALL_X, bevel=False)
    g.box((BW + 0.3, 1.0, D + 0.3), (sx, PLINTH + 0.5, zc), WALL_X_D, bevel=True)                 # skirting
    g.box((BW + 0.9, 0.6, D + 0.9), (sx, ROOF_Y + 0.3, zc), TRIM, bevel=True)                     # cornice
    g.box((BW + 0.5, 0.25, D + 0.5), (sx, ROOF_Y - 0.25, zc), YELLOW, bevel=False)                # gold band
    for x in (sx - BW / 2 + 0.35, sx + BW / 2 - 0.35):                                            # corner pilasters
        g.box((0.9, BH, 0.9), (x, PLINTH + BH / 2, fz + 0.1), TRIM, bevel=True)
    g.box((0.7, BH - 1.0, 0.6), (sx + 0.4, PLINTH + 0.5 + (BH - 1.0) / 2, fz + 0.12), TRIM, bevel=True)  # mid pier
    # display window (left)
    wx, wy, ww, wh = sx - 3.8, PLINTH + 1.3 + 2.3, 6.4, 4.6
    g.box((ww + 0.8, wh + 0.8, 0.3), (wx, wy, fz + 0.12), YELLOW, bevel=True)
    g.quad((ww, wh), (wx, wy, fz + 0.3), _tex_window(), 'shop_window', unlit=True, emit=0.15, cast=False)
    g.box((ww + 1.2, 0.35, 0.8), (wx, wy - wh / 2 - 0.45, fz + 0.4), TRIM, bevel=True)               # sill
    g.box((0.16, wh, 0.12), (wx, wy, fz + 0.33), YELLOW, bevel=False)                               # mullion
    # door (right): red frame, two glass leaves, handles, OPEN card
    dx, dw, dh = sx + 4.25, 3.8, 6.0
    dy = PLINTH + dh / 2
    g.box((dw + 0.7, dh + 0.4, 0.3), (dx, dy + 0.2, fz + 0.12), RED, bevel=True)
    for s in (-1, 1):
        cx = dx + s * dw / 4
        g.box((dw / 2 - 0.12, dh - 0.1, 0.16), (cx, dy, fz + 0.22), RED_D, bevel=True)
        g.box((dw / 2 - 0.62, dh - 1.3, 0.05), (cx, dy + 0.2, fz + 0.31), (186, 230, 255), bevel=False,
              emit=0.25, cast=False)
        g.box((0.14, 1.3, 0.14), (dx + s * 0.32, dy - 0.2, fz + 0.4), GOLD_L, bevel=True)
    g.quad((1.5, 0.69), (dx - dw / 4, dy + 1.55, fz + 0.35), _tex_open(), 'shop_open', unlit=True, cast=False)
    g.box((dw + 0.4, 0.2, 1.2), (dx, PLINTH + 0.1, fz + 0.6), (214, 204, 190), bevel=True, cast=False)   # step
    # awning: striped slope + valance band + scallops
    ay0, ay1, adep = PLINTH + 7.5, PLINTH + 6.35, 2.5
    L = math.hypot(adep, ay0 - ay1)
    pitch = math.degrees(math.atan2(ay0 - ay1, adep))
    aw = BW - 1.4
    stripes = 12
    g.tbox((aw, 0.14, L), (sx, (ay0 + ay1) / 2, fz + adep / 2), WHITE,
           {'top': _tex_awning(stripes, 640, 96, True), 'bottom': _tex_awning(stripes, 640, 96, True)},
           ('awn_top', stripes), rot=(0, pitch, 0))
    g.tbox((aw, 0.55, 0.16), (sx, ay1 - 0.2, fz + adep), WHITE, {'front': _tex_awning(stripes, 640, 40, True)},
           ('awn_val', stripes))
    n_sc = stripes
    for i in range(n_sc):
        x = sx - aw / 2 + (i + 0.5) * aw / n_sc
        g.cyl(aw / n_sc / 2, 0.1, (x, ay1 - 0.47, fz + adep), RED if i % 2 == 0 else WHITE, rot=(0, 90, 0), seg=16)
    for s in (-1, 1):                                    # side cheeks
        g.box((0.12, 0.9, adep), (sx + s * (aw / 2 - 0.06), ay1 + 0.05, fz + adep / 2), RED, bevel=False)
    # side-wall windows (seen from the 3/4 cams) + a big star decal
    for s in (-1, 1):
        x = sx + s * (BW / 2 + 0.06)
        g.box((0.2, 3.0, 4.0), (x, PLINTH + 5.0, zc + 1.0), YELLOW, bevel=True)
        g.box((0.24, 2.4, 3.4), (x + s * 0.02, PLINTH + 5.0, zc + 1.0), (186, 230, 255), bevel=False, emit=0.2,
              cast=False)
    # roof deck + roof sign: posts, board, marquee bulbs
    g.box((BW - 0.2, 0.3, D - 0.2), (sx, ROOF_Y + 0.5, zc), (200, 200, 214), bevel=False, cast=False)
    bz0 = fz + 0.15
    for x in (sx - 4.5, sx + 4.5):
        g.box((0.6, 7.6, 0.6), (x, ROOF_Y + 3.6, bz0 - 1.0), (120, 120, 150), bevel=True)       # sign posts
        g.box((0.4, 0.4, 0.7), (x, BOARD_Y, bz0 - 0.62), (120, 120, 150), bevel=True)
    g.box((BOARD_W + 0.5, BOARD_H + 0.5, 0.55), (sx, BOARD_Y, bz0 - 0.05), INK, bevel=True)
    g.tbox((BOARD_W, BOARD_H, 0.6), (sx, BOARD_Y, bz0), MAGENTA, {'front': _tex_board()}, 'shop_board',
           emit=0.12)
    nb_x, nb_y = 15, 4
    for i in range(nb_x):
        x = sx - BOARD_W / 2 - 0.05 + i * (BOARD_W + 0.1) / (nb_x - 1)
        for y in (BOARD_Y - BOARD_H / 2 - 0.12, BOARD_Y + BOARD_H / 2 + 0.12):
            g.sph(0.16, (x, y, bz0 + 0.32), (255, 246, 200), emit=0.9, cast=False)
    for j in range(1, nb_y):
        y = BOARD_Y - BOARD_H / 2 - 0.12 + j * (BOARD_H + 0.24) / nb_y
        for x in (sx - BOARD_W / 2 - 0.12, sx + BOARD_W / 2 + 0.12):
            g.sph(0.16, (x, y, bz0 + 0.32), (255, 246, 200), emit=0.9, cast=False)
    # pennant bunting along the cornice front
    cols = [RED, YELLOW, (70, 170, 255), (90, 210, 110), (186, 104, 250)]
    npn = 14
    for i in range(npn):
        x = sx - BW / 2 + 0.3 + (i + 0.5) * (BW - 0.6) / npn
        g.cone(0.32, 0.75, (x, ROOF_Y - 0.15 - 0.35, fz + 0.62), cols[i % len(cols)], rot=(0, 0, 180), seg=3,
               cast=False)
    # flanking: potted topiaries + glowing chests
    for s in (-1, 1):
        x = sx + s * (BW / 2 - 0.9) + (0.0 if s < 0 else 0.0)
        z = fz + 1.6
        g.cyl(0.7, 1.1, (x, PLINTH + 0.55, z), (226, 110, 70), seg=14)
        g.cyl(0.8, 0.22, (x, PLINTH + 1.1, z), (240, 136, 90), seg=14)
        g.cyl(0.12, 0.9, (x, PLINTH + 1.6, z), (138, 94, 60), seg=8)
        g.sph(0.95, (x, PLINTH + 2.75, z), LEAF)
    items = g.items
    items += P.prop('chest', pos=(sx - 0.9, PLINTH, fz + 1.9), rot=(8, 0, 0), scale=0.85, open=0.0, glow=True)
    items += P.prop('chest', pos=(sx + 1.3 + 7.2, PLINTH, fz + 2.6), rot=(-20, 0, 0), scale=0.7, open=0.0, glow=True)
    return items


def price_tag(scale=1.0, t=0.0, roll=None):
    """The giant "$0 / FREE" tag group, scaled about its centre SHOP['tag'] (bounce it with scale)."""
    if roll is None:
        roll = TAG_ROLL + 1.5 * math.sin(2 * math.pi * 0.35 * float(t))
    M = mat_trs(TAG_C, (0.0, 0.0, float(roll))) @ scale_m(float(scale), float(scale), float(scale))
    g = _G(M)
    # chunky dark outline slab behind (gives the toy depth + a bold silhouette), then the yellow tag
    g.box((TAG_W + 0.36, TAG_H + 0.36, TAG_D * 0.7), (0, 0, -0.14), INK, bevel=True)
    g.prism((TAG_H + 0.36, TAG_POINT + 0.25, TAG_D * 0.7), (-TAG_W / 2 - TAG_POINT / 2 - 0.05, 0, -0.14), INK,
            rot=(0, 0, 90))
    g.tbox((TAG_W, TAG_H, TAG_D), (0, 0, 0), YELLOW, {'front': _tex_tag()}, 'shop_tag', bevel=False, emit=0.22)
    g.prism((TAG_H, TAG_POINT, TAG_D), (-TAG_W / 2 - TAG_POINT / 2 + 0.01, 0, 0), YELLOW, rot=(0, 0, 90), emit=0.22)
    # punched hole + string loop up to the left sign post
    hx = -TAG_W / 2 - TAG_POINT * 0.38
    g.cyl(0.36, TAG_D + 0.06, (hx, 0, 0), INK, rot=(0, 90, 0), seg=16)
    g.cyl(0.24, TAG_D + 0.1, (hx, 0, 0), (186, 220, 250), rot=(0, 90, 0), seg=16)
    g.box((0.16, 2.6, 0.16), (hx - 0.2, 1.35, 0.42), WHITE, rot=(0, 0, 12), bevel=False)
    g.box((0.16, 1.2, 0.16), (hx + 0.35, 0.55, 0.46), WHITE, rot=(0, 0, -35), bevel=False)
    return g.items


def _burst(t):
    a = 8.0 * float(t)
    g = _G()
    c = (TAG_C[0], TAG_C[1] + 0.2, TAG_C[2] - 0.9)
    g.quad((12.5, 12.5), c, _tex_burst(), 'shop_burst', rot=(0, 0, a), unlit=True, cast=False, emit=0.35)
    return g.items


_EXT = {}


def shop_exterior(t=0.0, tag_scale=1.0, tag=True):
    """Fresh list: cached static shop + sunburst(t) + price_tag(tag_scale, t) (unless tag=False)."""
    if 'static' not in _EXT:
        _EXT['static'] = _ext_static()
    out = list(_EXT['static'])
    out += _burst(t)
    if tag:
        out += price_tag(tag_scale, t)
    return out


# ---------------------------------------------------------------- INTERIOR
IZ = -300.0                       # interior reference z (Milo stands here)
RX = 8.5                          # inner wall faces x = +-RX
RZ_BACK = -307.0
RZ_FRONT = -281.0
CEIL = 12.4
SD = 1.4                          # shelf depth
BOARD_T = 0.18


HEADER_Y = 11.05                  # interior header sign centre (sits in the 170-470 px strip of int_medium)


def _room_shell():
    g = _G()
    zc = (RZ_BACK + RZ_FRONT) / 2
    L = RZ_FRONT - RZ_BACK
    # floor (checker) and ceiling
    nx, nz = 12, int(round(L / (2 * RX) * 12))
    g.tbox((2 * RX + 1, 0.2, L + 1), (0, -0.1, zc), FLOOR_A, {'top': _tex_floor(nx, nz)}, ('shop_floor', nx, nz),
           cast=False)
    g.box((2 * RX + 1, 0.3, L + 1), (0, CEIL + 0.15, zc), (253, 249, 240), bevel=False, cast=False, emit=0.5)
    # walls (no casting: the shadow map only sees shelves, props, characters)
    g.box((0.4, CEIL, L + 1), (-RX - 0.2, CEIL / 2, zc), IN_WALL, bevel=False, cast=False)
    g.box((0.4, CEIL, L + 1), (RX + 0.2, CEIL / 2, zc), IN_WALL, bevel=False, cast=False)
    g.box((2 * RX + 1, CEIL, 0.4), (0, CEIL / 2, RZ_BACK - 0.2), IN_WALL, bevel=False, cast=False)
    g.box((2 * RX + 1, CEIL, 0.4), (0, CEIL / 2, RZ_FRONT + 0.2), IN_WALL, bevel=False, cast=False)
    # skirting + top coving stripes (warm orange / magenta)
    for s in (-1, 1):
        g.box((0.12, 0.5, L), (s * (RX - 0.05), 0.25, zc), IN_EDGE, bevel=False, cast=False)
        g.box((0.12, 0.35, L), (s * (RX - 0.05), CEIL - 0.6, zc), MAGENTA, bevel=False, cast=False)
    g.box((2 * RX, 0.35, 0.12), (0, CEIL - 0.6, RZ_BACK + 0.05), MAGENTA, bevel=False, cast=False)
    # ceiling light panels
    for x in (-4.0, 4.0):
        for z in (-304.0, -298.0, -292.0, -286.0):
            g.box((3.2, 0.08, 2.0), (x, CEIL - 0.05, z), (255, 252, 236), bevel=False, emit=0.9, unlit=True,
                  cast=False)
    # header sign across the back wall (above the shelving)
    g.box((13.6, 2.4, 0.3), (0, HEADER_Y, RZ_BACK + 0.2), INK, bevel=True, cast=False)
    g.tbox((13.2, 2.0, 0.3), (0, HEADER_Y, RZ_BACK + 0.35), MAGENTA, {'front': _tex_header()}, 'shop_header',
           emit=0.15, cast=False)
    return g.items


# --- loot builders: local frame, origin = bottom centre on the board, front = +Z ---------------------------------
def _loot_crown(g, col, r):
    g.cyl(0.42, 0.34, (0, 0.17, 0), GOLD, seg=10, emit=0.25)
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        g.cone(0.13, 0.36, (0.36 * math.sin(a), 0.5, 0.36 * math.cos(a)), GOLD, seg=6, emit=0.25)
    g.sph(0.1, (0, 0.18, 0.43), col, emit=0.3)


def _loot_potion(g, col, r):
    g.sph(0.36, (0, 0.36, 0), col, emit=0.35)
    g.cyl(0.13, 0.3, (0, 0.8, 0), (210, 240, 255), seg=8)
    g.cyl(0.15, 0.14, (0, 0.99, 0), WOOD, seg=8)
    g.sph(0.08, (-0.14, 0.5, 0.26), (255, 255, 255), emit=0.6, cast=False)


def _loot_gem(g, col, r):
    g.cone(0.42, 0.22, (0, 0.71, 0), _lerp(col, (255, 255, 255), 0.35), seg=6, emit=0.35)
    g.cone(0.42, 0.6, (0, 0.3, 0), col, rot=(0, 180, 0), seg=6, emit=0.35)


def _loot_coins(g, col, r):
    for k in range(3):
        g.cyl(0.32, 0.14, (0.04 * (k % 2), 0.07 + 0.15 * k, 0), GOLD if k % 2 == 0 else GOLD_D, seg=12, emit=0.2)
    g.cyl(0.3, 0.12, (0.5, 0.06, 0.05), GOLD, seg=12, emit=0.2)


def _loot_hat_wizard(g, col, r):
    g.cyl(0.6, 0.08, (0, 0.04, 0), col, seg=14)
    g.cone(0.4, 1.1, (0, 0.6, 0), col, rot=(0, 0, 8), seg=10)
    g.sph(0.09, (0.08, 0.6, 0.31), YELLOW, emit=0.4)


def _loot_hat_top(g, col, r):
    g.cyl(0.55, 0.08, (0, 0.04, 0), (40, 40, 60), seg=14)
    g.cyl(0.36, 0.8, (0, 0.46, 0), (40, 40, 60), seg=14)
    g.cyl(0.37, 0.16, (0, 0.18, 0), col, seg=14)


def _loot_cap(g, col, r):
    g.sph(0.42, (0, 0.05, 0), col, sc=(1, 0.75, 1))
    g.box((0.55, 0.06, 0.45), (0, 0.06, 0.48), _shade(col, 0.85), bevel=False)


def _loot_boots(g, col, r):
    for s in (-1, 1):
        g.box((0.34, 0.6, 0.36), (s * 0.22, 0.3, -0.05), col)
        g.box((0.34, 0.24, 0.62), (s * 0.22, 0.12, 0.08), col)


def _loot_chest(g, col, r):
    g.box((0.95, 0.55, 0.62), (0, 0.28, 0), (176, 112, 60))
    g.box((0.97, 0.3, 0.64), (0, 0.68, 0), (196, 128, 70))
    g.box((0.14, 0.86, 0.68), (0, 0.43, 0), GOLD, emit=0.2)
    g.box((0.2, 0.2, 0.08), (0, 0.52, 0.34), GOLD_L, emit=0.3)


def _loot_shield(g, col, r):
    g.rcyl(0.55, 0.14, (0, 0.6, -0.05), col, rot=(0, 80, 0), rnd=0.05, seg=18)
    g.rcyl(0.38, 0.06, (0, 0.6, 0.04), _lerp(col, (255, 255, 255), 0.45), rot=(0, 80, 0), rnd=0.02, seg=18)
    g.sph(0.14, (0, 0.6, 0.1), GOLD, emit=0.2)


def _loot_egg(g, col, r):
    g.sph(0.38, (0, 0.48, 0), col, sc=(1, 1.3, 1))
    for k in range(3):
        a = 1.2 * k + 0.4
        g.sph(0.1, (0.3 * math.sin(a), 0.35 + 0.22 * k, 0.3 * math.cos(a)), WHITE, cast=False)


LS = 1.25                         # shelf loot scale
SHELF_LOOT = {'crown': _loot_crown, 'potion': _loot_potion, 'gem': _loot_gem, 'coins': _loot_coins,
              'hat_wizard': _loot_hat_wizard, 'hat_top': _loot_hat_top, 'cap': _loot_cap, 'boots': _loot_boots,
              'chest': _loot_chest, 'shield': _loot_shield, 'egg': _loot_egg}
LOOT_W = {'crown': 0.95, 'potion': 0.8, 'gem': 0.9, 'coins': 1.2, 'hat_wizard': 1.25, 'hat_top': 1.15,
          'cap': 0.95, 'boots': 0.85, 'chest': 1.05, 'shield': 1.15, 'egg': 0.85}
LOOT_H = {'crown': 0.68, 'potion': 1.06, 'gem': 0.82, 'coins': 0.5, 'hat_wizard': 1.15, 'hat_top': 0.86,
          'cap': 0.38, 'boots': 0.6, 'chest': 0.83, 'shield': 1.15, 'egg': 0.98}


def _hang_sword(g, col, r):
    """Hanging on the pegboard: blade up. Origin = hook point."""
    g.box((0.26, 2.0, 0.08), (0, 0.4, 0), (214, 226, 244), emit=0.1)
    g.cone(0.13, 0.3, (0, 1.55, 0), (214, 226, 244), seg=4)
    g.box((0.9, 0.18, 0.16), (0, -0.62, 0.02), GOLD, emit=0.2)
    g.box((0.16, 0.6, 0.16), (0, -1.0, 0.02), col)
    g.sph(0.13, (0, -1.36, 0.02), GOLD, emit=0.2)


def _hang_pickaxe(g, col, r):
    g.box((0.18, 2.4, 0.18), (0, -0.3, 0), WOOD)
    g.box((1.7, 0.3, 0.26), (0, 0.85, 0), col, emit=0.1)
    for s in (-1, 1):
        g.cone(0.17, 0.5, (s * 1.08, 0.85, 0), col, rot=(0, 0, -90 * s), seg=4)


def _cape(g, col, r):
    """Cape on a hanger hanging from the rail. Origin = rail contact point (top of the hook)."""
    g.box((1.2, 1.2, 0.12), (0, -1.05, 0), col)                       # shoulders
    g.box((1.6, 1.25, 0.12), (0, -2.15, -0.01), col)                  # flared skirt
    g.box((1.64, 0.18, 0.15), (0, -2.75, 0.0), GOLD, emit=0.2)          # gold hem
    g.box((1.45, 0.3, 0.2), (0, -0.45, 0.02), _shade(col, 0.8))
    g.sph(0.12, (0, -0.48, 0.14), GOLD, emit=0.3)
    g.box((0.08, 1.5, 0.08), (0, -2.0, 0.08), _shade(col, 0.88), bevel=False)   # fold line
    _hanger(g)


def _hanger(g):
    g.cyl(0.04, 0.3, (0, -0.12, 0), (120, 120, 140), seg=6)
    g.box((1.3, 0.09, 0.09), (0, -0.33, 0), (196, 150, 96), bevel=False)


def _small_tag(g, pos, swing_deg, rot_yaw=0.0):
    """Little '$0' tag hanging below a shelf lip at pos (local), swinging by swing_deg about the string top."""
    Ml = mat_trs(pos, (rot_yaw, 0.0, swing_deg))
    s = g.sub(Ml)
    s.box((0.03, 0.22, 0.03), (0, -0.11, 0), INK, bevel=False, cast=False)
    s.quad((0.62, 0.39), (0, -0.4, 0.0), _tex_small_tag(), 'shop_stag', cast=False)


# --- slot tables (built once): every shelf slot / hanging item gets a fixed RNG ------------------------------------
_SLOTS = None


def _shelf_frames():
    """[(M, length, boards_y, kind)] for every shelf unit. Local frame: x along the unit, +z out of the wall,
    back panel at z=0, origin at floor level, unit centre."""
    F = []
    zb = RZ_BACK
    # back wall: left (cape rail + hat shelf), centre (4 boards), right (pegboard + low shelf)
    F.append(('back_l', trans(-5.7, 0, zb), 5.6, (0.7, 3.0), 'rail'))
    F.append(('back_c', trans(0.0, 0, zb), 5.6, (0.7, 2.6, 4.5, 6.4), 'shelf'))
    F.append(('back_r', trans(5.7, 0, zb), 5.6, (0.7, 3.0), 'peg'))
    # side walls (face into the room)
    for name, x, yaw in (('left', -RX, 90.0), ('right', RX, -90.0)):
        for k, zc in enumerate((-303.3, -297.9)):
            F.append(('%s%d' % (name, k), trans(x, 0, zc) @ rot_y(yaw), 5.2, (0.7, 2.6, 4.5, 6.4), 'shelf'))
    return F


_TYPES_ROW = {
    # back centre rows (bottom..top)
    ('back_c', 0): ('chest', 'coins', 'egg'), ('back_c', 1): ('potion', 'gem', 'potion'),
    ('back_c', 2): ('crown', 'gem', 'crown'), ('back_c', 3): ('crown', 'egg', 'gem'),
    ('back_l', 0): ('boots', 'cap', 'hat_top'), ('back_l', 1): ('hat_wizard', 'hat_top', 'cap'),
    ('back_r', 0): ('shield', 'chest', 'shield'), ('back_r', 1): ('coins', 'chest', 'coins'),
}
_SIDE_ROWS = (('boots', 'chest', 'shield'), ('potion', 'egg', 'gem'), ('hat_wizard', 'cap', 'hat_top'),
              ('crown', 'gem', 'coins'))


def _slots():
    """Fixed table of every stock item: (unit, M_local_world, kind, name, local pos, colour, keep, tagkeep, ...)."""
    global _SLOTS
    if _SLOTS is not None:
        return _SLOTS
    S = []
    idx = 0
    for name, M, length, boards, kind in _shelf_frames():
        for bi, by in enumerate(boards):
            if kind in ('rail', 'peg') and bi == 1:
                continue                     # upper part of these bays is rail / pegboard, handled below
            types = _TYPES_ROW.get((name, bi), _SIDE_ROWS[bi % len(_SIDE_ROWS)])
            # pack items along the board
            x = -length / 2 + 0.35
            k = 0
            while True:
                r = _rng(31, idx)
                draws = r.random(6)          # unconditional: type pick, colour, keep, tagkeep, jitter, swing phase
                tp = types[(k + int(draws[0] * 2.0)) % len(types)]
                w = LOOT_W[tp] * LS
                if x + w > length / 2 - 0.3:
                    break
                cx = x + w / 2
                S.append({'i': idx, 'unit': name, 'M': M, 'kind': 'shelf', 'type': tp, 'x': cx, 'y': by + BOARD_T / 2,
                          'z': SD * 0.5, 'w': w, 'h': LOOT_H[tp] * LS,
                          'col': LOOT_COLS[int(draws[1] * len(LOOT_COLS))], 'keep': float(draws[2]),
                          'tagkeep': float(draws[3]), 'yaw': (draws[4] - 0.5) * 24.0, 'ph': float(draws[5])})
                x += w + 0.1
                idx += 1
                k += 1
        if kind == 'rail':
            for k in range(3):                # 3 capes face-out on the rail; hanger k=1 always stays (empty)
                r = _rng(32, k)
                draws = r.random(4)
                S.append({'i': idx, 'unit': name, 'M': M, 'kind': 'cape', 'type': 'cape', 'x': -1.75 + 1.75 * k,
                          'y': 7.35, 'z': SD * 0.55, 'w': 1.5, 'h': 2.5,
                          'col': [(232, 44, 58), (130, 90, 240), (40, 190, 200)][k], 'keep': float(draws[0]),
                          'tagkeep': 1.0 if k == 1 else float(draws[1]), 'yaw': 0.0, 'ph': float(draws[2])})
                idx += 1
        if kind == 'peg':
            hang = [('pickaxe', -1.8, 6.6, 18), ('sword', -0.6, 6.4, 0), ('pickaxe', 0.6, 6.6, -14),
                    ('sword', 1.8, 6.4, 0), ('pickaxe', -1.2, 4.7, 70), ('pickaxe', 1.2, 4.7, -70)]
            for k, (tp, hx, hy, roll) in enumerate(hang):
                r = _rng(33, k)
                draws = r.random(4)
                col = [(150, 160, 180), (90, 220, 255), (186, 104, 250), (255, 120, 60)][int(draws[1] * 4)]
                S.append({'i': idx, 'unit': name, 'M': M, 'kind': 'hang', 'type': tp, 'x': hx, 'y': hy,
                          'z': 0.35, 'w': 1.2, 'h': 2.6, 'col': col, 'keep': float(draws[0]),
                          'tagkeep': float(draws[2]), 'yaw': 0.0, 'roll': float(roll), 'ph': float(draws[3])})
                idx += 1
    _SLOTS = S
    return S


def _units_static():
    """Shelf carcasses (uprights, backboards, boards, lips), rail, pegboard, counter, pedestal: stock-independent."""
    g = _G()
    for name, M, length, boards, kind in _shelf_frames():
        u = g.sub(M)
        top = 8.6
        u.box((length, top, 0.12), (0, top / 2, 0.06), IN_BACK, bevel=False)                      # backboard
        for s in (-1, 1):
            u.box((0.22, top, SD + 0.1), (s * (length / 2 + 0.11), top / 2, SD / 2), IN_SHELF, bevel=True)
        u.box((length + 0.44, 0.3, SD + 0.2), (0, top + 0.15, SD / 2), IN_SHELF, bevel=True)           # crown
        u.box((length + 0.44, 0.08, 0.12), (0, top + 0.02, SD + 0.1), IN_EDGE, bevel=False, cast=False)
        for bi, by in enumerate(boards):
            if kind in ('rail', 'peg') and bi == 1:
                continue
            u.box((length, BOARD_T, SD), (0, by, SD / 2), IN_SHELF, bevel=False)
            u.box((length, 0.16, 0.08), (0, by - 0.01, SD + 0.02), IN_EDGE, bevel=False, cast=False)  # lip
        u.box((length, 0.5, SD), (0, 0.25, SD / 2), _shade(IN_SHELF, 0.93), bevel=False)               # plinth
        if kind == 'rail':
            u.cyl(0.07, length - 0.2, (0, 7.35, SD * 0.55), (200, 204, 220), rot=(0, 0, 90), seg=8)
            for s in (-1, 1):
                u.box((0.1, 0.1, SD * 0.55), (s * (length / 2 - 0.15), 7.35, SD * 0.28), (200, 204, 220),
                      bevel=False)
        if kind == 'peg':
            u.quad((length - 0.1, 5.0), (0, 5.6, 0.13), _tex_pegboard(), 'shop_peg', cast=False)
    # counter (screen right) with a toy register
    c = g.sub(mat_trs((6.0, 0, -298.4), (-18.0, 0, 0)))
    c.box((4.6, 3.0, 1.8), (0, 1.5, 0), (255, 140, 120))
    c.box((4.9, 0.25, 2.1), (0, 3.12, 0), WHITE)
    c.box((4.6, 0.3, 0.06), (0, 2.3, 0.92), YELLOW, bevel=False, cast=False)
    c.box((4.6, 0.3, 0.06), (0, 0.6, 0.92), YELLOW, bevel=False, cast=False)
    c.box((1.4, 0.9, 1.0), (-0.9, 3.7, -0.2), (110, 120, 240))                       # register body
    c.box((1.2, 0.25, 0.7), (-0.9, 4.25, -0.25), (90, 96, 210), rot=(0, -20, 0))
    c.quad((0.9, 0.4), (-0.9, 4.55, 0.0), _tex_register(), 'shop_reg', unlit=True, emit=0.6, cast=False)
    c.box((0.12, 0.6, 0.12), (-0.9, 4.3, -0.05), (60, 60, 80), bevel=False)
    c.cyl(0.26, 0.1, (0.9, 3.3, 0.2), GOLD, seg=14, emit=0.2)                       # service bell
    c.sph(0.2, (0.9, 3.4, 0.2), GOLD, sc=(1, 0.7, 1), emit=0.2)
    # pedestal + glass case (screen left)
    p = g.sub(trans(-6.1, 0, -298.6))
    p.cyl(1.0, 2.6, (0, 1.3, 0), WHITE, seg=20)
    p.cyl(1.15, 0.25, (0, 2.72, 0), YELLOW, seg=20)
    p.cyl(1.15, 0.25, (0, 0.12, 0), YELLOW, seg=20)
    p.box((1.6, 1.5, 1.6), (0, 3.6, 0), (200, 240, 255), bevel=False, alpha=0.22, cast=False)
    p.box((1.66, 0.12, 1.66), (0, 4.38, 0), GOLD, bevel=False)
    return g.items


_STATIC_IN = None
_STOCK_CACHE = {}


def _stock_items(stock):
    """Loot + dust squares + clean backboard patches + display content for this stock level (no swinging tags)."""
    g = _G()
    for s in _slots():
        u = g.sub(s['M'])
        here = s['keep'] < stock
        if s['kind'] == 'shelf':
            if here:
                lg = u.sub(mat_trs((s['x'], s['y'], s['z']), (s['yaw'], 0, 0)) @ scale_m(LS, LS, LS))
                SHELF_LOOT[s['type']](lg, s['col'], None)
            elif stock < 1.0:
                # dust square on the board + clean patch on the backboard where the item stood
                u.box((s['w'] * 0.85, 0.02, SD * 0.62), (s['x'], s['y'] + 0.012, s['z']), (255, 255, 252),
                      bevel=False, decal=True, cast=False, alpha=0.75)
                u.box((s['w'] * 0.9, s['h'] * 0.9, 0.02), (s['x'], s['y'] + s['h'] * 0.48, 0.13), IN_BACK_L,
                      bevel=False, decal=True, cast=False, emit=0.3)
        elif s['kind'] == 'cape':
            hg = u.sub(trans(s['x'], s['y'], s['z']))
            if here:
                _cape(hg, s['col'], None)
            elif s['tagkeep'] >= 1.0:
                _hanger(hg)              # the lonely empty hanger
        elif s['kind'] == 'hang':
            hg = u.sub(mat_trs((s['x'], s['y'], s['z']), (0, 0, s['roll'])))
            u.cyl(0.05, 0.4, (s['x'], s['y'], 0.3), (160, 160, 176), rot=(0, 90, 0), seg=6, cast=False)   # peg
            if here:
                (_hang_sword if s['type'] == 'sword' else _hang_pickaxe)(hg, s['col'], None)
            elif stock < 1.0:
                hg.box((0.5 if s['type'] == 'sword' else 1.7, 1.9 if s['type'] == 'sword' else 2.0, 0.02),
                       (0, 0.3, -0.2), IN_BACK_L, bevel=False, decal=True, cast=False, emit=0.3)
    items = g.items
    # display case: hero crown (kit prop) while stock >= 0.5, else an empty case with a dust ring
    if stock > 0.62:
        items += P.prop('crown', pos=(-6.1, 2.85, -298.6), rot=(20, 0, 0), scale=1.6)
        items.append(P.glow((-6.1, 3.5, -298.6), 1.3, (255, 220, 120), 0.5))
    else:
        g2 = _G()
        g2.cyl(0.55, 0.02, (-6.1, 2.86, -298.6), (255, 255, 250), seg=18, cast=False, decal=True)
        items += g2.items
    # counter stock: a coin stack + chest on the counter
    if stock > 0.3:
        c = _G(mat_trs((6.0, 0, -298.4), (-18.0, 0, 0)))
        _loot_coins(c.sub(trans(1.4, 3.25, -0.3)), GOLD, None)
        _loot_chest(c.sub(mat_trs((0.2, 3.25, -0.35), (12, 0, 0))), GOLD, None)
        items += c.items
    if stock < 0.2:
        items += _sold_out_sign()
    return items


SOLD_C = (-3.75, 6.6, RZ_BACK + SD + 0.3)


def _sold_out_sign():
    """SOLD OUT sign hanging crooked from the header (one string snapped)."""
    g = _G()
    # hangs off the front of the left shelf unit's top (y 8.6), in front of the lonely empty hanger;
    # the right string has snapped so it hangs crooked
    M = mat_trs(SOLD_C, (0, 0, -14.0))
    s = g.sub(M)
    s.box((2.8 + 0.16, 0.88 + 0.16, 0.1), (0, 0, -0.04), INK, bevel=True, cast=False)
    s.tbox((2.8, 0.88, 0.12), (0, 0, 0), RED, {'front': _tex_sold_out()}, 'shop_sold', cast=False, emit=0.12)
    s.box((0.05, 1.9, 0.05), (-1.05, 1.35, 0.0), INK, rot=(0, 0, 14.0), bevel=False, cast=False)   # intact string
    s.box((0.05, 0.35, 0.05), (1.25, 0.55, 0.0), INK, rot=(0, 0, 40.0), bevel=False, cast=False)   # snapped end
    return g.items


def _tags(stock, t):
    g = _G()
    for s in _slots():
        here = s['keep'] < stock
        if not (here or s['tagkeep'] < 0.3):
            continue
        u = g.sub(s['M'])
        amp = 2.0 if here else 9.0
        sw = amp * math.sin(2 * math.pi * (0.55 * float(t) + s['ph']))
        if s['kind'] == 'shelf':
            _small_tag(u, (s['x'] + s['w'] * 0.15, s['y'] - 0.02, SD + 0.08), sw)
        elif s['kind'] == 'cape':
            _small_tag(u, (s['x'] + 0.45, s['y'] - 0.42, s['z'] + 0.12), sw)
        else:
            _small_tag(u, (s['x'] + 0.1, s['y'] - 0.05, 0.42), sw)
    return g.items


def _danglers():
    g = _G()
    for k, (x, z) in enumerate(((-6.6, -302.5), (6.6, -302.5), (-6.5, -294.0), (6.5, -294.0))):
        g.box((0.03, 1.1, 0.03), (x, CEIL - 0.55, z), INK, bevel=False, cast=False)
        g.quad((1.3, 1.3), (x, CEIL - 1.75, z), _tex_dangler(), 'shop_dangler', rot=(8.0 * (k - 1.5), 0, 0),
               cast=False)
    return g.items


def shop_interior(stock=1.0, t=0.0):
    """Fresh list: cached room + shelving, cached stock contents (per stock rounded to 1/100), swinging tags(t)."""
    global _STATIC_IN
    stock = max(0.0, min(1.0, float(stock)))
    if _STATIC_IN is None:
        _STATIC_IN = _room_shell() + _units_static() + _danglers()
    key = round(stock, 2)
    if key not in _STOCK_CACHE:
        if len(_STOCK_CACHE) > 24:
            _STOCK_CACHE.clear()
        _STOCK_CACHE[key] = _stock_items(key)
    return list(_STATIC_IN) + list(_STOCK_CACHE[key]) + _tags(key, t)


# ---------------------------------------------------------------- landmarks, cameras, look
SHOP = {
    # exterior
    'sign': (SHOP_X, BOARD_Y + 2.6, FRONT_Z + 0.2),        # centre of the whole sign block (board + tag)
    'board': (SHOP_X, BOARD_Y, FRONT_Z + 0.15),
    'tag': TAG_C,                                           # centre of the giant price tag (bounce pivot)
    'token_spot': (SHOP_X + 0.4, 24.4, FRONT_Z + 0.8),    # hologram coin centre (clear sky above the tag)
    'front': (SHOP_X + 4.25, 0.12, -53.6),                  # on the plaza in front of the door
    'door': (SHOP_X + 4.25, PLINTH, FRONT_Z),
    'window': (SHOP_X - 3.8, PLINTH + 3.6, FRONT_Z + 0.3),
    'footprint': ((-28.5, -69.0), (-12.5, -56.0)),          # building body x0,z0 .. x1,z1
    # interior
    'milo': (0.8, 0.0, -300.0),
    'kevin': (-1.6, 0.0, -299.0),
    'shelf_back': (0.0, 4.0, RZ_BACK + SD / 2),
    'counter': (6.0, 3.25, -298.4),
    'pedestal': (-6.1, 2.85, -298.6),
    'room': {'x': (-RX, RX), 'z': (RZ_BACK, RZ_FRONT), 'ceiling': CEIL},
}
SHOP['yaw'] = {'front': 0.0, 'door': 0.0, 'sign': 0.0, 'token_spot': 0.0, 'milo': -4.0, 'kevin': 18.0,
               'shelf_back': 0.0}

CAMS = {
    # S01 b2: sign + token spot big; storefront + awning at the bottom (from the back road)
    'ext_hero': {'pos': (-20.0, 10.0, -34.0), 'target': (-20.2, 15.0, -56.0), 'fov': 68},
    'ext_wide': {'pos': (-13.0, 6.0, -28.0), 'target': (-20.5, 12.5, -60.0), 'fov': 62},
    'ext_side': {'pos': (-3.0, 5.0, -42.0), 'target': (-21.0, 13.0, -60.0), 'fov': 64},
    'ext_top': {'pos': (-20.0, 120.0, -62.0001), 'target': (-20.0, 0.0, -62.0), 'fov': 40},
    # S10 interior (all inside the room)
    'int_wide': {'pos': (0.6, 6.0, -284.0), 'target': (0.6, 4.6, -300.0), 'fov': 65},
    'int_medium': {'pos': (0.4, 4.8, -286.0), 'target': (0.4, 4.6, -300.0), 'fov': 59},
    'int_kevin': {'pos': (-1.7, 1.9, -289.0), 'target': (-1.2, 1.5, -298.0), 'fov': 40},
}

SHOP_SKY = {'top': (255, 244, 222), 'horizon': (255, 240, 214), 'bottom': (255, 236, 206), 'stars': 0.0}
SHOP_LIGHT = {'dir': (0.18, -1.0, -0.5), 'ambient': 0.7, 'key': 0.4,
              'color': (255, 246, 228), 'ambient_color': (250, 246, 255)}
SHOP_POST = {'bloom': 0.25, 'vignette': 0.08, 'grade': (255, 251, 244), 'saturation': 1.1}
SHOP_LOOK = {'sky': SHOP_SKY, 'light': SHOP_LIGHT, 'post': SHOP_POST,
             'shadows': {'strength': 0.38, 'radius': 18, 'soft': 1.3, 'center': (0.0, 0.0, -300.0)}}


def shop_look(center=None, radius=18, strength=None):
    d = {'sky': dict(SHOP_SKY), 'light': dict(SHOP_LIGHT), 'post': dict(SHOP_POST),
         'shadows': dict(SHOP_LOOK['shadows'], radius=radius)}
    if center is not None:
        d['shadows']['center'] = tuple(center)
    if strength is not None:
        d['shadows']['strength'] = strength
    return d


if __name__ == '__main__':
    print('exterior', len(shop_exterior()))
    for s in (1.0, 0.5, 0.0):
        print('interior', s, len(shop_interior(s)))
