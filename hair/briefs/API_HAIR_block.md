# API: set_block.py (S02 b1-b4, S04 b2-b3): APARTMENT FRONT + CURB, EXTERIOR WIDE (building jerk), STAIRWELL

Sunny low-poly faceted block (set_court.Kit merged per colour, chunks culled by the cam). No brands/bank names: the
only words are the hand-drawn "HAIR FOR HIRE" cardboard sign. Sheet `tests/block/views.png`; re-render
`python3 tests/block/lookdev.py [--full] [--bare] [name ...]`; set-alone timing `python3 tests/block/timing.py`
(every CAM 0.20-0.35 s at 1080x1920 on the shared box). Street + exterior are ONE place (world origin); the
stairwell is a separate room at x +300 (never in the same frame). Stand-ins in the sheet: toon `milo_biz`,
`mechanic`, white-box fridge.

## Functions (pass the same t to items and look)
| function | notes |
|---|---|
| `block_items(t, cam=None, shift=0, wobble=0, sign=True, sedan=True, atm=True)` | street, curb, 6-storey brick apartment (stoop, blue double door, yellow canopy, fire escape, water tank), mint corner shop with the ATM recess, neighbours, park across the road, skyline. `sign/sedan/atm` = MY stand-ins: pass False when props_hr supplies them (the sign follows the building when shifted). |
| `shift` / `wobble` | shift 0..1 slides the WHOLE apartment building (stoop + sign included) by `BLOCK['shift_dx']` = -3.2 x; neighbours/shop/street never move; sidewalk cracks appear at shift > 0.04 and a dark gap opens on its right. wobble = roll deg about the base edge. |
| `jerk_k(t, t_boom)` / `jerk_wobble(t, t_boom)` | ready-made BOOM: 0.2 s snap to 1.12, damped wobble, settles at 1.0 (hold 1.0 through S04 b3) / matching rock in deg. |
| `dust_burst(tau, scale=1, shift=1)` | faceted dust along the base (7 puffs at `BLOCK['dust_burst']`), tau = s since boom, gone ~1 s. |
| `building_items(shift, wobble, cam)` | the apartment alone (already in block_items). |
| `block_look(t, center=None, radius=40)` | sunny day; pass center = subject feet; radius 60 for the exterior. |
| `stair_items(t, cam=None)` / `stair_look(t, center=None)` | stairwell: 4 zig-zag flights (U stair: odd flights front band rising +X, even flights back band rising -X), red railings, landings, floor signs 1-4 on the back wall, a door per landing, colour band per storey, skylight + light shaft at y 40. |
| `stair_path(s)` -> `((x,y,z), yaw)` | s 0..1 over the whole march: floor -> 4 flights -> top landing (y 26), y on the tread midline; yaw faces travel (+X 90, -X -90, landing turns 0/180). |

## Landmarks `BLOCK` (Y up, avatar 5.3; sidewalk top y 0.4, building fronts z -8, curb face z 0, road z 0..16)
- `stoop` (0.9,1.6,-7.0) yaw 0 = top landing in front of the door (spike tip ~7.9, canopy underside 8.4);
  `stoop_sidewalk` (0,0.4,-3.4); `door` (0,1.6,-7.7) 3.6 x 6.4. `sign_spot` (-1.4,0.8,-5.45) = sign base on the
  top step left of Milo, leaning back 14 deg, faces +Z (2.5 x 1.8).
- `sedan_spot` (6.6,0,2.9) yaw 90 (front -> +X), parking T-marks x 1.4 / 12.4; my stand-in assumes 9 long:
  `front_bumper` (11.1,1,2.9). `crouch_spot` (13.5,0,2.9) yaw -90: with `toon.lift_crouch(k=0)` the cowlick tip lands
  2.8 ahead at y 3.0 = the bumper lip (move crouch_spot if the real sedan differs). The lift raises the FRONT, so the
  mechanic kneels at the road-side FRONT wheel: `mechanic_spot` (9.5,0,6.5) yaw 180, `wheel_front_road` (9.5,0.85,4.75)
  (pass as `hub` to toon.mechanic_crouch).
- ATM: recess in the corner shop x 10.3..14.1, back wall z -9.4, 7 tall, blue surround + lit strip + card pictogram.
  `atm_spot` (12.2,0.4,-8.2) = ATM front-face base centre (ATM ~3.2 w x 6.2 h x 1.2 d fills the recess);
  `atm_stand` (12.2,0.4,-5.7) yaw 180: `toon.pry_lever(k=0)` puts the tip at `atm_seam` (12.2,4.35,-8.2) (0.2 in).
- `building_base` (0,0.4,-8), `building_size` (18, 32.4 incl. parapet, 14), roof 30.4, water tank top ~42.
- Stairwell (world x 292.4..307.6, back wall z -9.9, floor y 0, flights rise 6.5 = 11 risers 0.591 x run 0.7,
  ~11.5 clear above every tread): `stair_flights` [(foot, yaw)] x4 -> `toon.march_stairs({'pos': foot, 'yaw': yaw},
  t, rise=BLOCK['stair_riser'], run=BLOCK['stair_run'])`; `stair_start`/`stair_end`; `stair_floor_signs`.
  Milo 6.3 + fridge <= 5 fits under the flight above anywhere on the path.

## CAMS
| cam | beat | frame |
|---|---|---|
| `front_door` | S02 b1 | Milo on the stoop (head ~y 435, spike tip ~260), door + canopy behind, sign lower-left (y ~875-1105) |
| `curb_lift` | S02 b2 | road-side 3/4: car left/centre, Milo crouched at the bumper right (head ~y 700), mechanic at the front wheel left |
| `lift_close` | S02 b2 alt | tight on Milo's bowed head + spike at the bumper (head ~y 790) |
| `atm_close` | S02 b3 | side 3/4: Milo's head at the seam (~y 780), recess + overhang above; cash space upper-left / toward +Z |
| `stairs_wide` | S02 b4 | Milo on flight 1 at `stair_path(0.105)` (head ~y 980), fridge on the tip ~y 230-830, flight above top-left |
| `exterior_wide` | S04 b2-b3 | whole building centred: tank top ~y 175, base ~y 1120, shop/ATM right, park foreground |
| `building_close` | S04 b2 | low from the left: stoop, canopy, fire escape, base + dust, left alley gap the building slides into |

Caveats: the sedan/ATM/sign stand-ins are simple; props versions replace them at the same landmarks. Shake the
camera yourself on the boom. Park foreground below the exterior is plain lawn (below the caption band).
