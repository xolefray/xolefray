import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from PIL import Image
from engine import Renderer
import avatar as A
from world import look
names = ['gymbro', 'gymbro', 'baker', 'sneezer', 'worker', 'richkid1', 'richkid2', 't3']
r = Renderer(w=540, h=960)
sheet = Image.new('RGB', (540 * 4 // 2, 960 * 2 // 2))
for i, n in enumerate(names):
    pose = {'pos': (0, 0, 0), 'yaw': 20 if i != 1 else -150}
    if i == 1:
        pose.update(no_arms=True, face='smug')
    if n == 'sneezer':
        pose.update(flush=0.8, pitch=-14, head_pitch=-20, face='eyes_shut')
    items = A.avatar_items(n, pose)
    fr = {'cam': {'pos': (0, 4.0, 11.5), 'target': (0, 2.9, 0), 'fov': 42}, 'items': items, **look('day', center=(0, 0, 0), radius=12)}
    img = r.render(fr).resize((270, 480))
    sheet.paste(img, ((i % 4) * 270, (i // 4) * 480))
sheet.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cast99.png'))
