"""Hair-film cast sheet -> tests/cast/hair_sheet.png   python3 tests/cast/hair_sheet.py [lineup] [faces] [poses]"""
import math, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); HERE = ROOT + '/tests/cast'
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans, project, rot_x, rot_y, rot_z, scale_m
import toon as T
from world import look
ARGS = sys.argv[1:] or ['lineup', 'faces', 'poses']
NEW = [('milo_pj', 'milo_pj', {}), ('milo_biz', 'milo_biz', {}), ('landlord', 'landlord', {}),
       ('mechanic', 'mechanic', {}), ('neighbor', 'neighbor', {}), ('inspector', 'inspector', {})]
PJ, BZ, LL, IN = 'milo_pj', 'milo_biz', 'landlord', 'inspector'
METAL, WOOD = (170, 176, 186), (150, 104, 60)


def font(n):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)


def ground(c=(240, 236, 226)):
    return {'kind': 'box', 'size': (300.0, 0.3, 300.0), 'color': c, 'bevel': False, 'cast': False, 'm': trans(0, -0.15, 0)}


def box(m, size, col, **kw):
    d = {'kind': 'box', 'size': size, 'color': col, 'bevel': False, 'm': m}
    d.update(kw)
    return d


def fr(items, cam, c=(0, 2, 0), r=12, lk='day', gr=True):
    return {'cam': cam, 'items': ([ground()] if gr else []) + list(items), **look(lk, center=c, radius=r)}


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


def hammer(M):
    L = T.HAMMER_L
    return [box(M @ trans(0, L / 2 - 0.1, 0), (0.08, L + 0.1, 0.08), (150, 100, 60)),
            box(M @ trans(0, L, 0.05), (0.14, 0.14, 0.42), (60, 64, 72)),
            box(M @ trans(0, L + 0.02, -0.25) @ rot_x(30), (0.12, 0.08, 0.22), (60, 64, 72))]


def tool(M, L, head, col, hc):
    return [box(M @ trans(0, L / 2 - 0.05, 0), (0.06, L, 0.06), col), box(M @ trans(0, L, 0), head, hc)]


if 'lineup' in ARGS:
    W, H = 2000, 760
    R = Renderer(W, H)
    xs = [(i - (len(NEW) - 1) / 2) * 2.6 for i in range(len(NEW))]
    cam = {'pos': (0, 4.0, 40), 'target': (0, 3.6, 0), 'fov': 12.5}
    rows = []
    for yaw in (0, 35, 90):
        items = []
        for (lab, st, p), x in zip(NEW, xs):
            items += T.avatar_items(st, dict(p, pos=(x, 0, 0), yaw=yaw))
        im = R.render(fr(items, cam, (0, 2, 0), 22))
        d = ImageDraw.Draw(im)
        for (lab, st, p), x in zip(NEW, xs):
            d.text((project(cam, (x, -0.3, 0), W, H)[0], H - 22), lab, font=font(20), fill=(20, 20, 30), anchor='mm')
        rows.append(im)
    out = Image.new('RGB', (W, 3 * H + 50), (30, 30, 36))
    ImageDraw.Draw(out).text((12, 25), 'HAIR STYLES (front / 3-4 / side)', font=font(30), fill=(255, 255, 255), anchor='lm')
    for i, im in enumerate(rows):
        out.paste(im, (0, 50 + i * H))
    out.save(HERE + '/hair_tmp_lineup.png')

if 'faces' in ARGS:
    TW, TH = 400, 460
    R = Renderer(TW, TH)
    tiles = []
    F = [('cowlick 0', PJ, {'cowlick': 0}, 12, 0.0),
         ('cowlick .5 (overshoot)', PJ, {'cowlick': 0.5}, 12, 0.35),
         ('cowlick 1', PJ, {}, 12, 0.4),
         ('cowlick 3/4', PJ, {}, 40, 0.4),
         ('cowlick side', BZ, {}, 90, 0.4),
         ('gleam_t .55', PJ, {'gleam_t': 0.55}, 20, 0.4),
         ('blank', BZ, {'face': 'blank'}, 12, 0.4),
         ('smug_u', BZ, {'face': 'smug_u'}, 12, 0.4),
         ('shock_o', BZ, {'face': 'shock_o'}, 12, 0.4),
         ('squint (squint_grit)', BZ, {'face': 'squint'}, 12, 0.4),
         ('proud', BZ, {'face': 'proud', 'head_pitch': -8}, 12, 0.4),
         ('sticker', BZ, {'sticker': True}, 12, 0.4),
         ('sticker 3/4', BZ, {'sticker': True}, 40, 0.4),
         ('neighbor panic', 'neighbor', {'face': 'panic', 'sweat': 1, 'sweat_t': 0.3}, 12, 0.0),
         ('landlord smug', LL, {}, 25, 0.0),
         ('cowlick_bend 12', BZ, {'cowlick_bend': 12}, 70, 0.4),
         ('head_pitch 30', BZ, {'head_pitch': 30}, 60, 0.3),
         ('inspector', IN, {}, 20, 0.15)]
    for lab, st, p, yw, up in F:
        hc = T.head_center(st, p)
        it = T.avatar_items(st, p)
        hs = T.head_size(st, p)
        c = np.array(hc) + [0, up, 0]
        tiles.append((lab, R.render(fr(it, orbit(c, (2.6 + 3.6 * up) * hs / 1.1, yw, 0.05, 30), hc, 4))))
    grid(tiles, 9, TW, TH, title='FACES / COWLICK (hair)').save(HERE + '/hair_tmp_faces.png')

if 'poses' in ARGS:
    TW, TH = 400, 600
    R = Renderer(TW, TH)
    tiles = []

    def tile(name, items, cam, c=(0, 2, 0)):
        tiles.append((name, R.render(fr(items, cam, c, 10))))
    bed = [box(trans(0, 0.75, -1.0), (3.0, 1.5, 6.0), (90, 110, 170))]
    for k in (0.0, 1.0):
        p = T.sit_up_bed({'pos': (0, 0, 0)}, k, 1.5)
        tile('sit_up_bed k%g' % k, T.avatar_items(PJ, p) + bed, orbit((0, 3.6, -0.5), 13, 70, 1.0, 34))
    p = T.comb_up({}, 0.6)
    C = T.comb_frame(PJ, p)
    tile('comb_up k.6 + comb', T.avatar_items(PJ, p) + [box(C @ trans(0, 0, 0.08), (0.5, 0.06, 0.12), (40, 110, 230))],
         orbit((0, 4.6, 0), 9, 50, 0.4, 34))
    for k in (0.0, 1.0):
        p = T.self_hammer({}, k)
        tile('self_hammer k%g' % k, T.avatar_items(PJ, p) + hammer(T.hammer_frame(PJ, p)), orbit((0, 4.4, 0), 11, 75, 0.4, 34))
    for k in (0.0, 1.0):
        p = T.lift_crouch({}, k)
        tp = T.cowlick_tip(BZ, p)
        tile('lift_crouch k%g + bumper' % k, T.avatar_items(BZ, p) + [box(trans(0, tp[1] + 0.25, tp[2] + 0.3), (3.0, 0.5, 1.4), (196, 200, 208))],
             orbit((0, 3.4, 0.6), 14, 70, 0.6, 34))
    for k in (0.0, 1.0):
        p = T.pry_lever({}, k)
        tile('pry_lever k%g' % k, T.avatar_items(BZ, p), orbit((0, 3.6, 0.4), 13, 75, 0.4, 34))
    p = T.march_stairs({'pos': (0, 0, 0)}, 0.95)
    steps = [box(trans(0, (i + 0.5) * 0.62 / 2 * 0 + i * 0.62 - 0.31 + 0.31, i * 1.0 + 0.5) @ trans(0, -0.31, 0), (2.4, 0.62, 1.0), (200, 190, 170)) for i in range(1, 7)]
    steps = [box(trans(0, i * 0.62 / 2, i * 1.0 + 0.5), (2.4, i * 0.62, 1.0), (200, 190, 170)) for i in range(1, 8)]
    tp = T.cowlick_tip(BZ, p)
    fridge = [box(trans(tp[0], tp[1] + 1.1, tp[2]) @ rot_y(25), (1.2, 2.2, 1.1), (248, 248, 250))]
    tile('march_stairs + fridge', T.avatar_items(BZ, p) + steps + fridge, orbit((0, 5.0, 2.0), 19, 125, 1.5, 34))
    p = T.brace_up({'concrete_feet': True})
    tp = T.cowlick_tip(BZ, p)
    tile('brace_up + concrete_feet', T.avatar_items(BZ, p) + [box(trans(0, tp[1] + 0.15, 0), (3.0, 0.3, 3.0), (230, 220, 200)),
         box(trans(0, tp[1] - 0.1, tp[2]), (3.0, 0.5, 0.5), (150, 100, 60))], orbit((0, 3.9, 0), 13, 30, 0.2, 34))
    p0 = T.brace_up({'concrete_feet': True})
    ty = T.cowlick_tip(BZ, p0)[1]
    p = T.yank_down({'concrete_feet': True}, 1.0, tip_y=ty)
    bolts = []
    for i in range(4):
        Cf = T.cowlick_frame(BZ, p, 0.55 + 0.12 * i)
        bolts += [box(Cf @ rot_z(90), (0.08, 0.7, 0.08), METAL), box(Cf @ trans(0.36, 0, 0), (0.06, 0.18, 0.18), METAL)]
    tile('yank_down tip pinned + bolts', T.avatar_items(BZ, p) + bolts + [box(trans(0, ty + 0.15, 0), (3.0, 0.3, 3.0), (230, 220, 200))],
         orbit((0, 3.9, 0), 13, 30, 0.2, 34))
    p = T.toilet_sit({'pos': (0, 0, 0)})
    Pf = T.phone2_frame('neighbor', p)
    tile('toilet_sit (neighbor)', T.avatar_items('neighbor', p) + [box(Pf, (0.4, 0.75, 0.05), (30, 30, 34)),
         box(trans(0, 0.65, 0.1), (1.2, 1.3, 1.5), (250, 250, 250)), box(trans(0, 2.4, -0.7), (1.3, 1.6, 0.5), (250, 250, 250))],
         orbit((0, 3.0, 0), 11, 25, 0.6, 34))
    p = T.mallet_tap({}, 1.0)
    tile('mallet_tap + clipboard', T.avatar_items(IN, p) + tool(T.mallet_frame(IN, p), T.MALLET_L, (0.24, 0.12, 0.12), WOOD, (180, 120, 70)),
         orbit((0, 3.8, 0), 12, 50, 0.4, 34))
    p = T.slap_sticker({}, 1.0)
    tile('slap_sticker', T.avatar_items(IN, p), orbit((0, 3.8, 0), 12, 60, 0.4, 34))
    p = T.wave_bill({}, 0.1)
    Bf = T.bill_frame(LL, p)
    tile('wave_bill + $', T.avatar_items(LL, p) + [box(Bf @ trans(0, 0.18, 0.05), (0.62, 0.28, 0.02), (120, 200, 110))],
         orbit((0, 3.8, 0), 12, 25, 0.4, 34))
    p = T.drill_up({}, 1.0)
    Df = T.drill_frame(LL, p)
    tile('drill_up + drill', T.avatar_items(LL, p) + [box(Df @ trans(0, 0.3, 0.05), (0.2, 0.55, 0.32), (250, 200, 30)),
         box(Df @ trans(0, 0.75, 0), (0.05, 0.4, 0.05), METAL)], orbit((0, 4.6, 0), 14, 40, 0.4, 34))
    q = {'pos': (0, 0, 2.2), 'yaw': 180}
    tgt = T.pocket_world(BZ, q)
    p = T.pocket_slide({'pos': (0.6, 0, 0)}, 0.8, target=tgt)
    Nf = T.notice_frame(LL, p)
    tile('pocket_slide -> biz pocket', T.avatar_items(LL, p) + T.avatar_items(BZ, q) +
         [box(Nf @ trans(0, -0.05, 0.05), (0.2, 0.36, 0.01), (220, 40, 40))], orbit((0.3, 3.6, 1.1), 13, 100, 0.5, 34))
    p = T.walk_out({}, 0.2)
    tile('walk_out', T.avatar_items(LL, p), orbit((0, 3.0, 0), 13, 70, 0.4, 34))
    p = T.mechanic_crouch({}, 0.2)
    Wf = T.wrench_frame('mechanic', p)
    hub = Wf[:3, 3] + Wf[:3, 1] * 0.55
    wheel = [{'kind': 'cyl', 'radius': 1.0, 'height': 0.6, 'segments': 10, 'color': (30, 30, 34), 'm': trans(hub[0], hub[1], hub[2] + 0.35) @ rot_x(90)}]
    tile('mechanic_crouch + wrench', T.avatar_items('mechanic', p) + tool(Wf, 0.55, (0.14, 0.14, 0.1), METAL, METAL) + wheel,
         orbit((0, 2.0, 0.5), 11, 60, 0.8, 34))
    grid(tiles, 7, TW, TH, title='POSES (hair)').save(HERE + '/hair_tmp_poses.png')

if all(os.path.exists(HERE + '/hair_tmp_%s.png' % k) for k in ('lineup', 'faces', 'poses')):
    ims = [Image.open(HERE + '/hair_tmp_%s.png' % k) for k in ('lineup', 'faces', 'poses')]
    W = max(i.width for i in ims)
    out = Image.new('RGB', (W, sum(i.height for i in ims)), (30, 30, 36))
    y = 0
    for i in ims:
        out.paste(i, ((W - i.width) // 2, y)); y += i.height
    out.save(HERE + '/hair_sheet.png')
