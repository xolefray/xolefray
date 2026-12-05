import sys, os, importlib.util
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # project root
sys.path.insert(0, ROOT)
spec = importlib.util.spec_from_file_location('sheet', ROOT + '/tests/loot/sheet.py'); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
T = S.T
V = {'E': dict(arm=(70, -22), elev=140, roll=30, grip=-1.3, tx=-0.5, splay=0),
     'G': dict(arm=(62, -24), elev=135, roll=70, grip=-1.35, tx=-0.35, splay=25),
     'H': dict(arm=(55, -20), elev=128, roll=90, grip=-1.45, tx=-0.3, splay=35),
     'I': dict(arm=(66, -26), elev=140, roll=-60, grip=-1.4, tx=-0.4, splay=22)}
ims = []
L = S.look('day', center=(0, 0, 0))
for k, v in V.items():
    p = {'pos': (0, 0, 0), 'yaw': 0, 'face': 'bored', 'arm_r': v['arm']}
    p['prop_r'] = T._hand_spec(p, 'r', v['elev'], roll=v['roll'], grip=v['grip'], toward_x=v['tx'], splay=v['splay'])
    it = S.ground() + S.kid('milo', p) + T.prop('helmet', m=T.helmet_m('milo', p), lamp=0.5)
    ims.append(S.render({'cam': S.cam((5.0, 4.0, 11.5), (0, 3.4, 0), 36), 'items': it, **L}, k + ' 3/4'))
    ims.append(S.render({'cam': S.cam((-5.0, 4.0, 11.5), (0, 3.4, 0), 36), 'items': it, **L}, k + ' 3/4 L'))
    ims.append(S.render({'cam': S.cam((0.0, 3.0, 12.5), (0, 3.4, 0), 36), 'items': it, **L}, k + ' front low'))
    ims.append(S.render({'cam': S.cam((11.0, 4.0, 1.5), (0, 3.4, 0), 36), 'items': it, **L}, k + ' side'))
S.contact(ims, 'try_carry', cols=8)
