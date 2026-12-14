# API_CHOKE_cast: characters for the choke film (toon.py)

Sheet: `tests/cast/choke_sheet.png` (`python3 tests/cast/choke_sheet.py [lineup faces poses]`): style lineup front +
3/4, face close-ups, poses with placeholder props. Backward compatible: all 54 pre-choke styles x 20 poses build
byte-identical items (`python3 tests/cast/choke_digest.py check`). Everything in API_TWITCH / API_LEG still applies
(missile, flung, eye_world, hand_world, hand_upright, crowd LOD, nervous/scrunch/flat faces, mouth_open ...).

## Styles (`toon.avatar_items(name, pose)`)
- `milo_suit` (S01-S06): navy suit, white shirt, RED tie. `milo_hoodie` (S07-S08): grey-green hoodie (hood bunched
  at the back, pocket, drawstrings), jeans. Add `'mustache_big': True` in the pose for Ohio.
- `date`: red sleeveless dress, hair up (bun), gold necklace + earrings, lashes, red lips; default face `coy`.
- `waiter` (white shirt, black waistcoat, bow tie), `busboy1` / `busboy2` (white jackets, brass buttons,
  `toon.BUSBOYS`), `chef` (white double-breasted coat, red neckerchief, tall pleated toque, moustache, default face
  `swear`).
- `fed`, `fed2` (bald), `handler` (bigger, scale 1.14): black suit, black tie, sunglasses, earpiece on the RIGHT ear
  (+X, screen-left when facing camera); default `deadpan`. `toon.FEDS`.
- `hazmat3` / `hazmat4`: YELLOW hazmat suits (`toon.HAZMAT_Y`); hazmat1 (white) / hazmat2 (lime) still exist.
- Style keys (any style dict): `sunglasses`, `earpiece`, `mustache_big`, `lashes`, `earrings` rgb, `lips` rgb,
  `neckline` rgb, `waistcoat` rgb, `bowtie` rgb, `chef_coat {'color','buttons','rows'}`, `neckerchief` rgb,
  `hoodie {'color','string'}`, `hat: ('toque', rgb)`.

## THE CHOKE FACE (pose keys, all default off)
- `choke_k` 0..1: head + neck skin -> deep eggplant purple (facets stay readable). Ramp 0->1 over ~0.4 s at "purple"
  (S02 b3); S08 b2 snap it to 1. S03-S04 "still purple-ish": 0.35-0.5.
- `mouth_clamp` True|0..1: lips pressed into a fat bar with strain ticks + big PUFFED cheeks (cheek balloons
  take the head colour, so they go purple too).
- `eyes_huge` True|0..1: eyes become big white discs, small pupils (follow `look`), brows ride up. Values <1 pop in
  with an overshoot: drive 0->1 over ~3 frames for the "snap HUGE" (S01 b2). Overrides the face's own eyes.
- `toon.choke_face(k=1, face='worried', huge=1, clamp=1)` -> dict of the keyframe keys; merge into a pose:
  `p = dict(toon.date_sit({...}, style='milo_suit'), **toon.choke_face(1.0))`. Brows come from `face`:
  `worried` = panic / \ (S03 b3), `cold` = \ / (S03 b4: `choke_face(1, 'cold', huge=0)` gives cold narrowed eyes).
- `toon.vibrate(g, amp=1, hz=14)` -> {'pos': (dx,dy,dz), 'roll','yaw','pitch','head_pitch','head_yaw'};
  `toon.apply_vibrate(pose, g, amp, hz)` adds it (call LAST, after the pose helper). Deterministic in g.
- Tears: spawn tear cubes at `toon.eye_world(st, p, 'l'|'r')`, spray along `toon.eye_out(st, p, side)` (sideways).
  Recompute per frame AFTER apply_vibrate so they follow the jitter.

## Faces / accessories
- New faces: `cold` (\ / thick brows, narrowed eyes, flat line), `dying` (/ \ brows, heavy droopy lids, sagging open
  mouth; `mouth_open` 0..1 flaps it), `smug_shades` (smug + sunglasses drawn automatically, smirk), `scream_big`
  (date: huge shriek with teeth + tongue; plain `scream` is unchanged and small), `swear` (chef: \ / brows, wide
  yelling mouth with both teeth rows; `mouth_open` flaps). Existing `shocked`, `nervous`, `panicked`, `gulp` fit too.
- `sunglasses: True|rgb` (pose or style): big flat black shades with glints and arms. Brows stay visible above.
- `mustache_big: True|rgb` (pose or style) + `mustache_tilt` (deg, default -9): MASSIVE crooked black faceted fake
  mustache with a peeling glue tab; it hides the mouth (fine for S07; with the choke face it still reads purple).
- `earpiece: True`: clear bud on the right ear + wire and coil down into the collar (reads at 3/4 from +X side).

## Poses (return pose dicts; put face / choke keys in the input). pos x/z = seat point for seated ones.
- `date_sit(pose, seat_y=1.45, table_y=None, style='date', lean=8)`: upright, forearms on the table, open hands flat.
  Milo + date face each other (yaw 0 / 180) at a ~1.4 wide table; table_y default seat_y + 1.
- `flip_back(pose, k, seat_y, back=0.55, style='date')`: 0 seated -> 1 flipped backward in the air (rigid arms up,
  legs kicking up, arc). Default face `scream_big`. Chair: `toon.tip_chair_frame(pose, min(1, 1.4*k), back)`.
- `flop_point(pose, seat_y, table_y, t, style='milo_suit', tremble=1)`: slumped onto the cloth, head on the table
  looking forward, right arm out along the table pointing, trembling with t; default face `dying`. Camera from the
  front/table side (yaw ~15 off the face) to read face + arm.
- `carried(pose, center, t, face_up=True, style='chef')`: rigid horizontal, mitts clamped on a big object on the
  chest. Object (butter) at `toon.hug_frame(style, q)` (+Y = along the body, +Z = out of the chest).
- `carry_side(pose, t=None, style='fed', hip=2.5, out=0.75)`: both fists together at hip height in front; t -> walk
  legs. Put the carried body's end (chef head or feet) at the midpoint of `hand_world` l/r.
- `stretcher_recline(pose, style, sip=1, lean=62)`: propped on the left elbow, legs straight, right hand with the can
  at the mouth (sip 1) or chest (0). pos = stretcher-top point under the hips (ground=True puts the lowest point
  on pos.y). Can: `hand_upright(st, q, 'r', tilt=40*sip)`; default face `smug_shades`.
- `slap_down(pose, k, table_y, style='fed')`: 0 open hand raised -> 1 palm flat on the table, bent over. Snap k in
  ~3 frames; folder under `hand_world(st, q, 'r')`. `stamp(...)` same with a fist from higher (stamp in the fist).
- `scribble(pose, t, seat_y, table_y, style='milo_suit', rate=6)`: hunched, right fist zig-zags on the paper, left
  hand pins it. Giant pen: `toon.pen_frame(st, q)` (origin = mitt, +Y up the shaft, tip at -Y).
- `shrug(pose, k)`: already existed (stiff, forearms out); use it seated too (sit first, then shrug).
- `set_down(pose, k, target, style='handler')`: 0 glass at chest -> 1 glass bottom on world `target` (bends for low
  targets). Glass upright at `hand_upright(st, q, 'r')`, bottom ~0.2 below the mitt.
- `chair_sit_plain(pose, seat_y)`: stiff upright, knees together, hands on thighs.
- `tipped_back(pose, k, seat_y, back=0.55, style='milo_hoodie')`: still seated while the chair tips back about its
  rear feet (1 = chair back on the floor, legs up). Chair at `tip_chair_frame(pose, k, back)` (same pose/back).
- `tactical_crouch(pose, aim_yaw=0, aim_pitch=0, style='handler', k=1)`: wide bent-knee stance, both arms locked out
  at eye level, fists. `toon.pistol_frames(st, q)` -> (M_l, M_r) at the mitts, +Z = barrel, +Y = up. ground=True.
- `storm_in(pose, t, speed=1.3)`: hazmat stride, leaning in, fists pumping. Advance pos by `toon.storm_dist(t, speed)`.
- Existing: `missile` for the busboys (yaw = flight direction), `flung` for the waiter, `sit`, `lie_back`.

## Caveats
- `eyes_huge` / `mouth_clamp` / shades / mustache are flat face pieces: they read front to ~45 deg; cheek puffs are
  3D. The earpiece only shows from the +X side.
- `stretcher_recline`, `flop_point`, `carried`, `date_sit`, `scribble`, `slap_down`, `stamp`, `set_down`,
  `tactical_crouch`, `carry_side` use IK `reach`: ~50 ms per call (flop_point searches the bend). Build the pose once
  per frame; avatar_items itself is ~2 ms (choke Milo ~48 items).
- `flip_back` k=1 is mid-air (head ~at floor level, airborne): cut or land on `lie_back` after.
- Sheet props (chairs, tables, butter, can, pen, pistols, glass, tears) are placeholders for the props/FX agents'.
