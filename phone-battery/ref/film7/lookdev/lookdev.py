"""Director look-dev: the real cast in the real sets with real badges. WORKING EXAMPLE for animators.
python3 <project root>/tests/director/lookdev.py   -> tests/director/ld_*.png + lookdev.png"""
import sys, time, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # project root
sys.path.insert(0, ROOT)
import numpy as np
from engine import Renderer, project
import avatar as A, props as P, overlay as O, set_school as H, set_yard as Y, cast
from world import look
from PIL import Image
R = Renderer(1080, 1920)
out = []
def shot(name, fr, cap=None, ov=None, g=0.3):
    t0 = time.time(); im = R.render(fr); dt = time.time() - t0
    t0 = time.time(); im = R.render(fr); dt2 = time.time() - t0
    if ov: im = O.draw_overlays(im, [o for o in ov if o], g)
    if cap: im = O.draw_caption(im, cap)
    im.save(f'{ROOT}/tests/director/ld_{name}.png'); out.append(im)
    print(name, len(fr['items']), 'items', f'{dt:.2f}s first, {dt2:.2f}s warm')

def face_px(cam, style, pose):
    hc = A.head_center(style, pose); ht = A.head_top(style, pose)
    a = project(cam, hc); b = project(cam, ht)
    return round(a[0]), round(a[1]), round(abs(a[1] - b[1]) * 2)

T = 0.3
# 1. S01 b1 hook: carry_plank recipe (carriers in line) seen from a 3/4 FRONT camera (head-on the lead carrier hides the kid)
cp = (0.0, 0.0, -30.0)
ca, cb, pl = A.carry_plank(cp, yaw=0.0, t=T)
cam = {'pos': (5.2, 6.8, cp[2] + 13.5), 'target': (-0.6, 4.0, cp[2] + 0.5), 'fov': 46}   # camera must stay INSIDE the hall: x within +-6.0
items = H.hall_items() + A.avatar_items('carry1', ca) + A.avatar_items('carry2', cb) + A.avatar_items('blondie', pl)
cy = H.HALL['yaw']['crowd_spots']
for i, sp in enumerate(H.HALL['crowd_spots']):
    if sp[2] < cp[2] - 6:                                   # only students BEHIND the action (never near the lens)
        items += A.avatar_items(cast.STUDENTS[i % 12], {'pos': sp, 'yaw': cy[i]})
ov = [O.battery_badge(cam, 'carry1', ca, 88, T), O.battery_badge(cam, 'carry2', cb, 92, T),
      O.battery_badge(cam, 'blondie', pl, 0, T, anchor=A.head_peak('blondie', pl))]
print('s01 faces', face_px(cam, 'carry1', ca), face_px(cam, 'carry2', cb), [o and (o['xy'], round(o.get('scale'), 2)) for o in ov])
shot('s01_hook', {'cam': cam, 'items': items, **look('hall', center=cp)}, 'What if everyone\'s', ov)

# 2. S06 the box in the hall. NOTE the 9:16 frame is NARROW: at fov 42 the frame is only 0.43 x distance wide,
#    so a 4.4-wide box + a student needs ~20 units of distance (or fov 55-60 closer).
bx = H.HALL['box_a']; byaw = 165; mp = {'pos': bx, 'yaw': byaw}
bpos = (bx[0], bx[1] + P.BOX_WEAR_Y, bx[2])
items = H.hall_items() + A.avatar_items('milo', mp) + P.prop('box', pos=bpos, rot=(byaw, 0, 0), eyes=(0.6, 0.0))
s1 = {'pos': (bx[0] - 4.6, 0, bx[2] + 1.0), 'yaw': 120, 'face': 'raised_brow', 'head_yaw': -20}
items += A.avatar_items('stu5', s1)
cam = {'pos': (bx[0] - 4.0, 4.6, bx[2] - 19.0), 'target': (bx[0] - 1.6, 4.6, bx[2]), 'fov': 42}
ov = [O.battery_badge(cam, None, None, 12, T, anchor=P.box_top(bpos, (byaw, 0, 0))), O.battery_badge(cam, 'stu5', s1, 94, T)]
print('s06', [o and (o['xy'], round(o.get('scale'), 2)) for o in ov])
shot('s06_box', {'cam': cam, 'items': items, **look('hall', center=bx)}, 'inside a *cardboard box*', ov)

# 3. S10 singers around Milo
am = H.HALL['ambush']
mp = A.crouch({'pos': am, 'yaw': H.HALL['yaw']['ambush'], 'face': 'pinpoint', 'flush': 0.7, 'sweat': 2}, 0.4)
items = H.hall_items() + A.avatar_items('milo', mp)
ov = []
sy = H.HALL['yaw']['singers']
for i, sp in enumerate(H.HALL['singers']):
    st = cast.STUDENTS[i % 12]
    pp = A.clap({'pos': sp, 'yaw': sy[i], 'face': 'sing'}, T + i * 0.17)
    items += A.avatar_items(st, pp)
    ov.append((st, pp, 85 + (i * 7) % 15))
cam = dict(H.CAMS['ambush_wide'])
ovl = O.sort_badges([O.battery_badge(cam, s, p, lv, T + i * 0.13) for i, (s, p, lv) in enumerate(ov)])
ovl.append(O.battery_badge(cam, 'milo', mp, 3, T, prev=6, since=0.5))
print('s10 milo', face_px(cam, 'milo', mp), 'badges', len(ovl))
shot('s10_sing', {'cam': cam, 'items': items, **look('hall', center=am)}, '*3* percent.', ovl)

# 4. S12 two-shot: Milo frozen mid-wave, Maya seated (her badge hidden by the leaf clump in this camera)
ms = Y.YARD['milo_stand']
mp = A.frozen_wave({'pos': ms, 'yaw': Y.YARD['yaw']['milo_stand']})
sp = Y.YARD['sit_pos']
my = A.sit({'pos': (sp[0], 0, sp[2]), 'yaw': 0, 'head_yaw': -30, 'head_pitch': -12, 'face': 'shocked'}, Y.YARD['seat_y'])
cam = dict(Y.CAMS['bench_two_shot'])
items = Y.yard_items() + A.avatar_items('milo', mp) + A.avatar_items('maya', my)
b = O.battery_badge(cam, 'milo', mp, 0, T, prev=1, since=0.1)
print('s12 milo', face_px(cam, 'milo', mp), 'maya', face_px(cam, 'maya', my), b and b['xy'])
shot('s12_zero', {'cam': cam, 'items': items, **look('yard', center=ms, radius=26)}, '*0* percent.', [b, O.poweroff_at(b, 0.1) if b else None])

# 5. S13 reveal: maya close, 1% badge
my = A.sit({'pos': (sp[0], 0, sp[2]), 'yaw': 0, 'head_yaw': -30, 'head_pitch': -12, 'face': 'tired_laugh'}, Y.YARD['seat_y'])
cam = dict(Y.CAMS['maya_close'])
items = Y.yard_items() + A.avatar_items('maya', my)      # Milo is LEFT OUT here: from maya_close his frozen arm covers her face
b = O.battery_badge(cam, 'maya', my, 1, T)
print('s13 maya', face_px(cam, 'maya', my), b and (b['xy'], b['scale']))
shot('s13_reveal', {'cam': cam, 'items': items, **look('yard', center=sp, radius=22)}, '"Honestly...', [b])

# 6. S14/S15: Maya tipped over, twin 0% badges, bird on Milo's arm, late light
mt = A.freeze({'pos': Y.YARD['lie_feet'], 'yaw': 0, 'roll': -90, 'arm_l': (0, 0), 'arm_r': (0, 0), 'leg_l': 0, 'leg_r': 0, 'ground': True}, 1.0, mouth=0.3)   # rigid plank on her side, face to camera
cam = dict(Y.CAMS['bench_wide'])
items = Y.yard_items() + A.avatar_items('milo', mp) + A.avatar_items('maya', mt)
items += P.prop('bird', pos=P.arm_perch(A.hand_matrix('milo', mp, 'r')), rot=(40, 0, 0), perched=True, scale=1.3)
ov = [O.battery_badge(cam, 'milo', mp, 0, T), O.battery_badge(cam, 'maya', mt, 0, T + 0.5, anchor=A.head_peak('maya', mt))]
print('s15', face_px(cam, 'milo', mp), face_px(cam, 'maya', mt), [o and o['xy'] for o in ov])
shot('s15_final', {'cam': cam, 'items': items, **look('yard_late', center=ms, radius=28)}, '*Best hangout* ever.', ov)

W = sum(i.width for i in out) // 2
sheet = Image.new('RGB', (W, 960))
x = 0
for im in out:
    sheet.paste(im.resize((540, 960)), (x, 0)); x += 540
sheet.save(f'{ROOT}/tests/director/lookdev.png'); print('sheet', sheet.size)
