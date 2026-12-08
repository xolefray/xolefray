"""determinism + full-res timing"""
import sys, os, time, pickle
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import numpy as np
import fx_ss as F, set_town as T
from engine import Renderer
from world import look

def sig(items):
    out = []
    for it in items:
        d = {k: (np.round(np.asarray(v, float), 6).tolist() if k == 'm' else v) for k, v in it.items() if k != 'img'}
        out.append(repr(sorted(d.items())))
    return out

pose = {'pos': (0, 0, 0), 'arm_r': (80, 0), 'face': 'shocked'}
calls = {
    'bolt': lambda t: F.bolt((0, 3, 0), (20, 3, 5), t, seed=3),
    'arcs': lambda t: F.arcs((0, 3, 0), t, seed=1),
    'sparks': lambda t: F.sparks((0, 3, 0), t, seed=1),
    'xray': lambda t: F.xray_items('milo', pose, 1.0, t),
    'spike': lambda t: F.spike_hair('milo', pose),
    'aura': lambda t: F.aura('milo', pose, t),
    'puff': lambda t: F.puff((0, 1, 0), t),
    'flames': lambda t: F.flames((0, 0, 0), 1.5, t),
    'fire': lambda t: F.house_fire(t, 1.0),
    'shock': lambda t: F.shockwave((0, 0, 0), t * 0.5),
    'explode': lambda t: F.explode((0, 1, 0), t * 0.5),
    'space': lambda t: F.space_items(t, 1.0, 0.5),
}
for n, f in calls.items():
    a, b = sig(f(0.2)), sig(f(0.2))
    assert a == b, n
    # within one 1/15 s step the bolt geometry must not reshuffle
    if n == 'bolt':
        c, d = sig(f(0.201)), sig(f(1 / 15 * 4))
        print('bolt same-step identical:', c == a, ' next-step differs:', c != d)
    print(f'{n:8s} deterministic  {len(f(0.2))} items')
R = Renderer(1080, 1920)
town = list(T.town_items(time='night'))
pose2 = {'pos': (3.6, 0, -5.6), 'arm_r': (70, 10), 'face': 'shocked'}
frames = {
    'xray+bolt+arcs town': {'cam': {'pos': (3.6, 4.0, 8.0), 'target': (3.6, 3.4, -5.6), 'fov': 40},
                            'items': town + F.xray_items('milo', pose2) + F.bolt((-8, 4, 1.8), (11, 3, 13), 0.1, width=0.3)
                            + F.arcs((5, 3.6, -4), 0.1), **look('night', center=(3.6, 0, -5.6))},
    'house_fire town': {'cam': dict(T.CAMS['street_wide']), 'items': list(T.town_items()) + F.house_fire(0.5, 1.0),
                        **look('day', center=(0, 0, -6))},
    'space wide': {'cam': F.CAMS['space_wide'], 'items': F.space_items(0.5, 1.0, 0.5), **F.SPACE_LOOK},
}
for n, fr in frames.items():
    R.render(fr)
    t0 = time.time(); im = R.render(fr); dt = time.time() - t0
    t0 = time.time(); fr['items'] = list(fr['items']); dtb = 0
    im.save(f'{ROOT}/tests/fx/full_{n.split()[0].replace("+","_")}.png')
    print(f'{n:22s} {len(fr["items"])} items  render {dt:.2f}s @1080x1920')
t0 = time.time()
for i in range(10):
    F.house_fire(i * 0.033, 1.0); F.space_items(i * 0.033, 1.0, 0.5); F.xray_items('milo', pose2, 1, i * 0.03)
print('build cost per frame (fire+space+xray):', round((time.time() - t0) / 10, 3), 's')
