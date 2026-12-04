"""probe.py [--mod dev|shots_b] g1 g2 ... -> half-scale stills + measurements (face px, badge xy/scale, items, time).
python3 tests/anim_b/probe.py 12.5 14.7 --out tests/anim_b/probe.png"""
import sys, os, time, importlib.util
ROOT = "/home/user/xolefray/social-battery"
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw
import timing, overlay as O, avatar as A
from engine import Renderer, project

args = sys.argv[1:]
mod = 'dev'
out = f'{ROOT}/tests/anim_b/probe.png'
scale = 0.5
if '--mod' in args:
    i = args.index('--mod'); mod = args[i + 1]; del args[i:i + 2]
if '--out' in args:
    i = args.index('--out'); out = args[i + 1]; del args[i:i + 2]
if '--scale' in args:
    i = args.index('--scale'); scale = float(args[i + 1]); del args[i:i + 2]
if mod == 'dev':
    spec = importlib.util.spec_from_file_location('shots_b_dev', f'{ROOT}/tests/anim_b/shots_b_dev.py')
    M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
else:
    M = importlib.import_module('shots_b')
STY = {'milo': 'milo', 'teacher': 'teacher', 'sa': 'stu8', 'sb': 'stu11'}
R = Renderer(1080, 1920)
tiles = []
for a in args:
    g = float(a)
    sid, t = timing.shot_at(g)
    fr = M.SHOTS[sid](t, g)
    t0 = time.time(); im = R.render(fr); dt = time.time() - t0
    t0 = time.time(); im = R.render(fr); dt2 = time.time() - t0
    im = O.draw_overlays(im, fr['overlay'], g)
    try:
        import frame as FR
        c = FR.caption_at(g, sid)
        if c: im = O.draw_caption(im, c[0], age=c[1])
    except Exception as e:
        print('cap', e)
    cam = fr['cam']
    msg = [f'g={g:.3f} {sid} t={t:.2f} items={len(fr["items"])} render {dt2:.2f}s fov={cam["fov"]:.1f}']
    for k, p in (fr.get('_dbg') or {}).items():
        sty = STY.get(k, 'stu6' if k == 'stu' else k)
        if k == 'stu' and sid == 'S03' and g >= timing.CUE['s03_b3']:
            sty = 'stu3'
        hc = project(cam, A.head_center(sty, p)); ht = project(cam, A.head_top(sty, p))
        c=A.head_center(sty, p); sc=float(p.get('scale',1.0))*(1.08 if sty=='teacher' else 1.0)
        a=project(cam,(c[0],c[1]+0.6*sc,c[2])); b=project(cam,(c[0],c[1]-0.6*sc,c[2]))
        msg.append(f'  {k}: head ({hc[0]:.0f},{hc[1]:.0f}) face {abs(a[1]-b[1]):.0f}px hairtop_y {ht[1]:.0f}')
    for o in fr['overlay']:
        if o.get('kind') == 'battery':
            msg.append(f'  badge {o["pct"]}% xy=({o["xy"][0]:.0f},{o["xy"][1]:.0f}) sc={o["scale"]:.2f}')
    print('\n'.join(msg))
    im = im.resize((int(1080 * scale), int(1920 * scale)))
    d = ImageDraw.Draw(im); d.rectangle([0, 0, im.width, 20], fill=(0, 0, 0)); d.text((4, 4), f'{sid} g={g:.3f}', fill=(255, 255, 0))
    tiles.append(im)
W = sum(t.width + 4 for t in tiles)
sheet = Image.new('RGB', (W, tiles[0].height), (30, 30, 30))
x = 0
for tl in tiles:
    sheet.paste(tl, (x, 0)); x += tl.width + 4
sheet.save(out); print(out)
