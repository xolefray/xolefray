import sys, math
sys.path.insert(0, '/home/user/xolefray/stops-at-99')
import tests.gym.sheet as S
import props_gym as G
spec = eval(sys.argv[1])     # list of (label, cam, pose_overrides, k)
ims = []
for lab, c, po, k in spec:
    rig = G.bench_rig(G.GYM['bench'], G.GYM['yaw']['bench'], k, 0.3, 0.6 if k < 1 else 0)
    pose = dict(rig['pose']); pose.update(po)
    items = list(S.T.town_items()) + rig['items'] + S.A.avatar_items(S.LIFTER, pose)
    items += G.prop('day_sign', pos=G.GYM['sign'], rot=(G.GYM['yaw']['sign'], 0, 0))
    ims.append(S.render({'cam': c, 'items': items, **S.look('day', center=G.GYM['bench'], radius=26)}, lab, guide=True))
    from engine import project
    for nm, p in (('face', rig['face']), ('gap', rig['gap_point']), ('top', rig['truck_top'])):
        print(lab, nm, [round(v) for v in project(c, p)[:2]])
S.contact(ims, sys.argv[2], cols=len(ims))
