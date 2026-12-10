import subprocess, sys
from PIL import Image, ImageDraw
D = '/home/user/xolefray/heist/tests/anim_c/'
def strip(times, out, sc=0.25, cols=None):
    tiles = []
    for i, (lab, g) in enumerate(times):
        p = D + 'st_%d.png' % i
        subprocess.run([sys.executable, '/home/user/xolefray/heist/tools/still.py', '%.4f' % g, p], check=True, capture_output=True)
        im = Image.open(p).convert('RGB'); im = im.resize((int(im.width * sc), int(im.height * sc)))
        d = ImageDraw.Draw(im); d.rectangle([0, 0, im.width, 18], fill=(0, 0, 0)); d.text((4, 3), '%s %.3f' % (lab, g), fill=(255, 255, 0))
        tiles.append(im)
    cols = cols or len(tiles); rows = (len(tiles) + cols - 1) // cols
    w, h = tiles[0].size
    S = Image.new('RGB', (w * cols, h * rows), (20, 20, 20))
    for i, t in enumerate(tiles):
        S.paste(t, ((i % cols) * w, (i // cols) * h))
    S.save(out)
if __name__ == '__main__':
    import json
    strip(json.loads(sys.argv[1]), sys.argv[2], float(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else None)
