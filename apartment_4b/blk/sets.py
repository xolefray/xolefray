"""sets.py - "Apartment 4B" sets. Each builder makes its set ONCE per scene (calling it again returns the same
handle) and returns a Set handle with: .L (named world landmarks), .CAM (camera recipes), small setter methods
(pure functions of their arguments; call them every frame from pose(t)) and .look(name, t) which puts the set's
practical lights into a look (looks.apply(name, handle, t=t) calls it for you).

World: Z up, floor z=0, studs (an avatar is 5.2 tall, eyes at ~4.65). Characters face -Y at yaw 0.

hallway(origin=(0,0,0), cab=True)  4th-floor corridor along +Y, x in [-4.5, 4.5], ceiling 8.6.
    Door 4A on the WEST wall (x=-4.5) and 4B directly across on the EAST wall (x=+4.5), both centred y=0.
    Elevator (brushed steel sliding doors) in the SOUTH end wall y=-14; cab interior behind it (y -14.4..-21.4).
    Red EXIT sign + stairwell door in the NORTH end wall y=+18. Ceiling fixture over 4A/4B at (0, 0, 8.6).
    Decoy doors 4C (west) / 4D (east) at y=+10. 4A has a lit warm interior behind it; 4B a pitch-dark one.
    h.set_door(key, open=0..1, rattle=0)   key '4A' | '4B' | '4C' | '4D' | 'exit'  (rattle = small shake, studs)
    h.set_light(state, k=1)                'on' (warm) | 'cool' (morning) | 'yellow' (midnight bulb) | 'off'
    h.set_glow(k)                          4A interior glow (edge leak when shut, spill when open)
    h.set_elevator(u)                      0 shut .. 1 open
    h.set_lock(u)                          4B key cylinder turn 0..1 (90 deg)
    h.set_exit(k)                          EXIT sign + red wash 0..1
apartment(dressing='4A'|'4B', origin=(0,0,0))   living room x in [-9, 9], y in [-8, 10], ceiling 8.6.
    Entry door in the SOUTH wall (y=-8) centred x=-4.5 (hall beyond it at -Y). Light switch right of it.
    Couch against the NORTH wall, square ceiling vent above the couch front, duct running south to the shared wall.
    a.set_door(open, rattle) a.set_bolt(u) a.set_switch(on) a.set_vent(state, tear=0) a.set_light(k)
    a.set_lamp(k) a.set_window(k, color) a.set_spill(k, color)
    vent states: 'closed' | 'dangling' (grate hangs by one corner) | 'open' (grate gone, black duct)
flicker(t), buzz(t): deterministic lamp flicker multipliers.  light_cone(...): fake beam geometry.
"""
import math
import os
import numpy as np
import bpy
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from . import core as C
from .core import MB, mat, lamp_mat, glow_mat

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WARM = (255, 196, 128)
BRASS = (204, 160, 74)
WOOD_DOOR = (128, 78, 44)
HC = 8.6                                     # ceiling height (all sets)


class Set:
    def __init__(self, name, origin=(0, 0, 0)):
        self.name = name
        self.root = C.empty(name, loc=origin)
        self.o = tuple(origin)
        self.parts = {}
        self.L = {}
        self.CAM = {}

    def w(self, p):
        """local -> world point."""
        return (p[0] + self.o[0], p[1] + self.o[1], p[2] + self.o[2])

    def __getattr__(self, k):
        p = self.__dict__.get('parts', {})
        if k in p:
            return p[k]
        raise AttributeError(k)


_BUILT = {}


def _cached(key):
    h = _BUILT.get(key)
    if h is None:
        return None
    try:
        if h.root.name in bpy.data.objects:
            return h
    except ReferenceError:
        pass
    _BUILT.pop(key, None)
    return None


# ============================================================================= textures + small helpers
def _font(px):
    for p in (os.path.join(_HERE, 'fonts', 'DejaVuSans-Bold.ttf'),
              os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'arialbd.ttf')):
        try:
            return ImageFont.truetype(p, px)
        except Exception:
            pass
    return ImageFont.load_default()


def _img(name, fn):
    im = bpy.data.images.get(name)
    if im is not None:
        return im
    return C.pil_to_image(fn(), name)


def tex_mat(name, pil_fn, rough=0.7, emit=0.0, alpha=False, repeat=False):
    """Material from a PIL texture (cached by name)."""
    m = bpy.data.materials.get(name)
    if m is not None:
        return m
    m = C.image_mat(_img(name + '_img', pil_fn), name, emit=emit, alpha=alpha, rough=rough)
    if repeat:
        m.node_tree.nodes['TEX'].extension = 'REPEAT'
    return m


def quad(name, pts, m, parent=None, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    """Quad from 4 corners (bl, br, tr, tl as seen from its front) with UVs."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in pts], [], [(0, 1, 2, 3)])
    lay = me.uv_layers.new(name='UVMap')
    for i, u in enumerate(uv):
        lay.data[i].uv = u
    me.materials.append(m)
    return C.obj(name, me, parent)


def _plate(text, w=512, h=320):
    """Brass door number plate, huge engraved black numerals (readable on a phone)."""
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    a = np.zeros((h, w, 3), np.float32)
    yy = np.linspace(0, 1, h)[:, None]
    base = np.array((222, 182, 92), np.float32) * (1.08 - 0.3 * yy) + np.array((0, 0, 0), np.float32)
    a[:] = base[:, None, :] if base.ndim == 2 else base
    a = np.clip(a + np.random.default_rng(len(text)).normal(0, 4, (h, w, 1)), 0, 255)
    im = Image.fromarray(a.astype(np.uint8), 'RGB').convert('RGBA')
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 4, w - 5, h - 5], 28, outline=(120, 86, 30, 255), width=10)
    d.rounded_rectangle([18, 18, w - 19, h - 19], 20, outline=(250, 224, 150, 255), width=4)
    for x, y in ((40, h // 2), (w - 40, h // 2)):
        d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=(140, 104, 40, 255), outline=(90, 64, 24, 255), width=3)
        d.line([x - 7, y, x + 7, y], fill=(80, 56, 20, 255), width=3)
    f = _font(int(h * 0.74))
    bb = d.textbbox((0, 0), text, font=f)
    tx, ty = (w - (bb[2] - bb[0])) / 2 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]
    d.text((tx + 4, ty + 5), text, font=f, fill=(250, 226, 160, 255))    # engraved highlight
    d.text((tx, ty), text, font=f, fill=(26, 18, 10, 255))
    return im


def _exit_img(w=512, h=192):
    im = Image.new('RGBA', (w, h), (34, 6, 6, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([6, 6, w - 7, h - 7], outline=(120, 20, 18, 255), width=8)
    f = _font(int(h * 0.62))
    bb = d.textbbox((0, 0), 'EXIT', font=f)
    d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]), 'EXIT', font=f,
           fill=(255, 40, 30, 255))
    return im


def _floor_ind_img(w=256, h=128):
    im = Image.new('RGBA', (w, h), (14, 12, 10, 255))
    d = ImageDraw.Draw(im)
    f = _font(int(h * 0.8))
    d.text((30, 6), '4', font=f, fill=(255, 170, 40, 255))
    d.polygon([(150, 86), (190, 30), (230, 86)], fill=(255, 170, 40, 255))
    return im


def _carpet(w=256, h=1024):
    rng = np.random.default_rng(4)
    a = np.zeros((h, w, 3), np.float32)
    a[:] = (112, 34, 40)
    yy, xx = np.mgrid[0:h, 0:w]
    dia = (np.abs((xx % 64) - 32) + np.abs((yy % 64) - 32)) < 9
    a[dia] = (150, 108, 60)
    dia2 = (np.abs((xx % 64) - 32) + np.abs((yy % 64) - 32)) < 4
    a[dia2] = (86, 24, 30)
    for x0 in (10, 22, w - 30, w - 18):
        a[:, x0:x0 + 8] = (166, 124, 66)
    a[:, :10] = (70, 22, 26); a[:, w - 10:] = (70, 22, 26)
    wear = rng.random((h // 64, w // 64))
    wear = np.asarray(Image.fromarray((wear * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    a = a * (0.82 + 0.3 * wear[..., None]) + rng.normal(0, 6, (h, w, 1))
    centre = np.exp(-((xx - w / 2) / (w * 0.22)) ** 2)[..., None]       # worn walking line down the middle
    a = a * (1 - 0.0) + centre * 22
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB')


def _wallpaper(w=256, h=256, base=(176, 158, 124), stripe=(160, 140, 106)):
    a = np.zeros((h, w, 3), np.float32)
    a[:] = base
    xx = np.arange(w)
    a[:, (xx % 64) < 14] = stripe
    a[:, (xx % 64) == 30] = np.array(stripe) * 0.92
    a += np.random.default_rng(2).normal(0, 3, (h, w, 1))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGB')


def _brushed(w=256, h=512, base=(170, 174, 182)):
    rng = np.random.default_rng(9)
    n = rng.normal(0, 1, (h, 1)) * 9 + rng.normal(0, 1, (h, w)) * 3
    n = np.asarray(Image.fromarray(np.clip(n + 128, 0, 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(1)),
                   np.float32) - 128
    a = np.array(base, np.float32)[None, None, :] + n[..., None]
    g = np.linspace(1.08, 0.9, h)[:, None, None]
    return Image.fromarray(np.clip(a * g, 0, 255).astype(np.uint8), 'RGB').transpose(Image.ROTATE_90)


def _handprint_img(w=256, h=256, seed=0):
    """Pale dusty handprint (palm + 4 fingers + thumb), soft alpha, pointing up (+V)."""
    rng = np.random.default_rng(seed)
    im = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([70, 120, 186, 230], 26, fill=220)
    for i, x in enumerate((74, 104, 134, 162)):
        top = (52, 30, 34, 58)[i]
        d.rounded_rectangle([x, top, x + 22, 130], 11, fill=200)
    d.rounded_rectangle([20, 128, 84, 154], 12, fill=190)
    al = np.asarray(im.filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
    al *= np.clip(rng.random((h, w)) * 1.3, 0, 1) ** 0.6
    rgba = np.zeros((h, w, 4), np.uint8)
    rgba[..., :3] = (214, 210, 198)
    rgba[..., 3] = np.clip(al * 200, 0, 255)
    return Image.fromarray(rgba, 'RGBA')


def _news_img(w=512, h=512, seed=0):
    rng = np.random.default_rng(seed)
    im = Image.new('RGB', (w, h), (168, 166, 160))
    d = ImageDraw.Draw(im)
    d.rectangle([20, 16, w - 20, 64], fill=(64, 64, 66))
    for c in range(3):
        x0 = 20 + c * (w - 40) // 3 + 6
        y = 80
        while y < h - 20:
            if rng.random() < 0.08:
                d.rectangle([x0, y, x0 + (w - 40) // 3 - 14, y + 50], fill=(120, 120, 118)); y += 60; continue
            d.rectangle([x0, y, x0 + int(((w - 40) // 3 - 14) * rng.uniform(0.6, 1.0)), y + 5], fill=(92, 92, 92))
            y += 11
    for k in range(2):         # tape strips
        x = rng.integers(40, w - 40)
        d.polygon([(x - 30, 0), (x + 30, 0), (x + 60, h), (x, h)], fill=(196, 184, 150))
    return im.filter(ImageFilter.GaussianBlur(0.6))


def _sky_img(w=128, h=256):
    yy = np.linspace(0, 1, h)[:, None, None]
    top = np.array((20, 32, 70), np.float32); bot = np.array((60, 80, 130), np.float32)
    a = top * (1 - yy) + bot * yy
    a = np.broadcast_to(a, (h, w, 3)).copy()
    rng = np.random.default_rng(5)
    for _ in range(8):     # distant lit windows
        x, y = rng.integers(0, w - 8), rng.integers(h // 2, h - 10)
        a[y:y + 6, x:x + 5] = (255, 200, 120)
    return Image.fromarray(a.astype(np.uint8), 'RGB')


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


def buzz(t, seed=3):
    """Buzzing bulb: steady with a fast shimmer and rare sharp drops (midnight yellow bulb)."""
    k = int(t * 30)
    h = ((k * 2654435761 + seed * 7919) % 1000) / 1000.0
    v = 0.9 + 0.1 * math.sin(t * 120.0) * math.sin(t * 7.3)
    if h > 0.95:
        v *= 0.35
    elif h > 0.9:
        v *= 0.7
    return v


def _light(name, loc, energy, col, parent, kind='POINT', radius=0.3, shadow=False, **kw):
    o = C.light(name, kind, loc, energy, col, radius=radius, shadow=shadow, parent=parent, **kw)
    o['e0'] = energy
    return o


def _set_light(o, k, col=None):
    o.data.energy = o['e0'] * k
    if col is not None:
        o.data.color = C.lin(col)
    o.hide_render = k <= 1e-4


# ----------------------------------------------------------------------------- walls with openings
def wall_x(mb, x, y0, y1, z0, z1, t, m, holes=()):
    """Wall slab in the plane x (thickness t centred on x) from y0..y1, z0..z1; holes (yc, w, zb, zt)."""
    hs = sorted(holes)
    y = y0
    for yc, w, zb, zt in hs:
        a, b = yc - w / 2, yc + w / 2
        if a > y:
            mb.box((t, a - y, z1 - z0), (x, (a + y) / 2, (z0 + z1) / 2), m)
        if zb > z0:
            mb.box((t, w, zb - z0), (x, yc, (z0 + zb) / 2), m)
        if zt < z1:
            mb.box((t, w, z1 - zt), (x, yc, (zt + z1) / 2), m)
        y = b
    if y1 > y:
        mb.box((t, y1 - y, z1 - z0), (x, (y + y1) / 2, (z0 + z1) / 2), m)


def wall_y(mb, y, x0, x1, z0, z1, t, m, holes=()):
    """Wall slab in the plane y from x0..x1; holes (xc, w, zb, zt)."""
    hs = sorted(holes)
    x = x0
    for xc, w, zb, zt in hs:
        a, b = xc - w / 2, xc + w / 2
        if a > x:
            mb.box((a - x, t, z1 - z0), ((a + x) / 2, y, (z0 + z1) / 2), m)
        if zb > z0:
            mb.box((w, t, zb - z0), (xc, y, (z0 + zb) / 2), m)
        if zt < z1:
            mb.box((w, t, z1 - zt), (xc, y, (zt + z1) / 2), m)
        x = b
    if x1 > x:
        mb.box((x1 - x, t, z1 - z0), ((x + x1) / 2, y, (z0 + z1) / 2), m)


def _casing(mb, m, c, normal_axis, sgn, W=3.6, H=7.2, wid=0.34, proud=0.1):
    """Door casing on a wall face. c = (x, y) of opening centre on the face; normal_axis 'x'|'y'; sgn = face dir."""
    cx, cy = c
    for side in (-1, 1):
        if normal_axis == 'x':
            mb.box((proud, wid, H + wid), (cx + sgn * proud / 2, cy + side * (W / 2 + wid / 2), (H + wid) / 2), m)
        else:
            mb.box((wid, proud, H + wid), (cx + side * (W / 2 + wid / 2), cy + sgn * proud / 2, (H + wid) / 2), m)
    if normal_axis == 'x':
        mb.box((proud * 1.3, W + 2 * wid + 0.1, wid * 1.2), (cx + sgn * proud * 0.65, cy, H + wid * 0.6), m)
    else:
        mb.box((W + 2 * wid + 0.1, proud * 1.3, wid * 1.2), (cx, cy + sgn * proud * 0.65, H + wid * 0.6), m)


# ----------------------------------------------------------------------------- doors
class Door:
    """Wooden panel door leaf. Local frame of the pivot: hinge edge at origin, leaf along +X (width), exterior face
    toward -Y, z up. place with base yaw; open() adds `swing` degrees."""

    def __init__(self, name, parent, loc, yaw0, W=3.48, H=7.12, T=0.26, color=WOOD_DOOR, plate=None, peephole=False,
                 lock_cyl=False, interior=True, swing=95.0, steel=False):
        self.name, self.yaw0, self.swing = name, yaw0, swing
        self.piv = C.empty(name, parent, loc, rot_mode='XYZ')
        self.base = tuple(loc)
        self.W, self.H, self.T = W, H, T
        mb = MB()
        wood = mat(color, 0.62)
        dk = mat(tuple(int(c * 0.8) for c in color), 0.62)
        mb.box((W, T, H), (W / 2, 0, H / 2), wood, bev=0.03)
        if not steel:
            for sy in (-1, 1):                     # six raised panels each face
                for i, (z0, z1) in enumerate(((0.5, 2.9), (3.2, 5.0), (5.3, 6.7))):
                    for xx in (W * 0.27, W * 0.73):
                        mb.box((W * 0.36, 0.06, z1 - z0), (xx, sy * (T / 2 + 0.02), (z0 + z1) / 2), dk, bev=0.02)
                        mb.box((W * 0.28, 0.06, z1 - z0 - 0.25), (xx, sy * (T / 2 + 0.05), (z0 + z1) / 2), wood,
                               bev=0.02)
        else:                                       # steel fire door: kick plate, push bar, wired window
            mb.box((W * 0.9, 0.04, 0.9), (W / 2, -T / 2 - 0.02, 0.6), mat((110, 112, 116), 0.4, metal=0.5))
            for sy in (1,):
                mb.box((W * 0.8, 0.22, 0.24), (W / 2, sy * (T / 2 + 0.12), 3.4), mat((170, 172, 176), 0.35, metal=0.6))
            mb.box((0.7, T + 0.04, 2.2), (W * 0.5, 0, 5.4), mat((30, 30, 34), 0.2))
        br = mat(BRASS, 0.3, metal=0.85)
        kx = W - 0.36
        for sy in (-1, 1):                          # knob + rose both faces
            mb.cyl(0.2, 0.06, (kx, sy * (T / 2 + 0.03), 3.3), br, rot=(90, 0, 0), n=16)
            mb.cyl(0.17, 0.26, (kx, sy * (T / 2 + 0.2), 3.3), br, rot=(90, 0, 0), n=16)
            mb.cyl(0.19, 0.05, (kx, sy * (T / 2 + 0.03), 4.15), br, rot=(90, 0, 0), n=16)       # deadbolt rose
        if peephole:
            for sy in (-1, 1):
                mb.cyl(0.11, 0.06, (W / 2, sy * (T / 2 + 0.03), 4.75), br, rot=(90, 0, 0), n=14)
                mb.cyl(0.055, 0.07, (W / 2, sy * (T / 2 + 0.04), 4.75), mat((20, 22, 30), 0.1), rot=(90, 0, 0), n=10)
        self.leaf = mb.build(name + '_leaf', self.piv)
        # exterior key cylinder (animatable turn) and interior thumb turn
        self.cyl = C.empty(name + '_cyl', self.piv, (kx, -T / 2 - 0.09, 4.15), rot_mode='XYZ')
        kmb = MB()
        kmb.cyl(0.11, 0.08, (0, 0, 0), br, rot=(90, 0, 0), n=16)
        kmb.box((0.03, 0.05, 0.14), (0, -0.045, 0), mat((30, 24, 16), 0.5))
        kmb.build(name + '_keyway', self.cyl)
        self.thumb = C.empty(name + '_thumb', self.piv, (kx, T / 2 + 0.09, 4.15), rot_mode='XYZ')
        tmb = MB()
        tmb.cyl(0.13, 0.06, (0, 0, 0), br, rot=(90, 0, 0), n=16)
        tmb.box((0.08, 0.14, 0.3), (0, 0.06, 0), br, bev=0.03)
        tmb.build(name + '_thumbturn', self.thumb)
        self.plate = None
        if plate:
            pm = tex_mat('plate_' + plate, lambda: _plate(plate), rough=0.35, emit=0.12)
            pw, ph = 1.7, 1.06
            y = -T / 2 - 0.115
            self.plate = quad(name + '_plate', [(W / 2 - pw / 2, y, 5.95 - ph / 2), (W / 2 + pw / 2, y, 5.95 - ph / 2),
                                                (W / 2 + pw / 2, y, 5.95 + ph / 2), (W / 2 - pw / 2, y, 5.95 + ph / 2)],
                              pm, self.piv)
            MB().box((pw + 0.1, 0.1, ph + 0.1), (W / 2, -T / 2 - 0.06, 5.95), mat((120, 86, 30), 0.4, metal=0.6)) \
                .build(name + '_plate_back', self.piv)
        self.set(0)

    def set(self, open=0.0, rattle=0.0, bolt=None, key=None):
        u = max(0.0, min(1.0, open))
        self.piv.rotation_euler = (0, 0, math.radians(self.yaw0 + self.swing * u))
        c, s = math.cos(math.radians(self.yaw0)), math.sin(math.radians(self.yaw0))
        # rattle pushes the leaf along its exterior normal (-Y local -> world)
        nx, ny = s, -c
        self.piv.location = (self.base[0] + nx * rattle, self.base[1] + ny * rattle, self.base[2])
        if bolt is not None:
            self.thumb.rotation_euler = (0, math.radians(90 * bolt), 0)
        if key is not None:
            self.cyl.rotation_euler = (0, math.radians(-90 * key), 0)

    def world(self, local):
        bpy.context.view_layer.update()
        from mathutils import Vector
        return tuple(self.piv.matrix_world @ Vector(local))


# ============================================================================= HALLWAY
HW, HY0, HY1 = 4.5, -14.0, 18.0
WT = 0.4


def hallway(origin=(0, 0, 0), cab=True):
    """See module docstring. Landmarks (world, h.L):
    door4A / door4B  centre of each door's HALL face at floor level (x=-4.5 / +4.5, y=0)
    front4A / front4B  where to stand facing the door (feet), 2.2 in front of it
    peep4A           peephole point on 4A's hall face (z 4.75);  plate4A / plate4B  centre of the number plates
    lock4B           keyhole of 4B's deadbolt (hall face, z 4.15)   knob4A / knob4B
    light            ceiling fixture bulb (0, 0, 8.2)
    elevator         centre of the elevator doorway at the floor (0, -14, 0);  cab_back  standing spot inside the cab
    exit_door        centre of the stairwell doorway (0, 18, 0);  exit_sign  (0, 17.8, 7.85)
    inside4A         a point inside 4A's lit interior (x -7, y 0, z 0) ; inside4B  same for dark 4B
    """
    h = _cached(('hall', tuple(origin)))
    if h:
        return h
    S = Set('hall', origin)
    R = S.root
    mb = MB()
    wain = mat((104, 76, 56), 0.6)
    rail = mat((76, 54, 40), 0.55)
    base_m = mat((58, 42, 32), 0.55)
    ceil_m = mat((206, 200, 188), 0.9)
    floor_m = mat((96, 72, 54), 0.7)
    trim = mat((236, 228, 210), 0.5)
    # floor, ceiling
    mb.box((2 * HW + 2 * WT, HY1 - HY0 + 2 * WT, 0.3), (0, (HY0 + HY1) / 2, -0.15), floor_m)
    mb.box((2 * HW + 2 * WT, HY1 - HY0 + 2 * WT, 0.3), (0, (HY0 + HY1) / 2, HC + 0.15), ceil_m)
    # side walls (wallpaper slab; wainscot boxes laid over the lower part)
    wp = tex_mat('hall_wallpaper', _wallpaper, rough=0.8, repeat=True)
    door_holes = [(0.0, 3.6, 0.0, 7.2), (10.0, 3.6, 0.0, 7.2)]
    for sx in (-1, 1):
        x = sx * (HW + WT / 2)
        wall_x(mb, x, HY0, HY1, 0, HC, WT, mat((170, 152, 120), 0.8), door_holes)
        # wallpaper quads (upper wall) between openings
        xf = sx * (HW - 0.005)
        segs = [(HY0, -1.8 - 0.34), (1.8 + 0.34, 10 - 1.8 - 0.34), (10 + 1.8 + 0.34, HY1)]
        for i, (a, b) in enumerate(segs):
            pts = [(xf, a, 3.1), (xf, b, 3.1), (xf, b, HC), (xf, a, HC)] if sx < 0 else \
                  [(xf, b, 3.1), (xf, a, 3.1), (xf, a, HC), (xf, b, HC)]
            quad('hall_wp_%d_%d' % (sx, i), pts, wp, R, uv=((0, 0), ((b - a) / 3, 0), ((b - a) / 3, (HC - 3.1) / 3),
                                                              (0, (HC - 3.1) / 3)))
            yc, L = (a + b) / 2, b - a
            mb.box((0.08, L, 3.0), (sx * (HW - 0.04), yc, 1.5), wain)                 # wainscot
            mb.box((0.16, L, 0.18), (sx * (HW - 0.08), yc, 3.05), rail)               # chair rail
            mb.box((0.14, L, 0.5), (sx * (HW - 0.07), yc, 0.25), base_m)             # baseboard
            mb.box((0.2, L, 0.25), (sx * (HW - 0.1), yc, HC - 0.12), trim)          # crown
            for k in range(int(L / 3.2)):                                             # wainscot panel mouldings
                y = a + 1.6 + k * 3.2 + (L - int(L / 3.2) * 3.2) / 2
                mb.box((0.1, 2.4, 1.9), (sx * (HW - 0.06), y, 1.6), mat((116, 86, 64), 0.6), bev=0.03)
        for yc in (0.0, 10.0):
            _casing(mb, trim, (sx * HW, yc), 'x', -sx)
    # end walls
    wall_y(mb, HY0 - WT / 2, -HW - WT, HW + WT, 0, HC, WT, mat((150, 136, 112), 0.8), [(0.0, 4.0, 0.0, 7.0)])
    wall_y(mb, HY1 + WT / 2, -HW - WT, HW + WT, 0, HC, WT, mat((150, 136, 112), 0.8), [(0.0, 3.6, 0.0, 7.2)])
    for yy, sg in ((HY0, 1), (HY1, -1)):
        mb.box((2 * HW, 0.14, 0.5), (0, yy + sg * 0.07, 0.25), base_m)
        mb.box((2 * HW, 0.2, 0.25), (0, yy + sg * 0.1, HC - 0.12), trim)
    _casing(mb, trim, (0, HY1), 'y', -1)
    # elevator surround (steel), indicator, call buttons
    steel = mat((150, 154, 162), 0.3, metal=0.6)
    for sx in (-1, 1):
        mb.box((0.45, 0.24, 7.3), (sx * 2.22, HY0 + 0.12, 3.65), steel, bev=0.02)
    mb.box((4.9, 0.24, 0.45), (0, HY0 + 0.12, 7.2), steel, bev=0.02)
    mb.box((1.0, 0.1, 1.5), (3.3, HY0 + 0.05, 4.0), steel, bev=0.02)
    btn = lamp_mat((255, 236, 180), 3.0, name='hall_callbtn')
    mb.cyl(0.16, 0.08, (3.3, HY0 + 0.12, 4.35), btn, rot=(90, 0, 0), n=12)
    mb.cyl(0.16, 0.08, (3.3, HY0 + 0.12, 3.7), mat((200, 200, 205), 0.3), rot=(90, 0, 0), n=12)
    ind = tex_mat('hall_floorind', _floor_ind_img, emit=2.0)
    quad('hall_floorind', [(-0.6, HY0 + 0.25, 7.75), (0.6, HY0 + 0.25, 7.75), (0.6, HY0 + 0.25, 8.35),
                           (-0.6, HY0 + 0.25, 8.35)], ind, R)
    mb.box((1.4, 0.16, 0.8), (0, HY0 + 0.1, 8.05), mat((40, 40, 44), 0.4))
    # carpet runner
    cm = tex_mat('hall_carpet', _carpet, rough=0.95, repeat=True)
    L = HY1 - HY0 - 0.6
    quad('hall_carpet', [(-2.7, HY0 + 0.3, 0.02), (2.7, HY0 + 0.3, 0.02), (2.7, HY1 - 0.3, 0.02),
                         (-2.7, HY1 - 0.3, 0.02)], cm, R, uv=((0, 0), (1, 0), (1, L / 21.6), (0, L / 21.6)))
    # ceiling fixture over 4A/4B + sconces
    S.parts['bulb_m'] = lamp_mat((255, 226, 170), 8.0, name='hall_bulb_m')
    fx = MB()
    fx.cyl(0.85, 0.1, (0, 0, HC - 0.05), mat(BRASS, 0.35, metal=0.7), n=20)
    fx.cyl(0.7, 0.42, (0, 0, HC - 0.31), S.parts['bulb_m'], n=20, r2=0.45)
    fx.cyl(0.2, 0.2, (0, 0, HC - 0.6), mat(BRASS, 0.35, metal=0.7), n=12)
    fx.build('hall_fixture', R)
    S.parts['sconce_m'] = lamp_mat((255, 210, 150), 4.0, name='hall_sconce_m')
    smb = MB()
    sconces = [(-1, -7.5), (1, -7.5), (-1, 5.5), (1, 5.5), (-1, 14.5), (1, 14.5)]
    for sx, y in sconces:
        smb.box((0.12, 0.5, 0.7), (sx * (HW - 0.06), y, 5.6), mat(BRASS, 0.35, metal=0.7))
        smb.cyl(0.32, 0.6, (sx * (HW - 0.4), y, 5.95), S.parts['sconce_m'], n=12, r2=0.22)
    smb.build('hall_sconces', R)
    # doors
    S.parts['doors'] = {}
    D = S.parts['doors']
    D['4A'] = Door('door4A', R, (-HW - WT / 2, -1.74, 0), 90, plate='4A', peephole=True)
    D['4B'] = Door('door4B', R, (HW + WT / 2, 1.74, 0), -90, plate='4B', lock_cyl=True)
    D['4C'] = Door('door4C', R, (-HW - WT / 2, 10 - 1.74, 0), 90, plate='4C', color=(118, 74, 44))
    D['4D'] = Door('door4D', R, (HW + WT / 2, 10 + 1.74, 0), -90, plate='4D', color=(118, 74, 44))
    D['exit'] = Door('door_exit', R, (-1.74, HY1 + WT / 2, 0), 0, color=(70, 82, 78), steel=True, swing=100)
    # elevator doors (slide)
    bm = tex_mat('steel_brushed', _brushed, rough=0.32)
    S.parts['el'] = []
    for sx in (-1, 1):
        e = C.empty('el_door_%d' % sx, R, (sx * 1.0, HY0 - 0.2, 0))
        MB().box((2.04, 0.14, 6.98), (0, 0, 3.49), mat((150, 154, 162), 0.3, metal=0.5)).build('el_slab_%d' % sx, e)
        for yy, flip in ((0.075, False), (-0.075, True)):
            pts = [(-1.0, yy, 0.02), (1.0, yy, 0.02), (1.0, yy, 6.96), (-1.0, yy, 6.96)]
            if not flip:
                pts = [pts[1], pts[0], pts[3], pts[2]]
            quad('el_face_%d_%d' % (sx, flip), pts, bm, e)
        S.parts['el'].append((e, sx))
    # EXIT sign + stairwell
    em = tex_mat('exit_sign', _exit_img, rough=0.5, emit=3.0)
    S.parts['exit_m'] = em
    MB().box((2.1, 0.28, 0.82), (0, HY1 - 0.14, 7.85), mat((30, 30, 32), 0.5)).build('exit_box', R)
    quad('exit_face', [(-0.98, HY1 - 0.29, 7.48), (0.98, HY1 - 0.29, 7.48), (0.98, HY1 - 0.29, 8.22),
                       (-0.98, HY1 - 0.29, 8.22)], em, R)
    st = MB()
    conc = mat((112, 110, 106), 0.9)
    sy0, sy1 = HY1 + WT, HY1 + WT + 8
    st.box((10, 8, 0.3), (0, (sy0 + sy1) / 2, -0.15), conc)
    st.box((10, 8, 0.3), (0, (sy0 + sy1) / 2, HC + 0.15), conc)
    st.box((0.3, 8, HC), (-5.0, (sy0 + sy1) / 2, HC / 2), conc)
    st.box((0.3, 8, HC), (5.0, (sy0 + sy1) / 2, HC / 2), conc)
    st.box((10, 0.3, HC), (0, sy1, HC / 2), conc)
    for i in range(6):                       # stairs going down to the right
        st.box((3.4, 1.0, 0.5), (2.9, sy0 + 2.0 + i * 1.0, -0.25 - i * 0.5), mat((96, 94, 90), 0.9))
    st.box((0.2, 6.5, 0.2), (1.1, sy0 + 4.5, 2.6), mat((180, 40, 30), 0.5))          # red handrail
    st.build('stairwell', R)
    # 4A warm interior stub / 4B dark stub
    for key, sx, warm in (('4A', -1, True), ('4B', 1, False)):
        im = MB()
        x0, x1 = sx * (HW + WT), sx * (HW + WT + 8)
        xc = (x0 + x1) / 2
        wc = mat((214, 196, 160) if warm else (70, 72, 80), 0.85)
        im.box((8, 9, 0.3), (xc, 0, -0.15), mat((120, 86, 58) if warm else (50, 46, 44), 0.7))
        im.box((8, 9, 0.3), (xc, 0, HC + 0.15), wc)
        im.box((0.3, 9, HC), (x1, 0, HC / 2), wc)
        im.box((8, 0.3, HC), (xc, -4.5, HC / 2), wc)
        im.box((8, 0.3, HC), (xc, 4.5, HC / 2), wc)
        if warm:      # coat rack + framed picture + lamp
            im.box((0.3, 0.3, 6.0), (x1 - sx * 1.2, -3.0, 3.0), mat((70, 46, 30), 0.6))
            im.box((1.6, 1.0, 1.4), (x1 - sx * 1.0, -3.0, 4.8), mat((60, 80, 110), 0.8), bev=0.2)
            im.box((0.1, 2.4, 1.8), (x1 - sx * 0.2, 1.4, 5.0), mat((90, 60, 40), 0.6))
            im.box((0.12, 2.0, 1.4), (x1 - sx * 0.26, 1.4, 5.0), mat((200, 150, 90), 0.8))
            im.cyl(0.6, 1.0, (x1 - sx * 1.2, 3.2, 5.4), lamp_mat((255, 200, 130), 5.0), n=12, r2=0.4)
            im.box((0.2, 0.2, 4.9), (x1 - sx * 1.2, 3.2, 2.45), mat((40, 30, 24), 0.6))
        im.build('stub_' + key, R)
    S.parts['in4A'] = _light('hall_in4A', (-HW - 4.0, 1.0, 6.5), 900.0, (255, 190, 120), R, radius=1.0)
    S.parts['in4B'] = _light('hall_in4B', (HW + 4.0, 0.0, 6.0), 40.0, (120, 140, 200), R, radius=1.0)
    # 4A light leak strips (visible in the gaps round the shut door) + spill on the carpet
    lk = lamp_mat((255, 188, 110), 6.0, name='hall_leak_m')
    S.parts['leak_m'] = lk
    lkm = MB()
    xx = -HW - WT / 2 - 0.2
    lkm.box((0.05, 0.12, 7.15), (xx, -1.79, 3.58), lk)
    lkm.box((0.05, 0.12, 7.15), (xx, 1.79, 3.58), lk)
    lkm.box((0.05, 3.6, 0.1), (xx, 0, 7.17), lk)
    lkm.box((0.05, 3.6, 0.09), (xx, 0, 0.04), lk)
    S.parts['leak'] = lkm.build('hall_leak', R)
    spill = glow_mat((255, 180, 100), 1.0, edge=0.01, name='hall_spill_m')
    S.parts['spill_m'] = spill
    S.parts['spill'] = _spill_quad('hall_spill', R, (-HW + 0.01, 0, 0.03), 3.4, 2.6, spill)
    # elevator cab
    if cab:
        _elevator_cab(S, R)
    # lights
    S.parts['main'] = _light('hall_main', (0, 0, HC - 1.0), 700.0, (255, 214, 160), R, radius=0.4)
    S.parts['sconce_l'] = [_light('hall_sc_%d' % i, (sx * (HW - 1.0), y, 6.0), 60.0, (255, 200, 140), R, radius=0.4)
                           for i, (sx, y) in enumerate(sconces)]
    S.parts['exit_l'] = _light('hall_exit_red', (0, HY1 - 1.0, 7.4), 250.0, (255, 30, 24), R, radius=0.5)
    S.parts['stair_l'] = _light('hall_stair_red', (0, HY1 + 3.5, 7.0), 350.0, (255, 40, 30), R, radius=1.0)
    S.parts['fill'] = [_light('hall_fill_%d' % i, (0, y, HC - 0.3), 500.0, (236, 242, 255), R, kind='AREA')
                       for i, y in enumerate((-8.0, 2.0, 12.0))]
    for f in S.parts['fill']:
        f.data.size = 6.0
        f.rotation_mode = 'XYZ'
        f.rotation_euler = (0, 0, 0)
    S.parts['bounce'] = _light('hall_bounce', (-2.6, 0.9, 6.6), 140.0, (255, 196, 90), R, radius=1.5)
    S.parts['el_lamp'] = _light('hall_el_lamp', (0, HY0 + 1.0, 7.6), 60.0, (255, 236, 200), R, radius=0.5)
    # landmarks + cameras
    W_ = S.w
    dA, dB = D['4A'], D['4B']
    S.L.update(door4A=W_((-HW, 0, 0)), door4B=W_((HW, 0, 0)), front4A=W_((-HW + 2.2, 0, 0)),
               front4B=W_((HW - 2.2, 0, 0)), peep4A=dA.world((dA.W / 2, -dA.T / 2 - 0.05, 4.75)),
               plate4A=dA.world((dA.W / 2, -dA.T / 2 - 0.12, 5.95)), plate4B=dB.world((dB.W / 2, -dB.T / 2 - 0.12, 5.95)),
               lock4B=dB.world((dB.W - 0.36, -dB.T / 2 - 0.14, 4.15)),
               knob4A=dA.world((dA.W - 0.36, -dA.T / 2 - 0.33, 3.3)), knob4B=dB.world((dB.W - 0.36, -dB.T / 2 - 0.33, 3.3)),
               light=W_((0, 0, HC - 0.4)), elevator=W_((0, HY0, 0)), cab_back=W_((0, HY0 - 5.0, 0)),
               exit_door=W_((0, HY1, 0)), exit_sign=W_((0, HY1 - 0.2, 7.85)),
               inside4A=W_((-HW - 3.5, 0, 0)), inside4B=W_((HW + 3.5, 0, 0)))
    S.CAM.update(
        door4A_tight=dict(loc=W_((3.4, 0.0, 4.6)), target=W_((-HW, 0.0, 4.3)), lens=24),
        door4B_tight=dict(loc=W_((-3.4, 0.0, 4.6)), target=W_((HW, 0.0, 4.3)), lens=24),
        plate4B_close=dict(loc=W_((1.6, -0.3, 5.0)), target=W_((HW, 0.6, 4.6)), lens=40),
        across_from4A=dict(loc=W_((-HW - 1.2, 0.6, 5.0)), target=W_((HW, -0.4, 4.0)), lens=22),
        hall_wide_to_exit=dict(loc=W_((0.8, HY0 + 2.5, 5.6)), target=W_((0, HY1, 3.8)), lens=20),
        hall_wide_to_elev=dict(loc=W_((-0.8, HY1 - 2.0, 5.6)), target=W_((0, HY0, 3.6)), lens=20),
        peephole=dict(loc=W_((-HW + 0.08, 0.0, 4.75)), target=W_((HW, 0.0, 4.3)), lens=6.5),
        cab_pov=dict(loc=W_((0.0, HY0 - 6.0, 4.9)), target=W_((0.0, 0.0, 4.2)), lens=30),
        feet4A=dict(loc=W_((-4.35, -0.6, 2.8)), target=W_((-2.3, 0.0, 0.35)), lens=28),
    )
    S.set_door = lambda key, open=0.0, rattle=0.0: _hall_door(S, key, open, rattle)
    S.set_light = lambda state='on', k=1.0: _hall_light(S, state, k)
    S.set_glow = lambda k=1.0: _hall_glow(S, k)
    S.set_elevator = lambda u=0.0: _hall_elev(S, u)
    S.set_lock = lambda u=0.0: D['4B'].set(D['4B']._open, key=u)
    S.set_exit = lambda k=1.0: _hall_exit(S, k)
    S.set_sconces = lambda k=1.0, col=None: _hall_sconces(S, k, col)
    S.look = lambda name, t=0.0: _hall_look(S, name, t)
    S._glow = 1.0
    for k in D:
        D[k]._open = 0.0
    S.set_glow(1.0)
    S.set_elevator(0.0)
    _BUILT[('hall', tuple(origin))] = S
    return S


def _spill_quad(name, parent, loc, w, depth, m):
    """Floor light-spill quad in front of a door on the WEST wall (spreads toward +X). Alpha via vertex colour."""
    mb = MB()
    n = 8
    V, F, A = [], [], []
    for i in range(n + 1):
        u = i / n
        x = loc[0] + depth * u
        half = w / 2 * (1 + 0.5 * u)
        V += [(x, loc[1] - half, loc[2]), (x, loc[1] + half, loc[2])]
        A += [(1 - u) ** 1.7, (1 - u) ** 1.7]
    for i in range(n):
        F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    mb.add((np.array(V), F), m, alpha=np.array(A))
    return mb.build(name, parent, vcol=True)


def _hall_door(S, key, open, rattle):
    d = S.parts['doors'][key]
    d._open = open
    d.set(open, rattle)
    if key == '4A':
        _hall_glow(S, S._glow)


def _hall_glow(S, k):
    S._glow = k
    o = S.parts['doors']['4A']._open
    C.set_emit(S.parts['leak_m'], strength=6.0 * k * (1.0 if o < 0.1 else 0.0))
    C.show(S.parts['leak'], k > 0 and o < 0.1)
    C.set_glow(S.parts['spill_m'], (0.35 + 1.4 * min(1.0, o * 3)) * k)
    _set_light(S.parts['in4A'], k)


def _hall_elev(S, u):
    u = max(0.0, min(1.0, u))
    for e, sx in S.parts['el']:
        e.location = (sx * (1.0 + 2.0 * u), HY0 - 0.2, 0)


def _hall_sconces(S, k, col=None):
    for o in S.parts['sconce_l']:
        _set_light(o, k, col)
    C.set_emit(S.parts['sconce_m'], col, 4.0 * k + 0.02)


def _hall_exit(S, k):
    S.parts['exit_m'].node_tree.nodes['BSDF'].inputs['Emission Strength'].default_value = 3.0 * k
    _set_light(S.parts['exit_l'], k)
    _set_light(S.parts['stair_l'], k)


HALL_BULB = {'on': ((255, 214, 160), 1.0), 'cool': ((236, 242, 255), 1.0), 'yellow': ((255, 186, 60), 1.5),
             'off': ((255, 214, 160), 0.0)}


def _hall_light(S, state, k):
    col, e = HALL_BULB[state]
    _set_light(S.parts['main'], e * k, col)
    C.set_emit(S.parts['bulb_m'], col, 8.0 * e * k + 0.02)


def _hall_look(S, name, t=0.0):
    """Practical lights per look. midnight: the yellow bulb buzzes (pass t)."""
    fill = 0.0
    if name == 'hall_night':
        _hall_light(S, 'on', flicker(t, 1.0, 0.25, seed=2))
        S.set_sconces(0.8, (255, 196, 130)); _hall_exit(S, 1.0); _set_light(S.parts['el_lamp'], 1.0)
    elif name == 'morning':
        _hall_light(S, 'cool', 0.45)
        S.set_sconces(1.0, (255, 236, 210)); _hall_exit(S, 0.6); _set_light(S.parts['el_lamp'], 1.0)
        fill = 1.0
        S.set_glow(0.0)
    elif name == 'midnight':
        _hall_light(S, 'yellow', buzz(t))
        S.set_sconces(0.0); _hall_exit(S, 0.8); _set_light(S.parts['el_lamp'], 0.4)
        S.set_glow(0.0)
    else:                      # flashlight / dark_blue / white_snap: hallway mostly dark
        _hall_light(S, 'off', 0.0)
        S.set_sconces(0.0); _hall_exit(S, 0.8); _set_light(S.parts['el_lamp'], 0.3)
        S.set_glow(0.0)
    for f in S.parts['fill']:
        _set_light(f, fill)
    bnc = {'hall_night': (0.6, (255, 206, 150)), 'midnight': (1.0 * buzz(t), (255, 186, 60))}.get(name, (0.0, None))
    _set_light(S.parts['bounce'], bnc[0], bnc[1])
    if 'cab_l' in S.parts:
        _set_light(S.parts['cab_l'], 1.0 if name in ('morning', 'hall_night') else 0.4)


def _elevator_cab(S, R):
    """Brushed-steel cab behind the elevator doors (y HY0-0.4 .. HY0-7.4, x +-3.4, ceiling 7.8)."""
    y0, y1 = HY0 - WT, HY0 - WT - 7.0
    yc = (y0 + y1) / 2
    mb = MB()
    st = mat((160, 164, 172), 0.3, metal=0.5)
    mb.box((6.8, 7.0, 0.2), (0, yc, -0.1), mat((40, 40, 44), 0.9))                  # rubber floor
    mb.box((6.8, 7.0, 0.2), (0, yc, 7.9), mat((120, 124, 130), 0.4, metal=0.4))
    mb.box((0.2, 7.0, 8.0), (-3.5, yc, 4.0), st)
    mb.box((0.2, 7.0, 8.0), (3.5, yc, 4.0), st)
    mb.box((7.2, 0.2, 8.0), (0, y1 - 0.1, 4.0), st)
    mb.box((4.0, 0.4, 0.06), (0, y0 - 0.05, 0.01), mat((190, 192, 196), 0.3, metal=0.7))  # sill
    hr = mat((200, 202, 206), 0.25, metal=0.8)
    mb.box((0.14, 6.0, 0.14), (-3.25, yc - 0.3, 3.3), hr)
    mb.box((0.14, 6.0, 0.14), (3.25, yc - 0.3, 3.3), hr)
    mb.box((6.0, 0.14, 0.14), (0, y1 + 0.25, 3.3), hr)
    mb.box((0.08, 1.0, 2.4), (3.36, y0 - 1.2, 4.4), mat((40, 40, 44), 0.4))           # button panel
    bl = lamp_mat((255, 226, 150), 2.5, name='cab_btn_m')
    for i in range(5):
        mb.cyl(0.11, 0.06, (3.31, y0 - 1.2, 3.6 + i * 0.38), bl if i == 3 else mat((180, 182, 186), 0.3), rot=(0, 90, 0),
               n=10)
    pan = lamp_mat((240, 246, 255), 4.0, name='cab_panel_m')
    mb.box((3.0, 3.0, 0.05), (0, yc, 7.78), pan)
    mb.build('cab', R)
    bm = tex_mat('steel_brushed', _brushed, rough=0.32)
    for sx in (-1, 1):                    # brushed panels on the side walls
        x = sx * 3.39
        pts = [(x, y1 + 0.1, 0.4), (x, y0 - 0.1, 0.4), (x, y0 - 0.1, 7.6), (x, y1 + 0.1, 7.6)]
        if sx > 0:
            pts = [pts[1], pts[0], pts[3], pts[2]]
        quad('cab_wall_%d' % sx, pts, bm, R)
    quad('cab_back', [(-3.3, y1 + 0.01, 0.4), (3.3, y1 + 0.01, 0.4), (3.3, y1 + 0.01, 7.6), (-3.3, y1 + 0.01, 7.6)],
         bm, R)
    S.parts['cab_l'] = _light('cab_light', (0, yc, 7.4), 900.0, (236, 242, 255), R, kind='AREA')
    S.parts['cab_l'].data.size = 4.0
    S.parts['cab_l'].rotation_mode = 'XYZ'


# ============================================================================= APARTMENT
AX0, AX1, AY0, AY1 = -9.0, 9.0, -8.0, 10.0
DOOR_X = -4.5
VENT = (2.0, 7.0)          # vent hole centre (x, y)
VH = 1.2                   # vent hole half size (2.4 square)
DUCT_TOP = HC + 3.8


def apartment(dressing='4A', origin=(0, 0, 0)):
    """Living room (see module docstring). Landmarks (world, a.L):
    door        centre of the entry door opening at the floor (x -4.5, y -8)
    door_in     where to stand INSIDE facing the door (feet, 2.4 in front of it, yaw 180)
    knob, deadbolt, chain_plate (slide-chain anchor on the door, z 4.9), chain_track (on the frame), peephole_in
    switch      wall light switch plate centre (x -1.6, y -7.95, z 4.0)
    couch_seat  centre of the couch seat top (2, 8.0, 2.0)   couch_sit_l / couch_sit_r  pos for rig.sit()
    vent        centre of the vent hole on the ceiling plane (2, 7, 8.6);  under_vent  where to stand (2, 5.3, 0)
    duct_in     a point inside the horizontal duct (2, 2, 10.5) - handprints run from the vent toward -Y
    table_top   coffee table top centre (2, 2.6, 1.5);   chair  dining chair spot near the door (4A)
    window      window centre (east wall);  kitchen  dark kitchen doorway (west wall)
    """
    key = ('apt', dressing, tuple(origin))
    h = _cached(key)
    if h:
        return h
    S = Set('apt' + dressing, origin)
    S.dressing = dressing
    R = S.root
    mb = MB()
    is4b = dressing == '4B'
    wallc = (196, 190, 176) if not is4b else (150, 150, 146)
    wm = mat(wallc, 0.85)
    trim = mat((232, 228, 218), 0.5)
    floor_m = [mat((122, 88, 58), 0.7), mat((112, 80, 52), 0.7)]
    for i in range(9):            # plank floor
        mb.box((2.0, AY1 - AY0 + 0.8, 0.3), (AX0 + 1.0 + i * 2.0, (AY0 + AY1) / 2, -0.15), floor_m[i % 2])
    # walls: S (door + switch), N, W (kitchen doorway), E (window)
    wall_y(mb, AY0 - WT / 2, AX0 - WT, AX1 + WT, 0, HC, WT, wm, [(DOOR_X, 3.6, 0.0, 7.2)])
    wall_y(mb, AY1 + WT / 2, AX0 - WT, AX1 + WT, 0, HC, WT, wm)
    wall_x(mb, AX0 - WT / 2, AY0, AY1, 0, HC, WT, wm, [(5.5, 4.0, 0.0, 7.2)])
    wall_x(mb, AX1 + WT / 2, AY0, AY1, 0, HC, WT, wm, [(-0.5, 4.4, 2.6, 6.8)])
    for (a, b, c, d) in ((AX0, AX1, AY0 + 0.07, 0), (AX0, AX1, AY1 - 0.07, 0)):
        mb.box((b - a, 0.14, 0.5), ((a + b) / 2, c, 0.25), trim)
    for x in (AX0 + 0.07, AX1 - 0.07):
        mb.box((0.14, AY1 - AY0, 0.5), (x, (AY0 + AY1) / 2, 0.25), trim)
    _casing(mb, trim, (DOOR_X, AY0), 'y', 1)
    # ceiling with the vent hole (+ two drywall "tear" flaps either side of it along X)
    cm = mat((214, 212, 204), 0.9)
    vx, vy = VENT
    FL = 0.9                                     # flap width
    zc = HC + 0.15
    mb.box((vx - VH - FL - AX0 + WT, AY1 - AY0 + 2 * WT, 0.3), ((AX0 - WT + vx - VH - FL) / 2, (AY0 + AY1) / 2, zc), cm)
    mb.box((AX1 + WT - (vx + VH + FL), AY1 - AY0 + 2 * WT, 0.3), ((AX1 + WT + vx + VH + FL) / 2, (AY0 + AY1) / 2, zc), cm)
    mb.box((2 * (VH + FL), vy - VH - AY0 + WT, 0.3), (vx, (AY0 - WT + vy - VH) / 2, zc), cm)
    mb.box((2 * (VH + FL), AY1 + WT - (vy + VH), 0.3), (vx, (AY1 + WT + vy + VH) / 2, zc), cm)
    for sx in (-1, 1):                           # crown
        mb.box((0.2, AY1 - AY0, 0.25), (sx * (AX1 - 0.1), (AY0 + AY1) / 2, HC - 0.12), trim)
    for yy in (AY0 + 0.1, AY1 - 0.1):
        mb.box((AX1 - AX0, 0.2, 0.25), (0, yy, HC - 0.12), trim)
    S.parts['flaps'] = []
    for sx in (-1, 1):
        hinge_x = vx + sx * (VH + FL)
        e = C.empty('flap_%d' % sx, R, (hinge_x, vy, HC), rot_mode='XYZ')
        MB().box((FL, 2 * VH, 0.3), (-sx * FL / 2, 0, 0.15), cm).build('flap_m_%d' % sx, e)
        S.parts['flaps'].append((e, sx))
    # vent trim ring under the ceiling
    vt = mat((236, 236, 232), 0.5)
    for sx in (-1, 1):
        mb.box((0.18, 2 * VH + 0.36, 0.06), (vx + sx * (VH + 0.09), vy, HC - 0.03), vt)
        mb.box((2 * VH, 0.18, 0.06), (vx, vy + sx * (VH + 0.09), HC - 0.03), vt)
    # duct: vertical shaft over the hole + horizontal run toward -Y (the shared wall)
    dk = mat((40, 42, 46), 0.45, metal=0.4)
    dm = MB()
    t = 0.12
    dm.box((t, 2 * VH + 2 * t, DUCT_TOP - HC), (vx - VH - t / 2, vy, (HC + DUCT_TOP) / 2), dk)
    dm.box((t, 2 * VH + 2 * t, DUCT_TOP - HC), (vx + VH + t / 2, vy, (HC + DUCT_TOP) / 2), dk)
    dm.box((2 * VH, t, DUCT_TOP - HC), (vx, vy + VH + t / 2, (HC + DUCT_TOP) / 2), dk)
    run_z0 = HC + 0.9
    dm.box((2 * VH, t, run_z0 - HC), (vx, vy - VH - t / 2, (HC + run_z0) / 2), dk)
    dm.box((2 * VH + 2 * t, vy - VH - AY0 + 1.5, t), (vx, (vy - VH + AY0 - 1.5) / 2, run_z0 - t / 2), dk)   # run floor
    for sx in (-1, 1):
        dm.box((t, vy - VH - AY0 + 1.5, DUCT_TOP - run_z0), (vx + sx * (VH + t / 2), (vy - VH + AY0 - 1.5) / 2,
                                                              (run_z0 + DUCT_TOP) / 2), dk)
    dm.box((2 * VH + 2 * t, vy + VH - AY0 + 1.5 + t, t), (vx, (vy + VH + AY0 - 1.5) / 2, DUCT_TOP + t / 2), dk)
    dm.box((2 * VH, t, DUCT_TOP - run_z0), (vx, AY0 - 1.5, (run_z0 + DUCT_TOP) / 2), mat((20, 20, 24), 0.6))
    for k in range(6):                            # seams
        dm.box((2 * VH, 0.1, 0.05), (vx, vy - VH - 1.5 - k * 2.4, run_z0 + 0.02), mat((60, 62, 66), 0.4, metal=0.5))
    dm.build('duct', R)
    # handprints: on the run floor trailing toward -Y, a couple on the shaft walls near the lip
    hp = [tex_mat('handprint%d' % i, (lambda i=i: _handprint_img(seed=i)), rough=0.9, emit=0.25, alpha=True)
          for i in range(3)]
    k = 0
    for i in range(7):
        yy = vy - VH - 0.3 - i * 1.25
        xx = vx + (0.55 if i % 2 else -0.55)
        s = 0.42
        quad('hand_run%d' % i, [(xx - s, yy + s, run_z0 + 0.01), (xx + s, yy + s, run_z0 + 0.01),
                                (xx + s, yy - s, run_z0 + 0.01), (xx - s, yy - s, run_z0 + 0.01)], hp[k % 3], R)
        k += 1
    for sx in (-1, 1):
        x = vx + sx * (VH - 0.01)
        pts = [(x, vy - 0.5, HC + 0.6), (x, vy + 0.4, HC + 0.6), (x, vy + 0.4, HC + 1.6), (x, vy - 0.5, HC + 1.6)]
        if sx < 0:
            pts = [pts[1], pts[0], pts[3], pts[2]]
        quad('hand_wall%d' % sx, pts, hp[(sx + 1) // 2], R)
    # grate (props4b.vent_grate if available, else a built-in one), pivot at its corner for 'dangling'
    S.parts['grate_piv'] = C.empty('grate_piv', R, (vx - VH, vy - VH, HC - 0.07), rot_mode='XYZ')
    g = None
    try:
        from . import props4b
        g = props4b.vent_grate('apt_grate')
        g.parent = S.parts['grate_piv']
        g.rotation_mode = 'XYZ'
        g.rotation_euler = (math.radians(90), 0, 0)
        g.location = (VH, VH, 0)
        g.scale = (VH * 2 / 2.2,) * 3
    except Exception:
        gm = MB()
        st = mat((186, 190, 196), 0.35, metal=0.6)
        gm.box((2 * VH, 2 * VH, 0.04), (VH, VH, 0.06), mat((20, 20, 24), 0.8))
        for i in range(9):
            gm.box((2 * VH - 0.2, 0.09, 0.12), (VH, 0.2 + i * (2 * VH - 0.4) / 8, 0), st, rot=(25, 0, 0))
        for a, b in ((0.1, VH), (2 * VH - 0.1, VH)):
            gm.box((0.2, 2 * VH, 0.12), (a, b, 0), st)
            gm.box((2 * VH, 0.2, 0.12), (b, a, 0), st)
        g = gm.build('apt_grate', S.parts['grate_piv'])
    S.parts['grate'] = g
    # entry door (exterior face toward the hall at -Y): hinge at the west edge, opens inward (+Y)
    D = Door('apt_door', R, (DOOR_X - 1.74, AY0 - WT / 2, 0), 0, plate=dressing, peephole=True)
    S.parts['door'] = D
    # light switch
    sw = MB()
    sw.box((0.5, 0.06, 0.78), (0, 0, 0), mat((240, 238, 230), 0.4), bev=0.02)
    sw.build('switch_plate', R).location = (-1.6, AY0 + 0.03, 4.0)
    S.parts['toggle'] = C.empty('switch_toggle', R, (-1.6, AY0 + 0.07, 4.0), rot_mode='XYZ')
    MB().box((0.14, 0.14, 0.3), (0, 0.07, 0.1), mat((250, 248, 240), 0.35), bev=0.03).build('toggle_m', S.parts['toggle'])
    # couch + cushions
    cc = (96, 110, 96) if not is4b else (118, 92, 76)
    cmat = mat(cc, 0.9)
    cdk = mat(tuple(int(c * 0.82) for c in cc), 0.9)
    co = MB()
    cx, cy = vx, 8.4
    co.box((7.4, 3.0, 1.3), (cx, cy, 0.9), cdk, bev=0.15)                  # base
    co.box((7.4, 0.9, 3.0), (cx, cy + 1.05, 2.4), cdk, bev=0.2)            # back
    for sx in (-1, 1):
        co.box((0.9, 3.0, 2.6), (cx + sx * 3.25, cy, 1.5), cdk, bev=0.2)  # arms
    for i in (-1, 0, 1):
        co.box((1.86, 2.3, 0.5), (cx + i * 1.9, cy - 0.3, 1.78), cmat, bev=0.18)          # seat cushions
        co.box((1.86, 0.7, 1.6), (cx + i * 1.9, cy + 0.45, 2.9), cmat, bev=0.25)         # back cushions
    for i in range(4):
        co.box((0.25, 0.25, 0.3), (cx + (-3.4 if i % 2 else 3.4), cy + (-1.2 if i < 2 else 1.2), 0.15),
               mat((50, 36, 26), 0.6))
    co.build('couch', R)
    # coffee table + rug
    tb = MB()
    tw = mat((96, 64, 40), 0.55)
    tb.box((4.4, 2.2, 0.22), (2.0, 2.6, 1.39), tw, bev=0.05)
    for sx in (-1, 1):
        for sy in (-1, 1):
            tb.box((0.24, 0.24, 1.28), (2.0 + sx * 1.95, 2.6 + sy * 0.85, 0.64), tw)
    tb.box((4.0, 1.8, 0.08), (2.0, 2.6, 0.35), mat((80, 54, 34), 0.6))
    tb.build('coffee_table', R)
    rug = mat((140, 120, 100) if not is4b else (90, 84, 80), 0.95)
    MB().box((9.0, 7.0, 0.05), (2.0, 3.6, 0.025), rug).build('rug', R)
    # side table + lamp (east of couch), floor lamp
    sd = MB()
    sd.box((1.5, 1.5, 2.2), (6.9, 8.8, 1.1), tw, bev=0.06)
    sd.cyl(0.25, 1.0, (6.9, 8.8, 2.7), mat((200, 196, 186), 0.5), n=10)
    S.parts['lamp_m'] = lamp_mat((255, 206, 140), 3.0, name='apt_lamp_m')
    sd.cyl(0.75, 1.0, (6.9, 8.8, 3.7), S.parts['lamp_m'], n=12, r2=0.5)
    sd.build('side_table', R)
    # bookshelf on the west wall, south part
    bs = MB()
    bs.box((1.2, 3.6, 6.0), (AX0 + 0.6, -3.5, 3.0), mat((80, 56, 38), 0.6))
    rng = np.random.default_rng(3)
    for sh in range(4):
        z = 0.7 + sh * 1.45
        y = -5.1
        while y < -2.0:
            w = rng.uniform(0.15, 0.32)
            hh = rng.uniform(0.8, 1.15)
            bs.box((0.9, w, hh), (AX0 + 0.75, y + w / 2, z + hh / 2),
                   mat(tuple(int(c) for c in rng.choice([(150, 50, 40), (60, 80, 120), (200, 180, 120), (60, 100, 70),
                                                         (40, 40, 44)])), 0.7))
            y += w + 0.03
    bs.build('bookshelf', R)
    # kitchen beyond the west doorway (dark), window with blinds on the east wall
    kt = MB()
    kx0, kx1 = AX0 - WT, AX0 - WT - 7
    kw = mat((150, 150, 146), 0.85)
    kt.box((7, 7, 0.3), ((kx0 + kx1) / 2, 5.5, -0.15), mat((170, 170, 168), 0.6))
    kt.box((7, 7, 0.3), ((kx0 + kx1) / 2, 5.5, HC + 0.15), kw)
    kt.box((0.3, 7, HC), (kx1, 5.5, HC / 2), kw)
    kt.box((7, 0.3, HC), ((kx0 + kx1) / 2, 2.0, HC / 2), kw)
    kt.box((7, 0.3, HC), ((kx0 + kx1) / 2, 9.0, HC / 2), kw)
    kt.box((1.8, 5.0, 3.0), (kx1 + 0.9, 5.5, 1.5), mat((210, 208, 200), 0.6))           # counter
    kt.box((2.0, 2.0, 6.4), (kx1 + 1.0, 3.2, 3.2), mat((228, 228, 226), 0.4))           # fridge
    kt.build('kitchen', R)
    wx = AX1 + WT
    sky = tex_mat('apt_sky', _sky_img, emit=1.0)
    S.parts['sky_m'] = sky
    quad('apt_sky', [(wx + 0.3, 1.9, 2.4), (wx + 0.3, -2.9, 2.4), (wx + 0.3, -2.9, 7.0), (wx + 0.3, 1.9, 7.0)], sky, R)
    bl = MB()
    bm_ = mat((214, 210, 196), 0.6)
    for i in range(16):
        bl.box((0.06, 4.3, 0.16), (AX1 - 0.12, -0.5, 2.75 + i * 0.26), bm_, rot=(0, 0, 0))
    bl.box((0.3, 4.6, 0.3), (AX1 - 0.12, -0.5, 6.85), trim)
    bl.box((0.4, 4.8, 0.14), (AX1 - 0.1, -0.5, 2.55), trim)
    bl.build('blinds', R)
    # wall decor: 4A framed art (+ dining chair near the door); 4B newspaper-taped mirrors
    mirrors = [((vx, AY1 - 0.05, 5.9), 0, 4.4, 2.4), ((AX1 - 0.05, -5.2, 4.6), 90, 2.0, 4.0)]
    if is4b:
        for i, ((x, y, z), yaw, w, hh) in enumerate(mirrors):
            o = None
            try:
                from . import props4b
                o = props4b.newspaper_mirror('apt_mirror%d' % i, w, hh)
            except Exception:
                nm = tex_mat('apt_news%d' % i, (lambda i=i: _news_img(seed=i)), rough=0.85)
                o = C.empty('apt_mirror%d' % i)
                MB().box((w + 0.2, 0.08, hh + 0.2), (0, 0.03, 0), mat((60, 50, 40), 0.5)).build('apt_mframe%d' % i, o)
                quad('apt_newsq%d' % i, [(-w / 2, -0.02, -hh / 2), (w / 2, -0.02, -hh / 2), (w / 2, -0.02, hh / 2),
                                         (-w / 2, -0.02, hh / 2)], nm, o)
            o.parent = R
            o.location = (x, y, z)
            o.rotation_mode = 'XYZ'
            o.rotation_euler = (0, 0, math.radians(0 if yaw == 0 else -90))
            MB().box((w + 0.24, 0.1, hh + 0.24), (0, 0.06, 0), mat((44, 40, 36), 0.5)).build('apt_mframe_b%d' % i, o)
            o.location = (x, y - (0.06 if yaw == 0 else 0), z) if yaw == 0 else (x - 0.06, y, z)
    else:
        ar = MB()
        ar.box((3.6, 0.1, 2.2), (vx, AY1 - 0.05, 5.9), mat((70, 50, 34), 0.6))
        ar.box((3.2, 0.12, 1.8), (vx, AY1 - 0.06, 5.9), mat((90, 120, 150), 0.8))
        ar.box((3.2, 0.13, 0.7), (vx, AY1 - 0.07, 5.35), mat((70, 100, 70), 0.8))
        ar.box((0.7, 0.14, 0.7), (vx + 0.8, AY1 - 0.08, 6.3), mat((240, 220, 150), 0.6))
        ar.box((1.8, 0.1, 3.8), (AX1 - 0.05, -5.2, 4.6), mat((70, 50, 34), 0.6), rot=(0, 0, 90))
        ar.box((1.5, 0.12, 3.5), (AX1 - 0.06, -5.2, 4.6), mat((150, 170, 190), 0.1, metal=0.3), rot=(0, 0, 90))
        ar.build('apt_art', R)
        try:
            from . import props4b
            ch = props4b.dining_chair('apt_chair')
        except Exception:
            ch = C.empty('apt_chair')
            cm_ = MB()
            cw = mat((150, 98, 56), 0.7)
            cm_.box((1.7, 1.7, 0.18), (0, 0, 2.11), cw)
            for x in (-0.72, 0.72):
                cm_.box((0.2, 0.2, 2.0), (x, -0.72, 1.0), cw)
                cm_.box((0.2, 0.2, 4.2), (x, 0.72, 2.1), cw)
            cm_.box((1.7, 0.2, 0.5), (0, 0.72, 3.85), cw)
            cm_.build('apt_chair_m', ch)
        ch.parent = R
        ch.location = (-1.0, -4.6, 0)
        ch.rotation_mode = 'XYZ'
        ch.rotation_euler = (0, 0, math.radians(-30))
        S.parts['chair'] = ch
    # hall glimpse beyond the entry door (seen when it opens)
    hg = MB()
    hg.box((12, 0.3, HC), (DOOR_X, AY0 - WT - 5.0, HC / 2), mat((170, 152, 120), 0.8))
    hg.box((12, 5.2, 0.3), (DOOR_X, AY0 - WT - 2.5, -0.15), mat((112, 34, 40), 0.95))
    hg.box((12, 5.2, 0.3), (DOOR_X, AY0 - WT - 2.5, HC + 0.15), mat((206, 200, 188), 0.9))
    hg.box((3.6, 0.2, 7.2), (DOOR_X, AY0 - WT - 4.8, 3.6), mat((118, 74, 44), 0.6))
    hg.build('hall_glimpse', R)
    # ceiling fixture
    S.parts['ceil_m'] = lamp_mat((255, 250, 240), 6.0, name='apt_ceil_m')
    cf = MB()
    cf.cyl(0.95, 0.35, (0.0, 1.0, HC - 0.18), S.parts['ceil_m'], n=20, r2=0.7)
    cf.cyl(1.0, 0.08, (0.0, 1.0, HC - 0.04), mat((220, 220, 220), 0.4), n=20)
    cf.build('apt_fixture', R)
    # lights
    S.parts['ceil_l'] = _light('apt_ceil', (0.0, 1.0, HC - 0.9), 1500.0, (255, 252, 244), R, radius=0.12)
    S.parts['lamp_l'] = _light('apt_lamp', (6.9, 8.8, 4.0), 260.0, (255, 196, 130), R, radius=0.5)
    S.parts['win_l'] = _light('apt_window', (AX1 + 2.0, -0.5, 4.8), 1200.0, (120, 150, 230), R, kind='AREA')
    S.parts['win_l'].data.size = 4.0
    S.parts['win_l'].rotation_mode = 'XYZ'
    S.parts['win_l'].rotation_euler = (0, math.radians(-90), 0)
    S.parts['spill_l'] = _light('apt_spill', (DOOR_X, AY0 + 0.6, 0.3), 30.0, (255, 196, 80), R, radius=0.3)
    S.parts['hall_l'] = _light('apt_hall', (DOOR_X, AY0 - WT - 2.5, 7.4), 500.0, (255, 214, 160), R, radius=0.5)
    S.parts['moon'] = _light('apt_moonfill', (0.0, 0.0, HC - 0.2), 900.0, (110, 140, 255), R, kind='AREA')
    S.parts['moon'].data.size = 12.0
    S.parts['door_fill'] = _light('apt_doorfill', (DOOR_X + 1.0, AY0 + 3.2, 5.6), 160.0, (120, 150, 255), R, radius=1.0)
    S.parts['kit_l'] = _light('apt_kitchen', (AX0 - 4.0, 5.5, 6.0), 40.0, (100, 120, 180), R, radius=0.5)
    W_ = S.w
    S.L.update(door=W_((DOOR_X, AY0, 0)), door_in=W_((DOOR_X, AY0 + 2.4, 0)),
               knob=D.world((D.W - 0.36, D.T / 2 + 0.33, 3.3)), deadbolt=D.world((D.W - 0.36, D.T / 2 + 0.12, 4.15)),
               chain_plate=D.world((D.W - 0.7, D.T / 2 + 0.02, 4.9)), chain_track=D.world((D.W + 0.55, D.T / 2 + 0.16, 4.9)),
               peephole_in=D.world((D.W / 2, D.T / 2 + 0.05, 4.75)), switch=W_((-1.6, AY0 + 0.07, 4.0)),
               couch_seat=W_((vx, 8.1, 2.03)), couch_sit_l=W_((vx - 1.9, 8.0, 0.55)),
               couch_sit_r=W_((vx + 1.9, 8.0, 0.55)), vent=W_((vx, vy, HC)), under_vent=W_((vx, 5.3, 0)),
               duct_in=W_((vx, 2.0, run_z0 + 1.2)), table_top=W_((2.0, 2.6, 1.5)), chair=W_((-1.0, -4.6, 0)),
               window=W_((AX1, -0.5, 4.7)), kitchen=W_((AX0, 5.5, 0)))
    S.CAM.update(
        door_from_room=dict(loc=W_((0.2, -2.6, 5.0)), target=W_((DOOR_X, AY0, 3.8)), lens=24),
        door_close=dict(loc=W_((-3.0, -4.8, 4.6)), target=W_((DOOR_X + 0.6, AY0, 4.2)), lens=32),
        switch_close=dict(loc=W_((0.9, -5.5, 4.7)), target=W_((-1.7, AY0, 4.0)), lens=32),
        couch_wide=dict(loc=W_((-3.0, -4.5, 5.6)), target=W_((vx, 7.5, 2.8)), lens=24),
        couch_center=dict(loc=W_((vx, 4.2, 4.6)), target=W_((vx, 8.1, 2.0)), lens=30),
        leo_low=dict(loc=W_((vx - 2.6, 0.6, 1.5)), target=W_((vx, 5.8, 6.4)), lens=22),
        hang_up=dict(loc=W_((vx + 0.3, 3.9, 4.7)), target=W_((vx, vy - 0.2, 6.7)), lens=22),
        hang_close=dict(loc=W_((vx + 0.2, 4.3, 4.8)), target=W_((vx, vy - 0.6, 6.3)), lens=30),
        room_to_door=dict(loc=W_((3.5, 2.0, 5.4)), target=W_((DOOR_X, AY0 + 1.5, 4.0)), lens=22),
        vent_up=dict(loc=W_((vx + 0.4, 3.0, 4.6)), target=W_((vx, vy, HC - 0.6)), lens=22),
        duct_in=dict(loc=W_((vx, vy + 0.6, run_z0 + 1.7)), target=W_((vx, vy - 7.0, run_z0)), lens=20),
        table_top=dict(loc=W_((0.8, 0.2, 3.4)), target=W_((2.0, 2.6, 1.5)), lens=30),
    )
    S.set_door = lambda open=0.0, rattle=0.0: (D.set(open, rattle), _apt_spill(S, S._spill, S._spill_c))
    S._spill, S._spill_c = 0.0, (255, 196, 80)
    S.set_bolt = lambda u=1.0: D.set(D._o, bolt=u)
    S.set_switch = lambda on=True: setattr(S.parts['toggle'], 'rotation_euler',
                                           (math.radians(-28 if on else 28), 0, 0))
    S.set_vent = lambda state='closed', tear=0.0: _apt_vent(S, state, tear)
    S.set_light = lambda k=1.0: (_set_light(S.parts['ceil_l'], k), C.set_emit(S.parts['ceil_m'], strength=6.0 * k + 0.02))
    S.set_lamp = lambda k=1.0: (_set_light(S.parts['lamp_l'], k), C.set_emit(S.parts['lamp_m'], strength=3.0 * k + 0.02))
    S.set_window = lambda k=1.0, col=(120, 150, 230): _apt_window(S, k, col)
    S.set_spill = lambda k=1.0, col=(255, 196, 80): _apt_spill(S, k, col)
    S.look = lambda name, t=0.0: _apt_look(S, name, t)
    D._o = 0.0
    _orig = D.set

    def _dset(open=0.0, rattle=0.0, bolt=None, key=None):
        D._o = open
        _orig(open, rattle, bolt, key)
    D.set = _dset
    S.set_vent('closed')
    S.set_switch(False)
    _BUILT[key] = S
    return S


def _apt_spill(S, k, col):
    """Hall light under/through the entry door: a thin warm line under the shut door; when the door opens the hall
    beyond is lit (scaled by k)."""
    S._spill, S._spill_c = k, col
    o = S.parts['door']._o
    _set_light(S.parts['spill_l'], k * (1.0 - min(1.0, o * 4)), col)
    _set_light(S.parts['hall_l'], (0.15 + k) * min(1.0, o * 3), col)


def _apt_window(S, k, col):
    _set_light(S.parts['win_l'], k, col)
    S.parts['sky_m'].node_tree.nodes['BSDF'].inputs['Emission Strength'].default_value = 0.15 + 1.0 * k


def _apt_vent(S, state, tear):
    piv = S.parts['grate_piv']
    C.show(S.parts['grate'], state != 'open')
    if state == 'closed':
        piv.rotation_euler = (0, 0, 0)
    elif state == 'dangling':          # hanging crookedly from its -X,-Y corner
        piv.rotation_euler = (math.radians(-84), math.radians(-28), math.radians(10))
    for e, sx in S.parts['flaps']:
        e.rotation_euler = (0, math.radians(sx * 38 * tear), 0)


APT_MOON = {'midnight': 1.0, 'dark_blue': 0.8, 'flashlight': 0.12}


def _apt_look(S, name, t=0.0):
    off = lambda: (S.set_light(0.0), S.set_lamp(0.0))
    _set_light(S.parts['moon'], APT_MOON.get(name, 0.0))
    _set_light(S.parts['door_fill'], APT_MOON.get(name, 0.0))
    if name == 'morning':
        S.set_light(0.0); S.set_lamp(0.0); S.set_window(2.2, (255, 244, 226)); S.set_spill(0.0)
        _set_light(S.parts['kit_l'], 3.0, (220, 230, 255))
    elif name == 'midnight':
        off(); S.set_window(0.9, (110, 140, 230)); S.set_spill(0.9 * buzz(t), (255, 186, 60))
        _set_light(S.parts['kit_l'], 0.6, (100, 120, 180))
    elif name == 'flashlight':
        off(); S.set_window(0.12, (90, 110, 200)); S.set_spill(0.0); _set_light(S.parts['kit_l'], 0.0)
    elif name == 'dark_blue':
        off(); S.set_window(1.6, (90, 120, 230)); S.set_spill(0.0); _set_light(S.parts['kit_l'], 0.5, (80, 100, 190))
    elif name == 'white_snap':
        S.set_light(1.0); S.set_lamp(0.0); S.set_window(0.0); S.set_spill(0.0); _set_light(S.parts['kit_l'], 0.0)
    else:                                   # hall_night etc: warm lamp on
        S.set_light(0.0); S.set_lamp(1.0); S.set_window(0.6); S.set_spill(0.4)
        _set_light(S.parts['kit_l'], 0.5)


# ============================================================================= beams
def _light_cone(name, length, r0, r1, color, strength, apex_fade=0.0):
    """Fake volumetric beam: open cone along -Z from the origin, bright at the apex fading to the end.
    apex_fade > 0 also fades it out near the apex (phone beam: no bright blob right at the lens)."""
    n = 24
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    rings = 6
    V, A, F = [], [], []
    for k in range(rings + 1):
        u = k / rings
        r = r0 + (r1 - r0) * u
        for i in range(n):
            V.append((math.cos(a[i]) * r, math.sin(a[i]) * r, -length * u))
            A.append((1 - u) ** 1.6 * (min(1.0, u / apex_fade) if apex_fade > 0 else 1.0))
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
    """Glowing beam from apex toward target (pair it with a spot light for the actual light)."""
    from mathutils import Vector
    d = Vector(target) - Vector(apex)
    o = _light_cone(name, d.length, r0, r1, color, strength)
    o.parent = parent
    o.location = apex
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = (-d).to_track_quat('Z', 'Y')
    return o
