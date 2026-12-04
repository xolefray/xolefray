import sys
sys.path.insert(0, '/home/user/xolefray/phone-battery')
import os
os.chdir('/home/user/xolefray/phone-battery')
from engine import Renderer
import avatar as A, cast, world

OUT = '/home/user/xolefray/phone-battery/tests/cast/'
R = Renderer(w=1200, h=600)


def lineup(names, path, yaw=0):
    items = []
    for i, n in enumerate(names):
        items += A.avatar_items(n, {'pos': ((i - (len(names) - 1) / 2) * 3.6, 0, 0), 'yaw': yaw})
    items.append({'kind': 'box', 'size': (60, 0.2, 30), 'pos': (0, -0.1, 0), 'color': (214, 214, 220)})
    fr = {'cam': {'pos': (0, 3.2, 26), 'target': (0, 2.8, 0), 'fov': 24}, 'items': items,
          **world.look('day', center=(0, 0, 0))}
    R.render(fr).save(OUT + path)


def closeups(names, path):
    from PIL import Image
    Rc = Renderer(w=600, h=600)
    tiles = []
    for n in names:
        items = A.avatar_items(n, {'pos': (0, 0, 0), 'yaw': 0})
        items.append({'kind': 'box', 'size': (60, 0.2, 30), 'pos': (0, -0.1, 0), 'color': (214, 214, 220)})
        fr = {'cam': {'pos': (0, 4.4, 9), 'target': (0, 4.4, 0), 'fov': 24}, 'items': items,
              **world.look('day', center=(0, 0, 0))}
        tiles.append(Rc.render(fr).convert('RGB').resize((400, 400)))
    sheet = Image.new('RGB', (400 * len(tiles), 400), (255, 255, 255))
    for i, t in enumerate(tiles):
        sheet.paste(t, (400 * i, 0))
    sheet.save(OUT + path)


NEW = ['grocer', 'suit', 'mayor', 'steve', 'uncle', 'statue']
CIT = cast.CITIZENS
which = sys.argv[1:] or ['all']
if 'all' in which or 'front' in which:
    lineup(NEW, 'new_lineup.png')
if 'all' in which or 'side' in which:
    lineup(NEW, 'new_lineup_34.png', yaw=35)
if 'all' in which or 'cit' in which:
    lineup(CIT, 'cit_lineup.png')
if 'all' in which or 'close' in which:
    closeups(NEW, 'new_closeups.png')
if 'check' in which:
    lineup(['milo', 'town1'], 'existing_check.png')
print('done', which)
