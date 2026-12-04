"""set_phone.py - THE SKY IS A PHONE SCREEN: the giant battery sun, sky status glyphs, the colossal charging cord
and the battery-driven world looks.  Owner: SKY agent.  (Original generic designs: no real OS / logo / font.)

CONTRACT (exact signatures)
    SUN_DIR                          unit world direction cam -> battery sun: toward -Z (behind the hero row of
                                     houses seen from the street), 22 deg up.
    SUN_DIST = 105.0                 how far along the direction the sun / glyph quads sit (see GOTCHAS)
    aim_dir(cam, px, py) -> (x,y,z)  world direction that lands on pixel (px, py) of the 1080x1920 reference frame
                                     for this camera (roll and fov honoured).  dir = aim_dir(cam, 540, 320)
    battery_sun(cam, pct, t, dir=None, size=1.0, state=None, prev=None, since=None, alpha=1.0,
                sweat=0.0, face=None, layout=None, dist=SUN_DIST, rays=1.0, glow=1.0) -> [items]   (4 items)
        state: None | 'lowpower' (yellow) | 'charging' (green + bolt, gentle pulse) | 'off' (dim empty outline,
               screen asleep) | 'asleep' (faint outline, closed eyes, floating z's: the night)
        colours (continuity rule 1): green 21-100, red 1-20 (<= 5 also flashes + shakes), empty red outline at 0.
        prev / since: tick animation.  since < 0 -> still shows prev.  0..0.3 s the digits roll odometer-style
               from prev to pct (multi-step drops count down), the icon squash-pops and flashes white;
               settles by ~0.6 s.  Pass the shot time of the tick as `since = t - t_tick`.
        sweat 0..1: nervous sweat drop on the top-right corner (S07).  face: None | 'nervous' | 'asleep'
               (eyes on the battery body; 'asleep' is automatic for state 'asleep').
        layout: 'under' (default: digits under the battery) | 'side' (digits right of it) | 'inside'.
        rays / glow: 0..1+ multipliers for the rotating rays and the halo.  alpha multiplies everything.
    sun_px(cam, dir=None, size=1.0, pct=42, layout=None, dist=SUN_DIST) -> (cx, cy, w_px, h_px)
        centre + size of the icon (battery body + digits, no glow) in 1080x1920 reference px.
    phone_look(pct, t=0.0, mode=None, center=None, radius=30, sun_dir=None) -> {'sky','light','post','fog','shadows'}
        mode None picks by pct: >= 21 'day' (100 = extra crisp), 15-20 'alert', 6-14 'dusk' (dims toward 6),
        1-5 'dim', 0 'off'.  Explicit modes: 'day', 'alert' (sky pulses red, period 0.5 s, red peak at t=0),
        'lowpower', 'dim', 'off', 'charge', 'dusk'.  The sky glow sits on sun_dir (default SUN_DIR).
    look_mix(a, b, k) -> look          blend two looks (sky/light/post/fog mixed; shadows numbers blended)
    status_icon(cam, name, t, dir=None, at=None, size=1.0, alpha=1.0, color=None, **kw) -> [items]  (2 items)
        names: 'clock' (kw text='4:20'), 'wifi' (kw bars=3, 0..3 lit arcs), 'signal' (kw bars=4, 0..4 lit),
               'plane' (orange, bright), 'bolt', 'rotate', 'lock'.  at=(px,py) places it by pixel (aim_dir),
               else dir (default SUN_DIR).  size 1.0 = about 300 px tall at fov 42.  kw: pop=0..1 (scale-in),
               glow=1.0, dist=SUN_DIST, pulse=0..1 (brightness throb).  bars may be a float: the next arc /
               bar fades in with the fraction (lights 'one by one').
    veil_items(cam, dir=None, t=0.0, n=5, seed=0, dist=None, spread=1.0, alpha=0.55) -> [items]   (n items)
        thin wispy camera-facing cloud streaks IN FRONT of a sky glyph / the sun (at 0.6 x its distance), drifting
        with t: "behind thin clouds" for the telescope shots.
    cord_items(t=0.0, plugged=1.0) -> [items]  (105 items: 83 cached static + plug/light)
    CORD = {'hill' (plateau top centre, y 34), 'plug' (plug bottom centre), 'plug_top', 'light', 'near' (feet of a
            person dwarfed beside the plug, on the plateau), 'near_yaw', 'radius' 8, 'travel' 7,
            'cams': {'cord_wide', 'cord_reveal_a', 'cord_reveal_b', 'cord_near'} (also in CAMS),
            'sun_px': {cam name: (px, py)} where the battery sun should go in each cord cam,
            'sun_dir': the one world direction for the reveal pair (aimed from cord_reveal_b at (660, 300))}
        The hill is at (-50, 0, -236) behind the town (toward -Z, left of the default SUN_DIR).  From street level
        the hero-row roofs hide the plug; only the cable rising above the roofs shows - use the elevated cord cams
        for the reveal.  Use world.town_sky(mansion=False, layers=(1, 2)) in cord shots: the 32-high layer sits
        right in front of the plug from these cameras.
    demo_frame(pct=42, t=0.0, mode=None, state=None, prev=None, since=None, cam=None, cast=('milo','grandma'))
        -> a complete street frame dict (town + clouds + 2 avatars + battery sun aimed at (540,320) + look).

RECIPES
    Standard exterior (the hook):
        import set_town as T, world, avatar as A, set_phone as PH
        cam = PH.CAMS['hook']                                   # or your own
        d = PH.aim_dir(cam, 540, 320)
        look = PH.phone_look(42, t, sun_dir=d)                  # ALWAYS pass the same dir: the sky glow sits on it
        items = list(T.town_items()) + list(world.town_sky(mansion=False)) + A.avatar_items('milo', pose)
        items += PH.battery_sun(cam, 41, t, dir=d, size=1.22, prev=42, since=t)   # S01 tick 42 -> 41 at t=0
        frame = {'cam': cam, 'items': items, **look}
    Keep the sun in the sky strip (y 170-470): ALWAYS aim it per camera: dir = aim_dir(cam, 540, 320).  For a
        moving camera aim it ONCE from the first camera of the beat (the sun then stays put in the world while
        the camera pans / tilts, like a real sun); re-aim per frame only when it must be glued to the frame.
    Size vs fov: the sun is a world object, so its pixel size scales with 1/tan(fov/2):
        fov 42 -> 420 px (size 1.0); fov 50 -> ~345 px (use size 1.22 for 420); fov 56 -> ~305 px (size 1.38);
        fov 30 -> ~600; fov 12 -> ~1500 px (the telescope "huge edge of the icon").  sun_px() tells you exactly.
        Rule of thumb: size = 420 / sun_px(cam, d, 1.0)[2] gives a 420 px wide icon for any camera.
    The tick: S01 frame 0: battery_sun(cam, 41, t, prev=42, since=t)  (t = shot time, tick at t=0).
        A multi-step drop (S10 100 -> 12): prev=100, since=t - t_cue: counts down in 0.3 s then pops.
    Mode changes on a cue: look = look_mix(phone_look(42, t), phone_look(5, t, 'dim'), k) with k ramping 0..1
        over ~0.25 s (or a hard cut for 'off').  S07 snap back: look_mix(dim, phone_look(100, t), k).
    Lights out ('off', S01 b4 / S09 / S19): look = phone_look(0, t, 'off'); battery_sun(cam, 0, t) (empty red
        outline, S19) or battery_sun(cam, pct, t, state='asleep') (S09 night).  Use town_items(time='night') so
        windows glow, and add overlay 'eyes'.  The look is navy, never black: avatars read as dark silhouettes.
    Charging morning (S09 b2-b3): look = phone_look(100, t, 'charge'); battery_sun(cam, 100, t, state='charging');
        items += cord_items(t, plugged=k) with k going 0 -> 1 over ~0.25 s on s09_cord; cam = CORD['cams'][...].
    Telescope (S11): cam = {'pos': p, 'target': ..., 'fov': 12}; status_icon(cam, 'clock', t, at=(540, 900),
        text='4:20', size=0.3) + veil_items(cam, aim_dir(cam, 540, 900), t) ... (size 0.3 at fov 12 ~ 330 px tall).
        battery_sun with a fov-12 camera is ~1500 px wide: aim it so only an edge is in frame for "past the icon".

GOTCHAS
    * Every sun / glyph quad sits SUN_DIST = 105 units from the camera.  That is INSIDE the fog start (120) of every
      phone_look and world.look, so the icon is never fogged (it stays crisp and saturated), and it is still far
      behind houses, trees, people and the 32-high cloud layer as seen from the street (they occlude it correctly).
      Clouds of the 58 / 85 layers are further away and are drawn BEHIND the sun.  Things closer than ~100 units
      (a giant prop, the cord seen from far away is NOT closer) will cover it - by design.
      If you place a camera > 30 units up, the 32 layer may sit right on the icon; move dir with aim_dir.
    * The icon is unlit + barely emissive: post bloom does NOT smear it; its glow is its own additive halo.  In very
      bright looks keep post bloom <= 0.3 or the halo over-brightens the sky (phone_look already does).
    * 'off' / 'dim' looks darken everything via light + grade; the sun is self-lit and still shows. alpha < 1 if
      you want it fainter.  'off' keeps shadows weak (0.15) so silhouettes do not go to black.
    * Shake at <= 5 % and the squash-pop are in screen space (camera right/up), cached textures, no re-draw.
    * battery_sun / status_icon build their textures once per integer state (cached in _IMG); first use of a new
      state costs 20-60 ms, later frames ~0.2 ms.  Use tex_key-stable inputs (ints) - pct is rounded.
    * The key light does NOT come from the sun (the sun is behind the houses; a true backlight muddies faces).
      phone_look keeps the key front-lit like world.look('day').
COSTS:  battery_sun 4 items, status_icon 2 items, veil n items, cord_items 105 items, phone_look 0 items.
        Measured (1080x1920, hook frame, 1424 items): 0.50 s with sun + phone_look vs 0.445 s town + world.look
        (+0.05 s GPU).  Python: 0.2 ms per frame warm; a NEW texture state (first frame of each tick phase, flash
        step, ...) costs 30-120 ms once, so the first 0.3 s of a tick costs ~1 s total the first time only.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import set_sky as S
from engine import look_at, mat_trs, trans, rot_x, rot_y, rot_z, scale_m

REF_W, REF_H = 1080, 1920
SUN_DIST = 105.0
_EL = math.radians(22.0)
SUN_DIR = (0.0, round(math.sin(_EL), 6), round(-math.cos(_EL), 6))

# ---------------------------------------------------------------- palette (rule 1)
SUN_GREEN = (64, 232, 104)
SUN_RED = (255, 50, 64)
SUN_FLASH = (255, 238, 232)
SUN_YELLOW = (255, 206, 30)
SUN_EMPTY = (238, 56, 70)
SUN_OFF = (128, 150, 214)
SUN_SLEEP = (176, 196, 255)
INK = (16, 18, 42)
PLANE_ORANGE = (255, 150, 20)

DROP_S = 0.3          # digits roll prev -> pct over this many seconds
RED_HZ = 3.4          # <= 5 % flash rate
ICON_PX = 420.0       # reference icon width (px) at fov 42, size 1.0
GLYPH_PX = 300.0      # reference glyph height (px) at fov 42, size 1.0
DEFAULT_LAYOUT = 'under'

_IMG = {}


# ================================================================ small helpers
def _clamp(v, a=0.0, b=1.0):
    return a if v < a else (b if v > b else v)


def _mix(a, b, u):
    return tuple(int(round(a[i] + (b[i] - a[i]) * u)) for i in range(3))


def _lighter(c, u):
    return _mix(c, (255, 255, 255), u)


def _darker(c, u):
    return _mix(c, (0, 0, 0), u)


def _unit(v):
    v = np.asarray(v, float)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else np.array([0.0, 0.0, -1.0])


_FONT_FILES = [
    ('/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf', True),
    ('/usr/share/fonts/opentype/inter/InterDisplay-Black.otf', False),
    ('/usr/share/fonts/opentype/inter/Inter-Black.otf', False),
    ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', False),
]
_FONTS = {}


def _font(px):
    import os
    px = max(6, int(round(px)))
    f = _FONTS.get(px)
    if f is None:
        for path, var in _FONT_FILES:
            if not os.path.exists(path):
                continue
            try:
                f = ImageFont.truetype(path, px)
                if var:
                    f.set_variation_by_axes([900])
                break
            except Exception:
                f = None
        if f is None:
            f = ImageFont.load_default(px)
        _FONTS[px] = f
    return f


def _vgrad(size, stops, y0, y1):
    """RGB image (size) with a vertical gradient between rows y0..y1 through colour stops [(u, rgb), ...]."""
    w, h = size
    ys = np.arange(h, dtype=float)
    u = np.clip((ys - y0) / max(1.0, (y1 - y0)), 0, 1)
    us = [s[0] for s in stops]
    cols = np.array([s[1] for s in stops], float)
    out = np.zeros((h, 3))
    for c in range(3):
        out[:, c] = np.interp(u, us, cols[:, c])
    arr = np.repeat(out[:, None, :], w, axis=1).astype(np.uint8)
    return Image.fromarray(arr, 'RGB')


def _cam_basis(cam):
    """(right, up, forward) unit vectors of the camera (roll honoured), as numpy arrays."""
    V = look_at(cam['pos'], cam['target'], roll=cam.get('roll', 0.0))
    return V[0, :3].copy(), V[1, :3].copy(), -V[2, :3].copy()


def _fpx(cam):
    """focal length in 1080x1920 reference px."""
    return (REF_H / 2.0) / math.tan(math.radians(float(cam.get('fov', 40.0))) / 2.0)


# ================================================================ aiming
def aim_dir(cam, px, py):
    """World unit direction that projects onto reference pixel (px, py) (1080x1920, origin top-left)."""
    r, u, f = _cam_basis(cam)
    th = math.tan(math.radians(float(cam.get('fov', 40.0))) / 2.0)
    nx = (px / REF_W) * 2.0 - 1.0
    ny = 1.0 - (py / REF_H) * 2.0
    d = f + nx * th * (REF_W / REF_H) * r + ny * th * u
    d = _unit(d)
    return (float(d[0]), float(d[1]), float(d[2]))


def _anchor(cam, dir, dist):
    d = _unit(dir if dir is not None else SUN_DIR)
    p = np.asarray(cam['pos'], float) + d * dist
    r, u, f = _cam_basis(cam)
    depth = float(np.dot(p - np.asarray(cam['pos'], float), f))
    return p, r, u, f, depth


def _project_ref(cam, p):
    r, u, f = _cam_basis(cam)
    v = np.asarray(p, float) - np.asarray(cam['pos'], float)
    z = float(np.dot(v, f))
    if z <= 1e-6:
        return float('nan'), float('nan'), z
    fp = _fpx(cam)
    return REF_W / 2.0 + fp * float(np.dot(v, r)) / z, REF_H / 2.0 - fp * float(np.dot(v, u)) / z, z


# ================================================================ battery icon layout (units)
# content box (body + nub + digits) in icon units; the icon's world width = size * ICON_W(dist)
_LAY = {
    #            body w, body h, digit cap, digits placement
    'under':  dict(bw=830.0, bh=350.0, cap=226.0),
    'side':   dict(bw=560.0, bh=300.0, cap=230.0),
    'inside': dict(bw=900.0, bh=420.0, cap=240.0),
}
_MARGIN = 110.0       # canvas margin around the content (ink edge, sweat drop, zzz, squash)


def _lay(layout):
    return layout if layout in _LAY else DEFAULT_LAYOUT


def _digit_metrics(cap):
    f = _font(400)
    bb = f.getbbox('8', anchor='ls')
    capr = -bb[1] / 400.0                         # cap height / font px
    fs = cap / capr
    fd = _font(fs)
    dw = max(fd.getlength(c) for c in '0123456789')
    fp = _font(fs * 0.62)
    pw = fp.getlength('%')
    return fs, dw, pw


def _content_box(layout, ndig):
    """-> dict of geometry in units: content W,H and the positions of body / nub / digit slot (origin top-left
    of the content box).  Cached."""
    k = ('box', _lay(layout), int(ndig))
    if k not in _IMG:
        _IMG[k] = _content_box_calc(layout, ndig)
    return _IMG[k]


def _content_box_calc(layout, ndig):
    L = _LAY[_lay(layout)]
    bw, bh, cap = L['bw'], L['bh'], L['cap']
    nub_w, nub_h = 0.13 * bh, 0.40 * bh
    fs, dw, pw = _digit_metrics(cap)
    tw = ndig * dw * 0.96 + 0.04 * fs + pw
    lay = _lay(layout)
    if lay == 'under':
        W = max(bw + nub_w, tw)
        gap = 0.12 * bh
        H = bh + gap + cap
        bx = (W - (bw + nub_w)) / 2.0
        g = dict(body=(bx, 0.0, bx + bw, bh), digits=((W - tw) / 2.0, bh + gap + cap))
    elif lay == 'side':
        gap = 0.16 * bh
        W = bw + nub_w + gap + tw
        H = max(bh, cap * 1.25)
        by = (H - bh) / 2.0
        g = dict(body=(0.0, by, bw, by + bh), digits=(bw + nub_w + gap, H / 2.0 + cap / 2.0))
    else:
        W, H = bw + nub_w, bh
        g = dict(body=(0.0, 0.0, bw, bh), digits=((bw - tw) / 2.0, bh / 2.0 + cap / 2.0))
    x0, y0, x1, y1 = g['body']
    g['nub'] = (x1 - 0.02 * bh, (y0 + y1) / 2 - nub_h / 2, x1 + nub_w, (y0 + y1) / 2 + nub_h / 2)
    g.update(W=W, H=H, bh=bh, cap=cap, fs=fs, dw=dw, pw=pw, tw=tw)
    return g


# ================================================================ battery icon drawing
def _digit_layer(cw, ch, s, g, ox, oy, a_str, b_str, phase, down):
    """two L masks (fill, stroke) of the number at canvas scale s; chars that differ between a_str and b_str roll."""
    fs, dw = g['fs'] * s, g['dw'] * s
    f = _font(fs)
    fp = _font(fs * 0.62)
    sw = max(1, int(round(0.085 * fs)))
    swp = max(1, int(round(0.10 * fs * 0.62)))
    fill = Image.new('L', (cw, ch), 0)
    strk = Image.new('L', (cw, ch), 0)
    cap = g['cap'] * s
    x0 = ox + g['digits'][0] * s
    base = oy + g['digits'][1] * s
    roll_h = cap * 1.12

    def put(txt, x, y, font, sww, clip=None, val=255):
        for img, st in ((strk, sww), (fill, 0)):
            if clip is None:
                ImageDraw.Draw(img).text((x, y), txt, font=font, fill=255, anchor='ls', stroke_width=st,
                                         stroke_fill=255)
            else:
                tmp = Image.new('L', (cw, ch), 0)
                ImageDraw.Draw(tmp).text((x, y), txt, font=font, fill=255, anchor='ls', stroke_width=st,
                                         stroke_fill=255)
                m = Image.new('L', (cw, ch), 0)
                ImageDraw.Draw(m).rectangle(clip, fill=255)
                tmp = Image.fromarray(np.minimum(np.asarray(tmp), np.asarray(m)))
                img.paste(255, (0, 0), tmp.point(lambda v: v * val // 255))

    def centred(txt):
        # digits right-aligned to a fixed grid so the % never jumps; string centred as a whole
        return x0 + (g['tw'] * s - (len(txt) * dw * 0.96 + 0.04 * fs + fp.getlength('%'))) / 2.0

    if phase <= 0.0 or a_str == b_str:
        txt = a_str if phase < 0.5 or a_str == b_str else b_str
        x = centred(txt)
        for i, c in enumerate(txt):
            put(c, x + i * dw * 0.96 + (dw - f.getlength(c)) / 2.0, base, f, sw)
        put('%', x + len(txt) * dw * 0.96 + 0.04 * fs, base, fp, swp)
        return fill, strk
    # rolling: align right so units stay over units
    n = max(len(a_str), len(b_str))
    A, B = a_str.rjust(n), b_str.rjust(n)
    x = centred('0' * n)
    sgn = 1.0 if down else -1.0
    clip_pad = cap * 0.07
    for i in range(n):
        cx = x + i * dw * 0.96
        ca, cb = A[i], B[i]
        clip = (int(cx - sw * 2), int(base - cap - clip_pad), int(cx + dw + sw * 2), int(base + clip_pad))
        if ca == cb:
            if ca != ' ':
                put(ca, cx + (dw - f.getlength(ca)) / 2.0, base, f, sw)
            continue
        if ca != ' ':
            put(ca, cx + (dw - f.getlength(ca)) / 2.0, base + sgn * phase * roll_h, f, sw, clip)
        if cb != ' ':
            put(cb, cx + (dw - f.getlength(cb)) / 2.0, base - sgn * (1.0 - phase) * roll_h, f, sw, clip)
    put('%', x + n * dw * 0.96 + 0.04 * fs, base, fp, swp)
    return fill, strk


def _bolt_poly(cx, cy, h):
    w = h * 0.62
    pts = [(0.10, -0.50), (-0.34, 0.06), (-0.02, 0.06), (-0.12, 0.50), (0.34, -0.08), (0.02, -0.08), (0.14, -0.50)]
    return [(cx + x * w * 1.6, cy + y * h) for (x, y) in pts]


def _icon_image(spec):
    """spec = (layout, ndig, kind, col, a_str, b_str, phase, down, fill, flash, bolt, face, sweat, z, shine, res)
    kind: 'level' | 'empty' | 'off' | 'asleep'.  Returns (RGBA image, (W_units, H_units) of the content)."""
    if spec in _IMG:
        return _IMG[spec]
    (layout, ndig, kind, col, a_str, b_str, phase, down, fill, flash, bolt, face, sweat, zph, shine, res) = spec
    g = _content_box(layout, ndig)
    SS = 2
    s = res * SS / g['W']                 # canvas px per unit (supersampled)
    M = _MARGIN
    cw, ch = int(math.ceil((g['W'] + 2 * M) * s)), int(math.ceil((g['H'] + 2 * M) * s))
    ox = oy = M * s
    cv = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(cv)
    bx0, by0, bx1, by1 = [v * s for v in g['body']]
    bx0 += ox; bx1 += ox; by0 += oy; by1 += oy
    nx0, ny0, nx1, ny1 = [v * s for v in g['nub']]
    nx0 += ox; nx1 += ox; ny0 += oy; ny1 += oy
    bh = g['bh'] * s
    R = 0.24 * bh
    E = 0.045 * bh                        # ink edge
    T = 0.115 * bh                        # rim thickness
    faint = kind in ('off', 'asleep')
    if kind == 'level':
        rim = _lighter(col, 0.80 if col != SUN_RED and not (col[0] > 250 and col[1] < 200) else 0.62)
        inner = (14, 22, 46)
        ink = INK
    elif kind == 'empty':
        rim = col
        inner = (34, 14, 26)
        ink = INK
    else:
        rim = col
        inner = (10, 14, 40)
        ink = (6, 8, 26)
    ia = 236 if not faint else 150
    # ---- body + nub: ink edge, rim, interior
    d.rounded_rectangle([nx0 - E, ny0 - E, nx1 + E, ny1 + E], 0.10 * bh + E, fill=ink + (255 if not faint else 170,))
    d.rounded_rectangle([bx0 - E, by0 - E, bx1 + E, by1 + E], R + E, fill=ink + (255 if not faint else 170,))
    d.rounded_rectangle([nx0, ny0, nx1, ny1], 0.10 * bh, fill=rim + (255,))
    d.rounded_rectangle([bx0, by0, bx1, by1], R, fill=rim + (255,))
    ix0, iy0, ix1, iy1 = bx0 + T, by0 + T, bx1 - T, by1 - T
    # clear then paint interior (keeps alpha < 255 there)
    d.rounded_rectangle([ix0, iy0, ix1, iy1], R - T, fill=(0, 0, 0, 0))
    d.rounded_rectangle([ix0, iy0, ix1, iy1], R - T, fill=inner + (ia,))
    # inner bevel line just inside the rim (toy depth)
    d.rounded_rectangle([ix0, iy0, ix1, iy1], R - T, outline=_darker(rim, 0.35) + (200,), width=max(1, int(0.02 * bh)))
    # ---- fill bar
    if kind == 'level' and fill > 0:
        gp = 0.075 * bh
        fx0, fy0, fx1, fy1 = ix0 + gp, iy0 + gp, ix1 - gp, iy1 - gp
        fw = max(0.07, min(1.0, fill)) * (fx1 - fx0)
        fm = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(fm).rounded_rectangle([fx0, fy0, fx0 + fw, fy1], max(1, R - T - gp), fill=255)
        grad = _vgrad((cw, ch), [(0, _lighter(col, 0.55)), (0.38, _lighter(col, 0.12)), (0.62, col),
                                 (1, _darker(col, 0.20))], fy0, fy1)
        cv.paste(grad, (0, 0), fm)
        # glossy highlight stripe
        hh = (fy1 - fy0)
        if fw > 0.12 * hh:
            d.rounded_rectangle([fx0 + 0.06 * hh, fy0 + 0.08 * hh, fx0 + fw - 0.06 * hh, fy0 + 0.22 * hh],
                                0.07 * hh, fill=(255, 255, 255, 150))
        # charging shine sweep (a soft lighter band moving across the fill)
        if shine is not None:
            sx = fx0 + (fx1 - fx0) * shine
            sm = Image.new('L', (cw, ch), 0)
            bw_ = 0.35 * hh
            ImageDraw.Draw(sm).polygon([(sx - bw_, fy1), (sx, fy1), (sx + bw_, fy0), (sx + 2 * bw_ * 0.5, fy0)],
                                       fill=110)
            sm = Image.fromarray(np.minimum(np.asarray(sm), np.asarray(fm)))
            cv.paste((255, 255, 255, 255), (0, 0), sm)
    # ---- bolt (charging)
    if bolt:
        cx_, cy_ = (ix0 + ix1) / 2, (iy0 + iy1) / 2
        hb = (iy1 - iy0) * 0.92
        poly = _bolt_poly(cx_, cy_, hb)
        bm = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(bm).polygon(poly, fill=255)
        bm_out = bm.filter(ImageFilter.MaxFilter(int(0.09 * bh) | 1))
        cv.paste(INK + (255,), (0, 0), bm_out)
        cv.paste(_vgrad((cw, ch), [(0, (255, 255, 255)), (1, (255, 240, 150))], cy_ - hb / 2, cy_ + hb / 2),
                 (0, 0), bm)
    # ---- face on the body
    if face in ('nervous', 'asleep'):
        cx_, cy_ = (ix0 + ix1) / 2, (iy0 + iy1) / 2
        ew = (iy1 - iy0) * 0.26
        for sx_ in (-1, 1):
            ex = cx_ + sx_ * (ix1 - ix0) * 0.17
            ey = cy_ - (iy1 - iy0) * 0.04
            if face == 'nervous':
                d.ellipse([ex - ew * 1.0 - E, ey - ew * 1.25 - E, ex + ew * 1.0 + E, ey + ew * 1.25 + E], fill=INK + (255,))
                d.ellipse([ex - ew, ey - ew * 1.25, ex + ew, ey + ew * 1.25], fill=(255, 255, 255, 255))
                pr = ew * 0.5
                px_ = ex + ew * 0.38
                py_ = ey + ew * 0.25
                d.ellipse([px_ - pr, py_ - pr, px_ + pr, py_ + pr], fill=INK + (255,))
                d.ellipse([px_ - pr * 0.25 - pr * 0.3, py_ - pr * 0.55, px_ - pr * 0.25 + pr * 0.1, py_ - pr * 0.15],
                          fill=(255, 255, 255, 255))
                # worried brow
                d.line([(ex - ew * 0.9, ey - ew * 1.55 - sx_ * ew * 0.25), (ex + ew * 0.9, ey - ew * 1.55 + sx_ * ew * 0.25)],
                       fill=(255, 255, 255, 255), width=max(1, int(0.05 * bh)))
            else:
                w_ = max(1, int(0.05 * bh))
                d.arc([ex - ew, ey - ew * 0.7, ex + ew, ey + ew * 0.7], 10, 170, fill=rim + (255,), width=w_)
        if face == 'nervous':
            # wobbly mouth
            my = cy_ + (iy1 - iy0) * 0.28
            pts = [(cx_ - ew * 1.2 + i * ew * 0.3, my + (ew * 0.12 if i % 2 else -ew * 0.12)) for i in range(9)]
            d.line(pts, fill=(255, 255, 255, 255), width=max(1, int(0.04 * bh)), joint='curve')
    # ---- z's (asleep)
    if zph is not None:
        fz = _font(g['bh'] * s * 0.30)
        for k_, (dx, dy, sc) in enumerate(((0.02, 0.02, 0.6), (0.24, -0.30, 0.85), (0.50, -0.68, 1.1))):
            fzk = _font(g['bh'] * s * 0.55 * sc)
            bob = math.sin(2 * math.pi * (zph + k_ * 0.33)) * 0.04 * bh
            zx, zy = bx1 + dx * bh + 0.1 * bh, by0 + dy * bh + bob
            d.text((zx, zy), 'z', font=fzk, fill=SUN_SLEEP + (230,), anchor='lm', stroke_width=max(1, int(0.02 * bh)),
                   stroke_fill=(10, 14, 40, 200))
    # ---- digits
    if kind in ('level', 'empty'):
        fm, om = _digit_layer(cw, ch, s, g, ox, oy, a_str, b_str, phase, down)
        sh = Image.new('L', (cw, ch), 0)
        sh.paste(om, (0, int(0.025 * g['cap'] * s)))
        cv.paste(INK + (255,), (0, 0), sh)
        cv.paste(INK + (255,), (0, 0), om)
        cap = g['cap'] * s
        base = oy + g['digits'][1] * s
        if kind == 'empty':
            tg = [(0, _lighter(col, 0.25)), (1, _darker(col, 0.12))]
        else:
            if col[0] > 250 and col[1] < 200:          # red states: clearly red-tinted digits
                tg = [(0, (255, 248, 246)), (0.4, _lighter(col, 0.55)), (1, col)]
            else:
                tg = [(0, (255, 255, 255)), (0.55, (255, 255, 255)), (1, _lighter(col, 0.45))]
        cv.paste(_vgrad((cw, ch), tg, base - cap, base), (0, 0), fm)
    # ---- sweat drop on the top-right corner
    if sweat > 0.01:
        r_ = 0.16 * bh * (0.6 + 0.4 * sweat)
        cx_ = bx1 - 0.02 * bh
        cy_ = by0 - 0.02 * bh + 0.25 * bh * sweat
        dm = Image.new('L', (cw, ch), 0)
        dd = ImageDraw.Draw(dm)
        dd.ellipse([cx_ - r_, cy_ - r_, cx_ + r_, cy_ + r_], fill=255)
        dd.polygon([(cx_ - r_ * 0.92, cy_ - r_ * 0.35), (cx_, cy_ - r_ * 2.3), (cx_ + r_ * 0.92, cy_ - r_ * 0.35)], fill=255)
        cv.paste(INK + (255,), (0, 0), dm.filter(ImageFilter.MaxFilter(int(0.05 * bh) | 1)))
        cv.paste(_vgrad((cw, ch), [(0, (220, 245, 255)), (1, (90, 180, 255))], cy_ - 2.3 * r_, cy_ + r_), (0, 0), dm)
        d.ellipse([cx_ - r_ * 0.55, cy_ - r_ * 0.45, cx_ - r_ * 0.15, cy_ - r_ * 0.05], fill=(255, 255, 255, 230))
    # ---- white pop flash
    if flash > 0:
        a = np.asarray(cv).astype(np.float32)
        lum = (a[..., :3].mean(axis=2, keepdims=True) / 255.0) ** 1.5     # brighten lit parts, keep the dark glass
        a[..., :3] = a[..., :3] + (255.0 - a[..., :3]) * flash * lum
        cv = Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')
    out = cv.reduce(SS)
    res_ = (out, (g['W'], g['H']), (g['W'] + 2 * M, g['H'] + 2 * M))
    _IMG[spec] = res_
    return res_


# ================================================================ glow images
def _radial_img(key, profile, S_=256):
    k = ('radial', key)
    if k not in _IMG:
        yy, xx = np.mgrid[0:S_, 0:S_].astype(float)
        r = np.sqrt((xx - S_ / 2 + 0.5) ** 2 + (yy - S_ / 2 + 0.5) ** 2) / (S_ / 2)
        a = profile(r)
        arr = np.zeros((S_, S_, 4), np.uint8)
        arr[..., :3] = 255
        arr[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
        _IMG[k] = Image.fromarray(arr, 'RGBA')
    return _IMG[k]


def _halo_img():
    """soft white glow (tinted by the item colour via the shader? no: images carry colour) -> white, tinted per use."""
    return _radial_img('halo', lambda r: np.clip(1 - r, 0, 1) ** 2.0 * 0.75 + np.exp(-(r / 0.28) ** 2) * 0.25)


def _tinted(img_key, img, col):
    k = ('tint', img_key, tuple(col))
    if k not in _IMG:
        a = np.asarray(img).copy()
        a[..., 0], a[..., 1], a[..., 2] = col
        _IMG[k] = Image.fromarray(a, 'RGBA')
    return _IMG[k]


def _rect_glow_img(aspect):
    """blurred rounded rectangle (the icon silhouette glow), aspect = w/h of the rect."""
    aq = round(aspect, 1)
    k = ('rectglow', aq)
    if k not in _IMG:
        W = 512
        H = max(64, int(W / aq * 0.8 + 0.5))
        m = Image.new('L', (W, H), 0)
        px = W * 0.22
        py = H * 0.22
        ImageDraw.Draw(m).rounded_rectangle([px, py, W - px, H - py], (H - 2 * py) * 0.28, fill=255)
        m = m.filter(ImageFilter.GaussianBlur(min(px, py) * 0.42))
        arr = np.zeros((H, W, 4), np.uint8)
        arr[..., :3] = 255
        arr[..., 3] = np.asarray(m)
        _IMG[k] = Image.fromarray(arr, 'RGBA')
    return _IMG[k]


def _rays_img(n=12):
    k = ('rays', n)
    if k not in _IMG:
        S_ = 512
        m = Image.new('L', (S_, S_), 0)
        d = ImageDraw.Draw(m)
        c = S_ / 2
        for i in range(n):
            a = 2 * math.pi * i / n
            wa = math.radians(7.5 if i % 2 == 0 else 4.5)
            L = c * (0.98 if i % 2 == 0 else 0.78)
            d.polygon([(c + math.cos(a - wa) * c * 0.18, c + math.sin(a - wa) * c * 0.18),
                       (c + math.cos(a) * L, c + math.sin(a) * L),
                       (c + math.cos(a + wa) * c * 0.18, c + math.sin(a + wa) * c * 0.18)], fill=255)
        m = m.filter(ImageFilter.GaussianBlur(5))
        yy, xx = np.mgrid[0:S_, 0:S_].astype(float)
        r = np.sqrt((xx - c + 0.5) ** 2 + (yy - c + 0.5) ** 2) / c
        fall = np.clip(1 - r, 0, 1) ** 1.3 * np.clip((r - 0.12) / 0.2, 0, 1)
        arr = np.zeros((S_, S_, 4), np.uint8)
        arr[..., :3] = 255
        arr[..., 3] = np.clip(np.asarray(m) * fall, 0, 255).astype(np.uint8)
        _IMG[k] = Image.fromarray(arr, 'RGBA')
    return _IMG[k]


def _bb(pos, w, h, img, key, alpha=1.0, add=False, roll=0.0, color=(255, 255, 255)):
    it = {'kind': 'quad', 'size': (float(w), float(h)), 'img': img, 'tex_key': ('set_phone',) + tuple(key),
          'pos': (float(pos[0]), float(pos[1]), float(pos[2])), 'billboard': True, 'unlit': True,
          'cast': False, 'alpha': float(_clamp(alpha, 0.0, 1.0)), 'color': tuple(color)}
    if roll:
        it['roll'] = float(roll)
    if add:
        it['blend'] = 'add'
        it['emit'] = 1.0
    return it


# ================================================================ battery sun
def _sun_state(pct, t, state, prev, since):
    pct = int(max(0, min(100, round(float(pct)))))
    t = float(t)
    disp_f = float(pct)
    tt = None
    if prev is not None and since is not None:
        prev = int(max(0, min(100, round(float(prev)))))
        since = float(since)
        if since < 0:
            disp_f = float(prev)
        elif prev != pct:
            u = _clamp(since / DROP_S)
            disp_f = prev + (pct - prev) * u
            tt = since
        else:
            tt = since
    return pct, disp_f, tt


def _level_kind(p, state):
    if state == 'off':
        return 'off'
    if state == 'asleep':
        return 'asleep'
    if p <= 0:
        return 'empty'
    return 'level'


def _level_col(p, state, t):
    if state == 'lowpower':
        return SUN_YELLOW, 0.0
    if state == 'charging':
        return SUN_GREEN, 0.0
    if state == 'off':
        return SUN_OFF, 0.0
    if state == 'asleep':
        return SUN_SLEEP, 0.0
    if p <= 0:
        return SUN_EMPTY, 0.0
    if p <= 20:
        if p <= 5:
            q = max(0.0, math.sin(2 * math.pi * RED_HZ * t)) ** 2
            q = round(q * 5) / 5.0
            return _mix(SUN_RED, SUN_FLASH, q * 0.45), q
        return SUN_RED, 0.0
    return SUN_GREEN, 0.0


def _icon_world_w(cam, dist, size):
    """world width of the icon CONTENT for this camera so that size 1.0 = ICON_PX at fov 42 (centred)."""
    f42 = (REF_H / 2.0) / math.tan(math.radians(21.0))
    return size * ICON_PX / f42 * dist


def sun_px(cam, dir=None, size=1.0, pct=42, layout=None, dist=SUN_DIST):
    """(cx, cy, w_px, h_px) of the battery icon (body + digits, no glow) in 1080x1920 reference px."""
    p, r, u, f, depth = _anchor(cam, dir, dist)
    cx, cy, z = _project_ref(cam, p)
    g = _content_box(layout or DEFAULT_LAYOUT, len(str(int(max(0, min(100, round(pct)))))))
    ww = _icon_world_w(cam, dist, size)
    wh = ww * g['H'] / g['W']
    fp = _fpx(cam)
    return (cx, cy, ww * fp / max(z, 1e-6), wh * fp / max(z, 1e-6))


def battery_sun(cam, pct, t, dir=None, size=1.0, state=None, prev=None, since=None, alpha=1.0,
                sweat=0.0, face=None, layout=None, dist=SUN_DIST, rays=1.0, glow=1.0):
    """The giant glowing battery icon hanging in the sky (4 camera-facing items).  See the module docstring."""
    layout = _lay(layout)
    t = float(t)
    pct, disp_f, tt = _sun_state(pct, t, state, prev, since)
    # displayed numbers: integer part + odometer phase toward the next integer
    if prev is not None and since is not None and tt is not None and disp_f != pct:
        down = pct < int(round(float(prev)))
        if down:
            a = int(math.ceil(disp_f - 1e-9))
            b = a - 1
            phase = a - disp_f
        else:
            a = int(math.floor(disp_f + 1e-9))
            b = a + 1
            phase = disp_f - a
        phase = round(phase * 8) / 8.0
        if phase >= 1.0:
            a, phase = b, 0.0
    else:
        a, b, phase, down = int(round(disp_f)), int(round(disp_f)), 0.0, True
    shown = a if phase < 0.5 else b
    fill_v = int(round(disp_f)) if tt is not None else pct
    col, q = _level_col(shown, state, t)
    kind = _level_kind(shown, state)
    if state == 'asleep' and face is None:
        face = 'asleep'
    ndig = len(str(max(a, b, pct, int(prev) if prev is not None else 0)))
    ndig = max(2, ndig)
    # tick animation values
    sx = sy = 1.0
    flash = 0.0
    if tt is not None and tt < 0.7:
        dmp = math.exp(-7.0 * tt) * math.sin(2 * math.pi * 3.0 * tt)       # 0 at the tick: frame 0 stays clean
        sx, sy = 1.0 - 0.12 * dmp, 1.0 + 0.12 * dmp
        if tt < 0.24:
            bump = 0.08 * math.sin(math.pi * tt / 0.24)
            sx += bump
            sy += bump
        fl = math.sin(math.pi * _clamp(tt / 0.16)) if tt < 0.16 else 0.0
        flash = round(0.45 * fl * 5) / 5.0
    # empty blink, charging pulse / shine, asleep z phase
    blink = 1.0
    if kind == 'empty':
        blink = 0.55 + 0.45 * (0.5 + 0.5 * math.cos(2 * math.pi * 1.0 * t))
        col = _mix(_darker(SUN_EMPTY, 0.35), SUN_EMPTY, round(blink * 4) / 4.0)
    shine = None
    pulse = 1.0
    if state == 'charging':
        pulse = 0.85 + 0.15 * math.sin(2 * math.pi * 0.8 * t)
        shine = round(((t * 0.6) % 1.6 - 0.3) * 10) / 10.0
        if shine < -0.2 or shine > 1.2:
            shine = None
    zph = None
    if kind == 'asleep':
        zph = round((t * 0.5) % 1.0 * 8) / 8.0
    sweat_q = round(_clamp(sweat) * 4) / 4.0
    # resolution tier from the projected width
    cxp, cyp, wpx, hpx = sun_px(cam, dir, size, pct, layout, dist)
    res = 640 if wpx < 520 else (1100 if wpx < 1000 else 1800)
    a_str, b_str = str(a), str(b)
    spec = (layout, ndig, kind, col, a_str, b_str, phase, down, fill_v / 100.0, flash,
            state == 'charging', face, sweat_q, zph, shine, res)
    img, (cw_u, ch_u), (tw_u, th_u) = _icon_image(spec)
    # placement
    p, r, u, f, depth = _anchor(cam, dir, dist)
    ww = _icon_world_w(cam, dist, size)
    k = ww / cw_u                         # world units per icon unit
    W, H = tw_u * k * sx, th_u * k * sy
    off = np.zeros(3)
    roll = 0.0
    if kind == 'level' and shown <= 5 and state is None:
        A = 0.018 * ww * (1.0 + (5 - shown) * 0.12)
        off += r * A * (0.7 * math.sin(2 * math.pi * 13 * t) + 0.4 * math.sin(2 * math.pi * 21 * t + 1.3))
        off += u * A * 0.6 * math.sin(2 * math.pi * 17 * t + 0.7)
        roll = 2.4 * math.sin(2 * math.pi * 9 * t + 0.4)
    pc = p + off
    alpha = float(alpha)
    faint = kind in ('off', 'asleep')
    gcol = _lighter(col, 0.35)
    halo_a = (0.20 if faint else 0.55) * glow * pulse * (1.0 + 0.6 * flash + 0.5 * q)
    out = []
    asp = cw_u / ch_u
    rg = _rect_glow_img(asp)
    gw, gh = ww * 1.55 * sx, ww * 1.55 / asp * 1.25 * sy
    out.append(_bb(pc + f * 0.6, gw, gh, _tinted(('rect', round(asp, 1)), rg, gcol), ('rg', round(asp, 1), gcol),
                   alpha * halo_a, add=True, roll=roll, color=gcol))
    hs = ww * 2.5
    hcol = _lighter(col, 0.55)
    out.append(_bb(pc + f * 0.9, hs, hs, _tinted('halo', _halo_img(), hcol), ('halo', hcol),
                   alpha * halo_a * 0.55, add=True, color=hcol))
    rs = ww * 2.9
    ray_a = (0.0 if faint else 0.30) * rays * pulse * (1.0 + 0.8 * flash)
    rcol = _lighter(col, 0.45)
    out.append(_bb(pc + f * 1.2, rs, rs, _tinted('rays', _rays_img(), rcol), ('rays', rcol),
                   alpha * ray_a, add=True, roll=(t * 6.0) % 360.0, color=rcol))
    ia = alpha * (0.62 if kind == 'off' else (0.80 if kind == 'asleep' else 1.0))
    key = ('icon',) + tuple(spec)
    out.append(_bb(pc, W, H, img, key, ia, roll=roll))
    out[-1]['emit'] = 0.18 if not faint else 0.05
    return out


# ================================================================ status glyphs
def _glyph_image(name, param, col, res):
    k = ('glyph', name, param, col, res)
    if k in _IMG:
        return _IMG[k]
    SS = 2
    U = 1000.0                                    # glyph units: content box 1000 tall
    if name == 'clock':
        f = _font(400)
        capr = -f.getbbox('8', anchor='ls')[1] / 400.0
        fs_u = 700.0 / capr
        fu = _font(fs_u * 0.5)
        Wu = fu.getlength(param) * 2.0 + 160
    elif name == 'wifi':
        Wu = 1360.0
    elif name == 'signal':
        Wu = 1300.0
    elif name == 'plane':
        Wu = 1000.0
    elif name == 'rotate':
        Wu = 1000.0
    elif name == 'lock':
        Wu = 780.0
    else:   # bolt
        Wu = 640.0
    M = 160.0
    s = res * SS / U
    cw, ch = int((Wu + 2 * M) * s), int((U + 2 * M) * s)
    ox, oy = M * s, M * s
    fm = Image.new('L', (cw, ch), 0)       # lit shape
    dm = Image.new('L', (cw, ch), 0)       # dim (unlit) shape
    d, dd = ImageDraw.Draw(fm), ImageDraw.Draw(dm)
    X = lambda v: ox + v * s
    Y = lambda v: oy + v * s
    if name == 'clock':
        f = _font(fs_u * s)
        d.text((X(Wu / 2), Y(850)), param, font=f, fill=255, anchor='ms')
    elif name == 'wifi':
        lit = float(param)
        cx, cy = Wu / 2, 900
        dot = 105
        (d if lit > 0 or True else dd).ellipse([X(cx - dot), Y(cy - dot - 40), X(cx + dot), Y(cy + dot - 40)], fill=255)
        for i, rr in enumerate((400, 640, 880)):
            wdt = 150
            box = [X(cx - rr), Y(cy - 40 - rr), X(cx + rr), Y(cy - 40 + rr)]
            frac = _clamp(lit - i)
            tgt = d if frac >= 0.999 else dd
            tgt.arc(box, 225, 315, fill=255, width=int(wdt * s))
            if 0.0 < frac < 0.999:
                tmp = Image.new('L', (cw, ch), 0)
                ImageDraw.Draw(tmp).arc(box, 225, 315, fill=int(255 * frac), width=int(wdt * s))
                fm.paste(255, (0, 0), tmp)
            # round caps
            for ang in (225, 315):
                a = math.radians(ang)
                rm = rr - wdt / 2
                px_, py_ = cx + math.cos(a) * rm, cy - 40 + math.sin(a) * rm
                rc = wdt / 2
                capd = d if frac >= 0.999 else dd
                capd.ellipse([X(px_ - rc), Y(py_ - rc), X(px_ + rc), Y(py_ + rc)], fill=255)
                if 0.0 < frac < 0.999:
                    ImageDraw.Draw(fm).ellipse([X(px_ - rc), Y(py_ - rc), X(px_ + rc), Y(py_ + rc)],
                                               fill=int(255 * frac))
    elif name == 'signal':
        lit = float(param)
        bw, gap = 230, 120
        for i in range(4):
            x0 = 60 + i * (bw + gap)
            h = 260 + i * 240
            box = [X(x0), Y(1000 - h), X(x0 + bw), Y(1000)]
            frac = _clamp(lit - i)
            (d if frac >= 0.999 else dd).rounded_rectangle(box, int(70 * s), fill=255)
            if 0.0 < frac < 0.999:
                ImageDraw.Draw(fm).rounded_rectangle(box, int(70 * s), fill=int(255 * frac))
    elif name == 'plane':
        # generic top-down airplane, nose up, tilted 45 deg like a status glyph
        P = [(0, -470), (55, -420), (70, -130), (440, 90), (440, 175), (70, 60), (60, 300), (190, 400), (190, 460),
             (0, 410), (-190, 460), (-190, 400), (-60, 300), (-70, 60), (-440, 175), (-440, 90), (-70, -130),
             (-55, -420)]
        a = math.radians(45)
        pts = [(X(500 + x * math.cos(a) - y * math.sin(a)), Y(500 + x * math.sin(a) + y * math.cos(a))) for x, y in P]
        d.polygon(pts, fill=255)
        fm = fm.filter(ImageFilter.MaxFilter(int(36 * s) | 1)).filter(ImageFilter.MinFilter(int(20 * s) | 1))
        d = ImageDraw.Draw(fm)
    elif name == 'bolt':
        d.polygon(_bolt_poly(X(Wu / 2), Y(500), 1000 * s), fill=255)
    elif name == 'rotate':
        cx, cy, rr = 500, 500, 400
        w_ = 120
        d.arc([X(cx - rr), Y(cy - rr), X(cx + rr), Y(cy + rr)], 200, 340, fill=255, width=int(w_ * s))
        d.arc([X(cx - rr), Y(cy - rr), X(cx + rr), Y(cy + rr)], 20, 160, fill=255, width=int(w_ * s))
        for ang, sgn in ((340, 1), (160, 1)):
            a = math.radians(ang)
            px_, py_ = cx + math.cos(a) * (rr - w_ / 2), cy + math.sin(a) * (rr - w_ / 2)
            tx, ty = -math.sin(a), math.cos(a)        # tangent (direction of travel)
            nx, ny = math.cos(a), math.sin(a)
            L = 200
            d.polygon([(X(px_ + tx * L * 0.9), Y(py_ + ty * L * 0.9)),
                       (X(px_ + nx * L * 0.75 - tx * 30), Y(py_ + ny * L * 0.75 - ty * 30)),
                       (X(px_ - nx * L * 0.75 - tx * 30), Y(py_ - ny * L * 0.75 - ty * 30))], fill=255)
        # small phone in the middle, tilted
        ph = [(-110, -190), (110, -190), (110, 190), (-110, 190)]
        a = math.radians(-35)
        pts = [(X(cx + x * math.cos(a) - y * math.sin(a)), Y(cy + x * math.sin(a) + y * math.cos(a))) for x, y in ph]
        d.polygon(pts, fill=255)
    elif name == 'lock':
        d.rounded_rectangle([X(60), Y(420), X(720), Y(980)], int(110 * s), fill=255)
        d.arc([X(170), Y(20), X(610), Y(560)], 180, 360, fill=255, width=int(120 * s))
        d.rectangle([X(170), Y(280), X(290), Y(440)], fill=255)
        d.rectangle([X(490), Y(280), X(610), Y(440)], fill=255)
        d.ellipse([X(330), Y(600), X(450), Y(720)], fill=0)
        d.rectangle([X(366), Y(680), X(414), Y(830)], fill=0)
    # compose: ink edge, dim shapes (translucent), lit shape with gradient
    cv = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    allm = Image.fromarray(np.maximum(np.asarray(fm), np.asarray(dm)))
    soft = allm.filter(ImageFilter.MaxFilter(int(60 * s) | 1)).filter(ImageFilter.GaussianBlur(50 * s))
    cv.paste((12, 30, 80, 255), (0, 0), soft.point(lambda v: int(v * 0.55)))     # soft blue backing: pops on bright sky
    edge = allm.filter(ImageFilter.MaxFilter(int(56 * s) | 1))
    cv.paste((10, 14, 40, 215), (0, 0), edge)
    dimc = _mix(col, (40, 60, 110), 0.55)
    cv.paste(dimc + (150,), (0, 0), dm)
    cv.paste(_vgrad((cw, ch), [(0, _lighter(col, 0.6)), (0.5, col), (1, _darker(col, 0.10))], oy, oy + U * s),
             (0, 0), fm)
    out = cv.reduce(SS)
    res_ = (out, Wu, U, M)
    _IMG[k] = res_
    return res_


def status_icon(cam, name, t, dir=None, at=None, size=1.0, alpha=1.0, color=None, **kw):
    """Giant phone status glyph in the sky (2 camera-facing items: glow + glyph).  See the module docstring."""
    t = float(t)
    if at is not None:
        dir = aim_dir(cam, at[0], at[1])
    dist = float(kw.get('dist', SUN_DIST))
    if name == 'clock':
        param = str(kw.get('text', '4:20'))
    elif name == 'wifi':
        param = round(float(_clamp(kw.get('bars', 3), 0, 3)) * 8) / 8.0
    elif name == 'signal':
        param = round(float(_clamp(kw.get('bars', 4), 0, 4)) * 8) / 8.0
    else:
        param = None
    if color is None:
        color = PLANE_ORANGE if name == 'plane' else (255, 255, 255)
    color = tuple(int(c) for c in color)
    f42 = (REF_H / 2.0) / math.tan(math.radians(21.0))
    hw = size * GLYPH_PX / f42 * dist                  # world height of the glyph content
    p, r, u, f, depth = _anchor(cam, dir, dist)
    hpx = hw * _fpx(cam) / max(depth, 1e-6)
    res = 360 if hpx < 380 else (800 if hpx < 800 else 1400)
    img, Wu, U, M = _glyph_image(name, param, color, res)
    pop = float(kw.get('pop', 1.0))
    sc = 1.0
    if pop < 1.0:
        x = _clamp(pop)
        sc = x * (1.0 + 0.25 * math.sin(math.pi * x))      # overshoot
    k = hw / U * sc
    pulse = float(kw.get('pulse', 0.0))
    pz = 1.0 + pulse * 0.25 * math.sin(2 * math.pi * 1.2 * t)
    gcol = _lighter(color, 0.25)
    gl = float(kw.get('glow', 1.0)) * (0.55 if name == 'plane' else 0.38) * pz
    gs = max(Wu, U) * k * 2.1
    out = [_bb(p + f * 0.7, gs, gs * U / max(Wu, U) * 1.15 if Wu > U else gs, _tinted('halo', _halo_img(), gcol),
               ('halo', gcol), alpha * gl, add=True, color=gcol)]
    if sc > 0.01:
        out.append(_bb(p, (Wu + 2 * M) * k, (U + 2 * M) * k, img, ('glyph', name, param, color, res), alpha))
        out[-1]['emit'] = 0.3 if name == 'plane' else 0.15
    return out


# ================================================================ thin clouds in front of a sky glyph
def _wisp_img(seed):
    k = ('wisp', seed)
    if k not in _IMG:
        rng = np.random.default_rng(1000 + seed)
        W, H = 512, 160
        m = Image.new('L', (W, H), 0)
        d = ImageDraw.Draw(m)
        for i in range(9):
            cx = float(rng.uniform(150, W - 150))
            cy = float(rng.uniform(65, H - 65))
            rx = float(rng.uniform(50, 110))
            ry = float(rng.uniform(12, 26))
            d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=int(rng.uniform(120, 220)))
        m = m.filter(ImageFilter.GaussianBlur(14))
        arr = np.zeros((H, W, 4), np.uint8)
        arr[..., 0], arr[..., 1], arr[..., 2] = 248, 250, 255
        yy, xx = np.mgrid[0:H, 0:W].astype(float)
        win = (np.clip(np.minimum(xx, W - 1 - xx) / 70.0, 0, 1) * np.clip(np.minimum(yy, H - 1 - yy) / 40.0, 0, 1)) ** 1.5
        arr[..., 3] = (np.asarray(m) * win).astype(np.uint8)
        _IMG[k] = Image.fromarray(arr, 'RGBA')
    return _IMG[k]


def veil_items(cam, dir=None, t=0.0, n=5, seed=0, dist=None, spread=1.0, alpha=0.55):
    """n thin cloud wisps (camera-facing, alpha) in front of a sky glyph along dir, drifting slowly with t."""
    dist = float(dist if dist is not None else SUN_DIST * 0.6)
    p, r, u, f, depth = _anchor(cam, dir, dist)
    th = math.tan(math.radians(float(cam.get('fov', 40.0))) / 2.0)
    span = depth * th * 2.0 * spread                  # ~ frame height in world units at that distance
    out = []
    for i in range(n):
        rng = np.random.default_rng((seed * 7919 + i) & 0xFFFFFFFF)
        dx = float(rng.uniform(-0.45, 0.45)) * span * 0.56
        dy = float(rng.uniform(-0.5, 0.5)) * span
        w = float(rng.uniform(0.45, 0.8)) * span * 0.56
        sp = float(rng.uniform(0.02, 0.05)) * span
        dz = float(rng.uniform(-3.0, 3.0))
        a = float(rng.uniform(0.6, 1.0)) * alpha
        sd = int(rng.integers(0, 6))
        x = dx + ((sp * t + span * 0.6) % (span * 1.2)) - span * 0.6
        pos = p + r * x + u * dy - f * dz
        out.append(_bb(pos, w, w * 160 / 512, _wisp_img(sd), ('wisp', sd), a))
    return out


# ================================================================ looks
def _shadows(strength, center, radius):
    sh = {'strength': float(strength), 'radius': float(radius)}
    if center is not None:
        sh['center'] = tuple(center)
    return sh


def _glow(sun_dir, col, size, strength):
    d = tuple(float(x) for x in (sun_dir if sun_dir is not None else SUN_DIR))
    return {'dir': d, 'color': tuple(col), 'size': float(size), 'strength': float(strength)}


def _look_day(pct, sd, center, radius):
    k = _clamp((pct - 21) / 79.0)
    sky = {'top': _mix((44, 120, 232), (26, 108, 240), k), 'horizon': _mix((182, 222, 252), (170, 222, 255), k),
           'bottom': (206, 234, 255), 'stars': 0.0,
           'glow': _glow(sd, (236, 255, 236), 12.0, 0.40 + 0.15 * k)}
    light = {'dir': (-0.4, -1.0, -0.5), 'ambient': 0.62, 'key': 0.45 + 0.05 * k,
             'color': (255, 246, 226), 'ambient_color': (236, 244, 255)}
    post = {'bloom': 0.12 + 0.06 * k, 'vignette': 0.08, 'grade': (255, 255, 255), 'saturation': 1.06 + 0.10 * k}
    fog = {'color': sky['horizon'], 'start': 120.0, 'end': 600.0, 'max': 0.5}
    return {'sky': sky, 'light': light, 'post': post, 'fog': fog, 'shadows': _shadows(0.36 + 0.04 * k, center, radius)}


def _look_alert(t, sd, center, radius):
    p = 0.5 + 0.5 * math.cos(2 * math.pi * float(t) / 0.5)          # 1 at t = 0 (red peak), period 0.5 s
    base = {'top': (70, 92, 170), 'horizon': (230, 170, 180), 'bottom': (226, 190, 200)}
    red = {'top': (150, 16, 44), 'horizon': (255, 84, 84), 'bottom': (255, 120, 112)}
    k = 0.30 + 0.70 * p
    sky = {key: _mix(base[key], red[key], k) for key in base}
    sky['stars'] = 0.0
    sky['glow'] = _glow(sd, (255, 140, 140), 12.0, 0.35 + 0.25 * p)
    light = {'dir': (-0.4, -1.0, -0.5), 'ambient': 0.62, 'key': 0.42,
             'color': _mix((255, 240, 232), (255, 170, 160), 0.35 * p),
             'ambient_color': _mix((240, 238, 246), (255, 222, 222), 0.3 * p)}
    post = {'bloom': 0.18, 'vignette': 0.14 + 0.10 * p, 'grade': _mix((255, 252, 250), (255, 232, 232), p),
            'saturation': 1.08}
    fog = {'color': sky['horizon'], 'start': 120.0, 'end': 600.0, 'max': 0.45}
    return {'sky': sky, 'light': light, 'post': post, 'fog': fog, 'shadows': _shadows(0.36, center, radius)}


def _look_dusk(pct, sd, center, radius):
    k = _clamp((14 - pct) / 8.0)          # 0 at 14 .. 1 at 6
    sky = {'top': _mix((58, 58, 150), (30, 30, 90), k), 'horizon': _mix((255, 168, 88), (190, 100, 96), k),
           'bottom': _mix((240, 150, 100), (130, 84, 100), k), 'stars': 0.10 + 0.18 * k,
           'glow': _glow(sd, (255, 176, 96), 14.0, 0.40 - 0.15 * k)}
    light = {'dir': (-0.45, -0.8, -0.6), 'ambient': 0.60 - 0.08 * k, 'key': 0.42 - 0.10 * k,
             'color': _mix((255, 186, 130), (230, 170, 170), k), 'ambient_color': _mix((236, 212, 236), (196, 196, 240), k)}
    post = {'bloom': 0.24, 'vignette': 0.18 + 0.12 * k, 'grade': _mix((255, 238, 228), (222, 216, 240), k),
            'saturation': 1.08 - 0.05 * k}
    fog = {'color': sky['horizon'], 'start': 120.0, 'end': 600.0, 'max': 0.5}
    return {'sky': sky, 'light': light, 'post': post, 'fog': fog, 'shadows': _shadows(0.38 - 0.08 * k, center, radius)}


def _look_dim(sd, center, radius):
    sky = {'top': (20, 26, 66), 'horizon': (62, 66, 120), 'bottom': (56, 60, 108), 'stars': 0.22,
           'glow': _glow(sd, (255, 110, 110), 10.0, 0.25)}
    light = {'dir': (-0.4, -1.0, -0.55), 'ambient': 0.56, 'key': 0.30,
             'color': (196, 206, 255), 'ambient_color': (176, 190, 238)}
    post = {'bloom': 0.26, 'vignette': 0.36, 'grade': (160, 168, 210), 'saturation': 0.88}
    fog = {'color': sky['horizon'], 'start': 120.0, 'end': 600.0, 'max': 0.5}
    return {'sky': sky, 'light': light, 'post': post, 'fog': fog, 'shadows': _shadows(0.26, center, radius)}


def _look_lowpower(sd, center, radius):
    sky = {'top': (96, 132, 206), 'horizon': (255, 222, 140), 'bottom': (250, 218, 150), 'stars': 0.0,
           'glow': _glow(sd, (255, 226, 110), 13.0, 0.5)}
    light = {'dir': (-0.4, -1.0, -0.5), 'ambient': 0.60, 'key': 0.40,
             'color': (255, 228, 160), 'ambient_color': (255, 240, 206)}
    post = {'bloom': 0.16, 'vignette': 0.12, 'grade': (255, 240, 196), 'saturation': 1.0}
    fog = {'color': sky['horizon'], 'start': 120.0, 'end': 600.0, 'max': 0.45}
    return {'sky': sky, 'light': light, 'post': post, 'fog': fog, 'shadows': _shadows(0.34, center, radius)}


def _look_off(sd, center, radius):
    sky = {'top': (6, 10, 36), 'horizon': (18, 30, 78), 'bottom': (14, 24, 62), 'stars': 0.0}
    light = {'dir': (-0.4, -1.0, -0.6), 'ambient': 0.40, 'key': 0.16,
             'color': (120, 140, 230), 'ambient_color': (78, 98, 182)}
    post = {'bloom': 0.38, 'vignette': 0.34, 'grade': (190, 200, 255), 'saturation': 0.78}
    fog = {'color': sky['horizon'], 'start': 120.0, 'end': 600.0, 'max': 0.6}
    return {'sky': sky, 'light': light, 'post': post, 'fog': fog, 'shadows': _shadows(0.15, center, radius)}


def _look_charge(sd, center, radius):
    sky = {'top': (44, 118, 236), 'horizon': (255, 204, 138), 'bottom': (255, 214, 160), 'stars': 0.0,
           'glow': _glow(sd, (255, 238, 170), 12.0, 0.5)}
    light = {'dir': (-0.45, -0.9, -0.55), 'ambient': 0.64, 'key': 0.52,
             'color': (255, 226, 166), 'ambient_color': (255, 238, 222)}
    post = {'bloom': 0.24, 'vignette': 0.10, 'grade': (255, 250, 236), 'saturation': 1.14}
    fog = {'color': sky['horizon'], 'start': 120.0, 'end': 700.0, 'max': 0.3}
    return {'sky': sky, 'light': light, 'post': post, 'fog': fog, 'shadows': _shadows(0.40, center, radius)}


def phone_look(pct, t=0.0, mode=None, center=None, radius=30, sun_dir=None):
    """The world's light follows the battery (continuity rule 2).  -> {'sky','light','post','fog','shadows'}"""
    pct = float(pct)
    if mode is None:
        p = int(round(pct))
        mode = 'day' if p >= 21 else ('alert' if p >= 15 else ('dusk' if p >= 6 else ('dim' if p >= 1 else 'off')))
        dusk_p = p
    else:
        dusk_p = int(round(pct)) if 6 <= pct <= 14 else 12
    sd = sun_dir
    if mode == 'day':
        return _look_day(max(21.0, pct), sd, center, radius)
    if mode == 'alert':
        return _look_alert(t, sd, center, radius)
    if mode == 'dusk':
        return _look_dusk(dusk_p, sd, center, radius)
    if mode == 'dim':
        return _look_dim(sd, center, radius)
    if mode == 'lowpower':
        return _look_lowpower(sd, center, radius)
    if mode == 'off':
        return _look_off(sd, center, radius)
    if mode == 'charge':
        return _look_charge(sd, center, radius)
    raise ValueError('phone_look: unknown mode %r' % (mode,))


def look_mix(a, b, k):
    """Blend two looks (k 0 -> a, 1 -> b).  sky/light/post/fog via set_sky.mix; shadow strength blended."""
    k = _clamp(float(k))
    out = {}
    for key in ('sky', 'light', 'post', 'fog'):
        if key in a and key in b:
            out[key] = S.mix(a[key], b[key], k)
        elif key in (a if k < 0.5 else b):
            out[key] = dict((a if k < 0.5 else b)[key])
    sa, sb = a.get('shadows'), b.get('shadows')
    if sa and sb:
        sh = dict(sa if k < 0.5 else sb)
        sh['strength'] = sa.get('strength', 0.35) + (sb.get('strength', 0.35) - sa.get('strength', 0.35)) * k
        out['shadows'] = sh
    elif (sa if k < 0.5 else sb):
        out['shadows'] = dict(sa if k < 0.5 else sb)
    return out


# ================================================================ the colossal charging cord
CORD_WHITE = (246, 248, 255)
CORD_GREY = (214, 218, 228)
HILL_C = (108, 200, 86)
HILL_D = (92, 184, 78)
_HILL = (-50.0, 0.0, -236.0)          # hill base centre
_PLUG_W, _PLUG_D, _PLUG_H = 28.0, 16.0, 30.0
_HILL_TOP = 34.0                      # plateau top height
_CORD_R = 8.0                         # cable radius (16 thick: skyscraper scale)
_PLUG_TRAVEL = 7.0                    # plug lifted this much at plugged = 0


def _bez(p0, p1, p2, p3, u):
    a = (1 - u) ** 3
    b = 3 * (1 - u) ** 2 * u
    c = 3 * (1 - u) * u ** 2
    d = u ** 3
    return tuple(a * p0[i] + b * p1[i] + c * p2[i] + d * p3[i] for i in range(3))


def _seg(a, b, r, color, emit=0.0, seg=20):
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    M, L = S._align(a, b)
    it = {'kind': 'cyl', 'radius': float(r), 'height': float(L), 'segments': seg, 'm': M @ trans(0, L / 2, 0),
          'color': tuple(color)}
    if emit:
        it['emit'] = float(emit)
    return it


def _plug_top():
    return (_HILL[0], _HILL_TOP + 2.0 + _PLUG_H, _HILL[2])


def _cord_static():
    k = 'cord_static'
    if k in _IMG:
        return _IMG[k]
    out = []
    hx, _, hz = _HILL
    # stepped toy hill: wide skirt + plateau, two-tone green
    out.append({'kind': 'rcyl', 'radius': 92.0, 'height': 18.0, 'round': 8.0, 'segments': 40,
                'm': mat_trs((hx, 9.0 - 2.0, hz)), 'color': HILL_D, 'cast': False})
    out.append({'kind': 'rcyl', 'radius': 62.0, 'height': 22.0, 'round': 9.0, 'segments': 40,
                'm': mat_trs((hx + 4, 16.0 + 7.0, hz - 4)), 'color': HILL_C, 'cast': False})
    out.append({'kind': 'rcyl', 'radius': 42.0, 'height': 10.0, 'round': 5.0, 'segments': 36,
                'm': mat_trs((hx, _HILL_TOP - 5.0, hz)), 'color': (118, 208, 92), 'cast': False})
    # a few chunky trees on the hill skirt for scale
    rng = np.random.default_rng(77)
    for i in range(7):
        a = 2 * math.pi * i / 7 + 0.4
        rr = 70.0 + float(rng.uniform(-4, 6))
        x, z = hx + math.cos(a) * rr, hz + math.sin(a) * rr * 0.8
        y = 14.0
        s_ = float(rng.uniform(2.2, 3.0))
        out.append({'kind': 'cyl', 'radius': 0.8 * s_, 'height': 4 * s_, 'segments': 10,
                    'm': mat_trs((x, y + 2 * s_, z)), 'color': (138, 94, 60), 'cast': False})
        out.append({'kind': 'sphere', 'radius': 3.4 * s_, 'm': mat_trs((x, y + 6.5 * s_, z)),
                    'color': [(74, 178, 76), (96, 196, 84), (62, 160, 82)][i % 3], 'cast': False})
    # socket ring on the plateau (darker), with the slot
    ty = _HILL_TOP
    out.append({'kind': 'rcyl', 'radius': 21.0, 'height': 2.4, 'round': 1.0, 'segments': 36,
                'm': mat_trs((hx, ty + 0.4, hz)), 'color': (74, 80, 98), 'cast': False})
    out.append({'kind': 'rcyl', 'radius': 17.0, 'height': 2.6, 'round': 0.8, 'segments': 36,
                'm': mat_trs((hx, ty + 0.6, hz)), 'color': (46, 50, 64), 'cast': False})
    out.append({'kind': 'box', 'size': (20.0, 1.0, 9.0), 'm': mat_trs((hx, ty + 1.75, hz)), 'color': (14, 16, 24),
                'cast': False})
    # the cable: bezier from the plug boot top up into the sky (toward -Z and screen-left, fading in the fog)
    p0 = _plug_top()
    p0 = (p0[0], p0[1] + 20.0, p0[2])
    p1 = (p0[0], p0[1] + 150.0, p0[2])
    p2 = (p0[0] - 30.0, p0[1] + 330.0, p0[2] - 150.0)
    p3 = (p0[0] - 80.0, p0[1] + 720.0, p0[2] - 520.0)
    n = 30
    pts = [_bez(p0, p1, p2, p3, (i / n) ** 1.25) for i in range(n + 1)]
    for i in range(n):
        out.append(_seg(pts[i], pts[i + 1], _CORD_R, CORD_WHITE, emit=0.3))
        out[-1]['cast'] = False
        if i:
            out.append({'kind': 'sphere', 'radius': _CORD_R, 'm': mat_trs(pts[i]), 'color': CORD_WHITE, 'emit': 0.3,
                        'cast': False})
    # glossy highlight line along the camera-facing (+Z / +X) side of the lower cable
    for i in range(10):
        a, b = np.array(pts[i]), np.array(pts[i + 1])
        o = np.array((0.30, 0.0, 0.95)) * _CORD_R * 0.86
        out.append(_seg(a + o, b + o, _CORD_R * 0.16, (255, 255, 255), emit=0.8, seg=8))
        out[-1]['cast'] = False
    _IMG[k] = out
    return out


def cord_items(t=0.0, plugged=1.0):
    """The colossal white charging cable plugged into the hill on the horizon (~95 items).  plugged 0..1 pushes the
    plug home (it travels _PLUG_TRAVEL = 7 units down into the socket; ease it yourself or pass a raw ramp)."""
    t = float(t)
    k = _clamp(float(plugged))
    lift = (1.0 - k) * _PLUG_TRAVEL
    hx, _, hz = _HILL
    out = list(_cord_static())
    y0 = _HILL_TOP + 2.0 + lift                 # bottom of the plug body (sits on the socket when plugged)
    # metal connector (mostly hidden in the socket when home)
    out.append({'kind': 'box', 'size': (16.0, 9.0, 5.6), 'm': mat_trs((hx, y0 - 3.0, hz)), 'color': (196, 202, 214),
                'cast': False})
    # plug body: stadium cross-section (box + two round ends), white, flat shoulders, grey collar + grip ridges
    bw, bd, bh = _PLUG_W, _PLUG_D, _PLUG_H
    yc = y0 + bh / 2
    out.append({'kind': 'box', 'size': (bw, bh, bd), 'm': mat_trs((hx, yc, hz)), 'color': CORD_WHITE, 'emit': 0.3,
                'cast': False})
    for sx in (-1, 1):
        out.append({'kind': 'cyl', 'radius': bd / 2, 'height': bh, 'segments': 24,
                    'm': mat_trs((hx + sx * bw / 2, yc, hz)), 'color': CORD_WHITE, 'emit': 0.3, 'cast': False})
    # top shoulder plate (slightly inset, grey) and bottom lip
    out.append({'kind': 'box', 'size': (bw + bd * 0.6, 2.4, bd * 0.8), 'm': mat_trs((hx, y0 + bh + 1.2, hz)),
                'color': CORD_GREY, 'cast': False})
    out.append({'kind': 'box', 'size': (bw + bd - 1.0, 2.2, bd - 1.0), 'm': mat_trs((hx, y0 + 1.1, hz)),
                'color': CORD_GREY, 'cast': False})
    # grip ridges on the front face
    for j in range(3):
        out.append({'kind': 'box', 'size': (bw * 0.62, 1.1, 0.6),
                    'm': mat_trs((hx - bw * 0.08, y0 + bh * (0.56 + 0.12 * j), hz + bd / 2 + 0.2)),
                    'color': CORD_GREY, 'cast': False})
    # strain-relief boot: tapered stack from the body into the cable
    for i in range(4):
        r = (bd / 2 + 1.0) - i * ((bd / 2 + 1.0 - _CORD_R) / 4.0)
        out.append({'kind': 'rcyl', 'radius': r + 1.2, 'height': 4.4, 'round': 1.4, 'segments': 24,
                    'm': mat_trs((hx, y0 + bh + 4.4 + i * 4.2, hz)), 'color': CORD_WHITE if i % 2 == 0 else CORD_GREY,
                    'emit': 0.08, 'cast': False})
    # gloss strip on the plug body
    out.append({'kind': 'box', 'size': (2.0, bh * 0.8, 0.3), 'm': mat_trs((hx - bw * 0.30, yc + 1.0, hz + bd / 2 + 0.05)),
                'color': (255, 255, 255), 'emit': 0.9, 'cast': False})
    # charging light (green) on the front face
    on = k >= 0.98
    pul = 0.75 + 0.25 * math.sin(2 * math.pi * 1.0 * t) if on else 0.0
    lc = (60, 255, 110) if on else (70, 90, 80)
    lp = (hx + bw * 0.22, y0 + bh * 0.30, hz + bd / 2 + 0.25)
    out.append({'kind': 'sphere', 'radius': 2.4, 'm': mat_trs(lp) @ scale_m(1.0, 1.0, 0.4), 'color': lc,
                'emit': 1.0 if on else 0.0, 'cast': False})
    if on:
        out.append(_bb((lp[0], lp[1], lp[2] + 0.6), 24.0, 24.0, _tinted('halo', _halo_img(), (90, 255, 130)),
                       ('halo', (90, 255, 130)), 0.85 * pul, add=True, color=(90, 255, 130)))
    return out


def _cord_cams():
    hx, _, hz = _HILL
    return {
        # elevated wide over the far row / street toward the hero row: rooftops in the foreground, the hill + plug
        # on the horizon (screen-left, ~ (290, 1210)), the cable rising out of the top; sun at CORD['sun_px'][name]
        'cord_wide': {'pos': (24.0, 40.0, 70.0), 'target': (-8.0, 96.0, -200.0), 'fov': 50},
        # S09 b3 zoom-out reveal: interpolate a -> b (same position; target + fov).  a = tight on the battery sun with
        # the cable just entering frame left; b = wide: town roofs, hill, plug at ~ (330, 1145), cable, sun top-right.
        'cord_reveal_a': {'pos': (8.0, 26.0, 38.0), 'target': (-6.0, 151.0, -200.0), 'fov': 26},
        'cord_reveal_b': {'pos': (8.0, 26.0, 38.0), 'target': (-12.0, 88.0, -200.0), 'fov': 60},
        # S10 b1: a citizen standing at CORD['near'] (on the hill plateau), dwarfed by the plug: low, looking up
        'cord_near': {'pos': (hx + 30.0, _HILL_TOP + 3.0, hz + 62.0), 'target': (hx + 12.0, _HILL_TOP + 22.0, hz),
                      'fov': 56},
    }


CORD = {
    'hill': (_HILL[0], _HILL_TOP, _HILL[2]),             # centre of the plateau top (walkable, y = 34)
    'plug': (_HILL[0], _HILL_TOP + 2.0, _HILL[2]),       # bottom centre of the plug body when plugged in
    'plug_top': _plug_top(),                              # top of the plug body (the boot starts here)
    'light': (_HILL[0] + _PLUG_W * 0.22, _HILL_TOP + 2.0 + _PLUG_H * 0.30, _HILL[2] + _PLUG_D / 2 + 0.25),   # green charging light
    'near': (_HILL[0] + 13.0, _HILL_TOP, _HILL[2] + 26.0),   # a person stands here (feet), plug at their left-back
    'near_yaw': 20.0,
    'radius': _CORD_R,
    'travel': _PLUG_TRAVEL,
}
CORD['cams'] = _cord_cams()
# where to put the battery sun in each cord camera (reference px): dir = aim_dir(cam, *CORD['sun_px'][name])
# reveal: aim ONCE from cord_reveal_b at (660, 300); the same world direction lands at ~(740, 340) in cord_reveal_a
CORD['sun_px'] = {'cord_wide': (720, 300), 'cord_reveal_a': (740, 340), 'cord_reveal_b': (660, 300), 'cord_near': (800, 300)}
CORD['sun_dir'] = None   # filled below: the fixed world sun direction for the reveal pair
CORD['sun_dir'] = aim_dir(CORD['cams']['cord_reveal_b'], 660, 300)
CAMS = {
    # the hook: low-angle sunny street toward Milo's house; battery sun aimed at (540, 320) is 420 px at size 1.22
    # (Milo on the sidewalk at (3.4, 0.08, 2.0), Grandma at (-1.2, 0.08, 1.6): faces ~ y 1080, ~150 px)
    'hook': {'pos': (4.5, 2.2, 20.0), 'target': (1.4, 7.8, -6.0), 'fov': 50},
}
CAMS.update(CORD['cams'])


# ================================================================ demo
def demo_frame(pct=42, t=0.0, mode=None, state=None, prev=None, since=None, cam=None, cast=('milo', 'grandma'),
               layout=None, size=None):
    """A complete standard street frame (copy this pattern):
        town_items() + world.town_sky(mansion=False) + avatars + battery_sun(aimed at (540,320)) + phone_look."""
    import set_town as T
    import world
    import avatar as A
    cam = dict(cam or CAMS['hook'])
    d = aim_dir(cam, 540, 320)
    if size is None:
        size = ICON_PX / max(1.0, sun_px(cam, d, 1.0, pct, layout)[2])
    night = (mode == 'off') or (mode is None and int(round(pct)) <= 0) or state in ('off', 'asleep')
    items = list(T.town_items(time='night' if night else 'day')) + list(world.town_sky(mansion=False))
    spots = [((3.4, 0.08, 2.0), -10.0), ((-1.2, 0.08, 1.6), 18.0), ((7.4, 0.08, 1.4), -25.0)]
    for i, st in enumerate(cast or ()):
        pos, yaw = spots[i % 3]
        pose = {'pos': pos, 'yaw': yaw}
        items += A.avatar_items(st, pose)
    items += battery_sun(cam, pct, t, dir=d, size=size, state=state, prev=prev, since=since, layout=layout)
    lk = phone_look(pct, t, mode, center=(0.0, 0.0, 2.0), radius=30, sun_dir=d)
    return {'cam': cam, 'items': items, **lk}
