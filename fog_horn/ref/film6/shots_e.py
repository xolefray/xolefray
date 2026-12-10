"""shots_e.py - ACT E (S16 the hardest truth / S17 home / S18 replay bait).  Owner: ANIMATOR E.

Pure functions of g (global seconds).  All sync from CUE / CUT.
Runtime-only addition (no shared file edited): avatar._EXPR gains 'deadpan_talk' (deadpan eyes + talk mouth)
so the deadpan line can flap a small mouth without the eyes popping open.
"""
import math
import numpy as np

from timing import CUT, CUE, FPS
from world import look, blend, W
import world as Wd
import avatar as A
import props as P
import creatures as C
import set_sky as S
import set_town as T
from engine import project, mat_trs, trans, blob_shadow

A._EXPR.setdefault('deadpan_talk', ('deadpan', 'talk', 'flat'))
A._EXPR.setdefault('bored_chew', ('bored', 'talk', 'flat'))

import json as _json, os as _os
with open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), 'audio', 'words.json')) as _f:
    _WORDS = _json.load(_f)


def words_in(shot, beat):
    """[(start, end, word)] of the narration words in a beat (from audio/words.json, never typed)."""
    return [(w['s'], w['e'], w['w']) for w in _WORDS if w['shot'] == shot and w['beat'] == beat]


def word_t(shot, beat, word):
    for s_, e_, w_ in words_in(shot, beat):
        if w_.lower().strip('".,?!') == word:
            return s_
    return None


DBG = {}           # measurements for the test harness (never read back by the shots)
DT = 1.0 / FPS


# ------------------------------------------------------------------ small maths
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, k):
    if isinstance(a, (tuple, list, np.ndarray)):
        return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))
    return a + (b - a) * k


def smooth(k):
    k = clamp(k)
    return k * k * (3 - 2 * k)


def ease_out(k):
    k = clamp(k)
    return 1 - (1 - k) ** 3


def ease_in(k):
    k = clamp(k)
    return k * k


def back_out(k, s=1.7):
    """Overshoot ease (0 -> ~1.1 -> 1)."""
    k = clamp(k) - 1
    return 1 + k * k * ((s + 1) * k + s)


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def sub(a, b):
    return tuple(float(x) - float(y) for x, y in zip(a, b))


def mul(a, s):
    return tuple(float(x) * s for x in a)


def snap(g):
    """Frame-index time (so cue-driven events land on whole frames)."""
    return math.floor(g * FPS + 1e-6) / FPS


def blink_at(t, times, dur=0.16):
    b = 0.0
    for t0 in times:
        u = (t - t0) / dur
        if 0 <= u <= 1:
            b = max(b, math.sin(math.pi * u))
    return b


def shake(t, amp, freq=23.0, seed=0.0):
    return (amp * math.sin(freq * t * 2 * math.pi * 0.37 + seed) * 0.6 + amp * math.sin(freq * t * 1.3 + 1.7 + seed) * 0.4,
            amp * math.sin(freq * t * 1.1 + 0.6 + seed) * 0.7 + amp * math.sin(freq * t * 2.1 + seed) * 0.3)


def px(cam, p):
    x, y, _ = project(cam, p)
    return (float(x), float(y))


def face_px(cam, style, pose, tag):
    """Measure head height (px) and head centre (px); stored in DBG for the test harness."""
    hc = A.head_center(style, pose)
    top = project(cam, add(hc, (0, 0.6, 0)))
    bot = project(cam, add(hc, (0, -0.6, 0)))
    c = project(cam, hc)
    DBG[tag] = (round(abs(bot[1] - top[1])), round(c[0]), round(c[1]))
    return c


def cam_shake(cam, dx, dy):
    """Shift camera pos and target sideways/up in camera space by (dx, dy) world units."""
    p = np.array(cam['pos'], float)
    tg = np.array(cam['target'], float)
    f = tg - p
    f /= np.linalg.norm(f)
    r = np.cross(f, (0, 1, 0))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    d = r * dx + u * dy
    return dict(cam, pos=tuple(p + d), target=tuple(tg + d))


# ------------------------------------------------------------------ Milo + vault + Kevin rig
VAULT_H = 2.4


def milo_vault(style, pose, t, vault_drop=1.2, rock='rock', kevin=True, chew_speed=1.0, kevin_extra=None,
               door=0.0):
    """Milo hugging the vault (lowered a little so Kevin perched on top stays under his chin).
    Returns (items, vault_matrix, kevin_pose)."""
    pose = A.hug_front(pose)
    pose = dict(pose, arm_l=pose.get('arm_l_h', (40, -8)), arm_r=pose.get('arm_r_h', (40, -8)))
    hp = A.hug_point(style, pose)
    yaw, pitch, roll = pose.get('yaw', 0.0), pose.get('pitch', 0.0), pose.get('roll', 0.0)
    R = mat_trs((0, 0, 0), (yaw, pitch, roll))
    down = R[:3, :3] @ np.array([0, -1.18 - vault_drop, -0.15])
    vm = mat_trs(tuple(np.array(hp) + down), (yaw, pitch, roll))
    items = A.avatar_items(style, pose)
    items += P.prop('vault', m=vm, rays=False, door=door)
    top = vm @ np.array([0, VAULT_H, 0.15, 1.0])
    kp = {'pos': tuple(top[:3]), 'yaw': yaw, 'pitch': pitch, 'roll': roll, 'chew': t * chew_speed / 1.2,
          'rock': rock, 'head': 1.0}
    if kevin_extra:
        kp.update(kevin_extra)
    if kevin:
        items += C.turtle_items(kp)
    return items, vm, kp


# ------------------------------------------------------------------ fx helpers (2D overlays)
def fx(name, xy, t, **kw):
    d = {'kind': 'fx', 'name': name, 'xy': (float(xy[0]), float(xy[1])), 't': float(t)}
    d.update(kw)
    return d


# ================================================================== S16
I16 = S.ISLAND(W['island'])
BOOTS16 = (-2.0, 400.0, 1.5)


def _island_static():
    it = S.island_items(W['island'], rays=True, t=0.0)
    it = list(it)
    it += P.prop('gold_boot', pos=(BOOTS16[0] - 0.7, BOOTS16[1], BOOTS16[2]), rot=(14, 0, 0))
    it += P.prop('gold_boot', pos=(BOOTS16[0] + 0.7, BOOTS16[1], BOOTS16[2] + 0.2), rot=(-8, 0, 0))
    return it


def _island(t):
    it = list(S.island_items(W['island'], rays=True, t=t))
    it += P.prop('gold_boot', pos=(BOOTS16[0] - 0.7, BOOTS16[1], BOOTS16[2]), rot=(14, 0, 0))
    it += P.prop('gold_boot', pos=(BOOTS16[0] + 0.7, BOOTS16[1], BOOTS16[2] + 0.2), rot=(-8, 0, 0))
    return it


M0 = I16['milo_land']


def _s16_milo_pos(g):
    """Milo's feet over the whole shot: drift up and toward the edge; slow after b2; frozen from the scratch."""
    gg = min(g, CUE['s16_scratch'])
    t1 = gg - CUE['s16_b1']
    if t1 < 0:
        t1 = 0.0
    d1 = CUE['s16_b2'] - CUE['s16_b1']
    if gg < CUE['s16_b2']:
        k = t1 / d1
        up = 0.4 + 9.0 * (0.35 * k + 0.65 * k * k)
        out = 3.6 * smooth(k)
    else:
        up = 9.4 + 0.9 * (gg - CUE['s16_b2'])
        out = 3.6 + 0.3 * (gg - CUE['s16_b2'])
    return (M0[0] + out * 0.9, M0[1] + up, M0[2] + out * 0.6)


def _s16_b1(g):
    t = max(0.0, g - CUE['s16_b1'])
    feet = _s16_milo_pos(g)
    kick = 2 * math.pi * 2.6 * t
    pose = {'pos': feet, 'yaw': 42, 'face': 'panic', 'glow': 0.35, 'head_pitch': -6, 'head_yaw': -22,
            'leg_l': (-20 + 24 * math.sin(kick), 4), 'leg_r': (-20 - 24 * math.sin(kick), 4),
            'roll': 4 * math.sin(kick * 0.5), 'look': (0.0, -0.3), 'backpack': False}
    items, vm, kp = milo_vault('milo', pose, t, kevin_extra={'yaw': -12})
    hc = A.head_center('milo', pose)
    # camera: above-front-right, follows Milo; the island drops away below-left
    k = t / (CUE['s16_b2'] - CUE['s16_b1'])
    tgt = (feet[0], M0[1] + 0.82 * (feet[1] - M0[1]) + 2.2, feet[2])
    cam = {'pos': add(tgt, (-4.0 - 1.0 * k, 6.5 + 0.5 * k, 19.0 + 1.5 * k)), 'target': add(tgt, (0.2, 3.0, 0)),
           'fov': 36}
    items += _island(t)
    items.append(blob_shadow((feet[0], 400.02, feet[2]), max(0.6, 2.2 - 0.12 * (feet[1] - 400)),
                             alpha=max(0.06, 0.32 - 0.025 * (feet[1] - 400))))
    face_px(cam, 'milo', pose, 'S16b1')
    DBG['boots'] = tuple(round(v) for v in px(cam, BOOTS16))
    fpx = px(cam, feet)
    ov = [fx('lift', (fpx[0], fpx[1] + 20), t, w=300, strength=0.9)]
    return {'cam': cam, 'items': items, **look('space', center=(feet[0], 400, feet[2]), radius=26),
            'overlay': ov}


def _s16_close(g):
    """b2 + b3 close-up.  Camera above-front so Kevin on the vault sits under Milo's chin."""
    sc, dr = CUE['s16_scratch'], CUE['s16_drop']
    gf = min(g, sc)                      # everything freezes at the scratch
    t = gf - CUE['s16_b2']
    feet0 = _s16_milo_pos(gf)
    tb3 = gf - CUE['s16_b3']
    # breath in b2 (rise and settle)
    br = 0.0
    if tb3 < 0:
        br = 0.12 * math.sin(math.pi * clamp((t - 0.35) / 1.1))
    pose = {'pos': feet0, 'yaw': 44, 'head_pitch': -8, 'head_yaw': -36, 'backpack': False, 'lift': br,
            'leg_l': (6 + 4 * math.sin(t * 2.5), 4), 'leg_r': (-4 + 4 * math.sin(t * 2.5 + 1.5), 4),
            'roll': 1.5 * math.sin(t * 1.6)}
    if tb3 < 0:
        pose['face'] = 'eyes_shut'
        pose['glow'] = 0.3
    else:
        # deadpan line, small mouth flaps on the words
        mo = 0.0
        for a, b, _w in words_in('S16', 3):
            if a <= gf < b:
                ph = (gf - a) * 2 * math.pi * 5.5
                mo = 0.18 + 0.17 * abs(math.sin(ph))
        pose['face'] = 'deadpan_talk' if mo > 0 else 'deadpan'
        pose['mouth'] = mo if mo > 0 else None
        # opening the eyes: a quick blink-open over 3 frames at the start of b3
        pose['blink'] = clamp(1 - tb3 / 0.12) * 0.8
        pose['glow'] = 0.3 if gf < sc else 0.0
        pose['look'] = (0.0, 0.25)
    # drop
    dropping = g >= dr
    tdrop = g - dr
    items = []
    cam_feet = feet0
    hc0 = A.head_center('milo', dict(pose, lift=0))
    tgt = add(hc0, (0.75, -0.15, 0.0))
    dirv = np.array([-0.22, 0.36, 1.0])
    dirv /= np.linalg.norm(dirv)
    push = 0.0
    if tb3 < 0:
        push = 0.9 * smooth(t / (CUE['s16_b3'] - CUE['s16_b2']))
    else:
        push = 0.9 + 0.4 * smooth(tb3 / (sc - CUE['s16_b3']))
    dist = 12.9 - push
    cam = {'pos': tuple(np.array(tgt) + dirv * dist), 'target': tgt, 'fov': 34}
    ov = []
    rock_items = []
    if not dropping:
        it, vm, kp = milo_vault('milo', pose, t, kevin_extra={'yaw': -12})
        items += it
        face_px(cam, 'milo', pose, 'S16b2' if tb3 < 0 else 'S16b3')
        DBG['S16kevin'] = tuple(round(v) for v in px(cam, C.turtle_head(kp)))
        if gf < sc:
            fpx = px(cam, feet0)
            ov.append(fx('lift', (fpx[0], min(fpx[1], 1900)), t, w=420, strength=0.8))
        if g >= sc:
            hcp = px(cam, A.head_center('milo', pose))
            ov.append(fx('sweatdrops', (hcp[0] - 170, hcp[1] - 20), g - sc, size=120))
    else:
        # snap down: out of frame within ~3 frames
        fall = 20.0 * tdrop + 900.0 * tdrop * tdrop
        p2 = dict(pose, pos=add(feet0, (0, -fall, 0)), face='scream', glow=0.0, arm_l_h=(70, -8),
                  arm_r_h=(70, -8))
        p2['mouth'] = None
        p2['blink'] = 0.0
        it, vm, kp = milo_vault('milo', p2, t, rock=None, kevin_extra={'yaw': -12})
        items += it
        # Kevin's rock hangs where his mouth was for 3 frames, then drops
        _, _, kp0 = milo_vault('milo', pose, t, kevin=False, kevin_extra={'yaw': -12})
        mouth0 = C.turtle_mouth(kp0)
        hang = 3.0 * DT + 0.11
        if tdrop < hang:
            rp = mouth0
        else:
            tt = tdrop - hang
            rp = add(mouth0, (0, -(8 * tt + 120 * tt * tt), 0))
        rock_items = P.prop('rock', pos=add(rp, (0, -0.25, 0)), rot=(20, 0, 0))
        items += rock_items
        hcp = px(cam, hc0)
        items += P.puff(add(hc0, (0, -1.6, 0.6)), 3.4, tdrop)
        items += P.puff(add(hc0, (0.4, -3.4, 0.9)), 2.6, tdrop - 0.04)
        ov.append(fx('gravity', (hcp[0], hcp[1] + 330), tdrop, w=420, strength=1.0))
        ov.append(fx('speed', (540, 1000), tdrop, dir='down', strength=clamp(1 - tdrop / 0.45)))
    items += _island(gf - CUE['s16_b1'])
    items.append(blob_shadow((feet0[0], 400.02, feet0[2]), 0.8, alpha=0.08))
    return {'cam': cam, 'items': items, **look('space', center=add(feet0, (0, 2, 0)), radius=16), 'overlay': ov}


def s16(t, g):
    if g < CUE['s16_b2']:
        return _s16_b1(g)
    return _s16_close(g)


# ================================================================== S17
YARD = T.TOWN['milo_yard']
POND = T.TOWN['pond']


def _gold_streak_clouds():
    """A column of clouds hugging the fall line so cloud layers visibly rush past the camera."""
    out = []
    specs = [(300, -9, -6, 1.6, 21, True), (284, 10, -14, 2.0, 22, True), (262, -14, -20, 2.2, 23, True),
             (240, 7, -4, 1.4, 24, True), (215, -6, -12, 2.0, 25, True), (190, 12, -8, 1.8, 26, True),
             (168, -11, -4, 1.6, 27, True), (146, 6, -18, 2.4, 28, True), (124, -8, -6, 1.6, 29, False),
             (102, 10, -12, 2.0, 30, False), (84, -12, -16, 2.2, 31, False), (66, 7, -5, 1.5, 32, False),
             (48, -7, -10, 1.8, 33, False)]
    for (y, x, z, s, seed, gold) in specs:
        tint = S.GOLD_TINT if gold else (255, 255, 255)
        out += Wd.nocast(S.cloud((x, y, z), size=s, seed=seed, tint=tint))
    return out


_GS = None


def _fall_y(g):
    t = g - CUT['S17'][0]
    T1 = CUE['s17_b2'] - CUT['S17'][0]
    k = clamp(t / T1)
    return 330.0 - 290.0 * (0.55 * k + 0.45 * k * k)


def _s17_b1(g):
    global _GS
    if _GS is None:
        _GS = _gold_streak_clouds()
    t = g - CUT['S17'][0]
    y = _fall_y(g)
    feet = (0.0, y, 0.0)
    tum = 2 * math.pi * 0.9 * t
    pose = {'pos': feet, 'yaw': 40 + 8 * math.sin(tum * 0.7), 'face': 'scream', 'backpack': False, 'head_yaw': -30,
            'roll': 9 * math.sin(tum), 'pitch': -6 + 5 * math.sin(tum * 1.3 + 1),
            'leg_l': (26 + 20 * math.sin(tum * 2.2), 14), 'leg_r': (-10 - 20 * math.sin(tum * 2.2), 14),
            'head_pitch': -10}
    it, vm, kp = milo_vault('milo', pose, t, kevin_extra={'yaw': -14 + 6 * math.sin(tum * 0.5)})
    hc = A.head_center('milo', pose)
    tgt = add(feet, (-0.6, 3.9, 0.0))
    cam = {'pos': add(tgt, (-4.0, 3.0, 15.0)), 'target': tgt, 'fov': 44, 'roll': 3 * math.sin(tum * 0.6)}
    sx, sy = shake(t, 0.12)
    cam = cam_shake(cam, sx, sy)
    items = list(it) + _GS
    if y > 150:
        items += Wd.gold_sky_layers()
    if y < 140:
        items += Wd.town_sky(mansion=False, layers=(1, 2))
    # look: space/gold high, day low
    if y > 250:
        lk = blend(look('space'), look('gold'), clamp((330 - y) / 80))
    else:
        lk = blend(look('gold'), look('day'), clamp((250 - y) / 180))
    lk['shadows'] = {'strength': 0.3, 'center': add(feet, (0, 2, 0)), 'radius': 14}
    face_px(cam, 'milo', pose, 'S17b1')
    ov = [fx('speed', (540, 1000), t, dir='up', strength=1.0)]
    return {'cam': cam, 'items': items, **lk, 'overlay': ov}


# crater (dark soil blocks), built once
def _crater():
    out = []
    cx, _, cz = YARD
    rng = np.random.default_rng(42)
    out.append({'kind': 'cyl', 'radius': 3.2, 'height': 0.06, 'segments': 28, 'color': (92, 64, 42),
                'pos': (cx, 0.02, cz), 'rot': (0, 0, 0), 'cast': False})
    out.append({'kind': 'cyl', 'radius': 2.4, 'height': 0.06, 'segments': 28, 'color': (70, 48, 32),
                'pos': (cx, 0.04, cz), 'rot': (0, 0, 0), 'cast': False})
    for i in range(16):
        a = 2 * math.pi * i / 16 + rng.uniform(-0.12, 0.12)
        r = 3.15 + rng.uniform(-0.15, 0.25)
        h = 0.35 + rng.uniform(0, 0.3)
        sz = (0.9 + rng.uniform(0, 0.5), h, 0.7 + rng.uniform(0, 0.3))
        col = (110, 78, 50) if i % 2 else (96, 68, 44)
        out.append({'kind': 'box', 'size': sz, 'color': col, 'bevel': True,
                    'm': mat_trs((cx + r * math.cos(a), h * 0.4, cz + r * math.sin(a)),
                                 (math.degrees(-a) + 90, 0, rng.uniform(-18, 18) * (1 if i % 2 else -1)))})
    # torn grass tufts on the rim
    for i in range(10):
        a = 2 * math.pi * (i + 0.5) / 10
        r = 3.6 + rng.uniform(0, 0.3)
        out.append({'kind': 'box', 'size': (0.5, 0.28, 0.4), 'color': (88, 170, 70), 'bevel': True,
                    'm': mat_trs((cx + r * math.cos(a), 0.2, cz + r * math.sin(a)), (rng.uniform(0, 90), 25, 15))})
    return out


_CRATER = None
CLODS = [((-1.0, 0.0, 0.9), 7.0, 5.0, 0.0, (88, 170, 70)), ((1.2, 0.0, 0.6), 8.5, 6.0, 1.0, (98, 68, 44)),
         ((-0.4, 0.0, 1.2), 9.5, 4.5, 2.0, (88, 170, 70)), ((0.9, 0.0, -0.6), 7.5, 4.0, 3.0, (98, 68, 44)),
         ((-1.2, 0.0, -0.4), 6.5, 5.5, 4.0, (88, 170, 70)), ((0.2, 0.0, 1.0), 10.0, 3.0, 5.0, (110, 78, 50))]
COINS = [((-1.0, 0.0, 0.8), 6.5, 3.2, 0.0), ((1.1, 0.0, 0.9), 7.2, 3.6, 1.0), ((0.4, 0.0, 1.0), 8.0, 2.4, 2.0),
         ((-0.6, 0.0, 1.1), 5.8, 4.2, 3.0), ((1.4, 0.0, 0.2), 6.0, 3.0, 4.0)]


def _ballistic(t, vy, vh, d, gr=26.0, bounce=0.45, nb=2):
    """Height and horizontal distance of a bouncing piece after t seconds."""
    h = 0.0
    tt = t
    v = vy
    x = 0.0
    for _ in range(nb + 1):
        tf = 2 * v / gr
        if tt < tf:
            h = v * tt - 0.5 * gr * tt * tt
            x += vh * tt
            return h, x, False
        tt -= tf
        x += vh * tf
        v *= bounce
        vh *= 0.6
    return 0.0, x, True


TEN_T = word_t('S17', 2, 'ten')
SEAT = (YARD[0] - 1.3, 0.0, YARD[2] + 0.3)       # where Milo sits
VSPOT = (YARD[0] + 1.1, 0.06, YARD[2] + 1.0)      # vault base in the crater (to his front-left side)


def _s17_b2(g):
    global _CRATER
    if _CRATER is None:
        _CRATER = _crater()
    th = snap(g + 1e-4) - CUE['s17_thud']           # time since impact (>= 0 on the impact frame)
    t = g - CUE['s17_b2']
    items = list(T.town_items())          # camera sees only the house front: no sky layers needed
    base_cam = {'pos': (YARD[0] - 1.2, 4.2, YARD[2] + 17.5), 'target': (YARD[0] - 0.9, 3.1, YARD[2]), 'fov': 40}
    ov = []
    if th < 0:
        # streaking in from the top during the 2 frames before the cue
        k = clamp(1 + th / (2.0 * DT + 0.02))     # 0 at ~2 frames before, 1 at impact
        y = 12.0 * (1 - k)
        pose = {'pos': (SEAT[0] + 0.4, y, SEAT[2]), 'yaw': 10, 'face': 'scream', 'backpack': False,
                'leg_l': (20, 8), 'leg_r': (-10, 8), 'squash': 1.12}
        it, vm, kp = milo_vault('milo', pose, t)
        items += it
        cam = base_cam
        ov.append(fx('speed', (540, 1000), t + 0.3, dir='down', strength=1.0))
        items += P.trail(add(pose['pos'], (0, 14, 0)), add(pose['pos'], (0, 5, 0)), 3.0, (255, 255, 255))
        return {'cam': cam, 'items': items, **look('day', center=YARD, radius=20), 'overlay': ov}
    items += _CRATER
    # Milo sitting in the crater, hugging the vault beside him
    sq = 1.0
    if th < 0.1:
        sq = 0.78
    elif th < 0.3:
        sq = 0.78 + 0.22 * back_out((th - 0.1) / 0.2)
    blinks = [0.9, 1.5, 2.25]
    pose = A.sit_ground({'pos': SEAT, 'yaw': 32, 'face': 'stunned', 'backpack': False, 'squash': sq,
                         'blink': blink_at(th, blinks), 'head_pitch': -4, 'head_yaw': -8})
    pose['arm_l'] = (70, -26)
    pose['arm_r'] = (64, 12)
    hairbob = 0.0
    items += A.avatar_items('milo', pose)
    vb = 1.0
    if th < 0.1:
        vb = 0.85
    # vault (sits in the crater, door facing camera-ish), Kevin on top chewing, unbothered
    vm = mat_trs(VSPOT, (-14, 0, 0)) @ np.diag([1, vb, 1, 1])
    items += P.prop('vault', m=vm, rays=False)
    top = vm @ np.array([0, VAULT_H, 0.1, 1.0])
    kp = {'pos': tuple(top[:3]), 'yaw': -14, 'chew': th / 1.2, 'rock': 'rock', 'squash': 1.0 if th > 0.1 else 0.8}
    items += C.turtle_items(kp)
    # clods and coins
    for (o, vy, vh, ph, col) in CLODS:
        h, d, done = _ballistic(th, vy, vh, 0, gr=30.0, bounce=0.3, nb=1)
        dirx = o[0] / max(0.3, math.hypot(o[0], o[2]))
        dirz = o[2] / max(0.3, math.hypot(o[0], o[2]))
        r0 = 3.0
        p = (YARD[0] + dirx * (r0 + d), 0.2 + h, YARD[2] + dirz * (r0 + d))
        items.append({'kind': 'box', 'size': (0.45, 0.4, 0.45), 'color': col, 'bevel': True,
                      'm': mat_trs(p, (ph * 50 + th * 400 * (0 if done else 1), th * 300 * (0 if done else 1), 0))})
    for (o, vy, vh, ph) in COINS:
        h, d, done = _ballistic(th, vy, vh, 0, gr=28.0, bounce=0.5, nb=3)
        n = math.hypot(o[0], o[2])
        p = (YARD[0] + o[0] / n * (1.5 + d) * 0.9, h, YARD[2] + o[2] / n * (1.0 + d) * 0.4 + 1.0)
        if done:
            items += P.prop('coin', pos=p, flat=True, rot=(ph * 40, 0, 0))
        else:
            items += P.prop('coin', pos=add(p, (0, 0.45, 0)), rot=(th * 720 + ph * 60, 0, th * 300))
    # camera: hard shake for ~0.4 s, then a gentle push
    cam = dict(base_cam)
    k = smooth((th - 0.4) / 2.2)
    cam = {'pos': lerp(base_cam['pos'], (YARD[0] - 1.2, 3.8, YARD[2] + 15.0), k),
           'target': base_cam['target'], 'fov': 40}
    tp = g - TEN_T
    if tp >= 0:                                     # zoom punch on "ten billion"
        kp2 = back_out(clamp(tp / 0.13), 2.0)
        cam['fov'] = 40 - 8 * kp2
        cam['target'] = lerp(base_cam['target'], (YARD[0] - 0.4, 2.9, YARD[2] + 0.4), kp2)
        items += P.sparkle(add(VSPOT, (0.6, 2.0, 1.3)), 1.2, tp)
        items += P.sparkle(add(VSPOT, (-0.7, 1.0, 1.3)), 0.9, tp + 0.3)
    amp = 0.55 * clamp(1 - th / 0.42) ** 1.5
    sx, sy = shake(th, amp, freq=30)
    cam = cam_shake(cam, sx, sy)
    face_px(cam, 'milo', pose, 'S17b2')
    gp = px(cam, (YARD[0], 0, YARD[2] + 1.0))
    ov.append(fx('dust', gp, th, size=260))
    ov.append(fx('shock', gp, th, size=430, flat=0.3))
    if th < 0.4:
        ov.append(fx('stars', px(cam, add(A.head_top('milo', pose), (0, 0.3, 0))), th, size=140))
    items += P.puff(add(YARD, (0, 0.6, 1.0)), 5.0, th)
    return {'cam': cam, 'items': items, **look('day', center=YARD, radius=18), 'overlay': ov}


# --- pond wide
KYAW = -17.0
_KD = (math.sin(math.radians(KYAW)), math.cos(math.radians(KYAW)))
KEV_RIM = (POND[0] + 0.9 + 1.6 * _KD[0], 0.62, POND[2] + 1.45 * _KD[1])     # on the front rim, back to the pond
KEV_POND = (POND[0] + 0.7, 0.26, POND[2] - 0.1)


def _kevin_pond(g):
    ts = snap(g + 1e-4) - CUE['s17_splash']
    if ts < -0.25:
        kp = {'pos': KEV_RIM, 'yaw': KYAW, 'crown': True, 'rock': 'nugget', 'chew': (g - CUE['s17_b3']) / 1.6}
        return kp, None
    if ts < 0:
        # tips back over the rim
        k = ease_in((ts + 0.25) / 0.25)
        p = lerp(KEV_RIM, (KEV_RIM[0] - 0.9 * _KD[0], 0.9, KEV_RIM[2] - 0.9 * _KD[1]), k)
        return {'pos': p, 'yaw': KYAW, 'pitch': -60 * k, 'crown': True, 'rock': 'nugget'}, None
    # plop: dips, bobs up, settles floating
    if ts < 0.55:
        k = ts / 0.55
        sink = 0.3 + 0.35 * math.sin(math.pi * k) * (1 - k * 0.5)
        pitch = -60 * (1 - back_out(k))
        p = lerp((KEV_RIM[0] - _KD[0], 0.4, KEV_RIM[2] - _KD[1]), KEV_POND, ease_out(ts / 0.3))
    else:
        sink = 0.3 + 0.04 * math.sin((ts - 0.55) * 3.0)
        pitch = 0.0
        p = KEV_POND
    kp = {'pos': p, 'yaw': KYAW, 'pitch': pitch, 'crown': True, 'rock': 'nugget', 'sink': sink,
          'chew': max(0.0, ts - 0.5) / 1.8}
    return kp, ts


MILO_POND = (POND[0] - 3.0, 0.0, POND[2] + 2.4)
GMA_POND = (POND[0] + 3.3, 0.0, POND[2] + 1.2)
POND_EYE = (POND[0] - 6.0, 13.0, POND[2] + 20.0)
POND_TGT = (POND[0] + 0.3, 3.6, POND[2] + 0.2)
POND_FOV = 46


def _yard_people(g, wave=False):
    tb = g - CUE['s17_b3']
    tw = g - CUE['s17_b4']
    mp = {'pos': MILO_POND, 'yaw': 8, 'face': 'happy', 'backpack': False, 'head_pitch': -24,
          'blink': blink_at(tb, [0.7, 2.6])}
    gp = {'pos': GMA_POND, 'yaw': -36, 'face': 'relieved', 'head_pitch': -22,
          'blink': blink_at(tb, [1.4, 3.1]),
          'arm_r': (50, -22), 'prop_r': {'name': 'teacup', 'rot': (0, 50, 0), 'offset': (0, 0, 0.5)}}
    if wave and tw >= 0:
        k = back_out(clamp(tw / 0.2))
        w = A.wave({}, tw, 'r')
        a = w['arm_r']
        mp['arm_r'] = (a[0] * k, a[1] * k)
        mp['head_pitch'] = -22 * smooth(tw / 0.25)
        mp['look'] = (0.0, 0.8)
        mp['face'] = 'smile_big'
        w2 = A.wave({}, tw + 0.2, 'l', speed=1.8)
        a2 = w2['arm_l']
        gp['arm_l'] = (a2[0] * k, a2[1] * k)
        gp['head_pitch'] = -20 * smooth(tw / 0.3)
        gp['look'] = (0.0, 0.8)
        gp['face'] = 'relieved'
    return mp, gp


def _pond_cam(g):
    tb = g - CUE['s17_b3']
    k = smooth(tb / 3.0)
    pos = lerp(POND_EYE, lerp(POND_EYE, POND_TGT, 0.09), k)
    tgt = POND_TGT
    fov = POND_FOV
    ts = g - CUE['s17_splash']
    if ts >= 0:                                   # small punch on the splash
        kp = back_out(clamp(ts / 0.13), 2.0)
        fov = POND_FOV - 3.0 * kp
        tgt = add(tgt, (0.0, -0.5 * kp, 0.0))
    tw = g - CUE['s17_b4']
    if tw >= 0:                                   # they look up: tilt up a touch
        tgt = add(tgt, (0.0, 1.0 * smooth(tw / 0.8), 0.0))
    return {'pos': pos, 'target': tgt, 'fov': fov}


def _s17_wide(g):
    tb = g - CUE['s17_b3']
    items = list(T.town_items(pond=True))
    mp, gp = _yard_people(g, wave=g >= CUE['s17_b4'])
    items += A.avatar_items('milo', mp) + A.avatar_items('grandma', gp)
    kp, ts = _kevin_pond(g)
    items += C.turtle_items(kp)
    # the vault behind, door ajar, coins spilling
    vpos = (POND[0] + 0.9, 0.0, POND[2] - 4.6)
    items += P.prop('vault', pos=vpos, rot=(-14, 0, 0), door=0.45, rays=False)
    for i, (dx, dz, r) in enumerate([(0.2, 1.6, 0), (0.9, 2.1, 30), (-0.4, 2.4, 60), (0.5, 2.9, 10), (1.3, 1.5, 80),
                                     (-0.8, 1.9, 40), (0.0, 3.4, 20)]):
        items += P.prop('coin', pos=(vpos[0] + dx, 0.02 + 0.1 * (i % 2), vpos[2] + dz), flat=True, rot=(r, 0, 0))
    items += P.prop('cash', pos=(vpos[0] - 1.0, 0.0, vpos[2] + 1.8), rot=(25, 0, 0))
    # sparkles on the gold
    items += P.sparkle((POND[0] - 1.6, 0.6, POND[2] + 0.4), 0.9, tb)
    items += P.sparkle((POND[0] + 1.9, 0.6, POND[2] - 0.3), 0.8, tb + 0.4)
    if ts is not None:
        items += P.burst((KEV_POND[0], 0.5, KEV_POND[2] + 0.4), ts, n=20, color=(255, 214, 90), speed=4.0, gravity=9.0)
    cam = _pond_cam(g)
    face_px(cam, 'milo', mp, 'S17b3_milo')
    face_px(cam, 'grandma', gp, 'S17b3_gma')
    DBG['S17b3_kev'] = tuple(round(v) for v in px(cam, C.turtle_head(kp)))
    return {'cam': cam, 'items': items, **look('day', center=POND, radius=16), 'overlay': []}


MOON_P, MOON_R = W['moon_day']
YARD_EYE = lerp(POND_EYE, POND_TGT, 0.06)


def _moon_cam(k):
    """k 0 = the pond camera at the start of the whip, 1 = locked on the moon riders."""
    c0 = _pond_cam(CUE['s17_twinkle'] - 5 * DT)
    eye = np.array(c0['pos'])
    tgt = _rider_mid()
    d0 = np.array(c0['target']) - eye
    d1 = np.array(tgt) - eye
    d0 /= np.linalg.norm(d0)
    d1 /= np.linalg.norm(d1)
    d = d0 * (1 - k) + d1 * k
    d /= np.linalg.norm(d)
    fov = math.exp(math.log(c0['fov']) * (1 - k) + math.log(MOON_FOV) * k)
    return {'pos': tuple(eye), 'target': tuple(eye + d * 50), 'fov': fov}


MOON_FOV = 14.0


def _toward():
    v = np.array(POND_EYE) - np.array(MOON_P)
    return tuple(v / np.linalg.norm(v))


def _rider_mid():
    r = S.moon_rider(MOON_P, MOON_R, toward=_toward())
    return add(r, (1.6, 2.6, 0))


def _s17_moon(g):
    tw = g - CUE['s17_twinkle']
    WHIP = 5 * DT
    k = smooth(clamp((g - (CUE['s17_twinkle'] - WHIP)) / WHIP))
    k = back_out(clamp((g - (CUE['s17_twinkle'] - WHIP)) / WHIP), 1.2) if k > 0 else 0
    cam = _moon_cam(k)
    items = []
    items += S.moon_items(MOON_P, MOON_R, phase='day', toward=_toward())
    r = S.moon_rider(MOON_P, MOON_R, toward=_toward())
    tl = max(0.0, g - (CUE['s17_twinkle'] - WHIP))
    # face the camera
    tv = _toward()
    yaw = math.degrees(math.atan2(tv[0], tv[2]))
    vp = A.float_idle({'pos': add(r, (-0.6, 0, 0)), 'yaw': yaw + 8, 'face': 'nervous_smile', 'boots': None,
                       'shades': False, 'roll': -6}, tl)
    vp = A.wave(vp, tl, 'r', speed=1.6)
    vp['head_pitch'] = 8
    np_ = A.float_idle({'pos': add(r, (4.4, 1.0, 0.4)), 'yaw': yaw - 10, 'face': 'happy', 'roll': 8}, tl + 0.7)
    np_ = A.wave(np_, tl + 0.3, 'l', speed=2.2)
    items += A.avatar_items('vince', vp) + A.avatar_items('neighbor', np_)
    if k < 0.98:
        items += list(T.town_items(pond=True)) + Wd.town_sky(mansion=False, layers=(0, 1, 2))
        mp, gp = _yard_people(g, wave=True)
        items += A.avatar_items('milo', mp) + A.avatar_items('grandma', gp)
        kp, _ = _kevin_pond(g)
        items += C.turtle_items(kp)
    face_px(cam, 'vince', vp, 'S17b4_vince')
    face_px(cam, 'neighbor', np_, 'S17b4_nb')
    top = project(cam, A.head_top('vince', vp))
    bot = project(cam, vp['pos'])
    DBG['S17b4_vince_h'] = round(abs(bot[1] - top[1]))
    ov = []
    if 0 < k < 1 and tw < 0.05:
        ov.append(fx('speed', (540, 1000), tl, dir='radial', strength=0.8))
    if tw >= 0:
        ov.append(fx('sparkle', px(cam, add(MOON_P, (MOON_R * 0.55, MOON_R * 0.5, 0))), tw, size=90))
    lk = look('day', center=r, radius=14)
    lk['sky'] = dict(lk['sky'], glow=None) if False else lk['sky']
    return {'cam': cam, 'items': items, **lk, 'overlay': ov}


def s17(t, g):
    if g < CUE['s17_b2']:
        return _s17_b1(g)
    if g < CUE['s17_b3']:
        return _s17_b2(g)
    if g < CUE['s17_twinkle'] - 5 * DT:
        return _s17_wide(g)
    return _s17_moon(g)


# ================================================================== S18
KID = W['kid']


def _kid_pose(g):
    t = g - CUT['S18'][0]
    tb = g - CUE['s18_bite']
    pose = A.float_idle({'pos': KID, 'yaw': 8, 'face': 'bored', 'look': (-0.15, -0.1)}, t * 0.8)
    pose['blink'] = blink_at(t, [1.5, 2.65])
    # sandwich in the screen-left hand ('l'), toothbrush in the screen-right hand ('r')
    pose['arm_r'] = (42, -20)
    pose['prop_r'] = {'name': 'toothbrush', 'rot': (0, 70, 0)}
    arm_l = (36, -14)
    face = 'bored'
    mouth = None
    # bite: arm to mouth and back in ~0.4 s around the cue
    if -0.22 <= tb < 0.2:
        u = (tb + 0.22) / 0.42
        k = math.sin(math.pi * clamp(u)) ** 0.7
        arm_l = (36 + 92 * k, -14 - 26 * k)
        if tb < 0:
            face = 'bored_chew'
            mouth = 0.2 + 0.6 * k
    if tb >= 0.0:
        # chew a couple of times
        if tb < 0.45:
            face = 'bored_chew'
            mouth = 0.12 + 0.2 * abs(math.sin(tb * 2 * math.pi * 2.2))
        else:
            face = 'raised_brow'
    if g >= CUE['s18_b3']:
        face = 'deadpan'
        mouth = None
        pose['look'] = (0.0, 0.0)
    pose['face'] = face
    pose['mouth'] = mouth
    pose['arm_l'] = arm_l
    pose['prop_l'] = {'name': 'sandwich', 'rot': (0, 90, 0), 'bitten': True,
                      'offset': (0, 0, 0)}
    return pose


def s18(t, g):
    g = min(g, CUE['s18_freeze'])
    t = g - CUT['S18'][0]
    pose = _kid_pose(g)
    hc = A.head_center('tbkid', pose)
    items = list(Wd.kid_cloud_items()) + Wd.town_sky(mansion=False) + list(T.town_items())
    items += A.avatar_items('tbkid', pose)
    items += P.prop('nest', pos=add(A.head_top('tbkid', pose), (0, -0.32, 0)), rot=(20, 0, 0))
    hc0 = A.head_center('tbkid', dict(pose, lift=0, roll=0))
    if g < CUE['s18_b2']:
        dist = 10.5 - 0.4 * smooth((g - CUT['S18'][0]) / 1.3)
        tgt = add(hc0, (0, 0.02, 0))
    elif g < CUE['s18_b3']:
        dist = 10.1 - 0.5 * smooth((g - CUE['s18_b2']) / (CUE['s18_b3'] - CUE['s18_b2']))
        tgt = add(hc0, (0, 0.02, 0))
    else:
        tz = g - CUE['s18_b3']
        k = back_out(clamp(tz / (4 * DT)), 1.4)
        dist = 9.6 - 1.8 * k
        hl = lerp(hc0, hc, k)                       # lock onto the bobbing head as the zoom lands
        tgt = add(hl, (0, -0.06, 0))
    dirv = np.array([0.12, 0.08, 1.0])
    dirv /= np.linalg.norm(dirv)
    cam = {'pos': tuple(np.array(tgt) + dirv * dist), 'target': tgt, 'fov': 34}
    face_px(cam, 'tbkid', pose, 'S18')
    ov = []
    if g >= CUE['s18_b3']:
        span = CUE['s18_freeze'] - CUE['s18_b3']
        te = (g - CUE['s18_b3']) * 1.75 / span
        ov.append({'kind': 'endcard', 't': te, 'lines': ['DID YOU SPOT HIM', 'ALL 3 TIMES?'], 'y': 1260})
    return {'cam': cam, 'items': items, **look('day', shadows=None), 'overlay': ov}


SHOTS = {'S16': s16, 'S17': s17, 'S18': s18}
