"""Director look-dev for the Pirate Token film: the real cast, sets, props and cards. WORKING EXAMPLE for animators.
python3 /home/user/xolefray/pirate-token/tests/director/lookdev.py [name ...]  -> tests/director/ld_*.png + lookdev.png"""
import sys, time, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # project root
sys.path.insert(0, ROOT)
from engine import Renderer, project
import avatar as A, props as P, overlay as O, creatures as C, set_town as T
import props_pt as PT, props_misc as PM, set_shop as SH, cards, frame, world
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
    if ov: im = frame.draw_all(im, [o for o in ov if o], g)        # kit overlays + this film's cards, in list order
    if cap: im = O.draw_caption(im, cap)
    im.save(f'{ROOT}/tests/director/ld_{name}.png'); out.append(im)
    print(name, len(fr['items']), 'items', f'{dt:.2f}s first, {dt2:.2f}s warm')


def face_px(cam, style, pose):
    """-> (x, y of the head centre, face height in px)"""
    hc = A.head_center(style, pose); ht = A.head_top(style, pose)
    a = project(cam, hc); b = project(cam, ht)
    return round(a[0]), round(a[1]), round(abs(a[1] - b[1]) * 2)


g = 0.3
# ---------------------------------------------------------------- S02 b3: four miners in a row, front low angle
# 9:16 is narrow: four bodies shoulder to shoulder (4 x 4.4 wide) do not fit -> stagger them in depth, 2.6 apart in x.
row = [('stu6', (-4.0, 0, 6.0)), ('milo', (-1.2, 0, 8.4)), ('carry1', (1.6, 0, 6.6)), ('stu10', (4.3, 0, 5.2))]
items = list(T.town_items())
for i, (st, p) in enumerate(row):
    pose = A.walk({'pos': p, 'yaw': 0, 'face': 'bored' if st == 'milo' else 'deadpan'}, g + i * 0.13)
    pose = PT.carry_pose(pose, side='r')                          # AFTER walk (walk overwrites the arms)
    items += A.avatar_items(st, pose) + PT.prop('helmet', m=PT.helmet_m(st, pose), lamp=0.7)
    if st == 'milo':
        mp = pose
cam = {'pos': (0.4, 3.0, 21.0), 'target': (0.2, 4.2, 7.0), 'fov': 44}
print('s02 milo face', face_px(cam, 'milo', mp))
shot('s02_miners', {'cam': cam, 'items': items, **look('day', center=(0, 0, 7), radius=26)}, "We're basically")

# ---------------------------------------------------------------- S05 b1: Milo buried in the chest mountain + counter
c = (-20.0, 0.0, 20.0)       # anywhere with open ground; here just beyond the street for the test
top = PT.pile_top(seed=3, center=c)
mpos, myaw = top['milo']; kpos, kyaw = top['kevin']
mp = {'pos': mpos, 'yaw': myaw, 'face': 'dizzy', 'arm_l': (20, 35), 'arm_r': (25, 30), 'head_pitch': 6}
kp = {'pos': kpos, 'yaw': kyaw + 20, 'rock': 'rock', 'chew': g}
items = list(T.town_items()) + PT.chest_pile(seed=3, center=c) + A.avatar_items('milo', mp) + C.turtle_items(kp)
for i, lp in enumerate(top['loot'][:5]):
    items += PM.prop('bandage' if i % 2 else 'spoon', pos=lp, rot=(40 * i, 0, 0), scale=1.6)
cam = {'pos': (c[0] + 0.5, 6.5, c[2] + 22.0), 'target': (c[0] + 0.2, 5.6, c[2]), 'fov': 44}
print('s05 milo face', face_px(cam, 'milo', mp), 'kevin', [round(v) for v in project(cam, C.turtle_head(kp))])
ov = [{'kind': 'counter', 'xy': (540, 1400), 't': 2.0, 'chests': 40000, 'tokens': 0, 'stamp_at': 1.1}]
shot('s05_pile', {'cam': cam, 'items': items, **look('day', center=c, radius=30)}, '*40,000* chests,', ov)

# ---------------------------------------------------------------- S10 b3: THE COVER FRAME (shop interior, emptied)
S = SH.SHOP
mp = {'pos': S['milo'], 'yaw': -4, 'face': 'nervous_smile', 'head_pitch': 4, 'arm_r': (70, -14), 'prop_r': P.phone_held(70)}
mp = PT.carry_pose(mp, side='l', gold=True)                      # golden pickaxe over the left shoulder, phone in the right
kp = {'pos': S['kevin'], 'yaw': 18, 'chew': g, 'rock': 'rock'}
items = SH.shop_interior(stock=0.0, t=g) + A.avatar_items('milo', mp) + C.turtle_items(kp)
items += PT.prop('crown_stack', m=PT.crown_stack_m('milo', mp), n=3, wobble=g) + PT.cape_items('milo', mp, g)
items += PT.kevin_bandana(kp, g)
cam = dict(SH.CAMS['int_medium'])
print('s10 milo face', face_px(cam, 'milo', mp), 'hair top y', round(project(cam, A.head_top('milo', mp))[1]))
ov = [{'kind': 'blocked', 'xy': (540, 1400), 't': 1.5, 'name': 'THE BOYS', 'text': 'blocked your number'}]
shot('s10_cover', {'cam': cam, 'items': items, **look('shop', center=S['milo'], radius=18)}, '*blocked* my number.', ov)

# ---------------------------------------------------------------- S01 b2: the item shop + hologram token
tk = S['token_spot']
items = list(T.town_items()) + SH.shop_exterior(g, tag_scale=1.0) + list(world.town_sky(mansion=False, layers=(1, 2)))
items += PT.prop('token', pos=tk, rot=(12, 0, 0), scale=2.6, holo=True, t=g, glow=0.8)
cam = dict(SH.CAMS['ext_hero'])
print('s01b2 token px', [round(v) for v in project(cam, tk)])
shot('s01_shop', {'cam': cam, 'items': items, **look('day', center=(-20.5, 0, -60), radius=40)}, 'for *free.*')

if out:
    sheet = Image.new('RGB', (540 * len(out), 960))
    for i, im in enumerate(out):
        sheet.paste(im.resize((540, 960)), (540 * i, 0))
    sheet.save(f'{ROOT}/tests/director/lookdev.png'); print('sheet', sheet.size)
