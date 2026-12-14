"""props_ch contact sheet -> tests/props/choke_props.png
python3 tests/props/choke_props_sheet.py [only-substring ...]   (with substrings -> choke_scratch.png)"""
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
import props_ch as C
from world import look
ONLY = sys.argv[1:]
TW, TH = 540, 960


def font(n):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)


def ground(c=(232, 226, 214)):
    return {'kind': 'box', 'size': (300.0, 0.3, 300.0), 'color': c, 'bevel': False, 'cast': False, 'm': trans(0, -0.15, 0)}


R = Renderer(TW, TH)
tiles = []


def tile(name, items, cam, c=(0, 1, 0), r=8, lk='day', floor=None, frame=None):
    if ONLY and not any(o in name for o in ONLY):
        return
    t0 = time.time()
    if frame is None:
        base = floor if floor is not None else [ground()]
        frame = {'cam': cam, 'items': base + list(items), **(lk if isinstance(lk, dict) else look(lk, center=c, radius=r))}
    im = R.render(frame)
    print(f'{name}: {len(frame["items"])} items {time.time() - t0:.2f}s')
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


WARM = look('gold', center=(0, 1, 0), radius=8)
TOPY = C.TABLE_H
# --- table
for t in (0.0, 0.13, 0.27):
    it = C.restaurant_table((0, 0, 0)) + C.table_setting((0, TOPY, 0), t=t, food='pasta') + \
        C.breadstick_basket((1.0, TOPY, -0.45), (0, 20, 0), scale=0.8)
    tile(f'table_setting+candle+breadsticks t={t}', it, {'pos': (0.6, 5.2, 5.6), 'target': (0.1, 2.6, 0), 'fov': 36}, lk=WARM)
it = C.wine_glass((-0.5, 0, 0), wine=0.7) + C.wine_glass((0.1, 0, 0.3), wine=0.0) + C.breadstick_basket((0.9, 0, -0.2)) + \
    C.plate((-0.5, 0, 1.1), food='steak') + C.candle((-1.2, 0, -0.4), 0.3)
tile('wine_glass full/empty, basket, plate, candle', it, {'pos': (0, 1.8, 4.6), 'target': (0, 0.55, 0), 'fov': 36}, lk=WARM)
# --- dessert cart / crash
CC = {'pos': (6, 6, 12), 'target': (0, 1.4, 2.0), 'fov': 40}
tile('dessert_cart', C.dessert_cart((0, 0, 0), 20), {'pos': (2.5, 4.2, 6.5), 'target': (0, 1.6, 0), 'fov': 38}, lk=WARM)
for t in (0.12, 0.45, 1.4):
    tile(f'dessert_crash t={t}', C.dessert_crash(t, (0, 0, 0), dir=(0, 0, 1)), CC, r=10, lk=WARM)
# --- crime scene / police
win = [{'kind': 'box', 'size': (7, 5, 0.2), 'color': (40, 60, 90), 'm': trans(0, 3, -0.3)},
       {'kind': 'box', 'size': (7.6, 0.3, 0.4), 'color': (120, 70, 40), 'm': trans(0, 0.45, -0.3)}]
CW = {'pos': (0, 3, 9), 'target': (0, 3, 0), 'fov': 40}
for ts in (0.04, 0.14, 0.8):
    it = win + C.crime_scene_tape((-3.6, 4.6, 0), (3.6, 2.0, 0), ts) + C.crime_scene_tape((-3.6, 1.8, 0.05), (3.6, 4.2, 0.05), ts - 0.1)
    tile(f'crime_scene_tape t_snap={ts} + police_look', it + C.police_flood([(-3, 3, -0.1), (3, 3, -0.1)], ts * 2.3 + 0.03),
         CW, lk=C.police_look(look('night', center=(0, 1, 0), radius=8), ts * 2.3 + 0.03))
for t in (0.05, 0.3):
    pl = C.police_lights(t)
    tile(f'light_bar t={t} red={pl["red"]:.1f} blue={pl["blue"]:.1f}', C.light_bar((0, 0.5, 0), 15, t),
         {'pos': (0, 2.2, 4.5), 'target': (0, 0.6, 0), 'fov': 36}, lk='night')
# --- chef / stretcher / can
it = C.giant_butter((0, 1.0, 0), (0, 25, 10), peel=0.2) + C.giant_butter((0.2, 0.4, 1.4), (0, -15, 0), peel=0.9, scale=0.6) + \
    T.avatar_items('milo', {'pos': (2.8, 0, -1)})
tile('giant_butter peel .2/.9 (vs milo)', it, {'pos': (1, 3.2, 9), 'target': (0.8, 2.0, 0), 'fov': 40})
it = C.stretcher((0, 0, 0), 20, k_roll=1.3, t=0.2) + C.can_straw((2.6, 0.37, 1.5), (0, -30, 0), scale=1.2)
tile('stretcher + can_straw', it, {'pos': (2, 5, 9), 'target': (0.5, 1.6, 0), 'fov': 40})
it = C.can_straw((-0.4, 0.37, 0), (0, 0, 0)) + C.can_straw((0.45, 0.37, 0.2), (0, 90, 0), bend=0.4)
tile('can_straw (no brand) bend 1 / .4', it, {'pos': (0, 1.0, 3.2), 'target': (0, 0.55, 0), 'fov': 36})
# --- interrogation
CI = {'pos': (0, 3.0, 3.2), 'target': (0, 0.4, 0), 'fov': 40}
table = [{'kind': 'box', 'size': (5, 0.2, 3), 'color': (150, 156, 166), 'm': trans(0, -0.1, 0)}]
for s in (0.3, 0.8, 1.0):
    it = C.new_identity_folder((0, 0, 0.2), (0, 0, 0), slap=s, scale=0.8 if s < 0.5 else 1) + (C.slap_impact((0.7, 0, 0.6), 0.05, size=0.6) if s == 1.0 else [])
    tile(f'new_identity_folder slap={s}', it, CI, floor=table, lk='room')
for k in (0.3, 1.0):
    it = C.paper_sheet((-0.2, 0, 0.3), (0, 0, 0), sign=k) + C.giant_pen((0.6, 0.05, 0.6), (0, 0, -35) if k < 1 else (0, 0, -60)) + \
        (C.stamp_mark((0.1, 0, 0.15), (0, 0, 0), t=0.02) + C.rubber_stamp((1.2, 0, -0.5), (0, 20, 0)) if k == 1.0 else [])
    tile(f'paper_sheet sign={k} + giant_pen' + (' + stamp' if k == 1 else ''), it, CI, floor=table, lk='room')
# --- basement
it = C.cardboard_box((0, 0, 0), (0, 15, 0)) + C.water_glass((0.1, 1.5, 0.1), t=0.1) + \
    C.pistol(pos=(1.6, 0.12, 1.0), rot=(0, 60, 90)) + C.pistol(pos=(1.7, 0.12, 0.2), rot=(0, 30, -90))
tile('cardboard_box + water_glass + pistols', it, {'pos': (1.5, 3.2, 5.5), 'target': (0.4, 1.0, 0), 'fov': 40}, lk='room')
pp = {'pos': (0, 0, 0), 'arm_r': (80, -10), 'arm_l': (80, 10), 'face': 'angry'}
it = T.avatar_items('milo', pp)
for side in ('r', 'l'):
    it += C.pistol(T.hand_upright('milo', pp, side))
tile('pistol(hand_upright) both hands', it, {'pos': (5, 4.0, 4), 'target': (0, 3.0, 0.8), 'fov': 40})
# --- choke FX on a face
pf = {'face': 'surprised'}
hc = T.head_center('milo', pf)
import props_leg as PL; eyes = PL.eye_points('milo', pf)
CF = {'pos': (0, hc[1] + 0.2, hc[2] + 5.0), 'target': (0, hc[1] - 0.1, 0), 'fov': 34}
for t in (0.25, 0.6, 1.4):
    it = T.avatar_items('milo', pf) + C.tears_spray(t, eyes, floor=0) + \
        C.purple_steam((hc[0], hc[1] + 0.55, hc[2]), t, size=0.6) + C.anger_vein((hc[0] + 0.45, hc[1] + 0.4, hc[2] + 0.4), t) + \
        C.strain_marks(hc, t, size=0.75, cam=CF['pos'], gap=110) + \
        C.vibrate_lines((hc[0], hc[1] - 1.3, hc[2] + 0.3), t, height=0.8, width=0.62, cam=CF['pos'], size=0.5)
    tile(f'tears_spray+steam+strain+vibrate t={t}', it, CF)
# --- cutaway
for t in (0.1, 0.4, 0.7):
    tile(f'cutaway_scene t={t}', [], None, frame=C.cutaway_scene(t))
Image.fromarray if False else None
C.cutaway_image(0.9, 540).save(HERE + '/choke_cutaway_t0.9.png')
sheet(HERE + '/choke_props.png' if not ONLY else HERE + '/choke_scratch.png')
