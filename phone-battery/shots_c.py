"""shots_c.py - ACT C "the discovery" (S09-S11).  Owner: ANIMATOR C.  Pure functions of (t, g); all sync from
timing.CUE / CUT (never a typed time).

S09  A  (s09_b1 .. s09_b3) one locked wide over the town, three states of the same frame:
        evening (sun 8 red, dusk) -> on s09_black hard switch to NIGHT ('off' look, night windows, battery asleep,
        citizens as dark silhouettes with blinking `eyes`, a timelapse clock whirling +8 h) -> on s09_boom hard
        switch to crisp golden MORNING (2-frame white flash, battery pops 0 -> 100 charging, citizens stretch).
     B  (s09_b3) THE CORD: elevated cord camera, slow deadpan zoom-out cord_reveal_a -> b (cable already in
        frame), on s09_cord the plug pushes home (0.2 s, ends ON the cue) + camera bump, then a dead-still hold.
S10  A  (s10_b1) cord_near: a citizen strolls past the colossal plug, whistling (notes), never looks up.
     B  (s10_b2) Milo's yard birthday: hat, horn, cake (lit) on the picnic table, 3 guests; on s10_twelve the
        sun drops 100 -> 12 red, the light goes dusk, the horn droops, guests' faces fall, Milo deadpan to lens.
     C  (s10_b3) Milo at the brass telescope aimed at the red 12 sun; leans in on s10_scope (focus click),
        then a push along the tube toward the sky.
S11  telescope view (scope overlay, fov 12, glyphs world-fixed in the sky, camera pans between them):
        b1 slide up past the huge battery edge through thin clouds -> lands on the clock '5:12' ON s11_clock
        (focus punch) -> whip ON s11_wifi to the Wi-Fi fan (arcs light one by one) -> whip ON s11_bars to the
        signal bars (a bar per s11_bar1..4 cue) -> last 0.6 s: reverse angle, Milo's huge shocked eye.
"""
import math

from timing import CUT, CUE, FPS
from engine import project
import avatar as A
import props as P
import props2 as P2
import cast
import world
import set_town as T
import set_phone as SP

F = 1.0 / FPS
DBG = {}            # debug side channel (measurements for the test scripts; never read by the renderer)


# ------------------------------------------------------------------ helpers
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


def overshoot(x):
    """0 -> 1 with overshoot and settle (snappy pose change)."""
    x = clamp(x)
    if x >= 1:
        return 1.0
    return 1 - math.exp(-5 * x) * math.cos(7.5 * x)


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def bump(cam, t, amp=0.25, dur=0.3, freq=14.0, seed=0.0):
    """Short decaying camera shake (t = seconds since the hit)."""
    if t < 0 or t > dur:
        return cam
    k = (1 - t / dur) ** 2 * amp
    dx = k * math.sin(2 * math.pi * freq * t + seed)
    dy = k * math.cos(2 * math.pi * freq * 1.3 * t + 1.7 + seed)
    c = dict(cam)
    c['pos'] = add(cam['pos'], (dx, dy, 0))
    c['target'] = add(cam['target'], (dx, dy, 0))
    return c


def blink_at(t, period=3.1, phase=0.0):
    u = (t + phase) % period
    return math.sin(math.pi * u / 0.16) if u < 0.16 else 0.0


def face_px(cam, style, pose):
    """-> (x, y, face height px) of an avatar's head in this camera (lookdev recipe)."""
    a = project(cam, A.head_center(style, pose))
    b = project(cam, A.head_top(style, pose))
    return round(a[0]), round(a[1]), round(abs(a[1] - b[1]) * 2)


def sun(cam, pct, t, at=(540, 320), px=420, d=None, **kw):
    """Battery sun aimed at a pixel (or along d) and sized to `px` wide for THIS camera. -> (items, dir, box)."""
    if d is None:
        d = SP.aim_dir(cam, *at)
    size = px / max(1.0, SP.sun_px(cam, d, 1.0, pct)[2])
    box = tuple(round(v) for v in SP.sun_px(cam, d, size, pct))
    return SP.battery_sun(cam, pct, t, dir=d, size=size, **kw), d, box


def town(time_='day', layers=(0, 1, 2)):
    return list(T.town_items(time=time_)) + list(world.town_sky(mansion=False, layers=layers))


def unit(v):
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


def dir_ang(yaw, pitch):
    """World unit direction: yaw 0 = -Z (toward the sun side), + = toward +X; pitch up in degrees."""
    y, p = math.radians(yaw), math.radians(pitch)
    return (math.cos(p) * math.sin(y), math.sin(p), -math.cos(p) * math.cos(y))


def ang_of(d):
    d = unit(d)
    return math.degrees(math.atan2(d[0], -d[2])), math.degrees(math.asin(d[1]))


def measure(key, cam, items, **kw):
    DBG[key] = dict(items=len(items), **kw)


# ====================================================================== S09
# Town wide (one locked camera for evening / night / morning)
S09_CAM = {'pos': (-20.0, 12.0, 20.5), 'target': (6.0, 8.6, -4.0), 'fov': 50}
# citizens walking home along the street (x0, z, dir, style idx, speed, seed)
# (x at s09_black, z, walk dir, citizen idx, speed, phase): they stop where the dark catches them
S09_PEOPLE = [(-5.6, 3.4, 1, 0, 1.0, 0.0), (-3.0, 4.2, -1, 2, 0.9, 0.7), (1.8, 4.8, 1, 4, 0.8, 1.3),
              (-5.6, 7.4, -1, 5, 1.1, 2.1), (-0.8, 7.2, 1, 6, 0.9, 0.4)]


def _s09_people(g, phase):
    """phase 'day' | 'night' | 'morning'. -> list of (style, pose)."""
    out = []
    tw = min(g, CUE['s09_black']) - CUT['S09'][0]
    for i, (x0, z, sgn, si, v, ph) in enumerate(S09_PEOPLE):
        st = cast.CITIZENS[si]
        x = x0 + sgn * v * (tw - (CUE['s09_black'] - CUT['S09'][0]))
        yaw = 90 * sgn
        if phase == 'day':
            pz = A.walk({'pos': (x, 0.0, z), 'yaw': yaw, 'face': 'bored' if i % 2 else 'neutral',
                         'blink': blink_at(g, 2.9 + 0.3 * i, ph)}, t=g + ph, speed=1.0 * v)
        elif phase == 'night':
            # caught mid-step by the dark: stand still, turn a little toward the lens
            pz = {'pos': (x, 0.0, z), 'yaw': yaw * 0.55, 'face': 'stunned'}
        else:
            k = overshoot((g - CUE['s09_boom'] - 0.08 - 0.05 * i) / 0.3)
            pz = {'pos': (x, 0.0, z), 'yaw': yaw * 0.35, 'face': 'happy' if i % 2 else 'smile_big',
                  'arm_l': (lerp(0, 172, k), lerp(0, 14, k)), 'arm_r': (lerp(0, 172, k), lerp(0, 14, k)),
                  'lift': 0.25 * math.sin(math.pi * clamp((g - CUE['s09_boom'] - 0.05 * i) / 0.35)),
                  'head_pitch': -14 * k}
            if i in (1, 3):    # these two wave at the camera instead
                pz = A.wave(pz, t=g + ph)
        out.append((st, pz))
    return out


def _s09_town(t, g):
    gb, gm = CUE['s09_black'], CUE['s09_boom']
    cam = dict(S09_CAM)
    # slow push over the whole setup
    k = (g - CUT['S09'][0]) / (CUE['s09_b3'] - CUT['S09'][0])
    cam['pos'] = lerp(S09_CAM['pos'], add(S09_CAM['pos'], (2.0, -0.6, -1.6)), smooth(k))
    if g >= gm:
        cam = bump(cam, g - gm, amp=0.22, dur=0.3)
    phase = 'day' if g < gb else 'night' if g < gm else 'morning'
    people = _s09_people(g, phase)
    items = town('night' if phase == 'night' else 'day', layers=(1, 2))
    for st, pz in people:
        items += A.avatar_items(st, pz)
    ov = []
    if phase == 'day':
        s_it, d, box = sun(cam, 8, g, at=(540, 290), px=420)
        look = SP.phone_look(8, g, 'dusk', center=(0, 0, 6), sun_dir=d)
    elif phase == 'night':
        s_it, d, box = sun(cam, 0, g, at=(320, 290), px=360, state='asleep')
        look = SP.phone_look(0, g, 'off', center=(0, 0, 6), sun_dir=d)
        pairs = []
        for i, (st, pz) in enumerate(people):
            x, y, h = face_px(cam, st, pz)
            pairs.append((x, y, max(26, round(h * 0.5)), 90 + i))
        tn = g - gb
        ov.append({'kind': 'eyes', 't': tn, 'pairs': pairs})
        ov.append({'kind': 'timelapse', 'xy': (735, 300), 't': tn, 'hours': 8,
                   'k': smooth((g - gb - 0.15) / (gm - gb - 0.4))})
    else:
        s_it, d, box = sun(cam, 100, g, at=(540, 290), px=430, state='charging', prev=0, since=g - gm)
        look = SP.phone_look(100, g, 'charge', center=(0, 0, 6), sun_dir=d)
        ov.append({'kind': 'fx', 'name': 'flash', 'xy': (540, 960), 't': (g - gm) * 1.6, 'color': 'white'})
    items += s_it
    measure('S09A', cam, items, faces=[face_px(cam, st, pz) for st, pz in people], sun=box, phase=phase)
    return {'cam': cam, 'items': items, **look, 'overlay': ov}


def _s09_cord(t, g):
    ca, cb = SP.CORD['cams']['cord_reveal_a'], SP.CORD['cams']['cord_reveal_b']
    g0, gc = CUE['s09_b3'], CUE['s09_cord']
    k = lerp(0.58, 1.0, smooth((g - CUT['S09'][0] - (g0 - CUT['S09'][0])) / (gc - 0.25 - g0)))
    cam = {'pos': cb['pos'], 'target': lerp(ca['target'], cb['target'], k), 'fov': lerp(ca['fov'], cb['fov'], k)}
    cam = bump(cam, g - gc, amp=0.55, dur=0.35, freq=11.0)
    # plug: lifted, then pushes home over 0.2 s ending ON the cue (ease-in = accelerating into the clunk)
    pk = ease_in((g - (gc - 0.2)) / 0.2)
    d = SP.CORD['sun_dir']
    items = list(T.town_items()) + list(world.town_sky(mansion=False, layers=(1, 2))) + SP.cord_items(g, plugged=pk)
    size = 375 / max(1.0, SP.sun_px(cb, d, 1.0, 100)[2])
    items += SP.battery_sun(cam, 100, g, dir=d, size=size, state='charging')
    box = tuple(round(v) for v in SP.sun_px(cam, d, size, 100))
    measure('S09B', cam, items, sun=box, k=round(k, 3), plug=round(pk, 3))
    ov = []
    if g >= gc:          # the CLUNK: ground shock ring + dust puffs at the plug's foot, on the cue
        px, py = project(cam, (SP.CORD['plug'][0], SP.CORD['hill'][1], SP.CORD['plug'][2]))[:2]
        ov = [{'kind': 'fx', 'name': 'shock', 'xy': (round(px), round(py)), 't': g - gc, 'size': 260, 'flat': 0.35},
              {'kind': 'fx', 'name': 'dust', 'xy': (round(px), round(py)), 't': g - gc, 'size': 220}]
    return {'cam': cam, 'items': items, **SP.phone_look(100, g, 'charge', center=(0, 0, 0), radius=60, sun_dir=d),
            'overlay': ov}


def s09(t, g):
    if g < CUE['s09_b3']:
        return _s09_town(t, g)
    return _s09_cord(t, g)


# ====================================================================== S10
def _s10_near(t, g):
    cam = dict(SP.CORD['cams']['cord_near'])
    g0 = CUT['S10'][0]
    cam['pos'] = add(cam['pos'], (-1.2 * (g - g0), 0, 0))       # tiny lateral drift
    nx, ny, nz = SP.CORD['near']
    yaw = SP.CORD['near_yaw'] + 70
    hd = (math.sin(math.radians(yaw)), 0, math.cos(math.radians(yaw)))
    tw = g - g0
    pos = (nx + hd[0] * 1.0 + hd[0] * 1.5 * tw, ny, nz + hd[2] * 1.0 + hd[2] * 1.5 * tw)
    st = 'cit3'
    pz = A.walk({'pos': pos, 'yaw': yaw, 'face': 'sing', 'head_yaw': 30, 'mouth': 0.5, 'scale': 1.0,
                 'blink': blink_at(g, 2.6)}, t=tw, speed=1.6)
    items = list(T.town_items()) + list(world.town_sky(mansion=False, layers=(1, 2))) + SP.cord_items(g, plugged=1.0)
    items += A.avatar_items(st, pz)
    s_it, d, box = sun(cam, 100, g, at=SP.CORD['sun_px']['cord_near'], px=400, state='charging')
    items += s_it
    x, y, h = face_px(cam, st, pz)
    measure('S10A', cam, items, face=(x, y, h), sun=box)
    ov = [{'kind': 'fx', 'name': 'notes', 'xy': (x + 40, y - 60), 't': tw, 'size': 60, 'n': 5, 'spread': 160,
           'rise': 260, 'seed': 3}]
    return {'cam': cam, 'items': items, **SP.phone_look(100, g, 'charge', center=pos, radius=60, sun_dir=d),
            'overlay': ov}


YARD = T.TOWN['milo_yard']
# the family BACKYARD (Grandma's lot: open park sky beyond the back fence, no trees in the way)
S10_TABLE = (-20.4, 0.0, -33.6)
S10_CAM = {'pos': (-20.1, 4.6, -22.7), 'target': (-20.4, 7.2, -40.0), 'fov': 50}


def _s10_party(t, g):
    gt = CUE['s10_twelve']
    cam = dict(S10_CAM)
    k = (g - CUE['s10_b2']) / (CUE['s10_b3'] - CUE['s10_b2'])
    cam['pos'] = lerp(S10_CAM['pos'], add(S10_CAM['pos'], (0, 0, -1.6)), smooth(k))
    if g >= gt:      # small punch-in on the drop
        cam['fov'] = S10_CAM['fov'] * (1 - 0.045 * overshoot((g - gt) / 0.25))
    after = g >= gt
    dk = smooth((g - gt) / 0.3)
    tx, _, tz = S10_TABLE
    items = town(layers=(1, 2)) + P2.prop2('picnic_table', pos=S10_TABLE) + P2.prop2('cake', pos=(tx, P2.TABLE_TOP_Y, tz), lit=True)
    milo = {'pos': (tx, 0.0, tz - 2.3), 'yaw': 0, 'face': 'deadpan', 'look': (0, 0),
            'blink': blink_at(g, 3.3, 0.4), 'arm_l': (8, 6), 'arm_r': (8, 6)}
    items += A.avatar_items('milo', milo)
    items += P.prop('party_hat', m=P.on_head('milo', milo), tilt=-8)
    blow = 1.0 - 0.75 * dk if after else 0.75 + 0.25 * math.sin(2 * math.pi * 1.5 * (g - CUE['s10_b2']))
    items += P.prop('party_horn', m=P.at_mouth('milo', milo), blow=blow, scale=1.3)
    guests = [('cit1', (tx - 2.35, 0.0, tz - 1.0), 20, 0.3), ('cit5', (tx + 2.35, 0.0, tz - 0.9), -20, 1.1),
              ('grandma', (tx - 2.6, 0.0, tz + 2.4), 150, 2.0)]
    faces = {}
    for i, (st, pos, yaw, ph) in enumerate(guests):
        if not after:
            pz = {'pos': pos, 'yaw': yaw, 'face': 'smile_big', 'blink': blink_at(g, 2.7, ph)}
            if i < 2:      # 'yay': the OUTER arm up, pumping (never across Milo), little bounce
                side = 'l' if i == 0 else 'r'
                pump = 0.5 + 0.5 * math.sin(2 * math.pi * 2.0 * (g + ph))
                pz['arm_' + side] = (150 + 20 * pump, 22)
                pz['lift'] = 0.12 * pump
        else:
            kk = overshoot((g - gt - 0.08 * i) / 0.3)
            pz = {'pos': pos, 'yaw': yaw, 'face': 'stunned' if kk > 0.3 else 'smile_big', 'head_pitch': -18 * kk,
                  'arm_l': (lerp(40, 4, kk), 6), 'arm_r': (lerp(40, 4, kk), 6)}
        if st == 'grandma':
            continue          # (reserved: grandma would sit with her back to the lens; dropped for clarity)
        items += A.avatar_items(st, pz)
        faces[st] = face_px(cam, st, pz)
        items += P.prop('party_hat', m=P.on_head(st, pz), tilt=6 if i else -6, color=(80, 190, 255) if i else (255, 200, 40))
    pct = 12 if after else 100
    s_it, d, box = sun(S10_CAM, pct, g, at=(540, 320), px=420, prev=100 if after else None,
                       since=(g - gt) if after else None)
    items += s_it
    day = SP.phone_look(100, g, center=S10_TABLE, sun_dir=d)
    dusk = SP.phone_look(12, g, 'dusk', center=S10_TABLE, sun_dir=d)
    look = SP.look_mix(day, dusk, dk) if after else day
    faces['milo'] = face_px(cam, 'milo', milo)
    measure('S10B', cam, items, faces=faces, sun=box)
    return {'cam': cam, 'items': items, **look}


S10_TEL = (-20.0, 0.0, -37.4)         # brass telescope at the back of the backyard, aimed straight at the sun
TEL_YAW = 180.0                       # tube looks toward -Z (over the back fence, open park sky)
S10_TEL_PITCH = 26.0
TUBE = dir_ang(0.0, S10_TEL_PITCH)    # = the battery sun's direction: parallel lines -> the tube points AT it on screen
TEL_FWD = (math.sin(math.radians(TEL_YAW)), 0.0, math.cos(math.radians(TEL_YAW)))
TEL_SIDE = (TEL_FWD[2], 0.0, -TEL_FWD[0])
# over-the-shoulder: behind Milo's left shoulder, a little above his head, the tube rising to the sun
_SC_POS = add(S10_TEL, tuple(-12.5 * f - 2.0 * s_ for f, s_ in zip(TEL_FWD, TEL_SIDE)))
_SC_DIR = dir_ang(-6.0, 4.0)
S10_SCOPE_CAM = {'pos': add(_SC_POS, (0, 6.4, 0)), 'target': add(add(_SC_POS, (0, 6.4, 0)), tuple(20 * c for c in _SC_DIR)),
                 'fov': 60}
EYE = P2.telescope_eye(pos=S10_TEL, rot=(TEL_YAW, 0, 0), pitch=S10_TEL_PITCH)


def _s10_scope_set(g, lean, face=None):
    tp = S10_TEL
    tel = P2.prop2('telescope', pos=tp, rot=(TEL_YAW, 0, 0), pitch=S10_TEL_PITCH)
    # Milo stands behind the eyepiece, facing along the tube
    back = lerp(3.3, 2.7, clamp(lean))
    stand = {'pos': (tp[0] - TEL_FWD[0] * back, 0.0, tp[2] - TEL_FWD[2] * back), 'yaw': TEL_YAW, 'bend': 26 * lean,
             'head_pitch': lerp(-34, -28, lean), 'arm_r': (lerp(60, 95, lean), lerp(-10, 6, lean)),
             'arm_l': (lerp(8, 80, lean), -14), 'face': face or ('squint' if lean > 0.5 else 'determined'),
             'blink': blink_at(g, 2.8, 0.9) if lean < 0.5 else 0.0}
    return tel, stand


def _s10_scope(t, g):
    gs = CUE['s10_scope']
    lean = overshoot((g - (gs - 0.1)) / 0.28)
    tel, mp = _s10_scope_set(g, lean)
    cam0 = dict(S10_SCOPE_CAM)
    cam0['pos'] = add(cam0['pos'], (0.0, 0.0, -0.35 * (g - CUE['s10_b3'])))
    # after the click: push along the tube toward the sky; ends looking up the tube with the sun on the scope centre
    pk = smooth((g - gs - 0.3) / (CUT['S10'][1] - gs - 0.3))
    pe = ease_in(pk)
    end_pos = add(EYE, (TEL_FWD[2] * 1.3, 1.9, -TEL_FWD[0] * 1.3))
    sy, sp_ = ang_of(TUBE)
    end_tgt = add(end_pos, tuple(80 * c for c in dir_ang(sy, sp_ + 1.9)))
    cam = {'pos': lerp(cam0['pos'], end_pos, pe), 'target': lerp(cam0['target'], end_tgt, smooth(pk)),
           'fov': lerp(60, 20, pe)}
    if g >= gs:
        cam = bump(cam, g - gs, amp=0.06, dur=0.15, freq=18)
    items = town(layers=(1, 2)) + tel + A.avatar_items('milo', mp)
    size = 400 / max(1.0, SP.sun_px(cam0, TUBE, 1.0, 12)[2])
    items += SP.battery_sun(cam, 12, g, dir=TUBE, size=size)
    box = tuple(round(v) for v in SP.sun_px(cam, TUBE, size, 12))
    measure('S10C', cam, items, face=face_px(cam, 'milo', mp), sun=box, pk=round(pk, 3))
    return {'cam': cam, 'items': items, **SP.phone_look(12, g, 'dusk', center=S10_TEL, sun_dir=TUBE)}


def s10(t, g):
    if g < CUE['s10_b2']:
        return _s10_near(t, g)
    if g < CUE['s10_b3']:
        return _s10_party(t, g)
    return _s10_scope(t, g)


# ====================================================================== S11
SCOPE_XY = (540, 1140)
S11_POS = add(EYE, (TEL_FWD[2] * 1.3, 1.9, -TEL_FWD[0] * 1.3))
SUN_YP = ang_of(TUBE)                            # the battery sun (yaw, pitch) = along the telescope


def _rel(dy, dp):
    return (SUN_YP[0] + dy, SUN_YP[1] + dp)


START_YP = _rel(-3.2, 1.6)                       # first look: the battery's top-left corner (red sliver)
VEIL_YP = _rel(-0.5, 5.8)
CLOCK_YP = _rel(1.5, 9.5)
WIFI_YP = _rel(13.0, 12.5)
SIG_YP = _rel(-10.0, 15.5)
OFF_Y = 1.125                                    # the scope centre sits 180 px below frame centre (fov 12)
GSIZE = 0.3
FOV_MIN = 11.0                                   # keep glyphs < 380 px (set_phone texture tier; bigger = slow)


def _scope_cam(yaw, pitch, fov=12.0):
    d = dir_ang(yaw, pitch + OFF_Y * fov / 12.0)
    return {'pos': S11_POS, 'target': add(S11_POS, tuple(50 * c for c in d)), 'fov': fov}


def _path(g):
    """-> (yaw, pitch, fov) of the scope centre."""
    gc, gw, gb = CUE['s11_clock'], CUE['s11_wifi'], CUE['s11_bars']
    if g < gc:
        k = smooth((g - CUT['S11'][0]) / (gc - CUT['S11'][0]))
        y, p = lerp(START_YP, CLOCK_YP, k)
        return y, p, 12.0
    wdur = 4 * F
    if g < gw - wdur:       # focus snap: quick punch 12 -> 11 with overshoot, then hold
        return CLOCK_YP[0], CLOCK_YP[1], 12.0 - 1.0 * min(1.0, overshoot((g - gc) / 0.2))
    if g < gw:              # whip
        k = smooth((g - (gw - wdur)) / wdur)
        y, p = lerp(CLOCK_YP, WIFI_YP, k)
        return y, p, 11.0 + 1.0 * math.sin(math.pi * k)
    if g < gb - wdur:
        return WIFI_YP[0], WIFI_YP[1], 12.0 - 0.8 * smooth((g - gw) / 0.8)
    if g < gb:
        k = smooth((g - (gb - wdur)) / wdur)
        y, p = lerp(WIFI_YP, SIG_YP, k)
        return y, p, 11.4 + 0.6 * math.sin(math.pi * k)
    passed = [CUE[f's11_bar{i}'] for i in range(1, 5) if g >= CUE[f's11_bar{i}']]
    fov = 12.0 - 0.2 * len(passed) - 0.25 * math.exp(-(g - passed[-1]) * 18)
    return SIG_YP[0], SIG_YP[1], max(FOV_MIN, fov)


EYE_CUT = CUT['S11'][1] - 0.6


def _s11_eye(t, g):
    tel, mp = _s10_scope_set(g, 1.0, face='shocked')
    te = g - EYE_CUT
    # he has jerked back from the eyepiece: upright-ish, eyes huge, staring at the lens
    mp = dict(mp, bend=-4, head_pitch=-34, look=(0, 0), pos=add(mp['pos'], tuple(-1.2 * c for c in TEL_FWD)), blink=0.0, mouth=0.8,
              arm_l=(30, 10), arm_r=(60, -4))
    hc = A.head_center('milo', mp)
    bk = tuple(-c for c in TEL_FWD)
    side = (TEL_FWD[2], 0.0, -TEL_FWD[0])
    cam = {'pos': add(hc, tuple(7.0 * f + 3.0 * s_ for f, s_ in zip(TEL_FWD, side))), 'target': add(hc, (0.0, 0.6, 0.0)), 'fov': 46}
    cam['pos'] = add(cam['pos'], (0, 5.0, 0))
    cam['fov'] = 46 * (1 - 0.1 * overshoot(te / 0.18) - 0.06 * smooth(te / 0.6))
    items = town() + tel + A.avatar_items('milo', mp)
    measure('S11E', cam, items, face=face_px(cam, 'milo', mp))
    return {'cam': cam, 'items': items, **SP.phone_look(12, g, 'dusk', center=S10_TEL)}


def s11(t, g):
    if g >= EYE_CUT:
        return _s11_eye(t, g)
    y, p, fov = _path(g)
    cam = _scope_cam(y, p, fov)
    items = []           # no cloud layers: their big puffs swallow the glyphs at fov 12 (veils only)
    ds = dir_ang(*SUN_YP)
    items += SP.battery_sun(cam, 12, g, dir=ds, size=1.0)
    dc, dw, dg = dir_ang(*CLOCK_YP), dir_ang(*WIFI_YP), dir_ang(*SIG_YP)
    items += SP.status_icon(cam, 'clock', g, dir=dc, size=GSIZE, text='5:12')
    # whole arcs / bars only (each fractional value is a new 4-6 s texture in set_phone)
    wb = sum(1 for dt in (0.14, 0.34, 0.54) if g >= CUE['s11_wifi'] + dt)
    items += SP.status_icon(cam, 'wifi', g, dir=dw, size=GSIZE, bars=wb)
    sb = sum(1 for i in range(1, 5) if g >= CUE[f's11_bar{i}'])
    items += SP.status_icon(cam, 'signal', g, dir=dg, size=GSIZE, bars=sb)
    for i, dd in enumerate((dir_ang(*VEIL_YP), dc, dw, dg)):
        items += SP.veil_items(cam, dd, g, n=4, seed=i)
    measure('S11', cam, items, yp=(round(y, 2), round(p, 2), round(fov, 2)), wb=wb, sb=sb)
    look = SP.phone_look(12, g, 'dusk', sun_dir=ds)
    return {'cam': cam, 'items': items, **look,
            'overlay': [{'kind': 'scope', 'xy': SCOPE_XY, 'r': 430, 't': g - CUT['S11'][0]}]}


SHOTS = {'S09': s09, 'S10': s10, 'S11': s11}
