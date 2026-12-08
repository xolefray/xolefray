# DIRECTION — shot by shot ("Why shouldn't you hold in a sneeze?")

Times come from `timing.CUT` / `timing.CUE` (see audio/SHOTLIST.md: every beat, word and sound cue). Beat cue =
`sNN_bK`, word cues `w_*`, sound cues `fx_sNN_*`. Captions are LOWER-middle (y 1105-1330): faces and action in
y 200-1080. Pace: hard cut on every beat; inside a beat > 2.5 s add a zoom punch or a cut on a sound cue. Stiff,
snappy poses (3-4 frame snaps with a small overshoot), then holds. Camera shake on every impact (2-4 frames,
10-25 px). Hero = Milo (toon `milo_black` in the church = black funeral suit; `milo` elsewhere), deadpan-manic;
his BROWS carry the jokes: confident/angry bars, worried (/ \), excited, wide unhinged grin.
Head gags use toon pose keys `head_scale` and `head_tint`; helpers nose_point / mouth_point / ear_points.
Sets: set_church.py (S01-S04), set_launch.py (S05-S06 launchpad, S08 stadium), set_space.py (Mars, galaxy,
Earth), set_ss.living_items as the APARTMENT (S07), props_sn.py (tape, ear_jets, pepper, clamp, pollen, ice_cube),
props_ss.prop('van') for the SWAT van, fx_ss (shockwave, puff, explode, sparks).

## ACT A (shots_a.py): S01-S03 — the funeral
S01 b1 "You're at a dead-silent funeral" — FRAME 0 MUST ALREADY BE INTERESTING: church nave, pews packed with stiff
  mourners (mourner1-6) facing the casket + stained-glass window, Milo in the middle pew. Whoosh cue at 0.145 =
  start already moving: a fast push from the wide toward Milo. Mourners each with tiny sad bob / sniffle phases.
S01 b2 "and feel a sneeze coming" — SNAP-ZOOM onto Milo's face (close, face >= 380 px): nostrils flare, eyes water,
  head tilts back a little in sneeze anticipation (head_pitch up), on fx_s01_inhale small twitches.
S01 b3 "so you pinch your nose" — his hand snaps to his nose (pinch_nose) in 3 frames; eyes squeeze into tight
  black lines ('eyes_squeeze'); hold, vibrating slightly. A mourner beside him glances over.
S02 b1 "Then you, being a semigenius" — same close-ish framing, brows snap to CONFIDENT angled bars, tiny push.
S02 b2 "slap duct tape over your mouth too" — ON fx_s02_rip he yanks a strip of chunky grey tape; ON fx_s02_slap it
  slaps flat across his mouth (props_sn tape_on_mouth), shake 3 frames. Other hand still pinching the nose.
S02 b3 "so zero sound escapes" — rigid THUMBS-UP to camera, confident brows, face >= 300 px, hold.
S03 b1 "Your head inflates like a fucking beach ball" — ON fx_s03_balloon his head swells from 1x to 3x
  (head_scale, eased with little wobbles) and goes bright red (head_tint 0->1). Medium framing so the giant head
  fits; neighbours lean away. Tape and pinch stay.
S03 b2 "and vents straight out your ears" — ON fx_s03_jet twin white low-poly puff cones blast sideways from both
  ears (props_sn.ear_jets), mourners' hair/hats blown, camera shake.
S03 b3 "Two air jets launch the casket" — cut to the altar cam: the jets hit the casket, it slides off its stand
  and rockets toward the stained-glass window (casket_items moving fast, slight spin), mourners' heads follow.
S03 b4 "through the stained-glass window" — ON fx_s03_glass the casket smashes through: flat colourful shards
  burst out (stained_glass(broken) + shards), bright sky in the hole. Payoff hold >= 0.5 s on the hole + shards.

## ACT B (shots_b.py): S04-S06 — SWAT, NASA, the probe idea
S04 b1 "SWAT kicks in the church doors" — doors cam: ON fx_s04_doors the double doors slam open, 3-4 SWAT
  (swat1-swat4) burst in stiffly, staggered in depth, aiming. Shake.
S04 b2 "You unplug one nostril" — close on Milo (head back to normal size, red fading, still taped): he lifts ONE
  finger off his nose (one hand pinching, w_unplug), tiny anticipation.
S04 b3 "and blow their fucking van into the next county" — ON fx_s04_aircannon a massive white shockwave ring blasts
  from his nostril (cut to EXTERIOR wide right on the cue or just after): the SWAT van flips and tumbles end over
  end in a huge arc over the treeline (fx_s04_vantumble), dust puffs; siren doppler fading = van shrinking away.
S04 b4 "Fuck." — close-up of Milo, WORRIED brows, dead still, face >= 420 px.
S05 b1 "Wait — I know" — cut lands on the record scratch (before "Wait"): same close-up, brows snap UP to excited,
  eyes wide, small zoom punch (flat bright backdrop or the church).
S05 b2 "NASA hires you as a reusable rocket booster" — LAUNCHPAD wide: Milo (`milo`) lies flat on his back on the
  cradle, gantry behind, a NASA-ish flag/sign optional (no real logos), technician beside him.
S05 b3 "Strap a satellite to your face" — medium on his face: the boxy satellite strapped to his forehead, straps,
  deadpan thumbs-up from the lying position.
S05 b4 "wave a feather" — the technician (`tech`) tickles his nose with a giant white feather ON fx_s05_tickle;
  his face crinkles, eyes squeeze, nose twitches, head tilt building.
S05 b5 "ACHOO" — ON fx_s05_sneeze_peak: blinding flash, heavy shake, white blast cone from his nose, the satellite
  rockets off his face straight up (pad_launch cam), smoke trail; fx_s05_rocket roar.
S05 b6 "Straight to Mars" — SPACE: the satellite streaks across and BONKS into a flat red faceted Mars ON
  fx_s05_bonk (comic dent / bounce, stars). Hold the bonk >= 0.5 s.
S05 b7 "Zero fuel. Genius." — back on the pad: Milo lying, smug grin, technician claps; ON fx_s05_brass a little
  sparkle / push-in. 
S06 b1 "Wait, fuck" — close-up, worried brows, whoosh on the cut.
S06 b2 "they need to launch a deep-space probe" — the technician holds up the BLUEPRINT (set_launch.blueprint_items)
  with a tiny solar system and a big arrow pointing way past it; blueprint big in frame, readable.
S06 b3 "Perfect." — Milo snaps to a WIDE UNHINGED GRIN ('grin_wide'), eyes narrowed.
S06 b4-b5 "The longer you hold it, the bigger the blast" — slow push-in on the grin under the riser
  (fx_s06_riser), a faint glint in his eyes; face very big (>= 450 px) by the end.

## ACT C (shots_c.py): S07-S09 — the year-long sneeze, BOOM, the ending
S07 b1 "So you snort a pound of black pepper" — APARTMENT (set_ss living room as his apartment; skip the treadmill
  /cocoon or keep the treadmill out of frame): Milo seated rigidly on a chair/sofa, a pile of black pepper cubes on
  the table; ON fx_s07_snort the cubes stream up into his nose (pepper_pile k 0->1).
S07 b2 "clamp your nose with a vise grip" — ON fx_s07_ratchet a giant RED clamp locks onto his nose (clamp_on_nose),
  ratchet jerks, eyes squeeze.
S07 b3 "and hold one sneeze for a fucking year" — TIMELAPSE: he sits rigidly VIBRATING, calendar pages fly off the
  wall fast (fx_s07_flips), window light cycling day/night, his head swelling steadily (head_scale 1 -> 3.5 over
  S07, red tint growing), rumble building.
S07 b4 "Allergy season hits?" — outside the window thick yellow POLLEN clouds swirl (pollen_clouds), pollen
  drifting in; head now boulder-sized.
S07 b5 "Good — extra thrust." — deadpan face (as deadpan as the giant head allows), dead still, tiny vibration.
S08 b1 "One year later, launch day" — STADIUM launchpad wide: huge bowl, floodlights, Milo at centre with the giant
  head + red stadium clamp, the probe mounted in front of his face pointing at the sky. Crowd optional.
S08 b2 "They aim your face at the sky" — his body tilts back so the face points up (stadium_low or a side view).
S08 b3 "and unscrew the clamp" — workers in yellow vests (worker1-3) spin the valve wheel ON fx_s08_valve, then
  sprint away with flailing arms.
S08 b4 "BOOM" — ON fx_s08_boom: blinding white flash, giant shockwave ring, violent shake (25-40 px, 6-8 frames),
  the probe blasts up in a pillar of white.
S08 b5 "The probe leaves the Milky Way" — SPACE galaxy cam: the probe zips out of the flat spiral galaxy, streak
  (fx_s08_probe).
S08 b6 "and Earth gets knocked backwards out of orbit" — Earth recoils like a struck billiard ball ON
  fx_s08_billiard (sudden jolt + travel, moon left behind), speed lines.
S09 b1 "Everyone's freezing in deep space" — Earth covered in flat white ice (earth_ice), ice crackle on the cut;
  then cut to the ground: icy landscape, Milo (normal-size head, clamp gone) FROZEN inside an ice cube
  (props_sn.ice_cube + frost=1), frost everywhere, wind.
S09 b2 "Somebody still says bless you" — a frozen bystander in the background (frost) gives a stiff thumbs-up ON
  fx_s09_blessyou; Milo BLINKS once.
S09 b3 "Fucking genius." — push in to a medium-close of Milo in the ice cube, deadpan smile; this becomes the FINAL
  FREEZE (cue `freeze`): face >= 400 px, whole ice cube top + bystander readable. Crowd cheer cue.
