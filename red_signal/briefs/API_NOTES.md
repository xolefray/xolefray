# Red Signal: Blender API notes (for animators)

Run everything from `red_signal/` with `EGL_PLATFORM=surfaceless python3 ...` (EGL_BAD_MATCH lines are noise).

## Write a shot
A shot is a file `shots/<name>.py` (see `shots/demo.py`):
```python
from blk import core as C, rig, sets, fx, looks
from blk.sets import TIE_Z
NAME, FRAMES, LOOK = 'b1_c1', 75, 'dusk'      # LOOK is applied after build() unless build() calls looks.apply
S = {}
def build():            # create objects ONCE
    sets.rail_line(-40, 240); S['sig'] = sets.signal_post((4.6, 30, 0))
    S['noah'] = rig.Avatar('noah'); S['br'] = fx.Breath('noah_br'); S['cam'] = C.camera(lens=42)
def pose(t):            # local seconds; set EVERYTHING here, deterministically (any frame renders alone)
    S['sig'].set('red' if t > 0.9 else 'green')
    S['noah'].pose(dict(rig.idle(t), pos=(0, 0, TIE_Z), yaw=-30, face='panic' if t > 1.2 else 'neutral', fill=0.45))
    S['br'].follow(t, S['noah'])
    C.aim(S['cam'], (-1.5, -8, 5.4), (-0.1, 0, 6.0))
```
- Render: `python3 -m blk.render shots/x.py [start end] [--step N] [--pct 50] [--force]`. Output goes to
  `out/frames/<NAME>/%05d.png`. Frames that already exist are skipped. Seconds per frame are saved to `_timing.json`.
- Contact sheet with numbers: `python3 tools/sheet.py out/frames/<NAME> out/lookdev/<NAME>_sheet.png --n 12`.
- Test stills of every set: `python3 tools/lookdev.py [scene ...] --pct 50`. Faces only: `faces.sheet(path)`.
- Measured speed: about 2.1-2.9 s to render one 1080x1920 frame at 2 samples, plus about 0.9 s for the post grade.
  That is about 3-3.5 s per frame. The budget is 4.5.

## World conventions
Z is up. The track runs along +Y, with rails at x=+-2.2 (`sets.RAIL_X`). Anyone standing on the track has
`pos z = sets.TIE_Z` (0.65). Ground snow is at z=0.
Characters are about 5.2 tall: feet at z 0, hips 2, shoulders 4, head centre 4.6.
`yaw` 0 faces -Y (toward a camera placed at -Y), and yaw 90 faces +X. Use `rig.face_to(src, dst)` to get the yaw that faces a point.
`r`/`l` are the character's OWN right and left. Facing the camera, its right is screen-left.
**Shadow maps are OFF** (each one costs 2.5-3 s per frame). Avatars carry a soft blob shadow instead.
`C.shadows(True)` is available, but give only one light `use_shadow` and check the s/frame.

## core (C)
`camera(lens)`, `aim(cam, loc, target, roll)`, `shake(t, amp)`, `light(name, kind, loc, energy, color, target, spot)`,
`mat(rgb)`, `lamp_mat(rgb, strength, name)` + `set_emit(m, rgb, strength)`, `glow_mat` + `set_glow(m, k)`,
`MB()` mesh builder (`.box/.cyl/.add` then `.build(name)`), `box(name, size, rgb, loc, parent)`, `show(obj, on)`,
`Cloud` (particles), `textured_quad`, `pil_to_image`. Colours are always 0-255 sRGB tuples.

## rig
`a = rig.Avatar(cast_key_or_style)`; `a.pose(dict)`. The pose keys are listed in the rig.py docstring: pos, yaw, pitch, roll, lift,
scale, bend, twist, head_yaw/pitch/roll, arm_r/arm_l (fwd, side), leg_r/leg_l, face, mouth (talk 0..3), blink,
look, fill (self-light so faces read at night, 0.3-0.6), split (torso opens), hidden.
Helpers return dicts you merge: `idle(t)`, `walk(t)`, `sprint(t)` (move about 16 studs/s), `mimic_stand(t, jitter)`,
`mimic_walk(t)` (stop-motion), `skid(u)`, `reach(side, u, up, out)`, `fall(u)`, `kneel(u)`, `sit()` (pos z =
seat_top - 1.5), `point(side, up, out)`, `blink(t)`, plus `ramp(t, t0, t1)`, `ease`, `lerp`.
World points (call after pose): `a.mouth()` -> (point, facing), `a.ear('l')`, `a.eye()`, `a.hand('r')`,
`a.foot()`, `a.head_pos()`, `a.chest()`. To hold a prop: `a.hold(sets.shotgun(), 'r')` (the prop points down the arm).
Accessory kinds (style 'acc'): beanie, cap, earflap, hardhat, hair, moustache, beard, parka, puffer, jacket,
coat, vest, backpack, scarf, mittens, gloves, belt.

## faces (via pose 'face')
neutral, panic, determined, flat, crying, hopeful, o_mouth, smile, blank_stare, unblinking, gentle_smile, void,
stony, graves_scar (milky LEFT eye + scar), mimic_grin (black dots + ear-to-ear grin). Talk: `mouth` 0..3
(mimic_grin opens a black gap; void widens). Faces are cached, so swapping every frame costs nothing.

## cast
noah, sam, graves, graves_mimic, claire, maya (scale 0.72), sams_dad, pete, miller_a, miller_b, rookie,
worker1..worker6 (`cast.WORKERS`), silhouette. Mimics have `alive=False`: no breath, barefoot, pale skin.
`cast.variant('noah', name='noah2', face='panic')` gives a second copy of a character.

## sets (each returns a handle; names are listed in the sets.py docstring)
- `rail_line(y0, y1, cliff=None|'left'|'right', density, loose_ties=(i0, n))` builds pines, banks and ties. `.ties` lists the breakable ties.
- `signal_post(loc, yaw)` -> `.set('green'|'red'|'off', k)`. Red also drives the `.wash` point light.
- `train(y)`: caboose at y, front toward +Y, `.length`. Controls: `.place(y)` (wheels spin), `.set_door(u)`, `.set_lock('red'|'green')`,
  `.set_headlights(k)`, `.set_shutters(u)`, `.set_tail(k)`. `.deck_y` and `.door_z` are local points.
- `ridge_town(loc, width, height)` builds the cliff, the climbing track and the lit houses.
- `caboose_interior()`: the floor is at z 0. The rear door is at y=-9 and the bulkhead at y=+9. The bench seat top is at z 1.9 with x=+-2.9.
  Controls: `.set_lamp(t)` (flicker), `.set_bulkhead(u)`, `.set_override(u)`, `.set_lock(c)`. `.switch_pos` and `.lamp_pos` are points.
- `station(loc)`: the glass is at y=4.2 (`.glass_y`) and the inside floor at z 1 (`.floor_in`). Maya goes at y about 5.5, facing -Y, with arms (95, 18).
- Props: `shovel()`, `shotgun()`, `switch_stand(loc)` (`.lever`), `milepost(loc, text)`, `light_cone(...)`, `flicker(t)`.

## fx (all are pure functions of t)
`Snow(center, half, n, size)` -> `.update(t, center=None, cam=cam)`. Pass `cam` so flakes near the lens fade out.
`Breath(name, period)` -> `.follow(t, avatar, vel, strength, period)`. It is automatically off for mimics. While sprinting, use period about 0.6 and pass vel.
`Smoke(name)` -> `.follow(t, avatar, 'l')` gives ear smoke, and `.update(t, point)` puts smoke anywhere.
`Sparks(name)` -> `.update(t, origin, k, vel)`.
`RibCrawler(avatar)` with `avatar.pose({**fx.crawler_pose(t), pos, yaw})` and then `.update(t, fan)`.
`PaleArms(loc)` -> `.update(rise, grab, sink)`, which returns the hand points. `SnowHole(loc)` -> `.update(open, seal)`.
`TieSnap(rail.ties, times)` -> `.update(t)`.

## looks
`looks.apply('dusk'|'night'|'flashback'|'caboose'|'station', **overrides)` sets the sky gradient, ambient and moon. It also sets
the post grade (bloom, vignette, grain, desat/tint) that render.py applies to every frame. The flashback grade is all post.
