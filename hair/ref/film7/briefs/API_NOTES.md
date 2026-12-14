# API NOTES for animators (director's digest of the phase-1 hand-offs)

The module docstrings are the reference (read them: engine.py, avatar.py, cast.py, props.py, set_school.py,
set_yard.py, overlay.py, world.py). This file adds recipes and gotchas.
WORKING EXAMPLES (run them, copy from them): `tests/director/lookdev.py` (six setups: the box in the hall, the
singers, the bench two-shot, Maya's reveal, the final tableau) and `tests/director/hook.py` (the S01 frame-0 carry).
Their output: `tests/director/lookdev.png`, `tests/director/ld_*.png`.

## Frame dict (what a shot function returns)
```python
{'cam': {'pos','target','fov','roll'}, 'items': [...], **look('hall', center=feet_xyz), 'overlay': [...]}
```
- `world.look('hall', center=feet)` hallway (S01-S10) · `look('yard', center=feet, radius=26)` courtyard (S11-S14)
  · `look('yard_late', center=feet, radius=28)` S15 (warm late afternoon). Always pass the shadow `center` = the
  subject's feet. `look('hall', strength=0.5)` if feet look floaty.
- Never mutate a cached list: `items = H.hall_items() + avatar_items(...) + ...` (hall_items/yard_items return a
  fresh list each call; `yard_static()` is cached — do not append to it).
- THE 9:16 FRAME IS NARROW: at fov 42 the frame is only ~0.43 x distance wide (fov 50: 0.52 x, fov 60: 0.65 x).
  A 4.4-wide box plus one student needs ~19 units of distance at fov 42. Compute it before placing a camera.
- THE CAMERA MUST BE INSIDE THE SET: hallway clear floor is x -6.0..6.0 (lockers at |x| > 6.6), z 6..-103, y < 11;
  side corridor x -24..-8 near z -6.6..6; lobby x +-15, z -88..-103.5. A flat cream / white frame = camera in a wall.

## Performance
Budget <= 0.9 s per 1080x1920 frame. Hall = 654 items (0.3 s), yard = 588 (0.25 s), each avatar 14-28 items.
A 20-singer ring + hall renders in ~0.45 s. No need to cull the sets; just do not add things nobody sees.

## Characters (avatar.py / cast.py)
- Styles: `milo`, `maya`, `kevin` (the human best friend), `teacher` (scale 1.08), `blondie` (default face 'off'),
  `carry1` (green hoodie), `carry2` (purple jacket), `stu1`..`stu12` (`cast.STUDENTS`). Old town styles exist but
  wear iron boots: do not use them.
- 'r' = the body's +X side = SCREEN-RIGHT when the character faces the camera.
- Arms/legs are (fwd, side): fwd 0 hangs, 90 forward, 180 up; side > 0 outward.
- Pose keys: pos, yaw, pitch, roll, lift, bend, head_yaw, head_pitch, arm_l/arm_r, leg_l/leg_r, face, blush,
  sweat (0-3), scale, look (dx,dy pupils), blink 0..1, mouth 0..1, prop_r/prop_l, squash, ground (bool),
  NEW: `desat` 0..1 (frozen grey look), `flush` 0..1 (overheated red head), `pivot` (x,y,z body-frame point that
  pos/yaw/pitch/roll act about; default the feet).
- Faces: neutral happy smile_big panic shy_xo zen deadpan evil_grin shocked nervous_smile horrified stunned
  relieved raised_brow talk smug stern bored dizzy determined laugh scream strain yell eyes_shut wave_smile
  + NEW: off, squint, hopeful, tired_laugh, sing, pinpoint, soft_smile (Maya's default), sly_grin (Kevin's default).
  'off' = grey power-off dots, never blinks; `mouth` > 0 keeps the mouth open (frozen mid-word).
- Old helpers: arms_crossed, shrug, wave(pose,t,side), run(pose,t), lie_back, belly_flop, sit_ground, flail,
  point_up, clutch_chest ...
- NEW helpers (all return pose dicts):
  `freeze(pose, k=1.0, mouth=None)` (face 'off' + desat k, body untouched) · `frozen_wave(pose, side='r',
  frozen=True, mouth=0.45)` · `plank(pose, pitch=90, roll=0, y=None, center=None)` · `walk(pose, t, speed=1.1)` ·
  `carry_plank(pos, yaw, t, ...) -> (pose_a, pose_b, pose_plank)` · `crawl(pose, t, speed=1.1)` ·
  `crouch(pose, k=1)` · `sit(pose, seat_y)` · `tip_over(pose, k, seat_y, side)` · `hide_face(pose)` ·
  `cup_shout(pose, side)` · `point_at(pose, side, yaw, pitch)` · `clap(pose, t, rate=2.2)` · `sneak(pose, t)` ·
  `skid(pose, k)` · `hold_phone(pose, side, prop=True)` · `back_to_wall(pose, side)`.
- `head_top(style, pose)` follows the head's own up axis; `head_peak(style, pose)` = the highest point straight
  above the head centre. For lying / carried / tipped bodies pass `anchor=A.head_peak(style, pose)` to the badge.
- FREEZING (0%): `p = A.freeze(current_pose, 1.0, mouth=0.5)`; animate desat 0 -> 1 over 3-4 frames on the cue.
  A frozen body never blinks, breathes or changes pose again; move it only as one rigid piece (pos/yaw/roll/pitch).
- crawl: belly on the floor, travels head-first along yaw at ~0.9 x speed units/s, head lifted so the face reads
  from a low FRONT camera (lens 0.6-1.2 high, a few units ahead). Badge anchor: head_peak (~2.9 above the floor).
- sit: `A.sit({'pos': (x, 0, z), 'yaw': 0, ...}, seat_y)`: pos x/z = middle of the hips, legs reach ~2.6 forward.
- `crouch` is a rigid lunge + hunch (hips ~1.4): R6 bodies cannot curl up; sell "tiny and exposed" with the camera
  (high angle) and Kevin towering beside him.
- cup_shout / hold_phone: the fist or phone can cover the face from the hand's side: shoot from the other side.
  Keep phone arm fwd <= 80.
- The face is a flat decal: avoid pure profile close-ups; 3/4 is fine.
- CARRYING A FROZEN KID: `carry_plank` puts the carriers in line (head end leads): from the front the lead carrier
  hides the plank, so use it only from the side / high 3/4. For a FRONT view use the side-by-side staging in
  `tests/director/hook.py`: two carriers shoulder to shoulder (x -1.75 / +1.75, `walk`, arms (48, +-6)) and the
  frozen kid across in front of them as `A.freeze(A.plank({'yaw': 0}, pitch=0, roll=-90, center=(x, 2.75, z+1.75)))`
  (lying on his side, grey face to camera), badge with `anchor=A.head_peak(...)`.

## Battery badge and other overlays (overlay.py) — all in 1080x1920 px
```python
b = O.battery_badge(cam, 'milo', milo_pose, pct, g, prev=prev, since=g - CUE['s03_three'])   # -> dict | None
ov = [b]
if b and g >= CUE['s03_three']: ov.append(O.drain_at(b, g - CUE['s03_three'], '-3%'))
# hitting 0:   b = O.battery_badge(cam, 'milo', pose, 0, g, prev=1, since=g - C0); ov += [b, O.poweroff_at(b, g - C0)]
# box (S06-7): O.battery_badge(cam, None, None, 8, g, anchor=P.box_top(box_pos, box_rot))
# lying/carried: O.battery_badge(cam, style, pose, 0, g, anchor=A.head_peak(style, pose))
# crowd:       ov = O.sort_badges([O.battery_badge(cam, s, p, lv, g + i*0.13) for i, (s, p, lv) in enumerate(crowd)])
fr['overlay'] = [o for o in ov if o]
```
- BEFORE the drop cue pass the OLD value with prev=None; from the cue on pass the new pct, `prev` = old value and
  `since` = seconds since the cue (digits tick down over 0.3 s, squash-pop, flash; colour follows the digits).
- The badge is kept inside x 40..950, y 715..1560 by nudging <= 120 px, else it returns None (hidden). So a head
  whose hair top projects above y ~840 LOSES ITS BADGE. Keep hair tops at y >= 860 for anyone whose badge must
  show (always Milo). Check `b is not None` and print `b['xy']`, `b['scale']` for every setup.
- Default scale follows the head size (0.35 crowd .. 1.6 close-up); pass `scale=` to override (Milo >= 0.8;
  S10 b4 "oversized": 1.6-1.9). Badge at scale 1.0 is ~323 x 110 px.
- Crowd badges may overlap each other; thin them out (show every 2nd) or lower scale if it gets noisy. Green crowd
  badges are texture; the hero badge must stay clear and on top (append it LAST).
- Other kinds: `{'kind':'drain','xy','t','text':'-3%'}` · `{'kind':'sms','xy':(cx,cy),'t','name':'Maya',
  'text':'Meet me at the bench?','icon':'smile','width':800,'tail':None|'left'|'right','out':None}` (card ~220 px
  tall; keep it off the face: e.g. centred around y 1380-1480) · `{'kind':'pricetag','xy','t','text':'SMALL TALK',
  'cost':'-10%','icon':'chat'|'eye'|'cake'}` · fx 'notes' (size, n, spread, rise, seed), 'poweroff', 'eyecontact'
  (xy, xy2) + the old fx (stars, pop, snap, sparkle, dust, speed, flash, shock, sweatdrops).
- Every overlay has 't' = seconds since it appeared. Local overlays are clipped out of the caption band.
- MAYA'S BADGE IS NOT DRAWN in S11 and S12 (from the yard cameras `sprint_wide` and `bench_two_shot` a leaf clump
  covers the air above her head; keep those cameras within ~1 unit of the CAMS values or re-check the cover).

## Props (props.py)
- `prop(name, m=None, pos=None, rot=(yaw,pitch,roll), scale=1.0, t=0.0, **kw)`.
- phone: `pose['prop_r'] = P.phone_held(72, screen='msg')` with `arm_r: (72, 12)`, `head_pitch: 18`.
- box (4.4 wide x 4.2 tall x 2.8 deep; hides head + torso, legs show):
  `bpos = (x, y + P.BOX_WEAR_Y, z); items += P.prop('box', pos=bpos, rot=(yaw, 0, 0), eyes=(dx, dy), blink=b)`;
  badge anchor `P.box_top(bpos, (yaw, 0, 0))`. Draw Milo inside it too (legs!) with arms within (-20..20, <= 0).
  Eyes look steps of 1/8, blink steps of 1/10. Shuffle = small quick leg swings + tiny bob/tilt of the box (roll).
  Ripped off, held up by Kevin (`arm_r: (175, -5)`): `P.prop('box', m=P.box_lifted(A.hand_matrix('kevin', kp,
  'r'), yaw=kp['yaw'], tilt=60), crumple=0.15)`; best from a low front camera. For the fling raise crumple.
- clipboard (teacher): `P.prop('clipboard', m=P.held_m(A.hand_matrix('teacher', tp, 'l'), (yaw, -12, 0),
  (0.35, -0.45, 0.55)))` with `arm_l: (55, -40)`.
- bird: perched `P.prop('bird', pos=P.arm_perch(A.hand_matrix('milo', mp, 'r')), rot=(yaw, 0, 0), perched=True,
  scale=1.3)`; flying `P.prop('bird', pos=p, rot=(heading, 8, 0), flap=g * 6, scale=1.3)`; kw hop 0..1, look, tilt.
- party: `P.prop('party_hat', m=P.on_head('milo', mp), tilt=-8)`, `P.prop('party_horn', m=P.at_mouth('kevin', kp),
  blow=k, scale=1.3)`, `P.confetti(pos, t_since_pop, n=60, seed=3, spread=3.0, floor=0.0)` (deterministic).
- Old fx billboards still there: `P.puff(pos, size, t)` (dust), `P.glow`, `P.sparkle`, `P.burst`.

## Hallway (set_school.py) — floor y=0, runs along Z from z=+8 (start) to the glass exit doors at z=-104
- `H.hall_items(doors=0.0, locker=1.0)`; yaw 0 faces +Z (toward the start), yaw 180 faces the exit.
  Lockers along x=+-6.6..8 (top y 6.6), teal band above them (calm badge background), ceiling 11.5.
- Landmarks `H.HALL[name]`, yaws `H.HALL['yaw'][name]`: milo_locker (4.9,0,-11.3; his open locker at z -13.6),
  corner_peek (-7.7,0,-5.5), back_to_lockers (-5.95,0,-14; yaw 90), hall_mid, teacher_spot (-3.6,0,-38),
  student_a/b, crawl_a -> crawl_b ((-5.5,0,-31) -> (-5.5,0,-45), yaw 180), box_a -> box_b ((2.4,0,-47) ->
  (2.4,0,-72)), carry_a -> carry_b ((0,0,-40) -> (0,0,-22), toward +Z), exit_stand (0,0,-101), ambush
  (0,0,-93.5; yaw 180), kevin_ambush (2.3,0,-93), door_center, singers (20 points, `HALL['yaw']['singers'][i]`),
  crowd_spots (30 points, `HALL['yaw']['crowd_spots'][i]`).
- CAMS: carry_front, locker_medium, corner_ots, floor_low, box_side, door_low, ambush_medium, crowd_wide,
  ambush_wide — starting points; re-aim for the badge + caption layout. The ceiling is plain: do not let it fill
  more than the top third unless the caption sits on it.
- Peeking at corner_peek: Milo faces -Z so his 'r' side is -X; lean/look toward the hall with a NEGATIVE head_yaw.
- When the crowd is in a shot, leave out any crowd_spot nearer to the camera than the subject (a body right at
  the lens blocks the frame).

## Courtyard (set_yard.py) — ground y=0, school facade + doors at z=-30, bench along X at z~0 facing +Z
- `Y.yard_items(doors=0.0)` (doors 0..1 swing outward; keep <= 1.1). Landmarks `Y.YARD`: door_out (0,0.45,-28.1),
  step, run_a (0,0,-20), run_b (0.3,0,-10), run_c (1.9,0,-3.6), skid_stop (2.3,0,1.3), milo_stand (2.2,0,1.9;
  yaw 75), bench_center (8,0,0), sit_pos (5.3,_, -0.35), seat_y 2.0, bench_len 8.5 (x 3.75..12.25),
  lie_feet (3.9,2.0,-0.35), lie_head, dust (4 skid puff points), bird_from (22,13,10), hide_clump.
- Maya seated: `A.sit({'pos': (sp[0], 0, sp[2]), 'yaw': 0, 'head_yaw': -30, 'head_pitch': -12, ...},
  Y.YARD['seat_y'])` with `sp = Y.YARD['sit_pos']` (head_yaw -30 looks at Milo).
- Milo frozen: `A.frozen_wave({'pos': Y.YARD['milo_stand'], 'yaw': 75})`.
- Maya lying rigid on her side across the bench, grey face to the front cameras, head toward +X:
  `A.freeze({'pos': Y.YARD['lie_feet'], 'yaw': 0, 'roll': -90, 'arm_l': (0,0), 'arm_r': (0,0), 'leg_l': 0,
  'leg_r': 0, 'ground': True}, 1.0)`, badge `anchor=A.head_peak('maya', pose)`.
  (`A.tip_over(..., k=1)` keeps the seated L-shape and reads as a pile of boxes from the front: see S14 notes.)
- CAMS: door_burst, sprint_wide, bench_two_shot, maya_close, bench_wide, final_wide.
  `maya_close`: Milo's frozen arm covers Maya's face from this camera — leave Milo out of the items in that setup
  (or re-angle and check). In sprint_wide Milo passes behind seated Maya near the end of the run: cut before that.

## Shared placements (world.py) — use these so the acts match
- `world.AMBUSH` (0,0,-97.5) + `AMBUSH_YAW`, `world.KEVIN_SPOT` (2.6,0,-97.0) + `KEVIN_YAW`: the box stops here in
  S07, Kevin rips it off here in S08, the birthday ambush (S09) and the singing ring (S10) happen here. It is 6.5
  units in front of the glass doors (z -104). `world.singers()` -> 20 x (pos, yaw) ring centred on AMBUSH, open
  toward the doors. (Ignore HALL['ambush'], HALL['exit_stand'], HALL['kevin_ambush'] and the raw HALL['singers'].)
- The hall CAMS 'ambush_medium' / 'ambush_wide' / 'door_low' were aimed at the old spots: shift them by the same
  offset (z -4) or re-aim.
