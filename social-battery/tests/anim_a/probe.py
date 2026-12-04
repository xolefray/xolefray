"""python3 probe.py g1 g2 ... [--full] [--tag x] -> prints dbg, items, warm render time; saves composed stills."""
import sys, time, os
ROOT = "/home/user/xolefray/social-battery"; sys.path.insert(0, ROOT)
import timing, frame, shots_a
args = [a for a in sys.argv[1:] if not a.startswith('--')]
full = '--full' in sys.argv
tag = sys.argv[sys.argv.index('--tag') + 1] if '--tag' in sys.argv else 'p'
if tag in args: args.remove(tag)
for a in args:
    g = float(a)
    sid, t = timing.shot_at(g)
    fr = shots_a.SHOTS[sid](t, g)
    R = frame.renderer(1080, 1920)
    R.render(fr); t0 = time.time(); R.render(fr); dt = time.time() - t0
    img, _, _ = frame.compose(g, w=1080 if full else 540, h=1920 if full else 960)
    out = f'{ROOT}/tests/anim_a/{tag}_{g:.3f}.png'; img.save(out)
    print(f'g={g:.3f} {sid} t={t:.3f} items={len(fr["items"])} warm={dt:.2f}s', fr.get('_dbg'), '->', out)
