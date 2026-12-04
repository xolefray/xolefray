"""set_park.py - the town PARK with the STATUE PLAZA (S15, also usable for S03) and the TILT STREET (S12).
Owner: SET-B agent.  Two self-contained sets (each has its own ground; render them separately).

CONTRACT
    park_items(unveil=1.0, t=0.0) -> [items]   cached static park + the unveil cloth (unveil 0 = covered, 1 = gone)
    PARK                                        landmarks (world xyz, ground y=0) + PARK['yaw'][name] + numbers
    PARK_CAMS                                   suggested cameras {'pos','target','fov'} (tuned for 1080x1920)
    trophy_battery(m=None, pos=None, pct=100, glow=1.0, scale=1.0, rot=(0,0,0)) -> [items]
            chunky 3D battery trophy. Origin = BOTTOM CENTRE of the body (the surface that rests on the fists),
            long axis = local +X (terminal nub on +X), front face = +Z. scale 1 = 1.6 long (1.78 with the nub),
            0.82 tall, 0.78 deep. Green glowing fill (emit) whose length follows pct; glow 0..1 adds a soft
            additive halo + brighter fill. 18 items (+1 glow sprite).
    trophy_on_fists(style, pose, pct=100, glow=1.0, fit=True) -> [items]
            the trophy resting on BOTH raised fists of an avatar (uses avatar.hand_matrix): origin = midpoint
            of the fist tops, long axis = the l->r fist vector, up = the body's up. fit=True scales it so it
            spans both fists (scale = clamp(fist_gap * 1.2 / 1.6, 1, 2.4); arms (178, -14) at scale 1.3 -> 2.08,
            i.e. a 3.3-long trophy whose top is ~12.9 above the ground).
    cloth_items(unveil, t=0.0) -> [items]       only the red velvet cloth (park_items adds it); [] when unveil >= 1
    park_static() -> cached static list (do not mutate)

    tilt_items(slide=0.0, t=0.0) -> [items]     cached static street + the 5 loose houses at `slide`
    tilt_house_groups(slide=0.0) -> [[items], ...]   the loose houses only, one list per house (rigid groups)
    TILT                                        landmarks + TILT['yaw'] + TILT['splash'] + numbers
    TILT_CAMS                                   'upright_wide', 'tilt_k0', 'tilt_k1', 'steve_close', 'milo_post_close'
    tilt_cam(k) -> cam                          hero camera of S12; roll = 90*k (k 0..1, linear: ease it yourself,
                                                add shake / overshoot on top: k may exceed 1, e.g. 1.06)
    splash_items(pos, t, size=1.0, up=(0,1,0)) -> [items]   chunky toy splash (ring + column + droplets),
                                                t = seconds since impact (gone by ~1.3 s), pure function of t
    milo_hang_pose(**over) -> avatar pose dict for Milo clinging to 'milo_post' (see TILT recipes)

================================================================= THE PARK (S15, S03)
LAYOUT (Y up, ground y=0, 1 unit ~ 1 stud, avatar 5.2 tall, yaw 0 faces +Z = toward the usual cameras)
    PLAZA: round paved plaza centred (0, 0, 0), r 10 (concentric paver rings, white stone kerb r 10.6, top
    y 0.12). MARBLE PEDESTAL at the centre: base slab 6.4 x 0.6 (top 0.6), step 5.2 x 0.6 (top 1.2), main
    block 3.8 x 1.6 (top 2.8), cornice cap 4.4 x 0.4 (top 3.2 = PARK['statue_feet'][1]). The pedestal front
    (+Z) carries the brass plaque "YOU" (2.7 x 1.15, centre y 2.0, z 1.93): readable from statue_hero and
    whip_b. Four round flower beds hug the plaza edge, four benches on the rim face the centre.
    PATHS (light pavers): main path from the plaza front straight toward +Z; two curved paths to the left
    (-X) and to the right toward the lake jetty.
    LAKE: big blue kidney lake centred (30, 0, -26) (about 42 x 26), chunky stone rim, lily pads, three
    toy ducks, a wooden jetty from the shore at (19, 0, -11).
    Blocky trees (set_yard.blocky_tree) frame the plaza at r 20-30 (none directly behind the statue, so the
    statue reads against sky), a hedge at z -50 and five town houses (set_town.house / simple_house) behind it,
    string bunting between the two back lamp posts, rolling hills + clouds far away.
    The statue faces +Z. Milo stands front-left (screen-left of the statue in every front camera).
ITEMS: ~900 static (see __main__) + cloth 0..~60 + avatars (~30-45 each). Warm 1080x1920 ~0.3-0.5 s.

STATUE RECIPE (style 'statue' by CAST; any style for tests)
    pose = A.hoist_overhead({'pos': PARK['statue_feet'], 'yaw': 0, 'scale': 1.3, 'face': 'smile_big'})
    pose.update(arm_l=(178, -14), arm_r=(178, -14))    # fists 2.77 apart, at y ~10.67 (feet y 3.2)
    items += A.avatar_items('statue', pose) + trophy_on_fists('statue', pose, pct=100, glow=1.0)
    (arms (178, -14): fists rest on the hair sides, the 3.3-long trophy spans both fists, top ~12.9.)
    The cloth (unveil 0) is sized for scale 1.3 with arms raised straight up/outward (<= 3.4 either side of
    the centre, top of the battery <= 10.3 above the pedestal top).
UNVEIL TIMING (unveil u 0..1, map it to ~0.5-0.7 s of screen time): 0-0.12 tug (cloth squashes, leans),
    0.12-0.5 the cloth lifts and accelerates up and to screen-right, rolling and crumpling (the statue's legs
    show at ~0.25, the whole statue at ~0.4), ~0.5-0.6 it leaves the frame top-right in whip_b / statue_hero,
    >= 0.95 no items at all. Good moment for props.sparkle / props.confetti at PARK['confetti'].
STANDING / POSES (the plaza top is y 0.12: every plaza landmark carries it)
    Milo (S15 b1/b2):   {'pos': PARK['milo'], 'yaw': PARK['yaw']['milo']}  (faces the camera, cheated toward
                        the statue). Beaming, both arms up: arm_l=(165, 20), arm_r=(165, 20), face 'smile_big'.
    Crowd:              for i, p in enumerate(PARK['crowd']): {'pos': p, 'yaw': PARK['yaw']['crowd'][i]}
                        (faces the statue); PARK['yaw']['crowd_cam'][i] faces the crowd_wide camera.
                        Cheering: arm_l=(160, 25), arm_r=(150, 15), face 'smile_big'.
    Sit on bench_a:     {'pos': PARK['bench_a_sit'], 'yaw': PARK['yaw']['bench_a'], 'leg_l': (90,0), 'leg_r': (90,0)}
    Confetti:           props.confetti(p, t, n=40, seed=i, spread=3.5, floor=0.12) for p in PARK['confetti']

================================================================= THE TILT STREET (S12)
THE GAG: someone turned their phone horizontal, so gravity now points SIDEWAYS along the street.
FALL DIRECTION = world -X (the "low end" is -X).  The hero camera looks toward -Z at the street (screen-right
    = +X when upright). camera 'roll' +90 rotates the camera's up vector onto +X, so world +X points UP the
    screen and world -X points DOWN the screen: everything that "falls" along -X slides DOWN the screen.
    With roll +90 the real ground becomes the RIGHT side of the frame and the sky the LEFT side (screen-right
    = world -Y). Verified by render (tests/setb/tilt_k.png).
LAYOUT
    Street along X: road z 3..11 (y 0, centre z 7), kerbs, sidewalks z 0.5..2.7 (house side, top 0.08) and
    11.3..13.5 (near side). Road runs from x +80 down to x -58 where it ends in the PARK (low end, near side).
    HOUSE ROW (-Z side, facing +Z): 5 LOOSE houses, fronts at z -3.5, centred x = 48, 33, 18, 3, -12
    (TILT['houses']). Lawns z -24..0.5 from x -22 to +60 (static: lawns, trees, fences stay put).
    LAKE at the low end on the house side: centre (-44, 0, -12), about 44 (X) x 34 (Z), shore at x ~ -22.
    PARK at the low end on the near side of the road: trees x -86..-56, z 2..34, a bench; 'car_rest' among them.
    'milo_post': a sturdy lamp post (10.6 tall, lantern on top) planted on the near-side verge lawn at
    TILT['milo_post'] = (-5, 0, 27), close to the hero camera (static: it never moves).
    Near side (z 13.5..30): lawn strip, low hedge, a couple of trees far from the post.
SLIDE (slide 0..1): each house waits until its own start (staggered, the one nearest the lake first), then
    accelerates along -X as a rigid toy block (small yaw skid wobble, a few degrees of forward tip), reaches the
    shore, tips over the edge (roll toward -X), drops into the water and sinks; once fully under it is removed.
    TILT['splash'] = [(point_on_water, slide_value_at_impact), ...] in impact order (first = biggest house).
    Houses never cross the road or the near side, so the car lane (road z 3..11) and Milo's post stay clear.
CAR (by CRITTERS): rolls along the road centre from TILT['car_start'] to TILT['car_end'] (road end, -X) and
    comes to rest among the park trees at TILT['car_rest'] (yaw TILT['yaw']['car_rest']), nose toward -X,
    lying against the tree trunk TILT['car_tree'] in the fall direction.
MILO HANGING ON THE POST (S12 b1-b5): milo_hang_pose() =
    {'pos': TILT['milo_hang'], 'yaw': 0, 'roll': -90, 'arm_l': (180, 0), 'arm_r': (180, 0),
     'leg_l': (8, 6), 'leg_r': (-6, -4), 'face': 'shocked'}
    roll -90 lays the body along +X (head toward the post / up-screen, feet streaming toward -X = down-screen),
    facing the camera (+Z). Both fists end on the pole (one at y ~4.9, one at ~7.9). Swing the legs with
    leg_l/leg_r (fwd, side) +-15 for "legs swinging sideways"; add 'bend' +-8 for a body sway. For b5 (looks up
    at the sky = screen-left = world +Y): head_yaw 0, head_pitch 0, look=(-1, 0) ... the 'l' side faces +Y:
    look=(-1, 0.3) points his pupils at the sky; face 'deadpan' for the sigh.
CAMERAS: tilt_cam(k) (hero), TILT_CAMS['upright_wide'] (before the tilt, roll 0), 'steve_close' (roll 90:
    the car on its side among the trees, deadpan), 'milo_post_close' (roll 90: Milo hanging, open sky
    screen-top-left for the rotate glyph, S12 b5). See the numbers printed by __main__ for where things land.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine import mat_trs, trans, rot_y, rot_x, rot_z, scale_m
import set_town as T
import set_yard as Y

I4 = np.eye(4)

# ---------------------------------------------------------------- palette (matches set_town / set_yard)
GROUND = T.GROUND
GRASS = (126, 210, 92)
GRASS_B = (116, 202, 88)
PATH_C = (236, 226, 204)
PATH_EDGE = (214, 202, 178)
PLAZA_A = (238, 230, 214)
PLAZA_B = (222, 210, 190)
KERB = (246, 244, 238)
MARBLE = (250, 248, 242)
MARBLE_D = (232, 228, 220)
MARBLE_VEIN = (176, 176, 190)
BRASS = (226, 176, 64)
BRASS_D = (170, 118, 30)
VELVET = (198, 22, 46)
VELVET_D = (150, 12, 34)
VELVET_L = (226, 54, 70)
GOLD = T.GOLD
GOLD_D = T.GOLD_DARK
WATER = (64, 168, 240)
WATER_D = (46, 140, 220)
WATER_L = (150, 214, 255)
SHORE = (236, 222, 180)
STONE = [(206, 204, 198), (188, 186, 182), (222, 220, 212)]
WOOD = Y.WOOD
WOOD_B = Y.WOOD_B
WOOD_D = Y.WOOD_DARK
IRON = Y.IRON
DUCK = (255, 214, 50)
BATT_SHELL = (248, 248, 244)
BATT_WIN = (28, 40, 64)
BATT_FILL = (70, 230, 90)
BATT_FILL_HI = (170, 255, 160)
BUNTING = [(240, 70, 70), (255, 200, 50), (70, 170, 240), (90, 200, 110), (250, 130, 190)]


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


def _ell(out, M, rx, rz, h, pos, color, yaw=0.0, seg=28, **kw):
    """Flat elliptical disc (scaled unit cylinder), centre pos, half-extents rx, rz, thickness h."""
    it = {'kind': 'cyl', 'radius': 0.5, 'height': 1.0, 'segments': seg, 'color': tuple(int(c) for c in color),
          'm': M @ trans(*pos) @ rot_y(yaw) @ scale_m(2 * rx, h, 2 * rz)}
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
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def _rng(seed, idx=0):
    return np.random.default_rng([int(seed), int(idx)])


def _clamp(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def _smooth(x):
    x = _clamp(x)
    return x * x * (3 - 2 * x)


def _tm(M, it):
    """Copy of item `it` re-placed by M (M @ its placement)."""
    d = dict(it)
    if 'm' in d:
        d['m'] = M @ d['m']
    else:
        d['m'] = M @ mat_trs(d.pop('pos', (0, 0, 0)), d.pop('rot', (0, 0, 0)))
        d.pop('pos', None)
        d.pop('rot', None)
    return d


# ---------------------------------------------------------------- textures
_TEX = {}
_CLEAR = Image.new('RGBA', (2, 2), (0, 0, 0, 0))
_FACES = ('front', 'back', 'left', 'right', 'top', 'bottom')


def _all_faces(tex):
    return {f: tex.get(f, _CLEAR) for f in _FACES}


def _tbox(out, size, pos, color, img, key, rot=(0, 0, 0), faces=('top',), M=None, **kw):
    it = {'kind': 'box', 'size': tuple(float(s) for s in size), 'color': tuple(int(c) for c in color),
          'bevel': kw.pop('bevel', False), 'tex': _all_faces({f: img for f in faces}), 'tex_key': key,
          'm': (I4 if M is None else M) @ mat_trs(pos, rot)}
    it.update(kw)
    out.append(it)
    return it


def _font(px):
    for path in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 'DejaVuSans-Bold.ttf'):
        try:
            return ImageFont.truetype(path, px)
        except Exception:
            pass
    return ImageFont.load_default()


def _tex_mown(n_stripes=24):
    key = ('mown', n_stripes)
    if key not in _TEX:
        W, H = 1024, 64
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for i in range(0, n_stripes, 2):
            d.rectangle([i * W / n_stripes, 0, (i + 1) * W / n_stripes - 1, H], fill=(255, 255, 200, 30))
        _TEX[key] = im
    return _TEX[key]


def _tex_marble(seed=0):
    key = ('marble', seed)
    if key not in _TEX:
        W = 256
        im = Image.new('RGBA', (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        rng = _rng(91, seed)
        for k in range(5):
            r = rng.uniform(0, 1, 6)
            x = float(r[0]) * W
            y = 0.0
            pts = []
            while y < W + 20:
                pts.append((x, y))
                x += (float(rng.uniform(-1, 1)) * 22 + 10 * (r[1] - 0.5))
                y += 18 + 14 * float(r[2])
            d.line(pts, fill=(*MARBLE_VEIN, int(38 + 30 * r[3])), width=2 + int(2 * r[4]))
        _TEX[key] = im
    return _TEX[key]


def _tex_plaque(text='YOU'):
    key = ('plaque', text)
    if key not in _TEX:
        W, H = 640, 272
        im = Image.new('RGBA', (W, H), (*BRASS, 255))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([6, 6, W - 7, H - 7], radius=26, outline=(*BRASS_D, 255), width=10)
        d.rounded_rectangle([24, 24, W - 25, H - 25], radius=16, outline=(255, 228, 140, 255), width=4)
        for (x, y) in ((44, 44), (W - 44, 44), (44, H - 44), (W - 44, H - 44)):
            d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(*BRASS_D, 255))
            d.ellipse([x - 4, y - 6, x + 2, y], fill=(255, 236, 170, 255))
        f = _font(176)
        bb = d.textbbox((0, 0), text, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        x0, y0 = (W - tw) / 2 - bb[0], (H - th) / 2 - bb[1] + 2
        d.text((x0 + 4, y0 + 5), text, font=f, fill=(255, 232, 150, 255))      # bevel highlight
        d.text((x0, y0), text, font=f, fill=(74, 40, 14, 255))                  # engraved dark letters
        # top shine streak
        d.polygon([(60, 30), (220, 30), (150, 120), (40, 120)], fill=(255, 255, 255, 40))
        _TEX[key] = im
    return _TEX[key]


def _tex_plank(n=6):
    key = ('planks', n)
    if key not in _TEX:
        W, H = 64, 256
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for i in range(1, n):
            y = i * H / n
            d.rectangle([0, y - 2, W, y + 2], fill=(90, 56, 30, 150))
        _TEX[key] = im
    return _TEX[key]


# ================================================================= shared builders
def blocky_tree(out, x, z, s=1.0, seed=0, idx=0, cheap=False):
    Y.blocky_tree(out, x, z, s=s, seed=seed, idx=idx, cheap=cheap)


def bench(out, x, z, yaw, y0=0.0, L=6.0):
    """Compact park bench (honey slats on green cast legs). Centre (x, y0, z), faces local +Z. Seat top y0+2.0.
    14 items."""
    M = trans(x, y0, z) @ rot_y(yaw)
    for i, zz in enumerate((-0.55, 0.0, 0.55)):
        _box(out, M, (L, 0.3, 0.5), (0, 1.85, zz), WOOD if i % 2 == 0 else WOOD_B)
    for i, yb in enumerate((2.9, 3.6)):
        _box(out, M, (L + 0.1, 0.45, 0.26), (0, yb, -1.05), WOOD_B if i else WOOD, rot=(0, -8, 0))
    for fx in (-L / 2 + 0.4, L / 2 - 0.4):
        _box(out, M, (0.36, 1.7, 0.4), (fx, 0.85, 0.6), IRON)
        _box(out, M, (0.36, 1.7, 0.4), (fx, 0.85, -0.6), IRON)
        _box(out, M, (0.3, 2.6, 0.3), (fx, 2.7, -1.1), IRON, rot=(0, -8, 0))
        _box(out, M, (0.5, 0.25, 1.9), (fx, 2.35, -0.05), IRON)        # armrest
    return M


def lake(out, cx, cz, lobes, seed=0, rim=True, rim_n=34, ducks=(), pads=8, y=0.0):
    """Kidney lake from elliptical lobes [(dx, dz, rx, rz, yaw)]. Shore band, water, ripple dashes, chunky rim
    stones (on the union outline, sampled), lily pads, toy ducks [(x, z, yaw)]."""
    M = trans(cx, y, cz)
    for (dx, dz, rx, rz, yw) in lobes:
        _ell(out, M, rx + 1.3, rz + 1.3, 0.1, (dx, 0.01, dz), SHORE, yaw=yw, cast=False)
    for (dx, dz, rx, rz, yw) in lobes:
        _ell(out, M, rx, rz, 0.1, (dx, 0.05, dz), WATER, yaw=yw, cast=False)
    for (dx, dz, rx, rz, yw) in lobes:
        _ell(out, M, rx * 0.62, rz * 0.62, 0.1, (dx, 0.065, dz), WATER_D, yaw=yw, cast=False)
    rng = _rng(seed, 0)
    # rim stones on the union boundary: march angles around the lake centre, find the outermost lobe hit
    if rim:
        rr = rng.uniform(0, 1, (rim_n, 4))
        for i in range(rim_n):
            a = 2 * math.pi * (i + 0.5 * rr[i][0]) / rim_n
            dvec = (math.cos(a), math.sin(a))
            best = 0.0
            for (dx, dz, rx, rz, yw) in lobes:
                # ray from centre (0,0) to the ellipse boundary: solve in the lobe's frame
                c, s = math.cos(math.radians(yw)), math.sin(math.radians(yw))
                ox, oz = -dx, -dz
                lx, lz = ox * c - oz * s, ox * s + oz * c
                ux, uz = dvec[0] * c - dvec[1] * s, dvec[0] * s + dvec[1] * c
                A = (ux / rx) ** 2 + (uz / rz) ** 2
                B = 2 * (lx * ux / rx ** 2 + lz * uz / rz ** 2)
                C = (lx / rx) ** 2 + (lz / rz) ** 2 - 1
                disc = B * B - 4 * A * C
                if disc > 0:
                    tt = (-B + math.sqrt(disc)) / (2 * A)
                    best = max(best, tt)
            if best <= 0:
                continue
            r = best + 0.55
            px, pz = dvec[0] * r, dvec[1] * r
            sz = 1.1 + 0.7 * float(rr[i][1])
            col = STONE[i % 3]
            _box(out, M, (sz, 0.55 + 0.35 * float(rr[i][2]), sz * 0.9), (px, 0.25, pz), col,
                 rot=(float(rr[i][3]) * 90, 0, 0), cast=False)
    # ripple dashes (light, flat)
    rp = rng.uniform(-1, 1, (10, 3))
    for i, (dx, dz, rx, rz, yw) in enumerate(lobes):
        for k in range(3):
            j = rp[(i * 3 + k) % 10]
            _box(out, M, (2.2 + 1.2 * abs(j[2]), 0.04, 0.22), (dx + j[0] * rx * 0.5, 0.1, dz + j[1] * rz * 0.5),
                 WATER_L, rot=(float(yw), 0, 0), bevel=False, cast=False, emit=0.2)
    # lily pads
    pp = rng.uniform(-1, 1, (pads, 3))
    for i in range(pads):
        dx, dz, rx, rz, yw = lobes[i % len(lobes)]
        px, pz = dx + pp[i][0] * rx * 0.7, dz + pp[i][1] * rz * 0.7
        _cyl(out, M, 0.7 + 0.3 * abs(pp[i][2]), 0.06, (px, 0.1, pz), (96, 186, 80), seg=10, cast=False)
        if i % 3 == 0:
            _box(out, M, (0.35, 0.3, 0.35), (px + 0.2, 0.24, pz), (255, 140, 190), rot=(45, 0, 0), bevel=False)
    for (x, z, yw) in ducks:
        duck(out, cx + x, cz + z, yw, y=y + 0.06)


def duck(out, x, z, yaw, y=0.06, s=1.0):
    """Toy rubber-duck-ish blocky duck floating on the water (6 items)."""
    M = trans(x, y, z) @ rot_y(yaw) @ scale_m(s)
    _box(out, M, (0.9, 0.6, 1.3), (0, 0.3, 0), DUCK)
    _box(out, M, (0.5, 0.4, 0.4), (0, 0.55, -0.55), DUCK, rot=(0, -25, 0))           # tail
    _box(out, M, (0.62, 0.62, 0.62), (0, 1.0, 0.45), DUCK)                              # head
    _box(out, M, (0.4, 0.16, 0.36), (0, 0.92, 0.88), (255, 140, 30), bevel=False)       # beak
    for sx in (-1, 1):
        _box(out, M, (0.06, 0.14, 0.14), (sx * 0.31, 1.1, 0.6), (30, 30, 40), bevel=False, cast=False)


def path(out, pts, w=3.2, y=0.03, color=PATH_C, seg_per=4):
    """Curved light path through control points (Catmull-Rom), flat boxes + joint discs."""
    P = [np.array(p, float) for p in pts]
    P = [P[0]] + P + [P[-1]]
    samp = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(seg_per):
            u = k / seg_per
            u2, u3 = u * u, u * u * u
            q = 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u3)
            samp.append(q)
    samp.append(P[-2])
    for a, b in zip(samp[:-1], samp[1:]):
        L = float(np.hypot(*(b - a)))
        if L < 1e-3:
            continue
        yw = math.degrees(math.atan2(b[0] - a[0], b[1] - a[1]))
        _box(out, I4, (w, 0.08, L + 0.05), ((a[0] + b[0]) / 2, y, (a[1] + b[1]) / 2), color, rot=(yw, 0, 0),
             bevel=False, cast=False)
        _box(out, I4, (w + 0.5, 0.06, L + 0.05), ((a[0] + b[0]) / 2, y - 0.015, (a[1] + b[1]) / 2), PATH_EDGE,
             rot=(yw, 0, 0), bevel=False, cast=False)
    for q in samp[1:-1]:
        _cyl(out, I4, w / 2, 0.08, (q[0], y, q[1]), color, seg=16, cast=False)
    return samp


def bunting(out, a, b, sag=1.2, n=10, seed=0):
    """String of triangular pennants from a to b (world xyz), sagging."""
    a, b = np.array(a, float), np.array(b, float)
    L = float(np.linalg.norm(b - a))
    yw = math.degrees(math.atan2(b[0] - a[0], b[2] - a[2]))
    pts = []
    for i in range(n + 1):
        u = i / n
        p = a + (b - a) * u
        p[1] -= sag * 4 * u * (1 - u)
        pts.append(p)
    for i in range(n):
        p, q = pts[i], pts[i + 1]
        d = q - p
        ln = float(np.linalg.norm(d))
        pit = -math.degrees(math.atan2(d[1], math.hypot(d[0], d[2])))
        _box(out, I4, (0.06, 0.06, ln), tuple((p + q) / 2), (250, 250, 246), rot=(yw, pit, 0), bevel=False,
             cast=False)
        m = (p + q) / 2
        col = BUNTING[(i + seed) % len(BUNTING)]
        # pennant: a thin box rotated 45 deg + clipped look (two boxes make a chunky triangle-ish flag)
        _box(out, I4, (0.06, 0.9, 0.9), (m[0], m[1] - 0.45, m[2]), col, rot=(yw, 0, 45), bevel=False, cast=False)
        _box(out, I4, (0.07, 0.36, 1.05), (m[0], m[1] - 0.12, m[2]), col, rot=(yw, 0, 0), bevel=False, cast=False)
    return L


def clouds(out, specs):
    try:
        import set_sky as S
    except Exception:
        return
    for pos, s, seed in specs:
        out.extend(dict(i, cast=False) for i in S.cloud(pos, size=s, seed=seed))


def hills(out, specs):
    for i, (x, z, r, sy) in enumerate(specs):
        _sph(out, I4, r, (x, -2.0, z), _shade(GROUND, 0.95 + 0.04 * (i % 2)), sc=(1.0, sy, 1.0), cast=False)


# ================================================================= TROPHY BATTERY
def _rrect(out, M, L, H, D, r, pos, color, **kw):
    """Rounded-rectangle slab: profile in local XY (corner radius r), extruded D along Z. 6 items."""
    x, y, z = pos
    _box(out, M, (L, H - 2 * r, D), (x, y, z), color, bevel=False, **kw)
    _box(out, M, (L - 2 * r, H, D), (x, y, z), color, bevel=False, **kw)
    for sx in (-1, 1):
        for sy in (-1, 1):
            _cyl(out, M, r, D, (x + sx * (L / 2 - r), y + sy * (H / 2 - r), z), color, rot=(0, 90, 0), seg=12, **kw)


def trophy_battery(m=None, pos=None, pct=100, glow=1.0, scale=1.0, rot=(0, 0, 0)):
    """Chunky glowing 3D battery trophy. Origin = bottom centre of the body; long axis local +X (nub on +X);
    front +Z. scale 1: body 1.6 x 0.82 x 0.78 (+0.18 nub). 18 items + 1 glow sprite (glow > 0)."""
    if m is None:
        m = mat_trs(pos or (0, 0, 0), rot)
    M = np.asarray(m, float) @ scale_m(scale)
    L, H, D, r = 1.6, 0.82, 0.78, 0.2
    out = []
    g = _clamp(float(glow))
    cy = H / 2
    # white shell (rounded profile)
    _rrect(out, M, L, H, D, r, (0, cy, 0), BATT_SHELL, emit=0.18 + 0.2 * g)
    # dark window (pokes out of the front AND back faces)
    t = 0.13
    _box(out, M, (L - 2 * t, H - 2 * t, D + 0.04), (0, cy, 0), BATT_WIN, bevel=False, emit=0.1)
    # green fill (left-aligned), glowing
    gap = 0.07
    fl = (L - 2 * t - 2 * gap) * _clamp(pct / 100.0)
    if fl > 0.02:
        fc = BATT_FILL if pct > 20 else (240, 60, 50)
        x0 = -L / 2 + t + gap
        _box(out, M, (fl, H - 2 * t - 2 * gap, D + 0.09), (x0 + fl / 2, cy, 0), fc, bevel=False,
             emit=0.55 + 0.45 * g, cast=False)
        # bright highlight strip along the top of the fill
        _box(out, M, (fl * 0.9, 0.07, D + 0.1), (x0 + fl * 0.5, cy + (H - 2 * t - 2 * gap) / 2 - 0.08, 0),
             BATT_FILL_HI, bevel=False, emit=1.0, cast=False)
    # terminal nub (+X)
    _rrect(out, M, 0.2, 0.36, 0.42, 0.08, (L / 2 + 0.09, cy, 0), BATT_SHELL, emit=0.18 + 0.2 * g)
    # glass shine streaks on the front + back
    for zz in (D / 2 + 0.08, -D / 2 - 0.08):
        _box(out, M, (0.09, H - 2 * t - 0.12, 0.02), (-L * 0.18, cy, zz), (255, 255, 255), rot=(0, 0, -20),
             bevel=False, cast=False, alpha=0.55, unlit=True)
    if g > 0:
        try:
            import props as P
            c = M @ np.array([0.1, cy, 0, 1.0])
            out.append(P.glow(tuple(c[:3]), 1.25 * scale * (0.7 + 0.5 * g), (150, 255, 150), strength=0.55 * g,
                          blend='add'))
        except Exception:
            pass
    return out


def trophy_on_fists(style, pose, pct=100, glow=1.0, fit=True):
    """The trophy battery resting on both raised fists of an avatar (pose with both arms up)."""
    import avatar as A
    Hl = A.hand_matrix(style, pose, 'l')
    Hr = A.hand_matrix(style, pose, 'r')
    pl, pr = Hl[:3, 3], Hr[:3, 3]
    st = A.STYLE(style) if hasattr(A, 'STYLE') else None
    try:
        import cast as C
        sty = C.STYLES[style] if isinstance(style, str) else style
        s = float(sty.get('scale', 1.0)) * float(pose.get('scale', 1.0))
    except Exception:
        s = float(pose.get('scale', 1.0))
    xa = pr - pl
    gap = float(np.linalg.norm(xa))
    xa = xa / max(gap, 1e-6)
    # body up: average of the two arms' "away from shoulder" direction (-Y of the hand frames)
    up = -(Hl[:3, 1] + Hr[:3, 1])
    up = up - xa * float(np.dot(up, xa))
    up = up / max(float(np.linalg.norm(up)), 1e-6)
    z = np.cross(xa, up)
    mid = (pl + pr) / 2 + up * (0.5 * s)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = xa, up, z, mid
    sc = _clamp(gap * 1.2 / 1.6, 1.0, 2.4) if fit else 1.0
    return trophy_battery(m=M, pct=pct, glow=glow, scale=sc)


# ================================================================= PARK
PED_STEPS = [  # (width, height, top_y)
    (6.4, 0.6, 0.6), (5.2, 0.6, 1.2), (3.8, 1.6, 2.8), (4.4, 0.4, 3.2)]
PED_TOP = 3.2
PLAZA_R = 10.0
PLAZA_Y = 0.12
LAKE_C = (30.0, -26.0)
LAKE_LOBES = [(-8.0, 2.0, 12.0, 9.0, 10.0), (6.0, -1.0, 13.0, 10.0, -15.0), (0.0, -5.0, 10.0, 7.0, 0.0)]
JETTY = (19.0, -11.0)
PARK_HOUSE_Z = -58.0


def _pedestal(out):
    marble = _tex_marble(0)
    for i, (w, h, top) in enumerate(PED_STEPS):
        col = MARBLE if i != 2 else (246, 244, 238)
        _tbox(out, (w, h, w), (0, top - h / 2, 0), col, marble, ('park_marble',),
              faces=('front', 'back', 'left', 'right'), bevel=True)
    # cornice lip (slightly darker underline) + a thin gold band
    _box(out, I4, (4.0, 0.14, 4.0), (0, 2.86, 0), MARBLE_D, bevel=False)
    _box(out, I4, (3.86, 0.12, 3.86), (0, 0.9 + 0.6 + 0.12, 0), GOLD_D, bevel=False, emit=0.15)
    # corner pilasters on the main block
    for sx in (-1, 1):
        for sz in (-1, 1):
            _box(out, I4, (0.42, 1.6, 0.42), (sx * 1.88, 2.0, sz * 1.88), MARBLE_D)
    # brass plaque "YOU" on the front (+Z) face
    _tbox(out, (2.7, 1.15, 0.12), (0, 2.0, 1.93), BRASS, _tex_plaque('YOU'), ('park_plaque',), faces=('front',),
          emit=0.18)
    _box(out, I4, (2.86, 1.3, 0.06), (0, 2.0, 1.89), BRASS_D, bevel=False)


def _plaza(out):
    _cyl(out, I4, PLAZA_R + 0.6, 0.24, (0, 0.0, 0), KERB, seg=48, cast=False)
    rings = [(PLAZA_R, PLAZA_A), (8.4, PLAZA_B), (7.9, PLAZA_A), (5.6, PLAZA_B), (5.1, PLAZA_A)]
    for i, (r, c) in enumerate(rings):
        _cyl(out, I4, r, 0.04, (0, PLAZA_Y - 0.02 + 0.004 * i, 0), c, seg=48, cast=False)
    # radial joints (thin dark lines) on the outer ring
    for i in range(24):
        a = 2 * math.pi * i / 24
        _box(out, I4, (0.08, 0.02, 1.5), (9.2 * math.sin(a), PLAZA_Y + 0.012, 9.2 * math.cos(a)), (200, 188, 168),
             rot=(math.degrees(a), 0, 0), bevel=False, cast=False)
    # 4 round flower beds on the plaza rim (diagonals) + 4 benches between them (left/right/back sides)
    for i, a in enumerate((45, 135, 225, 315)):
        x, z = 11.8 * math.sin(math.radians(a)), 11.8 * math.cos(math.radians(a))
        _cyl(out, I4, 2.5, 0.5, (x, 0.25, z), KERB, seg=24, cast=False)
        _cyl(out, I4, 2.2, 0.56, (x, 0.28, z), T.DIRT, seg=24, cast=False)
        rng = _rng(17, i)
        cols = rng.integers(0, len(T.FLOWERS), 9)
        jit = rng.uniform(-0.25, 0.25, (9, 2))
        for k in range(9):
            aa = 2 * math.pi * k / 8
            rr = 1.4 if k < 8 else 0.0
            _box(out, I4, (0.62, 0.62, 0.62), (x + rr * math.cos(aa) + jit[k][0], 0.86, z + rr * math.sin(aa) + jit[k][1]),
                 T.FLOWERS[int(cols[k])], rot=(45 + 10 * k, 0, 0))
        _box(out, I4, (1.0, 0.7, 1.0), (x, 0.9, z), (84, 168, 72), rot=(20, 0, 0))


PARK_BENCHES = [(-12.6, 2.5, 100.0), (12.6, 2.5, -100.0), (-8.0, -10.5, 35.0), (8.0, -10.5, -35.0)]


def _park_landscape(out):
    # lawn with mown stripes (stripes along Z) + big ground
    out.append({'kind': 'box', 'size': (3000, 0.1, 3000), 'pos': (0, -0.09, 0), 'color': GROUND, 'bevel': False,
                'cast': False})
    _tbox(out, (170.0, 0.1, 150.0), (0, -0.05, -10.0), GRASS, _tex_mown(28), ('park_mown',), cast=False)
    _plaza(out)
    _pedestal(out)
    # paths
    path(out, [(0, 10.4), (0.5, 20), (-1.5, 32), (0, 48)])
    path(out, [(-10.2, 1.5), (-18, 4), (-26, 0), (-34, -6), (-46, -4)])
    path(out, [(9.4, -3.6), (14, -7.5), (JETTY[0], JETTY[1] + 1.5)])
    path(out, [(-6.5, -8.0), (-10, -18), (-6, -30), (2, -40)], w=2.6)
    # jetty into the lake (planks + posts)
    jx, jz = JETTY
    yw = 150.0
    Mj = trans(jx, 0, jz) @ rot_y(yw)
    _tbox(out, (3.2, 0.3, 10.0), (0, 0.55, 5.0), WOOD, _tex_plank(10), ('park_jetty',), M=Mj, faces=('top',),
          bevel=True)
    for zz in (1.0, 5.0, 9.4):
        for sx in (-1, 1):
            _box(out, Mj, (0.45, 1.6, 0.45), (sx * 1.45, 0.3, zz), WOOD_D)
    for sx in (-1, 1):
        _box(out, Mj, (0.3, 0.9, 0.3), (sx * 1.45, 1.1, 9.4), WOOD_D)
    # lake
    lake(out, LAKE_C[0], LAKE_C[1], LAKE_LOBES, seed=5,
         ducks=[(-6.0, 4.0, 60.0), (-3.5, 5.8, 80.0), (-1.4, 3.9, 70.0), (8.0, -4.0, -120.0)], pads=9)
    # benches around the plaza (face the centre)
    for (x, z, yw) in PARK_BENCHES:
        bench(out, x, z, yw, y0=0.0, L=5.0)
    # trees: frame the plaza (sides + back corners), none straight behind the statue
    specs = [(-24.0, -6.0, 1.2), (-21.0, 12.0, 1.0), (-30.0, 22.0, 1.25), (-16.0, -22.0, 1.15),
             (16.0, 13.0, 0.95), (24.0, 4.0, 1.1), (-36.0, -20.0, 1.3), (-28.0, -36.0, 1.2),
             (46.0, -6.0, 1.2), (52.0, -30.0, 1.3), (8.0, -44.0, 1.1), (-10.0, -46.0, 1.0),
             (30.0, 24.0, 1.1), (-44.0, 8.0, 1.2), (14.0, 34.0, 0.95), (-14.0, 40.0, 1.0)]
    for i, (x, z, s) in enumerate(specs):
        blocky_tree(out, x, z, s=s, seed=23, idx=i)
    far = [(-60.0, -30.0, 1.4), (64.0, 10.0, 1.3), (-62.0, 30.0, 1.3), (70.0, -44.0, 1.4), (40.0, 46.0, 1.3),
           (-40.0, 50.0, 1.3), (-74.0, -6.0, 1.5), (80.0, 30.0, 1.4)]
    for i, (x, z, s) in enumerate(far):
        blocky_tree(out, x, z, s=s, seed=23, idx=40 + i, cheap=True)
    # flower borders along the paths
    Y.flower_bed(out, -7.5, 24.0, 6.0, 1.4, seed=29, idx=0, yaw=90, rows=1)
    Y.flower_bed(out, 7.0, 26.0, 6.0, 1.4, seed=29, idx=1, yaw=90, rows=1)
    Y.flower_bed(out, -20.0, -1.2, 6.0, 1.4, seed=29, idx=2, yaw=75, rows=2)
    Y.flower_bed(out, 16.0, -2.0, 5.0, 1.4, seed=29, idx=3, yaw=-55, rows=2)
    # lamp posts (town style) + bunting between the two back ones
    for (x, z) in ((-11.5, -8.0), (11.5, -8.0), (-14.0, 9.0), (14.0, 9.0)):
        T.lamp_post(out, x, z)
    bunting(out, (-11.5, 8.9, -8.0), (11.5, 8.9, -8.0), sag=2.2, n=14, seed=0)
    bunting(out, (-11.5, 8.9, -8.0), (-14.0, 8.9, 9.0), sag=1.6, n=10, seed=2)
    bunting(out, (11.5, 8.9, -8.0), (14.0, 8.9, 9.0), sag=1.6, n=10, seed=4)
    # back hedge + town houses beyond it
    T.hedge(out, -90.0, -50.0, 90.0, -50.0, h=2.4, w=1.6)
    hz = PARK_HOUSE_Z
    T.house(out, -44.0, hz, 1, T.HOUSES[-40])
    T.house(out, -20.0, hz, 1, dict(T.HOUSES[0], detail=False, flowerbed=False))
    T.house(out, 6.0, hz, 1, dict(T.HOUSES[20], detail=False))
    T.house(out, 30.0, hz, 1, dict(T.HOUSES[40], detail=False))
    T.house(out, 54.0, hz, 1, dict(T.HOUSES[-20], detail=False))
    for i, x in enumerate((-70.0, 76.0)):
        T.simple_house(out, x, hz, 1, 14, 10, 10 + 2 * i, T.WALLS_FILL[i], T.ROOFS_FILL[i + 1], k=0.8,
                       ridge='x', windows=False)
    # hills + clouds (low, beside the sky strip; never behind the battery sun's centre)
    hills(out, [(110.0, -120.0, 50.0, 0.32), (-120.0, -130.0, 56.0, 0.3), (0.0, -190.0, 70.0, 0.28),
                (160.0, 40.0, 50.0, 0.3), (-160.0, 30.0, 50.0, 0.3)])
    clouds(out, [((-90.0, 50.0, -170.0), 1.7, 1), ((95.0, 44.0, -160.0), 1.5, 3), ((150.0, 58.0, -60.0), 1.8, 4),
                 ((-150.0, 52.0, -40.0), 1.6, 6), ((40.0, 70.0, -230.0), 1.6, 2)])


# ---------------------------------------------------------------- the unveil cloth
def _cloth_shape(out, M):
    """Red velvet drape over statue + pedestal top, local origin = pedestal top centre (statue feet).
    Covers x -3.6..3.6, z -2.6..2.6, y -0.75..10.6 (statue scale 1.3, arms up, battery on top)."""
    n = 16
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        ca, sa = math.cos(a), math.sin(a)
        # bottom ring (hangs over the cornice) -> shoulders (wide, the raised arms)
        rb = (2.75, 2.55)
        rt = (3.5, 2.2)
        yb, yt = -0.75, 8.4
        pb = np.array([rb[0] * ca, yb, rb[1] * sa])
        pt = np.array([rt[0] * ca, yt, rt[1] * sa])
        mid = (pb + pt) / 2
        d = pt - pb
        L = float(np.linalg.norm(d))
        yaw = math.degrees(math.atan2(ca, sa))
        tilt = math.degrees(math.atan2(math.hypot(d[0], d[2]), d[1]))
        # fold slab: lean outward (toward the top); alternate tones
        out_dir = np.array([ca, 0, sa])
        lean = float(np.dot(d, out_dir))
        lt = math.degrees(math.atan2(lean, d[1]))
        col = VELVET if i % 2 == 0 else VELVET_D
        if i % 4 == 1:
            col = VELVET_L
        w = 2 * math.pi * 2.9 / n * 1.18
        R = rot_y(yaw) @ rot_x(lt)
        it = {'kind': 'box', 'size': (w, L, 0.5), 'color': col, 'bevel': True,
              'm': M @ trans(*mid) @ R}
        out.append(it)
    # top: puffy crown over the arms/battery
    _sph(out, M, 1.0, (0, 9.0, 0), VELVET, sc=(3.6, 1.7, 2.3))
    _sph(out, M, 1.0, (-1.4, 9.6, 0.2), VELVET_L, sc=(1.6, 1.1, 1.5))
    _sph(out, M, 1.0, (1.5, 9.7, -0.1), VELVET_D, sc=(1.5, 1.0, 1.4))
    _sph(out, M, 1.0, (0.1, 10.1, 0.1), VELVET, sc=(1.4, 0.7, 1.2))
    # inner core so nothing shows between folds
    _box(out, M, (5.6, 8.6, 3.9), (0, 3.9, 0), VELVET_D, bevel=False)
    # gold fringe hem + gold cord with a tassel hanging at the front-left (the pull cord)
    for i in range(20):
        a = 2 * math.pi * i / 20
        _box(out, M, (0.36, 0.42, 0.36), (2.95 * math.cos(a), -0.86, 2.75 * math.sin(a)), GOLD, rot=(math.degrees(a), 0, 0),
             emit=0.25, bevel=False)
    _box(out, M, (0.16, 4.2, 0.16), (-2.2, 4.0, 2.55), GOLD, rot=(0, 0, 8), emit=0.2, bevel=False)
    _sph(out, M, 0.32, (-2.5, 1.85, 2.6), GOLD_D, emit=0.25)
    _box(out, M, (0.5, 0.9, 0.5), (-2.5, 1.25, 2.6), GOLD, emit=0.25)


def cloth_items(unveil, t=0.0):
    """The red velvet cloth. unveil 0 = covering statue + pedestal top; 1 = whipped away (no items)."""
    u = float(unveil)
    if u >= 0.95:
        return []
    out = []
    if u <= 0.0:
        _cloth_shape(out, trans(0, PED_TOP, 0))
        return out
    # 0..0.12 tug: squash + lean toward +X (screen-right); then whip up/right, roll, crumple
    tug = _smooth(u / 0.12)
    f = _clamp((u - 0.12) / 0.83)
    fe = f ** 1.45                             # yanked: accelerates up and away
    sq = 1.0 - 0.06 * tug * (1 - f)
    dx = 0.5 * tug + 22.0 * fe
    dy = -0.25 * tug * (1 - f) + 26.0 * fe + 6.0 * f * f
    dz = 3.0 * fe
    roll = -6.0 * tug - 75.0 * fe
    yaw = 40.0 * fe
    crumple_y = 1.0 - 0.55 * _smooth(f * 1.6)
    crumple_x = 1.0 - 0.25 * _smooth(f * 1.6)
    flutter = math.sin(f * 14.0 + t * 9.0) * 6.0 * f
    M = (trans(dx, PED_TOP + dy, dz) @ rot_y(yaw) @ rot_z(roll + flutter) @ trans(0, 5.0, 0)
         @ scale_m(crumple_x, sq * crumple_y, 1.0) @ trans(0, -5.0, 0))
    _cloth_shape(out, M)
    return out


# ---------------------------------------------------------------- landmarks
def _crowd():
    pts, yaws, ycam = [], [], []
    cam = (6.0, 0.0, 44.0)
    angs = [-132, -117, -102, -88, -74, -62, 62, 74, 88, 102, 117, 132, -148, 148]
    rad = [12.6, 13.8, 12.4, 13.4, 12.2, 13.2, 13.2, 12.2, 13.4, 12.4, 13.8, 12.6, 14.0, 14.0]
    for i, (a, r) in enumerate(zip(angs, rad)):
        rng = _rng(77, i)
        j = rng.uniform(-0.6, 0.6, 2)
        x = r * math.sin(math.radians(a)) + float(j[0])
        z = r * math.cos(math.radians(a)) + float(j[1])
        y = PLAZA_Y if math.hypot(x, z) <= PLAZA_R else 0.0
        pts.append((round(x, 2), y, round(z, 2)))
        yaws.append(round(math.degrees(math.atan2(-x, -z)), 1))
        ycam.append(round(math.degrees(math.atan2(cam[0] - x, cam[2] - z)), 1))
    return pts, yaws, ycam


_CR, _CRY, _CRC = _crowd()
PARK = {
    'statue_base': (0.0, 0.0, 0.0),                   # ground centre of the pedestal
    'statue_feet': (0.0, PED_TOP, 0.0),               # pedestal top centre: the statue's pos
    'plaque': 'YOU',
    'plaque_pos': (0.0, 2.0, 1.99),                   # centre of the plaque face
    'milo': (-6.2, PLAZA_Y, 7.0),                     # front-left of the statue (screen-left), on the plaza
    'crowd': _CR,                                     # 14 points, loose arc around the plaza sides
    'lake_center': (LAKE_C[0], 0.06, LAKE_C[1]),
    'jetty_end': (JETTY[0] + 9.4 * math.sin(math.radians(150)), 0.7, JETTY[1] + 9.4 * math.cos(math.radians(150))),
    'bench_a': (PARK_BENCHES[0][0], 0.0, PARK_BENCHES[0][1]),      # left bench centre (ground)
    'bench_a_sit': None,
    'confetti': [(-4.5, 9.0, 4.0), (4.5, 9.5, 3.0), (0.0, 12.5, 1.5), (-8.0, 7.0, 8.0), (8.0, 7.5, 7.0)],
    'sparkles': [(-1.2, 12.2, 0.6), (1.6, 11.4, 0.8), (0.0, 13.2, 0.5), (-2.2, 9.2, 1.0), (2.4, 9.6, 1.0)],
    'path_front': (0.0, 0.03, 24.0),                  # on the main path, looking at the statue
    'plaza_r': PLAZA_R, 'plaza_y': PLAZA_Y, 'ped_top': PED_TOP,
    'statue_scale': 1.3,
}
_bx, _bz, _byw = PARK_BENCHES[0]
PARK['bench_a_sit'] = (round(_bx + 0.4 * math.sin(math.radians(_byw)), 3), 0.5,
                       round(_bz + 0.4 * math.cos(math.radians(_byw)), 3))
PARK['yaw'] = {
    'statue_feet': 0.0, 'statue_base': 0.0,
    'milo': 18.0,                                    # faces the front cameras, cheated toward the statue
    'milo_to_statue': round(math.degrees(math.atan2(6.2, -7.0)), 1),   # turn to look at the statue
    'crowd': _CRY,                                   # each faces the statue
    'crowd_cam': _CRC,                               # each faces the crowd_wide camera
    'bench_a': _byw,
}
PARK_CAMS = {
    # S15 b1: Milo medium (big, frame-left), the statue (veiled or not) behind him frame-right, sky strip open
    'milo_medium': {'pos': (-8.0, 4.0, 14.0), 'target': (-3.0, 7.0, 1.0), 'fov': 52},
    # S15 b3 hero: low angle; battery top y~735, statue face ~1020, plaque ~1630, pedestal front edge ~1850
    'statue_hero': {'pos': (1.2, 1.2, 24.0), 'target': (0.0, 10.0, 0.0), 'fov': 50},
    # S15 b2 / S03: wide over the plaza, crowd ring, lake right, houses beyond
    'crowd_wide': {'pos': (5.0, 11.0, 34.0), 'target': (1.0, 5.4, -2.0), 'fov': 50},
    # whip pan + zoom: same camera spot (behind the crowd line on the main path); a = tight on Milo's face,
    # b = the whole statue + pedestal inside the subject zone (battery top ~y 725, pedestal foot ~y 1500)
    'whip_a': {'pos': (-1.5, 3.0, 40.0), 'target': (-5.4, 4.2, 7.0), 'fov': 18},
    'whip_b': {'pos': (-1.5, 3.0, 40.0), 'target': (0.0, 9.0, 0.0), 'fov': 44},
}

_CACHE = {}


def park_static():
    if 'park' not in _CACHE:
        out = []
        _park_landscape(out)
        _CACHE['park'] = out
    return _CACHE['park']


def park_items(unveil=1.0, t=0.0):
    """Static park (cached) + the unveil cloth at `unveil` (0 covered .. 1 gone)."""
    return park_static() + cloth_items(unveil, t)


# ================================================================= TILT STREET
FALL = (-1.0, 0.0, 0.0)          # world direction of the sideways "gravity"
TILT_ROLL = 90.0                 # camera roll that makes FALL point down the screen
T_HOUSE_Z = -3.5                 # house fronts
T_HOUSES = [  # (cx, spec)
    (48.0, dict(W=12, D=9, wall_h=11.0, wall=(250, 186, 206), roof=(96, 116, 200), door=(40, 170, 160),
                door_x=-2.6, ridge='x', k=0.75, chimney=3.5, awning=True, flowerbed=False, detail=False,
                windows=[(2.6, 3.4, 2.6, 2.4), (-2.6, 8.2, 2.4, 2.2), (2.6, 8.2, 2.4, 2.2)])),
    (33.0, dict(W=11, D=9, wall_h=8.0, wall=(255, 236, 176), roof=(220, 100, 66), door=(70, 120, 210),
                door_x=2.4, ridge='z', k=0.9, chimney=None, flowerbed=False, detail=False,
                windows=[(-2.4, 4.0, 3.0, 2.6)], shutters=(240, 150, 80))),
    (18.0, dict(W=12, D=9, wall_h=10.5, wall=(160, 208, 250), roof=(236, 176, 52), door=T.RED_DOOR,
                door_x=-2.6, ridge='x', k=0.8, chimney=-3.0, awning=True, flowerbed=False, detail=False,
                windows=[(2.8, 3.4, 2.6, 2.4), (-2.6, 7.9, 2.4, 2.2), (2.8, 7.9, 2.4, 2.2)])),
    (3.0, dict(W=11, D=9, wall_h=8.2, wall=(184, 232, 198), roof=(40, 166, 172), door=(250, 120, 160),
               door_x=-2.4, ridge='z', k=0.9, chimney=None, flowerbed=False, detail=False,
               windows=[(2.4, 4.0, 3.0, 2.6)], shutters=(90, 170, 120))),
    (-12.0, dict(W=11, D=9, wall_h=10.0, wall=(232, 214, 250), roof=(200, 84, 84), door=(90, 70, 180),
                 door_x=2.4, ridge='x', k=0.8, chimney=-3.0, awning=False, flowerbed=False, detail=False,
                 windows=[(-2.4, 3.4, 2.6, 2.4), (-2.4, 7.6, 2.4, 2.2), (2.4, 7.6, 2.4, 2.2)])),
]
T_LAKE_C = (-46.0, -12.0)
T_LAKE_LOBES = [(0.0, 0.0, 20.0, 13.0, 0.0), (-6.0, -6.0, 16.0, 12.0, 20.0), (6.0, 2.0, 13.0, 9.0, -10.0)]
T_SHORE_X = -25.5                # where the house row meets the water (houses tip over here)
T_POST = (-5.0, 0.0, 27.0)       # milo_post base (on the near-side verge lawn, close to the hero camera)
T_ROAD_X0, T_ROAD_X1 = -58.0, 90.0


def _house_local(i):
    """Items of loose house i in its LOCAL frame (origin = front-centre at ground, facing +Z). Cached."""
    key = ('thouse', i)
    if key not in _CACHE:
        out = []
        cx, spec = T_HOUSES[i]
        T.house(out, 0.0, 0.0, 1, spec)
        # a little front step block + mailbox-ish flower box glued to the house so it reads as one toy piece
        _box(out, I4, (spec['W'] + 0.6, 0.6, spec['D'] + 0.6), (0, 0.3, -spec['D'] / 2), _shade(spec['wall'], 0.8),
             bevel=True)
        _CACHE[key] = out
    return _CACHE[key]


def _house_sched():
    """Per house: (start, dur, x0, x_end). Lake-nearest house starts first."""
    out = []
    n = len(T_HOUSES)
    for i, (cx, spec) in enumerate(T_HOUSES):
        order = n - 1 - i                    # i=4 (x=-12) is nearest the lake -> order 0
        start = 0.04 + 0.1 * order
        x_end = -42.0 - 3.0 * ((i * 2) % 5)  # where it ends up (in the lake), spread out
        dur = 0.5 + 0.0 * order
        out.append((start, dur, cx, x_end, spec))
    return out


def _house_state(i, slide):
    """-> (M, visible, impact_slide, impact_point). Pure function of slide."""
    start, dur, x0, x_end, spec = _house_sched()[i]
    W, D, wh = spec['W'], spec['D'], spec['wall_h']
    rng = _rng(311, i)
    r = rng.uniform(-1, 1, 6)
    dist = x0 - x_end
    # where the house's LEADING (-X) wall reaches the shore
    lead = W / 2
    d_shore = (x0 - lead) - T_SHORE_X
    p_shore = math.sqrt(max(d_shore, 0.0) / dist)       # x(p) = x0 - dist * p^2
    p = _clamp((slide - start) / dur, 0.0, 1.0)
    x = x0 - dist * p * p
    yaw = 0.0
    roll = 0.0
    y = 0.0
    zc = T_HOUSE_Z - D / 2
    # skid wobble (sliding on its foundation): yaw jitter + tiny forward tip while accelerating
    if p > 0:
        w = min(1.0, p / 0.15)
        yaw = w * (6.0 * float(r[0]) * math.sin(p * 9.0 + float(r[1])) + 4.0 * float(r[2]) * p)
        roll = w * (3.5 + 2.0 * math.sin(p * 20.0 + float(r[3])))
    # past the shore: tip over the edge (roll toward -X), drop and sink
    q = 0.0
    if p > p_shore:
        q = _clamp((p - p_shore) / max(1e-3, 1.0 - p_shore))
        roll += 38.0 * _smooth(q * 1.4)
        y = -(wh + 6.0) * (q ** 1.6)
    visible = y > -(wh + 5.0)
    pivot_x = x - W / 2
    # rotate about the leading bottom edge (x - W/2, 0, zc)
    M = (trans(pivot_x, y, zc) @ rot_z(roll) @ trans(W / 2, 0, 0) @ rot_y(yaw) @ trans(0, 0, D / 2))
    impact_slide = start + dur * p_shore
    ip_x = T_SHORE_X - 2.5
    return M, visible, impact_slide, (ip_x, 0.1, zc)


def tilt_house_groups(slide=0.0):
    """The 5 loose houses at `slide` (0..1): list of item lists (one per house, rigid). Sunk houses -> []."""
    groups = []
    for i in range(len(T_HOUSES)):
        M, vis, _, _ = _house_state(i, float(slide))
        if not vis:
            groups.append([])
            continue
        groups.append([_tm(M, it) for it in _house_local(i)])
    return groups


def _splash_list():
    sp = []
    for i in range(len(T_HOUSES)):
        _, _, s, pt = _house_state(i, 0.0)
        sp.append((pt, round(s, 4)))
    sp.sort(key=lambda a: a[1])
    return sp


def _tilt_static(out):
    out.append({'kind': 'box', 'size': (3000, 0.1, 3000), 'pos': (0, -0.09, 0), 'color': GROUND, 'bevel': False,
                'cast': False})
    road_len = T_ROAD_X1 - T_ROAD_X0
    rx = (T_ROAD_X0 + T_ROAD_X1) / 2
    T._textured_box(out, (road_len, 0.1, 8.0), (rx, -0.05, 7.0), T.ROAD_C, T._tex_road(road_len, 8.0),
                    ('t_road', road_len), cast=False)
    # kerbs + sidewalks (house side and near side)
    for (z0, z1) in ((0.5, 2.7), (11.3, 13.5)):
        T._textured_box(out, (road_len, 0.16, z1 - z0), (rx, 0.0, (z0 + z1) / 2), T.SIDEWALK_C,
                        T._tex_sidewalk(road_len, z1 - z0), ('t_sw', road_len, z0), cast=False)
    for zk in (2.85, 11.15):
        _box(out, I4, (road_len, 0.44, 0.3), (rx, 0.0, zk), T.KERB_C, bevel=False, cast=False)
    # road end barrier at the park (low end): striped posts
    for k in range(4):
        _box(out, I4, (0.4, 1.4, 0.4), (T_ROAD_X0 - 0.4, 0.7, 4.0 + 2.0 * k), (250, 250, 246))
    # house lawns (house side): static. Lot dividers: low hedges between lots
    lawn = T._tex_lawn()
    for i, (cx, spec) in enumerate(T_HOUSES):
        T._textured_box(out, (15.0, 0.1, 24.5), (cx, -0.05, -11.75), T.GRASS[[-40, -20, 0, 20, 40][i]], lawn,
                        ('lawn',), cast=False)
        # front walk from the sidewalk to the door
        _box(out, I4, (2.0, 0.08, 3.2), (cx + spec['door_x'], 0.0, -1.0), T.SIDEWALK_C, bevel=False, cast=False)
        # mailbox at the kerb (static: they stay, the houses go)
        T._mailbox(out, (cx + (5.6 if spec['door_x'] < 0 else -5.6), 0.0, -0.1), 0.0,
                   T.MAILBOX_COLS[i % len(T.MAILBOX_COLS)], cheap=True, ring=False)
    for xh in (55.5, 40.5, 25.5, 10.5, -4.5):
        T.hedge(out, xh, -20.0, xh, -6.0, h=1.4, w=1.0)
    # backyards / back fence line
    T.board_fence(out, -20.0, -24.0, 62.0, -24.0, h=2.4)
    # near side (camera side): lawn strip, hedge, a few low things; keep the post area clean
    T._textured_box(out, (road_len, 0.1, 24.0), (rx, -0.05, 25.5), (124, 206, 92), lawn, ('lawn',), cast=False)
    # LAKE at the low end (house side)
    lake(out, T_LAKE_C[0], T_LAKE_C[1], T_LAKE_LOBES, seed=9, rim=True, rim_n=40,
         ducks=[(6.0, 10.0, 150.0), (8.5, 9.0, 170.0)], pads=8)
    # a little boat ramp/beach where the house lawns meet the lake
    # PARK at the low end, near side: trees, bench, lamp
    park = [(-62.0, 18.0, 1.2), (-70.0, 8.0, 1.3), (-74.0, 24.0, 1.1), (-64.0, 30.0, 1.15), (-82.0, 14.0, 1.25),
            (-60.0, 4.0, 1.0)]
    for i, (x, z, s) in enumerate(park):
        blocky_tree(out, x, z, s=s, seed=41, idx=i)
    bench(out, -68.0, 18.0, 90.0, L=5.0)
    # high end: a few trees + far houses so the top of the tilted frame is not empty
    for i, (x, z, s) in enumerate([(64.0, -10.0, 1.1), (70.0, 20.0, 1.2), (78.0, -4.0, 1.3), (60.0, 30.0, 1.0)]):
        blocky_tree(out, x, z, s=s, seed=41, idx=20 + i)
    # far row beyond the back fence (static town, gives the "town" read)
    for i, x in enumerate((-8.0, 12.0, 32.0, 52.0, 72.0)):
        T.simple_house(out, x, -30.0, 1, 13, 9, 9 + 3 * (i % 2), T.WALLS_FILL[i % 6], T.ROOFS_FILL[(i * 2 + 1) % 5],
                       k=0.8, ridge='x' if i % 2 else 'z', windows=False)
    # near-side trees (well clear of the post and the camera lines)
    for i, (x, z, s) in enumerate([(30.0, 24.0, 1.0), (-30.0, 26.0, 1.1), (46.0, 20.0, 0.9)]):
        blocky_tree(out, x, z, s=s, seed=41, idx=30 + i, cheap=True)
    T.hedge(out, -50.0, 34.0, 80.0, 34.0, h=1.6)
    # Milo's sturdy lamp post (planted, near side)
    _milo_post(out)
    # other lamp posts on the sidewalks (town style)
    for x in (-36.0, 30.0, 54.0):
        T.lamp_post(out, x, 12.4)
    hills(out, [(-140.0, -120.0, 60.0, 0.3), (60.0, -140.0, 60.0, 0.3), (180.0, -40.0, 50.0, 0.3),
                (-200.0, 20.0, 50.0, 0.3)])
    clouds(out, [((-120.0, 48.0, -150.0), 1.6, 1), ((-20.0, 60.0, -190.0), 1.8, 2), ((90.0, 52.0, -150.0), 1.5, 3),
                 ((180.0, 44.0, -80.0), 1.6, 5)])


POST_H = 10.6


def _milo_post(out):
    x, y0, z = T_POST
    c = (52, 66, 92)
    _cyl(out, I4, 0.7, 0.6, (x, y0 + 0.3, z), _shade(c, 0.85), seg=16)
    _cyl(out, I4, 0.5, 0.5, (x, y0 + 0.85, z), c, seg=16)
    _cyl(out, I4, 0.27, POST_H, (x, y0 + POST_H / 2, z), c, seg=14)
    for yy in (3.0, 6.0):
        _cyl(out, I4, 0.34, 0.22, (x, y0 + yy, z), _shade(c, 1.2), seg=14)
    # lantern head
    _box(out, I4, (1.2, 0.3, 1.2), (x, y0 + POST_H + 0.1, z), c)
    _box(out, I4, (0.85, 1.0, 0.85), (x, y0 + POST_H + 0.75, z), (255, 248, 220), cast=False, emit=0.2)
    _box(out, I4, (1.4, 0.35, 1.4), (x, y0 + POST_H + 1.4, z), c)
    _box(out, I4, (0.45, 0.4, 0.45), (x, y0 + POST_H + 1.75, z), c)


def milo_hang_pose(**over):
    """Milo clinging to 'milo_post' with his body streaming toward -X (the fall direction)."""
    p = {'pos': TILT['milo_hang'], 'yaw': 0.0, 'roll': -90.0, 'arm_l': (180.0, 0.0), 'arm_r': (180.0, 0.0),
         'leg_l': (8.0, 6.0), 'leg_r': (-6.0, -4.0), 'face': 'shocked'}
    p.update(over)
    return p


def splash_items(pos, t, size=1.0, up=(0.0, 1.0, 0.0)):
    """Chunky toy splash at pos (on the water), t = seconds since impact (nothing before 0 / after ~1.3 s).
    Pure function. Ring of foam blocks + a central column + droplets on ballistic arcs (gravity along -up)."""
    t = float(t)
    if t < 0 or t > 1.3:
        return []
    U = np.array(up, float)
    U /= np.linalg.norm(U)
    ref = np.array([0.0, 0.0, 1.0]) if abs(U[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    A = np.cross(U, ref)
    A /= np.linalg.norm(A)
    B = np.cross(A, U)
    Rb = np.eye(4)
    Rb[:3, 0], Rb[:3, 1], Rb[:3, 2] = A, U, B
    M = trans(*pos) @ Rb @ scale_m(size)
    out = []
    s = 1.0
    # flat foam disc spreading on the water
    k = _clamp(t / 0.35)
    fade = 1.0 - _smooth((t - 0.6) / 0.7)
    rr = 1.2 + 4.0 * (1 - (1 - k) ** 2)
    out.append({'kind': 'cyl', 'radius': rr, 'height': 0.12, 'segments': 28, 'color': (236, 248, 255),
                'm': M @ trans(0, 0.08, 0), 'alpha': 0.75 * fade, 'cast': False, 'emit': 0.3})
    # crown ring of chunky foam blocks rising then falling
    n = 12
    h = 3.2 * math.sin(math.pi * _clamp(t / 0.9)) * s
    for i in range(n):
        a = 2 * math.pi * i / n
        rad = 1.6 + 3.0 * (1 - (1 - _clamp(t / 0.6)) ** 2)
        bh = max(0.05, h * (0.75 + 0.25 * math.sin(i * 2.1)))
        if bh < 0.1:
            continue
        sc = 1.0 - 0.6 * _smooth((t - 0.7) / 0.6)
        out.append({'kind': 'box', 'size': (0.9 * sc, bh, 0.9 * sc), 'color': (250, 252, 255) if i % 2 else (190, 230, 255),
                    'bevel': True, 'cast': False, 'emit': 0.2,
                    'm': M @ trans(rad * math.cos(a), bh / 2, rad * math.sin(a)) @ rot_y(-math.degrees(a)) @ rot_z(
                        -14 * (1 if i % 2 else 0.6))})
    # central burst: a stubby tapered plume of tumbling foam cubes (shoots up, collapses)
    ch = 5.0 * math.sin(math.pi * _clamp(t / 0.8)) ** 0.8
    if ch > 0.3:
        shrink = 1 - 0.45 * _clamp(t / 0.8)
        for j in range(5):
            u = (j + 0.5) / 5
            sz = (1.9 - 1.1 * u) * shrink
            ang = 37.0 * j + 160.0 * t
            out.append({'kind': 'box', 'size': (sz, sz, sz), 'bevel': True, 'cast': False, 'emit': 0.25,
                        'color': (250, 252, 255) if j % 2 else (200, 236, 255),
                        'm': M @ trans(0.35 * math.sin(j * 2.4), ch * u, 0.35 * math.cos(j * 1.7)) @ rot_y(ang) @ rot_x(ang * 0.6)})
    # droplets
    g = 22.0
    for i in range(14):
        rng = _rng(907, i)
        r = rng.uniform(0, 1, 5)
        a = 2 * math.pi * r[0]
        v_up = 9.0 + 6.0 * r[1]
        v_out = 3.0 + 4.0 * r[2]
        yv = v_up * t - 0.5 * g * t * t
        if yv < -0.2:
            continue
        d = v_out * t
        sz = (0.35 + 0.35 * r[3]) * (1 - 0.5 * _clamp(t / 1.2))
        out.append({'kind': 'box', 'size': (sz, sz, sz), 'color': (240, 250, 255) if r[4] > 0.4 else (150, 214, 255),
                    'bevel': True, 'cast': False, 'emit': 0.3,
                    'm': M @ trans(d * math.cos(a), 0.4 + yv, d * math.sin(a)) @ rot_y(r[4] * 90) @ rot_x(r[3] * 60 + t * 200)})
    return out


# ---------------------------------------------------------------- tilt landmarks + cameras
_HANG_X = T_POST[0] - 5.8 - 0.0        # feet x so the raised fists reach the pole (fist at body-y 5.8)
TILT = {
    'milo_post': T_POST,                               # base of Milo's lamp post (pole axis = world Y)
    'milo_post_top': (T_POST[0], T_POST[1] + POST_H, T_POST[2]),
    'milo_hang': (round(_HANG_X, 3), 6.4, T_POST[2] + 0.55),   # avatar 'pos' (feet point) for milo_hang_pose()
    'milo_stand': (T_POST[0] + 1.4, 0.0, T_POST[2] + 0.6),   # Milo standing by his post before the tilt (yaw 0)
    'houses': [(cx, 0.0, T_HOUSE_Z) for cx, _ in T_HOUSES],     # front-centre of each loose house at slide 0
    'lake_center': (T_LAKE_C[0], 0.06, T_LAKE_C[1]),
    'shore_x': T_SHORE_X,
    'car_start': (40.0, 0.0, 7.0),                      # on the road centre, uphill (+X)
    'car_end': (T_ROAD_X0 + 1.0, 0.0, 7.0),             # end of the road (low end) where it leaves into the park
    'car_rest': (-60.6, 0.0, 14.2),                     # among the park trees, against TILT['car_tree']
    'car_tree': (-62.0, 0.0, 18.0),                     # tree trunk the car rests against (fall side)
    'bench': (-68.0, 0.0, 18.0),
    'fall': FALL,
    'roll': TILT_ROLL,
    'post_h': POST_H,
}
TILT['yaw'] = {
    'car_start': -90.0, 'car_end': -90.0,   # nose toward -X (rolling downhill)
    'car_rest': -60.0,                      # nose toward -X, a bit toward +Z, among the trees
    'milo_hang': 0.0,
}
TILT['splash'] = _splash_list()

_TC = {'pos': (-8.0, 15.0, 52.0), 'target': (-8.0, 6.0, -6.0), 'fov': 58}


def tilt_cam(k):
    """S12 hero camera: same position/target, roll = 90*k (screen-up becomes +X; the fall (-X) points down)."""
    c = dict(_TC)
    c['roll'] = TILT_ROLL * float(k)
    return c


TILT_CAMS = {
    # before the tilt: the street, Milo standing by his post (frame-right), houses behind, lake far left
    'upright_wide': {'pos': (-8.0, 8.0, 52.0), 'target': (-2.5, 6.5, 0.0), 'fov': 46, 'roll': 0.0},
    'tilt_k0': tilt_cam(0.0),
    'tilt_k1': tilt_cam(1.0),
    # S12 b4: deadpan close-up at car_rest, world still tilted (roll 90: the fall -X points down the screen)
    'steve_close': {'pos': (-47.0, 4.5, 34.0), 'target': (-60.6, 2.4, 14.2), 'fov': 36, 'roll': 90.0},
    # S12 b5: Milo hanging off the post (post = horizontal bar near the top of frame), open sky screen-left
    'milo_post_close': {'pos': (T_POST[0] - 2.0, 6.0, T_POST[2] + 19.0), 'target': (T_POST[0] - 1.9, 7.6, T_POST[2]),
                        'fov': 40, 'roll': 90.0},
}


def tilt_static():
    if 'tilt' not in _CACHE:
        out = []
        _tilt_static(out)
        _CACHE['tilt'] = out
    return _CACHE['tilt']


def tilt_items(slide=0.0, t=0.0):
    """Static street (cached) + the loose houses at `slide` 0..1."""
    out = list(tilt_static())
    for g in tilt_house_groups(slide):
        out += g
    return out


if __name__ == '__main__':
    import time
    t0 = time.time()
    a = park_items(0.0)
    b = park_items(1.0)
    c = tilt_items(0.0)
    print('park static', len(park_static()), 'with cloth', len(a), 'unveiled', len(b))
    print('tilt static', len(tilt_static()), 'with houses', len(c), [len(g) for g in tilt_house_groups(0.0)])
    print('splash', TILT['splash'])
    print(f'build {time.time() - t0:.2f}s')
