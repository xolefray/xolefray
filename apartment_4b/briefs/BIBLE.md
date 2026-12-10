# The Red Signal (Part 1) — Script & Animation Notes

**Estimated Runtime:** ~2:50–3:00 (vertical 9:16 Roblox R6 horror Short)

## Story-Specific Animation & Roblox Studio Style Notes

Build this using the same blocky **R6 rig + 2D swappable face decal + 1.5–3s hard-cut** pipeline, with four low-effort effects tailored to this premise:

* **Upward Snow (`ParticleEmitter`):** Attach a simple white dot `ParticleEmitter` above the ground with `Acceleration = Vector3.new(0, 12, 0)` so snowflakes visibly drift *upward* into a dark navy `Atmosphere` sky.
* **The Breath Tell (Visual Clue for Viewers):** Place a small white puff `ParticleEmitter` in front of every living character's mouth. Turn it **off** on all mimics, and attach a thin, slow gray smoke `ParticleEmitter` inside the mimic's ear/head for the reveal shots.
* **R6 Part-Scaling Horror (Ribcage Crawler):** Skip complex skeletal rigging—simply weld 10–12 thin white `Part` blocks inside the mimic's torso. On the transformation beat, swap the orange-vest torso to a split-open version, rotate the legs/arms backward, and tween-fan the white rib parts outward while adding a yellow `Spark` emitter against the iron rails.
* **The 2D Decal Twist:** Give Conductor Graves a signature **left milky-white blind eye + scar** face decal in the flashback, and keep his face shadowed under his cap brim when he enters the caboose—then swap to an unscarred **twin black-dot eyes + wide grin** decal when he steps under the overhead lamp.

---

## Full Beat-by-Beat Script

### 0:00–0:14 | BEAT 1: THE RULE & IMMEDIATE CRISIS

> **VO:** "In this town, when the track lights flash red, the last armored train leaves in three minutes. After that, the steel doors lock—because the things under the snow hate the ridge lights, and they'll do anything to ride up into town. The lights just turned red. And I'm a mile down the tracks. It's only four o'clock. The lights never flash before sundown. Today, the snow started falling upward."

* **Visual / Animation:**
  * *Cut 1:* Tight close-up on **Noah** (blocky R6 teen, dark green parka, gray beanie, puff of white breath); red light washes over his face as his decal swaps from neutral to wide-eyed panic.
  * *Cut 2:* Static low-angle shot of a tall iron railway signal post—two big circular bulbs snap from green to harsh glowing **red**.
  * *Cut 3:* Wide shot of a heavy, steel-plated train idling on tracks beneath a snowy cliffside town.
  * *Cut 4:* High aerial shot looking down a long, straight snow-covered rail bed cutting through pitch-black pines—Noah and his friend look tiny at the bottom.
  * *Cut 5:* Extreme close-up of white snowflakes drifting slowly *upward* past Noah's face into a dark overcast sky.
* **SFX:** Loud metallic railway crossing *CLANG—CLANG—CLANG*, sharp electrical buzz as lights turn red, low sub-bass horror drone fading in.

---

### 0:14–0:28 | BEAT 2: PROTAGONIST, ALLY & CHEKHOV'S RULE

> **VO:** "I'm Noah. I'm seventeen. My best friend Sam and I clear frozen ice off the lower switch tracks—the last mile before the dead pines. Sam has one rule down here. 'If you ever see someone standing still on the rails,' he says, 'check their breath. At twenty below, everything alive breathes white smoke. No breath—run.'"

* **Visual / Animation:**
  * *Cut 1:* Medium shot of Noah chipping ice off a railway switch lever with a blocky shovel; clear white breath puffing steadily in front of his mouth.
  * *Cut 2:* Medium shot of **Sam** (tan jacket, earflap hat, heavy backpack) leaning on his shovel, turning toward Noah.
  * *Cut 3:* Tight over-the-shoulder close-up of Sam pointing rigidly toward the pine treeline; face decal shifts to dead-serious flat line as a thick cloud of white breath drifts past the camera.
  * *Cut 4:* Quick cut to a motionless, dark R6 silhouette standing far down the snow-covered tracks—zoom in slightly on its face: zero breath in the cold air.
* **SFX:** Metal shovel scraping ice, crisp freezing wind howl, single low eerie piano note on *"No breath—run."*

---

### 0:28–0:58 | BEAT 3: THE ENFORCER, FLASHBACK & STAKES

> **VO:** "Our town sits on a frozen ridge, with one armored train climbing the cliff. Conductor Graves runs the engine himself. Ten years ago, his car derailed in the lower woods. He was the only man who crawled back alive—frostbite took his left eye, leaving it milky white and blind. That's why they gave him the lever. In ten years, he has never held the brake. Last November, a rookie slipped on the ice right as the lights flashed. My older sister Claire ran back and shoved him through the doors. Then Graves slammed the steel latch right in her face. We never saw Claire again. Now it's just me, Dad, and my little sister Maya. She's seven. Every evening, Maya presses her mittens against the ridge station glass until she sees me step off."

* **Visual / Animation:**
  * *Cut 1:* Wide establishing shot of the steep cliffside rail track winding up toward glowing warm town lights on the ridge.
  * *Cut 2:* Close-up inside the armored cab on **Conductor Graves** (navy conductor coat, peaked cap, scarred **milky-white left eye** decal, stony flat mouth) gripping the brass throttle.
  * *Cut 3 (Flashback — cold blue desaturation):* Small R6 rookie splayed flat on icy gravel outside the train. **Claire** (maroon parka, knit scarf, determined furrowed brows) sprints stiffly out, grabs the rookie, and shoves him onto the boarding deck.
  * *Cut 4:* Cut to Graves pulling the iron door lever down. Heavy steel doors slide shut in front of Claire's terrified "o"-mouth face. Cut wide to Claire standing alone in the glowing red taillight mist as the train pulls away.
  * *Cut 5 (Present):* Warm interior shot of the ridge station—little R6 **Maya** (bright purple puffer jacket, pink mittens) pressing both blocky hands flat against a frosted windowpane, smiling decal.
* **SFX:** Heavy steel lever *CLUNK*, pneumatic air-brake hiss, cold howling gale, muted heartbeat thumping underneath.

---

### 0:58–1:32 | BEAT 4: THE SPRINT & THE MIMICS

> **VO:** "Sam dropped his shovel and we ran. A mile on icy gravel burns your lungs. Snowflakes floated straight up into the black sky. Behind us, the wooden ties started snapping—one by one—like something massive was walking the rails. Then people stepped out of the pines and lined the tracks. Barefoot. Staring straight ahead. I knew them. Old Pete from January. The Miller twins from last spring. And Sam's dad, who vanished two winters ago, still wearing his orange vest. 'Sam,' he called, flat like a broken radio. 'Stop a second. Your boot's untied.' Sam slowed down. 'Noah—he's breathing! I see smoke!' I grabbed Sam's collar and yanked him forward. 'That's not coming from his mouth!' Thin gray smoke was curling slowly out of his ears."

* **Visual / Animation:**
  * *Cut 1:* Sam drops his shovel; both boys spin and break into crisp blocky R6 sprint loops down the center of the rails, heavy white breath trails behind them.
  * *Cut 2:* Low ground-level shot looking back down the tracks—wooden railroad ties crack and splinter one after another toward the camera (`CRACK—CRACK—CRACK`).
  * *Cut 3:* Wide tracking shot as stiff R6 figures step from behind pine trunks and stand motionless along both rails—all barefoot, zero breath clouds.
  * *Cut 4 (1-second rapid portraits):* Old Pete (blank stare decal); identical Miller twins (unblinking); **Sam's Dad** (bright neon orange safety vest, gentle flat smile decal).
  * *Cut 5:* Sam skids to a stop, hopeful gasp decal. Noah whips back, grabs Sam's shoulder, and shakes him—rapid shot-reverse-shot close-ups.
  * *Cut 6:* Extreme close-up on Sam's Dad's face—his mouth is sealed shut, completely clear, while thin wisps of **gray smoke** drift lazily out of his ear and eye edge.
* **SFX:** Crunching snow footsteps, loud snapping wood *CRACK—CRACK—CRACK*, static-filtered hollow voice for Sam's Dad, rising high-pitched tinnitus ring on the smoke reveal.

---

### 1:32–1:54 | BEAT 5: THE TRANSFORMATION

> **VO:** "Behind us, Sam's dad stopped pretending. His elbows and knees popped backward with a gunshot crack. He dropped chest-first onto the steel rails—and his ribcage split wide open down the front of his orange vest. Twelve long, pale ribs unfolded like spider legs, stabbing straight into the wooden ties. Sparks flew off the iron rails—and then he crawled after us faster than a locomotive."

* **Visual / Animation:**
  * *Cut 1:* Medium shot of Sam's Dad stepping dead-center between the iron rails; his face decal snaps to an empty hollow black void.
  * *Cut 2:* Sharp frame-cut as his R6 arms and legs rotate backward at harsh angles and his torso slams horizontal onto the tracks.
  * *Cut 3:* Close-up of the orange vest splitting vertically down the center; rows of long, pointed white blocky rib-parts fan outward and stab downward into the snow and timber.
  * *Cut 4:* Low-angle tracking shot right on the rails as the stretched rib-crawler skitters forward at jittery high speed, throwing bright orange `Spark` bursts off the steel rails.
* **SFX:** Dry bone *SNAP*, wet tearing rip, metallic scraping screech like train brakes locking up, frantic skittering rhythm.

---

### 1:54–2:25 | BEAT 6: THE COUNTDOWN & THE BOARDING

> **VO:** "One minute. We rounded the bend—and there was the armored train, floodlights cutting through the upward snow. Thirty seconds. The air brakes hissed and the steel wheels started turning. The creature shot past the milepost right behind us, tearing up splinters. I sprinted and threw myself onto the moving rear deck, slamming against the iron rail. I reached one hand back into the snow. Sam was ten feet behind me, running flat out—inches from my fingertips. Then two huge, pale hands shot straight up through the snow beneath the tracks, wrapped around his ankles, and yanked him underground. The snow sealed flat over him. No scream. Just silence. I threw myself inside the caboose and slammed the steel latch shut. The lock light clicked green. The train climbed the cliff. I made it."

* **Visual / Animation:**
  * *Cut 1:* Lighting shifts to pitch-black night pierced by two blinding white locomotive headlight cones sweeping across the upward-drifting snow.
  * *Cut 2:* Tight shot of massive iron train wheels groaning and slowly rolling forward; side steel shutters clank shut.
  * *Cut 3:* Side-profile action shot of Noah lunging off the gravel, catching the rear caboose railing, and rolling onto the moving steel platform.
  * *Cut 4:* Over-the-shoulder POV from the moving deck—Noah's blocky hand stretches out toward Sam sprinting hard through the snow just feet away.
  * *Cut 5:* Suddenly two elongated pale blocky arms burst straight up out of the snowpack between the ties, clamp onto Sam's legs, and tween-pull him straight down vertically until only flat undisturbed snow remains.
  * *Cut 6:* Noah scrambles backward through the steel door and slams the heavy bolt closed. Indicator light above the door flips from red to **green**.
* **SFX:** Blaring countdown train horn, hissing steam, heavy iron thud, sudden muffled *THUMP* and total **audio drop-out** when Sam vanishes under the snow, heavy steel door slam and latch *CLICK*.

---

### 2:25–2:56 | BEAT 7: THE CLIFFHANGER TWIST

> **VO:** "I collapsed onto the floor, gasping thick white clouds in the freezing car. Six other workers huddled on the benches, panting white fog. The front bulkhead slid open. Conductor Graves stepped in with his shotgun, scanning our faces. He stopped over me and lowered the barrel. 'Anyone else out there?' I shook my head. 'Just Sam.' Graves sighed. 'Good. Then we're clean.' I froze. The car was twenty below. Every single worker was breathing white fog. Graves had none. Then a thin curl of gray smoke drifted out of his left ear. He stepped under the overhead light—and I looked up into his face. The white scar was gone. Both eyes were pitch black. Graves noticed me staring. His mouth stretched into a wide, dead grin. As the train screeched into Ridge Station—right in front of Maya pressing her mittens against the glass—he slammed the override switch to unlock every door, and spoke in Claire's voice. 'Hi, Maya. Did you miss me?'"

* **Visual / Animation:**
  * *Cut 1:* Warm flickering overhead yellow lamp inside the frosted caboose. Noah sits slumped against the steel door; six R6 workers sit on wooden benches—heavy white breath clouds drifting from every single mouth.
  * *Cut 2:* The heavy front bulkhead slides open. **Graves** steps into the dim doorway backlit by shadow (cap brim hiding his eyes), holding a blocky double-barrel shotgun.
  * *Cut 3:* Low-angle shot looking up at Graves as he lowers the barrel. Noah shakes his head, crying decal, big puff of white breath.
  * *Cut 4:* Close-up on Graves's lower face as he exhales—**zero white breath**. Camera holds half a second as a slow, thin curl of **gray smoke** drifts out from beside his left ear.
  * *Cut 5:* Graves steps half a pace forward into the harsh yellow lamp cone. Camera snaps to a tight close-up of his full face: **the white blind eye and scar are completely gone**—both eyes are solid pitch-black dots. His mouth decal snaps from neutral to an unblinking, ear-to-ear dead grin.
  * *Cut 6:* Quick flash cut through the caboose window to the bright Ridge Station platform—little **Maya** smiling, pressing her pink mittens against the station glass right outside the doors.
  * *Cut 7 (Final Shot):* Graves's blocky hand slams down on a glowing red wall switch labeled **DOOR OVERRIDE**. Cut back to his grinning black-eyed face as the train doors hiss open behind him.
  * *Cut 8:* **Hard cut to black** on the word *"me?"*
* **SFX:** Shaky relieved breathing, screeching metal bulkhead, slow creeping string riser, sudden **dead silence** on *"Graves had none,"* faint hiss of smoke, loud buzzing button *CLACK*, pneumatic door hiss, eerie distorted feminine voice for Claire's line, massive bass drop on black screen.