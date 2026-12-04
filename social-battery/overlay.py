"""overlay.py - 2D captions, cards and comic FX drawn with PIL on top of a rendered RGB frame.

CONTRACT (all layout numbers are in the 1080x1920 reference space; any image size is scaled by
k = img.width / 1080, so 540x960 previews work unchanged)

    img = draw_caption(img, text, age=None)          # -> PIL RGB image
        text: the narrator's words; *word* (asterisks) = yellow (#FFE23A), asterisks not printed.
        Block centred at y=590 (x centre 520), ink + stroke kept inside y 480..700 and x 90..950,
        max 2 lines, auto-shrinks from 92 px. age = seconds since this chunk appeared:
        age < 0.10 -> snappy pop 0.86 -> ~1.035 -> 1.0; None (default) or >= 0.10 -> static.

    img = draw_overlays(img, overlays, g=0.0)        # -> PIL RGB image, overlays drawn in list order
        every overlay dict has 'kind' and 't' (seconds since it appeared; drives its own animation).
        Optional on every overlay: 'alpha' (0..1 global opacity, default 1),
                                   'clip_band' (default True: nothing local enters y 480..700).
        Draw overlays BEFORE the caption so the caption always sits on top.

        {'kind':'arrow', 'xy':(x,y), 't':t, 'angle':225, 'size':220}
            chunky red arrow whose TIP points at xy. angle = screen direction the arrow points
            (0 = right, 90 = down, 180 = left, 270 = up); 225 = pointing up-left, so the body sits
            below-right of the tip. Pops in over 0.15 s, then bounces along its axis at 3 Hz
            (tip moves between xy and 36 px back from it, i.e. +-18 px around a midpoint).
        {'kind':'label', 'xy':(520,1000), 't':t, 'title':'MYTHIC CLOUD VAULT',
         'value':'$10,000,000,000', 'width':820}
            game-style loot tag centred at xy (width <= 860). Pops in (0.3 s), shine sweep every 2.4 s,
            corner twinkles. If it would touch the caption band it is pushed out of it.
        {'kind':'endcard', 't':t, 'lines':['DID YOU SPOT HIM','ALL 3 TIMES?'], 'y':1260}
            y = centre of the text block; eyes + toothbrush icon row sits under the text.
            Digits are yellow; *asterisks* mark yellow words instead if present. Stays inside
            x 60..950, y 1090..1560 for y in about 1230..1290. Settles fully after ~1.6 s.
        {'kind':'fx', 'name':NAME, 'xy':(x,y), 't':t, 'size':s, ...}
            'stars'      burst of 5-7 spinning yellow stars, 0.5 s.  size=120.  orbit=True -> 3 stars
                         circling xy forever (dizzy halo; xy = point above the head).
            'pop'        white burst wedges, 0.35 s.  size=110
            'snap'       sharp jagged white snap lines from a break point, 0.3 s.  size=90
            'sparkle'    looping 4-point twinkles (3 of them, staggered) within size.  size=60, n=3
            'dust'       grey-brown puffs spreading from a landing point (xy = ground), 0.6 s.  size=140
            'lift'       GOLD streaks + motes rising, loops. xy = feet (bottom centre), w=260 (width),
                         h=1.4*w (height above xy), strength=1.0 (0..1). Streaks avoid the middle
                         third above the feet so the body stays clean.
            'gravity'    BLUE-WHITE streaks falling, loops. same keys as lift.
            'speed'      full-screen speed lines, dir='up'|'down'|'radial', strength=1.0;
                         edges only, centre clear. radial: centre xy (default (520,1000)).
            'flash'      full-screen flash, color='white'|'gold'|(r,g,b), alpha=0.85 peak at t=0, gone at 0.18 s.
            'shock'      expanding ring, 0.4 s.  size=160 (final radius), flat=1.0 (y squash, 0.35 = ground ring)
            'sweatdrops' 2-3 blue drops flying off xy, 0.55 s.  size=80, n=3, loop=False (loop -> every 0.7 s)
            'vignette_gold' soft gold edge glow, strength=1.0, gently pulsing; full-screen.
        Unknown kinds/names are ignored. Every effect is a pure function of its dict (deterministic).
"""
import math
import os
import zlib

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

try:
    from scipy import ndimage as _ndi
except Exception:          # pragma: no cover
    _ndi = None

REF_W, REF_H = 1080, 1920
CAP_Y0, CAP_Y1, CAP_CY = 480, 700, 590
CAP_X0, CAP_X1 = 90, 950
CAP_CX = (CAP_X0 + CAP_X1) / 2.0            # 520
CAP_FS = 92
CAP_STROKE = 0.13

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
INK = (12, 8, 20)
YELLOW = (255, 226, 58)
GOLD = (255, 200, 58)
RED = (240, 53, 63)
BLUEWHITE = (191, 230, 255)

_G = '/usr/share/fonts/truetype/google-fonts/'
_FONT_CANDIDATES = [
    (_G + 'ofl/montserrat/Montserrat[wght].ttf', True),       # variable: weight 800 / 900
    (_G + 'Poppins-Bold.ttf', False),
    ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', False),
]
_FONTS = {}
FONT_USED = None


def _font(px, weight=800):
    global FONT_USED
    px = max(6, int(round(px)))
    key = (px, weight)
    f = _FONTS.get(key)
    if f is None:
        for path, var in _FONT_CANDIDATES:
            if not os.path.exists(path):
                continue
            try:
                f = ImageFont.truetype(path, px)
                if var:
                    f.set_variation_by_axes([weight])
                FONT_USED = os.path.basename(path) + (' wght %d' % weight if var else '')
                break
            except Exception:
                f = None
        if f is None:
            f = ImageFont.load_default(px)
        _FONTS[key] = f
    return f


# ----------------------------------------------------------------- small helpers
def _clamp(v, a=0.0, b=1.0):
    return a if v < a else (b if v > b else v)


def _back(u, s=1.70158):
    """ease-out-back: 0 -> overshoot -> 1."""
    u = _clamp(u) - 1.0
    return 1.0 + u * u * ((s + 1.0) * u + s)


def _out3(u):
    u = _clamp(u)
    return 1.0 - (1.0 - u) ** 3


def _seed(*parts):
    return zlib.crc32(repr(parts).encode())


def _rng(*parts):
    return np.random.default_rng(_seed(*parts))


_CACHE = {}


def _cache_get(key, fn):
    v = _CACHE.get(key)
    if v is None:
        if len(_CACHE) > 600:
            _CACHE.clear()
        v = fn()
        _CACHE[key] = v
    return v


def _star_pts(cx, cy, R, r, n=5, rot=0.0):
    pts = []
    for i in range(2 * n):
        a = rot - math.pi / 2 + i * math.pi / n
        rr = R if i % 2 == 0 else r
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def _twinkle_pts(cx, cy, L, w, rot=0.0):
    pts = []
    for i in range(8):
        a = rot - math.pi / 2 + i * math.pi / 4
        rr = L if i % 2 == 0 else w
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def _vgrad(size, stops, y0=None, y1=None):
    """RGB image with a vertical gradient. stops = [(pos 0..1, (r,g,b)), ...] mapped onto rows y0..y1."""
    w, h = size
    y0 = 0 if y0 is None else y0
    y1 = h if y1 is None else y1
    ys = (np.arange(h, dtype=np.float32) - y0) / max(1e-3, (y1 - y0))
    ys = np.clip(ys, 0, 1)
    pos = np.array([s[0] for s in stops], np.float32)
    cols = np.array([s[1] for s in stops], np.float32)
    row = np.stack([np.interp(ys, pos, cols[:, c]) for c in range(3)], axis=1)
    arr = np.repeat(row[:, None, :], w, axis=1).astype(np.uint8)
    return Image.fromarray(arr, 'RGB')


def _band_rows(k):
    return int(math.floor(CAP_Y0 * k)), int(math.ceil(CAP_Y1 * k))


def _blit(img, patch, ox, oy, clip=True, alpha=1.0):
    """Alpha-blend an RGBA patch onto RGB img at output pixel (ox, oy), with caption-band clipping."""
    ox, oy = int(round(ox)), int(round(oy))
    if patch.width <= 0 or patch.height <= 0:
        return img
    if ox >= img.width or oy >= img.height or ox + patch.width <= 0 or oy + patch.height <= 0:
        return img
    k = img.width / float(REF_W)
    need_band = False
    if clip:
        b0, b1 = _band_rows(k)
        fe = max(2, int(10 * k))
        need_band = oy < b1 + fe and oy + patch.height > b0 - fe
    if need_band or alpha < 0.999:
        a = np.asarray(patch.getchannel('A'), dtype=np.float32)
        if alpha < 0.999:
            a = a * max(0.0, alpha)
        if need_band:
            rows = np.arange(patch.height, dtype=np.float32) + oy
            d = np.maximum(b0 - rows, rows - b1)            # >0 outside the band
            m = np.clip(d / fe, 0, 1)
            a = a * m[:, None]
        patch = patch.copy()
        patch.putalpha(Image.fromarray(a.astype(np.uint8), 'L'))
    img.paste(patch, (ox, oy), patch)
    return img


class _Canvas:
    """Supersampled RGBA drawing surface over a reference-space box."""

    def __init__(self, k, x0, y0, x1, y1, ss=2):
        self.k, self.ss = k, ss
        self.ox = int(math.floor(x0 * k))
        self.oy = int(math.floor(y0 * k))
        w = max(1, int(math.ceil(x1 * k)) - self.ox)
        h = max(1, int(math.ceil(y1 * k)) - self.oy)
        self.img = Image.new('RGBA', (w * ss, h * ss), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def p(self, x, y):
        return ((x * self.k - self.ox) * self.ss, (y * self.k - self.oy) * self.ss)

    def s(self, v):
        return v * self.k * self.ss

    def result(self):
        return self.img.reduce(self.ss) if self.ss > 1 else self.img


# ----------------------------------------------------------------- text engine
def _parse_words(text, auto_digits=False):
    """'every *lie* makes' -> [[('every',F)], [('lie',T)], [('makes',F)]] (segments per word)."""
    has_mark = '*' in text
    words, cur, seg, yel = [], [], '', False
    for ch in text:
        if ch == '*':
            if seg:
                cur.append((seg, yel))
                seg = ''
            yel = not yel
        elif ch.isspace():
            if seg:
                cur.append((seg, yel))
                seg = ''
            if cur:
                words.append(cur)
                cur = []
        else:
            if auto_digits and not has_mark:
                isd = ch.isdigit()
                if seg and (seg[-1].isdigit() != isd):
                    cur.append((seg, yel))
                    seg = ''
                yel = isd
            seg += ch
    if seg:
        cur.append((seg, yel))
    if cur:
        words.append(cur)
    return words


def _word_w(word, f):
    return sum(f.getlength(s) for s, _ in word)


def _line_w(line, f):
    if not line:
        return 0.0
    return sum(_word_w(w, f) for w in line) + f.getlength(' ') * (len(line) - 1)


def _line_text(line):
    return ' '.join(''.join(s for s, _ in w) for w in line)


def _metrics(f):
    def calc():
        cap = -f.getbbox('H', anchor='ls')[1]
        return cap
    return _cache_get(('cap', id(f)), calc)


def _render_block(lines, f, sw, pitch, thin=0.38):
    """Render masks for a centred multi-line block. Returns dict with L masks 'fw' (white/normal fill),
    'fy' (highlight fill), 'ol' (outline incl. fill), canvas size, the block anchor (centre between the
    cap-top of the first line and the baseline of the last) and per-line baseline/ink info."""
    fs = f.size
    cap = _metrics(f)
    widths = [_line_w(l, f) for l in lines]
    W = max(widths) if widths else 1
    n = len(lines)
    inks = [f.getbbox(_line_text(l) or ' ', anchor='ls') for l in lines]
    asc = max(cap, -inks[0][1])
    desc = max(0, inks[-1][3])
    pad = int(math.ceil(sw + 0.12 * fs)) + 3
    cw = int(math.ceil(W + 2 * pad + 2 * sw))
    ch = int(math.ceil(asc + pitch * (n - 1) + desc + 2 * pad))
    base0 = pad + asc
    fw = Image.new('L', (cw, ch), 0)
    fy = Image.new('L', (cw, ch), 0)
    so = Image.new('L', (cw, ch), 0)
    st = Image.new('L', (cw, ch), 0)
    dw, dy_, ds, dt = (ImageDraw.Draw(m) for m in (fw, fy, so, st))
    tsw = max(1, int(round(sw * thin)))
    sp = f.getlength(' ')
    for i, l in enumerate(lines):
        x = (cw - widths[i]) / 2.0
        y = base0 + i * pitch
        for w in l:
            for s, hi in w:
                (dy_ if hi else dw).text((x, y), s, font=f, fill=255, anchor='ls')
                ds.text((x, y), s, font=f, fill=255, anchor='ls', stroke_width=sw, stroke_fill=255)
                dt.text((x, y), s, font=f, fill=255, anchor='ls', stroke_width=tsw, stroke_fill=255)
                x += f.getlength(s)
            x += sp
    # keep letter counters open: inside enclosed holes of the glyphs use the thin stroke
    G = np.maximum(np.asarray(fw), np.asarray(fy)) > 110
    S = np.asarray(so)
    if _ndi is not None:
        holes = _ndi.binary_fill_holes(G) & ~G
        O = np.where(holes, np.asarray(st), S)
    else:
        O = S
    ol = Image.fromarray(O.astype(np.uint8), 'L')
    anchor = (cw / 2.0, base0 - cap + (cap + pitch * (n - 1)) / 2.0)
    return {'fw': fw, 'fy': fy, 'ol': ol, 'size': (cw, ch), 'anchor': anchor, 'base0': base0,
            'cap': cap, 'pitch': pitch, 'fs': fs, 'sw': sw}


def _compose_text(m, fill=WHITE, hi=YELLOW, outline=INK, shadow=(0.06, 0.045, 0.6), fill_grad=None,
                  hi_grad=None):
    cw, ch = m['size']
    fs = m['fs']
    out = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    if shadow:
        dy = int(round(shadow[0] * fs))
        sh = Image.new('L', (cw, ch), 0)
        sh.paste(m['ol'], (0, dy))
        sh = sh.filter(ImageFilter.GaussianBlur(max(1.0, shadow[1] * fs)))
        sh = sh.point(lambda v: int(v * shadow[2]))
        out.paste((0, 0, 0, 255), (0, 0), sh)
        # tight dark halo for readability over white clouds
        halo = m['ol'].filter(ImageFilter.GaussianBlur(max(1.0, 0.03 * fs))).point(lambda v: int(v * 0.5))
        out.paste((0, 0, 0, 255), (0, 0), halo)
    out.paste(outline + (255,), (0, 0), m['ol'])
    top = m['base0'] - m['cap']
    if fill_grad is not None:
        g = _vgrad((cw, ch), fill_grad, top, m['base0'] + m['pitch'] * 0)
        out.paste(g, (0, 0), m['fw'])
    else:
        out.paste(fill + (255,), (0, 0), m['fw'])
    if hi_grad is not None:
        g = _vgrad((cw, ch), hi_grad, top, m['base0'])
        out.paste(g, (0, 0), m['fy'])
    else:
        out.paste(hi + (255,), (0, 0), m['fy'])
    return out


# ----------------------------------------------------------------- captions
def _cap_layout(text, k):
    """Choose font size (reference px) and line split so the block fits the caption band."""
    def calc():
        words = _parse_words(text)
        if not words:
            return None
        cands = []
        for size in range(CAP_FS, 39, -2):
            f = _font(size * k)
            sw = max(1, int(round(CAP_STROKE * f.size)))
            maxw = (CAP_X1 - CAP_X0) * k - 2 * sw
            opts = []
            if _line_w(words, f) <= maxw:
                opts.append([words])
            if len(words) > 1:
                best = None
                for i in range(1, len(words)):
                    a, b = words[:i], words[i:]
                    wa, wb = _line_w(a, f), _line_w(b, f)
                    if max(wa, wb) <= maxw:
                        score = max(wa, wb) + 0.25 * abs(wa - wb)
                        if best is None or score < best[0]:
                            best = (score, [a, b])
                if best:
                    opts.append(best[1])
            for lines in opts:
                pitch = 1.04 * f.size
                cap = _metrics(f)
                n = len(lines)
                inks = [f.getbbox(_line_text(l), anchor='ls') for l in lines]
                asc = max(cap, -inks[0][1])
                desc = max(0, inks[-1][3])
                half = (cap + pitch * (n - 1)) / 2.0
                top = CAP_CY * k - half - (asc - cap) - sw
                bot = CAP_CY * k + half + desc + sw
                if top >= CAP_Y0 * k - 0.5 and bot <= CAP_Y1 * k + 0.5:
                    return size, lines
        f = _font(40 * k)
        return 40, [words]
    return _cache_get(('caplay', text, round(k, 4)), calc)


def _cap_sprite(text, k, scale):
    def calc():
        lay = _cap_layout(text, k)
        if lay is None:
            return None
        size, lines = lay
        f = _font(size * k * scale)
        sw = max(1, int(round(CAP_STROKE * f.size)))
        m = _render_block(lines, f, sw, 1.04 * f.size)
        spr = _compose_text(m)
        return spr, m['anchor']
    return _cache_get(('cap', text, round(k, 4), round(scale, 3)), calc)


def caption_scale(age):
    if age is None or age >= 0.10:
        return 1.0
    if age <= 0:
        return 0.86
    return 0.86 + 0.14 * _back(age / 0.10, 3.0)


def draw_caption(img, text, age=None):
    """Draw a caption chunk (see module doc). Modifies img in place when it is RGB, and returns it."""
    if not text or not text.strip():
        return img
    if img.mode != 'RGB':
        img = img.convert('RGB')
    k = img.width / float(REF_W)
    s = round(caption_scale(age), 3)
    r = _cap_sprite(text, k, s)
    if r is None:
        return img
    spr, (ax, ay) = r
    _blit(img, spr, CAP_CX * k - ax, CAP_CY * k - ay, clip=False)
    return img


# ----------------------------------------------------------------- arrow
def _arrow_sprite(size, angle, k, scale):
    """RGBA sprite + tip position inside it."""
    def calc():
        SS = 3
        L = size * k * scale * SS
        if L < 3:
            return None
        a, b, hl = 0.17 * L, 0.40 * L, 0.46 * L
        ow = 0.065 * L                      # white outline
        dk = max(1.5, 0.018 * L)            # thin dark edge
        R = int(math.ceil(L + ow + dk + 4))
        c = R
        cv = Image.new('RGBA', (2 * R, 2 * R), (0, 0, 0, 0))
        d = ImageDraw.Draw(cv)
        tip = (c, c)
        x0 = c - L
        pts = [(x0, c - a), (c - hl, c - a), (c - hl, c - b), tip, (c - hl, c + b), (c - hl, c + a), (x0, c + a)]
        # dark edge + white outline (round joins via thick closed line)
        for col, wdt in ((INK + (255,), 2 * (ow + dk)), (WHITE + (255,), 2 * ow)):
            d.polygon(pts, fill=col)
            d.line(pts + [pts[0], pts[1]], fill=col, width=int(wdt), joint='curve')
            r_ = wdt / 2
            for p in pts:
                d.ellipse([p[0] - r_, p[1] - r_, p[0] + r_, p[1] + r_], fill=col)
        # red body with vertical gradient (light top, deep bottom)
        mask = Image.new('L', cv.size, 0)
        ImageDraw.Draw(mask).polygon(pts, fill=255)
        grad = _vgrad(cv.size, [(0, (255, 110, 112)), (0.45, RED), (1, (176, 22, 40))], c - b, c + b)
        cv.paste(grad, (0, 0), mask)
        # glossy highlight strip on the upper half of shaft + head
        hp = [(x0 + 0.06 * L, c - a + 0.05 * L), (c - hl + 0.02 * L, c - a + 0.05 * L),
              (c - hl + 0.02 * L, c - b + 0.11 * L), (c - 0.16 * L, c - 0.06 * L),
              (c - hl + 0.02 * L, c - a + 0.12 * L), (x0 + 0.06 * L, c - a + 0.12 * L)]
        hm = Image.new('L', cv.size, 0)
        ImageDraw.Draw(hm).polygon(hp, fill=110)
        hm = hm.filter(ImageFilter.GaussianBlur(0.01 * L))
        cv.paste((255, 255, 255, 255), (0, 0), ImageChops.multiply(hm, mask))
        cv = cv.rotate(-angle, resample=Image.BICUBIC, center=tip)
        cv = cv.reduce(SS)
        # screen-space soft drop shadow
        pad = int(0.08 * size * k * scale) + 4
        out = Image.new('RGBA', (cv.width + 2 * pad, cv.height + 2 * pad), (0, 0, 0, 0))
        sa = Image.new('L', out.size, 0)
        sa.paste(cv.getchannel('A'), (pad + int(0.03 * size * k * scale), pad + int(0.05 * size * k * scale)))
        sa = sa.filter(ImageFilter.GaussianBlur(max(1, 0.025 * size * k * scale))).point(lambda v: int(v * 0.5))
        out.paste((10, 6, 24, 255), (0, 0), sa)
        out.alpha_composite(cv, (pad, pad))
        return out, (pad + R / SS, pad + R / SS)
    return _cache_get(('arrow', size, round(angle, 1), round(k, 4), round(scale, 3)), calc)


def _draw_arrow(img, o, k):
    t = float(o.get('t', 0.0))
    if t < 0:
        return img
    x, y = o.get('xy', (540, 960))
    ang = float(o.get('angle', 225))
    size = float(o.get('size', 220))
    sc = round(_back(t / 0.15, 2.0), 3) if t < 0.15 else 1.0
    if sc <= 0.02:
        return img
    ph = 2 * math.pi * 3.0 * max(0.0, t - 0.15)
    back = 18.0 * (1 - math.cos(ph))                      # 0..36 px back from the target
    dx, dy = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    tx, ty = x - dx * (back + 4), y - dy * (back + 4)
    r = _arrow_sprite(size, ang, k, 1.0)          # rendered once; the pop just rescales it
    if r is None:
        return img
    spr, (px, py) = r
    if abs(sc - 1.0) > 1e-3:
        spr, (px, py) = _cache_get(('arrowsc', size, round(ang, 1), round(k, 4), sc),
                                   lambda: _transform(spr, (px, py), sc, 0.0))
    return _blit(img, spr, tx * k - px, ty * k - py, o.get('clip_band', True), o.get('alpha', 1.0))


# ----------------------------------------------------------------- twinkle sprite (shared)
def _twinkle(R, color=(255, 250, 215), edge=(255, 190, 40)):
    """small 4-point star with a soft glow; R = output px radius. Returns (sprite, centre)."""
    R = max(2, int(round(R)))

    def calc():
        SS = 3
        r = R * SS
        n = int(2 * r * 1.6) + 4
        cv = Image.new('RGBA', (n, n), (0, 0, 0, 0))
        c = n / 2.0
        glow = Image.new('L', (n, n), 0)
        ImageDraw.Draw(glow).ellipse([c - 0.55 * r, c - 0.55 * r, c + 0.55 * r, c + 0.55 * r], fill=150)
        glow = glow.filter(ImageFilter.GaussianBlur(0.3 * r))
        cv.paste(edge + (255,), (0, 0), glow)
        d = ImageDraw.Draw(cv)
        d.polygon(_twinkle_pts(c, c, r * 1.08, r * 0.26), fill=edge + (255,))
        d.polygon(_twinkle_pts(c, c, r, r * 0.17), fill=color + (255,))
        d.ellipse([c - 0.16 * r, c - 0.16 * r, c + 0.16 * r, c + 0.16 * r], fill=(255, 255, 255, 255))
        cv = cv.reduce(SS)
        return cv, (cv.width / 2.0, cv.height / 2.0)
    return _cache_get(('twk', R, color, edge), calc)


def _paste_twinkle(base, cx, cy, R, color=(255, 250, 215), edge=(255, 190, 40)):
    if R < 1.5:
        return
    spr, (ox, oy) = _twinkle(R, color, edge)
    x, y = int(round(cx - ox)), int(round(cy - oy))
    if x >= 0 and y >= 0 and x + spr.width <= base.width and y + spr.height <= base.height:
        base.alpha_composite(spr, (x, y))
    else:
        _alpha_paste(base, spr, x, y)


def _alpha_paste(base, spr, x, y):
    x, y = int(round(x)), int(round(y))
    layer = Image.new('RGBA', base.size, (0, 0, 0, 0))
    layer.paste(spr, (x, y))
    base.alpha_composite(layer)


# ----------------------------------------------------------------- label (loot tag)
def _label_base(title, value, width, k):
    def calc():
        SS = 2
        s = k * SS
        W = min(860.0, float(width))
        H = 300.0
        gem = 44.0                                     # gem radius (ref px), sits on the top rim
        mx, my_top, my_bot = 40.0, gem + 8, 46.0       # margins around the panel for shadow/sparkles/gem
        cw, ch = int((W + 2 * mx) * s), int((H + my_top + my_bot) * s)
        cv = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
        px0, py0 = mx * s, my_top * s
        px1, py1 = px0 + W * s, py0 + H * s
        rad = 46 * s
        # drop shadow
        sh = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(sh).rounded_rectangle([px0 + 4 * s, py0 + 16 * s, px1 + 4 * s, py1 + 16 * s], rad, fill=150)
        sh = sh.filter(ImageFilter.GaussianBlur(12 * s))
        cv.paste((8, 4, 30, 255), (0, 0), sh)
        # outer dark edge
        d = ImageDraw.Draw(cv)
        d.rounded_rectangle([px0 - 4 * s, py0 - 4 * s, px1 + 4 * s, py1 + 4 * s], rad + 4 * s, fill=(40, 16, 6, 255))
        # gold rim with gradient
        rim = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(rim).rounded_rectangle([px0, py0, px1, py1], rad, fill=255)
        cv.paste(_vgrad((cw, ch), [(0, (255, 246, 180)), (0.35, (255, 205, 70)), (0.7, (230, 150, 30)),
                                    (1, (160, 90, 16))], py0, py1), (0, 0), rim)
        # inner bevel line
        ri = 13 * s
        d.rounded_rectangle([px0 + ri - 3 * s, py0 + ri - 3 * s, px1 - ri + 3 * s, py1 - ri + 3 * s],
                            rad - ri + 3 * s, fill=(90, 46, 8, 255))
        # inner panel: purple -> deep blue gradient
        inner = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(inner).rounded_rectangle([px0 + ri, py0 + ri, px1 - ri, py1 - ri], rad - ri, fill=255)
        cv.paste(_vgrad((cw, ch), [(0, (112, 52, 190)), (0.45, (62, 28, 132)), (1, (22, 26, 92))],
                        py0 + ri, py1 - ri), (0, 0), inner)
        # soft radial light at the top centre of the panel
        gl = Image.new('L', (cw, ch), 0)
        gcx, gcy = (px0 + px1) / 2, py0 + 0.32 * H * s
        ImageDraw.Draw(gl).ellipse([gcx - 0.36 * W * s, gcy - 0.22 * H * s, gcx + 0.36 * W * s, gcy + 0.22 * H * s],
                                   fill=110)
        gl = ImageChops.multiply(gl.filter(ImageFilter.GaussianBlur(40 * s)), inner)
        cv.paste((190, 130, 255, 255), (0, 0), gl)
        # faint diagonal rays in the panel (rarity feel)
        rays = Image.new('L', (cw, ch), 0)
        rd = ImageDraw.Draw(rays)
        for i in range(-6, 14):
            x = px0 + i * 70 * s
            rd.polygon([(x, py1), (x + 26 * s, py1), (x + 26 * s + 0.6 * H * s, py0), (x + 0.6 * H * s, py0)], fill=18)
        cv.paste((255, 255, 255, 255), (0, 0), ImageChops.multiply(rays, inner))
        # top inner highlight line
        d.rounded_rectangle([px0 + ri + 10 * s, py0 + ri + 5 * s, px1 - ri - 10 * s, py0 + ri + 9 * s], 3 * s,
                            fill=(255, 255, 255, 60))
        # title (gold caps)
        tf_size = 48
        tf = _font(tf_size * s, 900)
        tw_max = (W - 2 * 70) * s
        while tf.getlength(title) > tw_max and tf_size > 20:
            tf_size -= 2
            tf = _font(tf_size * s, 900)
        tsw = max(1, int(round(0.13 * tf.size)))
        tm = _render_block([[[(title, False)]]], tf, tsw, tf.size)
        tspr = _compose_text(tm, outline=(36, 12, 50), shadow=(0.05, 0.04, 0.5),
                             fill_grad=[(0, (255, 248, 190)), (0.5, (255, 214, 80)), (1, (240, 160, 30))])
        tcy = py0 + 98 * s
        cv.alpha_composite(tspr, (int(round((px0 + px1) / 2 - tm['anchor'][0])), int(round(tcy - tm['anchor'][1]))))
        # divider: thin gold line with small diamonds
        dy0 = py0 + 140 * s
        dx0, dx1 = px0 + 120 * s, px1 - 120 * s
        d.line([(dx0, dy0), (dx1, dy0)], fill=(255, 205, 80, 150), width=int(3 * s))
        for xx in (dx0, dx1, (dx0 + dx1) / 2):
            r_ = 7 * s
            d.polygon([(xx, dy0 - r_), (xx + r_, dy0), (xx, dy0 + r_), (xx - r_, dy0)], fill=(255, 220, 110, 255))
        # value (big green-gold)
        vf_size = 104
        vf = _font(vf_size * s, 900)
        vw_max = (W - 2 * 52) * s
        while vf.getlength(value) > vw_max and vf_size > 24:
            vf_size -= 2
            vf = _font(vf_size * s, 900)
        vsw = max(1, int(round(0.14 * vf.size)))
        vm = _render_block([[[(value, False)]]], vf, vsw, vf.size)
        vspr = _compose_text(vm, outline=(10, 26, 20), shadow=(0.07, 0.05, 0.7),
                             fill_grad=[(0, (255, 255, 200)), (0.3, (236, 255, 110)), (0.62, (150, 238, 70)),
                                        (1, (40, 186, 74))])
        vcy = py0 + 214 * s
        cv.alpha_composite(vspr, (int(round((px0 + px1) / 2 - vm['anchor'][0])), int(round(vcy - vm['anchor'][1]))))
        # rarity gem on the top rim: gold-rimmed faceted gem with a white star
        gx, gy, gr = (px0 + px1) / 2, py0, gem * s
        hexa = [(gx + gr * math.cos(math.radians(a)), gy + gr * math.sin(math.radians(a))) for a in range(-90, 270, 60)]
        d.polygon([(gx + (p[0] - gx) * 1.12, gy + (p[1] - gy) * 1.12) for p in hexa], fill=(40, 16, 6, 255))
        d.polygon(hexa, fill=(255, 210, 80, 255))
        inn = [(gx + (p[0] - gx) * 0.78, gy + (p[1] - gy) * 0.78) for p in hexa]
        facet_cols = [(255, 120, 230), (220, 70, 210), (150, 40, 180), (120, 30, 160), (170, 50, 200), (240, 100, 235)]
        for i in range(6):
            d.polygon([(gx, gy), inn[i], inn[(i + 1) % 6]], fill=facet_cols[i] + (255,))
        d.polygon(_star_pts(gx, gy, 0.46 * gr, 0.2 * gr), fill=(255, 255, 255, 255))
        d.polygon([(gx - 0.5 * gr, gy - 0.42 * gr), (gx - 0.2 * gr, gy - 0.62 * gr), (gx - 0.12 * gr, gy - 0.52 * gr),
                   (gx - 0.42 * gr, gy - 0.3 * gr)], fill=(255, 255, 255, 140))
        cv = cv.reduce(SS)
        inner_s = inner.reduce(SS)
        centre = ((mx + W / 2) * k, (my_top + H / 2) * k)
        corners = [((mx + 10) * k, (my_top + 10) * k), ((mx + W - 10) * k, (my_top + 10) * k),
                   ((mx + W - 10) * k, (my_top + H - 10) * k), ((mx + 10) * k, (my_top + H - 10) * k)]
        return cv, inner_s, centre, corners, (W, H, my_top, my_bot)
    return _cache_get(('labelbase', title, value, width, round(k, 4)), calc)


def _shine_band(h, w):
    def calc():
        bw = int(w)
        n = int(bw + h * 0.55) + 2
        m = Image.new('L', (n, h), 0)
        ImageDraw.Draw(m).polygon([(h * 0.55, 0), (h * 0.55 + bw * 0.45, 0), (bw * 0.45, h), (0, h)], fill=120)
        ImageDraw.Draw(m).polygon([(h * 0.55 + bw * 0.6, 0), (h * 0.55 + bw * 0.75, 0), (bw * 0.75, h), (bw * 0.6, h)],
                                  fill=80)
        return m.filter(ImageFilter.GaussianBlur(max(1, bw * 0.06)))
    return _cache_get(('shine', h, int(w)), calc)


def _draw_label(img, o, k):
    t = float(o.get('t', 0.0))
    if t < 0:
        return img
    title = str(o.get('title', 'MYTHIC CLOUD VAULT'))
    value = str(o.get('value', '$10,000,000,000'))
    width = float(o.get('width', 820))
    cx, cy = o.get('xy', (CAP_CX, 1000))
    base, inner, (acx, acy), corners, (W, H, mtop, mbot) = _label_base(title, value, width, k)
    # keep it out of the caption band and inside the safe area
    top, bot = cy - H / 2 - mtop, cy + H / 2 + 10
    if o.get('clip_band', True) and top < CAP_Y1 + 6 and bot > CAP_Y0 - 6:
        if cy >= CAP_CY:
            cy += (CAP_Y1 + 6) - top
        else:
            cy -= bot - (CAP_Y0 - 6)
    cx = min(max(cx, 70 + W / 2), 950 - W / 2) if W < 880 else CAP_CX
    spr = base.copy()
    # shine sweep: first one at 0.35 s, then every 2.4 s
    if t > 0.35:
        u = ((t - 0.35) % 2.4) / 0.75
        if u < 1.0:
            hh = spr.height
            bw = 0.22 * spr.width
            band = _shine_band(hh, bw)
            lay = Image.new('L', spr.size, 0)
            x = int(-band.width + u * (spr.width + band.width))
            lay.paste(band, (x, 0))
            lay = ImageChops.multiply(lay, inner)
            spr.paste((255, 255, 255, 255), (0, 0), lay)
    # corner twinkles (staggered)
    for i, (sx, sy) in enumerate(corners):
        ph = (t * 1.1 + i * 0.27) % 1.0
        R = 22 * k * max(0.0, math.sin(ph * math.pi)) ** 1.5
        if t > 0.2 + 0.08 * i:
            _paste_twinkle(spr, sx, sy, R)
    sc = round(_back(t / 0.30, 1.9), 3) if t < 0.30 else 1.0
    if sc <= 0.03:
        return img
    if abs(sc - 1.0) > 1e-3:
        nw, nh = max(1, int(spr.width * sc)), max(1, int(spr.height * sc))
        spr = spr.resize((nw, nh), Image.BICUBIC)
        acx, acy = acx * sc, acy * sc
    a = o.get('alpha', 1.0) * _clamp(t / 0.06)
    return _blit(img, spr, cx * k - acx, cy * k - acy, o.get('clip_band', True), a)


# ----------------------------------------------------------------- end card
def _endcard_line(text, k, maxw, maxfs, wiggle_key):
    def calc():
        words = _parse_words(text, auto_digits=True)
        fs = maxfs
        while fs > 30:
            f = _font(fs * k, 900)
            sw = max(1, int(round(0.14 * f.size)))
            if _line_w(words, f) + 2 * sw <= maxw * k:
                break
            fs -= 2
        f = _font(fs * k, 900)
        sw = max(1, int(round(0.14 * f.size)))
        m = _render_block([words], f, sw, f.size)
        spr = _compose_text(m, shadow=(0.07, 0.05, 0.65))
        return spr, m['anchor'], fs
    return _cache_get(('ecl', text, round(k, 4), maxw, maxfs), calc)


def _endcard_icons(k, look, blink):
    """eyes + toothbrush icon row. look -1..1 pupil direction, blink 0..1."""
    def calc():
        SS = 3
        s = k * SS * 1.2
        Wr, Hr = 500, 220
        cv = Image.new('RGBA', (int(Wr * s), int(Hr * s)), (0, 0, 0, 0))
        d = ImageDraw.Draw(cv)
        ow = 7 * s
        # eyes (left half)
        for ex in (95, 185):
            cx, cy, rx, ry = ex * s, 110 * s, 40 * s, 52 * s
            d.ellipse([cx - rx - ow, cy - ry - ow, cx + rx + ow, cy + ry + ow], fill=INK + (255,))
            ry_open = ry * (1 - 0.85 * blink)
            d.ellipse([cx - rx, cy - ry_open, cx + rx, cy + ry_open], fill=WHITE + (255,))
            if blink < 0.6:
                px = cx + look * 17 * s
                py = cy + 6 * s
                pr = 19 * s
                d.ellipse([px - pr, py - pr * (1 - blink), px + pr, py + pr * (1 - blink)], fill=INK + (255,))
                d.ellipse([px - 0.75 * pr, py - 0.65 * pr, px - 0.2 * pr, py - 0.1 * pr], fill=WHITE + (255,))
        # toothbrush (right half), drawn in local coords then rotated
        tb = Image.new('RGBA', (int(240 * s), int(110 * s)), (0, 0, 0, 0))
        td = ImageDraw.Draw(tb)
        def R(x0, y0, x1, y1, r, col):
            td.rounded_rectangle([x0 * s, y0 * s, x1 * s, y1 * s], r * s, fill=col)
        # outline pass
        R(8, 58, 200, 86, 13, INK + (255,))              # handle
        R(140, 22, 230, 70, 10, INK + (255,))             # bristles
        R(150, 52, 226, 88, 12, INK + (255,))             # head
        # colour pass
        R(15, 64, 194, 80, 8, (58, 143, 224, 255))
        R(30, 66, 120, 70, 2, (160, 215, 255, 255))      # handle highlight stripe
        R(157, 58, 220, 82, 8, (58, 143, 224, 255))
        for i in range(6):                                # bristle tufts
            x = 147 + i * 13.5
            R(x, 28, x + 10, 62, 4, (255, 255, 255, 255))
        # toothpaste blob
        td.ellipse([150 * s, 6 * s, 226 * s, 40 * s], fill=INK + (255,))
        td.ellipse([157 * s, 12 * s, 219 * s, 34 * s], fill=(150, 235, 230, 255))
        td.ellipse([166 * s, 14 * s, 192 * s, 24 * s], fill=(255, 255, 255, 255))
        tb = tb.rotate(22, resample=Image.BICUBIC, expand=True)
        cv.alpha_composite(tb, (int(232 * s), int(110 * s - tb.height / 2)))
        cv = cv.reduce(SS)
        # soft shadow
        pad = int(14 * k) + 2
        out = Image.new('RGBA', (cv.width + 2 * pad, cv.height + 2 * pad), (0, 0, 0, 0))
        sa = Image.new('L', out.size, 0)
        sa.paste(cv.getchannel('A'), (pad, pad + int(8 * k)))
        sa = sa.filter(ImageFilter.GaussianBlur(max(1, 6 * k))).point(lambda v: int(v * 0.55))
        out.paste((0, 0, 0, 255), (0, 0), sa)
        out.alpha_composite(cv, (pad, pad))
        return out, (out.width / 2.0, out.height / 2.0)
    return _cache_get(('ecicons', round(k, 4), round(look, 2), round(blink, 2)), calc)


def _transform(spr, anchor, sc, rot):
    ax, ay = anchor
    if abs(sc - 1) > 1e-3:
        spr = spr.resize((max(1, int(spr.width * sc)), max(1, int(spr.height * sc))), Image.BICUBIC)
        ax, ay = ax * sc, ay * sc
    if abs(rot) > 0.05:
        w0, h0 = spr.size
        spr = spr.rotate(rot, resample=Image.BICUBIC, expand=True)
        # anchor moves with the rotation about the sprite centre
        cx0, cy0 = w0 / 2.0, h0 / 2.0
        dx, dy = ax - cx0, ay - cy0
        a = math.radians(rot)
        rx = dx * math.cos(a) + dy * math.sin(a)
        ry = -dx * math.sin(a) + dy * math.cos(a)
        ax, ay = spr.width / 2.0 + rx, spr.height / 2.0 + ry
    return spr, (ax, ay)


def _draw_endcard(img, o, k):
    t = float(o.get('t', 0.0))
    if t < 0:
        return img
    lines = o.get('lines', ['DID YOU SPOT HIM', 'ALL 3 TIMES?'])
    yc = float(o.get('y', 1260))
    cx = 505.0
    alpha = o.get('alpha', 1.0)
    maxfs = [100, 122, 100, 100]
    sprites = [_endcard_line(str(l), k, 760, maxfs[min(i, 3)], i) for i, l in enumerate(lines)]
    hs = [fs for _, _, fs in sprites]
    caps = [0.70 * h for h in hs]
    gap = 0.40 * max(hs) if hs else 0
    total = sum(caps) + gap * max(0, len(hs) - 1)
    centres, yy = [], yc - total / 2.0
    for c in caps:
        centres.append(yy + c / 2.0)
        yy += c + gap
    for i, (spr, anc, fs) in enumerate(sprites):
        ti = t - 0.09 * i
        if ti <= 0:
            continue
        sc = _back(ti / 0.30, 1.6) if ti < 0.30 else 1.0
        rot = 7.0 * math.exp(-4.0 * ti) * math.sin(2 * math.pi * 3.2 * ti) * (1 if i % 2 == 0 else -1)
        if abs(rot) < 0.06:
            rot = 0.0
        sc = round(sc, 3)
        rot = round(rot, 1)
        s2, (ax, ay) = _cache_get(('ectr', i, str(lines[i]), round(k, 4), sc, rot),
                                  lambda: _transform(spr, anc, sc, rot))
        if sc < 0.03:
            continue
        _blit(img, s2, cx * k - ax, centres[i] * k - ay, False, alpha * _clamp(ti / 0.05))
    # icon row under the text
    ti = t - 0.09 * len(lines) - 0.05
    if ti > 0 and o.get('icons', True):
        sc = round(_back(ti / 0.30, 2.2), 3) if ti < 0.30 else 1.0
        # pupils: look ahead, dart to the toothbrush, back to camera, then settle on the toothbrush
        if ti < 0.5:
            look = 0.0
        elif ti < 0.62:
            look = (ti - 0.5) / 0.12
        elif ti < 1.1:
            look = 1.0
        elif ti < 1.2:
            look = 1.0 - (ti - 1.1) / 0.1 * 1.6
        elif ti < 1.5:
            look = -0.6
        else:
            look = -0.6 + min(1.0, (ti - 1.5) / 0.1) * 1.6
        look = round(look * 10) / 10.0
        blink = 0.0
        if 0.85 < ti < 0.97:
            blink = 1.0 - abs(ti - 0.91) / 0.06
        blink = round(_clamp(blink) * 4) / 4.0
        spr, anc = _endcard_icons(k, look, blink)
        rot = round(5.0 * math.exp(-4.0 * ti) * math.sin(2 * math.pi * 3.0 * ti), 1)
        if abs(rot) < 0.06:
            rot = 0.0
        s2, (ax, ay) = _cache_get(('ecitr', round(k, 4), look, blink, sc, rot),
                                  lambda: _transform(spr, anc, sc, rot))
        last_bottom = centres[-1] + caps[-1] / 2 + 0.2 * hs[-1]
        iy = min(last_bottom + 120, 1552 - 110)
        _blit(img, s2, cx * k - ax, iy * k - ay, False, alpha * _clamp(ti / 0.05))
    return img


# ----------------------------------------------------------------- FX
def _fx_stars(o, k, img):
    t = float(o['t'])
    x, y = o.get('xy', (540, 960))
    size = float(o.get('size', 120))
    if o.get('orbit'):
        R = size
        cv = _Canvas(k, x - R * 1.2, y - R * 0.75, x + R * 1.2, y + R * 0.75, ss=2)
        stars = []
        for i in range(3):
            a = 2 * math.pi * (i / 3.0 + 1.15 * t)
            sx, sy = x + 0.85 * R * math.cos(a), y + 0.30 * R * math.sin(a)
            depth = math.sin(a)                                    # +1 front, -1 back
            rr = R * 0.30 * (0.80 + 0.22 * depth)
            stars.append((depth, sx, sy, rr, 2.2 * a + i))
        for depth, sx, sy, rr, rot in sorted(stars):
            _draw_star(cv, sx, sy, rr, rot, 1.0)
        return _blit(img, cv.result(), cv.ox, cv.oy, o.get('clip_band', True), o.get('alpha', 1.0))
    life = 0.5
    if t < 0 or t > life:
        return img
    u = t / life
    rng = _rng('stars', round(x), round(y))
    n = int(rng.integers(5, 8))
    R = size
    cv = _Canvas(k, x - R * 1.35, y - R * 1.35, x + R * 1.35, y + R * 1.35, ss=2)
    base = rng.uniform(0, 2 * math.pi)
    for i in range(n):
        a = base + 2 * math.pi * i / n + rng.uniform(-0.25, 0.25)
        dist = R * rng.uniform(0.7, 1.05) * _out3(u * 1.4)
        rr = R * rng.uniform(0.24, 0.32) * (min(1.0, t / 0.06) * (1 - u ** 3))
        spin = rng.choice([-1, 1]) * 9.0 * t + i
        _draw_star(cv, x + dist * math.cos(a), y + dist * math.sin(a), rr, spin, 1.0)
    # central flash dot for the first frames
    if t < 0.12:
        rr = R * 0.35 * (1 - t / 0.12)
        p = cv.p(x, y)
        r_ = cv.s(rr)
        cv.d.polygon(_star_pts(p[0], p[1], r_, r_ * 0.45, 8, 0.3), fill=(255, 255, 255, 230))
    return _blit(img, cv.result(), cv.ox, cv.oy, o.get('clip_band', True), o.get('alpha', 1.0))


def _draw_star(cv, x, y, rr, rot, a):
    if rr <= 0.5:
        return
    p = cv.p(x, y)
    r_ = cv.s(rr)
    ow = r_ * 0.22
    cv.d.polygon(_star_pts(p[0], p[1], r_ + ow, (r_ + ow) * 0.5, 5, rot), fill=INK + (255,))
    cv.d.polygon(_star_pts(p[0], p[1], r_, r_ * 0.47, 5, rot), fill=YELLOW + (255,))
    cv.d.polygon(_star_pts(p[0] - r_ * 0.08, p[1] - r_ * 0.1, r_ * 0.45, r_ * 0.2, 5, rot),
                 fill=(255, 250, 200, 255))


def _wedge(cv, x, y, a, r0, r1, half, col):
    ca, sa = math.cos(a), math.sin(a)
    px, py = -sa, ca
    pts = [(x + ca * r0 + px * half, y + sa * r0 + py * half), (x + ca * r1, y + sa * r1),
           (x + ca * r0 - px * half, y + sa * r0 - py * half), (x + ca * (r0 - half * 1.2), y + sa * (r0 - half * 1.2))]
    cv.d.polygon([cv.p(*q) for q in pts], fill=col)


def _fx_pop(o, k, img):
    t = float(o['t'])
    life = 0.35
    if t < 0 or t > life:
        return img
    x, y = o.get('xy', (540, 960))
    R = float(o.get('size', 110))
    u = t / life
    cv = _Canvas(k, x - R * 1.3, y - R * 1.3, x + R * 1.3, y + R * 1.3, ss=2)
    rng = _rng('pop', round(x), round(y))
    n = 12
    grow = _out3(u * 2.2)
    for i in range(n):
        a = 2 * math.pi * i / n + rng.uniform(-0.12, 0.12)
        ln = (0.62 if i % 2 else 0.40) * rng.uniform(0.85, 1.1)
        r0 = R * (0.35 + 0.55 * _out3(u))
        r1 = r0 + R * ln * grow * (1 - u ** 2)
        half = R * 0.10 * (1 - 0.7 * u)
        if r1 - r0 < 1:
            continue
        _wedge(cv, x, y, a, r0 - 2, r1 + 3, half + 2.5, INK + (150,))
        _wedge(cv, x, y, a, r0, r1, half, WHITE + (255,))
    return _blit(img, cv.result(), cv.ox, cv.oy, o.get('clip_band', True), o.get('alpha', 1.0) * (1 - u ** 3))


def _fx_snap(o, k, img):
    t = float(o['t'])
    life = 0.3
    if t < 0 or t > life:
        return img
    x, y = o.get('xy', (540, 960))
    R = float(o.get('size', 90))
    u = t / life
    rng = _rng('snap', round(x), round(y))
    cv = _Canvas(k, x - R * 1.5, y - R * 1.5, x + R * 1.5, y + R * 1.5, ss=2)
    n = 7
    base = rng.uniform(0, 2 * math.pi)
    for i in range(n):
        a = base + 2 * math.pi * i / n + rng.uniform(-0.3, 0.3)
        L = R * rng.uniform(0.6, 1.0)
        r0 = R * (0.15 + 0.6 * _out3(u))
        r1 = r0 + L * min(1.0, t / 0.05) * (1 - u ** 1.5)
        if r1 - r0 < 1:
            continue
        # jagged: kink in the middle
        kink = rng.uniform(-0.35, 0.35)
        rm = (r0 + r1) / 2
        ca, sa = math.cos(a), math.sin(a)
        pm = (x + ca * rm - sa * kink * L * 0.25, y + sa * rm + ca * kink * L * 0.25)
        p0 = (x + ca * r0, y + sa * r0)
        p1 = (x + ca * r1, y + sa * r1)
        w = R * 0.16 * (1 - u * 0.6)
        # tapered two-segment shard: fat at the break end, sharp at the far end
        nx, ny = -sa, ca
        pts = [(p0[0] + nx * w * 0.5, p0[1] + ny * w * 0.5), (pm[0] + nx * w * 0.35, pm[1] + ny * w * 0.35), p1,
               (pm[0] - nx * w * 0.35, pm[1] - ny * w * 0.35), (p0[0] - nx * w * 0.5, p0[1] - ny * w * 0.5)]
        cv.d.polygon([cv.p(*q) for q in pts], fill=WHITE + (255,), outline=INK + (230,),
                     width=max(1, int(cv.s(2.6))))
    if t < 0.08:
        r_ = R * 0.4 * (1 - t / 0.08)
        p = cv.p(x, y)
        cv.d.polygon(_star_pts(p[0], p[1], cv.s(r_), cv.s(r_) * 0.3, 6, 0.2), fill=(255, 255, 255, 255))
    return _blit(img, cv.result(), cv.ox, cv.oy, o.get('clip_band', True), o.get('alpha', 1.0))


def _fx_sparkle(o, k, img):
    t = float(o['t'])
    if t < 0:
        return img
    x, y = o.get('xy', (540, 960))
    R = float(o.get('size', 60))
    n = int(o.get('n', 3))
    rng = _rng('sparkle', round(x), round(y))
    color = o.get('color', (255, 252, 225))
    edge = (255, 196, 60) if not o.get('cool') else (120, 200, 255)
    pad = R * 0.9
    cv_img = Image.new('RGBA', (int((2 * R + 2 * pad) * k) + 2, int((2 * R + 2 * pad) * k) + 2), (0, 0, 0, 0))
    ox, oy = (x - R - pad) * k, (y - R - pad) * k
    for i in range(n):
        if i == 0:
            dx, dy, sz = 0.0, 0.0, 1.0
        else:
            ang = rng.uniform(0, 2 * math.pi)
            dist = rng.uniform(0.45, 1.0) * R
            dx, dy, sz = dist * math.cos(ang), dist * math.sin(ang), rng.uniform(0.45, 0.7)
        period = 0.9
        ph = ((t + i * period / max(1, n)) % period) / period
        s = math.sin(ph * math.pi) ** 2
        rr = R * 0.8 * sz * s * k
        _paste_twinkle(cv_img, (x + dx) * k - ox, (y + dy) * k - oy, rr, color, edge)
    return _blit(img, cv_img, ox, oy, o.get('clip_band', True), o.get('alpha', 1.0))


def _fx_dust(o, k, img):
    t = float(o['t'])
    life = 0.6
    if t < 0 or t > life:
        return img
    x, y = o.get('xy', (540, 1300))
    R = float(o.get('size', 140))
    u = t / life
    rng = _rng('dust', round(x), round(y))
    cv = _Canvas(k, x - R * 1.7, y - R * 1.0, x + R * 1.7, y + R * 0.5, ss=2)
    puffs = []
    n = 8
    for i in range(n):
        side = -1 if i % 2 == 0 else 1
        a = math.radians(rng.uniform(5, 45)) if side > 0 else math.radians(180 - rng.uniform(5, 45))
        dist = R * rng.uniform(0.55, 1.15) * _out3(u * 1.2)
        px = x + math.cos(a) * dist
        py = y - math.sin(a) * dist * 0.55 - R * 0.10 * u
        r0 = R * rng.uniform(0.24, 0.36)
        rr = r0 * (0.55 + 0.9 * _out3(u))
        puffs.append((py, px, rr))
    base_col, hi_col, lo_col = (214, 200, 176), (238, 230, 212), (186, 168, 142)
    for py, px, rr in sorted(puffs):
        p = cv.p(px, py)
        r_ = cv.s(rr)
        cv.d.ellipse([p[0] - r_, p[1] - r_ * 0.9, p[0] + r_, p[1] + r_ * 0.9], fill=lo_col + (255,))
        cv.d.ellipse([p[0] - r_ * 0.95, p[1] - r_ * 0.95, p[0] + r_ * 0.9, p[1] + r_ * 0.7], fill=base_col + (255,))
        cv.d.ellipse([p[0] - r_ * 0.6, p[1] - r_ * 0.75, p[0] + r_ * 0.2, p[1] - r_ * 0.05], fill=hi_col + (255,))
    a = o.get('alpha', 1.0) * 0.9 * (1 - u ** 1.6) * min(1.0, t / 0.04)
    return _blit(img, cv.result().filter(ImageFilter.GaussianBlur(max(0.8, 2.6 * k))), cv.ox, cv.oy, o.get('clip_band', True), a)


def _streak(cv, x, yh, L, wh, up, core, edge, hot):
    """tapered streak: fat rounded head at yh, tail pointing away from the motion."""
    sgn = 1 if up else -1            # tail direction (screen y): up-moving streak has its tail below
    pts = lambda w, l, yo=0: [(x, yh - sgn * w * 0.55 + yo), (x + w / 2, yh + sgn * w * 0.25 + yo),
                              (x, yh + sgn * l + yo), (x - w / 2, yh + sgn * w * 0.25 + yo)]
    cv.d.polygon([cv.p(*q) for q in pts(wh + 4.0, L + 4.0, -sgn * 1.5)], fill=edge)
    cv.d.polygon([cv.p(*q) for q in pts(wh, L)], fill=core)
    cv.d.polygon([cv.p(*q) for q in pts(wh * 0.4, L * 0.55, -sgn * wh * 0.1)], fill=hot)


def _chevron(cv, x, y, s, up, col, edge):
    sg = -1 if up else 1
    pts = [(x - s, y - sg * s * 0.45), (x, y + sg * s * 0.45), (x + s, y - sg * s * 0.45)]
    cv.d.line([cv.p(*q) for q in pts], fill=edge, width=max(1, int(cv.s(s * 0.42 + 4))), joint='curve')
    cv.d.line([cv.p(*q) for q in pts], fill=col, width=max(1, int(cv.s(s * 0.42))), joint='curve')


def _fx_flow(o, k, img, up):
    t = float(o['t'])
    if t < 0:
        return img
    x, y = o.get('xy', (540, 1300))
    w = float(o.get('w', 260))
    h = float(o.get('h', 1.4 * w))
    st = _clamp(float(o.get('strength', 1.0)))
    if st <= 0.01:
        return img
    rng = _rng('lift' if up else 'grav', round(x), round(y), round(w), round(h))
    m = 30
    y_top, y_bot = y - h, y + 0.22 * h
    cv = _Canvas(k, x - w / 2 - m, y_top - m, x + w / 2 + m, y_bot + m, ss=2)
    span = y_bot - y_top
    glow = _Canvas(k, x - w / 2 - m, y_top - m, x + w / 2 + m, y_bot + m, ss=1)
    if up:
        core, edge, hot, gcol = GOLD + (255,), (196, 112, 10, 230), (255, 246, 196, 255), (255, 200, 60, 255)
        speed = 520.0
    else:
        core, edge, hot, gcol = BLUEWHITE + (255,), (40, 110, 210, 235), (255, 255, 255, 255), (130, 200, 255, 255)
        speed = 1100.0
    nlines = int(round(8 + 12 * st))
    for i in range(nlines):
        side = -1 if i % 2 == 0 else 1
        if i % 5 == 4:
            lx = x + rng.uniform(-0.18, 0.18) * w              # under/at the feet (lower zone only)
            low = True
        else:
            lx = x + side * rng.uniform(0.22, 0.5) * w
            low = False
        L = rng.uniform(0.20, 0.38) * h * (1.0 if up else 1.3)
        wh = rng.uniform(14, 24) * (0.65 + 0.35 * st) * (1.0 if up else 0.85)
        ph0 = rng.uniform(0, 1)
        sp = speed * rng.uniform(0.8, 1.25)
        cyc = span + L
        ph = (ph0 + t * sp / cyc) % 1.0
        if up:
            yh = y_bot - ph * cyc
            # head travels from y_bot (tail hidden below) to y_top - L
        else:
            yh = y_top + ph * cyc
        if low:
            lo, hi_ = y - 0.05 * h, y_bot
            if not (lo - L < yh < hi_ + L):
                continue
        env = math.sin(math.pi * ph) ** 0.6
        Lc = L * (0.5 + 0.5 * env)
        whc = wh * (0.45 + 0.55 * env)
        if low:
            Lc *= 0.6
        _streak(cv, lx, yh, Lc, whc, up, core, edge, hot)
        gp = glow.p(lx, yh)
        glow.d.ellipse([gp[0] - glow.s(whc * 1.6), gp[1] - glow.s(whc * 1.6),
                        gp[0] + glow.s(whc * 1.6), gp[1] + glow.s(whc * 1.6)], fill=gcol)
    if up:
        # gold motes drifting up with a sway
        nm = int(round(4 + 7 * st))
        for i in range(nm):
            mx = x + rng.uniform(-0.5, 0.5) * w
            ph = (rng.uniform(0, 1) + t * rng.uniform(0.6, 1.0) * 260.0 / span) % 1.0
            my = y_bot - ph * span
            mx += 10 * math.sin(2 * math.pi * (ph * 2 + i * 0.3))
            if abs(mx - x) < 0.2 * w and my < y - 0.08 * h:
                mx = x + math.copysign(0.24 * w, mx - x if mx != x else 1)
            rr = rng.uniform(6, 12) * math.sin(math.pi * ph) ** 0.5
            p = cv.p(mx, my)
            r_ = cv.s(rr)
            cv.d.polygon([(p[0], p[1] - r_ * 1.5), (p[0] + r_, p[1]), (p[0], p[1] + r_ * 1.5), (p[0] - r_, p[1])],
                         fill=edge)
            r2 = r_ * 0.7
            cv.d.polygon([(p[0], p[1] - r2 * 1.5), (p[0] + r2, p[1]), (p[0], p[1] + r2 * 1.5), (p[0] - r2, p[1])],
                         fill=hot)
    # chevrons beside the feet: '^' rising (lift) or 'v' falling (gravity)
    for side in (-1, 1):
        for j in range(2):
            ph = (t * (1.6 if up else 2.4) + j * 0.5 + (0.25 if side > 0 else 0)) % 1.0
            cy_ = (y + 0.05 * h - ph * 0.45 * h) if up else (y - 0.45 * h + ph * 0.45 * h)
            a = math.sin(math.pi * ph)
            if a < 0.15:
                continue
            cx_ = x + side * 0.40 * w
            col = (hot if up else core)[:3] + (int(255 * a),)
            ed = edge[:3] + (int(220 * a),)
            _chevron(cv, cx_, cy_, 24 * (0.6 + 0.4 * st), up, col, ed)
    # soft glow pool at the feet (gold for lies, cold blue for truth)
    fp = glow.p(x, y)
    glow.d.ellipse([fp[0] - glow.s(0.48 * w), fp[1] - glow.s(0.10 * w), fp[0] + glow.s(0.48 * w), fp[1] + glow.s(0.10 * w)],
                   fill=gcol)
    ga = glow.result().getchannel('A').filter(ImageFilter.GaussianBlur(max(2, 16 * k)))
    g = Image.new('RGBA', ga.size, gcol[:3] + (0,))
    g.putalpha(ga.point(lambda v: int(v * 0.75)))
    fg = cv.result()
    g.alpha_composite(fg)
    a = o.get('alpha', 1.0) * (0.45 + 0.55 * st) * min(1.0, t / 0.08)
    return _blit(img, g, cv.ox, cv.oy, o.get('clip_band', True), a)


def _fx_shock(o, k, img):
    t = float(o['t'])
    life = 0.4
    if t < 0 or t > life:
        return img
    x, y = o.get('xy', (540, 960))
    R = float(o.get('size', 160))
    flat = float(o.get('flat', 1.0))
    u = t / life
    r = R * (0.15 + 0.85 * _out3(u))
    th = R * 0.16 * (1 - u) + 2
    cv = _Canvas(k, x - R * 1.1, y - R * flat * 1.1 - 10, x + R * 1.1, y + R * flat * 1.1 + 10, ss=2)
    p = cv.p(x, y)
    for col, extra in ((INK + (120,), 3.0), (WHITE + (255,), 0.0)):
        rr, ww = cv.s(r), cv.s(th + extra)
        cv.d.ellipse([p[0] - rr, p[1] - rr * flat, p[0] + rr, p[1] + rr * flat], outline=col, width=max(1, int(ww)))
    rr = cv.s(r - th * 0.5)
    cv.d.ellipse([p[0] - rr, p[1] - rr * flat, p[0] + rr, p[1] + rr * flat], outline=BLUEWHITE + (200,),
                 width=max(1, int(cv.s(th * 0.35))))
    return _blit(img, cv.result(), cv.ox, cv.oy, o.get('clip_band', True), o.get('alpha', 1.0) * (1 - u) ** 0.8)


def _fx_sweat(o, k, img):
    t = float(o['t'])
    if o.get('loop'):
        t = t % 0.7
    life = 0.55
    if t < 0 or t > life:
        return img
    x, y = o.get('xy', (540, 960))
    R = float(o.get('size', 80))
    n = int(o.get('n', 3))
    u = t / life
    cv = _Canvas(k, x - R * 2.0, y - R * 1.6, x + R * 2.0, y + R * 1.4, ss=3)
    angs = [-150, -100, -35, -60][:max(1, min(4, n))]
    for i, ad in enumerate(angs):
        a = math.radians(ad)
        v = R * 8.0 * (0.9 + 0.12 * i)
        g = R * 22.0
        px = x + math.cos(a) * v * t
        py = y + math.sin(a) * v * t + 0.5 * g * t * t
        vx, vy = math.cos(a) * v, math.sin(a) * v + g * t
        va = math.atan2(vy, vx)
        rr = R * 0.28 * min(1.0, t / 0.05) * (1 - 0.3 * u)
        _drop(cv, px, py, rr, va)
    return _blit(img, cv.result(), cv.ox, cv.oy, o.get('clip_band', True), o.get('alpha', 1.0) * (1 - u ** 4))


def _drop(cv, x, y, r, va):
    """teardrop: round body at (x,y), point trailing opposite the velocity angle va."""
    if r <= 0.4:
        return
    bx, by = -math.cos(va), -math.sin(va)
    tip = (x + bx * r * 2.3, y + by * r * 2.3)
    px, py = -by, bx
    for col, e in ((INK + (255,), r * 0.25), ((110, 196, 255, 255), 0.0)):
        rr = r + e
        pts = [(tip[0] + bx * e, tip[1] + by * e), (x + px * rr * 0.92, y + py * rr * 0.92), (x - px * rr * 0.92, y - py * rr * 0.92)]
        cv.d.polygon([cv.p(*q) for q in pts], fill=col)
        p = cv.p(x, y)
        s = cv.s(rr)
        cv.d.ellipse([p[0] - s, p[1] - s, p[0] + s, p[1] + s], fill=col)
    p = cv.p(x - r * 0.35, y - r * 0.35)
    s = cv.s(r * 0.28)
    cv.d.ellipse([p[0] - s, p[1] - s, p[0] + s, p[1] + s], fill=(255, 255, 255, 255))


# full-screen effects ------------------------------------------------------
def _fx_speed(o, k, img):
    t = float(o['t'])
    if t < 0:
        return img
    st = _clamp(float(o.get('strength', 1.0)))
    if st <= 0.01:
        return img
    mode = o.get('dir', 'up')
    W, H = img.size
    hs = 0.5                                   # draw at half resolution, upsample (soft AA)
    mw, mh = int(W * hs), int(H * hs)
    m = Image.new('L', (mw, mh), 0)
    d = ImageDraw.Draw(m)
    q = k * hs
    if mode == 'radial':
        cx, cy = o.get('xy', (CAP_CX, 1000))
        rng = _rng('speedr', int(t * 15))             # focus lines jitter at 15 fps
        n = int(30 + 60 * st)
        for i in range(n):
            a = 2 * math.pi * (i + rng.uniform(0, 1)) / n
            ca, sa = math.cos(a), math.sin(a)
            # inner radius: ellipse that keeps centre (and the caption) clear
            r_in = rng.uniform(0.80, 1.05) * math.hypot(0.50 * REF_W * ca, 0.40 * REF_H * sa)
            r_out = 1400
            half = rng.uniform(4, 11) * (0.6 + 0.4 * st)
            px, py = -sa, ca
            pts = [(cx + ca * r_in, cy + sa * r_in),
                   (cx + ca * r_out + px * half * 3, cy + sa * r_out + py * half * 3),
                   (cx + ca * r_out - px * half * 3, cy + sa * r_out - py * half * 3)]
            d.polygon([(a_ * q, b_ * q) for a_, b_ in pts], fill=int(rng.uniform(140, 235)))
        alpha_k = 0.85
    else:
        sg = -1 if mode == 'up' else 1
        rng = _rng('speedv', mode)
        n = int(16 + 34 * st)
        for i in range(n):
            side = -1 if i % 2 == 0 else 1
            dedge = 320 * rng.uniform(0, 1) ** 1.6
            lx = dedge if side < 0 else REF_W - dedge
            L = rng.uniform(220, 760)
            v = rng.uniform(2200, 4200)
            cyc = REF_H + L
            yy = (rng.uniform(0, cyc) + sg * v * t) % cyc - L
            half = rng.uniform(2.5, 7.0) * (1 - dedge / 420.0) * (0.6 + 0.4 * st)
            pts = [(lx, yy), (lx + half, yy + L * 0.5), (lx, yy + L), (lx - half, yy + L * 0.5)]
            d.polygon([(a_ * q, b_ * q) for a_, b_ in pts], fill=int(rng.uniform(120, 230)))
        alpha_k = 0.8
    m = m.resize((W, H), Image.BILINEAR)
    a = alpha_k * o.get('alpha', 1.0) * (0.55 + 0.45 * st) * min(1.0, t / 0.05 + 0.3)
    m = m.point(lambda v: int(v * a))
    img.paste((255, 255, 255), (0, 0), m)
    return img


_FLASH_COLS = {'white': (255, 255, 255), 'gold': (255, 214, 110)}


def _fx_flash(o, k, img):
    t = float(o['t'])
    life = 0.18
    if t < 0 or t >= life:
        return img
    col = o.get('color', 'white')
    col = _FLASH_COLS.get(col, col) if isinstance(col, str) else tuple(col)
    a = float(o.get('alpha', 0.85)) * (1 - t / life) ** 1.5
    q = int(round(a * 255))
    if q <= 0:
        return img
    m = Image.new('L', img.size, q)
    img.paste(col, (0, 0), m)
    return img


def _vig_mask(size):
    def calc():
        W, H = size
        ys = (np.arange(H, dtype=np.float32) - H * 0.52) / (H * 0.5)
        xs = (np.arange(W, dtype=np.float32) - W * 0.5) / (W * 0.5)
        r = np.sqrt(xs[None, :] ** 2 * 0.85 + ys[:, None] ** 2)
        e = np.clip((r - 0.62) / 0.6, 0, 1)
        e = e * e * (3 - 2 * e)
        return Image.fromarray((e * 255).astype(np.uint8), 'L')
    return _cache_get(('vig', size), calc)


def _fx_vignette_gold(o, k, img):
    t = float(o.get('t', 0.0))
    st = _clamp(float(o.get('strength', 1.0)))
    a = st * o.get('alpha', 1.0) * 0.78 * (0.88 + 0.12 * math.sin(2 * math.pi * 1.3 * t)) * min(1.0, t / 0.15 + 0.2)
    if a <= 0.01:
        return img
    m = _vig_mask(img.size).point(lambda v: int(v * a))
    img.paste((255, 196, 64), (0, 0), m)
    return img


_FX = {
    'stars': _fx_stars, 'pop': _fx_pop, 'snap': _fx_snap, 'sparkle': _fx_sparkle, 'dust': _fx_dust,
    'lift': lambda o, k, img: _fx_flow(o, k, img, True),
    'gravity': lambda o, k, img: _fx_flow(o, k, img, False),
    'speed': _fx_speed, 'flash': _fx_flash, 'shock': _fx_shock, 'sweatdrops': _fx_sweat,
    'sweat': _fx_sweat, 'vignette_gold': _fx_vignette_gold,
}


def draw_overlays(img, overlays, g=0.0):
    """Draw overlay dicts in order (see module doc). Returns an RGB image (may be the same object)."""
    if not overlays:
        return img
    if img.mode != 'RGB':
        img = img.convert('RGB')
    k = img.width / float(REF_W)
    for o in overlays:
        if not o:
            continue
        kind = o.get('kind')
        try:
            if kind == 'arrow':
                img = _draw_arrow(img, o, k)
            elif kind == 'label':
                img = _draw_label(img, o, k)
            elif kind == 'endcard':
                img = _draw_endcard(img, o, k)
            elif kind == 'fx':
                fn = _FX.get(o.get('name'))
                if fn is not None:
                    img = fn(dict(o, t=float(o.get('t', 0.0))), k, img)
        except Exception as e:          # never let an overlay kill a frame render
            import sys
            print('overlay: %s %s failed: %r' % (kind, o.get('name', ''), e), file=sys.stderr)
    return img


def draw_fx(img, kind, xy, t, size):
    """Backward-compatible shim for the film-1 call style (xy/size in output px)."""
    k = img.width / float(REF_W)
    return draw_overlays(img, [{'kind': 'fx', 'name': 'sweatdrops' if kind == 'sweat' else kind,
                                'xy': (xy[0] / k, xy[1] / k), 't': t, 'size': size / k}])
