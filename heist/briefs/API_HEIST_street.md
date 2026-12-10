# API: set_heist.py (S01-S04): GAMER CORNER, JEWELRY STORE (night facade + showroom), NIGHT STREET, BACK LOT

Low-poly, flat-shaded faceted geometry merged per colour (`set_court.Kit`) in chunks with bounding spheres; pass the
frame cam and off-screen chunks are culled. Every CAM renders the set alone at 1080x1920 in 0.16-0.34 s (all looks,
`tests/heist_set/timing.py`). No brands: the ONLY sign text is "JEWELRY"; fast-food building, screen, posters,
cans, shops are text/logo free. Sheet: `tests/heist_set/views.png` (magenta ticks = caption band). Re-render:
`python3 tests/heist_set/lookdev.py [--full] [--bare] [name ...]`. Stand-ins: toon `milo_hoodie` (gamer),
`milo_black` (robber). The 4 places live at different world offsets (never share a frame): gamer x -400, store x 0,
street x +400, lot x +800; all landmarks/cams below are WORLD coords.

## Functions (pass the SAME t to items and look)
| function | notes |
|---|---|
| `gamer_items(t, cam=None)` / `gamer_look(t)` | dark purple bedroom corner: huge monitor (generic neon-city game + minimap, 2 hollow HUD stars, no text), side screen, RGB keyboard, magenta LED desk edge + ceiling cove, gaming chair (black/magenta), energy-can tower + crushed cans on the floor, posters (planet, swords, racer, gamepad, palm), night window, bed. Look: cyan screen key (from the monitor toward +Z) + magenta ambient, slight flicker. |
| `store_items(t, cam=None, door=0, alarm=0, hero_case=True, sale=True, beacon=True)` | ONE place for the exterior and the interior (glass reads both ways). `door` 0..1 kick swing (inward, ~100 deg at 1). `alarm` 0..1 = rotating red beacon: 2 additive beams sweep 1.25 rev/s + red washes where they hit walls/floor + back-wall pulse. `hero_case`/`sale`/`beacon` = MY stand-ins (plain glass case, red round sale table with 6 plastic watches, grey beacon mount): pass False when props_hx supplies them. |
| `store_look(mode, t, alarm=1)` | `'inside'` bright white/teal showroom (ambient .7, key from the back so faces looking -Z are lit), `'alarm'` same + red pulsing key/ambient (`alarm_k(t)`), `'outside'` night street, key = store glow travelling +Z (lights the robber facing the door). |
| `door_k(t, t_kick)` -> 0..1.05 | 0.1 s snap, overshoot, bounce off the stop, settle 0.93. `door_open(k)` = the leaf items alone (quantised 1/60, cached). |
| `alarm_k(t)` | 0..1 beacon pulse (sync shake/flash overlays). |
| `street_items(t, cam=None)` / `street_look(t)` | 180-unit night sidewalk: text-free shopfronts (lit goods windows / roll-down shutters, striped awnings, lit upper windows), lamps every 24, trees, hydrants, bins at the wall; road + far facade. Key from the cam side (+X+Z) so the runner's front reads. |
| `run_pt(s)` / `run_cam(s, fov=46)` | point / tracking cam at s 0..1 along the run (x 330 -> 470, z 3.4, running +X = yaw 90). Cam sits ahead-right: runner's front 3/4. |
| `lot_items(t, cam=None, dumpster=True, bush=True, spot=0)` / `lot_look('night'\|'spot', t)` | fast-food BACK: red lower / yellow upper walls with red stripes (no name/logo), steel back door + caged lamp, lit drive-thru window with ledge + red canopy, speaker post, lane arrows, crates/drum/bags/pallet, wood fence, grass island with curb, street lamp, open sky above (neighbour silhouettes far back). `dumpster`/`bush` = my stand-ins (False when props_hx supplies them). `spot` 0..1 = white ground pool at the bush (props draws the heli + cone); `'spot'` look dims ambient so the cone pops. |

## Landmarks `HEIST` (Y up, avatar 5.3)
- Gamer: `gamer_seat` (-400,0,-0.4) yaw 180 (faces the monitor), `toon.sit(pose, seat_y=HEIST['gamer_seat_y'])` (1.95)
  -> head ~ (-400, 4.27, -0.3); `gamer_eyes` ~(-400,4.32,-0.55); `controller_hands` (-400,3.2,-1.7) ->
  `controller_drop` floor (-399.85,0.05,-2.0); `monitor` centre (-400,4.75,-5.3); `desk_y` 2.75.
- Store (x -12..12, z -14 back .. 10 glass front, ceiling 11; sidewalk z 10.4..17 top y 0.35, road z 17..31):
  `store_door` (0,0,10) 3.6 x 7.6, `door_hinge` (1.8,0,10); `store_kick_stand` (0.35,0.35,12.4) `kick_yaw` 180,
  `kick_contact` (-1,1.9,10.1) (sole hits here -> start `door_k`). `hero_case` (0,0,-1.6) 5.2 x 2.2 (long axis X),
  base/velvet top 2.5, glass top 3.7, `hammer_hit` (0.35,3.72,-1.25); robber stands at `robber_case` (0,0,0.55)
  yaw 180. `sale_stand` (4.8,0,5.4) top 2.45; `alarm` ceiling mount (0,11,2.5); `exit` (0,0,11);
  `grab_path` case -> sale stand -> door -> sidewalk (0,0,12.5). Side cases x +-7 (along Z), back counter z -9.2,
  window busts x +-5.2/+-9 z 8.6, round dome case (-5.6,0,3.8).
- Street: `run_path` [(330,0.35,3.4), (470,0.35,3.4)], `run_yaw` 90.
- Lot (back wall z -4 faces +Z): `dumpster` (794.4,0,-1.7) 5.4 x 3.6 x 3.2 against the wall, `dumpster_hide`
  (798.2,0,0.9), `back_door` (789,0,-4), `drive_thru` (805.2,3.8,-4), `waddle_path` (5 pts, ends at the bush),
  `bush` (802.6,0.35,7.2) = HIS FEET on the grass island, `bush_yaw` 180 (faces the building: butt -> +Z = cam side),
  `butt` (802.6,1.9,8.05), `spot_target` (802.6,1.75,7.8), `heli_anchor` (800.6,14,-8.8) (y ~330 px in
  `spot_wide`), `lamp_lot`.

## CAMS (subjects in y 200-1080 at the stand-in poses)
| cam | beat | frame |
|---|---|---|
| `gamer_eyes` | S01 b1 | head ~760 px tall, centre (522,442) (1080x1920 px), chair magenta edge behind; hands/controller fall through the lower frame |
| `gamer_wide` | spare | 3/4 behind: monitor game, desk, can tower, chair |
| `door_kick` | S01 b2 | LOW 3/4 from the left sidewalk, fov 68: full "JEWELRY" sign top, door + bright interior, robber head ~y 955 |
| `store_ext` | spare | across-street: sign, door, windows, upper storey |
| `case_close` | S02 b1-b2 | from behind the hero case: glass + velvet foreground, robber head ~310 px at (763,663), street through the front glass |
| `bonk_close` | S02 b3 | head ~680 px, centre (566,717), forehead ~y 450; front windows behind |
| `grab_run` | S02 b4 | back-left looking at the exit: case foreground, sale stand + open door right (use alarm 1) |
| `store_wide` | spare / alarm | showroom wide, beacon + sweep reads best here |
| `street_run` = `run_cam(0.5)` | S03 b1 | runner head (338,649), shopfronts behind; HUD area top-right is plain wall |
| `backlot_wide` | S03 b2 | dumpster left, door, drive-thru, grass island + bush front right, robber ~y 790 |
| `bush_close` | S03 b3 | from behind/right, low: butt + bush big, building behind |
| `spot_wide` | S04 b1 | low wide: bush/robber ~y 960, building, big open sky; heli at `heli_anchor` ~y 330 |

Caveats: `door_open` swings INTO the store; at door > 0.6 the leaf covers the left window display from inside.
Interior cams also see the street through the glass (no separate backdrop needed). Hero case/sale/beacon/dumpster/
bush stand-ins are simple; props_hx versions replace them at the same landmarks.
