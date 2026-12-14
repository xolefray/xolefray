# API_LEG_props: props and FX (props_leg.py)

Sheets: `tests/props/leg_props.png` (props, in-hand / on-knee) and `tests/props/leg_fx.png` (FX over time).
Script: `python3 tests/props/leg_props_sheet.py [props] [fx]` (540x960 tiles; falls back to
`tests/props/_toon_head/toon.py` = HEAD toon if the live toon.py is mid-edit).

`import props_leg as PL`. Every function returns a list of engine items and is a pure function of its args
(t in seconds, seeded RNG, no hash). `m=` (4x4) overrides `pos`/`rot`; `scale` multiplies. No logos or brand text.
Units: person ~5.3 tall, kneecap ~0.3 wide. Additive glows are depth-tested: put a burst BEHIND a subject to
keep the subject readable.

## Rig coordination (toon.py leg additions)
props_leg uses the rig's landmarks when present (and falls back otherwise):
`toon.knee_matrix`, `toon.KNEE_FACE_Z` (0.235), `toon.toe_point`, `toon.eye_points`, `toon.phone_frame`, `toon.mug_frame`.
Pair: `tip_mug` + `mug_pour`; `sit_toilet_scroll` + `smartphone_in_hand`; `reach_down` + `green_bottle_in_hand`;
`cuffed` + `handcuffs_on_wrists`; `face_down_cry` + `tears_from_eyes`; `slide_phone` + `smartphone(m=hand...)` or `phone_on_floor`;
`leg_toe_slide` + `card_at_toes`. The rig's own pose keys `knee_r_tie` / `knee_r_glasses` draw simpler versions;
`knee_tie` / `knee_glasses` here are the hero meshes in the same spot (e.g. the S05 profile photo close-up).

## Props
| function | notes |
|---|---|
| `smartphone(pos, rot, scale, m, screen=(90,170,255), content='feed', scroll=None, glow=1, night=0, text='8:59')` | 0.42 x 0.80 slab, screen on local +Z, long axis Y. content `feed` (generic cards) / `alarm` (red, bell + `text`) / `blank`. `scroll=t`: the feed flicks one card per 0.45 s with brightness flicker (`alarm` pulses). `night` adds a glow halo. |
| `smartphone_in_hand(style, pose, side='r', face=True, **kw)` | at `toon.phone_frame` (screen at the eyes). |
| `phone_on_floor(pos, yaw, **kw)` | screen up on the tiles (S09 bait: `night=1`, `scroll=t`). |
| `espresso_mug(pos, rot, scale, m, level=1, t=0, steam=1)` | big dark-brown "x4" mug, 0.72 tall, origin = centre, lip local +Z, handle -Z, x4 badges on +Z/+-X. Steam rises world-up. `mug_lip(M)`. |
| `espresso_mug_in_hand(style, pose, side, tilt=0, t, level, steam)` | at `toon.mug_frame(k = tilt/125)`, scale `HAND_MUG` 0.82. `hand_mug_lip(...)`. |
| `mug_pour(style, pose, side='r', target=None, t, tilt=125, k=1, level=.6)` | tipped mug + `coffee_pour` to target (default = kneecap face). |
| `business_card(pos, rot, scale, m)` | 0.9 x 0.52 flat (normal +Y), grey lines + orange square. `card_at_toes(style, pose, side, slide=0)`: near edge under the toe tip. |
| `green_bottle(pos, rot, scale, m, glow=1, level=.8)` | 0.95 tall neon-green glowing night medicine, ribbed dark cap, moon label. `green_bottle_in_hand(style, pose, side)`. |
| `gavel(pos, rot, scale, m)` | grip at origin, handle +Y, head (axis Z) at y 0.8. `gavel_in_hand(style, pose, side)`: handle out of the fist toward front/up. `sound_block(pos)`. |
| `handcuffs(pos, rot, scale, m, k=1, spread=.55)` | steel cuffs + chain; k 0 = jaws open, 1 = snapped. `handcuffs_on_wrists(style, pose, k)`. |
| `caution_tape(p0, p1, sag=.3, width=.28, t=None, posts=False, floor=0)` | red/white segments; `t` = flutter; `posts` = striped stanchions. |
| `wall_clock(pos, rot, scale, m, time='4:00', alarm=0, t=0, bells=False)` | radius ~1.1, face +Z, big 12/3/6/9 + black hands. `alarm` 0..1 with t = red pulse + shake + glow (`bells` = alarm-clock bells). |
| `tiny_tie(pos, rot, scale, m, color, collar=True)` | knot at origin, blade down -Y (0.34), front +Z. `knee_tie(style, pose, side, dy=-0.12)`. |
| `tiny_glasses(pos, rot, scale, m)` | rectangular black frames, origin = bridge, face +Z (0.36 wide). `knee_glasses(style, pose, side, dy=-0.035)`: just under the kneecap brows. |
| `knee_frame(style, pose, side)` | = `toon.knee_matrix` scaled: +Z out of the kneecap, +Y up the thigh, face plane z = `KNEE_FACE_Z`. |

## FX (t = seconds since the event unless noted)
| function | notes |
|---|---|
| `steam(pos, t, size, n=3)` | looping white faceted wisps. |
| `coffee_pour(start, end, t, k=1, width=.12)` | arcing stream with travelling glints + drips; `k` grows it from the lip. |
| `coffee_splash(pos, t, normal=(0,1,0), size, stain=True, steam_s=4)` | crown spikes and droplets for 0.9 s, a splat stain that stays, sizzle bubbles and sparkles, then steam until `steam_s`. On the knee: `pos = knee_point`, `normal = knee_frame[:3,2]`, size about 0.6. |
| `tear_cube(pos, t, seed, vel, floor, size=.14)` | one flat blue cube falls, bounces, scatters, rests, fades by 3.2 s. |
| `tear_stream(points, t, rate=7, dir, floor, size)` | `t` is the shot time. Cubes are emitted continuously from one point or a list of points. |
| `tears_from_eyes(style, pose, t, floor=0)` | runs `tear_stream` from `eye_points` along the face direction. |
| `zzz(pos, t, n=3, size=.5, period=2)` | outlined white Z billboards drift up and grow (looping). |
| `dust_puff(pos, t, size)` | tan faceted cloud plus pebbles, 1.2 s. Use it for the S04 curb bonk. |
| `splinters(pos, t, dir, n=22, size, floor=0)` | wood shards burst out, tumble, and stay lying on the floor. Comes with a dust puff and a flash. Use it for the S03 door with `dir` = the kick direction. |
| `glow_rays(pos, t, size, k=1, core=1)` | neon-white burst: a flash for 0.2 s, 14 spinning rays, a ring, orbiting sparkles, and a pulsing core. For the kneecap, put `pos` 0.5 behind the knee and use `core` 0.3 so the brows read. The rig's `leg_rays` is the subtle always-on version. |
| `speed_lines(pos, dir, t, n=14, length=3, radius=1.3)` | 3D additive streaks behind a subject that moves along `dir`. The 2D full-screen version is overlay `{'kind':'fx','name':'speed'}`. |
| `alarm_flash(pos, t, size)` | red pulsing glow plus expanding rings at 2.5 Hz (looping). |
| `gavel_impact(pos, t, size)` | white pop, a flat shock ring and wood chips, 0.6 s. Put `pos` on the sound block top. |

## Caveats
- Item counts: phone about 6, mug about 40 with steam, splash about 120, a 2 s `tear_stream` about 60, `glow_rays` about 30, `splinters` about 45. Every sheet tile renders in under 0.35 s at 540x960.
- Screen and clock textures are cached PIL images. The feed scroll offsets are quantized to 1/24 card, so the cache is bounded.
- `glow_rays` with `core=1` blows out whatever sits at `pos`. Keep the leg in front of it.
