"""props_hr contact sheet -> tests/props/hair_props.png
python3 tests/props/hair_props_sheet.py [only-substring ...]   (with substrings -> hair_scratch.png)
The cowlick here is a STAND-IN spike (the rig draws the real one); props take a cowlick frame."""
import math, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); HERE = ROOT + '/tests/props'
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans, rot_x, rot_y, rot_z, scale_m
try:
    import toon as T
    T.avatar_items('milo', {})
except Exception as e:                  # live toon.py mid-edit (cowlick work): fall back to the saved HEAD copy
    print('live toon.py failed (%r): using tests/props/_toon_head/toon.py' % e)
    sys.modules.pop('toon', None)
    sys.path.insert(0, HERE + '/_toon_head')
    import toon as T
import props_hr as HR
import props_leg as PL
from world import look
ONLY = sys.argv[1:]
TW, TH = 540, 960
ST = 'milo'


def font(n):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)


def ground(c=(232, 226, 214)):
    return {'kind': 'box', 'size': (300.0, 0.3, 300.0), 'color': c, 'bevel': False, 'cast': False, 'm': trans(0, -0.15, 0)}


R = Renderer(TW, TH)
tiles = []
ROOM = look('room')


def tile(name, items, cam, c=(0, 1, 0), r=10, lk='day', floor=None):
    if ONLY and not any(o in name for o in ONLY):
        return
    t0 = time.time()
    base = floor if floor is not None else [ground()]
    frame = {'cam': cam, 'items': base + list(items), **(lk if isinstance(lk, dict) else look(lk, center=c, radius=r))}
    im = R.render(frame)
    print(f'{name}: {len(frame["items"])} items {time.time() - t0:.2f}s')
    tiles.append((name, im))


def sheet(path, cols=5):
    lab = 34
    rows = math.ceil(len(tiles) / cols)
    sh = Image.new('RGB', (cols * TW, rows * (TH + lab)), (30, 30, 36))
    d = ImageDraw.Draw(sh)
    for i, (n, im) in enumerate(tiles):
        rr, cc = divmod(i, cols)
        d.text((cc * TW + 8, rr * (TH + lab) + lab / 2), n, font=font(20), fill=(255, 226, 120), anchor='lm')
        sh.paste(im, (cc * TW, rr * (TH + lab) + lab))
    sh.save(path); print(path)


SPIKE_H = 2.4


def cowlick_frame(pose):
    hc = T.head_center(ST, pose)
    return trans(hc[0], hc[1] + 0.35, hc[2] + 0.12) @ rot_x(-6)


def spike(C, h=SPIKE_H, shake=0.0):
    """Stand-in faceted steel-sheened spike (rig owns the real cowlick)."""
    g = T._loft(('hr_standin', h), [(0.0, 0.3, 0.22), (h * 0.5, 0.17, 0.13), (h, 0.02, 0.02)], shape=('ngon', 5))
    return [T._mesh(g, C @ rot_z(shake), (126, 84, 52), emit=0.1)]


def milo(pose, cow=True, h=SPIKE_H, shake=0.0):
    it = T.avatar_items(ST, pose)
    return it + (spike(cowlick_frame(pose), h, shake) if cow else [])


def reach(pose, side, target):
    try:
        return T.reach(pose, side, target, style=ST)
    except Exception as e:
        print('reach failed', e)
        return pose


P0 = {'face': 'neutral'}
HC = T.head_center(ST, P0)
CLOSE = {'pos': (1.2, HC[1] + 0.8, 7.5), 'target': (0, HC[1] + 0.9, 0), 'fov': 38}

# --- S01 comb
p = reach({'face': 'neutral'}, 'r', (0.25, HC[1] + 0.9, 0.85))
F = T.hand_upright(ST, p, 'r')
it = milo(p) + HR.comb(F) + HR.comb(pos=(-1.2, HC[1] - 1.2, 1.2), rot=(80, 20, 0), scale=1.2)
tile('comb(hand_upright) + loose', it, CLOSE, lk=ROOM)
o = (0.0, HC[1] + 1.4, 0.6)
for t in (-1.0, 0.07, 0.3):
    tile(f'comb_snap t={t}', milo(P0) + HR.comb_snap(t, o, floor=0.0), CLOSE, lk=ROOM)
# --- hammer shatter
ph = reach({'face': 'neutral'}, 'r', (0.6, HC[1] + 0.6, 0.9))
Fh = T.hand_upright(ST, ph, 'r') @ rot_z(35)
for t in (-1.0, 0.05, 0.3):
    tile(f'hammer_shatter t={t}', milo(ph) + HR.hammer_shatter(t, Fh, floor=0.0, origin=(0.1, HC[1] + 1.6, 0.4)),
         CLOSE, lk=ROOM)
# --- gleam on spike
C0 = cowlick_frame(P0)
for t in (0.08, 0.22, 0.42):
    it = milo(P0) + HR.gleam_fx(t, T._pt(C0, 0, 0.2, 0.25), T._pt(C0, 0, SPIKE_H, 0.05), cam=CLOSE['pos'])
    tile(f'gleam_fx t={t}', it, CLOSE, lk=look('night', center=(0, 4, 0), radius=8), floor=[ground((60, 60, 80))])
# --- S02 sign
tile('hair_sign (stake)', HR.hair_sign((0, 0, 0), (0, -15, 0)) + milo({'pos': (2.2, 0, -0.5), 'face': 'neutral'}),
     {'pos': (1.5, 4.0, 9.5), 'target': (0.8, 3.4, 0), 'fov': 40})
# --- sedan
CS = {'pos': (10, 7, -24), 'target': (0.5, 2.6, 0), 'fov': 40}
for lift, wo in ((0.0, False), (1.4, False), (2.6, True)):
    it = HR.sedan(lift=lift, wheel_off=wo)
    if wo:
        it += HR.wheel_prop((5.5, 1.0, -5.0), (0, 15, 0)) + HR.wheel_prop((1.5, 0.24, -5.5), (90, 0, 0), spare=True)
    lp = HR.sedan_lift_point(lift=lift)
    it += [{'kind': 'sphere', 'radius': 0.12, 'color': (255, 0, 0), 'm': trans(*lp)}]
    tile(f'sedan lift={lift} wheel_off={wo} (+lift pt)', it, CS)
pw = reach({'face': 'neutral'}, 'r', (0.4, 2.6, 1.1))
it = T.avatar_items('milo', pw) + HR.impact_wrench(T.hand_upright(ST, pw, 'r'), t=0.1, rev=1.0) + \
    HR.impact_wrench(pos=(-1.3, 0.3, 1.0), rot=(0, 60, 90), scale=1.3)
tile('impact_wrench in hand (rev) + loose', it, {'pos': (6.5, 3.6, 3.0), 'target': (0, 2.2, 0.5), 'fov': 40})
# --- ATM + cash
CA = {'pos': (5.5, 4.2, 10), 'target': (0, 2.7, 0.5), 'fov': 42}
for k, t in ((0.0, -1), (0.2, -1), (0.6, 0.25), (1.0, 0.8)):
    sp = HR.atm_seam_point()
    it = HR.atm_machine(k) + [{'kind': 'sphere', 'radius': 0.1, 'color': (255, 0, 0), 'm': trans(*sp)}] + \
        HR.cash_fountain(t, (0, 2.8, 0.7), floor=0.0)
    tile(f'atm_machine k={k} + cash_fountain t={t}', it, CA)
# --- fridge on spike
CF = {'pos': (3, 7, 19), 'target': (0, 6.4, 0), 'fov': 46}
for sp_ in (0, 35, 70):
    tip = T._pt(C0, 0, SPIKE_H, 0)
    it = milo(P0) + HR.fridge(t=sp_ / 60, spin=sp_, pos=tip)
    tile(f'fridge spin={sp_} balanced on spike tip', it, CF, lk=ROOM)
tile('fridge balance=False (floor)', HR.fridge(balance=False, spin=-25), {'pos': (3, 4, 10), 'target': (0, 2.5, 0), 'fov': 42}, lk=ROOM)
# --- ceiling sag
CEIL = 9.0
ceil = [{'kind': 'box', 'size': (30, 0.2, 30), 'color': (244, 240, 230), 'bevel': False, 'm': trans(0, CEIL + 0.1, 0)}, ground(),
        {'kind': 'box', 'size': (30, 12, 0.2), 'color': (150, 190, 170), 'bevel': False, 'm': trans(0, 5, -6)}]
CC = {'pos': (0, 4.5, 13), 'target': (0, 6.8, 0), 'fov': 46}
for k, t in ((0.3, 0.0), (0.7, 0.2), (1.0, 0.45)):
    tile(f'ceiling_sag k={k} t={t}', HR.ceiling_sag(k, t, (0, CEIL, 0), size=4.5, fall=CEIL - 0.2), CC, lk=ROOM, floor=ceil)
# --- drywall burst + toilet
for t in (0.05, 0.3, 1.0):
    it = HR.drywall_burst(t, (0, CEIL, 0), floor=0.0)
    fall = min(1.0, t / 0.35)
    it += HR.toilet((0, CEIL - 1.2 - (CEIL - 1.3) * fall * fall, 0), 20)
    tile(f'drywall_burst t={t} + toilet dropping', it, CC, lk=ROOM, floor=ceil)
ps = {'face': 'shocked'}
try:
    ps = T.sit({'pos': (0, 0, 0.25), 'face': 'shocked'}, seat_y=HR.TOILET_SEAT)
except Exception as e:
    print('sit failed', e)
it = HR.toilet((0, 0, 0), 0, flush_t=0.3) + T.avatar_items('milo', ps) + HR.toilet((3.2, 0, -0.5), -30, lid=0.0)
ph2 = PL.smartphone(pos=(0.6, 3.0, 1.4), rot=(-20, 0, 0), scale=1.0, content='feed')
tile('toilet flush_t=.3 + sitter + lid down + phone reuse', it + ph2, {'pos': (3, 5, 10), 'target': (1, 2.2, 0), 'fov': 40}, lk=ROOM)
# --- $20 bill
pb = reach({'face': 'neutral'}, 'r', (0.3, 4.2, 1.0))
Fb = T.hand_upright(ST, pb, 'r')
it = T.avatar_items(ST, pb) + HR.bill_20(Fb, crumple=0.3, t=0.1, wave=1.0)
it += HR.bill_20(pos=(-1.3, 3.0, 1.0), crumple=0.0) + HR.bill_20(pos=(-1.3, 2.0, 1.0), crumple=1.0)
tile('bill_20 in hand (wave) / flat / crumple=1', it, {'pos': (-0.3, 3.6, 7.5), 'target': (-0.5, 3.2, 0), 'fov': 40})
# --- concrete
CQ = {'pos': (4, 3.5, 9), 'target': (0, 1.6, 0), 'fov': 44}
for k, kp, t in ((0.25, 1.0, 0.1), (0.6, 1.0, 0.3), (1.0, 0.0, 0.6)):
    it = HR.concrete_chute(t, (-5, 6.5, -3), (0, 0.4, 0.2), k=kp) + HR.concrete_block(k, (0, 0, 0.2)) + milo(P0, cow=False)
    tile(f'concrete_chute pour={kp} + concrete_block k={k}', it, CQ)
# --- drill + bolts
pd = reach({'face': 'neutral'}, 'r', (0.4, 2.8, 1.2))
it = T.avatar_items(ST, pd) + HR.power_drill(T.hand_upright(ST, pd, 'r'), t=0.1, rev=1.0) + \
    HR.power_drill(pos=(-1.4, 0.45, 1.0), rot=(0, 70, 90), scale=1.2)
tile('power_drill in hand (rev) + loose', it, {'pos': (7.5, 3.6, 4.5), 'target': (0, 2.2, 1.4), 'fov': 40})
top = T._pt(C0, 0, SPIKE_H, 0)
beam = [{'kind': 'box', 'size': (12, 1.6, 1.6), 'color': (170, 110, 60), 'bevel': True, 'm': trans(0, top[1] - 0.6, top[2] - 1.0)},
        {'kind': 'box', 'size': (30, 0.2, 30), 'color': (244, 240, 230), 'bevel': False, 'm': trans(0, top[1] + 0.3, 0)}, ground()]
CB = {'pos': (2.5, top[1] - 0.8, 6.5), 'target': (0, top[1] - 1.3, 0), 'fov': 42}
for ks in ((1.0, 0.45, None, None), (1.5, 1.1, 1.0, 0.3), (1.5, 1.5, 1.5, 1.08)):
    tile(f'bolts k={ks}', milo(P0) + HR.bolts(ks, C0, h=SPIKE_H), CB, lk=ROOM, floor=beam)
# --- mallet + ring
pm = reach({'face': 'neutral', 'pos': (1.6, 0, 0.6), 'yaw': -60}, 'r', (0.5, HC[1] + 1.4, 0.6))
Fm = T.hand_upright(ST, pm, 'r')
for t in (0.03, 0.18, 0.4):
    it = milo(P0, shake=HR.ring_shake(t)) + T.avatar_items('milo', pm) + HR.mallet(Fm) + \
        HR.ring_waves(t, T._pt(C0, 0, SPIKE_H * 0.6, 0.1), size=1.0)
    tile(f'mallet + ring_waves t={t} (ring_shake)', it, CLOSE, lk=ROOM)
# --- sticker / clipboard / notice
it = HR.approved_sticker(pos=(-0.6, 2.7, 0), rot=(0, 10, -6), scale=1.2) + HR.clipboard(pos=(0.85, 2.3, 0), rot=(0, -10, 0), t_click=0.06) + \
    HR.mallet(pos=(0, 1.2, 0.5), rot=(0, 0, -70), scale=1.5)
tile('approved_sticker + clipboard(click) + mallet', it, {'pos': (0, 2.4, 7.5), 'target': (0, 2.1, 0), 'fov': 36}, lk=ROOM)
pp = {'face': 'neutral'}
chest = T.head_center(ST, pp)
pocket = (chest[0] + 0.32, chest[1] - 1.35, chest[2] + 0.33)
CN = {'pos': (0.6, chest[1] - 0.6, 4.5), 'target': (0.1, chest[1] - 0.8, 0), 'fov': 40}
for k in (0.0, 0.6, 1.0):
    tile(f'rent_notice k_slide={k} (pocket pt)', milo(pp) + HR.rent_notice(k, pocket, pocket_color=(66, 150, 240)), CN, lk=ROOM)
# --- building dust burst
bld = [{'kind': 'box', 'size': (12, 20, 8), 'color': (200, 120, 90), 'bevel': True}]
for t in (0.1, 0.4, 0.9):
    dx = 0.3 * min(1.0, t / 0.08)
    b = [dict(bld[0], m=trans(dx, 10, -4))]
    for j in range(6):
        for i in range(4):
            b.append({'kind': 'box', 'size': (1.6, 1.8, 0.2), 'color': (120, 180, 230), 'bevel': False,
                      'm': trans(dx - 4.5 + 3 * i, 2.5 + 3 * j, 0.05)})
    tile(f'dust_burst t={t} (building jerk)', b + HR.dust_burst(t, (0, 0, 0.8), width=12),
         {'pos': (6, 8, 34), 'target': (0, 8, 0), 'fov': 46}, r=25)
sheet(HERE + '/hair_props.png' if not ONLY else HERE + '/hair_scratch.png')
