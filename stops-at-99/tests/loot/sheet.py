"""LOOT agent look-dev sheets.  python3 tests/loot/sheet.py [section ...] [--big]
sections: token chests pick helmet pile bandana haul beam pop final timing"""
import sys, os, time, math
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, project, mat_trs, scale_m, trans, blob_shadow
import avatar as A
import props as P
import props_pt as T
import creatures as C
from world import look

OUT = os.path.join(ROOT, 'tests', 'loot')
BIG = '--big' in sys.argv
W, H = (1080, 1920) if BIG else (540, 960)
R = Renderer(W, H)
try:
    FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
except Exception:
    FONT = ImageFont.load_default()


def ground(y=0.0, col=(206, 200, 188), size=200):
    return [{'kind': 'box', 'size': (size, 0.2, size), 'color': col, 'bevel': False, 'm': trans(0, y - 0.1, 0)}]


def STORM_LOOK(center=(0, 0, 0)):
    return {'sky': {'top': (96, 50, 170), 'horizon': (196, 120, 236), 'bottom': (150, 90, 200)},
            'light': {'dir': (0.5, -1, -0.6), 'ambient': 0.62, 'key': 0.45, 'color': (255, 226, 250),
                      'ambient_color': (214, 180, 255)},
            'shadows': {'strength': 0.35, 'center': center, 'radius': 20},
            'post': {'bloom': 0.45, 'vignette': 0.25, 'saturation': 1.1}}


def TWI_LOOK(center=(0, 0, 0)):
    return {'sky': {'top': (70, 60, 160), 'horizon': (240, 150, 200), 'bottom': (170, 110, 190), 'stars': 0.2},
            'light': {'dir': (0.45, -0.8, -0.6), 'ambient': 0.6, 'key': 0.5, 'color': (255, 214, 180),
                      'ambient_color': (200, 180, 255)},
            'shadows': {'strength': 0.38, 'center': center, 'radius': 20},
            'post': {'bloom': 0.5, 'vignette': 0.3, 'saturation': 1.12}}


def render(fr, label, name=None, times=None):
    P.set_camera(fr['cam'])
    t0 = time.time()
    im = R.render(fr)
    dt = time.time() - t0
    if times is not None:
        times.append((label, len(fr['items']), dt))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 28], fill=(20, 20, 24))
    d.text((6, 3), '%s  [%d it, %.2fs]' % (label, len(fr['items']), dt), fill=(255, 230, 120), font=FONT)
    if name:
        im.save(os.path.join(OUT, name + '.png'))
    return im


def contact(ims, name, cols=4):
    w, h = ims[0].size
    sc = 0.5 if w >= 540 else 1.0
    tw, th = int(w * sc), int(h * sc)
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (tw * cols, th * rows), (30, 30, 30))
    for i, im in enumerate(ims):
        sheet.paste(im.resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
    p = os.path.join(OUT, name + '.png')
    sheet.save(p)
    print('wrote', p, sheet.size)


def cam(pos, target, fov=35):
    return {'pos': tuple(pos), 'target': tuple(target), 'fov': fov}


# ------------------------------------------------------------------ sections
def sec_token():
    ims = []
    base = ground() + [blob_shadow((0, 0, 0), 1.2, 0.3)]
    c = (0, 2.2, 0)
    L = STORM_LOOK(c)
    ims.append(render({'cam': cam((0, 2.4, 5.2), c, 35), 'items': base + T.prop('token', pos=c, glow=0.6),
                       **L}, 'token front'))
    ims.append(render({'cam': cam((0, 2.4, 5.2), c, 35), 'items': base + T.prop('token', pos=c, rot=(35, 0, 0), glow=0.6),
                       **L}, 'token 3/4 (yaw 35)'))
    ims.append(render({'cam': cam((0, 2.4, 5.2), c, 35), 'items': base + T.prop('token', pos=c, rot=(80, 0, 0), glow=0.6),
                       **L}, 'token edge (yaw 80)'))
    ims.append(render({'cam': cam((0, 2.4, 5.2), c, 35), 'items': base + T.prop('token', pos=c, rot=(180, 0, 0), glow=0.6),
                       **L}, 'token back'))
    ims.append(render({'cam': cam((0, 2.4, 7.5), c, 35), 'items': base + T.prop('token', pos=c, rot=(15, 0, 0), t=1.3,
                                                                          glow=1.0, rays=1.0), **L}, 'token rays+glow'))
    ims.append(render({'cam': cam((0, 2.4, 5.2), c, 35), 'items': base + T.prop('token', pos=c, rot=(20, 0, 0), t=0.4,
                                                                          holo=True, glow=0.8, cone=1.0), **L}, 'holo t0.4'))
    ims.append(render({'cam': cam((0, 2.4, 5.2), c, 35), 'items': base + T.prop('token', pos=c, rot=(50, 0, 0), t=1.0,
                                                                          holo=True, glow=0.8, rays=0.5), **L}, 'holo t1.0 3/4'))
    # small size: ~150 px coin
    ims.append(render({'cam': cam((0, 2.4, 19.0), c, 35), 'items': base + T.prop('token', pos=c, rot=(25, 0, 0), glow=0.7),
                       **L}, 'token small'))
    contact(ims, 'sheet_token')


def sec_chests():
    ims = []
    L = look('day', center=(0, 0, 0))
    cm = cam((2.2, 3.0, 5.2), (0, 0.8, 0), 34)
    for name, kw in (('chest_gold', {}), ('chest_gold', {'open': 1, 'empty': True}),
                     ('chest_gold', {'open': 1, 'empty': False}), ('chest_wood', {}),
                     ('chest_wood', {'open': 1}), ('chest_rusty', {}), ('chest_rusty', {'open': 1}),
                     ('chest_rusty', {'open': 0.0, 'glow': 1.0, 'shake': 0.5})):
        it = ground() + T.prop(name, pos=(0, 0, 0), t=0.37, **kw)
        lk = L if name != 'chest_rusty' else TWI_LOOK()
        ims.append(render({'cam': cm, 'items': it, **lk}, '%s %s' % (name, kw)))
    contact(ims, 'sheet_chests')


def kid(style, pose):
    return A.avatar_items(style, pose)


def sec_pick():
    ims = []
    L = STORM_LOOK((0, 0, 0))
    for st in ('blondie', 'milo'):
        p = T.carry_pose({'pos': (0, 0, 0), 'yaw': 0, 'face': 'deadpan'})
        ims.append(render({'cam': cam((6.0, 4.0, 10.5), (0, 3.2, 0), 38), 'items': ground() + kid(st, p) +
                           T.prop('helmet', m=T.helmet_m(st, p)), **L}, st + ' carry 3/4'))
        ims.append(render({'cam': cam((12.0, 3.6, 1.0), (0, 3.2, 0), 38), 'items': ground() + kid(st, p), **L},
                          st + ' carry side'))
    for st in ('blondie', 'milo'):
        for ph in (0.0, 0.3, 0.42, 0.5, 0.6):
            p = T.swing_pose({'pos': (0, 0, 0), 'yaw': 0, 'face': 'deadpan'}, ph)
            tip = T.swing_tip(st, p)
            it = ground() + kid(st, p) + T.prop('chest_gold', pos=(0, 0, 3.85), glow=0.0)
            it += P.prop('diamond', pos=tip, scale=0.25)
            cmv = cam((12.5, 4.0, 3.5), (0, 3.0, 1.2), 40) if st == 'blondie' else cam((6.5, 4.4, 12.5), (0, 3.0, 1.5), 40)
            ims.append(render({'cam': cmv, 'items': it, **L}, '%s swing %.2f tip y%.2f z%.2f' % (st, ph, tip[1], tip[2])))
    contact(ims, 'sheet_pick', cols=4)


def sec_helmet():
    ims = []
    L = look('day', center=(0, 0, 0))
    for st in ('milo', 'carry1', 'stu6', 'stu10'):
        p = {'pos': (0, 0, 0), 'yaw': 0, 'face': 'bored'}
        it = ground() + kid(st, p) + T.prop('helmet', m=T.helmet_m(st, p), lamp=1.0)
        ims.append(render({'cam': cam((0, 5.0, 6.5), (0, 4.6, 0), 30), 'items': it, **L}, st + ' helmet front'))
        ims.append(render({'cam': cam((6.5, 5.2, 1.5), (0, 4.7, 0), 30), 'items': it, **L}, st + ' helmet side'))
    contact(ims, 'sheet_helmet', cols=4)


PILE = dict(seed=3, center=(0, 0, 0), radius=7.0, n=120, height=6.0)


def sec_pile(times=None):
    ims = []
    pile = T.chest_pile(**PILE)
    top = T.pile_top(**PILE)
    mp_pos, myaw = top['milo']
    mp = {'pos': mp_pos, 'yaw': myaw, 'face': 'dizzy', 'arm_l': (20, 30), 'arm_r': (30, 25)}
    kp_pos, kyaw = top['kevin']
    kp = {'pos': kp_pos, 'yaw': kyaw, 'chew': 0.3, 'rock': 'rock'}
    junk = []
    for i, q in enumerate(top['loot'][:5]):
        junk += P.prop('rock' if i % 2 else 'pebble', pos=q, rot=(i * 40, 0, 0))
    items = ground(col=(140, 190, 110)) + pile + kid('milo', mp) + C.turtle_items(kp) + junk
    L = look('day', center=(0, 3, 0), radius=20)
    ims.append(render({'cam': cam((0, 6.0, 30), (0, 3.4, 0), 36), 'items': items, **L}, 'pile wide', times=times))
    ims.append(render({'cam': cam((-14, 8.0, 22), (0, 3.0, 0), 36), 'items': items, **L}, 'pile 3/4', times=times))
    hc = A.head_center('milo', mp)
    ims.append(render({'cam': cam((hc[0] + 2.0, hc[1] + 0.6, hc[2] + 9.0), (hc[0], hc[1] - 1.0, hc[2]), 38),
                       'items': items, **L}, 'milo waist-deep', times=times))
    kh = C.turtle_head(kp)
    ims.append(render({'cam': cam((kh[0] + 1.6, kh[1] - 0.2, kh[2] + 7.5), (kh[0] + 1.2, kh[1] + 1.2, kh[2] - 2), 40),
                       'items': items, **L}, 'kevin on pile', times=times))
    ims.append(render({'cam': cam((0, 2.0, 18), (0, 4.4, 0), 40), 'items': items, **L}, 'pile low', times=times))
    contact(ims, 'sheet_pile', cols=5)
    return ims


def sec_bandana():
    ims = []
    L = look('day', center=(0, 0, 0))
    poses = [({'pos': (0, 0, 0)}, 'head out'), ({'pos': (0, 0, 0), 'chew': 0.4, 'rock': 'rock'}, 'chewing'),
             ({'pos': (0, 0, 0), 'head_yaw': 35, 'head_pitch': -15}, 'yaw35 pitch-15'),
             ({'pos': (0, 0, 0), 'head': 0.0, 'blink': 0.6}, 'head tucked'),
             ({'pos': (0, 0, 0), 'head_pitch': 25, 'walk': 0.3}, 'pitch25 walk')]
    for p, lab in poses:
        it = ground() + C.turtle_items(p) + T.kevin_bandana(p, t=0.6)
        ims.append(render({'cam': cam((2.4, 2.2, 7.0), (0, 1.0, 1.0), 34), 'items': it, **L}, 'bandana ' + lab))
    p = {'pos': (0, 0, 0), 'chew': 0.1}
    it = ground() + C.turtle_items(p) + T.kevin_bandana(p, t=0.6)
    ims.append(render({'cam': cam((-4, 2.6, -3.0), (0, 1.1, 0.8), 34), 'items': it, **L}, 'bandana back'))
    ims.append(render({'cam': cam((2.0, 3.0, 16.0), (0, 1.0, 0.8), 34), 'items': it, **L}, 'bandana small'))
    contact(ims, 'sheet_bandana', cols=4)


def haul_items(t=0.0, pose=None):
    p = dict(pose or {'pos': (0, 0, 0), 'yaw': 0, 'face': 'smug'})
    items = kid('milo', p) + T.prop('crown_stack', m=T.crown_stack_m('milo', p), n=4, wobble=t) + T.cape_items('milo', p, t)
    return items


def sec_haul():
    ims = []
    L = look('day', center=(0, 0, 0))
    gp = T.carry_pose({'pos': (0, 0, 0), 'yaw': 0, 'face': 'smug'}, side='l', gold=True)
    for lab, cmv in (('front', cam((0, 4.6, 13), (0, 4.0, 0), 38)), ('3/4', cam((8, 5, 10), (0, 4.0, 0), 38)),
                     ('side', cam((12, 4.6, 0), (0, 4.0, 0), 38)), ('back 3/4', cam((-7, 5, -9), (0, 4.0, 0), 38))):
        ims.append(render({'cam': cmv, 'items': ground() + haul_items(0.5, gp), **L}, 'haul ' + lab))
    for k, tt in enumerate((1.0, 1.0 + 1 / 30, 1.0 + 2 / 30)):
        ims.append(render({'cam': cam((0, 5.2, 8), (0, 5.6, 0), 34), 'items': ground() + haul_items(tt, gp), **L},
                          'wobble t%.3f' % tt))
    contact(ims, 'sheet_haul', cols=4)


def sec_beam():
    ims = []
    L = TWI_LOOK((0, 0, 0))
    for tt in (0.05, 0.2, 0.45, 0.7):
        p = {'pos': (0, 0, 0), 'yaw': 0, 'face': 'bored'}
        it = ground(col=(120, 120, 130)) + T.leave_beam((0, 0, 0), tt)
        if tt < 0.2:
            it += kid('carry1', p) + T.prop('helmet', m=T.helmet_m('carry1', p))
        else:
            it += T.prop('helmet', pos=(0.4, 0.0, 0.5), rot=(30, 0, 12))
        it += kid('milo', {'pos': (-3.5, 0, 1.0), 'yaw': 30, 'face': 'stunned'})
        ims.append(render({'cam': cam((0, 4.5, 15), (-1, 3.5, 0), 40), 'items': it, **L}, 'leave_beam t%.2f' % tt))
    contact(ims, 'sheet_beam', cols=4)


def pop_frame(tt, big=False):
    L = TWI_LOOK((0, 0, 0))
    cp = (0, 0, 0)
    cmv = cam((0.6, 2.4, 9.5), (0, 2.6, 0), 42)
    P.set_camera(cmv)
    it = ground(col=(120, 120, 130)) + T.prop('chest_rusty', pos=cp, open=min(1.0, tt / 0.08) if tt >= 0 else 0,
                                              glow=1.0 if tt >= 0 else 0.0, t=tt)
    it += T.token_pop((0, 0.75, 0), tt, cam=cmv)
    rise = 0.0 if tt < 0.15 else min(1.0, (tt - 0.15) / 0.8)
    tokc = (0, 1.0 + 2.2 * T._ease(rise), 0.6 * rise)
    if tt >= 0.1:
        it += T.prop('token', pos=tokc, rot=(tt * 140.0, 0, 0), t=tt, glow=0.7, rays=0.0)
    it += C.turtle_items({'pos': (-2.2, 0, 1.6), 'yaw': 70, 'blink': 0.0})
    return {'cam': cmv, 'items': it, **L}


def sec_pop():
    ims = []
    for tt in (0.05, 0.15, 0.4, 1.0, 1.0 + 1 / 30, 1.0 + 2 / 30):
        ims.append(render(pop_frame(tt), 'token_pop t%.3f' % tt))
    contact(ims, 'sheet_pop', cols=3)


def sec_holo3():
    ims = []
    c = (0, 2.2, 0)
    L = STORM_LOOK(c)
    for k in range(3):
        tt = 2.0 + k / 30
        ims.append(render({'cam': cam((0, 2.4, 5.2), c, 35), 'items': ground() + T.prop('token', pos=c, rot=(tt * 12, 0, 0), t=tt, holo=True, glow=0.8),
                           **L}, 'holo t%.3f' % tt))
    contact(ims, 'sheet_holo3', cols=3)


def sec_final():
    """1080x1920 hero stills (run with --big)."""
    c = (0, 2.4, 0)
    L = STORM_LOOK(c)
    fr = {'cam': cam((0, 2.6, 7.2), c, 35), 'items': ground() + T.prop('token', pos=c, rot=(22, 0, 0), t=1.3, glow=0.9, rays=0.8), **L}
    render(fr, 'FINAL token', 'final_token')
    fr = {'cam': cam((0, 2.6, 7.2), c, 35), 'items': ground() + T.prop('token', pos=c, rot=(18, 0, 0), t=2.2, holo=True, glow=0.8, cone=1.0), **L}
    render(fr, 'FINAL holo', 'final_holo')
    top = T.pile_top(**PILE)
    mp = {'pos': top['milo'][0], 'yaw': 0, 'face': 'dizzy', 'arm_l': (20, 30), 'arm_r': (30, 25)}
    kp = {'pos': top['kevin'][0], 'yaw': 0, 'chew': 0.3, 'rock': 'rock'}
    items = ground(col=(140, 190, 110)) + T.chest_pile(**PILE) + A.avatar_items('milo', mp) + C.turtle_items(kp)
    for i, q in enumerate(top['loot'][:5]):
        items += P.prop('rock' if i % 2 else 'pebble', pos=q, rot=(i * 40, 0, 0))
    fr = {'cam': cam((0, 6.0, 30), (0, 3.6, 0), 36), 'items': items, **look('day', center=(0, 3, 0), radius=20)}
    ts = []
    render(fr, 'FINAL pile', None, ts)
    render(fr, 'FINAL pile', 'final_pile', ts)
    print('pile frame', ts)
    for tt in (0.15, 0.6):
        render(pop_frame(tt), 'FINAL pop t%.2f' % tt, 'final_pop_%03d' % int(tt * 100))


if __name__ == '__main__':
    secs = [a for a in sys.argv[1:] if not a.startswith('--')] or ['token', 'chests', 'pick', 'helmet', 'pile',
                                                                   'bandana', 'haul', 'beam', 'pop', 'holo3']
    for s in secs:
        t0 = time.time()
        globals()['sec_' + s]()
        print(s, 'done %.1fs' % (time.time() - t0))

