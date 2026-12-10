"""props_hx contact sheet -> tests/props/heist_props.png
python3 tests/props/heist_props_sheet.py [only-substring ...]   (with substrings -> heist_scratch.png)"""
import math, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); HERE = ROOT + '/tests/props'
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw, ImageFont
from engine import Renderer, trans, rot_x, rot_y, rot_z
import toon as T
import props_hx as H
import overlay
from world import look
ONLY = sys.argv[1:]
TW, TH = 540, 960
try:
    T.avatar_items('milo_robber', {})
    ROB, JAIL = 'milo_robber', 'milo_jail'
except Exception:
    ROB, JAIL = 'milo', 'milo'


def font(n):
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)


def ground(c=(232, 226, 214)):
    return {'kind': 'box', 'size': (300.0, 0.3, 300.0), 'color': c, 'bevel': False, 'cast': False, 'm': trans(0, -0.15, 0)}


R = Renderer(TW, TH)
tiles = []
ASPH = (70, 72, 80)


def tile(name, items, cam, c=(0, 1, 0), r=10, lk='day', floor=None, ov=None):
    if ONLY and not any(o in name for o in ONLY):
        return
    t0 = time.time()
    base = floor if floor is not None else [ground()]
    frame = {'cam': cam, 'items': base + list(items), **(lk if isinstance(lk, dict) else look(lk, center=c, radius=r))}
    im = R.render(frame)
    dt = time.time() - t0
    if ov:
        im = overlay.draw_overlays(im, ov)
    print(f'{name}: {len(frame["items"])} items {dt:.2f}s')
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


NIGHT = look('night', center=(0, 1, 0), radius=12)
ROOM = look('room')
# --- S01 controller
tile('game_controller glow', H.game_controller((0, 0.6, 0), (20, 20, 0), t=0.3),
     {'pos': (0, 2.2, 2.6), 'target': (0, 0.5, 0), 'fov': 36}, lk=NIGHT, floor=[ground((40, 40, 60))])
for t in (0.08, 0.28, 0.7):
    tile(f'controller_fall t={t}', H.controller_fall(t, (0, 3.2, 0), floor=0),
         {'pos': (0, 2.4, 6.5), 'target': (0.4, 1.6, 0), 'fov': 40}, lk=NIGHT, floor=[ground((40, 40, 60))])
# --- S01-S02 hammer, case
pp = {'arm_r': (150, -10), 'elbow_r': 30, 'face': 'smug'}
try:
    pp = T.hammer_swing({}, 0.0, style=ROB)
except Exception:
    pass
it = T.avatar_items(ROB, pp) + H.claw_hammer(T.hand_upright(ROB, pp, 'r')) + H.claw_hammer(pos=(2.2, 0.1, 1.0), rot=(0, 30, 90))
tile('claw_hammer (hand_upright) + loose', it, {'pos': (4.5, 4.5, 8), 'target': (0.5, 3.2, 0), 'fov': 42}, lk=ROOM)
CC = {'pos': (2.5, 4.4, 6.5), 'target': (0, 2.5, 0), 'fov': 38}
for tb in (0.02, 0.07, 0.3):
    tile(f'display_case boing t={tb} w={H.case_wobble(tb):.2f}', H.display_case((0, 0, 0), t_boing=tb, hit=(0.2, 3.25, 0.3)),
         CC, lk=ROOM)
it = H.sale_stand((0, 0, 0), 0, taken=2, t=0.3) + H.plastic_watch((-1.3, 3.4, 1.2), (0, 20, 15), scale=2.0, color=0)
tile('sale_stand taken=2 + plastic_watch x2', it, {'pos': (0, 5.5, 7.5), 'target': (0, 2.8, 0), 'fov': 40}, lk=ROOM)
# --- alarm
DARK = look('night', center=(0, 1, 0), radius=12)
for t in (0.0, 0.17, 0.4):
    it = H.alarm_light((0, 6.0, -1), t, cam=(0, 3, 8)) + H.display_case((0, 0, -1)) + H.sale_stand((2.8, 0, -1.5))
    tile(f'alarm_light t={t} lv={H.alarm_lights(t)["level"]:.2f} + alarm_look', it,
         {'pos': (0, 3.2, 8), 'target': (0, 3.4, -1), 'fov': 46}, lk=H.alarm_look(DARK, t), floor=[ground((90, 80, 90))])
# --- bonk
pf = {'face': 'surprised'}
hc = T.head_center(ROB, pf)
CF = {'pos': (0, hc[1] + 0.6, hc[2] + 6.0), 'target': (0, hc[1] + 0.3, 0), 'fov': 34}
for t in (0.05, 0.35, 0.9):
    tile(f'bonk_fx t={t}', T.avatar_items(ROB, pf) + H.bonk_fx(hc, t, size=0.75, cam=CF['pos'], hit=(hc[0], hc[1] + 0.3, hc[2] + 0.6)),
         CF, lk=ROOM)
# --- back lot
pc = T.crouch({'pos': (0.3, 0, 0.2)}) if hasattr(T, 'crouch') else {}
it = H.fast_food_dumpster((-0.5, 0, -3), 10) + H.tiny_bush((0.3, 0, 0.6)) + T.avatar_items(ROB, pc)
tile('dumpster + tiny_bush + crouched milo', it, {'pos': (2, 4, 10), 'target': (0, 1.6, -1), 'fov': 40}, lk='night',
     floor=[ground(ASPH)])
it = H.tiny_bush((0, 0, 0), t=0.2, rustle=1.0) + H.tiny_bush((2.0, 0, -0.5), seed=3)
tile('tiny_bush rustle + still', it, {'pos': (1, 2.0, 5), 'target': (1, 0.6, 0), 'fov': 40}, floor=[ground(ASPH)])
# --- helicopter + spotlight
for t in (0.0, 0.02, 0.05):
    tile(f'helicopter rotor t={t}', H.helicopter((0, 0, 0), 25, t),
         {'pos': (10, 10, 30), 'target': (-3, 0, 0), 'fov': 44}, lk='night', floor=[])
SRC = (10, 22, -16)
cs = {'pos': (5.0, 4.2, 9.5), 'target': (0.0, 1.6, 0), 'fov': 42}
pb = T.crouch({'pos': (0, 0, 0.2), 'yaw': 180}) if hasattr(T, 'crouch') else {}
for kk in (0.4, 0.8, 1.0):
    it = T.avatar_items(ROB, pb) + H.tiny_bush((0, 0, 0.6)) + H.fast_food_dumpster((-4, 0, -3)) + \
        H.helicopter(SRC, -130, kk) + H.spotlight_cone(H.heli_spot_point(SRC, -130), (0, 1.8, -0.3), k=kk, radius=1.5,
                                                       floor=0.0, spot=0.6, cam=cs['pos'])
    ovs = [H.wanted_stars(3, t=kk, new_t=(kk - 0.8) * 1.0)] if kk >= 0.8 else [H.wanted_stars(2, t=kk)]
    tile(f'spotlight_cone k={kk} + HUD stars', it, cs, lk='night', floor=[ground(ASPH)], ov=ovs)
# --- hatchback
CH = {'pos': (-11, 8, -17), 'target': (0, 2.4, 0), 'fov': 40}
tile('hatchback dirt=1 (driver side -Z)', H.hatchback((0, 0, 0), 0, dirt=1.0), CH)
pd = None
try:
    sp = H.hatchback_seat()
    pd = T.drive({'pos': (sp[0], 0, sp[2]), 'yaw': 90}, seat_y=sp[1])
except Exception as e:
    print('drive pose failed', e)
it = H.hatchback((0, 0, 0), 0, door=1.0, k_spin=0.5, wheel=pd is None) + (T.avatar_items(ROB, pd) if pd else [])
if pd:
    it += H.steering_wheel(T.wheel_frame(ROB, pd))
tile('hatchback door=1 + driver (T.drive)', it, CH)
it = H.hatchback((0, 0, 0), 0, wheel=pd is None, t=0.5) + (T.avatar_items(ROB, pd) if pd else []) + \
    (H.steering_wheel(T.wheel_frame(ROB, pd)) if pd else [])
tile('hatchback driver side, closed', it, {'pos': (3, 6, -15), 'target': (-0.5, 3.4, -1), 'fov': 38})
tile('hatchback sparkle=1 t=.3', H.hatchback((0, 0, 0), 0, t=0.3, sparkle=1.0), {'pos': (12, 8, 16), 'target': (0, 2.4, 0), 'fov': 40},
     lk='night', floor=[ground(ASPH)])
# --- car wash
CW = {'pos': (6, 7.0, 22), 'target': (0, 4.0, 0), 'fov': 44}
for t in (0.0, 0.1, 0.2):
    it = H.car_wash_brushes((0, 0, 0), 0, t) + H.foam_jets((0, 0, 0), 0, t) + \
        H.hatchback((0, 0, 1.0), 90, t=t, dirt=0.6, k_spin=t * 6, bounce=0.5) + H.car_foam((0, 0, 1.0), 90, k=0.7)
    tile(f'car_wash_brushes + foam_jets t={t}', it, CW, lk='room', floor=[ground((150, 160, 175))])
# --- cruisers
for t in (0.05, 0.3):
    it = []
    for i in range(8):
        a = math.radians(-70 + i * 140 / 7)
        p = (24 * math.sin(a), 0, -24 * math.cos(a) + 4)
        it += H.cruiser(p, math.degrees(-a) + 90 + 90, t, phase=0.13 * (i % 2))
    it += H.hatchback((0, 0, 10), 90, sparkle=0.6, t=t)
    tile(f'8 cruisers t={t}', it, {'pos': (0, 22, 44), 'target': (0, 0, -4), 'fov': 48}, lk=H.C.police_look(NIGHT, t, k=0.6),
         floor=[ground(ASPH)], r=25)
tile('cruiser close', H.cruiser((0, 0, 0), 20, 0.3), {'pos': (12, 8, 16), 'target': (0, 2.4, 0), 'fov': 40}, lk='night',
     floor=[ground(ASPH)])
# --- taser / candy
pl = {'pos': (0, 0.6, 0), 'pitch': -90, 'face': 'shocked'}
for t in (0.04, 0.2, 0.45):
    it = T.avatar_items(ROB, pl) + H.taser(pos=(4.5, 2.5, 3), rot=(0, -120, 0)) + \
        H.taser_wires(H.taser_muzzle(trans(4.5, 2.5, 3) @ rot_y(-120)), (0, 1.0, 1.5), t) + \
        (H.zap_arcs((0, 1.0, 1.0), t, size=2.2, n=5) if t > 0.1 else [])
    tile(f'taser + taser_wires + zap_arcs t={t}', it, {'pos': (2, 5, 8), 'target': (1.5, 1, 1.5), 'fov': 42},
         lk='night', floor=[ground(ASPH)])
it = []
for i, mlt in enumerate((0.0, 0.5, 1.0)):
    it += H.candy_bar((-1.2 + 1.1 * i, 0.4, 0), (0, 0, -10 - 30 * i), melt=mlt, t=0.2)
it += H.candy_bar((0.2, 0.15, 1.2), (0, 0, -80), melt=1.0, bite=0.6)
tile('candy_bar melt 0/.5/1 + bitten', it, {'pos': (0, 2.6, 9.5), 'target': (0.0, 0.7, 0), 'fov': 30})
# --- jail
CJ = {'pos': (2.5, 4.0, 11), 'target': (0, 3.0, 0), 'fov': 44}
for k in (0.4, 0.85, 1.0):
    t = 0.05 if k < 1 else 0.2
    it = H.cell_door((0, 0, 0), 0, H.cell_door_k(t) if k == 1.0 else k, t=t) + H.metal_bunk((0, 0, -4), 0) + \
        (H.clang_fx((1.4, 2.9, 0.3), 0.06) if k == 1.0 else [])
    tile(f'cell_door k={k} + metal_bunk', it, CJ, lk=ROOM, floor=[ground((150, 150, 156))])
pj = {'pos': (0, H.BUNK_TOP - 1.45 + 0.0, -3.6), 'face': 'neutral'}
try:
    pj = T.sit({'pos': (0, 0, -3.8)}, seat_y=H.BUNK_TOP)
except Exception:
    pass
it = H.metal_bunk((0, 0, -4), 0) + T.avatar_items(JAIL, pj)
tile('metal_bunk + seated jail milo', it, {'pos': (0, 4.0, 6), 'target': (0, 2.8, -3.5), 'fov': 44}, lk=ROOM,
     floor=[ground((150, 150, 156))])
# --- HUD sample frame
pl2 = {'pos': (0, 0.6, 0), 'pitch': -90, 'face': 'shocked'}
cam = {'pos': (0, 4.5, 8), 'target': (0, 1.5, 0), 'fov': 42}
for t, nt, dt in ((0.1, 0.05, 0.05), (0.5, 0.15, 0.4), (1.0, 0.6, 1.2)):
    it = T.avatar_items(ROB, pl2) + H.candy_bar((0.9, 1.3, 1.0), (0, 0, 70), melt=1)
    ovs = [H.wanted_stars(3, t=t, new_t=nt), H.hp_bar(0.0, t=t, world=(0, 2.8, 0), cam=cam, drop_t=dt)]
    tile(f'HUD stars new_t={nt} + hp_bar(0) drop_t={dt}', it, cam, lk=H.C.police_look(NIGHT, t, k=0.5), floor=[ground(ASPH)],
         ov=ovs)
im = Image.new('RGB', (TW, TH), (60, 80, 110))
im = overlay.draw_overlays(im, [H.wanted_stars(2, t=0.0, blink=False), H.hp_bar(1.0, xy=(540, 500)),
                                H.hp_bar(0.6, xy=(540, 620)), H.hp_bar(0.15, xy=(540, 740), t=0.0)])
if not ONLY or any(o in 'HUD levels' for o in ONLY):
    tiles.append(('HUD 2 stars / hp 1, .6, .15', im))
sheet(HERE + '/heist_props.png' if not ONLY else HERE + '/heist_scratch.png')
