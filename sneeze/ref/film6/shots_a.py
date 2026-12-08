"""shots_a.py - ACT A (S01-S04): cold open with the Toothbrush Kid, Milo and the sky economy,
iron boots and the moon neighbour, Grandma.  Owner: ANIMATOR A.

Pure functions of (t, g); all sync from timing.CUE / CUT.
"""
import math
import numpy as np

from timing import CUT, CUE, FPS
from world import look, W
import world as Wd
import avatar as A
import props as P
import creatures as C
import set_town as T
import set_sky as S
from engine import project, blob_shadow

TOWN = T.TOWN
F = 1.0 / FPS


# ------------------------------------------------------------------ small helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x)
    return x * x * x


def lerp(a, b, k):
    if isinstance(a, (tuple, list)):
        return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))
    return a + (b - a) * k


def overshoot(x, amt=0.12):
    """0 -> 1 with a little overshoot and settle (for snappy pose changes / zoom punches)."""
    x = clamp(x)
    if x >= 1:
        return 1.0
    return 1 - math.exp(-6 * x) * math.cos(9 * x) * (1 - x) + amt * math.sin(math.pi * x) * (1 - x)


def spring(t, freq=3.0, damp=5.0):
    """Damped oscillation starting at 1 (t=0) decaying to 0."""
    if t < 0:
        return 0.0
    return math.exp(-damp * t) * math.cos(2 * math.pi * freq * t)


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def sub(a, b):
    return tuple(float(x) - float(y) for x, y in zip(a, b))


def scl(a, k):
    return tuple(float(x) * k for x in a)


def px(cam, xyz):
    x, y, _ = project(cam, xyz)
    return (float(x), float(y))


def shake(cam, t, amp=0.15, dur=0.25, freq=22.0, seed=0.0):
    """Little decaying positional camera shake starting at t=0 (t<0 -> none)."""
    if t < 0 or t > dur:
        return cam
    k = (1 - t / dur) ** 2 * amp
    dx = k * math.sin(2 * math.pi * freq * t + seed)
    dy = k * math.sin(2 * math.pi * freq * 1.3 * t + 1.7 + seed)
    c = dict(cam)
    c['pos'] = add(cam['pos'], (dx, dy, 0))
    c['target'] = add(cam['target'], (dx, dy, 0))
    return c


def blink_at(t, period=3.1, phase=0.0):
    """Blink value 0..1: a 0.18 s blink every `period` seconds."""
    u = ((t + phase) % period)
    if u < 0.18:
        return math.sin(math.pi * u / 0.18)
    return 0.0


def dbg(fr, **kw):
    fr['_dbg'] = kw
    return fr


def face_px(cam, style, pose):
    """(head centre px, head (1.2 unit) height px) for framing checks."""
    hc = A.head_center(style, pose)
    sc = float(pose.get('scale', 1.0)) if pose else 1.0
    c = px(cam, hc)
    a = px(cam, add(hc, (0, 0.6 * sc, 0)))
    b = px(cam, add(hc, (0, -0.6 * sc, 0)))
    return (round(c[0]), round(c[1])), round(abs(b[1] - a[1]))


# ====================================================================== S01
# The Toothbrush Kid.  b1 floating townsperson on lawn_a; b2-b5 the kid by his cloud.
LA = TOWN['lawn_a']
RING = TOWN['lawn_a_ring']
ROPE_MAX = 3.4          # lift (above lawn) where town1's rope goes taut


def _s01_town1_lift(g):
    """town1's height above the lawn over b1: already rising at frame 0, hits the rope's end, bounces."""
    tb = g - CUT['S01'][0]
    t_taut = 1.25
    if tb < t_taut:
        k = tb / t_taut
        return 2.0 + (ROPE_MAX - 2.0) * (k * (0.45 + 0.55 * k)), -1.0      # accelerating rise
    u = tb - t_taut
    return ROPE_MAX - 0.42 * spring(u, 2.0, 2.6), u


def _s01_b1(g):
    t = g - CUT['S01'][0]
    lift, u = _s01_town1_lift(g)
    taut = u >= 0
    p1 = A.float_idle({'pos': (LA[0], 0.0, LA[2]), 'yaw': 15, 'face': 'shocked' if t < 1.25 else 'nervous_smile',
                       'glow': 0.45, 'blink': blink_at(t, 2.6, 0.9)}, t + 0.3)
    p1['lift'] = lift
    # arms paddling while rising, then flung out at the jolt
    a = 2 * math.pi * 1.6 * t
    p1['arm_r'] = (40 + 30 * math.sin(a), 30)
    p1['arm_l'] = (40 + 30 * math.sin(a + 2.2), 30)
    p1['leg_r'] = (8 + 8 * math.sin(a * 0.7 + 1.5), 6)
    p1['leg_l'] = (-4 + 8 * math.sin(a * 0.7), 6)
    if taut:
        jolt = spring(u, 2.0, 2.6)
        p1['arm_r'] = (lerp(40, 150, clamp(u / 0.1)) - 20 * jolt, 45)
        p1['arm_l'] = (lerp(40, 150, clamp(u / 0.1)) - 20 * jolt, 45)
        p1['leg_l'] = (-18 * max(0.0, jolt), 6)      # roped leg yanked down
        p1['face'] = 'shocked' if u < 0.35 else 'nervous_smile'
    # second person higher behind, drifting up, waving
    a2 = TOWN['lawn_a2']
    q = (LA[0] + 6.6, 0.0, LA[2] - 45.0)
    p2 = A.float_idle({'pos': q, 'yaw': 25, 'face': 'talk', 'mouth': 0.3 + 0.5 * abs(math.sin(t * 9)),
                       'lift': 10.0 + 0.3 * t}, t + 1.1)
    p2 = A.wave(p2, t, 'r')
    items = list(T.town_items()) + Wd.town_sky(mansion=False, layers=(0, 1))
    items += A.avatar_items('town1', p1) + A.avatar_items('town2', p2)
    ring_pt = A.ring_point('town1', p1, 'l')
    sag = 0.0 if taut else 1.2 * (1 - t / 1.25) ** 1.3
    if taut:
        sag = max(0.0, -0.25 * spring(u + 0.12, 2.0, 2.6))   # tiny slack on the rebound
    items += P.rope(RING, ring_pt, sag=sag)
    items.append(blob_shadow((LA[0] + 0.2, 0.0, LA[2]), 1.9 - 0.15 * (lift - 2), 0.55 - 0.06 * (lift - 2)))
    items.append(blob_shadow(q, 1.0, 0.2))
    # camera rises with him (a bit slower than he does)
    cr = 0.55 * (lift - 2.0)
    cam = {'pos': (LA[0] + 3.2 - 0.6 * t / 2.7, 10.5 + cr, LA[2] + 24.0 - 1.4 * t / 2.7),
           'target': (LA[0] + 1.4, 3.7 + lift + 0.1 * cr, LA[2]), 'fov': 37}
    if taut:
        cam = shake(cam, u, amp=0.14, dur=0.3)
    ov = []
    feet = px(cam, (LA[0], lift, LA[2]))
    ov.append({'kind': 'fx', 'name': 'lift', 'xy': (feet[0], feet[1] + 40), 't': t + 0.6, 'w': 330, 'strength': 1.0})
    f2 = px(cam, (q[0], p2['lift'], q[2]))
    ov.append({'kind': 'fx', 'name': 'lift', 'xy': f2, 't': t + 0.9, 'w': 150, 'strength': 0.7})
    # whip-tilt up in the last 0.2 s of the beat
    tw = g - (CUE['s01_b2'] - 0.2)
    if tw > 0:
        k = ease_in(tw / 0.2)
        cam['target'] = add(cam['target'], (0, 30 * k, -6 * k))
        ov.append({'kind': 'fx', 'name': 'speed', 'xy': (540, 960), 't': tw, 'dir': 'down', 'strength': 1.0})
    fr = {'cam': cam, 'items': items, **look('day', center=(LA[0], 0, LA[2]), radius=26), 'overlay': ov}
    hc, hh = face_px(cam, 'town1', p1)
    return dbg(fr, face=hc, face_h=hh, feet=feet, ground=px(cam, LA), top=px(cam, A.head_top('town1', p1)),
               p2=px(cam, A.head_center('town2', p2)))


KID = W['kid']
BRUSH = {'name': 'toothbrush', 'rot': (0, 50, -38), 'scale': 0.9}
BRUSH_ARM = (30, -10)


def _kid_pose(g, face='bored'):
    """The Toothbrush Kid's base pose (pure of g): slow drift + slow rotation, toothbrush clutched (left hand)."""
    t = g - CUE['s01_b2']
    p = A.float_idle({'pos': (KID[0] + 0.25 * math.sin(t * 0.5), KID[1], KID[2]), 'yaw': 10 + 6 * math.sin(t * 0.45),
                      'face': face, 'blink': blink_at(t, 3.0, 1.2)}, t)
    p['arm_l'] = (BRUSH_ARM[0] + 3 * math.sin(t * 1.1), BRUSH_ARM[1])
    p['arm_r'] = (8 + 4 * math.sin(t * 1.3), 12)
    p['prop_l'] = dict(BRUSH)
    return p


def _nest_items(p):
    ht = A.head_top('tbkid', p)
    return P.prop('nest', pos=add(ht, (0, -0.32, 0)), rot=(p.get('yaw', 0) + 20, 0, -p.get('roll', 0)), scale=1.15)


def _kid_items(p, nest=False):
    items = Wd.kid_cloud_items() + A.avatar_items('tbkid', p)
    if nest:
        items += _nest_items(p)
    return items


def _kid_bg():
    return Wd.town_sky(mansion=False, layers=(1, 2))


def _s01_b2(g):
    t = g - CUE['s01_b2']
    p = _kid_pose(g)
    hc = A.head_center('tbkid', p)
    c = add(KID, (0, 2.6, 0))
    cam = {'pos': (c[0] + 3.0, c[1] + 2.0, c[2] + 40.0 - 2.5 * t), 'target': (c[0] - 1.6, c[1] + 1.9, c[2]),
           'fov': 36}
    k = ease_out(t / 0.22)                     # whip-tilt settles: arriving from below
    cam['target'] = add(cam['target'], (0, -5 * (1 - k), 0))
    items = _kid_items(p) + _kid_bg()
    side = px(cam, add(hc, (1.6, -0.6, 0)))
    ov = [{'kind': 'arrow', 'xy': side, 't': t, 'angle': 200, 'size': 220}]
    fr = {'cam': cam, 'items': items, **look('day', shadows=None), 'overlay': ov}
    fc, fh = face_px(cam, 'tbkid', p)
    return dbg(fr, face=fc, face_h=fh, feet=px(cam, add(p['pos'], (0, p.get('lift', 0), 0))), arrow=side)


def _s01_close(g, tight):
    """b3/b4: medium close-up of the kid; b4 tighter (zoom punch), eyes slide to camera, nest on his head."""
    t = g - CUE['s01_b3']
    p = _kid_pose(g)
    hc = A.head_center('tbkid', p)
    cam = {'pos': (hc[0] + 1.4, hc[1] + 0.3, hc[2] + 14.5), 'target': (hc[0] + 0.1, hc[1] - 0.5, hc[2]),
           'fov': 31 - 2.5 * t / 1.5}
    if tight:
        tb = g - CUE['s01_b4']
        cam['fov'] = lerp(28.0, 22.5, overshoot(tb / 0.13)) - 0.8 * tb
        cam['target'] = (hc[0] + 0.1, hc[1] + 0.55, hc[2])
        e = smooth((tb - 0.3) / 0.45)            # slow deadpan eye slide to the lens
        p['look'] = (lerp(0.0, -0.45, e), lerp(0.0, -0.15, e))
        p['blink'] = 0.0 if tb < 0.9 else blink_at(tb - 0.9, 5.0)
    items = _kid_items(p, nest=tight) + _kid_bg()
    fr = {'cam': cam, 'items': items, **look('day', shadows=None), 'overlay': []}
    fc, fh = face_px(cam, 'tbkid', p)
    return dbg(fr, face=fc, face_h=fh)


S01_LIFT, S01_GRAB = 0.95, 1.30     # seconds after s01_drone: the kid lifts his arm / takes the bag
REACH = (88, 62)


def _s01_b5(g):
    t = g - CUE['s01_b5']
    td = g - CUE['s01_drone']
    p = _kid_pose(g)
    p['look'] = (0.6, 0.1) if td > 0.35 else (0.0, 0.0)
    hc = A.head_center('tbkid', p)
    # where the hand will be at the grab (computed from the reach pose at the grab time) -> drone hover point
    pg = _kid_pose(CUE['s01_drone'] + S01_GRAB)
    pg['arm_r'] = REACH
    hand_g = A.hand_matrix('tbkid', pg, 'r')[:3, 3]
    L = 1.0
    hover = add(tuple(hand_g), (0.05, 0.26 + L + 0.15, 0.0))
    start = add(hover, (13.0, 1.5, 1.0))
    k = ease_out(td / 1.05)
    dpos = add(lerp(start, hover, k), (0, 0.10 * math.sin(td * 5.0) * k, 0))
    # rigid arm snap up with a little overshoot
    a = overshoot((td - S01_LIFT) / 0.15, 0.1)
    p['arm_r'] = lerp((8, 12), REACH, a) if td > S01_LIFT else p['arm_r']
    grabbed = td >= S01_GRAB
    bank = 14 * (1 - k)
    extra = []
    if not grabbed:
        extra += P.prop('drone', pos=dpos, rot=(-90, 0, -bank), t=g, payload='sandwich_bag', string=L,
                        swing=0.25 + 0.75 * (1 - k))
    else:
        u = td - S01_GRAB
        hold = smooth((u - 0.15) / 0.35)
        away = add(dpos, (7.0 * ease_in(u / 0.9), 3.0 * ease_in(u / 0.9), 0))
        extra += P.prop('drone', pos=away, rot=(-90, 0, 0), t=g, payload=None)
        p['arm_r'] = lerp(REACH, (60, 30), hold)        # brings the bag in a bit, deadpan
        hand = A.hand_matrix('tbkid', p, 'r')[:3, 3]
        extra += P.prop('sandwich_bag', pos=add(tuple(hand), (0, 0.1, 0)), rot=(10, 0, 6 * spring(u, 1.5, 2.0)), t=g)
    items = _kid_items(p, nest=True) + extra
    cam = {'pos': (hc[0] + 2.0, hc[1] + 0.3, hc[2] + 17.0 - 0.8 * t), 'target': (hc[0] + 1.05, hc[1] - 0.2, hc[2]),
           'fov': 34}
    items += _kid_bg()
    fr = {'cam': cam, 'items': items, **look('day', shadows=None), 'overlay': []}
    fc, fh = face_px(cam, 'tbkid', p)
    return dbg(fr, face=fc, face_h=fh, drone=px(cam, dpos), hand=px(cam, hand_g))


def s01(t, g):
    if g < CUE['s01_b2']:
        return _s01_b1(g)
    if g < CUE['s01_b3']:
        return _s01_b2(g)
    if g < CUE['s01_b4']:
        return _s01_close(g, False)
    if g < CUE['s01_b5']:
        return _s01_close(g, True)
    return _s01_b5(g)



# ====================================================================== S02
MY = TOWN['milo_yard']


def _milo_pose(g):
    t = g - CUT['S02'][0]
    p = {'pos': MY, 'yaw': -12, 'face': 'happy', 'blink': blink_at(t, 2.7, 0.4), 'head_pitch': -4,
         'head_yaw': 4 * math.sin(t * 1.3)}
    # breathing bob
    p['lift'] = 0.03 * math.sin(t * 2.4)
    return p


def _kevin_pack(style, p, g):
    M = A.pack_top(style, p)
    kw = dict(face='front', offset=(0.6, 0.2, 0.25), lean=42, head_yaw=10, chew=(g - CUT['S02'][0]) / 1.2,
              rock='rock', blink=blink_at(g, 3.7, 0.2))
    return C.turtle_in_pack(M, **kw), C.turtle_in_pack_head(M, **kw)


def _s02_b1(g, point=0.0):
    t = g - CUT['S02'][0]
    p = _milo_pose(g)
    tb2 = g - CUE['s02_b2']
    if point <= 0:
        # wave at camera with the screen-left arm (Kevin peeks over the other shoulder)
        k = overshoot(t / 0.2)
        p['arm_l'] = lerp((0, 10), (155, 4 + 20 * math.sin(2 * math.pi * 2.0 * t)), k)
        p['arm_r'] = (6, 8)
        p['face'] = 'happy' if t < 0.9 else 'smile_big'
    else:
        p['arm_l'] = lerp((60, 20), (180, 6), overshoot(point))
        p['arm_r'] = (6, 8)
        p['face'] = 'smile_big'
        p['head_pitch'] = lerp(-4, -22, smooth(point))
        p['look'] = (0, lerp(0, 0.8, smooth(point)))
    hc = A.head_center('milo_pack', p)
    items = list(T.town_items()) + Wd.town_sky(mansion=False, layers=(0, 1))
    items += A.avatar_items('milo_pack', p)
    kv, kh = _kevin_pack('milo_pack', p, g)
    items += kv
    cam = {'pos': (hc[0] + 1.0, hc[1] - 0.6, hc[2] + 15.0 - 0.8 * smooth(t / 2.0)), 'target': (hc[0] - 0.15, hc[1] + 0.3, hc[2]),
           'fov': 32}
    fr = {'cam': cam, 'items': items, **look('day', center=MY, radius=20), 'overlay': []}
    fc, fh = face_px(cam, 'milo_pack', p)
    return dbg(fr, face=fc, face_h=fh, kevin=px(cam, kh))


LOOT_T0 = 0.0


def _s02_tilt(g):
    """b2: Milo points straight up (0.45 s) then a smooth tilt up into the floating loot."""
    tb = g - CUE['s02_b2']
    if tb < 0.6:
        return _s02_b1(g, point=tb / 0.2)
    tt = tb - 0.6
    u = smooth(tt / 0.5)                      # fast tilt (0.5 s), then a slow drift up through the loot
    drift = tt / (CUE['s02_cash'] - CUE['s02_b2'] - 0.6)
    p = _milo_pose(g)
    p['arm_l'] = (180, 6)
    p['face'] = 'smile_big'
    p['head_pitch'] = -22
    hc = A.head_center('milo_pack', p)
    cam0 = {'pos': (hc[0] + 1.0, hc[1] - 0.6, hc[2] + 14.2), 'target': (hc[0] - 0.15, hc[1] + 0.3, hc[2])}
    lc = W['loot_center']
    pos = lerp(cam0['pos'], (hc[0] - 1.0, hc[1] + 6.0, hc[2] + 14.0), u)
    pos = add(pos, (0, 10.0 * smooth(drift), 0))
    tgt = lerp(cam0['target'], add(lc, (0, 4, 0)), u)
    tgt = add(tgt, (0, 4.0 * drift, 0))
    cam = {'pos': pos, 'target': tgt, 'fov': lerp(32, 54, u)}
    items = list(T.town_items()) + Wd.town_sky(mansion=False, layers=(0, 1))
    items += A.avatar_items('milo_pack', p) + _kevin_pack('milo_pack', p, g)[0]
    items += P.loot_field(21, lc, W['loot_size'], 34, g)
    items += P.loot_field(5, (lc[0] + 2.0, 37.0, -8.0), (26, 10, 6), 10, g)       # a few pieces closer to the lens
    ov = []
    if tt < 0.5:
        ov.append({'kind': 'fx', 'name': 'speed', 'xy': (540, 960), 't': tt, 'dir': 'down',
                   'strength': math.sin(math.pi * tt / 0.5)})
    fr = {'cam': cam, 'items': items, **look('day', center=MY, radius=30), 'overlay': ov}
    return dbg(fr, u=u)


HEROES = {
    'cash': dict(cue='s02_cash', prop='cash', width=1.3, color=(140, 255, 160)),
    'diamond': dict(cue='s02_diamonds', prop='diamond', width=1.0, color=(150, 230, 255)),
    'chest': dict(cue='s02_chests', prop='chest', width=1.6, color=(255, 220, 120)),
}


def _s02_hero(g, key):
    h = HEROES[key]
    tb = g - CUE[h['cue']]
    lc = W['loot_center']
    side = {'cash': -1, 'diamond': 1, 'chest': 0}[key]
    cam_pos = add(lc, (6.0 * side, -3.0 + 1.5 * abs(side), 26.0))
    D = 6.5                                   # hero distance from the camera
    fov = 40.0
    vis_w = 2 * math.tan(math.radians(fov / 2)) * D * 1080 / 1920
    s = 0.42 * vis_w / h['width']
    hero = add(cam_pos, (0.0, -0.45, -D))
    # punch-in: fov 1.25x -> 1 with overshoot
    cam = {'pos': cam_pos, 'target': add(hero, (0, 0.45 + 0.0, 0)), 'fov': fov * lerp(1.25, 1.0, overshoot(tb / 0.12))}
    cam['target'] = add(cam_pos, (0, 0.0, -10))
    spin = 25 + 160 * tb
    items = P.loot_field(21, lc, W['loot_size'], 22, g) + Wd.town_sky(mansion=False, layers=(1,))
    if key == 'cash':
        M = None
        items += P.prop('cash', pos=add(hero, (0, -0.25 * s, 0)), rot=(spin, 18, 8), scale=s)
    elif key == 'diamond':
        items += P.prop('diamond', pos=hero, rot=(spin, 12, 0), scale=s, size=1.0)
        items.append(P.glow(hero, 1.1 * s, (120, 220, 255), strength=0.35))
    else:
        items += P.prop('chest', pos=add(hero, (0, -0.55 * s, 0)), rot=(-20 + 50 * tb, 10, 0), scale=s,
                        open=clamp((tb - 0.25) / 0.3) * 0.7, glow=True)
    gp = px(cam, add(hero, (0.25 * s, 0.25 * s, 0.3)))
    ov = [{'kind': 'fx', 'name': 'sparkle', 'xy': gp, 't': tb, 'size': 120, 'n': 3},
          {'kind': 'fx', 'name': 'pop', 'xy': px(cam, hero), 't': tb, 'size': 260}]
    fr = {'cam': cam, 'items': items, **look('day', shadows=None), 'overlay': ov}
    a = px(cam, add(hero, (-0.5 * h['width'] * s, 0, 0)))
    b = px(cam, add(hero, (0.5 * h['width'] * s, 0, 0)))
    return dbg(fr, hero=px(cam, hero), hero_w=round(b[0] - a[0]))


L3 = (38.0, 0.0, -4.0)      # town3's lawn (pink house lot)
UP_H = 3.0


def _s02_lawn(g):
    """b3 + b4: town3 lies -> pops up 3 units on s02_up; tells the truth -> drops, lands on s02_down."""
    t = g - CUE['s02_b3']
    tu = g - CUE['s02_up']
    td = g - CUE['s02_down']
    tb4 = g - CUE['s02_b4']
    p = {'pos': L3, 'yaw': 32, 'face': 'talk', 'boots': None, 'blink': blink_at(t, 2.9, 1.0)}
    lift, sq = 0.0, 1.0
    ov = []
    if tu < 0:
        # says the lie: mouth flapping; anticipation squat in the last 0.15 s
        p['mouth'] = 0.25 + 0.6 * abs(math.sin(t * 10))
        p['face'] = 'talk'
        sq = 1.0 - 0.08 * smooth((tu + 0.15) / 0.15)
        p['arm_l'] = (10, 10)
        p['arm_r'] = (10, 10)
    elif tb4 < 0:
        k = ease_out(tu / 0.22)
        lift = UP_H * k + 0.12 * math.sin((tu - 0.22) * 4.0) * (tu > 0.22)
        sq = 1.0 + 0.08 * spring(tu, 3, 6)
        p['face'] = 'smile_big' if tu > 0.15 else 'shocked'
        p['arm_l'] = (lerp(10, 130, overshoot(tu / 0.15)), 30)
        p['arm_r'] = (lerp(10, 130, overshoot(tu / 0.15)), 30)
        p['glow'] = 0.4
    elif td < 0:
        # tells the truth: hangs, then falls (ease-in) to land exactly on s02_down
        fall = 0.26
        hang = UP_H + 0.12 * math.sin((CUE['s02_b4'] - CUE['s02_up'] - 0.22) * 4.0)
        k = ease_in(clamp((td + fall) / fall))
        lift = lerp(hang, 0.0, k)
        p['face'] = 'talk' if td < -fall else 'shocked'
        p['mouth'] = 0.25 + 0.6 * abs(math.sin(t * 10))
        p['arm_l'] = (lerp(130, 170, k), 25)
        p['arm_r'] = (lerp(130, 170, k), 25)
    else:
        sq = 0.92 if td < 3 * F else 1.0 - 0.08 * spring(td - 3 * F, 2.5, 7) * 0.5
        p['face'] = 'stunned'
        p['arm_l'] = (lerp(170, 8, overshoot(td / 0.15)), 20)
        p['arm_r'] = (lerp(170, 8, overshoot(td / 0.15)), 20)
    p['lift'] = lift
    p['squash'] = sq
    items = list(T.town_items()) + Wd.town_sky(mansion=False, layers=(0,))
    items += A.avatar_items('town3', p)
    items.append(blob_shadow(L3, 1.25 - 0.12 * lift, 0.45 - 0.06 * lift))
    follow = 0.85 * lift
    cam = {'pos': (L3[0] + 7.5, 3.8 + follow, L3[2] + 13.0 - 0.3 * t), 'target': (L3[0] + 0.3, 3.4 + follow, L3[2]), 'fov': 42}
    if td >= 0:
        cam['fov'] = 42 - 7 * smooth((td - 0.2) / 0.6)
        cam = shake(cam, td, amp=0.12, dur=0.25)
        items += P.puff(add(L3, (0.6, 0.1, 0.6)), 1.4, td) + P.puff(add(L3, (-0.7, 0.1, 0.3)), 1.2, td)
        ov.append({'kind': 'fx', 'name': 'dust', 'xy': px(cam, L3), 't': td, 'size': 200})
    feet = px(cam, (L3[0], lift, L3[2]))
    if 0 <= tu and tb4 < 0:
        ov.append({'kind': 'fx', 'name': 'lift', 'xy': feet, 't': tu, 'w': 240, 'strength': 1.0})
    if tb4 >= 0 and td < 0.2:
        ov.append({'kind': 'fx', 'name': 'gravity', 'xy': (feet[0], feet[1] - 380), 't': tb4, 'w': 260,
                   'strength': 1.0 if td < 0 else 1 - td / 0.2})
    fr = {'cam': cam, 'items': items, **look('day', center=L3, radius=22), 'overlay': ov}
    fc, fh = face_px(cam, 'town3', p)
    return dbg(fr, face=fc, face_h=fh, feet=feet, ground=px(cam, L3))


def s02(t, g):
    if g < CUE['s02_b2']:
        return _s02_b1(g)
    if g < CUE['s02_cash']:
        return _s02_tilt(g)
    if g < CUE['s02_diamonds']:
        return _s02_hero(g, 'cash')
    if g < CUE['s02_chests']:
        return _s02_hero(g, 'diamond')
    if g < CUE['s02_b3']:
        return _s02_hero(g, 'chest')
    return _s02_lawn(g)



# ====================================================================== S03
MB = TOWN['mailboxes'][1]
RG = TOWN['rings'][1]
P4 = (-15.3, 0.0, -6.0)
P5 = (-11.3, 0.0, -6.4)


def _stomp(g, cue):
    """leg forward angle for a stomp landing on CUE[cue]: lift 0.28 s before, slam down on the cue."""
    u = g - CUE[cue]
    if u < -0.30 or u > 0.15:
        return 0.0
    if u < 0:
        k = (u + 0.30) / 0.30
        return 38 * math.sin(math.pi * min(1.0, k * 1.15)) if k < 0.87 else 38 * (1 - (k - 0.87) / 0.13) * 0.5
    return 0.0


def _s03_pair(g, float_k, night=False, chat=True, wave=False):
    """town4 + town5 tied to mailbox 1. float_k 0..1 -> 1 unit up at the rope's length."""
    t = g - CUE['s03_b1']
    items = []
    poses = []
    for i, (st, pos, yaw) in enumerate((('town4', P4, 28), ('town5', P5, -28))):
        p = {'pos': pos, 'yaw': yaw, 'face': 'talk', 'blink': blink_at(t, 2.8, 0.7 * i)}
        p = A.float_idle(p, t + 1.3 * i) if float_k > 0 else p
        p['lift'] = float_k * (1.0 + (0.08 * math.sin(t * 2.2 + i) if float_k >= 1 else 0)) + (p.get('lift', 0) * float_k)
        talking = (int((t * 1.25) + i) % 2 == 0)
        if chat:
            p['face'] = 'talk' if talking else 'smile_big'
            p['mouth'] = 0.3 + 0.55 * abs(math.sin(t * 9 + i)) if talking else 0.6
            p['arm_r' if i == 0 else 'arm_l'] = (35 + (25 * abs(math.sin(t * 3)) if talking else 0), 18)
        if wave:
            p['head_pitch'] = -24
            p['face'] = 'happy'
            p['look'] = (0, 0.7)
            p = A.wave(p, t + 0.3 * i, 'r' if i == 0 else 'l', speed=1.6)
        poses.append((st, p))
        items += A.avatar_items(st, p)
        items += P.rope(RG, A.ring_point(st, p, 'r' if i == 0 else 'l'), sag=0.6 * (1 - float_k) + 0.02)
        items.append(blob_shadow(pos, 1.1, 0.3 * float_k))
    return items, poses


def _s03_b1(g):
    t = g - CUE['s03_b1']
    tilt_t0 = CUE['s03_clank2'] + 0.45          # start the tilt up after the second clank has read
    if g < tilt_t0:
        p4 = {'pos': P4, 'yaw': 28, 'face': 'talk'}
        p4['leg_l'] = (_stomp(g, 's03_clank1'), 0)
        p4['leg_r'] = (_stomp(g, 's03_clank2'), 0)
        p5 = {'pos': P5, 'yaw': -28}
        items = list(T.town_items()) + Wd.town_sky(mansion=False, layers=(0,))
        items += A.avatar_items('town4', p4) + A.avatar_items('town5', p5)
        items += P.rope(RG, A.ring_point('town4', p4, 'r'), sag=0.35)
        items += P.rope(RG, A.ring_point('town5', p5, 'r'), sag=0.35)
        cam = {'pos': (P4[0] - 3.2, 0.6, P4[2] + 8.6 - 0.35 * t), 'target': (P4[0] + 0.1, 1.6, P4[2]), 'fov': 34}
        ov = []
        for cue, side in (('s03_clank1', 'l'), ('s03_clank2', 'r')):
            u = g - CUE[cue]
            if u >= 0:
                cam = shake(cam, u, amp=0.06, dur=0.2, seed=1.0 if side == 'r' else 0.0)
                fp = A.foot_matrix('town4', p4, side)[:3, 3]
                if u < 0.6:
                    ov.append({'kind': 'fx', 'name': 'dust', 'xy': px(cam, fp), 't': u, 'size': 170})
                    ov.append({'kind': 'fx', 'name': 'shock', 'xy': px(cam, tuple(fp)), 't': u, 'size': 200, 'flat': 0.35})
        fr = {'cam': cam, 'items': items, **look('day', center=P4, radius=14), 'overlay': ov}
        return dbg(fr, boot_l=px(cam, A.foot_matrix('town4', p4, 'l')[:3, 3]), ring=px(cam, RG))
    u = g - tilt_t0
    k = smooth(u / 0.55)
    fk = smooth((u - 0.1) / 0.9)
    items, poses = _s03_pair(g, fk)
    items += list(T.town_items()) + Wd.town_sky(mansion=False, layers=(0, 1))
    mid = lerp(P4, P5, 0.5)
    c0 = {'pos': (P4[0] - 3.2, 0.6, P4[2] + 8.15), 'target': (P4[0] + 0.1, 1.6, P4[2])}
    c1 = {'pos': (mid[0] + 0.5, 2.2, mid[2] + 16.5 - 0.6 * u), 'target': (mid[0] + 0.2, 4.6, mid[2]), }
    cam = {'pos': lerp(c0['pos'], c1['pos'], k), 'target': lerp(c0['target'], c1['target'], k), 'fov': 44}
    fr = {'cam': cam, 'items': items, **look('day', center=mid, radius=18), 'overlay': []}
    f4 = face_px(cam, *poses[0]); f5 = face_px(cam, *poses[1])
    return dbg(fr, f4=f4, f5=f5)


NB = TOWN['neighbor_lawn']


def _slipper_pos(g, side):
    """Slippers: under his feet before launch; kicked loose and tumbling on the grass after."""
    u = g - CUE['s03_launch']
    sx = -0.5 if side == 'l' else 0.5
    base = add(NB, (sx, 0.0, 0.05))
    if u < 0:
        return base, (0, 0, 0)
    # hop up and spin, bounce, settle
    hop = 1.1 * math.exp(-3.0 * u) * abs(math.sin(7.0 * u + 0.4)) if side == 'l' else 0.8 * math.exp(-3.4 * u) * abs(math.sin(8.0 * u + 0.2))
    drift = (sx * 0.45 * (1 - math.exp(-3 * u)), hop, 0.7 * (1 - math.exp(-3 * u)))
    spin = (1 if side == 'l' else -1) * 520 * (1 - math.exp(-2.2 * u))
    tumble = 200 * (1 - math.exp(-2.5 * u)) * (1 if side == 'r' else -1)
    return add(base, drift), (spin, tumble * 0.4, tumble)


def _s03_b2(g):
    t = g - CUE['s03_b2']
    u = g - CUE['s03_launch']
    p = {'pos': NB, 'yaw': 8, 'face': 'smug', 'blink': blink_at(t, 2.4, 0.5)}
    lift = 0.2
    ov = []
    if u < -0.18:
        # says something smug: talk flaps, one hand gesturing
        p['face'] = 'talk' if t < 0.55 else 'smug'
        p['mouth'] = 0.3 + 0.5 * abs(math.sin(t * 9))
        p['arm_r'] = (55 + 15 * math.sin(t * 4), 25)
        p['arm_l'] = (8, 8)
        p['head_yaw'] = 6 * math.sin(t * 1.8)
    elif u < 0:
        k = (u + 0.18) / 0.18                    # anticipation: squash down
        p['squash'] = 1.0 - 0.1 * smooth(k)
        p['face'] = 'shocked'
        p['arm_r'] = (lerp(60, -20, k), 25)
        p['arm_l'] = (lerp(8, -20, k), 25)
    else:
        lift = 0.2 + 60.0 * u * u + 14.0 * u      # rockets straight up out of frame
        p = A.rocket_up(p, u, fist=True)
        p['face'] = 'shocked'
        p['squash'] = 1.0 + 0.15 * math.exp(-8 * u)
    p['lift'] = lift
    items = list(T.town_items()) + Wd.town_sky(mansion=False, layers=(0,))
    if lift < 40:
        items += A.avatar_items('neighbor', p)
    for side in ('l', 'r'):
        sp, sr = _slipper_pos(g, side)
        items += P.prop('slipper', pos=sp, rot=(p['yaw'] + sr[0], sr[1], sr[2]))
    items.append(blob_shadow(NB, max(0.2, 1.3 - 0.08 * lift), max(0.0, 0.42 - 0.04 * lift)))
    cam = {'pos': (NB[0] + 2.0, 3.6, NB[2] + 13.5 - 0.5 * t), 'target': (NB[0] + 0.3, 4.4, NB[2]), 'fov': 40}
    if u > 0.25:
        # settle down onto the abandoned slippers still spinning on the grass
        k = smooth((u - 0.25) / 0.35)
        cam['pos'] = lerp(cam['pos'], (NB[0] + 1.0, 1.9, NB[2] + 7.0), k)
        cam['target'] = lerp(cam['target'], (NB[0] + 0.1, 0.9, NB[2] + 0.4), k)
    if u >= 0:
        cam = shake(cam, u, amp=0.12, dur=0.3)
        items += P.puff(add(NB, (0, 0.2, 0.3)), 2.2, u) + P.puff(add(NB, (0.9, 0.1, 0)), 1.5, u * 1.1)
        ov.append({'kind': 'fx', 'name': 'speed', 'xy': (540, 960), 't': u, 'dir': 'up', 'strength': max(0.0, 1 - u / 0.7)})
        ov.append({'kind': 'fx', 'name': 'dust', 'xy': px(cam, NB), 't': u, 'size': 220})
        ov.append({'kind': 'fx', 'name': 'lift', 'xy': px(cam, (NB[0], lift, NB[2])), 't': u, 'w': 260})
    fr = {'cam': cam, 'items': items, **look('day', center=NB, radius=18), 'overlay': ov}
    fc, fh = face_px(cam, 'neighbor', p)
    return dbg(fr, face=fc, face_h=fh)


MOON, MOON_R = W['moon_night']


def _moon_cam(k_zoom, g, kd=None):
    """Camera that frames the town pair (k=0) or the moon (k=1). kd = direction blend (leads the zoom)."""
    mid = lerp(P4, P5, 0.5)
    c0 = {'pos': (mid[0] - 1.0, 1.0, mid[2] + 22.0), 'target': (mid[0], 4.8, mid[2]), 'fov': 50}
    c1pos = (mid[0] - 1.0, 1.0, mid[2] + 22.0)
    c1 = {'pos': c1pos, 'target': add(MOON, (0, 4.0, 0)), 'fov': 17}
    k = k_zoom if kd is None else kd
    tgt_dir0 = np.array(c0['target']) - np.array(c0['pos'])
    tgt_dir1 = np.array(c1['target']) - np.array(c1['pos'])
    tgt_dir0 /= np.linalg.norm(tgt_dir0)
    tgt_dir1 /= np.linalg.norm(tgt_dir1)
    d = tgt_dir0 * (1 - k) + tgt_dir1 * k
    d /= np.linalg.norm(d)
    pos = lerp(c0['pos'], c1['pos'], k)
    return {'pos': pos, 'target': add(pos, tuple(d * 50)), 'fov': math.exp(lerp(math.log(50), math.log(17), k_zoom))}


def _s03_b3(g):
    t = g - CUE['s03_b3']
    t_whip = 0.62
    kr = (t - t_whip) / 0.3
    k = smooth(kr) ** 1.4
    cam = _moon_cam(k, g, kd=smooth(kr * 1.5))
    if kr >= 1:
        k = 1.0
    if k >= 1:
        cam['fov'] = 17 - 1.0 * (t - t_whip - 0.28)
    # the tiny neighbour drifts across the lit disc: placed between the camera and the moon
    dvec = np.array(cam['pos']) - np.array(MOON)
    dvec /= np.linalg.norm(dvec)
    side = np.cross(dvec, (0, 1, 0)); side /= np.linalg.norm(side)
    upv = np.cross(side, dvec)
    dr = t - t_whip
    npos = tuple(np.array(MOON) + dvec * MOON_R * 1.6 + side * (-11.0 + 7.0 * dr) + upv * (-8.0 + 0.6 * math.sin(dr * 2)))
    pn = {'pos': npos, 'yaw': 10, 'face': 'happy', 'roll': 8 * math.sin(dr * 1.3), 'pitch': 0}
    pn = A.float_idle(pn, dr)
    pn = A.wave(pn, dr, 'r', speed=1.4)
    items = S.moon_items(MOON, MOON_R, phase='full') + A.avatar_items('neighbor', pn)
    ov = []
    if k < 1:
        its, poses = _s03_pair(g, 1.0, night=True, chat=False, wave=True)
        items += its + list(T.town_items(time='night'))
    if 0 < k < 1:
        ov.append({'kind': 'fx', 'name': 'speed', 'xy': (540, 1000), 't': t - t_whip, 'dir': 'radial', 'strength': math.sin(math.pi * k)})
    tw = g - CUE['s03_twinkle']
    if tw >= 0:
        hp = px(cam, A.head_top('neighbor', pn))
        ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': (hp[0] + 40, hp[1] - 20), 't': tw, 'size': 110, 'n': 3})
        items += P.sparkle(add(A.head_top('neighbor', pn), (1.5, 0.5, 1)), 5.0, tw)
    fr = {'cam': cam, 'items': items, **look('night', center=P4, radius=20), 'overlay': ov}
    fr['sky'] = dict(fr['sky'], twinkle_t=g)
    fc, fh = face_px(cam, 'neighbor', pn)
    hb = px(cam, add(npos, (0, 5.2, 0))); fb = px(cam, npos)
    return dbg(fr, k=k, nb_face=fc, nb_h=round(fb[1] - hb[1]), moon=px(cam, MOON))


def s03(t, g):
    if g < CUE['s03_b2']:
        return _s03_b1(g)
    if g < CUE['s03_b3']:
        return _s03_b2(g)
    return _s03_b3(g)



# ====================================================================== S04
GS = TOWN['grandma_stand']
GB = TOWN['grandma_bucket']
RAIN_N = 24
RAIN_DT = 0.05           # seconds between pieces
RAIN_H = 7.0             # spawn height above the bucket rim
RIM = 1.15


def _grandma_pose(g):
    t = g - CUE['s04_b1']
    p = A.arms_crossed({'pos': GS, 'yaw': 18, 'face': 'stern', 'head_pitch': -16, 'look': (0.05, 0.75),
                        'blink': 0.0})
    p['lift'] = 0.025 * math.sin(t * 2.0)        # breathing
    return p


def _fill(g):
    return clamp((g - CUE['s04_coinrain'] - 0.5) / (CUE['s04_b3'] - CUE['s04_coinrain'] - 0.6))


def _rain_items(g):
    """Coins + cash falling straight down in a narrow column into the bucket, each wobbling nervously."""
    u = g - CUE['s04_coinrain']
    items = []
    if u < 0:
        return items
    for i in range(RAIN_N):
        ti = u - i * RAIN_DT
        if ti < 0:
            break
        # fall: start slow (nervous), accelerate
        y = RIM + RAIN_H - 0.5 * 30.0 * ti * ti - 2.0 * ti
        if y < RIM + 0.1:
            continue
        ph = i * 1.7
        wob = 18 * math.sin(ti * 26 + ph)            # nervous wobble
        jx = 0.18 * math.sin(i * 2.3) + 0.04 * math.sin(ti * 30 + ph)
        jz = 0.18 * math.cos(i * 1.9)
        pos = (GB[0] + jx, y, GB[2] + jz)
        if i % 3 == 2:
            items += P.prop('cash', pos=pos, rot=(i * 47 % 360, wob, wob * 0.5), scale=0.6)
        else:
            items += P.prop('coin', pos=pos, rot=(i * 31 % 360 + 20 * math.sin(ti * 9), 10 + wob, wob), scale=0.75)
    return items


def _s04_set(g, bucket=True, extra=()):
    items = list(T.town_items()) + Wd.town_sky(mansion=False, layers=(1, 2))
    p = _grandma_pose(g)
    items += A.avatar_items('grandma', p)
    if bucket:
        items += P.prop('bucket', pos=GB, rot=(-20, 0, 0), fill=_fill(g))
    return items + list(extra), p


def _s04_b1(g):
    t = g - CUE['s04_b1'] + (CUE['s04_b1'] - CUT['S04'][0])
    items, p = _s04_set(g)
    hc = A.head_center('grandma', p)
    cam = {'pos': (GS[0] + 2.6 - 0.3 * t, 0.9, GS[2] + 6.6 - 0.35 * t), 'target': (hc[0] + 0.0, hc[1] + 0.35, hc[2]), 'fov': 50}
    fr = {'cam': cam, 'items': items, **look('day', center=GS, radius=14), 'overlay': []}
    fc, fh = face_px(cam, 'grandma', p)
    return dbg(fr, face=fc, face_h=fh)


def _s04_ecu(g):
    """b2 first ~1.1 s: slow deadpan push-in to an extreme close-up of glasses and eyes."""
    t = g - CUE['s04_b2']
    items, p = _s04_set(g, bucket=False)
    hc = A.head_center('grandma', p)
    # face normal (yaw 18, pitched up): camera in front of the face, slightly below
    yaw = math.radians(18)
    fwd = (math.sin(yaw), 0.0, math.cos(yaw))
    d = lerp(4.6, 3.3, smooth(t / 1.2))
    cam = {'pos': add(hc, (fwd[0] * d, -0.35 * d / 4.2 + 0.0, fwd[2] * d)), 'target': add(hc, (0, 0.18, 0)), 'fov': 40}
    fr = {'cam': cam, 'items': items, **look('day', center=GS, radius=10), 'overlay': []}
    fc, fh = face_px(cam, 'grandma', p)
    return dbg(fr, face=fc, face_h=fh)


S04_WIDE = 1.15     # seconds after s04_b2: cut to the wide (coin rain starts on s04_coinrain)


def _s04_wide(g):
    t = g - CUE['s04_b2'] - S04_WIDE
    items, p = _s04_set(g, extra=_rain_items(g))
    mid = lerp(GS, GB, 0.5)
    cam = {'pos': (-16.2 - 0.15 * t, 7.6 - 0.3 * t, -22.6 - 0.2 * t), 'target': (-19.2, 3.8, -29.6), 'fov': 66 - 2.0 * t}
    ov = []
    u = g - CUE['s04_coinrain']
    if u > 0.3:
        rim = px(cam, (GB[0], RIM + 0.2, GB[2]))
        ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': rim, 't': u, 'size': 90, 'n': 3})
    fr = {'cam': cam, 'items': items, **look('day', center=mid, radius=16), 'overlay': ov}
    fc, fh = face_px(cam, 'grandma', p)
    return dbg(fr, face=fc, face_h=fh, bucket=px(cam, GB), top=px(cam, (GB[0], RIM + RAIN_H, GB[2])))


CHEST_H = 22.0
CHEST_SPOT = (GS[0] - 1.25, 0.0, GS[2] + 1.9)
S04_CHEST_CUT = 0.6      # seconds after s04_b3: cut from the trembling chest to grandma


def _chest_y(g):
    u = g - CUE['s04_chest']
    fall = 0.45
    if u >= 0:
        return 0.0
    k = clamp((u + fall) / fall)
    return CHEST_H * (1 - k * k)


def _s04_b3(g):
    t = g - CUE['s04_b3']
    u = g - CUE['s04_chest']
    if t < S04_CHEST_CUT:
        # the chest high above, trembling, then it lets go and drops out of frame
        cy = _chest_y(g)
        tr = 4 * math.sin(t * 60) * smooth(t / 0.15) * (1.0 if cy >= CHEST_H - 0.01 else 0.3)
        items = P.prop('chest', pos=add(CHEST_SPOT, (0.04 * math.sin(t * 71), cy, 0)), rot=(20, tr * 0.5, tr), glow=False)
        items += Wd.town_sky(mansion=False, layers=(0, 1)) + list(T.town_items())
        c0 = add(CHEST_SPOT, (0, CHEST_H + 0.8, 0))
        c = add(CHEST_SPOT, (0, cy + 0.8, 0))
        cam = {'pos': add(c0, (3.0, -6.0, 9.0)), 'target': add(c0, (0, 1.6, 0)), 'fov': 40 - 4 * t}
        ov = [{'kind': 'fx', 'name': 'sweatdrops', 'xy': px(cam, add(c, (0.9, 0.6, 0))), 't': (t % 0.5), 'size': 90}]
        fr = {'cam': cam, 'items': items, **look('day', shadows=None), 'overlay': ov}
        return dbg(fr, chest=px(cam, c))
    tt = t - S04_CHEST_CUT
    cy = _chest_y(g)
    sq = 1.0
    if u >= 0:
        sq = 1.0 - 0.12 * spring(u, 3.0, 7.0)
    chest = P.prop('chest', pos=add(CHEST_SPOT, (0, 0, 0)), rot=(20, 0, 0),
                   scale=(1.0 / math.sqrt(sq), sq, 1.0 / math.sqrt(sq))) if u >= 0 else \
        P.prop('chest', pos=add(CHEST_SPOT, (0, cy, 0)), rot=(20, 0, 3 * math.sin(g * 40)))
    items, p = _s04_set(g, extra=chest)
    hc = A.head_center('grandma', p)
    # medium low (chest lands at her feet), then push in to her deadpan close-up
    push = smooth((u - 0.2) / 0.45) if u > 0.2 else 0.0
    c0 = {'pos': (GS[0] + 1.2 - 0.2 * tt, 2.6, GS[2] + 7.8), 'target': (GS[0] - 0.8, 3.5, GS[2])}
    c1 = {'pos': (hc[0] + 1.5, hc[1] + 1.2, hc[2] + 6.6), 'target': add(hc, (0, 0.05, 0))}
    cam = {'pos': lerp(c0['pos'], c1['pos'], push), 'target': lerp(c0['target'], c1['target'], push), 'fov': 78 - 38 * push}
    ov = []
    if u >= 0:
        cam = shake(cam, u, amp=0.10, dur=0.25)
        if u < 0.7:
            ov.append({'kind': 'fx', 'name': 'dust', 'xy': px(cam, CHEST_SPOT), 't': u, 'size': 240})
            items += P.puff(add(CHEST_SPOT, (0.9, 0.1, 0.4)), 1.6, u) + P.puff(add(CHEST_SPOT, (-0.9, 0.1, 0.2)), 1.4, u)
    if u < 0:
        items.append(blob_shadow(CHEST_SPOT, 1.1, 0.15 + 0.3 * (1 - cy / CHEST_H)))
    gl = g - (CUE['s04_chest'] + 0.3)
    if gl >= 0:
        yw = math.radians(18)
        lens = add(hc, (0.24 * math.cos(yw) + 0.64 * math.sin(yw), 0.20, -0.24 * math.sin(yw) + 0.64 * math.cos(yw)))
        gp = px(cam, lens)
        ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': gp, 't': gl, 'size': 110, 'n': 1})
        items += P.sparkle(lens, 0.9, gl)
    fr = {'cam': cam, 'items': items, **look('day', center=GS, radius=14), 'overlay': ov}
    fc, fh = face_px(cam, 'grandma', p)
    return dbg(fr, face=fc, face_h=fh, chest=px(cam, add(CHEST_SPOT, (0, cy, 0))))


def s04(t, g):
    if g < CUE['s04_b2']:
        return _s04_b1(g)
    if g < CUE['s04_b2'] + S04_WIDE:
        return _s04_ecu(g)
    if g < CUE['s04_b3']:
        return _s04_wide(g)
    return _s04_b3(g)


SHOTS = {'S01': s01, 'S02': s02, 'S03': s03, 'S04': s04}
