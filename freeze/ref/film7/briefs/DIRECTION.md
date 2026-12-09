# DIRECTION — "Everyone Can See Your Social Battery" (15 shots, ~55 s)

One shot per narration paragraph (S01 and S12 take two). Each shot is split into BEATS; a beat starts on the first
word of its quoted narration and its cue id is `s<NN>_b<k>` (b1 = the shot's first word; the CUT sits ~0.07 s
earlier). A beat is normally a new camera setup (hard cut) unless it says "same setup". NAMED CUES (`code` ids) are
the words/sounds that picture events must land on. All times come from `audio/cues.json` — never typed by hand.

Frame rules (1080x1920): caption band y 480-700 (upper-middle); badges + faces + action in y 715-1540, x 60-950;
nothing important in the top 160 / bottom 330 / right 130 px. Every person shows a battery badge above the head
(`overlay.battery_badge`), except Maya in S11-S12 (hidden) — see continuity rule 1 in BRIEF.md.
Milo's badge: S02 18 · S03 18->15 · S04 15 · S05 15->12 · S06 12->8 · S07 8 · S08 8->7 · S09 7 · S10 7->6->3->1 ·
S11 1 · S12 1->0.

---
## ACT A — hook and mission (hallway)

### S01 — "What if everyone's social battery floated above their head? / Hit zero percent, and you instantly freeze like a statue—people literally carry you around like furniture."
- **b1** "What if everyone's social battery floated above their head?" — FRAME 0 IS THE HOOK, already in motion, no
  fade: front angle down the hallway, two cheerful students (`carry1` green hoodie, `carry2` purple jacket) walk
  toward camera carrying a third kid (`blondie`, face 'off', greyed) horizontally between them, stiff as a plank /
  a couch. Three badges big and readable from frame 0: blondie **0%** (empty red outline, blinking), carriers
  **88%** and **92%** green. Snappy micro-zoom tracking back with them. Faces >= 150 px. Sound on frame 0:
  `sfx_chime0` (power-down chime) then the music starts.
- **b2** "Hit zero percent, and you instantly freeze like a statue—" — new setup, medium on two students chatting at
  the lockers: one is mid-laugh / mid-gesture with a red flashing **1%** badge; on `s01_zero` ("zero") it drops to
  **0%** and on `s01_freeze` ("freeze") he locks solid mid-gesture (face 'off', mouth still open, desat snap,
  'poweroff' fx, tiny rigid wobble). His friend (green badge) blinks at him, unbothered.
- **b3** "people literally carry you around like furniture." — same place, the friend simply tilts the statue over,
  tucks it under one arm / over a shoulder like a rolled carpet or a floor lamp and walks off with it (or stands
  it against the lockers and hangs a jacket on its frozen arm). Must read as "handled like furniture" in 2 s.
  Payoff clearly on screen before the cut.

### S02 — "Milo was already down to eighteen percent when Maya texted him to meet outside."
- **b1** "Milo was already down to eighteen percent" — medium on Milo at his open locker (`HALL['milo_locker']`),
  tired/deadpan, shoulders low. His badge **18%** yellow-orange does a pulse on `s02_eighteen`. Face >= 240 px.
- **b2** "when Maya texted him to meet outside." — same setup, energetic push-in: on `s02_buzz` ("texted") the phone
  buzzes in his raised hand (prop 'phone', small shake), the chat bubble pops in (`sms`: Maya — "Meet me at the
  bench?" + smiley) below/beside his face inside the subject zone, his face snaps to 'hopeful', one nervous
  sweat drop. Badge stays 18.

### S03 — "One problem—the hallway was packed. Eye contact cost three percent. Small talk cost ten."
- **b1** "One problem—the hallway was packed." — over-the-shoulder from behind Milo peeking round the locker corner
  (`corner_peek`): a long hallway PACKED with cheerful waving, chatting students (green badges 85-99 bobbing above
  the heads like a field of lanterns), the sunny glass exit doors far at the end. Fast dramatic dolly-zoom toward
  the doors.
- **b2** "Eye contact cost three percent." — reverse: close on Milo's face peeking round the corner. A passing
  student locks eyes with him and waves (in frame edge or implied by a quick 'eyecontact' zap toward camera); on
  `s03_three` ("three") a red **-3%** drain pops and his badge ticks **18 -> 15**; he flinches.
- **b3** "Small talk cost ten." — a far-too-friendly student leans into frame right next to him, mouth flapping
  (face 'talk'), a "-10%" price sticker hovering as a threat on `s03_ten`; Milo's eyes go 'pinpoint' and he
  yanks himself back behind the corner before it lands (badge stays 15).

### S04 — "So Milo went full stealth mode."
- **b1** — comedic intense close-up: Milo slams his back flat against the blue lockers (`back_to_wall`), 'squint'
  spy eyes sliding sideways down the hall, badge **15%** steady. Tight punch-in zoom on `s04_stealth`
  ("stealth") with the spy-bass pluck. Last frames: he drops straight down out of frame (toward the crawl).

---
## ACT B — the stealth gauntlet (hallway)

### S05 — "He army-crawled past his chatty teacher—down to twelve."
- **b1** "He army-crawled past his chatty teacher—" — low floor-level shot along the tiled floor: foreground Milo
  flat on his belly army-crawling along the base of the lockers (`crawl_a` -> `crawl_b`), sweating, focused; right
  behind him the ankles/legs and then the body of the oblivious TEACHER (badge **96%** green, clipboard, mouth
  flapping non-stop) lecturing two bored students whose own yellow badges visibly tick down a point or two while
  she talks (little gag). Fast low tracking slide with Milo. Milo's badge 15.
- **b2** "down to twelve." — closer on Milo crawling; the teacher's head starts to turn / a bored student glances
  down at him: on `s05_twelve` his badge ticks **15 -> 12** (now red, flashing) with a "-3%" drain. He freezes
  for two frames then crawls faster out of frame.

### S06 — "Then he hid inside a cardboard box and shuffled past the crowd—down to eight."
- **b1** "Then he hid inside a cardboard box" — medium: the cardboard box (prop 'box', only Milo's jeans and
  sneakers showing underneath) drops/sits in the middle of the hall; two white eyes blink and dart left-right in
  the dark eye holes. Badge **12%** flashing red floats above the BOX (anchor = box top).
- **b2** "and shuffled past the crowd—" — sideways tracking pan: the box shuffles on tiny quick steps, freezes
  whenever a student looks, weaving past two or three confused students staring sideways at it (green badges).
- **b3** "down to eight." — a curious student bends down and peers straight into the eye holes; on `s06_eight`
  the badge ticks **12 -> 8** with a drain pop; the box scuttles away faster.

### S07 — "Three feet from the exit doors. Almost free."
- **b1** "Three feet from the exit doors." — low angle from behind the box (sneakers visible) standing ~3 units from
  the bright sunlit glass exit doors (`exit_stand`), green courtyard glowing outside; slow hopeful push-in; badge
  **8%** pulsing red above the box.
- **b2** "Almost free." — same setup or a front view: the box does a tiny happy hop / the eyes go wide and
  sparkly. In the last ~0.4 s Kevin's orange spikes (or his shadow / reaching hand) slide into frame behind the box.

### S08 — "Until his best friend Kevin ripped the box clean off his head."
- **b1** — the music stops dead on the cut (`sfx_scratch`). Kevin (badge **100%** green, 'evil_grin') is right
  beside the box. On `s08_yank` ("ripped") he rips the box straight up into the air with one rigid arm (hard whip-
  zoom + shake on the impact frame), exposing Milo crouched/huddled in the middle of the hallway: 'pinpoint'
  horrified eyes, sweat drops flying. Milo's badge ticks **8 -> 7**. Hold the exposed tableau (Kevin holding the
  box high, Milo tiny and horrified) >= 0.6 s.

---
## ACT C — birthday ambush and escape (hallway -> courtyard)

### S09 — "'Everybody sing happy birthday to Milo!' It wasn't even his birthday."
- **b1** "'Everybody sing happy birthday to Milo!'" — chaotic medium: Kevin (100%) cups one hand to his mouth yelling
  down the hall (he "says" the line: face 'yell'/'talk' with mouth flap) and points his other stiff arm straight
  at Milo; `fx confetti` bursts on `s09_b1`; a party hat lands on Milo if the prop exists. Milo clamps both hands
  over his face (`hide_face`). Fast shake-zoom on Kevin, then Milo. Milo's badge 7 (flashing red).
- **b2** "It wasn't even his birthday." — dead-still deadpan close-up of Milo: hands slide down, flat exhausted
  stare straight into the lens, confetti drifting down past him, party hat crooked. No camera move. (Music is
  out here: silence is the joke.)

### S10 — "Twenty kids stared and sang. Six percent. Three percent. Flashing red at one percent."
- **b1** "Twenty kids stared and sang." — wide panic shot: a semicircle of 20 cheerful classmates
  (`HALL['singers']`, faces 'sing', clapping, green badges) closes around Milo in the centre; music notes
  ('notes' fx) rise from the crowd; Milo turning red ('flush' rising), spiral/pinpoint eyes.
- **b2** "Six percent." — punch-in #1 on Milo: on `s10_six` badge **7 -> 6**.
- **b3** "Three percent." — punch-in #2, tighter, shake: on `s10_three` badge **6 -> 3**.
- **b4** "Flashing red at one percent." — tightest: on `s10_one` badge **3 -> 1**, OVERSIZED flashing red badge
  with shake, sweat flying, alarm pulse (red edge vignette welcome). Last frames: he bolts out of frame.

### S11 — "Milo sprinted out the doors and skidded up to Maya's bench."
- **b1** "Milo sprinted out the doors" — courtyard, facing the school: on `s11_bang` (= b1) the glass doors BURST
  open (doors 0 -> 1 in 3-4 frames with overshoot) and Milo sprints out toward camera (`run`), badge **1%**
  flickering red above him. Energetic tracking glide.
- **b2** "and skidded up to Maya's bench." — wide: on `s11_skid` ("skidded") he brakes (`skid`) with white dust
  puffs and slides to a stop at `milo_stand` beside the bench where Maya sits waiting, smiling. Sudden calm:
  birdsong. MAYA'S BADGE IS HIDDEN: frame her so the air above her head is covered by the tree canopy or lies
  outside the frame; never show clean empty air above her whole head.

---
## ACT D — double shutdown (courtyard bench)

### S12 — "'Hey Maya, sorry I'm—' Zero percent. / He shut down mid-sentence and froze solid like a plastic statue."
- **b1** "'Hey Maya, sorry I'm—'" — medium two-shot at the bench: Milo, panting, raises one arm in a wave and
  talks (face 'talk', mouth flap), badge **1%** flickering; Maya seated, looking up at him, pleased (her badge
  hidden: same rule as S11).
- **b2** "Zero percent." — on `s12_zero` (after a 0.15 s hole of silence the power-down chime plays): badge **1 -> 0**,
  Milo locks solid MID-WAVE: arm stuck half-raised, leaning slightly forward, face 'off' with the mouth still
  open, desat snap, 'poweroff' fx, plastic CLICK. The camera stops dead on the same frame. Maya blinks, surprised.
- **b3** "He shut down mid-sentence and froze solid like a plastic statue." — new setup: close on frozen Milo (blank
  grey dot eyes, open mouth, empty blinking 0% badge), slow push/arc. Maya waves a hand in front of his face, then
  on `s12_tonk` ("plastic") knocks on his raised arm: hollow TONK, he rocks a few degrees as ONE rigid piece
  and settles.

### S13 — "Maya looked at him, laughed softly, and whispered, 'Honestly... same.'"
- **b1** "Maya looked at him, laughed softly," — charming medium close-up of Maya on the bench looking up at frozen
  Milo, 'tired_laugh', relaxed shoulders. Framed TIGHT so the top of her hair sits just under the caption band:
  there is no room for a badge yet (still hidden). Face >= 260 px.
- **b2** "and whispered, 'Honestly... same.'" — same setup: on `s13_reveal` ("Honestly") the camera eases back /
  tilts so the sky above her head opens up and her own badge pops in: flashing red **1%** (low-battery blip).
  She says the line (soft mouth flap), half-lidded tired smile. Hold the reveal through `s13_same`.

### S14 — "One second later, her badge hit zero too—and she stiffly tipped sideways right beside him."
- **b1** "One second later, her badge hit zero too—" — medium-wide: Maya seated, Milo standing frozen beside the
  bench. On `s14_zero` ("zero") her badge **1 -> 0**, second power-down chime, she locks solid mid-smile (face
  'off', desat, 'poweroff' fx).
- **b2** "and she stiffly tipped sideways right beside him." — on `s14_tip` ("stiffly") she starts tipping sideways
  as one rigid piece (wooden creak), accelerating like a felled plank, and lands flat across the bench on
  `s14_thump` (soft THUMP, one tiny rigid bounce, a little dust), snappy punch-zoom on the thump. Twin empty 0%
  badges. Aftermath readable >= 0.6 s before the cut.

### S15 — "Zero words spoken. Best hangout ever."
- **b1** "Zero words spoken." — wholesome deadpan wide (final_wide): Milo a garden statue mid-wave beside the bench,
  Maya stiff across the bench, both badges empty **0%** blinking slowly out of phase; warm late-afternoon light;
  very slow zoom-out; total stillness apart from leaves / a drifting cloud.
- **b2** "Best hangout ever." — same setup: a tiny blocky yellow bird flutters in and lands on Milo's outstretched
  frozen arm on `s15_bird` ("ever"), hops once, chirps. The film FREEZES on cue `freeze` (last word end + 0.15 s)
  and that frame is held to the end (1.4 s) with the last caption. No fade, no black.

---
## Named cues the AUDIO agent must export (besides every `sNN_b<k>` beat and every cut)
| cue id | lands on | picture event |
|---|---|---|
| `sfx_chime0` | t = 0.00 | power-down chime, frame 0 |
| `s01_zero` | word "zero" (S01) | demo kid's badge 1 -> 0 |
| `s01_freeze` | word "freeze" | demo kid locks solid |
| `s02_eighteen` | word "eighteen" | Milo's 18% badge pulses |
| `s02_buzz` | word "texted" | phone buzz + chat bubble |
| `s03_three` | word "three" (S03) | -3% drain, 18 -> 15 |
| `s03_ten` | word "ten" | -10% price sticker |
| `s04_stealth` | word "stealth" | punch-in |
| `s05_twelve` | word "twelve" | 15 -> 12 |
| `s06_eight` | word "eight" | 12 -> 8 |
| `s07_free` | word "free" | happy hop |
| `sfx_scratch` | S08 cut | music stops dead |
| `s08_yank` | word "ripped" | box ripped off, 8 -> 7 |
| `s09_wasnt` | word "wasn't" (= s09_b2) | deadpan close-up |
| `s10_six`, `s10_three`, `s10_one` | words "Six", "Three", "one" (S10) | 7 -> 6 -> 3 -> 1 |
| `s11_bang` | first word of S11 | doors burst open |
| `s11_skid` | word "skidded" | braking skid + dust |
| `s12_zero` | word "Zero" (S12) | chime + freeze, 1 -> 0 |
| `s12_tonk` | word "plastic" | knock on the statue |
| `s13_reveal` | word "Honestly" | Maya's 1% badge appears |
| `s13_same` | word "same" | hold |
| `s14_zero` | word "zero" (S14) | Maya 1 -> 0, second chime |
| `s14_tip` | word "stiffly" | she starts to tip |
| `s14_thump` | ~0.45-0.55 s after `s14_tip` (about the word "sideways" ending) | lands flat on the bench |
| `s15_bird` | word "ever" | bird lands on Milo's arm |
| `freeze` | last word end + 0.15 s | final freeze; END = freeze + 1.4 s |
