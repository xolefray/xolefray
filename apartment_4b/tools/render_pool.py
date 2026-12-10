"""Parallel renderer for the film: N workers pull 60-frame chunks of missing frames.
usage: python tools/render_pool.py <film dir> <workers> [S01 S02 ...]
"""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = os.path.abspath(sys.argv[1])
N = int(sys.argv[2])
SHOTS = sys.argv[3:] or ['S%02d' % i for i in range(1, 14)]
CHUNK = 60
PY = sys.executable
FR = os.path.join(ROOT, 'out', 'frames')
LOGD = os.path.join(ROOT, 'out', 'logs')
os.makedirs(LOGD, exist_ok=True)

# frame counts straight from the shot modules
q = ("import sys; sys.path.insert(0, r'%s'); from blk.render import load_shot\n"
     "for s in %r:\n"
     "    m = load_shot(r'%s/shots/' + s + '.py'); print(m.NAME, m.FRAMES)") % (ROOT, SHOTS, ROOT)
out = subprocess.run([PY, '-c', q], cwd=ROOT, capture_output=True, text=True, check=True).stdout
frames = {l.split()[0]: int(l.split()[1]) for l in out.splitlines() if l.startswith('S')}

chunks = []
for sid, n in frames.items():
    d = os.path.join(FR, sid)
    miss = [f for f in range(n) if not (os.path.exists(os.path.join(d, '%05d.png' % f))
                                        and os.path.getsize(os.path.join(d, '%05d.png' % f)) > 0)]
    # contiguous runs, split to <= CHUNK
    run = []
    for f in miss:
        if run and (f != run[-1] + 1 or len(run) >= CHUNK):
            chunks.append((sid, run[0], run[-1]))
            run = []
        run.append(f)
    if run:
        chunks.append((sid, run[0], run[-1]))

total = sum(b - a + 1 for _, a, b in chunks)
print('shots:', frames, flush=True)
print('%d frames to render in %d chunks, %d workers' % (total, len(chunks), N), flush=True)
t0 = time.time()
done = [0]


def work(c):
    sid, a, b = c
    log = os.path.join(LOGD, '%s_%05d_%05d.log' % (sid, a, b))
    cmd = [PY, '-m', 'blk.render', 'shots/%s.py' % sid, str(a), str(b), '--samples', '2', '--pct', '100']
    for attempt in range(2):     # second pass skips frames already written
        with open(log, 'a') as lf:
            rc = subprocess.call(cmd, cwd=ROOT, stdout=lf, stderr=subprocess.STDOUT)
        ok = all(os.path.exists(os.path.join(FR, sid, '%05d.png' % f)) for f in range(a, b + 1))
        if ok:
            return c, 0
    return c, rc or 1


fails = []
with ThreadPoolExecutor(N) as ex:
    for fut in as_completed([ex.submit(work, c) for c in chunks]):
        (sid, a, b), rc = fut.result()
        done[0] += b - a + 1
        el = time.time() - t0
        print('%s %d-%d %s | %d/%d frames | %.1f min' % (sid, a, b, 'ok' if rc == 0 else 'FAILED rc=%d' % rc,
                                                        done[0], total, el / 60), flush=True)
        if rc:
            fails.append((sid, a, b))
print('DONE in %.1f min, failed chunks: %s' % ((time.time() - t0) / 60, fails or 'none'), flush=True)
sys.exit(1 if fails else 0)
