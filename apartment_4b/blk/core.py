"""core.py - scene reset, colours, materials, mesh building, objects, cameras, lights, particle clouds.

World: Z up, metres-ish "studs" (an R6 avatar is 5.2 tall). Characters face -Y at yaw 0.
Colours: (r, g, b) 0-255 sRGB everywhere; converted to linear for Blender here.
"""
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Quaternion, Matrix, Euler

FPS = 30
W, H = 1080, 1920


# ----------------------------------------------------------------------------- scene
def _try(obj, attr, val):
    try:
        setattr(obj, attr, val)
    except Exception:
        pass


def reset(samples=2, res_pct=100):
    """Empty scene with the film's render settings (EEVEE, 1080x1920, 30 fps)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _MAT.clear(); _MESH.clear(); _TMPL.clear()
    sc = bpy.context.scene
    r = sc.render
    r.engine = 'BLENDER_EEVEE'
    r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, res_pct
    r.fps = FPS
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.film_transparent = False
    ee = sc.eevee
    ee.taa_render_samples = samples
    for a, v in (('use_gtao', False), ('use_raytracing', False), ('shadow_ray_count', 1),
                 ('shadow_step_count', 2), ('use_shadows', False), ('shadow_resolution_scale', 0.25),
                 ('gi_cubemap_resolution', '128'), ('shadow_pool_size', '256'),
                 ('use_volumetric_shadows', False), ('volumetric_tile_size', '16'),
                 ('fast_gi_method', 'GLOBAL_ILLUMINATION'), ('use_fast_gi', False)):
        _try(ee, a, v)
    vs = sc.view_settings
    _try(vs, 'view_transform', 'Standard')
    _try(vs, 'look', 'None')
    vs.exposure = 0.0
    vs.gamma = 1.0
    if sc.world is None:
        sc.world = bpy.data.worlds.new('World')
    return sc


def scene():
    return bpy.context.scene


def shadows(on=True, res_scale=0.25):
    """Real shadow maps are OFF by default: on this CPU renderer they cost ~2.5-3 s/frame per shadowed light
    (budget is 4.5 s). Turn on for a shot that truly needs one cast shadow, and give only ONE light use_shadow.
    Avatars carry a cheap soft blob shadow instead (rig.Avatar(..., blob=True))."""
    ee = bpy.context.scene.eevee
    ee.use_shadows = on
    _try(ee, 'shadow_resolution_scale', res_scale)


def blob_image():
    from PIL import Image
    if 'blob_shadow' in bpy.data.images:
        return bpy.data.images['blob_shadow']
    n = 64
    yy, xx = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1
    a = np.clip(1 - np.sqrt(xx ** 2 + yy ** 2), 0, 1) ** 1.3
    rgba = np.zeros((n, n, 4), np.uint8); rgba[..., 3] = (a * 255 * 0.85).astype(np.uint8)
    return pil_to_image(Image.fromarray(rgba, 'RGBA'), 'blob_shadow')


# ----------------------------------------------------------------------------- colour
def lin(c):
    """sRGB 0-255 (or 0-1 floats when all <= 1 and any is float) -> linear 0-1 tuple (alpha passes)."""
    out = []
    for i, v in enumerate(c[:3]):
        v = v / 255.0 if (isinstance(v, int) or v > 1.0) else v
        out.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


# ----------------------------------------------------------------------------- materials
_MAT = {}


def _new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    return m, nt, out


def _blend(m):
    _try(m, 'surface_render_method', 'BLENDED')
    _try(m, 'blend_method', 'BLEND')
    _try(m, 'use_transparency_overlap', False)
    m.use_backface_culling = False
    _try(m, 'use_transparent_shadow', True)


def mat(color, rough=0.75, emit=0.0, emit_color=None, metal=0.0, alpha=1.0, name=None):
    """Flat plastic material (cached by parameters). emit = emission strength (colour = emit_color or color)."""
    key = ('flat', tuple(color[:3]), round(rough, 3), round(emit, 3), tuple(emit_color or ()), metal, alpha)
    if name is None and key in _MAT:        # named materials are unique (animatable), never shared
        return _MAT[key]
    m, nt, out = _new_mat(name or 'm_%d_%d_%d_e%g' % (tuple(color[:3]) + (emit,)))
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    b.name = 'Principled BSDF'
    b.inputs['Base Color'].default_value = lin(color) + (1,)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit > 0:
        b.inputs['Emission Color'].default_value = lin(emit_color or color) + (1,)
        b.inputs['Emission Strength'].default_value = emit
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        _blend(m)
    nt.links.new(b.outputs[0], out.inputs[0])
    m.diffuse_color = lin(color) + (1,)
    if name is None:
        _MAT[key] = m
    return m


def lamp_mat(color, strength=6.0, name=None):
    """Pure emission (bulbs, lit windows). Unique per call when name given, so it can be animated with set_emit."""
    key = ('lamp', tuple(color[:3]), strength, name)
    if name is None and key in _MAT:
        return _MAT[key]
    m, nt, out = _new_mat(name or 'lamp_%d_%d_%d' % tuple(color[:3]))
    e = nt.nodes.new('ShaderNodeEmission')
    e.name = 'EMIT'
    e.inputs[0].default_value = lin(color) + (1,)
    e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], out.inputs[0])
    _MAT[key] = m
    return m


def set_emit(m, color=None, strength=None):
    """Animate a lamp_mat / glow_mat (call from pose(t))."""
    e = m.node_tree.nodes.get('EMIT')
    if color is not None:
        e.inputs[0].default_value = lin(color) + (1,)
    if strength is not None:
        e.inputs[1].default_value = strength


def glow_mat(color, strength=1.0, edge=2.0, name=None):
    """Additive light-cone / haze material: emission * vertex alpha ('Col') * soft silhouette falloff.
    Unique per name so strength can be animated with set_emit(m, strength=...)."""
    key = ('glow', tuple(color[:3]), strength, edge, name)
    if name is None and key in _MAT:
        return _MAT[key]
    m, nt, out = _new_mat(name or 'glow_%d_%d_%d' % tuple(color[:3]))
    N = nt.nodes
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'Col'
    lw = N.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.5
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs['Facing'], inv.inputs[1])
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = edge
    nt.links.new(inv.outputs[0], pw.inputs[0])
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    nt.links.new(pw.outputs[0], mul.inputs[0]); nt.links.new(at.outputs['Alpha'], mul.inputs[1])
    e = N.new('ShaderNodeEmission'); e.name = 'EMIT'
    e.inputs[0].default_value = lin(color) + (1,)
    s = N.new('ShaderNodeMath'); s.operation = 'MULTIPLY'; s.name = 'STR'
    nt.links.new(mul.outputs[0], s.inputs[0]); s.inputs[1].default_value = strength
    # strength lives on the emission node input so set_emit works; feed product into it
    nt.links.new(s.outputs[0], e.inputs[1])
    e.inputs[1].default_value = strength
    tr = N.new('ShaderNodeBsdfTransparent')
    add = N.new('ShaderNodeAddShader')
    nt.links.new(tr.outputs[0], add.inputs[0]); nt.links.new(e.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs[0])
    _blend(m)
    _try(m, 'use_transparent_shadow', True)
    m['glow'] = 1
    _MAT[key] = m
    return m


def set_glow(m, strength):
    m.node_tree.nodes['STR'].inputs[1].default_value = strength


def cloud_mat(color, emit=0.4, name=None):
    """Soft particle material: colour * vertex colour 'Col', alpha from 'Col'.a (breath, smoke, snow, sparks)."""
    key = ('cloud', tuple(color[:3]), emit, name)
    if key in _MAT:
        return _MAT[key]
    m, nt, out = _new_mat(name or 'cloud_%d_%d_%d' % tuple(color[:3]))
    N = nt.nodes
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'Col'
    b = N.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = lin(color) + (1,)
    b.inputs['Roughness'].default_value = 1.0
    b.inputs['Emission Color'].default_value = lin(color) + (1,)
    b.inputs['Emission Strength'].default_value = emit
    nt.links.new(at.outputs['Alpha'], b.inputs['Alpha'])
    nt.links.new(b.outputs[0], out.inputs[0])
    _blend(m)
    _MAT[key] = m
    return m


def image_mat(img, name, emit=0.0, alpha=False, rough=0.75):
    """Material showing a bpy image through UVs. node 'TEX' holds the image (swap with mat.node_tree.nodes['TEX'].image).
    emit: extra emission = texture * emit (node 'EMIT_S' Math multiply input 1)."""
    m, nt, out = _new_mat(name)
    N = nt.nodes
    tx = N.new('ShaderNodeTexImage'); tx.name = 'TEX'; tx.image = img
    tx.interpolation = 'Linear'
    tx.extension = 'CLIP'
    b = N.new('ShaderNodeBsdfPrincipled')
    b.inputs['Roughness'].default_value = rough
    nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(tx.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = emit
    b.name = 'BSDF'
    if alpha:
        nt.links.new(tx.outputs['Alpha'], b.inputs['Alpha'])
        _blend(m)
    nt.links.new(b.outputs[0], out.inputs[0])
    return m


def pil_to_image(pil, name):
    """PIL RGBA/RGB image -> bpy image (sRGB, packed in memory). Reuses an image of the same name."""
    pil = pil.convert('RGBA')
    w, h = pil.size
    img = bpy.data.images.get(name)
    if img is None or tuple(img.size) != (w, h):
        img = bpy.data.images.new(name, w, h, alpha=True)
    a = np.asarray(pil, dtype=np.float32)[::-1] / 255.0
    img.pixels.foreach_set(a.ravel())
    img.update()
    try:
        img.pack()
    except Exception:
        pass
    return img


# ----------------------------------------------------------------------------- mesh templates
_TMPL = {}
_MESH = {}


def _from_bm(bm):
    bm.verts.ensure_lookup_table()
    v = np.array([tuple(x.co) for x in bm.verts], dtype=np.float64)
    f = [tuple(x.index for x in face.verts) for face in bm.faces]
    bm.free()
    return v, f


def box_tmpl(sx, sy, sz, bev=0.0):
    key = ('box', round(sx, 4), round(sy, 4), round(sz, 4), round(bev, 4))
    if key not in _TMPL:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts:
            v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
        if bev > 0:
            bev = min(bev, 0.45 * min(sx, sy, sz))
            bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bev, segments=1, affect='EDGES',
                            profile=0.5, clamp_overlap=True)
        _TMPL[key] = _from_bm(bm)
    return _TMPL[key]


def cyl_tmpl(r, h, n=12, r2=None, cap=True):
    """Cylinder (or cone when r2 given) along +Z, centred on its middle."""
    key = ('cyl', round(r, 4), round(h, 4), n, None if r2 is None else round(r2, 4), cap)
    if key not in _TMPL:
        r2 = r if r2 is None else r2
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)
        bot = np.stack([np.cos(a) * r, np.sin(a) * r, np.full(n, -h / 2)], 1)
        top = np.stack([np.cos(a) * r2, np.sin(a) * r2, np.full(n, h / 2)], 1)
        v = np.vstack([bot, top])
        f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        if cap:
            f.append(tuple(range(n - 1, -1, -1)))
            if r2 > 1e-6:
                f.append(tuple(range(n, 2 * n)))
        _TMPL[key] = (v, f)
    return _TMPL[key]


def ico_tmpl(r=1.0, sub=1):
    key = ('ico', r, sub)
    if key not in _TMPL:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
        _TMPL[key] = _from_bm(bm)
    return _TMPL[key]


def quad_tmpl(w, h):
    """Plane in XZ (facing -Y), centred."""
    v = np.array([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], float)
    return v, [(0, 1, 2, 3)]


def rot_m(rot):
    """(rx, ry, rz) degrees, Blender XYZ euler -> 3x3 numpy."""
    return np.array(Euler([math.radians(a) for a in rot], 'XYZ').to_matrix())


# ----------------------------------------------------------------------------- mesh builder
class MB:
    """Accumulates many primitives (each with a material) into ONE object. Cheap to render, few objects."""

    def __init__(self):
        self.V, self.F, self.M, self.C = [], [], [], []
        self.n = 0
        self.mats = []

    def _mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def add(self, tmpl, m, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, alpha=None):
        v, f = tmpl
        v = np.asarray(v) * scale
        if any(rot):
            v = v @ rot_m(rot).T
        v = v + np.asarray(loc, float)
        self.V.append(v)
        mi = self._mi(m)
        self.F.extend(tuple(i + self.n for i in face) for face in f)
        self.M.extend([mi] * len(f))
        self.C.append(alpha if alpha is not None else np.ones(len(v)))
        self.n += len(v)
        return self

    def box(self, size, loc, m, rot=(0, 0, 0), bev=0.0):
        return self.add(box_tmpl(*size, bev=bev), m, loc, rot)

    def cyl(self, r, h, loc, m, rot=(0, 0, 0), n=12, r2=None, cap=True):
        return self.add(cyl_tmpl(r, h, n, r2, cap), m, loc, rot)

    def build(self, name, parent=None, loc=(0, 0, 0), vcol=False):
        if not self.V:
            return empty(name, parent=parent, loc=loc)
        me = bpy.data.meshes.new(name)
        V = np.vstack(self.V)
        me.vertices.add(len(V))
        me.vertices.foreach_set('co', V.astype(np.float32).ravel())
        _set_faces(me, self.F)
        for m in self.mats:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', np.array(self.M, np.int32))
        if vcol:
            ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
            A = np.concatenate(self.C)
            col = np.ones((len(A), 4), np.float32); col[:, 3] = A
            ca.data.foreach_set('color', col.ravel())
        me.update()
        return obj(name, me, parent, loc)


def _set_faces(me, F):
    sizes = np.array([len(f) for f in F], np.int32)
    starts = np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32)
    flat = np.fromiter((i for f in F for i in f), np.int32, int(sizes.sum()))
    me.loops.add(len(flat))
    me.loops.foreach_set('vertex_index', flat)
    me.polygons.add(len(F))
    me.polygons.foreach_set('loop_start', starts)
    try:
        me.polygons.foreach_set('loop_total', sizes)
    except Exception:
        pass
    me.update(calc_edges=True)
    me.validate(clean_customdata=False)


def part_mesh(size, color_or_mat, bev=0.08):
    """Shared mesh for one bevelled box part (rig limbs etc.)."""
    m = color_or_mat if isinstance(color_or_mat, bpy.types.Material) else mat(color_or_mat)
    key = ('part', tuple(round(s, 4) for s in size), round(bev, 4), m.name)
    if key not in _MESH:
        mb = MB().box(size, (0, 0, 0), m, bev=bev)
        me = bpy.data.meshes.new('pm')
        V = np.vstack(mb.V)
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
        _set_faces(me, mb.F)
        me.materials.append(m)
        _MESH[key] = me
    return _MESH[key]


def textured_quad(name, w, h, m, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    """Plane in XZ facing -Y with UVs 0..1 (u right, v up as seen from -Y)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [],
                   [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='UVMap')
    for i, (u, v) in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = (u, v)
    me.materials.append(m)
    o = obj(name, me, parent, loc)
    o.rotation_euler = [math.radians(a) for a in rot]
    return o


# ----------------------------------------------------------------------------- objects
def obj(name, data, parent=None, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    o.location = loc
    return o


def empty(name, parent=None, loc=(0, 0, 0), rot_mode='YXZ'):
    o = obj(name, None, parent, loc)
    o.empty_display_size = 0.3
    o.rotation_mode = rot_mode
    return o


def box(name, size, color, loc=(0, 0, 0), parent=None, bev=0.06, rot=(0, 0, 0)):
    o = obj(name, part_mesh(size, color, bev), parent, loc)
    o.rotation_euler = [math.radians(a) for a in rot]
    return o


def show(o, on=True):
    """Visibility for render (recursive)."""
    o.hide_render = not on
    o.hide_viewport = not on
    for c in o.children:
        show(c, on)


def world_pos(o):
    bpy.context.view_layer.update()
    return o.matrix_world.translation.copy()


# ----------------------------------------------------------------------------- camera
def camera(name='cam', lens=35.0, clip_end=900.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_fit = 'VERTICAL'
    cd.sensor_height = 24.0
    cd.clip_start = 0.1
    cd.clip_end = clip_end
    c = obj(name, cd)
    c.rotation_mode = 'QUATERNION'
    bpy.context.scene.camera = c
    return c


def aim(cam, loc, target, roll=0.0, lens=None):
    """Place camera at loc looking at target. roll in degrees (+ = clockwise as seen)."""
    cam.location = loc
    d = Vector(target) - Vector(loc)
    q = d.to_track_quat('-Z', 'Y')
    cam.rotation_quaternion = q @ Quaternion((0, 0, 1), math.radians(-roll))
    if lens:
        cam.data.lens = lens


def shake(t, amp=0.05, freq=7.0, seed=0):
    """Deterministic handheld offset (x, y, z) as a pure function of time."""
    s = seed * 1.37
    return (amp * (math.sin(t * freq + s) * 0.6 + math.sin(t * freq * 2.31 + 1.7 + s) * 0.4),
            amp * 0.5 * math.sin(t * freq * 1.13 + 0.4 + s),
            amp * (math.sin(t * freq * 0.87 + 2.2 + s) * 0.6 + math.sin(t * freq * 1.93 + s) * 0.4))


# ----------------------------------------------------------------------------- lights
def light(name, kind='POINT', loc=(0, 0, 0), energy=100.0, color=(255, 255, 255), target=None, spot=45.0,
          blend=0.3, radius=0.2, shadow=True, parent=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = lin(color)
    _try(ld, 'use_shadow', shadow)
    _try(ld, 'shadow_soft_size', radius)
    if kind == 'SPOT':
        ld.spot_size = math.radians(spot)
        ld.spot_blend = blend
    if kind == 'SUN':
        _try(ld, 'angle', math.radians(2.0))
    o = obj(name, ld, parent, loc)
    o.rotation_mode = 'QUATERNION'
    if target is not None:
        point_at(o, target)
    return o


def point_at(o, target):
    d = Vector(target) - o.matrix_world.translation if o.parent else Vector(target) - Vector(o.location)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('-Z', 'Y')


# ----------------------------------------------------------------------------- particle cloud
class Cloud:
    """N copies of a small template mesh in ONE object; per frame set centres / sizes / alphas (numpy).
    shape: 'cube' | 'ico' | 'quad' (camera-agnostic cube is best for blocky style). Material should read 'Col'."""

    def __init__(self, name, n, m, shape='cube', seed=0, parent=None, stretch=(1, 1, 1)):
        if shape == 'cube':
            v, f = box_tmpl(1, 1, 1, 0.0)
        elif shape == 'ico':
            v, f = ico_tmpl(0.5, 1)
        else:
            v, f = box_tmpl(1, 1, 1, 0.0)
        v = np.asarray(v) * np.asarray(stretch, float)
        self.k = len(v)
        self.n = n
        rng = np.random.default_rng(seed)
        R = np.array([rot_m(rng.uniform(0, 360, 3)) for _ in range(n)])
        self.T = np.einsum('kj,nij->nki', v, R)           # (n, k, 3) rotated template
        me = bpy.data.meshes.new(name)
        me.vertices.add(n * self.k)
        F = [tuple(i + j * self.k for i in face) for j in range(n) for face in f]
        _set_faces(me, F)
        me.materials.append(m)
        self.ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        self.me = me
        self.o = obj(name, me, parent)
        self.set(np.zeros((n, 3)), np.zeros(n))

    def set(self, centers, sizes, alphas=None, colors=None):
        c = np.asarray(centers, float).reshape(self.n, 3)
        s = np.asarray(sizes, float)
        s = s.reshape(self.n, 1, 1) if s.ndim == 1 else s.reshape(self.n, 1, 3)
        V = c[:, None, :] + self.T * s
        self.me.vertices.foreach_set('co', V.astype(np.float32).ravel())
        col = np.ones((self.n, 4), np.float32)
        if colors is not None:
            col[:, :3] = np.asarray(colors, np.float32)[:, :3]
        if alphas is not None:
            col[:, 3] = alphas
        self.ca.data.foreach_set('color', np.repeat(col, self.k, axis=0).ravel())
        self.me.update()
