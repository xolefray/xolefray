# API_SNEEZE_cast_props: characters (toon.py) and props/FX (props_sn.py)

Sheets: `tests/cast/sneeze_lineup.png` (front, 3/4, back), `sneeze_heads.png`, `sneeze_faces.png`,
`sneeze_poses.png` (script: `tests/cast/sneeze_sheet.py [lineup|faces|poses]`), and `tests/props/sneeze_props.png`
(script: `tests/props/sneeze_props_sheet.py [tape mouth jets blast pepper clamp pollen ice]`).
All toon.py changes are backward compatible: every old style and pose produces identical items (checked).
The one exception is p3: its bald-man hair fringe was rebuilt as a band hugging the skull, because the old flat box
read as a goggle strap from behind. The thumbs-up check sheet is `tests/cast/sneeze_thumbs.png`
(script: `tests/cast/sneeze_thumbs.py`).

## toon.py: new styles
- `milo_black`: Milo (same face and hair) in a black suit with a white shirt V, black tie, lapels and white cuffs.
- `mourner1`..`mourner6` (`toon.MOURNERS`), default face `sad`:
  1. old bald man with a moustache and a **fedora**
  2. woman in a black dress with a **pillbox hat and veil**
  3. dark-skinned man, grey tie
  4. old woman with a grey bun and pearls
  5. man with curly hair and glasses
  6. blonde woman with long hair and bare legs
- `tech`: white lab coat with tails, blue shirt and tie, headset with a boom mic, ID badge, glasses.
- `worker1`..`worker3` (`toon.WORKERS`): hi-vis yellow vest with reflective bands (front and back), gloves, boots.
  The hard hats are yellow, white and orange.
- New style keys you can mix into your own dict styles:
  - `suit={'shirt','tie','lapel'}`, `cuffs`
  - `skirt` + `legs` (the skirt follows the thighs, so it becomes a lap when seated)
  - `coat`, `vest={'color','stripe'}`, `headset`, `badge`, `necklace`
  - `hat=('fedora'|'veil'|'hardhat', col)`

## toon.py: new pose keys
- `head_scale` (1..4): uniform head growth about the neck base. The face, hair, hats and all landmark helpers
  scale with it.
- `head_tint` (0..1): the head skin blends toward bright red (`HEAD_RED`). The neck is unchanged.
- `frost` (0..1): the whole character is tinted icy pale blue. Face ink stays dark so expressions still read.
- `hand_l` / `hand_r`:
  - `None`: the normal mitt.
  - `'fist'`
  - `'thumb'`: a chunky thumbs-up fist, 1.22x the size of the mitt. Four curled-finger knuckle rolls sit on the
    end facing away from the elbow. A short thick thumb comes off the upper side corner, points body-up and angles
    slightly outward. It reads at about 40 px.
- `twist_l` / `twist_r` (degrees): upper-arm twist. The IK uses it; leave it at 0 otherwise.

## toon.py: new expressions
- `eyes_squeeze`: `> <` eyes with pinched brows and pressed lips.
- `grin_wide`: an unhinged rectangular toothy grin.
- `confident`: thick angled brow bars and a closed lopsided smirk.
- Aliases: `squeeze`, `unhinged`, `cocky`.

## toon.py: landmarks
All landmarks are world positions and follow body pose, head yaw/pitch and `head_scale`.
- `head_matrix(style, pose)`: the scaled head 4x4. Face front is at z≈0.3 local, mouth at y=`MOUTH_Y`, nose at y=`NOSE_Y`.
- `head_size(style, pose)`: world height of the head.
- `nose_point(style, pose, out=0)`, `mouth_point(style, pose, out=0)`. `out` pushes the point off the face in
  head-local units.
- `face_forward(style, pose)`: unit vector along the face's view direction.
- `ear_points(style, pose)`: `((pos_l, dir_l), (pos_r, dir_r))`, where each direction points outward.

## toon.py: pose helpers
- `reach(pose, side, target_xyz, style)`: 2-bone IK. It puts the mitt centre (the `hand_matrix` origin) on a world
  point and prefers the elbow low and near the side. It is exact when the point is reachable (about 1.87 from the
  shoulder at scale 1).
- `thumbs_up(pose, side='r', k=1, both=False)`: a stiff thumbs-up with the fist out front at chest height.
  `k` raises the arm from hanging.
- `pinch_nose(pose, style, side='r', k=1)`: a fist on the nose. Pass the same style you render.
- `lie_back` works face-up for the launchpad. The body extends toward -Z from `pos`.
  For a satellite on the forehead, use `head_matrix @ trans(0, 0.25, 0.3)`.

## props_sn.py
Every function returns a list of items and is deterministic in its arguments.

- `duct_tape(pos, rot, k, scale=1, m=None)`:
  - `k=0`: a roll.
  - `0 < k < 0.5`: the tail is pulled out.
  - `k >= 0.5`: a flat torn strip facing +Z.
- `tape_on_mouth(style, pose, k=1)`: the strip wraps round the face over the mouth. `k` animates the slap
  (it starts flat in front and lands at 1).
- `vise_clamp(pos, rot, open=0, valve_angle=0, scale=1, m=None)`: a red C-clamp.
  - The origin is the jaw centre. The jaws squeeze along X.
  - The frame and beam sit below the jaws.
  - The valve hand-wheel faces +Z and spins with `valve_angle`.
  - There is a T-handle screw on the right.
  - It is about 0.75 wide at scale 1.
- `clamp_on_nose(style, pose, open=0, valve_angle=0, size=1)`: the clamp gripping a squashed nose that takes
  the `head_tint` colour. It follows `head_scale`.
- `ear_jets(style, pose, t, power=1, length=None)`: twin streams of faceted white puffs blasting out of the
  ears, plus core cones. The length defaults to 3.4 x head size x power.
- `jet(origin, dir, t, power, length, size, ...)`: the generic puff stream.
- `nostril_blast(style, pose, t, power=1, length=8)`: a forward jet from the nose plus travelling rings.
- `shockwave_ring(center, normal, t, radius_max=12, life=0.8)`: a massive flat white faceted ring that expands
  in the plane normal to `normal`. `t` is time since release; there is a flash for the first 0.12 s.
  It is white, unlike the cyan ring in `fx_ss.shockwave`.
- `pepper_pile(pos, k=0, target=None, n=120, plate=True, scale=1)`: a heap of black faceted cubes on a white
  plate. Cubes stream into `target` (use `toon.nose_point`) top-first, swirling and shrinking, and are gone at `k=1`.
- `pollen_clouds(t, region=((x0,x1),(y0,y1),(z0,z1)), n=24, scale=1)`: yellow faceted puff clusters with specks.
  They drift +X and wrap inside the region. Put them just outside a window.
- `ice_cube(pos, size, crack=0, seed=0, yaw=0)`: an alpha-translucent pale-cyan block.
  - It has bright faceted edge bars, chunks, frost lumps, highlight streaks, and a crack that grows with `crack`.
  - The front pane is clearest (alpha 0.26), so the face reads.
  - Pair it with pose `'frost': 1`, and use `ice_cube_for(style, pose)` to get `(pos, size)`.
- `ice_sheet(center, size=(40,40))`: faceted icy ground.

## Recipes and caveats
- **Inflating head:** use `{'head_scale': 1→3, 'head_tint': 0→1, 'face': 'eyes_squeeze'}`, then add
  `+ tape_on_mouth(...) + ear_jets(...)`.
- **Pinch limit:** the pinch only reaches the nose up to about `head_scale` 2. Above that the arm is fully
  stretched and stops short. Release the pinch or cut away before 3x.
- **Phone-size faces:** keep faces 200 px or more tall for expression beats. At `head_scale` 3 the features
  scale with the head, so the face can be framed wider.
- **Satellite on the forehead:** with `lie_back`, the face looks +Y. Place the satellite in the `head_matrix`
  frame.
- **Ice-cube draw order:** the cube is alpha-sorted, and the character inside must be opaque (the default).
  Highlight streaks sit low-left and mid-right so they do not cover the face.
- **Ear jets:** pass `power=1.5..2` for the full blast. `t` scrolls the puffs, so animate it continuously.
- **Item counts:** a person is about 40-55 items, `ear_jets` about 90, `pollen_clouds(n=30)` about 450,
  `ice_cube` about 50, and `pepper_pile` about 120. Renders take under 0.1 s.
