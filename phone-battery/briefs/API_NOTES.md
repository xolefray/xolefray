# API_NOTES — director's digest (read after BRIEF + DIRECTION; the module docstrings have the full detail)

Project root `/home/user/xolefray/phone-battery`. All modules below are FROZEN (read-only). The working example of
everything here is `tests/director/lookdev.py` (output `tests/director/ld_*.png`, sheet `lookdev.png`): COPY its
recipes (`sun()`, `face_px()`, `bags()`, `town()` helpers included).

## Scale and framing (the things that went wrong in look-dev)
- An avatar is 5.85 units tall; the head is ~2.5 units, head centre y 4.6, head top 5.85 (mayor with hat 6.5).
  At fov 40 the frame shows `0.73 x distance` units vertically: face px ~= 2640 * 2.5 / (2 * distance) ... simply
  MEASURE with `face_px(cam, style, pose)` (lookdev.py). Mediums need 16-22 units of distance at fov 40-46,
  close-ups 9-12. A camera 7 units from a face is a nostril shot.
- Faces must land in y 715-1540: with the camera at chest height aim the target ABOVE the head (y 6-7.5) so the
  body sits low and the sky strip (y 170-470) shows sky for the battery sun.
- The town street: houses front at z ~ -10, sidewalk z ~ 0-3, street z 4-12; there are trees / hedges on the
  NEAR side of the street at z > ~22: a camera at z 25-31 gets green blobs in the foreground (see ld_s04, ld_s16).
  Keep street cameras at z <= 21 (use a wider fov instead) or check the still.
- Roofs reach into the sky strip from low, far cameras and hide the sun's digits (ld_s08, ld_s16): after placing
  the sun, LOOK at the still. Fixes: tilt up, move sideways so the strip is over a gap between houses, raise the
  camera, or aim the sun at another x inside the strip (x 220-860).

## set_phone.py (import set_phone as SP) — the battery sun and the battery-driven looks
- `d = SP.aim_dir(cam, 540, 320)`; `size = 420 / SP.sun_px(cam, d, 1.0, pct)[2]`;
  `items += SP.battery_sun(cam, pct, g, dir=d, size=size, prev=None, since=None, state=None, face=None, sweat=0)`;
  look = `SP.phone_look(pct, g, mode, center=feet, radius=30, sun_dir=d)` — ALWAYS the same `d` in both.
  Icon box ~420 x 296 px ('under' layout: digits under the body). 4 items.
- Moving camera: aim ONCE from the first camera of the beat and reuse `d` (the sun then stays put in the world);
  re-aim per frame only to glue it to the frame (handheld shake: glue it).
- Tick: `battery_sun(cam, 41, g, prev=42, since=g - CUE['sfx_tick0'])` (digits roll 0.3 s, squash-pop, flash).
  Multi-step drop (S10 100 -> 12): prev=100.
- Colours are automatic: green >= 21, red 1-20 (<= 5 flashes + shakes), 0 = empty red outline.
  states: 'lowpower' (yellow), 'charging' (bolt), 'off', 'asleep' (night, closed eyes, z's). face='nervous',
  sweat=1.0 for S07.
- Looks by pct: >= 21 'day', 15-20 'alert' (sky pulses red, period 0.5 s), 6-14 'dusk', 1-5 'dim', 0 'off'.
  Explicit modes: 'day','alert','dusk','dim','lowpower','off','charge'. `SP.look_mix(a, b, k)` blends two looks
  (ramp k over ~0.25 s on a cue; 'off' is a hard cut). 'dim' and 'off' are dark navy (never black): keep faces
  readable with the `eyes` overlay; 'dusk' is pinkish.
- Night / lights out: `T.town_items(time='night')` (lit windows) + `SP.phone_look(0, g, 'off')` +
  `battery_sun(cam, 0, g)` (empty red outline) or `state='asleep'` (S09 night).
- `SP.status_icon(cam, name, g, at=(px, py), size=1.0, **kw)`: 'clock' (text='5:12' — use 5:12, never 4:20 or
  9:41), 'wifi' (bars 0..3 float), 'signal' (bars 0..4 float), 'plane' (orange), 'bolt', 'rotate', 'lock';
  kw pop=0..1 scale-in, pulse. size 1.0 ~ 300 px tall at fov 42; hero moments 1.3-1.6; next to a 360 px sun 0.6.
- `SP.veil_items(cam, dir, g, n=5)`: thin clouds in front of a glyph (telescope shots).
- THE CORD: `SP.cord_items(g, plugged=k)` (105 items; k 0 = plug lifted 7 units, 1 = home). The hill is far
  behind the town at (-50, 34, -236); street-level cameras cannot see the plug. Use ONLY `SP.CORD['cams']`
  ('cord_wide', 'cord_reveal_a' -> 'cord_reveal_b' interpolate target + fov, 'cord_near') with
  `world.town_sky(mansion=False, layers=(1, 2))`, `dir=SP.CORD['sun_dir']`, look 'charge'. The cable reads as a
  pale cream column into the sky; the white plug block and its green light sit on the hill (ld_s09_cord.png).
  `SP.CORD['near']` (+ 'near_yaw') = feet of a person dwarfed beside the plug (cam 'cord_near').
- Sheets: tests/sky/sheet_a_levels.png, sheet_b_looks.png, sheet_c_tick.png, final_hook_1080.png.

## set_town.py (import set_town as T) + world.py
- `list(T.town_items(time='day'|'gold'|'night'))` + `list(world.town_sky(mansion=False))` (ALWAYS mansion=False).
  Do not mutate the cached lists (build `items = list(...) + ...`).
- Landmarks `T.TOWN`: milo_yard (3.6,0,-5.6), milo_door (-3,0.5,-10.6), grandma_stand (-20,0,-30) (her backyard),
  neighbor_lawn (16,0,-5.4), street_a/b/c (x -8/8/24, z 7), street_crowd (0,0,7), crowd_spots, mailboxes
  [(x,0,-0.2)...] at x -33.2,-13.2,-6.2,12.6,46.8, lawn_a (-36.2,0,-3.2), yaw table `T.TOWN['yaw']`.
  Sidewalk height y 0.08. Cameras `T.CAMS`: street_wide, yard_medium, grandma_low, grandma_wide, lawn_a,
  street_crowd, look_up, above_20/45/90; `SP.CAMS['hook']` = the frame-0 camera.
- Doors of the hero houses do not open: for S04 "runs inside" stage citizens running up garden paths and
  vanishing behind a door-coloured slab / stopping at the door; the slam = a 2-3 frame camera bump + the house
  door flashing (props.glow / a quick 'fx' 'pop' overlay at the door's pixel). Keep it simple and readable.

## cast.py styles (pass the name to avatar.avatar_items)
`milo`, `grandma`, `neighbor` (bathrobe), `tbkid`, town1-8 (with boots) and `cit1`..`cit8` = `cast.CITIZENS`
(same people, normal shoes — use these as townspeople), `grocer` (green polo, default face 'panic'),
`suit` ('bored'), `mayor` (top hat, sash, 'nervous_smile'), `steve` (orange cap, star tee), `uncle` (Hawaiian
shirt, bare feet, moustache, 'shocked'), `statue` (all gold, 'smug'). Sheets: tests/cast/new_lineup.png,
new_closeups.png, cit_lineup.png. Faces that do NOT exist: 'grin', 'shock', 'stern' (use smile_big, shocked,
deadpan, angry). List them: `avatar.EXPRESSIONS` / the avatar.py docstring. Party hat: props 'party_hat'.

## avatar.py helpers
`avatar_items(style, pose)`; pose keys pos, yaw, pitch, roll, lift, bend, scale, arm_l/arm_r (pitch, out),
leg_l/leg_r, head_yaw, head_pitch, face, look, blink, mouth, sweat, flush. Helpers return pose dicts:
`run(pose, t, speed)`, `walk`, `wave`, `shrug`, `point_up`, `point_at`, `arms_crossed`, `clap`, `flail`,
`crouch`, `sit`, `cup_shout`, `hoist_overhead`, `freeze`, `frozen_wave`, `hold_phone`, `skid`, `sneak`.
`head_center/head_top/head_peak(style, pose)`, `hand_matrix(style, pose, 'l'|'r')`. Talking mouth: drive
`mouth` 0..1 from the word list (`audio/words.json`: open while a word sounds, shut in gaps) or a simple
6-8 Hz flap between a line's first and last word.

## props.py / props2.py / critters.py
- props: `prop(name, pos=, rot=, ...)`, `held_m(hand_matrix, rot, offset)`; kit props incl. 'bird', 'party_hat',
  'confetti', 'sparkle', 'phone', 'glow'. See its docstring.
- props2 `prop2(name, m|pos, rot, scale, t, **kw)`: grocery_bag (spill 0..1), flashlight (color, on), coffee_pot
  (fill), mug (fill), cake (lit), telescope (pitch=55; eyepiece 3.9 high, `telescope_eye()`), picnic_table
  (top y 2.2), puddle, cable (origin = plug head; ~3 units of white cable). `stream(a, b, t, frozen=True)`.
  Bags in both fists: lookdev.py `bags()`. Telescope lean pose: `{'pos': (0,0,-2.7) relative to the tripod,
  'bend': 26, 'head_pitch': -28, 'arm_r': (95, 6), 'arm_l': (80, -14), 'face': 'squint'}`. Cable in hand: arm_r
  (72, -18). Sheets: tests/props2/catalog.png, in_use.png.
- critters (import critters as C):
  - DOG: `C.dog_items(pose)` keys pos, yaw, walk (phase), bark, wag, sit, paw, head_yaw, tongue, frozen, desat;
    `C.dog_frozen({'pos','yaw'})` = the S16 preset (mid-bark, paw up, grey loading eyes); `C.dog_head(pose)`
    for the spinner anchor; `C.leash(hand_xyz, C.dog_collar(pose))`. The dog is 2.3 tall, 3 long.
  - CAR: `C.car_items(pos, yaw, roll, pitch, color, t, spin)` (4.9 x 8.6 x 5.75; +X = driver window);
    `C.car_driver_pose(pos, yaw, roll, wave=False|None|0..1, head_yaw=60, face=...)` -> pose for 'steve';
    `C.car_window_cam(pos, yaw, roll, dist, fov)`. Tumbling: slide pos along the car's -X ~1.4 units per 45 deg.
    The waving arm near the lens is a huge block: wave=False in close-ups, or pull back >= 14 units.
  - BIRDS: `bd = C.bird_drop(g - CUE['s08_drop'], start_xyz, seed=i, helmet=False, scale=2.4, vel=...)` ->
    `C.helmet_bird(bd['pos'], bd['rot'], g, flap=bd['flap'], helmet=..., scale=2.4, squash=bd['squash'],
    dizzy=bd['dizzy'], **bd['kw'])`. Before the cue it flies (pos = start + vel*t); stalls 0.07 s; falls
    (0.48 s from height 6: `C.bird_drop_time(start)`), bonk, small bounce, sits dazed (helmeted: bounces high,
    lands pleased). Time the START HEIGHT so each bonk lands on its `s08_bonk<k>` cue
    (fall time = sqrt(2*h/70)). Birds need scale 2-3 to read. `C.helmet(m|pos, scale)`,
    `C.helmet_crate(pos, yaw, n=12)`; mayor at crate pos + (2.2, 0, 0), yaw -35, arm_r (70, 8), helmet on fist:
    `C.helmet(m=P.held_m(A.hand_matrix('mayor', pose, 'r'), (0,0,0), (0,0.5,0)), scale=2.0)`.
  - Sheets: tests/critters/final_dog_frozen_1080.png, final_car_closeup_1080.png.

## set_extra.py (import set_extra as X) — flashlight lot (S05) and cafe (S06)
- LOT: `X.flash_lot_items(g, on=k)` (k 0..1 lights the torches in a wave across the frame: drive it from the
  `s05_click` clicks), `X.FLASH` landmarks, `X.FLASH_CAMS` 'medium' (b1), 'wide' (b2 reveal), 'low_hero',
  'door_gag'; `X.flash_look(center, radius=34, t)` (evening). ~1,600 items at on=1: set `post.bloom` 0.35 in the
  medium. Neighbour pose in lookdev.py. Sheets tests/seta/final_lot_medium_1080.png, final_lot_wide_1080.png.
- CAFE (interior, room |x| < 13.5, z -11.5..13.5: keep the camera inside): `X.cafe_items(g, hours=None, mug=False)`,
  `X.CAFE`, `X.CAFE_CAMS` 'pour_medium', 'stream_close', 'wide', 'clock_close', 'walk_side'; `X.POUR_POSE` for
  'suit'; pot + mug + stream recipe in lookdev.py; `X.cafe_look(lowpower=0.6, dusk=0..1)`; wall clock
  `hours=` (float hours, whirl it on `s06_lunch`); walker path CAFE['walk_a'] -> ['walk_b'] (yaw 90) behind the
  counter line; the fly: CAFE['fly'] -> ['nose']. Window sun: `SP.aim_dir(cam, *X.CAFE['sun_px'][cam_name])`,
  size ~0.5, state='lowpower'. Put the pill at y ~240 so it does not cover the window sun (ld_s06_cafe.png).

## set_park.py (import set_park as K) — park (S15, S03 optional) and tilt street (S12)
- PARK: `K.park_items(unveil=u, t=g)` (u 0 = statue under red cloth, 0.12-0.5 cloth flies off, >= 0.95 gone),
  `K.PARK` (statue_feet, milo, crowd [14 pts] + yaw tables, confetti, sparkles), `K.PARK_CAMS` (milo_medium,
  statue_hero, crowd_wide, whip_a, whip_b). Statue recipe in lookdev.py (703 px tall from (1.0,1.2,20)).
- TILT STREET (its own set; fall direction = world -X; camera roll +90 makes -X point down the screen):
  `K.tilt_items(slide=s, t=g)` (s 0..1 slides the five loose houses into the lake), `K.tilt_cam(k)` (hero cam,
  roll 90*k; ease it yourself, overshoot allowed), `K.TILT_CAMS` (upright_wide, tilt_k0, tilt_k1, steve_close,
  milo_post_close), `K.milo_hang_pose(face=...)`, `K.splash_items(pos, t_since_impact, size, up=(1,0,0))` (gravity is
  along -up: in the tilted world pass up=(1,0,0) so the spray flies 'up the screen'); `K.TILT['splash']` = [(pos, slide value at impact)] x 5 (all at the same point:
  vary sizes 1.4, 0.8, 1.0, 0.7, 0.9). Car landmarks car_start -> car_end -> car_rest (+ yaw table).
  The Steve close-up that reads (ld_s12_steve.png): car UPRIGHT in the world (roll 0) at car_rest + camera roll
  90 = lying on its side against the tree on screen; `C.car_window_cam(cp, cy, 0, dist=15, fov=36)`.
  In rolled cameras the sun may land behind houses: check and re-aim.
  Sheets: tests/setb/final_tilt_k1.png, final_park_statue_hero.png.

## overlay.py — 2D phone UI (frame['overlay'] = [dict, ...]; 't' = seconds since the element appeared)
Existing kinds (docstring): arrow, endcard, fx (stars, pop, snap, sparkle, dust, shock, sweat, speed, flash...).
New kinds:
- `{'kind':'lowbatt','xy':(520,310),'t':t,'pct':20,'width':760}` alert card, covers y 170-450: hide or shrink
  the battery sun while it is up (the card says 20%).
- `{'kind':'pill','xy':(540,240),'t':t,'text':'LOW POWER MODE','icon':'battery'|'plane'|'rotate'|'lock'|'bolt',
  'color':(r,g,b),'scale':0.82}` (877 px wide at scale 1: use 0.8-0.85).
- `{'kind':'slider','xy':(700,320),'t':t,'value':0..1,'width':470,'shake':0..1}` brightness slider (150 tall).
- `{'kind':'scope','xy':(540,1140),'r':430,'t':t}` telescope mask (keep r fixed; centre 1140 clears the caption).
- `{'kind':'bezel','t':t,'k':0..1}` phone frame sliding in. `{'kind':'tint','color':..,'alpha':..}`.
- `{'kind':'dim','k':..}` flicker (k >= 0.12; keep >= 0.35 on dark looks); `O.dim_flicker(t, strength, seed)`.
- `{'kind':'spinner','xy':..,'t':t,'size':160,'color':(255,206,30)}`.
- `{'kind':'timelapse','xy':(720,330),'t':t,'hours':6,'k':0..1}`.
- `{'kind':'comment','xy':(520,1470),'t':t,'text':'my battery: __%','width':820}` typing comment box.
- `{'kind':'bigpct','xy':..,'t':t,'pct':1,'scale':..}`.
- `{'kind':'eyes','t':t,'pairs':[(x, y, size, seed[, (lookx, looky)]), ...]}` white cartoon eyes for dark
  frames: x,y = projected head centre, size ~0.42 x face px (lookdev.py s19). Draw AFTER any dim/tint.
- arrow: `{'kind':'arrow','xy':(800,300),'angle':315,'size':260,'t':t,'color':(255,50,64),'bounce':1.0}`.
- endcard: `{'kind':'endcard','t':t,'lines':['COMMENT YOUR','*BATTERY %*'],'y':1260,'icons':'battery'}`.
Local kinds are clipped out of the caption band y 480-700 automatically. Mocks: tests/overlay/mock_*.png.

## Performance
Warm 1080x1920 times measured idle: town exterior + 6 avatars ~0.35-0.45 s; flashlight lot 0.45-0.5 s; cafe
0.3 s; park 0.2 s; tilt 0.25 s. Budget <= 0.9 s per frame. Other agents share the 4 cores: your timings are
inflated while they work.
