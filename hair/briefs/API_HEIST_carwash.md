# API: set_carwash.py (S04 b3 - S07): CAR WASH + BARRICADE LOT, CRUISER BACKSEAT, JAIL CELL
Low-poly, flat-shaded, merged per colour (`set_court.Kit`, cached); wash is chunked + culled by `cam` (pass it).
Night but readable: ambient .58-.66, low fog (wash only, max .35), bloom .16-.32. Every CAM renders the set alone at
1080x1920 in 0.13-0.25 s warm (first call of a place 0.3-0.7 s). No brands: "CAR WASH $8", "EXIT", "C-8".
Sheet `tests/carwash/views.png`; re-render `python3 tests/carwash/lookdev.py [--full] [--bare] [--t=0.3] [cam ...]`;
timing `tests/carwash/timing.py`; landmark pixels per cam `tests/carwash/probe.py [cam ...]`.
Sheet stand-ins (NOT mine to ship): silver boxes = hatchback, white/black boxes + `props_ch.light_bar` = cruisers,
blue cylinders = brushes, bar cylinders = cell door, toon `milo`. props_hx supplies the real ones at my slots.

## Functions
| function | notes |
|---|---|
| `wash_items(t, cam=None, police=0)` | tunnel (tile walls, wet floor + rail, 3 steel brush gantries, pink foam arch, yellow dryer, 7 coloured ceiling strips + wall/floor pools), entrance facade (neon pink arch, "CAR WASH $8" sign, pylon sign, kiosk, bollards, chevrons), exit facade (lime "EXIT"), exit lot, 6 sodium street lights, fence, skyline. `police` 0..1: red/blue strobe pools on the asphalt at the 8 slots + exit-facade washes. |
| `wash_look(mode, t, face='front', police=1, center=None, radius=24)` | `'night'`, `'tunnel'` (magenta/cyan pulsing, no fog), `'police'` (ambient/key swing red<->blue). `face='front'` keys faces looking +Z (driver, exit cams); `'back'` for cams looking +Z at the entrance. Same t as items. |
| `police_k(t)` | (red, blue) = `props_ch.police_lights(t)` (2 Hz double strobe): sync overlay flashes / cruiser bars. |
| `car_at(s)` | (pos, yaw 0) along the lane: s 0 (z -29) .. .45 car_inside .. .8 car_exit .. 1 car_stop. |
| `backseat_items(t, cam=None, speed=1, police=1)` / `backseat_look(t, police=1)` | cruiser rear compartment: moulded bench, cage (bars low, mesh + plexi high), front seats, glowing dash laptop + radio, dome light; night city scrolls past both side windows + street-light sprites sweep (car drives +Z). Look: cool, a sodium sweep every 1.4 s, faint red/blue. |
| `cell_items(t, cam=None)` / `cell_look(face='front')` | grey cinder cell: front BARS line with the door gap left open, door track, jambs + lock box; metal bunk on chains, steel toilet/sink, high barred window, tally marks, caged harsh overhead light (cone + pool, rare flicker); corridor + "C-8" plate. `face='back'` for cams inside looking +Z. |
| `face_cam(head, yaw, dist, fov, up, lift)`, `driver_cam(head, side=1, dist=4.2, fov=36)` | re-aim helpers: use them on the REAL head point (`toon.head_center`) once the hatchback/pose is final. |

## Layout (wash at origin, car drives +Z, yaw 0)
Tunnel inner x +-5.2, z -13 (entrance) .. 13 (exit), height 8.2; facades +-8.4 wide, sign tops ~13.3. Entry lane
z -50..-13 (bollards x +-7.8). Exit lot asphalt to z 84, fence x +-37.5. Backseat origin (600,0,0); cell (1200,0,0).

## Landmarks `WASH`
`car_enter` (0,0,-21), `car_inside` (0,0,-1.5) (under the top brush), `car_exit` (0,0,17.5), `car_stop` (0,0,24),
`car_yaw` 0. `driver_offset` (0.9,1.6,0.4) = ASSUMED local seat point (+X = driver side, seat_y 1.6) -> heads
`driver_head_exit/stop`; if props_hx's seat differs, re-aim `driver_close` / `exit_sparkle` with `driver_cam`.
`brush_slots` 5 dicts {name, pos (centre), axis 'y'|'x', radius, length}: side pairs at z -7 and 5 (x +-3.4, r 1.3,
len 6.4), top roller `top_b` (0,5.9,-1.5) axis x r 1.2 len 8.6. `foam_arch` (0,0,-10.5), `dryer` (0,0,9.5).
`cruiser_slots` 8 x {pos, yaw}: ellipse 14.5 x 16 around car_stop, -96..96 deg; yaw = nose (+Z local) AT car_stop.
`dive_spot` (3.4,0,24.6) driver door; `tased_spot` (6,0,25.2) body centre lying along X, head +X (`tased_head`
(8.4,.75,25.2)); keep him within x 3.3..8.7 (cruiser noses ~9.4). `hp_bar_spot` (6.6,3.6,25.2). `lamps`, `pylon`.
Backseat: `backseat_seat` (598.8,0,-0.2) yaw 0, `backseat_seat_y` 1.75 -> `toon.sit(..., seat_y=1.75)`,
`backseat_head`, `cage_z` 602. Cell: `cell_door` {closed_center (1201.8,0,3.3), open_center (1198.6,0,3.3),
size (3.2,7.6), slide +X, bars_z 3}; `cell_face_spot` (1201.8,0,2) yaw 0 standing (`cell_face_head` y 4.72);
`bunk` (1197.8,0,-4.85) yaw 0, `bunk_seat_y` 2.02 (`bunk_head`); `toilet`, `cell_light`.

## CAMS
| cam | beat | frame |
|---|---|---|
| `wash_entrance` | S04 b3 | low 3/4 from the lane: CAR WASH $8 sign y ~300-480, neon arch, brushes inside; car enters lower right (look face='back') |
| `tunnel_inside` | S04 b3 | from the dryer end down the tunnel: car + driver centre (~y 560), top brush overhead, side brushes framing ('tunnel') |
| `exit_sparkle` | S05 b1 | 3/4 front of the car at car_exit: driver ~(578,854), hood lower middle (sparkles), lit tunnel behind |
| `driver_close` | S05 b1/b3 | driver head ~(540,757) ~470 px, 3/4 front through the side window at car_stop (use 'police' for b3) |
| `pullback_wide` | S05 b2 | high front: EXIT y ~356, car ~(540,719), 8 cruisers in a U y 680-1080, asphalt below (captions) |
| `dive_ground` | S06 | low asphalt behind the car: body across y ~890 (head x ~260), HP bar space y 300-600, cruisers + lights behind |
| `backseat` / `backseat_cage` | S07 b1-b2 | 3/4 front face ~y 640 (city in the window) / through the cage bars from the front seat |
| `cell_door` | S07 b3 | corridor, face ~y 736 ~440 px right behind the door bars (door slides +X across) |
| `cell_wide` | spare | through the bars: bunk, toilet, light |
| `bunk_tight` | S07 b4 | face ~y 554 ~480 px, chest/hands y 800-1080, tally marks top right |

Caveats: stand-in plank in `dive_ground` lies face-up (toon.plank pitch -90, yaw -90); roll him toward the lens so
the face reads. Nothing may stand inside the facade pillars (x +-5.2..8.4 at z +-13..14.4).
