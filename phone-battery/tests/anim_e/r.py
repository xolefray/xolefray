"""python3 r.py out_prefix g1 g2 ... [--scale 0.5] [--nocap]: composed stills + timing + shots_e.DBG info."""
import sys, os, time
ROOT = '/home/user/xolefray/phone-battery'
sys.path.insert(0, ROOT)
import frame, shots_e
args = [a for a in sys.argv[1:]]
scale = 0.5
if '--scale' in args:
    i = args.index('--scale'); scale = float(args[i + 1]); del args[i:i + 2]
cap = '--nocap' not in args
args = [a for a in args if a != '--nocap']
pre = args[0]
for a in args[1:]:
    from timing import CUE
    g = CUE[a] if a in CUE else float(a)
    shots_e.DBG.clear()
    t0 = time.time(); frame.compose(g, captions=cap); t1 = time.time()
    img, sid, t = frame.compose(g, captions=cap); t2 = time.time()
    if scale != 1:
        img = img.resize((int(1080 * scale), int(1920 * scale)))
    out = f'{ROOT}/tests/anim_e/{pre}_{g:.2f}.png'
    img.save(out)
    print(f'{out} {sid} t={t:.2f} first {t1-t0:.2f}s warm {t2-t1:.2f}s', dict(shots_e.DBG))
