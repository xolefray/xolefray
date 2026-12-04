import sys, time
sys.path.insert(0, '/home/user/xolefray/phone-battery')
from PIL import Image
import frame, shots_c as S, overlay as O
from timing import CUE
R = frame.renderer(1080, 1920)
cams = eval(sys.argv[2]); g = float(eval(sys.argv[3], {'CUE': CUE})); attr = sys.argv[4]
tiles = []
for c in cams:
    setattr(S, attr, c); S.DBG.clear()
    fr = S.SHOTS[sys.argv[5]](0, g)
    im = R.render(fr)
    if fr.get('overlay'): im = O.draw_overlays(im, fr['overlay'], g)
    print(c, S.DBG)
    tiles.append(im.resize((432, 768)))
sh = Image.new('RGB', (436 * len(tiles), 768), (0, 0, 0))
for i, t in enumerate(tiles): sh.paste(t, (436 * i, 0))
sh.save(sys.argv[1])
