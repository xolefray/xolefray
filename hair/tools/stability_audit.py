"""Director QA: find frame-to-frame 'pops' that still frames cannot show.
For every consecutive frame pair with a steady camera, compare the non-static items (kind, colour, coarse position).
A high churn with a steady camera = things teleporting / reshuffling (as opposed to moving)."""
import sys, os, json, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import timing, shots

def pos_of(it):
    m = it.get('m')
    if m is not None:
        return np.asarray(m)[:3, 3]
    return np.asarray(it.get('pos', (0, 0, 0)), float)

def sig(items, static_ids):
    out = collections.Counter()
    for it in items:
        if id(it) in static_ids or it.get('billboard') or it.get('blend') == 'add':
            continue                                   # skip cached set pieces and fx sprites
        p = pos_of(it)
        out[(it.get('kind'), tuple(it.get('color', ())) if isinstance(it.get('color'), (tuple, list)) else None,
             int(np.floor(p[0] / 3)), int(np.floor(p[1] / 3)), int(np.floor(p[2] / 3)))] += 1
    return out

only = sys.argv[1:] or timing.ORDER
report = collections.defaultdict(list)
for sid in only:
    f0, f1 = round(timing.CUT[sid][0] * 30), round(timing.CUT[sid][1] * 30)
    prev = None
    for f in range(f0, f1):
        g = f / 30 + 1e-4
        fr = shots.SHOTS[sid](g - timing.CUT[sid][0], g)
        ids = {id(it) for it in fr['items']}
        cam = fr['cam']
        if prev is not None:
            pids, pitems, pcam = prev
            static = ids & pids
            steady = (np.linalg.norm(np.subtract(cam['pos'], pcam['pos'])) < 0.8 and
                      np.linalg.norm(np.subtract(cam['target'], pcam['target'])) < 0.8 and abs(cam.get('fov', 40) - pcam.get('fov', 40)) < 1.5)
            if steady:
                a, b = sig(pitems, static), sig(fr['items'], static)
                n = max(sum(a.values()), sum(b.values()), 1)
                churn = sum(((a - b) + (b - a)).values()) / n
                moved = sum(((a - b) + (b - a)).values())
                if churn > 0.30 and moved >= 16:
                    report[sid].append((round(f / 30, 2), round(churn, 2), moved))
        prev = (ids, fr['items'], cam)
    r = report[sid]
    if r:
        # merge into ranges
        rng = []; start = r[0][0]; last = r[0][0]; mx = r[0][1]
        for t, c, m in r[1:]:
            if t - last > 0.11:
                rng.append((start, last, mx)); start = t; mx = c
            last = t; mx = max(mx, c)
        rng.append((start, last, mx))
        print(sid, len(r), 'flagged frames:', ' '.join(f'{a:.2f}-{b:.2f}(max {c})' for a, b, c in rng), flush=True)
    else:
        print(sid, 'clean', flush=True)
