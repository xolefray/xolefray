# DIRECTION: shot by shot ("Why does your eye randomly start twitching?")

8 shots = the 8 paragraphs of audio/narration.txt. Beats start on the quoted words (bK). Times come from
`timing.CUT` / `timing.CUE` (audio/SHOTLIST.md lists every beat, word and sound cue). Beat cue = `sNN_bK`, word cues
`w_*`, sound cues `fx_sNN_*`. EVERY TWITCH CLICK has its own cue `tw_NN` (global, in order); the eyelid is fully
shut ON each tw cue (squish 2 frames, pop open 2 frames, small head jolt) and the orange blinker arrow flashes on it.
Captions are LOWER-middle (y 1105-1330): faces and action in y 200-1080. Pace: hard cut on every beat; inside a beat
> 2.5 s add a zoom punch or a cut on a sound cue. Stiff, snappy poses (3-4 frame snaps, small overshoot), then holds.
Shake on every impact. Hero = Milo (toon `milo`, tired), deadpan-manic; the twitch carries the jokes.

## ACT A (shots_a.py): S01-S03, the supermarket
S01 b1 "Two hours of sleep" — FRAME 0 INTERESTING: Milo standing rigid, dead-eyed, in the supermarket entrance (or
  a plain bright backdrop), four NEON-GREEN cans around him (one crushed in his hand, fx_s01_crack on "drinks").
S01 b2 "your left eye starts twitching" — snap-zoom onto his face (>= 450 px): LEFT eye squish loop on the tw cues,
  ORANGE BLINKER ARROW flashing beside the eye, fx_s01_blinker clicking. Hold into "broken turn signal".
S02 b1 "You're at the grocery store" — supermarket aisle wide-ish medium: Milo stiffly walking with a basket,
  trying to look normal (face >= 200 px).
S02 b2 "accidentally rapid-fire winking" — over-shoulder / two-shot toward the giant BIKER at the dairy aisle;
  rapid tw cues (fx_s02_blinker), record scratch (fx_s02_scratch) on "biker".
S02 b3 "He blushes" — close on the biker: two pink square blushes SNAP on (fx_s02_sax), his milk carton drops
  straight down and bursts (fx_s02_splat on "milk", splash).
S02 b4 "and whispers, Midnight." — biker close-up leaning in, coy, mouth flap on "Midnight".
S03 b1 "You panic and squint" — Milo's face scrunches hard (fx_s03_gasp).
S03 b2 "spasming straight at an undercover cop" — the COP (trench coat, fake blocky mustache, NOT A COP shirt
  readable) catches the twitch (tw cue), nods gravely; radio static beep on "raid" (fx_s03_radio).
S03 b3 "and spears a guy buying bananas into the yogurt" — the cop goes HORIZONTAL like a missile and launches the
  banana guy into the yogurt fridge: cups explode everywhere ON fx_s03_crash (on "yogurt"), shake.

## ACT B (shots_b.py): S04-S05, escape + the mafia
S04 b1 "Total riot." — shoppers flail, cereal boxes fly (fx_s04_riot).
S04 b2 "You sprint outside" — Milo bolts out the automatic doors into the parking lot.
S04 b3 "duct-tape a black napkin over your eye" — close: he slaps a black square + grey tape over the LEFT eye
  (fx_s04_tape) — instantly an eyepatch.
S04 b4 "and accidentally look like a cartel boss" — low hero angle, dramatic: the eyepatch boss look, wind.
S04 b5 "A black SUV scoops you up." — the SUV skids sideways into frame (fx_s04_screech), two suited arms yank him
  through the side door, door slams (fx_s04_door on "up").
S05 b1 "Suddenly you're running the mafia." — dim warehouse, long table lined with identical suited mobsters, Milo
  at the head under a hanging lamp, eyepatch (fx_s05_violin).
S05 b2 "Boss, sink the yacht? Twitch. Boom." — a mobster leans in (mouth flap); "Twitch": the patch jumps + arrow
  (tw cue); "Boom": FLASH CUT (0.5-0.8 s) yacht at sea explodes (fx_s05_boom).
S05 b3 "Bribe the mayor? Twitch." — mobster asks; twitch (tw); FLASH CUT: a briefcase slaps onto a mayor's desk,
  mayor's eyes go wide (fx_s05_briefcase).
S05 b4 "Invade Canada? Double twitch." — twitch twitch (2 tw cues); FLASH CUT: the maple-leaf flag on a pole swaps
  to a flag with a single winking eye (fx_s05_flag whoosh).
S05 b5 "You haven't spoken a word." — Milo dead still at the head of the table, face >= 300 px, patch twitching.

## ACT C (shots_c.py): S06-S08, the stop + the biker
S06 b1 "Ten minutes later you own three states and Toronto." — a glowing RED wall map lights up region by region
  (northeast US + Ontario), riser (fx_s06_map).
S06 b2 "You finally chug water" — Milo stiffly downs a blue water bottle (fx_s06_glug).
S06 b3 "and eat a banana" — swallows a banana WHOLE like a pelican, head back (fx_s06_gulp).
S06 b4 "The twitch stops. Dead silence." — his face snaps flat neutral; no arrow, no click. DEAD STILL hold (the
  mix is silent here).
S07 b1 "Forty armed mobsters stare at you." — wide: dozens of identical goons leaning forward with oversized
  suitcases and golf clubs, staring (fx_s07_drone).
S07 b2 "You open your mouth to confess" — close-up on nervous / \ brows, mouth opening (fx_s07_throat).
S08 b1 "when the biker kicks the door down holding roses" — the warehouse double doors EXPLODE inward off their
  hinges (fx_s08_door on "kicks"), the biker marches in with a blocky bouquet of red roses, pink blush glowing.
S08 b2 "Your right eye twitches." — extreme close on Milo's RIGHT eye: one sharp twitch (tw cue, fx_s08_click).
S08 b3 "Lock the door." — the biker grins wide (fx_s08_sax). FINAL FREEZE (cue 'freeze' -> END): the biker's
  grin with roses + blush big, Milo's twitching face in the same frame (both faces >= 250 px). It loops back to the
  opening line.
