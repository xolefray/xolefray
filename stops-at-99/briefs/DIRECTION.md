# DIRECTION — "In This Town, Everything Stops at 99%" (10 shots, ~70 s)

The narration has 8 paragraphs; paragraph 7 splits into S07|S08 at "Five seconds later," and paragraph 8 into
S09|S10 at "every vending machine". Each shot is split into BEATS; a beat starts on the first word of its quoted
narration and its cue id is `s<NN>_b<k>` (b1 = the shot's first word; the CUT sits ~0.07 s earlier). A beat is
normally a new camera setup (hard cut) unless it says "same setup". NAMED CUES (`code` ids) are the words/sounds
that picture events must land on. All times come from `audio/cues.json` — never typed by hand.

MEME DROPS: three times the narrator stops and a character ON SCREEN yells the supplied clip "AH! Almost, almost,
almost!" (cues `dropK` = clip start, `dropK_w1..w4` = the four words, `dropK_end` = clip end, K = 1, 2, 3). Music is
silent during a drop. The yelling character is big in frame, mouth flapping with `world.yell(g)`, face 'scream' /
'panic', sweating, arms/body shaking; the stuck thing teeters visibly beside them with the 99% bar over it.

Frame rules (1080x1920): caption band y 480-700 (upper-middle); faces + action in y 715-1540, x 60-950; nothing
important in the top 160 / bottom 330 / right 130 px.

---
## ACT A — the hook and the curse (animator A: S01-S03)

### S01 — "In this town, everything stops at ninety-nine percent. See that guy with the ten-tier cake? One inch from the table—" + DROP 1 (Baker)
- **b1** "In this town, everything stops at ninety-nine percent." — FRAME 0 IS THE HOOK, already in motion, no
  fade: sunny park, the sweating `baker` leans in with both arms out holding the tray of a huge WOBBLING ten-tier
  wedding cake a hair above the picnic table (`props_food.cake_rig`, k=0). `title` card "EVERYTHING STOPS AT 99%"
  at y ~300 from frame 0 (stays through b1), and a `bar` 99% sticker over the cake/gap. Cake jiggle sound on frame
  0. Snappy micro push-in. A little blue bird (`props` 'bird') flutters down and lands on the top tier on
  `s01_bird` (the cake dips a little more).
- **b2** "See that guy with the ten-tier cake?" — hard cut closer: red `arrow` overlay points at the baker on
  `s01_b2`; his face ('panic', sweat 3) >= 240 px, eyes locked on the cake, arms trembling.
- **b3** "One inch from the table—" — hard cut: extreme close on the GAP between the cake base/tray and the
  tablecloth (CAMS 'cake_gap'), the `bar` sticker big beside it at 99% judder. On `s01_inch` a tiny zoom punch.
- **drop1** (cue `drop1` .. `drop1_end`): hard cut on `drop1` to the baker's yelling face + the top-heavy cake
  swaying over him (CAMS 'cake_face' or a low angle): mouth flaps with `world.yell(g)`, each "almost" (`drop1_w2`,
  `_w3`, `_w4`) the cake lurches further (k creeping 0 -> 0.25) and the camera punches in a step. On `s01_splat`
  (just after the clip ends) the cake tips over and SPLATS across the table (k -> 1 in ~0.35 s), frosting flies,
  the bird flaps off, baker's face goes 'stunned' covered in frosting. Hold the aftermath >= 0.6 s to the
  cut (dead still, deadpan).

### S02 — "My name is Milo, and we're losing our minds. Downloads freeze forever. Every vending machine snack gets stuck hanging by one corner. That guy's been mid-sneeze since 2021."
- **b1** "My name is Milo, and we're losing our minds." — Main Street sidewalk, medium close on `milo` (deadpan,
  slow blink), walking toward camera; behind him out of focus-free background life: a townsperson frozen
  mid-step is NOT wanted here — keep it clean: just Milo big (face >= 260 px), thumb/arm pointing back on
  `s02_minds`.
- **b2** "Downloads freeze forever." — hard cut: Milo holds his phone up to the lens (kit `phone` prop / hold_phone)
  and the `download` card fills the lower-middle of the frame (bar frozen at 99%, "Time left: forever"); error
  buzz on `s02_buzz`. His deadpan eyes above the phone.
- **b3** "Every vending machine snack gets stuck hanging by one corner." — hard cut: `stu5` ('strain'/'panic',
  sweat) grips and violently shakes the red vending machine (shake on, rattle cue `s02_rattle`), then punch-in on
  `s02_corner` ("corner") to the ONE chip bag dangling by a corner behind the glass, swinging, with a small `bar`
  99% sticker beside it.
- **b4** "That guy's been mid-sneeze since 2021." — hard cut along the sidewalk: the `sneezer`, frozen leaning
  back mid-sneeze (head tipped back, face 'eyes_shut' / 'scream', flush red, one arm half raised),
  cobwebs on both shoulders (`props_food.cobwebbed`), a small bird's nest (kit `nest`) on his head, `bar` 99%
  over him. On `s02_2021` ("twenty") zoom punch to the cobwebs + a tiny "since 2021" detail is carried by the
  caption only. He twitches once ("ah... ah...") and stays stuck.

### S03 — "Finish one thing to a hundred percent, and the curse breaks."
- **b1** whole line, one setup + a move: street view of the town, 5-6 townspeople (`t1`..`t8`, Milo among them,
  back three-quarter or side views, heads tipped up) staring up; slow dramatic TILT UP from the roofs to the
  GIANT flickering 99% `sky_bar` filling the sky (glitch bzzt on `s03_glitch`); on `s03_hundred` ("hundred") the
  bar's last sliver strains toward full and snaps back to 99 (flicker), on `s03_breaks` a zoom punch on the big
  "99%". The bar must be readable for >= 1.5 s.

---
## ACT B — everyone tries (animator B: S04-S06)

### S04 — "Rich kids dropped their last Lego brick down a drain. My neighbor tried bench-pressing two pickup trucks on his lawn—he's been stuck one inch from the rack for four days." + DROP 2 (Neighbour)
- **b1** "Rich kids dropped their last Lego brick down a drain." — kerb in front of the lavender lot: `richkid1`
  and `richkid2` beside their toy-brick castle (one brick missing at the top, `bar` 99% over it); the last brick
  is fumbled on `s04_b1`, bounces along the pavement and on `s04_clink` ("drain") drops through the drain grate
  (camera whips/punches down to the grate, tiny clink + plop). Kids' faces 'shocked' -> 'horrified'.
- **b2** "My neighbor tried bench-pressing two pickup trucks on his lawn—" — hard cut, WIDE (CAMS 'bench_wide'):
  the `gymbro` flat on the bench on his lawn, arms straight up under a bent barbell carrying TWO stacked pickup
  trucks (red, blue). The whole absurd silhouette must read in one look; quick push-in; metal groan
  `s04_groan`. "DAY 4" sign in the grass.
- **b3** "he's been stuck one inch from the rack for four days." — hard cut: close on the rack hooks and the bar
  hovering just below them (CAMS 'bench_gap'), `bar` 99% sticker with label 'DAY 4' beside the gap; on
  `s04_days` ("four") cut/punch to the cardboard DAY 4 sign (readable >= 0.7 s).
- **drop2** (`drop2` .. `drop2_end`): hard cut to the neighbour's yelling face (CAMS 'bench_face': face >= 300 px,
  'scream', sweat 3, moustache shaking), the trucks' underside looming above, everything vibrating; each
  "almost" the bar jerks up a few pixels toward the hooks and sags back (intense vibrating push-in). At
  `drop2_end` he is still stuck: cut.

### S05 — "Claw machines drop prizes at ninety-nine percent too. Grandma got annoyed, kicked the glass out, crawled inside, and walked home with forty giant teddy bears."
- **b1** "Claw machines drop prizes at ninety-nine percent too." — outside the ARCADE: close on the pink claw
  machine (CAMS 'claw'): the claw carries a teddy toward the chute and on `s05_drop` ("drop") lets go just short
  (`claw_demo`), the teddy plops back on the heap; `bar` ticks 97 -> 99 as it travels and judders. `grandma`
  stands at the joystick, back/side to camera, then turns her head to the lens: 'stern'.
- **b2** "Grandma got annoyed, kicked the glass out," — same place, new angle (CAMS 'kick'): on `s05_kick`
  ("kicked") a stiff straight-leg kick, glass CRASH `s05_crash` on the same frame or 2 frames later, shards fly
  (`kick_glass`), camera shake. Face never changes.
- **b3** "crawled inside," — hard cut (CAMS 'crawl'): her legs sticking out of the machine front, wiggling
  (`crawl_in`), teddies being shoved out past her onto the pavement on `s05_b3`.
- **b4** "and walked home with forty giant teddy bears." — hard cut, tall WIDE (CAMS 'bears'): Grandma marches
  along the pavement toward camera carrying the ABSURD stack of 40 bears on her raised fists (`bear_carry`), the
  stack swaying, happy whistling `s05_whistle`; the `worker` stands by the smashed machine, 'shocked', head
  turning to follow. Slow backward tracking so Grandma stays the same size; her face (deadpan) >= 150 px.

### S06 — "So I tried dunking on a three-foot toddler hoop. I leaped like Jordan, and the ball just kept spinning on the rim—" + DROP 3 (Milo)
- **b1** "So I tried dunking on a three-foot toddler hoop." — Milo's lawn: `milo` stands next to the tiny hoop
  whose rim is at his waist, basketball under one arm, dead serious ('determined'). Wide enough that the height
  joke reads instantly (CAMS 'hoop_wide'); on `s06_three` ("three") a small punch-in on the hoop.
- **b2** "I leaped like Jordan," — EPIC low angle, slow-motion: Milo rises a ridiculous few inches off the grass,
  legs split, ball arm straight up, lens flare/sun behind (whoosh `s06_whoosh`), then slams the ball DOWN onto the
  rim on `s06_slam` (end of "Jordan").
- **b3** "and the ball just kept spinning on the rim—" — close on the rim (CAMS 'rim'): the ball rolls round and
  round the rim, spinning (`ball_on_rim`), rim rattle; `bar` ticks 98 -> 99 with 'tick_from' and judders.
- **drop3** (`drop3` .. `drop3_end`): hard cut: Milo crouched/hopping right at the rim, eyes wide on the ball
  ('scream'/'panic', sweat), hands up either side of it without touching, mouth flapping `world.yell(g)`; the ball
  circles slower each "almost"... and on `s06_boing` (clip end) it pops OUT sideways (sad boing), bar still 99%.
  Hold on Milo's face falling ('stunned') for the last frames.

---
## ACT C — Kevin and the chain reaction (animator C: S07-S10)

### S07 — "It popped right out. I collapsed."
- **b1** "It popped right out." — wide-ish on the lawn: the ball dribbles away across the grass and stops; Milo
  watches it, blank. Music is out (deadpan).
- **b2** "I collapsed." — on `s07_thud` Milo tips forward rigid like a plank and lands FACE-DOWN flat on the
  grass beside the hoop (kit `tip_over` / plank), heavy thud, tiny dust puff, one bounce. Then dead still:
  static camera with a tiny push-in, ball resting nearby (CAMS 'flat').

### S08 — "Five seconds later, my turtle Kevin chomped the ball, belly-flopped through the hoop, and shattered the backboard."
- **b1** "Five seconds later, my turtle Kevin chomped the ball," — low angle at grass level: Kevin plods in past
  Milo's motionless body, blank stare into the lens, and on `s08_chomp` ("chomped") bites the basketball (it
  stays in his mouth, half the size of his head... the ball is big in his jaws).
- **b2** "belly-flopped through the hoop," — EPIC low angle slow-mo (CAMS 'flop'): Kevin airborne, legs spread,
  ball in mouth, same blank eyes, sailing up and over; on `s08_slam` he drops belly-first THROUGH the tiny rim
  (bass slam, camera shake).
- **b3** "and shattered the backboard." — on `s08_crunch` ("shattered") the backboard explodes into red/white/blue
  shards + impact stars (`backboard_shatter`), punch-zoom; Kevin sits in the wreckage, ball rolls out of his
  mouth, blink. Milo's flat body visible at the edge. A `bar` over the hoop flips 99 -> 100 GREEN on
  `s08_crunch`. Hold >= 0.6 s.

### S09 — "One hundred percent. The curse exploded—"
- **b1** "One hundred percent." — the sky: giant `sky_bar` snaps to blinding green 100% on `s09_ding`
  (achievement ding), townspeople below look up / cheer.
- **b2** "The curse exploded—" — on `s09_shatter` ("exploded") the bar SHATTERS into hundreds of sparkling shards
  and golden rays raining over the town; fast zoom-out, shake. Music swells from here to the end.

### S10 — "every vending machine buried Main Street in three years of stuck chips, that guy unleashed a five-year sneeze, and my neighbor finally racked the trucks, yelled "lightweight," and both of his arms popped off and rolled down the driveway."
- **b1** "every vending machine buried Main Street in three years of stuck chips," — on `s10_boom` the vending
  machine fronts blow out (`burst`, `chip_burst`), then Main Street disappears under a rising wave/mountain of
  colourful chip bags (`chip_flood` k 0 -> 1) rolling toward camera; `stu5` rides the wave arms up or is buried
  to the neck, happy.
- **b2** "that guy unleashed a five-year sneeze," — hard cut: the `sneezer` finally snaps forward on
  `s10_achoo`: hurricane ACHOO (`sneeze_gust`), cobwebs + nest blown off, a parked pickup truck (kit
  `props_gym` 'pickup') and chip bags flipped down the street by the gust, trees bending is optional. Then his
  relieved 'happy' face.
- **b3** "and my neighbor finally racked the trucks, yelled "lightweight,"" — the neighbour's lawn: on
  `s10_clang` ("racked") the bar slams into the hooks (k -> 1), he rolls up to standing beside it
  (`stand_after`), turns to camera grinning ('smug'/'laugh'), flexes both arms up on `s10_light`
  ("lightweight"), mouth flap on the word.
- **b4** "and both of his arms popped off and rolled down the driveway." — on `s10_pop1` and `s10_pop2` his arms
  pop off one after the other (pose 'no_arm_r' then 'no_arms', `arms_off`), little pop bursts; whip-zoom to his
  empty shoulders, he keeps grinning, glances down; the two arms tumble and roll away down the driveway toward
  camera/street. FINAL FREEZE on cue `freeze`: the neighbour BIG (face >= 220 px, empty shoulders obvious, racked
  trucks behind him) with both arms rolling in the lower part of the subject zone. Every frame after `freeze` is
  identical; the last caption chunk stays on.

---
## Named cues (audio agent exports all of them in cues.json)
| cue | lands on | picture event |
|---|---|---|
| `s01_bird` | "everything" | bird lands on the cake |
| `s01_inch` | "inch" | zoom punch on the gap |
| `drop1`, `drop1_w1..w4`, `drop1_end` | meme clip in S01 | baker yells |
| `s01_splat` | SFX right after `drop1_end` | cake splats (payoff hold >= 0.7 s after it) |
| `s02_minds` | "minds" | Milo points back |
| `s02_buzz` | "freeze" | error buzz, download card judders |
| `s02_rattle` | "vending" | rattle starts |
| `s02_corner` | "corner" | punch-in on the stuck bag |
| `s02_2021` | "twenty" (of 2021) | punch on the cobwebs |
| `s03_glitch` | "Finish" | sky bar glitch |
| `s03_hundred` | "hundred" | sliver strains |
| `s03_breaks` | "breaks" | zoom punch on 99% |
| `s04_clink` | "drain" | brick drops through the grate |
| `s04_groan` | "bench" | metal groan |
| `s04_days` | "four" | DAY 4 sign |
| `drop2`, `drop2_w1..w4`, `drop2_end` | meme clip in S04 | neighbour yells |
| `s05_drop` | "drop" | claw lets go |
| `s05_kick` | "kicked" | kick |
| `s05_crash` | SFX on/just after "kicked" | glass crash |
| `s05_whistle` | "walked" | whistling starts |
| `s06_three` | "three" | punch on the hoop |
| `s06_whoosh` | "leaped" | slow-mo whoosh |
| `s06_slam` | end of "Jordan" | ball hits the rim |
| `drop3`, `drop3_w1..w4`, `drop3_end` | meme clip in S06 | Milo yells |
| `s06_boing` | SFX right after `drop3_end` | ball pops out (hold >= 0.5 s) |
| `s07_thud` | SFX at end of "collapsed" | Milo hits the grass (hold >= 0.7 s) |
| `s08_chomp` | "chomped" | Kevin bites the ball |
| `s08_slam` | "through" | dunk slam |
| `s08_crunch` | "shattered" | backboard explodes, bar 100% (hold >= 0.7 s after "backboard") |
| `s09_ding` | "hundred" (S09) | sky bar 100% green |
| `s09_shatter` | "exploded" | sky bar shatters |
| `s10_boom` | "buried" | vending machines burst |
| `s10_achoo` | "sneeze" | hurricane sneeze |
| `s10_clang` | "racked" | bar into the hooks |
| `s10_light` | "lightweight" | flex |
| `s10_pop1`, `s10_pop2` | "popped", +0.16 s | arms pop off |
| `freeze` | last word end + 0.15 s | final freeze; END = freeze + 1.4 s |
