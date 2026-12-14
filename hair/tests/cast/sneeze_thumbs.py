"""Thumbs-up check sheet -> tests/cast/sneeze_thumbs.png  (front / 3/4 / left / close / tiny-hand)"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
sys.path.insert(0, ROOT + '/tests/cast')
sys.argv = [sys.argv[0], 'none']
from PIL import Image
from engine import Renderer
import toon as T, props_sn as S
import sneeze_sheet as SS
R = Renderer(540, 960)
tiles = []


def tile(name, st, p, cam, extra=()):
    tiles.append((name, R.render(SS.fr(T.avatar_items(st, p) + list(extra), cam, (0, 3, 0), 8))))


p = T.thumbs_up({'face': 'confident', 'yaw': 12})
hc = T.head_center('milo_black', p)
tile('medium 3/4 + tape', 'milo_black', p, {'pos': (hc[0] + 0.9, hc[1] - 0.4, hc[2] + 4.6), 'target': (hc[0] + 0.3, hc[1] - 0.9, 0), 'fov': 40},
     S.tape_on_mouth('milo_black', p))
tile('medium front', 'milo_black', T.thumbs_up({'face': 'confident'}), {'pos': (0, 4.0, 5.2), 'target': (0, 3.6, 0), 'fov': 40})
tile('3/4 other side', 'worker2', T.thumbs_up({'face': 'happy', 'yaw': -35}), {'pos': (0, 4.0, 5.6), 'target': (0, 3.6, 0), 'fov': 40})
tile('left hand + both', 'tech', T.thumbs_up({'face': 'happy'}, both=True), {'pos': (0.5, 4.0, 5.6), 'target': (0, 3.6, 0), 'fov': 40})
q = T.thumbs_up({'face': 'deadpan', 'frost': 1.0})
hm = T.hand_matrix('p3', q, 'r')[:3, 3]
tile('close (frozen bystander)', 'p3', q, {'pos': (hm[0] + 0.4, hm[1] + 0.2, hm[2] + 1.6), 'target': tuple(hm), 'fov': 34})
tile('small: full body (hand ~40px)', 'milo_black', p, {'pos': (1.2, 3.2, 11), 'target': (0.3, 2.8, 0), 'fov': 40})
W = 540
sh = SS.grid(tiles, 6, W, 960)
small = Image.open
sh.save(ROOT + '/tests/cast/sneeze_thumbs.png')
