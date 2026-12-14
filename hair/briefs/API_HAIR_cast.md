# API_HAIR_cast: characters for the wet-hair film (toon.py)

Sheet: `tests/cast/hair_sheet.png` (`python3 tests/cast/hair_sheet.py [lineup faces poses]`): styles front / 3/4 /
side, cowlick + face close-ups, poses with placeholder props (bed, comb, hammer, bumper, stairs+fridge, beam, bolts,
toilet, mallet, bill, drill, notice, wheel). Backward compatible: all 73 older styles x 35 poses build byte-identical
items (`python3 tests/cast/hair_digest.py check`). Everything in API_HEIST / API_CHOKE / ... still applies
(hammer_frame, hand_world, sweat, eyes_huge, lie_back, chair_sit_plain, apply_vibrate, phone_items ...).

## Styles (`toon.avatar_items(name, pose)`) - all default face shown in ()
- `milo_pj` (S01): light-blue sleep tee, navy pyjama pants with pale bands + cuffs, BAREFOOT, cowlick on (`blank`).
- `milo_biz` (S02 on): white tee under an OPEN teal short-sleeve shirt (collar, placket, buttons) with a CHEST POCKET
  on the wearer's left, jeans, white sneakers, cowlick on (`blank`).
- `landlord`: cheap brown suit, mustard tie lying on a big POT BELLY, cream shirt, COMBOVER (`hair: ('combover',
  rgb)`: horseshoe fringe + strands), small moustache (`smug`).
- `mechanic`: red cap, grey tee, blue OVERALLS (bib, pocket, straps, buckles), boots (`neutral`).
- `neighbor`: ginger curls, yellow tee, blue shorts, barefoot (`panic_big`). Add `'sweat': 1, 'sweat_t': g`.
- `inspector`: yellow hard hat, glasses, orange reflective vest with stripes, CLIPBOARD always in the left mitt
  (front of the belly when the hand is up, at the hip when the arm hangs; `toon.clipboard_frame`) (`deadpan`).
- Style keys: `cowlick` (default size), `barefoot`, `pj_bands` rgb, `overshirt {'tee'}`, `gut`, `overalls
  {'color','strap'}`, `clipboard`, `hair_film` (enables the squint/panic remap). No text on any clothes.

## THE COWLICK (pose keys override the style; all follow head pitch/yaw/scale)
- `cowlick` 0..1: one massive jagged faceted spike (5-sided stacked shards, sawtooth ledges, 4 root shards) off the
  front hairline, ~1.05x head height (tip ~0.95 above the head top standing). Hair colour with steel-blue lighter
  facets. Values < 1 grow with OVERSHOOT (0.5 is bigger than 1): drive 0 -> 1 over ~4 frames, then hold 1. 0 = off.
- `cowlick_bend` deg (+ tips the spike forward, - back; small, for levering), `cowlick_stretch` (length x, yank).
- `gleam_t` 0..1: bright glint band + white 4-point sparkle travelling base -> tip (None/absent = off). Sweep 0 -> 1
  over ~6-8 frames on fx_s01_shing.
- `toon.cowlick_frame(st, q, u=0)`: rigid 4x4 ON the axis at fraction u (0 base at the hairline, 1 tip); +Y toward
  the tip, +Z face forward, +X head right. Bolts: `cowlick_frame(st, q, u) @ rot_z(90)` (through along X).
- `toon.cowlick_tip(st, q)` world xyz (fridge base / bumper / ceiling contact). `cowlick_len(st, q)` world length.
  `cowlick_width(st, q, u)` -> (half X, half Z) world (facets jag +-20%). Base half-widths ~0.27 x 0.2 world.
- When the head pitches (lean, bow) the spike leans with it: lift_crouch k0 points it forward under the bumper.

## Faces (pose 'face')
- `blank` (dead-flat deadpan: half-lidded eyes under flat lid bars, flat brows, flat line), `smug_u` (big closed U
  mouth + dimple, heavier lids, one brow up), `shock_o` (white disc eyes, small pupils, brows up, tall dark O mouth +
  tongue; `mouth` 0.3..1 scales it), `squint_grit` (thick slanted slit eyes, heavy \ / brows, gritted teeth),
  `panic_big` (white disc eyes, / \ brows, wide open mouth with teeth), `proud` (closed ^ ^ eyes, small smile).
- On hair-film styles `squint` -> `squint_grit` and `panic` -> `panic_big` (older styles keep the old aliases,
  so old films are unchanged). Use the explicit names on other styles.
- `sticker: True|rgb`: bright green APPROVED permit (white check + "APPROVED", white border) over nose + mouth with
  wings round the cheeks; both eyes read above it. Front to ~45 deg.

## Other keys
- `concrete_feet: True|0..1`: grey faceted block round both feet up past the ankles (0..1 = pour height).
  `toon.concrete_box(st, q)` -> (centre, (sx, sy, sz), yaw) for the chute/splash.

## Frames (world 4x4s; scale props by pose scale)
- `pocket_frame(st, q)` / `pocket_world(st, q)`: milo_biz pocket mouth, +Y up out of the pocket, +Z out of chest.
- `comb_frame(st, q)` (comb_up): mitt, +Y along the spike, +Z toward it (teeth), +X along the comb.
- `hammer_frame` / `hammer_head` work with self_hammer. `mallet_frame` (head at `MALLET_L`=0.5, +Z strike face).
- `drill_frame`: grip, +Y = bit (tip at `DRILL_L`=0.95). `bill_frame` = `notice_frame`: mitt, +Y body up, +Z body
  forward (bill ~0.62x0.28 at local y 0.18). `wrench_frame`: mitt, +Y handle -> jaw (jaw ~0.55 = on the hub).
- `phone2_frame(st, q)` (toilet_sit): between both mitts, +Z screen toward the eyes. `clipboard_frame` (inspector).

## Poses (return pose dicts; put face/cowlick/sticker in the input; IK ones ~5-30 ms)
- `sit_up_bed(q, k, bed_y=1.5)`: 0 lying flat (head toward -Z) -> 1 bolt upright, small overshoot. pos = hips.
- `comb_up(q, k, style)`: right fist drags up the spike front, u 0.05 -> 0.55 (arm limit). Comb at comb_frame.
- `self_hammer(q, k, style, u=0.55)`: 0 hammer raised in front -> 1 head on the spike front at u (k^2).
- `lift_crouch(q, k)`: 0 crouched, head bowed, spike forward under a bumper -> 1 dead straight (ground=True).
  Put the bumper underside on `cowlick_tip` (k1) / along `cowlick_frame` (k0).
- `pry_lever(q, k)`: 0 head jammed forward (spike horizontal) -> 1 jerked back, chin up, arms flung back.
- `march_stairs(q, t, speed=.9, rise=.62, run=1, style)`: pos = foot of the flight, yaw = up-direction; sets pos
  itself, feet IK onto treads (foot i at y i*rise, z (i+.5)*run), head LEVEL, arms swing. `march_pos(t)` = travel.
- `brace_up(q, k=1)`: rigid, chin up, fists at the sides. Ceiling underside = `cowlick_tip(...)[1]`.
- `yank_down(q, k, style, tip_y=None)`: 0 braced -> 1 knees bent, hips down, fists pulling down, face squint_grit;
  tip_y given -> cowlick_stretch keeps the tip pinned (bolted). Bolts at cowlick_frame(u .5-.9) of THIS pose.
- `toilet_sit(q, seat_y=1.3, t, style='neighbor')`: knees together, both fists hold the phone up (jitter with t).
- `mallet_tap(q, k, target=None)`, `slap_sticker(q, k, target=None)`: inspector right arm (target = world point on
  the cowlick / Milo's nose), left arm keeps the clipboard. slap: open palm.
- `wave_bill(q, t)`, `drill_up(q, k, target=None)` (two hands, bit tip on target), `pocket_slide(q, k, target)`
  (target = Milo's pocket_world; 0 notice 0.4 above -> 1 at the mouth), `walk_out(q, t, speed)` + `walk_out_dist`.
- `mechanic_crouch(q, t, hub=None)`: kneeling on the right knee, wrench on the hub turning with t (ground=True).

## Caveats
- Spike is drawn whatever the hair/hat (no shadow cast, to keep the forehead clean). From full side it's narrower.
- Face pieces are flat: read front to ~45 deg. `self_hammer` contact is within ~0.12; nudge the prop if needed.
- march_stairs knees pop at high speed; keep speed <= 1 and cut on 1.5-2 s. Sheet props are placeholders.
