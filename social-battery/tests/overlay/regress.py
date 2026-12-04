from common import *
import numpy as np, importlib.util
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
OLD = load('/tmp/claude-0/s/714573422543/scratchpad/overlay_orig.py', 'ov_old')
NEW = load(D + 'overlay_wip.py', 'ov_new')
base = bg('sky')
old_ovs = [[{'kind': 'arrow', 'xy': (500, 1000), 't': 0.3}], [{'kind': 'label', 'xy': (520, 1000), 't': 0.6}],
           [{'kind': 'endcard', 't': 1.0}]] + [[{'kind': 'fx', 'name': n, 'xy': (540, 1000), 't': 0.15}] for n in
           ('stars', 'pop', 'snap', 'sparkle', 'dust', 'lift', 'gravity', 'speed', 'flash', 'shock', 'sweatdrops', 'vignette_gold')]
for ov in old_ovs:
    a = np.asarray(OLD.draw_caption(OLD.draw_overlays(base.copy(), ov), 'Hello *there*', 0.05))
    b = np.asarray(NEW.draw_caption(NEW.draw_overlays(base.copy(), ov), 'Hello *there*', 0.05))
    assert (a == b).all(), ov
print('old kinds identical')
new_ovs = [{'kind': 'battery', 'xy': (540, 1000), 't': 0.37, 'pct': 7, 'prev': 9, 'since': 0.1},
           {'kind': 'drain', 'xy': (540, 1000), 't': 0.2}, {'kind': 'sms', 'xy': (540, 1000), 't': 0.2},
           {'kind': 'pricetag', 'xy': (540, 1000), 't': 0.2, 'icon': 'chat'},
           {'kind': 'fx', 'name': 'notes', 'xy': (540, 1000), 't': 0.7}, {'kind': 'fx', 'name': 'poweroff', 'xy': (540, 1000), 't': 0.2},
           {'kind': 'fx', 'name': 'eyecontact', 'xy': (300, 1000), 'xy2': (800, 1000), 't': 0.3}]
for o in new_ovs:
    r1 = np.asarray(NEW.draw_overlays(base.copy(), [o])); NEW._CACHE.clear()
    r2 = np.asarray(NEW.draw_overlays(base.copy(), [o]))
    assert (r1 == r2).all(); assert (r1 != np.asarray(base)).any(), o
    r3 = np.asarray(NEW.draw_overlays(base.copy(), [dict(o, alpha=0.0)]))
    assert (r3 == np.asarray(base)).all(), ('alpha', o)
    # clip band: put it in the band
    r4 = np.asarray(NEW.draw_overlays(base.copy(), [dict(o, xy=(540, 590), xy2=(700, 590))]))
    band = (r4[245:345] != np.asarray(base)[245:345]).any()
    print(o['kind'], o.get('name', ''), 'band touched' if band else 'band clean')
print('determinism + alpha ok')
