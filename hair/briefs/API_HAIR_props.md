# API_HAIR_props: props and FX (props_hr.py)

Sheet: `tests/props/hair_props.png`. Script: `python3 tests/props/hair_props_sheet.py [substring ...]` (with substrings ->
`hair_scratch.png`; the sheet's cowlick is a STAND-IN cone). Tiles render in under 0.1 s at 540x960. `import props_hr as HR`.
Every function returns engine items and is a pure function of its args: t = s since the event, k = 0..1, seeded RNG.
`m=` (4x4) overrides pos/rot; `scale` multiplies. Pass hand frames (`T.hand_upright`), world points and the COWLICK FRAME
(4x4 at the spike base on the forehead, +Y up the spike, +Z forward) in. Only text: HAIR FOR HIRE, $20, WELCOME, APPROVED,
RENT INCREASE, INSPECTION. No badge or bank name.
REUSE directly: `props_hx.claw_hammer/hammer_head_point/clang_fx/bonk_fx/sparkle_particles`, `props_leg.smartphone` (neighbour's
phone), `dust_puff/splinters/speed_lines`, `props_tw.impact_star/explosion`, `props_ch.slap_impact`, `fx_ss.puff/shockwave`.

## S01 bedroom / bathroom
| function | notes |
|---|---|
| `comb(hand_frame)` (or pos/rot/m) | Blue comb 1.25 long, flat in local XY: origin = grip, spine +X, teeth -Y. Rake: `@ rot_x(90)`. |
| `comb_snap(t, origin, yaw, scale, seed, floor)` | ON fx_s01_snap. t<0 = whole comb centred on origin (spine along world X rotated by yaw). Then the halves fly up-left / up-right spinning, plus blue chips and a white star (0.3 s). floor = landing height. |
| `hammer_shatter(t, hand_frame, origin=None, floor, dir)` | ON fx_s01_shatter. t<0 = `props_hx.claw_hammer`. From t=0 the handle stays in the hand and the head bursts into 18 steel shards, with a flash, star and sparks. Pass `origin` = the FIXED world impact point so the shards don't follow the swing. |
| `gleam_fx(t, p0, p1, dur=.3, size, cam)` | ON fx_s01_shing: a white glint sweeps p0 -> p1 (base -> tip), then a 4-point star pops at p1 (+0.45 s). Pass cam for the streak. |

## S02 business
| function | notes |
|---|---|
| `hair_sign(pos, rot, scale, m, stick=True)` | Cardboard 2.4 x 1.8, markered HAIR FOR HIRE, faces +Z. On a stake: origin = stake foot, sign centre at y 2.5. |
| `sedan(t, lift, wheel_off, pos, yaw, scale, axis='front', k_spin, bounce)` | Boxy silver sedan 11.6 x 4.6 x 4.4, nose +X, no badge, blank plate. lift = how high the nose rises in world units, pivoting on the rear axle (2.6 = 3 ft). axis='side' raises the -Z side instead. wheel_off: the front -Z wheel is gone (brake disc + studs). |
| `sedan_lift_point(pos, yaw, scale, lift, axis)` | World point under the front bumper (or the -Z rocker) where the spike pushes. Keep the spike tip on it. |
| `wheel_prop(pos, rot, scale, m, spare=False)` | Loose wheel, r 1.0, axis local Z. spare = skinny steel-rim spare. Lying flat: rot=(90,0,0). |
| `impact_wrench(hand_frame, t, rev)` | Red/black tool. Origin = grip, body +Y, socket +Z. rev spins the socket and shows a faint blur (fx_s02_wrench). |
| `atm_machine(k_pry, pos, yaw, scale, wall=True)` | Wall ATM, front +Z, pos = floor point at the wall face, unit y 1.6-4.6. Has a blue WELCOME screen, keypad, card slot with a green light, cash slot and a brick patch. k 0-.25: the panel pries open at the top seam. Then it falls forward and lands face-down on the floor, showing green cash stacks inside. |
| `atm_seam_point(pos, yaw, scale)` | World point of the top seam (y 4.25): jam the spike tip here. |
| `cash_fountain(t, origin, dir=(0,.6,1), n=40, floor, size, dur=1)` | ON fx_s02_cash: bills spray out over `dur` s, flutter down and rest on `floor`. Use origin ~(0, 2.8, 0.7) in ATM space. |
| `fridge(t, spin, pos, scale, wobble=1, balance=True)` | Giant white fridge 2.4 x 5 x 2.2, freezer on top, silver handles, magnets. balance: stands on its front-right bottom CORNER at pos (= spike tip), centre of mass straight above. spin = degrees about the vertical; t adds a teeter. balance=False: on its feet. |

## S03-S04 living room
| function | notes |
|---|---|
| `ceiling_sag(k, t, pos, size=4, yaw, drips=True, fall=6)` | Drywall patch bulging DOWN from pos (a point on the ceiling underside). k = sag depth (0.32*size at k=1); t adds a slow groan wobble. Faceted bands: white rim, dark-brown stain ring, tan centre, plus a flat stain halo and cracks. Brown drips fall `fall` units (set fall = ceiling height). |
| `bill_20(hand_frame, crumple, t, wave)` | Green "$20", 1.3 x 0.56, readable from both sides. Origin = bottom-edge centre in the fist; the bill sticks up +Y. crumple = faceted crinkle; wave flaps it with t (fx_s03_rustle). |
| `concrete_chute(t, src, dst, k, width, drop=2.2)` | Ribbed grey U-trough from src (high end) to a lip `drop` above dst (feet). Has an orange end hoop. k = pour (lumps slide down the trough and fall onto dst): ramp it ON fx_s03_splorch. |
| `concrete_block(k, pos, size=(2.4,1.3,2.0), yaw)` | pos = floor centre between the sneakers. k 0-.5 = a wet lumpy mound; .5-1 it firms into a crisp bevelled block with specks. Hold k=1 from S03 b4 on (top at size[1]). |
| `power_drill(hand_frame, t, rev)` + `drill_tip(hand_frame)` | Yellow/black drill. Origin = grip, body +Y, long bit +Z (tip 1.48). rev = spinning bit, blur and sparks. |
| `bolts(k_list, cowlick_frame, h=2.4, scale, dir=(0,.12,-1), ys=(.42,.58,.74,.9))` | 4 silver hex bolts (heads + washers) at local (+-0.08, ys*h). Each drives along `dir` (back into the beam: put the beam's front face just behind the upper spike). k per bolt: None = absent; 0..1 = spins in from 1.6 out; 1 = seated; k>1: (k-1) = s since seated, giving a white star + sparks for 0.35 s (one pop per bolt). Match h to the rig's spike height. |
| `drywall_burst(t, origin, size, floor, n=18, hole=True)` | ON fx_s04_crash: slabs and chunks blast DOWN from the ceiling point, tumble and land, with flash, star, dust puffs and a dust shower. Also draws `ceiling_hole(origin, 3.2*size)`; keep drawing the hole after the burst. |
| `toilet(pos, yaw, scale, lid=1, flush_t)` | Porcelain, front +Z, tank -Z, seat top at `TOILET_SEAT` 1.55. Sit with `T.sit({'pos': (x, 0, z + .2)}, seat_y=TOILET_SEAT)`. flush_t = water swirl (fx_s04_flush). Drop: animate pos. |

## S04 exterior
| function | notes |
|---|---|
| `dust_burst(t, origin, width=12, size=3, dir=(1,0,0))` | ON fx_s04_boom: a line of tan clouds along the building base (origin = base centre, width along dir), plus flying chips and a ground shock ring (~1.6 s). Add the building offset and a camera shake yourself. |

## S05-S06 inspector, landlord
| function | notes |
|---|---|
| `mallet(hand_frame)` + `mallet_head_point(hand_frame)` | Tiny steel mallet 0.75 long. Origin = grip, handle +Y, head axis X at y 0.68. |
| `ring_waves(t, origin, size, n=4, period=.14, life=.7, color)` | ON fx_s05_ping: concentric bell rings expand from origin, with a flash and twinkles. `ring_shake(t, amp=4, hz=22)` = vibration angle in degrees: apply it as rot_z at the spike base. |
| `approved_sticker(pos, rot, scale, m, t=None)` | Green 1.0 x 0.5 APPROVED + check mark, face +Z. t = s since the slap (squash pop). Reference only: the rig draws the face version. |
| `clipboard(pos, rot, scale, m, t_click)` | 0.9 x 1.2 board, white INSPECTION checklist, steel clip. t_click = clip snaps and a tiny star pops. |
| `rent_notice(k_slide, pocket_world, yaw, scale, pocket_color=None)` | Red RENT INCREASE sheet, 0.5 x 0.66. pocket_world = the pocket opening (a point plus yaw, or a 4x4 with +Z out of the chest). k 0 = 0.9 above; at 1 the top ~0.38 sticks out (fx_s06_slide). pocket_color = shirt colour: draws a pocket patch that hides the tucked part. |

Caveats: glows are additive and depth-tested. Quads (sign, bill, notice) are textured and drawn from both sides. The ATM panel lands face-down at
k=1. bolts/gleam/ring take the cowlick frame or points: none of them reads toon.py, so the cowlick work is not a blocker.
Items: cash_fountain ~80, drywall_burst ~90-150, dust_burst ~230 (puffs), the rest 4-60.
