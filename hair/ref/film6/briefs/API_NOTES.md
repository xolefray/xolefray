# API NOTES for animators (director's digest of the phase-1 hand-offs)

The module docstrings are the reference (read them: engine.py, avatar.py, cast.py, props.py, creatures.py,
set_town.py, set_bedroom.py, set_sky.py, overlay.py, world.py). This file adds recipes and gotchas.
`tests/director/lookdev.py` is a WORKING example that puts the real cast into the real sets (rope to a mailbox,
kid by his cloud, Vince on the balcony, vault hoisted on the island, Kevin in the dent) — copy from it.

## Frame dict (what a shot function returns)
```python
{'cam': {'pos','target','fov','roll'}, 'items': [...], **look('day', center=feet_xyz, radius=30), 'overlay': [...]}
```
`world.look(name, center, radius, **override)` gives sky + light + post + fog + shadows for 'day' | 'gold' |
'night' | 'space' | 'room'. `world.blend(look_a, look_b, k)` for transitions (S10 night->gold, S17 gold->day).
Always pass the shadow `center` = the subject's feet (or the ground point under a floating subject) and a radius
that covers what is in frame (18-40; up to 110 for views from high above). `look(..., shadows=None)` for pure sky.
Never mutate a cached list (`town_items()`, `town_sky()`, `mansion_items()`...): build `items = list(a) + b + c`.

## Performance (matters: 3,516 frames)
Budget <= 0.9 s per frame at 1080x1920. Town = 753 items, `world.town_sky()` = 1,231 (mansion 614 + 3 cloud
layers), `props.loot_field(n=40)` ~ 820, vault ~ 150. Include only what the camera can see:
`world.town_sky(mansion=False)`, `town_sky(layers=(1,2))`, a few `set_sky.cloud(...)` instead of whole layers,
`loot_field` with n <= 24 unless it is the hero of the setup. Print each setup's item count and warm render time.

## Characters (avatar.py / cast.py)
- Styles: milo, milo_pack, vince, grandma, tbkid, neighbor, town1..town8 (iron boots).
- 'r' = the body's +X side = SCREEN-RIGHT when the character faces the camera (anatomical left).
- Arms/legs are (fwd, side): fwd 0 hangs, 90 forward, 180 up; side > 0 outward.
- Pose keys: pos, yaw, pitch, roll, lift, bend, head_yaw, head_pitch, arm_l/arm_r, leg_l/leg_r, face, blush,
  sweat, scale, look (dx,dy pupils; +dy up), blink 0..1, mouth 0..1 (with face 'talk'), prop_r/prop_l,
  boots (None|'iron'|'gold'), backpack (bool), pack_sag 0..3, shades (bool), squash, glow 0..1, ground (bool).
- Faces: neutral happy smile_big panic shy_xo zen deadpan evil_grin shocked nervous_smile horrified stunned
  relieved raised_brow talk smug stern bored dizzy determined laugh scream strain yell eyes_shut wave_smile.
- Helpers (return pose dicts): arms_crossed, shrug, wave(pose,t,side), float_idle(pose,t), rocket_up(pose,t),
  flail(pose,t), lie_back, belly_flop, sit_ground, run(pose,t), kick_boots(pose,t), hug_front + hug_point,
  hoist_overhead + overhead_point, point_up(pose,k), clutch_chest, sit_cross.
- Matrices: hand_matrix(style,pose,side), foot_matrix, back_matrix, pack_top; ring_point(style,pose,side) = the
  rope ring on a worn boot. head_center / head_top for framing and overlay anchors.
- Held props: `'prop_r': 'toothbrush'` or `{'name':..., 'rot':(yaw,pitch,roll), 'offset':(x,y,z), 'scale':s, **kw}`.
  Default rot (0,90,0): the prop points forward when the arm hangs and up when the arm points forward. Check
  every held prop in a still; pass a rot if it covers the face.
- The face is a flat decal: avoid pure profile close-ups of faces; 3/4 is fine.
- lie_back / belly_flop: set 'backpack': False (auto-grounding counts the pack). lie_back: feet at pos, head
  toward -Z of the yaw.
- Skirts/robes are rigid: no running or kicking for grandma / neighbor (rocket_up is fine).

## Kevin and gulls (creatures.py)
- `turtle_items(pose)`: pos, yaw, pitch, roll, scale, head 0..1, head_yaw, head_pitch (+ = nose down), jaw 0..1,
  chew (phase; `t/1.2`), walk (phase; `t/2.4`), blink (use `sin(pi*u)` over 0.4 s), crown, rock
  (None|'rock'|'gravel'|'nugget'|'strap'), squash, sink. `turtle_mouth/head/top(pose)` give world points.
- His eyes are on the FRONT of the head only: keep cameras front or 3/4-front on him; never pure profile.
- In the backpack: `creatures.turtle_in_pack(avatar.pack_top('milo_pack', pose), chew=t/1.2, rock='gravel')`
  (faces the wearer's back by default). Visible from the FRONT over Milo's shoulder (S02 b1):
  `turtle_in_pack(M, face='front', offset=(0.6,0.2,0.25), lean=42, head_yaw=10, chew=...)`.
  `turtle_in_pack_mouth(M, ...)` for falling crumbs; `turtle_in_pack_head` for a camera target.
- S07: `kp={'pos': TOWN['kevin_dent'], 'sink':0.2, 'yaw':..}` + `creatures.dent_items(pos, extra=0)`; "Forty
  pounds": sink 0.15 -> 0.3 and extra 0 -> 2 (cracks are deterministic; raising extra only adds cracks).
  Milo's sneakers: `TOWN['kevin_milo_feet']`.
- S14 strap bite: `rock='strap'` draws a gold strap through his bite; or place the real `props.strap(a, b)` so it
  passes through `turtle_mouth(pose)`, animate jaw 0.6 -> 0.1 on the CHOMP, then `props.strap(..., broken=True)`.
- On the vault: `pos = vault top centre`. In the gold pond: `crown=True, rock='nugget', sink ~0.3`.
- `seagull_items({'pos','yaw','pitch','roll','scale','flap': t*2.5,'angry':True})`, +Z = beak.

## Props (props.py)
- `prop(name, m=None, pos=None, rot=(0,0,0), scale=1.0, t=0.0, **kw)`; origin = grip/base, +Y up, front +Z.
  cash coin penny nugget diamond(size) chest(open,glow) vault(door,rays,emit) shovel bucket(fill,handle) rock
  pebble gravel(n) sandwich(bitten) sandwich_bag toothbrush teacup crown slipper scale_pad
  drone(payload='sandwich_bag',string,swing; rotors spin with t) mailbox_anchor iron_boot gold_boot strap nest.
- `rope(a, b, sag, floor=None)`, `chain(a, b, sag, gold=True)`, `strap(a, b, broken=False)`.
  Rope from a boot to a mailbox: `props.rope(TOWN['lawn_a_ring'], avatar.ring_point(style, pose, 'l'), sag=0.15)`;
  animate sag 0.8 -> 0 with an overshoot for "goes taut".
- `loot_field(seed, center, size, n, t)`; standard placement `world.W['loot_center']`, `W['loot_size']`.
- 3D fx (billboards): glow(pos, radius, color, strength), sparkle(pos, size, t), puff(pos, size, t),
  trail(a, b, width, color) (b = bright head; aim across the frame, not at the lens), beam(pos, height, radius,
  color), burst(pos, t, n, color, speed, gravity).
- Vault: 2.2 cube, origin at base centre. Hugged: `hug_front` pose + vault at `hug_point - (0,1.18,0)`.
  Overhead: `hoist_overhead` + vault at `overhead_point - (0,1.18,0)`. With door>0 + rays keep post bloom <= 0.3.

## Town (set_town.py) — ground y=0, street along X (road z 3..11), hero houses on the -Z side facing +Z
- `town_items(pond=False, time='day'|'gold'|'night')`. Landmarks in `TOWN` (+ `TOWN['yaw'][name]`): milo_yard,
  milo_door, pond, pond_side_a/b, grandma_stand, grandma_bucket, neighbor_lawn, kevin_dent, kevin_milo_feet,
  street_a/b/c, street_crowd, crowd_spots (12), lawn_a, lawn_a2, lawn_a_ring, mailboxes, rings.
- CAMS: street_wide, yard_medium, yard_pond, yard_grass_side, grandma_low, grandma_wide, neighbor, kevin_low,
  lawn_a, street_crowd, look_up, above_20/45/90 — starting points only; re-aim for the caption band.
- Grandma's backyard is not visible from the street: use grandma_low / grandma_wide style cameras.

## Bedroom (set_bedroom.py) — S08
- `bedroom_items()`, `ROOM`, `CAMS` (mirror_ots, mirror_side, ceiling_bonk, bed_kevin, room_wide), look('room').
- Mirror plane z=-6: `items += avatar_items('milo', p) + avatar_items('milo', mirror_pose(p))`; use
  `mirror_items(list)` to reflect Kevin/props/fx. Milo at `ROOM['mirror_stand']` (yaw 180 faces the mirror).
- `ROOM['bonk_lift']` 3.29 = hair touches the ceiling; `bonk_lift_head` 3.80 for a one-frame impact overshoot.
  For the ceiling_bonk camera turn Milo to yaw ~18 so his face shows. Above lift 7 his reflection leaves the mirror.

## Sky (set_sky.py) and world.py
- `world.W`: mansion, island, blimp, storm, moon_night, moon_day, loot_center, loot_size, kid, kid_cloud.
  `world.town_sky(mansion=True, layers=(0,1,2))`, `world.gold_sky_layers()`, `world.kid_cloud_items()`.
  The Toothbrush Kid floats at `W['kid']` beside `kid_cloud_items()` in BOTH S01 and S18 (same place, same cloud).
- `MANSION(W['mansion'], 0)`: balcony, balcony_lean, balcony_rail, chain_tops/bottoms, cameras boots_cam,
  hero_cam, wide_cam, low_cam, balcony_up_cam, yard_up_cam; `crane_cam(lm, k)` for the S05 crane (check that no
  town house blocks it).
- `BLIMP(pos, yaw)`: hatch, grab_stand, raid_cam, and `behind_upper_left` (already computed so the hidden kid
  lands at ~x 225, y 330 px in raid_cam at ~95 px tall).
- `storm_cloud_items(pos, t, zap)`, `storm_bolt_tip(...)`.
- `island_items(W['island'], rays=True, t)`; `ISLAND(W['island'])`: surface_y 400, vault_spot (0,400.6,-3),
  vince_land (-5.8,400,1.5), milo_land (5.8,400,1.5), edge, kevin_path_a/b, cameras wide, low_boots,
  up_into_space, from_below, from_town. S10 b2 hero: `island_items(..., ray_strength=2.5) + island_halo(pos)`.
- `moon_items(pos, radius, phase='full'|'day')`, `moon_rider(pos, radius)` (feet point for a tiny figure).
- `sky_for_height(y, base)` for the S11 climb and the S17 fall.

## Overlay (overlay.py) — everything in 1080x1920 px; project world points with `engine.project(cam, xyz)`
- `'overlay': [ {...}, ... ]`; each dict has 't' = seconds since that overlay appeared (compute from a cue).
- {'kind':'arrow','xy':tip,'t':t,'angle':deg,'size':220}: angle in screen degrees, y down: 0 = points right,
  90 = down, 180 = left, 270 = up, 225 = up-left (body below-right of the target).
- {'kind':'label','xy':(cx,cy),'t':t,'title':'MYTHIC CLOUD VAULT','value':'$10,000,000,000'}.
- {'kind':'endcard','t':t,'lines':['DID YOU SPOT HIM','ALL 3 TIMES?'],'y':1260}.
- {'kind':'fx','name':N,'xy':..,'t':t,...}: stars (orbit=True for the dizzy halo; xy >= 40 px below y 700), pop,
  snap, sparkle, dust (xy = ground point), lift (xy = feet, w, strength), gravity (same keys), speed
  (dir 'up'|'down'|'radial', strength), flash (color, alpha), shock (flat=0.35 for ground rings), sweatdrops,
  vignette_gold (strength).
- Local overlays are clipped out of the caption band (y 480-700): place them clear of it.
- The caption is added by the pipeline; never draw it yourself.

## Engine notes (from the ENGINE hand-off)
- Keep the key light in FRONT of characters (world.look does). A floater high above the ground throws its
  shadow far to the side with a slanted key: for readable "floating" add `engine.blob_shadow((x, ground_y, z),
  radius, alpha)` straight below the character (shrink radius/alpha with height), and keep the shadow `center`
  near the subject.
- Optional frame keys: sky 'twinkle_t' (seconds; animates the big stars), shadows 'soft', item 'decal': True.
- Additive beams over a bright day sky wash out to white: keep glows/beams for gold, night and space looks, or
  use the props fx default (alpha + emit).
- `R.profile = True` then `R.timing` gives a per-pass breakdown if a setup is slow.
