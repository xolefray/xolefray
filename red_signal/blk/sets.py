"""sets.py - set builders. Each function builds into the current scene and returns a handle (Set) with
named objects and small animation methods that are pure functions of their arguments.

Track runs along +Y. Gauge: rails at x = +-RAIL_X. Characters standing ON the track: feet z = TIE_Z.
    rail_line(...)        snowy rail line: rails, ties, ballast, snow banks, endless pines, optional cliff
    signal_post(...)      iron signal post, two round bulbs (red top, green bottom), red light wash; .set(state)
    train(...)            armored locomotive + armored car + caboose (rear deck, railing, sliding door, lock light)
    ridge_town(...)       cliff wall with the track climbing it and warm town lights on the ridge
    caboose_interior()    benches, flickering lamp cone, front bulkhead door, DOOR OVERRIDE switch, rear door
    station(...)          ridge station platform + frosted window with a warm interior behind it
    props: shovel(), shotgun(), switch_stand(loc), milepost(loc, text)
"""
import math
import os
import numpy as np
import bpy
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from . import core as C
from .core import MB, mat, lamp_mat, glow_mat

RAIL_X = 2.2
TIE_Z = 0.65          # top of the ties (feet of anyone standing on the track)
RAIL_TOP = 1.15
SNOW = (220, 230, 246)
SNOW_SH = (176, 190, 216)
GRAVEL = (70, 68, 72)
TIE = (78, 56, 40)
STEEL = (120, 124, 132)
PINE = (14, 30, 26)
PINE2 = (20, 40, 34)
ROCK = (52, 56, 66)
IRON = (40, 42, 46)
WARM = (255, 186, 100)


class Set:
    def __init__(self, name):
        self.name = name
        self.root = C.empty(name)
        self.parts = {}

    def __getattr__(self, k):
        p = self.__dict__.get('parts', {})
        if k in p:
            return p[k]
        raise AttributeError(k)


def _rng(seed):
    return np.random.default_rng(seed)


# ============================================================================= rail line
def track(mb, y0, y1, z=0.0, spacing=2.0, skip=()):
    """Ballast + ties + rails from y0 to y1 into a builder (straight). skip: tie indices left out."""
    L = y1 - y0
    yc = (y0 + y1) / 2
    mb.box((10.0, L, 0.36), (0, yc, z + 0.17), mat(GRAVEL, 0.95))
    mb.box((13.0, L, 0.2), (0, yc, z + 0.05), mat((96, 96, 104), 0.95))
    tm = mat(TIE, 0.9)
    tm2 = mat((66, 48, 36), 0.9)
    n = int(L / spacing)
    for i in range(n):
        if i in skip:
            continue
        y = y0 + spacing * (i + 0.5)
        mb.box((7.4, 0.9, 0.3), (0, y, z + TIE_Z - 0.15), tm if i % 3 else tm2, bev=0.04)
    sm = mat(STEEL, 0.35, metal=0.8)
    for s in (-1, 1):
        mb.box((0.56, L, 0.1), (s * RAIL_X, yc, z + TIE_Z + 0.05), sm)
        mb.box((0.14, L, 0.28), (s * RAIL_X, yc, z + TIE_Z + 0.24), sm)
        mb.box((0.34, L, 0.14), (s * RAIL_X, yc, z + RAIL_TOP - 0.07), mat((170, 174, 182), 0.25, metal=0.9))


def pine(mb, x, y, h, rng, snowy=0.6, z=0.0):
    tr = mat((40, 30, 26), 0.9)
    mb.box((0.7, 0.7, h * 0.25), (x, y, z + h * 0.125), tr)
    tiers = 4
    for k in range(tiers):
        r = h * (0.3 - 0.06 * k)
        hh = h * (0.36 - 0.04 * k)
        zc = z + h * (0.22 + 0.19 * k) + hh / 2
        rot = (0, 0, 45 + rng.uniform(-10, 10))
        mb.cyl(r, hh, (x, y, zc), mat(PINE if k % 2 else PINE2, 0.95), rot=rot, n=4, r2=0.0)
        if rng.random() < snowy:
            mb.cyl(r * 0.55, hh * 0.55, (x, y, zc + hh * 0.24), mat(SNOW_SH, 0.9), rot=rot, n=4, r2=0.0)


def rail_line(y0=-60.0, y1=300.0, pines=True, cliff=None, seed=1, density=1.0, loose_ties=None, banks=True,
              ground=(400, 500)):
    """Snowy lower-woods rail line. cliff: None | 'left' | 'right' (a rock wall 40 out on that side).
    loose_ties=(i0, n): ties i0..i0+n-1 (index from y0, 2 apart) are separate objects in handle.ties
    [(obj_left_half, obj_right_half, y)] so fx.snap_tie can break them."""
    S = Set('rail_line')
    rng = _rng(seed)
    mb = MB()
    sm = mat(SNOW, 0.9)
    mb.box((ground[0], ground[1], 1.0), (0, (y0 + y1) / 2, -0.5), sm)
    skip = set(range(loose_ties[0], loose_ties[0] + loose_ties[1])) if loose_ties else set()
    track(mb, y0, y1, skip=skip)
    if banks:       # lumpy snow banks along both sides of the bed
        for s in (-1, 1):
            y = y0
            while y < y1:
                l = rng.uniform(6, 14)
                mb.box((rng.uniform(3, 5), l, rng.uniform(0.6, 1.5)), (s * rng.uniform(8.5, 10.5), y + l / 2, 0.2),
                       sm if rng.random() < 0.7 else mat(SNOW_SH, 0.9), bev=0.35)
                y += l * 0.8
        for _ in range(int(60 * density)):     # dusting of snow on random ties
            i = int(rng.integers(0, int((y1 - y0) / 2)))
            if i in skip:
                continue
            mb.box((rng.uniform(1, 3), 0.8, 0.08), (rng.uniform(-2.5, 2.5), y0 + 2 * (i + 0.5), TIE_Z + 0.03), sm)
    S.root_mesh = mb.build('rail_ground', S.root)
    if pines:
        pb = MB()
        n_cols = int(8 * density)
        for s in (-1, 1):
            if cliff == ('left' if s < 0 else 'right'):
                continue
            for c in range(n_cols):
                xmin = 17 + c * 7
                y = y0 + rng.uniform(0, 4)
                while y < y1 + 40:
                    x = s * (xmin + rng.uniform(0, 6))
                    h = rng.uniform(14, 24) * (1 + c * 0.05)
                    pine(pb, x, y, h, rng)
                    y += rng.uniform(4.5, 8) / density
        S.parts['pines'] = pb.build('pines', S.root)
    if cliff:
        s = -1 if cliff == 'left' else 1
        cb = MB()
        rm = [mat(ROCK, 0.9), mat((44, 48, 58), 0.9), mat((62, 66, 76), 0.9)]
        y = y0
        while y < y1 + 40:
            l = rng.uniform(10, 22)
            h = rng.uniform(50, 90)
            cb.box((rng.uniform(14, 24), l, h), (s * rng.uniform(32, 40), y + l / 2, h / 2), rm[int(rng.integers(3))],
                   rot=(0, 0, rng.uniform(-6, 6)), bev=0.8)
            for _ in range(3):
                zz = rng.uniform(8, h - 5)
                cb.box((6, l * 0.8, 0.8), (s * 26.5, y + l / 2, zz), sm, bev=0.3)
            y += l * 0.85
        S.parts['cliff'] = cb.build('cliff', S.root)
    S.parts['ties'] = []
    if loose_ties:
        tm = mat(TIE, 0.9)
        for i in sorted(skip):
            y = y0 + 2.0 * (i + 0.5)
            a = C.box('tie%d_a' % i, (3.7, 0.9, 0.3), tm, (-1.85, y, TIE_Z - 0.15), S.root, 0.04)
            b = C.box('tie%d_b' % i, (3.7, 0.9, 0.3), tm, (1.85, y, TIE_Z - 0.15), S.root, 0.04)
            S.parts['ties'].append((a, b, y))
    return S


# ============================================================================= signal post
def signal_post(loc=(5.5, 24.0, 0.0), yaw=0.0, height=11.0):
    """Railway signal facing -Y (yaw rotates). Top bulb red, bottom green. h.set('green'|'red'|'off', k=1)."""
    S = Set('signal')
    S.root.location = loc
    S.root.rotation_euler = (0, 0, math.radians(yaw))
    mb = MB()
    im = mat(IRON, 0.6, metal=0.6)
    mb.box((1.6, 1.6, 0.8), (0, 0, 0.4), mat((110, 110, 116), 0.9), bev=0.1)
    mb.box((0.5, 0.5, height), (0, 0, height / 2), im, bev=0.06)
    for z in np.arange(1.5, height - 1, 0.8):          # ladder rungs on the back
        mb.box((0.7, 0.08, 0.08), (0, 0.5, z), im)
    for s in (-1, 1):
        mb.box((0.08, 0.08, height - 2), (s * 0.36, 0.5, height / 2 - 0.5), im)
    hz = height + 1.6
    mb.box((2.4, 0.3, 4.6), (0, 0, hz), mat((14, 14, 16), 0.7), bev=0.2)       # black target plate
    mb.box((2.5, 0.2, 4.7), (0, 0.06, hz), mat((210, 210, 214), 0.7), bev=0.2)  # white rim behind
    for z in (hz + 1.1, hz - 1.1):
        mb.cyl(0.95, 0.12, (0, -0.2, z), mat((20, 20, 22), 0.6), rot=(90, 0, 0), n=20)
        mb.box((2.0, 1.4, 0.12), (0, -0.85, z + 0.95), mat((14, 14, 16), 0.7), rot=(-12, 0, 0))   # hood
        mb.box((0.12, 1.2, 1.1), (-0.98, -0.8, z + 0.4), mat((14, 14, 16), 0.7))
        mb.box((0.12, 1.2, 1.1), (0.98, -0.8, z + 0.4), mat((14, 14, 16), 0.7))
    mb.box((3.0, 0.3, 0.3), (0, 0, height - 0.5), im)                  # crossarm / platform
    S.parts['post'] = mb.build('signal_post', S.root)
    S.m_red = lamp_mat((255, 30, 20), 0.0, name='sig_red')
    S.m_green = lamp_mat((60, 255, 120), 0.0, name='sig_green')
    for nm, m, z in (('red', S.m_red, hz + 1.1), ('green', S.m_green, hz - 1.1)):
        b = MB().cyl(0.78, 0.2, (0, 0, 0), m, rot=(90, 0, 0), n=24).build('bulb_' + nm, S.root, (0, -0.3, z))
        S.parts['bulb_' + nm] = b
        g = MB().add(C.ico_tmpl(1.0, 2), glow_mat((255, 40, 30) if nm == 'red' else (60, 255, 120), 1.0,
                                                    edge=3.0, name='halo_' + nm),
                     scale=1.6).build('halo_' + nm, S.root, (0, -0.5, z), vcol=True)
        S.parts['halo_' + nm] = g
    S.wash = C.light('sig_wash', 'POINT', (0, -2.5, hz + 1.1), 0.0, (255, 40, 30), radius=1.0, parent=S.root,
                     shadow=True)
    S.wash_g = C.light('sig_wash_g', 'POINT', (0, -2.5, hz - 1.1), 0.0, (60, 255, 120), radius=1.0, parent=S.root,
                       shadow=False)
    S.head_z = hz

    def set_state(state, k=1.0, wash=6000.0):
        r = k if state == 'red' else 0.0
        g = k if state == 'green' else 0.0
        C.set_emit(S.m_red, (255, 40, 24) if r else (70, 8, 8), 30 * r + 0.15)
        C.set_emit(S.m_green, (60, 255, 120) if g else (8, 40, 16), 25 * g + 0.15)
        C.set_glow(S.parts['halo_red'].data.materials[0], 1.2 * r)
        C.set_glow(S.parts['halo_green'].data.materials[0], 0.9 * g)
        S.wash.data.energy = wash * r
        S.wash_g.data.energy = wash * 0.35 * g
    S.set = set_state
    set_state('green')
    return S


# ============================================================================= train
ARMOR = (70, 76, 86)
ARMOR2 = (58, 64, 74)
ARMOR3 = (84, 90, 100)


def _armored_box(mb, L, y0, W=8.0, z0=3.0, Hh=7.0, rng=None, windows=(), win_m=None):
    """Armored car body from y0 to y0+L: plate panels with seams and rivet rows."""
    m1, m2, m3 = mat(ARMOR, 0.5, metal=0.5), mat(ARMOR2, 0.55, metal=0.5), mat(ARMOR3, 0.45, metal=0.6)
    yc = y0 + L / 2
    mb.box((W, L, Hh), (0, yc, z0 + Hh / 2), m1, bev=0.25)
    mb.box((W + 0.6, L + 0.4, 0.5), (0, yc, z0 + Hh + 0.2), m2, bev=0.15)               # roof lip
    mb.box((W + 0.4, L + 0.2, 0.6), (0, yc, z0 + 0.3), m2, bev=0.1)                      # sill
    rv = mat((110, 114, 122), 0.4, metal=0.7)
    npan = max(2, int(L / 4))
    pl = L / npan
    for s in (-1, 1):
        for i in range(npan):
            y = y0 + pl * (i + 0.5)
            mb.box((0.14, pl - 0.3, Hh - 1.6), (s * (W / 2 + 0.07), y, z0 + Hh / 2), m3 if i % 2 else m1, bev=0.05)
            for z in (z0 + 1.0, z0 + Hh - 1.0):
                for k in range(4):
                    mb.box((0.12, 0.16, 0.16), (s * (W / 2 + 0.17), y - pl / 2 + 0.5 + k * (pl - 1) / 3, z), rv)
        for (wy, wz, ww, wh) in windows:
            mb.box((0.2, ww, wh), (s * (W / 2 + 0.12), y0 + wy, z0 + wz), win_m or lamp_mat((255, 196, 120), 1.5))
            mb.box((0.3, ww + 0.4, 0.2), (s * (W / 2 + 0.2), y0 + wy, z0 + wz + wh / 2 + 0.15), m2)


def _bogie(S, mb, yb, name):
    """Two axles; wheels are separate objects (spin)."""
    fm = mat((34, 34, 38), 0.6, metal=0.6)
    mb.box((7.0, 5.0, 1.0), (0, yb, 2.4), fm, bev=0.1)
    wm = mat((30, 30, 34), 0.5, metal=0.7)
    rim = mat((150, 150, 156), 0.35, metal=0.9)
    for dy in (-1.4, 1.4):
        for s in (-1, 1):
            w = MB()
            w.cyl(1.0, 0.4, (0, 0, 0), wm, rot=(0, 90, 0), n=14)
            w.box((0.42, 1.6, 0.3), (0, 0, 0), rim)          # spoke bar so rotation reads
            w.box((0.42, 0.3, 1.6), (0, 0, 0), rim)
            o = w.build('%s_w%d%d' % (name, int(dy > 0), int(s > 0)), S.root, (s * RAIL_X, yb + dy, RAIL_TOP + 1.0))
            o.rotation_mode = 'XYZ'
            S.wheels.append(o)


def train(y=0.0, x=0.0, z=0.0, cars=('caboose', 'car', 'loco'), headlight_len=90.0):
    """Armored train on the track, rear (caboose deck) at y, front (locomotive) toward +Y.
    h.place(y) moves it (wheels spin to match); h.set_door(u) caboose rear sliding door 0 shut..1 open;
    h.set_lock('red'|'green'); h.set_headlights(k); h.set_shutters(u) 0 open..1 shut; h.set_tail(k).
    Points: h.deck_y (rear deck centre, local), h.door_x/door_z. Total length h.length."""
    S = Set('train')
    S.root.location = (x, y, z)
    S.wheels = []
    rng = _rng(7)
    mb = MB()
    yy = 0.0
    S.cars = {}
    for kind in cars:
        if kind == 'caboose':
            L = 16.0
            dk = 3.2
            S.deck_y = yy + dk / 2
            # rear deck
            mb.box((8.4, dk, 0.4), (0, yy + dk / 2, 3.0), mat((50, 50, 56), 0.6, metal=0.5), bev=0.05)
            im = mat(IRON, 0.5, metal=0.7)
            for xx in (-4.0, -2.5, 2.5, 4.0):
                mb.box((0.18, 0.18, 3.0), (xx, yy + 0.15, 4.6), im)
            for s in (-1, 1):
                mb.box((0.18, 0.18, 3.0), (s * 4.0, yy + dk - 0.2, 4.6), im)
                mb.box((0.14, dk, 0.14), (s * 4.0, yy + dk / 2, 6.0), im)
                mb.box((0.14, dk, 0.14), (s * 4.0, yy + dk / 2, 4.6), im)
                for k in range(3):                                         # steps
                    mb.box((1.4, 1.0, 0.12), (s * 3.3, yy + 0.4, 2.6 - k * 0.6), im)
            mb.box((2.6, 0.14, 0.14), (-3.25, yy + 0.15, 6.0), im)
            mb.box((2.6, 0.14, 0.14), (3.25, yy + 0.15, 6.0), im)
            mb.box((2.6, 0.14, 0.14), (-3.25, yy + 0.15, 4.6), im)
            mb.box((2.6, 0.14, 0.14), (3.25, yy + 0.15, 4.6), im)
            yb = yy + dk
            _armored_box(mb, L - dk, yb, rng=rng, windows=((5.0, 4.0, 1.6, 0.8), (9.0, 4.0, 1.6, 0.8)))
            mb.box((4.0, 5.0, 2.2), (0, yb + 6.5, 11.1), mat(ARMOR2, 0.5, metal=0.5), bev=0.2)     # cupola
            mb.box((4.1, 1.2, 0.7), (0, yb + 6.5, 11.4), lamp_mat((255, 190, 110), 1.2))
            # rear wall details: door frame
            mb.box((3.0, 0.3, 5.4), (0, yb - 0.1, 5.8), mat(ARMOR2, 0.5, metal=0.5), bev=0.08)
            S.door_x, S.door_z, S.door_y = 0.0, 5.7, yb - 0.3
            door = MB()
            door.box((2.6, 0.24, 5.0), (0, 0, 0), mat((96, 100, 108), 0.4, metal=0.7), bev=0.06)
            for zz in (-1.6, 0, 1.6):
                door.box((2.4, 0.1, 0.16), (0, -0.16, zz), mat((70, 74, 80), 0.5, metal=0.7))
            door.box((0.2, 0.2, 0.8), (1.0, -0.2, 0), mat((30, 30, 32), 0.5, metal=0.7))
            S.parts['door'] = door.build('caboose_door', S.root, (0, yb - 0.32, 5.7))
            S.m_lock = lamp_mat((255, 30, 20), 8.0, name='lock_light')
            S.parts['lock'] = MB().box((0.6, 0.3, 0.4), (0, 0, 0), S.m_lock, bev=0.08).build(
                'lock_light', S.root, (0, yb - 0.4, 8.9))
            S.lock_l = C.light('lock_glow', 'POINT', (0, yb - 1.2, 8.9), 60.0, (255, 30, 20), parent=S.root,
                               radius=0.2, shadow=False)
            S.m_tail = lamp_mat((255, 20, 10), 10.0, name='tail_light')
            for s in (-1, 1):
                mb.cyl(0.35, 0.3, (s * 3.4, yb - 0.25, 8.6), S.m_tail, rot=(90, 0, 0), n=12)
            S.tail_l = C.light('tail_glow', 'POINT', (0, yy - 2.0, 6.5), 1500.0, (255, 30, 20), parent=S.root,
                               radius=1.5, shadow=False)
            _bogie(S, mb, yb + 3.0, 'cab_a')
            _bogie(S, mb, yb + L - dk - 3.0, 'cab_b')
            S.cars['caboose'] = (yy, yy + L)
        elif kind == 'car':
            L = 20.0
            S.shutters = []
            _armored_box(mb, L, yy, rng=rng)
            sm = mat((90, 96, 106), 0.4, metal=0.7)
            for s in (-1, 1):
                for wy in (5.0, 10.0, 15.0):
                    mb.box((0.2, 2.0, 1.0), (s * 4.12, yy + wy, 6.8), lamp_mat((255, 196, 120), 1.5))
                    sh = MB().box((0.16, 2.4, 1.4), (0, 0, 0), sm, bev=0.04).build(
                        'shutter', S.root, (s * 4.3, yy + wy, 8.2))
                    sh['z_open'] = 8.2
                    S.shutters.append(sh)
            _bogie(S, mb, yy + 4.0, 'car_a')
            _bogie(S, mb, yy + L - 4.0, 'car_b')
            S.cars['car'] = (yy, yy + L)
        elif kind == 'loco':
            L = 26.0
            _armored_box(mb, L - 6, yy, Hh=7.0, rng=rng)
            cab = yy + L - 6
            mb.box((8.0, 6.0, 5.0), (0, cab + 3.0, 5.5), mat(ARMOR, 0.5, metal=0.5), bev=0.25)
            mb.box((8.0, 4.0, 2.0), (0, cab + 2.0, 9.0), mat(ARMOR2, 0.5, metal=0.5), bev=0.2)   # cab top
            for s in (-1, 1):
                mb.box((0.2, 2.2, 0.6), (s * 4.1, cab + 1.8, 9.2), lamp_mat((255, 190, 110), 1.5))
            mb.box((7.0, 0.2, 0.5), (0, cab + 4.05, 9.3), lamp_mat((255, 190, 110), 1.2))
            # armored nose + plow
            mb.box((8.0, 3.0, 4.0), (0, cab + 6.5, 4.6), mat(ARMOR3, 0.45, metal=0.6), rot=(-25, 0, 0), bev=0.2)
            mb.box((8.6, 2.6, 2.2), (0, cab + 7.4, 1.9), mat((150, 40, 30), 0.5, metal=0.4), rot=(35, 0, 0), bev=0.1)
            for k in range(5):
                mb.box((8.6, 0.2, 0.25), (0, cab + 7.0 + k * 0.1, 1.2 + k * 0.4), mat((230, 200, 40), 0.5))
            mb.cyl(0.6, 2.0, (0, cab - 3, 11.0), mat(IRON, 0.5, metal=0.6), n=10)       # exhaust stack
            S.m_head = lamp_mat((255, 250, 235), 40.0, name='headlamp')
            S.cones, S.spots = [], []
            for s in (-1, 1):
                hp = (s * 2.4, cab + 6.0, 7.0)
                mb.cyl(0.7, 0.5, hp, mat((30, 30, 32), 0.5), rot=(90, 0, 0), n=16)
                mb.cyl(0.58, 0.2, (hp[0], hp[1] + 0.3, hp[2]), S.m_head, rot=(90, 0, 0), n=16)
                cone = _light_cone('head_cone', headlight_len, 0.6, headlight_len * 0.16, (255, 246, 226), 0.5)
                cone.parent = S.root
                cone.location = (hp[0], hp[1] + 0.4, hp[2])
                cone.rotation_euler = (math.radians(-90 - 3), 0, 0)
                S.cones.append(cone)
                sp = C.light('head_spot', 'SPOT', (hp[0], hp[1] + 0.5, hp[2]), 60000.0, (255, 246, 226), spot=22,
                             blend=0.5, radius=0.3, parent=S.root, shadow=True)
                sp.rotation_mode = 'XYZ'
                sp.rotation_euler = (math.radians(90 - 3), 0, 0)
                S.spots.append(sp)
            _bogie(S, mb, yy + 5.0, 'loco_a')
            _bogie(S, mb, yy + L - 8.0, 'loco_b')
            S.cars['loco'] = (yy, yy + L)
        yy += L + 1.5
    S.length = yy - 1.5
    S.parts['body'] = mb.build('train_body', S.root)

    def place(y_rear):
        S.root.location.y = y_rear
        for w in S.wheels:
            w.rotation_euler = (-(y_rear - y) / 1.0, 0, 0)

    def set_door(u):
        if 'door' in S.parts:
            S.parts['door'].location.x = S.door_x + 2.8 * max(0.0, min(1.0, u))

    def set_lock(c):
        col = (60, 255, 110) if c == 'green' else (255, 30, 20)
        C.set_emit(S.m_lock, col, 8.0)
        S.lock_l.data.color = C.lin(col)

    def set_headlights(k):
        if hasattr(S, 'm_head'):
            C.set_emit(S.m_head, None, 40.0 * k)
            for c in S.cones:
                C.set_glow(c.data.materials[0], 0.5 * k)
            for sp in S.spots:
                sp.data.energy = 60000.0 * k

    def set_shutters(u):
        for sh in getattr(S, 'shutters', []):
            sh.location.z = sh['z_open'] - 1.4 * max(0.0, min(1.0, u))

    def set_tail(k):
        if hasattr(S, 'm_tail'):
            C.set_emit(S.m_tail, None, 10.0 * k)
            S.tail_l.data.energy = 1500.0 * k
    S.place, S.set_door, S.set_lock, S.set_headlights, S.set_shutters, S.set_tail = (
        place, set_door, set_lock, set_headlights, set_shutters, set_tail)
    return S


def _light_cone(name, length, r0, r1, color, strength):
    """Fake volumetric beam: open cone along -Z from the origin, bright at the apex fading to the end."""
    n = 24
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rings = 6
    V, A, F = [], [], []
    for k in range(rings + 1):
        u = k / rings
        r = r0 + (r1 - r0) * u
        for i in range(n):
            V.append((math.cos(a[i]) * r, math.sin(a[i]) * r, -length * u))
            A.append((1 - u) ** 1.6)
    for k in range(rings):
        for i in range(n):
            F.append((k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i))
    mb = MB()
    m = glow_mat(color, strength, edge=1.5, name=name + '_m')
    mb.add((np.array(V), F), m, alpha=np.array(A))
    o = mb.build(name, vcol=True)
    o.rotation_mode = 'XYZ'
    return o


def light_cone(name, apex, target, r0=0.3, r1=4.0, color=WARM, strength=0.4, parent=None):
    """Public helper: glowing beam from apex toward target (use with a spot light for the actual light)."""
    from mathutils import Vector
    d = Vector(target) - Vector(apex)
    o = _light_cone(name, d.length, r0, r1, color, strength)
    o.parent = parent
    o.location = apex
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = (-d).to_track_quat('Z', 'Y')
    return o


# ============================================================================= ridge town
def ridge_town(loc=(0, 160, 0), width=140.0, height=46.0, seed=3, track_up=True):
    """Cliff wall (front face toward -Y at loc.y) with the rail climbing it diagonally and a lit town on top."""
    S = Set('ridge_town')
    S.root.location = loc
    rng = _rng(seed)
    mb = MB()
    rm = [mat(ROCK, 0.9), mat((44, 48, 58), 0.9), mat((62, 66, 76), 0.9)]
    sm = mat(SNOW, 0.9)
    x = -width / 2
    while x < width / 2:
        w = rng.uniform(8, 16)
        h = height + rng.uniform(-6, 4)
        d = rng.uniform(18, 30)
        mb.box((w, d, h), (x + w / 2, d / 2 + rng.uniform(-2, 2), h / 2), rm[int(rng.integers(3))], bev=0.8)
        for _ in range(2):
            mb.box((w * 0.9, 2.5, 0.8), (x + w / 2, rng.uniform(-1.5, 0), rng.uniform(6, h - 6)), sm, bev=0.3)
        mb.box((w + 1, d, 1.4), (x + w / 2, d / 2, h + 0.4), sm, bev=0.4)
        x += w * 0.92
    mb.box((width + 40, 120, 2), (0, 70, height + 0.2), sm)                     # plateau
    if track_up:                                                                  # ledge + rail climbing the face
        n = 40
        for i in range(n):
            u = i / (n - 1)
            xx = -width * 0.42 + u * width * 0.8
            zz = 2 + u * (height - 4)
            mb.box((3.6, 7.0, 1.0), (xx, -3.6, zz - 0.4), mat((80, 80, 88), 0.9), rot=(0, -math.degrees(math.atan2(height - 4, width * 0.8)), 0))
            mb.box((1.0, 5.0, 0.3), (xx, -3.6, zz + 0.2), mat(TIE, 0.9))
        S.track_from = (-width * 0.42, -3.6, 2)
        S.track_to = (width * 0.38, -3.6, height - 2)
    # town
    wm = [lamp_mat((255, 190, 110), 3.0), lamp_mat((255, 214, 150), 2.2), lamp_mat((255, 160, 80), 3.5)]
    walls = [mat((120, 70, 50), 0.8), mat((90, 90, 100), 0.8), mat((140, 120, 90), 0.8), mat((70, 60, 80), 0.8)]
    for i in range(int(width / 5)):
        xx = -width / 2 + 4 + i * 5 + rng.uniform(-1, 1)
        yy = rng.uniform(4, 30)
        w, d, h = rng.uniform(3, 5), rng.uniform(3, 5), rng.uniform(3, 7)
        zb = height + 1
        mb.box((w, d, h), (xx, yy, zb + h / 2), walls[int(rng.integers(4))], bev=0.1)
        mb.box((w + 0.8, d + 0.8, 0.9), (xx, yy, zb + h + 0.3), sm, bev=0.3)
        for k in range(int(rng.integers(1, 4))):
            mb.box((0.7, 0.2, 0.9), (xx - w / 2 + 0.8 + k * 1.2, yy - d / 2 - 0.05, zb + h * 0.55), wm[int(rng.integers(3))])
    for i in range(10):                                                        # ridge floodlights / street lamps
        xx = -width / 2 + 8 + i * width / 10
        mb.box((0.3, 0.3, 6), (xx, 2, height + 4), mat(IRON, 0.6))
        mb.box((1.2, 0.6, 0.5), (xx, 1.8, height + 7), lamp_mat((255, 220, 160), 12.0))
    S.parts['mass'] = mb.build('ridge', S.root)
    S.glow = C.light('town_glow', 'AREA', (0, 10, height + 14), 30000.0, (255, 180, 110), parent=S.root, shadow=False)
    S.glow.data.size = width * 0.6
    S.glow.rotation_mode = 'XYZ'
    S.glow.rotation_euler = (math.radians(180), 0, 0)
    S.height = height
    return S


# ============================================================================= caboose interior
def _label(text, w=512, h=160, bg=(250, 210, 30), fg=(20, 20, 20), border=True):
    im = Image.new('RGBA', (w, h), bg + (255,))
    d = ImageDraw.Draw(im)
    if border:      # hazard stripes border
        for i in range(-h, w + h, 40):
            d.polygon([(i, 0), (i + 20, 0), (i + 20 - h, h), (i - h, h)], fill=(20, 20, 20, 255))
        d.rectangle([14, 14, w - 15, h - 15], fill=bg + (255,))
    f = None
    _here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for p in (os.path.join(_here, 'fonts', 'DejaVuSans-Bold.ttf'),
              '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
              os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'arialbd.ttf')):
        try:
            f = ImageFont.truetype(p, int(h * 0.36))
            break
        except Exception:
            pass
    if f is None:
        f = ImageFont.load_default()
    tw = d.textbbox((0, 0), text, font=f)
    d.text(((w - (tw[2] - tw[0])) / 2, (h - (tw[3] - tw[1])) / 2 - tw[1]), text, fill=fg + (255,), font=f)
    return im


def _frost(w=256, h=256, seed=0, center=0.12, warm=False):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w]
    ex = np.minimum(np.minimum(xx, w - 1 - xx) / w, np.minimum(yy, h - 1 - yy) / h)
    edge = np.clip(1 - ex / 0.28, 0, 1) ** 1.5
    n = rng.random((h // 8, w // 8))
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)) / 255.0
    fine = rng.random((h, w)) * 0.25
    a = np.clip(center + edge * (0.55 + 0.5 * n) + fine * edge, 0, 0.92)
    col = np.array((236, 242, 255) if not warm else (255, 240, 220), float)
    rgba = np.dstack([np.broadcast_to(col, (h, w, 3)), a[..., None] * 255]).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA').filter(ImageFilter.GaussianBlur(0.8))


def frost_mat(name, seed=0, center=0.12, emit=0.15):
    img = C.pil_to_image(_frost(seed=seed, center=center), name + '_img')
    m = C.image_mat(img, name, emit=emit, alpha=True, rough=0.2)
    return m


def flicker(t, base=1.0, depth=0.7, seed=0):
    """Deterministic lamp flicker 0..base: mostly steady with short dips and stutters."""
    k = int(t * 24)
    h = ((k * 2654435761 + seed * 97) % 1000) / 1000.0
    h2 = (((k // 6) * 40503 + seed * 31) % 1000) / 1000.0
    v = base
    if h2 > 0.8:
        v *= 1 - depth * (0.5 + 0.5 * h)
    elif h > 0.93:
        v *= 1 - depth
    return v * (0.97 + 0.03 * math.sin(t * 50))


def caboose_interior(length=18.0, width=8.0, height=8.0):
    """Interior along Y: rear steel door at y=-length/2 (lock light above), front bulkhead at +length/2.
    Floor z=0. Benches along both walls (seat top z=1.9, seat centre x=+-(width/2-1.1)).
    h.set_lamp(t) (flicker, returns k), h.set_bulkhead(u), h.set_override(u_pressed), h.set_lock(c).
    h.switch_pos = world-ish point of the DOOR OVERRIDE switch (local)."""
    S = Set('caboose_in')
    mb = MB()
    L, W, Hh = length, width, height
    wall = mat((78, 74, 68), 0.6, metal=0.4)
    wall2 = mat((66, 62, 58), 0.6, metal=0.4)
    rv = mat((110, 104, 96), 0.4, metal=0.6)
    fl = [mat((92, 66, 44), 0.85), mat((80, 56, 38), 0.85)]
    for i in range(8):                                                  # plank floor
        mb.box((W / 8, L, 0.3), (-W / 2 + W / 16 + i * W / 8, 0, -0.15), fl[i % 2])
    mb.box((W, L, 0.3), (0, 0, Hh + 0.15), mat((52, 50, 48), 0.7))
    for s in (-1, 1):
        mb.box((0.3, L, Hh), (s * (W / 2 + 0.15), 0, Hh / 2), wall)
        for k in range(int(L / 3)):                                      # plate seams + rivets
            y = -L / 2 + 1.5 + k * 3
            mb.box((0.1, 0.1, Hh), (s * W / 2, y + 1.5, Hh / 2), wall2)
            for z in np.arange(0.6, Hh, 1.2):
                mb.box((0.1, 0.12, 0.12), (s * (W / 2 - 0.02), y + 1.3, z), rv)
        for wy in (-4.0, 0.5, 5.0):                                       # frosted windows (night outside)
            mb.box((0.12, 1.8, 1.2), (s * (W / 2 - 0.05), wy, 5.6), lamp_mat((60, 80, 120), 0.5))
            mb.box((0.2, 2.1, 0.15), (s * (W / 2 - 0.1), wy, 6.25), wall2)
            mb.box((0.2, 2.1, 0.15), (s * (W / 2 - 0.1), wy, 4.95), wall2)
        # benches
        bm = mat((118, 82, 50), 0.8)
        bx = s * (W / 2 - 1.1)
        mb.box((2.0, L - 5, 0.35), (bx, -0.5, 1.75), bm, bev=0.05)
        mb.box((0.3, L - 5, 1.8), (s * (W / 2 - 0.2), -0.5, 3.0), bm, bev=0.05)
        for y in np.linspace(-L / 2 + 3, L / 2 - 4, 4):
            mb.box((1.6, 0.3, 1.6), (bx, y, 0.8), mat((60, 44, 30), 0.8))
    # end walls with openings
    for s, dw in ((-1, 3.0), (1, 3.4)):
        y = s * (L / 2 + 0.15)
        side = (W - dw) / 2
        mb.box((side, 0.3, Hh), (-(dw / 2 + side / 2), y, Hh / 2), wall)
        mb.box((side, 0.3, Hh), ((dw / 2 + side / 2), y, Hh / 2), wall)
        mb.box((dw, 0.3, Hh - 5.6), (0, y, 5.6 + (Hh - 5.6) / 2), wall)
    # behind the openings: dark rooms so the doorways read black
    mb.box((W, 3, Hh), (0, L / 2 + 2.0, Hh / 2), mat((10, 10, 12), 1.0))
    mb.box((W, 3, Hh), (0, -L / 2 - 2.0, Hh / 2), mat((10, 10, 12), 1.0))
    # lamp fixture
    S.lamp_pos = (0, 1.0, Hh - 1.3)
    mb.box((0.2, 0.2, 1.0), (0, 1.0, Hh - 0.5), mat(IRON, 0.5, metal=0.6))
    mb.cyl(1.0, 0.4, (0, 1.0, Hh - 1.0), mat((40, 40, 36), 0.5, metal=0.6), n=12, r2=0.5)
    for a in range(4):
        aa = math.radians(45 + a * 90)
        mb.box((0.06, 0.06, 0.7), (math.cos(aa) * 0.45, 1.0 + math.sin(aa) * 0.45, Hh - 1.55), mat(IRON))
    S.m_bulb = lamp_mat((255, 210, 110), 20.0, name='cab_bulb')
    S.parts['bulb'] = MB().add(C.ico_tmpl(0.35, 1), S.m_bulb).build('cab_bulb', S.root, (0, 1.0, Hh - 1.4))
    S.cone = light_cone('lamp_cone', (0, 1.0, Hh - 1.4), (0, 1.0, 0.0), 0.4, 3.6, (255, 200, 110), 0.25, S.root)
    S.spot = C.light('cab_lamp', 'SPOT', (0, 1.0, Hh - 1.5), 2500.0, (255, 196, 110), target=(0, 1.0, 0), spot=95,
                     blend=0.6, radius=0.25, parent=S.root, shadow=True)
    S.fill = C.light('cab_fill', 'POINT', (0, -4, Hh - 1.5), 120.0, (255, 190, 120), radius=1.0, parent=S.root,
                     shadow=False)
    # rear door (Noah's side) + lock light
    d = MB().box((2.9, 0.25, 5.5), (0, 0, 0), mat((96, 100, 108), 0.4, metal=0.7), bev=0.06)
    d.box((0.3, 0.3, 1.2), (1.0, 0.2, 0), mat((30, 30, 32), 0.5, metal=0.7))
    d.box((1.4, 0.3, 0.25), (0.5, 0.2, 0.4), mat((140, 140, 146), 0.3, metal=0.9))        # bolt
    S.parts['rear_door'] = d.build('rear_door', S.root, (0, -L / 2 - 0.05, 2.75))
    S.m_lock = lamp_mat((255, 30, 20), 8.0, name='in_lock')
    S.parts['lock'] = MB().box((0.6, 0.3, 0.4), (0, 0, 0), S.m_lock, bev=0.08).build(
        'in_lock', S.root, (0, -L / 2 + 0.1, 6.2))
    S.lock_l = C.light('in_lock_glow', 'POINT', (0, -L / 2 + 0.8, 6.2), 25.0, (255, 30, 20), parent=S.root, shadow=False)
    # front bulkhead sliding door
    b = MB().box((3.5, 0.3, 5.6), (0, 0, 0), mat((88, 92, 98), 0.45, metal=0.7), bev=0.06)
    b.box((0.8, 0.12, 0.5), (0, -0.2, 1.4), lamp_mat((40, 40, 50), 0.4))
    S.parts['bulkhead'] = b.build('bulkhead', S.root, (0, L / 2 + 0.05, 2.8))
    # DOOR OVERRIDE switch on the right wall near the front
    sx, sy, sz = W / 2 - 0.2, L / 2 - 2.0, 4.4
    lab = C.image_mat(C.pil_to_image(_label('DOOR OVERRIDE'), 'override_lbl'), 'override_lbl_m', emit=0.4)
    C.textured_quad('override_label', 1.6, 0.5, lab, S.root, (sx - 0.02, sy, sz + 1.1), rot=(0, 0, 90))
    mb.box((0.2, 1.2, 1.6), (sx, sy, sz), mat((40, 40, 44), 0.5, metal=0.5), bev=0.05)
    S.m_switch = lamp_mat((255, 30, 20), 6.0, name='override_glow')
    sw = MB().box((0.5, 0.5, 0.5), (0, 0, 0), S.m_switch, bev=0.08)
    S.parts['switch'] = sw.build('override_switch', S.root, (sx - 0.3, sy, sz))
    S.sw_light = C.light('override_light', 'POINT', (sx - 1.0, sy, sz), 40.0, (255, 30, 20), parent=S.root, shadow=False)
    S.switch_pos = (sx - 0.4, sy, sz)
    S.parts['shell'] = mb.build('caboose_shell', S.root)

    def set_lamp(t, on=1.0, seed=0):
        k = flicker(t, on, seed=seed)
        C.set_emit(S.m_bulb, None, 20.0 * k + 0.2)
        C.set_glow(S.cone.data.materials[0], 0.25 * k)
        S.spot.data.energy = 2500.0 * k
        S.fill.data.energy = 120.0 * (0.3 + 0.7 * k)
        return k

    def set_bulkhead(u):
        S.parts['bulkhead'].location.x = 3.6 * max(0.0, min(1.0, u))

    def set_override(u):
        S.parts['switch'].location.x = sx - 0.3 + 0.15 * u
        C.set_emit(S.m_switch, None, 6.0 + 20.0 * u)
        S.sw_light.data.energy = 40.0 + 200.0 * u

    def set_lock(c):
        col = (60, 255, 110) if c == 'green' else (255, 30, 20)
        C.set_emit(S.m_lock, col, 8.0)
        S.lock_l.data.color = C.lin(col)
    S.set_lamp, S.set_bulkhead, S.set_override, S.set_lock = set_lamp, set_bulkhead, set_override, set_lock
    return S


# ============================================================================= ridge station
def station(loc=(0, 0, 0), seed=5):
    """Platform (top z=1.0, edge at y=-4) in front of a station wall at y=WALL_Y=4 with a big frosted window
    (centre x=0, z=4.2, 6x4). Warm room behind (y 4.4..14). Characters inside stand at y~5 facing -Y; hands on
    the glass at y=4.2. h.glass_y, h.window_c, h.floor_in (interior floor z=1.0)."""
    S = Set('station')
    S.root.location = loc
    rng = _rng(seed)
    mb = MB()
    con = mat((120, 120, 126), 0.9)
    mb.box((60, 10, 1.0), (0, -1, 0.5), con, bev=0.05)
    mb.box((60, 0.5, 0.05), (0, -5.6, 1.02), mat((240, 200, 30), 0.6))         # safety line
    for _ in range(14):
        mb.box((rng.uniform(1, 4), rng.uniform(1, 3), 0.15), (rng.uniform(-28, 28), rng.uniform(-5, 3), 1.05),
               mat(SNOW, 0.9), bev=0.06)
    wall = mat((116, 58, 40), 0.85)
    trim = mat((232, 226, 210), 0.7)
    WY = 4.0
    # wall with window hole (x -3..3, z 2.2..6.2)
    mb.box((27, 0.6, 10), (-16.5, WY + 0.3, 6), wall)
    mb.box((27, 0.6, 10), (16.5, WY + 0.3, 6), wall)
    mb.box((6, 0.6, 1.2), (0, WY + 0.3, 1.6), wall)
    mb.box((6, 0.6, 4.8), (0, WY + 0.3, 8.6), wall)
    for z in np.arange(1.5, 11, 0.6):                                       # siding lines (not over the window)
        if 2.0 < z < 6.4:
            for sx in (-1, 1):
                mb.box((26.6, 0.05, 0.06), (sx * 16.7, WY - 0.02, z), mat((96, 46, 32), 0.9))
        else:
            mb.box((60, 0.05, 0.06), (0, WY - 0.02, z), mat((96, 46, 32), 0.9))
    for (sx, sz, w, h) in ((0, 2.1, 6.6, 0.35), (0, 6.3, 6.6, 0.35), (-3.15, 4.2, 0.35, 4.4), (3.15, 4.2, 0.35, 4.4),
                           (0, 4.2, 0.18, 4.0), (0, 4.2, 6.0, 0.16)):
        mb.box((w, 0.5, h), (sx, WY - 0.1, sz), trim, bev=0.04)
    mb.box((62, 4, 0.6), (0, WY + 1.2, 11.2), mat((50, 44, 46), 0.8), rot=(-12, 0, 0))   # roof eave
    mb.box((62, 4.2, 0.4), (0, WY + 1.2, 11.6), mat(SNOW, 0.9), rot=(-12, 0, 0))
    for i in range(40):                                                     # icicles
        mb.cyl(0.12, rng.uniform(0.5, 1.6), (-28 + i * 1.4 + rng.uniform(-0.3, 0.3), WY - 0.7, 10.4), mat((200, 220, 250), 0.2),
               rot=(180, 0, 0), n=4, r2=0.0)
    sign = C.image_mat(C.pil_to_image(_label('RIDGE STATION', 640, 120, (30, 40, 60), (240, 230, 200), False),
                                      'station_sign'), 'station_sign_m', emit=0.6)
    C.textured_quad('station_sign', 6.4, 1.2, sign, S.root, (0, WY - 0.42, 7.8))
    # interior
    inner = mat((214, 170, 96), 0.8)
    mb.box((16, 0.4, 10), (0, 14.2, 5), inner)
    mb.box((0.4, 10, 10), (-8, 9.2, 5), inner)
    mb.box((0.4, 10, 10), (8, 9.2, 5), inner)
    mb.box((16, 10, 0.4), (0, 9.2, 1.0 - 0.2), mat((110, 70, 44), 0.8))
    mb.box((16, 10, 0.4), (0, 9.2, 10.2), mat((180, 140, 90), 0.8))
    mb.box((6, 1.6, 1.2), (-3, 12.6, 1.6), mat((110, 70, 40), 0.8), bev=0.05)       # bench
    mb.box((3, 0.2, 2), (4, 13.9, 6), mat((60, 90, 70), 0.8))                        # notice board
    mb.box((0.3, 0.3, 1.5), (0, 9, 9.3), mat(IRON))
    mb.cyl(0.9, 0.5, (0, 9, 8.4), mat((40, 30, 20), 0.6), n=10, r2=0.4)
    mb.add(C.ico_tmpl(0.4, 1), lamp_mat((255, 200, 120), 15.0), (0, 9, 8.1))
    S.parts['room'] = mb.build('station', S.root)
    S.in_light = C.light('station_in', 'POINT', (0, 8.5, 7.5), 1800.0, (255, 190, 110), radius=1.0, parent=S.root)
    S.in_fill = C.light('station_fill', 'POINT', (0, 6, 4), 400.0, (255, 200, 130), radius=2.0, parent=S.root, shadow=False)
    S.out_lamps = []
    for x in (-12, 12):                                                      # platform lamp posts
        p = MB().box((0.3, 0.3, 7), (0, 0, 3.5), mat(IRON, 0.6)).box((1.0, 1.0, 0.6), (0, 0, 7.2), mat(IRON, 0.6))
        p.box((0.8, 0.8, 0.5), (0, 0, 6.8), lamp_mat((255, 214, 150), 10.0))
        p.build('lamp_post', S.root, (x, -3.5, 1.0))
        S.out_lamps.append(C.light('plat_lamp', 'POINT', (x, -3.5, 7.4), 800.0, (255, 200, 130), radius=0.5,
                                   parent=S.root, shadow=False))
    S.glass = C.textured_quad('station_glass', 6.0, 4.0, frost_mat('station_frost', seed, 0.1, 0.25), S.root,
                              (0, WY + 0.2, 4.2))
    S.glass_y = WY + 0.2
    S.window_c = (0, WY + 0.2, 4.2)
    S.floor_in = 1.0
    return S


# ============================================================================= props
def shovel(name='shovel'):
    """Shovel along -Z (shaft from the grip at the origin), blade at the far end. Hold with Avatar.hold(o, 'r')."""
    mb = MB()
    mb.box((0.18, 0.18, 4.0), (0, 0, -1.6), mat((120, 84, 50), 0.8))
    mb.box((0.7, 0.18, 0.18), (0, 0, 0.4), mat((40, 40, 40), 0.6))
    mb.box((1.1, 0.12, 1.3), (0, -0.1, -4.1), mat((150, 154, 160), 0.35, metal=0.8), bev=0.04)
    return mb.build(name)


def shotgun(name='shotgun'):
    """Blocky double-barrel; barrel along -Z from the grip (point the arm forward to aim it)."""
    mb = MB()
    mb.box((0.36, 0.5, 1.4), (0, 0.1, 0.3), mat((100, 64, 36), 0.7), bev=0.06)       # stock
    mb.box((0.36, 0.4, 0.8), (0, 0, -0.5), mat((40, 40, 44), 0.4, metal=0.8))
    for x in (-0.1, 0.1):
        mb.cyl(0.12, 3.0, (x, 0, -2.3), mat((30, 30, 34), 0.35, metal=0.9), n=8)
    mb.box((0.3, 0.3, 1.2), (0, 0.12, -1.6), mat((100, 64, 36), 0.7), bev=0.05)       # fore-end
    return mb.build(name)


def switch_stand(loc=(5.0, 10.0, 0.0), name='switch'):
    """Track switch stand with a lever (h.lever rotates about X)."""
    S = Set(name)
    S.root.location = loc
    mb = MB().box((1.2, 1.2, 1.0), (0, 0, 0.5), mat(IRON, 0.6)).box((0.4, 0.4, 2.0), (0, 0, 2.0), mat(IRON, 0.6))
    mb.box((0.9, 0.12, 0.9), (0, 0, 3.4), mat((220, 30, 30), 0.6))
    mb.box((1.6, 1.4, 0.3), (0, 0, 1.05), mat(SNOW_SH, 0.6), bev=0.1)             # ice crust
    S.parts['base'] = mb.build(name + '_base', S.root)
    lv = MB().box((0.22, 0.22, 2.6), (0, 0, 1.2), mat((60, 60, 64), 0.5, metal=0.6))
    lv.box((0.4, 0.4, 0.4), (0, 0, 2.5), mat((220, 200, 40), 0.6))
    S.parts['lever'] = lv.build(name + '_lever', S.root, (0, 0, 1.2))
    S.parts['lever'].rotation_mode = 'XYZ'
    S.parts['lever'].rotation_euler = (math.radians(30), 0, 0)
    return S


def milepost(loc=(5.0, 40.0, 0.0), text='1', name='milepost'):
    mb = MB().box((0.5, 0.5, 4.0), (0, 0, 2.0), mat((230, 230, 230), 0.8))
    lbl = C.image_mat(C.pil_to_image(_label(text, 160, 160, (240, 240, 240), (20, 20, 20), False), name + '_lbl'),
                      name + '_lbl_m', emit=0.2)
    o = mb.build(name, None, loc)
    C.textured_quad(name + '_face', 0.48, 0.48, lbl, o, (0, -0.27, 3.4))
    return o
