"""fx.py - effects, every one a pure function of time (no caches): any frame renders on its own.
    beam = PhoneBeam("beam")                                      ; beam.update(origin, target, k=1, face=0, push=0, haze=1)  (Apartment 4B)

    snow = Snow(center=(0, 10, 6), half=(14, 20, 8), n=1500)      ; snow.update(t[, center])
    br   = Breath('noah_br')                                        ; br.follow(t, avatar, vel=(0,0,0), k=1)
    sm   = Smoke('dad_ear')                                         ; sm.update(t, origin, k=1)  or sm.follow(t, avatar, 'l')
    sp   = Sparks('rail_sparks')                                    ; sp.update(t, origin, k=1, vel=(0,0,0))
    rc   = RibCrawler(avatar)                                       ; avatar.pose({**crawler_pose(t), ...}); rc.update(t, fan)
    pa   = PaleArms(loc=(0, 20, 0))                                 ; pa.update(rise, grab)  -> hand points
    sh   = SnowHole(loc=(0, 20, 0))                                 ; sh.update(open_u, seal_u)
    ts   = TieSnap(rail.ties, times)                                ; ts.update(t)
Living characters breathe; Breath.follow() does nothing (hides) for avatars with alive=False (mimics).
"""
import math
import numpy as np
import bpy
from mathutils import Vector
from . import core as C
from .core import Cloud, cloud_mat, mat


def hrand(k, salt=0.0):
    """Vectorised deterministic hash -> [0, 1)."""
    k = np.asarray(k, np.float64)
    x = np.sin(k * 12.9898 + salt * 78.233 + 0.5) * 43758.5453
    return x - np.floor(x)


# ============================================================================= upward snow
class Snow:
    """Flakes drifting UP through a box (center +- half). speed = rise studs/s. Flakes wrap top -> bottom."""

    def __init__(self, center=(0, 10, 6), half=(14, 20, 8), n=1500, speed=0.9, size=0.07, seed=1, name='snow',
                 color=(236, 242, 255), emit=0.8, sway=0.35):
        self.c = np.array(center, float); self.h = np.array(half, float)
        self.n, self.speed, self.sway = n, speed, sway
        rng = np.random.default_rng(seed)
        self.u = rng.random((n, 3))
        self.sz = size * rng.uniform(0.5, 1.5, n)
        self.sp = speed * rng.uniform(0.7, 1.3, n)
        self.ph = rng.uniform(0, 2 * math.pi, n)
        self.cl = Cloud(name, n, cloud_mat(color, emit, name + '_m'), 'cube', seed)

    def update(self, t, center=None, cam=None, near=2.0):
        """cam: camera object or point; flakes closer than `near` fade out (no giant flakes over the lens)."""
        c = self.c if center is None else np.array(center, float)
        h = self.h
        z = (self.u[:, 2] + self.sp * t / (2 * h[2])) % 1.0
        x = self.u[:, 0] * 2 - 1
        y = self.u[:, 1] * 2 - 1
        P = np.stack([c[0] + x * h[0] + self.sway * np.sin(t * 0.9 + self.ph),
                      c[1] + y * h[1] + self.sway * 0.6 * np.cos(t * 0.7 + self.ph * 1.3),
                      c[2] - h[2] + z * 2 * h[2]], 1)
        a = np.clip(np.minimum(z, 1 - z) / 0.08, 0, 1)
        sz = self.sz
        if cam is not None:
            cp = np.array(cam.location if hasattr(cam, 'location') else cam, float)
            dist = np.linalg.norm(P - cp, axis=1)
            k = np.clip((dist - near * 0.6) / (near * 0.4), 0, 1)
            a = a * k
            sz = np.where(k > 0, sz, 0.0)
        self.cl.set(P, sz, a)


# ============================================================================= breath
class Breath:
    """White breath puffs from a mouth. period: s between exhales (2.2 calm, 0.6 sprinting). strength scales size."""

    def __init__(self, name='breath', seed=0, period=2.2, life=1.4, blobs=6, strength=1.0, color=(236, 240, 248)):
        self.period, self.life, self.blobs, self.strength = period, life, blobs, strength
        self.ne = int(math.ceil(life / period)) + 1
        self.n = self.ne * blobs
        self.seed = seed
        self.cl = Cloud(name, self.n, cloud_mat(color, 1.1, 'breath_m'), 'ico', seed)

    def update(self, t, origin, fwd, vel=(0, 0, 0), k=1.0, period=None, strength=None):
        """origin/fwd: mouth point + facing now. vel: character velocity (puffs stay behind in the world)."""
        per = period or self.period
        st = (strength or self.strength) * k
        o = np.array(origin, float); f = np.array(fwd, float); v = np.array(vel, float)
        f[2] = f[2] * 0.3 - 0.12                  # exhale goes out level / slightly down, whatever the head pitch
        f = f / max(1e-6, np.linalg.norm(f))
        i_now = math.floor((t + self.seed * 0.37) / per)
        P = np.zeros((self.n, 3)); S = np.zeros(self.n); A = np.zeros(self.n)
        idx = 0
        for e in range(self.ne):
            i = i_now - e
            te = i * per - self.seed * 0.37
            age = t - te
            for b in range(self.blobs):
                if 0 <= age < self.life and st > 0:
                    r = hrand(i * 31 + b, self.seed + 1.0)
                    r2 = hrand(i * 17 + b, self.seed + 2.0)
                    r3 = hrand(i * 7 + b, self.seed + 3.0)
                    dl = age - b * 0.05
                    if dl > 0:
                        out = 1.3 * (1 - math.exp(-dl * 2.6)) * (0.5 + 0.8 * r)
                        side = np.cross(f, (0, 0, 1))
                        P[idx] = (o + f * out + side * (r2 - 0.5) * 0.45 * dl
                                  + np.array((0, 0, 0.12 * dl + 0.1 * (r3 - 0.5))) - v * age)
                        S[idx] = st * (0.1 + 0.36 * min(1.0, dl / 0.8)) * (0.7 + 0.6 * r3)
                        A[idx] = 0.62 * min(1.0, dl / 0.1) * (1 - age / self.life) ** 1.4
                idx += 1
        self.cl.set(P, S, A)

    def follow(self, t, avatar, vel=(0, 0, 0), k=1.0, period=None, strength=None):
        if not avatar.alive or avatar.p.get('hidden'):
            self.cl.set(np.zeros((self.n, 3)), np.zeros(self.n), np.zeros(self.n))
            return
        p, f = avatar.mouth()
        self.update(t, p, f, vel, k, period, strength)


# ============================================================================= ear smoke
class Smoke:
    """Thin slow grey smoke curl (mimic tell). rate puffs/s, life s."""

    def __init__(self, name='smoke', n=40, rate=12.0, seed=0, color=(150, 152, 158)):
        self.n, self.rate, self.seed = n, rate, seed
        self.life = n / rate
        self.cl = Cloud(name, n, cloud_mat(color, 0.25, 'smoke_m'), 'ico', seed)

    def update(self, t, origin, k=1.0, side=(1, 0, 0), up=(0, 0, 1)):
        o = np.array(origin, float); sd = np.array(side, float); u = np.array(up, float)
        i_now = math.floor(t * self.rate)
        j = np.arange(self.n)
        i = i_now - j
        age = t - i / self.rate
        r = hrand(i, self.seed)
        curl = np.sin(age * 2.2 + r * 6) * 0.12 * age
        P = (o[None] + u[None] * (0.32 * age)[:, None] + sd[None] * (0.18 * age + 0.03)[:, None]
             + np.cross(sd, u)[None] * curl[:, None])
        S = (0.05 + 0.09 * age) * k
        A = 0.5 * np.clip(age / 0.3, 0, 1) * np.clip(1 - age / self.life, 0, 1) * (k > 0)
        self.cl.set(P, S, A)

    def follow(self, t, avatar, ear='l', k=1.0):
        bpy.context.view_layer.update()
        M = avatar.head.matrix_world.to_3x3()
        sd = M @ Vector((1 if ear == 'l' else -1, 0, 0))
        self.update(t, avatar.ear(ear), k, tuple(sd.normalized()), tuple((M @ Vector((0, 0, 1))).normalized()))


# ============================================================================= sparks
class Sparks:
    """Bright orange sparks thrown off a point (rails). rate per s; ballistic; life ~0.35 s."""

    def __init__(self, name='sparks', n=80, rate=160.0, life=0.4, seed=0, color=(255, 150, 40)):
        self.n, self.rate, self.life, self.seed = n, rate, life, seed
        self.cl = Cloud(name, n, cloud_mat(color, 40.0, 'spark_m'), 'cube', seed, stretch=(1, 1, 3.0))

    def update(self, t, origin, k=1.0, vel=(0, 0, 0), spread=1.0, back=(0, 1, 0)):
        o = np.array(origin, float); v = np.array(vel, float); b = np.array(back, float)
        i_now = math.floor(t * self.rate)
        j = np.arange(self.n)
        i = i_now - j
        age = t - i / self.rate
        on = (age < self.life) & (hrand(i, self.seed + 9) < k)
        r1, r2, r3 = hrand(i, self.seed), hrand(i, self.seed + 1), hrand(i, self.seed + 2)
        V = np.stack([(r1 - 0.5) * 10 * spread, b[1] * (3 + 6 * r2), 3 + 6 * r3], 1) + b[None] * 0
        P = o[None] + V * age[:, None] + np.array((0, 0, -16.0)) * (0.5 * age ** 2)[:, None] - v[None] * age[:, None]
        S = np.where(on, 0.06 * (1 - age / self.life) + 0.02, 0.0)
        self.cl.set(P, S, on.astype(float))


# ============================================================================= rib crawler
class RibCrawler:
    """Adds 12 pale rib legs (6 per side, two segments each) to an Avatar (sams_dad). They grow out of the
    split chest. Use with crawler_pose(t) on the avatar and update(t, fan) every frame (fan 0..1)."""

    def __init__(self, avatar, n_side=6, length=3.4, color=(236, 230, 214)):
        self.a = avatar
        self.ribs = []
        self.len = length
        for s in (-1, 1):
            for i in range(n_side):
                z = 0.35 + i * (1.4 / (n_side - 1))
                piv = C.empty('%s.rib%d%d' % (avatar.name, int(s > 0), i), avatar.hips, (s * 0.2, -0.2, z), 'QUATERNION')
                C.box(piv.name + '_u', (0.2, 0.2, length * 0.55), color, (0, 0, -length * 0.275), piv, 0.05)
                knee = C.empty(piv.name + '_k', piv, (0, 0, -length * 0.55), 'QUATERNION')
                C.box(piv.name + '_l', (0.16, 0.16, length * 0.6), color, (0, 0, -length * 0.3), knee, 0.05)
                C.box(piv.name + '_tip', (0.1, 0.1, 0.35), color, (0, 0, -length * 0.6 - 0.15), knee, 0.03)
                self.ribs.append((piv, knee, s, i, n_side))
        self.update(0, 0)

    def update(self, t, fan, scuttle=1.0, speed=1.0):
        for piv, knee, s, i, n in self.ribs:
            if fan <= 0.01:
                C.show(piv, False)
                continue
            C.show(piv, True)
            ph = t * 2 * math.pi * 3.2 * speed + i * 1.7 + (0 if s > 0 else math.pi)
            spread = math.radians(12 + 66 * fan)
            splay = math.radians((i - (n - 1) / 2) * 16 + 10 * scuttle * math.sin(ph))
            lift = 0.25 * scuttle * max(0.0, math.sin(ph + 1.2))
            # hips space: +-X sideways, -Y = out of the chest (= down when the body lies face-down), Z = spine
            d = Vector((s * math.sin(spread) * math.cos(splay), -math.cos(spread) + lift, math.sin(splay) * 0.8))
            q = d.normalized().to_track_quat('-Z', 'Z' if abs(d.z) < 0.9 else 'X')
            piv.rotation_quaternion = q
            piv.scale = (1, 1, max(0.05, fan))
            # lower segment stabs out of the chest direction (toward the ground), slightly outward
            d2 = Vector((s * 0.3, -1.0 + 0.4 * lift, math.sin(splay) * 0.3)).normalized()
            d2 = d.normalized().lerp(d2, fan).normalized()
            knee.rotation_quaternion = (q.inverted() @ d2.to_track_quat('-Z', 'Z'))


def crawler_pose(t, speed=1.0, jitter=1.0):
    """Sam's dad on all ribs: torso horizontal face-down above the rails, limbs wrenched backward, head up."""
    j = jitter * (0.06 * math.sin(t * 61) + 0.04 * math.sin(t * 37))
    return dict(pitch=90, lift=2.6 + j, bend=0, head_pitch=-75, arm_r=(-140, 35), arm_l=(-140, 35),
                leg_r=(-55, 20), leg_l=(-55, 20), split=1.0, face='void')


# ============================================================================= pale arms from the snow
class PaleArms:
    """Two long pale blocky arms that burst up out of the snow at loc (x, y, ground z) and clamp shut.
    update(rise 0..1, grab 0..1, sink 0..1) -> [left hand point, right hand point] (world)."""

    def __init__(self, loc=(0, 20, 0), gap=1.4, length=7.0, color=(222, 228, 236), name='pale'):
        self.loc = Vector(loc); self.len = length
        self.arms = []
        for s in (-1, 1):
            root = C.empty('%s_arm%d' % (name, int(s > 0)), None, (loc[0] + s * gap / 2, loc[1], loc[2]), 'XYZ')
            C.box(root.name + '_a', (0.62, 0.62, length), color, (0, 0, -length / 2), root, 0.05)
            hand = C.box(root.name + '_hand', (0.95, 0.55, 0.8), color, (0, 0, 0.4), root, 0.08)
            fingers = []
            for k in range(4):
                f = C.empty(root.name + '_f%d' % k, root, (-0.39 + k * 0.26, -0.3, 0.85), 'XYZ')
                C.box(f.name + '_m', (0.16, 0.16, 1.6), color, (0, 0, 0.75), f, 0.03)
                fingers.append(f)
            self.arms.append((root, fingers, s))
        self.update(0, 0)

    def update(self, rise, grab, sink=0.0):
        out = []
        for root, fingers, s in self.arms:
            z = self.loc.z - 1.6 + (self.len * 0.55) * rise - (self.len * 0.6) * sink
            root.location.z = z
            root.rotation_euler = (math.radians(-8 * rise), math.radians(-s * 6 * (1 - grab)), 0)
            for f in fingers:
                f.rotation_euler = (math.radians(-120 * grab), 0, 0)
            out.append(root.matrix_world @ Vector((0, -0.6, 1.2)))
        bpy.context.view_layer.update()
        return out


# ============================================================================= snow hole / seal
class SnowHole:
    """A broken patch of snow at loc: dark hole + chunks. open_u grows it; seal_u closes it to flat clean snow."""

    def __init__(self, loc=(0, 20, 0), radius=2.0, seed=4, name='snowhole'):
        self.loc = loc
        self.root = C.empty(name, None, loc, 'XYZ')
        self.hole = C.MB().cyl(radius, 0.1, (0, 0, 0), mat((8, 10, 16), 1.0), n=10).build(name + '_dark', self.root, (0, 0, 0.02))
        rng = np.random.default_rng(seed)
        cb = C.MB()
        for k in range(14):
            a = k / 14 * 2 * math.pi + rng.uniform(-0.2, 0.2)
            r = radius * rng.uniform(0.95, 1.3)
            cb.box((rng.uniform(0.5, 1.1), rng.uniform(0.5, 1.1), rng.uniform(0.3, 0.7)),
                   (math.cos(a) * r, math.sin(a) * r, 0.2), mat((214, 224, 242), 0.9),
                   rot=tuple(rng.uniform(-30, 30, 3)), bev=0.1)
        self.chunks = cb.build(name + '_chunks', self.root)
        self.cap = C.MB().cyl(radius * 1.4, 0.06, (0, 0, 0), mat((220, 230, 246), 0.9), n=12).build(
            name + '_seal', self.root, (0, 0, 0.04))
        self.update(0, 0)

    def update(self, open_u, seal_u=0.0):
        o = max(0.0, min(1.0, open_u)) * (1 - max(0.0, min(1.0, seal_u)))
        C.show(self.root, open_u > 0.001)
        self.hole.scale = (o, o, 1)
        self.chunks.scale = (0.6 + 0.4 * open_u, 0.6 + 0.4 * open_u, max(0.02, o))
        self.cap.scale = (seal_u, seal_u, 1)


# ============================================================================= snapping ties
class TieSnap:
    """ties: rail_line(...).ties; times: snap time per tie (s). Halves kick up into a V + splinters."""

    def __init__(self, ties, times, name='splinters'):
        self.ties, self.times = ties, list(times)
        self.sp = Cloud(name, 20 * len(ties), cloud_mat((150, 110, 70), 0.1, 'splinter_m'), 'cube', 3, stretch=(1, 1, 4))

    def update(self, t):
        P, S, A = [], [], []
        for (a, b, y), ts in zip(self.ties, self.times):
            age = t - ts
            u = 0.0 if age < 0 else min(1.0, age / 0.12)
            for o, sgn in ((a, -1), (b, 1)):
                o.rotation_mode = 'XYZ'
                o.rotation_euler = (math.radians(8 * u * sgn), math.radians(sgn * 28 * u), math.radians(sgn * 6 * u))
                o.location.z = 0.5 + 0.35 * u
            k = np.arange(20)
            r1, r2, r3 = hrand(k + y * 3, 1), hrand(k + y * 3, 2), hrand(k + y * 3, 3)
            ag = max(0.0, age)
            on = (age >= 0) & (age < 0.9)
            V = np.stack([(r1 - 0.5) * 8, (r2 - 0.5) * 4, 4 + 5 * r3], 1)
            pos = np.array((0, y, 0.8)) + V * ag + np.array((0, 0, -14.0)) * 0.5 * ag * ag
            pos[:, 2] = np.maximum(pos[:, 2], 0.7)
            P.append(pos); S.append(np.full(20, 0.12 if on else 0.0)); A.append(np.ones(20))
        self.sp.set(np.vstack(P), np.concatenate(S), np.concatenate(A))


# ============================================================================= Apartment 4B: phone flashlight
class PhoneBeam:
    """Leo's phone flashlight: a narrow white SPOT light (casts the only shadows in the dark), a faint fake
    volumetric cone, and an optional soft screen glow that lights his face from below.

        beam = fx.PhoneBeam('beam')                       # in build()
        beam.update(origin, target, k=1.0, face=0.0)      # in pose(t); k 0 = off (phone died)
    haze=0 hides the fake beam cone (use it when the camera sits at/behind the phone: POV shots).
    origin: the phone (e.g. leo.hand('r') or a point 0.3 in front of it); target: what the beam lands on.
    face 0..1: screen glow placed at `face_at` (default: 0.6 above + 0.4 behind origin) for under-lit close-ups."""

    def __init__(self, name='phone_beam', spot=26.0, energy=1600.0, cone=True, cone_len=9.0):
        from . import sets
        self.spot = C.light(name, 'SPOT', (0, 0, 0), energy, (236, 242, 255), spot=spot, blend=0.35, radius=0.04,
                            shadow=True)
        self.e0 = energy
        self.cone = None
        if cone:
            self.cone = sets._light_cone(name + '_cone', cone_len, 0.05, cone_len * math.tan(math.radians(spot / 2)),
                                         (220, 230, 255), 0.07, apex_fade=0.35)
            self.cone.rotation_mode = 'QUATERNION'
        self.glow = C.light(name + '_screen', 'POINT', (0, 0, 0), 0.0, (200, 220, 255), radius=0.3, shadow=False)

    def update(self, origin, target, k=1.0, face=0.0, face_at=None, push=0.0, haze=1.0):
        """push: move the emitter this far toward the target first (use ~0.5 when origin is a fist centre, or the
        hand box shadows the whole beam)."""
        o, tg = Vector(origin), Vector(target)
        d = tg - o
        if push:
            o = o + d.normalized() * push
            d = tg - o
        self.spot.location = o
        self.spot.rotation_quaternion = d.to_track_quat('-Z', 'Y')
        self.spot.data.energy = self.e0 * k
        self.spot.hide_render = k <= 1e-4
        if self.cone is not None:
            self.cone.location = o
            self.cone.rotation_quaternion = (-d).to_track_quat('Z', 'Y')
            C.show(self.cone, k * haze > 1e-4)
            C.set_glow(self.cone.active_material, 0.07 * k * haze)
        fa = Vector(face_at) if face_at is not None else o + Vector((0, 0, 0.6)) - d.normalized() * 0.4
        self.glow.location = fa
        self.glow.data.energy = 40.0 * face
        self.glow.hide_render = face <= 1e-4
