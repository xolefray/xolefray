"""props4b.py - small blocky props for the apartment_4b shots (R6 scale: an avatar is ~5.2 tall, a hand ~1 unit).

Every builder returns a ROOT EMPTY placed at the prop's origin, and takes a `name` so several can exist:
  held props     -> origin at the grip point (the body is built around it; long axis along -Z where it has one)
  resting props  -> origin at the base point (bottom of the object, sits on furniture at z=0)
Move the root with .location, or parent it to a hand with rig.Avatar.hold(root, 'r').

    brass_key(name)                  origin = bow centre, ~0.65 long along -Z, flat in XZ (face -Y)
    glasses_broken(name)             origin = bridge point on the table; two halves, ~2.0 across, frames z 0..0.08
    glasses_whole(name)              origin = bridge point on the table
    recorder(name, blink=1.0)        origin = body centre, 0.7 x 0.25 x 1.2 (tall axis Z, speaker face -Y)
    set_recorder_led(obj, value)     0..1 emission on the red LED
    phone(name, state='off')         origin = body centre, 0.55 x 0.08 x 1.1 (screen face -Y, back +Y)
    set_phone_screen(obj, state)     state: 'off' | 'flashlight' | 'battery1' | 'call'
    phone_flashlight(obj)            the SpotLight child, points out of the BACK (+Y); returned for aiming
    vent_grate(name)                 origin = centre of the face, 2.2 x 0.12 x 2.2 (face -Y)
    vent_screws(name)                origin = base centre of a row of 4 screws along X, 1.4 wide
    envelopes(name)                  origin = centre of the stack, 0.9 x 0.6 x 0.09 (flat, held)
    dining_chair(name)               origin = floor centre, seat top 2.2, back top 4.2, faces -Y
    black_bag(name)                  origin = centre of the handle bar, body ~1.5 long along X
    slide_chain(name, closed=1.0)    origin = centre of the brass track (~1.5 wide); closed 1 = knob seated
    newspaper_mirror(name, w, h)     origin = centre of the face (face -Y), depth 0.06
"""
import math
import os

import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from blk import core as C
from blk.core import MB, mat, lamp_mat, set_emit, pil_to_image, image_mat, textured_quad

_HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PHONE_STATES = ('off', 'flashlight', 'battery1', 'call')
PHONE_W, PHONE_H, PHONE_T = 0.55, 1.1, 0.08


# ----------------------------------------------------------------------------- helpers
def _font(size):
    for p in (os.path.join(_HERE, 'fonts', 'DejaVuSans-Bold.ttf'),
              '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
              os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'arialbd.ttf')):
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


def _root(name, loc=(0, 0, 0)):
    return C.empty(name, loc=loc)


def _child(root, role):
    for c in root.children:
        if c.get('role') == role:
            return c
    raise ValueError('%s has no %r part' % (root.name, role))


def _brass(emit=0.12):
    return mat((196, 152, 62), 0.28, emit=emit, emit_color=(255, 205, 110), metal=0.9)


# ----------------------------------------------------------------------------- brass key
def brass_key(name='key'):
    """Bow (ring of blocks) centred on the origin, shaft and two teeth running down -Z."""
    root = _root(name)
    m = _brass()
    mb = MB()
    R, n = 0.12, 10
    for i in range(n):
        a = 2 * math.pi * i / n
        mb.box((0.075, 0.05, 0.075), (R * math.cos(a), 0, R * math.sin(a)), m)
    mb.box((0.07, 0.05, 0.38), (0, 0, -0.31), m)                 # shaft
    mb.box((0.07, 0.05, 0.08), (0.07, 0, -0.42), m)              # teeth
    mb.box((0.07, 0.05, 0.08), (0.07, 0, -0.50), m)
    mb.build(name + '_body', root)
    return root


# ----------------------------------------------------------------------------- glasses
FRAME_C = (24, 24, 28)
LENS_C = (86, 108, 116)


def _glasses_half(mb, sign, fr, gl, broken):
    """One lens (sign -1 left, +1 right) in the XY plane with its frame and a temple running back (+Y)."""
    W, H, T, D, gap = 0.95, 0.62, 0.1, 0.08, 0.06
    cx = sign * (gap + W / 2)
    mb.box((W, T, D), (cx, H / 2 - T / 2, D / 2), fr)                      # top bar
    mb.box((W, T, D), (cx, -H / 2 + T / 2, D / 2), fr)                     # bottom bar
    mb.box((T, H, D), (cx + sign * (W / 2 - T / 2), 0, D / 2), fr)         # outer bar
    if broken:
        # inner bar snapped: a skewed stub, plus a loose shard by the break
        mb.box((T, H * 0.75, D), (cx - sign * (W / 2 - T / 2), -0.05, D / 2), fr, rot=(0, 0, -sign * 18))
        mb.box((0.07, 0.07, D), (sign * (gap - 0.01), H / 2 - 0.13, D / 2), fr, rot=(0, 0, sign * 30))
    else:
        mb.box((T, H, D), (cx - sign * (W / 2 - T / 2), 0, D / 2), fr)
    mb.box((W - 2 * T, H - 2 * T, 0.02), (cx, 0, D / 2), gl)              # lens
    mb.box((0.07, 1.3, 0.05), (cx + sign * (W / 2 - T / 2), H / 2 + 0.65, 0.05), fr)   # temple


def glasses_broken(name='glasses'):
    """Thick black-rimmed glasses snapped at the bridge: two halves lying on the table, slightly apart."""
    root = _root(name)
    fr = mat(FRAME_C, 0.35)
    gl = mat(LENS_C, 0.1, alpha=0.3)
    a = MB()
    _glasses_half(a, -1, fr, gl, True)
    ha = a.build(name + '_left', root, loc=(-0.04, -0.03, 0.0))
    ha.rotation_euler = (0, 0, math.radians(7))
    b = MB()
    _glasses_half(b, 1, fr, gl, True)
    hb = b.build(name + '_right', root, loc=(0.12, 0.16, 0.0))
    hb.rotation_euler = (0, 0, math.radians(-16))
    return root


def glasses_whole(name='glasses'):
    root = _root(name)
    fr = mat(FRAME_C, 0.35)
    gl = mat(LENS_C, 0.1, alpha=0.3)
    mb = MB()
    _glasses_half(mb, -1, fr, gl, False)
    _glasses_half(mb, 1, fr, gl, False)
    mb.box((0.14, 0.06, 0.05), (0, 0.12, 0.06), fr)                        # bridge
    mb.build(name + '_body', root)
    return root


# ----------------------------------------------------------------------------- recorder
def recorder(name='recorder', blink=1.0):
    root = _root(name)
    body = mat((120, 122, 128), 0.5)
    dark = mat((34, 34, 38), 0.6)
    slat = mat((74, 76, 82), 0.5)
    btn = mat((70, 70, 76), 0.4)
    mb = MB()
    mb.box((0.7, 0.25, 1.2), (0, 0, 0), body, bev=0.05)
    mb.box((0.5, 0.02, 0.6), (0, -0.135, -0.15), dark)                     # speaker grille plate
    for k in range(6):
        mb.box((0.46, 0.025, 0.03), (0, -0.145, -0.42 + k * 0.1), slat)
    mb.box((0.2, 0.14, 0.08), (-0.12, 0, 0.64), btn)                       # record button on top
    mb.build(name + '_body', root)
    led = MB().box((0.08, 0.03, 0.08), (0, 0, 0), lamp_mat((255, 40, 30), 0.0, name=name + '_led_mat'))
    led_o = led.build(name + '_led', root, loc=(0.2, -0.13, 0.45))
    led_o['role'] = 'led'
    set_recorder_led(root, blink)
    return root


def set_recorder_led(obj, value):
    v = max(0.0, min(1.0, float(value)))
    led = _child(obj, 'led')
    set_emit(led.data.materials[0], strength=14.0 * v)
    return led


# ----------------------------------------------------------------------------- phone
def _battery_img(w=512, h=1024):
    im = Image.new('RGBA', (w, h), (6, 6, 8, 255))
    d = ImageDraw.Draw(im)
    red = (235, 38, 30, 255)
    d.rounded_rectangle([130, 300, 382, 720], radius=34, outline=red, width=26)   # battery body
    d.rectangle([205, 250, 307, 300], fill=red)                                    # terminal nub
    d.rectangle([150, 650, 362, 712], fill=red)                                    # 1 percent sliver
    f = _font(230)
    txt = '1%'
    bb = d.textbbox((0, 0), txt, font=f)
    tw = bb[2] - bb[0]
    d.text(((w - tw) / 2 - bb[0], 780 - bb[1]), txt, font=f, fill=(245, 245, 245, 255))
    return im


def _call_img(w=512, h=1024):
    s = (np.arange(h) / (h - 1))[:, None, None]
    top, bot = np.array([28, 96, 104.0]), np.array([4, 10, 12.0])
    arr = np.broadcast_to(top * (1 - s) + bot * s, (h, w, 3)).astype(np.uint8)
    im = Image.fromarray(arr, 'RGB')
    d = ImageDraw.Draw(im)
    d.text((w / 2, 230), 'MOM', font=_font(120), fill=(240, 240, 240), anchor='mm')
    d.text((w / 2, 360), 'incoming call', font=_font(44), fill=(170, 210, 214), anchor='mm')
    d.ellipse([w / 2 - 230 - 90, 780 - 90, w / 2 - 230 + 90, 780 + 90], fill=(70, 220, 110))
    d.ellipse([w / 2 + 230 - 90, 780 - 90, w / 2 + 230 + 90, 780 + 90], fill=(230, 60, 50))
    return im


def phone(name='phone', state='off'):
    root = _root(name)
    body = mat((30, 31, 36), 0.35, metal=0.2)
    mb = MB().box((PHONE_W, PHONE_T, PHONE_H), (0, 0, 0), body, bev=0.03)
    mb.cyl(0.07, 0.03, (-0.14, PHONE_T / 2 + 0.01, 0.36), mat((150, 150, 156), 0.25, metal=0.8), rot=(90, 0, 0), n=10)
    mb.box((0.06, 0.01, 0.06), (0.14, PHONE_T / 2 + 0.005, 0.36), mat((230, 230, 225), 0.3))   # back flash eye
    mb.build(name + '_body', root)

    scr = textured_quad(name + '_screen', 0.47, 0.95, mat((5, 5, 6), 0.3), root,
                        loc=(0, -PHONE_T / 2 - 0.004, 0.0))
    scr['role'] = 'screen'
    k = scr.name
    mats = {
        'off': mat((5, 5, 6), 0.3, name=k + '_off'),
        'flashlight': mat((26, 27, 30), 0.4, emit=0.22, emit_color=(150, 152, 160), name=k + '_flashlight'),
        'battery1': image_mat(pil_to_image(_battery_img(), k + '_batt_img'), k + '_battery1', emit=1.0),
        'call': image_mat(pil_to_image(_call_img(), k + '_call_img'), k + '_call', emit=0.9),
    }
    for s, m in mats.items():
        scr['mat_' + s] = m.name

    fl = C.light(name + '_flash', 'SPOT', loc=(0.12, PHONE_T / 2 + 0.03, 0.36), energy=0.0,
                 color=(255, 255, 255), spot=25.0, blend=0.15, radius=0.05, shadow=False, parent=root)
    fl.rotation_mode = 'XYZ'
    fl.rotation_euler = (math.radians(90), 0, 0)      # spot looks along -Z; +90 about X turns it to +Y (back)
    fl['role'] = 'flash'

    set_phone_screen(root, state)
    return root


def set_phone_screen(obj, state):
    if state not in PHONE_STATES:
        raise ValueError('phone state must be one of %s' % (PHONE_STATES,))
    scr = _child(obj, 'screen')
    scr.data.materials[0] = bpy.data.materials[scr['mat_' + state]]
    fl = _child(obj, 'flash')
    fl.data.energy = 900.0 if state == 'flashlight' else 0.0
    return scr


def phone_flashlight(obj):
    return _child(obj, 'flash')


# ----------------------------------------------------------------------------- vent grate and screws
def vent_grate(name='vent'):
    root = _root(name)
    steel = mat((186, 190, 196), 0.35, metal=0.8)
    dark = mat((28, 28, 32), 0.8)
    mb = MB()
    mb.box((2.0, 0.04, 2.0), (0, 0.07, 0), dark)                           # dark void behind the louvres
    mb.box((2.2, 0.12, 0.2), (0, 0, 1.0), steel)
    mb.box((2.2, 0.12, 0.2), (0, 0, -1.0), steel)
    mb.box((0.2, 0.12, 1.8), (1.0, 0, 0), steel)
    mb.box((0.2, 0.12, 1.8), (-1.0, 0, 0), steel)
    for k in range(9):
        mb.box((1.8, 0.12, 0.09), (0, 0, -0.8 + k * 0.2), steel, rot=(25, 0, 0))   # tilted slats
    mb.build(name + '_body', root)
    return root


def vent_screws(name='screws'):
    root = _root(name)
    steel = mat((200, 202, 206), 0.3, metal=0.9)
    slot = mat((40, 40, 44), 0.6)
    mb = MB()
    for i in range(4):
        x = (i - 1.5) * 0.44
        mb.cyl(0.1, 0.06, (x, 0, 0.03), steel, n=10)
        mb.box((0.15, 0.025, 0.035), (x, 0, 0.065), slot)
    mb.build(name + '_body', root)
    return root


# ----------------------------------------------------------------------------- envelopes
def envelopes(name='envelopes'):
    """Four envelopes in a stack, each lying in the XZ plane (face toward -Y, so the front one reads to a -Y camera);
    stacked along Y. Origin = centre of the stack. The front envelope carries a red wax seal."""
    root = _root(name)
    mb = MB()
    paper = [(242, 240, 232), (236, 234, 226), (246, 245, 240), (232, 230, 222)]
    ang = [-5, 3, -2, 6]
    off = [(0.02, 0.01), (-0.03, -0.02), (0.01, 0.03), (-0.02, 0.0)]     # (x, z) jitter per envelope
    for i in range(4):
        mb.box((0.9, 0.02, 0.6), (off[i][0], -0.045 + i * 0.03, off[i][1]), mat(paper[i], 0.85), rot=(0, ang[i], 0))
    mb.box((0.14, 0.03, 0.14), (0.25, -0.075, 0.15), mat((170, 30, 30), 0.5), rot=(0, 8, 0))   # red wax seal
    mb.build(name + '_body', root)
    return root


# ----------------------------------------------------------------------------- dining chair
def dining_chair(name='chair'):
    root = _root(name)
    wood = mat((150, 98, 56), 0.7)
    dark = mat((96, 60, 36), 0.7)
    seat_top, seat_t = 2.2, 0.18
    mb = MB()
    mb.box((1.7, 1.7, seat_t), (0, 0, seat_top - seat_t / 2), wood, bev=0.03)
    for x in (-0.72, 0.72):
        mb.box((0.2, 0.2, seat_top - seat_t), (x, -0.72, (seat_top - seat_t) / 2), wood)   # front legs
        mb.box((0.2, 0.2, 4.2), (x, 0.72, 2.1), wood)                                       # back legs to 4.2
        mb.box((0.12, 1.44, 0.12), (x, 0, 0.45), dark)                                      # floor stretchers
    mb.box((1.7, 0.2, 0.5), (0, 0.72, 3.85), wood, bev=0.03)                                # top rail
    mb.box((1.44, 0.14, 0.18), (0, 0.72, 2.85), dark)                                       # mid rail
    for x in (-0.45, 0.0, 0.45):
        mb.box((0.16, 0.12, 0.7), (x, 0.72, 3.25), wood)                                    # back slats
    mb.build(name + '_body', root)
    return root


# ----------------------------------------------------------------------------- black bag
def black_bag(name='bag'):
    root = _root(name)
    cloth = mat((22, 22, 25), 0.9)
    strap = mat((40, 40, 44), 0.7)
    zip_m = mat((150, 150, 156), 0.3, metal=0.8)
    mb = MB()
    mb.cyl(0.42, 1.5, (0, 0, -0.6), cloth, rot=(0, 90, 0), n=12)           # duffel body along X
    mb.box((0.9, 0.12, 0.12), (0, 0, 0.0), strap, bev=0.03)                 # handle bar, grip at origin
    mb.box((0.12, 0.12, 0.22), (-0.36, 0, -0.11), strap)
    mb.box((0.12, 0.12, 0.22), (0.36, 0, -0.11), strap)
    mb.box((1.3, 0.1, 0.03), (0, 0, -0.17), zip_m)                          # zip seam on top
    mb.build(name + '_body', root)
    return root


# ----------------------------------------------------------------------------- door slide chain
def slide_chain(name='slide_chain', closed=1.0):
    root = _root(name)
    br = _brass()
    dark = mat((46, 34, 22), 0.6)
    u = max(0.0, min(1.0, float(closed)))
    A = np.array([-0.62, -0.06, 0.0])                          # fixed bracket end of the chain
    K_in = np.array([0.42, -0.06, 0.0])                        # knob seated in the track
    K_out = np.array([0.12, -0.42, -0.9])                      # knob dropped out, hanging
    K = K_out + (K_in - K_out) * u
    ctrl = (A + K) / 2 + np.array([0.0, 0.0, -0.35 * (1 - u)])  # chain sags when loose
    N = 7
    mid = []
    for i in range(1, N + 1):
        t = i / (N + 1)
        mid.append((1 - t) ** 2 * A + 2 * (1 - t) * t * ctrl + t * t * K)
    seq = [A] + mid + [K]
    mb = MB()
    mb.box((1.5, 0.08, 0.4), (0, 0, 0), br, bev=0.02)                       # track plate
    mb.box((1.1, 0.02, 0.1), (0, -0.05, 0), dark)                            # slot
    mb.box((0.14, 0.14, 0.14), tuple(A), br)                                 # fixed bracket
    for i in range(1, len(seq) - 1):
        d = seq[i + 1] - seq[i - 1]
        th = math.degrees(math.atan2(d[0], d[2]))
        mb.box((0.05, 0.03, 0.2), tuple(seq[i]), br, rot=(0, th, 0))         # chain links
    mb.cyl(0.13, 0.1, tuple(K), br, rot=(90, 0, 0), n=10)                    # knob disc
    mb.box((0.1, 0.08, 0.1), tuple(K + np.array([0, -0.1, 0])), br)           # knob stub
    mb.build(name + '_parts', root)
    return root


# ----------------------------------------------------------------------------- newspaper-covered mirror
def _newsprint(seed, n=512):
    rng = np.random.default_rng(seed)
    base = np.ones((n, n, 3)) * np.array([168, 166, 160.0])
    base *= 0.9 + 0.2 * rng.random((n, n, 1))
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), 'RGB')
    d = ImageDraw.Draw(im)
    words = ['CITY', 'STORM', 'FREEZE', 'NO NEWS', 'HOLD', 'RAIL', 'LOCAL', 'MISSING', 'WINTER', 'TRAIN']
    d.rectangle([0, 0, n, 7], fill=(60, 58, 54))
    d.text((16, 16), 'THE DAILY', font=_font(44), fill=(40, 40, 40))
    colw = (n - 32) // 3
    for c in range(3):
        x0 = 16 + c * colw
        x1 = x0 + colw - 16
        y = 84
        if rng.random() < 0.7:
            d.text((x0, y), str(rng.choice(words)), font=_font(38), fill=(30, 30, 30))
        y += 56
        while y < n - 20:
            L = (x1 - x0) * (0.55 + 0.45 * rng.random())
            d.rectangle([x0, y, x0 + L, y + 5], fill=(72, 70, 66))
            y += 11
            if rng.random() < 0.08:
                y += 22
    if rng.random() < 0.6:
        px = int(rng.uniform(40, n - 200))
        py = int(rng.uniform(260, n - 200))
        d.rectangle([px, py, px + 150, py + 120], fill=(112, 112, 110))
    return im.filter(ImageFilter.GaussianBlur(0.6))


def newspaper_mirror(name='mirror', w=1.8, h=2.6):
    root = _root(name)
    slab_m = mat((34, 34, 38), 0.25, metal=0.4)
    tape_m = mat((212, 196, 150), 0.7)
    MB().box((w, 0.06, h), (0, 0, 0), slab_m).build(name + '_slab', root)
    tex = [pil_to_image(_newsprint(s), '%s_news%d' % (name, s)) for s in range(3)]
    rng = np.random.default_rng(3)
    k = 0
    # six overlapping sheets, 2 columns x 3 rows, each big enough to overlap its neighbours
    for r, zf in enumerate((-0.33, 0.0, 0.33)):
        for c, xf in enumerate((-0.25, 0.25)):
            m = image_mat(tex[(r * 2 + c) % 3], '%s_sheet%d' % (name, k))
            x = xf * w + rng.uniform(-0.03, 0.03) * w
            z = zf * h + rng.uniform(-0.03, 0.03) * h
            textured_quad('%s_sheet%d' % (name, k), 0.7 * w, 0.42 * h, m, root,
                          loc=(x, -0.035 - 0.001 * k, z), rot=(0, float(rng.uniform(-6, 6)), 0))
            k += 1
    tp = MB()
    for fx, fz, a in ((-0.36, 0.40, 35), (0.40, -0.36, -32), (0.30, 0.42, 40), (-0.05, 0.0, 60), (-0.42, -0.42, -40)):
        tp.box((0.55, 0.02, 0.14), (fx * w, -0.05, fz * h), tape_m, rot=(0, a, 0))   # tape strips
    tp.build(name + '_tape', root)
    return root
