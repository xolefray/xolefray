"""shots_a.py - ACT A "the rules of the town" (S01-S04, 0.0 -> 26.0 s), all on the town street (set_town).
Owner: ANIMATOR A.

S01 the hook (grocer sprinting, 42 -> 41 on frame 0, punch to the sun 41 -> 40, the grocer up his path,
    flashback: 1 % at the mailbox -> lights out, eyes in the dark)
S02 Milo to the lens (40, points up on "sun", shrug on "owns", 40 -> 39 behind him)
S03 paradise (fills to 100, birds, dog walk, too-happy unison wave)
S04 red alert (21 -> 20 red, sky pulses, low-battery card, half the town runs inside: three door slams)

Pure functions of (t, g); every sync point comes from timing.CUE / CUT or audio/words.json.
"""
import json
import math
import os

import numpy as np

from timing import CUT, CUE, FPS
from engine import project
import avatar as A
import props as P
import props2 as P2
import critters as C
import cast
import world
import set_town as T
import set_phone as SP

F = 1.0 / FPS
LEAD = 0.07                       # beat cuts sit ~0.07 s before the beat's first word (DIRECTION.md)

# Deadpan talking face for the narrator: deadpan eyes/brows + the 'talk' mouth that honours `mouth`.
# (registered at runtime beside the existing expressions; avatar.py itself is untouched)
A._EXPR.setdefault('deadpan_talk', ('deadpan', 'talk', 'flat'))

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'audio', 'words.json')) as _f:
    _WORDS = json.load(_f)


def _words(shot):
    return [(float(w['s']), float(w['e'])) for w in _WORDS if w['shot'] == shot]


def WORD(shot, word, n=0):
    """start time (global s) of the n-th occurrence of `word` in `shot`."""
    k = 0
    for w in _WORDS:
        if w['shot'] == shot and w['w'].strip('.,?!—\'"').lower() == word.lower():
            if k == n:
                return float(w['s'])
            k += 1
    raise KeyError((shot, word))


def bt(cue):
    """the cut time of a beat (its first word minus the lead)."""
    return CUE[cue] - LEAD


# ------------------------------------------------------------------ small maths helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def lerp(a, b, k):
    if isinstance(a, (tuple, list)):
        return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))
    return a + (b - a) * k


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def snap(t, dur=4 * F, over=0.14, settle=0.3):
    """0 before t=0; reaches 1 in `dur` with an overshoot of `over`, settles over `settle` s (pose snaps,
    zoom punches)."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return (1 + over) * (1 - (1 - u) ** 2)
    u = t - dur
    return 1.0 + over * math.exp(-u / settle * 3.0) * math.cos(math.pi * u / settle * 1.6)


def spring(t, freq=3.0, damp=5.0):
    if t < 0:
        return 0.0
    return math.exp(-damp * t) * math.cos(2 * math.pi * freq * t)


def blink_at(t, period=3.1, phase=0.0):
    u = (t + phase) % period
    if u < 0.16:
        return math.sin(math.pi * u / 0.16)
    return 0.0


def shake(cam, t, amp=0.15, dur=0.25, freq=22.0, seed=0.0):
    """decaying camera shake (pos + target moved together) t seconds after an impact."""
    if t < 0 or t > dur:
        return cam
    k = (1 - t / dur) ** 2 * amp
    dx = k * math.sin(2 * math.pi * freq * t + seed)
    dy = k * math.sin(2 * math.pi * freq * 1.3 * t + 1.7 + seed)
    c = dict(cam)
    c['pos'] = add(cam['pos'], (dx, dy, 0))
    c['target'] = add(cam['target'], (dx, dy, 0))
    return c


def handheld(cam, g, amp=0.04, seed=0.0):
    """gentle deterministic handheld drift."""
    dx = amp * (math.sin(g * 1.7 + seed) + 0.5 * math.sin(g * 4.3 + 1.1 + seed))
    dy = amp * (math.sin(g * 2.1 + 0.6 + seed) + 0.5 * math.sin(g * 5.1 + 2.0 + seed))
    c = dict(cam)
    c['pos'] = add(cam['pos'], (dx, dy, 0))
    c['target'] = add(cam['target'], (dx * 0.5, dy * 0.5, 0))
    return c


def mouth_from_words(shot, g, lo=0.05, hi=0.85, rate=7.0):
    """talking mouth 0..1: flaps while a word sounds, shut in the gaps (audio/words.json)."""
    for s, e in _words(shot):
        if s - 0.02 <= g < e:
            u = g - s
            v = abs(math.sin(math.pi * rate * u + 0.4))
            return lo + (hi - lo) * (0.35 + 0.65 * v)
    return 0.0


# ------------------------------------------------------------------ shared set pieces
def town(time_='day'):
    return list(T.town_items(time=time_)) + list(world.town_sky(mansion=False))


def sun(cam, pct, g, at=(540, 320), px=420, **kw):
    """battery sun aimed at a pixel and sized `px` wide for THIS camera. -> (items, dir, box)"""
    d = SP.aim_dir(cam, *at)
    size = px / max(1.0, SP.sun_px(cam, d, 1.0, pct)[2])
    box = SP.sun_px(cam, d, size, pct)
    return SP.battery_sun(cam, pct, g, dir=d, size=size, **kw), d, tuple(round(v) for v in box)


def face_px(cam, style, pose):
    """-> (x, y, face height px) of an avatar's head in this camera."""
    a = project(cam, A.head_center(style, pose))
    b = project(cam, A.head_top(style, pose))
    return round(a[0]), round(a[1]), round(abs(a[1] - b[1]) * 2)


def bags(style, pose, spill=0.0, t=0.0):
    """Two grocery bags hanging from the fists (arms forward (58, +-10))."""
    it = []
    for side in ('l', 'r'):
        m = P.held_m(A.hand_matrix(style, pose, side), (0, 0, 0), (0, -1.05, 0.15))
        it += P2.prop2('grocery_bag', m=m, spill=spill, t=t)
    return it


def _grocery(kind, pos, rot, scale=1.0):
    """a loose grocery flying out of a bag: apple, orange, baguette, lemon, milk."""
    from engine import mat_trs
    M = mat_trs(pos, rot)
    s = scale
    if kind == 'apple':
        return [{'kind': 'sphere', 'radius': 0.34 * s, 'm': M, 'color': (226, 40, 46)},
                {'kind': 'cyl', 'radius': 0.04 * s, 'height': 0.24 * s, 'segments': 6,
                 'm': M @ mat_trs((0, 0.36 * s, 0)), 'color': (96, 64, 30)},
                {'kind': 'box', 'size': (0.2 * s, 0.04 * s, 0.11 * s), 'bevel': False,
                 'm': M @ mat_trs((0.1 * s, 0.4 * s, 0), (0, 0, 20)), 'color': (70, 180, 60)}]
    if kind == 'orange':
        return [{'kind': 'sphere', 'radius': 0.36 * s, 'm': M, 'color': (255, 146, 24)},
                {'kind': 'box', 'size': (0.16 * s, 0.04 * s, 0.1 * s), 'bevel': False,
                 'm': M @ mat_trs((0.05 * s, 0.36 * s, 0)), 'color': (60, 160, 60)}]
    if kind == 'lemon':
        return [{'kind': 'sphere', 'radius': 0.3 * s, 'm': M @ np.diag([1.25, 1.0, 1.0, 1.0]),
                 'color': (255, 226, 60)}]
    if kind == 'milk':
        return [{'kind': 'box', 'size': (0.55 * s, 0.95 * s, 0.55 * s), 'm': M, 'color': (246, 248, 252)},
                {'kind': 'box', 'size': (0.58 * s, 0.3 * s, 0.58 * s), 'bevel': False,
                 'm': M @ mat_trs((0, 0.1 * s, 0)), 'color': (70, 140, 230)}]
    # baguette
    return [{'kind': 'rcyl', 'radius': 0.2 * s, 'height': 1.9 * s, 'round': 0.18 * s, 'segments': 12,
             'm': M, 'color': (214, 150, 74)},
            {'kind': 'box', 'size': (0.07 * s, 0.06 * s, 0.3 * s), 'bevel': False,
             'm': M @ mat_trs((0, 0.4 * s, 0.17 * s)), 'color': (246, 214, 160)},
            {'kind': 'box', 'size': (0.07 * s, 0.06 * s, 0.3 * s), 'bevel': False,
             'm': M @ mat_trs((0, -0.3 * s, 0.17 * s)), 'color': (246, 214, 160)}]


_GKINDS = ('apple', 'baguette', 'orange', 'apple', 'lemon', 'baguette', 'milk', 'orange')


def _bounce_path(p0, v0, s, floor=0.36, grav=34.0, rest=0.42, fric=2.5):
    """analytic ballistic flight with up to 4 bounces then rolling to rest. -> (pos, airborne)"""
    x, y, z = p0
    vx, vy, vz = v0
    tt = s
    for _ in range(5):
        # time to hit the floor from (y, vy)
        a, b, c = -0.5 * grav, vy, y - floor
        disc = b * b - 4 * a * c
        th = (-b - math.sqrt(max(0.0, disc))) / (2 * a)
        if tt < th:
            return (x + vx * tt, y + vy * tt - 0.5 * grav * tt * tt, z + vz * tt), True
        x += vx * th
        z += vz * th
        y = floor
        tt -= th
        vy = -(vy - grav * th) * rest
        vx *= 0.7
        vz *= 0.7
        if vy < 1.2:
            break
    # rolling with friction
    k = (1 - math.exp(-fric * tt)) / fric
    return (x + vx * k, floor, z + vz * k), False


def flying_groceries(spawns, g):
    """spawns: [(t_spawn, p0, v0, kind, seed)] -> items (only spawned ones)."""
    it = []
    for (ts, p0, v0, kind, seed) in spawns:
        s = g - ts
        if s < 0:
            continue
        pos, air = _bounce_path(p0, v0, s, floor=0.36 if kind != 'baguette' else 0.28)
        rng = np.random.default_rng((seed, 41))
        spin = rng.uniform(-1, 1, 3) * np.array([500, 700, 400])
        ss = min(s, 1.4)
        rot = tuple(float(v) for v in spin * ss)
        if kind == 'baguette':
            rot = (rot[0], 90 + rot[1] * 0.3 if air else 90.0, rot[2] * 0.3)
        it += _grocery(kind, pos, rot, 1.0)
    return it


# ------------------------------------------------------------------ the grocer (S01 b1 / b3)
G_SPEED = 1.9                                  # run cycles per second


def _grocer_pose(pos, yaw, g, head_yaw=-18):
    gp = A.run({'pos': pos, 'yaw': yaw, 'face': 'panic', 'sweat': 2, 'head_yaw': head_yaw,
                'blink': 0.0}, t=g, speed=G_SPEED)
    gp.update(arm_l=(58 + 4 * math.sin(2 * math.pi * G_SPEED * 2 * g), 10),
              arm_r=(58 - 4 * math.sin(2 * math.pi * G_SPEED * 2 * g), -10), bend=12)
    return gp


# S01 b1: the grocer runs screen left -> right along the house-side sidewalk.
B1_X0, B1_V, B1_Z = -7.0, 4.6, 1.9


def _b1_x(g):
    return B1_X0 + B1_V * g


def _b1_spawns():
    out = []
    for i, ts in enumerate((0.22, 0.62, 1.05, 1.5, 1.95, 2.4, 2.8)):
        rng = np.random.default_rng((101, i))
        side = 'l' if i % 2 else 'r'
        gp = _grocer_pose((_b1_x(ts), 0.08, B1_Z), 90, ts)
        hp = A.hand_matrix('grocer', gp, side)[:3, 3]
        p0 = (float(hp[0]) + 0.2, float(hp[1]) + 0.6, float(hp[2]) + 0.5)
        v0 = (float(rng.uniform(1.0, 2.6)), float(rng.uniform(6.5, 9.0)), float(rng.uniform(0.8, 2.6)))
        out.append((ts, p0, v0, _GKINDS[i % len(_GKINDS)], 100 + i))
    return out


_B1_SPAWNS = _b1_spawns()


def _s01_b1(g):
    t = g - CUT['S01'][0]
    xg = _b1_x(g)
    gp = _grocer_pose((xg, 0.08, B1_Z), 76, g, head_yaw=-34)
    # snappy micro-zoom out of frame 0, then a second punch on "battery"
    tb = g - WORD('S01', 'battery')
    fov = 50.0 - 3.5 * snap(t - F * 0.5, 4 * F) - 3.5 * snap(tb, 4 * F)
    xc = xg - 0.15
    bob = 0.06 * abs(math.sin(2 * math.pi * G_SPEED * g))
    cam = {'pos': (xc + 2.4, 2.2 + bob, 13.4), 'target': (xc + 0.2, 10.5 + bob * 0.5, -12.0), 'fov': fov + 4}
    px = 430 * math.tan(math.radians(25)) / math.tan(math.radians(fov / 2))
    px = min(px, 462.0)                                   # keep the digits out of the caption band
    s_items, d, box = sun(cam, 41, g, at=(540, 468 - 0.3524 * px), px=px, prev=42, since=g - CUE['sfx_tick0'])
    items = town() + A.avatar_items('grocer', gp) + bags('grocer', gp, spill=0.55, t=g) + s_items
    items += flying_groceries(_B1_SPAWNS, g)
    fr = {'cam': cam, 'items': items, **SP.phone_look(41, g, center=(xg, 0, 2), sun_dir=d)}
    fr['_dbg'] = {'grocer': face_px(cam, 'grocer', gp), 'sun': box}
    return fr


def _s01_b2(g):
    """punch-in toward the battery: it fills the strip; 41 -> 40 on s01_drop; the world dims a notch."""
    t0 = bt('s01_b2')
    t = g - t0
    td = g - CUE['s01_drop']
    fov = 52.0 - 9.0 * snap(t, 4 * F, over=0.1) - 2.0 * smooth(t / 1.4)
    cam = {'pos': (0.3, 2.6, 21.0), 'target': (0.3, 11.0, -6.0), 'fov': fov}
    cam = shake(cam, td, amp=0.10, dur=0.3)
    px = min(440 + 70 * snap(t, 4 * F, over=0.1) + 20 * smooth(t / 1.4), 500.0)
    s_items, d, box = sun(cam, 40, g, at=(540, 290), px=px, prev=41, since=td)
    items = town() + s_items
    pz = []
    for i, (st, pos, yaw) in enumerate((('cit3', (-1.7, 0.08, 6.5), 18), ('cit5', (1.9, 0.08, 7.0), -14))):
        p = {'pos': pos, 'yaw': yaw, 'head_pitch': -26, 'face': 'nervous_smile',
             'blink': blink_at(g, 2.7, i * 1.3), 'arm_l': (6, 6), 'arm_r': (6, 6)}
        if td >= 0:   # flinch on the tick
            k = snap(td, 3 * F)
            p.update(face='shocked', lift=0.25 * math.exp(-td * 9) * (td < 0.4),
                     arm_l=(20 * k, 22 * k), arm_r=(20 * k, 22 * k), head_pitch=-30)
        items += A.avatar_items(st, p)
        pz.append(face_px(cam, st, p))
    fr = {'cam': cam, 'items': items, **SP.phone_look(40, g, center=(0, 0, 6), sun_dir=d)}
    if td >= 0:   # one small notch darker: a quick dip that settles slightly dimmer
        k = 0.93 - 0.2 * math.exp(-td * 7)
        fr['overlay'] = [{'kind': 'dim', 'k': k}]
    fr['_dbg'] = {'faces': pz, 'sun': box}
    return fr


# S01 b3: tracking medium, the grocer coming at a 3/4 front camera, then swerving up his garden path (lot +40).
B3_X0, B3_V = 33.5, 6.4
PATH_X = 40.0


def _b3_track(g):
    """-> (pos, yaw, cam_x) of the grocer in b3."""
    s = g - bt('s01_b3')
    x = B3_X0 + B3_V * s
    t_turn = (PATH_X - B3_X0) / B3_V
    if s < t_turn:
        return (x, 0.08, B1_Z), 90.0 - 22.0, x
    u = s - t_turn
    k = smooth(u / 0.16)
    z = B1_Z - B3_V * max(0.0, u - 0.05)
    return (PATH_X + 0.6 * k, 0.08, z), 68.0 + (180.0 - 68.0) * k, PATH_X


def _b3_spawns():
    out = []
    t0 = bt('s01_b3')
    for i, ts in enumerate((0.12, 0.45, 0.8, 1.1)):
        rng = np.random.default_rng((103, i))
        side = 'l' if i % 2 else 'r'
        pos, yaw, _ = _b3_track(t0 + ts)
        gp = _grocer_pose(pos, yaw, t0 + ts)
        hp = A.hand_matrix('grocer', gp, side)[:3, 3]
        p0 = (float(hp[0]), float(hp[1]) + 0.6, float(hp[2]) + 0.3)
        v0 = (float(rng.uniform(0.5, 2.0)), float(rng.uniform(7.0, 9.5)), float(rng.uniform(0.6, 2.4)))
        out.append((t0 + ts, p0, v0, ('apple', 'baguette', 'orange', 'apple')[i], 200 + i))
    return out


_B3_SPAWNS = _b3_spawns()


def _s01_b3(g):
    pos, yaw, xc = _b3_track(g)
    hy = -28 if yaw < 100 else 0
    gp = _grocer_pose(pos, yaw, g, head_yaw=hy)
    gp['face'] = 'panic'
    cam = {'pos': (xc + 7.5, 2.6, B1_Z + 10.8), 'target': (xc - 0.4, 6.5, B1_Z - 1.0), 'fov': 42}
    if pos[2] < B1_Z - 0.01:                # he swerved: the camera stops and pans after him
        cam['target'] = (PATH_X - 0.4 + (pos[0] - PATH_X) * 0.5, 6.5, B1_Z - 1.0 + (pos[2] - B1_Z) * 0.6)
    cam = handheld(cam, g, 0.05)
    d = SP.aim_dir({'pos': (B3_X0 + 7.5, 2.6, B1_Z + 10.8), 'target': (B3_X0 - 0.4, 6.5, B1_Z - 1.0),
                    'fov': 42}, 560, 300)
    size = 420 / max(1.0, SP.sun_px(cam, d, 1.0, 40)[2])
    items = town() + A.avatar_items('grocer', gp) + bags('grocer', gp, spill=0.65, t=g)
    items += SP.battery_sun(cam, 40, g, dir=d, size=size) + flying_groceries(_B3_SPAWNS, g)
    fr = {'cam': cam, 'items': items, **SP.phone_look(40, g, center=pos, sun_dir=d)}
    f = face_px(cam, 'grocer', gp)
    fr['overlay'] = [{'kind': 'fx', 'name': 'sweatdrops', 'xy': (f[0] + 40, f[1] - 60), 't': (g - bt('s01_b3')) % 0.7,
                      'size': 80, 'n': 3}] if yaw < 100 else []
    fr['_dbg'] = {'grocer': f, 'sun': tuple(round(v) for v in SP.sun_px(cam, d, size, 40))}
    return fr


# S01 b4: flashback. two citizens chatting at the mailbox at 1 %; LIGHTS OUT on s01_black.
MB = T.TOWN['mailboxes'][1]           # (-6.2, 0, -0.2), in front of the gap between Grandma's and Milo's
B4_TALK = ('cit1', (MB[0] - 2.1, 0.08, 1.6), 30)
B4_LIST = ('cit2', (MB[0] + 0.7, 0.08, 1.4), -40)


def _b4_cam(g):
    t = g - bt('s01_b4')
    tb = CUE['s01_black'] - bt('s01_b4')
    k = smooth(min(t, tb) / tb)                      # slow push until the lights go out, then dead still
    return {'pos': (MB[0] - 0.7, 3.6, 15.0 - 1.2 * k), 'target': (MB[0] - 0.7, 7.2, 0.4), 'fov': 40}


def _b4_poses(g, dark):
    t = g - bt('s01_b4')
    st1, p1, y1 = B4_TALK
    st2, p2, y2 = B4_LIST
    # talker: chatty gesture, mouth flapping with his own rhythm; freezes mid-word at the black
    tg = min(g, CUE['s01_black'])
    gest = math.sin(2 * math.pi * 1.6 * tg)
    talk = {'pos': p1, 'yaw': y1 + 4 * math.sin(tg * 2.0), 'face': 'talk',
            'mouth': 0.85 if dark else 0.15 + 0.7 * abs(math.sin(2 * math.pi * 3.4 * tg + 0.3)),
            'arm_r': (42 + 24 * gest, 14 + 8 * math.sin(2 * math.pi * 0.8 * tg)), 'arm_l': (8, 6),
            'head_yaw': 6, 'head_pitch': -2 + 3 * math.sin(tg * 3.3), 'blink': 0 if dark else blink_at(tg, 2.9, 0.4)}
    lis = {'pos': p2, 'yaw': y2, 'face': 'happy', 'arm_l': (10, 4), 'arm_r': (10, 4),
           'head_pitch': 4 * math.sin(2 * math.pi * 1.3 * tg) if not dark else 0.0, 'head_yaw': -4,
           'blink': 0 if dark else blink_at(tg, 3.4, 1.8)}
    return (st1, talk), (st2, lis)


def _s01_b4(g):
    dark = g >= CUE['s01_black']
    cam = _b4_cam(g)
    (st1, talk), (st2, lis) = _b4_poses(g, dark)
    items = town('night' if dark else 'day')
    items += A.avatar_items(st1, talk) + A.avatar_items(st2, lis)
    f1, f2 = face_px(cam, st1, talk), face_px(cam, st2, lis)
    if not dark:
        s_items, d, box = sun(cam, 1, g, at=(600, 300), px=420)
        fr = {'cam': cam, 'items': items + s_items, **SP.phone_look(1, g, 'dim', center=MB, sun_dir=d)}
        fr['_dbg'] = {'talker': f1, 'listener': f2, 'sun': box}
        return fr
    td = g - CUE['s01_black']
    s_items, d, box = sun(cam, 0, g, at=(600, 300), px=420)
    fr = {'cam': cam, 'items': items + s_items, **SP.phone_look(0, g, 'off', center=MB, sun_dir=d)}
    # eyes: at each other, then (one beat later) both swivel to the viewer
    if td < 0.75:
        l1, l2 = (1.0, 0.0), (-1.0, 0.0)
    elif td < 0.85:
        l1, l2 = (0.5, 0.0), (-0.5, 0.0)
    else:
        l1, l2 = (0.0, -0.1), (0.0, -0.1)
    pairs = [(f1[0], f1[1] - f1[2] * 0.03, round(f1[2] * 0.3), 2, l1),
             (f2[0], f2[1] - f2[2] * 0.03, round(f2[2] * 0.36), 31, l2)]
    # 0% = the screen is OFF: pure black, only the eyes (Brian's note after the first cut)
    fr['items'] = []
    fr['overlay'] = [{'kind': 'tint', 'color': (0, 0, 0), 'alpha': 1.0},
                     {'kind': 'eyes', 't': td + 0.4, 'pairs': pairs}]
    fr['_dbg'] = {'talker': f1, 'listener': f2, 'sun': box}
    return fr


def s01(t, g):
    if g < bt('s01_b2'):
        return _s01_b1(g)
    if g < bt('s01_b3'):
        return _s01_b2(g)
    if g < bt('s01_b4'):
        return _s01_b3(g)
    return _s01_b4(g)


# ------------------------------------------------------------------ S02 Milo to the lens
MILO_S02 = (3.0, 0.08, 1.7)


def _s02_pose(g):
    tsun = g - CUE['s02_sun']
    town_ = g - CUE['s02_owns']
    p = {'pos': MILO_S02, 'yaw': -6, 'face': 'deadpan_talk', 'look': (0.0, 0.05),
         'mouth': mouth_from_words('S02', g), 'blink': blink_at(g - CUT['S02'][0], 2.6, 0.9),
         'head_pitch': -2, 'arm_l': (4, 5), 'arm_r': (4, 5)}
    # breathing bob
    p['lift'] = 0.03 * math.sin(2 * math.pi * 0.45 * g)
    # point straight up on "sun": anticipation dip, snap up, hold; lowered at the b2 punch
    if g < CUE['s02_b2'] - 0.12:
        a = 0.0
        if -0.18 <= tsun < 0:
            a = -18.0 * smooth((tsun + 0.18) / 0.18)
        if tsun >= 0:
            a = 180.0 * snap(tsun, 4 * F, over=0.06)
        p['arm_r'] = (a if tsun < 0 or a > 4 else 4.0, 5 if tsun < 0 else 2.0)
        if tsun >= 0:
            p['head_pitch'] = -2 - 3 * snap(tsun, 4 * F)
    else:
        u = smooth((g - (CUE['s02_b2'] - 0.12)) / 0.2)
        p['arm_r'] = (180.0 * (1 - u) + 4 * u, 2 + 3 * u)
    # big shrug on "owns"
    if town_ > -0.14:
        k = snap(town_ + 0.0, 4 * F, over=0.18) if town_ >= 0 else -0.25 * smooth((town_ + 0.14) / 0.14)
        p['arm_l'] = (20 + 22 * k, 8 + 26 * k)
        p['arm_r'] = (20 + 22 * k, 8 + 26 * k)
        p['head_pitch'] = -2 - 4 * k
        p['roll'] = 3 * k
        p['lift'] += 0.18 * k
        p['face'] = 'deadpan_talk'
    return p


def s02(t, g):
    p = _s02_pose(g)
    t1 = g - bt('s02_b1') if g >= bt('s02_b1') else 0.0
    tb2 = g - bt('s02_b2')
    push = smooth(t1 / (CUT['S02'][1] - CUT['S02'][0]))
    fov = 44.0
    cz = 16.5 - 1.0 * push - 2.4 * snap(tb2, 4 * F, over=0.12)
    cam = {'pos': (MILO_S02[0] - 0.4, 1.6, cz), 'target': (MILO_S02[0] - 0.4, 8.0, cz - 16.5), 'fov': fov}
    cam = handheld(cam, g, 0.015)
    # the sun is fixed in the world for the whole shot (aimed from the opening camera)
    cam0 = {'pos': (MILO_S02[0] - 0.4, 1.6, 16.5), 'target': (MILO_S02[0] - 0.4, 8.0, 0.0), 'fov': 44.0}
    d = SP.aim_dir(cam0, 540, 300)
    size = 420 / max(1.0, SP.sun_px(cam0, d, 1.0, 40)[2])
    to = g - CUE['s02_owns']
    s_items = SP.battery_sun(cam, 39 if to >= 0 else 40, g, dir=d, size=size, prev=40, since=to)
    items = town() + A.avatar_items('milo', p) + s_items
    fr = {'cam': cam, 'items': items, **SP.phone_look(40, g, center=MILO_S02, sun_dir=d)}
    fr['_dbg'] = {'milo': face_px(cam, 'milo', p), 'sun': tuple(round(v) for v in SP.sun_px(cam, d, size, 40))}
    return fr


# ------------------------------------------------------------------ S03 paradise
def _s03_b1(g):
    t = g - CUT['S03'][0]
    th = g - CUE['s03_hundred']
    k = smooth(t / (bt('s03_b2') - CUT['S03'][0]))
    cam = {'pos': (1.5, 2.0, 17.0 - 1.2 * k), 'target': (0.5, 9.8 + 0.4 * k, -6.0), 'fov': 50}
    cam = shake(cam, th, amp=0.08, dur=0.25)
    pop = snap(th, 4 * F, over=0.15) if th >= 0 else 0.0
    s_items, d, box = sun(cam, 100, g, at=(540, 320), px=430 + 50 * pop, prev=39, since=th)
    items = town() + s_items
    faces = []
    for i, (st, pos, yaw) in enumerate((('cit6', (-1.2, 0.08, 2.0), 16), ('cit4', (2.6, 0.08, 2.4), -14))):
        p = {'pos': pos, 'yaw': yaw, 'face': 'happy', 'head_pitch': -14, 'blink': blink_at(g, 2.9, i * 1.1),
             'arm_l': (8, 6), 'arm_r': (8, 6)}
        if th >= -0.05:   # cheer: both arms shoot up on "hundred"
            c = snap(th + 0.05 - i * 0.04, 4 * F, over=0.12)
            sw = 10 * math.sin(2 * math.pi * 2.2 * max(0.0, th) + i)
            p.update(face='smile_big', arm_l=(8 + 160 * c, 6 + 18 * c + sw), arm_r=(8 + 160 * c, 6 + 18 * c - sw),
                     lift=0.5 * max(0.0, math.sin(min(math.pi, max(0.0, th - i * 0.04) * 7.0))))
        items += A.avatar_items(st, p)
        faces.append(face_px(cam, st, p))
    look = SP.phone_look(39, g, center=(0, 0, 6), sun_dir=d)
    if th >= 0:
        look = SP.look_mix(look, SP.phone_look(100, g, center=(0, 0, 6), sun_dir=d), smooth(th / 0.25))
        post = dict(look.get('post', {}))
        post['saturation'] = post.get('saturation', 1.0) * (1.0 + 0.12 * smooth(th / 0.25))
        look['post'] = post
    fr = {'cam': cam, 'items': items, **look}
    ov = []
    if th >= 0:
        cx, cy = box[0], box[1]
        ov += [{'kind': 'fx', 'name': 'stars', 'xy': (cx, cy), 't': th, 'size': 260},
               {'kind': 'fx', 'name': 'sparkle', 'xy': (cx - 250, cy - 60), 't': th, 'size': 70, 'n': 3},
               {'kind': 'fx', 'name': 'sparkle', 'xy': (cx + 250, cy + 40), 't': th + 0.3, 'size': 70, 'n': 3}]
        if th < 0.2:
            ov.append({'kind': 'fx', 'name': 'flash', 't': th, 'color': 'white', 'alpha': 0.5})
    fr['overlay'] = ov
    fr['_dbg'] = {'faces': faces, 'sun': box}
    return fr


# b2: breezy lateral truck along the street: dog walker, birds on "birds", a too-happy unison wave on "happy".
S3_X = 24.0
S3_ROW = [(st, (S3_X - 4.05 + 2.7 * i, 0.08, -6.0)) for i, st in enumerate(('cit7', 'cit2', 'cit8', 'cit5'))]


def _s03_cam(g):
    t0 = bt('s03_b2')
    u = (g - t0) / (CUT['S03'][1] - t0)
    k = smooth(clamp(u * 1.35))
    x = lerp(-4.0, S3_X, k)
    return {'pos': (x, 3.0, 10.8), 'target': (x, 7.8, -6.0), 'fov': 60}


def _s03_b2(g):
    t = g - bt('s03_b2')
    tbird = g - CUE['s03_birds']
    thap = g - CUE['s03_happy']
    cam = _s03_cam(g)
    if thap >= 0:
        f = 60 - 3.5 * snap(thap, 4 * F, over=0.15)
        cam = dict(cam, fov=f)
    d = SP.aim_dir(cam, 560, 250)     # a pure truck (same orientation): the sun stays put in frame
    size = 420 / max(1.0, SP.sun_px(cam, d, 1.0, 100)[2])
    items = town() + SP.battery_sun(cam, 100, g, dir=d, size=size)
    dbg = {}
    # dog walker (cit4) + Milo's dog on a leash, trotting +X on the house-side sidewalk
    wx = -5.0 + 2.6 * t
    wp = A.walk({'pos': (wx, 0.08, 1.4), 'yaw': 90, 'face': 'smile_big', 'head_yaw': -40,
                 'blink': blink_at(g, 3.0, 0.2)}, t=g, speed=1.3)
    wp['arm_r'] = (40, 10)
    items += A.avatar_items('cit4', wp)
    dph = 2.6 * t / C.DOG['stride']
    dpz = {'pos': (wx + 4.2, 0.08, 2.2), 'yaw': 90, 'walk': dph, 'wag': g * 3.5, 'tongue': 1.0,
           'head_yaw': -25}
    items += C.dog_items(dpz)
    hand = A.hand_matrix('cit4', wp, 'r')[:3, 3]
    items += C.leash(tuple(float(v) for v in hand), C.dog_collar(dpz))
    dbg['walker'] = face_px(cam, 'cit4', wp)
    # a waving neighbour on Milo's lawn (own phase)
    wv = A.wave({'pos': (1.0, 0.0, -2.5), 'yaw': 14, 'face': 'smile_big', 'blink': blink_at(g, 2.6, 0.7)},
                t=g + 0.3, speed=2.0)
    items += A.avatar_items('cit1', wv)
    # birds: three colourful birds sweep across on "birds"
    for i, (y, zb, col, dl) in enumerate(((7.0, -2.0, (255, 214, 40), 0.0), (7.9, -3.5, (80, 170, 255), 0.12),
                                         (6.3, -1.0, (255, 110, 150), 0.22))):
        s = tbird + 0.55 - dl
        if s < 0:
            continue
        bx = _s03_cam(CUE['s03_birds'])['pos'][0] - 9.0 + 15.0 * s
        by = y + 0.6 * math.sin(s * 5 + i)
        items += C.helmet_bird((bx, by, zb), (90, -8, 6 * math.sin(s * 4 + i)), g, flap=s * 4.5 + i * 0.3,
                               helmet=False, scale=2.6, color=col)
    # the too-happy row: individual waves, snapping into perfect unison on "happy"
    faces = []
    for i, (st, pos) in enumerate(S3_ROW):
        yaw = 0.6 * math.degrees(math.atan2(S3_X - pos[0], 12.8 - pos[2]))
        if thap < 0:
            p = A.wave({'pos': pos, 'yaw': yaw, 'face': 'happy', 'blink': blink_at(g, 2.8, i * 0.77)},
                       t=g + i * 0.37, speed=1.6 + 0.25 * i, side='r' if i % 2 else 'l')
        else:
            c = snap(thap, 3 * F, over=0.1)
            sw = 26 * math.sin(2 * math.pi * 2.4 * thap)
            p = {'pos': pos, 'yaw': yaw, 'face': 'smile_big', 'blink': 0.0,
                 'arm_l': (172 * c, -4 + 10 * c + sw * 0.7), 'arm_r': (6, 4), 'head_pitch': -4, 'roll': 3 * math.sin(2 * math.pi * 2.4 * thap),
                 'lift': 0.15 * abs(math.sin(2 * math.pi * 2.4 * thap))}
        items += A.avatar_items(st, p)
        faces.append(face_px(cam, st, p))
    dbg['row'] = faces
    look = SP.phone_look(100, g, center=(cam['pos'][0], 0, 4), radius=34, sun_dir=d)
    post = dict(look.get('post', {}))
    post['saturation'] = post.get('saturation', 1.0) * 1.12
    look['post'] = post
    fr = {'cam': cam, 'items': items, **look}
    fr['_dbg'] = dict(dbg, sun=tuple(round(v) for v in SP.sun_px(cam, d, size, 100)))
    return fr


def s03(t, g):
    if g < bt('s03_b2'):
        return _s03_b1(g)
    return _s03_b2(g)


# ------------------------------------------------------------------ S04 red alert
S4_PEOPLE = [('cit1', (-3.0, 0.08, 4.4), 75, 'walk'), ('cit6', (-0.2, 0.08, 1.8), -8, 'idle'),
             ('cit3', (3.3, 0.08, 3.2), -78, 'walk')]


def _s04_b1(g):
    t = g - CUT['S04'][0]
    tw = g - CUE['s04_twenty']
    tr = g - CUE['s04_red']
    k = smooth(t / (bt('s04_b2') - CUT['S04'][0]))
    cam = {'pos': (0.0, 3.4, 21.0 - 2.0 * k), 'target': (0.0, 7.2, 2.0), 'fov': 48}
    cam = shake(cam, tw, amp=0.12, dur=0.3)
    cam = shake(cam, tr, amp=0.08, dur=0.25, seed=1.0)
    pct = 20 if tw >= 0 else 21
    s_items, d, box = sun(cam, pct, g, at=(540, 320), px=430, prev=21, since=tw)
    items = town() + s_items
    faces = []
    tf = min(g, CUE['s04_twenty'])           # bodies freeze on "twenty" (the walk stops dead)
    for i, (st, pos, yaw, act) in enumerate(S4_PEOPLE):
        if act == 'walk':
            dx = math.sin(math.radians(yaw)) * 1.1 * (tf - CUT['S04'][0])
            dz = math.cos(math.radians(yaw)) * 1.1 * (tf - CUT['S04'][0])
            p = A.walk({'pos': (pos[0] + dx, pos[1], pos[2] + dz), 'yaw': yaw, 'face': 'happy'}, t=tf + i * 0.2,
                       speed=1.2)
        else:
            p = {'pos': pos, 'yaw': yaw, 'face': 'happy', 'arm_l': (6, 5), 'arm_r': (10 + 6 * math.sin(tf * 2 + i), 5),
                 'head_yaw': 10 * math.sin(tf * 1.3 + i)}
        p['blink'] = blink_at(g, 2.8, i * 0.9) if tw < 0 else 0.0
        if tw >= 0:
            # freeze on the ding, then (staggered) heads snap up to the red battery
            lu = snap(tw - 0.25 - i * 0.06, 4 * F, over=0.12)
            p['face'] = 'shocked' if tr < 0 else 'horrified'
            p['head_pitch'] = -26 * lu
            p['head_yaw'] = p.get('head_yaw', 0) * (1 - lu)
            p['yaw'] = yaw + (math.degrees(math.atan2(-p['pos'][0], 21.0 - p['pos'][2])) - yaw) * 0.7 * lu
        items += A.avatar_items(st, p)
        faces.append(face_px(cam, st, p))
    mode = 'alert' if tr >= 0 else 'day'
    look = SP.phone_look(20, g - CUE['s04_red'], mode, center=(0, 0, 8), sun_dir=d)
    if tr < 0 and tw >= 0:
        look = SP.phone_look(21, g, 'day', center=(0, 0, 8), sun_dir=d)
    fr = {'cam': cam, 'items': items, **look}
    fr['_dbg'] = {'faces': faces, 'sun': box}
    return fr


S4B_PEOPLE = [('cit2', (-2.1, 0.08, 2.6), 18, 'panic'), ('cit5', (0.2, 0.08, 0.6), -4, 'horrified'),
              ('cit7', (2.4, 0.08, 2.4), -18, 'shocked')]


def _s04_b2(g):
    t = g - bt('s04_b2')
    tw = g - CUE['s04_warn']
    k = smooth(t / (bt('s04_b3') - bt('s04_b2')))
    cam = {'pos': (0.2, 2.5, 17.6 - 1.0 * k), 'target': (0.2, 7.0, 4.0), 'fov': 46}
    cam = shake(cam, tw, amp=0.12, dur=0.3)
    cam0 = {'pos': (0.2, 2.5, 17.6), 'target': (0.2, 7.0, 4.0), 'fov': 46}
    d = SP.aim_dir(cam0, 540, 310)
    size = 430 / max(1.0, SP.sun_px(cam0, d, 1.0, 20)[2])
    items = town()
    if tw < 0.12:                           # the card pops over the sun: the sun shrinks away under it
        sk = 1.0 - smooth(tw / 0.12) if tw >= 0 else 1.0
        items += SP.battery_sun(cam, 20, g, dir=d, size=size * max(0.05, sk), alpha=sk)
    faces = []
    for i, (st, pos, yaw, face) in enumerate(S4B_PEOPLE):
        p = {'pos': pos, 'yaw': yaw, 'face': face, 'head_pitch': -24, 'arm_l': (6, 8), 'arm_r': (6, 8),
             'blink': 0.0, 'look': (0.0, 1.0)}
        if tw >= -0.04:    # recoil from the pop: lean back, arms up
            c = snap(tw + 0.04 - i * 0.05, 4 * F, over=0.15)
            p.update(face='scream' if i == 1 else 'horrified', bend=-8 * c, head_pitch=-24 - 6 * c,
                     lift=0.3 * math.exp(-max(0.0, tw) * 8) * (tw > 0))
            # only the OUTER arm flies up (an inner arm would cross the middle face from this low angle)
            if i == 0:
                p['arm_l'] = (6 + 140 * c, 8 + 40 * c)
            elif i == 2:
                p['arm_r'] = (6 + 140 * c, 8 + 40 * c)
        else:
            p['head_yaw'] = 3 * math.sin(g * 9 + i)    # trembling
        items += A.avatar_items(st, p)
        faces.append(face_px(cam, st, p))
    fr = {'cam': cam, 'items': items, **SP.phone_look(20, g - CUE['s04_red'], 'alert', center=(0, 0, 6), sun_dir=d)}
    if tw >= 0:
        fr['overlay'] = [{'kind': 'lowbatt', 'xy': (520, 310), 't': tw, 'pct': 20, 'width': 760}]
    fr['_dbg'] = {'faces': faces, 'sun': tuple(round(v) for v in SP.sun_px(cam, d, size, 20))}
    return fr


# b3: half the town runs inside.  Doors (house fronts at z -12; door front face z -11.78).
# All three slams live on the neighbour's house so one vertical frame holds them:
# front door (slam1), the ground-floor window's shutters (slam2), the garage roll-up door (slam3).
DOORS = {'neigh': (14.3, (90, 70, 180)), 'win': (19.1, 'win'), 'garage': (25.0, None)}
DOOR_Z = -11.72
SLAM = {'neigh': 's04_slam1', 'win': 's04_slam2', 'garage': 's04_slam3'}
WIN_Y, WIN_W, WIN_H = 3.8, 2.4, 2.6
POP_Y = {'neigh': 2.4, 'win': WIN_Y, 'garage': 2.6}
# runners: style, start (x, z), door, speed (u/s). They vanish into the dark doorway before its slam.
# (style, start (x, z), door, arrival lead before that door's slam in s)
RUNNERS = [('cit2', (12.0, 0.5), 'neigh', 0.42), ('cit1', (16.5, 2.5), 'neigh', 0.26),
           ('cit6', (19.0, 3.8), 'neigh', 0.08), ('cit5', (22.0, 3.0), 'garage', 0.62),
           ('cit3', (27.0, 1.0), 'garage', 0.40), ('cit7', (21.5, 4.2), 'garage', 0.18)]
SLOW = ('cit8', (28.5, 2.6), 'garage')
SLOW_X = 23.4      # knocks on the left half of the garage door so the door stays readable


def _route(start, door):
    dx = DOORS[door][0]
    a = (start[0], start[1])
    b = (dx, min(1.2, start[1] - 0.6))
    c = (dx, -10.9)
    return a, b, c


def _along(pts, s):
    """position along a polyline after distance s -> (x, z, heading yaw, done)"""
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if s <= L:
            u = s / max(L, 1e-6)
            yaw = math.degrees(math.atan2(b[0] - a[0], b[1] - a[1]))
            return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, yaw, False
        s -= L
    a, b = pts[-2], pts[-1]
    return b[0], b[1], math.degrees(math.atan2(b[0] - a[0], b[1] - a[1])), True


def _route_len(pts):
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))


def _door_items(door, g, t_open):
    """my own swing door + dark doorway over the town's (fixed) door: opens outward from t_open, slams on its cue."""
    from engine import mat_trs
    x, col = DOORS[door]
    ts = g - CUE[SLAM[door]]
    if col == 'win':     # shutters: flung open (sticking out toward us), slammed flat on the cue
        if ts >= 2 * F + 0.5:
            return []
        if g < t_open:
            return []
        ang = 100.0 * smooth((g - t_open) / 0.15) if ts < 0 else 100.0 * max(0.0, 1 - ts / (2 * F))
        it = []
        if ang > 2:
            it.append({'kind': 'box', 'size': (WIN_W, WIN_H, 0.04), 'bevel': False, 'pos': (x, WIN_Y, -11.66),
                       'rot': (0, 0, 0), 'color': (34, 22, 44)})
        for sd in (-1, 1):
            hinge = (x + sd * WIN_W / 2, WIN_Y, -11.62)
            M = mat_trs(hinge, (sd * ang, 0, 0)) @ mat_trs((-sd * WIN_W / 4, 0, 0.05))
            it.append({'kind': 'box', 'size': (WIN_W / 2 - 0.04, WIN_H + 0.2, 0.12), 'm': M, 'color': (40, 160, 172)})
        return it
    if g < t_open or ts >= 2 * F:
        return []
    if col is None:      # the garage: a dark gap under the roll-up door that slams down on its cue
        op = smooth((g - t_open) / 0.2) if ts < 0 else 1 - ts / (2 * F)
        h = 4.6 * op
        return [{'kind': 'box', 'size': (6.0, h, 0.05), 'bevel': False, 'pos': (x, h / 2 + 0.02, -11.78),
                 'rot': (0, 0, 0), 'color': (34, 22, 44)}] if h > 0.05 else []
    if ts < 0:
        ang = 105.0 * snap(g - t_open, 4 * F, over=0.05)
    else:
        ang = 105.0 * (1 - ts / (2 * F))
    hinge = (x - 1.15, 0.5, DOOR_Z + 0.06)
    M = mat_trs(hinge, (-ang, 0, 0)) @ mat_trs((1.15, 2.9, 0.1))
    it = [{'kind': 'box', 'size': (2.25, 5.75, 0.04), 'bevel': False, 'pos': (x, 0.5 + 2.9, DOOR_Z + 0.03),
           'rot': (0, 0, 0), 'color': (34, 22, 44)},
          {'kind': 'box', 'size': (2.3, 5.8, 0.2), 'm': M, 'color': col}]
    return it


def _s04_b3(g):
    t = g - bt('s04_b3')
    dur = CUT['S04'][1] - bt('s04_b3')
    # wide on the whole neighbour house for the three slams, then push in on the garage for the knocker hold
    k0 = 0.12 * smooth(t / (CUE['s04_slam1'] - bt('s04_b3')))
    k = k0 + (1 - k0) * smooth((g - CUE['s04_slam2'] - 0.02) / (CUE['s04_slam3'] + 0.3 - CUE['s04_slam2']))
    cam = {'pos': lerp((19.6, 4.0, 12.5), (23.2, 3.8, 4.0), k), 'target': lerp((19.6, 4.2, -12.0), (23.4, 4.2, -12.0), k),
           'fov': 66 - 8 * k}
    # urgent handheld + a bump on each slam
    cam = handheld(cam, g * 2.2, 0.09, seed=3.0)
    for i, c in enumerate(('s04_slam1', 's04_slam2', 's04_slam3')):
        cam = shake(cam, g - CUE[c], amp=0.22, dur=0.2, freq=26, seed=i)
    items = town()
    ov = [{'kind': 'lowbatt', 'xy': (520, 310), 't': g - CUE['s04_warn'], 'pct': 20, 'width': 760}]
    dbg = {}
    t_open = bt('s04_b3') + 0.1
    for dname in DOORS:
        items += _door_items(dname, g, t_open)
        ts = g - CUE[SLAM[dname]]
        if 0 <= ts < 0.35:
            x = DOORS[dname][0]
            px = project(cam, (x, POP_Y[dname], DOOR_Z + 0.2))
            ov.append({'kind': 'fx', 'name': 'pop', 'xy': (round(px[0]), round(px[1])), 't': ts, 'size': 150})
    # runners
    for i, (st, start, door, lead) in enumerate(RUNNERS):
        pts = _route(start, door)
        v = _route_len(pts) / (CUE[SLAM[door]] - lead - bt('s04_b3'))
        x, z, yaw, done = _along(pts, v * max(0.0, t))
        if done or (z < -10.4):
            continue
        y = 0.5 if (z < -9.8 and door == 'neigh') else 0.08
        p = A.run({'pos': (x, y, z), 'yaw': yaw, 'face': 'panic', 'sweat': 1}, t=g + i * 0.13, speed=2.3)
        p['arm_l'] = (p['arm_l'][0] + 40, 30)   # arms flung up in panic
        p['arm_r'] = (p['arm_r'][0] + 40, 30)
        p['head_yaw'] = 0
        items += A.avatar_items(st, p)
    # the slow one: jogs heavily, reaches the neighbour's door just as it slams, then knocks
    st, start, door = SLOW
    pts = (start, (SLOW_X, 1.0), (SLOW_X, -10.55))
    L = _route_len(pts)
    t_arr = CUE['s04_slam3'] + 0.12 - bt('s04_b3')
    v = L / t_arr
    s = v * max(0.0, t)
    x, z, yaw, done = _along(pts, min(s, L))
    tk = t - t_arr
    if tk < 0:
        p = A.run({'pos': (x, 0.08, z), 'yaw': yaw, 'face': 'panic', 'sweat': 2},
                  t=g, speed=1.5)
    else:
        # knocking: right fist raps the shut door (3 knocks/s), head turns back to us in despair
        kn = abs(math.sin(2 * math.pi * 1.5 * tk))
        turn = smooth((tk - 0.35) / 0.15)
        p = {'pos': (SLOW_X, 0.08, -10.75), 'yaw': 180, 'face': 'panic', 'sweat': 2, 'arm_r': (100 + 22 * kn, -8),
             'arm_l': (20, 14), 'bend': 4 * kn, 'head_yaw': 0 + 0 * turn}
        if tk < 0.1:
            p['lift'] = 0.0
            p['bend'] = -10 * math.exp(-tk * 20)   # bonk into the door
    items += A.avatar_items(st, p)
    dbg['slow'] = face_px(cam, st, p)
    fr = {'cam': cam, 'items': items, **SP.phone_look(20, g - CUE['s04_red'], 'alert', center=(0, 0, -2), radius=40),
          'overlay': ov}
    fr['_dbg'] = dbg
    return fr


def s04(t, g):
    if g < bt('s04_b2'):
        return _s04_b1(g)
    if g < bt('s04_b3'):
        return _s04_b2(g)
    return _s04_b3(g)


SHOTS = {'S01': s01, 'S02': s02, 'S03': s03, 'S04': s04}
