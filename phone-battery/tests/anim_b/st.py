"""python3 tests/anim_b/st.py out.png g1 g2 ... [--scale 0.5] [--nocap]
Composes frames exactly like the film (frame.compose), tiles them, prints _dbg + warm render time."""
import sys, os, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw
import timing, frame, overlay, shots_b

def compose(g, captions=True):
    sid, t = timing.shot_at(g)
    fr = shots_b.SHOTS[sid](t, g)
    img = frame.renderer(1080, 1920).render(fr)
    if fr.get('overlay'):
        img = overlay.draw_overlays(img, fr['overlay'], g)
    if captions:
        c = frame.caption_at(g, sid)
        if c:
            img = overlay.draw_caption(img, c[0], age=c[1])
    return img, sid, t


args = [a for a in sys.argv[1:]]
scale = 0.5
if '--scale' in args:
    i = args.index('--scale'); scale = float(args[i + 1]); del args[i:i + 2]
nocap = '--nocap' in args
args = [a for a in args if a != '--nocap']
out = args[0]
gs = []
for a in args[1:]:
    if a in timing.CUE:
        gs.append(timing.CUE[a])
    else:
        gs.append(float(a))
tiles = []
R = frame.renderer(1080, 1920)
for g in gs:
    sid, t = timing.shot_at(g)
    fr = shots_b.SHOTS[sid](t, g)
    t0 = time.time(); R.render(fr); dt = time.time() - t0
    img, sid, t = compose(g, captions=not nocap)
    w, h = int(1080 * scale), int(1920 * scale)
    img = img.resize((w, h))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, 20], fill=(0, 0, 0)); d.text((4, 4), f'{sid} g={g:.3f}', fill=(255, 255, 0))
    tiles.append(img)
    print(f'{sid} g={g:.3f} t={t:.3f} items={len(fr["items"])} warm={dt:.2f}s dbg={fr.get("_dbg")}')
cols = min(len(tiles), int(sys.argv[sys.argv.index('--cols') + 1]) if '--cols' in sys.argv else 6)
rows = (len(tiles) + cols - 1) // cols
w, h = tiles[0].size
sheet = Image.new('RGB', (cols * (w + 4), rows * (h + 4)), (30, 30, 30))
for i, im in enumerate(tiles):
    sheet.paste(im, ((i % cols) * (w + 4), (i // cols) * (h + 4)))
sheet.save(out); print(out)
