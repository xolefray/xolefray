"""Perf check: each CAM with the set alone at 1080x1920 (min of 3 after a warm-up)."""
import sys, time
sys.path.insert(0, '/home/user/xolefray/twitch')
from engine import Renderer
import set_mafia as S
R = Renderer(1080, 1920)
mini = {'sea': (S.sea_items, S.sea_look), 'mayor': (S.mayor_items, S.mayor_look), 'flagpole': (S.flagpole_items, S.flagpole_look)}
for name, cam in S.CAMS.items():
    if name in mini:
        fi, fl = mini[name]
        mk = lambda t: {'cam': cam, 'items': fi(t), **fl()}
    else:
        dk = 0.3 if name.startswith('doors') else None
        mk = lambda t: {'cam': cam, 'items': S.warehouse_items(t, doors=dk, map_k=0.8), **S.warehouse_look()}
    R.render(mk(0.0))
    ts = []
    for i in range(3):
        t0 = time.time(); R.render(mk(0.4 + 0.033 * i)); ts.append(time.time() - t0)
    print(f'{name:14s} {min(ts):.3f}s')
