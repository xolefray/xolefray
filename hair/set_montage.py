"""set_montage.py - LEG film S05 montage sets (each a separate little place in the same world, own cams + looks).
Low-poly faceted kit from set_court.Kit.  NO real logos / names: the profile app is a generic blue NETWORKING UI.

CONTRACT
  (a) PHONE SCREEN (S05 b2) - a big low-poly phone filling the frame (around MONT['phone'] = (0, 0, -1000)):
    phone_items(t=1.0, photo='knee', photo_items=None, chip_t=0.55, glare=True) -> [items]
            t = seconds since the profile popped up: elements pop in sequence with springy overshoot
            (banner 0.0, photo 0.08, name 0.2, title 0.28, chip at chip_t, Connect button 0.42, feed 0.5);
            t >= ~0.9 = fully settled (pass a big t for a static screen).
            photo='knee' builds the profile photo: a bare low-poly KNEE wearing a tiny navy tie with two floating
            confident brows on the kneecap, on a sky-blue circle.  photo=None leaves the circle empty (sky-blue
            backdrop only) so the animator can drop their own items in: photo_items = [items] already placed in
            PHOTO SPACE (centre (0,0,0), +-1 = the circle radius, +Z toward the camera) -> they are transformed
            into the slot.  photo_frame() -> the 4x4 for that space (use it yourself if you prefer).
            chip_t = when the "500+ connections" chip pops (sync to fx_s05_pop), None = never.
    photo_frame() -> 4x4   PHOTO SPACE -> world (uniform scale = circle radius, rotation of the phone).
    phone_flash(u) -> [items]  white shutter flash over the screen, u = s since the click (0..0.18).
    phone_look() -> look; CAMS['phone'] (screen fills the frame, bezel edges visible), CAMS['phone_tilt'].
  (b) SUNRISE JOG PATH (S05 b3) - park around MONT['jog'] = (0, 0, -2000):
    jog_items(t=0.0) -> [items]   green faceted park, curving tan path along X (z = jog z), trees, bushes, lamp
            posts, benches, a pond, a HUGE orange low-poly sun on the horizon behind (-Z), birds.
    jog_track(x) -> cam  side tracking cam for a runner at path x (sun behind the runner).  CAMS['jog_side'],
            'jog_low' (low front 3/4, sun over the shoulder).  MONT['jog_path'] = (start, end) along +X.
    jog_look() -> sunrise look (warm front-ish key so faces stay lit).
  (c) CAUTION TAPE (S05 b4) - plain pale hallway around MONT['tape'] = (0, 0, -3000):
    tape_items(t=0.0) -> [items]  two striped posts (x +-1.9) with red-and-white "KEEP OUT" tape strung between
            at y 2.25 and y 0.55 (the left leg's knee at y ~1.4 shows between the strands), fluttering with t;
            a third diagonal strand.  The LEFT LEG stands BEHIND the tape at MONT['tape_leg'] (yaw 0).
    CAMS['tape'] (leg + knee big between the strands), 'tape_wide'.  tape_look().
  (d) THURSDAY CALENDAR (S05 b1) - a desk/wall tear-off calendar around MONT['cal'] = (0, 0, -4000):
    calendar_items(t=1.0, rate=10.0) -> [items]  t = s since the flick started: MON, TUE, WED pages tear off and
            flip away (one per 1/rate s), then the THURSDAY page lands with a pop (settled by ~0.45 s at rate 10).
            t large = THURSDAY shown.  CAMS['cal'].  cal_look().
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m
import set_court as K
from set_court import Kit, rng, mix, sh, cl, ss, tex, c4, font, fit_font, text_img, cbox_geo, frus_geo, sprite
import set_launch as SL

I4 = np.eye(4)
_C = {}

SKIN = (238, 202, 166)
SKIN_D = (214, 172, 136)
NET_BLUE = (24, 110, 220)
NET_BLUE_D = (14, 76, 170)
NET_BG = (236, 240, 246)
INK = (28, 30, 40)

MONT = {
    'phone': (0.0, 0.0, -1000.0),
    'jog': (0.0, 0.0, -2000.0),
    'tape': (0.0, 0.0, -3000.0),
    'cal': (0.0, 0.0, -4000.0),
}


def _apply(M, items):
    out = []
    for it in items:
        it = dict(it)
        if it.get('m') is not None:
            it['m'] = M @ np.asarray(it['m'], float)
        else:
            it['m'] = M @ mat_trs(it.get('pos', (0, 0, 0)), it.get('rot', (0, 0, 0)))
            it.pop('pos', None)
            it.pop('rot', None)
        out.append(it)
    return out


# ================================================================ (a) PHONE
PH_W, PH_H = 8.0, 17.4           # phone body
SC_W, SC_H = 7.4, 16.6           # screen
# the camera sees y in about [-7.3, 7.3]; map design pixel rows (0..1920 of the final frame) to screen y
def _py(px):
    return (960.0 - px) / 960.0 * 7.28


PHOTO_C = (0.0, _py(500))
PHOTO_R = 1.75


def _ui(name, W, H, draw):
    def f():
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        draw(ImageDraw.Draw(im), W, H, im)
        return im
    return tex(('mui', name), f)


def _banner_img():
    def dr(d, W, H, im):
        for y in range(H):
            d.line((0, y, W, y), fill=c4(mix((40, 140, 240), (120, 80, 220), y / H)))
        r = rng(5, 5)
        for i in range(7):    # low-poly triangles
            x = r.uniform(0, W)
            d.polygon([(x, H), (x + r.uniform(60, 160), r.uniform(0, H)), (x + r.uniform(140, 300), H)],
                      fill=c4(mix((80, 170, 255), (160, 120, 255), r.uniform(0, 1)), 160))
    return _ui('banner', 720, 300, dr)


def _status_img():
    def dr(d, W, H, im):
        d.text((40, H / 2), '9:41', font=font(44, 'bold'), fill=c4(INK), anchor='lm')
        for i in range(4):
            d.rectangle((W - 230 + i * 22, H / 2 + 14 - i * 8, W - 216 + i * 22, H / 2 + 16), fill=c4(INK))
        d.rounded_rectangle((W - 120, H / 2 - 16, W - 50, H / 2 + 16), radius=6, outline=c4(INK), width=4)
        d.rectangle((W - 114, H / 2 - 10, W - 70, H / 2 + 10), fill=c4((60, 190, 90)))
    return _ui('status', 720, 80, dr)


def _appbar_img():
    def dr(d, W, H, im):
        d.rectangle((0, 0, W, H), fill=c4((255, 255, 255)))
        # generic app mark: two linked rounded nodes (not any real logo)
        d.rounded_rectangle((30, 18, 94, 82), radius=14, fill=c4(NET_BLUE))
        d.ellipse((42, 30, 66, 54), fill=c4((255, 255, 255)))
        d.ellipse((58, 46, 82, 70), fill=c4((255, 255, 255)))
        d.line((54, 42, 70, 58), fill=c4(NET_BLUE), width=6)
        d.rounded_rectangle((116, 24, W - 110, 76), radius=26, fill=c4((232, 238, 246)))
        d.text((150, 50), 'Search', font=font(30, 'reg'), fill=c4((120, 130, 150)), anchor='lm')
        d.ellipse((W - 86, 22, W - 30, 78), fill=c4((200, 210, 226)))
        d.line((0, H - 2, W, H - 2), fill=c4((210, 216, 226)), width=3)
    return _ui('appbar', 720, 100, dr)


def _name_img():
    def dr(d, W, H, im):
        fn = fit_font(d, 'THE RIGHT LEG', W * 0.92, 112)
        d.text((W / 2, H / 2 + 4), 'THE RIGHT LEG', font=fn, fill=c4(INK), anchor='mm')
        # verified-style generic badge (blue check)
        tw = d.textlength('THE RIGHT LEG', font=fn)
        bx = W / 2 + tw / 2 + 34
        if bx + 26 < W:
            d.ellipse((bx - 24, H / 2 - 22, bx + 24, H / 2 + 26), fill=c4(NET_BLUE))
            d.line((bx - 11, H / 2 + 2, bx - 2, H / 2 + 12, bx + 13, H / 2 - 8), fill=c4((255, 255, 255)), width=7)
    return _ui('name', 720, 140, dr)


def _title_img():
    def dr(d, W, H, im):
        d.text((W / 2, H / 2), 'Chief Walking Officer  |  Knee-Level Thinker',
               font=fit_font(d, 'Chief Walking Officer  |  Knee-Level Thinker', W * 0.94, 40, 'bold'),
               fill=c4((80, 86, 104)), anchor='mm')
    return _ui('title', 720, 70, dr)


def _chip_img():
    def dr(d, W, H, im):
        d.rounded_rectangle((0, 0, W - 1, H - 1), radius=H // 2, fill=c4((255, 214, 40)))
        d.rounded_rectangle((6, 6, W - 7, H - 7), radius=H // 2 - 6, outline=c4((236, 150, 20)), width=5)
        d.text((W / 2, H / 2 + 2), '500+ connections', font=fit_font(d, '500+ connections', W * 0.84, 58),
               fill=c4((40, 30, 20)), anchor='mm')
    return _ui('chip', 560, 100, dr)


def _connect_img():
    def dr(d, W, H, im):
        d.rounded_rectangle((0, 0, W - 1, H - 1), radius=H // 2, fill=c4(NET_BLUE))
        d.text((W / 2 + 26, H / 2 + 2), 'Connect', font=font(62), fill=c4((255, 255, 255)), anchor='mm')
        cx = W / 2 - 150
        d.ellipse((cx - 22, H / 2 - 30, cx + 6, H / 2 - 2), fill=c4((255, 255, 255)))
        d.pieslice((cx - 38, H / 2 + 2, cx + 22, H / 2 + 56), 180, 360, fill=c4((255, 255, 255)))
        d.line((cx + 30, H / 2 - 4, cx + 54, H / 2 - 4), fill=c4((255, 255, 255)), width=8)
        d.line((cx + 42, H / 2 - 16, cx + 42, H / 2 + 8), fill=c4((255, 255, 255)), width=8)
    return _ui('connect', 600, 120, dr)


def _feed_img():
    def dr(d, W, H, im):
        d.rectangle((0, 0, W, H), fill=c4(NET_BG))
        r = rng(9, 9)
        y = 20
        posts = [('Leg Day, every day.', (255, 120, 80)), ('Just closed a deal with my toes.', (80, 200, 140)),
                 ('Grateful to my 1 knee.', (130, 110, 240))]
        for txt, col in posts:
            d.rounded_rectangle((20, y, W - 20, y + 300), radius=24, fill=c4((255, 255, 255)))
            d.ellipse((44, y + 24, 112, y + 92), fill=c4((150, 210, 255)))
            d.rectangle((130, y + 36, 380, y + 52), fill=c4((70, 76, 96)))
            d.rectangle((130, y + 66, 300, y + 78), fill=c4((180, 186, 200)))
            d.text((44, y + 134), txt, font=fit_font(d, txt, W - 100, 40, 'bold'), fill=c4(INK), anchor='lm')
            d.rounded_rectangle((44, y + 170, W - 44, y + 280), radius=16, fill=c4(col))
            y += 330
    return _ui('feed', 720, 1000, dr)


def _navbar_img():
    def dr(d, W, H, im):
        d.rectangle((0, 0, W, H), fill=c4((255, 255, 255)))
        d.line((0, 1, W, 1), fill=c4((210, 216, 226)), width=3)
        for i in range(5):
            cx = W * (i + 0.5) / 5
            col = NET_BLUE if i == 0 else (130, 138, 156)
            d.rounded_rectangle((cx - 24, 24, cx + 24, 70), radius=8, outline=c4(col), width=6)
    return _ui('nav', 720, 110, dr)


def _phone_static():
    k = Kit('phone')
    # backdrop: saturated yellow-to-coral gradient wall with confetti shapes (the phone floats over it)
    def bgdr(d, W, H, im):
        for y in range(H):
            d.line((0, y, W, y), fill=c4(mix((255, 200, 60), (255, 110, 120), y / H)))
        r = rng(12, 1)
        for i in range(40):
            x, y = r.uniform(0, W), r.uniform(0, H)
            s = r.uniform(10, 26)
            d.polygon([(x, y - s), (x + s, y + s * 0.6), (x - s, y + s * 0.6)],
                      fill=c4(mix((255, 255, 255), (255, 160, 60), r.uniform(0, 1)), 140))
    k.quad((60, 80), trans(0, 0, -6.0), _ui('bg', 256, 340, bgdr), ('mui', 'bg'), unlit=True, emit=1.0)
    # phone body: chamfered dark slab + metallic rim + side buttons + camera island
    k.cbox((PH_W, PH_H, 0.7), (0, 0, -0.38), (34, 36, 46), ch=0.35)
    k.cbox((PH_W + 0.12, PH_H + 0.12, 0.36), (0, 0, -0.42), (170, 178, 196), ch=0.18)
    k.cbox((0.16, 1.6, 0.25), (PH_W / 2 + 0.08, 3.5, -0.4), (150, 156, 172), ch=0.06)
    k.cbox((0.16, 1.0, 0.25), (-PH_W / 2 - 0.08, 4.2, -0.4), (150, 156, 172), ch=0.06)
    # screen base (light bg)
    k.cbox((SC_W, SC_H, 0.04), (0, 0, 0.0), NET_BG, ch=0.02, emit=0.6)
    return k.build()


def _knee_photo():
    """The knee-in-a-tie profile photo in PHOTO SPACE (unit circle, +Z toward camera)."""
    if 'knee' in _C:
        return _C['knee']
    k = Kit('kneephoto')
    # thigh coming down from top-left, shin going down; knee bent slightly toward camera; seen from the front
    k.add(SL._hull(('mknee_t',), [(-0.42, 1.0, -0.3), (0.42, 1.0, -0.3), (-0.48, 1.0, 0.2), (0.48, 1.0, 0.2),
                                  (-0.5, 0.25, -0.2), (0.5, 0.25, -0.2), (-0.46, 0.2, 0.45), (0.46, 0.2, 0.45)]),
          I4, SKIN_D)
    k.add(SL._hull(('mknee_s',), [(-0.42, -0.05, -0.2), (0.42, -0.05, -0.2), (-0.44, -0.05, 0.4), (0.44, -0.05, 0.4),
                                  (-0.34, -1.0, -0.15), (0.34, -1.0, -0.15), (-0.36, -1.0, 0.22), (0.36, -1.0, 0.22)]),
          I4, SKIN)
    k.rock(3, (0.0, 0.12, 0.42), (0.52, 0.5, 0.34), SKIN, n_sub=1, jit=0.08)            # kneecap
    k.rock(4, (0.0, 0.18, 0.62), (0.3, 0.26, 0.12), (246, 214, 180), n_sub=0, jit=0.05)  # highlight facet
    # tiny tie: knot + blade hanging below the kneecap
    k.add(SL._hull(('mknot',), [(-0.11, -0.28, 0.66), (0.11, -0.28, 0.66), (-0.07, -0.44, 0.68), (0.07, -0.44, 0.68),
                                (-0.1, -0.3, 0.56), (0.1, -0.3, 0.56), (0, -0.45, 0.58)]), I4, (24, 40, 110))
    k.add(SL._hull(('mblade',), [(-0.07, -0.44, 0.64), (0.07, -0.44, 0.64), (-0.17, -0.86, 0.56), (0.17, -0.86, 0.56),
                                 (0, -0.98, 0.55), (-0.07, -0.44, 0.58), (0.07, -0.44, 0.58), (0, -0.94, 0.5)]),
          I4, (34, 60, 150))
    for i in range(3):          # diagonal stripes on the blade
        y = -0.56 - i * 0.13
        k.cbox((0.26, 0.04, 0.03), (0.0, y, 0.6 - i * 0.012), (255, 200, 50), rot=(0, 0, 28), ch=0.01)
    # collar wings
    for s in (-1, 1):
        k.add(SL._hull(('mcol', s), [(0, -0.22, 0.62), (s * 0.3, -0.16, 0.56), (s * 0.16, -0.42, 0.62),
                                     (0, -0.22, 0.54), (s * 0.3, -0.16, 0.5)]), I4, (255, 255, 255))
    # floating confident brows over the kneecap (thick, angled: \ /  but smug-raised)
    for s in (-1, 1):
        k.cbox((0.36, 0.09, 0.06), (s * 0.2, 0.58, 0.78), INK, rot=(0, 0, -s * 14), ch=0.02)
    _C['knee'] = k.build()
    return _C['knee']


def photo_frame():
    x, y, z = MONT['phone']
    return trans(x + PHOTO_C[0], y + PHOTO_C[1], z + 0.12) @ scale_m(PHOTO_R, PHOTO_R, PHOTO_R)


def _pop_M(base, t, t0, dur=0.32):
    k = (t - t0) / dur
    if k <= 0:
        return None
    s = K.pop(min(1.0, k))
    return base @ scale_m(max(0.01, s), max(0.01, s), 1.0)


def phone_items(t=1.0, photo='knee', photo_items=None, chip_t=0.55, glare=True):
    if 'phone' not in _C:
        _C['phone'] = _phone_static()
    P = trans(*MONT['phone'])
    out = _apply(P, _C['phone'])
    def q(size, cx, cy, img, key, t0, z=0.04, emit=0.55, dur=0.32):
        M = _pop_M(P @ trans(cx, cy, z), t, t0, dur)
        if M is not None:
            out.append({'kind': 'quad', 'size': size, 'img': img, 'tex_key': ('mui', key), 'm': M, 'cast': False,
                        'unlit': True, 'emit': emit})
    # static chrome: status + app bar (always there) - top 160 px is UI-unsafe, so they sit high
    sw = SC_W
    q((sw, sw * 80 / 720), 0, _py(150), _status_img(), 'status', -1, z=0.03)
    q((sw, sw * 100 / 720), 0, _py(214), _appbar_img(), 'appbar', -1, z=0.03)
    # banner (pops from the top)
    bh = sw * 300 / 720
    q((sw, bh), 0, _py(268) - bh / 2, _banner_img(), 'banner', 0.0, z=0.035)
    # profile photo: white ring + sky-blue disc + content
    pt = t - 0.08
    if pt > 0:
        s = K.pop(min(1.0, pt / 0.34))
        PM = P @ trans(PHOTO_C[0], PHOTO_C[1], 0.05) @ scale_m(max(0.01, s), max(0.01, s), max(0.01, s))
        ring = SL._mi(frus_geo(20, PHOTO_R + 0.2, PHOTO_R + 0.2, 0.08), PM @ rot_x(90), (255, 255, 255))
        ring.update(emit=0.5)
        disc = SL._mi(frus_geo(20, PHOTO_R, PHOTO_R, 0.06), PM @ trans(0, 0, 0.04) @ rot_x(90), (150, 214, 255))
        disc.update(emit=0.45)
        out += [ring, disc]
        F = PM @ trans(0, 0, 0.08) @ scale_m(PHOTO_R, PHOTO_R, PHOTO_R)
        if photo == 'knee':
            out += _apply(F @ scale_m(1.15, 0.82, 1.0) @ trans(0, 0.02, 0), _knee_photo())
        if photo_items:
            out += _apply(F, photo_items)
        # "open to work"-style green arc -> generic online dot
        dot = SL._mi(frus_geo(12, 0.32, 0.32, 0.08), PM @ trans(PHOTO_R * 0.7, -PHOTO_R * 0.7, 0.2) @ rot_x(90),
                     (60, 210, 100))
        dot.update(emit=0.5)
        out.append(dot)
    q((sw * 0.96, sw * 0.96 * 140 / 720), 0, _py(818), _name_img(), 'name', 0.2, z=0.05)
    q((sw * 0.96, sw * 0.96 * 70 / 720), 0, _py(922), _title_img(), 'title', 0.28, z=0.05)
    if chip_t is not None:
        q((sw * 0.62, sw * 0.62 * 100 / 560), 0.0, _py(1030), _chip_img(), 'chip', chip_t, z=0.07, emit=0.7)
        if 0 <= t - chip_t < 0.3:         # pop sparkles around the chip
            u = (t - chip_t) / 0.3
            for i in range(8):
                a = 2 * math.pi * i / 8
                p = P @ np.array([math.cos(a) * (1.2 + 2.2 * u), _py(1030) + math.sin(a) * (0.5 + 1.2 * u),
                                  0.3, 1.0])
                out.append(sprite(p[:3], 0.7, (255, 220, 60), 1 - u, 'glow'))
    q((sw * 0.6, sw * 0.6 * 120 / 600), 0, _py(1440), _connect_img(), 'connect', 0.42, z=0.06)
    fh = sw * 1000 / 720
    q((sw, fh), 0, _py(1530) - fh / 2, _feed_img(), 'feed', 0.5, z=0.03, dur=0.2)
    q((sw, sw * 110 / 720), 0, -SC_H / 2 + sw * 55 / 720, _navbar_img(), 'nav', -1, z=0.065)
    if glare:
        out.append({'kind': 'quad', 'size': (2.2, 22), 'img': _glare_img(), 'tex_key': 'mglare',
                    'm': P @ trans(2.0, 0.0, 0.3) @ rot_z(-24), 'unlit': True, 'alpha': 0.16, 'blend': 'add',
                    'color': (255, 255, 255), 'cast': False})
    return out


def _glare_img():
    def f():
        a = np.zeros((16, 64, 4), np.uint8)
        x = np.linspace(-1, 1, 64)[None, :]
        a[..., :3] = 255
        a[..., 3] = ((1 - np.abs(x) ** 2) * 255).astype(np.uint8)
        return Image.fromarray(a, 'RGBA')
    return tex('mglare', f)


def phone_flash(u):
    if u < 0 or u > 0.18:
        return []
    k = 1 - u / 0.18
    return [{'kind': 'quad', 'size': (SC_W, SC_H), 'img': None, 'color': (255, 255, 255),
             'm': trans(*MONT['phone']) @ trans(0, 0, 0.5), 'unlit': True, 'alpha': 0.9 * k, 'blend': 'add',
             'cast': False}]


def phone_look():
    return {'sky': (255, 170, 90),
            'light': {'dir': (-0.3, -0.5, -1.0), 'ambient': 0.7, 'key': 0.4, 'color': (255, 250, 240),
                      'ambient_color': (255, 246, 236)},
            'post': {'bloom': 0.18, 'vignette': 0.18, 'saturation': 1.1}}


# ================================================================ (b) SUNRISE JOG
GRASS = (110, 196, 86)
GRASS_D = (84, 164, 70)
PATH = (236, 200, 150)
PATH_D = (210, 172, 124)


def _jog_static():
    k = Kit('jog')
    O = np.array(MONT['jog'])
    def P(x, y, z):
        return (O[0] + x, O[1] + y, O[2] + z)
    # ground: big faceted grass tiles with slight height variation (low-poly hills toward the horizon)
    r = rng(21, 1)
    k.item({'kind': 'box', 'size': (600, 0.4, 400), 'color': GRASS_D, 'bevel': False, 'm': trans(*P(0, -0.25, -150)),
            'cast': False})
    for i in range(14):       # rolling hills (squashed rocks) on the horizon
        x = -160 + i * 25 + r.uniform(-8, 8)
        z = -120 - r.uniform(0, 70)
        k.rock(40 + i, P(x, -4, z), (r.uniform(22, 40), r.uniform(9, 18), r.uniform(14, 24)),
               mix(GRASS, (70, 130, 90), r.uniform(0.2, 0.7)), cast=False)
    # path: a strip of chamfered slabs along X with gentle S-curve in z
    for i in range(-30, 31):
        x = i * 2.0
        zc = _path_z(x)
        k.cbox((2.25, 0.12, 3.4), P(x, 0.03, zc), PATH if i % 2 else PATH_D, rot=(_path_yaw(x), 0, 0), ch=0.04,
               cast=False)
    # edging stones
    for i in range(-60, 61):
        x = i * 1.0
        for s in (-1, 1):
            k.rock(i * 3 + s, P(x, 0.08, _path_z(x) + s * 1.9), (0.42, 0.18, 0.3), (220, 220, 210), cast=False)
    # trees: faceted cone / ball canopies on trunks; none between the cameras (z > 3) and the path
    def tree(x, z, h, kind, seed):
        k.strut(P(x, 0, z), P(x, h * 0.45, z), 0.28 * h / 7, (130, 84, 54), n=5)
        c = mix((60, 170, 80), (40, 130, 70), (seed % 5) / 5)
        if kind == 0:
            k.frus(7, h * 0.24, 0.02, h * 0.7, P(x, h * 0.68, z), c, rot=(seed * 20, 0, 0))
            k.frus(7, h * 0.18, 0.02, h * 0.5, P(x, h * 0.92, z), sh(c, 1.1), rot=(seed * 33, 0, 0))
        else:
            k.rock(seed, P(x, h * 0.72, z), (h * 0.28, h * 0.3, h * 0.28), c, n_sub=0, jit=0.1)
            k.rock(seed + 7, P(x + h * 0.1, h * 0.9, z - 0.3), (h * 0.18, h * 0.18, h * 0.18), sh(c, 1.12), n_sub=0)
    for i in range(26):
        x = -70 + i * 5.5 + r.uniform(-1.5, 1.5)
        if abs(x) < 3.5:        # keep the sun clear behind the runner's mark (x ~ 0)
            continue
        tree(x, _path_z(x) - r.uniform(7, 18), r.uniform(6, 10), int(r.integers(0, 2)), 60 + i)
    for i in range(10):
        x = -60 + i * 13 + r.uniform(-3, 3)
        if abs(x) < 7:
            continue
        tree(x, -r.uniform(30, 55), r.uniform(9, 14), int(r.integers(0, 2)), 100 + i)
    # bushes in front of the path (low, out of the way)
    for i in range(16):
        x = -60 + i * 8 + r.uniform(-2, 2)
        k.rock(140 + i, P(x, 0.5, _path_z(x) + r.uniform(4.0, 7.0)), (1.3, 0.9, 1.0), (70, 170, 80), n_sub=0)
        k.rock(170 + i, P(x + 0.5, 0.8, _path_z(x) + 5.0), (0.25, 0.25, 0.25), (255, 120, 150), n_sub=0)
    # lamp posts + benches on the far side
    for x in range(-56, 60, 14):
        if abs(x) < 5:
            continue
        zz = _path_z(x) - 2.6
        k.strut(P(x, 0, zz), P(x, 5.4, zz), 0.1, (50, 60, 70), n=6)
        k.frus(6, 0.32, 0.2, 0.6, P(x, 5.6, zz), (255, 236, 180), emit=0.6, cast=False)
        bx = x + 7
        bz = _path_z(bx) - 3.0
        k.cbox((3.0, 0.18, 0.8), P(bx, 1.3, bz), (200, 120, 60), ch=0.05)
        k.cbox((3.0, 0.8, 0.14), P(bx, 2.0, bz - 0.4), (200, 120, 60), ch=0.05)
        for sx in (-1.3, 1.3):
            k.cbox((0.12, 1.3, 0.7), P(bx + sx, 0.65, bz), (50, 60, 70), ch=0.03)
    # pond (flat faceted, sun-reflecting)
    k.frus(9, 9.0, 9.0, 0.05, P(24, 0.04, -24), (255, 170, 120), sq=0.45, cast=False, emit=0.35)
    # THE SUN: huge faceted disc on the horizon + rays + glow
    sp = P(0, 58, -300)
    k.frus(14, 46, 46, 1.0, sp, (255, 150, 40), rot=(0, 90, 0), emit=1.0, unlit=True, cast=False)
    k.frus(14, 36, 36, 1.0, (sp[0], sp[1], sp[2] + 1.0), (255, 196, 70), rot=(0, 90, 0), emit=1.0, unlit=True,
           cast=False)
    k.item(sprite((sp[0], sp[1], sp[2] + 4), 240, (255, 150, 70), 0.45, 'glow'))
    # low-poly clouds (flat pink slabs)
    for i in range(6):
        x = -150 + i * 60 + r.uniform(-15, 15)
        k.rock(200 + i, (O[0] + x, 60 + r.uniform(0, 30), O[2] - 260), (28, 5, 6), (255, 170, 170), cast=False,
               emit=0.5, unlit=True)
    return k.build()


def _path_z(x):
    return 1.2 * math.sin(x * 0.06)


def _path_yaw(x):
    return -math.degrees(math.atan(1.2 * 0.06 * math.cos(x * 0.06)))


def jog_items(t=0.0):
    if 'jog' not in _C:
        _C['jog'] = _jog_static()
    out = list(_C['jog'])
    O = MONT['jog']
    for i in range(5):        # birds flapping across the sun
        r = rng(230, i)
        x = O[0] - 60 + ((t * 6 + r.uniform(0, 120)) % 120)
        y = 30 + r.uniform(0, 14)
        z = O[2] - 160
        flap = math.sin(t * 12 + i) * 30
        for s in (-1, 1):
            M = trans(x, y, z) @ rot_z(s * flap) @ trans(s * 1.0, 0, 0)
            out.append(SL._mi(cbox_geo(2.0, 0.12, 0.6), M, (60, 40, 60)))
    return out


def jog_track(x):
    O = MONT['jog']
    z = O[2] + _path_z(x)
    return {'pos': (x + 1.5 + O[0], 3.4, z + 10.5), 'target': (x + O[0], 3.6, z - 4.0), 'fov': 46}


def jog_look():
    return {'sky': {'top': (110, 90, 200), 'horizon': (255, 170, 110), 'bottom': (255, 160, 120),
                    'glow': {'dir': (0, 0.07, -1), 'color': (255, 210, 140), 'size': 9, 'strength': 0.7}},
            'light': {'dir': (0.3, -0.6, -0.8), 'ambient': 0.66, 'key': 0.45, 'color': (255, 214, 160),
                      'ambient_color': (240, 210, 230)},
            'shadows': {'strength': 0.3, 'radius': 20, 'soft': 1.4, 'center': MONT['jog']},
            'fog': {'color': (255, 180, 140), 'start': 40, 'end': 260, 'max': 0.5},
            'post': {'bloom': 0.5, 'vignette': 0.26, 'grade': (255, 240, 222), 'saturation': 1.16}}


# ================================================================ (c) CAUTION TAPE
def _tape_img():
    def f():
        W, H = 1024, 96
        im = Image.new('RGBA', (W, H), c4((255, 255, 255)))
        d = ImageDraw.Draw(im)
        for i in range(-2, W // 48 + 3):
            x = i * 48
            d.polygon([(x, 0), (x + 24, 0), (x + 24 + 40, H), (x + 40, H)], fill=c4((228, 30, 40)))
        for i in range(3):
            cx = W * (i + 0.5) / 3
            d.rectangle((cx - 150, 14, cx + 150, H - 14), fill=c4((255, 255, 255)))
            d.text((cx, H / 2 + 2), 'KEEP OUT', font=font(58), fill=c4((210, 20, 30)), anchor='mm')
        d.rectangle((0, 0, W, 6), fill=c4((200, 20, 30)))
        d.rectangle((0, H - 6, W, H), fill=c4((200, 20, 30)))
        return im
    return tex('mtape', f)


POST_X = 1.9


def _tape_static():
    k = Kit('tape')
    O = np.array(MONT['tape'])
    def P(x, y, z):
        return (O[0] + x, O[1] + y, O[2] + z)
    # plain pale hallway: mint wall + darker skirting, grey-blue tiled floor, a door and an exit-style green sign
    k.item({'kind': 'box', 'size': (30, 0.2, 20), 'color': (190, 196, 210), 'bevel': False, 'm': trans(*P(0, -0.1, 0)),
            'cast': False})
    for i in range(-7, 8):     # floor tile joints
        k.cbox((0.05, 0.02, 20), P(i * 2.0, 0.01, 0), (170, 176, 190), ch=0.01, cast=False)
    k.cbox((30, 9, 0.4), P(0, 4.5, -4.0), (190, 232, 214), ch=0.05, cast=False)
    k.cbox((30, 0.6, 0.5), P(0, 0.3, -3.9), (90, 150, 140), ch=0.05, cast=False)
    k.cbox((30, 0.25, 0.5), P(0, 3.2, -3.85), (255, 255, 255), ch=0.05, cast=False)
    k.cbox((2.6, 6.0, 0.2), P(-5.0, 3.0, -3.75), (90, 120, 170), ch=0.06)
    k.cbox((0.5, 0.14, 0.2), P(-4.0, 3.0, -3.6), (220, 220, 230), ch=0.03)
    k.cbox((1.8, 0.7, 0.15), P(4.0, 6.6, -3.75), (40, 180, 90), ch=0.04, emit=0.8)
    k.cbox((0.7, 0.3, 0.06), P(4.0, 6.6, -3.66), (255, 255, 255), ch=0.02, emit=0.8)
    # posts: striped bollards on weighted bases
    for s in (-1, 1):
        x = s * POST_X
        k.frus(8, 0.42, 0.48, 0.24, P(x, 0.12, 0), (60, 60, 70))
        for j in range(6):
            k.frus(8, 0.12, 0.12, 0.5, P(x, 0.49 + j * 0.5, 0), (228, 30, 40) if j % 2 == 0 else (255, 255, 255))
        k.frus(8, 0.16, 0.08, 0.2, P(x, 3.34, 0), (60, 60, 70))
    return k.build()


def _tape_strand(a, b, y_sag, t, seed, width=0.32):
    """Tape strand from a to b (world): ~10 textured segments, sag + flutter twist."""
    out = []
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = 10
    img = _tape_img()
    pts = []
    for i in range(n + 1):
        u = i / n
        p = a + (b - a) * u
        p[1] -= y_sag * 4 * u * (1 - u)
        p[2] += 0.06 * math.sin(t * 7.0 + u * 9 + seed) * 4 * u * (1 - u)
        pts.append(p)
    acc = 0.0
    for i in range(n):
        p0, p1 = pts[i], pts[i + 1]
        c = (p0 + p1) / 2
        d = p1 - p0
        L = float(np.linalg.norm(d))
        ang = math.degrees(math.atan2(d[1], d[0]))
        tw = 9 * math.sin(t * 9.0 + i * 0.8 + seed)
        M = trans(*c) @ rot_z(ang) @ rot_x(tw)
        cw = int(round(L / width * 96 / 16.0)) * 16          # crop width in texture px (keeps the aspect)
        x0 = (int(acc / width * 96 + seed * 200) // 16 * 16) % (1024 - cw)
        acc += L
        piece = tex(('mtapeseg', x0, cw), lambda x0=x0, cw=cw: img.crop((x0, 0, x0 + cw, 96)))
        out.append({'kind': 'quad', 'size': (L * 1.02, width), 'img': piece, 'tex_key': ('mtapeseg', x0, cw),
                    'm': M, 'cast': True, 'emit': 0.15})
        out.append({'kind': 'quad', 'size': (L * 1.02, width), 'img': None, 'color': (226, 40, 46),
                    'm': M @ trans(0, 0, -0.015) @ rot_y(180), 'cast': False})
    return out


def tape_items(t=0.0):
    if 'tape' not in _C:
        _C['tape'] = _tape_static()
    out = list(_C['tape'])
    O = np.array(MONT['tape'])
    out += _tape_strand(O + (-POST_X, 2.25, 0.15), O + (POST_X, 2.25, 0.15), 0.12, t, 1)
    out += _tape_strand(O + (-POST_X, 0.62, 0.15), O + (POST_X, 0.62, 0.15), 0.08, t, 2)
    out += _tape_strand(O + (-POST_X, 3.05, 0.2), O + (POST_X * 0.25, 1.75, 0.25), 0.05, t, 3, width=0.28)
    return out


def tape_look():
    return {'sky': (200, 230, 220),
            'light': {'dir': (0.3, -1.0, -0.5), 'ambient': 0.66, 'key': 0.44, 'color': (255, 250, 240),
                      'ambient_color': (236, 246, 255)},
            'shadows': {'strength': 0.34, 'radius': 8, 'soft': 1.2, 'center': MONT['tape']},
            'post': {'bloom': 0.25, 'vignette': 0.3, 'grade': (240, 248, 255), 'saturation': 1.08}}


# ================================================================ (d) THURSDAY CALENDAR
DAYS = [('MONDAY', 11, (60, 120, 230)), ('TUESDAY', 12, (60, 120, 230)), ('WEDNESDAY', 13, (60, 120, 230)),
        ('THURSDAY', 14, (230, 40, 50))]
CW, CH = 5.6, 6.6


def _page_img(i):
    name, num, col = DAYS[i]
    def f():
        W, H = 560, 660
        im = Image.new('RGBA', (W, H), c4((255, 255, 250)))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, W, 170), fill=c4(col))
        d.text((W / 2, 92), name, font=fit_font(d, name, W * 0.88, 110), fill=c4((255, 255, 255)), anchor='mm')
        d.text((W / 2, 420), str(num), font=font(300), fill=c4(INK), anchor='mm')
        d.rectangle((0, 0, W - 1, H - 1), outline=c4((210, 206, 196)), width=6)
        if name == 'THURSDAY':
            d.ellipse((W / 2 - 180, 260, W / 2 + 180, 580), outline=c4((230, 40, 50)), width=14)
        return im
    return tex(('mpage', i), f)


def _cal_static():
    k = Kit('cal')
    O = np.array(MONT['cal'])
    def P(x, y, z):
        return (O[0] + x, O[1] + y, O[2] + z)
    # wall (warm, with a subtle stripe) + calendar backing board + binder rings
    k.cbox((40, 30, 0.4), P(0, 4, -0.6), (255, 214, 120), ch=0.05, cast=False)
    for i in range(-8, 9):
        k.cbox((1.0, 30, 0.1), P(i * 2.4, 4, -0.38), (255, 196, 100), ch=0.02, cast=False)
    k.cbox((CW + 0.5, CH + 1.2, 0.2), P(0, -0.3, -0.25), (60, 64, 80), ch=0.08)
    k.cbox((CW + 0.6, 0.9, 0.4), P(0, CH / 2 + 0.15, -0.1), (40, 42, 54), ch=0.1)
    for x in (-1.8, -0.6, 0.6, 1.8):
        k.frus(8, 0.16, 0.16, 0.2, P(x, CH / 2 + 0.15, 0.3), (200, 204, 214), rot=(0, 90, 0))
    k.strut(P(0, CH / 2 + 0.6, -0.2), P(0, CH / 2 + 1.6, -0.35), 0.05, (60, 60, 70), n=4)
    k.rock(1, P(0, CH / 2 + 1.6, -0.35), (0.18, 0.18, 0.18), (200, 204, 214))
    return k.build()


def calendar_items(t=1.0, rate=10.0):
    if 'cal' not in _C:
        _C['cal'] = _cal_static()
    out = list(_C['cal'])
    O = np.array(MONT['cal'])
    top = O + np.array([0, CH / 2 - 0.2, 0.05])
    dt = 1.0 / rate
    # THURSDAY: the bottom of the stack, lands with a pop after the last page has gone
    t_thu = 3 * dt
    s = 1.0 if t >= t_thu + 0.3 else (0.94 + 0.06 * K.pop(cl((t - t_thu) / 0.3)) if t >= t_thu else 0.94)
    M = trans(*top) @ scale_m(s, s, 1) @ trans(0, -CH / 2 + 0.2, 0.0)
    out.append({'kind': 'quad', 'size': (CW, CH), 'img': _page_img(3), 'tex_key': ('mpage', 3), 'm': M,
                'cast': False, 'emit': 0.15})
    if t >= t_thu and t < t_thu + 0.25:
        u = (t - t_thu) / 0.25
        for i in range(10):
            a = 2 * math.pi * i / 10
            p = O + np.array([math.cos(a) * (3.2 + 2 * u), math.sin(a) * (3.6 + 2 * u), 0.5])
            out.append(sprite(p, 0.8, (255, 255, 200), 1 - u, 'glow'))
    # pages still on the stack (MON on top) or flying off: page i tears at i*dt
    for i in (2, 1, 0):
        u = t - i * dt
        z = 0.05 + (3 - i) * 0.02
        if u < 0:
            M = trans(*(top + (0, 0, z))) @ trans(0, -CH / 2 + 0.2, 0)
        else:
            # flip up and over the binding, flying toward the camera / up-left, tumbling
            ang = min(200.0, u * 1400.0)
            fly = max(0.0, u - 0.05)
            if fly > 0.6:
                continue
            M = (trans(*(top + (-9 * fly * (1 + i * 0.3), 6 * fly + 3 * fly * fly, z + 10 * fly))) @
                 rot_z(-60 * fly * (i + 1)) @ rot_x(-ang) @ trans(0, -CH / 2 + 0.2, 0))
        out.append({'kind': 'quad', 'size': (CW, CH), 'img': _page_img(i), 'tex_key': ('mpage', i), 'm': M,
                    'cast': False, 'emit': 0.15})
        if u >= 0:
            out.append({'kind': 'quad', 'size': (CW, CH), 'img': None, 'color': (236, 232, 222),
                        'm': M @ trans(0, 0, -0.02) @ rot_y(180), 'cast': False})
    return out


def cal_look():
    return {'sky': (255, 214, 120),
            'light': {'dir': (0.3, -0.7, -1.0), 'ambient': 0.72, 'key': 0.36, 'color': (255, 248, 236),
                      'ambient_color': (255, 244, 230)},
            'post': {'bloom': 0.2, 'vignette': 0.3, 'saturation': 1.12}}


# ================================================================ landmarks / cameras
_ph = MONT['phone']
_jg = MONT['jog']
_tp = MONT['tape']
_cl = MONT['cal']
MONT.update({
    'photo': (_ph[0] + PHOTO_C[0], _ph[1] + PHOTO_C[1], _ph[2] + 0.2), 'photo_r': PHOTO_R,
    'jog_path': ((_jg[0] - 40.0, 0.0, _jg[2]), (_jg[0] + 40.0, 0.0, _jg[2])),
    'jog_sun': (_jg[0], 58.0, _jg[2] - 300.0),
    'tape_leg': (_tp[0], 0.0, _tp[2] - 1.4), 'tape_leg_yaw': 0.0,
    'tape_posts': ((_tp[0] - POST_X, 0.0, _tp[2]), (_tp[0] + POST_X, 0.0, _tp[2])),
    'cal_center': (_cl[0], _cl[1], _cl[2]),
})
CAMS = {
    'phone': {'pos': (_ph[0], _ph[1], _ph[2] + 20.0), 'target': (_ph[0], _ph[1], _ph[2]), 'fov': 40},   # _py() assumes this
    'phone_tilt': {'pos': (_ph[0] + 3.0, _ph[1] - 2.0, _ph[2] + 19.4), 'target': (_ph[0], _ph[1] + 0.4, _ph[2]),
                   'fov': 41, 'roll': -4},
    'jog_side': jog_track(0.0),
    'jog_low': {'pos': (_jg[0] + 7.0, 1.2, _jg[2] + 6.0), 'target': (_jg[0] - 1.0, 3.6, _jg[2] - 3.0), 'fov': 56},
    'tape': {'pos': (_tp[0] + 0.3, 1.9, _tp[2] + 6.2), 'target': (_tp[0], 1.25, _tp[2] - 1.4), 'fov': 36},
    'tape_wide': {'pos': (_tp[0] + 1.8, 3.4, _tp[2] + 11.0), 'target': (_tp[0], 2.0, _tp[2] - 1.0), 'fov': 44},
    'cal': {'pos': (_cl[0], _cl[1] - 1.7, _cl[2] + 16.5), 'target': (_cl[0], _cl[1] - 1.7, _cl[2]), 'fov': 40},
}


if __name__ == '__main__':
    import time
    for name, fn in (('phone', lambda: phone_items(1.0)), ('jog', lambda: jog_items(0.3)),
                     ('tape', lambda: tape_items(0.3)), ('cal', lambda: calendar_items(1.0))):
        t0 = time.time()
        a = fn()
        print(name, len(a), f'{time.time() - t0:.2f}s')
