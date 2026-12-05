"""python3 probe.py <g> [<g> ...] [--scale 0.5] [--tag name] [--nocap] -> renders + prints _dbg per frame."""
import sys, os, time
ROOT = '/home/user/xolefray/pirate-token'
sys.path.insert(0, ROOT)
import frame, timing, shots
args = sys.argv[1:]
scale = 0.5
tag = 'p'
cap = True
if '--scale' in args:
    i = args.index('--scale'); scale = float(args[i + 1]); del args[i:i + 2]
if '--tag' in args:
    i = args.index('--tag'); tag = args[i + 1]; del args[i:i + 2]
if '--nocap' in args:
    args.remove('--nocap'); cap = False
for a in args:
    g = float(a) if a[0].isdigit() else timing.CUE[a.split('+')[0]] + (float(a.split('+')[1]) if '+' in a else 0)
    sid, t = timing.shot_at(g)
    fr = shots.SHOTS[sid](t, g)
    t0 = time.time(); img, _, _ = frame.compose(g, captions=cap); dt = time.time() - t0
    t0 = time.time(); img, _, _ = frame.compose(g, captions=cap); dt2 = time.time() - t0
    if scale != 1.0:
        img = img.resize((int(1080 * scale), int(1920 * scale)))
    out = f'{ROOT}/tests/anim_a/{tag}_{g:.3f}.png'
    img.save(out)
    print(out, sid, f't={t:.2f}', f'{dt2:.2f}s', fr.get('_dbg'))
