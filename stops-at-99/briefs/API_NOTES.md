# API NOTES — director's digest of phase 1 ("Everything Stops at 99%")

Each module's docstring is the full reference; this is what you need first. Project root
`/home/user/xolefray/stops-at-99`. FILM LENGTH 78.4 s (2352 frames); `freeze` = 77.005.

## Timeline (audio/SHOTLIST.md has every cue with its time)
S01 0-10.70 · S02 -20.47 · S03 -23.53 · S04 -35.73 · S05 -43.87 · S06 -53.87 · S07 -56.50 · S08 -62.53 ·
S09 -65.30 · S10 -78.40.  Beats `sNN_bK`, named cues as in DIRECTION.md, plus `sfx_*` (where a sound starts).
MEME DROPS: `drop1` 5.97-9.70 (S01), `drop2` 31.82-35.55 (S04), `drop3` 49.62-53.35 (S06). The clip opens with
about ONE SECOND of a quiet gasp/inhale before the yell: `dropK` (clip start) -> `dropK_w1` ("AH!", +0.99 s) ->
`_w2`, `_w3`, `_w4` (the three "ALMOST") -> `dropK_end`. ACT THE GASP: on `dropK` hard cut to the character's
close-up, eyes going wide, sharp inhale (lean back, shoulders up, face 'shocked'/'pinpoint'), then on `dropK_w1`
the yell starts (`world.yell_face(g)`, `world.yell(g)` 0..1, `world.yell_shake(g, amp)`), a lurch on each ALMOST.
V2 (Brian's note): the FAIL comes first, then the clip. S01: `s01_fall` (cake tips) -> `s01_splat` (+0.55 s) ->
`drop1` (+0.10 s, gasp at the heap) -> `drop1_w1` (cut to the yell close-up). S06: `s06_boing` (ball jumps off the rim)
-> `drop3` (+0.15 s). drop2 (S04) unchanged. Cuts and total length unchanged; old cue maps in audio/v1/.
S07 has no music.

## Director additions
- cast.py: `gymbro`, `baker`, `sneezer`, `worker`, `richkid1`, `richkid2`, `t1`..`t8` (see tests/director/cast99.png).
- avatar pose keys `no_arms`, `no_arm_l`, `no_arm_r` (arm block + held prop not drawn).
- Valid faces ONLY: neutral happy smile_big panic shy_xo zen deadpan evil_grin shocked nervous_smile horrified
  stunned relieved raised_brow talk smug stern bored dizzy determined laugh scream strain yell eyes_shut
  wave_smile off squint hopeful tired_laugh sing pinpoint soft_smile sly_grin. Pose 'flush' 0..1 = red head
  (sneezer), 'sweat' 0-3.
- frame.py draws overlay dicts whose 'kind' is in `bar99.KINDS` ('bar', 'title', 'download') or `cards.KINDS`.
- Captions are already built (captions_data.py): 92 chunks incl. "AH!" "ALMOST," x3 in each drop.

## bar99.py (the 99% bar) — sheets tests/bar/out/sheet_2d.png, sheet_3d.png
- 2D sticker: `bar99.sticker(cam, world_pos, t, pct=99, w=360, dy=-110, label=None, pointer=True)` -> overlay dict
  or None (kept inside the safe area and out of the caption band). Or raw `{'kind':'bar','xy','w','pct','t',
  'tick_from','label','pointer','shake'}`. Digit cap 54 px at w=360; use w >= 300 for the bar a beat is about,
  >= 200 for a secondary one. pct float 99.6 strains toward full; 100 = green pop ('t' = seconds since).
  `dy` is a fixed px offset: pick it per shot so the bar sits beside the thing, not on it.
- `{'kind':'title','t':t,'text':'EVERYTHING STOPS AT 99%','y':310}`: occupies y ~250-440; fully on at t=0.
- `{'kind':'download','xy':(cx,cy),'t':t,'w':760,'buzz':seconds_since_buzz}`: use w 760-800 to fill the frame.
- `sky_bar(pct=99, t=0, shatter=None, glitch=0.0)`: 8 items at 99, 18 at 100, <= 577 shattering. `SKY['pos']`
  (-1, 61, -53); crowd stand points `SKY['crowd']` + `SKY['crowd_yaw']` (they face away from a street camera).
  CAMS: 'crowd' (2, 2.6, 22.5)->(0.6, 5.6, 0) fov 56 and 'sky' same pos ->(0.4, 55.6, -42): the S03 tilt is a
  lerp of the target; 'sky_wide' (0, 15, 28)->(0, 38, -40) fov 66; 'crowd_front'. From 'sky' the digits are
  ~330 px tall at y 767-1275. S09: `look('day', post={'bloom':0.45,'vignette':0.1,'grade':(255,255,255),
  'saturation':1.1})`, b2 = `sky_bar(100, 0, shatter=g-cue)` pulling back 'sky' -> 'sky_wide'. The shatter is
  strong at 0.1-1.0 s and thin by 1.8 s: cut or add your own falling sparkle by then.

## props_play.py — sheets tests/play/sheet2_arcade.png, sheet3_bears.png, sheet4_hoop.png
- PLAY: arcade (-30, 0, -56); claw (-36, 0.1, -52.6); grandma_kick (-36.5, 0.1, -49.85) yaw 180; worker
  (-37.6, 0.1, -50.1); walk_from (-33, 0, -48) -> walk_to (-19, 0, -48) yaw 90; hoop (1.5, 0, -6.6), rim centre
  (1.5, 3.0, -5.27); milo_dunk (1.5, 0, -3) yaw 180; milo_side (4.8, 0, -5); milo_flat (4.4, 0, 0.4) yaw 180
  (kit `plank` pitch 90); kevin_from (1.5, 0, -1.67); kevin_walk (3.2, 0, 3.6).
- CAMS: claw, kick, crawl, bears (shift pos+target x with grandma), hoop_wide, rim, flop, flat, shatter.
- Claw gag `claw_demo(t_local, pos, yaw)`: lifts -0.6..0, carries 0..1.0, lets go at 1.0 just short of the chute,
  teddy settles by 2.0 -> put t_local = 1.0 on `s05_drop`.
- Kick: `prop('claw_machine', glass=0, shards=False) + kick_glass(pos, yaw, t)` for t >= 0 (lands on the static
  smashed layout by 1 s). Kick pose leg_r=(125,0), arms (35,30), bend -12. WEAK: her body hides the burst from
  CAMS['kick']; stage the camera so the glass front and the leg are both clear (three-quarter front).
- `crawl_in(pos, yaw, t)` -> pose (legs out of the machine front). `bear_carry(style, pose, t, n=40)` ->
  {'items','pose'} (arms up; give the legs with avatar.walk first); stack 720 items, bears frame ~0.85 s: add
  only the arcade + machine, no extra town detail you cannot see. Worker is hidden behind her from 'bears':
  put him on the other side of frame.
- Hoop: `prop('hoop', pos=, rot=)`, `ball_on_rim(pos, yaw, t, k)` k 0..1 = tipping OUT, `rim_point`,
  `backboard_shatter(pos, yaw, t)` + `prop('hoop', shatter=t)`. Kevin: `flop_path(pos, yaw, k)` -> (pos, pitch),
  apex k 0.45-0.6, through the rim k ~0.83 (he clips the rim: hide with the slam shake), lands k=1;
  `kevin_ball(pose)` = ball in his jaws (Kevin jaw 0.75).

## props_gym.py — sheets tests/gym/sheet_rig.png, sheet_arms.png, sheet_kerb.png
- GYM: bench (18.6, 0, -5.6) yaw 180; lifter_stand (24.0, 0, -2.75) yaw 14 (on the driveway); sign (16.3, 0, -1);
  driveway_top (25, 0.07, -10.5), driveway_dir (0, 0, 1); drain (-40.5, 0, 3.5); castle (-43.4, 0.08, 1.45);
  kids (-39.7, 0.08, 1.9) yaw -25 and (-46.9, 0.08, 1.9) yaw 20.
- `bench_rig(pos, yaw, k, t, shake)` -> 'items' (bench, rack, bar, both trucks; NOT the lifter), 'pose' (add
  `avatar_items('gymbro', rig['pose'])`), 'gap_point', 'hooks', 'bar', 'face', 'truck_top'. k=0 gap 0.35, k=1
  racked. drop2 jerks: k 0 -> 0.25 -> 0 on each ALMOST.
- CAMS: bench_wide (lifter small and half hidden under the trucks: follow it with a push-in / cut closer),
  bench_gap, bench_face (face sideways; for a bigger read put the camera at the head end), after (S10: face ~250
  px), drain, castle.
- S10: `stand_after(pos, yaw)`, `flex_pose(pose, k)`, `arms_off(style, pose, t, slope_dir)` with t = g -
  CUE['s10_pop1'] (right arm at 0, left at +0.16 = `s10_pop2`), body keys from `arms_pose_keys(t)`. Call
  `props.set_camera(cam)` before pop/dust fx. The arms roll toward the street (+Z), i.e. toward a street camera.
- Kerb gag: `prop('brick_castle', done=False)`, the loose last brick `prop('brick', scale=2.0)`, `prop('drain')`.
  The missing brick is a small notch: sell it with a close camera + the bar sticker.

## props_food.py — sheets tests/food/sheet_cake.png, sheet_vend.png, sheet_flood.png, sheet_sneeze.png
- FOOD: picnic (-12, 0, -58) yaw 30 (baker ends up ~(-7.56, 0, -60.56)); vending (2.5, 0.08, 0.9) on Milo's
  sidewalk; vend_guy (2.5, 0.08, 2.85) yaw 180 (back to a street camera) or vend_guy_side (-1.6, 0.08, 0.25) yaw 90
  with arms ~(82, -4) so the window stays visible; sneezer (7.6, 0.08, 1.5) yaw -35; vending2 (-16.5, 0.08, 0.9);
  vending3 (-27, 0.08, 0.9); flood_x (-34, 16).
- `cake_rig(pos, yaw, k, t, style='baker', face=None, bird=False)` -> 'items' (table, tray, cake; NOT the baker:
  add `avatar_items('baker', rig['pose'])`), 'pose', 'gap_point', 'top' (bird perch), 'tray', 'base'. k 0-0.3
  wobble + lean, 0.3-0.55 the cake tips off the tray, 0.55-1 splat (the empty tray stays in his hands). Also add
  `picnic_dressing()` (trees, bunting, balloons).
- CAMS: cake_wide (frame 0 candidate: baker's face only ~120 px and his near arm crosses his chin: move the camera
  round toward his face side / closer so the face is >= 180 px while the cake still towers and the gap shows),
  cake_gap (the one-inch gap: a thin bright line; this camera sells it), cake_face (face ~210 px; push closer
  for the drop), cake_splat (the settled heap is off-frame in cake_wide: cut to this one for the aftermath),
  vend, vend_bag (`stuck_bag_point(pos, yaw, swing)` for the sticker), sneezer, sneeze_gust, flood.
- `prop('vending', pos=, rot=, stuck=True, swing=t, shake=t|None, burst=k)`; `chip_burst(pos, t, n=60, yaw=0)`;
  `chip_flood(x0, x1, k, t)` (k=1: 685 cached items, do NOT mutate; flood frame 0.82 s with the town:
  nothing extra in that frame) + `flood_height(x, z, k, x0, x1)` to float a character on it.
- Sneezer: `sneeze_pose(pos, yaw, k)` (k 0 = stuck leaning back, 1 = blown forward), `cobwebbed(style, pose, t)`,
  `sneeze_origin(style, pose)`, `sneeze_gust(pos, dir, t)` (fogs the frame around t 0.6-1.3: keep his face out
  of the cone or cut to the flying truck by then). The kit `nest` does not tilt with his head: place it with
  `props.on_head(style, pose)`.

## Kit reminders
- 9:16 is narrow: frame width ~0.43 x distance at fov 42. Keep the key light in front of faces.
- `engine.project(cam, xyz)` -> px. `tools/probe.py S04` prints `fr['_dbg']` entries with band / safe-area flags.
- Performance budget 0.9 s per 1080x1920 frame: the town is ~750 items; cull what the camera cannot see.
