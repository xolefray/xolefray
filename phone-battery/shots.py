"""Aggregator: SHOTS from each act file; labelled placeholders for shots not written yet. Director-owned glue."""
import importlib
from timing import ORDER, CUT, LINE
SHOTS = {}
for mod in ('shots_a', 'shots_b', 'shots_c', 'shots_d', 'shots_e'):
    try:
        m = importlib.import_module(mod)
        SHOTS.update(getattr(m, 'SHOTS', {}))      # an act file being written may not define SHOTS yet
    except ModuleNotFoundError as e:
        if e.name != mod:
            raise


def placeholder(sid):
    def fn(t, g):
        return {'placeholder': f'{sid}  {t:.2f}s\n{LINE[sid][:60]}'}
    return fn


for sid in ORDER:
    SHOTS.setdefault(sid, placeholder(sid))
