"""props.py - chunky low-poly toy props, ropes/chains, floating loot and 3D billboard fx.

CONTRACT (names fixed by briefs/BRIEF.md)
    prop(name, m=None, pos=None, rot=(0,0,0), scale=1.0, t=0.0, **kw) -> [engine items]
        placement: a 4x4 'm' OR pos + rot (yaw, pitch, roll) [+ uniform or (sx,sy,sz) scale].
        Origin = grip/base point (see PROPS below), +Y up, front = +Z. 't' (seconds) animates.
    PROP_NAMES                                      tuple of every name prop() accepts
    rope(a, b, sag=0.0, color=(196,160,110), thick=0.12, segments=8, floor=None) -> items
        a, b world xyz. sag = how far the midpoint droops below the straight line (world units, 0 = taut).
        thick = rope RADIUS (0.12 -> a 0.24-thick chunky rope).
    chain(a, b, sag=0.0, gold=True, link=0.5, floor=None) -> items      alternating chunky oval links (link = pitch)
    strap(a, b, broken=False, width=0.42, gap=0.5) -> items gold strap from a to b (broken: two frayed halves)
    loot_field(seed, center, size, n, t) -> items           n floating cash/diamond/chest/coin pieces
    mailbox_ring(pos, yaw=0.0) -> world xyz of the mailbox_anchor rope ring;  RING = its local xyz
    fx (camera-facing billboards, 'blend':'add', 'unlit', 'cast':False, soft PIL textures cached):
        glow(pos, radius, color, strength=1.0)
        sparkle(pos, size, t, color=(255,250,210))           looping twinkle (period 0.9 s)
        puff(pos, size, t, color=(236,226,206))              dust puff, t = seconds since spawn (gone by ~0.9)
        trail(a, b, width, color, fade=True)                 streak, bright at b (head), fading toward a
        beam(pos, height, radius, color)                     vertical light column from pos upward
        burst(pos, t, n=24, color=(255,214,90), speed=6.0, gravity=0.0)   t = seconds since the burst
    set_camera(cam)   OPTIONAL: while the engine lacks 'billboard', billboards are also given a rotation
                      that faces this camera ({'pos','target'}); call once per frame before building fx.

PROPS (sizes in world units; avatar = 5.2 tall, fist ~1 wide)
    cash        1.3 x 0.5 x 0.7 banknote stack, origin bottom centre.
    coin        r 0.45 disc standing up facing +Z, origin CENTRE. kw flat=True lies it down (origin bottom).
    penny       r 0.2 copper disc facing +Z, origin centre (flat=True ok).
    nugget      ~0.6 gold lump, origin bottom.
    diamond     brilliant gem, width = kw size (default 1.0), table up, origin CENTRE (girdle).
    chest       1.6 x 1.5 x 1.05, origin bottom centre. kw open=0..1 (lid 0..110 deg), glow=True.
    vault       2.2 cube (+0.16 feet; 2.4 total), origin bottom centre, door on +Z.
                kw door=0..1 (swings open on its left hinge, light spills out), rays=True, wheel=deg.
    shovel      3.7 long, origin = grip at mid-handle, blade up (+Y), blade face toward +Z.
    bucket      r 0.62 x 1.2 tall hollow galvanised bucket, origin bottom centre. kw fill=0..1, handle=deg.
    rock 0.5, pebble 0.22, gravel (kw n=7, spread=0.35), origin bottom centre.
    sandwich    1.0 x 0.62 x 1.0, origin bottom centre. kw bitten=True.
    sandwich_bag  hanging bag (1.2 x 0.95 x 1.1) with a flat sandwich inside, origin = top of the string
                loop; the bag hangs down (-Y), ~1.45 total (kw loop=0.45 string-loop height).
    toothbrush  2.1 long, origin = grip (0.55 above the handle end), bristles on +Z at the top.
    teacup      cup on saucer, 0.62 tall, origin bottom of saucer. Handle on +X.
    crown       r 0.32, 0.5 tall, origin bottom centre.
    slipper     0.5 x 0.38 x 1.05 fluffy slipper (toe +Z), origin bottom centre. kw color.
    scale_pad   1.3 x 0.25 x 1.3 bathroom scale, dial toward +Z, origin bottom centre.
    drone       ~1.9 wide quadcopter, origin = body centre, camera eye toward +Z.
                kw payload='sandwich_bag' (or None), string=2.0 (string length), swing=1.0.
    mailbox_anchor  post + mailbox (top ~3.6), RING on the post front, origin = ground under the post.
    iron_boot / gold_boot  avatar.boot_items (fallback: own boot), origin = sole centre.
    strap       gold strap from the origin up +Y, kw length=1.6, broken=False.
    nest        twig nest r 0.5 with one egg, origin bottom centre (sit it on avatar.head_top).

NEW (film 7 "social battery")
    phone       0.75 x 1.35 x 0.14 chunky smartphone, screen on +Z, origin = grip (0.45 above the bottom edge).
                kw screen='msg'|'on'|'off', color=name in PHONE_CASES ('teal' default, 'coral', 'lilac', 'lime',
                'yellow', 'navy') or rgb, glow=0..1 (soft light sprite in front of the screen), turn=deg (spin
                about the long axis). ~25 items.
                HELD: pose['prop_r'] = phone_held(fwd) with the arm at arm_r=(fwd, 0..12), fwd 65..80 (screen
                faces the eyes; head_pitch ~16-18, look=(0.4,-1)). phone_held(fwd=70, side='r', screen='msg',
                turn=None, scale=1.0, **kw) -> {'name':'phone','rot':(180,-(25+fwd),0),'offset':(0,-0.1,0.3),...}.
                Seen from the phone's side the phone sits beside the chin; above fwd ~85 it covers the face from
                that side, so frame from the other 3/4 side or keep fwd <= 80.
    box         wearable cardboard box BOX_W x BOX_H x BOX_D = 4.4 x 4.2 x 2.8 (wide enough for R6 shoulders),
                hollow (dark inside), open at the bottom, origin = centre of the open bottom, front = +Z.
                kw eyes=(dx,dy) -1..1 | None (two white comic eyes peek out of the jagged holes), blink 0..1,
                flaps 0..1 (top flaps lift open), crumple 0..1 (squashed / leaning / dented for the rip-off and
                fling). ~16 items (19 with flaps).
                WEAR: prop('box', pos=(x, y + BOX_WEAR_Y, z), rot=(yaw,0,0), eyes=..)   BOX_WEAR_Y = 1.7
                (= box_offset(scale)); rim at y 1.7 (just under the hips, legs+sneakers show), inner top 5.8 >
                Milo's hair 5.73. Keep the wearer's arms in arm_*=(-20..20, <=0) or they poke out.
                Eye holes sit at BOX_HOLE_Y = 2.92 above the origin (Milo's eye line), x = +-BOX_HOLE_X.
                box_top(pos=None, rot=(0,0,0), m=None, scale=1.0, crumple=0.0) -> world xyz of the top centre
                (badge anchor). box_lifted(hand_m, yaw=0, tilt=60, roll=0, scale=1) -> m: held up high by one
                fist inside the back rim, leaning back so the open bottom faces the camera in front.
    clipboard   1.0 x 1.36 x 0.07, paper/clip on +Z, origin = bottom-centre edge. ~21 items. Best held with a
                world orientation: prop('clipboard', m=held_m(A.hand_matrix(st, pose, 'l'), (yaw, -12, 0),
                (0.35, -0.45, 0.55))) with arm_l=(55,-40) (against the chest, paper to the audience);
                reading: arm_l=(60,-30), held_m(H, (yaw+180, -40, 0), (-0.3, -0.4, -0.55)).
    bird        tiny blocky yellow songbird ~0.55 long, beak toward +Z, origin = feet. ~20 items.
                kw flap=phase|None (cycles; wings beat once per unit), perched=True (wings folded, default when
                flap is None), hop 0..1 (one hop arc), look=deg (head yaw), tilt=deg (head roll), color.
                PERCH: prop('bird', pos=arm_perch(A.hand_matrix('milo', pose, 'r')), rot=(yaw,0,0),
                perched=True, scale=1.3). arm_perch(hand_m, along=0.6) -> world xyz on the arm's up-facing face.
    party_horn  paper party blower, origin = mouthpiece tip, blows along +Z. kw blow 0..1 (curled .. unrolled),
                color, color2. ~26 items. prop('party_horn', m=at_mouth(st, pose), blow=k, scale=1.3) (hands
                free; a fist reaches it with arm_r ~ (102,-46) but then hides it).
    party_hat   cone hat 1.4 tall r 0.6, origin = brim centre. kw color, tilt. ~63 items.
                prop('party_hat', m=on_head(st, pose), tilt=-8).
    helpers     on_head(style, pose, sink=0.28) / at_mouth(style, pose) -> 4x4 head-following frames.
                held_m(hand_m, rot, offset) -> 4x4 at the fist with a WORLD rot (yaw,pitch,roll).
                hand_rot(hand_m, rot) -> the prop_r 'rot' giving that world rot for this pose. euler_of(R).
    fx confetti(pos, t, n=40, seed=1, spread=3.0, colors=None, floor=None, size=1.0) -> items
                paper burst, t = seconds since the pop: shoots up/out ~spread, tumbles, flutters down
                (linear drag, terminal ~2 u/s, side sway), lies flat on 'floor' if given. One numpy RNG per piece
                seeded from (seed, i, 7919), 16 unconditional draws: identity and path never reshuffle, and the
                first k pieces are the same for any n >= k. 1 item per piece (+1 pop glow for t < 0.18).
"""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m

# ----------------------------------------------------------------- palette
GOLD = (244, 166, 22)
GOLD_HI = (255, 206, 70)
GOLD_LO = (208, 122, 12)
GOLD_DEEP = (158, 82, 8)
GOLD_PALE = (255, 234, 150)
IRON = (128, 134, 146)
IRON_HI = (168, 174, 186)
IRON_LO = (88, 92, 104)
CASH = (62, 172, 82)
CASH_HI = (122, 214, 118)
CASH_LO = (36, 124, 60)
BAND = (246, 236, 196)
CYAN = (70, 214, 246)
WOOD = (156, 92, 44)
WOOD_HI = (190, 122, 62)
WOOD_LO = (112, 62, 30)
WHITE = (250, 250, 252)
COPPER = (214, 112, 58)
COPPER_HI = (246, 160, 100)

GOLD_EMIT = 0.14     # engine 'emit' flattens shading toward the unlit colour: keep it low on solids

PROP_NAMES = ('cash', 'coin', 'penny', 'diamond', 'chest', 'vault', 'shovel', 'bucket', 'rock', 'pebble',
              'gravel', 'nugget', 'sandwich', 'sandwich_bag', 'toothbrush', 'drone', 'crown', 'teacup',
              'mailbox_anchor', 'slipper', 'iron_boot', 'gold_boot', 'strap', 'scale_pad', 'nest',
              'phone', 'box', 'clipboard', 'bird', 'party_horn', 'party_hat')


# ----------------------------------------------------------------- maths helpers
def _v(x):
    return np.asarray(x, float)


def _unit(x):
    x = _v(x)
    n = np.linalg.norm(x)
    return x / n if n > 1e-9 else x


def _basis(origin, X, Y, Z):
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = X, Y, Z
    M[:3, 3] = origin
    return M


def _frame_y(p, d, ref=(0, 0, 1)):
    """Matrix with origin p whose local +Y points along d (orthonormal)."""
    y = _unit(d)
    r = _v(ref)
    if abs(np.dot(_unit(r), y)) > 0.95:
        r = _v((1, 0, 0))
    x = _unit(np.cross(y, r))
    z = np.cross(x, y)
    return _basis(_v(p), x, y, z)


def _place(m, pos, rot, scale):
    if m is not None:
        M = np.asarray(m, float).reshape(4, 4)
    else:
        M = mat_trs(pos if pos is not None else (0, 0, 0), rot or (0, 0, 0))
    if isinstance(scale, (tuple, list)):
        M = M @ scale_m(*scale)
    elif scale != 1.0:
        M = M @ scale_m(scale)
    return M


def _xf(M, p):
    return (M @ np.array([p[0], p[1], p[2], 1.0]))[:3]


def _lerp(a, b, k):
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def _clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


# ----------------------------------------------------------------- textures (cached)
_TEX = {}
_TRI_N = 64
_TRI_M = 4          # transparent margin (px) so texture wrap never bleeds


def _tri_img(color):
    """Right triangle covering the lower-left half of a quad (slightly fattened to hide seams)."""
    key = ('tri', tuple(color))
    im = _TEX.get(key)
    if im is None:
        N, e, f = _TRI_N, _TRI_M, 1.2
        im = Image.new('RGBA', (N, N), tuple(color) + (0,))
        d = ImageDraw.Draw(im)
        # image y grows downward; uv v=0 is the image bottom. Triangle inside a transparent margin e.
        d.polygon([(e - f, N - e + f), (N - e + 2 * f, N - e + f), (e - f, e - 2 * f)], fill=tuple(color) + (255,))
        _TEX[key] = im
    return im


def _radial(kind, color, N=128):
    key = (kind, tuple(color), N)
    im = _TEX.get(key)
    if im is not None:
        return im
    c = np.array(color, float)
    yy, xx = np.mgrid[0:N, 0:N].astype(float)
    u = (xx + 0.5) / N * 2 - 1
    v = (yy + 0.5) / N * 2 - 1
    r = np.sqrt(u * u + v * v)
    if kind == 'glow':
        a = np.clip(1 - r, 0, 1) ** 2.2
        core = np.clip(1 - r * 2.6, 0, 1) ** 1.5 * 0.7
        rgb = c[None, None, :] * (1 - core[..., None]) + 255 * core[..., None]
    elif kind == 'puff':
        # cloudy disc: soft edge with a few lumps
        ang = np.arctan2(v, u)
        edge = 0.78 + 0.08 * np.sin(ang * 5 + 0.7) + 0.05 * np.sin(ang * 9 + 2.1)
        a = np.clip((edge - r) / 0.25, 0, 1) ** 1.2
        shade = np.clip(0.82 + 0.25 * (-v) * 0.6 + 0.1 * (1 - r), 0, 1.15)
        rgb = np.clip(c[None, None, :] * shade[..., None], 0, 255)
    elif kind == 'sparkle':
        ax = np.abs(u)
        ay = np.abs(v)
        ray1 = np.clip(1 - ay / 0.06, 0, 1) * np.clip(1 - ax, 0, 1) ** 1.6
        ray2 = np.clip(1 - ax / 0.06, 0, 1) * np.clip(1 - ay, 0, 1) ** 1.6
        du = (u + v) / 1.414
        dv = (u - v) / 1.414
        ray3 = np.clip(1 - np.abs(dv) / 0.04, 0, 1) * np.clip(1 - np.abs(du) * 1.7, 0, 1) ** 2
        ray4 = np.clip(1 - np.abs(du) / 0.04, 0, 1) * np.clip(1 - np.abs(dv) * 1.7, 0, 1) ** 2
        halo = np.clip(1 - r * 2.5, 0, 1) ** 2
        a = np.clip(np.maximum.reduce([ray1, ray2, ray3 * 0.7, ray4 * 0.7]) + halo, 0, 1)
        core = np.clip(1 - r * 4, 0, 1)
        rgb = c[None, None, :] * (1 - core[..., None]) + 255 * core[..., None]
    elif kind == 'streak':
        # along u from tail (u=-1, alpha 0) to head (u=+1); soft across v
        along = np.clip((u + 1) / 2, 0, 1)
        across = np.clip(1 - np.abs(v), 0, 1) ** 1.5
        tipfade = np.clip((1 - u) / 0.12, 0, 1)
        a = along ** 1.3 * across * tipfade
        core = np.clip(1 - np.abs(v) * 3, 0, 1) * along
        rgb = c[None, None, :] * (1 - core[..., None] * 0.45) + 255 * core[..., None] * 0.45
    elif kind == 'streak_flat':
        across = np.clip(1 - np.abs(v), 0, 1) ** 1.5
        endfade = np.clip((1 - np.abs(u)) / 0.15, 0, 1)
        a = across * endfade
        core = np.clip(1 - np.abs(v) * 3, 0, 1)
        rgb = c[None, None, :] * (1 - core[..., None] * 0.6) + 255 * core[..., None] * 0.6
    elif kind == 'beam':
        # vertical column: v=+1 top (image top), fades upward; soft sides
        up = np.clip((1 + v) / 2, 0, 1)        # image row 0 = quad top: 0 at top .. 1 at bottom
        across = np.clip(1 - np.abs(u), 0, 1) ** 1.8
        a = across * up ** 1.2 * np.clip((1 - v) / 0.08, 0, 1)
        core = np.clip(1 - np.abs(u) * 3.5, 0, 1) * up
        rgb = c[None, None, :] * (1 - core[..., None] * 0.6) + 255 * core[..., None] * 0.6
    elif kind == 'ring':
        a = np.clip(1 - np.abs(r - 0.8) / 0.18, 0, 1) ** 1.5
        rgb = c[None, None, :] * np.ones_like(r)[..., None]
    else:
        raise ValueError(kind)
    arr = np.dstack([np.clip(rgb, 0, 255), np.clip(a * 255, 0, 255)]).astype(np.uint8)
    im = Image.fromarray(arr, 'RGBA')
    _TEX[key] = im
    return im


# ----------------------------------------------------------------- billboard support
_CAM = None
FX_BLEND = None     # fx blend: None = alpha blend + emit (keeps gold hue on bright skies); 'add' = additive


def set_camera(cam):
    """Optional: orient billboards CPU-side toward this camera (fallback until the engine billboards)."""
    global _CAM
    _CAM = dict(cam) if cam else None


def _face_rot(pos):
    if not _CAM:
        return (0.0, 0.0, 0.0)
    d = _v(_CAM['pos']) - _v(pos)
    n = np.linalg.norm(d)
    if n < 1e-6:
        return (0.0, 0.0, 0.0)
    d = d / n
    yaw = math.degrees(math.atan2(d[0], d[2]))
    pitch = -math.degrees(math.asin(_clamp(d[1], -1, 1)))
    return (yaw, pitch, 0.0)


def _bb(pos, size, img, key, roll=0.0, alpha=1.0, blend='fx', emit=1.0):
    pos = tuple(float(x) for x in pos)
    yaw, pitch, _ = _face_rot(pos)
    if isinstance(size, (int, float)):
        size = (float(size), float(size))
    it = {'kind': 'quad', 'billboard': True, 'pos': pos, 'rot': (yaw, pitch, roll), 'roll': roll,
          'size': size, 'img': img, 'tex_key': key, 'unlit': True, 'cast': False,
          'alpha': float(_clamp(alpha)), 'emit': emit}
    if blend == 'fx':
        blend = FX_BLEND
    if blend:
        it['blend'] = blend
    return it


# ----------------------------------------------------------------- builder
class _B:
    """Collects items in a local frame M."""

    def __init__(self, M, items=None, emit=None):
        self.M = M
        self.items = [] if items is None else items
        self.emit = emit

    def sub(self, Mlocal, emit=None):
        return _B(self.M @ Mlocal, self.items, self.emit if emit is None else emit)

    def _add(self, it, emit=None, **extra):
        e = self.emit if emit is None else emit
        if e:
            it['emit'] = e
        it.update(extra)
        self.items.append(it)
        return it

    def box(self, size, pos, color, rot=(0, 0, 0), bevel=True, emit=None, **extra):
        return self._add({'kind': 'box', 'size': tuple(float(s) for s in size), 'color': tuple(color),
                          'bevel': bevel, 'm': self.M @ mat_trs(pos, rot)}, emit, **extra)

    def boxm(self, size, Ml, color, bevel=True, emit=None, **extra):
        return self._add({'kind': 'box', 'size': tuple(float(s) for s in size), 'color': tuple(color),
                          'bevel': bevel, 'm': self.M @ Ml}, emit, **extra)

    def cyl(self, r, h, pos, color, rot=(0, 0, 0), seg=16, emit=None, **extra):
        return self._add({'kind': 'cyl', 'radius': float(r), 'height': float(h), 'segments': int(seg),
                          'color': tuple(color), 'm': self.M @ mat_trs(pos, rot)}, emit, **extra)

    def cylm(self, r, h, Ml, color, seg=16, emit=None, **extra):
        return self._add({'kind': 'cyl', 'radius': float(r), 'height': float(h), 'segments': int(seg),
                          'color': tuple(color), 'm': self.M @ Ml}, emit, **extra)

    def rcyl(self, r, h, pos, color, rot=(0, 0, 0), rnd=0.06, seg=20, emit=None, **extra):
        return self._add({'kind': 'rcyl', 'radius': float(r), 'height': float(h), 'round': float(rnd),
                          'segments': int(seg), 'color': tuple(color), 'm': self.M @ mat_trs(pos, rot)},
                         emit, **extra)

    def sph(self, r, pos, color, sc=(1, 1, 1), rot=(0, 0, 0), emit=None, **extra):
        Ml = mat_trs(pos, rot) @ scale_m(*sc)
        return self._add({'kind': 'sphere', 'radius': float(r), 'color': tuple(color), 'm': self.M @ Ml},
                         emit, **extra)

    def tri(self, a, b, c, color, emit=None, unlit=True, **extra):
        """Flat triangle (textured quad). a, b, c local xyz. Colour is baked (unlit by default)."""
        A, Bp, C = _xf(self.M, a), _xf(self.M, b), _xf(self.M, c)
        X = Bp - A
        Y = C - A
        Z = np.cross(X, Y)
        nz = np.linalg.norm(Z)
        if nz < 1e-9:
            return None
        Z = Z / nz
        sc = 1.0 / (1.0 - 2.0 * _TRI_M / _TRI_N)
        Ml = _basis(A + 0.5 * X + 0.5 * Y, X * sc, Y * sc, Z)
        col = tuple(int(x) for x in color)
        return self._add({'kind': 'quad', 'size': (1.0, 1.0), 'img': _tri_img(col), 'tex_key': ('tri', col),
                          'unlit': unlit, 'm': Ml}, emit, **extra)


def _shade_col(base, hi, n_world, L=(-0.35, 0.85, 0.45), steps=8):
    k = max(0.0, float(np.dot(_unit(n_world), _unit(L))))
    k = round(k ** 1.4 * steps) / steps
    return _lerp(base, hi, k)


# ----------------------------------------------------------------- individual props
def _cash(B, t, kw):
    w, h, d = 1.3, 0.5, 0.7
    # layered notes: alternating slabs with tiny offsets
    n = 4
    for i in range(n):
        y = h * (i + 0.5) / n
        off = ((i * 37) % 5 - 2) * 0.012
        col = CASH if i % 2 == 0 else (72, 186, 92)
        B.box((w - 0.03 + off, h / n + 0.002, d - 0.02 - off), (off, y, -off), col, bevel=True)
    # top sheet with a lighter border and darker inner field (no symbols)
    B.box((w - 0.08, 0.025, d - 0.08), (0, h + 0.005, 0), CASH_HI, bevel=False)
    B.box((w - 0.36, 0.03, d - 0.30), (0, h + 0.01, 0), (88, 192, 98), bevel=False)
    B.rcyl(0.13, 0.035, (0, h + 0.012, 0), CASH_HI, rnd=0.01, seg=16)
    # paper band
    B.box((0.3, h + 0.06, d + 0.06), (0, h / 2, 0), BAND, bevel=True)
    B.box((0.31, 0.02, d + 0.07), (0, h * 0.5, 0), (226, 206, 150), bevel=False)


def _coin(B, t, kw, r=0.45, col=GOLD, hi=GOLD_HI, lo=GOLD_LO, emit=GOLD_EMIT):
    flat = kw.get('flat', False)
    th = r * 0.32
    if flat:
        S = B.sub(trans(0, th / 2, 0), emit=emit)
    else:
        S = B.sub(rot_x(90), emit=emit)       # disc axis -> +Z (face toward camera)
    S.rcyl(r, th, (0, 0, 0), lo, rnd=th * 0.45, seg=24)
    S.cyl(r * 0.74, th + 0.03, (0, 0, 0), col, seg=24)
    S.cyl(r * 0.5, th + 0.06, (0, 0, 0), hi, seg=8)
    S.cyl(r * 0.2, th + 0.075, (0, 0, 0), GOLD_PALE if col == GOLD else hi, seg=8)


def _penny(B, t, kw):
    _coin(B, t, kw, r=0.24, col=COPPER, hi=COPPER_HI, lo=(170, 80, 40), emit=0.12)


def _nugget(B, t, kw):
    S = B.sub(np.eye(4), emit=GOLD_EMIT)
    S.box((0.5, 0.34, 0.42), (0, 0.18, 0), GOLD, rot=(20, 8, -6))
    S.box((0.34, 0.3, 0.34), (0.15, 0.3, 0.05), GOLD_HI, rot=(50, 20, 30))
    S.box((0.3, 0.24, 0.3), (-0.16, 0.24, -0.08), GOLD_LO, rot=(-25, -15, 20))
    S.box((0.18, 0.16, 0.18), (0.02, 0.44, -0.04), GOLD_PALE, rot=(40, 35, 10))


def _gem(B, size=1.0, emit=0.35, hues=None):
    """Brilliant-cut gem centred on the girdle, table up. Facet colours follow world normals (glints)."""
    base, hi, deep, deep_hi = hues or ((40, 178, 236), (225, 255, 255), (16, 112, 196), (90, 210, 250))
    R = 0.5 * size
    T = R * 0.52           # table radius
    hc = R * 0.52          # crown height
    hp = R * 1.05          # pavilion depth
    n = 8
    rot3 = B.M[:3, :3]
    S = B.sub(np.eye(4), emit=emit)
    g = [(R * math.cos(2 * math.pi * (i + 0.5) / n), 0.0, R * math.sin(2 * math.pi * (i + 0.5) / n)) for i in range(n)]
    tb = [(T * math.cos(2 * math.pi * i / n), hc, T * math.sin(2 * math.pi * i / n)) for i in range(n)]
    tip = (0.0, -hp, 0.0)
    top = (0.0, hc, 0.0)

    def nrm(a, b, c):
        n_ = np.cross(_v(b) - _v(a), _v(c) - _v(a))
        cen = (_v(a) + _v(b) + _v(c)) / 3
        if np.dot(n_, cen - _v((0, 0, 0))) < 0:
            n_ = -n_
        return rot3 @ _unit(n_)

    for i in range(n):
        j = (i + 1) % n
        # table fan
        S.tri(top, tb[j], tb[i], _shade_col((150, 236, 255), (255, 255, 255), nrm(top, tb[j], tb[i])))
        # crown: star facet (table edge -> girdle point) and two upper-girdle triangles
        a, b2, c = tb[i], tb[j], g[i]
        S.tri(a, b2, c, _shade_col(base, hi, nrm(a, b2, c)))
        a, b2, c = tb[i], g[i], g[(i - 1) % n]
        S.tri(a, b2, c, _shade_col(_lerp(base, hi, 0.25), hi, nrm(a, b2, c)))
        # pavilion
        a, b2, c = g[i], g[j], tip
        S.tri(a, b2, c, _shade_col(deep, deep_hi, nrm(a, b2, c)))


def _diamond(B, t, kw):
    _gem(B, float(kw.get('size', 1.0)), float(kw.get('emit', 0.35)))


def _chest(B, t, kw):
    op = _clamp(float(kw.get('open', 0.0)))
    W, H, D = 1.6, 0.92, 1.05
    # base body
    B.box((W, H, D), (0, H / 2, 0), WOOD)
    for y in (0.3, 0.62):          # plank grooves
        for z in (D / 2 + 0.005, -D / 2 - 0.005):
            B.box((W - 0.1, 0.035, 0.02), (0, y, z), WOOD_LO, bevel=False)
    G = B.sub(np.eye(4), emit=GOLD_EMIT)
    for x in (-W / 2 + 0.12, W / 2 - 0.12):          # vertical gold straps wrapping the base
        G.box((0.18, H + 0.02, D + 0.06), (x, H / 2, 0), GOLD)
    G.box((W + 0.06, 0.12, D + 0.06), (0, H - 0.04, 0), GOLD_LO)    # top rim
    G.box((W + 0.04, 0.1, D + 0.04), (0, 0.045, 0), GOLD_LO)        # bottom rim (bottom just below the body: no z-fight)
    for x in (-W / 2, W / 2):                         # corner caps
        for z in (-D / 2, D / 2):
            G.box((0.16, H * 0.98, 0.16), (x, H / 2, z), GOLD_HI)
    # inside (visible when open): dark interior + treasure heap
    if op > 0.02:
        B.box((W - 0.16, 0.04, D - 0.16), (0, H - 0.01, 0), (60, 30, 16), bevel=False)
        T = B.sub(np.eye(4), emit=0.3)
        T.sph(0.5, (0, H - 0.02, 0), GOLD, sc=(1.42, 0.62, 0.9))
        for i, (x, z, a) in enumerate([(-0.45, 0.15, 20), (0.3, -0.1, -30), (0.05, 0.25, 50), (0.5, 0.2, 10),
                                       (-0.2, -0.2, -60)]):
            T.cyl(0.17, 0.06, (x, H + 0.18 - abs(x) * 0.12, z), GOLD_HI, rot=(a, 25, 15 * (i - 2)), seg=12)
        _gem(B.sub(trans(-0.1, H + 0.3, 0.05) @ rot_z(15)), 0.32, emit=0.5)
    # lid: hinged at the back top edge
    ang = -110.0 * op
    L = B.sub(trans(0, H, -D / 2) @ rot_x(ang) @ trans(0, 0, D / 2))   # arch centre frame
    R = D / 2
    segs = 4
    LG = L.sub(np.eye(4), emit=GOLD_EMIT)
    for k in range(segs):
        th = math.pi * (k + 0.5) / segs
        n = _v((0, math.sin(th), math.cos(th)))
        x = _v((1, 0, 0))
        z = np.cross(x, n)
        chord = 2 * R * math.sin(math.pi / segs / 2) * 1.08
        Mp = _basis(n * (R - 0.06), x, n, z)
        L.boxm((W - 0.04, 0.12, chord), Mp, WOOD if k % 2 == 0 else WOOD_HI)
        for bx in (-W / 2 + 0.12, W / 2 - 0.12):
            LG.boxm((0.2, 0.13, chord + 0.01), _basis(n * (R - 0.04) + x * bx, x, n, z), GOLD)
        LG.boxm((0.17, 0.14, chord), _basis(n * (R - 0.05) + x * (-W / 2 + 0.02), x, n, z), GOLD_HI)
        LG.boxm((0.17, 0.14, chord), _basis(n * (R - 0.05) + x * (W / 2 - 0.02), x, n, z), GOLD_HI)
    # end caps (half discs) + lid front lip
    for sx in (-1, 1):
        x0 = sx * (W / 2 - 0.03)
        for k in range(segs):
            a0 = math.pi * k / segs
            a1 = math.pi * (k + 1) / segs
            p0 = (x0, R * math.sin(a0) * 0.95, R * math.cos(a0) * 0.95)
            p1 = (x0, R * math.sin(a1) * 0.95, R * math.cos(a1) * 0.95)
            L.tri((x0, 0, 0), p0, p1, (150, 88, 40))
    LG.box((W + 0.06, 0.12, 0.14), (0, 0.04, R - 0.02), GOLD_LO)
    LG.box((W + 0.06, 0.12, 0.14), (0, 0.04, -R + 0.02), GOLD_LO)
    # lock plate (on the lid front lip + base)
    LG.box((0.34, 0.36, 0.08), (0, 0.02, R + 0.04), GOLD_HI)
    LG.box((0.08, 0.14, 0.02), (0, -0.02, R + 0.09), (60, 34, 14), bevel=False, emit=0.0)
    if kw.get('glow') and op > 0.05:
        k = op * (0.85 + 0.15 * math.sin(t * 5.0))
        c = _xf(B.M, (0, H + 0.4, 0))
        B.items.append(glow(c, 1.3 * k + 0.4, (255, 196, 80), strength=0.6 * k))
        B.items.extend(beam(_xf(B.M, (0, H, 0)), 3.2 * k, 0.7, (255, 206, 100), alpha=0.45))


def _rivet(B, pos, r=0.07, col=GOLD_HI):
    B.sph(r, pos, col, sc=(1, 1, 0.6))


def _vault(B, t, kw):
    door = _clamp(float(kw.get('door', 0.0)))
    S = 2.2
    h = S / 2
    FEET = 0.16
    E = 0.22 if 'emit' not in kw else float(kw['emit'])
    V = B.sub(trans(0, FEET + h, 0), emit=E)       # vault centre frame
    # feet
    for x in (-0.82, 0.82):
        for z in (-0.82, 0.82):
            V.box((0.42, FEET + 0.08, 0.42), (x, -h - FEET / 2 + 0.02, z), GOLD_DEEP)
    # body
    V.box((S, S, S), (0, 0, 0), GOLD)
    # corner caps (darker, chunky)
    c = h - 0.22
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                V.box((0.5, 0.5, 0.5), (x * (c + 0.03), y * (c + 0.03), z * (c + 0.03)), GOLD_LO)
    # edge bars between caps
    for x in (-1, 1):
        for z in (-1, 1):
            V.box((0.26, S - 0.9, 0.26), (x * (h - 0.1), 0, z * (h - 0.1)), GOLD_LO)
    for y in (-1, 1):
        for z in (-1, 1):
            V.box((S - 0.9, 0.26, 0.26), (0, y * (h - 0.1), z * (h - 0.1)), GOLD_LO)
        for x in (-1, 1):
            V.box((0.26, 0.26, S - 0.9), (x * (h - 0.1), y * (h - 0.1), 0), GOLD_LO)
    # raised plates with rivets on top / back / sides
    P = S - 0.78
    for face in ('top', 'back', 'left', 'right'):
        if face == 'top':
            Mf = trans(0, h, 0) @ rot_x(-90)
        elif face == 'back':
            Mf = trans(0, 0, -h) @ rot_y(180)
        elif face == 'left':
            Mf = trans(-h, 0, 0) @ rot_y(-90)
        else:
            Mf = trans(h, 0, 0) @ rot_y(90)
        F = V.sub(Mf)
        F.box((P, P, 0.1), (0, 0, 0.02), GOLD_HI)
        F.box((P - 0.3, P - 0.3, 0.1), (0, 0, 0.05), GOLD)
        for sx in (-1, 1):
            for sy in (-1, 1):
                _rivet(F, (sx * (P / 2 - 0.12), sy * (P / 2 - 0.12), 0.08))
        if face in ('left', 'right'):           # carry handle
            F.box((0.16, 0.16, 0.34), (0, 0.42, 0.2), GOLD_LO)
            F.box((0.16, 0.16, 0.34), (0, -0.42, 0.2), GOLD_LO)
            F.box((0.2, 1.0, 0.18), (0, 0, 0.38), GOLD_HI)
        if face == 'top':                        # star emblem
            _star(F.sub(trans(0, 0, 0.1)), 0.36, GOLD_PALE)
    # front: frame plate + door
    F = V.sub(trans(0, 0, h))
    F.box((P + 0.1, P + 0.1, 0.08), (0, 0, 0.01), GOLD_HI)
    F.cyl(0.84, 0.1, (0, 0, 0.04), GOLD_DEEP, rot=(0, 90, 0), seg=28)          # dark door seam ring
    if door > 0.01:
        F.cyl(0.72, 0.11, (0, 0, 0.06), (255, 196, 70), rot=(0, 90, 0), seg=28, emit=0.7)
    ang = -115.0 * door
    hx = -0.84
    Dm = F.sub(trans(hx, 0, 0.14) @ rot_y(ang) @ trans(-hx, 0, 0))
    Dm.cyl(0.8, 0.2, (0, 0, 0.02), GOLD, rot=(0, 90, 0), seg=28)
    Dm.cyl(0.66, 0.22, (0, 0, 0.03), GOLD_HI, rot=(0, 90, 0), seg=28)
    Dm.cyl(0.5, 0.235, (0, 0, 0.03), GOLD, rot=(0, 90, 0), seg=28)
    for i in range(12):
        a = 2 * math.pi * i / 12
        _rivet(Dm, (0.73 * math.cos(a), 0.73 * math.sin(a), 0.13), r=0.065, col=GOLD_PALE)
    # spoked wheel handle with a gem hub
    wa = float(kw.get('wheel', 0.0)) + door * 200.0
    Wh = Dm.sub(trans(0, 0, 0.22) @ rot_z(wa))
    Wh.cyl(0.2, 0.18, (0, 0, 0.02), GOLD_DEEP, rot=(0, 90, 0), seg=16)
    for k in range(4):
        a = 45 + 90 * k
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        Wh.box((0.13, 0.62, 0.13), (ca * 0.36, sa * 0.36, 0.1), GOLD_LO, rot=(0, 0, a - 90))
        Wh.sph(0.12, (ca * 0.68, sa * 0.68, 0.1), GOLD_HI)
    _gem(Wh.sub(trans(0, 0, 0.16) @ rot_x(90)), 0.42, emit=0.2)
    # hinge barrels
    for y in (0.42, -0.42):
        F.cyl(0.1, 0.36, (hx - 0.02, y, 0.16), GOLD_LO, seg=12)
    # light spilling out of an open door
    if door > 0.01:
        fc = _xf(V.M, (0.1, 0, h + 0.5))
        B.items.append(glow(fc, 0.9 + 1.0 * door, (255, 186, 70), strength=min(0.5, door * 0.9)))
        for k in range(5):
            a = math.radians(-40 + 20 * k + 6 * math.sin(t * 1.5 + k))
            d = np.array([math.sin(a) * 0.6, 0.25 * math.cos(k), 1.0])
            p0 = _xf(V.M, (0.05, 0, h + 0.2))
            p1 = p0 + (V.M[:3, :3] @ _unit(d)) * (2.5 + 2.5 * door)
            B.items.extend(trail(p1, p0, 0.55 * door + 0.2, (255, 214, 120), fade=True, alpha=0.45))
    if kw.get('rays'):
        cen = _xf(V.M, (0, 0.2, 0))
        nr = 9
        for k in range(nr):
            a = 2 * math.pi * k / nr + t * 0.25
            el = 0.35 + 0.25 * math.sin(k * 1.7)
            d = np.array([math.cos(a) * math.cos(el), math.sin(el) + 0.25, math.sin(a) * math.cos(el)])
            L = 7.0 + 2.0 * math.sin(t * 1.3 + k * 2.1)
            B.items.extend(trail(cen + _unit(d) * L, cen, 1.1, (255, 196, 90), fade=True, alpha=0.32))
        B.items.append(glow(cen, 3.4, (255, 186, 70), strength=0.45))


def _star(B, r, col, emit=None, pts=5, thick=0.08):
    """Chunky 5-point star in the local XY plane facing +Z (triangles on both faces + body)."""
    outer = [(r * math.sin(2 * math.pi * k / pts), r * math.cos(2 * math.pi * k / pts)) for k in range(pts)]
    inner = [(0.45 * r * math.sin(2 * math.pi * (k + 0.5) / pts), 0.45 * r * math.cos(2 * math.pi * (k + 0.5) / pts))
             for k in range(pts)]
    z = thick
    shade_hi = col
    shade_lo = _lerp(col, (180, 110, 20), 0.35)
    for k in range(pts):
        o = outer[k]
        i0 = inner[(k - 1) % pts]
        i1 = inner[k]
        B.tri((0, 0, z), (i0[0], i0[1], z), (o[0], o[1], z), shade_hi, emit=emit or 0.6)
        B.tri((0, 0, z), (o[0], o[1], z), (i1[0], i1[1], z), shade_lo, emit=emit or 0.6)


def _shovel(B, t, kw):
    G = B.sub(np.eye(4), emit=0.2)
    # handle: wood-cored gold shaft (all gold per brief)
    G.cyl(0.13, 3.0, (0, 0.1, 0), GOLD, seg=12)
    G.cyl(0.15, 0.5, (0, -0.2, 0), GOLD_LO, seg=12)              # grip wrap
    for y in (-0.35, -0.2, -0.05):
        G.cyl(0.16, 0.05, (0, y, 0), GOLD_DEEP, seg=12)
    # D-grip at the bottom end
    G.box((0.7, 0.16, 0.2), (0, -1.72, 0), GOLD_HI)
    G.box((0.14, 0.38, 0.18), (-0.3, -1.55, 0), GOLD)
    G.box((0.14, 0.38, 0.18), (0.3, -1.55, 0), GOLD)
    G.cyl(0.17, 0.18, (0, -1.38, 0), GOLD_LO, seg=12)
    # collar + blade at the top
    G.cyl(0.2, 0.36, (0, 1.65, 0), GOLD_LO, seg=12)
    by = 2.35
    G.box((1.05, 1.0, 0.12), (0, by, 0), GOLD_HI)
    G.box((0.74, 0.74, 0.12), (0, by + 0.5, 0), GOLD_HI, rot=(0, 0, 45))   # pointed tip
    G.box((0.12, 1.0, 0.24), (-0.5, by, 0.05), GOLD)               # raised side lips
    G.box((0.12, 1.0, 0.24), (0.5, by, 0.05), GOLD)
    G.box((1.1, 0.14, 0.26), (0, by - 0.48, 0.03), GOLD_LO)       # step at the blade top
    G.box((0.16, 0.9, 0.06), (0, by + 0.1, -0.06), GOLD_LO)       # spine on the back
    G.box((0.2, 0.75, 0.04), (0, by + 0.05, 0.065), GOLD_PALE)    # front highlight ridge


def _bucket(B, t, kw):
    fill = _clamp(float(kw.get('fill', 0.0)))
    H = 1.2
    r0, r1 = 0.5, 0.62
    n = 20
    met, met_hi, met_lo = (176, 184, 196), (214, 222, 232), (130, 138, 150)
    tilt = math.atan2(r1 - r0, H)
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        rm = (r0 + r1) / 2
        w = 2 * math.pi * rm / n * 1.12
        col = met if i % 4 else met_hi
        Ml = rot_y(-math.degrees(a) + 90) @ trans(0, H / 2, rm) @ rot_x(math.degrees(tilt))
        B.boxm((w, H, 0.05), Ml, col, bevel=False)
    B.cyl(r0, 0.06, (0, 0.03, 0), met_lo, seg=n)
    # rolled rim and two bands
    for (y, rr, th, col) in ((H, r1 + 0.03, 0.1, met_hi), (H * 0.62, r0 + (r1 - r0) * 0.62 + 0.03, 0.07, met_lo),
                             (H * 0.15, r0 + (r1 - r0) * 0.15 + 0.03, 0.07, met_lo)):
        for i in range(n):
            a = 2 * math.pi * i / n
            Ml = rot_y(-math.degrees(a) + 90) @ trans(0, y, rr)
            B.boxm((2 * math.pi * rr / n * 1.15, th, th), Ml, col, bevel=False)
    # handle ears + wire handle
    ha = float(kw.get('handle', 60.0))     # 0 = upright, 90 = lying back
    for sx in (-1, 1):
        B.box((0.08, 0.2, 0.16), (sx * (r1 + 0.02), H - 0.12, 0), met_lo)
    pts = []
    for k in range(13):
        a = math.pi * k / 12
        p = _v((-math.cos(a) * (r1 + 0.05), math.sin(a) * 0.75, 0))
        p = rot_x(-ha)[:3, :3] @ p
        pts.append(_xf(B.M, p + _v((0, H - 0.12, 0))))
    B.items.extend(_tube(pts, 0.035, [(90, 96, 108)]))
    B.sph(0.06, (-(r1 + 0.05), H - 0.12, 0), met_lo)
    B.sph(0.06, ((r1 + 0.05), H - 0.12, 0), met_lo)
    # interior + coins
    if fill > 0.01:
        lvl = 0.08 + (H - 0.12) * min(fill, 0.92) / 0.92
        rl = r0 + (r1 - r0) * lvl / H - 0.03
        G = B.sub(np.eye(4), emit=0.22)
        G.cyl(rl, 0.04, (0, lvl, 0), GOLD, seg=n)
        rng = random.Random(7)
        for i in range(10):
            a = rng.uniform(0, 2 * math.pi)
            rr = rng.uniform(0, rl * 0.85)
            G.cyl(0.15, 0.05, (rr * math.cos(a), lvl + 0.03 + rng.uniform(0, 0.04), rr * math.sin(a)),
                  GOLD_HI if i % 2 else GOLD, rot=(rng.uniform(0, 90), rng.uniform(-25, 25), rng.uniform(-25, 25)),
                  seg=12)
        if fill > 0.85:
            k = (fill - 0.85) / 0.15
            G.sph(rl, (0, lvl, 0), GOLD, sc=(1.0, 0.25 + 0.55 * k, 1.0))
            for i in range(8):
                a = 2 * math.pi * i / 8 + 0.3
                rr = rl * 0.55
                G.cyl(0.15, 0.05, (rr * math.cos(a), lvl + 0.18 * k + 0.12 * (1 - rr / rl), rr * math.sin(a)),
                      GOLD_HI, rot=(a * 50, 35, 10), seg=12)
            G.cyl(0.15, 0.05, (0, lvl + rl * (0.25 + 0.55 * k) * 0.5 + 0.03, 0), GOLD_PALE, rot=(20, 15, 0), seg=12)
    else:
        B.cyl(r0 - 0.02, 0.02, (0, 0.07, 0), (96, 102, 112), seg=n)


def _rock(B, t, kw, s=1.0, tone=0):
    greys = [((128, 130, 138), (160, 162, 170), (98, 100, 108)), ((140, 136, 128), (170, 166, 156), (104, 100, 94))]
    base, hi, lo = greys[tone % 2]
    B.box((0.5 * s, 0.34 * s, 0.44 * s), (0, 0.17 * s, 0), base, rot=(15, 6, -5))
    B.box((0.36 * s, 0.26 * s, 0.34 * s), (0.08 * s, 0.3 * s, 0.02 * s), hi, rot=(55, 18, 22))
    B.box((0.3 * s, 0.22 * s, 0.3 * s), (-0.14 * s, 0.14 * s, -0.08 * s), lo, rot=(-30, -12, 18))
    B.box((0.22 * s, 0.18 * s, 0.22 * s), (0.17 * s, 0.11 * s, 0.13 * s), base, rot=(10, 30, 8))


def _gravel(B, t, kw):
    n = int(kw.get('n', 7))
    sp = float(kw.get('spread', 0.35))
    rng = random.Random(int(kw.get('seed', 3)))
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0, sp)
        s = rng.uniform(0.07, 0.13)
        col = [(120, 122, 130), (150, 152, 160), (104, 100, 96)][i % 3]
        B.box((s, s * 0.8, s * 1.1), (r * math.cos(a), s * 0.4, r * math.sin(a)), col,
              rot=(rng.uniform(0, 90), rng.uniform(-20, 20), rng.uniform(-20, 20)))


def _layer(B, y, h, col, bitten, inset=0.0, w=1.0, bevel=True, rot=(0, 0, 0), edge=None):
    """Square layer w x w; bitten removes the front-right corner (+X, +Z) with a bite arc."""
    hw = w / 2 - inset
    if not bitten:
        B.box((2 * hw, h, 2 * hw), (0, y, 0), col, rot=rot, bevel=bevel)
        return
    cut = 0.42 * w
    B.box((2 * hw, h, 2 * hw - cut), (0, y, -cut / 2), col, rot=rot, bevel=bevel)
    B.box((2 * hw - cut, h, cut), (-cut / 2, y, hw - cut / 2), col, rot=rot, bevel=bevel)
    # bite scallops
    for k in range(3):
        a = math.radians(15 + 30 * k)
        B.box((0.13, h, 0.13), (hw - cut + math.cos(a) * 0.12 + 0.02, y, hw - cut + math.sin(a) * 0.12 + 0.02),
              col, rot=(math.degrees(a), 0, 0), bevel=bevel)


def _sandwich(B, t, kw):
    bit = bool(kw.get('bitten', False))
    crumb, crust = (252, 234, 184), (204, 134, 58)

    def slice_(y):
        _layer(B, y + 0.1, 0.2, crust, bit)
        _layer(B, y + 0.1, 0.212, crumb, bit, inset=0.07)     # pale cut faces show top and bottom

    slice_(0.0)
    y = 0.2
    _layer(B, y + 0.035, 0.07, (106, 206, 72), bit, inset=-0.06)      # lettuce
    for k in range(10):                                               # wavy frill
        a = 2 * math.pi * (k + 0.5) / 10
        if bit and 0.0 < a < 1.75:
            continue
        rr = 0.58 / max(abs(math.cos(a)), abs(math.sin(a)))
        rr = min(rr, 0.72)
        B.box((0.24, 0.08, 0.24), (rr * math.cos(a), y + 0.03, rr * math.sin(a)), (86, 186, 58),
              rot=(-math.degrees(a), 0, 20 if k % 2 else -20))
    y += 0.07
    _layer(B, y + 0.04, 0.08, (242, 126, 140), bit, inset=-0.02)      # ham
    y += 0.08
    if bit:
        _layer(B, y + 0.03, 0.06, (255, 204, 50), True, inset=-0.04)   # cheese
    else:
        B.box((1.02, 0.06, 1.02), (0, y + 0.03, 0), (255, 204, 50), rot=(14, 0, 0))
    y += 0.06
    slice_(y)


def _sandwich_bag(B, t, kw):
    L = float(kw.get('loop', 0.45))
    bw, bh, bd = 1.2, 0.95, 1.1
    top = -L
    # string loop (two strands from the origin to the zip ends)
    for sx in (-1, 1):
        B.items.extend(_tube([_xf(B.M, (0, 0, 0)), _xf(B.M, (sx * bw * 0.4, top + 0.02, 0))], 0.025,
                             [(240, 240, 240)]))
    B.sph(0.05, (0, 0, 0), (240, 240, 240))
    # flat sandwich lying on the bag bottom: its layered side shows through the bag
    _sandwich(B.sub(trans(0, top - bh + 0.04, 0) @ rot_y(8) @ scale_m(0.78)), t, {})
    # zip strip (proud of the bag top: no z-fight) + translucent bag
    B.box((bw + 0.06, 0.16, 0.16), (0, top - 0.02, 0), (70, 150, 255), bevel=True)          # zip seam
    B.box((bw + 0.08, 0.05, 0.2), (0, top - 0.11, 0), (220, 70, 80), bevel=False)
    B.box((bw, bh, bd), (0, top - bh / 2 - 0.02, 0), (226, 240, 255), alpha=0.32, bevel=True, cast=False)
    B.box((bw, 0.3, bd * 0.5), (0, top - 0.12, 0), (226, 240, 255), alpha=0.3, bevel=True, cast=False)  # pinched top
    B.box((0.1, bh * 0.7, 0.02), (-bw * 0.34, top - bh * 0.5, bd / 2 + 0.012), (255, 255, 255), alpha=0.6,
          bevel=False, unlit=True)


def _toothbrush(B, t, kw):
    blue, blue_hi, blue_lo = (40, 120, 250), (110, 176, 255), (24, 80, 200)
    # handle from y=-0.55 to 1.25, neck, head 1.25..1.55 (origin = grip)
    B.box((0.32, 1.2, 0.3), (0, 0.05, 0), blue)
    B.box((0.36, 0.5, 0.34), (0, -0.25, 0), blue_lo)                   # rubber grip
    for y in (-0.38, -0.25, -0.12):
        B.box((0.38, 0.06, 0.36), (0, y, 0), blue_hi, bevel=False)
    B.box((0.22, 0.5, 0.2), (0, 0.85, 0), blue)
    B.box((0.3, 0.55, 0.22), (0, 1.33, 0), blue)
    B.box((0.1, 0.9, 0.04), (0, 0.15, 0.15), blue_hi, bevel=False)     # stripe on the front
    B.box((0.27, 0.48, 0.28), (0, 1.35, 0.24), WHITE)                  # bristle block
    B.box((0.27, 0.12, 0.29), (0, 1.5, 0.245), (120, 210, 255))        # mint tip
    B.box((0.36, 0.14, 0.32), (0, -0.62, 0), blue_hi)                  # end cap


def _teacup(B, t, kw):
    pink = (255, 130, 160)
    B.rcyl(0.5, 0.07, (0, 0.035, 0), WHITE, rnd=0.03, seg=24)
    B.cyl(0.36, 0.075, (0, 0.04, 0), (236, 236, 240), seg=24)
    B.cyl(0.52, 0.02, (0, 0.06, 0), pink, seg=24)
    B.cyl(0.22, 0.05, (0, 0.09, 0), (236, 236, 240), seg=16)
    B.cyl(0.33, 0.44, (0, 0.34, 0), WHITE, seg=20)
    B.cyl(0.345, 0.08, (0, 0.44, 0), pink, seg=20)
    B.cyl(0.29, 0.02, (0, 0.555, 0), (150, 90, 50), seg=20)          # tea surface
    B.box((0.08, 0.3, 0.1), (0.42, 0.34, 0), WHITE)
    B.box((0.16, 0.08, 0.1), (0.37, 0.47, 0), WHITE)
    B.box((0.16, 0.08, 0.1), (0.37, 0.21, 0), WHITE)


def _crown(B, t, kw):
    G = B.sub(np.eye(4), emit=0.2)
    r = 0.32
    n = 10
    for i in range(n):
        a = 2 * math.pi * i / n
        G.boxm((2 * math.pi * r / n * 1.12, 0.22, 0.06), rot_y(-math.degrees(a) + 90) @ trans(0, 0.11, r),
               GOLD if i % 2 else GOLD_HI, bevel=False)
    for i in range(5):
        a = 2 * math.pi * i / 5
        Ml = rot_y(-math.degrees(a) + 90) @ trans(0, 0.24, r - 0.01) @ rot_z(45)
        G.boxm((0.17, 0.17, 0.06), Ml, GOLD_HI, bevel=False)
        G.sph(0.045, (r * math.cos(a) * 1.0, 0.39, r * math.sin(a) * 1.0), GOLD_PALE)
        gem = [(230, 40, 60), (60, 120, 255), (40, 200, 120)][i % 3]
        G.sph(0.055, ((r + 0.035) * math.cos(a + math.pi / 5), 0.11, (r + 0.035) * math.sin(a + math.pi / 5)),
              gem, emit=0.3)
    G.cyl(r * 0.95, 0.04, (0, 0.03, 0), (180, 30, 50), seg=20, emit=0.0)   # velvet floor


def _slipper(B, t, kw):
    col = tuple(kw.get('color', (120, 186, 255)))
    lo = _lerp(col, (30, 50, 90), 0.25)
    B.box((0.56, 0.1, 1.1), (0, 0.05, 0), (236, 226, 210))                      # sole
    B.sph(0.5, (0, 0.1, 0.2), col, sc=(0.56, 0.42, 1.0))                         # toe cap
    B.box((0.56, 0.2, 0.5), (0, 0.18, -0.26), lo)                                # heel wall
    B.box((0.42, 0.06, 0.4), (0, 0.13, -0.22), (250, 240, 236), bevel=False)     # inside lining
    for k in range(7):                                                           # fluffy collar
        a = math.pi * k / 6
        B.sph(0.11, (0.24 * math.cos(a), 0.3, 0.02 + 0.08 * math.sin(a) - 0.02 * k), (255, 255, 255))
    B.sph(0.13, (0, 0.36, 0.46), (255, 255, 255), sc=(1, 0.8, 1))               # pom


def _scale_pad(B, t, kw):
    B.box((1.3, 0.22, 1.3), (0, 0.11, 0), WHITE)
    B.box((1.12, 0.05, 0.86), (0, 0.235, -0.12), (70, 76, 90))
    B.box((1.2, 0.1, 0.1), (0, 0.04, 0.0), (200, 204, 214), bevel=False)
    # blank dial window on the front edge (top surface, toward +Z)
    B.cyl(0.18, 0.05, (0, 0.235, 0.47), (210, 214, 222), seg=20)
    B.cyl(0.14, 0.06, (0, 0.24, 0.47), (250, 252, 230), seg=20)
    B.box((0.02, 0.012, 0.12), (0.02, 0.272, 0.47), (230, 40, 50), rot=(25, 0, 0), bevel=False)


def _drone(B, t, kw):
    wh, wh_lo = (248, 248, 252), (206, 212, 224)
    dark = (40, 44, 56)
    accent = (255, 120, 40)
    # body pod
    B.box((0.7, 0.32, 0.86), (0, 0, 0), wh)
    B.sph(0.36, (0, 0.14, -0.02), wh, sc=(1.0, 0.55, 1.15))
    B.box((0.72, 0.06, 0.88), (0, -0.1, 0), accent, bevel=False)
    B.box((0.5, 0.12, 0.6), (0, -0.2, 0), wh_lo)
    # camera eye (front underside)
    B.sph(0.16, (0, -0.18, 0.36), dark)
    B.sph(0.06, (-0.05, -0.15, 0.5), (160, 200, 255), emit=0.4)
    # blinking light on the back
    on = (t * 1.6) % 1.0 < 0.3
    B.sph(0.07, (0, 0.24, -0.38), (255, 60, 60) if on else (120, 30, 30), emit=1.0 if on else 0.0)
    if on:
        B.items.append(glow(_xf(B.M, (0, 0.24, -0.42)), 0.45, (255, 80, 80), strength=0.8))
    # arms + rotors
    arm = 0.62
    for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        a = math.degrees(math.atan2(sx, sz))
        B.box((0.14, 0.1, arm * 1.414), (sx * arm / 2, 0.02, sz * arm / 2), wh_lo, rot=(a, 0, 0))
        hx, hz = sx * arm, sz * arm
        B.cyl(0.11, 0.2, (hx, 0.08, hz), dark, seg=12)
        B.cyl(0.04, 0.08, (hx, 0.21, hz), (200, 200, 210), seg=8)
        spin = (1 if k % 2 == 0 else -1) * t * 1450.0 + k * 37
        for b in range(2):
            B.box((0.68, 0.02, 0.09), (hx, 0.22, hz), (60, 64, 76), rot=(spin + 90 * b, 0, 4), bevel=False)
        flick = 0.3 + 0.12 * (int(t * 30 + k) % 2)
        B.cyl(0.38, 0.015, (hx, 0.225, hz), (210, 216, 230), seg=20, alpha=flick, cast=False)
        B.cyl(0.39, 0.03, (hx, 0.225, hz), (255, 255, 255), seg=20, alpha=0.12, cast=False, unlit=True)
        B.box((0.06, 0.06, 0.06), (hx, 0.04, hz + sz * 0.12), (80, 255, 140) if k < 2 else (255, 80, 80),
              emit=0.8, bevel=False)
    # skids
    for sx in (-1, 1):
        B.box((0.06, 0.26, 0.06), (sx * 0.26, -0.3, 0.18), wh_lo, rot=(0, 0, -sx * 12))
        B.box((0.06, 0.26, 0.06), (sx * 0.26, -0.3, -0.18), wh_lo, rot=(0, 0, -sx * 12))
        B.box((0.08, 0.07, 0.8), (sx * 0.3, -0.43, 0), dark)
    pay = kw.get('payload', None)
    if pay:
        L = float(kw.get('string', 2.0))
        sw = float(kw.get('swing', 1.0))
        ax = 7.0 * sw * math.sin(t * 2.3)
        az = 4.0 * sw * math.sin(t * 1.7 + 1.0)
        top = (0, -0.26, 0)
        Ms = trans(*top) @ rot_z(ax) @ rot_x(az)
        end = Ms @ np.array([0, -L, 0, 1.0])
        B.items.extend(_tube([_xf(B.M, top), _xf(B.M, end[:3])], 0.025, [(245, 245, 245)]))
        P = B.sub(Ms @ trans(0, -L, 0))
        if pay == 'sandwich_bag':
            _sandwich_bag(P, t, {'loop': 0.35})
        elif pay in _BUILDERS:
            _BUILDERS[pay](P, t, {})


RING = (0.0, 1.05, 0.34)       # local xyz of the mailbox_anchor rope ring (centre)


def mailbox_ring(pos, yaw=0.0):
    """World xyz of the rope ring of a mailbox_anchor placed at pos with yaw."""
    return tuple(float(x) for x in _xf(mat_trs(pos, (yaw, 0, 0)), RING))


def _mailbox_anchor(B, t, kw):
    body = tuple(kw.get('color', (60, 120, 220)))
    body_hi = _lerp(body, (255, 255, 255), 0.3)
    post, post_lo = (236, 236, 230), (196, 196, 190)
    B.box((0.7, 0.12, 0.7), (0, 0.06, 0), (150, 150, 150))           # footing
    B.box((0.36, 3.0, 0.36), (0, 1.5, 0), post)
    B.box((0.42, 0.12, 0.42), (0, 2.6, 0), post_lo)
    B.box((0.9, 0.12, 1.0), (0, 3.0, 0.1), post_lo)                  # shelf
    # mailbox: loaf shape (box + rounded top), door on +Z
    B.box((0.8, 0.45, 1.4), (0, 3.28, 0.1), body)
    B.cyl(0.4, 1.4, (0, 3.5, 0.1), body, rot=(0, 90, 0), seg=20)
    B.box((0.82, 0.47, 0.06), (0, 3.28, 0.8), body_hi)
    B.cyl(0.41, 0.06, (0, 3.5, 0.8), body_hi, rot=(0, 90, 0), seg=20)
    B.box((0.12, 0.08, 0.08), (0, 3.4, 0.86), (240, 240, 240))
    # red flag (up)
    B.box((0.05, 0.6, 0.08), (0.43, 3.55, -0.2), (220, 40, 40))
    B.box((0.05, 0.22, 0.32), (0.43, 3.75, -0.05), (240, 50, 50))
    # eye bolt + ring on the post front
    rx, ry, rz = RING
    B.box((0.22, 0.22, 0.06), (0, ry + 0.26, 0.19), IRON_LO)
    B.cyl(0.05, 0.16, (0, ry + 0.26, 0.26), IRON_LO, rot=(0, 90, 0), seg=8)
    n = 12
    rr = 0.22
    for i in range(n):
        a = 2 * math.pi * i / n
        B.box((2 * math.pi * rr / n * 1.15, 0.07, 0.07), (rx + rr * math.cos(a), ry + rr * math.sin(a), rz),
              IRON_HI if i % 3 else IRON, rot=(0, 0, math.degrees(a) + 90), bevel=False)


def _fallback_boot(B, kind):
    if kind == 'gold':
        base, hi, lo, e = GOLD, GOLD_HI, GOLD_LO, 0.2
    else:
        base, hi, lo, e = IRON, IRON_HI, IRON_LO, 0.0
    S = B.sub(np.eye(4), emit=e)
    S.box((1.2, 0.22, 1.7), (0, 0.11, 0.18), lo)                          # thick sole
    S.box((1.12, 0.5, 1.0), (0, 0.45, 0.5), base)                         # foot
    S.rcyl(0.4, 1.1, (0, 0.42, 0.9), base, rot=(0, 0, 90), rnd=0.16, seg=16)   # rounded toe
    S.box((1.12, 1.25, 1.1), (0, 0.85, -0.1), base)                       # shaft
    S.box((1.24, 0.22, 1.22), (0, 1.42, -0.1), hi)                        # cuff
    S.box((1.16, 0.18, 0.2), (0, 0.85, 0.47), hi)                         # buckle strap
    S.box((0.3, 0.26, 0.08), (0, 0.85, 0.58), lo)
    S.cyl(0.18, 0.06, (0, 0.5, -0.7), lo, rot=(0, 90, 0), seg=12)         # heel ring for a rope
    for sx in (-1, 1):
        S.sph(0.08, (sx * 0.57, 1.1, 0.3), hi)


def _boot(kind):
    def f(B, t, kw):
        try:
            import avatar
            fn = getattr(avatar, 'boot_items', None)
        except Exception:
            fn = None
        if fn is not None:
            try:
                B.items.extend(fn(kind, B.M))
                return
            except Exception:
                pass
        _fallback_boot(B, kind)
    return f


def _strap_local(B, t, kw):
    L = float(kw.get('length', 1.6))
    a = _xf(B.M, (0, 0, 0))
    b = _xf(B.M, (0, L, 0))
    B.items.extend(strap(a, b, broken=bool(kw.get('broken', False)), ref=B.M[:3, 2]))


def _nest(B, t, kw):
    tw = [(140, 92, 50), (112, 72, 38), (170, 118, 68)]
    B.cyl(0.36, 0.1, (0, 0.08, 0), (90, 58, 30), seg=14)
    rng = random.Random(5)
    for i in range(22):
        a = 2 * math.pi * i / 22 + rng.uniform(-0.1, 0.1)
        r = 0.4 + rng.uniform(-0.04, 0.05)
        y = 0.1 + (i % 3) * 0.07
        B.box((0.46, 0.07, 0.07), (r * math.cos(a), y, r * math.sin(a)), tw[i % 3],
              rot=(-math.degrees(a) + 90 + rng.uniform(-25, 25), 0, rng.uniform(-25, 25)), bevel=False)
    B.sph(0.16, (0.04, 0.23, 0.0), (255, 255, 248), sc=(1.0, 1.3, 1.0))


# ----------------------------------------------------------------- NEW PROPS (film 7: social battery)
# phone, box (wearable cardboard box), clipboard, bird, party_horn, party_hat, confetti fx

# ---- phone
PHONE_W, PHONE_H, PHONE_D = 0.75, 1.35, 0.14
PHONE_GRIP = 0.45          # origin sits this far above the phone's bottom edge (lower third)
PHONE_CASES = {'teal': (40, 190, 205), 'coral': (255, 112, 120), 'lilac': (176, 140, 240),
               'lime': (150, 214, 60), 'yellow': (255, 200, 50), 'navy': (50, 70, 140)}


def _ss(N):
    """Supersampled canvas helper: returns (img, draw, k) at 4x; downscale with _ss_done."""
    k = 4
    im = Image.new('RGBA', (N[0] * k, N[1] * k), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im), k


def _ss_rgb(N):
    """Opaque supersampled canvas: translucent fills BLEND (PIL only blends 'RGBA' draws on RGB images)."""
    k = 4
    im = Image.new('RGB', (N[0] * k, N[1] * k), (0, 0, 0))
    return im, ImageDraw.Draw(im, 'RGBA'), k


def _ss_done(im, N):
    return im.convert('RGBA').resize(N, Image.LANCZOS)


def _heart(d, cx, cy, s, fill):
    r = s * 0.3
    d.ellipse([cx - 2 * r, cy - r * 1.6, cx, cy + r * 0.4], fill=fill)
    d.ellipse([cx, cy - r * 1.6, cx + 2 * r, cy + r * 0.4], fill=fill)
    d.polygon([(cx - 2 * r + r * 0.12, cy - r * 0.35), (cx + 2 * r - r * 0.12, cy - r * 0.35), (cx, cy + s * 0.62)],
              fill=fill)


def _smiley(d, cx, cy, r, k):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 206, 40, 255), outline=(200, 130, 20, 255),
              width=max(1, int(r * 0.12)))
    e = r * 0.16
    for sx in (-1, 1):
        d.ellipse([cx + sx * r * 0.36 - e, cy - r * 0.32 - e * 1.4, cx + sx * r * 0.36 + e, cy - r * 0.32 + e * 1.4],
                  fill=(60, 36, 20, 255))
    d.arc([cx - r * 0.58, cy - r * 0.45, cx + r * 0.58, cy + r * 0.6], 20, 160, fill=(60, 36, 20, 255),
          width=max(2, int(r * 0.14)))


def _phone_screen_img(kind):
    key = ('phone_screen', kind)
    im = _TEX.get(key)
    if im is not None:
        return im
    N = (150, 260)
    im, d, k = _ss(N)
    W, H = N[0] * k, N[1] * k
    rr = 16 * k
    if kind == 'off':
        d.rounded_rectangle([0, 0, W - 1, H - 1], rr, fill=(26, 30, 40, 255))
        d.polygon([(W * 0.55, 0), (W * 0.85, 0), (W * 0.15, H), (0, H), (0, H * 0.82)], fill=(48, 54, 70, 255))
    else:
        # bright gradient background
        top, bot = (120, 200, 255), (200, 160, 255)
        for y in range(0, H, k):
            c = _lerp(top, bot, y / H)
            d.rectangle([0, y, W, y + k], fill=c + (255,))
        mask = Image.new('L', im.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, H - 1], rr, fill=255)
        # status strip (no text): little dots
        d.rectangle([0, 0, W, 22 * k], fill=(255, 255, 255, 90))
        for i in range(3):
            d.ellipse([(12 + 10 * i) * k, 8 * k, (18 + 10 * i) * k, 14 * k], fill=(255, 255, 255, 255))
        d.rectangle([W - 32 * k, 8 * k, W - 14 * k, 15 * k], fill=(255, 255, 255, 255))
        if kind == 'msg':
            # contact bubble (avatar circle) at the top
            d.ellipse([W / 2 - 20 * k, 32 * k, W / 2 + 20 * k, 72 * k], fill=(255, 150, 200, 255))
            d.ellipse([W / 2 - 9 * k, 40 * k, W / 2 + 9 * k, 58 * k], fill=(255, 225, 200, 255))
            d.pieslice([W / 2 - 16 * k, 56 * k, W / 2 + 16 * k, 84 * k], 180, 360, fill=(120, 70, 50, 255))
            # incoming chat bubble with fake text bars + tail
            bx0, by0, bx1, by1 = 12 * k, 96 * k, W - 14 * k, 176 * k
            d.rounded_rectangle([bx0, by0, bx1, by1], 18 * k, fill=(255, 255, 255, 255))
            d.polygon([(bx0 + 10 * k, by1 - 14 * k), (bx0 - 4 * k, by1 + 12 * k), (bx0 + 34 * k, by1 - 2 * k)],
                      fill=(255, 255, 255, 255))
            for i, w in enumerate((0.78, 0.55)):
                y = by0 + (18 + 22 * i) * k
                d.rounded_rectangle([bx0 + 14 * k, y, bx0 + 14 * k + (bx1 - bx0 - 28 * k) * w, y + 10 * k], 5 * k,
                                    fill=(150, 160, 190, 255))
            _smiley(d, bx0 + 14 * k + (bx1 - bx0 - 28 * k) * 0.55 + 22 * k, by0 + 47 * k, 13 * k, k)
            # big heart + smiley reactions under the bubble
            _heart(d, W * 0.34, 214 * k, 34 * k, (255, 70, 120, 255))
            _smiley(d, W * 0.7, 206 * k, 21 * k, k)
            # reply bar at the bottom
            d.rounded_rectangle([12 * k, H - 30 * k, W - 12 * k, H - 12 * k], 9 * k, fill=(255, 255, 255, 200))
        else:   # 'on': generic home screen with coloured tiles
            cols = [(255, 110, 120), (255, 200, 60), (90, 210, 120), (70, 170, 255), (180, 120, 255),
                    (255, 150, 70), (60, 200, 200), (255, 120, 200), (130, 220, 90)]
            for i in range(9):
                cx = 26 + (i % 3) * 49
                cy = 52 + (i // 3) * 52
                d.rounded_rectangle([cx * k - 17 * k, cy * k - 17 * k, cx * k + 17 * k, cy * k + 17 * k], 9 * k,
                                    fill=cols[i] + (255,))
                d.ellipse([cx * k - 6 * k, cy * k - 6 * k, cx * k + 6 * k, cy * k + 6 * k], fill=(255, 255, 255, 220))
            d.rounded_rectangle([14 * k, H - 50 * k, W - 14 * k, H - 16 * k], 14 * k, fill=(255, 255, 255, 120))
        im.putalpha(mask)
    im = _ss_done(im, N)
    _TEX[key] = im
    return im


def _rrect(B, w, h, d, z, col, r, emit=None, **extra):
    """Rounded rectangle slab in the local XY plane centred at (0, 0, z) (two boxes + 4 corner cylinders)."""
    r = min(r, w / 2 - 1e-3, h / 2 - 1e-3)
    B.box((w, h - 2 * r, d), (0, 0, z), col, bevel=False, emit=emit, **extra)
    B.box((w - 2 * r, h, d), (0, 0, z), col, bevel=False, emit=emit, **extra)
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.cyl(r, d, (sx * (w / 2 - r), sy * (h / 2 - r), z), col, rot=(0, 90, 0), seg=10, emit=emit, **extra)


def phone_held(fwd=70.0, side='r', screen='msg', turn=None, scale=1.0, **kw):
    """prop_r / prop_l dict for a phone held up in front of the chest with the screen toward the holder's
    face. fwd = the arm's forward angle (pose arm_r[0]); the tilt compensates so the screen keeps facing
    the eyes. turn = spin about the phone's long axis toward the head (default ~25 deg inward)."""
    if turn is None:
        turn = 25.0 if side == 'r' else -25.0
    d = {'name': 'phone', 'rot': (180.0, -(25.0 + float(fwd)), 0.0), 'offset': (0.0, -0.1, 0.3),
         'screen': screen, 'turn': float(turn), 'scale': scale}
    d.update(kw)
    return d


def _phone(B, t, kw):
    screen = kw.get('screen', 'msg')
    case = kw.get('color', 'teal')
    case = PHONE_CASES.get(case, case) if isinstance(case, str) else tuple(case)
    case_lo = _lerp(case, (20, 30, 50), 0.3)
    W, H, D = PHONE_W, PHONE_H, PHONE_D
    S = B.sub(rot_y(float(kw.get('turn', 0.0))) @ trans(0, H / 2 - PHONE_GRIP, 0))   # phone centre frame
    _rrect(S, W, H, D, 0.0, case, 0.16)                   # chunky case
    _rrect(S, W + 0.03, H + 0.03, D * 0.45, 0.0, case_lo, 0.17)   # darker seam band round the edge
    _rrect(S, W - 0.1, H - 0.12, 0.02, D / 2 + 0.005, (24, 26, 34), 0.1)   # black bezel
    on = screen != 'off'
    img = _phone_screen_img(screen if screen in ('msg', 'on', 'off') else 'on')
    S._add({'kind': 'quad', 'size': (W - 0.16, H - 0.2), 'img': img, 'tex_key': ('phone_screen', screen),
            'unlit': on, 'cast': False, 'm': S.M @ trans(0, 0.0, D / 2 + 0.018)}, emit=0.9 if on else 0.0)
    S.box((0.16, 0.03, 0.02), (0, H / 2 - 0.1, D / 2 + 0.01), (60, 64, 76), bevel=False)   # speaker slot
    # back: camera bump, side buttons
    S.box((0.3, 0.3, 0.05), (-W / 2 + 0.24, H / 2 - 0.24, -D / 2 - 0.02), case_lo)
    S.cyl(0.075, 0.04, (-W / 2 + 0.24, H / 2 - 0.24, -D / 2 - 0.05), (30, 32, 40), rot=(0, 90, 0), seg=12)
    S.cyl(0.035, 0.05, (-W / 2 + 0.24, H / 2 - 0.24, -D / 2 - 0.055), (120, 160, 220), rot=(0, 90, 0), seg=8)
    S.box((0.04, 0.24, 0.06), (W / 2 + 0.02, 0.25, 0), case_lo, bevel=False)
    S.box((0.04, 0.14, 0.06), (-W / 2 - 0.02, 0.32, 0), case_lo, bevel=False)
    g = float(kw.get('glow', 0.0))
    if on and g > 0:
        B.items.append(glow(_xf(S.M, (0, 0, D / 2 + 0.15)), 0.75 * (1 + 0.3 * g), (190, 220, 255), strength=0.5 * g))


# ---- wearable cardboard box
BOX_W, BOX_H, BOX_D = 4.4, 4.2, 2.8
BOX_T = 0.1                       # wall thickness
BOX_WEAR_Y = 1.7                  # place the box origin at the avatar's feet pos + (0, BOX_WEAR_Y, 0)
BOX_HOLE_Y = 2.92                 # eye-hole height above the box origin (= Milo's eye line when worn)
BOX_HOLE_X = 0.46
KRAFT = (204, 150, 94)
KRAFT_HI = (226, 178, 120)
KRAFT_LO = (164, 112, 64)
KRAFT_EDGE = (232, 200, 150)
KRAFT_IN = (72, 48, 30)
INK = (96, 60, 34)
TAPE = (236, 206, 150)


def box_lifted(hand_m, yaw=0.0, tilt=60.0, roll=0.0, scale=1.0):
    """4x4 for prop('box', m=...) held up high by one fist gripping the BACK bottom rim (ripped off and
    shown off): the box leans back over the holder's head so its open bottom faces the camera in front
    (+Z of yaw) and down. hand_m = avatar.hand_matrix(holder, pose, side); yaw = the holder's facing."""
    p = _v(np.asarray(hand_m, float)[:3, 3])
    G = (0.0, 0.55, -BOX_D / 2 + 0.6)        # fist inside the opening, against the back wall
    return (trans(*p) @ rot_y(yaw) @ rot_x(-tilt) @ rot_z(roll) @ scale_m(scale)
            @ trans(-G[0], -G[1], -G[2]))


def box_offset(scale=1.0):
    """Local offset from an avatar's feet pos to the box origin when worn (rotate with the avatar's yaw)."""
    return (0.0, BOX_WEAR_Y * float(scale), 0.0)


def _box_M(pos, rot, m, scale, crumple=0.0):
    M = _place(m, pos, rot, scale)
    return M @ _crumple_m(crumple)


def _crumple_m(c):
    c = _clamp(float(c))
    if c <= 0:
        return np.eye(4)
    Sh = np.eye(4)
    Sh[0, 1] = 0.16 * c              # x shifts with height (leaning)
    Sh[2, 1] = -0.06 * c
    return rot_z(-7 * c) @ Sh @ scale_m(1 + 0.05 * c, 1 - 0.16 * c, 1 + 0.04 * c)


def box_top(pos=None, rot=(0, 0, 0), m=None, scale=1.0, crumple=0.0):
    """World xyz of the top centre of a 'box' placed with the same pos/rot/m/scale(/crumple)."""
    return tuple(float(x) for x in _xf(_box_M(pos, rot, m, scale, crumple), (0, BOX_H, 0)))


def _corrugate(d, W, H, k, col, step=10, vertical=True, alpha=40):
    for i in range(0, W if vertical else H, step * k):
        if vertical:
            d.rectangle([i, 0, i + k * 2, H], fill=col + (alpha,))
        else:
            d.rectangle([0, i, W, i + k * 2], fill=col + (alpha,))


def _arrow_pair(d, x, y, s, k, down=True):
    """Two chunky 'this side up' arrows (pointing down on an upside-down box) above a bar."""
    sg = 1 if down else -1
    for i in (-1, 1):
        cx = x + i * s * 0.36
        sh = s * 0.11
        d.rectangle([cx - sh, y - sg * s * 0.42, cx + sh, y + sg * s * 0.05], fill=INK + (255,))
        d.polygon([(cx - s * 0.27, y + sg * s * 0.02), (cx + s * 0.27, y + sg * s * 0.02), (cx, y + sg * s * 0.42)],
                  fill=INK + (255,))
    yb = y + sg * s * 0.52
    d.rectangle([x - s * 0.66, min(yb, yb + sg * s * 0.1), x + s * 0.66, max(yb, yb + sg * s * 0.1)],
                fill=INK + (255,))


def _glass_icon(d, x, y, s, k):
    """Fragile icon: a wine glass with a crack (plain shapes, no text)."""
    w = int(max(3, s * 0.07))
    d.rectangle([x - s * 0.5, y - s * 0.62, x + s * 0.5, y + s * 0.62], outline=INK + (255,), width=w)
    # bowl
    d.chord([x - s * 0.3, y - s * 0.62, x + s * 0.3, y + s * 0.08], 0, 180, fill=INK + (255,))
    d.rectangle([x - s * 0.3, y - s * 0.46, x + s * 0.3, y - s * 0.28], fill=INK + (255,))
    d.rectangle([x - s * 0.04, y - s * 0.05, x + s * 0.04, y + s * 0.36], fill=INK + (255,))
    d.rectangle([x - s * 0.22, y + s * 0.34, x + s * 0.22, y + s * 0.44], fill=INK + (255,))
    # crack (light zigzag through the bowl)
    d.line([(x + s * 0.06, y - s * 0.46), (x - s * 0.06, y - s * 0.3), (x + s * 0.08, y - s * 0.18),
            (x - s * 0.02, y - s * 0.04)], fill=KRAFT + (255,), width=max(2, int(s * 0.05)))


def _dent(d, x, y, s, k, ang=0.3):
    """Crease: darker V with a lighter highlight edge."""
    ca, sa = math.cos(ang), math.sin(ang)
    pts = [(-1.0, 0.0), (-0.2, 0.18), (0.3, -0.1), (1.0, 0.12)]
    P = [(x + s * (px * ca - py * sa), y + s * (px * sa + py * ca)) for px, py in pts]
    d.line(P, fill=KRAFT_LO + (255,), width=max(3, int(s * 0.09)), joint='curve')
    d.line([(px + 3 * k, py + 4 * k) for px, py in P], fill=KRAFT_HI + (200,), width=max(2, int(s * 0.05)))
    d.polygon([P[1], P[2], (P[2][0] + s * 0.1, P[2][1] + s * 0.35), (P[1][0], P[1][1] + s * 0.3)],
              fill=KRAFT_LO + (90,))


def _box_face_img(face, crumpled=False):
    """Outer face textures of the box: 'front', 'back', 'side', 'flap_f', 'flap_b', 'inner'."""
    key = ('cbox', face, bool(crumpled))
    im = _TEX.get(key)
    if im is not None:
        return im
    if face in ('front', 'back'):
        N = (352, 336)
        Wu, Hu = BOX_W, BOX_H
    elif face == 'side':
        N = (224, 336)
        Wu, Hu = BOX_D, BOX_H
    elif face in ('flap_f', 'flap_b'):
        N = (352, 112)
        Wu, Hu = BOX_W, BOX_D / 2
    else:
        N = (128, 128)
        Wu, Hu = 1, 1
    base = KRAFT if face != 'inner' else KRAFT_IN
    if face in ('flap_f', 'flap_b'):
        base = KRAFT_HI
    im, d, k = _ss_rgb(N)
    W, H = N[0] * k, N[1] * k
    d.rectangle([0, 0, W, H], fill=base + (255,))
    ppu = W / Wu                    # pixels per world unit
    if face == 'inner':
        _corrugate(d, W, H, k, (40, 26, 16), step=12, alpha=50)
        im = _ss_done(im, N)
        _TEX[key] = im
        return im
    _corrugate(d, W, H, k, KRAFT_LO, step=11, vertical=face not in ('flap_f', 'flap_b'), alpha=60)
    # soft darker border (worn edges)
    bw = int(0.12 * ppu)
    for i in range(6):
        a = int(70 * (1 - i / 6))
        d.rectangle([i * bw / 6, i * bw / 6, W - i * bw / 6, H - i * bw / 6], outline=KRAFT_LO + (a,),
                    width=int(bw / 6) + 1)
    if face in ('front', 'back'):
        # tape tail running down from the top edge (top of the image = top of the box)
        tw = 0.5 * ppu
        d.rectangle([W / 2 - tw / 2, 0, W / 2 + tw / 2, 0.62 * ppu], fill=TAPE + (255,))
        d.rectangle([W / 2 - tw / 2, 0.62 * ppu - 2 * k, W / 2 + tw / 2, 0.62 * ppu + 2 * k], fill=(200, 170, 120, 255))
        d.rectangle([W / 2 - tw / 2 + 4 * k, 0, W / 2 - tw / 2 + 9 * k, 0.6 * ppu], fill=(250, 232, 190, 255))
        # 'this way up' arrows (upside-down box -> pointing down) and the fragile glass, top corners
        if face == 'front':
            _arrow_pair(d, 0.72 * ppu, 0.95 * ppu, 0.8 * ppu, k, down=True)
            _glass_icon(d, W - 0.72 * ppu, 0.95 * ppu, 0.85 * ppu, k)
            _dent(d, W - 0.9 * ppu, H - 1.1 * ppu, 0.5 * ppu, k, ang=-0.5)
            _dent(d, 0.75 * ppu, H * 0.62, 0.38 * ppu, k, ang=0.9)
        else:
            _arrow_pair(d, W - 0.9 * ppu, 0.95 * ppu, 0.95 * ppu, k, down=True)
            # blank shipping label (lines + bars, no text)
            lx, ly = 0.45 * ppu, 1.75 * ppu
            d.rectangle([lx, ly, lx + 1.5 * ppu, ly + 1.0 * ppu], fill=(250, 248, 240, 255))
            for i in range(3):
                d.rectangle([lx + 0.12 * ppu, ly + (0.14 + 0.16 * i) * ppu, lx + (0.9 - 0.2 * i) * ppu,
                             ly + (0.22 + 0.16 * i) * ppu], fill=(150, 150, 160, 255))
            for i in range(14):
                bx = lx + (0.14 + 0.085 * i) * ppu
                d.rectangle([bx, ly + 0.66 * ppu, bx + (0.03 if i % 3 else 0.05) * ppu, ly + 0.9 * ppu],
                            fill=(40, 40, 48, 255))
            _dent(d, W * 0.62, H * 0.7, 0.55 * ppu, k, ang=0.2)
    elif face == 'side':
        # hand-hold slot (dark), label patch, dent
        sx, sy = W / 2, 0.75 * ppu
        d.rounded_rectangle([sx - 0.45 * ppu, sy - 0.13 * ppu, sx + 0.45 * ppu, sy + 0.13 * ppu], int(0.13 * ppu),
                            fill=(46, 30, 18, 255))
        d.rounded_rectangle([sx - 0.45 * ppu, sy - 0.13 * ppu, sx + 0.45 * ppu, sy - 0.07 * ppu], int(0.06 * ppu),
                            fill=(26, 16, 10, 255))
        d.arc([sx - 0.45 * ppu, sy - 0.18 * ppu, sx + 0.45 * ppu, sy + 0.2 * ppu], 20, 160,
              fill=KRAFT_LO + (255,), width=3 * k)
        _arrow_pair(d, W / 2, 1.9 * ppu, 0.8 * ppu, k, down=True)
        _dent(d, W * 0.35, H * 0.78, 0.45 * ppu, k, ang=-0.3)
    else:   # top flaps: tape along the meeting edge (flap_f: image top edge = seam; flap_b: image bottom = seam)
        tw = 0.26 * ppu
        y0, y1 = (0, tw) if face == 'flap_f' else (H - tw, H)
        d.rectangle([0, y0, W, y1], fill=TAPE + (255,))
        d.rectangle([0, y0 + (tw - 4 * k if face == 'flap_f' else 0), W, y0 + (tw if face == 'flap_f' else 4 * k)],
                    fill=(200, 170, 120, 255))
        d.rectangle([0, (y0 + 5 * k) if face == 'flap_f' else y0 + 9 * k, W,
                     (y0 + 10 * k) if face == 'flap_f' else y0 + 14 * k], fill=(250, 232, 190, 255))
        # tape tails folding over the front/back edges
        d.rectangle([W / 2 - 0.25 * ppu, 0 if face == 'flap_b' else H - 0.22 * ppu, W / 2 + 0.25 * ppu,
                     0.22 * ppu if face == 'flap_b' else H], fill=TAPE + (255,))
        if face == 'flap_f':
            _dent(d, W * 0.25, H * 0.55, 0.35 * ppu, k, ang=0.1)
    if crumpled:
        for (x, y, s, a) in ((0.3, 0.4, 0.7, 0.6), (0.7, 0.3, 0.6, -0.8), (0.55, 0.75, 0.8, 0.2), (0.2, 0.8, 0.5, -0.4)):
            _dent(d, W * x, H * y, s * ppu, k, ang=a)
    im = _ss_done(im, N)
    _TEX[key] = im
    return im


def _q(x, n):
    return round(float(x) * n) / n


def _hole_img(side, eyes, blink):
    """Jagged dark eye-hole decal (+ a white comic eye peeking out). side -1 left hole, +1 right hole."""
    if eyes is None:
        dx = dy = None
        key = ('cbox_hole', side, None)
    else:
        dx, dy = _clamp(_q(eyes[0], 8), -1, 1), _clamp(_q(eyes[1], 8), -1, 1)
        blink = _clamp(_q(blink, 10))
        key = ('cbox_hole', side, dx, dy, blink)
    im = _TEX.get(key)
    if im is not None:
        return im, key
    N = (128, 104)
    im, d, k = _ss(N)
    W, H = N[0] * k, N[1] * k
    cx, cy = W / 2, H / 2
    # jagged hole outline (hand-cut with scissors): fixed irregular zigzag, different per side
    rng = random.Random(41 if side < 0 else 43)
    pts = []
    n = 14
    for i in range(n):
        a = 2 * math.pi * (i + rng.uniform(-0.2, 0.2)) / n
        r = 1.0 + (0.14 if i % 2 else -0.14) + rng.uniform(-0.07, 0.07)
        pts.append((cx + math.cos(a) * W * 0.42 * r, cy + math.sin(a) * H * 0.4 * r))
    # torn lighter rim (raw corrugated edge) then the dark hole, darkest at the centre
    rim = [(cx + (px - cx) * 1.1, cy + (py - cy) * 1.12) for px, py in pts]
    d.polygon(rim, fill=KRAFT_EDGE + (255,))
    d.polygon(pts, fill=(22, 14, 10, 255))
    inner = [(cx + (px - cx) * 0.8, cy + (py - cy) * 0.78) for px, py in pts]
    d.polygon(inner, fill=(8, 5, 4, 255))
    if dx is not None:
        ew, eh = W * 0.19, H * 0.2
        ex, ey = cx + dx * W * 0.1, cy - dy * H * 0.08
        op = 1.0 - blink
        if op > 0.06:
            e = Image.new('RGBA', im.size, (0, 0, 0, 0))
            de = ImageDraw.Draw(e)
            de.ellipse([ex - ew, ey - eh * op, ex + ew, ey + eh * op], fill=(255, 255, 255, 255))
            pr = ew * 0.55
            px, py = ex + dx * ew * 0.42, ey - dy * eh * 0.4
            de.ellipse([px - pr, py - pr * 1.08, px + pr, py + pr * 1.08], fill=(20, 16, 24, 255))
            de.ellipse([px - pr * 0.62 + pr * 0.1, py - pr * 0.75, px - pr * 0.1 + pr * 0.1, py - pr * 0.22],
                       fill=(255, 255, 255, 255))
            # keep the pupil inside the white
            m = Image.new('L', im.size, 0)
            ImageDraw.Draw(m).ellipse([ex - ew, ey - eh * op, ex + ew, ey + eh * op], fill=255)
            e.putalpha(Image.fromarray(np.minimum(np.asarray(e.split()[3]), np.asarray(m))))
            im.alpha_composite(e)
        else:
            d.line([(ex - ew, ey), (ex + ew, ey)], fill=(230, 230, 230, 255), width=4 * k)
    im = _ss_done(im, N)
    _TEX[key] = im
    return im, key


def _wall(B, size, Ml, outer_img, outer_key, inner=True):
    """Thin box wall; its +Z face is the outside (textured), -Z face the dark inside, edges raw cardboard."""
    tex = {'front': outer_img}
    if inner:
        tex['back'] = _box_face_img('inner')
    return B._add({'kind': 'box', 'size': tuple(float(s) for s in size), 'color': KRAFT_EDGE, 'bevel': False,
                   'tex': tex, 'tex_key': outer_key, 'm': B.M @ Ml})


def _cbox(B, t, kw):
    W, H, D, T = BOX_W, BOX_H, BOX_D, BOX_T
    c = _clamp(float(kw.get('crumple', 0.0)))
    fl = _clamp(float(kw.get('flaps', 0.0)))
    cr = c > 0.3
    S = B.sub(_crumple_m(c))
    fimg, bimg, simg = _box_face_img('front', cr), _box_face_img('back', cr), _box_face_img('side', cr)
    bow = 5.0 * c
    _wall(S, (W, H, T), trans(0, H / 2, D / 2 - T / 2) @ rot_x(-bow), fimg, ('cbox_front', cr))
    _wall(S, (W, H, T), trans(0, H / 2, -D / 2 + T / 2) @ rot_y(180) @ rot_x(bow * 0.6), bimg, ('cbox_back', cr))
    for sx in (-1, 1):
        _wall(S, (D - 2 * T, H, T), trans(sx * (W / 2 - T / 2), H / 2, 0) @ rot_y(90 * sx) @ rot_x(bow * 0.8 * sx),
              simg, ('cbox_side', cr))
    # darker chunky vertical corner edges + bottom rim lip (raw cut edge)
    for sx in (-1, 1):
        for sz in (-1, 1):
            S.box((0.16, H - 0.02, 0.16), (sx * (W / 2 - 0.05), H / 2, sz * (D / 2 - 0.05)), KRAFT_LO, bevel=True)
    # top: two flaps hinged at the front and back top edges, meeting in the middle (taped seam)
    ang = 125.0 * fl - 4.0 * c
    for sz, face in ((1, 'flap_f'), (-1, 'flap_b')):
        a = ang * (1.0 if sz > 0 else 0.92)
        Mh = trans(0, H - T / 2, sz * (D / 2)) @ rot_x(sz * a) @ trans(0, 0, -sz * D / 4)
        img = _box_face_img(face, cr)
        S._add({'kind': 'box', 'size': (W, T, D / 2), 'color': KRAFT_EDGE, 'bevel': False,
                'tex': {'top': img, 'bottom': _box_face_img('inner')}, 'tex_key': ('cbox_' + face, cr),
                'm': S.M @ Mh})
    for sz in (-1, 1):       # top edges along X
        S.box((W - 0.02, 0.16, 0.16), (0, H - 0.05, sz * (D / 2 - 0.05)), KRAFT_LO, bevel=True)
    for sx in (-1, 1):       # top edges along Z
        S.box((0.16, 0.16, D - 0.02), (sx * (W / 2 - 0.05), H - 0.05, 0), KRAFT_LO, bevel=True)
    if fl > 0.02:
        # short side flaps lift a little too, and the dark inside shows
        for sx in (-1, 1):
            Mh = trans(sx * (W / 2 - T / 2), H - T / 2, 0) @ rot_z(-sx * 70 * fl) @ trans(-sx * 0.45, 0, 0)
            S.box((0.9, T * 0.9, D - 0.3), (0, 0, 0), KRAFT_HI, bevel=False).update({'m': S.M @ Mh})
        S.box((W - 2 * T - 0.02, 0.02, D - 2 * T - 0.02), (0, H - T - 0.02, 0), KRAFT_IN, bevel=False)
    # eye holes on the front (decals: jagged dark hole, optional peeking eyes)
    eyes = kw.get('eyes', None)
    blink = float(kw.get('blink', 0.0))
    hw, hh = 0.86, 0.7
    for side in (-1, 1):
        img, key = _hole_img(side, eyes, blink)
        Ml = trans(0, H / 2, D / 2) @ rot_x(-bow) @ trans(side * BOX_HOLE_X, BOX_HOLE_Y - H / 2, 0.004)
        S._add({'kind': 'quad', 'size': (hw, hh), 'img': img, 'tex_key': key, 'decal': True, 'cast': False,
                'm': S.M @ Ml}, emit=0.12)


# ---- clipboard
CLIP_W, CLIP_H, CLIP_D = 1.0, 1.36, 0.07


def _clip_paper_img():
    key = ('clip_paper',)
    im = _TEX.get(key)
    if im is not None:
        return im
    N = (160, 200)
    im, d, k = _ss_rgb(N)
    W, H = N[0] * k, N[1] * k
    d.rectangle([0, 0, W, H], fill=(252, 252, 246, 255))
    d.rectangle([0, 34 * k, W, 40 * k], fill=(120, 170, 230, 255))
    d.rounded_rectangle([14 * k, 12 * k, 90 * k, 24 * k], 5 * k, fill=(60, 70, 100, 255))   # heading bar
    for i in range(7):
        y = (54 + 20 * i) * k
        d.rectangle([16 * k, y, 30 * k, y + 13 * k], outline=(90, 100, 120, 255), width=2 * k)   # checkbox
        if i in (0, 1, 2, 4):
            d.line([(17 * k, y + 6 * k), (22 * k, y + 12 * k), (34 * k, y - 4 * k)], fill=(225, 50, 60, 255),
                   width=3 * k)
        d.rounded_rectangle([38 * k, y + 3 * k, (38 + 60 + (i * 37) % 50) * k, y + 10 * k], 3 * k,
                            fill=(150, 156, 172, 255))
    im = _ss_done(im, N)
    _TEX[key] = im
    return im


def _clipboard(B, t, kw):
    W, H, D = CLIP_W, CLIP_H, CLIP_D
    board = tuple(kw.get('color', (176, 120, 62)))
    S = B.sub(trans(0, H / 2, 0))
    _rrect(S, W, H, D, 0.0, board, 0.1)
    _rrect(S, W + 0.02, H + 0.02, D * 0.4, 0.0, _lerp(board, (60, 30, 10), 0.3), 0.11)
    S.box((W - 0.14, H - 0.24, 0.02), (0, -0.07, D / 2 + 0.01), (240, 240, 232), bevel=False)   # paper stack edge
    S._add({'kind': 'quad', 'size': (W - 0.16, H - 0.26), 'img': _clip_paper_img(), 'tex_key': ('clip_paper',),
            'cast': False, 'm': S.M @ trans(0, -0.07, D / 2 + 0.022) @ rot_z(-1.5)})
    met, met_hi, met_lo = (196, 202, 214), (236, 240, 248), (130, 136, 150)
    y = H / 2 - 0.12
    S.box((0.5, 0.2, 0.06), (0, y, D / 2 + 0.04), met_lo)
    S.box((0.42, 0.26, 0.1), (0, y - 0.02, D / 2 + 0.08), met, rot=(0, -10, 0))
    S.cyl(0.07, 0.46, (0, y + 0.08, D / 2 + 0.1), met_hi, rot=(0, 0, 90), seg=12)
    S.box((0.2, 0.08, 0.04), (0, y + 0.16, D / 2 + 0.07), met_hi)
    for sx in (-1, 1):
        S.sph(0.035, (sx * 0.19, y - 0.06, D / 2 + 0.08), met_lo)
    S.cyl(0.045, 0.04, (0, H / 2 - 0.05, 0), (40, 26, 16), rot=(0, 90, 0), seg=10)    # hang hole


# ---- bird
BIRD_Y = (255, 212, 40)
BIRD_Y_HI = (255, 236, 120)
BIRD_Y_LO = (232, 166, 20)
BIRD_ORANGE = (255, 128, 30)


def _bird(B, t, kw):
    flap = kw.get('flap', None)
    perched = bool(kw.get('perched', flap is None))
    hop = _clamp(float(kw.get('hop', 0.0)))
    look = float(kw.get('look', 0.0))
    tilt = float(kw.get('tilt', 0.0))
    col = tuple(kw.get('color', BIRD_Y))
    hi = _lerp(col, (255, 255, 255), 0.35)
    lo = _lerp(col, (200, 100, 0), 0.25)
    hy = 0.3 * math.sin(math.pi * hop)
    sq = 1.0 - 0.12 * math.sin(math.pi * hop * 2) if hop > 0 else 1.0
    flying = flap is not None
    leg = 0.1 if not flying else 0.05
    # legs + feet (or tucked in flight)
    for sx in (-1, 1):
        if not flying:
            B.box((0.03, leg + 0.04, 0.03), (sx * 0.06, leg / 2 + hy, 0.0), BIRD_ORANGE, bevel=False)
            B.box((0.06, 0.025, 0.12), (sx * 0.06, 0.012 + hy, 0.03), BIRD_ORANGE, bevel=False)
        else:
            B.box((0.03, 0.05, 0.08), (sx * 0.05, 0.08, -0.06), BIRD_ORANGE, rot=(0, -40, 0), bevel=False)
    S = B.sub(trans(0, leg + hy, 0) @ scale_m(1.0, sq, 1.0) @ rot_x(-8 if not flying else 6))
    # body: chunky rounded block + belly
    S.box((0.3, 0.27, 0.36), (0, 0.15, 0), col)
    S.box((0.24, 0.16, 0.2), (0, 0.1, 0.1), hi)
    # tail: two fanned slats angled up at the back
    for sx in (-1, 1):
        S.box((0.08, 0.03, 0.26), (sx * 0.035, 0.25, -0.27), lo, rot=(sx * 12, -30, 0), bevel=False)
    # head (look = yaw, tilt = roll)
    Hd = S.sub(trans(0, 0.3, 0.1) @ rot_y(look) @ rot_z(tilt))
    Hd.box((0.25, 0.23, 0.23), (0, 0.1, 0.03), col)
    Hd.box((0.12, 0.04, 0.07), (0, 0.24, -0.0), lo, rot=(0, -20, 0), bevel=False)      # tuft
    Hd._add({'kind': 'cone', 'radius': 0.055, 'height': 0.15, 'segments': 4, 'color': BIRD_ORANGE,   # pointy beak
             'm': Hd.M @ trans(0, 0.085, 0.2) @ rot_x(90) @ rot_y(45) @ scale_m(1.0, 1.0, 0.75)})
    for sx in (-1, 1):
        Hd.sph(0.04, (sx * 0.085, 0.13, 0.14), (24, 20, 28), sc=(1, 1.15, 0.6))
        Hd.sph(0.013, (sx * 0.085 + 0.012, 0.148, 0.165), (255, 255, 255), unlit=True)
        Hd.sph(0.028, (sx * 0.12, 0.06, 0.1), (255, 140, 120), sc=(0.5, 1, 1))       # cheek blush
    # wings
    if flying:
        a = -15.0 + 70.0 * math.sin(2 * math.pi * float(flap))
    else:
        a = 0.0
    for sx in (-1, 1):
        W_ = S.sub(trans(sx * 0.15, 0.24, 0.0) @ rot_z(sx * a))
        if flying:
            W_.box((0.26, 0.035, 0.2), (sx * 0.13, 0, 0), lo, bevel=False)
            W_.box((0.1, 0.036, 0.13), (sx * 0.25, 0, -0.04), _lerp(lo, (180, 90, 0), 0.25), bevel=False)
        else:
            W_.box((0.04, 0.16, 0.26), (sx * 0.01, -0.07, -0.03), lo, rot=(0, 10, 0), bevel=False)


def arm_perch(hand_m, along=0.6):
    """World xyz on the upward-facing surface of an avatar's arm block, for standing a 'bird' on it.
    hand_m = avatar.hand_matrix(...). along = distance from the fist centre toward the shoulder (0 .. 1.5);
    ignored when the fist's end face is the top (arm pointing up)."""
    H = np.asarray(hand_m, float)
    up = _v((0, 1, 0))
    cands = [((1, 0, 0), 0.5), ((-1, 0, 0), 0.5), ((0, 0, 1), 0.5), ((0, 0, -1), 0.5), ((0, -1, 0), 0.5)]
    best = max(cands, key=lambda c: float(np.dot(H[:3, :3] @ _v(c[0]), up)))
    n = _v(best[0])
    p = n * best[1]
    if n[1] == 0:
        p = p + _v((0, float(along), 0))
    return tuple(float(x) for x in _xf(H, p))


# ---- party horn (blower) and party hat
PARTY_COLS = [(255, 80, 140), (255, 214, 50), (60, 196, 240), (110, 214, 100), (180, 110, 250), (255, 140, 40)]


def _party_horn(B, t, kw):
    """Origin = mouthpiece tip (at the lips); the horn points along +Z. kw blow=0..1 unrolls the paper tongue."""
    blow = _clamp(float(kw.get('blow', 0.0)))
    c1 = tuple(kw.get('color', (255, 80, 140)))
    c2 = tuple(kw.get('color2', (255, 230, 90)))
    B.cyl(0.07, 0.14, (0, 0, 0.07), (250, 250, 250), rot=(0, 90, 0), seg=12)          # mouthpiece
    n = 6
    for i in range(n):
        r = 0.07 + 0.012 * i
        B.cyl(r, 0.1, (0, 0, 0.18 + 0.1 * i), c1 if i % 2 == 0 else c2, rot=(0, 90, 0), seg=14)
    z0 = 0.18 + 0.1 * n - 0.05
    # paper tongue: segments, curled tight when blow=0, straight when blow=1
    L = 1.6
    m = 18
    seg = L / m
    curl = (1 - blow) * 3.2 * math.pi       # total turn angle
    p = _v((0, 0, z0))
    ang = 0.0
    for i in range(m):
        k = i / m
        dang = curl / m * (0.4 + 1.2 * k)  # tighter toward the tip
        q = p + _v((0, -math.sin(ang), math.cos(ang))) * seg
        mid = (p + q) / 2
        Ml = trans(*mid) @ rot_x(math.degrees(ang))
        B.boxm((0.26 - 0.04 * k, 0.03, seg * 1.12), Ml, c1 if (i // 2) % 2 == 0 else c2, bevel=False)
        p = q
        ang += dang
    if blow > 0.6:   # fringe at the tip
        for j in range(3):
            B.boxm((0.05, 0.02, 0.2), trans(*p) @ rot_x(math.degrees(ang)) @ rot_y(-20 + 20 * j) @ trans(0, 0, 0.1),
                   PARTY_COLS[(j + 2) % 6], bevel=False)


def _party_hat(B, t, kw):
    """Cone hat, origin = centre of the brim (sit it on the head top). kw color, tilt."""
    c1 = tuple(kw.get('color', (60, 196, 240)))
    tilt = float(kw.get('tilt', 0.0))
    Hh, R = 1.4, 0.6
    S = B.sub(rot_z(tilt))
    S._add({'kind': 'cone', 'radius': R, 'height': Hh, 'segments': 20, 'color': c1, 'm': S.M @ trans(0, Hh / 2, 0)})
    # stripes: rings of small boxes hugging the cone (spiral feel)
    for j, f in enumerate((0.18, 0.42, 0.66)):
        y = Hh * f
        r = R * (1 - f) + 0.012
        n = max(6, int(18 * (1 - f)))
        col = PARTY_COLS[(j * 2 + 1) % 6]
        for i in range(n):
            a = 2 * math.pi * i / n
            S.boxm((2 * math.pi * r / n * 1.1, 0.1, 0.03),
                   rot_y(-math.degrees(a) + 90) @ trans(0, y, r) @ rot_x(-math.degrees(math.atan2(R, Hh))), col,
                   bevel=False)
    # polka dots between stripes
    for j, f in enumerate((0.3, 0.54)):
        r = R * (1 - f) + 0.01
        for i in range(6):
            a = 2 * math.pi * (i + 0.5 * j) / 6
            S.sph(0.045, (r * math.cos(a), Hh * f, r * math.sin(a)), (255, 255, 255), sc=(1, 1, 0.5),
                  rot=(-math.degrees(a) + 90, 0, 0))
    # fluffy fringe brim + pom-pom
    for i in range(14):
        a = 2 * math.pi * i / 14
        S.sph(0.06, ((R + 0.01) * math.cos(a), 0.03, (R + 0.01) * math.sin(a)), PARTY_COLS[i % 6])
    S.sph(0.12, (0, Hh + 0.06, 0), (255, 214, 50))          # fluffy pom-pom
    for i in range(5):
        a = 2 * math.pi * i / 5
        S.sph(0.075, (0.08 * math.cos(a), Hh + 0.08 + 0.03 * (i % 2), 0.08 * math.sin(a)), (255, 236, 120))


def _head_m(style, pose):
    """Rigid 4x4 of an avatar's head: origin = head centre, +Y up through the head, +Z = where the face looks.
    Second value = the head's world scale."""
    import avatar as _A
    try:
        st, p = _A._resolve(style, pose)
        M = _A._root(p) @ _A._upper(p) @ _A._head_local(p)
        s = float(np.linalg.norm(M[:3, 1]))
        return _A._rigid(M), s
    except Exception:       # fallback: points + body yaw only
        top = _v(_A.head_top(style, pose))
        hc = _v(_A.head_center(style, pose))
        yaw = math.radians(float((pose or {}).get('yaw', 0.0)) + float((pose or {}).get('head_yaw', 0.0)))
        return _frame_y(hc, top - hc, ref=(math.sin(yaw), 0, math.cos(yaw))), 1.0


def on_head(style, pose, sink=0.28):
    """4x4 at the top of an avatar's head (hair top - sink), +Y = head up, +Z = facing. For 'party_hat'."""
    import avatar as _A
    M, s = _head_m(style, pose)
    top = _v(_A.head_top(style, pose))
    return trans(*(top - M[:3, 1] * sink * s)) @ _rot_only(M) @ scale_m(s)


def at_mouth(style, pose):
    """4x4 at the front of the mouth (on the face surface), +Z pointing out of the mouth, +Y head up.
    For 'party_horn' (origin = mouthpiece tip): prop('party_horn', m=at_mouth(st, pose), blow=k).
    A right fist meets the horn tube with arm_r ~ (102, -46) (left: arm_l ~ (102, -46))."""
    M, s = _head_m(style, pose)
    return M @ scale_m(s) @ trans(0, -0.3, 0.6)


def _rot_only(M):
    R = np.eye(4)
    R[:3, :3] = np.asarray(M, float)[:3, :3]
    return R


# ---- confetti fx
CONFETTI_COLS = ((255, 76, 140), (255, 210, 40), (50, 190, 245), (100, 214, 90), (170, 100, 250),
                 (255, 140, 40), (250, 250, 250))


def confetti(pos, t, n=40, seed=1, spread=3.0, colors=None, floor=None, size=1.0):
    """Deterministic paper-confetti burst at pos; t = seconds since the burst.
    Pieces shoot up and out, tumble, then flutter down (gravity + strong air drag, side sway).
    Each piece i has its own RNG seeded from (seed, i) with a fixed number of draws: identity never changes.
    floor: optional ground y (pieces come to rest flat on it). size scales the paper pieces."""
    t = float(t)
    if t < 0:
        return []
    cols = list(colors) if colors else list(CONFETTI_COLS)
    p0 = _v(pos)
    g = 9.0
    out = []
    if t < 0.18:     # pop flash
        k = 1 - t / 0.18
        out.append(_bb(p0, spread * 0.7 * (0.6 + 0.4 * (1 - k)), _radial('glow', (255, 240, 200)), ('fx_glow', (255, 240, 200)),
                       alpha=0.8 * k))
    for i in range(int(n)):
        rng = np.random.default_rng([int(seed) & 0xFFFFFFFF, i, 7919])
        r = rng.random(16)               # all draws, unconditional
        az = 2 * math.pi * r[0]
        el = math.radians(35 + 50 * r[1])
        kd = 3.4 + 1.8 * r[2]            # drag (1/s): terminal fall speed g/kd ~ 1.7 .. 2.6 u/s (paper)
        sp = spread * kd * (0.75 + 0.6 * r[3])
        v0 = _v((math.cos(el) * math.cos(az) * 1.3, math.sin(el) * 1.2, math.cos(el) * math.sin(az) * 1.3)) * sp
        ci = int(r[4] * len(cols)) % len(cols)
        strip = r[5] < 0.18
        w = (0.1 if strip else 0.24 + 0.1 * r[6]) * size
        h = (0.6 if strip else 0.16 + 0.06 * r[7]) * size
        spin = _v((r[8] - 0.5, r[9] - 0.5, r[10] - 0.5)) * 1400 + _v((0, 0, 200 * (1 if r[11] > 0.5 else -1)))
        ph = 2 * math.pi * r[12]
        sw = (0.35 + 0.45 * r[13]) * spread / 3.0
        fw = 3.0 + 2.5 * r[14]
        rot0 = _v((r[15], r[0] * 0.7 + r[3] * 0.3, r[6])) * 360
        e = 1 - math.exp(-kd * t)
        x = v0[0] / kd * e
        z = v0[2] / kd * e
        y = (v0[1] + g / kd) / kd * e - g / kd * t
        settle = 1 - math.exp(-1.2 * t)        # sway grows once the burst has slowed
        x += sw * settle * math.sin(fw * t + ph)
        z += sw * settle * math.cos(fw * 0.8 * t + ph * 1.3)
        q = p0 + _v((x, y, z))
        ang = rot0 + spin * (1 - math.exp(-1.5 * t)) / 1.5 + _v((90, 40, 60)) * t * (0.5 + r[13])
        if floor is not None and q[1] <= floor + 0.012:
            q[1] = floor + 0.012
            ang = _v((ang[0], 0.0, 0.0))
            rotv = (float(ang[0]), 90.0, 0.0)
        else:
            rotv = (float(ang[0]), float(ang[1]), float(ang[2]))
        out.append({'kind': 'box', 'size': (w, h, 0.012), 'color': cols[ci], 'bevel': False, 'cast': False,
                    'emit': 0.15, 'm': mat_trs(tuple(q), rotv)})
    return out


# ---- holding helpers (world-oriented grips)
def euler_of(R):
    """(yaw, pitch, roll) degrees of a rotation (3x3 or 4x4) in the engine order Ry @ Rx @ Rz."""
    R = np.asarray(R, float)[:3, :3]
    b = math.asin(_clamp(-R[1, 2], -1.0, 1.0))
    a = math.atan2(R[0, 2], R[2, 2])
    c = math.atan2(R[1, 0], R[1, 1])
    return (math.degrees(a), math.degrees(b), math.degrees(c))


def held_m(hand_m, rot=(0, 0, 0), offset=(0, 0, 0)):
    """4x4 placing a prop at the fist with a WORLD orientation rot=(yaw,pitch,roll); offset in that rotated
    frame. Use as prop(name, m=held_m(A.hand_matrix(st, pose, side), ...)) when the hand-relative rot of
    prop_r/prop_l is awkward (props that must stay upright or face the camera whatever the arm does)."""
    p = np.asarray(hand_m, float)[:3, 3]
    return trans(*p) @ mat_trs((0, 0, 0), rot) @ trans(*offset)


def hand_rot(hand_m, rot=(0, 0, 0)):
    """The prop_r/prop_l 'rot' that gives a held prop the WORLD orientation rot=(yaw,pitch,roll) for this
    hand matrix (recompute per pose: the spec is relative to the fist)."""
    H = np.asarray(hand_m, float)[:3, :3]
    Rw = mat_trs((0, 0, 0), rot)[:3, :3]
    return euler_of(H.T @ Rw)


_BUILDERS = {
    'cash': _cash, 'coin': _coin, 'penny': _penny, 'nugget': _nugget, 'diamond': _diamond, 'chest': _chest,
    'vault': _vault, 'shovel': _shovel, 'bucket': _bucket,
    'rock': lambda B, t, kw: _rock(B, t, kw, 1.0, kw.get('tone', 0)),
    'pebble': lambda B, t, kw: _rock(B, t, kw, 0.44, kw.get('tone', 1)),
    'gravel': _gravel, 'sandwich': _sandwich, 'sandwich_bag': _sandwich_bag, 'toothbrush': _toothbrush,
    'drone': _drone, 'crown': _crown, 'teacup': _teacup, 'mailbox_anchor': _mailbox_anchor, 'slipper': _slipper,
    'iron_boot': _boot('iron'), 'gold_boot': _boot('gold'), 'strap': _strap_local, 'scale_pad': _scale_pad,
    'nest': _nest,
    'phone': _phone, 'box': _cbox, 'clipboard': _clipboard, 'bird': _bird, 'party_horn': _party_horn,
    'party_hat': _party_hat,
}
assert set(_BUILDERS) == set(PROP_NAMES)


def prop(name, m=None, pos=None, rot=(0, 0, 0), scale=1.0, t=0.0, **kw):
    """Items for prop `name` placed by 4x4 m or pos/rot(yaw,pitch,roll), scaled. See module docstring."""
    if name not in _BUILDERS:
        raise ValueError('unknown prop %r (have %s)' % (name, ', '.join(PROP_NAMES)))
    B = _B(_place(m, pos, rot, scale))
    _BUILDERS[name](B, float(t), kw)
    return B.items


# ----------------------------------------------------------------- ropes / chains / straps
def _curve(a, b, sag, n):
    a, b = _v(a), _v(b)
    pts = []
    for i in range(n + 1):
        s = i / n
        p = a + (b - a) * s
        p[1] -= sag * 4 * s * (1 - s)
        pts.append(p)
    return pts


def _tube(pts, r, colors, joints=True, **extra):
    """Cylinders between successive points (+ joint spheres), colours cycling."""
    out = []
    for i in range(len(pts) - 1):
        p, q = _v(pts[i]), _v(pts[i + 1])
        d = q - p
        L = np.linalg.norm(d)
        if L < 1e-6:
            continue
        col = tuple(colors[i % len(colors)])
        it = {'kind': 'cyl', 'radius': r, 'height': L * 1.02, 'segments': 10, 'color': col,
              'm': _frame_y((p + q) / 2, d)}
        it.update(extra)
        out.append(it)
        if joints and 0 < i:
            j = {'kind': 'sphere', 'radius': r, 'color': col, 'm': trans(*p)}
            j.update(extra)
            out.append(j)
    return out


def rope(a, b, sag=0.0, color=(196, 160, 110), thick=0.12, segments=8, floor=None):
    """Chunky rope from a to b. sag = midpoint droop (world units). thick = radius. Twisted two-tone bands.
    floor: optional ground height; slack rope lies on it instead of sinking through."""
    a, b = _v(a), _v(b)
    L = np.linalg.norm(b - a)
    n = max(int(segments), 2)
    if sag > 1e-3:
        n = max(n, 12)
    pts = _curve(a, b, sag, n)
    if floor is not None:
        for p in pts:
            p[1] = max(p[1], floor + thick)
    lo = _lerp(color, (60, 40, 20), 0.28)
    hi = _lerp(color, (255, 255, 255), 0.12)
    items = []
    # fine bands: split each segment into short pieces alternating tone (reads as twisted)
    fine = []
    for i in range(len(pts) - 1):
        seg_len = np.linalg.norm(pts[i + 1] - pts[i])
        k = max(1, int(seg_len / (thick * 2.4)))
        for j in range(k):
            fine.append(pts[i] + (pts[i + 1] - pts[i]) * (j / k))
    fine.append(pts[-1])
    items.extend(_tube(fine, thick, [color, lo, hi, lo], joints=False))
    for p in pts[1:-1]:
        items.append({'kind': 'sphere', 'radius': thick * 1.0, 'color': color, 'm': trans(*p)})
    # knotted ends
    for p in (a, b):
        items.append({'kind': 'sphere', 'radius': thick * 1.55, 'color': lo, 'm': trans(*p)})
    return items


def chain(a, b, sag=0.0, gold=True, link=0.5, floor=None):
    """Chunky chain of alternating oval links between a and b."""
    a, b = _v(a), _v(b)
    if gold:
        cols, e = (GOLD, GOLD_HI), 0.2
    else:
        cols, e = (IRON, IRON_HI), 0.0
    total = np.linalg.norm(b - a) + sag * 1.3
    nseg = 40
    pts = _curve(a, b, sag, nseg)
    if floor is not None:
        for p in pts:
            p[1] = max(p[1], floor + link * 0.35)
    # arc-length param
    cum = [0.0]
    for i in range(nseg):
        cum.append(cum[-1] + np.linalg.norm(pts[i + 1] - pts[i]))
    tot = cum[-1]
    nl = max(1, int(round(tot / link)))
    step = tot / nl
    items = []
    th = link * 0.17          # bar thickness
    Lw = link * 0.62          # link width
    Ll = link * 1.35          # link length (overlaps neighbours)

    def at(s):
        for i in range(nseg):
            if cum[i + 1] >= s:
                u = (s - cum[i]) / max(cum[i + 1] - cum[i], 1e-9)
                return pts[i] + (pts[i + 1] - pts[i]) * u, pts[i + 1] - pts[i]
        return pts[-1], pts[-1] - pts[-2]

    for k in range(nl):
        p, d = at((k + 0.5) * step)
        F = _frame_y(p, d)
        if k % 2:
            F = F @ rot_y(90)
        col = cols[k % 2]
        for sx in (-1, 1):
            items.append({'kind': 'box', 'size': (th, Ll - th, th), 'color': col, 'bevel': True, 'emit': e,
                          'm': F @ trans(sx * (Lw - th) / 2, 0, 0)})
        for sy in (-1, 1):
            items.append({'kind': 'box', 'size': (Lw, th, th), 'color': col, 'bevel': True, 'emit': e,
                          'm': F @ trans(0, sy * (Ll - th) / 2, 0)})
    return items


def strap(a, b, broken=False, width=0.42, gap=0.5, ref=None):
    """Thick gold strap from a to b (flat, faces ref or +Z). broken=True: two frayed halves with a gap."""
    a, b = _v(a), _v(b)
    d = b - a
    L = np.linalg.norm(d)
    F = _frame_y(a, d, ref=ref if ref is not None else (0, 0, 1))
    B = _B(F, emit=GOLD_EMIT)
    th = 0.16
    if not broken:
        B.box((width, L, th), (0, L / 2, 0), GOLD)
        B.box((width * 0.55, L - 0.1, th + 0.02), (0, L / 2, 0), GOLD_HI, bevel=False)
        B.box((width + 0.14, 0.3, th + 0.1), (0, L * 0.5, 0), GOLD_LO)      # buckle
        B.box((width - 0.06, 0.14, th + 0.14), (0, L * 0.5, 0), GOLD_DEEP)
        for y in (0.15, L - 0.15):
            _rivet(B, (0, y, th / 2 + 0.01), r=0.06, col=GOLD_PALE)
    else:
        h = max(0.05, (L - gap) / 2)
        for (y0, y1, sgn) in ((0.0, h, 1), (L - h, L, -1)):
            B.box((width, y1 - y0, th), (0, (y0 + y1) / 2, 0), GOLD)
            B.box((width * 0.55, y1 - y0 - 0.06, th + 0.02), (0, (y0 + y1) / 2, 0), GOLD_HI, bevel=False)
            edge = y1 if sgn > 0 else y0
            for k in range(4):         # frayed fibres
                x = -width / 2 + width * (k + 0.5) / 4
                ln = 0.1 + 0.1 * ((k * 7) % 3)
                B.box((width / 5, ln, th * 0.7), (x, edge + sgn * ln / 2, 0), GOLD_PALE,
                      rot=(0, 0, (k - 1.5) * 12 * sgn), bevel=False)
    return B.items


# ----------------------------------------------------------------- 3D fx
def glow(pos, radius, color, strength=1.0, blend='fx'):
    """Soft light sprite of the given radius (blend='add' for additive)."""
    col = tuple(int(c) for c in color)
    return _bb(pos, 2 * radius, _radial('glow', col), ('fx_glow', col), alpha=strength, emit=1.0, blend=blend)


def sparkle(pos, size, t, color=(255, 250, 210)):
    """Four-point twinkle that pops in and out (period 0.9 s) while slowly turning."""
    col = tuple(int(c) for c in color)
    ph = (t / 0.9) % 1.0
    k = math.sin(math.pi * ph) ** 1.5
    if k < 0.03:
        return []
    return [_bb(pos, size * (0.35 + 0.65 * k), _radial('sparkle', col), ('fx_sparkle', col),
                roll=30.0 * t + 15, alpha=min(1.0, 0.3 + k), blend='add')]


def puff(pos, size, t, color=(236, 226, 206)):
    """Dust/smoke puff: t = seconds since spawn. Expands and fades out by ~0.9 s."""
    if t < 0 or t > 0.95:
        return []
    col = tuple(int(c) for c in color)
    img = _radial('puff', col)
    u = t / 0.95
    grow = 1 - (1 - u) ** 2.5
    alpha = (1 - u) ** 1.3
    out = []
    p = _v(pos)
    for i in range(7):
        a = 2 * math.pi * i / 7 + 0.4
        el = 0.25 + 0.2 * math.sin(i * 2.3)
        d = _v((math.cos(a) * math.cos(el), math.sin(el) * 0.8 + 0.15, math.sin(a) * math.cos(el)))
        q = p + d * size * (0.15 + 0.7 * grow)
        s = size * (0.45 + 0.55 * grow) * (0.8 + 0.25 * ((i * 3) % 4) / 3)
        out.append(_bb(q, s, img, ('fx_puff', col), roll=40 * i + 60 * t, alpha=alpha * 0.9, blend=None,
                       emit=0.0))
    out.append(_bb(p + _v((0, size * 0.25 * grow, 0)), size * (0.6 + 0.6 * grow), img, ('fx_puff', col),
                   roll=10, alpha=alpha, blend=None, emit=0.0))
    return out


def trail(a, b, width, color, fade=True, alpha=1.0):
    """Streak from a (tail) to b (head). Two crossed quads along the axis so it reads from most views."""
    a, b = _v(a), _v(b)
    col = tuple(int(c) for c in color)
    d = b - a
    L = np.linalg.norm(d)
    if L < 1e-6:
        return []
    kind = 'streak' if fade else 'streak_flat'
    img = _radial(kind, col)
    x = d / L
    ref = _v((0, 1, 0)) if abs(x[1]) < 0.9 else _v((1, 0, 0))
    y1 = _unit(np.cross(ref, x))
    out = []
    ys = [y1, _unit(np.cross(x, y1))]
    if _CAM:
        # prefer the plane facing the camera
        to_cam = _unit(_v(_CAM['pos']) - (a + b) / 2)
        y = _unit(np.cross(to_cam, x))
        if np.linalg.norm(y) > 1e-3:
            ys = [y, _unit(np.cross(x, y))]
    for i, y in enumerate(ys):
        z = np.cross(x, y)
        M = _basis((a + b) / 2, x * L, y * width, z)
        out.append({'kind': 'quad', 'size': (1.0, 1.0), 'img': img, 'tex_key': ('fx_' + kind, col), 'unlit': True,
                    'cast': False, 'emit': 1.0, 'alpha': alpha * (1.0 if i == 0 else 0.6), 'm': M})
        if FX_BLEND:
            out[-1]['blend'] = FX_BLEND
    return out


def beam(pos, height, radius, color, alpha=0.6):
    """Vertical additive light column rising from pos (three crossed quads + a base glow)."""
    col = tuple(int(c) for c in color)
    img = _radial('beam', col)
    p = _v(pos)
    out = []
    for k in range(3):
        M = trans(p[0], p[1] + height / 2, p[2]) @ rot_y(60 * k) @ scale_m(2 * radius, height, 1)
        out.append({'kind': 'quad', 'size': (1.0, 1.0), 'img': img, 'tex_key': ('fx_beam', col), 'unlit': True,
                    'cast': False, 'emit': 1.0, 'alpha': alpha, 'm': M})
        if FX_BLEND:
            out[-1]['blend'] = FX_BLEND
    out.append(glow(p + _v((0, radius * 0.2, 0)), radius * 1.1, col, alpha * 0.7))
    return out


def _fib_dirs(n, seed=11):
    rng = random.Random(seed)
    out = []
    ga = math.pi * (3 - math.sqrt(5))
    for i in range(n):
        y = 1 - 2 * (i + 0.5) / n
        r = math.sqrt(max(0.0, 1 - y * y))
        a = ga * i + rng.uniform(-0.3, 0.3)
        out.append((_v((r * math.cos(a), y, r * math.sin(a))), rng.uniform(0.6, 1.15), rng.random()))
    return out


def burst(pos, t, n=24, color=(255, 214, 90), speed=6.0, gravity=0.0):
    """Particle burst at pos, t = seconds since the burst. Sparks fly out, slow, shrink and fade (~1.1 s)."""
    if t < 0:
        return []
    col = tuple(int(c) for c in color)
    life = 1.1
    out = []
    p0 = _v(pos)
    if t < 0.22:
        k = 1 - t / 0.22
        out.append(_bb(p0, speed * 0.55 * (0.5 + 0.5 * k), _radial('glow', col), ('fx_glow', col), alpha=k))
        out.append(_bb(p0, speed * 0.35 * (1.2 - 0.5 * k), _radial('ring', col), ('fx_ring', col), alpha=k * 0.8))
    for d, sp, ph in _fib_dirs(n):
        tl = t * (0.85 + 0.3 * ph)
        if tl > life:
            continue
        u = tl / life
        dist = speed * sp * (1 - math.exp(-3.2 * tl)) / 3.2 * 2.2
        q = p0 + d * dist - _v((0, 0.5 * gravity * tl * tl, 0))
        s = speed * 0.07 * (1.6 - u) * (0.7 + 0.6 * ph)
        a = (1 - u) ** 1.2
        if ph > 0.5:
            out.append(_bb(q, s * 1.6, _radial('sparkle', col), ('fx_sparkle', col), roll=ph * 90 + 200 * t, alpha=a))
        else:
            out.append(_bb(q, s, _radial('glow', col), ('fx_glow', col), alpha=a))
            if tl > 0.04:   # short streak behind
                back = p0 + d * dist * 0.75
                out.extend(trail(back, q, s * 0.45, col)[:1])
    return out


# ----------------------------------------------------------------- loot field
def loot_field(seed, center, size, n, t):
    """n floating loot pieces in a box of `size` (scalar or (sx,sy,sz)) around center; bob + slow spin with t.
    Deterministic per seed. Pieces are tumbled (pitch/roll) so they read from below as well as from the side."""
    c = _v(center)
    sz = _v(size if isinstance(size, (tuple, list)) else (size, size, size))
    items = []
    kinds = ['cash'] * 7 + ['coin'] * 5 + ['diamond'] * 5 + ['chest'] * 2 + ['nugget'] * 1
    for i in range(int(n)):
        # DIRECTOR FIX: one independent random stream PER PIECE. The old shared stream drew extra numbers only
        # while a piece was twinkling, which reshuffled every later piece (type, place, size) from frame to frame.
        rng = random.Random(int(seed) * 100003 + i * 7919 + 13)
        kind = rng.choice(kinds)
        p = c + _v([rng.uniform(-0.5, 0.5) for _ in range(3)]) * sz
        ph = rng.uniform(0, 2 * math.pi)
        bob = 0.4 * math.sin(t * rng.uniform(1.0, 1.6) + ph)
        spin = rng.uniform(0, 360) + t * rng.uniform(18, 42) * rng.choice((-1, 1))
        wob = 10 * math.sin(t * 0.9 + ph * 1.3)
        tp = rng.uniform(-35, 35)          # base tumble
        tr = rng.uniform(-30, 30)
        s = {'cash': rng.uniform(1.4, 2.3), 'coin': rng.uniform(1.5, 2.3), 'diamond': rng.uniform(1.5, 2.4),
             'chest': rng.uniform(1.2, 1.7), 'nugget': rng.uniform(1.6, 2.4)}[kind]
        tw = rng.uniform(0, 7)
        pos = _v((p[0], p[1] + bob, p[2]))
        if kind == 'cash':
            M = mat_trs(pos, (spin, tp + wob, tr)) @ trans(0, -0.25 * s, 0)
            items.extend(prop('cash', m=M, scale=s))
        elif kind == 'coin':
            items.extend(prop('coin', pos=pos, rot=(spin * 1.5, rng.uniform(-60, 60) + wob, 0), scale=s))
        elif kind == 'diamond':
            items.extend(prop('diamond', pos=pos, rot=(spin, tp * 0.6 + wob * 0.5, tr * 0.5), scale=s))
            items.append(glow(pos, 1.0 * s, (120, 220, 255), strength=0.3))
        elif kind == 'chest':
            M = mat_trs(pos, (spin * 0.5, tp * 0.7 + wob * 0.5, tr * 0.7)) @ trans(0, -0.75 * s, 0)
            items.extend(prop('chest', m=M, scale=s, open=0.0))
            items.append(glow(pos, 1.6 * s, (255, 200, 90), strength=0.22))
        else:
            items.extend(prop('nugget', pos=pos, rot=(spin, wob + tp, tr), scale=s))
        # occasional twinkle (about a third of the time) on shiny pieces
        shiny = kind in ('diamond', 'coin', 'nugget') or rng.random() < 0.3
        off = _v((rng.uniform(-0.3, 0.3), rng.uniform(0.0, 0.4), rng.uniform(0.0, 0.4))) * s   # always drawn
        if shiny:
            cyc = (t * 0.45 + tw) % 1.0
            if cyc < 0.35:
                items.extend(sparkle(pos + off, 1.2 * s, cyc / 0.35 * 0.9))
    return items
