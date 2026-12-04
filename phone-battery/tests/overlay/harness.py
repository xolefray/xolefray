"""sheet harness for the new overlay kinds. usage: python3 harness.py [dev|live] [kinds...]"""
import sys
import math
import os
import time
sys.path.insert(0, '/home/user/xolefray/phone-battery')
sys.path.insert(0, '/home/user/xolefray/phone-battery/tests/overlay')
from PIL import Image, ImageDraw, ImageFont
import numpy as np

MODE = sys.argv[1] if len(sys.argv) > 1 else 'live'
if MODE == 'dev':
    import ovnew as N
    import overlay as OV
    _NEW = {'lowbatt': N._draw_lowbatt, 'pill': N._draw_pill, 'slider': N._draw_slider, 'scope': N._draw_scope,
            'bezel': N._draw_bezel, 'tint': N._draw_tint, 'dim': N._draw_dim, 'spinner': N._draw_spinner,
            'timelapse': N._draw_timelapse, 'comment': N._draw_comment, 'bigpct': N._draw_bigpct,
            'eyes': N._draw_eyes}

    def draw(img, ovs):
        k = img.width / 1080.0
        for o in ovs:
            fn = _NEW.get(o.get('kind'))
            if fn:
                img = fn(img, o, k)
            else:
                img = OV.draw_overlays(img, [o])
        return img
else:
    import overlay as OV

    def draw(img, ovs):
        return OV.draw_overlays(img, ovs)

OUT = '/home/user/xolefray/phone-battery/tests/overlay/'


def bg(kind, w=540, h=960):
    k = w / 1080.0
    ys = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    if kind == 'sunny':
        top, bot = np.array([70, 150, 240]), np.array([180, 222, 255])
    elif kind == 'red':
        top, bot = np.array([150, 20, 40]), np.array([255, 110, 90])
    else:
        top, bot = np.array([16, 22, 56]), np.array([8, 12, 34])
    arr = top[None, None, :] * (1 - ys[..., None]) + bot[None, None, :] * ys[..., None]
    arr = np.repeat(arr, w, axis=1).astype(np.uint8)
    img = Image.fromarray(arr, 'RGB')
    d = ImageDraw.Draw(img)
    if kind in ('sunny', 'red'):
        cc = (255, 255, 255) if kind == 'sunny' else (255, 190, 180)
        for (x, y, r) in ((150, 380, 70), (230, 360, 90), (320, 390, 60), (760, 260, 80), (850, 240, 60),
                          (690, 280, 55), (500, 820, 70), (600, 800, 90), (700, 830, 60)):
            d.ellipse([(x - r) * k, (y - r * 0.7) * k, (x + r) * k, (y + r * 0.7) * k], fill=cc)
        gcol = (90, 190, 80) if kind == 'sunny' else (120, 70, 60)
        d.rectangle([0, 1500 * k, w, h], fill=gcol)
        # a few house blocks so the subject zone is not empty
        for i, x in enumerate((90, 330, 600, 840)):
            c = [(230, 90, 80), (250, 200, 90), (120, 160, 230), (200, 120, 220)][i]
            if kind == 'red':
                c = tuple(int(v * 0.7) for v in c)
            d.rectangle([x * k, 1200 * k, (x + 190) * k, 1500 * k], fill=c)
            d.polygon([(x * k - 10 * k, 1200 * k), ((x + 95) * k, 1090 * k), ((x + 200) * k, 1200 * k)],
                      fill=(150, 60, 50))
    else:
        for i, x in enumerate((90, 330, 600, 840)):
            d.rectangle([x * k, 1200 * k, (x + 190) * k, 1500 * k], fill=(22, 28, 64))
            d.rectangle([(x + 60) * k, 1280 * k, (x + 110) * k, 1340 * k], fill=(255, 214, 110))
    return img


def label(img, text):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
    d.rectangle([0, img.height - 24, img.width, img.height], fill=(0, 0, 0))
    d.text((6, img.height - 22), text, font=f, fill=(255, 255, 0))
    return img


def guides(img):
    k = img.width / 1080.0
    d = ImageDraw.Draw(img)
    for y in (480, 700):
        d.line([(0, y * k), (img.width, y * k)], fill=(255, 0, 255), width=1)
    return img


def sheet(cells, cols, name, cw=270, ch=480):
    rows = int(math.ceil(len(cells) / float(cols)))
    S = Image.new('RGB', (cols * (cw + 6) + 6, rows * (ch + 6) + 6), (40, 40, 44))
    for i, c in enumerate(cells):
        c = c.resize((cw, ch), Image.LANCZOS)
        S.paste(c, (6 + (i % cols) * (cw + 6), 6 + (i // cols) * (ch + 6)))
    S.save(OUT + name)
    print('wrote', OUT + name)


CAP = 'the sky *flashes* red'


def frame(bgk, ovs, cap=CAP, w=540, h=960, show_guides=False):
    img = bg(bgk, w, h)
    img = draw(img, ovs)
    if cap:
        img = OV.draw_caption(img, cap)
    if show_guides:
        guides(img)
    return img


KINDS = {
    'lowbatt': lambda t: [{'kind': 'lowbatt', 'xy': (520, 310), 't': t, 'pct': 20}],
    'pill': lambda t: [{'kind': 'pill', 'xy': (520, 300), 't': t, 'text': 'LOW POWER MODE', 'icon': 'battery'},
                       {'kind': 'pill', 'xy': (520, 1340), 't': t - 0.1, 'text': 'AIRPLANE MODE', 'icon': 'plane'}],
    'pill2': lambda t: [{'kind': 'pill', 'xy': (520, 250), 't': t, 'text': 'ROTATE', 'icon': 'rotate', 'scale': 0.8},
                        {'kind': 'pill', 'xy': (520, 900), 't': t, 'text': 'LOCKED', 'icon': 'lock', 'scale': 0.8},
                        {'kind': 'pill', 'xy': (520, 1300), 't': t, 'text': 'CHARGING', 'icon': 'bolt', 'scale': 0.8}],
    'slider': lambda t: [{'kind': 'slider', 'xy': (520, 330), 't': t, 'value': min(1.0, 0.05 + max(0, t - 0.6) * 1.5),
                          'shake': 1.0 if t < 0.6 else 0.3}],
    'scope': lambda t: [{'kind': 'scope', 'xy': (540, 900), 'r': 430, 't': t}],
    'bezel': lambda t: [{'kind': 'bezel', 't': t, 'k': min(1.0, t / 0.5)}],
    'tint': lambda t: [{'kind': 'tint', 'color': (255, 210, 60), 'alpha': 0.25}],
    'dim': lambda t: [{'kind': 'dim', 'k': [1.0, 0.6, 0.3, 0.12][int(t * 3) % 4]}],
    'spinner': lambda t: [{'kind': 'spinner', 'xy': (520, 1100), 't': t, 'size': 120}],
    'timelapse': lambda t: [{'kind': 'timelapse', 'xy': (720, 330), 't': t, 'hours': 6, 'k': min(1.0, t / 1.0)}],
    'comment': lambda t: [{'kind': 'comment', 'xy': (520, 1460), 't': t, 'text': 'my battery: __%'}],
    'bigpct': lambda t: [{'kind': 'bigpct', 'xy': (520, 1150), 't': t, 'pct': 1}],
    'eyes': lambda t: [{'kind': 'eyes', 't': t, 'pairs': [(300, 1000, 70, 1), (720, 1040, 60, 2), (520, 1300, 90, 3),
                                                          (200, 300, 50, 4), (880, 1400, 55, 5, (1, -0.5))]}],
}
TIMES = {'lowbatt': [0.05, 0.15, 0.3, 1.0], 'pill': [0.06, 0.15, 0.3, 1.0], 'pill2': [0.06, 0.15, 0.3, 1.0],
         'slider': [0.1, 0.4, 0.8, 1.5], 'scope': [0.0], 'bezel': [0.1, 0.25, 0.4, 1.0], 'tint': [0.0],
         'dim': [0.0, 0.34, 0.67, 1.0], 'spinner': [0.05, 0.3, 0.55, 0.8], 'timelapse': [0.1, 0.4, 0.7, 1.2],
         'comment': [0.2, 0.6, 1.0, 1.8], 'bigpct': [0.08, 0.2, 0.5, 0.62], 'eyes': [0.05, 0.6, 1.5, 3.0]}

if __name__ == '__main__':
    kinds = sys.argv[2:] or list(KINDS)
    for kd in kinds:
        cells = []
        for b in ('sunny', 'red', 'navy'):
            for t in TIMES[kd]:
                img = frame(b, KINDS[kd](t), show_guides=True)
                cells.append(label(img, '%s %s t=%.2f' % (kd, b, t)))
        sheet(cells, len(TIMES[kd]), 'sheet_%s.png' % kd)
