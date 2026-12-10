"""set_carwash.py - HEIST film S04 b3 - S07: night CAR WASH tunnel + exit BARRICADE LOT, CRUISER BACKSEAT, JAIL CELL.
Low-poly, flat-shaded faceted geometry merged per colour (set_court.Kit), saturated toy palette, night but readable
(key on faces, low fog, low bloom).  No brands: signs say "CAR WASH $8", "EXIT", "WASH", "C-8".

CONTRACT
    wash_items(t=0.0, cam=None, police=0.0) -> [items]  car wash building (tunnel + both facades), entry lane, exit
            lot, street lights, far skyline.  Neon flickers/chases with t, interior lights pulse.  police 0..1 adds
            red/blue strobe pools on the asphalt at the 8 cruiser slots + washes on the exit facade (props_ch timing).
            cam = frame cam: off-screen chunks are culled.
    wash_look(mode='night'|'tunnel'|'police', t=0.0, face='front', police=1.0, center=None, radius=24) -> look.
            face='front' keys faces looking +Z (Milo in the car / at the exit, cams looking -Z);
            face='back' keys surfaces looking -Z (entrance facade, cams looking +Z).
    police_k(t) -> (red, blue) 0..1  (= props_ch.police_lights at 2 Hz; drive overlay flashes with it).
    car_at(s) -> (pos, yaw)  car path s 0..1: car_enter (0) .. car_inside (0.45) .. car_exit (0.8) .. car_stop (1).
    backseat_items(t=0.0, cam=None, speed=1.0, police=1.0) -> [items]  cruiser rear seat; city scrolls past.
    backseat_look(t=0.0, police=1.0) -> look (dim cool, dash glow, passing street-light sweeps + soft red/blue).
    cell_items(t=0.0, cam=None, door=True) -> [items]  jail cell + corridor; door=True draws MY placeholder-free
            frame only (the sliding door itself is props_hx's: see WASH['cell_door']).
    cell_look(face='front') -> look (harsh overhead white-green).  face='back' for cams inside looking +Z.
    driver_cam(head, side=1, dist=4.2, fov=36), face_cam(head, yaw, dist, fov, up, lift): re-aim helpers.
LANDMARKS  WASH dict (world coords), CAMS.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import trans, rot_x, rot_y, rot_z, scale_m
import set_launch as SL
import set_court as SC
import set_safehouse as SH
import set_restaurant as SR
import props_ch as PC

Kit, text_img, rng, mix, sh, cl, ss, tex, c4, font = (SC.Kit, SC.text_img, SC.rng, SC.mix, SC.sh, SC.cl, SC.ss,
                                                      SC.tex, SC.c4, SC.font)
sprite, _quad, _radial_img, _streak_img = SL.sprite, SH._quad, SH._radial_img, SH._streak_img
I4 = np.eye(4)
_C = {}

# ================================================================ palette
ASPH = (58, 62, 80)
ASPH_D = (44, 46, 62)
CURB = (170, 168, 176)
LINE = (236, 236, 226)
YEL = (255, 200, 50)
TEAL = (34, 170, 196)
TEAL_D = (22, 116, 150)
WHITE = (240, 242, 246)
NAVY = (36, 48, 96)
ROOF = (60, 70, 110)
PINK = (255, 60, 180)
CYAN = (60, 230, 255)
LIME = (140, 255, 90)
YNEON = (255, 220, 60)
STEEL = (176, 184, 198)
STEEL_D = (96, 104, 122)
STEEL_DD = (56, 60, 74)
INK = (28, 28, 36)
TILE_A = (120, 196, 230)
TILE_B = (90, 160, 210)
SODIUM = (255, 210, 150)
BRUSH_B = (40, 120, 255)

# ================================================================ layout (car wash at origin)
TX = 5.2                 # tunnel inner half width
TZ0, TZ1 = -13.0, 13.0   # entrance / exit planes
TH = 8.2                 # opening / inner height
TOP = 10.8               # roof top
FW = 8.4                 # facade half width
FH = 13.2                # facade top (sign on top)
CAR_ENTER = (0.0, 0.0, -21.0)
CAR_INSIDE = (0.0, 0.0, -1.5)
CAR_EXIT = (0.0, 0.0, 17.5)
CAR_STOP = (0.0, 0.0, 24.0)
STATIONS = (-7.0, -1.5, 5.0)
FOAM_Z = -10.5
DRY_Z = 9.5
RING_A, RING_B = 14.5, 16.0      # cruiser ellipse half axes (x, z) around CAR_STOP
LAMPS = [(-17.0, 19.0), (17.0, 19.0), (-21.0, 44.0), (21.0, 44.0), (-12.0, -30.0), (12.0, -30.0)]


def _cam(pos, target, fov):
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in target), 'fov': float(fov)}


def _yaw_to(a, b):
    return math.degrees(math.atan2(b[0] - a[0], b[2] - a[2]))


def _cruiser_slots():
    out = []
    for th in np.linspace(-96.0, 96.0, 8):
        r = math.radians(th)
        p = (CAR_STOP[0] + RING_A * math.sin(r), 0.0, CAR_STOP[2] + RING_B * math.cos(r))
        out.append({'pos': tuple(round(v, 3) for v in p), 'yaw': round(_yaw_to(p, CAR_STOP), 2)})
    return out


CRUISERS = _cruiser_slots()


# ================================================================ chunk culling (same scheme as set_restaurant)
def _gather(chunks, cam):
    out = []
    for items, c, r in chunks:
        if SR._visible(cam, c, r):
            out += items
    return out


def _chunk(items):
    c, r = SR._bound(items)
    return (items, c, r)


# ================================================================ textures
def _asphalt_img():
    """lot ground x -48..48, z -52..84 (96 x 136 units, 8 px/unit).  Image x = world x, image y = world z."""
    def f():
        ppu = 8
        X0, Z0, W, D = -48.0, -52.0, 96.0, 136.0
        Wp, Hp = int(W * ppu), int(D * ppu)
        im = Image.new('RGBA', (Wp, Hp), c4(ASPH))
        d = ImageDraw.Draw(im)
        r = rng(9101)
        for _ in range(2600):
            x, y = r.uniform(0, Wp), r.uniform(0, Hp)
            s = r.uniform(5, 22)
            c = mix(ASPH, ASPH_D if r.random() < 0.5 else (70, 74, 94), r.uniform(0.15, 0.45))
            d.polygon([(x, y - s), (x + s * 1.3, y), (x + s * 0.2, y + s * 0.8), (x - s, y + s * 0.2)], fill=c4(c))

        def P(x, z):
            return ((x - X0) * ppu, (z - Z0) * ppu)
        for _ in range(14):                                   # glossy puddles
            x, z = r.uniform(-30, 30), r.uniform(-40, 70)
            if abs(x) < 9 and -14 < z < 14:
                continue
            a, b = r.uniform(1.5, 4.0), r.uniform(0.8, 2.0)
            p0, p1 = P(x - a, z - b), P(x + a, z + b)
            d.ellipse((p0[0], p0[1], p1[0], p1[1]), fill=c4((84, 96, 134)))
        # entry lane: two solid lines + chevrons pointing +Z (into the tunnel)
        for x in (-5.4, 5.4):
            a, b = P(x - 0.15, -50), P(x + 0.15, TZ0)
            d.rectangle((a[0], a[1], b[0], b[1]), fill=c4(LINE))
        for z in (-38.0, -26.0):
            for k in range(2):
                zz = z + k * 2.2
                d.polygon([P(-2.6, zz), P(0, zz + 2.2), P(2.6, zz), P(2.6, zz - 0.7), P(0, zz + 1.5),
                           P(-2.6, zz - 0.7)], fill=c4(YEL))
        # exit lot: stall lines along both sides + a faded STOP bar
        for sx in (-1, 1):
            for z in np.arange(30.0, 70.0, 4.5):
                a, b = P(sx * 26 - 4.5, z - 0.12), P(sx * 26 + 4.5, z + 0.12)
                d.rectangle((min(a[0], b[0]), a[1], max(a[0], b[0]), b[1]), fill=c4(mix(LINE, ASPH, 0.35)))
        a, b = P(-5.0, 15.0), P(5.0, 15.4)
        d.rectangle((a[0], a[1], b[0], b[1]), fill=c4(mix(LINE, ASPH, 0.25)))
        return im
    return tex('cw_asph', f)


def _floor_img():
    def f():
        W, H = 352, 832                                      # 11 x 26 units (32 ppu)
        im = Image.new('RGBA', (W, H), c4((96, 104, 124)))
        d = ImageDraw.Draw(im)
        r = rng(9102)
        for i in range(0, W, 32):
            for j in range(0, H, 32):
                d.rectangle((i + 1, j + 1, i + 31, j + 31), fill=c4(mix((96, 104, 124), (120, 132, 156),
                                                                         r.uniform(0, 0.7))))
        for _ in range(10):
            x, y = r.uniform(30, W - 30), r.uniform(30, H - 30)
            d.ellipse((x - 40, y - 18, x + 40, y + 18), fill=c4((130, 170, 214)))
        return im
    return tex('cw_floor', f)


def _tile_wall_img():
    def f():
        W, H = 832, 262                                     # 26 x 8.2 (32 ppu)
        im = Image.new('RGBA', (W, H), c4(TILE_A))
        d = ImageDraw.Draw(im)
        r = rng(9103)
        for i in range(0, W, 24):
            for j in range(0, H, 24):
                c = mix(TILE_A, TILE_B, r.uniform(0, 0.6))
                d.rectangle((i + 1, j + 1, i + 22, j + 22), fill=c4(c))
        d.rectangle((0, 150, W, 176), fill=c4((255, 214, 60)))           # yellow band
        d.rectangle((0, 176, W, 186), fill=c4((240, 80, 160)))
        d.rectangle((0, H - 30, W, H), fill=c4((60, 80, 120)))           # dark kick base
        for _ in range(40):                                              # drips / wet streaks
            x = r.uniform(0, W)
            y0 = r.uniform(0, 120)
            d.line((x, y0, x, y0 + r.uniform(40, 140)), fill=c4((210, 240, 255)), width=int(r.integers(2, 5)))
        return im
    return tex('cw_tilewall', f)


def _sign_img():
    def f():
        W, H = 1024, 340
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, W - 1, H - 1), radius=60, fill=c4(NAVY))
        d.rounded_rectangle((14, 14, W - 15, H - 15), radius=50, outline=c4(PINK), width=14)
        r = rng(9104)
        for _ in range(16):                                  # bubbles
            x, y, s = r.uniform(40, W - 40), r.uniform(40, H - 40), r.uniform(10, 34)
            d.ellipse((x - s, y - s, x + s, y + s), outline=c4((150, 230, 255)), width=5)
        fn = SC.fit_font(d, 'CAR WASH', W * 0.82, 170)
        d.text((W / 2, H * 0.4), 'CAR WASH', font=fn, fill=c4(CYAN), anchor='mm', stroke_width=8,
               stroke_fill=c4((10, 40, 90)))
        fn2 = font(110)
        d.rounded_rectangle((W / 2 - 120, H * 0.66, W / 2 + 120, H * 0.66 + 100), radius=24, fill=c4(YNEON))
        d.text((W / 2, H * 0.66 + 52), '$8', font=fn2, fill=c4((200, 20, 60)), anchor='mm')
        return im
    return tex('cw_sign', f)


def _pylon_img():
    def f():
        W, H = 360, 720
        im = Image.new('RGBA', (W, H), c4(NAVY))
        d = ImageDraw.Draw(im)
        d.rectangle((10, 10, W - 11, H - 11), outline=c4(CYAN), width=10)
        for i, wd in enumerate(('CAR', 'WASH')):
            d.text((W / 2, 130 + i * 170), wd, font=font(130), fill=c4(WHITE), anchor='mm', stroke_width=6,
                   stroke_fill=c4(TEAL_D))
        d.rounded_rectangle((60, 470, W - 60, 660), radius=30, fill=c4(YNEON))
        d.text((W / 2, 566), '$8', font=font(150), fill=c4((210, 20, 60)), anchor='mm')
        return im
    return tex('cw_pylon', f)


def _city_strip_img():
    """night city band seen from the cruiser windows (tileable horizontally)."""
    def f():
        W, H = 1024, 256
        im = Image.new('RGBA', (W, H), c4((18, 22, 52)))
        d = ImageDraw.Draw(im)
        r = rng(9105)
        x = 0
        cols = [(46, 40, 90), (34, 52, 100), (70, 44, 80), (40, 60, 90)]
        while x < W:
            bw = int(r.integers(70, 150))
            bw = min(bw, W - x)
            top = int(r.integers(10, 110))
            c = cols[int(r.integers(0, len(cols)))]
            d.rectangle((x, top, x + bw - 3, H), fill=c4(c))
            for wy in range(top + 12, H - 40, 26):
                for wx in range(x + 8, x + bw - 16, 20):
                    if r.random() < 0.5:
                        d.rectangle((wx, wy, wx + 10, wy + 14),
                                    fill=c4((255, 210, 120) if r.random() < 0.7 else (150, 210, 255)))
            x += bw
        d.rectangle((0, H - 30, W, H), fill=c4((30, 30, 44)))
        for i in range(4):                                     # street lamp heads
            lx = 128 + i * 256
            d.rectangle((lx - 3, 90, lx + 3, H - 30), fill=c4((20, 20, 30)))
            d.ellipse((lx - 16, 80, lx + 16, 100), fill=c4((255, 230, 170)))
        return im
    return tex('cw_city', f)


def _cell_wall_img(w, h, key):
    return SH._concrete_img(w, h, ('cw_' + key), (150, 152, 150), ppu=30, blocks=True)


def _tally_img():
    def f():
        W, H = 300, 200
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for g in range(4):
            for row in range(2):
                x0, y0 = 14 + g * 72, 18 + row * 92
                for i in range(4):
                    d.line((x0 + i * 13, y0, x0 + i * 13 + 3, y0 + 62), fill=(50, 50, 56, 230), width=5)
                d.line((x0 - 6, y0 + 50, x0 + 52, y0 + 10), fill=(50, 50, 56, 230), width=5)
        return im
    return tex('cw_tally', f)


# ================================================================ car wash: pieces
def _ground(k, out):
    out.append({'kind': 'box', 'size': (96.0, 0.2, 136.0), 'color': ASPH, 'bevel': False,
                'm': trans(0, -0.1, 16.0), 'tex': {'top': _asphalt_img()}, 'tex_key': 'cw_asph', 'cast': False})
    # curbs along the entry lane + lot edges, islands with grass
    for sx in (-1, 1):
        k.cbox((0.7, 0.4, 34.0), (sx * 9.4, 0.2, -30.0), CURB, ch=0.08, cast=False)
        k.cbox((3.0, 0.45, 30.0), (sx * 11.2, 0.22, -30.0), (70, 150, 80), ch=0.1, cast=False)
        k.cbox((0.7, 0.4, 60.0), (sx * 36.0, 0.2, 50.0), CURB, ch=0.08, cast=False)
        for i in range(6):                                     # yellow bollards along the entry lane
            z = -42.0 + i * 5.0
            k.frus(8, 0.32, 0.32, 1.8, (sx * 7.8, 0.9, z), YEL)
            k.frus(8, 0.34, 0.34, 0.2, (sx * 7.8, 1.3, z), INK)
    # far street + skyline (night windows)
    k.cbox((140.0, 0.3, 8.0), (0, 0.0, 86.0), (150, 150, 160), cast=False)
    out.append(_quad((140.0, 26.0), trans(0, 13.0, 96.0) @ rot_y(180), SR._facade_far_img(), 'r_farfacade',
                     emit=0.3))
    out.append(_quad((140.0, 26.0), trans(0, 13.0, -62.0), SR._facade_far_img(), 'r_farfacade', emit=0.3))
    # low fence segments along the lot sides
    for sx in (-1, 1):
        for z in np.arange(22.0, 80.0, 6.0):
            k.cbox((0.25, 2.2, 0.25), (sx * 37.5, 1.1, z), STEEL_D, ch=0.04)
        k.cbox((0.12, 0.12, 58.0), (sx * 37.5, 2.0, 51.0), STEEL_D, ch=0.02)
        k.cbox((0.12, 0.12, 58.0), (sx * 37.5, 1.0, 51.0), STEEL_D, ch=0.02)


def _lamp(k, out, x, z):
    h = 12.0
    k.frus(8, 0.5, 0.5, 0.7, (x, 0.35, z), STEEL_DD)
    k.frus(8, 0.24, 0.17, h, (x, h / 2, z), (52, 56, 76))
    d = -1 if x > 0 else 1
    k.strut((x, h - 0.3, z), (x + d * 2.0, h + 0.2, z), 0.1, (52, 56, 76), n=5)
    k.cbox((1.7, 0.35, 0.8), (x + d * 2.3, h + 0.15, z), (52, 56, 76), ch=0.06)
    k.cbox((1.4, 0.08, 0.6), (x + d * 2.3, h - 0.06, z), SODIUM, emit=1.0, cast=False)
    lx = x + d * 2.3
    out.append(sprite((lx, h - 0.3, z), 4.5, (255, 200, 130), 0.55))
    out.append(sprite((lx, h - 0.2, z), 1.4, (255, 250, 220), 0.8))
    out.append(_quad((16.0, 16.0), trans(lx, 0.03, z) @ rot_x(-90), _radial_img('cwlamp', SODIUM, 1.5),
                     ('shrad', 'cwlamp'), blend='add', unlit=True, alpha=0.32, decal=True))
    out.append({'kind': 'cone', 'radius': 4.6, 'height': h - 0.4, 'segments': 16, 'color': (255, 214, 160),
                'pos': (lx, (h - 0.4) / 2, z), 'alpha': 0.018, 'blend': 'add', 'unlit': True, 'cast': False})


def _neon(k, out, a, b, col, r=0.09, glow=True):
    k.strut(a, b, r, col, n=6, emit=1.0, unlit=True, cast=False)
    if glow:
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = max(1, int(np.linalg.norm(b - a) / 2.2))
        for i in range(n):
            p = a + (b - a) * (i + 0.5) / n
            out.append(sprite(p, 1.9, col, 0.35))


def _facade(k, out, z, face, entrance):
    """face = +1: facade faces +Z (exit), -1: faces -Z (entrance)."""
    zc = z + face * 0.6
    sx = FW - TX
    for s in (-1, 1):                                          # pillars
        k.cbox((sx, FH - 2.6, 1.4), (s * (TX + sx / 2), (FH - 2.6) / 2, zc), TEAL, ch=0.15)
        k.cbox((sx + 0.2, 0.9, 1.6), (s * (TX + sx / 2), 0.45, zc), TEAL_D, ch=0.1)
        k.cbox((0.5, TH, 1.55), (s * (TX + 0.25), TH / 2, zc), WHITE, ch=0.1)
    k.cbox((FW * 2, FH - 2.6 - TH, 1.4), (0, TH + (FH - 2.6 - TH) / 2, zc), TEAL, ch=0.15)
    k.cbox((TX * 2 + 1.0, 0.5, 1.55), (0, TH + 0.25, zc), WHITE, ch=0.1)
    k.cbox((FW * 2 + 0.6, 0.6, 1.9), (0, FH - 2.6, zc), WHITE, ch=0.12)
    # stripes (yellow/pink) across the lintel
    k.cbox((FW * 2 + 0.05, 0.35, 1.45), (0, TH + 1.25, zc), YNEON, ch=0.05)
    k.cbox((FW * 2 + 0.05, 0.25, 1.45), (0, TH + 1.75, zc), PINK, ch=0.05)
    # neon arch around the opening
    fz = zc + face * 0.82
    col = PINK if entrance else LIME
    pts = [(-TX - 0.55, 0.4), (-TX - 0.55, TH + 0.5), (TX + 0.55, TH + 0.5), (TX + 0.55, 0.4)]
    for a, b in zip(pts[:-1], pts[1:]):
        _neon(k, out, (a[0], a[1], fz), (b[0], b[1], fz), col)
    # big sign on the roof edge
    sy = FH - 2.3 + 2.0
    k.cbox((FW * 2 - 1.0, 4.2, 0.5), (0, sy, zc), NAVY, ch=0.1)
    for s in (-1, 1):
        k.cbox((0.3, 2.5, 0.3), (s * 4.5, FH - 2.0, zc), STEEL_D, ch=0.05)
    if entrance:
        out.append(_quad((FW * 2 - 1.2, 4.0), trans(0, sy, zc + face * 0.27) @ rot_y(180 if face < 0 else 0),
                         _sign_img(), 'cw_sign', unlit=True, emit=0.9))
    else:
        out.append(_quad((FW * 2 - 1.2, 4.0), trans(0, sy, zc + face * 0.27) @ rot_y(180 if face < 0 else 0),
                         text_img('cw_exit', 1024, 340, 'EXIT', NAVY, LIME, size=230, outline=(10, 60, 30),
                                  border=LIME, radius=60), ('txt', 'cw_exit'), unlit=True, emit=0.9))
    out.append(sprite((0, sy, zc + face * 1.5), 14.0, CYAN if entrance else LIME, 0.22))


def _shell(k, out):
    L = TZ1 - TZ0
    for s in (-1, 1):
        # outer side walls + roof
        k.cbox((1.2, TOP, L), (s * (TX + 0.6), TOP / 2, 0), WHITE, ch=0.1)
        k.cbox((0.1, 1.2, L), (s * (TX + 1.25), 4.0, 0), TEAL, ch=0.02, cast=False)
        k.cbox((0.1, 0.4, L), (s * (TX + 1.25), 5.0, 0), YNEON, ch=0.02, cast=False)
        # interior tile wall
        out.append(_quad((L, TH), trans(s * (TX - 0.01), TH / 2, 0) @ rot_y(-90 * s), _tile_wall_img(),
                         'cw_tilewall'))
        for i, (z, w) in enumerate(((-9.5, 0.6), (-3.0, 0.3), (2.5, 0.7), (8.0, 0.35))):
            out.append(_quad((w, TH * 1.2), trans(s * (TX - 0.05), TH / 2, z) @ rot_y(-90 * s) @ rot_z(-20),
                             _streak_img(), 'shstreak', blend='add', unlit=True, alpha=0.1))
    k.cbox((TX * 2 + 2.4, TOP - TH, L), (0, TH + (TOP - TH) / 2, 0), ROOF, ch=0.15)
    k.cbox((TX * 2, 0.1, L), (0, TH - 0.04, 0), (40, 46, 70), ch=0.01, cast=False)          # ceiling face
    # wet floor + conveyor rail
    out.append({'kind': 'box', 'size': (TX * 2, 0.06, L), 'color': (96, 104, 124), 'bevel': False,
                'm': trans(0, 0.02, 0), 'tex': {'top': _floor_img()}, 'tex_key': 'cw_floor', 'cast': False})
    for x in (-2.3, -1.2):
        k.cbox((0.18, 0.3, L + 6), (x, 0.15, 0), STEEL, ch=0.04, cast=False)
    for z in np.arange(TZ0 + 2, TZ1, 3.0):
        k.cbox((1.0, 0.08, 0.5), (1.6, 0.07, z), STEEL_DD, ch=0.02, cast=False)                # drain grates


def _station(k, out, z, i):
    """steel gantry (inverted U) carrying the brushes at station z."""
    for s in (-1, 1):
        k.cbox((0.5, TH - 0.4, 0.5), (s * (TX - 0.45), (TH - 0.4) / 2, z), STEEL_D, ch=0.06)
        k.cbox((0.8, 0.3, 0.8), (s * (TX - 0.45), 0.15, z), STEEL_DD, ch=0.05)
        k.cbox((0.7, 0.9, 0.7), (s * (TX - 0.45), TH - 1.5, z), (220, 60, 60) if i % 2 else (255, 170, 40),
               ch=0.08)                                                   # motor housings
    k.cbox((TX * 2 - 0.4, 0.45, 0.5), (0, TH - 0.55, z), STEEL_D, ch=0.06)


def _foam_arch(k, out):
    z = FOAM_Z
    for s in (-1, 1):
        k.strut((s * (TX - 0.6), 0.0, z), (s * (TX - 0.6), 7.0, z), 0.14, (255, 120, 200), n=6)
    k.strut((-(TX - 0.6), 7.0, z), (TX - 0.6, 7.0, z), 0.14, (255, 120, 200), n=6)
    for i in range(9):
        x = -4.0 + i
        k.frus(6, 0.1, 0.18, 0.35, (x, 6.75, z), STEEL, cast=False)
    for s in (-1, 1):
        for j in range(5):
            k.frus(6, 0.1, 0.18, 0.35, (s * (TX - 0.85), 1.4 + j * 1.2, z), STEEL, rot=(0, 0, s * 90), cast=False)


def _dryer(k, out):
    z = DRY_Z
    for s in (-1, 1):
        k.cbox((1.1, 5.2, 1.4), (s * (TX - 0.7), 2.6, z), (240, 180, 40), ch=0.15)
        k.frus(10, 0.5, 0.35, 0.9, (s * (TX - 1.4), 3.8, z), STEEL_DD, rot=(0, 0, s * 90))
    k.cbox((TX * 2 - 1.2, 1.0, 1.4), (0, TH - 1.4, z), (240, 180, 40), ch=0.15)
    for x in (-2.5, 0.0, 2.5):
        k.frus(10, 0.45, 0.3, 0.8, (x, TH - 2.2, z), STEEL_DD)


INT_LIGHTS = [(-11.0, PINK), (-8.5, CYAN), (-4.5, YNEON), (-1.5, PINK), (2.0, CYAN), (6.0, LIME), (11.0, PINK)]


def _interior_lights(k, out):
    for z, col in INT_LIGHTS:
        k.cbox((TX * 2 - 1.6, 0.18, 0.35), (0, TH - 0.15, z), col, emit=1.0, unlit=True, cast=False)
        out.append(_quad((TX * 2, 9.0), trans(0, 0.06, z) @ rot_x(-90), _radial_img(('cwp', col), col, 1.3),
                         ('shrad', ('cwp', col)), blend='add', unlit=True, alpha=0.2, decal=True))
        for s in (-1, 1):
            out.append(_quad((7.0, TH), trans(s * (TX - 0.08), TH / 2, z) @ rot_y(-90 * s),
                             _radial_img(('cwp', col), col, 1.3), ('shrad', ('cwp', col)), blend='add', unlit=True,
                             alpha=0.22, decal=True))


def _pylon(k, out):
    x, z = -12.5, -21.0
    k.cbox((0.8, 9.0, 0.8), (x, 4.5, z), STEEL_D, ch=0.08)
    k.cbox((4.4, 8.2, 1.0), (x, 12.2, z), NAVY, ch=0.15)
    out.append(_quad((4.0, 8.0), trans(x, 12.2, z - 0.52) @ rot_y(180), _pylon_img(), 'cw_pylon', unlit=True,
                     emit=0.9))
    out.append(_quad((4.0, 8.0), trans(x, 12.2, z + 0.52), _pylon_img(), 'cw_pylon', unlit=True, emit=0.9))
    out.append(sprite((x, 12.2, z - 1.0), 10.0, CYAN, 0.22))
    # pay kiosk at the entry lane
    k.cbox((1.4, 3.6, 1.4), (6.6, 1.8, -19.0), (220, 220, 228), ch=0.15)
    k.cbox((1.0, 0.8, 0.1), (6.0, 2.9, -19.0), (40, 200, 160), emit=0.8, rot=(90, 0, 0), cast=False)
    k.cbox((1.7, 0.3, 1.7), (6.6, 3.75, -19.0), TEAL, ch=0.08)


def _wash_static():
    if 'wash' in _C:
        return _C['wash']
    chunks = []

    def kit(name, fn, *a):
        k = Kit('cw_' + name)
        out = []
        fn(k, out, *a)
        chunks.append(_chunk(k.build() + out))

    kit('ground', _ground)
    kit('shell', _shell)
    kit('front', _facade, TZ0, -1, True)
    kit('back', _facade, TZ1, 1, False)
    kit('lights', _interior_lights)
    for i, z in enumerate(STATIONS):
        kit('st%d' % i, _station, z, i)
    kit('foam', _foam_arch)
    kit('dryer', _dryer)
    kit('pylon', _pylon)
    for i, (x, z) in enumerate(LAMPS):
        kit('lamp%d' % i, _lamp, x, z)
    _C['wash'] = chunks
    return chunks


def police_k(t):
    pl = PC.police_lights(t)
    return pl['red'], pl['blue']


def _police_items(t, k):
    if k <= 0:
        return []
    r, b = police_k(t)
    out = []
    for i, s in enumerate(CRUISERS):
        x, _y, z = s['pos']
        lv, col = (r, PC.COP_R) if i % 2 == 0 else (b, PC.COP_B)
        if lv < 0.3:
            lv, col = ((b, PC.COP_B) if i % 2 == 0 else (r, PC.COP_R))
        out.append(_quad((15.0, 15.0), trans(x, 0.05, z) @ rot_x(-90), _radial_img(('cwpol', col), col, 1.4),
                         ('shrad', ('cwpol', col)), blend='add', unlit=True, alpha=0.32 * lv * k, decal=True))
    # washes on the exit facade
    for s, (lv, col) in ((-1, (r, PC.COP_R)), (1, (b, PC.COP_B))):
        out.append(_quad((12.0, 12.0), trans(s * 4.0, 6.0, TZ1 + 1.45), _radial_img(('cwpol', col), col, 1.4),
                         ('shrad', ('cwpol', col)), blend='add', unlit=True, alpha=0.3 * lv * k, decal=True))
    return out


def wash_items(t=0.0, cam=None, police=0.0):
    out = _gather(_wash_static(), cam)
    # neon chase + flicker on the sign glow, bubbles drifting at the entrance
    fl = 0.8 + 0.2 * math.sin(t * 23.0) * (1 if (t * 1.3) % 1 < 0.08 else 0)
    out.append(sprite((0, FH + 0.4, TZ0 - 1.3), 6.5, PINK, 0.3 * fl))
    for i in range(10):
        r = rng(9200, i)
        u = (t * 0.25 + r.uniform(0, 1)) % 1.0
        p = (r.uniform(-4.5, 4.5) + 0.4 * math.sin(t * 1.7 + i), 1.0 + u * 8.0, TZ0 + r.uniform(-1.0, 3.0))
        out.append(sprite(p, 0.45 + 0.3 * r.random(), (200, 240, 255), 0.5 * (1 - u)))
    for i in range(6):            # drips falling from the gantries
        r = rng(9210, i)
        u = (t * 1.1 + r.uniform(0, 1)) % 1.0
        z = STATIONS[i % 3] + r.uniform(-0.3, 0.3)
        out.append(sprite((r.uniform(-4, 4), TH - 0.8 - u * (TH - 1), z), 0.22, (190, 230, 255), 0.7))
    out += _police_items(t, cl(police))
    return out


def wash_look(mode='night', t=0.0, face='front', police=1.0, center=None, radius=24):
    ldir = (-0.35, -1.0, -0.7) if face == 'front' else (0.35, -1.0, 0.7)
    look = {'sky': {'top': (8, 10, 34), 'horizon': (44, 42, 100), 'bottom': (30, 30, 60), 'stars': 0.6,
                    'twinkle_t': t},
            'light': {'dir': ldir, 'ambient': 0.64, 'key': 0.5, 'color': (255, 222, 180),
                      'ambient_color': (176, 186, 246)},
            'shadows': {'strength': 0.36, 'radius': radius, 'soft': 1.3,
                        'center': tuple(center) if center is not None else CAR_STOP},
            'fog': {'color': (44, 42, 100), 'start': 45, 'end': 150, 'max': 0.35},
            'post': {'bloom': 0.26, 'vignette': 0.3, 'grade': (240, 240, 255), 'saturation': 1.18}}
    if mode == 'tunnel':
        ph = 0.5 + 0.5 * math.sin(t * 2.4)
        look['light'].update({'ambient': 0.66, 'key': 0.46, 'color': mix((255, 200, 240), (200, 240, 255), ph),
                              'ambient_color': mix((200, 160, 240), (150, 210, 255), ph)})
        look['shadows'].update({'strength': 0.3, 'radius': 16,
                                'center': tuple(center) if center is not None else CAR_INSIDE})
        look['post'] = {'bloom': 0.3, 'vignette': 0.3, 'grade': (246, 240, 255), 'saturation': 1.2}
        look.pop('fog')
    elif mode == 'police':
        r, b = police_k(t)
        k = cl(police)
        amb = mix((176, 186, 246), (255, 110, 130), 0.55 * r * k)
        amb = mix(amb, (110, 140, 255), 0.55 * b * k)
        key = mix((255, 222, 180), (255, 120, 130), 0.5 * r * k)
        key = mix(key, (130, 160, 255), 0.5 * b * k)
        look['light'].update({'ambient': 0.64, 'key': 0.52, 'color': key, 'ambient_color': amb})
        look['post'].update({'bloom': 0.32, 'saturation': 1.2})
    return look


def car_at(s):
    """car origin + yaw along the drive: s 0 enter .. 0.45 inside .. 0.8 exit .. 1 stop (piecewise linear in z)."""
    s = cl(float(s))
    keys = ((0.0, CAR_ENTER[2] - 8.0), (0.45, CAR_INSIDE[2]), (0.8, CAR_EXIT[2]), (1.0, CAR_STOP[2]))
    for (s0, z0), (s1, z1) in zip(keys[:-1], keys[1:]):
        if s <= s1:
            u = (s - s0) / (s1 - s0)
            return (0.0, 0.0, z0 + (z1 - z0) * u), 0.0
    return CAR_STOP, 0.0


# ================================================================ CRUISER BACKSEAT (origin BS)
BS = (600.0, 0.0, 0.0)
BX = 3.4                 # interior half width
BROOF = 6.0
BSEAT_Y = 1.75
B_MILO = (-1.2, 0.0, -0.2)   # local seat point (passenger-side rear; faces +Z)
CAGE_Z = 2.0


def _bs(p):
    return (BS[0] + p[0], BS[1] + p[1], BS[2] + p[2])


VINYL = (34, 36, 44)
VINYL_L = (56, 60, 74)
TRIM = (70, 74, 88)
LINER = (120, 122, 134)


def _backseat_static():
    if 'back' in _C:
        return _C['back']
    k = Kit('cw_backseat')
    out = []
    M = trans(*BS)
    k.cbox((BX * 2 + 0.6, 0.3, 14.0), (0, -0.15, 1.5), (40, 42, 50), ch=0.05, M=M, cast=False)          # floor
    k.cbox((BX * 2 + 0.6, 0.3, 14.0), (0, BROOF + 0.15, 1.5), LINER, ch=0.05, M=M, cast=False)           # roof
    k.cbox((1.2, 0.08, 0.6), (0, BROOF - 0.02, 0.4), (255, 240, 200), emit=0.6, M=M, cast=False)          # dome
    # rear bench (hard moulded plastic) + back rest
    k.cbox((BX * 2, BSEAT_Y - 0.25, 2.0), (0, (BSEAT_Y - 0.25) / 2, -0.4), VINYL, ch=0.12, M=M)
    k.cbox((BX * 2 - 0.2, 0.3, 1.9), (0, BSEAT_Y - 0.12, -0.35), VINYL_L, ch=0.1, M=M)
    k.cbox((BX * 2 - 0.2, 3.0, 0.5), (0, BSEAT_Y + 1.4, -1.55), VINYL_L, rot=(0, -10, 0), ch=0.15, M=M)
    k.cbox((BX * 2, 1.4, 1.6), (0, BSEAT_Y + 3.3, -2.4), VINYL, ch=0.15, M=M)                            # parcel shelf
    # rear window (night outside) + side doors / windows
    k.cbox((BX * 2, 1.9, 0.1), (0, BROOF - 1.1, -3.1), (24, 34, 70), rot=(0, 35, 0), M=M, cast=False)
    for s in (-1, 1):
        x = s * (BX + 0.15)
        k.cbox((0.3, 3.0, 9.0), (x, 1.5, 1.0), VINYL, ch=0.1, M=M)                    # door panel
        k.cbox((0.5, 0.35, 9.0), (x - s * 0.1, 3.05, 1.0), TRIM, ch=0.08, M=M)         # sill
        k.cbox((0.3, 0.5, 9.0), (x, BROOF - 0.25, 1.0), VINYL, ch=0.08, M=M)          # roof rail
        for z in (-2.8, 1.2, 5.5):
            k.cbox((0.35, BROOF - 3.0, 0.45), (x, 3.0 + (BROOF - 3.0) / 2, z), VINYL, ch=0.08, M=M)  # pillars
        k.cbox((0.2, 0.5, 1.0), (x - s * 0.2, 2.4, 0.6), STEEL_D, ch=0.05, M=M)         # (no) handle plate
        k.cbox((0.05, BROOF - 3.5, 3.8), (s * (BX + 0.3), 3.25 + (BROOF - 3.5) / 2, -0.8), (40, 60, 110), M=M,
               alpha=0.25, cast=False)
    # cage partition: frame, vertical bars below, plexi + mesh above
    cz = CAGE_Z
    k.cbox((BX * 2, 0.2, 0.2), (0, BROOF - 0.3, cz), STEEL_D, ch=0.04, M=M)
    k.cbox((BX * 2, 0.2, 0.2), (0, 3.1, cz), STEEL_D, ch=0.04, M=M)
    k.cbox((BX * 2, 0.2, 0.2), (0, 0.6, cz), STEEL_D, ch=0.04, M=M)
    for x in np.arange(-BX + 0.2, BX, 0.45):
        k.cbox((0.07, 2.5, 0.07), (x, 1.85, cz), STEEL, ch=0.02, M=M)
    for x in np.arange(-BX + 0.3, BX, 0.32):
        k.cbox((0.04, BROOF - 3.4, 0.04), (x, 3.1 + (BROOF - 3.4) / 2, cz + 0.05), STEEL_D, ch=0.01, M=M, cast=False)
    for y in np.arange(3.4, BROOF - 0.3, 0.32):
        k.cbox((BX * 2, 0.04, 0.04), (0, y, cz + 0.05), STEEL_D, ch=0.01, M=M, cast=False)
    k.cbox((BX * 2 - 0.3, BROOF - 3.5, 0.06), (0, 3.15 + (BROOF - 3.5) / 2, cz - 0.08), (150, 190, 220), M=M,
           alpha=0.12, cast=False)
    # front seats + headrests beyond the cage, dash + laptop glow + radio
    for s in (-1, 1):
        k.cbox((2.6, 3.2, 0.7), (s * 1.6, 3.0, cz + 1.2), VINYL, ch=0.2, M=M)
        k.cbox((1.4, 0.9, 0.6), (s * 1.6, 5.0, cz + 1.25), VINYL_L, ch=0.15, M=M)
    k.cbox((BX * 2, 1.4, 1.6), (0, 3.0, cz + 5.0), (30, 32, 40), ch=0.2, M=M)
    k.cbox((1.6, 1.1, 0.1), (0.8, 4.4, cz + 3.4), (60, 220, 180), emit=1.0, unlit=True, rot=(0, -15, 0), M=M,
           cast=False)
    k.cbox((1.0, 0.25, 0.2), (-1.2, 3.8, cz + 4.2), (255, 80, 60), emit=1.0, unlit=True, M=M, cast=False)
    k.cbox((BX * 2, 2.4, 0.1), (0, 5.0, cz + 5.8), (24, 34, 70), rot=(0, -30, 0), M=M, cast=False)  # windshield
    out.append(sprite(_bs((0.8, 4.4, cz + 3.3)), 3.2, (80, 255, 200), 0.45))
    out.append(sprite(_bs((-1.2, 3.8, cz + 4.1)), 1.4, (255, 90, 60), 0.5))
    out.append(sprite(_bs((0, BROOF - 0.15, 0.4)), 2.0, (255, 240, 200), 0.35))
    items = k.build() + out
    _C['back'] = items
    return items


def backseat_items(t=0.0, cam=None, speed=1.0, police=1.0):
    out = list(_backseat_static())
    v = 9.0 * speed
    L = 24.0
    for s in (-1, 1):                         # night city scrolling past both side windows + the rear window
        x = BS[0] + s * (BX + 7.0)
        off = (t * v) % L
        for j in (-1, 0, 1):
            zc = 1.0 - off + j * L
            out.append(_quad((L, 9.0), trans(x, 3.8, zc) @ rot_y(-90 * s), _city_strip_img(), 'cw_city',
                             unlit=True, emit=0.9))
        for j in range(3):                    # street lights sweeping past
            zz = ((j * 8.0 - t * v * 1.6) % 24.0) - 12.0
            out.append(sprite((BS[0] + s * (BX + 3.0), 6.2, zz), 2.6, SODIUM, 0.75))
    out.append(_quad((20.0, 8.0), trans(BS[0], 4.0, -9.0), _city_strip_img(), 'cw_city', unlit=True, emit=0.7))
    r, b = police_k(t)
    k = cl(police)
    out.append(sprite(_bs((-1.5, BROOF + 0.4, 1.0)), 4.0, PC.COP_R, 0.25 * r * k))
    out.append(sprite(_bs((1.5, BROOF + 0.4, 1.0)), 4.0, PC.COP_B, 0.25 * b * k))
    return out


def backseat_look(t=0.0, police=1.0):
    sweep = max(0.0, math.sin(t * 2 * math.pi / 1.4)) ** 6           # passing street light
    r, b = police_k(t)
    k = cl(police) * 0.25
    amb = mix((150, 170, 230), (255, 120, 140), r * k)
    amb = mix(amb, (120, 140, 255), b * k)
    return {'sky': (10, 12, 30),
            'light': {'dir': (0.55, -0.8, -0.45), 'ambient': 0.58 + 0.06 * sweep, 'key': 0.46 + 0.2 * sweep,
                      'color': mix((190, 230, 255), SODIUM, sweep), 'ambient_color': amb},
            'shadows': {'strength': 0.3, 'radius': 8, 'soft': 1.4, 'center': _bs(B_MILO)},
            'post': {'bloom': 0.22, 'vignette': 0.42, 'grade': (236, 240, 255), 'saturation': 1.12}}


# ================================================================ JAIL CELL (origin JC)
JC = (1200.0, 0.0, 0.0)
CX0, CX1, CZ0, BARS_Z, CCEIL = -5.0, 5.0, -6.0, 3.0, 9.5
COR_Z = 11.0
DOOR_X0, DOOR_X1, DOOR_H = 0.2, 3.4, 7.6
BUNK = (-2.2, 1.9, -5.0)      # local: x centre, top y, z centre
TOILET = (3.7, 0.0, -4.8)


def _jc(p):
    return (JC[0] + p[0], JC[1] + p[1], JC[2] + p[2])


def _cell_static():
    if 'cell' in _C:
        return _C['cell']
    k = Kit('cw_cell')
    out = []
    M = trans(*JC)
    W = CX1 - CX0
    D = COR_Z - CZ0
    zc = (CZ0 + COR_Z) / 2
    k.cbox((W + 10, 0.3, D), (0, -0.15, zc), (126, 128, 130), ch=0.02, M=M, cast=False)
    k.cbox((W + 10, 0.3, D), (0, CCEIL + 0.15, zc), (100, 102, 106), ch=0.02, M=M, cast=False)
    walls = [((W, CCEIL), trans(0, CCEIL / 2, CZ0), 'back'),
             ((BARS_Z - CZ0, CCEIL), trans(CX0, CCEIL / 2, (CZ0 + BARS_Z) / 2) @ rot_y(90), 'left'),
             ((BARS_Z - CZ0, CCEIL), trans(CX1, CCEIL / 2, (CZ0 + BARS_Z) / 2) @ rot_y(-90), 'right'),
             ((W + 10, CCEIL), trans(0, CCEIL / 2, COR_Z) @ rot_y(180), 'cor')]
    for sz, Mw, key in walls:
        k.quad(sz, M @ Mw @ trans(0, 0, 0.01), _cell_wall_img(sz[0], sz[1], key), ('shconc', ('cw_' + key)))
        k.add(SL.cbox_geo(sz[0], CCEIL, 0.4), M @ Mw @ trans(0, 0, -0.21), (120, 122, 124), cast=False)
        k.add(SL.cbox_geo(sz[0], 0.5, 0.12), M @ Mw @ trans(0, 0.25 - CCEIL / 2, 0.06), (96, 98, 100), cast=False)
    # side walls of the corridor (beyond the cell, both sides of the bars line)
    for s in (-1, 1):
        k.cbox((5.0, CCEIL, 0.6), (s * (CX1 + 2.5), CCEIL / 2, BARS_Z), (136, 138, 140), ch=0.05, M=M)
    # BARS: header, footer, crossbars; door opening x DOOR_X0..DOOR_X1 left open for props_hx's door
    k.cbox((W, 0.6, 0.5), (0, CCEIL - 0.3, BARS_Z), STEEL_D, ch=0.06, M=M)
    k.cbox((W, 0.25, 0.4), (0, 0.12, BARS_Z), STEEL_D, ch=0.05, M=M)
    k.cbox((W + 0.2, 0.35, 0.5), (0, DOOR_H + 0.2, BARS_Z + 0.35), STEEL_DD, ch=0.05, M=M)         # door track
    for x in np.arange(CX0 + 0.3, CX1, 0.55):
        if DOOR_X0 - 0.05 < x < DOOR_X1 + 0.05:
            continue
        k.frus(6, 0.08, 0.08, CCEIL - 0.6, (x, (CCEIL - 0.6) / 2, BARS_Z), STEEL, M=M)
    for y in (3.4, 6.9):
        for a, b in ((CX0, DOOR_X0), (DOOR_X1, CX1)):
            k.cbox((b - a, 0.16, 0.32), ((a + b) / 2, y, BARS_Z), STEEL_D, ch=0.04, M=M)
    for x in (DOOR_X0 - 0.12, DOOR_X1 + 0.12):
        k.cbox((0.24, DOOR_H + 0.2, 0.42), (x, (DOOR_H + 0.2) / 2, BARS_Z), STEEL_D, ch=0.05, M=M)       # jambs
    k.cbox((0.35, 0.7, 0.5), (DOOR_X1 + 0.3, 3.6, BARS_Z + 0.2), STEEL_DD, ch=0.06, M=M)            # lock box
    # metal BUNK on chains (back wall) + thin grey mattress pad
    bx, by, bz = BUNK
    k.cbox((5.4, 0.22, 2.0), (bx, by - 0.11, bz), STEEL, ch=0.05, M=M)
    k.cbox((5.2, 0.16, 1.8), (bx, by + 0.06, bz), (150, 160, 150), ch=0.06, M=M)
    for s in (-1, 1):
        k.cbox((0.16, by - 0.2, 0.16), (bx + s * 2.5, (by - 0.2) / 2, bz + 0.8), STEEL_D, ch=0.03, M=M)
        k.strut((bx + s * 2.5, by, bz + 0.95), (bx + s * 2.5, by + 3.0, CZ0 + 0.1), 0.05, STEEL_DD, n=4, M=M)
    # steel TOILET + sink combo (back right corner)
    tx, _ty, tz = TOILET
    k.cbox((1.8, 3.6, 1.0), (tx, 1.8, CZ0 + 0.5), STEEL, ch=0.12, M=M)
    k.frus(10, 0.7, 0.85, 1.4, (tx, 0.7, tz + 0.4), STEEL, sq=1.25, M=M)
    k.frus(10, 0.82, 0.82, 0.12, (tx, 1.45, tz + 0.4), STEEL_D, sq=1.25, M=M)
    k.frus(10, 0.55, 0.55, 0.05, (tx, 1.48, tz + 0.4), (90, 140, 170), sq=1.2, M=M, cast=False)
    k.frus(8, 0.42, 0.3, 0.25, (tx, 3.7, CZ0 + 0.75), STEEL_D, M=M)
    # high barred window (night) + tally marks
    wx, wy = 1.2, 7.4
    k.cbox((2.2, 1.2, 0.1), (wx, wy, CZ0 + 0.05), (40, 70, 150), emit=0.5, M=M, cast=False)
    for i in range(5):
        k.cbox((0.08, 1.2, 0.12), (wx - 0.8 + i * 0.4, wy, CZ0 + 0.12), STEEL_DD, M=M)
    out.append(_quad((2.2, 1.45), M @ trans(-0.8, 5.1, CZ0 + 0.03), _tally_img(), 'cw_tally'))
    out.append(_quad((1.3, 0.55), M @ trans(CX1 + 2.5, 8.2, BARS_Z + 0.31),
                     text_img('cw_c8', 320, 136, 'C-8', (240, 200, 40), INK, size=96, radius=10),
                     ('txt', 'cw_c8')))
    # HARSH OVERHEAD LIGHT: caged box fixture + cone + pool
    lx, ly, lz = 0.0, CCEIL - 0.3, -1.6
    k.cbox((2.2, 0.35, 1.0), (lx, ly, lz), STEEL_DD, ch=0.05, M=M)
    k.cbox((1.9, 0.1, 0.8), (lx, ly - 0.2, lz), (235, 255, 240), emit=1.0, unlit=True, M=M, cast=False)
    for i in range(5):
        k.cbox((0.05, 0.4, 1.0), (lx - 0.9 + i * 0.45, ly - 0.4, lz), STEEL_DD, M=M, cast=False)
    items = k.build() + out
    items.append(sprite(_jc((lx, ly - 0.4, lz)), 4.0, (220, 255, 230), 0.6))
    items.append({'kind': 'cone', 'radius': 4.6, 'height': ly - 0.5, 'segments': 16, 'color': (210, 255, 230),
                  'pos': _jc((lx, (ly - 0.5) / 2, lz)), 'alpha': 0.04, 'blend': 'add', 'unlit': True, 'cast': False})
    items.append(_quad((11.0, 11.0), trans(*_jc((lx, 0.03, lz))) @ rot_x(-90), _radial_img('cwcell', (220, 255, 230),
                       1.4), ('shrad', 'cwcell'), blend='add', unlit=True, alpha=0.28, decal=True))
    # corridor lights (dim, warm) outside the bars
    for x in (-6.0, 6.0):
        k2 = (x, CCEIL - 0.2, 7.0)
        items.append(sprite(_jc(k2), 3.0, (255, 220, 170), 0.4))
    _C['cell'] = items
    return items


def cell_items(t=0.0, cam=None, door=True):
    out = list(_cell_static())
    fl = 1.0 if (t * 0.7) % 1.0 > 0.04 else 0.55          # the light buzzes / flickers once in a while
    out.append(sprite(_jc((0.0, CCEIL - 0.7, -1.6)), 1.6, (255, 255, 255), 0.5 * fl))
    return out


def cell_look(face='front'):
    ldir = (0.15, -1.0, -0.38) if face == 'front' else (-0.15, -1.0, 0.38)
    return {'sky': (12, 14, 18),
            'light': {'dir': ldir, 'ambient': 0.58, 'key': 0.56, 'color': (236, 255, 240),
                      'ambient_color': (190, 200, 206)},
            'shadows': {'strength': 0.45, 'radius': 12, 'soft': 1.0, 'center': _jc((0.0, 0.0, -1.5))},
            'post': {'bloom': 0.16, 'vignette': 0.45, 'grade': (240, 250, 244), 'saturation': 1.08}}


# ================================================================ landmarks
_bx, _by, _bz = BUNK
_hw = (CX0, CX1)
_dc = ((DOOR_X0 + DOOR_X1) / 2, 0.0, BARS_Z + 0.3)
WASH = {
    'car_enter': CAR_ENTER, 'car_inside': CAR_INSIDE, 'car_exit': CAR_EXIT, 'car_stop': CAR_STOP, 'car_yaw': 0.0,
    'driver_offset': (0.9, 1.6, 0.4),          # local seat point (x = driver side +X, seat_y 1.6) in a car at yaw 0
    'tunnel': {'x': (-TX, TX), 'z': (TZ0, TZ1), 'height': TH},
    'entrance': (0.0, 0.0, TZ0), 'exit': (0.0, 0.0, TZ1),
    'brush_slots': [
        {'name': 'side_l_a', 'pos': (3.4, 3.5, STATIONS[0]), 'axis': 'y', 'radius': 1.3, 'length': 6.4},
        {'name': 'side_r_a', 'pos': (-3.4, 3.5, STATIONS[0]), 'axis': 'y', 'radius': 1.3, 'length': 6.4},
        {'name': 'top_b', 'pos': (0.0, 5.9, STATIONS[1]), 'axis': 'x', 'radius': 1.2, 'length': 8.6},
        {'name': 'side_l_c', 'pos': (3.4, 3.5, STATIONS[2]), 'axis': 'y', 'radius': 1.3, 'length': 6.4},
        {'name': 'side_r_c', 'pos': (-3.4, 3.5, STATIONS[2]), 'axis': 'y', 'radius': 1.3, 'length': 6.4},
    ],
    'foam_arch': (0.0, 0.0, FOAM_Z), 'dryer': (0.0, 0.0, DRY_Z),
    'cruiser_slots': CRUISERS,
    'dive_spot': (3.4, 0.0, CAR_STOP[2] + 0.6),        # driver door (+X side) of the stopped car
    'tased_spot': (6.0, 0.0, CAR_STOP[2] + 1.2),       # body CENTRE, lying along X (head toward +X)
    'tased_head': (8.4, 0.75, CAR_STOP[2] + 1.2),
    'hp_bar_spot': (6.6, 3.6, CAR_STOP[2] + 1.2),
    'lamps': [(x, 12.0, z) for x, z in LAMPS],
    'pylon': (-12.5, 12.2, -21.0),
    # cruiser backseat
    'backseat_seat': _bs(B_MILO), 'backseat_yaw': 0.0, 'backseat_seat_y': BSEAT_Y,
    'backseat_head': _bs((B_MILO[0], 4.12, B_MILO[2] - 0.11)), 'cage_z': BS[2] + CAGE_Z,
    # jail cell
    'cell_door': {'closed_center': _jc(_dc), 'open_center': _jc((_dc[0] - (DOOR_X1 - DOOR_X0), 0.0, _dc[2])),
                  'size': (DOOR_X1 - DOOR_X0, DOOR_H), 'slide': (1.0, 0.0, 0.0), 'bars_z': JC[2] + BARS_Z},
    'cell_face_spot': _jc((_dc[0], 0.0, BARS_Z - 1.0)), 'cell_face_yaw': 0.0,
    'cell_face_head': _jc((_dc[0], 4.72, BARS_Z - 1.0)),
    'bunk': _jc((_bx, 0.0, _bz + 0.15)), 'bunk_yaw': 0.0, 'bunk_seat_y': _by + 0.12,
    'bunk_head': _jc((_bx, _by + 0.12 + 2.37, _bz + 0.15 - 0.11)),
    'toilet': _jc(TOILET), 'cell_light': _jc((0.0, CCEIL - 0.5, -1.6)),
    'origins': {'wash': (0.0, 0.0, 0.0), 'backseat': BS, 'cell': JC},
}


def face_cam(head, yaw=0.0, dist=5.0, fov=34, up=0.3, lift=-0.2):
    a = math.radians(yaw)
    p = np.asarray(head, float)
    pos = p + np.array([math.sin(a) * dist, up, math.cos(a) * dist])
    return _cam(pos, p + np.array([0.0, lift, 0.0]), fov)


def driver_cam(head, side=1, dist=4.2, fov=36):
    """through the open driver-side window (side +1 = +X), slightly in front of the head."""
    p = np.asarray(head, float)
    return _cam(p + np.array([side * dist * 0.75, 0.35, dist * 0.7]), p + np.array([0.0, -0.3, 0.0]), fov)


_dh = np.array(CAR_STOP) + np.array([0.9, 1.6 + 2.37, 0.4 - 0.11])
_dhx = np.array(CAR_EXIT) + np.array([0.9, 1.6 + 2.37, 0.4 - 0.11])
_ts = WASH['tased_spot']
CAMS = {
    'wash_entrance': _cam((9.5, 3.2, -36.0), (0.5, 6.4, -15.0), 52),
    'tunnel_inside': _cam((1.5, 3.9, 8.5), (-0.3, 3.5, -3.0), 58),
    'exit_sparkle': _cam((5.8, 4.4, 29.0), (0.6, 3.4, 17.6), 44),
    'driver_close': driver_cam(_dh),
    'pullback_wide': _cam((0.0, 85.0, 62.0), (0.0, 0.0, 34.0), 48),
    'dive_ground': _cam((_ts[0] + 1.3, 1.9, _ts[2] - 9.6), (_ts[0] + 0.7, 0.3, _ts[2]), 62),
    'backseat': face_cam(WASH['backseat_head'], yaw=48, dist=3.3, fov=48, up=0.4, lift=-0.5),
    'backseat_cage': _cam(_bs((0.15, 4.9, 3.7)), _bs((-1.1, 3.7, -0.4)), 48),
    'cell_door': face_cam(WASH['cell_face_head'], yaw=10, dist=5.6, fov=34, up=0.0, lift=-0.4),
    'cell_wide': _cam(_jc((-0.6, 6.4, 10.2)), _jc((-0.4, 3.0, -3.0)), 50),
    'bunk_tight': face_cam(WASH['bunk_head'], yaw=-12, dist=4.6, fov=34, up=0.2, lift=-0.6),
}
WASH['driver_head_stop'] = tuple(float(v) for v in _dh)
WASH['driver_head_exit'] = tuple(float(v) for v in _dhx)


if __name__ == '__main__':
    import time
    for name, fn in (('wash', wash_items), ('back', backseat_items), ('cell', cell_items)):
        t0 = time.time()
        a = fn(0.5)
        print(name, len(a), f'{time.time() - t0:.2f}s')
