"""props_leg.py - faceted props + FX for "Why does your leg fall asleep on the toilet?" (low-poly, flat-shaded).

Every function returns a list of engine items and is a pure function of its arguments (t in seconds; seeded
RNG per object, never hash()). World units: a toon person is ~5.3 tall, head ~0.95, kneecap ~0.3 wide.
Unless noted, `m=` (a 4x4) overrides pos/rot; `scale` multiplies the prop. No logos / brand names anywhere.

PROPS
    smartphone(pos, rot=(0,0,0), scale=1, m=None, screen=(90,170,255), content='feed', scroll=None, glow=1,
               night=0, text='8:59')   dark faceted slab 0.42 x 0.80 x 0.07, screen on local +Z, long axis Y.
        content 'feed' (generic social feed cards) | 'alarm' (red screen, white bell + big time `text`) |
        'blank' (flat `screen` colour). scroll = time -> the feed flicks up one card every ~0.45 s (eased) and
        the screen brightness flickers. night 0..1 adds an additive glow halo + a soft light cone off the screen.
    smartphone_in_hand(style, pose, side='r', face=True, **kw)   phone in the mitt; screen turned toward the
        head when face=True (use with toon.hold_phone(p, side, prop=False)).
    phone_on_floor(pos, yaw=0, **kw)   lying screen-up on the tiles (pos = floor point), e.g. the S09 bait slide.
    espresso_mug(pos, rot=(0,0,0), scale=1, m=None, level=1, t=0, steam=1)   big dark-brown "quadruple" mug,
        0.72 tall, origin = body centre, pour lip at local +Z, handle at local -Z, cream "x4" badge on +X.
        steam 0..1 = rising wisps (world-up, animated by t).  mug_lip(M) -> world lip point for a mug frame M.
    espresso_mug_in_hand(style, pose, side='r', tilt=0, t=0, level=1, steam=1)  at toon.mug_frame (k=tilt/125),
        scale HAND_MUG, handle toward the mitt.  mug_frame(style, pose, side, tilt), hand_mug_lip(...).
    mug_pour(style, pose, side, target=None, t, tilt=125, k=1)   tipped mug + coffee_pour(lip -> target; default
        the kneecap face). Pair with toon.tip_mug.
    business_card(pos, rot=(0,0,0), scale=1, m=None)   blocky white card 0.9 x 0.52 (lies flat, normal +Y),
        grey text lines + a small orange square.  card_at_toes(style, pose, side='r', slide=0) under the toes.
    green_bottle(pos, rot=(0,0,0), scale=1, m=None, glow=1, level=0.8)   glowing neon-green night-medicine
        bottle (0.95 tall, origin = body centre): translucent glass, glowing core, dark cap, label with a moon.
        green_bottle_in_hand(style, pose, side='r', glow=1).
    gavel(pos, rot=(0,0,0), scale=1, m=None)   origin = grip; handle along +Y, head (axis local Z) at y 0.78.
        gavel_in_hand(style, pose, side='r').  sound_block(pos, scale=1).
    handcuffs(pos, rot=(0,0,0), scale=1, m=None, k=1, spread=0.55)   two steel cuffs (ring axis local Y) on a
        chain; k 0 = jaws swung open, 1 = snapped shut.  handcuffs_on_wrists(style, pose, k=1, t=0).
    caution_tape(p0, p1, sag=0.3, width=0.28, t=None, posts=False, floor=0)   red/white segmented tape
        sagging between two world points (t -> flutter); posts=True adds striped stanchions to the floor.
    wall_clock(pos, rot=(0,0,0), scale=1, m=None, time='4:00', alarm=0, t=0, bells=False)   big readable face
        (radius 1, face on local +Z), black hands, red rim. alarm 0..1 + t = red pulsing rim/glow + shake.
    tiny_tie(pos, rot=(0,0,0), scale=1, m=None, color=TIE_RED, collar=True)   knot at origin, blade down -Y,
        front +Z, 0.34 long.          knee_tie(style, pose, side='r', dy=-0.12)
    tiny_glasses(pos, rot=(0,0,0), scale=1, m=None)   rectangular black frames, origin = bridge, faces +Z,
        0.36 wide.                    knee_glasses(style, pose, side='r', dy=-0.035)
    knee_frame(style, pose, side='r')  = toon.knee_matrix (scaled): knee joint, +Z out of the kneecap, +Y up the
        thigh; the kneecap face (brows at y ~0.07) is at local z KNEE_FACE_Z = 0.235.
FX (t = seconds since the event unless noted)
    steam(pos, t, size=1, n=3, seed=0)        rising white wisps (looping).
    coffee_pour(start, end, t, k=1, width=0.1)  arcing dark-brown stream start -> end (k 0..1 grows it).
    coffee_splash(pos, t, normal=(0,1,0), size=1, seed=0, stain=True, steam_s=4)  crown of droplets, splat
        stain, sizzle bubbles + steam.
    tear_cube(pos, t, seed=0, vel=(0,0,0), floor=0, size=0.14)   one flat blue cube: falls, bounces, scatters,
        rests, fades at ~3.2 s.   tear_stream(face_point, t, rate=7, dir=(0,0,1), floor=0, size=0.14, seed=0)
        continuous cubes from a point (or list of points), t = shot time.  eye_points(style, pose).
        tears_from_eyes(style, pose, t, floor=0, ...) = tear_stream from both eyes along the face direction.
    zzz(pos, t, n=3, size=0.5, period=2.0)   floating outlined Z's (billboards) drifting up from pos (looping).
    dust_puff(pos, t, size=1, seed=0)        tan cartoon dust cloud + pebbles (1.2 s).
    splinters(pos, t, dir=(0,0,1), n=22, size=1, seed=0, floor=0, spread=0.7)  wood shard burst (stays on
        the floor) + dust.
    glow_rays(pos, t, size=1, k=1, seed=0, core=1)   neon-white enlightenment burst: flash, spinning rays, ring,
        sparkles, a pulsing core (loops while k > 0). Knee: pos 0.5 BEHIND the knee, core 0.3.
    speed_lines(pos, dir, t, n=12, length=3, radius=1.3)   3D white streaks sliding back along -dir (world
        space, for chases). The 2D full-screen version is overlay {'kind':'fx','name':'speed'}.
    alarm_flash(pos, t, size=1)   red pulsing glow + expanding red rings (looping, 2.5 Hz).
    gavel_impact(pos, t, size=1)  white pop + flat shock ring + wood chips at the sound block (0.5 s).
SHEETS: python3 tests/props/leg_props_sheet.py [props] [fx]
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m
import toon as T
import props as P
import props_sn as S
import fx_ss as FX

# ----------------------------------------------------------------- palette
PHONE = (34, 36, 46)
PHONE_EDGE = (70, 74, 90)
SCREEN = (90, 170, 255)
MUG = (92, 50, 28)
MUG_D = (64, 34, 18)
COFFEE = (60, 32, 14)
COFFEE_HI = (150, 92, 48)
CREMA = (196, 136, 74)
CREAM = (248, 236, 210)
STEAM = (250, 250, 252)
CARD = (252, 252, 250)
CARD_LINE = (150, 154, 162)
GLASS_G = (150, 255, 150)
NEON_G = (70, 255, 90)
NEON_G_D = (20, 150, 50)
CAP_G = (20, 70, 36)
WOOD = (150, 88, 44)
WOOD_D = (104, 58, 28)
WOOD_L = (214, 160, 96)
STEEL = (200, 206, 216)
STEEL_D = (110, 116, 128)
TAPE_R = (232, 30, 40)
TAPE_W = (250, 250, 250)
TEAR = (70, 150, 255)
TEAR_HI = (160, 215, 255)
TIE_RED = (210, 30, 50)
TIE_STRIPE = (255, 210, 60)
INK = (24, 22, 28)
RAY_W = (245, 252, 255)
RAY_C = (150, 235, 255)
RAY_V = (210, 180, 255)
ALARM = (255, 40, 40)
DUST = (214, 196, 160)

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
_TEX = {}


# ----------------------------------------------------------------- helpers
def _rng(*k):
    s = 2166136261
    for v in k:
        s = ((s ^ (int(v) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    return random.Random(s)


def _v(x):
    return np.asarray(x, float)


def _unit(x):
    x = _v(x)
    n = np.linalg.norm(x)
    return x / n if n > 1e-9 else np.array([0.0, 1.0, 0.0])


def _clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def _mix(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def _M(pos, rot, scale, m):
    return (np.asarray(m, float) if m is not None else mat_trs(pos or (0, 0, 0), rot)) @ scale_m(scale)


def _pt(M, x, y, z):
    return (M @ np.array([x, y, z, 1.0]))[:3]


def _sc(M):
    return float(np.linalg.norm(M[:3, 0]))


def _loft(key, rings, shape=('ngon', 8), caps=(True, True)):
    return T._loft(('lg',) + (key if isinstance(key, tuple) else (key,)), rings, shape=shape, caps=caps)


def _mesh(geo, M, color, **kw):
    return T._mesh(geo, M, color, **kw)


def _gem(M, r, color, **kw):
    return T._mesh(T._ico(), M @ scale_m(*(r if isinstance(r, (tuple, list)) else (r, r, r))), color, **kw)


def _bar(M, a, b, r, color, n=6, **kw):
    return S._bar(M, a, b, r, color, n=n, **kw)


def _flat(M, size, color, **kw):
    return T._flat(M, size, color, **kw)


def _tquad(M, w, h, img, key, **kw):
    it = {'kind': 'quad', 'size': (float(w), float(h)), 'img': img, 'tex_key': key, 'm': M, 'cast': False}
    it.update(kw)
    return it


def _bb(pos, w, h, img, key, alpha=1.0, roll=0.0, add=True):
    it = {'kind': 'quad', 'billboard': True, 'pos': tuple(float(x) for x in pos), 'size': (float(w), float(h)),
          'img': img, 'tex_key': key, 'unlit': True, 'cast': False, 'alpha': float(_clamp(alpha)), 'roll': float(roll)}
    if add:
        it.update({'blend': 'add', 'emit': 1.0})
    return it


def _glow(pos, size, color, alpha, kind='glow', roll=0.0):
    return FX._sprite(pos, size, color, alpha, kind=kind, roll=roll)


def _blob(pos, r, color, alpha=1.0, roll=0.0, emit=0.0, unlit=False):
    return FX._blob(pos, r, color, alpha, roll=roll, emit=emit, unlit=unlit)


def _frame_to(p, fwd, up=(0, 1, 0)):
    """4x4 at p with +Z along fwd and +Y as close to `up` as possible."""
    z = _unit(fwd)
    u = _v(up)
    if abs(np.dot(z, _unit(u))) > 0.98:
        u = np.array([0.0, 0.0, 1.0]) if abs(z[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    x = _unit(np.cross(u, z))
    y = np.cross(z, x)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, _v(p)
    return M


def _seg_frame(a, b):
    """4x4 at a with +Y along a->b; returns (M, length)."""
    a, b = _v(a), _v(b)
    d = b - a
    L = float(np.linalg.norm(d))
    y = _unit(d)
    ref = np.array([0.0, 1.0, 0.0]) if abs(y[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    x = _unit(np.cross(y, ref))
    z = np.cross(x, y)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, a
    return M, L


def _font(n):
    return ImageFont.truetype(FONT, int(n))


def _cache(key, fn):
    im = _TEX.get(key)
    if im is None:
        im = fn()
        _TEX[key] = im
    return im


def _ease_out(u):
    u = _clamp(u)
    return 1 - (1 - u) ** 3


def _back(u, s=2.2):
    return T._ease_back(_clamp(u), s)


# ================================================================= smartphone
def _feed_img(off_q, tint):
    """Generic social feed (no logos). off_q = scroll offset in 1/24 card steps."""
    def make():
        W, H, CH = 200, 400, 150
        im = Image.new('RGBA', (W, H), (236, 240, 250, 255))
        d = ImageDraw.Draw(im)
        pal = [(255, 90, 120), (80, 200, 255), (255, 190, 40), (120, 220, 120), (180, 120, 255), (255, 130, 60)]
        off = off_q / 24.0 * CH
        first = int(off // CH)
        for c in range(first - 1, first + 5):
            y0 = 56 + c * CH - off
            col = pal[c % len(pal)]
            d.rounded_rectangle((12, y0, W - 12, y0 + CH - 14), 10, fill=(255, 255, 255))
            d.ellipse((20, y0 + 8, 40, y0 + 28), fill=pal[(c + 2) % len(pal)])
            d.rectangle((48, y0 + 13, 120, y0 + 22), fill=(170, 176, 188))
            d.rounded_rectangle((20, y0 + 34, W - 20, y0 + 104), 6, fill=col)
            d.polygon([(40, y0 + 100), (80, y0 + 60), (110, y0 + 88), (130, y0 + 72), (170, y0 + 100)],
                      fill=tuple(int(v * 0.75) for v in col))
            d.ellipse((150, y0 + 42, 168, y0 + 60), fill=(255, 250, 220))
            hx, hy = 30, y0 + 120
            d.ellipse((hx - 8, hy - 6, hx, hy + 2), fill=(240, 50, 70))
            d.ellipse((hx - 1, hy - 6, hx + 7, hy + 2), fill=(240, 50, 70))
            d.polygon([(hx - 8, hy), (hx + 7, hy), (hx, hy + 9)], fill=(240, 50, 70))
            d.rectangle((48, y0 + 114, 150, y0 + 122), fill=(190, 196, 206))
        d.rectangle((0, 0, W, 48), fill=tuple(tint) + (255,))
        d.rounded_rectangle((14, 14, 110, 34), 8, fill=(255, 255, 255, 235))
        d.ellipse((W - 40, 12, W - 16, 36), fill=(255, 255, 255))
        return im
    return _cache(('feed', off_q, tuple(tint)), make)


def _alarm_img(text):
    def make():
        W, H = 200, 400
        im = Image.new('RGBA', (W, H), (235, 30, 40, 255))
        d = ImageDraw.Draw(im)
        cx, cy = W // 2, 140
        d.pieslice((cx - 50, cy - 55, cx + 50, cy + 45), 180, 360, fill=(255, 255, 255))
        d.rectangle((cx - 50, cy - 6, cx + 50, cy + 30), fill=(255, 255, 255))
        d.polygon([(cx - 64, cy + 40), (cx + 64, cy + 40), (cx + 50, cy + 22), (cx - 50, cy + 22)], fill=(255, 255, 255))
        d.ellipse((cx - 13, cy + 40, cx + 13, cy + 62), fill=(255, 255, 255))
        d.ellipse((cx - 9, cy - 70, cx + 9, cy - 52), fill=(255, 255, 255))
        for s in (-1, 1):
            d.line((cx + s * 66, cy - 40, cx + s * 86, cy - 60), fill=(255, 255, 255), width=8)
            d.line((cx + s * 72, cy - 8, cx + s * 96, cy - 12), fill=(255, 255, 255), width=8)
        f = _font(62)
        d.text((cx, 280), text, font=f, fill=(255, 255, 255), anchor='mm', stroke_width=2, stroke_fill=(150, 0, 10))
        return im
    return _cache(('alarmscr', text), make)


def smartphone(pos=None, rot=(0, 0, 0), scale=1.0, m=None, screen=SCREEN, content='feed', scroll=None, glow=1.0,
               night=0.0, text='8:59'):
    M = _M(pos, rot, scale, m)
    s = _sc(M)
    w, h, d = 0.21, 0.40, 0.036
    rings = [(-h, w * 0.86, d * 0.7), (-h + 0.03, w, d), (h - 0.03, w, d), (h, w * 0.86, d * 0.7)]
    out = [_mesh(_loft('phone', rings, ('oct', 0.82, 0.5)), M, PHONE),
           _flat(M @ trans(0, 0, -d - 0.004), (w * 1.6, h * 1.7, 0.01), PHONE_EDGE),
           _gem(M @ trans(-w * 0.55, h * 0.72, -d - 0.02), 0.035, (20, 20, 24))]
    bright = 1.0
    if content == 'feed':
        off = 0.0
        if scroll is not None:
            per = 0.45
            n = math.floor(scroll / per)
            u = (scroll - n * per) / per
            off = n + _ease_out(min(1.0, u / 0.35))
            bright = 0.86 + 0.14 * abs(math.sin(scroll * 23.0 + 1.3 * n))
        img = _feed_img(int(round(off * 24)) % (24 * 6), screen)
        key = ('lgfeed', int(round(off * 24)) % (24 * 6), tuple(screen))
    elif content == 'alarm':
        img, key = _alarm_img(text), ('lgalarm', text)
        if scroll is not None:
            bright = 0.75 + 0.25 * (0.5 + 0.5 * math.sin(scroll * 2 * math.pi * 2.5))
    else:
        img = _cache(('blank', tuple(screen)), lambda: Image.new('RGBA', (8, 8), tuple(screen) + (255,)))
        key = ('lgblank', tuple(screen))
    g = _clamp(glow)
    out.append(_tquad(M @ trans(0, -0.005, d + 0.004), w * 1.72, h * 1.78, img, key, unlit=True, emit=g,
                      alpha=_clamp((0.6 + 0.4 * g) * bright)))           # alpha < 1 dims over the dark body
    if night > 0:
        gc = _mix(screen if content != 'alarm' else ALARM, (255, 255, 255), 0.45)
        c = _pt(M, 0, 0, d + 0.05)
        out.append(_glow(c, 1.6 * s, gc, 0.4 * night * bright))
        out.append(_glow(c, 0.7 * s, (255, 255, 255), 0.5 * night * bright))
        out.append(_glow(_pt(M, 0, 0, d + 0.6), 2.6 * s, gc, 0.18 * night * bright))
    return out


def smartphone_in_hand(style, pose, side='r', face=True, **kw):
    if face and hasattr(T, 'phone_frame'):
        return smartphone(m=T.phone_frame(style, pose, side), **kw)
    H = T.hand_matrix(style, pose, side)
    c = _pt(H, 0, -0.06, 0.05)
    if face:
        head = _v(T.head_center(style, pose))
        M = _frame_to(c, head - c, up=H[:3, 1] * -1 + np.array([0, 0.6, 0]))
        M = M @ trans(0, 0.12, 0)
    else:
        M = H @ trans(0, -0.08, 0.06) @ rot_x(-90)
    return smartphone(m=M, **kw)


def phone_on_floor(pos, yaw=0.0, **kw):
    p = _v(pos)
    return smartphone(m=trans(p[0], p[1] + 0.04, p[2]) @ rot_y(yaw) @ rot_x(-90), **kw)


# ================================================================= espresso mug + coffee
def _x4_img():
    def make():
        im = Image.new('RGBA', (160, 160), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse((4, 4, 156, 156), fill=CREAM + (255,), outline=(70, 36, 16, 255), width=8)
        d.text((80, 84), 'x4', font=_font(78), fill=(110, 52, 20), anchor='mm')
        return im
    return _cache('x4', make)


def _steam(pos, t, size=1.0, n=3, seed=0, alpha=0.7):
    """Rising white wisps (looping, world up)."""
    p = _v(pos)
    out = []
    for i in range(n):
        r = _rng(seed, 31, i)
        ph = r.random()
        dx, dz = r.uniform(-0.12, 0.12), r.uniform(-0.12, 0.12)
        for j in range(9):
            u = (t * 0.5 + j / 9.0 + ph) % 1.0
            y = u * 1.3 * size
            x = math.sin(u * 5.5 + i * 2.1 + t * 1.6) * 0.16 * size * (0.3 + u)
            rad = size * (0.05 + 0.08 * math.sin(math.pi * min(1.0, u * 1.2)))
            a = alpha * 0.75 * math.sin(math.pi * u) ** 0.8
            if a > 0.03 and rad > 0.01:
                out += _blob(p + np.array([dx * size + x, y, dz * size + x * 0.4]), rad, STEAM, a,
                             roll=(i * 37 + j * 53 + t * 40) % 360, emit=0.5)
    return out


steam = _steam


def espresso_mug(pos=None, rot=(0, 0, 0), scale=1.0, m=None, level=1.0, t=0.0, steam_k=1.0, steam=None):
    if steam is not None:
        steam_k = steam
    M = _M(pos, rot, scale, m)
    s = _sc(M)
    out = [_mesh(_loft('mug', [(-0.36, 0.27, 0.27), (-0.3, 0.31, 0.31), (0.3, 0.33, 0.33), (0.36, 0.33, 0.33)],
                       ('ngon', 9)), M, MUG),
           _mesh(S._annulus_geo(9, 0.8), M @ trans(0, 0.37, 0) @ rot_z(90) @ scale_m(0.05, 0.35, 0.35), CREAM),
           _mesh(_loft('mugfoot', [(-0.38, 0.25, 0.25), (-0.34, 0.27, 0.27)], ('ngon', 9)), M, MUG_D)]
    lv = _clamp(level)
    out.append(T._mesh(T._disc_geo(), M @ trans(0, 0.364, 0) @ rot_x(-90) @ scale_m(0.29, 0.29, 0.01),
                       COFFEE if lv > 0.3 else MUG_D))
    if lv > 0.3:
        out.append(T._mesh(T._disc_geo(), M @ trans(0.04, 0.368, -0.03) @ rot_x(-90) @ scale_m(0.15, 0.12, 0.01),
                           CREMA))
    # handle loop on -Z
    pts = [(0, 0.22, -0.31), (0, 0.24, -0.52), (0, 0.04, -0.6), (0, -0.16, -0.52), (0, -0.18, -0.31)]
    for a, b in zip(pts[:-1], pts[1:]):
        out.append(_bar(M, a, b, 0.065, MUG, n=6))
    for yaw in (0, 90, -90):
        out.append(_tquad(M @ rot_y(yaw) @ trans(0, 0.0, 0.322) @ rot_x(-2), 0.36, 0.36, _x4_img(), 'lg_x4'))
    if steam_k > 0:
        top = _pt(M, 0, 0.4, 0)
        out += _steam(top, t, size=1.1 * s, n=3, seed=7, alpha=0.75 * _clamp(steam_k))
    return out


def mug_lip(M):
    """World pour-lip point of an espresso_mug drawn with frame M (front rim, local +Z)."""
    return _pt(M, 0, 0.37, 0.34)


HAND_MUG = 0.82         # mug scale in the mitt (0.5 tall, matches toon.mug_frame's ~0.5 x r0.24 mug)


def mug_frame(style, pose, side='r', tilt=0.0):
    """4x4 for espresso_mug(m=...) in the mitt: handle toward the hand, lip forward, tipped `tilt` deg forward.
    Uses toon.mug_frame (k = tilt/125) when the rig provides it."""
    sign = -1.0 if side == 'l' else 1.0
    if hasattr(T, 'mug_frame'):
        F = T.mug_frame(style, pose, k=tilt / 125.0, side=side)
    else:
        H = T.hand_upright(style, pose, side)
        F = H @ trans(-sign * 0.3, 0.0, 0.0) @ rot_x(tilt)
    return F @ scale_m(HAND_MUG)


def _mug_draw(F, side):
    sign = -1.0 if side == 'l' else 1.0
    return F @ rot_y(-90 * sign)            # handle (local -Z) -> toward the hand; badge on +X faces forward


def espresso_mug_in_hand(style, pose, side='r', tilt=0.0, t=0.0, level=1.0, steam=1.0, scale=1.0):
    F = mug_frame(style, pose, side, tilt) @ scale_m(scale)
    return espresso_mug(m=_mug_draw(F, side), level=level, t=t, steam_k=steam if tilt < 70 else 0.4 * steam)


def hand_mug_lip(style, pose, side='r', tilt=0.0):
    """World lip point (front rim) of espresso_mug_in_hand."""
    return _pt(mug_frame(style, pose, side, tilt), 0, 0.37, 0.34)


def coffee_pour(start, end, t, k=1.0, width=0.12, seed=0):
    """Arcing dark-brown stream from start to end; k 0..1 = how far the stream front has travelled."""
    a, b = _v(start), _v(end)
    k = _clamp(k)
    if k <= 0.01:
        return []
    h = b - a
    hor = np.array([h[0], 0.0, h[2]])
    c = a + hor * 0.55 + np.array([0, 0.12 * np.linalg.norm(h), 0])

    def P_(u):
        return (1 - u) ** 2 * a + 2 * u * (1 - u) * c + u * u * b
    n = 16
    out = []
    pts = [P_(k * i / n) for i in range(n + 1)]
    for i in range(n):
        wob = 1.0 + 0.18 * math.sin(t * 22 + i * 1.7)
        r = width * (1.0 - 0.35 * i / n) * wob
        e = (pts[i + 1] - pts[i]) * 0.08
        out.append(_bar(np.eye(4), pts[i] - e, pts[i + 1] + e, r, COFFEE, n=6, emit=0.1))
    for i in range(6):
        u = ((t * 2.6 + i / 6.0) % 1.0) * k
        q = P_(u)
        out.append(_gem(trans(*q) @ rot_y(57 * i + 400 * t), width * 0.75, COFFEE_HI if i % 2 else CREMA, emit=0.25))
    for i in range(5):   # drips peeling off the stream
        r = _rng(seed, 77, i)
        u = (t * 1.7 + r.random()) % 1.0
        q = P_(k * (0.25 + 0.7 * r.random())) + np.array([r.uniform(-.1, .1), -1.2 * u * u, r.uniform(-.1, .1)])
        out.append(_gem(trans(*q), width * 0.5 * (1 - u * 0.5), COFFEE))
    return out


def mug_pour(style, pose, side='r', target=None, t=0.0, tilt=125.0, k=1.0, level=0.6):
    """Tipped mug in the mitt + the stream from its lip to target (default: the kneecap, toon.knee_point)."""
    F = mug_frame(style, pose, side, tilt)
    if target is None:
        target = _pt(knee_frame(style, pose, 'r'), 0, 0.03, 0.235)
    return espresso_mug(m=_mug_draw(F, side), level=level, t=t, steam_k=0.4) + \
        coffee_pour(_pt(F, 0, 0.37, 0.34), target, t, k, width=0.1)


def coffee_splash(pos, t, normal=(0, 1, 0), size=1.0, seed=0, stain=True, steam_s=4.0):
    """Coffee hitting a surface: crown of droplets, a splat stain, sizzle bubbles and rising steam."""
    if t < 0:
        return []
    p = _v(pos)
    nrm = _unit(normal)
    F = _frame_to(p, nrm)               # +Z = normal
    out = []
    # crown droplets
    if t < 0.9:
        for i in range(16):
            r = _rng(seed, 11, i)
            a = 2 * math.pi * i / 16 + r.uniform(-0.2, 0.2)
            sp = size * r.uniform(2.2, 4.2)
            up = size * r.uniform(2.5, 4.5)
            lat = F[:3, 0] * math.cos(a) + F[:3, 1] * math.sin(a)
            q = p + lat * sp * t + nrm * up * t + np.array([0, -9.0 * t * t * size, 0])
            rad = size * r.uniform(0.05, 0.1) * (1 - t / 0.9)
            out.append(_gem(trans(*q) @ rot_y(i * 40), (rad, rad * 1.4, rad), COFFEE if i % 3 else COFFEE_HI, emit=0.1))
    # crown sheet: ring of upward spikes
    if t < 0.3:
        u = t / 0.3
        for i in range(10):
            a = 2 * math.pi * (i + 0.5) / 10
            lat = F[:3, 0] * math.cos(a) + F[:3, 1] * math.sin(a)
            base = p + lat * size * (0.15 + 0.4 * u)
            tip = base + _unit(nrm + lat * 0.7) * size * 0.5 * math.sin(math.pi * min(1.0, u * 1.3))
            out.append(_bar(np.eye(4), base, tip, size * 0.05 * (1 - 0.5 * u) + 0.005, COFFEE_HI if i % 2 else COFFEE,
                            n=5, emit=0.1))
            out.append(_gem(trans(*tip), size * 0.07 * (1 - 0.5 * u), COFFEE_HI, emit=0.15))
    # splat stain
    if stain:
        g = _ease_out(t / 0.12)
        for i in range(7):
            r = _rng(seed, 5, i)
            a = 2 * math.pi * i / 7 + r.uniform(-.3, .3)
            off = (F[:3, 0] * math.cos(a) + F[:3, 1] * math.sin(a)) * size * 0.22 * g * r.uniform(0.6, 1.3)
            rr = size * r.uniform(0.1, 0.18) * g
            out.append(T._mesh(T._disc_geo(), trans(*(p + off + nrm * 0.012)) @ F_rot(F) @ scale_m(rr, rr * 0.8, 0.01),
                               COFFEE, cast=False))
        out.append(T._mesh(T._disc_geo(), trans(*(p + nrm * 0.01)) @ F_rot(F) @ scale_m(0.26 * size * g, 0.22 * size * g, 0.01),
                           COFFEE, cast=False))
    # sizzle bubbles + sparkles
    if t < 2.5:
        for i in range(7):
            r = _rng(seed, 9, i)
            u = (t * 3.0 + r.random()) % 1.0
            q = p + (F[:3, 0] * r.uniform(-1, 1) + F[:3, 1] * r.uniform(-1, 1)) * 0.2 * size + nrm * 0.03
            out.append(_gem(trans(*q), size * 0.045 * math.sin(math.pi * u) + 0.002, CREAM, emit=0.4))
        if t < 1.0:
            for i in range(4):
                r = _rng(seed, 13, i)
                q = p + nrm * 0.2 * size + (F[:3, 0] * r.uniform(-1, 1) + F[:3, 1] * r.uniform(-1, 1)) * 0.35 * size
                tw = 0.5 + 0.5 * math.sin(t * 30 + i * 2)
                out.append(_glow(q, 0.35 * size * tw, (255, 240, 200), 0.8 * (1 - t), kind='sparkle', roll=i * 25))
    # steam
    if 0.12 < t < steam_s:
        fade = _clamp((steam_s - t) / 1.0) * _clamp((t - 0.12) / 0.3)
        out += _steam(p + nrm * 0.1, t, size=1.2 * size * (0.5 + 0.5 * fade), n=4, seed=seed + 3, alpha=0.7 * fade)
    return out


def F_rot(F):
    R = np.eye(4)
    R[:3, :3] = F[:3, :3]
    return R


# ================================================================= business card
def _card_img():
    def make():
        W, H = 360, 208
        im = Image.new('RGBA', (W, H), CARD + (255,))
        d = ImageDraw.Draw(im)
        d.rectangle((22, 26, 84, 88), fill=(255, 140, 30))
        d.polygon([(30, 80), (53, 36), (76, 80)], fill=(255, 255, 255))
        d.rectangle((104, 34, 300, 54), fill=(60, 64, 76))
        d.rectangle((104, 66, 240, 78), fill=CARD_LINE)
        for i, wl in enumerate((280, 230, 260)):
            d.rectangle((22, 120 + i * 24, 22 + wl, 130 + i * 24), fill=(176, 180, 188))
        d.rectangle((0, H - 10, W, H), fill=(255, 140, 30))
        return im
    return _cache('card', make)


def business_card(pos=None, rot=(0, 0, 0), scale=1.0, m=None):
    M = _M(pos, rot, scale, m)
    return [{'kind': 'box', 'size': (0.9, 0.035, 0.52), 'color': CARD, 'bevel': False, 'm': M,
             'tex': {'top': _card_img()}, 'tex_key': 'lg_card'}]


def card_at_toes(style, pose, side='r', slide=0.0, scale=1.0):
    """Card lying flat (long side along the foot) with its near edge under the toe tip; slide pushes it ahead."""
    F = T.foot_matrix(style, pose, side)
    toe = _v(T.toe_point(style, pose, side)) if hasattr(T, 'toe_point') else _pt(F, 0, 0.03, 0.38)
    z = F[:3, 2].copy()
    z[1] = 0
    z = _unit(z) if np.linalg.norm(z) > 1e-6 else np.array([0.0, 0.0, 1.0])
    c = toe + z * (0.33 * scale + slide) - np.array([0, 0.03, 0])
    yaw = math.degrees(math.atan2(z[0], z[2]))
    return business_card(m=trans(*c) @ rot_y(yaw + 90), scale=scale)


# ================================================================= green bottle
def _moon_img():
    def make():
        W, H = 200, 160
        im = Image.new('RGBA', (W, H), (250, 250, 245, 255))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, W, 22), fill=NEON_G_D)
        d.rectangle((0, H - 22, W, H), fill=NEON_G_D)
        d.ellipse((60, 40, 140, 120), fill=(40, 60, 140))
        d.ellipse((80, 30, 156, 106), fill=(250, 250, 245))
        for x, y in ((140, 60), (150, 100), (120, 120)):
            d.polygon([(x, y - 8), (x + 3, y - 2), (x + 9, y), (x + 3, y + 2), (x, y + 8), (x - 3, y + 2), (x - 9, y),
                       (x - 3, y - 2)], fill=(255, 200, 40))
        return im
    return _cache('moon', make)


def green_bottle(pos=None, rot=(0, 0, 0), scale=1.0, m=None, glow=1.0, level=0.8):
    M = _M(pos, rot, scale, m)
    s = _sc(M)
    g = _clamp(glow)
    body = [(-0.42, 0.21, 0.21), (-0.38, 0.24, 0.24), (0.12, 0.24, 0.24), (0.24, 0.16, 0.16), (0.3, 0.09, 0.09),
            (0.4, 0.09, 0.09)]
    out = [_mesh(_loft('gbot', body, ('ngon', 8)), M, GLASS_G, alpha=0.45, cast=False, emit=0.3 * g)]
    lv = _clamp(level)
    yt = -0.36 + 0.5 * lv
    out.append(_mesh(_loft(('gcore', round(lv, 2)), [(-0.37, 0.2, 0.2), (yt, 0.21, 0.21)], ('ngon', 8)), M,
                     _mix(NEON_G_D, NEON_G, 0.4 + 0.6 * g), emit=0.9 * g))
    out.append(_mesh(_loft('gcap', [(0.38, 0.115, 0.115), (0.56, 0.115, 0.115), (0.58, 0.1, 0.1)], ('rib', 16, 0.86)),
                     M, CAP_G))
    out.append(_mesh(_loft('glab', [(-0.28, 0.248, 0.248), (0.06, 0.248, 0.248)], ('ngon', 8)), M, (250, 250, 245)))
    out.append(_tquad(M @ trans(0, -0.11, 0.247), 0.2, 0.33, _moon_img(), 'lg_moon'))
    if g > 0:
        out.append(_glow(_pt(M, 0, -0.05, 0), 1.7 * s, NEON_G, 0.55 * g))
    return out


def green_bottle_in_hand(style, pose, side='r', glow=1.0, scale=1.0):
    return green_bottle(m=T.hand_upright(style, pose, side) @ trans(0, 0.08, 0.12) @ scale_m(scale), glow=glow)


# ================================================================= gavel / handcuffs
def gavel(pos=None, rot=(0, 0, 0), scale=1.0, m=None):
    M = _M(pos, rot, scale, m)
    out = [_bar(M, (0, -0.18, 0), (0, 0.7, 0), 0.055, WOOD, n=6),
           _bar(M, (0, -0.24, 0), (0, -0.16, 0), 0.075, WOOD_D, n=6)]
    H = M @ trans(0, 0.8, 0) @ rot_x(90)
    out.append(_mesh(_loft('gavhead', [(-0.3, 0.13, 0.13), (-0.24, 0.15, 0.15), (0.24, 0.15, 0.15), (0.3, 0.13, 0.13)],
                           ('ngon', 8)), H, WOOD))
    for y in (-0.2, 0.2):
        out.append(_mesh(_loft('gavband', [(-0.025, 0.158, 0.158), (0.025, 0.158, 0.158)], ('ngon', 8)),
                         H @ trans(0, y, 0), (232, 186, 70)))
    for y in (-0.31, 0.31):
        out.append(T._mesh(T._disc_geo(), H @ trans(0, y, 0) @ rot_x(90 if y > 0 else -90) @ scale_m(0.12, 0.12, 0.01),
                           WOOD_L))
    return out


def gavel_in_hand(style, pose, side='r', scale=1.0):
    """Handle out of the fist perpendicular to the forearm, toward the character's front/up side."""
    H = T.hand_matrix(style, pose, side)
    ref = _v(T.face_forward(style, pose)) + np.array([0, 0.8, 0])
    sgn = 1.0 if np.dot(H[:3, 2], ref) >= 0 else -1.0
    return gavel(m=H @ rot_x(90 * sgn) @ scale_m(scale))


def sound_block(pos, scale=1.0):
    M = _M(pos, (0, 0, 0), scale, None)
    return [_mesh(_loft('sblock', [(0, 0.34, 0.34), (0.1, 0.34, 0.34), (0.13, 0.3, 0.3)], ('ngon', 10)), M, WOOD),
            _mesh(_loft('sblock2', [(0.13, 0.22, 0.22), (0.15, 0.22, 0.22)], ('ngon', 10)), M, WOOD_L)]


def _arc(M, r, a0, a1, n, rad, color):
    color = tuple(color)
    out = []
    pts = [(r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), 0, r * math.sin(math.radians(a0 + (a1 - a0) * i / n)))
           for i in range(n + 1)]
    for a, b in zip(pts[:-1], pts[1:]):
        out.append(_bar(M, a, b, rad, color, n=6, emit=0.12))
    return out


def _cuff(M, k):
    """One cuff, ring in local XZ (wrist along Y), hinge at +X; k 0 open .. 1 shut."""
    r = 0.15
    out = _arc(M, r, -80, 80, 4, 0.05, STEEL)                           # fixed half (with the hinge box)
    out.append(_flat(M @ trans(r + 0.02, 0, 0), (0.1, 0.08, 0.16), STEEL_D))
    sw = (1 - _clamp(k)) * 110.0
    J = M @ trans(r * math.cos(math.radians(80)), 0, r * math.sin(math.radians(80)))
    J = J @ rot_y(-sw) @ trans(-r * math.cos(math.radians(80)), 0, -r * math.sin(math.radians(80)))
    out += _arc(J, r, 80, 270, 6, 0.045, STEEL)
    out.append(_gem(J @ trans(r * math.cos(math.radians(270)), 0, r * math.sin(math.radians(270))), 0.04, (240, 244, 250),
                    emit=0.3))
    return out


def _chain(a, b, n=4, sag=0.12, color=STEEL):
    a, b = _v(a), _v(b)
    out = []
    for i in range(n):
        u = (i + 0.5) / n
        q = a + (b - a) * u + np.array([0, -sag * 4 * u * (1 - u), 0])
        d = _unit(b - a)
        F = _frame_to(q, d)
        if i % 2:
            F = F @ rot_z(90)
        L = np.linalg.norm(b - a) / n * 1.35
        out += _arc(F @ scale_m(1, 1, L / 0.11), 0.055, 0, 360, 8, 0.018, color)
    return out


def handcuffs(pos=None, rot=(0, 0, 0), scale=1.0, m=None, k=1.0, spread=0.55):
    M = _M(pos, rot, scale, m)
    out = []
    A = M @ trans(-spread / 2, 0, 0) @ rot_y(180)
    B = M @ trans(spread / 2, 0, 0)
    out += _cuff(A, k) + _cuff(B, k)
    out += _chain(_pt(A, 0.2, 0, 0), _pt(B, 0.2, 0, 0), sag=0.0)
    return out


def handcuffs_on_wrists(style, pose, k=1.0, t=0.0):
    out = []
    W = []
    for side in ('l', 'r'):
        H = T.hand_matrix(style, pose, side)
        Wm = H @ trans(0, T.HAND_C * 0.9, 0) @ rot_y(0 if side == 'r' else 180) @ scale_m(0.85)
        Wm = Wm @ rot_y(90)
        out += _cuff(Wm, k)
        W.append(_pt(Wm, 0.17, 0, 0))
    out += _chain(W[0], W[1], n=4, sag=0.15)
    return out


# ================================================================= caution tape
def caution_tape(p0, p1, sag=0.3, width=0.28, t=None, posts=False, floor=0.0, seg=0.42):
    a, b = _v(p0), _v(p1)
    L = float(np.linalg.norm(b - a))
    n = max(2, int(round(L / seg)))
    out = []

    def P_(u):
        return a + (b - a) * u + np.array([0, -sag * 4 * u * (1 - u), 0])
    for i in range(n):
        u0, u1 = i / n, (i + 1) / n
        q0, q1 = P_(u0), P_(u1)
        mid = (q0 + q1) / 2
        x = _unit(q1 - q0)
        up = np.array([0.0, 1.0, 0.0])
        z = _unit(np.cross(x, up))
        y = np.cross(z, x)
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, mid
        tw = 0.0
        if t is not None:
            tw = 22 * math.sin(t * 7.0 + i * 0.9) * 4 * u0 * (1 - u0) + 8 * math.sin(t * 13 + i * 2.3)
        out.append(_flat(M @ rot_x(tw), (float(np.linalg.norm(q1 - q0)) * 1.02, width, 0.015),
                         TAPE_R if i % 2 == 0 else TAPE_W, emit=0.15, cast=False))
    if posts:
        for p in (a, b):
            h = p[1] - floor
            nb = 5
            for j in range(nb):
                out.append(_bar(np.eye(4), (p[0], floor + h * j / nb, p[2]), (p[0], floor + h * (j + 1) / nb, p[2]),
                                0.07, TAPE_R if j % 2 else TAPE_W, n=6))
            out.append(_gem(trans(p[0], p[1] + 0.06, p[2]), 0.1, TAPE_R))
            out.append(S._box(trans(p[0], floor + 0.05, p[2]), (0.5, 0.1, 0.5), (60, 60, 66)))
    return out


# ================================================================= wall clock + alarm
def _clock_img():
    def make():
        N = 512
        im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse((4, 4, N - 4, N - 4), fill=(255, 255, 250, 255))
        c = N / 2
        for i in range(60):
            a = math.radians(i * 6)
            r0 = c - (46 if i % 5 == 0 else 26)
            r1 = c - 12
            d.line((c + r0 * math.sin(a), c - r0 * math.cos(a), c + r1 * math.sin(a), c - r1 * math.cos(a)),
                   fill=INK, width=12 if i % 5 == 0 else 4)
        f = _font(104)
        for h in (12, 3, 6, 9):
            a = math.radians(h * 30)
            rr = c - 112
            d.text((c + rr * math.sin(a), c - rr * math.cos(a) + 4), str(h), font=f, fill=INK, anchor='mm')
        return im
    return _cache('clockface', make)


def wall_clock(pos=None, rot=(0, 0, 0), scale=1.0, m=None, time='4:00', alarm=0.0, t=0.0, bells=False):
    al = _clamp(alarm)
    pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 2.5) if al > 0 else 0.0
    shake = rot_z(al * 4.0 * math.sin(t * 61.0)) @ trans(al * 0.03 * math.sin(t * 47.0), 0, 0) if al > 0 else np.eye(4)
    M = _M(pos, rot, scale, m) @ shake
    s = _sc(M)
    rim = _mix((220, 40, 40), (255, 90, 80), pulse * al)
    R = M @ rot_x(90)                                   # loft Y -> local +Z (face normal)
    out = [_mesh(S._annulus_geo(16, 0.86), M @ trans(0, 0, 0.04) @ rot_y(90) @ rot_x(360 / 32) @ scale_m(0.3, 1.13, 1.13),
                 rim, emit=0.2 + 0.6 * pulse * al),
           _mesh(_loft('clkback', [(-0.15, 0.98, 0.98), (0.06, 1.0, 1.0)], ('ngon', 16)), R, (236, 236, 230))]
    out.append(_tquad(M @ trans(0, 0, 0.09), 1.94, 1.94, _clock_img(), 'lg_clock', unlit=True, emit=0.3))
    hh, mm = (int(v) for v in str(time).split(':'))
    ah = (hh % 12 + mm / 60.0) * 30.0
    am = mm * 6.0
    out.append(_flat(M @ trans(0, 0, 0.13) @ rot_z(-ah) @ trans(0, 0.24, 0), (0.15, 0.6, 0.04), INK))
    out.append(_flat(M @ trans(0, 0, 0.16) @ rot_z(-am) @ trans(0, 0.36, 0), (0.09, 0.86, 0.04), INK))
    out.append(_mesh(_loft('clkpin', [(0, 0.07, 0.07), (0.05, 0.07, 0.07)], ('ngon', 8)), M @ trans(0, 0, 0.16) @ rot_x(90),
                     TAPE_R))
    if bells:
        for sx in (-1, 1):
            B = M @ rot_z(sx * -35) @ trans(0, 1.18, -0.02)
            out.append(_mesh(_loft('bell', [(0, 0.3, 0.3), (0.15, 0.27, 0.27), (0.3, 0.12, 0.12)], ('ngon', 8)), B,
                             rim, emit=0.2 + 0.5 * pulse * al))
        out.append(_flat(M @ trans(0, 1.25, -0.02), (0.08, 0.3, 0.08), (60, 60, 66)))
    if al > 0:
        c = _pt(M, 0, 0, -0.1)
        out.append(_glow(c, 4.2 * s * (0.85 + 0.25 * pulse), ALARM, al * (0.35 + 0.55 * pulse)))
    return out


def alarm_flash(pos, t, size=1.0, k=1.0):
    """Red pulsing glow + expanding red rings (loops at 2.5 Hz)."""
    p = _v(pos)
    pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 2.5)
    out = [_glow(p, 3.5 * size * (0.8 + 0.3 * pulse), ALARM, k * (0.4 + 0.5 * pulse))]
    for i in range(2):
        u = (t * 2.5 + i * 0.5) % 1.0
        out.append(_glow(p, size * (1.5 + 4.0 * u), ALARM, k * (1 - u) * 0.9, kind='ring'))
    return out


# ================================================================= tiny tie / tiny glasses / knee
def tiny_tie(pos=None, rot=(0, 0, 0), scale=1.0, m=None, color=TIE_RED, stripe=TIE_STRIPE, collar=True):
    M = _M(pos, rot, scale, m)
    out = [_mesh(_loft('tieknot', [(-0.06, 0.035, 0.022), (0.0, 0.055, 0.03), (0.02, 0.05, 0.028)], ('oct', 0.7, 0.6)),
                 M, _mix(color, (0, 0, 0), 0.15)),
           _mesh(_loft('tieblade', [(-0.06, 0.04, 0.015), (-0.26, 0.085, 0.02), (-0.31, 0.06, 0.016),
                                    (-0.345, 0.008, 0.006)], ('ngon', 4)), M @ rot_y(45) @ scale_m(1, 1, 1), color)]
    for y in (-0.13, -0.21):
        out.append(_flat(M @ trans(0, y, 0.024) @ rot_z(-30), (0.17 if y < -0.15 else 0.13, 0.022, 0.006), stripe,
                         cast=False))
    if collar:
        for sx in (-1, 1):
            out.append(_mesh(_loft('tiecol', [(0, 0.045, 0.01), (0.075, 0.008, 0.005)], ('ngon', 3)),
                             M @ trans(sx * 0.05, 0.02, -0.006) @ rot_z(sx * 100) @ rot_y(sx * 15), (250, 250, 250)))
    return out


def tiny_glasses(pos=None, rot=(0, 0, 0), scale=1.0, m=None, frame=INK):
    M = _M(pos, rot, scale, m)
    out = []
    w, h, r = 0.15, 0.09, 0.014
    for sx in (-1, 1):
        cx = sx * 0.1
        c = [(cx - w / 2, -h / 2, 0), (cx + w / 2, -h / 2, 0), (cx + w / 2, h / 2, 0), (cx - w / 2, h / 2, 0)]
        for a, b in zip(c, c[1:] + c[:1]):
            out.append(_bar(M, a, b, r * (1.4 if a[1] > 0 and b[1] > 0 else 1.0), frame, n=4))
        out.append(_flat(M @ trans(cx, 0, -0.004), (w, h, 0.006), (170, 220, 255), alpha=0.45, cast=False, emit=0.2))
        out.append(_flat(M @ trans(cx - 0.02, 0.01, 0.003) @ rot_z(35), (0.018, 0.07, 0.004), (255, 255, 255),
                         unlit=True, cast=False))
        out.append(_bar(M, (sx * (0.1 + w / 2), h / 2 - 0.01, 0), (sx * (0.1 + w / 2 + 0.01), h / 2 - 0.02, -0.16),
                        r, frame, n=4))
    out.append(_bar(M, (-0.025, 0.02, 0), (0.025, 0.02, 0), r, frame, n=4))
    return out


KNEE_FACE_Z = getattr(T, 'KNEE_FACE_Z', 0.235)


def knee_frame(style, pose, side='r'):
    """Scaled 4x4 at the knee joint = toon.knee_matrix (+Z out of the kneecap, +Y up the thigh); the kneecap
    'face' (brows) is at local z KNEE_FACE_Z (0.235), brows at y ~0.07."""
    st, p = T._resolve(style, pose)
    if hasattr(T, 'knee_matrix'):
        return T.knee_matrix(style, pose, side) @ scale_m(p['_s'])
    M = T._thigh_m(p, side) @ trans(0, -T.THIGH_L, 0) @ rot_x(p['knee_' + side] * 0.5)
    return T._rigid(M) @ scale_m(p['_s'])


def knee_tie(style, pose, side='r', dy=-0.12, scale=1.0, **kw):
    """tiny_tie hanging under the kneecap face (same spot as the rig's knee_r_tie pose key)."""
    return tiny_tie(m=knee_frame(style, pose, side) @ trans(0, dy, KNEE_FACE_Z - 0.03) @ rot_x(-6) @ scale_m(scale), **kw)


def knee_glasses(style, pose, side='r', dy=-0.035, scale=1.0, **kw):
    """tiny_glasses on the kneecap face just under the brows (dy -0.035 = the rig's knee_r_glasses='low')."""
    return tiny_glasses(m=knee_frame(style, pose, side) @ trans(0, dy, KNEE_FACE_Z + 0.015) @ scale_m(0.9 * scale),
                        **kw)


# ================================================================= tears
def tear_cube(pos, t, seed=0, vel=(0, 0, 0), floor=0.0, size=0.14, life=3.2, g=16.0):
    if t < 0 or t > life:
        return []
    r = _rng(seed, 41)
    p0 = _v(pos)
    v0 = _v(vel) + np.array([r.uniform(-0.4, 0.4), r.uniform(0.0, 0.6), r.uniform(-0.4, 0.4)])
    h = p0[1] - (floor + size / 2)
    # time to floor: h + vy t - g/2 t^2 = 0
    vy = v0[1]
    tl = (vy + math.sqrt(max(0.0, vy * vy + 2 * g * max(0.0, h)))) / g
    spin = _v((r.uniform(-500, 500), r.uniform(-500, 500), r.uniform(-500, 500)))
    if t <= tl:
        p = p0 + v0 * t + np.array([0, -0.5 * g * t * t, 0])
        rot = spin * t
    else:
        pl = p0 + v0 * tl + np.array([0, -0.5 * g * tl * tl, 0])
        hv = np.array([v0[0], 0, v0[2]]) * 0.5 + np.array([r.uniform(-1.6, 1.6), 0, r.uniform(-1.6, 1.6)])
        vb = 0.32 * g * tl
        tb = 2 * vb / g
        dt = t - tl
        if dt < tb:
            p = pl + hv * dt + np.array([0, vb * dt - 0.5 * g * dt * dt, 0])
            rot = spin * tl + spin * 0.5 * dt
        else:
            dd = dt - tb
            slide = hv * (tb + min(dd, 0.25) * (1 - min(dd, 0.25) / 0.5))
            p = pl + slide
            p[1] = floor + size / 2
            rot = np.array([0.0, (spin * (tl + tb * 0.5))[1], 0.0])
        p[1] = max(p[1], floor + size / 2)
    fade = _clamp((life - t) / 0.5)
    s = size * (0.6 + 0.4 * _ease_out(t / 0.12)) * (0.4 + 0.6 * fade)
    M = trans(*p) @ rot_y(rot[1]) @ rot_x(rot[0]) @ rot_z(rot[2])
    return [_flat(M, (s, s, s), TEAR, emit=0.25, cast=False),
            _flat(M @ trans(-s * 0.18, s * 0.18, s * 0.502), (s * 0.28, s * 0.28, 0.004), TEAR_HI, unlit=True, cast=False)]


def tear_stream(face_point, t, rate=7.0, dir=(0, 0, 1), floor=0.0, size=0.14, seed=0, speed=1.6, life=3.2):
    pts = face_point if (len(face_point) and hasattr(face_point[0], '__len__')) else [face_point]
    out = []
    d = _unit(dir)
    for e, fp in enumerate(pts):
        n_now = int(math.floor(t * rate))
        for i in range(max(0, n_now - int(life * rate)), n_now + 1):
            t0 = i / rate + _rng(seed, e, i).uniform(0, 0.5 / rate)
            age = t - t0
            if age < 0:
                continue
            out += tear_cube(fp, age, seed=seed * 1000 + e * 100003 + i, vel=d * speed, floor=floor, size=size,
                             life=life)
    return out


def eye_points(style, pose):
    if hasattr(T, 'eye_points'):
        return [tuple(q) for q in T.eye_points(style, pose)]
    hm = T.head_matrix(style, pose)
    z = T._front_z(T.EYE_Y) + 0.02
    return [_pt(hm, s * T.EYE_X, T.EYE_Y - 0.03, z) for s in (-1, 1)]


def tears_from_eyes(style, pose, t, floor=0.0, rate=6.0, size=0.11, seed=0, speed=1.4):
    fwd = _v(T.face_forward(style, pose))
    return tear_stream(eye_points(style, pose), t, rate=rate, dir=fwd, floor=floor, size=size, seed=seed, speed=speed)


# ================================================================= zzz
def _z_img():
    def make():
        N = 128
        im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        pts = [(18, 16), (110, 16), (110, 36), (50, 92), (110, 92), (110, 112), (18, 112), (18, 92), (78, 36), (18, 36)]
        sh = [(x + 6, y + 6) for x, y in pts]
        d.polygon(sh, fill=(20, 30, 90, 150))
        for k in range(len(pts)):
            d.line([pts[k], pts[(k + 1) % len(pts)]], fill=(28, 46, 140, 255), width=16)
        for x, y in pts:
            d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=(28, 46, 140, 255))
        d.polygon(pts, fill=(255, 255, 255, 255))
        return im
    return _cache('zimg', make)


def zzz(pos, t, n=3, size=0.5, period=2.0, drift=(0.7, 0.0)):
    p = _v(pos)
    out = []
    for i in range(n):
        u = (t / period + i / n) % 1.0
        q = p + np.array([drift[0] * u + 0.15 * math.sin(u * 6 + i), 1.6 * size * u * 2.2, drift[1] * u])
        s = size * (0.55 + 0.7 * u) * (_back(min(1.0, u / 0.15)) if u < 0.15 else 1.0)
        a = _clamp(u / 0.08) * _clamp((1 - u) / 0.25)
        out.append(_bb(q, s, s, _z_img(), 'lg_z', alpha=a, roll=-12 + 18 * math.sin(u * 5 + i), add=False))
    return out


# ================================================================= dust / splinters
def dust_puff(pos, t, size=1.0, seed=0, color=DUST):
    if t < 0 or t > 1.2:
        return []
    out = FX.puff(pos, t, seed=seed, size=size, color=color)
    p = _v(pos)
    for i in range(6):
        r = _rng(seed, 61, i)
        a = r.uniform(0, 2 * math.pi)
        sp = size * r.uniform(2.0, 3.5)
        q = p + np.array([math.cos(a) * sp * t, size * 3.0 * t - 9.0 * t * t, math.sin(a) * sp * t])
        if q[1] < p[1] - 0.05 or t > 0.7:
            continue
        out.append(_gem(trans(*q) @ rot_y(i * 50 + t * 300), size * 0.06, (150, 130, 100)))
    return out


def _shard_geo():
    return _loft('shard', [(-0.5, 0.02, 0.02), (-0.15, 1.0, 0.45), (0.2, 0.8, 0.4), (0.5, 0.02, 0.02)], ('ngon', 4))


def splinters(pos, t, dir=(0, 0, 1), n=22, size=1.0, seed=0, floor=0.0, spread=0.7, g=14.0, dust=True):
    if t < 0:
        return []
    p0 = _v(pos)
    d = _unit(dir)
    e1, e2 = FX._perp(d)
    out = []
    for i in range(n):
        r = _rng(seed, 71, i)
        v = (d + e1 * r.uniform(-spread, spread) + e2 * r.uniform(-spread, spread)) * size * r.uniform(3, 7)
        v = v + np.array([0, size * r.uniform(1.0, 4.0), 0])
        L = size * r.uniform(0.35, 0.8)
        w = L * r.uniform(0.2, 0.32)
        h = p0[1] - floor
        tl = (v[1] + math.sqrt(max(0.0, v[1] ** 2 + 2 * g * max(0.0, h)))) / g
        tt = min(t, tl)
        q = p0 + v * tt + np.array([0, -0.5 * g * tt * tt, 0])
        sp = _v((r.uniform(-900, 900), r.uniform(-900, 900), r.uniform(-900, 900)))
        if t < tl:
            R = rot_y(sp[1] * t) @ rot_x(sp[0] * t) @ rot_z(sp[2] * t)
        else:
            q[1] = floor + w * 0.3
            R = rot_y(sp[1] * tl) @ rot_z(90)
        col = (WOOD, WOOD_L, (190, 124, 66), WOOD_D)[i % 4]
        out.append(_mesh(_shard_geo(), trans(*q) @ R @ scale_m(w, L, w * 0.6), col))
    if dust and t < 1.2:
        out += dust_puff(p0, t, size=0.7 * size, seed=seed + 5, color=(226, 210, 180))
    if t < 0.1:
        out.append(_glow(p0, 1.8 * size, (255, 250, 230), 0.8 * (1 - t / 0.1)))
    return out


# ================================================================= enlightenment rays
def glow_rays(pos, t, size=1.0, k=1.0, seed=0, n=14, core=1.0):
    """Neon-white enlightenment burst. t = seconds since the power-up pop; loops (spin + pulse) while k > 0.
    core 0..1 scales the white centre glow: for the kneecap put pos ~0.5 BEHIND the knee (the leg occludes the
    centre, rays fan out around it) and use core ~0.3 so the brows stay readable."""
    if t < 0 or k <= 0:
        return []
    p = _v(pos)
    pop = _back(t / 0.25, 2.6)
    pulse = 0.85 + 0.15 * math.sin(t * 18.0)
    out = []
    if t < 0.2:
        out.append(_glow(p, 9.0 * size * (0.5 + t / 0.2), (255, 255, 255), k * (1 - t / 0.2)))
    out.append(_glow(p, 3.4 * size * pop * pulse, RAY_C, 0.7 * k * core))
    out.append(_glow(p, 1.6 * size * pop, (255, 255, 255), 0.9 * k * core))
    img = P._radial('streak_flat', RAY_W)
    for i in range(n):
        r = _rng(seed, 91, i)
        L = size * (2.4 + 2.6 * r.random()) * pop * (0.85 + 0.15 * math.sin(t * 9 + i * 1.3))
        wdt = size * (0.16 + 0.14 * r.random())
        col = (RAY_W, RAY_C, RAY_W, RAY_V)[i % 4]
        rimg = P._radial('streak_flat', col)
        out.append(_bb(p, L * 2, wdt, rimg, ('fx_sflat', col), alpha=0.75 * k, roll=i * 180.0 / n + t * 25 + r.uniform(-4, 4)))
    for j in range(2):
        u = ((t - 0.02) / 0.5 + j * 0.0) if j == 0 else ((t % 0.9) / 0.9)
        if 0 <= u < 1:
            out.append(_glow(p, size * (1.5 + 6 * _ease_out(u)), RAY_W if j == 0 else RAY_C,
                             k * (1 - u) * (1.0 if j == 0 else 0.45), kind='ring'))
    for i in range(8):
        a = i * 2 * math.pi / 8 + t * 2.2
        rr = size * (1.6 + 0.3 * math.sin(t * 5 + i))
        q = p + np.array([math.cos(a) * rr, math.sin(a) * rr * 0.8, 0.2 * math.sin(a)])
        tw = 0.5 + 0.5 * math.sin(t * 11 + i * 2.1)
        out.append(_glow(q, size * (0.4 + 0.4 * tw) * pop, (255, 255, 255), k * (0.5 + 0.5 * tw), kind='sparkle',
                         roll=t * 60 + i * 20))
    return out


# ================================================================= speed lines / gavel impact
def speed_lines(pos, dir, t, n=14, length=3.0, radius=1.3, seed=0, color=(255, 255, 255), alpha=0.7, rate=2.5,
                width=0.07):
    p = _v(pos)
    d = _unit(dir)
    e1, e2 = FX._perp(d)
    out = []
    for i in range(n):
        r = _rng(seed, 101, i)
        a = r.uniform(0, 2 * math.pi)
        rr = radius * r.uniform(0.6, 1.3)
        u = (t * rate * r.uniform(0.8, 1.3) + r.random()) % 1.0
        L = length * r.uniform(0.5, 1.0) * math.sin(math.pi * u)
        c = p + (e1 * math.cos(a) + e2 * math.sin(a)) * rr - d * (0.4 + 0.8 * length * u)
        if L < 0.05:
            continue
        M, _ = _seg_frame(c, c - d * L)
        out.append(FX._add({'kind': 'box', 'size': (width, L, width), 'color': color,
                            'm': M @ trans(0, L / 2, 0)}, alpha))
    return out


def gavel_impact(pos, t, size=1.0, seed=0):
    if t < 0 or t > 0.6:
        return []
    p = _v(pos)
    out = []
    if t < 0.12:
        out.append(_glow(p, 3.5 * size, (255, 250, 230), 1 - t / 0.12))
    u = t / 0.5
    if u < 1:
        out.append({'kind': 'quad', 'size': (5 * size * _ease_out(u), 5 * size * _ease_out(u)),
                    'img': P._radial('ring', (255, 240, 200)), 'tex_key': ('fx_ring', (255, 240, 200)),
                    'm': trans(p[0], p[1] + 0.03, p[2]) @ rot_x(-90), 'blend': 'add', 'unlit': True, 'emit': 1.0,
                    'cast': False, 'alpha': 1 - u})
    for i in range(8):
        r = _rng(seed, 111, i)
        a = 2 * math.pi * i / 8 + r.uniform(-0.3, 0.3)
        q = p + np.array([math.cos(a) * 3 * t * size, size * (3.5 * t - 9 * t * t), math.sin(a) * 3 * t * size])
        if q[1] >= p[1] - 0.05:
            out.append(_mesh(_shard_geo(), trans(*q) @ rot_y(i * 45) @ rot_x(t * 900) @ scale_m(0.04, 0.16, 0.03) @
                             scale_m(size), WOOD_L))
    return out
