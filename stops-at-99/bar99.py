"""bar99.py - THE 99% BAR (owner: BAR agent). 2D stickers / title / download card + the GIANT 3D sky bar.

One design everywhere: a chunky rounded game-style progress bar (black outer edge, thick white rim, dark navy
track) with a glossy AMBER fill that stops a visible sliver short of the right end, and a big bold amber "99%"
(digits big, '%' smaller, thick dark outline) sitting centred ABOVE the bar. "Stuck": the fill twitches back and
forth by a few px, every 1.4 s it strains toward full and snaps back, and the empty sliver blinks red (2.5 Hz).
At 100 the fill and digits turn bright GREEN, the whole thing pops (t 0..0.3), white flash + twinkles, and a
white shine sweeps across the fill every 1.5 s. Everything is a pure function of its inputs.

CONTRACT
    KINDS = ('bar', 'title', 'download')
    out = draw(img, ov, g=0.0) -> new PIL RGB image (img untouched). Layout in 1080x1920 ref px, scaled by
          k = img.width / 1080 (540x960 previews look identical). t < 0 draws nothing. Optional 'alpha' 0..1.
          NOT clipped to the caption band: keep it out yourself (track() does that for stickers).

    {'kind':'bar', 'xy':(cx,cy), 'w':360, 'pct':99, 't':t}
        xy  = centre of the number+bar block (the label, if any, sits above it). w = bar width px (120..700).
        Size (ref px): bar height 0.19 w (min 30); digit cap height max(27, 0.15 w) (w=160 -> 27, 360 -> 54,
        560 -> 84). sticker_size(w, label) -> (W, H) of the whole block incl. outline.
        pct 0..100, int or float, shows floor(pct). Fill length = 0.9 * pct/99 of the track for pct <= 99 (so 99
        leaves a 10 % sliver, the exaggerated "one inch"), 99..100 -> 0.9..1.0 (pass 99.6 to "strain").
        t = seconds since it reached its value (drives judder, blink, pop, shine).
        Optional: 'tick_from': 98 -> number + fill tick up from that value to pct over the first 0.5 s
                  'label': 'DAY 4' -> small white caps text above the number (cap 0.55 x digit cap, min 20)
                  'pointer': (x, y) -> tapered white tail from the bar's edge toward that screen point with a
                  dot on it (tail length capped at 0.9 w; no dot when capped)
                  'shake': 0..1 extra whole-sticker rattle (default 0; the built-in judder is always on < 100)
    {'kind':'title', 't':t, 'text':'EVERYTHING STOPS AT 99%', 'y':310}
        two balanced lines, words bold white (cap 72) thick black outline, the "99%" token amber and bigger
        (cap 104), a 600-wide stuck bar (no number) under it. y = centre of the whole block (default 310:
        block spans ~y 160..450 incl. outline). Fully visible at t=0 (no fade-in); the "99%" pulses
        1.0 -> 1.06 every 0.8 s and the bar judders.
    {'kind':'download', 'xy':(540,1180), 't':t, 'w':620}
        rounded violet/white card (w x 0.68 w): header "DOWNLOADING..." (cap 40; dots cycle), file icon,
        sticker bar frozen at 99 (digits cap 52), spinning dot ring + "Time left: forever" (cap 30, 'forever'
        red). Pops in over 0.2 s (alpha 1 from frame 0). Optional 'buzz': seconds since an error buzz ->
        0.35 s violent shake + red flash of the rim. 'pct' (default 99) also accepted.

    track(cam, world_pos, w=360, dy=0, label=False) -> (cx, cy) | None
        projects world_pos (engine.project, 1080x1920 ref px) and offsets it by dy px (negative = up; e.g.
        dy=-120 puts the sticker above the point). None when the point is behind the camera or more than 60 px
        outside the safe area (x 0..950, y 160..1590). Otherwise the sticker is nudged fully inside the safe area
        and pushed out of the caption band (480..700) above or below, whichever is nearer (the whole sticker
        box, so its centre ends <= ~440 - H/2 or >= ~740 + H/2).
    sticker(cam, world_pos, t, pct=99, w=360, dy=-110, label=None, pointer=True, **extra) -> dict | None
        convenience: the full 'bar' overlay dict at track(...), with 'pointer' = the projected point.
    sticker_size(w, label=False) -> (W, H) ref px of the number+bar block (+ label).

    sky_bar(pct=99.0, t=0.0, shatter=None, glitch=0.0, pos=None, alpha=1.0) -> [items]
        the GIANT hologram bar over the town: the same design as a texture on a SKY['size'] quad (emit 1,
        unlit, dark track ~80 % opaque so the sky shows through), tilted SKY['pitch'] deg so it faces down the
        street, a thin translucent backing slab, two additive amber halos, a hologram scan band sweeping down
        every 1.9 s and faint scan lines. ~12 items.
        pct < 100: stuck judder + red sliver blink + flicker; random glitch bursts (~1 every 1.7 s, 0.1-0.2 s:
        sliced/RGB-split texture, sideways jump, brightness drop). glitch=0..1 forces a glitch (use on
        s03_glitch). pct 99..100 floats strain the fill toward full.
        pct >= 100: blinding GREEN; t = seconds since it hit 100 (pop 0..0.3 s, white flash, green halos,
        shine sweep, green light rays). Recommended frame post bloom 0.35-0.5 for S09.
        shatter = seconds since it exploded (S09 b2): the bar breaks into 408 triangular glass shards (one RNG
        per shard, every draw unconditional, coloured from the green bar texture, tumbling, glinting, every 3rd
        with a sparkle) blasting outward + toward the street then falling under gravity, 120 glitter motes, 14
        golden rays from the centre, a flash and two shock rings. <= ~580 items, fades out by ~3.2 s. pct is
        ignored while shattering. Items: 99 -> 8, 100 -> 18. Render (1080x1920, with town + 6 avatars):
        ~0.15 s at 99, ~0.35 s shattering.
    SKY  = {'pos': (-1, 61, -53) graphic centre (over the back road behind Milo's/Grandma's lots, ~85 from the
            street cam), 'size': (51.04, 35.2) textured quad, 'bar_size': (44, 7.48), 'pitch': 36 (faces down
            the street), 'crowd': 6 road stand points z 5.4..10, 'crowd_yaw': ~180 (facing the bar)}
            From CAMS['sky']: digits cap ~330 px tall (y ~767..1095), bar to y ~1270, x 105..945; Milo's roof
            along the bottom (y > 1500).
    CAMS = {'crowd', 'sky', 'sky_wide', 'crowd_front'} (see below); 'crowd' and 'sky' share one position so the
           S03 tilt-up is a pure target change: lerp the target from CAMS['crowd'] to CAMS['sky'].

RECIPES
    S01 sticker over the cake gap: ov = sticker(cam, gap_point, t, w=300, dy=-150) (or put the dict by hand).
    S01 title: {'kind':'title','t':t,'y':300}  - draw it first, captions on top.
    S02 b2: {'kind':'download','xy':(540,1180),'t':t,'w':620,'buzz':g - cue('s02_buzz')}
    S03: items += town + sky_bar(99, t, glitch=...) ; cam = lerp(CAMS['crowd'], CAMS['sky']); townspeople at
         SKY['crowd'] with SKY['crowd_yaw'] (they face the bar), heads pitched up.
         On s03_hundred: pct = 99 + 0.8 * bump(t) then back to 99.
    S08 b3: sticker pct 99 -> 100 on s08_crunch: {'kind':'bar', ..., 'pct': 100, 't': g - crunch}.
    S09 b1: sky_bar(100, t=g - ding) with look('day', post={... 'bloom': 0.45}).
    S09 b2: sky_bar(100, 0, shatter=g - shatter_cue); camera pulls back CAMS['sky'] -> CAMS['sky_wide'].
"""
import math
import sys
import zlib

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

import overlay as _ov
from engine import mat_trs, project, rot_x, rot_y, rot_z, scale_m, trans

_font = _ov._font
_back = _ov._back
_out3 = _ov._out3
_clamp = _ov._clamp
_vgrad = _ov._vgrad
_render_block = _ov._render_block
_compose_text = _ov._compose_text
_shine_band = _ov._shine_band
_paste_twinkle = _ov._paste_twinkle
_CAP_RATIO = -_font(1000, 900).getbbox('H', anchor='ls')[1] / 1000.0

REF_W, REF_H = 1080, 1920
KINDS = ('bar', 'title', 'download')
SS = 3
CAP_Y0, CAP_Y1 = 480, 700
SAFE = (0.0, 160.0, 950.0, 1590.0)

INK = (12, 8, 20)
WHITE = (255, 255, 255)
TRACK = ((0, (40, 36, 78)), (1, (14, 12, 34)))
AMBER = ((0, (255, 236, 120)), (0.45, (255, 184, 34)), (1, (238, 118, 10)))
GREEN = ((0, (196, 255, 150)), (0.45, (70, 232, 84)), (1, (18, 160, 58)))
AMBER_TXT = ((0, (255, 246, 170)), (0.5, (255, 196, 44)), (1, (246, 128, 16)))
GREEN_TXT = ((0, (214, 255, 190)), (0.5, (86, 238, 96)), (1, (24, 168, 60)))
SLIVER_RED = (255, 64, 84)

_CACHE = {}


def _cache_get(key, fn, limit=500):
    v = _CACHE.get(key)
    if v is None:
        if len(_CACHE) > limit:
            _CACHE.clear()
        v = fn()
        _CACHE[key] = v
    return v


def _h(*parts):
    """Deterministic 0..1 hash of numbers (never Python's hash())."""
    return (zlib.crc32(repr(parts).encode()) & 0xFFFFFF) / float(0xFFFFFF)


# =====================================================================  stuck motion (pure functions of t)
def fill_frac(pct):
    """Track fraction for a percentage: 0.9 * pct/99 up to 99, then 0.9..1.0 for 99..100."""
    p = _clamp(float(pct), 0.0, 100.0)
    if p <= 99.0:
        return 0.9 * p / 99.0
    return 0.9 + 0.1 * (p - 99.0)


def _judder(t, amp=1.0):
    """Fill offset (track fraction) for a stuck bar: twitches ~ +-0.006 at 24 Hz steps, plus a strain lunge
    (+0.03, 0.22 s) every 1.4 s that snaps back."""
    n = int(math.floor(t * 24.0))
    j = (_h('j', n) - 0.5) * 0.012
    if _h('jz', n) < 0.35:
        j *= 0.2
    u = (t % 1.4) / 0.22
    lunge = 0.03 * math.sin(math.pi * u) ** 0.7 if u < 1.0 else 0.0
    return (j + lunge) * amp


def _blink(t):
    """Sliver blink 0..1: on for the first half of every 0.4 s cycle (soft 0.016 s edges)."""
    ph = (t * 2.5) % 1.0
    if ph >= 0.5:
        return 0.0
    return _clamp(ph / 0.04) * _clamp((0.5 - ph) / 0.04)


def _shine_u(t, first=0.1, period=1.5, dur=0.55):
    """Position 0..1 of the shine sweep, or None when no sweep is running."""
    if t < first:
        return None
    u = ((t - first) % period) / dur
    return u if u < 1.0 else None


def _pop100(t):
    if t >= 0.3 or t < 0:
        return 1.0
    u = t / 0.3
    return 1.0 + 0.3 * math.sin(math.pi * u) * (1.0 - 0.35 * u)


# =====================================================================  text
def _cap_px(cap):
    return cap / _CAP_RATIO


def _text_spr(txt, px, k, weight=900, fill=WHITE, grad=None, outline=INK, sw=0.16, shadow=(0.05, 0.04, 0.55)):
    """Outlined bold text sprite. px = ref font size. -> (RGBA, (ax, ay) cap-centre, text width px)."""
    txt = txt or ' '
    key = ('txt', txt, round(float(px), 2), round(k, 4), weight, fill, grad, outline, sw, shadow)

    def calc():
        f = _font(px * k, weight)
        s_ = max(1, int(round(sw * f.size)))
        m = _render_block([[[(txt, False)]]], f, s_, f.size)
        spr = _compose_text(m, fill=fill, outline=outline, shadow=shadow, fill_grad=list(grad) if grad else None)
        return spr, m['anchor'], float(f.getlength(txt))
    return _cache_get(key, calc)


def _alpha_over(c, spr, dx, dy):
    dx, dy = int(round(dx)), int(round(dy))
    x0, y0 = max(0, dx), max(0, dy)
    x1, y1 = min(c.width, dx + spr.width), min(c.height, dy + spr.height)
    if x1 <= x0 or y1 <= y0:
        return
    c.alpha_composite(spr.crop((x0 - dx, y0 - dy, x1 - dx, y1 - dy)), (x0, y0))


def _put_cap(c, tt, x, y_cap_centre, align='c'):
    """Place a _text_spr: x = centre (align c) / left (l) / right (r) of the text, y = cap-height centre."""
    spr, (ax, ay), tw = tt
    cx = x + tw / 2.0 if align == 'l' else (x - tw / 2.0 if align == 'r' else x)
    _alpha_over(c, spr, cx - ax, y_cap_centre - ay)


def _number_sprite(disp, cap, k, green, sw=None, shadow=(0.05, 0.04, 0.55)):
    """'99%' with big digits (cap height `cap` ref px) and a smaller '%' (0.7 cap), shared baseline.
    -> (RGBA, width ref px, height ref px) ; sprite centre = centre of the digit cap box."""
    if sw is None:
        sw = 0.17 if cap * k < 160 else 0.12
    key = ('num', disp, round(cap, 2), round(k, 4), green, sw, shadow)

    def calc():
        grad = GREEN_TXT if green else AMBER_TXT
        ol = (10, 34, 14) if green else (40, 16, 4)
        dg = _text_spr(str(disp), _cap_px(cap), k, grad=grad, outline=ol, sw=sw, shadow=shadow)
        pc = _text_spr('%', _cap_px(cap * 0.7), k, grad=grad, outline=ol, sw=sw * 1.15, shadow=shadow)
        gap = 0.02 * cap * k
        tw = dg[2] + gap + pc[2]
        pad = int(math.ceil(0.5 * cap * k)) + 4
        W = int(math.ceil(tw + 2 * pad))
        H = int(math.ceil(cap * k * 1.0 + 2 * pad))
        cv = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        x0 = (W - tw) / 2.0
        yc = H / 2.0
        base = yc + cap * k / 2.0
        _put_cap(cv, dg, x0, yc, align='l')
        _put_cap(cv, pc, x0 + dg[2] + gap, base - 0.7 * cap * k / 2.0, align='l')
        return cv, tw / k, cap
    return _cache_get(key, calc)


# =====================================================================  the bar itself
def _bar_geom(w, bh):
    e = max(0.075 * bh, 2.4)          # black outer edge
    rim = max(0.11 * bh, 3.0)         # white rim
    pad = max(0.075 * bh, 2.0)        # gap between track wall and fill
    R = 0.40 * bh
    return e, rim, pad, R


def _bar_img(w, bh, frac, k, green=False, blink=0.0, shine=None, flash=0.0, track_alpha=255, shadow=True,
             stripes=True, ss=SS):
    """The bar (outer edge included) as an RGBA sprite at px scale k. Canvas = bar box + margin m on every side
    (m = 0.35 bh), so the bar centre is the canvas centre. Cached on quantized inputs."""
    frac = _clamp(frac, 0.0, 1.0)
    qf = round(frac * w * k * 2) / (w * k * 2)
    qb = round(blink * 6) / 6.0
    qs = None if shine is None else round(shine * 30) / 30.0
    qfl = round(flash * 6) / 6.0
    key = ('bar', round(w, 2), round(bh, 2), qf, round(k, 4), green, qb, qs, qfl, track_alpha, shadow, stripes, ss)

    def calc():
        SS = ss
        s = k * SS
        m = 0.35 * bh
        BW = int(round((w + 2 * m) * s))
        BH = int(round((bh + 2 * m) * s))
        BW += (-BW) % SS
        BH += (-BH) % SS
        x0, y0 = m * s, m * s
        x1, y1 = x0 + w * s, y0 + bh * s
        e, rim, pad, R = _bar_geom(w, bh)
        cv = Image.new('RGBA', (BW, BH), (0, 0, 0, 0))
        if shadow:
            sh = Image.new('L', (BW, BH), 0)
            ImageDraw.Draw(sh).rounded_rectangle([x0, y0 + 0.12 * bh * s, x1, y1 + 0.12 * bh * s], R * s, fill=150)
            sh = sh.filter(ImageFilter.GaussianBlur(max(1.0, 0.12 * bh * s)))
            cv.paste((6, 4, 24, 255), (0, 0), sh)
        d = ImageDraw.Draw(cv)
        d.rounded_rectangle([x0, y0, x1, y1], R * s, fill=INK + (255,))
        # white rim with a soft vertical shade
        rm = Image.new('L', (BW, BH), 0)
        ImageDraw.Draw(rm).rounded_rectangle([x0 + e * s, y0 + e * s, x1 - e * s, y1 - e * s], (R - e) * s, fill=255)
        cv.paste(_vgrad((BW, BH), [(0, (255, 255, 255)), (0.6, (244, 244, 252)), (1, (196, 200, 222))],
                        y0, y1), (0, 0), rm)
        # track
        ti = e + rim
        tx0, ty0, tx1, ty1 = x0 + ti * s, y0 + ti * s, x1 - ti * s, y1 - ti * s
        tR = max(1.0, (R - ti) * s)
        tm = Image.new('L', (BW, BH), 0)
        ImageDraw.Draw(tm).rounded_rectangle([tx0, ty0, tx1, ty1], tR, fill=255)
        tr = _vgrad((BW, BH), list(TRACK), ty0, ty1).convert('RGBA')
        hole = Image.new('RGBA', (BW, BH), (0, 0, 0, 0))
        hole.paste(tr, (0, 0), tm)
        if track_alpha < 255:
            # see-through track (hologram): cut the alpha inside the track
            a = np.asarray(cv.getchannel('A')).astype(np.float32)
            tmv = np.asarray(tm).astype(np.float32) / 255.0
            a = a * (1 - tmv) + tmv * track_alpha
            cv.putalpha(Image.fromarray(a.astype(np.uint8), 'L'))
            ta = hole.getchannel('A').point(lambda v: int(v * track_alpha / 255.0))
            hole.putalpha(ta)
            base = cv.copy()
            base.paste(hole, (0, 0), tm)
            cv = base
        else:
            cv.paste(tr, (0, 0), tm)
        d = ImageDraw.Draw(cv)
        # inner top shadow of the track
        ish = Image.new('L', (BW, BH), 0)
        ImageDraw.Draw(ish).rounded_rectangle([tx0, ty0, tx1, ty0 + (ty1 - ty0) * 0.30], tR, fill=110)
        ish = ImageChops.multiply(ish.filter(ImageFilter.GaussianBlur(max(1.0, 0.05 * bh * s))), tm)
        cv.paste((0, 0, 0, 255), (0, 0), ish) if track_alpha >= 255 else None
        # fill
        fx0, fy0, fy1 = tx0 + pad * s, ty0 + pad * s, ty1 - pad * s
        fmax = tx1 - pad * s
        fR = max(1.0, tR - pad * s)
        fw = (fmax - fx0) * qf
        fx1 = fx0 + max(fw, 0.0)
        fm = Image.new('L', (BW, BH), 0)
        if fw > 0.5:
            ImageDraw.Draw(fm).rounded_rectangle([fx0, fy0, max(fx1, fx0 + 2 * fR * 0.6), fy1],
                                                 min(fR, max(1.0, fw / 2)), fill=255)
        # empty sliver: blinking red glow between the fill end and the track end
        if qf < 0.999 and qb > 0.01:
            sm = Image.new('L', (BW, BH), 0)
            ImageDraw.Draw(sm).rounded_rectangle([fx0, fy0, fmax, fy1], fR, fill=255)
            cut = Image.new('L', (BW, BH), 0)
            ImageDraw.Draw(cut).rectangle([0, 0, fx1 + 0.4 * pad * s, BH], fill=255)
            sm = ImageChops.subtract(sm, cut)
            sm = sm.point(lambda v: int(v * qb * 0.95))
            cv.paste(SLIVER_RED + (255,), (0, 0), sm)
            gl = sm.filter(ImageFilter.GaussianBlur(max(1.0, 0.12 * bh * s))).point(lambda v: int(v * 0.6))
            gl = ImageChops.multiply(gl, tm)
            cv.paste((255, 150, 160, 255), (0, 0), gl)
        if fw > 0.5:
            cv.paste(_vgrad((BW, BH), list(GREEN if green else AMBER), fy0, fy1), (0, 0), fm)
            if stripes:
                st = Image.new('L', (BW, BH), 0)
                ds = ImageDraw.Draw(st)
                hgt = fy1 - fy0
                step = 0.62 * bh * s
                wv = 0.26 * bh * s
                xx = fx0 - hgt
                while xx < fx1 + hgt:
                    ds.polygon([(xx, fy1), (xx + wv, fy1), (xx + wv + hgt, fy0), (xx + hgt, fy0)], fill=46)
                    xx += step
                st = ImageChops.multiply(st, fm)
                cv.paste((255, 255, 255, 255), (0, 0), st)
            # glossy highlight band on the top 38 % of the fill
            gm = Image.new('L', (BW, BH), 0)
            hgt = fy1 - fy0
            ImageDraw.Draw(gm).rounded_rectangle([fx0 + 0.35 * hgt, fy0 + 0.10 * hgt,
                                                  max(fx0 + 0.36 * hgt, fx1 - 0.35 * hgt), fy0 + 0.40 * hgt],
                                                 0.15 * hgt, fill=120)
            gm = ImageChops.multiply(gm, fm)
            cv.paste((255, 255, 255, 255), (0, 0), gm)
            # darker bottom lip
            lm = Image.new('L', (BW, BH), 0)
            ImageDraw.Draw(lm).rectangle([fx0, fy1 - 0.16 * hgt, fx1, fy1], fill=70)
            lm = ImageChops.multiply(lm, fm)
            cv.paste((120, 40, 0, 255) if not green else (0, 80, 20, 255), (0, 0), lm)
            if qs is not None:
                band = _shine_band(BH, max(2, int(0.9 * bh * s)))
                lay = Image.new('L', (BW, BH), 0)
                xs = int(fx0 - band.width + qs * (fx1 - fx0 + 2 * band.width))
                lay.paste(band, (xs, 0))
                lay = ImageChops.multiply(lay, fm)
                cv.paste((255, 255, 255, 255), (0, 0), lay)
            if qfl > 0.01:
                cv.paste((255, 255, 255, 255), (0, 0), fm.point(lambda v: int(v * qfl * 0.9)))
        # top gloss line on the rim
        gl2 = Image.new('L', (BW, BH), 0)
        ImageDraw.Draw(gl2).rounded_rectangle([x0 + (R * 0.7) * s, y0 + e * s + 0.25 * rim * s,
                                               x1 - (R * 0.7) * s, y0 + e * s + 0.55 * rim * s],
                                              max(1, int(0.2 * rim * s)), fill=200)
        cv.paste((255, 255, 255, 255), (0, 0), gl2)
        return cv.reduce(SS)
    return _cache_get(key, calc)


# =====================================================================  sticker layout
def _layout(w, num_ratio=None, label=False, bh_ratio=0.19):
    w = float(w)
    bh = max(30.0, bh_ratio * w)
    cap = max(27.0, 0.15 * w) if num_ratio is None else num_ratio * w
    gap = (0.30 if num_ratio is None or num_ratio < 0.2 else 0.22) * cap
    lab_cap = max(20.0, 0.55 * cap)
    num_w = cap * 2.25                    # approx; real width from the sprite
    H = cap + gap + bh
    lab_h = lab_cap * 1.5 if label else 0.0
    return {'w': w, 'bh': bh, 'cap': cap, 'gap': gap, 'lab_cap': lab_cap, 'H': H, 'lab_h': lab_h,
            'num_w': num_w}


def sticker_size(w, label=False):
    """(W, H) ref px of the number + bar block (+ label above) including the outline."""
    L = _layout(w, label=label)
    return max(L['w'], L['num_w']) + 8.0, L['H'] + L['lab_h'] + 0.2 * L['cap'] + 8.0


def _state(pct, t, tick_from=None):
    """-> (displayed int, fill frac, green, blink, shine, flash, pop scale, jitter px)"""
    pct = _clamp(float(pct), 0.0, 100.0)
    shown = pct
    tick_pop = 1.0
    if tick_from is not None and t < 0.5:
        a = float(tick_from)
        shown = a + (pct - a) * _out3(t / 0.5)
        steps = abs(int(math.floor(pct)) - int(math.floor(a)))
        if steps > 0:
            ph = (t / 0.5 * steps) % 1.0
            tick_pop = 1.0 + 0.06 * math.sin(math.pi * ph)
    green = shown >= 100.0 - 1e-6
    disp = int(math.floor(shown + 1e-6))
    if green:
        frac = 1.0
        ts = t
        return disp, frac, True, 0.0, _shine_u(ts), _clamp(1.0 - ts / 0.14) if ts < 0.14 else 0.0, \
            _pop100(ts) * tick_pop, 0.0
    frac = fill_frac(shown) + _judder(t)
    frac = min(frac, 0.985)
    jit = 0.0
    n = int(math.floor(t * 24.0))
    if _h('jx', n) < 0.3:
        jit = (_h('jy', n) - 0.5) * 3.0
    return disp, frac, False, _blink(t), None, 0.0, tick_pop, jit


def _sticker_canvas(w, disp, frac, green, blink, shine, flash, k, label=None, num_ratio=None, track_alpha=255,
                    shadow=True, number=True, bh_ratio=0.19, ss=SS):
    """Whole sticker block. -> (RGBA canvas, (cx, cy) canvas px of the number+bar block centre,
    (bx0, by0, bx1, by1) canvas px of the bar box). A number wider than the bar is shrunk to fit."""
    L = _layout(w, num_ratio, label=bool(label), bh_ratio=bh_ratio)
    bh, cap, gap = L['bh'], L['cap'], L['gap']
    bar = _bar_img(w, bh, frac, k, green, blink, shine, flash, track_alpha, shadow, ss=ss)
    if number:
        shd = (0.05, 0.04, 0.55) if shadow else None
        num, nw, _ = _number_sprite(disp, cap, k, green, shadow=shd)
        if nw > 0.98 * w:
            c2 = cap * 0.98 * w / nw
            gap += cap - c2
            cap = c2
            num, nw, _ = _number_sprite(disp, cap, k, green, shadow=shd)
    else:
        num, nw, cap, gap = None, 0.0, 0.0, 0.0
    H = cap + gap + bh
    lab = None
    if label:
        lab = _text_spr(str(label).upper(), _cap_px(L['lab_cap']), k, fill=WHITE, outline=INK, sw=0.17)
    Wc = int(math.ceil(max(bar.width, (num.width if num else 0), (lab[0].width if lab else 0)) + 4))
    top_extra = (L['lab_cap'] * 1.5 * k if lab else 0.0)
    Hc = int(math.ceil(H * k + top_extra + max(bar.height - bh * k, 0) + (num.height - cap * k if num else 0) + 8))
    cv = Image.new('RGBA', (Wc, Hc), (0, 0, 0, 0))
    cx = Wc / 2.0
    y_top = (num.height - cap * k) / 2.0 + top_extra + 4 if num else top_extra + 4 + 0.35 * bh * k
    bcy = y_top + (cap + gap) * k + bh * k / 2.0
    _alpha_over(cv, bar, cx - bar.width / 2.0, bcy - bar.height / 2.0)
    if num:
        ncy = y_top + cap * k / 2.0
        _alpha_over(cv, num, cx - num.width / 2.0, ncy - num.height / 2.0)
    if lab:
        _put_cap(cv, lab, cx, y_top - 0.95 * L['lab_cap'] * k)
    bcy0 = y_top + H * k / 2.0
    box = (cx - w * k / 2.0, bcy - bh * k / 2.0, cx + w * k / 2.0, bcy + bh * k / 2.0)
    return cv, (cx, bcy0), box


def _blit(img, spr, X, Y, sc=1.0, alpha=1.0, anchor=None):
    """Composite RGBA spr onto RGB img so that sprite point `anchor` (default centre) lands on (X, Y)."""
    ax, ay = (spr.width / 2.0, spr.height / 2.0) if anchor is None else anchor
    if abs(sc - 1.0) > 1e-3:
        spr = spr.resize((max(1, int(round(spr.width * sc))), max(1, int(round(spr.height * sc)))), Image.BICUBIC)
        ax, ay = ax * sc, ay * sc
    a = spr.getchannel('A')
    if alpha < 0.999:
        a = a.point(lambda v: int(v * max(0.0, alpha) + 0.5))
    img.paste(spr.convert('RGB'), (int(round(X - ax)), int(round(Y - ay))), a)
    return img


def _draw_tail(img, k, box, target, w, bh):
    """Tapered white tail (black outline) from the bar box toward target (output px), + dot at the target."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    tx, ty = target
    dx, dy = tx - cx, ty - cy
    D = math.hypot(dx, dy)
    if D < 1e-3:
        return img
    ux, uy = dx / D, dy / D
    # exit point on the box edge
    hw, hh = (x1 - x0) / 2.0, (y1 - y0) / 2.0
    tt = min(hw / abs(ux) if abs(ux) > 1e-6 else 1e9, hh / abs(uy) if abs(uy) > 1e-6 else 1e9)
    sx, sy = cx + ux * tt * 0.8, cy + uy * tt * 0.8
    L = D - tt * 0.8
    maxL = max(0.9 * w, 150.0) * k
    reach = L <= maxL
    L = min(L, maxL)
    if L < 4 * k:
        return img
    ex, ey = sx + ux * (L - (6 * k if reach else 0)), sy + uy * (L - (6 * k if reach else 0))
    base = max(0.85 * bh, 16.0) * k
    px, py = -uy, ux
    pts = [(sx + px * base / 2, sy + py * base / 2), (sx - px * base / 2, sy - py * base / 2), (ex, ey)]
    xs = [p[0] for p in pts] + [tx]
    ys = [p[1] for p in pts] + [ty]
    m = 20 * k
    ox, oy = min(xs) - m, min(ys) - m
    W = int(max(xs) - ox + m) + 2
    H = int(max(ys) - oy + m) + 2
    cv = Image.new('RGBA', (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(cv)
    P = [((x - ox) * SS, (y - oy) * SS) for x, y in pts]
    ow = max(2.0, 0.07 * bh * k) * SS
    d.line(P + [P[0]], fill=INK + (255,), width=int(2 * ow), joint='curve')
    d.polygon(P, fill=INK + (255,))
    # inner white wedge (shrunk toward the centroid)
    gx = sum(p[0] for p in P) / 3.0
    gy = sum(p[1] for p in P) / 3.0
    sh = 0.6
    Pi = [(gx + (p[0] - gx) * sh, gy + (p[1] - gy) * sh) for p in P]
    Pi[2] = (P[2][0] - ux * ow * 1.6, P[2][1] - uy * ow * 1.6)
    Pi[0] = (P[0][0] - px * ow * 0.9, P[0][1] - py * ow * 0.9)
    Pi[1] = (P[1][0] + px * ow * 0.9, P[1][1] + py * ow * 0.9)
    d.polygon(Pi, fill=WHITE + (255,))
    if reach:
        r = max(5.0, 0.13 * bh) * k * SS
        qx, qy = (tx - ox) * SS, (ty - oy) * SS
        d.ellipse([qx - r - ow, qy - r - ow, qx + r + ow, qy + r + ow], fill=INK + (255,))
        d.ellipse([qx - r, qy - r, qx + r, qy + r], fill=WHITE + (255,))
        d.ellipse([qx - r * 0.45, qy - r * 0.45, qx + r * 0.45, qy + r * 0.45], fill=SLIVER_RED + (255,))
    spr = cv.reduce(SS)
    img.paste(spr.convert('RGB'), (int(round(ox)), int(round(oy))), spr.getchannel('A'))
    return img


# =====================================================================  'bar'
def _draw_bar(img, ov, k, t):
    cx, cy = (float(v) for v in ov.get('xy', (540, 1000)))
    w = _clamp(float(ov.get('w', 360)), 120.0, 700.0)
    pct = float(ov.get('pct', 99))
    disp, frac, green, blink, shine, flash, pop, jit = _state(pct, t, ov.get('tick_from'))
    label = ov.get('label')
    cv, (ax, ay), box = _sticker_canvas(w, disp, frac, green, blink, shine, flash, k, label=label)
    shake = float(ov.get('shake', 0.0))
    jx = jit + shake * 9.0 * math.sin(t * 2 * math.pi * 17.0)
    jy = shake * 6.0 * math.cos(t * 2 * math.pi * 23.0)
    X, Y = (cx + jx) * k, (cy + jy) * k
    alpha = float(ov.get('alpha', 1.0))
    if ov.get('pointer') is not None:
        L = _layout(w)
        bx0, by0, bx1, by1 = box
        obox = (X + (bx0 - ax) * pop, Y + (by0 - ay) * pop, X + (bx1 - ax) * pop, Y + (by1 - ay) * pop)
        px_, py_ = ov['pointer']
        img = _draw_tail(img, k, obox, (float(px_) * k, float(py_) * k), w, L['bh'])
    img = _blit(img, cv, X, Y, sc=pop, alpha=alpha, anchor=(ax, ay))
    if green and t < 0.8:
        # twinkles bursting around the bar
        L = _layout(w)
        for i in range(5):
            ph = _clamp((t - 0.04 * i) / 0.6)
            if ph <= 0 or ph >= 1:
                continue
            a = 2 * math.pi * (i / 5.0) + 0.6
            rx = (w * 0.55 + 0.25 * w * ph) * math.cos(a)
            ry = (L['H'] * 0.55 + 0.3 * L['H'] * ph) * math.sin(a)
            R = (0.08 * w + 8) * k * math.sin(math.pi * ph)
            if R > 1.5:
                spr, (ox, oy) = _ov._twinkle(R)
                img.paste(spr.convert('RGB'), (int(round(X + rx * k - ox)), int(round(Y + ry * k - oy))),
                          spr.getchannel('A'))
    return img


# =====================================================================  'title'
def _draw_title(img, ov, k, t):
    text = str(ov.get('text', 'EVERYTHING STOPS AT 99%'))
    yc = float(ov.get('y', 310))
    CAPW, CAPN = 72.0, 104.0
    words = text.split()
    # line split: the last line holds the "99%" token; choose the most balanced split
    fw = _font(_cap_px(CAPW) * k, 900)
    sp = fw.getlength(' ') / k

    def wlen(wd):
        if '99' in wd and '%' in wd:
            return _number_sprite(wd.replace('%', ''), CAPN, k, False)[1]
        return fw.getlength(wd) / k
    best = None
    for i in range(1, len(words) + 1):
        a, b = words[:i], words[i:]
        la = sum(wlen(x) for x in a) + sp * (len(a) - 1)
        lb = sum(wlen(x) for x in b) + sp * max(0, len(b) - 1) if b else 0
        cost = max(la, lb)
        if best is None or cost < best[0]:
            best = (cost, [a, b] if b else [a])
    lines = best[1]
    maxw = best[0]
    fit = min(1.0, 840.0 / max(1.0, maxw))
    capw, capn = CAPW * fit, CAPN * fit
    bar_w, bar_h = 600.0, 44.0
    # vertical stack: line1 (capw), gap, line2 (capn on the number), gap, bar
    g1, g2 = 36.0, 26.0
    has_num = [any(('99' in x and '%' in x) for x in ln) for ln in lines]
    caps = [capn if hn else capw for hn in has_num]
    total = sum(caps) + g1 * (len(lines) - 1) + g2 + bar_h
    y = yc - total / 2.0
    pulse = 1.0 + 0.06 * max(0.0, math.sin(math.pi * ((t % 0.8) / 0.25))) if (t % 0.8) < 0.25 else 1.0
    alpha = float(ov.get('alpha', 1.0))
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    nums = []
    for li, ln in enumerate(lines):
        cap_line = caps[li]
        baseline = y + cap_line
        widths = [wlen(x) * fit for x in ln]
        tot = sum(widths) + sp * fit * (len(ln) - 1)
        x = 540.0 - tot / 2.0
        for wd, ww in zip(ln, widths):
            if '99' in wd and '%' in wd:
                nums.append((wd.replace('%', ''), x + ww / 2.0, baseline - capn / 2.0))
            else:
                tt = _text_spr(wd, _cap_px(capw), k, fill=WHITE, outline=INK, sw=0.15)
                _put_cap(layer, tt, x * k, (baseline - capw / 2.0) * k, align='l')
            x += ww + sp * fit
        y += cap_line + g1
    y += g2 - g1
    disp, frac, green, blink, shine, flash, pop, jit = _state(99.0, t)
    bar = _bar_img(bar_w, bar_h, frac, k, False, blink, None, 0.0)
    _alpha_over(layer, bar, 540 * k - bar.width / 2.0 + jit * k, (y + bar_h / 2.0) * k - bar.height / 2.0)
    for (dsp, nx, ny) in nums:
        spr, _, _ = _number_sprite(dsp, capn, k, False)
        if pulse > 1.001:
            spr = spr.resize((int(round(spr.width * pulse)), int(round(spr.height * pulse))), Image.BICUBIC)
        _alpha_over(layer, spr, nx * k - spr.width / 2.0, ny * k - spr.height / 2.0)
    a = layer.getchannel('A')
    if alpha < 0.999:
        a = a.point(lambda v: int(v * alpha))
    img.paste(layer.convert('RGB'), (0, 0), a)
    return img


# =====================================================================  'download'
def _file_icon(k, s_ref):
    def calc():
        s = k * SS
        W, H = int(math.ceil(1.0 * s_ref * s)), int(math.ceil(1.2 * s_ref * s))
        cv = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(cv)
        u = s_ref * s
        lw = max(2, int(0.06 * u))
        page = [(0.12 * u, 0.06 * u), (0.62 * u, 0.06 * u), (0.88 * u, 0.32 * u), (0.88 * u, 1.12 * u),
                (0.12 * u, 1.12 * u)]
        d.polygon(page, fill=(255, 255, 255, 255), outline=INK + (255,), width=lw)
        d.line(page + [page[0]], fill=INK + (255,), width=lw, joint='curve')
        d.polygon([(0.62 * u, 0.06 * u), (0.62 * u, 0.32 * u), (0.88 * u, 0.32 * u)], fill=(200, 196, 236, 255),
                  outline=INK + (255,), width=lw)
        # big down arrow
        c = (110, 80, 240, 255)
        d.rectangle([0.41 * u, 0.40 * u, 0.59 * u, 0.70 * u], fill=c)
        d.polygon([(0.26 * u, 0.66 * u), (0.74 * u, 0.66 * u), (0.50 * u, 0.92 * u)], fill=c)
        d.rounded_rectangle([0.26 * u, 0.96 * u, 0.74 * u, 1.02 * u], int(0.03 * u), fill=c)
        return cv.reduce(SS)
    return _cache_get(('file', round(k, 4), s_ref), calc)


def _spinner(k, r_ref, t):
    n = 10
    step = int(math.floor(t * 12.0)) % n
    key = ('spin', round(k, 4), r_ref, step)

    def calc():
        s = k * SS
        S = int(math.ceil(2.5 * r_ref * s))
        cv = Image.new('RGBA', (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(cv)
        c = S / 2.0
        for i in range(n):
            a = 2 * math.pi * i / n - math.pi / 2
            age = (step - i) % n
            q = 1.0 - age / float(n)
            rr = (0.17 + 0.10 * q) * r_ref * s
            x, y = c + math.cos(a) * r_ref * s, c + math.sin(a) * r_ref * s
            col = (int(110 + 145 * q * 0.4), int(80 + 60 * (1 - q)), 240, int(80 + 175 * q))
            d.ellipse([x - rr - 0.05 * r_ref * s, y - rr - 0.05 * r_ref * s, x + rr + 0.05 * r_ref * s,
                       y + rr + 0.05 * r_ref * s], fill=(12, 8, 20, int(60 + 195 * q)))
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=col)
        return cv.reduce(SS)
    return _cache_get(key, calc)


def _draw_download(img, ov, k, t):
    cx, cy = (float(v) for v in ov.get('xy', (540, 1180)))
    w = float(ov.get('w', 620))
    sc = w / 620.0
    W, H = 620.0, 420.0
    kk = k * sc
    pct = float(ov.get('pct', 99))
    buzz = ov.get('buzz')
    bz = None if buzz is None else float(buzz)
    hot = bz is not None and 0.0 <= bz < 0.35
    key = ('dl_panel', round(kk, 4), hot)

    def panel():
        s = kk * SS
        m = 40.0
        CW, CH = int(round((W + 2 * m) * s)), int(round((H + 2 * m + 16) * s))
        CW += (-CW) % SS
        CH += (-CH) % SS
        x0, y0, x1, y1 = m * s, m * s, (m + W) * s, (m + H) * s
        R = 40 * s
        cv = Image.new('RGBA', (CW, CH), (0, 0, 0, 0))
        sh = Image.new('L', (CW, CH), 0)
        ImageDraw.Draw(sh).rounded_rectangle([x0 + 10 * s, y0 + 18 * s, x1 - 10 * s, y1 + 18 * s], R, fill=160)
        cv.paste((8, 4, 30, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(12 * s)))
        d = ImageDraw.Draw(cv)
        d.rounded_rectangle([x0 - 6 * s, y0 - 6 * s, x1 + 6 * s, y1 + 6 * s], R + 6 * s, fill=INK + (255,))
        rim = (255, 70, 86) if hot else (150, 120, 255)
        d.rounded_rectangle([x0, y0, x1, y1], R, fill=rim + (255,))
        inner = Image.new('L', (CW, CH), 0)
        b = 10 * s
        ImageDraw.Draw(inner).rounded_rectangle([x0 + b, y0 + b, x1 - b, y1 - b], R - b, fill=255)
        cv.paste(_vgrad((CW, CH), [(0, (255, 255, 255)), (1, (226, 220, 252))], y0, y1), (0, 0), inner)
        # header band
        hm = Image.new('L', (CW, CH), 0)
        ImageDraw.Draw(hm).rectangle([0, 0, CW, y0 + 96 * s], fill=255)
        hm = ImageChops.multiply(hm, inner)
        hdr = [(0, (140, 104, 255)), (1, (88, 60, 214))] if not hot else [(0, (255, 110, 120)), (1, (214, 40, 60))]
        cv.paste(_vgrad((CW, CH), hdr, y0, y0 + 96 * s), (0, 0), hm)
        d = ImageDraw.Draw(cv)
        d.rectangle([x0 + b, y0 + 96 * s, x1 - b, y0 + 101 * s], fill=INK + (255,))
        # header gloss
        d.rounded_rectangle([x0 + 30 * s, y0 + 18 * s, x1 - 30 * s, y0 + 24 * s], int(3 * s),
                            fill=(255, 255, 255, 70))
        return cv.reduce(SS), (m * kk, m * kk)
    base, (ox, oy) = _cache_get(key, panel)
    c = base.copy()

    def P(x, y):
        return ox + x * kk, oy + y * kk
    # header text, dots cycle
    nd = int(math.floor(t * 3.0)) % 4
    hdr = _text_spr('DOWNLOADING', _cap_px(40), kk, fill=WHITE, outline=INK, sw=0.16)
    dots = _text_spr('.' * max(1, nd) if nd else ' ', _cap_px(40), kk, fill=WHITE, outline=INK, sw=0.16)
    full = _text_spr('DOWNLOADING...', _cap_px(40), kk, fill=WHITE, outline=INK, sw=0.16)
    tx = P(W / 2.0, 0)[0] - full[2] / 2.0
    _put_cap(c, hdr, tx, P(0, 50)[1], align='l')
    if nd:
        _put_cap(c, dots, tx + hdr[2] + 4 * kk, P(0, 50)[1], align='l')
    # file icon + bar sticker
    ic = _file_icon(kk, 110.0)
    _alpha_over(c, ic, P(34, 0)[0], P(0, 140)[1])
    disp, frac, green, blink, shine, flash, pop, jit = _state(pct, t)
    st, (sax, say), _ = _sticker_canvas(390, disp, frac, green, blink, shine, flash, kk, num_ratio=0.135)
    _alpha_over(c, st, P(370, 0)[0] - sax + jit * kk, P(0, 212)[1] - say)
    # bottom row: spinner + Time left: forever
    sp_ = _spinner(kk, 26.0, t)
    _alpha_over(c, sp_, P(70, 0)[0] - sp_.width / 2.0, P(0, 362)[1] - sp_.height / 2.0)
    a1 = _text_spr('Time left:', _cap_px(30), kk, fill=(44, 30, 96), outline=WHITE, sw=0.12, shadow=None)
    a2 = _text_spr('forever', _cap_px(32), kk, fill=(236, 36, 60), outline=WHITE, sw=0.12, shadow=None)
    x = P(116, 0)[0]
    _put_cap(c, a1, x, P(0, 362)[1], align='l')
    _put_cap(c, a2, x + a1[2] + 14 * kk, P(0, 362)[1], align='l')
    # pop in + buzz shake
    pop_in = max(0.02, _back(t / 0.2, 1.8)) if t < 0.2 else 1.0
    pop_in = 0.85 + 0.15 * pop_in
    jx = jy = 0.0
    if hot:
        f = 1.0 - bz / 0.35
        jx = 14.0 * f * math.sin(2 * math.pi * 26 * bz)
        jy = 5.0 * f * math.cos(2 * math.pi * 31 * bz)
    return _blit(img, c, (cx + jx) * k, (cy + jy) * k, sc=pop_in, alpha=float(ov.get('alpha', 1.0)))


# =====================================================================  entry point
_DRAW = {'bar': _draw_bar, 'title': _draw_title, 'download': _draw_download}


def draw(img, ov, g=0.0):
    """Draw ONE overlay dict (kind in KINDS) onto a copy of img; returns the RGB result."""
    out = img.convert('RGB') if img.mode != 'RGB' else img.copy()
    if not ov:
        return out
    fn = _DRAW.get(ov.get('kind'))
    if fn is None:
        return out
    t = float(ov.get('t', 0.0))
    if t < 0:
        return out
    k = out.width / float(REF_W)
    try:
        return fn(out, ov, k, t)
    except Exception as e:      # never let a sticker kill a frame
        print('bar99: %s failed: %r' % (ov.get('kind'), e), file=sys.stderr)
        return out


# =====================================================================  tracking
def track(cam, world_pos, w=360, dy=0, label=False):
    """World point -> sticker centre (cx, cy) in 1080x1920 ref px, or None. See module docstring."""
    x, y, d = project(cam, world_pos, REF_W, REF_H)
    if not (d > 0.05) or x != x:
        return None
    y += float(dy)
    sx0, sy0, sx1, sy1 = SAFE
    if x < sx0 - 60 or x > sx1 + 60 or y < sy0 - 60 or y > sy1 + 60:
        return None
    W, H = sticker_size(w, label)
    lab = _layout(w, label=label)['lab_h']
    # (x, y) is the number+bar block centre; the label sticks out above it
    top_off = H / 2.0 + lab / 2.0
    bot_off = H / 2.0 - lab / 2.0
    x = min(max(x, sx0 + W / 2.0 + 10), sx1 - W / 2.0 - 10)
    y = min(max(y, sy0 + top_off + 10), sy1 - bot_off - 10)
    if y + bot_off > CAP_Y0 - 30 and y - top_off < CAP_Y1 + 30:
        up = CAP_Y0 - 30 - bot_off
        down = CAP_Y1 + 30 + top_off
        if up - top_off < sy0:            # no room above the band
            y = down
        else:
            y = up if abs(y - up) <= abs(y - down) else down
    return (float(x), float(y))


def sticker(cam, world_pos, t, pct=99, w=360, dy=-110, label=None, pointer=True, **extra):
    """Full 'bar' overlay dict tracked to world_pos (None when hidden). pointer=True aims the tail at the point."""
    xy = track(cam, world_pos, w=w, dy=dy, label=bool(label))
    if xy is None:
        return None
    ov = {'kind': 'bar', 'xy': xy, 'w': w, 'pct': pct, 't': t}
    if label:
        ov['label'] = label
    if pointer:
        px, py, _ = project(cam, world_pos, REF_W, REF_H)
        ov['pointer'] = (float(px), float(py))
    ov.update(extra)
    return ov


# =====================================================================  3D giant sky bar
_SKY_W_REF = 1000.0                   # bar width in texture ref units (texture px = ref units)
_SKY_NUM = 0.35                       # digit cap = 0.35 x bar width (100 is shrunk to fit the bar)
_SKY_BH = 0.17                        # bar height = 0.17 x bar width
_SKY_TEX = (1160, 800)                # fixed texture size (px); block centre = texture centre
_SKY_U = 0.044                        # world units per texture px -> bar 44 wide, digits 15.4 tall
SKY = {
    'pos': (-1.0, 61.0, -53.0),       # centre of the whole graphic (number + bar)
    'size': (_SKY_TEX[0] * _SKY_U, _SKY_TEX[1] * _SKY_U),   # world w x h of the textured quad (51.0 x 35.2)
    'bar_size': (_SKY_W_REF * _SKY_U, _SKY_W_REF * _SKY_BH * _SKY_U),   # the bar track itself (44 x 7.5)
    'pitch': 36.0,                    # tilt: top leans toward +Z so the face looks down the street
}


def _sky_layout():
    return _layout(_SKY_W_REF, _SKY_NUM, bh_ratio=_SKY_BH)


def _sky_tex(disp, frac, green, blink, shine, flash, glitch_v=0):
    """Cached fixed-size RGBA texture of the sky graphic. glitch_v > 0 = sliced / RGB-split variant."""
    key = ('skytex', disp, round(frac, 4), green, round(blink, 2), None if shine is None else round(shine, 3),
           round(flash, 2), glitch_v)

    def calc():
        cv, (ax, ay), box = _sticker_canvas(_SKY_W_REF, disp, frac, green, blink, shine, flash, 1.0,
                                            num_ratio=_SKY_NUM, track_alpha=205, shadow=False, bh_ratio=_SKY_BH,
                                            ss=2)
        out = Image.new('RGBA', _SKY_TEX, (0, 0, 0, 0))
        out.alpha_composite(cv, (int(round(_SKY_TEX[0] / 2.0 - ax)), int(round(_SKY_TEX[1] / 2.0 - ay))))
        cv = out
        if glitch_v:
            arr = np.asarray(cv).copy()
            rng = np.random.default_rng([77, int(glitch_v)])
            H = arr.shape[0]
            for _ in range(7):
                r = rng.random(3)
                y0 = int(r[0] * H)
                hgt = int(H * (0.03 + 0.10 * r[1]))
                sh = int((r[2] - 0.5) * 0.10 * arr.shape[1])
                arr[y0:y0 + hgt] = np.roll(arr[y0:y0 + hgt], sh, axis=1)
            out = arr.copy()
            off = int(0.012 * arr.shape[1])
            out[..., 0] = np.roll(arr[..., 0], off, axis=1)
            out[..., 2] = np.roll(arr[..., 2], -off, axis=1)
            out[..., 3] = np.maximum(np.maximum(np.roll(arr[..., 3], off, axis=1), np.roll(arr[..., 3], -off, axis=1)),
                                     arr[..., 3])
            cv = Image.fromarray(out, 'RGBA')
        return cv
    return _cache_get(key, calc, limit=60)


_IMG = {}


def _glow_img(kind='glow', N=128):
    """Soft additive sprites: 'glow' (radial), 'oval' (wide ellipse), 'band' (horizontal scan band),
    'lines' (scan lines), 'beam' (ray: bright at the base u=0), 'ring' (thin ring), 'spark' (4-point star)."""
    key = (kind, N)
    if key in _IMG:
        return _IMG[key]
    yy, xx = np.mgrid[0:N, 0:N].astype(float)
    u = (xx + 0.5) / N * 2 - 1
    v = (yy + 0.5) / N * 2 - 1
    r = np.sqrt(u * u + v * v)
    if kind == 'glow' or kind == 'oval':
        a = np.clip(1 - r, 0, 1) ** 2.0
    elif kind == 'band':
        a = np.clip(1 - np.abs(v), 0, 1) ** 2.5 * np.clip((1 - np.abs(u)) / 0.1, 0, 1)
    elif kind == 'lines':
        a = (0.5 + 0.5 * np.cos(v * math.pi * 24)) ** 4 * 0.6 * np.clip((1 - np.abs(u)) / 0.05, 0, 1)
    elif kind == 'beam':
        along = np.clip((u + 1) / 2, 0, 1)       # 0 at the base (left) .. 1 at the tip
        a = np.clip(1 - np.abs(v), 0, 1) ** 2.2 * (1 - along) ** 1.3 * np.clip(along / 0.05, 0, 1)
    elif kind == 'ring':
        a = np.clip(1 - np.abs(r - 0.85) / 0.12, 0, 1) ** 1.5
    elif kind == 'spark':
        ax_, ay_ = np.abs(u), np.abs(v)
        ray1 = np.clip(1 - ay_ / 0.07, 0, 1) * np.clip(1 - ax_, 0, 1) ** 1.5
        ray2 = np.clip(1 - ax_ / 0.07, 0, 1) * np.clip(1 - ay_, 0, 1) ** 1.5
        a = np.clip(np.maximum(ray1, ray2) + np.clip(1 - r * 2.2, 0, 1) ** 2, 0, 1)
    else:
        raise ValueError(kind)
    arr = np.zeros((N, N, 4), np.uint8)
    arr[..., :3] = 255
    arr[..., 3] = np.clip(a * 255, 0, 255).astype(np.uint8)
    im = Image.fromarray(arr, 'RGBA')
    _IMG[key] = im
    return im


def _tinted(kind, color):
    key = ('tint', kind, tuple(color))
    if key not in _IMG:
        base = _glow_img(kind)
        im = Image.new('RGBA', base.size, tuple(color) + (255,))
        im.putalpha(base.getchannel('A'))
        _IMG[key] = im
    return _IMG[key]


def _add_quad(M, size, kind, color, alpha, key=None):
    return {'kind': 'quad', 'size': (float(size[0]), float(size[1])), 'img': _tinted(kind, color),
            'tex_key': ('bar99', kind, tuple(color)), 'm': M, 'blend': 'add', 'unlit': True, 'emit': 1.0,
            'cast': False, 'alpha': float(_clamp(alpha, 0.0, 1.0)), 'color': tuple(color)}


def _add_bb(pos, size, kind, color, alpha, roll=0.0):
    return {'kind': 'quad', 'size': (float(size), float(size)), 'img': _tinted(kind, color),
            'tex_key': ('bar99', kind, tuple(color)), 'pos': tuple(float(v) for v in pos), 'rot': (0, 0, 0),
            'billboard': True, 'roll': float(roll), 'blend': 'add', 'unlit': True, 'emit': 1.0, 'cast': False,
            'alpha': float(_clamp(alpha, 0.0, 1.0)), 'color': tuple(color)}


def _sky_M(pos=None):
    p = SKY['pos'] if pos is None else pos
    return trans(*p) @ rot_x(SKY['pitch'])


def _glitch_amount(t):
    """0..1 glitch burst intensity (bursts ~ every 1.7 s, 0.1-0.2 s long), pure function of t."""
    n = int(math.floor(t / 1.7))
    out = 0.0
    for m in (n - 1, n):
        start = m * 1.7 + 0.2 + 1.1 * _h('gs', m)
        dur = 0.10 + 0.10 * _h('gd', m)
        if start <= t < start + dur:
            out = max(out, 0.6 + 0.4 * _h('gi', int(t * 30)))
    return out


def sky_bar(pct=99.0, t=0.0, shatter=None, glitch=0.0, pos=None, alpha=1.0):
    """Items of the GIANT hologram sky bar (see module docstring). Fresh list every call."""
    t = float(t)
    M = _sky_M(pos)
    if shatter is not None and float(shatter) >= 0.0:
        return _shatter(M, float(shatter))
    Wq, Hq = SKY['size']
    pct = float(pct)
    green = pct >= 100.0
    out = []
    if green:
        disp, frac, blink, flash = 100, 1.0, 0.0, (_clamp(1.0 - t / 0.25) if t < 0.25 else 0.0)
        sh = _shine_u(t, 0.15, 1.5, 0.6)
        shine = None if sh is None else round(sh * 10) / 10.0
        pop = _pop100(t)
        gl = 0.0
        flick = 1.0
    else:
        disp = int(math.floor(pct + 1e-6))
        q = round((_judder(t, 1.6)) / 0.008) * 0.008          # 3D judder: coarser steps
        frac = min(0.985, fill_frac(pct) + q)
        blink = 1.0 if _blink(t) > 0.5 else 0.0
        shine, flash, pop = None, 0.0, 1.0
        gl = max(_glitch_amount(t), _clamp(float(glitch)))
        n = int(math.floor(t * 20))
        flick = 0.88 + 0.12 * _h('fl', n)
        if gl > 0:
            flick *= 0.55 + 0.35 * _h('fg', n)
    gv = 0
    if gl > 0.3:
        gv = 1 + int(_h('gv', int(math.floor(t * 15))) * 3)
    tex = _sky_tex(disp, round(frac, 3), green, blink, shine, flash, gv)
    jump = 0.0
    if gl > 0.3:
        jump = (_h('gj', int(math.floor(t * 15))) - 0.5) * 2.4 * gl
    S = trans(jump, 0, 0) @ scale_m(pop, pop, 1.0)
    out.append({'kind': 'quad', 'size': (Wq, Hq), 'img': tex,
                'tex_key': ('bar99_sky', disp, round(frac, 3), green, blink, shine, round(flash, 2), gv),
                'm': M @ S @ trans(0, 0, 0.05), 'unlit': True, 'emit': 1.0, 'cast': False,
                'alpha': float(_clamp(alpha * (0.93 if not green else 1.0) * (0.75 + 0.25 * flick)))})
    # translucent backing slab behind the bar part (gives it a little thickness from oblique views)
    L = _sky_layout()
    bar_w, bar_h = SKY['bar_size']
    bar_cy = -(L['H'] / 2.0 - L['bh'] / 2.0) * _SKY_U   # bar centre below the block centre
    slab_c = (0, 50, 20) if green else (16, 12, 40)
    out.append({'kind': 'box', 'size': (bar_w * 0.9, bar_h * 0.62, 1.2), 'color': slab_c, 'bevel': True,
                'm': M @ S @ trans(0, bar_cy, -0.75), 'alpha': 0.55 * alpha, 'emit': 0.3, 'cast': False})
    col = (120, 255, 120) if green else (255, 176, 40)
    hot = (220, 255, 200) if green else (255, 220, 120)
    k_g = (1.6 + 0.6 * math.sin(math.pi * _clamp(t / 0.3))) if green else (0.75 + 0.25 * flick)
    out.append(_add_quad(M @ S @ trans(0, 0, -1.6), (Wq * 2.0, Hq * 2.2), 'oval', col, 0.55 * k_g * alpha))
    out.append(_add_quad(M @ S @ trans(0, bar_cy, -1.4), (bar_w * 1.3, bar_h * 3.6), 'oval', hot,
                         0.5 * k_g * alpha))
    out.append(_add_quad(M @ S @ trans(0, -bar_cy * 0.6, -1.5), (bar_w * 1.0, Hq * 0.9), 'oval', hot,
                         0.35 * k_g * alpha))
    # hologram scan band sweeping down + faint scan lines
    ph = (t % 1.9) / 1.9
    yb = Hq * (0.55 - 1.1 * ph)
    out.append(_add_quad(M @ S @ trans(0, yb, 0.12), (Wq * 0.98, Hq * 0.10), 'band',
                         (200, 255, 210) if green else (255, 236, 190), 0.22 * alpha))
    out.append(_add_quad(M @ S @ trans(0, bar_cy, 0.10), (bar_w, bar_h), 'lines',
                         (255, 255, 255), 0.06 * alpha))
    if green:
        # blinding: big white-green flash + rays
        f = _clamp(1.0 - t / 0.5) if t < 0.5 else 0.0
        out.append(_add_bb(_pt(M, (0, 0, 2.0)), Wq * (1.4 + 1.2 * f), 'glow', (190, 255, 170),
                           (0.45 + 0.5 * f) * alpha))
        out += _rays(M, t, (170, 255, 140), 10, 70.0, 0.18 + 0.25 * f, rot_speed=6.0, seed=3)
    else:
        out.append(_add_bb(_pt(M, (0, 0, -1.0)), Wq * 1.25, 'glow', (255, 190, 80), 0.16 * flick * alpha))
    return out


def _pt(M, p):
    v = M @ np.array([p[0], p[1], p[2], 1.0])
    return (float(v[0]), float(v[1]), float(v[2]))


def _rays(M, t, color, n, length, alpha, rot_speed=8.0, seed=0, width=5.0):
    out = []
    for i in range(n):
        r = np.random.default_rng([int(seed), i, 991]).random(4)
        ang = 360.0 * i / n + 14.0 * (r[0] - 0.5) + rot_speed * t
        Lr = length * (0.7 + 0.6 * r[1])
        wd = width * (0.7 + 0.8 * r[2])
        a = alpha * (0.7 + 0.3 * math.sin(t * 5.0 + r[3] * 6.28))
        F = M @ rot_z(ang) @ trans(Lr / 2.0, 0, -0.3)
        out.append(_add_quad(F, (Lr, wd), 'beam', color, a))
    return out


# ---------------------------------------------------------------------  shatter
_SH = {}


def _shard_layout():
    """Static shard table (cached): local (x, y) in the bar plane, colour from the green texture, size."""
    if 'tab' in _SH:
        return _SH['tab']
    tex = _sky_tex(100, 1.0, True, 0.0, None, 0.0)
    Wq, Hq = SKY['size']
    arr = np.asarray(tex).astype(np.float32)
    cols, rows = 23, max(6, int(round(23 * Hq / Wq)))
    cw, ch = Wq / cols, Hq / rows
    tab = []
    i = 0
    for r in range(rows):
        for c in range(cols):
            x0 = int(c / cols * tex.width)
            x1 = int((c + 1) / cols * tex.width)
            y0 = int(r / rows * tex.height)
            y1 = int((r + 1) / rows * tex.height)
            cell = arr[y0:y1, x0:x1]
            a = cell[..., 3] / 255.0
            cov = float(a.mean())
            for half in (0, 1):
                rng = np.random.default_rng([4242, i])
                q = rng.random(14)               # every draw unconditional
                i += 1
                if cov < 0.22:
                    continue
                wgt = a[..., None] + 1e-3
                rgb = (cell[..., :3] * wgt).sum(axis=(0, 1)) / wgt.sum()
                lum = 0.3 * rgb[0] + 0.59 * rgb[1] + 0.11 * rgb[2]
                if lum < 150:                    # dark track / outline -> bright glass tint
                    rgb = np.array((170.0, 255.0, 200.0)) if q[2] < 0.6 else np.array((255.0, 236.0, 150.0))
                lx = -Wq / 2 + (c + 0.5) * cw + (q[0] - 0.5) * cw * 0.5 + (0.2 if half else -0.2) * cw
                ly = Hq / 2 - (r + 0.5) * ch + (q[1] - 0.5) * ch * 0.5
                tab.append((lx, ly, tuple(float(x) for x in rgb), q))
    _SH['tab'] = (tab, Wq, Hq)
    return _SH['tab']


_PRISMS = ((1.0, 1.0), (1.0, 0.7), (0.8, 1.2), (1.2, 0.8))


def _shatter(M, ts):
    tab, Wq, Hq = _shard_layout()
    out = []
    R = M[:3, :3]
    nrm = R @ np.array([0.0, 0.0, 1.0])
    right = R @ np.array([1.0, 0.0, 0.0])
    up = R @ np.array([0.0, 1.0, 0.0])
    c0 = M[:3, 3]
    g = 34.0
    kd = 1.6
    e_ = (1 - math.exp(-kd * ts)) / kd          # drag-integrated travel factor
    fade = _clamp((3.2 - ts) / 1.0)
    # the intact bar for the first frames, flashing out
    if ts < 0.08:
        tex = _sky_tex(100, 1.0, True, 0.0, None, 1.0)
        out.append({'kind': 'quad', 'size': (Wq, Hq), 'img': tex, 'tex_key': ('bar99_sky_flash',), 'm': M,
                    'unlit': True, 'emit': 1.0, 'cast': False, 'alpha': 1.0 - ts / 0.08})
    # flash + shock ring
    if ts < 0.6:
        f = math.sin(math.pi * _clamp(ts / 0.6)) ** 0.5 * (1 - ts / 0.6)
        f2 = _clamp(1.0 - ts / 0.3)
        out.append(_add_bb(_pt(M, (0, 0, 3)), 80.0 + 40 * ts, 'glow', (255, 250, 220), 0.9 * f * f2 + 0.25 * f))
        out.append(_add_bb(_pt(M, (0, 0, 3)), 36.0, 'glow', (255, 255, 255), min(1.0, 1.6 * f) * f2))
    if ts < 0.9:
        u = ts / 0.9
        rr = 12.0 + 110.0 * (1 - (1 - u) ** 2.2)
        out.append(_add_quad(M @ trans(0, 0, 1.0), (rr, rr), 'ring', (255, 240, 170), 0.9 * (1 - u) ** 1.2))
        if ts > 0.06:
            u2 = (ts - 0.06) / 0.84
            r2 = 8.0 + 70.0 * (1 - (1 - u2) ** 2.2)
            out.append(_add_quad(M @ trans(0, 0, 1.2), (r2, r2), 'ring', (190, 255, 180), 0.7 * (1 - u2)))
    # golden rays from the centre
    ra = (math.sin(math.pi * _clamp(ts / 0.2)) if ts < 0.2 else 1.0) * _clamp((2.6 - ts) / 1.6)
    if ra > 0.01:
        Lr = 60.0 + 90.0 * _out3(ts / 0.5)
        out += _rays(M, ts, (255, 214, 110), 14, Lr, 0.55 * ra, rot_speed=12.0, seed=11, width=7.0)
        out.append(_add_bb(_pt(M, (0, 0, 1)), 70.0, 'glow', (255, 200, 90), 0.5 * ra))
    if fade <= 0:
        return out
    # shards
    for i, (lx, ly, rgb, q) in enumerate(tab):
        d2 = math.hypot(lx, ly) + 1e-3
        dx, dy = lx / d2, ly / d2
        sp = 26.0 + 46.0 * q[2]
        nv = 10.0 + 30.0 * q[3]                  # toward the street (bar normal)
        v0 = right * (dx * sp + (q[4] - 0.5) * 12) + up * (dy * sp * 0.8 + 10.0 + (q[5] - 0.5) * 12) + nrm * nv
        p = c0 + right * lx + up * ly + v0 * e_
        p = p + np.array([0.0, -0.5 * g * ts * ts * (0.5 + 0.7 * q[6]), 0.0])
        size = 1.3 + 1.9 * q[7]
        ax_ = np.array([q[8] - 0.5, q[9] - 0.5, q[10] - 0.5]) + 1e-3
        ax_ = ax_ / np.linalg.norm(ax_)
        spin = (300.0 + 700.0 * q[11]) * ts * (1.0 if q[12] > 0.5 else -1.0) + 360 * q[13]
        Rm = _axis_rot(ax_, spin)
        Mp = np.eye(4)
        Mp[:3, :3] = R @ Rm
        Mp[:3, 3] = p
        pw, ph = _PRISMS[i % 4]
        glint = max(0.0, math.cos(math.radians(spin * 1.7 + i * 37))) ** 10
        base = np.array(rgb)
        col = base * 0.8 + np.array([235.0, 255.0, 240.0]) * 0.2
        col = col * (1 - glint) + np.array([255.0, 255.0, 255.0]) * glint
        out.append({'kind': 'prism', 'size': (0.25, 1.0, 1.0),
                    'm': Mp @ rot_y(90) @ scale_m(1.0, size * ph, size * pw),
                    'color': tuple(int(x) for x in np.clip(col, 0, 255)), 'emit': 0.85 + 0.15 * glint,
                    'alpha': 0.88 * fade, 'cast': False})
        if i % 3 == 0 and glint > 0.15:
            out.append(_add_bb(tuple(p), size * (1.6 + 2.6 * glint), 'spark', (255, 252, 230),
                               glint * fade, roll=spin * 0.3))
    # glitter motes
    for j in range(120):
        q = np.random.default_rng([5151, j]).random(9)
        a = 2 * math.pi * q[0]
        el = (q[1] - 0.3) * 2.0
        sp = 20.0 + 70.0 * q[2]
        v0 = right * math.cos(a) * sp + up * (math.sin(a) * sp * 0.7 + 8.0) + nrm * (10.0 + 40.0 * q[3])
        p = c0 + v0 * e_ + np.array([0.0, -0.5 * 14.0 * ts * ts, 0.0])
        tw = 0.5 + 0.5 * math.sin(ts * (10 + 14 * q[4]) + q[5] * 6.28)
        al = tw * fade * _clamp(ts / 0.05)
        if al < 0.03:
            out.append(_add_bb(tuple(p), 0.01, 'spark', (255, 240, 170), 0.0))
            continue
        col = (255, 236, 150) if q[6] < 0.6 else (200, 255, 190)
        out.append(_add_bb(tuple(p), 0.8 + 1.4 * q[7], 'spark', col, al, roll=q[8] * 90))
    return out


def _axis_rot(axis, deg):
    a = math.radians(deg)
    x, y, z = axis
    c, s = math.cos(a), math.sin(a)
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                     [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


# ---------------------------------------------------------------------  crowd + cameras
SKY['crowd'] = [(-4.6, 0.0, 5.6), (-1.4, 0.0, 6.4), (1.8, 0.0, 5.4), (4.8, 0.0, 6.6), (-3.0, 0.0, 9.6),
                (3.2, 0.0, 10.0)]
SKY['crowd_yaw'] = [170.0, 178.0, 186.0, 192.0, 174.0, 188.0]

_CAM_POS = (2.0, 2.6, 22.5)
CAMS = {
    'crowd': {'pos': _CAM_POS, 'target': (0.6, 5.6, 0.0), 'fov': 56},
    'sky': {'pos': _CAM_POS, 'target': (0.4, 55.6, -42.0), 'fov': 56},
    'sky_wide': {'pos': (0.0, 15.0, 28.0), 'target': (0.0, 38.0, -40.0), 'fov': 66},
    'crowd_front': {'pos': (0.0, 1.4, -7.0), 'target': (0.0, 5.6, 8.0), 'fov': 50},
}
