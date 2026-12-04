import sys, time
ROOT = "/home/user/xolefray/social-battery"
sys.path.insert(0, ROOT)
import importlib
import numpy as np
from engine import Renderer, project
import avatar as A
import set_school as S
from PIL import Image, ImageDraw

W, H = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (540, 960)
only = sys.argv[3].split(',') if len(sys.argv) > 3 else None
R = Renderer(W, H)
Hd = S.HALL
def av(style, name=None, pos=None, yaw=None, **kw):
    p = {'pos': pos if pos is not None else Hd[name], 'yaw': yaw if yaw is not None else Hd['yaw'][name], 'boots': None}
    p.update(kw)
    return style, p

def crowd(n0, n1, styles=('town1','town2','town3','town4','town5','town6','town7','town8')):
    return [av(styles[i % len(styles)], pos=Hd['crowd_spots'][i], yaw=Hd['yaw']['crowd_spots'][i]) for i in range(n0, n1)]

SHOTS = {
 'carry_front': ([av('town2', pos=(-2.7,0,-31), yaw=0, arm_l=(70,0), arm_r=(70,0)), av('town3', pos=(2.7,0,-31), yaw=0, arm_l=(70,0), arm_r=(70,0)), av('milo', pos=(0,0,-46), yaw=0)] + crowd(5,30), (0,0,-31)),
 'locker_medium': ([av('milo','milo_locker', face='happy')], Hd['milo_locker']),
 'corner_ots': ([av('milo','corner_peek', head_yaw=-30, roll=8)] + crowd(0,30), Hd['corner_peek']),
 'floor_low': ([av('town4','teacher_spot', face='talk'), av('town5','student_a'), av('town6','student_b'), av('milo', pos=(-5.5,0.0,-41), yaw=180, pitch=90, lift=0.5)], Hd['teacher_spot']),
 'box_side': ([av('milo', pos=(2.4,0,-60), yaw=180)] + crowd(9,30), (2.4,0,-60)),
 'door_low': ([av('milo','exit_stand')], Hd['exit_stand']),
 'ambush_medium': ([av('milo','ambush', face='shocked'), av('town8','kevin_ambush', face='evil_grin')] + [av(('town1','town2','town3','town4','town5','town6','town7')[i%7], pos=Hd['singers'][i], yaw=Hd['yaw']['singers'][i], face='laugh') for i in range(20)], Hd['ambush']),
 'crowd_wide': (crowd(0,28), (0,0,-40)),
 'ambush_wide': ([av('milo','ambush', face='shocked'), av('town8','kevin_ambush')] + [av(('town1','town2','town3','town4','town5','town6','town7')[i%7], pos=Hd['singers'][i], yaw=Hd['yaw']['singers'][i]) for i in range(20)], Hd['ambush']),
}
doors = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
outs = []
for name, (avs, ctr) in SHOTS.items():
    if only and name not in only: continue
    cam = S.CAMS[name]
    items = S.hall_items(doors=doors)
    for st, p in avs:
        items += A.avatar_items(st, p)
    fr = {'cam': cam, 'items': items, **S.hall_look(center=ctr, radius=20)}
    t0 = time.time(); im = R.render(fr); t1 = time.time(); im = R.render(fr); t2 = time.time()
    d = ImageDraw.Draw(im)
    # guides: caption band and subject zone
    sy = H / 1920
    for y, c in ((480, (255,0,255)), (700, (255,0,255)), (715, (0,255,255)), (1540, (0,255,255))):
        d.line([(0, y*sy), (W, y*sy)], fill=c)
    for st, p in avs[:3]:
        x, y, dep = project(cam, A.head_top(st, p), W, H)
        if dep > 0: d.ellipse([x-4, y-4, x+4, y+4], outline=(255,0,0), width=2)
    print(f'{name}: {len(items)} items, first {t1-t0:.2f}s warm {t2-t1:.2f}s')
    im.save(f'{ROOT}/tests/hall/v_{name}.png')
