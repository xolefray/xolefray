"""set_mafia.py - TWITCH film S05-S08: the mafia WAREHOUSE + three flash-cut mini sets (sea, mayor's office,
flagpole).  Low-poly, flat-shaded faceted geometry merged per colour (set_court.Kit), saturated toy palette.

CONTRACT
    warehouse_items(t=0.0, doors=None, map_k=0.0, motes=True) -> [items]  (~170 items)
            doors = t_kick (s) of the door explosion (None = closed), map_k 0..1 = red map regions lit one by one.
    doors_items(t, t_kick=None) -> [items]   the double doors alone (already inside warehouse_items).
            Before t_kick: closed (thin daylight cracks).  After: both slabs blast INWARD (-Z) off their hinges,
            tumble and land flat (settled ~0.8 s), planks + hinge plates + 40 splinters (some fly at the lens),
            dust, white flash, daylight doorway + floor shaft + god-ray.
    doors_k(t, t_kick) -> 0..1 explosion progress (0 before the kick, 1 at +0.7 s; drive shake / look daylight).
    map_items(k) -> [items]     the wall map alone.  Stages MAP_ORDER = NY, PA, OH, TORONTO: stage i starts at
            k = MAP_STEPS[i] (0.02, 0.26, 0.50, 0.74) and pops red over 0.1 of k (all lit + settled at k >= 0.84).
            map_k_at(t, t0, dur) -> k helper (linear over dur seconds starting t0).
    warehouse_look(center=None, radius=18, daylight=0.0, face='head') -> look.  face='doors' turns the key so
            people facing the doors (biker entering, goons from behind) are lit; daylight=doors_k for after the kick.
    sea_items(t), sea_look()  | mayor_items(t), mayor_look() (alias mayor_office_items) | flagpole_items(t),
            flagpole_look().
    ecu_cam(point, dist=2.2, fov=30, toward=(0,0,1), up=0.0) -> cam looking at point from point+toward*dist.
LANDMARKS  WAREHOUSE / SEA / MAYOR / FLAG dicts; CAMS (all names listed at the end of the file).
LAYOUT (warehouse, origin, Y up, floor y 0, avatar 5.3)
    Room x -12.5..12.5, z -16 (MAP wall, behind Milo) .. 21 (DOORS wall), ceiling 14.
    Head chair: Milo sits at WAREHOUSE['head_seat'] (0,0,-11.2) yaw 0 (faces +Z, down the table toward the doors),
        toon.sit(pose, seat_y=WAREHOUSE['seat_y'] 1.75); his head centre ~ WAREHOUSE['milo_head'] (0, 4.07, -11.2).
    Long table x -1.9..1.9, z -9.6..9.6, top y 2.55.  Side seats: WAREHOUSE['side_seats'] = 20 (pos, yaw):
        index 0..9 = LEFT (x -2.75, yaw 90), 10..19 = RIGHT (x +2.75, yaw -90), z -8.0 .. 8.0 (head -> foot).
        'lean_seat' = side seat 10 (right, next to Milo) = the mobster that leans in.
    Green lamp over the head: 'lamp' (0, 7.0, -10.6) (shade bottom).  Wall MAP centre 'map' (0, 8.6, -15.6).
    DOORS centre 'doors' (0, 0, 21) opening x -3.2..3.2, y 0..7.8; 'outside' daylight behind.
    40 standing goons 'goons' = (pos, yaw) facing the head seat: rows x +-6.3 / +-8.3, z -6.5 .. 12.5.
    Biker: 'biker_entry' path door -> foot of table -> right aisle (x 4.5) -> 'biker_final' (2.9,0,-11.4).
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m
import set_launch as SL
import set_court as SC
import set_arctic as AR
import set_sky as SK

Kit, text_img, rng, mix, sh, cl, ss, pop, tex, c4, font = (SC.Kit, SC.text_img, SC.rng, SC.mix, SC.sh, SC.cl,
                                                           SC.ss, SC.pop, SC.tex, SC.c4, SC.font)
cbox_geo, frus_geo, rock_geo, sprite, _mi = SL.cbox_geo, SL.frus_geo, SL.rock_geo, SL.sprite, SL._mi
I4 = np.eye(4)

# ================================================================ palette
BRICK = (150, 70, 50)
BRICK_D = (118, 52, 40)
MORTAR = (92, 66, 56)
FLOOR = (120, 84, 58)
FLOOR_D = (92, 62, 44)
STEEL = (70, 78, 92)
STEEL_D = (46, 50, 62)
WOOD = (170, 96, 48)
WOOD_L = (206, 132, 70)
WOOD_D = (112, 60, 32)
WOOD_DD = (78, 40, 24)
CRATE = (204, 150, 82)
CRATE_D = (160, 108, 56)
LEATHER = (156, 28, 36)
LEATHER_D = (108, 18, 26)
GREEN_SHADE = (30, 156, 86)
GREEN_D = (18, 104, 58)
BULB = (255, 236, 170)
WARM = (255, 196, 110)
GOLD = (246, 190, 52)
CASH = (90, 200, 96)
RED = (236, 40, 34)
PAPER = (240, 226, 186)
SEA_BLUE = (46, 118, 176)
INK = (34, 30, 40)

X0, X1, Z0, Z1, CEIL = -12.5, 12.5, -16.0, 21.0, 14.0
HEAD = (0.0, 0.0, -11.2)
SEAT_Y = 1.75
TOP = 2.55
TZ0, TZ1, TW = -9.6, 9.6, 1.9
DOOR_W, DOOR_H, DOOR_T = 3.2, 7.8, 0.32        # each leaf
LAMP = (0.0, 7.0, -10.6)
MAP_C = (0.0, 8.6, Z0 + 0.4)
MAP_W, MAP_H = 9.4, 6.3                         # land area (title strip above)

_C = {}


# ================================================================ textures
def _brick_img(w, h, key, base=BRICK, ppu=56):
    def f():
        W, H = int(w * ppu), int(h * ppu)
        sc = 1.0
        if max(W, H) > 2048:
            sc = 2048 / max(W, H)
            W, H = int(W * sc), int(H * sc)
        im = Image.new('RGBA', (W, H), c4(MORTAR))
        d = ImageDraw.Draw(im)
        r = rng(41, int(w * 10), int(h * 10))
        bw, bh, gap = 0.95 * ppu * sc, 0.36 * ppu * sc, max(2, int(0.05 * ppu * sc))
        row = 0
        y = 0.0
        while y < H:
            off = (bw / 2) if row % 2 else 0
            x = -off
            while x < W:
                k = r.uniform(0, 1)
                col = mix(base, BRICK_D, k * 0.6) if r.random() < 0.8 else mix(base, (178, 98, 66), r.uniform(0.3, 0.8))
                d.rectangle((x + gap / 2, y + gap / 2, x + bw - gap / 2, y + bh - gap / 2), fill=c4(col))
                d.line((x + gap / 2, y + bh - gap / 2, x + bw - gap / 2, y + bh - gap / 2), fill=c4(sh(col, 0.8)), width=gap)
                x += bw
            y += bh
            row += 1
        # darker grime toward the floor, lighter toward the top
        a = np.asarray(im).astype(float)
        yy = np.linspace(0, 1, H)[:, None, None]
        a[..., :3] *= (0.86 + 0.22 * (1 - yy))
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    return tex(('mbrick', key), f)


def _floor_img():
    def f():
        W, H = 1000, 1480                           # 25 x 37 units
        im = Image.new('RGBA', (W, H), c4(FLOOR))
        d = ImageDraw.Draw(im)
        r = rng(42, 1)
        pw = 40
        for i in range(W // pw):
            y = -int(r.integers(0, 300))
            while y < H:
                L = int(r.integers(160, 340))
                col = mix(FLOOR, (140, 100, 70), r.uniform(0, 1)) if r.random() < 0.7 else mix(FLOOR, FLOOR_D, 0.6)
                d.rectangle((i * pw, y, i * pw + pw - 1, y + L - 1), fill=c4(col))
                d.line((i * pw, y + L - 1, i * pw + pw, y + L - 1), fill=c4(sh(col, 0.75)), width=3)
                y += L
            d.line((i * pw, 0, i * pw, H), fill=c4(sh(FLOOR, 0.7)), width=3)
        return im
    return tex('mfloor', f)


def _radial_img(key, col, power=1.6):
    def f():
        n = 128
        y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]
        rr = np.sqrt(x * x + y * y)
        al = np.clip(1 - rr, 0, 1) ** power
        a = np.zeros((n, n, 4), np.uint8)
        a[..., 0], a[..., 1], a[..., 2] = col
        a[..., 3] = (al * 255).astype(np.uint8)
        return Image.fromarray(a, 'RGBA')
    return tex(('mrad', key), f)


def _shaft_img(col=(255, 244, 210), power=0.8):
    def f():
        W, H = 64, 256
        a = np.zeros((H, W, 4), np.uint8)
        y = np.linspace(1, 0, H)[:, None]
        x = np.abs(np.linspace(-1, 1, W))[None, :]
        al = (y ** power) * np.clip(1.1 - x ** 3, 0, 1)
        a[..., 0], a[..., 1], a[..., 2] = col
        a[..., 3] = (al * 255).astype(np.uint8)
        return Image.fromarray(a, 'RGBA')
    return tex(('mshaft', tuple(col), power), f)


def _night_window_img():
    def f():
        W, H = 256, 96
        im = Image.new('RGBA', (W, H), c4((60, 92, 150)))
        d = ImageDraw.Draw(im)
        for y in range(H):
            d.line((0, y, W, y), fill=c4(mix((40, 64, 128), (110, 140, 196), y / H)))
        for x in range(0, W, 64):
            d.rectangle((x, 0, x + 5, H), fill=c4(STEEL_D))
        d.rectangle((0, H // 2 - 3, W, H // 2 + 3), fill=c4(STEEL_D))
        d.polygon([(30, 10), (70, 10), (20, 80), (8, 80)], fill=c4((150, 176, 220, 255)))
        return im
    return tex('mnightwin', f)


def _daylight_img():
    def f():
        W, H = 256, 320
        im = Image.new('RGBA', (W, H), c4((255, 250, 232)))
        d = ImageDraw.Draw(im)
        for y in range(H):
            d.line((0, y, W, y), fill=c4(mix((236, 246, 255), (255, 244, 214), y / H)))
        return im
    return tex('mdaylight', f)


# ================================================================ small helpers
def _rot_to(a, b):
    """yaw (deg) for something at a to face b (yaw 0 faces +Z)."""
    return math.degrees(math.atan2(b[0] - a[0], b[2] - a[2]))


def _ballistic(p0, v, tau, g=26.0, rest=0.35, fric=0.55, floor=0.0, nb=3):
    """Closed-form ballistic point with damped bounces on y=floor, then slide to rest (from set_bath)."""
    p = np.array(p0, float)
    v = np.array(v, float)
    t = float(tau)
    for _ in range(nb + 1):
        a, b, c = -0.5 * g, v[1], p[1] - floor
        disc = b * b - 4 * a * c
        th = (-b - math.sqrt(max(0.0, disc))) / (2 * a) if disc >= 0 else 1e9
        if th <= 1e-4:
            th = 1e9 if v[1] > 0 else 0.0
        if t < th:
            q = p + v * t
            q[1] = p[1] + v[1] * t - 0.5 * g * t * t
            return q, False
        p = p + v * th
        p[1] = floor
        vy = -(v[1] - g * th) * rest
        v = np.array([v[0] * fric, vy, v[2] * fric])
        t -= th
        if vy < 0.8:
            break
    sp = math.hypot(v[0], v[2])
    if sp > 1e-6:
        dec = 14.0
        ts = min(t, sp / dec)
        d = sp * ts - 0.5 * dec * ts * ts
        p[0] += v[0] / sp * d
        p[2] += v[2] / sp * d
    p[1] = floor
    return p, True


def _quad(size, M, img, key, **kw):
    it = {'kind': 'quad', 'size': (float(size[0]), float(size[1])), 'img': img, 'tex_key': key,
          'm': np.asarray(M, float), 'cast': False}
    it.update(kw)
    return it


def _crate(k, pos, s=1.6, yaw=0.0, col=CRATE):
    M = trans(*pos) @ rot_y(yaw)
    k.cbox((s, s, s), (0, s / 2, 0), col, ch=0.05, M=M)
    d = sh(col, 0.72)
    for sx in (-1, 1):               # corner posts + mid band on the faces
        for sz in (-1, 1):
            k.cbox((0.16, s + 0.02, 0.16), (sx * (s / 2 - 0.06), s / 2, sz * (s / 2 - 0.06)), d, ch=0.03, M=M)
    k.cbox((s + 0.04, 0.16, s + 0.04), (0, s / 2, 0), d, ch=0.03, M=M)
    k.cbox((s + 0.04, 0.14, s + 0.04), (0, s - 0.07, 0), d, ch=0.03, M=M)
    k.cbox((0.14, s * 1.3, 0.04), (0, s / 2, s / 2 + 0.03), d, rot=(0, 0, 45), ch=0.02, M=M)


def _chair(k, pos, yaw, tall=False):
    M = trans(*pos) @ rot_y(yaw)          # local +Z = sitter facing
    if tall:     # the boss chair
        k.cbox((2.3, 0.45, 2.0), (0, SEAT_Y - 0.25, 0.1), LEATHER, ch=0.16, M=M)
        k.cbox((2.5, 4.2, 0.6), (0, SEAT_Y + 1.9, -0.95), LEATHER, ch=0.24, M=M)
        k.cbox((2.7, 0.35, 0.8), (0, SEAT_Y + 4.05, -0.95), LEATHER_D, ch=0.14, M=M)
        for s in (-1, 1):
            k.cbox((0.35, 0.3, 1.7), (s * 1.25, SEAT_Y + 0.75, 0.0), LEATHER_D, ch=0.1, M=M)
            k.strut((s * 1.25, SEAT_Y - 0.1, 0.4), (s * 1.25, SEAT_Y + 0.6, 0.4), 0.08, GOLD, n=5, M=M)
            for i in range(5):          # gold studs on the back rim
                k.frus(6, 0.07, 0.07, 0.06, (s * 1.12, SEAT_Y + 0.4 + i * 0.85, -0.63), GOLD, rot=(0, 90, 0), M=M)
        for sx in (-1, 1):
            for sz in (-1, 1):
                k.cbox((0.22, SEAT_Y - 0.45, 0.22), (sx * 0.95, (SEAT_Y - 0.45) / 2, 0.1 + sz * 0.8), WOOD_DD, ch=0.05, M=M)
        return
    k.cbox((1.35, 0.22, 1.3), (0, SEAT_Y - 0.11, 0.05), WOOD_D, ch=0.06, M=M)
    k.cbox((1.2, 0.12, 1.15), (0, SEAT_Y + 0.02, 0.05), LEATHER, ch=0.05, M=M)
    k.cbox((1.35, 2.2, 0.2), (0, SEAT_Y + 1.1, -0.62), WOOD_D, ch=0.07, M=M)
    k.cbox((1.0, 1.1, 0.08), (0, SEAT_Y + 1.25, -0.5), LEATHER, ch=0.03, M=M)
    for sx in (-1, 1):
        for sz in (-1, 1):
            k.cbox((0.16, SEAT_Y - 0.22, 0.16), (sx * 0.55, (SEAT_Y - 0.22) / 2, 0.05 + sz * 0.52), WOOD_DD, ch=0.04, M=M)


def _pendant(k, out, pos, shade=STEEL, big=False, pool=True, beam=0.07):
    x, y, z = pos
    k.strut((x, CEIL, z), (x, y + 0.6, z), 0.03, INK, n=4, cast=False)
    r = 1.15 if big else 0.75
    k.frus(10, r, 0.22, 0.8 if big else 0.6, (x, y + 0.3, z), shade, cast=False)
    k.frus(10, r * 0.98, r * 0.9, 0.08, (x, y + 0.02, z), sh(shade, 0.7), cast=False)
    k.frus(8, 0.26, 0.2, 0.36, (x, y + 0.02, z), BULB, emit=1.0, cast=False)
    out.append(sprite((x, y - 0.1, z), 2.6 if big else 1.8, (255, 220, 150), 0.65))
    if beam > 0:     # soft additive light cone down to the floor
        h = y - 0.1
        out.append({'kind': 'cone', 'radius': r * 3.0, 'height': h, 'segments': 18, 'color': (255, 214, 140),
                    'pos': (x, h / 2, z), 'alpha': beam, 'blend': 'add', 'unlit': True,
                    'cast': False})
    if pool:
        out.append(_quad((r * 9, r * 9), trans(x, 0.03, z) @ rot_x(-90), _radial_img('pool', (255, 200, 120), 1.4),
                         ('mrad', 'pool'), blend='add', unlit=True, alpha=0.45, decal=True))


# ================================================================ MAP (lon, lat polygons, simplified)
_REG = {
    'ON': [(-84.8, 47.6), (-79.5, 47.6), (-79.5, 46.3), (-78.0, 46.0), (-76.5, 45.6), (-75.8, 45.4), (-74.6, 45.05),
           (-75.3, 44.85), (-76.3, 44.1), (-77.0, 44.0), (-78.0, 43.9), (-79.2, 43.7), (-79.8, 43.5), (-79.8, 43.25),
           (-79.05, 43.2), (-79.0, 42.85), (-79.3, 42.9), (-80.2, 42.7), (-81.3, 42.6), (-82.2, 42.2), (-83.1, 42.05),
           (-82.5, 42.6), (-82.45, 42.95), (-82.1, 43.6), (-81.7, 44.4), (-81.4, 45.1), (-80.9, 44.6), (-80.0, 44.6),
           (-80.2, 45.3), (-81.0, 45.9), (-82.0, 46.0), (-83.5, 46.05), (-84.8, 46.4)],
    'QC': [(-79.5, 47.6), (-69.2, 47.6), (-69.2, 47.45), (-70.0, 46.7), (-70.8, 45.4), (-71.1, 45.3), (-71.5, 45.0),
           (-73.35, 45.0), (-74.6, 45.05), (-75.8, 45.4), (-76.5, 45.6), (-78.0, 46.0), (-79.5, 46.3)],
    'NB': [(-69.2, 47.6), (-66.5, 47.6), (-66.5, 45.0), (-67.0, 44.8), (-67.8, 45.7), (-67.8, 47.07), (-68.2, 47.35),
           (-69.2, 47.45)],
    'MI': [(-84.8, 41.7), (-83.45, 41.73), (-83.1, 42.1), (-82.45, 42.95), (-82.6, 43.9), (-83.4, 44.0), (-83.3, 44.6),
           (-83.4, 45.1), (-84.2, 45.7), (-84.8, 45.8)],
    'OH': [(-84.8, 41.7), (-83.45, 41.73), (-82.5, 41.4), (-81.5, 41.5), (-80.52, 41.97), (-80.52, 40.64),
           (-80.6, 40.0), (-80.8, 39.6), (-81.7, 39.2), (-82.6, 38.6), (-83.7, 38.75), (-84.8, 39.1)],
    'PA': [(-80.52, 41.97), (-79.76, 42.27), (-79.76, 42.0), (-75.36, 42.0), (-75.1, 41.8), (-74.7, 41.35),
           (-75.1, 40.85), (-75.2, 40.6), (-75.1, 40.0), (-75.8, 39.72), (-80.52, 39.72), (-80.52, 40.64)],
    'NY': [(-79.76, 42.0), (-79.76, 42.27), (-79.05, 42.75), (-79.05, 43.2), (-78.0, 43.37), (-76.8, 43.3),
           (-76.2, 43.55), (-76.3, 44.1), (-75.3, 44.85), (-74.6, 45.0), (-73.35, 45.0), (-73.3, 43.6),
           (-73.27, 42.75), (-73.5, 42.05), (-73.5, 41.1), (-73.9, 40.8), (-74.0, 41.1), (-74.7, 41.35),
           (-75.1, 41.8), (-75.36, 42.0)],
    'LI': [(-73.95, 40.62), (-72.6, 40.85), (-71.9, 41.08), (-72.7, 41.0), (-73.6, 40.92)],
    'NJ': [(-75.1, 40.0), (-75.2, 40.6), (-75.1, 40.85), (-74.7, 41.35), (-74.0, 41.1), (-73.95, 40.75),
           (-74.05, 40.45), (-74.0, 40.0), (-74.4, 39.4), (-74.9, 38.95), (-75.5, 39.5)],
    'SO': [(-80.52, 39.72), (-75.8, 39.72), (-75.5, 39.5), (-75.1, 38.5), (-82.4, 38.5), (-81.7, 39.2), (-80.8, 39.6),
           (-80.6, 40.0), (-80.52, 40.64)],
    'VT': [(-73.35, 45.0), (-71.5, 45.0), (-72.0, 44.3), (-72.5, 43.0), (-72.46, 42.73), (-73.27, 42.75),
           (-73.3, 43.6)],
    'NH': [(-71.5, 45.0), (-71.1, 45.3), (-70.8, 43.1), (-70.7, 42.87), (-71.3, 42.7), (-72.46, 42.73),
           (-72.5, 43.0), (-72.0, 44.3)],
    'ME': [(-71.1, 45.3), (-70.8, 45.4), (-70.0, 46.7), (-69.2, 47.45), (-68.2, 47.35), (-67.8, 47.07), (-67.8, 45.7),
           (-67.0, 44.8), (-68.5, 44.2), (-70.0, 43.7), (-70.7, 43.1), (-70.8, 43.1)],
    'NE': [(-73.5, 42.05), (-73.27, 42.75), (-72.46, 42.73), (-71.3, 42.7), (-70.7, 42.87), (-70.9, 42.3),
           (-70.5, 41.8), (-70.0, 41.75), (-70.0, 42.05), (-69.95, 41.67), (-70.6, 41.5), (-71.9, 41.3), (-73.6, 41.0)],
}
LON0, LON1, LAT0, LAT1 = -84.8, -66.5, 38.5, 47.6
_LS = MAP_W / ((LON1 - LON0) * math.cos(math.radians(43.0)))
LAND = {'ON': (196, 214, 150), 'QC': (226, 212, 160), 'NB': (214, 196, 150), 'MI': (232, 206, 150),
        'OH': (238, 214, 140), 'PA': (214, 222, 150), 'NY': (240, 200, 150), 'LI': (240, 200, 150),
        'NJ': (226, 210, 168), 'SO': (220, 200, 160), 'VT': (214, 220, 160), 'NH': (240, 214, 160),
        'ME': (206, 222, 156), 'NE': (232, 204, 168)}
MAP_ORDER = ['NY', 'PA', 'OH', 'TORONTO']
MAP_STEPS = [0.02, 0.26, 0.50, 0.74]
TORONTO = (-79.38, 43.65)
_LABEL = {'NY': (-75.6, 42.85), 'PA': (-77.7, 40.95), 'OH': (-82.7, 40.25), 'ON': (-81.6, 46.6),
          'QC': (-74.0, 46.6)}


def map_xy(lon, lat):
    """lon/lat -> map-local (x, y) (board centre 0,0 of the land area)."""
    return ((lon - (LON0 + LON1) / 2) * math.cos(math.radians(43.0)) * _LS, (lat - (LAT0 + LAT1) / 2) * _LS)


def _earclip(P):
    P = [tuple(p) for p in P]
    area = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    idx = list(range(len(P)))
    if area < 0:
        idx.reverse()
    tris = []

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def inside(p, a, b, c):
        return cross(a, b, p) >= 0 and cross(b, c, p) >= 0 and cross(c, a, p) >= 0
    guard = 0
    while len(idx) > 3 and guard < 5000:
        guard += 1
        n = len(idx)
        for j in range(n):
            i0, i1, i2 = idx[j - 1], idx[j], idx[(j + 1) % n]
            a, b, c = P[i0], P[i1], P[i2]
            if cross(a, b, c) <= 1e-9:
                continue
            if any(inside(P[m], a, b, c) for m in idx if m not in (i0, i1, i2)):
                continue
            tris.append((i0, i1, i2))
            idx.pop(j)
            break
        else:
            idx.pop(0)
    if len(idx) == 3:
        tris.append(tuple(idx))
    return tris


def _region_geo(name, h=0.14, inset=0.035):
    key = ('mregion', name, h)
    g = SL._GEO.get(key)
    if g is not None:
        return g
    P = np.array([map_xy(*p) for p in _REG[name]], float)
    c = P.mean(0)
    # shrink toward the centroid a touch so borders read as thin blue gaps
    d = P - c
    L = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    P = P - d / L * inset
    tris = _earclip(P)
    n = len(P)
    V = [(x, y, h) for x, y in P] + [(x, y, 0.0) for x, y in P]
    area = sum(P[i][0] * P[(i + 1) % n][1] - P[(i + 1) % n][0] * P[i][1] for i in range(n))
    F = []
    for (a, b, cc) in tris:
        F.append([a, b, cc])                       # earclip returns CCW (front +Z)
    for i in range(n):
        j = (i + 1) % n
        F.append([i, i + n, j + n, j] if area > 0 else [j, j + n, i + n, i])
    g = (key, np.array(V, float), F)
    SL._GEO[key] = g
    return g


def _star_geo(R=0.36, r=0.15, h=0.12):
    key = ('mstar', R, r, h)
    g = SL._GEO.get(key)
    if g is not None:
        return g
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        rr = R if i % 2 == 0 else r
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    V = [(0, 0, h)] + [(x, y, h * 0.4) for x, y in pts] + [(x, y, 0) for x, y in pts]
    F = []
    for i in range(10):
        j = (i + 1) % 10
        F.append([0, 1 + i, 1 + j])
        F.append([1 + i, 11 + i, 11 + j, 1 + j])
    g = (key, np.array(V, float), F)
    SL._GEO[key] = g
    return g


def _map_board():
    if 'board' in _C:
        return _C['board']
    k = Kit('mapboard')
    M = trans(*MAP_C)
    bw, bh = MAP_W + 0.9, MAP_H + 1.7
    k.cbox((bw + 0.5, bh + 0.5, 0.3), (0, 0.45, -0.05), WOOD_DD, ch=0.1, M=M)            # frame
    k.cbox((bw, bh, 0.1), (0, 0.45, 0.12), (222, 200, 150), ch=0.03, M=M)                # parchment margin
    k.cbox((MAP_W + 0.1, MAP_H + 0.1, 0.06), (0, 0, 0.18), SEA_BLUE, ch=0.02, M=M)       # water
    for name in _REG:
        k.add(_region_geo(name), M @ trans(0, 0, 0.21), LAND[name])
    # pins + string (the old-school war-room touch)
    for (lon, lat), col in (((-71.06, 42.36), (60, 120, 230)), ((-77.0, 39.0), (250, 200, 40)),
                            ((-68.8, 46.2), (60, 120, 230))):
        x, y = map_xy(lon, lat)
        k.frus(6, 0.09, 0.09, 0.22, (x, y, 0.42), col, rot=(0, 90, 0), M=M)
    items = k.build()
    # title strip + small labels
    items.append(_quad((4.6, 0.9), M @ trans(0, MAP_H / 2 + 0.62, 0.2), text_img(
        'mterr', 720, 140, 'TERRITORY', (120, 30, 30), (255, 236, 200), radius=14), ('txt', 'mterr')))
    for name in ('ON', 'QC'):
        x, y = map_xy(*_LABEL[name])
        items.append(_quad((1.9, 0.42), M @ trans(x, y, 0.38), text_img(
            'mlab' + name, 380, 84, {'ON': 'ONTARIO', 'QC': 'QUEBEC'}[name], None, (70, 60, 50)),
            ('txt', 'mlab' + name)))
    _C['board'] = items
    return items


def map_items(k=0.0):
    out = list(_map_board())
    M = trans(*MAP_C)
    for i, name in enumerate(MAP_ORDER):
        u = (k - MAP_STEPS[i]) / 0.1
        lit = pop(u)
        if name == 'TORONTO':
            x, y = map_xy(*TORONTO)
            s = 1.0 + 0.9 * lit
            col = mix((60, 60, 70), RED, cl(u * 2))
            out.append(_mi(_star_geo(), M @ trans(x, y, 0.4 + 0.25 * lit) @ scale_m(s, s, s), col,
                           emit=0.7 * cl(u), cast=False))
            if u > 0:
                pul = 1 + 0.12 * math.sin(k * 60)
                out.append(sprite((MAP_C[0] + x, MAP_C[1] + y, MAP_C[2] + 0.9), 2.8 * lit * pul, (255, 60, 40), 0.9))
                ring = 0.4 + 2.2 * cl(u * 0.8)
                out.append({'kind': 'cyl', 'radius': ring, 'height': 0.02, 'segments': 24, 'color': (255, 80, 60),
                            'm': M @ trans(x, y, 0.5) @ rot_x(90), 'alpha': 0.7 * (1 - cl(u * 0.8)), 'blend': 'add',
                            'unlit': True, 'cast': False})
            lab = text_img('mlabTOR' + str(u > 0), 400, 90, 'TORONTO', None, (255, 240, 220) if u > 0 else (70, 60, 50),
                           outline=(150, 20, 20) if u > 0 else None)
            out.append(_quad((1.8 * (1 + 0.3 * lit), 0.42 * (1 + 0.3 * lit)), M @ trans(x - 0.15, y + 0.62, 0.62),
                             lab, ('txt', 'mlabTOR', u > 0)))
            continue
        z = 0.21 + 0.22 * lit
        if u > 0:
            col = mix(LAND[name], RED, cl(u * 2.5))
            out.append(_mi(_region_geo(name, 0.16), M @ trans(0, 0, z), col, emit=0.55 * cl(u * 2), cast=False))
            if name == 'NY':
                out.append(_mi(_region_geo('LI', 0.16), M @ trans(0, 0, z), col, emit=0.55 * cl(u * 2), cast=False))
            x, y = map_xy(*_LABEL[name])
            out.append(sprite((MAP_C[0] + x, MAP_C[1] + y, MAP_C[2] + 0.6), 3.4 * cl(u), (255, 50, 30), 0.55))
            if u < 1.5:       # white flash as it lights
                out.append(sprite((MAP_C[0] + x, MAP_C[1] + y, MAP_C[2] + 0.8), 3.0, (255, 230, 200),
                                  0.8 * (1 - cl(u / 1.5))))
        x, y = map_xy(*_LABEL[name])
        on = u > 0
        out.append(_quad((0.9, 0.5), M @ trans(x, y, z + 0.2), text_img(
            'mlab' + name + str(on), 200, 110, name, None, (255, 255, 255) if on else (70, 60, 50),
            outline=(140, 16, 16) if on else None), ('txt', 'mlab', name, on)))
    return out


def map_k_at(t, t0, dur):
    return cl((t - t0) / max(dur, 1e-6))


# ================================================================ DOORS
def doors_k(t, t_kick):
    if t_kick is None or t < t_kick:
        return 0.0
    return ss(0.0, 0.7, t - t_kick)


def _leaf(out, M, side):
    """one barn-door leaf centred at M (local: x across, y up, z thickness, +Z = room side)."""
    g = SL.G(M, out)
    g.mesh(cbox_geo(DOOR_W, DOOR_H, DOOR_T, ch=0.06), color=WOOD)
    for i in range(1, 5):            # plank grooves
        g.mesh(cbox_geo(0.06, DOOR_H - 0.2, DOOR_T + 0.04, ch=0.01), (-DOOR_W / 2 + i * DOOR_W / 5, 0, 0), WOOD_D)
    for y in (-2.9, 0.0, 2.9):       # steel straps
        g.mesh(cbox_geo(DOOR_W + 0.04, 0.34, DOOR_T + 0.1, ch=0.04), (0, y, 0), STEEL)
        for x in (-1.2, -0.4, 0.4, 1.2):
            g.mesh(cbox_geo(0.12, 0.12, 0.08), (x, y, DOOR_T / 2 + 0.07), STEEL_D)
    ang = math.degrees(math.atan2(5.4, DOOR_W - 0.4))
    g.mesh(cbox_geo(0.3, math.hypot(5.4, DOOR_W - 0.4), DOOR_T + 0.06, ch=0.04), (0, 1.45, 0), WOOD_L,
           rot=(0, 0, side * (90 - ang)))
    g.mesh(cbox_geo(0.3, math.hypot(5.4, DOOR_W - 0.4), DOOR_T + 0.06, ch=0.04), (0, -1.45, 0), WOOD_L,
           rot=(0, 0, -side * (90 - ang)))
    g.mesh(cbox_geo(0.22, 1.2, 0.22), (-side * (DOOR_W / 2 - 0.35), 0.3, DOOR_T / 2 + 0.12), STEEL_D)  # handle


def doors_items(t=0.0, t_kick=None):
    out = []
    zc = Z1 - 0.3
    if t_kick is None or t < t_kick:
        for s in (-1, 1):
            _leaf(out, trans(s * DOOR_W / 2, DOOR_H / 2, zc), s)
        out.append({'kind': 'box', 'size': (0.08, DOOR_H - 0.3, 0.1), 'color': (255, 240, 200), 'emit': 1.0,
                    'unlit': True, 'pos': (0, DOOR_H / 2, zc - 0.05), 'cast': False})
        out.append({'kind': 'box', 'size': (DOOR_W * 2 - 0.2, 0.08, 0.1), 'color': (255, 240, 200), 'emit': 1.0,
                    'unlit': True, 'pos': (0, 0.04, zc - 0.1), 'cast': False})
        out.append(_quad((DOOR_W * 2, 2.6), trans(0, 0.03, zc - 1.3) @ rot_x(-90), _shaft_img(), ('mshaft', 'crack'),
                         blend='add', unlit=True, alpha=0.22, decal=True))
        return out
    tau = t - t_kick
    for s in (-1, 1):
        r = rng(91, s + 2)
        flip = 90.0 * ss(0.0, 0.5, tau)
        zz = zc - 8.5 * (1 - math.exp(-tau * 2.6))
        xx = s * (DOOR_W / 2 + 2.3 * (1 - math.exp(-tau * 2.4)))
        yb = DOOR_H / 2 + 4.5 * tau - 15.0 * tau * tau
        lo = DOOR_T / 2 + 0.02 + (DOOR_H / 2) * abs(math.cos(math.radians(flip)))
        bounce = 0.45 * abs(math.sin(tau * 13.0)) * math.exp(-tau * 6.0) if yb < lo else 0.0
        y = max(yb, lo) + bounce
        yaw = s * (16.0 + r.uniform(-4, 4)) * ss(0, 0.8, tau)
        M = trans(xx, y, zz) @ rot_y(yaw) @ rot_x(-flip) @ rot_z(s * 8 * ss(0, 0.5, tau))
        _leaf(out, M, s)
    g = SL.G(None, out)
    # hinge plates + torn planks
    for i in range(4):
        s = -1 if i < 2 else 1
        r = rng(93, i)
        v = (s * r.uniform(1, 4), r.uniform(5, 9), -r.uniform(8, 13))
        q, rest = _ballistic((s * DOOR_W, 1.6 + 4.4 * (i % 2), zc), v, tau, floor=0.06)
        sp = min(tau, 0.7)
        g.mesh(cbox_geo(0.6, 0.2, 0.5, ch=0.03), M=trans(*q) @ rot_x(800 * sp) @ rot_z(400 * sp), color=STEEL_D)
        v2 = (s * r.uniform(0.5, 3), r.uniform(4, 8), -r.uniform(10, 16))
        q, rest = _ballistic((s * r.uniform(0.5, 2.5), r.uniform(2, 6), zc), v2, tau, g=24, rest=0.3, floor=0.12)
        spn = 1 - math.exp(-tau * 3.0) if not rest else 1.0
        M = trans(*q) @ rot_y(r.uniform(-50, 50) * spn) @ rot_x(r.uniform(60, 110) * spn) @ rot_z(r.uniform(-90, 90) * spn)
        g.mesh(cbox_geo(0.4, 2.6, 0.16, ch=0.04), M=M, color=WOOD_L if i % 2 else WOOD)
    # splinters: most fly into the room (toward the cameras), some up
    for i in range(40):
        rr = rng(95, i)
        sp = rr.uniform(8, 20)
        a = rr.uniform(-0.9, 0.9)
        el = rr.uniform(-0.1, 0.8)
        v = (math.sin(a) * sp * 0.6, math.sin(el) * sp * 0.6 + 2.0, -math.cos(a) * sp)
        p0 = (rr.uniform(-DOOR_W, DOOR_W), rr.uniform(0.6, DOOR_H - 0.5), zc - 0.2)
        q, rest = _ballistic(p0, v, tau, g=24.0, rest=0.3, floor=0.04)
        tt = min(tau, 0.9)
        spin = 0.0 if rest else 1.0
        M = (trans(*q) @ rot_y(rr.uniform(0, 360) + spin * 500 * tt) @ rot_x(rr.uniform(0, 360) + spin * 800 * tt)
             @ (rot_z(90) if rest else I4))
        g.mesh(frus_geo(4, rr.uniform(0.1, 0.2), 0.0, rr.uniform(0.6, 1.5)), M=M,
               color=(WOOD, WOOD_L, WOOD_D)[i % 3], cast=False)
    # jagged stubs left on the frame
    for i, y0 in enumerate((0.8, 2.2, 3.9, 5.6, 7.0)):
        rr = rng(97, i)
        for s in (-1, 1):
            g.mesh(frus_geo(3, 0.12, 0.0, rr.uniform(0.4, 0.8)), (s * (DOOR_W - 0.05), y0 + 0.3 * (s > 0), zc),
                   WOOD_L, rot=(s * -90, 0, s * (90 + rr.uniform(-25, 25))))
    # dust
    for j, (p, sc, dt) in enumerate((((0, 0.8, zc - 1.0), 1.6, 0.0), ((-2.2, 4.0, zc - 0.5), 1.1, 0.05),
                                     ((2.4, 3.0, zc - 0.6), 1.2, 0.03), ((0, 6.5, zc - 0.4), 1.0, 0.08))):
        u = tau - dt
        if 0 <= u < 1.2:
            r = rng(99, j)
            for i in range(6):
                a = r.uniform(0, 2 * math.pi)
                d = r.uniform(1.0, 2.6) * sc * (1 - math.exp(-u * 5))
                q = (p[0] + math.cos(a) * d, p[1] + math.sin(a) * d * 0.6 + 0.4 * u, p[2] - r.uniform(0.3, 1.6) * d)
                s = sc * r.uniform(0.6, 1.0) * (0.5 + 1.2 * ss(0, 0.4, u))
                al = 0.7 * (1 - ss(0.3, 1.2, u))
                out.append(_mi(rock_geo(600 + i, 1, 0.22), trans(*q) @ rot_y(i * 50 + 80 * u) @ scale_m(s, s * 0.8, s),
                               (236, 222, 200), alpha=al, cast=False, emit=0.25))
    # flash + daylight pouring in
    if tau < 0.25:
        out.append(sprite((0, 4.0, zc - 1.5), 16.0, (255, 250, 230), 0.95 * (1 - tau / 0.25)))
    k = ss(0.0, 0.25, tau)
    out.append(_quad((DOOR_W * 2 + 1.0, 16.0), trans(0, 0.04, zc - 8.0) @ rot_x(-90), _shaft_img(), ('mshaft', 'floor'),
                     blend='add', unlit=True, alpha=0.6 * k, decal=True))
    out.append(_quad((DOOR_W * 2 + 0.4, 14.0), trans(0, 3.6, zc - 6.0) @ rot_x(-62), _shaft_img(power=1.4),
                     ('mshaft', 'ray'), blend='add', unlit=True, alpha=0.22 * k))
    out.append(sprite((0, 3.6, zc + 1.0), 12.0, (255, 246, 220), 0.45 * k))
    # dust motes in the daylight
    for i in range(14):
        r = rng(101, i)
        y = 0.5 + ((r.uniform(0, 6) + t * 0.4) % 6.0)
        out.append(sprite((r.uniform(-3, 3), y, zc - r.uniform(1, 9)), 0.22, (255, 246, 220), 0.6 * k))
    return out


# ================================================================ warehouse static
def _room(k, out):
    W, D = X1 - X0, Z1 - Z0
    k.item({'kind': 'box', 'size': (W, 0.2, D), 'color': FLOOR, 'bevel': False, 'm': trans(0, -0.1, (Z0 + Z1) / 2),
            'tex': {'top': _floor_img()}, 'tex_key': 'mfloorb', 'cast': False})
    # brick walls (textured quads facing in) + dark plinth + steel columns
    walls = [((W, CEIL), trans(0, CEIL / 2, Z0) @ rot_y(0), 'back'),
             ((D, CEIL), trans(X0, CEIL / 2, (Z0 + Z1) / 2) @ rot_y(90), 'side'),
             ((D, CEIL), trans(X1, CEIL / 2, (Z0 + Z1) / 2) @ rot_y(-90), 'side'),
             ((W, CEIL), trans(0, CEIL / 2, Z1) @ rot_y(180), 'front')]
    for (sz, M, key) in walls:
        k.quad(sz, M, _brick_img(sz[0], sz[1], key), ('mbrick', key))
        k.add(cbox_geo(sz[0], CEIL, 0.3), M @ trans(0, 0, -0.16), MORTAR, cast=False)
    for (x0, z0, x1, z1) in ((X0, Z0, X1, Z0), (X0, Z1, X1, Z1)):
        k.cbox((X1 - X0, 0.6, 0.3), (0, 0.3, z0 + (0.15 if z0 < 0 else -0.15)), (60, 44, 40), ch=0.05, cast=False)
    for x in (X0, X1):
        k.cbox((0.3, 0.6, Z1 - Z0), (x + (0.15 if x < 0 else -0.15), 0.3, (Z0 + Z1) / 2), (60, 44, 40), ch=0.05,
               cast=False)
    for z in (-8.5, -1.0, 6.5, 14.0):
        for x in (X0 + 0.45, X1 - 0.45):
            k.cbox((0.7, CEIL, 0.7), (x, CEIL / 2, z), STEEL, ch=0.05, cast=False)
            k.cbox((0.9, 0.2, 0.9), (x, 0.1, z), STEEL_D, ch=0.04, cast=False)
    # high night windows on the side walls
    for z in (-12.0, -4.7, 2.8, 10.2, 17.0):
        for x, yaw in ((X0 + 0.05, 90), (X1 - 0.05, -90)):
            k.cbox((0.3, 2.3, 4.6), (x, 11.0, z), STEEL_D, ch=0.05, cast=False)
            k.quad((4.2, 1.9), trans(x + (0.17 if x < 0 else -0.17), 11.0, z) @ rot_y(yaw), _night_window_img(),
                   'mnightwin', emit=0.6, unlit=True)
    # ceiling + trusses
    k.cbox((W, 0.3, D), (0, CEIL + 0.15, (Z0 + Z1) / 2), (44, 38, 40), ch=0.04, cast=False)
    for z in np.arange(Z0 + 3.5, Z1, 5.0):
        k.cbox((W, 0.5, 0.35), (0, CEIL - 0.25, z), STEEL_D, ch=0.04, cast=False)
        k.cbox((W, 0.25, 0.3), (0, CEIL - 2.2, z), STEEL_D, ch=0.04, cast=False)
        for i in range(10):
            x = X0 + (i + 0.5) * W / 10
            k.strut((x - 1.1, CEIL - 2.2, z), (x + 1.1, CEIL - 0.3, z), 0.08, STEEL_D, n=4, cast=False)
    # door wall: frame around the opening + header beam + outside daylight plane
    zc = Z1 - 0.3
    for s in (-1, 1):
        k.cbox((0.5, DOOR_H + 0.6, 0.7), (s * (DOOR_W + 0.25), (DOOR_H + 0.6) / 2, zc), STEEL_D, ch=0.06)
    k.cbox((DOOR_W * 2 + 1.0, 0.6, 0.7), (0, DOOR_H + 0.3, zc), STEEL_D, ch=0.06)
    k.cbox((DOOR_W * 2, 0.2, 1.0), (0, 0.1, Z1 + 0.2), (180, 176, 160), ch=0.03)
    k.quad((DOOR_W * 2 + 0.2, DOOR_H + 0.2), trans(0, DOOR_H / 2, Z1 + 0.6) @ rot_y(180), _daylight_img(), 'mdaylight',
           emit=1.0, unlit=True)
    out.append(_quad((1.6, 0.8), trans(0, DOOR_H + 1.3, zc - 0.36) @ rot_y(180), text_img(
        'mdock', 320, 160, 'DOCK 7', (230, 180, 40), INK, radius=10), ('txt', 'mdock')))
    # caged bulb over the doors (inside)
    k.frus(8, 0.3, 0.3, 0.5, (0, DOOR_H + 2.3, zc - 0.6), BULB, emit=1.0, cast=False)
    out.append(sprite((0, DOOR_H + 2.3, zc - 0.7), 2.4, (255, 220, 150), 0.6))


def _table(k):
    L = TZ1 - TZ0
    zc = (TZ0 + TZ1) / 2
    k.cbox((TW * 2 + 0.3, 0.3, L + 0.3), (0, TOP - 0.15, zc), WOOD, ch=0.08)
    k.cbox((TW * 2 + 0.5, 0.12, L + 0.5), (0, TOP - 0.36, zc), WOOD_DD, ch=0.04)
    k.cbox((TW * 2 - 0.4, 0.5, L - 0.6), (0, TOP - 0.65, zc), WOOD_D, ch=0.06)
    for z in (TZ0 + 0.5, zc, TZ1 - 0.5):
        for s in (-1, 1):
            k.cbox((0.4, TOP - 0.3, 0.4), (s * (TW - 0.3), (TOP - 0.3) / 2, z), WOOD_DD, ch=0.06)
    # runner down the middle + dressing (cash stacks, glasses, ashtrays, papers)
    k.cbox((1.1, 0.03, L - 1.2), (0, TOP + 0.015, zc), (130, 28, 34), ch=0.01, cast=False)
    r = rng(51, 1)
    seats = [(-2.75, -8.0 + i * 1.78) for i in range(10)] + [(2.75, -8.0 + i * 1.78) for i in range(10)]
    for i, (sx, sz) in enumerate(seats):
        x = math.copysign(TW - 0.75, sx)
        z = sz + r.uniform(-0.3, 0.3)
        kind = i % 4
        if kind == 0:     # whiskey tumbler
            k.frus(8, 0.18, 0.22, 0.4, (x, TOP + 0.2, z), (200, 226, 236), cast=False)
            k.frus(8, 0.17, 0.17, 0.2, (x, TOP + 0.12, z), (214, 130, 40), cast=False)
        elif kind == 1:   # cash stack
            k.cbox((0.6, 0.25, 0.35), (x, TOP + 0.13, z), CASH, rot=(r.uniform(-20, 20), 0, 0), ch=0.03)
            k.cbox((0.12, 0.27, 0.37), (x, TOP + 0.13, z), (250, 250, 236), rot=(0, 0, 0), ch=0.01)
        elif kind == 2:   # papers
            k.cbox((0.7, 0.03, 0.9), (x, TOP + 0.02, z), PAPER, rot=(r.uniform(-25, 25), 0, 0), ch=0.01, cast=False)
        else:             # ashtray
            k.frus(8, 0.3, 0.26, 0.12, (x, TOP + 0.06, z), (70, 74, 86))
    # boss end: small gold bell + dossier
    k.cbox((0.9, 0.06, 1.2), (0.9, TOP + 0.03, TZ0 + 0.9), (60, 50, 44), rot=(12, 0, 0), ch=0.02)
    k.frus(8, 0.22, 0.08, 0.3, (-0.9, TOP + 0.15, TZ0 + 0.8), GOLD)


def _props(k):
    # crate stacks: corners by the doors, along the walls behind the goons, by the map wall
    spots = [(-10.6, 18.4, 0), (-9.0, 18.6, 8), (-10.7, 16.6, -6), (10.4, 18.3, 4), (8.8, 18.7, -8),
             (10.6, 16.5, 10), (-10.8, -13.8, 5), (10.8, -13.9, -5), (-10.9, -0.5, 0), (10.9, 2.5, 0)]
    for i, (x, z, yaw) in enumerate(spots):
        s = 1.7
        _crate(k, (x, 0, z), s, yaw, CRATE if i % 3 else CRATE_D)
        if i % 2 == 0:
            _crate(k, (x + 0.1, s, z - 0.1), s, yaw + 9, CRATE_D if i % 3 else CRATE)
    for (x, z) in ((-10.6, 18.4), (10.4, 18.3)):
        _crate(k, (x - 0.1, 3.4, z), 1.5, 20, CRATE)
    # pallets + oil drums
    for (x, z, col) in ((-11.0, 11.0, (40, 110, 200)), (-10.9, 12.3, (210, 60, 40)), (11.0, -9.6, (40, 110, 200)),
                        (11.0, 8.0, (210, 60, 40))):
        k.frus(10, 0.6, 0.6, 1.9, (x, 0.95, z), col)
        k.frus(10, 0.62, 0.62, 0.1, (x, 1.4, z), sh(col, 0.75))
        k.frus(10, 0.62, 0.62, 0.1, (x, 0.5, z), sh(col, 0.75))
    for (x, z) in ((-9.2, -14.2), (9.2, -14.2)):
        k.cbox((2.2, 0.3, 1.8), (x, 0.15, z), CRATE_D, ch=0.04)


def _static():
    if 'static' in _C:
        return _C['static']
    k = Kit('mafia')
    out = []
    _room(k, out)
    _table(k)
    _chair(k, HEAD, 0, tall=True)
    for p, yaw in WAREHOUSE['side_seats']:
        _chair(k, p, yaw)
    _props(k)
    # the green banker lamp over the head + warm pendants down the room
    x, y, z = LAMP
    k.strut((x, CEIL, z), (x, y + 1.0, z), 0.035, INK, n=4, cast=False)
    k.frus(12, 1.35, 0.35, 1.0, (x, y + 0.5, z), GREEN_SHADE, cast=False)
    k.frus(12, 1.38, 1.3, 0.1, (x, y + 0.02, z), GOLD, cast=False)
    k.frus(12, 0.4, 0.34, 0.16, (x, y + 1.05, z), GOLD, cast=False)
    k.frus(8, 0.34, 0.26, 0.4, (x, y + 0.05, z), BULB, emit=1.0, cast=False)
    for p in ((0, 8.6, -1.5), (0, 8.6, 6.0), (-7.3, 9.0, 0.5), (7.3, 9.0, 0.5), (-7.3, 9.0, 9.5), (7.3, 9.0, 9.5),
              (-7.3, 9.0, -7.5), (7.3, 9.0, -7.5)):
        _pendant(k, out, p, beam=0.0 if abs(p[0]) > 1 else 0.05)
    items = k.build() + out
    # lamp: emissive underside glow + green-tinted cone + pools on the table and floor
    items.append(sprite((x, y - 0.1, z), 3.2, (255, 236, 170), 0.85))
    items.append({'kind': 'cone', 'radius': 2.9, 'height': y - 0.1, 'segments': 20, 'color': (220, 255, 190),
                  'pos': (x, (y - 0.1) / 2, z), 'alpha': 0.09, 'blend': 'add', 'unlit': True,
                  'cast': False})
    items.append(_quad((7.0, 7.0), trans(x, TOP + 0.04, z + 0.6) @ rot_x(-90),
                       _radial_img('lamppool', (255, 236, 160), 1.3), ('mrad', 'lamppool'),
                       blend='add', unlit=True, alpha=0.5, decal=True))
    items.append(_quad((9.0, 9.0), trans(x, 0.04, z - 0.4) @ rot_x(-90), _radial_img('lamppool', (255, 236, 160), 1.3),
                       ('mrad', 'lamppool'), blend='add', unlit=True, alpha=0.35, decal=True))
    # warm uplight wash on the map wall so the map reads
    items.append(_quad((14.0, 10.0), trans(0, 8.0, Z0 + 0.08), _radial_img('wash', (255, 196, 120), 1.2),
                       ('mrad', 'wash'), blend='add', unlit=True, alpha=0.35))
    _C['static'] = items
    return items


def warehouse_items(t=0.0, doors=None, map_k=0.0, motes=True):
    out = list(_static())
    out += map_items(map_k)
    out += doors_items(t, doors)
    if motes:     # dust motes drifting in the lamp light
        for i in range(10):
            r = rng(300, i)
            y = 2.8 + ((r.uniform(0, 4) + t * 0.2) % 4.0)
            out.append(sprite((LAMP[0] + r.uniform(-1.6, 1.6) + 0.2 * math.sin(t + i), y,
                               LAMP[2] + r.uniform(-1.6, 1.6)), 0.16, (255, 240, 190), 0.55))
    return out


# ================================================================ landmarks
def _seats():
    out = []
    for s, yaw in ((-1, 90.0), (1, -90.0)):
        for i in range(10):
            out.append(((s * 2.75, 0.0, -8.0 + i * 1.78), yaw))
    return out


def _goons():
    out = []
    for s in (-1, 1):
        for row, x in enumerate((6.3, 8.3)):
            for i in range(10):
                p = (s * x, 0.0, -6.5 + i * 2.0 + row * 1.0)
                out.append((p, round(_rot_to(p, HEAD), 1)))
    return out


WAREHOUSE = {
    'head_seat': HEAD, 'head_yaw': 0.0, 'seat_y': SEAT_Y,
    'milo_head': (0.0, SEAT_Y + 2.32, HEAD[2]),
    'table_top': TOP, 'table': ((-TW, TZ0), (TW, TZ1)),
    'side_seats': _seats(),
    'lamp': LAMP, 'map': MAP_C, 'map_size': (MAP_W, MAP_H),
    'doors': (0.0, 0.0, Z1), 'doors_size': (DOOR_W * 2, DOOR_H), 'outside': (0.0, 0.0, Z1 + 3.0),
    'goons': _goons(),
    'biker_entry': [(0.0, 0.0, Z1 + 1.5), (0.0, 0.0, 15.0), (4.5, 0.0, 10.5), (4.5, 0.0, -8.6), (2.9, 0.0, -11.4)],
    'biker_in': (0.0, 0.0, 17.5), 'biker_in_yaw': 180.0,
    'biker_final': (2.9, 0.0, -11.4), 'biker_final_yaw': -25.0,
    'floor_y': 0.0,
}
WAREHOUSE['lean_seat'] = WAREHOUSE['side_seats'][10]


def map_point(lon, lat, out=0.6):
    """world point on the wall map for a lon/lat (e.g. to aim a cam)."""
    x, y = map_xy(lon, lat)
    return (MAP_C[0] + x, MAP_C[1] + y, MAP_C[2] + out)


# ================================================================ look
def warehouse_look(center=None, radius=18, daylight=0.0, face='head'):
    d = cl(daylight)
    ldir = (0.35, -1.0, -0.45) if face == 'head' else (0.35, -1.0, 0.5)
    return {'sky': (20, 16, 18),
            'light': {'dir': ldir, 'ambient': 0.56 + 0.1 * d, 'key': 0.5, 'color': (255, 214, 160),
                      'ambient_color': mix((214, 190, 196), (230, 236, 255), d)},
            'shadows': {'strength': 0.4, 'radius': radius, 'soft': 1.2,
                        'center': tuple(center) if center is not None else (0.0, 0.0, HEAD[2] + 3.0)},
            'post': {'bloom': 0.22, 'vignette': 0.34, 'grade': (255, 240, 226), 'saturation': 1.16}}


def ecu_cam(point, dist=2.2, fov=30, toward=(0.0, 0.0, 1.0), up=0.0, lift=0.0):
    p = np.asarray(point, float)
    d = np.asarray(toward, float)
    d = d / (np.linalg.norm(d) + 1e-9)
    pos = p + d * dist + np.array([0.0, up, 0.0])
    tgt = p + np.array([0.0, lift, 0.0])
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in tgt), 'fov': fov}


# ================================================================ MINI SET 1: open sea at golden hour
SEA_O = (4000.0, 0.0, 0.0)
SEA_PAL = [(38, 112, 196), (70, 146, 220), (28, 86, 170)]


def _sea_static():
    if 'sea' in _C:
        return _C['sea']
    ox, oy, oz = SEA_O
    k = Kit('msea')
    # distant faceted islands / headlands (lilac silhouettes)
    for i, (x, z, s, h) in enumerate(((-160, -420, 70, 26), (-90, -460, 50, 18), (190, -440, 90, 30),
                                      (260, -380, 50, 16), (-260, -360, 60, 22))):
        k.rock(800 + i, (ox + x, 0, oz + z), (s, h, s * 0.5), (150, 104, 150) if i % 2 else (130, 92, 140),
               n_sub=1, jit=0.25, cast=False)
    items = k.build()
    # sun disc low on the horizon + glitter path toward the lens
    sun = (ox + 30, 38, oz - 560)
    items.append(_mi(frus_geo(16, 34, 34, 0.5), trans(*sun) @ rot_x(90), (255, 214, 110), emit=1.0, unlit=True,
                     cast=False))
    items.append(sprite(sun, 260, (255, 170, 80), 0.7))
    for i in range(26):
        r = rng(810, i)
        u = (i + 0.5) / 26
        z = oz - 30 - u * 480
        w = 3 + u * 30
        x = ox + 30 * u + r.uniform(-1, 1) * w * 0.4
        items.append(_quad((w * r.uniform(0.4, 1.0), 2.0 + u * 10), trans(x, 0.35, z) @ rot_x(-90),
                           _radial_img('glit', (255, 230, 150), 1.0), ('mrad', 'glit'), blend='add', unlit=True,
                           alpha=0.55, decal=True))
    for i, (x, y, z, s) in enumerate(((-120, 60, -420, 4.0), (110, 80, -480, 5.0), (-40, 95, -520, 3.0),
                                      (220, 50, -400, 3.5))):
        items += SK.cloud((ox + x, y, oz + z), s, seed=20 + i, tint=(255, 200, 150), flat=i % 2 == 1)
    _C['sea'] = items
    return items


def sea_items(t=0.0):
    out = AR.sea_items(SEA_O, t, SEA_PAL, amp=0.35, reach=700.0, key='twsea', seed=13)
    out += _sea_static()
    # glitter twinkle near the yacht
    for i in range(8):
        r = rng(820, i)
        a = 0.5 + 0.5 * math.sin(t * 6 + i * 1.7)
        out.append(sprite((SEA_O[0] + r.uniform(-14, 14), 0.4, SEA_O[2] - 40 + r.uniform(-10, 6)), 1.2,
                          (255, 240, 200), 0.6 * a))
    # seagulls (two flat Vs drifting)
    for i in range(3):
        x = SEA_O[0] - 16 + i * 9 + 2.0 * t
        y = 16 + 2 * i + 0.5 * math.sin(t * 3 + i)
        z = SEA_O[2] - 60 - 8 * i
        f = 20 * math.sin(t * 9 + i)
        for s in (-1, 1):
            out.append({'kind': 'box', 'size': (1.1, 0.08, 0.35), 'color': (250, 246, 240), 'cast': False,
                        'm': trans(x + s * 0.5, y, z) @ rot_z(s * (12 + f))})
    return out


SEA = {'center': SEA_O, 'yacht': (SEA_O[0], 0.0, SEA_O[2] - 40.0), 'yacht_yaw': 90.0,
       'blast': (SEA_O[0], 4.0, SEA_O[2] - 40.0)}


def sea_look(center=None):
    return {'sky': {'top': (96, 104, 200), 'horizon': (255, 166, 92), 'bottom': (255, 184, 120),
                    'glow': {'dir': (0.05, 0.07, -1.0), 'color': (255, 210, 130), 'size': 10.0, 'strength': 0.9}},
            'light': {'dir': (-0.3, -0.7, -0.6), 'ambient': 0.64, 'key': 0.55, 'color': (255, 204, 140),
                      'ambient_color': (255, 214, 206)},
            'shadows': {'strength': 0.3, 'radius': 30, 'center': tuple(center or SEA['yacht'])},
            'fog': {'color': (255, 178, 120), 'start': 120.0, 'end': 600.0, 'max': 0.55},
            'post': {'bloom': 0.3, 'vignette': 0.2, 'grade': (255, 244, 230), 'saturation': 1.15}}


# ================================================================ MINI SET 2: the mayor's office
OFF_O = (0.0, 0.0, 4000.0)
OFF_TOP = 2.6


def _flag_img(kind):
    def f():
        W, H = 300, 420
        if kind == 0:     # navy, gold ring of stars
            im = Image.new('RGBA', (W, H), c4((28, 52, 140)))
            d = ImageDraw.Draw(im)
            for i in range(10):
                a = 2 * math.pi * i / 10
                cx, cy = W / 2 + 80 * math.cos(a), H * 0.42 + 80 * math.sin(a)
                d.regular_polygon((cx, cy, 16), 5, fill=c4(GOLD))
        else:             # civic green/white with a gold tower
            im = Image.new('RGBA', (W, H), c4((246, 244, 236)))
            d = ImageDraw.Draw(im)
            d.rectangle((0, 0, W, H * 0.3), fill=c4((30, 140, 90)))
            d.rectangle((0, H * 0.7, W, H), fill=c4((30, 140, 90)))
            d.polygon([(W / 2 - 40, H * 0.62), (W / 2 + 40, H * 0.62), (W / 2 + 26, H * 0.38), (W / 2, H * 0.32),
                       (W / 2 - 26, H * 0.38)], fill=c4(GOLD))
        d.rectangle((0, H - 24, W, H), fill=c4((200, 150, 40)))
        return im
    return tex(('mflag', kind), f)


def _skyline_img():
    def f():
        W, H = 600, 400
        im = Image.new('RGBA', (W, H), c4((150, 210, 255)))
        d = ImageDraw.Draw(im)
        for y in range(H):
            d.line((0, y, W, y), fill=c4(mix((110, 180, 250), (210, 236, 255), y / H)))
        r = rng(830, 1)
        x = 0
        while x < W:
            w = int(r.integers(40, 90))
            h = int(r.integers(120, 300))
            col = mix((150, 170, 210), (190, 200, 230), r.uniform(0, 1))
            d.rectangle((x, H - h, x + w - 6, H), fill=c4(col))
            for yy in range(H - h + 14, H - 10, 22):
                for xx in range(x + 8, x + w - 14, 16):
                    d.rectangle((xx, yy, xx + 7, yy + 10), fill=c4((240, 248, 255)))
            x += w
        d.ellipse((450, 40, 560, 80), fill=c4((255, 255, 255)))
        d.ellipse((60, 70, 200, 110), fill=c4((255, 255, 255)))
        return im
    return tex('mskyline', f)


def _mayor_static():
    if 'mayor' in _C:
        return _C['mayor']
    k = Kit('mmayor')
    out = []
    M = trans(*OFF_O)
    PAN, PAN_L, CRM = (150, 84, 44), (186, 112, 60), (242, 228, 200)
    k.cbox((18, 0.2, 16), (0, -0.1, -2), (36, 70, 150), ch=0.02, M=M, cast=False)            # blue carpet
    k.cbox((7, 0.03, 5), (0, 0.02, -1), (200, 40, 50), ch=0.02, M=M, cast=False)            # red rug
    k.cbox((18, 12, 0.4), (0, 6, -8.2), CRM, ch=0.04, M=M, cast=False)                     # back wall
    for x in (-9, 9):
        k.cbox((0.4, 12, 16), (x, 6, -2), CRM, ch=0.04, M=M, cast=False)
    k.cbox((18, 3.2, 0.3), (0, 1.6, -7.9), PAN, ch=0.05, M=M, cast=False)                  # wainscot
    for i in range(6):
        k.cbox((2.3, 2.2, 0.1), (-7.5 + i * 3.0, 1.6, -7.7), PAN_L, ch=0.04, M=M, cast=False)
    k.cbox((18, 0.3, 0.4), (0, 3.25, -7.85), (120, 66, 36), ch=0.05, M=M, cast=False)
    # window behind the desk
    k.cbox((6.8, 5.4, 0.5), (0, 6.6, -7.85), WOOD_DD, ch=0.08, M=M)
    k.quad((6.2, 4.8), M @ trans(0, 6.6, -7.55), _skyline_img(), 'mskyline', emit=0.9, unlit=True)
    k.cbox((0.16, 4.8, 0.2), (0, 6.6, -7.5), (250, 250, 246), ch=0.03, M=M)
    k.cbox((6.2, 0.16, 0.2), (0, 7.4, -7.5), (250, 250, 246), ch=0.03, M=M)
    for s in (-1, 1):                         # red curtains
        k.cbox((1.4, 6.4, 0.4), (s * 4.0, 6.0, -7.4), (190, 34, 46), ch=0.2, M=M)
        k.cbox((1.7, 0.5, 0.5), (s * 4.0, 9.3, -7.4), GOLD, ch=0.1, M=M)
    # flags on poles left + right of the window
    for s, kind in ((-1, 0), (1, 1)):
        x = s * 5.9
        k.strut((x, 0, -6.8), (x, 8.6, -6.8), 0.07, GOLD, n=6, M=M)
        k.frus(8, 0.22, 0.22, 0.3, (x, 0.15, -6.8), (60, 50, 40), M=M)
        k.add(rock_geo(5, 0, 0.0), M @ trans(x, 8.75, -6.8) @ scale_m(0.18), GOLD)
        k.quad((1.5, 2.2), M @ trans(x - s * 0.8, 7.0, -6.75) @ rot_y(s * 8), _flag_img(kind), ('mflag', kind))
    # portrait-free civic seal disc above the window (blank gold)
    k.frus(16, 0.8, 0.8, 0.12, (0, 10.4, -7.9), GOLD, rot=(0, 90, 0), M=M)
    # the DESK (front at local z -1.2, mayor behind it)
    DK = (110, 52, 30)
    k.cbox((6.4, 0.3, 2.8), (0, OFF_TOP - 0.15, -2.6), (130, 64, 36), ch=0.08, M=M)
    k.cbox((6.0, OFF_TOP - 0.3, 2.4), (0, (OFF_TOP - 0.3) / 2, -2.6), DK, ch=0.08, M=M)
    for x in (-2.0, 0.0, 2.0):
        k.cbox((1.6, 1.6, 0.08), (x, 1.15, -1.36), (140, 70, 40), ch=0.04, M=M)
    k.cbox((2.4, 0.04, 1.4), (0, OFF_TOP + 0.02, -2.7), (40, 110, 70), ch=0.01, M=M, cast=False)   # blotter
    k.cbox((0.7, 0.25, 0.5), (2.3, OFF_TOP + 0.12, -3.0), INK, ch=0.05, M=M)                      # phone
    k.frus(8, 0.18, 0.18, 0.4, (-2.4, OFF_TOP + 0.2, -3.2), GOLD, M=M)                            # pen cup
    k.cbox((0.9, 0.14, 1.1), (-1.8, OFF_TOP + 0.07, -2.4), PAPER, rot=(18, 0, 0), ch=0.02, M=M)
    # nameplate block on the front edge, facing the camera
    k.cbox((2.6, 0.5, 0.35), (0, OFF_TOP + 0.25, -1.55), (60, 34, 22), rot=(0, -14, 0), ch=0.05, M=M)
    out.append(_quad((2.4, 0.46), M @ trans(0, OFF_TOP + 0.28, -1.36) @ rot_x(-14), text_img(
        'mmayorplate', 640, 124, 'MAYOR', GOLD, INK, radius=8, border=(200, 150, 40)), ('txt', 'mmayorplate'),
        emit=0.15))
    # big leather chair behind
    k.cbox((2.4, 4.6, 0.6), (0, 3.3, -5.2), (40, 40, 46), ch=0.25, M=M)
    k.cbox((2.2, 0.5, 1.8), (0, 1.75, -4.3), (40, 40, 46), ch=0.18, M=M)
    # plant + bookcase for depth
    k.cbox((2.6, 7.0, 1.0), (-7.6, 3.5, -7.2), (120, 66, 36), ch=0.06, M=M)
    for j in range(4):
        y = 1.2 + j * 1.6
        k.cbox((2.4, 0.12, 0.9), (-7.6, y, -7.0), (90, 48, 26), ch=0.02, M=M)
        r = rng(840, j)
        for b in range(6):
            col = ((200, 50, 50), (50, 110, 190), (240, 190, 60), (60, 150, 90))[(b + j) % 4]
            k.cbox((0.3, 1.1 + r.uniform(-0.2, 0.1), 0.7), (-8.6 + b * 0.38, y + 0.62, -7.0), col, ch=0.03, M=M)
    k.frus(8, 0.6, 0.45, 1.1, (7.2, 0.55, -6.6), (200, 110, 60), M=M)
    for i in range(7):
        a = i * 51.4
        k.add(rock_geo(30 + i, 0, 0.2, (0.5, 1.4, 0.3)), M @ mat_trs((7.2 + 0.4 * math.sin(math.radians(a)), 2.1,
              -6.6 + 0.4 * math.cos(math.radians(a))), (a, 25, 0)), (60, 170, 80))
    items = k.build() + out
    # daylight from the window
    items.append(_quad((6.0, 10.0), M @ trans(0, 2.8, -4.5) @ rot_x(-55), _shaft_img(power=1.2), ('mshaft', 'off'),
                       blend='add', unlit=True, alpha=0.18))
    _C['mayor'] = items
    return items


def mayor_items(t=0.0):
    return list(_mayor_static())


mayor_office_items = mayor_items

MAYOR = {'origin': OFF_O, 'seat': (OFF_O[0], 0.0, OFF_O[2] - 4.2), 'seat_yaw': 0.0, 'seat_y': 1.95,
         'desk_top': OFF_TOP, 'slap': (OFF_O[0] - 0.6, OFF_TOP, OFF_O[2] - 2.3),
         'nameplate': (OFF_O[0], OFF_TOP + 0.28, OFF_O[2] - 1.36)}


def mayor_look(center=None):
    return {'sky': (200, 220, 240),
            'light': {'dir': (0.3, -0.9, -0.7), 'ambient': 0.66, 'key': 0.48, 'color': (255, 244, 220),
                      'ambient_color': (246, 240, 255)},
            'shadows': {'strength': 0.35, 'radius': 12, 'center': tuple(center or MAYOR['slap'])},
            'post': {'bloom': 0.2, 'vignette': 0.2, 'grade': (255, 250, 240), 'saturation': 1.12}}


# ================================================================ MINI SET 3: flagpole on a grassy hill
FLAG_O = (-4000.0, 0.0, 0.0)
POLE_H = 15.0


def _flag_static():
    if 'flag' in _C:
        return _C['flag']
    ox, oy, oz = FLAG_O
    k = Kit('mflagpole')
    # grassy hill: big squashed faceted dome + a couple of rolling hills behind
    k.rock(860, (ox, -9.0, oz), (26, 11.5, 22), (96, 200, 80), n_sub=1, jit=0.08)
    k.rock(861, (ox - 50, -16, oz - 90), (60, 24, 30), (80, 176, 76), n_sub=1, jit=0.12, cast=False)
    k.rock(862, (ox + 60, -20, oz - 110), (70, 30, 30), (110, 196, 90), n_sub=1, jit=0.12, cast=False)
    k.rock(863, (ox + 5, -40, oz - 260), (240, 52, 60), (124, 170, 200), n_sub=1, jit=0.06, cast=False)
    # pole: concrete base, white pole, gold ball, cleat + rope
    top = 2.4
    k.frus(8, 1.1, 0.9, 0.6, (ox, top - 0.1, oz), (200, 196, 186))
    k.strut((ox, top, oz), (ox, top + POLE_H, oz), 0.16, (240, 240, 244), n=8, r1=0.11)
    k.add(rock_geo(7, 1, 0.0), trans(ox, top + POLE_H + 0.35, oz) @ scale_m(0.38), GOLD, emit=0.2)
    k.frus(8, 0.2, 0.2, 0.12, (ox, top + POLE_H + 0.02, oz), GOLD)
    k.strut((ox + 0.2, top + 1.6, oz + 0.05), (ox + 0.2, top + POLE_H - 0.3, oz + 0.05), 0.025, (230, 224, 210), n=4)
    k.cbox((0.12, 0.5, 0.12), (ox + 0.2, top + 1.5, oz), STEEL, ch=0.02)
    # tufts + flowers on the hill
    r = rng(870, 1)
    for i in range(30):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(2.0, 15)
        x, z = ox + math.cos(a) * d, oz + math.sin(a) * d * 0.85
        y = max(0.0, -9.0 + 11.5 * math.sqrt(max(0.0, 1 - (d / 26) ** 2 - (0 / 22) ** 2))) + 0.1
        if i % 3 == 0:
            k.add(rock_geo(880 + i % 4, 0, 0.2), trans(x, y + 0.15, z) @ scale_m(0.25), (255, 240, 80) if i % 2 else
                  (255, 255, 255), cast=False)
        else:
            k.add(rock_geo(890 + i % 4, 0, 0.2, (0.5, 1.6, 0.5)), trans(x, y + 0.3, z) @ scale_m(0.3), (70, 170, 60),
                  cast=False)
    items = k.build()
    for i, (x, y, z, s) in enumerate(((-60, 40, -140, 2.2), (50, 55, -170, 2.8), (-10, 70, -200, 2.0),
                                      (90, 35, -120, 1.6))):
        items += SK.cloud((ox + x, y, oz + z), s, seed=40 + i, flat=i % 2 == 1)
    _C['flag'] = items
    return items


def flagpole_items(t=0.0):
    return list(_flag_static())


FLAG = {'origin': FLAG_O, 'pole_base': (FLAG_O[0], 2.4, FLAG_O[2]),
        'pole_top': (FLAG_O[0] + 0.16, 2.4 + POLE_H - 0.2, FLAG_O[2]),   # flag top-left corner (hoist), flies +X
        'flag_size': (6.0, 4.0)}


def flagpole_look(center=None):
    return {'sky': dict(SK.SKY_DAY, glow={'dir': (-0.4, 0.6, -0.7), 'color': (255, 250, 222), 'size': 10.0,
                                          'strength': 0.5}),
            'light': {'dir': (0.4, -0.8, -0.5), 'ambient': 0.64, 'key': 0.5, 'color': (255, 246, 226),
                      'ambient_color': (236, 244, 255)},
            'shadows': {'strength': 0.3, 'radius': 30, 'center': tuple(center or FLAG['pole_base'])},
            'fog': {'color': (176, 222, 255), 'start': 80.0, 'end': 400.0, 'max': 0.45},
            'post': {'bloom': 0.15, 'vignette': 0.1, 'grade': (255, 255, 255), 'saturation': 1.1}}


# ================================================================ cameras
_MH = WAREHOUSE['milo_head']
CAMS = {
    # S05 b1 / generic: down the table from the foot; Milo under the green lamp, the map behind him
    'table_wide': {'pos': (0.0, 8.6, 15.0), 'target': (0.0, 5.0, -10.5), 'fov': 44},
    # S05 b5: Milo at the head, face ~420 px, lamp glow at the top
    'head_close': {'pos': (0.35, 4.55, -5.4), 'target': (0.0, 4.95, -11.2), 'fov': 40},
    # S05 b2-b4: over the right shoulder of the leaning mobster (lean_seat) onto Milo
    'lean_ots': {'pos': (4.7, 5.6, -5.6), 'target': (0.3, 4.2, -11.2), 'fov': 38},
    # S06 b1: the wall map (lit area: OH/PA/NY/Toronto), Milo's head + chair low in frame
    'map': {'pos': (-1.0, 6.6, -3.0), 'target': (-1.2, 8.4, -15.6), 'fov': 50},
    # S06 b2: chug medium (waist up, room above for the bottle)
    'chug': {'pos': (0.4, 4.9, -4.0), 'target': (0.0, 4.6, -11.2), 'fov': 42},
    # S06 b3: pelican swallow - low close, looking up (head back reads)
    'pelican': {'pos': (0.5, 3.4, -6.6), 'target': (0.0, 4.9, -11.2), 'fov': 42},
    # S07 b1: 40 goons stare - from above/behind the head seat down the room
    'goons_wide': {'pos': (0.0, 11.5, -14.6), 'target': (0.0, 2.6, 6.0), 'fov': 60},
    # S07 b2: nervous ECU (brows + mouth)
    'nervous_ecu': ecu_cam((_MH[0], _MH[1] + 0.1, _MH[2]), dist=3.0, fov=30, lift=-0.45),
    # S08 b1: the doors from Milo's side (table leading lines, goon rows)
    'doors_wide': {'pos': (1.6, 7.4, -12.6), 'target': (0.0, 4.4, 20.0), 'fov': 34},
    # S08 b2: extreme close on Milo's RIGHT eye (toon 'r' side = body +x; aim with ecu_cam(toon eye point))
    'right_eye_ecu': ecu_cam((_MH[0] + 0.24, _MH[1] + 0.12, _MH[2] + 0.5), dist=1.5, fov=30, lift=-0.18),
    # S08 b3: final two-shot, biker at 'biker_final' beside/behind Milo, both facing the lens
    'final_two': {'pos': (1.5, 6.0, -1.2), 'target': (1.4, 5.2, -11.2), 'fov': 44},
    # S08 alt: Milo big in the foreground (from his right), the biker at 'biker_in' in the blown doorway
    'final_door': {'pos': (-2.4, 5.0, -16.0), 'target': (0.6, 5.2, 17.5), 'fov': 24},
    # flash-cut mini sets
    'sea': {'pos': (SEA_O[0], 7.0, SEA_O[2] + 2.0), 'target': (SEA_O[0], 6.0, SEA_O[2] - 40.0), 'fov': 42},
    'mayor': {'pos': (OFF_O[0] + 0.4, 5.6, OFF_O[2] + 6.4), 'target': (OFF_O[0], 3.8, OFF_O[2] - 3.0), 'fov': 42},
    'flagpole': {'pos': (FLAG_O[0] - 6.0, 4.0, FLAG_O[2] + 20.0), 'target': (FLAG_O[0] + 2.0, 12.6, FLAG_O[2]),
                 'fov': 46},
}


if __name__ == '__main__':
    import time
    for name, fn in (('warehouse', lambda: warehouse_items(0.5, None, 0.5)), ('sea', sea_items),
                     ('mayor', mayor_items), ('flag', flagpole_items)):
        t0 = time.time()
        a = fn()
        print(name, len(a), f'{time.time() - t0:.2f}s')
