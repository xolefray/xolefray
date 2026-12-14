"""set_yard.py - sunny school courtyard with the hero wooden bench (S11-S15).  Owner: YARD agent.

CONTRACT
    items = yard_items(doors=0.0)     # static part cached (never mutate it) + the two glass door leaves built per
                                      # call. doors 0..1 swings both leaves OUTWARD (+Z) 0..100 deg; values up to
                                      # 1.2 are allowed for a burst overshoot (clamped to -0.1..1.2).
    YARD                              # landmarks (world xyz, ground y=0) + YARD['yaw'][name] + numbers
    CAMS                              # suggested camera dicts {'pos','target','fov'} (tuned for 1080x1920)
    door_leaf_items(doors)            # only the two moving leaves (if you cache yard_static() yourself)
    yard_static()                     # cached static list (what yard_items adds the leaves to)

LAYOUT (Y up, ground y=0, 1 unit ~ 1 stud, avatar 5.2 tall; yaw 0 faces +Z)
    SCHOOL back facade: front plane z = -30, spans x -38..30, flat roof y 15 (parapet 16). Ground floor = red
    brick, upper floor = cream, white cornice, teal parapet cap. A cream side wing comes forward on the left
    (x -38..-28, z -30..-12). GLASS DOUBLE EXIT DOORS centred at x = 0 (opening x -2.7..2.7, sill y 0.45,
    7.2 tall) on a landing (top y 0.45, z -30..-26.6) + one step (top 0.22, to z -25.6). The leaves hinge at
    x = +-2.6 and swing out toward +Z. Push bars at y ~3.6. Red striped awning above (y ~9.2). Through the
    glass: a bright hallway with blue lockers.
    PATH (light pavers, top y 0.04, 3.6 wide): straight from the step (z -25.6) to z -10 on x = 0, then a
    diagonal to the GRAVEL apron (warm tan, top y 0.05) in front of / left of the bench: the skid strip.
    BENCH centred (8, 0, 0), long axis = X, faces +Z (toward the usual cameras). Seat = 4 chunky honey-wood
    slats, x 3.75..12.25 (8.5 long), z -1.1..+1.1 (2.2 deep), top y 2.0. Backrest slats behind the seat
    (z ~ -1.45), lowest slat at y 3.15 so a body lying on its back with arms out fits under it. Low chunky
    end caps (top y 2.5) at both ends, NOTHING taller on the seat ends. Dark-green cast legs.
    TREES (blocky cube canopies): hero BENCH TREE behind-right of the bench (trunk (14.5, 0, -7.5), canopy
    bottom ~y 8.5). Its long branch reaches forward-left (from y ~10.4) and ends in the HIDING CLUMP of leaf
    cubes hanging at YARD['hide_clump'] = (7.3, 6.95, 3.15) (see HIDING below). More trees along the facade,
    the left hedge, the right fence and the far field. Hedges, flower beds, a bike rack with two bikes, a lamp
    post, a bin, a low white picket fence along x = +24.4, rolling green hills + 7 clouds far away.
ITEMS: 570 static + 18 door-leaf items = 588 (+ ~45 for two avatars). Warm render 1080x1920 with two avatars
    ~0.22-0.29 s (llvmpipe, 4 shared cores).

HIDING MAYA'S BADGE (S11-S12)
    The hiding clump (8 tilted leaf cubes, ~3.3 wide, bottom y ~6.2, top ~8.3) hangs ~4.5 units in FRONT
    (+Z) and 2 units right of the seated-Maya spot, exactly on the sight lines of the two FRONT-RIGHT cameras
    sprint_wide and bench_two_shot through the point 1 unit above her hair (where her badge would sit).
    Through those two cameras the leaves cover the air directly above her head (not her face) => do not draw
    Maya's badge there (it is "behind the leaves"). The clump position was solved numerically against both
    cameras: if you move sprint_wide / bench_two_shot more than ~1 unit or change Maya's sit spot, re-check.
    maya_close looks from the front, slightly left (Milo's side) and low: the clump is ~400 px outside the
    frame on the right and the air above her head is clean blue sky => reveal the badge there (S13).
    bench_wide / final_wide (front-right): the clump sits high between Milo's badge (frame-left) and lying
    Maya's badge (frame-right, her head is at the +X end), ~200 px from each badge centre.

STAGING / POSE RECIPES (cast keys 'maya' / 'milo'; seat surface y = YARD['seat_y'] = 2.0)
    Seated Maya (legs forward, thighs resting on the seat, knees over the front edge):
        {'pos': YARD['sit_pos'], 'yaw': 0, 'leg_l': (90, 0), 'leg_r': (90, 0)}        sit_pos = (5.3, 0.5, -0.35)
        R6 legs are 1 thick around the hip line, so the hips sit 0.5 ABOVE the seat (bench_seat = hips =
        (5.3, 2.5, -0.35)). The brief's approximation pos y = seat_y - 2.0 sinks the thighs 0.5 into the slats;
        use seat_y - 1.5. Arms hanging end at y 2.5 (just above the seat). Looking up at Milo:
        'head_yaw': -30, 'head_pitch': -12. With avatar.sit(pose, seat_y) (CAST, later): sit(pose, YARD['seat_y']).
    Lying flat ACROSS the seat like a plank, on her side, face to the front cameras, head toward +X (tip_side):
        {'pos': YARD['lie_feet'], 'yaw': 0, 'roll': -90, 'arm_l': (0, 0), 'arm_r': (0, 0), 'leg_l': 0,
         'leg_r': 0, 'ground': True}                       lie_feet = (3.9, 2.0, -0.35); head top ends x ~9.4
        (roll -90 tips the top toward +X; ground=True rests the lowest point on y 2.0). On her back instead:
        {'pos': (3.9, 2.0, -0.2), 'yaw': -90, 'pitch': -90, 'ground': True, arms (0,0)} (feet -X, head +X) - the arms overhang the
        front/back edge, the back one slips under the raised backrest (lowest slat y 3.15). With the CAST
        plank(): plank(pose, pitch=90, roll=..., y=YARD['seat_y']).
        Tip pivot: she tips to +X about the seat's +X-side of her hips; hips end ~0.6 right of where she sat.
    Milo frozen mid-wave beside the bench's left end, facing Maya (cheated 3/4 to the front-right cameras):
        {'pos': YARD['milo_stand'], 'yaw': YARD['yaw']['milo_stand']}   milo_stand = (2.2, 0, 1.9), yaw 75
        Raised wave arm = arm_r (the 'r' side points back-left at yaw 75) or arm_l (toward camera): both clear.
    Door burst: Milo at YARD['door_out'] (on the landing, y 0.45) running +Z toward CAMS['door_burst'].
    Sprint: door_out -> run_a -> run_b (path bend) -> run_c (gravel) -> skid_stop -> milo_stand (yaw ramps
        0 -> 21 -> 75). Dust puffs at YARD['dust'] points (gravel surface, y 0.05).
    Bird (S15): bird_from (off-screen high right of final_wide) -> a perch on Milo's raised arm (use
        avatar.hand_matrix); YARD['bird_perch_bench'] = a spot on the backrest top rail if needed.
    Late-afternoon S15 look: look_final(center=None, radius=30) = world.blend(look('day'), look('gold'), 0.25)
        with the zenith kept blue.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, trans, rot_y, rot_x, rot_z, scale_m

I4 = np.eye(4)

# ---------------------------------------------------------------- palette
GROUND = (112, 198, 84)
GRASS = (122, 210, 90)
GRASS_B = (114, 202, 88)
PAVER = (226, 218, 200)
GRAVEL = (222, 196, 150)
DIRT = (140, 96, 66)
BRICK = (196, 88, 70)
BRICK_DARK = (160, 70, 58)
CREAM = (252, 238, 204)
WHITE = (250, 250, 246)
TEAL = (40, 164, 170)
TRUNK = (132, 90, 58)
TRUNK_DARK = (110, 74, 48)
LEAF = [(78, 182, 78), (98, 198, 86), (64, 162, 82), (122, 206, 92), (88, 172, 70)]
HEDGE = (66, 156, 74)
HEDGE_TOP = (86, 176, 82)
FLOWERS = [(255, 92, 124), (255, 210, 60), (255, 255, 255), (186, 112, 240), (255, 150, 60), (255, 120, 190)]
WOOD = (204, 140, 78)
WOOD_B = (188, 124, 66)
WOOD_DARK = (150, 98, 54)
IRON = (54, 104, 84)
GLASS_C = (170, 218, 246)
ALU = (214, 222, 230)
LOCKER = (70, 130, 220)
AWNING_A = (232, 64, 64)
METAL = (130, 138, 150)

# ---------------------------------------------------------------- key numbers
FACADE_Z = -30.0
DOOR_X = 0.0
SILL_Y = 0.45
DOOR_W = 2.6           # one leaf
DOOR_H = 7.2
BENCH_C = (8.0, 0.0, 0.0)
SEAT_Y = 2.0
SEAT_X0, SEAT_X1 = 3.75, 12.25
SEAT_Z0, SEAT_Z1 = -1.1, 1.1
BACK_Z = -1.45


# ---------------------------------------------------------------- item helpers
def _box(out, M, size, pos, color, rot=(0, 0, 0), bevel=True, **kw):
    it = {'kind': 'box', 'size': tuple(float(s) for s in size), 'm': M @ mat_trs(pos, rot),
          'color': tuple(int(c) for c in color), 'bevel': bevel}
    it.update(kw)
    out.append(it)
    return it


def _cyl(out, M, r, h, pos, color, rot=(0, 0, 0), seg=16, **kw):
    it = {'kind': 'cyl', 'radius': r, 'height': h, 'segments': seg, 'm': M @ mat_trs(pos, rot),
          'color': tuple(int(c) for c in color)}
    it.update(kw)
    out.append(it)
    return it


def _sph(out, M, r, pos, color, sc=(1, 1, 1), **kw):
    it = {'kind': 'sphere', 'radius': r, 'm': M @ trans(*pos) @ scale_m(*sc), 'color': tuple(int(c) for c in color)}
    it.update(kw)
    out.append(it)
    return it


def _shade(c, k):
    return tuple(int(max(0, min(255, v * k))) for v in c)


def _mixc(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def _rng(seed, idx=0):
    return np.random.default_rng([int(seed), int(idx)])


# ---------------------------------------------------------------- textures (no text anywhere)
_TEX = {}
_CLEAR = Image.new('RGBA', (2, 2), (0, 0, 0, 0))
_FACES = ('front', 'back', 'left', 'right', 'top', 'bottom')


def _all_faces(tex):
    return {f: tex.get(f, _CLEAR) for f in _FACES}


def _tex_brick(w_units, h_units):
    key = ('brick', w_units, h_units)
    if key not in _TEX:
        ppu = 24
        W, H = int(min(4096, w_units * ppu)), int(min(1024, h_units * ppu))
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        bh, bw = 0.5 * ppu, 1.5 * ppu
        rows = int(H / bh) + 1
        rng = _rng(31, 0)
        for r in range(rows):
            y = H - (r + 1) * bh
            off = (bw / 2) if r % 2 else 0
            x = -off
            while x < W:
                v = float(rng.uniform(-1, 1))
                col = (255, 255, 255, int(18 + 14 * v)) if v > 0 else (0, 0, 0, int(20 - 14 * v))
                d.rectangle([x + 2, y + 2, x + bw - 2, y + bh - 2], fill=col)
                x += bw
            d.rectangle([0, y - 1, W, y + 1], fill=(250, 236, 214, 150))
        for r in range(rows):
            y = H - (r + 1) * bh
            off = (bw / 2) if r % 2 else 0
            x = -off
            while x < W:
                d.rectangle([x - 1, y, x + 1, y + bh], fill=(250, 236, 214, 150))
                x += bw
        _TEX[key] = im
    return _TEX[key]


def _tex_pavers(along, width):
    key = ('pav', along, width)
    if key not in _TEX:
        ppu = 24
        W, H = int(min(4096, along * ppu)), int(width * ppu)
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        tile = 1.8 * ppu
        rows = int(H / (0.9 * ppu)) + 1
        for r in range(rows):
            y = r * 0.9 * ppu
            d.rectangle([0, y - 1, W, y + 1], fill=(150, 138, 120, 120))
            off = (tile / 2) if r % 2 else 0
            x = -off
            while x < W:
                d.rectangle([x - 1, y, x + 1, y + 0.9 * ppu], fill=(150, 138, 120, 120))
                x += tile
        d.rectangle([0, 0, W, 4], fill=(170, 160, 140, 200))
        d.rectangle([0, H - 5, W, H], fill=(170, 160, 140, 200))
        _TEX[key] = im
    return _TEX[key]


def _tex_gravel(w_units, d_units):
    key = ('grav', w_units, d_units)
    if key not in _TEX:
        ppu = 20
        W, H = int(w_units * ppu), int(d_units * ppu)
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        rng = _rng(57, int(w_units * 10 + d_units))
        n = int(W * H / 30)
        xs = rng.uniform(0, W, n)
        ys = rng.uniform(0, H, n)
        vs = rng.uniform(0, 1, n)
        for x, y, v in zip(xs, ys, vs):
            if v < 0.5:
                d.ellipse([x - 1.6, y - 1.2, x + 1.6, y + 1.2], fill=(120, 90, 60, 70))
            else:
                d.ellipse([x - 1.4, y - 1.0, x + 1.4, y + 1.0], fill=(255, 250, 235, 90))
        _TEX[key] = im
    return _TEX[key]


def _tex_lawn(w_units, d_units, stripe=4.0):
    key = ('lawn', w_units, d_units, stripe)
    if key not in _TEX:
        W = 512
        H = 64
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        n = max(1, int(w_units / stripe))
        for i in range(0, n, 2):
            d.rectangle([i * W / n, 0, (i + 1) * W / n, H], fill=(255, 255, 200, 22))
        _TEX[key] = im
    return _TEX[key]


def _tex_glass():
    key = ('glass',)
    if key not in _TEX:
        W = 128
        im = Image.new('RGBA', (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.polygon([(18, W), (44, W), (W, 30), (W, 8)], fill=(255, 255, 255, 80))
        d.polygon([(54, W), (62, W), (W, 64), (W, 56)], fill=(255, 255, 255, 60))
        d.rectangle([W / 2 - 5, 0, W / 2 + 5, W], fill=(250, 250, 246, 255))
        d.rectangle([0, W / 2 - 5, W, W / 2 + 5], fill=(250, 250, 246, 255))
        d.rectangle([0, 0, W, 4], fill=(250, 250, 246, 255))
        _TEX[key] = im
    return _TEX[key]


def _tex_awning():
    key = ('awning',)
    if key not in _TEX:
        W, H = 512, 64
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        n = 12
        for i in range(1, n, 2):
            d.rectangle([i * W / n, 0, (i + 1) * W / n, H], fill=(255, 255, 250, 255))
        _TEX[key] = im
    return _TEX[key]


def _tex_clock():
    key = ('clock',)
    if key not in _TEX:
        W = 128
        im = Image.new('RGBA', (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c = W / 2
        for i in range(12):
            a = 2 * math.pi * i / 12
            r0, r1 = 44, 54
            d.line([(c + r0 * math.sin(a), c - r0 * math.cos(a)), (c + r1 * math.sin(a), c - r1 * math.cos(a))],
                   fill=(50, 56, 70, 255), width=5 if i % 3 == 0 else 3)
        d.line([(c, c), (c + 26, c - 16)], fill=(50, 56, 70, 255), width=7)       # hour hand (~3:50 pm)
        d.line([(c, c), (c - 22, c - 34)], fill=(50, 56, 70, 255), width=5)       # minute hand
        d.ellipse([c - 6, c - 6, c + 6, c + 6], fill=(230, 60, 60, 255))
        _TEX[key] = im
    return _TEX[key]


def _tbox(out, size, pos, color, img, key, rot=(0, 0, 0), faces=('top',), **kw):
    it = {'kind': 'box', 'size': tuple(float(s) for s in size), 'pos': tuple(pos), 'rot': tuple(rot),
          'color': tuple(color), 'bevel': False, 'tex': _all_faces({f: img for f in faces}), 'tex_key': key}
    it.update(kw)
    out.append(it)
    return it


# ---------------------------------------------------------------- props of the set
def blocky_tree(out, x, z, s=1.0, seed=0, idx=0, cheap=False, lean=0.0, trunk=None):
    """Original blocky tree: square trunk + a canopy of bevelled cubes in 3-4 greens. Height ~ 11*s."""
    rng = _rng(seed, idx)
    yaw0 = float(rng.uniform(0, 90))
    tilt = [float(v) for v in rng.uniform(-8, 8, 8)]
    pick = [int(v) for v in rng.integers(0, len(LEAF), 8)]
    jit = rng.uniform(-0.35, 0.35, (8, 3))
    M = trans(x, 0, z) @ rot_y(yaw0)
    th = 5.2 * s if trunk is None else float(trunk)
    _box(out, M, (1.0 * s, th, 1.0 * s), (lean * th / 2, th / 2, 0), TRUNK, rot=(0, 0, -math.degrees(lean) * 0.5))
    _box(out, M, (1.4 * s, 0.5 * s, 1.4 * s), (0, 0.25 * s, 0), TRUNK_DARK, bevel=True)     # root flare
    cx, cy = lean * th, th + 2.0 * s
    _box(out, M, (5.6 * s, 4.2 * s, 5.6 * s), (cx, cy + 0.6 * s, 0), LEAF[pick[0]], rot=(12, tilt[0], 0))
    if cheap:
        _box(out, M, (3.6 * s, 3.0 * s, 3.6 * s), (cx + 0.6 * s, cy + 3.0 * s, -0.4 * s), LEAF[pick[1]],
             rot=(40, tilt[1], 0))
        return
    lobes = [(2.4, -0.6, 1.2, 3.4), (-2.5, -0.2, -0.8, 3.2), (0.4, -0.8, -2.6, 3.0), (-0.6, -0.9, 2.6, 3.1),
             (0.5, 2.6, 0.3, 3.6), (1.8, 1.6, -1.6, 2.6)]
    for i, (lx, ly, lz, ls) in enumerate(lobes):
        j = jit[i]
        _box(out, M, (ls * s,) * 3, (cx + (lx + j[0]) * s, cy + (ly + j[1]) * s, (lz + j[2]) * s),
             LEAF[pick[i + 1]], rot=(float(i * 23 % 45), tilt[i + 1], 0))


def hedge(out, x0, z0, x1, z1, h=1.8, w=1.4):
    L = math.hypot(x1 - x0, z1 - z0)
    yaw = math.degrees(math.atan2(x1 - x0, z1 - z0))
    M = trans((x0 + x1) / 2, 0, (z0 + z1) / 2) @ rot_y(yaw)
    _box(out, M, (w, h, L), (0, h / 2, 0), HEDGE)
    _box(out, M, (w - 0.2, 0.3, L - 0.2), (0, h + 0.08, 0), HEDGE_TOP)


def flower_bed(out, x, z, length, depth=1.4, seed=0, idx=0, yaw=0.0, rows=1, border=True):
    M = trans(x, 0, z) @ rot_y(yaw)
    if border:
        _box(out, M, (length + 0.4, 0.4, depth + 0.4), (0, 0.2, 0), (236, 230, 220), cast=False)
    _box(out, M, (length, 0.44, depth), (0, 0.22, 0), DIRT, cast=False, bevel=False)
    rng = _rng(seed, idx)
    n = max(2, int(length / 1.1))
    cols = rng.integers(0, len(FLOWERS), n * rows)
    jit = rng.uniform(-0.18, 0.18, (n * rows, 2))
    hs = rng.uniform(0.0, 0.25, n * rows)
    k = 0
    for r in range(rows):
        zz = (r + 0.5) * depth / rows - depth / 2
        for i in range(n):
            fx = -length / 2 + (i + 0.5) * length / n
            col = FLOWERS[int(cols[k])]
            _box(out, M, (0.6, 0.6, 0.6), (fx + jit[k][0], 0.75 + hs[k], zz + jit[k][1]), col, rot=(45, 0, 0))
            k += 1
    # a couple of leafy tufts between the blooms
    for i in range(max(1, n // 3)):
        fx = -length / 2 + (i * 3 + 1.0) * length / n
        _box(out, M, (0.9, 0.5, 0.9), (fx, 0.55, 0), (84, 168, 72), rot=(20, 0, 0))


def picket_fence(out, x0, z0, x1, z1, h=2.2, spacing=0.9, color=WHITE):
    L = math.hypot(x1 - x0, z1 - z0)
    yaw = math.degrees(math.atan2(x1 - x0, z1 - z0))
    M = trans(x0, 0, z0) @ rot_y(yaw)
    for ry in (h * 0.32, h * 0.72):
        _box(out, M, (0.14, 0.26, L), (-0.12, ry, L / 2), _shade(color, 0.93), bevel=False)
    n = int(L / spacing)
    for i in range(n + 1):
        zz = i * L / max(n, 1)
        _box(out, M, (0.14, h, 0.42), (0.0, h / 2, zz), color)
        _box(out, M, (0.14, 0.3, 0.3), (0.0, h, zz), color, rot=(0, 45, 0), bevel=False)


def lamp_post(out, x, z):
    c = (52, 70, 92)
    _cyl(out, I4, 0.45, 0.5, (x, 0.25, z), c, seg=12)
    _cyl(out, I4, 0.17, 8.4, (x, 4.4, z), c, seg=10)
    _box(out, I4, (0.9, 0.25, 0.9), (x, 8.6, z), c)
    _box(out, I4, (0.7, 0.9, 0.7), (x, 9.15, z), (255, 248, 220), cast=False, emit=0.15)
    _box(out, I4, (1.1, 0.3, 1.1), (x, 9.7, z), c)
    _box(out, I4, (0.4, 0.3, 0.4), (x, 10.0, z), c)


def bin_(out, x, z):
    _cyl(out, I4, 0.75, 2.2, (x, 1.1, z), (60, 150, 110), seg=14)
    _cyl(out, I4, 0.82, 0.25, (x, 2.25, z), (44, 120, 88), seg=14)
    _cyl(out, I4, 0.55, 0.06, (x, 2.39, z), (40, 44, 50), seg=14, cast=False)


def bike(out, x, z, yaw, color):
    M = trans(x, 0, z) @ rot_y(yaw)
    r = 1.05
    for dz in (-1.35, 1.35):
        _cyl(out, M, r, 0.18, (0, r, dz), (40, 42, 48), rot=(0, 0, 90), seg=18)
        _cyl(out, M, r * 0.55, 0.2, (0, r, dz), (200, 206, 214), rot=(0, 0, 90), seg=12)
    _box(out, M, (0.18, 0.18, 2.6), (0, 2.05, 0.0), color, bevel=False)                     # top tube
    _box(out, M, (0.18, 1.3, 0.18), (0, 1.45, -0.6), color, bevel=False, rot=(0, -20, 0))   # seat tube
    _box(out, M, (0.18, 1.4, 0.18), (0, 1.55, 1.1), color, bevel=False, rot=(0, 18, 0))     # fork
    _box(out, M, (0.5, 0.16, 0.8), (0, 2.4, -0.8), (40, 40, 46))                            # seat
    _box(out, M, (1.3, 0.14, 0.14), (0, 2.45, 1.3), (60, 62, 70), bevel=False)              # handlebar


def bike_rack(out, x, z, n=4):
    """Hoop rack along X at (x, z)."""
    for i in range(n):
        hx = x + i * 1.4
        _box(out, I4, (0.16, 2.0, 0.16), (hx, 1.0, z - 0.7), METAL, bevel=False)
        _box(out, I4, (0.16, 2.0, 0.16), (hx, 1.0, z + 0.7), METAL, bevel=False)
        _box(out, I4, (0.16, 0.16, 1.56), (hx, 2.0, z), METAL, bevel=False)


# ---------------------------------------------------------------- bench
def bench_items(out):
    """Hero park bench: chunky honey wood slats on dark-green cast legs. Centre BENCH_C, faces +Z."""
    L = SEAT_X1 - SEAT_X0
    cx = (SEAT_X0 + SEAT_X1) / 2
    # seat slats (4), slightly alternating tone, small gaps
    sw = (SEAT_Z1 - SEAT_Z0 - 3 * 0.08) / 4
    for i in range(4):
        zc = SEAT_Z0 + sw / 2 + i * (sw + 0.08)
        _box(out, I4, (L, 0.34, sw), (cx, SEAT_Y - 0.17, zc), WOOD if i % 2 == 0 else WOOD_B)
    # backrest slats (3) behind the seat, raised (lowest at 3.15) so a back-lying body fits under
    for i, yb in enumerate((3.35, 4.05, 4.75)):
        _box(out, I4, (L + 0.1, 0.5, 0.3), (cx, yb, BACK_Z), WOOD if i % 2 else WOOD_B,
             rot=(0, -8, 0))
    # side frames: at both ends + the middle
    for k, fx in enumerate((SEAT_X0 + 0.45, cx, SEAT_X1 - 0.45)):
        _box(out, I4, (0.42, SEAT_Y - 0.34, 0.5), (fx, (SEAT_Y - 0.34) / 2, SEAT_Z1 - 0.35), IRON)       # front leg
        _box(out, I4, (0.42, SEAT_Y - 0.34, 0.5), (fx, (SEAT_Y - 0.34) / 2, SEAT_Z0 + 0.2), IRON)        # back leg
        _box(out, I4, (0.42, 0.34, SEAT_Z1 - SEAT_Z0 - 0.1), (fx, SEAT_Y - 0.5, 0.0), IRON, bevel=False)  # seat rail
        _box(out, I4, (0.34, 3.6, 0.36), (fx, 3.2, BACK_Z - 0.08), IRON, rot=(0, -8, 0))                  # back post
        _box(out, I4, (0.8, 0.18, 0.9), (fx, 0.09, SEAT_Z1 - 0.35), _shade(IRON, 0.8), bevel=False)       # feet pads
        _box(out, I4, (0.8, 0.18, 0.9), (fx, 0.09, SEAT_Z0 + 0.2), _shade(IRON, 0.8), bevel=False)
    # low chunky end caps (top y 2.5): the only thing at the seat ends
    for ex in (SEAT_X0 - 0.2, SEAT_X1 + 0.2):
        _box(out, I4, (0.4, 2.5, 2.3), (ex, 1.25, 0.0), WOOD_DARK)
        _box(out, I4, (0.62, 0.22, 2.5), (ex, 2.52, 0.05), WOOD)
    # stretcher bar between the legs (reads as sturdy)
    _box(out, I4, (L - 0.6, 0.26, 0.26), (cx, 0.55, 0.0), IRON, bevel=False)


# ---------------------------------------------------------------- school
def _window(out, x, y, w, h, z=FACADE_Z, frame_c=WHITE, sill=True):
    _box(out, I4, (w + 0.5, h + 0.5, 0.3), (x, y, z + 0.1), frame_c)
    _box(out, I4, (w, h, 0.2), (x, y, z + 0.2), GLASS_C, bevel=False, cast=False,
         tex=_all_faces({'front': _tex_glass()}), tex_key='yard_glass')
    if sill:
        _box(out, I4, (w + 0.9, 0.28, 0.55), (x, y - h / 2 - 0.3, z + 0.3), frame_c)


def school_items(out):
    z = FACADE_Z
    x0, x1 = -38.0, 30.0
    D = 22.0
    gf, top = 7.6, 15.0
    hole0, hole1 = DOOR_X - 3.6, DOOR_X + 3.6      # entrance bay opening in the brick
    # ---- main block, split around the entrance bay (so the hallway shows through the glass)
    # upper cream storey (full width)
    _box(out, I4, (x1 - x0, top - gf, D), ((x0 + x1) / 2, (gf + top) / 2, z - D / 2), CREAM, bevel=False)
    # brick ground floor left / right of the bay (textured front)
    for (a, b) in ((x0, hole0), (hole1, x1)):
        w = b - a
        _box(out, I4, (w, gf, D), ((a + b) / 2, gf / 2, z - D / 2), BRICK, bevel=False,
             tex=_all_faces({'front': _tex_brick(round(w), gf)}), tex_key=('yard_brick', round(w)))
    # behind the bay: interior hallway box (bright floor, cream walls, blue lockers at the back)
    hx0, hx1 = hole0, hole1
    _box(out, I4, (hx1 - hx0, gf, 0.4), (DOOR_X, gf / 2, z - 14.0), (236, 232, 220), bevel=False)       # back wall
    _box(out, I4, (hx1 - hx0, 0.3, 14.0), (DOOR_X, SILL_Y - 0.15, z - 7.0), (214, 220, 230), bevel=False, cast=False)
    _box(out, I4, (hx1 - hx0, 0.3, 14.0), (DOOR_X, gf - 0.15, z - 7.0), (246, 244, 236), bevel=False, cast=False)
    for sx in (-1, 1):
        _box(out, I4, (0.4, gf, 14.0), (DOOR_X + sx * (hole1 - hole0) / 2, gf / 2, z - 7.0), (240, 236, 224), bevel=False)
        for k in range(3):     # lockers along the side walls
            _box(out, I4, (0.6, 5.0, 1.3), (DOOR_X + sx * ((hole1 - hole0) / 2 - 0.5), SILL_Y + 2.5, z - 6.0 - k * 1.5),
                 LOCKER, bevel=True)
    for k in range(4):         # lockers on the back wall
        _box(out, I4, (1.4, 5.0, 0.6), (DOOR_X - 2.25 + k * 1.5, SILL_Y + 2.5, z - 13.5), LOCKER, bevel=True)
    _box(out, I4, (3.0, 1.0, 0.2), (DOOR_X, 5.9, z - 13.75), (255, 250, 230), bevel=False, cast=False, emit=0.4)  # light
    # brick piers either side of the door opening + lintel band (the entrance bay frame)
    for sx in (-1, 1):
        _box(out, I4, (0.9, gf, D), (DOOR_X + sx * 3.15, gf / 2, z - D / 2 - 0.02), BRICK, bevel=False)
    _box(out, I4, (7.2, gf - (SILL_Y + DOOR_H + 1.3), 1.0), (DOOR_X, (gf + SILL_Y + DOOR_H + 1.3) / 2, z - 0.5), BRICK,
         bevel=False)
    # door frame (aluminium), transom glass above the doors
    fx0, fx1 = DOOR_X - 2.7, DOOR_X + 2.7
    yt = SILL_Y + DOOR_H
    for sx in (fx0, fx1):
        _box(out, I4, (0.3, DOOR_H + 1.3, 0.5), (sx, SILL_Y + (DOOR_H + 1.3) / 2, z + 0.05), ALU)
    _box(out, I4, (5.7, 0.3, 0.5), (DOOR_X, yt + 0.1, z + 0.05), ALU)
    _box(out, I4, (5.7, 0.3, 0.5), (DOOR_X, yt + 1.25, z + 0.05), ALU)
    _box(out, I4, (5.2, 0.9, 0.12), (DOOR_X, yt + 0.68, z + 0.0), GLASS_C, bevel=False, cast=False, alpha=0.55)
    _box(out, I4, (0.24, DOOR_H, 0.3), (DOOR_X, SILL_Y + DOOR_H / 2, z + 0.0), ALU, bevel=False)    # meeting stile post
    # cornice + parapet
    _box(out, I4, (x1 - x0 + 0.6, 0.6, 0.9), ((x0 + x1) / 2, gf, z + 0.2), WHITE, bevel=False)
    _box(out, I4, (x1 - x0 + 0.8, 1.1, D + 0.8), ((x0 + x1) / 2, top + 0.55, z - D / 2), TEAL)
    _box(out, I4, (x1 - x0 + 0.2, 0.5, 0.5), ((x0 + x1) / 2, 0.25, z + 0.15), BRICK_DARK, bevel=False)   # plinth
    # rooftop bits for a friendly silhouette
    _box(out, I4, (4.0, 2.2, 3.0), (-18.0, top + 2.2, z - 8.0), (200, 206, 214))
    _box(out, I4, (3.0, 1.6, 2.4), (14.0, top + 1.9, z - 6.0), (200, 206, 214))
    _box(out, I4, (1.2, 4.0, 1.2), (21.0, top + 3.1, z - 12.0), (186, 196, 206))
    # ---- windows: ground floor (big), upper floor (row)
    for wx in (-30.0, -22.0, -14.0, -7.5, 7.5, 14.0, 22.0):
        _window(out, wx, 3.9, 4.2, 3.6)
    for wx in (-31.0, -25.0, -19.0, -13.0, -7.0, 7.0, 13.0, 19.0, 25.0):
        _window(out, wx, 11.3, 3.6, 3.2)
    # entrance bay crown: cream panel with a round clock above the awning
    _box(out, I4, (8.0, 6.0, 0.6), (DOOR_X, 11.4, z + 0.15), (255, 246, 222), bevel=True)
    _cyl(out, I4, 1.35, 0.3, (DOOR_X, 11.6, z + 0.55), WHITE, rot=(0, 90, 0), seg=24)
    _box(out, I4, (2.2, 2.2, 0.05), (DOOR_X, 11.6, z + 0.72), WHITE, bevel=False, cast=False,
         tex=_all_faces({'front': _tex_clock()}), tex_key='yard_clock')
    _cyl(out, I4, 1.5, 0.22, (DOOR_X, 11.6, z + 0.45), TEAL, rot=(0, 90, 0), seg=24)
    # ---- awning over the doors (striped), two diagonal rods
    aw = 8.4
    ay = SILL_Y + DOOR_H + 1.75
    it = _box(out, I4, (aw, 0.3, 3.4), (DOOR_X, ay, z + 1.6), AWNING_A, rot=(0, 14, 0), bevel=False,
              tex=_all_faces({'top': _tex_awning(), 'front': _tex_awning(), 'bottom': _tex_awning()}),
              tex_key='yard_awning')
    _box(out, I4, (aw, 0.7, 0.16), (DOOR_X, ay - 0.6, z + 3.25), AWNING_A, bevel=False,
         tex=_all_faces({'front': _tex_awning()}), tex_key='yard_awning_f')
    for sx in (-1, 1):
        _box(out, I4, (0.14, 0.14, 3.8), (DOOR_X + sx * 3.8, ay + 0.9, z + 1.6), (80, 84, 96), rot=(0, 32, 0),
             bevel=False)
    # ---- landing + step
    _box(out, I4, (10.0, SILL_Y, 3.4), (DOOR_X, SILL_Y / 2, z + 1.7), (224, 220, 212), cast=False)
    _box(out, I4, (8.0, 0.22, 1.0), (DOOR_X, 0.11, z + 3.9), (214, 210, 202), cast=False)
    for sx in (-1, 1):            # chunky planters on the landing corners
        _box(out, I4, (1.5, 1.3, 1.5), (DOOR_X + sx * 4.2, SILL_Y + 0.65, z + 2.1), (236, 120, 70))
        _box(out, I4, (1.7, 1.4, 1.7), (DOOR_X + sx * 4.2, SILL_Y + 1.95, z + 2.1), LEAF[2], rot=(45, 0, 0))
    # ---- left side wing (comes forward to enclose the courtyard)
    wx0, wx1 = -38.0, -28.0
    wz0, wz1 = -30.0, -12.0
    _box(out, I4, (wx1 - wx0, 12.0, wz1 - wz0), ((wx0 + wx1) / 2, 6.0, (wz0 + wz1) / 2), CREAM, bevel=False)
    _box(out, I4, (wx1 - wx0 + 0.6, 0.9, wz1 - wz0 + 0.6), ((wx0 + wx1) / 2, 12.45, (wz0 + wz1) / 2), TEAL)
    _box(out, I4, (0.4, 2.6, wz1 - wz0), (wx1 + 0.05, 1.3, (wz0 + wz1) / 2), BRICK, bevel=False)
    for zz in (-25.0, -17.5):
        g = {'kind': 'box', 'size': (0.2, 3.4, 4.0), 'm': trans(wx1 + 0.1, 6.0, zz), 'color': GLASS_C,
             'bevel': False, 'cast': False, 'tex': _all_faces({'right': _tex_glass()}), 'tex_key': 'yard_glass_r'}
        out.append(g)
        _box(out, I4, (0.3, 3.9, 4.5), (wx1 + 0.02, 6.0, zz), WHITE)
    # flagpole-free, logo-free: a cheerful bunting line across the wing top
    for i in range(7):
        _box(out, I4, (0.12, 0.9, 0.9), (wx1 + 0.15, 10.4, -28.0 + i * 2.4), FLOWERS[i % len(FLOWERS)],
             rot=(0, 0, 45), bevel=False, cast=False)


# ---------------------------------------------------------------- door leaves (per call)
def door_leaf_items(doors=0.0):
    """The two glass door leaves; doors 0 closed .. 1 open 100 deg outward (+Z). Up to 1.2 overshoot."""
    k = max(-0.1, min(1.2, float(doors)))
    ang = 100.0 * k
    out = []
    zf = FACADE_Z + 0.12
    for side in (-1, 1):
        hx = DOOR_X + side * 2.55            # hinge line
        yaw = -ang if side < 0 else ang       # left leaf swings toward +Z with negative yaw
        M = trans(hx, SILL_Y, zf) @ rot_y(yaw)
        d = -side                             # leaf extends from the hinge toward the centre
        cxl = d * (DOOR_W / 2 - 0.02)
        _box(out, M, (0.32, DOOR_H, 0.24), (d * 0.16, DOOR_H / 2, 0), ALU)                         # hinge stile
        _box(out, M, (0.32, DOOR_H, 0.24), (d * (DOOR_W - 0.2), DOOR_H / 2, 0), ALU)               # lock stile
        _box(out, M, (DOOR_W - 0.3, 0.32, 0.24), (cxl, DOOR_H - 0.16, 0), ALU)                     # top rail
        _box(out, M, (DOOR_W - 0.3, 0.7, 0.24), (cxl, 0.35, 0), ALU)                               # kick plate
        _box(out, M, (DOOR_W - 0.4, DOOR_H - 1.0, 0.08), (cxl, DOOR_H / 2 + 0.17, 0), GLASS_C, bevel=False,
             cast=False, alpha=0.42)
        # push bar on the inside face (-Z) + the pull/brand-free plate outside
        _box(out, I4 @ M, (DOOR_W - 0.7, 0.26, 0.26), (cxl, 3.4, -0.36), (236, 72, 60))
        for bx in (d * 0.45, d * (DOOR_W - 0.45)):
            _box(out, M, (0.18, 0.3, 0.3), (bx, 3.4, -0.2), METAL, bevel=False)
        _box(out, M, (0.16, 1.6, 0.16), (d * (DOOR_W - 0.55), 3.6, 0.22), METAL, bevel=False)      # outside pull
    return out


# ---------------------------------------------------------------- ground, path, gravel
PATH_W = 3.6
PATH_PTS = [(DOOR_X, FACADE_Z + 4.4), (DOOR_X, -10.0), (2.6, -2.6)]


def ground_items(out):
    out.append({'kind': 'box', 'size': (3000, 0.1, 3000), 'pos': (0, -0.09, 0), 'color': GROUND, 'bevel': False,
                'cast': False})
    # courtyard lawn with soft mowing stripes (x -28..24, z -30..40)
    _tbox(out, (52.0, 0.1, 70.0), (-2.0, -0.05, 5.0), GRASS, _tex_lawn(52, 70), ('yard_lawn',), cast=False)
    # path segments (pavers)
    for (a, b) in zip(PATH_PTS[:-1], PATH_PTS[1:]):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        yaw = math.degrees(math.atan2(b[0] - a[0], b[1] - a[1]))
        Lx = L + PATH_W * 0.5
        _tbox(out, (PATH_W, 0.1, Lx), ((a[0] + b[0]) / 2, -0.01, (a[1] + b[1]) / 2), PAVER,
              _tex_pavers(PATH_W, round(Lx)), ('yard_pav', round(Lx)), rot=(yaw, 0, 0), cast=False)
    # joint disc at the bend (hides the overlap)
    _cyl(out, I4, PATH_W / 2, 0.1, (DOOR_X, 0.0, -10.0), PAVER, seg=20, cast=False)
    # gravel apron: in front of the bench and wrapping the left end (the skid strip)
    _tbox(out, (13.0, 0.1, 4.2), (7.2, 0.0, 3.2), GRAVEL, _tex_gravel(13, 4.2), ('yard_grav_a',), cast=False)
    _tbox(out, (4.4, 0.1, 6.6), (2.0, 0.0, -2.2), GRAVEL, _tex_gravel(4.4, 6.6), ('yard_grav_b',), cast=False)
    _tbox(out, (9.6, 0.1, 2.0), (8.2, 0.0, -0.4), GRAVEL, _tex_gravel(9.6, 2.0), ('yard_grav_c',), cast=False)
    # grass edge stones around the gravel front
    for i in range(9):
        _box(out, I4, (1.35, 0.2, 0.35), (1.4 + i * 1.45, 0.06, 5.45), (236, 230, 220), cast=False)


# ---------------------------------------------------------------- landscape
HIDE_CLUMP = (7.3, 6.95, 3.15)
BENCH_TREE = (14.5, -7.5)


def landscape_items(out):
    # hero BENCH TREE behind-left of the bench (big, calm canopy)
    blocky_tree(out, BENCH_TREE[0], BENCH_TREE[1], s=1.3, seed=7, idx=0, trunk=8.2)
    # long low branch from the bench tree reaching forward-left, ending in the HIDING CLUMP of leaf cubes
    tx, tz = BENCH_TREE
    hx, hy, hz = HIDE_CLUMP
    bx0, by0, bz0 = tx - 0.8, 10.4, tz + 1.0
    L = math.hypot(hx - bx0, hz - bz0)
    yaw = math.degrees(math.atan2(hx - bx0, hz - bz0))
    pit = math.degrees(math.atan2(by0 - (hy + 0.4), L))
    _box(out, I4, (0.55, 0.55, L), ((bx0 + hx) / 2, (by0 + hy + 0.4) / 2, (bz0 + hz) / 2), TRUNK,
         rot=(yaw, pit, 0))
    Mh = trans(hx, hy, hz) @ rot_y(yaw)
    # leafy clump: a soft cluster of tilted cubes in four greens (bottom ~ hy - 0.75, top ~ hy + 1.3)
    for (px, py, pz, sz, c, ry, rx) in ((0.0, 0.15, 0.0, 2.0, 1, 18, 4), (-1.1, 0.35, 0.5, 1.5, 0, 40, -6),
                                        (1.0, 0.25, 0.8, 1.5, 3, 10, 8), (0.3, 0.9, -0.9, 1.6, 2, 30, 0),
                                        (-0.4, 1.0, 1.0, 1.2, 4, 62, 10), (1.3, 0.8, -0.4, 1.1, 0, 5, -10),
                                        (-0.9, -0.15, -0.6, 1.0, 3, 25, 12), (0.6, -0.2, 1.4, 0.9, 2, 50, -8)):
        _box(out, Mh, (sz, sz * 0.8, sz), (px, py, pz), LEAF[c], rot=(ry, rx, 0))
    _box(out, Mh, (0.3, 1.2, 0.3), (0.0, 1.2, -0.6), TRUNK, rot=(0, -25, 0), bevel=False)    # twig into the branch
    # trees along the facade + sides
    specs = [(-16.0, -24.5, 1.0), (13.0, -24.0, 0.95), (-24.0, -6.0, 1.15), (20.0, -14.0, 1.1),
             (-10.0, 6.0, 0.9), (30.0, 12.0, 1.0)]
    for i, (x, z, s) in enumerate(specs):
        blocky_tree(out, x, z, s=s, seed=7, idx=10 + i)
    # far field behind the right fence + behind the cameras
    far = [(32.0, -20.0, 1.3), (36.0, -2.0, 1.2), (34.0, 14.0, 1.4), (44.0, -30.0, 1.5), (48.0, 6.0, 1.3),
           (-6.0, 30.0, 1.2), (-16.0, 36.0, 1.3), (-20.0, 22.0, 1.2), (38.0, 34.0, 1.3)]
    for i, (x, z, s) in enumerate(far):
        blocky_tree(out, x, z, s=s, seed=7, idx=30 + i, cheap=True)
    # hedges
    hedge(out, -27.0, -12.0, -27.0, 16.0, h=2.0)                      # left boundary (in front of the wing)
    hedge(out, 23.0, -28.5, 23.0, -16.0, h=1.6, w=1.2)                # right, behind the fence
    hedge(out, 23.0, -12.0, 23.0, 20.0, h=1.6, w=1.2)
    hedge(out, -26.0, -29.0, -6.5, -29.0, h=1.3, w=1.1)               # along the facade
    hedge(out, 6.5, -29.0, 22.0, -29.0, h=1.3, w=1.1)
    hedge(out, 4.0, -4.2, 13.0, -4.2, h=1.6, w=1.2)                   # low hedge behind the bench
    # low white picket fence along the right edge
    picket_fence(out, 24.4, -29.0, 24.4, 20.0, spacing=1.2)
    # flower beds
    flower_bed(out, -11.0, -26.0, 7.0, 1.6, seed=3, idx=0, rows=2)
    flower_bed(out, 10.0, -26.0, 6.0, 1.6, seed=3, idx=1, rows=2)
    flower_bed(out, 8.2, -2.85, 9.0, 1.2, seed=3, idx=2)               # behind the bench, under the backrest view
    flower_bed(out, -3.4, -6.5, 3.6, 3.6, seed=3, idx=3, rows=3)      # around the bench-tree root (left)
    flower_bed(out, 18.5, 1.0, 4.0, 1.8, seed=3, idx=4, rows=2, yaw=90)
    flower_bed(out, -7.0, -16.0, 5.0, 1.6, seed=3, idx=5, rows=2, yaw=90)
    # bike rack + bikes (right of the doors), lamp post by the path, bin at the bench's right end
    bike_rack(out, 6.8, -21.5, n=4)
    bike(out, 7.5, -21.5, 0.0, (60, 140, 230))
    bike(out, 10.3, -21.5, 0.0, (250, 170, 40))
    lamp_post(out, 17.5, -2.0)
    bin_(out, 13.9, 0.2)
    # rolling hills + far tree masses (calm background behind the fence / above the school wing)
    for i, (x, z, r, sy) in enumerate([(90.0, -60.0, 40.0, 0.35), (70.0, 40.0, 36.0, 0.3),
                                       (-90.0, -70.0, 44.0, 0.32), (20.0, -140.0, 60.0, 0.3),
                                       (-60.0, 50.0, 40.0, 0.3)]):
        _sph(out, I4, r, (x, -2.0, z), _shade(GROUND, 0.96 + 0.03 * (i % 2)), sc=(1.0, sy, 1.0), cast=False)


def sky_items(out):
    try:
        import set_sky as S
    except Exception:
        return
    specs = [((-60.0, 55.0, -150.0), 1.6, 1), ((10.0, 70.0, -190.0), 2.0, 2), ((80.0, 50.0, -140.0), 1.4, 3),
             ((140.0, 60.0, -60.0), 1.8, 4), ((120.0, 42.0, 60.0), 1.5, 5), ((-120.0, 48.0, 40.0), 1.6, 6),
             ((30.0, 45.0, 140.0), 1.5, 7)]
    for pos, s, seed in specs:
        out.extend(dict(i, cast=False) for i in S.cloud(pos, size=s, seed=seed))


# ---------------------------------------------------------------- landmarks
SIT_X = 5.3
SIT_Z = -0.35
YARD = {
    'door_center': (DOOR_X, SILL_Y, FACADE_Z),          # centre of the door opening at sill level
    'door_out': (DOOR_X, SILL_Y, FACADE_Z + 1.9),       # on the landing just outside the doors (y 0.45)
    'step': (DOOR_X, 0.22, FACADE_Z + 3.9),             # the single step
    'run_a': (DOOR_X, 0.0, -20.0),                      # straight path
    'run_b': (DOOR_X + 0.3, 0.0, -10.0),                # path bend
    'run_c': (1.9, 0.0, -3.6),                          # entering the gravel (skid starts here)
    'skid_stop': (2.3, 0.0, 1.3),                       # end of the skid (on gravel)
    'milo_stand': (2.2, 0.0, 1.9),                      # frozen spot beside the bench's left end
    'bench_center': BENCH_C,
    'bench_seat': (SIT_X, SEAT_Y + 0.5, SIT_Z),          # Maya's HIPS when seated (0.5 above the slats)
    'sit_pos': (SIT_X, SEAT_Y - 1.5, SIT_Z),             # avatar 'pos' (feet point) for the seated pose
    'lie_feet': (3.9, SEAT_Y, SIT_Z),                    # avatar 'pos' for the plank lie (roll -90, ground=True)
    'lie_head': (9.0, SEAT_Y + 2.0, SIT_Z),              # head centre when lying (on her side)
    'seat_mid': ((SEAT_X0 + SEAT_X1) / 2, SEAT_Y, 0.0),
    'hide_clump': HIDE_CLUMP,                            # leaf clump that covers the air above seated Maya
    'bench_tree': (BENCH_TREE[0], 0.0, BENCH_TREE[1]),
    'bird_from': (22.0, 13.0, 10.0),                     # off-screen high right of the front cameras
    'bird_perch_bench': (10.5, 5.05, BACK_Z - 0.05),     # top of the backrest (alt perch)
    'lamp': (17.5, 0.0, -2.0),
    'bike_rack': (8.9, 0.0, -21.5),
    'dust': [(1.9, 0.05, -3.2), (2.0, 0.05, -1.6), (2.2, 0.05, -0.2), (2.3, 0.05, 1.0)],   # skid puff points
    # numbers
    'seat_y': SEAT_Y,                     # top of the seat slats
    'bench_len': SEAT_X1 - SEAT_X0,       # 8.5 (seat x 3.75..12.25)
    'seat_x': (SEAT_X0, SEAT_X1),
    'seat_depth': SEAT_Z1 - SEAT_Z0,      # 2.2 (z -1.1..1.1)
    'bench_axis': (1.0, 0.0, 0.0),        # long axis; the bench faces +Z
    'tip_side': 1,                        # Maya tips toward +X (away from Milo); head ends ~ x 9.4
    'facade_z': FACADE_Z,
    'door_h': DOOR_H, 'door_w': 2 * DOOR_W, 'sill_y': SILL_Y,
}
YARD['yaw'] = {
    'door_out': 0.0, 'run_a': 0.0, 'run_b': 8.0, 'run_c': 21.0, 'skid_stop': 21.0,
    'milo_stand': 75.0,           # facing Maya, cheated 3/4 toward the front-right cameras (true facing = 120)
    'bench_seat': 0.0, 'sit_pos': 0.0, 'lie_feet': 0.0, 'bench_center': 0.0,
    'maya_look_milo': -30.0,      # Maya's head_yaw to look at milo_stand (with head_pitch ~ -12)
}

CAMS = {
    # S11 b1: doors centred, Milo bursts out of them toward camera (camera on the path, low-ish)
    'door_burst': {'pos': (0.6, 4.2, -11.0), 'target': (0.0, 6.3, -30.0), 'fov': 50},
    # S11 b2: wide from the front-right: doors in the background, bench + seated Maya in the left foreground
    'sprint_wide': {'pos': (19.0, 7.0, 16.0), 'target': (1.5, 5.0, -12.0), 'fov': 56},
    # S12: medium two-shot (front-right): standing Milo frame-left, seated Maya frame-right
    'bench_two_shot': {'pos': (15.0, 4.6, 18.5), 'target': (3.7, 5.6, 0.6), 'fov': 42},
    # S13: medium close-up of seated Maya from the front, a touch left (Milo's side) and low: clean sky above her
    'maya_close': {'pos': (3.0, 3.4, 7.2), 'target': (5.3, 6.1, -0.4), 'fov': 40},
    # S14: medium-wide: Maya lying across the bench + Milo standing
    'bench_wide': {'pos': (14.0, 4.4, 19.0), 'target': (5.4, 5.8, 0.0), 'fov': 47},
    # S15: wholesome wide pull-back (bench, both, bench tree, school behind). Use with look_final().
    'final_wide': {'pos': (16.0, 6.2, 31.0), 'target': (5.2, 6.9, -2.0), 'fov': 46},
}

# ---------------------------------------------------------------- public API
_CACHE = {}


def yard_static():
    """Cached static courtyard (everything but the door leaves). Do not mutate."""
    if 'static' not in _CACHE:
        out = []
        ground_items(out)
        school_items(out)
        bench_items(out)
        landscape_items(out)
        sky_items(out)
        _CACHE['static'] = out
    return _CACHE['static']


def yard_items(doors=0.0):
    """Static courtyard + the two glass door leaves at opening `doors` (0 closed .. 1 open, <=1.2 overshoot)."""
    return yard_static() + door_leaf_items(doors)


def look_final(center=None, radius=30):
    """Slightly warm late-afternoon variant for S15 (= blend(look('day'), look('gold'), 0.25) with day shadows)."""
    import world
    a = world.look('day', center=center or BENCH_C, radius=radius)
    b = world.look('gold', center=center or BENCH_C, radius=radius)
    out = world.blend(a, b, 0.25)
    sky = dict(out['sky'])
    sky['top'] = _mixc(a['sky']['top'], (120, 120, 220), 0.1)    # keep the zenith blue, not lilac
    sky['stars'] = 0.0
    out['sky'] = sky
    return out


if __name__ == '__main__':
    import time
    t0 = time.time()
    n = len(yard_items(0.0))
    print('items', n, 'static', len(yard_static()), f'{time.time() - t0:.2f}s build')
