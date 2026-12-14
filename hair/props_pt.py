"""props_pt.py - hero props for "Every Chest Has a 1-in-137,500 Pirate Token" (owner: LOOT agent).

CONTRACT (names fixed by briefs/BRIEF.md; same placement convention as props.prop)
    prop(name, m=None, pos=None, rot=(0,0,0), scale=1.0, t=0.0, **kw) -> [engine items]
        placement: a 4x4 'm' OR pos + rot (yaw, pitch, roll) [+ uniform or (sx,sy,sz) scale]. +Y up, front +Z.
    PROP_NAMES = ('token', 'chest_gold', 'chest_wood', 'chest_rusty', 'pickaxe', 'helmet', 'bandana',
                  'crown_stack', 'cape')
    Importing this module also registers these names in the kit's props builder table, so avatar
    pose['prop_r'] / ['prop_l'] = {'name': 'pickaxe', ...} works (the kit file itself is untouched).

PROPS
    token        THE PIRATE TOKEN. Thick gold coin r 0.8 (1.6 across), 0.4 thick, raised rim + bead ring, chunky
                 cute skull-and-crossbones relief on BOTH faces. Origin = centre, face toward +Z (spin it with
                 rot yaw). kw glow=0.6 (halo 0..1), rays=0.0 (rotating light rays behind it, 0..1, need t),
                 holo=False (True = see-through cyan-gold projected advert: additive, scan lines drifting down,
                 flicker; all pure functions of t), cone=0.0 (holo only: faint projector cone from below,
                 0..1, length kw cone_len=3.0), emit=None (override solid emit). ~110 items (+2 glow/rays).
    chest_gold   kit chest look (1.6 x 0.92 body, lid arch to 1.45), origin bottom centre, front +Z.
                 kw open=0..1, glow=0..1|bool, empty=False. empty=False -> the KIT chest (treasure heap, kit
                 light beam when open); empty=True -> opened and EMPTY: dark inside, no light (glow ignored).
                 Closed + glow>0 -> soft golden halo + twinkle (the "glowing chests everywhere").
    chest_wood   plain wooden chest, iron straps, same size. kw open=0..1, empty=True (always dark inside).
    chest_rusty  THE LEFTOVER: 0.8x size, rust-brown planks, rusty orange straps with rust patches, dents, lid
                 askew (yawed + rolled + shifted), one broken hinge hanging. kw open=0..1 (lid flies back ~125
                 deg, askew), glow=0..1 (gold light leaking from the seam when closed, from inside when open),
                 shake=0..1 (rattle amplitude, phase from t). ~60 items.
    pickaxe      chunky toy pickaxe 3.4 long: wooden handle with leather grip + knob, grey-steel double-pointed
                 head (picks along local +-Z, curving down toward the handle). Origin = grip at mid-handle,
                 head up (+Y), like the kit 'shovel'. kw gold=False. ~22 items.
    helmet       yellow mining hard-hat: dome + ridge + rim band + front peak + round headlamp (kw lamp=0..1:
                 lens emit + glow sprite + soft forward beam). Origin = centre of the rim bottom, front +Z.
                 WEAR: prop('helmet', m=helmet_m(style, pose), lamp=k)  (= props.on_head(style, pose,
                 HELMET_FIT[style][0]) @ scale_m(HELMET_FIT[style][1])). ~24 items.
    bandana      Kevin's tiny gold pirate bandana in his HEAD frame (origin = head centre). Use kevin_bandana.
    crown_stack  absurd wobbling stack of n=4 gold crowns (kw n 1..6, wobble=time (default t), amp=1.0),
                 origin bottom centre of the lowest crown. WEAR: prop('crown_stack', m=crown_stack_m(style,
                 pose), n=4, wobble=t). ~30 items per crown.
    cape         golden cape in an avatar BACK frame (see cape_items). kw sway=time, flare=1.0.

HELPERS
    helmet_m(style, pose) -> 4x4          HELMET_FIT = {style: (sink, scale)} (computed from each style's hair)
    held_pickaxe(side='r', gold=False, scale=1.0) -> prop spec dict for pose['prop_'+side]: the over-the-
                 shoulder CARRY; the arm must be at CARRY_ARM (use carry_pose to set both).
    carry_pose(pose, side='r', gold=False) -> pose copy with arm_<side>=CARRY_ARM(side) + prop_<side>.
    swing_pose(pose, phase, side='r', two_hands=True, gold=False) -> pose copy: arms + bend + prop_<side>.
                 phase 0..1 (loop): 0 ready, 0..0.4 wind-up overhead, 0.4..0.5 down-swing, 0.5 IMPACT (pick
                 tip ~3.0 in front of the feet at y ~1.3 = the top of a kit chest / chest_gold placed 3.0 ahead),
                 0.5..0.62 rebound, back to ready at 1.0. swing_tip(style, pose) -> world xyz of the striking
                 pick tip (sparks / chest placement).
    kevin_bandana(pose, t=0.0) -> items   gold bandana on Kevin's head for any creatures pose (head out/in,
                 chew, head_yaw/pitch, walk, scale). Tails sway gently with t.
    crown_stack_m(style, pose) -> 4x4     CROWN_FIT like HELMET_FIT.
    cape_items(style, pose, t=0.0, flare=1.0) -> items   cape hangs from the shoulders + fur collar +
                 front clasps/chain; sways with t.
    chest_pile(seed=3, center=(0,0,0), radius=7.0, n=120, height=6.0) -> items   MOUNTAIN of open empty
                 chests (gold + wood mixed) on a hidden dark core, cached; ~8 items per chest.
    pile_top(seed=3, center=(0,0,0), radius=7.0, n=120, height=6.0) ->
                 {'milo': (feet_pos, yaw), 'kevin': (pos, yaw), 'loot': [xyz, ...], 'summit': xyz}
                 milo: stand him there (pose pos=feet_pos): he is buried to the waist (hips just under the
                 chests). kevin: turtle pos on a level closed chest lid. loot: points on open chest floors /
                 lids near the top for small junk (bandage, spoon).
    leave_beam(pos, t, seed=0) -> items   blue party-leave teleport (t = s since the leave; gone by ~0.9 s).
    token_pop(pos, t, cam=None, seed=0, behind=1.0) -> items   THE POP (t = s since the pop): gold column
                 (peak 0.1, steady glowing column from 0.8), ground ring burst, sparkles. Pass cam (or call
                 props.set_camera) so the column faces the camera and sits `behind` units behind pos: the token
                 the animator draws at the column keeps its colour in front of it.
Determinism: every random layout uses numpy default_rng([seed, index, salt]) with a fixed number of draws.
Static lists (pile, token solid geometry) are cached; callers get fresh lists (do not mutate item dicts).
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m
import props as P
from props import _B, _place, _xf, _v, _unit, _basis, _clamp, _lerp

# ----------------------------------------------------------------- palette
GOLD, GOLD_HI, GOLD_LO, GOLD_DEEP, GOLD_PALE = P.GOLD, P.GOLD_HI, P.GOLD_LO, P.GOLD_DEEP, P.GOLD_PALE
IVORY = (255, 240, 186)
SOCKET = (92, 42, 6)
WOOD, WOOD_HI, WOOD_LO = P.WOOD, P.WOOD_HI, P.WOOD_LO
IRON, IRON_HI, IRON_LO = (112, 118, 132), (150, 156, 170), (78, 82, 94)
STEEL, STEEL_HI, STEEL_LO = (156, 164, 180), (204, 212, 226), (108, 114, 130)
RUST_WOOD, RUST_WOOD_HI, RUST_WOOD_LO = (124, 72, 42), (150, 92, 56), (88, 50, 30)
RUST, RUST_HI, RUST_LO = (176, 86, 38), (210, 122, 58), (118, 58, 30)
INSIDE = (40, 22, 12)
YEL, YEL_HI, YEL_LO = (255, 200, 24), (255, 226, 96), (222, 156, 8)
HOLO_C = (110, 220, 255)
HOLO_G = (255, 214, 110)
BEAM_BLUE = (70, 160, 255)
BEAM_CORE = (200, 236, 255)
POP_GOLD = (255, 196, 70)
TOK_FIELD = (252, 182, 36)
POP_CORE = (255, 240, 190)

PROP_NAMES = ('token', 'chest_gold', 'chest_wood', 'chest_rusty', 'pickaxe', 'helmet', 'bandana',
              'crown_stack', 'cape')

CH_W, CH_H, CH_D = 1.6, 0.92, 1.05      # kit chest body


def _rng(seed, i, salt):
    return np.random.default_rng([int(seed) & 0xFFFFFFFF, int(i) & 0xFFFFFFFF, int(salt)])


def _ease(x):
    x = _clamp(x)
    return x * x * (3 - 2 * x)


def _bbq(pos, size, img, key, roll=0.0, alpha=1.0):
    """Additive camera-facing billboard."""
    return P._bb(pos, size, img, key, roll=roll, alpha=alpha, blend='add')


# ----------------------------------------------------------------- textures (cached)
_TEX = {}


def _rays_img(n=12, N=256):
    key = ('pt_rays', n, N)
    im = _TEX.get(key)
    if im is None:
        yy, xx = np.mgrid[0:N, 0:N].astype(float)
        u = (xx + 0.5) / N * 2 - 1
        v = (yy + 0.5) / N * 2 - 1
        r = np.sqrt(u * u + v * v)
        a = np.arctan2(v, u)
        ray = np.clip(np.cos(a * n / 2.0) ** 2, 0, 1) ** 6
        ray2 = np.clip(np.cos(a * n / 2.0 + math.pi / 2) ** 2, 0, 1) ** 14 * 0.45
        fall = np.clip(1 - r, 0, 1) ** 1.4 * np.clip((r - 0.12) / 0.2, 0, 1)
        al = np.clip((ray + ray2) * fall, 0, 1)
        rgb = np.dstack([np.full_like(r, 255), np.full_like(r, 226), np.full_like(r, 140)])
        arr = np.dstack([rgb, al * 255]).astype(np.uint8)
        im = Image.fromarray(arr, 'RGBA')
        _TEX[key] = im
    return im


def _soft_img(kind, color):
    return P._radial(kind, tuple(int(c) for c in color))


def _ring_flat(pos, radius, color, alpha, y_up=True):
    """Flat ring decal lying on the ground (additive)."""
    col = tuple(int(c) for c in color)
    M = trans(*pos) @ rot_x(-90) @ scale_m(2 * radius, 2 * radius, 1)
    return {'kind': 'quad', 'size': (1.0, 1.0), 'img': P._radial('ring', col), 'tex_key': ('fx_ring', col),
            'unlit': True, 'cast': False, 'emit': 1.0, 'alpha': float(_clamp(alpha)), 'blend': 'add', 'm': M}


def _disc_flat(pos, radius, color, alpha):
    col = tuple(int(c) for c in color)
    M = trans(*pos) @ rot_x(-90) @ scale_m(2 * radius, 2 * radius, 1)
    return {'kind': 'quad', 'size': (1.0, 1.0), 'img': P._radial('glow', col), 'tex_key': ('fx_glow', col),
            'unlit': True, 'cast': False, 'emit': 1.0, 'alpha': float(_clamp(alpha)), 'blend': 'add', 'm': M}


def _col_quads(base, height, radius, color, alpha, cam=None, behind=0.0, n_cross=3):
    """Vertical light column of `height` from base: one camera-facing upright quad (if a camera is known)
    pushed `behind` away from the camera, else n crossed quads."""
    col = tuple(int(c) for c in color)
    img = P._radial('beam', col)
    b = _v(base)
    cam = cam or P._CAM
    out = []
    if cam:
        d = _v(cam['pos']) - b
        d[1] = 0.0
        n = np.linalg.norm(d)
        d = d / n if n > 1e-6 else _v((0, 0, 1))
        yaw = math.degrees(math.atan2(d[0], d[2]))
        c = b - d * behind
        M = trans(c[0], c[1] + height / 2, c[2]) @ rot_y(yaw) @ scale_m(2 * radius, height, 1)
        mats = [M]
    else:
        mats = [trans(b[0], b[1] + height / 2, b[2]) @ rot_y(180.0 / n_cross * k) @ scale_m(2 * radius, height, 1)
                for k in range(n_cross)]
    for M in mats:
        out.append({'kind': 'quad', 'size': (1.0, 1.0), 'img': img, 'tex_key': ('fx_beam', col), 'unlit': True,
                    'cast': False, 'emit': 1.0, 'alpha': float(_clamp(alpha)), 'blend': 'add', 'm': M})
    return out


def _cam_back(pos, cam, behind):
    cam = cam or P._CAM
    p = _v(pos)
    if not cam or behind == 0:
        return p
    d = _v(cam['pos']) - p
    n = np.linalg.norm(d)
    return p - d / n * behind if n > 1e-6 else p


# =================================================================== TOKEN
TOKEN_R = 0.8
TOKEN_T = 0.34          # field-to-field thickness
_TOK_LOCAL = {}


def _skull(S, z, emit):
    """Cute chunky skull + crossbones relief on the plane z (facing +Z) in builder S."""
    # crossbones (behind the skull)
    for a in (34.0, -34.0):
        S.box((0.86, 0.11, 0.07), (0, -0.07, z + 0.035), IVORY, rot=(0, 0, a), emit=emit)
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        for sgn in (-1, 1):
            ex, ey = sgn * 0.43 * ca, -0.07 + sgn * 0.43 * sa
            nx, ny = -sa, ca
            for k in (-1, 1):
                S.sph(0.068, (ex + nx * k * 0.06, ey + ny * k * 0.06, z + 0.05), IVORY, sc=(1, 1, 0.75),
                      emit=emit)
    # cranium + cheeks + jaw
    S.sph(0.3, (0, 0.06, z + 0.02), IVORY, sc=(1.0, 0.9, 0.42), emit=emit)
    S.box((0.36, 0.17, 0.13), (0, -0.17, z + 0.045), IVORY, emit=emit)
    # eye sockets (big, round, dark) + cute highlights
    for sx in (-1, 1):
        S.sph(0.088, (sx * 0.115, 0.05, z + 0.12), SOCKET, sc=(1.0, 1.12, 0.3), emit=0.0)
        S.sph(0.026, (sx * 0.115 + 0.03, 0.085, z + 0.15), (255, 255, 255), emit=0.0, unlit=True)
    # nose: little upside-down heart-ish pair of dots
    S.box((0.05, 0.05, 0.03), (-0.022, -0.06, z + 0.13), SOCKET, rot=(0, 0, 45), bevel=False, emit=0.0)
    S.box((0.05, 0.05, 0.03), (0.022, -0.06, z + 0.13), SOCKET, rot=(0, 0, 45), bevel=False, emit=0.0)
    # teeth slits
    for x in (-0.09, -0.03, 0.03, 0.09):
        S.box((0.022, 0.09, 0.03), (x, -0.2, z + 0.11), (176, 104, 26), bevel=False, emit=0.0)


def _token_solid_local(emit):
    key = ('solid', round(float(emit), 3))
    if key in _TOK_LOCAL:
        return _TOK_LOCAL[key]
    B = _B(np.eye(4))
    S = B.sub(rot_x(90), emit=emit)            # local Y of S = coin axis = +Z of the token
    R, T = TOKEN_R, TOKEN_T
    # body (edge) + face fields
    S.rcyl(R, T + 0.06, (0, 0, 0), (226, 140, 18), rnd=0.09, seg=40)
    S.cyl(R * 0.8, T + 0.012, (0, 0, 0), TOK_FIELD, seg=36)
    # raised rim ring (both faces): segment boxes
    n = 28
    rm = R * 0.885
    for i in range(n):
        a = 360.0 * i / n
        S.boxm((2 * math.pi * rm / n * 1.12, T + 0.16, R * 0.21), rot_y(-a) @ trans(0, 0, rm),
               GOLD_HI if i % 2 == 0 else (255, 196, 56), bevel=True)
    # milled outer edge notches
    for i in range(36):
        a = 360.0 * (i + 0.5) / 36
        S.boxm((0.035, T + 0.0, 0.02), rot_y(-a) @ trans(0, 0, R + 0.0), (196, 112, 14), bevel=False)
    # bead ring + skull on each face
    for face in (1, -1):
        F = B.sub(rot_y(0 if face > 0 else 180), emit=emit)
        z = T / 2
        for i in range(14):
            a = 2 * math.pi * (i + 0.5) / 14
            F.sph(0.045, (0.55 * math.cos(a), 0.55 * math.sin(a), z), GOLD_HI, sc=(1, 1, 0.7))
        _skull(F, z, emit + 0.12)
    _TOK_LOCAL[key] = B.items
    return B.items


def _flicker(t):
    """Hologram brightness 0..1, pure function of t: steady hum + quick dips."""
    f = 0.86 + 0.07 * math.sin(t * 23.0) + 0.05 * math.sin(t * 57.0 + 1.3)
    ph = (t * 1.37) % 1.0
    if ph < 0.05:
        f *= 0.55 + 0.45 * (ph / 0.05)
    ph2 = (t * 0.61 + 0.4) % 1.0
    if ph2 < 0.03:
        f *= 0.7
    return _clamp(f, 0.0, 1.0)


def _holo_col(c, k):
    g = sum(c) / 3.0 / 255.0
    base = _lerp(HOLO_C, HOLO_G, _clamp(g * 1.15 - 0.25))
    return tuple(int(x * (0.35 + 0.65 * g) * k) for x in base)


def _token(B, t, kw):
    holo = bool(kw.get('holo', False))
    glow_k = float(kw.get('glow', 0.6))
    rays = float(kw.get('rays', 0.0))
    M = B.M
    sc = float(np.linalg.norm(M[:3, 1]))
    c = _xf(M, (0, 0, 0))
    if not holo:
        emit = float(kw.get('emit', 0.22 + 0.2 * _clamp(glow_k)))
        for it in _token_solid_local(emit):
            q = dict(it)
            q['m'] = M @ it['m']
            B.items.append(q)
        if rays > 0.01:
            B.items.append(_bbq(c, 7.0 * sc * (0.75 + 0.25 * rays), _rays_img(), ('pt_rays', 12, 256),
                                roll=t * 22.0, alpha=0.75 * rays))
            B.items.append(_bbq(c, 6.0 * sc * (0.6 + 0.4 * rays), _rays_img(8), ('pt_rays', 8, 256),
                                roll=-t * 13.0 + 11.0, alpha=0.45 * rays))
        if glow_k > 0.01:
            B.items.append(P.glow(c, 1.9 * sc * (0.8 + 0.4 * glow_k), (255, 196, 70), strength=0.55 * glow_k,
                                  blend='add'))
        return
    # ---- hologram: translucent (alpha-blended) cyan-gold coin + additive scan lines and glow
    f = _flicker(t)
    jit = 0.04 if ((t * 1.37) % 1.0) < 0.05 else 0.0
    Mh = M @ trans(jit, 0, 0)
    for it in _token_solid_local(0.0):
        if it['kind'] == 'sphere' and it.get('unlit'):
            continue
        q = dict(it)
        q['m'] = Mh @ it['m']
        g = sum(it['color']) / 765.0
        relief = it['color'] in (IVORY, SOCKET)
        if it['color'] == SOCKET:
            q['color'] = (20, 60, 110)
            q['alpha'] = 0.75 * f
        elif relief:
            q['color'] = (255, 236, 170)
            q['alpha'] = 0.7 * f
        elif it['kind'] in ('rcyl',):
            q['color'] = (60, 170, 230)
            q['alpha'] = 0.22 * f
        elif it['kind'] == 'cyl':
            q['color'] = (110, 210, 250)
            q['alpha'] = 0.26 * f
        else:
            q['color'] = _lerp((120, 230, 255), (255, 226, 140), _clamp(g * 1.4 - 0.6))
            q['alpha'] = 0.55 * f
        q['emit'] = 0.9
        q['cast'] = False
        q['unlit'] = True
        q.pop('blend', None)
        B.items.append(q)
    # scan lines drifting down across both faces
    R = TOKEN_R
    nl = 9
    for face in (1, -1):
        for k in range(nl):
            y = R - ((k + (t * 0.55) % 1.0) / nl) * 2 * R
            w = 2 * math.sqrt(max(0.0, R * R - y * y)) * 0.98
            if w < 0.08:
                continue
            Ml = trans(0, y, face * (TOKEN_T / 2 + 0.11))
            B.items.append({'kind': 'box', 'size': (w, 0.035, 0.01), 'color': (150, 230, 255), 'bevel': False,
                            'blend': 'add', 'alpha': 0.35 * f, 'unlit': True, 'emit': 1.0, 'cast': False,
                            'm': Mh @ Ml})
        # bright sweep band
        ys = R - ((t * 0.8) % 1.4) / 1.2 * 2 * R
        if -R < ys < R:
            w = 2 * math.sqrt(max(0.0, R * R - ys * ys))
            B.items.append({'kind': 'box', 'size': (w, 0.12, 0.01), 'color': (200, 250, 255), 'bevel': False,
                            'blend': 'add', 'alpha': 0.3 * f, 'unlit': True, 'emit': 1.0, 'cast': False,
                            'm': Mh @ trans(0, ys, face * (TOKEN_T / 2 + 0.12))})
    if glow_k > 0.01:
        B.items.append(P.glow(c, 2.0 * sc, (60, 170, 255), strength=0.3 * glow_k * f, blend='add'))
    if rays > 0.01:
        B.items.append(_bbq(c, 6.0 * sc, _rays_img(), ('pt_rays', 12, 256), roll=t * 22.0, alpha=0.4 * rays * f))
    cone = float(kw.get('cone', 0.0))
    if cone > 0.01:
        L = float(kw.get('cone_len', 3.0))
        # projector cone: apex below the coin, opening up to the coin (world-down from the coin centre)
        apex = c - _v((0, L * sc, 0))
        Mc = trans(*(apex + _v((0, L * sc / 2, 0)))) @ rot_x(180)
        B.items.append({'kind': 'cone', 'radius': R * 1.05 * sc, 'height': L * sc, 'segments': 24,
                        'color': (60, 170, 230), 'blend': 'add', 'alpha': 0.07 * cone * f, 'unlit': True,
                        'emit': 1.0, 'cast': False, 'm': Mc})
        B.items.append(P.glow(tuple(apex), 0.45 * sc, (150, 230, 255), strength=0.6 * cone, blend='add'))


# =================================================================== CHESTS
_PAL = {
    'gold': dict(wood=WOOD, wood_hi=WOOD_HI, wood_lo=WOOD_LO, trim=GOLD, trim_hi=GOLD_HI, trim_lo=GOLD_LO,
                 end=(150, 88, 40), emit=P.GOLD_EMIT, lock=GOLD_HI),
    'wood': dict(wood=(170, 108, 58), wood_hi=(196, 134, 78), wood_lo=(122, 74, 38), trim=IRON, trim_hi=IRON_HI,
                 trim_lo=IRON_LO, end=(150, 96, 50), emit=0.0, lock=(170, 176, 188)),
    'rusty': dict(wood=RUST_WOOD, wood_hi=RUST_WOOD_HI, wood_lo=RUST_WOOD_LO, trim=(122, 70, 46),
                  trim_hi=(150, 86, 50), trim_lo=(94, 56, 38), end=(104, 60, 36), emit=0.0, lock=(132, 92, 60)),
}


def _chest_full(B, t, op, pal, empty=True, lid_max=110.0, lid_extra=np.eye(4), segs=4, interior=None):
    """Kit-faithful chest geometry with a palette. Returns the lid frame (arch centre)."""
    W, H, D = CH_W, CH_H, CH_D
    B.box((W, H, D), (0, H / 2, 0), pal['wood'])
    for y in (0.3, 0.62):
        for z in (D / 2 + 0.005, -D / 2 - 0.005):
            B.box((W - 0.1, 0.035, 0.02), (0, y, z), pal['wood_lo'], bevel=False)
    G = B.sub(np.eye(4), emit=pal['emit'])
    for x in (-W / 2 + 0.12, W / 2 - 0.12):
        G.box((0.18, H + 0.02, D + 0.06), (x, H / 2, 0), pal['trim'])
    G.box((W + 0.06, 0.12, D + 0.06), (0, H - 0.04, 0), pal['trim_lo'])
    G.box((W + 0.04, 0.1, D + 0.04), (0, 0.045, 0), pal['trim_lo'])
    for x in (-W / 2, W / 2):
        for z in (-D / 2, D / 2):
            G.box((0.16, H * 0.98, 0.16), (x, H / 2, z), pal['trim_hi'])
    if op > 0.02:
        col = interior if interior is not None else INSIDE
        B.box((W - 0.16, 0.04, D - 0.16), (0, H + 0.005, 0), col, bevel=False,
              emit=(0.9 if interior is not None else 0.0))
        if interior is None:
            # inner wall tops (lighter wood lip) so the hole reads as a hollow box
            B.box((W - 0.1, 0.05, 0.07), (0, H + 0.01, D / 2 - 0.08), pal['wood_hi'], bevel=False)
            B.box((W - 0.1, 0.05, 0.07), (0, H + 0.01, -D / 2 + 0.08), pal['wood_lo'], bevel=False)
    ang = -lid_max * op
    L = B.sub(trans(0, H, -D / 2) @ rot_x(ang) @ lid_extra @ trans(0, 0, D / 2))
    R = D / 2
    LG = L.sub(np.eye(4), emit=pal['emit'])
    for k in range(segs):
        th = math.pi * (k + 0.5) / segs
        n = _v((0, math.sin(th), math.cos(th)))
        x = _v((1, 0, 0))
        z = np.cross(x, n)
        chord = 2 * R * math.sin(math.pi / segs / 2) * 1.08
        L.boxm((W - 0.04, 0.12, chord), _basis(n * (R - 0.06), x, n, z), pal['wood'] if k % 2 == 0 else pal['wood_hi'])
        for bx in (-W / 2 + 0.12, W / 2 - 0.12):
            LG.boxm((0.2, 0.13, chord + 0.01), _basis(n * (R - 0.04) + x * bx, x, n, z), pal['trim'])
        LG.boxm((0.17, 0.14, chord), _basis(n * (R - 0.05) + x * (-W / 2 + 0.02), x, n, z), pal['trim_hi'])
        LG.boxm((0.17, 0.14, chord), _basis(n * (R - 0.05) + x * (W / 2 - 0.02), x, n, z), pal['trim_hi'])
    for sx in (-1, 1):
        x0 = sx * (W / 2 - 0.03)
        for k in range(segs):
            a0 = math.pi * k / segs
            a1 = math.pi * (k + 1) / segs
            p0 = (x0, R * math.sin(a0) * 0.95, R * math.cos(a0) * 0.95)
            p1 = (x0, R * math.sin(a1) * 0.95, R * math.cos(a1) * 0.95)
            L.tri((x0, 0, 0), p0, p1, pal['end'])
    LG.box((W + 0.06, 0.12, 0.14), (0, 0.04, R - 0.02), pal['trim_lo'])
    LG.box((W + 0.06, 0.12, 0.14), (0, 0.04, -R + 0.02), pal['trim_lo'])
    LG.box((0.34, 0.36, 0.08), (0, 0.02, R + 0.04), pal['lock'])
    LG.box((0.08, 0.14, 0.02), (0, -0.02, R + 0.09), (50, 30, 14), bevel=False, emit=0.0)
    if op > 0.02:
        # underside of the lid: dark (no light inside)
        L.box((W - 0.2, 0.03, D - 0.2), (0, 0.02, 0), (64, 36, 20), bevel=False)
    return L


def _chest_gold(B, t, kw):
    op = _clamp(float(kw.get('open', 0.0)))
    empty = bool(kw.get('empty', False))
    g = kw.get('glow', True if not empty else False)
    g = float(g) if not isinstance(g, bool) else (1.0 if g else 0.0)
    if not empty:
        P._chest(B, t, {'open': op, 'glow': g > 0})
    else:
        _chest_full(B, t, op, _PAL['gold'], empty=True)
    if g > 0.01 and op < 0.05:
        c = _xf(B.M, (0, 0.75, 0))
        sc = float(np.linalg.norm(B.M[:3, 1]))
        k = g * (0.85 + 0.15 * math.sin(t * 3.1))
        B.items.append(P.glow(c, 1.7 * sc, (255, 200, 80), strength=0.32 * k, blend='add'))
        B.items.extend(P.sparkle(_xf(B.M, (0.55, 1.3, 0.45)), 0.7 * sc, t + 0.3, (255, 246, 200)))


def _chest_wood(B, t, kw):
    op = _clamp(float(kw.get('open', 0.0)))
    _chest_full(B, t, op, _PAL['wood'], empty=True)


def _chest_rusty(B, t, kw):
    op = _clamp(float(kw.get('open', 0.0)))
    g = _clamp(float(kw.get('glow', 0.0)))
    sh = _clamp(float(kw.get('shake', 0.0)))
    pal = _PAL['rusty']
    # rattle (pure function of t)
    jx = sh * (6.0 * math.sin(t * 47.0) + 3.0 * math.sin(t * 83.0 + 1.0))
    jz = sh * 4.0 * math.sin(t * 61.0 + 2.0)
    hop = sh * 0.04 * abs(math.sin(t * 31.0))
    S = B.sub(trans(0, hop, 0) @ rot_z(jx) @ rot_x(jz) @ rot_y(-4) @ scale_m(0.8))
    # lid: askew (shifted, yawed, rolled), flies further open when popped
    lid_extra = trans(0.07, 0.0, 0.02) @ rot_y(6) @ rot_z(-5 - 4 * op) @ rot_x(-6 * sh * math.sin(t * 53.0))
    interior = None
    if g > 0.01 and op > 0.02:
        interior = _lerp((40, 22, 12), (255, 214, 110), g)
    L = _chest_full(S, t, op, pal, empty=True, lid_max=125.0, lid_extra=lid_extra, interior=interior)
    W, H, D = CH_W, CH_H, CH_D
    # rust patches + dents on the front/sides (darker insets, no emit)
    for (x, y, w, h, col) in ((-0.38, 0.5, 0.36, 0.22, RUST_LO), (0.3, 0.22, 0.28, 0.18, (98, 56, 34)),
                              (0.05, 0.7, 0.18, 0.1, RUST)):
        S.box((w, h, 0.03), (x, y, D / 2 + 0.012), col, rot=(0, 0, 8), bevel=False)
    S.box((0.03, 0.26, 0.34), (W / 2 + 0.012, 0.46, 0.12), RUST_LO, rot=(0, 0, -6), bevel=False)
    S.box((0.03, 0.2, 0.24), (-W / 2 - 0.012, 0.3, -0.18), (98, 56, 34), rot=(0, 0, 10), bevel=False)
    # orange rust blooms on the straps/corners + a mossy grime streak
    for (x, y, z, w, h) in ((-W / 2 + 0.12, 0.62, D / 2 + 0.04, 0.16, 0.14), (W / 2 - 0.12, 0.3, D / 2 + 0.04, 0.14, 0.2),
                            (-W / 2 + 0.12, 0.2, D / 2 + 0.04, 0.12, 0.1), (W / 2 - 0.12, 0.7, D / 2 + 0.04, 0.12, 0.1)):
        S.box((w, h, 0.03), (x, y, z), (214, 112, 42), rot=(0, 0, 15), bevel=False)
    S.box((0.5, 0.08, 0.025), (0.05, 0.1, D / 2 + 0.014), (96, 104, 60), rot=(0, 0, -4), bevel=False)
    S.box((0.08, 0.3, 0.025), (-0.15, 0.25, D / 2 + 0.014), (96, 104, 60), rot=(0, 0, 8), bevel=False)
    # dent: a crumpled corner block
    S.box((0.3, 0.26, 0.3), (W / 2 - 0.12, H - 0.06, D / 2 - 0.1), RUST_WOOD_LO, rot=(18, 12, -14))
    # hinges at the back: one ok, one broken (hanging down)
    S.box((0.22, 0.26, 0.06), (-0.5, H - 0.06, -D / 2 - 0.04), RUST_LO)
    S.box((0.22, 0.26, 0.06), (0.52, H - 0.3, -D / 2 - 0.06), RUST, rot=(0, 0, 38))
    S.sph(0.05, (0.44, H - 0.2, -D / 2 - 0.09), RUST_LO)
    # loose plank on the lid + a cobweb-grey dust smudge
    L.box((0.5, 0.05, 0.16), (-0.35, D / 2 + 0.02, 0.05), RUST_WOOD_LO, rot=(12, 0, 4), bevel=False)
    # light leaking
    if g > 0.01:
        sc = float(np.linalg.norm(B.M[:3, 1]))
        if op < 0.1:
            # seam glow band under the lid
            S.box((W - 0.06, 0.05, D - 0.04), (0, H + 0.01, 0), (255, 220, 120), bevel=False, emit=1.0 * g,
                  unlit=True)
            S.box((W - 0.3, 0.07, 0.04), (0.04, H + 0.05, D / 2 + 0.06), (255, 236, 150), bevel=False,
                  emit=1.0, unlit=True, alpha=_clamp(g * 1.5))
            for k, x in enumerate((-0.45, 0.0, 0.45)):
                S.items.append(P.glow(_xf(S.M, (x, H + 0.02, D / 2 + 0.06)), 0.6 * sc * (0.6 + 0.6 * g),
                                      (255, 200, 80), strength=0.6 * g, blend='add'))
        c = _xf(S.M, (0, H + 0.25, 0))
        S.items.append(P.glow(c, (1.3 + 1.4 * op) * sc, (255, 196, 70), strength=0.5 * g, blend='add'))


# =================================================================== PICKAXE
def _pickaxe(B, t, kw):
    gold = bool(kw.get('gold', False))
    if gold:
        st, st_hi, st_lo, e = GOLD_HI, GOLD_PALE, GOLD, 0.25
        wd, wd_lo, grip = GOLD, GOLD_LO, GOLD_DEEP
    else:
        st, st_hi, st_lo, e = STEEL, STEEL_HI, STEEL_LO, 0.0
        wd, wd_lo, grip = (176, 112, 58), (132, 80, 40), (92, 54, 34)
    G = B.sub(np.eye(4), emit=e if gold else None)
    # handle: -1.62 .. 1.45
    G.cyl(0.125, 3.0, (0, -0.1, 0), wd, seg=12)
    for y in (-0.45, 0.35, 1.0):
        G.cyl(0.13, 0.05, (0, y, 0), wd_lo, seg=12)                      # grain bands
    G.cyl(0.15, 0.62, (0, -1.2, 0), grip, seg=12)                        # leather grip
    for y in (-1.42, -1.2, -0.98):
        G.cyl(0.16, 0.05, (0, y, 0), _lerp(grip, (0, 0, 0), 0.3), seg=12)
    G.cyl(0.18, 0.14, (0, -1.6, 0), wd_lo, seg=12)                       # knob
    # head
    hy = 1.5
    S = B.sub(trans(0, hy, 0), emit=e if gold else None)
    S.box((0.36, 0.44, 0.46), (0, 0, 0), st)                             # eye block
    S.box((0.42, 0.12, 0.5), (0, -0.2, 0), st_lo)                        # collar
    S.box((0.2, 0.06, 0.2), (0, 0.24, 0), wd_lo, bevel=False)            # wedge (handle end)
    for sz in (1, -1):
        A = S.sub(trans(0, 0, sz * 0.2) @ rot_x(sz * 10))
        A.box((0.3, 0.3, 0.55), (0, 0, sz * 0.3), st)
        A.box((0.31, 0.08, 0.5), (0, 0.13, sz * 0.3), st_hi, bevel=False)
        Bq = A.sub(trans(0, 0, sz * 0.55) @ rot_x(sz * 12))
        Bq.box((0.22, 0.22, 0.42), (0, 0, sz * 0.2), st)
        Bq.box((0.23, 0.06, 0.4), (0, 0.095, sz * 0.2), st_hi, bevel=False)
        Cq = Bq.sub(trans(0, 0, sz * 0.4) @ rot_x(sz * 14))
        Cq.box((0.14, 0.14, 0.3), (0, 0, sz * 0.12), st_hi)
        Cq.box((0.07, 0.07, 0.14), (0, -0.01, sz * 0.3), (236, 240, 248) if not gold else GOLD_PALE)


def _pick_tip_local(sz=1):
    """Local xyz of a pick tip (sz=+1 front pick toward +Z)."""
    M = (trans(0, 1.5, 0) @ trans(0, 0, sz * 0.2) @ rot_x(sz * 10) @ trans(0, 0, sz * 0.55) @ rot_x(sz * 12)
         @ trans(0, 0, sz * 0.4) @ rot_x(sz * 14) @ trans(0, -0.01, sz * 0.36))
    return M[:3, 3]


# =================================================================== HELMET
HELMET_RIM_Y = 0.42      # rim height in head space (head centre = 0, head top 0.6, eyes ~0.05-0.25)
HELMET_R = 0.98


def _helmet(B, t, kw):
    lamp = _clamp(float(kw.get('lamp', 0.6)))
    R = HELMET_R
    G = B.sub(np.eye(4))
    G.rcyl(R, 0.92, (0, 0.36, 0), YEL, rnd=0.42, seg=28)                 # dome
    G.rcyl(R * 0.72, 0.4, (0, 0.72, 0), YEL_HI, rnd=0.18, seg=24)        # crown highlight
    G.box((0.28, 0.14, 2 * R * 0.9), (0, 0.84, -0.02), YEL_LO, bevel=True)   # top ridge
    G.box((0.24, 0.6, 0.16), (0, 0.55, R - 0.04), YEL_LO, rot=(0, -40, 0))   # ridge front fall
    G.box((0.24, 0.6, 0.16), (0, 0.55, -R + 0.04), YEL_LO, rot=(0, 40, 0))
    G.cyl(R + 0.05, 0.16, (0, 0.08, 0), YEL_LO, seg=28)                  # rim band
    # front peak (brim)
    G.box((1.3, 0.08, 0.42), (0, 0.05, R - 0.02), YEL_LO, rot=(0, -8, 0))
    G.box((1.0, 0.08, 0.24), (0, 0.05, R + 0.26), YEL, rot=(0, -10, 0))
    # lamp: bracket + housing + lens
    G.box((0.42, 0.34, 0.14), (0, 0.42, R - 0.02), (70, 74, 86))
    L = B.sub(trans(0, 0.44, R + 0.1) @ rot_x(90))
    L.cyl(0.24, 0.2, (0, 0, 0), (84, 88, 100), seg=20)
    L.cyl(0.27, 0.06, (0, 0.09, 0), (120, 126, 140), seg=20)
    L.cyl(0.18, 0.05, (0, 0.12, 0), _lerp((200, 200, 180), (255, 250, 210), lamp), seg=20, emit=0.3 + 0.7 * lamp)
    # strap rivets on the sides
    for sx in (-1, 1):
        G.sph(0.06, (sx * (R + 0.04), 0.16, 0.1), YEL_HI)
    if lamp > 0.02:
        sc = float(np.linalg.norm(B.M[:3, 1]))
        lc = _xf(B.M, (0, 0.44, R + 0.24))
        B.items.append(P.glow(lc, 0.42 * sc * (0.6 + 0.6 * lamp), (255, 246, 200), strength=0.8 * lamp,
                              blend='add'))
    if lamp > 0.02 and kw.get('beam', False):
        # soft forward beam (short cone of light)
        fwd = _unit(B.M[:3, 2])
        Mc = _frame(lc + fwd * 1.1 * sc, -fwd)
        B.items.append({'kind': 'cone', 'radius': 0.55 * sc, 'height': 2.2 * sc, 'segments': 18,
                        'color': (255, 240, 190), 'blend': 'add', 'alpha': 0.14 * lamp, 'unlit': True,
                        'emit': 1.0, 'cast': False, 'm': Mc})


def _frame(p, ydir):
    return P._frame_y(p, ydir)


def _hair_top(style):
    import avatar as A
    st = A._style(style)
    return A._hair_top_local(st, False)


def _fit_table(base_sink_fn, styles):
    out = {}
    for s in styles:
        try:
            out[s] = base_sink_fn(s)
        except Exception:
            pass
    return out


_FIT_STYLES = ('milo', 'carry1', 'stu6', 'stu10', 'blondie', 'stu1', 'stu5', 'stu8', 'vince', 'kevin', 'carry2')


def _helmet_fit(style):
    import avatar as A
    ht = _hair_top(style) + A.HEAD_TOP_GAP
    return (round(float(ht - HELMET_RIM_Y), 3), 1.0)


HELMET_FIT = _fit_table(_helmet_fit, _FIT_STYLES)
# hand tuning on top of the computed values (sink, scale)
HELMET_FIT.update({})


def helmet_m(style, pose):
    """4x4 for prop('helmet', m=helmet_m(style, pose)): rim just above the brows, dome over the hair."""
    key = style if isinstance(style, str) else (style or {}).get('name')
    sink, sc = HELMET_FIT.get(key) or _helmet_fit(style)
    return P.on_head(style, pose, sink) @ scale_m(sc)


# =================================================================== CROWN STACK
CROWN_R = 0.78
CROWN_H = 0.62


def _crown(B, r=CROWN_R, h=CROWN_H, gems=((230, 40, 60), (60, 120, 255), (40, 200, 120)), emit=0.22, seed=0):
    G = B.sub(np.eye(4), emit=emit)
    n = 14
    for i in range(n):
        a = 360.0 * i / n
        G.boxm((2 * math.pi * r / n * 1.14, h * 0.5, 0.12), rot_y(-a + 90) @ trans(0, h * 0.25, r),
               GOLD if i % 2 else GOLD_HI, bevel=False)
    G.cyl(r + 0.05, 0.1, (0, 0.05, 0), GOLD_LO, seg=24)                    # base band
    G.cyl(r + 0.04, 0.07, (0, h * 0.5, 0), GOLD_LO, seg=24)                # top band
    k = 6
    for i in range(k):
        a = 2 * math.pi * i / k + 0.26
        Ml = rot_y(-math.degrees(a) + 90) @ trans(0, h * 0.5 + 0.12, r - 0.01) @ rot_z(45)
        G.boxm((0.32, 0.32, 0.1), Ml, GOLD_HI, bevel=True)
        G.sph(0.075, (r * math.cos(a), h * 0.5 + 0.38, r * math.sin(a)), GOLD_PALE)
        gem = gems[i % len(gems)]
        G.sph(0.08, ((r + 0.06) * math.cos(a + math.pi / k), h * 0.25, (r + 0.06) * math.sin(a + math.pi / k)),
              gem, sc=(1, 1, 1), emit=0.35)
    G.cyl(r * 0.94, 0.04, (0, 0.06, 0), (176, 30, 50), seg=20, emit=0.0)


def _crown_stack(B, t, kw):
    n = max(1, min(6, int(kw.get('n', 4))))
    w = float(kw.get('wobble', t))
    amp = float(kw.get('amp', 1.0))
    M = np.eye(4)
    for i in range(n):
        s = 1.0 - 0.075 * i
        # each level leans a bit more, phase-lagged (teeters), pure function of w
        lean_x = amp * (2.5 + 2.0 * i) * math.sin(w * 2.3 - i * 0.55) + (5.0 if i % 2 else -4.0) * (i > 0)
        lean_z = amp * (1.5 + 1.4 * i) * math.sin(w * 1.7 + 0.8 - i * 0.6)
        twist = 17.0 * i + amp * 4.0 * math.sin(w * 1.1 + i)
        shift = (0.06 if i % 2 else -0.06) * (i > 0)
        Mr = M @ trans(shift, 0, 0) @ rot_z(lean_x) @ rot_x(lean_z) @ rot_y(twist)
        _crown(B.sub(Mr @ scale_m(s)), seed=i,
               gems=[((230, 40, 60), (60, 120, 255), (40, 200, 120)), ((60, 200, 255), (240, 60, 200)),
                     ((40, 200, 120), (255, 120, 40))][i % 3])
        # next crown sits down inside this one's points
        M = Mr @ trans(0, CROWN_H * 0.92 * s, 0)


def _crown_fit(style):
    import avatar as A
    ht = _hair_top(style) + A.HEAD_TOP_GAP
    return (round(float(ht - 0.62), 3), 1.0)        # band bottom at head y ~0.62 (over the hair cap)


CROWN_FIT = _fit_table(_crown_fit, _FIT_STYLES)


def crown_stack_m(style, pose):
    key = style if isinstance(style, str) else (style or {}).get('name')
    sink, sc = CROWN_FIT.get(key) or _crown_fit(style)
    return P.on_head(style, pose, sink) @ scale_m(sc)


# =================================================================== BANDANA (Kevin)
def _bandana(B, t, kw):
    """In Kevin's head-centre frame (creatures._head_frame Hc). Upper head box: centre y 0.13, 0.94 x 0.54
    x 0.84 -> top at y 0.40, face at z 0.42, eyes at y 0.13 (top 0.22)."""
    sway = float(kw.get('sway', t))
    G = B.sub(np.eye(4), emit=0.2)
    top = 0.40
    # cap over the top of the head: soft cloth dome
    G.box((0.98, 0.08, 0.88), (0, top + 0.02, -0.01), GOLD)
    G.sph(0.5, (0, top + 0.05, -0.03), GOLD_HI, sc=(0.98, 0.26, 0.86))
    # band around the forehead (front strip sits above the eyes)
    G.box((1.02, 0.15, 0.06), (0, top - 0.06, 0.435), GOLD_LO)
    G.box((0.06, 0.15, 0.88), (0.5, top - 0.06, -0.01), GOLD_LO)
    G.box((0.06, 0.15, 0.88), (-0.5, top - 0.06, -0.01), GOLD_LO)
    G.box((1.02, 0.15, 0.06), (0, top - 0.06, -0.445), GOLD_LO)
    # knot on the side-back (his right, +X) + two tails swaying down the side
    kx, ky, kz = 0.53, top - 0.02, -0.24
    G.sph(0.11, (kx, ky, kz), GOLD_HI, sc=(0.8, 1.0, 1.2))
    for i, (ang, ln) in enumerate(((18.0, 0.46), (-12.0, 0.38))):
        sw = 9.0 * math.sin(sway * 2.6 + i * 1.3)
        T = G.sub(trans(kx + 0.04, ky - 0.04, kz - 0.06 + 0.12 * i) @ rot_x(-20 + 30 * i + sw)
                  @ rot_z(ang * 0.5 + 0.5 * sw))
        T.box((0.04, ln, 0.15), (0, -ln / 2, 0), GOLD)
        T.box((0.05, 0.06, 0.17), (0, -ln + 0.02, 0), GOLD_LO, bevel=False)
    # little white skull dot on the front (above the band)
    S = B.sub(trans(0.0, top - 0.06, 0.47))
    S.cyl(0.1, 0.03, (0, 0.01, 0), (255, 252, 240), rot=(0, 90, 0), seg=16, unlit=True)
    S.box((0.11, 0.06, 0.03), (0, -0.075, 0), (255, 252, 240), bevel=False, unlit=True)
    for sx in (-1, 1):
        S.box((0.04, 0.04, 0.02), (sx * 0.038, 0.01, 0.02), (30, 20, 16), bevel=False, unlit=True)


def kevin_bandana(pose=None, t=0.0):
    """Gold bandana items on Kevin's head for any creatures.turtle_items pose."""
    import creatures as C
    p = C._norm(pose)
    _, Hc, _ = C._head_frame(p, C._root(p))
    B = _B(np.asarray(Hc, float))
    _bandana(B, float(t), {})
    return B.items


# =================================================================== CAPE
def _cape(B, t, kw):
    """In an avatar back frame (origin = centre of the torso back surface, +Y up spine, +Z INTO the body,
    +X = the 'r' side), body units."""
    sway = float(kw.get('sway', t))
    fl = float(kw.get('flare', 1.0))
    rows, cols = 4, 4
    top_y, bot_y = 1.0, -2.55
    pts = []
    for i in range(rows + 1):
        u = i / rows
        y = top_y + (bot_y - top_y) * u
        hw = 1.12 + 0.62 * fl * u ** 1.2
        zb = -0.08 - (0.55 * fl) * u ** 1.4                 # flares away from the back
        sw = (0.12 * math.sin(sway * 1.7) + 0.05 * math.sin(sway * 2.9 + 1.0)) * u ** 1.5
        row = []
        for j in range(cols + 1):
            v = j / cols
            x = -hw + 2 * hw * v
            # gentle folds: alternate in/out
            fold = 0.07 * math.cos(v * math.pi * cols) * u
            zz = zb + fold - 0.12 * abs(2 * v - 1) * u - 0.06 * math.sin(sway * 2.2 + v * 3.0) * u ** 2
            row.append(_v((x + sw, y, zz)))
        pts.append(row)
    for i in range(rows):
        for j in range(cols):
            a, b, c = pts[i][j], pts[i][j + 1], pts[i + 1][j]
            d = pts[i + 1][j + 1]
            cen = (a + b + c + d) / 4
            X = ((b - a) + (d - c)) / 2
            Y = ((a - c) + (b - d)) / 2
            w = np.linalg.norm(X) * 1.06
            h = np.linalg.norm(Y) * 1.08
            Xn = _unit(X)
            Yn = _unit(Y - Xn * np.dot(Y, Xn))
            Zn = np.cross(Xn, Yn)                        # points toward -Z (away from the back)
            col_out = GOLD if (i + j) % 2 == 0 else (250, 180, 34)
            B.boxm((w, h, 0.07), _basis(cen - Zn * 0.03, Xn, Yn, Zn), col_out, bevel=False, emit=0.18)
            B.boxm((w * 0.99, h * 0.99, 0.05), _basis(cen + Zn * 0.03, Xn, Yn, Zn), (196, 34, 52), bevel=False)
    # bottom hem trim
    for j in range(cols):
        a, b = pts[rows][j], pts[rows][j + 1]
        cen = (a + b) / 2
        X = _unit(b - a)
        Z = _unit(np.cross(X, _v((0, 1, 0))))
        B.boxm((np.linalg.norm(b - a) * 1.08, 0.16, 0.14), _basis(cen, X, _v((0, 1, 0)), -Z if Z[2] > 0 else Z),
               GOLD_HI, bevel=True, emit=0.2)
    # fluffy ermine collar across the shoulders (rises behind the neck: visible from the front)
    for k in range(9):
        x = -1.15 + 2.3 * k / 8
        y = 1.12 + 0.18 * (1 - abs(x) / 1.15)
        B.sph(0.21, (x, y - 0.05, -0.12 + 0.08 * (1 - abs(x) / 1.15)), (252, 250, 246))
        if k % 3 == 1:
            B.box((0.06, 0.12, 0.04), (x + 0.05, y - 0.02, -0.31), (30, 28, 34), bevel=False)
    # standing gold collar behind the neck
    B.box((1.5, 0.75, 0.1), (0, 1.55, -0.18), GOLD_HI, rot=(0, 18, 0), emit=0.2)
    B.box((1.2, 0.5, 0.06), (0, 1.55, -0.13), (196, 34, 52), rot=(0, 18, 0))
    # front clasps + chain across the chest (front surface at z = +1.0 in this frame)
    for sx in (-1, 1):
        B.cyl(0.16, 0.08, (sx * 0.78, 0.82, 1.04), GOLD_HI, rot=(0, 90, 0), seg=16, emit=0.25)
        B.sph(0.07, (sx * 0.78, 0.82, 1.09), (230, 40, 60), emit=0.3)
        B.box((0.3, 0.5, 0.12), (sx * 0.95, 0.95, 0.85), GOLD, rot=(0, 0, 0), emit=0.2)   # strap over the shoulder top
    for k in range(7):
        x = -0.66 + 1.32 * k / 6
        y = 0.82 - 0.14 * math.sin(math.pi * k / 6)
        B.box((0.2, 0.08, 0.06), (x, y, 1.05), GOLD_HI if k % 2 else GOLD, rot=(0, 0, 0), emit=0.2)


def cape_items(style, pose=None, t=0.0, flare=1.0):
    import avatar as A
    st, p = A._resolve(style, pose)
    Mb = A.back_matrix(style, pose) @ scale_m(p['_s'])
    B = _B(Mb)
    _cape(B, float(t), {'flare': flare})
    return B.items


# =================================================================== HELD PICKAXE (carry + swing)
def _hand_spec(pose, side, elev, roll=0.0, grip=-1.0, toward_x=0.0, gold=False, scale=1.0, name='pickaxe',
               splay=0.0):
    """Prop spec so the pickaxe handle points along body-frame elevation `elev` (deg: 0 = forward, 90 = up,
    180 = backward) in the body's YZ plane, rolled `roll` deg about the handle, held at local y=grip,
    shifted toward body x by toward_x (body units)."""
    import avatar as A
    q = dict(pose)
    for k in ('pos', 'yaw', 'pitch', 'roll', 'scale', 'prop_r', 'prop_l', 'ground', 'pivot', 'lift'):
        q.pop(k, None)
    H = A.hand_matrix({}, q, side)
    e = math.radians(elev)
    sg = 1.0 if side == 'r' else -1.0
    sp = math.radians(splay) * sg
    Y = _unit(_v((math.sin(sp), math.sin(e) * math.cos(sp), math.cos(e) * math.cos(sp))))
    X = _unit(np.cross(Y, _v((0.0, -math.cos(e), math.sin(e)))))
    if X[0] < 0:
        X = -X
    Z = np.cross(X, Y)
    Rd = np.column_stack([X, Y, Z])
    Rr = Rd @ rot_y(roll)[:3, :3]                      # roll the head about the handle
    rel = H[:3, :3].T @ Rr
    rot = P.euler_of(rel)
    Rm = mat_trs((0, 0, 0), rot)[:3, :3]
    off = -Rm @ _v((0.0, grip * scale, 0.0)) + H[:3, :3].T @ _v((toward_x, 0.0, 0.0))
    return {'name': name, 'rot': tuple(float(a) for a in rot), 'offset': tuple(float(o) for o in off),
            'scale': float(scale), 'gold': bool(gold)}


CARRY = {'arm': (55.0, -20.0), 'elev': 128.0, 'roll': 90.0, 'grip': -1.45, 'toward_x': -0.3, 'splay': 35.0}


def CARRY_ARM(side='r'):
    return CARRY['arm']


def held_pickaxe(side='r', gold=False, scale=1.0):
    """pose['prop_'+side] spec for the over-the-shoulder carry. The arm MUST be at CARRY_ARM (see carry_pose)."""
    pose = {'arm_' + side: CARRY['arm']}
    sgn = 1.0 if side == 'r' else -1.0
    return _hand_spec(pose, side, CARRY['elev'], roll=sgn * CARRY['roll'], grip=CARRY['grip'],
                      toward_x=sgn * CARRY['toward_x'], splay=CARRY['splay'], gold=gold, scale=scale)


def carry_pose(pose=None, side='r', gold=False, scale=1.0):
    q = dict(pose or {})
    q['arm_' + side] = CARRY['arm']
    q['prop_' + side] = held_pickaxe(side, gold, scale)
    return q


# swing keyframes: phase -> (arm fwd, arm side inward, handle elevation, bend)
_SWING_KEYS = [
    (0.00, 62.0, 30.0, 28.0, 6.0),
    (0.40, 192.0, 6.0, 150.0, -8.0),
    (0.50, 66.0, 32.0, 0.0, 20.0),
    (0.62, 76.0, 30.0, 18.0, 15.0),
    (1.00, 62.0, 30.0, 28.0, 6.0),
]


def _swing_state(phase):
    ph = float(phase) % 1.0
    for a, b in zip(_SWING_KEYS[:-1], _SWING_KEYS[1:]):
        if a[0] <= ph <= b[0]:
            u = (ph - a[0]) / (b[0] - a[0])
            if a[0] == 0.0:
                k = _ease(u)                      # wind-up: ease in/out
            elif a[0] == 0.40:
                k = u ** 2.2                      # down-swing accelerates into the hit
            elif a[0] == 0.50:
                k = 1 - (1 - u) ** 2              # rebound pops up
            else:
                k = _ease(u)                      # settle back to ready
            return tuple(a[i] + (b[i] - a[i]) * k for i in range(1, 5))
    return _SWING_KEYS[0][1:]


def swing_pose(pose=None, phase=0.0, side='r', two_hands=True, gold=False, scale=1.0):
    """Pose copy with arms + bend + the pickaxe for swing phase 0..1 (impact at 0.5)."""
    fwd, inward, elev, bend = _swing_state(phase)
    q = dict(pose or {})
    q['bend'] = float(q.get('bend', 0.0)) + bend
    other = 'l' if side == 'r' else 'r'
    q['arm_' + side] = (fwd, -inward)
    if two_hands:
        q['arm_' + other] = (fwd, -inward)
    sgn = 1.0 if side == 'r' else -1.0
    tx = -sgn * min(0.42, max(0.0, (inward - 10.0) / 22.0 * 0.42)) if two_hands else 0.0
    q['prop_' + side] = _hand_spec(q, side, elev, roll=0.0, grip=-1.05, toward_x=tx, gold=gold, scale=scale)
    q['prop_' + other] = None if two_hands else q.get('prop_' + other)
    return q


def swing_tip(style, pose, side='r'):
    """World xyz of the front (striking) pick tip for a pose made by swing_pose/carry_pose."""
    import avatar as A
    spec = dict(pose.get('prop_' + side) or {})
    H = A.hand_matrix(style, pose, side)
    M = H @ trans(*spec.get('offset', (0, 0, 0))) @ mat_trs((0, 0, 0), spec.get('rot', (0, 90, 0)))
    M = M @ scale_m(float(spec.get('scale', 1.0)) * A._resolve(style, pose)[1]['_s'])
    return tuple(_xf(M, _pick_tip_local(1)))


# =================================================================== CHEST PILE
def _chest_lod(B, op, kind, lid_ang=None):
    """Cheap chest (8 instanced boxes): body, 2 end bands, dark inside, lid, 2 lid bands, lock."""
    pal = _PAL['gold' if kind == 'gold' else 'wood']
    W, H, D = CH_W, CH_H, CH_D
    e = pal['emit'] + (0.08 if kind == 'gold' else 0.0)
    B.box((W, H, D), (0, H / 2, 0), pal['wood'])
    for sx in (-1, 1):
        B.box((0.26, H + 0.02, D + 0.07), (sx * (W / 2 - 0.1), H / 2, 0), pal['trim'], emit=e)
    if op > 0.02:
        B.box((W - 0.16, 0.03, D - 0.16), (0, H + 0.02, 0), INSIDE, bevel=False)
    ang = -(lid_ang if lid_ang is not None else 105.0 * op)
    L = B.sub(trans(0, H, -D / 2) @ rot_x(ang))
    L.box((W, 0.34, D), (0, 0.17, D / 2), pal['wood_hi'])
    for sx in (-1, 1):
        L.box((0.28, 0.38, D + 0.06), (sx * (W / 2 - 0.1), 0.18, D / 2), pal['trim_hi'], emit=e)
    L.box((0.32, 0.32, 0.07), (0, 0.1, D + 0.03), pal['lock'], emit=e)


def _pile_h(x, z, R, Rz, H):
    q = (x / R) ** 2 + (z / Rz) ** 2
    if q >= 1.0:
        return 0.0
    return H * (1.0 - q) ** 1.2


def _pile_n(x, z, R, Rz, H):
    e = 0.05
    hx = (_pile_h(x + e, z, R, Rz, H) - _pile_h(x - e, z, R, Rz, H)) / (2 * e)
    hz = (_pile_h(x, z + e, R, Rz, H) - _pile_h(x, z - e, R, Rz, H)) / (2 * e)
    return _unit(_v((-hx, 1.0, -hz)))


_PILE = {}


def _pile_layout(seed, center, radius, n, height):
    key = (int(seed), tuple(round(float(c), 4) for c in center), round(float(radius), 4), int(n),
           round(float(height), 4))
    if key in _PILE:
        return _PILE[key]
    c = _v(center)
    R = float(radius)
    Rz = R * 0.78
    H = float(height)
    # stand points (pile space)
    milo_xz = _v((0.9, 0.9)) * (R / 7.0)
    kev_xz = _v((-2.1, 1.9)) * (R / 7.0)
    milo_y = _pile_h(milo_xz[0], milo_xz[1], R, Rz, H)
    kev_ground = _pile_h(kev_xz[0], kev_xz[1], R, Rz, H)
    items = []
    # hidden core (reads as deep shadow between chests)
    core = (58, 34, 20)
    items.append({'kind': 'sphere', 'radius': 1.0, 'color': core, 'cast': True,
                  'm': trans(c[0], c[1] - 0.1 * H, c[2]) @ scale_m(R * 0.86, H * 0.98, Rz * 0.86)})
    items.append({'kind': 'sphere', 'radius': 1.0, 'color': (74, 44, 24),
                  'm': trans(c[0], c[1], c[2]) @ scale_m(R * 0.98, H * 0.42, Rz * 0.98)})
    ga = math.pi * (3 - math.sqrt(5))
    loot = []
    placed = []
    for i in range(int(n)):
        r = _rng(seed, i, 9173).random(12)
        s = math.sqrt((i + 0.35 + 0.3 * r[0]) / n) * 0.97
        a = ga * i + (r[1] - 0.5) * 0.5
        x, z = R * s * math.cos(a), Rz * s * math.sin(a)
        # keep the Milo hole and Kevin's seat clear (push out radially, deterministic)
        for (sx, sz), rad in ((milo_xz, 1.25), (kev_xz, 1.5)):
            d = _v((x - sx, z - sz))
            dn = np.linalg.norm(d)
            if dn < rad:
                d = d / dn if dn > 1e-6 else _v((1.0, 0.0))
                x, z = sx + d[0] * rad, sz + d[1] * rad
        y = _pile_h(x, z, R, Rz, H)
        nrm = _pile_n(x, z, R, Rz, H)
        up = _unit(nrm * 0.65 + _v((0, 1, 0)) * 0.35 + _v((r[2] - 0.5, 0, r[3] - 0.5)) * 0.5)
        yaw = 360.0 * r[4]
        kind = 'gold' if r[5] < 0.72 else 'wood'
        op = 0.55 + 0.45 * r[6]
        sc = 0.95 + 0.35 * r[7]
        lid = 60.0 + 70.0 * r[8]
        sink = 0.32 + 0.22 * r[9]
        p = c + _v((x, y, z)) - nrm * sink * sc
        F = _frame(p, up) @ rot_y(yaw) @ scale_m(sc)
        B = _B(F)
        _chest_lod(B, op, kind, lid_ang=lid)
        items.extend(B.items)
        placed.append((x, z, F))
        if r[10] < 0.5 and y > H * 0.55:
            loot.append(tuple(_xf(F, (0.0, CH_H + 0.05, 0.0))))
    # Milo's waist ring: chests leaning in around his hips (in front + sides)
    for k in range(5):
        r = _rng(seed, 1000 + k, 9173).random(6)
        a = math.radians(-20 + 50 * k + 10 * (r[0] - 0.5))         # front arc (toward +Z) and sides
        d = 1.25 + 0.15 * r[1]
        x, z = milo_xz[0] + math.sin(a) * d * (1 if k % 2 else -1), milo_xz[1] + math.cos(a) * d
        y = _pile_h(x, z, R, Rz, H)
        to_m = _unit(_v((milo_xz[0] - x, 0.0, milo_xz[1] - z)))
        up = _unit(_v((0, 1, 0)) - to_m * 0.45 + _v((r[2] - 0.5, 0, r[3] - 0.5)) * 0.3)
        p = c + _v((x, y - 0.35, z))
        F = _frame(p, up) @ rot_y(math.degrees(math.atan2(to_m[0], to_m[2])) + 180 + 30 * (r[4] - 0.5)) @ scale_m(1.05)
        B = _B(F)
        _chest_lod(B, 0.8, 'gold' if k % 2 == 0 else 'wood', lid_ang=70 + 40 * r[5])
        items.extend(B.items)
    # two chests leaning against the front of Kevin's seat (hide its sunk front face)
    for k in range(2):
        r = _rng(seed, 2000 + k, 9173).random(4)
        x, z = kev_xz[0] + (k - 0.5) * 1.5, kev_xz[1] + 1.9
        y = _pile_h(x, z, R, Rz, H)
        F = _frame(c + _v((x, y - 0.3, z)), _unit(_v((r[0] - 0.5, 1.0, 0.5)))) @ rot_y(160 + 50 * r[1]) @ scale_m(1.05)
        B = _B(F)
        _chest_lod(B, 0.7, 'gold' if k == 0 else 'wood', lid_ang=75 + 30 * r[2])
        items.extend(B.items)
    # Kevin's seat: a closed level wooden chest, long side along Z (he faces +Z)
    seat_sc = 1.45
    sp = c + _v((kev_xz[0], kev_ground - 0.75 * seat_sc, kev_xz[1]))
    Fs = trans(*sp) @ rot_y(90) @ scale_m(seat_sc)
    B = _B(Fs)
    _chest_lod(B, 0.0, 'gold', lid_ang=0.0)
    items.extend(B.items)
    seat_top = sp[1] + (CH_H + 0.36) * seat_sc
    info = {'milo': (tuple(c + _v((milo_xz[0], milo_y - 2.25, milo_xz[1]))), 0.0),
            'kevin': ((float(sp[0]), float(seat_top), float(sp[2])), 0.0),
            'loot': loot[:8],
            'summit': tuple(c + _v((0.0, H, 0.0)))}
    _PILE[key] = (items, info)
    return _PILE[key]


def chest_pile(seed=3, center=(0.0, 0.0, 0.0), radius=7.0, n=120, height=6.0):
    """A MOUNTAIN of opened empty chests (~2R wide x height tall). Cached; returns a fresh list."""
    return list(_pile_layout(seed, center, radius, n, height)[0])


def pile_top(seed=3, center=(0.0, 0.0, 0.0), radius=7.0, n=120, height=6.0):
    """Stand points of chest_pile with the same args: {'milo': (feet xyz, yaw), 'kevin': (xyz, yaw),
    'loot': [xyz...], 'summit': xyz}."""
    info = _pile_layout(seed, center, radius, n, height)[1]
    return {'milo': info['milo'], 'kevin': info['kevin'], 'loot': list(info['loot']), 'summit': info['summit']}


# =================================================================== FX: leave beam + token pop
def leave_beam(pos, t, seed=0, height=16.0):
    """Party-leave teleport at feet pos. t = seconds since the leave."""
    t = float(t)
    if t < 0 or t > 0.95:
        return []
    p = _v(pos)
    out = []
    grow = _ease(t / 0.08)
    if t < 0.2:
        rad = 1.5 * grow
        a = 0.85 * grow
    else:
        u = _clamp((t - 0.2) / 0.5)
        rad = 1.5 * (1 - u) + 0.12 * u
        a = 0.85 * (1 - u ** 1.6)
    if a > 0.01:
        out.extend(_col_quads(p, height, rad * 2.0, BEAM_BLUE, a * 0.85, n_cross=3))
        out.extend(_col_quads(p, height, rad * 0.7, BEAM_CORE, a, n_cross=3))
    # flash on the body
    if t < 0.3:
        k = math.sin(math.pi * _clamp(t / 0.3)) if t > 0.0 else 0.0
        out.append(P.glow(tuple(p + _v((0, 2.6, 0))), 3.4, (150, 210, 255), strength=1.0 * k, blend='add'))
        out.append(P.glow(tuple(p + _v((0, 2.6, 0))), 1.8, (230, 245, 255), strength=0.9 * k, blend='add'))
    # ground ring expanding
    if t < 0.6:
        u = t / 0.6
        out.append(_ring_flat(tuple(p + _v((0, 0.04, 0))), 0.8 + 2.4 * u, BEAM_BLUE, 0.9 * (1 - u)))
        out.append(_disc_flat(tuple(p + _v((0, 0.03, 0))), 1.8, BEAM_BLUE, 0.6 * (1 - u)))
    # rising square motes
    img = P._radial('glow', BEAM_CORE)
    for i in range(14):
        r = _rng(seed, i, 515).random(6)
        t0 = 0.04 * r[0] * 2.5
        tl = t - t0
        if tl < 0 or tl > 0.85:
            continue
        ang = 2 * math.pi * r[1]
        rr = 0.3 + 1.1 * r[2]
        y = 0.3 + 2.5 * r[3] + tl * (5.0 + 4.0 * r[4])
        q = p + _v((math.cos(ang) * rr, y, math.sin(ang) * rr))
        s = 0.22 + 0.14 * r[5]
        al = (1 - tl / 0.85) * min(1.0, tl / 0.05)
        M = trans(*q) @ rot_y(360 * r[1] + tl * 200) @ rot_x(30 + tl * 150)
        out.append({'kind': 'box', 'size': (s, s, s), 'color': (170, 225, 255), 'bevel': False, 'unlit': True,
                    'emit': 1.0, 'blend': 'add', 'alpha': 0.9 * al, 'cast': False, 'm': M})
    return out


def token_pop(pos, t, cam=None, seed=0, behind=1.0, height=22.0):
    """THE POP at pos (chest opening). t = seconds since the pop. Peak at 0.1, steady column from ~0.8."""
    t = float(t)
    if t < 0:
        return []
    p = _v(pos)
    out = []
    # column strength: blast to a peak at 0.1, settle to a steady glow by 0.8
    if t < 0.1:
        k = _ease(t / 0.1)
        kk = k
    else:
        u = _clamp((t - 0.1) / 0.7)
        kk = 1.0 + (0.55 - 1.0) * _ease(u)
        k = 1.0
    hum = 1.0 + 0.04 * math.sin(t * 9.0) + 0.03 * math.sin(t * 15.0 + 1.0)
    width = (1.0 + 0.6 * (1.0 - _ease(_clamp((t - 0.1) / 0.6)))) * k
    hgt = height * (0.25 + 0.75 * _ease(_clamp(t / 0.12)))
    out.extend(_col_quads(p, hgt, 2.0 * width, POP_GOLD, 0.42 * kk * hum, cam=cam, behind=behind))
    out.extend(_col_quads(p, hgt, 1.0 * width, (255, 220, 120), 0.62 * kk * hum, cam=cam, behind=behind))
    out.extend(_col_quads(p, hgt * 0.9, 0.42 * width, POP_CORE, 0.78 * kk * hum, cam=cam, behind=behind))
    # base glow (behind the token) + early flash
    gb = _cam_back(p + _v((0, 0.9, 0)), cam, behind)
    out.append(P.glow(tuple(gb), 2.6 * (0.8 + 0.4 * kk), POP_GOLD, strength=0.55 * kk, blend='add'))
    if t < 0.35:
        f = math.sin(math.pi * _clamp(t / 0.35)) ** 0.7
        out.append(P.glow(tuple(_cam_back(p + _v((0, 2.0, 0)), cam, behind + 0.5)), 6.5, (255, 220, 140),
                          strength=0.42 * f, blend='add'))
    # ground ring burst (two rings + a soft disc)
    if t < 0.9:
        u = _clamp(t / 0.9)
        e = 1 - (1 - u) ** 2.5
        out.append(_ring_flat(tuple(p + _v((0, 0.05, 0))), 0.6 + 7.0 * e, POP_GOLD, 0.95 * (1 - u) ** 1.3))
        if t > 0.08:
            u2 = _clamp((t - 0.08) / 0.8)
            e2 = 1 - (1 - u2) ** 2.5
            out.append(_ring_flat(tuple(p + _v((0, 0.06, 0))), 0.4 + 4.0 * e2, (255, 236, 170), 0.7 * (1 - u2)))
    out.append(_disc_flat(tuple(p + _v((0, 0.04, 0))), 3.2 * (0.7 + 0.3 * kk), POP_GOLD, 0.5 * kk))
    # sparkles: burst outward + up, then a steady stream rising in the column
    simg = P._radial('sparkle', (255, 240, 180))
    for i in range(26):
        r = _rng(seed, i, 7331).random(8)
        tl = t - 0.02 * r[0]
        if tl < 0 or tl > 1.3:
            continue
        ang = 2 * math.pi * r[1]
        el = math.radians(25 + 60 * r[2])
        sp = 5.0 + 6.0 * r[3]
        kd = 2.8
        e_ = (1 - math.exp(-kd * tl)) / kd
        q = p + _v((math.cos(el) * math.cos(ang) * sp * e_, 0.6 + math.sin(el) * sp * e_ - 1.2 * tl * tl,
                    math.cos(el) * math.sin(ang) * sp * e_))
        tw = 0.6 + 0.4 * math.sin(tl * 18 + r[4] * 6)
        al = (1 - tl / 1.3) ** 1.2 * tw
        out.append(_bbq(tuple(q), 0.5 + 0.5 * r[5], simg, ('fx_sparkle', (255, 240, 180)), roll=200 * tl + 90 * r[6],
                        alpha=al))
    for i in range(12):
        r = _rng(seed, 100 + i, 7331).random(6)
        cyc = 1.6 + 0.8 * r[0]
        u = ((t * 0.9 + r[1] * cyc) % cyc) / cyc
        if t < 0.15:
            continue
        ang = 2 * math.pi * r[2]
        rr = 0.3 + 0.9 * r[3]
        q = _cam_back(p + _v((math.cos(ang) * rr, 1.0 + 9.0 * u, math.sin(ang) * rr)), cam, behind * 0.5)
        al = math.sin(math.pi * u) * (0.6 + 0.4 * math.sin(t * 12 + r[4] * 7)) * min(1.0, (t - 0.15) / 0.3)
        out.append(_bbq(tuple(q), 0.35 + 0.35 * r[5], simg, ('fx_sparkle', (255, 240, 180)), roll=t * 90 + 40 * i,
                        alpha=al))
    return out


# =================================================================== prop() + kit registration
_BUILDERS = {
    'token': _token, 'chest_gold': _chest_gold, 'chest_wood': _chest_wood, 'chest_rusty': _chest_rusty,
    'pickaxe': _pickaxe, 'helmet': _helmet, 'bandana': _bandana, 'crown_stack': _crown_stack, 'cape': _cape,
}
assert set(_BUILDERS) == set(PROP_NAMES)


def prop(name, m=None, pos=None, rot=(0, 0, 0), scale=1.0, t=0.0, **kw):
    """Items for prop `name` (see module docstring), placed by 4x4 m or pos/rot(yaw,pitch,roll), scaled."""
    if name not in _BUILDERS:
        if name in P.PROP_NAMES:
            return P.prop(name, m=m, pos=pos, rot=rot, scale=scale, t=t, **kw)
        raise ValueError('unknown prop %r (have %s)' % (name, ', '.join(PROP_NAMES)))
    B = _B(_place(m, pos, rot, scale))
    _BUILDERS[name](B, float(t), kw)
    return B.items


# avatar held props call props.prop(name, ...): make our names available there too (runtime only).
for _n, _f in _BUILDERS.items():
    P._BUILDERS.setdefault(_n, _f)
