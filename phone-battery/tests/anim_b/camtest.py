"""python3 tests/anim_b/camtest.py out.png ATTR g 'cam-dict' ['cam-dict' ...]: render one shot time with alternative cameras."""
import sys, os, ast
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from PIL import Image
import shots_b as B, frame, overlay, timing
out, attr, g = sys.argv[1], sys.argv[2], float(sys.argv[3])
tiles = []
for cs in sys.argv[4:]:
    setattr(B, attr, ast.literal_eval(cs))
    sid, t = timing.shot_at(g)
    fr = B.SHOTS[sid](t, g)
    im = frame.renderer(1080, 1920).render(fr)
    if fr.get('overlay'):
        im = overlay.draw_overlays(im, fr['overlay'], g)
    print(cs, fr.get('_dbg'))
    tiles.append(im.resize((432, 768)))
sh = Image.new('RGB', (436 * len(tiles), 768))
for i, im in enumerate(tiles):
    sh.paste(im, (436 * i, 0))
sh.save(out)
