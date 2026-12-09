# API_NOTES — director's digest (static-shock). Read the module docstrings for full detail.

## Characters: toon.py (THE rig; never avatar.py / cast.py)
- `toon.avatar_items(style, pose)`, `head_center`, `head_top`, `hand_matrix(style,pose,'r'|'l')`, `foot_matrix`,
  `part_matrices(style,pose)`. Pose keys as avatar.py + `elbow_l/r`, `knee_l/r`. Height ~5.3 to hair top.
- Styles: milo, milo_socks, cop, swat1-4 (swat2 biggest), hazmat1 (white), hazmat2 (lime), p1-p8 (p3 old man,
  p4 old woman, p5 kid). Expressions: neutral angry worried excited smug shocked deadpan happy sad scream
  eyes_shut talk; + mouth, blink, look.
- Pose helpers: walk run flail wave shrug float_idle float_pose freeze plank sit tip_over carry_plank surrender
  slap_forward push_cart point_at hold_phone hide_face crouch lie_back clap arms_crossed hug_front hoist_overhead.
  Stiff cop mid-air: `plank({'face':'shocked'}, pitch=-60, center=(x,y,z))`.
- Faces are SMALL painted features: keep the face >= 200 px tall whenever an expression is the joke.
- Sheets: tests/cast/toon_lineup.png, toon_faces.png, toon_poses.png.

## FX: fx_ss.py (tests/fx/*.png)
- bolt(a,b,t,seed,width,...) re-jags every 1/15 s; width 0.3 street bolt, 0.5 the BOOM, 0.09 finger bolts.
- arcs(pos,t), sparks(pos,t_since,dir=...,speed=10-12), puff, explode, shockwave, flames, aura(style,pose,t).
- Skeleton: on flash frames draw `xray_items('milo', pose, 1, t)` INSTEAD of toon.avatar_items (alternate frames
  for flicker); front / 3-4 view reads best. Pale on bright day: add a cyan-white flash (overlay/look) on hits.
- Spiked hair: `st = spiked_style('milo'); toon.avatar_items(st, pose) + spike_hair('milo', pose)`; with xray use
  xray_items(st, ...) + spike_hair. xray drops held props.
- house_fire(t, k, windows=[(xyz,(w,h)), ...], roof=(a,b)) -> use set_city.HOME_WINDOWS (+ a roof edge from
  CITY['home_roof']); untested on the city home: check it first.
- space_items(t, beam, bounce) + SPACE, CAMS['space_wide'|'space_close'|'space_earth'], SPACE_LOOK. In space_wide
  Earth's lower half hits the caption band: nudge the camera so Earth sits in y 300-1080.

## Sets
- set_city.py (tests/city/views.png): city_items('day'|'night'|'blackout') cached; city_wave(k) for the lights-on
  wave; city_items_near(center,r,time) cull; city_car(...). CITY landmarks + CITY['yaw']; CAMS door_close,
  door_medium, pole, street_wide, hedge, van, van_wide, skyline_night, aerial, home. Recipes in its docstring.
  Known: street_wide has Milo tiny (80 px) -> make your own closer bolt framing; pole / door_close cams put the
  body in the caption band (fine: legs only) — keep hands doing the action above y 1080.
- set_ss.py (tests/sets/*.png): power_items(t) + POWER, POWER_CAMS wide/medium/feet/touch, TOUCH_POSE (arm_r
  (72,20) lands on POWER['wire_tip']); substation_items(t, ground=True) + SUB (tap, cart_stop yaw 90, cart_start,
  workers x2), SUB_CAMS wide/medium/tap/low; living_items(t, fire, rate, month0) includes the calendar
  (do NOT add calendar_items too) + LIVING (tread yaw 32, calendar, window), LIVING_CAMS wide/medium/calendar.
  Looks: power_look(center,r), sub_look(...), living_look(fire, center, r). The treadmill console covers the
  cocoon's chest in living_medium. The pink faceted rug reads as crystals in the feet close-up: keep it smaller.
- props_ss.py (tests/props/sheet2.png, cocoon3.png): van (charred, doors_open; rot (180,0,0) in the city),
  glass_box (glow, shake) + glass_hole(pos,rot), sock_dust(k), wool_sock(dissolve), cocoon (shuffle=t) +
  cocoon_face_m(pos,yaw,t) (head centre incl. wobble), streetlight(lit), phone_boom(k) (origin = phone centre).
  Glass box at the substation: prop('glass_box', pos=SUB['cart_stop'], rot=(90,0,0)).

## Looks
world.look('day'|'night', center=feet, radius=..); set looks above; fx_ss.SPACE_LOOK. Blackout = city 'blackout'
under look('night'). Day -> blackout transition: world.blend(look('day'), look('night'), k) over 4-6 frames.

## Performance
City ~800 items, power ~1330 (rug tufts), substation ~870, living ~280, a person ~30. Renders 0.2-0.45 s.
