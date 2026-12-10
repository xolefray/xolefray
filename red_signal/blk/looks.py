"""looks.py - lighting/grade presets. apply(name) sets the world sky, ambient, moon light and the post grade
(bloom, vignette, grain, desaturation + tint) that render.py applies to every frame.

LOOKS: 'dusk' (red_signal default, navy sky), 'night' (headlights carry the frame), 'flashback' (cold blue,
desaturated), 'caboose' (warm lamp interior), 'station' (warm station, night outside).
apply(name, **overrides) e.g. apply('dusk', moon=0.4, bloom=0.9).
"""
import json
import math
import numpy as np
import bpy
from PIL import Image, ImageFilter
from . import core as C

LOOKS = {
    'dusk': dict(zenith=(6, 10, 26), horizon=(34, 46, 84), amb=(46, 58, 92), amb_k=0.9, moon=0.7,
                 moon_col=(150, 172, 230), moon_dir=(35, 0, 150), bloom=0.55, vignette=0.38, grain=0.018,
                 desat=0.0, tint=(1, 1, 1), exposure=0.0),
    'night': dict(zenith=(2, 3, 8), horizon=(10, 14, 30), amb=(20, 26, 46), amb_k=0.6, moon=0.25,
                  moon_col=(130, 150, 220), moon_dir=(40, 0, 160), bloom=0.75, vignette=0.45, grain=0.022,
                  desat=0.0, tint=(1, 1, 1), exposure=0.0),
    'flashback': dict(zenith=(10, 14, 26), horizon=(46, 56, 80), amb=(60, 70, 96), amb_k=1.0, moon=0.8,
                      moon_col=(170, 190, 240), moon_dir=(35, 0, 140), bloom=0.4, vignette=0.55, grain=0.035,
                      desat=0.75, tint=(0.82, 0.94, 1.18), exposure=0.15),
    'caboose': dict(zenith=(4, 3, 3), horizon=(8, 6, 5), amb=(30, 22, 16), amb_k=0.7, moon=0.0,
                    moon_col=(255, 255, 255), moon_dir=(40, 0, 0), bloom=0.65, vignette=0.5, grain=0.022,
                    desat=0.0, tint=(1.04, 1.0, 0.94), exposure=0.0),
    'station': dict(zenith=(6, 10, 26), horizon=(30, 40, 74), amb=(50, 50, 70), amb_k=0.8, moon=0.4,
                    moon_col=(150, 172, 230), moon_dir=(35, 0, 160), bloom=0.6, vignette=0.35, grain=0.018,
                    desat=0.0, tint=(1.02, 1.0, 0.97), exposure=0.0),
}


def apply(name='dusk', **over):
    L = dict(LOOKS[name]); L.update(over)
    sc = bpy.context.scene
    w = sc.world or bpy.data.worlds.new('World')
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    for a, v in (('use_sun_shadow', False), ('sun_threshold', 1000.0)):
        try:
            setattr(w, a, v)
        except Exception:
            pass
    nt = w.node_tree
    nt.nodes.clear()
    N = nt.nodes
    out = N.new('ShaderNodeOutputWorld')
    tc = N.new('ShaderNodeTexCoord')
    sp = N.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sp.inputs[0])
    mr = N.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = -0.05
    mr.inputs['From Max'].default_value = 0.55
    nt.links.new(sp.outputs['Z'], mr.inputs['Value'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    nt.links.new(mr.outputs['Result'], mx.inputs['Factor'])
    mx.inputs[6].default_value = C.lin(L['horizon']) + (1,)
    mx.inputs[7].default_value = C.lin(L['zenith']) + (1,)
    bg_cam = N.new('ShaderNodeBackground')
    nt.links.new(mx.outputs[2], bg_cam.inputs['Color'])
    bg_amb = N.new('ShaderNodeBackground')
    bg_amb.inputs['Color'].default_value = C.lin(L['amb']) + (1,)
    bg_amb.inputs['Strength'].default_value = L['amb_k']
    lp = N.new('ShaderNodeLightPath')
    ms = N.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], ms.inputs[0])
    nt.links.new(bg_amb.outputs[0], ms.inputs[1])
    nt.links.new(bg_cam.outputs[0], ms.inputs[2])
    nt.links.new(ms.outputs[0], out.inputs['Surface'])
    for o in [o for o in bpy.data.objects if o.name.startswith('look_')]:
        bpy.data.objects.remove(o, do_unlink=True)
    if L['moon'] > 0:
        m = C.light('look_moon', 'SUN', (0, 0, 50), L['moon'], L['moon_col'], shadow=True)
        m.rotation_mode = 'XYZ'
        m.rotation_euler = tuple(math.radians(a) for a in L['moon_dir'])
    sc.view_settings.exposure = L['exposure']
    post = {k: L[k] for k in ('bloom', 'vignette', 'grain', 'desat', 'tint')}
    sc['post'] = json.dumps(post)
    sc['look'] = name
    return L


# ----------------------------------------------------------------------------- post grade (numpy, per frame)
def post(path, params, seed=0):
    """Grade a rendered PNG in place: bloom, desaturate + tint, vignette, grain."""
    if isinstance(params, str):
        params = json.loads(params)
    im = Image.open(path).convert('RGB')
    a = np.asarray(im, np.float32) / 255.0
    h, w = a.shape[:2]
    if params.get('bloom', 0) > 0:
        lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        hi = a * np.clip((lum - 0.62) / 0.38, 0, 1)[..., None]
        small = Image.fromarray((hi * 255).astype(np.uint8)).resize((w // 8, h // 8), Image.BILINEAR)
        b1 = np.asarray(small.filter(ImageFilter.GaussianBlur(3)).resize((w, h), Image.BILINEAR), np.float32) / 255
        b2 = np.asarray(small.filter(ImageFilter.GaussianBlur(12)).resize((w, h), Image.BILINEAR), np.float32) / 255
        a = a + params['bloom'] * (0.8 * b1 + 1.4 * b2)
    d = params.get('desat', 0)
    if d > 0:
        lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        a = a * (1 - d) + lum[..., None] * d
    tint = params.get('tint', (1, 1, 1))
    if tuple(tint) != (1, 1, 1):
        a = a * np.array(tint, np.float32)
    v = params.get('vignette', 0)
    if v > 0:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r2 = ((xx / w - 0.5) / 0.5) ** 2 * 0.8 + ((yy / h - 0.5) / 0.5) ** 2
        a = a * (1 - v * np.clip(r2 - 0.25, 0, None) / 1.55)[..., None]
    g = params.get('grain', 0)
    if g > 0:
        rng = np.random.default_rng(seed)
        a = a + (rng.standard_normal((h // 2, w // 2)).astype(np.float32).repeat(2, 0).repeat(2, 1)[:h, :w, None] * g)
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(path)
