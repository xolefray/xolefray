"""Project landmarks for a cam: python3 tests/safehouse/probe.py 'px,py,pz' 'tx,ty,tz' fov  (basement-local coords)"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from engine import project
import set_safehouse as S
B = S.BASE
def run(cam):
    hc = B['handler_crouch']
    pts = {'faucet': B['faucet'], 'handler_head': (hc[0], 3.4, hc[2]), 'milo_tip_head': B['chair_tipped_head'],
           'calendar': B['calendar'], 'bulb': S.bulb_point(0)}
    for k, p in pts.items():
        x, y, d = project(cam, p)
        print(f'{k:14s} {x:7.0f} {y:7.0f} {d:6.1f}')
if __name__ == '__main__':
    if len(sys.argv) > 3:
        P = [float(v) for v in sys.argv[1].split(',')]
        T = [float(v) for v in sys.argv[2].split(',')]
        run(S._cam(S._b(P), S._b(T), float(sys.argv[3])))
    else:
        run(S.CAMS[sys.argv[1] if len(sys.argv) > 1 else 'action_wide'])
