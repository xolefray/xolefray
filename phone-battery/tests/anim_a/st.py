"""python3 tests/anim_a/st.py name t1 t2 ... [--scale 0.5] [--cue s01_b1+0.2 ...] -> tests/anim_a/<name>.png sheet + dbg"""
import sys, os, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT); os.chdir(ROOT)
from PIL import Image, ImageDraw
import timing, frame, shots, overlay
args = sys.argv[1:]
name = args.pop(0)
scale = 0.5
if '--scale' in args:
    i = args.index('--scale'); scale = float(args[i + 1]); del args[i:i + 2]
times = []
for a in args:
    if a[0].isalpha():
        if '+' in a: c, o = a.split('+'); times.append(timing.CUE[c] + float(o))
        elif '-' in a[1:] and a.rsplit('-', 1)[1].replace('.', '').isdigit(): c, o = a.rsplit('-', 1); times.append(timing.CUE[c] - float(o))
        else: times.append(timing.CUE[a])
    else:
        times.append(float(a))
tiles = []
R = frame.renderer(1080, 1920)
for g in times:
    sid, t = timing.shot_at(g)
    fr = shots.SHOTS[sid](t, g)
    t0 = time.time(); im = R.render(fr); dt = time.time() - t0
    if fr.get('overlay'):
        im = overlay.draw_overlays(im, fr['overlay'], g)
    c = frame.caption_at(g, sid)
    if c: im = overlay.draw_caption(im, c[0], age=c[1])
    print(f'g={g:.3f} {sid} t={t:.2f} items={len(fr["items"])} render={dt:.2f}s dbg={fr.get("_dbg")}')
    im = im.resize((int(1080 * scale), int(1920 * scale)))
    d = ImageDraw.Draw(im); d.rectangle([0, 0, im.width, 18], fill=(0, 0, 0)); d.text((3, 3), f'{sid} g={g:.2f}', fill=(255, 255, 0))
    tiles.append(im)
w, h = tiles[0].size
cols = min(len(tiles), 6); rows = (len(tiles) + cols - 1) // cols
sh = Image.new('RGB', (cols * (w + 4), rows * (h + 4)), (30, 30, 30))
for i, im in enumerate(tiles): sh.paste(im, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
sh.save(f'{ROOT}/tests/anim_a/{name}.png'); print('saved', name)
