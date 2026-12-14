# API_HEIST_props: props, FX and HUD (props_hx.py)

Sheet: `tests/props/heist_props.png`. Script: `python3 tests/props/heist_props_sheet.py [substring ...]` (with substrings it writes
`heist_scratch.png`). Each tile takes under 0.25 s at 540x960. `import props_hx as H`. Every function returns engine items and is a
pure function of its args: t = s since the event, k = 0..1, seeded RNG. `m=` (4x4) overrides pos/rot and `scale` multiplies. Pass hand
frames and world points in (`T.hand_upright`, `T.head_center`, `T.wheel_frame`). No text except "50% OFF" and "HP". Person ~5.3 tall.

## S01-S02 heist
| function | notes |
|---|---|
| `game_controller(pos, rot, scale, m, glow=1, t)` | Chunky pad 1.15 wide, buttons +Y, front +Z, origin = centre. Cyan/magenta neon edges plus glow. |
| `controller_fall(t, pos, floor=0, yaw, scale, seed, glow)` | Frame-0 drop: tumbles from pos, lands, bounces once, rests flat. |
| `claw_hammer(hand_frame)` (or pos/rot/m) + `hammer_head_point(hand_frame)` | Origin = grip, handle +Y, head at y 1.33, face +Z, claw -Z. |
| `display_case(pos, yaw, scale, t_boing=None, hit=None)` | Wood/brass base, red velvet with gems, rings and necklace, glass box (front +Z). `CASE_TOP` 2.3 = glass bottom; glass top is at 3.25. t_boing = s since the hit: the glass squash-wobbles (`case_wobble(t)`, damped 7 Hz, 0.9 s). hit (world point) adds a white impact star and ring. |
| `sale_stand(pos, yaw, scale, taken=None, t)` | Pedestal (tray ~2.2 high) with 6 bright plastic watches on a tilted navy board and a "50% OFF" starburst sign (centre ~3.95). taken = index left empty (2 = front middle); the sign wobbles with t. |
| `plastic_watch(pos, rot, scale, m, color=0..5)` | Face +Z (r 0.15), strap along Y (0.75). In hand: `m = T.hand_upright(...)`, scale ~1.5. |
| `alarm_light(pos, t, scale, on=1, rpm=90, beam=5, ceiling=True, cam)` | Red beacon with two sweeping additive beams and a glow that flares when a beam faces cam. |
| `alarm_lights(t)` -> `{color, level 0.25..1, angle}`; `alarm_look(look, t, k=1)` | Room tint like `props_ch.police_look`. Use the look; there are no real point lights. |
| `bonk_fx(head_c, t, size=.75, n=5, cam, hit=None)` | Yellow faceted stars and blue birdies circle 0.75*size above the head (pop 0.15 s, loops). hit = forehead point -> impact star (0.35 s). |

## S03-S04 back lot, chopper
| function | notes |
|---|---|
| `fast_food_dumpster(pos, yaw, scale, lid=0)` | Red, 3.4 x 2.1 x 1.9, black lids, casters, trash bag. Front +Z. |
| `tiny_bush(pos, scale, t, rustle=0, seed, h=1.15)` | Minuscule shrub ~1.7 wide; crouched Milo's knees and butt show. rustle 0..1 shakes it and sheds leaves. |
| `helicopter(pos, yaw, t, scale, bank, light=1)` | Navy/white chopper ~15 long, rotor 23 across, nose +X; pos = body centre. `rotor(t, rpm)` = blade angle; blur disc; blinker. |
| `heli_spot_point(pos, yaw, scale, bank)` | World position of the searchlight (cone source). |
| `spotlight_cone(src, target, k=1, radius=1.6, t, floor=None, spot=1, cam=None)` | Three nested additive white cones, flare at the source, and a bright disc on the target (pass cam so it sits in front). k 0..1 = SNAP (the beam shoots in; the spot pops after k .6). floor = ground y -> pool of light. Keep spot <= .6 near faces. |

## S04-S05 car, wash, cops (`CAR` = 2.2 base scale)
| function | notes |
|---|---|
| `hatchback(pos, yaw, t, scale, k_spin, dirt, sparkle, door, seed, bounce, wheel=True)` | Silver 10.6 x 4.4 x 5.1, nose +X, driver door -Z, no badge. Hollow cabin and glass. Dents, primer patches, rust, crooked bumper. k_spin = world distance rolled; dirt 0..1 = grime; sparkle 0..1 = shine, glints and twinkles; door 0..1 opens (72 deg); bounce = jiggle. |
| `hatchback_seat(pos, yaw, scale)` | Hip point. Driver: `p = T.drive({'pos': (x, 0, z), 'yaw': yaw + 90}, seat_y=y)`, then `hatchback(..., wheel=False) + H.steering_wheel(T.wheel_frame(style, p))`. Chest and head read through the glass. |
| `car_wash_brushes(pos, yaw, t, width=10, height=7, spin=1, frame=True)` | Two fat spinning blue bristle rollers at x = +-width/2 and one top roller. The car drives along local Z (hatchback yaw = wash yaw + 90). |
| `foam_jets(pos, yaw, t, width=10, height=5.5, k=1, z=1.8)` | Pastel bubbly foam sprays from the side nozzle bars, plus floor heaps. `car_foam(pos, yaw, k)` = foam on the car (same pos/yaw as the car). |
| `sparkle_particles(t, origin, n, area=(sx,sy,sz), size, seed, rate)` | Looping white/cyan 4-point twinkles (S05 "spotless"). |
| `cruiser(pos, yaw, t, lights=1, scale, k_spin, phase=0, headlights)` | 12.3 long, black body, white doors, blue stripe, `props_ch.light_bar` strobing with `police_lights(t+phase)`. ~40 items; 8 at once OK. Look: `props_ch.police_look`. |

## S06-S07 bust, jail
| function | notes |
|---|---|
| `taser(hand_frame)` + `taser_muzzle(M)` | Yellow/black stun gun, barrel +Z. |
| `taser_wires(p0, p1, t, seed, spread=.45, fly=.08)` | Two yellow wires shoot p0 -> two probes around p1 in 0.08 s, then crackle bolts and pulses run along the wires. |
| `zap_arcs(center, t, size, n=4, seed, hz=15)` | Flickering blue-white zigzag bolts and glow. On the rigid body use size ~2, n 5. |
| `candy_bar(pos, rot, scale, m, melt=1, bite=0, t)` | Plain brown wrapper (tan stripe, torn edge) from the origin up +Y to 0.45, then dark chocolate that droops toward WORLD-down with a drip. With toon: `m = T.bar_frame(st, p, side) @ trans(0, -0.17, 0), scale=0.6`. |
| `cell_door(pos, yaw, k_close, scale, w=3.6, h=6.4, t, wall=True)` | Grey barred door that slides along local X (k 0 = open at -X, 1 = shut on pos). `cell_door_k(t)` = slam curve (0.16 s plus rebound). `clang_fx(latch_pt, t)` = star and sparks. Front +Z. |
| `metal_bunk(pos, yaw, scale)` | Steel wall bunk 5.6 long, wall side -Z. Mattress top at `BUNK_TOP` 1.75 -> `T.sit({'pos': (x, 0, z)}, seat_y=pos.y + BUNK_TOP)`. |

## HUD (2D, append to the frame's `'overlay'` list; drawn by overlay.draw_overlays)
`import props_hx` registers `hud_wanted` / `hud_hp` in `overlay._FX` (no file edits), so any shot module that imports it gets them.
Reference space is 1080x1920. Put the dicts BEFORE the caption (frame.py already does).
- `H.wanted_stars(n_on, n_total=5, t=shot_t, blink=True, new_t=None, xy=(930, 230), size=64, gap=2)`: right-aligned faceted yellow stars,
  ink outline, dark empty slots; spans x ~602-930, y ~192-268. new_t = s since star n_on-1 lit: <0 dark, 0-.25 pops in with a white
  flash and ring, then blinks until 1.2 s. blink: lit stars flash yellow <-> white at 2 Hz. S03 b1: `wanted_stars(2, t=t, new_t=g - CUE['fx_s03_ding'])`.
- `H.hp_bar(level, t, xy=None | world=pt, cam=cam, w=340, drop_t=None, dy=-80)`: red bar, dark frame, plain HP tag. xy = centre in ref px,
  or a world point projected with cam (shifted dy px). level <= .25 flashes the rim red; 0 = flat empty trough with a pulsing red outline.
  drop_t = s since the last 1-px sliver: it shows for 0.15 s, then falls out and fades (S06 b3).
- `H.draw_hud(img, dicts)` draws them directly (tests).

Caveats: glass and car windows are alpha and draw no shadow; additive cones and glows are depth-tested (a spotlight disc needs cam).
The alarm and police colour come from the look, not lights. HUD dicts ignore `clip_band`: keep them out of the caption band yourself.
