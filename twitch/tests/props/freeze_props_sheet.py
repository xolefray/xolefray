"""props_fz contact sheets -> tests/props/freeze_props.png, freeze_creatures.png
python3 tests/props/freeze_props_sheet.py [props] [creatures]"""
import math, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); HERE = ROOT + '/tests/props'
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans
import toon as T, props_fz as F
from world import look
ARGS = sys.argv[1:] or ['props', 'creatures']


def font(n):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)


def ground(c=(240, 236, 226)):
    return {'kind': 'box', 'size': (300.0, 0.3, 300.0), 'color': c, 'bevel': False, 'cast': False, 'm': trans(0, -0.15, 0)}


def sheet(tiles, cols, tw, th, path):
    lab = 34
    rows = math.ceil(len(tiles) / cols)
    sh = Image.new('RGB', (cols * tw, rows * (th + lab)), (30, 30, 36))
    d = ImageDraw.Draw(sh)
    for i, (n, im) in enumerate(tiles):
        r, c = divmod(i, cols)
        d.text((c * tw + 8, r * (th + lab) + lab / 2), n, font=font(20), fill=(255, 226, 120), anchor='lm')
        sh.paste(im, (c * tw, r * (th + lab) + lab))
    sh.save(path); print(path)


if 'props' in ARGS:
    R = Renderer(540, 960)
    tiles = []

    def tile(name, items, cam, c=(0, 1, 0), r=8, gr=True):
        t0 = time.time()
        im = R.render({'cam': cam, 'items': ([ground()] if gr else []) + list(items), **look('day', center=c, radius=r)})
        print(f'{name}: {len(items)} items {time.time()-t0:.2f}s')
        tiles.append((name, im))
    cam = {'pos': (0.6, 1.6, 4.6), 'target': (0, 0.9, 0), 'fov': 34}
    it = F.slushie_cup((-0.5, 0.36, 0)) + F.iced_latte((0.1, 0.41, 0)) + F.flashbang((0.6, 0.23, 0.1), (0, 30, 0)) + \
        F.flashbang((0.55, 0.13, 0.75), (0, 0, 90), pin=False) + F.crowbar((-0.1, 0.05, 1.0), (0, 10, 90), scale=0.6)
    tile('cup / latte / flashbang / crowbar', it, {'pos': (0.4, 2.2, 5.4), 'target': (0.05, 0.5, 0.3), 'fov': 32})
    it = F.slushie_jug((-0.5, 0.56, 0), (0, -20, 0)) + F.blender((0.65, 0, 0), (0, -25, 0), spin_t=0.3, frost=0.6)
    tile('jug / blender(frost .6)', it, {'pos': (0.4, 1.6, 4.8), 'target': (0, 0.8, 0), 'fov': 36})
    it = []
    for i, k in enumerate((0.0, 0.4, 1.0)):
        it += F.flashbang_ice((-0.9 + 0.9 * i, 0.4, 0), (10, 25, 0), k=k)
    it += F.flashbang_ice((0.0, 0.33, 1.0), (0, 40, 0), k=1.0, clink=0.08)
    tile('flashbang_ice k 0/.4/1 + clink', it, {'pos': (0.2, 2.2, 5.2), 'target': (0, 0.4, 0.3), 'fov': 36})
    tile('icicles + ice_throne', F.ice_throne((0, 0, -1.0)) + F.icicle((2.2, 2.5, 0), (0, -1, 0), 1.6, 0.3) +
         F.icicle((-2.3, 0, 0.5), (0.2, 1, 0), 2.0, 0.35, seed=2),
         {'pos': (2.5, 3.6, 9), 'target': (0, 2.0, 0), 'fov': 40}, (0, 1, 0), 8)
    # characters with props
    p = T.drink({'face': 'eyes_wide', 'head_flash': 1.0, 'yaw': 20}, 'r', 1.0, 'milo')
    it = T.avatar_items('milo', p) + F.slushie_in_hand('milo', p, 'r') + F.halo('milo', p, 0.6)
    tile('S01 sip + head_flash + halo', it, {'pos': (2.5, 5.4, 9.0), 'target': (0, 4.0, 0), 'fov': 40}, (0, 2, 0), 8)
    p = {'face': 'angry', 'brow_icicles': 1.0, 'yaw': 60, 'mouth': 0.6}
    it = T.avatar_items('milo', p) + F.frost_breath('milo', p, 0.35, power=1.3)
    tile('frost_breath + brow_icicles', it, {'pos': (3.5, 5.5, 13), 'target': (3.4, 4.0, 0), 'fov': 40}, (2, 2, 0), 10)
    p = T.shiver({'face': 'tongue_out', 'ice': 0.6}, 0.3)
    it = T.avatar_items('milo', p) + F.blender_on_tongue('milo', p, spin_t=0.3)
    tile('S07 blender_on_tongue + shiver', it, {'pos': (3.4, 4.2, 7.5), 'target': (0, 3.4, 0.4), 'fov': 40}, (0, 2, 0), 8)
    p = T.dangle({'face': 'tongue_out', 'ice': 1.0, 'pos': (0, 1.2, 0)}, 0.4)
    it = T.avatar_items('milo', p) + F.blender_on_tongue('milo', p, pull=0.3) + \
        F.harness('milo', p, cable_top=(0, 14, 0))
    pp = T.reach({'pos': (2.2, 0, 1.4), 'yaw': -120, 'face': 'angry'}, 'r', T.tongue_tip('milo', p), 'parka1')
    it += T.avatar_items('parka1', pp) + F.crowbar(m=T.hand_matrix('parka1', pp, 'r') @ trans(0, 0.0, 0.0))
    tile('S08 dangle + harness + crowbar', it, {'pos': (4.5, 5.0, 12), 'target': (0.5, 3.8, 0), 'fov': 44}, (0, 2, 0), 10)
    sheet(tiles, 4, 540, 960, HERE + '/freeze_props.png')

if 'creatures' in ARGS:
    R = Renderer(720, 960)
    tiles = []

    def tile(name, items, cam, c=(0, 2, 0), r=14):
        t0 = time.time()
        im = R.render({'cam': cam, 'items': [ground((226, 240, 250))] + list(items), **look('day', center=c, radius=r)})
        print(f'{name}: {len(items)} items {time.time()-t0:.2f}s')
        tiles.append((name, im))
    it = []
    for i, ph in enumerate((0.0, 0.33, 0.66)):
        it += F.polar_bear((-3.6 + 3.6 * i, 0, 0), -15 + 15 * i, dance=0.1, phase=ph)
    it += T.avatar_items('milo', {'pos': (5.6, 0, 1.0), 'yaw': -40})
    tile('3 dancing bears (+ milo for scale)', it, {'pos': (0, 4.5, 20), 'target': (0.6, 2.6, 0), 'fov': 40}, (0, 2, 0), 14)
    for t in (0.0, 0.17):
        tile(f'bear dance t={t}', F.polar_bear((0, 0, 0), 0, dance=t),
             {'pos': (1.5, 3.6, 9), 'target': (0, 2.6, 0), 'fov': 40}, (0, 2, 0), 8)
    tile('annoyed bear (fours) 3/4', F.polar_bear((0, 0, 0), -35, pose={'stand': 0}, face='annoyed'),
         {'pos': (3.0, 3.2, 7.5), 'target': (0, 1.9, 0.6), 'fov': 40}, (0, 1, 0), 8)
    tile('annoyed bear face', F.polar_bear((0, 0, 0), 0, pose={'stand': 0}, face='annoyed'),
         {'pos': (0.5, 3.0, 5.6), 'target': (0, 2.3, 2.2), 'fov': 34}, (0, 1, 0), 8)
    tile('bear walking (fours) side', F.polar_bear((0, 0, 0), 90, pose={'stand': 0}, walk=0.2),
         {'pos': (0.5, 2.6, 10), 'target': (0.5, 1.6, 0), 'fov': 40}, (0, 1, 0), 8)
    it = F.woolly_mammoth((-3.5, 0, 0), 70, walk_t=0.0) + F.woolly_mammoth((4.5, 0, -5), 70, walk_t=0.35) + \
        T.avatar_items('milo', {'pos': (1.0, 0, 6), 'yaw': -20})
    tile('2 mammoths walking (+ milo)', it, {'pos': (3, 7, 34), 'target': (0.5, 5.0, 0), 'fov': 40}, (0, 2, 0), 20)
    tile('mammoth 3/4 front', F.woolly_mammoth((0, 0, 0), 30, walk_t=0.6),
         {'pos': (8, 7, 17), 'target': (0.5, 5.0, 0), 'fov': 40}, (0, 2, 0), 16)
    sheet(tiles, 4, 720, 960, HERE + '/freeze_creatures.png')
