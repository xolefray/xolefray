"""timing: python3 tests/restaurant/timing.py -> per-cam render time of the set alone at 1080x1920 (after warm-up)."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from engine import Renderer
import set_restaurant as S
R = Renderer(1080, 1920)
street = ('stretcher', 'street_wide')
for warm in (True, False):
    for name, cam in S.CAMS.items():
        for mode in ('candle', 'police'):
            t = 1.0833
            pol = 1.0 if mode == 'police' else 0.0
            t0 = time.time()
            if name == 'backdrop':
                fr = {'cam': cam, 'items': S.backdrop_items(t), **S.backdrop_look()}
            elif name in street:
                fr = {'cam': cam, 'items': S.street_out_items(t, cam=cam, police=pol, tape=0.2),
                      **S.street_out_look(t, pol)}
            else:
                fr = {'cam': cam, 'items': S.restaurant_items(t, cam=cam, police=pol, tape=0.2 if pol else None,
                                                              kitchen=0.5),
                      **S.restaurant_look(mode, t)}
            R.render(fr)
            if not warm:
                print(f'{name:13s} {mode:7s} {len(fr["items"]):4d} items {time.time() - t0:.2f}s')
