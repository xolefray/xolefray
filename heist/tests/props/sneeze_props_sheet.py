"""props_sn contact sheet -> tests/props/sneeze_props.png   python3 tests/props/sneeze_props_sheet.py"""
import math, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); HERE = ROOT + '/tests/props'
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans
import toon as T, props_sn as S
from world import look


def font(n):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)


def ground(c=(240, 236, 226)):
    return {'kind': 'box', 'size': (300.0, 0.3, 300.0), 'color': c, 'bevel': False, 'cast': False, 'm': trans(0, -0.15, 0)}


R = Renderer(540, 960)
tiles = []


def tile(name, items, cam, c=(0, 2, 0), r=10, gr=True, lk='day'):
    t0 = time.time()
    fr = {'cam': cam, 'items': ([ground()] if gr else []) + list(items), **look(lk, center=c, radius=r)}
    im = R.render(fr)
    print(f'{name}: {len(items)} items {time.time()-t0:.2f}s')
    tiles.append((name, im))


ONLY = sys.argv[1:]
want = lambda n: not ONLY or n in ONLY

# 1 tape: roll, pulled, strip
if want('tape'):
    it = S.duct_tape((-0.45, 1.5, 0), (30, 0, 0), k=0.0) + S.duct_tape((0.45, 1.5, 0), (30, 0, 0), k=0.35) + \
        S.duct_tape((0.0, 0.5, 0.3), (10, 0, 0), k=1.0)
    tile('duct_tape k=0 / .35 / 1', it, {'pos': (0.3, 1.9, 4.4), 'target': (0, 1.0, 0), 'fov': 30}, (0, 1, 0), 4)
# 2 tape on mouth + thumbs up
if want('mouth'):
    p = T.thumbs_up({'face': 'confident', 'yaw': 12})
    hc = T.head_center('milo_black', p)
    it = T.avatar_items('milo_black', p) + S.tape_on_mouth('milo_black', p, 1.0)
    tile('tape_on_mouth + thumbs_up', it, {'pos': (hc[0] + 0.9, hc[1] - 0.4, hc[2] + 4.6), 'target': (hc[0] + 0.3, hc[1] - 0.9, 0), 'fov': 40}, hc, 5)
    p2 = {'face': 'confident', 'head_yaw': 25}
    hc = T.head_center('milo_black', p2)
    it = T.avatar_items('milo_black', p2) + S.tape_on_mouth('milo_black', p2, 0.6)
    tile('tape slap k=.6 (close)', it, {'pos': (hc[0] + 0.5, hc[1], hc[2] + 2.2), 'target': hc, 'fov': 34}, hc, 4)
# 3 big red head + ear jets
if want('jets'):
    p = T.pinch_nose({'face': 'eyes_squeeze', 'head_scale': 3.0, 'head_tint': 1.0}, 'milo_black')
    it = T.avatar_items('milo_black', p) + S.tape_on_mouth('milo_black', p) + S.ear_jets('milo_black', p, 0.4)
    tile('hs3 red + ear_jets', it, {'pos': (1.5, 5.0, 17), 'target': (0, 4.6, 0), 'fov': 46}, (0, 3, 0), 14)
# 4 nostril blast + ring
if want('blast'):
    p = {'face': 'shocked', 'head_scale': 2.2, 'head_tint': 0.8, 'yaw': 70}
    it = T.avatar_items('milo_black', p) + S.nostril_blast('milo_black', p, 0.3, length=6) + \
        S.shockwave_ring((4.5, 4.5, 0), (1, 0, 0), 0.25, radius_max=9)
    tile('nostril_blast + shockwave_ring', it, {'pos': (3.0, 5.0, 18), 'target': (3.0, 4.2, 0), 'fov': 46}, (2, 2, 0), 14)
# 5 pepper
if want('pepper'):
    p = {'face': 'excited', 'pos': (0, 0, -1.6), 'bend': 18, 'head_pitch': 18}
    tgt = T.nose_point('milo', p)
    table = {'kind': 'box', 'size': (2.4, 0.15, 1.4), 'color': (150, 104, 70), 'm': trans(0, 2.0, 0)}
    it = [table] + T.avatar_items('milo', p) + S.pepper_pile((0, 2.08, 0.2), k=0.45, target=tgt)
    tile('pepper_pile k=.45 -> nose', it, {'pos': (3.2, 4.6, 5.0), 'target': (0, 3.0, -0.4), 'fov': 42}, (0, 2, 0), 6)
    it = S.pepper_pile((0, 0, 0), k=0)
    tile('pepper_pile k=0', it, {'pos': (0.0, 1.4, 2.6), 'target': (0, 0.2, 0), 'fov': 34}, (0, 0, 0), 3)
# 6 clamp
if want('clamp'):
    p = {'face': 'eyes_squeeze', 'head_scale': 1.6, 'head_tint': 0.5, 'head_yaw': 20}
    hc = T.head_center('milo', p)
    it = T.avatar_items('milo', p) + S.clamp_on_nose('milo', p, valve_angle=30)
    tile('clamp_on_nose (hs 1.6)', it, {'pos': (hc[0] + 1.2, hc[1] + 0.3, hc[2] + 3.6), 'target': hc, 'fov': 36}, hc, 5)
    it = S.vise_clamp((0, 1.2, 0), (35, 0, 0), open=0.6, valve_angle=0, scale=1.6)
    tile('vise_clamp open .6 (scale 1.6)', it, {'pos': (0.8, 2.4, 4.6), 'target': (0, 1.0, 0), 'fov': 36}, (0, 1, 0), 4)
# 7 pollen outside a window
if want('pollen'):
    wall = []
    for (x, y, w, h) in ((-4.5, 3.5, 5, 9), (4.5, 3.5, 5, 9), (0, 0.5, 4, 3), (0, 7.0, 4, 2)):
        wall.append({'kind': 'box', 'size': (w, h, 0.3), 'color': (226, 214, 196), 'm': trans(x, y, 0)})
    for (x, y, w, h) in ((0, 2.0, 4.1, 0.2), (0, 6.0, 4.1, 0.2), (-2.0, 4, 0.2, 4.1), (2.0, 4, 0.2, 4.1), (0, 4, 0.12, 4)):
        wall.append({'kind': 'box', 'size': (w, h, 0.4), 'color': (250, 250, 250), 'm': trans(x, y, 0.05)})
    it = wall + S.pollen_clouds(1.3, region=((-6, 6), (1.5, 7.0), (-4.0, -1.5)), n=30)
    tile('pollen_clouds (window)', it, {'pos': (0, 4.0, 9.0), 'target': (0, 4.0, 0), 'fov': 40}, (0, 3, 0), 10)
# 8 frozen in ice
if want('ice'):
    p = {'face': 'happy', 'frost': 1.0, 'pos': (0, 0, 0)}
    pos, size = S.ice_cube_for('milo', p)
    by = T.thumbs_up({'face': 'deadpan', 'frost': 1.0, 'pos': (2.6, 0, -4), 'yaw': -15})
    pb, sb = S.ice_cube_for('p3', by)
    it = S.ice_sheet((0, 0.01, 0), (60, 60)) + T.avatar_items('milo', p) + S.ice_cube(pos, size, crack=0.4) + \
        T.avatar_items('p3', by)
    tile('frozen milo in ice_cube', it, {'pos': (1.5, 4.6, 11.5), 'target': (0.6, 3.2, 0), 'fov': 42}, (0, 2, 0), 12)
    hc = T.head_center('milo', p)
    tile('ice close (face read)', it, {'pos': (hc[0] + 0.8, hc[1] + 0.2, hc[2] + 4.0), 'target': (hc[0], hc[1] - 0.3, 0), 'fov': 34}, hc, 6)

cols = 4
rows = math.ceil(len(tiles) / cols)
lab = 34
sh = Image.new('RGB', (cols * 540, rows * (960 + lab)), (30, 30, 36))
d = ImageDraw.Draw(sh)
for i, (n, im) in enumerate(tiles):
    r, c = divmod(i, cols)
    d.text((c * 540 + 8, r * (960 + lab) + lab / 2), n, font=font(20), fill=(255, 226, 120), anchor='lm')
    sh.paste(im, (c * 540, r * (960 + lab) + lab))
out = HERE + ('/sneeze_props.png' if not ONLY else '/_wip.png')
sh.save(out); print(out)
