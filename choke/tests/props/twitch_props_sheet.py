"""props_tw contact sheet -> tests/props/twitch_props.png
python3 tests/props/twitch_props_sheet.py [only-substring ...]"""
import math, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); HERE = ROOT + '/tests/props'
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans, rot_x, rot_y, rot_z
try:
    import toon as T
    T.avatar_items('milo', {})
except Exception as e:                  # live toon.py mid-edit: fall back to the HEAD copy
    print('live toon.py failed (%r): using tests/props/_toon_head/toon.py' % e)
    sys.modules.pop('toon', None)
    sys.path.insert(0, HERE + '/_toon_head')
    import toon as T
import props_tw as W
from world import look
ONLY = sys.argv[1:]
TW, TH = 540, 960


def font(n):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)


def ground(c=(232, 226, 214)):
    return {'kind': 'box', 'size': (300.0, 0.3, 300.0), 'color': c, 'bevel': False, 'cast': False, 'm': trans(0, -0.15, 0)}


R = Renderer(TW, TH)
tiles = []
slow = []


def tile(name, items, cam, c=(0, 1, 0), r=8, lk='day', floor=None):
    if ONLY and not any(o in name for o in ONLY):
        return
    t0 = time.time()
    base = floor if floor is not None else [ground()]
    im = R.render({'cam': cam, 'items': base + list(items), **look(lk, center=c, radius=r)})
    dt = time.time() - t0
    print(f'{name}: {len(items)} items {dt:.2f}s')
    tiles.append((name, im))


def sheet(path, cols=5):
    lab = 34
    rows = math.ceil(len(tiles) / cols)
    sh = Image.new('RGB', (cols * TW, rows * (TH + lab)), (30, 30, 36))
    d = ImageDraw.Draw(sh)
    for i, (n, im) in enumerate(tiles):
        r, c = divmod(i, cols)
        d.text((c * TW + 8, r * (TH + lab) + lab / 2), n, font=font(20), fill=(255, 226, 120), anchor='lm')
        sh.paste(im, (c * TW, r * (TH + lab) + lab))
    sh.save(path); print(path)


CAM = {'pos': (0, 1.6, 5.0), 'target': (0, 0.7, 0), 'fov': 36}
# --- cans
it = W.energy_can((-0.75, 0.37, 0), (0, 15, 0)) + W.energy_can((0.05, 0.37, 0.1), (0, -10, 0), state='open') + \
    W.energy_can((0.85, 0.25, 0.2), (40, 0, 90), state='crushed') + \
    W.energy_cans_group((0, 0, -1.6), crushed=(2,), open_=(1,), radius=1.1)
tile('energy_can closed/open/crushed + group', it, {'pos': (0, 3.0, 6.6), 'target': (0, 0.4, -0.6), 'fov': 40})
it = W.milk_carton((-0.6, 0, 0.3), (0, 25, 0)) + W.shopping_basket((0.55, 0, -0.3), (0, -20, 0),
                                                                    contents=('cans', 'milk', 'banana', 'cereal'))
tile('milk_carton + shopping_basket', it, {'pos': (0.2, 2.8, 6.2), 'target': (0, 0.6, 0), 'fov': 38})
for t in (0.05, 0.25, 1.2):
    tile(f'milk_burst t={t}', W.milk_burst((0, 0, 0), t, yaw=30), {'pos': (0, 2.6, 5.5), 'target': (0, 0.6, 0), 'fov': 40},
         floor=[ground((150, 170, 190))])
# --- bananas
it = W.banana((-0.8, 0.6, 0), (0, 0, 20)) + W.banana((-0.2, 0.6, 0.2), (0, 0, -10), peeled=True) + \
    W.banana_bunch((0.65, 0.75, 0), (0, 10, 0), scale=1.1)
tile('banana / peeled / banana_bunch', it, {'pos': (0, 1.8, 4.8), 'target': (0, 0.55, 0), 'fov': 38})
p = {'face': 'surprised', 'head_pitch': -45, 'yaw': 0}
mp = T.mouth_point('milo', p)
ff = T.face_forward('milo', p)
it = T.avatar_items('milo', p) + W.banana_swallow(mp, 0.35, ff)
tile('banana_swallow k=.35 (head back)', it, {'pos': (5.0, 4.8, 2.4), 'target': (0, 4.3, 0.3), 'fov': 32})
it = []
for i in range(6):
    it += W.yogurt_cup((-1.0 + 0.4 * i, 0, 0.6 - 0.15 * (i % 2)), (0, i * 20, 0), color=i)
for i in range(4):
    it += W.cereal_box((-1.05 + 0.7 * i, 0.55, -0.6), (0, (i - 1.5) * 12, 0), kind=i)
tile('yogurt_cup x6 + cereal_box x4', it, {'pos': (0, 2.2, 6.4), 'target': (0, 0.55, 0), 'fov': 40})
for t in (0.1, 0.4, 1.3):
    it = W.yogurt_explosion(t, (0, 1.6, -1), dir=(0, 0.1, 1), wall=((0, 1.5, -2.5), (0, 0, 1)))
    it.append({'kind': 'box', 'size': (8, 4, 0.3), 'color': (220, 236, 245), 'm': trans(0, 2, -2.7)})
    tile(f'yogurt_explosion t={t}', it, {'pos': (3, 4.5, 10), 'target': (0, 1, 1), 'fov': 40}, r=10)
for t in (0.25, 0.7, 1.6):
    tile(f'flying_boxes t={t}', W.flying_boxes(t, (0, 1.5, 0), dir=(0, 0, 1)),
         {'pos': (5, 4, 10), 'target': (0, 1.5, 1.5), 'fov': 40}, r=10)
# --- napkin
it = W.napkin_tape((-0.45, 1.2, 0), (0, 15, 0), scale=1.6) + W.napkin_tape((0.5, 0.7, 0), (0, -25, 0), scale=1.6, k=1.0)
tile('napkin_tape k=0 / k=1', it, {'pos': (0, 1.4, 5.0), 'target': (0, 1.0, 0), 'fov': 36})
# --- SUV
CS = {'pos': (10, 8, 33), 'target': (0, 2.6, 0), 'fov': 40}
tile('black_suv closed', W.black_suv((0, 0, 0), 0), CS, r=14)
t = 0.6
it = W.black_suv((0, 0, 0), 0, k_skid=1.0, t=t) + W.tire_smoke([(-4.2, 0.2, 2.6), (-4.2, 0.2, -2.6), (4.3, 0.2, 2.6)], t,
                                                                   size=2.0, drift=(-3, 0, 1)) + \
    W.skid_marks((-12, 0, 0), (-3, 0, 0), gap=4.8)
tile('black_suv skid + tire_smoke + skid_marks', it, CS, r=14)
door = W.suv_door_point((0, 0, 0), 0)
pm = {'pos': (2.2, 0, 5.4), 'yaw': 10, 'face': 'surprised', 'arm_l': (60, 20), 'arm_r': (60, -20)}
it = W.black_suv((0, 0, 0), 0, door_open=1.0) + T.avatar_items('milo', pm) + \
    W.grab_arms(door, (2.2, 3.7, 5.0), k=1.0, spread=0.9)
tile('black_suv door_open + grab_arms', it, {'pos': (-9, 6, 21), 'target': (1, 3, 3), 'fov': 40}, r=14)
# --- yacht / explosion
CY = {'pos': (0, 7, 38), 'target': (0, 3, 0), 'fov': 40}
SEAF = W.sea((0, 0, 0), 200, 0.3, foam=((0, 0, 0), 11))
for te in (None, 0.12, 0.5, 1.4):
    tile(f'yacht t_explode={te}', W.yacht((0, 0, 0), -15, t=0.3, t_explode=te), CY, r=30, floor=SEAF)
CE = {'pos': (0, 3, 16), 'target': (0, 3, 0), 'fov': 40}
for t in (0.05, 0.3, 1.2):
    tile(f'explosion t={t}', W.explosion((0, 3, 0), t, size=1.0), CE, r=10)
# --- briefcase / flag
it = W.briefcase((-0.45, 0, -0.9), (0, 20, 0)) + W.briefcase((0.4, 0, 0.6), (0, -15, 0), open_k=1.0)
tile('briefcase closed / open + cash', it, {'pos': (0, 3.6, 6.4), 'target': (0, 0.5, 0), 'fov': 40})
CF = {'pos': (2.3, 9.5, 12), 'target': (2.3, 9.0, 0), 'fov': 40}
SKY = [ground((120, 190, 100))]
for ts, wv in ((None, 0.0), (0.1, 0.4), (0.6, 0.9), (1.2, 1.5)):
    tile(f'flagpole_flag t_swap={ts}', W.flagpole_flag((0, 0, 0), t_swap=ts, wave=wv), CF, r=12, floor=SKY)
# --- misc props
it = W.water_bottle((-1.1, 0.55, 0), (0, 10, 0)) + W.water_bottle((-0.4, 0.55, 0.2), (0, -10, 0), level=0.3, squish=1) + \
    W.roses_bouquet((0.6, 0.15, 0.2), (0, 0, 0)) + W.golf_club((1.6, 3.0, -0.6), (0, 0, 8))
tile('water_bottle (full/chugged) roses golf_club', it, {'pos': (0.3, 2.4, 8.0), 'target': (0.3, 1.3, 0), 'fov': 40})
it = W.big_suitcase((0, 0, 0), (0, 20, 0)) + T.avatar_items('milo', {'pos': (1.8, 0, 0)})
tile('big_suitcase (vs milo)', it, {'pos': (1, 3.2, 9), 'target': (0.8, 2.2, 0), 'fov': 40})
# --- twitch FX on a face
pf = {'face': 'deadpan', 'yaw': 0}
eyes = T.eye_points('milo', pf) if hasattr(T, 'eye_points') else None
hc = T.head_center('milo', pf)
left = (hc[0] + 0.62, hc[1] + 0.1, hc[2] + 0.4)   # beside Milo's LEFT eye (screen right)
CFACE = {'pos': (0, hc[1], hc[2] + 3.2), 'target': (0.25, hc[1], 0), 'fov': 34}
it = T.avatar_items('milo', pf) + W.blinker_arrow(left, 1.0, 0.5) + W.click_ring(left, 0.08, 0.5, cam=CFACE['pos'])
tile('blinker_arrow ON + click_ring', it, CFACE, lk='day')
it = T.avatar_items('milo', pf) + W.blinker_arrow(left, 0.0, 0.5, off_alpha=0.35)
tile('blinker_arrow OFF (off_alpha .35)', it, CFACE, lk='day')
it = T.avatar_items('milo', pf) + W.blush_glow((hc[0] - 0.3, hc[1] - 0.1, hc[2] + 0.4), 0.6, size=0.6) + \
    W.impact_star((hc[0] + 0.55, hc[1] + 0.5, hc[2] + 0.3), 0.1, size=0.25)
tile('blush_glow + impact_star', it, CFACE, lk='day')
it = W.door_splinters((0, 2.5, -1.0), 0.12, dir=(0.2, 0.1, 1)) + \
    [{'kind': 'box', 'size': (8, 6, 0.3), 'color': (90, 90, 100), 'm': trans(0, 3, -1.6)}]
tile('door_splinters t=0.12', it, {'pos': (2.0, 3.0, 9.5), 'target': (0, 2.0, 0), 'fov': 40})
sheet(HERE + '/twitch_props.png' if not ONLY else HERE + '/twitch_scratch.png')
