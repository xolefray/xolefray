"""Backward-compat digest: every pre-twitch style x a set of poses -> sha of the built items."""
import hashlib, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
import numpy as np
import toon as T
OLD = ['milo', 'milo_socks', 'cop', 'swat1', 'swat2', 'swat3', 'swat4', 'hazmat1', 'hazmat2'] + ['p%d' % i for i in range(1, 9)] + \
      ['milo_black'] + ['mourner%d' % i for i in range(1, 7)] + ['tech', 'worker1', 'worker2', 'worker3', 'cashier', 'parka1', 'parka2',
      'milo_boxers', 'milo_robe', 'barista', 'judge', 'bailiff', 'street1', 'street2', 'street3']
OLD = [s for s in OLD if s in T.TOON_STYLES]
POSES = [{}, T.walk({}, 0.3), T.run({}, 0.2), T.flail({}, 0.1), T.sit({}), T.crouch({}), {'face': 'shocked', 'mouth': 0.5},
         {'face': 'grin_wide'}, {'face': 'eyes_squeeze', 'blink': 0.3}, {'face': 'panicked', 'look': (0.5, 0.2)},
         {'face': 'jaw_unhinged'}, {'face': 'confident', 'hand_r': 'thumb'}, {'face': 'cry', 'leg_r': 'awake', 'knee_r_brows': 'angry'}]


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


out = []
for s in OLD:
    for i, p in enumerate(POSES):
        out.append('%s %d %s' % (s, i, dig(T.avatar_items(s, p))))
print(hashlib.sha1('\n'.join(out).encode()).hexdigest(), len(out))
