# API: set_apt.py (S01, S03-S06): BEDROOM, BATHROOM VANITY, LIVING ROOM (low beam ceiling)
Low-poly, flat-shaded, merged per colour (`set_court.Kit`, cached per place). Bright daylight, butter-yellow living
room, lavender bedroom, mint bathroom. No brands; only text is the "7:00" alarm clock. Every CAM renders the set alone
at 1080x1920 in 0.18-0.24 s warm (first call of a place ~0.3-0.4 s: kit build + textures).
Sheet `tests/apt/views.png`; re-render `python3 tests/apt/lookdev.py [--full] [--bare] [--t=0.3] [cam ...]` (prints
landmark pixels). Sheet stand-ins (NOT mine): silver cone = cowlick, grey box = concrete, grey cylinders = bolts,
brown disc = sag stain, white boxes = toilet, green box = permit sticker, diplomat/worker1/p3 = landlord/inspector/
neighbour. props_hr supplies the real ones at my landmarks. (Lookdev falls back to heist/toon.py if toon.py is mid-edit.)

## Functions (all `items(t, cam=None, ...)` return fresh lists; `cam` accepted for symmetry, rooms are tiny)
| function | notes |
|---|---|
| `bed_items(t, cam=None, blanket=True)` / `bed_look(t)` | bedroom at x -200: bed (headboard, white mattress, pillow), yellow/orange blanket that hides a SITTING Milo's legs (`blanket=False` to tuck him in yourself), teal nightstand + glowing lamp + red "7:00" clock, window with morning sky + pink curtains, additive sunbeam + drifting dust motes. Warm key, faces front-lit. |
| `bath_items(t, cam=None)` / `bath_look(t)` | bathroom at x +200: mirror wall in plane z 0 with a real OPENING (white frame both sides), vanity (teal cabinet, white counter top y 3.05, basin, chrome faucet), pink toothbrush cup (2 brushes) left, soap right, yellow shower curtain on the back wall, towels. Glare streaks on the camera side of the mirror. |
| `living_items(t, cam=None, tilt=0.0, hole=0, door=0.0)` / `living_look(t, center=None, radius=22)` | living room at origin. `tilt` = degrees the whole room rolls about Z through `tilt_pivot` (BOOM: 2-4 deg, ease back or hold). `hole` 1 = ceiling hole open: jagged drywall teeth, wood/insulation shaft, lit upstairs bathroom tiles, glow + falling dust, plaster debris on the floor (ring r<1.2 around `toilet_spot` kept clear). `door` 0..1 swings the teal hallway door open (into the room, hinge at x 1.75). TV screen cycles, window sunbeams breathe. |
| `tilt_m(deg)` / `tilt_items(items, deg)` | the matrix the room uses; ALWAYS run your actors/props in the living room through `tilt_items(items, tilt)` with the same tilt so they stay glued to the floor/beam. |

## Layout (Y up, floor 0, yaw 0 faces +Z = toward every cam; no front walls)
LIVING: x -9..9, back wall z -5, open to z 32. Drywall ceiling underside y 7.15. HERO BEAM along X at z 0 (width
0.9, underside **6.4**, dark wood, corbels at the walls); one smaller joist behind at z -3.6. Couch (coral) x -6.1..
-1.9 at z -2.9 facing +Z; window above it on the back wall; hallway door x 1.75..3.95 (h 6.15) on the back wall with
a short lit hallway behind; TV stand x ~6.2 back-right; rug under Milo/couch. Ceiling hole rect x -3.75..-1.2,
z 0.7..3.0 (in FRONT of the beam so cams see it); upstairs floor top y 8.1.
BEDROOM origin (-200,0,0): bed x -2.6..1.4, headboard at z -5. BATH origin (200,0,0): mirror opening x 197.7..202.3,
y 3.2..7.9 in plane z 0; room on +Z.

## Landmarks `APT`
`bed_sit` (-200.6,0,-2.75) yaw 0, `bed_seat_y` 1.95 -> `toon.sit(pose, seat_y=1.95)` (head ~y 4.30); `pillow`,
`nightstand`, `bed_window`. `mirror_spot` (200,0,2.9) yaw **180** (faces the mirror = the cam), `mirror_rect`,
`sink` (200,3.55,1.05), `counter_y` 3.05, `toothbrush_cup`.
`beam_spot` (0,0,0) yaw 0 = Milo's feet (standing head centre y 4.72, head top 5.41): cowlick tip must reach
`beam_underside_y` 6.4 -> `spike_tip` (0,6.4,0.2); `bolt_zone` centre (0,6.7,0) x -0.45..0.45 (4 bolts up into the
beam). `sag_spot` (0.5,7.15,1.45) r `sag_radius` 1.5 (ceiling plane, just in front of the beam; landlord nudges Milo
so the tip touches). `hole_spot` = `toilet_spot` (-2.475,0,1.85) yaw 15 (neighbour lands beside Milo, in front of
the couch), `hole_rect`, `hole_top_y`. `couch` (-4,1.6,-2.6), `couch_seat_y` 1.85. `door` (2.85,0,-5), `door_in`
(2.85,0,-3.8), `door_out` (2.85,0,-8) (landlord exit path). `landlord_spot` (2.1,0,1.0) yaw -115, `inspector_spot`
(2.0,0,1.3) yaw -110, `chute_spot` (1.6,0,1.8) (concrete chute comes from front-right), `tv`, `tilt_pivot`.

## CAMS
| cam | beat | frame (pixel y at 1080x1920) |
|---|---|---|
| `bed_close` | S01 b1 | 3/4 front-left: sitting face ~y 800 (~300 px), spike tip ~y 230, window + lamp + clock behind right |
| `bed_wide` | spare | whole bed + window |
| `mirror` | S01 b2-b3 | from BEHIND the mirror plane: face ~y 760 (~330 px), spike tip ~y 190, raised hand space right, sink + faucet bottom, shower curtain behind |
| `living_wide` | S03 b2-b3 | Milo full body centre (face y 478, spike tip 224, feet 1147), couch left, door right, beam + sag top |
| `sag_up` | S03 b2 | low, looking up: sag ~(592,683), beam diagonal, Milo/landlord heads low |
| `feet_close` | S03 b4 | shins y ~550, concrete block y ~600-1030, couch behind; chute enters top-right |
| `beam_close` | S03 b5 | 3/4 low: beam + bolts y 300-650, spike, face ~y 1000 |
| `squint_close` | S04 b1 | face ~y 860 (~330 px), whole spike (tip ~y 170) + beam above |
| `hole_drop` | S04 b4 | low looking up: ragged hole top-left, toilet lands lower-left, Milo right, beam across |
| `inspector_two` | S05 b1-b3 | Milo face (246,690) left, inspector (808,685) right, door between |
| `final_pull` | S05 b4 / S06 b2 | wide: couch + toilet left, Milo centre (face y 510, feet 1006), open door right, hole + beam top |
| `eyes_tight` | S06 b3 | end of the slow zoom: eyes ~y 760, sticker ~y 1000, spike + bolts to the top edge |
Re-aim any close cam on the REAL head (`toon.head_center`) once the cowlick rig is final.
Caveat: the hole teeth/debris only exist with `hole=1`; with `hole=0` a flush plug fills it (props_hr's drywall
burst can cover the switch). Sag patch, toilet, concrete, bolts, sticker, chute are props_hr's.
