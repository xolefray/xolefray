"""Director look-dev: the real cast in the real sets with the battery sun, the battery-driven looks and the phone-UI
overlays. WORKING EXAMPLE for animators: copy the recipes, not the timings (in a shot, times come from CUE/CUT).
python3 /home/user/xolefray/phone-battery/tests/director/lookdev.py [name ...] -> tests/director/ld_*.png + lookdev.png"""
import sys, time, os, math
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # project root
sys.path.insert(0, ROOT)
from engine import Renderer, project
import avatar as A, props as P, props2 as P2, overlay as O, cast, world, critters as C
import set_town as T, set_phone as SP, set_extra as X, set_park as K
from PIL import Image
R = Renderer(1080, 1920)
ONLY = sys.argv[1:]
out = []


def shot(name, fr, cap=None, g=0.3):
    if ONLY and name not in ONLY:
        return
    t0 = time.time(); im = R.render(fr); dt = time.time() - t0
    t0 = time.time(); im = R.render(fr); dt2 = time.time() - t0
    if fr.get('overlay'):
        im = O.draw_overlays(im, [o for o in fr['overlay'] if o], g)
    if cap:
        im = O.draw_caption(im, cap)
    im.save(f'{ROOT}/tests/director/ld_{name}.png'); out.append(im)
    print(f'{name:12s} {len(fr["items"]):5d} items  {dt:.2f}s first  {dt2:.2f}s warm')


def face_px(cam, style, pose):
    """-> (x, y, face height px) of an avatar's head in this camera. Print it for every setup."""
    a = project(cam, A.head_center(style, pose)); b = project(cam, A.head_top(style, pose))
    return round(a[0]), round(a[1]), round(abs(a[1] - b[1]) * 2)


def sun(cam, pct, t, at=(540, 320), px=420, **kw):
    """Battery sun aimed at a pixel and sized to `px` wide for THIS camera. -> (items, dir).  Pass dir to phone_look."""
    d = SP.aim_dir(cam, *at)
    size = px / max(1.0, SP.sun_px(cam, d, 1.0, pct)[2])
    return SP.battery_sun(cam, pct, t, dir=d, size=size, **kw), d


def town(time_='day'):
    return list(T.town_items(time=time_)) + list(world.town_sky(mansion=False))


def bags(style, pose, spill=0.0, t=0.0):
    """Two grocery bags hanging from the fists (arms forward (58, +-10))."""
    it = []
    for side in ('l', 'r'):
        m = P.held_m(A.hand_matrix(style, pose, side), (0, 0, 0), (0, -1.05, 0.15))
        it += P2.prop2('grocery_bag', m=m, spill=spill, t=t)
    return it


T0 = 0.3

# 1. S01 b1 THE HOOK: low street, battery 42 -> 41 ticking on frame 0, the grocer sprinting with two bags.
cam = dict(SP.CAMS['hook'])
gp = A.run({'pos': (1.2, 0.08, 3.0), 'yaw': 78, 'face': 'panic', 'sweat': 2}, t=T0, speed=2.2)
gp.update(arm_l=(58, 10), arm_r=(58, -10))
s_items, d = sun(cam, 41, T0, prev=42, since=0.12)
fr = {'cam': cam, 'items': town() + A.avatar_items('grocer', gp) + bags('grocer', gp, spill=0.5, t=T0) + s_items,
      **SP.phone_look(41, T0, center=(1.2, 0, 3), sun_dir=d)}
print('s01 grocer face', face_px(cam, 'grocer', gp), 'sun box', [round(v) for v in SP.sun_px(cam, d, 420 / SP.sun_px(cam, d, 1.0, 41)[2], 41)])
shot('s01_hook', fr, 'In this town,')

# 2. S04 b2: battery red 20, 'alert' look (sky pulses red), the lowbatt card over the clouds, citizens looking up.
#    The alert card COVERS the sky strip (y 170-450): when the card is up, drop the battery sun or shrink it aside.
cam = {'pos': (0.0, 3.6, 27.0), 'target': (0.0, 6.6, 7.0), 'fov': 50}     # avatars are 5.85 tall, heads 2.5: mediums need 16-22 units
items = town()
for i, x in enumerate((-4.6, -1.6, 1.5, 4.5)):
    pz = {'pos': (x, 0.08, 7.0 + (i % 2) * 1.2), 'yaw': 0 + (i - 1.5) * 8, 'head_pitch': -24, 'face': 'shocked' if i % 2 else 'panic'}
    items += A.avatar_items(cast.CITIZENS[i], pz)
    if i == 1:
        print('s04 face', face_px(cam, cast.CITIZENS[i], pz))
d = SP.aim_dir(cam, 540, 320)
fr = {'cam': cam, 'items': items, **SP.phone_look(20, 0.0, 'alert', center=(0, 0, 7), sun_dir=d),
      'overlay': [{'kind': 'lowbatt', 'xy': (520, 310), 't': 0.6, 'pct': 20, 'width': 760}]}
shot('s04_alert', fr, 'a giant *yellow warning*')

# 3. S05 b1: the neighbour inside his flashlight fortress (evening so beams read).  ~1600 items: keep bloom low.
cam = dict(X.FLASH_CAMS['medium'])
npz = {'pos': X.FLASH['neighbor_stand'], 'yaw': 0, 'face': 'smug', 'arm_l': (-20, 14), 'arm_r': (-20, 14), 'head_pitch': -6}
lk = X.flash_look(center=X.FLASH['neighbor_stand'], t=T0); lk['post'] = dict(lk['post'], bloom=0.35)
s_items, d = sun(cam, 20, T0, px=400)
fr = {'cam': cam, 'items': X.flash_lot_items(T0, on=1.0) + A.avatar_items('neighbor', npz) + s_items, **lk}
print('s05 face', face_px(cam, 'neighbor', npz))
shot('s05_flash', fr, '*400* flashlights.')

# 4. S06 b2: cafe, the suit pouring (frozen), LOW POWER MODE pill, yellow tint, yellow battery in the window.
cam = dict(X.CAFE_CAMS['pour_medium'])
pp = dict(X.POUR_POSE)
items = X.cafe_items(T0) + A.avatar_items('suit', pp)
items += P2.prop2('coffee_pot', pos=X.CAFE['pot_hold'], rot=X.CAFE['pot_rot']) + P2.prop2('mug', pos=X.CAFE['mug'])
items += P2.stream(X.CAFE['spout'], X.CAFE['mug_rim'])
wd = SP.aim_dir(cam, *X.CAFE['sun_px']['pour_medium'])
items += SP.battery_sun(cam, 34, T0, dir=wd, size=0.5, state='lowpower')
wk = A.walk({'pos': (-3.0, 0, -8.4), 'yaw': 90}, t=T0, speed=1.3)
items += A.avatar_items('cit3', wk)
fr = {'cam': cam, 'items': items, **X.cafe_look(lowpower=0.6, center=X.CAFE['pour_stand']),
      'overlay': [{'kind': 'tint', 'color': (255, 214, 60), 'alpha': 0.12},
                  {'kind': 'pill', 'xy': (540, 240), 't': 0.6, 'text': 'LOW POWER MODE', 'icon': 'battery',
                   'color': (255, 206, 30), 'scale': 0.82}]}
print('s06 face', face_px(cam, 'suit', pp))
shot('s06_cafe', fr, '*Low Power Mode.*')

# 5. S07 b3: Grandma yells at the 5% sun; brightness slider trembling; nervous sweating battery.
cam = dict(T.CAMS['grandma_low'])
gpz = {'pos': T.TOWN['grandma_stand'], 'yaw': 40, 'face': 'yell', 'arm_r': (165, 10), 'arm_l': (10, 8), 'head_pitch': -18}
s_items, d = sun(cam, 5, T0, at=(250, 320), px=300, face='nervous', sweat=1.0)
fr = {'cam': cam, 'items': list(T.town_items()) + list(world.town_sky(mansion=False)) + A.avatar_items('grandma', gpz) + s_items,
      **SP.phone_look(5, T0, 'dim', center=T.TOWN['grandma_stand'], sun_dir=d),
      'overlay': [{'kind': 'slider', 'xy': (700, 320), 't': 0.5, 'value': 0.05, 'width': 470, 'shake': 1.0}]}
print('s07 face', face_px(cam, 'grandma', gpz))
shot('s07_yell', fr, 'she just *yells* at it')

# 6. S08 b3: the mayor at the helmet crate, a helmeted bird bouncing in; plane glyph next to the battery.
cp = (0.0, 0.08, 6.0)
mp = {'pos': (cp[0] + 2.2, 0.08, cp[2]), 'yaw': -35, 'face': 'nervous_smile', 'arm_r': (70, 8), 'head_pitch': 6}
cam = {'pos': (0.4, 3.0, 25.0), 'target': (0.8, 5.6, 6.0), 'fov': 44}
items = town() + C.helmet_crate(cp, yaw=10) + A.avatar_items('mayor', mp)
items += C.helmet(m=P.held_m(A.hand_matrix('mayor', mp, 'r'), (0, 0, 0), (0, 0.5, 0)), scale=2.0)
bd = C.bird_drop(0.62, (-1.8, 6.0, 7.6), helmet=True, scale=2.4)
items += C.helmet_bird(bd['pos'], bd['rot'], T0, flap=bd['flap'], helmet=True, scale=2.4, squash=bd['squash'], dizzy=bd['dizzy'], **bd['kw'])
s_items, d = sun(cam, 77, T0, at=(400, 320), px=360)
items += s_items + SP.status_icon(cam, 'plane', T0, at=(790, 320), size=0.6)
fr = {'cam': cam, 'items': items, **SP.phone_look(77, T0, center=cp, sun_dir=d)}
print('s08 face', face_px(cam, 'mayor', mp), 'bird', bd['phase'])
shot('s08_mayor', fr, '*tiny helmets.*')

# 7. S09 b3: the cord reveal (elevated cord cams ONLY; layers=(1,2)); charging battery; 'charge' look.
ca, cb = SP.CORD['cams']['cord_reveal_a'], SP.CORD['cams']['cord_reveal_b']
k = 0.85
cam = {'pos': cb['pos'], 'target': tuple(a + (b - a) * k for a, b in zip(ca['target'], cb['target'])), 'fov': ca['fov'] + (cb['fov'] - ca['fov']) * k}
d = SP.CORD['sun_dir']
size = 400 / max(1.0, SP.sun_px(cam, d, 1.0, 100)[2])
items = list(T.town_items()) + list(world.town_sky(mansion=False, layers=(1, 2))) + SP.cord_items(T0, plugged=1.0)
items += SP.battery_sun(cam, 100, T0, dir=d, size=size, state='charging')
fr = {'cam': cam, 'items': items, **SP.phone_look(100, T0, 'charge', center=(0, 0, 0), radius=60, sun_dir=d)}
shot('s09_cord', fr, 'a giant *white cord*')

# 8. S11 b2: telescope view. fov 12, sky glyph behind thin clouds, round scope mask (r fixed).
cam = {'pos': (3.6, 4.0, -4.0), 'target': (3.6, 60.0, -120.0), 'fov': 12}
at = (540, 1140)
items = list(world.town_sky(mansion=False)) + SP.status_icon(cam, 'clock', T0, at=at, size=0.3, text='5:12')
items += SP.veil_items(cam, SP.aim_dir(cam, *at), T0)
fr = {'cam': cam, 'items': items, **SP.phone_look(12, T0, 'dusk', sun_dir=SP.aim_dir(cam, *at)),
      'overlay': [{'kind': 'scope', 'xy': (540, 1140), 'r': 430, 't': 1.0}]}
shot('s11_scope', fr, 'There was a *clock.*')

# 9. S12 b1: the town tilted (camera roll 90), Milo hanging off the lamp post.
cam = dict(K.TILT_CAMS['milo_post_close'])
hp = K.milo_hang_pose(face='shocked')
d = SP.aim_dir(cam, 540, 320)
items = K.tilt_items(slide=0.35, t=T0) + A.avatar_items('milo', hp)
items += SP.battery_sun(cam, 61, T0, dir=d, size=400 / max(1.0, SP.sun_px(cam, d, 1.0, 61)[2]))
fr = {'cam': cam, 'items': items, **SP.phone_look(61, T0, center=K.TILT['milo_post'], sun_dir=d)}
print('s12 face', face_px(cam, 'milo', hp))
shot('s12_tilt', fr, '*tilted sideways.*')

# 10. S12 b4: "Sorry, Steve": the car on its roof in the park trees. wave=False, camera pulled back.
cp, cy = K.TILT['car_rest'], K.TILT['yaw']['car_rest']
cam = C.car_window_cam(cp, cy, 0, dist=15.0, fov=36)      # car UPRIGHT in the world + camera roll 90 = on its side on screen
cam['roll'] = 90.0
sp_ = C.car_driver_pose(cp, cy, roll=0, wave=False, t=T0, head_yaw=60, face='deadpan')
items = K.tilt_items(slide=1.0, t=T0) + C.car_items(cp, cy, roll=0) + A.avatar_items('steve', sp_)
fr = {'cam': cam, 'items': items, **SP.phone_look(61, T0, center=cp)}
shot('s12_steve', fr, 'Sorry, *Steve.*')

# 11. S14 b3: Milo to the lens, citizens popping up behind, the red arrow at the viewer's real battery corner.
mz = (0.0, 0.08, 9.0)
mp = {'pos': mz, 'yaw': 0, 'face': 'squint', 'arm_r': (150, 30), 'head_pitch': -4}
cam = {'pos': (0.3, 4.4, 23.5), 'target': (0.0, 6.3, 9.0), 'fov': 40}
items = town() + A.avatar_items('milo', mp)
for i, (x, z) in enumerate(((-3.3, 6.2), (3.2, 6.0), (-5.6, 4.4), (5.6, 4.6))):
    items += A.avatar_items(cast.CITIZENS[i + 2], {'pos': (x, 0.08, z), 'yaw': -x * 3, 'face': 'nervous_smile'})
fr = {'cam': cam, 'items': items, **SP.phone_look(61, T0, center=mz),
      'overlay': [{'kind': 'arrow', 'xy': (800, 300), 'angle': 315, 'size': 260, 't': 0.8, 'color': (255, 50, 64), 'bounce': 1.0}]}
print('s14 face', face_px(cam, 'milo', mp))
shot('s14_arrow', fr, '*check it.*')

# 12. S15 b3: the gold statue of YOU holding a glowing battery.
cam = dict(K.PARK_CAMS['statue_hero'])
sp_ = dict(A.hoist_overhead({'pos': K.PARK['statue_feet'], 'yaw': 0, 'scale': 1.3}), arm_l=(178, -14), arm_r=(178, -14))
items = K.park_items(unveil=1.0, t=T0) + A.avatar_items('statue', sp_) + K.trophy_on_fists('statue', sp_)
cam['pos'] = (1.0, 1.2, 20.0)
s_items, d = sun(cam, 86, T0, at=(250, 320), px=330)
fr = {'cam': cam, 'items': items + s_items, **SP.phone_look(86, T0, center=K.PARK['statue_base'], sun_dir=d)}
a = project(cam, A.head_top('statue', sp_)); b = project(cam, K.PARK['statue_feet'])
print('s15 statue px tall', round(abs(a[1] - b[1])))
shot('s15_statue', fr, 'a *statue* of you')

# 13. S16 b3: the dog frozen in Low Power Mode, spinner over its head, dusk 14%.
dp = C.dog_frozen({'pos': (2.2, 0.08, 6.0), 'yaw': -40})
mp = {'pos': (-0.9, 0.08, 5.4), 'yaw': 12, 'face': 'deadpan', 'arm_l': (40, 30), 'head_pitch': 0}
cam = {'pos': (1.2, 2.4, 21.0), 'target': (0.7, 4.6, 6.0), 'fov': 40}
s_items, d = sun(cam, 14, T0, px=400)
hx, hy = project(cam, C.dog_head(dp))[:2]
fr = {'cam': cam, 'items': town() + C.dog_items(dp) + A.avatar_items('milo', mp) + s_items,
      **SP.phone_look(14, T0, center=(1, 0, 6), sun_dir=d),
      'overlay': [{'kind': 'spinner', 'xy': (round(hx), round(hy) - 170), 't': T0, 'size': 160, 'color': (255, 206, 30)}]}
print('s16 face', face_px(cam, 'milo', mp), 'dog head px', round(hx), round(hy))
shot('s16_dog', fr, 'just *froze*')

# 14. S19 THE LAST FRAME: lights out. 'off' look (navy, never black) + night windows + empty red battery outline
#     + white cartoon eyes where the heads are + the end card.  Draw 'eyes' AFTER any 'dim'.
cam = {'pos': (0.0, 4.0, 31.0), 'target': (0.0, 7.4, 8.0), 'fov': 46}
items = town('night'); pairs = []
people = [('milo', (0.0, 0.08, 10.5))] + [(cast.CITIZENS[i], (x, 0.08, z)) for i, (x, z) in enumerate(((-3.6, 8.0), (3.6, 8.2), (-6.4, 6.0), (6.4, 6.2), (-1.8, 6.4), (1.9, 6.0)))]
for i, (st, pos) in enumerate(people):
    pz = {'pos': pos, 'yaw': 0}
    items += A.avatar_items(st, pz)
    x, y, hgt = face_px(cam, st, pz)
    pairs.append((x, y, round(hgt * 0.42), i))
s_items, d = sun(cam, 0, T0, px=400)
fr = {'cam': cam, 'items': items + s_items, **SP.phone_look(0, T0, 'off', center=(0, 0, 8), sun_dir=d),
      'overlay': [{'kind': 'eyes', 't': T0, 'pairs': pairs},
                  {'kind': 'endcard', 't': 0.4, 'lines': ['COMMENT YOUR', '*BATTERY %*'], 'y': 1260, 'icons': 'battery'}]}
print('s19 milo face', face_px(cam, 'milo', {'pos': (0.0, 0.08, 10.5), 'yaw': 0}))
shot('s19_off', fr)

if out and not ONLY:
    w, h = 360, 640; cols = 5; rows = (len(out) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * w, rows * h), (30, 30, 30))
    for i, im in enumerate(out):
        sheet.paste(im.resize((w, h)), ((i % cols) * w, (i // cols) * h))
    sheet.save(f'{ROOT}/tests/director/lookdev.png'); print('sheet', len(out))
