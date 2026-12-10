"""render.py - render a shot module's frames to out/frames/<shot>/%05d.png (resumable: existing frames skipped).

    EGL_PLATFORM=surfaceless python3 -m blk.render shots/demo.py                 # all frames
    EGL_PLATFORM=surfaceless python3 -m blk.render shots/demo.py 0 89 --step 5   # every 5th of 0..89
    options: --samples 2  --pct 100 (resolution %)  --force (re-render existing)  --out out/frames
Run from red_signal/. Shot module: build() once, pose(t) per frame (t = frame / 30 s, local time),
FRAMES (count), optional LOOK (looks.apply name, applied after build) and NAME (default: file stem).
Prints one line per frame + a summary; per-frame seconds also saved to <out>/<shot>/_timing.json.
"""
import argparse
import importlib.util
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import bpy  # noqa: E402
from blk import core as C, looks  # noqa: E402


def load_shot(path):
    path = os.path.abspath(path)
    name = os.path.splitext(os.path.basename(path))[0]
    spec = importlib.util.spec_from_file_location('shot_' + name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, 'NAME'):
        mod.NAME = name
    return mod


def render_shot(path, start=0, end=None, step=1, samples=2, pct=100, force=False, out=None):
    shot = load_shot(path)
    out_dir = os.path.abspath(os.path.join(out or os.path.join(ROOT, 'out', 'frames'), shot.NAME))
    os.makedirs(out_dir, exist_ok=True)
    end = (getattr(shot, 'FRAMES', 1) - 1) if end is None else end
    todo = [f for f in range(start, end + 1, step)
            if force or not (os.path.exists(os.path.join(out_dir, '%05d.png' % f))
                             and os.path.getsize(os.path.join(out_dir, '%05d.png' % f)) > 0)]
    if not todo:
        print('[render] %s: nothing to do' % shot.NAME)
        return []
    C.reset(samples=samples, res_pct=pct)
    shot.build()
    if getattr(shot, 'LOOK', None) and 'look' not in bpy.context.scene.keys():
        looks.apply(shot.LOOK)
    sc = bpy.context.scene
    times = []
    for f in todo:
        t0 = time.time()
        shot.pose(f / C.FPS)
        post = sc.get('post')          # read per frame: looks.switch()/looks.peephole() may change it mid-shot
        dst = os.path.join(out_dir, '%05d.png' % f)
        tmp = dst + '.tmp.png'
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        if post:
            looks.post(tmp, post, seed=f)
        os.replace(tmp, dst)
        dt = time.time() - t0
        times.append((f, dt))
        print('[render] %s %05d  %.2fs' % (shot.NAME, f, dt), flush=True)
    tp = os.path.join(out_dir, '_timing.json')
    old = json.load(open(tp)) if os.path.exists(tp) else {}
    old.update({str(f): round(dt, 3) for f, dt in times})
    json.dump(old, open(tp, 'w'), indent=0)
    warm = [dt for _, dt in times[1:]] or [times[0][1]]
    print('[render] %s: %d frames, first %.2fs, mean after first %.2fs/frame' %
          (shot.NAME, len(times), times[0][1], sum(warm) / len(warm)))
    return times


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('shot')
    ap.add_argument('start', nargs='?', type=int, default=0)
    ap.add_argument('end', nargs='?', type=int, default=None)
    ap.add_argument('--step', type=int, default=1)
    ap.add_argument('--samples', type=int, default=2)
    ap.add_argument('--pct', type=int, default=100)
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--out', default=None)
    a = ap.parse_args(argv)
    render_shot(a.shot, a.start, a.end, a.step, a.samples, a.pct, a.force, a.out)


if __name__ == '__main__':
    main()
