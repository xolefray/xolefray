# API_FREEZE_cast_props: characters (toon.py) and props/FX/creatures (props_fz.py)

Sheets:
- `tests/cast/freeze_lineup.png`: front, 3/4 and back views, plus heads.
- `tests/cast/freeze_faces.png`
- `tests/cast/freeze_poses.png`
- Script for the three cast sheets: `python3 tests/cast/freeze_sheet.py [lineup|faces|poses]`.
- `tests/props/freeze_props.png` and `tests/props/freeze_creatures.png`. Script: `python3 tests/props/freeze_props_sheet.py [props|creatures]`.

The toon.py changes are backward compatible. Every old style and pose produces items identical to before (checked by digest across all styles and nine poses). Everything in `API_SNEEZE_cast_props.md` still applies.

## toon.py: new styles
- `cashier`: red polo with a collar and placket, a white name tag, a red cap with a yellow logo patch and khaki pants. Default face is `deadpan`.
- `parka1` and `parka2` (`toon.PARKAS`):
  - Puffy orange or red parkas with quilting bands, a zipper, a reflective chest band and fur cuffs.
  - Fur-trimmed hood, with mirrored goggles pushed up on the hood.
  - Gloves, snow pants and boots.
- `diplomat`: navy suit, light-blue lanyard and badge (a generic white circle emblem, not a real logo), grey hair and glasses.
- SWAT: the existing `swat1`..`swat4` styles.
- New style keys you can mix into your own dict styles:
  - `polo`, `nametag`, `lanyard`, `cap_logo`, `goggles`
  - `parka={'fur', 'quilt'}`
  - `hat=('cap'|'parka_hood', col)`

## toon.py: new pose keys
All of these default to inert.
- `ice` (0..1): the flash-freeze material swap.
  - Every item turns glossy saturated cyan, keeping its relative lightness. Face ink turns dark navy.
  - The freeze sweeps up from the feet: 0.5 freezes the lower half, 1 freezes everything. Animate it fast for a flash, or slowly for the S07 "skin to frost" timelapse.
  - At `ice` >= 0.8, icicles pop out on the brows, chin and arms, and gloss streaks appear on the head and chest.
  - Combine it with an old `frost` value if you like.
- `head_flash` (0..1): the head, hair and hat go bright emissive cyan, with an additive glow sprite. Use it in S01.
- `brow_icicles` (0..1): three spikes per brow plus little drips. They have a built-in back-ease pop, so drive the value linearly.
- `tongue` (0..1): tongue length. It is 0.62 head-units at 1. The `tongue_out` face sets it to 1 by default.
- `jaw` (0..1.2): how far the maw drops. The `jaw_unhinged` face sets it to 1 by default.

## toon.py: new faces
- `jaw_unhinged` (aliases `maw`, `chug`): angry `\ /` brows and a huge dark maw with blocky teeth and a tongue lump. A lower jaw hangs below the head.
- `tongue_out` (alias `tongue`): wide eyes, an O mouth and a pink faceted tongue sticking straight out.
- `eyes_wide` (aliases `wide`, `brain_freeze`): a snapped-wide stare.
- Existing faces: `angry` is `\ /` and `worried` is `/ \`.

## toon.py: landmarks
- `tongue_tip(style, pose)`: world point at the tongue tip.
- `harness_point(style, pose)`: cable clip just above the upper back.
- `hand_upright(style, pose, side)`: 4x4 at the mitt centre with Y as body up. Use it for upright cups.
- `chug_frame(style, pose, k)`: the jug's 4x4. The spout tip is at local y = `toon.JUG_SPOUT`.
- `icicle_item(M, length, radius)`: the one shared icicle mesh. It points along M's -Y.

## toon.py: pose helpers
- `drink(pose, side='r', k, style)`: IK. `k=0` holds the cup at chest height. `k=1` puts the cup top just under the mouth. Pair it with `props_fz.slushie_in_hand` or `latte_in_hand`, whose straw auto-aims at the mouth.
- `chug_overhead(pose, k, style)`:
  - Sets the head back, `face` to `jaw_unhinged`, and both hands on the jug.
  - `k=0`: the jug is level in front of the face. `k=1`: it is tipped about 137 degrees, bottom up.
  - Pair it with `props_fz.chug_jug(style, pose, k, t)`.
  - It reads best in profile or 3/4. A straight front camera sees only the jug bottom over the face.
- `sit_throne(pose, seat_y=1.45, cup='r'|'l'|None)`: stiff, with forearms on the armrests. With `cup` set, that arm is raised. Follow it with `drink(p, 'r', k)` to sip.
- `dangle(pose, t, sway=1)`: limp, swaying slowly. Set `pos` y to the hang height.
- `shiver(pose, t, amp=1)`: rigid, hunched, with a fast deterministic jitter.

## props_fz.py
Every function returns a list of items and is deterministic in its arguments. Passing `m=` overrides `pos`/`rot`.

### Drinks and props
- `slushie_cup(pos, rot, level, scale, m, straw_to)`
  - The origin is the cup centre. The cup is 0.7 tall.
  - Neon blue, with a white band and snowflake, a clear dome lid with slush lumps, and a red straw.
- `slushie_in_hand(style, pose, side)`
- `slushie_jug(pos, rot, level, scale, m)`: a gallon jug with a translucent shell, a neon-blue core that follows `level`, a handle and a label.
- `chug_jug(style, pose, k, t, level=None)`: the jug in `chug_frame`, plus a pouring stream when `k` > 0.45. The level drops with `k` unless you pass `level`.
- `iced_latte(...)` and `latte_in_hand(style, pose, side)`
- `blender(pos, rot, spin_t, scale, m, frost, level, vibrate)`
  - The origin is the base bottom. It is about 1.4 tall.
  - `spin_t` spins the blades and vibrates the jar.
- `blender_on_tongue(style, pose, spin_t, pull, frost)`:
  - The jar is frozen onto `tongue_tip` and the blender hangs in front of the chest.
  - `pull` (0..1) pries it forward.
  - Use it with the `tongue_out` face, `shiver`, and `ice`.
- `crowbar(pos, rot, scale, m)`: red, 1.7 long along Y.
  - To put it in a mitt, use `m=toon.hand_matrix(...)`.
- `flashbang(pos, rot, scale, m, pin)`
- `flashbang_ice(pos, rot, k, scale, clink, seed)`:
  - `k` (0..1) pops a translucent blue cube around the canister.
  - `clink` is the time since landing. It adds a sparkle and bouncing chips.
- `harness(style, pose, cable_top)`
- `ice_throne(pos, rot, scale)`: the seat top is at y = 1.45, which matches `sit_throne`.

### FX
- `icicle(pos, dir, length, radius, color, seed)`: the one spiky cone. Brow icicles, frost breath shards, the throne and the mammoth's fur all reuse it.
- `halo(style, pose, t, size, rays)`: `t` is the time since the pop.
  - A gold faceted ring with an overshoot pop (0.28 s).
  - Faint additive god-ray cones from above, plus orbiting sparkles.
- `frost_breath(style, pose, t, power, spread, length)`: crystalline white-cyan shard clusters plus a spiky core, coming from `mouth_point` along `face_forward`.
  - `frost_jet(origin, dir, t, power, length, size, spread)` does the same from any point. Use a big `power` and `length` for the planet-scale exhale.

### Creatures
- `polar_bear(pos, yaw, pose=None, dance=None, face=None, scale=1, phase=0, walk=None)`
  - Standing, the bear is about 4.6 tall at scale 1. A person is 5.3, so use scale 1.1-1.2 if you want the bears taller.
  - `dance=t`: a stiff, snappy alternating arm-flail with a body sway and stomps. Give each of the three bears a different `phase`.
  - `pose={'stand': 0}`: on all fours. Add `walk=t` to walk.
  - Faces: `happy` (open mouth, the default while dancing), `neutral`, and `annoyed` (half-lids, `\ /` brows, frown).
  - Other pose keys: `arm_l`/`arm_r` as `(fwd, side)`, `elbow_*`, `leg_*`, `knee_*`, `head_yaw`/`head_pitch`/`head_roll`, `roll`, `lift`.
- `woolly_mammoth(pos, yaw, walk_t=None, scale=1.5, trunk=0)`
  - About 8.5 tall at 1.5.
  - Shaggy fringe made of brown icicle cones, curved tusks and a curling trunk.
  - `walk_t` drives a lateral-sequence walk with bob, nod and trunk sway. Advance `pos` by about 2.2 x scale units per second.

## Caveats
- Item counts:
  - Person: about 45-60. With `ice` = 1 add about 15.
  - Bear: about 45. Mammoth: about 145.
  - `frost_breath`: about 160 at `n=22`. `halo`: about 15.
  - Everything renders in under 0.15 s.
- The god-rays and the head-flash glow are additive. Over bright skies, keep the halo shot slightly darker.
- Ice is a color-only swap. The engine has no inverse rim, so the "glossy" look comes from emit, gloss streaks and icicles.
- The chug jug and the blender are alpha-sorted. Keep the character opaque.
- Renderer gotcha: creating a second `Renderer` of a different size, then rendering with the first, gave corrupted tiles in the sheet script. Use one renderer per size per process.
