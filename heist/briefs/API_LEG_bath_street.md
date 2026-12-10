# API: set_bath.py (S01-S03, S09) + set_street.py (S04: street + café)

Low-poly, flat-shaded faceted sets (set_launch mesh kit: chamfered boxes, n-gon frusta, convex hulls; merged per
colour where dense), saturated toy palette, no real brands. Sheets: `tests/bath/views.png`, `tests/street/views.png`
(magenta ticks = caption band y 1105/1330). Re-render: `python3 tests/bath/lookdev.py [--full] [name ...]`,
`python3 tests/street/lookdev.py [--full] [name ...]` (they hold working pose recipes for the stand-ins).
Units: Y up, avatar 5.3 tall, yaw 0 faces +Z; toon's RIGHT side is +X.

## set_bath.py - Milo's bathroom (aqua tiles, butter-yellow walls, blue/white checker floor, orange door)
| function | notes |
|---|---|
| `bath_items(t=0, mode='day', t_kick=None, alarm=0.0, clock=(7,52), door=True, outside=True)` | whole room, ~235 items (day), ~175 night. `mode='night'`: lamps off, moon-blue window. `alarm` 0..1 flashes BOTH clocks red (wall clock + small twin-bell clock on the tank lid right beside the seated head) + red glow/shake lines; blink with `alarm = 1.0 if sin(t*30) > 0 else 0.0`. `t_kick` = absolute time of the door kick (door_items). `outside=False` drops the sunny street scrap beyond the door. |
| `door_items(t, t_kick=None, open=0)` | wooden 4-panel door in the back wall. From `t_kick`: blasts OUTWARD (-Z) into daylight, flips flat on its back (~0.4 s), lands and slides ~15 units; 2 planks + hinge plates + 34 splinters (30% fly back into the room toward the cam), dust bursts, additive daylight shaft on the floor + glow in the frame. `open` 0..1 = normal inward swing (unkicked). |
| `door_kick_k(t, t_kick)` | 0..1 blast progress (0 before, 1 after 0.6 s): drive shake from it. |
| `phone_items(pos, yaw=0, glow=1, screen='on')` | phone (props 'phone', navy case) lying FLAT screen-up at floor pos + additive halo + a glow pool on the tiles (no point lights exist). |
| `phone_slide_pos(k)` | point on `BATH['phone_slide']` (k 0 = his hand near the front, 1 = at the toilet base). |
| `clock_items(h, m, alarm=0, center=BATH['clock'], scale=1)` | a single clock (scale<1 adds feet). |
| `dust_puff(pos, tau, scale=1, seed=0, color, n=7, alpha=.75)` | faceted dust burst + hopping grit, gone by ~0.9 s (shared with set_street). |
| `bath_look(mode='day'\|'night', center=None, radius=14)` | day = warm bright interior, blue sky through the door; night = dim blue (ambient .42) + strong bloom/vignette. |

Layout: room x -7..9, back wall z -5 (inner face), front OPEN at z 7, ceiling 9.6. Back wall L->R: DOOR x -6.1..-3.3
(h 7), pedestal SINK x -1.6 + mirror + vanity bulbs, hand towel, TOILET x 1.4 (bowl centre z -2.95, seat top y 1.47,
LID UP leaning on the tank, tank top y 4.3 with the little alarm clock), wall clock (1.4, 7.45), CLAWFOOT TUB
x 3.3..8.9 z -4.95..-2.1 (pink apron, rim y 2.15, inner floor y 0.75), rubber duck + faucet at the right end, purple
shower curtain bunched at x ~8, frosted window (6.1, 6.5). Bath mat in front of the tub; plunger at (3, 0, -1).

Landmarks `BATH`: `seat` (1.4, 1.47, -3.0) + `seat_y` (use `toon.sit({'pos': BATH['seat'], 'yaw': 0}, seat_y=BATH['seat_y'])`),
`head` / `knee_r` (of that seated pose), `toilet`, `toilet_base` (front of the pedestal), `bowl`, `tank`, `tank_clock`,
`tub` (inner floor centre), `tub_in` (where his head lands), `tub_rim` = (x0, x1, front z, rim y), `tub_edge` +
`tub_edge_y` (sit on the front rim, S02 b2-b4; `tub_edge_head`, `tub_edge_knee_r`), `sink`, `mirror`, `door`,
`door_hinge`, `exit_path` (5 pts: toilet -> door -> outside), `clock`, `phone_slide` (start, end), `window`.

CAMS: `wide`, `medium` (seated Milo, face ~160 px, clock + tub + sink in frame), `knee` (right knee big, kneecap
~280 px), `tub` (faceplant: legs up out of the tub), `tub_edge`, `face_alarm` (head ~540 px at y ~720, red tank clock
upper right), `face` (tight, head ~850 px - also good for S09 b1 at night), `door` (inside, kick + exit into daylight),
`low` (tile level toward the open toilet, S09), `clock`.

```python
import set_bath as B, toon
pose = toon.hold_phone(toon.sit({'pos': B.BATH['seat'], 'yaw': 0, 'face': 'deadpan'}, seat_y=B.BATH['seat_y']))
fr = {'cam': B.CAMS['medium'], 'items': B.bath_items(t) + toon.avatar_items('milo', pose), **B.bath_look()}
# faceplant (lookdev recipe): toon.plank({'yaw': 90, 'arm_l': (170, 10), 'arm_r': (170, 10)}, pitch=150,
#     center=(B.BATH['tub_rim'][0] + 1.1, B.BATH['tub_rim'][3] + 0.9, B.BATH['tub'][2] + 0.2))  -> head inside, feet up
# kick:  B.bath_items(t, t_kick=TK); cam B.CAMS['door']; shake ~ B.door_kick_k(t, TK)
# S09:   B.bath_items(t, 'night') + B.phone_items(B.phone_slide_pos(k), yaw=20); cam 'low'; B.bath_look('night')
```

## set_street.py - sunny street + CAFE
| function | notes |
|---|---|
| `street_items(t=0, near=None, radius=None)` | cached street, ~1240 items (shared dicts: never mutate). `near=(x, z), radius=60` culls by xz (~400 items) - optional, full list is also < 0.3 s. |
| `track_pos(s, lane=None)` | drag lane point: x = -40 + s, z = 1.6 (asphalt beside the near curb). `STREET['cafe_track_s']` = s at the café door. |
| `track_cam(x, dist=12, height=4.5, angle=45, lead=-2, fov=50, look_y=-0.6)` | 3/4 side tracking cam ahead of the subject at x (move x per frame). Defaults keep the walker + dragged body above the caption band, curb + shopfronts behind. |
| `sprint_cam(x, dist=10, height=1.6, side=2.6, fov=58, look_y=1.0)` | low front cam ahead of a runner moving +X; street vanishes behind (crosswalk at x 62). |
| `curb_cam(x=None)` | low cam at curb level beside the bonk point (curb stone band diagonal, head hits upper-middle). |
| `dust_puff(pos, tau, scale=0.5, ...)` | head bonk puffs (scale ~0.5); `scrape_dust(t, pos)` small continuous trail riding with pos. |
| `cafe_items(t=0, door=0, t_bell=None)` | café interior ~200 items: door (0..1 swings in, bright street seen through it), brass bell swings + ring lines after `t_bell` (absolute time). |
| `card_items(k=0, rot=0)` | blocky white business card at fraction k (smoothstep) along `CAFE['card_slide']`. |
| `street_look(center, radius=34)`, `cafe_look(center, radius=16)` | sunny day (light haze fog) / warm interior. |

Street layout: road along X (x -80..160), z 0..14; lanes: white edge lines z 1.15/12.85, dashed white z 4/10,
double yellow z 7. NEAR sidewalk z -6..0 top y 0.45; the CURB = light chamfered stone blocks z -0.5..0 (edge at
z 0, 0.45 above the asphalt); near fronts z -6. Far curb z 14, far sidewalk 14..20, far fronts z 20. Lamp posts
every 16 (near z -0.9, arm over the road), trees, hydrants (x 22, 70, 126), bins, benches, parked cars on the far
side, traffic cones at x ~37, manholes x 14/52/88, crosswalk x 62. CAFE storefront x 96..110 (green "CAFE" sign,
red/white awning, cup blade sign, 2 sidewalk tables + umbrellas, "COFFEE" A-frame); door `STREET['cafe_door']`
(107.4, 0.45, -5.6). Landmarks `STREET`: `track_x0`, `track_z`, `bonk` (30, 0.45, 0) = curb edge for the head hit,
`curb_z`, `curb_y`, `sidewalk_y`, `cafe`, `cafe_door`, `cafe_track_s`, `x_range`.

Café (room x -10..10, z -310..-292 front OPEN, ceiling 10; never mixed with the street): front counter x -7..7,
z -305.2..-303.6, top y 2.5 (low on purpose: a raised foot reaches it), pastry case x -6.4..-2.6, register x 4.6,
tip jar; back counter with the red espresso machine (`CAFE['espresso']`), grinder, menu board (`CAFE['menu']`,
generic items incl. "QUAD SHOT"). `CAFE`: `counter_top`, `counter_y`, `counter_front_z`, `card_slide` (front edge
-> in front of the barista), `barista` (-0.7, 0, -306.7) yaw 0, `customer` (0, 0, -301.8) yaw 180 (the leg),
`milo_floor` (-1.8, 0, -300.6), `door`, `door_in`, `bell`, `pastry_case`, `register`.
CAMS: `track` (= track_cam(10)), `curb`, `sprint` (= sprint_cam(60)), `street_wide`, `storefront`, `cafe_counter`
(medium over the leg's shoulder: menu, barista, machine), `cafe_card` (down on the counter, barista face top right),
`cafe_door` (door + bell), `cafe_wide`.

```python
import set_street as S
x = S.track_pos(s)[0]
fr = {'cam': S.track_cam(x), 'items': S.street_items(t) + leg + body, **S.street_look(center=(x, 0, 1.6))}
items += S.dust_puff(S.STREET['bonk'], t - t_hit, scale=0.5)          # curb bonk; cam S.CAMS['curb']
fr = {'cam': S.CAMS['cafe_counter'], 'items': S.cafe_items(t, door=1, t_bell=tb) + S.card_items(k) + ..., **S.cafe_look()}
```

## Perf / gotchas
- 1080x1920 frame with Milo: bath 0.2-0.3 s, street 0.26 s, café 0.23 s; FIRST frame of a set ~0.7-1.0 s
  (texture upload + cached mesh build). Static geometry is cached per mode; only door/clock/bell/card are rebuilt.
- No point lights: phone glow / alarm glow are emissive + additive sprites. Night faces stay blue-dark; push faces
  close to the phone or add your own additive sprite near the face.
- Bathroom & café fronts are open: keep cams at z < 14 (bath) / z < -284 (café). Bath ceiling is cast=False.
- The door flies to z ~ -20 outside: the 'door' cam sees it land in the daylight; the exit path continues outside.
- Toilet bowl was shortened so seated shins clear its front (knees at z -1.8); keep the sit pose at `BATH['seat']`.
- Street buildings are `set_city.building()` pieces lifted onto the 0.45 sidewalk (brick/stone, generic shop signs).
- Stand-ins in the sheets are plain toon 'milo' (jeans) for scale only; the leg-film looks come from the cast owner.
- toon.py was briefly mid-edit (NameError `_lg_any_knee`) while I worked; lookdevs fall back to no figure if toon fails.
