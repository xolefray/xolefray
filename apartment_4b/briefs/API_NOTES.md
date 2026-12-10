# Apartment 4B: blk API notes (for animators)

Run from `apartment_4b/` with `C:\Users\bmart\RedSignal\venv313\Scripts\python.exe` (below: `py`). GPU EEVEE (RTX 3080).
`py -m blk.render shots/S05.py [start end] [--step N] [--pct 50] [--samples 2] [--force] [--out DIR]` -> `out/frames/<NAME>/%05d.png`
(existing frames skipped; s/frame in `_timing.json`). Sheet: `py tools/sheet.py out/frames/S05 out/lookdev/S05.png --n 12`.
Working examples of every set/look/pose below: `shots/lookdev_hall.py`, `lookdev_apt.py`, `lookdev_cast.py` (frame = setup).
(`tools/lookdev.py` and `shots/demo.py` are Red Signal leftovers and no longer run.)

## Shot module
```python
from blk import core as C, rig, sets, fx, looks
from timing import CUT, CUE                     # CUT['S05'] = (start, end) s; CUE['knock1'] = s (global)
NAME, FRAMES = 'S05', round((CUT['S05'][1] - CUT['S05'][0]) * 30)
S = {}
def build():                                   # ONCE
    S['h'] = sets.hallway(); S['dan'] = rig.Avatar('daniel_mimic'); S['cam'] = C.camera(lens=24)
def pose(t):                                   # every frame, deterministic; set EVERYTHING here
    g = CUT['S05'][0] + t                      # global time for cues
    looks.apply('midnight', S['h'], t=t)       # world + grade + the set's practical lights (cheap every frame)
    S['dan'].pose(dict(rig.mimic_stand(t), pos=(-0.3, 0, 0), yaw=-90, face='warm_smile', fill=0.4))
    r = S['h'].CAM['peephole']; C.aim(S['cam'], r['loc'], r['target'], lens=r['lens'])
    looks.peephole(True, S['cam'])             # peephole beats only; peephole(False) elsewhere
```
CAM recipes are dicts (loc, target, lens) in world coords. Don't rely on module `LOOK` (it can't
configure set lights); call `looks.apply(name, *sets, t=t)` in pose(t).

## World conventions
Z up, floor z 0, ceilings z 8.6. Avatar 5.2 tall: hips 2, shoulder joints 3.5, head centre 4.6, eyes ~4.65.
`yaw` 0 faces -Y, 90 faces +X, -90 faces -X, 180 faces +Y. `rig.face_to(src, dst)` gives the yaw. r/l = the
character's OWN side. Colours are 0-255 tuples. Sets return handles: `h.L` landmarks (WORLD xyz), `h.CAM` recipes.
Builders are cached: calling `sets.hallway()` twice returns the same handle.

## HALLWAY `h = sets.hallway(origin=(0,0,0), cab=True)` (corridor along +Y, x in [-4.5, 4.5])
- Door 4A: WEST wall x=-4.5, centre y=0 (opens inward to -X, warm lit flat behind). 4B: EAST wall x=+4.5, y=0
  (dark interior). Decoys 4C/4D at y=+10. Plates read "4A"/"4B" at z 5.95; 4A peephole z 4.75; 4B brass lock z 4.15.
- Elevator: SOUTH end wall y=-14, doorway x in [-2, 2]; cab behind it (y -14.4..-21.4, steel, lit panel).
- EXIT: NORTH end wall y=+18, red sign z 7.85, steel stairwell door (opens into the red-lit stairwell, +Y).
- Ceiling fixture over 4A/4B at (0, 0, 8.6); sconces at y -7.5 / 5.5 / 14.5.
- Landmarks: door4A, door4B, front4A (-2.3,0,0), front4B (2.3,0,0), peep4A, plate4A, plate4B, lock4B, knob4A,
  knob4B, light, elevator (0,-14,0), cab_back (0,-19,0), exit_door (0,18,0), exit_sign, inside4A, inside4B.
- Setters: `h.set_door('4A'|'4B'|'4C'|'4D'|'exit', open=0..1, rattle=studs)` (pounding: rattle ~0.04*pulse),
  `h.set_light('on'|'cool'|'yellow'|'off', k)`, `h.set_glow(k)` (4A edge-leak + carpet spill; auto with door),
  `h.set_elevator(0..1)`, `h.set_lock(0..1)` (4B key cylinder turns 90 deg), `h.set_exit(k)`, `h.set_sconces(k, col)`.
- CAM recipes: `door4A_tight` / `door4B_tight` (24mm, door fills frame, plate readable), `plate4B_close` (40),
  `across_from4A` (from inside 4A's doorway toward 4B, 22), `hall_wide_to_exit` / `hall_wide_to_elev` (20),
  `peephole` (6.5, inside 4A's door looking out; use with looks.peephole), `cab_pov` (inside the cab out through the
  doors, 30), `feet4A` (down at feet in front of 4A, 28).
- Pose recipes: Daniel pounding/knocking on 4A: pos front4A, yaw -90. Leo in 4A doorway looking out: (-5.2,0,0)
  yaw 90 (door open 1). Daniel at 4B with envelopes: front4B yaw -90 (faces 4A) + `rig.hold_front()`. Under the
  bulb (peephole S05): (-0.3,0,0) yaw -90, `rig.mimic_stand(t)`. Ear-to-door seen through the peephole: pos
  (-2.35,0,0) yaw -90 + `rig.ear_to_door(u,'r')` (closer clips the lens). Leo in the cab facing out: cab_back yaw 180.
  Daniel seen from the cab: (0,-5,0) yaw 0. Sprint to EXIT: yaw 180, `rig.stiff_sprint(t)`, ~13 studs/s, exit door
  open ~0.85 then slam back to 0.

## APARTMENT `a = sets.apartment('4A'|'4B', origin=(0,0,0))` (room x in [-9,9], y in [-8,10])
Same layout both dressings; 4B: newspaper-taped mirrors (north wall over couch, east wall), browner couch, grayer walls;
4A: framed art + the dining chair (`a.parts['chair']`, props4b). Build only one per shot (or offset `origin`).
- Entry door: SOUTH wall y=-8, centre x=-4.5 (hall is -Y beyond it; opens inward +Y). Switch plate (-1.6,-7.95,4.0).
  Couch against the NORTH wall (seat top 2.03). Vent hole 2.4 square centred (2, 7, 8.6), duct goes up 3.8 and a
  horizontal run heads SOUTH (-Y) to the shared wall with pale handprints on its floor. Coffee table top (2,2.6,1.5).
  Kitchen doorway (dark) on the WEST wall y=5.5; window with blinds on the EAST wall.
- Landmarks: door, door_in (-4.5,-5.6,0: stand facing the door, yaw 0), knob, deadbolt, chain_plate (slide-chain anchor
  on the door), chain_track (on the frame), peephole_in, switch, couch_seat, couch_sit_l/r (pos for `rig.sit()`),
  vent, under_vent (2,5.3,0), duct_in, table_top, chair, window, kitchen.
- Setters: `a.set_door(open, rattle)`, `a.set_bolt(0..1)` (thumb turn), `a.set_switch(on)`,
  `a.set_vent('closed'|'dangling'|'open', tear=0..1)` (tear bends the drywall edges down: S13 b4),
  `a.set_light(k)` (ceiling), `a.set_lamp(k)`, `a.set_window(k, col)`, `a.set_spill(k, col)` (hall light under/through
  the door). Chair under the knob (S05): `ch=a.parts['chair']; ch.location=(knob.x+0.1, knob.y+1.55, 0)`,
  `ch.rotation_euler=(radians(-14), 0, radians(180))`.
- CAM recipes: door_from_room (24), door_close (32, deadbolt + knob), switch_close (32), couch_wide (24),
  couch_center (30, grate on cushions), leo_low (22, low on Leo under the vent), vent_up (22), hang_up (22, Leo's POV
  at the hanging thing), hang_close (30), duct_in (20, inside the shaft looking down the handprint run),
  table_top (30), room_to_door (22).
- Pose recipes: at the door: pos door_in, yaw 0. Hand over mouth: `rig.hand_over_mouth('r')` + face 'terror_eyes'.
  On the phone: `rig.phone_to_ear('r')`. Under the vent: pos under_vent, yaw 0, `rig.look_up()` (S13), eyes up:
  `look=(0,1)`. Couch: `dict(rig.sit(), pos=a.L['couch_sit_l'], yaw=0)`. Slam the switch: `rig.arm_to(pos, yaw, 'l',
  a.L['switch'])` with pos ~(sw.x-1.2, sw.y+1.7, 0), yaw -10. Upside-down hang (S13):
  `d.pose(dict(rig.hang(a.L['vent'][:2], a.L['vent'][2], toward=a.L['under_vent'], grip=1, pull=0..1),
  face='ear_grin', mouth=0..3, fill=0.2))` with cast 'daniel_hang' and `a.set_vent('open', tear=pull)`.

## LOOKS (`looks.apply(name, *sets, t=t)`; cheap; call every frame)
hall_night (S01-02), morning (S03-04), midnight (S05-06: yellow bulb buzzes with t), flashlight (S07-09: dark +
`fx.PhoneBeam`), dark_blue (S10-11 and blackout beats), white_snap (S12-13). All have a dark-blue black floor (`lift`),
so no frame is pure black even with every light off. Snaps mid-shot: breaker on "word" (S02 b3):
`looks.apply('dark_blue' if g >= CUE['breaker'] else 'hall_night', h, t=t)`; light switch (S12):
`on = g >= CUE['switch_snap']; a.set_switch(on); looks.apply('white_snap' if on else 'dark_blue', a, t=t)`.
Phone dies (S09): `beam.update(..., k=0)` (frame stays dark blue). Per-frame grade tweak: `looks.grade(exposure=-0.3)`.
Shadow maps are ON only in flashlight/white_snap; elsewhere lights pass through walls (keep practicals inside rooms).

## PEEPHOLE POV
`looks.peephole(True, cam)` in the peephole beats (sets lens 6.5; post adds barrel fisheye, inner falloff and a
round feathered mask: circle r 450 px at (540, 1000), feather 60, rim (4,5,10)); `looks.peephole(False)` in every
other beat of the same shot. Camera: `h.CAM['peephole']` (sits 0.08 in front of 4A's door, looking +X). Options:
`peephole(on, cam, lens, r, cy, cx, feather, barrel, rim)`; slow push = animate lens 6.5 -> 9.

## CAST (`rig.Avatar(key)`)
leo (dark gray hoodie, default face 'tired'), leo_pack (+ backpack, S03-04), daniel_real (sweaty panic, ONE loafer on
his RIGHT foot, gray sock LEFT; pose key `askew=deg` knocks his glasses crooked), daniel_mimic (pristine, both
loafers, 'warm_smile', never blinks), daniel_hang (mimic + pale hands, 'ear_grin'), silhouette.
Faces (pose 'face'): tired, confused, dread, terror_eyes (no mouth), horrified (squiggle), panic, panic_open,
panic_sweat, sweat_whisper (mouth 0..3 whispers), warm_smile (mouth 0..3 = talking smile), dead_stare, ear_grin
(mouth 0..3 opens it), practice_open, practice_oval (+ old ones: neutral, o_mouth, blank_stare...). Mimic practising
words: `face=rig.practice(t)`. Blink: `blink=rig.blink(t)` (rig.idle/walk include it; mimic faces ignore it).
Use `fill` 0.15-0.4 so faces read in dark looks (lower in morning/white_snap).

## RIG helpers (dicts to merge into a pose)
idle, walk, sprint, mimic_stand, mimic_walk, stiff_walk(t) (~5 studs/s), stiff_sprint(t) (~13 studs/s),
nod(t, t0, dur, depth) (one stiff nod), hand_over_mouth(side,u), phone_to_ear(side,u), flashlight(side,up,out),
hold_front(u, spread), ear_to_door(u, side), look_up(u), hang(...), arm_to(pos, yaw, side, world_pt),
arm_aim(side, body_pt), practice(t), ramp/ease/lerp/face_to. Extra pose keys: sh_r/sh_l (shoulder offset),
askew, head_yaw/pitch/roll, look, mouth, fill, hidden.

## PROPS (props4b, by the props agent) - attach points
`a.hold(obj, 'r', offset=(0,0,-1.3), rot=(rx,ry,rz))` parents to the fist (local -Z runs down the arm out of the fist,
-Y = arm front). `a.hand('r')` = fist point, `a.hand_matrix('r')` = world 4x4 (unparented props: `o.matrix_world=`).
Phone to ear: `hold(phone,'r',offset=(0,-0.2,-1.3))`. Phone as flashlight: `hold(phone,'r',(0,0,-1.4),(90,0,0))` and
`beam.update(a.hand('r'), target, push=0.5)`. Envelopes: `hold(env,'r',(0.5,-0.25,-1.35),(90,0,0))` + hold_front().
Key into 4B: root at `h.L['lock4B'] - (0.6,0,0)`, rotation (90*turn deg, -90, 0), with `h.set_lock(turn)`.
Glasses/recorder on `a.L['table_top']`; grate + screws on `a.L['couch_seat']` (grate rot (-90,0,0)).

## FX
`beam = fx.PhoneBeam('beam')`; `beam.update(origin, target, k=1, face=0..1 (screen under-light), push, haze=1)`;
haze=0 hides the fake cone for POV shots. Old Red Signal fx (Snow, Breath...) still exist (Snow = dust motes).

## Performance / gotchas
Full 1080x1920 at 2 samples: ~0.5-0.8 s/frame (render ~0.3-0.4 + post ~0.25; peephole +0.15). First frame ~1 s.
GPU is shared: test at `--pct 50`, few frames. Camera clip_start 0.1: don't put the camera inside a door leaf (doors
are 0.26 thick at x=+-4.7 / y=-8.2). Don't spawn/delete objects in pose(t): hide with `C.show(o, False)` /
`pose({'hidden': True})`. Leo's beam origin at the fist needs `push=0.5` or the hand box shadows the whole beam.
