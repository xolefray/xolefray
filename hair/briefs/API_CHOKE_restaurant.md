# API: set_restaurant.py (S01-S05): FANCY RESTAURANT + night STREET outside + plain BACKDROP

Low-poly, flat-shaded faceted geometry merged per colour (`set_court.Kit`) in ~25 chunks with bounding spheres;
pass the frame cam and off-screen chunks are culled. Every CAM renders the set alone at 1080x1920 in 0.07-0.33 s
(both looks, `tests/restaurant/timing.py`). No brands: facade sign "BISTRO", "AMBULANCE", tape "CRIME SCENE DO NOT
CROSS". Sheet: `tests/restaurant/views.png` (magenta ticks = caption band). Re-render: `python3
tests/restaurant/lookdev.py [--full] [--bare] [name ...]`; pixel probe: `tests/restaurant/probe.py [cam ...]`.
Stand-ins in the sheet: toon `milo_black` (Milo in a suit), `p2` (date), `barista` (waiter), `cashier` (busboys),
`p8` (chef), `hazmat1/2`.

## Functions
| function | notes |
|---|---|
| `restaurant_items(t, cam=None, police=0, tape=None, entrance=0, kitchen=0, hero=True, cart=True)` | dining room + the night street seen through the windows. `police` 0..1: police car outside the windows with a flashing bar, red/blue shafts on the floor, glass glow, wall washes (alternate with t). `tape` = t_snap: yellow tape strands snap across all 3 windows (2 per window, staggered 0.05 s, ~0.12 s each + wobble, settled ~0.45 s). `entrance` 0..1 front doors swing inward; `kitchen` 0..1 swing doors open into the room. `hero=False` drops MY hero dressing (2 candles, plates, glasses, breadstick basket) when props_ch supplies it; `cart=False` drops my intact dessert cart. |
| `restaurant_look(mode='candle'\|'police', t=0, center=None, radius=16, police=1)` | candle: warm, ambient .62, bloom .24, no fog (faces readable). police: same base, ambient/key tinted by `police_k(t)` (3 red/blue swaps per s). Pass the SAME t to items and look. |
| `street_out_items(t, cam=None, police=1, tape=None, entrance=1)` / `street_out_look(t, police=1)` | night sidewalk: dark-green facade (BISTRO sign, wine awning, sconces, topiaries, flower boxes), lit interior visible through windows + open doors, AMBULANCE parked along the curb (rear open + lit, red/white bar) left of the entrance, black-and-white POLICE car right (red/blue bar), lamp posts, far shopfronts, stars. |
| `backdrop_items(t, color=None)` / `backdrop_look()` | flat warm-yellow radial backdrop far away (S01 b2 wrong-pipe cutaway: draw the head silhouette + droplet in front of it; cam `backdrop`). |
| `police_k(t)` -> (red, blue) 0..1; `tape_k(t, t_snap)` -> 0..1 | flash weights / tape progress (drive shake, overlay flashes). |
| `path_pt(name, s)` | point at fraction s along a REST path. `busboy_cam(s)`, `chef_cam(s)`, `stretcher_cam(s)`: tracking cams along busboy_path / chef_path[:3] / stretcher_path[2:]. `ecu_cam(point, dist, fov, yaw, up, lift)`. |

## Layout (origin, Y up, floor 0, avatar 5.3; 1 m ~ 2.9 units)
Room x -15..15, z -16 (BACK wall: kitchen doors x 4, wine rack x -8, waiter station x 10.5) .. 18 (FRONT wall: windows
x -11.5 / -5 / 1.5 (5 wide, y 1.6..9.4) + ENTRANCE x 9.5 (5 x 8.4)), ceiling 12, wood coffers, 3 gold chandeliers.
Wine damask walls, wood wainscot (3.6), velvet drapes, paintings, sconces; 9 small round tables (white cloth, candle,
plates, glasses, napkins) + velvet chairs. Crimson AISLE runner x 4 (2.6 wide) z -15.6..7.4 = the busboy lane (19 units
~ 6.5 m) ending at the dessert cart. Outside: sidewalk z 18.6..26 (top y 0.35), curb, road z 26..40, far shops z 46.

## Landmarks `REST`
`hero_table` (-5,0,6.5) r 1.45, `table_top` 2.55, `seat_y` 1.75: `toon.sit({'pos': REST['milo_seat'], 'yaw':
REST['milo_yaw']}, seat_y=REST['seat_y'])`; `milo_seat` (-6.45,0,5.3) yaw 50.4 / `date_seat` (-3.55,0,5.3) yaw -50.4
(both cheated 3/4 toward +Z = toward the two-shot cam); `milo_head`/`date_head` ~y 4.07. `breadsticks` (-4.85,2.55,7.35)
(front centre), `candles` (2, centre-back), `flop_head` (-4.9,3.0,6.55) = where his head lands (sit pose + pitch ~52
puts it there), `date_fall` behind her chair. `busboy_start` 2 pts (3.3/4.7, -13.6) just out of the kitchen doors,
`busboy_path` (4,-13.6) -> (4,5.6), `waiter_spot` (4,0,6.3) yaw -90, `dessert_cart` (4,0,8.8) long axis X, top tier
2.6, `waiter_land` (4.4,0,13). `windows` = 3 dicts {center, size, p0, p1 (main tape strand anchors, inside z 17.55),
tape [(p0,p1) x2]}. `entrance` (9.5,0,18), `hazmat_path` sidewalk -> doorway -> (5.5,0,10.5), `hazmat_spots` 4.
`kitchen_doors` (4,0,-16), `chef_path` kitchen -> aisle -> entrance -> sidewalk (5.5,0,24). `stretcher_path` hero
table -> entrance (9.5,0,18.5) -> sidewalk -> `ambulance_rear` (3.4,0,29.8). `police_car` (14,0,29.6),
`ambulance` (-3.2,0,29.8), `host_stand`, `chandeliers`, `sidewalk_y`, `backdrop`.

## CAMS (subjects in y 200-1080 at the stand-in poses)
| cam | beat | frame |
|---|---|---|
| `two_shot` | S01 b1-b2, S03 b1 | both faces ~245 px/unit at y ~717 (x 200 / 855), breadsticks + candles between, wine rack + tables behind |
| `milo_close` / `date_close` | S01 b3, S02, S03 b3-b4 / S03 b1 | face ~590 px/unit at y ~725 (purple face reads big), room behind |
| `wide_room` | S03 b1-b2 | high corner: hero table front, aisle + cart + kitchen doors + chandelier |
| `busboy_track` = `busboy_cam(0.5)` | S03 b2 | low 3/4 front down the aisle, kitchen doors behind; animate `busboy_cam(s)` |
| `cart_impact` | S03 b2 | cart ~(624,814), waiter head ~y 340, room behind |
| `flop_close` | S04 b1-b2 | tablecloth level along Milo's facing: head on the cloth ~(727,995), breadsticks lower left |
| `windows` | S04 b3 | 2.5 taped windows + hero table foreground (police car visible through the glass) |
| `entrance` | S05 b1 | doors centre ~y 930; hazmat bursts in (use `entrance` 0..1) |
| `chef_track` = `chef_cam(0.55)` | S05 b2 | follows the carried chef along the aisle toward the entrance |
| `stretcher` = `stretcher_cam(0.55)`, `street_wide` | S05 b3 | Milo riding out the doors (interior behind) / across-street establishing: BISTRO, taped window, ambulance left, police bar |
| `backdrop` | S01 b2 cutaway | fills the frame with the plain backdrop |

```python
import set_restaurant as S
cam = S.CAMS['windows']
fr = {'cam': cam, 'items': S.restaurant_items(t, cam=cam, police=1.0, tape=T_GAVEL) + cast_items,
      **S.restaurant_look('police', t)}
```
Caveats: the police wash is additive + tinted ambient: keep `police` 1 for S04 b3-S05 interiors (0 before the gavel).
Kit geometry is cached by name: doors are quantised to 1/60 of their open range. Exterior cams must use
`street_out_items` (it includes the ambulance; `restaurant_items` only adds the police car when police > 0).
