# API_HEIST_cast: characters for the heist film (toon.py)

Sheet: `tests/cast/heist_sheet.png` (`python3 tests/cast/heist_sheet.py [lineup faces poses]`): styles front + 3/4,
face close-ups, poses with placeholder props (pad, hammer, glass case, bush, wheel, candy bar, taser, bunk).
Backward compatible: all 66 older styles x 27 poses build byte-identical items (`python3 tests/cast/heist_digest.py
check`). Everything in API_CHOKE / API_TWITCH / API_LEG still applies (vibrate/apply_vibrate, eyes_huge, smug_shades,
missile, flung, sprint, lie_back, pistol_frames, hand_world, mouth_point, crowd LOD ...).

## Styles (`toon.avatar_items(name, pose)`)
- `milo_gamer` (S01): navy night hoodie, grey sweatpants, messy spiky hair, BLOODSHOT eyes by default (`'bloodshot': 0`
  turns them off), default face `deadpan`.
- `milo_robber` (S01-S07): black hoodie, blue jeans, black sneakers, LOPSIDED black knit SKI MASK (askew eye + mouth
  holes with grey knit rims, slumped crown, neck ribs). Eyes/brows/mouth read through the holes. Default face `smug`.
- `milo_jail` (S07 b3-b4): orange jumpsuit (white tee V, collar, snaps, pocket, plain barcode-ish patch, no text),
  short sleeves, white slip-ons, default `deadpan`.
- `cop1`..`cop4` (`toon.COPS`): text-free uniform (no POLICE print): police cap, gold SHIELD badge, placket + buttons,
  pocket flaps, blank name bar, shoulder radio. cop1 = moustache, cop2 dark skin, cop3 big grey-haired (1.12),
  cop4 woman (lashes). Default `deadpan`. The old `cop` (with chest text) is unchanged; use cop1-4 on screen.
- Style keys (any style dict): `ski_mask` True|rgb, `bloodshot`, `jumpsuit {'color','tee'}`, `cop_badge` rgb.

## Face / head pose keys (all default off)
- `bloodshot` True|0..1: big white eyes with red rims + red veins, tiny pupils (follow `look`), dark bags, brows up
  (wide stare). Blink works (`blink` > .85 closes them). Example: `{'bloodshot': 1, 'look': (0, -0.4)}`.
- `bump` 0..1: chunky red faceted forehead bump with a glint; values < 1 pop with OVERSHOOT (0.6 is bigger than 1),
  so drive 0 -> 1 over ~4 frames on "skull" and then keep `bump: 1` for S02-S07. Sits ON TOP of the ski mask.
- `ski_mask` (pose overrides style): `mask_tilt` deg (default -13 = lopsided; 0 = straight; +20 the other way;
  animate it a few degrees on impacts). `mask_up: True` = mask rolled up into a lopsided beanie, face bare.
- `sweat` True|0..1 + `sweat_t` (s): 3 blue drops sliding down the temples (S05 b3). `{'sweat': 1, 'sweat_t': g}`.
- `handcuffs: True`: steel rings on both wrists + chain (set automatically by cuffed poses below).
- New faces: `grin_smug` (huge wide toothy lopsided grin, half lids; S04 b2, S05 b1), `serene` (closed content arcs +
  soft smile; S07 b1-b2). Existing: `deadpan` (S07 b4), `shocked` (rebound), `eyes_wide` + `mouth_open` (chew),
  `grit` (tased), `smug`, `confident`, `eyes_squeeze` (bonk frame). Aliases: grin_cocky, blissful, chill, dreamy.
- All flat face pieces (holes, eyes, grin) read front to ~45 deg; the mask hides features at full profile.

## Prop frames (all world 4x4s; scale props by the style/pose scale)
- `toon.controller_frame(st, q)`: pad centre between the mitts, +X to the right hand, +Y up, +Z forward.
- `toon.hammer_frame(st, q)`: origin right mitt (grip), +Y up the handle to the head (head centre at
  `HAMMER_L`=1.05), +Z = striking face (claw at -Z). `toon.hammer_head(st, q)` = head centre world xyz.
  Works with door_kick / hammer_swing / hammer_rebound (they store `hammer_dir`/`hammer_strike` in the pose).
- `toon.wheel_frame(st, q)` (drive): wheel centre, +Y 12 o'clock, +Z forward/away from driver (face tilted 30 deg),
  radius `WHEEL_R`=0.42; column along +Z.
- `toon.bar_frame(st, q)` (tased_chew): origin mitt, +Y toward the mouth; centre a ~0.55 bar at local y 0.1.
- Watch in grab_run: `hand_world(st, q, 'r')` (+0.15 up). Taser/pistol in cop_aim: `toon.pistol_frames(st, q)`.

## Poses (return pose dicts; put face/bump/etc in the input; IK poses ~25-50 ms, build once per frame)
- `controller_hold(pose, style='milo_gamer', cuffed=False)`: mitts at mid-chest on the pad. S01 b1: animate the
  pad falling from `controller_frame` yourself; open the hands with a small `arm_*` offset.
- `thumbs_mash(pose, t, style='milo_jail', cuffed=True, rate=7)`: hands at the chest alternately pop up thumb-out
  and jab down as fists, `rate` jabs/s; cuffed = wrists together + handcuffs. Hard-cut mid-jab for the END.
- `door_kick(pose, k)`: 0-.3 chamber knee up, .3-.45 SNAP kick straight forward (leans back), .45-1 hold; right fist
  holds the hammer high (hammer_frame). Door plane ~2.4 in front of pos (sole at kick).
- `hammer_swing(pose, k)`: two-hand overhead (k0) -> slammed down in front at waist (k1, accelerating). Put the glass
  case top at `hammer_head` at k=1 (~y 2.3 world, ~1.9 forward).
- `hammer_rebound(pose, k)`: k0 = swing end -> 1 hammer flipped up, head on the forehead, head snapped back,
  knees buckle (~3 frames). Add `bump` from k~0.8. Shake.
- `grab_run(pose, t, speed=2.6)`: stiff sprint, right fist straight up with the watch, left arm pumping.
- `waddle(pose, t, speed=2.2)`: crouched shuffle with roll/yaw wobble, fists tucked; advance ~0.9*speed /s.
- `bush_crouch(pose, k=1, t=0)`: low squat, BUTT HIGH sticking back (-Z), torso folded forward, head craned up.
  Centre the tiny bush on the knees: midpoint of `knee_point(st, q, 'l'|'r')`; the backside pokes out behind.
  Spotlight target (the backside): midpoint of `hip_point(st, q, "l")` and "r", ~0.3 behind.
- `drive(pose, seat_y=1.45, steer=0)`: seated, leaning back, fists at 10 and 2 on the wheel (steer deg).
- `dive_out(pose, k, center=None)`: 0 crouched lean out of the door -> 1 horizontal face-down, arms ahead, head up;
  flies along +Z of yaw, `center` = world body middle (like missile).
- `tased(pose)`: rigid plank face-up on the ground, arms locked at the sides, toes up, face `grit`. ground=True,
  pos = floor point at the FEET, head toward local -Z. Then `toon.apply_vibrate(q, g, amp)` LAST.
- `tased_chew(pose, k=1, t=0, rate=3)`: tased + right fist shoving the bar into the mouth (k 0 side -> 1 mouth),
  `mouth_open` chomps with t (face `eyes_wide` default). apply_vibrate LAST, then read `bar_frame`.
- `backseat_chill(pose, seat_y=1.45)`: slouched back, knees apart, hands cuffed BEHIND, face `serene`.
- `bunk_sit(pose, seat_y=1.0, t=None, cuffed=True, rate=7)`: low bunk, knees high, feet flat on the floor
  (`floor_y` in pose, default 0), elbows in; t given -> thumbs_mash, else controller_hold.
- `cop_aim(pose, style='cop1', aim_yaw=0, aim_pitch=0)`: staggered stance, both arms locked out at shoulder
  height, fists together, face `cold`. Taser/pistol at `pistol_frames` (+Z = barrel). Eight cops: COPS[i % 4].

## Caveats
- The mask is the head mesh recoloured + flat holes: the holes float slightly at the cheek edges seen past ~50 deg.
- crowd LOD (`lod=True`) draws no mask holes / badge details: keep the robber at full detail; LOD cops are fine.
- `bump` uses `_ease_back` overshoot: never park it at 0.4-0.8 (it looks swollen); hold 1.
- Sheet props are placeholders for the props/FX agents.
