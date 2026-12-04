from common import *
O = load_overlay()
wall = bg('wall', 1080); grass = bg('grass', 1080); sky = bg('sky', 1080)
def cell(base, ov, box, txt, cap=None):
    im = O.draw_overlays(base.copy(), ov)
    if cap:
        im = O.draw_caption(im, cap)
    c = im.crop(box).resize((540, int(540 * (box[3] - box[1]) / (box[2] - box[0]))), Image.LANCZOS)
    return label(c, txt, size=18)
rows = []
sms = lambda t, **kw: dict({'kind': 'sms', 'xy': (520, 1000), 't': t, 'name': 'Maya', 'text': 'Meet me at the bench?', 'icon': 'smile', 'width': 720}, **kw)
B = (40, 760, 1040, 1260)
rows.append([cell(wall, [sms(t)], B, 'sms t=%.2f' % t) for t in (0.04, 0.1, 0.18, 0.3, 0.5)])
rows.append([cell(grass, [sms(t, out=0.6)], B, 'sms out t=%.2f' % t) for t in (0.62, 0.7, 0.8)] +
            [cell(sky, [sms(1.0, text='ok see you there!! (bring snacks)', name='Kevin', initial='K', tail='right')], B, 'sms variant'),
             cell(grass, [sms(1.0, width=600)], B, 'sms w600')])
DB = (340, 760, 1040, 1260)
rows.append([cell(wall, [{'kind': 'battery', 'xy': (560, 1100), 'pct': 15, 't': 1}, {'kind': 'drain', 'xy': (700, 1060), 't': t, 'text': '-3%'}], DB,
                  'drain t=%.2f' % t) for t in (0.03, 0.1, 0.3, 0.6, 0.8)])
NB = (140, 700, 940, 1500)
rows.append([cell(grass, [{'kind': 'fx', 'name': 'notes', 'xy': (540, 1400), 't': t, 'n': 8, 'spread': 420}], NB, 'notes t=%.1f' % t) for t in (0.3, 0.9, 1.7)] +
            [cell(wall, [{'kind': 'fx', 'name': 'eyecontact', 'xy': (300, 1100), 'xy2': (780, 1060), 't': t}], NB, 'eyecontact %.2f' % t) for t in (0.1, 0.3)])
TB = (40, 760, 1040, 1360)
rows.append([cell(wall, [{'kind': 'pricetag', 'xy': (520, 900), 't': t, 'text': 'EYE CONTACT', 'cost': '-3%', 'icon': 'eye'},
                         {'kind': 'pricetag', 'xy': (560, 1150), 't': t - 0.3, 'text': 'SMALL TALK', 'cost': '-10%', 'icon': 'chat', 'angle': 3}], TB, 'pricetag t=%.2f' % t)
             for t in (0.04, 0.12, 0.5)] +
            [cell(grass, [{'kind': 'pricetag', 'xy': (520, 1000), 't': 1, 'text': 'BIRTHDAY SONG', 'cost': '-5%', 'icon': 'cake'}], TB, 'pricetag cake'),
             cell(sky, [{'kind': 'fx', 'name': 'poweroff', 'xy': (540, 1050), 't': t, 'size': 90} for t in (0.12,)], TB, 'poweroff 0.12')])
w = max(sum(c.width for c in r) for r in rows)
sh = Image.new('RGB', (w + 40, sum(max(c.height for c in r) + 8 for r in rows) + 8), (24, 24, 28))
y = 8
for r in rows:
    x = 8
    for c in r:
        sh.paste(c, (x, y)); x += c.width + 8
    y += max(c.height for c in r) + 8
sh.save(D + 'cards.png'); print(sh.size)
