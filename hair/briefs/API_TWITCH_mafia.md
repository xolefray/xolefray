# API: set_mafia.py (S05-S08): mafia WAREHOUSE + flash-cut mini sets (sea, mayor's office, flagpole)

Low-poly, flat-shaded faceted geometry, merged per colour (`set_court.Kit`, cached on the first call, ~1 s). The
warehouse is ~160 items (+100 while the doors blow). All 14 CAMS render the set alone at 1080x1920 in 0.1-0.39 s
(measured with the machine at load 5; ~0.2 s when idle). No brands: "DOCK 7" sign, "TERRITORY" map, generic flags.
Sheet: `tests/mafia/views.png` (magenta ticks = caption band). Re-render: `python3 tests/mafia/lookdev.py [--full]
[--bare] [name ...]`; probe pixel positions: `tests/mafia/probe.py <cam ...>`; timing: `tests/mafia/timing.py`.
Stand-ins in the sheet: toon `milo`, `milo_black` (mobsters/goons), `p3` x1.35 (biker), `diplomat` (mayor), boxes
for the yacht and flag.

## Warehouse (origin; room x -12.5..12.5, z -16 MAP wall .. 21 DOORS wall, ceiling 14, floor y 0)
| function | notes |
|---|---|
| `warehouse_items(t=0, doors=None, map_k=0.0, motes=True)` | whole room: brick walls, plank floor, steel columns + trusses, night clerestory windows, long table (cash, glasses, ashtrays, red runner), 20 side chairs + tall oxblood boss chair, crates/drums, green banker lamp + warm pendants with light pools, wall map, doors. `doors` = t_kick (None = closed). |
| `doors_items(t, t_kick=None)` | double barn doors alone. Closed: daylight cracks. After t_kick: both slabs blast INWARD (-Z) off their hinges, flip, land flat ~z 13 / x +-4 (settled ~0.8 s), torn planks + hinge plates, 40 splinters (most fly toward the head cams), dust, white flash (0.25 s), bright doorway + floor shaft + god-ray. |
| `doors_k(t, t_kick)` | 0..1 progress (1 at +0.7 s): use for shake and `warehouse_look(daylight=...)`. |
| `map_items(k)` / `map_k_at(t, t0, dur)` | the wall map alone (in warehouse_items). `MAP_ORDER` = NY, PA, OH, TORONTO; stage i pops red at k >= `MAP_STEPS[i]` (0.02, 0.26, 0.50, 0.74), each over 0.1 of k (raise + red glow + flash + white label); TORONTO = star that grows red with a pulsing glow + ring. All lit and settled at k >= 0.84. |
| `warehouse_look(center=None, radius=18, daylight=0, face='head')` | warm dim interior, faces stay readable (low bloom 0.22, vignette 0.34, no fog). `face='doors'` swings the key so people facing the doors are lit (goons_wide, biker entrance); `daylight` cools/lifts the ambient after the kick. |
| `ecu_cam(point, dist, fov=30, toward=(0,0,1), up=0, lift=0)` | cam looking at point from point+toward*dist (lift moves the aim). Re-aim eye ECUs with `toon.eye_world('milo', pose, 'r')`. |
| `map_point(lon, lat)` | world point on the map (aim a push-in at a region). |

Landmarks `WAREHOUSE`: `head_seat` (0,0,-11.2) yaw 0 (Milo faces +Z down the table) with `toon.sit(pose,
seat_y=WAREHOUSE['seat_y'])` (1.75); `milo_head` ~(0,4.07,-11.2); `right_eye` (+0.1,4.2,-10.94) / `left_eye` (rig 'r' =
+x); `table_top` 2.55, `table` x +-1.9, z -9.6..9.6; `side_seats` 20 (pos, yaw): 0-9 LEFT x -2.75 yaw 90, 10-19
RIGHT x +2.75 yaw -90, z -8.0..8.0 head->foot, sit seat_y 1.75; `lean_seat` = seat 10 (right, next to Milo, lean him
toward -x); `lamp` (0,7.0,-10.6) shade bottom; `map` centre (0,8.6,-15.6), `map_size` (9.4, 6.3); `doors` (0,0,21)
opening 6.4 x 7.8, `outside` daylight; `goons` 40 (pos, yaw) standing in rows x +-6.3 / +-8.3, z -6.5..12.5, each
yawed at the head seat; `biker_entry` path doorway (0,0,22.5) -> (0,0,15) -> right aisle (4.5,0,10.5) -> (4.5,0,-8.6)
-> (3.4,0,-11) -> `biker_final` (2.3,0,-12.1) yaw -20 (beside/behind Milo's chair, facing the lens);
`biker_in` (0,0,17.5) yaw 180 (just inside the blown doorway).

## Mini sets (far away from the warehouse; frame them only with their own items)
| function | notes |
|---|---|
| `sea_items(t)` / `sea_look()` | open sea at golden hour (faceted animated water from set_arctic), low sun disc + glitter path, lilac headlands, golden clouds, gulls. Yacht goes at `SEA['yacht']` (4000,0,-40) yaw 90 (side-on), blast centre `SEA['blast']`. |
| `mayor_items(t)` (= `mayor_office_items`) / `mayor_look()` | cream office, wood wainscot, window with a daylight skyline, red curtains, two invented flags, bookcase, plant, big desk (blotter, phone, pen cup) with a gold MAYOR nameplate facing the cam. Mayor: `toon.sit({'pos': MAYOR['seat'], 'yaw': 0}, seat_y=MAYOR['seat_y'])`; briefcase lands at `MAYOR['slap']` (desk top y 2.6). |
| `flagpole_items(t)` / `flagpole_look()` | faceted grassy hill with flowers, white pole + gold ball, rope, blue day sky + clouds. Flag prop: top-left (hoist) corner at `FLAG['pole_top']`, flying +X, expected size `FLAG['flag_size']` (6 x 4). |

## CAMS (all subjects inside y 200-1080 at the stand-in poses)
| cam | beat | frame |
|---|---|---|
| `table_wide` | S05 b1 | from the foot: table + mobster rows converge on Milo (face ~130 px, y ~990) under the green lamp, map above |
| `lean_ots` | S05 b2-b4 | over seat 10's shoulder onto Milo (face ~y 870) |
| `head_close` | S05 b5 | Milo at the head, face ~330 px at y ~700, chair + map behind |
| `map` | S06 b1 | lit half of the map (OH/PA/NY/Toronto) big, lamp + chair low right |
| `chug` / `pelican` | S06 b2 / b3 | waist-up medium (room above for the bottle) / low close looking up (head-back reads) |
| `goons_wide` | S07 b1 | Milo's raised POV down the room, 40 goons + seated rows staring at the lens, doors at the end; use `face='doors'` |
| `nervous_ecu` | S07 b2 | brows + mouth fill the frame (face ~650 px, mouth ~y 900) |
| `doors_wide` | S08 b1 | from Milo's side: doors y ~600-1000, table leading lines; `biker_in` reads in the doorway |
| `right_eye_ecu` | S08 b2 | the +x (rig right) eye at frame centre ~y 700 |
| `final_two` | S08 b3 | Milo seated (face ~y 1040) + biker at `biker_final` (face ~y 430), both facing the lens |
| `sea`, `mayor`, `flagpole` | S05 b2-b4 flash cuts | yacht ~y 720 below a big sun / mayor face ~y 470 + MAYOR plate ~y 980 / pole top (380, 540), flag fills the right half |

```python
import set_mafia as S, toon
items = S.warehouse_items(t, doors=t_kick, map_k=S.map_k_at(t, t_map, 2.0))
milo = toon.avatar_items('milo', toon.sit({'pos': S.WAREHOUSE['head_seat'], 'yaw': 0}, seat_y=S.WAREHOUSE['seat_y']))
fr = {'cam': S.CAMS['doors_wide'], 'items': items + milo + crowd,
      **S.warehouse_look(daylight=S.doors_k(t, t_kick), face='doors', center=(0, 0, 10), radius=26)}
```
Caveats: the green lamp hangs between the foot cams and the map on purpose (it sits low in `map`). Goons in rows at
x +-6.3/8.3 are partly off-frame in the vertical wides by design (goons_wide shows ~30 of them). Door slabs land in the
open floor (z 9-17) between the table foot and the doorway: keep goons/props out of x -6..6, z 12..20 for S08.
