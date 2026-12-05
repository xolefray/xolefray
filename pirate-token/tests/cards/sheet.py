"""Test sheets for cards.py.

    python3 tests/cards/sheet.py            -> sheets in tests/cards/out/, full-res frames, determinism check

Every card is drawn on a 540x960 mid-blue gradient at its default xy. Each sheet cell is cropped to
the card's band so the details are readable; the full frame is saved too.
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, ROOT)

import overlay as _ov  # noqa: E402
import cards  # noqa: E402

OUT = os.path.join(HERE, 'out')
os.makedirs(OUT, exist_ok=True)


def bg(w=540, h=960):
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    top, bot = np.array([96, 164, 236], np.float32), np.array([52, 118, 200], np.float32)
    col = top * (1 - y) + bot * y
    arr = np.repeat(col[:, None, :], w, axis=1).clip(0, 255).astype(np.uint8)
    return Image.fromarray(arr, 'RGB')


def label(im, text):
    out = Image.new('RGB', (im.width, im.height + 24), (20, 20, 30))
    out.paste(im, (0, 24))
    d = ImageDraw.Draw(out)
    f = _ov._font(18, 800)
    d.text((6, 3), text, font=f, fill=(255, 226, 58))
    return out


def sheet(name, cells, cols=3, crop=None):
    """cells: list of (label, PIL image). crop: (y0, y1) in 540x960 space, or None for the full frame."""
    tiles = []
    for lab, im in cells:
        if crop:
            im = im.crop((0, crop[0], im.width, crop[1]))
        tiles.append(label(im.copy(), lab))
    w, h = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    S = Image.new('RGB', (cols * (w + 6) + 6, rows * (h + 6) + 6), (30, 30, 30))
    for i, tl in enumerate(tiles):
        S.paste(tl, (6 + (i % cols) * (w + 6), 6 + (i // cols) * (h + 6)))
    path = os.path.join(OUT, name + '.png')
    S.save(path)
    return path


def cells_for(kind, frames):
    out = []
    for ov, lab in frames:
        out.append((lab, cards.draw(bg(), ov)))
    return out


def main():
    paths = []
    # counter
    fr = [({'kind': 'counter', 'xy': (540, 1380), 't': t, 'chests': 40000, 'tokens': 0, 'stamp_at': 1.1},
           't=%.2f' % t) for t in (0.05, 0.3, 0.9, 1.15, 2.0)]
    paths.append(sheet('counter', [(lab, cards.draw(bg(), ov)) for ov, lab in fr], cols=3, crop=(585, 800)))

    # timer
    tf = [({'kind': 'timer', 'xy': (540, 330), 't': 1.0, 'label': 'FINAL', 'seconds': s},
           'secs=%s' % s) for s in (120, 119.95, 9.4, 0)]
    tf.append(({'kind': 'timer', 'xy': (540, 330), 't': 0.08, 'label': 'FINAL', 'seconds': 120.0}, 'slam t=0.08'))
    paths.append(sheet('timer', [(lab, cards.draw(bg(), ov)) for ov, lab in tf], cols=3, crop=(40, 270)))

    # toast
    tt = [({'kind': 'toast', 'xy': (430, 860), 't': t,
            'rows': ['Player left the party'] * 3, 'times': [0.0, 0.4, 0.8],
            'title': '3 Players Left the Party'}, 't=%.2f' % t) for t in (0.1, 0.5, 0.9, 1.3, 2.0)]
    paths.append(sheet('toast', [(lab, cards.draw(bg(), ov)) for ov, lab in tt], cols=3, crop=(395, 580)))

    # blocked
    bf = [({'kind': 'blocked', 'xy': (540, 1320), 't': t, 'name': 'THE BOYS', 'text': 'blocked your number'},
           't=%.2f' % t) for t in (0.05, 0.2, 0.4, 1.5)]
    paths.append(sheet('blocked', [(lab, cards.draw(bg(), ov)) for ov, lab in bf], cols=2, crop=(580, 745)))

    # banner
    bn = [({'kind': 'banner', 'xy': (540, 1250), 't': t, 'title': 'PIRATE TOKEN', 'sub': '1 IN 137,500',
            'mythic': True, 'width': 820}, 't=%.2f' % t) for t in (0.05, 0.3, 1.2)]
    bn.append(({'kind': 'banner', 'xy': (540, 1250), 't': 1.0, 'title': 'PIRATE TOKEN!', 'sub': None,
                'mythic': True, 'width': 820}, 'sub=None t=1.0'))
    paths.append(sheet('banner', [(lab, cards.draw(bg(), ov)) for ov, lab in bn], cols=2, crop=(500, 750)))

    for p in paths:
        print('sheet', p)
    return paths


def full_res(kinds_t=None):
    """Each card once at 1080x1920 at its default xy, written as individual PNGs."""
    base = Image.new('RGB', (1080, 1920))
    arr = np.asarray(bg(1080, 1920))
    base = Image.fromarray(arr, 'RGB')
    specs = {
        'counter': {'kind': 'counter', 'xy': (540, 1380), 't': 2.0, 'chests': 40000, 'tokens': 0, 'stamp_at': 1.1},
        'timer': {'kind': 'timer', 'xy': (540, 330), 't': 1.0, 'label': 'FINAL', 'seconds': 120.0},
        'toast': {'kind': 'toast', 'xy': (430, 860), 't': 2.0, 'rows': ['Player left the party'] * 3,
                  'times': [0.0, 0.4, 0.8], 'title': '3 Players Left the Party'},
        'blocked': {'kind': 'blocked', 'xy': (540, 1320), 't': 1.5, 'name': 'THE BOYS',
                    'text': 'blocked your number'},
        'banner': {'kind': 'banner', 'xy': (540, 1250), 't': 1.2, 'title': 'PIRATE TOKEN', 'sub': '1 IN 137,500',
                   'mythic': True, 'width': 820},
    }
    paths = []
    for name, ov in specs.items():
        im = cards.draw(base, ov)
        p = os.path.join(OUT, 'full_%s.png' % name)
        im.save(p)
        paths.append(p)
        print('full', p, im.size)
    return paths


def determinism():
    base = bg(1080, 1920)
    ov = {'kind': 'toast', 'xy': (430, 860), 't': 0.9, 'rows': ['Player left the party'] * 3,
          'times': [0.0, 0.4, 0.8], 'title': '3 Players Left the Party'}
    cases = [
        {'kind': 'counter', 'xy': (540, 1380), 't': 0.6, 'chests': 40000, 'tokens': 0, 'stamp_at': 1.1},
        {'kind': 'timer', 'xy': (540, 330), 't': 0.6, 'label': 'FINAL', 'seconds': 9.4},
        ov,
        {'kind': 'blocked', 'xy': (540, 1320), 't': 0.1, 'name': 'THE BOYS', 'text': 'blocked your number'},
        {'kind': 'banner', 'xy': (540, 1250), 't': 0.5, 'title': 'PIRATE TOKEN', 'sub': '1 IN 137,500'},
    ]
    ok = True
    for c in cases:
        a = cards.draw(base, dict(c)).tobytes()
        b = cards.draw(base, dict(c)).tobytes()
        same = a == b
        ok &= same
        print('determinism', c['kind'], 'identical' if same else 'DIFFERENT')
    return ok


def bboxes():
    """Measured pixel bounding box of each card at its default xy (1080x1920), vs a blank frame."""
    blank = Image.new('RGB', (1080, 1920), (0, 0, 0))
    specs = {
        'counter': {'kind': 'counter', 'xy': (540, 1380), 't': 2.0, 'chests': 40000, 'tokens': 0, 'stamp_at': 1.1},
        'timer': {'kind': 'timer', 'xy': (540, 330), 't': 1.0, 'label': 'FINAL', 'seconds': 120.0},
        'toast': {'kind': 'toast', 'xy': (430, 860), 't': 2.0, 'rows': ['Player left the party'] * 3,
                  'times': [0.0, 0.4, 0.8], 'title': '3 Players Left the Party'},
        'toast_rows_only': {'kind': 'toast', 'xy': (430, 860), 't': 0.9, 'rows': ['Player left the party'] * 3,
                            'times': [0.0, 0.4, 0.8], 'title': '3 Players Left the Party'},
        'blocked': {'kind': 'blocked', 'xy': (540, 1320), 't': 1.5, 'name': 'THE BOYS',
                    'text': 'blocked your number'},
        'banner': {'kind': 'banner', 'xy': (540, 1250), 't': 1.2, 'title': 'PIRATE TOKEN', 'sub': '1 IN 137,500',
                   'mythic': True, 'width': 820},
        'banner_nosub': {'kind': 'banner', 'xy': (540, 1250), 't': 1.2, 'title': 'PIRATE TOKEN!', 'sub': None,
                         'mythic': True, 'width': 820},
    }
    res = {}
    for name, ov in specs.items():
        im = cards.draw(blank, ov)
        arr = np.asarray(im).astype(np.int32).sum(axis=2)
        ys, xs = np.nonzero(arr > 30)
        if len(xs):
            res[name] = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
        print('bbox', name, res.get(name))
    return res


def measure_texts():
    """Cap heights (ref px = font px * cap ratio) and text widths of the key words at 1080 scale."""
    from overlay import _font
    import cards as c_
    r = c_._CAP_RATIO
    rows = [
        ('counter number 40,000', c_._cap_px(84), '40,000'),
        ('counter label CHESTS OPENED', c_._cap_px(40), 'CHESTS OPENED'),
        ('counter TOKENS label', c_._cap_px(40), 'TOKENS'),
        ('counter red 0', c_._cap_px(96), '0'),
        ('blocked name THE BOYS', c_._cap_px(54), 'THE BOYS'),
        ('blocked text (46 px font)', 46, 'blocked your'),
        ('blocked no-sign ring (px across)', None, None),
        ('stamp BLOCKED', c_._cap_px(34), 'BLOCKED'),
        ('toast row text', c_._cap_px(34), 'Player left the party'),
        ('toast title line', c_._cap_px(44), '3 Players Left'),
        ('banner title (outline 6 px)', 66, 'PIRATE TOKEN'),
    ]
    out = {}
    for name, px, txt in rows:
        if px is None:
            print('measure', name, '-> 124 px across (icon canvas 130, ring box 3..127)')
            continue
        f = _font(px, 900)
        w = f.getlength(txt) if txt else 0
        print('measure %-34s font %.1f  cap %.1f px  width %.0f px' % (name, px, px * r, w))
        out[name] = (px, px * r, w)
    return out


if __name__ == '__main__':
    t0 = time.time()
    main()
    full_res()
    determinism()
    bboxes()
    measure_texts()
    print('done in %.1fs' % (time.time() - t0))
