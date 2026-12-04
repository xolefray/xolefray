"""full-res (1080x1920) close-up crops of each new kind. usage: python3 closeups.py [dev|live]"""
import sys
sys.argv = [sys.argv[0], sys.argv[1] if len(sys.argv) > 1 else 'dev']
sys.path.insert(0, '/home/user/xolefray/phone-battery/tests/overlay')
import harness as H
from PIL import Image

items = [
    ('lowbatt', 'red', [{'kind': 'lowbatt', 'xy': (520, 310), 't': 1.0, 'pct': 20}], (100, 120, 960, 500)),
    ('pill LPM', 'sunny', [{'kind': 'pill', 'xy': (520, 300), 't': 1.0, 'text': 'LOW POWER MODE', 'icon': 'battery'}],
     (60, 200, 980, 400)),
    ('pill AIR', 'sunny', [{'kind': 'pill', 'xy': (520, 300), 't': 1.0, 'text': 'AIRPLANE MODE', 'icon': 'plane'}],
     (60, 200, 980, 400)),
    ('slider', 'sunny', [{'kind': 'slider', 'xy': (520, 330), 't': 1.0, 'value': 0.05}], (100, 220, 940, 440)),
    ('slider100', 'red', [{'kind': 'slider', 'xy': (520, 330), 't': 1.0, 'value': 1.0}], (100, 220, 940, 440)),
    ('timelapse', 'sunny', [{'kind': 'timelapse', 'xy': (720, 330), 't': 1.0, 'hours': 6, 'k': 0.43}],
     (480, 220, 980, 440)),
    ('comment', 'sunny', [{'kind': 'comment', 'xy': (520, 1470), 't': 3.0, 'text': 'my battery: __%'}],
     (60, 1370, 980, 1580)),
    ('spinner', 'navy', [{'kind': 'spinner', 'xy': (300, 1100), 't': 0.5, 'size': 120},
                         {'kind': 'spinner', 'xy': (700, 1100), 't': 0.5, 'size': 120}], (200, 1000, 800, 1200)),
    ('bigpct', 'navy', [{'kind': 'bigpct', 'xy': (520, 1150), 't': 0.5, 'pct': 1}], (130, 940, 920, 1360)),
    ('eyes', 'navy', [{'kind': 'eyes', 't': 1.5, 'pairs': [(300, 1100, 90, 3), (700, 1100, 90, 7)]}],
     (150, 1000, 850, 1200)),
    ('scope', 'sunny', [{'kind': 'scope', 'xy': (540, 900), 'r': 430, 't': 0}], (60, 420, 640, 960)),
    ('bezel', 'sunny', [{'kind': 'bezel', 't': 1, 'k': 1.0}], (0, 0, 700, 400)),
]
cells = []
for name, b, ovs, box in items:
    img = H.frame(b, ovs, cap=None, w=1080, h=1920)
    c = img.crop(box)
    H.label(c, name)
    cells.append(c)
W = 1900
rows, x, y, rh = [], 0, 0, 0
S = Image.new('RGB', (W, 2600), (40, 40, 44))
for c in cells:
    if x + c.width > W:
        x, y = 0, y + rh + 8
        rh = 0
    S.paste(c, (x, y))
    x += c.width + 8
    rh = max(rh, c.height)
S = S.crop((0, 0, W, y + rh))
S.save(H.OUT + 'closeups.png')
print('wrote', H.OUT + 'closeups.png', S.size)
