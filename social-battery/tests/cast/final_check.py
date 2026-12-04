"""Full-size 1080x1920 check of the S14 beat: Milo frozen mid-wave beside a bench, Maya tipped over on it."""
import sys
sys.path.insert(0, '/home/user/xolefray/social-battery/tests/cast')
sys.argv = [sys.argv[0], '--full']
import sheets as S
import avatar as A
from PIL import ImageDraw
from engine import project

seat = 1.6
items = S.floor((120, 196, 96)) + S.bench(seat, -1.5, 6.5, -0.9, 0.9)
mp = A.frozen_wave({'pos': (-4.6, 0, 0.8), 'yaw': 35})
for k, out in ((0.0, 'final_k0.png'), (1.0, 'final_k1.png')):
    yp = A.tip_over({'pos': (0, 0, 0), 'face': 'tired_laugh' if k == 0 else 'off', 'desat': k}, k, seat, 'r')
    it = items + A.avatar_items('milo', mp) + A.avatar_items('maya', yp)
    cam = {'pos': (-7.0, 6.5, 22.0), 'target': (0.2, 3.4, 0.0), 'fov': 40}
    im = S.R(1080, 1920).render(S.frame(cam, it, (1, 0, 0), 20))
    d = ImageDraw.Draw(im)
    for sty, p in (('milo', mp), ('maya', yp)):
        x, y, _ = project(cam, A.head_peak(sty, p, 0.5), 1080, 1920)
        d.rounded_rectangle((x - 60, y - 26, x + 60, y + 26), 10, outline=(255, 40, 40), width=5)
    d.rectangle((0, 480, 1080, 700), outline=(255, 0, 255), width=3)
    im.save(S.OUT + out)
