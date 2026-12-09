# DIRECTION — shot by shot ("Why does your leg fall asleep on the toilet?")

9 shots = the 9 paragraphs of audio/narration.txt. Beats start on the quoted words (bK). Times come from
`timing.CUT` / `timing.CUE` (audio/SHOTLIST.md lists every beat, word and sound cue). Beat cue = `sNN_bK`, word cues
`w_*`, sound cues `fx_sNN_*`. Impact frames: fx_s01_thud, fx_s03_door, fx_s06_gavel. Captions are LOWER-middle
(y 1105-1330): faces and action in y 200-1080. Pace: hard cut on every beat; inside a beat > 2.5 s add a zoom punch
or a cut on a sound cue. Stiff, snappy poses (3-4 frame snaps, small overshoot), then holds. Camera shake on every
impact. Hero = Milo (toon `milo`, tee + boxers), deadpan-manic; brows carry the jokes. THE LEG IS THE STAR.

## ACT A (shots_a.py): S01-S03 — the bathroom
S01 b1 "You scroll on the toilet for forty minutes" — FRAME 0 INTERESTING: medium on Milo slumped on the toilet,
  boxers at knees-level shorts, phone glowing in his face, thumb flicking (fx_s01_scroll). Bathroom: tiles, tub,
  door, sink.
S01 b2 "and your right leg falls completely asleep" — close on the RIGHT LEG: it drains from skin colour to dull
  grey (leg_state 'asleep'), maybe a tiny "zzz" overlay.
S01 b3 "Not mild tingling" — he stands up stiffly; the grey leg folds sideways like a noodle (fx_s01_deflate).
S01 b4 "straight-up dead meat" — he topples and faceplants into the bathtub, legs sticking up; ON fx_s01_thud: shake.
S02 b1 "You're late for work" — whoosh at the cut; snap-zoom onto PANICKED brows (/ \), face >= 420 px, alarm
  (fx_s02_alarm) — a wall clock / phone alarm flashing red.
S02 b2 "so instead of walking it off" — he sits on the tub edge, glaring at the grey leg.
S02 b3 "you dump a quadruple espresso" — he rigidly tips a big steaming dark-brown mug (fx_s02_pour), stream visible.
S02 b4 "directly onto your kneecap" — close on the grey kneecap: coffee splashes on it, steam, sizzle (fx_s02_sizzle).
S03 b1 "Huge mistake." — extreme close on the kneecap. Beat of stillness.
S03 b2 "It doesn't just wake up" — one twitch, a glint.
S03 b3 "it hits pure fucking enlightenment" — ON fx_s03_powerup the leg SNAPS bright neon white with glow + light
  rays, vibrates violently, and TWO ANGRY FLOATING EYEBROWS pop onto the kneecap (\ /). Hold >= 0.5 s.
S03 b4 "It kicks the bathroom door off the hinges" — the leg boots the door: ON fx_s03_door the door blasts flat into
  splinters, shake; Milo's body flops behind it limp.
S03 b5 "and drags your limp torso into the street" — the leg marches out (fx_s03_stomps), upright and stiff; the
  rest of Milo dangles HORIZONTAL behind it like a ragdoll, arms trailing. Exit through the door into daylight.

## ACT B (shots_b.py): S04-S06 — street, montage, court
S04 b1 "Your upper half is still in boxers" — fast street tracking shot: the leg striding, Milo's torso dragged face-
  down behind it, boxers visible.
S04 b2 "scraping face-down across the asphalt" — low cam: his head bounces stiffly off a curb with dust puffs
  (fx_s04_bonk), scrape (fx_s04_scrape).
S04 b3 "while your right leg runs a four-minute mile" — the leg SPRINTS, speed lines, Milo flapping like a flag
  (fx_s04_sprint).
S04 b4 "and networks at a coffee shop" — café interior, door bell (fx_s04_bell): the leg, kneecap brows polite,
  slides a blocky white business card across the counter WITH ITS TOES to a barista; Milo slumped on the floor.
S05 b1 "By Thursday" — quick calendar card "THURSDAY" (or day pages flicking), whoosh.
S05 b2 "it's got a LinkedIn" — FLASH CUT: a phone screen with a generic blue networking profile (NO real logo/name):
  profile photo = just a knee wearing a tiny tie; shutter clicks (fx_s05_shutter), "+500 connections" pop
  (fx_s05_pop).
S05 b3 "a morning routine" — FLASH CUT: the leg jogging at sunrise (big orange sun), Milo bouncing behind.
S05 b4 "and a restraining order against your left leg" — FLASH CUT: the LEFT leg (normal skin, sad droopy brows on
  ITS knee) behind red-and-white caution tape.
S05 b5 "for 'holding it back.'" — sad trombone (fx_s05_trombone): Milo's face on the floor, defeated.
S06 b1 "You try drugging it with NyQuil" — Milo awkwardly reaching down with a glowing green bottle toward the leg;
  record scratch (fx_s06_scratch) as the kneecap brows turn and GLARE at him.
S06 b2 "so it drags you to court" — courtroom wide: judge's bench, flags (no real seals), the leg dragging him in.
S06 b3 "proves you're a toxic roommate" — the leg at the podium wearing tiny rectangular glasses, pointing toe at an
  evidence easel (drawing of the green bottle with a red X).
S06 b4 "and wins full custody of your pelvis" — ON fx_s06_gavel the judge slams the gavel, shake; handcuffs snap on
  Milo's wrists (fx_s06_cuffs). Leg smug.

## ACT C (shots_c.py): S07-S09 — the passenger, 4 AM, the trap
S07 b1 "Now you're legally a passenger." — the leg strides along a hallway with Milo's limp upper half dragging behind it,
  deadpan face, like luggage.
S07 b2 "It moves you to a high-rise" — exterior: a tall faceted glass tower at night, one lit window; quick push in.
S07 b3 "buys a standing desk," — interior: minimalist bright apartment, a tall standing desk POPS in (brass).
S08 b1 "and makes you do lunges at four A.M." — big wall clock 4:00; the leg pumping rapid aggressive lunges beside
  the desk (fx_s08_lunges), Milo's upper half flopping with every lunge.
S08 b2 "while you cry into the carpet" — close: Milo's face down on the rug shedding flat blue TEAR-CUBES
  (fx_s08_sob), face >= 300 px.
S09 b1 "There's only one way to end this." — back in the bathroom, night: tight close-up on Milo's scheming NARROWED
  brows (\ /), face >= 450 px, bass pulse (fx_s09_pulse).
S09 b2 "You just gotta trick it back" — low tile-level cam: his hand slowly slides the glowing phone across the
  bathroom tiles (fx_s09_slide) toward the open toilet; the leg's kneecap brows turn toward the glow.
S09 b3 "onto a fucking toilet." — the phone stops at the toilet base, chime (fx_s09_chime); FINAL FREEZE (cue
  `freeze` -> END): Milo's scheming face high in frame (>= 400 px), the glowing phone + open toilet readable, the
  curious neon leg leaning in. This is the loop back to the opening line.
