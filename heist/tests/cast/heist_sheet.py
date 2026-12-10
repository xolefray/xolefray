"""Heist-film cast sheet -> tests/cast/heist_sheet.png   python3 tests/cast/heist_sheet.py [lineup] [faces] [poses]"""
import math, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); HERE = ROOT + '/tests/cast'
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans, project, rot_x, rot_y, rot_z, scale_m
import toon as T
from world import look
ARGS = sys.argv[1:] or ['lineup', 'faces', 'poses']
NEW = [('milo_gamer', 'milo_gamer', {}), ('milo_robber', 'milo_robber', {}), ('robber mask_up', 'milo_robber', {'mask_up': True}),
       ('milo_jail', 'milo_jail', {}), ('cop1', 'cop1', {}), ('cop2', 'cop2', {}), ('cop3', 'cop3', {}), ('cop4', 'cop4', {})]
G, MR, MJ = 'milo_gamer', 'milo_robber', 'milo_jail'
METAL, GLASS = (150, 156, 166), (190, 230, 250)


def font(n):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)


def ground(c=(240, 236, 226)):
    return {'kind': 'box', 'size': (300.0, 0.3, 300.0), 'color': c, 'bevel': False, 'cast': False, 'm': trans(0, -0.15, 0)}


def box(m, size, col, **kw):
    d = {'kind': 'box', 'size': size, 'color': col, 'bevel': False, 'm': m}
    d.update(kw)
    return d


def fr(items, cam, c=(0, 2, 0), r=12, lk='day'):
    return {'cam': cam, 'items': [ground()] + list(items), **look(lk, center=c, radius=r)}


def grid(tiles, cols, tw, th, lab=30, title=None):
    rows = math.ceil(len(tiles) / cols)
    top = 50 if title else 0
    sh = Image.new('RGB', (cols * tw, top + rows * (th + lab)), (30, 30, 36))
    d = ImageDraw.Draw(sh)
    if title:
        d.text((12, 25), title, font=font(30), fill=(255, 255, 255), anchor='lm')
    for i, (label, im) in enumerate(tiles):
        r, c = divmod(i, cols)
        x, y = c * tw, top + r * (th + lab)
        d.text((x + 8, y + lab / 2), label, font=font(18), fill=(255, 226, 120), anchor='lm')
        sh.paste(im, (x, y + lab))
    return sh


def orbit(tgt, dist, yaw, h, fov=34):
    a = math.radians(yaw)
    return {'pos': (tgt[0] + dist * math.sin(a), tgt[1] + h, tgt[2] + dist * math.cos(a)), 'target': tgt, 'fov': fov}


def pad(M):
    return [box(M, (0.62, 0.12, 0.3), (40, 40, 48)), box(M @ trans(0, 0.07, 0), (0.3, 0.03, 0.14), (90, 240, 255), unlit=True)]


def hammer(M):
    L = T.HAMMER_L
    return [box(M @ trans(0, L / 2 - 0.1, 0), (0.08, L + 0.1, 0.08), (150, 100, 60)),
            box(M @ trans(0, L, 0.05), (0.14, 0.14, 0.42), (60, 64, 72)),
            box(M @ trans(0, L + 0.02, -0.25) @ rot_x(30), (0.12, 0.08, 0.22), (60, 64, 72))]


def pistols(st, p, col=(250, 210, 30)):
    out = []
    for Mg in T.pistol_frames(st, p):
        out += [box(Mg @ trans(0, 0.06, 0.2), (0.09, 0.14, 0.42), col), box(Mg @ trans(0, -0.08, 0.02), (0.08, 0.22, 0.1), (40, 40, 44))]
    return out


if 'lineup' in ARGS:
    W, H = 2000, 900
    R = Renderer(W, H)
    xs = [(i - (len(NEW) - 1) / 2) * 2.1 for i in range(len(NEW))]
    cam = {'pos': (0, 3.8, 38), 'target': (0, 3.4, 0), 'fov': 14}
    rows = []
    for yaw in (0, 35):
        items = []
        for (lab, st, p), x in zip(NEW, xs):
            items += T.avatar_items(st, dict(p, pos=(x, 0, 0), yaw=yaw))
        im = R.render(fr(items, cam, (0, 2, 0), 22))
        d = ImageDraw.Draw(im)
        for (lab, st, p), x in zip(NEW, xs):
            d.text((project(cam, (x, -0.3, 0), W, H)[0], H - 24), lab, font=font(19), fill=(20, 20, 30), anchor='mm')
        rows.append(im)
    out = Image.new('RGB', (W, 2 * H + 50), (30, 30, 36))
    ImageDraw.Draw(out).text((12, 25), 'HEIST STYLES (front / 3-4)', font=font(30), fill=(255, 255, 255), anchor='lm')
    for i, im in enumerate(rows):
        out.paste(im, (0, 50 + i * H))
    out.save(HERE + '/heist_tmp_lineup.png')

if 'faces' in ARGS:
    TW, TH = 400, 400
    R = Renderer(TW, TH)
    tiles = []
    F = [('gamer bloodshot', G, {}),
         ('bloodshot look+blink .4', G, {'look': (0.6, -0.3), 'blink': 0.4}),
         ('robber mask_tilt 0', MR, {'mask_tilt': 0.0}),
         ('robber mask (default -13)', MR, {}),
         ('mask_tilt +20 shocked', MR, {'mask_tilt': 20.0, 'face': 'shocked'}),
         ('mask 3/4', MR, {'face': 'confident'}),
         ('bump 0 (mask)', MR, {'bump': 0.0, 'face': 'shocked'}),
         ('bump .6 (pop overshoot)', MR, {'bump': 0.6, 'face': 'shocked'}),
         ('bump 1', MR, {'bump': 1.0, 'face': 'eyes_squeeze'}),
         ('grin_smug + bump (mask)', MR, {'face': 'grin_smug', 'bump': 1}),
         ('grin_smug + sweat', MR, {'face': 'grin_smug', 'bump': 1, 'sweat': 1, 'sweat_t': 0.2}),
         ('grin_smug bare', 'milo_gamer', {'face': 'grin_smug', 'bloodshot': 0}),
         ('serene (mask)', MR, {'face': 'serene', 'bump': 1}),
         ('serene mask_up', MR, {'face': 'serene', 'bump': 1, 'mask_up': True}),
         ('deadpan (mask)', MR, {'face': 'deadpan', 'bump': 1}),
         ('jail deadpan', MJ, {'bump': 1}),
         ('jail mashing (mouth .2)', MJ, {'mouth_open': 0.15}),
         ('cop1 / cop3 / cop4', 'cop1', {}),
         ('cop3', 'cop3', {'face': 'angry'}),
         ('cop4', 'cop4', {}),
         ('tased grit (mask)', MR, {'face': 'grit', 'bump': 1}),
         ('chew eyes_wide mouth', MR, {'face': 'eyes_wide', 'mouth_open': 0.6, 'bump': 1}),
         ('gamer serene', G, {'face': 'serene'}),
         ('robber mask_up smug', MR, {'mask_up': True, 'face': 'smug', 'bump': 1})]
    for lab, st, p in F:
        hc = T.head_center(st, p)
        it = T.avatar_items(st, p)
        yw = 40 if '3/4' in lab else 12
        hs = T.head_size(st, p)
        c = np.array(hc) + ([0, 0.25, 0] if st.startswith('cop') else [0, 0.05, 0])
        tiles.append((lab, R.render(fr(it, orbit(c, (2.7 if st.startswith('cop') else 2.3) * hs / 1.1, yw, 0.05, 30), hc, 4))))
    grid(tiles, 6, TW, TH, title='FACES (heist)').save(HERE + '/heist_tmp_faces.png')

if 'poses' in ARGS:
    TW, TH = 400, 600
    R = Renderer(TW, TH)
    tiles = []

    def tile(name, items, cam, c=(0, 2, 0)):
        tiles.append((name, R.render(fr(items, cam, c, 10))))
    p = T.controller_hold({}, G)
    tile('controller_hold + pad', T.avatar_items(G, p) + pad(T.controller_frame(G, p)), orbit((0, 3.6, 0), 9, 25, 0.6, 34))
    p = T.thumbs_mash({'face': 'deadpan'}, 0.035, MJ)
    tile('thumbs_mash cuffed t1', T.avatar_items(MJ, p), orbit((0, 3.7, 0), 7, 20, 0.4, 34))
    p = T.door_kick({}, 0.2)
    tile('door_kick k .2 chamber', T.avatar_items(MR, p) + hammer(T.hammer_frame(MR, p)), orbit((0, 3.0, 0), 13, 70, 0.8, 34))
    p = T.door_kick({}, 0.6)
    tile('door_kick k .6 kick/hold', T.avatar_items(MR, p) + hammer(T.hammer_frame(MR, p)) +
         [box(trans(0, 2.4, 2.6), (2.4, 4.8, 0.2), (120, 80, 50))], orbit((0, 3.0, 0.5), 13, 70, 0.8, 34))
    p = T.hammer_swing({}, 0.0)
    tile('hammer_swing k0', T.avatar_items(MR, p) + hammer(T.hammer_frame(MR, p)), orbit((0, 3.6, 0), 14, 70, 0.6, 34))
    p = T.hammer_swing({}, 1.0)
    h = T.hammer_head(MR, p)
    tile('hammer_swing k1 + case', T.avatar_items(MR, p) + hammer(T.hammer_frame(MR, p)) +
         [box(trans(h[0], (h[1] - 0.12) / 2, h[2]), (1.6, h[1] - 0.12, 1.0), GLASS, alpha=0.6)], orbit((0, 3.0, 0.8), 13, 70, 0.8, 34))
    p = T.hammer_rebound({'bump': 1}, 1.0)
    tile('hammer_rebound k1 +bump', T.avatar_items(MR, p) + hammer(T.hammer_frame(MR, p)), orbit((0, 3.6, 0), 11, 60, 0.6, 34))
    p = T.grab_run({'face': 'grin_smug', 'bump': 1}, 0.1)
    tile('grab_run (watch up)', T.avatar_items(MR, p) + [box(trans(*T.hand_world(MR, p, 'r')) @ trans(0, 0.15, 0), (0.18, 0.18, 0.06), (250, 200, 60))],
         orbit((0, 3.2, 0), 13, 60, 0.6, 34))
    p = T.waddle({'bump': 1}, 0.1)
    tile('waddle', T.avatar_items(MR, p), orbit((0, 2.0, 0), 12, 50, 1.2, 34))
    p = T.bush_crouch({'bump': 1, 'face': 'deadpan'})
    kc = (np.array(T.knee_point(MR, p, 'l')) + T.knee_point(MR, p, 'r')) / 2
    tile('bush_crouch (butt back)', T.avatar_items(MR, p) + [box(trans(kc[0], 0.6, kc[2]) @ rot_y(20), (1.3, 1.2, 1.3), (60, 150, 60))],
         orbit((0, 1.8, 0), 12, 105, 1.4, 34))
    tile('bush_crouch from behind', T.avatar_items(MR, p) + [box(trans(kc[0], 0.6, kc[2]) @ rot_y(20), (1.3, 1.2, 1.3), (60, 150, 60))],
         orbit((0, 1.8, 0), 12, 200, 2.4, 34))
    p = T.drive({'pos': (0, 0, 0), 'face': 'grin_smug', 'bump': 1}, steer=15)
    W = T.wheel_frame(MR, p)
    wheel = [box(W @ rot_z(a) @ trans(0, T.WHEEL_R, 0), (0.24, 0.07, 0.07), (30, 30, 34)) for a in range(0, 360, 30)] + \
        [box(W @ trans(0, 0, 0.5), (0.08, 0.08, 1.0), (30, 30, 34))]
    tile('drive (wheel_frame)', T.avatar_items(MR, p) + wheel + [box(trans(0, 1.3, 0), (1.2, 0.3, 1.2), (80, 80, 90))],
         orbit((0, 3.4, 0.4), 11, 55, 0.6, 34))
    p = T.dive_out({'bump': 1}, 0.3, center=(0, 3.0, 0))
    tile('dive_out k .3', T.avatar_items(MR, p), orbit((0, 3.0, 0), 13, 80, 0.6, 34))
    p = T.dive_out({'bump': 1}, 1.0, center=(0, 3.0, 0))
    tile('dive_out k 1', T.avatar_items(MR, p), orbit((0, 3.0, 0), 13, 60, 1.0, 34))
    p = T.apply_vibrate(T.tased({'bump': 1}), 0.13)
    tile('tased + vibrate', T.avatar_items(MR, p), orbit((0, 0.6, -2.6), 10, 60, 3.0, 34))
    p = T.apply_vibrate(T.tased_chew({'bump': 1}, 1.0, 0.1), 0.13)
    B = T.bar_frame(MR, p)
    tile('tased_chew + bar', T.avatar_items(MR, p) + [box(B @ trans(0, 0.1, 0), (0.2, 0.55, 0.08), (110, 60, 30))],
         orbit((0, 0.8, -3.6), 6, 50, 3.0, 34))
    p = T.backseat_chill({'pos': (0, 0, 0), 'bump': 1})
    tile('backseat_chill (cuffed)', T.avatar_items(MR, p) + [box(trans(0, 1.3, 0), (2.0, 0.3, 1.3), (60, 60, 66)),
         box(trans(0, 2.8, -0.85) @ rot_x(-16), (2.0, 3.0, 0.3), (60, 60, 66))], orbit((0, 3.4, 0), 10, 30, 0.6, 34))
    p = T.bunk_sit({'pos': (0, 0, 0)}, 1.0, t=0.035)
    tile('bunk_sit + thumbs_mash', T.avatar_items(MJ, p) + [box(trans(0, 0.9, -0.2), (3.0, 0.2, 1.4), METAL)],
         orbit((0, 3.0, 0), 11, 25, 0.6, 34))
    p = T.cop_aim({}, 'cop1')
    tile('cop_aim (taser)', T.avatar_items('cop1', p) + pistols('cop1', p), orbit((0, 3.6, 0), 13, 60, 0.6, 34))
    p = T.cop_aim({}, 'cop2', aim_pitch=-15)
    tile('cop_aim front, pistol', T.avatar_items('cop2', p) + pistols('cop2', p, (40, 40, 44)), orbit((0, 3.6, 0), 13, 20, 0.6, 34))
    p = T.controller_hold({'face': 'deadpan', 'look': (0, -0.5)}, G)
    tile('gamer hold close', T.avatar_items(G, p) + pad(T.controller_frame(G, p)), orbit((0, 4.2, 0), 5, 15, 0.0, 34))
    grid(tiles, 7, TW, TH, title='POSES').save(HERE + '/heist_tmp_poses.png')

if all(os.path.exists(HERE + '/heist_tmp_%s.png' % k) for k in ('lineup', 'faces', 'poses')):
    ims = [Image.open(HERE + '/heist_tmp_%s.png' % k) for k in ('lineup', 'faces', 'poses')]
    W = max(i.width for i in ims)
    out = Image.new('RGB', (W, sum(i.height for i in ims)), (30, 30, 36))
    y = 0
    for i in ims:
        out.paste(i, ((W - i.width) // 2, y)); y += i.height
    out.save(HERE + '/heist_sheet.png')
