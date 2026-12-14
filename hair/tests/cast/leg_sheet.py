"""Leg-film cast sheets: leg_lineup.png, leg_states.png, leg_poses.png
python3 tests/cast/leg_sheet.py [lineup] [states] [poses]"""
import math, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); HERE = ROOT + '/tests/cast'
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans, project
import toon as T
from world import look
ARGS = sys.argv[1:] or ['lineup', 'states', 'poses']
NEW = ['milo_boxers', 'milo_robe', 'barista', 'judge', 'bailiff', 'street1', 'street2', 'street3']
MB = 'milo_boxers'


def font(n):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)


def ground(c=(240, 236, 226)):
    return {'kind': 'box', 'size': (300.0, 0.3, 300.0), 'color': c, 'bevel': False, 'cast': False, 'm': trans(0, -0.15, 0)}


def box(pos, size, col):
    return {'kind': 'box', 'size': size, 'color': col, 'bevel': True, 'm': trans(*pos)}


def fr(items, cam, c=(0, 2, 0), r=12, lk='day'):
    return {'cam': cam, 'items': [ground()] + list(items), **look(lk, center=c, radius=r)}


def grid(tiles, cols, tw, th, lab=34):
    rows = math.ceil(len(tiles) / cols)
    sh = Image.new('RGB', (cols * tw, rows * (th + lab)), (30, 30, 36))
    d = ImageDraw.Draw(sh)
    for i, (label, im) in enumerate(tiles):
        r, c = divmod(i, cols)
        x, y = c * tw, r * (th + lab)
        d.text((x + 8, y + lab / 2), label, font=font(20), fill=(255, 226, 120), anchor='lm')
        sh.paste(im, (x, y + lab))
    return sh


def orbit(tgt, dist, yaw, h, fov=34):
    a = math.radians(yaw)
    return {'pos': (tgt[0] + dist * math.sin(a), tgt[1] + h, tgt[2] + dist * math.cos(a)), 'target': tgt, 'fov': fov}


if 'lineup' in ARGS:
    W, H = 1600, 760
    R = Renderer(W, H)
    rows = []
    xs = [(i - (len(NEW) - 1) / 2) * 1.9 for i in range(len(NEW))]
    cam = {'pos': (0, 3.2, 30), 'target': (0, 2.8, 0), 'fov': 15}
    for yaw in (0, 35, 180):
        items = []
        for st, x in zip(NEW, xs):
            items += T.avatar_items(st, {'pos': (x, 0, 0), 'yaw': yaw})
        im = R.render(fr(items, cam, (0, 2, 0), 18))
        d = ImageDraw.Draw(im)
        for st, x in zip(NEW, xs):
            d.text((project(cam, (x, -0.3, 0), W, H)[0], H - 26), st, font=font(18), fill=(20, 20, 30), anchor='mm')
        rows.append(im)
    out = Image.new('RGB', (W, 3 * H))
    for i, im in enumerate(rows):
        out.paste(im, (0, i * H))
    out.save(HERE + '/leg_lineup.png')

if 'states' in ARGS:
    R = Renderer(400, 600)
    tiles = []
    cam = orbit((0, 1.7, 0), 8.0, 25, 0.6, 32)
    for lab, p in (('normal', {}), ('asleep', {'leg_r': 'asleep'}), ('asleep k.5', {'leg_r': 'asleep', 'leg_r_k': 0.5}),
                   ('awake+brows', {'leg_r': 'awake', 'knee_r_brows': 'angry', 'leg_rays': 1, 'leg_vibe': 1, 'leg_t': 0.1}),
                   ('fold .5', {'leg_r': 'asleep', 'leg_r_fold': 0.5}), ('fold 1', {'leg_r': 'asleep', 'leg_r_fold': 1.0})):
        p = dict(p, face='deadpan')
        tiles.append((lab, R.render(fr(T.avatar_items(MB, p), cam, (0, 2, 0), 8))))
    # knee close-ups
    for ex in ('angry', 'polite', 'smug', 'curious', 'sad', 'scheming'):
        p = {'leg_r': 'awake', 'knee_r_brows': ex}
        if ex == 'sad':
            p = {'knee_l_brows': 'sad'}
        sd = 'l' if ex == 'sad' else 'r'
        kp = T.knee_point(MB, p, sd)
        tiles.append(('knee ' + ex + (' (L leg)' if sd == 'l' else ''),
                      R.render(fr(T.avatar_items(MB, p), orbit(kp, 2.2, 8, 0.1, 30), kp, 4))))
    for lab, p, yw in (('3/4 angry', {'leg_r': 'awake', 'knee_r_brows': 'angry'}, 45),
                       ('tie', {'leg_r': 'awake', 'knee_r_brows': 'polite', 'knee_r_tie': True}, 15),
                       ('glasses', {'leg_r': 'awake', 'knee_r_brows': 'smug', 'knee_r_glasses': True}, 15),
                       ('glasses low', {'leg_r': 'awake', 'knee_r_brows': 'smug', 'knee_r_glasses': 'low'}, 15),
                       ('tie+glasses 3/4', {'leg_r': 'awake', 'knee_r_brows': 'angry', 'knee_r_tie': True,
                                            'knee_r_glasses': True}, 40),
                       ('asleep knee', {'leg_r': 'asleep'}, 10)):
        kp = T.knee_point(MB, p, 'r')
        tiles.append((lab, R.render(fr(T.avatar_items(MB, p), orbit(kp, 2.6, yw, 0.1, 30), kp, 4))))
    for ex in ('panicked', 'scheming', 'defeated', 'cry', 'deadpan', 'angry'):
        p = {'face': ex}
        hc = T.head_center(MB, p)
        tiles.append(('face ' + ex, R.render(fr(T.avatar_items(MB, p), orbit(hc, 2.4, 12, 0.05, 30), hc, 4))))
    grid(tiles, 6, 400, 600).save(HERE + '/leg_states.png')

if 'poses' in ARGS:
    R = Renderer(540, 960)
    tiles = []
    AW = {'leg_r_state': 'awake', 'knee_r_brows': 'angry'}

    def tile(name, items, cam, c=(0, 2, 0)):
        tiles.append((name, R.render(fr(items, cam, c, 10))))
    sel = os.environ.get('SEL')

    def want(n):
        return not sel or any(s in n for s in sel.split(','))
    for nm, fn in (('drag walk', lambda: T.leg_walk(dict(AW), 0.3)), ('sprint', lambda: T.leg_sprint(dict(AW), 0.1)),
                   ('lunge low', lambda: T.leg_lunge(dict(AW), 0.2)), ('lunge up', lambda: T.leg_lunge(dict(AW), 0.5))):
        if not want(nm):
            continue
        p = fn()
        it = T.avatar_items(MB, p)
        tile(nm + ' side', it, orbit((0, 1.6, -1.6), 17, 90, 1.0, 38))
        tile(nm + ' 3/4', it, orbit((0, 1.8, -1.2), 13, 35, 2.0, 38))
    if want('toe'):
        p = T.leg_toe_slide(dict(AW, knee_r_brows='polite', knee_r_tie=True), 0.5)
        it = T.avatar_items(MB, p) + [box((0, 1.375, 1.9), (3, 2.75, 1.6), (150, 100, 70))]
        tile('toe slide side', it, orbit((0, 2.0, 0.0), 13, 90, 1.0, 38))
        tile('toe slide 3/4', it, orbit((0, 2.0, 0.0), 13, 40, 2.0, 38))
    if want('podium'):
        p = T.leg_podium(dict(AW, knee_r_brows='smug', knee_r_glasses=True), 0.0)
        tile('podium 3/4', T.avatar_items(MB, p), orbit((0, 1.8, -1.0), 13, 40, 1.5, 38))
        p = T.leg_podium(dict(AW, knee_r_brows='smug', knee_r_glasses=True), 1.0)
        tile('podium point side', T.avatar_items(MB, p), orbit((0, 1.8, -1.0), 13, 90, 1.5, 38))
    if want('toilet'):
        p = T.sit_toilet_scroll({}, 0.1, style=MB)
        tile('toilet scroll', T.avatar_items(MB, p) + T.phone_items(MB, p, 'r', t=0.1)
             + [box((0, 0.65, -0.1), (1.0, 1.3, 1.3), (250, 250, 250))], orbit((0, 2.4, 0), 10, 25, 1.0, 38))
    if want('faceplant'):
        p = T.faceplant_tub({'pos': (0, 0.4, 0)}, 1.0, 0.1)
        tile('faceplant', T.avatar_items(MB, dict(p, leg_r='asleep')), orbit((0, 2.6, 0), 13, 70, 1.0, 38))
    if want('wobble'):
        p = T.stand_wobble({'leg_r': 'asleep', 'leg_r_fold': 0.7}, 0.2)
        tile('stand wobble + fold', T.avatar_items(MB, p), orbit((0, 2.6, 0), 11, 15, 1.0, 38))
    if want('mug'):
        p = T.sit({'face': 'angry', 'leg_r': 'asleep'}, 1.45)
        p = T.tip_mug(p, 0.8, MB)
        M = T.mug_frame(MB, p, 0.8)
        mug = {'kind': 'cyl', 'radius': 0.24, 'height': 0.5, 'color': (240, 240, 236), 'm': M}
        tile('tip mug', T.avatar_items(MB, p) + [mug], orbit((0, 2.4, 0), 10, 60, 1.0, 38))
    if want('reach'):
        p = T.reach_down(T.leg_walk(dict(AW), 0.0, speed=0.0), 1.0, MB, 'r')
        tile('reach down (dragged)', T.avatar_items(MB, p), orbit((0, 1.8, -1.2), 12, 70, 1.5, 38))
    if want('cuffed'):
        p = T.cuffed({'face': 'defeated'}, MB)
        tile('cuffed', T.avatar_items(MB, p), orbit((0, 2.6, 0), 10, 20, 1.0, 38))
    if want('cry'):
        p = T.face_down_cry({}, 0.1)
        hc = T.head_center('milo_robe', p)
        tile('face down cry (robe)', T.avatar_items('milo_robe', p), orbit((hc[0], 0.5, hc[2] - 1.0), 9, 60, 2.5, 38))
        tile('cry close', T.avatar_items(MB, p), orbit(hc, 3.0, 90, 0.6, 34), hc)
    if want('slide'):
        p = T.slide_phone({}, 1.0)
        M = T.hand_matrix(MB, p, 'r')
        H = T.hand_matrix(MB, p, 'r')
        ph = T.phone_items(m=trans(H[0, 3] + 0.5, 0.05, H[2, 3] + 0.4) @ T.rot_x(-90))
        tile('slide phone', T.avatar_items(MB, p) + ph, orbit((0, 0.8, 1.5), 9, 20, 1.8, 38))
    cols = int(os.environ.get('COLS', '6'))
    grid(tiles, cols, 540, 960).save(HERE + '/leg_poses.png' if not sel else HERE + '/leg_tmp/poses_sel.png')
