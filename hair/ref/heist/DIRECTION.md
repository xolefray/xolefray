# DIRECTION: shot by shot ("When you play way too much GTA 6")

7 shots = the 7 paragraphs of audio/narration.txt. Beats start on the quoted words (bK). Times come from
`timing.CUT` / `timing.CUE` (audio/SHOTLIST.md lists every beat, word and sound cue). Beat cue = `sNN_bK`, word cues
`w_*`, sound cues `fx_sNN_*`. Captions are LOWER-middle (y 1105-1330): faces and action in y 200-1080. Pace: hard
cut on every beat; inside a beat > 2.5 s add a zoom punch or a cut on a sound cue. Stiff, snappy poses (3-4 frame
snaps, small overshoot), then holds. Shake on every impact. Hero = Milo, deadpan-manic, smug confidence that is
always wrong. HUD = 2D overlay (wanted stars top-right; HP bar in S06).

## ACT A (shots_a.py): S01-S03, the heist
S01 b1 "Ninety hours of GTA six later" — FRAME 0 MID-MOTION: a glowing neon controller falls from Milo's hands in
  front of bloodshot eyes lit by a screen (fx_s01_clatter at frame 0). Instant whip-pan.
S01 b2 "you're convinced robbing a jewelry store is brain-dead easy" — Milo KICKS open the jewelry store door
  (fx_s01_kick on "jewelry") in a lopsided black ski mask, claw hammer raised, cocky.
S02 b1 "One tap shatters the case, right?" — inside: he stiffly swings the hammer down on a glass case.
S02 b2 "Wrong — reinforced glass." — hammer BOINGS off the glass (fx_s02_boing on "Wrong"), glass wobbles intact.
S02 b3 "Your hammer rebounds straight into your skull" — hammer flies back into his forehead: BONK (fx_s02_bonk
  on "skull"), a chunky red bump pops up, stars/birdie pops, shake.
S02 b4 "so you panic-grab one clearance watch and sprint" — red alarm light spins overhead (fx_s02_alarm on
  "panic"); he snatches ONE cheap plastic watch off a "50% OFF" stand and bolts (fx_s02_sprint).
S03 b1 "Two stars? Light work." — TWO yellow wanted stars blink on top-right (fx_s03_ding on "stars"); Milo running
  through the night street, smug. Distant sirens (fx_s03_siren).
S03 b2 "You duck behind a Wendy's" — he waddles behind a red dumpster at the back of a fast-food building (NO sign
  text/logo).
S03 b3 "and crouch inside one tiny bush, waiting for the cops to forget you exist." — he stiffly crouches inside a
  MINUSCULE green shrub that barely covers his knees; dead still; crickets (fx_s03_crickets on "waiting").

## ACT B (shots_b.py): S04-S05, the respray
S04 b1 "A chopper spotlight locks straight onto your ass sticking out the leaves." — helicopter blades
  (fx_s04_chopper on "chopper"); a harsh white spotlight CONE slams onto his denim backside poking out of the bush
  (fx_s04_thunk on "locks"); a THIRD star pops on (fx_s04_ding on "ass").
S04 b2 "Fine — classic respray." — Milo, unfazed, smug nod (mask still lopsided, bump).
S04 b3 "You floor your Civic straight through an eight-dollar car wash." — a beat-up silver hatchback screeches
  (fx_s04_screech on "floor") into a car wash tunnel: spinning blue brushes, foam (fx_s04_wash on "wash").
S05 b1 "You roll out spotless, grinning" — the car glides out the exit, sparkling (white star particles off the hood,
  fx_s05_sparkle on "spotless"); close on Milo at the wheel, huge smug grin.
S05 b2 "straight into eight squad cars." — record scratch (fx_s05_scratch on "straight"); INSTANT WIDE PULL-BACK: a
  semicircle of EIGHT police cruisers blocking the driveway, red/blue bars flashing (fx_s05_sirens on "squad").
S05 b3 "Turns out hot wax doesn't clear a felony." — close: grin frozen, sweat; stars still blinking (3).

## ACT C (shots_c.py): S06-S07, game over
S06 b1 "You bail on foot, eat a taser" — he dives stiffly out of the driver's door (fx_s06_door on "bail"); two
  yellow taser wires hit him (fx_s06_taser on "taser"), zaps.
S06 b2 "and desperately chew a melted pocket Snickers" — locked rigid HORIZONTAL on the asphalt, vibrating, shoving
  a brown candy bar (plain wrapper) into his mouth (fx_s06_crunch on "chew").
S06 b3 "trying to regen your health bar on the pavement." — a floating red HP bar beside him stays FLAT EMPTY
  (fx_s06_beep on "health"), maybe one pixel flickers and drops.
S07 b1 "Cuffed in the cruiser, you chill" — backseat of a squad car: Milo leans back, serene smile, cuffed
  (fx_s07_hum bed).
S07 b2 "worst case, you respawn outside the station minus fifty bucks." — same, dreamy.
S07 b3 "Smash cut: ten years, no parole." — HARD SMASH CUT: grey jail cell door CLANGS shut in his face
  (fx_s07_clang on "Smash").
S07 b4 "You're still mashing start to reload your last save." — tight on his deadpan face on a metal bunk (orange
  jumpsuit, cuffed), thumbs frantically jabbing an invisible controller (fx_s07_mash from "mashing"). The film ENDS
  on a hard cut MID-CLICK (END), no freeze, no tail: loops into frame 0's falling controller.
