"""set_restaurant.py - CHOKE film S01-S05: the FANCY RESTAURANT (candlelit dining room) + the night STREET outside
(ambulance + police car) + a plain BACKDROP for the wrong-pipe cutaway.  Low-poly, flat-shaded faceted geometry
merged per colour (set_court.Kit) in chunks with bounding spheres, culled by the camera.

CONTRACT
    restaurant_items(t=0, cam=None, police=0.0, tape=None, entrance=0.0, kitchen=0.0, hero=True, cart=True)
            whole dining room (+ the night street seen through the windows).  cam = the frame cam (culls chunks;
            None = everything).  police 0..1 = red/blue flood (light bar outside, coloured washes through the
            windows, alternating with t).  tape = t_snap (s) of the crime-scene tape (None = no tape): yellow tape
            strands snap across every window (staggered 0.05 s, settled ~0.45 s).  entrance 0..1 = front doors
            swing open (inward).  kitchen 0..1 = kitchen swing doors open (into the dining room).
            hero=False drops my simple hero-table dressing (candle, plates, glasses, breadstick basket) when props_ch
            supplies it; cart=False drops my intact dessert cart (props_ch's exploding cart goes at REST['dessert_cart']).
    restaurant_look(mode='candle'|'police', t=0, center=None, radius=16) -> look.  'police' alternates red/blue
            (3 flips / s) over a readable base; faces stay lit (no fog, low bloom).
    street_out_items(t=0, cam=None, police=1.0, tape=None, entrance=1.0) / street_out_look(t=0, police=1.0)
            night sidewalk outside the entrance: facade (BISTRO sign, awning), ambulance (rear doors open, lit
            inside) + police car, both with flashing light bars.
    backdrop_items(t=0, color=None) / backdrop_look()   flat warm studio backdrop far away (CAMS['backdrop']).
    police_k(t) -> (red, blue) 0..1 flash weights.   tape_k(t, t_snap) -> 0..1.
    busboy_cam(s) / chef_cam(s) / stretcher_cam(s): tracking cams, s 0..1 along the matching path.
LAYOUT (origin, Y up, floor y 0, avatar 5.3; 1 m ~ 2.9 units)
    Dining room x -15..15, z -16 (back wall: KITCHEN doors x 4, wine shelf) .. 18 (front wall: 3 WINDOWS + ENTRANCE),
    ceiling 12.  Crimson AISLE runner x 4 (2.6 wide) from the kitchen doors to the DESSERT CART (4, 0, 8.8).
    Hero table (-5, 0, 9.5) top y 2.55; Milo + date sit cheated 3/4 toward +Z (the two-shot cam looks -Z).
    Outside: sidewalk z 18.6..26 (top y 0.35), road z 26..40, far buildings z 46.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, trans, rot_x, rot_y, rot_z
import set_launch as SL
import set_court as SC

Kit, text_img, rng, mix, sh, cl, ss, pop, tex, c4, font = (SC.Kit, SC.text_img, SC.rng, SC.mix, SC.sh, SC.cl,
                                                           SC.ss, SC.pop, SC.tex, SC.c4, SC.font)
sprite = SL.sprite
I4 = np.eye(4)

# ================================================================ palette
WINE = (150, 34, 52)
WINE_D = (108, 22, 38)
VELVET = (170, 30, 50)
VELVET_D = (120, 18, 34)
WOOD = (156, 88, 46)
WOOD_L = (196, 124, 68)
WOOD_D = (104, 56, 30)
WOOD_DD = (70, 36, 22)
GOLD = (246, 190, 60)
GOLD_D = (190, 136, 36)
CLOTH = (252, 249, 242)
CLOTH_D = (228, 222, 212)
PLATE = (255, 255, 255)
FLAME = (255, 214, 110)
CANDLE = (250, 244, 226)
BULB = (255, 238, 180)
GLASS = (200, 226, 240)
RUNNER = (176, 26, 40)
STEEL = (196, 204, 214)
STEEL_D = (120, 128, 142)
INK = (34, 28, 36)
FACADE = (28, 84, 66)
FACADE_D = (18, 58, 46)
NIGHT = (34, 44, 92)
CURB = (150, 152, 166)
SIDEWALK = (110, 112, 128)
ASPH = (52, 56, 74)
TAPE = (255, 214, 30)
P_RED = (255, 40, 50)
P_BLUE = (40, 110, 255)

X0, X1, Z0, Z1, CEIL = -15.0, 15.0, -16.0, 18.0, 12.0
WAIN = 3.6                      # wainscot height
TOP = 2.55                      # table top
SEAT_Y = 1.75
AISLE_X, AISLE_W = 4.0, 2.6
AISLE_Z0, AISLE_Z1 = -15.6, 7.4
HT = (-5.0, 0.0, 6.5)          # hero table centre (floor)
HT_R = 1.45
CART = (4.0, 0.0, 8.8)
KIT_X, KIT_W, KIT_H = 4.0, 4.6, 7.6
WIN_X = (-11.5, -5.0, 1.5)
WIN_W, WIN_Y0, WIN_Y1 = 5.0, 1.6, 9.4
ENT_X, ENT_W, ENT_H = 9.5, 5.0, 8.4
SW_Y = 0.35                     # sidewalk top outside
FRONT_T = 0.6                   # front wall thickness (z 18 .. 18.6)

_C = {}


# ================================================================ textures
def _parquet_img():
    def f():
        W, H = 1200, 1360                          # 30 x 34 units, 40 px / unit
        im = Image.new('RGBA', (W, H), c4((170, 104, 58)))
        d = ImageDraw.Draw(im)
        r = rng(71, 1)
        pw, pl = 28, 112
        for j in range(H // pl + 1):
            for i in range(W // pw + 1):
                col = mix((176, 108, 60), (140, 80, 44), r.uniform(0, 1)) if (i + j) % 2 else \
                    mix((196, 128, 72), (160, 96, 52), r.uniform(0, 1))
                x, y = i * pw, j * pl + (pl // 2 if i % 2 else 0)
                d.rectangle((x, y, x + pw - 1, y + pl - 1), fill=c4(col))
                d.line((x, y, x + pw, y), fill=c4((110, 64, 36)), width=2)
            d.line((0, 0, 0, H), fill=c4((110, 64, 36)), width=1)
        for i in range(W // pw + 1):
            d.line((i * pw, 0, i * pw, H), fill=c4((120, 70, 40)), width=2)
        return im
    return tex('r_parquet', f)


def _damask_img(w, h, key):
    def f():
        W, H = int(w * 40), int(h * 40)
        im = Image.new('RGBA', (W, H), c4(WINE))
        d = ImageDraw.Draw(im)
        for x in range(0, W, 80):              # soft vertical stripes
            d.rectangle((x, 0, x + 38, H), fill=c4(mix(WINE, WINE_D, 0.28)))
        for j, y in enumerate(range(30, H, 90)):
            for x in range(20 + (40 if j % 2 else 0), W, 80):
                d.polygon([(x, y - 12), (x + 8, y), (x, y + 12), (x - 8, y)], fill=c4((196, 92, 74)))
        return im
    return tex(('r_damask', key), f)


def _sign_img():
    def f():
        W, H = 1024, 256
        im = Image.new('RGBA', (W, H), c4(FACADE_D))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((8, 8, W - 9, H - 9), radius=24, outline=c4(GOLD), width=10)
        d.text((W / 2, H / 2 + 6), 'BISTRO', font=font(170), fill=c4((255, 214, 96)), anchor='mm')
        for x in (90, W - 90):
            d.polygon([(x, H / 2 - 26), (x + 22, H / 2), (x, H / 2 + 26), (x - 22, H / 2)], fill=c4(GOLD))
        return im
    return tex('r_sign', f)


def _facade_far_img():
    """far side of the street: dark shopfront row with warm / cool lit windows (night)."""
    def f():
        W, H = 1600, 480                           # 100 x 30 units
        im = Image.new('RGBA', (W, H), c4((44, 46, 84)))
        d = ImageDraw.Draw(im)
        r = rng(72, 3)
        x = 0
        cols = [(70, 52, 88), (52, 64, 104), (88, 58, 70), (60, 74, 96), (78, 66, 104)]
        while x < W:
            bw = int(r.integers(150, 260))
            top = int(r.integers(0, 120))
            c = cols[int(r.integers(0, len(cols)))]
            d.rectangle((x, top, x + bw - 4, H), fill=c4(c))
            d.rectangle((x, top, x + bw - 4, top + 10), fill=c4(sh(c, 0.7)))
            for wy in range(top + 30, H - 120, 56):
                for wx in range(x + 18, x + bw - 40, 44):
                    lit = r.random() < 0.45
                    wc = (255, 210, 130) if lit and r.random() < 0.7 else (150, 200, 255) if lit else sh(c, 0.6)
                    d.rectangle((wx, wy, wx + 24, wy + 32), fill=c4(wc))
            # shop window at street level
            sc = (255, 200, 120) if r.random() < 0.6 else (120, 220, 230)
            d.rectangle((x + 16, H - 100, x + bw - 24, H - 20), fill=c4(sc))
            d.rectangle((x + 10, H - 120, x + bw - 18, H - 104), fill=c4(sh(c, 0.55)))
            x += bw
        return im
    return tex('r_farfacade', f)


def _walk_img():
    def f():
        W, H = 1600, 160                           # 100 x 7.4 units sidewalk
        im = Image.new('RGBA', (W, H), c4(SIDEWALK))
        d = ImageDraw.Draw(im)
        for x in range(0, W, 64):
            d.line((x, 0, x, H), fill=c4(sh(SIDEWALK, 0.8)), width=3)
        d.line((0, H // 2, W, H // 2), fill=c4(sh(SIDEWALK, 0.8)), width=3)
        return im
    return tex('r_walk', f)


def _road_img():
    def f():
        W, H = 1600, 224                           # 100 x 14 units
        im = Image.new('RGBA', (W, H), c4(ASPH))
        d = ImageDraw.Draw(im)
        for x in range(0, W, 96):
            d.rectangle((x, H // 2 - 3, x + 50, H // 2 + 3), fill=c4((230, 200, 80)))
        d.rectangle((0, 12, W, 16), fill=c4((200, 200, 210)))
        d.rectangle((0, H - 16, W, H - 12), fill=c4((200, 200, 210)))
        return im
    return tex('r_road', f)


def _tape_img(L, key):
    def f():
        W, H = max(256, int(L * 120)), 60
        im = Image.new('RGBA', (W, H), c4(TAPE))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, W, 5), fill=c4((30, 26, 20)))
        d.rectangle((0, H - 6, W, H), fill=c4((30, 26, 20)))
        n = max(1, int(round(W / 520)))
        for i in range(n):
            cx = W * (i + 0.5) / n
            d.text((cx, H / 2 + 1), 'CRIME SCENE  DO NOT CROSS', font=font(34), fill=c4((22, 20, 18)), anchor='mm')
        return im
    return tex(('r_tape', key), f)


def _painting_img(kind):
    def f():
        W, H = 160, 200
        im = Image.new('RGBA', (W, H), c4((238, 214, 160)))
        d = ImageDraw.Draw(im)
        if kind == 0:     # still life: bowl of fruit
            d.rectangle((0, 0, W, H), fill=c4((60, 90, 70)))
            d.ellipse((30, 90, 130, 150), fill=c4((210, 160, 60)))
            for (x, y, c) in ((50, 70, (230, 50, 40)), (80, 60, (250, 200, 40)), (100, 76, (120, 40, 120))):
                d.ellipse((x - 18, y - 18, x + 18, y + 18), fill=c4(c))
        elif kind == 1:   # landscape: sunset hills
            for y in range(H):
                d.line((0, y, W, y), fill=c4(mix((250, 150, 90), (120, 70, 140), y / H)))
            d.ellipse((60, 50, 110, 100), fill=c4((255, 230, 140)))
            d.polygon([(0, 150), (60, 100), (110, 140), (160, 110), (160, 200), (0, 200)], fill=c4((60, 110, 70)))
        else:             # portrait silhouette
            d.rectangle((0, 0, W, H), fill=c4((40, 60, 110)))
            d.ellipse((50, 40, 110, 110), fill=c4((236, 190, 150)))
            d.rectangle((40, 110, 120, 200), fill=c4((30, 30, 40)))
        return im
    return tex(('r_paint', kind), f)


def _kitchen_img():
    def f():
        W, H = 256, 256
        im = Image.new('RGBA', (W, H), c4((236, 246, 250)))
        d = ImageDraw.Draw(im)
        for x in range(0, W, 32):
            d.line((x, 0, x, H), fill=c4((200, 220, 230)), width=2)
        for y in range(0, H, 32):
            d.line((0, y, W, y), fill=c4((200, 220, 230)), width=2)
        return im
    return tex('r_kitchen', f)


# ================================================================ chunking + culling
def _bound(items):
    pts = []
    for it in items:
        m = it.get('m')
        c = np.asarray(m, float)[:3, 3] if m is not None else np.asarray(it.get('pos', (0, 0, 0)), float)
        if it.get('kind') == 'mesh':
            V = np.asarray(it['verts'], float)
            e = float(np.max(np.linalg.norm(V, axis=1))) if len(V) else 0.0
        elif 'size' in it:
            s = it['size']
            e = float(np.linalg.norm(s if not np.isscalar(s) else (s, s))) / 2
        elif 'radius' in it:
            e = float(it['radius']) + float(it.get('height', 0)) / 2
        else:
            e = 1.0
        pts.append((c, e))
    if not pts:
        return (np.zeros(3), 0.0)
    lo = np.min([p - e for p, e in pts], axis=0)
    hi = np.max([p + e for p, e in pts], axis=0)
    c = (lo + hi) / 2
    return c, float(max(np.linalg.norm(p - c) + e for p, e in pts))


class _Chunks:
    def __init__(self):
        self.list = []        # (items, centre, radius)

    def add(self, items):
        if items:
            c, r = _bound(items)
            self.list.append((items, c, r))


def _visible(cam, c, r):
    if cam is None:
        return True
    p = np.asarray(cam['pos'], float)
    f = np.asarray(cam['target'], float) - p
    f /= np.linalg.norm(f) + 1e-9
    v = c - p
    d = float(np.linalg.norm(v))
    if d <= r:
        return True
    half = math.atan(math.tan(math.radians(cam.get('fov', 40.0)) / 2) * math.sqrt(1 + (9 / 16) ** 2)) + 0.05
    ang = math.acos(max(-1.0, min(1.0, float(np.dot(v, f)) / d)))
    return ang - math.asin(min(1.0, r / d)) < half


def _gather(chunks, cam):
    out = []
    for items, c, r in chunks:
        if _visible(cam, c, r):
            out += items
    return out


# ================================================================ furniture helpers
def _chair(k, pos, yaw):
    M = trans(*pos) @ rot_y(yaw)          # local +Z = sitter facing
    k.cbox((1.4, 0.24, 1.35), (0, SEAT_Y - 0.12, 0.05), WOOD_D, ch=0.07, M=M)
    k.cbox((1.26, 0.16, 1.2), (0, SEAT_Y + 0.04, 0.05), VELVET, ch=0.06, M=M)
    k.cbox((1.4, 2.5, 0.22), (0, SEAT_Y + 1.2, -0.62), WOOD_D, ch=0.08, M=M)
    k.cbox((1.0, 1.6, 0.1), (0, SEAT_Y + 1.25, -0.48), VELVET, ch=0.04, M=M)
    k.frus(8, 0.12, 0.12, 0.2, (0, SEAT_Y + 2.52, -0.62), GOLD, M=M)
    for sx in (-1, 1):
        for sz in (-1, 1):
            k.cbox((0.16, SEAT_Y - 0.24, 0.16), (sx * 0.56, (SEAT_Y - 0.24) / 2, 0.05 + sz * 0.52), WOOD_DD,
                   ch=0.04, M=M)


def _candle(k, out, p, h=0.55, glow=1.0):
    x, y, z = p
    k.frus(8, 0.2, 0.16, 0.12, (x, y + 0.06, z), GOLD)
    k.frus(8, 0.09, 0.09, h, (x, y + 0.12 + h / 2, z), CANDLE)
    k.frus(6, 0.07, 0.0, 0.22, (x, y + 0.14 + h + 0.1, z), FLAME, emit=1.0, cast=False)
    out.append(sprite((x, y + h + 0.26, z), 1.1, (255, 200, 120), 0.55 * glow))


def _table(k, out, c, r=1.65, dressed=True, seats=((-1, 0), (1, 0)), seed=0):
    x, _, z = c
    k.frus(14, r, r, 0.08, (x, TOP - 0.04, z), CLOTH, cast=True)
    k.frus(14, r + 0.02, r + 0.12, 0.62, (x, TOP - 0.36, z), CLOTH_D)
    k.frus(8, 0.22, 0.22, 1.3, (x, 0.65, z), WOOD_DD)
    k.frus(8, 0.8, 0.6, 0.12, (x, 0.06, z), WOOD_DD)
    if not dressed:
        return
    _candle(k, out, (x, TOP, z))
    r_ = rng(80, seed)
    for sx, sz in seats:
        a = math.atan2(sx, sz)
        px, pz = x + math.sin(a) * (r - 0.55), z + math.cos(a) * (r - 0.55)
        k.frus(12, 0.48, 0.5, 0.05, (px, TOP + 0.03, pz), PLATE, cast=False)
        k.frus(12, 0.38, 0.38, 0.06, (px, TOP + 0.04, pz), GOLD_D, cast=False)
        k.frus(12, 0.34, 0.34, 0.08, (px, TOP + 0.05, pz), PLATE, cast=False)
        # napkin cone on the plate + wine glass
        k.frus(4, 0.16, 0.0, 0.42, (px, TOP + 0.3, pz), (236, 70, 90) if r_.random() < 0.5 else CLOTH, cast=False)
        gx, gz = px + math.cos(a) * 0.6, pz - math.sin(a) * 0.6
        k.frus(8, 0.14, 0.14, 0.04, (gx, TOP + 0.02, gz), GLASS, cast=False)
        k.frus(6, 0.03, 0.03, 0.35, (gx, TOP + 0.2, gz), GLASS, cast=False)
        k.frus(8, 0.12, 0.17, 0.3, (gx, TOP + 0.52, gz), GLASS, cast=False)
        k.frus(8, 0.1, 0.13, 0.12, (gx, TOP + 0.44, gz), (150, 20, 40), cast=False)


def _seat_pair(c, d=2.25):
    x, _, z = c
    return [((x - d, 0.0, z), 90.0), ((x + d, 0.0, z), -90.0)]


# ================================================================ room shell
def _shell_back(k, out):
    # wine damask upper wall + wood wainscot, with the kitchen opening at KIT_X
    W = X1 - X0
    xa, xb = KIT_X - KIT_W / 2, KIT_X + KIT_W / 2
    for (x0, x1) in ((X0, xa), (xb, X1)):
        w = x1 - x0
        k.quad((w, CEIL), trans((x0 + x1) / 2, CEIL / 2, Z0) @ rot_y(0), _damask_img(w, CEIL, ('b', round(w, 2))),
               ('r_damask', ('b', round(w, 2))))
        _wall_seg(k, x0, x1, Z0, 1)
    k.quad((KIT_W, CEIL - KIT_H), trans(KIT_X, (CEIL + KIT_H) / 2, Z0) @ rot_y(0),
           _damask_img(KIT_W, CEIL - KIT_H, 'bk'), ('r_damask', 'bk'))
    k.cbox((W, CEIL, 0.3), (0, CEIL / 2, Z0 - 0.4), WINE_D, cast=False)   # backing (hides the kitchen sides)
    # kitchen door frame + kitchen beyond (bright tiles, steel counter, hanging pans)
    for s in (-1, 1):
        k.cbox((0.45, KIT_H + 0.4, 0.6), (KIT_X + s * (KIT_W / 2 + 0.2), (KIT_H + 0.4) / 2, Z0 + 0.1), WOOD_DD, ch=0.06)
    k.cbox((KIT_W + 1.3, 0.5, 0.6), (KIT_X, KIT_H + 0.25, Z0 + 0.1), WOOD_DD, ch=0.06)
    k.cbox((KIT_W + 1.0, 0.18, 0.5), (KIT_X, KIT_H + 0.62, Z0 + 0.12), GOLD, ch=0.04)
    zk = Z0 - 6.0
    k.quad((KIT_W + 6, KIT_H + 2), trans(KIT_X, (KIT_H + 2) / 2, zk), _kitchen_img(), 'r_kitchen', emit=0.55)
    for s in (-1, 1):
        k.quad((6.0, KIT_H + 2), trans(KIT_X + s * (KIT_W / 2 + 0.6), (KIT_H + 2) / 2, zk + 3.0) @ rot_y(-s * 90),
               _kitchen_img(), 'r_kitchen', emit=0.45)
    k.cbox((KIT_W + 6, 0.2, 5.8), (KIT_X, -0.1, zk + 2.9), (200, 206, 214), cast=False)
    k.cbox((KIT_W + 4, 2.6, 1.4), (KIT_X, 1.3, zk + 1.0), STEEL, ch=0.05)
    k.cbox((KIT_W + 4.2, 0.12, 1.6), (KIT_X, 2.66, zk + 1.0), (230, 236, 242), ch=0.03)
    k.cbox((KIT_W + 4, 0.1, 0.1), (KIT_X, 6.2, zk + 1.6), STEEL_D)
    for i, dx in enumerate((-2.0, -0.7, 0.7, 2.0)):
        k.strut((KIT_X + dx, 6.2, zk + 1.6), (KIT_X + dx, 5.4, zk + 1.6), 0.03, STEEL_D, n=4)
        k.frus(10, 0.42 + 0.06 * (i % 2), 0.46 + 0.06 * (i % 2), 0.25, (KIT_X + dx, 5.1, zk + 1.6),
               (60, 64, 76) if i % 2 else (200, 120, 70), rot=(0, 0, 90))
    k.cbox((KIT_W + 6, 0.2, 5.8), (KIT_X, KIT_H + 2.1, zk + 2.9), (230, 236, 240), cast=False)
    out.append(sprite((KIT_X, 6.6, zk + 2.4), 6.0, (230, 246, 255), 0.35))
    # wine rack (left of the kitchen) + waiter station (right)
    xr = -8.0
    k.cbox((9.0, 7.2, 1.0), (xr, 3.6 + 0.6, Z0 + 0.5), WOOD_DD, ch=0.08)
    for j in range(5):
        y = 1.3 + j * 1.35
        k.cbox((8.6, 0.12, 0.9), (xr, y - 0.5, Z0 + 1.0), WOOD_L, ch=0.03)
        for i in range(14):
            bx = xr - 4.0 + i * 0.62
            col = (40, 90, 50) if (i + j) % 3 else (110, 26, 40)
            k.frus(8, 0.2, 0.2, 0.62, (bx, y, Z0 + 1.15), col, rot=(0, 90, 0))
            k.frus(6, 0.08, 0.08, 0.2, (bx, y, Z0 + 1.55), GOLD_D, rot=(0, 90, 0))
    k.cbox((9.4, 0.4, 1.3), (xr, 8.0, Z0 + 0.6), WOOD_D, ch=0.08)
    k.cbox((3.2, 2.9, 1.4), (10.5, 1.45, Z0 + 0.75), WOOD_D, ch=0.08)
    k.cbox((3.4, 0.15, 1.6), (10.5, 2.97, Z0 + 0.75), (240, 230, 214), ch=0.03)
    for i in range(4):
        k.frus(10, 0.5, 0.52, 0.06, (9.6 + i * 0.05, 3.08 + i * 0.07, Z0 + 0.8), PLATE)
    k.frus(8, 0.16, 0.2, 0.9, (11.4, 3.5, Z0 + 0.7), (60, 110, 70))


def _wall_seg(k, x0, x1, z, inward, h=WAIN):
    """wainscot on a front/back wall segment (inward = +1 means the room is at +z of the wall)."""
    w = x1 - x0
    if w < 0.3:
        return
    M = trans((x0 + x1) / 2, 0, z) @ rot_y(0 if inward > 0 else 180)
    k.cbox((w, h, 0.3), (0, h / 2, 0.15), WOOD_D, ch=0.05, M=M)
    if h >= WAIN:
        k.cbox((w, 0.28, 0.5), (0, h + 0.1, 0.25), WOOD_L, ch=0.06, M=M)
        k.cbox((w, 0.12, 0.42), (0, h - 0.12, 0.25), GOLD, ch=0.03, M=M)
    k.cbox((w, 0.5, 0.4), (0, 0.25, 0.2), WOOD_DD, ch=0.04, M=M)
    if h < 2.0:
        return
    m = max(1, int(w // 2.2))
    pw = w / m
    for i in range(m):
        k.cbox((pw - 0.5, h - 1.5, 0.12), (-w / 2 + (i + 0.5) * pw, 0.55 + (h - 1.05) / 2, 0.35), WOOD,
               ch=0.04, M=M)


def _side_wall(k, out, s):
    """s = -1 left wall (x -15), +1 right wall (x 15)."""
    x = X0 if s < 0 else X1
    D = Z1 - Z0
    zc = (Z0 + Z1) / 2
    yaw = 90 if s < 0 else -90
    k.quad((D, CEIL), trans(x, CEIL / 2, zc) @ rot_y(yaw), _damask_img(D, CEIL, 'side'), ('r_damask', 'side'))
    k.cbox((0.3, CEIL, D), (x + s * 0.2, CEIL / 2, zc), WINE_D, cast=False)
    M = trans(x, 0, zc) @ rot_y(yaw)
    k.cbox((D, WAIN, 0.3), (0, WAIN / 2, 0.15), WOOD_D, ch=0.05, M=M)
    k.cbox((D, 0.28, 0.5), (0, WAIN + 0.1, 0.25), WOOD_L, ch=0.06, M=M)
    k.cbox((D, 0.12, 0.42), (0, WAIN - 0.12, 0.25), GOLD, ch=0.03, M=M)
    k.cbox((D, 0.5, 0.4), (0, 0.25, 0.2), WOOD_DD, ch=0.04, M=M)
    m = int(D // 2.2)
    pw = D / m
    for i in range(m):
        k.cbox((pw - 0.5, WAIN - 1.5, 0.12), (-D / 2 + (i + 0.5) * pw, 0.55 + (WAIN - 1.05) / 2, 0.35), WOOD,
               ch=0.04, M=M)
    # framed paintings + sconces between them
    xi = x - s * 0.25
    for i, z in enumerate((-10.0, -2.0, 6.0, 13.0)):
        kind = (i + (0 if s < 0 else 1)) % 3
        k.cbox((0.25, 3.4, 2.8), (x - s * 0.15, 7.0, z), GOLD, ch=0.1)
        k.quad((2.3, 2.9), trans(xi - s * 0.05, 7.0, z) @ rot_y(yaw), _painting_img(kind), ('r_paint', kind))
    for z in (-6.0, 2.0, 9.8):
        _sconce(k, out, (xi, 6.4, z), s)


def _sconce(k, out, p, s):
    x, y, z = p
    k.cbox((0.2, 0.9, 0.5), (x, y, z), GOLD, ch=0.05)
    k.strut((x, y - 0.1, z), (x - s * 0.7, y + 0.3, z), 0.05, GOLD, n=5)
    k.frus(10, 0.42, 0.24, 0.55, (x - s * 0.7, y + 0.75, z), (255, 226, 170), emit=0.9, cast=False)
    out.append(sprite((x - s * 0.7, y + 0.8, z), 2.4, (255, 196, 120), 0.5))
    out.append(SC.flat_quad((3.0, 3.6), (x - s * 0.03, y + 0.6, z), (90 if s < 0 else -90, 0, 0),
                            SL.P._radial('glow', (255, 170, 90)), ('sl_glow', (255, 170, 90)),
                            blend='add', unlit=True, alpha=0.35, decal=True))


def _front_wall(k, out):
    """front wall (z 18..18.6): interior wine + wainscot, exterior dark-green facade, 3 window openings + entrance."""
    zi, zo = Z1, Z1 + FRONT_T
    zc = (zi + zo) / 2
    opens = [(x - WIN_W / 2, x + WIN_W / 2, WIN_Y0, WIN_Y1) for x in WIN_X] + \
            [(ENT_X - ENT_W / 2, ENT_X + ENT_W / 2, 0.0, ENT_H)]
    opens.sort()
    xs = [X0 - 30.0]
    for a, b, y0, y1 in opens:
        xs += [a, b]
    xs.append(X1 + 30.0)
    H = CEIL + 2.0
    # full-height piers
    for i in range(0, len(xs), 2):
        a, b = xs[i], xs[i + 1]
        k.cbox((b - a, H, FRONT_T), ((a + b) / 2, H / 2, zc), FACADE if (a > X0 - 1 and b < X1 + 1) else (64, 44, 56))
        if a >= X0 - 1 and b <= X1 + 1:
            a2, b2 = max(a, X0), min(b, X1)
            _wall_seg(k, a2, b2, zi, -1)
            if b2 - a2 > 0.2:
                k.quad((b2 - a2, CEIL - WAIN), trans((a2 + b2) / 2, (CEIL + WAIN) / 2, zi - 0.02) @ rot_y(180),
                       _damask_img(b2 - a2, CEIL - WAIN, ('f', round(b2 - a2, 2))),
                       ('r_damask', ('f', round(b2 - a2, 2))))
    for a, b, y0, y1 in opens:
        k.cbox((b - a, H - y1, FRONT_T), ((a + b) / 2, (H + y1) / 2, zc), FACADE)
        if y0 > 0:
            k.cbox((b - a, y0, FRONT_T), ((a + b) / 2, y0 / 2, zc), FACADE_D)
            _wall_seg(k, a, b, zi, -1, h=y0)
        top = y1 + (0.0 if y0 > 0 else 2.0)
        if CEIL - top > 0.2:
            k.quad((b - a, CEIL - top), trans((a + b) / 2, (CEIL + top) / 2, zi - 0.02) @ rot_y(180),
                   _damask_img(b - a, CEIL - top, ('fo', round(b - a, 2), top)), ('r_damask', ('fo', round(b - a, 2), top)))
    # neighbours along the street (beyond the side walls) - plain brick colour slabs
    for s in (-1, 1):
        k.cbox((30.0, 16.0, 0.6), (s * 30.0, 8.0, zo + 1.0), (92, 50, 58) if s < 0 else (70, 62, 96))
        for i in range(4):
            wx = s * (20.0 + i * 6.0)
            k.cbox((3.0, 3.6, 0.2), (wx, 9.0, zo + 1.35), (255, 206, 130) if (i + s) % 2 else (70, 80, 120),
                   emit=0.6 if (i + s) % 2 else 0.0)
            k.cbox((4.6, 4.2, 0.2), (wx, 2.6, zo + 1.35), (255, 190, 110) if i % 2 else (90, 200, 210),
                   emit=0.5)
    # cornice
    k.cbox((X1 - X0 + 1.0, 0.6, FRONT_T + 0.8), (0, H - 0.3, zc + 0.3), FACADE_D, ch=0.1)
    k.cbox((X1 - X0 + 1.2, 0.2, FRONT_T + 1.0), (0, H - 0.65, zc + 0.3), GOLD, ch=0.05)


def _front_skin_img():
    def f():
        W, H = 1200, 336
        im = _damask_img(30, 8.4, 'front').copy()
        return im
    return tex('r_frontskin', f)


def _window(k, out, x, outside=True):
    """window at x in the front wall: gold frame, mullions, glass, velvet drapes + valance inside."""
    zi = Z1
    y0, y1 = WIN_Y0, WIN_Y1
    yc, h = (y0 + y1) / 2, y1 - y0
    for s in (-1, 1):
        k.cbox((0.3, h + 0.3, FRONT_T + 0.2), (x + s * (WIN_W / 2 - 0.1), yc, zi + FRONT_T / 2), WOOD_DD, ch=0.05)
    k.cbox((WIN_W, 0.3, FRONT_T + 0.2), (x, y1 - 0.1, zi + FRONT_T / 2), WOOD_DD, ch=0.05)
    k.cbox((WIN_W + 0.3, 0.35, FRONT_T + 0.7), (x, y0 + 0.05, zi + FRONT_T / 2 - 0.2), WOOD_L, ch=0.06)
    k.cbox((0.16, h, 0.2), (x, yc, zi + 0.3), GOLD_D, ch=0.03)
    k.cbox((WIN_W, 0.16, 0.2), (x, y0 + h * 0.68, zi + 0.3), GOLD_D, ch=0.03)
    # glass (faint blue tint, transparent) - one quad per side so it reads from both
    out.append({'kind': 'quad', 'size': (WIN_W - 0.2, h - 0.2), 'color': (150, 190, 255), 'alpha': 0.12,
                'm': trans(x, yc, zi + 0.32), 'cast': False, 'unlit': True})
    # drapes (inside): stacked velvet folds each side + gold tie, valance across the top
    for s in (-1, 1):
        for i in range(3):
            k.frus(6, 0.34, 0.26, h + 1.2, (x + s * (WIN_W / 2 + 0.15 - i * 0.42), yc + 0.35, zi - 0.35 - 0.05 * i),
                   VELVET if i % 2 == 0 else VELVET_D, sq=0.55)
        k.frus(8, 0.18, 0.18, 1.25, (x + s * (WIN_W / 2 - 0.25), yc - 0.6, zi - 0.45), GOLD, rot=(0, 0, 90), sq=0.5)
    k.cbox((WIN_W + 1.4, 1.0, 0.5), (x, y1 + 0.65, zi - 0.35), VELVET_D, ch=0.12)
    for i in range(6):
        k.frus(6, 0.46, 0.0, 0.5, (x - WIN_W / 2 - 0.2 + (i + 0.5) * (WIN_W + 0.4) / 6, y1 + 0.0, zi - 0.62),
               GOLD, rot=(0, 0, 180), sq=0.3)
    # outside: window box with flowers
    k.cbox((WIN_W - 0.4, 0.7, 0.7), (x, y0 - 0.35, Z1 + FRONT_T + 0.35), WOOD_DD, ch=0.06)
    r = rng(90, int(x * 10))
    for i in range(7):
        c = [(240, 70, 110), (255, 220, 80), (250, 250, 250)][i % 3]
        k.frus(6, 0.22, 0.22, 0.25, (x - WIN_W / 2 + 0.6 + i * 0.63, y0 + 0.15 + r.uniform(0, 0.15),
                                    Z1 + FRONT_T + 0.35 + r.uniform(-0.15, 0.15)), c, cast=False)
        k.frus(6, 0.25, 0.12, 0.35, (x - WIN_W / 2 + 0.9 + i * 0.6, y0 + 0.05, Z1 + FRONT_T + 0.3), (50, 130, 60),
               cast=False)


def _entrance_static(k, out):
    x = ENT_X
    zi = Z1
    for s in (-1, 1):
        k.cbox((0.5, ENT_H + 0.5, FRONT_T + 0.4), (x + s * (ENT_W / 2 + 0.1), (ENT_H + 0.5) / 2, zi + FRONT_T / 2),
               GOLD_D, ch=0.06)
    k.cbox((ENT_W + 1.0, 0.5, FRONT_T + 0.4), (x, ENT_H + 0.25, zi + FRONT_T / 2), GOLD_D, ch=0.06)
    # transom glow above the doors (warm inside, sign outside)
    k.cbox((ENT_W, 1.4, 0.2), (x, ENT_H + 1.3, zi + FRONT_T / 2), (255, 214, 150), emit=0.7)
    # inside: doormat + host stand
    k.cbox((ENT_W, 0.04, 2.6), (x, 0.02, zi - 1.5), (40, 40, 52), cast=False)
    k.cbox((1.4, 3.4, 1.0), (13.0, 1.7, 13.4), WOOD_D, ch=0.08)
    k.cbox((1.7, 0.16, 1.3), (13.0, 3.45, 13.4), GOLD, ch=0.04)
    k.frus(8, 0.1, 0.1, 0.9, (13.3, 3.9, 13.5), GOLD)
    k.frus(8, 0.32, 0.18, 0.34, (13.3, 4.45, 13.5), (40, 120, 80), cast=False)
    out.append(sprite((13.3, 4.2, 13.5), 1.6, (255, 220, 150), 0.4))
    # potted palms by the door (inside)
    for px in (6.3, 14.0):
        _palm(k, (px, 0, 16.6), seed=int(px))
    # outside: awning + sconces + sign above the windows
    za = Z1 + FRONT_T
    k.cbox((ENT_W + 2.6, 0.3, 4.4), (x, ENT_H + 2.6, za + 2.2), VELVET_D, ch=0.08, rot=(0, -8, 0))
    k.cbox((ENT_W + 2.6, 1.0, 0.2), (x, ENT_H + 2.0, za + 4.4), VELVET, ch=0.04)
    for i in range(8):
        k.frus(6, 0.4, 0.0, 0.5, (x - ENT_W / 2 - 1.3 + (i + 0.5) * (ENT_W + 2.6) / 8, ENT_H + 1.3, za + 4.45),
               VELVET, rot=(0, 0, 180), sq=0.3)
    for s in (-1, 1):
        k.strut((x + s * (ENT_W / 2 + 1.1), ENT_H + 2.4, za + 4.2), (x + s * (ENT_W / 2 + 1.1), ENT_H + 4.6, za),
                0.06, GOLD, n=5)
        sx = x + s * (ENT_W / 2 + 0.9)
        k.cbox((0.3, 0.8, 0.3), (sx, 6.0, za + 0.2), GOLD, ch=0.05)
        k.frus(6, 0.26, 0.3, 0.8, (sx, 6.8, za + 0.45), (255, 226, 160), emit=1.0, cast=False)
        out.append(sprite((sx, 6.8, za + 0.7), 2.4, (255, 200, 120), 0.6))
        _topiary(k, (x + s * (ENT_W / 2 + 1.5), SW_Y, za + 1.0))
    out.append(SC.flat_quad((8.0, 2.0), (x, 12.75, za + 0.2), (0, 0, 0), _sign_img(), 'r_sign', emit=0.55))
    k.cbox((8.5, 2.4, 0.3), (x, 12.75, za + 0.02), GOLD_D, ch=0.08)
    for wx in WIN_X:        # little gold lamps over each window
        k.frus(6, 0.2, 0.5, 0.5, (wx, WIN_Y1 + 1.6, za + 0.4), GOLD_D)
        k.frus(6, 0.3, 0.3, 0.12, (wx, WIN_Y1 + 1.33, za + 0.4), (255, 226, 160), emit=1.0, cast=False)


def _palm(k, p, seed=0):
    x, y, z = p
    k.frus(8, 0.6, 0.8, 1.6, (x, 0.8, z), (180, 90, 60))
    k.frus(8, 0.85, 0.85, 0.16, (x, 1.62, z), GOLD_D)
    k.strut((x, 1.6, z), (x + 0.2, 4.2, z), 0.12, (110, 80, 50), n=5)
    r = rng(91, seed)
    for i in range(7):
        a = i * 360 / 7 + r.uniform(-10, 10)
        k.frus(4, 0.35, 0.02, 2.4, (x + 0.2 + 0.9 * math.sin(math.radians(a)), 4.4,
                                    z + 0.9 * math.cos(math.radians(a))), (60, 150, 70) if i % 2 else (40, 120, 60),
               rot=(a, 70, 0), sq=0.25)


def _topiary(k, p):
    x, y, z = p
    k.cbox((1.1, 1.1, 1.1), (x, y + 0.55, z), (60, 60, 70), ch=0.08)
    k.rock(int(x * 7) & 0xff, (x, y + 2.0, z), (0.9, 0.9, 0.9), (50, 130, 60), n_sub=1)
    k.rock(int(x * 7 + 3) & 0xff, (x, y + 3.2, z), (0.6, 0.6, 0.6), (60, 150, 70), n_sub=1)


def _floor_ceiling(k, out):
    W, D = X1 - X0, Z1 - Z0
    k.item({'kind': 'box', 'size': (W, 0.2, D), 'color': (170, 104, 58), 'bevel': False,
            'm': trans(0, -0.1, (Z0 + Z1) / 2), 'tex': {'top': _parquet_img()}, 'tex_key': 'r_parquetb',
            'cast': False})
    # crimson aisle runner with gold edges (kitchen doors -> dessert cart)
    L = AISLE_Z1 - AISLE_Z0
    zc = (AISLE_Z0 + AISLE_Z1) / 2
    k.cbox((AISLE_W, 0.04, L), (AISLE_X, 0.02, zc), RUNNER, ch=0.01, cast=False)
    for s in (-1, 1):
        k.cbox((0.16, 0.05, L), (AISLE_X + s * (AISLE_W / 2 - 0.2), 0.03, zc), GOLD, ch=0.01, cast=False)
    # ceiling: dark wood coffers + gold cornice
    k.cbox((W, 0.3, D), (0, CEIL + 0.15, (Z0 + Z1) / 2), WOOD_DD, cast=False)
    for x in np.arange(X0 + 5.0, X1, 5.0):
        k.cbox((0.5, 0.6, D), (x, CEIL - 0.3, (Z0 + Z1) / 2), WOOD_D, ch=0.05, cast=False)
    for z in np.arange(Z0 + 5.0, Z1, 5.0):
        k.cbox((W, 0.6, 0.5), (0, CEIL - 0.3, z), WOOD_D, ch=0.05, cast=False)
    for (cx, cz, w, d) in ((0, Z0 + 0.3, W, 0.6), (0, Z1 - 0.3, W, 0.6), (X0 + 0.3, 0, 0.6, D), (X1 - 0.3, 0, 0.6, D)):
        k.cbox((w, 0.5, d), (cx, CEIL - 0.25, cz if d < 1 else (Z0 + Z1) / 2), GOLD_D, ch=0.05, cast=False)


CHANDELIERS = [(-6.5, 9.2, -6.0), (9.5, 9.2, -6.0), (-1.0, 9.6, 4.5)]


def _chandelier(k, out, p, n=8, R=1.6):
    x, y, z = p
    k.strut((x, CEIL, z), (x, y + 1.6, z), 0.05, GOLD_D, n=5, cast=False)
    k.frus(10, 0.3, 0.6, 0.5, (x, CEIL - 0.15, z), GOLD, cast=False)
    k.frus(10, 0.2, 0.35, 0.9, (x, y + 1.1, z), GOLD, cast=False)
    k.frus(10, 0.55, 0.15, 0.7, (x, y + 0.2, z), GOLD, cast=False)
    k.frus(10, 0.2, 0.0, 0.5, (x, y - 0.4, z), (210, 240, 255), emit=0.5, cast=False)
    k.frus(16, R + 0.08, R + 0.08, 0.14, (x, y + 0.35, z), GOLD_D, cast=False)
    for i in range(n):
        a = 2 * math.pi * i / n
        px, pz = x + R * math.sin(a), z + R * math.cos(a)
        k.strut((x, y + 0.2, z), (px, y + 0.35, pz), 0.05, GOLD, n=4, cast=False)
        k.frus(8, 0.17, 0.2, 0.18, (px, y + 0.45, pz), GOLD, cast=False)
        k.frus(6, 0.07, 0.07, 0.4, (px, y + 0.74, pz), CANDLE, cast=False)
        k.frus(6, 0.12, 0.0, 0.3, (px, y + 1.07, pz), BULB, emit=1.0, cast=False)
        out.append(sprite((px, y + 1.05, pz), 1.2, (255, 214, 140), 0.6))
        # crystal drop under each arm
        k.frus(4, 0.0, 0.13, 0.4, (px, y + 0.05, pz), (200, 236, 255), rot=(0, 0, 180), emit=0.4, cast=False)
    out.append(sprite((x, y + 0.6, z), 5.5, (255, 200, 130), 0.4))
    out.append(_ring_pool((x, 0.04, z), 9.0, 0.22))


def _ring_pool(p, size, alpha):
    return SC.flat_quad((size, size), p, (0, -90, 0), SL.P._radial('glow', (255, 190, 110)),
                        ('sl_glow', (255, 190, 110)), blend='add', unlit=True, alpha=alpha, decal=True)


# ================================================================ tables layout
TABLES = [(-10.5, -10.5), (-3.5, -10.5), (10.5, -10.5), (-10.5, -3.5), (-3.5, -3.5), (10.5, -3.5),
          (-11.0, 3.0), (10.5, 3.5), (-11.0, 12.5)]

_ML = (HT[0] - 1.45, 0.0, HT[2] - 1.2)
_DL = (HT[0] + 1.45, 0.0, HT[2] - 1.2)
MILO_YAW = round(math.degrees(math.atan2(HT[0] - _ML[0], HT[2] - _ML[2])), 1)
DATE_YAW = round(math.degrees(math.atan2(HT[0] - _DL[0], HT[2] - _DL[2])), 1)


def _hero_static(k, out, dressed):
    _table(k, out, HT, r=HT_R, dressed=False)
    k.frus(14, HT_R * 0.75, HT_R * 0.75, 0.03, (HT[0], TOP + 0.005, HT[2]), (232, 60, 70), cast=False)
    _chair(k, _ML, MILO_YAW)
    _chair(k, _DL, DATE_YAW)
    if not dressed:
        return
    x, _, z = HT
    for c, h in zip(REST['candles'], (0.6, 0.42)):
        _candle(k, out, c, h=h, glow=0.6)
    for p, yaw in ((_ML, MILO_YAW), (_DL, DATE_YAW)):
        a = math.radians(yaw)
        px, pz = p[0] + math.sin(a) * 1.0, p[2] + math.cos(a) * 1.0
        k.frus(12, 0.52, 0.54, 0.05, (px, TOP + 0.03, pz), PLATE, cast=False)
        k.frus(12, 0.4, 0.4, 0.06, (px, TOP + 0.04, pz), GOLD_D, cast=False)
        k.frus(12, 0.36, 0.36, 0.08, (px, TOP + 0.05, pz), PLATE, cast=False)
        gx, gz = px + math.cos(a) * 0.65, pz - math.sin(a) * 0.65
        k.frus(8, 0.15, 0.15, 0.04, (gx, TOP + 0.02, gz), GLASS, cast=False)
        k.frus(6, 0.035, 0.035, 0.4, (gx, TOP + 0.22, gz), GLASS, cast=False)
        k.frus(8, 0.13, 0.19, 0.34, (gx, TOP + 0.58, gz), GLASS, cast=False)
        k.frus(8, 0.11, 0.15, 0.14, (gx, TOP + 0.49, gz), (150, 20, 40), cast=False)
    # breadstick basket (wicker + yellow sticks fanning out)
    bx, by, bz = REST['breadsticks']
    k.frus(10, 0.26, 0.34, 0.3, (bx, TOP + 0.15, bz), (176, 112, 50))
    k.frus(10, 0.35, 0.35, 0.07, (bx, TOP + 0.3, bz), (140, 84, 36))
    for i in range(7):
        a = i * 360 / 7
        k.frus(6, 0.05, 0.05, 0.95, (bx + 0.1 * math.sin(math.radians(a)), TOP + 0.66,
                                    bz + 0.1 * math.cos(math.radians(a))), (246, 200, 90),
               rot=(a, 12 + 6 * (i % 2), 0))


def _cart_static(k):
    x, _, z = CART
    M = trans(x, 0, z) @ rot_y(90)        # long axis along world X
    for ty in (1.2, 2.6):
        k.cbox((3.2, 0.12, 1.6), (0, ty, 0), (240, 236, 228), ch=0.03, M=M)
        k.cbox((3.3, 0.08, 1.7), (0, ty - 0.08, 0), GOLD, ch=0.02, M=M)
    for sx in (-1, 1):
        for sz in (-1, 1):
            k.strut((sx * 1.5, 0.45, sz * 0.7), (sx * 1.5, 2.75, sz * 0.7), 0.06, GOLD, n=6, M=M)
            k.frus(10, 0.25, 0.25, 0.14, (sx * 1.5, 0.28, sz * 0.7), INK, rot=(0, 0, 90), M=M)
    k.strut((-1.65, 2.9, -0.7), (-1.65, 2.9, 0.7), 0.07, GOLD, n=6, M=M)
    # cakes on top, plates below
    for i, (dx, col, top) in enumerate(((-0.9, (250, 150, 180), (255, 255, 255)), (0.1, (110, 60, 40), (250, 230, 200)),
                                        (1.0, (255, 240, 220), (230, 50, 60)))):
        k.frus(10, 0.5, 0.5, 0.12, (dx, 2.73, 0), PLATE, M=M)
        k.frus(10, 0.42, 0.42, 0.5, (dx, 3.04, 0), col, M=M)
        k.frus(10, 0.43, 0.43, 0.08, (dx, 3.3, 0), top, M=M)
        k.frus(8, 0.1, 0.1, 0.12, (dx, 3.4, 0), (230, 30, 50), M=M)
    for dx in (-0.8, 0.0, 0.8):
        k.frus(10, 0.44, 0.44, 0.24, (dx, 1.38, 0), PLATE, M=M)


# ================================================================ outside (night street)
def _outside(k, out):
    zf = Z1 + FRONT_T
    # sidewalk + curb + road + far side
    out.append({'kind': 'box', 'size': (100.0, SW_Y, 7.4), 'color': SIDEWALK, 'bevel': False,
                'm': trans(0, SW_Y / 2, zf + 3.7), 'tex': {'top': _walk_img()}, 'tex_key': 'r_walkb', 'cast': False})
    k.cbox((100.0, SW_Y + 0.05, 0.6), (0, (SW_Y + 0.05) / 2, 26.0), CURB, ch=0.05, cast=False)
    out.append({'kind': 'box', 'size': (100.0, 0.1, 14.0), 'color': ASPH, 'bevel': False,
                'm': trans(0, -0.05, 33.0), 'tex': {'top': _road_img()}, 'tex_key': 'r_roadb', 'cast': False})
    k.cbox((100.0, SW_Y, 6.0), (0, SW_Y / 2, 43.0), SIDEWALK, cast=False)
    k.quad((100.0, 30.0), trans(0, 15.0, 46.0) @ rot_y(180), _facade_far_img(), 'r_farfacade', emit=0.25)
    # street lamps (near side)
    for x in (-21.0, 36.0):
        k.frus(8, 0.22, 0.16, 9.0, (x, 4.5 + SW_Y, 25.2), (40, 44, 60))
        k.frus(8, 0.4, 0.4, 0.6, (x, 0.6, 25.2), (40, 44, 60))
        k.strut((x, 9.0, 25.2), (x, 9.6, 26.6), 0.08, (40, 44, 60), n=5)
        k.frus(8, 0.5, 0.2, 0.6, (x, 9.4, 26.8), (40, 44, 60))
        k.frus(8, 0.32, 0.32, 0.25, (x, 9.05, 26.8), (255, 236, 190), emit=1.0, cast=False)
        out.append(sprite((x, 8.9, 26.8), 3.0, (255, 220, 160), 0.6))
        out.append(SC.flat_quad((7.0, 7.0), (x, SW_Y + 0.03, 25.0), (0, -90, 0), SL.P._radial('glow', (255, 210, 150)),
                                ('sl_glow', (255, 210, 150)), blend='add', unlit=True, alpha=0.3, decal=True))
    # a fire hydrant + a bin on the sidewalk
    k.frus(8, 0.3, 0.3, 1.1, (-15.5, SW_Y + 0.55, 24.5), (220, 40, 40))
    k.frus(8, 0.36, 0.2, 0.3, (-15.5, SW_Y + 1.2, 24.5), (220, 40, 40))
    k.frus(8, 0.55, 0.5, 1.8, (17.5, SW_Y + 0.9, 24.6), (40, 90, 70))


def _vehicle_wheels(k, M, xs, z, r=0.85):
    for x in xs:
        for s in (-1, 1):
            k.frus(12, r, r, 0.6, (x, r, s * z), (26, 26, 32), rot=(0, 90, 0), M=M)
            k.frus(10, r * 0.5, r * 0.5, 0.64, (x, r, s * z), (170, 176, 190), rot=(0, 90, 0), M=M)


def _police_car(k, out, pos, yaw):
    M = trans(*pos) @ rot_y(yaw)          # local +X = car forward
    k.cbox((9.0, 1.6, 3.8), (0, 1.55, 0), (250, 250, 252), ch=0.3, M=M)
    k.cbox((2.6, 1.3, 3.86), (3.3, 1.4, 0), (24, 26, 34), ch=0.2, M=M)        # black hood
    k.cbox((2.4, 1.3, 3.86), (-3.4, 1.4, 0), (24, 26, 34), ch=0.2, M=M)       # black trunk
    k.cbox((4.6, 1.35, 3.4), (-0.3, 2.95, 0), (250, 250, 252), ch=0.3, M=M)    # cabin
    k.cbox((4.3, 1.0, 3.46), (-0.3, 3.0, 0), (60, 90, 140), ch=0.2, M=M)       # glass band
    k.cbox((0.2, 0.5, 3.9), (4.5, 1.6, 0), (240, 240, 220), emit=0.8, M=M)    # headlights
    k.cbox((0.2, 0.4, 3.9), (-4.5, 1.7, 0), (220, 30, 40), emit=0.5, M=M)
    k.cbox((1.2, 0.5, 0.2), (-0.2, 1.7, 1.95), (30, 60, 160), M=M)            # door badge
    k.cbox((1.2, 0.5, 0.2), (-0.2, 1.7, -1.95), (30, 60, 160), M=M)
    _vehicle_wheels(k, M, (2.9, -2.9), 1.7)
    k.cbox((0.6, 0.25, 2.6), (-0.3, 3.75, 0), (40, 40, 50), ch=0.05, M=M)
    return M


def _ambulance(k, out, pos, yaw):
    M = trans(*pos) @ rot_y(yaw)          # local +X = forward (cab); rear doors at local -X
    k.cbox((8.0, 5.0, 4.4), (-1.5, 3.4, 0), (250, 250, 248), ch=0.25, M=M)     # box body
    k.cbox((8.06, 0.7, 4.46), (-1.5, 2.6, 0), (230, 40, 50), ch=0.05, M=M)     # red stripe
    k.cbox((3.4, 3.2, 4.2), (4.0, 2.5, 0), (250, 250, 248), ch=0.35, M=M)      # cab
    k.cbox((1.2, 1.3, 4.26), (4.6, 3.3, 0), (60, 90, 140), ch=0.2, M=M)        # windscreen band
    k.cbox((0.2, 0.5, 4.0), (5.7, 1.6, 0), (240, 240, 220), emit=0.8, M=M)
    _vehicle_wheels(k, M, (3.6, -3.6), 2.0, r=0.95)
    # open rear: lit interior + two doors swung out
    k.cbox((0.1, 4.2, 3.6), (-5.45, 3.4, 0), (220, 240, 255), emit=0.9, M=M)
    k.cbox((7.0, 0.2, 3.6), (-1.8, 1.5, 0), (210, 214, 224), M=M)
    for s in (-1, 1):
        k.cbox((0.2, 4.4, 1.9), (-6.4, 3.4, s * 2.55), (250, 250, 248), ch=0.06, rot=(0, 0, 0), M=M @ trans(0, 0, 0))
        k.cbox((0.24, 0.6, 1.9), (-6.4, 2.6, s * 2.55), (230, 40, 50), ch=0.04, M=M)
    k.cbox((1.0, 0.3, 3.0), (-6.0, 0.9, 0), (120, 126, 140), ch=0.04, M=M)    # step
    k.cbox((0.6, 0.3, 4.0), (-1.0, 6.05, 0), (40, 40, 50), ch=0.05, M=M)
    out.append(SC.flat_quad((6.0, 1.2), (0, 0, 0), (0, 0, 0), text_img('r_amb', 768, 160, 'AMBULANCE', None,
                                                                    (220, 30, 40)), ('txt', 'r_amb')))
    out[-1]['m'] = M @ trans(-1.5, 4.6, 2.22)
    return M


def _lightbar(M, x, y, t, k_on, colors=(P_RED, P_BLUE), w=2.6):
    """two flashing lamps on a roof bar (local coords of M); returns items."""
    out = []
    r, b = police_k(t)
    for s, col, on in ((-1, colors[0], r), (1, colors[1], b)):
        c = mix(sh(col, 0.35), col, on * k_on)
        p = M @ np.array([x, y, s * w / 4, 1.0])
        out.append({'kind': 'box', 'size': (0.7, 0.45, w / 2 - 0.1), 'color': c, 'bevel': True,
                    'm': M @ trans(x, y, s * w / 4), 'emit': 0.3 + 0.7 * on * k_on, 'cast': False})
        if on * k_on > 0.05:
            out.append(sprite(p[:3], 5.5, col, 0.85 * on * k_on))
            out.append(sprite(p[:3], 1.8, (255, 255, 255), 0.7 * on * k_on))
    return out


POLICE_CAR = (17.5, 0.0, 29.4)
AMBULANCE = (4.6, 0.0, 32.8)


def police_k(t):
    """(red, blue) flash weights 0..1: 3 swaps per second, snappy edges."""
    ph = (t * 3.0) % 1.0
    r = ss(0.0, 0.06, ph) * (1 - ss(0.44, 0.5, ph))
    b = ss(0.5, 0.56, ph) * (1 - ss(0.94, 1.0, ph))
    return r, b


# ================================================================ static build
def _static():
    if 'static' in _C:
        return _C['static']
    ch = _Chunks()

    def kit(name, fn, *a):
        k = Kit('rest_' + name)
        out = []
        fn(k, out, *a)
        ch.add(k.build() + out)

    kit('floor', lambda k, o: _floor_ceiling(k, o))
    kit('back', lambda k, o: _shell_back(k, o))
    kit('left', lambda k, o: _side_wall(k, o, -1))
    kit('right', lambda k, o: _side_wall(k, o, 1))
    kit('front', lambda k, o: _front_wall(k, o))
    for i, x in enumerate(WIN_X):
        kit('win%d' % i, lambda k, o, x=x: _window(k, o, x))
    kit('entr', lambda k, o: _entrance_static(k, o))
    for i, (x, z) in enumerate(TABLES):
        def tb(k, o, x=x, z=z, i=i):
            _table(k, o, (x, 0, z), seed=i)
            for p, yaw in _seat_pair((x, 0, z)):
                _chair(k, p, yaw)
        kit('t%d' % i, tb)
    for i, p in enumerate(CHANDELIERS):
        kit('ch%d' % i, lambda k, o, p=p: _chandelier(k, o, p))
    kit('outside', lambda k, o: _outside(k, o))
    # hero table both ways, cart separately (toggled)
    hk = {}
    for dressed in (True, False):
        k = Kit('rest_hero%d' % dressed)
        o = []
        _hero_static(k, o, dressed)
        hk[dressed] = k.build() + o
    k = Kit('rest_cart')
    _cart_static(k)
    cart = k.build()
    _C['static'] = (ch.list, hk, cart)
    return _C['static']


# ================================================================ dynamic parts
def _swing_doors(kitchen, t):
    """kitchen swing doors (two leaves hinged at the frame, swing toward +Z)."""
    q = round(cl(kitchen) * 60) / 60.0                   # quantised: Kit geometry is cached by name
    k = Kit('rest_kdoor_%d' % int(q * 60))
    lw = KIT_W / 2
    for s in (-1, 1):
        ang = -s * 85.0 * q
        M = trans(KIT_X + s * lw, 0, Z0 + 0.15) @ rot_y(ang)
        k.cbox((lw - 0.05, 6.6, 0.22), (-s * lw / 2, 3.6, 0), WOOD_D, ch=0.06, M=M)
        k.cbox((lw - 0.4, 2.2, 0.3), (-s * lw / 2, 1.7, 0), WOOD, ch=0.05, M=M)
        k.cbox((lw - 0.05, 0.4, 0.28), (-s * lw / 2, 0.5, 0), GOLD_D, ch=0.04, M=M)
        k.frus(12, 0.62, 0.62, 0.3, (-s * lw / 2, 5.0, 0), GOLD, rot=(0, 90, 0), M=M)
        k.frus(12, 0.48, 0.48, 0.34, (-s * lw / 2, 5.0, 0), (236, 248, 255), rot=(0, 90, 0), emit=0.85, M=M)
    items = k.build()
    return items


def _entrance_doors(open_k):
    q = round(ss(0, 1, cl(open_k)) * 60) / 60.0
    k = Kit('rest_edoor_%d' % int(q * 60))
    lw = ENT_W / 2
    for s in (-1, 1):
        ang = -s * 95.0 * q                              # swing inward (-Z)
        M = trans(ENT_X + s * lw, 0, Z1 + FRONT_T / 2) @ rot_y(ang)
        k.cbox((lw - 0.05, ENT_H - 0.1, 0.25), (-s * lw / 2, (ENT_H - 0.1) / 2, 0), WOOD_DD, ch=0.06, M=M)
        k.cbox((lw - 0.7, ENT_H - 2.6, 0.3), (-s * lw / 2, ENT_H / 2 + 0.6, 0), (255, 214, 150), emit=0.35, M=M)
        k.strut((-s * (lw - 0.4), 3.0, 0.25), (-s * (lw - 0.4), 5.0, 0.25), 0.06, GOLD, n=6, M=M)
        k.strut((-s * (lw - 0.4), 3.0, -0.25), (-s * (lw - 0.4), 5.0, -0.25), 0.06, GOLD, n=6, M=M)
    return k.build()


def tape_k(t, t_snap):
    if t_snap is None:
        return 0.0
    return cl((t - t_snap) / 0.14)


def _tape_items(t, t_snap):
    out = []
    if t_snap is None or t < t_snap:
        return out
    for wi, w in enumerate(REST['windows']):
        for si, (p0, p1) in enumerate(w['tape']):
            tau = t - t_snap - 0.05 * (wi * 2 + si)
            if tau <= 0:
                continue
            ext = min(1.0, tau / 0.12)
            ext = 1 - (1 - ext) ** 3
            a, b = np.asarray(p0, float), np.asarray(p1, float)
            L = float(np.linalg.norm(b - a))
            img = _tape_img(L, round(L, 1))
            wob = 0.35 * math.exp(-7.0 * tau) * math.sin(28.0 * tau + si)
            n = 6
            pts = []
            for i in range(n + 1):
                u = i / n * ext
                p = a + (b - a) * u
                p[1] -= wob * math.sin(math.pi * u / max(ext, 1e-3)) + 0.08 * math.sin(math.pi * u)
                pts.append(p)
            W = img.width
            for i in range(n):
                q0, q1 = pts[i], pts[i + 1]
                c = (q0 + q1) / 2
                d = q1 - q0
                Ls = float(np.linalg.norm(d))
                if Ls < 1e-4:
                    continue
                x0 = int(W * ext * i / n) // 8 * 8
                x1 = max(x0 + 8, int(W * ext * (i + 1) / n) // 8 * 8)
                key = ('r_tapeseg', round(L, 1), x0, x1)
                piece = tex(key, lambda img=img, x0=x0, x1=x1: img.crop((x0, 0, min(x1, img.width), img.height)))
                for face in (-1, 1):        # -1: readable from inside, +1: from the street
                    ex = d / Ls
                    if face < 0:
                        ex = ex if ex[0] <= 0 else -ex
                        pc = piece if d[0] <= 0 else piece.transpose(Image.FLIP_LEFT_RIGHT)
                    else:
                        ex = ex if ex[0] >= 0 else -ex
                        pc = piece if d[0] >= 0 else piece.transpose(Image.FLIP_LEFT_RIGHT)
                    ez = np.array([0.0, 0.0, float(face)])
                    ey = np.cross(ez, ex)
                    M = np.eye(4)
                    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = ex, ey, ez, c + ez * 0.02
                    fk = key + (face, d[0] >= 0)
                    pc = tex(fk, lambda pc=pc: pc)
                    out.append({'kind': 'quad', 'size': (Ls * 1.03, 0.62), 'img': pc, 'tex_key': fk, 'm': M,
                                'cast': False, 'emit': 0.35})
    return out


def _police_inside(t, police):
    """red/blue washes streaming through the windows onto the floor + glow on the glass."""
    out = []
    if police <= 0:
        return out
    r, b = police_k(t)
    for i, x in enumerate(WIN_X + (ENT_X,)):
        on_r, on_b = (r, b) if i % 2 == 0 else (b, r)
        for col, on in ((P_RED, on_r), (P_BLUE, on_b)):
            a = on * police
            if a < 0.03:
                continue
            w = WIN_W if i < 3 else ENT_W
            yc = (WIN_Y0 + WIN_Y1) / 2 if i < 3 else ENT_H / 2
            if i < 3:
                out.append({'kind': 'quad', 'size': (w, WIN_Y1 - WIN_Y0), 'color': col,
                            'm': trans(x, yc, Z1 + 0.4), 'alpha': 0.3 * a, 'blend': 'add', 'unlit': True,
                            'cast': False})
            out.append(SC.flat_quad((w + 4.0, 16.0), (x, 0.05, Z1 - 8.0), (0, -90, 0),
                                    _shaft_floor_img(col), ('r_shaftfloor', col), blend='add', unlit=True,
                                    alpha=0.55 * a, decal=True))
            out.append(sprite((x, yc, Z1 + 1.0), 9.0, col, 0.55 * a))
    # big coloured wash on the back wall + ceiling (the whole room flips colour)
    col = P_RED if r >= b else P_BLUE
    a = max(r, b) * police
    out.append({'kind': 'quad', 'size': (X1 - X0, CEIL), 'color': col, 'm': trans(0, CEIL / 2, Z0 + 0.1),
                'alpha': 0.22 * a, 'blend': 'add', 'unlit': True, 'cast': False})
    for s in (-1, 1):       # side walls catch it too
        out.append({'kind': 'quad', 'size': (Z1 - Z0, CEIL), 'color': col,
                    'm': trans(s * (X1 - 0.3), CEIL / 2, (Z0 + Z1) / 2) @ rot_y(-s * 90),
                    'alpha': 0.14 * a, 'blend': 'add', 'unlit': True, 'cast': False})
    return out


def _shaft_floor_img(col):
    def f():
        W, H = 128, 256
        a = np.zeros((H, W, 4), np.uint8)
        y = np.linspace(0, 1, H)[:, None]
        x = np.abs(np.linspace(-1, 1, W))[None, :]
        al = (1 - y) ** 1.3 * np.clip(1.15 - x ** 4, 0, 1)
        a[..., 0], a[..., 1], a[..., 2] = col
        a[..., 3] = (al * 255).astype(np.uint8)
        return Image.fromarray(a, 'RGBA')
    return tex(('r_shaftfloor', col), f)


def _vehicles(t, police, out_k):
    """police car (+ ambulance when out_k) with flashing bars; light washes on the sidewalk."""
    k = Kit('rest_veh%d' % int(out_k))
    out = []
    Mp = _police_car(k, out, POLICE_CAR, 0.0)
    if out_k:
        Ma = _ambulance(k, out, AMBULANCE, -90.0)
    items = k.build() + out
    items += _lightbar(Mp, -0.3, 4.05, t, police)
    if out_k:
        items += _lightbar(Ma, 2.6, 6.4, t + 0.17, police, colors=(P_RED, (255, 255, 255)), w=3.6)
    r, b = police_k(t)
    for col, on in ((P_RED, r), (P_BLUE, b)):
        if on * police > 0.03:
            items.append(SC.flat_quad((22.0, 14.0), (POLICE_CAR[0], SW_Y + 0.04, 24.0), (0, -90, 0),
                                      SL.P._radial('glow', col), ('sl_glow', col), blend='add', unlit=True,
                                      alpha=0.35 * on * police, decal=True))
            items.append({'kind': 'quad', 'size': (40.0, 14.0), 'color': col, 'm': trans(POLICE_CAR[0], 7.0, Z1 + 0.7),
                          'alpha': 0.08 * on * police, 'blend': 'add', 'unlit': True, 'cast': False})
    return items


_VEH = {}


def _veh_cached(t, police, out_k):
    # geometry is static; only the light bar items change -> rebuild cheap (Kit cached in SL._GEO by name)
    return _vehicles(t, police, out_k)


# ================================================================ public: dining room
def restaurant_items(t=0.0, cam=None, police=0.0, tape=None, entrance=0.0, kitchen=0.0, hero=True, cart=True):
    chunks, hk, cart_items = _static()
    out = _gather(chunks, cam)
    out += hk[bool(hero)]
    if cart:
        out += cart_items
    out += _swing_doors(kitchen, t)
    out += _entrance_doors(entrance)
    out += _tape_items(t, tape)
    if police > 0:
        out += _police_inside(t, police)
        if cam is None or _visible(cam, np.array([POLICE_CAR[0], 3.0, POLICE_CAR[2]]), 6.0):
            out += _vehicles(t, police, False)
    # candle flicker: tiny animated sprite jitter on the hero candles
    x, _, z = HT
    fl = 0.85 + 0.15 * math.sin(t * 23.0) * math.sin(t * 7.3 + 1.0)
    if hero:
        cx, cy, cz = REST['candles'][0]
        out.append(sprite((cx, TOP + 0.85, cz), 1.2 * fl, (255, 190, 100), 0.25))
    return out


def restaurant_look(mode='candle', t=0.0, center=None, radius=16, police=1.0):
    base = {'sky': {'top': (14, 18, 46), 'horizon': (52, 60, 120), 'bottom': (30, 30, 60), 'stars': 0.3},
            'light': {'dir': (0.3, -1.0, -0.55), 'ambient': 0.62, 'key': 0.46, 'color': (255, 210, 150),
                      'ambient_color': (238, 206, 196)},
            'shadows': {'strength': 0.35, 'radius': radius, 'soft': 1.3,
                        'center': tuple(center) if center is not None else (HT[0], 0.0, HT[2] - 2.0)},
            'post': {'bloom': 0.24, 'vignette': 0.3, 'grade': (255, 242, 228), 'saturation': 1.14}}
    if mode == 'police':
        r, b = police_k(t)
        k = cl(police)
        tint = mix((238, 206, 196), (255, 90, 110), 0.82 * r * k)
        tint = mix(tint, (120, 146, 255), 0.82 * b * k)
        key = mix((255, 210, 150), (255, 80, 100), 0.75 * r * k)
        key = mix(key, (100, 140, 255), 0.75 * b * k)
        base['light'].update({'ambient': 0.6, 'key': 0.5, 'color': key, 'ambient_color': tint})
        base['post'] = {'bloom': 0.32, 'vignette': 0.34, 'grade': (255, 246, 246), 'saturation': 1.18}
    return base


# ================================================================ public: street outside
def _outside_static():
    if 'out' in _C:
        return _C['out']
    _C['out'] = None
    return None


def street_out_items(t=0.0, cam=None, police=1.0, tape=None, entrance=1.0):
    chunks, hk, cart_items = _static()
    out = _gather(chunks, cam)
    out += hk[True]
    out += _entrance_doors(entrance)
    out += _tape_items(t, tape)
    out += _vehicles(t, police, True)
    return out


def street_out_look(t=0.0, police=1.0, center=None):
    r, b = police_k(t)
    k = cl(police)
    amb = mix((196, 200, 242), (255, 120, 140), 0.45 * r * k)
    amb = mix(amb, (120, 150, 255), 0.45 * b * k)
    return {'sky': {'top': (10, 14, 40), 'horizon': (50, 56, 116), 'bottom': (30, 30, 60), 'stars': 0.6,
                    'twinkle_t': t},
            'light': {'dir': (-0.35, -1.0, -0.75), 'ambient': 0.64, 'key': 0.5, 'color': (255, 220, 170),
                      'ambient_color': amb},
            'shadows': {'strength': 0.35, 'radius': 22, 'soft': 1.3,
                        'center': tuple(center) if center is not None else (ENT_X + 3.0, 0.0, 24.0)},
            'post': {'bloom': 0.34, 'vignette': 0.3, 'grade': (240, 240, 255), 'saturation': 1.16}}


# ================================================================ backdrop (wrong-pipe cutaway)
BACK_O = (0.0, 0.0, -3000.0)


def backdrop_items(t=0.0, color=None):
    col = color or (255, 214, 120)
    k = 'r_backdrop_%d_%d_%d' % col

    def f():
        W, H = 270, 480
        y, x = np.mgrid[0:H, 0:W].astype(float)
        u, v = (x / W - 0.5) * 2, (y / H - 0.42) * 2
        r = np.sqrt(u * u + (v * 0.6) ** 2)
        c0 = np.array(col, float)
        c1 = c0 * 0.62
        a = np.clip(r, 0, 1)[..., None]
        rgb = c0 * (1 - a) + c1 * a
        # faint diagonal stripes
        rgb *= (1 - 0.05 * ((np.floor((x + y) / 30) % 2) == 0))[..., None]
        im = np.dstack([np.clip(rgb, 0, 255), np.full((H, W), 255.0)]).astype(np.uint8)
        return Image.fromarray(im, 'RGBA')
    img = tex(k, f)
    return [SC.flat_quad((40.0, 71.1), (BACK_O[0], BACK_O[1] + 30.0, BACK_O[2] - 30.0), (0, 0, 0), img, k,
                         unlit=True)]


def backdrop_look():
    return {'sky': (40, 30, 30), 'light': {'dir': (0.3, -0.6, -1.0), 'ambient': 0.7, 'key': 0.4},
            'post': {'bloom': 0.1, 'vignette': 0.25, 'grade': (255, 255, 255), 'saturation': 1.1}}


# ================================================================ landmarks
def _head(p, yaw, fwd=0.15):
    a = math.radians(yaw)
    return (round(p[0] + math.sin(a) * fwd, 3), round(SEAT_Y + 2.32, 3), round(p[2] + math.cos(a) * fwd, 3))


def _win(x):
    zi = Z1 - 0.45
    return {'center': (x, (WIN_Y0 + WIN_Y1) / 2, Z1 + 0.3), 'size': (WIN_W, WIN_Y1 - WIN_Y0),
            'p0': (x - WIN_W / 2 - 0.6, WIN_Y1 - 0.9, zi), 'p1': (x + WIN_W / 2 + 0.6, WIN_Y0 + 1.6, zi),
            'tape': [((x - WIN_W / 2 - 0.6, WIN_Y1 - 0.9, zi), (x + WIN_W / 2 + 0.6, WIN_Y0 + 1.6, zi)),
                     ((x - WIN_W / 2 - 0.6, WIN_Y0 + 2.4, zi - 0.06), (x + WIN_W / 2 + 0.6, WIN_Y1 - 2.2, zi - 0.06))]}


REST = {
    'hero_table': HT, 'hero_r': HT_R, 'table_top': TOP, 'seat_y': SEAT_Y,
    'milo_seat': _ML, 'milo_yaw': MILO_YAW, 'milo_head': _head(_ML, MILO_YAW),
    'date_seat': _DL, 'date_yaw': DATE_YAW, 'date_head': _head(_DL, DATE_YAW),
    'breadsticks': (HT[0] + 0.05, TOP, HT[2] + 0.3),
    'candles': [(HT[0] + 0.05, TOP, HT[2] - 0.75), (HT[0] + 0.35, TOP, HT[2] - 0.55)],
    'milo_plate': None, 'date_plate': None,
    'flop_head': (HT[0] - 0.6, TOP + 0.5, HT[2] - 0.1),
    'date_fall': (_DL[0] + 1.6, 0.0, _DL[2] - 1.2),
    'busboy_start': [(AISLE_X - 0.7, 0.0, -13.6), (AISLE_X + 0.7, 0.0, -13.6)],
    'busboy_path': [(AISLE_X, 0.0, -13.6), (AISLE_X, 0.0, 5.6)],
    'waiter_spot': (AISLE_X, 0.0, 6.3), 'waiter_yaw': -90.0,
    'dessert_cart': CART, 'cart_top': 2.6, 'waiter_land': (AISLE_X + 0.4, 0.0, 13.0),
    'aisle': ((AISLE_X, AISLE_Z0), (AISLE_X, AISLE_Z1), AISLE_W),
    'windows': [_win(x) for x in WIN_X],
    'entrance': (ENT_X, 0.0, Z1), 'entrance_size': (ENT_W, ENT_H),
    'hazmat_path': [(ENT_X, 0.0, 24.0), (ENT_X, 0.0, Z1 + 0.5), (ENT_X, 0.0, 13.0), (5.5, 0.0, 10.5)],
    'hazmat_spots': [(ENT_X - 1.8, 0.0, 13.6), (ENT_X + 1.6, 0.0, 12.6), (6.4, 0.0, 11.0), (ENT_X, 0.0, 15.6)],
    'kitchen_doors': (KIT_X, 0.0, Z0), 'kitchen_size': (KIT_W, KIT_H),
    'chef_path': [(KIT_X, 0.0, Z0 - 1.5), (KIT_X, 0.0, 4.0), (7.6, 0.0, 11.0), (ENT_X, 0.0, 15.0),
                  (ENT_X, 0.0, Z1 + 3.0), (ENT_X - 4.0, 0.0, 24.0)],
    'stretcher_path': [(HT[0] + 0.5, 0.0, HT[2] + 3.0), (ENT_X - 1.0, 0.0, 14.5), (ENT_X, 0.0, Z1 + 0.5),
                       (ENT_X - 1.2, 0.0, 22.6), (AMBULANCE[0], 0.0, 25.6)],
    'host_stand': (13.0, 0.0, 13.4), 'chandeliers': CHANDELIERS,
    'police_car': POLICE_CAR, 'ambulance': AMBULANCE, 'ambulance_rear': (AMBULANCE[0], 0.0, AMBULANCE[2] - 6.6),
    'sidewalk_y': SW_Y, 'backdrop': BACK_O,
}


def _path_pt(path, s):
    P = [np.asarray(p, float) for p in path]
    L = [float(np.linalg.norm(P[i + 1] - P[i])) for i in range(len(P) - 1)]
    d = cl(s) * sum(L)
    for i, l in enumerate(L):
        if d <= l or i == len(L) - 1:
            return P[i] + (P[i + 1] - P[i]) * (d / max(l, 1e-9))
        d -= l
    return P[-1]


def path_pt(name, s):
    """point at fraction s (0..1, by length) along REST[name] (busboy_path, chef_path, stretcher_path...)."""
    return tuple(float(v) for v in _path_pt(REST[name], s))


def busboy_cam(s, fov=48):
    """low 3/4 front tracking cam for the busboys flying along the aisle (s 0..1 = kitchen -> waiter)."""
    p = _path_pt(REST['busboy_path'], s)
    return {'pos': (p[0] - 2.6, 3.6, p[2] + 9.0), 'target': (p[0] + 0.3, 2.4, p[2] + 0.5), 'fov': fov}


def chef_cam(s, fov=50):
    p = _path_pt(REST['chef_path'][:3], s)
    return {'pos': (p[0] - 3.4, 5.2, min(p[2] + 10.0, 16.8)), 'target': (p[0] + 0.2, 3.4, p[2]), 'fov': fov}


def stretcher_cam(s, fov=46):
    p = _path_pt(REST['stretcher_path'][2:], s)
    return {'pos': (p[0] + 2.4, 4.8, p[2] + 8.0), 'target': (p[0] - 0.3, 3.1, p[2] - 0.8), 'fov': fov}


def ecu_cam(point, dist=5.0, fov=30, yaw=0.0, up=0.0, lift=0.0):
    a = math.radians(yaw)
    p = np.asarray(point, float)
    pos = p + np.array([math.sin(a) * dist, up, math.cos(a) * dist])
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in p + np.array([0, lift, 0])),
            'fov': fov}


_MH, _DH = REST['milo_head'], REST['date_head']
CAMS = {
    'two_shot': {'pos': (HT[0] + 0.05, 6.8, HT[2] + 9.35), 'target': (HT[0] + 0.05, 3.0, HT[2] - 1.15), 'fov': 40},
    'milo_close': ecu_cam(_MH, dist=6.0, fov=30, yaw=MILO_YAW - 38, up=0.6, lift=-0.4),
    'date_close': ecu_cam(_DH, dist=6.0, fov=30, yaw=DATE_YAW + 38, up=0.6, lift=-0.4),
    'wide_room': {'pos': (-12.0, 10.5, 16.0), 'target': (1.5, 2.0, -5.0), 'fov': 56},
    'busboy_track': busboy_cam(0.5),
    'cart_impact': {'pos': (-1.0, 4.4, 15.5), 'target': (CART[0], 2.4, CART[2] - 0.5), 'fov': 42},
    'flop_close': {'pos': (HT[0] - 2.4, TOP + 1.3, HT[2] + 3.2), 'target': (HT[0] - 0.2, TOP + 0.45, HT[2] - 0.05),
                   'fov': 40},
    'windows': {'pos': (-4.6, 6.4, -6.0), 'target': (-4.4, 5.4, 18.0), 'fov': 50},
    'entrance': {'pos': (3.5, 5.4, 3.5), 'target': (ENT_X, 3.8, 18.0), 'fov': 46},
    'chef_track': chef_cam(0.55),
    'stretcher': stretcher_cam(0.4),
    'street_wide': {'pos': (18.0, 9.0, 44.5), 'target': (7.0, 5.0, 21.0), 'fov': 54},
    'backdrop': {'pos': (BACK_O[0], BACK_O[1] + 30.0, BACK_O[2] + 30.0),
                 'target': (BACK_O[0], BACK_O[1] + 30.0, BACK_O[2] - 30.0), 'fov': 60},
}


if __name__ == '__main__':
    import time
    t0 = time.time()
    a = restaurant_items(0.5)
    print('restaurant', len(a), f'{time.time() - t0:.2f}s')
    t0 = time.time()
    a = street_out_items(0.5)
    print('street', len(a), f'{time.time() - t0:.2f}s')
