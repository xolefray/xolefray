import sys; sys.path.insert(0, '/home/user/xolefray/heist')
import shots_a as A
from frame import renderer
from PIL import Image
R = renderer(540, 960)
ims = []
for az, hy in [(10, -25), (-10, -30), (130, 25), (150, 30)]:
    A.CAM_S03C_AZ = az
    orig = A.crouch_pose
    def cp(g, still=False, hy=hy):
        q = orig(g, still); q['head_yaw'] = hy; return q
    A.crouch_pose = cp
    fr = A._s03_c(15.5)
    print(az, fr['_dbg'])
    ims.append(R.render(fr))
    A.crouch_pose = orig
W = Image.new('RGB', (540 * len(ims), 960))
for i, im in enumerate(ims):
    W.paste(im, (540 * i, 0))
W.resize((270 * len(ims), 480)).save('/home/user/xolefray/heist/tests/anim_a/az.png')
