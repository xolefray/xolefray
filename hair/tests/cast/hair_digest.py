"""Backward-compat digest for the hair additions: every pre-hair style x poses -> sha of built items.
Usage: python3 tests/cast/hair_digest.py [save|check]"""
import hashlib, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
import numpy as np
import toon as T
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hair_digest_base.txt')
POSES = [{}, T.walk({}, 0.3), T.run({}, 0.2), T.flail({}, 0.1), T.sit({}), T.crouch({}), {'face': 'shocked', 'mouth': 0.5},
         {'face': 'grin_wide'}, {'face': 'eyes_squeeze', 'blink': 0.3}, {'face': 'panicked', 'look': (0.5, 0.2)},
         {'face': 'jaw_unhinged'}, {'face': 'confident', 'hand_r': 'thumb'}, {'face': 'cry', 'leg_r': 'awake', 'knee_r_brows': 'angry'},
         {'face': 'scrunch', 'eye_l_squish': 0.6, 'eyepatch': True}, {'face': 'nervous', 'mouth_open': 0.5, 'blush': 1},
         T.missile({}), T.flung({}, 0.3), {'face': 'gulp', 'lod': True}, {'face': 'scream'}, {'face': 'smug', 'mustache_fake': True},
         dict(T.choke_face(1.0), mustache_big=True), {'face': 'smug_shades', 'earpiece': True}, {'face': 'dying', 'mouth_open': 0.7},
         T.apply_vibrate(T.lie_back({}), 0.3), T.sprint({}, 0.2), T.cuffed({}, behind=True), {'face': 'deadpan', 'eye_bags': 1},
         T.hammer_swing({}, 0.5), T.chair_sit_plain({}), {'face': 'grin_smug', 'bump': 0.6, 'sweat': 1, 'sweat_t': 0.3},
         {'face': 'serene', 'mask_up': True, 'bloodshot': 1}, T.cuffed({}), {'face': 'panic'}, {'face': 'squint'}, {'face': 'blank'}]


def dig(it):
    h = hashlib.sha1()
    for x in it:
        for k in sorted(x):
            v = x[k]
            if k == 'img':
                v = v.tobytes() if v is not None else b''
            elif isinstance(v, np.ndarray):
                v = np.round(v, 6).tobytes()
            h.update(k.encode()); h.update(repr(v).encode() if not isinstance(v, bytes) else v)
    return h.hexdigest()


mode = sys.argv[1] if len(sys.argv) > 1 else 'check'
if mode == 'save':
    names = sorted(T.TOON_STYLES)
else:
    names = [l.split()[0] for l in open(BASE)][::len(POSES)]
out = []
for s in names:
    for i, p in enumerate(POSES):
        out.append('%s %d %s' % (s, i, dig(T.avatar_items(s, p))))
if mode == 'save':
    open(BASE, 'w').write('\n'.join(out) + '\n'); print('saved', len(out))
else:
    base = open(BASE).read().split('\n')[:-1]
    bad = [a for a, b in zip(base, out) if a != b]
    print('OK' if not bad else 'DIFF %d' % len(bad), len(out)); [print(b) for b in bad[:10]]
