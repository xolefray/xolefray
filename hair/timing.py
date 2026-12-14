"""Frozen timeline loaded from audio/cuts.json and audio/cues.json (read-only for animators)."""
import json, os
_D = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_D, 'audio', 'cuts.json')) as f:
    _cuts = json.load(f)
FPS = _cuts.get('fps', 30)
END = _cuts['end']
CUT = {s['id']: (s['start'], s['end']) for s in _cuts['shots']}
LINE = {s['id']: s.get('line', '') for s in _cuts['shots']}
ORDER = [s['id'] for s in _cuts['shots']]
with open(os.path.join(_D, 'audio', 'cues.json')) as f:
    CUE = {c['id']: c['t'] for c in json.load(f)}

def shot_at(g):
    for sid in ORDER:
        a, b = CUT[sid]
        if a <= g < b:
            return sid, g - a
    return ORDER[-1], g - CUT[ORDER[-1]][0]

def local(cue_id, sid):
    return CUE[cue_id] - CUT[sid][0]
