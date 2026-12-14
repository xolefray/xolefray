# API_TWITCH_cast: characters for the twitch film (toon.py)

Sheet: `tests/cast/twitch_sheet.png` (`python3 tests/cast/twitch_sheet.py [lineup faces poses perf]`): style lineup
front + 3/4, face close-ups, poses. Backward compatible: all 41 older styles x 13 poses build byte-identical items
(`tests/cast/twitch_digest.py`). Everything in API_SNEEZE / API_FREEZE / API_LEG still applies.

SIDE CONVENTION: 'l' / `eye_l_*` / `eyepatch: True` = the rig's LEFT = local -X, the same side as `arm_l`. Facing the
camera it is on SCREEN-LEFT. Keep using 'l' for "his left eye" in every shot; then it stays consistent.

## Styles (`toon.avatar_items(name, pose)`)
- `milo_tired`: the hero. Milo's blue tee + jeans, purple under-eye bags, default face `deadpan`.
- `biker`: scale 1.35, bald, big faceted beard, open leather vest over a grey tee, thick bare arms, jeans, boots.
- `cop_undercover`: open beige trench, white tee reading NOT A COP, fedora, fake mustache (`cop_undercover_nohat`).
- `banana_guy`: yellow tee, khaki shorts, glasses, curly hair.
- `shopper1` (ponytail, pink), `shopper2` (bald, mustache), `shopper3` (grey bun, glasses); `toon.SHOPPERS`.
- `mob1` (fedora), `mob2` (shades), `mob3` (big, bald, mustache), `mob4` (fedora + shades); `toon.MOBSTERS`;
  `mobster` = `mob1`. Black suit, white shirt, dark tie, default `deadpan`.
- `mayor`: navy suit, red sash with gold trim and rosette, red tie, comb-over.
- New style keys (usable on any style dict): `beard`, `shades`, `mustache_fake`, `combover`, `eye_bags` (all rgb or
  True), `brawn` (bare-arm thickness), `leather={'color','tee'}`, `trench={'color','tee','print':True}`,
  `sash={'color','trim'}`.

## Face / eye pose keys (all default off)
- `eye_l_squish` / `eye_r_squish` (0..1): lid comes down and flattens (1 = fat bowed bar + crow's feet), cheek
  bunches, brow clamps. Any open-eyed face. Example: `{'eye_l_squish': toon.twitch_k(g, tw_cues)}`.
- `eye_bags` (True or 0..1): purple crescents (on in `milo_tired`). Example: `{'eye_bags': 0.6}`.
- `eyepatch` (True / 'l' / 'r'): black napkin square, grey duct-tape strip, tape wrapping round the temple. The eye
  under the patch is hidden. Example: `{'eyepatch': True}`.
- `patch_jolt` (0..1): the patch jumps (up, squashes, tilts). The patch ALSO jumps automatically with the squish of
  the eye it covers, so in S05 / S06 keep driving `eye_l_squish` from `twitch_k` and the patch twitches.
  Example: `{'eyepatch': True, 'patch_jolt': 0.7}`.
- `blush` (True or 0..1): two bright pink squares. Values below 1 pop in with an overshoot, so drive it 0 to 1 over
  about 0.15 s for the snap-on. `blush_glow` (0..1) adds additive pink halos (S08). Example:
  `{'blush': k, 'blush_glow': 1}`.
- `mustache_fake` (True/rgb): crooked stick-on block (on `cop_undercover`). Example: `{'mustache_fake': True}`.
- `mouth_open` (0..1): alias of `mouth`, for speech and the whisper flap. Example: `{'face': 'coy', 'mouth_open': 0.6}`.
- New faces: `flat` (snapped neutral, S06 b4), `nervous` (/ \ + small O; add `mouth_open`), `scrunch` (> < squint,
  bunched cheeks, gritted teeth, S03 b1), `coy` (half-lids, small smile), `gulp` (> < + huge round mouth; `mouth`
  sets size), `grit` (clenched grimace, missile cop). Example: `{'face': 'nervous', 'mouth_open': 0.5}`.
- Existing faces that fit: `grin_wide` (biker S08), `shocked` (mayor), `deadpan`, `angry`, `panicked`, `eyes_shut`.

## Twitch helpers
- `toon.twitch_k(g, cue_times, shut=2/30, open=2/30, hold=1/30)`: squish 0..1, FULLY shut for `hold` s on each cue.
  Example: `sq = toon.twitch_k(g, [timing.CUE['tw_03'], timing.CUE['tw_04']])`.
- `toon.twitch_jolt(g, cue_times, amp=5)`: head jolt degrees. Example: `p['head_pitch'] += toon.twitch_jolt(g, cues)`.
- `toon.eye_world(style, pose, side='l', out=0.0)` returns the world xyz of the eye centre on the face (for tears or
  sparks). Example: `toon.eye_world('milo_tired', p, 'l')`.
- `toon.eye_frame(style, pose, side)`: rigid 4x4 at the eye (+Z out of face, +Y head up, +X head +X).
  `toon.eye_out(style, pose, side)`: unit vector away from the nose (the arrow direction).
- `toon.blinker_point(style, pose, side='l', gap=0.42, up=0.05, out=0.12)`: where the orange arrow goes, past the
  temple; follows scale/head pitch/yaw/jolt. Example: `c = toon.blinker_point(st, p, 'l'); d = toon.eye_out(st, p, 'l')`.
- `toon.hand_world(style, pose, side)`: world xyz of the mitt (grip) centre (4x4: `hand_matrix`/`hand_upright`).
- `toon.grip_frame(style, pose)`: 4x4 at the two-hand grip, +Y along the club shaft.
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
- `nod(pose, t=None, k=None, amp=14)`: k 0..1 = one grave nod, t = continuous. Example: `toon.nod({}, k=u)`.
- `stare_lean(pose, prop='suitcase'|'club', style, t=0)`: goon leaning forward staring; suitcase handle at
  `hand_world('r')`, club at `grip_frame`. Example: `toon.stare_lean({'pos': p, 'lod': True}, 'club', 'mob3', t)`.

- `toon.crowd_items(style, pose)`: the low-detail body, about 24 items instead of about 40. It has the same pose keys
  and landmarks; the face is bars only, and the suit V, tie, hats and shades are kept. `avatar_items(st, dict(p,
  lod=True))` does the same. Example: `items += toon.crowd_items(toon.MOBSTERS[i % 4], q)`.
- Perf 1080x1920 (`perf` arg): 40 `stare_lean` mobsters = 0.20 s build+render with LOD (960 items), 0.26 s full
  (1630 items); an empty frame alone is 0.09 s.
- `toon.suit_arm(m, fwd=0, side=0, elbow=0, grip=0, scale=1)`: a lone suited arm with a white cuff and a mitt
  (`grip` above 0.5 makes a fist). `m` is a 4x4 at the shoulder end, and the arm hangs along local -Y. Example:
  `toon.suit_arm(door_M @ rot_z(90), elbow=20, grip=1)`.
- `toon.suit_arm_hand(m, fwd, side, elbow, scale)`: the mitt 4x4 (attach Milo's collar/wrist).

## Caveats
- NOT A COP reads in mediums (chest >= ~60 px); in wides it is a white square. Blush/patch/mustache are flat
  pieces on the face: they read front to ~45 deg.
- `chug`, `pelican`, `hold_roses`, `whisper`, `boss_sit` and `slap_patch` use the IK `reach`, at about 20 ms per arm.
- Sheet props (basket, bottle, banana, roses, suitcase, club) are placeholders for the props agent's.
