"""Director look-dev for "Everything Stops at 99%": the real cast, new props and the 99% bar. WORKING EXAMPLE.
python3 tests/director/lookdev99.py [name ...]  -> tests/director/ld99_*.png + lookdev99.png (quarter-size sheet)"""
import sys, time, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # project root
sys.path.insert(0, ROOT)
from engine import Renderer, project
import avatar as A, props as P, overlay as O, creatures as C, set_town as T
import props_gym as G, props_play as PL, bar99 as B, frame, world
from world import look
from PIL import Image
R = Renderer(1080, 1920)
out = []
ONLY = sys.argv[1:]


def shot(name, fr, cap=None, ov=None, g=0.3):
    if ONLY and name not in ONLY:
        return
    t0 = time.time(); im = R.render(fr); dt = time.time() - t0
    t0 = time.time(); im = R.render(fr); dt2 = time.time() - t0
    if ov: im = frame.draw_all(im, [o for o in ov if o], g)        # kit overlays + bar99 overlays, in list order
    if cap: im = O.draw_caption(im, cap)
    im.save(f'{ROOT}/tests/director/ld99_{name}.png'); out.append(im)
    print(name, len(fr['items']), 'items', f'{dt:.2f}s first, {dt2:.2f}s warm')


def face_px(cam, style, pose):
    """-> (x, y of the head centre, face height in px)"""
    hc = A.head_center(style, pose); ht = A.head_top(style, pose)
    a = project(cam, hc); b = project(cam, ht)
    return round(a[0]), round(a[1]), round(abs(a[1] - b[1]) * 2)


g = 0.3
town = T.town_items()                      # cached static list: never mutate it, build `list(town) + ...`

# ---------------------------------------------------------------- S04 b2: bench press, two trucks (wide)
rig = G.bench_rig(G.GYM['bench'], G.GYM['yaw']['bench'], 0.0, g, shake=0.4)
lifter = dict(rig['pose'], face='strain', sweat=3)
cam = dict(G.CAMS['bench_wide'])
items = list(town) + rig['items'] + A.avatar_items('gymbro', lifter)
items += G.prop('day_sign', pos=G.GYM['sign'], rot=(G.GYM['yaw'].get('sign', 20), 0, 0))
ov = [B.sticker(cam, rig['gap_point'], g, pct=99, w=300, dy=-150, label='DAY 4')]
print('bench face', face_px(cam, 'gymbro', lifter), 'gap px', project(cam, rig['gap_point']))
shot('bench', {'cam': cam, 'items': items, **look('day', center=G.GYM['bench'], radius=26)},
     cap='*2 pickup trucks*', ov=ov, g=g)

# ---------------------------------------------------------------- S10 b4: arms popped off, rolling (final frame)
P.set_camera(G.CAMS['after'])              # needed before pop / dust fx billboards
rig = G.bench_rig(G.GYM['bench'], G.GYM['yaw']['bench'], 1.0, g)
ta = 1.1                                   # seconds since CUE['s10_pop1']
pose = dict(G.stand_after(G.GYM['bench'], G.GYM['yaw']['bench']), face='laugh', **G.arms_pose_keys(ta))
cam = dict(G.CAMS['after'])
items = list(town) + rig['items'] + A.avatar_items('gymbro', pose)
items += G.arms_off('gymbro', pose, ta, G.GYM['driveway_dir'])
print('after face', face_px(cam, 'gymbro', pose))
shot('arms', {'cam': cam, 'items': items, **look('day', center=G.GYM['lifter_stand'], radius=24)},
     cap='*popped off*', g=g)

# ---------------------------------------------------------------- S06 b3: ball on the rim + ticking bar
hp, hy = PL.PLAY['hoop'], PL.PLAY['yaw']['hoop']
cam = dict(PL.CAMS['rim'])
items = list(town) + PL.prop('hoop', pos=hp, rot=(hy, 0, 0)) + PL.ball_on_rim(hp, hy, g + 1.0, 0.0)
ov = [B.sticker(cam, PL.rim_point(hp, hy), 0.3, pct=99, w=360, dy=470, pointer=False, **{'tick_from': 98})]   # dy per shot: beside the thing, never on it
shot('rim', {'cam': cam, 'items': items, **look('day', center=hp, radius=16)}, cap='just kept *spinning*', ov=ov, g=g)

# ---------------------------------------------------------------- S08 b2: Kevin mid-flop with the ball
pos, pitch = PL.flop_path(PL.PLAY['kevin_from'], PL.PLAY['yaw']['kevin_from'], 0.5)
kp = {'pos': pos, 'yaw': PL.PLAY['yaw']['kevin_from'], 'pitch': pitch, 'jaw': 0.75}
cam = dict(PL.CAMS['flop'])
items = list(town) + PL.prop('hoop', pos=hp, rot=(hy, 0, 0)) + C.turtle_items(kp) + PL.kevin_ball(kp)
milo = A.plank({'pos': PL.PLAY['milo_flat'], 'yaw': PL.PLAY['yaw']['milo_flat'], 'face': 'stunned'}) if False else None
shot('flop', {'cam': cam, 'items': items, **look('day', center=hp, radius=18)}, cap='*belly-flopped*', g=g)

# ---------------------------------------------------------------- S03: crowd -> sky tilt (k = 0 crowd, 1 sky)
def lerp(a, b, k): return tuple(x + (y - x) * k for x, y in zip(a, b))
for name, k in (('sky0', 0.0), ('sky1', 1.0)):
    cam = {'pos': B.CAMS['sky']['pos'], 'target': lerp(B.CAMS['crowd']['target'], B.CAMS['sky']['target'], k),
           'fov': B.CAMS['sky']['fov']}
    items = list(town) + B.sky_bar(99, g)
    for i, (p, y) in enumerate(zip(B.SKY['crowd'], B.SKY['crowd_yaw'])):
        st = ('t1', 'milo', 't5', 't4', 't2', 't6')[i]
        items += A.avatar_items(st, {'pos': p, 'yaw': y, 'head_pitch': -28, 'face': 'stunned'})
    shot(name, {'cam': cam, 'items': items, **look('day', center=(0, 0, 6), radius=30)}, cap='to a *100%,*', g=g)

if out:
    W = Image.new('RGB', (270 * len(out), 480))
    for i, im in enumerate(out):
        W.paste(im.resize((270, 480)), (270 * i, 0))
    W.save(f'{ROOT}/tests/director/lookdev99.png')
