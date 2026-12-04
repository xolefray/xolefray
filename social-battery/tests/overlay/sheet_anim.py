from common import *
O = load_overlay()
base = bg('wall', 1080)
CX, CY = 540, 1000
def cell(ov, txt):
    im = O.draw_overlays(base.copy(), ov)
    c = im.crop((CX - 250, CY - 170, CX + 250, CY + 130))
    return label(c, txt, size=20)
rows = []
# 1 drop 18 -> 15 (since 0..0.5)
rows.append([cell([{'kind': 'battery', 'xy': (CX, CY), 'pct': 15, 'prev': 18, 'since': i * 0.05, 't': 2.0 + i * 0.05}],
                  'drop 18>15 since=%.2f' % (i * 0.05)) for i in range(11)])
# 2 red flash cycle at 8
rows.append([cell([{'kind': 'battery', 'xy': (CX, CY), 'pct': 8, 't': i * 0.03}], 'red 8%% t=%.2f' % (i * 0.03))
             for i in range(11)])
# 3 drop 3 -> 1 then 1 -> 0 shutdown + poweroff
cells = []
for i in range(11):
    s = i * 0.06
    b = {'kind': 'battery', 'xy': (CX, CY), 'pct': 0, 'prev': 1, 'since': s, 't': 5 + s}
    ov = [b, O.poweroff_at(b, s)]
    cells.append(cell(ov, '1>0 + poweroff %.2f' % s))
rows.append(cells)
# 4 0% blink
rows.append([cell([{'kind': 'battery', 'xy': (CX, CY), 'pct': 0, 't': i * 0.1}], '0%% blink t=%.1f' % (i * 0.1))
             for i in range(11)])
# 5 drop 8->6 with drain popup
cells = []
for i in range(11):
    s = i * 0.08
    b = {'kind': 'battery', 'xy': (CX, CY), 'pct': 6, 'prev': 8, 'since': s, 't': 3 + s}
    cells.append(cell([b, O.drain_at(b, s, '-2%')], '8>6 + drain %.2f' % s))
rows.append(cells)
sh = grid([c for r in rows for c in r], 11, pad=4)
sh.save(D + 'badge_anim.png')
sh.resize((sh.width // 2, sh.height // 2), Image.LANCZOS).save('/tmp/claude-0/s/714573422543/scratchpad/anim_half.png')
print(sh.size)
