"""Per-cam frame time (set alone, 1080x1920, warm cache): python3 tests/safehouse/timing.py"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from engine import Renderer
import set_safehouse as S
R = Renderer(1080, 1920)
for name, cam in S.CAMS.items():
    base = name in ('establish', 'mustache_close', 'glass_set', 'choke_close', 'action_wide', 'faucet_close')
    ts = []
    for i in range(3):
        t = 0.3 * i
        t0 = time.time()
        items = S.basement_items(t, chair_tip=1.0 if name == 'action_wide' else None) if base else S.interro_items(t)
        look = S.basement_look() if base else S.interro_look()
        R.render({'cam': cam, 'items': items, **look})
        ts.append(time.time() - t0)
    print(f'{name:16s} first {ts[0]:.2f}s  warm {min(ts[1:]):.2f}s')
print('load', os.getloadavg())
