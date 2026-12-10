# API NOTES — director's digest of the phase-1 hand-offs ("The Fog Horn")

Root `/home/user/xolefray/fog_horn`. Read the module docstrings for full detail; this is the short version + gotchas.

## Sheets to OPEN before staging (Read tool)
tests/cast/lineup.png, tests/cast/faces.png, tests/cast/horror.png, tests/cast/night.png,
tests/harbor/harbor_views.png, tests/harbor/fog_wall.png, tests/harbor/lamps.png,
tests/bridge/bridge_views.png, tests/bridge/bridge_angles.png, tests/bridge/fx.png, tests/bridge/story.png,
tests/props/props_sheet.png, tests/props/held.png.

## Looks
`world.look('overcast'|'flashback'|'night', center=feet, radius=..)` -> set_harbor.harbor_look. Extra kw
`fog_k=0.55` thins distance fog (aerials). At night put `'fill': 0.6-1.0` in character poses (emit: slight bloom).
('night' now means the Fog Horn night; the kit's old night is 'night_kit'.)

## Cast (cast.py, styles) and avatar keys
eli, marcus, toby (0.68 scale, big head), mom, vance_keeper (no left arm), caleb, tessa, halvorsen, baker1, baker2.
Mimic styles are wet/pale/barefoot already; add pose `soak=1` + `wet=True` for Caleb in S11 (he is a mimic).
New pose keys: head_roll (deg, + toward 'r'), neck (0..9), jaw (0..1), limb_stretch, barefoot, no_arm_l, fill,
blink_white, soak. head_center/head_top/head_peak follow roll + neck: measure faces with them (or probe.face_px).
New faces: dread, gasp, panic_furrow, flat_serious, void, uncanny_grin (never blinks), deadpan_smile, cry_open,
tilt_smile, blank_stare, relieved_smile. Kit faces still exist (yell, shocked, panic, relieved, determined, scream...).
Held props from props_fog: `import props_fog` first; prop_r = {'name': 'red_flashlight', 'rot': (0,90,0), 'on': 1}
(arm hanging) or rot (0,0,180) with arm_r=(90,0) (arm forward); rifle: arm_r=(90,0), rot (0,0,180).

## horror.py
mimic_pose(base, t, phase, tilt=45): stiff 0.5 Hz walk; move pos at MIMIC_SPEED (0.9 u/s) yourself.
tessa_transform(base, k): .08-.15 head snaps upright + void face; .2-.8 neck 0->9 (head above a 7.2 lamp); .8-1 jaw.
jitter_run(tessa_transform(b,1), t): 3.2 Hz twitch charge, move at JITTER_SPEED (12 u/s).
run_pose(base, t): 1.9 Hz sprint, move at RUN_SPEED (10 u/s). Both auto-ground.
pale_hand_items(start, end, k, t): jointed pale arm; k>=0.85 clamps. Supine Marcus: end =
  A._pt(A.foot_matrix(st, pose, 'r'), 0, 1.1, 0) (aim at the shin; it clips the shoe near k .85-.95: keep the
  camera so the shoe is not the focus, or end k at 1.0 fast).
drips_items(style, pose, t). hug_waist(toby_pose, eli_pose, lean=0..1) -> Toby pose. hold_back(mom_base,
  child_pose) -> Mom pose; child = horror.STRAIN_POSE + face 'cry_open'. aim_rifle(base, down=35). point_up(base).
GOTCHA fake-Toby close-up: with Toby hugging, his upturned face points at Eli's head, so Eli blocks a normal camera.
  The working frame is Eli's POV (Eli not rendered or only his jacket edge), hug lean=1, head_roll 90,
  head_pitch ~ -45 (see "fake toby POV" tile in tests/cast/horror.png). Toby's big head at roll 90 overhangs the
  shoulder: frame so it reads as a deliberate wrong angle.

## set_harbor.py (causeway, z 20..420)
causeway_items(z0, z1, lamps_dead_from=None, t, wet=True, cam=None): build only the z range you see; pass cam.
Lamps every 8 at alternating sides, z 28..412 (lamp_z_list(), lamp_side(z), lamp_bulb(z) bulb y 6.55).
  lamps_dead_from = z: every lamp at z >= value is off. One-by-one toward camera: 420 - 8*n_dead.
  lamp_snap_items(z_or_xyz, t): flash 0.2 s, sparks gone by 0.8 s. Dead far lamps read poorly in overcast: kill the
  NEAREST 4-6 lamps on screen for the beat.
water_items(cam, t), haze_items(cam, t, density) (thin; never over a face), cages_items(t).
fog_wall_items(z_front, t, x_half=40, dense=1.0, tint): lit by the look. A figure is clear with feet before
  z_front-0.3, a pale ghost at +1.2..2, gone beyond +3.5. FOG_Z suggestions: s02 436, s07 388, s10 236, s12 60, s13 26.
HARBOR: trap_spot (-0.9,0,407.5) Eli yaw 180 (faces town), marcus_spot (1.7,0,410) yaw 200, rope_toss, cage_drop,
  run_start z398, mimic_line (4 spots z~386-388: walk them from z_front+3 to z_front-1), run_mid (0,0,220),
  tessa_spot, caleb_spot, bridge_approach z30, far_end. Run lanes x -1.3 (Eli), +1.3 (Marcus).
CAMS: aerial_far (boys tiny ~60 px: it is the establishing shot, ok), trap_medium, track_run, pov_back, mimic_wide,
  side_run; moving cams track_run_cam(z), pov_back_cam(z), side_run_cam(z).
Weak: the aerial fog wall top is cut by the frame and looks like a pleated curtain; lamps near the lens crowd the
  top corners in trap_medium (move the camera a little so no lamp head sits in the caption band).

## set_bridge.py (drawbridge hinged z=0, tower, plaza z<0)
bridge_items(angle 0..90, t, fire, spot, alarm, cam): pass cam to cull. bridge_lip(angle), bridge_deck_m(angle),
  deck_point(angle, x, d, up=0) (stand people upright on the tilted deck).
tower_items(t, horn 0..1, alarm, cab_light, cam); horn_m(t,horn), horn_mouth(t,horn). Horn blast is subtle in
  stills: ADD CAMERA SHAKE on horn1/horn2/horn3.
lever_items(k), lever_grip(k): a cheat set, render it ALONE (no tower/plaza) with CAMS['lever_close'].
plaza_items(t, cam); fire_glow_items(t, k, z=fog front); alarm_pulse(t).
BRIDGE: lip_down (0,0,19.2), eli_land (0.6,0,-6) (lie_back yaw 0), toby_wait (-1.6,0,-23) + mom_spot behind it
  (hold_back), tower_rail (6.75,13.9,-4.6) yaw -90 (aim_rifle), cab, house_front + family_spots [mom, eli, toby],
  hinge, yellow_line z -2.6, barrier z -22, horn_mouth, cannon_l/cannon_r. Yaws in BRIDGE['yaw'].
CAMS (13): horn_low, bridge_wide, fire_wide, gears_close, plaza_high, barrier_medium, rail_up, lip_side, family,
  lip_close (S05 Caleb), flash_wide (S05 b2), deck_rise (S12 b2), lever_close.
Weak: fire reads as puffy clouds and is hidden by the gantry from the plaza: use fire_wide for S01 b3 and
  fire_glow_items for S13 b4. Chains cross Vance's balcony at head height with the leaf DOWN (S14 has it UP: ok).
  spot=0 in horn_low. The S06 flashlight in barrier_medium is ~80 px: push in for the closer cut (>= 120 px).
  deck_rise and lip_close are ~0.9 s/frame: cull what you can.

## props_fog.py
crab_cage(open), rope_coil, red_flashlight(on, beam), rifle, lever(k), trap_crate. Origins bottom centre, held
props at the grip with +Y along the barrel/lens.

## Performance
Budget 0.9 s/frame. Pass cam to every set builder; build only the causeway z range the camera sees.
