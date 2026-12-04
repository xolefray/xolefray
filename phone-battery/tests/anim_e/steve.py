import sys; sys.path.insert(0, '/home/user/xolefray/phone-battery')
from engine import Renderer, project
import avatar as A, critters as C, set_park as K, set_phone as SP
from PIL import Image
R = Renderer(540, 960)
TL = K.TILT; cp, cy = TL['car_rest'], TL['yaw']['car_rest']
ims = []
for dist, ahead, up, fov, hy in [(15, 2.6, 0.3, 36, 60), (14, 1.2, 0.3, 32, 60), (16, 0.5, 0.5, 30, 75), (14, 2.0, 1.0, 30, 45), (18, 1.0, 0.6, 26, 70)]:
    cam = C.car_window_cam(cp, cy, 0, dist=dist, ahead=ahead, up=up, fov=fov); cam['roll'] = 90
    sp = C.car_driver_pose(cp, cy, roll=0, wave=0.3, t=0, head_yaw=hy, face='deadpan')
    fr = {'cam': cam, 'items': K.tilt_items(1.0) + C.car_items(cp, cy) + A.avatar_items('steve', sp), **SP.phone_look(61, 0, center=cp)}
    a = project(cam, A.head_center('steve', sp)); b = project(cam, A.head_top('steve', sp))
    print(dist, ahead, up, fov, hy, [round(v) for v in a[:2]], round(2 * ((a[0]-b[0])**2 + (a[1]-b[1])**2) ** .5))
    ims.append(R.render(fr))
sh = Image.new('RGB', (540 * len(ims), 960))
for i, im in enumerate(ims): sh.paste(im, (540 * i, 0))
sh.resize((270 * len(ims), 480)).save('/home/user/xolefray/phone-battery/tests/anim_e/steve.png')
