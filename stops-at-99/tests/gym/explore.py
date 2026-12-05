import sys, os, math
sys.path.insert(0, '/home/user/xolefray/stops-at-99')
sys.argv = [sys.argv[0]] + sys.argv[1:]
import tests.gym.sheet as S
import props_gym as G
spec = eval(sys.argv[1])          # list of (label, az, dist, h, ty, fov, head_yaw)
ims = []
for lab, az, dist, h, ty, fov, hy in spec:
    rig = G.bench_rig(G.GYM['bench'], G.GYM['yaw']['bench'], 0.0, 0.3, 0.6)
    pose = dict(rig['pose']); pose['head_yaw'] = hy; pose['face'] = 'scream'
    items = list(S.T.town_items()) + rig['items'] + S.A.avatar_items(S.LIFTER, pose)
    items += G.prop('day_sign', pos=G.GYM['sign'], rot=(G.GYM['yaw']['sign'], 0, 0))
    b = G.GYM['bench']; a = math.radians(az)
    tgt = (b[0], ty, b[2] + G.Z_SH)
    c = S.cam((tgt[0] + dist * math.sin(a), h, tgt[2] + dist * math.cos(a)), tgt, fov)
    print(lab, c)
    ims.append(S.render({'cam': c, 'items': items, **S.look('day', center=b, radius=26)}, lab, guide=True))
S.contact(ims, sys.argv[2], cols=len(ims))
