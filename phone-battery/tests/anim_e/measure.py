import sys, time; sys.path.insert(0, '/home/user/xolefray/phone-battery')
import shots_e, frame, timing
R = frame.renderer(1080, 1920)
pts = [('S12 b1 upright', 68.6), ('S12 b1 tilted', 70.0), ('S12 b2 houses', 71.3), ('S12 b3 car', 72.1), ('S12 b4 steve', 73.5),
       ('S12 b5 post', 76.3), ('S17 b1 lunge', 97.2), ('S17 b2 uncle', 99.5), ('S17 b2 lapse', 101.0), ('S18 b1', 102.8),
       ('S18 b2', 105.8), ('S19 b1', 107.3), ('S19 b2a', 108.1), ('S19 b2b haul', 108.9), ('S19 b3', 110.3), ('S19 off/freeze', 111.394)]
for name, g in pts:
    sid, t = timing.shot_at(g)
    shots_e.DBG.clear()
    fr = shots_e.SHOTS[sid](t, g)
    R.render(fr); t0 = time.time(); R.render(fr); dt = time.time() - t0
    print(f'{name:16s} g={g:7.3f} items={len(fr["items"]):5d} warm={dt:.2f}s {dict(shots_e.DBG)}')
