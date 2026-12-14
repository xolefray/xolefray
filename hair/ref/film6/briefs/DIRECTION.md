# DIRECTION — shot by shot (18 shots, one paragraph of narration each)

Times come from `audio/cuts.json` and `audio/cues.json` via `timing.py` (`CUT['S04']`, `CUE['s04_b2']`). Never
hard-code times. Each shot is split into BEATS (b1, b2, ...): a beat starts on the first word of the quoted
sentence, and its cue id is `s<NN>_b<k>` (e.g. `s06_b4`). Sound-effect cues have their own ids (see
`audio/SHOTLIST.md`). A new beat is normally a new camera setup (hard cut) unless it says "same setup".

Framing reminders (1080x1920): caption band y 480-700 stays clear; faces and key action in y 740-1540; nothing
important in the top 160, bottom 330 or right 130 px. Close-up face >= 240 px tall, medium >= 130 px.
Day look: SKY_DAY + LIGHT_DAY + soft shadows. Gold look: SKY_GOLD + LIGHT_GOLD + bloom. Space: SKY_SPACE.

---
## ACT A — cold open, rules, cast (S01-S04)

### S01 Cold open — Toothbrush Kid (Easter egg #1, featured)
- b1 "In this town, every time you tell a lie, you float higher."
  FRAME 0 already shows the anomaly, big: a townsperson (town1) in iron boots mid-rise 2 units above a sunny lawn,
  body ~650 px tall, gold lift lines under the feet, anchor rope from one boot pulled taut to a mailbox, a second
  person (town2) floating higher behind, houses and blue sky. Their ground shadows sit far below them. Over the beat
  town1 keeps rising to the rope's end (rope goes taut with a little bounce); camera rises with them. No fade-in.
- b2 "See that kid up by the clouds?"  Whip-tilt up, cut to the sky: Toothbrush Kid floating beside a fluffy
  cloud, whole body ~300 px, bored. Overlay: bouncing RED ARROW pointing at him (appears on "See").
- b3 "He told his mom he brushed his teeth."  Punch-in: medium close-up, face >= 260 px, 'bored', toothbrush
  clutched to his chest, slow drift and slight rotation.
- b4 "That was three weeks ago."  Same setup, tighter (zoom punch). He slowly turns his eyes to camera (deadpan).
  A tiny bird's nest with one egg sits on his hair (prop-free: a brown box nest + white sphere).
- b5 "Now she sends him sandwiches by drone."  Wider: a white quadcopter DRONE flies in from the right dangling a
  sandwich bag on a string, stops beside him; he raises one rigid arm and takes the bag.

### S02 Milo and the sky economy
- b1 "My name is Milo, and the rules are simple."  Street, medium close-up of Milo (face >= 260 px, 'happy'),
  waving one arm at camera, backpack on, Kevin's head poking out chewing.
- b2 "Everything valuable floats in the sky—cash, diamonds, treasure chests."  Milo points straight up; smooth
  tilt up into a sky full of floating loot (props.loot_field). On the words "cash", "diamonds", "treasure
  chests" (cues s02_cash / s02_diamonds / s02_chests) punch to a hero close-up of each item in turn, glinting.
- b3 "Tell a lie, float up."  Side-on medium of town3 on a lawn: mouth opens ('talk'), pops 3 units up with gold
  lift lines, shadow stays on the grass.
- b4 "Tell the truth, drop back down."  Same setup: blue gravity lines, drops, lands with a squash (scale y 0.92
  for 3 frames), dust puff, 'stunned' face.

### S03 Iron boots and the moon neighbour
- b1 "That's why everyone wears iron boots and anchor ropes."  Low close-up at lawn level: chunky grey iron boots
  stomp CLANK-CLANK (cues s03_clank1/2), a rope knotted to a boot runs to a mailbox. Then tilt up to two
  townspeople (town4, town5) bobbing gently 1 unit up at rope's length, chatting.
- b2 "My neighbor tried lying without boots."  The neighbour in a bathrobe on his lawn, bare feet (no boots),
  'smug' face, says something; at cue s03_launch he rockets straight up out of frame (speed lines, 2D 'speed'
  fx), leaving two slippers spinning on the grass.
- b3 "We still wave at him when we look at the moon."  SKY_NIGHT (bright twilight blue, still readable): town4
  and town5, anchored, wave up casually; whip-zoom up to a huge full moon with the tiny bathrobe neighbour
  (~110 px) drifting across it, waving stiffly back. Space twinkle.

### S04 Grandma
- b1 "My grandma doesn't even lie."  Low-angle hero shot in her backyard (white picket fence): Grandma planted on
  the grass, arms crossed over her chest, 'stern' glare aimed up. Face >= 240 px.
- b2 "She just glares at the sky until the coins fall into her yard."  Slow deadpan push-in on her glare (extreme
  close-up of glasses and eyes for ~1 s), then wide: gold coins and cash rain nervously straight down
  (cue s04_coinrain) into a metal bucket by her feet, clinking; the bucket fills.
- b3 "She says gravity is scared of her."  A floating treasure chest high above trembles, then drops and lands
  politely upright at her feet. End on her deadpan close-up, glasses glint (sparkle fx).

---
## ACT B — Vince, Milo's first lie, Kevin, training (S05-S08)

### S05 Vince
- b1 "And the richest kid in town is Vince."  Slow arrogant crane up along thick gold chains from the ground to
  the floating white-and-gold mansion; Vince on the balcony, 'smug', shades, arms crossed. Royal trumpet sting.
- b2 "Gold anchor boots, floating mansion—"  Insert close-up: his oversized gleaming gold anchor boots on the
  balcony floor (sparkle fx, bloom) for the first three words; then a wide beauty shot of the whole mansion on
  "floating mansion".
- b3 "he hasn't told a truth since third grade."  Medium close-up of Vince leaning on the railing, smirk,
  flicks a coin off the balcony (it falls out of frame). Face >= 240 px.

### S06 Two inches, a penny, a diamond
- b1 "And me? I was terrible at lying."  Milo in his front yard, medium, sheepish ('nervous_smile'), small shrug
  (both arms out to the sides 25 deg).
- b2 "My first try, I said, "I love homework.""  Close-up, face >= 280 px, 'talk'; a bead of sweat.
- b3 "I floated two inches and found a penny."  Side view at grass level: his sneakers hover a hand's width above
  the grass (tiny gold lift lines, clear gap + shadow; squeaky bwoop cue s06_bwoop). Then cut to Milo holding up
  a tiny copper penny, 'deadpan'.
- b4 "Vince laughed so hard he dropped a diamond on my head."  Up-shot: Vince on his balcony above, 'laugh', a big
  cyan diamond slips off the railing. Cut back to Milo: the diamond BONKS the top of his head (cue s06_bonk),
  bounces off, impact stars fx + hard camera shake, face 'dizzy'. The bonk lands at least 0.6 s before the cut.

### S07 Kevin
- b1 "Worse, I had a pet turtle named Kevin."  Hard cut to a deadpan sidewalk-level close-up of Kevin sitting in a
  cracked dent in the pavement, blank dot eyes at camera, Milo's sneakers standing beside him. Music drops out.
- b2 "Forty pounds."  Zoom punch; he sinks a little deeper, a new crack appears (cue s07_thud), dust.
- b3 "Did nothing."  Same setup, dead still for the whole beat except one slow blink.
- b4 "Only ate rocks."  Tighter: he slowly bites a grey pebble, one slow CRUNCH (cue s07_crunch), chews.

### S08 Mirror bootcamp
- b1 "So I trained. I lied in the mirror for hours."  Bedroom: Milo facing the wall mirror (we see his back
  3/4 and his reflection's face), 'determined'; Kevin sits on the bed like a boulder. Training beat kicks in.
- b2 ""I'm eight feet tall.""  Punch-in jump cut 1: Milo points at the mirror with one arm, floats 1 unit up
  (gold lift lines), DING 1.
- b3 ""I invented pizza.""  Jump cut 2 (closer, other angle): both arms pointing, floats 2.5 units, DING 2.
- b4 ""I never check my phone at 3 AM.""  Jump cut 3: he shoots up and bonks his head on the ceiling (DING 3 +
  soft thud), stays pinned there, 'smug'. Cut-in for the last 0.8 s: Kevin on the bed, unmoved, chewing.

---
## ACT C — sky progression and the boss event (S09-S12)

### S09 Rooftops, seagulls, storm, blimp (Easter egg #2 hidden)
- b1 "Soon I was floating past rooftops."  Milo (milo_pack, Kevin's head out the top) rises past sunny rooftops,
  camera rising with him, town below with shadows, 'happy'.
- b2 "I dodged angry sky seagulls,"  Two angry seagulls dive across frame; Milo tilts/ducks (roll 25), feathers.
  "outflew a thundercloud,"  (cue s09_thunder) a dark storm cloud zaps a bolt just behind his feet as he zips
  out to the right, 'panic'.
  "and raided blimps—"  (cue s09_blimp) Milo beside a big blue-and-white blimp grabbing green cash stacks out of
  its open gondola hatch, arms full, 'smile_big'. HIDDEN: the Toothbrush Kid, tiny (80-110 px tall), drifts in
  the far upper-left sky behind the blimp at roughly x 150-300, y 230-430 px, for the whole blimp setup
  (>= 1.2 s). Do not point at him.
- b3 "while Kevin sat in my backpack eating gravel."  Close on the backpack from behind Milo's shoulder: Kevin's
  head out the top, blank, crunching gravel, crumbs falling.

### S10 The sky turns gold
- b1 "Then one night, the sky turned gold."  Street at SKY_NIGHT: four townspeople (and Milo) look up; over the
  beat the sky and light blend NIGHT -> GOLD (set_sky.mix), faces lit warm, long golden shadows.
- b2 "A Mythic Cloud Vault spawned at the edge of space—"  Epic low-angle zoom straight up: the radiant golden
  cloud island at the top of the sky where gold fades into starry black, the VAULT on it throwing beams of
  light (bloom). Deep horn BWAAAM on cue s10_horn.
- b3 "worth ten billion dollars."  Push in on the vault; game-style gold LABEL card pops (overlay 'label'):
  "MYTHIC CLOUD VAULT" / "$10,000,000,000". Last 0.7 s: reaction cut to the crowd, jaws dropped ('shocked').

### S11 The town-wide lie launch
- b1 "The whole town started lying at once."  Wide street: everyone shouting at once, kicking off iron boots and
  untying ropes; by the end of the beat a dozen people rocket upward like fireworks with white speed trails.
- b2 "Vince blasted up first."  Vertical race shot looking up: Vince streaks past camera with a gold trail,
  'smug', gold boots dangling; whoosh.
- b3 "I was dead last, dragged down by my forty-pound turtle."  Bottom of the race: Milo straining upward
  ('strain', sweat 3), his bulging backpack sagging far below his body like an anchor with Kevin peeking out,
  calm, chewing; other racers zip past him upward.

### S12 Lied too hard
- b1 "One by one, everyone lied too hard and shot straight past the cloud into orbit."  Beside the golden cloud
  island with the vault: three flailing townspeople zip past one by one like missiles (cues s12_zoom1/2/3) up
  into the starry black, 'scream'; one waves goodbye. Whip-shake on each.
- b2 "Only Vince and I made it."  Wide on the island: Vince lands on the left with a heavy gold-boot THUNK, cocky;
  Milo flops onto the right edge on his belly, panting, then stands; the glowing vault sits between them.

---
## ACT D — betrayal, Kevin, firework (S13-S15)

### S13 The golden shovel
- b1 "I grabbed the vault—"  Medium: Milo hugs the vault (it is chest-sized, about 2.2 units), 'smile_big', gold
  light on his face.
- b2 "then wham!"  A golden shovel swings in from the left on cue s13_clang: impact flash, hard shake; Milo is
  knocked flat on his back on the cloud, 'dizzy', stars circling.
- b3 "Vince smacked me with a golden shovel, snatched it,"  Low angle: Vince standing over Milo, shovel in one
  hand, yanks the vault up with the other.
- b4 "and yelled, "I'm the greatest kid in the universe!""  Fast push-in on Vince, vault hoisted overhead, 'yell',
  shades on. Gold lift lines and glow flare around him: the lie is pulling him up, his body lifts but the gold
  boots stay planted on the cloud, straps stretched taut.

### S14 Kevin
- b1 "Huge mistake."  Hard cut to cloud level: Kevin at the lip of Milo's fallen backpack, blank eyes. Silence beat.
- b2 "Before he locked his boots, Kevin crawled out of my backpack"  Low tracking shot: Kevin plods very slowly
  across the gold cloud toward Vince's giant gold boot (straps visibly unlocked/straining).
- b3 "and bit clean through Vince's anchor strap."  Tight comedic zoom on the boot: Kevin's jaws clamp the thick
  gold strap, CHOMP on cue s14_chomp, the strap SNAPS (cue s14_snap) with white snap-line fx, both boots stay on
  the cloud as Vince's bare feet lift out of them.

### S15 Firework (Easter egg #3 hidden)
- b1 "Ten years of lies hit Vince at once."  Close-up of Vince: shades fly off, eyes go huge ('scream'), body
  shaking, gold glow building to white (bloom), lift lines everywhere.
- b2 "He blasted into space like a firework,"  Wide looking up into starry space: barefoot Vince rockets straight
  up (cue s15_whoosh) leaving a gold spark trail, shrinks to a dot and bursts into a star twinkle (cue s15_ding).
  HIDDEN: the Toothbrush Kid, tiny (80-110 px), floats calmly in the upper-right starry corner at roughly
  x 760-930, y 230-430 px for the whole setup (>= 1.2 s). Do not point at him.
- b3 "dropping the vault right into my hands."  The vault tumbles down out of the sky into Milo's raised arms
  (cue s15_thump), he staggers, 'smile_big'; Kevin beside him chewing.

---
## ACT E — the truth, home, replay bait (S16-S18)

### S16 The hardest truth
- b1 "I started floating away too—"  Milo hugging the vault with Kevin perched on top drifts up off the cloud
  island, feet kicking, 'panic'; the island shrinks below.
- b2 "so I told the hardest truth I knew."  Close-up, face >= 300 px: he squeezes his eyes shut ('eyes_shut').
- b3 ""Honestly, I'm completely broke.""  Same close-up, deadpan delivery ('deadpan', mouth small). Record
  scratch on cue s16_scratch. Then on cue s16_drop blue gravity lines ignite and he drops out of frame like a
  stone (Kevin and vault with him), leaving a puff.

### S17 Home
- b1 "Gravity slammed back on."  Falling shot: Milo + vault + Kevin streak down through clouds, speed lines, the
  sky blends GOLD -> DAY as they fall.
- b2 "I landed right in my yard with ten billion dollars."  Impact in the front yard on cue s17_thud: crater,
  dust, shake; Milo sitting in the crater hugging the vault, 'stunned', Kevin on top chewing, a few coins bounce.
- b3 "Now Kevin has a gold pond,"  Wholesome wide of the yard (town_items(pond=True)): a gleaming solid-gold pond,
  Kevin floating in it wearing a tiny gold crown eating a gold nugget; Milo ('happy') and Grandma (teacup)
  standing beside it. Triumph music.
- b4 "and Vince waves at us from the moon."  Milo and Grandma wave up; zoom to a pale daytime moon: tiny barefoot
  Vince waving, and next to him the bathrobe neighbour waving too (callback).

### S18 Replay bait
- b1 "Oh, and the toothbrush kid?"  Hard cut: close-up of the Toothbrush Kid beside his cloud, half-eaten sandwich
  in one hand, toothbrush in the other, deadpan to camera. Face >= 300 px. Mystery chime.
- b2 "He was hiding in three shots of this video."  Same setup, slow push; he takes one bite of the sandwich,
  raises his eyebrows ('raised_brow').
- b3 "Did you spot him?"  Snappy zoom into his face; overlay END CARD "DID YOU SPOT HIM" / "ALL 3 TIMES?" pops in
  the lower-middle (y ~1120-1400). From cue s18_freeze to END every frame is identical (freeze). No black.
