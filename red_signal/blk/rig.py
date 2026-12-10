"""rig.py - R6 blocky avatar: head (+2D face decal), torso (two halves, so it can split open), 2 arms, 2 legs,
accessories. Pose with a plain dict, every frame, deterministically.

    a = Avatar('noah')                 # cast key or style dict (see cast.py)
    a.pose({'pos': (0, 0, 0), 'yaw': 0, 'face': 'panic', **walk(t)})
    p, fwd = a.mouth()                 # world mouth point + facing vector (breath)
    a.ear('l') a.hand('r') a.head_pos() a.chest()  # world points
    a.hold(obj, 'r')                   # parent a prop to the right hand (prop +Z = along the fist, out of the arm)

Conventions: Z up; yaw 0 faces -Y; yaw 90 faces +X (counter-clockwise from above). Angles in degrees.
'r' / 'l' = the character's OWN right / left. Facing the camera (yaw 0) the character's right is screen-LEFT (-X).
Body frame: feet z=0, hips z=2, shoulders z=4, head centre z=4.6, top 5.2. Torso 2x1x2, limbs 1x1x2.

POSE KEYS (all optional; missing keys fall back to the defaults below):
  pos (x,y,z) feet; yaw; pitch (+ tips the whole body forward about the feet); roll (+ tips toward its right);
  lift (extra z); scale (x style scale); bend (+ upper body leans forward at the hips); twist (upper body yaw);
  head_yaw (+ turns toward its LEFT, i.e. counter-clockwise), head_pitch (+ looks down), head_roll (+ toward its right shoulder);
  arm_r / arm_l: (fwd, side[, twist]) fwd 0 hanging, 90 straight forward, 180 straight up, -40 swung back,
                 side + swings outward; leg_r / leg_l: (fwd, side) or fwd number;
  face (faces.FACES), mouth (None or 0..3 talk frame), blink 0..1, look (dx, dy),
  fill 0..2 (face/skin self-light so faces read at night), split 0..1 (torso halves open like doors),
  hidden (bool).
"""
import math
import bpy
from . import core as C
from . import faces as FA
from .cast import style_of

DEFAULT = dict(pos=(0, 0, 0), yaw=0.0, pitch=0.0, roll=0.0, lift=0.0, scale=1.0, bend=0.0, twist=0.0,
               head_yaw=0.0, head_pitch=0.0, head_roll=0.0, arm_r=(0, 0), arm_l=(0, 0), leg_r=(0, 0), leg_l=(0, 0),
               face=None, mouth=None, blink=0.0, look=(0, 0), fill=0.0, split=0.0, hidden=False)

R = math.radians
BEV = 0.07


def _darker(c, k=0.8):
    return tuple(int(v * k) for v in c[:3])


class Avatar:
    def __init__(self, style, name=None, blob=True):
        st = style_of(style)
        self.st = st
        self.name = name or st['name']
        n = self.name
        self.alive = st.get('alive', True)
        self.root = C.empty(n)
        self.hips = C.empty(n + '.hips', self.root, (0, 0, 2))
        self.neck = C.empty(n + '.neck', self.hips, (0, 0, 2))
        self.sh = {'r': C.empty(n + '.sh_r', self.hips, (-1.5, 0, 1.5)), 'l': C.empty(n + '.sh_l', self.hips, (1.5, 0, 1.5))}
        self.hp = {'r': C.empty(n + '.hip_r', self.root, (-0.5, 0, 2)), 'l': C.empty(n + '.hip_l', self.root, (0.5, 0, 2))}
        # torso halves hinge at their outer back edge so split opens them like a pair of doors
        self.half = {'r': C.empty(n + '.tor_r', self.hips, (-1.0, 0.5, 0)), 'l': C.empty(n + '.tor_l', self.hips, (1.0, 0.5, 0))}
        sh = st['shirt']
        C.box(n + '.torso_r', (1.0, 1.0, 2.0), sh, (0.5, -0.5, 1.0), self.half['r'], BEV)
        C.box(n + '.torso_l', (1.0, 1.0, 2.0), sh, (-0.5, -0.5, 1.0), self.half['l'], BEV)
        # head
        # per-avatar skin material: its emission tracks pose 'fill' exactly like the face decal does
        self.skin_m = C.mat(st['skin'], name=n + '.skin')
        self.head = C.box(n + '.head', (1.24, 1.2, 1.2), self.skin_m, (0, 0, 0.6), self.neck, 0.22)
        self.face_mat = C.image_mat(FA.face_image(st.get('face', 'neutral'), st['skin'], fem=st.get('fem', False)),
                                    n + '.face_m')
        self.face = C.textured_quad(n + '.face', 0.98, 0.98, self.face_mat, self.head, (0, -0.605, -0.02))
        # arms / legs
        hand = st.get('hand', self.skin_m)
        if hand == st['skin']:
            hand = self.skin_m
        for s in 'rl':
            C.box(n + '.arm_' + s, (0.98, 0.98, 1.62), st['sleeve'], (0, 0, -0.29), self.sh[s], BEV)
            C.box(n + '.hand_' + s, (0.96, 0.96, 0.42), hand, (0, 0, -1.29), self.sh[s], BEV)
            foot = st['skin'] if st.get('barefoot') else st['shoes']
            C.box(n + '.leg_' + s, (0.99, 0.99, 1.6), st['pants'], (0, 0, -0.8), self.hp[s], BEV)
            if st.get('barefoot'):
                C.box(n + '.foot_' + s, (0.9, 0.98, 0.4), foot, (0, 0, -1.8), self.hp[s], BEV)
            else:
                C.box(n + '.foot_' + s, (1.02, 1.1, 0.42), foot, (0, -0.05, -1.79), self.hp[s], BEV)
        for acc in st.get('acc', ()):
            ACC[acc[0]](self, *acc[1:])
        self.blob = None
        if blob:     # soft contact shadow on the ground under the feet (real shadow maps are off by default)
            bm = C._MAT.get('blob_m') or C.image_mat(C.blob_image(), 'blob_m', alpha=True)
            C._MAT['blob_m'] = bm
            self.blob = C.textured_quad(n + '.blob', 3.2, 2.4, bm, None, (0, 0, 0), rot=(-90, 0, 0))
            self.blob.rotation_mode = 'XYZ'
        self.ribs = None
        self._face_key = None
        self.p = dict(DEFAULT)
        self.pose({})

    # ------------------------------------------------------------------ attaching
    def on_torso(self, size, color, loc, rot=(0, 0, 0), bev=0.05, name='acc'):
        """Box in hips space (z 0..2 = torso), parented to the torso half its centre lies in."""
        side = 'r' if loc[0] <= 0 else 'l'
        piv = self.half[side].location
        l = (loc[0] - piv[0], loc[1] - piv[1], loc[2] - piv[2])
        return C.box(self.name + '.' + name, size, color, l, self.half[side], bev, rot)

    def on_head(self, size, color, loc, rot=(0, 0, 0), bev=0.05, name='acc'):
        """Box in head space (origin = head centre, face toward -Y)."""
        return C.box(self.name + '.' + name, size, color, loc, self.head, bev, rot)

    def on_arm(self, side, size, color, loc, bev=0.05, name='acc'):
        return C.box(self.name + '.' + name + side, size, color, loc, self.sh[side], bev)

    def on_leg(self, side, size, color, loc, bev=0.05, name='acc'):
        return C.box(self.name + '.' + name + side, size, color, loc, self.hp[side], bev)

    def hold(self, o, side='r', offset=(0, 0, -1.3), rot=(0, 0, 0)):
        """Parent a prop to the fist. Prop local frame = arm frame: -Z runs down the arm out of the fist."""
        o.parent = self.sh[side]
        o.location = offset
        o.rotation_mode = 'XYZ'
        o.rotation_euler = [R(a) for a in rot]
        return o

    # ------------------------------------------------------------------ posing
    def pose(self, p):
        q = dict(DEFAULT)
        q.update(p)
        self.p = q
        C.show(self.root, not q['hidden'])
        if q['hidden'] and self.blob is not None:
            C.show(self.blob, False)
        if q['hidden']:
            return
        st = self.st
        sc = st.get('scale', 1.0) * q['scale']
        x, y, z = q['pos']
        self.root.location = (x, y, z + q['lift'])
        self.root.rotation_euler = (R(q['pitch']), R(-q['roll']), R(q['yaw']))
        self.root.scale = (sc, sc, sc)
        if self.blob is not None:
            C.show(self.blob, q['pitch'] == 0 and q['roll'] == 0 and q['lift'] < 3)
            k = sc * max(0.3, 1 - max(0.0, q['lift']) / 3.0)
            self.blob.location = (x, y, z + 0.03)
            self.blob.rotation_euler = (math.radians(90), 0, R(q['yaw']))
            self.blob.scale = (k, k, k)
        self.hips.rotation_euler = (R(q['bend']), 0, R(q['twist']))
        self.neck.rotation_euler = (R(q['head_pitch']), R(-q['head_roll']), R(q['head_yaw']))
        for s, sgn in (('r', 1), ('l', -1)):
            a = q['arm_' + s]
            a = (a, 0) if isinstance(a, (int, float)) else a
            tw = a[2] if len(a) > 2 else 0
            self.sh[s].rotation_mode = 'ZYX'
            self.sh[s].rotation_euler = (R(-a[0]), R(sgn * a[1]), R(tw))
            g = q['leg_' + s]
            g = (g, 0) if isinstance(g, (int, float)) else g
            self.hp[s].rotation_mode = 'ZYX'
            self.hp[s].rotation_euler = (R(-g[0]), R(sgn * g[1]), 0)
        sp = q['split']
        self.half['r'].rotation_euler = (0, 0, R(-100 * sp))
        self.half['l'].rotation_euler = (0, 0, R(100 * sp))
        face = q['face'] or st.get('face', 'neutral')
        key = (face, q['mouth'], q['blink'], tuple(q['look']))
        if key != self._face_key:
            self.face_mat.node_tree.nodes['TEX'].image = FA.face_image(face, st['skin'], q['mouth'], q['blink'], q['look'],
                                                                       fem=st.get('fem', False))
            self._face_key = key
        self.face_mat.node_tree.nodes['BSDF'].inputs['Emission Strength'].default_value = 0.6 * q['fill']
        b = self.skin_m.node_tree.nodes['Principled BSDF']
        b.inputs['Emission Color'].default_value = C.lin(st['skin']) + (1,)
        b.inputs['Emission Strength'].default_value = 0.6 * q['fill']

    # ------------------------------------------------------------------ world points (call after pose)
    def _w(self, o, local):
        bpy.context.view_layer.update()
        from mathutils import Vector
        return o.matrix_world @ Vector(local)

    def mouth(self):
        """(world mouth point just in front of the face, world facing unit vector)."""
        bpy.context.view_layer.update()
        M = self.head.matrix_world
        from mathutils import Vector
        p = M @ Vector((0, -0.7, -0.22))
        f = (M.to_3x3() @ Vector((0, -1, 0))).normalized()
        return p, f

    def ear(self, side='l'):
        return self._w(self.head, (0.66 if side == 'l' else -0.66, 0.05, 0.0))

    def eye(self, side='l'):
        return self._w(self.head, (0.2 if side == 'l' else -0.2, -0.62, 0.05))

    def head_pos(self):
        return self._w(self.head, (0, 0, 0))

    def chest(self):
        return self._w(self.hips, (0, 0, 1.2))

    def hand(self, side='r'):
        return self._w(self.sh[side], (0, 0, -1.4))

    def foot(self, side='r'):
        return self._w(self.hp[side], (0, 0, -1.9))


# =========================================================================== accessories
def _beanie(a, col, fold=None):
    fold = fold or _darker(col, 0.85)
    a.on_head((1.34, 1.3, 0.5), col, (0, 0.02, 0.48), bev=0.16, name='beanie')
    a.on_head((1.38, 1.34, 0.24), fold, (0, 0.02, 0.24), bev=0.08, name='beanie_fold')
    a.on_head((0.3, 0.3, 0.2), fold, (0, 0.02, 0.78), bev=0.08, name='beanie_nub')


def _cap(a, col, band=(30, 30, 36), badge=(232, 190, 80)):
    """Peaked conductor cap; the brim shades the eyes."""
    a.on_head((1.36, 1.34, 0.42), col, (0, 0.04, 0.6), bev=0.08, name='cap')
    a.on_head((1.3, 1.3, 0.18), band, (0, 0.04, 0.36), bev=0.04, name='cap_band')
    a.on_head((1.3, 0.62, 0.07), _darker(band, 0.6), (0, -0.82, 0.34), rot=(-12, 0, 0), bev=0.02, name='cap_brim')
    a.on_head((0.24, 0.06, 0.18), badge, (0, -0.69, 0.58), bev=0.02, name='cap_badge')


def _earflap(a, col, fur=(236, 226, 206)):
    a.on_head((1.34, 1.32, 0.46), col, (0, 0.02, 0.5), bev=0.14, name='hat')
    a.on_head((1.4, 1.38, 0.2), fur, (0, 0.02, 0.3), bev=0.08, name='hat_fur')
    for s in (-1, 1):
        a.on_head((0.16, 0.66, 0.78), col, (s * 0.7, 0.04, -0.06), bev=0.06, name='flap')
        a.on_head((0.18, 0.5, 0.14), fur, (s * 0.7, 0.04, -0.46), bev=0.05, name='flap_fur')


def _hardhat(a, col):
    a.on_head((1.3, 1.3, 0.42), col, (0, 0.02, 0.62), bev=0.18, name='hardhat')
    a.on_head((1.5, 1.52, 0.08), col, (0, -0.02, 0.42), bev=0.03, name='hardhat_brim')


def _hair(a, col, kind='short'):
    if kind == 'short':
        a.on_head((1.3, 1.28, 0.3), col, (0, 0.04, 0.56), bev=0.1, name='hair')
        a.on_head((1.3, 0.3, 0.9), col, (0, 0.5, 0.15), bev=0.08, name='hair_back')
    elif kind == 'bald':   # old man: fringe round the sides and back
        a.on_head((1.3, 0.4, 0.42), col, (0, 0.46, 0.06), bev=0.1, name='hair_back')
        for s in (-1, 1):
            a.on_head((0.14, 0.7, 0.42), col, (s * 0.64, 0.1, 0.08), bev=0.05, name='hair_side')
    elif kind == 'long':
        a.on_head((1.32, 1.3, 0.32), col, (0, 0.04, 0.56), bev=0.1, name='hair')
        a.on_head((1.36, 0.4, 1.6), col, (0, 0.48, -0.28), bev=0.1, name='hair_back')
    elif kind == 'long_fem':   # reads as long from the FRONT: swept bangs, face-framing sides, locks over the shoulders
        a.on_head((1.36, 1.34, 0.32), col, (0, 0.03, 0.58), bev=0.1, name='hair')
        a.on_head((0.86, 0.14, 0.22), col, (0.16, -0.66, 0.48), rot=(0, -8, 0), bev=0.06, name='hair_bangs')
        for s in (-1, 1):
            a.on_head((0.2, 0.9, 1.25), col, (s * 0.72, -0.08, -0.05), bev=0.08, name='hair_side')
            a.on_head((0.42, 0.16, 0.85), col, (s * 0.64, -0.72, -0.95), bev=0.07, name='hair_lock')
        a.on_head((1.4, 0.42, 1.9), col, (0, 0.5, -0.4), bev=0.1, name='hair_back')


def _moustache(a, col):
    a.on_head((0.62, 0.1, 0.14), col, (0, -0.64, -0.2), bev=0.04, name='moustache')


def _beard(a, col):
    a.on_head((1.0, 0.12, 0.34), col, (0, -0.62, -0.44), bev=0.05, name='beard')


def _parka(a, col, fur=(206, 194, 170), zip_col=None):
    """Puffy parka: bulk panels, zipper, pockets, fur-trimmed hood down on the back."""
    zc = zip_col or _darker(col, 0.6)
    a.on_torso((2.08, 1.1, 0.4), _darker(col, 0.9), (0, 0, 0.18), name='hem')
    a.on_torso((0.1, 0.06, 1.9), zc, (0, -0.53, 1.0), bev=0.02, name='zip')
    for s in (-1, 1):
        a.on_torso((0.6, 0.06, 0.45), _darker(col, 0.82), (s * 0.55, -0.53, 0.6), bev=0.03, name='pocket')
    a.on_torso((1.7, 0.7, 0.5), col, (0, 0.62, 1.85), rot=(-15, 0, 0), bev=0.15, name='hood')
    a.on_torso((1.9, 0.5, 0.3), fur, (0, 0.55, 2.12), rot=(-10, 0, 0), bev=0.12, name='hood_fur')
    for s in 'rl':
        a.on_arm(s, (1.04, 1.04, 0.22), _darker(col, 0.85), (0, 0, -1.02), name='cuff')


def _puffer(a, col):
    """Quilted puffer: horizontal ribs on torso and sleeves."""
    for i, z in enumerate((0.35, 0.85, 1.35, 1.82)):
        a.on_torso((2.06, 1.08, 0.3), C.mix(col, (255, 255, 255), 0.08) if i % 2 else col, (0, 0, z), bev=0.12, name='quilt')
    for s in 'rl':
        for z in (-0.1, -0.6):
            a.on_arm(s, (1.05, 1.05, 0.3), col, (0, 0, z), bev=0.12, name='quilt')


def _jacket(a, col, collar=None):
    collar = collar or _darker(col, 0.75)
    a.on_torso((0.08, 0.06, 1.9), _darker(col, 0.6), (0, -0.53, 1.0), bev=0.02, name='zip')
    a.on_torso((2.0, 1.08, 0.3), collar, (0, 0, 1.9), bev=0.1, name='collar')
    for s in (-1, 1):
        a.on_torso((0.55, 0.06, 0.18), _darker(col, 0.7), (s * 0.55, -0.53, 1.35), bev=0.02, name='flap')


def _coat(a, col, button=(214, 176, 74)):
    """Long double-breasted conductor coat with tails over the thighs."""
    a.on_torso((0.06, 0.06, 1.9), _darker(col, 0.6), (0, -0.53, 1.0), bev=0.0, name='seam')
    for s in (-1, 1):
        for z in (0.5, 1.0, 1.5):
            a.on_torso((0.16, 0.08, 0.16), button, (s * 0.38, -0.54, z), bev=0.03, name='btn')
    a.on_torso((2.04, 1.06, 0.2), (24, 22, 26), (0, 0, 0.3), bev=0.03, name='belt')
    a.on_torso((1.9, 1.04, 0.3), _darker(col, 0.8), (0, 0, 1.92), bev=0.1, name='collar')
    tail = C.box(a.name + '.coat_tail', (2.06, 1.08, 1.0), col, (0, 0, -0.5), a.hips, 0.05)
    a.on_torso((0.1, 0.12, 0.14), (200, 30, 30), (0.6, -0.54, 1.62), bev=0.02, name='pin')
    return tail


def _vest(a, col=(255, 110, 20), stripe=(214, 220, 226)):
    """Neon safety vest over the shirt, two reflective bands. Split-safe (panels live on each torso half)."""
    for s in (-1, 1):
        a.on_torso((0.62, 0.06, 1.9), col, (s * 0.69, -0.53, 1.0), bev=0.02, name='vest_f')
        a.on_torso((1.02, 0.06, 1.9), col, (s * 0.5, 0.53, 1.0), bev=0.02, name='vest_b')
        a.on_torso((0.06, 1.0, 1.9), col, (s * 1.03, 0, 1.0), bev=0.02, name='vest_s')
        for z in (0.55, 1.25):
            a.on_torso((0.64, 0.08, 0.14), stripe, (s * 0.69, -0.55, z), bev=0.0, name='refl')
            a.on_torso((1.02, 0.08, 0.14), stripe, (s * 0.5, 0.55, z), bev=0.0, name='refl_b')


def _backpack(a, col, roll=(110, 70, 50)):
    a.on_torso((1.7, 0.9, 1.9), col, (0, 0.95, 1.05), bev=0.14, name='pack')
    a.on_torso((1.2, 0.3, 0.7), _darker(col, 0.8), (0, 1.48, 0.8), bev=0.08, name='pack_pocket')
    a.on_torso((1.9, 0.6, 0.6), roll, (0, 0.95, 2.25), rot=(0, 90, 0), bev=0.2, name='bedroll')
    for s in (-1, 1):
        a.on_torso((0.22, 0.08, 1.8), _darker(col, 0.6), (s * 0.55, -0.54, 1.05), bev=0.02, name='strap')


def _scarf(a, col, stripe=None):
    stripe = stripe or (240, 236, 226)
    a.on_torso((1.7, 1.22, 0.42), col, (0, -0.02, 2.06), bev=0.14, name='scarf')
    a.on_torso((0.42, 0.18, 1.0), col, (0.42, -0.6, 1.5), rot=(0, 6, 0), bev=0.06, name='scarf_tail')
    for z in (1.25, 1.55):
        a.on_torso((0.44, 0.2, 0.08), stripe, (0.42, -0.61, z), bev=0.0, name='scarf_str')


def _mittens(a, col):
    for s in 'rl':
        a.on_arm(s, (1.04, 1.04, 0.5), col, (0, 0, -1.3), bev=0.14, name='mitten')
        a.on_arm(s, (0.34, 0.4, 0.3), col, (0, -0.55, -1.2), bev=0.1, name='thumb')


def _gloves(a, col):
    for s in 'rl':
        a.on_arm(s, (1.0, 1.0, 0.46), col, (0, 0, -1.3), bev=0.08, name='glove')


def _belt(a, col=(40, 30, 24)):
    a.on_torso((2.04, 1.06, 0.18), col, (0, 0, 0.12), bev=0.03, name='belt')


ACC = dict(beanie=_beanie, cap=_cap, earflap=_earflap, hardhat=_hardhat, hair=_hair, moustache=_moustache,
           beard=_beard, parka=_parka, puffer=_puffer, jacket=_jacket, coat=_coat, vest=_vest, backpack=_backpack,
           scarf=_scarf, mittens=_mittens, gloves=_gloves, belt=_belt)


# =========================================================================== motion helpers (return pose dicts)
def _s(x):
    return math.sin(x)


def idle(t, amt=1.0):
    """Breathing idle: tiny chest rise, arm sway, occasional blink."""
    b = _s(t * 2.4)
    return dict(bend=1.5 * amt * b, arm_r=(2 * b * amt, 4), arm_l=(-2 * b * amt, 4), head_pitch=-1 + 1.5 * b * amt,
                blink=blink(t))


def blink(t, period=3.3, seed=0.0):
    """Deterministic blink value 0..1 (closed for ~0.12 s every period)."""
    u = ((t + seed) % period) / period * period
    return 1.0 if u < 0.12 else 0.0


def walk(t, speed=1.0, swing=32):
    ph = t * 2 * math.pi * 1.1 * speed
    s = _s(ph)
    return dict(leg_r=(swing * s, 0), leg_l=(-swing * s, 0), arm_r=(-swing * 0.9 * s, 5), arm_l=(swing * 0.9 * s, 5),
                lift=0.08 * abs(_s(ph)), bend=4, blink=blink(t))


def sprint(t, speed=1.0):
    """Crisp R6 sprint loop (about 1.8 strides / s at speed 1). Move pos at ~16 studs/s to match."""
    ph = t * 2 * math.pi * 1.8 * speed
    s = _s(ph)
    return dict(leg_r=(58 * s, 0), leg_l=(-58 * s, 0), arm_r=(-75 * s + 15, 8), arm_l=(75 * s + 15, 8),
                lift=0.28 * abs(_s(ph)), bend=16 + 3 * abs(s), head_pitch=-10, blink=0.0)


def mimic_stand(t, jitter=0.0):
    """Perfectly still, arms dead straight. jitter > 0 adds rare one-frame head twitches."""
    tw = 0.0
    if jitter > 0:
        k = int(t * 30)
        tw = jitter * (6 if (k * 7919) % 97 == 0 else 0)
    return dict(arm_r=(0, 0), arm_l=(0, 0), leg_r=(0, 0), leg_l=(0, 0), head_roll=tw, blink=0.0)


def mimic_walk(t, speed=1.0, step=1.0 / 6):
    """Stiff stop-motion walk: legs swing on a quantised clock (6 poses / s), arms rigid, no bob."""
    tq = math.floor(t / step) * step
    s = _s(tq * 2 * math.pi * 0.9 * speed)
    return dict(leg_r=(20 * s, 0), leg_l=(-20 * s, 0), arm_r=(0, 0), arm_l=(0, 0), lift=0.0, bend=0.0, blink=0.0)


def skid(u):
    """Braking skid, u 0..1 (0 = running, 1 = stopped leaning back)."""
    return dict(bend=-14 * u, pitch=-8 * u, leg_r=(40 * u, 0), leg_l=(-15 * u, 0), arm_r=(50 * u, 40 * u),
                arm_l=(50 * u, 40 * u), head_pitch=-6 * u)


def reach(side='r', u=1.0, up=0.0, out=0.0):
    """Arm stretched out forward (up tilts it, out swings it outward). Merge with other keys."""
    return {'arm_' + side: (u * (90 + up), out * u), 'bend': 10 * u}


def fall(u, forward=True):
    """Topple flat over u 0..1 (pivot at feet). Body lies along the ground at u=1."""
    e = u * u * (3 - 2 * u)
    return dict(pitch=(88 if forward else -88) * e, arm_r=(150 * e, 20 * e), arm_l=(150 * e, 20 * e), lift=0.5 * e)


def kneel(u):
    """Drop to one knee, u 0..1."""
    return dict(lift=-1.0 * u, leg_r=(90 * u, 0), leg_l=(-80 * u, 0), bend=12 * u)


def sit(u=1.0):
    """Sit on a seat: legs straight forward. Put pos z = seat_top - 1.5 (hips rest on the seat)."""
    return dict(leg_r=(90 * u, 4), leg_l=(90 * u, 4), bend=-4 * u)


def point(side='r', up=0.0, out=0.0):
    """Rigid point (arm straight forward + up/out degrees)."""
    return {'arm_' + side: (90 + up, out), 'arm_' + ('l' if side == 'r' else 'r'): (0, 2)}


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def ramp(t, t0, t1):
    """0 before t0, 1 after t1, smooth between."""
    return ease((t - t0) / max(1e-6, t1 - t0))


def lerp(a, b, u):
    if isinstance(a, (tuple, list)):
        return tuple(x + (y - x) * u for x, y in zip(a, b))
    return a + (b - a) * u


def face_to(src, dst):
    """Yaw (deg) that makes a character at src face the point dst."""
    return math.degrees(math.atan2(dst[0] - src[0], -(dst[1] - src[1])))
