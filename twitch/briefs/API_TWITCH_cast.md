# API_TWITCH_cast: characters for the twitch film (toon.py)

Sheet: `tests/cast/twitch_sheet.png` (`python3 tests/cast/twitch_sheet.py [lineup faces poses perf]`): style lineup
front + 3/4, face close-ups, poses. Backward compatible: all 41 older styles x 13 poses build byte-identical items
(`tests/cast/twitch_digest.py`). Everything in API_SNEEZE / API_FREEZE / API_LEG still applies.

SIDE CONVENTION: 'l' / `eye_l_*` / `eyepatch: True` = the rig's LEFT = local -X, the same side as `arm_l`. Facing the
camera it is on SCREEN-LEFT. Keep using 'l' for "his left eye" in every shot; then it stays consistent.

## Styles (`toon.avatar_items(name, pose)`)
- `milo_tired`: the hero. Milo's blue tee + jeans, purple under-eye bags, default face `deadpan`.
- `biker`: scale 1.35, bald, big faceted beard, open leather vest over a grey tee, thick bare arms, jeans, boots.
- `cop_undercover`: beige open trench coat, white tee reading NOT A COP, fedora, fake blocky mustache.
  `cop_undercover_nohat` is the same look without the fedora.
- `banana_guy`: yellow tee, khaki shorts, glasses, curly hair.
- `shopper1` (ponytail, pink), `shopper2` (bald, blue tee, mustache), `shopper3` (grey bun, purple, glasses).
  `toon.SHOPPERS` lists them.
- Mobsters: `mob1` (fedora), `mob2` (sunglasses), `mob3` (big, bald, mustache), `mob4` (fedora + sunglasses).
  `toon.MOBSTERS` lists them, and `mobster` = `mob1`. All are black suit, white shirt, dark tie, default `deadpan`.
- `mayor`: navy suit, red sash with gold trim and rosette, red tie, comb-over.
- New style keys (usable on any style dict): `beard`, `shades`, `mustache_fake`, `combover`, `eye_bags` (all rgb or
  True), `brawn` (bare-arm thickness), `leather={'color','tee'}`, `trench={'color','tee','print':True}`,
  `sash={'color','trim'}`.

## Face / eye pose keys (all default off)
- `eye_l_squish` / `eye_r_squish` (0..1). Example: `{'eye_l_squish': toon.twitch_k(g, tw_cues)}`.
  - The lid comes down and flattens. At 1 it is a fat bowed bar with crow's-feet ticks.
  - The cheek bunches up and the brow clamps down.
  - Works with any face whose eyes are open.
- `eye_bags` (True or 0..1): purple crescents. Already on in `milo_tired`. Example: `{'eye_bags': 0.6}`.
- `eyepatch` (True / 'l' / 'r'): black napkin square, grey duct-tape strip, tape wrapping round the temple. The eye
  under the patch is hidden. Example: `{'eyepatch': True}`.
- `patch_jolt` (0..1): the patch jumps (up, squashes, tilts). The patch ALSO jumps automatically with the squish of
  the eye it covers, so in S05 / S06 keep driving `eye_l_squish` from `twitch_k` and the patch twitches.
  Example: `{'eyepatch': True, 'patch_jolt': 0.7}`.
- `blush` (True or 0..1): two bright pink squares. Values below 1 pop in with an overshoot, so drive it 0 to 1 over
  about 0.15 s for the snap-on. `blush_glow` (0..1) adds additive pink halos (S08). Example:
  `{'blush': k, 'blush_glow': 1}`.
- `mustache_fake` (True or rgb): blocky, slightly crooked stick-on mustache. Already on `cop_undercover`.
  Example: `{'mustache_fake': True}`.
- `mouth_open` (0..1): alias of `mouth`, for speech and the whisper flap. Example: `{'face': 'coy', 'mouth_open': 0.6}`.
- New faces (`face=`):
  - `flat`: neutral, snapped still (S06 b4).
  - `nervous`: / \ brows, wide eyes, small O; add `mouth_open` for the confession.
  - `scrunch`: > < hard squint with bunched cheeks and gritted teeth (S03 b1).
  - `coy`: half-lids, raised inner brows, small smile (biker).
  - `gulp`: > < eyes and a huge round open mouth (pelican); `mouth` 0..1 sets the size.
  - `grit`: clenched grimace (the missile cop).
- Existing faces that fit: `grin_wide` (biker S08), `shocked` (mayor), `deadpan`, `angry`, `panicked`, `eyes_shut`.
- `lod`: True: the low-detail crowd body (see below).

## Twitch helpers
- `toon.twitch_k(g, cue_times, shut=2/30, open=2/30, hold=1/30)` returns the squish 0..1 at time g.
  - It is FULLY shut for `hold` s centred on each cue, ramps shut over `shut` s and pops open over `open` s.
  - Example: `sq = toon.twitch_k(g, [timing.CUE['tw_03'], timing.CUE['tw_04']])`.
- `toon.twitch_jolt(g, cue_times, amp=5)` returns degrees for the head jolt on each click. Example:
  `pose['head_pitch'] += toon.twitch_jolt(g, cues)`.
- `toon.eye_world(style, pose, side='l', out=0.0)` returns the world xyz of the eye centre on the face (for tears or
  sparks). Example: `toon.eye_world('milo_tired', p, 'l')`.
- `toon.eye_frame(style, pose, side)` returns a rigid 4x4 at the eye. +Z is out of the face, +Y is head-up and +X
  points to the OUTSIDE of the face (away from the nose) on both sides.
- `toon.blinker_point(style, pose, side='l', gap=0.42, up=0.05, out=0.12)` returns where the orange arrow goes,
  beside the eye past the temple. The arrow points along `eye_frame(...)[:3,0]`. It scales with the character and
  follows head pitch, yaw and jolt. Example: `M = toon.eye_frame(st, p, 'l'); M[:3,3] = toon.blinker_point(st, p, 'l')`.
- `toon.hand_world(style, pose, side)` returns the world xyz of the mitt (grip) centre. Example:
  `toon.hand_world('mob2', p, 'r')`. For 4x4s use `hand_matrix` or `hand_upright`.
- `toon.grip_frame(style, pose)` returns a 4x4 at the two-hand grip, with +Y along the club shaft (stare_lean club).
- `toon.bottle_frame(style, pose, k)` returns a 4x4 of the water bottle for `chug`. The origin is the centre, +Y
  points to the cap, and the cap sits at local y = `BOTTLE_L/2` (0.45) in the mouth.

## Poses (each returns a pose dict; put face, eyepatch etc. in the input)
- `stiff_walk(pose, t, speed=1, basket=True)`: robot "act normal" walk. The left fist holds the basket handle at the
  hip. Example: `toon.stiff_walk({'pos': p0}, t)`; put the basket at `hand_world(st, q, 'l')`.
- `sprint(pose, t, speed=2.4)`: panic sprint with leaning, pumping arms and big strides. Example:
  `toon.sprint({'face': 'panicked'}, t)`.
- `slap_patch(pose, k, style, side='l')`: palm slapped over the eye. Switch `eyepatch` on when k reaches 1.
  Example: `toon.slap_patch({'face': 'scrunch'}, k, 'milo_tired')`.
- `boss_sit(pose, seat_y=1.45, table_y=None, style)`: upright at the table head with fists folded on the table top
  (the default table_y is seat_y + 1). Example: `toon.boss_sit({'eyepatch': True}, 1.45, 2.45)`.
- `lean_in(pose, k=1, t=0)`: mobster leaning in to ask, open-hand gesture. Example:
  `toon.lean_in({'mouth_open': flap}, 1, t)`.
- `missile(pose, center=None, k=1)`: horizontal face-down Superman, arms forward, head up, face `grit`. It flies along
  +Z of its yaw. Example: `toon.missile({'yaw': 90}, center=(x, 2.4, z))`.
- `flung(pose, t, center=None, spin=1)`: tumbling end over end, limbs splayed, screaming. You move `center` along the
  arc. Example: `toon.flung({}, t, center=c)`.
- `flail_throw(pose, t, rate=1.4, phase=0)` (alias `riot`): overhead throw cycle plus a flailing arm. Use `phase` per
  rioter. The older `toon.flail` is unchanged. Example: `toon.flail_throw({'pos': p}, t, phase=i * 0.37)`.
- `chug(pose, k, style, side='r')`: head tipped back, bottle cap in the mouth. Draw the bottle at
  `bottle_frame(st, q, k)`. Example: `toon.chug({'face': 'eyes_shut', 'eyepatch': True}, k)`.
- `pelican(pose, k, style, side='r')`: head 65 deg back, `gulp` mouth, hand above the face. Place the banana from
  `hand_world(.., 'r')` down to `mouth_point(st, q, out=0.1)`. Example: `toon.pelican({'eyepatch': True}, k)`.
- `hold_roses(pose, style='biker')`: both fists together at mid-chest. The bouquet base goes at the midpoint of the
  two `hand_world` points. Example: `toon.hold_roses({'blush': 1, 'face': 'grin_wide'})`.
- `whisper(pose, k, style='biker', side='r')`: side and forward lean, hand cupped by the mouth. Example:
  `toon.whisper({'face': 'coy', 'blush': 1, 'mouth_open': m}, 1)`.
- `nod(pose, t=None, k=None, amp=14)`: `k` 0..1 gives one grave nod; `t` gives continuous nodding. Example:
  `toon.nod({'face': 'angry'}, k=u)`.
- `stare_lean(pose, prop='suitcase'|'club', style, t=0)`: goon leaning forward and staring.
  - With `prop='suitcase'`, the handle is at `hand_world('r')`.
  - With `prop='club'`, use `grip_frame`.
  - Example: `toon.stare_lean({'pos': p, 'lod': True}, 'club', 'mob3', t)`.

## Crowd and the SUV arm
- `toon.crowd_items(style, pose)`: the low-detail body, about 24 items instead of about 40. It has the same pose keys
  and landmarks; the face is bars only, and the suit V, tie, hats and shades are kept. `avatar_items(st, dict(p,
  lod=True))` does the same. Example: `items += toon.crowd_items(toon.MOBSTERS[i % 4], q)`.
- Perf at 1080x1920, measured with the `perf` arg: 40 `stare_lean` mobsters take 0.20 s build+render with LOD
  (960 items) and 0.26 s at full detail (1630 items). An empty frame alone costs 0.09 s.
- `toon.suit_arm(m, fwd=0, side=0, elbow=0, grip=0, scale=1)`: a lone suited arm with a white cuff and a mitt
  (`grip` above 0.5 makes a fist). `m` is a 4x4 at the shoulder end, and the arm hangs along local -Y. Example:
  `toon.suit_arm(door_M @ rot_z(90), elbow=20, grip=1)`.
- `toon.suit_arm_hand(m, fwd, side, elbow, scale)` returns the mitt 4x4, for attaching Milo's collar or wrist.

## Caveats
- The NOT A COP text reads in mediums (chest of about 60 px or more). In wides it is a white square.
- Blush, eyepatch and mustache are flat pieces on the face facet. They read from the front to about 45 deg; past
  that, the edge of the patch shows.
- `chug`, `pelican`, `hold_roses`, `whisper`, `boss_sit` and `slap_patch` use the IK `reach`, at about 20 ms per arm.
- Props in the sheet (basket, bottle, banana, roses, suitcase, club) are placeholders. The real ones belong to the
  props agent.
