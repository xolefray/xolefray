"""PLAY agent look-dev sheets.  python3 tests/play/sheet.py [section ...] [--big] [--guides]
sections: props arcade bears hoop timing final"""
import sys, os, time, math
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, mat_trs, trans, blob_shadow, project
import avatar as A
import props as P
import creatures as C
import cast
import set_town as T
import props_play as PL
from world import look

OUT = os.path.join(ROOT, 'tests', 'play')
BIG = '--big' in sys.argv
GUIDES = '--guides' in sys.argv or True
W, H = (1080, 1920) if BIG else (540, 960)
R = Renderer(W, H)
try:
    FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
except Exception:
    FONT = ImageFont.load_default()
WORKER = 'worker' if 'worker' in cast.STYLES else 'stu5'
TIMES = []


def ground(col=(206, 200, 188), size=200):
    return [{'kind': 'box', 'size': (size, 0.2, size), 'color': col, 'bevel': False, 'm': trans(0, -0.1, 0)}]


def render(fr, label, guides=True, marks=()):
    P.set_camera(fr['cam'])
    t0 = time.time()
    im = R.render(fr)
    dt = time.time() - t0
    TIMES.append((label, len(fr['items']), dt))
    d = ImageDraw.Draw(im)
    s = H / 1920.0
    if guides:
        for y, c in ((480, (255, 60, 60)), (700, (255, 60, 60)), (715, (60, 200, 255)), (1540, (60, 200, 255))):
            d.line([(0, y * s), (W, y * s)], fill=c, width=1)
    for (p, c) in marks:
        q = project(fr['cam'], p, W, H)
        if q[2] > 0:
            d.ellipse((q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4), outline=c, width=2)
    d.rectangle([0, 0, W, 24], fill=(20, 20, 24))
    d.text((6, 2), '%s  [%d it, %.2fs]' % (label, len(fr['items']), dt), fill=(255, 230, 120), font=FONT)
    return im


def contact(ims, name, cols=4):
    w, h = ims[0].size
    sc = 0.5 if w > 540 else 1.0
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


def frame(c, items, center, radius=30):
    return {'cam': c, 'items': items, **look('day', center=center, radius=radius)}


def town():
    return list(T.town_items())


# ------------------------------------------------------------------ sections
def sec_props():
    ims = []
    g = ground()
    for v in range(4):
        it = g + PL.prop('teddy', pos=(0, 0, 0), rot=(20, 0, 0), color=v, arms=('rest', 'up', 'out', 'hug')[v])
        ims.append(render(frame(cam((2.6, 2.6, 7.2), (0, 1.6, 0), 34), it, (0, 0, 0), 10),
                          'teddy %d %s' % (v, ('rest', 'up', 'out', 'hug')[v]), guides=False))
    it = g + PL.prop('teddy', pos=(-1.3, 0, 0), rot=(-15, 0, 0), color=1, lod=1) + \
        PL.prop('teddy', pos=(1.3, 0, 0), rot=(15, 0, 0), color=2, lod=2)
    ims.append(render(frame(cam((0, 3.0, 14.0), (0, 1.5, 0), 34), it, (0, 0, 0), 10), 'teddy lod1 | lod2',
                      guides=False))
    it = g + PL.prop('claw_machine', pos=(0, 0, 0), claw=(-0.5, 0.2, 0.8), prize=1, t=0.3)
    ims.append(render(frame(cam((4.5, 5.0, 10.5), (0, 3.4, 0), 40), it, (0, 0, 0), 12), 'claw_machine'
                      , guides=False))
    it = g + PL.prop('claw_machine', pos=(0, 0, 0), glass=0, claw=(0.4, 0.0, 0.2), t=0.3)
    ims.append(render(frame(cam((-3.5, 4.6, 9.5), (0, 3.0, 0.8), 42), it, (0, 0, 0), 12), 'claw smashed',
                      guides=False))
    it = g + PL.prop('claw_machine', pos=(0, 0, 0), claw=(1.0, 0.6, 0.0), t=0.0)
    ims.append(render(frame(cam((-6.0, 6.0, -6.0), (0, 3.4, 0), 42), it, (0, 0, 0), 12), 'claw back 3/4',
                      guides=False))
    milo = A.avatar_items('milo', {'pos': (3.0, 0, 0.5), 'yaw': -20})
    it = g + PL.prop('hoop', pos=(0, 0, 0)) + milo
    ims.append(render(frame(cam((2.0, 3.0, 17.0), (1.4, 2.6, 0), 38), it, (0, 0, 0), 12), 'hoop + milo',
                      guides=False))
    it = g + PL.prop('hoop', pos=(0, 0, 0), rot=(35, 0, 0))
    ims.append(render(frame(cam((5.0, 4.5, 7.0), (0, 2.4, 0), 38), it, (0, 0, 0), 12), 'hoop 3/4', guides=False))
    it = g + PL.prop('hoop', pos=(0, 0, 0), shatter=1.5)
    ims.append(render(frame(cam((3.0, 3.5, 8.0), (0, 2.6, 0), 38), it, (0, 0, 0), 12), 'hoop shattered',
                      guides=False))
    it = g
    for i, yaw in enumerate((0, 50, 100)):
        it = it + PL.prop('basketball', pos=(-1.1 + 1.1 * i, 0.42, 0), rot=(yaw, 30 * i, 10))
    ims.append(render(frame(cam((0, 1.4, 4.0), (0, 0.45, 0), 32), it, (0, 0, 0), 10), 'basketball x3 spins',
                      guides=False))
    kp = {'pos': (0, 0, 0), 'yaw': 30, 'jaw': 0.75}
    it = g + C.turtle_items(kp) + PL.kevin_ball(kp)
    ims.append(render(frame(cam((3.4, 1.8, 7.5), (0.4, 1.0, 0.6), 36), it, (0, 0, 0), 10), 'kevin_ball',
                      guides=False))
    contact(ims, 'sheet1_props', cols=4)


def arcade_items(t=0.0):
    return PL.prop('arcade', pos=PL.PLAY['arcade'], t=t)


def grandma_at_joystick(t=0.0):
    p = {'pos': PL.PLAY['grandma_kick'], 'yaw': 180, 'arm_r': (42, -6), 'arm_l': (10, 4), 'face': 'stern'}
    return A.avatar_items('grandma', p)


def worker_items(face='shocked', yaw=None):
    return A.avatar_items(WORKER, {'pos': PL.PLAY['worker'], 'yaw': PL.PLAY['yaw']['worker'] if yaw is None else yaw,
                                   'face': face})


def sec_arcade():
    ims = []
    base = town() + arcade_items(0.3)
    cpos = PL.PLAY['claw']
    # claw cam with grandma at the joystick
    it = base + PL.claw_demo(0.4, cpos, 0) + grandma_at_joystick() + worker_items('neutral', 160)
    ims.append(render(frame(PL.CAMS['claw'], it, cpos), 'CAMS claw (demo 0.4)'))
    # kick cam: kick pose
    kp = {'pos': PL.PLAY['grandma_kick'], 'yaw': 180, 'leg_r': (125, 0), 'arm_l': (35, 30), 'arm_r': (35, 30),
          'bend': -12, 'face': 'stern'}
    it = base + PL.prop('claw_machine', pos=cpos, glass=0, shards=False, t=0.1) + PL.kick_glass(cpos, 0, 0.12) + \
        A.avatar_items('grandma', kp)
    ims.append(render(frame(PL.CAMS['kick'], it, cpos), 'CAMS kick (t .12)'))
    # crawl
    it = base + PL.prop('claw_machine', pos=cpos, glass=0, t=0.4, claw=(-1.0, 0.0, 0.2)) + \
        A.avatar_items('grandma', PL.crawl_in(cpos, 0, 0.2))
    ims.append(render(frame(PL.CAMS['crawl'], it, cpos), 'CAMS crawl'))
    # wide establishing (for reference)
    it = base + PL.prop('claw_machine', pos=cpos, t=0.0) + grandma_at_joystick()
    ims.append(render(frame(cam((-24.0, 9.0, -34.0), (-30.0, 4.0, -55.0), 50), it, cpos, 40), 'arcade wide (ref)'))
    for tl in (-0.3, 0.5, 1.02, 1.6):
        it = base + PL.claw_demo(tl, cpos, 0) + grandma_at_joystick()
        ims.append(render(frame(PL.CAMS['claw'], it, cpos), 'claw_demo %.2f' % tl))
    for tk in (0.04, 0.22, 0.6):
        it = base + PL.prop('claw_machine', pos=cpos, glass=0, shards=False, t=tk) + PL.kick_glass(cpos, 0, tk) + \
            A.avatar_items('grandma', kp)
        ims.append(render(frame(PL.CAMS['kick'], it, cpos), 'kick_glass %.2f' % tk))
    contact(ims, 'sheet2_arcade', cols=4)


def bears_frame(t, ox=0.0):
    p0 = PL.PLAY['walk_from']
    pos = (p0[0] + ox, p0[1], p0[2])
    w = A.walk({'pos': pos, 'yaw': 90, 'face': 'stern'}, t)
    bc = PL.bear_carry('grandma', w, t)
    c = dict(PL.CAMS['bears'])
    c['pos'] = (c['pos'][0] + ox, c['pos'][1], c['pos'][2])
    c['target'] = (c['target'][0] + ox, c['target'][1], c['target'][2])
    it = town() + arcade_items(t) + PL.prop('claw_machine', pos=PL.PLAY['claw'], glass=0, t=t) + \
        worker_items('shocked', 70) + bc['items']
    hc = A.head_center('grandma', bc['pose'])
    return frame(c, it, pos, 40), hc


def sec_bears():
    ims = []
    for i, (t, ox) in enumerate(((0.0, 0.0), (0.45, 2.0), (0.9, 4.0))):
        fr, hc = bears_frame(t, ox)
        ims.append(render(fr, 'bears t=%.2f x+%.0f' % (t, ox), marks=[(hc, (255, 0, 255))]))
    contact(ims, 'sheet3_bears', cols=3)


def hoop_base(t=0.0):
    return town() + PL.prop('hoop', pos=PL.PLAY['hoop'], sway=t)


def milo_with_ball(pos, yaw, face='determined'):
    p = {'pos': pos, 'yaw': yaw, 'face': face, 'arm_l': (28, -18)}
    Hm = A.hand_matrix('milo', p, 'l')
    bc = Hm[:3, 3] + Hm[:3, 0] * 0.55 + Hm[:3, 2] * 0.1
    return A.avatar_items('milo', p) + PL.ball_items(trans(*bc))


def sec_hoop():
    ims = []
    hp = PL.PLAY['hoop']
    it = hoop_base() + milo_with_ball(PL.PLAY['milo_side'], PL.PLAY['yaw']['milo_side'])
    ims.append(render(frame(PL.CAMS['hoop_wide'], it, hp), 'hoop_wide'))
    for i, (t, k) in enumerate(((0.0, 0.0), (0.2, 0.0), (0.45, 0.4), (0.6, 0.9))):
        it = hoop_base(t) + PL.ball_on_rim(hp, 0, t, k)
        ims.append(render(frame(PL.CAMS['rim'], it, hp), 'rim t%.2f k%.1f' % (t, k)))
    flat = A.plank({'pos': PL.PLAY['milo_flat'], 'yaw': PL.PLAY['yaw']['milo_flat'], 'face': 'deadpan'}, pitch=90)
    flat_items = A.avatar_items('milo', flat)
    for k in (0.0, 0.3, 0.52, 0.83, 1.0):
        p, pitch = PL.flop_path(PL.PLAY['kevin_from'], PL.PLAY['yaw']['kevin_from'], k)
        kp = {'pos': p, 'yaw': PL.PLAY['yaw']['kevin_from'], 'pitch': pitch, 'jaw': 0.75}
        it = hoop_base() + flat_items + C.turtle_items(kp) + PL.kevin_ball(kp)
        ims.append(render(frame(PL.CAMS['flop'], it, hp), 'flop k%.2f' % k))
    land, _ = PL.flop_path(PL.PLAY['kevin_from'], 180, 1.0)
    kp = {'pos': land, 'yaw': 180, 'jaw': 0.2, 'blink': 0.0}
    for t in (0.06, 0.3, 1.8):
        it = town() + PL.prop('hoop', pos=hp, shatter=t) + PL.backboard_shatter(hp, 0, t) + flat_items + \
            C.turtle_items(kp)
        ims.append(render(frame(PL.CAMS['shatter'], it, hp), 'shatter %.2f' % t))
    it = hoop_base() + flat_items + PL.prop('basketball', pos=(6.0, 0.42, 0.4))
    ims.append(render(frame(PL.CAMS['flat'], it, hp), 'flat'))
    contact(ims, 'sheet4_hoop', cols=5)


def sec_final():
    fr, _ = bears_frame(0.3, 1.0)
    im = render(fr, 'bears 1080 final', guides=True)
    im.save(os.path.join(OUT, 'final_bears_%d.png' % H))
    print('saved final')


def sec_timing():
    for l, n, dt in TIMES:
        print('%-28s %5d items %.3fs' % (l, n, dt))


SECTIONS = {'props': sec_props, 'arcade': sec_arcade, 'bears': sec_bears, 'hoop': sec_hoop, 'final': sec_final}

if __name__ == '__main__':
    names = [a for a in sys.argv[1:] if not a.startswith('--')] or ['props', 'arcade', 'bears', 'hoop']
    for n in names:
        if n in SECTIONS:
            SECTIONS[n]()
    sec_timing()
