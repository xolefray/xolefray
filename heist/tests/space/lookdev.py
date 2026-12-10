"""Look-dev for set_space: every CAM.  python3 tests/space/lookdev.py [name ...]
-> tests/space/<name>.png + tests/space/views.png (contact sheet; magenta lines = subject band 250-1080 and the
caption band 1105-1330)."""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from PIL import Image, ImageDraw
from engine import Renderer
import set_space as S

OUT = os.path.join(ROOT, 'tests', 'space')
R = Renderer(1080, 1920)
ONLY = sys.argv[1:]

SHOTS = [  # (name, cam, scene kwargs, t)
    ('mars_approach', 'mars', dict(scene='mars', bonk_t=1.0), 0.75),
    ('mars_bonk', 'mars', dict(scene='mars', bonk_t=1.0), 1.12),
    ('galaxy_start', 'galaxy', dict(scene='galaxy', probe=0.15), 0.5),
    ('galaxy_zip', 'galaxy', dict(scene='galaxy', probe=0.7), 0.5),
    ('earth_recoil0', 'earth_recoil', dict(scene='earth', recoil=0.0, blast_t=0.1), 0.0),
    ('earth_recoil1', 'earth_recoil', dict(scene='earth', recoil=1.0, blast_t=1.0), 1.0),
    ('earth_ice_half', 'earth_ice', dict(scene='earth', ice=0.5, moon=False, orbit=False), 0.0),
    ('earth_ice', 'earth_ice', dict(scene='earth', ice=1.0, moon=False, orbit=False), 0.0),
]


def guides(im):
    d = ImageDraw.Draw(im)
    for y in (250, 1080, 1105, 1330):
        d.line([(0, y), (1080, y)], fill=(255, 0, 255), width=3)
    return im


ims = []
for name, cam, kw, t in SHOTS:
    if ONLY and name not in ONLY:
        continue
    items = S.space_scene(t, **kw)
    fr = dict(S.SPACE_LOOK, cam=S.CAMS[cam], items=items)
    t0 = time.time()
    im = R.render(fr)
    print(name, len(items), 'items', f'{time.time() - t0:.2f}s')
    im.save(os.path.join(OUT, name + '.png'))
    ims.append((name, guides(im.copy())))

if not ONLY:
    W, H = 360, 640
    rows = (len(ims) + 3) // 4
    sheet = Image.new('RGB', (W * 4, (H + 30) * rows), (20, 20, 24))
    d = ImageDraw.Draw(sheet)
    for i, (n, im) in enumerate(ims):
        x, y = (i % 4) * W, (i // 4) * (H + 30)
        sheet.paste(im.resize((W, H)), (x, y + 30))
        d.text((x + 8, y + 8), n, fill=(255, 255, 255))
    sheet.save(os.path.join(OUT, 'views.png'))
