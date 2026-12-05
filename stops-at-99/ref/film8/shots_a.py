"""shots_a.py - ACT A: S01 (the hook: that guy smashing chests in the storm, the token advert, the item shop, his
squad getting jumped, the empty chest) and S02 (Milo and the miners).  Owner: ANIMATOR A.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  No state, no unseeded randomness.
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from world import look
import world
import avatar as A
import props as P
import props_pt as PT                     # MUST be imported before any avatar holds a pickaxe
import set_town as T
import set_storm as ST
import set_shop as SH
import cast
from engine import project

F = 1.0 / FPS
STORM = ST.STORM
GUY = world.GUY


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


def sub(a, b):
    return tuple(float(x) - float(y) for x, y in zip(a, b))


def scl(a, k):
    return tuple(float(x) * k for x in a)


def punch(t, dur=4 * F, amt=1.0, settle=0.35):
    """0 before t=0; snaps to amt over `dur` with a small overshoot, then settles."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return amt * 1.12 * (1 - (1 - u) ** 2)
    u = t - dur
    return amt * (1.0 + 0.12 * math.exp(-u / settle * 4.0) * math.cos(2 * math.pi * u / settle * 0.8))


def spring(t, freq=3.0, damp=5.0):
    if t < 0:
        return 0.0
    return math.exp(-damp * t) * math.cos(2 * math.pi * freq * t)


def bump(t, dur):
    """0 -> 1 -> 0 hump over dur (sin), 0 outside."""
    if t < 0 or t > dur:
        return 0.0
    return math.sin(math.pi * t / dur)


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


def blink_at(t, period=3.1, phase=0.0):
    u = (t + phase) % period
    if u < 0.16:
        return math.sin(math.pi * u / 0.16)
    return 0.0


def cam_of(pos, target, fov, roll=0.0):
    return {'pos': tuple(float(v) for v in pos), 'target': tuple(float(v) for v in target), 'fov': float(fov),
            'roll': float(roll)}


def face_px(cam, style, pose):
    """-> ((x, y) head centre px, head height px, hair-top y px)."""
    hc = A.head_center(style, pose)
    sc = float(pose.get('scale', 1.0)) * float(cast.STYLES[style].get('scale', 1.0))
    c = project(cam, hc)
    a = project(cam, add(hc, (0, 0.6 * sc, 0)))
    b = project(cam, add(hc, (0, -0.6 * sc, 0)))
    tp = project(cam, A.head_top(style, pose))
    return (round(c[0]), round(c[1])), round(abs(b[1] - a[1])), round(tp[1])


def token_px(cam, pos, scale):
    """projected diameter (px) of a token of world radius 0.8*scale at pos (screen-plane estimate)."""
    c = project(cam, pos)
    f = np.array(cam['target'], float) - np.array(cam['pos'], float)
    f /= np.linalg.norm(f)
    up = np.array((0.0, 1.0, 0.0))
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    e = project(cam, tuple(np.array(pos, float) + r * 0.8 * scale))
    return (round(c[0]), round(c[1])), round(2 * abs(e[0] - c[0]))


def unproject(cam, sx, sy, depth, w=1080, h=1920):
    """world point at screen px (sx, sy), `depth` units along the view axis."""
    p = np.array(cam['pos'], float)
    f = np.array(cam['target'], float) - p
    f /= np.linalg.norm(f)
    r = np.cross(f, (0.0, 1.0, 0.0))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    th = math.tan(math.radians(cam['fov']) / 2)
    nx, ny = sx / w * 2 - 1, 1 - sy / h * 2
    d = f + r * nx * th * w / h + u * ny * th
    return tuple(p + d * depth)


def px_per_unit(cam, depth, h=1920):
    return h / (2 * depth * math.tan(math.radians(cam['fov']) / 2))


def height_for_y(cam, xz, sy, lo=0.0, hi=60.0):
    """world y at (x, z) whose projection lands at screen y sy (bisection)."""
    for _ in range(40):
        m = (lo + hi) / 2
        if project(cam, (xz[0], m, xz[1]))[1] > sy:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


def dbg(fr, **kw):
    fr['_dbg'] = kw
    return fr


def yaw_to(a, b):
    """yaw (deg) that faces from a toward b (yaw 0 = +Z, 90 = +X)."""
    return math.degrees(math.atan2(b[0] - a[0], b[2] - a[2]))


def fwd_of(yaw):
    r = math.radians(yaw)
    return (math.sin(r), 0.0, math.cos(r))


def swing_phase(g, hits, first=None, wind=0.55, down=0.12, back=0.55):
    """Pickaxe swing phase (PT.swing_pose) from a list of impact times (global s): 0.5 exactly on each hit.
    Before each hit: wind-up 0 -> 0.4 over `wind` s (ease-out), hold-free fast down-swing 0.4 -> 0.5 over `down` s.
    After: rebound 0.5 -> 0.62 (0.1 s), recover to 1.0 (= ready 0) over `back` s.  Rest 0 in between.
    first = phase at the start of the timeline for the first hit (frame 0 already mid wind-up)."""
    for i, h in enumerate(hits):
        u = g - h
        if u < 0:
            d = -u
            if d <= down:
                return 0.5 - 0.1 * (d / down) ** 1.6
            if d <= down + wind:
                k = (d - down) / wind               # 0 at the top, 1 at the start of the wind-up
                return 0.4 * (1 - k) ** 1.4 if i or first is None else lerp(0.4, first, k)
            if i == 0 and first is not None:
                return first
            if i > 0 and g - hits[i - 1] < 0.1 + back:
                break
            return 0.0
        if i + 1 < len(hits) and g >= hits[i + 1] - down - wind:
            continue
        if u < 0.1:
            return 0.5 + 0.12 * ease_out(u / 0.1)
        if u < 0.1 + back:
            return 0.62 + 0.38 * smooth((u - 0.1) / back)
        if i + 1 == len(hits):
            return 0.0
    # recovering from the previous hit
    for i, h in enumerate(hits):
        u = g - h
        if 0 <= u < 0.1 + back:
            if u < 0.1:
                return 0.5 + 0.12 * ease_out(u / 0.1)
            return 0.62 + 0.38 * smooth((u - 0.1) / back)
    return 0.0


# ================================================================== S01
# The guy's spot, his yaw and the chest he hits (chest placed where swing_tip lands at phase 0.5).
G_POS = (39.5, 0.0, 6.4)
G_YAW = 28.0


def _impact_xz(pos, yaw):
    q = PT.swing_pose({'pos': pos, 'yaw': yaw}, 0.5)
    tp = PT.swing_tip(GUY, q)
    return (float(tp[0]), 0.0, float(tp[2]))


C_POS = _impact_xz(G_POS, G_YAW)
C_POS = add(C_POS, scl(fwd_of(G_YAW), 0.25))          # tip lands on the near half of the lid


def _guy(g, hits, face='deadpan', first=None, extra=None):
    ph = swing_phase(g, hits, first=first)
    base = {'pos': G_POS, 'yaw': G_YAW, 'face': face, 'blink': blink_at(g, 2.9, 0.7)}
    if extra:
        base.update(extra)
    pose = PT.swing_pose(base, ph)
    return pose, ph


def _chest_hop(g, hits):
    """chest squash/hop after each impact: returns (lift, squash)."""
    lift, sq = 0.0, 1.0
    for h in hits:
        u = g - h
        if 0 <= u < 0.45:
            lift = max(lift, 0.35 * bump(u - 0.03, 0.28)) if u > 0.03 else lift
            sq = min(sq, 1.0 - 0.14 * math.exp(-u * 14))
    return lift, sq


def _sparks(g, hits, pos):
    out = []
    for i, h in enumerate(hits):
        u = g - h
        if 0 <= u < 1.0:
            out += P.burst(pos, u, n=22, color=(255, 220, 110), speed=5.5, gravity=6.0)
            if u < 0.12:
                out.append(P.glow(pos, 1.6 * (1 - u / 0.12) + 0.4, (255, 240, 180), 1.0))
    return out


def _token_items(g, pos, scale, face_yaw=0.0):
    yaw = face_yaw + 14.0 * math.sin(g * 1.3)
    bob = 0.12 * math.sin(g * 2.1)
    p = add(pos, (0, bob, 0))
    return PT.prop('token', pos=p, rot=(yaw + 6.0 * math.sin(g * 0.7), 0, 4.0 * math.sin(g * 1.1)), scale=scale, t=g,
                   glow=0.85, rays=1.0), p


BG_CHESTS = [((36.2, 0.0, 12.6), 70.0), ((35.6, 0.0, 3.2), 120.0), ((44.5, 0.0, 1.6), -30.0),
             ((37.4, 0.0, -2.5), 15.0), ((42.6, 0.0, 13.4), -60.0)]


def _bg_chests(g, skip=()):
    """other glowing golden chests scattered on the storm street (every chest is a lottery ticket)."""
    out = []
    for i, (p, y) in enumerate(BG_CHESTS):
        if i in skip:
            continue
        out += PT.prop('chest_gold', pos=p, rot=(y, 0, 0), glow=1.0, t=g + 0.37 * i)
    return out


# b1 stages the guy a little more toward the camera (yaw 60) than b3/b4 so guy + chest fill the frame
G_YAW_B1 = 60.0
C_POS_B1 = add(_impact_xz(G_POS, G_YAW_B1), scl(fwd_of(G_YAW_B1), 0.25))
B1_VIEW = 80.0                                  # yaw of the camera's back direction (camera sits east of the guy)


def _b1_cam(g):
    """two setups: A (frame 0 .. s01_clink2) medium on guy + chest, B (from the clink2 impact frame) low close on
    the chest strike.  Returns (unshaken cam, setup, token screen spec)."""
    c2 = CUE['s01_clink2']
    back = np.array(fwd_of(B1_VIEW))
    right = np.array((back[2], 0.0, -back[0]))
    if g < c2 - F / 2:
        k = smooth((g - CUT['S01'][0]) / (c2 - CUT['S01'][0]))
        d = lerp(14.3, 13.9, k)
        tgt = np.array((40.3, 3.30, 8.0)) + right * 0.8
        pos = tgt + back * d
        pos[1] = 1.0
        fov = 40.5 * (1.0 - 0.05 * punch(g - CUE['s01_odds'], settle=0.4) *
                      (1 - smooth((g - CUE['s01_odds'] - 0.5) / 0.6)))
        return cam_of(pos, tgt, fov), 'A', (372, 322, 268.0)
    k = smooth((g - c2) / (CUE['s01_b2'] - c2))
    d = lerp(9.2, 8.5, k)
    backB = np.array(fwd_of(95.0))                     # low 3/4 from his right: chest centred, face clear of the pick
    base = np.array(lerp(C_POS_B1, G_POS, 0.1)) + np.array((-backB[2], 0.0, backB[0])) * -0.35
    base[1] = 2.95
    pos = base + backB * d
    pos[1] = 0.5
    return cam_of(pos, base, 48.0), 'B', (420, 322, 310.0)


def _s01_b1(g):
    hits = [CUE['s01_clink1'], CUE['s01_clink2']]
    gl = smooth((g - (CUE['s01_odds'] + 0.25)) / 0.15) * (1 - smooth((g - (CUE['s01_clink2'] - 0.9)) / 0.15))
    ph = swing_phase(g, hits, first=0.3)
    pose = PT.swing_pose({'pos': G_POS, 'yaw': G_YAW_B1, 'face': 'deadpan', 'blink': blink_at(g, 2.9, 0.7),
                          'look': (0.55 * gl, 0.05 * gl), 'head_yaw': 14 * gl}, ph)
    cam0, setup, (tx, ty, tpx) = _b1_cam(g)
    cam = cam0
    for h in hits:
        cam = shake(cam, g - h, amp=0.10 if setup == 'A' else 0.07, dur=0.22)
    P.set_camera(cam)
    lift, sq = _chest_hop(g, hits)
    items = list(T.town_items())
    items += ST.storm_items(g, cam)
    items += A.avatar_items(GUY, pose)
    items += PT.prop('chest_gold', pos=add(C_POS_B1, (0, lift, 0)), rot=(G_YAW_B1, 0, 0),
                     scale=(1.15, 1.15 * sq, 1.15), glow=1.0, t=g)
    tip = PT.swing_tip(GUY, PT.swing_pose({'pos': G_POS, 'yaw': G_YAW_B1}, 0.5))
    items += _sparks(g, hits, tip)
    # the advert token: pinned in the sky strip above the chest (placed from the unshaken camera every frame so
    # the push-in and the zoom punch never drag it into the caption band or the top margin)
    TD = 12.0 if setup == 'A' else 9.0                 # in front of the storm wall (behind it the token washes out)
    tk_pos = unproject(cam0, tx, ty, TD)
    tk_s = tpx / (1.6 * px_per_unit(cam0, TD))
    tk, tkp = _token_items(g, tk_pos, tk_s, yaw_to(tk_pos, cam['pos']))
    items += tk
    items.append(P.glow(add(tkp, (-0.6, 0, 0)), 3.4 * tpx / 268.0, (255, 200, 90), 0.55))
    items += _bg_chests(g)
    ov = []
    if g >= CUE['s01_odds']:
        ov.append({'kind': 'banner', 'xy': (520, 1470), 't': g - CUE['s01_odds'], 'title': 'PIRATE TOKEN',
                   'sub': '1 IN 137,500'})
    fr = {'cam': cam, 'items': items, **look('storm', center=G_POS, radius=24), 'overlay': ov}
    corners = [project(cam0, add(C_POS_B1, (dx * 0.92, 0, dz * 0.92))) for dx in (-1, 1) for dz in (-1, 1)]
    top = min(project(cam0, add(C_POS_B1, (dx * 0.92, 1.67, dz * 0.6)))[1] for dx in (-1, 1) for dz in (-1, 1))
    tips = max(project(cam0, PT.swing_tip(GUY, pose))[0], 0)
    return dbg(fr, setup=setup, face=face_px(cam0, GUY, pose), feet=round(project(cam0, G_POS)[1]),
               token=token_px(cam0, tkp, tk_s), chest_bottom=round(max(c[1] for c in corners)),
               chest_top=round(top), chest_x=(round(min(c[0] for c in corners)), round(max(c[0] for c in corners))),
               impact=[round(v) for v in project(cam0, tip)[:2]], tip_x=round(tips), n=len(items), phase=round(ph, 2))


# ------------------------------------------------------------------ S01 b2: the item shop, $0 FREE
SHOP = SH.SHOP


def _tag_scale(u):
    """bounce-stamp of the $0 FREE tag, u = seconds since s01_free: 1 -> 1.25 -> 0.92 -> 1 over ~0.35 s."""
    if u < 0:
        return 1.0
    if u < 0.08:
        return 1.0 + 0.25 * ease_out(u / 0.08)
    if u < 0.2:
        return 1.25 - 0.33 * smooth((u - 0.08) / 0.12)
    if u < 0.36:
        return 0.92 + 0.08 * smooth((u - 0.2) / 0.16)
    return 1.0


def _s01_b2(g):
    t0, tf = CUE['s01_b2'], CUE['s01_free']
    k = (g - t0) / (tf - t0)                       # 0 at the cut, 1 on "free"
    kk = smooth(k) * 0.85 + 0.15 * clamp(k)
    after = max(0.0, g - tf)
    pos = lerp((-20.0, 9.2, -30.5), (-20.0, 10.4, -34.2), kk)
    pos = add(pos, (0.0, 0.0, -0.25 * after))       # keep drifting in after the stamp
    tgt = lerp((-20.2, 14.4, -56.0), (-20.1, 15.4, -56.0), kk)
    fov = lerp(72.0, 68.0, kk) * (1.0 - 0.10 * punch(g - tf, settle=0.35) * (1 - smooth((g - tf - 0.3) / 0.25)))
    cam = shake(cam_of(pos, tgt, fov), g - tf, amp=0.12, dur=0.25)
    P.set_camera(cam)
    tag = _tag_scale(g - tf)
    items = list(T.town_items()) + SH.shop_exterior(g, tag_scale=tag) + list(world.town_sky(mansion=False, layers=(1, 2)))
    ts = SHOP['token_spot']
    cam0 = cam_of(pos, tgt, fov)
    tk = (ts[0], height_for_y(cam0, (ts[0], ts[2]), 335), ts[2])
    nat = 2.6 * 1.6 * px_per_unit(cam0, float(np.linalg.norm(np.subtract(tk, pos))))
    tk_s = 2.6 * clamp(nat, 255.0, 285.0) / nat
    tki, tkp = _token_items(g, tk, tk_s, yaw_to(tk, cam['pos']))
    items += tki
    ov = []
    if g >= tf:
        tag_xy = project(cam, SHOP['tag'])
        ov.append({'kind': 'fx', 'name': 'stars', 'xy': (tag_xy[0] + 330, tag_xy[1] - 120), 't': g - tf, 'size': 120})
    fr = {'cam': cam, 'items': items, **look('day', center=(-20.5, 0, -60), radius=40), 'overlay': ov}
    return dbg(fr, token=token_px(cam, tkp, tk_s), tag=[round(v) for v in project(cam, SHOP['tag'])[:2]], n=len(items))


# ------------------------------------------------------------------ S01 b3: "see that guy?" + the squad getting jumped
FIGHT = STORM['jumped']                                    # (36.4, 0, 0.6) centre of the fight cloud
KIDS = world.GUY_SQUAD                                     # stu1, stu5, stu8
KID_FACES = ('panic', 'scream', 'dizzy')
B3_HITS = None


def _b3_hits():
    """the guy's own rhythm during b3/b4 (one swing per ~1.05 s, last one lands on s01_clink3)."""
    c3 = CUE['s01_clink3']
    return [c3 - 1.05 * n for n in (3, 2, 1)] + [c3]


def _fight_cloud(g, center, size=1.0, alive=1.0):
    """churning cartoon dust cloud: looping puffs on fixed phases (pure function of g)."""
    out = []
    if alive <= 0:
        return out
    for i in range(14):
        rng = np.random.default_rng([41, i])
        ox, oy, oz, ph, sz, per = rng.uniform(-1.4, 1.4), rng.uniform(0.4, 1.9), rng.uniform(-1.2, 1.2), \
            rng.uniform(0, 1), rng.uniform(2.2, 3.2), rng.uniform(0.75, 0.95)
        u = ((g / per) + ph) % 1.0 * 0.9
        out += P.puff(add(center, (ox * size, oy * size, oz * size)), sz * size * alive, u, color=(250, 244, 236))
    # a few limbs / bodies poking out are the kids themselves (drawn by _kids)
    return out


def _kid_pose(i, g, launch):
    """kid i: scrapping inside the cloud until `launch`, then tossed in a tumbling arc (pure function of g)."""
    st = KIDS[i]
    sp = STORM['jumped_spots'][i]
    yaw0 = STORM['yaw']['jumped_spots'][i]
    face = KID_FACES[i]
    u = g - launch
    if u < 0:
        jig = 0.18 * math.sin(g * 17 + i * 2.1)
        pose = A.flail({'pos': add(sp, (jig, 0, -jig)), 'yaw': yaw0 + 40 * math.sin(g * 5 + i), 'face': face,
                        'lift': 0.25 * abs(math.sin(g * 9 + i))}, g + i * 0.3, speed=2.4)
        return st, pose
    rng = np.random.default_rng([77, i])
    # launch velocity in camera-B screen terms: (lateral, up, away) so each arc reads in the picture plane
    lat, up, away = ((-2.0, 8.0, 1.0), (2.6, 7.5, 1.5), (0.8, 8.5, 2.0))[i]
    fB, rB = CAMB_F, CAMB_R
    vx, vy, vz = rB[0] * lat + fB[0] * away, up, rB[2] * lat + fB[2] * away
    spin_p, spin_r = rng.uniform(500, 700) * (1 if i % 2 else -1), rng.uniform(150, 320)
    grav = -14.0
    c = add(sp, (0, 2.6, 0))
    p = (c[0] + vx * u, c[1] + vy * u + 0.5 * grav * u * u, c[2] + vz * u)
    pose = A.flail({'pos': p, 'pivot': (0, 2.6, 0), 'yaw': yaw0, 'pitch': spin_p * u, 'roll': spin_r * u,
                    'face': face}, g + i * 0.3, speed=2.6)
    return st, pose


def _kids(g, launches):
    out = []
    poses = []
    for i in range(3):
        st, pose = _kid_pose(i, g, launches[i])
        if pose['pos'][1] < -3:
            continue
        out += A.avatar_items(st, pose)
        poses.append((st, pose))
    return out, poses


CAMB = cam_of((59.0, 3.0, 9.6), (38.4, 4.6, 3.6), 44.0)
_fb = np.subtract(CAMB['target'], CAMB['pos']) * (1, 0, 1)
CAMB_F = tuple(_fb / np.linalg.norm(_fb))
CAMB_R = (-CAMB_F[2], 0.0, CAMB_F[0])


def _launches():
    return [CUE['s01_bonk1'], CUE['s01_bonk2'], CUE['s01_bonk3']]


def _b3_cam(g):
    tj = CUE['s01_jumped']
    # A: on the guy (arrow), B: wider, guy foreground left third, fight right/behind; quick whip-pan on "jumped"
    camA = cam_of((57.4, 2.6, 11.6), (40.1, 3.4, 7.0), 42.0)
    camB = CAMB
    k = smooth((g - tj + 0.04) / 0.26)
    drift = (g - CUE['s01_b3']) * 0.25
    pos = lerp(camA['pos'], camB['pos'], k)
    pos = add(pos, (-drift, 0, 0))
    tgt = lerp(camA['target'], camB['target'], k)
    fov = lerp(42.0, 44.0, k)
    cam = cam_of(pos, tgt, fov, roll=2.0 * bump(g - tj + 0.04, 0.3))
    for b in _launches():
        cam = shake(cam, g - b, amp=0.06, dur=0.18)
    return cam


def _s01_b3(g):
    hits = _b3_hits()
    pose, ph = _guy(g, hits)
    cam = _b3_cam(g)
    P.set_camera(cam)
    lift, sq = _chest_hop(g, hits)
    items = list(T.town_items()) + ST.storm_items(g, cam)
    items += A.avatar_items(GUY, pose)
    items += PT.prop('chest_gold', pos=add(C_POS, (0, lift, 0)), rot=(G_YAW, 0, 0), scale=(1.15, 1.15 * sq, 1.15),
                     glow=1.0, t=g)
    tip = PT.swing_tip(GUY, PT.swing_pose({'pos': G_POS, 'yaw': G_YAW}, 0.5))
    items += _sparks(g, hits, tip)
    items += _bg_chests(g, skip=(1, 3))
    fc = add(FIGHT, (0, 0.0, 0))
    if g >= CUE['s01_jumped'] - 0.06:                  # off screen in setup A anyway; avoids edge clutter
        items += _fight_cloud(g, fc, 1.05)
        ki, kposes = _kids(g, _launches())
        items += ki
    ov = []
    hc = project(cam, A.head_center(GUY, pose))
    if g < CUE['s01_jumped'] + 0.1:
        a = clamp((CUE['s01_jumped'] + 0.1 - g) / 0.1)
        ov.append({'kind': 'arrow', 'xy': (hc[0] + 95, hc[1] + 40), 't': g - CUE['s01_b3'], 'angle': 160,
                   'size': 200, 'alpha': a})
    for j, b in enumerate(_launches()):
        if 0 <= g - b < 0.6:
            st, kp = _kid_pose(j, b, b)
            q = project(cam, A.head_center(st, kp))
            ov.append({'kind': 'fx', 'name': 'stars', 'xy': (q[0], q[1] - 95), 't': g - b, 'size': 150})
            ov.append({'kind': 'fx', 'name': 'pop', 'xy': (q[0], q[1]), 't': g - b, 'size': 140})
    fr = {'cam': cam, 'items': items, **look('storm', center=G_POS, radius=26), 'overlay': ov}
    return dbg(fr, face=face_px(cam, GUY, pose), fight=[round(v) for v in project(cam, add(fc, (0, 2, 0)))[:2]],
               n=len(items))


# ------------------------------------------------------------------ S01 b4: medium close-up, the empty chest
def _lid(u):
    """lid open amount after the clink3 impact (u = s since): snaps open with an overshoot bounce."""
    if u < 0:
        return 0.0
    if u < 0.09:
        return ease_out(u / 0.09)
    return 1.0 - 0.10 * math.exp(-(u - 0.09) * 9) * abs(math.sin((u - 0.09) * 18))


def _s01_b4(g):
    t4, c3 = CUE['s01_b4'], CUE['s01_clink3']
    hits = _b3_hits()
    turn = smooth((g - (CUE['sfx_s01_puff'] + 0.95)) / 0.22)
    blink = bump(g - (CUE['sfx_s01_puff'] + 0.45), 0.2)
    pose, ph = _guy(g, hits, extra={'head_yaw': -26 * turn + 6 * spring(g - (CUE['sfx_s01_puff'] + 0.95) - 0.22, 3, 6),
                                    'look': (-0.5 * turn, -0.25)})
    pose['blink'] = max(blink, 0.0)
    k = smooth((g - t4) / (CUT['S01'][1] - t4))
    pos = lerp((53.4, 4.6, 11.9), (52.6, 4.55, 11.7), k)
    tgt = lerp((40.0, 3.75, 8.1), (40.0, 3.8, 8.1), k)
    fov = 40.0 * (1 - 0.06 * punch(g - c3, settle=0.3) * (1 - smooth((g - c3 - 0.25) / 0.3)))
    cam = shake(cam_of(pos, tgt, fov), g - c3, amp=0.07, dur=0.2)
    P.set_camera(cam)
    lift, sq = _chest_hop(g, [h for h in hits if h < c3])
    lid = _lid(g - c3)
    items = list(T.town_items()) + ST.storm_items(g, cam)
    items += A.avatar_items(GUY, pose)
    items += PT.prop('chest_gold', pos=add(C_POS, (0, lift, 0)), rot=(G_YAW, 0, 0), scale=(1.15, 1.15 * sq, 1.15),
                     glow=0.0 if g >= c3 else 1.0, open=lid, empty=g >= c3, t=g)
    tip = PT.swing_tip(GUY, PT.swing_pose({'pos': G_POS, 'yaw': G_YAW}, 0.5))
    items += _sparks(g, [h for h in hits if h < c3], tip)
    if g >= c3:                                       # the empty-chest hit: a few dull sparks only
        items += P.burst(tip, g - c3, n=10, color=(230, 210, 170), speed=3.0, gravity=6.0)
    tp = CUE['sfx_s01_puff']
    if g >= tp:
        items += P.puff(add(C_POS, (0, 1.6, 0)), 0.9, (g - tp) * 0.8, color=(205, 198, 214))
    items += _bg_chests(g, skip=(1, 3))
    # a teammate sails across the background, right to left, tumbling
    u = g - (t4 + 0.25)
    if 0 <= u < 1.6:
        p = (34.9 + 0.0 * u, 3.0 + 6.5 * u - 4.2 * u * u, -2.0 + 11.0 * u)
        kp = A.flail({'pos': p, 'pivot': (0, 2.6, 0), 'yaw': 30, 'pitch': 420 * u, 'roll': 160 * u, 'face': 'scream'},
                     g, speed=2.6)
        items += A.avatar_items('stu5', kp)
    fr = {'cam': cam, 'items': items, **look('storm', center=G_POS, radius=22), 'overlay': []}
    return dbg(fr, face=face_px(cam, GUY, pose), chest=[round(v) for v in project(cam, add(C_POS, (0, 1.5, 0)))[:2]],
               n=len(items), phase=round(ph, 2))


def s01(t, g):
    if g < CUE['s01_b2']:
        return _s01_b1(g)
    if g < CUE['s01_b3']:
        return _s01_b2(g)
    if g < CUE['s01_b4']:
        return _s01_b3(g)
    return _s01_b4(g)


# ================================================================== S02 the miners
MILO = 'milo'
SQUAD = world.SQUAD                                 # carry1, stu6, stu10
FOUR = ('stu6', 'milo', 'carry1', 'stu10')          # left -> right on screen
STREET_Z = 7.2
WALK_V = 1.25                                       # trudge speed (units/s) toward -X


def basis(view_yaw):
    """camera forward / screen-right unit vectors (xz) for a camera whose view direction has yaw view_yaw."""
    f = fwd_of(view_yaw)
    r = (-f[2], 0.0, f[0])
    return f, r


# Camera views for S02: looking WEST along the street (sunny town, blue sky; the storm is behind the camera), turned
# 10 deg toward the -Z hero row.  The miners walk east (+X), toward the camera.
VIEW = -100.0
# formation as (lateral along camera right, depth along camera forward): an echelon square to the camera so all four
# read at the same size; shallow V (Milo slightly nearer).
FORM = {'stu6': (-3.05, 0.5), 'milo': (-1.0, -0.6), 'carry1': (1.0, -0.2), 'stu10': (3.05, 0.6)}


def _slow_blink(g):
    """Milo's heavy, slow blinks (eyelids sag for ~0.45 s every ~2.3 s)."""
    u = (g + 0.4) % 2.3
    if u < 0.45:
        return math.sin(math.pi * u / 0.45) ** 0.7
    return 0.0


def _miner_items(st, pose, lamp=0.65):
    return A.avatar_items(st, pose) + PT.prop('helmet', m=PT.helmet_m(st, pose), lamp=lamp)


def _form_pos(st, center, view=VIEW):
    f, r = basis(view)
    lat, dep = FORM[st]
    return (center[0] + r[0] * lat + f[0] * dep, 0.0, center[2] + r[2] * lat + f[2] * dep)


def _walker(st, g, pos, yaw=90.0, i=0):
    pose = {'pos': pos, 'yaw': yaw, 'face': 'bored' if st == MILO else 'deadpan', 'head_pitch': 5.0,
            'blink': _slow_blink(g) if st == MILO else blink_at(g, 2.7, i * 0.83)}
    pose = A.walk(pose, g, speed=0.9, amp=0.75)                 # all four in step
    return PT.carry_pose(pose, side='r')


def _street_center(g):
    return (-14.0 + WALK_V * (g - CUT['S02'][0]), 0.0, STREET_Z)


def _day_items(g, cam):
    return list(T.town_items()) + ST.storm_items(g, cam) + list(world.town_sky(mansion=False, layers=(1, 2)))


def _s02_b1(g):
    tq = CUE['s02_squad']
    c = _street_center(g)
    f, r = basis(VIEW)
    if g < tq:
        # medium close on Milo walking toward camera; camera trucks back with him
        mp = c
        milo = _walker(MILO, g, mp)
        k = smooth((g - CUT['S02'][0]) / (tq - CUT['S02'][0]))
        dist = lerp(12.6, 11.6, k)
        tgt = (mp[0] + r[0] * 0.3, 4.6, mp[2] + r[2] * 0.3)
        cam = cam_of((tgt[0] - f[0] * dist, 4.2, tgt[2] - f[2] * dist), tgt, 40.0)
        P.set_camera(cam)
        items = _day_items(g, cam) + _miner_items(MILO, milo)
        fr = {'cam': cam, 'items': items, **look('day', center=mp, radius=22), 'overlay': []}
        return dbg(fr, face=face_px(cam, MILO, milo), n=len(items))
    # "squad": snap pull-back to reveal the three in identical helmets beside him
    u = g - tq
    pull = ease_out(u / 0.3) + 0.03 * spring(u - 0.3, 2.5, 6)
    cc = add(c, scl(r, -1.0))                         # formation centre (Milo sits at lateral -1.15)
    cc = add(cc, scl(f, 0.6))
    dist = lerp(12.0, 23.5, pull) + 0.25 * u
    tgt = (cc[0], lerp(4.6, 4.0, pull), cc[2])
    cam = cam_of((tgt[0] - f[0] * dist, lerp(4.2, 3.6, pull), tgt[2] - f[2] * dist), tgt, 40.0)
    P.set_camera(cam)
    items = _day_items(g, cam)
    faces = {}
    for i, st in enumerate(FOUR):
        pose = _walker(st, g, _form_pos(st, cc), i=i)
        items += _miner_items(st, pose)
        faces[st] = face_px(cam, st, pose)
    fr = {'cam': cam, 'items': items, **look('day', center=cc, radius=24), 'overlay': []}
    return dbg(fr, faces=faces, n=len(items))


RIVAL = 'stu3'


def _s02_b2(g):
    """wider frontal 3/4 (same westward look as b1, sunny town behind): the four keep trudging toward camera past
    the rival kid at the screen-left kerb (fists up, yelling at them); nobody looks; he droops."""
    t2 = CUE['s02_b2']
    u = g - t2
    f, r = basis(VIEW)
    c = _street_center(g)
    c0 = _street_center(t2)
    cc = add(add(c, scl(r, -1.0)), scl(f, 0.6))                    # formation centre, as in the reveal
    rv_pos = add(add(c0, scl(f, -B2_RIVAL[0])), scl(r, B2_RIVAL[1]))
    droop = smooth((u - 0.8) / 0.25)
    k = smooth(u / (CUE['s02_b3'] - t2))
    tgt0 = add(add(c0, scl(f, -1.6)), scl(r, B2_SHIFT))
    tgt = (tgt0[0] + 0.45 * WALK_V * u * 1.0, 3.7, tgt0[2])
    dist = lerp(B2_DIST, B2_DIST - 0.8, k)
    cam = cam_of((tgt[0] - f[0] * dist, 3.3, tgt[2] - f[2] * dist), tgt, B2_FOV)
    P.set_camera(cam)
    items = _day_items(g, cam)
    faces = {}
    for i, st in enumerate(FOUR):
        pose = _walker(st, g, _form_pos(st, cc), i=i)
        items += _miner_items(st, pose)
        faces[st] = face_px(cam, st, pose)
    at, ac = yaw_to(rv_pos, cc), yaw_to(rv_pos, cam['pos'])
    ry = lerp(at, ac, lerp(0.55, 0.4, smooth(u / 1.1)))              # 3/4 to camera, yelling at them as they pass
    rp = {'pos': rv_pos, 'yaw': ry, 'face': 'yell' if droop < 0.5 else 'bored',
          'mouth': (0.45 + 0.5 * abs(math.sin(g * 13))) if droop < 0.5 else 0.15,
          'arm_l': lerp((150 + 18 * math.sin(g * 15 + 1.5), 25), (4, 6), droop),
          'arm_r': lerp((95 + 12 * math.sin(g * 15), 30), (4, 6), droop),
          'leg_l': (12 * (1 - droop), 6), 'leg_r': (-8 * (1 - droop), 6),
          'bend': lerp(-4.0, 20.0, droop), 'head_pitch': lerp(-6.0, 24.0, droop),
          'blink': 0.6 * droop, 'head_yaw': 0.0,
          'lift': 0.15 * abs(math.sin(g * 8)) * (1 - droop)}
    items += A.avatar_items(RIVAL, rp)
    fr = {'cam': cam, 'items': items, **look('day', center=cc, radius=24), 'overlay': []}
    return dbg(fr, faces=faces, rival=face_px(cam, RIVAL, rp), n=len(items))


B2_RIVAL = (-1.0, -5.5)        # (toward camera, along screen-right) from the street centre at the cut
B2_DIST = 23.0
B2_FOV = 40.0
B2_SHIFT = -1.6


def _b3_phase(g):
    """synchronised swing: picks already raised at the cut (slow creep to the top), fast down-swing to the impact
    on s02_clink, small rebound and second tap on sfx_s02_clink2, then hold the hit pose."""
    c1, c2 = CUE['s02_clink'], CUE['sfx_s02_clink2']
    t3 = CUE['s02_b3']
    if g < c1 - 0.12:
        k = (g - t3) / (c1 - 0.12 - t3)
        return lerp(0.34, 0.4, ease_out(k))
    if g < c1:
        return 0.4 + 0.1 * ((g - (c1 - 0.12)) / 0.12) ** 1.6
    if g < c2:
        return 0.5 + 0.06 * math.sin(math.pi * (g - c1) / (c2 - c1))
    return 0.5 + 0.02 * bump(g - c2, 0.12)


B3_SPACE = 1.95                                   # side by side: 9:16 at ~27 units is only ~11 wide
B3_DIST = 27.5
B3_TY = 4.1
B3_LAT = 0.3
B3_TWO = False                                    # one-handed chop off the right shoulder keeps faces clear
B3_ORDER = ('stu6', 'milo', 'carry1', 'stu10')


def _s02_b3(g):
    c1, c2 = CUE['s02_clink'], CUE['sfx_s02_clink2']
    ph = _b3_phase(g)
    cc = (-6.0, 0.0, STREET_Z)
    yaw = 90.0                                         # straight at the camera (camera east of them, looking west)
    k = smooth((g - CUE['s02_b3']) / (CUT['S02'][1] - CUE['s02_b3']))
    dist = B3_DIST - 0.8 * k
    tgt = (cc[0], B3_TY, cc[2] - B3_LAT)
    cam = cam_of((cc[0] + dist, 1.6, cc[2] - B3_LAT), tgt, 40.0)
    hit = max(bump(g - c1, 0.3), 0.8 * bump(g - c2, 0.28))
    hold = 1.0 if g >= c1 else 0.0
    cam = shake(cam, g - c1, amp=0.10, dur=0.2)
    cam = shake(cam, g - c2, amp=0.07, dur=0.18, seed=1.0)
    P.set_camera(cam)
    items = _day_items(g, cam)
    faces = {}
    for i, st in enumerate(B3_ORDER):
        lat = (i - 1.5) * B3_SPACE
        dep = 0.35 * abs(i - 1.5) ** 2 * 0.5              # very shallow arc: outer two slightly further back
        pos = (cc[0] - dep, 0.0, cc[2] - lat)              # camera right = -Z when looking west
        base = {'pos': pos, 'yaw': yaw, 'face': 'bored' if st == MILO else 'deadpan', 'head_pitch': 6,
                'blink': 0.0 if g < c1 + 0.5 else bump(g - (c1 + 0.55 + 0.07 * i), 0.18),
                'arm_l': (30.0, 4.0)}
        pose = PT.swing_pose(base, ph, two_hands=B3_TWO)
        items += _miner_items(st, pose, lamp=0.65 + 0.35 * max(hit, 0.4 * hold))
        tp = PT.swing_tip(st, PT.swing_pose(base, 0.5, two_hands=B3_TWO))
        chest = add((tp[0], 0.0, tp[2]), scl(fwd_of(yaw), 0.25))
        hop = 0.0
        for c in (c1, c2):
            if 0 <= g - c < 0.3:
                hop = max(hop, 0.16 * bump(g - c - 0.02, 0.22))
        items += PT.prop('chest_gold', pos=add(chest, (0, hop, 0)), rot=(yaw + 180.0, 0, 0), glow=1.0, t=g + i * 0.3)
        for c in (c1, c2):
            if 0 <= g - c < 0.9:
                items += P.burst(tp, g - c, n=14, color=(255, 220, 110), speed=4.5, gravity=6.0)
                if g - c < 0.1:
                    items.append(P.glow(tp, 1.4 * (1 - (g - c) / 0.1) + 0.3, (255, 240, 180), 1.0))
        fl = max(hit, 0.35 * hold)
        if fl > 0.05:
            hcp = A.head_center(st, pose)
            items.append(P.glow(add(add(hcp, scl(fwd_of(yaw), 0.75)), (0, 0.55, 0)), 1.3 * fl, (255, 246, 200),
                                0.85 * fl))
        faces[st] = face_px(cam, st, pose)
    fr = {'cam': cam, 'items': items, **look('day', center=cc, radius=22), 'overlay': []}
    return dbg(fr, faces=faces, n=len(items), phase=round(ph, 3))


def s02(t, g):
    if g < CUE['s02_b2']:
        return _s02_b1(g)
    if g < CUE['s02_b3']:
        return _s02_b2(g)
    return _s02_b3(g)


SHOTS = {'S01': s01, 'S02': s02}
