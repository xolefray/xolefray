"""props_ss.py - props for the static-shock film: SWAT van, glass box on a cart, sock dust, wool sock,
blanket cocoon, streetlight, exploding phone. Same builder pattern as props.py / props_misc.py.

CONTRACT
    prop(name, m=None, pos=None, rot=(0,0,0), scale=1.0, t=0.0, **kw) -> [engine items]
        placement: a 4x4 'm' OR pos + rot (yaw, pitch, roll) [+ uniform or (sx,sy,sz) scale], as props.prop.
        't' (seconds) is accepted for animation; cocoon and glass_box also read it (see below).
    PROP_NAMES                              tuple of every name prop() accepts
    glass_hole(pos, rot=(0,0,0)) -> (x,y,z) world centre of the glass_box hole (on the front pane surface)
    cocoon_face_m(pos, yaw=0.0) -> 4x4     where a head centre goes so the face shows through the cocoon gap

PROPS (sizes in world units; avatar = 5.2 tall; front = +Z)
    van          origin bottom centre, 6.5 long (X), 3.0 tall (+0.3 light bar), 2.8 wide. Cab at +X.
                 kw charred=0..1   body to sooty black-grey, yellow stripe to dull brown, lights off,
                                   windows crack (0.5..1), light bar dead
                 kw doors_open=0..1  rear doors swing out (0..100 deg)
    glass_box    origin bottom centre of the cart. Cart 1.0 tall (casters, deck, push handle at the back),
                 glass 2.6 x 5.8 x 2.6 on top (glass y 1.0..6.8). Pale glass panes with white frame bars.
                 A round hole in the front pane at 3.4 above the cart top (y 4.4).
                 kw glow=0..1     blue light filling the box (emit + inner glow)
                 kw shake=amp     jitter of the glass (world units, driven by t; the cart stays still)
    sock_dust    origin bottom centre, ~0.9 wide x 0.35 tall at k=1; flat grey ash at k=0.
                 kw k=0..1 (default 1), smoke wisps above k>0.3
    wool_sock    cream wool sock lying on the ground, ~1.3 long (leg along -Z, foot toward +X).
                 kw dissolve=0..1  shrinks, greys, four fluff chunks fly off from 0.35 on
    cocoon       origin bottom centre, 3.2 wide x 6.0 tall, 12 layered plaid fleece blankets, face gap
                 at y 4.2 on the front (+Z, gap 1.4 wide x 1.3 tall). kw shuffle=time (default t): a bob and
                 wiggle at ~3 Hz about the origin. The caller must move the head with the same shuffle value
                 (use cocoon_face_m, then add the same wobble; cocoon_face_m itself is the static pose).
    streetlight  origin bottom centre, pole 7.6 to the arm top, lamp head at x 1.7, y 7.7 (arm to +X).
                 kw lit=0..1 bulb emit + glow sprite.
    phone_boom   origin = PHONE CENTRE. A 'teal' phone (props 'phone', ~0.75 x 1.35 x 0.14).
                 kw k=0..1: 0..0.3 screen cracks and glows white; 0.3..0.6 phone swells (1.0 -> 1.4);
                 0.6..1 breaks into 6 flying pieces (deterministic offsets, gravity). Caller adds smoke.

SHEET / TEST: tests/props/sheet.py -> tests/props/sheet.png
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine import rot_x, rot_y, rot_z, trans, mat_trs, scale_m
import props as P

S = 2                                    # supersample for PIL textures (downsampled at the end)
SEED = 20261208
_TEX = {}

PROP_NAMES = ('van', 'glass_box', 'sock_dust', 'wool_sock', 'cocoon', 'streetlight', 'phone_boom')

# ----------------------------------------------------------------- palette
BODY = (34, 34, 40)
SOOT = (74, 72, 70)
CHASSIS = (24, 24, 28)
BUMPER = (58, 58, 64)
STRIPE = (250, 200, 30)
STRIPE_DULL = (70, 46, 26)
GLASS = (40, 72, 124)
GLASS_SOOT = (16, 16, 20)
WHEEL = (22, 22, 26)
HUB = (172, 174, 182)
RED = (236, 40, 44)
RED_DARK = (74, 22, 24)
BLUE = (40, 110, 255)
BLUE_DARK = (22, 32, 74)
LAMP_ON = (255, 246, 214)
LAMP_OFF = (82, 82, 86)
TAIL = (200, 32, 36)

STEEL = (168, 174, 184)
STEEL_HI = (208, 214, 224)
CART_CASTER = (40, 40, 46)
GLASS_TINT = (170, 226, 255)
GLASS_EDGE = (238, 249, 255)

ASH = (150, 150, 150)
ASH_DARK = (118, 116, 116)
ASH_FLAKE = (92, 90, 90)
ASH_FLAKE2 = (70, 68, 68)

WOOL = (244, 236, 214)
WOOL_RIB = (222, 212, 192)
WOOL_GREY = (150, 148, 146)

LAMP_STREET = (255, 240, 180)
POLE = (150, 156, 166)
POLE_HI = (196, 202, 212)

PHONE_TEAL = (40, 190, 205)

COCOON_COLS = [
    (230, 60, 60), (250, 140, 40), (250, 210, 50), (120, 210, 70),
    (40, 190, 180), (60, 120, 240), (150, 90, 230), (255, 120, 180),
    (245, 245, 240), (40, 60, 140), (120, 230, 190), (255, 170, 120),
]

COCOON_CREAM = (246, 240, 226)
SCORCH = (60, 58, 58)
FACE_Y, FACE_Z = 4.2, 0.9                # cocoon: head centre inside the face gap
COCOON_GAP_Y0, COCOON_GAP_Y1 = 3.55, 4.85
COCOON_GAP_HALF = 0.7                    # gap is 1.4 wide


# ----------------------------------------------------------------- helpers
def _mix(a, b, k):
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def _smooth(x):
    x = P._clamp(x)
    return x * x * (3.0 - 2.0 * x)


def _font(size):
    try:
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(size))
    except OSError:
        try:
            return ImageFont.load_default(size=int(size))
        except TypeError:
            return ImageFont.load_default()


def _fit_font(text, max_w, max_h, start=400):
    size = int(start)
    while size > 8:
        f = _font(size)
        l, t, r, b = f.getbbox(text)
        if (r - l) <= max_w and (b - t) <= max_h:
            return f
        size -= 2
    return _font(8)


def _rng(*ids):
    """One RNG per piece: seeded from the film seed and the piece ids. Draw unconditionally."""
    return np.random.default_rng([SEED] + [int(i) for i in ids])


def _rgba(col, a=255):
    return tuple(int(c) for c in col) + (int(a),)


# ----------------------------------------------------------------- textures (cached)
def _swat_img(q):
    """'SWAT' lettering, white with a red outline, greying with the charred level q = 0..4."""
    key = ('swat', q)
    if key in _TEX:
        return _TEX[key]
    W, H = 640 * S, 200 * S
    g = q / 4.0
    fill = _mix((246, 246, 246), (118, 118, 124), g)
    stroke = _mix((214, 30, 40), (84, 40, 40), g)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = _fit_font('SWAT', 600 * S, 168 * S)
    d.text((W / 2, H / 2 + 6 * S), 'SWAT', font=f, fill=_rgba(fill), anchor='mm',
           stroke_width=8 * S, stroke_fill=_rgba(stroke))
    out = im.resize((640, 200), Image.LANCZOS)
    _TEX[key] = out
    return out


def _crack_img(seed):
    """Dark branching cracks on transparency (for the van windows)."""
    key = ('crack', seed)
    if key in _TEX:
        return _TEX[key]
    N = 256 * S
    rng = _rng(91, seed)
    im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for c in range(7):
        ang = float(rng.uniform(0, 2 * math.pi))
        x, y = N / 2 + float(rng.uniform(-30, 30)) * S, N / 2 + float(rng.uniform(-30, 30)) * S
        pts = [(x, y)]
        for k in range(6):
            ang += float(rng.uniform(-0.5, 0.5))
            step = float(rng.uniform(22, 40)) * S
            x, y = x + math.cos(ang) * step, y + math.sin(ang) * step
            pts.append((x, y))
        d.line(pts, fill=(12, 12, 16, 236), width=3 * S, joint='curve')
        if c % 2 == 0:                                  # one short branch
            bx, by = pts[3]
            bang = ang + float(rng.uniform(0.6, 1.2))
            d.line([(bx, by), (bx + math.cos(bang) * 60 * S, by + math.sin(bang) * 60 * S)],
                   fill=(12, 12, 16, 220), width=2 * S)
    out = im.resize((256, 256), Image.LANCZOS)
    _TEX[key] = out
    return out


def _plaid_img(i):
    """Fleece plaid: base colour, light stripes one way, dark bands the other, a few checks."""
    key = ('plaid', i)
    if key in _TEX:
        return _TEX[key]
    base = COCOON_COLS[i % len(COCOON_COLS)]
    N = 128 * S
    im = Image.new('RGBA', (N, N), _rgba(base))
    d = ImageDraw.Draw(im, 'RGBA')
    light = _mix(base, (255, 255, 255), 0.45)
    dark = _mix(base, (0, 0, 0), 0.25)
    for x in range(0, N, 32 * S):                       # light stripes, vertical
        d.rectangle([x + 4 * S, 0, x + 10 * S, N], fill=_rgba(light, 150))
    for y in range(0, N, 32 * S):                       # dark bands, horizontal
        d.rectangle([0, y + 16 * S, N, y + 22 * S], fill=_rgba(dark, 150))
    for x in range(16 * S, N, 64 * S):                  # cross bands, a bit wider
        d.rectangle([x, 0, x + 6 * S, N], fill=_rgba(dark, 90))
    out = im.resize((128, 128), Image.LANCZOS)
    _TEX[key] = out
    return out


# ----------------------------------------------------------------- builders
def _van(B, t, kw):
    ch = P._clamp(float(kw.get('charred', 0.0)))
    do = P._clamp(float(kw.get('doors_open', 0.0)))
    lit = 1.0 - ch
    body = _mix(BODY, (30, 28, 28), ch)
    stripe = _mix(STRIPE, STRIPE_DULL, ch)
    glass = _mix(GLASS, GLASS_SOOT, ch)
    lamp = _mix(LAMP_ON, LAMP_OFF, ch)
    q = int(round(ch * 4))

    # chassis, bodies, cab
    B.box((6.5, 0.5, 2.8), (0, 0.5, 0), CHASSIS, bevel=False)
    B.box((4.15, 2.25, 2.8), (-1.175, 1.875, 0), body, bevel=False)          # rear box: y 0.75..3.0
    B.box((2.35, 1.65, 2.7), (2.075, 1.575, 0), body, bevel=False)           # cab: y 0.75..2.4
    B.box((0.22, 0.3, 2.9), (3.36, 0.5, 0), BUMPER, bevel=False)
    B.box((0.22, 0.3, 2.9), (-3.36, 0.5, 0), BUMPER, bevel=False)

    # glass: windshield on the cab nose, side windows
    B.box((0.06, 0.95, 2.3), (3.26, 1.9, 0), glass, bevel=False, alpha=0.9, cast=False)
    for sz in (1, -1):
        B.box((1.45, 0.72, 0.05), (2.1, 1.85, sz * 1.36), glass, bevel=False, alpha=0.9, cast=False)
        B.box((0.8, 0.55, 0.05), (0.2, 2.0, sz * 1.41), glass, bevel=False, alpha=0.9, cast=False)

    # yellow side stripe and SWAT lettering on both sides
    for sz in (1, -1):
        B.box((6.5, 0.26, 0.05), (0, 1.12, sz * 1.42), stripe, bevel=False)
        M = trans(-1.5, 2.05, sz * 1.43)
        if sz < 0:
            M = M @ rot_y(180.0)
        B._add({'kind': 'quad', 'size': (3.0, 0.94), 'img': _swat_img(q), 'tex_key': ('swat', q),
                'unlit': True, 'cast': False, 'm': B.M @ M})

    # roof light bar: dark base, red and blue lenses (emit while the van is alive)
    B.box((2.0, 0.16, 0.62), (-0.4, 3.08, 0), (30, 30, 36), bevel=False)
    B.box((0.9, 0.2, 0.5), (-0.95, 3.26, 0), _mix(RED, RED_DARK, ch), bevel=False, emit=0.9 * lit)
    B.box((0.9, 0.2, 0.5), (0.15, 3.26, 0), _mix(BLUE, BLUE_DARK, ch), bevel=False, emit=0.9 * lit)

    # headlights (front = cab nose at +X) and tail lights
    for sz in (1, -1):
        B.box((0.06, 0.26, 0.5), (3.27, 0.95, sz * 0.85), lamp, bevel=False, emit=0.95 * lit)
        B.box((0.06, 0.22, 0.42), (-3.27, 1.2, sz * 1.0), _mix(TAIL, (60, 30, 30), ch), bevel=False,
              emit=0.7 * lit)

    # rear doors, hinged at the outer rear edges, swing out toward -X
    for sz in (1, -1):
        L = B.sub(trans(-3.25, 0.75, sz * 1.4) @ rot_y(sz * 100.0 * do))
        zoff = -0.65 * sz
        L.box((0.12, 2.25, 1.3), (0, 1.125, zoff), body, bevel=False)
        L.box((0.16, 0.7, 0.8), (0, 1.6, zoff), glass, bevel=False, alpha=0.9, cast=False)

    if ch > 0.2:                                   # scorch patches
        for sz in (1, -1):
            B.box((1.6, 0.9, 0.03), (-1.0, 1.5, sz * 1.44), SCORCH, bevel=False)
            B.box((0.9, 0.6, 0.03), (1.0, 1.2, sz * 1.44), SCORCH, bevel=False)
        B.box((2.0, 0.03, 1.2), (-1.0, 3.0, 0.3), SCORCH, bevel=False)
    # wheels: axis along Z, radius 0.5, bottom at y 0
    for x in (-2.2, 2.2):
        for sz in (1, -1):
            B.cyl(0.5, 0.42, (x, 0.5, sz * 1.5), WHEEL, rot=(0, 90, 0), seg=7)
            B.cyl(0.24, 0.44, (x, 0.5, sz * 1.5), HUB, rot=(0, 90, 0), seg=7)

    # cracks on the windows once the van is charred
    cr = P._clamp((ch - 0.5) * 2.0)
    if cr > 0:
        for sz in (1, -1):
            B._add({'kind': 'quad', 'size': (1.45, 0.72), 'img': _crack_img(1), 'tex_key': ('crack', 1),
                    'unlit': True, 'cast': False, 'alpha': cr,
                    'm': B.M @ trans(2.1, 1.85, sz * 1.39) @ (rot_y(180.0) if sz < 0 else np.eye(4))})
        B._add({'kind': 'quad', 'size': (0.95, 2.3), 'img': _crack_img(2), 'tex_key': ('crack', 2),
                'unlit': True, 'cast': False, 'alpha': cr, 'm': B.M @ trans(3.3, 1.9, 0) @ rot_y(90.0)})


def _glass_box(B, t, kw):
    glow = P._clamp(float(kw.get('glow', 0.0)))
    amp = float(kw.get('shake', 0.0))
    W, D, H = 2.6, 2.6, 5.8
    FZ = D / 2                       # front pane z
    y0, y1 = 1.0, 1.0 + H            # glass bottom (cart top) and top
    yc = (y0 + y1) / 2
    HY = 1.0 + 3.4                   # hole centre height
    R = 0.36

    # ---- cart (not shaken)
    B.box((2.7, 0.14, 2.7), (0, 0.5, 0), STEEL, bevel=False)                # deck y 0.43..0.57
    B.box((2.8, 0.06, 2.8), (0, 0.97, 0), STEEL_HI, bevel=False)            # top plate y 0.94..1.0
    for sx in (-1, 1):
        for sz in (-1, 1):
            B.box((0.14, 0.37, 0.14), (sx * 1.25, 0.755, sz * 1.25), STEEL, bevel=False)
            B.box((0.16, 0.16, 0.16), (sx * 1.2, 0.38, sz * 1.2), CART_CASTER, bevel=False)   # fork
            B.cyl(0.2, 0.14, (sx * 1.2, 0.2, sz * 1.2), CART_CASTER, rot=(0, 90, 0), seg=7)
    B.box((2.8, 0.1, 0.14), (0, 0.98, -1.5), STEEL, bevel=False)           # rear crossbar
    for sx in (-1, 1):                                                    # push handle posts + bar
        B.cyl(0.07, 1.3, (sx * 1.15, 1.6, -1.5), STEEL_HI, seg=7)
    B.cyl(0.08, 2.5, (0, 2.25, -1.5), STEEL_HI, rot=(0, 0, 90), seg=7)

    # ---- glass group (shaken)
    if amp:
        dx = amp * math.sin(2 * math.pi * 17.3 * t)
        dz = amp * 0.6 * math.sin(2 * math.pi * 13.1 * t + 1.0)
        G = B.sub(trans(dx, 0, dz))
    else:
        G = B

    gl = dict(alpha=0.22, cast=False, bevel=False)
    # front pane: 13 vertical strips, each with a gap where the round hole is
    NS = 13
    sw = W / NS
    for j in range(NS):
        xc = -W / 2 + sw * (j + 0.5)
        if abs(xc) < R:
            dz_ = math.sqrt(R * R - xc * xc)
            spans = [(y0, HY - dz_), (HY + dz_, y1)]
        else:
            spans = [(y0, y1)]
        for (a, b) in spans:
            if b - a > 1e-3:
                G.box((sw, b - a, 0.03), (xc, (a + b) / 2, FZ), GLASS_TINT, **gl)
    # rim of the hole: bright white beads on a circle
    for k in range(16):
        a = 2 * math.pi * k / 16
        G.sph(0.065, (R * math.cos(a), HY + R * math.sin(a), FZ + 0.02), GLASS_EDGE, emit=0.8)
    # back, side and top panes
    G.box((W, H, 0.03), (0, yc, -FZ), GLASS_TINT, **gl)
    G.box((0.03, H, D), (-W / 2, yc, 0), GLASS_TINT, **gl)
    G.box((0.03, H, D), (W / 2, yc, 0), GLASS_TINT, **gl)
    G.box((W, 0.03, D), (0, y1, 0), GLASS_TINT, **gl)
    # frame bars: corners, top edges, bottom edges
    for sx in (-1, 1):
        for sz in (-1, 1):
            G.box((0.16, H, 0.16), (sx * W / 2, yc, sz * FZ), GLASS_EDGE, bevel=False, emit=0.35)
    for sz in (-1, 1):
        G.box((W + 0.16, 0.16, 0.16), (0, y1, sz * FZ), GLASS_EDGE, bevel=False, emit=0.35)
        G.box((W + 0.16, 0.14, 0.14), (0, y0, sz * FZ), GLASS_EDGE, bevel=False, emit=0.2)
    for sx in (-1, 1):
        G.box((0.16, 0.16, D + 0.16), (sx * W / 2, y1, 0), GLASS_EDGE, bevel=False, emit=0.35)
        G.box((0.14, 0.14, D), (sx * W / 2, y0, 0), GLASS_EDGE, bevel=False, emit=0.2)
    # inner light
    if glow > 0:
        G.box((W - 0.1, H - 0.1, D - 0.1), (0, yc, 0), (120, 210, 255), bevel=False, cast=False,
              alpha=0.1 + 0.5 * glow, emit=glow)


def _sock_dust(B, t, kw):
    k = P._clamp(float(kw.get('k', 1.0)))
    rng = _rng(11)
    rx = 0.08 + 0.27 * k                     # k=1: ~0.7 wide
    ry = 0.01 + 0.24 * k                     # k=1: ~0.25 tall
    B.sph(rx, (0, ry * 0.3, 0), ASH, sc=(1.0, ry / rx, 1.0))
    if k > 0.2:
        B.sph(rx * 0.6, (0.02, ry * 0.9, -0.02), ASH_DARK, sc=(1.0, 0.7 * ry / rx, 1.0))
    for i in range(6):                       # small lumps round the base
        a = float(rng.uniform(0, 2 * math.pi))
        dist = float(rng.uniform(0.55, 0.95))
        u = float(rng.uniform(0.0, 1.0))
        r = (0.04 + 0.04 * u) * (0.4 + 0.6 * k)
        B.sph(r, (math.cos(a) * dist * rx, r * 0.4, math.sin(a) * dist * rx),
              ASH_DARK if i % 2 else ASH, sc=(1.0, 0.7, 1.0))
    for i in range(10):                      # a few darker flakes on the surface
        a = float(rng.uniform(0, 2 * math.pi))
        dist = float(rng.uniform(0.0, 0.85))
        sz = float(rng.uniform(0.03, 0.05))
        ang = float(rng.uniform(0, 2 * math.pi))
        col = ASH_FLAKE if i % 3 else ASH_FLAKE2
        B.box((sz, 0.008, sz * 0.8), (math.cos(a) * dist * rx * 0.85, ry * (0.8 + 0.2 * dist) + 0.01,
                                      math.sin(a) * dist * rx * 0.85), col,
              rot=(0, math.degrees(ang), 0), bevel=False)


def _wool_sock(B, t, kw):
    d = P._clamp(float(kw.get('dissolve', 0.0)))
    col = _mix(WOOL, WOOL_GREY, d)
    rib = _mix(WOOL_RIB, (128, 126, 124), d)
    s = 1.0 - 0.4 * d                        # the sock shrinks as the chunks leave
    Sx = B.sub(scale_m(s))
    Sx.cyl(0.28, 0.78, (0, 0.3, -0.39), col, rot=(0, 90, 0), seg=7)    # leg along -Z
    Sx.cyl(0.36, 0.3, (0, 0.3, -0.75), rib, rot=(0, 90, 0), seg=7)     # ribbed cuff
    for z in (-0.86, -0.82, -0.78, -0.74, -0.70, -0.66, -0.62):
        Sx.cyl(0.37, 0.025, (0, 0.3, z), col if int(z * 100) % 2 else rib, rot=(0, 90, 0), seg=7)
    Sx.cyl(0.3, 0.7, (0.35, 0.3, 0.0), col, rot=(0, 0, 90), seg=7)      # foot toward +X
    Sx.sph(0.3, (0.7, 0.3, 0.0), col)                                   # toe
    Sx.sph(0.3, (0.0, 0.3, 0.0), col)                                   # heel corner
    # small fluffy chunks that drift off and fall
    cf = P._clamp((d - 0.3) / 0.7)
    rng = _rng(33, 1)
    for i in range(5):
        a = float(rng.uniform(0, 2 * math.pi))
        up = float(rng.uniform(0.2, 0.8))
        r = 0.15 + 0.10 * float(rng.uniform(0.0, 1.0))
        sp = float(rng.uniform(0.6, 1.1))
        base = np.array([math.cos(a) * 0.3, 0.4, math.sin(a) * 0.3 - 0.3], float)
        drift = np.array([math.cos(a) * sp, up * sp * 0.5, math.sin(a) * sp], float)
        p = base + drift * cf
        p[1] = max(p[1] - 0.5 * cf * cf, r)
        if cf > 0.0:
            B.sph(r, tuple(float(v) for v in p), _mix(WOOL, WOOL_GREY, 0.6 * cf), sc=(1.0, 0.8, 1.0))


def cocoon_wobble(t):
    """(dy, roll_deg) of the cocoon bob and wiggle at time t (about 3 Hz). Used by the prop and by
    cocoon_face_m(pos, yaw, t) so the head moves with the blanket."""
    tt = float(t)
    dy = 0.06 * (0.5 + 0.5 * math.sin(2 * math.pi * 3.0 * tt))
    roll = 2.5 * math.sin(2 * math.pi * 3.0 * tt + 0.6)
    return dy, roll


def _cocoon(B, t, kw):
    tt = float(kw['shuffle']) if kw.get('shuffle') is not None else float(t)
    dy, roll = cocoon_wobble(tt)
    W = B.sub(trans(0, dy, 0) @ rot_z(roll))
    RED_C, TEAL_C, PURP = COCOON_COLS[0], COCOON_COLS[4], COCOON_COLS[6]
    # soft lumpy body: wide base, overlapping bulges, rounded hood (no flat top)
    W.sph(1.6, (0, 1.8, 0), RED_C, sc=(1.0, 1.05, 0.95))
    W.sph(1.45, (0.45, 3.1, -0.15), TEAL_C, sc=(1.0, 1.1, 0.95))
    W.sph(1.4, (-0.5, 3.4, 0.1), PURP, sc=(1.0, 1.0, 0.95))
    W.sph(1.25, (0.1, 4.9, 0.0), COCOON_CREAM, sc=(1.0, 0.9, 0.9))
    # diagonal blanket wraps
    W.box((2.9, 0.7, 2.5), (0.0, 2.4, 0.2), COCOON_COLS[2], rot=(0, 0, 20), bevel=False)
    W.box((2.6, 0.7, 2.3), (-0.2, 3.9, 0.0), COCOON_COLS[8], rot=(0, 0, -18), bevel=False)
    # plaid wrap strip across the front
    plaid = _plaid_img(0)
    W.box((2.5, 0.5, 0.3), (0.0, 2.7, 1.25), RED_C, rot=(0, 0, 12), bevel=False,
          tex={k: plaid for k in ('front', 'back', 'left', 'right', 'top', 'bottom')}, tex_key=('plaid', 0))
    # corner flaps sticking out
    for (x, y, z, ry_, rz, col) in [(1.3, 1.1, 0.9, 30, 25, TEAL_C), (-1.3, 1.0, 0.9, -30, -25, PURP),
                                    (1.2, 5.0, 0.9, -20, -30, COCOON_COLS[2]),
                                    (-1.2, 4.8, -0.6, 25, 20, COCOON_COLS[7])]:
        W.box((0.9, 0.14, 1.1), (x, y, z), col, rot=(0, ry_, rz), bevel=False)
    # face gap: dark oval framed by a rolled cream edge (head centre at FACE_Y)
    W.sph(0.95, (0, FACE_Y, 1.15), (40, 28, 40), sc=(1.0, 1.1, 0.2))
    for k in range(12):
        a = 2 * math.pi * k / 12
        W.sph(0.17, (math.cos(a), FACE_Y + 1.1 * math.sin(a), 1.25), COCOON_CREAM, sc=(1.0, 1.0, 0.7))


def _streetlight(B, t, kw):
    lit = P._clamp(float(kw.get('lit', 0.0)))
    B.box((1.0, 0.2, 1.0), (0, 0.1, 0), POLE, bevel=False)                  # base plate
    B.cyl(0.16, 7.3, (0, 0.2 + 3.65, 0), POLE, seg=7)          # pole, top at y 7.65
    for y in (0.8, 6.8):
        B.cyl(0.23, 0.22, (0, y, 0), POLE_HI, seg=7)
    # curved arm from the pole top out to +X
    pts = []
    for k in range(9):
        u = k / 8.0
        pts.append(np.array([1.6 * u, 7.6 + 0.45 * math.sin(u * math.pi / 2), 0.0]))
    for a, b in zip(pts[:-1], pts[1:]):
        d = b - a
        ln = float(np.linalg.norm(d))
        B.cylm(0.1, ln, P._frame_y((a + b) / 2, d) @ np.eye(4), POLE_HI, seg=7)
    # lamp head: grey dome, bulb underneath
    B.sph(0.42, (1.7, 7.95, 0), POLE, sc=(1.1, 0.55, 1.0))
    B.sph(0.2, (1.7, 7.72, 0), _mix((250, 232, 200), LAMP_STREET, lit), sc=(1.0, 0.6, 1.0),
          emit=0.4 + 0.6 * lit)
    if lit > 0:
        B.items.append(P.glow(P._xf(B.M, (1.7, 7.6, 0.0)), 1.6, LAMP_STREET, strength=lit))


def _phone_boom(B, t, kw):
    k = P._clamp(float(kw.get('k', 0.0)))
    base = B.M
    PW, PH, PD = P.PHONE_W, P.PHONE_H, P.PHONE_D
    crack_t = P._clamp(k / 0.3)
    swell = _smooth((k - 0.3) / 0.3)
    s = 1.0 + 0.4 * swell
    if k < 0.6:
        # phone centre sits at the origin; the phone prop's origin is its grip
        m = base @ scale_m(s) @ trans(0, -(PH / 2 - P.PHONE_GRIP), 0)
        B.items.extend(P.prop('phone', m=m, screen='on', glow=crack_t, color='teal'))
        Cc = P._B(base @ scale_m(s))
        if crack_t > 0:
            Cc._add({'kind': 'quad', 'size': (PW - 0.16, PH - 0.2), 'img': _crack_img(3),
                     'tex_key': ('crack', 3), 'unlit': True, 'cast': False, 'alpha': crack_t,
                     'm': Cc.M @ trans(0, 0, PD / 2 + 0.03)})
            Cc._add({'kind': 'quad', 'size': (PW - 0.16, PH - 0.2), 'img': _solid_img((255, 255, 255)),
                     'tex_key': ('white',), 'unlit': True, 'cast': False, 'alpha': 0.85 * crack_t,
                     'm': Cc.M @ trans(0, 0, PD / 2 + 0.04)})
            B.items.append(P.glow(P._xf(base, (0, 0, 0.1)), 0.9 + 0.8 * crack_t, (255, 255, 255),
                                  strength=0.9 * crack_t))
        return
    tt = P._clamp((k - 0.6) / 0.4)
    # bright white-orange flash billboard, peaking at k = 0.625
    fl = 0.0 if (k < 0.55 or k > 0.7) else 1.0 - abs(k - 0.625) / 0.075
    if fl > 0:
        B.items.append(P.glow(P._xf(base, (0, 0, 0)), 1.5, (255, 190, 110), strength=fl))
        B.items.append(P.glow(P._xf(base, (0, 0, 0)), 0.7, (255, 250, 240), strength=fl))
    for i in range(6):
        r = _rng(66, i)
        dirv = r.uniform(-1.0, 1.0, 3)
        dirv[1] = abs(dirv[1]) * 0.6 + 0.3          # mostly outward and up
        dirv = dirv / (float(np.linalg.norm(dirv)) + 1e-9)
        size = r.uniform(0.2, 0.42, 3) * 0.4          # pieces at 0.4x
        spin = r.uniform(-540, 540, 3)
        which = int(r.integers(0, 3))
        spd = float(r.uniform(0.8, 1.2))              # max travel ~1.5 by k=1
        p = dirv * spd * tt + np.array([0.0, -0.3 * tt * tt, 0.0])
        rot = (float(spin[0] * tt), float(spin[1] * tt), float(spin[2] * tt))
        col = [PHONE_TEAL, (30, 32, 40), (236, 236, 240)][which]
        size_t = (float(size[0]), float(size[1]), float(size[2]) * 0.6 + 0.02)
        B.box(size_t, tuple(float(v) for v in p), col, rot=rot, bevel=False)


_SOLID = {}


def _solid_img(col):
    key = ('solid', tuple(col))
    if key not in _SOLID:
        _SOLID[key] = Image.new('RGBA', (4, 4), _rgba(col))
    return _SOLID[key]


_BUILDERS = {
    'van': _van, 'glass_box': _glass_box, 'sock_dust': _sock_dust, 'wool_sock': _wool_sock,
    'cocoon': _cocoon, 'streetlight': _streetlight, 'phone_boom': _phone_boom,
}
assert set(_BUILDERS) == set(PROP_NAMES)


def prop(name, m=None, pos=None, rot=(0, 0, 0), scale=1.0, t=0.0, **kw):
    """Items for prop `name` placed by 4x4 m or pos/rot(yaw,pitch,roll), scaled. See module docstring."""
    if name not in _BUILDERS:
        raise ValueError('unknown prop %r (have %s)' % (name, ', '.join(PROP_NAMES)))
    B = P._B(P._place(m, pos, rot, scale))
    _BUILDERS[name](B, float(t), kw)
    return B.items


def glass_hole(pos, rot=(0, 0, 0)):
    """World xyz of the glass_box hole centre (front pane surface) for a glass_box placed at pos, rot."""
    M = mat_trs(pos, rot)
    p = M @ np.array([0.0, 1.0 + 3.4, 2.6 / 2, 1.0])
    return (float(p[0]), float(p[1]), float(p[2]))


def cocoon_face_m(pos, yaw=0.0, t=None):
    """4x4 where a HEAD CENTRE goes so the face shows through the cocoon's front gap (head centre at
    local y 4.2, z 0.9). With t given, the cocoon wobble of that time is included:
    head_m = cocoon_face_m(pos, yaw, t) is the full pose (no further wobble needed)."""
    M = mat_trs(pos, (float(yaw), 0.0, 0.0))
    if t is not None:
        dy, roll = cocoon_wobble(t)
        M = M @ trans(0, dy, 0) @ rot_z(roll)
    return M @ trans(0, FACE_Y, FACE_Z)
