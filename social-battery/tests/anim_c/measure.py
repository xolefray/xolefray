"""Per-setup: item count, warm render time, DBG measurements (face px, badge xy/scale)."""
import sys, time
sys.path.insert(0, '/home/user/xolefray/social-battery')
import frame, shots_c, timing
from engine import Renderer
R = frame.renderer(1080, 1920)
for name, g in [('S06b1', 21.9), ('S06b2', 23.65), ('S06b3', 24.75), ('S07b1', 26.0), ('S07b2', 27.3),
                ('S08 pre', 28.2), ('S08 post', 29.0), ('S08 last', 30.133)]:
    sid, t = timing.shot_at(g)
    fr = shots_c.SHOTS[sid](t, g)
    R.render(fr); t0 = time.time(); R.render(fr); dt = time.time() - t0
    print(name, g, len(fr['items']), 'items', f'{dt:.2f}s warm', shots_c.DBG); shots_c.DBG.clear()
