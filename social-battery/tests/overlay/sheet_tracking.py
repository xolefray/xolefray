from common import *
O = load_overlay()
import avatar as A
from engine import project
from PIL import ImageDraw
names = ['medium', 'close', 'far', 'crowd', 'sit', 'lie', 'prone', 'roll90', 'carried', 'float', 'bent']
crowd_lv = [92, 85, 99, 0, 18, 96, 7, 50]
T = float(sys.argv[1]) if len(sys.argv) > 1 else 0.33
panels = []
for n in names:
    im = bg(n)
    m = meta(n)
    cam = m['cam']
    ov, dbg = [], []
    for i, (st, p) in enumerate(m['av']):
        pct = crowd_lv[i] if n == 'crowd' else {'close': 8, 'far': 92, 'lie': 0, 'carried': 0, 'roll90': 1}.get(n, 18)
        b = O.battery_badge(cam, st, p, pct, T + i * 0.13)
        ht = project(cam, A.head_top(st, p))
        hc = project(cam, A.head_center(st, p))
        dbg.append((ht, hc, b))
        if b:
            ov.append(b)
    im = O.draw_overlays(im, O.sort_badges(ov))
    im = O.draw_caption(im, 'Everyone can see your *battery*')
    d = ImageDraw.Draw(im)
    k = im.width / 1080.0
    hidden = 0
    for ht, hc, b in dbg:
        for (pt, col) in ((ht, (255, 0, 0)), (hc, (0, 255, 255))):
            x, y = pt[0] * k, pt[1] * k
            d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=col, outline=(0, 0, 0))
        if b:
            x, y = b['head_xy'][0] * k, b['head_xy'][1] * k
            d.line([x - 8, y, x + 8, y], fill=(0, 255, 0), width=3)
        else:
            hidden += 1
    for y in (480, 700, 715, 1560):
        d.line([0, y * k, im.width, y * k], fill=(255, 0, 255) if y in (480, 700) else (0, 200, 0), width=1)
    panels.append(label(im, '%s%s' % (n, ' hidden=%d' % hidden if hidden else '')))
sh = grid(panels, 6)
sh.save(D + 'badge_tracking.png')
print(sh.size)
