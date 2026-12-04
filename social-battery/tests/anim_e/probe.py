"""python3 probe.py g1 g2 ... [--full]  -> renders composed stills (half scale) + prints measurements"""
import sys, time; sys.path.insert(0,'/home/user/xolefray/social-battery')
import frame, timing, shots_e as E, avatar as A
from engine import project
full='--full' in sys.argv
gs=[float(a) for a in sys.argv[1:] if not a.startswith('--')]
for g in gs:
    sid,t=timing.shot_at(g)
    fr=E.SHOTS[sid](t,g)
    t0=time.time(); img,_,_=frame.compose(g); dt=time.time()-t0
    if not full: img=img.resize((540,960))
    out=f'/home/user/xolefray/social-battery/tests/anim_e/p_{g:.3f}.png'; img.save(out)
    bs=[(o.get('pct'),tuple(round(v) for v in o['xy']),round(float(o['scale']),2)) for o in fr['overlay'] if o.get('kind')=='battery']
    print(f'{sid} g={g:.3f} items={len(fr["items"])} {dt:.2f}s badges={bs}', out)
