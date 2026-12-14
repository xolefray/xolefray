"""Cover image for "In This Town, Every Chest Has a 1-in-137,500 Pirate Token" (director-owned).
python3 thumb.py [out.png]   -> 1080x1920 still, key content inside the centre 3:4 crop (y 240..1680).
Milo buried in his chest mountain, shocked, staring at Kevin the turtle, who sits on a chest with the glowing
Pirate Token over his head. Original blocky designs only (same cast / sets as the film)."""
import sys, os, math
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from engine import Renderer, project
import avatar as A, props as P, creatures as C, set_town as T, overlay as O
import props_pt as PT, props_misc as PM, world
from world import look

YEL = (255, 222, 40)
WHITE = (255, 255, 255)
GREEN = (120, 235, 90)


def big_text(img, lines, y_top, px, gap=0.06, stroke=0.15):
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
        for (s, col), wd in zip(segs, widths):
            d.text((x, base), s, font=f, fill=(0, 0, 0, 255), anchor='ls', stroke_width=sw, stroke_fill=(0, 0, 0, 255))
            x += wd
        x = (img.width - sum(widths)) / 2.0
        for (s, col), wd in zip(segs, widths):
            d.text((x, base), s, font=f, fill=col + (255,), anchor='ls')
            x += wd
        y += px * (1.0 + gap)
    a = lay.split()[3]
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 150), (0, int(px * 0.07)), a.filter(ImageFilter.GaussianBlur(px * 0.06)))
    out = Image.alpha_composite(img.convert('RGBA'), sh)
    out = Image.alpha_composite(out, lay)
    return out.convert('RGB')


def _at(cam, px, py, D):
    """World point seen at pixel (px,py) of the 1080x1920 frame, D units along the view axis."""
    pos = np.array(cam['pos'], float); f = np.array(cam['target'], float) - pos; f /= np.linalg.norm(f)
    r = np.cross(f, (0, 1, 0)); r /= np.linalg.norm(r); u = np.cross(r, f)
    th = math.tan(math.radians(cam['fov']) / 2)
    return tuple(pos + D * (f + r * (px - 540) / 960 * th + u * (960 - py) / 960 * th))


def add(a, b):
    return tuple(float(x) + float(y) for x, y in zip(a, b))


def scene(R, dist=13.0, fov=44, milo_px=(795, 800), kev_px=(375, 1040), kev_d=11.5, tok_px=(400, 505), tok_s=1.17):
    c = world.PILE_C
    top = PT.pile_top(seed=3, center=c, radius=6.0)
    mpos, myaw = top['milo']
    mp = {'pos': mpos, 'yaw': myaw + 10, 'face': 'pinpoint', 'head_yaw': -22, 'head_pitch': 2, 'look': (-0.7, 0.05),
          'arm_l': (40, 40), 'arm_r': (40, 35), 'sweat': 2}
    hc = A.head_center('milo', mp)
    # camera in front of the pile; aim so Milo's head lands on milo_px
    cam = {'pos': add(hc, (-1.4, 0.5, dist)), 'target': add(hc, (-1.4, 0.5, 0)), 'fov': fov}
    for _ in range(4):                                   # shift the target until the head sits on its pixel
        x, y, _z = project(cam, hc)
        th = math.tan(math.radians(fov) / 2) * dist / 960.0
        cam['target'] = add(cam['target'], ((x - milo_px[0]) * th, -(y - milo_px[1]) * th, 0))
    P.set_camera(cam)
    items = list(T.town_items()) + PT.chest_pile(seed=3, center=c, radius=6.0)
    items += A.avatar_items('milo', mp) + PT.prop('helmet', m=PT.helmet_m('milo', mp), lamp=0.8)
    for i, lp in enumerate(top['loot'][:5]):
        items += PM.prop('bandage' if i % 2 else 'spoon', pos=lp, rot=(40 * i + 15, 0, 0), scale=1.6)
    # Kevin on his own chest, placed by pixel
    kc = _at(cam, kev_px[0], kev_px[1], kev_d)
    seat = add(kc, (0, -1.9, 0))
    items += PT.prop('chest_wood', pos=seat, rot=(-22, 0, -3), scale=1.2, open=0.0)
    kp = {'pos': add(seat, (0, 1.42 * 1.2 - 0.05, 0)), 'yaw': -16, 'rock': 'rock', 'chew': 0.3, 'blink': 0.0,
          'head_yaw': 4}
    items += C.turtle_items(kp)
    # the Pirate Token over Kevin's head
    tk = _at(cam, tok_px[0], tok_px[1], kev_d)
    yaw = math.degrees(math.atan2(cam['pos'][0] - tk[0], cam['pos'][2] - tk[2])) - 12
    items += PT.prop('token', pos=tk, rot=(yaw, 0, 0), scale=tok_s, t=0.4, glow=1.0, rays=1.0)
    kh = C.turtle_head(kp)
    items.append(P.glow(add(kh, (0, 0.9, 0.3)), 1.6, (255, 205, 110), strength=0.3))
    fr = {'cam': cam, 'items': items, **look('day', center=c, radius=30)}
    img = R.render(fr)
    img = O.draw_overlays(img, [{'kind': 'fx', 'name': 'sparkle', 'xy': (tok_px[0] + 170, tok_px[1] - 120), 't': 0.35,
                                 'size': 150, 'n': 3}], 0.0)
    hx, hy, _z = project(cam, hc); tp = project(cam, A.head_top('milo', mp))
    print('milo head', round(hx), round(hy), 'face px', round(2 * abs(hy - tp[1])))
    print('kevin head', [round(v) for v in project(cam, kh)[:2]], 'token', [round(v) for v in project(cam, tk)[:2]])
    return img


def title(img, y=1250, px=128):
    return big_text(img, [[('1 IN ', WHITE), ('137,500', YEL)], [('MY ', WHITE), ('TURTLE', GREEN)], [('GOT IT', YEL)]],
                    y, px, gap=-0.02)


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'out', 'cover.png')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    R = Renderer(1080, 1920)
    img = scene(R)
    img.save(out.replace('.png', '_clean.png'))
    img = title(img)
    img.save(out)
    print(out)
