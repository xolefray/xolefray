"""set_safehouse.py - CHOKE film S06-S08: the federal INTERROGATION ROOM + the OHIO BASEMENT safehouse.
Low-poly, flat-shaded faceted geometry merged per colour (set_court.Kit), saturated toy palette, dim but readable.

CONTRACT
    interro_items(t=0.0, cam=None) -> [items]   interrogation room (origin).  cam is accepted for symmetry (unused).
    interro_look(face='milo', center=None, radius=12) -> look.  face='milo' keys faces looking +Z (Milo),
            face='fed' keys faces looking -Z (the fed / reverse shots).  Cool blue-white lamp, low bloom.
    basement_items(t=0.0, cam=None, chair_tip=None, drip=True) -> [items]  Ohio basement (origin BO = (800,0,0)).
            Bulb sways gently with t.  chair_tip = None -> Milo's wooden chair upright; 0..1 -> chair tips over
            backward about its back legs (1 = flat on the floor).  drip=True adds faucet_drip(t).
    chair_items(k=0.0) -> [items]   the basement wooden chair alone (already in basement_items).
    chair_seat_matrix(k=0.0) -> 4x4 world pose of the (tipping) seat point;  bulb_point(t) -> swaying bulb xyz.
    faucet_drip(t) -> [items]       droplets falling from the faucet tip into the basin (period 0.9 s) + tiny splash.
    basement_look(face='milo', center=None, radius=12) -> look (warm bulb, grey concrete; face='handler' when the
            subject faces -Z).
LANDMARKS  INTERRO / BASE dicts (world coords), CAMS (names at the end of the file).
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m
import set_launch as SL
import set_court as SC

Kit, text_img, rng, mix, sh, cl, ss, tex, c4, font = (SC.Kit, SC.text_img, SC.rng, SC.mix, SC.sh, SC.cl, SC.ss,
                                                      SC.tex, SC.c4, SC.font)
cbox_geo, frus_geo, rock_geo, sprite, _mi = SL.cbox_geo, SL.frus_geo, SL.rock_geo, SL.sprite, SL._mi
I4 = np.eye(4)
_C = {}

# ================================================================ palette
WALL_I = (104, 128, 162)
WALL_ID = (74, 92, 124)
FLOOR_I = (62, 72, 92)
STEEL_T = (150, 162, 182)
STEEL_TD = (100, 110, 130)
STEEL_DD = (60, 66, 80)
MIRROR = (20, 26, 40)
SHADE = (32, 120, 132)
DOOR_C = (62, 112, 140)
COOL = (210, 236, 255)
BULB = (255, 238, 180)
INK = (30, 30, 38)

CONC = (150, 148, 142)
CONC_D = (112, 110, 106)
FLOOR_B = (118, 114, 108)
WOOD = (170, 104, 54)
WOOD_D = (118, 70, 36)
CARD = (200, 150, 92)
CARD_D = (160, 112, 64)
RUST = (176, 86, 40)
RUST_D = (120, 56, 30)
PIPE = (96, 104, 112)
COPPER = (196, 110, 60)
PORC = (226, 220, 206)
CHROME = (206, 214, 222)
WARM = (255, 200, 120)


def _rot_to(a, b):
    return math.degrees(math.atan2(b[0] - a[0], b[2] - a[2]))


def _quad(size, M, img, key, **kw):
    it = {'kind': 'quad', 'size': (float(size[0]), float(size[1])), 'img': img, 'tex_key': key,
          'm': np.asarray(M, float), 'cast': False}
    it.update(kw)
    return it


def _radial_img(key, col, power=1.6):
    def f():
        n = 128
        y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]
        al = np.clip(1 - np.sqrt(x * x + y * y), 0, 1) ** power
        a = np.zeros((n, n, 4), np.uint8)
        a[..., 0], a[..., 1], a[..., 2] = col
        a[..., 3] = (al * 255).astype(np.uint8)
        return Image.fromarray(a, 'RGBA')
    return tex(('shrad', key), f)


def _streak_img():
    def f():
        W, H = 64, 256
        a = np.zeros((H, W, 4), np.uint8)
        x = np.abs(np.linspace(-1, 1, W))[None, :]
        y = np.linspace(-1, 1, H)[:, None]
        al = np.clip(1 - x ** 2, 0, 1) * np.clip(1 - np.abs(y) ** 4, 0, 1)
        a[..., :3] = 255
        a[..., 3] = (al * 255).astype(np.uint8)
        return Image.fromarray(a, 'RGBA')
    return tex('shstreak', f)


def _wrap(items, M):
    """re-pose prebuilt items by M (left-multiplied)."""
    out = []
    for it in items:
        it = dict(it)
        if 'm' in it:
            it['m'] = M @ np.asarray(it['m'], float)
        elif 'pos' in it:
            p = M @ np.array(list(it['pos']) + [1.0])
            it['pos'] = tuple(float(v) for v in p[:3])
        out.append(it)
    return out


# ================================================================ INTERROGATION ROOM (origin)
IX0, IX1, IZ0, IZ1, ICEIL = -7.0, 7.0, -6.0, 9.0, 9.5
ITOP = 2.55
TW, TD = 2.7, 1.55            # table half sizes (x, z)
I_SEAT_Y = 1.75
I_MILO = (0.0, 0.0, -3.0)
I_FED = (0.55, 0.0, 2.45)
I_LAMP = (0.0, 7.3, -0.35)    # shade bottom
MIR = (-1.6, 4.9, IZ0)        # mirror centre on the back wall
MIR_W, MIR_H = 7.6, 4.4
DOOR_X, DOOR_W, DOOR_H = 4.85, 2.5, 6.4


def _wall_img(w, h, key, base, dark, panel=2.4, ppu=40):
    def f():
        W, H = int(w * ppu), int(h * ppu)
        im = Image.new('RGBA', (W, H), c4(base))
        d = ImageDraw.Draw(im)
        r = rng(77, int(w * 10), int(h * 10))
        n = max(1, int(round(w / panel)))
        pw = W / n
        for i in range(n):
            col = mix(base, dark, r.uniform(0.0, 0.18))
            d.rectangle((i * pw + 2, 0, (i + 1) * pw - 2, H), fill=c4(col))
            d.line((i * pw, 0, i * pw, H), fill=c4(sh(base, 0.72)), width=4)
        a = np.asarray(im).astype(float)
        yy = np.linspace(0, 1, H)[:, None, None]
        a[..., :3] *= (0.78 + 0.3 * np.sin(np.pi * np.clip(yy * 1.1, 0, 1)) ** 0.6)
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    return tex(('shwall', key), f)


def _tile_img(w, d_, key, a, b, ppu=32, tile=1.5):
    def f():
        W, H = int(w * ppu), int(d_ * ppu)
        im = Image.new('RGBA', (W, H), c4(a))
        d = ImageDraw.Draw(im)
        ts = tile * ppu
        r = rng(78, len(key))
        for i in range(int(W / ts) + 1):
            for j in range(int(H / ts) + 1):
                col = a if (i + j) % 2 else b
                col = mix(col, sh(col, 0.85), r.uniform(0, 1))
                d.rectangle((i * ts + 1, j * ts + 1, (i + 1) * ts - 2, (j + 1) * ts - 2), fill=c4(col))
        return im
    return tex(('shtile', key), f)


def _metal_chair(k, pos, yaw, M0=None):
    M = (I4 if M0 is None else M0) @ trans(*pos) @ rot_y(yaw)
    s = I_SEAT_Y
    k.cbox((1.45, 0.14, 1.35), (0, s - 0.07, 0.05), STEEL_TD, ch=0.04, M=M)
    k.cbox((1.3, 0.06, 1.2), (0, s + 0.02, 0.05), STEEL_T, ch=0.02, M=M)
    k.cbox((1.4, 0.9, 0.12), (0, s + 1.55, -0.62), STEEL_T, ch=0.04, M=M)
    for sx in (-1, 1):
        k.strut((sx * 0.62, s, -0.62), (sx * 0.62, s + 2.0, -0.66), 0.06, STEEL_DD, n=5, M=M)
        for sz in (-1, 1):
            k.strut((sx * 0.6, 0.0, 0.05 + sz * 0.62), (sx * 0.58, s - 0.1, 0.05 + sz * 0.55), 0.06, STEEL_DD, n=5,
                    M=M)
        k.strut((sx * 0.6, 0.35, -0.55), (sx * 0.6, 0.35, 0.65), 0.04, STEEL_DD, n=4, M=M)


def _interro_static():
    if 'interro' in _C:
        return _C['interro']
    k = Kit('shinterro')
    out = []
    W, D = IX1 - IX0, IZ1 - IZ0
    zc = (IZ0 + IZ1) / 2
    k.item({'kind': 'box', 'size': (W, 0.2, D), 'color': FLOOR_I, 'bevel': False, 'm': trans(0, -0.1, zc),
            'tex': {'top': _tile_img(W, D, 'ifloor', FLOOR_I, (78, 90, 112))}, 'tex_key': 'shifloor', 'cast': False})
    walls = [((W, ICEIL), trans(0, ICEIL / 2, IZ0), 'back'),
             ((D, ICEIL), trans(IX0, ICEIL / 2, zc) @ rot_y(90), 'left'),
             ((D, ICEIL), trans(IX1, ICEIL / 2, zc) @ rot_y(-90), 'right'),
             ((W, ICEIL), trans(0, ICEIL / 2, IZ1) @ rot_y(180), 'front')]
    for sz, M, key in walls:
        k.quad(sz, M @ trans(0, 0, 0.01), _wall_img(sz[0], sz[1], key, WALL_I, WALL_ID), ('shwall', key))
        k.add(cbox_geo(sz[0], ICEIL, 0.3), M @ trans(0, 0, -0.16), WALL_ID, cast=False)
        k.add(cbox_geo(sz[0], 0.7, 0.16), M @ trans(0, 0.35 - ICEIL / 2, 0.08), (50, 60, 80), cast=False)  # base
        k.add(cbox_geo(sz[0], 0.18, 0.14), M @ trans(0, 3.2 - ICEIL / 2, 0.07), STEEL_TD, cast=False)    # rail
    # ceiling + acoustic tile grid + vent
    k.cbox((W, 0.3, D), (0, ICEIL + 0.15, zc), (58, 66, 84), ch=0.04, cast=False)
    for x in np.arange(IX0 + 2.0, IX1, 2.0):
        k.cbox((0.08, 0.06, D), (x, ICEIL - 0.03, zc), (40, 46, 60), ch=0.01, cast=False)
    for z in np.arange(IZ0 + 2.0, IZ1, 2.0):
        k.cbox((W, 0.06, 0.08), (0, ICEIL - 0.03, z), (40, 46, 60), ch=0.01, cast=False)
    k.cbox((1.6, 0.1, 1.0), (4.2, ICEIL - 0.06, 4.0), STEEL_TD, ch=0.02, cast=False)
    for i in range(5):
        k.cbox((1.4, 0.04, 0.06), (4.2, ICEIL - 0.12, 3.62 + i * 0.19), STEEL_DD, ch=0.01, cast=False)
    # ONE-WAY MIRROR on the back wall (behind Milo): steel frame, dark glass, sheen streaks, faint lamp reflection
    mx, my, mz = MIR
    k.cbox((MIR_W + 0.5, MIR_H + 0.5, 0.3), (mx, my, mz + 0.12), STEEL_TD, ch=0.08)
    k.cbox((MIR_W + 0.9, 0.22, 0.6), (mx, my - MIR_H / 2 - 0.3, mz + 0.3), STEEL_T, ch=0.05)
    k.cbox((MIR_W, MIR_H, 0.1), (mx, my, mz + 0.28), MIRROR, ch=0.02, cast=False)
    for i, (dx, w, a) in enumerate(((-2.4, 0.5, 0.07), (-1.7, 0.18, 0.05), (1.3, 0.7, 0.05), (2.2, 0.22, 0.04))):
        out.append(_quad((w, MIR_H * 1.25), trans(mx + dx, my, mz + 0.35) @ rot_z(-28), _streak_img(),
                         'shstreak', blend='add', unlit=True, alpha=a))
    out.append(sprite((I_LAMP[0] + 0.3, I_LAMP[1] - 0.6, mz + 0.4), 0.9, (200, 230, 255), 0.35))
    # steel DOOR (back wall, right of the mirror): frame, slab, wired window, lever handle, kick plate
    dz = IZ0
    k.cbox((DOOR_W + 0.5, DOOR_H + 0.25, 0.3), (DOOR_X, (DOOR_H + 0.25) / 2, dz + 0.12), STEEL_DD, ch=0.06)
    k.cbox((DOOR_W, DOOR_H, 0.22), (DOOR_X, DOOR_H / 2, dz + 0.26), DOOR_C, ch=0.06)
    k.cbox((DOOR_W - 0.5, 0.06, 0.05), (DOOR_X, DOOR_H * 0.52, dz + 0.39), sh(DOOR_C, 0.8), ch=0.01)
    k.cbox((0.8, 1.1, 0.06), (DOOR_X, DOOR_H * 0.73, dz + 0.38), (140, 170, 196), ch=0.02)
    for i in range(3):
        k.cbox((0.8, 0.03, 0.07), (DOOR_X, DOOR_H * 0.73 - 0.35 + i * 0.35, dz + 0.4), STEEL_DD, ch=0.01)
        k.cbox((0.03, 1.1, 0.07), (DOOR_X - 0.27 + i * 0.27, DOOR_H * 0.73, dz + 0.4), STEEL_DD, ch=0.01)
    k.cbox((DOOR_W - 0.1, 0.7, 0.05), (DOOR_X, 0.42, dz + 0.39), STEEL_T, ch=0.02)
    k.frus(8, 0.12, 0.12, 0.14, (DOOR_X - 0.9, 3.1, dz + 0.45), STEEL_T, rot=(0, 90, 0))
    k.cbox((0.6, 0.12, 0.12), (DOOR_X - 0.68, 3.1, dz + 0.55), STEEL_T, ch=0.03)
    # CCTV camera high in the back-left corner + red tally dot
    k.cbox((0.25, 0.6, 0.25), (IX0 + 0.5, ICEIL - 0.4, IZ0 + 0.5), STEEL_DD, ch=0.05)
    k.cbox((0.5, 0.45, 1.1), (IX0 + 0.85, ICEIL - 0.85, IZ0 + 0.95), (226, 228, 232), rot=(45, -20, 0), ch=0.08)
    k.frus(8, 0.06, 0.06, 0.05, (IX0 + 1.18, ICEIL - 0.68, IZ0 + 1.25), (255, 40, 40), emit=1.0)
    out.append(sprite((IX0 + 1.2, ICEIL - 0.66, IZ0 + 1.3), 0.4, (255, 60, 50), 0.8))
    # METAL TABLE: thick brushed top with a darker rim, square tube legs, cuff ring bolt
    k.cbox((TW * 2, 0.16, TD * 2), (0, ITOP - 0.08, 0), STEEL_T, ch=0.04)
    k.cbox((TW * 2 + 0.06, 0.12, TD * 2 + 0.06), (0, ITOP - 0.21, 0), STEEL_TD, ch=0.03)
    k.cbox((TW * 2 - 0.5, 0.3, TD * 2 - 0.5), (0, ITOP - 0.42, 0), STEEL_DD, ch=0.03)
    for sx in (-1, 1):
        for sz in (-1, 1):
            k.cbox((0.2, ITOP - 0.2, 0.2), (sx * (TW - 0.25), (ITOP - 0.2) / 2, sz * (TD - 0.25)), STEEL_DD, ch=0.04)
            k.cbox((0.34, 0.08, 0.34), (sx * (TW - 0.25), 0.04, sz * (TD - 0.25)), STEEL_DD, ch=0.02)
    k.cbox((0.5, 0.06, 0.3), (0, ITOP + 0.03, -0.95), STEEL_DD, ch=0.02)
    k.frus(8, 0.16, 0.16, 0.05, (0, ITOP + 0.12, -0.95), STEEL_TD, rot=(0, 0, 90))
    # paper cup of water (fed side) + a pen holder? keep the top clear for the folder
    k.frus(8, 0.15, 0.19, 0.42, (-2.0, ITOP + 0.21, 0.9), (246, 246, 240), cast=False)
    # two metal chairs: Milo's + the fed's pushed back
    _metal_chair(k, I_MILO, 0.0)
    _metal_chair(k, (2.1, 0.0, 3.6), 200.0)
    # the hanging CONE LAMP (teal enamel shade) pooling cool light
    x, y, z = I_LAMP
    k.strut((x, ICEIL, z), (x, y + 1.1, z), 0.03, INK, n=4, cast=False)
    k.frus(12, 1.5, 0.3, 1.1, (x, y + 0.55, z), SHADE, cast=False)
    k.frus(12, 1.53, 1.45, 0.1, (x, y + 0.02, z), (230, 236, 240), cast=False)
    k.frus(10, 0.34, 0.3, 0.2, (x, y + 1.15, z), STEEL_DD, cast=False)
    k.frus(10, 1.4, 1.4, 0.04, (x, y + 0.06, z), (240, 250, 255), emit=0.8, cast=False)
    items = k.build() + out
    items.append(sprite((x, y - 0.05, z), 3.4, COOL, 0.75))
    items.append({'kind': 'cone', 'radius': 3.4, 'height': y - 0.1, 'segments': 20, 'color': (180, 220, 255),
                  'pos': (x, (y - 0.1) / 2, z), 'alpha': 0.035, 'blend': 'add', 'unlit': True, 'cast': False})
    items.append(_quad((6.4, 4.6), trans(x, ITOP + 0.012, z) @ rot_x(-90), _radial_img('tpool', COOL, 1.2),
                       ('shrad', 'tpool'), blend='add', unlit=True, alpha=0.16, decal=True))
    items.append(_quad((12.0, 12.0), trans(x, 0.02, z) @ rot_x(-90), _radial_img('fpool', COOL, 1.6),
                       ('shrad', 'fpool'), blend='add', unlit=True, alpha=0.22, decal=True))
    _C['interro'] = items
    return items


def interro_items(t=0.0, cam=None):
    out = list(_interro_static())
    for i in range(5):            # slow dust motes in the lamp cone
        r = rng(610, i)
        y = 3.2 + ((r.uniform(0, 3.5) + t * 0.15) % 3.5)
        out.append(sprite((I_LAMP[0] + r.uniform(-1.4, 1.4) + 0.15 * math.sin(t * 0.7 + i), y,
                           I_LAMP[2] + r.uniform(-1.2, 1.2)), 0.12, (220, 240, 255), 0.5))
    return out


INTERRO = {
    'table_top': ITOP, 'table': ((-TW, -TD), (TW, TD)), 'table_center': (0.0, ITOP, 0.0),
    'milo_seat': I_MILO, 'milo_yaw': 0.0, 'seat_y': I_SEAT_Y, 'milo_head': (0.0, I_SEAT_Y + 2.32, I_MILO[2]),
    'fed_stand': I_FED, 'fed_yaw': 180.0, 'fed_chair': (2.1, 0.0, 3.6),
    'folder_spot': (0.25, ITOP, -0.25), 'stamp_spot': (0.55, ITOP + 0.05, -0.1), 'pen_spot': (-0.35, ITOP, -0.6),
    'lamp': I_LAMP, 'mirror': MIR, 'mirror_size': (MIR_W, MIR_H), 'door': (DOOR_X, 0.0, IZ0),
    'cuff_ring': (0.0, ITOP + 0.1, -0.95), 'floor_y': 0.0,
}


def interro_look(face='milo', center=None, radius=12):
    ldir = (0.25, -1.0, -0.42) if face == 'milo' else (-0.25, -1.0, 0.42)
    return {'sky': (12, 16, 26),
            'light': {'dir': ldir, 'ambient': 0.6, 'key': 0.5, 'color': (226, 240, 255),
                      'ambient_color': (190, 204, 236)},
            'shadows': {'strength': 0.42, 'radius': radius, 'soft': 1.2,
                        'center': tuple(center) if center is not None else (0.0, 0.0, -0.8)},
            'post': {'bloom': 0.18, 'vignette': 0.4, 'grade': (236, 244, 255), 'saturation': 1.15}}


# ================================================================ OHIO BASEMENT (origin BO)
BO = (800.0, 0.0, 0.0)
BX0, BX1, BZ0, BZ1, BCEIL = -6.0, 5.2, -6.5, 15.0, 8.4
B_SEAT_Y = 1.75
B_CHAIR = (0.4, 0.0, -1.2)          # local
B_BOX = (-1.8, 0.0, -1.35)
BOX_S = (1.55, 1.9, 1.45)
B_PIVOT = (1.5, BCEIL, -0.4)        # bulb cord anchor
B_CORD = 2.2
CAL = (-0.6, 5.55, BZ0 + 0.06)
CAL_W, CAL_H = 2.5, 3.4
SINK = (4.45, 2.85, -1.6)            # basin centre (top rim y)
TAP = (4.6, 3.62, -1.6)              # faucet tip (water falls from here)
WIN = (2.6, 7.15, BZ0)


def _b(p):
    return (BO[0] + p[0], BO[1] + p[1], BO[2] + p[2])


def _concrete_img(w, h, key, base, ppu=36, blocks=True):
    def f():
        W, H = int(w * ppu), int(h * ppu)
        r = rng(91, len(key), int(w))
        a = np.ones((H, W, 3)) * np.array(base, float)
        # blotchy low-frequency stains
        for _ in range(int(w * h / 4) + 6):
            cx, cy, rr = r.uniform(0, W), r.uniform(0, H), r.uniform(0.6, 2.6) * ppu
            yy, xx = np.ogrid[:H, :W]
            m = np.clip(1 - ((xx - cx) ** 2 + (yy - cy) ** 2) / rr ** 2, 0, 1) ** 1.5
            a *= (1 + r.uniform(-0.09, 0.06) * m)[..., None]
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')
        d = ImageDraw.Draw(im)
        if blocks:   # cinder block courses
            bw, bh = 1.6 * ppu, 0.8 * ppu
            row, y = 0, 0.0
            while y < H:
                d.line((0, y, W, y), fill=c4(sh(base, 0.72)), width=3)
                x = -(bw / 2 if row % 2 else 0)
                while x < W:
                    d.line((x, y, x, y + bh), fill=c4(sh(base, 0.72)), width=3)
                    x += bw
                y += bh
                row += 1
        else:        # floor: a few cracks + expansion joints
            for i in range(1, int(w / 4) + 1):
                d.line((i * 4 * ppu, 0, i * 4 * ppu, H), fill=c4(sh(base, 0.78)), width=3)
            for j in range(1, int(h / 4) + 1):
                d.line((0, j * 4 * ppu, W, j * 4 * ppu), fill=c4(sh(base, 0.78)), width=3)
            for c in range(5):
                x, y = r.uniform(0, W), r.uniform(0, H)
                pts = [(x, y)]
                for _ in range(6):
                    x += r.uniform(-20, 20)
                    y += r.uniform(8, 26)
                    pts.append((x, y))
                d.line(pts, fill=c4(sh(base, 0.62)), width=2)
        # grime toward the floor
        a = np.asarray(im).astype(float)
        if blocks:
            yy = np.linspace(0, 1, H)[:, None, None]
            a[..., :3] *= 0.8 + 0.25 * (1 - yy) ** 0.7
        return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
    return tex(('shconc', key), f)


def _calendar_img():
    def f():
        W, H = 500, 680
        im = Image.new('RGBA', (W, H), c4((250, 246, 234)))
        d = ImageDraw.Draw(im)
        # picture half: blue sky, rolling green fields, little red barn
        ph = 330
        for y in range(28, ph):
            d.line((14, y, W - 14, y), fill=c4(mix((90, 170, 240), (190, 226, 250), (y - 28) / ph)))
        d.polygon([(14, 250), (150, 200), (300, 232), (486, 190), (486, ph), (14, ph)], fill=c4((90, 180, 70)))
        d.polygon([(14, 290), (220, 250), (486, 280), (486, ph), (14, ph)], fill=c4((240, 200, 60)))
        d.rectangle((330, 205, 400, 262), fill=c4((210, 40, 40)))
        d.polygon([(322, 208), (365, 172), (408, 208)], fill=c4((150, 30, 30)))
        d.rectangle((356, 232, 374, 262), fill=c4((250, 240, 220)))
        # the word: huge, outlined
        fn = SC.fit_font(d, 'OHIO', W * 0.86, 190)
        d.text((W / 2, 128), 'OHIO', font=fn, fill=c4((214, 28, 40)), anchor='mm',
               stroke_width=9, stroke_fill=c4((255, 255, 255)))
        # spiral binding strip
        d.rectangle((0, 0, W, 26), fill=c4((40, 40, 48)))
        for i in range(14):
            x = 24 + i * 35
            d.ellipse((x - 6, 6, x + 6, 20), fill=c4((200, 200, 210)))
        # date grid with a few days crossed off
        gy, rows, cols = ph + 16, 5, 7
        cw, chh = (W - 40) / cols, (H - gy - 20) / rows
        fnn = font(26, 'bold')
        r = rng(95, 1)
        for j in range(rows):
            for i in range(cols):
                x0, y0 = 20 + i * cw, gy + j * chh
                d.rectangle((x0, y0, x0 + cw, y0 + chh), outline=c4((150, 140, 130)), width=2)
                n = j * cols + i + 1
                if n <= 30:
                    d.text((x0 + 8, y0 + 6), str(n), font=fnn, fill=c4((70, 64, 60)))
                if n <= 17:
                    d.line((x0 + 10, y0 + 10, x0 + cw - 10, y0 + chh - 10), fill=c4((220, 40, 40)), width=5)
                    d.line((x0 + cw - 10, y0 + 10, x0 + 10, y0 + chh - 10), fill=c4((220, 40, 40)), width=5)
        return im
    return tex('shcal', f)


def _window_img():
    def f():
        W, H = 220, 100
        im = Image.new('RGBA', (W, H), c4((150, 200, 230)))
        d = ImageDraw.Draw(im)
        for y in range(H):
            d.line((0, y, W, y), fill=c4(mix((170, 214, 240), (120, 176, 210), y / H)))
        d.polygon([(0, 70), (60, 52), (130, 66), (220, 50), (220, 100), (0, 100)], fill=c4((90, 160, 70)))
        for x in (0, 60, 140):
            d.rectangle((x + 20, 40, x + 34, 72), fill=c4((70, 130, 60)))
        return im
    return tex('shwin', f)


def _pipe_run(k, pts, r, col, M):
    for a, b in zip(pts[:-1], pts[1:]):
        k.strut(a, b, r, col, n=8, M=M)
    for p in pts[1:-1]:
        k.frus(8, r * 1.35, r * 1.35, r * 3.0, p, sh(col, 0.85), M=M)


def _basement_static():
    if 'base' in _C:
        return _C['base']
    k = Kit('shbase')
    out = []
    M = trans(*BO)
    W, D = BX1 - BX0, BZ1 - BZ0
    xc, zc = (BX0 + BX1) / 2, (BZ0 + BZ1) / 2
    k.item({'kind': 'box', 'size': (W, 0.2, D), 'color': FLOOR_B, 'bevel': False,
            'm': M @ trans(xc, -0.1, zc), 'tex': {'top': _concrete_img(W, D, 'bfloor', FLOOR_B, 28, False)},
            'tex_key': 'shbfloor', 'cast': False})
    walls = [((W, BCEIL), trans(xc, BCEIL / 2, BZ0), 'bback'),
             ((D, BCEIL), trans(BX0, BCEIL / 2, zc) @ rot_y(90), 'bleft'),
             ((D, BCEIL), trans(BX1, BCEIL / 2, zc) @ rot_y(-90), 'bright')]
    for sz, Mw, key in walls:
        k.quad(sz, M @ Mw @ trans(0, 0, 0.01), _concrete_img(sz[0], sz[1], key, CONC, 30), ('shconc', key))
        k.add(cbox_geo(sz[0], BCEIL, 0.3), M @ Mw @ trans(0, 0, -0.16), CONC_D, cast=False)
    # ceiling joists (wood) over a dark subfloor
    k.cbox((W, 0.3, D), (xc, BCEIL + 0.15, zc), (70, 52, 40), ch=0.03, M=M, cast=False)
    for x in np.arange(BX0 + 0.8, BX1, 1.6):
        k.cbox((0.3, 0.6, D), (x, BCEIL - 0.3, zc), WOOD_D, ch=0.04, M=M, cast=False)
    # small high window (back wall, right) with bars + a soft daylight shaft
    wx, wy, wz = WIN
    k.cbox((2.3, 1.1, 0.4), (wx, wy, wz + 0.1), (90, 86, 80), ch=0.05, M=M)
    k.quad((2.0, 0.85), M @ trans(wx, wy, wz + 0.32), _window_img(), 'shwin', emit=0.9, unlit=True)
    for i in range(5):
        k.cbox((0.07, 0.95, 0.07), (wx - 0.8 + i * 0.4, wy, wz + 0.42), (54, 54, 60), ch=0.02, M=M)
    out.append(_quad((1.8, 7.0), M @ trans(wx - 0.6, wy - 3.2, wz + 2.2) @ rot_x(-38), SC.tex(
        'shshaft', lambda: _shaft()), 'shshaft', blend='add', unlit=True, alpha=0.14))
    # CALENDAR on the back wall (nail + spiral binding), big readable OHIO page
    cx, cy, cz = CAL
    k.cbox((CAL_W + 0.12, CAL_H + 0.12, 0.06), (cx, cy, cz + 0.03), (60, 58, 60), ch=0.02, M=M)
    out.append(_quad((CAL_W, CAL_H), M @ trans(cx, cy, cz + 0.08), _calendar_img(), 'shcal', emit=0.12))
    k.frus(6, 0.05, 0.05, 0.2, (cx, cy + CAL_H / 2 + 0.15, cz + 0.1), (40, 40, 44), rot=(0, 90, 0), M=M)
    # PIPES: copper + grey runs along the ceiling and down to the sink, a vertical drain in the back-left corner
    _pipe_run(k, [(BX0 + 0.3, BCEIL - 0.9, BZ0 + 0.35), (BX1 - 0.35, BCEIL - 0.9, BZ0 + 0.35),
                  (BX1 - 0.35, BCEIL - 0.9, TAP[2] - 0.95), (BX1 - 0.35, TAP[1] + 0.45, TAP[2] - 0.95)],
              0.12, COPPER, M)
    _pipe_run(k, [(BX0 + 0.3, BCEIL - 1.35, BZ0 + 0.5), (BX1 - 0.55, BCEIL - 1.35, BZ0 + 0.5),
                  (BX1 - 0.55, BCEIL - 1.35, -5.4), (BX1 - 0.55, 0.0, -5.4)], 0.17, PIPE, M)
    _pipe_run(k, [(BX0 + 0.45, BCEIL - 1.35, BZ0 + 0.5), (BX0 + 0.45, 0.0, BZ0 + 0.5)], 0.22, PIPE, M)
    k.cbox((0.5, 0.5, 0.25), (BX0 + 0.45, 3.0, BZ0 + 0.85), (200, 40, 40), ch=0.06, M=M)     # red valve wheel box
    k.frus(8, 0.36, 0.36, 0.08, (BX0 + 0.45, 3.0, BZ0 + 1.02), (220, 44, 40), rot=(0, 90, 0), M=M)
    # water heater (back-left corner) with a rusty base
    k.frus(12, 0.95, 0.95, 4.4, (BX0 + 1.45, 2.2, BZ0 + 1.45), (220, 216, 200), M=M)
    k.frus(12, 0.98, 0.98, 0.3, (BX0 + 1.45, 0.15, BZ0 + 1.45), RUST, M=M)
    k.frus(12, 0.98, 0.7, 0.3, (BX0 + 1.45, 4.55, BZ0 + 1.45), (180, 176, 164), M=M)
    k.cbox((0.5, 0.6, 0.1), (BX0 + 1.45, 1.4, BZ0 + 2.42), (60, 60, 66), rot=(0, 45, 0), ch=0.03, M=M)
    # wooden STAIRS up the left wall toward the front
    for i in range(10):
        y = 0.8 * (i + 1)
        z = 9.5 - i * 0.85
        k.cbox((2.2, 0.16, 0.95), (BX0 + 1.15, y, z), WOOD, ch=0.04, M=M)
    for s in (0.05, 2.25):
        k.strut((BX0 + s, 0.0, 10.3), (BX0 + s, 8.2, 1.6), 0.12, WOOD_D, n=4, M=M)
    k.strut((BX0 + 2.3, 3.8, 10.0), (BX0 + 2.3, 11.6, 1.8), 0.06, WOOD_D, n=4, M=M)
    # the cardboard BOX used as a table (taped, flaps folded down)
    bx, _by, bz = B_BOX
    sx, sy, sz = BOX_S
    k.cbox((sx, sy, sz), (bx, sy / 2, bz), CARD, ch=0.03, M=M)
    k.cbox((sx + 0.02, 0.02, 0.24), (bx, sy + 0.005, bz), (214, 190, 140), ch=0.005, M=M, cast=False)   # tape
    k.cbox((0.24, sy * 0.4, sz + 0.02), (bx, sy * 0.8, bz), (214, 190, 140), ch=0.005, M=M, cast=False)
    for s in (-1, 1):   # floppy flaps hanging down front/back
        k.cbox((sx * 0.96, 0.5, 0.04), (bx, sy - 0.25, bz + s * (sz / 2 + 0.05)), CARD_D, rot=(s * 12, 0, 0),
               ch=0.01, M=M)
    k.cbox((0.7, 0.04, 0.3), (bx - 0.2, sy * 0.55, bz + sz / 2 + 0.01), (60, 50, 40), ch=0.005, M=M, cast=False)
    # extra junk: stacked boxes right of the window, mop bucket, tarp
    for (x, z, s, yaw) in ((3.6, -5.3, 1.6, 8), (3.7, -5.2, 1.3, -10), (1.8, -5.6, 1.2, 20)):
        y0 = 1.6 if s == 1.3 else 0.0
        k.cbox((s, s * 0.85, s), (x, y0 + s * 0.425, z), CARD if s != 1.3 else CARD_D, rot=(yaw, 0, 0), ch=0.03, M=M)
    k.frus(10, 0.5, 0.6, 0.9, (-4.4, 0.45, -3.9), (240, 196, 30), M=M)
    k.strut((-4.4, 0.6, -3.9), (-4.2, 4.0, -4.2), 0.06, WOOD, n=5, M=M)
    k.cbox((2.6, 0.12, 2.0), (-3.9, 0.06, 5.0), (40, 110, 190), rot=(14, 0, 0), ch=0.04, M=M)
    # rusty kitchen SINK on the right wall: basin, rim, pipe trap, brackets, plain metal faucet + two knobs
    x, y, z = SINK
    sw, sd = 1.4, 1.75
    k.cbox((sw, 0.75, sd), (x, y - 0.375, z), PORC, ch=0.08, M=M)
    k.cbox((sw - 0.3, 0.1, sd - 0.3), (x - 0.02, y - 0.02, z), (120, 78, 48), ch=0.02, M=M, cast=False)
    k.cbox((sw - 0.35, 0.05, sd - 0.35), (x - 0.02, y + 0.0, z), (150, 92, 56), ch=0.02, M=M, cast=False)
    k.frus(8, 0.16, 0.16, 0.04, (x - 0.02, y + 0.04, z), (60, 50, 44), M=M, cast=False)               # drain
    for dz_ in (-0.55, 0.2, 0.6):                                                          # rust streaks
        k.cbox((0.06, 0.55, 0.18), (x - sw / 2 - 0.005, y - 0.4, z + dz_), RUST, ch=0.01, M=M, cast=False)
    k.cbox((0.04, 0.1, sd + 0.02), (x - sw / 2 - 0.01, y - 0.06, z), RUST_D, ch=0.01, M=M, cast=False)
    _pipe_run(k, [(x, y - 0.75, z), (x, y - 1.4, z), (BX1 - 0.12, y - 1.4, z)], 0.09, CHROME, M)
    for s in (-1, 1):
        k.strut((BX1 - 0.05, y - 1.3, z + s * 0.6), (x - 0.3, y - 0.78, z + s * 0.6), 0.06, (70, 70, 76), n=4, M=M)
    # backsplash + rust bloom on the wall under the faucet
    k.cbox((0.08, 1.2, 2.1), (BX1 - 0.05, y + 0.55, z), (176, 200, 196), ch=0.02, M=M)
    for dz_, h_ in ((-0.25, 0.7), (0.1, 0.95), (0.4, 0.5)):
        k.cbox((0.03, h_, 0.07), (BX1 - 0.1, y + 1.12 - h_ / 2, z + dz_), RUST, ch=0.01, M=M, cast=False)
    # faucet: wall flange, horizontal arm, down-turned spout, two cross knobs
    tx, ty, tz = TAP
    k.frus(8, 0.18, 0.18, 0.1, (BX1 - 0.12, ty + 0.38, tz), CHROME, rot=(0, 0, 90), M=M)
    k.strut((BX1 - 0.12, ty + 0.38, tz), (tx, ty + 0.38, tz), 0.1, CHROME, n=8, M=M)
    k.strut((tx, ty + 0.45, tz), (tx, ty + 0.04, tz), 0.1, CHROME, n=8, M=M)
    k.frus(8, 0.13, 0.13, 0.14, (tx, ty + 0.4, tz), sh(CHROME, 0.9), M=M)
    k.frus(8, 0.1, 0.08, 0.08, (tx, ty, tz), sh(CHROME, 0.75), M=M)
    for s in (-1, 1):
        kz = tz + s * 0.42
        kc = (220, 60, 50) if s < 0 else (60, 120, 220)
        k.strut((BX1 - 0.1, ty + 0.85, kz), (BX1 - 0.3, ty + 0.85, kz), 0.06, CHROME, n=6, M=M)
        k.cbox((0.1, 0.3, 0.1), (BX1 - 0.32, ty + 0.85, kz), kc, ch=0.025, M=M)
        k.cbox((0.1, 0.1, 0.3), (BX1 - 0.32, ty + 0.85, kz), kc, ch=0.025, M=M)
    # a hooded electric outlet + orange extension cord snaking to nowhere (colour accent)
    k.cbox((0.08, 0.45, 0.3), (BX1 - 0.05, 1.2, 1.6), (230, 226, 210), ch=0.02, M=M)
    _pipe_run(k, [(BX1 - 0.15, 1.15, 1.6), (BX1 - 0.6, 0.05, 1.9), (3.4, 0.05, 3.0), (2.2, 0.05, 5.6)],
              0.05, (250, 120, 30), M)
    items = k.build() + out
    _C['base'] = items
    return items


def _shaft():
    W, H = 64, 256
    a = np.zeros((H, W, 4), np.uint8)
    y = np.linspace(1, 0, H)[:, None]
    x = np.abs(np.linspace(-1, 1, W))[None, :]
    a[..., 0], a[..., 1], a[..., 2] = (220, 236, 255)
    a[..., 3] = ((y ** 0.8) * np.clip(1.1 - x ** 3, 0, 1) * 255).astype(np.uint8)
    return Image.fromarray(a, 'RGBA')


WOOD_L = (206, 140, 80)


def _chair_static():
    if 'chair' in _C:
        return _C['chair']
    k = Kit('shchair')
    s = B_SEAT_Y
    k.cbox((1.45, 0.18, 1.35), (0, s - 0.09, 0.05), WOOD, ch=0.05)
    k.cbox((1.35, 0.14, 0.14), (0, s + 1.85, -0.62), WOOD, ch=0.04)
    k.cbox((1.25, 0.12, 0.12), (0, s + 1.15, -0.62), WOOD, ch=0.04)
    for i in range(3):
        k.cbox((0.12, 1.1, 0.08), (-0.35 + i * 0.35, s + 1.0, -0.62), WOOD_L, ch=0.02)
    for sx in (-1, 1):
        k.cbox((0.16, s + 2.0, 0.16), (sx * 0.6, (s + 2.0) / 2, -0.6), WOOD_D, ch=0.04)
        k.cbox((0.16, s - 0.1, 0.16), (sx * 0.6, (s - 0.1) / 2, 0.62), WOOD_D, ch=0.04)
        k.cbox((0.08, 0.08, 1.2), (sx * 0.6, 0.45, 0.0), WOOD_D, ch=0.02)
    items = k.build()
    _C['chair'] = items
    return items


def chair_items(k=0.0):
    """Milo's wooden chair at BASE['chair']; k 0..1 tips it over BACKWARD (pivot = back legs on the floor)."""
    k = cl(float(k))
    ang = 82.0 * (k * k * (3 - 2 * k)) if k < 1 else 82.0
    px, _py, pz = _b(B_CHAIR)
    piv = 0.68     # back leg feet, local -z
    M = trans(px, 0.0, pz - piv) @ rot_x(-ang) @ trans(0, 0, piv)
    return _wrap(_chair_static(), M)


def chair_seat_matrix(k=0.0):
    """4x4 world pose of the seat (origin = seat point under the hips, y = seat height) for parenting Milo."""
    k = cl(float(k))
    ang = 82.0 * (k * k * (3 - 2 * k)) if k < 1 else 82.0
    px, _py, pz = _b(B_CHAIR)
    piv = 0.68
    return trans(px, 0.0, pz - piv) @ rot_x(-ang) @ trans(0, B_SEAT_Y, piv)


def _bulb(t):
    a = 4.0 * math.sin(2 * math.pi * t / 2.7) + 1.2 * math.sin(2 * math.pi * t / 1.3 + 1.0)
    b = 2.0 * math.sin(2 * math.pi * t / 3.4 + 0.4)
    P = np.array(_b(B_PIVOT))
    R = rot_z(a) @ rot_x(b)
    end = P + (R @ np.array([0.0, -B_CORD, 0.0, 0.0]))[:3]
    return P, R, end


def _bulb_items(t):
    P, R, end = _bulb(t)
    out = []
    M = trans(*P) @ R
    out.append(_mi(frus_geo(4, 0.025, 0.025, B_CORD), M @ trans(0, -B_CORD / 2, 0), INK, cast=False))
    out.append(_mi(frus_geo(8, 0.12, 0.12, 0.3), M @ trans(0, -B_CORD - 0.1, 0), (60, 56, 50), cast=False))
    out.append(_mi(rock_geo(11, 1, 0.0, (1.0, 1.25, 1.0)), M @ trans(0, -B_CORD - 0.48, 0) @ scale_m(0.28),
                   BULB, emit=1.0, cast=False))
    bp = end + (R @ np.array([0.0, -0.48, 0.0, 0.0]))[:3]
    out.append(sprite(bp, 2.6, (255, 214, 140), 0.8))
    out.append(sprite(bp, 0.9, (255, 250, 220), 0.9))
    out.append(_quad((11.0, 11.0), trans(bp[0], 0.02, bp[2]) @ rot_x(-90), _radial_img('bpool', WARM, 1.5),
                     ('shrad', 'bpool'), blend='add', unlit=True, alpha=0.34, decal=True))
    bx, _by, bz = _b(B_BOX)
    out.append(_quad((2.4, 2.4), trans(bx, BOX_S[1] + 0.012, bz) @ rot_x(-90), _radial_img('bpool2', WARM, 1.2),
                     ('shrad', 'bpool2'), blend='add', unlit=True, alpha=0.2, decal=True))
    out.append(_quad((7.0, 6.0), trans(bp[0] - 1.0, 5.0, BO[2] + BZ0 + 0.03), _radial_img('wpool', WARM, 1.6),
                     ('shrad', 'wpool'), blend='add', unlit=True, alpha=0.22, decal=True))
    return out


def bulb_point(t=0.0):
    _P, R, end = _bulb(t)
    return tuple(float(v) for v in end + (R @ np.array([0.0, -0.48, 0.0, 0.0]))[:3])


DRIP_T = 0.9


def faucet_drip(t=0.0):
    """One drop per DRIP_T: swells at the tip (phase 0..0.5), falls into the basin, tiny splash ring + glint."""
    out = []
    tip = np.array(_b(TAP))
    floor_y = SINK[1] - 0.02
    g = 26.0
    y0 = tip[1] - 0.16
    tf = math.sqrt(2 * (y0 - floor_y) / g)
    u = (t / DRIP_T) % 1.0
    blue = (130, 200, 255)
    if u < 0.5:
        s = 0.04 + 0.06 * (u / 0.5)
        out.append(_mi(rock_geo(3, 1, 0.0, (1.0, 1.35, 1.0)), trans(tip[0], tip[1] - 0.06 - s, tip[2]) @ scale_m(s),
                       blue, emit=0.4, cast=False))
        return out
    tau = (u - 0.5) * DRIP_T
    if tau < tf:
        y = y0 - 0.5 * g * tau * tau
        out.append(_mi(rock_geo(3, 1, 0.0, (1.0, 1.6, 1.0)), trans(tip[0], y, tip[2]) @ scale_m(0.09), blue,
                       emit=0.4, cast=False))
        out.append(sprite((tip[0], y, tip[2]), 0.35, (200, 236, 255), 0.5))
        out.append(_mi(rock_geo(3, 1, 0.0), trans(tip[0], tip[1] - 0.08, tip[2]) @ scale_m(0.035), blue, emit=0.4,
                       cast=False))
    else:
        v = (tau - tf) / 0.22
        if v < 1:
            for i in range(6):
                a = 2 * math.pi * i / 6
                out.append(_mi(rock_geo(3, 0, 0.0), trans(tip[0] + math.cos(a) * 0.28 * v, floor_y + 0.05 +
                               0.2 * math.sin(math.pi * v), tip[2] + math.sin(a) * 0.28 * v) @ scale_m(0.04),
                               blue, emit=0.4, cast=False))
            out.append(sprite((tip[0], floor_y + 0.05, tip[2]), 0.5 + 0.4 * v, (200, 236, 255), 0.6 * (1 - v)))
    return out


def basement_items(t=0.0, cam=None, chair_tip=None, drip=True):
    out = list(_basement_static())
    out += chair_items(0.0 if chair_tip is None else chair_tip)
    out += _bulb_items(t)
    if drip:
        out += faucet_drip(t)
    for i in range(5):      # dust motes around the bulb
        r = rng(620, i)
        bp = bulb_point(t)
        y = 2.6 + ((r.uniform(0, 3.4) + t * 0.12) % 3.4)
        out.append(sprite((bp[0] + r.uniform(-1.5, 1.5) + 0.12 * math.sin(t * 0.6 + i), y,
                           bp[2] + r.uniform(-1.3, 1.3)), 0.11, (255, 236, 190), 0.5))
    return out


_ch = _b(B_CHAIR)
BASE = {
    'origin': BO, 'floor_y': 0.0,
    'chair': _ch, 'chair_yaw': 0.0, 'seat_y': B_SEAT_Y, 'milo_head': (_ch[0], B_SEAT_Y + 2.32, _ch[2]),
    'box': _b(B_BOX), 'box_top': _b((B_BOX[0], BOX_S[1], B_BOX[2])),
    'glass_spot': _b((B_BOX[0] + 0.25, BOX_S[1], B_BOX[2] + 0.2)),
    'handler_spot': _b((-2.2, 0.0, -2.9)), 'handler_spot_yaw': 20.0,
    'handler_crouch': _b((2.2, 0.0, -3.6)),
    'faucet': _b(TAP), 'sink': _b(SINK), 'calendar': _b(CAL), 'calendar_size': (CAL_W, CAL_H),
    'bulb_pivot': _b(B_PIVOT), 'window': _b(WIN),
    'chair_tipped_head': _b((B_CHAIR[0], 0.55, B_CHAIR[2] - 0.68 - 2.9)),
}
BASE['handler_crouch_yaw'] = round(_rot_to(BASE['handler_crouch'], BASE['faucet']), 1)


def basement_look(face='milo', center=None, radius=12):
    ldir = (0.3, -1.0, -0.45) if face == 'milo' else (-0.3, -1.0, 0.45)
    return {'sky': (20, 18, 16),
            'light': {'dir': ldir, 'ambient': 0.56, 'key': 0.52, 'color': (255, 218, 160),
                      'ambient_color': (210, 204, 214)},
            'shadows': {'strength': 0.42, 'radius': radius, 'soft': 1.2,
                        'center': tuple(center) if center is not None else _b((0.5, 0.0, -1.5))},
            'post': {'bloom': 0.2, 'vignette': 0.42, 'grade': (255, 242, 222), 'saturation': 1.14}}


# ================================================================ cameras
def _cam(pos, target, fov):
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in target), 'fov': fov}


_IH = INTERRO['milo_head']
_BH = BASE['milo_head']
CAMS = {
    # ---- interrogation (S06)
    'interro_wide': _cam((5.6, 7.2, 6.8), (-0.4, 3.5, -1.2), 50),
    'folder_slap': _cam((1.7, 3.25, 2.9), (0.1, 2.75, -0.6), 46),
    'milo_nervous': _cam((0.3, 4.35, 0.9), (0.0, 3.85, -3.0), 40),
    'fed_ots': _cam((2.2, 6.0, 5.6), (-0.1, 3.6, -3.0), 40),
    'scribble_top': _cam((0.55, 8.2, 2.2), (0.2, 2.5, -0.35), 38),
    # ---- basement (S07-S08)
    'establish': _cam(_b((1.6, 5.2, 8.6)), _b((-0.2, 4.3, -5.0)), 48),
    'mustache_close': _cam(_b((0.8, 4.45, 2.9)), _b((0.3, 4.4, -1.2)), 40),
    'glass_set': _cam(_b((0.1, 3.0, 3.4)), _b((-1.4, 3.1, -1.9)), 44),
    'choke_close': _cam(_b((0.55, 4.25, 2.3)), _b((0.4, 4.05, -1.2)), 34),
    'action_wide': _cam(_b((4.7, 7.4, 3.0)), _b((2.6, 1.0, -4.6)), 50),
    'faucet_close': _cam(_b((1.2, 5.0, 1.0)), _b((4.6, 3.6, -1.6)), 40),
}


if __name__ == '__main__':
    import time
    for name, fn in (('interro', interro_items), ('base', basement_items)):
        t0 = time.time()
        a = fn(0.5)
        print(name, len(a), f'{time.time() - t0:.2f}s')
