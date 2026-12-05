"""STORM agent look-dev sheet.  python3 tests/storm/sheet.py [--big] [names...]
Writes tests/storm/<name>.png (540x960, labelled) and tests/storm/sheet.png (contact sheet)."""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, 'tests', 'storm')

import numpy as np
from PIL import Image, ImageDraw

import avatar as A
import creatures as C
import props as P
import set_storm as ST
import set_town as T
from engine import Renderer, project, mat_trs, trans
from world import look

BIG = '--big' in sys.argv
ARGS = [a for a in sys.argv[1:] if not a.startswith('--')]
W, H = (1080, 1920) if BIG else (540, 960)
R = Renderer(W, H)
TIMES = []


# ---------------------------------------------------------------- stand-ins for other agents' props
def pickaxe_spec():
    return {'name': 'shovel', 'rot': (0, 90, 0)}


def trash_can(pos):
    x, y, z = pos
    c, d = (96, 140, 110), (70, 110, 86)
    return [{'kind': 'cyl', 'radius': 0.72, 'height': 2.1, 'segments': 16, 'pos': (x, y + 1.05, z), 'color': c},
            {'kind': 'cyl', 'radius': 0.8, 'height': 0.22, 'segments': 16, 'pos': (x, y + 2.2, z), 'color': d},
            {'kind': 'box', 'size': (0.5, 0.14, 0.2), 'pos': (x, y + 2.38, z), 'color': d}]


def rusty_chest(pos, yaw):
    M = mat_trs(pos, (yaw, 0, 0)) @ np.diag([0.8, 0.8, 0.8, 1.0])
    out = []
    for it in P.prop('chest', m=M):
        d = dict(it)
        col = d.get('color', (200, 200, 200))
        d['color'] = (int(col[0] * 0.75 + 20), int(col[1] * 0.45), int(col[2] * 0.3))
        d.pop('emit', None)
        out.append(d)
    return out


# ---------------------------------------------------------------- helpers
def face_px(cam, style, pose):
    hc = A.head_center(style, pose)
    ht = A.head_top(style, pose)
    a = project(cam, hc, W, H)
    b = project(cam, ht, W, H)
    s = 1080.0 / W
    return round(a[0] * s), round(a[1] * s), round(abs(a[1] - b[1]) * 2 * s)


def guides(im):
    d = ImageDraw.Draw(im)
    s = W / 1080.0
    for y, c in ((160, (255, 255, 0)), (480, (255, 0, 255)), (700, (255, 0, 255)), (1590, (0, 255, 255))):
        d.line([(0, y * s), (10 * s, y * s)], fill=c, width=2)
        d.line([(W - 10 * s, y * s), (W, y * s)], fill=c, width=2)
    return im


def label(im, txt):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 22], fill=(20, 20, 20))
    d.text((6, 5), txt, fill=(255, 230, 120))
    return im


def shot(name, fr, txt=''):
    t0 = time.time()
    im = R.render(fr)
    dt = time.time() - t0
    t0 = time.time()
    im = R.render(fr)
    dt2 = time.time() - t0
    TIMES.append((name, len(fr['items']), dt2))
    print(f'{name}: {len(fr["items"])} items, {dt:.2f}s first, {dt2:.2f}s warm', flush=True)
    im = label(guides(im), f'{name} {txt}')
    im.save(os.path.join(OUT, ('big_' if BIG else '') + name + '.png'))
    return im


def town():
    return list(T.town_items())


def want(n):
    return not ARGS or n in ARGS


ims = []
TT = 0.4

# 1. OUTSIDE day: street cam looking +X at the wall, Milo walking toward camera
if want('outside'):
    cam = {'pos': (8.0, 3.6, 8.5), 'target': (30.0, 6.0, 6.0), 'fov': 46}
    mp = A.walk({'pos': (16.0, 0, 7.0), 'yaw': -95, 'face': 'bored'}, TT)
    items = town() + ST.storm_items(TT, cam) + A.avatar_items('milo', mp)
    print('outside milo', face_px(cam, 'milo', mp))
    ims.append(shot('outside', {'cam': cam, 'items': items, **look('day', center=mp['pos'])}, 'day, cam x=8 -> +X'))

# 2. INSIDE day: hook_guy with blondie + golden chest
if want('hook'):
    cam = dict(ST.CAMS['hook_guy'])
    g = {'pos': ST.STORM['guy'], 'yaw': ST.STORM['yaw']['guy'], 'face': 'deadpan', 'arm_r': (150, 10),
         'arm_l': (150, -10), 'prop_r': pickaxe_spec(), 'bend': -6}
    items = town() + ST.storm_items(TT, cam) + A.avatar_items('blondie', g)
    items += P.prop('chest', pos=ST.STORM['guy_chest'], rot=(ST.STORM['yaw']['guy_chest'], 0, 0), scale=1.25)
    print('hook guy', face_px(cam, 'blondie', g))
    ims.append(shot('hook', {'cam': cam, 'items': items, **look('storm', center=ST.STORM['guy'])}, 'storm_look'))

# 3. hook_wide with the jumped squad
if want('hook_wide'):
    cam = dict(ST.CAMS['hook_wide'])
    g = {'pos': ST.STORM['guy'], 'yaw': ST.STORM['yaw']['guy'], 'face': 'deadpan', 'arm_r': (60, 10),
         'arm_l': (60, -10), 'prop_r': pickaxe_spec()}
    items = town() + ST.storm_items(TT, cam) + A.avatar_items('blondie', g)
    items += P.prop('chest', pos=ST.STORM['guy_chest'], rot=(ST.STORM['yaw']['guy_chest'], 0, 0), scale=1.25)
    for st, sp, yw, lift, face in zip(('stu1', 'stu5', 'stu8'), ST.STORM['jumped_spots'],
                                      ST.STORM['yaw']['jumped_spots'], (2.5, 0.0, 1.0), ('panic', 'scream', 'dizzy')):
        items += A.avatar_items(st, {'pos': sp, 'yaw': yw, 'lift': lift, 'face': face, 'arm_l': (160, 30),
                                     'arm_r': (140, 40), 'roll': 25 if lift else 0})
    jx, jy, jz = ST.STORM['jumped']
    items += P.puff((jx, 2.2, jz), 5.0, 0.35)
    print('hook_wide guy', face_px(cam, 'blondie', g))
    ims.append(shot('hook_wide', {'cam': cam, 'items': items, **look('storm', center=ST.STORM['guy'])}, 'squad jumped'))

# 4. lawn backdrop: neighbour on his lawn, wall looming
if want('lawn'):
    cam = dict(ST.CAMS['lawn_backdrop'])
    npose = {'pos': ST.STORM['lawn'], 'yaw': ST.STORM['yaw']['lawn'], 'face': 'yell', 'arm_l': (165, 20), 'arm_r': (165, 20)}
    items = town() + ST.storm_items(TT, cam) + A.avatar_items('neighbor', npose)
    for i, (dx, dz) in enumerate([(2.0, 1.2), (3.0, -0.4), (2.6, 2.6)]):
        items += P.prop('chest', pos=(npose['pos'][0] - dx, 0, npose['pos'][2] + dz), rot=(20 * i, 0, 0), open=1.0)
    print('lawn neighbor', face_px(cam, 'neighbor', npose))
    ims.append(shot('lawn', {'cam': cam, 'items': items, **look('day', center=npose['pos'])}, 'S03 b2 backdrop'))

# 5. twilight edge medium
if want('edge'):
    cam = dict(ST.CAMS['edge_medium'])
    mp = {'pos': ST.STORM['edge_street'], 'yaw': ST.STORM['yaw']['edge_street'], 'face': 'bored',
          'arm_r': (10, 0), 'prop_r': pickaxe_spec()}
    items = town() + ST.storm_items(TT, cam) + A.avatar_items('milo', mp)
    for st, sp, yw, fc in zip(('carry1', 'stu6', 'stu10'), ST.STORM['edge_squad'], ST.STORM['yaw']['edge_squad'],
                              ('bored', 'eyes_shut', 'stern')):
        q = {'pos': sp, 'yaw': yw, 'face': fc}
        items += A.avatar_items(st, q)
        print('edge', st, face_px(cam, st, q))
    print('edge milo', face_px(cam, 'milo', mp))
    ims.append(shot('edge', {'cam': cam, 'items': items, **look('twilight', center=ST.STORM['edge_street'])},
                    'twilight'))

# 6. alley low with Kevin
def alley_items(cam, kpos, kw, mface='bored', myaw=None):
    k_pose = dict({'pos': kpos, 'yaw': 90}, **kw)
    mp = {'pos': ST.STORM['alley_milo'], 'yaw': ST.STORM['yaw']['alley_milo'] if myaw is None else myaw,
          'face': mface, 'head_pitch': 20 if myaw is None else 0}
    items = town() + ST.storm_items(TT, cam) + C.turtle_items(k_pose) + A.avatar_items('milo', mp)
    items += rusty_chest(ST.STORM['alley'], ST.STORM['yaw']['alley'])
    items += trash_can(ST.STORM['alley_trash'])
    return items, mp


if want('alley'):
    cam = dict(ST.CAMS['alley_low'])
    f, h = ST.STORM['alley_kevin_from'], ST.STORM['alley_kevin_hit']
    kp = (f[0] + 0.55 * (h[0] - f[0]), 0.08, f[2])
    items, mp = alley_items(cam, kp, {'walk': 0.3})
    print('alley milo', face_px(cam, 'milo', mp))
    ims.append(shot('alley', {'cam': cam, 'items': items, **look('twilight', center=ST.STORM['alley'])}, 'S08 low'))

if want('alley_pop'):
    cam = dict(ST.CAMS['alley_pop'])
    items, mp = alley_items(cam, ST.STORM['alley_kevin_hit'], {'head_yaw': 50})
    items += P.beam(ST.STORM['alley'], 14, 1.4, (255, 210, 90))
    ims.append(shot('alley_pop', {'cam': cam, 'items': items, **look('twilight', center=ST.STORM['alley'])}, 'S09'))

if want('alley_reverse'):
    cam = dict(ST.CAMS['alley_reverse'])
    items, mp = alley_items(cam, ST.STORM['alley_kevin_hit'], {'head_yaw': -30}, 'pinpoint', ST.STORM['yaw']['alley_milo_reverse'])
    items += P.beam(ST.STORM['alley'], 14, 1.4, (255, 210, 90))
    items += P.prop('coin', pos=ST.STORM['alley_token'], rot=(200, 0, 0), scale=1.6)
    print('alley_reverse milo', face_px(cam, 'milo', mp))
    ims.append(shot('alley_reverse', {'cam': cam, 'items': items, **look('twilight', center=ST.STORM['alley'])}, 'S09 b2'))

# 7. wall swirl t=0/1/2 from outside
for tw in (0.0, 1.0, 2.0):
    n = f'wall_t{int(tw)}'
    if want(n) or (ARGS and 'wall' in ARGS):
        cam = {'pos': (14.0, 5.0, 12.0), 'target': (34.0, 14.0, 2.0), 'fov': 50}
        items = town() + ST.storm_items(tw, cam)
        ims.append(shot(n, {'cam': cam, 'items': items, **look('day')}, f't={tw}'))

# 7b. inside along Z
if want('inside_z'):
    cam = {'pos': (41.0, 4.0, 22.0), 'target': (37.0, 4.0, 0.0), 'fov': 46}
    mp = {'pos': (39.0, 0, 9.0), 'yaw': 160, 'face': 'deadpan'}
    items = town() + ST.storm_items(TT, cam) + A.avatar_items('blondie', mp)
    ims.append(shot('inside_z', {'cam': cam, 'items': items, **look('storm', center=mp['pos'])}, 'inside, along Z'))

# 8. tower collapse with vince
for kk in (0.0, 0.15, 0.3, 0.6, 1.0, 1.5):
    n = f'tower_k{kk}'
    if want(n) or (ARGS and 'tower' in ARGS):
        cam = dict(ST.CAMS['tower'])
        vp = {'pos': ST.TOWER['street_spot'], 'yaw': ST.TOWER['street_yaw'], 'face': 'smug', 'shades': True}
        items = town() + ST.storm_items(TT, cam) + ST.tower_items(kk, TT) + ST.chest_rain(kk, TT)
        items += A.avatar_items('vince', vp)
        print('tower vince', face_px(cam, 'vince', vp))
        ims.append(shot(n, {'cam': cam, 'items': items, **look('day', center=ST.TOWER['street_spot'], radius=45)},
                        f'k={kk}'))

# 9. map
if want('map'):
    cam = {'pos': (-15.0, 430.0, 0.0), 'target': (-15.0, 0.0, 0.01), 'fov': 32, 'roll': 90}
    items = town() + ST.storm_items(TT, cam) + ST.tower_items(0.0)
    marks = []
    for nme, p in ST.STORM.items():
        if nme == 'yaw':
            continue
        pts = p if isinstance(p, list) else [p]
        for q in pts:
            marks.append({'kind': 'cyl', 'radius': 0.9, 'height': 0.6, 'pos': (q[0], 8.0, q[2]),
                          'color': (255, 40, 40), 'unlit': True, 'cast': False})
    for nm, c in ST.CAMS.items():
        marks.append({'kind': 'box', 'size': (1.6, 0.6, 1.6), 'pos': (c['pos'][0], 9.0, c['pos'][2]),
                      'color': (20, 20, 255), 'unlit': True, 'cast': False})
    marks.append({'kind': 'cyl', 'radius': 1.2, 'height': 0.6, 'pos': (ST.TOWER['street_spot'][0], 60, ST.TOWER['street_spot'][2]),
                  'color': (255, 40, 40), 'unlit': True, 'cast': False})
    # park rectangle outline (shop)
    for (x0, z0, x1, z1) in [(-42, -54, 2, -54), (-42, -80, 2, -80), (-42, -54, -42, -80), (2, -54, 2, -80)]:
        marks.append({'kind': 'box', 'size': (max(0.6, abs(x1 - x0)), 0.4, max(0.6, abs(z1 - z0))),
                      'pos': ((x0 + x1) / 2, 8, (z0 + z1) / 2), 'color': (255, 255, 255), 'unlit': True, 'cast': False})
    fr = {'cam': cam, 'items': items + marks, **look('day', shadows=None, fog=None)}
    im = shot('map', fr, 'top-down (+X down, +Z left)')
    d = ImageDraw.Draw(im)
    lab = [(n, p) for n, p in ST.STORM.items() if n not in ('yaw', 'jumped_spots', 'edge_squad', 'edge_helmets')]
    lab += [('cam:' + n, c['pos']) for n, c in ST.CAMS.items()]
    lab += [('TOWER', ST.TOWER['pos']), ('vince', ST.TOWER['street_spot']), ('chests', ST.TOWER['chest_center'])]
    for n, p in lab:
        x, y, _ = project(cam, p, W, H)
        d.text((x + 3, y - 5), n, fill=(255, 255, 255) if n.startswith('cam') else (255, 255, 0))
    im.save(os.path.join(OUT, ('big_' if BIG else '') + 'map.png'))
    ims.append(im)

if ims and not BIG:
    cols = min(6, len(ims))
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * 270, rows * 480), (30, 30, 30))
    for i, im in enumerate(ims):
        sheet.paste(im.resize((270, 480)), ((i % cols) * 270, (i // cols) * 480))
    sheet.save(os.path.join(OUT, 'sheet.png'))
print('done', [(n, c, round(t, 2)) for n, c, t in TIMES])
