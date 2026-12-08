"""engine.py - moderngl renderer for the blocky film.

CONTRACT (names are fixed; other agents build on them)
    R = Renderer(w=1080, h=1920)         # one GL context, reuse across frames
    img = R.render(frame)                # -> PIL RGB image, exactly w x h
    project(cam, xyz, w=1080, h=1920) -> (px, py, depth)   depth <= 0 means behind the camera
    mat_trs(pos, rot=(yaw,pitch,roll), scale=(1,1,1)) -> 4x4 numpy matrix
    look_at / perspective / rot_x / rot_y / rot_z / trans / scale_m: helper maths
    blob_shadow(xyz_on_ground, radius, alpha=0.3) -> item   soft round dark ground decal (cheap fake shadow)

ALL COLOURS are 0-255 RGB tuples. Every frame key except 'cam' and 'items' is optional; a frame with only
the old keys (tuple sky, light without colours) renders exactly as before.

FRAME
    'cam':   {'pos': (x,y,z), 'target': (x,y,z), 'fov': 40, 'roll': 0}      fov = vertical degrees
    'items': [item, ...]
    'sky':   (r,g,b)                      flat clear colour (old behaviour), or a gradient dict:
             {'top': (r,g,b),             colour straight up
              'horizon': (r,g,b),         colour at elevation 0 (blends smoothly up to 'top' by ~70 deg)
              'bottom': (r,g,b),          colour below the horizon (reached ~25 deg down); default = horizon
              'stars': 0..1,              procedural stars fixed in world direction, above the horizon only;
                                          0.2 = a few, 1.0 = dense space sky. Default 0.
              'twinkle_t': seconds,       optional: animates the big stars' twinkle (pass the shot time)
              'glow': {'dir': (x,y,z),    world direction TOWARD the glow (sun/moon), need not be normalised
                       'color': (r,g,b),
                       'size': deg,       angular radius of the bright core (halo extends ~4x)
                       'strength': 0..1}}
             The view ray of every pixel picks the colour, so tilting the camera up shows 'top'.
    'light': {'dir': (-0.4,-1,-0.5),      direction the key light TRAVELS (down-ish)
              'ambient': 0.62, 'key': 0.45,
              'color': (255,255,255),     key light tint
              'ambient_color': (255,255,255)}   ambient tint. Shade = ambient*ambient_color + key*halfLambert*color
    'shadows': {'strength': 0.35,         0..1; 0.35 = soft toy-like shadow, 0.6 = strong. Omit key = no shadows
                'center': (x,y,z),        default: camera target
                'radius': 40,             world units covered around the centre (bigger = blurrier/coarser)
                'soft': 1.0}              optional penumbra multiplier (0.5 crisper .. 2.5 very soft)
             One 2048^2 orthographic shadow map from the key light. Casters within the radius (and up to
             ~2.5*radius toward the light, so things floating high still cast) darken lit surfaces.
    'fog':   {'color': (r,g,b), 'start': d0, 'end': d1, 'max': 0..1}
             lit colour blends toward 'color' by camera distance (smoothstep start..end) capped at 'max'.
             Additive items fade out instead of tinting. The sky itself is not fogged: match 'color' to the
             sky horizon for a seamless distance haze.
    'post':  {'bloom': 0..1,              glow halo around 'emit' items, additive items, bright sky/glow
              'vignette': 0..1,           darkened corners (0.25 subtle)
              'grade': (r,g,b),           colour multiply, 0-255 scale (255,255,255 = neutral)
              'saturation': 1.0}          1 = unchanged, >1 richer, 0 = grey
             Omit 'post' and nothing is post-processed.

RECIPES (tested; see tests/engine/*.png)
    sunny day:  sky {'top': (70,150,245), 'horizon': (190,228,255), 'bottom': (150,200,240)}
                light {'dir': (0.6,-1,-0.35), 'ambient': 0.62, 'key': 0.45}      side-ish key so shadows read
                shadows {'strength': 0.35, 'radius': 30..40}   fog {'color': horizon, 'start': 40, 'end': 220, 'max': 0.5}
                post {'bloom': 0.3, 'vignette': 0.2, 'saturation': 1.08}
    golden twilight: sky {'top': (90,90,190), 'horizon': (255,190,110), 'bottom': (240,150,110), 'stars': 0.25,
                     'glow': {'dir': (0.3,0.12,-1), 'color': (255,220,150), 'size': 8, 'strength': 0.8}}
                light {'dir': (0.45,-0.75,-0.6), 'ambient': 0.62, 'key': 0.5,       # keep the key FRONT-lit
                       'color': (255,212,150), 'ambient_color': (228,208,240)}  # (backlight muddies faces)
                shadows {'strength': 0.4}   fog {'color': (255,200,160), 'start': 30, 'end': 200, 'max': 0.55}
                post {'bloom': 0.5, 'vignette': 0.3, 'grade': (255,244,228), 'saturation': 1.12}
    Gold that glows: 'emit': 0.6 + post bloom 0.4-0.6. Beams: additive cyl/quad with 'alpha' 0.1-0.25.
    Stars: 0.2 (twilight hint) .. 0.8 (night) .. 1.0 (space). Shadow 'center' = the subject's feet.

ROTATION ORDER
    M = T(pos) @ Ry(yaw) @ Rx(pitch) @ Rz(roll) @ S(scale)
    Yaw is about Y first (outermost), pitch is about the body's local X after yaw
    (positive pitch tips the top forward toward +Z), roll is about the local Z.
    Angles in degrees. Yaw 0 faces +Z. Y is up.

ITEMS
    placement: either 'm' (4x4 pose matrix) or 'pos' + 'rot'. The item's size is applied INSIDE
    the placement, so 'm' is the pose of the item's centre, not a scaled matrix.
    {'kind':'box',  'size':(sx,sy,sz), 'bevel':True, 'color':..,
                    'tex': {'front','back','left','right','top','bottom': PIL RGBA}, 'tex_key': hashable}
    {'kind':'cyl',  'radius':r, 'height':h, 'segments':16}          axis = local Y, centred
    {'kind':'sphere', 'radius':r}
    {'kind':'rcyl', 'radius':r, 'height':h, 'round':0.2, 'segments':20}   rounded-edge cylinder
    {'kind':'cone', 'radius':r, 'height':h, 'segments':16}          axis = local Y, centred, apex at +h/2
    {'kind':'prism','size':(w,h,d)}       triangular prism (roof): base w x d at -h/2, ridge at +h/2 along local X
    {'kind':'quad', 'size':(w,h), 'img': PIL RGBA, 'tex_key': hashable}  local XY plane facing +Z
    {'kind':'mesh', 'verts': Nx3, 'faces': [[i,j,k(,l..)], ...], 'mesh_key': hashable, 'rim': 0.0}
                    arbitrary polygon mesh in local space, FLAT-shaded (one normal per face from its
                    counter-clockwise winding seen from outside; polygons fan-triangulated). Geometry is
                    cached by mesh_key (same key = same geometry; verts/faces are only read the first time).
    Box faces: front = +Z, back = -Z, left = -X, right = +X, top = +Y, bottom = -Y.
    Texture alpha composites over 'color' (boxes); image quads use the image alpha.

    Common optional keys (any kind):
    'alpha': 0..1          transparency (sorted back to front, drawn after opaque)
    'unlit': True          no lighting (flat colour)
    'emit': 0..1           self-lit: mixes toward the full unlit colour and feeds bloom (gold glow = 0.5..1)
    'blend': 'add'         additive glow (beams, sparkles, halos): drawn after everything, depth-tested but
                           not depth-writing, always full-bright, never casts, feeds bloom. 'alpha' scales it.
    'cast': False          item casts no shadow (default True; billboards, additive and decals never cast)
    'decal': True          drawn with polygon offset over coplanar surfaces (blob_shadow uses it)
    quad only:
    'billboard': True      faces the camera. Position = 'pos' or the translation of 'm' (rotation ignored);
                           'size': w or (w,h) world units; 'roll': degrees around the view axis.
"""
import math
import time

import moderngl
import numpy as np
from PIL import Image

NEAR, FAR = 0.1, 2000.0
DEFAULT_LIGHT = {'dir': (-0.4, -1.0, -0.5), 'ambient': 0.62, 'key': 0.45}
BEVEL_W = 0.09
SHADOW_SIZE = 2048


# ----------------------------------------------------------------- maths
def _rad(a):
    return math.radians(a)


def rot_x(deg):
    c, s = math.cos(_rad(deg)), math.sin(_rad(deg))
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]], float)


def rot_y(deg):
    c, s = math.cos(_rad(deg)), math.sin(_rad(deg))
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]], float)


def rot_z(deg):
    c, s = math.cos(_rad(deg)), math.sin(_rad(deg))
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]], float)


def trans(x, y, z=0.0):
    M = np.eye(4)
    M[0, 3], M[1, 3], M[2, 3] = x, y, z
    return M


def scale_m(sx, sy=None, sz=None):
    if sy is None:
        sy = sx
    if sz is None:
        sz = sx
    return np.diag([sx, sy, sz, 1.0]).astype(float)


def mat_trs(pos=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    """T * Ry(yaw) * Rx(pitch) * Rz(roll) * S. See module docstring for the order."""
    yaw, pitch, roll = rot
    R = rot_y(yaw) @ rot_x(pitch) @ rot_z(roll)
    return trans(*pos) @ R @ scale_m(*scale)


def look_at(eye, target, up=(0, 1, 0), roll=0.0):
    eye = np.asarray(eye, float)
    f = np.asarray(target, float) - eye
    f /= np.linalg.norm(f)
    up = np.asarray(up, float)
    if roll:
        a = _rad(roll)
        up = up * math.cos(a) + np.cross(f, up) * math.sin(a) + f * np.dot(f, up) * (1 - math.cos(a))
    s = np.cross(f, up)
    s /= np.linalg.norm(s)
    u = np.cross(s, f)
    M = np.eye(4)
    M[0, :3], M[1, :3], M[2, :3] = s, u, -f
    M[:3, 3] = -M[:3, :3] @ eye
    return M


def perspective(fovy, aspect, near=NEAR, far=FAR):
    f = 1.0 / math.tan(_rad(fovy) / 2)
    P = np.zeros((4, 4))
    P[0, 0] = f / aspect
    P[1, 1] = f
    P[2, 2] = (far + near) / (near - far)
    P[2, 3] = 2 * far * near / (near - far)
    P[3, 2] = -1.0
    return P


def _cam_matrices(cam, aspect):
    V = look_at(cam['pos'], cam['target'], roll=cam.get('roll', 0.0))
    P = perspective(cam.get('fov', 40.0), aspect)
    return V, P


def project(cam, xyz, w=1080, h=1920):
    """World point -> (px, py, depth). Pixel origin top-left. depth <= 0 = behind camera."""
    V, P = _cam_matrices(cam, w / h)
    v = V @ np.array([xyz[0], xyz[1], xyz[2], 1.0])
    depth = -v[2]
    c = P @ v
    if abs(c[3]) < 1e-12:
        return float('nan'), float('nan'), depth
    ndc = c[:3] / c[3]
    return (ndc[0] + 1) * 0.5 * w, (1 - ndc[1]) * 0.5 * h, depth


def _ortho(half, near, far):
    P = np.eye(4)
    P[0, 0] = P[1, 1] = 1.0 / half
    P[2, 2] = -2.0 / (far - near)
    P[2, 3] = -(far + near) / (far - near)
    return P


# ----------------------------------------------------------------- mesh data
# Vertex layout everywhere: pos(3) normal(3) uv(2) -> float32 rows of 8.
_BOX_FACES = [
    ('front', (0, 0, 1), (1, 0, 0), (0, 1, 0)),
    ('back', (0, 0, -1), (-1, 0, 0), (0, 1, 0)),
    ('left', (-1, 0, 0), (0, 0, 1), (0, 1, 0)),
    ('right', (1, 0, 0), (0, 0, -1), (0, 1, 0)),
    ('top', (0, 1, 0), (1, 0, 0), (0, 0, -1)),
    ('bottom', (0, -1, 0), (1, 0, 0), (0, 0, 1)),
]


def _box_data():
    rows = []
    corners = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for _, n, U, V in _BOX_FACES:
        n, U, V = np.array(n, float), np.array(U, float), np.array(V, float)
        cs = [(n * 0.5 + U * (s - 0.5) + V * (t - 0.5), s, t) for s, t in corners]
        for k in (0, 1, 2, 0, 2, 3):
            p, s, t = cs[k]
            rows.append([*p, *n, s, t])
    return np.array(rows, 'f4')


def _quad_data():
    c = [((-0.5, -0.5, 0), 0, 0), ((0.5, -0.5, 0), 1, 0), ((0.5, 0.5, 0), 1, 1), ((-0.5, 0.5, 0), 0, 1)]
    rows = []
    for k in (0, 1, 2, 0, 2, 3):
        p, s, t = c[k]
        rows.append([*p, 0, 0, 1, s, t])
    return np.array(rows, 'f4')


def _cyl_data(seg):
    rows = []

    def v(pos, nrm, uv=(0, 0)):
        rows.append([*pos, *nrm, *uv])

    for i in range(seg):
        a0 = 2 * math.pi * i / seg
        a1 = 2 * math.pi * (i + 1) / seg
        for (y0, y1) in [(-0.5, 0.5)]:
            p00 = (0.5 * math.cos(a0), y0, 0.5 * math.sin(a0)); n0 = (math.cos(a0), 0, math.sin(a0))
            p01 = (0.5 * math.cos(a1), y0, 0.5 * math.sin(a1)); n1 = (math.cos(a1), 0, math.sin(a1))
            p10 = (0.5 * math.cos(a0), y1, 0.5 * math.sin(a0))
            p11 = (0.5 * math.cos(a1), y1, 0.5 * math.sin(a1))
            for pos, nr in [(p00, n0), (p01, n1), (p11, n1), (p00, n0), (p11, n1), (p10, n0)]:
                v(pos, nr)
        # caps
        for y, ny in [(0.5, 1.0), (-0.5, -1.0)]:
            c = (0, y, 0)
            q0 = (0.5 * math.cos(a0), y, 0.5 * math.sin(a0))
            q1 = (0.5 * math.cos(a1), y, 0.5 * math.sin(a1))
            for pos in (c, q0, q1):
                v(pos, (0, ny, 0))
    return np.array(rows, 'f4')


def _sphere_data(stacks=12, slices=20):
    rows = []

    def unit(th, ph):
        return (math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph))

    for i in range(stacks):
        t0, t1 = math.pi * i / stacks, math.pi * (i + 1) / stacks
        for j in range(slices):
            p0, p1 = 2 * math.pi * j / slices, 2 * math.pi * (j + 1) / slices
            quad = [unit(t0, p0), unit(t1, p0), unit(t1, p1), unit(t0, p1)]
            for k in (0, 1, 2, 0, 2, 3):
                u = quad[k]
                rows.append([0.5 * u[0], 0.5 * u[1], 0.5 * u[2], u[0], u[1], u[2], 0, 0])
    return np.array(rows, 'f4')


def _revolve(profile, seg):
    """profile: list of (radius, y, normal_r, normal_y). Revolves around Y."""
    def P(j, i):
        r, y, nr, ny = profile[j]
        th = 2 * math.pi * i / seg
        c, s = math.cos(th), math.sin(th)
        return (r * c, y, r * s), (nr * c, ny, nr * s)

    rows = []
    for j in range(len(profile) - 1):
        for i in range(seg):
            a, b, c_, d = P(j, i), P(j, i + 1), P(j + 1, i + 1), P(j + 1, i)
            for (pos, nr) in (a, b, c_, a, c_, d):
                rows.append([*pos, *nr, 0, 0])
    return np.array(rows, 'f4')


def _rcyl_data(R, H, rr, seg):
    rr = min(rr, R * 0.999, H * 0.5 * 0.999)
    cx, cy = R - rr, H * 0.5 - rr
    prof = [(0.0, H * 0.5, 0.0, 1.0)]
    for k in range(5):
        a = _rad(90 - 90 * k / 4)
        prof.append((cx + rr * math.cos(a), cy + rr * math.sin(a), math.cos(a), math.sin(a)))
    for k in range(5):
        a = _rad(-90 * k / 4)
        prof.append((cx + rr * math.cos(a), -cy + rr * math.sin(a), math.cos(a), math.sin(a)))
    prof.append((0.0, -H * 0.5, 0.0, -1.0))
    return _revolve(prof, seg)


def _cone_data(R, H, seg):
    """Flat-shaded faceted side (toy look) + base cap. Apex at +H/2."""
    rows = []
    for i in range(seg):
        a0 = 2 * math.pi * i / seg
        a1 = 2 * math.pi * (i + 1) / seg
        am = 0.5 * (a0 + a1)
        n = np.array([H * math.cos(am), R, H * math.sin(am)])
        n /= np.linalg.norm(n)
        apex = (0.0, H * 0.5, 0.0)
        p0 = (R * math.cos(a0), -H * 0.5, R * math.sin(a0))
        p1 = (R * math.cos(a1), -H * 0.5, R * math.sin(a1))
        for p in (p0, apex, p1):
            rows.append([*p, *n, 0, 0])
        for p in (p0, p1, (0.0, -H * 0.5, 0.0)):
            rows.append([*p, 0, -1, 0, 0, 0])
    return np.array(rows, 'f4')


def _prism_data(w, h, d):
    """Roof prism: base rectangle w x d at y=-h/2, ridge along X at y=+h/2, z=0."""
    x0, x1, yb, yt, z0, z1 = -w / 2, w / 2, -h / 2, h / 2, -d / 2, d / 2
    rows = []

    def tri(a, b, c, n):
        for p in (a, b, c):
            rows.append([*p, *n, 0, 0])

    def quad(a, b, c, dd, n):
        tri(a, b, c, n)
        tri(a, c, dd, n)

    def nrm(v):
        v = np.array(v, float)
        return tuple(v / np.linalg.norm(v))

    nf = nrm((0, d / 2, h))       # front slope (+Z side)
    nb = nrm((0, d / 2, -h))
    quad((x0, yb, z1), (x1, yb, z1), (x1, yt, 0), (x0, yt, 0), nf)
    quad((x1, yb, z0), (x0, yb, z0), (x0, yt, 0), (x1, yt, 0), nb)
    quad((x0, yb, z0), (x1, yb, z0), (x1, yb, z1), (x0, yb, z1), (0, -1, 0))
    tri((x1, yb, z1), (x1, yb, z0), (x1, yt, 0), (1, 0, 0))
    tri((x0, yb, z0), (x0, yb, z1), (x0, yt, 0), (-1, 0, 0))
    return np.array(rows, 'f4')


_CPU_MESH = {}


def _flat_mesh_data(verts, faces):
    """Flat-shaded triangle rows from a polygon mesh (per-face normal from the winding)."""
    V = np.asarray(verts, float).reshape(-1, 3)
    rows = []
    for f in faces:
        f = list(f)
        a = V[f[0]]
        n = np.zeros(3)
        for k in range(1, len(f) - 1):
            n += np.cross(V[f[k]] - a, V[f[k + 1]] - a)
        ln = np.linalg.norm(n)
        n = n / ln if ln > 1e-12 else np.array([0.0, 1.0, 0.0])
        for k in range(1, len(f) - 1):
            for idx in (f[0], f[k], f[k + 1]):
                rows.append([*V[idx], *n, 0, 0])
    return np.array(rows, 'f4').reshape(-1, 8)


def _cpu_mesh(key):
    data = _CPU_MESH.get(key)
    if data is None:
        kind = key[0]
        if kind == 'box':
            data = _box_data()
        elif kind == 'quad':
            data = _quad_data()
        elif kind == 'cyl':
            data = _cyl_data(key[1])
        elif kind == 'sphere':
            data = _sphere_data()
        elif kind == 'rcyl':
            data = _rcyl_data(key[1], key[2], key[3], key[4])
        elif kind == 'cone':
            data = _cone_data(key[1], key[2], key[3])
        elif kind == 'prism':
            data = _prism_data(key[1], key[2], key[3])
        else:
            raise ValueError(kind)
        _CPU_MESH[key] = data
    return data


# ----------------------------------------------------------------- GLSL
_VS = """
uniform mat4 u_vp;
#ifdef INSTANCED
in mat4 i_model;
in vec3 i_color;
in vec3 i_size;
in vec4 i_par;            // bevel, rim, emit, unlit
#else
uniform mat4 u_model;
uniform vec3 u_size;
uniform vec3 u_color;
uniform vec3 u_half;
uniform float u_bevel;
uniform float u_rim;
uniform float u_emit;
uniform int u_unlit;
#endif
in vec3 in_pos;
in vec3 in_normal;
in vec2 in_uv;
out vec3 v_n;
out vec3 v_wpos;
out vec2 v_uv;
out vec3 v_lp;
flat out vec3 v_color;
flat out vec3 v_half;
flat out vec4 v_par;
void main() {
#ifdef INSTANCED
    mat4 M = i_model;
    v_lp = in_pos * i_size;
    v_color = i_color;
    v_half = i_size * 0.5;
    v_par = i_par;
#else
    mat4 M = u_model;
    v_lp = in_pos * u_size;
    v_color = u_color;
    v_half = u_half;
    v_par = vec4(u_bevel, u_rim, u_emit, float(u_unlit));
#endif
    vec4 wp = M * vec4(in_pos, 1.0);
    v_wpos = wp.xyz;
    v_n = mat3(M) * in_normal;
    v_uv = in_uv;
    gl_Position = u_vp * wp;
}
"""

_FS = """
uniform float u_alpha;
uniform int u_use_tex;
uniform int u_img_quad;
uniform sampler2D u_tex;
uniform vec3 u_light_l;
uniform float u_ambient;
uniform float u_key;
uniform vec3 u_light_col;
uniform vec3 u_amb_col;
uniform vec3 u_cam;
uniform int u_additive;
// shadows
uniform int u_shadow_on;
uniform sampler2DShadow u_shadow_tex;
uniform mat4 u_shadow_mat;
uniform float u_shadow_strength;
uniform float u_shadow_texel;     // world units per shadow texel
uniform float u_shadow_soft;      // PCF spacing in texels
// fog
uniform int u_fog_on;
uniform vec3 u_fog_col;
uniform vec3 u_fog;               // start, end, max
in vec3 v_n;
in vec3 v_wpos;
in vec2 v_uv;
in vec3 v_lp;
flat in vec3 v_color;
flat in vec3 v_half;
flat in vec4 v_par;
layout(location = 0) out vec4 f_color;
layout(location = 1) out vec4 f_glow;

const vec2 PCF[12] = vec2[](
    vec2(-0.326, -0.406), vec2(-0.840, -0.074), vec2(-0.696, 0.457), vec2(-0.203, 0.621),
    vec2(0.962, -0.195), vec2(0.473, -0.480), vec2(0.519, 0.767), vec2(0.185, -0.893),
    vec2(0.507, 0.064), vec2(0.896, 0.412), vec2(-0.322, -0.933), vec2(-0.792, -0.598));

float shadow_vis(vec3 n, float ndl_raw) {
    // normal-offset + slope-scaled lookup: no acne, no peter-panning
    float slope = clamp(1.0 - ndl_raw, 0.0, 1.0);
    vec3 p = v_wpos + n * u_shadow_texel * (1.0 + 2.0 * slope) * u_shadow_soft * 1.2;
    vec4 sp = u_shadow_mat * vec4(p, 1.0);
    vec3 s = sp.xyz * 0.5 + 0.5;
    if (s.x <= 0.0 || s.x >= 1.0 || s.y <= 0.0 || s.y >= 1.0 || s.z >= 1.0) return 1.0;
    float ref = s.z - 0.0008 * (0.5 + slope);
    float tx = 1.0 / 2048.0 * u_shadow_soft * 2.2;
    // rotate the disc per pixel to trade banding for fine noise
    float a = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) * 6.2831;
    mat2 r = mat2(cos(a), sin(a), -sin(a), cos(a));
    // 4 wide taps first; only penumbra pixels pay for the full 12-tap disc
    float acc = 0.0;
    for (int i = 0; i < 4; i++) acc += texture(u_shadow_tex, vec3(s.xy + r * PCF[i * 3] * tx, ref));
    float vis;
    if (acc < 0.001 || acc > 3.999) {
        vis = acc * 0.25;
    } else {
        for (int i = 0; i < 4; i++) {
            acc += texture(u_shadow_tex, vec3(s.xy + r * PCF[i * 3 + 1] * tx, ref));
            acc += texture(u_shadow_tex, vec3(s.xy + r * PCF[i * 3 + 2] * tx, ref));
        }
        acc += texture(u_shadow_tex, vec3(s.xy, ref));
        vis = acc / 13.0;
    }
    // fade out toward the map edge
    vec2 e = min(s.xy, 1.0 - s.xy);
    return mix(1.0, vis, smoothstep(0.0, 0.04, min(e.x, e.y)));
}

void main() {
    vec3 n = normalize(v_n);
    vec3 base = v_color;
    float alpha = u_alpha;
    float u_bevel = v_par.x, u_rim = v_par.y, u_emit = v_par.z;
    int u_unlit = int(v_par.w + 0.5);
    vec3 u_half = v_half;
#ifndef INSTANCED
    vec4 t = texture(u_tex, v_uv);
    if (u_img_quad == 1) {
        base = t.rgb;
        alpha = u_alpha * t.a;
        if (alpha < 0.01) discard;
    } else if (u_use_tex == 1) {
        base = mix(base, t.rgb, t.a);
    }
#endif
    vec3 shade = vec3(1.0);
    if (u_unlit == 0 && u_additive == 0) {
        float ndl_raw = dot(n, u_light_l);
        float ndl = ndl_raw * 0.5 + 0.5;
        float occ = 0.0;
        if (u_shadow_on == 1) {
            // near the terminator trust the smooth N.L term instead of the map (no hard self-shadow lines on curves)
            float facing = smoothstep(-0.35, 0.1, ndl_raw);
            float vis = 0.0;
            if (facing > 0.0) {
                vis = shadow_vis(n, ndl_raw);
                vis = min(mix(facing, vis, smoothstep(0.0, 0.3, ndl_raw)), facing);
            }
            occ = (1.0 - vis) * u_shadow_strength;
        }
        shade = u_ambient * u_amb_col * (1.0 - 0.34 * occ) + u_key * ndl * u_light_col * (1.0 - occ);
        if (u_shadow_on == 1) shade *= mix(vec3(1.0), vec3(0.90, 0.94, 1.08), occ);
        if (u_bevel > 0.0) {
            vec3 a = u_half - abs(v_lp);
            float d = min(a.x + abs(n.x) * 10.0, min(a.y + abs(n.y) * 10.0, a.z + abs(n.z) * 10.0));
            shade *= mix(0.78, 1.0, smoothstep(0.0, u_bevel, d));
        }
        if (u_rim > 0.0) {
            vec3 V = normalize(u_cam - v_wpos);
            float r = 1.0 - abs(dot(n, V));
            shade *= 1.0 - u_rim * r * r;
        }
    }
    vec3 col = clamp(base * shade, 0.0, 1.0);
    float emit = u_additive == 1 ? 1.0 : u_emit;
    if (emit > 0.0) col = mix(col, base, emit);
    vec3 glow = base * emit * (u_additive == 1 ? 0.6 : 0.85);
    if (u_fog_on == 1) {
        float f = u_fog.z * smoothstep(u_fog.x, u_fog.y, length(v_wpos - u_cam));
        if (u_additive == 1) { col *= 1.0 - f; }
        else { col = mix(col, u_fog_col, f); }
        glow *= 1.0 - f;
    }
    f_color = vec4(col, alpha);
    f_glow = vec4(glow, alpha);
}
"""

_SHADOW_VS = """
uniform mat4 u_lvp;
#ifdef INSTANCED
in mat4 i_model;
#else
uniform mat4 u_model;
#endif
in vec3 in_pos;
in vec2 in_uv;
out vec2 v_uv;
void main() {
    v_uv = in_uv;
#ifdef INSTANCED
    gl_Position = u_lvp * (i_model * vec4(in_pos, 1.0));
#else
    gl_Position = u_lvp * (u_model * vec4(in_pos, 1.0));
#endif
}
"""

_SHADOW_FS = """
#version 330
uniform int u_img_quad;
uniform float u_alpha;
uniform sampler2D u_tex;
in vec2 v_uv;
void main() {
    if (u_img_quad == 1 && texture(u_tex, v_uv).a * u_alpha < 0.5) discard;
}
"""

_FULL_VS = """
#version 330
out vec2 v_ndc;
void main() {
    vec2 p = vec2(float((gl_VertexID & 1) * 4 - 1), float((gl_VertexID & 2) * 2 - 1));
    v_ndc = p;
    gl_Position = vec4(p, 0.0, 1.0);
}
"""

_SKY_VS = """
#version 330
uniform mat4 u_inv_vp;
out vec2 v_ndc;
out vec3 v_dir;
void main() {
    vec2 p = vec2(float((gl_VertexID & 1) * 4 - 1), float((gl_VertexID & 2) * 2 - 1));
    v_ndc = p;
    vec4 a = u_inv_vp * vec4(p, -1.0, 1.0);
    vec4 b = u_inv_vp * vec4(p, 1.0, 1.0);
    v_dir = b.xyz / b.w - a.xyz / a.w;
    gl_Position = vec4(p, 0.0, 1.0);
}
"""

_SKY_FS = """
#version 330
uniform vec3 u_top;
uniform vec3 u_hor;
uniform vec3 u_bot;
uniform float u_stars;
uniform float u_twinkle_t;
uniform vec3 u_glow_dir;
uniform vec3 u_glow_col;
uniform float u_glow_size;       // radians
uniform float u_glow_strength;
uniform float u_pix;             // radians per pixel
uniform float u_pxscale;         // output height / 1920
in vec2 v_ndc;
in vec3 v_dir;
layout(location = 0) out vec4 f_color;
layout(location = 1) out vec4 f_glow;

uint hash3(uvec3 v) {
    uint h = v.x * 1664525u + v.y * 22695477u + v.z * 2654435761u;
    h ^= h >> 15; h *= 0x2c1b3c6du; h ^= h >> 12; h *= 0x297a2d39u; h ^= h >> 15;
    return h;
}
float rnd(uvec3 c, uint salt) { return float(hash3(c + uvec3(salt * 7919u, salt * 104729u, salt)) & 0xffffffu) / 16777216.0; }

// one star layer on a cube-face grid of g cells per face side
vec3 star_layer(vec3 d, float g, float prob, float rmin, float rmax, float big, uint salt) {
    vec3 a = abs(d);
    uint face; vec2 uv; float m;
    if (a.x >= a.y && a.x >= a.z) { face = d.x > 0.0 ? 0u : 1u; uv = d.yz / a.x; }
    else if (a.y >= a.z)        { face = d.y > 0.0 ? 2u : 3u; uv = d.xz / a.y; }
    else                        { face = d.z > 0.0 ? 4u : 5u; uv = d.xy / a.z; }
    vec2 q = (uv * 0.5 + 0.5) * g;
    vec2 cell = floor(q);
    uvec3 c = uvec3(uvec2(cell + 1.0), face + salt * 8u);
    if (rnd(c, 1u) > prob) return vec3(0.0);
    vec2 sp = cell + 0.15 + 0.7 * vec2(rnd(c, 2u), rnd(c, 3u));
    vec2 suv = sp / g * 2.0 - 1.0;
    vec3 sd;
    if (face == 0u) sd = vec3(1.0, suv.x, suv.y);
    else if (face == 1u) sd = vec3(-1.0, suv.x, suv.y);
    else if (face == 2u) sd = vec3(suv.x, 1.0, suv.y);
    else if (face == 3u) sd = vec3(suv.x, -1.0, suv.y);
    else if (face == 4u) sd = vec3(suv.x, suv.y, 1.0);
    else sd = vec3(suv.x, suv.y, -1.0);
    sd = normalize(sd);
    float ang = acos(clamp(dot(d, sd), -1.0, 1.0)) / u_pix;     // distance in pixels
    float cellpx = (2.0 / g) / u_pix;
    float r = mix(rmin, rmax, pow(rnd(c, 4u), 3.0)) * u_pxscale;
    r = min(r, cellpx * 0.12);
    float tw = 1.0;
    if (big > 0.0) tw = 0.75 + 0.25 * sin(u_twinkle_t * (2.0 + 3.0 * rnd(c, 6u)) + 6.2831 * rnd(c, 7u));
    float core = 1.0 - smoothstep(r - 0.6, r + 0.6, ang);
    float halo = exp(-ang / max(r * 1.2, 0.7)) * 0.25;
    float k = core + halo;
    if (big > 0.0) {
        // four-point twinkle spikes in screen-ish space
        vec3 up = abs(sd.y) < 0.95 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0);
        vec3 tx = normalize(cross(up, sd)); vec3 ty = cross(sd, tx);
        vec2 o = vec2(dot(d - sd, tx), dot(d - sd, ty)) / u_pix;
        float L = r * 5.0 * tw;
        float sx = exp(-abs(o.y) / 0.6) * max(0.0, 1.0 - abs(o.x) / L);
        float sy = exp(-abs(o.x) / 0.6) * max(0.0, 1.0 - abs(o.y) / L);
        k += big * (sx + sy) * 0.8;
    }
    float b = mix(0.25, 1.0, pow(rnd(c, 5u), 1.8)) * tw;
    if (big > 0.0) b = mix(0.8, 1.0, rnd(c, 5u)) * tw;
    vec3 tint = mix(vec3(0.8, 0.88, 1.0), vec3(1.0, 0.92, 0.78), rnd(c, 8u));
    return tint * b * clamp(k, 0.0, 1.6);
}

void main() {
    vec3 d = normalize(v_dir);
    float e = asin(clamp(d.y, -1.0, 1.0));
    vec3 col;
    if (e >= 0.0) {
        float t = pow(clamp(e / 1.2217, 0.0, 1.0), 0.62);       // reaches 'top' at ~70 deg
        t = t * t * (3.0 - 2.0 * t);
        col = mix(u_hor, u_top, t);
    } else {
        float t = pow(clamp(-e / 0.4363, 0.0, 1.0), 0.7);       // reaches 'bottom' at ~25 deg down
        t = t * t * (3.0 - 2.0 * t);
        col = mix(u_hor, u_bot, t);
    }
    vec3 glow = vec3(0.0);
    float gmask = 0.0;
    if (u_glow_strength > 0.0) {
        float ga = acos(clamp(dot(d, u_glow_dir), -1.0, 1.0));
        float s = max(u_glow_size, 1e-3);
        float core = exp(-pow(ga / s, 2.0) * 3.0);
        float halo = exp(-ga / (s * 1.4)) * 0.35 + exp(-pow(ga / (s * 2.5), 2.0)) * 0.12;
        glow = u_glow_col * u_glow_strength * (core + halo);
        gmask = clamp(core * 2.0 + halo, 0.0, 1.0);
    }
    if (u_stars > 0.0) {
        float above = smoothstep(0.0, 0.10, d.y);
        vec3 st = star_layer(d, 240.0, 0.22 * u_stars, 0.6, 1.4, 0.0, 1u)
                + star_layer(d, 100.0, 0.20 * u_stars, 1.0, 2.2, 0.0, 2u)
                + star_layer(d, 30.0, 0.16 * u_stars, 2.4, 4.2, 1.0, 3u);
        // stars show against dark sky only
        float dark = 1.0 - smoothstep(0.25, 0.75, dot(col, vec3(0.3, 0.55, 0.15)));
        col += st * above * (1.0 - gmask) * mix(0.08, 1.0, dark);
    }
    col += glow;
    // ordered-noise dither against banding
    float n = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453);
    vec3 outc = clamp(col + (n - 0.5) / 255.0, 0.0, 1.0);
    float lum = dot(outc, vec3(0.3, 0.55, 0.15));
    f_color = vec4(outc, 1.0);
    f_glow = vec4(glow * 0.35 + outc * smoothstep(0.9, 1.0, lum) * 0.3, 1.0);
}
"""

_DOWN_FS = """
#version 330
uniform sampler2D u_src;
uniform vec2 u_texel;     // source texel size
in vec2 v_ndc;
out vec4 f;
void main() {
    vec2 uv = v_ndc * 0.5 + 0.5;
    vec4 c = texture(u_src, uv + u_texel * vec2(-1.0, -1.0)) + texture(u_src, uv + u_texel * vec2(1.0, -1.0))
           + texture(u_src, uv + u_texel * vec2(-1.0, 1.0)) + texture(u_src, uv + u_texel * vec2(1.0, 1.0));
    f = c * 0.25;
}
"""

_BLUR_FS = """
#version 330
uniform sampler2D u_src;
uniform vec2 u_dir;       // texel step along the blur axis
in vec2 v_ndc;
out vec4 f;
void main() {
    vec2 uv = v_ndc * 0.5 + 0.5;
    // 9-tap gaussian folded into 5 linear fetches
    vec4 c = texture(u_src, uv) * 0.2270270270;
    c += (texture(u_src, uv + u_dir * 1.3846153846) + texture(u_src, uv - u_dir * 1.3846153846)) * 0.3162162162;
    c += (texture(u_src, uv + u_dir * 3.2307692308) + texture(u_src, uv - u_dir * 3.2307692308)) * 0.0702702703;
    f = c;
}
"""

_POST_FS = """
#version 330
uniform sampler2D u_scene;
uniform sampler2D u_bloom1;
uniform sampler2D u_bloom2;
uniform float u_bloom;
uniform float u_vignette;
uniform vec3 u_grade;
uniform float u_sat;
uniform float u_aspect;   // w / h
in vec2 v_ndc;
out vec4 f;
void main() {
    vec2 uv = v_ndc * 0.5 + 0.5;
    vec3 c = texture(u_scene, uv).rgb;
    if (u_bloom > 0.0) {
        vec3 bl = texture(u_bloom1, uv).rgb * 0.7 + texture(u_bloom2, uv).rgb * 0.9;
        c = c + bl * u_bloom * 1.4;
        float m = max(c.r, max(c.g, c.b));
        if (m > 1.0) c = c / m + vec3(min((m - 1.0) * 0.12, 0.5));   // keep the hue (gold stays gold), lift toward white
    }
    c *= u_grade;
    float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
    c = mix(vec3(l), c, u_sat);
    if (u_vignette > 0.0) {
        vec2 p = v_ndc; p.x *= u_aspect;              // height-relative units
        float r = length(p * vec2(1.3, 0.85));
        c *= 1.0 - u_vignette * smoothstep(0.55, 1.15, r) * 0.7;
    }
    float n = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453);
    f = vec4(clamp(c + (n - 0.5) / 255.0, 0.0, 1.0), 1.0);
}
"""


def _col(c):
    return tuple(float(x) / 255.0 for x in c[:3])


def _placement(it):
    if it.get('m') is not None:
        return np.asarray(it['m'], float).reshape(4, 4)
    return mat_trs(it.get('pos', (0, 0, 0)), it.get('rot', (0, 0, 0)))


def _unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else np.array([0.0, 1.0, 0.0])


_BLOB_IMG = None


def _blob_img():
    global _BLOB_IMG
    if _BLOB_IMG is None:
        n = 128
        y, x = np.mgrid[0:n, 0:n]
        r = np.hypot(x - (n - 1) / 2, y - (n - 1) / 2) / (n / 2)
        a = np.clip(1.0 - r, 0, 1)
        a = a * a * (3 - 2 * a)                     # smooth falloff
        a = np.clip(a * 1.25, 0, 1)
        rgba = np.zeros((n, n, 4), np.uint8)
        rgba[..., 0], rgba[..., 1], rgba[..., 2] = 22, 26, 44
        rgba[..., 3] = (a * 255).astype(np.uint8)
        _BLOB_IMG = Image.fromarray(rgba, 'RGBA')
    return _BLOB_IMG


def blob_shadow(xyz, radius, alpha=0.3):
    """Soft round dark decal lying flat on the ground at xyz (y = ground height). Casts nothing."""
    x, y, z = xyz
    return {'kind': 'quad', 'size': (2.0 * radius, 2.0 * radius), 'img': _blob_img(), 'tex_key': '_engine_blob',
            'pos': (x, y + 0.015, z), 'rot': (0, -90, 0), 'alpha': float(alpha), 'unlit': True,
            'cast': False, 'decal': True}


# ----------------------------------------------------------------- renderer
class _U:
    """Uniform setter that ignores uniforms the GLSL compiler optimised away."""

    def __init__(self, prog):
        self.prog = prog
        self.cache = {}

    def __setitem__(self, name, value):
        u = self.cache.get(name, 0)
        if u == 0:
            try:
                u = self.prog[name]
            except KeyError:
                u = None
            self.cache[name] = u
        if u is None:
            return
        u.value = value

    def write(self, name, data):
        u = self.cache.get(name, 0)
        if u == 0:
            try:
                u = self.prog[name]
            except KeyError:
                u = None
            self.cache[name] = u
        if u is not None:
            u.write(data)


class _Both:
    def __init__(self, *us):
        self.us = us

    def __setitem__(self, name, value):
        for u in self.us:
            u[name] = value

    def write(self, name, data):
        for u in self.us:
            u.write(name, data)


class Renderer:
    def __init__(self, w=1080, h=1920, samples=4):
        self.w, self.h = int(w), int(h)
        ctx = self.ctx = moderngl.create_standalone_context(backend='egl')
        hdr, ihdr = '#version 330\n', '#version 330\n#define INSTANCED\n'
        self.prog = ctx.program(vertex_shader=hdr + _VS, fragment_shader=hdr + _FS)
        self.iprog = ctx.program(vertex_shader=ihdr + _VS, fragment_shader=ihdr + _FS)
        self.U = _U(self.prog)
        self.IU = _U(self.iprog)
        self.sprog = ctx.program(vertex_shader=hdr + _SHADOW_VS, fragment_shader=_SHADOW_FS)
        self.siprog = ctx.program(vertex_shader=ihdr + _SHADOW_VS, fragment_shader=_SHADOW_FS)
        self.SU = _U(self.sprog)
        self.SIU = _U(self.siprog)
        self._ibufs = {}
        self.skyprog = ctx.program(vertex_shader=_SKY_VS, fragment_shader=_SKY_FS)
        self.KU = _U(self.skyprog)
        self.downprog = ctx.program(vertex_shader=_FULL_VS, fragment_shader=_DOWN_FS)
        self.blurprog = ctx.program(vertex_shader=_FULL_VS, fragment_shader=_BLUR_FS)
        self.postprog = ctx.program(vertex_shader=_FULL_VS, fragment_shader=_POST_FS)
        self.PU = _U(self.postprog)
        self._full = {p: ctx.vertex_array(p, []) for p in
                      (self.skyprog, self.downprog, self.blurprog, self.postprog)}
        try:
            self._ms_col = ctx.renderbuffer((self.w, self.h), samples=samples)
            self._ms_glow = ctx.renderbuffer((self.w, self.h), samples=samples)
            self._ms_dep = ctx.depth_renderbuffer((self.w, self.h), samples=samples)
        except Exception:
            self._ms_col = ctx.renderbuffer((self.w, self.h))
            self._ms_glow = ctx.renderbuffer((self.w, self.h))
            self._ms_dep = ctx.depth_renderbuffer((self.w, self.h))
        self.fbo = ctx.framebuffer(color_attachments=[self._ms_col, self._ms_glow], depth_attachment=self._ms_dep)
        self._col_fbo = ctx.framebuffer(color_attachments=[self._ms_col], depth_attachment=self._ms_dep)
        self._glow_fbo = ctx.framebuffer(color_attachments=[self._ms_glow])
        self._out_tex = ctx.texture((self.w, self.h), 4)
        self._out_fbo = ctx.framebuffer(color_attachments=[self._out_tex])
        self._vaos = {}
        self._vbos = {}
        self._svaos = {}
        self._tex = {}
        self._shadow_tex = None
        self._post = None
        # defaults for uniforms that old frames never touch
        for U in (self.U, self.IU):
            U['u_light_col'] = (1.0, 1.0, 1.0)
            U['u_amb_col'] = (1.0, 1.0, 1.0)
            U['u_shadow_on'] = 0
            U['u_fog_on'] = 0
            U['u_tex'] = 0
            U['u_shadow_tex'] = 1
        self.IU['u_alpha'] = 1.0
        self.IU['u_use_tex'] = 0
        self.IU['u_img_quad'] = 0
        self.IU['u_additive'] = 0
        self.SIU['u_img_quad'] = 0
        self.SIU['u_alpha'] = 1.0
        self.timing = {}
        self.profile = False

    # -- GPU resources
    def _vao(self, key):
        vao = self._vaos.get(key)
        if vao is None:
            data = _cpu_mesh(key)
            vbo = self.ctx.buffer(data.tobytes())
            self._vbos[key] = vbo
            vao = self.ctx.vertex_array(self.prog, [(vbo, '3f 3f 2f', 'in_pos', 'in_normal', 'in_uv')])
            svao = self.ctx.vertex_array(self.sprog, [(vbo, '3f 3x4 2f', 'in_pos', 'in_uv')])
            self._vaos[key] = vao
            self._svaos[key] = svao
        return vao

    def _svao(self, key):
        if key not in self._svaos:
            self._vao(key)
        return self._svaos[key]

    def _inst(self, key, data):
        """Upload per-instance rows (n, 26) f4 for mesh `key`; returns (vao, shadow_vao)."""
        n = len(data)
        hit = self._ibufs.get(key)
        if hit is None or hit[1] < n:
            cap = max(64, 1 << int(math.ceil(math.log2(max(n, 1)))))
            buf = self.ctx.buffer(reserve=cap * 26 * 4, dynamic=True)
            self._vao(key)
            vbo = self._vbos[key]
            ivao = self.ctx.vertex_array(self.iprog, [
                (vbo, '3f 3f 2f', 'in_pos', 'in_normal', 'in_uv'),
                (buf, '16f 3f 3f 4f/i', 'i_model', 'i_color', 'i_size', 'i_par')])
            sivao = self.ctx.vertex_array(self.siprog, [
                (vbo, '3f 3x4 2f', 'in_pos', 'in_uv'),
                (buf, '16f 10x4/i', 'i_model')])
            hit = (buf, cap, ivao, sivao)
            self._ibufs[key] = hit
        hit[0].write(data.tobytes())
        return hit[2], hit[3]

    @staticmethod
    def _inst_rows(calls):
        rows = np.empty((len(calls), 26), 'f4')
        for i, c in enumerate(calls):
            rows[i, :16] = c['M'].T.reshape(16)
            rows[i, 16:19] = c['color']
            rows[i, 19:22] = c['size']
            rows[i, 22:26] = (c['bevel'], c['rim'], c['emit'], 1.0 if c['unlit'] else 0.0)
        return rows

    @staticmethod
    def _instanceable(c):
        # whole-mesh, untextured draws only: a per-face call of a partly textured box must stay per-draw
        return (c['tex'] is None and not c['img_quad'] and c['first'] == 0
                and c['count'] == len(_cpu_mesh(c['mesh'])))

    def _groups(self, calls):
        g = {}
        for c in calls:
            g.setdefault(c['mesh'], []).append(c)
        return g

    def _texture(self, img, key=None):
        if img is None:
            return None
        k = ('k', key) if key is not None else ('id', id(img))
        hit = self._tex.get(k)
        if hit is not None and (key is not None or hit[0] is img):
            return hit[1]
        im = img.convert('RGBA').transpose(Image.FLIP_TOP_BOTTOM)
        tex = self.ctx.texture(im.size, 4, im.tobytes())
        tex.build_mipmaps()
        tex.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        self._tex[k] = (img, tex)   # keep the PIL image alive so id() stays valid
        return tex

    # -- item -> draw calls
    def _prepare(self, it, V):
        kind = it['kind']
        alpha = float(it.get('alpha', 1.0))
        color = _col(it.get('color', (200, 200, 200)))
        unlit = bool(it.get('unlit', False))
        emit = float(it.get('emit', 0.0))
        additive = it.get('blend') == 'add'
        decal = bool(it.get('decal', False))
        billboard = kind == 'quad' and bool(it.get('billboard', False))
        cast = it.get('cast', True) is not False and not additive and not decal and not billboard \
            and alpha >= 0.4
        if billboard:
            if it.get('m') is not None:
                p = np.asarray(it['m'], float).reshape(4, 4)[:3, 3]
            else:
                p = np.asarray(it.get('pos', (0, 0, 0)), float)
            M = np.eye(4)
            M[:3, 0], M[:3, 1], M[:3, 2] = V[0, :3], V[1, :3], V[2, :3]
            M[:3, 3] = p
            if it.get('roll'):
                M = M @ rot_z(float(it['roll']))
        else:
            M = _placement(it)
        calls = []

        def add(mesh_key, Md, size=(0, 0, 0), half=(0, 0, 0), bevel=0.0, rim=0.0, transparent=False,
                tex=None, use_tex=False, img_quad=False, first=0, count=None, col=color):
            centre = Md @ np.array([0, 0, 0, 1.0])
            depth = -(V @ centre)[2]
            if count is None:
                count = len(_cpu_mesh(mesh_key))
            calls.append(dict(mesh=mesh_key, M=Md, size=size, half=half, bevel=bevel, rim=rim,
                              color=col, alpha=alpha, transparent=transparent or alpha < 1.0 or decal,
                              tex=tex, use_tex=use_tex, img_quad=img_quad, unlit=unlit,
                              first=first, count=count, depth=depth, emit=emit, additive=additive,
                              decal=decal, cast=cast))

        if kind == 'box':
            size = np.array(it['size'], float)
            Md = M @ scale_m(*size)
            bevel = min(BEVEL_W, float(size.min()) * 0.3) if it.get('bevel') else 0.0
            tex = it.get('tex')
            if tex:
                for fi, (name, *_r) in enumerate(_BOX_FACES):
                    img = tex.get(name)
                    key = (it['tex_key'], name) if (img is not None and it.get('tex_key') is not None) else None
                    add(('box',), Md, size=tuple(size), half=tuple(size / 2), bevel=bevel,
                        tex=self._texture(img, key) if img is not None else None,
                        use_tex=img is not None, first=6 * fi, count=6)
            else:
                add(('box',), Md, size=tuple(size), half=tuple(size / 2), bevel=bevel)
        elif kind == 'cyl':
            r, hgt = float(it['radius']), float(it['height'])
            seg = int(it.get('segments', 16))
            add(('cyl', seg), M @ scale_m(2 * r, hgt, 2 * r), rim=0.28)
        elif kind == 'sphere':
            r = float(it['radius'])
            add(('sphere',), M @ scale_m(2 * r), rim=0.28)
        elif kind == 'rcyl':
            R = round(float(it['radius']), 5)
            H = round(float(it['height']), 5)
            rr = round(float(it.get('round', 0.2)), 5)
            seg = int(it.get('segments', 20))
            add(('rcyl', R, H, rr, seg), M, rim=0.22)
        elif kind == 'cone':
            R = round(float(it['radius']), 4)
            H = round(float(it['height']), 4)
            seg = int(it.get('segments', 16))
            add(('cone', R, H, seg), M, rim=0.15)
        elif kind == 'prism':
            w, h, d = (round(float(x), 4) for x in it['size'])
            add(('prism', w, h, d), M)
        elif kind == 'mesh':
            key = ('mesh', it['mesh_key'])
            if key not in _CPU_MESH:
                _CPU_MESH[key] = _flat_mesh_data(it['verts'], it['faces'])
            add(key, M, rim=float(it.get('rim', 0.0)))
        elif kind == 'quad':
            sz = it.get('size', (1.0, 1.0))
            if np.isscalar(sz):
                w = h = float(sz)
            else:
                w, h = sz
            Md = M @ scale_m(float(w), float(h), 1.0)
            img = it.get('img')
            if img is not None:
                tex = self._texture(img, it.get('tex_key'))
                add(('quad',), Md, tex=tex, use_tex=True, img_quad=True, transparent=True)
            else:
                add(('quad',), Md)
        else:
            raise ValueError('unknown item kind: %r' % kind)
        return calls

    def _draw(self, c):
        U = self.U
        U.write('u_model', c['M'].T.astype('f4').tobytes())
        U['u_size'] = c['size']
        U['u_half'] = c['half']
        U['u_bevel'] = float(c['bevel'])
        U['u_rim'] = float(c['rim'])
        U['u_color'] = c['color']
        U['u_alpha'] = float(c['alpha'])
        U['u_use_tex'] = int(c['use_tex'])
        U['u_img_quad'] = int(c['img_quad'])
        U['u_unlit'] = int(c['unlit'])
        U['u_emit'] = float(c['emit'])
        U['u_additive'] = int(c['additive'])
        if c['tex'] is not None:
            c['tex'].use(location=0)
        self._vao(c['mesh']).render(moderngl.TRIANGLES, vertices=c['count'], first=c['first'])

    # -- sky
    def _draw_sky(self, sky, V, P, cam):
        K = self.KU
        inv = np.linalg.inv(P @ V)
        K.write('u_inv_vp', inv.T.astype('f4').tobytes())
        hor = sky.get('horizon') or sky.get('top') or (0, 0, 0)
        K['u_hor'] = _col(hor)
        K['u_top'] = _col(sky.get('top') or hor)
        K['u_bot'] = _col(sky.get('bottom') or hor)
        K['u_stars'] = float(sky.get('stars', 0.0) or 0.0)
        K['u_twinkle_t'] = float(sky.get('twinkle_t', 0.0) or 0.0)
        g = sky.get('glow')
        if g:
            K['u_glow_dir'] = tuple(float(x) for x in _unit(g.get('dir', (0, 1, 0))))
            K['u_glow_col'] = _col(g.get('color', (255, 240, 200)))
            K['u_glow_size'] = _rad(float(g.get('size', 8.0)))
            K['u_glow_strength'] = float(g.get('strength', 1.0))
        else:
            K['u_glow_strength'] = 0.0
        fov = _rad(cam.get('fov', 40.0))
        K['u_pix'] = 2.0 * math.tan(fov / 2) / self.h
        K['u_pxscale'] = self.h / 1920.0
        self._full[self.skyprog].render(moderngl.TRIANGLES, vertices=3)

    # -- shadows
    def _shadow_pass(self, calls, sh, cam, L):
        ctx = self.ctx
        if self._shadow_tex is None:
            self._shadow_tex = ctx.depth_texture((SHADOW_SIZE, SHADOW_SIZE))
            self._shadow_tex.compare_func = '<='
            self._shadow_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
            self._shadow_tex.repeat_x = False
            self._shadow_tex.repeat_y = False
            self._shadow_fbo = ctx.framebuffer(depth_attachment=self._shadow_tex)
        R = float(sh.get('radius', 40.0))
        C = np.asarray(sh.get('center', cam['target']), float)
        up = (0, 1, 0) if abs(L[1]) < 0.99 else (1, 0, 0)
        back = 2.5 * R + 10.0
        LV = look_at(C + L * back, C, up=up)
        # snap the centre to whole texels so a moving centre does not shimmer
        texel = 2.0 * R / SHADOW_SIZE
        c_ls = LV @ np.array([*C, 1.0])
        dx = c_ls[0] - math.floor(c_ls[0] / texel) * texel
        dy = c_ls[1] - math.floor(c_ls[1] / texel) * texel
        LV = trans(-dx, -dy, 0) @ LV
        LP = _ortho(R, 0.1, back + R * 1.5)
        LVP = LP @ LV
        self._shadow_fbo.use()
        ctx.viewport = (0, 0, SHADOW_SIZE, SHADOW_SIZE)
        self._shadow_fbo.clear(depth=1.0)
        ctx.enable(moderngl.DEPTH_TEST)
        ctx.disable(moderngl.BLEND | moderngl.CULL_FACE)
        S = self.SU
        S.write('u_lvp', LVP.T.astype('f4').tobytes())
        self.SIU.write('u_lvp', LVP.T.astype('f4').tobytes())
        S['u_tex'] = 0
        casters = [c for c in calls if c['cast']]
        for key, grp in self._groups([c for c in casters if self._instanceable(c)]).items():
            _ivao, sivao = self._inst(key, self._inst_rows(grp))
            sivao.render(moderngl.TRIANGLES, instances=len(grp))
        for c in casters:
            if self._instanceable(c):
                continue
            S.write('u_model', c['M'].T.astype('f4').tobytes())
            S['u_img_quad'] = int(c['img_quad'])
            S['u_alpha'] = float(c['alpha'])
            if c['img_quad'] and c['tex'] is not None:
                c['tex'].use(location=0)
            self._svao(c['mesh']).render(moderngl.TRIANGLES, vertices=c['count'], first=c['first'])
        return LVP, texel

    # -- post
    def _post_targets(self):
        if self._post is None:
            ctx = self.ctx
            w4, h4 = max(1, self.w // 4), max(1, self.h // 4)
            w8, h8 = max(1, self.w // 8), max(1, self.h // 8)

            def tgt(w, h):
                t = ctx.texture((w, h), 4, dtype='f2')
                t.filter = (moderngl.LINEAR, moderngl.LINEAR)
                t.repeat_x = t.repeat_y = False
                return t, ctx.framebuffer(color_attachments=[t])

            glow_tex = ctx.texture((self.w, self.h), 4)
            glow_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
            glow_tex.repeat_x = glow_tex.repeat_y = False
            self._post = {
                'glow': (glow_tex, ctx.framebuffer(color_attachments=[glow_tex])),
                'a4': tgt(w4, h4), 'b4': tgt(w4, h4), 'a8': tgt(w8, h8), 'b8': tgt(w8, h8),
                'size4': (w4, h4), 'size8': (w8, h8),
                'final': ctx.framebuffer(color_attachments=[ctx.texture((self.w, self.h), 4)]),
            }
            self._out_tex.filter = (moderngl.NEAREST, moderngl.NEAREST)
        return self._post

    def _run(self, prog, fbo, size, **tex):
        fbo.use()
        self.ctx.viewport = (0, 0, *size)
        for i, (name, t) in enumerate(tex.items()):
            t.use(location=i)
            prog[name].value = i
        self._full[prog].render(moderngl.TRIANGLES, vertices=3)

    def _postprocess(self, post):
        ctx = self.ctx
        T = self._post_targets()
        bloom = float(post.get('bloom', 0.0) or 0.0)
        ctx.disable(moderngl.DEPTH_TEST | moderngl.BLEND)
        if bloom > 0.0:
            ctx.copy_framebuffer(T['glow'][1], self._glow_fbo)
            gt = T['glow'][0]
            dp, bp = self.downprog, self.blurprog
            dp['u_texel'].value = (1.0 / self.w, 1.0 / self.h)
            self._run(dp, T['a4'][1], T['size4'], u_src=gt)
            w4, h4 = T['size4']
            for _ in range(2):
                bp['u_dir'].value = (1.0 / w4, 0.0)
                self._run(bp, T['b4'][1], T['size4'], u_src=T['a4'][0])
                bp['u_dir'].value = (0.0, 1.0 / h4)
                self._run(bp, T['a4'][1], T['size4'], u_src=T['b4'][0])
            dp['u_texel'].value = (0.5 / w4, 0.5 / h4)
            self._run(dp, T['a8'][1], T['size8'], u_src=T['a4'][0])
            w8, h8 = T['size8']
            for _ in range(2):
                bp['u_dir'].value = (1.5 / w8, 0.0)
                self._run(bp, T['b8'][1], T['size8'], u_src=T['a8'][0])
                bp['u_dir'].value = (0.0, 1.5 / h8)
                self._run(bp, T['a8'][1], T['size8'], u_src=T['b8'][0])
        P = self.PU
        P['u_bloom'] = bloom
        P['u_vignette'] = float(post.get('vignette', 0.0) or 0.0)
        g = post.get('grade') or (255, 255, 255)
        g = tuple(float(x) for x in g[:3])
        if max(g) > 2.0:
            g = tuple(x / 255.0 for x in g)
        P['u_grade'] = g
        s = post.get('saturation', 1.0)
        P['u_sat'] = float(1.0 if s is None else s)
        P['u_aspect'] = self.w / self.h
        self._run(self.postprog, T['final'], (self.w, self.h),
                  u_scene=self._out_tex, u_bloom1=T['a4'][0], u_bloom2=T['a8'][0])
        ctx.viewport = (0, 0, self.w, self.h)
        return T['final']

    def _mark(self, name):
        if self.profile:
            self.ctx.finish()
            t = time.perf_counter()
            self.timing[name] = t - self._t0
            self._t0 = t

    # -- public
    def render(self, frame):
        ctx = self.ctx
        if self.profile:
            self.timing = {}
            self._t0 = time.perf_counter()
        cam = frame['cam']
        V, P = _cam_matrices(cam, self.w / self.h)
        light = dict(DEFAULT_LIGHT)
        light.update(frame.get('light') or {})
        d = np.array(light['dir'], float)
        L = -d / np.linalg.norm(d)
        sky = frame.get('sky', (0, 0, 0))
        U = _Both(self.U, self.IU)

        U.write('u_vp', (P @ V).T.astype('f4').tobytes())
        U['u_light_l'] = tuple(float(x) for x in L)
        U['u_ambient'] = float(light['ambient'])
        U['u_key'] = float(light['key'])
        U['u_light_col'] = _col(light.get('color') or (255, 255, 255))
        U['u_amb_col'] = _col(light.get('ambient_color') or (255, 255, 255))
        U['u_cam'] = tuple(float(x) for x in cam['pos'])

        calls = []
        for it in frame.get('items') or []:
            calls.extend(self._prepare(it, V))

        self._mark('prepare')
        # shadow map
        sh = frame.get('shadows')
        if not (sh and float(sh.get('strength', 0.35)) > 0.0):
            sh = None
        if sh:
            LVP, texel = self._shadow_pass(calls, sh, cam, L)
            U.write('u_shadow_mat', LVP.T.astype('f4').tobytes())
            U['u_shadow_on'] = 1
            U['u_shadow_strength'] = float(sh.get('strength', 0.35))
            U['u_shadow_texel'] = float(texel)
            U['u_shadow_soft'] = float(sh.get('soft', 1.0))
            self._shadow_tex.use(location=1)
            ctx.viewport = (0, 0, self.w, self.h)
        else:
            U['u_shadow_on'] = 0
        self._mark('shadow')

        fog = frame.get('fog')
        if fog and float(fog.get('max', 1.0)) > 0.0:
            U['u_fog_on'] = 1
            U['u_fog_col'] = _col(fog.get('color', (200, 220, 255)))
            U['u_fog'] = (float(fog.get('start', 30.0)), float(fog.get('end', 200.0)), float(fog.get('max', 1.0)))
        else:
            U['u_fog_on'] = 0

        opaque = [c for c in calls if not c['transparent'] and not c['additive']]
        transp = sorted([c for c in calls if c['transparent'] and not c['additive']], key=lambda c: -c['depth'])
        adds = sorted([c for c in calls if c['additive']], key=lambda c: -c['depth'])

        post = frame.get('post')
        use_glow = bool(post) and float(post.get('bloom', 0.0) or 0.0) > 0.0
        tgt = self.fbo if use_glow else self._col_fbo      # glow buffer only when bloom needs it
        if isinstance(sky, dict):
            self._col_fbo.clear(0, 0, 0, 1.0, depth=1.0)
        else:
            self._col_fbo.clear(sky[0] / 255.0, sky[1] / 255.0, sky[2] / 255.0, 1.0, depth=1.0)
        if use_glow:
            self._glow_fbo.clear(0, 0, 0, 0)
        tgt.use()
        ctx.viewport = (0, 0, self.w, self.h)
        if isinstance(sky, dict):
            ctx.disable(moderngl.DEPTH_TEST | moderngl.BLEND)
            self._draw_sky(sky, V, P, cam)
        ctx.enable(moderngl.DEPTH_TEST)
        ctx.disable(moderngl.BLEND)
        inst = [c for c in opaque if self._instanceable(c)]
        groups = []
        for key, grp in self._groups(inst).items():
            grp.sort(key=lambda c: c['depth'])          # front to back: cheaper fragment work
            groups.append((key, grp, self._inst(key, self._inst_rows(grp))))
        prepass = bool(sh) and len(inst) > 40
        if prepass:
            # depth-only pre-pass so the (shadowed) lighting shader runs once per visible pixel
            self._col_fbo.use()
            self._col_fbo.color_mask = (False, False, False, False)
            self.SIU.write('u_lvp', (P @ V).T.astype('f4').tobytes())
            ctx.polygon_offset = (1.0, 2.0)
            for key, grp, (ivao, sivao) in groups:
                sivao.render(moderngl.TRIANGLES, instances=len(grp))
            ctx.polygon_offset = (0.0, 0.0)
            self._col_fbo.color_mask = (True, True, True, True)
            tgt.use()
            ctx.depth_func = '<='
        for key, grp, (ivao, sivao) in groups:
            ivao.render(moderngl.TRIANGLES, instances=len(grp))
        if prepass:
            ctx.depth_func = '<'
        for c in opaque:
            if not self._instanceable(c):
                self._draw(c)
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        for c in transp:
            if c['decal']:
                ctx.polygon_offset = (-1.0, -4.0)
                tgt.depth_mask = False
                self._draw(c)
                tgt.depth_mask = True
                ctx.polygon_offset = (0.0, 0.0)
            else:
                self._draw(c)
        if adds:
            ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE
            tgt.depth_mask = False
            for c in adds:
                self._draw(c)
            tgt.depth_mask = True
            ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
        ctx.disable(moderngl.BLEND)
        self._mark('main')

        ctx.copy_framebuffer(self._out_fbo, self._col_fbo)   # resolves the MSAA buffer
        out = self._out_fbo
        if post:
            out = self._postprocess(post)
        self._mark('post')
        data = out.read(components=3, alignment=1)
        self._mark('read')
        return Image.frombytes('RGB', (self.w, self.h), data, 'raw', 'RGB', 0, -1)
