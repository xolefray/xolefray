# The Fog Horn (Part 1) — Script & Animation Blueprint

## Animation & Production Style Blueprint

To match the look and retention pacing of the reference video, build the production around these Roblox Studio and editing specs:

* **Rigs & Environments:** Classic blocky **R6 Roblox characters** placed in clean, low-poly environments (straight sightlines, simple geometric props, high-contrast silhouettes). Avoid realistic PBR textures—flat, slightly stylized surfaces keep the characters readable on mobile screens.
* **2D Swappable Face Decals (No Lip-Sync):** Characters do not lip-sync to the first-person voiceover. Swap static 2D face decals on sharp beats—neutral flat line, small "o" gasp, furrowed panic, squiggly dread mouth, deadpan stare, and wide uncanny grin—with brief white-eyelid blinks for eerie emphasis.
* **Minimalist R6 Motion & Part-Scaling Horror:** Keep movement crisp and slightly stiff (standard R6 run cycles, rigid pointing arms, sliding drags). For body horror, skip complex particle VFX and rely on **direct part manipulation**: swap a simple custom mesh onto the head/jaw and smoothly tween-scale the neck, torso, or limbs along one axis.
* **Camera & Cut Rhythm:** Vertical **9:16 framing** with hard cuts every **1.5–3 seconds** synced to narration clauses. Alternate between tight facial close-ups, high-angle wide establishing shots to show distance, straight-line tracking shots during chases, and rapid shot-reverse-shot cuts for the climax.
* **Lighting Shift:** Open in muted daylight/overcast haze, then shift the Roblox `Atmosphere` and lighting toward deep dark blue night with harsh, high-contrast **spotlight cones** and glowing warning beacons during the final countdown.
* **Audio & Captions:** Fast, urgent first-person voiceover with zero filler words; low ambient horror drone paired with literal, cut-synced SFX (horn blasts, mechanical chains, electrical snaps, dead silence drops). Use centered, bold all-caps 2–3 word captions in white with a black stroke, highlighting the active word in **yellow**.

---

## Full Script: "The Fog Horn" (Part 1)

**Estimated Runtime:** ~2:45–2:55

### 0:00–0:13 | BEAT 1: THE RULE & IMMEDIATE CRISIS

> **VO:** "In this town, when the fog horn blows three times, the drawbridge lifts in four minutes. After that, the tower guards flood the bridge with fire—because the things in the fog only need one person to cross. It just blew three times. And I'm a mile out on the pier. It's two in the afternoon. The fog never rolls in before midnight. Today, the ocean turned white at noon."

* **Visual / Animation:**
  * *Cut 1:* Tight close-up on **Eli** (blocky R6 teen, dark blue windbreaker, freckles) snapping his head up; face decal swaps from neutral to panicked squiggly mouth.
  * *Cut 2:* Low-angle static shot of a rusty fog horn mounted on a concrete watchtower, vibrating slightly as it blasts.
  * *Cut 3:* Wide shot of a heavy iron drawbridge and cliffside town behind glowing amber floodlights.
  * *Cut 4:* High-angle aerial shot looking down a long, straight concrete causeway disappearing into a thick wall of white Roblox `Atmosphere` fog—Eli and his friend look tiny at the far end.
  * *Cut 5:* Quick close-up on Eli's friend **Marcus** (orange hoodie, backwards cap), brows furrowed.
* **SFX:** Deep, echoing fog horn (*BRRRRMM—BRRRRMM—BRRRRMM*), low tense synth drone fading in, distant ocean wind.

---

### 0:13–0:27 | BEAT 2: PROTAGONIST, ALLY & CHEKHOV'S RULE

> **VO:** "I'm Eli. I'm seventeen. My best friend Marcus and I pull crab traps at the end of the old causeway—the last concrete pier before open water. Marcus has one rule when the mist comes in. 'If you hear someone call your name from behind,' he says, 'don't look back. Once it sees your eyes, it knows who's waiting for you.'"

* **Visual / Animation:**
  * *Cut 1:* Medium shot of Eli standing beside wooden crab cages; neutral decal face.
  * *Cut 2:* Medium shot of Marcus tossing a rope coil down, turning to face Eli.
  * *Cut 3:* Over-the-shoulder shot of Marcus raising one rigid R6 finger in warning; face decal swaps to dead serious flat line.
  * *Cut 4:* Tight close-up on Eli's wide, uneasy eyes—slight slow camera push-in on *"knows who's waiting for you."*
* **SFX:** Rope thud, subtle metallic creak from the pier, soft unsettling piano note.

---

### 0:27–0:58 | BEAT 3: THE ENFORCER, FLASHBACK & STAKES

> **VO:** "Our town sits on a cliff behind a steel drawbridge. Keeper Vance runs that bridge from the concrete tower, and he pulls the horn himself. Nine years ago, he was the only man who made it back across after the fog hit—minus his left arm. That's why they gave him the lever. In nine years, he has never once stopped the bridge from rising. My older brother Caleb used to work the traps with me. Two winters ago, a kid's boot got wedged in the metal grate right as the horn blew. Caleb ran back, pried him loose, and shoved him over the line. Then Vance pulled the lever. The bridge went straight up. We watched Caleb stand on the edge until the fog swallowed him. Vance called it the law. Nobody argued. Now it's just me, Mom, and my little brother Toby. He's eight. Every afternoon, Toby waits at the yellow barrier holding a red flashlight until he sees me cross."

* **Visual / Animation:**
  * *Cut 1:* Wide pan across the cliffside chain fence and concrete control tower.
  * *Cut 2:* Close-up inside the tower on **Keeper Vance** (olive coat, gray hair, empty left sleeve pinned flat, cold flat-line mouth decal) resting his right hand on a steel lever.
  * *Cut 3 (Flashback — slightly desaturated/colder lighting):* Close-up on **Caleb** (red parka, bloodshot worried eyes decal). Cut wide to a small R6 kid sitting stuck on the bridge grate. Caleb runs stiffly into frame, pulls the kid up, and shoves him across the painted yellow safety line.
  * *Cut 4:* Cut to Vance pulling the lever down. Cut back to the massive drawbridge slab tilting upward as Caleb stands frozen on the far ledge; fog density tweens upward until his silhouette vanishes.
  * *Cut 5 (Present):* Family portrait shot outside a low-poly house—Eli, Mom, and small R6 **Toby** in a yellow rain jacket.
  * *Cut 6:* Medium shot of Toby standing behind the yellow barrier bar at the town entrance, holding a glowing red blocky flashlight.
* **SFX:** Heavy steel lever *CLUNK*, industrial chain rattle, howling fog wind, soft pulsing heartbeat underneath.

---

### 0:58–1:34 | BEAT 4: THE SPRINT & THE MIMICS

> **VO:** "Marcus dropped his trap and we ran. A mile is a long way on wet concrete. The fog hit us like a wall—so thick I could barely see three streetlamps ahead. I counted the seconds in my head. Behind us, the orange lamps started snapping off. One. By. One. Not flickering. Dying in a straight line—like something tall was walking past them. Then people stepped out of the white. They didn't sprint. They just walked—barefoot, soaking wet, heads tilted sideways like their necks were broken. I knew them. Old Mrs. Halvorsen who missed the horn in October. The Baker brothers from last spring. And Marcus's older sister, Tessa, who vanished off the docks a year ago. She was still wearing her yellow raincoat. 'Marcus,' she whispered. 'Help me. I'm so cold.' Marcus stopped dead. I grabbed his jacket and yanked him forward. 'That's not Tessa!' I yelled. 'Tessa's gone!' 'She's wearing my scarf!' he shouted. 'They wear whatever you left out here! Run!'"

* **Visual / Animation:**
  * *Cut 1:* Marcus drops the cage; both boys spin and break into classic blocky R6 sprint loops down the straight causeway.
  * *Cut 2:* POV camera looking straight back down the empty bridge—orange streetlamp bulbs snap to black one by one in rhythm with *"One. By. One."*
  * *Cut 3:* Wide shot of four R6 figures stepping out of the dense white mist in slow, stiff walk cycles—every head rotated 45 degrees sideways (`Rotation Z = 45`).
  * *Cut 4 (Rapid 1-second portraits):* Tight close-up on Mrs. Halvorsen (smiling decal); cut to identical Baker twins (blank staring decals); cut to **Tessa** (yellow raincoat, dark striped scarf, gentle smiling decal).
  * *Cut 5:* Marcus skids to a stop, horrified "o" mouth decal. Eli snaps back into frame, grabs Marcus's torso/arm, and yanks him. Rapid shot-reverse-shot close-ups of their angry/panicked faces during the argument.
* **SFX:** Slapping footsteps on wet concrete, heavy electrical *THUNK—THUNK—THUNK* as streetlamps die, eerie hollow echo on Tessa's whisper.

---

### 1:34–1:58 | BEAT 5: THE TRANSFORMATION & THE MISTAKE

> **VO:** "Behind us, Tessa stopped walking. Her tilted head snapped straight up with a crack that echoed off the water. Her neck started stretching—longer and longer—until her face hovered above the streetlamps. Her jaw unhinged straight down to her collarbone. Inside, it was pitch black—except for rows of pale, wet fingers reaching out of her throat. Then she bent backward and ran. That's when I heard it. Right behind my ear. My brother Caleb's voice. 'Eli. Wait for me.' I didn't mean to. My neck just moved. I looked back—for half a second. Caleb was standing ten feet behind me. Smiling. Staring straight into my eyes."

* **Visual / Animation:**
  * *Cut 1:* Wide shot down the causeway—Tessa halts dead center.
  * *Cut 2:* Tight close-up on Tessa's head snapping to `0` degrees upright. Swap face decal to hollow black void; tween-scale a blocky neck cylinder upward so her head rises past the top of the streetlamp post, while a vertical black jaw mesh drops down onto her chest with simple pale finger-prongs protruding from inside.
  * *Cut 3:* Low-angle shot as Tessa's limbs stretch and she charges forward in a jittery, sped-up run cycle.
  * *Cut 4:* Tight side-profile close-up of Eli running—suddenly his head rotates backward over his shoulder.
  * *Cut 5:* Hard cut to **Caleb** in his red parka standing motionless ten feet back in the fog—deadpan wide smile decal, staring straight into the camera lens. Quick micro-zoom into his black eyes.
* **SFX:** Loud bone *CRACK*, wet stretching squelch, distorted inhuman shriek, then sudden **audio drop-out** into a crisp whisper (*"Eli. Wait for me."*) followed by a sharp horror sting.

---

### 1:58–2:30 | BEAT 6: THE COUNTDOWN, THE SACRIFICE & THE JUMP

> **VO:** "Two minutes. The steel bridge loomed out of the mist, spotlights slicing through the white. One minute. The iron chains screamed and the drawbridge began tilting up. We were twenty seconds short. The gap opened—three feet, five feet, seven feet. Marcus slipped on the wet concrete. I skidded back and grabbed his wrist—something pale shot out of the fog and latched onto his ankle. Marcus didn't even scream. He shoved my chest as hard as he could. 'Jump!' he yelled. 'Don't let it cross!' His eyes went wide as the mist yanked him backward into the dark. I didn't think. I ran and threw myself off the concrete. My hands slammed onto the rising steel lip. I clawed myself over and rolled onto the town side just as the bridge locked vertical. Fire cannons roared behind me, turning the fog orange. I was safe."

* **Visual / Animation:**
  * *Cut 1:* Lighting shifts deep dark blue. High-contrast white spotlight cones sweep across the fog as Eli and Marcus sprint over the bridge incline.
  * *Cut 2:* Close-up of the giant steel gears and chains rotating; the bridge deck slowly tilts upward, opening a dark drop beneath.
  * *Cut 3:* Marcus's R6 rig tips flat onto his back. Eli kneels beside him—a pale elongated blocky hand shoots from off-screen onto Marcus's foot.
  * *Cut 4:* Close-up of Marcus's determined grimace as he shoves Eli forward; cut wide as Marcus slides rapidly backward into the solid white fog wall and disappears.
  * *Cut 5:* Side-profile shot of Eli sprinting off the ledge, lunging across the widening gap, catching the raised metal edge, and pulling himself over as the steel slab locks upright at 90 degrees.
  * *Cut 6:* Bright orange fire glow washes over the fog wall behind the raised bridge.
* **SFX:** Blaring countdown horn, grinding metallic chains, sudden wet drag, heavy steel slam, roaring flamethrower whoosh—fading into quiet, relieved breathing.

---

### 2:30–2:53 | BEAT 7: THE CLIFFHANGER TWIST

> **VO:** "I lay there gasping. Footsteps ran up and tiny arms wrapped tight around my waist. It was Toby. Still clutching his red flashlight. 'You're okay,' he whispered into my jacket. 'You made it.' I let out a breath and put my hand on his head. Then the red alarm started screaming from the tower. Up on the rail, Vance wasn't looking at the fog. He was pointing his rifle straight at me. I looked up across the plaza. Behind the yellow chain barrier, Mom was holding someone back with both arms—crying, screaming my name. It was Toby. Holding a red flashlight. Slowly, the boy hugging my waist tilted his head ninety degrees until it clicked. He looked up at me with a wide, dead smile—and spoke in Marcus's voice. 'You looked back.'"

* **Visual / Animation:**
  * *Cut 1:* High-angle shot of Eli catching his breath on the safe pavement; small R6 Toby runs into frame holding a glowing red flashlight and hugs Eli's torso. Eli's face swaps to relieved smile.
  * *Cut 2:* Red rotating alarm lights flash across the plaza. Cut up to the tower—Vance leans over the rail aiming a rifle straight down at Eli.
  * *Cut 3:* Eli's face snaps to confused shock. Cut across the square to the yellow barrier—Mom is gripping the **real Toby** (identical yellow jacket, red flashlight, crying open-mouth decal) as he strains toward Eli.
  * *Cut 4 (Final Shot):* Tight, terrifying close-up on the "Toby" standing right in front of Eli. His head slowly rotates **90 degrees sideways** (`Rotation Z = 90`). Face decal snaps to an unblinking wide grin as a red alarm flash lights up his face.
  * *Cut 5:* **Hard cut to black** on the final word *"back."*
* **SFX:** Shrill red klaxon alarm, sharp rifle *CLICK*, tense rising violin screech, sudden dead silence before a loud neck *CLICK*, distorted Marcus-voice line, massive bass boom on black screen.