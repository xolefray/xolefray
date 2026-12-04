from harness import *
import avatar as A
ims = []
ts = (0.05, 0.2, 0.5, 1.0, 1.6, 2.6)
milo = A.avatar_items('milo', {'pos': (0, 0, 0), 'face': 'shocked'})
for t in ts:
    it = floor_items(wall=False) + milo + P.confetti((0.0, 5.0, 1.5), t, n=60, seed=3, spread=3.0, floor=0.0)
    ims.append(label(render(orbit((0, 3.8, 0), 22, 0, 6, 40), it), 'confetti t=%.2f' % t))
sheet(ims, 6, OUT + '/confetti.png')
# determinism
a = P.confetti((0, 5, 1.5), 0.7, n=60, seed=3)
b = P.confetti((0, 5, 1.5), 0.7, n=60, seed=3)
same = all(np.allclose(x['m'], y['m']) and x['color'] == y['color'] and x['size'] == y['size'] for x, y in zip(a, b))
print('DETERMINISM same call twice identical:', same, len(a), len(b))
mx = 0; jumps = 0
prev = None
for k in range(0, 91):
    t = k / 30
    c = [it for it in P.confetti((0, 5, 1.5), t, n=60, seed=3, floor=0.0) if it['kind'] == 'box']
    pos = np.array([it['m'][:3, 3] for it in c]); cols = [it['color'] for it in c]
    if prev is not None:
        d = np.linalg.norm(pos - prev[0], axis=1).max()
        mx = max(mx, d)
        assert cols == prev[1]
    prev = (pos, cols)
print('SMOOTHNESS max per-frame move over 0..3s @30fps: %.3f units; colours/identity stable: True' % mx)
c2 = P.confetti((0, 5, 1.5), 0.7, n=30, seed=3)
print('PREFIX stable (n=30 vs n=60 share first 30 pieces):', all(np.allclose(x['m'], y['m']) for x, y in zip([i for i in a if i['kind']=='box'][:30], [i for i in c2 if i['kind']=='box'])))
