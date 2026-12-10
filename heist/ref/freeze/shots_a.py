"""shots_a.py - ACT A, S01-S03: the gas station.  Sip -> brain freeze -> God (halo) -> gallon chug -> brow
icicles -> flash-freeze wave over the store -> SWAT kick the door in, timber onto the ice, bowl the soda pyramid.
Owner: ANIMATOR A.

Pure functions of (t, g); every sync point comes from timing.CUE / CUT.  Cameras / placements are module-level
constants (offsets from Milo's head + screen spot for the head, or absolute CAM_* dicts) so the director can nudge.
fr['_dbg'] carries measured faces / props for tools/probe.py.

Setups
    S01 A  cut         medium-close, warm: cup at his lips, glowing drums behind, slow push; slurp on fx_s01_slurp
    S01 B  s01_b2      SNAP closer: eyes snap wide on w_brain, head_flash rises cyan, cup frosts + crack on w_freeze
    S01 C  s01_b3      tighter, head vibrating, zoom punch on w_sharp
    S01 D  s01_b4      low, slightly wider + darker: ping, the golden HALO pops on fx_s01_choir, god-rays, blissed
    S02 A  cut         whoosh snap-zoom onto ANGRY brows (face ~480 px), punch + tilt on w_semigenius
    S02 B  s02_b2      3/4 profile medium: jug hoisted, jaw unhinged, poured down his throat on fx_s02_glug
    S02 C  s02_b3      front close: jaw CLACKS shut, deadpan stare, frost creeping 0 -> 0.3, slow push
    S03 A  cut         close: frost 0.3 -> 0.4, brow icicles SNAP on w_zero (punch + shake)
    S03 B  s03_b2      3/4 medium: inhale on w_exhale, frost breath on fx_s03_flashfreeze, machine freezes behind him
    S03 C  ff + .40    store wave cam (from the front, cashier right): wave rolls over shelves + cashier -> cyan hold
    S03 D  s03_b3      door cam: SWAT behind the glass, kick on fx_s03_door, burst in, timber flat on the ice
    S03 E  s03_b4      low side cam tracking: four stiff SWAT planks sliding in a train toward the pyramid
    S03 F  s03_b5      bowling view: planks glide in, STRIKE on fx_s03_bowling_peak, cans scatter, shake, hold
"""
import math

import numpy as np

from timing import CUT, CUE, FPS
from engine import project
import toon
import props_fz as PF
import set_gas as S
from set_gas import GAS

F = 1.0 / FPS
MILO = 'milo'
CASHIER = 'cashier'
SWATS = ('swat1', 'swat2', 'swat3', 'swat4')
MH = tuple(float(v) for v in GAS['milo_head'])
# the word "freeze" has no cue of its own: it sits ~55% of the way from w_brain to s01_b3
T_FREEZE_WORD = CUE['w_brain'] + 0.55 * (CUE['s01_b3'] - CUE['w_brain'])

# ================================================================== cameras / placements (director-tweakable)
# offsets are world offsets from Milo's head centre; *_HXY = where the head centre lands on screen
S01A_OFF, S01A_FOV, S01A_HXY = (-1.6, -0.2, 8.4), (40.0, 36.5), (560, 540)
S01B_OFF, S01B_FOV, S01B_HXY = (-1.0, 0.0, 5.6), (52.0, 37.0, 35.0), (550, 500)
S01C_OFF, S01C_FOV, S01C_HXY = (-0.6, 0.1, 5.6), (34.0, 30.0), (545, 620)
S01D_OFF, S01D_FOV, S01D_HXY = (2.6, -1.3, 5.6), (40.0, 37.0), (500, 800)
CUP_ICE = 0.5                        # how iced the cup gets on "freeze"
S01D_DARK = 0.62 
S01D_KEY = 0.22                      # Milo's own key in the halo shot (emit floor) so the blissed face reads
HALO_RAY_GAP = 0.55                  # god-rays stop this many head-heights above the head top
FLASH_COL = (80, 192, 255)           # head_flash colour (bluer than toon's default so the warm grade reads ice-cyan)                    # light scale in the halo shot (keeps the god-rays from blowing out)
S02A_OFF, S02A_FOV, S02A_HXY = (0.65, 0.2, 6.4), (64.0, 34.0, 31.0), (540, 620)
S02B_OFF, S02B_FOV, S02B_HXY = (4.6, 0.8, 4.6), 48.0, (560, 800)
S02C_OFF, S02C_FOV, S02C_HXY = (-0.4, 0.05, 6.2), (35.0, 31.0), (540, 620)
S03A_OFF, S03A_FOV, S03A_HXY = (0.7, 0.15, 5.8), (35.0, 30.0), (540, 640)
S03B_OFF, S03B_FOV, S03B_HXY = (4.6, 0.5, 5.0), 46.0, (700, 560)
CAM_S03C = {'pos': (9.5, 9.0, 8.0), 'target': (9.3, 1.6, -8.0), 'fov': 62.0}
CAM_S03C_END = {'pos': (9.4, 9.1, 8.8), 'target': (9.3, 1.8, -8.0), 'fov': 64.0}
S03C_DELAY = 0.30                    # the wide comes in this long after fx_s03_flashfreeze
WAVE_DELAY, WAVE_DUR = 0.0, 1.8    # store wave: starts after the flashfreeze cue, full sweep duration
CAM_S03D = {'pos': (4.8, 4.0, -3.0), 'target': (3.0, 2.3, 12.2), 'fov': 42.0}
KICK_POS = (3.0, 0.0, 13.6)          # swat1 outside the doors before the kick
SWAT_OUT = [(3.0, 0.0, 13.6), (1.2, 0.0, 15.6), (4.9, 0.0, 15.4), (3.0, 0.0, 17.0)]
S03E_PHI, S03E_EL, S03E_DIST, S03E_FOV, S03E_HXY = 50.0, 34.0, 9.0, 60.0, (650, 760)
S03E_TRACK = 0.85                    # fraction of the planks' travel the side cam follows
SWAT_KEY = 0.2                       # emit floor on sliding SWAT so the yellow/black pops on the cyan ice   # low 3/4 side cam
S03E_CULL = 3.0                     # drop set items (floor ice spikes) this close to the low lens
SLIDE_HEAD_UP = -65.0               # sliding SWAT lift their heads (superman), angry faces forward   # low front cam beside the pyramid: planks
#                                   slide head-first AT us; aim keeps the formation's heads centred at S03E_HXY
S03F_PHI, S03F_EL, S03F_DIST, S03F_PUSH, S03F_FOV, S03F_HXY = 40.0, 22.0, 12.0, 0.95, 60.0, (540, 650)
S03F_BURST = (0.8, 0.6) 
STACK_ICE = 0.45                     # how iced the soda cans are in the strike (1 = pale like the store)             # can scatter direction: (toward the lens, across) mix
#   side cam on the strike: pyramid base lands at S03F_HXY, planks enter from the right
FALL_T0, FALL_DUR = 0.34, 0.34         # SWAT feet go out this long after they burst in (cut-on-action into b4)
SLIDE_T0 = 0.50                      # slide starts this long after fx_s03_door (k=0); k=1 on bowling_peak
TRAIN = [(0.0, 0.0), (0.05, -1.1), (0.07, 1.1), (0.12, 2.2)]   # (k lag, lane) per SWAT: ragged V, abreast
END_K = [1.0, 0.96, 0.95, 0.9]
SLIDE_EASE = 1.0                     # k = 1-(1-u)^EASE: fast entry, coasting into the pins      # where each SWAT stops (lead hits the stack)


# ================================================================== helpers
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x, p=3):
    x = clamp(x)
    return 1 - (1 - x) ** p


def lerp(a, b, k):
    if isinstance(a, (tuple, list)):
        return tuple(float(x) + (float(y) - float(x)) * k for x, y in zip(a, b))
    return a + (b - a) * k


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def snap(t, dur=4 * F, over=0.12, settle=0.3):
    """0 -> 1 in `dur` with an overshoot, settled by dur + settle."""
    if t <= 0:
        return 0.0
    if t < dur:
        u = t / dur
        return (1 + over) * (1 - (1 - u) ** 2)
    u = (t - dur) / settle
    if u >= 1:
        return 1.0
    return 1 + over * math.exp(-3 * u) * math.cos(math.pi * 1.5 * u) * (1 - u)


def shake(cam, t, amp=0.15, dur=0.25, freq=19.0, seed=0.0, roll=1.5):
    if t < 0 or t > dur:
        return cam
    k = (1 - t / dur) ** 2
    dx = k * amp * math.sin(2 * math.pi * freq * t + seed)
    dy = k * amp * math.sin(2 * math.pi * freq * 1.31 * t + 1.7 + seed)
    c = dict(cam)
    c['pos'] = add(cam['pos'], (dx, dy, 0))
    c['target'] = add(cam['target'], (dx * 0.6, dy * 0.6, 0))
    c['roll'] = cam.get('roll', 0.0) + k * roll * math.sin(2 * math.pi * freq * 0.83 * t + seed * 2)
    return c


def blink_at(t, period=3.0, phase=0.0):
    u = (t + phase) % period
    return math.sin(math.pi * u / 0.16) if u < 0.16 else 0.0


def vib(g, amp, seed=0.0):
    """Deterministic jitter (frame-quantised)."""
    n = math.floor(g * FPS + 1e-6)
    return amp * math.sin(n * 2.399 + seed) * math.cos(n * 1.13 + 2 * seed)


def head_px(cam, style, pose):
    M, size = toon.part_matrices(style, pose)['head']
    hc = (float(M[0][3]), float(M[1][3]), float(M[2][3]))
    k = 0.5 * float(size[1])
    c = project(cam, hc)
    a = project(cam, (hc[0], hc[1] + k, hc[2]))
    b = project(cam, (hc[0], hc[1] - k, hc[2]))
    return round(c[0]), round(c[1]), round(abs(a[1] - b[1]))


def pt_px(cam, xyz, size=30):
    p = project(cam, tuple(float(v) for v in xyz))
    return round(p[0]), round(p[1]), size


def framed(pos, head, fov, hxy=(540, 600)):
    """Camera at pos, fov, aimed so that world point `head` lands at screen hxy (2 correction passes)."""
    cam = {'pos': tuple(pos), 'target': tuple(head), 'fov': fov}
    fwd = np.array(head, float) - np.array(pos, float)
    dist = float(np.linalg.norm(fwd))
    fwd /= dist
    right = np.cross(fwd, (0.0, 1.0, 0.0))
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    tgt = np.array(head, float)
    upp = dist * math.tan(math.radians(fov / 2)) / 960.0
    for _ in range(2):
        cam['target'] = tuple(tgt)
        x, y, _d = project(cam, head)
        tgt = tgt + right * (x - hxy[0]) * upp - up * (y - hxy[1]) * upp
    cam['target'] = tuple(float(v) for v in tgt)
    return cam


def head_cam(off, fov, hxy, drift=(0.0, 0.0, 0.0)):
    return framed(add(add(MH, off), drift), MH, fov, hxy)


def speed_ov(t, xy, dur=0.3, strength=1.0):
    if 0 <= t < dur:
        return [{'kind': 'fx', 'name': 'speed', 'xy': xy, 't': t, 'dir': 'radial', 'strength': strength * (1 - t / dur)}]
    return []


def warm(center=None, radius=14, frozen=0.0, dim=1.0):
    lk = S.gas_look(frozen, center=center if center is not None else GAS['milo'], radius=radius)
    if dim != 1.0:
        lk['light'] = dict(lk['light'], ambient=lk['light']['ambient'] * dim, key=lk['light']['key'] * dim)
        lk['post'] = dict(lk['post'], bloom=lk['post']['bloom'] * 0.6, vignette=lk['post']['vignette'] + 0.15)
    return lk


def milo_base(g, extra=None):
    p = {'pos': GAS['milo'], 'yaw': GAS['milo_yaw'], 'face': 'neutral',
         'lift': 0.012 * math.sin(g * 2.3), 'blink': blink_at(g, 2.9, 0.9)}
    if extra:
        p.update(extra)
    return p


def cashier_pose(g, k):
    p = {'pos': GAS['cashier'], 'yaw': GAS['cashier_yaw'], 'face': 'deadpan', 'ice': k,
         'arm_l': (20, 4), 'arm_r': (20, 4), 'elbow_l': 30, 'elbow_r': 30}
    if k <= 0.0:
        p['lift'] = 0.01 * math.sin(g * 1.9 + 1.0)
        p['blink'] = blink_at(g, 3.4, 0.3)
        p['head_yaw'] = 6.0 * math.sin(g * 0.7)
    else:
        p['face'] = 'shocked'
    return p


def cashier_items(g, frozen):
    k = S.wave_k(GAS['cashier'], frozen)
    p = cashier_pose(g, k)
    out = toon.avatar_items(CASHIER, p)
    if k > 0:
        out += S.cashier_block(k)
    return out, p


def cull_near(items, pos, r):
    """drop items whose centre is within r of pos (keeps big set pieces out of a low lens)."""
    p = np.array(pos, float)
    out = []
    for it in items:
        if it.get('m') is not None:
            c = np.asarray(it['m'], float).reshape(4, 4)[:3, 3]
        else:
            c = np.array(it.get('pos', (1e3, 1e3, 1e3)), float)
        if float(np.linalg.norm(c - p)) >= r:
            out.append(it)
    return out


def milo_avatar(p, key=0.0):
    """toon.avatar_items for Milo with the head_flash colour pushed to ice-blue (toon.FZ_FLASH swapped for this
    call only and restored) and an optional emit floor ('key') so his face stays readable under additive glow."""
    old = toon.FZ_FLASH
    if float(p.get('head_flash') or 0.0) > 0:
        toon.FZ_FLASH = FLASH_COL
    try:
        items = toon.avatar_items(MILO, p)
    finally:
        toon.FZ_FLASH = old
    if key > 0:
        items = [dict(it, emit=max(float(it.get('emit', 0.0)), key)) if it.get('blend') != 'add' else it
                 for it in items]
    return items


def halo_clean(p, t):
    """props_fz.halo ring + our own god-rays / glow that stay ABOVE the head (the kit rays run through the face)."""
    from engine import trans as _tr
    out = [it for it in PF.halo(MILO, p, t, rays=False) if it.get('blend') != 'add']
    hs = toon.head_size(MILO, p)
    top = np.array(toon.head_peak(MILO, p), float)
    c = top + np.array([0.0, 0.32 * hs, 0.0])
    pop = clamp(t / 0.28)
    out.append({'kind': 'quad', 'billboard': True, 'pos': tuple(c + np.array([0, 0.25 * hs, -0.3])),
                'size': (1.3 * hs * pop, 1.3 * hs * pop), 'img': PF.FX.P._radial('glow', (255, 210, 90)),
                'tex_key': ('fxss_glow', (255, 210, 90)), 'unlit': True, 'cast': False, 'emit': 1.0,
                'alpha': 0.55, 'blend': 'add'})
    a = clamp((t - 0.05) / 0.25)
    bot = top + np.array([0.0, HALO_RAY_GAP * hs, -0.2])
    for i in range(5):
        ang = math.radians(-32 + 16 * i)
        d = np.array([math.sin(ang) * 0.45, 1.0, -0.25])
        d /= np.linalg.norm(d)
        L = 16.0
        mid = bot + d * L / 2
        y = d
        x = np.cross(y, (0.0, 0.0, 1.0))
        x /= np.linalg.norm(x)
        z = np.cross(x, y)
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, -y, z, mid         # cone apex up? radius at the base (-y end)
        out.append({'kind': 'cone', 'radius': (0.9 + 0.3 * (i % 2)) * hs, 'height': L, 'segments': 5,
                    'color': (255, 226, 130), 'm': M, 'blend': 'add', 'alpha': 0.16 * a, 'cast': False,
                    'unlit': True})
    for i in range(4):
        ph = t * 2.0 + i * 1.57
        R = 0.46 * hs
        q = c + np.array([math.cos(ph) * R * 1.6, 0.2 * hs * math.sin(ph * 2.0), math.sin(ph) * R * 1.6])
        out.append(PF.FX._sprite(q, 0.5 * hs * (0.6 + 0.4 * abs(math.sin(t * 6 + i))), (255, 240, 170), 0.9 * a,
                                 kind='sparkle', roll=30 * t))
    return out


def _cup_iced(items, k):
    if k <= 0:
        return items
    return [S.ice_item(it, k) for it in items]


# ================================================================== S01
def s01(t, g):
    if g < CUE['s01_b2']:
        return _s01_sip(g)
    if g < CUE['s01_b3']:
        return _s01_freeze(g)
    if g < CUE['s01_b4']:
        return _s01_sharp(g)
    return _s01_god(g)


def _s01_scene(g, p, cup_level=1.0, cup_ice=0.0, extra=(), key=0.0):
    items = S.gas_items(g) + milo_avatar(p, key)
    items += _cup_iced(PF.slushie_in_hand(MILO, p, 'r', level=cup_level), cup_ice)
    items += list(extra)
    c, _ = cashier_items(g, 0.0)
    return items + c


def _s01_sip(g):
    t0 = CUT['S01'][0]
    u = smooth((g - t0) / (CUE['s01_b2'] - t0))
    cam = head_cam(S01A_OFF, lerp(S01A_FOV[0], S01A_FOV[1], u), S01A_HXY, (0.25 * u, 0.0, 0.0))
    ts = g - CUE['fx_s01_slurp']
    sip = snap(ts, 3 * F, 0.2) * (1 - smooth((ts - 0.5) / 0.3))       # cheeks-in slurp: head dips, eyes narrow
    p = milo_base(g, {'face': 'neutral', 'head_pitch': 2.0 + 4.0 * sip})
    if 0 <= ts < 0.8:
        p['blink'] = 0.55 * sip
        p['face'] = 'happy'
    p = toon.drink(p, 'r', 1.0, MILO)
    lvl = 1.0 - 0.18 * smooth(ts / 0.6)
    fr = {'cam': cam, 'items': _s01_scene(g, p, lvl), **warm(radius=12)}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p), 'cup': pt_px(cam, toon.hand_matrix(MILO, p, 'r')[:3, 3], 120)}
    return fr


def _s01_freeze(g):
    tb = g - CUE['s01_b2']
    z = snap(tb, 4 * F, 0.10, 0.25)
    fov = lerp(lerp(S01B_FOV[0], S01B_FOV[1], z), S01B_FOV[2], smooth((tb - 0.15) / 0.6))
    cam = head_cam(S01B_OFF, fov, S01B_HXY)
    tw = g - CUE['w_brain']
    wide = snap(tw, 3 * F, 0.25, 0.2)
    flash = 0.85 * smooth(tw / (T_FREEZE_WORD - CUE['w_brain']))
    p = milo_base(g, {'face': 'eyes_wide' if tw >= 0 else 'neutral', 'head_flash': flash,
                      'head_pitch': -6.0 * wide, 'blink': 0.0 if tw >= 0 else blink_at(g, 2.9, 0.9)})
    p = toon.drink(p, 'r', 1.0 - 0.2 * smooth(tw / 0.2), MILO)
    tf = g - T_FREEZE_WORD
    ice = CUP_ICE * smooth(tf / 0.12)
    fr = {'cam': cam, 'items': _s01_scene(g, p, 0.8, ice), **warm(radius=12)}
    ov = speed_ov(tb, S01B_HXY)
    cup = pt_px(cam, toon.hand_matrix(MILO, p, 'r')[:3, 3], 120)
    if tf >= 0:
        ov.append({'kind': 'fx', 'name': 'snap', 'xy': (cup[0], cup[1] - 70), 't': tf, 'size': 120})
    fr['overlay'] = ov
    fr['_dbg'] = {'milo': head_px(cam, MILO, p), 'cup': cup}
    return fr


def _s01_sharp(g):
    tb = g - CUE['s01_b3']
    tp = g - CUE['w_sharp']
    fov = lerp(S01C_FOV[0], S01C_FOV[0] * 0.97, smooth(tb / 0.6))
    fov = lerp(fov, S01C_FOV[1], snap(tp, 3 * F, 0.15, 0.2))
    cam = head_cam(S01C_OFF, fov, S01C_HXY)
    amp = 1.0 + 1.5 * snap(tp, 3 * F, 0.3)
    p = milo_base(g, {'face': 'eyes_wide', 'head_flash': 0.9 + 0.1 * math.sin(g * 40), 'blink': 0.0,
                      'head_yaw': vib(g, 3.0 * amp, 0.4), 'head_roll': vib(g, 2.0 * amp, 1.7),
                      'head_pitch': -6.0 + vib(g, 1.5 * amp, 2.9), 'look': (vib(g, 0.15, 3.3), 0.1)})
    fr = {'cam': cam, 'items': _s01_scene(g, p, 0.8, CUP_ICE), **warm(radius=12)}
    fr['overlay'] = speed_ov(tp, S01C_HXY, 0.25, 0.8)
    fr['_dbg'] = {'milo': head_px(cam, MILO, p)}
    return fr


def _s01_god(g):
    tb = g - CUE['s01_b4']
    u = smooth(tb / (CUT['S01'][1] - CUE['s01_b4']))
    cam = head_cam(S01D_OFF, lerp(S01D_FOV[0], S01D_FOV[1], u), S01D_HXY)
    th = g - CUE['fx_s01_choir']
    tp = g - CUE['fx_s01_ping']
    bliss = th >= 0
    p = milo_base(g, {'face': 'happy' if bliss else 'eyes_wide', 'blink': 0.6 if bliss else 0.0,
                      'head_flash': 0.9 * (1 - smooth(th / 0.3)),
                      'head_pitch': -6.0 - 8.0 * snap(th, 4 * F, 0.2),
                      'head_yaw': 0.0 if bliss else vib(g, 2.5, 0.4)})
    p.update(arm_r=(8.0, 6.0), elbow_r=20.0)                     # cup lowered out of the band
    extra = halo_clean(p, th) if th >= 0 else []
    fr = {'cam': shake(cam, tp, 0.04, 0.15), 'items': _s01_scene(g, p, 0.8, CUP_ICE, extra, key=S01D_KEY),
          **warm(radius=12, dim=S01D_DARK)}
    hp = head_px(cam, MILO, p)
    ov = []
    if th >= 0:
        ov.append({'kind': 'fx', 'name': 'flash', 'xy': (540, 600), 't': th, 'color': 'gold', 'alpha': 0.18})
        ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': (hp[0], hp[1] - hp[2]), 't': th, 'size': 90, 'n': 3})
    fr['overlay'] = ov
    fr['_dbg'] = {'milo': hp, 'halo': pt_px(cam, add(toon.head_peak(MILO, p), (0, 0.3, 0)), 140)}
    return fr


# ================================================================== S02
def s02(t, g):
    if g < CUE['s02_b2']:
        return _s02_brows(g)
    if g < CUE['s02_b3']:
        return _s02_chug(g)
    return _s02_numb(g)


def _s02_scene(g, p, extra=()):
    c, _ = cashier_items(g, 0.0)
    return S.gas_items(g) + toon.avatar_items(MILO, p) + list(extra) + c


def _s02_brows(g):
    t0 = CUT['S02'][0]
    tb = g - t0
    z = snap(tb, 4 * F, 0.10, 0.25)
    tw = g - CUE['w_semigenius']
    fov = lerp(S02A_FOV[0], S02A_FOV[1], z)
    fov = lerp(fov, S02A_FOV[2], snap(tw, 3 * F, 0.15, 0.25))
    cam = head_cam(S02A_OFF, fov, S02A_HXY)
    ang = snap(tb - 0.12, 3 * F, 0.3)
    p = milo_base(g, {'face': 'angry' if ang > 0.3 else 'eyes_wide', 'head_pitch': 4.0 * ang,
                      'head_roll': -7.0 * snap(tw, 3 * F, 0.3), 'look': (0.0, 0.0)})
    fr = {'cam': cam, 'items': _s02_scene(g, p), **warm(radius=12)}
    fr['overlay'] = speed_ov(tb, S02A_HXY, 0.35) + speed_ov(tw, S02A_HXY, 0.2, 0.6)
    fr['_dbg'] = {'milo': head_px(cam, MILO, p)}
    return fr


def _s02_chug(g):
    tb = g - CUE['s02_b2']
    tg = g - CUE['fx_s02_glug']
    k = 0.15 + 0.85 * snap(tg + 2 * F, 4 * F, 0.06, 0.2)
    if tg > 0.2:
        k = min(1.0, k) - 0.05 * (0.5 + 0.5 * math.sin(tg * 2 * math.pi * 4.2))    # glug glug
    lvl = 1.0 - smooth((tg - 0.1) / (CUE['s02_b3'] - CUE['fx_s02_glug'] - 0.05))
    p = milo_base(g, {'blink': 0.0})
    p = toon.chug_overhead(p, k, MILO)
    p['jaw'] = 0.6 + 0.4 * snap(tb, 3 * F, 0.25)
    cam = head_cam(S02B_OFF, S02B_FOV, S02B_HXY, (0.0, 0.0, -0.3 * smooth(tb / 0.9)))
    cam = shake(cam, tg % 0.24 if tg > 0 else -1, 0.035, 0.12, 23.0, 1.0, 0.6)
    jug = PF.chug_jug(MILO, p, k, g, level=lvl)
    fr = {'cam': cam, 'items': _s02_scene(g, p, jug), **warm(radius=12)}
    fr['_dbg'] = {'milo': head_px(cam, MILO, p),
                  'jug': pt_px(cam, toon.chug_frame(MILO, p, k)[:3, 3], 200)}
    return fr


def _s02_numb(g):
    tb = g - CUE['s02_b3']
    u = smooth(tb / (CUT['S02'][1] - CUE['s02_b3']))
    cam = head_cam(S02C_OFF, lerp(S02C_FOV[0], S02C_FOV[1], u), S02C_HXY)
    shut = snap(tb, 3 * F, 0.0, 0.1)
    p = milo_base(g, {'face': 'deadpan', 'jaw': 1.0 - shut if shut < 1 else None,
                      'frost': 0.32 * smooth((g - CUE['w_numb']) / 1.2)})
    if shut < 1:
        p['face'] = 'jaw_unhinged'
        p['jaw'] = 1.0 - shut
    else:
        p.pop('jaw', None)
    fr = {'cam': shake(cam, tb - 3 * F, 0.03, 0.12), 'items': _s02_scene(g, p), **warm(radius=12)}
    hp = head_px(cam, MILO, p)
    fr['overlay'] = [{'kind': 'fx', 'name': 'sparkle', 'xy': (hp[0] + 120, hp[1] - 90), 't': g - CUE['w_permanently'],
                      'size': 60, 'n': 2}] if g >= CUE['w_permanently'] else []
    fr['_dbg'] = {'milo': hp}
    return fr


# ================================================================== S03
def s03(t, g):
    if g < CUE['s03_b2']:
        return _s03_zero(g)
    if g < CUE['fx_s03_flashfreeze'] + S03C_DELAY:
        return _s03_exhale(g)
    if g < CUE['s03_b3']:
        return _s03_wave(g)
    if g < CUE['s03_b4']:
        return _s03_door(g)
    if g < CUE['s03_b5']:
        return _s03_slide(g)
    return _s03_strike(g)


def wave_f(g):
    return clamp((g - CUE['fx_s03_flashfreeze'] - WAVE_DELAY) / WAVE_DUR)


def _s03_zero(g):
    tb = g - CUT['S03'][0]
    tz = g - CUE['w_zero']
    fov = lerp(S03A_FOV[0], S03A_FOV[0] * 0.95, smooth(tb / 1.0))
    fov = lerp(fov, S03A_FOV[1], snap(tz, 3 * F, 0.15, 0.25))
    cam = shake(head_cam(S03A_OFF, fov, S03A_HXY), tz, 0.05, 0.22)
    p = milo_base(g, {'face': 'deadpan' if tz < 0 else 'angry',
                      'frost': 0.3 + 0.1 * smooth(tz / 0.3),
                      'brow_icicles': clamp(tz / 0.2)})
    fr = {'cam': cam, 'items': _s02_scene(g, p), **warm(radius=12)}
    hp = head_px(cam, MILO, p)
    ov = []
    if tz >= 0:
        for sx in (-1, 1):                          # snap lines off the brow icicles, beside the face
            ov.append({'kind': 'fx', 'name': 'snap', 'xy': (hp[0] + sx * int(hp[2] * 0.62), hp[1] - int(hp[2] * 0.3)),
                       't': tz, 'size': 150})
        ov += speed_ov(tz, S03A_HXY, 0.25, 0.7)
    fr['overlay'] = ov
    fr['_dbg'] = {'milo': hp}
    return fr


def milo_frozen_pose(g, extra=None):
    p = milo_base(g, {'face': 'angry', 'frost': 0.4, 'brow_icicles': 1.0})
    if extra:
        p.update(extra)
    return p


def _s03_exhale(g):
    tb = g - CUE['s03_b2']
    ti = g - CUE['w_exhale']
    tf = g - CUE['fx_s03_flashfreeze']
    inhale = smooth(ti / 0.35) * (1 - snap(tf, 2 * F, 0.0, 0.05))
    p = milo_frozen_pose(g, {'head_pitch': -10.0 * inhale + 6.0 * snap(tf, 2 * F, 0.3),
                             'lift': 0.06 * inhale, 'face': 'angry' if tf < 0 else 'shocked',
                             'mouth': 0.9 if tf >= 0 else None})
    cam = head_cam(S03B_OFF, S03B_FOV, S03B_HXY, (0.0, 0.0, -0.4 * smooth(tb / 0.7)))
    cam = shake(cam, tf, 0.12, 0.3)
    f = wave_f(g)
    extra = PF.frost_breath(MILO, p, tf, power=1.6, spread=0.35) if tf >= 0 else []
    items = S.gas_items(g, frozen=f) + toon.avatar_items(MILO, p) + extra
    fr = {'cam': cam, 'items': items, **warm(radius=12, frozen=f)}
    ov = []
    if tf >= 0:
        ov.append({'kind': 'fx', 'name': 'flash', 'xy': (540, 600), 't': tf, 'color': (190, 240, 255), 'alpha': 0.6})
    fr['overlay'] = ov
    fr['_dbg'] = {'milo': head_px(cam, MILO, p)}
    return fr


def _s03_wave(g):
    t0 = CUE['fx_s03_flashfreeze'] + S03C_DELAY
    u = smooth((g - t0) / (CUE['s03_b3'] - t0))
    cam = {'pos': lerp(CAM_S03C['pos'], CAM_S03C_END['pos'], u),
           'target': lerp(CAM_S03C['target'], CAM_S03C_END['target'], u),
           'fov': lerp(CAM_S03C['fov'], CAM_S03C_END['fov'], u)}
    tst = g - CUE['w_station']
    cam = dict(cam, fov=cam['fov'] * (1 - 0.06 * snap(tst, 3 * F, 0.2)))
    f = wave_f(g)
    tf = g - CUE['fx_s03_flashfreeze']
    p = milo_frozen_pose(g, {'mouth': 0.9, 'face': 'shocked'})
    items = S.gas_items(g, frozen=f) + toon.avatar_items(MILO, p)
    items += PF.frost_breath(MILO, p, tf, power=1.6 * (1 - smooth((tf - 0.9) / 0.4)), spread=0.35)
    c, cp = cashier_items(g, f)
    items += c
    kc = S.wave_k(GAS['cashier'], f)
    cam = shake(cam, g - (CUE['fx_s03_flashfreeze'] + WAVE_DELAY + WAVE_DUR * 0.3), 0.06, 0.25)
    fr = {'cam': cam, 'items': items, **S.gas_look(f, center=GAS['counter'], radius=26)}
    ov = []
    if kc > 0.5:
        hp = head_px(cam, CASHIER, cp)
        ov.append({'kind': 'fx', 'name': 'sparkle', 'xy': (hp[0], hp[1]), 't': g - t0, 'size': 80, 'n': 3})
    fr['overlay'] = ov
    fr['_dbg'] = {'milo': head_px(cam, MILO, p), 'cashier': head_px(cam, CASHIER, cp)}
    return fr


# ---------------------------------------------------------------- SWAT
def timber(pos, yaw, a, face='angry'):
    """Stiff fall forward about the feet (a 0..90 deg), face down; feet slip back a little."""
    a = clamp(a, 0.0, 90.0)
    r = math.radians(a)
    fy = math.radians(yaw)
    fwd = (math.sin(fy), math.cos(fy))
    slip = 0.6 * (a / 90.0)
    fx, fz = pos[0] - fwd[0] * slip, pos[2] - fwd[1] * slip
    c = toon.PLANK_C
    cy = max(0.62, c * math.cos(r) + 0.62 * math.sin(r))
    cx, cz = fx + fwd[0] * c * math.sin(r), fz + fwd[1] * c * math.sin(r)
    return toon.plank({'pos': (fx, 0.0, fz), 'yaw': yaw, 'face': face}, pitch=a, center=(cx, cy, cz))


def slide_k(g, i):
    base = (g - CUE['fx_s03_door'] - SLIDE_T0) / (CUE['fx_s03_bowling_peak'] - CUE['fx_s03_door'] - SLIDE_T0)
    base = 1 - (1 - clamp(base, 0.0, 1.0)) ** SLIDE_EASE if base > 0 else base
    lag, lane = TRAIN[i]
    return min(END_K[i], base - lag), lane


def swat_slide_items(g, i, cam_cull=None):
    k, lane = slide_k(g, i)
    if k < 0:
        return [], None
    p = S.swat_slide_pose(k, lane=lane)
    p['head_pitch'] = SLIDE_HEAD_UP
    th = g - CUE['fx_s03_bowling_peak']
    if th > 0 and i == 0:
        p = dict(p, face='shocked')
    return [dict(it, emit=max(float(it.get('emit', 0.0)), SWAT_KEY)) if it.get('blend') != 'add' else it
            for it in toon.avatar_items(SWATS[i], p)], p


def _s03_door(g):
    tk = g - CUE['fx_s03_door']
    tb = g - CUE['s03_b3']
    cam = dict(CAM_S03D, fov=CAM_S03D['fov'] * (1 - 0.04 * smooth(tb / 0.9)))
    cam = shake(cam, tk, 0.12, 0.3)
    doors = S.door_kick(tk) if tk > 0 else 0.0
    items = S.gas_items(g, frozen=1.0, doors=doors, t_kick=tk if tk >= 0 else None)
    dbg = {}
    # swat1: wind-up kick (leg cocks back, then snaps forward on the cue), then charges in and timbers
    yaw = 180.0
    for i, st in enumerate(SWATS):
        if tk < 0:
            pos = SWAT_OUT[i]
            p = {'pos': pos, 'yaw': yaw, 'face': 'angry', 'blink': blink_at(g, 2.5, i)}
            if i == 0:
                w = smooth((g - CUE['s03_b3']) / max(0.1, CUE['fx_s03_door'] - CUE['s03_b3'] - 2 * F))
                p.update(leg_r=(-35 * w, 0), knee_r=60 * w, bend=-6 * w, arm_l=(30 * w, 10), arm_r=(-20 * w, 10))
            items += toon.avatar_items(st, p)
            continue
        delay = 0.0 if i == 0 else 0.07 * i
        tr = tk - delay
        start = SWAT_OUT[i]
        end = (GAS['swat_slide'][0][0] + TRAIN[i][1] * 0.8, 0.0, GAS['swat_slide'][0][2] + 2.0 + 0.5 * i)
        if i == 0 and tr < 0.12:
            kk = snap(tr, 2 * F, 0.15)
            p = {'pos': start, 'yaw': yaw, 'face': 'angry', 'leg_r': (85 * kk, 0), 'knee_r': 20 * (1 - kk),
                 'bend': 6 * kk, 'arm_l': (30, 10), 'arm_r': (-20, 10)}
            items += toon.avatar_items(st, p)
            continue
        run = clamp((tr - (0.12 if i == 0 else 0.0)) / 0.3)
        pos = lerp(start, end, smooth(run))
        fall = SLIDE_T0 - 0.22 - (0.12 if i == 0 else 0) - delay
        a = 90.0 * clamp((tr - (0.12 if i == 0 else 0.0) - FALL_T0) / FALL_DUR) ** 1.6
        if a <= 0:
            st_ph = math.sin(tr * 22)
            p = {'pos': pos, 'yaw': yaw, 'face': 'angry', 'leg_l': (35 * st_ph, 0), 'leg_r': (-35 * st_ph, 0),
                 'arm_l': (-30 * st_ph, 8), 'arm_r': (30 * st_ph, 8), 'bend': 10}
        else:
            p = timber(pos, yaw, a, 'shocked')
        items += toon.avatar_items(st, p)
        if i == 0:
            dbg['swat1'] = head_px(cam, st, p)
    fr = {'cam': cam, 'items': items, **S.gas_look(1.0, center=GAS['door'], radius=16)}
    ov = []
    if tk >= 0:
        dp = pt_px(cam, (3.0, 6.6, 12.2), 200)                 # above the helmets, not on faces
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': dp[:2], 't': tk, 'size': 220})
        ov.append({'kind': 'fx', 'name': 'flash', 'xy': (540, 600), 't': tk, 'color': 'white', 'alpha': 0.35})
    fr['overlay'] = ov
    dbg['door'] = pt_px(cam, (3.0, 3.6, 12.2), 300)
    fr['_dbg'] = dbg
    return fr


def _swats_sliding(g, cam, spray=False):
    items, dbg = [], {}
    a, b = (np.array(v, float) for v in (GAS['swat_slide'][0], GAS['swat_slide'][-1]))
    d = (b - a) / np.linalg.norm(b - a)
    for i in range(4):
        it, p = swat_slide_items(g, i)
        items += it
        if p is not None:
            dbg['swat%d' % (i + 1)] = head_px(cam, SWATS[i], p)
            k, lane = slide_k(g, i)
            if spray and k < END_K[i]:            # ice spray kicked up off the boots
                side = np.array([-d[2], 0.0, d[0]])
                P = np.array(S._path_pt(k)[0], float) + side * lane - d * 2.9 + np.array([0.0, 0.3, 0.0])
                items += PF.frost_jet(tuple(P), tuple(-d + np.array([0, 0.5, 0])), g, power=0.8, length=1.6,
                                      size=0.35, spread=0.5, seed=40 + i, n=6)
    return items, dbg


def _s03_slide(g):
    """low 3/4 side cam tracking the formation: four stiff planks, helmet to boots, gliding right -> left."""
    a, b = (np.array(v, float) for v in (GAS['swat_slide'][0], GAS['swat_slide'][-1]))
    d = (b - a) / np.linalg.norm(b - a)
    side = np.array([-d[2], 0.0, d[0]])
    k0, _ = slide_k(g, 1)
    kb, _ = slide_k(CUE['s03_b4'], 1)
    kc = kb + S03E_TRACK * (k0 - kb)                 # camera lags the planks: they glide across the frame
    P = np.array(S._path_pt(clamp(kc))[0], float) + side * 0.55 + np.array([0.0, 0.6, 0.0])
    ph, el = math.radians(S03E_PHI), math.radians(S03E_EL)
    dirc = d * math.cos(ph) - side * math.sin(ph)
    pos = P + dirc * S03E_DIST * math.cos(el) + np.array([0.0, S03E_DIST * math.sin(el), 0.0])
    cam = framed(tuple(float(v) for v in pos), tuple(float(v) for v in P), S03E_FOV, S03E_HXY)
    items = S.gas_items(g, frozen=1.0, doors=1.0)
    sw, dbg = _swats_sliding(g, cam, spray=True)
    fr = {'cam': cam, 'items': items + sw, **S.gas_look(1.0, center=tuple(float(v) for v in P), radius=14)}
    fr['_dbg'] = dbg
    return fr


def _strike_cam_pos(u):
    a, b = (np.array(v, float) for v in (GAS['swat_slide'][0], GAS['swat_slide'][-1]))
    d = (b - a) / np.linalg.norm(b - a)
    side = np.array([-d[2], 0.0, d[0]])
    ph, el = math.radians(S03F_PHI), math.radians(S03F_EL)
    dist = lerp(S03F_DIST, S03F_DIST * S03F_PUSH, u)
    dirc = d * math.cos(ph) + side * math.sin(ph)
    c = np.array(GAS['soda_stack'], float) + np.array([0.0, 3.0, 0.0])
    return c + dirc * dist * math.cos(el) + np.array([0.0, dist * math.sin(el), 0.0]), c, d, side


def gas_items_stack(g, soda_t, dirv):
    """gas_items(frozen=1, doors=1) with the soda pyramid swapped for one scattering along dirv (gas_items has no
    dir argument; the stack occupies a fixed slice: static interior + drums + doors come first)."""
    items = S.gas_items(g, frozen=1.0, doors=1.0, soda_t=soda_t, blocks=False)   # no gondola ice shells in this lens
    i0 = len(S._static()[0]) + len(S._slushie_drums(g)) + len(S.doors_items(1.0, None))
    n = len(S.soda_stack(soda_t))
    cans = [S.ice_item(it, STACK_ICE) for it in S.soda_stack(soda_t, dir=dirv)]   # half-iced: can colours read
    return items[:i0] + cans + items[i0 + n:]


def _s03_strike(g):
    """on the slide axis, beyond the pyramid: planks plough in, the cans burst toward / across the lens."""
    tb = g - CUE['s03_b5']
    th = g - CUE['fx_s03_bowling_peak']
    u = smooth(tb / (CUE['fx_s03_bowling_peak'] - CUE['s03_b5']))
    pos, c, d, side = _strike_cam_pos(u)
    cam = framed(tuple(float(v) for v in pos), tuple(float(v) for v in c), S03F_FOV, S03F_HXY)
    if th > 0:
        cam['fov'] = cam['fov'] * (1 + 0.05 * ease_out(th / 0.4))
    cam = shake(cam, th, 0.3, 0.5, 17.0, 0.5, 3.0)
    to_cam = pos - c
    to_cam[1] = 0.0
    to_cam /= np.linalg.norm(to_cam)
    dirv = to_cam * S03F_BURST[0] + side * S03F_BURST[1]
    items = gas_items_stack(g, th if th >= 0 else None, dirv)
    sw, dbg = _swats_sliding(g, cam, spray=th < 0)
    fr = {'cam': cam, 'items': items + sw, **S.gas_look(1.0, center=GAS['soda_stack'], radius=14)}
    ov = []
    if th >= 0:
        sp = pt_px(cam, add(GAS['soda_stack'], (0, 3.0, 0)), 200)
        ov.append({'kind': 'fx', 'name': 'pop', 'xy': sp[:2], 't': th, 'size': 380})
        ov.append({'kind': 'fx', 'name': 'flash', 'xy': (540, 600), 't': th, 'color': 'white', 'alpha': 0.45})
    fr['overlay'] = ov
    dbg['stack_base'] = pt_px(cam, add(GAS['soda_stack'], (0, 0.3, 0)), 20)
    dbg['stack_top'] = pt_px(cam, add(GAS['soda_stack'], (0, 6.1, 0)), 20)
    fr['_dbg'] = dbg
    return fr


SHOTS = {'S01': s01, 'S02': s02, 'S03': s03}
