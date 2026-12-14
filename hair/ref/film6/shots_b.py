"""shots_b.py - ACT B animator: S05 Vince and his floating mansion, S06 two inches / penny / diamond bonk,
S07 Kevin (deadpan), S08 mirror bootcamp.

Every frame is a pure function of g (global seconds). All sync from timing.CUE / CUT and audio/words.json.
MEAS is a debug dict (measured face sizes etc.) filled by the setup that rendered last; harmless in the film.
"""
import json
import math
import os

import numpy as np

import avatar as A
import creatures as C
import props as P
import set_sky as S
import set_town as T
import set_bedroom as B
import world as Wd
from engine import project, blob_shadow
from timing import CUT, CUE
from world import look, W

_D = os.path.dirname(os.path.abspath(__file__))
FPS = 30.0
DT = 1.0 / FPS
MEAS = {}

with open(os.path.join(_D, 'audio', 'words.json')) as _f:
    _WORDS = json.load(_f)


def _word(w, shot, which='s', n=0):
    """Start ('s') or end ('e') time of the n-th occurrence of word w inside a shot (from words.json)."""
    hits = [x for x in _WORDS if x['shot'] == shot and x['w'].lower().strip('.,!?"') == w.lower()]
    return hits[n][which]


# ----------------------------------------------------------------- maths helpers
def _cl(x, a=0.0, b=1.0):
    return a if x < a else (b if x > b else x)


def _sm(u):
    u = _cl(u)
    return u * u * (3 - 2 * u)


def _eo(u):                      # ease out cubic
    u = _cl(u)
    return 1 - (1 - u) ** 3


def _ei(u):
    u = _cl(u)
    return u * u * u


def _back(u, s=1.7):             # ease-out with overshoot (0 -> 1, peaks ~1.1)
    u = _cl(u) - 1
    return u * u * ((s + 1) * u + s) + 1


def _lerp(a, b, k):
    if isinstance(a, (tuple, list)):
        return tuple(x + (y - x) * k for x, y in zip(a, b))
    return a + (b - a) * k


def _v(*a):
    return np.array(a, dtype=float)


def _add(p, d):
    return tuple(float(x) + float(y) for x, y in zip(p, d))


def _cam(pos, target, fov, roll=0.0):
    return {'pos': tuple(float(x) for x in pos), 'target': tuple(float(x) for x in target), 'fov': float(fov),
            'roll': float(roll)}


def _punch(tl, t0, amount=0.2, n=4):
    """fov multiplier for a zoom punch starting at local time t0: down by `amount` over n frames with a
    little overshoot, then settles."""
    u = (tl - t0) / (n * DT)
    if u <= 0:
        return 1.0
    if u < 1:
        return 1.0 - amount * _back(u, 2.2)
    return 1.0 - amount


def _blink(g, period=3.1, phase=0.0, dur=0.16):
    """Periodic quick blink 0..1."""
    u = ((g + phase) % period) / dur
    return math.sin(math.pi * u) if u < 1 else 0.0


def _shake(g, t0, dur=0.3, amp=0.25, freq=27.0):
    """Decaying deterministic shake offset (x, y) in world units, starting at t0 (global)."""
    u = g - t0
    if u < 0 or u > dur:
        return (0.0, 0.0)
    k = (1 - u / dur) ** 2 * amp
    return (k * math.sin(u * freq * 6.283 * 0.5 + 0.7), k * math.cos(u * freq * 6.283 * 0.43 + 0.2))


def _shaken(cam, g, t0, dur=0.3, amp=0.25):
    dx, dy = _shake(g, t0, dur, amp)
    p = _v(*cam['pos']); tg = _v(*cam['target'])
    f = tg - p; f /= np.linalg.norm(f)
    r = np.cross(f, (0, 1, 0)); r /= (np.linalg.norm(r) + 1e-9)
    u = np.cross(r, f)
    off = r * dx + u * dy
    return dict(cam, pos=tuple(p + off), target=tuple(tg + off))


def _px(cam, xyz):
    x, y, _ = project(cam, tuple(xyz))
    return (float(x), float(y))


def _measure(tag, cam, style, pose):
    hc = A.head_center(style, pose); ht = A.head_top(style, pose)
    c = _px(cam, hc); top = _px(cam, ht)
    sc = float(pose.get('scale', 1.0)) * float(A._style(style).get('scale', 1.0))
    chin = _px(cam, _add(hc, (0, -0.6 * sc, 0))); brow = _px(cam, _add(hc, (0, 0.6 * sc, 0)))
    MEAS[tag] = {'head_px': (round(c[0]), round(c[1])), 'face_h': round(abs(chin[1] - brow[1])),
                 'hair_top_y': round(top[1])}


def _fx(name, xy, t, **kw):
    d = {'kind': 'fx', 'name': name, 'xy': (float(xy[0]), float(xy[1])), 't': float(t)}
    d.update(kw)
    return d


# ================================================================= S05 VINCE
_S05_0 = CUT['S05'][0]
_M = S.MANSION(W['mansion'], 0)
_FLOATING = _word('floating', 'S05')
_TOWN_SKY = None


def _sky_items(mansion=True, layers=(0, 1, 2)):
    return Wd.town_sky(mansion=mansion, layers=layers)


def _vince_bal(g, face='smug', **kw):
    p = A.arms_crossed({'pos': _M['balcony_lean'], 'yaw': 0, 'face': face})
    br = math.sin((g - _S05_0) * 2.2)
    p['bend'] = 1.5 * br
    p['head_pitch'] = -4 + 1.5 * br
    p['blink'] = _blink(g, 3.3, 0.4)
    p.update(kw)
    return p


_CB = _M['chain_bottoms'][1]          # front-right chain anchor (60, 4.3, -26): open cross street, no house
_CT = _M['chain_tops'][1]
_VHEAD = A.head_center('vince', _vince_bal(CUT['S05'][0])) if False else None


def _crane(k):
    """Own S05 crane: street corner beside the front-right chain anchor -> up the chain -> Vince."""
    e = _sm(k)
    hc = (30.0, 55.9, -27.3)
    p0 = (55.5, 1.4, -9.0)
    p1 = (33.5, 54.4, -9.0)
    # rise first, travel in later (stays clear of the pink house roof which ends at x 50)
    pos = (_lerp(p0[0], p1[0], _sm(_cl(e * 1.25 - 0.15))), _lerp(p0[1], p1[1], e), _lerp(p0[2], p1[2], e))
    if e < 0.55:
        tgt = _lerp(_add(_CB, (0, -1.0, 0)), _CT, _sm(e / 0.55))
    else:
        tgt = _lerp(_CT, _add(hc, (0, 0.15, 0)), _sm((e - 0.55) / 0.45))
    return _cam(pos, tgt, _lerp(60, 38, e))


def _s05_b1(t, g):
    k = (g - CUT['S05'][0]) / (CUE['s05_b2'] - CUT['S05'][0] - 0.35)
    cam = _crane(k)
    if k > 1:                                   # settle: slow arrogant push-in on Vince
        cam['fov'] *= 1 - 0.1 * _sm((k - 1) / 0.35)
    v = _vince_bal(g)
    if k > 0.85:                                # chin up, a slow smug nod for the trumpet
        v['head_pitch'] = -4 - 6 * _sm((k - 0.85) / 0.3)
    items = list(T.town_items()) + _sky_items() + A.avatar_items('vince', v)
    _measure('vince', cam, 'vince', v)
    return {'cam': cam, 'items': items, **look('day', center=_M['balcony'], radius=40)}


_BOOT_STAND = (30.0, 51.8, -32.7)      # insert only: Vince a few steps back on the deep balcony


def _s05_boots(t, g):
    tb = g - CUE['s05_b2']
    v = A.arms_crossed({'pos': _BOOT_STAND, 'yaw': 0, 'face': 'smug'})
    # a little proud heel-bounce: rises 0.12 and settles (boots plant with a tiny squash)
    v['lift'] = 0.10 * math.sin(math.pi * _cl(tb / 0.5))
    fl = A.foot_matrix('vince', v, 'r')[:3, 3]
    fr_ = A.foot_matrix('vince', v, 'l')[:3, 3]
    mid = (np.array(fl) + np.array(fr_)) / 2
    push = _sm(tb / 1.0)
    dist = 5.0 - 0.3 * push
    tgt = (mid[0], 51.8 + 1.75, mid[2])
    cam = _cam((mid[0] + 0.3, 54.3, mid[2] + dist), tgt, 74)
    items = Wd.town_sky(mansion=True, layers=(1, 2)) + A.avatar_items('vince', v)
    gl = [P.glow((mid[0] + dx, 52.9, mid[2] + 0.8), 1.4, (255, 220, 120), 0.35) for dx in (-0.7, 0.7)]
    items += gl
    a = _px(cam, (fl[0], 53.1, fl[2] + 0.7)); b = _px(cam, (fr_[0], 53.1, fr_[2] + 0.7))
    MEAS['boots_px'] = (round(a[0]), round(a[1]), round(b[0]), round(b[1]))
    MEAS['boot_span'] = round(abs(_px(cam, (mid[0] - 1.45, 52.6, mid[2] + 0.4))[0] -
                                  _px(cam, (mid[0] + 1.45, 52.6, mid[2] + 0.4))[0]))
    ov = [_fx('sparkle', (a[0] - 40, a[1] - 90), tb, size=150, n=3),
          _fx('sparkle', (b[0] + 40, b[1] - 10), tb + 0.3, size=130, n=3)]
    lk = look('day', center=_BOOT_STAND, radius=12)
    lk['post'] = dict(lk['post'], bloom=0.45)
    return {'cam': cam, 'items': items, **lk, 'overlay': ov}


def _s05_wide(t, g):
    tb = g - _FLOATING
    k = _sm(tb / (CUE['s05_b3'] - _FLOATING + 0.4))
    base = _M['wide_cam']
    pos = _lerp(base['pos'], (18.0, 33.0, 26.0), k)
    cam = _cam(pos, _lerp(_add(base['target'], (0, 6, 0)), (30.0, 55.0, -40.0), k), 50)
    v = A.arms_crossed({'pos': _M['balcony_lean'], 'yaw': 0, 'face': 'smug'})
    items = list(T.town_items()) + _sky_items() + A.avatar_items('vince', v)
    _measure('vince', cam, 'vince', v)
    return {'cam': cam, 'items': items, **look('day', center=(30, 0, -20), radius=70)}


_FLICK = _word('truth', 'S05')          # the coin flick lands on "truth"


def _coin_path(g):
    """World position + spin of the flicked coin (None before release)."""
    u = g - _FLICK
    if u < 0:
        return None
    p0 = np.array(_S05_HAND)
    v0 = np.array((-1.3, 4.8, 2.2))
    p = p0 + v0 * u + np.array((0, -0.5 * 22.0 * u * u, 0))
    return tuple(p), u * 1500.0


def _vince_lean(g):
    tb = g - CUE['s05_b3']
    v = {'pos': _M['balcony_lean'], 'yaw': -8, 'face': 'smug', 'bend': 10, 'head_pitch': -6, 'head_yaw': 6}
    v['arm_l'] = (62, -40)                              # left forearm resting on the rail
    u = g - _FLICK
    # right arm: holds the coin up (wind-up) then snaps forward-up on the flick, then drops
    if u < -0.25:
        a = (60 + 10 * _sm(tb / 0.4), 38)                   # hand out to his side, coin up between fingers
    elif u < 0:
        a = (_lerp(70, 55, _sm((u + 0.25) / 0.25)), 38)     # small cock-back
    else:
        a = (_lerp(55, 115, _back(u / 0.12)), 40) if u < 0.5 else (_lerp(115, 70, _sm((u - 0.5) / 0.4)), 38)
    v['arm_r'] = a
    v['blink'] = _blink(g, 2.9, 1.1)
    br = math.sin(tb * 2.0)
    v['head_pitch'] += 1.2 * br
    if u > 0.2:
        v['head_pitch'] += 6 * _sm((u - 0.2) / 0.3)        # glances down after his coin
        v['look'] = (0.0, -0.5 * _sm((u - 0.2) / 0.3))
    return v


_S05_HAND = tuple(A.hand_matrix('vince', _vince_lean(_FLICK - 0.001), 'r')[:3, 3])


def _s05_b3(t, g):
    tb = g - CUE['s05_b3']
    v = _vince_lean(g)
    hc = A.head_center('vince', v)
    k = _sm(tb / 2.0)
    cam = _cam((hc[0] - 2.2 + 0.3 * k, hc[1] - 1.6, hc[2] + 13.0 - 1.2 * k), (hc[0] + 0.9, hc[1] - 0.25, hc[2]), 40)
    items = _sky_items(layers=(1, 2)) + list(T.town_items()) + A.avatar_items('vince', v)
    cp = _coin_path(g)
    if cp is None:
        items += P.prop('coin', m=A.hand_matrix('vince', v, 'r') @ _tr(0, -0.1, 0.55), scale=1.5)
    else:
        items += P.prop('coin', pos=cp[0], rot=(20, cp[1], 0), scale=1.5)
    _measure('vince', cam, 'vince', v)
    ov = []
    if cp is not None and g - _FLICK < 0.35:
        hp = _px(cam, _S05_HAND)
        ov.append(_fx('sparkle', (hp[0] + 30, hp[1] - 60), g - _FLICK, size=90, n=2))
    return {'cam': cam, 'items': items, **look('day', center=_M['balcony'], radius=20), 'overlay': ov}


def _tr(x, y, z):
    m = np.eye(4); m[:3, 3] = (x, y, z)
    return m


def s05(t, g):
    if g < CUE['s05_b2']:
        return _s05_b1(t, g)
    if g < _FLOATING:
        return _s05_boots(t, g)
    if g < CUE['s05_b3']:
        return _s05_wide(t, g)
    return _s05_b3(t, g)


# ================================================================= S06 TWO INCHES, A PENNY, A DIAMOND
_YARD = T.TOWN['milo_yard']
_HOMEWORK = (_word('I', 'S06', n=2), _word('homework', 'S06', 'e'))     # the quoted lie "I love homework"
_FOUND = _word('found', 'S06')
_DROPPED = _word('dropped', 'S06')
_BONK_CUT = CUE['s06_bonk'] - 0.5                                       # cut back to Milo before the bonk
_HOVER = 0.42                                                            # "two inches": a hand's width


def _flap(g, a, b, rate=7.5):
    """Mouth open amount for a quoted line spoken between global times a..b (0 outside)."""
    if g < a or g > b:
        return 0.0
    return 0.25 + 0.75 * abs(math.sin((g - a) * rate * math.pi / 2))


def _milo_yard_pose(g, **kw):
    p = {'pos': _YARD, 'yaw': 0, 'face': 'nervous_smile'}
    br = math.sin(g * 2.6)
    p['bend'] = 1.2 * br
    p['blink'] = _blink(g, 2.7, 0.9)
    p.update(kw)
    return p


def _s06_b1(t, g):
    tb = g - CUE['s06_b1']
    ts = _word('terrible', 'S06') - 0.12
    k = _back((g - ts) / 0.16) if g > ts else 0.0          # shrug pops on "terrible"
    p = _milo_yard_pose(g)
    p = A.shrug(p, k)
    p['arm_l'] = (14 * k, 26 * k); p['arm_r'] = (14 * k, 26 * k)
    p['head_pitch'] = -4 * k
    p['roll'] = 0
    p['head_yaw'] = 0
    p['lift'] = 0.06 * k                                    # tiny shoulder pop
    p['look'] = (0.0, 0.0) if g < ts else (-0.35, 0.2)
    hc = A.head_center('milo', p)
    push = _sm(tb / 2.0)
    cam = _cam((hc[0] + 0.8, 4.3, hc[2] + 11.0 - 0.9 * push), (hc[0] + 0.15, 4.75, hc[2]), 40)
    items = list(T.town_items()) + Wd.town_sky(mansion=False, layers=(0, 1)) + A.avatar_items('milo', p)
    _measure('milo', cam, 'milo', p)
    return {'cam': cam, 'items': items, **look('day', center=_YARD, radius=22)}


def _s06_b2(t, g):
    tb = g - CUE['s06_b2']
    a, b = _HOMEWORK
    p = _milo_yard_pose(g, face='nervous_smile')
    if g >= a - 0.05:
        p['face'] = 'talk'
        p['mouth'] = round(_flap(g, a, b), 2)
        p['sweat'] = 1
        p['arm_r'] = (_lerp(0, 75, _back((g - a) / 0.15)), -10)    # stiff thumbs-up-ish arm
    if g > b:
        p['face'] = 'nervous_smile'; p['sweat'] = 2
    p['head_pitch'] = -3
    if g < a - 0.12:                       # gathering courage: eyes slide away, small head turn
        k = _sm((g - CUE['s06_b2'] - 0.15) / 0.2)
        p['look'] = (-0.7 * k, 0.15 * k); p['head_yaw'] = -10 * k
    else:
        p['look'] = (0.0, 0.0)
    hc = A.head_center('milo', p)
    push = _sm(tb / 2.2)
    f = 34 * (1 - 0.06 * push) * (_punch(g - a, 0.0, 0.12, 3) if g > a else 1.0)
    cam = _cam((hc[0] + 0.7, hc[1] - 0.3, hc[2] + 10.2), (hc[0] + 0.1, hc[1] + 0.35, hc[2]), f)
    items = list(T.town_items()) + Wd.town_sky(mansion=False, layers=(0, 1)) + A.avatar_items('milo', p)
    _measure('milo', cam, 'milo', p)
    ov = []
    if g > b - 0.25:
        hp = _px(cam, _add(hc, (0.55, 0.35, 0.5)))
        ov.append(_fx('sweatdrops', hp, g - (b - 0.25), size=90, n=2))
    return {'cam': cam, 'items': items, **look('day', center=_YARD, radius=16), 'overlay': ov}


def _hover_h(g):
    """Height of Milo's soles above the grass: rises on the bwoop with overshoot, then a tiny bob."""
    u = g - CUE['s06_bwoop']
    if u < 0:
        return 0.0
    h = _HOVER * _back(u / 0.2, 2.6)
    return h + (0.03 * math.sin(u * 4.0) if u > 0.2 else 0.0)


def _s06_hover(t, g):
    u = g - CUE['s06_bwoop']
    h = _hover_h(g)
    p = {'pos': _YARD, 'yaw': 66, 'face': 'deadpan', 'lift': h,
         'arm_l': (4, 6), 'arm_r': (4, 6), 'leg_l': (2, 2), 'leg_r': (-2, 2)}
    if u < 0:                                    # anticipation: a tiny dip
        p['squash'] = 0.97
    items = list(T.town_items()) + Wd.town_sky(mansion=False, layers=(0,)) + A.avatar_items('milo', p)
    items.append(blob_shadow((_YARD[0], 0.0, _YARD[2]), 1.35 - 0.25 * h, 0.42 - 0.12 * h))
    k = _sm((g - CUE['s06_b3']) / 1.0)
    cam = _cam((_YARD[0] + 5.6 - 0.3 * k, 0.24, _YARD[2] + 1.4), (_YARD[0], 2.15, _YARD[2]), 54 - 3 * k)
    fl = _px(cam, (_YARD[0], 0.0 + h, _YARD[2])); gr = _px(cam, (_YARD[0], 0.0, _YARD[2]))
    MEAS['gap_px'] = round(gr[1] - fl[1]); MEAS['feet_px'] = (round(fl[0]), round(fl[1]))
    ov = []
    if u > 0:
        ov.append(_fx('lift', (fl[0], fl[1] + 20), u, w=360, strength=0.55))
    lk = look('day', center=_YARD, radius=10)
    return {'cam': cam, 'items': items, **lk, 'overlay': ov}


def _s06_penny(t, g):
    u = g - CUE['s06_penny']
    p = _milo_yard_pose(g, face='deadpan', lift=_HOVER + 0.03 * math.sin(g * 4.0))
    k = _back((g - (CUE['s06_penny'] - 0.16)) / 0.18)        # arm raises the penny, lands on the cue
    p['arm_r'] = (_lerp(10, 78, k), _lerp(5, -26, k))
    p['head_pitch'] = 0
    p['blink'] = 0 if u < 0.15 else _blink(g, 2.5, 0.0)
    hc = A.head_center('milo', p)
    cam = _cam((hc[0] - 0.3, hc[1] - 0.4, hc[2] + 9.4 - 0.3 * _sm(u / 0.6)), (hc[0] + 0.25, hc[1] + 0.05, hc[2]), 34)
    H = A.hand_matrix('milo', p, 'r')[:3, 3]
    pp = _add(H, (-0.12, 0.6, 0.2))
    yaw = math.degrees(math.atan2(cam['pos'][0] - pp[0], cam['pos'][2] - pp[2]))
    items = list(T.town_items()) + Wd.town_sky(mansion=False, layers=(0, 1)) + A.avatar_items('milo', p)
    items += P.prop('penny', pos=pp, rot=(yaw + 12, 0, 8 * math.sin(g * 3)), scale=1.25)
    _measure('milo', cam, 'milo', p)
    a = _px(cam, _add(pp, (-0.3, 0, 0))); b = _px(cam, _add(pp, (0.3, 0, 0)))
    MEAS['penny_px'] = round(abs(b[0] - a[0])); MEAS['penny_xy'] = tuple(round(x) for x in _px(cam, pp))
    ov = []
    if u > 0:
        c = _px(cam, pp)
        ov.append(_fx('sparkle', (c[0] + 10, c[1] - 10), u, size=120, n=2))
    return {'cam': cam, 'items': items, **look('day', center=_YARD, radius=14), 'overlay': ov}


_DIA0 = _add(_M['balcony_rail'], (0.0, 0.62, 0.0))          # diamond resting on the rail (centre)


def _diamond_slip(g):
    """Diamond on the rail: wobbles from the laugh, tips over the front edge on "dropped", falls."""
    u = g - _DROPPED
    if u < 0:
        w = 4 * math.sin(g * 30) * _cl((g - CUE['s06_laugh']) / 0.3)
        return _DIA0, (0, 0, w)
    if u < 0.25:                                            # slides forward over the lip and tips
        k = _ei(u / 0.25)
        return _add(_DIA0, (0, -0.15 * k, 0.75 * k)), (0, 60 * k, 0)
    v = u - 0.25
    return _add(_DIA0, (0.1 * v, -0.15 - 0.5 * 30 * v * v, 0.75 + 0.8 * v)), (40 * v, 60 + 500 * v, 30 * v)


def _vince_laugh(g):
    tb = g - CUE['s06_b4']
    sh = math.sin(g * 2 * math.pi * 6.0)
    v = {'pos': _M['balcony_lean'], 'yaw': -6, 'face': 'laugh', 'shades': True}
    big = _cl((g - CUE['s06_laugh']) / 0.15)
    v['bend'] = 16 + 5 * big * abs(math.sin(g * 2 * math.pi * 3.0))
    v['head_pitch'] = 14 - 8 * big * abs(math.sin(g * 2 * math.pi * 3.0 + 0.6))
    v['roll'] = 1.5 * big * sh
    v['lift'] = 0.05 * big * abs(sh)
    v['arm_l'] = (55, -34)                                   # clutching his belly
    # right arm points down at Milo, then slaps the rail on "dropped"
    us = g - (_DROPPED - 0.12)
    if us < 0:
        v['arm_r'] = (68 + 6 * sh * big, 4)
    else:
        v['arm_r'] = (_lerp(110, 52, _back(us / 0.1)), 8)
    return v


def _s06_vince(t, g):
    tb = g - CUE['s06_b4']
    v = _vince_laugh(g)
    hc = A.head_center('vince', v)
    k = _sm(tb / 1.8)
    cam = _cam((hc[0] + 2.4, 45.6 + 0.4 * k, hc[2] + 9.2 - 0.6 * k), (hc[0] + 0.6, hc[1] - 0.1, hc[2]), 36)
    if g > _DROPPED - 0.05:
        cam = _shaken(cam, g, _DROPPED - 0.02, 0.15, 0.12)
    items = Wd.town_sky(mansion=True, layers=(1, 2)) + A.avatar_items('vince', v)
    dp, dr = _diamond_slip(g)
    items += P.prop('diamond', pos=dp, rot=dr, size=1.3, emit=0.45)
    _measure('vince', cam, 'vince', v)
    MEAS['dia_px'] = tuple(round(x) for x in _px(cam, dp))
    return {'cam': cam, 'items': items, **look('day', center=_M['balcony'], radius=18)}


_BONK = CUE['s06_bonk']
_BOUNCE_LAND = 0.42                       # diamond lands on the grass this long after the bonk


def _milo_bonk_pose(g):
    u = g - _BONK
    p = _milo_yard_pose(g, face='deadpan')
    p['arm_r'] = (35, -10)
    p['blink'] = 0
    if u < 0:
        p['lift'] = _HOVER + 0.03 * math.sin(g * 4.0)
        p['look'] = (0.0, 0.6 * _cl((u + 0.3) / 0.12))       # eyes flick up at the last moment
        p['face'] = 'deadpan' if u < -0.2 else 'shocked'
        return p
    p['face'] = 'dizzy'
    p['lift'] = _HOVER * (1 - _ei(u / 0.07))                 # truth-free fall: knocked back to the grass
    p['squash'] = 1 - 0.16 * math.exp(-u * 9) * math.cos(u * 22) if u > 0.034 else 0.84
    p['roll'] = 9 * math.sin(u * 5.0) * math.exp(-u * 1.5)
    p['head_pitch'] = 8 * math.exp(-u * 3)
    p['arm_r'] = (20, 30); p['arm_l'] = (20, 30)
    return p


def _diamond_bonk(g, head_top, head_top0):
    u = g - _BONK
    if u < 0:
        top = _add(head_top0, (0.0, 0.5, 0.0))
        return _add(top, (0.4 * u, -26.0 * u, 0.0)), (0, -900 * u, 20)
    top = _add(head_top, (0.0, 0.5, 0.0))
    if u < _BOUNCE_LAND:                                     # bounce off to screen-right, arc onto the grass
        k = u / _BOUNCE_LAND
        land = (top[0] + 2.7, 0.75, top[2] - 6.5)
        x = _lerp(top[0], land[0], k); z = _lerp(top[2], land[2], k)
        y = _lerp(top[1], land[1], k) + 2.4 * math.sin(math.pi * k)
        return (x, y, z), (300 * u, 900 * u, 40)
    w = u - _BOUNCE_LAND
    land = (top[0] + 2.7, 0.75, top[2] - 6.5)
    hop = 0.35 * abs(math.sin(min(w, 0.28) / 0.28 * math.pi)) if w < 0.28 else 0.0
    return (land[0] + 0.6 * _eo(w / 0.4), land[1] + hop, land[2] + 0.3 * _eo(w / 0.4)), (126 + 60 * _eo(w / 0.4), 380, 40 * math.exp(-w * 6))


def _s06_bonk(t, g):
    u = g - _BONK
    p = _milo_bonk_pose(g)
    hc = A.head_center('milo', _milo_yard_pose(_BONK, lift=0))
    cam = _cam((hc[0] + 1.0, 4.1, hc[2] + 14.0), (hc[0] + 1.0, 4.95, hc[2]), 40)
    cam = _shaken(cam, g, _BONK, 0.3, 0.35)
    ht = A.head_top('milo', p)
    dp, dr = _diamond_bonk(g, ht, A.head_top('milo', dict(p, squash=1.0)))
    items = list(T.town_items()) + Wd.town_sky(mansion=False, layers=(0, 1)) + A.avatar_items('milo', p)
    items += P.prop('diamond', pos=dp, rot=dr, size=1.5, emit=0.45)
    if p.get('lift', 0) > 0.05:
        items.append(blob_shadow((_YARD[0], 0.0, _YARD[2]), 1.3, 0.3))
    if u > _BOUNCE_LAND - 0.1:
        items.append(blob_shadow((dp[0], 0.0, dp[2]), 0.7, 0.3))
    _measure('milo', cam, 'milo', p)
    tp = _px(cam, ht)
    ov = []
    if u >= 0:
        ov.append(_fx('pop', (tp[0], max(tp[1] - 20, 760)), u, size=230))
        ov.append(_fx('stars', (tp[0], max(tp[1] - 60, 760)), u, size=300))
        if u > 0.3:
            ov.append(_fx('stars', (tp[0], max(tp[1] - 50, 745)), u - 0.3, orbit=True, size=200))
        if u > _BOUNCE_LAND:
            lp = _px(cam, (dp[0], 0.0, dp[2]))
            ov.append(_fx('dust', lp, u - _BOUNCE_LAND, size=110))
    MEAS['dia_px'] = tuple(round(x) for x in _px(cam, dp)); MEAS['top_px'] = tuple(round(x) for x in tp)
    return {'cam': cam, 'items': items, **look('day', center=_YARD, radius=16), 'overlay': ov}


def s06(t, g):
    if g < CUE['s06_b2']:
        return _s06_b1(t, g)
    if g < CUE['s06_b3']:
        return _s06_b2(t, g)
    if g < _FOUND:
        return _s06_hover(t, g)
    if g < CUE['s06_b4']:
        return _s06_penny(t, g)
    if g < _BONK_CUT:
        return _s06_vince(t, g)
    return _s06_bonk(t, g)


# ================================================================= S07 KEVIN (deadpan, no music)
_KD = T.TOWN['kevin_dent']
_KYAW = 98.0                     # Kevin faces down the sidewalk: the background behind him is plain pavement
_KDIR = np.array((math.sin(math.radians(_KYAW)), 0.0, math.cos(math.radians(_KYAW))))
_SR = np.cross(-_KDIR, (0.0, 1.0, 0.0)); _SR /= np.linalg.norm(_SR)       # screen-right for cameras facing Kevin
_KRIGHT = _SR
_THUD = CUE['s07_thud']
_CRUNCH = CUE['s07_crunch']
_KLOOK = -14.0                   # head pitched up a little: blank eyes straight into the (high) camera
# Milo's sneakers: just behind Kevin, a little to screen-left, so from the high camera they sit ABOVE his shell
_MFEET = _add(_KD, tuple(-_KDIR * 1.7 - _SR * 0.25))


def _kevin_sink(g):
    u = g - _THUD
    if u < 0:
        return 0.15
    return 0.15 + 0.15 * _cl(u / (2 * DT))


def _kevin_base(g):
    return {'pos': _KD, 'yaw': _KYAW, 'sink': _kevin_sink(g), 'head': 1.0, 'head_pitch': _KLOOK}


def _milo_legs(g):
    # tiny weight shift so the feet are not frozen (b3 is fully still)
    return {'pos': (_MFEET[0], 0.08, _MFEET[2]), 'yaw': _KYAW - 6, 'face': 'deadpan'}


def _s07_cam(dist, elev, fov, aim_up=0.0, side=0.0, back=0.0):
    H = np.array(C.turtle_head({'pos': _KD, 'yaw': _KYAW, 'sink': 0.15}))
    e = math.radians(elev)
    pos = H + _KDIR * dist * math.cos(e) + np.array((0, dist * math.sin(e), 0))
    tgt = H + np.array((0, aim_up, 0)) - _SR * side - _KDIR * back
    return _cam(pos, tgt, fov)


def _s07_items(kp, g, extra=0):
    items = list(T.town_items()) + Wd.town_sky(mansion=False, layers=(0,))
    items += C.turtle_items(kp) + C.dent_items(_KD, extra=extra, yaw=_KYAW)
    items += A.avatar_items('milo', _milo_legs(g))
    return items


def _kmeasure(cam, kp):
    H = C.turtle_head(kp)
    c = _px(cam, H); a = _px(cam, _add(H, (0, 0.36, 0))); b = _px(cam, _add(H, (0, -0.36, 0)))
    MEAS['kevin_head'] = (round(c[0]), round(c[1])); MEAS['kevin_head_h'] = round(abs(b[1] - a[1]))


def _s07_b12(t, g):
    """b1 slow push; b2 zoom punch + sink on the THUD (same camera line)."""
    tb = g - CUE['s07_b1']
    kp = _kevin_base(g)
    push = _sm(tb / (_THUD - CUE['s07_b1']))
    fov = 36 - 2 * push
    if g >= _THUD:
        fov = 34 * _punch(g, _THUD, 0.2, 3)
    cam = _s07_cam(6.6 - 0.5 * push, 30, fov, back=0.35)
    ov = []
    extra = 0
    if g >= _THUD:
        u = g - _THUD
        cam = _shaken(cam, g, _THUD, 0.22, 0.06)
        extra = 2
        for sd in (1.35, -1.35):
            gp = _px(cam, _add(_KD, tuple(_SR * sd + _KDIR * 0.2)))
            ov.append(_fx('dust', gp, u, size=230))
    items = _s07_items(kp, g, extra)
    _kmeasure(cam, kp)
    return {'cam': cam, 'items': items, **look('day', center=_KD, radius=12), 'overlay': ov}


def _s07_b3(t, g):
    """Dead still. One slow blink in the middle of the beat."""
    kp = _kevin_base(g)
    mid = (CUE['s07_b3'] + CUE['s07_b4']) / 2
    u = (g - (mid - 0.25)) / 0.5
    kp['blink'] = math.sin(math.pi * u) if 0 < u < 1 else 0.0
    cam = _s07_cam(6.1, 30, 34 * 0.8, back=0.35)
    items = _s07_items(kp, g, 2)
    _kmeasure(cam, kp)
    return {'cam': cam, 'items': items, **look('day', center=_KD, radius=12)}


def _kevin_eat(g):
    """b4: head lowers to the pebble, jaw opens, CRUNCH on the cue, head back up, slow chew."""
    kp = _kevin_base(g)
    u = g - _CRUNCH
    t0 = CUE['s07_b4']
    down = _sm((g - (t0 + 0.45)) / 0.32) if u < 0 else 1 - _sm((u - 0.1) / 0.3)
    kp['head_pitch'] = _lerp(_KLOOK * 0.5, 30, down)
    kp['head'] = 1.0 + 0.0 * down
    if u < 0:
        kp['jaw'] = 0.75 * _sm((g - (t0 + 0.42)) / 0.3) * (1 - _cl((u + 0.07) / 0.07))
        kp['rock'] = None
    else:
        kp['rock'] = 'rock'
        kp['jaw'] = 0.0
        if u > 0.3:
            kp['chew'] = (u - 0.3) / 1.6
    return kp


def _pebble_pos():
    kp = _kevin_base(CUE['s07_b4'])
    kp['head_pitch'] = 30; kp['jaw'] = 0.75
    m = C.turtle_mouth(kp)
    return (m[0], 0.08, m[2])


_PEB = None


def _s07_b4(t, g):
    global _PEB
    if _PEB is None:
        _PEB = _pebble_pos()
    kp = _kevin_eat(g)
    u = g - _CRUNCH
    tb = g - CUE['s07_b4']
    cam = _s07_cam(5.0 - 0.2 * _sm(tb / 1.5), 5, 35, aim_up=-0.12, back=0.0)
    items = list(T.town_items()) + Wd.town_sky(mansion=False, layers=(0,))
    items += C.turtle_items(kp) + C.dent_items(_KD, extra=2, yaw=_KYAW)
    items += A.avatar_items('milo', _milo_legs(g))
    if u < 0:
        items += P.prop('pebble', pos=_PEB, rot=(30, 0, 0), scale=1.7)
    ov = []
    if u >= 0:
        mp = C.turtle_mouth(kp)
        items += P.burst(mp, u, n=10, color=(150, 150, 158), speed=2.2, gravity=9.0) if u < 0.8 else []
        sp = _px(cam, mp)
        ov.append(_fx('pop', (sp[0], sp[1]), u, size=120))
    _kmeasure(cam, kp)
    MEAS['peb'] = tuple(round(x) for x in _px(cam, _PEB))
    return {'cam': cam, 'items': items, **look('day', center=_KD, radius=12), 'overlay': ov}


def s07(t, g):
    if g < CUE['s07_b3']:
        return _s07_b12(t, g)
    if g < CUE['s07_b4']:
        return _s07_b3(t, g)
    return _s07_b4(t, g)


# ================================================================= S08 MIRROR BOOTCAMP
_STAND = B.ROOM['mirror_stand']
_BED = B.ROOM['bed_top']
_S08_0 = CUT['S08'][0]
_S08_END = CUT['S08'][1]
_EST_CUT = _word('lied', 'S08') - 0.06                  # establishing wide -> OTS on "I lied in the mirror"
_L1 = (_word("I'm", 'S08'), _word('tall', 'S08', 'e'))
_L2 = (_word('invented', 'S08') - 0.1, _word('pizza', 'S08', 'e'))
_L3 = (_word('never', 'S08') - 0.077, _word('M', 'S08', 'e'))
_CEIL = CUE['s08_ceiling']
_KCUT = _word('phone', 'S08') + 0.12                  # cut-in to Kevin while "...at 3 AM" is spoken
_BONK_SH = _CEIL - 0.27                                 # back on Milo just before the ceiling BONK


def _room_items():
    return list(B.bedroom_items())


def _kevin_bed(g, blink=0.0, yaw=None):
    return {'pos': _BED, 'yaw': B.ROOM['yaw']['bed_top'] if yaw is None else yaw, 'chew': (g - _S08_0) / 1.8,
            'rock': 'rock', 'blink': blink}


def _lift_at(g):
    """Milo's float height: 0 -> 1 (ding1) -> 2.5 (ding2) -> pops ~2.95 (ding3) -> creeps -> ceiling (bonk)."""
    lift = 0.0
    for cue, a, b in (('s08_ding1', 0.0, 1.0), ('s08_ding2', 1.0, 2.5), ('s08_ding3', 2.5, 2.95)):
        u = g - CUE[cue]
        if u >= 0:
            lift = _lerp(a, b, _back(u / 0.16, 2.2))
    u3 = g - CUE['s08_ding3']
    if u3 > 0.16:
        k = _ei((g - (CUE['s08_ding3'] + 0.16)) / (_CEIL - CUE['s08_ding3'] - 0.16))
        lift = _lerp(2.95, B.ROOM['bonk_lift_head'], k)
        if g >= _CEIL:
            lift = B.ROOM['bonk_lift_head'] if g - _CEIL < DT else B.ROOM['bonk_lift']
    bob = 0.06 * math.sin(g * 3.1) if g < _CEIL else 0.0
    return lift + (bob if lift > 0.1 else 0.0)


def _milo_room(g, **kw):
    p = {'pos': _STAND, 'yaw': 180, 'face': 'determined', 'blink': _blink(g, 2.6, 0.3)}
    p['bend'] = 1.0 * math.sin(g * 2.4)
    p['lift'] = _lift_at(g)
    for a, b in (_L1, _L2, _L3):
        if a - 0.04 <= g <= b + 0.04:
            p['face'] = 'talk'
            p['mouth'] = round(_flap(g, a, b, 8.0), 2)
    # arms: b1 fists at sides; ding1 one arm points at the mirror; ding2 both arms; ding3 both + fist pump
    p['arm_l'] = (8, 6); p['arm_r'] = (8, 6)
    if g >= CUE['s08_ding1']:
        k = _back((g - CUE['s08_ding1']) / 0.12)
        p['arm_r'] = (_lerp(8, 92, k), -6)
    if g >= CUE['s08_ding2']:
        k = _back((g - CUE['s08_ding2']) / 0.12)
        p['arm_l'] = (_lerp(8, 80, k), _lerp(6, 16, k))        # both arms pointing at the mirror
        p['arm_r'] = (_lerp(92, 80, k), _lerp(-6, 16, k))
    if g >= CUE['s08_ding3']:
        k = _back((g - CUE['s08_ding3']) / 0.12)
        p['arm_r'] = (_lerp(80, 172, k), 8)
        p['arm_l'] = (_lerp(80, 40, k), 20)
    if g > CUE['s08_ding1']:
        p['glow'] = 0.25 + 0.2 * _cl(p['lift'] / 2.5)
    p.update(kw)
    return p


def _feet_px(cam, p):
    return _px(cam, (p['pos'][0], p['lift'], p['pos'][2]))


def _lift_ov(cam, p, u, w=300, strength=0.8):
    f = _feet_px(cam, p)
    return _fx('lift', (f[0], f[1] + 10), u, w=w, strength=strength)


def _room_frame(cam, items, center=(0, 3, -1), ov=None):
    lk = look('room')
    lk['shadows'] = dict(lk['shadows'], center=center)
    return {'cam': cam, 'items': items, **lk, 'overlay': ov or []}


def _s08_est(t, g):
    """b1a: wide establishing: Milo at the mirror (back to us, reflection visible), Kevin on the bed."""
    tb = g - _S08_0
    p = _milo_room(g)
    k = _sm(tb / 1.4)
    cam = _cam((6.3 - 0.3 * k, 5.4, 4.3 - 0.3 * k), (-1.4, 3.7, -4.6), 56 - 3 * k)
    items = _room_items() + A.avatar_items('milo', p) + A.avatar_items('milo', B.mirror_pose(p))
    items += B.mirror_items(C.turtle_items(_kevin_bed(g))) + C.turtle_items(_kevin_bed(g))
    _measure('milo_reflect', cam, 'milo', B.mirror_pose(p))
    kh = B.mirror_point(C.turtle_head(_kevin_bed(g))); MEAS['kevin_refl_px'] = tuple(round(x) for x in _px(cam, kh))
    return _room_frame(cam, items)


def _s08_ots(t, g, tight=0.0, push_from=None, frame_lift=0.0):
    p = _milo_room(g)
    pr = B.mirror_pose(p)
    hc = A.head_center('milo', dict(pr, lift=frame_lift, bend=0))
    t0 = _EST_CUT if push_from is None else push_from
    k = _sm((g - t0) / 1.8)
    base = B.CAMS['mirror_ots']
    pos = (2.3 - 0.5 * tight, 6.7 + frame_lift * 0.75, 4.6 - 0.3 * k)
    tgt = (hc[0] - 0.2, hc[1] - 0.3 + 0.12 * tight, hc[2])
    fov = 27 * (1 - 0.06 * k) * (1 - 0.3 * tight)
    cam = _cam(pos, tgt, fov)
    items = _room_items() + A.avatar_items('milo', p) + A.avatar_items('milo', pr)
    _measure('milo_reflect', cam, 'milo', pr)
    return cam, items, p, pr


def _s08_b1(t, g):
    cam, items, p, pr = _s08_ots(t, g)
    return _room_frame(cam, items)


def _s08_b2(t, g):
    """Jump cut 1: tighter OTS, he points at his reflection and pops up 1 unit on DING 1."""
    u = g - CUE['s08_ding1']
    cam, items, p, pr = _s08_ots(t, g, tight=0.35, push_from=CUE['s08_ding1'], frame_lift=1.0)
    ov = []
    rf = _feet_px(cam, pr)
    ov.append(_fx('lift', (rf[0], rf[1] + 10), u, w=240, strength=0.8))
    hc = A.head_center('milo', pr)
    items.append(P.glow(_add(hc, (0, -1.6, 0)), 3.2, (255, 214, 110), 0.35))
    if u < 0.3:
        ov.append(_fx('sparkle', _px(cam, _add(hc, (0.9, 0.9, 0))), u, size=110, n=2))
    return _room_frame(cam, items, ov=ov)


def _s08_b3(t, g):
    """Jump cut 2: reverse angle from beside the mirror: Milo's real face, both arms pointing, 2.5 units up."""
    u = g - CUE['s08_ding2']
    p = _milo_room(g)
    hc = A.head_center('milo', dict(p, lift=2.5, bend=0))
    k = _sm(u / 1.0)
    pr = B.mirror_pose(p)
    hr = A.head_center('milo', pr)
    # the MIRROR's point of view: camera behind the glass (inside the mirrored room), looking out at him
    cam = _cam((hc[0] + 0.7, hc[1] + 1.3, -10.6 + 0.4 * k), (hc[0] + 0.1, hc[1] - 0.15, hc[2]), 40 - 2 * k)
    items = _room_items() + A.avatar_items('milo', p) + C.turtle_items(_kevin_bed(g))
    items.append(blob_shadow((_STAND[0], 0.0, _STAND[2]), 1.2, 0.3))
    _measure('milo', cam, 'milo', p)
    ov = [_lift_ov(cam, p, u, 300, 0.9)]
    items.append(P.glow(_add(hc, (0, -1.8, 0)), 3.5, (255, 214, 110), 0.4))
    if u < 0.3:
        ov.append(_fx('sparkle', _px(cam, _add(hc, (-1.0, 1.0, 0))), u, size=120, n=3))
    return _room_frame(cam, items, center=(_STAND[0], 0, _STAND[2]), ov=ov)


def _s08_b4a(t, g):
    """Jump cut 3: from the room, he spins round to deliver the lie to us and shoots up toward the ceiling."""
    u = g - CUE['s08_ding3']
    p = _milo_room(g)
    p['yaw'] = 18.0                                       # jump cut: already spun round to us
    hc = A.head_center('milo', p)
    hc0 = A.head_center('milo', dict(p, lift=2.95))
    cam = _cam((hc0[0] + 1.0, 4.4, 3.6), (hc0[0] + 0.2, hc0[1] + 0.05 + 0.3 * _sm(u / 0.7), hc0[2]), 46)
    items = _room_items() + A.avatar_items('milo', p)
    items.append(blob_shadow((_STAND[0], 0.0, _STAND[2]), 1.0, 0.28))
    _measure('milo', cam, 'milo', p)
    ov = [_lift_ov(cam, p, u, 320, 1.0), _fx('speed', (540, 1000), u, dir='up', strength=0.6 * math.exp(-u * 2.0))]
    items.append(P.glow(_add(hc, (0, -1.8, 0)), 3.8, (255, 214, 110), 0.45))
    return _room_frame(cam, items, center=(_STAND[0], 0, _STAND[2]), ov=ov)


def _s08_kevin(t, g):
    """Cut-in: Kevin on the bed, a boulder, chewing slowly, unmoved. One slow blink."""
    ub = (g - (_KCUT + 0.12)) / 0.5
    kb = math.sin(math.pi * ub) if 0 < ub < 1 else 0.0
    kp = _kevin_bed(g, kb)
    kh = C.turtle_head(kp)
    base = B.CAMS['bed_kevin']
    k = _sm((g - _KCUT) / 0.7)
    cam = _cam(_lerp(base['pos'], _lerp(base['pos'], kh, 0.12), k), (kh[0] - 0.2, kh[1] + 0.3, kh[2]), 36)
    items = _room_items() + C.turtle_items(kp)
    _kmeasure(cam, kp)
    return _room_frame(cam, items, center=_BED)


def _s08_bonk(t, g):
    """Low angle up at Milo: he rises the last bit and BONKS the ceiling on the cue, pinned there, smug."""
    u = g - _CEIL
    p = _milo_room(g, yaw=18)
    if u >= 0:
        p['face'] = 'smug' if u > 0.12 else 'stunned'
        p['arm_r'] = (172, 6); p['arm_l'] = (172, 6)        # palms flat on the ceiling
        p['squash'] = 0.9 if u < DT else 1.0
        p['head_pitch'] = -6
    else:
        p['arm_r'] = (170, 8); p['arm_l'] = (40, 20)
    base = B.CAMS['ceiling_bonk']
    cam = _cam((0.6, 6.1, 4.8), (-1.75, 8.35, -2.8), 46)
    cam = _shaken(cam, g, _CEIL, 0.25, 0.1)
    items = _room_items() + A.avatar_items('milo', p)
    items.append(blob_shadow((_STAND[0], 0.0, _STAND[2]), 0.9, 0.25))
    _measure('milo', cam, 'milo', p)
    ov = []
    if u < 0:
        ov.append(_lift_ov(cam, p, g - CUE['s08_ding3'], 260, 0.9))
    if u >= 0:
        tp = _px(cam, A.head_top('milo', p))
        ov.append(_fx('pop', (tp[0], tp[1] - 40), u, size=200))
        ov.append(_fx('stars', (tp[0], tp[1] - 70), u, size=280))
        if u > 0.3:
            ov.append(_fx('stars', (tp[0], tp[1] - 45), u - 0.3, orbit=True, size=150))
    return _room_frame(cam, items, center=(_STAND[0], 0, _STAND[2]), ov=ov)


def s08(t, g):
    if g < _EST_CUT:
        return _s08_est(t, g)
    if g < CUE['s08_b2']:
        return _s08_b1(t, g)
    if g < CUE['s08_b3']:
        return _s08_b2(t, g)
    if g < CUE['s08_b4']:
        return _s08_b3(t, g)
    if g < _KCUT:
        return _s08_b4a(t, g)
    if g < _BONK_SH:
        return _s08_kevin(t, g)
    return _s08_bonk(t, g)


SHOTS = {'S05': s05, 'S06': s06, 'S07': s07, 'S08': s08}
