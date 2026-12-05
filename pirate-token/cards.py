"""cards.py - game-style overlay cards (counter, timer, toast, blocked, banner) drawn with PIL.

Same look as overlay.py: bold rounded font, thick dark outlines, soft drop shadow, snappy pop-in
with overshoot. Text, easing, twinkle and shine helpers are imported from overlay.

CONTRACT
    out = draw(img, ov, g=0.0)   -> new PIL RGB image; img is not modified.
        img: any size. Layout is in the 1080x1920 reference space; k = img.width / 1080, so a
             540x960 preview looks identical, just smaller.
        ov : ONE dict. Pure function of the dict: same dict + same image size -> same pixels.
        t  : seconds since the card appeared. t < 0 draws nothing.
        alpha (optional, 0..1) multiplies the whole card.
        g  : accepted for parity with overlay.draw_overlays, unused.

    {'kind':'counter','xy':(540,1380),'t':t,'chests':40000,'tokens':0,'stamp_at':1.1}
        dark-navy tally card 820x300, white rim. Chest icon + 'CHESTS OPENED' + yellow count-up
        (0 -> chests over 0.9 s, ease-out, comma separated). Skull-coin icon + 'TOKENS' + red number
        that is hidden until stamp_at, then stamps in (1.8 -> 1.0 over 0.12 s) with a 6 px shake.
        Card pops in over 0.15 s.
    {'kind':'timer','xy':(540,330),'t':t,'label':'FINAL','seconds':120.0}
        gold glowing 'FINAL 02:00' with stopwatch icon, no pill. seconds = remaining, shown as MM:SS
        (floor). Pulses 1.0 -> 1.08 -> 1.0 for 0.15 s after each whole second changes (derived from
        the fractional part of seconds). Digits go red-orange when seconds < 10. Slams in over 0.2 s.
    {'kind':'toast','xy':(430,860),'t':t,'rows':[...],'times':[0.0,0.4,0.8],'title':'...'}
        red notification pills 640x84, row i centre = xy + (0, 98*i). Each slides in from the left at
        times[i] (0.18 s ease-out) with a shake on arrival. 0.35 s after the last arrival the rows
        fade into the centre of xy while one 760x110 pill with 'title' fades in.
    {'kind':'blocked','xy':(540,1320),'t':t,'name':'THE BOYS','text':'blocked your number'}
        error card 780x250, light-pink body, thick red rim. Group avatar, bold name, red text, big
        red 'no' sign over a grey phone. Punches in (0.6 -> 1.08 -> 1.0, 0.2 s), jitters +-5 px for
        0.3 s. Tilted 'BLOCKED' stamp (-8 deg, PIL convention: clockwise) lands at t = 0.25 s.
    {'kind':'banner','xy':(540,1250),'t':t,'title':'PIRATE TOKEN','sub':'1 IN 137,500',
     'mythic':True,'width':820}
        gold-and-purple loot banner (820x250). Gold skull-coin with crossed bones on the left,
        white caps title with gold outline, big yellow sub line. sub=None: coin moves to the top rim
        and the title is centred and bigger. Pop-in 0.25 s, white shine sweep every 2.4 s (first at
        0.35 s), corner twinkles. 'mythic' is accepted and unused.
"""
import math
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter

import overlay as _ov

_font = _ov._font
_back = _ov._back
_out3 = _ov._out3
_clamp = _ov._clamp
_vgrad = _ov._vgrad
_render_block = _ov._render_block
_compose_text = _ov._compose_text
_cache_get = _ov._cache_get
_shine_band = _ov._shine_band
_paste_twinkle = _ov._paste_twinkle
_CAP_RATIO = -_font(1000, 900).getbbox('H', anchor='ls')[1] / 1000.0   # Montserrat 900 cap / em

REF_W, REF_H = 1080, 1920
KINDS = ('counter', 'timer', 'toast', 'blocked', 'banner')
SS = 2                                    # supersampling for drawn shapes

INK = (12, 8, 20)
WHITE = (255, 255, 255)
GOLD = (255, 200, 58)
BONE = (246, 238, 214, 255)

GOLD_TXT = ((0, (255, 248, 196)), (0.45, (255, 226, 58)), (1, (246, 170, 30)))
RED_TXT = ((0, (255, 128, 116)), (0.5, (240, 53, 63)), (1, (182, 18, 36)))
HOT_DIGITS = ((0, (255, 170, 120)), (0.5, (255, 90, 50)), (1, (214, 44, 24)))
SOFT_DIGITS = ((0, (255, 240, 150)), (0.5, (255, 210, 64)), (1, (240, 158, 30)))


# ----------------------------------------------------------------- generic helpers
def _freeze(v):
    if isinstance(v, (list, tuple)):
        return tuple(_freeze(x) for x in v)
    return v


def _cap_px(cap):
    """Font size (ref px) whose cap height is `cap` ref px."""
    return cap / _CAP_RATIO


def _wrap2(text, px, k, weight=900):
    """Split text into two lines with the most balanced widths (one line if it has one word)."""
    words = text.split(' ')
    if len(words) < 2:
        return [text]
    f = _font(px * k, weight)
    best = None
    for i in range(1, len(words)):
        a, b = ' '.join(words[:i]), ' '.join(words[i:])
        cost = max(f.getlength(a), f.getlength(b))
        if best is None or cost < best[0]:
            best = (cost, [a, b])
    return best[1]


def _ease_pop(t, dur, s=1.7):
    """0 -> overshoot -> 1 over dur seconds, 1 afterwards (never exactly 0)."""
    if t >= dur:
        return 1.0
    return max(0.02, _back(t / dur, s))


def _fit(txt, px, maxw, k, weight=900, sw=0.14, min_px=18):
    """Largest font size <= px (ref units) whose outlined text width fits maxw (ref px)."""
    px = float(px)
    while px > min_px:
        f = _font(px * k, weight)
        if f.getlength(txt) + 2 * sw * f.size <= maxw * k:
            break
        px -= 2
    return px


def _text_spr(txt, px, k, weight=900, fill=WHITE, grad=None, outline=INK, sw=0.14,
              shadow=(0.05, 0.04, 0.55)):
    """Outlined bold text. px = ref font size. Returns (RGBA sprite, (ax, ay) visual centre, text width px)."""
    txt = txt or ' '
    key = ('ctext', txt, round(float(px), 2), round(k, 4), weight, _freeze(fill), _freeze(grad),
           _freeze(outline), sw, _freeze(shadow))

    def calc():
        f = _font(px * k, weight)
        s_ = max(1, int(round(sw * f.size)))
        m = _render_block([[[(txt, False)]]], f, s_, f.size)
        spr = _compose_text(m, fill=fill, outline=outline, shadow=shadow,
                            fill_grad=list(grad) if grad else None)
        return spr, m['anchor'], float(f.getlength(txt))
    return _cache_get(key, calc)


def _alpha_over(c, spr, dx, dy):
    """Alpha-composite RGBA spr onto RGBA c with top-left at (dx, dy), clipped to c."""
    dx, dy = int(dx), int(dy)
    x0, y0 = max(0, dx), max(0, dy)
    x1, y1 = min(c.width, dx + spr.width), min(c.height, dy + spr.height)
    if x1 <= x0 or y1 <= y0:
        return
    sub = spr.crop((x0 - dx, y0 - dy, x1 - dx, y1 - dy))
    c.alpha_composite(sub, (x0, y0))


def _put_text(c, tt, x, y, align='c'):
    """Place a _text_spr result on canvas c. (x, y) canvas px of the text anchor line."""
    spr, (ax, ay), tw = tt
    if align == 'l':
        cx = x + tw / 2.0
    elif align == 'r':
        cx = x - tw / 2.0
    else:
        cx = x
    _alpha_over(c, spr, round(cx - ax), round(y - ay))


def _put_c(c, spr, x, y):
    """Place an RGBA sprite on canvas c with its centre at (x, y) canvas px."""
    _alpha_over(c, spr, round(x - spr.width / 2.0), round(y - spr.height / 2.0))


def _blit(img, spr, X, Y, sx=1.0, sy=1.0, rot=0.0, alpha=1.0):
    """Composite RGBA spr onto RGB img with its centre at output px (X, Y). Scale / rotate / alpha."""
    if abs(sx - 1.0) > 1e-3 or abs(sy - 1.0) > 1e-3:
        spr = spr.resize((max(1, int(round(spr.width * sx))), max(1, int(round(spr.height * sy)))),
                         Image.BICUBIC)
    if rot:
        spr = spr.rotate(rot, resample=Image.BICUBIC, expand=True)
    a = spr.getchannel('A')
    if alpha < 0.999:
        a = a.point(lambda v: int(v * max(0.0, alpha) + 0.5))
    x = int(round(X - spr.width / 2.0))
    y = int(round(Y - spr.height / 2.0))
    img.paste(spr.convert('RGB'), (x, y), a)
    return img


def _panel(W, H, rad, k, body, rim=WHITE, rim_w=12.0, edge=INK, edge_w=5.0, dy=12.0, m=36.0, sh_inset=0.0):
    """Rounded card: soft drop shadow, dark outer edge, rim (solid colour or gradient stops),
    gradient body. The canvas is symmetric so the card centre is the canvas centre.
    Returns (RGBA sprite, (ox, oy) canvas px of the card top-left, inner-body L mask)."""
    key = ('panel', W, H, rad, round(k, 4), _freeze(body), _freeze(rim), rim_w, _freeze(edge), edge_w,
           dy, m, sh_inset)

    def calc():
        cw = int(round((W + 2 * m) * k))
        ch = int(round((H + 2 * (m + dy)) * k))
        ox = (cw - W * k) / 2.0
        oy = (ch - H * k) / 2.0
        BW, BH = cw * SS, ch * SS
        s = k * SS
        x0, y0 = ox * SS, oy * SS
        x1, y1 = x0 + W * s, y0 + H * s
        R = rad * s
        cv = Image.new('RGBA', (BW, BH), (0, 0, 0, 0))
        # soft drop shadow, offset down
        sh = Image.new('L', (BW, BH), 0)
        ImageDraw.Draw(sh).rounded_rectangle([x0 + sh_inset * s, y0 + dy * s, x1 - sh_inset * s, y1 + dy * s],
                                             R, fill=150)
        sh = sh.filter(ImageFilter.GaussianBlur(max(1.0, 9 * s)))
        cv.paste((8, 4, 30, 255), (0, 0), sh)
        # dark outer edge
        e = edge_w * s
        d = ImageDraw.Draw(cv)
        d.rounded_rectangle([x0 - e, y0 - e, x1 + e, y1 + e], R + e, fill=tuple(edge) + (255,))
        # rim
        rim_mask = Image.new('L', (BW, BH), 0)
        ImageDraw.Draw(rim_mask).rounded_rectangle([x0, y0, x1, y1], R, fill=255)
        if isinstance(rim, (list, tuple)) and rim and isinstance(rim[0], tuple) and len(rim[0]) == 2:
            rim_img = _vgrad((BW, BH), list(rim), y0, y1)
        else:
            rim_img = Image.new('RGB', (BW, BH), tuple(rim))
        cv.paste(rim_img, (0, 0), rim_mask)
        # body
        ins = rim_w * s
        ix0, iy0, ix1, iy1 = x0 + ins, y0 + ins, x1 - ins, y1 - ins
        inner = Image.new('L', (BW, BH), 0)
        ImageDraw.Draw(inner).rounded_rectangle([ix0, iy0, ix1, iy1], max(1, R - ins), fill=255)
        cv.paste(_vgrad((BW, BH), list(body), iy0, iy1), (0, 0), inner)
        # top highlight line
        hl = Image.new('L', (BW, BH), 0)
        ImageDraw.Draw(hl).rounded_rectangle([ix0 + 16 * s, iy0 + 8 * s, ix1 - 16 * s, iy0 + 12 * s],
                                             max(1, int(2 * s)), fill=70)
        cv.paste((255, 255, 255, 255), (0, 0), hl)
        return cv.reduce(SS), (ox, oy), inner.reduce(SS)
    return _cache_get(key, calc)


def _icon(key, w, h, k, fn):
    """Small drawn icon. fn(draw, s) draws in ref px multiplied by s = k * SS."""
    def calc():
        s = k * SS
        cv = Image.new('RGBA', (max(1, int(math.ceil(w * s))), max(1, int(math.ceil(h * s)))), (0, 0, 0, 0))
        fn(ImageDraw.Draw(cv), s)
        return cv.reduce(SS)
    return _cache_get(('icon', key, round(k, 4)), calc)


# ----------------------------------------------------------------- icons
def _chest_icon(k):
    def fn(d, s):
        S = lambda *v: [a * s for a in v]
        L = lambda v: max(1, int(round(v * s)))
        d.rounded_rectangle(S(6, 36, 86, 80), int(8 * s), fill=(150, 74, 26, 255), outline=INK + (255,), width=L(4))
        d.rounded_rectangle(S(6, 12, 86, 50), int(16 * s), fill=(186, 102, 42, 255), outline=INK + (255,), width=L(4))
        d.rectangle(S(38, 12, 54, 80), fill=GOLD + (255,), outline=INK + (255,), width=L(3))
        d.rounded_rectangle(S(34, 40, 58, 62), int(4 * s), fill=(255, 226, 90, 255), outline=INK + (255,), width=L(3))
        d.rectangle(S(43, 46, 49, 56), fill=INK + (255,))
        d.line(S(14, 22, 30, 19), fill=(255, 255, 255, 170), width=L(3))
    return _icon(('chest',), 92, 84, k, fn)


def _coin_icon(S, k, bones=False):
    """Gold skull-coin, diameter S ref px (canvas 1.3 S square). Dark skull with gold eyes, nose, teeth.
    bones=True adds two crossed cream bones behind the coin."""
    C = 1.3 * S

    def fn(d, s):
        c = C / 2.0

        def E(a, b, p, q):
            return [(c + a) * s, (c + b) * s, (c + p) * s, (c + q) * s]

        def Pt(a, b):
            return ((c + a) * s, (c + b) * s)

        def L(v):
            return max(1, int(round(v * s)))
        if bones:
            Lb = 0.50 * S
            for ang in (45.0, -45.0):
                a = math.radians(ang)
                dx, dy = Lb * math.cos(a), Lb * math.sin(a)
                p1, p2 = Pt(-dx, -dy), Pt(dx, dy)
                d.line([p1, p2], fill=INK + (255,), width=L(0.2 * S))
                d.line([p1, p2], fill=BONE, width=L(0.13 * S))
                for p in (p1, p2):
                    rr = 0.1 * S * s
                    d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], fill=BONE,
                              outline=INK + (255,), width=L(0.03 * S))
        r = 0.40 * S
        d.ellipse(E(-r - 0.04 * S, -r - 0.04 * S, r + 0.04 * S, r + 0.04 * S), fill=INK + (255,))
        d.ellipse(E(-r, -r, r, r), fill=(170, 102, 16, 255))
        d.ellipse(E(-0.9 * r, -0.9 * r, 0.9 * r, 0.9 * r), fill=(255, 204, 66, 255))
        d.ellipse(E(-0.68 * r, -0.78 * r, -0.12 * r, -0.46 * r), fill=(255, 242, 180, 255))
        SK = (46, 28, 12, 255)
        GD = (255, 222, 110, 255)
        d.ellipse(E(-0.23 * S, -0.30 * S, 0.23 * S, 0.12 * S), fill=SK)
        d.rounded_rectangle(E(-0.13 * S, 0.02 * S, 0.13 * S, 0.24 * S), int(0.05 * S * s), fill=SK)
        d.ellipse(E(-0.13 * S, -0.13 * S, -0.04 * S, -0.02 * S), fill=GD)
        d.ellipse(E(0.04 * S, -0.13 * S, 0.13 * S, -0.02 * S), fill=GD)
        d.polygon([Pt(0, 0.02 * S), Pt(-0.04 * S, 0.10 * S), Pt(0.04 * S, 0.10 * S)], fill=GD)
        for x in (-0.06 * S, 0.0, 0.06 * S):
            d.line([Pt(x, 0.13 * S), Pt(x, 0.23 * S)], fill=GD, width=L(0.025 * S))
    return _icon(('coin', S, bones), C, C, k, fn)


def _watch_icon(k):
    def fn(d, s):
        S = lambda *v: [a * s for a in v]
        L = lambda v: max(1, int(round(v * s)))
        d.rounded_rectangle(S(42, 0, 62, 12), int(3 * s), fill=(255, 220, 80, 255), outline=INK + (255,), width=L(3))
        d.rectangle(S(46, 10, 58, 18), fill=(255, 220, 80, 255))
        d.ellipse(S(8, 16, 96, 104), fill=(255, 246, 220, 255), outline=INK + (255,), width=L(6))
        d.ellipse(S(18, 26, 86, 94), outline=(255, 180, 40, 255), width=L(5))
        for (x0, y0, x1, y1) in ((52, 32, 52, 38), (52, 82, 52, 88), (26, 60, 32, 60), (72, 60, 78, 60)):
            d.line(S(x0, y0, x1, y1), fill=INK + (255,), width=L(4))
        d.line(S(52, 60, 68, 44), fill=INK + (255,), width=L(6))
        d.ellipse(S(46, 54, 58, 66), fill=INK + (255,))
    return _icon(('watch',), 104, 104, k, fn)


def _door_icon(k):
    def fn(d, s):
        S = lambda *v: [a * s for a in v]
        L = lambda v: max(1, int(round(v * s)))
        d.rounded_rectangle(S(4, 2, 34, 58), int(5 * s), fill=(150, 20, 38, 255), outline=WHITE + (255,), width=L(5))
        d.ellipse(S(26, 28, 31, 33), fill=WHITE + (255,))
        d.line(S(38, 30, 54, 30), fill=WHITE + (255,), width=L(6))
        d.polygon(S(60, 30, 48, 18, 48, 42), fill=WHITE + (255,))
    return _icon(('door',), 60, 60, k, fn)

def _avatar_icon(k):
    """dark group-chat avatar disc, 116 ref px across, with three head silhouettes."""
    def fn(d, s):
        S = lambda *v: [a * s for a in v]
        L = lambda v: max(1, int(round(v * s)))
        d.ellipse(S(3, 3, 121, 121), fill=(38, 32, 70, 255), outline=WHITE + (255,), width=L(5))
        grey = (172, 172, 200, 255)
        for (hx, hy, r, col) in ((38, 60, 13, grey), (86, 60, 13, grey), (62, 54, 17, (240, 240, 250, 255))):
            d.ellipse(S(hx - r * 1.35, hy + r * 0.85, hx + r * 1.35, hy + r * 3.0), fill=col)
            d.ellipse(S(hx - r, hy - r, hx + r, hy + r), fill=col)
    return _icon(('avatar',), 124, 124, k, fn)

def _no_icon(k):
    """grey phone with a red 'no' sign (ring + slash) over it. Ring is 124 ref px across."""
    def fn(d, s):
        S = lambda *v: [a * s for a in v]
        L = lambda v: max(1, int(round(v * s)))
        d.rounded_rectangle(S(47, 24, 83, 100), int(8 * s), fill=(150, 152, 168, 255), outline=(92, 94, 110, 255),
                            width=L(4))
        d.rounded_rectangle(S(53, 34, 77, 88), int(3 * s), fill=(214, 218, 228, 255))
        d.ellipse(S(60, 91, 70, 99), fill=(120, 122, 136, 255))
        d.ellipse(S(3, 3, 127, 127), fill=(255, 255, 255, 150), outline=(232, 28, 48, 255), width=L(13))
        d.line(S(40, 40, 90, 90), fill=(232, 28, 48, 255), width=L(13))
    return _icon(('no',), 130, 130, k, fn)

def _stamp_spr(text, px, k):
    """Red 'BLOCKED' stamp: tinted box with a red border and red bold text."""
    def calc():
        spr, anc, tw = _text_spr(text, px, k, fill=(226, 28, 48), outline=WHITE, sw=0.12, shadow=None)
        bw = tw + 46 * k
        bh = px * k * 1.25 + 22 * k
        m = 10 * k
        cv = Image.new('RGBA', (int(math.ceil(bw + 2 * m)), int(math.ceil(bh + 2 * m))), (0, 0, 0, 0))
        d = ImageDraw.Draw(cv)
        d.rounded_rectangle([m, m, m + bw, m + bh], max(1, int(12 * k)), fill=(255, 246, 246, 215),
                            outline=(226, 28, 48, 255), width=max(1, int(round(7 * k))))
        _put_c(cv, spr, cv.width / 2.0, cv.height / 2.0)
        return cv
    return _cache_get(('stamp', text, round(px, 2), round(k, 4)), calc)


# ----------------------------------------------------------------- counter
_CNT_W, _CNT_H = 812, 370   # brief: about 812 x 360; 370 fits the larger type


def _draw_counter(img, ov, k, t):
    cx, cy = (float(v) for v in ov.get('xy', (540, 1380)))
    chests = max(0, int(ov.get('chests', 40000)))
    tokens = max(0, int(ov.get('tokens', 0)))
    stamp_at = float(ov.get('stamp_at', 1.1))
    W, H = _CNT_W, _CNT_H
    base, (ox, oy), _ = _panel(W, H, 46, k, body=((0, (40, 50, 112)), (0.5, (18, 24, 66)), (1, (10, 12, 38))),
                               rim=WHITE, rim_w=12, edge=INK, edge_w=3, dy=12, m=36, sh_inset=10)
    c = base.copy()

    def P(x, y):
        return ox + x * k, oy + y * k
    d = ImageDraw.Draw(c)
    yy = P(0, 176)[1]
    d.rectangle([P(40, 0)[0], yy, P(W - 40, 0)[0], yy + max(1.0, 2 * k)], fill=(120, 140, 220, 90))

    # row 1: label (cap 40) on top, big yellow number (cap 84) with the chest icon on the left
    # row 2: label (cap 40) on top, big red number (cap 96) with the skull coin on the left
    Y1L, Y1N, Y2L, Y2N = 44, 124, 212, 290
    LAB, NUM, ZERO = _cap_px(40), _cap_px(84), _cap_px(96)
    _put_c(c, _chest_icon(k), *P(86, Y1N))
    _put_c(c, _coin_icon(72, k), *P(86, Y2N))
    _put_text(c, _text_spr('CHESTS OPENED', LAB, k), *P(40, Y1L), align='l')
    _put_text(c, _text_spr('TOKENS', LAB, k), *P(40, Y2L), align='l')

    right_x = P(772, 0)[0]
    num_px = _fit(f"{chests:,}", NUM, 772 - 140, k)
    u = min(1.0, t / 0.9)
    val = int(round(chests * (1.0 - (1.0 - u) ** 3)))
    _put_text(c, _text_spr(f"{val:,}", num_px, k, grad=GOLD_TXT), right_x, P(0, Y1N)[1], align='r')

    if t >= stamp_at:
        st = t - stamp_at
        spr, (ax, ay), tw = _text_spr(f"{tokens:,}", ZERO, k, fill=(235, 50, 50), outline=WHITE, sw=0.10,
                                      grad=((0, (255, 120, 112)), (0.5, (235, 50, 50)), (1, (196, 28, 40))))
        sc = (1.8 - 0.8 * _out3(st / 0.12)) if st < 0.12 else 1.0
        dx = 6.0 * math.sin(2 * math.pi * 30 * st) * (1.0 - st / 0.2) if st < 0.2 else 0.0
        if abs(sc - 1.0) > 1e-3:
            spr = spr.resize((max(1, int(round(spr.width * sc))), max(1, int(round(spr.height * sc)))),
                             Image.BICUBIC)
            ay = ay * sc
        X = right_x + dx * k - tw * sc / 2.0
        _alpha_over(c, spr, round(X - spr.width / 2.0), round(P(0, Y2N)[1] - ay))

    pop = _ease_pop(t, 0.15)
    alpha = float(ov.get('alpha', 1.0)) * _clamp(t / 0.05)
    return _blit(img, c, cx * k, cy * k, sx=pop, sy=pop, alpha=alpha)


# ----------------------------------------------------------------- timer
def _timer_canvas(label, txt, hot, k):
    def calc():
        lab_px = _fit(label, 70, 260, k)
        lab_w = _text_spr(label, lab_px, k)[2] / k
        dpx = _fit('00:00', 130, 760 - 104 - 20 - 26 - lab_w, k)
        box_w = _font(dpx * k, 900).getlength('00:00') / k + 2 * 0.15 * dpx   # + digit outline both sides
        total = 104 + 20 + lab_w + 26 + box_w
        cw = int(round((total + 170) * k))
        ch = int(round(300 * k))
        c = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
        cx0, cy0 = cw / 2.0, ch / 2.0
        ix = cx0 - total * k / 2.0 + 52 * k
        lx = ix + (52 + 20 + lab_w / 2.0) * k
        dxc = cx0 + total * k / 2.0 - box_w * k / 2.0
        grad = HOT_DIGITS if hot else SOFT_DIGITS
        ol = (70, 14, 6) if hot else (70, 34, 8)
        glow_col = (255, 80, 40) if hot else (255, 186, 40)
        dig = _text_spr(txt, dpx, k, grad=grad, outline=ol, sw=0.15)
        # soft glow from the digits' alpha
        layer = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
        _put_text(layer, dig, dxc, cy0, align='c')
        a = layer.getchannel('A')
        wide = a.filter(ImageFilter.GaussianBlur(max(1.0, 26 * k))).point(lambda v: int(v * 0.8))
        near = a.filter(ImageFilter.GaussianBlur(max(1.0, 8 * k))).point(lambda v: int(v * 0.7))
        glow = Image.new('RGBA', (cw, ch), glow_col + (0,))
        glow.putalpha(ImageChops.lighter(wide, near))
        c.alpha_composite(glow)
        c.alpha_composite(layer)
        _put_c(c, _watch_icon(k), ix, cy0)
        _put_text(c, _text_spr(label, lab_px, k, fill=WHITE, outline=INK, sw=0.14), lx, cy0, align='c')
        return c
    return _cache_get(('timer', label, txt, hot, round(k, 4)), calc)


def _draw_timer(img, ov, k, t):
    cx, cy = (float(v) for v in ov.get('xy', (540, 330)))
    label = str(ov.get('label', 'FINAL'))
    secs = max(0.0, float(ov.get('seconds', 120.0)))
    whole = int(math.floor(secs))
    mm, ss = divmod(whole, 60)
    txt = '%02d:%02d' % (mm, ss)
    frac = secs - whole
    hot = secs < 10.0
    pu = frac / 0.15
    pulse = 1.0 + 0.08 * math.sin(math.pi * pu) if pu < 1.0 else 1.0
    slam = -420.0 * (1.0 - _back(t / 0.2)) if t < 0.2 else 0.0
    canvas = _timer_canvas(label, txt, hot, k)
    alpha = float(ov.get('alpha', 1.0)) * _clamp(t / 0.05)
    return _blit(img, canvas, cx * k, (cy + slam) * k, sx=pulse, sy=pulse, alpha=alpha)


# ----------------------------------------------------------------- toast
_TOAST_STEP = 98.0
_TOAST_W, _TOAST_H = 730, 84      # 730 keeps edge + pill inside x 60..800 at xy x 430
_BIG_W, _BIG_H = 730, 150         # collapsed title pill: two lines at cap 44


def _row_spr(text, k, big=False):
    key = ('row', text, round(k, 4), big)

    def calc():
        W, H = (_BIG_W, _BIG_H) if big else (_TOAST_W, _TOAST_H)
        base, (ox, oy), _ = _panel(W, H, H / 2.0, k,
                                   body=((0, (248, 104, 112)), (0.5, (228, 60, 72)), (1, (188, 34, 50))),
                                   rim=WHITE, rim_w=4, edge=INK, edge_w=4, dy=8, m=30)
        c = base.copy()

        def P(x, y):
            return ox + x * k, oy + y * k
        if big:
            lines = _wrap2(text, _cap_px(44), k)
            px = min(_fit(ln, _cap_px(44), W - 70, k) for ln in lines)
            pitch = px * 1.15
            for i, ln in enumerate(lines):
                y = H / 2.0 + (i - (len(lines) - 1) / 2.0) * pitch
                _put_text(c, _text_spr(ln, px, k, fill=WHITE, outline=(120, 14, 30), sw=0.14), *P(W / 2.0, y))
        else:
            _put_c(c, _door_icon(k), *P(50, H / 2.0))
            px = _fit(text, _cap_px(34), W - 100 - 24, k)
            _put_text(c, _text_spr(text, px, k), *P(100, H / 2.0), align='l')
        return c
    return _cache_get(key, calc)


def _draw_toast(img, ov, k, t):
    x0, y0 = (float(v) for v in ov.get('xy', (430, 860)))
    rows = list(ov.get('rows', ['Player left the party'] * 3))
    times = [float(v) for v in ov.get('times', [0.0, 0.4, 0.8])]
    while len(times) < len(rows):
        times.append((times[-1] if times else 0.0) + 0.4)
    title = str(ov.get('title', '%d Players Left the Party' % len(rows)))
    alpha0 = float(ov.get('alpha', 1.0))
    if not rows:
        return img
    arrive = [times[i] + 0.18 for i in range(len(rows))]
    t_c = max(arrive) + 0.35
    collapse = _out3((t - t_c) / 0.22) if t >= t_c else 0.0
    x_start = x0 - 760.0

    for i, text in enumerate(rows):
        if t < times[i]:
            continue
        tr = t - times[i]
        u = _out3(tr / 0.18)
        x = x_start + (x0 - x_start) * u
        y = y0 + i * _TOAST_STEP
        if 0.18 < tr < 0.45:
            q = tr - 0.18
            x += 6.0 * math.sin(2 * math.pi * 20 * q) * math.exp(-10 * q)
        a = alpha0
        sc = 1.0
        if t >= t_c:
            x = x + (x0 - x) * collapse
            y = y + (y0 - y) * collapse
            a = alpha0 * (1.0 - collapse)
            sc = 1.0 - 0.08 * collapse
        if a <= 0.001:
            continue
        img = _blit(img, _row_spr(text, k), x * k, y * k, sx=sc, sy=sc, alpha=a * _clamp(tr / 0.05))
    if t >= t_c and collapse > 0.001:
        big = _row_spr(title, k, big=True)
        img = _blit(img, big, x0 * k, y0 * k, sx=0.92 + 0.08 * collapse, sy=0.92 + 0.08 * collapse,
                    alpha=alpha0 * collapse)
    return img


# ----------------------------------------------------------------- blocked
_BLK_W, _BLK_H = 780, 290
_BLK_RED = (215, 40, 50)


def _draw_blocked(img, ov, k, t):
    cx, cy = (float(v) for v in ov.get('xy', (540, 1320)))
    name = str(ov.get('name', 'THE BOYS'))
    text = str(ov.get('text', 'blocked your number'))
    W, H = _BLK_W, _BLK_H
    base, (ox, oy), _ = _panel(W, H, 34, k, body=((0, (255, 250, 251)), (1, (255, 220, 228))),
                               rim=(232, 28, 48), rim_w=12, edge=INK, edge_w=5, dy=12, m=36)
    c = base.copy()

    def P(x, y):
        return ox + x * k, oy + y * k
    _put_c(c, _avatar_icon(k), *P(96, 145))
    _put_c(c, _no_icon(k), *P(704, 145))
    name_px = _fit(name, _cap_px(54), 430, k)
    lines = _wrap2(text, 46, k)
    line_px = min(_fit(ln, 46, 430, k) for ln in lines)
    _put_text(c, _text_spr(name, name_px, k, fill=(34, 20, 40), outline=WHITE, sw=0.10, shadow=None),
              *P(184, 100), align='l')
    for i, ln in enumerate(lines):
        _put_text(c, _text_spr(ln, line_px, k, fill=_BLK_RED, outline=WHITE, sw=0.10, shadow=None),
                  *P(184, 180 + i * 46), align='l')

    # punch in: 0.6 -> 1.08 -> 1.0 ; jitter +-5 px for the first 0.3 s
    if t < 0.12:
        sc = 0.6 + 0.48 * _out3(t / 0.12)
    elif t < 0.2:
        sc = 1.08 - 0.08 * ((t - 0.12) / 0.08)
    else:
        sc = 1.0
    jx = jy = 0.0
    if t < 0.3:
        jx = 5.0 * math.sin(2 * math.pi * 23 * t)
        jy = 3.0 * math.cos(2 * math.pi * 31 * t)
    ccx, ccy = cx * k + jx * k, cy * k + jy * k
    alpha = float(ov.get('alpha', 1.0)) * _clamp(t / 0.05)
    img = _blit(img, c, ccx, ccy, sx=sc, sy=sc, alpha=alpha)

    # tilted stamp on the top-right corner (above and right of the no-sign), lands at 0.25 s
    st = t - 0.25
    if st >= 0.0:
        stamp = _stamp_spr('BLOCKED', _cap_px(34), k)
        ss_ = 1.6 - 0.6 * _out3(st / 0.12)
        SX = ccx + (634 - W / 2.0) * k * sc
        SY = ccy + (26 - H / 2.0) * k * sc
        img = _blit(img, stamp, SX, SY, sx=ss_, sy=ss_, rot=-8.0, alpha=_clamp(st / 0.05) * alpha)
    return img


# ----------------------------------------------------------------- banner
_BAN_W, _BAN_H = 812, 250   # 820 in the brief; 812 keeps edge + shadow inside x 950
_PURPLE = ((0, (118, 56, 196)), (0.45, (66, 30, 136)), (1, (24, 28, 96)))
_GOLD_RIM = ((0, (255, 246, 180)), (0.35, (255, 205, 70)), (0.7, (230, 150, 30)), (1, (160, 90, 16)))


def _draw_banner(img, ov, k, t):
    cx, cy = (float(v) for v in ov.get('xy', (540, 1250)))
    title = str(ov.get('title', 'PIRATE TOKEN')).upper()
    sub = ov.get('sub', '1 IN 137,500')
    W = min(812.0, float(ov.get('width', _BAN_W)))
    H = _BAN_H
    base, (ox, oy), inner = _panel(W, H, 46, k, body=_PURPLE, rim=_GOLD_RIM, rim_w=10, edge=(40, 16, 6),
                                   edge_w=3, dy=14, m=40, sh_inset=10)
    c = base.copy()

    def P(x, y):
        return ox + x * k, oy + y * k
    # shine sweep across the body, first at 0.35 s, then every 2.4 s
    if t > 0.35:
        u = ((t - 0.35) % 2.4) / 0.75
        if u < 1.0:
            band = _shine_band(c.height, int(0.22 * c.width))
            lay = Image.new('L', c.size, 0)
            x = int(-band.width + u * (c.width + band.width))
            lay.paste(band, (x, 0))
            lay = ImageChops.multiply(lay, inner)
            c.paste((255, 255, 255, 255), (0, 0), lay)
    # corner twinkles
    for i, (fx, fy) in enumerate(((30, 30), (W - 30, 30), (W - 30, H - 30), (30, H - 30))):
        ph = (t * 1.1 + i * 0.27) % 1.0
        R = 22 * k * max(0.0, math.sin(ph * math.pi)) ** 1.5
        if t > 0.2 + 0.08 * i:
            px_, py_ = P(fx, fy)
            _paste_twinkle(c, px_, py_, R)

    if sub is None or str(sub) == '':
        coin = _coin_icon(112, k, bones=True)
        _put_c(c, coin, *P(W / 2.0, 6))
        tpx = _fit(title, 104, W - 120, k)
        _put_text(c, _text_spr(title, tpx, k, fill=WHITE, outline=(44, 14, 84), sw=6.0 / tpx), *P(W / 2.0, 148))
    else:
        coin = _coin_icon(138, k, bones=True)
        _put_c(c, coin, *P(112, H / 2.0))
        tx = (206 + W - 36) / 2.0
        tpx = _fit(title, 66, W - 36 - 206 - 20, k)
        _put_text(c, _text_spr(title, tpx, k, fill=WHITE, outline=(44, 14, 84), sw=6.0 / tpx), *P(tx, 86))
        spx = _fit(str(sub), 88, W - 36 - 206 - 20, k)
        _put_text(c, _text_spr(str(sub), spx, k, grad=GOLD_TXT, outline=(60, 26, 6), sw=0.14), *P(tx, 176))

    pop = _ease_pop(t, 0.25, 1.9)
    alpha = float(ov.get('alpha', 1.0)) * _clamp(t / 0.06)
    return _blit(img, c, cx * k, cy * k, sx=pop, sy=pop, alpha=alpha)


# ----------------------------------------------------------------- entry point
_DRAW = {
    'counter': _draw_counter,
    'timer': _draw_timer,
    'toast': _draw_toast,
    'blocked': _draw_blocked,
    'banner': _draw_banner,
}


def draw(img, ov, g=0.0):
    """Draw ONE card dict onto a copy of img and return the RGB result (see module docstring)."""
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
    except Exception as e:          # never let a card kill a frame render
        print('cards: %s failed: %r' % (ov.get('kind'), e), file=sys.stderr)
        return out
