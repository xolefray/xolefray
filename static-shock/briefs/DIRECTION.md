# DIRECTION — shot by shot ("Why do I keep getting shocked when I touch metal?")

Times come from `timing.CUT` / `timing.CUE` (see audio/SHOTLIST.md). Beat cue = `sNN_bK` (first word of the quote).
Sound cues `fx_*`, word cues `w_*`. Captions are LOWER-middle (y 1105-1330): faces and action in y 200-1080.
Pace: hard cut on every beat; inside a beat > 2.5 s add a zoom punch or a cut on a sound cue. Stiff, snappy poses
(3-4 frame snaps with a small overshoot), then holds. Camera shake on every impact (2-4 frames, 10-25 px).
Hero = Milo (toon `milo`), deadpan-manic.
WORLD UPDATE: ALL street shots use the downtown `set_city.py` (NOT set_town): office door + brass knob =
CITY['door'/'doorknob'/'door_stand'], the pole = CITY['pole'/'pole_stand'/'pole_hit'], the bolt target =
CITY['transformer'], the hedge = CITY['hedge'/'hedge_hit'], van = CITY['van_from'/'van_stop'/'swat'], Milo's home
(fire) = CITY['home'] + set_city.HOME_WINDOWS, lit city wave = set_city.city_wave(k). Day = city_items('day'),
blackout = city_items('blackout') under look('night'), lights on = city_items('night'). Brows carry the jokes: 'angry' (\ /), 'worried' (/ \), excited, smug grin.

## ACT A (shots_a.py): S01-S03 — day street -> blackout
S01 b1 "You touch a doorknob" — FRAME 0 MUST ALREADY BE INTERESTING: close medium on Milo at his red front door
  (town lot x=0, house front z=-12), his hand reaching the brass doorknob, a small crackle arc already jumping
  between knob and fingertip on frame 0 (fx_ cue at 0). Camera slightly low, Milo's face >= 260 px, y 380-640.
S01 b2 "shocked" — ON the zap cue: hard cut / punch to a medium where his body flips to the X-RAY SKELETON
  (fx_ss.xray_items) flickering against a white/cyan flash, hair spikes straight up (spike_hair), screen shake.
  Flicker skeleton <-> normal every 2-3 frames for ~1 s, the skeleton winning on "skeleton" and "flashes".
  End the beat on normal Milo, spiked hair, smoking slightly, eyes wide (shocked).
S02 b1 "So you, being a semigenius" — snap-zoom (whoosh cue) onto Milo's face, ANGRY brows (\ /), face >= 420 px,
  spiked hair still up. Hold dead still for the word "semigenius" with a tiny push.
S02 b2 "slap a metal pole" — outside on the sidewalk: a steel streetlight (props_ss 'streetlight' or the town
  lamp post) beside him; stiff wind-up (both arms back, 4-5 frames), then BOTH palms slap the pole ON the clang
  cue: pole vibrates (small sway), arcs crawl up it, shake. Milo + full pole top visible, Milo face >= 150 px.
S03 b1 "A bolt of lightning" — wide street: a HUGE chunky cyan bolt (fx_ss.bolt) shoots from his hands across the
  road to the far side (towards the far-row houses / a transformer), branches, flash on the whole frame.
  The bolt must cross the frame big (diagonal across y 300-1000).
S03 b2 "kills power" — the whole block's lights die ON the transformer-explosion cue: sky drops from day to a dark
  blackout blue over 4-6 frames (world.look blend 'day' -> 'night'), windows dark (town_items(time='day') under the
  night look), a spark puff at the far end. Wide, Milo small but readable centre, silhouettes against dark blue.
S03 b3 "A cop grabs you" — medium, night: the `cop` grabs Milo's shoulder from the side (enter 4 frames before the
  grab cue). ON the grab: the cop goes STIFF AS A BOARD (straight body, arms rigid, xray flicker on the cop for
  3-4 frames, hat pops up), Milo deadpan.
S03 b4 "launched into a bush" — the cop flies off stiff like a plank, rotating, in an arc across the frame and
  crashes into the town hedge ON the bush cue (leaf burst, hedge shakes, his stiff legs sticking out).
  Payoff hold >= 0.5 s on the legs sticking out of the hedge.

## ACT B (shots_b.py): S04-S06 — SWAT, the power-plant idea, socks
S04 b1 "SWAT pulls up in rubber suits" — night street (blackout), headlights: the SWAT van (props_ss 'van')
  screeches in (stop on the tyre cue), rear doors open, four yellow rubber-suited SWAT (`swat1`-`swat4`) hop out
  in a stiff line and aim/brace. Stagger them in depth (never 4 side by side), van big behind.
S04 b2 "You raise your hands" — Milo raises both hands stiffly (surrender pose, 4 frames), then ON the sizzle cue
  tiny sparks/bolts jump from his fingertips straight into the van: the van goes CHARRED black (charred 0->1 over
  6 frames), cartoon smoke puffs, light bar dies, alarm dying. SWAT flinch. Show Milo + van in one frame
  (Milo foreground left, van mid right).
S04 b3 "Fuck." — close-up of Milo, WORRIED brows (/ \), dead still, face >= 420 px. Smoke drifting behind.
S05 b1 "Wait — I know" — on the record-scratch cue: same close-up framing, brows snap to EXCITED / grin, eyes
  wide (a bright flat backdrop or the night street), small zoom punch.
S05 b2 "You get hired as the city's power plant" — POWER STATION (set_ss), wide: Milo (`milo_socks`) stands on the
  shag rug in front of the copper cable, hall around him.
S05 b3 "Wool socks, shag rug" — low FEET cam: thick white socks shuffling furiously on the rug (feet a blur of
  small fast steps), little static sparks crackling up from the rug. Socks big (>= 300 px wide each).
S05 b4 "touch a wire — boom" — medium/touch cam: his finger taps the copper tip ON the BOOM cue: huge flash,
  bolt up the cable, shake, shockwave.
S05 b5 "Free electricity for everyone" — the town at NIGHT seen from above / along the street: every window
  lights up gold in a fast wave (town_items(time='night'), lamp posts on) — the city glowing.
S05 b6 "Genius." — Milo medium on the rug, smug grin, socks on, sparkle (ding cue).
S06 b1 "Wait, fuck — the socks disintegrate in ten seconds" — camera tilts down to his feet: the socks crumble
  (props_ss 'wool_sock' dissolve / 'sock_dust' piles appear) ON the sad-poof cue; then bare feet / dust piles,
  grey smoke wisps. Worried brows in a quick cut up to his face if time allows.
S06 b2 "Perfect. More friction means more voltage" — cut back to his face: WIDE blocky grin, eyes narrowed,
  slow push-in under the synth riser, cyan glint in the eyes; big (>= 420 px).

## ACT C (shots_c.py): S07-S09 — the year of shuffling, the BOOM, the ending
S07 b1 "So you put carpet on a treadmill" — LIVING ROOM (set_ss) wide: the carpeted treadmill centre, belt running.
S07 b2 "wrap yourself in twelve fleece blankets" — the COCOON (props_ss 'cocoon') on the treadmill, Milo's face in
  the gap (cocoon_face_m), shuffling, blue sparks crackling off it (fx_ss.arcs/sparks). Face readable >= 150 px.
S07 b3 "and shuffle for a fucking year" — TIMELAPSE: calendar pages flying off (calendar_items, fast), window light
  cycling day/night fast, cocoon nonstop, sparks. Calendar and cocoon both in frame.
S07 b4 "Your house catches fire?" — EXTERIOR: Milo's sky-blue house (town lot x=0) with flames pouring out of
  the windows (fx_ss.house_fire), smoke column, while blue sparks still flash inside a window. Fire roar cue.
S07 b5 "Good — drier air." — back inside: the cocoon still shuffling, deadpan face, orange fire glow at the
  window (living_items fire=1), smoke under the ceiling.
S08 b1 "One year later, global blackout" — dark night city wide (town, all dark, night sky with stars), silent-ish.
S08 b2 "They wheel you out in a glass box" — SUBSTATION (set_ss): two hazmat workers (`hazmat1`, `hazmat2`) wheel
  the glowing, VIBRATING glass box (props_ss 'glass_box', glow 1, shake) up to the terminal. Box big in frame.
S08 b3 "You tap the wire with one pinky" — close: one finger pokes out through the hole (a small skin block from
  glass_hole) and creeps to the terminal tip. Rumble builds: shake grows.
S08 b4 "BOOM" — ON the BOOM cue: blinding flash, heavy screen shake, giant bolt blasting straight UP into the sky.
S08 b5 "Lightning hits the moon and powers Earth for a thousand years" — SPACE (fx_ss.space_items): the beam leaves
  Earth, hits the moon ON the moon cue, ricochets; then Earth's night side lights up. Big, centred, y 250-1050.
S09 b1 "Every phone on the planet explodes from overcharging" — rapid montage, a new setup every ~0.5-0.7 s on the
  pop cues: townspeople (teacher, blondie, stu*, grandma, neighbor) each holding a phone that explodes
  (props_ss 'phone_boom' + fx_ss.explode) and dropping it, startled faces. 3-4 setups.
S09 b2 "You're floating six feet off the ground" — Milo (normal `milo`, spiked hair) hovering stiffly ~1.8 units
  above the street, glowing blue (fx_ss.aura), shadow on the ground below, arms at sides. Day or dusk town.
S09 b3 "Fucking genius." — push into a medium-close of the floating Milo, deadpan smile; this becomes the FINAL
  FREEZE (cue `freeze`): face >= 400 px, whole head + aura in frame, feet/shadow optional. Crowd cheer cue.
