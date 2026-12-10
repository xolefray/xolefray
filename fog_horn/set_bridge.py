"""set_bridge.py - "The Fog Horn": the steel DRAWBRIDGE (tilting leaf, gears, chains), the concrete CONTROL TOWER
(rusty fog horn, railed balcony, lit cab + lever, red alarm beacons), the FIRE CANNONS, SPOTLIGHTS, the cliff-top
PLAZA with the yellow chain barrier, and the terraced town behind.  Owner: BRIDGE agent.

CONTRACT (names fixed by briefs/BRIEF.md)
    bridge_items(angle, t=0.0, fire=0.0, spot=0.0, alarm=0.0, cam=None) -> [items]
        leaf at angle 0 (flat) .. 90 (vertical), the two big hinge gears + pinions turning with the angle, the
        chains from the lip over the gantry sheaves down to the winch drums (links slide with the angle), the
        cliff edge / chasm / water far below (the dark drop that opens when the leaf rises), the gantry (the
        "bridge towers") with amber floodlights + spot lamp heads, the two fire-cannon turrets on their bastions.
        fire 0..1  roaring flame jets from both cannons over the deck / lip toward the fog (flicker = f(t)).
        spot 0..1  harsh white additive cones from 3 lamp heads (2 gantry tops + tower roof) sweeping over the
                   fog (sweep = f(t)); meant for the night look.
        alarm 0..1 red rotating beacon on the gantry top + the red light fan sweeping across the plaza
                   (pass the same alarm to tower_items for the tower's own beacons).
        cam (frame camera dict) = cull the static set to what that camera sees (strongly recommended).
    bridge_lip(angle) -> (x,y,z)      world point at the centre of the leaf's far edge, on the deck surface
    bridge_deck_m(angle) -> 4x4       leaf frame: origin = deck top at the hinge (x=0), +Z along the deck toward the
                                      lip, +Y = deck normal.  deck_point(angle, x, d) = world point d along the deck.
    tower_items(t=0.0, horn=0.0, alarm=0.0, cab_light=1.0, cam=None) -> [items]
        horn 0..1 = blast: the horn vibrates + rings of pushed air leave the bell (t drives the rings).
    lever_items(k) -> [items]         cab close-up set piece: console, chunky steel lever (k 0 up .. 1 pulled
                                      down), window to the sky (use CAMS['lever_close']).  lever_grip(k) -> xyz.
    plaza_items(t=0.0, cam=None) -> [items]   paving, the YELLOW CHAIN BARRIER at z -22, amber lamp posts,
                                      benches, bollards, cliff rail, the terraced town with warm windows, and the
                                      detailed family house front (BRIDGE['house_front']).
    fire_glow_items(t, k, z=30.0) -> [items]  orange glow on the fog wall behind the raised leaf (z = wall front)
    alarm_pulse(t) -> 0..1            the beacon's flash envelope (use it to pulse a red grade / face fill)
    deck_point(angle, x, d, up=0) -> xyz   point on the deck surface d along the leaf (stand people on the tilt)
    horn_m(t, horn) -> 4x4 / horn_mouth(t, horn) -> xyz   horn frame (+Z = blowing axis) / bell mouth centre
    BRIDGE   landmarks (world xyz, y = standing surface) + BRIDGE['yaw'][name]
    CAMS     camera dicts {'pos','target','fov'}:
      horn_low      S01 b1 low angle on the horn in profile against the sky (horn x 270-880, y 745-1215)
      bridge_wide   S01 b2 from over the sea: leaf, chains, gantry, tower, plaza lamps, terraced town in haze
      fire_wide     S01 b3 through the gantry portal down the deck: both jets cross over the bridge
      gears_close   S12 b2 gear train (oxide-red drive gear, pinion, main gear with a yellow spoke) + chain
      plaza_high    S14 b1 high angle on eli_land (yellow line + raised leaf behind)
      barrier_medium S06 b2 / S15 toby_wait + mom_spot behind the yellow chain (faces y ~760 / ~1000)
      rail_up       S14 b4 low angle on tower_rail (Vance head ~200 px, rail + beacon beams)
      lip_side      S13 b3 side profile: rising lip, gap, causeway end (Eli runs in from screen-right)
      lip_close     S05 b1 Caleb on the lip (deck_point(a, 0, 18.4), yaw 180) at a ~12: face ~330 px, y ~1010
      flash_wide    S05 b2 side wide: leaf rising at left, figure on the causeway end (0,0,22) at right
      deck_rise     S12 b2 from the causeway: the lip + hazard band rising, dark drop beneath
      family        S06 b1 family_spots in front of the blue house door (faces ~300 px)
      lever_close   S05 b1 cut-in (with lever_items only)

TYPICAL FRAME
    items = bridge_items(a, t, fire=f, spot=s, alarm=al, cam=cam) + tower_items(t, horn=h, alarm=al, cam=cam) \
            + plaza_items(t, cam=cam) + <set_harbor causeway/fog> + avatars
    look: world.look('overcast'|'flashback'|'night', center=<subject feet>, radius=30..40)
    Every call returns a FRESH list (cached dicts inside: never mutate them).

WORLD (BRIEF layout; y up, yaw 0 faces +Z = out to sea)
    Plaza top y=0, z -60..0, x -30..30.  Cliff face z ~0 down to the water at y=-14 (x -120..120, z -2..60).
    Leaf x -5..5, hinge axis (y=-0.9, z=0), deck top y=0, lip at z=+20 when flat; far abutment z 20..24 (top y -1;
    the causeway deck of set_harbor sits on it).  Leaf pit (dark slot) z -1.2..0.  Yellow safety line z=-2.6.
    Hinge gears at x=+-6.05 (radius 3.4, centre y -0.9 z 0), pinions behind (y 1.1, z -4.4).
    Gantry ("bridge towers"): steel portal at z=-10, columns x=+-6.9, top beam y 23.4-25, sheaves y 23,
    spot lamps on the column tops, amber floods at y 9.  Chains: lip sides -> sheaves -> drums (y 1.2, z -11.6).
    Tower: shaft x 8..14, z -8..-2, y 0..13.5; balcony slab top y 13.9 (x 6.0..14.6, z -8.6..-1.4, rail top 15.0
    along x=6.15 and z=-1.5); cab y 13.9..18.4 (glass band 15..17.9); roof top y 19; horn pivot (11,21.2,-5.2)
    pointing out to sea (+Z, yawed +35, pitched up 8), bell mouth (14.5,22.0,-0.25), bell radius 2.3.
    Hinge gear train per side: main gear (r 3.4, on the trunnion), pinion (y 1.1, z -4.4), oxide-red drive gear
    (r 2.5, y 4.75, z -6.6); all turn with the angle.
    Fire cannons: turrets at (+-10.6, 0, 1.0) on bastions; aim at (0,9,30) with the leaf down, swinging out to
    (+-15,16,30) as the leaf rises (jets stay visible beside the raised leaf).
    Barrier: posts x -18..18 every 4, z -22, chain top ~1.05.  Terraces: rows of houses facing +Z at front
    z -62 - 16 i, ground y 5 i (i 0..4), x -90..90.  Family house: x -20, front z -62 (door centre x -20).

STANDING RECIPES  pose = {'pos': BRIDGE[n], 'yaw': BRIDGE['yaw'][n]}
    lip_down     the lip centre with the leaf flat (Eli/Caleb standing at the edge, yaw 0 = facing the fog).
                 On a tilted leaf: pos = deck_point(angle, x, d) (d <= 19.2), keep the body upright (no pitch)
                 for angle < ~25; for the catch use bridge_lip(angle) as the hand target.
    hinge        deck centre at the hinge;  yellow_line  centre of the painted line (town side).
    eli_land     where Eli lands/rolls on the town side (just past the yellow line, clear of chains/drums):
                 A.lie_back({'pos': eli_land, 'yaw': 0}) = feet toward the leaf, head toward the town (plaza_high).
    toby_wait    Toby behind the barrier facing the bridge (yaw 0); the chain crosses at his waist.
    mom_spot     directly behind toby_wait (S15 hold_back: Mom at mom_spot yaw 0, the real Toby at toby_wait).
    tower_rail   Vance's feet on the balcony, at the rail, yaw -90 (faces -X = the plaza / bridge); lean with
                 'bend' 15-25 to look over the rail (aim_rifle points down at the plaza).
    cab          Vance standing in the cab behind the lever (yaw -90).  The lever close-up is a cheat set:
                 lever_items(k) ALONE + CAMS['lever_close'] + a look; put a fist at lever_grip(k)
                 (k0 (8.9,16.9,-5) .. k1 (10.7,16.4,-5)); his arm can enter from the camera side.
    house_front  middle of the family group in front of the door (S06): family_spots = [mom, eli, toby] feet,
                 all yaw 0 (face the camera / the sea).
    barrier_cam_side: the barrier faces +Z (bridge side).  plaza_center (0,0,-30).
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from engine import mat_trs, rot_x, rot_y, rot_z, trans, scale_m

# ================================================================== palette (muted harbour + industrial accents)
STEEL = (64, 70, 80)
STEEL_D = (40, 44, 52)
STEEL_L = (108, 116, 128)
STEEL_TOP = (126, 134, 146)
RIVET_C = (140, 146, 156)
HAZ_Y = (255, 196, 20)
HAZ_K = (26, 26, 28)
SAFETY_Y = (255, 210, 30)
CONC = (170, 168, 160)
CONC_D = (128, 126, 120)
CONC_L = (196, 194, 186)
CONC_DARK = (96, 96, 96)
RUST = (168, 82, 38)
RUST_D = (110, 48, 24)
RUST_L = (204, 116, 56)
RUST_DD = (70, 32, 18)
ROCK = (92, 94, 98)
ROCK_D = (66, 68, 72)
ROCK_L = (118, 120, 122)
WATER = (20, 32, 36)
GRASS = (96, 112, 88)
GRASS_D = (78, 92, 74)
PAVE = (150, 152, 154)
AMBER = (255, 172, 64)
AMBER_L = (255, 214, 140)
WARM_WIN = (255, 196, 112)
DARK_WIN = (58, 66, 80)
RED = (232, 30, 26)
YELLOW_CHAIN = (255, 208, 0)
WOOD = (122, 86, 58)
BLACK = (18, 18, 20)

I4 = np.eye(4)

HINGE_Y = -0.9          # pivot axis height (deck top is y=0 at angle 0)
LEAF_L = 20.0
LEAF_HW = 5.0
GEAR_X = 6.05
GEAR_R = 3.4
PIN_R = 1.45
PIN_C = (1.1, -4.4)     # (y, z) of the pinion centre
DRV_R = 2.5
DRV_C = (PIN_C[0] + 0.86 * (PIN_R + DRV_R + 0.3), PIN_C[1] - 0.51 * (PIN_R + DRV_R + 0.3))
GANTRY_Z = -10.0
GANTRY_X = 6.9
GANTRY_TOP = 25.0
SHEAVE = (5.55, 23.0, GANTRY_Z)
DRUM = (5.55, 1.2, -11.6)
CANNON = (10.6, 0.0, 1.0)
CANNON_AIM = (0.0, 9.0, 30.0)
TOWER_C = (11.0, -5.0)
BAL_Y = 13.9
HORN_PIVOT = (11.0, 21.2, -5.2)
HORN_YAW = 35.0
HORN_PITCH = 8.0
BARRIER_Z = -22.0
SAFETY_Z = -2.6


# ================================================================== small helpers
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


def _sph(out, M, r, pos, color, **kw):
    it = {'kind': 'sphere', 'radius': r, 'm': M @ trans(*pos), 'color': tuple(int(c) for c in color)}
    it.update(kw)
    out.append(it)
    return it


def _quad(out, M, size, img, key, **kw):
    it = {'kind': 'quad', 'size': tuple(size), 'm': M, 'img': img, 'tex_key': key, 'cast': False}
    it.update(kw)
    out.append(it)
    return it


def _bb(out, pos, size, img, key, alpha=1.0, add=True, roll=0.0):
    it = {'kind': 'quad', 'billboard': True, 'pos': tuple(float(v) for v in pos), 'size': size, 'img': img,
          'tex_key': key, 'alpha': float(alpha), 'cast': False, 'roll': roll}
    if add:
        it['blend'] = 'add'
    out.append(it)
    return it


def _shade(c, k):
    return tuple(int(max(0, min(255, v * k))) for v in c)


def _mix(a, b, k):
    return tuple(int(round(x + (y - x) * k)) for x, y in zip(a, b))


def _hash(i, j=0):
    """deterministic 0..1"""
    v = math.sin(i * 127.1 + j * 311.7) * 43758.5453
    return v - math.floor(v)


def _align_y(d):
    """rotation (4x4) mapping local +Y onto the unit vector d"""
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    a = np.array([0.0, 0.0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    x = np.cross(d, a)
    x /= np.linalg.norm(x)
    z = np.cross(x, d)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = x, d, z
    return M


def _flat(M):
    """quad lying flat facing +Y"""
    return M @ rot_x(-90)


def _xf(items, M):
    """transform cached local items by M (fresh dicts)"""
    out = []
    for it in items:
        d = dict(it)
        d['m'] = M @ it['m']
        out.append(d)
    return out


# ================================================================== textures (cached)
_TEX = {}
_CLEAR = Image.new('RGBA', (2, 2), (0, 0, 0, 0))


def _tex(key, fn):
    if key not in _TEX:
        _TEX[key] = fn()
    return _TEX[key]


def _tex_hazard(n=8, w=512, h=64):
    def f():
        im = Image.new('RGBA', (w, h), HAZ_K + (255,))
        d = ImageDraw.Draw(im)
        p = w / n
        for i in range(-2, n + 2):
            x = i * p
            d.polygon([(x, h), (x + p / 2, h), (x + p / 2 + h, 0), (x + h, 0)], fill=HAZ_Y + (255,))
        return im
    return _tex(('haz', n, w, h), f)


def _tex_tread():
    def f():
        W, H = 128, 256
        im = Image.new('RGBA', (W, H), STEEL + (255,))
        d = ImageDraw.Draw(im)
        for j in range(0, H, 8):
            for i in range(0, W, 8):
                o = 4 if (j // 8) % 2 else 0
                x, y = i + o, j
                c = (84, 90, 100, 255) if (i + j) % 16 else (80, 86, 96, 255)
                d.line([(x - 2, y + 2), (x + 2, y - 2)], fill=c, width=2)
        return im
    return _tex('tread', f)


def _tex_rivets(n=40, w=1024, h=64, base=STEEL):
    def f():
        im = Image.new('RGBA', (w, h), base + (255,))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, w, 7], fill=_shade(base, 1.35) + (255,))
        d.rectangle([0, h - 8, w, h], fill=_shade(base, 0.7) + (255,))
        for row in (14, h - 16):
            for i in range(n):
                x = (i + 0.5) * w / n
                d.ellipse([x - 3.5, row - 3.5, x + 3.5, row + 3.5], fill=RIVET_C + (255,))
                d.ellipse([x - 1, row + 1, x + 3.5, row + 3.5], fill=_shade(base, 0.6) + (255,))
        # vertical splice plates
        for i in range(0, n, 10):
            x = (i + 0.0) * w / n
            d.rectangle([x - 2, 0, x + 2, h], fill=_shade(base, 0.8) + (255,))
        return im
    return _tex(('rivet', n, w, h, base), f)


def _tex_pave():
    def f():
        W = 512
        rng = np.random.default_rng(4)
        im = Image.new('RGBA', (W, W), (112, 114, 118, 255))
        d = ImageDraw.Draw(im)
        n = 16
        s = W / n
        for j in range(n):
            off = (s / 2) if j % 2 else 0
            for i in range(-1, n + 1):
                x0 = i * s + off + 2
                y0 = j * s + 2
                v = float(rng.uniform(-10, 10))
                c = tuple(int(max(0, min(255, PAVE[k] + v))) for k in range(3))
                d.rectangle([x0, y0, x0 + s - 4, y0 + s - 4], fill=c + (255,))
        return im
    return _tex('pave', f)


def _glow_img(color, soft=2.2, size=128):
    def f():
        a = np.linspace(-1, 1, size)
        X, Y = np.meshgrid(a, a)
        r = np.sqrt(X * X + Y * Y)
        al = np.clip(1 - r, 0, 1) ** soft
        arr = np.zeros((size, size, 4), np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = color
        arr[..., 3] = (al * 255).astype(np.uint8)
        return Image.fromarray(arr, 'RGBA')
    return _tex(('glow', color, soft, size), f)


def _blob_img(color, seed=0, size=128):
    """soft lumpy flame / smoke puff"""
    def f():
        rng = np.random.default_rng(seed)
        a = np.linspace(-1, 1, size)
        X, Y = np.meshgrid(a, a)
        th = np.arctan2(Y, X)
        rr = 0.78 + 0.12 * np.sin(3 * th + rng.uniform(0, 6)) + 0.08 * np.sin(5 * th + rng.uniform(0, 6))
        r = np.sqrt(X * X + Y * Y) / rr
        al = np.clip(1.15 - r, 0, 1) ** 0.9
        al = np.clip(al * 1.6, 0, 1)
        arr = np.zeros((size, size, 4), np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = color
        arr[..., 3] = (al * 255).astype(np.uint8)
        return Image.fromarray(arr, 'RGBA')
    return _tex(('blob', color, seed, size), f)


def _ring_img():
    def f():
        S = 256
        a = np.linspace(-1, 1, S)
        X, Y = np.meshgrid(a, a)
        r = np.sqrt(X * X + Y * Y)
        core = np.exp(-((r - 0.82) / 0.07) ** 2)
        outer = np.exp(-((r - 0.93) / 0.035) ** 2)
        fill = np.clip(0.82 - r, 0, 1) * 0.25
        al = np.clip(core * 0.95 + fill, 0, 1)
        arr = np.zeros((S, S, 4), np.uint8)
        col = np.stack([np.full_like(r, 250), np.full_like(r, 252), np.full_like(r, 255)], -1)
        dark = np.array([110, 118, 130])
        mix = np.clip(outer, 0, 1)[..., None]
        col = col * (1 - mix) + dark * mix
        arr[..., :3] = col.astype(np.uint8)
        arr[..., 3] = (np.clip(al + outer * 0.55, 0, 1) * 255).astype(np.uint8)
        return Image.fromarray(arr, 'RGBA')
    return _tex('ring', f)


def _fan_img():
    """two opposite red wedges (rotating beacon light on the ground), centre = image centre"""
    def f():
        S = 512
        a = np.linspace(-1, 1, S)
        X, Y = np.meshgrid(a, a)
        r = np.sqrt(X * X + Y * Y)
        th = np.arctan2(Y, X)
        w = np.exp(-(np.sin(th) / 0.22) ** 2)            # lobes along +-X
        fall = np.clip(1 - r, 0, 1) ** 0.8 * np.clip(r * 6, 0, 1)
        al = np.clip(w * fall, 0, 1)
        arr = np.zeros((S, S, 4), np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = 255, 26, 16
        arr[..., 3] = (al * 255).astype(np.uint8)
        return Image.fromarray(arr, 'RGBA')
    return _tex('fan', f)


def _wash_img(color, w=256, h=160):
    """wide soft elliptical glow (fog wall lit from behind)"""
    def f():
        x = np.linspace(-1, 1, w)
        y = np.linspace(-1, 1, h)
        X, Y = np.meshgrid(x, y)
        r = np.sqrt(X * X + (Y * 1.0) ** 2)
        al = np.clip(1 - r, 0, 1) ** 1.3
        al *= np.clip((1 + Y) * 0.7 + 0.25, 0, 1)   # brighter toward the bottom (ground fire)
        arr = np.zeros((h, w, 4), np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = color
        arr[..., 3] = (np.clip(al, 0, 1) * 255).astype(np.uint8)
        return Image.fromarray(arr, 'RGBA')
    return _tex(('wash', color, w, h), f)


# ================================================================== camera culling
def _basis(cam):
    if cam is None:
        return None
    e = np.array(cam['pos'], float)
    f = np.array(cam['target'], float) - e
    f /= np.linalg.norm(f)
    up = np.array([0.0, 1.0, 0.0])
    r = np.cross(f, up)
    if np.linalg.norm(r) < 1e-6:
        r = np.array([1.0, 0.0, 0.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    th = math.tan(math.radians(cam.get('fov', 40)) / 2) * 1.12
    tw = th * 9.0 / 16.0 * 1.0 + 0.04
    if abs(cam.get('roll', 0)) > 1:
        th = tw = max(th, tw * 1.0) * 1.0 + 0.1
    return e, f, r, u, th, tw, math.sqrt(1 + th * th), math.sqrt(1 + tw * tw)


def _vis(b, c, rad):
    if b is None:
        return True
    e, f, r, u, th, tw, kh, kw = b
    d = np.asarray(c, float) - e
    z = float(d @ f)
    if z < -rad:
        return False
    x = abs(float(d @ r))
    y = abs(float(d @ u))
    return x - tw * z <= rad * kw and y - th * z <= rad * kh


def _cull(chunks, cam):
    b = _basis(cam)
    out = []
    for c, rad, items in chunks:
        if _vis(b, c, rad):
            out += items
    return out


# ================================================================== the leaf
def bridge_deck_m(angle):
    """leaf frame: origin = deck top at the hinge, +Z along the deck toward the lip, +Y = deck normal"""
    return trans(0, HINGE_Y, 0) @ rot_x(-float(angle)) @ trans(0, -HINGE_Y, 0)


def deck_point(angle, x=0.0, d=10.0, up=0.0):
    p = bridge_deck_m(angle) @ np.array([x, up, d, 1.0])
    return tuple(round(float(v), 4) for v in p[:3])


def bridge_lip(angle):
    """world point at the centre of the leaf's far edge (deck surface)"""
    return deck_point(angle, 0.0, LEAF_L, 0.0)


_LEAF = {}


def _leaf_local():
    if 'l' in _LEAF:
        return _LEAF['l']
    o = []
    L, hw = LEAF_L, LEAF_HW
    _box(o, I4, (2 * hw, 0.5, L), (0, -0.25, L / 2), STEEL, bevel=False)
    _quad(o, _flat(trans(0, 0.006, L / 2 - 0.9)), (2 * hw - 1.4, L - 1.8), _tex_tread(), 'tread', decal=True)
    # tread bars across the deck (read the tilt)
    for i in range(1, 9):
        z = i * 2.0
        _box(o, I4, (2 * hw - 1.6, 0.1, 0.22), (0, 0.05, z), STEEL_L, bevel=False)
    # side girders (parapets) with rivet strips
    for sd in (-1, 1):
        x = sd * (hw - 0.4)
        _box(o, I4, (0.8, 1.7, L), (x, 0.6, L / 2), STEEL, bevel=False)
        _box(o, I4, (1.1, 0.22, L + 0.1), (x, 1.5, L / 2), STEEL_TOP, bevel=True)       # top flange
        _box(o, I4, (1.1, 0.22, L + 0.1), (x, -0.3, L / 2), STEEL_D, bevel=False)       # bottom flange
        for xs, yaw in ((sd * (hw + 0.006), 90 * sd), (sd * (hw - 0.806), -90 * sd)):
            _quad(o, trans(xs, 0.6, L / 2 - 1.0) @ rot_y(yaw), (L - 2.0, 1.4), _tex_rivets(), 'rivet',
                  decal=True)
            # hazard end on the girder sides near the lip
            _quad(o, trans(xs, 0.6, L - 1.0) @ rot_y(yaw), (2.0, 1.4), _tex_hazard(2, 128, 96), 'haz2', decal=True)
        # vertical stiffeners on the outside face
        for z in (3.0, 7.5, 12.0, 16.0):
            _box(o, I4, (0.18, 1.5, 0.3), (sd * (hw + 0.09), 0.6, z), STEEL_L, bevel=False)
    # under-girders + floor beams
    for x in (-2.8, 2.8):
        _box(o, I4, (0.6, 1.3, L - 0.6), (x, -1.1, L / 2), STEEL_D, bevel=False)
    for i in range(6):
        _box(o, I4, (2 * hw - 0.4, 0.8, 0.4), (0, -0.85, 1.5 + i * 3.4), STEEL_D, bevel=False)
    # LIP: end plate with hazard band, steel toe
    _box(o, I4, (2 * hw + 0.2, 2.1, 0.5), (0, -0.45, L - 0.25), STEEL_D, bevel=False)
    _quad(o, trans(0, -0.45, L + 0.006), (2 * hw + 0.2, 2.1), _tex_hazard(10, 640, 128), 'haz10', decal=True)
    _quad(o, trans(0, -0.45, L - 0.5 - 0.006) @ rot_y(180), (2 * hw + 0.2, 2.1), _tex_hazard(10, 640, 128),
          'haz10', decal=True)
    _quad(o, _flat(trans(0, 0.012, L - 0.8)), (2 * hw - 1.6, 1.4), _tex_hazard(8, 512, 96), 'hazdeck', decal=True)
    _box(o, I4, (2 * hw - 1.6, 0.14, 0.5), (0, 0.07, L - 0.05), STEEL_TOP, bevel=False)
    # chain lugs at the lip sides
    for sd in (-1, 1):
        _box(o, I4, (0.42, 1.0, 0.9), (sd * (hw + 0.3), 0.9, L - 0.7), STEEL_D)
        _cyl(o, I4, 0.22, 0.6, (sd * (hw + 0.3), 1.2, L - 0.7), STEEL_L, rot=(0, 0, 90), seg=10)
    # hinge knuckles around the trunnion
    for x in (-4.2, -1.4, 1.4, 4.2):
        _cyl(o, I4, 0.95, 1.6, (x, HINGE_Y, 0.0), STEEL_D, rot=(0, 0, 90), seg=14)
    _LEAF['l'] = o
    return o


# ================================================================== gears
_GEARS = {}


def _gear_items_local(kind):
    if kind in _GEARS:
        return _GEARS[kind]
    if kind == 'main':
        o = _gear_x(GEAR_R, 24, 0.75, STEEL, spokes=6, ring_seg=20)
    elif kind == 'pin':
        o = _gear_x(PIN_R, 11, 0.7, (132, 138, 146), spokes=4, ring_seg=10)
    else:
        o = _gear_x(DRV_R, 18, 0.6, (128, 56, 44), spokes=5, ring_seg=16)
    _GEARS[kind] = o
    return o


def _gear_x(R, n, width, col, spokes=6, ring_seg=18):
    """gear in the local YZ plane (axis = X); angle a measured from +Y toward +Z."""
    o = []
    rr = R - 0.32
    chord = 2 * rr * math.sin(math.pi / ring_seg) + 0.14

    def place(r, a_deg):
        ar = math.radians(a_deg)
        return trans(0, r * math.cos(ar), r * math.sin(ar)) @ rot_x(a_deg)

    for i in range(ring_seg):
        a = 360.0 * i / ring_seg
        o.append({'kind': 'box', 'size': (width, 0.64, chord), 'm': place(rr, a), 'color': col, 'bevel': False})
    tw = 2 * math.pi * R / n * 0.5
    for i in range(n):
        a = 360.0 * (i + 0.5) / n
        o.append({'kind': 'box', 'size': (width * 0.9, 0.6, tw), 'm': place(R + 0.25, a),
                  'color': _shade(col, 1.15), 'bevel': False})
    for i in range(spokes):
        a = 360.0 * i / spokes + 15
        c = SAFETY_Y if i == 0 else _shade(col, 0.88)
        o.append({'kind': 'box', 'size': (width * 0.66, rr - 0.25, 0.34 + 0.08 * R),
                  'm': place(rr / 2 + 0.12, a), 'color': c, 'bevel': False})
    hub_r = 0.35 + 0.12 * R
    o.append({'kind': 'cyl', 'radius': hub_r, 'height': width * 1.5, 'segments': 16, 'm': rot_z(90),
              'color': _shade(col, 0.75)})
    o.append({'kind': 'cyl', 'radius': hub_r * 0.5, 'height': width * 1.8, 'segments': 12, 'm': rot_z(90),
              'color': SAFETY_Y})
    for i in range(0, ring_seg, 2):
        a = 360.0 * i / ring_seg + 360.0 / ring_seg / 2
        for sd in (-1, 1):
            o.append({'kind': 'sphere', 'radius': 0.1, 'm': trans(sd * width / 2, 0, 0) @ place(rr, a),
                      'color': RIVET_C, 'cast': False})
    return o


def _gears(angle):
    out = []
    a = float(angle)
    for sd in (-1, 1):
        x = sd * GEAR_X
        M = trans(x, HINGE_Y, 0.0) @ rot_x(-a)
        out += _xf(_gear_items_local('main'), M)
        spin = a * GEAR_R / PIN_R + 360.0 / 11 / 2
        M2 = trans(x, PIN_C[0], PIN_C[1]) @ rot_x(spin)
        out += _xf(_gear_items_local('pin'), M2)
        M3 = trans(x + sd * 0.05, DRV_C[0], DRV_C[1]) @ rot_x(-a * GEAR_R / DRV_R + 7.0)
        out += _xf(_gear_items_local('drv'), M3)
    return out


# ================================================================== chains
CH_P = 0.62


def _chain(angle, sd):
    out = []
    lug = np.array(bridge_deck_m(angle) @ np.array([sd * (LEAF_HW + 0.3), 1.2, LEAF_L - 0.7, 1.0]))[:3]
    sh = np.array([sd * SHEAVE[0], SHEAVE[1] - 0.75, SHEAVE[2] + 0.55])     # leave point (front-bottom of sheave)
    top = np.array([sd * SHEAVE[0], SHEAVE[1], SHEAVE[2] - 0.75])            # back side going down
    drum = np.array([sd * DRUM[0], DRUM[1] + 0.6, DRUM[2] + 0.2])
    L1 = float(np.linalg.norm(sh - lug))
    L2 = float(np.linalg.norm(drum - top))
    sag = 0.035 * L1 * (1.0 - min(1.0, angle / 120.0))
    n = int((L1 + 1.0 + L2) / CH_P)
    for k in range(1, n):
        s = k * CH_P
        if s < L1:
            u = s / L1
            p = lug + (sh - lug) * u
            p = p - np.array([0, sag * 4 * u * (1 - u), 0])
            d = (sh - lug) / L1
            d = d + np.array([0, -sag * 4 * (1 - 2 * u) / L1, 0])
        elif s < L1 + 1.0:
            continue
        else:
            u = (s - L1 - 1.0) / L2
            if u > 1:
                break
            p = top + (drum - top) * u
            d = (drum - top) / L2
        M = trans(*p) @ _align_y(d) @ rot_y(90 * (k % 2))
        out.append({'kind': 'box', 'size': (0.16, CH_P * 1.25, 0.44), 'm': M, 'color': (58, 60, 66),
                    'bevel': True, 'cast': True})
    return out


# ================================================================== static pieces near the bridge
def _cliff_static():
    """cliff face, chasm, water, far abutment, gear housings, bastions, the leaf pit and safety line"""
    ch = []
    # water far below (dark), x -120..120, z -2..60
    o = []
    _box(o, I4, (240, 1.0, 64), (0, -14.5, 30), WATER, bevel=False, cast=False)
    ch.append(((0, -14, 30), 130, o))
    # cliff face: irregular rock slabs along z 0..1.6, x -120..120 (skip the bridge gap)
    rng = np.random.default_rng(12)
    for seg in range(-20, 20):
        o = []
        x0 = seg * 6.0
        xc = x0 + 3.0
        if abs(xc) < 7.5:
            continue
        zt = float(rng.uniform(0.2, 1.8))
        c = ROCK if seg % 2 else ROCK_D
        _box(o, I4, (6.3, 15.0, 2.0 + zt), (xc, -7.5, (zt - 2.0) / 2 + 0.0), c, bevel=False)
        for j in range(3):
            y = -3.5 - j * 4.2 + float(rng.uniform(-1, 1))
            _box(o, I4, (float(rng.uniform(2, 4.5)), float(rng.uniform(2, 3.6)), 1.6),
                 (xc + float(rng.uniform(-2, 2)), y, zt + 0.3), _shade(c, float(rng.uniform(0.85, 1.15))),
                 rot=(float(rng.uniform(-15, 15)), 0, float(rng.uniform(-10, 10))), bevel=False)
        # boulders at the water line
        _box(o, I4, (3.2, 2.2, 2.6), (xc + 1, -13.6, zt + 1.4), ROCK_D, rot=(20 * seg, 0, 8), bevel=False)
        ch.append(((xc, -7, 0.5), 10, o))
    # abutment wall under the hinge (concrete), gap walls
    o = []
    _box(o, I4, (14.0, 12.4, 2.2), (0, -8.0, -1.1), CONC_D, bevel=False)
    for sd in (-1, 1):
        _box(o, I4, (2.4, 15.0, 4.0), (sd * 8.0, -7.52, -0.4), CONC_D, bevel=False)   # gear housing piers
    # leaf pit (dark slot) + safety line
    _box(o, I4, (10.6, 0.06, 1.2), (0, 0.0, -0.6), BLACK, bevel=False, cast=False)
    _box(o, I4, (11.4, 0.05, 0.5), (0, 0.03, SAFETY_Z), SAFETY_Y, bevel=False, cast=False, emit=0.12)
    # gear slots
    for sd in (-1, 1):
        _box(o, I4, (1.3, 0.05, 4.6), (sd * GEAR_X, 0.02, -1.9), BLACK, bevel=False, cast=False)
    ch.append(((0, -3, -2), 16, o))
    # far abutment (causeway rest) z 20..24
    o = []
    _box(o, I4, (10.0, 13.0, 4.0), (0, -7.5, 22.2), CONC_D, bevel=False)
    _box(o, I4, (10.6, 0.5, 4.2), (0, -1.25, 22.2), CONC, bevel=False)
    _box(o, I4, (10.4, 0.3, 0.3), (0, -1.0, 20.15), STEEL_D, bevel=False)
    ch.append(((0, -7, 22), 10, o))
    # gear pedestals (pinion bearings) + motor boxes
    for sd in (-1, 1):
        o = []
        x = sd * GEAR_X
        _box(o, I4, (0.3, 1.2, 0.5), (x + sd * 0.75, 0.6, PIN_C[1]), STEEL_D, bevel=False)
        _cyl(o, I4, 0.35, 2.6, (x, PIN_C[0], PIN_C[1]), STEEL_D, rot=(0, 0, 90), seg=10)
        # drive-gear A-frame + axle; motor housing behind it
        for dz in (-1.3, 1.3):
            _box(o, I4, (0.35, DRV_C[0] + 0.4, 0.35), (x - sd * 0.65, (DRV_C[0] + 0.4) / 2, DRV_C[1] + dz), STEEL_D,
                 rot=(0, -dz * 12, 0), bevel=False)
        _box(o, I4, (0.4, 0.4, 3.4), (x - sd * 0.65, 0.2, DRV_C[1]), STEEL_D, bevel=False)
        _cyl(o, I4, 0.3, 1.5, (x - sd * 0.35, DRV_C[0], DRV_C[1]), STEEL_D, rot=(0, 0, 90), seg=10)
        # main bearing block
        _box(o, I4, (1.0, 1.6, 1.6), (x + sd * 1.0, HINGE_Y + 0.2, -0.6), STEEL_D)
        _cyl(o, I4, 0.5, 1.4, (x + sd * 0.4, HINGE_Y, 0), STEEL_L, rot=(0, 0, 90), seg=12)
        # bastion for the cannon: concrete platform jutting over the drop
        _box(o, I4, (4.6, 1.2, 4.8), (sd * 10.7, -0.6, 0.9), CONC, bevel=False)
        _box(o, I4, (4.0, 10.0, 3.6), (sd * 10.7, -6.2, 0.6), CONC_D, bevel=False)
        _box(o, I4, (4.6, 0.6, 0.3), (sd * 10.7, 0.3, 3.2), CONC_L, bevel=False)
        ch.append(((sd * 9, 0, -2), 9, o))
    # trunnion axle
    o = []
    _cyl(o, I4, 0.5, 2 * GEAR_X + 1.6, (0, HINGE_Y, 0), STEEL_D, rot=(0, 0, 90), seg=12)
    ch.append(((0, HINGE_Y, 0), 8, o))
    return ch


def _gantry_static():
    ch = []
    o = []
    for sd in (-1, 1):
        x = sd * GANTRY_X
        _box(o, I4, (1.6, 0.6, 1.6), (x, 0.3, GANTRY_Z), CONC, bevel=True)
        _box(o, I4, (0.9, GANTRY_TOP - 0.6, 0.9), (x, (GANTRY_TOP + 0.6) / 2, GANTRY_Z), STEEL)
        # rivet quads on the inner and outer faces
        for f in (-1, 1):
            _quad(o, trans(x + f * 0.456, GANTRY_TOP / 2, GANTRY_Z) @ rot_y(90 * f) @ rot_z(90),
                  (GANTRY_TOP - 1.2, 0.8), _tex_rivets(30, 768, 48), 'rivet_col', decal=True)
        # diagonal braces
        for y0 in (3.0, 9.5, 16.0):
            _box(o, I4, (0.3, 6.6, 0.3), (x, y0 + 3.0, GANTRY_Z - 0.0), STEEL_D, rot=(0, 0, 0))
        # winch drum at the base, behind
        _cyl(o, I4, 0.85, 1.4, (sd * DRUM[0], DRUM[1], DRUM[2]), STEEL_D, rot=(0, 0, 90), seg=16)
        _cyl(o, I4, 0.95, 0.15, (sd * DRUM[0] + 0.7, DRUM[1], DRUM[2]), SAFETY_Y, rot=(0, 0, 90), seg=16)
        _cyl(o, I4, 0.95, 0.15, (sd * DRUM[0] - 0.7, DRUM[1], DRUM[2]), SAFETY_Y, rot=(0, 0, 90), seg=16)
        _box(o, I4, (2.0, 0.6, 2.0), (sd * DRUM[0], 0.3, DRUM[2]), CONC)
        # sheave
        _cyl(o, I4, 0.95, 0.4, (sd * SHEAVE[0], SHEAVE[1], SHEAVE[2]), STEEL_L, rot=(0, 0, 90), seg=16)
        _cyl(o, I4, 0.3, 0.7, (sd * SHEAVE[0], SHEAVE[1], SHEAVE[2]), SAFETY_Y, rot=(0, 0, 90), seg=10)
        _box(o, I4, (0.25, 1.6, 1.0), (sd * (SHEAVE[0] + 0.45), SHEAVE[1] + 0.5, SHEAVE[2]), STEEL_D)
        _box(o, I4, (0.25, 1.6, 1.0), (sd * (SHEAVE[0] - 0.45), SHEAVE[1] + 0.5, SHEAVE[2]), STEEL_D)
        # amber floodlight bracket (faces the bridge)
        _box(o, I4, (0.4, 0.4, 1.2), (x - sd * 0.2, 9.0, GANTRY_Z + 0.9), STEEL_D)
        _box(o, I4, (1.2, 0.8, 0.7), (x - sd * 0.3, 9.0, GANTRY_Z + 1.6), STEEL_D, rot=(sd * 18, -20, 0))
        _box(o, I4, (0.95, 0.55, 0.1), (x - sd * 0.35, 8.92, GANTRY_Z + 1.98), AMBER_L, rot=(sd * 18, -20, 0),
             emit=1.0, bevel=False, cast=False)
        # spot lamp head on top of the column
        _cyl(o, I4, 0.25, 1.6, (x, GANTRY_TOP + 1.0, GANTRY_Z), STEEL_D, seg=10)
    # top beam (box girder with hazard stripes on the front)
    _box(o, I4, (2 * GANTRY_X + 1.2, 1.6, 1.0), (0, GANTRY_TOP - 0.8, GANTRY_Z), STEEL)
    _quad(o, trans(0, GANTRY_TOP - 0.8, GANTRY_Z + 0.506), (2 * GANTRY_X + 1.2, 1.6), _tex_rivets(48, 1024, 64),
          'rivet_beam', decal=True)
    _quad(o, trans(0, GANTRY_TOP - 0.8, GANTRY_Z - 0.506) @ rot_y(180), (2 * GANTRY_X + 1.2, 1.6),
          _tex_rivets(48, 1024, 64), 'rivet_beam', decal=True)
    _box(o, I4, (2 * GANTRY_X + 1.6, 0.3, 1.3), (0, GANTRY_TOP + 0.15, GANTRY_Z), STEEL_TOP)
    _box(o, I4, (2 * GANTRY_X - 1.0, 0.7, 0.6), (0, GANTRY_TOP - 2.3, GANTRY_Z), STEEL_D)
    # gantry beacon housing (red dome added dynamically)
    _cyl(o, I4, 0.4, 0.4, (0, GANTRY_TOP + 0.5, GANTRY_Z), STEEL_D, seg=12)
    ch.append(((0, 9, GANTRY_Z), 14, o))
    return ch


SPOTS = [(-GANTRY_X, GANTRY_TOP + 2.4, GANTRY_Z, 0.0), (GANTRY_X, GANTRY_TOP + 2.4, GANTRY_Z, 2.1),
         (13.2, 20.0, -7.6, 4.0)]


def _spot_dir(i, t):
    x, y, z, ph = SPOTS[i]
    base = (-14.0, 14.0, 6.0)[i]
    yaw = base + 26.0 * math.sin(t * 0.55 + ph) + 8.0 * math.sin(t * 1.3 + ph * 2)
    pitch = -7.0 + 4.0 * math.sin(t * 0.8 + ph)
    yr, pr = math.radians(yaw), math.radians(pitch)
    return np.array([math.sin(yr) * math.cos(pr), math.sin(pr), math.cos(yr) * math.cos(pr)])


def _spot_heads(t, spot):
    o = []
    for i, (x, y, z, ph) in enumerate(SPOTS):
        d = _spot_dir(i, t)
        M = trans(x, y, z) @ _align_y(d)
        o.append({'kind': 'cyl', 'radius': 0.75, 'height': 1.3, 'segments': 16, 'm': M, 'color': STEEL_D})
        o.append({'kind': 'cyl', 'radius': 0.62, 'height': 0.1, 'segments': 16, 'm': M @ trans(0, 0.66, 0),
                  'color': (235, 240, 255) if spot > 0.05 else (120, 126, 136), 'emit': min(1.0, spot * 1.5),
                  'cast': False})
        o.append({'kind': 'box', 'size': (1.7, 0.2, 0.3), 'm': trans(x, y - 0.85, z), 'color': STEEL_D})
    return o


def _spot_cones(t, spot):
    o = []
    if spot <= 0.01:
        return o
    for i, (x, y, z, ph) in enumerate(SPOTS):
        d = _spot_dir(i, t)
        p = np.array([x, y, z]) + d * 0.7
        for L, R, a in ((110.0, 12.0, 0.07), (100.0, 5.5, 0.09), (95.0, 2.4, 0.11)):
            M = trans(*(p + d * L / 2)) @ _align_y(-d)
            o.append({'kind': 'cone', 'radius': R, 'height': L, 'segments': 20, 'm': M, 'color': (226, 236, 255),
                      'alpha': a * spot, 'blend': 'add', 'cast': False})
        _bb(o, p + d * 0.3, 3.4, _glow_img((235, 242, 255), 1.6), 'gw_spot', alpha=0.9 * spot)
        _bb(o, p + d * 0.3, 9.0, _glow_img((200, 215, 255), 2.4), 'gw_spot2', alpha=0.35 * spot)
    return o


# ================================================================== fire cannons
def _cannon_frame(sd, angle=0.0):
    """turret pivot + aim direction; the turrets swing from 'over the deck' (leaf down) to 'up past the sides of
    the raised leaf' (leaf up) so the jets always read"""
    base = np.array([sd * CANNON[0], 2.1, CANNON[2]])
    k = max(0.0, min(1.0, angle / 90.0))
    tgt = np.array(CANNON_AIM, float) * (1 - k) + np.array([sd * 15.0, 16.0, 30.0]) * k
    aim = tgt - base
    aim /= np.linalg.norm(aim)
    return base, aim


def _turrets(angle):
    o = []
    for sd in (-1, 1):
        base, aim = _cannon_frame(sd, angle)
        o.append({'kind': 'sphere', 'radius': 1.15, 'm': trans(*base), 'color': STEEL_D})
        Mb = trans(*(base + aim * 1.7)) @ _align_y(aim)
        o.append({'kind': 'cyl', 'radius': 0.48, 'height': 3.4, 'segments': 16, 'm': Mb, 'color': STEEL})
        o.append({'kind': 'cyl', 'radius': 0.56, 'height': 0.35, 'segments': 16, 'm': Mb @ trans(0, -0.6, 0),
                  'color': SAFETY_Y})
        o.append({'kind': 'cyl', 'radius': 0.7, 'height': 0.6, 'segments': 16, 'm': Mb @ trans(0, 1.75, 0),
                  'color': STEEL_D})
        o.append({'kind': 'cyl', 'radius': 0.48, 'height': 0.62, 'segments': 16, 'm': Mb @ trans(0, 1.77, 0),
                  'color': BLACK, 'cast': False})
    return o


_CAN = {}


def _cannon_static():
    ch = []
    for sd in (-1, 1):
        o = []
        x, z = sd * CANNON[0], CANNON[2]
        _cyl(o, I4, 1.65, 0.5, (x, 0.25, z), CONC_L, seg=20)
        _cyl(o, I4, 1.4, 1.1, (x, 1.0, z), STEEL, seg=20)
        _cyl(o, I4, 1.45, 0.24, (x, 1.45, z), SAFETY_Y, seg=20)
        _cyl(o, I4, 1.45, 0.12, (x, 0.62, z), HAZ_K, seg=20)
        # fuel tanks behind
        _cyl(o, I4, 0.55, 2.4, (x + sd * 1.1, 1.3, z - 2.1), (150, 40, 34), rot=(0, 0, 0), seg=14)
        _sph(o, I4, 0.55, (x + sd * 1.1, 2.5, z - 2.1), (150, 40, 34))
        _cyl(o, I4, 0.55, 2.0, (x - sd * 0.2, 1.1, z - 2.3), (150, 40, 34), seg=14)
        _sph(o, I4, 0.55, (x - sd * 0.2, 2.1, z - 2.3), (150, 40, 34))
        _cyl(o, I4, 0.1, 2.3, (x + sd * 0.4, 1.9, z - 1.2), STEEL_D, rot=(0, 60, 0), seg=8)
        # side plates (armour cheeks)
        for f in (-1, 1):
            _box(o, I4, (0.25, 1.3, 1.9), (x + f * 1.05, 2.0, z), STEEL, rot=(0, 0, 0))
        ch.append(((x, 1.5, z), 5, o))
    return ch


def _muzzle(sd, angle=0.0):
    base, aim = _cannon_frame(sd, angle)
    return base + aim * 3.7, aim


def _fire(t, k, angle=0.0):
    """roaring flame jets; k 0..1"""
    o = []
    if k <= 0.01:
        # pilot flames
        for sd in (-1, 1):
            p, d = _muzzle(sd, angle)
            _bb(o, p + d * 0.3, 0.9, _glow_img((120, 170, 255), 1.5), 'gw_pilot', alpha=0.8)
        return o
    for sd in (-1, 1):
        p, d = _muzzle(sd, angle)
        fl = 1.0 + 0.06 * math.sin(t * 37 + sd) + 0.05 * math.sin(t * 59 + 2 * sd)
        L = (6.0 + 24.0 * k) * fl
        # jet body: a solid self-lit orange cone (reads on a bright grey sky) + additive hot cores
        ll = L * 0.7
        M = trans(*(p + d * ll / 2)) @ _align_y(-d)
        o.append({'kind': 'cone', 'radius': 1.5 * (0.6 + 0.4 * k), 'height': ll, 'segments': 16, 'm': M,
                  'color': (255, 128, 24), 'alpha': 0.8 * min(1.0, k * 1.5), 'unlit': True, 'emit': 1.0,
                  'cast': False})
        for Lk, R, col, a in ((0.5, 0.5, (255, 250, 220), 1.0), (0.8, 1.05, (255, 200, 80), 0.7),
                              (1.0, 2.6, (255, 110, 20), 0.3)):
            ll = L * Lk
            M = trans(*(p + d * ll / 2)) @ _align_y(-d)
            o.append({'kind': 'cone', 'radius': R * (0.6 + 0.4 * k), 'height': ll, 'segments': 16, 'm': M,
                      'color': col, 'alpha': a * min(1.0, k * 1.5), 'blend': 'add', 'cast': False})
        # flame puffs flowing along the jet (alpha-blended, self-lit = reads orange on a grey sky)
        n = 22
        side = np.cross(d, [0, 1, 0])
        side /= np.linalg.norm(side)
        for i in range(n):
            u = (i / n + t * 2.4 + 0.37 * (sd > 0)) % 1.0
            h = _hash(i, sd)
            s = L * u
            wob = (math.sin(t * 9 + i * 1.7) * 0.4 + (h - 0.5)) * (0.3 + 1.6 * u)
            pos = p + d * s + side * wob + np.array([0, 0.9 * u * u * L / 10, 0])
            size = (1.2 + 6.0 * u) * (0.75 + 0.5 * k)
            if u < 0.25:
                col, key = (255, 236, 150), 'y'
            elif u < 0.6:
                col, key = (255, 150, 30), 'o'
            elif u < 0.85:
                col, key = (232, 76, 16), 'r'
            else:
                col, key = (70, 50, 46), 's'
            fade = min(1.0, u * 8) * (1.0 - max(0.0, (u - 0.8) / 0.2) * 0.7)
            it = _bb(o, pos, size, _blob_img(col, i % 3), 'fb_' + key + str(i % 3), alpha=0.9 * fade * min(1, k * 1.6),
                     add=False, roll=(t * 140 + i * 47) % 360)
            if key != 's':
                it['unlit'] = True
                it['emit'] = 1.0
        # glows
        _bb(o, p + d * 1.2, 4.5 * (0.6 + 0.4 * k), _glow_img((255, 190, 80), 1.6), 'gw_fire1', alpha=0.9 * k)
        _bb(o, p + d * L * 0.5, 9.0 * (0.5 + 0.5 * k), _glow_img((255, 120, 30), 2.0), 'gw_fire2', alpha=0.45 * k)
        # warm light pool on the deck / bastion
        Mg = _flat(trans(sd * 6.0, 0.08, p[2] + L * 0.25))
        o.append({'kind': 'quad', 'size': (12.0, L * 0.9), 'm': Mg, 'img': _glow_img((255, 130, 40), 1.4),
                  'tex_key': 'gw_pool', 'alpha': 0.5 * k, 'blend': 'add', 'cast': False})
    return o


def fire_glow_items(t, k, z=30.0):
    """orange glow on the fog wall behind the raised bridge (z = the fog wall's front) + a hot rim of light
    around the raised leaf's silhouette."""
    o = []
    if k <= 0.01:
        return o
    fl = 0.85 + 0.1 * math.sin(t * 23) + 0.06 * math.sin(t * 41 + 1)
    for j, (dz, w, h, y, a) in enumerate(((0.0, 80, 44, 14, 0.9), (4.0, 100, 60, 20, 0.6), (9.0, 120, 80, 26, 0.45))):
        M = trans(0, y, z + dz) @ rot_y(180)
        o.append({'kind': 'quad', 'size': (w, h), 'm': M, 'img': _wash_img((255, 116, 28)), 'tex_key': 'wash_o',
                  'alpha': a * k * fl, 'blend': 'add', 'cast': False})
    for i in range(9):
        x = -28 + i * 7 + 3 * math.sin(t * 1.3 + i)
        y = 4 + 14 * _hash(i, 3) + 1.5 * math.sin(t * 2.1 + i)
        s = 14 + 8 * _hash(i, 5)
        _bb(o, (x, y, z - 1.0), s, _glow_img((255, 140, 40), 1.8), 'gw_fw',
            alpha=0.7 * k * (0.8 + 0.2 * math.sin(t * 7 + i)))
    # rim behind the raised leaf (only shows around its edges)
    for (x, y) in ((-6.5, 6), (6.5, 6), (-6.5, 15), (6.5, 15), (-4, 21.5), (4, 21.5), (0, 22.5)):
        _bb(o, (x, y, 4.0), 9.0, _glow_img((255, 150, 50), 1.6), 'gw_rim',
            alpha=0.75 * k * (0.85 + 0.15 * math.sin(t * 11 + x)))
    return o


def _beam_img(color):
    """soft beam: bright at the source (bottom row), fading along its length, gaussian across"""
    def f():
        W, H = 64, 256
        x = np.linspace(-1, 1, W)
        y = np.linspace(0, 1, H)          # row 0 = far end (dim), last row = source (bright)
        X, Y = np.meshgrid(x, y)
        spread = 0.25 + 0.75 * (1 - Y)
        al = np.exp(-(X / spread) ** 2 * 3.0) * Y ** 1.4
        arr = np.zeros((H, W, 4), np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = color
        arr[..., 3] = (np.clip(al, 0, 1) * 255).astype(np.uint8)
        return Image.fromarray(arr, 'RGBA')
    return _tex(('beam', color), f)


def _beam(p, d, L, w, color, alpha, key):
    """two crossed additive quads along d (no hard end caps)"""
    o = []
    M = trans(*(np.asarray(p, float) + np.asarray(d, float) * L / 2)) @ _align_y(d)
    for r in (0, 90):
        o.append({'kind': 'quad', 'size': (w, L), 'm': M @ rot_y(r), 'img': _beam_img(color), 'tex_key': key,
                  'alpha': alpha, 'blend': 'add', 'cast': False})
    return o


# ================================================================== alarm
def alarm_pulse(t):
    """0..1 envelope of the rotating beacon sweep (peaks ~1.6 x per second)"""
    return 0.5 + 0.5 * math.cos(t * 2 * math.pi * 0.8) ** 2 * 1.0 - 0.0


def _beacon(o, pos, t, alarm, ph=0.0, beams=True):
    x, y, z = pos
    lit = alarm > 0.01
    _cyl(o, I4, 0.42, 0.25, (x, y, z), STEEL_D, seg=12)
    o.append({'kind': 'sphere', 'radius': 0.42, 'm': trans(x, y + 0.35, z) @ scale_m(1, 1.25, 1),
              'color': (255, 40, 30) if lit else (150, 30, 28), 'emit': 0.9 * alarm + 0.15, 'cast': False,
              'alpha': 0.95})
    if not lit:
        return
    yaw = (t * 300.0 + ph) % 360
    for j in (0, 180):
        yr = math.radians(yaw + j)
        d = np.array([math.sin(yr), -0.08, math.cos(yr)])
        p = np.array([x, y + 0.35, z])
        if beams:
            L = 11.0
            M = trans(*(p + d * L / 2)) @ _align_y(-d)
            o += _beam(p, d, L, 3.6, (255, 40, 30), 0.55 * alarm, 'beam_red')
        _bb(o, p + d * 0.45, 1.8, _glow_img((255, 60, 40), 1.4), 'gw_red', alpha=0.95 * alarm)
    _bb(o, (x, y + 0.35, z), 4.5, _glow_img((255, 40, 30), 2.2), 'gw_red2', alpha=0.55 * alarm)


def _alarm_wash(t, alarm, center=(0.0, 0.07, -8.0)):
    o = []
    if alarm <= 0.01:
        return o
    yaw = (t * 300.0) % 360
    M = trans(*center) @ rot_y(-yaw) @ rot_x(-90)
    o.append({'kind': 'quad', 'size': (70.0, 70.0), 'm': M, 'img': _fan_img(), 'tex_key': 'fan',
              'alpha': 0.9 * alarm, 'blend': 'add', 'cast': False})
    return o


# ================================================================== bridge_items
_STATIC = {}


def _bridge_static():
    if 'b' not in _STATIC:
        _STATIC['b'] = _cliff_static() + _gantry_static() + _cannon_static()
    return _STATIC['b']


def bridge_items(angle, t=0.0, fire=0.0, spot=0.0, alarm=0.0, cam=None):
    a = max(0.0, min(90.0, float(angle)))
    out = _cull(_bridge_static(), cam)
    b = _basis(cam)
    if _vis(b, (0, 8, 9), 16):
        out += _xf(_leaf_local(), bridge_deck_m(a))
    if _vis(b, (0, 2.0, -3.0), 11):
        out += _gears(a)
    if _vis(b, (0, 9, 2), 20):
        out += _chain(a, -1) + _chain(a, 1)
    out += _spot_heads(t, spot)
    out += _spot_cones(t, spot)
    _beacon(out, (0.0, GANTRY_TOP + 0.8, GANTRY_Z), t, alarm, ph=90.0)
    out += _alarm_wash(t, alarm)
    out += _turrets(a)
    out += _fire(t, fire, a)
    return out


# ================================================================== tower
def _tower_static():
    ch = []
    o = []
    X0, X1, Z0, Z1 = 8.0, 14.0, -8.0, -2.0
    cx, cz = TOWER_C
    H = BAL_Y - 0.4
    _box(o, I4, (6.8, 0.8, 6.8), (cx, 0.4, cz), CONC_D, bevel=True)
    _box(o, I4, (6.0, H, 6.0), (cx, H / 2, cz), CONC, bevel=False)
    for y in (2.8, 5.6, 8.4, 11.2):
        _box(o, I4, (6.08, 0.1, 6.08), (cx, y, cz), CONC_D, bevel=False, cast=False)
    # vertical corner pilasters
    for sx in (-1, 1):
        for sz in (-1, 1):
            _box(o, I4, (0.6, H, 0.6), (cx + sx * 2.85, H / 2, cz + sz * 2.85), CONC_L, bevel=False)
    # door (-X face), lamp
    _box(o, I4, (0.2, 3.4, 1.9), (X0 - 0.05, 1.7 + 0.8, -4.6), STEEL_D, bevel=True)
    _box(o, I4, (0.3, 0.2, 2.4), (X0 - 0.1, 4.4, -4.6), CONC_D)
    _sph(o, I4, 0.25, (X0 - 0.3, 4.9, -4.6), AMBER_L, emit=1.0, cast=False)
    # slit windows
    for y in (6.5, 10.0):
        _box(o, I4, (0.1, 1.4, 0.5), (X0 - 0.02, y, -5.0), (40, 44, 52), bevel=False, cast=False)
        _box(o, I4, (0.5, 1.4, 0.1), (cx, y, Z1 + 0.02), (40, 44, 52), bevel=False, cast=False)
    # rust streaks under the horn (front face, +Z)
    rng = np.random.default_rng(3)
    for i in range(6):
        x = cx - 2.2 + i * 0.85 + float(rng.uniform(-0.2, 0.2))
        h = float(rng.uniform(2.5, 6.0))
        _box(o, I4, (0.22, h, 0.04), (x, H - h / 2, Z1 + 0.03), _mix(CONC, RUST_D, 0.28), bevel=False, cast=False)
    for i in range(2):
        z = -6.6 + i * 3.1
        h = float(rng.uniform(2.0, 3.5))
        _box(o, I4, (0.04, h, 0.18), (X0 - 0.03, H - h / 2, z), _mix(CONC, RUST_D, 0.25), bevel=False, cast=False)
    # ladder up the +X side
    for y in np.arange(1.0, H, 0.6):
        _box(o, I4, (0.1, 0.08, 1.0), (X1 + 0.25, float(y), -3.2), STEEL_D, bevel=False)
    for dz in (-0.5, 0.5):
        _box(o, I4, (0.12, H, 0.12), (X1 + 0.25, H / 2, -3.2 + dz), STEEL_D, bevel=False)
    ch.append(((cx, 7, cz), 10, o))
    # balcony slab + brackets + rail
    o = []
    bx0, bx1, bz0, bz1 = 6.0, 14.6, -8.6, -1.4
    _box(o, I4, (bx1 - bx0, 0.45, bz1 - bz0), ((bx0 + bx1) / 2, BAL_Y - 0.225, (bz0 + bz1) / 2), CONC_L, bevel=True)
    _box(o, I4, (bx1 - bx0 + 0.1, 0.12, bz1 - bz0 + 0.1), ((bx0 + bx1) / 2, BAL_Y - 0.5, (bz0 + bz1) / 2),
         CONC_D, bevel=False)
    for z in (-7.8, -5.0, -2.2):
        _box(o, I4, (2.4, 0.35, 0.35), (7.0, BAL_Y - 1.3, z), CONC_D, rot=(0, 0, -38), bevel=False)
    for x in (9.0, 12.0):
        _box(o, I4, (0.35, 0.35, 1.6), (x, BAL_Y - 1.2, -1.9), CONC_D, rot=(0, 40, 0), bevel=False)
    RAIL_C = (210, 168, 40)
    POST_C = (70, 76, 84)
    rails = [((6.15, bz0 + 0.1), (6.15, bz1 - 0.1)), ((6.15, bz1 - 0.1), (bx1 - 0.1, bz1 - 0.1)),
             ((6.15, bz0 + 0.1), (8.0, bz0 + 0.1))]
    for (xa, za), (xb, zb) in rails:
        L = math.hypot(xb - xa, zb - za)
        yaw = math.degrees(math.atan2(xb - xa, zb - za))
        mx, mz = (xa + xb) / 2, (za + zb) / 2
        _box(o, I4, (0.16, 0.16, L + 0.16), (mx, BAL_Y + 1.1, mz), RAIL_C, rot=(yaw, 0, 0), bevel=False)
        _box(o, I4, (0.08, 0.08, L), (mx, BAL_Y + 0.55, mz), POST_C, rot=(yaw, 0, 0), bevel=False)
        _box(o, I4, (0.05, 0.25, L), (mx, BAL_Y + 0.12, mz), POST_C, rot=(yaw, 0, 0), bevel=False)   # toe board
        n = max(1, int(L / 1.4))
        for i in range(n + 1):
            x = xa + (xb - xa) * i / n
            z = za + (zb - za) * i / n
            _box(o, I4, (0.12, 1.1, 0.12), (x, BAL_Y + 0.55, z), POST_C, bevel=False)
    ch.append(((10.3, BAL_Y, -5.0), 7, o))
    # cab
    o = []
    cx0, cx1, cz0, cz1 = 8.4, 13.6, -7.6, -2.4
    ccx, ccz = (cx0 + cx1) / 2, (cz0 + cz1) / 2
    _box(o, I4, (cx1 - cx0, 1.1, cz1 - cz0), (ccx, BAL_Y + 0.55, ccz), CONC, bevel=False)
    _box(o, I4, (cx1 - cx0 + 0.1, 0.5, cz1 - cz0 + 0.1), (ccx, 18.15, ccz), CONC_D, bevel=False)
    _box(o, I4, (cx1 - cx0 + 0.8, 0.6, cz1 - cz0 + 0.8), (ccx, 18.7, ccz), CONC_L, bevel=True)       # roof slab
    _box(o, I4, (cx1 - cx0 + 0.9, 0.12, cz1 - cz0 + 0.9), (ccx, 18.42, ccz), CONC_D, bevel=False)
    # interior: lit back core (seen through the glass), floor
    _box(o, I4, (cx1 - cx0 - 0.6, 0.1, cz1 - cz0 - 0.6), (ccx, 15.0, ccz), (90, 80, 70), bevel=False, cast=False)
    for sx in (-1, 1):
        for sz in (-1, 1):
            _box(o, I4, (0.32, 3.0, 0.32), (ccx + sx * (cx1 - cx0) / 2, 16.5, ccz + sz * (cz1 - cz0) / 2), STEEL_D,
                 bevel=False)
    # mullions
    for z in (-5.85, -4.15):
        _box(o, I4, (0.16, 2.9, 0.16), (cx0, 16.45, z), STEEL_D, bevel=False)
    for x in (10.15, 11.85):
        _box(o, I4, (0.16, 2.9, 0.16), (x, 16.45, cz1), STEEL_D, bevel=False)
        _box(o, I4, (0.16, 2.9, 0.16), (x, 16.45, cz0), STEEL_D, bevel=False)
    for z in (-5.85, -4.15):
        _box(o, I4, (0.16, 2.9, 0.16), (cx1, 16.45, z), STEEL_D, bevel=False)
    # console + simple lever silhouette inside (by the -X window)
    _box(o, I4, (0.9, 1.1, 2.6), (9.1, 15.55, -5.0), (70, 76, 84), bevel=True)
    _box(o, I4, (0.12, 1.3, 0.12), (9.25, 16.6, -5.0), STEEL_L, rot=(0, 0, -20), bevel=False)
    _sph(o, I4, 0.17, (9.0, 17.2, -5.0), RED)
    # ceiling lamp
    _box(o, I4, (1.6, 0.12, 0.8), (ccx, 17.85, ccz), (255, 236, 190), emit=1.0, bevel=False, cast=False)
    # roof parapet + compressor + horn mount
    _box(o, I4, (2.4, 1.3, 2.0), (11.6, 19.65, -6.8), (86, 92, 84), bevel=True)
    _cyl(o, I4, 0.45, 1.8, (10.1, 19.9, -7.1), RUST_D, rot=(0, 0, 90), seg=12)
    _cyl(o, I4, 0.12, 2.0, (11.0, 20.1, -5.9), RUST_DD, rot=(0, 90, 0), seg=8)
    _box(o, I4, (1.4, 2.4, 1.4), (HORN_PIVOT[0], 20.0 - 0.1, HORN_PIVOT[2]), (80, 84, 80), bevel=True)
    ch.append(((11, 17, -5), 7, o))
    return ch


def _cab_glass(cab_light):
    o = []
    cx0, cx1, cz0, cz1 = 8.4, 13.6, -7.6, -2.4
    ccx, ccz = (cx0 + cx1) / 2, (cz0 + cz1) / 2
    L = max(0.0, min(1.0, cab_light))
    col = _mix((150, 170, 186), (255, 214, 150), L)
    for (pos, size) in (((cx0, 16.45, ccz), (0.08, 2.9, cz1 - cz0)), ((cx1, 16.45, ccz), (0.08, 2.9, cz1 - cz0)),
                        ((ccx, 16.45, cz0), (cx1 - cx0, 2.9, 0.08)), ((ccx, 16.45, cz1), (cx1 - cx0, 2.9, 0.08))):
        o.append({'kind': 'box', 'size': size, 'm': trans(*pos), 'color': col, 'alpha': 0.55, 'emit': 0.6 * L,
                  'cast': False, 'bevel': False})
    if L > 0.05:
        _bb(o, (ccx, 16.6, ccz), 7.5, _glow_img((255, 200, 120), 2.2), 'gw_cab', alpha=0.25 * L)
    return o


_HORN = {}


def _horn_local():
    if 'h' in _HORN:
        return _HORN['h']
    o = []
    ax = rot_x(90)          # +Y -> +Z  (cylinders / cones along the blowing axis)
    back = rot_x(-90)       # +Y -> -Z  (cone apex pointing back)
    # diaphragm housing + tube
    o.append({'kind': 'rcyl', 'radius': 0.85, 'height': 1.3, 'round': 0.25, 'segments': 20,
              'm': trans(0, 0, -2.4) @ ax, 'color': RUST_D})
    o.append({'kind': 'cyl', 'radius': 0.95, 'height': 0.25, 'segments': 20, 'm': trans(0, 0, -1.8) @ ax,
              'color': RUST_DD})
    o.append({'kind': 'cyl', 'radius': 0.52, 'height': 3.6, 'segments': 18, 'm': trans(0, 0, -0.1) @ ax,
              'color': RUST})
    for z in (-1.2, 0.3, 1.4):
        o.append({'kind': 'cyl', 'radius': 0.6, 'height': 0.22, 'segments': 18, 'm': trans(0, 0, z) @ ax,
                  'color': RUST_DD})
    # flare: long narrow cone + wide short cone (trumpet curve)
    o.append({'kind': 'cone', 'radius': 1.15, 'height': 5.0, 'segments': 24, 'm': trans(0, 0, 3.4) @ back,
              'color': RUST})
    o.append({'kind': 'cone', 'radius': 2.25, 'height': 2.6, 'segments': 28, 'm': trans(0, 0, 4.8) @ back,
              'color': RUST_L})
    # rim + mouth
    o.append({'kind': 'cyl', 'radius': 2.35, 'height': 0.32, 'segments': 28, 'm': trans(0, 0, 6.05) @ ax,
              'color': RUST_D})
    o.append({'kind': 'cyl', 'radius': 2.02, 'height': 0.3, 'segments': 28, 'm': trans(0, 0, 6.08) @ ax,
              'color': (34, 20, 14), 'unlit': True, 'cast': False})
    o.append({'kind': 'cone', 'radius': 1.9, 'height': 2.0, 'segments': 24, 'm': trans(0, 0, 5.2) @ back,
              'color': (22, 14, 10), 'unlit': True, 'cast': False})
    # rust patches on the bell (darker bands)
    o.append({'kind': 'cone', 'radius': 1.75, 'height': 2.6 * 1.75 / 2.25, 'segments': 28,
              'm': trans(0, 0, 4.8 - (2.6 - 2.6 * 1.75 / 2.25) / 2 + 0.0) @ back @ scale_m(1.015, 1, 1.015),
              'color': (140, 62, 30)})
    # mounting saddle + straps
    o.append({'kind': 'box', 'size': (1.2, 1.2, 1.0), 'm': trans(0, -0.7, -0.6), 'color': (80, 84, 80),
              'bevel': True})
    for z in (-1.5, 0.6):
        o.append({'kind': 'box', 'size': (1.3, 0.25, 0.3), 'm': trans(0, -0.35, z), 'color': RUST_DD,
                  'bevel': False})
    # strut from the saddle to the bell
    o.append({'kind': 'box', 'size': (0.22, 0.22, 3.6), 'm': trans(0, -1.0, 2.0) @ rot_x(-12),
              'color': RUST_DD, 'bevel': False})
    _HORN['h'] = o
    return o


def horn_m(t=0.0, horn=0.0):
    """world frame of the horn: origin = pivot, +Z = blowing axis"""
    jx = horn * 0.07 * math.sin(t * 97.0)
    jy = horn * 0.07 * math.sin(t * 131.0 + 1.0)
    return (trans(HORN_PIVOT[0] + jx, HORN_PIVOT[1] + jy, HORN_PIVOT[2]) @ rot_y(HORN_YAW) @ rot_x(-HORN_PITCH)
            @ rot_z(horn * 1.2 * math.sin(t * 83.0)))


def horn_mouth(t=0.0, horn=0.0):
    p = horn_m(t, horn) @ np.array([0, 0, 6.1, 1.0])
    return tuple(round(float(v), 3) for v in p[:3])


def _horn_blast(t, horn):
    o = []
    if horn <= 0.01:
        return o
    M = horn_m(t, 0.0)
    for i in range(3):
        u = (t * 1.6 + i / 3.0) % 1.0
        s = 5.0 * (1.0 + 1.0 * u)
        al = horn * (1 - u) ** 1.1 * min(1.0, u * 8)
        Mq = M @ trans(0, 0, 6.4 + u * 4.5)
        for yy in (0, 180):
            o.append({'kind': 'quad', 'size': (s, s), 'm': Mq @ rot_y(yy), 'img': _ring_img(), 'tex_key': 'ring',
                      'alpha': al, 'cast': False, 'unlit': True})
    # cone of pushed air
    Mc = M @ trans(0, 0, 6.2 + 3.5) @ rot_x(-90)
    o.append({'kind': 'cone', 'radius': 4.2, 'height': 7.0, 'segments': 24, 'm': Mc, 'color': (246, 248, 252),
              'alpha': 0.16 * horn, 'cast': False, 'unlit': True})
    p = M @ np.array([0, 0, 7.0, 1.0])
    _bb(o, p[:3], 7.0, _glow_img((240, 244, 250), 1.6), 'gw_air', alpha=0.35 * horn, add=False)
    return o


def tower_items(t=0.0, horn=0.0, alarm=0.0, cab_light=1.0, cam=None):
    if 't' not in _STATIC:
        _STATIC['t'] = _tower_static()
    out = _cull(_STATIC['t'], cam)
    b = _basis(cam)
    if _vis(b, (11, 18, -5), 6):
        out += _cab_glass(cab_light)
    if _vis(b, (10, 21.5, -2), 7):
        out += _xf(_horn_local(), horn_m(t, horn))
    out += _horn_blast(t, horn)
    _beacon(out, (8.9, 19.1, -2.9), t, alarm, ph=0.0)
    _beacon(out, (13.1, 19.1, -7.1), t, alarm, ph=120.0)
    return out


# ================================================================== lever close-up
LEVER_PIVOT = (9.35, 15.25, -5.0)


def lever_m(k):
    a = 15.0 - 65.0 * max(0.0, min(1.0, k))       # about Z: + tilts toward -X (window); pulled toward +X
    return trans(*LEVER_PIVOT) @ rot_z(a)


def lever_grip(k):
    p = lever_m(k) @ np.array([0, 1.75, 0, 1.0])
    return tuple(round(float(v), 3) for v in p[:3])


_LEV = {}


def lever_items(k):
    if 's' not in _LEV:
        o = []
        # console under the -X window
        _box(o, I4, (1.5, 1.2, 4.2), (9.2, 14.5, -5.0), (72, 80, 76), bevel=True)
        _box(o, I4, (1.7, 0.16, 4.4), (9.25, 15.17, -5.0), (52, 56, 60), bevel=True)
        # sloped control panel with lamps + gauges
        _box(o, I4, (0.9, 0.12, 1.4), (8.75, 15.45, -6.3), (60, 66, 72), rot=(0, 0, 28), bevel=True)
        for i, c in enumerate(((255, 60, 40), (90, 230, 110), (255, 190, 40), (255, 60, 40))):
            _sph(o, I4, 0.08, (8.78, 15.55, -6.8 + i * 0.33), c, emit=0.9, cast=False)
        for z in (-3.6, -3.0):
            _cyl(o, I4, 0.24, 0.08, (8.72, 15.5, z), (232, 232, 220), rot=(0, 0, 62), seg=16)
            _box(o, I4, (0.02, 0.03, 0.2), (8.76, 15.53, z), BLACK, rot=(0, 0, 62), bevel=False)
        # lever housing (slot box) with hazard plate
        _box(o, I4, (0.9, 0.35, 0.7), (LEVER_PIVOT[0], 15.35, LEVER_PIVOT[2]), (40, 44, 50), bevel=True)
        _quad(o, _flat(trans(LEVER_PIVOT[0], 15.53, LEVER_PIVOT[2] + 0.55)), (1.0, 0.36), _tex_hazard(4, 256, 64),
              'haz4', decal=True)
        # window wall: low wall, frame, mullions, (no glass: sky shows through)
        _box(o, I4, (0.3, 1.6, 7.0), (8.25, 14.7, -5.0), CONC, bevel=False)
        _box(o, I4, (0.35, 0.3, 7.0), (8.25, 15.55, -5.0), STEEL_D, bevel=False)
        _box(o, I4, (0.35, 0.6, 7.0), (8.25, 18.1, -5.0), STEEL_D, bevel=False)
        for z in (-7.5, -5.85, -4.15, -2.5):
            _box(o, I4, (0.3, 3.0, 0.22), (8.25, 16.6, z), STEEL_D, bevel=False)
        # ceiling + side walls
        _box(o, I4, (6.0, 0.3, 7.0), (11.0, 18.45, -5.0), (110, 108, 100), bevel=False)
        _box(o, I4, (1.6, 0.1, 0.8), (10.6, 18.28, -5.0), (255, 236, 190), emit=1.0, bevel=False, cast=False)
        _box(o, I4, (6.0, 4.6, 0.3), (11.0, 16.1, -7.75), (120, 116, 106), bevel=False)
        _box(o, I4, (6.0, 4.6, 0.3), (11.0, 16.1, -2.25), (120, 116, 106), bevel=False)
        _box(o, I4, (6.0, 0.2, 7.0), (11.0, 13.8, -5.0), (84, 80, 74), bevel=False)
        _LEV['s'] = o
    out = list(_LEV['s'])
    M = lever_m(k)
    out.append({'kind': 'cyl', 'radius': 0.34, 'height': 0.5, 'segments': 16, 'm': trans(*LEVER_PIVOT) @ rot_x(90),
                'color': STEEL_L})
    out.append({'kind': 'box', 'size': (0.26, 1.7, 0.26), 'm': M @ trans(0, 0.85, 0), 'color': STEEL_L,
                'bevel': True})
    out.append({'kind': 'rcyl', 'radius': 0.2, 'height': 0.75, 'round': 0.08, 'segments': 16,
                'm': M @ trans(0, 1.75, 0) @ rot_x(90), 'color': (200, 30, 26)})
    out.append({'kind': 'box', 'size': (0.36, 0.16, 0.36), 'm': M @ trans(0, 0.12, 0), 'color': SAFETY_Y,
                'bevel': True})
    return out


# ================================================================== plaza + town
HOUSE_WALLS = [(118, 138, 160), (170, 160, 140), (150, 108, 100), (124, 140, 120), (196, 186, 160),
               (110, 118, 136), (176, 150, 112), (140, 150, 158)]
HOUSE_ROOFS = [(60, 64, 74), (98, 60, 50), (70, 78, 86), (84, 52, 46), (54, 62, 70)]


def _gable(out, M, W, D, wh, k, roof, wall):
    """simple gable roof, ridge along X, on a frame whose origin is the wall-top centre"""
    h = D / 2 * k
    p = math.degrees(math.atan(k))
    s = D / math.sqrt(2)
    out.append({'kind': 'box', 'size': (W, s, s), 'color': tuple(wall), 'bevel': False,
                'm': M @ scale_m(1, k, 1) @ rot_x(45)})
    sl = (D / 2) / math.cos(math.radians(p))
    for sd in (1, -1):
        c = np.array([0, h / 2 + 0.22, sd * D / 4 + sd * 0.15])
        out.append({'kind': 'box', 'size': (W + 0.8, 0.4, sl + 0.8), 'color': tuple(roof), 'bevel': True,
                    'm': M @ mat_trs(tuple(c), (0, sd * p, 0))})
    return h


def _window(o, M, x, y, w, h, lit, trim=(226, 222, 210)):
    _box(o, M, (w + 0.4, h + 0.4, 0.16), (x, y, 0.04), trim, bevel=False)
    gc = WARM_WIN if lit else DARK_WIN
    _box(o, M, (w, h, 0.16), (x, y, 0.1), gc, bevel=False, cast=False, emit=0.85 if lit else 0.0)
    _box(o, M, (0.12, h, 0.1), (x, y, 0.2), trim, bevel=False, cast=False)
    _box(o, M, (w, 0.12, 0.1), (x, y + h * 0.12, 0.2), trim, bevel=False, cast=False)


def _town_house(o, cx, gy, fz, W, D, wh, wall, roof, seed, door=True):
    M = trans(cx, gy, fz)
    rng = np.random.default_rng(seed)
    _box(o, M, (W, wh, D), (0, wh / 2, -D / 2), wall, bevel=False)
    _box(o, M, (W + 0.2, 0.7, D + 0.2), (0, 0.35, -D / 2), _shade(wall, 0.75), bevel=False)
    _box(o, M, (W + 0.2, 0.3, D + 0.2), (0, wh - 0.15, -D / 2), (226, 222, 210), bevel=False)
    _gable(o, M @ trans(0, wh, -D / 2), W, D, wh, 0.85, roof, wall)
    if rng.uniform() < 0.6:
        cxx = float(rng.uniform(-W / 3, W / 3))
        _box(o, M, (1.1, 3.4, 1.1), (cxx, wh + 1.6, -D * 0.65), (120, 84, 70), bevel=False)
    storeys = 2 if wh > 7.5 else 1
    ncol = 3 if W > 8.5 else 2
    dcol = int(rng.integers(0, ncol))
    for s in range(storeys):
        for c in range(ncol):
            x = -W / 2 + W * (c + 0.5) / ncol
            if s == 0 and c == dcol and door:
                _box(o, M, (1.7, 3.6, 0.2), (x, 1.8 + 0.3, 0.06), _shade(wall, 0.55), bevel=False)
                _box(o, M, (2.2, 0.3, 0.8), (x, 4.2, 0.4), (226, 222, 210), bevel=False)
                continue
            y = 2.9 + s * 3.6
            _window(o, M, x, y, 1.5, 1.8, rng.uniform() < 0.65)


TERRACES = 5


def _town_static():
    ch = []
    # terraces: slab + retaining wall per row
    for i in range(TERRACES):
        fz = -62.0 - 16.0 * i
        gy = 6.5 * i
        o = []
        if i == 0:
            _box(o, I4, (180, 2.0, 16), (0, -1.0, fz - 5.0), GRASS_D, bevel=False)
        else:
            _box(o, I4, (180, 6.5, 16), (0, gy - 3.25, fz - 5.0), GRASS_D, bevel=False)
            _box(o, I4, (180, 6.5, 0.8), (0, gy - 3.25, fz + 3.0), (128, 126, 122), bevel=False)
            _box(o, I4, (180, 0.35, 1.0), (0, gy + 0.1, fz + 3.0), (150, 148, 142), bevel=False)
        # a stair up the middle (descends toward +Z onto the row below)
        if i > 0:
            for st in range(10):
                top = gy - 6.5 + (st + 1) * 0.65
                _box(o, I4, (3.2, 0.65, 0.8), (0, top - 0.325, fz + 3.4 + (10 - st) * 0.72 - 0.36),
                     (150, 148, 142), bevel=False)
        ch.append(((0, gy, fz - 4), 92, o))
        rng = np.random.default_rng(100 + i)
        x = -92.0 + float(rng.uniform(0, 4))
        j = 0
        while x < 90:
            W = float(rng.uniform(7.0, 10.5))
            if i == 0 and x < -14.0 and x + W > -26.0:
                x = -14.0          # the family house occupies x -25.5..-14.5 on the first row
                continue
            if x < 2.6 and x + W > -2.6:
                x = 2.6            # the central stair
                continue
            cx = x + W / 2
            o = []
            wh = float(rng.choice([6.5, 7.8, 9.6]))
            D = float(rng.uniform(7, 9))
            wall = HOUSE_WALLS[int(rng.integers(0, len(HOUSE_WALLS)))]
            roof = HOUSE_ROOFS[int(rng.integers(0, len(HOUSE_ROOFS)))]
            _town_house(o, cx, gy, fz - float(rng.uniform(0, 1.2)), W, D, wh, wall, roof, seed=1000 * i + j)
            ch.append(((cx, gy + 5, fz - D / 2), max(W, D) * 0.75 + 4, o))
            x += W + float(rng.uniform(0.8, 2.6))
            j += 1
    # hill behind
    o = []
    for k in range(4):
        top = 30.0 + 9.0 * k
        _box(o, I4, (300, top + 10, 40), (0, top - (top + 10) / 2, -158 - k * 40), _shade(GRASS_D, 0.9 - k * 0.07),
             bevel=False, cast=False)
    rng = np.random.default_rng(9)
    for k in range(60):
        row = k % 3
        x = float(rng.uniform(-120, 120))
        z = -142.0 - row * 40 - float(rng.uniform(0, 6))
        h = float(rng.uniform(6, 12))
        o.append({'kind': 'cone', 'radius': h * 0.3, 'height': h, 'segments': 8,
                  'm': trans(x, 30.0 + 9.0 * row + h / 2 - 0.5, z), 'color': (52, 70, 58), 'cast': False})
    ch.append(((0, 20, -170), 140, o))
    # family house (detailed)
    o = []
    _family_house(o)
    ch.append(((-20, 5, -66), 10, o))
    return ch


FAM_X, FAM_Z = -20.0, -62.0


def _family_house(o):
    M = trans(FAM_X, 0, FAM_Z)
    W, D, wh = 11.0, 9.0, 8.6
    wall = (126, 150, 172)
    trim = (236, 232, 222)
    _box(o, M, (W, wh, D), (0, wh / 2, -D / 2), wall, bevel=False)
    _box(o, M, (W + 0.3, 0.8, D + 0.3), (0, 0.4, -D / 2), (110, 112, 116), bevel=False)
    _box(o, M, (W + 0.3, 0.35, D + 0.3), (0, wh - 0.18, -D / 2), trim, bevel=False)
    # clapboard lines
    for y in np.arange(1.4, wh - 0.4, 0.75):
        _box(o, M, (W + 0.04, 0.06, 0.04), (0, float(y), 0.01), _shade(wall, 0.86), bevel=False, cast=False)
    _gable(o, M @ trans(0, wh, -D / 2), W, D, wh, 0.9, (78, 60, 56), wall)
    _box(o, M, (1.3, 4.0, 1.3), (3.2, wh + 2.2, -D * 0.6), (120, 80, 66), bevel=False)
    # porch + steps + door
    _box(o, M, (4.4, 0.5, 2.4), (0, 0.25, 1.2), (150, 146, 140), bevel=False)
    _box(o, M, (3.4, 0.25, 0.8), (0, 0.125, 2.8), (140, 136, 130), bevel=False)
    _box(o, M, (2.9, 5.0, 0.2), (0, 3.0, 0.05), trim, bevel=False)
    _box(o, M, (2.3, 4.5, 0.2), (0, 2.75, 0.13), (150, 46, 40), bevel=False)
    _box(o, M, (1.5, 1.0, 0.06), (0, 3.6, 0.25), (255, 206, 130), emit=0.7, bevel=False, cast=False)
    _sph(o, M, 0.15, (0.8, 2.5, 0.3), (230, 190, 80))
    # porch roof + posts
    _box(o, M, (5.0, 0.3, 2.8), (0, 5.8, 1.3), trim, bevel=True)
    for sx in (-1, 1):
        _box(o, M, (0.25, 5.3, 0.25), (sx * 2.2, 3.0, 2.5), trim, bevel=False)
    # porch lamp
    _box(o, M, (0.35, 0.5, 0.35), (1.75, 4.6, 0.3), (50, 50, 50), bevel=False)
    _sph(o, M, 0.2, (1.75, 4.5, 0.5), AMBER_L, emit=1.0, cast=False)
    # windows with shutters + flower box
    for x in (-3.8, 3.8):
        _window(o, M, x, 3.0, 1.9, 2.1, True, trim)
        for sd in (-1, 1):
            _box(o, M, (0.55, 2.3, 0.14), (x + sd * 1.35, 3.0, 0.08), (60, 78, 96), bevel=False)
        _box(o, M, (2.3, 0.45, 0.5), (x, 1.75, 0.35), WOOD, bevel=False)
        for f in range(4):
            _sph(o, M, 0.24, (x - 0.8 + f * 0.53, 2.1, 0.4), ((220, 90, 80), (240, 200, 70))[f % 2])
    for x in (-3.0, 0.0, 3.0):
        _window(o, M, x, 6.6, 1.5, 1.7, x != 0.0, trim)
    # mailbox + little fence
    _box(o, M, (0.15, 1.3, 0.15), (4.8, 0.65, 2.6), (60, 60, 60), bevel=False)
    _box(o, M, (0.5, 0.5, 0.9), (4.8, 1.5, 2.6), (40, 80, 120), bevel=True)


def _plaza_static():
    ch = []
    # paving: slab + texture tiles (x -30..30, z -60..-1.2)
    o = []
    _box(o, I4, (60, 2.0, 58.8), (0, -1.0, -30.6), (112, 114, 118), bevel=False)
    _box(o, I4, (60, 2.0, 1.2), (-0, -1.0, -0.6 - 0.0), (112, 114, 118), bevel=False)
    ch.append(((0, 0, -30), 45, o))
    for ix in range(4):
        for iz in range(4):
            o = []
            x = -22.5 + 15 * ix
            z = -1.2 - 7.35 - 14.7 * iz
            _quad(o, _flat(trans(x, 0.004, z)), (15.0, 14.7), _tex_pave(), 'pave', decal=True)
            ch.append(((x, 0, z), 11, o))
    # grass ground at the sides, cliff top rail
    o = []
    for sd in (-1, 1):
        _box(o, I4, (60, 2.0, 62), (sd * 60, -0.98, -30), GRASS, bevel=False)
    ch.append(((0, 0, -30), 95, o))
    for sd in (-1, 1):
        o = []
        x0, x1 = 13.5, 60.0
        xm = sd * (x0 + x1) / 2
        _box(o, I4, (x1 - x0, 0.12, 0.12), (xm, 1.1, -0.5), (200, 160, 40), bevel=False)
        _box(o, I4, (x1 - x0, 0.08, 0.08), (xm, 0.6, -0.5), (70, 76, 84), bevel=False)
        for k in range(int((x1 - x0) / 2.5) + 1):
            _box(o, I4, (0.12, 1.1, 0.12), (sd * (x0 + k * 2.5), 0.55, -0.5), (70, 76, 84), bevel=False)
        ch.append(((xm, 0.5, -0.5), 25, o))
    # yellow chain barrier
    o = []
    posts = [-18.0 + 4.0 * i for i in range(10)]
    for x in posts:
        _cyl(o, I4, 0.22, 1.25, (x, 0.625, BARRIER_Z), HAZ_Y, seg=12)
        for y in (0.35, 0.85):
            _cyl(o, I4, 0.235, 0.18, (x, y, BARRIER_Z), HAZ_K, seg=12)
        _cyl(o, I4, 0.4, 0.15, (x, 0.075, BARRIER_Z), (60, 60, 60), seg=12)
        _sph(o, I4, 0.26, (x, 1.27, BARRIER_Z), HAZ_Y)
    for a, b in zip(posts[:-1], posts[1:]):
        n = 13
        for k in range(n):
            u = (k + 0.5) / n
            x = a + (b - a) * u
            y = 1.08 - 0.42 * 4 * u * (1 - u)
            dy = -0.42 * 4 * (1 - 2 * u) / (b - a)
            ang = math.degrees(math.atan(dy))
            M = trans(x, y, BARRIER_Z) @ rot_z(90 + ang) @ rot_y(90 * (k % 2))
            o.append({'kind': 'box', 'size': (0.09, 0.36, 0.2), 'm': M, 'color': YELLOW_CHAIN, 'bevel': True,
                      'emit': 0.12})
    # small warning plates on the middle span
    ch.append(((0, 0.7, BARRIER_Z), 19, o))
    # amber lamp posts
    o = []
    for (x, z) in LAMPS:
        _cyl(o, I4, 0.35, 0.5, (x, 0.25, z), (50, 54, 60), seg=12)
        _cyl(o, I4, 0.15, 8.6, (x, 4.5, z), (50, 54, 60), seg=10)
        _box(o, I4, (1.6, 0.18, 0.18), (x, 8.7, z), (50, 54, 60))
        for sd in (-1, 1):
            _box(o, I4, (0.6, 0.45, 0.6), (x + sd * 0.75, 8.45, z), (50, 54, 60))
            _box(o, I4, (0.45, 0.12, 0.45), (x + sd * 0.75, 8.18, z), AMBER_L, emit=1.0, cast=False, bevel=False)
    ch.append(((0, 4, -30), 40, o))
    # benches + bollards + a lifebuoy stand
    o = []
    for (x, z, yaw) in ((-22, -12, 90), (22, -12, -90), (-22, -38, 90), (22, -38, -90), (-8, -44, 0), (8, -44, 0)):
        Mb = trans(x, 0, z) @ rot_y(yaw)
        _box(o, Mb, (3.2, 0.2, 0.9), (0, 0.85, 0), WOOD)
        _box(o, Mb, (3.2, 0.7, 0.15), (0, 1.35, -0.45), WOOD, rot=(0, -10, 0))
        for sx in (-1.3, 1.3):
            _box(o, Mb, (0.15, 0.85, 0.9), (sx, 0.42, 0), (50, 54, 60), bevel=False)
    for sd in (-1, 1):
        for xx in (16.0, 20.0, 24.0, 28.0):
            x, z = sd * xx, -3.2
            _cyl(o, I4, 0.3, 0.95, (x, 0.475, z), (44, 46, 50), seg=12)
            _cyl(o, I4, 0.31, 0.16, (x, 0.75, z), HAZ_Y, seg=12)
    ch.append(((0, 0.5, -25), 36, o))
    return ch


LAMPS = [(-15.0, -12.0), (15.0, -12.0), (-15.0, -34.0), (15.0, -34.0), (-26.0, -52.0), (26.0, -52.0)]


def _lamp_glows():
    o = []
    for (x, z) in LAMPS:
        for sd in (-1, 1):
            _bb(o, (x + sd * 0.75, 8.0, z), 2.6, _glow_img(AMBER, 1.8), 'gw_amber', alpha=0.7)
        o.append({'kind': 'quad', 'size': (11.0, 11.0), 'm': _flat(trans(x, 0.03, z)),
                  'img': _glow_img((255, 150, 60), 1.6), 'tex_key': 'gw_pool_a', 'alpha': 0.22, 'blend': 'add',
                  'cast': False})
    for sd in (-1, 1):
        x = sd * GANTRY_X - sd * 0.35
        _bb(o, (x, 8.9, GANTRY_Z + 2.2), 3.4, _glow_img(AMBER, 1.6), 'gw_amber2', alpha=0.85)
        o.append({'kind': 'quad', 'size': (12.0, 16.0), 'm': _flat(trans(sd * 3.0, 0.05, -2.5)),
                  'img': _glow_img((255, 150, 60), 1.4), 'tex_key': 'gw_pool_a', 'alpha': 0.2, 'blend': 'add',
                  'cast': False})
    return o


def plaza_items(t=0.0, cam=None):
    if 'p' not in _STATIC:
        _STATIC['p'] = _plaza_static() + _town_static()
    out = _cull(_STATIC['p'], cam)
    out += _lamp_glows()
    return out


# ================================================================== landmarks + cameras
BRIDGE = {
    'lip_down': (0.0, 0.0, 19.2),
    'hinge': (0.0, 0.0, 0.6),
    'yellow_line': (0.0, 0.0, SAFETY_Z),
    'barrier': (0.0, 0.0, BARRIER_Z),
    'toby_wait': (-1.6, 0.0, -23.0),
    'mom_spot': (-1.6, 0.0, -24.2),
    'eli_land': (0.6, 0.0, -6.0),
    'tower_rail': (6.75, BAL_Y, -4.6),
    'cab': (11.4, BAL_Y, -5.0),
    'house_front': (FAM_X, 0.0, FAM_Z + 2.6),
    'plaza_center': (0.0, 0.0, -30.0),
    'horn_mouth': horn_mouth(),
    'cannon_l': (-CANNON[0], 0.0, CANNON[2]),
    'cannon_r': (CANNON[0], 0.0, CANNON[2]),
    'family_spots': [(FAM_X - 2.3, 0.0, FAM_Z + 2.7), (FAM_X + 2.2, 0.0, FAM_Z + 2.9), (FAM_X - 0.1, 0.0, FAM_Z + 4.0)],
}
BRIDGE['yaw'] = {'lip_down': 0.0, 'hinge': 0.0, 'yellow_line': 0.0, 'toby_wait': 0.0, 'mom_spot': 0.0,
                 'eli_land': 0.0, 'tower_rail': -90.0, 'cab': -90.0, 'house_front': 0.0,
                 'family_spots': [6.0, -6.0, 0.0]}

CAMS = {
    'horn_low': {'pos': (4.0, 3.0, 22.0), 'target': (11.9, 22.9, -3.9), 'fov': 40},
    'bridge_wide': {'pos': (-22.0, 14.0, 48.0), 'target': (2.0, 8.0, -16.0), 'fov': 52},
    'gears_close': {'pos': (-19.0, 6.0, -11.0), 'target': (-6.4, 2.4, -3.6), 'fov': 50},
    'plaza_high': {'pos': (6.0, 15.0, -17.0), 'target': (0.6, 0.6, -6.0), 'fov': 46},
    'barrier_medium': {'pos': (-0.6, 3.2, -9.0), 'target': (-1.6, 3.4, -23.5), 'fov': 40},
    'rail_up': {'pos': (-4.0, 1.5, -15.0), 'target': (6.4, 17.4, -4.8), 'fov': 34},
    'lip_side': {'pos': (-28.0, 5.0, 20.5), 'target': (0.0, 4.5, 19.0), 'fov': 48},
    'family': {'pos': (FAM_X + 1.0, 4.0, FAM_Z + 24.0), 'target': (FAM_X, 4.2, FAM_Z + 2.0), 'fov': 42},
    'fire_wide': {'pos': (0.0, 8.0, -28.0), 'target': (0.0, 6.0, 14.0), 'fov': 55},
    'lip_close': {'pos': (2.0, 6.5, 1.0), 'target': (0.0, 9.0, 18.0), 'fov': 36},
    'flash_wide': {'pos': (-26.0, 9.0, -4.0), 'target': (0.0, 5.0, 18.0), 'fov': 50},
    'deck_rise': {'pos': (0.0, 3.6, 40.0), 'target': (0.0, 5.5, 10.0), 'fov': 52},
    'lever_close': {'pos': (12.7, 16.9, -2.7), 'target': (9.3, 16.0, -5.2), 'fov': 44},
}
