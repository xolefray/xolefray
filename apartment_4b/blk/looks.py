"""looks.py - lighting/grade presets for "Apartment 4B". apply(name, *sets, t=0) sets the world ambient, the post
grade that render.py applies to every frame, and (for every set handle passed) that set's practical lights.

LOOKS
  hall_night  dim corridor, warm ceiling bulb, warm glow from 4A, red EXIT (S01-S02)
  morning     bright, flat, slightly cold daylight (S03-S04)
  midnight    cool blue 4A interior; the hallway under a single buzzing YELLOW bulb (S05-S06; pass t)
  flashlight  pitch dark 4B, only Leo's phone beam (fx.PhoneBeam) (S07-S09)
  dark_blue   near-dark blue shadow, silhouettes readable (S10-S11; also any 'blackout' beat)
  white_snap  harsh flat white overhead, hard shadows (S12-S13)
Every look has a dark-blue floor ('lift') so no frame is ever pure black (blackdetect-safe).

    looks.apply('midnight', hall, t=t)        # in build() AND (cheap) again in pose(t) to switch / animate
    looks.peephole(True)                      # peephole POV for this frame (fisheye + round mask in post)
    looks.peephole(False)
    looks.grade(exposure=-0.4, lift=...)      # tweak the current post grade for this frame
apply() is idempotent and cheap after the first call (only values change), so calling it every frame, or switching
look mid-shot (breaker blackout, light-switch snap), is fine.
"""
import json
import math
import numpy as np
import bpy
from PIL import Image, ImageFilter
from . import core as C

_BASE = dict(amb=(40, 46, 70), amb_k=0.6, bloom=0.5, vignette=0.4, grain=0.02, desat=0.0, tint=(1, 1, 1),
             exposure=0.0, lift=(10, 14, 32), contrast=1.0, shadows=False)
LOOKS = {
    'hall_night': dict(amb=(58, 56, 72), amb_k=0.55, bloom=0.6, vignette=0.42, tint=(1.04, 1.0, 0.94)),
    'morning': dict(amb=(160, 168, 186), amb_k=0.6, bloom=0.3, vignette=0.18, grain=0.012, desat=0.12,
                    tint=(0.96, 1.0, 1.05), exposure=-0.45, lift=(16, 18, 26)),
    'midnight': dict(amb=(36, 50, 96), amb_k=0.7, bloom=0.65, vignette=0.45, grain=0.025, tint=(0.94, 0.98, 1.08)),
    'flashlight': dict(amb=(16, 22, 50), amb_k=0.35, bloom=0.7, vignette=0.5, grain=0.03, lift=(11, 15, 36),
                       contrast=1.08, shadows=True),
    'dark_blue': dict(amb=(40, 62, 140), amb_k=0.9, bloom=0.5, vignette=0.45, grain=0.03, desat=0.15,
                      tint=(0.9, 0.98, 1.12), lift=(11, 16, 38)),
    'white_snap': dict(amb=(200, 204, 214), amb_k=0.45, bloom=0.25, vignette=0.12, grain=0.015, desat=0.3,
                       tint=(0.98, 1.0, 1.03), exposure=-0.2, contrast=1.15, lift=(14, 16, 22), shadows=True),
}
for _k in LOOKS:
    LOOKS[_k] = dict(_BASE, **LOOKS[_k])

POST_KEYS = ('bloom', 'vignette', 'grain', 'desat', 'tint', 'lift', 'contrast')


def _world(L):
    sc = bpy.context.scene
    w = sc.world or bpy.data.worlds.new('World')
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    bg = nt.nodes.get('LOOK_BG')
    if bg is None:
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputWorld')
        bg = nt.nodes.new('ShaderNodeBackground')
        bg.name = 'LOOK_BG'
        nt.links.new(bg.outputs[0], out.inputs['Surface'])
        for a, v in (('use_sun_shadow', False), ('sun_threshold', 1000.0)):
            try:
                setattr(w, a, v)
            except Exception:
                pass
    bg.inputs['Color'].default_value = C.lin(L['amb']) + (1,)
    bg.inputs['Strength'].default_value = L['amb_k']


def apply(name='hall_night', *sets, t=0.0, **over):
    """Set world ambient + post grade (+ each set's practical lights via set.look(name, t)). Cheap to repeat."""
    L = dict(LOOKS[name]); L.update(over)
    sc = bpy.context.scene
    _world(L)
    sc.view_settings.exposure = L['exposure']
    sh = bool(L['shadows'])
    try:
        sc.eevee.use_shadows = sh
    except Exception:
        pass
    post = {k: L[k] for k in POST_KEYS}
    old = json.loads(sc['post']) if 'post' in sc.keys() else {}
    if old.get('peep'):
        post['peep'] = old['peep']
    sc['post'] = json.dumps(post)
    sc['look'] = name
    for s in sets:
        s.look(name, t)
    return L


switch = apply


def grade(**kw):
    """Override post-grade values for the current frame (bloom, vignette, grain, desat, tint, lift, contrast) or
    exposure. Call after apply() in pose(t)."""
    sc = bpy.context.scene
    p = json.loads(sc['post']) if 'post' in sc.keys() else {}
    if 'exposure' in kw:
        sc.view_settings.exposure = kw.pop('exposure')
    p.update(kw)
    sc['post'] = json.dumps(p)


def peephole(on=True, cam=None, lens=6.5, r=450, cy=1000, cx=540, feather=60, barrel=0.32, rim=(4, 5, 10)):
    """Peephole POV for this frame. Sets cam lens (~88 deg across the circle) and adds to the post stage: barrel
    (fisheye) distortion + a soft dark lens falloff inside + a round feathered mask (rim colour outside: near-black,
    never pure black). r / cy / cx / feather are in FULL-RES pixels (1080x1920); scaled automatically at --pct 50.
    Call every frame from pose(t): peephole(True, cam) in the peephole beats, peephole(False) elsewhere."""
    sc = bpy.context.scene
    p = json.loads(sc['post']) if 'post' in sc.keys() else {}
    if on:
        p['peep'] = dict(r=r, cy=cy, cx=cx, feather=feather, barrel=barrel, rim=list(rim))
        if cam is not None:
            cam.data.lens = lens
    else:
        p.pop('peep', None)
    sc['post'] = json.dumps(p)


# ----------------------------------------------------------------------------- post grade (numpy, per frame)
_MAPS = {}
_LUM = np.array([0.2126, 0.7152, 0.0722], np.float32)


def _vig(h, w, v):
    key = ('vig', h, w, v)
    if key not in _MAPS:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r2 = ((xx / w - 0.5) / 0.5) ** 2 * 0.8 + ((yy / h - 0.5) / 0.5) ** 2
        _MAPS[key] = (1 - v * np.clip(r2 - 0.25, 0, None) / 1.55).astype(np.float32)[..., None]
    return _MAPS[key]


def _peep_map(h, w, q):
    """Bilinear source indices (flat) + weights + mask, computed once per size/params, only inside the circle bbox."""
    s = w / 1080.0
    key = (h, w, q['r'], q['cy'], q['cx'], q['feather'], q['barrel'])
    if key in _MAPS:
        return _MAPS[key]
    R, cy, cx, fe, k = q['r'] * s, q['cy'] * s, q['cx'] * s, q['feather'] * s, q['barrel']
    pad = R + fe
    y0b, y1b = max(0, int(cy - pad)), min(h, int(cy + pad) + 1)
    x0b, x1b = max(0, int(cx - pad)), min(w, int(cx + pad) + 1)
    yy, xx = np.mgrid[y0b:y1b, x0b:x1b].astype(np.float32)
    dx, dy = (xx - cx) / R, (yy - cy) / R
    r2 = dx * dx + dy * dy
    f = (1 + k * r2) / (1 + k)
    sx = np.clip(cx + dx * f * R, 0, w - 1.001)
    sy = np.clip(cy + dy * f * R, 0, h - 1.001)
    xi, yi = np.floor(sx).astype(np.int64), np.floor(sy).astype(np.int64)
    fx, fy = (sx - xi).astype(np.float32), (sy - yi).astype(np.float32)
    i00 = (yi * w + xi).ravel()
    wts = [((1 - fx) * (1 - fy)).ravel()[:, None], (fx * (1 - fy)).ravel()[:, None],
           ((1 - fx) * fy).ravel()[:, None], (fx * fy).ravel()[:, None]]
    d = np.sqrt(r2) * R
    m = np.clip((R - d) / fe + 0.5, 0, 1)
    m = m * m * (3 - 2 * m)
    shade = np.clip(1 - 0.45 * np.clip(np.sqrt(r2), 0, 1) ** 3, 0, 1)
    _MAPS[key] = ((y0b, y1b, x0b, x1b), (i00, i00 + 1, i00 + w, i00 + w + 1), wts,
                  (m * shade).astype(np.float32)[..., None], m.astype(np.float32)[..., None])
    return _MAPS[key]


def post(path, params, seed=0):
    """Grade a rendered PNG in place: bloom, desaturate + tint, contrast, vignette, grain, black lift, peephole."""
    if isinstance(params, str):
        params = json.loads(params)
    im = Image.open(path).convert('RGB')
    a = np.asarray(im, np.float32) * (1.0 / 255.0)
    h, w = a.shape[:2]
    if params.get('bloom', 0) > 0:
        small = im.resize((w // 8, h // 8), Image.BILINEAR)
        sa = np.asarray(small, np.float32) * (1.0 / 255.0)
        hi = sa * np.clip((sa @ _LUM - 0.62) / 0.38, 0, 1)[..., None]
        hs = Image.fromarray((hi * 255).astype(np.uint8))
        b1 = hs.filter(ImageFilter.GaussianBlur(3))
        b2 = hs.filter(ImageFilter.GaussianBlur(12))
        bb = Image.blend(b1, b2, 0.636).resize((w, h), Image.BILINEAR)     # 0.8*b1 + 1.4*b2 = 2.2*blend
        a += np.asarray(bb, np.float32) * (params['bloom'] * 2.2 / 255.0)
    d = params.get('desat', 0)
    if d > 0:
        lum = a @ _LUM
        a *= (1 - d)
        a += lum[..., None] * d
    tint = params.get('tint', (1, 1, 1))
    c = params.get('contrast', 1.0)
    if tuple(tint) != (1, 1, 1) or c != 1.0:
        a *= np.array(tint, np.float32) * c
        if c != 1.0:
            a += np.float32(0.45 * (1 - c))
    v = params.get('vignette', 0)
    if v > 0:
        a *= _vig(h, w, v)
    g = params.get('grain', 0)
    if g > 0:
        rng = np.random.default_rng(seed)
        n = rng.standard_normal((h // 2, w // 2), dtype=np.float32) * np.float32(g)
        a += n.repeat(2, 0).repeat(2, 1)[:h, :w, None]
    np.clip(a, 0, 1, out=a)
    lift = params.get('lift')
    if lift:
        lf = np.array(lift, np.float32) / 255.0
        a *= (1 - lf)
        a += lf
    q = params.get('peep')
    if q:
        (y0, y1, x0, x1), idx, wts, ms, m = _peep_map(h, w, q)
        flat = a.reshape(-1, 3)
        src = flat[idx[0]] * wts[0] + flat[idx[1]] * wts[1] + flat[idx[2]] * wts[2] + flat[idx[3]] * wts[3]
        rim = np.array(q.get('rim', (4, 5, 10)), np.float32) / 255.0
        out = np.empty_like(a)
        out[:] = rim
        out[y0:y1, x0:x1] = src.reshape(y1 - y0, x1 - x0, 3) * ms + rim * (1 - m)
        a = out
    Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(path, compress_level=1)
