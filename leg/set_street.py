"""set_street.py - LEG film: the sunny CITY STREET (S04 drag / curb bonk / sprint) and the CAFE interior (S04 b4).
Low-poly toy look matching ref/style_ref_character.png: brick + cream-stone shopfronts with striped awnings
(set_city.building), boxy toy cars, faceted trees; faceted kit (set_launch) for the curb, café interior and props.
No real logos / brands: the shop is just "CAFE" with a generic cup icon.

CONTRACT
    street_items(t=0.0, near=None, radius=None) -> [items]   fresh list: cached street (near/far sidewalks, a TALL
            toy CURB (top y 0.45, face at z 0), asphalt with white edge lines + dashed white lane lines + double
            yellow centre line, crosswalk, manhole, ~34 buildings (2-5 storeys), the CAFE storefront (x 96..110,
            red/white awning, "CAFE" sign, blade sign with a cup, sidewalk tables + umbrellas, A-frame sign), lamp
            posts, trees, hydrants, bins, benches, parked cars on the far side).  near=(x, z) + radius culls by xz
            distance (cheap speed-up for close cams; default = everything, ~900 items).
    track_pos(s, lane=None) -> (x, 0, z)   point s units along the TRACK (the drag path: road gutter lane along +X,
            z = STREET['track_z']), s=0 at STREET['track_x0'] (x -40), s=136 = in front of the café door.
    track_cam(x, dist=12.0, height=4.5, angle=45.0, lead=-2.0, fov=50.0, look_y=-0.6) -> cam   side tracking cam
            on the road side looking at the subject at x (camera ahead by angle deg -> a 3/4 side view that
            foreshortens the dragged body; angle 0 = pure side; lead<0 centres the frame behind the leg on the
            dragged torso; look_y below the ground lifts the subjects above the caption band). Shift x every frame for the tracking shot; buildings + curb + sidewalk fill behind.
    sprint_cam(x, dist=10.0, height=1.6, side=2.6, fov=58, look_y=1.0) -> cam   low front cam AHEAD of the runner (who runs +X)
            looking back at him; the street vanishes behind.
    curb_cam(x=None) -> cam   low cam at curb level beside the bonk point (default STREET['bonk']).
    dust_puff(pos, tau, scale=1.0, seed=0, color=..., n=7) -> [items]   (from set_bath) faceted dust burst for the
            head bonks: pos = the hit point (e.g. on STREET['bonk']), tau = s since the hit.  scrape_dust(t, pos)
            = a continuous small trail for the face scrape (pure function of t).
    cafe_items(t=0.0, door=0.0, t_bell=None) -> [items]   the CAFE INTERIOR (separate room at z ~ -300): counter
            with a white top + orange slat front, pastry case (croissants, donuts, cupcakes), register + tip jar,
            back counter with the big red espresso machine + grinder + cups, menu board (generic text), pendant
            lamps, big street window, door on the left wall (door 0..1 swings in) with a little brass BELL that
            swings after t_bell (time of the ring, same clock as t).
    card_items(k=0.0, rot=0.0) -> [items]   the blocky white business card at fraction k along CAFE['card_slide'].
    street_look(center=None, radius=34, strength=None), cafe_look(center=None, radius=16, strength=None)
    STREET, CAFE landmarks; CAMS: track, curb, sprint, street_wide, storefront, cafe_counter, cafe_card,
          cafe_door, cafe_wide.

STREET LAYOUT (Y up, road y 0, avatar 5.3 tall)
    Road along X (x -80..160), z 0..14.  NEAR sidewalk z -6..0 (top y 0.45), CURB = the light stone band at
    z -0.5..0 (its edge at z 0, height 0.45 above the asphalt).  Near building fronts z -6 facing +Z.
    FAR curb z 14, far sidewalk z 14..20, far building fronts z 20 facing -Z.
    Track (drag lane) z 1.6 on the asphalt next to the near curb; STREET['bonk'] = (30, 0.45, 0) on the curb
    edge (the head hits it); lamp posts every 16 units on the near sidewalk at z -0.9 (arm over the road).
    CAFE storefront near side x 96..110 (door x ~107.4); the café tables are on the sidewalk x 98..104.
CAFE LAYOUT (room x -10..10, z -310 (back wall) .. -292 (front, OPEN), ceiling 10)
    Front counter x -7..7, z -305.2..-303.6, top y 2.5 (CAFE['counter_top']); pastry case on its left
    (x -6.4..-2.6), register x 4.6.  Barista behind at CAFE['barista'] (0.6, 0, -306.7) yaw 0 (faces +Z).
    Customer / leg spot CAFE['customer'] (0, 0, -301.8) yaw 180.  Milo slumped at CAFE['milo_floor'].
    Card slides on the counter top from CAFE['card_slide'][0] (front edge) to [1] (in front of the barista).
    Espresso machine on the back counter (x 3.6, top y 2.6, z -308.8), menu board on the back wall (y 6..9).
    Door in the LEFT wall x -10 at z -296 (CAFE['door']), bell CAFE['bell'] just inside above it.
RECIPES
    S04 b1 track:  x = track_pos(s)[0]; items = street_items(t) + leg/milo; {'cam': track_cam(x), **street_look(center=(x,0,1.6))}
    S04 b2 bonk:   head hits STREET['bonk']; items += dust_puff(STREET['bonk'], t - t_hit); cam CAMS['curb'].
    S04 b3 sprint: cam sprint_cam(x) (x = runner x, moving +X).
    S04 b4 cafe:   cafe_items(t, door=1, t_bell=tb) + card_items(k) + barista ('p2' toon style etc. at
                   CAFE['barista']) + leg at CAFE['customer']; cam CAMS['cafe_counter'] / 'cafe_card'; cafe_look().
CAVEATS
    Buildings are set_city.building() pieces lifted onto the 0.45 sidewalk (cached); signs are generic.
    Café room front is open (z -292): keep café cams at z < -284.  The café is far from the street: never
    mix the two in one frame.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from engine import mat_trs, trans, rot_x, rot_y, rot_z, scale_m
import set_launch as SL
import set_city as CY
import props_ss as PS
import props as P
from set_gas import Bucket, _text_img, _font
from set_bath import dust_puff, ring_geo, oval_geo, _ballistic, _rng, _mix, _sh, _cl, _ss, _c4

I4 = np.eye(4)
G = SL.G
cbox_geo, frus_geo, rock_geo, _hull, sprite = SL.cbox_geo, SL.frus_geo, SL.rock_geo, SL._hull, SL.sprite

# ---------------------------------------------------------------- dimensions
SX0, SX1 = -80.0, 160.0
SW = 0.45                       # sidewalk / curb top
NEAR_F, FAR_F = -6.0, 20.0      # building fronts
ROAD0, ROAD1 = 0.0, 14.0
TRACK_Z = 1.6
CAFE_X0, CAFE_X1 = 96.0, 110.0

ASPH = (84, 88, 104)
CONC = (222, 216, 204)
CURB_C = (240, 238, 232)
CURB_D = (196, 192, 186)
WHITE = (250, 250, 246)
YEL = (255, 206, 50)

_C = {}
_TEX = {}


def _tex(key, fn):
    if key not in _TEX:
        _TEX[key] = fn()
    return _TEX[key]


# ================================================================ textures
def _road_img():
    def f():
        L = SX1 - SX0
        ppu = 14
        Wp, Hp = int(L * ppu), int((ROAD1 - ROAD0) * 20)
        py = Hp / (ROAD1 - ROAD0)
        im = Image.new('RGBA', (Wp, Hp), _c4(ASPH))
        d = ImageDraw.Draw(im)
        r = _rng(8, 8)
        for _ in range(900):                                    # asphalt patches (faceted feel)
            x, y = r.uniform(0, Wp), r.uniform(0, Hp)
            s = r.uniform(4, 18)
            c = _mix(ASPH, (60, 64, 78) if r.random() < 0.5 else (104, 108, 122), r.uniform(0.3, 0.7))
            d.polygon([(x, y - s), (x + s * 1.3, y), (x + s * 0.2, y + s * 0.8), (x - s, y + s * 0.2)], fill=_c4(c))
        d.rectangle((0, 0, Wp, int(0.5 * py)), fill=_c4((70, 72, 86)))           # gutter (near)
        d.rectangle((0, Hp - int(0.5 * py), Wp, Hp), fill=_c4((70, 72, 86)))     # gutter (far)
        for z in (1.0 + 0.15, ROAD1 - 1.0 - 0.15):                                # solid white edge lines
            d.rectangle((0, (z - 0.15) * py, Wp, (z + 0.15) * py), fill=_c4(WHITE))
        for z in (6.75, 7.25):                                                    # double yellow centre
            d.rectangle((0, (z - 0.13) * py, Wp, (z + 0.13) * py), fill=_c4(YEL))
        for z in (4.0, 10.0):                                                     # dashed white lanes
            x = 0.0
            while x < L:
                d.rectangle((x * ppu, (z - 0.13) * py, (x + 3.0) * ppu, (z + 0.13) * py), fill=_c4(WHITE))
                x += 7.0
        return im
    return _tex('sroad', f)


def _walk_img(width, key):
    def f():
        L = SX1 - SX0
        ppu = 12
        Wp, Hp = int(L * ppu), int(width * ppu)
        im = Image.new('RGBA', (Wp, Hp), _c4(CONC))
        d = ImageDraw.Draw(im)
        r = _rng(9, int(width * 10))
        tile = 3.0
        for i in range(int(L / tile) + 1):
            for j in range(int(width / tile) + 1):
                c = _mix(CONC, (206, 198, 186), r.uniform(0, 0.6))
                d.rectangle((i * tile * ppu + 2, j * tile * ppu + 2, (i + 1) * tile * ppu - 2, (j + 1) * tile * ppu - 2),
                            fill=_c4(c))
        return im
    return _tex(key, f)


def _crosswalk_img():
    def f():
        im = Image.new('RGBA', (256, 128), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for i in range(7):
            y = 6 + i * 17
            d.rectangle((0, y, 256, y + 10), fill=_c4(WHITE))
        return im
    return _tex('sxwalk', f)


def _menu_img():
    def f():
        W, H = 700, 340
        im = Image.new('RGBA', (W, H), _c4((40, 50, 48)))
        d = ImageDraw.Draw(im)
        d.rectangle((6, 6, W - 7, H - 7), outline=_c4((200, 150, 90)), width=10)
        d.text((W / 2, 46), 'MENU', font=_font(54), fill=_c4((255, 220, 120)), anchor='mm')
        rows = [('ESPRESSO', '3'), ('DOUBLE', '4'), ('LATTE', '5'), ('QUAD SHOT', '9'), ('CROISSANT', '3')]
        fn = _font(34)
        for i, (a, b) in enumerate(rows):
            y = 104 + i * 46
            d.text((60, y), a, font=fn, fill=_c4((250, 250, 240)), anchor='lm')
            d.text((W - 60, y), '$' + b, font=fn, fill=_c4((140, 230, 200)), anchor='rm')
            d.line((60 + d.textlength(a, font=fn) + 14, y + 8, W - 120, y + 8), fill=_c4((120, 130, 126)), width=3)
        return im
    return _tex('smenu', f)


def _cup_sign_img():
    def f():
        N = 256
        im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse((6, 6, N - 6, N - 6), fill=_c4((40, 120, 90)), outline=_c4(WHITE), width=10)
        d.rounded_rectangle((70, 100, 170, 190), 18, fill=_c4(WHITE))
        d.ellipse((150, 116, 200, 166), outline=_c4(WHITE), width=12)
        for x in (95, 120, 145):
            d.arc((x - 12, 40, x + 12, 95), 250, 110, fill=_c4(WHITE), width=7)
        return im
    return _tex('scupsign', f)


def _window_img():
    """Café street window: bright sunny street outside (blurred toy shapes)."""
    def f():
        W, H = 384, 256
        im = Image.new('RGBA', (W, H))
        d = ImageDraw.Draw(im)
        for y in range(H):
            d.line((0, y, W, y), fill=_c4(_mix((120, 190, 255), (220, 240, 255), y / H)))
        cols = [(214, 92, 70), (240, 220, 180), (110, 170, 230), (250, 200, 90)]
        x = -20
        i = 0
        while x < W:
            w = 70 + (i * 37) % 50
            h = 120 + (i * 53) % 90
            d.rectangle((x, H - h, x + w, H), fill=_c4(cols[i % 4]))
            for yy in range(H - h + 14, H - 40, 26):
                for xx in range(x + 10, x + w - 14, 22):
                    d.rectangle((xx, yy, xx + 12, yy + 14), fill=_c4((200, 230, 255)))
            x += w + 6
            i += 1
        d.rectangle((0, H - 34, W, H), fill=_c4((200, 196, 186)))
        d.polygon([(0, 0), (60, 0), (0, 90)], fill=(255, 255, 255, 120))
        d.polygon([(130, 0), (170, 0), (40, H), (0, H)], fill=(255, 255, 255, 70))
        return im
    return _tex('scwin', f)


def _plank_img(w, d_, key):
    def f():
        ppu = 24
        Wp, Hp = int(w * ppu), int(d_ * ppu)
        im = Image.new('RGBA', (Wp, Hp), _c4((196, 136, 82)))
        dr = ImageDraw.Draw(im)
        r = _rng(12, 3)
        pw = int(1.0 * ppu)
        for j in range(0, Hp, pw):
            off = r.uniform(0, 6)
            x = -off * ppu
            while x < Wp:
                L = r.uniform(4, 8) * ppu
                c = _mix((206, 146, 88), (170, 112, 64), r.uniform(0, 1))
                dr.rectangle((x + 2, j + 2, x + L - 2, j + pw - 2), fill=_c4(c))
                x += L
        return im
    return _tex(key, f)


# ================================================================ street pieces
def _lift(items, y):
    T = trans(0, y, 0)
    for it in items:
        if it.get('m') is not None:
            it['m'] = T @ np.asarray(it['m'], float)
        elif 'pos' in it:
            p = it['pos']
            it['pos'] = (p[0], p[1] + y, p[2])
    return items


def _ground(out):
    g = G(items=out)
    L = SX1 - SX0
    xc = (SX0 + SX1) / 2
    g.box((L, 0.4, ROAD1 - ROAD0), (xc, -0.2, (ROAD0 + ROAD1) / 2), ASPH, cast=False)
    out.append({'kind': 'quad', 'size': (L, ROAD1 - ROAD0), 'img': _road_img(), 'tex_key': ('sroad',),
                'm': trans(xc, 0.005, (ROAD0 + ROAD1) / 2) @ rot_x(-90), 'cast': False})
    for (z0, z1, key) in ((NEAR_F - 14, ROAD0 - 0.5, 'swn'), (ROAD1 + 0.5, FAR_F + 14, 'swf')):
        g.box((L, SW + 0.2, z1 - z0), (xc, SW / 2 - 0.1, (z0 + z1) / 2), CONC, cast=False)
        out.append({'kind': 'quad', 'size': (L, z1 - z0), 'img': _walk_img(z1 - z0, key), 'tex_key': (key,),
                    'm': trans(xc, SW + 0.004, (z0 + z1) / 2) @ rot_x(-90), 'cast': False})
    # the hero CURB: chamfered stone blocks along the edges (light, so the bonk reads)
    B = Bucket(('scurb',), (xc, 0, 0))
    for zc, zf in ((ROAD0 - 0.25, ROAD0), (ROAD1 + 0.25, ROAD1)):
        x = SX0
        i = 0
        while x < SX1:
            B.cbox(I4, (2.96, SW + 0.02, 0.56), (x + 1.5, (SW + 0.02) / 2 - 0.01, zc), CURB_C if i % 2 else _sh(CURB_C, 0.96),
                   ch=0.09)
            x += 3.0
            i += 1
    B.emit(out, cast=False)
    # crosswalk + manholes
    out.append({'kind': 'quad', 'size': (12.0, 5.0), 'img': _crosswalk_img(), 'tex_key': ('sxwalk',),
                'm': trans(62.0, 0.012, 7.0) @ rot_y(90) @ rot_x(-90), 'cast': False})
    for x in (14.0, 52.0, 88.0):
        g.mesh(frus_geo(10, 0.9, 0.9, 0.04), (x, 0.02, 4.8), (66, 66, 76), cast=False)
        g.mesh(frus_geo(10, 0.7, 0.7, 0.045), (x, 0.025, 4.8), (96, 96, 106), cast=False)


def _buildings(out):
    r = _rng(31, 1)
    kinds = ['brick', 'stone', 'brick2', 'stone_b', 'brick_or', 'stone_p', 'brick_dark', 'stone_g']
    shops = [dict(text='BOOKS', bg=(40, 90, 170), fg=(255, 255, 255), awn=((40, 90, 170), (255, 255, 255))),
             dict(text='FLOWERS', bg=(220, 70, 130), fg=(255, 255, 255), awn=((220, 70, 130), (255, 255, 255))),
             dict(text='BAKERY', bg=(230, 60, 50), fg=(255, 240, 200), awn=((230, 60, 50), (255, 255, 255))),
             dict(text='LAUNDRY', bg=(60, 170, 200), fg=(255, 255, 255), awn=((60, 170, 200), (255, 255, 255))),
             dict(text='GROCERY', bg=(60, 160, 80), fg=(255, 255, 255), awn=((60, 160, 80), (255, 240, 120))),
             dict(text='SHOES', bg=(250, 190, 40), fg=(60, 40, 30), awn=((250, 190, 40), (255, 255, 255))),
             dict(text='PIZZA', bg=(220, 60, 40), fg=(255, 230, 120), awn=((40, 150, 70), (255, 255, 255))),
             dict(text='TOYS', bg=(130, 80, 200), fg=(255, 255, 255), awn=((130, 80, 200), (255, 220, 80)))]
    for side, front, facing in ((0, NEAR_F, 1), (1, FAR_F, -1)):
        x = SX0
        i = 0
        while x < SX1 - 6:
            w = float(r.choice([10.0, 12.0, 13.0, 14.0, 16.0]))
            if side == 0 and x < CAFE_X1 and x + w > CAFE_X0:   # leave the café lot
                x = CAFE_X1
                continue
            fl = int(r.integers(2, 6))
            kind = kinds[(i * 3 + side) % len(kinds)]
            shop = shops[(i + side * 3) % len(shops)] if r.random() < 0.7 else None
            tmp = []
            CY.building(tmp, x, x + w, front, facing, fl, kind, shop=shop, seed=200 + side * 100 + i)
            out.extend(_lift(tmp, SW))
            x += w
            i += 1
    # the CAFE
    tmp = []
    CY.building(tmp, CAFE_X0, CAFE_X1, NEAR_F, 1, 3, 'stone_p', seed=777,
                shop=dict(text='CAFE', bg=(40, 120, 90), fg=(255, 255, 255), awn=((220, 50, 50), (255, 255, 255)),
                          frame=(40, 90, 70)))
    out.extend(_lift(tmp, SW))
    g = G(items=out)
    # blade sign with the cup icon
    bx = CAFE_X0 + 0.6
    g.strut((bx, SW + 7.2, NEAR_F + 0.1), (bx, SW + 7.2, NEAR_F + 2.4), 0.06, (40, 40, 46), n=5)
    g.mesh(frus_geo(14, 1.0, 1.0, 0.16), (bx, SW + 6.3, NEAR_F + 1.5), (40, 120, 90), rot=(90, 90, 0))
    for s in (1, -1):
        out.append({'kind': 'quad', 'size': (1.9, 1.9), 'img': _cup_sign_img(), 'tex_key': ('scupsign',),
                    'm': trans(bx + s * 0.09, SW + 6.3, NEAR_F + 1.5) @ rot_y(90 * s), 'cast': False})
    # sidewalk tables + umbrellas
    for k, tx in enumerate((98.5, 103.0)):
        tz = -3.2
        g.strut((tx, SW, tz), (tx, SW + 2.2, tz), 0.08, (50, 50, 56), n=6)
        g.mesh(frus_geo(10, 0.9, 0.9, 0.12), (tx, SW + 2.25, tz), WHITE)
        g.strut((tx, SW + 2.3, tz), (tx, SW + 4.3, tz), 0.06, (230, 230, 230), n=6)
        for j in range(8):
            g.mesh(frus_geo(3, 0.0, 1.0, 1.0), M=trans(tx, SW + 4.1, tz) @ rot_y(j * 45) @ trans(0, -0.1, 0.9)
                   @ rot_x(66) @ scale_m(0.85, 1.7, 0.1), color=(220, 50, 50) if (j + k) % 2 else WHITE)
        for dx in (-1.6, 1.6):
            g.cbox((1.0, 0.12, 1.0), (tx + dx, SW + 1.5, tz), (40, 120, 90), ch=0.04)
            g.cbox((1.0, 1.3, 0.12), (tx + dx * 1.3, SW + 2.15, tz), (40, 120, 90), ch=0.04, rot=(90, 0, 0))
            for ex in (-0.4, 0.4):
                g.strut((tx + dx + ex, SW, tz - 0.4), (tx + dx + ex, SW + 1.45, tz - 0.4), 0.04, (50, 50, 56), n=4)
                g.strut((tx + dx + ex, SW, tz + 0.4), (tx + dx + ex, SW + 1.45, tz + 0.4), 0.04, (50, 50, 56), n=4)
    # A-frame chalk sign
    ax = 105.0
    for s in (1, -1):
        g.cbox((1.3, 2.0, 0.1), (ax, SW + 1.0, -1.4 + s * 0.3), (40, 50, 48), ch=0.04, rot=(0, s * 14, 0))
    out.append({'kind': 'quad', 'size': (1.1, 1.1), 'img': _text_img(('sframe',), 256, 256, 'COFFEE', (40, 50, 48),
                (255, 230, 140), size=56), 'tex_key': ('sframe',),
                'm': trans(ax, SW + 1.0, -1.4 + 0.33) @ rot_x(14), 'cast': False})


def _furniture(out):
    g = G(items=out)
    for x in np.arange(SX0 + 8, SX1, 16.0):
        out.extend(PS.prop('streetlight', pos=(float(x), SW, -0.9), rot=(-90, 0, 0), lit=0.0))
        out.extend(PS.prop('streetlight', pos=(float(x) + 8, SW, 14.9), rot=(90, 0, 0), lit=0.0))
    for i, x in enumerate(np.arange(SX0 + 16, SX1, 16.0)):
        if CAFE_X0 - 2 < x < CAFE_X1 + 2:
            continue
        tmp = []
        CY.city_tree(tmp, float(x), -1.8, s=0.9, v=i, y0=SW)
        out.extend(tmp)
        tmp = []
        CY.city_tree(tmp, float(x) + 8.0, 15.8, s=0.9, v=i + 1, y0=SW)
        out.extend(tmp)
    for x in (22.0, 70.0, 126.0):
        tmp = []
        CY._hydrant(tmp, x, -1.0)
        out.extend(_lift(tmp, SW - CY.SW_Y))
    for x in (-12.0, 44.0, 90.0):
        tmp = []
        CY._bin(tmp, x, -1.2)
        out.extend(_lift(tmp, SW - CY.SW_Y))
    for x in (6.0, 80.0):
        tmp = []
        CY._bench(tmp, x, -4.6, 0.0)
        out.extend(_lift(tmp, SW - CY.SW_Y))
    # parked cars on the far side (+ one on the near side, far from the track)
    cols = list(CY.CAR_COLORS.values())
    for i, x in enumerate((-50.0, -28.0, -6.0, 20.0, 41.0, 66.0, 90.0, 118.0, 140.0)):
        out.extend(CY.city_car((x, 0.0, 12.3), 180.0 if i % 2 else 0.0, cols[i % len(cols)]))
    # a few traffic cones near the bonk (comedy dressing)
    for x in (36.5, 37.4):
        g.mesh(frus_geo(6, 0.35, 0.05, 1.0), (x, 0.5, 4.6), (255, 120, 30))
        g.cbox((0.8, 0.1, 0.8), (x, 0.05, 4.6), (255, 120, 30), ch=0.02)
        g.mesh(frus_geo(6, 0.23, 0.17, 0.18), (x, 0.55, 4.6), WHITE)


def _street_static():
    if 'street' not in _C:
        out = []
        _ground(out)
        _buildings(out)
        _furniture(out)
        # cull keys (xz footprint centre) for street_items(near=...)
        xs = []
        for it in out:
            m = it.get('m')
            if m is not None:
                m = np.asarray(m)
                xs.append((float(m[0, 3]), float(m[2, 3])))
            elif 'pos' in it:
                xs.append((float(it['pos'][0]), float(it['pos'][2])))
            else:
                xs.append((0.0, 0.0))
        _C['street'] = out
        _C['street_xz'] = np.array(xs)
        big = np.array([it.get('kind') == 'quad' and it.get('size', (0, 0))[0] > 60 or
                        (it.get('kind') == 'box' and it.get('size', (0, 0, 0))[0] > 60) or
                        bool(it.get('mesh_key') and 'scurb' in str(it.get('mesh_key'))) for it in out])
        _C['street_big'] = big
    return _C['street']


def street_items(t=0.0, near=None, radius=None):
    items = _street_static()
    if near is not None and radius is not None:
        xz = _C['street_xz']
        d = np.hypot(xz[:, 0] - near[0], xz[:, 1] - near[1])
        keep = (d < radius) | _C['street_big']
        return [it for it, k in zip(items, keep) if k]
    return list(items)


def scrape_dust(t, pos, rate=10.0, scale=0.6, life=0.5):
    """Continuous little dust trail at pos (the face on the asphalt), pure function of t (puffs spawn at rate/s
    and stay where they spawned in world space only if you pass the spawn pos; here they ride with pos)."""
    out = []
    n0 = int(math.floor((t - life) * rate))
    for n in range(n0 + 1, int(math.floor(t * rate)) + 1):
        tau = t - n / rate
        if 0 <= tau <= life:
            out.extend(dust_puff((pos[0] - 1.6 * tau * 4, pos[1], pos[2]), tau * (0.9 / life), scale=scale,
                                 seed=1000 + n, n=3, alpha=0.6))
    return out


# ================================================================ helpers: track / cams
def track_pos(s, lane=None):
    return (float(STREET['track_x0'] + s), 0.0, float(TRACK_Z if lane is None else lane))


def track_cam(x, dist=12.0, height=4.5, angle=45.0, lead=-2.0, fov=50.0, look_y=-0.6):
    a = math.radians(angle)
    return {'pos': (x + dist * math.sin(a), height, TRACK_Z + dist * math.cos(a)),
            'target': (x + lead, look_y, TRACK_Z - 0.6), 'fov': fov}


def sprint_cam(x, dist=10.0, height=1.6, side=2.6, fov=58, look_y=1.0):
    return {'pos': (x + dist, height, TRACK_Z + side), 'target': (x - 2.0, look_y, TRACK_Z - 0.2), 'fov': fov}


def curb_cam(x=None):
    bx = STREET['bonk'][0] if x is None else x
    return {'pos': (bx + 3.4, 0.7, 2.9), 'target': (bx - 1.2, -0.25, -0.1), 'fov': 50}


# ================================================================ CAFE interior
OZ = -300.0
CX0, CX1, CZ0, CZ1, CCEIL = -10.0, 10.0, OZ - 10.0, OZ + 8.0, 10.0
CNT_TOP = 2.5
CNT_Z0, CNT_Z1 = OZ - 5.2, OZ - 3.6
MINT = (150, 222, 190)
MINT_D = (120, 196, 166)
WAIN = (36, 110, 104)
CNT_F = (236, 130, 60)
CNT_F_D = (200, 100, 44)
MARBLE = (250, 248, 242)
ESP_R = (220, 40, 46)
CHROME = (214, 222, 232)
CHROME_D = (130, 140, 156)
BRASS = (246, 190, 60)


def _pastry(g, kind, p, seed):
    r = _rng(41, seed)
    if kind == 0:     # croissant: 3 hull lumps in an arc
        for j, a in enumerate((-40, 0, 40)):
            g.mesh(rock_geo(130 + j, 0, 0.12, (0.2, 0.15, 0.16)),
                   (p[0] + 0.24 * math.sin(math.radians(a)), p[1] + 0.12, p[2] + 0.12 * math.cos(math.radians(a)) - 0.1),
                   (236, 170, 70), rot=(a, 0, 0))
    elif kind == 1:   # donut with pink icing
        g.mesh(ring_geo(10, 0.3, 0.3, 0.17, 0.16), (p[0], p[1] + 0.08, p[2]), (214, 150, 80))
        g.mesh(ring_geo(10, 0.29, 0.29, 0.15, 0.05), (p[0], p[1] + 0.17, p[2]), (255, 130, 190))
    else:             # cupcake
        g.mesh(frus_geo(8, 0.2, 0.26, 0.26), (p[0], p[1] + 0.13, p[2]), (120, 170, 230))
        g.mesh(rock_geo(140 + seed % 3, 1, 0.08, (0.28, 0.22, 0.28)), (p[0], p[1] + 0.36, p[2]), (255, 240, 230))
        g.mesh(rock_geo(150, 0, 0.0, (0.07, 0.07, 0.07)), (p[0], p[1] + 0.58, p[2]), (230, 30, 50))


def _espresso(g, x, y, z):
    E = g.sub(trans(x, y, z))
    E.cbox((3.0, 1.9, 1.5), (0, 0.95, 0), ESP_R, ch=0.18)
    E.cbox((3.1, 0.3, 1.6), (0, 2.05, 0), CHROME, ch=0.08)
    E.cbox((2.4, 0.5, 1.2), (0, 2.4, -0.05), CHROME_D, ch=0.06)       # cup warmer tray
    for i in range(5):
        E.mesh(frus_geo(8, 0.15, 0.2, 0.32), (-0.9 + 0.45 * i, 2.85, -0.05), WHITE if i % 2 else (90, 200, 200))
    E.cbox((2.8, 0.14, 0.3), (0, 0.3, 0.85), CHROME_D, ch=0.04)       # drip tray
    for sx in (-0.75, 0.75):
        E.mesh(frus_geo(8, 0.28, 0.22, 0.3), (sx, 1.35, 0.85), CHROME)      # group heads
        E.strut((sx, 1.15, 1.0), (sx, 1.15, 1.75), 0.06, (30, 30, 36), n=5)   # portafilter handles
        E.mesh(frus_geo(8, 0.16, 0.2, 0.28), (sx, 0.54, 0.9), WHITE)         # cups under
    E.strut((1.45, 1.4, 0.6), (1.65, 0.6, 0.95), 0.05, CHROME, n=5)          # steam wand
    E.mesh(frus_geo(12, 0.32, 0.32, 0.1), (0, 1.65, 0.77), WHITE, rot=(0, 90, 0))   # gauge
    E.mesh(frus_geo(12, 0.36, 0.36, 0.06), (0, 1.65, 0.74), CHROME, rot=(0, 90, 0))
    E.cbox((0.04, 0.24, 0.02), (0.06, 1.7, 0.83), (230, 30, 30), ch=0.01, rot=(0, 0, -40))


def _cafe_static():
    if 'cafe' in _C:
        return _C['cafe']
    out = []
    g = G(items=out)
    W, D = CX1 - CX0, CZ1 - CZ0
    xc, zc = (CX0 + CX1) / 2, (CZ0 + CZ1) / 2
    # floor (wood planks), walls (mint over dark teal wainscot), ceiling
    g.box((W + 1, 0.3, D + 4), (xc, -0.15, zc + 2), (196, 136, 82), cast=False)
    out.append({'kind': 'quad', 'size': (W, D + 4), 'img': _plank_img(W, D + 4, 'scfloor'), 'tex_key': ('scfloor',),
                'm': trans(xc, 0.005, zc + 2) @ rot_x(-90), 'cast': False})
    g.box((W + 1, CCEIL, 0.4), (xc, CCEIL / 2, CZ0 - 0.2), MINT, cast=False)
    g.box((0.4, CCEIL, D), (CX1 + 0.2, CCEIL / 2, zc), MINT, cast=False)
    dz_ = CAFE['door'][2]
    for (a, b) in ((CZ0, dz_ - 1.6), (dz_ + 1.6, CZ1)):
        g.box((0.4, CCEIL, b - a), (CX0 - 0.2, CCEIL / 2, (a + b) / 2), MINT, cast=False)
    g.box((0.4, CCEIL - 7.4, 3.2), (CX0 - 0.2, (CCEIL + 7.4) / 2, dz_), MINT, cast=False)
    out.append({'kind': 'quad', 'size': (14.0, 10.0), 'img': _window_img(), 'tex_key': ('scwin',),
                'm': trans(CX0 - 3.0, 4.6, dz_) @ rot_y(90), 'cast': False, 'unlit': True, 'emit': 0.4})
    g.box((6.0, 0.3, 8.0), (CX0 - 3.0, -0.15, dz_), CONC, cast=False)
    g.box((W + 1, 0.3, D), (xc, CCEIL + 0.15, zc), (250, 244, 230), cast=False)
    g.cbox((W, 3.0, 0.2), (xc, 1.5, CZ0 + 0.1), WAIN, ch=0.05, cast=False)
    g.cbox((W, 0.2, 0.3), (xc, 3.05, CZ0 + 0.15), (240, 230, 210), ch=0.06, cast=False)
    for x, s in ((CX0 + 0.1, 1), (CX1 - 0.1, -1)):
        segs = ((CZ0, CZ1),) if s < 0 else ((CZ0, CAFE['door'][2] - 1.9), (CAFE['door'][2] + 1.9, CZ1))
        for (a, b) in segs:
            g.cbox((0.2, 3.0, b - a), (x, 1.5, (a + b) / 2), WAIN, ch=0.05, cast=False)
            g.cbox((0.3, 0.2, b - a), (x + s * 0.05, 3.05, (a + b) / 2), (240, 230, 210), ch=0.06, cast=False)
    for i in range(12):                                    # vertical wainscot boards
        g.box((0.06, 2.9, 0.04), (CX0 + 0.8 + i * 1.6, 1.5, CZ0 + 0.22), _sh(WAIN, 0.8), cast=False)
    # menu board (back wall, high) + shelf with cups + bean sacks
    g.cbox((7.6, 3.8, 0.2), (0, 7.6, CZ0 + 0.12), (150, 100, 60), ch=0.08)
    out.append({'kind': 'quad', 'size': (7.2, 3.5), 'img': _menu_img(), 'tex_key': ('smenu',),
                'm': trans(0, 7.6, CZ0 + 0.24), 'cast': False})
    for sx in (-1, 1):
        g.cbox((3.6, 0.14, 0.7), (sx * 6.6, 5.4, CZ0 + 0.35), (150, 100, 60), ch=0.04)
        for i in range(4):
            g.mesh(frus_geo(8, 0.26, 0.32, 0.5), (sx * 6.6 - 1.2 + 0.8 * i, 5.72, CZ0 + 0.4),
                   ((255, 200, 60), (90, 200, 200), WHITE, (255, 120, 150))[i])
        g.cbox((3.6, 0.14, 0.7), (sx * 6.6, 7.4, CZ0 + 0.35), (150, 100, 60), ch=0.04)
        for i in range(3):
            g.mesh(rock_geo(160 + i, 1, 0.08, (0.5, 0.55, 0.35)), (sx * 6.6 - 1.0 + 1.0 * i, 7.98, CZ0 + 0.45),
                   (210, 170, 110))
    # back counter + espresso machine + grinder
    g.cbox((16.0, 2.6, 1.6), (0, 1.3, CZ0 + 1.2), (60, 140, 130), ch=0.1)
    g.cbox((16.2, 0.16, 1.8), (0, 2.66, CZ0 + 1.2), MARBLE, ch=0.05)
    _espresso(g, 2.9, 2.74, CZ0 + 1.2)
    gx = 5.6
    g.cbox((0.9, 1.4, 0.9), (gx, 3.44, CZ0 + 1.1), (40, 40, 46), ch=0.1)
    g.mesh(frus_geo(8, 0.2, 0.55, 0.9), (gx, 4.6, CZ0 + 1.1), (150, 100, 60), emit=0.05)
    g.mesh(frus_geo(8, 0.5, 0.5, 0.06), (gx, 5.07, CZ0 + 1.1), (40, 40, 46))
    for i in range(3):                                                   # milk jugs / syrups
        g.mesh(frus_geo(6, 0.18, 0.16, 0.9), (-3.0 + 0.5 * i, 3.2, CZ0 + 1.1), ((230, 60, 60), (250, 200, 60), (120, 80, 50))[i])
    # FRONT counter
    cz = (CNT_Z0 + CNT_Z1) / 2
    g.cbox((14.0, CNT_TOP - 0.15, CNT_Z1 - CNT_Z0), (0, (CNT_TOP - 0.15) / 2, cz), CNT_F, ch=0.1)
    for i in range(28):                                                  # slat front
        g.cbox((0.36, CNT_TOP - 0.5, 0.1), (-6.75 + 0.5 * i, (CNT_TOP - 0.15) / 2 + 0.05, CNT_Z1 + 0.04),
               CNT_F_D if i % 2 else CNT_F, ch=0.04)
    g.cbox((14.5, 0.22, CNT_Z1 - CNT_Z0 + 0.5), (0, CNT_TOP - 0.11, cz + 0.12), MARBLE, ch=0.08)
    g.cbox((14.2, 0.3, 0.3), (0, 0.15, CNT_Z1 + 0.15), (40, 40, 46), ch=0.05)          # kick plate
    # pastry case on the left of the counter
    px0, px1 = -6.4, -2.6
    pcx = (px0 + px1) / 2
    g.cbox((px1 - px0, 0.14, 1.3), (pcx, CNT_TOP + 0.07, cz), (60, 60, 66), ch=0.04)
    g.cbox((px1 - px0 - 0.3, 0.06, 1.1), (pcx, CNT_TOP + 0.85, cz), (220, 236, 246), ch=0.02, alpha=0.5)
    for i in range(5):
        _pastry(g, i % 3, (px0 + 0.5 + 0.7 * i, CNT_TOP + 0.14, cz + 0.15), i)
        _pastry(g, (i + 1) % 3, (px0 + 0.5 + 0.7 * i, CNT_TOP + 0.88, cz + 0.05), i + 7)
    for sx in (px0, px1):
        g.cbox((0.08, 1.7, 1.3), (sx, CNT_TOP + 0.9, cz), CHROME_D, ch=0.02)
    g.cbox((px1 - px0, 0.08, 1.3), (pcx, CNT_TOP + 1.75, cz), CHROME_D, ch=0.02)
    out.append(SL._mi(cbox_geo(px1 - px0 - 0.1, 1.6, 1.2, ch=0.02), trans(pcx, CNT_TOP + 0.92, cz), (200, 236, 255),
                      alpha=0.22, cast=False, emit=0.1))
    # register + tip jar + napkins
    rx = 4.6
    g.cbox((1.4, 0.5, 1.1), (rx, CNT_TOP + 0.25, cz), (60, 60, 70), ch=0.1)
    g.cbox((1.1, 0.8, 0.12), (rx, CNT_TOP + 0.95, cz - 0.2), (40, 40, 46), ch=0.04, rot=(0, -12, 0))
    g.cbox((0.9, 0.55, 0.04), (rx, CNT_TOP + 0.98, cz - 0.12), (80, 220, 170), ch=0.01, rot=(0, -12, 0), emit=0.5)
    g.mesh(frus_geo(8, 0.3, 0.34, 0.7), (2.6, CNT_TOP + 0.35, cz + 0.2), (200, 236, 250), alpha=0.55, cast=False)
    g.cbox((0.5, 0.36, 0.02), (2.6, CNT_TOP + 0.4, cz + 0.55), (255, 230, 120), ch=0.01)
    g.mesh(rock_geo(170, 0, 0.1, (0.14, 0.1, 0.14)), (2.6, CNT_TOP + 0.15, cz + 0.2), (80, 190, 90))
    # pendant lamps
    for x in (-6.0, 6.0):
        g.strut((x, CCEIL, cz - 0.4), (x, 7.0, cz - 0.4), 0.03, (40, 40, 46), n=4)
        g.mesh(frus_geo(8, 0.9, 0.2, 0.8), (x, 6.7, cz - 0.4), (255, 200, 40))
        g.mesh(rock_geo(180, 1, 0.0, (0.3, 0.3, 0.3)), (x, 6.25, cz - 0.4), (255, 246, 210), emit=1.0, cast=False)
    # left wall: big street window + door (with frame) ; right wall: plants + framed art
    wz0, wz1 = OZ - 8.5, OZ - 2.0
    g.cbox((0.3, 4.6, wz1 - wz0 + 0.4), (CX0 + 0.1, 5.3, (wz0 + wz1) / 2), (60, 50, 46), ch=0.08)
    out.append({'kind': 'quad', 'size': (wz1 - wz0, 4.2), 'img': _window_img(), 'tex_key': ('scwin',),
                'm': trans(CX0 + 0.3, 5.3, (wz0 + wz1) / 2) @ rot_y(90), 'cast': False, 'unlit': True, 'emit': 0.3})
    g.cbox((0.5, 0.2, wz1 - wz0), (CX0 + 0.3, 2.95, (wz0 + wz1) / 2), (240, 230, 210), ch=0.05)
    dz = CAFE['door'][2]
    g.cbox((0.5, 7.6, 0.3), (CX0 + 0.15, 3.8, dz - 1.75), (60, 50, 46), ch=0.08)
    g.cbox((0.5, 7.6, 0.3), (CX0 + 0.15, 3.8, dz + 1.75), (60, 50, 46), ch=0.08)
    g.cbox((0.5, 0.4, 3.8), (CX0 + 0.15, 7.6, dz), (60, 50, 46), ch=0.08)
    # bell bracket (curled arm) above the door
    bx, by, bz = CAFE['bell']
    g.strut((CX0 + 0.2, by + 0.6, bz), (bx, by + 0.6, bz), 0.05, BRASS, n=5)
    g.mesh(ring_geo(8, 0.2, 0.2, 0.06, 0.06), M=trans(bx + 0.1, by + 0.82, bz) @ rot_x(90), color=BRASS)
    for k, z in enumerate((OZ - 7.0, OZ - 1.0)):
        g.mesh(frus_geo(8, 0.5, 0.7, 1.2), (CX1 - 1.0, 0.6, z), (230, 110, 60))
        for j in range(6):
            g.mesh(rock_geo(190 + j, 0, 0.15, (0.3, 0.9, 0.3)), (CX1 - 1.0, 1.9, z), (60, 170, 80),
                   rot=(j * 60, 25, 0))
    for k, (z, col) in enumerate(((OZ - 4.8, (255, 200, 60)), (OZ - 2.4, (90, 160, 255)))):
        g.cbox((0.12, 1.8, 1.6), (CX1 - 0.1, 5.4, z), (60, 50, 46), ch=0.04)
        g.cbox((0.12, 1.4, 1.2), (CX1 - 0.17, 5.4, z), col, ch=0.03)
        g.mesh(frus_geo(10, 0.35, 0.35, 0.05), (CX1 - 0.25, 5.4, z), WHITE, rot=(0, 0, 90))
    # two little round tables in front (left/right, keep the centre clear)
    for tx in (-6.8, 7.0):
        tz = OZ + 1.5
        g.strut((tx, 0, tz), (tx, 2.2, tz), 0.08, (40, 40, 46), n=6)
        g.mesh(frus_geo(12, 1.0, 1.0, 0.12), (tx, 2.25, tz), MARBLE)
        g.mesh(frus_geo(8, 0.6, 0.6, 0.08), (tx, 0.04, tz), (40, 40, 46))
        g.mesh(frus_geo(8, 0.18, 0.22, 0.3), (tx + 0.3, 2.45, tz), WHITE)
    _C['cafe'] = out
    return out


def _bell(t, t_bell):
    bx, by, bz = CAFE['bell']
    a = 0.0
    if t_bell is not None and t >= t_bell:
        u = t - t_bell
        a = 38.0 * math.sin(u * 22.0) * math.exp(-u * 2.6)
    out = []
    M = trans(bx, by + 0.6, bz) @ rot_z(a)
    out.append(SL._mi(frus_geo(10, 0.32, 0.12, 0.45), M @ trans(0, -0.3, 0), BRASS, emit=0.15))
    out.append(SL._mi(rock_geo(200, 0, 0.0, (0.1, 0.1, 0.1)), M @ trans(0, -0.58, 0), (200, 140, 40)))
    if t_bell is not None and 0 <= t - t_bell < 0.8:        # little ring lines
        u = t - t_bell
        for s in (-1, 1):
            for j in range(2):
                ang = s * (35 + 25 * j)
                p = (bx + 0.1, by + 0.3 + 0.2 * j, bz + s * (0.5 + 0.2 * j))
                out.append(SL._mi(cbox_geo(0.04, 0.35, 0.04, ch=0.01), trans(*p) @ rot_x(ang), (255, 220, 90),
                                  emit=1.0, alpha=max(0.0, 1 - u / 0.8), cast=False))
    return out


def cafe_door_items(open=0.0):
    out = []
    g = G(items=out)
    dz = CAFE['door'][2]
    hz = dz - 1.6
    a = 95.0 * _cl(open)                       # swings into the room (+X)
    M = trans(CX0 + 0.15, 3.6, hz) @ rot_y(a) @ trans(0, 0, 1.6)
    d = g.sub(M)
    d.cbox((0.2, 7.1, 3.1), (0, 0, 0), (40, 120, 90), ch=0.06)
    d.cbox((0.24, 3.8, 2.2), (0, 0.9, 0), (180, 220, 250), ch=0.03, alpha=0.75)
    d.cbox((0.5, 0.12, 0.9), (0.15, -0.5, 1.0), BRASS, ch=0.03)
    d.cbox((0.26, 0.5, 1.6), (0, -2.2, 0), (255, 255, 255), ch=0.02)
    return out


def cafe_items(t=0.0, door=0.0, t_bell=None):
    return list(_cafe_static()) + cafe_door_items(door) + _bell(t, t_bell)


def card_items(k=0.0, rot=0.0):
    a, b = (np.array(p, float) for p in CAFE['card_slide'])
    p = a + (b - a) * _ss(0, 1, _cl(k))
    out = [SL._mi(cbox_geo(0.9, 0.05, 0.55, ch=0.02), trans(*p) @ rot_y(rot), WHITE, emit=0.15)]
    out.append(SL._mi(cbox_geo(0.5, 0.01, 0.06, ch=0.004), trans(p[0], p[1] + 0.03, p[2] - 0.1) @ rot_y(rot),
                      (40, 80, 200), cast=False))
    out.append(SL._mi(cbox_geo(0.3, 0.01, 0.05, ch=0.004), trans(p[0] - 0.1, p[1] + 0.03, p[2] + 0.06) @ rot_y(rot),
                      (120, 120, 130), cast=False))
    return out


# ================================================================ looks
SKY = {'top': (70, 150, 245), 'horizon': (190, 228, 255), 'bottom': (150, 200, 240)}
LIGHT = {'dir': (0.45, -1.0, -0.5), 'ambient': 0.62, 'key': 0.48, 'color': (255, 248, 230),
         'ambient_color': (236, 242, 255)}
POST = {'bloom': 0.3, 'vignette': 0.2, 'grade': (255, 250, 240), 'saturation': 1.14}
FOG = {'color': (190, 228, 255), 'start': 60.0, 'end': 220.0, 'max': 0.5}
C_LIGHT = {'dir': (0.3, -1.0, -0.6), 'ambient': 0.66, 'key': 0.42, 'color': (255, 236, 200),
           'ambient_color': (255, 238, 214)}
C_POST = {'bloom': 0.42, 'vignette': 0.26, 'grade': (255, 244, 226), 'saturation': 1.14}


def street_look(center=None, radius=34, strength=None):
    return {'sky': dict(SKY), 'light': dict(LIGHT), 'post': dict(POST), 'fog': dict(FOG),
            'shadows': {'strength': 0.36 if strength is None else strength, 'radius': radius, 'soft': 1.1,
                        'center': tuple(center) if center is not None else STREET['bonk']}}


def cafe_look(center=None, radius=16, strength=None):
    return {'sky': dict(SKY), 'light': dict(C_LIGHT), 'post': dict(C_POST),
            'shadows': {'strength': 0.34 if strength is None else strength, 'radius': radius, 'soft': 1.2,
                        'center': tuple(center) if center is not None else CAFE['customer']}}


# ================================================================ landmarks / cams
STREET = {
    'track_x0': -40.0, 'track_z': TRACK_Z,
    'bonk': (30.0, SW, 0.0),                       # curb edge (top front corner) where the head hits
    'curb_z': 0.0, 'curb_y': SW, 'sidewalk_y': SW, 'road_y': 0.0,
    'cafe': ((CAFE_X0 + CAFE_X1) / 2, SW, NEAR_F),
    'cafe_door': (CAFE_X1 - 2.6, SW, NEAR_F + 0.4),
    'cafe_track_s': CAFE_X1 - 2.6 - (-40.0),
    'x_range': (SX0, SX1),
}
CAFE = {
    'origin': (0.0, 0.0, OZ),
    'counter_top': (0.0, CNT_TOP + 0.02, (CNT_Z0 + CNT_Z1) / 2), 'counter_y': CNT_TOP + 0.02,
    'counter_front_z': CNT_Z1,
    'card_slide': ((-0.2, CNT_TOP + 0.03, CNT_Z1 - 0.25), (-0.6, CNT_TOP + 0.03, CNT_Z0 + 0.35)),
    'barista': (-0.7, 0.0, OZ - 6.7), 'barista_yaw': 0.0,
    'customer': (0.0, 0.0, OZ - 1.8), 'customer_yaw': 180.0,
    'milo_floor': (-1.8, 0.0, OZ - 0.6),
    'espresso': (2.9, 2.74, CZ0 + 1.2),
    'pastry_case': (-4.5, CNT_TOP, (CNT_Z0 + CNT_Z1) / 2),
    'register': (4.6, CNT_TOP, (CNT_Z0 + CNT_Z1) / 2),
    'menu': (0.0, 7.6, CZ0 + 0.24),
    'door': (CX0, 0.0, OZ + 4.0), 'door_in': (CX0 + 2.0, 0.0, OZ + 4.0),
    'bell': (CX0 + 0.9, 7.0, OZ + 4.0),
    'floor_y': 0.0,
}

_B = STREET['bonk']
_ct = CAFE['counter_top']
CAMS = {
    'track': track_cam(10.0),
    'curb': curb_cam(),
    'sprint': sprint_cam(60.0),
    'street_wide': {'pos': (6.0, 11.0, 11.5), 'target': (30.0, 3.0, -1.0), 'fov': 62},
    'storefront': {'pos': (103.0, 4.0, 13.0), 'target': (103.0, 5.0, -6.0), 'fov': 56},
    'cafe_counter': {'pos': (2.6, 4.8, OZ + 7.0), 'target': (0.0, 3.0, OZ - 5.0), 'fov': 50},
    'cafe_card': {'pos': (2.9, 5.3, CNT_Z1 + 2.7), 'target': (-0.5, CNT_TOP + 0.3, CNT_Z0 + 0.5), 'fov': 48},
    'cafe_door': {'pos': (3.0, 4.4, OZ + 6.5), 'target': (CX0, 4.0, OZ + 3.0), 'fov': 54},
    'cafe_wide': {'pos': (6.0, 7.5, OZ + 10.0), 'target': (-1.0, 2.6, OZ - 5.0), 'fov': 62},
}


if __name__ == '__main__':
    import time
    t0 = time.time()
    a = street_items(0)
    print('street', len(a), f'{time.time() - t0:.2f}s')
    t0 = time.time()
    b = cafe_items(0.3, 1.0, 0.1)
    print('cafe', len(b), f'{time.time() - t0:.2f}s')
    print('near', len(street_items(0, near=(30, 2), radius=40)))
