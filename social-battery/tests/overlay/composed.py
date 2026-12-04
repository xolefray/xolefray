from common import *
O = load_overlay()
m = meta('medium'); st, p = m['av'][0]
im = bg('medium', 1080)
b = O.battery_badge(m['cam'], st, p, 18, 0.4)
print(b)
ov = [b, {'kind': 'sms', 'xy': (500, 1440), 't': 0.6, 'name': 'Maya', 'text': 'Meet me at the bench?', 'icon': 'smile', 'width': 720}]
im = O.draw_overlays(im, ov)
im = O.draw_caption(im, '*Maya* texted him')
im.save(D + 'composed.png')
im.resize((540, 960), Image.LANCZOS).save('/tmp/claude-0/s/714573422543/scratchpad/comp540.png')
