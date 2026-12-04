"""set_extra.py - two small self-contained sets for "In This Town, Our Sun Is Your Phone Battery".  Owner: SET-A.

    S05  THE FLASHLIGHT LOT  - the neighbour spent everything on flashlights: his house is GONE (bare concrete
         foundation, no walls, no roof, one lonely door frame + door + welcome mat still standing, a toilet and an
         armchair left in the open, stairs going up to nothing), and ~400 chunky toy flashlights everywhere.
    S06  THE CAFE            - small cosy bright coffee-shop interior (counter, espresso machine, cake stand, cup
         shelves, squiggle menu board, wall clock with movable hands, big window onto blue sky, two tables).

CONTRACT
    flash_lot_items(t=0.0, on=1.0) -> [items]
        static part cached (never mutate it) + the flashlights / lenses / beams / halos built per call.
        on 0..1 = how many flashlights are lit: they click on in a WAVE FROM LEFT TO RIGHT across the frame
        (world -X -> +X; both cameras look toward -Z). on=0 all dark, on=1 all lit. A light pops on over
        ~0.03 of `on` (lens flashes slightly over-bright for a moment). t (seconds) only adds a tiny beam
        shimmer. flash_threshold(x) -> the `on` value at which the light at world x clicks on (to sync clicks).
    FLASH                -> landmarks (world xyz) + FLASH['yaw'][name] + numbers
    FLASH_CAMS           -> {'medium', 'wide', 'low_hero', 'door_gag'} camera dicts {'pos','target','fov'}
    flash_look(center=None, radius=34, t=0.0) -> {'sky','light','post','fog','shadows'}
        dim red-tinted 20 %-battery evening (faces stay readable; the flashlights do the work).

    cafe_items(t=0.0, hours=None, mug=False, pot=None) -> [items]
        static room cached + per call: the clock hands (hours, float; default 12.25 + t / 3600, i.e. real time from
        12:15), a slow steam wisp on the espresso machine (t). mug=True adds a simple stand-in mug at CAFE['mug']
        (use props2 'mug' when it exists). pot is ignored (reserved).
    clock_items(hours) -> [items]   just the two clock hands at `hours` (12.0 = noon; 13.5 = half past one);
        whirl them by animating hours (e.g. hours = 12.25 + 6 * ease(k) for "lunch -> sunset").
    CAFE                 -> landmarks + CAFE['yaw'][name] + numbers (see below)
    CAFE_CAMS            -> {'pour_medium', 'stream_close', 'wide', 'clock_close', 'walk_side'}
    cafe_look(lowpower=0.0, dusk=0.0, center=None, radius=20) -> {'sky','light','post','shadows'}
        bright warm interior. lowpower 1.0 = warm yellow dimmer tint (Low Power Mode). dusk 0..1 turns the sky
        seen through the window from noon blue to sunset orange (the "since lunch" time-lapse).

======================================================================================================== S05
LAYOUT (Y up, ground y=0, 1 unit ~ 1 stud, yaw 0 faces +Z = toward the street / both cameras)
    Street along X: road z 3..11 (centre z 7), kerbs z 2.7..3.0 / 11.0..11.3 (top 0.22), sidewalk z 0.5..2.7 (top
    0.08). The neighbour's LOT is x -8.7..8.7: front lawn z -7..0.5 with a path from the door to the sidewalk, a
    kerbside mailbox at x 6.4. The FOUNDATION SLAB (pale concrete, top y = FLASH['slab_y'] = 0.6) covers x -8..8,
    z -19..-7 with faint darker strips where the walls used to be (a floor plan of the missing house), pipe stubs,
    a little staircase that climbs 6 steps up to nothing (back-left), the TOILET (back-right, on a bath mat), an
    ARMCHAIR + side table + rug (left), and the LONELY DOOR FRAME + closed door at the front edge (x -4.6, z -7.1)
    with a WELCOME MAT in front of it and two steps down to the lawn path.
    Neighbours' normal houses: x -17 (sky-blue 2-storey, red roof) and x +17 (pink 2-storey, blue roof), fronts at
    z -7, warm lit windows (they still have walls AND power). Picket fences at x +-8.7 and along the front, trees,
    a back board fence at z -30, open sky behind the lot (nothing fills the gap where his house was).
    FLASHLIGHTS (~400, every one a chunky toy torch: coloured body + wider head + glowing lens):
        two TOWERS (3 wide x 12 high log piles, lenses to +Z) at x -3.5 and +3.9, z -13.6, ~9.8 tall, flanking him
        two narrower back towers (x -1.9 / 2.6, z -16), lens PYRAMIDS behind him (z -16.6), two side pyramids (lenses facing outwards to +-X/+Z)
        random PILES (front-left, front-right, back-right), a low pile in front of him (the medium's foreground)
        a RING of upright torches around his sides tilted outward (beams fan up), 4 wooden POSTS with torches taped
        on (silver tape bands), 2 kitchen CHAIRS with torches taped to them, torches on the armchair, the
        toilet lid and the door frame. ~60 of them throw soft additive beams up / out into the sky, fanning to
        the SIDES so the sky strip in the wide stays mostly open.
LANDMARKS (FLASH; all stand points carry their surface height)
    'neighbor_stand' (0.3, 0.6, -11.4) yaw 0   the proud neighbour, in the middle of the fortress (on the slab)
    'door' (-4.6, 0.6, -7.1)  door frame centre at sill;  'mat' (-4.6, 0.6, -6.2) the welcome mat;
    'toilet' (5.6, 0.6, -17.0) yaw -20;  'armchair' (-6.2, 0.6, -11.2) yaw 35 (seat top y 2.25);
    'stairs_top' (-6.4, 4.2, -18.2) top of the stairs to nowhere;  'mailbox' (6.4, 0, 0.0);
    'milo_sidewalk' (-3.0, 0.08, 1.6) yaw 180 (a kid looking at the lot from the sidewalk, back to camera);
    'slab' (0, 0.6, -13) centre; 'slab_rect' (x0, z0, x1, z1) = (-8, -19, 8, -7); 'slab_y' 0.6; 'sun_px' (540, 320)
CAMERAS (FLASH_CAMS, tuned for 1080x1920 with the neighbour at 'neighbor_stand')
    'medium'   b1: neighbour waist-up centred (face ~270 px, face centre (540, 1000)), the two towers framing him,
               the lens wall behind him, the low pile in the foreground. Caption band 480-700 = tower tops/beams.
    'wide'     b2: the reveal from the street: the whole slab + door frame + both normal neighbour houses at the
               frame edges, the neighbour small but clear in the middle (face ~(555, 980)). Sky strip 170-470 open sky
               (aim the battery sun at pixel (540, 320) with set_phone.aim_dir(cam, 540, 320)).
    'low_hero' extra: low heroic angle on him with beams over his head.
    'door_gag' extra: the lonely door frame + mat in front, him and the fortress behind.
POSE RECIPES (cast 'neighbor'; pos y = slab top 0.6)
    proud, "hands on hips" (rigid blocky arms bent out and back so the fists sit at the hips):
        {'pos': FLASH['neighbor_stand'], 'yaw': 0, 'face': 'smug', 'arm_l': (-20, 14), 'arm_r': (-20, 14),
         'head_pitch': -6}
    beat b2 dead-still deadpan: same pose with 'face': 'smug' kept (or 'deadpan') - do not move.
    holding a flashlight up like a torch: {'pos': ..., 'arm_r': (165, 6), 'prop_r': 'flashlight' (props2)}
    sitting in the armchair: avatar.sit({'pos': (-6.2, 0, -11.2), 'yaw': 35}, seat_y=2.25)
ITEMS: 419 torches. static 322 + dynamic = 1597 at on=1, 1403 at on=0 (+ ~15 for the neighbour). Warm 1080x1920
    render ~0.4-0.55 s (4 shared cores, beams + halos ~0.1 s of that).

======================================================================================================== S06
LAYOUT (floor y=0; the room is x -14..14 (28 wide), z -12..14 (26 deep), ceiling y 12.5; keep cameras at
    |x| < 13.5, z -11.5..13.5, y 0.5..12: outside that the camera is inside a wall = one flat colour)
    BACK WALL z=-12: cup SHELVES (x -13..-8.4), big WINDOW (opening x -7.2..3.2, y 3.4..11.6, white frame, one
    mullion at x -0.75 + a low rail, no glass, red/white awning edge outside, blue sky + lawn, hedge, trees and two
    houses outside), MENU BOARD (x 4.3..10.1, y 6.9..10.7, chalk squiggles + cup icons, no text), the WALL CLOCK
    (CAFE['clock'] = (11.4, 9.0, -11.55), face radius 1.25, faces +Z), a jar shelf under the menu, a back counter
    (x 4..13.6, top y 3.0) with a grinder + cup stack.
    COUNTER along X: x -8..8, z -3.6..-1.4 (front face z = -1.4), white marble top at y = CAFE['counter_top'] = 2.8.
    On it: ESPRESSO MACHINE (x -4.9, red + chrome, group heads, gauge, cups on top, steam wisp), CAKE STAND with a
    glass dome (x 6.3), tip jar, napkin box, sugar jar, a little card. Teal pendant lamps hang in front of the
    counter (bulb y ~8.65) and over table A. The suit man stands BEHIND the counter facing +Z; the walker passes
    behind him (z -8.4) in front of the window. Two round tables: A (-8.6, 0, 4.4) with chairs (-8.6, 2.4) facing +Z
    and (-8.6, 6.4); B (7.8, 0, 6.2) with chairs at x 5.8 / 9.8. Plants, coat stand, entry door (right wall z 6),
    a framed picture (left wall), two-tone diamond tile floor, teal wainscot with wood rail, warm peach walls.
LANDMARKS (CAFE)
    'pour_stand'  (0.0, 0.0, -4.3) yaw 0       the suit man's feet behind the counter (faces the cameras)
    'counter_top' 2.8;  'counter_front' -1.4;  'counter_rect' (x0, z0, x1, z1)
    'mug'         (3.73, 2.8, -2.81)           bottom centre of the mug (props2 'mug', 0.9 tall, handle +X)
    'mug_rim'     (3.73, 3.7, -2.81)
    'spout'       (3.727, 4.924, -2.806)       props2 coffee_pot spout tip in the pour pose: gap to the rim 1.22
    'pot_hold'    (2.345, 4.978, -3.048)       right fist in the pour pose = the pot's grip (props2 origin)
    'pot_rot'     (30, 0, -40)                 pot rotation (yaw, pitch, roll) that puts its spout on 'spout'
    'walk_a' (-12, 0, -8.4) -> 'walk_b' (12, 0, -8.4), yaw 90: brisk citizen BEHIND him (in front of the window)
    'walk_front_a' (12, 0, 1.2) -> 'walk_front_b' (-12, 0, 1.2), yaw -90 (alt path in front of the counter)
    'customer_a'  (-8.6, 0, 2.4) yaw 0, seat top CAFE['seat_y'] = 2.1 (table A in front of her, faces cameras)
    'customer_b'  (-6.4, 0, 0.2) yaw 200, standing at the counter's left end waiting (3/4 to camera)
    'fly'         (-3.5, 7.8, 1.5) where the fly enters;  'nose' (0.29, 4.4, -3.59) his nose tip in the pour pose
    'clock' (11.4, 9.0, -11.55), 'clock_r' 1.25;  'window_center' (-2.0, 7.5, -12.0); 'window_rect' (x0,y0,x1,y1)
    'espresso' (-4.9, 2.8, -2.7); 'cake' (6.3, 2.8, -2.6); 'room' (x0, z0, x1, z1, ceiling)
    'window_dir'  unit world direction that puts the battery sun inside the window for CAFE_CAMS['pour_medium']
                  (pixel (520, 400)): battery_sun(cam, 34, t, dir=CAFE['window_dir'], size=0.5, state='lowpower').
    'sun_px'      per camera, a pixel inside the window clear of the mullion:  dir = set_phone.aim_dir(cam,
                  *CAFE['sun_px'][name]) (or set_extra.pixel_dir, same maths). size 0.45-0.55 fits the panes.
CAMERAS (CAFE_CAMS, 1080x1920, with the pour pose)
    'pour_medium'  man + pot + mug: face ~265 px at (257, 982), spout (868, 931), mug (868, 1120-1305); window
                   with the sun upper-left, menu board upper-right (caption band = window / menu: no key action).
    'stream_close' the 1.22 gap: spout y 874 -> rim y 1472 (~600 px of the subject zone), window sky behind it so
                   the brown stream reads; the mug body runs off the bottom. His face is out of frame (pot in front).
    'wide'         room from the front-right: him in the middle (face y ~925), pot + mug, espresso, cake, window,
                   shelves, pendants; table B corner in the foreground (below y 1540).
    'clock_close'  the wall clock big in the upper-middle (clock centre ~ (536, 853)) for the whirl.
    'walk_side'    from the left-front: window behind him, the walker crossing in front of the window.
POSE RECIPES (any style; e.g. dict(cast.STYLES['town2'], boots=None) until 'suit' exists)
    pouring (slow-mo) = set_extra.POUR_POSE:
        {'pos': (0, 0, -4.3), 'yaw': 0, 'arm_r': (128, 28), 'arm_l': (6, 4), 'head_pitch': 12, 'head_yaw': 22,
         'face': 'bored', 'blink': 0.5}
        pot:    props2.prop2('coffee_pot', pos=CAFE['pot_hold'], rot=CAFE['pot_rot'], fill=0.5)
        mug:    props2.prop2('mug', pos=CAFE['mug'], fill=0.3)
        stream: props2.stream(CAFE['spout'], CAFE['mug_rim'])
        (pot_hold / spout were computed for style scale 1.0; a style with another 'scale' moves the fist:
         recompute with avatar.hand_matrix(style, POUR_POSE, 'r') and pot = that matrix's origin.)
    walker: avatar.walk({'pos': lerp(walk_a, walk_b, k), 'yaw': 90}, t, speed=1.8)
    customer_a seated: avatar.sit({'pos': CAFE['customer_a'], 'yaw': 0}, seat_y=CAFE['seat_y'])
ITEMS: static 308 + clock hands 3 + steam 3 = 314 (+ ~40 per avatar, + pot/mug/stream ~30).
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m

I4 = np.eye(4)


# ---------------------------------------------------------------- item helpers
def _box(out, M, size, pos, color, rot=(0, 0, 0), bevel=True, **kw):
    it = {'kind': 'box', 'size': tuple(float(s) for s in size), 'm': M @ mat_trs(pos, rot),
          'color': tuple(int(c) for c in color), 'bevel': bevel}
    it.update(kw)
    out.append(it)
    return it


def _cyl(out, M, r, h, pos, color, rot=(0, 0, 0), seg=16, **kw):
    it = {'kind': 'cyl', 'radius': float(r), 'height': float(h), 'segments': seg, 'm': M @ mat_trs(pos, rot),
          'color': tuple(int(c) for c in color)}
    it.update(kw)
    out.append(it)
    return it


def _sph(out, M, r, pos, color, sc=(1, 1, 1), **kw):
    it = {'kind': 'sphere', 'radius': float(r), 'm': M @ trans(*pos) @ scale_m(*sc),
          'color': tuple(int(c) for c in color)}
    it.update(kw)
    out.append(it)
    return it


def _shade(c, k):
    return tuple(int(max(0, min(255, v * k))) for v in c)


def _mixc(a, b, k):
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def _rng(seed, idx=0):
    return np.random.default_rng([int(seed), int(idx)])


def _unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else np.array([0.0, 1.0, 0.0])


def _axis_m(pos, d, spin=0.0):
    """4x4 placing local +Y along unit direction d at pos (spin = extra roll about that axis, degrees)."""
    y = _unit(d)
    a = np.array([0.0, 1.0, 0.0]) if abs(y[1]) < 0.92 else np.array([1.0, 0.0, 0.0])
    x = _unit(np.cross(a, y))
    z = np.cross(x, y)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = x, y, z
    M[:3, 3] = pos
    if spin:
        M = M @ rot_y(spin)
    return M


def _dir(yaw, pitch):
    """Unit direction from yaw (0 = +Z, 90 = +X) and pitch (+ = up), degrees."""
    y, p = math.radians(yaw), math.radians(pitch)
    return np.array([math.sin(y) * math.cos(p), math.sin(p), math.cos(y) * math.cos(p)])


# ---------------------------------------------------------------- textures (no text anywhere)
_TEX = {}
_CLEAR = Image.new('RGBA', (2, 2), (0, 0, 0, 0))
_FACES = ('front', 'back', 'left', 'right', 'top', 'bottom')


def _all_faces(tex):
    return {f: tex.get(f, _CLEAR) for f in _FACES}


def _tbox(out, size, pos, color, img, key, rot=(0, 0, 0), faces=('top',), M=I4, **kw):
    it = {'kind': 'box', 'size': tuple(float(s) for s in size), 'm': M @ mat_trs(pos, rot),
          'color': tuple(int(c) for c in color), 'bevel': False, 'tex': _all_faces({f: img for f in faces}),
          'tex_key': key}
    it.update(kw)
    out.append(it)
    return it


def _tex_beam():
    """Soft tapered light cone: narrow + bright at the bottom (lens), wide + faded at the top."""
    if 'beam' not in _TEX:
        W, H = 96, 256
        yy, xx = np.mgrid[0:H, 0:W].astype(float)
        v = 1.0 - (yy + 0.5) / H                 # 0 at the bottom row (lens), 1 at the top
        u = ((xx + 0.5) / W) * 2 - 1
        hw = 0.16 + 0.84 * v
        a = np.clip(1 - np.abs(u) / hw, 0, 1) ** 1.6
        a *= (1 - v) ** 1.25 * np.clip(v * 14, 0, 1)
        img = np.zeros((H, W, 4), np.uint8)
        img[..., :3] = 255
        img[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
        _TEX['beam'] = Image.fromarray(img, 'RGBA')
    return _TEX['beam']


def _tex_halo():
    if 'halo' not in _TEX:
        N = 96
        yy, xx = np.mgrid[0:N, 0:N].astype(float)
        r = np.hypot((xx + 0.5) / N * 2 - 1, (yy + 0.5) / N * 2 - 1)
        a = np.clip(1 - r, 0, 1) ** 2.4
        img = np.zeros((N, N, 4), np.uint8)
        img[..., :3] = 255
        img[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
        _TEX['halo'] = Image.fromarray(img, 'RGBA')
    return _TEX['halo']


def _tex_concrete(w, d):
    key = ('concrete', w, d)
    if key not in _TEX:
        ppu = 24
        W, H = int(w * ppu), int(d * ppu)
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        rng = _rng(501, 0)
        for _ in range(int(W * H / 90)):
            x, y = int(rng.integers(0, W)), int(rng.integers(0, H))
            g = int(rng.integers(0, 2))
            dr.point((x, y), fill=(255, 255, 255, 40) if g else (60, 60, 70, 40))
        # a few hairline cracks
        for i in range(5):
            r = _rng(502, i)
            x, y = float(r.uniform(0, W)), float(r.uniform(0, H))
            pts = [(x, y)]
            for _k in range(6):
                x += float(r.uniform(-14, 14))
                y += float(r.uniform(-14, 14))
                pts.append((x, y))
            dr.line(pts, fill=(90, 90, 100, 70), width=1)
        # control joints every 4 units
        for gx in range(4, int(w), 4):
            dr.line([(gx * ppu, 0), (gx * ppu, H)], fill=(120, 120, 128, 60), width=2)
        for gz in range(4, int(d), 4):
            dr.line([(0, gz * ppu), (W, gz * ppu)], fill=(120, 120, 128, 60), width=2)
        _TEX[key] = im
    return _TEX[key]


def _tex_mat():
    if 'mat' not in _TEX:
        W, H = 192, 112
        im = Image.new('RGBA', (W, H), (196, 132, 70, 255))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([6, 6, W - 7, H - 7], radius=10, outline=(120, 70, 36, 255), width=5)
        # a heart and a little house icon (no text)
        d.polygon([(70, 40), (96, 40), (96, 74), (70, 74)], fill=(120, 70, 36, 255))
        d.polygon([(64, 42), (83, 24), (102, 42)], fill=(200, 50, 50, 255))
        cx, cy = 132, 50
        d.ellipse([cx - 14, cy - 12, cx, cy + 2], fill=(220, 60, 70, 255))
        d.ellipse([cx - 2, cy - 12, cx + 12, cy + 2], fill=(220, 60, 70, 255))
        d.polygon([(cx - 14, cy - 3), (cx + 12, cy - 3), (cx - 1, cy + 16)], fill=(220, 60, 70, 255))
        _TEX['mat'] = im
    return _TEX['mat']


# ======================================================================================== S05 FLASHLIGHT LOT
SLAB_Y = 0.6
SLAB = (-8.0, -19.0, 8.0, -7.0)          # x0, z0, x1, z1
LOT_X = (-9.5, 9.5)
NB_STAND = (0.3, SLAB_Y, -11.4)
DOOR_X, DOOR_Z = -4.6, -7.1
GRASS_LOT = (118, 196, 86)
GRASS_NB = (124, 206, 92)
CONCRETE = (206, 204, 198)
CONCRETE_EDGE = (176, 174, 170)
WALL_GHOST = (182, 178, 172)
WOOD = (196, 140, 84)
WOOD_DARK = (150, 100, 58)
TAPE = (206, 210, 218)
LENS_OFF = (150, 156, 168)
LENS_ON = (255, 250, 222)
BEAM_C = (255, 236, 186)
TORCH_COLS = [(232, 52, 52), (250, 196, 40), (52, 120, 226), (40, 40, 48), (56, 176, 96), (250, 130, 40),
              (232, 52, 52), (52, 120, 226), (250, 196, 40), (200, 60, 170)]

# torch geometry (local +Y = the way the lens points; origin = middle of the body)
T_BODY_R, T_BODY_H = 0.27, 1.15
T_HEAD_R, T_HEAD_H = 0.42, 0.5
T_LEN = T_BODY_H + T_HEAD_H                  # 1.65 overall
T_LENS_OFF = T_BODY_H / 2 + T_HEAD_H         # lens plane distance from the origin (1.075)


def flash_threshold(x):
    """The `on` value at which a flashlight at world x clicks on (left -> right wave)."""
    return float(min(0.985, max(0.0, (x + 10.5) / 21.5)))


def _torch_specs():
    """Every flashlight in the lot as a spec dict: pos (origin = body middle), dir (lens), col, lod (3 = body + head
    + lens, 2 = body + lens), beam (length or 0), halo (bool), thr (on-threshold)."""
    specs = []

    def add(pos, d, seed, idx, lod=3, beam=0.0, halo=False, col=None):
        r = _rng(seed, idx)
        ci = int(r.integers(0, len(TORCH_COLS)))
        jitter = float(r.uniform(-0.035, 0.035))
        p = np.asarray(pos, float)
        specs.append({'pos': p, 'dir': _unit(d), 'col': col or TORCH_COLS[ci], 'lod': lod, 'beam': beam,
                      'halo': halo, 'thr': max(0.0, min(0.99, flash_threshold(p[0]) + jitter)),
                      'spin': float(r.uniform(0, 360))})

    y0 = SLAB_Y
    # --- two log-pile TOWERS flanking him (lenses face +Z toward the cameras)
    for ti, (tx, tz) in enumerate(((-3.5, -13.6), (3.9, -13.6))):
        for row in range(12):
            n = 3
            off = 0.0 if row % 2 == 0 else 0.0
            for k in range(n):
                x = tx + (k - (n - 1) / 2) * 0.86 + off
                y = y0 + T_HEAD_R + row * 0.74
                idx = row * 10 + k
                top = row == 11
                add((x, y, tz), _dir(0, 0), 600 + ti, idx, lod=3, halo=(row % 3 == 1),
                    beam=(0.0 if not top else 0.0))
        # crown: three upright torches on top shooting beams up and outward
        side = -1 if tx < 0 else 1
        for k in range(3):
            yaw = side * (40 + 25 * k)
            add((tx + (k - 1) * 0.8, y0 + 12 * 0.74 + 0.6, tz), _dir(yaw, 62 - 6 * k), 610 + ti, k, lod=3,
                beam=15.0, halo=True)
    # --- back WALL of pyramids behind him (z -16.6), lenses +Z
    for ti, tx in enumerate((-1.9, 2.6)):
        for row in range(10):
            for k in range(2):
                add((tx + (k - 0.5) * 0.86, y0 + T_HEAD_R + row * 0.74, -16.0), _dir(0, 4), 615 + ti, row * 10 + k,
                    lod=3, halo=(row % 4 == 2 and k == 0))
        add((tx, y0 + T_HEAD_R + 10 * 0.74 + 0.4, -16.0), _dir(-30 if tx < 0 else 30, 66), 617, ti, lod=3,
            beam=16.0, halo=True)
    for pi, (px, n) in enumerate(((-5.4, 6), (0.4, 5), (5.6, 6))):
        for row in range(n):
            cnt = n - row
            for k in range(cnt):
                x = px + (k - (cnt - 1) / 2) * 0.86
                y = y0 + T_HEAD_R + row * 0.74
                add((x, y, -16.6), _dir(0, 6), 620 + pi, row * 10 + k, lod=3 if pi == 1 else 2,
                    halo=(row == 2 and k % 2 == 0))
        add((px, y0 + T_HEAD_R + n * 0.74 + 0.4, -16.6), _dir(-20 if px < 0 else 20, 70), 625, pi, lod=3,
            beam=17.0, halo=True)
    # --- side pyramids at the slab's left / right edges (lenses face outward + front)
    for si, (px, pz, yaw) in enumerate(((-7.0, -15.4, -50), (7.0, -9.6, 50))):
        for row in range(5):
            cnt = 5 - row
            for k in range(cnt):
                dz = (k - (cnt - 1) / 2) * 0.86
                y = y0 + T_HEAD_R + row * 0.74
                add((px, y, pz + dz), _dir(yaw, 4), 630 + si, row * 10 + k, lod=2)
    # --- random PILES (heaps of loose torches)
    piles = [((-5.2, -9.4), 2.3, 28, 1.7), ((5.6, -13.0), 2.0, 22, 1.5), ((4.4, -17.6), 1.8, 18, 1.4),
             ((-1.6, -18.0), 1.6, 14, 1.2), ((7.6, -17.8), 1.3, 10, 1.0), ((-7.3, -18.0), 1.3, 10, 1.0)]
    for qi, ((cx, cz), rad, n, hgt) in enumerate(piles):
        for k in range(n):
            r = _rng(640 + qi, k)
            a = float(r.uniform(0, 2 * math.pi))
            rr = rad * math.sqrt(float(r.uniform(0, 1)))
            yaw = float(r.uniform(-75, 75))
            pitch = float(r.uniform(-8, 30))
            y = y0 + 0.35 + hgt * max(0.0, 1 - rr / rad) * float(r.uniform(0.6, 1.0))
            add((cx + rr * math.cos(a), y, cz + rr * math.sin(a) * 0.8), _dir(yaw, pitch), 645 + qi, k,
                lod=2 if k % 3 else 3, halo=(k % 7 == 0))
    # --- low foreground pile in front of him (the medium's bottom frame), lenses mostly toward the camera
    for k in range(14):
        r = _rng(660, k)
        x = -2.3 + (k % 7) * 0.8 + float(r.uniform(-0.15, 0.15))
        layer = k // 7
        z = -9.2 - 0.5 * layer + float(r.uniform(-0.2, 0.2))
        add((x, y0 + 0.42 + 0.66 * layer, z), _dir(float(r.uniform(-30, 30)), float(r.uniform(0, 12))),
            661, k, lod=3, halo=(k % 4 == 0))
    # --- RING of upright torches around him, tilted outward (beams fan up)
    for k in range(14):
        a = 2 * math.pi * (k + 0.5) / 14
        px, pz = NB_STAND[0] + 2.05 * math.sin(a), NB_STAND[2] + 1.6 * math.cos(a)
        if abs(math.sin(a)) < 0.5:                  # leave his front (face) and his back (head) clear
            continue
        yaw = math.degrees(a)
        add((px, y0 + T_LEN / 2 - 0.05, pz), _dir(yaw, 66), 670, k, lod=3, beam=11.0, halo=True)
    # --- POSTS with torches taped on (pointing in all directions)
    for pi, (px, pz) in enumerate(POSTS):
        for k in range(4):
            r = _rng(680 + pi, k)
            h = 2.2 + 1.05 * k
            yaw = float(r.uniform(-160, 160))
            pitch = float(r.uniform(5, 55)) if k < 3 else float(r.uniform(55, 80))
            d = _dir(yaw, pitch)
            p = np.array([px, y0 + h, pz]) + np.array([d[0], 0, d[2]]) * 0.55
            add(tuple(p), d, 685 + pi, k, lod=3, beam=(13.0 if k == 3 else 0.0), halo=True)
    # --- CHAIRS with torches taped to the back and seat
    for ci, (cx, cz, cyaw) in enumerate(CHAIRS):
        M = mat_trs((cx, y0, cz), (cyaw, 0, 0))
        for k, (lx, ly, lz, dy, dp) in enumerate(((-0.5, 3.6, -0.75, -30, 50), (0.5, 3.6, -0.75, 30, 50),
                                                  (0.0, 2.3, 0.1, 0, 0), (0.0, 4.4, -0.75, 0, 80))):
            p = M @ np.array([lx, ly, lz, 1.0])
            d = (M[:3, :3] @ _dir(dy, dp))
            add(tuple(p[:3]), d, 690 + ci, k, lod=3, beam=(12.0 if k == 3 else 0.0), halo=True)
    # --- armchair: two torches on the seat cushion, one on each arm
    Ma = mat_trs((-6.2, y0, -11.2), (35, 0, 0))
    for k, (lx, ly, lz, dy, dp) in enumerate(((-0.4, 2.55, 0.2, -10, 8), (0.45, 2.55, 0.1, 15, 8),
                                              (-1.4, 3.15, 0.0, -60, 30), (1.4, 3.15, 0.0, 60, 30))):
        p = Ma @ np.array([lx, ly, lz, 1.0])
        add(tuple(p[:3]), Ma[:3, :3] @ _dir(dy, dp), 695, k, lod=3, halo=(k < 2))
    # --- toilet: one on the lid pointing up, two at its feet
    add((5.6, y0 + 2.75, -16.85), _dir(0, 85), 697, 0, lod=3, beam=13.0, halo=True)
    for k in range(2):
        add((4.6 + 2.0 * k, y0 + 0.45, -15.8), _dir(-30 + 60 * k, 6), 697, 1 + k, lod=3)
    # --- door frame: one taped on each jamb (pointing out + up) and one on the top
    for k, (lx, ly, dy, dp) in enumerate(((-1.75, 4.6, -70, 30), (1.75, 2.2, 110, 20), (0.0, 7.4, 0, 75))):
        add((DOOR_X + lx, y0 + ly, DOOR_Z + 0.35), _dir(dy, dp), 698, k, lod=3, beam=(12.0 if k == 2 else 0.0),
            halo=True)
    # --- loose torches scattered on the slab + lawn (cheap)
    for k in range(34):
        r = _rng(700, k)
        x = float(r.uniform(-7.6, 7.6))
        z = float(r.uniform(-18.6, -7.4))
        if abs(x - NB_STAND[0]) < 2.6 and abs(z - NB_STAND[2]) < 2.2:
            continue
        if z > -10.0 and -3.4 < x < 3.4:            # keep the slab's front edge readable as bare concrete
            continue
        add((x, y0 + 0.3, z), _dir(float(r.uniform(-180, 180)), 0), 701, k, lod=2)
    for k in range(14):
        r = _rng(720, k)
        x = float(r.uniform(-9.0, 9.0))
        z = float(r.uniform(-6.6, -1.0))
        if abs(x - DOOR_X) < 1.4:
            continue
        add((x, 0.3, z), _dir(float(r.uniform(-180, 180)), 0), 721, k, lod=2)
    # --- upright beam-throwers along the slab back edge (beams fan left / right behind everything)
    for k in range(10):
        x = -7.2 + k * 1.6
        side = -1 if x < 0 else 1
        add((x, y0 + T_LEN / 2, -18.7), _dir(side * (20 + abs(x) * 7), 58 + (k % 3) * 8), 730, k, lod=3,
            beam=20.0, halo=True)
    return specs


POSTS = [(-6.6, -7.8), (6.9, -8.4), (-7.4, -15.2), (7.3, -15.8)]
CHAIRS = [(-1.6, -15.0, 20), (6.4, -11.2, -40)]


def _torch(out, s, k):
    """One flashlight. k = lit amount 0..1 (with a little over-bright pop just after clicking on)."""
    M = _axis_m(s['pos'], s['dir'], s['spin'])
    col = s['col']
    if s['lod'] >= 3:
        out.append({'kind': 'cyl', 'radius': T_BODY_R, 'height': T_BODY_H, 'segments': 10,
                    'm': M, 'color': col})
        out.append({'kind': 'cyl', 'radius': T_HEAD_R, 'height': T_HEAD_H, 'segments': 12,
                    'm': M @ trans(0, T_BODY_H / 2 + T_HEAD_H / 2 - 0.02, 0), 'color': _shade(col, 0.82)})
    else:
        out.append({'kind': 'cyl', 'radius': 0.34, 'height': T_LEN - 0.06, 'segments': 8,
                    'm': M @ trans(0, (T_HEAD_H - 0.06) / 2 - 0.25, 0), 'color': col})
    lens_r = T_HEAD_R - 0.08 if s['lod'] >= 3 else 0.27
    lens = {'kind': 'cyl', 'radius': lens_r, 'height': 0.07, 'segments': 12,
            'm': M @ trans(0, T_LENS_OFF - 0.01, 0), 'cast': False}
    if k > 0:
        lens['color'] = LENS_ON
        lens['emit'] = 1.0
        lens['unlit'] = True
    else:
        lens['color'] = LENS_OFF
    out.append(lens)


def _halo(out, s, k, size=1.6):
    p = s['pos'] + s['dir'] * (T_LENS_OFF + 0.05)
    out.append({'kind': 'quad', 'billboard': True, 'pos': tuple(float(v) for v in p), 'size': size,
                'img': _tex_halo(), 'tex_key': 'sx_halo', 'color': (255, 232, 170), 'unlit': True, 'cast': False,
                'blend': 'add', 'alpha': 0.55 * k, 'emit': 1.0})


def _beam(out, s, k, t):
    L = s['beam']
    d = s['dir']
    base = s['pos'] + d * (T_LENS_OFF + 0.02)
    shimmer = 1.0 + 0.06 * math.sin(t * 7.0 + s['spin'])
    W = 0.55 * L * 0.42
    for a in (0.0, 90.0):
        M = _axis_m(base + d * (L / 2), d, s['spin'] + a)
        out.append({'kind': 'quad', 'size': (W, L), 'm': M, 'img': _tex_beam(), 'tex_key': 'sx_beam',
                    'color': BEAM_C, 'unlit': True, 'cast': False, 'blend': 'add', 'emit': 1.0,
                    'alpha': 0.11 * k * shimmer})


# ---------------------------------------------------------------- static lot pieces
def _lot_ground(out):
    import set_town as T
    out.append({'kind': 'box', 'size': (900, 0.1, 900), 'pos': (0, -0.09, -300), 'color': (104, 176, 80),
                'bevel': False, 'cast': False})
    L = 120.0
    T._textured_box(out, (L, 0.2, 8), (0, -0.1, 7.0), T.ROAD_C, T._tex_road(along=L), ('road', L, 8.0), cast=False)
    for z0, z1 in ((0.5, 2.7), (11.3, 13.5)):
        T._textured_box(out, (L, 0.16, z1 - z0), (0, T.SW_Y - 0.08, (z0 + z1) / 2), T.SIDEWALK_C,
                        T._tex_sidewalk(along=L), ('sw', L, 2.2, 2.2), cast=False)
    for zc in (2.85, 11.15):
        _box(out, I4, (L, 0.32, 0.3), (0, T.KERB_Y - 0.16, zc), T.KERB_C, bevel=False, cast=False)
    # far-side verge (grass) beyond the far sidewalk
    _box(out, I4, (L, 0.1, 10), (0, -0.04, 18.5), (112, 190, 84), bevel=False, cast=False)
    lawn = T._tex_lawn()
    for cx, w, g in ((0.0, 17.4, GRASS_LOT), (-17.35, 17.3, GRASS_NB), (17.35, 17.3, (120, 204, 98)),
                     (-35.0, 18.0, (116, 200, 90)), (35.0, 18.0, (126, 208, 96))):
        T._textured_box(out, (w, 0.1, 32.5), (cx, -0.05, -15.75), g, lawn, ('lawn',), cast=False)


def _lot_slab(out):
    x0, z0, x1, z1 = SLAB
    w, d = x1 - x0, z1 - z0
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    _box(out, I4, (w + 0.4, SLAB_Y - 0.05, d + 0.4), (cx, (SLAB_Y - 0.05) / 2, cz), CONCRETE_EDGE, bevel=True)
    _tbox(out, (w, 0.12, d), (cx, SLAB_Y - 0.06, cz), CONCRETE, _tex_concrete(w, d), ('sx_concrete', w, d),
          cast=False)
    # ghost wall footprints: where the walls used to be (outer outline + two inner walls)
    g = WALL_GHOST
    t = 0.45
    for (ax, az, bx, bz) in ((x0 + 0.3, z0 + 0.3, x1 - 0.3, z0 + 0.3), (x0 + 0.3, z1 - 0.3, DOOR_X - 1.4, z1 - 0.3),
                             (DOOR_X + 1.4, z1 - 0.3, x1 - 0.3, z1 - 0.3), (x0 + 0.3, z0 + 0.3, x0 + 0.3, z1 - 0.3),
                             (x1 - 0.3, z0 + 0.3, x1 - 0.3, z1 - 0.3), (2.6, z0 + 0.3, 2.6, -14.2),
                             (2.6, -14.2, x1 - 0.3, -14.2)):
        L = math.hypot(bx - ax, bz - az)
        yaw = math.degrees(math.atan2(bx - ax, bz - az))
        _box(out, I4, (t, 0.04, L + t), ((ax + bx) / 2, SLAB_Y + 0.01, (az + bz) / 2), g, rot=(yaw, 0, 0),
             bevel=False, cast=False)
    # little broken wall stubs at the corners (where the walls were sawn off)
    for (sx, sz, sw, sd) in ((x0 + 0.3, z0 + 0.3, 0.5, 0.5), (x1 - 0.3, z0 + 0.3, 0.5, 0.5),
                             (x1 - 0.3, z1 - 0.3, 0.5, 0.5), (x0 + 0.3, z1 - 0.3, 0.5, 0.5)):
        _box(out, I4, (sw, 0.35, sd), (sx, SLAB_Y + 0.17, sz), (236, 230, 220))
    # pipe stubs (kitchen + bathroom)
    for (px, pz, c) in ((-1.0, -18.4, (200, 120, 70)), (-0.5, -18.4, (110, 150, 220)), (7.3, -15.6, (220, 220, 226))):
        _cyl(out, I4, 0.12, 1.1, (px, SLAB_Y + 0.55, pz), c, seg=8)
        _cyl(out, I4, 0.17, 0.16, (px, SLAB_Y + 1.1, pz), _shade(c, 0.85), seg=8)
    # an electric socket box on a stub (with nothing to plug into)
    # front steps from the door down to the lawn path
    for i, (h, dz) in enumerate(((0.4, 0.75), (0.2, 1.5))):
        _box(out, I4, (3.2, h, 0.8), (DOOR_X, h / 2, DOOR_Z + 0.25 + dz), (220, 216, 208), cast=False)
    # the path to the sidewalk
    _box(out, I4, (2.2, 0.06, 7.0), (DOOR_X, 0.03, -2.85), (224, 214, 196), bevel=False, cast=False)


def _door_frame(out):
    """The lonely door frame that survived, with its closed door, a porch light and the welcome mat."""
    M = trans(DOOR_X, SLAB_Y, DOOR_Z)
    W_, H_ = 2.6, 6.2
    fc = (250, 250, 246)
    _box(out, M, (0.45, H_ + 0.45, 0.5), (-W_ / 2 - 0.22, (H_ + 0.45) / 2, 0), fc)
    _box(out, M, (0.45, H_ + 0.45, 0.5), (W_ / 2 + 0.22, (H_ + 0.45) / 2, 0), fc)
    _box(out, M, (W_ + 1.3, 0.5, 0.6), (0, H_ + 0.42, 0), fc)
    _box(out, M, (W_ + 1.7, 0.18, 0.75), (0, H_ + 0.75, 0.02), _shade(fc, 0.94))
    door_c = (90, 70, 180)          # same violet as his old door in set_town
    _box(out, M, (W_ - 0.05, H_ - 0.05, 0.22), (0, H_ / 2, 0.0), door_c)
    for py in (H_ * 0.72, H_ * 0.3):
        _box(out, M, (W_ - 0.8, 1.5, 0.06), (0, py, 0.14), _shade(door_c, 1.18), bevel=False)
    _sph(out, M, 0.18, (W_ / 2 - 0.4, H_ * 0.47, 0.22), (250, 200, 70))
    # the house number plaque (a dot pattern, no digits) and a dead porch light
    _box(out, M, (0.7, 0.42, 0.08), (0, H_ * 0.86, 0.15), (250, 200, 70), bevel=False)
    _box(out, M, (0.36, 0.6, 0.36), (W_ / 2 + 0.75, 4.6, 0.25), (60, 66, 80))
    _box(out, M, (0.26, 0.42, 0.3), (W_ / 2 + 0.75, 4.55, 0.33), (230, 230, 220))
    # welcome mat on the slab in front of the door
    _tbox(out, (2.4, 0.08, 1.3), (0, 0.04, 0.95), (196, 132, 70), _tex_mat(), 'sx_mat', M=M, cast=False)


def _toilet(out):
    M = mat_trs((5.6, SLAB_Y, -17.0), (-20, 0, 0))
    wc = (250, 250, 250)
    _box(out, M, (2.4, 0.05, 2.0), (0, 0.03, 0.5), (120, 190, 230), bevel=False, cast=False)    # bath mat
    _cyl(out, M, 0.42, 0.9, (0, 0.45, 0.25), wc, seg=16)
    _cyl(out, M, 0.72, 0.45, (0, 1.15, 0.35), wc, seg=20)
    _cyl(out, M, 0.74, 0.12, (0, 1.42, 0.35), (236, 236, 240), seg=20)
    _box(out, M, (1.5, 1.4, 0.6), (0, 2.0, -0.45), wc)
    _box(out, M, (1.6, 0.16, 0.7), (0, 2.75, -0.45), (236, 236, 240))
    _box(out, M, (0.3, 0.12, 0.12), (-0.5, 2.5, -0.1), (200, 200, 210), bevel=False)
    # toilet-paper holder on a little stand (the wall it was on is gone)
    _cyl(out, M, 0.06, 2.0, (1.3, 1.0, 0.3), (190, 190, 200), seg=6)
    _cyl(out, M, 0.22, 0.4, (1.3, 2.0, 0.3), (255, 255, 255), rot=(0, 0, 90), seg=12)


def _armchair(out):
    M = mat_trs((-6.2, SLAB_Y, -11.2), (35, 0, 0))
    c = (90, 150, 120)
    _box(out, M, (3.6, 3.4, 0.6), (0, 1.9, -1.0), c)           # back
    _box(out, M, (2.6, 0.95, 2.0), (0, 1.15, 0.1), _shade(c, 1.12))   # seat cushion (top 1.63 + slab)
    _box(out, M, (2.8, 0.7, 2.2), (0, 0.55, 0.0), _shade(c, 0.9))     # base
    for sx in (-1, 1):
        _box(out, M, (0.6, 2.2, 2.4), (sx * 1.5, 1.1, -0.1), _shade(c, 0.95))
    for sx in (-1.3, 1.3):
        for sz in (-0.9, 0.9):
            _box(out, M, (0.3, 0.25, 0.3), (sx, 0.12, sz), WOOD_DARK, bevel=False)
    # rug + side table
    _box(out, I4, (5.4, 0.05, 4.2), (-5.0, SLAB_Y + 0.03, -11.0), (210, 90, 80), rot=(35, 0, 0), bevel=False,
         cast=False)
    _box(out, I4, (4.6, 0.06, 3.4), (-5.0, SLAB_Y + 0.04, -11.0), (240, 196, 110), rot=(35, 0, 0), bevel=False,
         cast=False)
    _cyl(out, I4, 0.75, 0.15, (-7.3, SLAB_Y + 2.0, -13.4), WOOD, seg=16)
    _cyl(out, I4, 0.1, 2.0, (-7.3, SLAB_Y + 1.0, -13.4), WOOD_DARK, seg=6)
    _cyl(out, I4, 0.5, 0.1, (-7.3, SLAB_Y + 0.05, -13.4), WOOD_DARK, seg=12)


def _stairs(out):
    """A little staircase that climbs up to nothing (the upstairs is gone)."""
    x, z = -6.4, -18.2
    for i in range(6):
        h = 0.6 * (i + 1)
        _box(out, I4, (2.0, 0.6, 0.9), (x, SLAB_Y + h - 0.3, z + 3.2 - 0.6 * i - 0.45), (226, 210, 186))
        _box(out, I4, (2.0, 0.12, 0.95), (x, SLAB_Y + h + 0.06, z + 3.2 - 0.6 * i - 0.45), (178, 120, 80),
             bevel=False)
    _box(out, I4, (2.0, 3.6, 0.9), (x, SLAB_Y + 1.8, z), (226, 210, 186))
    # banister
    for i in range(4):
        _box(out, I4, (0.14, 1.6, 0.14), (x + 0.92, SLAB_Y + 0.6 * (i * 1.6 + 1) + 0.8, z + 3.2 - 0.96 * i - 0.45),
             WOOD_DARK, bevel=False)
    _box(out, I4, (0.2, 0.2, 4.2), (x + 0.92, SLAB_Y + 3.4, z + 1.3), WOOD, rot=(0, -33, 0))


def _post(out, px, pz):
    _box(out, I4, (0.42, 6.2, 0.42), (px, SLAB_Y + 3.1, pz), WOOD)
    _box(out, I4, (0.9, 0.12, 0.9), (px, SLAB_Y + 0.06, pz), WOOD_DARK, bevel=False)
    for k in range(4):
        _box(out, I4, (0.58, 0.22, 0.58), (px, SLAB_Y + 2.2 + 1.05 * k, pz), TAPE, bevel=False, cast=False)


def _chair(out, cx, cz, cyaw):
    M = mat_trs((cx, SLAB_Y, cz), (cyaw, 0, 0))
    c = (236, 200, 120)
    _box(out, M, (1.8, 0.25, 1.8), (0, 2.0, 0), c)
    for sx in (-0.75, 0.75):
        for sz in (-0.75, 0.75):
            _box(out, M, (0.22, 2.0, 0.22), (sx, 1.0, sz), _shade(c, 0.85), bevel=False)
    for sx in (-0.75, 0.75):
        _box(out, M, (0.22, 2.6, 0.22), (sx, 3.3, -0.75), _shade(c, 0.85), bevel=False)
    _box(out, M, (1.8, 0.6, 0.18), (0, 4.4, -0.75), c)
    _box(out, M, (1.8, 0.2, 0.2), (0, 3.6, -0.68), TAPE, bevel=False, cast=False)
    _box(out, M, (0.4, 0.12, 1.9), (0, 2.18, 0), TAPE, bevel=False, cast=False)


def _surroundings(out):
    import set_town as T
    old = T._TIME
    T._TIME = 'gold'                      # the neighbours still have power: warm lit windows
    try:
        T.house(out, -17.0, -7.0, 1, dict(T.HOUSES[0], door_x=3.0))
        T.house(out, 17.0, -7.0, 1, dict(T.HOUSES[40], door_x=0.0))
        T.lamp_post(out, -10.5, 1.6)
        for cx, wall, roof in ((-35.0, (255, 236, 190), (220, 100, 66)), (35.0, (210, 240, 196), (96, 116, 200))):
            T.simple_house(out, cx, -7.0, 1, 14, 10, 11.0, wall, roof, k=0.8)
        # houses behind (the next street over): roofs peek over the back fence
        for i, cx in enumerate((-40.0, 40.0)):
            T.simple_house(out, cx, -60.0, 1, 13, 9, 6.5 + (i % 2) * 2.0, T.WALLS_FILL[(i + 2) % 6],
                           T.ROOFS_FILL[i % 5], k=0.85, windows=False)
    finally:
        T._TIME = old
    # boundaries: low hedges between the lots (low so the wide stays readable), short picket fence along the
    # front of the lot, a board fence at the back
    T.picket_fence(out, -8.7, -0.2, -8.7, -22.0, h=1.5, spacing=0.9)
    T.picket_fence(out, 8.7, -0.2, 8.7, -22.0, h=1.5, spacing=0.9)
    T.picket_fence(out, 8.6, 0.2, 1.0, 0.2, h=1.5, spacing=0.9)
    T.picket_fence(out, -3.2, 0.2, -8.6, 0.2, h=1.5, spacing=0.9)
    T.board_fence(out, -29.0, -30.0, 29.0, -30.0, h=2.6)
    # trees: two in the backyard (frame the reveal), a few behind
    T.tree(out, -11.8, -24.0, 1.25, v=0)
    T.tree(out, 12.2, -25.0, 1.15, v=2)
    T.tree(out, -26.0, -26.0, 1.1, v=3, cheap=True)
    T.tree(out, -19.0, -38.0, 1.3, v=0, cheap=True)
    T.tree(out, 21.0, -40.0, 1.2, v=2, cheap=True)
    T.tree(out, 28.0, -24.0, 1.0, v=1, cheap=True)
    out.extend(T.mailbox_items((6.4, 0.0, 0.0), 0.0, (90, 70, 180), cheap=True, ring=False))


def _lot_static():
    if 'lot' not in _CACHE:
        out = []
        _lot_ground(out)
        _lot_slab(out)
        _door_frame(out)
        _toilet(out)
        _armchair(out)
        _stairs(out)
        for (px, pz) in POSTS:
            _post(out, px, pz)
        for (cx, cz, cy) in CHAIRS:
            _chair(out, cx, cz, cy)
        _surroundings(out)
        _CACHE['lot'] = out
    return _CACHE['lot']


_CACHE = {}


def _specs():
    if 'specs' not in _CACHE:
        _CACHE['specs'] = _torch_specs()
    return _CACHE['specs']


def flash_lot_items(t=0.0, on=1.0):
    """The flashlight lot. on 0..1 lights the torches in a left -> right wave; t adds a faint beam shimmer."""
    on = float(on)
    out = list(_lot_static())
    for s in _specs():
        u = (on - s['thr']) / 0.03 if on < 1.0 else 9.0
        k = max(0.0, min(1.0, u))
        if on >= 1.0:
            k = 1.0
        pop = 1.0 + 0.6 * max(0.0, 1.0 - abs(u - 1.6) / 1.2) if on < 1.0 else 1.0
        _torch(out, s, k)
        if k > 0:
            if s['halo']:
                _halo(out, s, min(1.0, k * pop))
            if s['beam'] > 0:
                _beam(out, s, min(1.3, k * pop), t)
    return out


FLASH = {
    'neighbor_stand': NB_STAND,
    'door': (DOOR_X, SLAB_Y, DOOR_Z),
    'mat': (DOOR_X, SLAB_Y, DOOR_Z + 0.95),
    'toilet': (5.6, SLAB_Y, -17.0),
    'armchair': (-6.2, SLAB_Y, -11.2),
    'stairs_top': (-6.4, SLAB_Y + 3.6, -18.2),
    'mailbox': (6.4, 0.0, 0.0),
    'milo_sidewalk': (-3.0, 0.08, 1.6),
    'slab': (0.0, SLAB_Y, -13.0),
    'slab_rect': SLAB,
    'slab_y': SLAB_Y,
    'sun_px': (540, 320),
}
FLASH['yaw'] = {'neighbor_stand': 0.0, 'toilet': -20.0, 'armchair': 35.0, 'milo_sidewalk': 180.0, 'door': 0.0}

FLASH_CAMS = {
    'medium': {'pos': (1.0, 5.0, 7.6), 'target': (0.3, 5.5, -11.4), 'fov': 30},
    'wide': {'pos': (0.5, 14.0, 26.0), 'target': (0.0, 5.4, -13.0), 'fov': 56},
    'low_hero': {'pos': (2.2, 1.6, -3.0), 'target': (0.3, 6.4, -11.4), 'fov': 50},
    'door_gag': {'pos': (-9.0, 3.4, 3.0), 'target': (-2.4, 4.6, -10.0), 'fov': 50},
}


def flash_look(center=None, radius=34, t=0.0):
    """Dim red-tinted 20 %-battery evening: lilac-red sky, warm rosy key from the front, readable faces."""
    sky = {'top': (44, 34, 96), 'horizon': (214, 98, 104), 'bottom': (190, 100, 104), 'stars': 0.18,
           'twinkle_t': float(t)}
    light = {'dir': (0.3, -0.85, -0.55), 'ambient': 0.6, 'key': 0.42, 'color': (255, 188, 160),
             'ambient_color': (214, 180, 214)}
    post = {'bloom': 0.45, 'vignette': 0.26, 'grade': (255, 240, 236), 'saturation': 1.1}
    fog = {'color': (206, 100, 108), 'start': 50, 'end': 150, 'max': 0.8}
    sh = {'strength': 0.34, 'radius': radius, 'center': tuple(center or (0.0, 0.6, -12.0))}
    return {'sky': sky, 'light': light, 'post': post, 'fog': fog, 'shadows': sh}


# ================================================================================================ S06 CAFE
RX, RZ0, RZ1, CEIL = 14.0, -12.0, 14.0, 12.5      # room inner faces: x +-14, z -12..14 (28 x 26), ceiling y 12.5
COUNTER_Y = 2.8                                     # counter top surface
CNT_X0, CNT_X1, CNT_Z0, CNT_Z1 = -8.0, 8.0, -3.6, -1.4
WIN_X0, WIN_X1, WIN_Y0, WIN_Y1 = -7.2, 3.2, 3.4, 11.6
POUR_STAND = (0.0, 0.0, -4.3)
MUG = (3.73, COUNTER_Y, -2.81)
MUG_H = 0.9                                         # == props2 'mug' height
SPOUT = (3.727, 4.924, -2.806)                      # props2 coffee_pot spout tip in the pour pose (gap 1.22)
CLOCK = (11.4, 9.0, RZ0 + 0.45)
CLOCK_R = 1.25
SEAT_Y = 2.1

WALL_UP = (252, 224, 186)
WAINSCOT = (54, 140, 132)
TRIM = (250, 246, 236)
C_WOOD = (186, 122, 70)
C_WOOD_D = (138, 88, 50)
C_WOOD_L = (214, 160, 102)
MARBLE = (246, 244, 240)
CREAM = (250, 244, 228)
TEAL_D = (36, 104, 104)
CHROME = (206, 212, 222)
ESP_RED = (214, 56, 52)
CUP_COLS = [(250, 250, 246), (244, 120, 110), (90, 170, 220), (250, 200, 80), (120, 196, 140), (250, 250, 246)]


def _tex_floor():
    if 'floor' not in _TEX:
        ppu = 24
        Wu, Du = 2 * RX, RZ1 - RZ0
        W, H = int(Wu * ppu), int(Du * ppu)
        im = Image.new('RGBA', (W, H), (236, 214, 178, 255))
        d = ImageDraw.Draw(im)
        t = 2.0
        for i in range(int(Wu / t)):
            for j in range(int(Du / t)):
                x0, y0 = i * t * ppu, j * t * ppu
                c = (240, 226, 196, 255) if (i + j) % 2 == 0 else (206, 112, 84, 255)
                d.rectangle([x0, y0, x0 + t * ppu - 1, y0 + t * ppu - 1], fill=c)
                if (i + j) % 2 == 0:          # little teal diamond in every light tile
                    cx, cy, r = x0 + t * ppu / 2, y0 + t * ppu / 2, t * ppu * 0.16
                    d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=(70, 160, 150, 255))
        # grout lines
        for i in range(int(Wu / t) + 1):
            d.line([(i * t * ppu, 0), (i * t * ppu, H)], fill=(200, 184, 160, 255), width=2)
        for j in range(int(Du / t) + 1):
            d.line([(0, j * t * ppu), (W, j * t * ppu)], fill=(200, 184, 160, 255), width=2)
        _TEX['floor'] = im
    return _TEX['floor']


def _tex_menu():
    """Chalkboard with squiggle 'text' lines and little cup / cake icons (nothing readable)."""
    if 'menu' not in _TEX:
        W, H = 464, 304
        im = Image.new('RGBA', (W, H), (40, 56, 52, 255))
        d = ImageDraw.Draw(im)
        chalk = (240, 240, 226, 255)
        rng = _rng(811, 0)
        for col in range(2):
            x0 = 30 + col * 222
            # header squiggle
            pts = [(x0 + k * 9, 34 + 6 * math.sin(k * 1.3)) for k in range(16)]
            d.line(pts, fill=(250, 210, 90, 255), width=5)
            for row in range(6):
                y = 72 + row * 36
                # icon
                if row % 2 == 0:
                    d.rounded_rectangle([x0, y - 9, x0 + 18, y + 9], radius=4, outline=chalk, width=3)
                    d.arc([x0 + 14, y - 6, x0 + 26, y + 6], -90, 90, fill=chalk, width=3)
                else:
                    d.polygon([(x0, y + 9), (x0 + 22, y + 9), (x0 + 11, y - 10)], outline=chalk, fill=None)
                n = int(rng.integers(8, 14))
                pts = [(x0 + 36 + k * 7, y + 4 * math.sin(k * 1.9 + row)) for k in range(n)]
                d.line(pts, fill=chalk, width=3)
                # price dots
                for k in range(3):
                    d.ellipse([x0 + 160 + k * 10, y - 3, x0 + 166 + k * 10, y + 3], fill=(250, 170, 150, 255))
        _TEX['menu'] = im
    return _TEX['menu']


def _tex_clock():
    if 'clock' not in _TEX:
        N = 256
        im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([4, 4, N - 5, N - 5], fill=(252, 250, 242, 255))
        c = N / 2
        for i in range(12):
            a = math.radians(i * 30)
            r0, r1 = (N * 0.36, N * 0.46) if i % 3 == 0 else (N * 0.40, N * 0.46)
            w = 9 if i % 3 == 0 else 5
            d.line([(c + r0 * math.sin(a), c - r0 * math.cos(a)), (c + r1 * math.sin(a), c - r1 * math.cos(a))],
                   fill=(50, 50, 60, 255), width=w)
        _TEX['clock'] = im
    return _TEX['clock']


def clock_items(hours):
    """The clock's hour + minute hands (and centre cap) at `hours` (float, 12.0 = noon). Hands sweep clockwise
    as seen from the room (the clock faces +Z)."""
    out = []
    h = float(hours)
    M = trans(*CLOCK) @ trans(0, 0, 0.32)
    for ang, L, w, z in ((-(h % 12.0) * 30.0, 0.66, 0.16, 0.0), (-(h % 1.0) * 360.0, 1.0, 0.11, 0.05)):
        Mh = M @ rot_z(ang) @ trans(0, L / 2 - 0.12, z)
        out.append({'kind': 'box', 'size': (w, L, 0.05), 'm': Mh, 'color': (36, 36, 46), 'bevel': False,
                    'cast': False})
    out.append({'kind': 'cyl', 'radius': 0.1, 'height': 0.12, 'segments': 10, 'm': M @ trans(0, 0, 0.08) @ rot_x(90),
                'color': (220, 50, 50), 'cast': False})
    return out


def _room(out):
    # floor
    _tbox(out, (2 * RX, 0.2, RZ1 - RZ0), (0, -0.1, (RZ0 + RZ1) / 2), (236, 214, 178), _tex_floor(), 'sx_floor',
          cast=False)
    nc = dict(cast=False)
    th = 0.5
    # back wall pieces around the window opening
    zb = RZ0 - th / 2
    _box(out, I4, (WIN_X0 + RX + th, CEIL, th), ((-RX - th + WIN_X0) / 2, CEIL / 2, zb), WALL_UP, bevel=False, **nc)
    _box(out, I4, (RX + th - WIN_X1, CEIL, th), ((RX + th + WIN_X1) / 2, CEIL / 2, zb), WALL_UP, bevel=False, **nc)
    _box(out, I4, (WIN_X1 - WIN_X0, WIN_Y0, th), ((WIN_X0 + WIN_X1) / 2, WIN_Y0 / 2, zb), WALL_UP, bevel=False,
         **nc)
    _box(out, I4, (WIN_X1 - WIN_X0, CEIL - WIN_Y1, th), ((WIN_X0 + WIN_X1) / 2, (CEIL + WIN_Y1) / 2, zb), WALL_UP,
         bevel=False, **nc)
    # side + front walls
    for sx in (-1, 1):
        _box(out, I4, (th, CEIL, RZ1 - RZ0 + 2 * th), (sx * (RX + th / 2), CEIL / 2, 0), WALL_UP, bevel=False, **nc)
    _box(out, I4, (2 * RX + 2 * th, CEIL, th), (0, CEIL / 2, RZ1 + th / 2), WALL_UP, bevel=False, **nc)
    # ceiling + beams
    _box(out, I4, (2 * RX + 1, 0.4, RZ1 - RZ0 + 1), (0, CEIL + 0.2, 0), CREAM, bevel=False, **nc)
    for bz in (-8.0, -2.0, 4.0, 10.0):
        _box(out, I4, (2 * RX, 0.6, 0.8), (0, CEIL - 0.3, bz), C_WOOD_L, **nc)
    # wainscot (teal panels + wood cap rail + skirting) along back, left, right and front walls
    wh = 3.2
    for (x0, x1, z, face) in ((-RX, WIN_X0, RZ0, 1), (WIN_X1, RX, RZ0, 1), (WIN_X0, WIN_X1, RZ0, 1),
                              (-RX, RX, RZ1, -1)):
        L = x1 - x0
        cx = (x0 + x1) / 2
        _box(out, I4, (L, wh, 0.14), (cx, wh / 2, z + face * 0.07), WAINSCOT, bevel=False, **nc)
        _box(out, I4, (L, 0.22, 0.3), (cx, wh + 0.11, z + face * 0.15), C_WOOD, **nc)
        _box(out, I4, (L, 0.36, 0.2), (cx, 0.18, z + face * 0.1), C_WOOD_D, bevel=False, **nc)
        n = max(1, int(L / 2.2))
        for i in range(n):
            px = x0 + (i + 0.5) * L / n
            _box(out, I4, (L / n - 0.5, wh - 1.0, 0.06), (px, wh / 2 + 0.1, z + face * 0.16),
                 _shade(WAINSCOT, 1.12), bevel=False, **nc)
    for (z0, z1, x, face) in ((RZ0, RZ1, -RX, 1), (RZ0, RZ1, RX, -1)):
        L = z1 - z0
        cz = (z0 + z1) / 2
        _box(out, I4, (0.14, wh, L), (x + face * 0.07, wh / 2, cz), WAINSCOT, bevel=False, **nc)
        _box(out, I4, (0.3, 0.22, L), (x + face * 0.15, wh + 0.11, cz), C_WOOD, **nc)
        _box(out, I4, (0.2, 0.36, L), (x + face * 0.1, 0.18, cz), C_WOOD_D, bevel=False, **nc)


def _window(out):
    z = RZ0
    fw = 0.4
    for (x, y, w, h) in ((WIN_X0 - fw / 2, (WIN_Y0 + WIN_Y1) / 2, fw, WIN_Y1 - WIN_Y0 + 2 * fw),
                         (WIN_X1 + fw / 2, (WIN_Y0 + WIN_Y1) / 2, fw, WIN_Y1 - WIN_Y0 + 2 * fw),
                         ((WIN_X0 + WIN_X1) / 2, WIN_Y1 + fw / 2, WIN_X1 - WIN_X0, fw)):
        _box(out, I4, (w, h, 0.7), (x, y, z), TRIM, cast=False)
    # deep sill (inside) with two little plants
    _box(out, I4, (WIN_X1 - WIN_X0 + 1.2, 0.3, 1.2), ((WIN_X0 + WIN_X1) / 2, WIN_Y0 - 0.15, z + 0.2), TRIM)
    for px, c in ((WIN_X0 + 0.9, (232, 120, 80)), (WIN_X1 - 0.9, (90, 150, 220))):
        _cyl(out, I4, 0.4, 0.7, (px, WIN_Y0 + 0.35, z + 0.25), c, seg=12)
        _sph(out, I4, 0.55, (px, WIN_Y0 + 1.1, z + 0.25), (80, 170, 80))
    # mullions (thin, so the sun still reads through the panes)
    for mx in (WIN_X0 + 0.62 * (WIN_X1 - WIN_X0),):      # one mullion, kept off the sun spots in CAFE['sun_px']
        _box(out, I4, (0.16, WIN_Y1 - WIN_Y0, 0.16), (mx, (WIN_Y0 + WIN_Y1) / 2, z - 0.1), TRIM, bevel=False,
             cast=False)
    _box(out, I4, (WIN_X1 - WIN_X0, 0.16, 0.16), ((WIN_X0 + WIN_X1) / 2, 5.4, z - 0.1), TRIM, bevel=False,
         cast=False)
    # striped awning edge seen at the top of the window (outside)
    for i in range(10):
        x = WIN_X0 + (i + 0.5) * (WIN_X1 - WIN_X0) / 10
        _box(out, I4, ((WIN_X1 - WIN_X0) / 10, 0.7, 0.2), (x, WIN_Y1 - 0.2, z - 0.9),
             (230, 70, 70) if i % 2 == 0 else (250, 246, 236), bevel=False, cast=False)


def _outside(out):
    """What the window shows: lawn, a sidewalk, a hedge, trees and a couple of house roofs under open sky."""
    import set_town as T
    nc = dict(cast=False)
    _box(out, I4, (400, 0.1, 300), (0, -0.4, -162.6), (120, 200, 90), bevel=False, **nc)
    _box(out, I4, (120, 0.12, 4), (0, -0.3, -16.0), (226, 222, 212), bevel=False, **nc)
    _box(out, I4, (120, 0.2, 8), (0, -0.32, -22.0), (96, 102, 118), bevel=False, **nc)
    T.hedge(out, -30, -13.4, 30, -13.4, h=2.0, w=1.2)
    tr = []
    T.tree(tr, -9.0, -30.0, 1.4, v=0)
    T.tree(tr, 6.0, -34.0, 1.2, v=2)
    T.tree(tr, -2.0, -48.0, 1.0, v=1, cheap=True)
    for cx, wall, roof in ((-16.0, (255, 236, 190), (220, 100, 66)), (12.0, (200, 226, 250), (40, 160, 172))):
        T.simple_house(tr, cx, -40.0, 1, 12, 9, 7.0, wall, roof, k=0.8)
    out.extend(dict(i, cast=False) for i in tr)


def _cup(out, x, y, z, c, yaw=0.0, s=1.0):
    _cyl(out, I4, 0.3 * s, 0.5 * s, (x, y + 0.25 * s, z), c, seg=12)
    _box(out, mat_trs((x, y + 0.27 * s, z), (yaw, 0, 0)), (0.1 * s, 0.3 * s, 0.22 * s), (0.34 * s, 0, 0), c,
         bevel=False)


def _shelves(out):
    for sy in (4.4, 6.2, 8.0):
        _box(out, I4, (4.4, 0.2, 1.0), (-10.8, sy, RZ0 + 0.5), C_WOOD)
        for k in range(5):
            r = _rng(820 + int(sy * 10), k)
            c = CUP_COLS[int(r.integers(0, len(CUP_COLS)))]
            x = -12.5 + k * 0.85
            if k == 4 and sy > 7:
                _cyl(out, I4, 0.35, 1.0, (x, sy + 0.6, RZ0 + 0.5), (220, 236, 240), seg=12, alpha=0.6)   # jar
                _cyl(out, I4, 0.3, 0.6, (x, sy + 0.4, RZ0 + 0.5), (120, 76, 44), seg=10)
            else:
                _cup(out, x, sy + 0.1, RZ0 + 0.5, c, yaw=-30)
    for sx in (-12.9, -8.7):
        _box(out, I4, (0.15, 0.5, 0.15), (sx, 4.15, RZ0 + 0.2), C_WOOD_D, bevel=False)


def _menu_clock(out):
    # menu board (wood frame + chalkboard)
    _box(out, I4, (6.2, 4.2, 0.2), (7.2, 8.8, RZ0 + 0.1), C_WOOD_D, cast=False)
    _tbox(out, (5.8, 3.8, 0.12), (7.2, 8.8, RZ0 + 0.2), (40, 56, 52), _tex_menu(), 'sx_menu', faces=('front',),
          cast=False)
    # clock: red rim + white face (texture quad) ; hands from clock_items
    M = trans(*CLOCK)
    out.append({'kind': 'cyl', 'radius': CLOCK_R + 0.15, 'height': 0.5, 'segments': 28,
                'm': M @ trans(0, 0, 0.0) @ rot_x(90), 'color': (220, 60, 56), 'cast': False})
    out.append({'kind': 'quad', 'size': (2 * CLOCK_R, 2 * CLOCK_R), 'img': _tex_clock(), 'tex_key': 'sx_clock',
                'm': M @ trans(0, 0, 0.27), 'color': (255, 255, 255), 'cast': False})
    # low back counter under the menu (cabinet + grinder + cup stack)
    _box(out, I4, (9.6, COUNTER_Y, 1.6), (8.8, COUNTER_Y / 2, RZ0 + 0.8), C_WOOD)
    _box(out, I4, (9.8, 0.2, 1.8), (8.8, COUNTER_Y + 0.1, RZ0 + 0.85), MARBLE)
    gx = 6.0
    _box(out, I4, (0.9, 1.3, 0.9), (gx, COUNTER_Y + 0.85, RZ0 + 0.9), (50, 50, 60))
    _cyl(out, I4, 0.45, 0.9, (gx, COUNTER_Y + 1.95, RZ0 + 0.9), (120, 80, 50), seg=12, alpha=0.75)
    _box(out, I4, (0.8, 0.12, 0.6), (gx, COUNTER_Y + 0.3, RZ0 + 1.5), CHROME, bevel=False)
    for k in range(4):
        _cup(out, 9.0, COUNTER_Y + 0.2 + 0.48 * k, RZ0 + 0.9, (250, 250, 246), yaw=-20 + 25 * k)
    for k in range(3):
        _cup(out, 10.4 + 0.75 * k, COUNTER_Y + 0.2, RZ0 + 0.9, CUP_COLS[k + 1], yaw=-40)
    # shelf under the menu with jars
    _box(out, I4, (5.0, 0.2, 0.9), (7.2, 6.0, RZ0 + 0.45), C_WOOD)
    for k, c in enumerate(((150, 96, 56), (230, 190, 120), (90, 60, 40), (220, 120, 90))):
        _cyl(out, I4, 0.32, 0.9, (5.4 + k * 1.2, 6.55, RZ0 + 0.45), (226, 238, 242), seg=12, alpha=0.55)
        _cyl(out, I4, 0.27, 0.55, (5.4 + k * 1.2, 6.4, RZ0 + 0.45), c, seg=10)


def _counter(out):
    cx, cz = (CNT_X0 + CNT_X1) / 2, (CNT_Z0 + CNT_Z1) / 2
    L, D = CNT_X1 - CNT_X0, CNT_Z1 - CNT_Z0
    _box(out, I4, (L, COUNTER_Y - 0.2, D), (cx, (COUNTER_Y - 0.2) / 2, cz), C_WOOD)
    _box(out, I4, (L + 0.4, 0.25, D + 0.4), (cx, COUNTER_Y - 0.125, cz + 0.1), MARBLE)
    _box(out, I4, (L - 0.2, 0.3, 0.2), (cx, 0.15, CNT_Z1 + 0.05), C_WOOD_D, bevel=False)
    n = 7
    for i in range(n):
        px = CNT_X0 + (i + 0.5) * L / n
        _box(out, I4, (L / n - 0.45, COUNTER_Y - 1.0, 0.08), (px, (COUNTER_Y - 0.2) / 2 + 0.05, CNT_Z1 + 0.04),
             C_WOOD_L, bevel=False)
    # espresso machine
    ex, ez = -4.9, -2.7
    y = COUNTER_Y
    _box(out, I4, (3.0, 1.9, 1.6), (ex, y + 1.15, ez), ESP_RED)
    _box(out, I4, (3.2, 0.2, 1.7), (ex, y + 2.2, ez), CHROME)
    _box(out, I4, (2.8, 0.25, 1.0), (ex, y + 0.14, ez + 0.5), CHROME)
    for gx in (-0.75, 0.75):
        _cyl(out, I4, 0.3, 0.35, (ex + gx, y + 1.05, ez + 0.9), CHROME, seg=12)
        _box(out, I4, (0.16, 0.16, 0.9), (ex + gx, y + 0.9, ez + 1.35), (40, 40, 46), bevel=False)
        _cup(out, ex + gx, y + 0.27, ez + 0.95, (250, 250, 246), s=0.8)
    _cyl(out, I4, 0.32, 0.12, (ex, y + 1.8, ez + 0.82), (240, 240, 236), rot=(0, 90, 0), seg=16)    # gauge
    _box(out, I4, (0.05, 0.26, 0.04), (ex, y + 1.86, ez + 0.9), (220, 50, 50), rot=(0, 0, -35), bevel=False)
    _cyl(out, I4, 0.06, 1.2, (ex + 1.35, y + 1.0, ez + 0.95), CHROME, rot=(0, 0, 12), seg=6)         # steam wand
    for k in range(3):
        _cup(out, ex - 0.8 + 0.8 * k, y + 2.3, ez - 0.1, CUP_COLS[k], s=0.8)
    # cake stand with a glass dome
    kx, kz = 6.3, -2.6
    _cyl(out, I4, 0.5, 0.1, (kx, y + 0.05, kz), CHROME, seg=16)
    _cyl(out, I4, 0.1, 0.8, (kx, y + 0.45, kz), CHROME, seg=8)
    _cyl(out, I4, 1.0, 0.1, (kx, y + 0.9, kz), (250, 250, 250), seg=20)
    _cyl(out, I4, 0.75, 0.45, (kx, y + 1.18, kz), (244, 150, 176), seg=18)
    _cyl(out, I4, 0.77, 0.12, (kx, y + 1.45, kz), (255, 244, 236), seg=18)
    _cyl(out, I4, 0.72, 0.4, (kx, y + 1.7, kz), (150, 96, 60), seg=18)
    _cyl(out, I4, 0.74, 0.12, (kx, y + 1.95, kz), (255, 244, 236), seg=18)
    _sph(out, I4, 0.17, (kx, y + 2.12, kz), (220, 30, 50))
    _box(out, I4, (0.5, 0.4, 0.5), (kx + 0.4, y + 1.4, kz + 0.6), (255, 244, 236), rot=(40, 0, 0), bevel=False)
    _sph(out, I4, 1.15, (kx, y + 1.25, kz), (230, 240, 250), sc=(1, 1.15, 1), alpha=0.16, cast=False, unlit=True)
    # tip jar, napkins, sugar, a little card stand (no text)
    _cyl(out, I4, 0.35, 0.8, (-2.6, y + 0.4, -1.9), (220, 236, 242), seg=12, alpha=0.5, cast=False)
    for k in range(3):
        _cyl(out, I4, 0.14, 0.04, (-2.6 + 0.08 * k, y + 0.1 + 0.04 * k, -1.9), (250, 200, 60), seg=10)
    _box(out, I4, (0.8, 0.6, 0.5), (-0.7, y + 0.3, -1.9), (250, 250, 246))
    _box(out, I4, (0.6, 0.12, 0.35), (-0.7, y + 0.66, -1.9), (255, 255, 255), bevel=False)
    _cyl(out, I4, 0.25, 0.5, (-1.6, y + 0.25, -1.85), (220, 236, 242), seg=12, alpha=0.6, cast=False)
    _box(out, I4, (0.9, 0.7, 0.08), (-7.3, y + 0.45, -1.8), (250, 200, 80), rot=(15, -10, 0))


def _pendants(out):
    for (px, pz) in ((-5.6, -0.6), (0.0, -0.6), (5.6, -0.6), (-8.6, 4.4)):
        drop = 9.4 if pz < 0 else 8.6
        _cyl(out, I4, 0.04, CEIL - drop, (px, (CEIL + drop) / 2, pz), (40, 40, 46), seg=5, cast=False)
        _cyl(out, I4, 0.85, 0.9, (px, drop - 0.3, pz), TEAL_D, seg=16, cast=False)
        _cyl(out, I4, 0.86, 0.1, (px, drop - 0.75, pz), (226, 180, 80), seg=16, cast=False)
        _sph(out, I4, 0.38, (px, drop - 0.75, pz), (255, 240, 200), emit=1.0, unlit=True, cast=False)


def _table(out, tx, tz):
    _cyl(out, I4, 1.45, 0.18, (tx, 3.0, tz), MARBLE, seg=24)
    _cyl(out, I4, 0.14, 2.8, (tx, 1.5, tz), (50, 50, 58), seg=8)
    _cyl(out, I4, 0.8, 0.12, (tx, 0.06, tz), (50, 50, 58), seg=16)


def _cafe_chair(out, cx, cz, yaw, c=(230, 120, 70)):
    M = mat_trs((cx, 0, cz), (yaw, 0, 0))
    _box(out, M, (1.7, 0.22, 1.6), (0, SEAT_Y - 0.11, 0), c)
    for sx in (-0.7, 0.7):
        for sz in (-0.65, 0.65):
            _cyl(out, M, 0.08, SEAT_Y - 0.2, (sx, (SEAT_Y - 0.2) / 2, sz), (50, 50, 58), seg=6)
    for sx in (-0.7, 0.7):
        _cyl(out, M, 0.08, 2.2, (sx, SEAT_Y + 1.1, -0.72), (50, 50, 58), seg=6)
    _box(out, M, (1.7, 0.7, 0.16), (0, SEAT_Y + 1.8, -0.74), c)


def _furniture(out):
    _table(out, -8.6, 4.4)
    _cafe_chair(out, -8.6, 2.4, 0, (230, 120, 70))       # customer_a sits here facing +Z (the table + cameras)
    _cafe_chair(out, -8.6, 6.4, 180, (90, 170, 150))
    _table(out, 7.8, 6.2)
    _cafe_chair(out, 5.8, 6.2, 90, (90, 170, 150))
    _cafe_chair(out, 9.8, 6.2, -90, (230, 120, 70))
    # cups + a plate on the tables
    _cup(out, -8.0, 3.1, 4.0, (250, 250, 246), yaw=30)
    _cyl(out, I4, 0.5, 0.06, (-9.2, 3.12, 4.6), (250, 250, 250), seg=16)
    _cup(out, 7.4, 3.1, 6.0, (90, 170, 220), yaw=-60)
    _cup(out, 8.4, 3.1, 6.6, (250, 200, 80), yaw=200)
    # plants (corners), coat stand, the entry door on the right wall
    for (px, pz, s) in ((-12.6, 10.4, 1.0), (12.6, -9.0, 0.9), (-12.6, -2.6, 0.8)):
        _cyl(out, I4, 0.7 * s, 1.4 * s, (px, 0.7 * s, pz), (220, 120, 80), seg=14)
        for k in range(5):
            a = k * 72
            _sph(out, I4, 0.7 * s, (px + 0.5 * s * math.cos(math.radians(a)), (1.9 + 0.35 * (k % 2)) * s,
                                    pz + 0.5 * s * math.sin(math.radians(a))), (70, 160, 80) if k % 2 else (90, 180, 90))
        _sph(out, I4, 0.8 * s, (px, 2.6 * s, pz), (80, 172, 84))
    _cyl(out, I4, 0.1, 6.4, (12.8, 3.2, 1.0), C_WOOD_D, seg=8)
    _cyl(out, I4, 0.6, 0.14, (12.8, 0.07, 1.0), C_WOOD_D, seg=12)
    _box(out, I4, (0.9, 1.8, 0.6), (12.6, 5.0, 1.0), (60, 80, 140))                  # a hanging coat
    _box(out, I4, (0.2, 7.0, 3.4), (RX - 0.1, 3.5, 6.0), (120, 70, 44))               # entry door
    _box(out, I4, (0.24, 3.6, 2.2), (RX - 0.12, 4.6, 6.0), (190, 228, 250), bevel=False, emit=0.35)
    _box(out, I4, (0.3, 0.2, 1.0), (RX - 0.25, 3.4, 4.8), CHROME, bevel=False)
    # a framed picture on the left wall (a simple cup icon)
    _box(out, I4, (0.15, 3.0, 4.0), (-RX + 0.1, 7.6, 3.0), C_WOOD_D, cast=False)
    _box(out, I4, (0.18, 2.5, 3.5), (-RX + 0.12, 7.6, 3.0), (250, 226, 160), bevel=False, cast=False)
    _box(out, I4, (0.24, 1.0, 1.0), (-RX + 0.14, 7.4, 3.0), (214, 56, 52), bevel=False, cast=False)


def _cafe_static():
    if 'cafe' not in _CACHE:
        out = []
        _room(out)
        _window(out)
        _outside(out)
        _shelves(out)
        _menu_clock(out)
        _counter(out)
        _pendants(out)
        _furniture(out)
        _CACHE['cafe'] = out
    return _CACHE['cafe']


def mug_items(pos=MUG, fill=0.6):
    """Stand-in mug (bottom centre at pos), ~1.05 tall, handle toward +X. Use props2 'mug' when available."""
    out = []
    x, y, z = pos
    _cyl(out, I4, 0.45, MUG_H, (x, y + MUG_H / 2, z), (250, 250, 246), seg=16)
    _box(out, I4, (0.18, 0.55, 0.22), (x + 0.55, y + 0.55, z), (250, 250, 246))
    _cyl(out, I4, 0.37, 0.04, (x, y + 0.1 + (MUG_H - 0.2) * fill, z), (110, 66, 36), seg=14, cast=False)
    return out


def _steam(out, t):
    ex, ez = -4.9 + 1.35, -2.7 + 0.95
    for k in range(3):
        ph = (t * 0.35 + k / 3.0) % 1.0
        p = (ex + 0.25 * math.sin(ph * 5 + k), COUNTER_Y + 0.6 + 2.2 * ph, ez + 0.1)
        out.append({'kind': 'quad', 'billboard': True, 'pos': p, 'size': 0.5 + 0.9 * ph, 'img': _tex_halo(),
                    'tex_key': 'sx_halo', 'color': (255, 255, 255), 'unlit': True, 'cast': False,
                    'alpha': 0.35 * math.sin(math.pi * ph), 'emit': 0.3})


def cafe_items(t=0.0, hours=None, mug=False, pot=None):
    """Cafe interior. hours = clock time (float; default 12.25 + t / 3600). mug=True adds the stand-in mug."""
    out = list(_cafe_static())
    out += clock_items(12.25 + float(t) / 3600.0 if hours is None else hours)
    _steam(out, float(t))
    if mug:
        out += mug_items()
    return out


CAFE = {
    'pour_stand': POUR_STAND,
    'counter_top': COUNTER_Y,
    'counter_front': CNT_Z1,
    'counter_rect': (CNT_X0, CNT_Z0, CNT_X1, CNT_Z1),
    'mug': MUG,
    'mug_rim': (MUG[0], COUNTER_Y + MUG_H, MUG[2]),
    'spout': SPOUT,
    'pot_hold': (2.345, 4.978, -3.048),
    'pot_rot': (30.0, 0.0, -40.0),
    'walk_a': (-12.0, 0.0, -8.4),
    'walk_b': (12.0, 0.0, -8.4),
    'walk_front_a': (12.0, 0.0, 1.2),
    'walk_front_b': (-12.0, 0.0, 1.2),
    'customer_a': (-8.6, 0.0, 2.4),
    'customer_b': (-6.4, 0.0, 0.2),
    'seat_y': SEAT_Y,
    'fly': (-3.5, 7.8, 1.5),
    'nose': (0.29, 4.4, -3.59),
    'clock': CLOCK,
    'clock_r': CLOCK_R,
    'window_center': ((WIN_X0 + WIN_X1) / 2, (WIN_Y0 + WIN_Y1) / 2, RZ0),
    'window_rect': (WIN_X0, WIN_Y0, WIN_X1, WIN_Y1),
    'espresso': (-4.9, COUNTER_Y, -2.7),
    'cake': (6.3, COUNTER_Y, -2.6),
    'room': (-RX, RZ0, RX, RZ1, CEIL),
}
CAFE['yaw'] = {'pour_stand': 0.0, 'walk_a': 90.0, 'walk_b': 90.0, 'walk_front_a': -90.0, 'walk_front_b': -90.0,
               'customer_a': 0.0, 'customer_b': 200.0}
POUR_POSE = {'pos': POUR_STAND, 'yaw': 0.0, 'arm_r': (128, 28), 'arm_l': (6, 4), 'head_pitch': 12,
             'head_yaw': 22, 'face': 'bored', 'blink': 0.5}

CAFE_CAMS = {
    'pour_medium': {'pos': (2.4, 5.1, 12.2), 'target': (1.85, 4.75, -3.2), 'fov': 40},
    'stream_close': {'pos': (5.0, 4.9, 4.4), 'target': (3.6, 4.75, -2.75), 'fov': 30},
    'wide': {'pos': (10.5, 7.4, 11.0), 'target': (-0.5, 4.0, -5.0), 'fov': 62},
    'clock_close': {'pos': (8.0, 7.0, 0.0), 'target': (11.4, 8.6, -11.5), 'fov': 32},
    'walk_side': {'pos': (-6.0, 5.6, 9.5), 'target': (0.0, 4.8, -6.0), 'fov': 48},
}
# battery-sun pixel spot per camera that lands inside the window (use set_phone.aim_dir(cam, *px))
CAFE['sun_px'] = {'pour_medium': (520, 400), 'stream_close': (420, 300), 'wide': (760, 560),
                  'walk_side': (300, 340)}


def pixel_dir(cam, px, py, w=1080, h=1920):
    """Unit world direction from cam['pos'] through pixel (px, py) (same idea as set_phone.aim_dir)."""
    from engine import look_at
    V = look_at(cam['pos'], cam['target'], roll=cam.get('roll', 0.0))
    t = math.tan(math.radians(cam.get('fov', 40.0)) / 2)
    x = (2 * px / w - 1) * t * w / h
    y = (1 - 2 * py / h) * t
    d = V[:3, :3].T @ np.array([x, y, -1.0])
    return tuple(float(v) for v in _unit(d))


def _window_dir():
    return pixel_dir(CAFE_CAMS['pour_medium'], *CAFE['sun_px']['pour_medium'])


CAFE['window_dir'] = _window_dir()


def cafe_look(lowpower=0.0, dusk=0.0, center=None, radius=20):
    """Bright warm cafe interior. lowpower 0..1 -> warm yellow, dimmer (Low Power Mode). dusk 0..1 -> the sky
    outside the window goes from noon blue to sunset orange."""
    lp = max(0.0, min(1.0, float(lowpower)))
    dk = max(0.0, min(1.0, float(dusk)))
    sky = {'top': _mixc((60, 140, 240), (110, 90, 180), dk), 'horizon': _mixc((186, 226, 255), (255, 168, 100), dk),
           'bottom': _mixc((200, 232, 255), (255, 190, 140), dk), 'stars': 0.0,
           'glow': {'dir': CAFE['window_dir'], 'color': _mixc((255, 250, 226), (255, 200, 120), dk), 'size': 10.0,
                    'strength': 0.3}}
    light = {'dir': (0.22, -1.0, -0.5), 'ambient': 0.72 - 0.08 * lp, 'key': 0.38 - 0.05 * lp,
             'color': _mixc((255, 240, 214), (255, 226, 170), lp),
             'ambient_color': _mixc(_mixc((250, 244, 240), (255, 220, 190), dk), (255, 234, 190), lp)}
    post = {'bloom': 0.25, 'vignette': 0.12 + 0.1 * lp,
            'grade': _mixc((255, 250, 242), (252, 234, 186), lp), 'saturation': 1.1 - 0.04 * lp}
    sh = {'strength': 0.4, 'radius': radius, 'soft': 1.3, 'center': tuple(center or (0.0, 0.0, -3.0))}
    return {'sky': sky, 'light': light, 'post': post, 'shadows': sh}


if __name__ == '__main__':
    import time
    t0 = time.time()
    print('lot items on=1', len(flash_lot_items(0, 1.0)), 'on=0', len(flash_lot_items(0, 0.0)),
          'static', len(_lot_static()), 'torches', len(_specs()), f'{time.time() - t0:.2f}s build')
    print('cafe items', len(cafe_items(0.0)), 'static', len(_cafe_static()))
