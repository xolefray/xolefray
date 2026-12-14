"""props_misc.py - misc street and home props: tinfoil hat, conspiracy corkboard, loading picture,
street trash can, bandage roll, plastic spoon. Built with the same builder pattern as props.py.

CONTRACT
    prop(name, m=None, pos=None, rot=(0,0,0), scale=1.0, t=0.0, **kw) -> [engine items]
        placement: a 4x4 'm' OR pos + rot (yaw, pitch, roll) [+ uniform or (sx,sy,sz) scale], as props.prop.
        Origin and axes per prop (see below). +Y up, front = +Z. 't' (seconds) is accepted for animation hooks.
    PROP_NAMES                                          tuple of every name prop() accepts

PROPS (sizes in world units; avatar = 5.2 tall, head ~1.2 wide, fist ~1 wide)
    tinfoil_hat   ~1.25 wide at the brim, ~1.0 tall, shiny crinkled silver cone (stacked faceted tiers, crumpled tip,
                  uneven brim). origin = brim centre. kw tilt=deg (roll about the brim centre).
                  ON A HEAD: prop('tinfoil_hat', m=props.on_head(style, pose)). emit 0.15.
    corkboard     conspiracy board 4.5 wide x 3.4 panel (+ 1.6 leg height = 5.0 tall), origin = ground centre, two
                  splayed wooden legs behind. The FRONT is one 900x680 PIL texture (cork, red PAID ACTORS strip,
                  7 pinned photos, red yarn, 3 sticky notes, one circled photo). No kw. Deterministic.
    loading_pic   framed picture 1.5 wide x 1.1 tall x 0.1 thick, origin = bottom-centre edge, front = +Z.
                  Front face is one 600x440 PIL texture (dark wood border, grey-blue "LOADING..." screen, 60% bar).
    trash_can     street bin, r 0.75 body, 2.0 tall + lid 0.25 (~2.3), origin = bottom centre.
                  kw lid=0..1 tilts the lid open (hinged at the back edge, front lifts).
    bandage       white roll r 0.25, length 0.4 lying on its side (axis along Z, flat end on +Z with a red
                  cross), loose strip on the ground. origin = bottom centre.
    spoon         white plastic spoon 0.92 long lying flat along X (bowl at +X), origin = bottom centre.

SHEET / TEST: tests/misc/sheet.py (renders every prop plus the on-character recipes).
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from engine import rot_x, rot_z, trans, mat_trs
import props as P

S = 2                       # supersample factor for the PIL textures (downsampled at the end)
_TEX = {}

PROP_NAMES = ('tinfoil_hat', 'corkboard', 'loading_pic', 'trash_can', 'bandage', 'spoon')

# palette
SILVER = (226, 229, 236)
SILVER_LO = (190, 196, 206)
BOARD_WOOD = (150, 92, 46)
BOARD_WOOD_HI = (176, 116, 62)
LEG_WOOD = (128, 78, 38)
BIN = (96, 128, 112)
BIN_BAND = (64, 88, 76)
BIN_LID = (76, 104, 90)
BIN_RIM = (46, 62, 54)
ROLL = (246, 246, 240)
PLASTIC = (246, 246, 250)


# ----------------------------------------------------------------- font helpers
def _font(size):
    try:
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(size))
    except OSError:
        try:
            return ImageFont.load_default(size=int(size))
        except TypeError:
            return ImageFont.load_default()


def _fit_font(text, max_w, max_h, start=400):
    """Largest bold font whose ink box for `text` fits max_w x max_h (canvas px)."""
    size = int(start)
    while size > 8:
        f = _font(size)
        l, t, r, b = f.getbbox(text)
        if (r - l) <= max_w and (b - t) <= max_h:
            return f
        size -= 2
    return _font(8)


# ----------------------------------------------------------------- textures
CORK_W, CORK_H = 900, 680          # corkboard front texture, texture px
CARD_W, CARD_H = 150, 118          # pinned photo card
STRIP_H = 176                      # red PAID ACTORS strip

# pinned photos: (cx, cy, kind, angle deg), texture px. kind 'chest' | 'coin'
PHOTOS = [
    (150, 300, 'chest', -6),
    (352, 262, 'coin', 4),
    (596, 292, 'chest', 5),
    (790, 268, 'coin', -3),
    (250, 470, 'coin', 3),
    (520, 468, 'chest', -5),      # this one is circled in red
    (742, 484, 'chest', 6),
]
CIRCLED = 5
YARN_ORDER = [0, 4, 1, 5, 2, 6, 3]            # zig-zag path through the pins
NOTES = [                                    # (cx, cy, text, angle)
    (110, 606, '?', 6),
    (410, 384, '!!', -4),
    (640, 612, '50,000', -2),
]


def _photo_card(kind, angle):
    W, H = CARD_W * S, CARD_H * S
    im = Image.new('RGBA', (W, H), (252, 252, 248, 255))
    d = ImageDraw.Draw(im)
    pad = 9 * S
    x0, y0, x1, y1 = pad, pad, W - pad, H - pad
    cx = W / 2
    if kind == 'chest':
        d.rectangle([x0, y0, x1, y1], fill=(54, 98, 124, 255))
        bw = (x1 - x0) * 0.56
        top = y0 + (y1 - y0) * 0.26
        mid = y0 + (y1 - y0) * 0.46
        bot = y0 + (y1 - y0) * 0.80
        ol = (122, 70, 12, 255)
        d.rectangle([cx - bw / 2, mid, cx + bw / 2, bot], fill=(236, 178, 30, 255), outline=ol, width=3 * S)
        d.pieslice([cx - bw / 2, top, cx + bw / 2, mid + (mid - top)], 180, 360,
                   fill=(250, 198, 44, 255), outline=ol, width=3 * S)
        d.rectangle([cx - 4 * S, mid, cx + 4 * S, bot], fill=(120, 66, 14, 255))
        d.rectangle([cx - 7 * S, mid + (bot - mid) * 0.20, cx + 7 * S, mid + (bot - mid) * 0.55],
                    fill=(255, 236, 120, 255))
    else:
        d.rectangle([x0, y0, x1, y1], fill=(128, 70, 56, 255))
        cy = H / 2
        r = H * 0.36
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(236, 184, 28, 255), outline=(160, 96, 10, 255),
                  width=4 * S)
        r2 = r * 0.78
        d.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], outline=(255, 228, 110, 255), width=2 * S)
        s = r * 0.42                                   # the skull dot
        d.ellipse([cx - s, cy - s, cx + s, cy + s], fill=(246, 244, 236, 255))
        e = s * 0.28
        for ex in (-s * 0.38, s * 0.38):
            d.ellipse([cx + ex - e, cy - s * 0.2 - e, cx + ex + e, cy - s * 0.2 + e], fill=(30, 20, 10, 255))
        d.rectangle([cx - s * 0.45, cy + s * 0.42, cx + s * 0.45, cy + s * 0.62], fill=(246, 244, 236, 255))
    return im.rotate(angle, resample=Image.BICUBIC, expand=True)


def _paste(tex, card, cx, cy):
    """Alpha-composite card centred at texture px (cx, cy) with a soft drop shadow."""
    x0 = int(round(cx * S - card.width / 2))
    y0 = int(round(cy * S - card.height / 2))
    a = card.split()[3].filter(ImageFilter.GaussianBlur(5 * S))
    sh = Image.new('RGBA', card.size, (40, 20, 6, 0))
    sh.putalpha(a.point(lambda v: int(v * 0.45)))
    tex.alpha_composite(sh, (x0 + 4 * S, y0 + 6 * S))
    tex.alpha_composite(card, (x0, y0))


def _pin_xy(i):
    cx, cy, _, _ = PHOTOS[i]
    return cx, cy - CARD_H / 2 + 12          # pin sits at the top middle of each card (texture px)


def _corkboard_img():
    key = ('misc_cork',)
    if key in _TEX:
        return _TEX[key]
    W, H = CORK_W * S, CORK_H * S
    rng = np.random.default_rng(20261205)                    # fixed seed: same texture every run
    base = np.array((186, 136, 88), float)
    noise = rng.normal(0.0, 1.0, (H, W))
    arr = np.broadcast_to(base, (H, W, 3)) * (1.0 + 0.05 * noise)[..., None]
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(520):                                     # cork crumbs
        x = rng.uniform(0, W)
        y = rng.uniform(0, H)
        r = rng.uniform(1.2, 3.8) * S
        col = (118, 78, 44, 170) if rng.random() < 0.6 else (226, 186, 132, 150)
        d.ellipse([x - r, y - r * 0.8, x + r, y + r * 0.8], fill=col)

    # red strip with the hand-lettered headline
    strip = STRIP_H * S
    d.rectangle([0, 0, W, strip], fill=(200, 30, 40, 255))
    d.rectangle([0, strip - 6 * S, W, strip], fill=(140, 12, 22, 255))
    text = 'PAID ACTORS'
    f = _fit_font(text, 836 * S, 128 * S)
    lay = Image.new('RGBA', (W, strip), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((W / 2, strip / 2 + 4 * S), text, font=f, fill=(255, 255, 255, 255), anchor='mm',
                             stroke_width=6 * S, stroke_fill=(96, 8, 16, 255))
    lay = lay.rotate(2.0, resample=Image.BICUBIC, center=(W / 2, strip / 2))
    im.alpha_composite(lay, (0, 0))

    # pinned photos
    for (cx, cy, kind, ang) in PHOTOS:
        _paste(im, _photo_card(kind, ang), cx, cy)

    # red yarn zig-zag between the pins (4 texture px, sagging a little)
    pts = [_pin_xy(i) for i in YARN_ORDER]
    for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
        seg = []
        for k in range(25):
            u = k / 24.0
            x = ax + (bx - ax) * u
            y = ay + (by - ay) * u + 16 * 4 * u * (1 - u)     # sag
            seg.append((x * S, y * S))
        d.line(seg, fill=(196, 22, 32, 255), width=4 * S, joint='curve')

    # sticky notes
    for (cx, cy, text, ang) in NOTES:
        W2, H2 = 128 * S, 118 * S
        note = Image.new('RGBA', (W2, H2), (0, 0, 0, 0))
        nd = ImageDraw.Draw(note)
        nd.rectangle([0, 0, W2 - 1, H2 - 1], fill=(255, 226, 88, 255))
        nd.polygon([(W2, H2 - 26 * S), (W2 - 26 * S, H2), (W2, H2)], fill=(222, 186, 58, 255))
        f2 = _fit_font(text, W2 * 0.84, H2 * 0.62)
        nd.text((W2 / 2, H2 / 2 + 2 * S), text, font=f2, fill=(34, 30, 70, 255), anchor='mm')
        note = note.rotate(ang, resample=Image.BICUBIC, expand=True)
        _paste(im, note, cx, cy)

    # the circled photo: a hand-drawn red loop with a little overshoot
    cx, cy, _, _ = PHOTOS[CIRCLED]
    loop = []
    for k in range(91):
        th = math.radians(-12 + 390 * k / 90.0)
        jit = 1.0 + 0.025 * math.sin(3 * th + 0.4)
        rx = (CARD_W / 2 + 16) * jit
        ry = (CARD_H / 2 + 18) * jit
        loop.append(((cx + rx * math.cos(th)) * S, (cy + ry * math.sin(th)) * S))
    d.line(loop, fill=(226, 28, 36, 255), width=6 * S, joint='curve')

    # pins last (on top of the yarn)
    for i in range(len(PHOTOS)):
        px, py = _pin_xy(i)
        r = 9 * S
        d.ellipse([px * S - r, py * S - r, px * S + r, py * S + r], fill=(226, 40, 44, 255),
                  outline=(120, 10, 16, 255), width=2 * S)
        h = 3 * S
        d.ellipse([px * S - 4 * S, py * S - 4 * S, px * S - 4 * S + h, py * S - 4 * S + h],
                  fill=(255, 220, 220, 255))

    out = im.resize((CORK_W, CORK_H), Image.LANCZOS)
    _TEX[key] = out
    return out


def _loading_img():
    key = ('misc_loading',)
    if key in _TEX:
        return _TEX[key]
    W, H = 600 * S, 440 * S
    B0 = 36 * S                                             # wood border (canvas px)
    rng = np.random.default_rng(7)
    im = Image.new('RGBA', (W, H), (74, 44, 22, 255))
    d = ImageDraw.Draw(im)
    for _ in range(70):                                      # wood grain
        y = rng.uniform(0, H)
        x = rng.uniform(0, W)
        if rng.random() < 0.5:
            d.line([(0, y), (W, y + rng.uniform(-6, 6) * S)], fill=(56, 32, 14, 255), width=2 * S)
        else:
            d.line([(x, 0), (x + rng.uniform(-6, 6) * S, H)], fill=(96, 60, 30, 255), width=2 * S)
    # grey-blue loading screen
    iw, ih = W - 2 * B0, H - 2 * B0
    top = np.array((156, 176, 204.0))
    bot = np.array((64, 84, 116.0))
    g = np.linspace(0.0, 1.0, ih)[:, None]
    col = top + (bot - top) * g                              # (ih, 3)
    scr = np.broadcast_to(col[:, None, :], (ih, iw, 3)).copy()
    im.paste(Image.fromarray(np.clip(scr, 0, 255).astype(np.uint8), 'RGB').convert('RGBA'), (B0, B0))
    d.rectangle([B0 - 3 * S, B0 - 3 * S, W - B0 + 3 * S - 1, H - B0 + 3 * S - 1], outline=(120, 80, 44, 255),
                width=3 * S)
    # "LOADING..." in white capitals
    text = 'LOADING...'
    f = _fit_font(text, (iw - 60 * S), 86 * S)
    cxl, cyl = W / 2, B0 + 0.30 * ih
    d.text((cxl + 3 * S, cyl + 4 * S), text, font=f, fill=(40, 55, 80, 255), anchor='mm')
    d.text((cxl, cyl), text, font=f, fill=(255, 255, 255, 255), anchor='mm')
    # progress bar, 60 percent full
    bx0, bx1 = B0 + 60 * S, W - B0 - 60 * S
    by0, by1 = B0 + 0.60 * ih, B0 + 0.60 * ih + 40 * S
    d.rectangle([bx0, by0, bx1, by1], fill=(30, 44, 70, 255), outline=(255, 255, 255, 255), width=5 * S)
    inner = 6 * S
    fx = bx0 + inner + (bx1 - bx0 - 2 * inner) * 0.60
    d.rectangle([bx0 + inner, by0 + inner, fx, by1 - inner], fill=(120, 200, 255, 255))
    out = im.resize((600, 440), Image.LANCZOS)
    _TEX[key] = out
    return out


# ----------------------------------------------------------------- builders
def _tinfoil_hat(B, t, kw):
    tilt = float(kw.get('tilt', 0.0))
    S_ = B.sub(rot_z(tilt), emit=0.15)           # shiny: a little emit
    # stacked faceted tiers: (y0, y1, base radius, facets, colour, yaw). Each tier's apex sits under the next.
    # squat stacked tiers: each tier's base sits in the one below, apex hidden in the next tier
    tiers = [
        (0.00, 0.46, 0.62, 7, SILVER, 8),
        (0.30, 0.70, 0.40, 6, SILVER_LO, -14),
        (0.62, 1.00, 0.20, 5, SILVER, 22),
    ]
    for (y0, y1, r, seg, col, yaw) in tiers:
        h = y1 - y0
        S_._add({'kind': 'cone', 'radius': r, 'height': h, 'segments': seg, 'color': col,
                 'm': S_.M @ mat_trs((0, (y0 + y1) / 2, 0), (yaw, 0, 0))})
    # thin uneven brim: a slightly tilted faceted ring, plus small crumpled flaps lying along its edge
    S_.cyl(0.62, 0.04, (0, 0.02, 0), SILVER_LO, rot=(0, 4, 0), seg=9)
    rng = np.random.default_rng(5)
    for i in range(8):
        a = 2 * math.pi * i / 8 + float(rng.uniform(-0.15, 0.15))
        rr = 0.62 + float(rng.uniform(-0.01, 0.02))
        S_.box((0.2, 0.03, 0.09), (rr * math.cos(a), 0.03 + float(rng.uniform(0.0, 0.02)), rr * math.sin(a)),
               SILVER if i % 2 else SILVER_LO, rot=(-math.degrees(a) + 90, float(rng.uniform(-14, 14)), 0),
               bevel=False)
    # crumples on the cone and a dented tip
    for (a, y) in ((0.4, 0.80), (2.6, 0.66), (4.3, 0.56)):
        r = 0.2 * (1.0 - (y - 0.62) / 0.38) + 0.02
        S_.sph(0.05, (r * math.cos(a), y, r * math.sin(a)), SILVER_LO, sc=(1.0, 1.3, 1.0))
    S_.sph(0.07, (0, 1.0, 0), SILVER, sc=(1.0, 0.8, 1.0))


def _corkboard(B, t, kw):
    PW, PH = 4.5, 3.4                    # frame outside size
    yb = 1.6                             # bottom edge of the frame above the ground
    yc = yb + PH / 2                     # frame centre height (3.3)
    IW = 3.9                             # cork picture: 900x680 texture, ratio kept exactly
    IH = IW * CORK_H / CORK_W
    rx = (PW - IW) / 2
    ry = (PH - IH) / 2
    # back board and the wooden frame ring around the picture
    B.box((PW, PH, 0.10), (0, yc, -0.05), BOARD_WOOD, bevel=True)
    B.box((PW, ry, 0.14), (0, yc + PH / 2 - ry / 2, 0.0), BOARD_WOOD_HI, bevel=True)
    B.box((PW, ry, 0.14), (0, yc - PH / 2 + ry / 2, 0.0), BOARD_WOOD_HI, bevel=True)
    B.box((rx, IH, 0.14), (-PW / 2 + rx / 2, yc, 0.0), BOARD_WOOD_HI, bevel=True)
    B.box((rx, IH, 0.14), (PW / 2 - rx / 2, yc, 0.0), BOARD_WOOD_HI, bevel=True)
    # the cork front (one texture) just in front of the frame
    B._add({'kind': 'quad', 'size': (IW, IH), 'img': _corkboard_img(), 'tex_key': ('misc_cork',),
            'emit': 0.22, 'm': B.M @ trans(0, yc, 0.075)})
    # tray ledge under the picture
    B.box((PW * 0.92, 0.12, 0.24), (0, yb - 0.04, 0.14), BOARD_WOOD, bevel=True)
    # two splayed wooden legs (A-frame behind the board) and a foot plank
    for sx in (-1, 1):
        p = np.array([sx * 1.1, 0.04, -1.1])
        q = np.array([sx * 1.1, 3.2, -0.10])
        d = q - p
        B.boxm((0.2, float(np.linalg.norm(d)), 0.2), P._frame_y((p + q) / 2, d), LEG_WOOD, bevel=True)
        B.box((0.3, 0.08, 0.3), (sx * 1.1, 0.04, -1.1), LEG_WOOD, bevel=True)
    B.box((2.6, 0.12, 0.16), (0, 0.06, -1.1), LEG_WOOD, bevel=True)


def _loading_pic(B, t, kw):
    B._add({'kind': 'box', 'size': (1.5, 1.1, 0.1), 'color': (74, 44, 22), 'bevel': True,
            'tex': {'front': _loading_img()}, 'tex_key': ('misc_loading',),
            'm': B.M @ trans(0, 0.55, 0)})


def _trash_can(B, t, kw):
    lid = P._clamp(float(kw.get('lid', 0.0)))
    B.rcyl(0.75, 2.0, (0, 1.0, 0), BIN, rnd=0.07, seg=24)
    for y in (0.36, 1.64):                                   # two darker bands
        B.rcyl(0.765, 0.13, (0, y, 0), BIN_BAND, rnd=0.03, seg=24)
    # lid: slightly wider, hinged at the back top edge (positive pitch would lower the front, so negate)
    L = B.sub(trans(0, 2.0, -0.82) @ rot_x(-78.0 * lid) @ trans(0, 0.125, 0.82))
    L.rcyl(0.82, 0.25, (0, 0, 0), BIN_LID, rnd=0.06, seg=24)
    L.rcyl(0.6, 0.03, (0, 0.14, 0), BIN_RIM, rnd=0.01, seg=20)
    # small handle arch on top of the lid
    pts = [P._xf(L.M, (0, 0.125 + 0.13 * math.sin(math.pi * k / 8), 0.22 * math.cos(math.pi * k / 8)))
           for k in range(9)]
    B.items.extend(P._tube(pts, 0.045, [BIN_RIM]))


def _bandage(B, t, kw):
    R, Lz = 0.25, 0.4
    B.cyl(R, Lz, (0, R, 0), ROLL, rot=(0, 90, 0), seg=18)                    # roll, axis along Z
    for z in (-0.13, 0.13):                                                # wrap bands
        B.cyl(R + 0.006, 0.03, (0, R, z), (222, 222, 216), rot=(0, 90, 0), seg=18)
    B.box((0.12, 0.04, 0.012), (0, R, Lz / 2 + 0.006), (220, 30, 40), bevel=False)   # red cross on the end
    B.box((0.04, 0.12, 0.012), (0, R, Lz / 2 + 0.006), (220, 30, 40), bevel=False)
    B.box((0.56, 0.022, 0.14), (0.3, 0.011, 0.0), ROLL, rot=(-22, 0, 0), bevel=False)   # loose end on the floor


def _spoon(B, t, kw):
    B.box((0.66, 0.035, 0.085), (-0.12, 0.0175, 0), PLASTIC, bevel=True)              # handle
    B.sph(0.2, (0.27, 0.04, 0), PLASTIC, sc=(1.0, 0.2, 0.75))                       # bowl
    B.sph(0.12, (0.27, 0.085, 0), (255, 255, 255), sc=(1.0, 0.12, 0.6))            # shine on the bowl


_BUILDERS = {
    'tinfoil_hat': _tinfoil_hat, 'corkboard': _corkboard, 'loading_pic': _loading_pic,
    'trash_can': _trash_can, 'bandage': _bandage, 'spoon': _spoon,
}
assert set(_BUILDERS) == set(PROP_NAMES)


def prop(name, m=None, pos=None, rot=(0, 0, 0), scale=1.0, t=0.0, **kw):
    """Items for prop `name` placed by 4x4 m or pos/rot(yaw,pitch,roll), scaled. See module docstring."""
    if name not in _BUILDERS:
        raise ValueError('unknown prop %r (have %s)' % (name, ', '.join(PROP_NAMES)))
    B = P._B(P._place(m, pos, rot, scale))
    _BUILDERS[name](B, float(t), kw)
    return B.items
