"""props_leg contact sheets -> tests/props/leg_props.png, leg_fx.png
python3 tests/props/leg_props_sheet.py [props] [fx]"""
import math, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); HERE = ROOT + '/tests/props'
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans, rot_x, rot_y
try:
    import toon as T
    T.avatar_items('milo', T.sit({}, 1.45))
except Exception as e:                  # live toon.py mid-edit: fall back to the HEAD copy saved here
    print('live toon.py failed (%r): using tests/props/_toon_head/toon.py' % e)
    sys.modules.pop('toon', None)
    sys.path.insert(0, HERE + '/_toon_head')
    import toon as T
import props_leg as L
from world import look
ARGS = sys.argv[1:] or ['props', 'fx']
LEG = hasattr(T, 'tip_mug')            # the leg-film rig additions (milo_boxers, kneecap brows, pose helpers)
HERO = 'milo_boxers' if LEG else 'milo'
TW, TH = 540, 960


def font(n):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)


def ground(c=(232, 226, 214)):
    return {'kind': 'box', 'size': (300.0, 0.3, 300.0), 'color': c, 'bevel': False, 'cast': False, 'm': trans(0, -0.15, 0)}


def tiles_floor(c1=(226, 236, 240), c2=(196, 214, 222), n=10, s=1.0):
    out = [ground((30, 34, 44))]
    for i in range(-n, n):
        for j in range(-n, n):
            out.append({'kind': 'box', 'size': (s * 0.96, 0.1, s * 0.96), 'color': c1 if (i + j) % 2 else c2, 'bevel': False,
                        'cast': False, 'm': trans(i * s + s / 2, -0.05, j * s + s / 2)})
    return out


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


R = Renderer(TW, TH)
tiles = []


def tile(name, items, cam, c=(0, 1, 0), r=8, gr=True, lk='day', floor=None):
    t0 = time.time()
    base = floor if floor is not None else ([ground()] if gr else [])
    im = R.render({'cam': cam, 'items': base + list(items), **look(lk, center=c, radius=r)})
    print(f'{name}: {len(items)} items {time.time()-t0:.2f}s')
    tiles.append((name, im))


if 'props' in ARGS:
    tiles.clear()
    it = L.smartphone((-0.55, 1.0, 0), (0, 0, 0), scale=1.4, scroll=0.2) + \
        L.smartphone((0.55, 1.0, 0), (0, 0, 0), scale=1.4, content='alarm', text='8:59') + \
        L.phone_on_floor((0, 0, 1.0), yaw=20, scale=1.4, night=0.0)
    tile('smartphone feed / alarm / floor', it, {'pos': (0, 1.6, 4.0), 'target': (0, 0.75, 0.3), 'fov': 36})
    it = L.smartphone((0, 1.2, 0), (0, 0, 0), scale=1.6, scroll=0.33, night=1.0) + \
        L.phone_on_floor((0.2, 0, 1.4), yaw=-30, scale=1.4, night=1.0)
    tile('phone night glow (+floor bait)', it, {'pos': (0, 1.9, 4.6), 'target': (0, 0.8, 0.4), 'fov': 36},
         lk='night', floor=tiles_floor((70, 90, 110), (50, 64, 80)))
    it = L.espresso_mug((-0.45, 0.4, 0), (0, -30, 0), t=0.4) + L.espresso_mug((0.6, 0.6, 0.2), (0, 60, 0), t=1.1,
                                                                                   scale=0.8, steam=0)
    tile('espresso_mug (x4) + steam', it, {'pos': (0.3, 1.8, 4.4), 'target': (0, 0.85, 0), 'fov': 36})
    # S02 pour on the kneecap (sitting on the tub edge)
    p = T.sit({'face': 'angry', 'yaw': 0, 'leg_r_state': 'asleep'}, seat_y=1.45)
    p = T.tip_mug(p, 1.0, HERO) if LEG else T.reach(p, 'r', L._pt(L.knee_frame(HERO, p, 'r'), 0.3, 1.25, 0.3), HERO)
    knee = L.knee_frame(HERO, p, 'r')
    kp = L._pt(knee, 0, 0.03, L.KNEE_FACE_Z)
    it = T.avatar_items(HERO, p) + L.mug_pour(HERO, p, 'r', kp, t=0.3, tilt=125) + \
        L.coffee_splash(kp, 0.25, normal=knee[:3, 2], size=0.6)
    it.append({'kind': 'box', 'size': (3, 1.45, 1.2), 'color': (240, 244, 250), 'm': trans(0, 0.72, -0.4)})
    tile('S02 mug_pour -> knee + splash', it, {'pos': (6.0, 3.4, 4.0), 'target': (0.2, 2.4, 0.6), 'fov': 40}, (0, 1, 0), 8)
    it = L.business_card((-0.3, 0.02, 0.4), (25, 0, 0), scale=1.3)
    p = {'pos': (0.9, 0, -0.6), 'yaw': -30}
    it += T.avatar_items(HERO, p) + L.card_at_toes(HERO, p, 'r', slide=0.0)
    tile('business_card + card_at_toes', it, {'pos': (1.2, 2.4, 4.4), 'target': (0.2, 0.3, 0.1), 'fov': 38})
    it = L.green_bottle((-0.4, 0.5, 0), (0, 20, 0), scale=1.2) + L.green_bottle((0.6, 0.45, 0.2), (0, -20, 0), glow=0.3)
    tile('green_bottle glow 1 / 0.3', it, {'pos': (0.2, 1.4, 4.0), 'target': (0, 0.6, 0), 'fov': 34}, lk='night',
         floor=[ground((90, 96, 120))])
    it = L.gavel((-0.5, 0.15, 0.2), (0, 30, -90)) + L.sound_block((0.6, 0, -0.2)) + \
        L.handcuffs((-0.2, 0.06, 1.1), (0, 10, 0), k=1.0) + L.handcuffs((0.5, 0.06, 1.6), (0, -15, 0), k=0.0)
    tile('gavel + block + cuffs shut / open', it, {'pos': (0.4, 2.6, 4.4), 'target': (0.1, 0.2, 0.7), 'fov': 36})
    it = L.caution_tape((-2.2, 2.4, 0), (2.2, 2.4, 0), sag=0.35, posts=True, t=0.4) + \
        L.caution_tape((-2.2, 1.4, 0), (2.2, 1.4, 0), sag=0.2, t=1.0)
    p = {'pos': (0, 0, -1.6), 'face': 'sad', 'knee_l_brows': 'sad'}
    it += T.avatar_items(HERO, p)
    tile('caution_tape (posts / flutter)', it, {'pos': (0, 3.0, 12), 'target': (0, 2.0, 0), 'fov': 40}, (0, 1, 0), 10)
    it = L.wall_clock((0, 2.2, 0), scale=1.0) + L.wall_clock((0, 0.4, 0.5), (0, 0, 0), scale=0.5, time='8:55', alarm=1,
                                                              t=0.1, bells=True)
    tile('wall_clock 4:00 / alarm bells', it, {'pos': (0, 1.6, 6.5), 'target': (0, 1.4, 0), 'fov': 36}, gr=False,
         floor=[{'kind': 'box', 'size': (30, 30, 0.2), 'color': (200, 220, 236), 'm': trans(0, 0, -0.3)}])
    it = L.tiny_tie((-0.3, 0.6, 0), scale=2.0) + L.tiny_glasses((0.35, 0.65, 0), (0, -15, 0), scale=2.0)
    tile('tiny_tie / tiny_glasses (x2)', it, {'pos': (0, 0.75, 2.6), 'target': (0, 0.5, 0), 'fov': 34})
    p = {'pos': (0, 0, 0), 'yaw': 10, 'face': 'neutral', 'leg_r_state': 'awake', 'knee_r_brows': 'polite',
         'knee_l_brows': 'sad'}
    it = T.avatar_items(HERO, p) + L.knee_tie(HERO, p, 'r') + L.knee_glasses(HERO, p, 'r')
    tile('knee_tie + knee_glasses (awake leg)', it, {'pos': (0.7, 1.7, 3.0), 'target': (0.15, 1.35, 0), 'fov': 34},
         lk='day')
    if LEG:
        p = T.sit_toilet_scroll({'face': 'deadpan'}, 0.6)
    else:
        p = T.sit(T.hold_phone({'face': 'deadpan', 'yaw': 0}, 'r', prop=False), seat_y=1.45)
        p['arm_r'] = (40, -10); p['elbow_r'] = 85
    it = T.avatar_items(HERO, p) + L.smartphone_in_hand(HERO, p, 'r', scroll=0.6, night=1.0)
    tile('S01 smartphone_in_hand night', it, {'pos': (2.2, 4.4, 5.5), 'target': (0, 3.4, 0), 'fov': 40}, (0, 1, 0), 8,
         lk='night', floor=[ground((90, 100, 120))])
    p0 = {'face': 'worried', 'pos': (0, 0, 0), 'leg_r_state': 'awake', 'knee_r_brows': 'angry'}
    p = T.reach_down(p0, 0.7, HERO) if LEG else T.reach(p0, 'r', (0.5, 2.6, 1.0), HERO)
    it = T.avatar_items(HERO, p) + L.green_bottle_in_hand(HERO, p, 'r')
    pc = {'face': 'sad', 'pos': (2.4, 0, 0.6), 'yaw': -20}
    if LEG:
        pc = T.cuffed(pc, HERO)
    else:
        pc['arm_l'] = (40, 8); pc['arm_r'] = (40, -8); pc['elbow_l'] = 30; pc['elbow_r'] = 30
    it += T.avatar_items(HERO, pc) + L.handcuffs_on_wrists(HERO, pc, k=1.0)
    tile('bottle in hand / cuffed wrists', it, {'pos': (1.4, 3.6, 8.5), 'target': (1.2, 2.6, 0), 'fov': 40}, (1, 1, 0), 8)
    JS = 'judge' if LEG else 'milo'
    pj = T.reach({'face': 'angry', 'yaw': -20}, 'r', (0.9, 4.6, 0.6), JS)
    it = T.avatar_items(JS, pj) + L.gavel_in_hand(JS, pj, 'r') + L.sound_block((1.0, 1.7, 1.0))
    it.append({'kind': 'box', 'size': (3.5, 1.7, 1.2), 'color': (130, 80, 44), 'm': trans(0.5, 0.85, 1.1)})
    tile('gavel_in_hand', it, {'pos': (2.2, 4.4, 7.5), 'target': (0.4, 3.4, 0), 'fov': 40}, (0, 1, 0), 8)
    sheet(tiles, 4, TW, TH, HERE + '/leg_props.png')

if 'fx' in ARGS:
    tiles.clear()
    cam = {'pos': (0, 1.6, 6.5), 'target': (0, 1.2, 0), 'fov': 40}
    for t in (0.4, 1.2):
        tile(f'zzz t={t}', L.zzz((0, 0.6, 0), t, size=0.5), cam, gr=True)
    for t in (0.04, 0.25, 0.9):
        tile(f'glow_rays t={t}', L.glow_rays((0, 1.4, 0), t, size=0.9), cam, lk='night', floor=[ground((70, 80, 100))])
    for t in (0.06, 0.3, 1.4):
        tile(f'coffee_splash t={t}', L.coffee_splash((0, 0.5, 0), t, size=1.0) +
             [{'kind': 'box', 'size': (1.4, 1.0, 1.4), 'color': (150, 156, 166), 'm': trans(0, 0.0, 0)}], cam)
    M = L.mat_trs((-0.9, 2.3, 0), (90, 115, 0))
    tile('coffee_pour (mug tilted 115)', L.espresso_mug(m=M, level=0.5, steam=0) + L.coffee_pour(L.mug_lip(M), (0.6, 0.3, 0), 0.3),
         {'pos': (0, 1.6, 6.5), 'target': (0, 1.4, 0), 'fov': 40})
    for t in (0.03, 0.25, 1.5):
        tile(f'splinters t={t}', L.splinters((0, 1.5, -1.0), t, dir=(0.3, 0.1, 1), size=0.8),
             {'pos': (2.0, 2.4, 7.5), 'target': (0, 1.0, 0), 'fov': 40})
    for t in (0.5, 2.0):
        tile(f'tear_stream t={t}', L.tear_stream([(-0.2, 1.4, 0), (0.2, 1.4, 0)], t, dir=(0, 0.2, 1)), cam,
             floor=[ground((180, 120, 90))])
    tile('dust_puff t=0.25', L.dust_puff((0, 0.3, 0), 0.25, size=1.2), cam)
    ps = T.run({'pos': (1.0, 0, 0), 'yaw': 90}, 0.2)
    tile('speed_lines (dir +X)', T.avatar_items('milo', ps) + L.speed_lines((1.0, 2.6, 0), (1, 0, 0), 0.3, length=3,
         radius=1.6), {'pos': (0, 2.6, 9.0), 'target': (0, 2.4, 0), 'fov': 40}, lk='night', floor=[ground((70, 80, 100))])
    tile('alarm_flash t=0.1', L.alarm_flash((0, 1.4, 0), 0.1) + L.wall_clock((0, 1.4, 0.2), scale=0.6, time='8:59', alarm=1, t=0.1),
         cam, gr=False, floor=[{'kind': 'box', 'size': (30, 30, 0.2), 'color': (200, 220, 236), 'm': trans(0, 0, -0.5)}])
    tile('gavel_impact t=0.08', L.gavel_impact((0, 0.15, 0), 0.08) + L.sound_block((0, 0, 0)), cam)
    if LEG:
        p = T.face_down_cry({'face': 'cry', 'pos': (0, 0, 0)}, 1.2)
        st = 'milo_robe'
        tile('tears_from_eyes (face_down_cry) t=1.2', T.avatar_items(st, p) + L.tears_from_eyes(st, p, 1.2, floor=0),
             {'pos': (3.2, 1.6, 3.0), 'target': L.T.head_center(st, p), 'fov': 40}, floor=[ground((150, 110, 160))])
        pk = {'leg_r_state': 'awake', 'knee_r_brows': 'angry', 'knee_brow_pop': 1.0, 'leg_vibe': 1.0, 'leg_t': 0.2}
        tile('glow_rays behind knee, core .3', T.avatar_items(HERO, pk) + L.glow_rays(L._pt(T.knee_matrix(HERO, pk, 'r'), 0, 0, -0.5), 0.25, size=0.8, core=0.3),
             {'pos': (0.8, 2.0, 5.0), 'target': (0.2, 1.6, 0), 'fov': 40}, lk='night', floor=[ground((70, 80, 100))])
    else:
        p = {'face': 'sad', 'pos': (0, 0, 0), 'yaw': 0}
        tile('tears_from_eyes t=1.2', T.avatar_items('milo', p) + L.tears_from_eyes('milo', p, 1.2, floor=0),
             {'pos': (1.6, 4.6, 5.0), 'target': (0, 3.6, 0.6), 'fov': 40})
    sheet(tiles, 4, TW, TH, HERE + '/leg_fx.png')
