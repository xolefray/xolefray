from common import *
O = load_overlay()
T = float(sys.argv[1]) if len(sys.argv) > 1 else 0.07
levels = [100, 92, 50, 49, 18, 15, 14, 8, 3, 1, 0]
panels = []
for name in ('cream', 'wall', 'sky', 'grass'):
    im = Image.new('RGB', (1080, 1920), (242, 236, 222)) if name == 'cream' else bg(name, 1080)
    ov = []
    for i, p in enumerate(levels):
        col, row = i % 2, i // 2
        ov.append({'kind': 'battery', 'xy': (290 + col * 420, 790 + row * 142), 't': T, 'pct': p, 'scale': 1.0})
    im = O.draw_overlays(im, ov)
    im = O.draw_caption(im, 'Everyone can see your *social battery*')
    panels.append(label(im, name + ' t=%.2f' % T, size=34))
# scales panel
im = bg('grass', 1080)
ov = []
ys = 760
for sc in (0.35, 0.6, 1.0, 1.6):
    xs = 80
    for p in ((18, 8, 0) if sc < 1.5 else (18,)):
        w, h = O.badge_size(p, sc)
        ov.append({'kind': 'battery', 'xy': (xs + w / 2, ys + h / 2), 't': T, 'pct': p, 'scale': sc})
        xs += w + 26
    ys += O.badge_size(18, sc)[1] + 40
im = O.draw_overlays(im, ov)
panels.append(label(im, 'scales 0.35 0.6 1.0 1.6', size=34))
sh = grid(panels, 5, pad=10)
sh.save(D + 'badge_levels.png')
sh.resize((sh.width // 2, sh.height // 2), Image.LANCZOS).save('/tmp/claude-0/s/714573422543/scratchpad/levels_half.png')
panels[0].crop((40, 700, 1080, 1600)).save('/tmp/claude-0/s/714573422543/scratchpad/levels_crop.png')
print('ok')
