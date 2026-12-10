import sys, hashlib, json, os
sys.path.insert(0, '/home/user/xolefray/leg')
import numpy as np, toon as T
def dig(items):
    h = hashlib.sha1()
    for it in items:
        for k in sorted(it):
            v = it[k]
            if isinstance(v, np.ndarray): v = np.round(v, 6).tobytes()
            elif k == 'img': v = 'img'
            else: v = repr(v)
            h.update(k.encode()); h.update(v if isinstance(v, bytes) else v.encode())
    return h.hexdigest()
poses = [{}, T.walk({}, 0.3), T.run({'yaw': 30}, 0.2), T.sit({}), T.plank({}, 90, y=1), T.crouch({}),
         T.chug_overhead({}, 0.5), T.drink({}, 'r', 1), T.shiver({}, 0.1), {'face': 'angry', 'ice': 1},
         {'head_scale': 2, 'hand_r': 'thumb', 'frost': .5}, T.lie_back({}), {'glow': 1, 'desat': .5}]
styles = [s for s in sorted(T.TOON_STYLES) if s in json.load(open(sys.argv[2]))] if len(sys.argv) > 2 else sorted(T.TOON_STYLES)
out = {s: [dig(T.avatar_items(s, p)) for p in poses] for s in styles}
if sys.argv[1] == 'save':
    json.dump(out, open('/home/user/xolefray/leg/tests/cast/leg_tmp/digest_before.json', 'w'))
    print('saved', len(out))
else:
    ref = json.load(open('/home/user/xolefray/leg/tests/cast/leg_tmp/digest_before.json'))
    bad = [(s, i) for s in ref for i, d in enumerate(ref[s]) if out.get(s, [None]*99)[i] != d]
    print('styles', len(ref), 'poses', len(poses), 'mismatches', bad)
