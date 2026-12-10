# API_CHOKE_props: props and FX (props_ch.py)

Sheet: `tests/props/choke_props.png`. Script: `python3 tests/props/choke_props_sheet.py [name-substring ...]` (with substrings it
writes `choke_scratch.png`). Every tile takes under 0.2 s at 540x960 and has 5-165 items. Use `import props_ch as C`. Each function
returns a list of engine items and is a pure function of its args: t = seconds since the event, k = progress 0..1, RNG is seeded.
`m=` (4x4) overrides `pos`/`rot`, and `scale` multiplies. Props never call toon landmarks: you pass hand frames and world points
in (`T.hand_upright`, `T.eye_points`, `T.head_center`). The only words used are generic: CRIME SCENE, BUTTER, NEW IDENTITY,
CLASSIFIED, APPROVED, FOOD, AIR. Reused from other kits: props_tw `energy_can` (inside can_straw) and `impact_star`;
props_leg `tear_cube`; fx_ss `puff`.

## Restaurant (S01-S04)
| function | notes |
|---|---|
| `restaurant_table(pos, yaw, size=(3,2.2), h=TABLE_H)` | White-cloth table. pos = floor centre. The top is at `TABLE_H` = 2.45. |
| `table_setting(top, yaw, t, places=(1,-1), wine=(.6,.6), food=None/'pasta'/'steak', spread=.75)` | Two places face each other across local Z: plate, fork, knife, wine glass. Two flickering candles sit in the middle. top = tabletop centre. |
| `candle(pos, t, scale, lit, seed, glow, h=.7)` + `candle_flicker(t, seed)` | Brass holder, wax candle, swaying faceted flame and a warm additive glow. `candle_flicker` returns a level of about 0.8-1.1 that you can feed to a light. |
| `wine_glass(pos, rot, scale, m, wine=.6)` | Glass 0.8 tall, origin at the foot. Hand: `m = T.hand_upright(...)`. |
| `plate(pos, rot, scale, m, r=.42, food)` | |
| `breadstick_basket(pos, rot, scale, m, n=8)` | Wicker basket 0.5 tall with a red napkin and yellow faceted sticks fanned up to about 1.3. S04 pointing target. |
| `cake(pos, rot, scale, m, kind=0..2, squash=0)` | Layer cake 0.5 tall. |
| `dessert_cart(pos, yaw, scale, tip=0, loaded=True)` | Chrome cart 2.2 x 1.2 with shelves at y 1 and 2 and the push handle at -X. It carries 3 cakes, a plate stack and glasses. |
| `dessert_crash(t, origin, dir=(0,0,1), floor, size, seed)` | S03 b2, ON fx_s03_crash. The cart tips along dir in 0.35 s. Cakes fly and land as squashed splats, plates break into shards, glasses shatter into sparkles, and cream globs splat on the floor and stay there. Also adds a puff and an impact star. With t<0 it returns the intact cart, so you can call it for the whole shot. About 120 items. |

## Federal case (S04 b3-S05)
| function | notes |
|---|---|
| `crime_scene_tape(p0, p1, t_snap, width=.42, sag=.6)` | Yellow tape with black CRIME SCENE text, readable from both sides. From t_snap 0 it shoots p0 to p1 in 0.08 s, twangs taut over about 0.4 s, then flutters. Use two crossing tapes per window, the second with `t_snap-0.1`. |
| `police_lights(t, hz=2)` | Returns `{'red','blue'` (each 0.45/1 strobe, or 0.12 when off)`,'color','level','phase'}`: red double-flash, then blue. |
| `police_look(look, t, k=1)` | Returns a copy of a `world.look` dict with the ambient/key light and grade swinging red to blue and bloom raised. Ramp k on the smash cut. |
| `police_flood(points, t, size=6, k=1)` | Big additive red/blue glows at window points. Neighbouring points alternate colour. |
| `light_bar(pos, yaw, t, scale)` | Red and blue domes on a black bar, 2.0 long, synced to police_lights. |
| `giant_butter(pos, rot, scale, m, peel=.45)` | Stick 2.6 (local X) x 0.75 with a white/blue BUTTER wrapper on the +X end. The chef hugs it. |
| `stretcher(pos, yaw, scale, k_roll, t, rattle=1)` | Long axis X, raised backrest + pillow at +X, mattress top at `STRETCHER_TOP` (2.2), X legs, 4 wheels. k_roll = distance rolled (spins the wheels); t adds rattle. |
| `can_straw(pos, rot, scale, m, bend=1)` + `straw_tip(M)` | Generic green can: the energy_can mesh with no bolt, plus a white band and a leaf. Its striped bendy straw bends toward local -Z, so aim -Z at the mouth. |

## Interrogation (S06)
| function | notes |
|---|---|
| `new_identity_folder(pos, rot, scale, m, slap=1, open_=0)` | Thick red folder 1.6 x 0.28 x 1.15 lying flat with NEW IDENTITY + CLASSIFIED labels, read from +Z. slap 0 = held 1.4 up and tilted; 1 = slammed (ease-in fall plus a squash on the last 10%). |
| `slap_impact(pos, t, size)` | Impact star, white ring and two flying paper slips over 0.6 s. Use it for the folder (fx_s06_thud) and the stamp. |
| `paper_sheet(pos, rot, scale, m, sign=0)`, `scribble(..., k)` | Flat sheet 0.85 x 1.1 with text lines. `sign` draws the zigzag signature. |
| `giant_pen(pos, rot, scale, m)` + `pen_tip(M)` | 1.8 long, origin = nib, body +Y. Hand: `m = hand_frame @ trans(0,-0.5,0)`. Wiggle it with `vibrate_offset`. |
| `rubber_stamp(pos, rot, scale, m)`, `stamp_mark(pos, rot, scale, m, t)` | Stamp 0.95 tall, origin = rubber face. The mark is a red APPROVED (0.7 x 0.3) that pops in at t=0. |

## Basement (S07-S08)
| function | notes |
|---|---|
| `water_glass(pos, rot, scale, m, level=.75, t=None)` | Clear tumbler 0.6 tall. t = seconds since it was set down; the surface wobbles for 0.6 s (fx_s07_clink). |
| `cardboard_box(pos, rot, scale, m, size=(1.9,1.5,1.4))` | Taped box with up-arrows on +Z. The top is at size[1]. |
| `pistol(hand_frame)` (or `pos/rot/m`) + `muzzle_point(M)` | Origin = grip in the fist, barrel along local +Z. For two-handed aiming call `pistol(T.hand_upright(st, pose, side))` once per hand. |

## Choke FX (S01 b2, S02, S08)
| function | notes |
|---|---|
| `tears_spray(t, eye_pts, rate=18, speed=5.5, up=2.2, floor, size=.15, fwd=None)` | Blue tear cubes blast sideways from each eye like a sprinkler. Direction = away from the other eye, and the jet sweeps up and down at 6 Hz. t = shot time. Pass `T.eye_points(...)` and set `floor` to the floor height. |
| `purple_steam(crown, t, size, k)` | Looping faceted purple puffs rising off the head. |
| `anger_vein(pos, t, size=.45)` | Red cross-popping vein billboard that throbs. Place it at the temple. |
| `strain_marks(head_c, t, size=head_r, cam=cam_pos, gap=110)` | Pulsing ink-outlined white ticks around the head. `gap` leaves the chin clear. |
| `vibrate_lines(pos, t, height, width, cam=cam_pos, size)` + `vibrate_offset(t, amp=.06)` | Ink tick strokes on both sides of the torso, plus a jitter to add to the body root. |

## WRONG PIPE cutaway (S01 b2, 0.8-1.2 s), pure functions of t = s since the cutaway starts
- `cutaway_scene(t, bg=(40,36,80))`: COMPLETE frame dict (navy ray backdrop, badge ~940 px wide centred near y 640/1920). Return it as the frame.
- `choke_cutaway(t, pos, size=3.6)`: one camera-facing billboard inside a 3D shot (pops in 0.1 s). `cutaway_image(t, size=768)`: PIL RGBA badge.
- Cream badge, Milo-skin side head + hair/eye/ear, FOOD tube (orange, back) and AIR tube (pink, ringed, front). Droplet pops at the
  lips 0-0.12 s, slides to the fork by 0.32 s, bounces down AIR until 0.82 s; from 0.45 s a red X pops and the windpipe flashes red (5 Hz).
  Frames are quantized to 1/30 s and cached; the flash loops after 1.3 s.

Caveats: glass is alpha and casts no shadow; glows are additive and depth-tested; `police_look` needs the full look dict (k=0 before the cut).
