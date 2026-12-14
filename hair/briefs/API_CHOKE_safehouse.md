# API: set_safehouse.py (S06-S08): INTERROGATION ROOM + OHIO BASEMENT
Low-poly, flat-shaded, merged per colour (`set_court.Kit`, cached on first call). Dim but readable: low bloom
(0.18-0.2), no fog, ambient 0.56-0.6. Every CAM renders the set alone at 1080x1920 in 0.17-0.25 s warm (first call
of each room ~0.5-1 s while it builds textures). Sheet: `tests/safehouse/views.png` (magenta: top 160 px box + caption
band ticks). Re-render: `python3 tests/safehouse/lookdev.py [--full] [--bare] [name ...]`; timing:
`tests/safehouse/timing.py`; project the landmarks for a cam: `tests/safehouse/probe.py <cam>`.
Stand-ins: toon `milo`, `milo_black` + glasses (fed / handler), red box = folder, cylinder = glass.

## Interrogation room (origin; x -7..7, z -6 back wall .. 9, ceiling 9.5)
| function | notes |
|---|---|
| `interro_items(t=0, cam=None)` | grey-blue panel walls + steel rail, dark tile floor, metal table (top 2.55, x +-2.7, z +-1.55, cuff ring bolt), 2 metal chairs (Milo's + the fed's pushed back), teal cone lamp with a cool light cone + pools, big dark ONE-WAY MIRROR on the back wall (sheen streaks), steel door with wired window, CCTV cam with red tally, paper cup, dust motes. |
| `interro_look(face='milo', center=None, radius=12)` | cool lamp key; `face='fed'` turns the key for faces looking -Z (reverse shots). |

`INTERRO`: `milo_seat` (0,0,-3) yaw 0 (faces +Z) -> `toon.sit(pose, seat_y=INTERRO['seat_y'])` (1.75), `milo_head`
(0,4.07,-3); `fed_stand` (0.55,0,2.45) `fed_yaw` 180 (across the table, facing Milo); `fed_chair`; `table_top` 2.55;
`folder_spot` (0.25,2.55,-0.25) (folder lands here, centre); `stamp_spot`, `pen_spot`; `lamp` (0,7.3,-0.35) shade
bottom; `mirror` (-1.6,4.9,-6) size 7.6x4.4 (behind Milo); `door` (4.85,0,-6); `cuff_ring`.

| cam | beat | frame |
|---|---|---|
| `interro_wide` | S06 b1 | 3/4 from the fed's side: fed (left, 3/4 back) slaps the folder, Milo seated beyond, mirror + lamp |
| `folder_slap` | S06 b1 | table level, folder big in the centre, Milo's face top right (~y 300), fed's arm/body enters left |
| `milo_nervous` | S06 b2 | Milo close (face ~400 px at y ~500) against the dark mirror |
| `fed_ots` | S06 b2-b3 | over the fed's right shoulder onto Milo (face ~y 420), folder lower middle |
| `scribble_top` | S06 b3 | top-down-ish on the folder (y ~450-650): giant pen + STAMP land here; Milo's torso at the top |

## Ohio basement (origin BO = (800,0,0); local x -6..5.2, z -6.5 back wall .. 15 open front, ceiling 8.4)
| function | notes |
|---|---|
| `basement_items(t=0, cam=None, chair_tip=None, drip=True)` | cinder-block concrete walls, cracked concrete floor, wood joists, copper + grey pipes, water heater, wooden stairs (left wall), high barred window + daylight shaft, big OHIO wall CALENDAR (days crossed off), cardboard-box table, junk boxes, mop bucket, blue tarp, rusty kitchen SINK + plain chrome FAUCET (red/blue knobs) on the right wall, swaying bare bulb (+ warm pools), Milo's wooden chair. |
| `chair_items(k)` / `chair_seat_matrix(k)` | the chair alone; k 0..1 tips it BACKWARD about the back legs (82 deg at 1, smoothstep). `chair_seat_matrix(k)` = world 4x4 of the seat point (parent Milo's sit pose to it). |
| `faucet_drip(t)` | one drop per 0.9 s: swells at the tip, falls, splash ring in the basin (already in basement_items). |
| `bulb_point(t)` | world point of the swaying bulb (aim glints / shadows). |
| `basement_look(face='milo', center=None, radius=12)` | warm bulb key; `face='handler'` for faces looking -Z. |

`BASE` (world): `chair` (800.4,0,-1.2) yaw 0, `seat_y` 1.75, `milo_head` (800.4,4.07,-1.2); `box` / `box_top`
(798.2,1.9,-1.35) / `glass_spot` (798.45,1.9,-1.15); `handler_spot` (797.8,0,-2.9) yaw 20 (behind the box, facing the
lens/Milo); `handler_crouch` (802.2,0,-3.6) `handler_crouch_yaw` 50.2 (= facing the faucet); `faucet` tip
(804.6,3.62,-1.6) (aim both pistols here), `sink`; `calendar` (799.4,5.55,-6.44) 2.5x3.4; `chair_tipped_head`
(800.4,0.55,-4.78) (where Milo's head lands after the tip); `bulb_pivot`, `window`.

| cam | beat | frame |
|---|---|---|
| `establish` | S07 b1 | joists + bulb + OHIO calendar (y ~350) + empty chair + box: dead still |
| `mustache_close` | S07 b2 | Milo face ~380 px at y ~830, OHIO calendar big right above his head |
| `glass_set` | S07 b3 | box level: glass on the box low-left, handler behind the box (face ~y 400), Milo's arm at right |
| `choke_close` | S08 b1-b2 | Milo face ~470 px at y ~780 (calendar top behind) |
| `action_wide` | S08 b3-b4 FINAL FREEZE | from beside the sink wall: Milo tipped on the floor left (face ~y 920, ~190 px/unit), handler crouched centre (face ~y 690, ~280 px/unit) aiming right at the faucet + drip (x ~900, y ~950); basin fills the lower right |
| `faucet_close` | S08 b4 insert | spout + drop + rusty basin + knobs, centred |

```python
import set_safehouse as S, toon
k = S.ss(t_kick, t_kick + 0.35, t)                       # chair tip progress
items = S.basement_items(t, chair_tip=k)
M = S.chair_seat_matrix(k)                               # seat pose for Milo (pitch -82*k with the chair)
fr = {'cam': S.CAMS['action_wide'], 'items': items + milo + handler, **S.basement_look()}
```
Caveats: in `action_wide` Milo's tipped face is the far subject: keep him chest-up, nothing in x 800..802 z -5..-2.
No front wall in the basement (all cams look -Z or at the sink wall).
