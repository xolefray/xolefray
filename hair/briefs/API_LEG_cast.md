# API_LEG_cast: characters for the leg film (toon.py)

Sheets (script `python3 tests/cast/leg_sheet.py [lineup|states|poses]`):
- `tests/cast/leg_lineup.png`: new styles, front / 3/4 / back.
- `tests/cast/leg_states.png`: right-leg states, fold, every kneecap expression, tie, glasses, new faces.
- `tests/cast/leg_poses.png`: drag walk, sprint, lunge (low/up), toe slide, podium, toilet scroll, faceplant,
  stand wobble, tip mug, reach down, cuffed, face-down cry, slide phone.

Backward compatible: every old style x 13 poses builds byte-identical items (digest check). Everything in
API_SNEEZE / API_FREEZE still applies.

## Styles
- `milo_boxers`: THE hero look S01-S08. Blue tee, white boxers with red hearts + red waistband/hems, bare legs,
  bare feet with toes, visible kneecaps.
- `milo_robe`: the same plus a sad dusty-blue bathrobe (shawl collar, belt, tails). Default face `defeated`.
- `barista` (green apron + name tag, bun), `judge` (black robe, white curly hair, glasses, default `angry`),
  `bailiff` (tan uniform, brown police hat, badge), `street1` (green hoodie, cap), `street2` (navy skirt suit),
  `street3` (tan trench coat, fedora, glasses). `toon.STREET = ['street1','street2','street3']`.
- Style keys: `boxers={'color','print','band','pattern':'hearts'}` (it implies bare feet), `apron={'color','strap'}`,
  `robe={'color','belt','tee'}`.

## The right leg (pose keys; all default off)
- `leg_r_state`: `'normal'|'asleep'|'awake'`. The shorthand `'leg_r': 'asleep'` also works, but then the leg
  angle is 0. The same keys exist for the left leg (`leg_l_state`). States only recolour BARE legs (boxer styles).
  - `asleep` is dull blue-grey skin.
  - `awake` is neon white-blue with emit, plus three additive halo sprites behind the leg.
- `leg_r_k` (0..1): blend toward the state. Use it for the "drains to grey" fade and the snap to neon.
- `leg_vibe` (0..1) + `leg_t` (seconds): violent deterministic vibration of the right leg.
- `leg_rays` (0..1): light rays bursting from the awake knee (S03 b3).
- `leg_r_fold` (0..1): noodle buckle. The thigh kinks out and the shin snaps back in. The leg gets shorter, so for
  a standing figure add `'ground': True` (or lower `pos`).
- `ankle_r` / `ankle_l` (deg): + points the toes down (tiptoe), - flexes them up.
- Kneecap face:
  - `knee_r_brows` / `knee_l_brows`: `'angry'` (\ /, also `True`), `'polite'`, `'smug'`, `'curious'`,
    `'sad'` (/ \), `'scheming'`, `'shocked'`, `'neutral'`. Aliases: glare, stern, happy, worried, evil, surprised.
    Thick ink bars float 0.235 in front of the kneecap. They read from front to about 45 deg; edge-on in pure
    profile they vanish.
  - `knee_brow_pop` (0..1): back-ease pop-in. Drive it linearly over about 0.2 s.
  - `knee_r_turn` (deg): swivels the knee face about the leg axis ("brows turn toward the glow / glare at him").
- Accessories:
  - `knee_r_tie`: `True` (red) or an RGB tuple. A tiny tie hangs below the kneecap, with white collar points.
  - `knee_r_glasses`: `True` puts the glasses just ABOVE the brows, as the brief asked. `'low'` puts them under the
    brows, over the kneecap, which reads more like "wearing glasses". Check both on leg_states.png.
- Landmarks:
  - `knee_point(style, pose, side, out=0)`: the brow centre.
  - `knee_matrix(style, pose, side)`: +Z points out of the kneecap.
  - `toe_point(style, pose, side)`: the toe tip at sole height.
  - `foot_matrix(...)`: as before.
  - `hip_point(style, pose, side)`.

## RAGDOLL DRAG: hip-rooted mode
`'leg_root': True` makes the RIGHT HIP the root:
- `pos` = the ground point under the right hip. A straight leg puts its sole on `pos`.
- `yaw`, `pitch` and `roll` orient the LEG, and `lift` moves the hip up or down.
- The rest of Milo hangs off that hip, facing backward. It is controlled by three keys:
  - `drag_tilt`: 90 = horizontal behind, face-down; more than 90 puts the head lower; about 170 hangs it down.
  - `drag_roll`: 180 turns it face-up.
  - `drag_yaw`.
- All other keys (arms, `leg_l`, `bend`, head, face) pose the dragged body as usual. Every landmark follows,
  including `head_center`, `hand_matrix` and `mouth_point`.

Helpers. Each returns a pose; put `leg_r_state`, `knee_r_brows`, `face` etc. in the input dict.
- `leg_walk(pose, t, speed=1, stride=1.5, crouch=0.5)`: crouched high-knee march with a planted stance. The body scrapes behind,
  with arms trailing past the head. The foot is IK-planted on `pos.y`.
  - Advance `pos` along the facing by `leg_walk_dist(t, speed, stride)` so the foot does not slide.
  - S03 exit / S07 hallway: `speed` 1.2.
- `leg_sprint(pose, t, speed=2.6, stride=2.1)`: huge leaps, and the body flaps horizontally like a flag. Same
  advance rule.
- `leg_lunge(pose, t, rate=1.5, depth=1)`: snap down, hold, drive up; the upper half flops to the floor each rep.
  Keep `pos` fixed.
- `leg_toe_slide(pose, k, counter_y=2.75, reach=1, hip_y=1.7)`: the hip is propped low and the body slumped on the
  floor. The knee goes up and the foot lies flat on the counter top, sliding forward 0.8*k.
  - The counter front edge should be about 0.6 in front of `pos`.
  - Put the card at `toe_point(...)` plus a little forward.
- `leg_podium(pose, point=0)`: the leg stands tall, with the body in a heap behind. `point` raises the leg forward
  with pointed toes.
- `leg_drag(pose, t, tilt, flop, face_side)` is the base the others use.
  - `face_side` +1/-1 chooses which cheek faces sideways. +1 shows the face to the leg's right (+X at yaw 0).
- `drag_floor(pose, style)` clamps `drag_tilt` so the body never sinks below the floor (its minimum is
  `drag_min` = 78). It is already applied by walk, sprint, lunge, toe slide and podium.
- Ragdoll limbs are set against GRAVITY from the final `drag_tilt` (pose key `drag_limp`, a dict set by the helpers:
  `leg` deg the left thigh trails off vertical, `leg_side`, `knee`, `arm_droop`, `arm_side`, `elbow`). Arms trail back
  past the head; the left leg trails splayed, knee bent, toes down, lifted until its foot clears the floor -- it never
  bears weight. Override by editing `q['drag_limp']` and calling `drag_floor(q, style)` again; pop it for manual limbs.
- `leg_ik(pose, side, sole_xyz, style, flat=True)`: 2-bone leg IK with a flat foot. It works in both modes.

## Milo poses
All of these work with `milo_boxers` and `milo_robe`; pass `style=` where it is a parameter.
- `sit_toilet_scroll(pose, t, seat_y=1.3)`: slumped, knees apart, phone at the face. Draw the phone with
  `phone_items(style, pose, 'r', t=t)`, which includes a flicking thumb, a glowing screen and a glow sprite.
  `phone_frame(...)` gives the 4x4 if you use props' own phone.
- `stand_wobble(pose, t)`: arms out, wobbling, face `panicked`. Pair it with `leg_r_fold` and `'ground': True`.
- `faceplant_tub(pose, k, t)`: pivots about the HEAD TOP, which lands at `pos`. k=1 is nearly upside-down with the
  legs in a kicking V.
- `tip_mug(pose, k, style)`: arm over the right knee; draw the mug at `mug_frame(style, pose, k)`. The origin is the
  mug centre (assumed 0.5 tall, r 0.24), and it tips 125 deg at k=1. Use it seated (`sit(...)` on the tub edge).
- `reach_down(pose, k, style)`: hand toward the kneecap. In `leg_root` mode the body also swings up and turns to face
  the knee (S06 b1). The bottle goes at `hand_matrix`.
- `cuffed(pose, style, behind=False)`: wrists together; the cuffs go at the wrists from `hand_matrix`.
- `face_down_cry(pose, t, face_side)`: prone on the floor, with the head turned so the face reads from the side.
  The face is `cry`. Tears spawn at `eye_points(style, pose)`.
- `slide_phone(pose, k)`: prone, head up, right arm slides out along the floor. Use the `scheming` face with
  `phone_items(m=...)`.

## Faces (new)
- `panicked` (/ \ wide eyes, O mouth)
- `scheming` (\ / narrowed eyes, smirk)
- `defeated` (droopy half-lids, frown)
- `cry` (> < eyes, / \ brows, open mouth)
- Existing faces: `deadpan`, `angry`, `worried`, `sad`.

## Caveats
- Drag poses read best from a side or 3/4 camera on the leg's right (+X) with `face_side` 1. From straight behind, the
  body hides the leg. From straight in front, the leg hides the face.
- The kneecap brows vanish in pure profile; turn the camera about 20 deg or more off the side, or use `knee_r_turn`.
- The hip-rooted body pivots rigidly at the hip. Its pelvis is twisted 180 deg relative to the leg, which the boxers
  hide.
- In `leg_root` mode, `ground` / `pivot` / `squash` are not meant for use. Use `drag_floor` instead.
- `leg_toe_slide` and `leg_podium` are cartoon cheats: the hip is held up by nothing, or by the body.
- Performance:
  - An awake dragged Milo with tie and glasses is about 130 items. It builds in 0.02 s and renders in 0.13 s at
    1080x1920.
  - `drag_floor` costs about 12 extra part evaluations (about 5 ms).
