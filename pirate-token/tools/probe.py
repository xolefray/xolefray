"""Numbers instead of pictures (cheap to read): what is where, at the moments that matter.

  python3 tools/probe.py S05 [S06 ...] [--step 0.5] [--time]

For each shot it samples the cut, every cue inside the shot (+0.05 s) and the last frame (or every --step s) and
prints: global time, item count, warm render seconds (--time) and the frame's `_dbg` dict, with FLAGS for
anything measured that sits in the caption band or outside the phone-safe area.

Convention for shot functions: put what you measure in fr['_dbg'] (the renderer ignores it):
    fr['_dbg'] = {'milo': face_px(cam, 'milo', pose), 'token': (x, y, size_px), ...}        # (x, y, size) tuples
or  fr['_dbg'] = {'style': 'milo', 'pose': pose, 'cam': cam}                                 # measured here
Use this before opening any PNG: fix the numbers first, then look at ONE sheet.
"""
import sys, os, time, argparse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import timing, shots
from engine import project
import avatar as A
import overlay as O

BAND = (getattr(O, 'CAP_Y0', 480), getattr(O, 'CAP_Y1', 700))      # caption band
SAFE_X = (60, 950)                                                  # phone-safe columns
SAFE_Y = (160, 1590)                                                # below the top bar, above the bottom UI


def face_px(cam, style, pose):
    """-> (x, y of the head centre, height of the head block in px, hair / hat not counted) from the shot camera."""
    import cast
    hc = A.head_center(style, pose)
    k = 0.6 * float(pose.get('scale', 1.0)) * float(cast.STYLES[style].get('scale') or 1.0)
    c = project(cam, hc)
    a = project(cam, (hc[0], hc[1] + k, hc[2])); b = project(cam, (hc[0], hc[1] - k, hc[2]))
    return round(c[0]), round(c[1]), round(abs(a[1] - b[1]))


def flags(x, y, size):
    out = []
    top, bot = y - size / 2, y + size / 2
    if bot > BAND[0] and top < BAND[1]:
        out.append('IN CAPTION BAND')
    if x - size / 2 < SAFE_X[0] or x + size / 2 > SAFE_X[1]:
        out.append('OUTSIDE SAFE X')
    if top < SAFE_Y[0] or bot > SAFE_Y[1]:
        out.append('OUTSIDE SAFE Y')
    return out


def describe(dbg):
    parts = []
    if not dbg:
        return 'no _dbg'
    if 'pose' in dbg and 'cam' in dbg and 'style' in dbg:
        dbg = dict(dbg, face=face_px(dbg['cam'], dbg['style'], dbg['pose']))
    for k, v in dbg.items():
        if isinstance(v, (tuple, list)) and len(v) == 3 and all(isinstance(n, (int, float)) for n in v):
            f = flags(*v)
            parts.append(f"{k}=({v[0]:.0f},{v[1]:.0f}) {v[2]:.0f}px" + (' !' + ', '.join(f) if f else ''))
        elif isinstance(v, (tuple, list)) and len(v) == 2 and all(isinstance(n, (int, float)) for n in v):
            parts.append(f"{k}=({v[0]:.0f},{v[1]:.0f})")
    return '  '.join(parts) if parts else 'nothing measurable in _dbg'


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('shots', nargs='+'); ap.add_argument('--step', type=float, default=0.0)
    ap.add_argument('--time', action='store_true', help='also render each sample (warm) and print seconds')
    a = ap.parse_args()
    R = None
    for sid in (timing.ORDER if a.shots == ['ALL'] else a.shots):
        s, e = timing.CUT[sid]
        if a.step > 0:
            ts = [('', s + i * a.step) for i in range(int((e - s) / a.step) + 1)]
        else:
            ts = [('cut', s)] + sorted(((k, v + 0.05) for k, v in timing.CUE.items() if s < v + 0.05 < e - 1 / 30),
                                       key=lambda kv: kv[1]) + [('last', e - 1 / 30)]
        fn = shots.SHOTS[sid]
        merged = {}
        for name, g in ts:                                # several cues on one frame -> one line
            merged.setdefault(round(g * 30), [g, []])[1].append(name)
        for g, names in merged.values():
            name = '+'.join(n for n in names if n)[:28]
            fr = fn(g - s, g)
            line = f"{sid} g={g:7.3f} {name:<28} items={len(fr['items']):5d}"
            if a.time:
                if R is None:
                    from engine import Renderer
                    R = Renderer(1080, 1920)
                R.render(fr); t0 = time.time(); R.render(fr); line += f" {time.time() - t0:.2f}s"
            print(line, ' ', describe(fr.get('_dbg')))
