"""set_city.py - low-poly DOWNTOWN street for the static-shock film (original design; matches ref/style_ref_character.png:
red-brick and cream-stone shopfronts with striped awnings and simple signs, glass towers behind, boxy toy cars,
round faceted trees). Flat-shaded, saturated, clean.

CONTRACT
    items = city_items(time='day')      # static list, cached per time. time: 'day' | 'night' | 'blackout'
                                        #   day      sky-reflective blue glass, streetlights off
                                        #   night    EVERY window warm-lit (emit) + streetlights lit (S05 b5)
                                        #   blackout every window dark navy, streetlights dead, signs dark
    city_wave(k, x0=4.5, reach=160)     # S05 b5 "lights come on" wave: blackout -> night, every lit piece whose
                                        # |x - x0| <= k * reach switches on (k 0..1). Not cached (cheap filter).
    city_items_near(center, radius, time='day')   # cull: drops items whose footprint is farther than radius (xz)
    city_car(pos, yaw=0, color=(60,110,220)) -> [items]   # low-poly boxy toy car, origin bottom centre,
                                        # 4.6 long along local X (front = +X at yaw 0), 2.1 wide, 2.0 tall
    CITY                                # landmarks (world xyz, standing heights included); CITY['yaw'][name]
    CAMS                                # camera dicts {'pos','target','fov'} (vertical 1080x1920 framing)
    HOME_WINDOWS                        # [(centre xyz, (w, h)), ...] front windows of Milo's home (flames go here)
    CITY_LOOK                           # {'day','night','blackout'} -> world.look name to pair with each time

LAYOUT (Y up, ground y=0, 1 unit ~ 1 stud, avatar 5.2 tall)
    Street along X (x -160..160). Road y=0, z 3..11 (centre line z=7), kerbs (top y .22) at z 2.7..3.0 / 11.0..11.3.
    NEAR sidewalk (top y 0.08) z -2..2.7; building fronts at z = -2 facing +Z (shops at street level, 2-5 storeys).
        x -20..-7 DINER (red brick, blue/white awning)   x -7..7 OFFICE (cream stone, 5 storeys, hero door x=0)
        x 7..19 BAKERY (brick, red/white awning)          x 40..52 Milo's HOME (sky-blue 2-storey house, small yard)
    FAR sidewalk z 11.3..21; far buildings front z = 21 facing -Z. Glass/concrete towers behind both rows.
    Hero streetlight (props_ss 'streetlight', arm over the road) at (4.5, 0.08, 1.9) right of the office door.
    Utility pole + transformer can on the far sidewalk at x 16 (S03 bolt target) + green pad transformer box.
    Hedge planter on the near sidewalk x 8.5..15 (cop crash). Crosswalk at x -27. Parked cars: near lane x -24,-12;
    far lane x -6, 30. The near lane x 6..60 is clear for the SWAT van (drives in from +X, cab first, yaw 180).
ITEMS: day ~800, night ~810 (python3 set_city.py prints them). 0.3-0.45 s/frame at 1080x1920 with a figure. Flat ground pieces carry 'cast': False. Window panes are image quads.

STANDING / POSE RECIPES (yaw 0 faces +Z = toward the road)
    pose = {'pos': CITY[name], 'yaw': CITY['yaw'][name]}
    S01 door:  Milo at 'door_stand' (yaw 160: faces the door, turned a little toward the door_close camera);
               right hand reaches the brass knob CITY['doorknob'] (y 3.0) with arm_r ~ (80, 10).
    S02 b2 pole: Milo at 'pole_stand' facing +X toward the pole (yaw 90); both palms hit the pole at y ~3.4
               CITY['pole_hit'] (arm_l/arm_r ~ (85, 0)). Pole base CITY['pole'], lamp head CITY['pole_lamp'].
    S03 bolt:  from CITY['pole_hit'] (his hands) to CITY['transformer'] (the can on the far utility pole).
               CAMS['street_wide']; sparks at CITY['transformer'].
    S03 cop:   cop flies from near 'pole_stand' toward CITY['hedge'] (planter centre, hedge top y 2.4);
               'hedge_hit' = where the body lands (legs stick out toward +Z). CAMS['hedge'].
    S04 van:   props_ss.prop('van', pos=..., rot=(180,0,0)) moving from CITY['van_from'] to CITY['van_stop'];
               SWAT line CITY['swat'] (4 staggered spots, yaw -90 toward Milo); Milo at 'van_milo'. CAMS['van'].
    S05 b5:    city_items('night') or city_wave(k); CAMS['skyline_night'] / CAMS['aerial'] with look('night').
    S07 b4:    Milo's home: CITY['home'] (yard in front of the red door), HOME_WINDOWS for fx flames,
               CITY['home_roof'] (ridge centre). CAMS['home'].
    S08 b1:    city_items('blackout') + look('night'); CAMS['skyline_night'] or 'aerial'.
    Looks: day -> world.look('day'); night and blackout -> world.look('night') (+ stars).
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m
import set_town as T
import props_ss as PS

# ---------------------------------------------------------------- dimensions
ROAD_Z0, ROAD_Z1, ROAD_ZC = 3.0, 11.0, 7.0
SW_Y = 0.08
KERB_Y = 0.22
NEAR_FRONT = -2.0
FAR_FRONT = 21.0
X_MIN, X_MAX = -160.0, 160.0
GF_H = 5.6          # ground-floor (shop) height
FL_H = 4.0          # upper floor height
SEED = 4242

# ---------------------------------------------------------------- palette
ROAD_C = (88, 92, 106)
SIDEWALK_C = (214, 210, 200)
KERB_C = (236, 234, 226)
GROUND_C = (170, 168, 160)
BRICK = {'brick': (178, 62, 48), 'brick2': (196, 84, 56), 'brick_dark': (140, 52, 46), 'brick_or': (206, 110, 70)}
STONE = {'stone': (236, 222, 190), 'stone_b': (222, 206, 176), 'stone_g': (206, 206, 200), 'stone_p': (236, 200, 178)}
TRIM = (246, 240, 226)
WOOD = (120, 72, 42)
DARK = (44, 48, 60)
BRASS = (238, 180, 52)
TRUNK = (128, 88, 58)
LEAF = [(70, 170, 72), (92, 188, 80), (60, 150, 78)]
HEDGE_C = (64, 150, 70)
WHITE = (250, 250, 246)

PANE = {'day': None, 'night': None, 'blackout': None}       # see _pane_img
SIGN_EMIT = {'day': 0.0, 'night': 0.55, 'blackout': 0.0}
CITY_LOOK = {'day': 'day', 'night': 'night', 'blackout': 'night'}

I4 = np.eye(4)
_TEX = {}
_CLEAR = Image.new('RGBA', (2, 2), (0, 0, 0, 0))
_FACES = ('front', 'back', 'left', 'right', 'top', 'bottom')

# build-time state: x of time-dependent items (for city_wave)
_DYN = None


def _font(size):
    try:
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(size))
    except OSError:
        return ImageFont.load_default()


def _rng(*ids):
    return np.random.default_rng([SEED] + [int(i) & 0x7fffffff for i in ids])


def _shade(c, k):
    return tuple(int(max(0, min(255, v * k))) for v in c)


def _mix(a, b, k):
    return tuple(int(round(a[i] + (b[i] - a[i]) * k)) for i in range(3))


def _over(im, ov):
    return Image.alpha_composite(im, ov)


def _all_faces(tex):
    return {f: tex.get(f, _CLEAR) for f in _FACES}


# ---------------------------------------------------------------- item helpers
def _box(out, M, size, pos, color, rot=(0, 0, 0), bevel=True, **kw):
    it = {'kind': 'box', 'size': tuple(float(s) for s in size), 'm': M @ mat_trs(pos, rot),
          'color': tuple(int(c) for c in color), 'bevel': bevel}
    it.update(kw)
    out.append(it)
    return it


def _cyl(out, M, r, h, pos, color, rot=(0, 0, 0), seg=12, **kw):
    it = {'kind': 'cyl', 'radius': r, 'height': h, 'segments': seg, 'm': M @ mat_trs(pos, rot),
          'color': tuple(color)}
    it.update(kw)
    out.append(it)
    return it


def _tbox(out, M, size, pos, color, faces, key, rot=(0, 0, 0), bevel=False, **kw):
    """Box with textures: faces = {'front': img, ...}."""
    it = {'kind': 'box', 'size': tuple(float(s) for s in size), 'm': M @ mat_trs(pos, rot), 'color': tuple(color),
          'bevel': bevel, 'tex': _all_faces(faces), 'tex_key': key}
    it.update(kw)
    out.append(it)
    return it


def _quad(out, M, size, pos, img, key, rot=(0, 0, 0), **kw):
    it = {'kind': 'quad', 'size': tuple(size), 'img': img, 'tex_key': key, 'm': M @ mat_trs(pos, rot),
          'cast': False}
    it.update(kw)
    out.append(it)
    return it


def _dyn(it, x):
    """Mark a time-dependent item (window glass, lamp, sign) with its world x for city_wave."""
    if _DYN is not None:
        _DYN[id(it)] = float(x)
    return it


# ---------------------------------------------------------------- faceted meshes
_ICO = None


def _ico():
    """Subdivided icosahedron (80 faces): the round faceted low-poly tree crown."""
    global _ICO
    if _ICO is None:
        t = (1 + 5 ** 0.5) / 2
        v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
             (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
        f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2),
             (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11),
             (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        verts = [np.array(p, float) / np.linalg.norm(p) for p in v]
        cache = {}

        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                m = verts[a] + verts[b]
                verts.append(m / np.linalg.norm(m))
                cache[k] = len(verts) - 1
            return cache[k]
        nf = []
        for a, b, c in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        V = np.array(verts)
        # make sure winding is CCW seen from outside
        F = []
        for a, b, c in nf:
            n = np.cross(V[b] - V[a], V[c] - V[a])
            F.append([a, b, c] if np.dot(n, V[a] + V[b] + V[c]) > 0 else [a, c, b])
        _ICO = (V, F)
    return _ICO


def _blob(out, pos, r, color, sq=(1, 1, 1), seed=0):
    V, F = _ico()
    rng = _rng(77, seed)
    jit = 1.0 + rng.uniform(-0.07, 0.07, len(V))
    Vj = V * jit[:, None]
    key = ('city_blob', int(seed) % 6)
    it = {'kind': 'mesh', 'verts': Vj, 'faces': F, 'mesh_key': key, 'color': tuple(color),
          'm': trans(*pos) @ scale_m(r * sq[0], r * sq[1], r * sq[2])}
    out.append(it)
    return it


def city_tree(out, x, z, s=1.0, v=0, y0=SW_Y):
    _cyl(out, I4, 0.32 * s, 3.6 * s, (x, y0 + 1.8 * s, z), TRUNK, seg=7)
    _blob(out, (x, y0 + 5.0 * s, z), 2.3 * s, LEAF[v % 3], sq=(1.0, 0.95, 1.0), seed=v)
    _blob(out, (x + 1.0 * s, y0 + 4.3 * s, z + 0.6 * s), 1.4 * s, LEAF[(v + 1) % 3], seed=v + 3)
    # tree pit
    _box(out, I4, (1.8, 0.06, 1.8), (x, y0 + 0.01, z), (112, 86, 64), bevel=False, cast=False)


# ---------------------------------------------------------------- textures
def _brick_img(kind, W, H, ppu, layout, seed):
    """Facade texture W x H units: brick or stone + floor bands + window surrounds (lintels/sills) + cornice."""
    key = ('facade', kind, W, H, ppu, tuple(layout), seed)
    if key in _TEX:
        return _TEX[key]
    pw, ph = int(W * ppu), int(H * ppu)
    brick = kind in BRICK
    base = BRICK.get(kind) or STONE[kind]
    im = Image.new('RGBA', (pw, ph), base + (255,))
    d = ImageDraw.Draw(im)
    rng = _rng(seed, 1)
    if brick:
        mortar = _mix(base, (235, 220, 200), 0.55)
        bh, bw = 0.34 * ppu, 0.95 * ppu
        rows = int(ph / bh) + 1
        for r in range(rows):
            y0 = ph - (r + 1) * bh
            off = (bw / 2) if r % 2 else 0
            x = -off
            while x < pw:
                k = float(rng.uniform(0.86, 1.1))
                d.rectangle([x + 1, y0 + 1, x + bw - 1, y0 + bh - 1], fill=_shade(base, k) + (255,))
                x += bw
            d.line([0, y0, pw, y0], fill=mortar + (255,), width=max(1, int(ppu * 0.05)))
        for r in range(rows):
            y0 = ph - (r + 1) * bh
            off = (bw / 2) if r % 2 else 0
            x = -off
            while x < pw:
                d.line([x, y0, x, y0 + bh], fill=mortar + (255,), width=max(1, int(ppu * 0.05)))
                x += bw
        band = TRIM
    else:
        line = _shade(base, 0.84)
        bh = 1.0 * ppu
        rows = int(ph / bh) + 1
        for r in range(rows):
            y0 = ph - (r + 1) * bh
            k = float(rng.uniform(0.96, 1.04))
            d.rectangle([0, y0, pw, y0 + bh], fill=_shade(base, k) + (255,))
            d.line([0, y0, pw, y0], fill=line + (255,), width=max(1, int(ppu * 0.05)))
            off = (1.0 if r % 2 else 0.0) * ppu
            x = off
            while x < pw:
                d.line([x, y0, x, y0 + bh], fill=line + (255,), width=max(1, int(ppu * 0.04)))
                x += 2.0 * ppu
        band = _shade(base, 0.9)
    # floor bands (stone string courses)
    nfl, gf, fl, nwin, ww, wh = layout
    for f in range(1, nfl):
        yb = gf + (f - 1) * fl
        y = ph - yb * ppu
        d.rectangle([0, y - 0.22 * ppu, pw, y + 0.12 * ppu], fill=band + (255,))
    # window surrounds on upper floors
    for f in range(1, nfl):
        yc = gf + (f - 1) * fl + fl * 0.5
        for i in range(nwin):
            xc = (i + 0.5) * W / nwin
            x0, x1 = (xc - ww / 2) * ppu, (xc + ww / 2) * ppu
            yt, yb_ = ph - (yc + wh / 2) * ppu, ph - (yc - wh / 2) * ppu
            # recess shadow
            d.rectangle([x0 - 0.16 * ppu, yt - 0.16 * ppu, x1 + 0.16 * ppu, yb_ + 0.12 * ppu],
                        fill=(250, 246, 236, 255) if brick else _shade(base, 0.78) + (255,))
            d.rectangle([x0 - 0.06 * ppu, yt - 0.06 * ppu, x1 + 0.06 * ppu, yb_], fill=(52, 50, 58, 255))
            # lintel + sill
            d.rectangle([x0 - 0.35 * ppu, yt - 0.5 * ppu, x1 + 0.35 * ppu, yt - 0.16 * ppu],
                        fill=(TRIM if brick else _shade(base, 0.86)) + (255,))
            d.rectangle([x0 - 0.3 * ppu, yb_ + 0.1 * ppu, x1 + 0.3 * ppu, yb_ + 0.38 * ppu],
                        fill=(TRIM if brick else _shade(base, 0.86)) + (255,))
    # cornice at the top
    d.rectangle([0, 0, pw, 0.55 * ppu], fill=(TRIM if brick else _shade(base, 0.86)) + (255,))
    d.rectangle([0, 0.55 * ppu, pw, 0.7 * ppu], fill=_shade(base, 0.55) + (255,))
    _TEX[key] = im
    return im


def _side_img(kind, D, H, ppu=10):
    key = ('side', kind, D, H)
    if key not in _TEX:
        _TEX[key] = _brick_img(kind, D, H, ppu, (1, H, FL_H, 0, 1, 1), 5)
    return _TEX[key]


def _pane_cols(time, rng):
    """(top colour, bottom colour, streak alpha) of one pane for a time."""
    if time == 'day':
        k = float(rng.uniform(0.9, 1.08))
        return _shade((178, 220, 248), k), _shade((86, 146, 210), k), 90
    if time == 'night':
        pick = float(rng.uniform())
        if pick < 0.72:
            return (255, 226, 150), (255, 186, 92), 0
        if pick < 0.88:
            return (255, 240, 196), (255, 214, 140), 0
        return (255, 196, 112), (236, 150, 70), 0
    return (40, 52, 84), (22, 28, 50), 26


def _pane_img(W, H, nfl, gf, fl, nwin, ww, wh, time, seed, ppu=16):
    """Window panes for all upper floors on a transparent W x (H) sheet (origin = facade bottom)."""
    key = ('panes', W, H, nfl, gf, fl, nwin, ww, wh, time, seed, ppu)
    if key in _TEX:
        return _TEX[key]
    pw, ph = int(W * ppu), int(H * ppu)
    im = Image.new('RGBA', (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ov = Image.new('RGBA', (pw, ph), (0, 0, 0, 0))
    dov = ImageDraw.Draw(ov)
    for f in range(1, nfl):
        yc = gf + (f - 1) * fl + fl * 0.5
        for i in range(nwin):
            rng = _rng(seed, f, i)
            c0, c1, streak = _pane_cols(time, rng)
            xc = (i + 0.5) * W / nwin
            x0, x1 = int((xc - ww / 2) * ppu), int((xc + ww / 2) * ppu)
            y0, y1 = int(ph - (yc + wh / 2) * ppu), int(ph - (yc - wh / 2) * ppu)
            for y in range(y0, y1):
                k = (y - y0) / max(1, y1 - y0)
                d.line([x0, y, x1, y], fill=_mix(c0, c1, k) + (255,))
            if streak:
                s = (x1 - x0)
                dov.polygon([(x0 + s * 0.15, y1), (x0 + s * 0.42, y1), (x1, y0 + (y1 - y0) * 0.35), (x1, y0 + (y1 - y0) * 0.1)],
                          fill=(255, 255, 255, streak))
            if time == 'night':
                # a soft interior hint: curtain edge / lamp silhouette
                cur = float(rng.uniform())
                if cur < 0.5:
                    d.rectangle([x0, y0, x0 + (x1 - x0) * 0.22, y1], fill=_shade(c1, 0.82) + (255,))
            # mullions (white frames like the ref)
            fw = max(2, int(0.1 * ppu))
            mc = (244, 240, 230, 255) if time == 'day' else ((120, 90, 60, 255) if time == 'night' else (70, 74, 90, 255))
            d.rectangle([(x0 + x1) / 2 - fw / 2, y0, (x0 + x1) / 2 + fw / 2, y1], fill=mc)
            ym = y0 + (y1 - y0) * 0.38
            d.rectangle([x0, ym - fw / 2, x1, ym + fw / 2], fill=mc)
            d.rectangle([x0, y0, x1, y1], outline=mc, width=fw)
    im = _over(im, ov)
    _TEX[key] = im
    return im


def _shop_glass_img(w, h, time, seed, ppu=20, door=False):
    """Display window: big panes with a thin transom, reflective by day, warm interior by night."""
    key = ('shopglass', w, h, time, seed, ppu, door)
    if key in _TEX:
        return _TEX[key]
    pw, ph = int(w * ppu), int(h * ppu)
    im = Image.new('RGBA', (pw, ph), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    rng = _rng(seed, 9)
    if time == 'day':
        c0, c1 = (170, 210, 236), (70, 116, 160)
    elif time == 'night':
        c0, c1 = (255, 232, 170), (250, 176, 90)
    else:
        c0, c1 = (36, 46, 74), (18, 22, 40)
    for y in range(ph):
        d.line([0, y, pw, y], fill=_mix(c0, c1, y / ph) + (255,))
    if time != 'blackout' and not door:
        # shelves / counter silhouettes inside
        sh = _shade(c1, 0.7)
        for k in range(2):
            yy = ph * (0.55 + 0.2 * k)
            d.rectangle([pw * 0.06, yy, pw * 0.94, yy + 0.12 * ppu], fill=sh + (255,))
        for k in range(int(w / 1.1)):
            xx = pw * 0.08 + k * 1.1 * ppu + float(rng.uniform(0, 0.3)) * ppu
            col = [(240, 160, 90), (250, 214, 120), (226, 120, 100), (180, 120, 80)][int(rng.integers(0, 4))]
            if time == 'night':
                col = _mix(col, (255, 220, 150), 0.3)
            d.ellipse([xx, ph * 0.55 - 0.42 * ppu, xx + 0.6 * ppu, ph * 0.55], fill=col + (255,))
    if time == 'day':
        ov = Image.new('RGBA', (pw, ph), (0, 0, 0, 0))
        dov = ImageDraw.Draw(ov)
        dov.polygon([(pw * 0.1, ph), (pw * 0.3, ph), (pw * 0.75, 0), (pw * 0.55, 0)], fill=(255, 255, 255, 70))
        dov.polygon([(pw * 0.4, ph), (pw * 0.46, ph), (pw * 0.92, 0), (pw * 0.86, 0)], fill=(255, 255, 255, 50))
        im = _over(im, ov)
        d = ImageDraw.Draw(im)
    fw = max(2, int(0.12 * ppu))
    mc = (60, 46, 40, 255)
    d.rectangle([0, ph * 0.2 - fw / 2, pw, ph * 0.2 + fw / 2], fill=mc)
    n = max(1, int(round(w / 3.0)))
    for k in range(1, n):
        d.rectangle([pw * k / n - fw / 2, 0, pw * k / n + fw / 2, ph], fill=mc)
    d.rectangle([0, 0, pw - 1, ph - 1], outline=mc, width=fw)
    _TEX[key] = im
    return im


def _stripe_img(c0, c1, n=8, scallop=False):
    key = ('stripe', c0, c1, n, scallop)
    if key not in _TEX:
        W, H = 256, 64 if scallop else 128
        im = Image.new('RGBA', (W, H), c1 + (255,))
        d = ImageDraw.Draw(im)
        sw = W / n
        for i in range(0, n, 2):
            d.rectangle([i * sw, 0, (i + 1) * sw, H], fill=c0 + (255,))
        if scallop:
            im2 = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            m = Image.new('L', (W, H), 0)
            dm = ImageDraw.Draw(m)
            dm.rectangle([0, 0, W, H * 0.55], fill=255)
            for i in range(n):
                dm.ellipse([i * sw, H * 0.1, (i + 1) * sw, H * 0.98], fill=255)
            im2.paste(im, (0, 0), m)
            im = im2
        _TEX[key] = im
    return _TEX[key]


def _sign_img(text, bg, fg, w, h, border=None):
    key = ('sign', text, bg, fg, w, h, border)
    if key not in _TEX:
        ppu = 48
        pw, ph = int(w * ppu), int(h * ppu)
        im = Image.new('RGBA', (pw, ph), bg + (255,))
        d = ImageDraw.Draw(im)
        if border:
            d.rectangle([4, 4, pw - 5, ph - 5], outline=border + (255,), width=max(3, int(ppu * 0.07)))
        size = int(ph * 0.66)
        while size > 8:
            f = _font(size)
            l, t, r, b = f.getbbox(text)
            if r - l < pw * 0.84 and b - t < ph * 0.66:
                break
            size -= 2
        l, t, r, b = f.getbbox(text)
        d.text(((pw - (r - l)) / 2 - l, (ph - (b - t)) / 2 - t), text, font=f, fill=fg + (255,))
        _TEX[key] = im
    return _TEX[key]


def _tower_img(kind, W, H, time, seed):
    """Curtain-wall / grid-window texture for skyline towers (one image wraps each face)."""
    key = ('tower', kind, W, H, time, seed)
    if key in _TEX:
        return _TEX[key]
    ppu = 6
    pw, ph = max(32, int(W * ppu)), max(64, int(H * ppu))
    rng = _rng(seed, 3)
    if kind == 'glass':
        frame = (210, 226, 240) if time == 'day' else ((60, 70, 96) if time == 'night' else (40, 46, 66))
    elif kind == 'teal':
        frame = (150, 200, 206) if time == 'day' else ((52, 74, 84) if time == 'night' else (34, 46, 56))
    else:   # concrete grid (beige, like the ref's tower)
        frame = (226, 216, 196) if time == 'day' else ((88, 82, 80) if time == 'night' else (52, 52, 60))
    im = Image.new('RGBA', (pw, ph), frame + (255,))
    d = ImageDraw.Draw(im)
    cw = 2.0 * ppu
    rh = 3.0 * ppu
    nx, ny = int(pw / cw), int(ph / rh)
    for j in range(ny):
        for i in range(nx):
            if time == 'day':
                g = float(j) / max(1, ny)
                if kind == 'glass':
                    c = _mix((120, 180, 236), (190, 226, 250), g)
                elif kind == 'teal':
                    c = _mix((60, 150, 170), (140, 210, 220), g)
                else:
                    c = (70, 96, 130)
            elif time == 'night':
                u = float(rng.uniform())
                c = (255, 214, 130) if u < 0.65 else ((255, 236, 186) if u < 0.85 else (210, 150, 80))
            else:
                u = float(rng.uniform())
                c = (30, 38, 62) if u < 0.8 else (40, 50, 78)
            inset = 1 if kind != 'concrete' else 2
            x0, y0 = i * cw + inset, j * rh + inset + (1 if kind == 'concrete' else 0)
            d.rectangle([x0, y0, x0 + cw - 2 * inset - (1 if kind == 'concrete' else 0), y0 + rh - 2 * inset - 2],
                        fill=c + (255,))
    if time == 'day' and kind != 'concrete':
        ov = Image.new('RGBA', (pw, ph), (0, 0, 0, 0))
        ImageDraw.Draw(ov).polygon([(0, ph * 0.7), (0, ph * 0.55), (pw, ph * 0.2), (pw, ph * 0.35)],
                                   fill=(255, 255, 255, 45))
        im = _over(im, ov)
    _TEX[key] = im
    return im


def _sidewalk_img(along, width, tile=2.0):
    key = ('csw', along, width, tile)
    if key not in _TEX:
        ppu = 16
        W, H = int(min(4096, along * ppu)), int(width * ppu)
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        sx = W / along
        n = int(along / tile)
        for i in range(n + 1):
            x = i * tile * sx
            d.line([x, 0, x, H], fill=(150, 146, 138, 120), width=2)
        m = int(width / tile)
        for j in range(1, m + 1):
            y = j * tile * ppu
            d.line([0, y, W, y], fill=(150, 146, 138, 120), width=2)
        _TEX[key] = im
    return _TEX[key]


def _road_img(along):
    key = ('croad', along)
    if key not in _TEX:
        ppu_x = min(4096, along * 14) / along
        W, H = int(along * ppu_x), 192
        ppu_y = H / 8.0
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        # double yellow centre line
        for off in (-0.16, 0.16):
            y = H / 2 + off * ppu_y
            d.rectangle([0, y - 0.07 * ppu_y, W, y + 0.07 * ppu_y], fill=(255, 206, 50, 255))
        # white dashed lane lines between parking lanes and the driving lanes
        for e in (2.2, 8.0 - 2.2):
            yy = e * ppu_y
            x = 0.0
            while x < along:
                d.rectangle([x * ppu_x, yy - 0.06 * ppu_y, (x + 1.5) * ppu_x, yy + 0.06 * ppu_y],
                            fill=(245, 245, 245, 190))
                x += 4.5
        rng = np.random.default_rng(SEED + 1)
        for _ in range(int(W * 0.5)):
            px, py = rng.integers(0, W), rng.integers(0, H)
            v = int(rng.choice([0, 255]))
            d.point((int(px), int(py)), fill=(v, v, v, 30))
        _TEX[key] = im
    return _TEX[key]


def _crosswalk_img():
    key = ('xwalk',)
    if key not in _TEX:
        W, H = 128, 256
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        n = 8
        for i in range(n):
            y0 = (i + 0.2) * H / n
            d.rectangle([0, y0, W, y0 + 0.6 * H / n], fill=(250, 250, 250, 235))
        _TEX[key] = im
    return _TEX[key]


def _leaf_img():
    key = ('hedge_leaf',)
    if key not in _TEX:
        W = 384
        im = Image.new('RGBA', (W, W), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        rng = np.random.default_rng(SEED + 5)
        for _ in range(700):
            x, y = int(rng.integers(0, W)), int(rng.integers(0, W))
            r = int(rng.integers(5, 13))
            c = (96, 186, 88, 150) if rng.uniform() < 0.5 else (40, 116, 56, 130)
            d.ellipse([x - r, y - r, x + r, y + r], fill=c)
        _TEX[key] = im
    return _TEX[key]


# ---------------------------------------------------------------- building
def _frame(cx, front_z, facing):
    return trans(cx, 0, front_z) @ rot_y(0 if facing > 0 else 180)


def building(out, x0, x1, front_z, facing, floors, kind, shop=None, depth=12.0, seed=0, time='day',
             lobby=False, roof_extra=True):
    """2-5 storey brick/stone building. shop = None | dict(text, bg, fg, awn=(c0, c1)) ; lobby = plain ground floor.
    Local frame: origin at the front-centre on the ground, +Z out of the facade toward the street."""
    W = x1 - x0
    cx = (x0 + x1) / 2
    M = _frame(cx, front_z, facing)
    H = GF_H + (floors - 1) * FL_H + 1.0
    nwin = max(2, int(W / 3.3))
    ww, wh = 1.7, 2.5
    layout = (floors, GF_H, FL_H, nwin, ww, wh)
    ppu = 22 if abs(cx) < 30 else 14
    img = _brick_img(kind, W, H, ppu, layout, seed)
    side = _side_img(kind, depth, H)
    _tbox(out, M, (W, H, depth), (0, H / 2, -depth / 2), BRICK.get(kind) or STONE[kind],
          {'front': img, 'left': side, 'right': side}, ('fac', kind, W, H, ppu, layout, seed))
    # cornice lip + roof
    cc = TRIM if kind in BRICK else _shade(STONE[kind], 0.9)
    _box(out, M, (W + 0.3, 0.45, 0.6), (0, H - 0.3, 0.1), cc, bevel=True)
    _box(out, M, (W - 0.6, 0.12, depth - 0.6), (0, H + 0.02, -depth / 2), (120, 118, 120), bevel=False, cast=False)
    if roof_extra:
        rng = _rng(seed, 44)
        if rng.uniform() < 0.5:
            # rooftop water tank (city icon)
            rx = float(rng.uniform(-W / 4, W / 4))
            _box(out, M, (1.8, 1.6, 0.3), (rx, H + 0.8, -depth * 0.6), WOOD, bevel=False)
            _cyl(out, M, 1.2, 2.2, (rx, H + 2.7, -depth * 0.6), (150, 100, 66), seg=9)
            _cyl(out, M, 1.3, 0.5, (rx, H + 4.05, -depth * 0.6), (90, 90, 96), seg=9, rot=(0, 0, 0))
        else:
            _box(out, M, (2.2, 1.2, 1.8), (float(rng.uniform(-W / 4, W / 4)), H + 0.6, -depth * 0.55),
                 (180, 184, 190))
    # upper floor panes (one image quad)
    pimg = _pane_img(W, H, floors, GF_H, FL_H, nwin, ww, wh, time, seed)
    q = _quad(out, M, (W, H), (0, H / 2, 0.035), pimg, ('panes', W, H, floors, nwin, time, seed),
              emit=0.92 if time == 'night' else 0.0)
    _dyn(q, cx)
    # ground floor
    if shop is not None:
        _shopfront(out, M, W, cx, shop, time, seed)
    else:
        _lobbyfront(out, M, W, cx, kind, time, seed)
    return M, H


def _glass_quad(out, M, w, h, pos, time, seed, cx, door=False):
    img = _shop_glass_img(round(w, 2), round(h, 2), time, seed, door=door)
    q = _quad(out, M, (w, h), pos, img, ('sg', round(w, 2), round(h, 2), time, seed, door),
              emit=0.85 if time == 'night' else 0.0)
    return _dyn(q, cx)


def _shopfront(out, M, W, cx, shop, time, seed):
    fc = shop.get('frame', (60, 52, 70))
    # painted timber frame around the shop (proud of the wall)
    _box(out, M, (W - 0.8, GF_H - 0.4, 0.3), (0, (GF_H - 0.4) / 2, 0.15), fc, bevel=True)
    dx = W / 2 - 2.6 if shop.get('door_right', True) else -(W / 2 - 2.6)
    # display window (left of the door)
    gw = W - 0.8 - 1.2 - 2.4 - 0.8
    gx = (-W / 2 + 0.4 + 0.6 + gw / 2) if dx > 0 else (W / 2 - 0.4 - 0.6 - gw / 2)
    _box(out, M, (gw + 0.3, 0.7, 0.6), (gx, 0.35, 0.3), _shade(fc, 1.25), bevel=True)          # stall riser
    _glass_quad(out, M, gw, 3.3, (gx, 0.7 + 1.65, 0.31), time, seed, cx)
    # door (glass upper)
    _box(out, M, (2.2, 4.4, 0.2), (dx, 2.2, 0.32), _shade(fc, 1.35))
    _glass_quad(out, M, 1.5, 2.4, (dx, 2.75, 0.43), time, seed + 7, cx, door=True)
    _box(out, M, (0.16, 0.16, 0.25), (dx - 0.7, 2.2, 0.5), BRASS)
    # sign band
    sw, sh = min(W - 2.0, 8.0), 1.2
    sig = _tbox(out, M, (sw, sh, 0.25), (0, GF_H + 0.25, 0.25), shop['bg'],
                {'front': _sign_img(shop['text'], shop['bg'], shop['fg'], sw, sh, border=shop['fg'])},
                ('sign', shop['text'], sw), emit=SIGN_EMIT[time])
    _dyn(sig, cx)
    # striped awning (tilted board + scalloped valance)
    c0, c1 = shop['awn']
    aw, ad = W - 1.0, 2.6
    pitch = 22.0
    yb = GF_H - 0.55
    zc = ad / 2 * math.cos(math.radians(pitch))
    yc = yb - ad / 2 * math.sin(math.radians(pitch))
    st = _stripe_img(c0, c1, n=max(6, int(aw / 0.9) // 2 * 2))
    _tbox(out, M, (aw, 0.1, ad), (0, yc, zc + 0.1), c1, {'top': st, 'bottom': st},
          ('awn', c0, c1, aw), rot=(0, pitch, 0))
    yv = yb - ad * math.sin(math.radians(pitch)) - 0.25
    zv = ad * math.cos(math.radians(pitch)) + 0.1
    vimg = _stripe_img(c0, c1, n=max(6, int(aw / 0.9) // 2 * 2), scallop=True)
    _quad(out, M, (aw, 0.6), (0, yv, zv), vimg, ('val', c0, c1, aw, 'f'))
    _quad(out, M, (aw, 0.6), (0, yv, zv - 0.01), vimg, ('val', c0, c1, aw, 'f'), rot=(180, 0, 0))


def _lobbyfront(out, M, W, cx, kind, time, seed):
    base = BRICK.get(kind) or STONE[kind]
    fc = _shade(base, 0.62) if kind in BRICK else (70, 76, 90)
    _box(out, M, (W - 0.8, 4.6, 0.22), (0, 2.3, 0.11), fc)
    _glass_quad(out, M, W - 1.6, 3.3, (0, 0.8 + 1.9, 0.23), time, seed + 31, cx)


# ---------------------------------------------------------------- the hero OFFICE building + door
OFFICE_X0, OFFICE_X1 = -7.0, 7.0
DOOR_X = 0.0
DOOR_W, DOOR_H = 2.6, 6.0
KNOB = (DOOR_X - 0.85, 3.0, NEAR_FRONT + 0.96)    # knob on the left leaf edge (Milo's right hand)


def _office(out, time):
    W = OFFICE_X1 - OFFICE_X0
    M, H = building(out, OFFICE_X0, OFFICE_X1, NEAR_FRONT, 1, 5, 'stone', shop=None, seed=11, time=time,
                    lobby=True, roof_extra=False)
    # remove the generic lobby: we built it already; add a grand portal over it (proud of the lobby glass)
    stone = STONE['stone']
    pill = _shade(stone, 0.94)
    for sx in (-1, 1):
        _box(out, M, (0.9, 7.2, 0.7), (DOOR_X + sx * (DOOR_W / 2 + 0.45), 3.6, 0.35), pill, bevel=True)
        _box(out, M, (1.2, 0.5, 0.9), (DOOR_X + sx * (DOOR_W / 2 + 0.45), 0.25, 0.4), _shade(stone, 0.8))
    _box(out, M, (DOOR_W + 2.6, 0.9, 0.9), (DOOR_X, 7.55, 0.45), pill, bevel=True)                 # lintel
    sg = _tbox(out, M, (DOOR_W + 1.6, 0.6, 0.1), (DOOR_X, 7.55, 0.93), (60, 44, 30),
               {'front': _sign_img('OFFICES', (60, 44, 30), (246, 200, 90), DOOR_W + 1.6, 0.6)}, ('sign', 'OFFICES'),
               emit=SIGN_EMIT[time])
    _dyn(sg, DOOR_X)
    # dark recess behind the door
    _box(out, M, (DOOR_W + 0.2, DOOR_H + 0.8, 0.5), (DOOR_X, (DOOR_H + 0.8) / 2, 0.25), (40, 34, 30), bevel=False)
    # the DOOR: varnished wood frame + big glass panel + wood kick panel
    dz = 0.52
    _box(out, M, (DOOR_W, DOOR_H, 0.18), (DOOR_X, DOOR_H / 2, dz), (138, 82, 44), bevel=True)
    _box(out, M, (DOOR_W - 0.5, 1.8, 0.08), (DOOR_X, 1.25, dz + 0.1), (160, 98, 54), bevel=True)  # kick panel
    _glass_quad(out, M, DOOR_W - 0.6, 3.3, (DOOR_X, 4.0, dz + 0.1), time, 501, DOOR_X, door=True)
    # push bar / plate on the other side + the BIG ROUND BRASS DOORKNOB at hand height (local x +0.85)
    kx = KNOB[0] - DOOR_X
    _cyl(out, M, 0.3, 0.06, (kx, 3.0, dz + 0.12), (210, 150, 40), rot=(0, 90, 0), seg=16)        # rose
    _cyl(out, M, 0.08, 0.22, (kx, 3.0, dz + 0.24), (226, 166, 46), rot=(0, 90, 0), seg=10)       # stem
    out.append({'kind': 'sphere', 'radius': 0.25, 'm': M @ trans(kx, 3.0, dz + 0.44), 'color': BRASS, 'emit': 0.12})
    _box(out, M, (0.14, 0.5, 0.06), (kx, 2.45, dz + 0.12), (210, 150, 40))                        # keyhole plate
    # step
    _box(out, M, (DOOR_W + 2.8, 0.12, 0.8), (DOOR_X, 0.06 + SW_Y, 0.4), _shade(stone, 0.85), bevel=False, cast=False)
    # brass address plaque + wall lamps either side
    for sx in (-1, 1):
        lx = DOOR_X + sx * (DOOR_W / 2 + 1.45)
        _box(out, M, (0.35, 0.35, 0.3), (lx, 5.7, 0.2), (40, 40, 46))
        out.append({'kind': 'sphere', 'radius': 0.3, 'm': M @ trans(lx, 5.3, 0.4),
                        'color': (255, 228, 160) if time == 'night' else ((250, 240, 220) if time == 'day' else (90, 90, 100)),
                        'emit': 0.95 if time == 'night' else 0.0, 'cast': False})
        _dyn(out[-1], lx)
    # planter pots either side of the entrance
    for sx in ():                       # (pots removed: they cluttered the door_close frame)
        px = DOOR_X + sx * (DOOR_W / 2 + 4.0)
        _cyl(out, M, 0.6, 1.1, (px, 0.55 + SW_Y, 0.6), (70, 72, 84), seg=8)
        _blob(out, tuple((M @ np.array([px, 1.75 + SW_Y, 0.6, 1.0]))[:3]), 0.8, LEAF[1], seed=21 + sx)


# ---------------------------------------------------------------- Milo's home (S07 b4)
HOME_X = 46.0
HOME_FRONT = -6.0
HOME_W, HOME_D, HOME_WALL = 10.0, 9.0, 9.0
HOME_WINDOWS = []          # filled below (world centre xyz, (w, h))
_HOME_WIN_LOCAL = [(2.4, 2.9, 2.2, 2.4), (-2.4, 6.9, 2.2, 2.2), (2.4, 6.9, 2.2, 2.2)]
for (_x, _y, _w, _h) in _HOME_WIN_LOCAL:
    HOME_WINDOWS.append(((HOME_X + _x, _y, HOME_FRONT + 0.15), (_w, _h)))
HOME_DOOR = (HOME_X - 2.4, 0.0, HOME_FRONT)


def _home(out, time):
    M = trans(HOME_X, 0, HOME_FRONT)
    wall = (128, 196, 236)
    _box(out, M, (HOME_W, HOME_WALL, HOME_D), (0, HOME_WALL / 2, -HOME_D / 2), wall, bevel=False)
    _box(out, M, (HOME_W + 0.3, 0.6, HOME_D + 0.3), (0, 0.3, -HOME_D / 2), _shade(wall, 0.75), bevel=False)
    _box(out, M, (HOME_W + 0.3, 0.3, HOME_D + 0.3), (0, 4.9, -HOME_D / 2), WHITE, bevel=False)          # floor band
    T._gable_roof(out, M @ trans(0, HOME_WALL, -HOME_D / 2), HOME_W, HOME_D, 0.75, (60, 70, 96), wall)
    T._chimney(out, M, 3.0, -HOME_D * 0.6, HOME_WALL - 1.0, HOME_WALL + 4.4, (176, 80, 66))
    # red door + porch step + awning
    dx = -2.4
    _box(out, M, (2.9, 6.0, 0.2), (dx, 3.0, 0.05), WHITE)
    _box(out, M, (2.3, 5.6, 0.2), (dx, 2.8 + 0.1, 0.12), (226, 38, 44))
    _box(out, M, (1.5, 1.1, 0.08), (dx, 4.2, 0.25), (240, 70, 70), bevel=False)
    out.append({'kind': 'sphere', 'radius': 0.17, 'm': M @ trans(dx + 0.75, 2.9, 0.32), 'color': BRASS})
    _box(out, M, (4.0, 0.3, 1.6), (dx, 0.15, 0.8), (226, 222, 214), cast=False)
    _box(out, M, (3.8, 0.25, 1.6), (dx, 6.5, 0.8), (60, 70, 96))
    glass = {'day': ((165, 214, 246), 0.0), 'night': ((255, 206, 120), 0.9), 'blackout': ((34, 44, 72), 0.0)}[time]
    for (x, y, w, h) in _HOME_WIN_LOCAL:
        _box(out, M, (w + 0.5, h + 0.5, 0.2), (x, y, 0.05), WHITE)
        g = _box(out, M, (w, h, 0.2), (x, y, 0.1), glass[0], bevel=False, cast=False,
                 tex=_all_faces({'front': T._tex_glass()}), tex_key='glass_x')
        if glass[1]:
            g['emit'] = glass[1]
        _dyn(g, HOME_X)
        _box(out, M, (w + 0.9, 0.25, 0.5), (x, y - h / 2 - 0.35, 0.25), WHITE)
        for sd in (-1, 1):
            _box(out, M, (0.6, h + 0.3, 0.16), (x + sd * (w / 2 + 0.65), y, 0.1), (60, 70, 96))
    # small front yard: lawn + low white fence along the sidewalk, path to the door
    _box(out, I4, (HOME_W + 2.0, 0.1, 4.0), (HOME_X, 0.03, (HOME_FRONT + NEAR_FRONT) / 2), (124, 204, 92),
         bevel=False, cast=False)
    _box(out, I4, (2.0, 0.11, 4.0), (HOME_X + dx, 0.04, (HOME_FRONT + NEAR_FRONT) / 2), (226, 222, 214),
         bevel=False, cast=False)
    for sx0, sx1 in ((-6.0, dx - 1.2), (dx + 1.2, 6.0)):
        L = sx1 - sx0
        _box(out, I4, (L, 0.25, 0.15), (HOME_X + (sx0 + sx1) / 2, 1.2, NEAR_FRONT - 0.2), WHITE, bevel=False)
        _box(out, I4, (L, 0.25, 0.15), (HOME_X + (sx0 + sx1) / 2, 0.6, NEAR_FRONT - 0.2), WHITE, bevel=False)
        n = int(L / 1.0)
        for i in range(n + 1):
            _box(out, I4, (0.3, 1.6, 0.14), (HOME_X + sx0 + i * L / max(n, 1), 0.8, NEAR_FRONT - 0.1), WHITE)
    # side walls (brick) to close the gap between neighbours
    for sx in (-1, 1):
        _box(out, I4, (0.4, 3.0, 4.0), (HOME_X + sx * 5.8, 1.5, (HOME_FRONT + NEAR_FRONT) / 2), BRICK['brick_dark'],
             bevel=False)


# ---------------------------------------------------------------- cars
CAR_COLORS = {'blue': (44, 98, 214), 'yellow': (250, 196, 36), 'red': (226, 48, 44), 'green': (60, 170, 110),
              'white': (236, 236, 236), 'orange': (250, 130, 40)}


def city_car(pos, yaw=0.0, color=(44, 98, 214), time='day'):
    """Boxy low-poly toy car (ref style): origin bottom centre, 4.6 long along local X (front +X), 2.1 wide."""
    out = []
    M = trans(*pos) @ rot_y(yaw)
    c = tuple(color)
    _box(out, M, (4.6, 1.0, 2.1), (0, 0.95, 0), c)                                   # body
    _box(out, M, (2.5, 0.9, 1.9), (-0.3, 1.9, 0), c)                                 # cabin
    glass = (40, 52, 72) if time != 'day' else (64, 86, 112)
    _box(out, M, (2.3, 0.7, 1.95), (-0.3, 1.9, 0), glass, bevel=False)              # side windows band
    _box(out, M, (2.56, 0.12, 1.96), (-0.3, 2.38, 0), c, bevel=False)               # roof cap
    _box(out, M, (0.12, 0.7, 1.7), (0.92, 1.88, 0), glass, bevel=False, rot=(0, 0, -20))   # windscreen
    _box(out, M, (4.7, 0.25, 2.15), (0, 0.6, 0), (40, 40, 46), bevel=False)          # bumper band
    for sx in (-1, 1):
        for sz in (-1, 1):
            _cyl(out, M, 0.52, 0.42, (sx * 1.45, 0.52, sz * 0.92), (26, 26, 30), rot=(0, 90, 0), seg=12)
    hl = (255, 246, 210)
    for sz in (-0.7, 0.7):
        _box(out, M, (0.1, 0.25, 0.45), (2.32, 1.1, sz), hl, bevel=False)
        _box(out, M, (0.1, 0.25, 0.4), (-2.32, 1.1, sz), (220, 40, 40), bevel=False)
    return out


# ---------------------------------------------------------------- street furniture
def _streetlight(out, x, z, side, time):
    lit = 1.0 if time == 'night' else 0.0
    yaw = -90.0 if side > 0 else 90.0          # arm over the road
    items = PS.prop('streetlight', pos=(x, SW_Y, z), rot=(yaw, 0, 0), lit=lit)
    for it in items:
        out.append(it)
    # the bulb (+ glow sprite when lit) are the last items: time-dependent
    for it in items[-2 if lit > 0 else -1:]:
        _dyn(it, x)


def _cheap_lamp(out, x, z, side, time):
    """3-item stand-in for props_ss 'streetlight' (same height/colour) for the distance."""
    _cyl(out, I4, 0.16, 7.7, (x, 3.85 + SW_Y, z), (120, 126, 136), seg=6)
    dz = 1.6 * side
    _box(out, I4, (0.16, 0.16, 1.7), (x, 7.75, z + dz / 2), (120, 126, 136), bevel=False)
    b = {'kind': 'sphere', 'radius': 0.42, 'm': trans(x, 7.8, z + dz) @ scale_m(1.1, 0.55, 1.0),
         'color': (255, 236, 170) if time == 'night' else ((236, 232, 220) if time == 'day' else (110, 112, 122)),
         'emit': 1.0 if time == 'night' else 0.0, 'cast': False}
    out.append(b)
    _dyn(b, x)


def _hedge(out):
    x0, x1, z = HEDGE_X0, HEDGE_X1, HEDGE_Z
    L = x1 - x0
    xc = (x0 + x1) / 2
    stone = (196, 186, 170)
    _box(out, I4, (L, 0.8, 1.7), (xc, 0.4 + SW_Y, z), stone)
    _box(out, I4, (L - 0.3, 0.1, 1.4), (xc, 0.85 + SW_Y, z), (110, 78, 56), bevel=False)
    leaf = _leaf_img()
    _tbox(out, I4, (L - 0.4, 1.7, 1.4), (xc, 0.8 + 0.85 + SW_Y, z), HEDGE_C,
          {'front': leaf, 'back': leaf, 'top': leaf, 'left': leaf, 'right': leaf}, ('hedge', L), bevel=True)
    # a few faceted bumps on top so it reads as foliage, not a box
    for i in range(5):
        _blob(out, (x0 + 0.9 + i * (L - 1.8) / 4, 2.45 + SW_Y, z), 0.75, _shade(HEDGE_C, 1.08 if i % 2 else 0.96),
              sq=(1.3, 0.55, 1.0), seed=30 + i)


def _transformer(out, time):
    x, z = UTIL_X, UTIL_Z
    pole_c = (124, 92, 66)
    _cyl(out, I4, 0.26, 12.0, (x, 6.0, z), pole_c, seg=8)
    _box(out, I4, (0.3, 0.3, 3.4), (x, 11.0, z), pole_c, bevel=False)                       # crossarm (along Z)
    for dz in (-1.4, 0.0, 1.4):
        _cyl(out, I4, 0.12, 0.45, (x, 11.38, z + dz), (120, 200, 180), seg=6)
    # transformer can bolted to the pole (bolt target)
    _cyl(out, I4, 0.62, 1.6, TRANSFORMER, (150, 156, 166), seg=10)
    _cyl(out, I4, 0.66, 0.15, (TRANSFORMER[0], TRANSFORMER[1] + 0.85, TRANSFORMER[2]), (110, 114, 124), seg=10)
    _box(out, I4, (0.2, 0.5, 0.2), (TRANSFORMER[0], TRANSFORMER[1] + 1.05, TRANSFORMER[2]), (230, 230, 230))
    _box(out, I4, (0.3, 0.6, 0.4), (x - 0.15, TRANSFORMER[1], z), (80, 80, 86))            # bracket
    # pad transformer box at its foot (green cabinet with a warning sticker)
    bx, bz = PAD[0], PAD[2]
    _box(out, I4, (1.8, 1.5, 1.4), (bx, 0.75 + SW_Y, bz), (70, 128, 90))
    warn = _sign_img('!', (255, 210, 40), (20, 20, 20), 0.5, 0.5)
    _tbox(out, I4, (0.5, 0.5, 0.04), (bx, 1.1 + SW_Y, bz - 0.71), (255, 210, 40), {'back': warn}, ('warn',))
    # overhead wires along the far sidewalk between utility poles
    for (xa, xb) in ((UTIL_X - 30.0, UTIL_X), (UTIL_X, UTIL_X + 30.0)):
        for dz in (-1.4, 1.4):
            _box(out, I4, (abs(xb - xa), 0.05, 0.05), ((xa + xb) / 2, 11.2, z + dz), (40, 40, 44), bevel=False,
                 cast=False)
    for xo in (UTIL_X - 30.0, UTIL_X + 30.0):
        _cyl(out, I4, 0.24, 12.0, (xo, 6.0, z), pole_c, seg=8)
        _box(out, I4, (0.3, 0.3, 3.4), (xo, 11.0, z), pole_c, bevel=False)


def _crosswalk(out, x):
    img = _crosswalk_img()
    _quad(out, I4, (4.0, 7.6), (x, 0.012, ROAD_ZC), img, 'xwalk', rot=(0, -90, 0), decal=True, unlit=False)


def _bench(out, x, z, yaw):
    M = trans(x, SW_Y, z) @ rot_y(yaw)
    _box(out, M, (3.0, 0.2, 0.9), (0, 1.0, 0), WOOD)
    _box(out, M, (3.0, 0.8, 0.15), (0, 1.6, -0.45), WOOD, rot=(0, -10, 0))
    for sx in (-1.2, 1.2):
        _box(out, M, (0.15, 1.0, 0.8), (sx, 0.5, 0), DARK)


def _hydrant(out, x, z):
    c = (232, 52, 46)
    _cyl(out, I4, 0.36, 1.3, (x, 0.65 + SW_Y, z), c, seg=8)
    _cyl(out, I4, 0.38, 0.3, (x, 1.42 + SW_Y, z), _shade(c, 0.85), seg=8)
    _cyl(out, I4, 0.15, 1.1, (x, 0.9 + SW_Y, z), (250, 220, 60), rot=(0, 0, 90), seg=6)


def _bin(out, x, z):
    _cyl(out, I4, 0.45, 1.5, (x, 0.75 + SW_Y, z), (52, 110, 70), seg=8)
    _cyl(out, I4, 0.5, 0.15, (x, 1.55 + SW_Y, z), (40, 86, 56), seg=8)


# ---------------------------------------------------------------- layout tables
HERO_POLE = (4.5, SW_Y, 1.9)
HEDGE_X0, HEDGE_X1, HEDGE_Z = 8.6, 15.0, 0.9
UTIL_X, UTIL_Z = 16.0, 13.0
TRANSFORMER = (16.0, 8.6, 13.0 - 0.75)       # can centre (on the street side of the pole)
PAD = (13.6, SW_Y, 14.2)

NEAR_ROW = [  # (x0, x1, floors, kind, shop)
    (-110, -96, 4, 'brick', None), (-96, -84, 3, 'stone_p', None), (-84, -74, 5, 'brick_dark', None),
    (-74, -60, 4, 'stone_b', None),
    (-60, -46, 3, 'brick2', {'text': 'PIZZA', 'bg': (40, 140, 70), 'fg': (255, 255, 255),
                             'awn': ((40, 150, 70), (250, 250, 246))}),
    (-46, -34, 4, 'brick', None),
    (-34, -20, 3, 'stone', {'text': 'BOOKS', 'bg': (120, 60, 150), 'fg': (255, 230, 120),
                            'awn': ((140, 70, 170), (250, 250, 246))}),
    (-20, -7, 3, 'brick', {'text': 'DINER', 'bg': (40, 90, 200), 'fg': (255, 255, 255),
                           'awn': ((44, 100, 214), (250, 250, 246)), 'frame': (40, 60, 110)}),
    # (-7, 7) = OFFICE (hero door), built separately
    (7, 19, 3, 'brick2', {'text': 'BAKERY', 'bg': (214, 46, 46), 'fg': (255, 255, 255),
                          'awn': ((226, 50, 50), (250, 250, 246)), 'frame': (110, 40, 40), 'door_right': False}),
    (19, 32, 4, 'brick_dark', None),
    (32, 40, 3, 'stone_g', None),
    # (40, 52) = Milo's HOME
    (52, 66, 4, 'brick', {'text': 'FLOWERS', 'bg': (250, 140, 170), 'fg': (255, 255, 255),
                          'awn': ((250, 120, 160), (250, 250, 246))}),
    (66, 80, 3, 'stone', None), (80, 94, 5, 'brick2', None), (94, 110, 3, 'stone_b', None),
]
FAR_ROW = [
    (-110, -96, 3, 'stone', None), (-96, -82, 4, 'brick', None),
    (-82, -68, 3, 'brick_or', {'text': 'CAFE', 'bg': (60, 40, 30), 'fg': (255, 220, 140),
                               'awn': ((230, 120, 40), (250, 250, 246))}),
    (-68, -54, 5, 'stone_b', None), (-54, -40, 3, 'brick', None),
    (-40, -26, 4, 'stone_p', {'text': 'SHOES', 'bg': (30, 30, 40), 'fg': (255, 255, 255),
                              'awn': ((40, 40, 50), (250, 250, 246))}),
    (-26, -12, 3, 'brick_dark', None), (-12, 2, 5, 'stone', None),
    (2, 14, 3, 'brick2', {'text': 'GROCERY', 'bg': (40, 140, 70), 'fg': (255, 255, 255),
                          'awn': ((50, 160, 80), (250, 250, 246))}),
    (14, 28, 4, 'stone_g', None), (28, 40, 3, 'brick', None),
    (40, 54, 4, 'brick_or', {'text': 'BARBER', 'bg': (30, 60, 140), 'fg': (255, 255, 255),
                             'awn': ((214, 40, 40), (250, 250, 246))}),
    (54, 68, 5, 'stone_b', None), (68, 82, 3, 'brick', None), (82, 96, 4, 'stone', None),
    (96, 110, 3, 'brick2', None),
]
TOWERS = [  # (x, z, w, d, h, kind)
    (-64, -34, 14, 14, 44, 'concrete'), (-30, -40, 16, 16, 64, 'glass'), (2, -36, 12, 12, 50, 'teal'),
    (26, -44, 16, 16, 74, 'glass'), (58, -36, 14, 14, 46, 'concrete'), (92, -44, 16, 16, 58, 'glass'),
    (-100, -40, 16, 16, 52, 'teal'),
    (-70, 48, 16, 16, 56, 'glass'), (-34, 56, 18, 18, 72, 'concrete'), (6, 50, 14, 14, 52, 'glass'),
    (40, 58, 18, 18, 66, 'teal'), (80, 48, 14, 14, 48, 'concrete'),
    (-130, 6, 16, 16, 60, 'glass'), (140, 10, 18, 18, 70, 'teal'),
]
FILLER_BLOCKS = [(-150, -125, 'n'), (-125, -110, 'n'), (110, 125, 'n'), (125, 150, 'n'),
                 (-150, -125, 'f'), (-125, -110, 'f'), (110, 125, 'f'), (125, 150, 'f')]
VISTA = [  # far towers closing both ends of the street vista: (x, z, w, d, h, kind)
    (200, 7, 24, 24, 62, 'glass'), (178, -18, 20, 16, 44, 'concrete'), (182, 34, 20, 16, 50, 'teal'),
    (-200, 7, 24, 24, 58, 'teal'), (-180, -18, 20, 16, 40, 'concrete'), (-184, 34, 20, 16, 48, 'glass'),
]


def _tower(out, x, z, w, d, h, kind, time, seed):
    img = _tower_img(kind, w, h, time, seed)
    base = {'glass': (110, 170, 230), 'teal': (70, 160, 176), 'concrete': (224, 214, 192)}[kind]
    it = _tbox(out, I4, (w, h, d), (x, h / 2, z), base,
               {'front': img, 'back': img, 'left': img, 'right': img}, ('tower', kind, w, h, time, seed),
               emit=0.85 if time == 'night' else 0.0)
    _dyn(it, x)
    _box(out, I4, (w + 0.6, 1.2, d + 0.6), (x, h + 0.6, z), _shade(base, 0.8) if kind != 'concrete' else (200, 190, 170),
         bevel=False)
    rng = _rng(seed, 8)
    if rng.uniform() < 0.6:
        _box(out, I4, (w * 0.5, 4.0, d * 0.5), (x, h + 3.2, z), _shade(base, 0.7), bevel=False)
        _cyl(out, I4, 0.15, 6.0, (x, h + 8.0, z), (200, 200, 210), seg=5)


def _ground(out):
    L = X_MAX - X_MIN
    out.append({'kind': 'box', 'size': (3000, 0.1, 3000), 'pos': (0, -0.09, 0), 'color': GROUND_C, 'bevel': False,
                'cast': False})
    _tbox(out, I4, (L, 0.2, 8.0), (0, -0.1, ROAD_ZC), ROAD_C, {'top': _road_img(L)}, ('croad', L), cast=False)
    for z0, z1 in ((NEAR_FRONT - 0.2, 2.7), (11.3, FAR_FRONT + 0.2)):
        w = z1 - z0
        _tbox(out, I4, (L, 0.16, w), (0, SW_Y - 0.08, (z0 + z1) / 2), SIDEWALK_C,
              {'top': _sidewalk_img(L, round(w, 2))}, ('csw', L, round(w, 2)), cast=False)
    for zc in (2.85, 11.15):
        _box(out, I4, (L, 0.32, 0.3), (0, KERB_Y - 0.16, zc), KERB_C, bevel=False, cast=False)
    # back alleys (behind the rows, seen from the aerial)
    for zc in (-18.0, 37.0):
        _box(out, I4, (L, 0.1, 6.0), (0, -0.02, zc), (110, 112, 122), bevel=False, cast=False)


# ---------------------------------------------------------------- landmarks
CITY = {
    'door': (DOOR_X, SW_Y, NEAR_FRONT + 0.6),          # door face centre at the ground (door plane z ~ -1.4)
    'doorknob': KNOB,                                  # brass knob centre (y 3.0)
    'door_stand': (DOOR_X + 0.69, SW_Y, 0.11),         # yaw 205 + arm_r (55, -15): right fist on the knob
    'pole': HERO_POLE,                                 # hero streetlight base (top of sidewalk)
    'pole_lamp': (HERO_POLE[0], 7.8, HERO_POLE[2] + 1.7),
    'pole_hit': (HERO_POLE[0] - 0.2, 3.8, HERO_POLE[2]),    # where both palms slap
    'pole_stand': (HERO_POLE[0] - 1.72, SW_Y, HERO_POLE[2]),  # yaw 90 + arm_l/arm_r (80, -40): palms on the pole
    'transformer': TRANSFORMER,                        # can on the far utility pole (S03 bolt target)
    'transformer_box': (PAD[0], 1.5 + SW_Y, PAD[2]),   # top of the green pad box (spark puff)
    'util_pole': (UTIL_X, 0.0, UTIL_Z),
    'hedge': ((HEDGE_X0 + HEDGE_X1) / 2, SW_Y, HEDGE_Z),    # planter centre on the ground; hedge top y ~2.5
    'hedge_hit': ((HEDGE_X0 + HEDGE_X1) / 2 + 0.8, 2.2, HEDGE_Z),
    'cop_start': (HERO_POLE[0] - 2.6, SW_Y, 1.0),      # cop beside Milo before the grab
    'van_stop': (13.0, 0.0, 5.3),                      # van origin, rot (180,0,0): cab toward -X
    'van_from': (70.0, 0.0, 5.3),
    'van_milo': (8.0, 0.0, 9.0),                       # Milo on the road facing the van (yaw 90)
    'swat': [(11.2, 0.0, 8.4), (13.4, 0.0, 9.6), (15.4, 0.0, 8.2), (17.2, 0.0, 9.4)],
    'street_mid': (4.0, 0.0, 7.0),
    'crosswalk': (-27.0, 0.0, 7.0),
    'home': (HOME_X - 2.4, 0.0, NEAR_FRONT - 1.6),     # yard path in front of the red door
    'home_door': (HOME_X - 2.4, 0.3, HOME_FRONT + 0.6),
    'home_roof': (HOME_X, HOME_WALL + 3.4, HOME_FRONT - HOME_D / 2),
    'home_center': (HOME_X, 0.0, HOME_FRONT - HOME_D / 2),
}
CITY['yaw'] = {
    'door_stand': 205.0, 'pole_stand': 90.0, 'cop_start': 70.0, 'van_stop': 180.0, 'van_from': 180.0,
    'van_milo': 90.0, 'swat': -90.0, 'street_mid': 0.0, 'home': 0.0, 'home_door': 0.0, 'door': 0.0,
}

CAMS = {
    # S01: hand + knob + face. Camera along the wall on the knob side, between the door plane and Milo's face.
    'door_close': {'pos': (-6.6, 3.0, -0.3), 'target': (-0.9, 2.95, -0.45), 'fov': 40},
    'door_medium': {'pos': (-4.0, 3.8, 7.0), 'target': (0.5, 3.0, -0.6), 'fov': 42},
    # S02 b2: Milo (profile, slapping) + the full streetlight, office + bakery behind
    'pole': {'pos': (9.0, 4.6, 13.8), 'target': (4.0, 4.1, 1.2), 'fov': 46},
    # S03 b1: from the far sidewalk looking back: Milo (right, facing camera) -> bolt up-left to the transformer
    'street_wide': {'pos': (28.0, 3.5, 14.5), 'target': (12.0, 4.5, 8.0), 'fov': 52},
    'hedge': {'pos': (13.5, 3.8, 12.5), 'target': (12.3, 1.9, 0.6), 'fov': 50},
    # S04 b2: Milo foreground left (profile, on the road) + the van mid right; SWAT between
    'van': {'pos': (4.0, 3.5, 15.0), 'target': (12.0, 3.0, 5.0), 'fov': 58},
    'van_wide': {'pos': (-4.0, 6.5, 19.0), 'target': (13.0, 2.6, 6.0), 'fov': 58},
    'skyline_night': {'pos': (-62.0, 30.0, 7.0), 'target': (30.0, 10.0, 7.0), 'fov': 56},
    'aerial': {'pos': (-30.0, 55.0, 30.0), 'target': (6.0, 0.0, 4.0), 'fov': 50},
    'home': {'pos': (HOME_X + 3.0, 3.0, 18.5), 'target': (HOME_X, 3.8, HOME_FRONT), 'fov': 56},
}


# ---------------------------------------------------------------- public API
_CACHE = {}
_DYN_CACHE = {}


def city_items(time='day'):
    """Static city. Cached per time. Do not mutate the returned list."""
    global _DYN
    if time not in ('day', 'night', 'blackout'):
        time = 'day'
    if time in _CACHE:
        return _CACHE[time]
    _DYN = {}
    out = []
    _ground(out)
    for i, (x0, x1, fl, kind, shop) in enumerate(NEAR_ROW):
        building(out, x0, x1, NEAR_FRONT, 1, fl, kind, shop=shop, seed=100 + i, time=time,
                 roof_extra=abs((x0 + x1) / 2) < 70)
    _office(out, time)
    _home(out, time)
    for i, (x0, x1, fl, kind, shop) in enumerate(FAR_ROW):
        building(out, x0, x1, FAR_FRONT, -1, fl, kind, shop=shop, seed=200 + i, time=time,
                 roof_extra=abs((x0 + x1) / 2) < 70)
    for i, (x, z, w, d, h, kind) in enumerate(TOWERS):
        _tower(out, x, z, w, d, h, kind, time, 300 + i)
    for i, (x, z, w, d, h, kind) in enumerate(VISTA):
        _tower(out, x, z, w, d, h, kind, time, 500 + i)
    for i, (x0, x1, side) in enumerate(FILLER_BLOCKS):
        fz = (NEAR_FRONT - 7.0) if side == 'n' else (FAR_FRONT + 7.0)
        h = 18.0 + 8.0 * (i % 3)
        _tower(out, (x0 + x1) / 2, fz, x1 - x0, 14.0, h, 'concrete', time, 400 + i)
    # streetlights every 12: props_ss near the action, 3-item stand-ins further out
    for k in range(-9, 9):
        for side, x, z in ((1, HERO_POLE[0] + 12.0 * k, HERO_POLE[2]), (-1, HERO_POLE[0] + 6.0 + 12.0 * k, 12.4)):
            if side < 0 and (abs(x - UTIL_X) < 8 or abs(x - HOME_X) < 4):
                continue
            if abs(x - HERO_POLE[0]) <= 25.0:
                _streetlight(out, x, z, side, time)
            else:
                _cheap_lamp(out, x, z, side, time)
    _hedge(out)
    _transformer(out, time)
    _crosswalk(out, -27.0)
    _crosswalk(out, 70.0)
    # trees (round faceted)
    for i, (x, z) in enumerate(((-13.5, 1.5), (24.0, 1.5), (-38.0, 1.5), (-4.0, 13.2), (36.0, 13.2), (-46.0, 13.2),
                                (60.0, 1.5))):
        city_tree(out, x, z, s=1.0 if i < 3 else 0.95, v=i)
    _bench(out, -9.5, -0.6, 0.0)
    _bench(out, 8.0, 19.6, 180.0)
    _hydrant(out, 9.0 + 12.0, 2.0)
    _hydrant(out, -20.0, 12.0)
    _bin(out, -3.0 + 12, 2.1)
    _bin(out, 24.5, 12.0)
    # parked cars
    for (x, z, yaw, col) in ((-24.0, 4.3, 0.0, 'blue'), (-12.0, 4.3, 0.0, 'yellow'), (-6.0, 9.7, 180.0, 'red'),
                             (58.0, 9.7, 180.0, 'green'), (-40.0, 9.7, 180.0, 'orange'), (38.0, 4.3, 0.0, 'white')):
        out.extend(city_car((x, 0.0, z), yaw, CAR_COLORS[col], time))
    _DYN_CACHE[time] = _DYN
    _DYN = None
    _CACHE[time] = out
    return out


def city_wave(k, x0=HERO_POLE[0], reach=160.0):
    """Blackout -> night wave for S05 b5: time-dependent items within |x - x0| <= k*reach are switched on."""
    dark = city_items('blackout')
    lit = city_items('night')
    dd, dl = _DYN_CACHE['blackout'], _DYN_CACHE['night']
    r = max(0.0, float(k)) * reach
    if r <= 0:
        return list(dark)
    out = [it for it in dark if not (id(it) in dd and abs(dd[id(it)] - x0) <= r)]
    out += [it for it in lit if id(it) in dl and abs(dl[id(it)] - x0) <= r]
    return out


def _item_xz(it):
    if 'm' in it:
        return float(it['m'][0, 3]), float(it['m'][2, 3])
    p = it.get('pos', (0, 0, 0))
    return float(p[0]), float(p[2])


def city_items_near(center, radius, time='day'):
    """Cull: items whose xz footprint lies within radius of center (big slabs always kept)."""
    cx, cz = center[0], center[2]
    keep = []
    for it in city_items(time):
        sz = it.get('size', (0, 0, 0))
        ext = max(sz[0], sz[2]) / 2 if isinstance(sz, tuple) and len(sz) == 3 else (
            max(sz) / 2 if isinstance(sz, tuple) else 2.0)
        if ext > 60:
            keep.append(it)
            continue
        x, z = _item_xz(it)
        if math.hypot(x - cx, z - cz) <= radius + ext + 2.0:
            keep.append(it)
    return keep


if __name__ == '__main__':
    import time as _t
    for tm in ('day', 'night', 'blackout'):
        t0 = _t.time()
        print(tm, len(city_items(tm)), 'items', f'{_t.time() - t0:.2f}s build')
