# DIRECTION — "In This Town, Every Chest Has a 1-in-137,500 Pirate Token" (10 shots, ~59 s)

The narration has 8 paragraphs; paragraphs 6 and 7 are each split into two shots (S06|S07 at "Finally,", S08|S09 at
"Pop."). Each shot is split into BEATS; a beat starts on the first word of its quoted narration and its cue id is
`s<NN>_b<k>` (b1 = the shot's first word; the CUT sits ~0.07 s earlier). A beat is normally a new camera setup (hard
cut) unless it says "same setup". NAMED CUES (`code` ids) are the words/sounds that picture events must land on.
All times come from `audio/cues.json` — never typed by hand.

Frame rules (1080x1920): caption band y 480-700 (upper-middle); faces + action in y 715-1540, x 60-950; nothing
important in the top 160 / bottom 330 / right 130 px.

---
## ACT A — the hook and the miners

### S01 — "In this town, every chest has a one-in-137,500 chance of dropping the Pirate Token. Whoever finds it gets the entire store for free. See that guy? His squad is getting jumped right behind him. He doesn't care—he's still opening chests in the storm."
- **b1** "In this town, every chest has a one-in-137,500 chance of dropping the Pirate Token." — FRAME 0 IS THE HOOK,
  already in motion, no fade: inside the purple storm edge, `blondie` (deadpan) swings a pickaxe down onto a big
  glowing golden chest in the foreground (impact with sparks on `s01_clink1`, again on `s01_clink2`), and floating
  above the chest a big blazing GOLDEN PIRATE TOKEN slowly turns (the advert of the prize: use the gold token
  with glow + rays, it reads far better than the pale hologram; add `cone` or a slight bob if you like), with the gold `banner` card
  "PIRATE TOKEN / 1 IN 137,500" beside/below it popping in on `s01_odds` ("one"). Purple swirling storm wall fills
  the background. Chest sparkle sound on frame 0. Snappy micro push-in. Guy's face >= 150 px, token >= 260 px.
- **b2** "Whoever finds it gets the entire store for free." — hard cut: the ITEM SHOP exterior (`set_shop`,
  cam 'ext_hero'), the same blazing gold token (scale ~2.6, glow + rays) hovering over the roof sign at SHOP['token_spot'], the giant "$0 FREE" tag does a bounce-stamp on
  `s01_free` ("free") with a cash-register ding. Quick push-in.
- **b3** "See that guy? His squad is getting jumped right behind him." — back to the storm street, wider: on
  `s01_b3` a red `arrow` overlay points at the guy (still swinging, never looking round). On `s01_jumped` whip/rack
  to the background ~7 units behind him: his three teammates (`stu1`, `stu5`, `stu8`) are being tossed through the
  air out of a big cartoon fight dust cloud (limbs, stars, puffs; bonk sounds on `s01_bonk1..3`). Faces 'panic' /
  'scream' / 'dizzy'. Guy stays sharp in the foreground third.
- **b4** "He doesn't care—he's still opening chests in the storm." — punch-in to a medium close-up of the guy:
  totally blank deadpan, one more swing; on `s01_clink3` the chest lid pops open EMPTY (a sad little puff), he
  blinks once and turns to the next chest. A teammate sails across the background behind him.

### S02 — "My name is Milo, and if one teammate pulls it, the whole squad wins. So nobody fights anymore. We're basically coal miners."
- **b1** "My name is Milo, and if one teammate pulls it, the whole squad wins." — sunny street, medium close on Milo
  (helmet on, pickaxe on shoulder, tired deadpan, eye bags = face 'bored'/'deadpan'), walking toward camera; on
  `s02_squad` ("squad") quick pull-back/cut wider to reveal the three squadmates (`carry1`, `stu6`, `stu10`) in
  identical helmets walking in a row beside him.
- **b2** "So nobody fights anymore." — same march, side-on tracking: they trudge straight past a rival kid who waves
  a foam sword / puts his fists up; nobody even looks (he deflates, shrugs).
- **b3** "We're basically coal miners." — front low angle, all four in a row in step, helmets + headlamps on,
  pickaxes over shoulders; on `s02_clink` ("coal") all four swing down in perfect sync onto four chests (heavy
  CLINK-CLINK), lamps flare. Deadpan. Hold the pose to the cut.

---
## ACT B — the town has lost it

### S03 — "Rich kids demolish whole skyscrapers just to break chests faster. My neighbor opened fifty thousand, got nothing, and now yells that everyone who owns it is a paid actor."
- **b1** "Rich kids demolish whole skyscrapers just to break chests faster." — wide: `vince` (shades, smug) in the
  foreground presses a big red plunger / swings a golden pickaxe once on `s03_b1`; behind him the tall blocky
  apartment tower tilts and on `s03_crash` ("skyscrapers") COLLAPSES, raining glowing golden chests onto the street
  (`set_storm.tower_items`, `chest_rain`), camera shake, dust. Chests bounce around him; he does not flinch.
- **b2** "My neighbor opened fifty thousand, got nothing," — whip to the neighbour's lawn (x=+20, storm wall looming
  purple behind): the `neighbor` (tin-foil hat, wild 'panic'/'yell' eyes, sweating) stands by a small heap of
  opened empty chests, arms flung up on `s03_nothing`.
- **b3** "and now yells that everyone who owns it is a paid actor." — punch-in: he jabs a stiff arm at the
  conspiracy CORKBOARD (red yarn, chest photos, "PAID ACTORS") — board fills the frame beside him, the "PAID
  ACTORS" strip readable; on `s03_paid` ("paid") zoom-punch on the strip + marker scribble sound, his mouth
  flapping. Board must be readable for >= 0.8 s.

### S04 — "My grandma tried once, pulled a loading screen, and said her knees don't do those odds."
- **b1** "My grandma tried once, pulled a loading screen," — Grandma's porch (`TOWN['grandma_door']`), medium:
  `grandma` taps one golden chest with her foot/cane on `s04_open` (chest chime, lid opens, light), and on
  `s04_loading` ("loading") she is holding up a flat framed LOADING-SCREEN picture in one stiff arm (sad trombone).
  Stern, unimpressed. The picture must face the camera and be readable.
- **b2** "and said her knees don't do those odds." — slow deadpan push-in on her face; on `s04_knees` she tosses the
  picture over her shoulder (it spins away), turns and walks in; the door slams on `s04_slam` and the picture
  clatters. Payoff visible >= 0.5 s before the cut.

### S05 — "And me? Four days straight with my squad—forty thousand chests, zero tokens. Meanwhile, my turtle Kevin just chewed on rocks."
- **b1** "And me? Four days straight with my squad—forty thousand chests, zero tokens." — slow comedic zoom-out from
  Milo's dizzy, exhausted face ('dizzy' / 'bored') to reveal him buried waist-deep in a MOUNTAIN of opened empty
  chests (`props_pt.chest_pile`) with a few bandage rolls and spoons (worthless loot) on top. The `counter` card
  appears on `s05_forty` ("forty"): CHESTS OPENED counts up to 40,000; TOKENS: 0 stamps on `s05_zero` ("zero").
- **b2** "Meanwhile, my turtle Kevin just chewed on rocks." — hard cut, low close-up: Kevin sitting on a chest on the
  pile, chewing a grey rock (crunch on `s05_crunch`), blank dot eyes, slow blink. Milo's tired face small and out
  of the way in the background looking at him. Dead still camera, tiny push.

---
## ACT C — the last hour

### S06 — "Then came the final Treasure Hour. We ran routes until two minutes left. Nothing."
- **b1** "Then came the final Treasure Hour." — golden hour (`look('gold')`), wide on the street: the gold sky
  `timer` card "FINAL 02:00" slams in on `s06_hour` ("final") in the sky strip and starts counting down (ticking).
  Milo + squad (helmets, pickaxes) in a tense row.
- **b2** "We ran routes until two minutes left." — high-energy: the four sprint in four different directions across
  the street swinging at golden chests (`speed` lines, chest-smash hits on `s06_smash1..4`), chests popping open
  EMPTY one after another, fast whip pans / shaking zoom. Timer keeps ticking down.
- **b3** "Nothing." — hard cut to a dead-still wide: four exhausted miners among a field of empty open chests, a
  tumbleweed-style spoon rolls past. Silence beat. Timer at 00:02... 00:00.

### S07 — "Finally, my whole squad snapped, gave up, and left the party."
- **b1** "Finally, my whole squad snapped, gave up," — twilight, storm edge street (`STORM['edge_street']`, wall
  glowing purple behind): medium wide, Milo on one side, the three teammates on the other; one by one they throw
  their pickaxes down on `s07_drop1..3` (clatter), faces 'bored'/'eyes_shut'/'stern'.
- **b2** "and left the party." — on `s07_leave1`, `s07_leave2`, `s07_leave3` each teammate vanishes in a bright blue
  teleport beam (`props_pt.leave_beam`; body gone after 0.2 s), helmet dropping to the ground where they stood.
  The red `toast` card "3 Players Left the Party" slides in (rows stacking with each bloop). Music cuts out. Milo
  alone with three helmets and pickaxes on the ground; slow deflated push-in on his face ('stunned' -> 'bored').

---
## ACT D — Kevin

### S08 — "Three seconds after they left, Kevin tripped into one rusty leftover chest in the storm."
- **b1** — same twilight spot, storm wind only. Low angle at kerb level (`STORM['alley']`): Kevin waddles slowly
  along the kerb toward a single battered RUSTY chest half-hidden behind a trash can at the foot of the purple
  wall. Milo stands behind, tired, looking down at him. On `s08_trip` ("tripped") Kevin's front
  foot catches the kerb edge; the stumble plays in SLOW turtle time over the 2.5 s to `s08_bonk` (he teeters on
  the kerb, tips nose-down, slides/rolls stiffly forward like a dropped helmet, legs paddling uselessly, face
  still blank) and bonks shell/head straight into the rusty chest exactly on `s08_bonk` (soft bonk; chest rocks,
  lid rattles, small dust puff). Then dead silence to the cut (0.6 s): nothing moves at all. Tight push-in onto Kevin + chest. Kevin >= 300 px wide.

### S09 — "Pop. Out floated the glowing Pirate Token."
- **b1** "Pop." — on `s09_pop`: the rusty lid flies open, a column of dazzling gold light blasts straight up
  (`props_pt.token_pop`), gold flash overlay, camera punch-zoom + shake. Kevin's blank face lit gold, one slow blink.
- **b2** "Out floated the glowing Pirate Token." — the real PIRATE TOKEN rises out of the chest, spinning, to float
  between Milo and the camera (token >= 300 px); the `banner` card "PIRATE TOKEN!" pops on `s09_token` ("Pirate")
  with the choir chord. Reverse/medium on Milo frozen stiff with 'pinpoint' shocked eyes, gold light on his face;
  Kevin stares blankly beside the chest. Purple storm behind for contrast.

### S10 — "Now I own the entire store, Kevin has a golden bandana—and my squad blocked my number."
- **b1** "Now I own the entire store," — bright shop INTERIOR (`set_shop.shop_interior(stock=0)`, shelves completely
  emptied): wide-ish on Milo wearing an absurd haul (crown stack on his helmet-less head, golden cape, golden
  pickaxe), 'smug'/'happy' face, arms full. Snappy zoom-out reveal.
- **b2** "Kevin has a golden bandana—" — quick cut to Kevin wearing the tiny golden pirate bandana, chewing, blank,
  BIG in frame (>= 420 px wide). He sits like a trophy on the empty display pedestal (SHOP['pedestal']) or on the
  counter, so he is at Milo's chest height in the next setup. Sparkle on `s10_bandana`.
- **b3** "and my squad blocked my number." — final setup = THE COVER FRAME. Layout targets (1080x1920): Milo big,
  face >= 260 px, hair top at y 840-900 (crown stack n=2-3 may rise into the caption band, the face may not);
  Kevin with bandana fully visible beside him (screen-left, on the pedestal / a shelf / the counter moved in, his
  head between y 900 and 1300, >= 200 px wide), empty shelves + SOLD OUT sign behind; Milo holds his phone up in
  one hand. On `s10_blocked` ("blocked") the red `blocked` card punches in LOW (centre y ~1440-1450, so it covers
  only Milo's legs and the floor, never a face or Kevin) with the error BZZT, the phone shakes, Milo's 'smug'
  smile turns into an awkward 'nervous_smile', Kevin blinks slowly. The frame at `freeze` is held to the end and
  is the picture the video is posted under: make it the best-looking, most readable frame of the film.
