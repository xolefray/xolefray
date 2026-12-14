import sys, time, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))   # project root
sys.path.insert(0, ROOT)
import numpy as np
from engine import Renderer, project
import avatar as A, props as P, creatures as C, set_town as T, set_sky as S, overlay as O, world as Wd
from world import look, W
from PIL import Image
R = Renderer(1080, 1920)
out = []
def shot(name, fr, cap=None, ov=None):
    t0=time.time(); im = R.render(fr); dt=time.time()-t0
    t0=time.time(); im = R.render(fr); dt2=time.time()-t0
    if ov: im = O.draw_overlays(im, ov, 0.0)
    if cap: im = O.draw_caption(im, cap)
    im.save(f'{ROOT}/ref/film6/lookdev/ld_{name}.png'); out.append(im)
    print(name, len(fr['items']), 'items', f'{dt:.2f}s first, {dt2:.2f}s warm')

# 1. S01 b1 frame 0
la = T.TOWN['lawn_a']; ring = T.TOWN['lawn_a_ring']
p1 = A.float_idle({'pos': (la[0], 2.2, la[2]), 'yaw': 15, 'face': 'shocked', 'glow': 0.35}, 0.3)
p2 = A.float_idle({'pos': (T.TOWN['lawn_a2'][0], 6.5, T.TOWN['lawn_a2'][2]), 'yaw': 10, 'face': 'talk'}, 1.1)
items = list(T.town_items()) + Wd.town_sky() + A.avatar_items('town1', p1) + A.avatar_items('town2', p2)
items += P.rope(ring, A.ring_point('town1', p1, 'l'), sag=0.15)
cam = {'pos': (la[0]+1.5, 2.2, la[2]+15.5), 'target': (la[0]+0.3, 5.0, la[2]), 'fov': 40}
fx, fy, _ = project(cam, (la[0], 2.2, la[2]))
shot('s01_b1', {'cam': cam, 'items': items, **look('day', center=la, radius=30)}, 'In this town, every time',
     [{'kind':'fx','name':'lift','xy':(fx,fy),'t':0.4,'w':300}])

# 2. S01 b3 kid close-up
k = A.float_idle({'pos': W['kid'], 'yaw': 8, 'face': 'bored', 'arm_r': (38,-30), 'prop_r': {'name':'toothbrush','rot':(0,60,0)}}, 0.7)
hc = A.head_center('tbkid', k)
items = Wd.kid_cloud_items() + Wd.town_sky() + list(T.town_items()) + A.avatar_items('tbkid', k)
cam = {'pos': (hc[0]+1.0, hc[1]+0.6, hc[2]+9.0), 'target': (hc[0], hc[1]+1.9, hc[2]), 'fov': 34}
shot('s01_b3', {'cam': cam, 'items': items, **look('day', shadows=None)}, 'He told his mom')

# 3. S05 Vince hero
M = S.MANSION(W['mansion'], 0)
v = A.arms_crossed({'pos': M['balcony_lean'], 'yaw': 0, 'face': 'smug'})
items = Wd.town_sky() + list(T.town_items()) + A.avatar_items('vince', v)
shot('s05_hero', {'cam': M['hero_cam'], 'items': items, **look('day', center=M['balcony'], radius=30)}, 'the richest kid in town')

# 4. S13 island: Vince hoists vault, Milo flat
I = S.ISLAND(W['island'])
vp = A.hoist_overhead({'pos': (-2.0, 400, 1.5), 'yaw': 20, 'face': 'yell', 'glow': 0.6})
mp = A.lie_back({'pos': (4.5, 400, 3.0), 'yaw': -70, 'face': 'dizzy', 'backpack': False})
items = S.island_items(W['island']) + A.avatar_items('vince', vp) + A.avatar_items('milo', mp)
items += P.prop('vault', pos=tuple(np.array(A.overhead_point('vince', vp)) - np.array((0,1.18,0))), rot=(20,0,0), rays=False)
items += P.prop('shovel', m=A.hand_matrix('vince', vp, 'l'))
cam = {'pos': (1.5, 402.2, 15.0), 'target': (-0.5, 404.6, 1.5), 'fov': 42}
shot('s13_b4', {'cam': cam, 'items': items, **look('space', center=W['island'], radius=22)}, '"I\'m the *greatest* kid')

# 5. S07 Kevin
kd = T.TOWN['kevin_dent']; kp = {'pos': kd, 'sink': 0.2, 'yaw': 24}
H = C.turtle_head(kp)
mf = {'pos': T.TOWN['kevin_milo_feet'], 'yaw': -20}
items = list(T.town_items()) + Wd.town_sky(mansion=False) + C.turtle_items(kp) + C.dent_items(kd) + A.avatar_items('milo', mf)
cam = {'pos': (H[0]+1.6, 0.9, H[2]+5.0), 'target': (H[0]-0.1, 2.3, H[2]), 'fov': 40}
shot('s07', {'cam': cam, 'items': items, **look('day', center=kd, radius=18)}, 'a pet turtle named *Kevin*.')

sh = Image.new('RGB', (540*len(out)+4*len(out), 960), (20,20,20))
for i, im in enumerate(out): sh.paste(im.resize((540,960)), (i*544, 0))
sh.save(f'{ROOT}/tests/director/lookdev.png')
