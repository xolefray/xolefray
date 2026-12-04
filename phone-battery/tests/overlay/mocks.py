"""combined shot mocks through the LIVE overlay module. usage: python3 mocks.py [w]"""
import sys
sys.argv = [sys.argv[0], 'live'] + sys.argv[1:]
sys.path.insert(0, '/home/user/xolefray/phone-battery/tests/overlay')
import harness as H
import overlay as OV

W = int(sys.argv[2]) if len(sys.argv) > 2 else 540
Hh = W * 16 // 9
mocks = [
    ('S04 lowbatt', 'red', [{'kind': 'tint', 'color': (255, 30, 40), 'alpha': 0.18},
                            {'kind': 'lowbatt', 'xy': (520, 310), 't': 0.9, 'pct': 20}],
     'and a giant yellow *warning* pops over the clouds'),
    ('S06 lpm', 'sunny', [{'kind': 'tint', 'color': (255, 200, 40), 'alpha': 0.22},
                          {'kind': 'pill', 'xy': (520, 290), 't': 0.8, 'text': 'LOW POWER MODE', 'icon': 'battery',
                           'scale': 0.85}], 'Somebody turned on *Low Power Mode*.'),
    ('S07 slider 5%', 'sunny', [{'kind': 'dim', 'k': 0.45},
                                {'kind': 'slider', 'xy': (520, 330), 't': 0.6, 'value': 0.05, 'shake': 1.0}],
     'she just *yells* at it'),
    ('S07 slider 100%', 'sunny', [{'kind': 'slider', 'xy': (520, 330), 't': 2.0, 'value': 1.0, 'shake': 0.2},
                                  {'kind': 'fx', 'name': 'flash', 't': 0.05}],
     'until the brightness goes back *up*'),
    ('S08 airplane', 'sunny', [{'kind': 'pill', 'xy': (520, 1560), 't': 0.8, 'text': 'AIRPLANE MODE', 'icon': 'plane',
                                'scale': 0.85}], 'The worst part is *Airplane Mode*.'),
    ('S11 scope', 'sunny', [{'kind': 'scope', 'xy': (540, 900), 'r': 430, 't': 0.5}],
     "There wasn't a real *sky* up there."),
    ('S12 rotate', 'sunny', [{'kind': 'pill', 'xy': (520, 300), 't': 0.8, 'text': 'ROTATED', 'icon': 'rotate',
                              'scale': 0.85}], 'turned their screen *horizontal*'),
    ('S13 bezel', 'sunny', [{'kind': 'bezel', 't': 1.0, 'k': 1.0}], 'Our whole town lives inside a *phone*.'),
    ('S14 arrow', 'sunny', [{'kind': 'arrow', 'xy': (905, 205), 't': 0.4, 'angle': 315, 'size': 260}],
     'look at the top *corner* of your screen'),
    ('S16 spinner', 'red', [{'kind': 'dim', 'k': 0.7}, {'kind': 'spinner', 'xy': (520, 1050), 't': 0.4}],
     'My dog just *froze*'),
    ('S17 timelapse', 'sunny', [{'kind': 'timelapse', 'xy': (720, 330), 't': 1.2, 'hours': 6, 'k': 1.0}],
     'for *six* hours'),
    ('S18 comment', 'sunny', [{'kind': 'comment', 'xy': (520, 1470), 't': 1.6, 'text': 'my battery: __%'}],
     'Leave a *comment* with your battery'),
    ('S19 1%', 'red', [{'kind': 'dim', 'k': OV.dim_flicker(0.37, 0.6)},
                       {'kind': 'bigpct', 'xy': (520, 320), 't': 0.6, 'pct': 1, 'scale': 0.9}],
     'did it just drop to *one* percent?'),
    ('S19 final', 'navy', [{'kind': 'eyes', 't': 1.3, 'pairs': [(250, 1000, 64, 11), (420, 980, 70, 12),
                                                                (690, 1010, 66, 13), (850, 1060, 56, 14),
                                                                (560, 300, 60, 15, (0, 1))]},
                           {'kind': 'endcard', 't': 1.2, 'lines': ['COMMENT YOUR', '*BATTERY %*'], 'y': 1260,
                            'icons': 'battery'}], None),
]
cells = []
for name, b, ovs, cap in mocks:
    img = H.frame(b, ovs, cap=cap, w=W, h=Hh)
    if W >= 1080:
        img.save(H.OUT + 'mock_%s.png' % name.split()[0] + ('_' + name.split()[1] if len(name.split()) > 1 else ''))
    cells.append(H.label(img, name))
H.sheet(cells, 7, 'mocks.png' if W < 1080 else 'mocks_full.png', 270, 480)
