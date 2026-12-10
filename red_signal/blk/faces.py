"""faces.py - 2D R6 face decals drawn with PIL (256x256, opaque, skin background), cached as bpy images.

face_pil(name, skin, mouth=None, blink=0, look=(0,0)) -> PIL image
face_image(name, skin, mouth=None, blink=0, look=(0,0)) -> bpy image (cached; swap per frame)

FACES (name -> look):
  neutral, panic (wide-eyed), determined, flat (dead-serious flat line), crying, hopeful (gasp),
  o_mouth, smile, blank_stare, unblinking, gentle_smile, void (hollow black), stony,
  graves_scar (milky-white LEFT eye + scar, stony mouth), mimic_grin (twin black dots + ear-to-ear dead grin).
mouth: None = the face's own mouth; 0..3 = talk frames (0 closed .. 3 wide open), drawn in the face's style.
blink: 0..1 (ignored by faces that never blink: unblinking, blank_stare, void, mimic_grin, gentle_smile).
look: (dx, dy) -1..1 pupil offset for sclera eyes (+dx = image right = the character's LEFT side).
Image left/right is as seen by a viewer facing the character; the character's LEFT eye is on image RIGHT.
"""
import math
from PIL import Image, ImageDraw, ImageFilter

K = 4                       # supersample
S = 256
INK = (24, 16, 22, 255)
WHITE = (255, 255, 255, 255)
MILK = (226, 232, 236, 255)
MOUTH_IN = (96, 20, 34, 255)
TEETH = (246, 242, 230, 255)
TEAR = (120, 196, 255, 235)
SCAR = (214, 150, 150, 255)
EYE_X = (88, 168)
EYE_Y = 108
MOUTH_Y = 178

NO_BLINK = ('unblinking', 'blank_stare', 'void', 'mimic_grin', 'gentle_smile')
FACES = ('neutral', 'panic', 'determined', 'flat', 'crying', 'hopeful', 'o_mouth', 'smile', 'blank_stare',
         'unblinking', 'gentle_smile', 'void', 'stony', 'graves_scar', 'mimic_grin')

# eyes, brows, mouth per face
_SPEC = {
    'neutral':      ('oval', 'soft', 'small_smile'),
    'panic':        ('wide', 'worried', 'scream'),
    'determined':   ('oval_lid', 'angry', 'firm'),
    'flat':         ('half', 'straight', 'line'),
    'crying':       ('squeeze_tear', 'sad', 'wail'),
    'hopeful':      ('shiny', 'raised', 'gasp'),
    'o_mouth':      ('wide', 'raised', 'o'),
    'smile':        ('oval', 'soft', 'smile'),
    'blank_stare':  ('pin', None, 'thin'),
    'unblinking':   ('wide_dot', None, 'thin'),
    'gentle_smile': ('dot_dead', None, 'gentle'),
    'void':         ('void', None, 'void'),
    'stony':        ('half', 'heavy', 'line'),
    'graves_scar':  ('graves', 'heavy', 'line'),
    'mimic_grin':   ('black_dot', None, 'grin'),
}


def _b(cx, cy, rx, ry):
    return [(cx - rx) * K, (cy - ry) * K, (cx + rx) * K, (cy + ry) * K]


def _p(pts):
    return [(x * K, y * K) for x, y in pts]


def _w(w):
    return int(w * K)


def _ell(cx, cy, rx, ry, n=40, a0=0.0, a1=2 * math.pi):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / (n - 1)), cy + ry * math.sin(a0 + (a1 - a0) * i / (n - 1)))
            for i in range(n)]


def _line(d, pts, w, col=INK):
    d.line(_p(pts), fill=col, width=_w(w), joint='curve')
    for x, y in (pts[0], pts[-1]):
        d.ellipse(_b(x, y, w / 2, w / 2), fill=col)


def _curve(x0, x1, y, depth, n=24):
    """Parabolic arc from x0 to x1 at height y, sagging by depth (+ = down = smile)."""
    out = []
    for i in range(n):
        u = i / (n - 1)
        x = x0 + (x1 - x0) * u
        out.append((x, y + depth * (1 - (2 * u - 1) ** 2)))
    return out


# ------------------------------------------------------------------ eyes
def _eye(d, kind, cx, cy, side, blink, look, skin):
    lx, ly = look
    if kind == 'graves':
        kind = 'milk' if side == 'l' else 'half'
    if blink > 0.6 and kind not in ('void', 'black_dot', 'pin', 'wide_dot', 'dot_dead'):
        _line(d, _curve(cx - 18, cx + 18, cy + 2, 6), 6)
        return
    if kind in ('oval', 'oval_lid', 'shiny'):
        rx, ry = (16, 23) if kind != 'shiny' else (18, 25)
        ox, oy = lx * 3, -ly * 3
        d.ellipse(_b(cx + ox, cy + oy, rx, ry), fill=INK)
        d.ellipse(_b(cx + ox - rx * 0.35, cy + oy - ry * 0.4, rx * 0.36, rx * 0.36), fill=WHITE)
        if kind == 'shiny':
            d.ellipse(_b(cx + ox + rx * 0.35, cy + oy + ry * 0.35, rx * 0.18, rx * 0.18), fill=WHITE)
        if kind == 'oval_lid':      # flat top lid, slanted toward the nose
            inner = 1 if side == 'r' else -1         # image-left eye = character right ('r')
            y0 = cy - ry * 0.25
            d.polygon(_p([(cx - 30, cy - 40), (cx + 30, cy - 40), (cx + 30, y0 - inner * 6), (cx - 30, y0 + inner * 6)]),
                      fill=skin)
            _line(d, [(cx - rx - 2, y0 + inner * 6 * (rx + 2) / 30), (cx + rx + 2, y0 - inner * 6 * (rx + 2) / 30)], 6)
        if blink > 0.05:
            d.rectangle(_b(cx, cy - ry - 2 + ry * blink, rx + 4, ry * blink + 1), fill=skin)
        return
    if kind in ('wide', 'wide_dot', 'pin', 'milk', 'dot_dead'):
        rx, ry, pr = {'wide': (26, 31, 7), 'wide_dot': (25, 29, 9), 'pin': (24, 27, 3.5),
                      'milk': (21, 24, 0), 'dot_dead': (19, 22, 10)}[kind]
        d.ellipse(_b(cx, cy, rx + 3, ry + 3), fill=INK)
        d.ellipse(_b(cx, cy, rx - 3, ry - 3), fill=WHITE if kind != 'milk' else MILK)
        if kind == 'milk':          # cloudy blind eye: faint grey iris ghost, no pupil
            d.ellipse(_b(cx + 2, cy + 3, 9, 9), fill=(196, 204, 210, 255))
            d.ellipse(_b(cx - 6, cy - 7, 4, 4), fill=(250, 252, 255, 255))
        elif pr > 0:
            mx, my = rx - pr - 5, ry - pr - 5
            px, py = cx + lx * mx, cy - ly * my
            d.ellipse(_b(px, py, pr, pr * 1.1), fill=INK)
            if kind == 'wide':
                d.ellipse(_b(px - 2, py - 2.5, 2, 2), fill=WHITE)
        if blink > 0.05 and kind in ('wide', 'milk'):
            d.rectangle(_b(cx, cy - ry - 4 + (ry + 4) * blink, rx + 5, (ry + 4) * blink + 1), fill=skin)
        return
    if kind == 'half':              # heavy level lids, oval pupil underneath
        d.ellipse(_b(cx + lx * 3, cy + 4, 15, 18), fill=INK)
        d.ellipse(_b(cx + lx * 3 - 5, cy, 4, 4), fill=WHITE)
        d.rectangle(_b(cx, cy - 16, 24, 13), fill=skin)
        _line(d, [(cx - 19, cy - 3), (cx + 19, cy - 3)], 6)
        return
    if kind == 'squeeze_tear':      # squeezed shut  >  < with tear streams
        sgn = 1 if side == 'r' else -1
        _line(d, [(cx - 16 * sgn, cy - 10), (cx + 12 * sgn, cy), (cx - 16 * sgn, cy + 8)], 6)
        d.polygon(_p([(cx - 6, cy + 10), (cx + 6, cy + 10), (cx + 9, cy + 70), (cx - 9, cy + 70)]), fill=TEAR)
        d.ellipse(_b(cx, cy + 72, 9, 7), fill=TEAR)
        return
    if kind == 'black_dot':         # solid pitch-black dots, no shine
        d.ellipse(_b(cx, cy + 2, 13, 14), fill=(4, 4, 6, 255))
        return
    if kind == 'void':              # hollow black sockets
        d.ellipse(_b(cx, cy + 4, 30, 38), fill=(2, 2, 4, 255))
        return


def _brow(d, kind, cx, cy, side):
    if kind is None:
        return
    inner = 1 if side == 'r' else -1      # +1: the inner end is toward image right
    y = cy - 40
    x0, x1 = cx - 20, cx + 20
    xi, xo = (x1, x0) if inner == 1 else (x0, x1)
    if kind == 'soft':
        _line(d, _curve(cx - 18, cx + 18, y, -4), 6)
    elif kind == 'worried':
        _line(d, [(xo, y + 4), (xi, y - 12)], 7)
    elif kind == 'sad':
        _line(d, [(xo, y + 8), (xi, y - 8)], 7)
    elif kind == 'angry':
        _line(d, [(xo, y - 6), (xi, y + 10)], 8)
    elif kind == 'raised':
        _line(d, _curve(cx - 18, cx + 18, y - 10, -7), 6)
    elif kind == 'straight':
        _line(d, [(x0, y + 2), (x1, y + 2)], 7)
    elif kind == 'heavy':
        _line(d, [(xo, y + 2), (xi, y + 7)], 10)


# ------------------------------------------------------------------ mouths
def _open(d, poly, teeth=False, tongue=True):
    d.polygon(_p(poly), fill=MOUTH_IN, outline=None)
    _line(d, poly + [poly[0]], 6)
    if tongue:
        ys = [y for _, y in poly]; xs = [x for x, _ in poly]
        cx = sum(xs) / len(xs); yb = max(ys)
        h = yb - min(ys)
        if h > 18:
            d.ellipse(_b(cx, yb - h * 0.18, (max(xs) - min(xs)) * 0.26, h * 0.2), fill=(214, 90, 104, 255))


def _talk(d, style, amt):
    """Generic talk frame: amt 0..3."""
    if amt <= 0.05:
        _line(d, [(110, MOUTH_Y), (146, MOUTH_Y)], 6)
        return
    h = 6 + 9 * amt
    w = 22 + 4 * amt
    _open(d, _ell(128, MOUTH_Y + h * 0.3, w, h, 28), tongue=amt > 1.5)


def _mouth(d, kind, mouth):
    if kind == 'void':              # tall hollow black slot, ignores talk (opens wider)
        a = 0 if mouth is None else mouth
        d.ellipse(_b(128, MOUTH_Y + 6, 22 + 4 * a, 30 + 8 * a), fill=(2, 2, 4, 255))
        return
    if kind == 'grin':              # ear-to-ear dead grin; talk opens a thin black gap
        a = 0 if mouth is None else mouth
        top = _curve(18, 238, MOUTH_Y - 18, 26)
        if a > 0.05:
            bot = _curve(30, 226, MOUTH_Y - 14 + 4 * a, 26 + 9 * a)
            d.polygon(_p(top + bot[::-1]), fill=(6, 4, 6, 255))
            for i in range(1, 12):  # thin tooth lines
                x = 30 + i * 196 / 12
                yt = MOUTH_Y - 18 + 26 * (1 - (2 * ((x - 18) / 220) - 1) ** 2)
                _line(d, [(x, yt), (x, yt + 5 + a * 2)], 2, (200, 196, 180, 255))
        _line(d, top, 6)
        for x, y in (top[0], top[-1]):           # cheek tucks
            _line(d, [(x, y - 8), (x + (6 if x < 128 else -6), y + 4)], 5)
        return
    if mouth is not None:
        _talk(d, kind, mouth)
        return
    if kind == 'small_smile':
        _line(d, _curve(108, 148, MOUTH_Y - 4, 9), 6)
    elif kind == 'smile':
        _open(d, _curve(92, 164, MOUTH_Y - 10, 4) + _curve(164, 92, MOUTH_Y - 6, 30)[1:-1], tongue=False)
        d.polygon(_p(_curve(98, 158, MOUTH_Y - 9, 4) + [(152, MOUTH_Y + 2), (104, MOUTH_Y + 2)]), fill=TEETH)
    elif kind == 'scream':
        _open(d, _ell(128, MOUTH_Y + 8, 24, 30, 30))
    elif kind == 'firm':
        _line(d, _curve(104, 152, MOUTH_Y, -6), 7)
    elif kind == 'line':
        _line(d, [(104, MOUTH_Y), (152, MOUTH_Y)], 7)
    elif kind == 'thin':
        _line(d, [(110, MOUTH_Y), (146, MOUTH_Y)], 4)
    elif kind == 'wail':
        _open(d, _curve(100, 156, MOUTH_Y + 16, -22) + _curve(156, 100, MOUTH_Y + 18, 4)[1:-1])
    elif kind == 'gasp':
        _open(d, _ell(128, MOUTH_Y + 2, 13, 16, 24), tongue=False)
        _line(d, [(116, MOUTH_Y - 16), (122, MOUTH_Y - 18)], 3)
    elif kind == 'o':
        _open(d, _ell(128, MOUTH_Y + 4, 15, 19, 26), tongue=False)
    elif kind == 'gentle':
        _line(d, _curve(100, 156, MOUTH_Y - 4, 7), 5)


def _extras(canvas, d, name, skin):
    if name in ('blank_stare', 'gentle_smile', 'mimic_grin', 'unblinking'):   # faint dead under-eye rings
        for cx in EYE_X:
            d.arc(_b(cx, EYE_Y + 6, 30, 32), 40, 140, fill=tuple(int(c * 0.78) for c in skin[:3]) + (255,),
                  width=_w(4))
    if name == 'graves_scar':           # scar over the character's LEFT eye (image right)
        cx = EYE_X[1]
        pts = [(cx + 14, EYE_Y - 62), (cx + 4, EYE_Y - 20), (cx - 4, EYE_Y + 26), (cx - 12, EYE_Y + 62)]
        _line(d, pts, 9, SCAR)
        _line(d, pts, 3, (170, 96, 100, 255))
        for i in range(1, 6):          # stitches
            u = i / 6
            x = pts[0][0] + (pts[-1][0] - pts[0][0]) * u
            y = pts[0][1] + (pts[-1][1] - pts[0][1]) * u
            _line(d, [(x - 9, y - 2), (x + 9, y + 2)], 3, (150, 80, 86, 255))


_CACHE = {}


# eye half-sizes (rx, ry) per kind, for where lashes sit; kinds not listed get no lashes
_LASH_EYE = {'oval': (16, 23), 'shiny': (18, 25), 'oval_lid': (16, 23), 'wide': (29, 34), 'half': (19, 16)}


def _blush(d, skin):
    c = tuple(int(skin[i] * 0.62 + (236, 128, 132)[i] * 0.38) for i in range(3)) + (255,)
    for cx, sgn in ((EYE_X[0], -1), (EYE_X[1], 1)):
        d.ellipse(_b(cx + sgn * 10, EYE_Y + 44, 21, 11), fill=c)


def _lashes(d, kind, cx, cy, side, blink):
    """Two flicks off the OUTER top of each eye (image-left eye: outer = left)."""
    if kind not in _LASH_EYE:
        return
    rx, ry = _LASH_EYE[kind]
    o = -1 if side == 'r' else 1
    if blink > 0.6:                 # closed: flick down-out off the end of the lid line
        _line(d, [(cx + o * 17, cy + 3), (cx + o * 27, cy + 11)], 5)
        return
    if kind in ('oval_lid', 'half'):          # flat lid line: flicks off its outer end
        y = cy - ry * 0.25 + 3.6 if kind == 'oval_lid' else cy - 3
        ex = rx + 2 if kind == 'oval_lid' else rx
        _line(d, [(cx + o * ex, y), (cx + o * (ex + 12), y - 8)], 5)
        _line(d, [(cx + o * ex * 0.5, y - 1), (cx + o * (ex * 0.5 + 6), y - 12)], 5)
        return
    for t, ln in ((math.radians(12), 12), (math.radians(42), 10)):   # points on the outer upper rim, pointing out
        px, py = cx + o * rx * math.cos(t), cy - ry * math.sin(t)
        a = t + math.radians(12)
        _line(d, [(px, py), (px + o * ln * math.cos(a), py - ln * math.sin(a))], 5)


def face_pil(name='neutral', skin=(250, 222, 190), mouth=None, blink=0.0, look=(0, 0), fem=False):
    if name not in _SPEC:
        raise ValueError('unknown face %r (have %s)' % (name, ', '.join(FACES)))
    if name in NO_BLINK:
        blink = 0.0
    eyes, brow, mk = _SPEC[name]
    skin = tuple(int(c) for c in skin[:3])
    canvas = Image.new('RGBA', (S * K, S * K), skin + (255,))
    d = ImageDraw.Draw(canvas)
    if fem:
        _blush(d, skin)
    _extras(canvas, d, name, skin) if name != 'graves_scar' else None
    for side, cx in (('r', EYE_X[0]), ('l', EYE_X[1])):
        _eye(d, eyes, cx, EYE_Y, side, blink, look, skin + (255,))
        if fem:
            _lashes(d, eyes, cx, EYE_Y, side, blink)
        _brow(d, brow, cx, EYE_Y, side)
    if name == 'graves_scar':
        _extras(canvas, d, name, skin)
    _mouth(d, mk, mouth)
    img = canvas.resize((S, S), Image.LANCZOS)
    if name == 'void':                  # hollow black bleeds softly at the edges
        img = img.filter(ImageFilter.GaussianBlur(1.2))
    return img


def face_image(name='neutral', skin=(250, 222, 190), mouth=None, blink=0.0, look=(0, 0), fem=False):
    from . import core
    q = lambda v, n: round(float(v) * n) / n
    mouth = None if mouth is None else max(0.0, min(3.0, q(mouth, 2)))
    blink = q(blink, 4)
    look = (q(look[0], 4), q(look[1], 4))
    key = (name, tuple(int(c) for c in skin[:3]), mouth, blink, look, bool(fem))
    img = _CACHE.get(key)
    try:
        ok = img is not None and img.name in __import__('bpy').data.images
    except ReferenceError:          # scene was reset
        ok = False
    if not ok:
        img = core.pil_to_image(face_pil(name, skin, mouth, blink, look, fem), 'face_%d' % len(_CACHE))
        _CACHE[key] = img
    return img


def sheet(path, skin=(250, 222, 190)):
    """Contact sheet of every face + talk frames (look-dev)."""
    names = list(FACES) + ['neutral:t1', 'neutral:t2', 'neutral:t3', 'mimic_grin:t2', 'neutral:blink']
    cols = 5
    rows = (len(names) + cols - 1) // cols
    out = Image.new('RGB', (cols * 200, rows * 220), (30, 30, 36))
    d = ImageDraw.Draw(out)
    for i, n in enumerate(names):
        base, _, mod = n.partition(':')
        mouth = float(mod[1]) if mod.startswith('t') else None
        im = face_pil(base, skin, mouth, 1.0 if mod == 'blink' else 0.0).resize((180, 180))
        x, y = (i % cols) * 200 + 10, (i // cols) * 220 + 10
        out.paste(im.convert('RGB'), (x, y))
        d.text((x, y + 184), n, fill=(230, 230, 230))
    out.save(path)
