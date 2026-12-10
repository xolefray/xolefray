# API_TWITCH_props: props and FX (props_tw.py)

Sheet: `tests/props/twitch_props.png`. Script: `python3 tests/props/twitch_props_sheet.py [name-substring ...]`
(with substrings it writes `twitch_scratch.png`). Every tile renders in under 0.2 s at 540x960.
`import props_tw as TW`. Every function returns a list of engine items and is a pure function of its args
(t = seconds since the event, k = progress 0..1, seeded RNG). `m=` (a 4x4) overrides `pos`/`rot`, and `scale` multiplies.
The module never calls toon landmarks: pass in hand frames, mouth points or world points yourself (e.g. `T.hand_upright`, `T.mouth_point`).
No brand names: the only words are generic ones (MILK, CRUNCH, O-RINGS, FLAKES, POPS). Person ~5.3 tall.

## Props
| function | notes |
|---|---|
| `energy_can(pos, rot, scale, m, state='closed'/'open'/'crushed', crush=1)` | Neon-green can, 0.72 tall. Origin = centre, axis +Y. Black/yellow bolt on 3 sides. |
| `energy_cans_group(pos, n=4, radius=.9, scale, seed, crushed=(i,), open_=(i,), floor=None)` | Cans standing around pos. Crushed ones lie on the floor. S01 b1: `crushed=(2,)`; the hand-held crushed can is `energy_can(m=hand, state='crushed')`. |
| `milk_carton(pos, rot, scale, m, squash=0)` | Gable-top carton, 0.95 tall. Origin = bottom. MILK label on +-Z and +X. |
| `banana(pos, rot, scale, m, peeled=False)` | 0.8 long along Y, origin = middle. |
| `banana_bunch(pos, rot, scale, m, n=5)` | Crown at origin. |
| `banana_swallow(mouth, k, fwd, scale=1)` | S06 b3 pelican gulp. `mouth = T.mouth_point`, `fwd = T.face_forward` (head pitched back, `head_pitch` about -45). k 0..1 slides it in and shrinks it. |
| `yogurt_cup(pos, rot, scale, m, color=0..5 or rgb, lid=True)` | 0.42 tall, origin = bottom. |
| `cereal_box(pos, rot, scale, m, kind=0..3)` | 0.78 x 1.1 x 0.3, origin = centre, art on +-Z. |
| `shopping_basket(pos, rot, scale, m, handles_up=1, contents=('cans','milk','banana','cereal','yogurt'))` | Red basket 1.2 wide, origin = bottom. Hand frame: put the handle top (local y ~0.83) in the fist. |
| `napkin_tape(pos, rot, scale, m, k=0)` | Black 0.36 square plus a grey tape strip, face +Z, origin = centre. k 0..1 bends the tape ends back so they wrap the head. Hand-held: `m = T.hand_upright(...) @ trans(...)`. On the face: frame at the left eye, +Z out. |
| `black_suv(pos, yaw, scale, k_skid=0, door_open=0, t=0, wheel_spin=None)` | 13 long x 5.6 wide x ~5.3 tall. Nose points +X; the sliding door is on the +Z flank. `k_skid` = body roll + jitter (uses t). `door_open` 1 = slid back, showing the dark cabin; animate 1->0 for the slam. |
| `suv_door_point(pos, yaw, scale, k_skid)` | World centre of the door gap. |
| `grab_arms(door, target, k, spread=.6)` | Two suited arms with white cuffs and skin mitts, going from the door point to target. |
| `yacht(pos, yaw, scale, t_explode=None, t=0, seed, boom=True)` | White motor yacht, ~20 long, bow +X, waterline at pos y. t = bob. With t_explode the cabins fly, the hull halves tip and sink, and there are water columns plus `explosion`. |
| `sea(pos, size=60, t, n=40, foam=(point, r))` | Blue slab with bobbing light wave facets and an optional foam ring. Use it as the floor for the yacht flash cut. |
| `briefcase(pos, rot, scale, m, open_k=0)` | 1.4 x 1.0 x 0.32. Closed = standing, handle on top (carry/slap). `open_k>0` = lying on its back with the lid open, showing 8 green cash stacks and sparkles. |
| `cash_stack(pos, rot, scale, m)` | One green brick. |
| `flagpole_flag(pos, t_swap=None, wave=t, scale, height=12, yaw, n=8, wink_t=None)` | 4.6 x 2.3 flag waving off +X. Red-white-red maple leaf. `t_swap` = s since the swap: the flag flips edge-on (0.3 s, with a sparkle ring) into the ONE BIG EYE flag. The eye winks 0.45-0.75 s after the swap and again every 1.6 s (`wink_t` 0/1 overrides this). Camera about 12 away at flag height. |
| `water_bottle(pos, rot, scale, m, level=1, squish=0)` | Blue ribbed bottle, 0.9 tall, cap +Y, drop label. S06 b2 chug: animate level 1->0 and squish 0->1. |
| `roses_bouquet(pos, rot, scale, m, n=7, t)` | 1.5 tall. Origin = grip at the narrow end of the green paper cone, opening +Y. Has a pink bow. Hand: `m = T.hand_upright(...)`. |
| `golf_club(pos, rot, scale, m)` | 3.0 long. Origin = grip top, shaft -Y, head at the bottom. |
| `big_suitcase(pos, rot, scale, m, color, handle_up=1)` | Oversized 1.6 x 2.3 x 0.8 (about chest-high on Milo), origin = bottom. |

## FX
| function | notes |
|---|---|
| `milk_burst(pos, t, size=1, seed, carton=True, yaw)` | The carton lands on the floor point at t=0: it squashes and tips, a white crown splash and central blob show (0.4 s), droplets fly (1 s), and a puddle spreads and stays. Draw the falling carton yourself (`milk_carton`) before t=0. |
| `yogurt_explosion(t, origin, dir, n=36, size, seed, floor=0, spread=1, wall=(pt, normal))` | Flash and puff, then cups blast along dir, spin, land and rest. Coloured globs and floor splats follow; `wall` adds splats with drips on the fridge back. About 190 items, 5 ms. |
| `flying_boxes(t, origin, dir, n=8, size, seed, floor, spread, spill=True)` | S04 riot: cereal boxes tumble (staggered over 0.5 s), land flat, and spill coloured bits. |
| `tire_smoke(points, t, size, seed, rate=6, drift, life=1, k=1)` | Faceted white puffs streaming from tyre points. t = shot time; k fades the emission. |
| `skid_marks(p0, p1, width=.7, k=1, gap=4)` | Two dark rubber stripes on the floor; k draws them along the path. |
| `explosion(pos, t, size=1, seed, smoke=True)` | BIG faceted fireball. Order: white flash, then a yellow->orange->red gem ball, 14 spike shards, a shock ring, debris, embers, and a smoke column. Life is 2.4 s, size 1 is ~4-7 units across, ~55 items, ~3 ms. Use it anywhere. |
| `blinker_arrow(pos, on=1, size=1, dir=+1, off_alpha=0)` | The ORANGE blinker arrow: a chunky black-outlined orange billboard plus a hot glow when on. Beside a face use size ~0.5 and put pos ~0.6 out from the eye. `dir=-1` points screen-left. At `on=0` nothing is drawn unless `off_alpha` is set. |
| `blinker_cue(pos, dt, size, dir, hold=.13, fade=.08)` | The arrow driven by dt = s since a `tw_NN` cue, with a pop scale on the attack. Call it with the nearest past tw cue. |
| `click_ring(pos, t, size, n=10, cam=cam_pos)` | Radial tick lines bursting out for 0.25 s on each twitch. Pass the camera position so the ring lies in the screen plane. |
| `blush_glow(pos, t, size, n=4, k=1)` | Tiny pink hearts and sparkles floating up from a cheek point, plus a pink glow. It loops. |
| `impact_star(pos, t, size, color, life=.35)` | Comic jagged star burst billboard (yellow with a black outline). |
| `door_splinters(pos, t, dir, size=1.2, seed, floor, n=26)` | S08 door kick: `props_leg.splinters` plus `impact_star`. |

## Caveats
- Glows/billboards are depth-tested; put an explosion BEHIND a subject to keep the subject readable. The flash of
  `explosion` (t < 0.1) blows out the frame; that is intended for the flash cuts.
- `black_suv` is pitch black: light it with a bright day look; the window glints + grey trim carry the shape.
- Flag slices are cropped PIL textures (cached); `n` must stay constant across a shot.
