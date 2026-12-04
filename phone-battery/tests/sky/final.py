from common import *
import numpy as np, hashlib
cam = HOOK
d = PH.aim_dir(cam, 540, 320)
items = street()
sz = sized(cam, d, 42)
def fr(t, pct=41, prev=42, since=None):
    return {'cam': cam, 'items': items + PH.battery_sun(cam, pct, t, dir=d, size=sz, prev=prev, since=t if since is None else since), **PH.phone_look(42, t, center=(0, 0, 2))}
RR = R(1080, 1920)
f = fr(0.5)
RR.render(f)
ts = []
for i in range(3):
    t0 = time.time(); im = RR.render(f); ts.append(time.time() - t0)
im.save(OUT + 'final_hook_1080.png')
print('1080 render', [round(x, 3) for x in ts], 'items', len(f['items']), 'sun box', [round(v) for v in PH.sun_px(cam, d, sz, 41)])
# baseline without sun, with world.look
fb = {'cam': cam, 'items': items, **world.look('day', center=(0, 0, 2))}
RR.render(fb); t0 = time.time(); RR.render(fb); print('baseline (no sun, world.look) %.3f' % (time.time() - t0))
# python cost of sun + look per frame (cached), over a tick sequence
t0 = time.time()
for k in range(60):
    t = k / 30.0
    PH.battery_sun(cam, 41, t, dir=d, size=sz, prev=42, since=t); PH.phone_look(42, t)
print('sun+look python cost per frame (warm, 60 frames incl. tick) %.4f s' % ((time.time() - t0) / 60))
t0 = time.time()
for k in range(30):
    t = 5 + k / 30.0
    PH.battery_sun(cam, 3, t, dir=d, size=sz); PH.phone_look(20, t, 'alert')
print('flashing 3%% + alert per frame %.4f s' % ((time.time() - t0) / 30))
# determinism
a = np.asarray(RR.render(fr(0.13))); PH._IMG.clear(); b = np.asarray(RR.render(fr(0.13)))
print('deterministic (cache cleared between):', bool((a == b).all()))
print('items: battery_sun', len(PH.battery_sun(cam, 42, 0, dir=d)), 'status_icon', len(PH.status_icon(cam, 'wifi', 0)), 'cord', len(PH.cord_items(0, 1)))
for rep in range(2):
    t0 = time.time()
    for k in range(60):
        t = k / 30.0
        PH.battery_sun(cam, 41, t, dir=d, size=sz, prev=42, since=t); PH.phone_look(42, t)
    print('pass', rep, 'sun+look per frame %.4f s' % ((time.time() - t0) / 60))
