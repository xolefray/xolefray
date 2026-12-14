"""Cover image for "In This Town, Every Lie Makes You Float Higher" (worked example; copy variant_C for a new film).
python3 ref/film6/thumb.py A|B|C [out.png]   -> 1080x1920 still, key content inside the centre 3:4 crop (y 240..1680).
C is the one that was delivered: hero high above the street, face against the sky, town small below, background
figures placed by pixel with _at(cam, px, py, depth). A and B are rejected first tries (kept for comparison).
Always open the result at full size, as the 3:4 crop and at ~180 px wide before sending it.
Original blocky designs only (same cast/sets as the film)."""
import sys, os, math
ROOT = os.path.dirname(os.path.abspath(__file__))
while not os.path.exists(os.path.join(ROOT, 'engine.py')) and os.path.dirname(ROOT) != ROOT:
    ROOT = os.path.dirname(ROOT)                 # project root = the folder that holds engine.py
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from engine import Renderer, project
import engine
import avatar as A, props as P, creatures as C, set_town as T, set_sky as S, overlay as O, world as Wd
from world import look, W

YEL = (255, 222, 40)
RED = (255, 70, 60)
WHITE = (255, 255, 255)


def big_text(img, lines, y_top, px, gap=0.06, stroke=0.15, tilt=0.0):
    """lines: list of lists of (text, colour). Centred, heavy black outline + soft drop shadow."""
    f = O._font(px, 900)
    sw = int(round(stroke * px))
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    y = y_top
    for segs in lines:
        widths = [d.textlength(s, font=f) for s, _ in segs]
        x = (img.width - sum(widths)) / 2.0
        base = y + px * 0.80
        for (s, col), wd in zip(segs, widths):     # outline pass first so neighbours never eat each other's fill
            d.text((x, base), s, font=f, fill=(0, 0, 0, 255), anchor='ls', stroke_width=sw, stroke_fill=(0, 0, 0, 255))
            x += wd
        x = (img.width - sum(widths)) / 2.0
        for (s, col), wd in zip(segs, widths):
            d.text((x, base), s, font=f, fill=col + (255,), anchor='ls')
            x += wd
        y += px * (1.0 + gap)
    if tilt:
        lay = lay.rotate(tilt, resample=Image.BICUBIC, center=(img.width / 2, y_top + (y - y_top) / 2))
    a = lay.split()[3]
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 150), (0, int(px * 0.07)), a.filter(ImageFilter.GaussianBlur(px * 0.06)).point(lambda v: min(255, int(v * 1.0))))
    out = Image.alpha_composite(img.convert('RGBA'), sh)
    out = Image.alpha_composite(out, lay)
    return out.convert('RGB')


def floater(style, pos, t, face, ring, **kw):
    p = A.float_idle(dict({'pos': pos, 'face': face, 'boots': 'iron'}, **kw), t)
    it = A.avatar_items(style, p)
    it += P.rope(ring, A.ring_point(style, p, 'l'), sag=0.03)
    it.append(engine.blob_shadow((pos[0], 0.02, pos[2]), 1.3, 0.35))
    return it


def variant_A(R):
    """Level camera, blue sky: Milo big, yanked up to the end of his anchor rope above the roofs."""
    ring = T.TOWN['rings'][2]                       # mailbox at (-6.2, 0, -0.2)
    mx, my, mz = -5.2, 10.4, 2.2
    m = {'pos': (mx, my, mz), 'yaw': 8, 'roll': -9, 'pitch': -6, 'face': 'panic', 'boots': 'iron', 'glow': 0.45,
         'arm_r': (168, 22), 'arm_l': (118, 48), 'leg_r': (28, 10), 'leg_l': (-22, 8), 'head_pitch': 4,
         'backpack': False, 'look': (0.0, -0.1)}
    items = list(T.town_items()) + Wd.town_sky(mansion=False)
    items += A.avatar_items('milo', m)
    items += P.rope(ring, A.ring_point('milo', m, 'l'), sag=0.0)
    items.append(engine.blob_shadow((mx, 0.02, mz), 1.6, 0.4))
    rings = T.TOWN['rings']
    items += floater('town2', (-14.6, 6.2, -3.6), 0.4, 'shocked', rings[1], yaw=20)
    items += floater('town4', (11.2, 15.5, -5.0), 1.3, 'talk', rings[3], yaw=-18)
    # the Toothbrush Kid, far up by a cloud (same design as the film)
    kp = (4.5, 29.5, -16.0)
    k = A.float_idle({'pos': kp, 'yaw': -6, 'face': 'bored', 'arm_r': (38, -30),
                      'prop_r': {'name': 'toothbrush', 'rot': (0, 60, 0)}}, 0.7)
    items += A.avatar_items('tbkid', k)
    items += Wd._nocast(S.cloud((kp[0] + 6.0, kp[1] - 2.2, kp[2] - 3.0), size=1.0, seed=7))
    hc = A.head_center('milo', m)
    cam = {'pos': (mx + 1.6, my + 0.2, mz + 14.2), 'target': (mx + 0.25, my + 2.55, mz), 'fov': 43}
    fr = {'cam': cam, 'items': items, **look('day', center=(mx, 0, mz), radius=34)}
    img = R.render(fr)
    feet = project(cam, (mx, my - 0.2, mz))
    img = O.draw_overlays(img, [{'kind': 'fx', 'name': 'lift', 'xy': (feet[0], feet[1]), 't': 0.45, 'w': 360, 'strength': 1.3}], 0.0)
    return img, cam, hc


def variant_B(R):
    """High camera looking down: Milo reaching up at the lens, the town tiny below, rope trailing down."""
    ring = T.TOWN['rings'][2]
    mx, my, mz = -4.6, 27.0, 5.5
    m = {'pos': (mx, my, mz), 'yaw': 6, 'pitch': -30, 'roll': -6, 'face': 'panic', 'boots': 'iron', 'glow': 0.45,
         'arm_r': (166, 24), 'arm_l': (150, 34), 'leg_r': (24, 12), 'leg_l': (-16, 10), 'head_pitch': -24,
         'backpack': False}
    items = list(T.town_items()) + A.avatar_items('milo', m)
    items += P.rope(ring, A.ring_point('milo', m, 'l'), sag=0.0)
    items.append(engine.blob_shadow((mx, 0.02, mz), 2.2, 0.45))
    rings = T.TOWN['rings']
    items += floater('town2', (-14.4, 7.0, 1.6), 0.4, 'shocked', rings[1], yaw=10, pitch=-20, head_pitch=-25)
    items += floater('town4', (11.6, 12.0, 2.0), 1.3, 'shocked', rings[3], yaw=-10, pitch=-20, head_pitch=-25)
    items += floater('town6', (15.0, 4.0, 15.5), 2.1, 'talk', rings[6], yaw=-20, pitch=-20, head_pitch=-25)
    items += Wd._nocast(S.cloud((-19.0, 14.0, 9.0), size=0.8, seed=3) + S.cloud((16.0, 17.0, 12.0), size=0.7, seed=5))
    hc = A.head_center('milo', m)
    cam = {'pos': (mx + 1.2, my + 11.2, mz + 6.6), 'target': (mx + 0.2, my + 2.2, mz + 0.4), 'fov': 56}
    fr = {'cam': cam, 'items': items, **look('day', center=(mx, 0, mz), radius=70)}
    img = R.render(fr)
    return img, cam, hc


def _at(cam, px, py, D):
    """World point seen at pixel (px,py) of the 1080x1920 frame, D units along the view axis (roll ignored)."""
    pos = np.array(cam['pos'], float); f = np.array(cam['target'], float) - pos; f /= np.linalg.norm(f)
    r = np.cross(f, (0, 1, 0)); r /= np.linalg.norm(r); u = np.cross(r, f)
    th = math.tan(math.radians(cam['fov']) / 2)
    return tuple(pos + D * (f + r * (px - 540) / 960 * th + u * (960 - py) / 960 * th))


def variant_C(R, alt=36.0, dist=10.3, fov=58, cam_up=3.6, tgt_up=1.95, text=True):
    """Hero: Milo yanked up to the end of his anchor rope high above the street, face against the sky,
    the town small below. Camera looks along the street (-X)."""
    mx, my, mz = -4.6, alt, 6.0
    m = {'pos': (mx, my, mz), 'yaw': 95, 'roll': -6, 'pitch': 3, 'face': 'panic', 'boots': 'iron', 'glow': 0.5,
         'sweat': 2, 'arm_r': (22, 52), 'arm_l': (166, 46), 'leg_r': (26, 10), 'leg_l': (-20, 8),
         'backpack': False}
    rings = T.TOWN['rings']
    cam = {'pos': (mx + dist, my + cam_up, mz + 0.35), 'target': (mx, my + tgt_up, mz - 0.40), 'fov': fov, 'roll': -4}
    items = list(T.town_items()) + Wd.town_sky(mansion=False) + A.avatar_items('milo', m)
    items += P.rope(rings[2], A.ring_point('milo', m, 'l'), sag=0.0)
    items.append(engine.blob_shadow((mx, 0.02, mz), 2.0, 0.4))
    # two neighbours lower down, each on a rope (the whole town does this)
    n1 = _at(cam, 165, 1235, 33.0); n2 = _at(cam, 950, 1170, 50.0)
    items += floater('town2', n1, 0.4, 'shocked', rings[1], yaw=80, head_pitch=-18)
    items += floater('town5', n2, 1.3, 'talk', rings[5], yaw=100, head_pitch=-12)
    # the Toothbrush Kid, tiny, far up by a cloud (same design as the film)
    kp = _at(cam, 820, 470, 74.0)
    k = A.float_idle({'pos': kp, 'yaw': 90, 'face': 'bored', 'arm_r': (38, -30),
                      'prop_r': {'name': 'toothbrush', 'rot': (0, 60, 0)}}, 0.7)
    items += A.avatar_items('tbkid', k)
    items += Wd._nocast(S.cloud((kp[0] - 7.0, kp[1] - 3.4, kp[2] - 3.4), size=1.05, seed=7))
    items += Wd._nocast(S.cloud(_at(cam, 170, 215, 150.0), size=1.5, seed=3) + S.cloud(_at(cam, 700, 120, 170.0), size=1.3, seed=12))
    hc = A.head_center('milo', m)
    fr = {'cam': cam, 'items': items, **look('day', center=(mx, 0, mz), radius=95)}
    img = R.render(fr)
    feet = project(cam, (mx, my - 0.9, mz))
    img = O.draw_overlays(img, [{'kind': 'fx', 'name': 'lift', 'xy': (feet[0], feet[1]), 't': 0.45, 'w': 380, 'strength': 1.0}], 0.0)
    for nm, pt in (('feet', (mx, my, mz)), ('head_top', A.head_top('milo', m)), ('kid_head', A.head_center('tbkid', k)),
                   ('n1', n1), ('n2', n2)):
        print(nm, [round(v) for v in project(cam, pt)[:2]])
    return img, cam, hc


def title(img, y=1240, px=132):
    return big_text(img, [[('EVERY ', WHITE), ('LIE', RED)], [('= FLOAT', YEL)], [('HIGHER', YEL)]], y, px, gap=-0.04)


if __name__ == '__main__':
    v = sys.argv[1] if len(sys.argv) > 1 else 'A'
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'out', 'cover', 'cover_%s.png' % v)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    R = Renderer(1080, 1920)
    img, cam, hc = {'A': variant_A, 'B': variant_B, 'C': variant_C}[v](R)
    img.save(out.replace('.png', '_clean.png'))
    hx, hy, _ = project(cam, hc)
    print('head centre px', round(hx), round(hy))
    img = title(img)
    img.save(out)
    print(out)
