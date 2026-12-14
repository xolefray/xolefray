"""shots_d.py - ACT D, the PAYOFF: S08 (Kevin trips into the rusty chest), S09 (POP: the Pirate Token),
S10 (the emptied item shop, the cover frame).  Owner: ANIMATOR D.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  No state, no randomness.
"""
import math

from timing import CUT, CUE, FPS
from world import look
import avatar as A
import props as P
import props_pt as PT            # MUST be imported before any avatar holds a pickaxe (registers the names)
import props_misc as PM
import creatures as C
import set_town as T
import set_storm as ST
import set_shop as SH
from engine import project

F = 1.0 / FPS
STORM = ST.STORM
SHOP = SH.SHOP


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


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def snap(t, dur=4 * F, over=0.12, settle=0.3):
    """0 before t=0 -> 1 over `dur` with an overshoot of `over`, settling over `settle` s (pose / zoom snaps)."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return (1 + over) * (1 - (1 - u) ** 2)
    u = (t - dur) / settle
    if u >= 1:
        return 1.0
    return 1 + over * (1 - u) ** 2 * math.cos(math.pi * 1.5 * u)


def shake(cam, t, amp=0.15, dur=0.25, freq=22.0, seed=0.0):
    if t < 0 or t > dur:
        return cam
    k = (1 - t / dur) ** 2 * amp
    dx = k * math.sin(2 * math.pi * freq * t + seed)
    dy = k * math.sin(2 * math.pi * freq * 1.3 * t + 1.7 + seed)
    c = dict(cam)
    c['pos'] = add(cam['pos'], (dx, dy, 0))
    c['target'] = add(cam['target'], (dx, dy, 0))
    return c


def blink(t, at, dur=0.18):
    """one blink starting at time `at` (same clock as t)."""
    u = t - at
    if 0 <= u < dur:
        return math.sin(math.pi * u / dur)
    return 0.0


def slow_blink(t, at, dur=0.6):
    """Kevin's slow blink: lids close over dur*0.4, hold, open."""
    u = (t - at) / dur
    if u < 0 or u >= 1:
        return 0.0
    if u < 0.35:
        return smooth(u / 0.35)
    if u < 0.6:
        return 1.0
    return 1 - smooth((u - 0.6) / 0.4)


def cam_lerp(a, b, k):
    return {'pos': lerp(a['pos'], b['pos'], k), 'target': lerp(a['target'], b['target'], k),
            'fov': lerp(a['fov'], b['fov'], k)}


def zoom(cam, k):
    """fov multiplied by (1 - k) (k > 0 = punch in)."""
    c = dict(cam)
    c['fov'] = cam['fov'] * (1 - k)
    return c


def face_px(cam, style, pose):
    """(head centre px, 'face' height px = 2 x (head_top - head_centre) like the director's lookdev, hair-top y)."""
    hc = A.head_center(style, pose)
    ht = A.head_top(style, pose)
    a = project(cam, hc)
    b = project(cam, ht)
    return (round(a[0]), round(a[1])), round(abs(a[1] - b[1]) * 2), round(b[1])


def kevin_px(cam, kp):
    """(head centre px, width px of the shell+head silhouette, head y px)."""
    pos = kp['pos']; yaw = math.radians(kp.get('yaw', 0.0))
    cy, sy = math.cos(yaw), math.sin(yaw)
    xs = []
    for lx, ly, lz in [(-1.15, 0.2, -1.2), (1.15, 0.2, -1.2), (-1.15, 0.2, 1.2), (1.15, 0.2, 1.2),
                       (-1.0, 1.4, 0), (1.0, 1.4, 0), (0, 0.9, 2.1)]:
        w = (pos[0] + lx * cy + lz * sy, pos[1] + ly, pos[2] - lx * sy + lz * cy)
        xs.append(project(cam, w)[0])
    h = project(cam, C.turtle_head(kp))
    return (round(h[0]), round(h[1])), round(max(xs) - min(xs))


def tw_look(center, radius=22, gold=0.0):
    """twilight look; gold 0..1 warms the key light + bloom (the token pop lighting Kevin / Milo)."""
    lk = look('twilight', center=center, radius=radius)
    if gold > 0:
        li = dict(lk['light'])
        li['color'] = lerp(li['color'], (255, 214, 120), gold)
        li['key'] = li['key'] + 0.35 * gold
        li['ambient_color'] = lerp(li['ambient_color'], (255, 220, 170), 0.6 * gold)
        po = dict(lk['post'])
        po['bloom'] = po['bloom'] + 0.25 * gold
        lk = dict(lk, light=li, post=po)
    return lk


# ====================================================================================================
# ACT D geography (storm edge, twilight).  Re-staged from the storm agent's alley so that Kevin waddles
# up the ROAD toward the kerb (heading +Z) and the camera sits ahead of him on the far-side front lawn,
# looking back toward +X/-Z: Kevin's face reads 3/4-front, the rusty chest sits screen-right of him, the
# purple wall fills the background, Milo stands behind him on the road.
# ====================================================================================================
CHEST = STORM['alley']                 # (32.99, 0.08, 13.15)  rusty chest origin (sidewalk)
CHEST_YAW = 196.0                      # front (lock) faces the road / Kevin's approach
TRASH = (34.1, 0.08, 13.0)          # moved a little: behind the chest from the S08/S09 lens
KERB_Z = 11.0                          # road kerb face (top y 0.22), sidewalk z 11.3..13.5 (y 0.08)
KEV_YAW = 12.0                         # heading (+Z, a little +X): up the road onto the kerb, into the chest
KEV_HEAD_YAW = -34.0                   # blank stare turned toward the lens
KEV_SPEED = 0.62                       # slow turtle waddle (units / s)
BONK_PITCH = 22.0
LURCH = 25.0                           # front-up kick on the trip (deg)
KEV_D = 0.9                            # distance he still slides from the trip to the bonk
MILO_S08 = (29.5, 0.0, 6.9)
MILO_S08_YAW = 17.0

S08_A, S08_B = CUT['S08']
S09_A, S09_B = CUT['S09']
S10_A, S10_B = CUT['S10']
BONK = CUE['s08_bonk']
TRIP = CUE['s08_trip']
POP = CUE['sfx_s09_pop']
STILL = BONK + 0.15                    # from here to the cut nothing moves
FREEZE_LEN = S08_B - STILL             # storm time is held during the dead-still beat
_HD = (math.sin(math.radians(KEV_YAW)), math.cos(math.radians(KEV_YAW)))


def _bonk_pose(pos):
    return {'pos': pos, 'yaw': KEV_YAW, 'pitch': BONK_PITCH, 'head_yaw': KEV_HEAD_YAW + 8, 'head_pitch': 6.0}


def _solve_hit():
    """Kevin's pos at the bonk: his head centre sits against the chest's front-left (camera side)."""
    cy = math.radians(CHEST_YAW)
    n = (math.sin(cy), math.cos(cy))                      # chest front normal
    r = (math.cos(cy), -math.sin(cy))                     # chest local +X
    tgt = (CHEST[0] + 0.78 * n[0] + 0.55 * r[0], CHEST[2] + 0.78 * n[1] + 0.55 * r[1])
    pos = [tgt[0], 0.24, tgt[1] - 2.0]
    for _ in range(8):
        h = C.turtle_head(_bonk_pose(tuple(pos)))
        pos[0] += tgt[0] - h[0]; pos[2] += tgt[1] - h[2]
    return tuple(pos)


KEV_HIT = _solve_hit()


def kev_at(s, y=0.0):
    """point on Kevin's path, s = distance before the hit point (s > 0 = earlier)."""
    return (KEV_HIT[0] - s * _HD[0], y, KEV_HIT[2] - s * _HD[1])


def storm_t(g):
    """wall time: frozen during the dead-still beat at the end of S08, continuous afterwards."""
    if g < STILL:
        return g
    if g < S08_B:
        return STILL
    return g - FREEZE_LEN


def kevin_s08(g):
    """Kevin pose for S08 (and his resting pose after the bonk, used again in S09)."""
    tt = g - TRIP
    base = {'yaw': KEV_YAW, 'head': 1.0, 'blink': 0.0}
    walk_rate = 0.55
    if tt < 0:
        p = dict(base, pos=kev_at(KEV_D - KEV_SPEED * tt), walk=(g - S08_A) * walk_rate,
                 head_yaw=KEV_HEAD_YAW, head_pitch=-4.0, blink=slow_blink(g, S08_A + 0.5, 0.7))
        p['roll'] = 2.5 * math.sin(2 * math.pi * (g - S08_A) * walk_rate * 2)      # plod wobble
        return p
    D = BONK - TRIP                     # 2.5 s of slow turtle stumble
    walk_stop = (TRIP - S08_A) * walk_rate
    if tt < D:
        # 0-0.25 catch: lurch; 0.25-1.0 teeter on the kerb; 1.0-1.5 tip nose-down; 1.5-D stiff slide forward
        roll = 0.0
        hop = 0.0
        if tt < 0.25:
            # hop-lurch: the front foot catches the kerb, the front end kicks UP ~25 deg in 3 frames,
            # then drops back through level into the slight nose-down that starts the teeter
            if tt < 3 * F:
                pitch = -LURCH * ease_out(tt / (3 * F))
            else:
                u = smooth((tt - 3 * F) / (0.25 - 3 * F))
                pitch = lerp(-LURCH, 10, u)
            hop = 0.16 * math.sin(math.pi * clamp(tt / 0.22)) + 0.022 * max(0.0, -pitch)
            s = KEV_D - 0.06 * ease_out(tt / 0.25)
            walk = walk_stop + 0.04 * tt
        elif tt < 1.0:
            u = (tt - 0.25) / 0.75
            pitch = 10 - 13 * math.sin(2 * math.pi * 1.5 * u) * (1 - 0.4 * u) + 3 * u
            roll = 7 * math.sin(2 * math.pi * 0.75 * u)
            s = KEV_D - 0.06
            walk = walk_stop + 0.01
        elif tt < 1.5:
            u = smooth((tt - 1.0) / 0.5)
            p0 = 13 - 13 * 0.6 * math.sin(2 * math.pi * 1.5)
            pitch = lerp(p0, BONK_PITCH, u) + 4 * math.sin(math.pi * u)
            s = KEV_D - 0.06 - 0.1 * u
            walk = walk_stop + 0.01
        else:
            u = (tt - 1.5) / (D - 1.5)
            pitch = BONK_PITCH + 2 * math.sin(2 * math.pi * 2.0 * u)
            s = lerp(KEV_D - 0.16, 0.0, ease_in(u) * 0.5 + u * 0.5)
            walk = walk_stop + 1.6 * (tt - 1.5)          # legs paddling uselessly
            roll = 3.0 * math.sin(2 * math.pi * 1.1 * (tt - 1.5))
        k = smooth((tt - 0.9) / 0.8)
        pos = kev_at(s, lerp(0.0, KEV_HIT[1], k) + 0.012 * pitch * (1 - k) + hop)
        return dict(base, pos=pos, pitch=pitch, roll=roll, walk=walk,
                    head_yaw=lerp(KEV_HEAD_YAW, KEV_HEAD_YAW + 8, smooth(tt / 1.5)),
                    head_pitch=lerp(-4.0, 6.0, smooth(tt / 1.5)))
    # bonk: tiny recoil + squash, settled by +0.15 s, then dead still
    tb = min(g - BONK, 0.15)
    w = math.sin(math.pi * tb / 0.15)
    p = dict(base, **_bonk_pose(kev_at(0.07 * w, KEV_HIT[1])))
    p['pitch'] = BONK_PITCH + 3 * w
    p['squash'] = 1 - 0.06 * w
    p['walk'] = walk_stop + 1.6 * (D - 1.5)
    return p


def milo_s08(g, face='bored', lamp=0.55):
    gm = min(g, STILL)
    p = {'pos': MILO_S08, 'yaw': MILO_S08_YAW, 'face': face, 'head_pitch': 16, 'head_yaw': 4,
         'look': (0.0, -0.6)}
    p['bend'] = 3 + 1.0 * math.sin(2 * math.pi * gm / 3.4)          # tired breathing
    p['blink'] = blink(gm, S08_A + 1.9) + blink(gm, S08_A + 3.6)
    p['arm_l'] = (4, 6)
    p = PT.carry_pose(p, side='r')
    return p


def chest_items(g, open_=0.0, glow=0.0):
    tb = g - BONK
    shake_k = 0.0
    rot = (CHEST_YAW, 0, 0)
    if 0 <= tb < 0.15:
        shake_k = 1.0 - tb / 0.15
        rot = (CHEST_YAW, -4 * math.sin(math.pi * tb / 0.15), 2.0 * math.sin(2 * math.pi * tb / 0.15))
    tch = min(g, STILL)
    return PT.prop('chest_rusty', pos=CHEST, rot=rot, t=tch, open=open_, glow=glow, shake=shake_k)


def alley_items(g, cam, gs=None):
    gs = storm_t(g) if gs is None else gs
    items = list(T.town_items(time='day'))
    items += ST.storm_items(gs, cam)
    return items


# ------------------------------------------------------------------ S08
CAM08_A = {'pos': (27.0, 1.3, 22.0), 'target': (31.9, 1.75, 10.6), 'fov': 40}
CAM08_B = {'pos': (28.6, 1.1, 20.0), 'target': (32.75, 1.35, 12.1), 'fov': 37}


def cam_s08(g):
    k = smooth((min(g, BONK) - S08_A) / (BONK - S08_A))
    k = 0.65 * k + 0.35 * ease_in((min(g, BONK) - TRIP) / (BONK - TRIP)) if g > TRIP else 0.65 * k
    cam = cam_lerp(CAM08_A, CAM08_B, k)
    cam = shake(cam, g - BONK, 0.05, 0.12, 18.0)
    return cam


def s08(t, g):
    cam = cam_s08(g)
    kp = kevin_s08(g)
    items = alley_items(g, cam)                 # Milo is off-frame here: not drawn (no cropped chunk)
    items += C.turtle_items(kp)
    items += chest_items(g)
    ov = []
    tt = g - TRIP
    if 0 <= tt < 0.5:                           # the catch: kerb puff at the front foot + a tiny pop/stars
        P.set_camera(cam)
        foot = add(kp['pos'], (0.75 * _HD[0], 0.12, 0.75 * _HD[1]))
        foot = (foot[0], foot[1], min(foot[2], KERB_Z + 0.1))
        items += P.puff(foot, 0.55, tt * 2.4)
        q = project(cam, add(foot, (0, 0.25, 0)))
        if tt < 0.3:
            ov.append({'kind': 'fx', 'name': 'pop', 'xy': (round(q[0]), round(q[1])), 't': tt, 'size': 110})
        if tt < 0.4:
            ov.append({'kind': 'fx', 'name': 'stars', 'xy': (round(q[0]) + 170, round(q[1]) - 60), 't': tt, 'size': 100})
    tb = g - BONK
    if 0 <= tb < 0.15:                          # small dust puff at the chest foot, gone before the dead-still beat
        P.set_camera(cam)
        items += P.puff(add(CHEST, (0.35, 0.1, -0.45)), 0.75, tb * 6.0)
    fr = {'cam': cam, 'items': items, **tw_look((KEV_HIT[0], 0, KEV_HIT[2]), 22), 'overlay': ov}
    fr['_dbg'] = {'kev': kevin_px(cam, kp), 'pitch': round(kp['pitch'], 1) if 'pitch' in kp else 0}
    return fr


# ------------------------------------------------------------------ S09
POP_AT = add(CHEST, (0.0, 0.62, 0.0))          # where the light blasts out of the chest
B2_CUT = CUE['s09_b2'] - 2 * F                 # b1 -> b2 (token rising)
REV_CUT = CUE['s09_token'] - 6 * F             # b2 -> reverse on Milo (banner + choir land 6 frames in)
TOKEN = CUE['s09_token']


def chest_open(g):
    """lid 0 -> 1 in 3 frames from the pop, with a small overshoot/bounce."""
    u = (g - POP) / (3 * F)
    if u <= 0:
        return 0.0
    if u < 1:
        return ease_out(u)
    return 1.0 + 0.06 * math.exp(-(g - POP - 3 * F) * 9) * math.sin((g - POP - 3 * F) * 30)


def kevin_s09(g):
    p = kevin_s08(BONK + 1.0)                   # the resting bonk pose
    p['blink'] = slow_blink(g, POP + 0.4, 0.7) + slow_blink(g, TOKEN - 0.55, 0.7)
    return p


def milo_s09(g, face='bored'):
    p = {'pos': MILO_S08, 'yaw': MILO_S08_YAW, 'face': face, 'head_pitch': 2, 'head_yaw': 0,
         'arm_l': (4, 6)}
    return PT.carry_pose(p, side='r')


def token_path(g):
    """(pos, yaw offset, scale) of the rising token in b2 (world), independent of the camera."""
    u = clamp((g - B2_CUT) / (REV_CUT - B2_CUT))
    k = ease_out(u * 1.15)
    pos = lerp(add(POP_AT, (0, 0.1, 0)), (32.25, 2.2, 11.6), k)
    pos = add(pos, (0, 0.06 * math.sin(2 * math.pi * 0.9 * (g - B2_CUT)), 0))
    return pos, 720.0 * (1 - ease_out(u)), lerp(0.7, 1.25, ease_out(u * 1.3))


def cam_yaw_to(cam, p):
    return math.degrees(math.atan2(cam['pos'][0] - p[0], cam['pos'][2] - p[2]))


CAM09_A = dict(CAM08_B)
CAM09_B2 = {'pos': (28.2, 1.3, 20.6), 'target': (32.5, 2.05, 11.8), 'fov': 42}
CAM09_B2E = {'pos': (28.5, 1.35, 20.0), 'target': (32.45, 2.2, 11.8), 'fov': 39}
CAM09_REV = {'pos': (27.6, 3.4, 19.8), 'target': (28.45, 4.15, 7.4), 'fov': 50}
CAM09_REVE = {'pos': (27.6, 3.4, 19.2), 'target': (28.45, 4.2, 7.4), 'fov': 49}


def _s09_b1(g):
    tp = g - POP
    cam = dict(CAM09_A)
    if tp > 0:
        k = snap(tp, 3 * F, 0.15, 0.3)
        cam = zoom(cam, 0.12 * k)
        cam['target'] = add(cam['target'], (0, 0.55 * k + 0.25 * smooth((tp - 0.1) / 0.6), 0))   # follow the blast up
        cam = shake(cam, tp, 0.16, 0.4, 19.0)
    kp = kevin_s09(g)
    mp = milo_s08(g)
    gold = 0.0 if tp < 0 else (1.0 if tp < 0.15 else lerp(1.0, 0.65, smooth((tp - 0.15) / 0.5)))
    items = alley_items(g, cam)
    items += C.turtle_items(kp)
    items += PT.prop('chest_rusty', pos=CHEST, rot=(CHEST_YAW, 0, 0), t=g, open=chest_open(g),
                     glow=1.0 if tp > 0 else 0.0, shake=clamp(1 - tp / 0.35) if tp > 0 else 0.0)
    items += A.avatar_items('milo', mp) + PT.prop('helmet', m=PT.helmet_m('milo', mp), lamp=0.55)
    ov = []
    if tp > 0:
        P.set_camera(cam)
        items += PT.token_pop(POP_AT, tp, cam=cam)
        # gold light on Kevin's face
        items.append(P.glow(add(C.turtle_head(kp), (-0.6, 0.3, 0.3)), 1.6, (255, 205, 110), strength=0.35 * gold))
        ov.append({'kind': 'fx', 'name': 'flash', 'xy': (540, 1000), 't': tp, 'color': 'gold', 'alpha': 0.8})
        ov.append({'kind': 'fx', 'name': 'speed', 'xy': (600, 1050), 't': tp, 'dir': 'radial',
                   'strength': clamp(1 - tp / 0.5)})
    fr = {'cam': cam, 'items': items, **tw_look((KEV_HIT[0], 0, KEV_HIT[2]), 22, gold), 'overlay': ov}
    fr['_dbg'] = {'kev': kevin_px(cam, kp)}
    return fr


def _s09_b2(g):
    tb = g - B2_CUT
    u = smooth(tb / (REV_CUT - B2_CUT))
    cam = cam_lerp(CAM09_B2, CAM09_B2E, u)
    kp = kevin_s09(g)
    mp = milo_s08(g)
    pos, spin, sc = token_path(g)
    yaw = cam_yaw_to(cam, pos) + spin
    items = alley_items(g, cam)
    items += C.turtle_items(kp)
    items += PT.prop('chest_rusty', pos=CHEST, rot=(CHEST_YAW, 0, 0), t=g, open=chest_open(g), glow=1.0)
    items += A.avatar_items('milo', mp) + PT.prop('helmet', m=PT.helmet_m('milo', mp), lamp=0.55)
    P.set_camera(cam)
    items += PT.token_pop(POP_AT, g - POP, cam=cam)
    items += PT.prop('token', pos=pos, rot=(yaw, 0, 0), scale=sc, t=g, glow=1.0, rays=clamp(tb / 0.4))
    items.append(P.glow(add(C.turtle_head(kp), (-0.6, 0.3, 0.3)), 1.6, (255, 205, 110), strength=0.25))
    ov = [{'kind': 'fx', 'name': 'sparkle', 'xy': tuple(round(v) for v in project(cam, pos)[:2]), 't': tb,
           'size': 140, 'n': 3}]
    fr = {'cam': cam, 'items': items, **tw_look((KEV_HIT[0], 0, KEV_HIT[2]), 22, 0.6), 'overlay': ov}
    tpx = project(cam, pos); tpe = project(cam, add(pos, (0, 0.8 * sc, 0)))
    fr['_dbg'] = {'kev': kevin_px(cam, kp), 'token': (round(tpx[0]), round(tpx[1]), round(2 * abs(tpe[1] - tpx[1])))}
    return fr


def _s09_rev(g):
    tr = g - REV_CUT
    u = smooth(tr / (S09_B - REV_CUT))
    cam = cam_lerp(CAM09_REV, CAM09_REVE, u)
    # Milo frozen stiff, 'pinpoint' shocked eyes; a tiny snap back on the cut, lamp flaring
    mp = milo_s09(g, face='pinpoint')
    mp['bend'] = -4 * snap(tr, 3 * F, 0.3, 0.25)
    mp['head_pitch'] = -2
    mp['head_yaw'] = -14
    mp['look'] = (-0.35, 0.1)
    fy = math.radians(MILO_S08_YAW)
    pos = add(MILO_S08, (3.4 * math.sin(fy) - 3.0, 3.8 + 0.07 * math.sin(2 * math.pi * 0.8 * tr),
                         3.4 * math.cos(fy)))
    yaw = cam_yaw_to(cam, pos) + 25 * math.sin(2 * math.pi * 0.35 * tr + 0.6) * (1 - clamp((TOKEN + 0.35 - g) / 0.3) * 0)
    yaw = cam_yaw_to(cam, pos) + 18 * math.sin(2 * math.pi * 0.3 * (g - TOKEN))      # face-on on the choir
    lamp = 0.6 + 0.4 * snap(tr, 3 * F, 0.3, 0.3)
    items = alley_items(g, cam)
    items += A.avatar_items('milo', mp) + PT.prop('helmet', m=PT.helmet_m('milo', mp), lamp=lamp)
    items += PT.prop('chest_rusty', pos=CHEST, rot=(CHEST_YAW, 0, 0), t=g, open=chest_open(g), glow=1.0)
    items += C.turtle_items(kevin_s09(g))
    P.set_camera(cam)
    items += PT.prop('token', pos=pos, rot=(yaw, 0, 0), scale=1.2, t=g, glow=0.5, rays=0.5)
    # gold rim only: a small glow behind the head on the token side (screen-left), not in front of the face
    hc = A.head_center('milo', mp)
    items.append(P.glow(add(hc, (-0.9, 0.2, -0.8)), 1.0, (255, 205, 110), strength=0.1))
    tb = g - TOKEN
    ov = []
    if tb >= 0:
        ov.append({'kind': 'banner', 'xy': (540, 1410), 't': tb, 'title': 'PIRATE TOKEN!', 'sub': None})
    fr = {'cam': cam, 'items': items, **tw_look(MILO_S08, 22, 0.25), 'overlay': ov}
    tpx = project(cam, pos); tpe = project(cam, add(pos, (0, 0.8 * 1.2, 0)))
    fr['_dbg'] = {'milo': face_px(cam, 'milo', mp), 'token': (round(tpx[0]), round(tpx[1]), round(2 * abs(tpe[1] - tpx[1])))}
    return fr


def s09(t, g):
    if g < B2_CUT:
        return _s09_b1(g)
    if g < REV_CUT:
        return _s09_b2(g)
    return _s09_rev(g)


# ------------------------------------------------------------------ S10
from engine import mat_trs

MILO_SHOP = (0.35, 0.0, -299.7)                # moved a little screen-left of SHOP['milo'], next to Kevin's plinth
MILO_SHOP_YAW = -6.0
PLINTH = (-1.4, 0.0, -298.3)                  # Kevin's trophy plinth (dressing added here: the shop's own pedestal
PLINTH_H = 3.85                                # carries a glass case, too small for a 3.3-long turtle)
KEV_SHOP_YAW = 14.0
B2_10 = CUE['s10_b2'] - 2 * F
B3_10 = CUE['s10_b3'] - 2 * F
BLOCK = CUE['s10_blocked']
FRZ = CUE['freeze']
_PLINTH = None


def plinth_items():
    """white display plinth with gold trim + a little red velvet cushion (static, cached; fresh list)."""
    global _PLINTH
    if _PLINTH is None:
        x, y, z = PLINTH
        W, H = 2.1, PLINTH_H
        def box(size, pos, col, **kw):
            d = {'kind': 'box', 'size': size, 'color': col, 'bevel': True,
                 'm': mat_trs((x + pos[0], y + pos[1], z + pos[2]), (KEV_SHOP_YAW * 0.5, 0, 0))}
            d.update(kw)
            return d
        _PLINTH = [box((W, H - 0.5, W), (0, (H - 0.5) / 2 + 0.25, 0), (252, 250, 244)),
                   box((W + 0.3, 0.25, W + 0.3), (0, 0.125, 0), (255, 196, 40), emit=0.15),
                   box((W + 0.3, 0.25, W + 0.3), (0, H - 0.125, 0), (255, 196, 40), emit=0.15),
                   box((W - 0.3, 0.03, 0.02), (0, H * 0.55, W / 2 + 0.01), (255, 214, 40), bevel=False),
                   box((W - 0.2, 0.12, W - 0.2), (0, H + 0.06, 0), (200, 40, 70))]
    return list(_PLINTH)


def kevin_shop(g, chew=True):
    p = {'pos': (PLINTH[0], PLINTH[1] + PLINTH_H + 0.12, PLINTH[2] + 0.15), 'yaw': KEV_SHOP_YAW, 'head': 1.0,
         'head_yaw': -6.0, 'head_pitch': 2.0}
    if chew:
        p['chew'] = (g - S10_A) * 0.85
    return p


def milo_shop(g, face='smug'):
    p = {'pos': MILO_SHOP, 'yaw': MILO_SHOP_YAW, 'face': face, 'head_pitch': 0, 'head_yaw': -4}
    p['bend'] = 0.8 * math.sin(2 * math.pi * (g - S10_A) / 2.6)
    p['arm_r'] = (-8, 28)                                    # fist on hip
    p = PT.carry_pose(p, side='l', gold=True)
    return p


def shop_items(g, mp, kp, wob, with_kevin=True):
    items = SH.shop_interior(stock=0.0, t=g)
    items += plinth_items()
    items += A.avatar_items('milo', mp)
    items += PT.prop('crown_stack', m=PT.crown_stack_m('milo', mp), n=3, wobble=wob)
    items += PT.cape_items('milo', mp, g)
    if with_kevin:
        items += C.turtle_items(kp) + PT.kevin_bandana(kp, g)
    return items


CAM10_TIGHT = {'pos': (-0.1, 5.35, -290.6), 'target': (0.25, 5.25, -299.7), 'fov': 38}
CAM10_WIDE = {'pos': (0.0, 5.0, -285.9), 'target': (0.0, 4.88, -299.4), 'fov': 50}
ZOOM_AT = CUE['s10_b1'] + 0.32                 # "Now I own" -> snap out on "own"


def _s10_b1(g):
    k = snap(g - ZOOM_AT, 8 * F, 0.06, 0.35)
    cam = cam_lerp(CAM10_TIGHT, CAM10_WIDE, k)
    cam['pos'] = add(cam['pos'], (0, 0, -0.25 * smooth((g - S10_A) / 0.4)))         # tiny push before the snap
    dr = 0.25 * smooth((g - ZOOM_AT - 0.4) / (B2_10 - ZOOM_AT - 0.4))                 # slow lateral drift on the wide
    cam['pos'] = add(cam['pos'], (dr, 0, 0)); cam['target'] = add(cam['target'], (dr, 0, 0))
    mp = milo_shop(g, 'smug')
    tb = g - CUE['s10_b1']
    mp['lift'] = 0.12 * math.sin(math.pi * clamp(tb / 0.25)) if tb > 0 else 0.0     # little victory hop
    mp['head_pitch'] = -6 + 4 * smooth(tb / 0.4)
    mp['blink'] = blink(g, S10_A + 1.2)
    kp = kevin_shop(g)
    items = shop_items(g, mp, kp, g - S10_A + 0.4)
    ov = [{'kind': 'fx', 'name': 'sparkle', 'xy': (540, 700), 't': max(0, tb), 'size': 220, 'n': 3}] if tb > 0 else []
    fr = {'cam': cam, 'items': items, **SH.shop_look(MILO_SHOP, 18), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(cam, 'milo', mp)}
    return fr


CAM10_KEV = {'pos': (-0.65, 6.4, -292.0), 'target': (-1.4, 4.85, -298.2), 'fov': 50}
CAM10_KEVE = {'pos': (-0.7, 6.45, -292.7), 'target': (-1.4, 4.9, -298.2), 'fov': 49}


def _s10_b2(g):
    u = smooth((g - B2_10) / (B3_10 - B2_10))
    cam = cam_lerp(CAM10_KEV, CAM10_KEVE, u)
    kp = kevin_shop(g)
    kp['blink'] = slow_blink(g, CUE['s10_bandana'] + 0.25, 0.7)
    mp = milo_shop(g, 'smug')
    items = shop_items(g, mp, kp, g - S10_A + 0.4)
    tb = g - CUE['s10_bandana']
    ov = []
    if tb >= 0:
        P.set_camera(cam)
        bp = add(C.turtle_head(kp), (0.25, 0.55, -0.1))
        items += P.sparkle(bp, 1.1, tb) + [P.glow(bp, 1.4, (255, 220, 120), strength=0.5 * clamp(1 - tb / 0.6))]
        xy = project(cam, bp)
        ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': (round(xy[0]), round(xy[1])), 't': tb, 'size': 200, 'n': 3})
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': (round(xy[0]), round(xy[1])), 't': tb, 'size': 150})
    fr = {'cam': cam, 'items': items, **SH.shop_look(PLINTH, 18), 'overlay': ov}
    fr['_dbg'] = {'kev': kevin_px(cam, kp)}
    return fr


CAM10_COVER = {'pos': (-0.03, 5.12, -285.5), 'target': (-0.03, 5.29, -299.4), 'fov': 43.6}
CAM10_COVER0 = {'pos': (-0.03, 5.14, -285.1), 'target': (-0.03, 5.23, -299.4), 'fov': 44.2}
PHONE_UP = B3_10 + 0.05
CHEW_STOP = FRZ - 0.5


def _s10_b3(g):
    gs = min(g, FRZ)
    u = smooth((gs - B3_10) / (FRZ - 0.5 - B3_10))
    cam = cam_lerp(CAM10_COVER0, CAM10_COVER, u)
    tb = gs - BLOCK
    face = 'smug' if tb < 0 else 'nervous_smile'
    mp = milo_shop(gs, face)
    # phone snaps up at the top of the beat, screen toward the lens (placed in world space behind the fist)
    k = snap(gs - PHONE_UP, 4 * F, 0.1, 0.3)
    mp['arm_r'] = lerp((-8, 28), (118, -10), k)
    jit = 0.0
    if 0 <= tb < 0.35:
        jit = (1 - tb / 0.35) * math.sin(2 * math.pi * 17 * tb)
    mp.pop('prop_r', None)
    mp['head_pitch'] = -2
    mp['head_yaw'] = -4 + (6 * snap(tb, 4 * F, 0.2, 0.3) if tb > 0 else 0)
    mp['look'] = (0.0, 0.0) if tb < 0 else (0.15, 0.0)
    mp['blink'] = blink(gs, B3_10 + 0.25)
    mp['bend'] = 0.0
    kp = kevin_shop(gs)
    kp['chew'] = 3.0 + (min(gs, CHEW_STOP) - CHEW_STOP) * 0.85       # stops on a closed jaw before the freeze
    kp['blink'] = slow_blink(gs, BLOCK + 0.06, 0.46)
    wob = min(gs, FRZ - 0.45) - S10_A + 0.4
    items = shop_items(gs, mp, kp, wob)
    if k > 0.3:
        f = A.hand_matrix('milo', mp, 'r')[:3, 3]
        ph = add(f, (-0.12 + 0.06 * jit, 0.62 + 0.04 * jit, -0.45))
        items += P.prop('phone', m=mat_trs(ph, (-12 + 6 * jit, -4, 6 + 9 * jit)), screen='msg', scale=1.3)
    ov = []
    if tb >= 0:
        ov.append({'kind': 'blocked', 'xy': (520, 1450), 't': tb, 'name': 'THE BOYS', 'text': 'blocked your number'})
    fr = {'cam': cam, 'items': items, **SH.shop_look(MILO_SHOP, 18), 'overlay': ov}
    fr['_dbg'] = {'milo': face_px(cam, 'milo', mp), 'kev': kevin_px(cam, kp)}
    return fr


def s10(t, g):
    if g < B2_10:
        return _s10_b1(g)
    if g < B3_10:
        return _s10_b2(g)
    return _s10_b3(g)


SHOTS = {'S08': s08, 'S09': s09, 'S10': s10}
