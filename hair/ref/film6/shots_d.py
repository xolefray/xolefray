"""shots_d.py - ACT D (S13-S15): the golden shovel, Kevin's bite, Vince the firework.  Owner: ANIMATOR D.

Every frame is a pure function of g (global seconds). All sync from CUE / CUT.
"""
import math

import numpy as np

import avatar as A
import cast
import creatures as C
import props as P
import set_sky as S
from engine import project, mat_trs, trans, rot_x, rot_y, rot_z, blob_shadow
from timing import CUT, CUE
from world import look, W

ISL = S.ISLAND(W['island'])
SY = float(ISL['surface_y'])
FPS = 30.0
DT = 1.0 / FPS

# Vince without his boots (bare feet) - the boots are drawn separately so they can stay planted
VB = dict(cast.STYLES['vince'])
VB.update(name='vince_bare', boots=None, feet='bare')

VPOS = ISL['vince_land']            # (-5.8, 400, 1.5)
VYAW = 14.0
MILO_LAND = ISL['milo_land']        # (5.8, 400, 1.5)
PACK_POS = ISL['kevin_path_a']      # (4.6, 400, 3.6) fallen backpack
PACK_YAW = -22.0
KEV_B = ISL['kevin_path_b']         # (-4.7, 400, 2.6)
MILO_FLAT = (9.4, SY, 2.4)          # Milo's feet when knocked flat (head toward -X, beside the pack)
MILO_FLAT_YAW = 90.0
VAULT_DROP = (8.5, SY, 0.1)         # where the vault lands after the hit
KEV_END = (3.6, SY, 2.6)            # Kevin beside Milo at the end of S15


# ----------------------------------------------------------------- tiny helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, k):
    if isinstance(a, (tuple, list, np.ndarray)):
        return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))
    return a + (b - a) * k


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_in(x):
    x = clamp(x)
    return x * x * x


def back_out(x, s=1.7):
    x = clamp(x) - 1
    return 1 + (s + 1) * x ** 3 + s * x ** 2


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def sub(a, b):
    return tuple(float(x) - float(y) for x, y in zip(a, b))


def mul(a, k):
    return tuple(float(x) * k for x in a)


def unit(v):
    v = np.asarray(v, float)
    return v / max(1e-9, np.linalg.norm(v))


def pt(M, p):
    v = np.asarray(M, float) @ np.array([p[0], p[1], p[2], 1.0])
    return tuple(float(x) for x in v[:3])


def frame_y(p, d, ref=(0, 0, 1)):
    """Matrix with origin p whose local +Y points along d."""
    y = unit(d)
    r = unit(ref)
    if abs(np.dot(r, y)) > 0.95:
        r = np.array([1.0, 0, 0])
    x = unit(np.cross(y, r))
    z = np.cross(x, y)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, p
    return M


def cam(pos, target, fov, roll=0.0):
    return {'pos': tuple(pos), 'target': tuple(target), 'fov': fov, 'roll': roll}


def noise(g, f, seed):
    """Smooth deterministic wobble in -1..1."""
    return (math.sin(g * f * 6.283 + seed * 1.7) * 0.6 + math.sin(g * f * 2.3 * 6.283 + seed * 3.1) * 0.4)


def shake(c, g, t0, dur, amp, roll=1.5, freq=17.0):
    """Hard camera shake starting at t0, decaying over dur."""
    u = g - t0
    if u < 0 or u > dur:
        return c
    k = (1 - u / dur) ** 2 * amp
    d = (noise(g, freq, 1) * k, noise(g, freq, 2) * k, 0.0)
    return dict(c, pos=add(c['pos'], d), target=add(c['target'], d), roll=c.get('roll', 0.0) + noise(g, freq, 3) * roll * k / max(amp, 1e-6))


def aim(P, d, f, fov, sx=540, sy=960, roll=0.0):
    """Camera looking along d whose image puts world point P at pixel (sx, sy) at f px per world unit."""
    d = unit(d)
    th = math.tan(math.radians(fov) / 2)
    dist = 960.0 / (f * th)
    r = unit(np.cross(d, [0, 1, 0]))
    u = np.cross(r, d)
    pos = np.asarray(P, float) - d * dist - r * (sx - 540) / f + u * (sy - 960) / f
    return cam(tuple(pos), tuple(pos + d * dist), fov, roll)


def px(c, xyz):
    x, y, _ = project(c, xyz)
    return (float(x), float(y))


def island(g):
    return list(S.island_items(W['island'], rays=True, t=g))


def fdbg(style, pose):
    h = A.head_center(style, pose)
    return (add(h, (0, -0.62, 0)), add(h, (0, 0.62, 0)))


def frame(c, items, overlay=None, center=None, radius=22, dbg=None, **over):
    lk = look('space', center=center or W['island'], radius=radius)
    for k, v in over.items():
        if isinstance(v, dict) and k in lk:
            lk[k] = dict(lk[k], **v)
        else:
            lk[k] = v
    sky = dict(lk['sky'])
    sky['twinkle_t'] = 0.0
    lk['sky'] = sky
    return {'cam': c, 'items': items, **lk, 'overlay': overlay or [], 'dbg': dbg or {}}


def vault_items(center, rot=(0, 0, 0), **kw):
    M = trans(*center) @ mat_trs((0, 0, 0), rot) @ trans(0, -1.18, 0)
    return P.prop('vault', m=M, rays=False, **kw)


def pack_matrix():
    """Fallen backpack standing on the cloud, opening tipped toward the camera side."""
    return mat_trs(add(PACK_POS, (0, 1.05, 0.0)), (PACK_YAW, 18, 0))


def pack_items():
    M = pack_matrix()
    return A.backpack_items(M @ trans(0, 0, 0.47))


def pack_top_m():
    M = pack_matrix()
    return M @ trans(0, 0.95, 0.47 - 0.495)


def kevin_in_pack(g, **kw):
    pose = dict(face='front', head=1.0, chew=None)
    pose.update(kw)
    return C.turtle_in_pack(pack_top_m(), **pose)


# ----------------------------------------------------------------- Vince rig (body lifted, boots planted)
def _boot_frames():
    p0 = {'pos': VPOS, 'yaw': VYAW}
    return {s: A.foot_matrix('vince', p0, s) for s in ('l', 'r')}


BOOT_F = _boot_frames()


def strap_ends(vp, side):
    s = 1.0 if side == 'r' else -1.0
    a = pt(BOOT_F[side], (s * 0.70, 0.98, 0.55))
    b = pt(A.foot_matrix(VB, vp, side), (s * 0.5, 0.6, 0.45))
    return a, b


def boots_items():
    out = []
    for s in ('l', 'r'):
        out += A.boot_items('gold', BOOT_F[s], s)
    return out


def straps_items(vp, broken=False, tremble=0.0, g=0.0):
    out = []
    for s in ('l', 'r'):
        a, b = strap_ends(vp, s)
        if tremble:
            b = add(b, (noise(g, 23, 5 if s == 'l' else 7) * tremble, 0, noise(g, 19, 9) * tremble))
        if broken:
            out += P.strap(a, add(a, (0, 0.55, 0)), broken=False, width=0.4)
        else:
            out += P.strap(a, b, width=0.4)
    return out


def vince_pose(lift, g, face='yell', shades=True, glow=0.0, tremble=0.0, squash=1.0, hoist=True, **kw):
    pos = add(VPOS, (noise(g, 21, 1) * tremble, 0, noise(g, 17, 2) * tremble * 0.5))
    p = {'pos': pos, 'yaw': VYAW, 'lift': lift, 'boots': None, 'face': face, 'shades': shades, 'glow': glow,
         'squash': squash, 'roll': noise(g, 13, 4) * tremble * 6}
    if hoist:
        p = A.hoist_overhead(p)
    p.update(kw)
    return p


def vince_overhead_vault(vp, slip=0.0, g=0.0):
    c = A.overhead_point(VB, vp)
    c = add(c, (0.0, -0.0, 0.0))
    if slip:
        c = add(c, (0.55 * slip, -0.25 * slip, 0.2 * slip))
    return vault_items(c, (VYAW + 10 * slip, 6 * slip, -22 * slip))


# ================================================================= S13
def _milo_hug_pose(g):
    p = {'pos': (0.8, SY, 0.6), 'yaw': 10, 'face': 'smile_big', 'look': (0, 0.3), 'head_pitch': -6}
    p = A.hug_front(p)
    tg = g - CUE['s13_grab']
    # little "got it!" hop on the grab
    hop = 0.25 * math.sin(math.pi * clamp(tg / 0.3)) if tg > 0 else 0.0
    p['lift'] = hop
    p['squash'] = 1.0 + 0.06 * math.sin(math.pi * clamp(tg / 0.3))
    p['bend'] = -4
    return p


def _shovel_swing_m(head, g, clang):
    """Golden shovel swinging in from screen-left, blade hitting the head exactly at clang."""
    u = g - clang
    a = 0.0
    if u < 0:
        x = clamp(-u / 0.24)
        a = 110.0 * (1 - (1 - x) ** 2)            # accelerates INTO the head      # far back -> contact
    else:
        a = 60.0 * ease_out(clamp(u / 0.2))          # bounces back off the head
    d0 = unit((1.0, 0.18, 0.32))
    R = rot_y(a)[:3, :3]
    d = R @ d0
    pivot = sub(add(head, (-0.75, 0.05, 0.75)), mul(d0, 1.75))
    return frame_y(pivot, d, ref=(0, 0, 1))


def _s13_a(g):
    """b1/b2: Milo hugs the vault at the pedestal; the shovel swings in and connects on s13_clang."""
    clang = CUE['s13_clang']
    t0 = CUT['S13'][0]
    p = _milo_hug_pose(g)
    u = g - clang
    items = island(g)
    ov = []
    h0 = A.head_center('milo_pack', _milo_hug_pose(t0))
    k = smooth((g - t0) / (clang - t0))
    c = aim(h0, (0.12, -0.08, -1), lerp(185, 205, k), 40, 610, 930)
    vc = A.hug_point('milo_pack', p)
    vrot = (10, 0, 0)
    if u >= 0:
        # knocked: flung to screen-right, tipping back
        k = clamp(u / 0.16)
        p = dict(p, face='shocked', roll=-28 * ease_out(k), head_yaw=25 * k, head_pitch=-10,
                 pos=add(p['pos'], (0.9 * ease_out(k), 0.3 * math.sin(math.pi * k), 0.0)),
                 arm_l=(120, 40), arm_r=(120, 40))
        vc = add(vc, (0.5 * k, 2.2 * k, -0.3 * k))
        vrot = (10 + 120 * k, 40 * k, 30 * k)
    else:
        # vault pops up into his arms on the grab
        tg = g - CUE['s13_grab']
        vc = add(vc, (0, -0.6 * (1 - back_out(clamp((tg + 0.08) / 0.3))), 0))
    items += A.avatar_items('milo_pack', p)
    M = A.pack_top('milo_pack', p)
    items += C.turtle_in_pack(M, face='front', offset=(0.6, 0.2, 0.25), lean=42, head_yaw=10, chew=(g - t0) / 1.2,
                              rock='gravel')
    items += vault_items(vc, vrot)
    items.append(P.glow(add(vc, (0, 0.4, 0.9)), 2.4, (255, 220, 120), 0.35))
    hc = A.head_center('milo_pack', p)
    if u > -0.24:
        items += P.prop('shovel', m=_shovel_swing_m(A.head_center('milo_pack', _milo_hug_pose(clang)), g, clang))
    items.append(blob_shadow((p['pos'][0], SY, p['pos'][2]), 1.6, 0.25))
    c = shake(c, g, clang, 0.35, 0.22, roll=3.0)
    tg = g - CUE['s13_grab']
    if 0 <= tg < 0.9 and u < 0:
        ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': px(c, vc), 't': tg, 'size': 150, 'n': 3})
    if 0 <= u < DT * 0.99:
        ov.append({'kind': 'fx', 'name': 'flash', 'xy': (540, 960), 't': 0.0, 'color': 'white', 'alpha': 1.0})
    if u >= 0:
        ov.append({'kind': 'fx', 'name': 'stars', 'xy': px(c, hc), 't': u, 'size': 200})
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': px(c, hc), 't': u, 'size': 160})
    return frame(c, items, ov, center=(0.8, SY, 0.6), radius=16, dbg={'face': fdbg('milo_pack', p), 'vault': vc})


S13B_T = None


def _milo_flat_pose(face='dizzy'):
    return A.lie_back({'pos': MILO_FLAT, 'yaw': MILO_FLAT_YAW, 'face': face, 'backpack': False})


def _s13_b(g):
    """b2 cont.: Milo slams flat on his back on the cloud, dizzy stars; pack with Kevin beside him."""
    clang = CUE['s13_clang']
    t0 = clang + 0.1
    land = clang + 0.24
    u = g - land
    p = _milo_flat_pose()
    if u < 0:
        k = clamp((g - t0) / (land - t0))
        p = dict(p, lift=1.4 * (1 - k * k), roll=-25 * (1 - k))
    else:
        sq = 1.0 - 0.12 * math.exp(-u * 9) * math.cos(u * 30)
        p = dict(p, squash=sq)
        p['arm_l'] = (8 * math.sin(u * 5), 24)
        p['head_yaw'] = 10 * math.sin(u * 4)
    items = island(g)
    items += A.avatar_items('milo', p)
    items += pack_items()
    items += kevin_in_pack(g, blink=0.0)
    # vault lands on the cloud beside him
    vk = clamp((g - t0) / 0.16)
    vc = lerp(add(VAULT_DROP, (-1.0, 3.5, -1.5)), add(VAULT_DROP, (0, 1.18, 0)), vk * vk)
    items += vault_items(vc, (35 - 15 * vk, 0, 25 * (1 - vk)))
    mid = (5.9, SY + 0.5, 2.7)
    c = aim(mid, (-0.25, -0.75, -0.62), lerp(185, 195, smooth((g - t0) / 0.7)), 42, 600, 1130)
    c = shake(c, g, clang, 0.35, 0.22, roll=3.0)
    c = shake(c, g, land, 0.2, 0.12, roll=1.5)
    ov = []
    if u >= 0:
        ov.append({'kind': 'fx', 'name': 'dust', 'xy': px(c, add(MILO_FLAT, (0.9, 0, -2.0))), 't': u, 'size': 220})
        ht = A.head_top('milo', p)
        hc = A.head_center('milo', p)
        xy = px(c, add(hc, (0, 1.2, 0)))
        ov.append({'kind': 'fx', 'name': 'stars', 'xy': xy, 't': u, 'orbit': True, 'size': 150})
    return frame(c, items, ov, center=(6.0, SY, 2.0), radius=16,
                 dbg={'face': fdbg('milo', p), 'pack': PACK_POS, 'vault': VAULT_DROP})


VS_POS = (6.5, SY, -0.6)    # Vince standing over Milo in b3


def _s13_c(g):
    """b3: low angle, Vince over Milo, shovel on his shoulder, yanks the vault up on s13_snatch."""
    tb = CUE['s13_b3']
    sn = CUE['s13_snatch']
    u = g - sn
    p = {'pos': VS_POS, 'yaw': 8, 'face': 'smug', 'head_pitch': 18, 'look': (0.4, -0.6),
         'arm_l': (150, 10), 'prop_l': {'name': 'shovel', 'rot': (0, 90, 0), 'offset': (0, 0.0, 0)}}
    vc = add(VAULT_DROP, (0, 1.18, 0))
    vrot = (20, 0, 0)
    if u < -0.45:
        p['bend'] = 6
        p['arm_r'] = (10, 8)
    elif u < 0:
        k = smooth((u + 0.45) / 0.35)
        p['bend'] = 6 + 30 * k
        p['arm_r'] = (10 + 35 * k, 8)
        p['head_pitch'] = 18 + 10 * k
        p['face'] = 'evil_grin'
    else:
        k = back_out(clamp(u / 0.12), 2.2)
        p['bend'] = lerp(36, -8, k)
        p['arm_r'] = (lerp(45, 128, k), lerp(8, 26, k))
        p['head_pitch'] = lerp(28, -10, k)
        p['face'] = 'evil_grin'
        H = A.hand_matrix('vince', p, 'r')
        up = unit(-np.asarray(H)[:3, 1])
        fist = pt(H, (0, 0, 0))
        tgt = add(fist, (0.2, 0.7, -0.4))
        kk = clamp(u / 0.08)
        vc = lerp(vc, tgt, kk)
        vrot = (20 + 25 * kk, 0, -10 * kk)
    items = island(g)
    items += A.avatar_items('vince', p)
    items += vault_items(vc, vrot)
    mp = _milo_flat_pose()
    mp['head_yaw'] = 10 * math.sin((g - tb) * 4)
    items += A.avatar_items('milo', mp)
    items += pack_items()
    items += kevin_in_pack(g)
    k = smooth((g - tb) / (CUE['s13_b4'] - tb))
    c = cam(lerp((7.3, SY + 5.4, 14.6), (7.4, SY + 5.2, 13.6), k), (7.9, SY + 3.7, -0.4), 40)
    if u >= 0:
        c = shake(c, g, sn, 0.2, 0.08)
    ov = []
    hc = A.head_center('milo', mp)
    ov.append({'kind': 'fx', 'name': 'stars', 'xy': px(c, add(hc, (0, 1.2, 0))), 't': g - tb, 'orbit': True, 'size': 120})
    if 0 <= u < 0.4:
        ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': px(c, vc), 't': u, 'size': 160})
    return frame(c, items, ov, center=(3.0, SY, 1.0), radius=16,
                 dbg={'vface': fdbg('vince', p), 'mface': fdbg('milo', mp), 'vault': vc})


QUOTE = (84.547 - 0.0, 86.062)   # replaced at import by words lookup below


def _quote_bounds():
    try:
        import json, os
        import timing
        wj = json.load(open(os.path.join(os.path.dirname(os.path.abspath(timing.__file__)), 'audio', 'words.json')))
        ws = [w for w in wj if w['shot'] == 'S13' and w['s'] >= CUE['s13_b4']]
        q = [w for w in ws if w['w'].lower().startswith("i'm")]
        if q:
            i0 = ws.index(q[0])
            return [(w['s'], w['e']) for w in ws[i0:]]
    except Exception:
        pass
    return []


QUOTE_WORDS = _quote_bounds()


def word_time(shot, word, default):
    """Start time of the first occurrence of `word` in `shot` (from audio/words.json)."""
    try:
        import json, os, timing
        wj = json.load(open(os.path.join(os.path.dirname(os.path.abspath(timing.__file__)), 'audio', 'words.json')))
        for w in wj:
            if w['shot'] == shot and w['w'].lower().strip('.,!?"') == word:
                return w['s']
    except Exception:
        pass
    return default


def punch(fov, g, t0, amount=0.2):
    """Zoom punch: fov drops by `amount` over ~4 frames with a small overshoot, then holds."""
    u = g - t0
    if u < 0:
        return fov
    return fov * (1 - amount * back_out(clamp(u / 0.13), 2.0))


S15_HIT = word_time('S15', 'hit', CUE['s15_b1'] + 1.0)


def mouth_open(g, words):
    """Mouth flap: opens on each word, closes between."""
    for s, e in words:
        if s <= g < e:
            u = (g - s) / max(0.05, e - s)
            return abs(math.sin(math.pi * min(1.0, u * max(1.0, (e - s) / 0.16)))) > 0.3
    return False


def lie_lift(g):
    """Vince's lift from the start of the quote: rises, stays tethered (S13 b4 -> S14)."""
    q0 = QUOTE_WORDS[0][0] if QUOTE_WORDS else CUE['s13_b4'] + 0.45
    u = g - q0
    if u < 0:
        return 0.0
    return 2.8 * (1 - math.exp(-u / 0.9)) + 0.08 * math.sin(u * 7)


def vince_strain(g, face=None):
    """Vince in the lie-lift state (S13 b4 / S14)."""
    q0 = QUOTE_WORDS[0][0] if QUOTE_WORDS else CUE['s13_b4']
    L = lie_lift(g)
    k = clamp(L / 2.8)
    yell = mouth_open(g, QUOTE_WORDS)
    in_quote = QUOTE_WORDS and QUOTE_WORDS[0][0] <= g <= QUOTE_WORDS[-1][1] + 0.05
    if face is None:
        face = ('yell' if yell else 'talk') if in_quote else 'yell'
    vp = vince_pose(L, g, face=face, glow=0.25 + 0.5 * k, tremble=0.04 * k, squash=1.0 + 0.07 * k,
                    leg_l=(0, 3), leg_r=(0, 3))
    if face == 'talk':
        vp['mouth'] = 0.35
    return vp, L, k


def _s13_d(g):
    """b4: fast push-in on Vince at his landing spot, vault overhead, yelling the lie."""
    t0 = CUE['s13_b4']
    vp, L, k = vince_strain(g)
    items = island(g)
    items += A.avatar_items(VB, vp) + boots_items() + straps_items(vp, tremble=0.03 * k, g=g)
    items += vince_overhead_vault(vp, g=g)
    items += P.prop('shovel', pos=add(VPOS, (-2.0, -0.3, 0.6)), rot=(30, 0, 12))
    hc = A.head_center(VB, vp)
    kk = back_out(clamp((g - t0) / 0.32), 1.2)
    h0 = A.head_center(VB, vince_pose(0, g))
    c = aim(add(h0, (0, 0.5 * L, 0)), (-0.2, 0.06, -1), lerp(95, 215, kk), 40, 560, lerp(1000, 1080, kk))
    ov = []
    if L > 0.01:
        ov.append({'kind': 'fx', 'name': 'lift', 'xy': px(c, add(VPOS, (0, L, 0))), 't': g - t0, 'w': 520,
                   'strength': clamp(L / 1.0)})
    return frame(c, items, ov, center=VPOS, radius=16, dbg={'face': fdbg(VB, vp)})


def _s13_e(g):
    """b4 cont.: low hero angle; body pulled up by the lie, gold boots planted, straps taut; hold through the echo."""
    t0 = S13E_T
    vp, L, k = vince_strain(g)
    items = island(g)
    items += A.avatar_items(VB, vp) + boots_items() + straps_items(vp, tremble=0.05, g=g)
    items += vince_overhead_vault(vp, g=g)
    items += P.prop('shovel', pos=add(VPOS, (-2.0, -0.3, 0.6)), rot=(30, 0, 12))
    k2 = smooth((g - t0) / (CUT['S13'][1] - t0))
    c = aim(add(VPOS, (0, 4.1, 0)), (-0.75, 0.12, -0.65), lerp(110, 116, k2), 66, 560, 1150)
    c = shake(c, g, CUE['s13_echo'], 0.5, 0.06, roll=0.8, freq=9)
    ov = [{'kind': 'fx', 'name': 'lift', 'xy': px(c, add(VPOS, (0, 0.2, 0))), 't': g - t0, 'w': 560,
           'strength': 1.0}]
    return frame(c, items, ov, center=VPOS, radius=16, dbg={'face': fdbg(VB, vp), 'boots': VPOS})


S13E_T = None


def s13(t, g):
    if g < CUE['s13_clang'] + 0.1:
        return _s13_a(g)
    if g < CUE['s13_b3']:
        return _s13_b(g)
    if g < CUE['s13_b4']:
        return _s13_c(g)
    if g < S13E_T:
        return _s13_d(g)
    return _s13_e(g)


# switch to the low reveal at the word "kid" (second half of the quote)
S13E_T = next((s for s, e in QUOTE_WORDS if s > (QUOTE_WORDS[0][0] + 0.5)), CUE['s13_b4'] + 1.1) \
    if QUOTE_WORDS else CUE['s13_b4'] + 1.1


# ================================================================= S14
def _s14_a(g):
    """b1 "Huge mistake.": cloud level, Kevin at the lip of the fallen backpack, dead still, one slow blink."""
    t0 = CUT['S14'][0]
    bl = math.sin(math.pi * clamp((g - (t0 + 0.55)) / 0.45))
    items = island(g)
    items += pack_items() + kevin_in_pack(g, blink=bl)
    H = C.turtle_in_pack_head(pack_top_m(), face='front', head=1.0)
    fwd = unit(np.asarray(pack_top_m())[:3, 2])
    side = unit(np.cross([0, 1, 0], fwd))
    cp = add(H, add(mul(fwd, 4.2), mul(side, -1.2)))
    cp = (cp[0], SY + 0.9, cp[2])
    c = cam(cp, add(H, (0, 0.3, 0)), 40)
    return frame(c, items, [], center=PACK_POS, radius=12)


def kevin_walk_pos(k):
    return lerp(PACK_POS, KEV_B, k)


KEV_YAW = math.degrees(math.atan2(KEV_B[0] - PACK_POS[0], KEV_B[2] - PACK_POS[2]))


def _s14_b1(g):
    """b2: Kevin flops out of the pack and starts the plod; Vince straining in the background."""
    t0 = CUE['s14_b2']
    u = g - t0
    items = island(g)
    items += pack_items()
    out = clamp(u / 0.35)
    # out of the pack: rise, tip forward, drop onto the cloud in front of the pack
    start = add(PACK_POS, (0, 0.9, 0))
    land = add(PACK_POS, mul(unit((math.sin(math.radians(KEV_YAW)), 0, math.cos(math.radians(KEV_YAW)))), 1.6))
    if out < 1:
        pos = lerp(start, land, ease_in(out))
        pos = add(pos, (0, 0.6 * math.sin(math.pi * out), 0))
        kp = {'pos': pos, 'yaw': KEV_YAW, 'pitch': 40 * (1 - out) - 10, 'head': 1.0}
    else:
        w = u - 0.35
        kp = {'pos': add(land, mul(unit(sub(KEV_B, PACK_POS)), 0.35 * w)), 'yaw': KEV_YAW, 'walk': w / 2.4,
              'squash': 1 - 0.1 * math.exp(-w * 10), 'head': 1.0}
    items += C.turtle_items(kp)
    items.append(blob_shadow((kp['pos'][0], SY, kp['pos'][2]), 1.5, 0.3))
    mp = _milo_flat_pose()
    mp['head_yaw'] = 10 * math.sin(g * 4)
    items += A.avatar_items('milo', mp)
    items += vault_items(add(VAULT_DROP, (0, 1.18, 0)), (20, 0, 0)) if False else []
    P0 = C.turtle_head(dict(kp, pitch=0, squash=1.0))
    c = aim(P0, (0.8, -0.16, -0.5), lerp(300, 320, smooth(u / 1.1)), 40, 600, 1150)
    ov = []
    if 0 <= u - 0.35 < 0.6:
        ov.append({'kind': 'fx', 'name': 'dust', 'xy': px(c, land), 't': u - 0.35, 'size': 160})
    return frame(c, items, ov, center=(5.0, SY, 2.0), radius=16, dbg={'kev': C.turtle_head(kp)})


def _s14_b2(g):
    """b2 cont.: reverse from beside Vince's boot; Kevin plods toward us, blank."""
    t0 = S14B2_T
    u = g - t0
    k = lerp(0.42, 0.72, u / (S14C_T - t0))
    kp = {'pos': kevin_walk_pos(k), 'yaw': KEV_YAW, 'walk': (g - CUE['s14_b2']) / 2.4, 'head': 1.0}
    items = island(g)
    items += C.turtle_items(kp)
    vp, L, k2 = vince_strain(g, face='strain')
    items += A.avatar_items(VB, vp) + boots_items() + straps_items(vp, tremble=0.05, g=g)
    H = C.turtle_head(kp)
    cp = lerp((-9.4, SY + 5.1, -4.4), (-8.8, SY + 4.6, -3.8), smooth(u / 1.0))
    c = cam(cp, (-3.0, SY + 0.9, 2.4), 40)
    ov = [{'kind': 'fx', 'name': 'lift', 'xy': px(c, add(VPOS, (0, 2.0, 0))), 't': u, 'w': 300, 'strength': 0.7}]
    return frame(c, items, ov, center=KEV_B, radius=14, dbg={'kev': H, 'boot': BOOT_F and pt(BOOT_F['r'], (0, 1, 0))})


S14B2_T = None
S14C_T = None


def kevin_bite_pose(g):
    """Kevin reared up at the right-boot strap, mouth on the strap."""
    chomp = CUE['s14_chomp']
    u = g - chomp
    if u < 0:
        k = smooth((g - S14C_T) / (chomp - 0.06 - S14C_T))
        jaw = 0.6 * smooth((g - S14C_T - 0.05) / 0.2)
        hp, pitch = lerp(0, -18, k), lerp(0, -8, k)
    else:
        jaw = lerp(0.6, 0.05, clamp(u / (2 * DT)))
        hp, pitch = -18, -8
        # one slow chew while holding on
        cu = g - (chomp + 0.75)
        if 0 < cu < 0.7:
            jaw = 0.05 + 0.12 * math.sin(math.pi * cu / 0.7)
    kp = {'yaw': -65.0, 'pitch': pitch, 'head_pitch': hp, 'head_yaw': 35.0, 'jaw': jaw, 'head': 1.0, 'pos': (0, 0, 0)}
    if u > 0.25:
        # tugging on the strap like a dog with a rope
        env = clamp((u - 0.25) / 0.3)
        kp['roll'] = 5.0 * env * math.sin(2 * math.pi * 1.6 * (u - 0.25))
        kp['yaw'] = -65.0 + 5.0 * env * math.sin(2 * math.pi * 0.8 * (u - 0.25) + 1.0)
    return kp


def bite_point(vp):
    a, b = strap_ends(vp, 'r')
    return lerp(a, b, 0.17)


def _s14_c(g):
    """b3: tight comedic zoom on boot + strap: CHOMP on s14_chomp, SNAP on s14_snap, feet shoot up."""
    chomp, snap = CUE['s14_chomp'], CUE['s14_snap']
    us = g - snap
    vp_ref, _, _ = vince_strain(CUE['s14_chomp'], face='strain')
    vp_ref = dict(vp_ref, pos=VPOS, roll=0)
    bp = bite_point(vp_ref)
    kp = kevin_bite_pose(g)
    m0 = C.turtle_mouth(kp)
    kp['pos'] = sub(bp, sub(m0, (0, 0, 0)))
    kp['pos'] = (kp['pos'][0], kp['pos'][1], kp['pos'][2])
    # keep him on the cloud: rearing is done by pitch; compensate height so the mouth stays on the strap
    items = island(g)
    if us < 0:
        vp, L, k = vince_strain(g, face='strain')
        vp = dict(vp, pos=VPOS, roll=0)
        items += A.avatar_items(VB, vp) + boots_items()
        a, b = strap_ends(vp, 'l')
        items += P.strap(a, b, width=0.4)
        a, b = strap_ends(vp_ref, 'r')
        tug = 0.0
        if g > chomp:
            tug = 0.05 * math.sin((g - chomp) * 40) * clamp((g - chomp) / 1.5)
        items += P.strap(a, add(b, (tug, 0, 0)), width=0.4)
    else:
        L = lie_lift(snap) + 40 * ease_in(clamp(us / 0.45)) + 12 * us
        vp, _, _ = vince_strain(g, face='scream')
        vp = dict(vp, lift=L, pos=VPOS, roll=0)
        if L < 25:
            items += A.avatar_items(VB, vp)
        items += boots_items() + straps_items(vp, broken=True)
        kp['rock'] = 'strap'
        rk = back_out(clamp(us / 0.25), 1.5)
        kp['pos'] = add(kp['pos'], (0.45 * rk, 0.0, -0.15 * rk))
        rk2 = smooth((us - 0.12) / 0.3)
        kp['head_yaw'] = 35 + 10 * rk2
        kp['yaw'] = kp['yaw'] + 40 * rk2
        kp['pitch'] = lerp(-8, 0, rk)
        kp['head_pitch'] = lerp(-18, -4, rk)
    items += C.turtle_items(kp)
    items.append(blob_shadow((kp['pos'][0], SY, kp['pos'][2]), 1.4, 0.3))
    H = C.turtle_head(kp)
    tgt = lerp(H, bp, 0.5)
    kz = back_out(clamp((g - S14C_T) / 0.25), 1.4)
    far = cam(add(bp, (1.4, 1.8, 9.5)), add(bp, (0.3, 1.2, 0)), 40)
    near = cam(add(bp, (0.8, 1.0, 5.0)), add(bp, (0.25, 0.55, 0)), 40)
    c = cam(lerp(far['pos'], near['pos'], kz), lerp(far['target'], near['target'], kz), 40)
    if g >= chomp:
        kp2 = smooth((g - chomp) / (snap - chomp))
        c = cam(lerp(c['pos'], c['target'], 0.18 * kp2), c['target'], 40)
    if us >= 0:
        H2 = C.turtle_head(dict(kp, roll=0))
        kk = smooth((us - 0.1) / 0.35)
        d = unit(sub(near['target'], near['pos']))
        ca = aim(H2, d, 330, 40, 600, 1120)
        c = cam(lerp(c['pos'], ca['pos'], kk), lerp(c['target'], ca['target'], kk), 40)
    if g >= chomp:
        c = shake(c, g, chomp, 0.18, 0.06, roll=1.0)
    if us >= 0:
        c = shake(c, g, snap, 0.3, 0.1, roll=2.0)
        c = dict(c, fov=lerp(40, 34, back_out(clamp(us / 0.2))))
    ov = []
    if 0 <= g - chomp < 0.4:
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': px(c, bp), 't': g - chomp, 'size': 150})
    if us < 0:
        fx_, fy_ = px(c, A.foot_matrix(VB, vince_strain(g)[0], 'r')[:3, 3])
        ov.append({'kind': 'fx', 'name': 'lift', 'xy': (fx_, max(fy_, 760)), 't': g - S14C_T, 'w': 380,
                   'strength': 0.7})
    if us >= 0:
        ov.append({'kind': 'fx', 'name': 'snap', 'xy': px(c, bp), 't': us, 'size': 190})
        ov.append({'kind': 'fx', 'name': 'lift', 'xy': px(c, add(VPOS, (0, 2.0, 0))), 't': us, 'w': 300,
                   'strength': clamp(1 - us / 0.5)})
    return frame(c, items, ov, center=KEV_B, radius=12, dbg={'kev': H, 'bite': bp})


def s14(t, g):
    if g < CUE['s14_b2']:
        return _s14_a(g)
    if g < S14B2_T:
        return _s14_b1(g)
    if g < S14C_T:
        return _s14_b2(g)
    return _s14_c(g)


S14B2_T = CUE['s14_b2'] + 1.05
S14C_T = CUE['s14_chomp'] - 0.4


# ================================================================= S15
S15_LIFT = 3.6


def _s15_a(g):
    """b1: close-up, Vince hovering above the island, shades pop off, scream, shaking harder, glow to white."""
    t0 = CUT['S15'][0]
    wh = CUE['s15_whoosh']
    u = g - t0
    k = clamp(u / (wh - t0))
    tr = 0.03 + 0.16 * k * k
    vp = vince_pose(S15_LIFT + 0.15 * math.sin(u * 3), g, face='scream', shades=False, glow=0.5 + 0.5 * k,
                    tremble=tr, leg_l=(10 + 20 * noise(g, 4, 1), 6), leg_r=(-6 + 20 * noise(g, 4, 2), 6))
    items = island(g)
    items += A.avatar_items(VB, vp)
    items += vince_overhead_vault(vp, slip=k ** 1.5, g=g)
    hc = A.head_center(VB, vp)
    # loose shades tumbling away
    su = u
    if su < 0.6:
        sp = add(hc, (0.0 + 2.4 * su, 0.12 + 3.0 * su - 4 * su * su, 0.62 + 1.2 * su))
        M = mat_trs(sp, (VYAW + 400 * su, 200 * su, 300 * su))
        items.append({'kind': 'box', 'size': (1.15, 0.3, 0.08), 'color': (20, 20, 26), 'm': M})
        items.append({'kind': 'box', 'size': (0.9, 0.06, 0.1), 'color': (255, 200, 60), 'm': M @ trans(0, 0.13, 0)})
    c = cam(add(hc, (1.8, -0.9, 9.8)), add(hc, (0.1, 0.9, 0)), 44)
    c = cam(lerp(c['pos'], add(hc, (1.4, -0.7, 8.2)), smooth(k)), c['target'], 44)
    c = dict(c, fov=punch(44, g, S15_HIT, 0.18))
    jit = 0.02 + 0.08 * k * k
    c = dict(c, pos=add(c['pos'], (noise(g, 19, 1) * jit, noise(g, 23, 2) * jit, 0)),
             target=add(c['target'], (noise(g, 19, 1) * jit, noise(g, 23, 2) * jit, 0)))
    ov = []
    if u < 0.35:
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': px(c, add(hc, (0, 0.1, 0.6))), 't': u, 'size': 170})
    ov.append({'kind': 'fx', 'name': 'lift', 'xy': (520, 1750), 't': u, 'w': 900, 'strength': 0.5 + 0.5 * k})
    if k > 0.55:
        ov.append({'kind': 'fx', 'name': 'flash', 'xy': (540, 960), 't': 0.0, 'color': (255, 250, 230),
                   'alpha': 0.75 * ((k - 0.55) / 0.45) ** 1.6})
    items.append(P.glow(add(hc, (0, -1.0, -0.8)), 4 + 5 * k, (255, 230, 150), 0.4 + 0.6 * k))
    return frame(c, items, ov, center=VPOS, radius=16, post={'bloom': 0.3 + 0.9 * k}, dbg={'face': fdbg(VB, vp)})


UPCAM_POS = (-6.0, SY - 2.0, 24.0)


UPCAM_EL = 40.0


def kid_cam(g=None):
    """Wide looking up into starry space from just beyond the island rim (rim glow along the bottom ~18%).
    Near-static (a slow 3-degree drift up) so the path, the firework and the hidden kid hold still."""
    wh = CUE['s15_whoosh']
    k = 0.0 if g is None else smooth((g - wh) / (CUE['s15_b3'] - wh))
    el = math.radians(UPCAM_EL + 3.0 * k)
    d = (0.0, math.sin(el), -math.cos(el))
    return cam(UPCAM_POS, add(UPCAM_POS, mul(d, 10.0)), 64)


def kid_pose(g, c):
    """Toothbrush Kid glued to the upper-right starry corner of the current camera, facing it."""
    pos = S.unproject(c, 850, 420, 92.0)
    d = unit(sub(c['target'], c['pos']))
    el = math.degrees(math.asin(d[1]))
    p = A.float_idle({'pos': pos, 'yaw': -8, 'pitch': el, 'face': 'bored'}, g - CUT['S15'][0])
    p['arm_r'] = (60, -30)
    p['prop_r'] = {'name': 'toothbrush', 'rot': (0, 60, 0)}
    p['look'] = (-0.2, 0)
    return p


# --- S15 b2 rocket path: screen keyframes on the base camera (px, py) + log-depth, fixed in world space
ROCKET_D0, ROCKET_D1 = 8.5, 175.0
ROCKET_FLY = 0.9          # seconds from whoosh to "a dot"


def rocket_s(u):
    """Path parameter 0..1 vs seconds since whoosh: quick launch, then a long recession."""
    x = clamp(u / ROCKET_FLY)
    return x ** 1.45


def rocket_point(s_):
    """World point (Vince's body centre) at path parameter s_ (curves up the centre-left)."""
    c0 = kid_cam(CUE['s15_whoosh'])
    x = lerp(450, 505, s_) - 150 * math.sin(math.pi * min(1.0, s_ * 1.15))
    y = lerp(1420, 905, 1 - (1 - s_) ** 2.2)
    d = ROCKET_D0 * (ROCKET_D1 / ROCKET_D0) ** s_
    return S.unproject(c0, x, y, d)


def rocket_age(s_):
    """Seconds after whoosh at which Vince passed path parameter s_."""
    if s_ >= 1:
        return ROCKET_FLY
    return ROCKET_FLY * s_ ** (1 / 1.45)


FW_POS = None


def _firework(g, c, dn):
    """Big multi-ring firework at the end of Vince's path + falling embers."""
    u = g - dn
    E = FW_POS
    items, ov = [], []
    if u < 0:
        return items, ov
    items += P.burst(E, u, n=56, color=(255, 214, 90), speed=150.0, gravity=40.0)
    items += P.burst(E, u, n=40, color=(255, 255, 240), speed=100.0, gravity=32.0)
    items += P.burst(E, u, n=26, color=(255, 150, 200), speed=62.0, gravity=24.0)
    items += P.burst(add(E, (14.0, 10.0, 0.0)), u - 0.12, n=28, color=(255, 236, 150), speed=70.0, gravity=28.0)
    if u < 0.5:
        k = 1 - u / 0.5
        items.append(P.glow(E, 60 + 50 * (1 - k), (255, 220, 140), 0.9 * k, blend='add'))
    items += P.sparkle(E, 34.0, 0.45 + u * 0.5, (255, 250, 220))
    # embers drifting down for the rest of the setup
    for i in range(26):
        a = i * 2.39996
        r = 20 + 60 * ((i * 37) % 11) / 10.0
        t0 = 0.25 + 0.02 * (i % 7)
        te = u - t0
        if te < 0:
            continue
        p = add(E, (r * math.cos(a), r * 0.6 * math.sin(a) - 22.0 * te * te - 10.0 * te, r * 0.3 * math.sin(a * 1.7)))
        al = clamp(1 - te / 1.4) * (0.6 + 0.4 * math.sin(te * 9 + i))
        if al > 0.05:
            items.append(P.glow(p, 3.2, (255, 200 if i % 3 else 160, 120 if i % 3 else 190), al, blend='add'))
    if u < 0.16:
        ov.append({'kind': 'fx', 'name': 'flash', 'xy': (540, 960), 't': u, 'color': 'gold', 'alpha': 0.35})
    ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': px(c, E), 't': u, 'size': 260, 'n': 3})
    return items, ov


KID_BOX = (780, 290, 905, 455)     # px, with margin around the kid's measured box


def _item_xy(c, it):
    if 'pos' in it:
        p = it['pos']
    elif 'm' in it:
        p = np.asarray(it['m'], float)[:3, 3]
    else:
        return None
    return px(c, p)


def _clear_kid(c, items):
    """Drop firework sprites that would land on the hidden kid (he must stay untouched)."""
    x0, y0, x1, y1 = KID_BOX
    out = []
    for it in items:
        xy = _item_xy(c, it)
        if xy is not None:
            sz = it.get('size', 0)
            sz = max(sz) if isinstance(sz, (tuple, list)) else float(sz or 0)
            r = 0.5 * sz * 1536.0 / max(1.0, project(c, it.get('pos', np.asarray(it.get('m', np.eye(4)))[:3, 3]))[2])
            if x0 - r < xy[0] < x1 + r and y0 - r < xy[1] < y1 + r:
                continue
        out.append(it)
    return out


def _s15_b(g):
    """b2: wide up into space from just beyond the rim. Vince launches CLOSE to camera (huge, screaming,
    flailing, fat gold trail), recedes along a curve up the centre-left to a dot, and bursts into a big
    firework on s15_ding. HIDDEN: the Toothbrush Kid in the upper-right corner for the whole setup."""
    wh, dn = CUE['s15_whoosh'], CUE['s15_ding']
    u = g - wh
    c = kid_cam(g)
    if u < 0.3:
        c = shake(c, g, wh, 0.3, 0.12, roll=1.5)
    items = island(g)
    # Toothbrush Kid (Easter egg #3) - unchanged placement
    kp = kid_pose(g, c)
    items += A.avatar_items('tbkid', kp)
    items += P.prop('nest', pos=A.head_top('tbkid', kp), rot=(kp['yaw'], kp['pitch'], 0), scale=0.85)
    ov = []
    sv = rocket_s(u)
    # gold trail along the travelled path, each segment fading with the time since Vince passed it
    N = 46
    for i in range(1, N + 1):
        s1 = sv * i / N
        p1 = rocket_point(s1)
        age = u - rocket_age(s1)
        al = math.exp(-max(0.0, age) / 1.6)
        dist = ROCKET_D0 * (ROCKET_D1 / ROCKET_D0) ** s1
        wdt = 0.75 + 0.075 * dist
        hd = rocket_point(sv)
        if al > 0.03 and (u >= CUE['s15_ding'] - wh or np.linalg.norm(np.subtract(p1, hd)) > 3.2):
            items.append(P.glow(p1, wdt * 0.95, (255, 175, 60), 0.16 * al, blend='add'))
            items.append(P.glow(p1, wdt * 0.32, (255, 240, 190), 0.30 * al, blend='add'))
    head = rocket_point(sv)
    if u < dn - wh:
        dist = ROCKET_D0 * (ROCKET_D1 / ROCKET_D0) ** sv
        feet = add(head, (0, -2.6, 0))
        yaw = math.degrees(math.atan2(c['pos'][0] - head[0], c['pos'][2] - head[2]))
        vp = A.flail({'pos': feet, 'yaw': yaw, 'pitch': -12, 'face': 'scream', 'shades': False, 'glow': 1.0,
                      'boots': None}, u * 1.4)
        vp['leg_l'] = (-10 + 8 * math.sin(u * 30), 6)
        vp['leg_r'] = (-18 - 8 * math.sin(u * 30), 6)
        items += A.avatar_items(VB, vp)
        items.append(P.glow(add(head, (0, -3.6, 0)), 1.2 + 0.06 * dist, (255, 220, 120), 0.7, blend='add'))
        # rocket exhaust: a fat flame straight down from his bare feet (reads as the trail while he is close)
        ex = clamp(1 - (u - 0.35) / 0.35)
        if ex > 0:
            for j in range(12):
                q = add(head, (0, -3.2 - j * 0.55 * (1 + 0.04 * dist), 0.2 * j))
                rr = (1.5 - 0.07 * j) * (1 + 0.04 * dist)
                items.append(P.glow(q, rr, (255, 185, 60), 0.28 * ex, blend='add'))
                items.append(P.glow(q, rr * 0.4, (255, 245, 210), 0.45 * ex, blend='add'))
        for i in range(8):
            sp = add(head, (0.5 * math.sin(i * 2.1 + u * 9) * (1 + 0.03 * dist), -3.5 - i * (0.6 + 0.04 * dist),
                            0.5 * math.cos(i * 1.7 + u * 7)))
            items += P.sparkle(sp, 0.8 + 0.035 * dist, u + i * 0.13, (255, 220, 120))
        if u < 0.35:
            ov.append({'kind': 'fx', 'name': 'speed', 'xy': px(c, head), 't': u, 'dir': 'radial',
                       'strength': 1 - u / 0.35})
    fi, fo = _firework(g, c, dn)
    items += _clear_kid(c, [dict(it, blend='add') for it in fi])
    ov += fo
    kb = A.head_top('tbkid', kp)
    return frame(c, items, ov, center=VPOS, radius=30, post={'bloom': 0.4},
                 dbg={'kid_feet': kp['pos'], 'kid_top': kb, 'vince': head})


FW_POS = None


def _s15_c(g):
    """b3: the vault tumbles out of the sky into Milo's raised arms on s15_thump; Kevin beside him chewing."""
    th = CUE['s15_thump']
    t0 = CUE['s15_b3']
    u = g - th
    mp = {'pos': MILO_LAND, 'yaw': 42, 'face': 'shocked', 'head_pitch': -22, 'look': (0, 1)}
    if u < 0:
        # spots it, arms come up to catch (snappy, with overshoot)
        ka = back_out(clamp((g - (t0 + 0.55)) / 0.25), 1.6)
        kl = smooth((g - (t0 + 0.15)) / 0.3)
        mp['arm_l'] = (lerp(6, 160, ka), 14)
        mp['arm_r'] = (lerp(6, 160, ka), 14)
        mp['head_pitch'] = lerp(0, -22, kl)
        mp['look'] = (0, kl)
        mp['face'] = 'neutral' if kl < 0.5 else 'shocked'
        mp['blink'] = 0.0
    else:
        mp = A.hug_front(mp)
        mp['face'] = 'smile_big'
        sq = 1.0 - 0.14 * math.exp(-u * 8) * math.cos(u * 22)
        mp['squash'] = sq
        back = math.sin(math.pi * clamp(u / 0.5))
        mp['pos'] = add(MILO_LAND, (0.25 * back, 0, 0.3 * back))
        mp['roll'] = -10 * back
        mp['head_pitch'] = lerp(-22, -2, clamp(u / 0.3))
        mp['look'] = (0, 0)
        mp['leg_r'] = (25 * back, 0)
    hug = A.hug_point('milo', mp)
    items = island(g)
    items += A.avatar_items('milo', mp)
    if u < 0:
        mp_c = A.hug_front(dict(mp, pos=MILO_LAND))
        fall = add(A.hug_point('milo', mp_c), (0, 0.4, 0))
        T = -u
        vc = add(fall, (-0.4 * T, 13.0 * T * T + 7.0 * T, 0.3 * T))
        vr = (150 * T + 10, 260 * T, 90 * T)
        items += P.sparkle(add(vc, (0.0, 0.6, 1.3)), 3.0, g, (255, 245, 200))
        items += P.trail(add(vc, (0.6, 4.0, 0)), vc, 1.2, (255, 220, 120), alpha=0.6) if T > 0.05 else []
    else:
        vc = hug
        vr = (50, 0, 0)
    items += vault_items(vc, vr)
    kp = {'pos': KEV_END, 'yaw': 48, 'chew': (g - t0) / 1.2, 'rock': 'strap', 'head': 1.0}
    items += C.turtle_items(kp)
    items += boots_items() + straps_items(None, broken=True) if False else boots_items()
    for s in ('l', 'r'):
        a, _ = strap_ends(vince_pose(0, g), s)
        items += P.strap(a, add(a, (0, 0.55, 0)), width=0.4)
    hm = A.head_center('milo', {'pos': MILO_LAND})
    c = aim(hm, (-1.5, -0.2, -1), lerp(176, 186, smooth((g - t0) / (CUT["S15"][1] - t0))), 40, 700, 850)
    if u >= 0:
        c = shake(c, g, th, 0.25, 0.1, roll=1.5)
    ov = []
    if u >= 0:
        ov.append({'kind': 'fx', 'name': 'dust', 'xy': px(c, MILO_LAND), 't': u, 'size': 200})
        if u < 0.5:
            ov.append({'kind': 'fx', 'name': 'shock', 'xy': px(c, MILO_LAND), 't': u, 'size': 180, 'flat': 0.35})
        ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': px(c, hug), 't': u, 'size': 160})
    return frame(c, items, ov, center=(4.0, SY, 1.5), radius=16,
                 dbg={'face': fdbg('milo', mp), 'kev': C.turtle_head(kp), 'boots': VPOS, 'vault': vc})


def s15(t, g):
    if g < CUE['s15_whoosh']:
        return _s15_a(g)
    if g < CUE['s15_b3']:
        return _s15_b(g)
    return _s15_c(g)


FW_POS = rocket_point(1.0)

SHOTS = {'S13': s13, 'S14': s14, 'S15': s15}
