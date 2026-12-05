"""props_play.py - PLAY props for "In This Town, Everything Stops at 99%" (owner: PLAY agent).

CONTRACT (names fixed by briefs/BRIEF.md; same placement convention as props.prop / props_pt.prop)
    prop(name, m=None, pos=None, rot=(0,0,0), scale=1.0, t=0.0, **kw) -> [engine items]
        placement: a 4x4 'm' OR pos + rot (yaw, pitch, roll) [+ uniform or (sx,sy,sz) scale]. +Y up, front +Z.
        Unknown names fall through to props_pt.prop / props.prop.  Importing this module also registers the
        names in the kit builder table, so avatar pose['prop_r'] = {'name': 'basketball', ...} works.
    PROP_NAMES = ('claw_machine', 'teddy', 'hoop', 'basketball', 'arcade')

PROPS (sizes in world units, avatar 5.2 tall, grandma 4.9)
    teddy        giant sitting teddy bear 3.0 tall x 2.1 wide x 2.3 deep (legs forward), origin = bottom centre,
                 face +Z.  Round ears with cream inner, cream muzzle + belly + foot pads, black button eyes with
                 a white glint, dark nose, satin bow at the neck.  kw color 0..3 (0 brown, 1 honey, 2 chocolate,
                 3 caramel; bows red / blue / pink / yellow), arms 'rest'|'up'|'out'|'hug', lod 0|1|2
                 (27 / 15 / 9 items), bow=True.
    claw_machine glowing PINK claw machine 3.6 wide x 2.8 deep (+0.55 control ledge) x 6.6 tall, origin = ground
                 centre, front +Z.  Cabinet 0..2.3 (prize door bottom-right), control ledge y 2.3 (joystick at
                 local x -0.75, two buttons), glass box y 2.3..5.75 (floor inside y 2.45), plush heap (mini
                 teddies, bunnies, ducks), clear chute at the front-RIGHT (CLAW['chute'] = local (1.15, 0.7)),
                 marquee 5.75..6.6 with chasing bulbs (t).  kw claw=(x, drop, grip): x = claw local x
                 (-1.3 .. 1.15; 1.15 = over the chute), drop 0 up .. 1 down in the heap, grip 0 open .. 1 shut;
                 prize=0|k (k>0: a small teddy hangs in the claw, swaying with t), glass=1.0 (< 0.5 = front glass
                 kicked out: jagged teeth left in the frame + glass shards on the pavement and on the heap),
                 shards=True (False leaves the loose shards out, use with kick_glass).  ~235 items intact,
                 ~300 smashed.  A soft pink glow sprite is added when glow=True (default).
    hoop         TINY toddler hoop.  Origin = ground under the pole, front (+Z) = the rim side.  Blue water-base
                 2.4 x 0.75 x 2.1 (z -1.9..0.2), red pole, red/white/blue backboard 2.6 x 1.8 (y 2.75..4.55, front
                 face z 0.09), ORANGE RIM r 1.1 (centre HOOP_RIM = local (0, 3.0, 1.33): waist of a 5.2 avatar,
                 2.2 across so Kevin can belly-flop through), white net 0.75 deep.  kw shatter=None|t (seconds since
                 the backboard blew: board gone, jagged red/white stub, rim knocked down 22 deg, net swinging),
                 sway=t (net sway).  ~67 items.
    basketball   orange ball r 0.42 with black seams (2 great circles + 2 curved seams) so spin reads; origin
                 centre, spin with rot.  6 items.
    arcade       toy ARCADE shopfront 18 wide x 9.4 tall x 2.8 deep + pavement 20 x 5 in front, origin = ground
                 centre of the front wall, faces +Z.  Turquoise walls, yellow/purple striped scalloped awning
                 (y 5.0..5.7), big purple "ARCADE" board with chasing bulbs (y 7.0..9.4), open double doors
                 (x -2.6..2.6, 5.0 tall) onto a dark interior with glowing cabinet screens + neon, two neon game
                 posters (no brands).  Pavement top y 0.1, local z 0..6.6 (world -56..-49.4, over the back road edge).  ~167 items (static
                 part cached).

HELPERS
    teddy_items(m, color=0, lod=0, arms='rest')   = prop('teddy', m=m, ...)
    bear_stack(n=40, seed=7, t=0.0, sway=1.0) -> items in a local frame (origin = bottom centre of the stack,
                 +Y up, front +Z).  An absurd leaning tower of n teddies ~15.5 tall (layers of 4-6, widest
                 ~5.5 at mid height, leaning toward +X, top crowned by one bear arms 'up'), a few bears tipped
                 over / hanging off the sides.  sway: the tower bends like a reed, sway(y) grows ~ (y/H)^2,
                 period ~1.6 s, a pure function of t.  Lower 10 bears lod 0, rest lod 1.  720 items at n=40.
    bear_carry(style, pose, t, n=40, seed=7) -> {'items', 'pose'}   grandma's carry: pose copy with both arms
                 straight up (arm_l/arm_r = (180, +-6)), the stack sits on her fists and sways with t.  Give her
                 legs yourself (avatar.walk(pose, t) BEFORE calling: arms are overwritten).  ~745 items with
                 grandma.  The stack base sits on the fists (fists sink into the bottom bears).  STACK_H = height of the stack (top of the stack ~ fists + 15.5).
    claw_demo(t_local, pos, yaw) -> items   the whole machine for S05 b1.  t<=-0.6 claw down in the heap
                 holding a teddy, -0.6..0 lifts, 0..1.0 carries it toward the chute (ease, prize swings), at 1.0
                 the claw OPENS just short of the chute (0.55 short), the teddy drops, lands on the heap edge at
                 ~1.3, bounces, rolls back away from the chute and settles by ~2.0; claw sways empty.
    kick_glass(pos, yaw, t) -> items   t = seconds since the kick (impact at the front pane, local (-0.9,
                 2.7, 1.42)): white flash + cartoon impact star (t<0.3), 34 shards (one RNG each) fly out /
                 in on ballistic arcs and land by t~0.95 EXACTLY on the static shard layout of glass=0.
                 Render prop('claw_machine', ..., glass=0, shards=False) + kick_glass(...) for every t >= 0
                 (continuous); after ~1.0 s it equals prop(..., glass=0) alone.
    crawl_in(pos, yaw, t=0.0) -> pose   grandma face-down on the plush inside the machine at (pos, yaw), head
                 at the back, hips at the broken front frame, legs sticking straight OUT of the front over the
                 control ledge, frog-kick wiggle with t (avatar.crawl).  Use with glass=0.
    rim_point(pos, yaw) -> xyz   world centre of the rim ring (y = pos.y + 3.0).
    ball_on_rim(pos, yaw, t, k=0.0, rate=1.6) -> ball items: the ball sits ON the rim and rolls round it
                 (rate rev/s, angle = 2*pi*rate*t, so slow it down by easing t), rolling spin + a small wobble;
                 k 0..1 tips it OUT over the outside of the rim (at k=1 it is beside the rim, falling).
                 ball_on_rim_pos(pos, yaw, t, k, rate) -> world centre (bar tracking).
    backboard_shatter(pos, yaw, t, seed=5) -> items   t = s since the crunch: 44 red/white/blue plastic shards
                 (one RNG each: ballistic, tumbling, bounce once, slide to rest on the grass), 7 cartoon
                 impact stars popping out (t<0.7), flash (t<0.15), sparkle burst.  Pair with prop('hoop',
                 shatter=t).  Settled after ~1.6 s.
    kevin_ball(pose, spin=0.0) -> ball items in Kevin's jaws for any creatures pose (uses his head frame;
                 scales with Kevin).  Use Kevin pose jaw=0.7..0.8 so the jaws clamp the ball.
    kevin_ball_pos(pose) -> world centre of that ball.
    flop_path(pos, yaw, k) -> (pos, pitch)   Kevin's belly-flop: pos = Kevin's start (ground point under the
                 belly) FLOP_D = 3.6 in front of the rim centre, yaw = toward the hoop.  k 0..0.45 leaps up and
                 forward (nose up -22 deg), 0.45..0.6 hangs at the apex (root y ~4.1, belly well above the rim),
                 0.6..1 drops belly-first straight down THROUGH the rim to the ground under it (nose down
                 +14 deg), landing at k=1 (root y 0).  The rim is crossed at k ~0.83.
                 Use: p, pitch = flop_path(PLAY['kevin_from'], PLAY['yaw']['kevin_from'], k);
                 turtle_items({'pos': p, 'yaw': yaw, 'pitch': pitch, 'jaw': 0.75, 'head': 1.0}) + kevin_ball(..).

LANDMARKS  PLAY[name] world xyz (surface height included), PLAY['yaw'][name]
    'arcade' (-30, 0, -56) front centre (facade x -39..-21, body back z -58.8; pavement z -56..-51 top 0.1)
    'claw' (-36, 0.1, -52.6) machine origin (left of the doors, in front of the awning); 'grandma_kick'
    (-36.5, 0.1, -49.85) yaw 180 at the joystick; 'worker' (-37.6, 0.1, -50.1) yaw 70 beside it (S05 b4);
    'walk_from' (-33, 0, -48) / 'walk_to' (-19, 0, -48) yaw 90: 14 units along the back road (clear);
    'hoop' (1.5, 0, -6.6) yaw 0 on Milo's lawn right of his path (rim centre (1.5, 3.0, -5.27));
    'milo_dunk' (1.5, 0, -3.0) yaw 180 facing the rim; 'milo_side' (4.8, 0, -5.0) yaw -20 (hoop_wide);
    'milo_flat' (4.4, 0, 0.4) yaw 180 = feet; use avatar.plank(pitch=90) face down, head toward -Z beside
    the hoop; 'kevin_from' (1.5, 0, -1.67) yaw 180 flop start; 'kevin_walk' (3.2, 0, 3.6) yaw -162 (S08 b1
    plod start: walk straight to kevin_from, passing left of Milo's body).
CAMS  'claw' (front-right 3/4: glass box in the subject zone, chute front-right with a hazard-striped rim
      + red arrow, grandma's back screen-left), 'kick' (side-on long lens from -X: grandma's kick leg into the front, burst above it), 'crawl', 'bears'
      (track: add (x - walk_from.x) to cam pos/target x; face y ~1400 px, stack exits the top), 'hoop_wide',
      'rim', 'flop' (low from -X: the arc reads left->right over the rim), 'flat', 'shatter'.
      ARCADE sign lettering stays above y 460 px in claw/kick/crawl/bears.

RECIPES
    S05 b1  items = town + prop('arcade', pos=PLAY['arcade'], t=t) + claw_demo(tl, PLAY['claw'], 0) + grandma
            {'pos': PLAY['grandma_kick'], 'yaw': 180, 'arm_r': (40, -8)} (hand on the joystick), cam 'claw'.
    S05 b2  kick: grandma leg_r=(125, 0) stiff, arm_l/arm_r=(35, 30), bend -12; impact cue -> prop(.., glass=0, shards=False) +
            kick_glass(PLAY['claw'], 0, t).  cam 'kick'.
    S05 b3  crawl_in(PLAY['claw'], 0, t) + prop('claw_machine', glass=0); shoved-out teddies: prop('teddy',
            scale 0.3, lod 2) on arcs from local (0, 3.2, 1.5) down to the pavement.  cam 'crawl'.
    S05 b4  w = walk({'pos': p, 'yaw': 90}, t); bc = bear_carry('grandma', w, t); items += bc['items'].
            p moves walk_from -> walk_to at ~1.2 u/s.  cam 'bears' shifted by p.x - walk_from.x.
    S06     prop('hoop', pos=PLAY['hoop'], rot=(PLAY['yaw']['hoop'],0,0)); ball_on_rim(PLAY['hoop'], 0, t, k).
    S08     flop_path + kevin_ball; on s08_crunch: prop('hoop', shatter=t) + backboard_shatter(PLAY['hoop'], 0, t).
PERF   1080x1920 (4 shared cores): claw scene (town+arcade+machine+grandma) ~1180-1270 items 0.5-0.65 s;
       bears scene (+worker) ~1975 items 0.81-0.9 s (first frame ~1.1 s: texture upload); hoop scenes
       ~850-1030 items ~0.3-0.45 s.  Sheets: python3 tests/play/sheet.py [props arcade bears hoop final] [--big].
Determinism: one numpy RNG per object, default_rng([seed, index, salt]) with a fixed number of draws.  Static
lists are cached and returned as fresh dict copies (never mutate cached lists; you may mutate what you get).
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m
import props as P
from props import _B, _place, _xf, _v, _unit, _basis, _clamp, _frame_y

PROP_NAMES = ('claw_machine', 'teddy', 'hoop', 'basketball', 'arcade')

# ----------------------------------------------------------------- palette
CREAM = (250, 230, 190)
INK = (34, 24, 24)
WHITE = (255, 255, 255)
TEDDY_PAL = [  # body, bow
    ((156, 98, 56), (236, 46, 70)),
    ((206, 142, 72), (60, 140, 245)),
    ((116, 72, 44), (255, 110, 180)),
    ((182, 106, 60), (255, 200, 40)),
]
PINK = (255, 96, 186)
PINK_HI = (255, 160, 214)
PINK_LO = (214, 52, 146)
PINK_DEEP = (160, 30, 110)
PURPLE = (128, 66, 214)
PURPLE_LO = (84, 40, 150)
GLASS = (200, 238, 255)
CHROME = (226, 230, 242)
CLAW_GOLD = (255, 206, 60)
TURQ = (54, 196, 206)
TURQ_HI = (120, 226, 230)
TURQ_LO = (30, 150, 166)
YEL = (255, 206, 40)
NAVY = (34, 28, 70)
PAVE = (214, 208, 200)
HOOP_BLUE = (40, 112, 232)
HOOP_BLUE_HI = (96, 160, 255)
HOOP_RED = (232, 44, 52)
RIM_OR = (255, 118, 26)
BALL_OR = (236, 112, 34)
SEAM = (34, 22, 18)
STAR_Y = (255, 222, 60)


def _rng(seed, i, salt):
    return np.random.default_rng([int(seed) & 0xFFFFFFFF, int(i) & 0xFFFFFFFF, int(salt)])


def _ease(x):
    x = _clamp(x)
    return x * x * (3 - 2 * x)


def _xform(items, M):
    """Fresh copies of cached local items placed by M (every cached item has an 'm')."""
    out = []
    for it in items:
        d = dict(it)
        d['m'] = M @ it['m']
        out.append(d)
    return out


def _sph_m(B, r, Ml, col, **kw):
    e = kw.pop('emit', None)
    return B._add({'kind': 'sphere', 'radius': float(r), 'color': tuple(col), 'm': B.M @ Ml}, e, **kw)


def _limb(B, a, b, r, col, **kw):
    """Ellipsoid from local point a to b with radius r (capsule-ish)."""
    a, b = _v(a), _v(b)
    L = float(np.linalg.norm(b - a))
    Ml = _frame_y((a + b) / 2, b - a) @ scale_m(1.0, max(1.0, (L / 2 + r * 0.6) / r), 1.0)
    return _sph_m(B, r, Ml, col, **kw)


def _bar(B, a, b, w, col, d=None, bevel=True, **kw):
    """Box from local a to b (w x |ab| x d)."""
    a, b = _v(a), _v(b)
    L = float(np.linalg.norm(b - a))
    Ml = _frame_y((a + b) / 2, b - a)
    return B.boxm((w, L, d if d is not None else w), Ml, col, bevel=bevel, **kw)


def _cone(B, r, h, pos, col, rot=(0, 0, 0), seg=12, **kw):
    e = kw.pop('emit', None)
    return B._add({'kind': 'cone', 'radius': float(r), 'height': float(h), 'segments': int(seg),
                   'color': tuple(col), 'm': B.M @ mat_trs(pos, rot)}, e, **kw)


# ----------------------------------------------------------------- textures (cached)
_TEX = {}
_FONT_PATHS = ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
               '/usr/share/fonts/truetype/freefont/FreeSansBold.ttf']
_FONTS = {}


def _font(px):
    px = int(px)
    if px not in _FONTS:
        f = None
        for p in _FONT_PATHS:
            try:
                f = ImageFont.truetype(p, px)
                break
            except Exception:
                continue
        _FONTS[px] = f or ImageFont.load_default()
    return _FONTS[px]


def _c4(c, a=255):
    return (int(c[0]), int(c[1]), int(c[2]), a)


def _clear():
    if 'clear' not in _TEX:
        _TEX['clear'] = Image.new('RGBA', (4, 4), (0, 0, 0, 0))
    return _TEX['clear']


def _star_pts(cx, cy, r, n=5, inner=0.45, rot=0.0):
    pts = []
    for i in range(2 * n):
        a = math.pi * i / n - math.pi / 2 + rot
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def _heart_pts(cx, cy, s, n=40):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x = 16 * math.sin(a) ** 3
        y = 13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)
        pts.append((cx + x * s / 16, cy - y * s / 16))
    return pts


def _tbox(B, size, pos, col, faces, key, rot=(0, 0, 0), bevel=False, **kw):
    tex = {f: faces.get(f, _clear()) for f in ('front', 'back', 'left', 'right', 'top', 'bottom')}
    e = kw.pop('emit', None)
    return B._add({'kind': 'box', 'size': tuple(float(s) for s in size), 'color': tuple(col), 'bevel': bevel,
                   'tex': tex, 'tex_key': key, 'm': B.M @ mat_trs(pos, rot)}, e, **kw)


def _tex_sign():
    """ARCADE board: purple, chunky white letters with a dark outline + drop, yellow stars."""
    if 'sign' in _TEX:
        return _TEX['sign']
    W, H = 1500, 330
    im = Image.new('RGBA', (W, H), _c4(PURPLE))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W - 1, H - 1), outline=_c4(INK), width=16)
    d.rectangle((22, 22, W - 23, H - 23), outline=_c4((190, 140, 255)), width=8)
    s = 'ARCADE'
    px = 250
    f = _font(px)
    while px > 40:
        f = _font(px)
        b = f.getbbox(s)
        if b[2] - b[0] <= 1020 and b[3] - b[1] <= 230:
            break
        px -= 6
    d.text((W / 2 + 8, H / 2 + 12), s, font=f, fill=_c4((70, 24, 120)), anchor='mm')
    d.text((W / 2, H / 2), s, font=f, fill=_c4(WHITE), anchor='mm', stroke_width=12, stroke_fill=_c4(INK))
    # gold highlight band over the top half of the letters
    for sx in (120, W - 120):
        d.polygon(_star_pts(sx, H / 2, 78), fill=_c4(YEL), outline=_c4(INK))
        d.line(_star_pts(sx, H / 2, 78) + [_star_pts(sx, H / 2, 78)[0]], fill=_c4(INK), width=6)
    _TEX['sign'] = im
    return im


def _tex_poster(kind):
    key = ('poster', kind)
    if key in _TEX:
        return _TEX[key]
    W, H = 420, 520
    im = Image.new('RGBA', (W, H), _c4(NAVY))
    d = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H
        c = (int(34 + 40 * k), int(28 + 10 * k), int(70 + 60 * k))
        d.line([(0, y), (W, y)], fill=_c4(c))
    # neon frame
    d.rounded_rectangle((14, 14, W - 15, H - 15), 26, outline=_c4((255, 90, 200)), width=10)
    d.rounded_rectangle((30, 30, W - 31, H - 31), 20, outline=_c4((110, 240, 255)), width=4)
    if kind == 0:   # joystick + stars
        d.rounded_rectangle((90, 330, 330, 420), 24, fill=_c4((255, 80, 90)), outline=_c4(WHITE), width=6)
        d.rectangle((196, 200, 224, 340), fill=_c4((230, 230, 240)))
        d.ellipse((150, 130, 270, 250), fill=_c4((255, 60, 80)), outline=_c4(WHITE), width=6)
        d.ellipse((175, 150, 215, 190), fill=_c4((255, 170, 180)))
        for (x, y, r, c) in ((95, 120, 40, YEL), (330, 160, 30, (110, 240, 255)), (320, 470, 26, YEL),
                             (80, 460, 22, (255, 120, 220))):
            d.polygon(_star_pts(x, y, r), fill=_c4(c))
    else:           # big heart + lightning bolt
        d.polygon(_heart_pts(W / 2, 210, 130), fill=_c4((255, 70, 140)), outline=_c4(WHITE))
        d.polygon([(250, 270), (190, 380), (230, 380), (180, 480), (290, 350), (245, 350), (290, 270)],
                  fill=_c4(YEL), outline=_c4(WHITE))
        for (x, y, r, c) in ((80, 90, 26, (110, 240, 255)), (345, 100, 22, YEL), (80, 420, 30, (120, 255, 160))):
            d.polygon(_star_pts(x, y, r), fill=_c4(c))
    _TEX[key] = im
    return im


def _tex_marquee():
    """Claw machine top: hot pink, white heart with a teddy face, stars."""
    if 'marq' in _TEX:
        return _TEX['marq']
    W, H = 740, 170
    im = Image.new('RGBA', (W, H), _c4((255, 70, 170)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 6, W - 7, H - 7), 30, outline=_c4(WHITE), width=8)
    d.polygon(_heart_pts(W / 2, H / 2 + 4, 66), fill=_c4(WHITE))
    cx, cy = W / 2, H / 2 + 6
    br = (156, 98, 56)
    d.ellipse((cx - 50, cy - 64, cx - 20, cy - 34), fill=_c4(br))
    d.ellipse((cx + 20, cy - 64, cx + 50, cy - 34), fill=_c4(br))
    d.ellipse((cx - 44, cy - 50, cx + 44, cy + 30), fill=_c4(br))
    d.ellipse((cx - 18, cy - 8, cx + 18, cy + 22), fill=_c4(CREAM))
    d.ellipse((cx - 8, cy - 6, cx + 8, cy + 6), fill=_c4(INK))
    d.ellipse((cx - 26, cy - 30, cx - 14, cy - 18), fill=_c4(INK))
    d.ellipse((cx + 14, cy - 30, cx + 26, cy - 18), fill=_c4(INK))
    for (x, y, r) in ((90, 85, 44), (210, 70, 26), (W - 90, 85, 44), (W - 210, 70, 26)):
        d.polygon(_star_pts(x, y, r), fill=_c4(YEL), outline=_c4(WHITE))
    _TEX['marq'] = im
    return im


def _tex_cab():
    """Cabinet front: pink with a lighter rounded panel and little hearts/stars."""
    if 'cab' in _TEX:
        return _TEX['cab']
    W, H = 512, 330
    im = Image.new('RGBA', (W, H), _c4(PINK))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((26, 22, W - 27, H - 22), 36, fill=_c4(PINK_HI), outline=_c4(WHITE), width=8)
    for i, (x, y) in enumerate(((80, 80), (150, 230), (60, 260), (230, 120), (300, 260))):
        if i % 2:
            d.polygon(_heart_pts(x, y, 26), fill=_c4((255, 70, 150)))
        else:
            d.polygon(_star_pts(x, y, 26), fill=_c4(YEL))
    _TEX['cab'] = im
    return im


def _tex_backdrop():
    if 'bdrop' in _TEX:
        return _TEX['bdrop']
    W, H = 360, 340
    im = Image.new('RGBA', (W, H), _c4((196, 150, 255)))
    d = ImageDraw.Draw(im)
    for j in range(6):
        for i in range(7):
            x = 25 + i * 52 + (26 if j % 2 else 0)
            y = 25 + j * 58
            if (i + j) % 3 == 0:
                d.polygon(_star_pts(x, y, 13), fill=_c4((255, 240, 140)))
            else:
                d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=_c4((235, 214, 255)))
    _TEX['bdrop'] = im
    return im


def _tex_pave(w, d_):
    key = ('pave', w, d_)
    if key in _TEX:
        return _TEX[key]
    ppu = 40
    W, H = int(w * ppu), int(d_ * ppu)
    im = Image.new('RGBA', (W, H), _c4(PAVE))
    d = ImageDraw.Draw(im)
    for i in range(int(w / 1.25) + 1):
        x = int(i * 1.25 * ppu)
        d.line([(x, 0), (x, H)], fill=_c4((184, 176, 168)), width=3)
    for j in range(int(d_ / 1.25) + 1):
        y = int(j * 1.25 * ppu)
        d.line([(0, y), (W, y)], fill=_c4((184, 176, 168)), width=3)
    _TEX[key] = im
    return im


def _tex_checker():
    if 'check' in _TEX:
        return _TEX['check']
    W, H = 256, 256
    im = Image.new('RGBA', (W, H), _c4((70, 50, 120)))
    d = ImageDraw.Draw(im)
    n = 8
    s = W // n
    for j in range(n):
        for i in range(n):
            if (i + j) % 2:
                d.rectangle((i * s, j * s, i * s + s, j * s + s), fill=_c4((40, 30, 80)))
    _TEX['check'] = im
    return im


def _star_img(fill=STAR_Y):
    key = ('istar', tuple(fill))
    if key in _TEX:
        return _TEX[key]
    S = 256
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = _star_pts(S / 2, S / 2 + 8, S * 0.44, inner=0.48)
    d.polygon(pts, fill=_c4(fill))
    d.line(pts + [pts[0]], fill=_c4(INK), width=12, joint='curve')
    d.polygon(_star_pts(S / 2 - 14, S / 2 - 6, S * 0.16, inner=0.5), fill=_c4((255, 255, 220)))
    _TEX[key] = im
    return im


def _flash_img():
    return P._radial('glow', (255, 255, 255))


# =================================================================== TEDDY
_TEDDY_CACHE = {}
_ARMS = {   # shoulder -> paw (right side, x mirrored for left)
    'rest': ((0.66, 1.55, 0.12), (0.98, 0.82, 0.6)),
    'up': ((0.66, 1.6, 0.05), (1.02, 2.75, 0.25)),
    'out': ((0.66, 1.55, 0.1), (1.55, 1.5, 0.35)),
    'hug': ((0.66, 1.55, 0.15), (0.3, 1.2, 0.95)),
}


def _teddy_local(color=0, lod=0, arms='rest', bow=True):
    key = (int(color) % 4, int(lod), arms, bool(bow))
    if key in _TEDDY_CACHE:
        return _TEDDY_CACHE[key]
    body, bowc = TEDDY_PAL[key[0]]
    B = _B(np.eye(4))
    lod = key[1]
    B.sph(0.88, (0, 1.0, 0), body, sc=(1.0, 1.08, 0.9))                       # body
    if lod < 2:
        B.sph(0.6, (0, 0.92, 0.47), CREAM, sc=(1.0, 1.12, 0.6))                # belly
    B.sph(0.74, (0, 2.3, 0.06), body, sc=(1.06, 0.94, 0.96))                  # head
    B.sph(0.34, (0, 2.1, 0.66), CREAM, sc=(1.2, 0.85, 0.78))                  # muzzle
    B.sph(0.13, (0, 2.2, 0.91), INK, sc=(1.35, 0.95, 0.8))                    # nose
    for sx in (-1, 1):
        B.sph(0.105, (sx * 0.28, 2.45, 0.66), INK, sc=(1.0, 1.12, 0.62))      # button eyes
        B.sph(0.3, (sx * 0.56, 2.88, -0.02), body, sc=(1.0, 1.0, 0.62))       # ears
    if lod < 1:
        for sx in (-1, 1):
            B.sph(0.18, (sx * 0.56, 2.86, 0.12), CREAM, sc=(1.0, 1.0, 0.4))   # inner ears
    a, b = _ARMS.get(arms, _ARMS['rest'])
    if lod < 2:
        for sx in (-1, 1):
            _limb(B, (sx * a[0], a[1], a[2]), (sx * b[0], b[1], b[2]), 0.3, body)
            B.sph(0.38, (sx * 0.48, 0.38, 0.62), body, sc=(1.0, 1.0, 1.6))     # legs (sitting, forward)
    if lod == 0:
        for sx in (-1, 1):
            B.sph(0.035, (sx * 0.28 + 0.04, 2.5, 0.73), WHITE, emit=0.5)       # eye glints
            B.sph(0.2, (sx * b[0], b[1], b[2]), CREAM, sc=(0.9, 0.9, 0.9))     # paw pads
            B.cyl(0.25, 0.06, (sx * 0.48, 0.38, 1.21), CREAM, rot=(0, 90, 0), seg=14)   # foot pads
        B.box((0.035, 0.14, 0.04), (0, 2.0, 0.9), INK, bevel=False)             # mouth line
    if bow and lod < 2:
        if lod == 0:
            B.sph(0.14, (0, 1.73, 0.64), bowc)
        _cone(B, 0.2, 0.42, (0.3, 1.75, 0.6), bowc, rot=(0, 0, 90))
        _cone(B, 0.2, 0.42, (-0.3, 1.75, 0.6), bowc, rot=(0, 0, -90))
        if lod == 0:
            for sx in (-1, 1):
                B.box((0.11, 0.32, 0.06), (sx * 0.1, 1.53, 0.7), bowc, rot=(0, 0, sx * 18))
    elif bow:
        B.sph(0.2, (0, 1.73, 0.62), bowc, sc=(1.6, 0.8, 0.6))
    items = B.items
    _TEDDY_CACHE[key] = items
    return items


def _teddy(B, t, kw):
    B.items.extend(_xform(_teddy_local(kw.get('color', 0), kw.get('lod', 0), kw.get('arms', 'rest'),
                                       kw.get('bow', True)), B.M))


def teddy_items(m, color=0, lod=0, arms='rest', bow=True):
    return _xform(_teddy_local(color, lod, arms, bow), np.asarray(m, float))


# =================================================================== BEAR STACK
_STACK_CACHE = {}
STACK_H = 15.5
_LAYERS = [4, 5, 5, 5, 5, 4, 4, 3, 2, 2, 1]


def _stack_layout(n, seed):
    """[(base_local_xyz, yaw, pitch, roll, scale, color, lod, arms, layer_y_fraction)]"""
    key = (n, seed)
    if key in _STACK_CACHE:
        return _STACK_CACHE[key]
    counts = []
    left = n
    for c in _LAYERS:
        c = min(c, left)
        counts.append(c)
        left -= c
    while left > 0:          # extra bears: more layers on top
        counts.insert(-1, min(3, left))
        left -= min(3, left)
    counts = [c for c in counts if c > 0]
    nl = len(counts)
    dy = (STACK_H - 2.8) / max(1, nl - 1)
    out = []
    idx = 0
    for L, c in enumerate(counts):
        yf = L / max(1, nl - 1)
        y = L * dy
        rad = (0.55 + 2.2 * math.sin(math.pi * min(1.0, 0.15 + yf * 0.95))) * (0.0 if c == 1 else 1.0)
        rad *= 0.75 if L == 0 else 1.0
        lean = 1.9 * yf ** 2
        for j in range(c):
            r = _rng(seed, idx, 11).random(12)
            a = 2 * math.pi * (j + 0.5 * (L % 2) + 0.35 * (r[0] - 0.5)) / c + 0.4 * L
            rr = rad * (0.8 + 0.35 * r[1])
            x = lean + rr * math.cos(a)
            z = 0.35 * yf + rr * math.sin(a) * 0.8
            yy = y + 0.4 * (r[2] - 0.5)
            out_dir = math.degrees(math.atan2(math.cos(a), math.sin(a)))
            yaw = (out_dir * 0.55 + 70 * (r[3] - 0.5)) if c > 1 else 15.0 * (r[3] - 0.5)
            pitch = 34 * (r[4] - 0.5)
            roll = 40 * (r[5] - 0.5)
            arms = ('rest', 'out', 'up', 'hug')[int(r[6] * 4) % 4]
            if c > 1 and L >= 2 and r[7] < 0.22:            # tipped over / hanging off the side
                roll = (95 + 50 * r[8]) * (1 if math.cos(a) > 0 else -1)
                x += 0.6 * math.cos(a)
                z += 0.4 * math.sin(a)
                arms = 'up'
            if c == 1:
                arms = 'up'
                pitch, roll = -8.0, 6.0
            sc = 0.86 + 0.14 * r[9]
            col = int(r[10] * 4) % 4
            lod = 0 if idx < 10 else 1
            out.append(((x, yy, z), yaw, pitch, roll, sc, col, lod, arms, (y + 1.5) / STACK_H))
            idx += 1
    _STACK_CACHE[key] = out
    return out


def _sway_m(yf, t, sway):
    """Bend of the tower at height fraction yf: translation + roll (pure function of t)."""
    w = 2 * math.pi / 1.6
    s = sway * math.sin(w * t - 1.4 * yf) * yf ** 1.6
    s2 = sway * 0.4 * math.sin(w * 0.73 * t + 0.6) * yf ** 1.6
    return 2.1 * s, 0.8 * s2, -12.0 * s, 5.0 * s2


def bear_stack(n=40, seed=7, t=0.0, sway=1.0):
    """Leaning tower of n teddies (local frame, origin = bottom centre).  sway with t (pure)."""
    items = []
    for (p, yaw, pitch, roll, sc, col, lod, arms, yf) in _stack_layout(int(n), int(seed)):
        dx, dz, rz, rx = _sway_m(yf, t, sway)
        M = (trans(p[0] + dx, p[1], p[2] + dz) @ rot_z(rz) @ rot_x(rx) @ mat_trs((0, 0, 0), (yaw, pitch, roll))
             @ trans(0, 1.2 * (1 - sc), 0) @ scale_m(sc))
        items.extend(teddy_items(M, col, lod, arms))
    return items


def bear_carry(style, pose, t, n=40, seed=7):
    """Grandma (style) with both arms straight up carrying the bear stack; returns {'items','pose'}."""
    import avatar as A
    p = dict(pose or {})
    p['arm_l'] = (180.0, 6.0)
    p['arm_r'] = (180.0, 6.0)
    a = _v(A.hand_matrix(style, p, 'l')[:3, 3])
    b = _v(A.hand_matrix(style, p, 'r')[:3, 3])
    c = (a + b) / 2 + _v((0, -0.05, 0))
    yaw = float(p.get('yaw', 0.0))
    M = trans(*c) @ rot_y(yaw)
    items = A.avatar_items(style, p)
    items += _xform(bear_stack(n, seed, t), M)
    return {'items': items, 'pose': p}


# =================================================================== BASKETBALL
BALL_R = 0.42
_BALL = None


def _ball_local():
    global _BALL
    if _BALL is None:
        B = _B(np.eye(4))
        r = BALL_R
        B.sph(r, (0, 0, 0), BALL_OR)
        w = 0.032
        B.cyl(r + 0.008, w, (0, 0, 0), SEAM, seg=28)                        # equator
        B.cyl(r + 0.008, w, (0, 0, 0), SEAM, rot=(0, 0, 90), seg=28)        # meridian (YZ plane)
        for s in (-1, 1):                                                   # curved seams round +-Z
            off = 0.6 * r
            rr = math.sqrt(r * r - off * off) + 0.008
            B.cyl(rr, w, (0, 0, s * off), SEAM, rot=(0, 90, 0), seg=24)
        _BALL = B.items
    return _BALL


def _basketball(B, t, kw):
    B.items.extend(_xform(_ball_local(), B.M))


def ball_items(m):
    return _xform(_ball_local(), np.asarray(m, float))


# =================================================================== HOOP
HOOP_RIM_Y = 3.0
HOOP_RIM_R = 1.1
HOOP_RIM_Z = 1.33
HOOP_RIM = (0.0, HOOP_RIM_Y, HOOP_RIM_Z)
RIM_TUBE = 0.085
_HOOP_CACHE = {}


def _ring(B, c, R, tube, col, n=18, **kw):
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        L = 2 * R * math.sin(math.pi / n) * 1.12
        B.box((tube * 2, tube * 2, L), (c[0] + R * math.cos(a), c[1], c[2] + R * math.sin(a)), col,
              rot=(math.degrees(-a), 0, 0), bevel=False, **kw)


def _hoop_static(broken):
    key = bool(broken)
    if key in _HOOP_CACHE:
        return _HOOP_CACHE[key]
    B = _B(np.eye(4))
    # water base
    B.box((2.4, 0.75, 2.1), (0, 0.375, -0.85), HOOP_BLUE)
    B.box((2.0, 0.08, 1.7), (0, 0.77, -0.85), HOOP_BLUE_HI, bevel=False)
    B.cyl(0.22, 0.14, (0.55, 0.84, -1.3), WHITE, seg=14)                    # fill cap
    B.cyl(0.14, 0.05, (0.55, 0.93, -1.3), (220, 220, 230), seg=10)
    B.box((2.42, 0.12, 2.12), (0, 0.06, -0.85), (24, 80, 190))               # foot rim
    for sx in (-1, 1):                                                      # star stickers
        B.box((0.36, 0.36, 0.02), (sx * 0.7, 0.42, 0.205), STAR_Y, rot=(0, 0, 45), bevel=False)
    # pole (two-piece, white collars)
    B.cyl(0.24, 0.16, (0, 0.82, -0.3), WHITE, seg=16)
    B.cyl(0.16, 1.4, (0, 1.6, -0.3), HOOP_RED, seg=16)
    B.cyl(0.2, 0.16, (0, 2.32, -0.3), WHITE, seg=16)
    B.cyl(0.14, 1.8, (0, 3.3, -0.3), HOOP_RED, seg=16)
    B.box((0.3, 0.3, 0.3), (0, 3.6, -0.18), WHITE)
    if not broken:
        B.box((2.6, 1.8, 0.16), (0, 3.65, 0.01), WHITE)                     # board
        for (sx, sy, x, y) in ((2.74, 0.2, 0, 4.55), (2.74, 0.2, 0, 2.75), (0.2, 1.9, -1.32, 3.65),
                               (0.2, 1.9, 1.32, 3.65)):
            B.box((sx, sy, 0.22), (x, y, 0.01), HOOP_RED)                   # red frame
        tw, th, ty = 1.0, 0.7, 3.4
        for (sx, sy, x, y) in ((tw, 0.1, 0, ty + th / 2), (0.1, th, -tw / 2, ty), (0.1, th, tw / 2, ty)):
            B.box((sx, sy, 0.03), (x, y, 0.1), HOOP_BLUE, bevel=False)        # blue target
        B.box((1.8, 0.14, 0.03), (0, 4.22, 0.1), HOOP_BLUE, bevel=False)
        B.box((0.42, 0.42, 0.03), (0.92, 4.1, 0.1), STAR_Y, rot=(0, 0, 45), bevel=False)
        B.box((0.42, 0.42, 0.03), (-0.92, 4.1, 0.1), STAR_Y, rot=(0, 0, 45), bevel=False)
    else:
        # jagged stub left on the pole: a few teeth of white/red plastic
        S = B.sub(trans(0, 0, 0.0))
        teeth = [((-0.55, 2.75), (0.05, 2.75), (-0.32, 3.4), WHITE), ((0.0, 2.75), (0.6, 2.75), (0.22, 3.25), WHITE),
                 ((0.5, 2.75), (0.95, 2.75), (0.8, 3.05), HOOP_RED), ((-0.95, 2.75), (-0.5, 2.75), (-0.8, 3.15), HOOP_RED),
                 ((-0.3, 3.4), (0.3, 3.4), (0.0, 4.0), WHITE)]
        for (a, b, c, col) in teeth:
            for z in (0.08, -0.07):
                S.tri((a[0], a[1], z), (b[0], b[1], z), (c[0], c[1], z), col, unlit=False)
        B.box((2.0, 0.16, 0.18), (0, 2.75, 0.01), HOOP_RED)
    _HOOP_CACHE[key] = B.items
    return B.items


def _hoop_rim(B, broken, t, sway):
    """Bracket + rim + net (local), drooped if broken."""
    R = HOOP_RIM_R
    if broken:
        M = trans(0, 2.95, 0.1) @ rot_x(22 + 4 * math.sin(9 * t) * math.exp(-2.5 * t)) @ trans(0, -2.95, -0.1)
        S = B.sub(M)
    else:
        S = B
    S.box((0.5, 0.16, 0.36), (0, 2.95, 0.23), HOOP_RED)                    # bracket
    S.box((0.3, 0.12, 0.3), (0, HOOP_RIM_Y, 0.2 + 0.12), RIM_OR)
    _ring(S, HOOP_RIM, R, RIM_TUBE, RIM_OR, n=18)
    # net: 12 strands to a lower ring + lower ring
    depth = 0.75
    r2 = R * 0.66
    sw = 0.06 * math.sin(2.3 * sway) if sway else 0.0
    if broken:
        sw += 0.18 * math.sin(7 * t) * math.exp(-1.5 * t)
    yb = HOOP_RIM_Y - depth
    for i in range(12):
        a = 2 * math.pi * i / 12
        a2 = a + 2 * math.pi / 24
        top = (R * math.cos(a), HOOP_RIM_Y - 0.06, HOOP_RIM_Z + R * math.sin(a))
        bot = (r2 * math.cos(a2) + sw, yb, HOOP_RIM_Z + r2 * math.sin(a2))
        _bar(S, top, bot, 0.05, (250, 250, 250), bevel=False)
    _ring(S, (sw, yb, HOOP_RIM_Z), r2, 0.03, (250, 250, 250), n=12)


def _hoop(B, t, kw):
    sh = kw.get('shatter', None)
    broken = sh is not None
    B.items.extend(_xform(_hoop_static(broken), B.M))
    _hoop_rim(B, broken, float(sh) if broken else 0.0, kw.get('sway', 0.0))


def _hoop_m(pos, yaw):
    return mat_trs(pos, (yaw, 0, 0))


def rim_point(pos, yaw):
    return tuple(float(x) for x in _xf(_hoop_m(pos, yaw), HOOP_RIM))


def ball_on_rim_pos(pos, yaw, t, k=0.0, rate=1.6):
    return tuple(float(x) for x in _ball_on_rim_m(pos, yaw, t, k, rate)[:3, 3])


def _ball_on_rim_m(pos, yaw, t, k, rate):
    th = 2 * math.pi * rate * float(t) + 0.9
    k = _clamp(k)
    radial = _v((math.cos(th), 0, math.sin(th)))
    tube_c = _v(HOOP_RIM) + HOOP_RIM_R * radial
    phi = math.radians(8 + 112 * k) * (1.0 if k > 0 else 0.0) + math.radians(-6) * (1 - k)
    wob = 0.025 * math.sin(2 * math.pi * rate * 3.0 * float(t))
    d = (BALL_R + RIM_TUBE) * (_v((0, math.cos(phi), 0)) + radial * math.sin(phi))
    c = tube_c + d + _v((0, wob, 0))
    if k > 0.85:
        c = c + _v((0, -3.0 * (k - 0.85) ** 1.5, 0)) + radial * 0.8 * (k - 0.85)
    # rolling spin about the tangent-ish axis: angle = path length / r
    roll_ang = math.degrees(th * HOOP_RIM_R / BALL_R) * 1.6
    tang = _v((-math.sin(th), 0, math.cos(th)))
    Rm = _axis_rot(radial, roll_ang) @ _axis_rot(tang, 25.0)
    return _hoop_m(pos, yaw) @ trans(*c) @ Rm


def _axis_rot(axis, deg):
    a = _unit(axis)
    th = math.radians(deg)
    c, s = math.cos(th), math.sin(th)
    x, y, z = a
    R = np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                  [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                  [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])
    M = np.eye(4)
    M[:3, :3] = R
    return M


def ball_on_rim(pos, yaw, t, k=0.0, rate=1.6):
    return ball_items(_ball_on_rim_m(pos, yaw, t, k, rate))


def backboard_shatter(pos, yaw, t, seed=5):
    t = float(t)
    if t < 0:
        return []
    H = _hoop_m(pos, yaw)
    out = []
    B = _B(H)
    g = 16.0
    cols = (WHITE, WHITE, HOOP_RED, HOOP_BLUE, WHITE, HOOP_RED)
    for i in range(44):
        r = _rng(seed, i, 23).random(14)
        p0 = _v((-1.25 + 2.5 * r[0], 2.8 + 1.7 * r[1], 0.05))
        ang = 2 * math.pi * r[2]
        sp = 3.5 + 6.0 * r[3]
        v = _v((math.cos(ang) * sp * 0.9, 3.0 + 6.0 * r[4], 2.0 + 5.0 * r[5]))
        v[0] += (p0[0]) * 2.0
        # ballistic with one bounce, then slide to rest
        tl = _land_time(p0[1], v[1], g)
        if t < tl:
            p = p0 + v * t + _v((0, -0.5 * g * t * t, 0))
            spin = 720 * (r[6] - 0.5) * t
            Rm = mat_trs((0, 0, 0), (360 * r[7] + spin, 360 * r[8] + spin * 0.7, spin * 0.4))
        else:
            pl = p0 + v * tl + _v((0, -0.5 * g * tl * tl, 0))
            vh = _v((v[0], 0, v[2])) * 0.35
            tt = t - tl
            k = 1 - math.exp(-3.0 * tt)
            p = pl + vh * k / 3.0
            hop = max(0.0, 0.9 * math.sin(math.pi * min(1.0, tt / 0.35))) * (1.0 if tt < 0.35 else 0.0) * 0.4
            p[1] = 0.03 + hop
            spin = 200 * (r[6] - 0.5) * min(tt, 0.35)
            Rm = mat_trs((0, 0, 0), (360 * r[7] + spin, 0, 0))
            Rm = Rm @ rot_x(90) if hop < 0.01 else Rm @ rot_x(90 + spin)
        s = 0.22 + 0.35 * r[9]
        col = cols[int(r[10] * len(cols)) % len(cols)]
        S = B.sub(trans(*p) @ Rm)
        S.tri((-s, -s * 0.6, 0), (s, -s * 0.5 * r[11], 0), (s * (r[12] - 0.5), s, 0), col, unlit=False)
        if r[13] < 0.45:
            S.box((s * 0.9, s * 0.5, 0.06), (0, 0, 0), col, rot=(0, 0, 30 * r[12]))
    # cartoon impact stars
    if t < 0.75:
        c = _xf(H, (0, 3.4, 0.4))
        for i in range(7):
            r = _rng(seed, i, 31).random(5)
            a = 2 * math.pi * (i + 0.3 * r[0]) / 7
            k = 1 - math.exp(-7 * t)
            d = (1.0 + 1.6 * r[1]) * k
            q = _xf(H, (math.cos(a) * d, 3.4 + math.sin(a) * d * 0.9, 0.6 + 0.4 * r[2]))
            sz = (0.6 + 0.5 * r[3]) * min(1.0, t / 0.07) * (1.0 if t < 0.5 else max(0.0, 1 - (t - 0.5) / 0.25))
            if sz > 0.01:
                out.append(P._bb(q, sz, _star_img(), ('istar', STAR_Y), roll=40 * r[4] + 120 * t, blend=None,
                                 emit=1.0))
        if t < 0.18:
            out.append(P._bb(c, 3.4 * (0.6 + 2.5 * t), _flash_img(), ('glow', (255, 255, 255)),
                             alpha=1 - t / 0.18, blend='add'))
        out.extend(P.burst(tuple(c), t, n=18, color=(255, 236, 140), speed=7.0, gravity=6.0))
    return B.items + out


def _land_time(y0, vy, g):
    # y0 + vy t - g/2 t^2 = 0.03
    a, b, c = -0.5 * g, vy, y0 - 0.03
    disc = b * b - 4 * a * c
    return (-b - math.sqrt(max(0.0, disc))) / (2 * a)


# =================================================================== KEVIN + BALL
def _kevin_head_m(pose):
    import creatures as C
    p = C._norm(pose)
    _, Hc, _ = C._head_frame(p, C._root(p))
    jaw = C._chew_state(p)[0]
    return Hc, jaw


def kevin_ball_m(pose, spin=0.0):
    import creatures as C
    Hc, jaw = _kevin_head_m(pose)
    return Hc @ trans(0, C.SEAM_Y - 0.08 - 0.1 * min(1.0, jaw), C.HD / 2 + 0.16) @ rot_y(spin) @ rot_x(20)


def kevin_ball_pos(pose):
    return tuple(float(x) for x in kevin_ball_m(pose)[:3, 3])


def kevin_ball(pose, spin=0.0):
    return ball_items(kevin_ball_m(pose, spin))


FLOP_D = 3.6


def flop_path(pos, yaw, k):
    """Kevin's belly-flop arc. -> (world pos for Kevin's root, pitch deg)."""
    k = _clamp(float(k))
    f = _v((math.sin(math.radians(yaw)), 0, math.cos(math.radians(yaw))))
    p0 = _v(pos)
    apex_d, apex_y = FLOP_D - 0.55, 4.1
    if k < 0.45:
        u = k / 0.45
        d = apex_d * (1 - (1 - u) ** 2)
        y = apex_y * (1 - (1 - u) ** 2.2)
        pitch = -22.0 * (1 - u) + 4 * u
    elif k < 0.6:
        u = (k - 0.45) / 0.15
        d = apex_d + 0.25 * u
        y = apex_y + 0.12 * math.sin(math.pi * u)
        pitch = 4 + 6 * u
    else:
        u = (k - 0.6) / 0.4
        d = apex_d + 0.25 + 0.3 * _ease(u)
        y = apex_y * (1 - u * u)
        pitch = 10 + 4 * u
    return tuple(float(x) for x in (p0 + f * d + _v((0, y, 0)))), float(pitch)


# =================================================================== CLAW MACHINE
CW, CD, CH = 3.6, 2.8, 6.6
CAB_TOP = 2.3
GLASS_Y1 = 5.75
FLOOR_Y = 2.45
IX, IZ = 1.66, 1.26          # inner half extents
CHUTE = (1.15, 0.7)          # chute centre (local x, z)
CHUTE_HW = (0.45, 0.55)
CLAW_Z = 0.7
CLAW_X0, CLAW_X1 = -1.3, 1.15
KICK_PT = (-0.9, 2.7, 1.42)
_CLAW_CACHE = {}


def _heap_h(x, z):
    d = math.hypot((x + 0.35) / 1.9, z / 1.6)
    return FLOOR_Y + 0.95 * max(0.0, 1 - d * d) + 0.2


def _in_chute(x, z, pad=0.0):
    return abs(x - CHUTE[0]) < CHUTE_HW[0] + pad and abs(z - CHUTE[1]) < CHUTE_HW[1] + pad


def _plush(B, kind, col, i):
    if kind == 'bunny':
        B.sph(0.3, (0, 0.28, 0), col)
        for sx in (-1, 1):
            B.sph(0.09, (sx * 0.12, 0.62, 0), col, sc=(1, 2.4, 0.8))
        B.sph(0.04, (0.1, 0.34, 0.27), INK)
        B.sph(0.04, (-0.1, 0.34, 0.27), INK)
    elif kind == 'duck':
        B.sph(0.3, (0, 0.27, 0), (255, 222, 60))
        B.sph(0.2, (0, 0.6, 0.08), (255, 222, 60))
        B.box((0.18, 0.07, 0.16), (0, 0.57, 0.3), (255, 140, 30))
        B.sph(0.035, (0.08, 0.66, 0.24), INK)
        B.sph(0.035, (-0.08, 0.66, 0.24), INK)
    else:  # ball / star blob
        B.sph(0.26, (0, 0.26, 0), col)
        B.box((0.3, 0.3, 0.06), (0, 0.3, 0.24), (255, 255, 255), rot=(0, 0, 45), bevel=False)


def _pane(B, size, pos, alpha=0.16):
    B.box(size, pos, GLASS, bevel=False, alpha=alpha, cast=False, emit=0.2)


def _claw_static(broken, shards):
    key = (bool(broken), bool(shards))
    if key in _CLAW_CACHE:
        return _CLAW_CACHE[key]
    B = _B(np.eye(4))
    # plinth + cabinet
    B.box((CW + 0.12, 0.25, CD + 0.12), (0, 0.125, 0), PINK_DEEP)
    B.box((CW, CAB_TOP - 0.25, CD), (0, 0.25 + (CAB_TOP - 0.25) / 2, 0), PINK, emit=0.12)
    _tbox(B, (CW - 0.5, 1.4, 0.04), (-0.35, 1.15, CD / 2 + 0.02), PINK_HI, {'front': _tex_cab()}, 'cab_front',
          emit=0.15)
    for sx in (-1, 1):
        B.box((0.16, CAB_TOP + 0.1, 0.16), (sx * CW / 2, CAB_TOP / 2 + 0.05, CD / 2), PINK_HI, emit=0.25)
    # prize door (bottom-right, under the chute)
    B.box((0.95, 0.85, 0.06), (CHUTE[0], 0.75, CD / 2 + 0.03), (60, 20, 50))
    B.box((0.85, 0.5, 0.05), (CHUTE[0], 0.9, CD / 2 + 0.07), (130, 110, 150), alpha=0.85, rot=(0, -12, 0))
    B.box((1.05, 0.1, 0.12), (CHUTE[0], 1.22, CD / 2 + 0.05), CHROME)
    # coin slot plate
    B.box((0.36, 0.55, 0.08), (0.25, 1.6, CD / 2 + 0.04), CHROME)
    B.box((0.06, 0.22, 0.03), (0.25, 1.65, CD / 2 + 0.09), INK, bevel=False)
    # control ledge + joystick + buttons
    L = B.sub(trans(0, CAB_TOP - 0.05, CD / 2 + 0.22) @ rot_x(8))
    L.box((CW, 0.3, 0.62), (0, 0, 0.05), PINK_LO)
    L.box((CW - 0.2, 0.04, 0.5), (0, 0.16, 0.05), (60, 40, 70), bevel=False)
    L.cyl(0.05, 0.5, (-0.75, 0.4, 0.05), CHROME, seg=10)
    L.sph(0.16, (-0.75, 0.68, 0.05), (255, 40, 60))
    L.cyl(0.12, 0.08, (0.15, 0.2, 0.05), (60, 220, 255), seg=14, emit=0.5)
    L.cyl(0.12, 0.08, (0.55, 0.2, 0.05), YEL, seg=14, emit=0.5)
    # inside: floor, backdrop, chute
    B.box((IX * 2, 0.15, IZ * 2), (0, FLOOR_Y - 0.075, 0), (90, 40, 110), bevel=False)
    _tbox(B, (IX * 2, GLASS_Y1 - FLOOR_Y, 0.06), (0, (FLOOR_Y + GLASS_Y1) / 2, -IZ - 0.03), (196, 150, 255),
          {'front': _tex_backdrop()}, 'claw_bdrop', emit=0.25)
    cx, cz = CHUTE
    hx, hz = CHUTE_HW
    B.box((hx * 2, 0.02, hz * 2), (cx, FLOOR_Y + 0.01, cz), (20, 8, 24), bevel=False)
    _pane(B, (0.05, 0.75, hz * 2), (cx - hx, FLOOR_Y + 0.37, cz), alpha=0.3)
    _pane(B, (hx * 2, 0.75, 0.05), (cx, FLOOR_Y + 0.37, cz - hz), alpha=0.3)
    for i in range(4):     # hazard-striped chute rim (yellow/black), reads as THE target
        col = YEL if i % 2 == 0 else INK
        B.box((0.12, 0.16, hz * 2 / 4 + 0.01), (cx - hx, FLOOR_Y + 0.8, cz - hz + hz * 2 * (i + 0.5) / 4), col,
              emit=(0.4 if i % 2 == 0 else 0.0), bevel=False)
        B.box((hx * 2 / 4 + 0.01, 0.16, 0.12), (cx - hx + hx * 2 * (i + 0.5) / 4, FLOOR_Y + 0.8, cz - hz), col,
              emit=(0.4 if i % 2 == 0 else 0.0), bevel=False)
    B.box((0.5, 0.36, 0.05), (cx, GLASS_Y1 - 0.55, cz - hz + 0.05), (255, 60, 90), emit=0.6)       # arrow sign
    B.box((0.3, 0.3, 0.05), (cx, GLASS_Y1 - 0.85, cz - hz + 0.05), (255, 60, 90), rot=(0, 0, 45), emit=0.6)
    # plush heap
    idx = 0
    for gz in range(5):
        for gx in range(8):
            r = _rng(3, idx, 41).random(8)
            idx += 1
            x = -IX + 0.25 + gx * 0.44 + 0.16 * (r[0] - 0.5)
            z = -IZ + 0.25 + gz * 0.52 + 0.16 * (r[1] - 0.5)
            if _in_chute(x, z, 0.3) or abs(x) > IX - 0.2 or abs(z) > IZ - 0.2:
                continue
            y = _heap_h(x, z) - 0.5
            kind = ('teddy', 'teddy', 'bunny', 'duck', 'ball')[int(r[2] * 5) % 5]
            yaw = 60 * (r[3] - 0.5) + (0 if z > -0.5 else 180 * (r[4] > 0.7))
            M = trans(x, y, z) @ mat_trs((0, 0, 0), (yaw, 30 * (r[5] - 0.5), 40 * (r[6] - 0.5)))
            if x > 0.2 and kind == 'duck':
                kind = 'ball'
            if kind == 'teddy':
                B.items.extend(teddy_items(M @ scale_m(0.36), int(r[7] * 4), lod=2))
            else:
                col = [(255, 150, 200), (140, 220, 255), (190, 160, 255), (150, 240, 170)][int(r[7] * 4) % 4]
                _plush(B.sub(M @ scale_m(1.3)), kind, col, idx)
    # dense filler mound under the plush so nothing floats
    B.sph(1.0, (-0.35, FLOOR_Y, 0.0), (200, 120, 220), sc=(1.75, 0.85, 1.2))
    # glass box frame
    for sx in (-1, 1):
        for sz in (-1, 1):
            B.box((0.18, GLASS_Y1 - CAB_TOP, 0.18), (sx * (CW / 2 - 0.09), (CAB_TOP + GLASS_Y1) / 2, sz * (CD / 2 - 0.09)),
                  PINK_HI, emit=0.35)
    B.box((CW, 0.16, 0.18), (0, CAB_TOP + 0.08, CD / 2 - 0.09), PINK_HI, emit=0.3)
    B.box((CW, 0.16, 0.18), (0, GLASS_Y1 - 0.08, CD / 2 - 0.09), PINK_HI, emit=0.3)
    # glass
    _pane(B, (0.04, GLASS_Y1 - CAB_TOP, CD - 0.2), (-CW / 2 + 0.09, (CAB_TOP + GLASS_Y1) / 2, 0))
    _pane(B, (0.04, GLASS_Y1 - CAB_TOP, CD - 0.2), (CW / 2 - 0.09, (CAB_TOP + GLASS_Y1) / 2, 0))
    if not broken:
        _pane(B, (CW - 0.2, GLASS_Y1 - CAB_TOP - 0.2, 0.04), (0, (CAB_TOP + GLASS_Y1) / 2, CD / 2 - 0.09), 0.14)
        for (x, w) in ((-0.9, 0.22), (-0.55, 0.1), (1.1, 0.16)):   # glints
            B.box((w, 2.6, 0.01), (x, 4.0, CD / 2 - 0.06), WHITE, rot=(0, 0, -28), bevel=False, alpha=0.35,
                  cast=False, emit=0.6)
    else:
        S = B.sub(trans(0, 0, CD / 2 - 0.09))
        x0, x1, y0, y1 = -CW / 2 + 0.18, CW / 2 - 0.18, CAB_TOP + 0.16, GLASS_Y1 - 0.16
        teeth = []
        for i in range(9):          # bottom + top teeth
            r = _rng(9, i, 51).random(4)
            xa = x0 + (x1 - x0) * i / 9
            xb = x0 + (x1 - x0) * (i + 1) / 9
            teeth.append(((xa, y0, 0), (xb, y0, 0), (xa + (xb - xa) * r[0], y0 + 0.25 + 0.7 * r[1], 0)))
            if r[2] < 0.7:
                teeth.append(((xa, y1, 0), (xb, y1, 0), (xa + (xb - xa) * r[3], y1 - 0.2 - 0.5 * r[1], 0)))
        for i in range(6):          # side teeth
            r = _rng(9, i, 53).random(4)
            ya = y0 + (y1 - y0) * i / 6
            yb = y0 + (y1 - y0) * (i + 1) / 6
            teeth.append(((x0, ya, 0), (x0, yb, 0), (x0 + 0.2 + 0.45 * r[0], ya + (yb - ya) * r[1], 0)))
            if r[2] < 0.8:
                teeth.append(((x1, ya, 0), (x1, yb, 0), (x1 - 0.2 - 0.45 * r[3], ya + (yb - ya) * r[1], 0)))
        for (a, b, c) in teeth:
            S.tri(a, b, c, (210, 245, 255), alpha=0.55, cast=False, emit=0.3)
            # bright edge line along the broken edge
            _bar(S, b, c, 0.025, WHITE, d=0.02, bevel=False, emit=0.6, cast=False)
        if shards:
            for (p, yaw, s, sh) in _shard_layout():
                _shard(B.sub(trans(*p) @ rot_y(yaw) @ rot_x(-90)), s, sh)
    # gantry: side rails + bridge
    for sx in (-1, 1):
        B.box((0.12, 0.12, CD - 0.3), (sx * (IX - 0.1), GLASS_Y1 - 0.25, 0), CHROME)
    B.box((IX * 2 - 0.2, 0.14, 0.16), (0, GLASS_Y1 - 0.25, CLAW_Z), CHROME)
    # marquee
    B.box((CW + 0.1, 0.12, CD + 0.1), (0, GLASS_Y1 + 0.06, 0), PINK_DEEP)
    _tbox(B, (CW + 0.1, 0.8, CD + 0.1), (0, GLASS_Y1 + 0.52, 0), (255, 70, 170),
          {'front': _tex_marquee(), 'back': _tex_marquee()}, 'claw_marq', emit=0.45)
    B.box((CW + 0.2, 0.1, CD + 0.2), (0, CH - 0.03, 0), PINK_HI, emit=0.3)
    _CLAW_CACHE[key] = B.items
    return B.items


_SHARDS = None


def _shard_layout():
    """Static shard rest positions (local): 26 on the pavement in front + 8 on the heap. (p, yaw, size, shape)."""
    global _SHARDS
    if _SHARDS is None:
        out = []
        for i in range(34):
            r = _rng(17, i, 61).random(6)
            if i < 26:
                p = (-2.0 + 4.0 * r[0], 0.02, CD / 2 + 0.75 + 2.6 * r[1] ** 1.3)
            else:
                x = -1.4 + 2.0 * r[0]
                z = 0.2 + 0.9 * r[1]
                p = (x, _heap_h(x, z) + 0.12, z)
            out.append((p, 360 * r[2], 0.16 + 0.22 * r[3], (r[4], r[5])))
        _SHARDS = out
    return _SHARDS


def _shard(S, s, sh, alpha=0.6):
    S.tri((-s, -s * 0.55, 0), (s * (0.6 + 0.4 * sh[0]), -s * 0.3, 0), (s * (sh[1] - 0.5), s, 0), (205, 242, 255),
          alpha=alpha, cast=False, emit=0.45)


def _claw_rig(B, x, drop, grip, prize, t):
    """Carriage, cable, hub, 3 prongs, optional mini teddy."""
    y_top = GLASS_Y1 - 0.25
    B.box((0.5, 0.26, 0.42), (x, y_top - 0.1, CLAW_Z), (90, 90, 110))
    B.box((0.36, 0.1, 0.3), (x, y_top + 0.07, CLAW_Z), CHROME)
    hub_y = (y_top - 0.55) - drop * ((y_top - 0.55) - (_heap_h(x, CLAW_Z) + 0.55))
    sway = (6.0 * math.sin(3.1 * t) if prize else 2.0 * math.sin(2.3 * t))
    B.cyl(0.03, y_top - 0.2 - hub_y, (x, (y_top - 0.2 + hub_y) / 2, CLAW_Z), (60, 60, 70), seg=8)
    H = B.sub(trans(x, hub_y, CLAW_Z) @ rot_z(sway) @ scale_m(1.3))
    H.cyl(0.2, 0.22, (0, 0, 0), CLAW_GOLD, seg=16, emit=0.25)
    H.cyl(0.12, 0.14, (0, 0.17, 0), CHROME, seg=12)
    open_a = 40 - 32 * _clamp(grip)
    for i in range(3):
        a = math.radians(90 + 120 * i)
        d = _v((math.cos(a), 0, math.sin(a)))
        p0 = d * 0.14 + _v((0, -0.08, 0))
        th = math.radians(open_a)
        p1 = p0 + d * 0.45 * math.sin(th) + _v((0, -0.45 * math.cos(th), 0))
        th2 = math.radians(open_a - 52)
        p2 = p1 + d * 0.38 * math.sin(th2) + _v((0, -0.38 * math.cos(th2), 0))
        _bar(H, p0, p1, 0.1, CLAW_GOLD, d=0.07, emit=0.2)
        _bar(H, p1, p2, 0.08, CLAW_GOLD, d=0.06, emit=0.2)
        H.sph(0.06, tuple(p1), CHROME)
    if prize:
        M = H.M @ trans(0, -1.05, 0) @ rot_y(25) @ rot_z(8 * math.sin(2.6 * t + 0.4)) @ scale_m(0.3)
        B.items.extend(teddy_items(M, 0, lod=1, arms='out'))


def _claw_machine(B, t, kw):
    glass = float(kw.get('glass', 1.0))
    broken = glass < 0.5
    B.items.extend(_xform(_claw_static(broken, kw.get('shards', True)), B.M))
    cl = kw.get('claw', (CLAW_X0 + 0.3, 0.0, 0.3))
    x, drop, grip = float(cl[0]), _clamp(float(cl[1])), _clamp(float(cl[2]))
    _claw_rig(B, x, drop, grip, float(kw.get('prize', 0.0)) > 0, t)
    # chasing marquee bulbs
    nb = 12
    for i in range(nb):
        on = (int(t * 8) + i) % 3 == 0
        col = (255, 250, 200) if on else (255, 170, 220)
        for (y) in (GLASS_Y1 + 0.16, CH - 0.15):
            B.sph(0.06, (-CW / 2 + 0.15 + (CW - 0.3) * i / (nb - 1), y, CD / 2 + 0.08), col,
                  emit=(1.0 if on else 0.5), cast=False)
    if kw.get('glow', True):
        c = _xf(B.M, (0, 4.2, 0.4))
        sc = float(np.linalg.norm(B.M[:3, 1]))
        B.items.append(P.glow(tuple(c), 3.2 * sc, (255, 120, 210), strength=0.22, blend='add'))
    if broken and kw.get('shards', True):
        for j, i in enumerate((2, 9, 17)):
            p, _, _, _ = _shard_layout()[i]
            B.items.extend(P.sparkle(tuple(_xf(B.M, (p[0], p[1] + 0.1, p[2]))), 0.35, t + 0.3 * j))


def _claw_world(pos, yaw):
    return mat_trs(pos, (yaw, 0, 0))


def claw_demo(t_local, pos, yaw):
    t = float(t_local)
    x0, x1 = -0.95, CHUTE[0] - 0.55
    if t <= -0.6:
        x, drop, grip, prize = x0, 1.0, 1.0, 1
    elif t <= 0.0:
        x, drop, grip, prize = x0, _ease(-t / 0.6), 1.0, 1
    elif t <= 1.0:
        u = _ease(t / 1.0)
        x, drop, grip, prize = x0 + (x1 - x0) * u, 0.0, 1.0, 1
    else:
        x, drop, grip, prize = x1, 0.0, 1.0 - _ease((t - 1.0) / 0.12), 0
    items = prop('claw_machine', pos=pos, rot=(yaw, 0, 0), t=t, claw=(x, drop, grip), prize=prize)
    if t > 1.0:
        M = _claw_world(pos, yaw)
        y_top = GLASS_Y1 - 0.25
        hub_y = y_top - 0.55
        y0 = hub_y - 1.05
        tt = t - 1.0
        land_y = _heap_h(x1, CLAW_Z) - 0.2
        g = 14.0
        tl = math.sqrt(2 * (y0 - land_y) / g)
        if tt < tl:
            p = (x1, y0 - 0.5 * g * tt * tt, CLAW_Z)
            rz = 40 * tt / tl
        else:
            u = tt - tl
            hop = 0.3 * max(0.0, math.sin(math.pi * min(1.0, u / 0.3))) if u < 0.3 else 0.0
            roll = _ease(min(1.0, u / 0.7))
            xr = x1 - 0.45 * roll
            p = (xr, _heap_h(xr, CLAW_Z) - 0.2 + hop, CLAW_Z)
            rz = 40 + 50 * roll
        Mt = M @ trans(*p) @ rot_y(25) @ rot_z(rz) @ scale_m(0.32)
        items += teddy_items(Mt, 0, lod=1, arms='out')
    return items


def kick_glass(pos, yaw, t):
    t = float(t)
    if t < 0:
        return []
    M = _claw_world(pos, yaw)
    B = _B(M)
    out = []
    g = 18.0
    for i, (p1, yaw1, s, sh) in enumerate(_shard_layout()):
        r = _rng(17, i, 71).random(6)
        p0 = _v((-1.55 + 3.1 * r[0], CAB_TOP + 0.2 + 3.0 * r[1], CD / 2 - 0.09))
        # pull starts toward the impact point a little (crack radiates from the kick)
        p0 = p0 + (_v(KICK_PT) - p0) * 0.25
        T = 0.45 + 0.5 * r[2]
        p1v = _v(p1)
        if t >= T:
            S = B.sub(trans(*p1v) @ rot_y(yaw1) @ rot_x(-90))
            _shard(S, s, sh)
            continue
        v = (p1v - p0 - 0.5 * _v((0, -g, 0)) * T * T) / T
        p = p0 + v * t + 0.5 * _v((0, -g, 0)) * t * t
        ax = _unit(_v((r[3] - 0.5, r[4] - 0.5, r[5] - 0.5)) + 1e-3)
        Rm = mat_trs((0, 0, 0), (yaw1, 0, 0)) @ rot_x(-90) @ _axis_rot(ax, 900 * (T - t))
        _shard(B.sub(trans(*p) @ Rm), s, sh, alpha=0.7)
    if t < 0.3:
        c = tuple(_xf(M, (KICK_PT[0], KICK_PT[1] + 0.2, KICK_PT[2] + 0.3)))
        out.append(P._bb(c, 3.0 * (0.5 + 3 * t), _flash_img(), ('glow', (255, 255, 255)), alpha=1 - t / 0.3,
                         blend='add'))
        k = min(1.0, t / 0.05) * (1.0 if t < 0.2 else max(0.0, 1 - (t - 0.2) / 0.1))
        out.append(P._bb(c, 1.8 * k + 0.01, _star_img(), ('istar', STAR_Y), roll=15 + 60 * t, blend=None))
    out.extend(P.burst(tuple(_xf(M, KICK_PT)), t, n=20, color=(210, 245, 255), speed=6.0, gravity=8.0))
    return B.items + out


def crawl_in(pos, yaw, t=0.0):
    import avatar as A
    M = _claw_world(pos, yaw)
    feet = _xf(M, (0.15, FLOOR_Y + 0.15, CD / 2 + 2.0))
    p = A.crawl({'pos': tuple(feet), 'yaw': float(yaw) + 180.0}, t=t, speed=1.6)
    p['head_pitch'] = -20
    p['face'] = 'stern'
    return p


# =================================================================== ARCADE
AW, AH, AD = 18.0, 7.0, 2.8
DOOR_W, DOOR_H = 5.2, 5.0
PAVE_D = 6.6
_ARC = None


def _arcade_static():
    global _ARC
    if _ARC is not None:
        return _ARC
    B = _B(np.eye(4))
    # pavement
    _tbox(B, (AW + 2.0, 0.1, PAVE_D), (0, 0.05, PAVE_D / 2), PAVE, {'top': _tex_pave(AW + 2.0, PAVE_D)},
          'arc_pave', cast=False)
    B.box((AW + 2.0, 0.14, 0.25), (0, 0.07, PAVE_D - 0.12), (190, 184, 176), bevel=False, cast=False)
    # plinth
    B.box((AW + 0.4, 0.35, AD + 0.2), (0, 0.175, -AD / 2), (110, 70, 190))
    hw = DOOR_W / 2
    # wall blocks: left, right, above door
    sideW = AW / 2 - hw
    for sx in (-1, 1):
        B.box((sideW, AH, AD), (sx * (hw + sideW / 2), AH / 2, -AD / 2), TURQ)
    B.box((DOOR_W, AH - DOOR_H, AD), (0, DOOR_H + (AH - DOOR_H) / 2, -AD / 2), TURQ)
    B.box((DOOR_W, DOOR_H, 0.2), (0, DOOR_H / 2, -AD + 0.1), (40, 26, 76))          # interior back wall
    # interior liners (dark), floor, neon, cabinets
    for sx in (-1, 1):
        B.box((0.05, DOOR_H, AD - 0.2), (sx * (hw - 0.03), DOOR_H / 2, -AD / 2 - 0.1), (52, 34, 96), bevel=False)
    B.box((DOOR_W, 0.05, AD - 0.2), (0, DOOR_H - 0.03, -AD / 2 - 0.1), (30, 20, 60), bevel=False)
    _tbox(B, (DOOR_W, 0.04, AD), (0, 0.37, -AD / 2), (50, 40, 90), {'top': _tex_checker()}, 'arc_floor')
    B.box((DOOR_W - 0.4, 0.12, 0.08), (0, DOOR_H - 0.45, -AD + 0.25), (255, 80, 200), emit=1.0, cast=False)
    B.box((0.1, 2.6, 0.08), (-hw + 0.3, 2.6, -AD + 0.25), (90, 230, 255), emit=1.0, cast=False)
    B.box((0.1, 2.6, 0.08), (hw - 0.3, 2.6, -AD + 0.25), (90, 230, 255), emit=1.0, cast=False)
    for i, (x, scr) in enumerate(((-1.5, (80, 230, 255)), (0.0, (255, 120, 220)), (1.5, (255, 220, 80)))):
        z = -AD + 0.9
        B.box((1.1, 2.6, 0.9), (x, 0.35 + 1.3, z), (24, 18, 48))
        B.box((0.9, 0.7, 0.05), (x, 2.3, z + 0.47), scr, emit=1.0, rot=(0, -10, 0))
        B.box((1.0, 0.25, 0.4), (x, 1.5, z + 0.55), (60, 40, 100))
        B.sph(0.09, (x - 0.2, 1.7, z + 0.6), (255, 60, 80), emit=0.6)
        B.box((1.1, 0.3, 0.92), (x, 3.1, z), scr, emit=0.8)
    # open doors (glass in a yellow frame), swung outward ~70 deg
    for sx in (-1, 1):
        D = B.sub(trans(sx * hw, 0.35, 0.05) @ rot_y(sx * 72))
        dw = hw - 0.05
        D.box((0.16, DOOR_H - 0.4, 0.16), (-sx * 0.08, (DOOR_H - 0.4) / 2, 0), YEL)
        D.box((0.16, DOOR_H - 0.4, 0.16), (-sx * (dw - 0.08), (DOOR_H - 0.4) / 2, 0), YEL)
        D.box((dw, 0.22, 0.16), (-sx * dw / 2, DOOR_H - 0.5, 0), YEL)
        D.box((dw, 0.4, 0.16), (-sx * dw / 2, 0.2, 0), YEL)
        D.box((dw - 0.25, DOOR_H - 1.1, 0.04), (-sx * dw / 2, (DOOR_H - 0.4) / 2 + 0.05, 0), GLASS, alpha=0.3,
              cast=False, emit=0.2)
        D.box((0.5, 0.14, 0.1), (-sx * (dw - 0.45), 2.3, 0.1), CHROME)
    # door frame trim
    B.box((0.35, DOOR_H + 0.3, 0.3), (-hw - 0.1, (DOOR_H + 0.3) / 2, 0.05), YEL)
    B.box((0.35, DOOR_H + 0.3, 0.3), (hw + 0.1, (DOOR_H + 0.3) / 2, 0.05), YEL)
    B.box((DOOR_W + 0.55, 0.35, 0.3), (0, DOOR_H + 0.15, 0.05), YEL)
    # posters in neon frames (display windows)
    for i, sx in enumerate((-1, 1)):
        x = sx * 6.0
        B.box((4.0, 3.9, 0.18), (x, 2.75, 0.05), PURPLE_LO)
        _tbox(B, (3.5, 3.4, 0.05), (x, 2.75, 0.15), NAVY, {'front': _tex_poster(i)}, ('arc_poster', i), emit=0.55)
        B.box((4.3, 0.28, 0.5), (x, 0.75, 0.2), YEL)                                # sill
    # pilasters + checker base strip
    for x in (-AW / 2 + 0.25, -3.9, 3.9, AW / 2 - 0.25):
        B.box((0.5, AH, 0.3), (x, AH / 2, 0.05), TURQ_HI)
    for i in range(18):
        B.box((1.0, 0.5, 0.06), (-AW / 2 + 0.5 + i, 0.6, 0.03), (WHITE if i % 2 else PURPLE), bevel=False)
    # cornice + parapet
    B.box((AW + 0.6, 0.45, AD + 0.4), (0, AH + 0.2, -AD / 2 + 0.1), PURPLE)
    B.box((AW + 0.2, 0.3, AD), (0, AH + 0.55, -AD / 2), TURQ_LO)
    # big sign board
    SW_, SH_ = 13.0, 2.6
    _tbox(B, (SW_, SH_, 0.35), (0, AH + 0.2 + SH_ / 2 + 0.1, 0.25), PURPLE, {'front': _tex_sign()}, 'arc_sign',
          emit=0.3)
    B.box((SW_ + 0.3, SH_ + 0.3, 0.25), (0, AH + 0.2 + SH_ / 2 + 0.1, 0.1), INK)
    for sx in (-1, 1):
        B.box((0.3, 1.4, 0.3), (sx * 4.5, AH + 0.5, 0.1), (70, 70, 90))
    # awning: stripes sloping out, scallops
    n = 18
    A0, A1, OUT = 5.75, 5.15, 1.8
    slope = math.degrees(math.atan2(A0 - A1, OUT))
    for i in range(n):
        x = -AW / 2 + (i + 0.5) * AW / n
        if abs(x) < hw + 0.2 and False:
            continue
        col = YEL if i % 2 == 0 else (150, 80, 230)
        L = math.hypot(OUT, A0 - A1)
        B.box((AW / n + 0.01, 0.1, L), (x, (A0 + A1) / 2, OUT / 2 + 0.1), col, rot=(0, slope, 0), bevel=False)
        B._add({'kind': 'cyl', 'radius': AW / n / 2, 'height': 0.1, 'segments': 14, 'color': col,
                'm': B.M @ mat_trs((x, A1 - 0.02, OUT + 0.1), (0, 90, 0))}, None)
    B.box((AW + 0.2, 0.25, 0.25), (0, A0 + 0.05, 0.15), (150, 80, 230))
    # neon stars on the wall above the awning
    for sx in (-1, 1):
        B.box((0.9, 0.9, 0.1), (sx * 7.8, 6.4, 0.08), (255, 90, 200), rot=(0, 0, 45), emit=0.9, cast=False)
    _ARC = B.items
    return _ARC


def _arcade(B, t, kw):
    B.items.extend(_xform(_arcade_static(), B.M))
    SW_, SH_ = 13.0, 2.6
    yc = AH + 0.2 + SH_ / 2 + 0.1
    pts = []
    nx, ny = 22, 5
    for i in range(nx):
        x = -SW_ / 2 - 0.05 + (SW_ + 0.1) * i / (nx - 1)
        pts += [(x, yc + SH_ / 2 + 0.05), (x, yc - SH_ / 2 - 0.05)]
    for j in range(1, ny - 1):
        y = yc - SH_ / 2 + SH_ * j / (ny - 1)
        pts += [(-SW_ / 2 - 0.05, y), (SW_ / 2 + 0.05, y)]
    for k, (x, y) in enumerate(pts):
        on = (int(t * 6) + k) % 4 < 2
        B.sph(0.11, (x, y, 0.45), (255, 248, 190) if on else (255, 200, 120), emit=1.0 if on else 0.35, cast=False)


# =================================================================== prop() + registration
_BUILDERS = {'claw_machine': _claw_machine, 'teddy': _teddy, 'hoop': _hoop, 'basketball': _basketball,
             'arcade': _arcade}
assert set(_BUILDERS) == set(PROP_NAMES)


def prop(name, m=None, pos=None, rot=(0, 0, 0), scale=1.0, t=0.0, **kw):
    """Items for prop `name` (see module docstring), placed by 4x4 m or pos/rot(yaw,pitch,roll), scaled."""
    if name not in _BUILDERS:
        try:
            import props_pt as PT
            return PT.prop(name, m=m, pos=pos, rot=rot, scale=scale, t=t, **kw)
        except ImportError:
            return P.prop(name, m=m, pos=pos, rot=rot, scale=scale, t=t, **kw)
    B = _B(_place(m, pos, rot, scale))
    _BUILDERS[name](B, float(t), kw)
    return B.items


for _n, _f in _BUILDERS.items():
    P._BUILDERS.setdefault(_n, _f)


# =================================================================== landmarks + cameras
ARCADE_POS = (-30.0, 0.0, -56.0)
PLAY = {
    'arcade': ARCADE_POS,
    'claw': (-36.0, 0.1, -52.6),
    'grandma_kick': (-36.5, 0.1, -49.85),
    'worker': (-37.6, 0.1, -50.1),
    'walk_from': (-33.0, 0.0, -48.0),
    'walk_to': (-19.0, 0.0, -48.0),
    'hoop': (1.5, 0.0, -6.6),
    'milo_dunk': (1.5, 0.0, -3.0),
    'milo_side': (4.8, 0.0, -5.0),
    'milo_flat': (4.4, 0.0, 0.4),
    'kevin_from': (1.5, 0.0, -1.67),
    'kevin_walk': (3.2, 0.0, 3.6),
}
PLAY['yaw'] = {
    'arcade': 0.0, 'claw': 0.0, 'grandma_kick': 180.0, 'worker': 70.0, 'walk_from': 90.0, 'walk_to': 90.0,
    'hoop': 0.0, 'milo_dunk': 180.0, 'milo_side': -20.0, 'milo_flat': 180.0, 'kevin_from': 180.0,
    'kevin_walk': -162.0,
}
CAMS = {
    'claw': {'pos': (-27.6, 4.9, -42.8), 'target': (-35.3, 4.4, -52.6), 'fov': 40},
    'kick': {'pos': (-51.0, 3.0, -46.0), 'target': (-36.6, 3.6, -50.8), 'fov': 34},
    'crawl': {'pos': (-29.8, 3.6, -40.6), 'target': (-35.8, 3.9, -51.4), 'fov': 40},
    'bears': {'pos': (-16.5, 2.6, -45.6), 'target': (-33.0, 8.6, -48.4), 'fov': 54},
    'hoop_wide': {'pos': (3.2, 3.4, 12.6), 'target': (3.1, 3.7, -5.4), 'fov': 40},
    'rim': {'pos': (2.6, 6.9, 3.4), 'target': (1.5, 3.5, -5.3), 'fov': 36},
    'flop': {'pos': (-5.2, 0.7, -2.6), 'target': (1.5, 3.5, -4.4), 'fov': 56},
    'flat': {'pos': (-3.6, 3.0, 5.6), 'target': (2.8, 1.6, -3.0), 'fov': 46},
    'shatter': {'pos': (5.2, 2.6, 4.8), 'target': (1.4, 2.8, -5.6), 'fov': 46},
}
