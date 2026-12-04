"""DEV copy of the new phone-battery overlay kinds (moved into overlay.py when stable)."""
import sys
sys.path.insert(0, '/home/user/xolefray/phone-battery')
from overlay import *  # noqa
from overlay import (_font, _clamp, _back, _out3, _rng, _seed, _blit, _Canvas, _vgrad, _transform,  # noqa
                     _mix, _lighter, _darker, _star_pts, _cache_get)
import overlay as _OV

# ======================================================================== PHONE BATTERY film additions
PH_YELLOW = (255, 204, 40)
PH_ORANGE = (255, 138, 28)
PH_NAVY = (14, 20, 52)
PH_RED = (240, 38, 54)
PH_VIOLET = (118, 84, 255)
LOWBATT_H = 280.0
PILL_H = 112.0
SLIDER_H = 150.0
BEZEL_T, BEZEL_RI = 46, 72
BEZEL_COL, BEZEL_RIM, BEZEL_IN, BEZEL_BG = (30, 32, 46), (96, 102, 130), (5, 5, 10), (9, 10, 22)

_NC = {}


def _ncache(bucket, key, fn, limit=200):
    """small per-kind caches (so many eye/spinner states never flush the big shared cache)."""
    d = _NC.get(bucket)
    if d is None:
        d = _NC[bucket] = {}
    v = d.get(key)
    if v is None:
        if len(d) >= limit:
            d.clear()
        v = fn()
        d[key] = v
    return v


def _band_push(cy, up, down, clip=True):
    """move a local card centre (ref px) out of the caption band; up/down = extent above/below cy."""
    if not clip:
        return cy
    top, bot = cy - up, cy + down
    if top < CAP_Y1 + 6 and bot > CAP_Y0 - 6:
        cy = cy + (CAP_Y1 + 6 - top) if cy >= CAP_CY else cy - (bot - (CAP_Y0 - 6))
    return cy


def _soft_shadow(cv, mask, dx, dy, blur, strength, col=(8, 6, 26)):
    sh = Image.new('L', cv.size, 0)
    sh.paste(mask, (int(dx), int(dy)))
    sh = sh.filter(ImageFilter.GaussianBlur(max(1, blur))).point(lambda v: int(v * strength))
    cv.paste(col + (255,), (0, 0), sh)


def _glow(cv, col, mask):
    """composite a solid colour through an L mask onto an RGBA canvas (no dark fringe on transparent areas)."""
    lay = Image.new('RGBA', cv.size, tuple(col[:3]) + (0,))
    lay.putalpha(mask)
    cv.alpha_composite(lay)


def _round_poly(d, pts, r, fill):
    """polygon grown by r with round joins."""
    d.polygon(pts, fill=fill)
    if r > 0.5:
        d.line(pts + [pts[0], pts[1]], fill=fill, width=max(1, int(2 * r)), joint='curve')
        for p in pts:
            d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=fill)


def _cap_of(f, ch='H'):
    return -f.getbbox(ch, anchor='ls')[1]


def _fit_font(text, px, maxw, weight=900, minpx=20):
    while px > minpx:
        f = _font(px, weight)
        if f.getlength(text) <= maxw:
            return f
        px -= 2
    return _font(minpx, weight)


def _tr_cached(bucket, key, spr, anc, sc, rot, limit=60):
    sc, rot = round(sc, 3), round(rot, 1)
    if abs(sc - 1) <= 1e-3 and abs(rot) <= 0.05:
        return spr, anc
    return _ncache(bucket, key + (sc, rot), lambda: _transform(spr, anc, sc, rot), limit)


def _pop(t, dur=0.30, s=2.4, start=0.0):
    """pop-in scale: start -> overshoot -> 1."""
    if t >= dur:
        return 1.0
    return start + (1 - start) * _back(t / dur, s)


# ----------------------------------------------------------------- glyphs (shared by pill / lowbatt)
def _rotp(cx, cy, r, ang):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    return lambda x, y: (cx + r * (x * ca - y * sa), cy + r * (x * sa + y * ca))


def _gl_battery(d, cx, cy, r, ic, ac):
    w, h = 1.46 * r, 0.84 * r
    x0, y0 = cx - w / 2 - 0.09 * r, cy - h / 2
    lw = 0.17 * r
    d.rounded_rectangle([x0 + w - 0.04 * r, cy - 0.21 * r, x0 + w + 0.17 * r, cy + 0.21 * r], 0.08 * r, fill=ic)
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], 0.22 * r, fill=ic)
    d.rounded_rectangle([x0 + lw, y0 + lw, x0 + w - lw, y0 + h - lw], 0.08 * r, fill=(255, 255, 255, 255))
    g = 0.08 * r
    d.rounded_rectangle([x0 + lw + g, y0 + lw + g, x0 + lw + g + (w - 2 * lw - 2 * g) * 0.4, y0 + h - lw - g],
                        0.05 * r, fill=ac)


def _gl_plane(d, cx, cy, r, ic, ac):
    R = _rotp(cx, cy, r, 45)
    fus = [R(0, -0.98), R(0.13, -0.84), R(0.14, 0.62), R(0.06, 0.86), R(-0.06, 0.86), R(-0.14, 0.62),
           R(-0.13, -0.84)]
    d.polygon(fus, fill=ic)
    for sgn in (-1, 1):
        d.polygon([R(sgn * 0.10, -0.30), R(sgn * 0.96, 0.16), R(sgn * 0.96, 0.34), R(sgn * 0.10, 0.10)], fill=ic)
        d.polygon([R(sgn * 0.08, 0.56), R(sgn * 0.44, 0.80), R(sgn * 0.44, 0.92), R(sgn * 0.08, 0.80)], fill=ic)
    rr = 0.13 * r
    p = R(0, -0.86)
    d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], fill=ic)


def _gl_rotate(d, cx, cy, r, ic, ac):
    # landscape phone + curved arrow above it
    w, h = 1.22 * r, 0.70 * r
    py = cy + 0.26 * r
    lw = 0.15 * r
    d.rounded_rectangle([cx - w / 2, py - h / 2, cx + w / 2, py + h / 2], 0.16 * r, fill=ic)
    d.rounded_rectangle([cx - w / 2 + lw, py - h / 2 + lw, cx + w / 2 - lw, py + h / 2 - lw], 0.06 * r, fill=ac)
    ar = 0.86 * r
    acy = cy + 0.30 * r
    d.arc([cx - ar, acy - ar, cx + ar, acy + ar], 205, 318, fill=ic, width=max(1, int(0.16 * r)))
    a = math.radians(318)
    ex, ey = cx + ar * math.cos(a), acy + ar * math.sin(a)
    tx, ty = -math.sin(a), math.cos(a)                    # tangent (clockwise)
    nx, ny = math.cos(a), math.sin(a)
    L = 0.36 * r
    d.polygon([(ex + tx * L * 0.9, ey + ty * L * 0.9), (ex + nx * L * 0.62 - tx * L * 0.2, ey + ny * L * 0.62 - ty * L * 0.2),
               (ex - nx * L * 0.62 - tx * L * 0.2, ey - ny * L * 0.62 - ty * L * 0.2)], fill=ic)
    a0 = math.radians(205)
    sx, sy = cx + ar * math.cos(a0), acy + ar * math.sin(a0)
    q = 0.08 * r
    d.ellipse([sx - q, sy - q, sx + q, sy + q], fill=ic)


def _gl_lock(d, cx, cy, r, ic, ac):
    sw = 0.2 * r
    d.arc([cx - 0.46 * r, cy - 0.98 * r, cx + 0.46 * r, cy - 0.06 * r], 180, 360, fill=ic, width=max(1, int(sw)))
    d.rectangle([cx - 0.46 * r, cy - 0.52 * r, cx - 0.46 * r + sw, cy - 0.1 * r], fill=ic)
    d.rectangle([cx + 0.46 * r - sw, cy - 0.52 * r, cx + 0.46 * r, cy - 0.1 * r], fill=ic)
    d.rounded_rectangle([cx - 0.7 * r, cy - 0.22 * r, cx + 0.7 * r, cy + 0.86 * r], 0.2 * r, fill=ic)
    d.ellipse([cx - 0.14 * r, cy + 0.08 * r, cx + 0.14 * r, cy + 0.36 * r], fill=ac)
    d.rectangle([cx - 0.06 * r, cy + 0.24 * r, cx + 0.06 * r, cy + 0.58 * r], fill=ac)


def _gl_bolt(d, cx, cy, r, ic, ac):
    pts = [(0.22, -1.0), (-0.58, 0.14), (-0.06, 0.14), (-0.24, 1.0), (0.6, -0.2), (0.06, -0.2)]
    P = [(cx + x * r * 0.92, cy + y * r * 0.92) for x, y in pts]
    _round_poly(d, P, 0.1 * r, ic)
    P2 = [(cx + x * r * 0.74, cy + y * r * 0.74 + 0.0) for x, y in pts]
    d.polygon(P2, fill=ac)


_GLYPHS = {'battery': _gl_battery, 'plane': _gl_plane, 'rotate': _gl_rotate, 'lock': _gl_lock, 'bolt': _gl_bolt}
_PILL_COLS = {'battery': PH_YELLOW, 'plane': PH_ORANGE, 'rotate': (110, 196, 255), 'lock': (236, 236, 244),
              'bolt': (88, 226, 104), None: PH_YELLOW}


# ----------------------------------------------------------------- frosted-glass helper
def _frost(img, mask, x, y, k, blur=12, a=1.0):
    """blur the picture under mask (output px at x, y): cheap frosted glass."""
    x, y = int(round(x)), int(round(y))
    w, h = mask.size
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(img.width, x + w), min(img.height, y + h)
    if x1 - x0 < 4 or y1 - y0 < 4:
        return
    reg = img.crop((x0, y0, x1, y1))
    f = 4
    sm = reg.resize((max(1, (x1 - x0) // f), max(1, (y1 - y0) // f)), Image.BILINEAR)
    sm = sm.filter(ImageFilter.GaussianBlur(max(1.0, blur * k / f)))
    big = sm.resize(reg.size, Image.BILINEAR)
    m = mask.crop((x0 - x, y0 - y, x1 - x, y1 - y))
    if a < 0.999:
        m = m.point(lambda v: int(v * a))
    img.paste(big, (x0, y0), m)


# ----------------------------------------------------------------- lowbatt (system alert card)
def _warn_triangle(d, cv, cx, cy, s, size=1.0):
    """rounded yellow warning triangle with '!' centred at (cx, cy) (canvas px); size 1 = 150 wide."""
    hw, hh = 66 * s * size, 58 * s * size
    pts = [(cx, cy - hh), (cx + hw, cy + hh), (cx - hw, cy + hh)]
    _round_poly(d, pts, 17 * s * size, INK + (255,))
    m = Image.new('L', cv.size, 0)
    _round_poly(ImageDraw.Draw(m), pts, 9 * s * size, 255)
    cv.paste(_vgrad(cv.size, [(0, (255, 236, 120)), (0.55, PH_YELLOW), (1, (240, 160, 10))], cy - hh, cy + hh),
             (0, 0), m)
    # '!'
    bw0, bw1 = 11 * s * size, 7.5 * s * size
    yt, yb = cy - hh + 40 * s * size, cy + hh - 40 * s * size
    _round_poly(d, [(cx - bw0, yt), (cx + bw0, yt), (cx + bw1, yb), (cx - bw1, yb)], 3 * s * size, INK + (255,))
    rr = 10.5 * s * size
    dy = cy + hh - 19 * s * size
    d.ellipse([cx - rr, dy - rr, cx + rr, dy + rr], fill=INK + (255,))


def _lowbatt_sprite(pct, width, ks):
    def calc():
        SS = 2
        s = ks * SS
        W, H = float(width), LOWBATT_H
        m = 40.0
        cw, ch = int(math.ceil((W + 2 * m) * s)), int(math.ceil((H + 2 * m) * s))
        P = lambda v: (m + v) * s
        x0, y0, x1, y1 = P(0), P(0), P(W), P(H)
        R = 56 * s
        cv = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
        card = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(card).rounded_rectangle([x0, y0, x1, y1], R, fill=255)
        _soft_shadow(cv, card, 0, 16 * s, 16 * s, 0.6)
        d = ImageDraw.Draw(cv)
        e = 6 * s
        d.rounded_rectangle([x0 - e, y0 - e, x1 + e, y1 + e], R + e, fill=INK + (255,))
        body = _vgrad((cw, ch), [(0, (255, 255, 255)), (1, (232, 234, 248))], y0, y1).convert('RGBA')
        body.putalpha(card.point(lambda v: int(v * 0.84)))
        cv.paste(body, (0, 0), card)
        # yellow warning strip across the top of the card
        strip = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(strip).rectangle([x0, y0, x1, y0 + 12 * s], fill=255)
        cv.paste(PH_YELLOW + (255,), (0, 0), ImageChops.multiply(strip, card))
        # soft yellow glow behind the triangle
        tcx, tcy = P(28 + 72), P(28 + 74)
        gl = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(gl).ellipse([tcx - 95 * s, tcy - 85 * s, tcx + 95 * s, tcy + 85 * s], fill=150)
        gl = ImageChops.multiply(gl.filter(ImageFilter.GaussianBlur(26 * s)), card)
        cv.paste((255, 226, 90, 255), (0, 0), gl)
        _warn_triangle(d, cv, tcx, tcy, s)
        # text column
        colx = 196.0
        colw = (W - colx - 30) * s
        ft = _fit_font('Low Battery', 70 * s, colw, 900)
        line_a, line_b = '%d%%' % pct, ' battery remaining'
        f2 = _fit_font(line_a + line_b, 40 * s, colw, 800)
        capt, cap2 = _cap_of(ft), _cap_of(f2)
        gap = 26 * s
        top = P(28) + (144 * s - (capt + gap + cap2)) / 2
        bt = top + capt
        b2 = bt + gap + cap2
        d.text((P(colx), bt), 'Low Battery', font=ft, fill=(26, 22, 44, 255), anchor='ls')
        d.text((P(colx), b2), line_a, font=f2, fill=(224, 30, 50, 255), anchor='ls')
        d.text((P(colx) + f2.getlength(line_a), b2), line_b, font=f2, fill=(84, 84, 108, 255), anchor='ls')
        # dismiss button
        bx0, by0, bx1, by1 = P(28), P(188), P(W - 28), P(H - 26)
        br = (by1 - by0) / 2
        d.rounded_rectangle([bx0 - 5 * s, by0 - 5 * s, bx1 + 5 * s, by1 + 5 * s], br + 5 * s, fill=INK + (255,))
        bm = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(bm).rounded_rectangle([bx0, by0, bx1, by1], br, fill=255)
        cv.paste(_vgrad((cw, ch), [(0, (255, 232, 110)), (0.5, PH_YELLOW), (1, (236, 168, 16))], by0, by1), (0, 0), bm)
        gm = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(gm).rounded_rectangle([bx0 + br * 0.6, by0 + 6 * s, bx1 - br * 0.6, by0 + 16 * s], 5 * s,
                                             fill=110)
        cv.paste((255, 255, 255, 255), (0, 0), gm)
        fb = _font(44 * s, 900)
        d.text(((bx0 + bx1) / 2, (by0 + by1) / 2 + _cap_of(fb) / 2), 'OK', font=fb, fill=INK + (255,), anchor='ms')
        out = cv.reduce(SS)
        mk = card.reduce(SS)
        return out, mk, ((m + W / 2) * ks, (m + H / 2) * ks)
    return _ncache('lowbatt', (pct, width, round(ks, 4)), calc, 12)


def _draw_lowbatt(img, o, k):
    t = float(o.get('t', 0.0))
    if t < 0:
        return img
    pct = int(round(float(o.get('pct', 20))))
    width = min(860.0, max(480.0, float(o.get('width', 760))))
    cx, cy = o.get('xy', (520, 310))
    clip = o.get('clip_band', True)
    cy = _band_push(cy, LOWBATT_H / 2 + 8, LOWBATT_H / 2 + 30, clip)
    cx = min(max(cx, 20 + width / 2), 1060 - width / 2)
    spr, mk, anc = _lowbatt_sprite(pct, width, k)
    sc = _pop(t, 0.34, 2.6, 0.3)
    rot = -4.0 * math.exp(-6.0 * t) * math.sin(2 * math.pi * 2.6 * t) if t < 0.9 else 0.0
    dy = -36.0 * (1 - _out3(t / 0.22)) if t < 0.22 else 0.0
    a = o.get('alpha', 1.0) * _clamp(t / 0.06)
    if a <= 0.01:
        return img
    key = (pct, width, round(k, 4))
    s2, (ax, ay) = _tr_cached('lbtr', key, spr, anc, sc, rot)
    m2, _ = _tr_cached('lbtrm', key, mk, anc, sc, rot)
    x, y = cx * k - ax, (cy + dy) * k - ay
    _frost(img, m2, x, y, k, 14, a)
    return _blit(img, s2, x, y, clip, a)


# ----------------------------------------------------------------- pill (status capsule)
def _pill_sprite(text, icon, color, ks):
    def calc():
        SS = 2
        s = ks * SS
        H = PILL_H
        f = _font(66 * s, 900)
        tw = f.getlength(text) / s
        has = icon in _GLYPHS
        icw = 92.0 if has else 0.0
        padl, padr = (12.0 if has else 48.0), 46.0
        W = padl + icw + (18.0 if has else 0.0) + tw + padr
        m = 32.0
        cw, ch = int(math.ceil((W + 2 * m) * s)), int(math.ceil((H + 2 * m) * s))
        P = lambda v: (m + v) * s
        x0, y0, x1, y1 = P(0), P(0), P(W), P(H)
        R = H / 2 * s
        cv = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
        mk = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(mk).rounded_rectangle([x0, y0, x1, y1], R, fill=255)
        _soft_shadow(cv, mk, 0, 12 * s, 11 * s, 0.6)
        d = ImageDraw.Draw(cv)
        e = 6 * s
        d.rounded_rectangle([x0 - e, y0 - e, x1 + e, y1 + e], R + e, fill=INK + (255,))
        cv.paste(_vgrad((cw, ch), [(0, _lighter(color, 0.5)), (0.45, color), (1, _darker(color, 0.14))], y0, y1),
                 (0, 0), mk)
        gm = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(gm).rounded_rectangle([x0 + R * 0.7, y0 + 9 * s, x1 - R * 0.7, y0 + 24 * s], 7 * s, fill=105)
        cv.paste((255, 255, 255, 255), (0, 0), gm)
        if has:
            icx, icy, ir = P(padl + icw / 2), P(H / 2), 41 * s
            d.ellipse([icx - ir - 5 * s, icy - ir - 5 * s, icx + ir + 5 * s, icy + ir + 5 * s], fill=INK + (255,))
            d.ellipse([icx - ir, icy - ir, icx + ir, icy + ir], fill=(255, 255, 255, 255))
            acc = color if icon != 'lock' else (255, 255, 255)
            _GLYPHS[icon](d, icx, icy, 31 * s, INK + (255,), _darker(acc, 0.05) + (255,))
        tx = P(padl + icw + (18.0 if has else 0.0))
        d.text((tx, P(H / 2) + _cap_of(f) / 2), text, font=f, fill=INK + (255,), anchor='ls')
        out = cv.reduce(SS)
        return out, ((m + W / 2) * ks, (m + H / 2) * ks), W
    return _ncache('pill', (text, icon, tuple(color), round(ks, 4)), calc, 24)


def _draw_pill(img, o, k):
    t = float(o.get('t', 0.0))
    if t < 0:
        return img
    icon = o.get('icon', 'battery')
    color = tuple(int(c) for c in (o.get('color') or _PILL_COLS.get(icon, PH_YELLOW)))
    text = str(o.get('text', 'LOW POWER MODE'))
    scale = float(o.get('scale', 1.0))
    if scale <= 0.05:
        return img
    spr, anc, W = _pill_sprite(text, icon, color, k * scale)
    cx, cy = o.get('xy', (520, 300))
    clip = o.get('clip_band', True)
    cy = _band_push(cy, PILL_H / 2 * scale + 8, PILL_H / 2 * scale + 26, clip)
    sc = _pop(t, 0.30, 1.8, 0.0)
    if sc <= 0.03:
        return img
    rot = 5.0 * math.exp(-6.5 * t) * math.sin(2 * math.pi * 3.0 * t) if t < 0.8 else 0.0
    s2, (ax, ay) = _tr_cached('pilltr', (text, icon, color, round(k * scale, 4)), spr, anc, sc, rot)
    a = o.get('alpha', 1.0) * _clamp(t / 0.05)
    return _blit(img, s2, cx * k - ax, cy * k - ay, clip, a)


# ----------------------------------------------------------------- slider (screen brightness)
def _sun_glyph(d, cx, cy, r, s, col, n=8, ray=0.62, rw=0.30):
    """chunky sun: disc + n rounded rays (outlined)."""
    for layer in (0, 1):
        c = INK + (255,) if layer == 0 else col + (255,)
        e = 4.0 * s if layer == 0 else 0.0
        w = r * rw + 2 * e
        for i in range(n):
            a = 2 * math.pi * i / n - math.pi / 2
            p0 = (cx + r * 1.32 * math.cos(a), cy + r * 1.32 * math.sin(a))
            p1 = (cx + r * (1.32 + ray) * math.cos(a), cy + r * (1.32 + ray) * math.sin(a))
            d.line([p0, p1], fill=c, width=max(1, int(w)))
            for p in (p0, p1):
                d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=c)
        d.ellipse([cx - r - e, cy - r - e, cx + r + e, cy + r + e], fill=c)
    d.ellipse([cx - r * 0.55, cy - r * 0.62, cx - r * 0.05, cy - r * 0.2], fill=_lighter(col, 0.6) + (255,))


def _slider_geom(width):
    W, H = float(width), SLIDER_H
    tx0, tx1 = 128.0, W - 146.0
    return W, H, tx0, tx1, 46.0, 42.0      # track ends, track height, knob radius


def _slider_base(width, ks):
    def calc():
        SS = 2
        s = ks * SS
        W, H, tx0, tx1, th, kr = _slider_geom(width)
        m = 34.0
        cw, ch = int(math.ceil((W + 2 * m) * s)), int(math.ceil((H + 2 * m) * s))
        P = lambda v: (m + v) * s
        x0, y0, x1, y1 = P(0), P(0), P(W), P(H)
        R = H / 2 * s
        cv = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
        mk = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(mk).rounded_rectangle([x0, y0, x1, y1], R, fill=255)
        _soft_shadow(cv, mk, 0, 12 * s, 12 * s, 0.55)
        d = ImageDraw.Draw(cv)
        e = 6 * s
        d.rounded_rectangle([x0 - e, y0 - e, x1 + e, y1 + e], R + e, fill=INK + (255,))
        body = _vgrad((cw, ch), [(0, (58, 66, 120)), (1, (26, 30, 66))], y0, y1).convert('RGBA')
        body.putalpha(mk.point(lambda v: int(v * 0.86)))
        cv.paste(body, (0, 0), mk)
        rim = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(rim).rounded_rectangle([x0 + 3 * s, y0 + 3 * s, x1 - 3 * s, y1 - 3 * s], R - 3 * s,
                                              outline=150, width=max(1, int(3 * s)))
        cv.paste((255, 255, 255, 255), (0, 0), rim)
        # small dim sun left, big bright sun right
        _sun_glyph(d, P(66), P(H / 2), 15 * s, s, (205, 196, 150), n=8, ray=0.55, rw=0.36)
        _sun_glyph(d, P(W - 72), P(H / 2), 24 * s, s, (255, 222, 60), n=8, ray=0.62, rw=0.30)
        # empty track
        cy = P(H / 2)
        d.rounded_rectangle([P(tx0) - 5 * s, cy - th / 2 * s - 5 * s, P(tx1) + 5 * s, cy + th / 2 * s + 5 * s],
                            (th / 2 + 5) * s, fill=INK + (255,))
        d.rounded_rectangle([P(tx0), cy - th / 2 * s, P(tx1), cy + th / 2 * s], th / 2 * s, fill=(70, 76, 116, 255))
        d.rounded_rectangle([P(tx0) + 10 * s, cy + 8 * s, P(tx1) - 10 * s, cy + th / 2 * s - 6 * s], 6 * s,
                            fill=(56, 60, 96, 255))
        out = cv.reduce(SS)
        return out, ((m + W / 2) * ks, (m + H / 2) * ks), m
    return _ncache('slbase', (width, round(ks, 4)), calc, 8)


def _slider_sprite(width, ks, value, kdx):
    def calc():
        base, anc, m = _slider_base(width, ks)
        W, H, tx0, tx1, th, kr = _slider_geom(width)
        SS = 2
        s = ks * SS
        cv = Image.new('RGBA', (base.width * SS, base.height * SS), (0, 0, 0, 0))
        d = ImageDraw.Draw(cv)
        P = lambda v: (m + v) * s
        cy = P(H / 2)
        v = _clamp(value)
        kx = tx0 + kr * 0.35 + (tx1 - tx0 - kr * 0.7) * v + kdx
        kx = min(max(kx, tx0 + 6), tx1 - 6)
        # fill: warm white -> sunny yellow, brighter the higher the value
        if kx - tx0 > 2:
            fm = Image.new('L', cv.size, 0)
            ImageDraw.Draw(fm).rounded_rectangle([P(tx0), cy - th / 2 * s, P(kx), cy + th / 2 * s], th / 2 * s,
                                                 fill=255)
            hot = _mix((214, 200, 150), (255, 228, 70), v)
            cv.paste(_vgrad(cv.size, [(0, (255, 255, 250)), (0.5, _lighter(hot, 0.35)), (1, hot)],
                            cy - th / 2 * s, cy + th / 2 * s), (0, 0), fm)
            gm = Image.new('L', cv.size, 0)
            ImageDraw.Draw(gm).rounded_rectangle([P(tx0) + 12 * s, cy - th / 2 * s + 6 * s, max(P(tx0) + 13 * s,
                                                  P(kx) - 12 * s), cy - th / 2 * s + 13 * s], 4 * s, fill=170)
            cv.paste((255, 255, 255, 255), (0, 0), gm)
        # knob with a soft shadow
        kxp = P(kx)
        sh = Image.new('L', cv.size, 0)
        ImageDraw.Draw(sh).ellipse([kxp - kr * s, cy - kr * s + 8 * s, kxp + kr * s, cy + kr * s + 8 * s], fill=150)
        sh = sh.filter(ImageFilter.GaussianBlur(7 * s))
        cv.paste((6, 4, 20, 255), (0, 0), sh)
        d.ellipse([kxp - kr * s - 6 * s, cy - kr * s - 6 * s, kxp + kr * s + 6 * s, cy + kr * s + 6 * s],
                  fill=INK + (255,))
        km = Image.new('L', cv.size, 0)
        ImageDraw.Draw(km).ellipse([kxp - kr * s, cy - kr * s, kxp + kr * s, cy + kr * s], fill=255)
        cv.paste(_vgrad(cv.size, [(0, (255, 255, 255)), (1, (214, 218, 236))], cy - kr * s, cy + kr * s), (0, 0), km)
        d.ellipse([kxp - kr * 0.55 * s, cy - kr * 0.72 * s, kxp - kr * 0.05 * s, cy - kr * 0.3 * s],
                  fill=(255, 255, 255, 255))
        out = base.copy()
        out.alpha_composite(cv.reduce(SS))
        return out, anc
    return _ncache('slider', (width, round(ks, 4), round(value, 3), round(kdx, 1)), calc, 40)


def _draw_slider(img, o, k):
    t = float(o.get('t', 0.0))
    if t < 0:
        return img
    width = min(860.0, max(420.0, float(o.get('width', 720))))
    value = _clamp(float(o.get('value', 0.05)))
    shake = _clamp(float(o.get('shake', 0.0)), 0.0, 2.0)
    cx, cy = o.get('xy', (520, 330))
    clip = o.get('clip_band', True)
    cy = _band_push(cy, SLIDER_H / 2 + 8, SLIDER_H / 2 + 26, clip)
    dx = dy = rot = kdx = 0.0
    if shake > 0:
        dx = shake * 7.0 * (math.sin(2 * math.pi * 23 * t) + 0.5 * math.sin(2 * math.pi * 37 * t + 1.1))
        dy = shake * 4.0 * math.sin(2 * math.pi * 29 * t + 0.4)
        rot = shake * 1.4 * math.sin(2 * math.pi * 13 * t + 0.9)
        kdx = shake * 6.0 * math.sin(2 * math.pi * 31 * t + 2.0)
    spr, anc = _slider_sprite(width, k, value, kdx)
    sc = _pop(t, 0.30, 2.4, 0.2)
    rr = round(rot * 2) / 2.0
    if abs(sc - 1) > 1e-3 or abs(rr) > 0.05:
        spr, anc = _transform(spr, anc, round(sc, 3), rr)
    a = o.get('alpha', 1.0) * _clamp(t / 0.05)
    return _blit(img, spr, (cx + dx) * k - anc[0], (cy + dy) * k - anc[1], clip, a)


# ----------------------------------------------------------------- scope (telescope view)
def _scope_outer(size, rp):
    """L mask 2W x 2H: 255 outside a circle of radius rp centred at (W, H)."""
    def calc():
        W, H = size
        m = Image.new('L', (2 * W, 2 * H), 255)
        ImageDraw.Draw(m).ellipse([W - rp, H - rp, W + rp, H + rp], fill=0)
        return m
    return _ncache('scopehole', (size, rp), calc, 3)


def _scope_navy(size):
    return _ncache('scopenavy', size, lambda: _vgrad(size, [(0, (22, 30, 72)), (0.5, (14, 20, 52)),
                                                            (1, (10, 14, 40))]), 3)


def _scope_ring(r, k):
    def calc():
        SS = 2
        s = k * SS
        ring = 40.0
        mg = 70.0
        n = int(math.ceil(2 * (r + ring + mg) * s))
        c = n / 2.0
        cv = Image.new('RGBA', (n, n), (0, 0, 0, 0))
        d = ImageDraw.Draw(cv)

        def E(rad):
            return [c - rad, c - rad, c + rad, c + rad]
        # faint blue rim-light halo just outside the ring
        hal = Image.new('L', (n, n), 0)
        ImageDraw.Draw(hal).ellipse(E((r + ring + 26) * s), fill=90)
        ImageDraw.Draw(hal).ellipse(E((r + ring) * s), fill=0)
        hal = hal.filter(ImageFilter.GaussianBlur(18 * s))
        _glow(cv, (90, 120, 200), hal)
        # lens vignette inside the circle
        vg = Image.new('L', (n, n), 0)
        ImageDraw.Draw(vg).ellipse(E((r + 20) * s), fill=255)
        ImageDraw.Draw(vg).ellipse(E((r - 26) * s), fill=0)
        vg = vg.filter(ImageFilter.GaussianBlur(26 * s))
        inside = Image.new('L', (n, n), 0)
        ImageDraw.Draw(inside).ellipse(E(r * s), fill=255)
        cv.paste((8, 12, 34, 255), (0, 0), ImageChops.multiply(vg.point(lambda v: int(v * 0.85)), inside))
        # brass ring
        om = Image.new('L', (n, n), 0)
        ImageDraw.Draw(om).ellipse(E((r + ring + 6) * s), fill=255)
        ImageDraw.Draw(om).ellipse(E((r - 3) * s), fill=0)
        cv.paste(INK + (255,), (0, 0), om)
        am = Image.new('L', (n, n), 0)
        ImageDraw.Draw(am).ellipse(E((r + ring) * s), fill=255)
        ImageDraw.Draw(am).ellipse(E(r * s), fill=0)
        cv.paste(_vgrad((n, n), [(0, (255, 236, 160)), (0.25, (236, 186, 80)), (0.55, (196, 136, 44)),
                                 (0.8, (150, 96, 30)), (1, (110, 66, 20))], c - (r + ring) * s, c + (r + ring) * s),
                 (0, 0), am)
        # groove + highlight arc
        d.ellipse(E((r + ring * 0.52) * s), outline=(120, 74, 22, 255), width=max(1, int(3 * s)))
        d.arc(E((r + ring * 0.78) * s), 196, 262, fill=(255, 246, 200, 255), width=max(1, int(4 * s)))
        d.arc(E((r + ring * 0.25) * s), 20, 70, fill=(255, 224, 140, 255), width=max(1, int(3 * s)))
        # rivets
        for i in range(8):
            a = math.radians(22.5 + 45 * i)
            px, py = c + (r + ring * 0.52) * s * math.cos(a), c + (r + ring * 0.52) * s * math.sin(a)
            rr = 7 * s
            d.ellipse([px - rr - 2 * s, py - rr - 2 * s, px + rr + 2 * s, py + rr + 2 * s], fill=(70, 40, 10, 255))
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=(222, 170, 70, 255))
            d.ellipse([px - rr * 0.6, py - rr * 0.7, px, py - rr * 0.1], fill=(255, 244, 196, 255))
        d.ellipse(E(r * s), outline=INK + (255,), width=max(1, int(6 * s)))
        # glass highlight (soft crescent upper-left) + a small second glint
        gl = Image.new('L', (n, n), 0)
        gd = ImageDraw.Draw(gl)
        gd.arc(E(r * 0.84 * s), 198, 246, fill=255, width=max(1, int(24 * s)))
        gd.arc(E(r * 0.84 * s), 254, 262, fill=255, width=max(1, int(24 * s)))
        gl = gl.filter(ImageFilter.GaussianBlur(5 * s)).point(lambda v: int(v * 0.26))
        _glow(cv, (255, 255, 255), gl)
        # tick marks: majors at N/E/S/W, minors every 10 deg, faint centre crosshair
        tk = Image.new('L', (n, n), 0)
        td = ImageDraw.Draw(tk)
        for i in range(36):
            a = math.radians(i * 10)
            major = i % 9 == 0
            r0 = (r - 12) * s
            r1 = (r - (52 if major else 26)) * s
            td.line([(c + r0 * math.cos(a), c + r0 * math.sin(a)), (c + r1 * math.cos(a), c + r1 * math.sin(a))],
                    fill=200 if major else 120, width=max(1, int((6 if major else 3) * s)))
        for a in (0, 90, 180, 270):
            ar = math.radians(a)
            r0, r1 = 34 * s, 78 * s
            td.line([(c + r0 * math.cos(ar), c + r0 * math.sin(ar)), (c + r1 * math.cos(ar), c + r1 * math.sin(ar))],
                    fill=95, width=max(1, int(4 * s)))
        td.ellipse([c - 5 * s, c - 5 * s, c + 5 * s, c + 5 * s], fill=95)
        _glow(cv, (236, 244, 255), tk)
        out = cv.reduce(SS)
        return out, out.width / 2.0
    return _ncache('scopering', (round(r, 1), round(k, 4)), calc, 6)


def _draw_scope(img, o, k):
    cx, cy = o.get('xy', (540, 960))
    r = max(60.0, float(o.get('r', 430)))
    r = round(r / 2.0) * 2.0
    W, H = img.size
    rp = int(round(r * k))
    hole = _scope_outer((W, H), rp)
    ox, oy = int(round(W - cx * k)), int(round(H - cy * k))
    m = hole.crop((ox, oy, ox + W, oy + H))
    a = o.get('alpha', 1.0)
    if a < 0.999:
        m = m.point(lambda v: int(v * a))
    img.paste(_scope_navy((W, H)), (0, 0), m)
    ring, c = _scope_ring(r, k)
    return _blit(img, ring, cx * k - c, cy * k - c, False, a)


# ----------------------------------------------------------------- bezel (phone frame)
def _bezel_corner(P, rim, th, inl, sh):
    def calc():
        SS = 4
        n = P * SS
        cv = Image.new('RGBA', (n, n), BEZEL_BG + (255,))
        d = ImageDraw.Draw(cv)

        def disc(rad, col):
            d.ellipse([n - rad, n - rad, n + rad, n + rad], fill=col)
        disc(n, BEZEL_RIM + (255,))
        disc(n - rim * SS, BEZEL_COL + (255,))
        ri = (P - th) * SS
        disc(ri + inl * SS, BEZEL_IN + (255,))
        for j in range(sh):
            disc(ri - j * SS, (0, 0, 0, int(130 * (1 - j / float(sh)) ** 2)))
        disc(ri - sh * SS, (0, 0, 0, 0))
        return cv.reduce(SS)
    return _ncache('bezcorner', (P, rim, th, inl, sh), calc, 64)


def _camdot(rp):
    def calc():
        SS = 4
        n = int(rp * 2 + 4) * SS
        c = n / 2
        cv = Image.new('RGBA', (n, n), (0, 0, 0, 0))
        d = ImageDraw.Draw(cv)
        R = rp * SS
        d.ellipse([c - R, c - R, c + R, c + R], fill=(62, 66, 86, 255))
        d.ellipse([c - R * 0.72, c - R * 0.72, c + R * 0.72, c + R * 0.72], fill=(4, 4, 10, 255))
        d.ellipse([c - R * 0.36, c - R * 0.36, c + R * 0.36, c + R * 0.36], fill=(30, 40, 90, 255))
        d.ellipse([c - R * 0.42, c - R * 0.5, c - R * 0.05, c - R * 0.15], fill=(150, 176, 255, 255))
        return cv.reduce(SS)
    return _ncache('camdot', rp, calc, 16)


def _fillbox(img, box, col, a=255):
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(img.width, x1), min(img.height, y1)
    if x1 <= x0 or y1 <= y0 or a <= 0:
        return
    if a >= 255:
        img.paste(col, (x0, y0, x1, y1))
    else:
        img.paste(col, (x0, y0, x1, y1), Image.new('L', (x1 - x0, y1 - y0), int(a)))


def _bezel_paint(img, kk, k):
    e = _back(kk, 1.0)
    s = 1.0 + 0.30 * (1.0 - e)
    W, H = img.size
    cx, cy = W / 2.0, H / 2.0
    sk = s * k
    ox0, ox1 = int(round(cx - cx * s)), int(round(cx + cx * s))
    oy0, oy1 = int(round(cy - cy * s)), int(round(cy + cy * s))
    th = max(2, int(round(BEZEL_T * sk)))
    rim = max(1, int(round(4 * sk)))
    inl = max(1, int(round(4 * sk)))
    sh = max(1, int(round(16 * sk)))
    P = max(th + 2, int(round((BEZEL_T + BEZEL_RI) * sk)))
    if ox0 + th >= W / 2 or oy0 + th >= H / 2:
        return img
    if s < 1.0:
        for b in ((0, 0, W, oy0), (0, oy1, W, H), (0, oy0, ox0, oy1), (ox1, oy0, W, oy1)):
            _fillbox(img, b, BEZEL_BG)
    for d0, d1, col in ((0, rim, BEZEL_RIM), (rim, th - inl, BEZEL_COL), (th - inl, th, BEZEL_IN)):
        _fillbox(img, (ox0 + P, oy0 + d0, ox1 - P, oy0 + d1), col)
        _fillbox(img, (ox0 + P, oy1 - d1, ox1 - P, oy1 - d0), col)
        _fillbox(img, (ox0 + d0, oy0 + P, ox0 + d1, oy1 - P), col)
        _fillbox(img, (ox1 - d1, oy0 + P, ox1 - d0, oy1 - P), col)
    for j in range(sh):
        a = int(130 * (1 - j / float(sh)) ** 2)
        if a <= 0:
            continue
        d0, d1 = th + j, th + j + 1
        _fillbox(img, (ox0 + P, oy0 + d0, ox1 - P, oy0 + d1), (0, 0, 0), a)
        _fillbox(img, (ox0 + P, oy1 - d1, ox1 - P, oy1 - d0), (0, 0, 0), a)
        _fillbox(img, (ox0 + d0, oy0 + P, ox0 + d1, oy1 - P), (0, 0, 0), a)
        _fillbox(img, (ox1 - d1, oy0 + P, ox1 - d0, oy1 - P), (0, 0, 0), a)
    tl = _bezel_corner(P, rim, th, inl, sh)
    tr = _ncache('bezc_tr', (P, rim, th, inl, sh), lambda: tl.transpose(Image.FLIP_LEFT_RIGHT), 64)
    bl = _ncache('bezc_bl', (P, rim, th, inl, sh), lambda: tl.transpose(Image.FLIP_TOP_BOTTOM), 64)
    br = _ncache('bezc_br', (P, rim, th, inl, sh), lambda: tl.transpose(Image.ROTATE_180), 64)
    for patch, x, y in ((tl, ox0, oy0), (tr, ox1 - P, oy0), (bl, ox0, oy1 - P), (br, ox1 - P, oy1 - P)):
        if x < W and y < H and x + P > 0 and y + P > 0:
            img.paste(patch, (x, y), patch)
    rp = max(2, int(round(13 * sk)))
    dot = _camdot(rp)
    img.paste(dot, (int(round(cx - dot.width / 2.0)), int(round(oy0 + th / 2.0 - dot.height / 2.0))), dot)
    return img


def _draw_bezel(img, o, k):
    kk = _clamp(float(o.get('k', 1.0)))
    if kk <= 0.0:
        return img
    a = o.get('alpha', 1.0)
    if a >= 0.999:
        return _bezel_paint(img, kk, k)
    if a <= 0.01:
        return img
    lay = _bezel_paint(img.copy(), kk, k)
    img.paste(Image.blend(img, lay, a))
    return img


# ----------------------------------------------------------------- tint / dim (full frame)
def _draw_tint(img, o, k):
    a = _clamp(float(o.get('alpha', 0.25)))
    q = int(round(a * 255))
    if q <= 0:
        return img
    col = tuple(int(c) for c in o.get('color', (255, 40, 50)))
    m = _ncache('tintmask', (img.size, q), lambda: Image.new('L', img.size, q), 8)
    img.paste(col, (0, 0) + img.size, m)
    return img


def _draw_dim(img, o, k):
    kk = max(0.12, min(1.0, float(o.get('k', 0.6))))
    kk = 1.0 - (1.0 - kk) * _clamp(float(o.get('alpha', 1.0)))
    q = int(round(kk * 1024))
    if q >= 1023:
        return img
    lut = _ncache('dimlut', q, lambda: [min(255, (i * q + 512) >> 10) for i in range(256)] * 3, 64)
    img.paste(img.point(lut))
    return img


def dim_flicker(t, strength=0.5, seed=0, rate=13.0, floor=0.12):
    """-> 'k' for a dim overlay: nervous screen-brightness flicker, pure function of t.
    strength 0 = steady, 1 = violent (frequent deep drops). Deterministic per (seed, step)."""
    st = _clamp(float(strength), 0.0, 1.0)
    if st <= 0:
        return 1.0
    i = int(math.floor(t * rate))
    rng = _rng('flicker', seed, i)
    u, v, w = rng.uniform(), rng.uniform(), rng.uniform()
    k = 1.0 - st * 0.22 * u                                  # constant small buzz
    if v < 0.18 + 0.45 * st:                                 # a drop this step
        k = 1.0 - st * (0.45 + 0.45 * w)
    k *= 1.0 - 0.06 * st * math.sin(2 * math.pi * 47 * t) ** 2
    return max(floor, min(1.0, k))


# ----------------------------------------------------------------- spinner
def _spinner_sprite(size, color, step, n, ks):
    def calc():
        SS = 3
        s = ks * SS
        R = size / 2.0
        mg = 0.25 * size
        N = int(math.ceil((size + 2 * mg) * s))
        c = N / 2.0
        lay = Image.new('RGBA', (N, N), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        rmax = 0.125 * size
        Rr = R - rmax
        ow = max(2.0, 0.042 * size)
        # faint dark track ring so the empty slots still read on any background
        tr = Rr * s
        d.ellipse([c - tr - rmax * 0.55 * s, c - tr - rmax * 0.55 * s, c + tr + rmax * 0.55 * s,
                   c + tr + rmax * 0.55 * s], outline=(10, 8, 30, 90), width=max(1, int(rmax * 1.1 * s)))
        for i in sorted(range(n), key=lambda j: -((step - j) % n)):      # tail first, head on top
            age = (step - i) % n
            u = age / float(n - 1)
            a = 2 * math.pi * i / n - math.pi / 2
            px, py = c + Rr * s * math.cos(a), c + Rr * s * math.sin(a)
            rr = rmax * (1.12 - 0.72 * u) * s
            if age >= int(0.75 * n):
                continue                                                  # gap behind the tail
            col = _lighter(color, 0.6) if age == 0 else _mix(color, _darker(color, 0.35), u)
            al = int(255 * (1.0 - 0.55 * u))
            d.ellipse([px - rr - ow * s, py - rr - ow * s, px + rr + ow * s, py + rr + ow * s], fill=INK + (al,))
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=col + (al,))
            if rr > 3 * s and age < 3:
                d.ellipse([px - rr * 0.55, py - rr * 0.6, px - rr * 0.05, py - rr * 0.15],
                          fill=(255, 255, 255, 255))
        lay = lay.reduce(SS)
        out = Image.new('RGBA', lay.size, (0, 0, 0, 0))
        sh = Image.new('L', lay.size, 0)
        sh.paste(lay.getchannel('A'), (0, int(0.04 * size * ks)))
        out.paste((6, 4, 22, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(max(1, 0.04 * size * ks)))
                  .point(lambda v: int(v * 0.55)))
        out.alpha_composite(lay)
        return out, (out.width / 2.0, out.height / 2.0)
    return _ncache('spinner', (size, tuple(color), step, n, round(ks, 4)), calc, 80)


def _draw_spinner(img, o, k):
    t = float(o.get('t', 0.0))
    if t < 0:
        return img
    size = max(30.0, float(o.get('size', 120)))
    color = tuple(int(c) for c in o.get('color', (255, 204, 40)))
    n = int(o.get('n', 10))
    rate = float(o.get('rate', 1.25))                    # turns per second
    step = int(math.floor(t * rate * n)) % n
    cx, cy = o.get('xy', (540, 1000))
    clip = o.get('clip_band', True)
    cy = _band_push(cy, size * 0.62, size * 0.66, clip)
    spr, anc = _spinner_sprite(size, color, step, n, k)
    sc = _pop(t, 0.22, 2.6, 0.0)
    if sc <= 0.03:
        return img
    if abs(sc - 1) > 1e-3:
        spr, anc = _transform(spr, anc, round(sc, 3), 0.0)
    return _blit(img, spr, cx * k - anc[0], cy * k - anc[1], clip, o.get('alpha', 1.0) * _clamp(t / 0.04))


# ----------------------------------------------------------------- timelapse (clock + "+6 h")
def _tl_geom(hours, ks):
    f = _font(80 * ks, 900)
    tw = f.getlength('+%d h' % int(hours)) / max(ks, 1e-6)
    W = 26.0 + 128.0 + 24.0 + tw + 40.0
    return W, 164.0


def _tl_base(hours, ks):
    def calc():
        SS = 2
        s = ks * SS
        W, H = _tl_geom(hours, ks)
        m = 32.0
        cw, ch = int(math.ceil((W + 2 * m) * s)), int(math.ceil((H + 2 * m) * s))
        P = lambda v: (m + v) * s
        x0, y0, x1, y1 = P(0), P(0), P(W), P(H)
        R = H / 2 * s
        cv = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
        mk = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(mk).rounded_rectangle([x0, y0, x1, y1], R, fill=255)
        _soft_shadow(cv, mk, 0, 12 * s, 12 * s, 0.55)
        d = ImageDraw.Draw(cv)
        e = 6 * s
        d.rounded_rectangle([x0 - e, y0 - e, x1 + e, y1 + e], R + e, fill=INK + (255,))
        body = _vgrad((cw, ch), [(0, (64, 72, 132)), (1, (26, 30, 70))], y0, y1).convert('RGBA')
        body.putalpha(mk.point(lambda v: int(v * 0.9)))
        cv.paste(body, (0, 0), mk)
        # clock face
        ccx, ccy, cr = P(26 + 64), P(H / 2), 60 * s
        d.ellipse([ccx - cr - 6 * s, ccy - cr - 6 * s, ccx + cr + 6 * s, ccy + cr + 6 * s], fill=INK + (255,))
        fm = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(fm).ellipse([ccx - cr, ccy - cr, ccx + cr, ccy + cr], fill=255)
        cv.paste(_vgrad((cw, ch), [(0, (255, 255, 255)), (1, (220, 226, 244))], ccy - cr, ccy + cr), (0, 0), fm)
        d.arc([ccx - cr + 3 * s, ccy - cr + 3 * s, ccx + cr - 3 * s, ccy + cr - 3 * s], 200, 250,
              fill=(255, 255, 255, 255), width=max(1, int(4 * s)))
        for i in range(12):
            a = 2 * math.pi * i / 12
            major = i % 3 == 0
            r0, r1 = cr * 0.80, cr * (0.60 if major else 0.70)
            d.line([(ccx + r0 * math.sin(a), ccy - r0 * math.cos(a)), (ccx + r1 * math.sin(a), ccy - r1 * math.cos(a))],
                   fill=INK + (255,), width=max(1, int((7 if major else 4) * s)))
        out = cv.reduce(SS)
        return out, ((m + W / 2) * ks, (m + H / 2) * ks), m, W, H
    return _ncache('tlbase', (int(hours), round(ks, 4)), calc, 8)


def _tl_text(txt, ks, sc):
    def calc():
        f = _font(80 * ks * sc, 900)
        sw = max(1, int(round(0.12 * f.size)))
        m = _OV._render_block([[[(txt[:-1], False), (txt[-1], True)]]], f, sw, f.size)
        return _OV._compose_text(m, shadow=(0.06, 0.04, 0.55)), m['anchor']
    return _ncache('tltext', (txt, round(ks, 4), round(sc, 2)), calc, 60)


def _draw_timelapse(img, o, k):
    t = float(o.get('t', 0.0))
    if t < 0:
        return img
    hours = max(1, int(round(float(o.get('hours', 6)))))
    kk = _clamp(float(o.get('k', _clamp(t / 1.0))))
    cx, cy = o.get('xy', (720, 330))
    clip = o.get('clip_band', True)
    base, anc, m, W, H = _tl_base(hours, k)
    cy = _band_push(cy, H / 2 + 8, H / 2 + 26, clip)
    spr = base.copy()
    # hands (drawn per frame, small supersampled canvas)
    SS = 3
    s = k * SS
    ccx, ccy, cr = (m + 26 + 64) * s, (m + H / 2) * s, 60 * s
    n = int(2 * cr + 8 * s)
    cv = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(cv)
    c = n / 2.0
    hrs = hours * kk
    amin = 2 * math.pi * hrs
    ahr = 2 * math.pi * hrs / 12.0 + math.radians(300)        # starts at ten o'clock
    if 0.0 < kk < 1.0:
        blur = Image.new('L', (n, n), 0)
        bd = ImageDraw.Draw(blur)
        deg = math.degrees(amin) - 90
        bd.pieslice([c - cr * 0.78, c - cr * 0.78, c + cr * 0.78, c + cr * 0.78], deg - 70, deg, fill=110)
        cv.paste((110, 170, 255, 255), (0, 0), blur)
    for ang, L, w in ((ahr, 0.46, 11), (amin, 0.70, 8)):
        p1 = (c + cr * L * math.sin(ang), c - cr * L * math.cos(ang))
        for col, ww in ((INK, w * s), ((236, 52, 70) if L > 0.6 else INK, (w - 4) * s if L > 0.6 else 0)):
            if ww <= 0:
                continue
            d.line([(c, c), p1], fill=col + (255,), width=max(1, int(ww)))
            for q in ((c, c), p1):
                d.ellipse([q[0] - ww / 2, q[1] - ww / 2, q[0] + ww / 2, q[1] + ww / 2], fill=col + (255,))
    d.ellipse([c - 9 * s, c - 9 * s, c + 9 * s, c + 9 * s], fill=INK + (255,))
    d.ellipse([c - 4 * s, c - 4 * s, c + 4 * s, c + 4 * s], fill=(236, 52, 70, 255))
    cv = cv.reduce(SS)
    spr.alpha_composite(cv, (int(round(ccx / SS - cv.width / 2.0)), int(round(ccy / SS - cv.height / 2.0))))
    # counter
    hrs_shown = min(hours, int(math.floor(hrs + 1e-6)))
    frac = hrs - math.floor(hrs)
    tsc = 1.0
    if 0 < kk < 1 and frac < 0.3 and hrs >= 1:
        tsc = 1.0 + 0.22 * (1 - frac / 0.3)
    elif kk >= 1.0:
        tsc = 1.0
    tsp, (tax, tay) = _tl_text('+%d h' % hrs_shown, k, round(tsc, 2))
    W0 = W
    txc = (m + 26 + 128 + 24 + (W0 - (26 + 128 + 24) - 40) / 2.0) * k
    spr.alpha_composite(tsp, (int(round(txc - tax)), int(round((m + H / 2) * k - tay))))
    sc = _pop(t, 0.28, 2.6, 0.0)
    if sc <= 0.03:
        return img
    if abs(sc - 1) > 1e-3:
        spr, anc = _transform(spr, anc, round(sc, 3), 0.0)
    return _blit(img, spr, cx * k - anc[0], cy * k - anc[1], clip, o.get('alpha', 1.0) * _clamp(t / 0.05))


# ----------------------------------------------------------------- comment box
COMMENT_H = 136.0
_CM_AV, _CM_SEND = 40.0, 42.0          # avatar radius, send-button radius (ref px)


def _comment_area(width):
    """text column x0, x1 (ref px, card-local)."""
    return 16 + 2 * _CM_AV + 20, float(width) - 16 - 2 * _CM_SEND - 16


def _comment_base(width, ks):
    def calc():
        SS = 2
        s = ks * SS
        W, H = float(width), COMMENT_H
        m = 34.0
        cw, ch = int(math.ceil((W + 2 * m) * s)), int(math.ceil((H + 2 * m) * s))
        P = lambda v: (m + v) * s
        x0, y0, x1, y1 = P(0), P(0), P(W), P(H)
        R = H / 2 * s
        cv = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
        mk = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(mk).rounded_rectangle([x0, y0, x1, y1], R, fill=255)
        _soft_shadow(cv, mk, 0, 14 * s, 13 * s, 0.6)
        d = ImageDraw.Draw(cv)
        e = 6 * s
        d.rounded_rectangle([x0 - e, y0 - e, x1 + e, y1 + e], R + e, fill=INK + (255,))
        cv.paste(_vgrad((cw, ch), [(0, (255, 255, 255)), (1, (234, 236, 248))], y0, y1), (0, 0), mk)
        # inner input field (soft groove)
        a0, a1 = _comment_area(W)
        d.rounded_rectangle([P(a0 - 14), P(18), P(a1 + 10), P(H - 18)], (H / 2 - 18) * s, fill=(242, 243, 251, 255),
                            outline=(200, 204, 226, 255), width=max(1, int(3 * s)))
        # avatar dot: sunny disc + tiny blocky head and shoulders
        ax, ay, ar = P(16 + _CM_AV), P(H / 2), _CM_AV * s
        d.ellipse([ax - ar - 5 * s, ay - ar - 5 * s, ax + ar + 5 * s, ay + ar + 5 * s], fill=INK + (255,))
        d.ellipse([ax - ar, ay - ar, ax + ar, ay + ar], fill=(255, 198, 52, 255))
        am = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(am).ellipse([ax - ar, ay - ar, ax + ar, ay + ar], fill=255)
        hd = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
        hdd = ImageDraw.Draw(hd)
        hw = 0.46 * ar
        hdd.chord([ax - 0.78 * ar, ay + 0.34 * ar, ax + 0.78 * ar, ay + 1.4 * ar], 180, 360, fill=(255, 255, 255, 255),
                  outline=INK + (255,), width=max(1, int(3.5 * s)))
        hdd.rounded_rectangle([ax - hw, ay - 0.62 * ar, ax + hw, ay + 0.24 * ar], 0.16 * ar, fill=(255, 255, 255, 255),
                              outline=INK + (255,), width=max(1, int(3.5 * s)))
        for ex in (-0.19, 0.19):
            hdd.ellipse([ax + ex * ar - 0.07 * ar, ay - 0.32 * ar, ax + ex * ar + 0.07 * ar, ay - 0.12 * ar],
                        fill=INK + (255,))
        hd.putalpha(ImageChops.multiply(hd.getchannel('A'), am))
        cv.alpha_composite(hd)
        out = cv.reduce(SS)
        return out, ((m + W / 2) * ks, (m + H / 2) * ks), m
    return _ncache('cmbase', (width, round(ks, 4)), calc, 8)


def _comment_send(r, ks, active, pop):
    def calc():
        SS = 3
        s = ks * SS
        R = r * pop
        n = int(math.ceil((2 * r * 1.4 + 16) * s))
        c = n / 2.0
        cv = Image.new('RGBA', (n, n), (0, 0, 0, 0))
        d = ImageDraw.Draw(cv)
        col = PH_VIOLET if active else (184, 186, 204)
        d.ellipse([c - R * s - 5 * s, c - R * s - 5 * s, c + R * s + 5 * s, c + R * s + 5 * s], fill=INK + (255,))
        d.ellipse([c - R * s, c - R * s, c + R * s, c + R * s], fill=col + (255,))
        d.chord([c - R * s * 0.8, c - R * s * 0.88, c + R * s * 0.8, c + R * s * 0.5], 190, 350,
                fill=_lighter(col, 0.3) + (255,))
        u = R * s
        pts = [(c - 0.5 * u, c - 0.13 * u), (c + 0.02 * u, c - 0.13 * u), (c + 0.02 * u, c - 0.42 * u),
               (c + 0.52 * u, c), (c + 0.02 * u, c + 0.42 * u), (c + 0.02 * u, c + 0.13 * u), (c - 0.5 * u, c + 0.13 * u)]
        _round_poly(d, pts, 0.05 * u, (255, 255, 255, 255))
        return cv.reduce(SS)
    return _ncache('cmsend', (r, round(ks, 4), active, round(pop, 2)), calc, 30)


def _comment_font_px(text, width):
    """font px (ref) chosen from the FULL text so the size never jumps while typing."""
    def calc():
        a0, a1 = _comment_area(width)
        maxw = a1 - a0 - 18
        px = 64
        while px > 40 and _font(px * 4, 800).getlength(text or 'Add a comment...') / 4.0 > maxw:
            px -= 1
        return px
    return _ncache('cmfont', (text, width), calc, 100)


def _comment_text(text, shown, ks, px, cursor):
    def calc():
        SS = 2
        f = _font(px * ks * SS, 800)
        cap = _cap_of(f)
        full = f.getlength(text or 'Add a comment...')
        n = int(math.ceil(full + 30 * ks * SS))
        h = int(math.ceil(cap * 2.0))
        cv = Image.new('RGBA', (n, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(cv)
        base = h * 0.5 + cap / 2
        if shown:
            d.text((0, base), shown, font=f, fill=(28, 24, 48, 255), anchor='ls')
        else:
            d.text((14 * ks * SS, base), 'Add a comment...', font=f, fill=(156, 158, 182, 255), anchor='ls')
        if cursor:
            x = (f.getlength(shown) + 7 * ks * SS) if shown else 0
            d.rounded_rectangle([x, base - cap * 1.2, x + 7 * ks * SS, base + cap * 0.24], 3 * ks * SS,
                                fill=PH_VIOLET + (255,))
        cv = cv.reduce(SS)
        return cv, cv.height / 2.0
    return _ncache('cmtext', (text, shown, round(ks, 4), px, cursor), calc, 200)


def _draw_comment(img, o, k):
    t = float(o.get('t', 0.0))
    if t < 0:
        return img
    width = min(860.0, max(560.0, float(o.get('width', 820))))
    text = str(o.get('text', 'my battery: __%'))
    cps = float(o.get('cps', 14.0))
    delay = float(o.get('delay', 0.35))
    cx, cy = o.get('xy', (520, 1470))
    clip = o.get('clip_band', True)
    cy = _band_push(cy, COMMENT_H / 2 + 8, COMMENT_H / 2 + 28, clip)
    base, anc, m = _comment_base(width, k)
    spr = base.copy()
    nch = max(0, min(len(text), int(math.floor((t - delay) * cps)))) if t > delay else 0
    typing = t > delay and nch < len(text)
    done_t = delay + len(text) / cps
    cursor = typing or ((t * 1.9) % 1.0 < 0.55)
    px = _comment_font_px(text, width)
    tsp, th2 = _comment_text(text, text[:nch], k, px, cursor)
    a0, a1 = _comment_area(width)
    spr.alpha_composite(tsp, (int(round((m + a0) * k)), int(round((m + COMMENT_H / 2) * k - th2))))
    pop = 1.0
    if t > done_t:
        u = t - done_t
        pop = 1.0 + 0.22 * math.exp(-7 * u) * math.sin(2 * math.pi * 2.2 * u + 0.6) if u < 0.8 else 1.0
    sp = _comment_send(_CM_SEND, k, nch > 0, round(pop, 2))
    spr.alpha_composite(sp, (int(round((m + width - 16 - _CM_SEND) * k - sp.width / 2.0)),
                             int(round((m + COMMENT_H / 2) * k - sp.height / 2.0))))
    sc = _pop(t, 0.30, 2.2, 0.2)
    rot = -3.0 * math.exp(-6 * t) * math.sin(2 * math.pi * 3 * t) if t < 0.7 else 0.0
    if abs(sc - 1) > 1e-3 or abs(rot) > 0.05:
        spr, anc = _transform(spr, anc, round(sc, 3), round(rot, 1))
    return _blit(img, spr, cx * k - anc[0], cy * k - anc[1], clip, o.get('alpha', 1.0) * _clamp(t / 0.05))


# ----------------------------------------------------------------- bigpct (1% alarm)
BIGPCT_W, BIGPCT_H = 600.0, 280.0


def _bigpct_sprite(pct, q, ks):
    def calc():
        SS = 2
        s = ks * SS
        W, H = BIGPCT_W, BIGPCT_H
        bw, nub = W - 48.0, 48.0
        m = 70.0
        cw, ch = int(math.ceil((W + 2 * m) * s)), int(math.ceil((H + 2 * m) * s))
        P = lambda v: (m + v) * s
        x0, y0, x1, y1 = P(0), P(0), P(bw), P(H)
        R = 60 * s
        low = pct <= 20
        base = PH_RED if low else BATT_GREEN
        col = _mix(base, (255, 236, 236), q * 0.75) if low else base
        cv = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
        # glow (pulses with q) + shadow
        gl = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(gl).rounded_rectangle([x0 - 26 * s, y0 - 26 * s, P(W) + 22 * s, y1 + 26 * s], R + 26 * s,
                                             fill=int(150 + 100 * (1 - q)))
        gl = gl.filter(ImageFilter.GaussianBlur(26 * s))
        _glow(cv, base, gl)
        d = ImageDraw.Draw(cv)
        # nub
        ny0, ny1 = P(H / 2 - 62), P(H / 2 + 62)
        d.rounded_rectangle([x1 - 20 * s, ny0 - 9 * s, P(W) + 9 * s, ny1 + 9 * s], 26 * s, fill=INK + (255,))
        d.rounded_rectangle([x1 - 10 * s, ny0, P(W), ny1], 18 * s, fill=col + (255,))
        # body: INK edge, coloured rim, dark inside
        e = 10 * s
        d.rounded_rectangle([x0 - e, y0 - e, x1 + e, y1 + e], R + e, fill=INK + (255,))
        rm = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(rm).rounded_rectangle([x0, y0, x1, y1], R, fill=255)
        cv.paste(_vgrad((cw, ch), [(0, _lighter(col, 0.45)), (0.5, col), (1, _darker(col, 0.25))], y0, y1), (0, 0), rm)
        rw = 24 * s
        d.rounded_rectangle([x0 + rw - 5 * s, y0 + rw - 5 * s, x1 - rw + 5 * s, y1 - rw + 5 * s], R - rw + 5 * s,
                            fill=INK + (255,))
        d.rounded_rectangle([x0 + rw, y0 + rw, x1 - rw, y1 - rw], R - rw, fill=(46, 8, 20, 255) if low else
                            (10, 40, 20, 255))
        # the sliver of charge
        g = 12 * s
        fx0, fy0, fx1, fy1 = x0 + rw + g, y0 + rw + g, x1 - rw - g, y1 - rw - g
        fw = max(0.045, min(1.0, pct / 100.0)) * (fx1 - fx0)
        fm = Image.new('L', (cw, ch), 0)
        ImageDraw.Draw(fm).rounded_rectangle([fx0, fy0, fx0 + fw, fy1], 10 * s, fill=255)
        cv.paste(_vgrad((cw, ch), [(0, _lighter(col, 0.5)), (1, _darker(col, 0.1))], fy0, fy1), (0, 0), fm)
        # digits
        txt = '%d%%' % pct
        f = _fit_font(txt, 178 * s, (bw - 2 * rw - 70) * s, 900)
        cap = _cap_of(f, '8')
        sw = max(1, int(round(0.08 * f.size)))
        tx = (x0 + x1) / 2 + 12 * s
        ty = (y0 + y1) / 2 + cap / 2
        d.text((tx + 6 * s, ty + 8 * s), txt, font=f, fill=(0, 0, 0, 255), anchor='ms', stroke_width=sw,
               stroke_fill=(0, 0, 0, 255))
        d.text((tx, ty), txt, font=f, fill=(255, 255, 255, 255), anchor='ms', stroke_width=sw,
               stroke_fill=(120, 6, 24, 255) if low else (10, 70, 30, 255))
        # alarm marks on both sides (grow with the flash)
        for side in (-1, 1):
            ex = x0 - 40 * s if side < 0 else P(W) + 40 * s
            for j, L in enumerate((1.0, 0.78)):
                ang = (-28 + j * 56)
                for a0 in (ang,):
                    pass
            for j, dyv in enumerate((-80, 0, 80)):
                L = (46 if j == 1 else 38) * (0.8 + 0.35 * q) * s
                ang = math.radians({0: -30, 1: 0, 2: 30}[j]) * side
                bx = ex + side * 4 * s
                by = (y0 + y1) / 2 + dyv * 0.9 * s
                ux, uy = side * math.cos(ang), math.sin(ang)
                p0, p1 = (bx, by), (bx + ux * L, by + uy * L)
                for colw, ww in ((INK, 20 * s), (col, 11 * s)):
                    d.line([p0, p1], fill=colw + (255,), width=max(1, int(ww)))
                    for pp in (p0, p1):
                        d.ellipse([pp[0] - ww / 2, pp[1] - ww / 2, pp[0] + ww / 2, pp[1] + ww / 2], fill=colw + (255,))
        out = cv.reduce(SS)
        return out, ((m + W / 2) * ks, (m + H / 2) * ks)
    return _ncache('bigpct', (pct, q, round(ks, 4)), calc, 24)


def _draw_bigpct(img, o, k):
    t = float(o.get('t', 0.0))
    if t < 0:
        return img
    pct = max(0, min(100, int(round(float(o.get('pct', 1))))))
    scale = float(o.get('scale', 1.0))
    if scale <= 0.05:
        return img
    cx, cy = o.get('xy', (520, 1180))
    clip = o.get('clip_band', True)
    cy = _band_push(cy, (BIGPCT_H / 2 + 40) * scale, (BIGPCT_H / 2 + 50) * scale, clip)
    low = pct <= 20
    q = 0.0
    if low:
        q = max(0.0, math.sin(2 * math.pi * 4.2 * t)) ** 2
        q = round(q * 3) / 3.0
    spr, anc = _bigpct_sprite(pct, q, k * scale)
    dx = dy = rot = 0.0
    if low:
        A = 5.0
        dx = A * (0.7 * math.sin(2 * math.pi * 19 * t) + 0.45 * math.sin(2 * math.pi * 31 * t + 1.3))
        dy = A * 0.6 * math.sin(2 * math.pi * 23 * t + 0.7)
        rot = round(2.0 * math.sin(2 * math.pi * 11 * t + 0.4))
    sc = _pop(t, 0.32, 2.8, 0.0) * (1.0 + (0.035 * q if t > 0.32 else 0.0))
    if sc <= 0.03:
        return img
    s2, (ax, ay) = _tr_cached('bigtr', (pct, q, round(k * scale, 4)), spr, anc, sc, rot, 40) \
        if t >= 0.32 else _transform(spr, anc, round(sc, 3), rot)
    return _blit(img, s2, (cx + dx * scale) * k - ax, (cy + dy * scale) * k - ay, clip,
                 o.get('alpha', 1.0) * _clamp(t / 0.04))


# ----------------------------------------------------------------- eyes in the dark
def _eye_pair_sprite(px, blink, lx, ly):
    """px = eye height in output px. blink 0 open .. 1 shut; lx, ly in -1..1 (pupil direction)."""
    def calc():
        SS = 3
        h = px * SS
        rx, ry = 0.33 * h, 0.5 * h
        gap = 0.80 * h
        mg = 0.45 * h
        W = int(math.ceil(2 * rx + gap + 2 * mg))
        Hh = int(math.ceil(2 * ry + 2 * mg))
        cv = Image.new('RGBA', (W, Hh), (0, 0, 0, 0))
        d = ImageDraw.Draw(cv)
        cy = Hh / 2.0
        open_ = 1.0 - blink
        # soft glow
        gl = Image.new('L', (W, Hh), 0)
        gd = ImageDraw.Draw(gl)
        for ex in (W / 2.0 - gap / 2, W / 2.0 + gap / 2):
            gd.ellipse([ex - rx * 1.2, cy - ry * (0.25 + 0.95 * open_), ex + rx * 1.2, cy + ry * (0.25 + 0.95 * open_)],
                       fill=120)
        gl = gl.filter(ImageFilter.GaussianBlur(0.22 * h))
        _glow(cv, (170, 196, 255), gl)
        for ex in (W / 2.0 - gap / 2, W / 2.0 + gap / 2):
            if open_ < 0.12:
                # closed: a soft white lid line (slight smile curve)
                lw = max(2, int(0.09 * h))
                d.arc([ex - rx, cy - 0.35 * ry, ex + rx, cy + 0.25 * ry], 20, 160, fill=(235, 240, 255, 255), width=lw)
                continue
            ryo = ry * open_
            d.ellipse([ex - rx - 0.05 * h, cy - ryo - 0.05 * h, ex + rx + 0.05 * h, cy + ryo + 0.05 * h],
                      fill=(20, 24, 60, 255))
            d.ellipse([ex - rx, cy - ryo, ex + rx, cy + ryo], fill=(244, 247, 255, 255))
            pr = 0.225 * h
            ppx = ex + lx * 0.11 * h
            ppy = cy + ly * 0.16 * h * open_ + 0.06 * h
            top, bot = cy - ryo + 0.02 * h, cy + ryo - 0.02 * h
            y0, y1 = max(top, ppy - pr), min(bot, ppy + pr)
            if y1 - y0 > 1:
                # clip the pupil to the open eye (draw full pupil on a layer, mask with the eye white)
                pl = Image.new('L', (W, Hh), 0)
                ImageDraw.Draw(pl).ellipse([ppx - pr, ppy - pr, ppx + pr, ppy + pr], fill=255)
                em = Image.new('L', (W, Hh), 0)
                ImageDraw.Draw(em).ellipse([ex - rx, cy - ryo, ex + rx, cy + ryo], fill=255)
                cv.paste((12, 10, 22, 255), (0, 0), ImageChops.multiply(pl, em))
                hr = 0.065 * h
                hx, hy = ppx - 0.07 * h, ppy - 0.08 * h
                if top < hy < bot:
                    d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=(255, 255, 255, 255))
        out = cv.reduce(SS)
        return out, (out.width / 2.0, out.height / 2.0)
    return _ncache('eyes', (px, blink, lx, ly), calc, 1500)


def _eye_state(t, seed, look=None):
    """-> (blink 0..1, lx, ly). One RNG per pair (seed), every draw unconditional."""
    rng = _rng('eyes', seed)
    delay = rng.uniform(0.0, 0.35)
    period = rng.uniform(2.3, 4.3)
    phase = rng.uniform(0.0, period)
    dbl = rng.uniform() < 0.35
    hold = rng.uniform(0.9, 1.8)
    off = rng.uniform(0.0, hold)
    if t < delay:
        blink = 1.0
    elif t < delay + 0.12:
        blink = 1.0 - (t - delay) / 0.12
    else:
        tb = (t + phase) % period
        blink = 0.0
        for c0 in ((0.0, 0.30) if dbl else (0.0,)):
            u = tb - c0
            if 0 <= u < 0.16:
                blink = max(blink, 1.0 - abs(u - 0.08) / 0.08)
    if look is not None:
        lx, ly = look
    else:
        seg = int(math.floor((t + off) / hold))
        r1, r0 = _rng('eyelook', seed, seg), _rng('eyelook', seed, seg - 1)
        a1 = (r1.uniform(-1, 1), r1.uniform(-0.7, 0.7))
        a0 = (r0.uniform(-1, 1), r0.uniform(-0.7, 0.7))
        u = _clamp(((t + off) - seg * hold) / 0.09)
        lx, ly = a0[0] + (a1[0] - a0[0]) * u, a0[1] + (a1[1] - a0[1]) * u
    return blink, lx, ly


def _draw_eyes(img, o, k):
    t = float(o.get('t', 0.0))
    if t < 0:
        return img
    pairs = o.get('pairs') or []
    clip = o.get('clip_band', False)
    a = o.get('alpha', 1.0)
    for p in pairs:
        x, y = float(p[0]), float(p[1])
        size = float(p[2]) if len(p) > 2 else 60.0
        seed = p[3] if len(p) > 3 else 0
        look = p[4] if len(p) > 4 else None
        blink, lx, ly = _eye_state(t, seed, look)
        px = max(6, int(round(size * k)))
        bq = round(_clamp(blink) * 4) / 4.0
        spr, (ax, ay) = _eye_pair_sprite(px, bq, round(lx * 4) / 4.0, round(ly * 4) / 4.0)
        _blit(img, spr, x * k - ax, y * k - ay, clip, a)
    return img
