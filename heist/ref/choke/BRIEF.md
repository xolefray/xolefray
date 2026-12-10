# BRIEF: "Why do you randomly choke on your own saliva?" (Semigenius-style short)

Read this first. `briefs/DIRECTION.md` is the shot-by-shot direction. Project root: `/home/user/xolefray/choke`
(ALWAYS absolute paths). Previous film's worked examples: `ref/twitch/`.

## The film
~48 s vertical comedy short, 1080x1920, 30 fps, narrated rapid-fire and deadpan-manic in second person ("you").
Milo, in a suit, on a fancy candlelit first date, chokes on his own spit (a quick CUTAWAY: a simple side silhouette
of his head/throat with a tiny BLUE DROPLET icon bouncing down the WRONG pipe). Too embarrassed, he holds the cough
in: mouth clamped, his whole head turns EGGPLANT PURPLE, blue TEAR CUBES spray sideways, torso vibrates in the
chair. His date screams "He's been poisoned!" and flips backward out of her chair; two busboys go horizontal like
missiles and spear-tackle the waiter through a dessert cart. His brows snap from panic / \ to cold calculating \ /.
He flops on the tablecloth pointing weakly at the breadsticks: "Tell my mom... I knew too much." Smash cut: yellow
CRIME SCENE tape snaps across the windows, red-blue police lights flood the room. Yellow hazmat crew storms in; the
chef (tall white hat) is carried out horizontally hugging a giant stick of butter; Milo rides out on a rolling
stretcher in sunglasses sipping a green can with a bendy straw. Interrogation room: a fed slaps a red NEW IDENTITY
folder on a metal table; Milo shrugs, scribbles with a giant pen, STAMP. Six months later: grey concrete basement,
single bulb, calendar reading OHIO; Milo in a huge crooked fake mustache; his handler (sunglasses) sets down a glass
of water. He chokes again (instant purple + vibrate); the handler kicks the chair back, drops into a tactical
crouch and aims two pistols at the rusty kitchen faucet: "They found us."

Quality bar: polished, toy-like, reads instantly on a phone: big faces, saturated colour, readable silhouettes,
snappy stiff-but-punchy animation, big bright VFX. THE PURPLE CHOKE FACE IS THE STAR: the same keyframe (clamped
mouth, purple head, tear cubes, vibrating) appears at S02 and S08 and must read in half a second (face >= 400 px).
NO MUSIC: narration (ElevenLabs Adam, sped up) + ElevenLabs SFX only (violin and action stings are short SFX).
Mix: audio/final_mix.m4a.

## Continuity
1. HERO = Milo (toon, in a dark SUIT + tie S01-S05, then plain clothes / hoodie in the basement S07-S08 with the
   crooked fake mustache). Purple choke state S02 (+ still purple-ish S03-S04), S08.
2. DATE: elegant woman in a red dress. WAITER (white shirt, black vest, bow tie), 2 BUSBOYS (white jackets), CHEF
   (white coat, tall toque). HAZMAT crew (yellow suits). FEDS: suits + sunglasses + earpiece; the HANDLER is one fed.
3. WORLD: fancy restaurant (warm candlelight, white tablecloths, windows to the street, entrance, dessert cart,
   breadstick basket), interrogation room (metal table, one lamp, mirror window), Ohio basement (concrete, bulb,
   OHIO calendar, cardboard box, a rusty kitchen sink/faucet).

## Style (ORIGINAL designs; NOT Roblox / blocky)
LOW-POLY, FLAT-SHADED, FACETED people, props and sets (style ref `ref/style_ref_character.png`). NO real logos or
brand names (the green can is generic, no ginger-ale brand).

## Units & frame
Y up, avatar ~5.3 tall, yaw 0 faces +Z. Frame 1080x1920; PHONE SAFE ZONE: key content out of the top 160 px,
bottom 330 px, right 130 px. CAPTION BAND y 1105-1330: no faces or key action there; subjects in y 200-1080,
x 60-950. Faces >= 240 px in close-ups, >= 130 px in mediums.

## Hard rules
- Only edit files you own; scratch in `tests/<your-name>/`. Kit modules are frozen for animators: work around bugs
  in your own file and report them.
- 4 CPU cores are shared: stills at 540x960 while iterating, no video renders.
- Determinism: frames are pure functions of time; seeded RNG per object; never hash(); no state between frames.
- Performance: a frame under ~0.9 s at 1080x1920.
- Never call ElevenLabs generation; no network downloads except where your prompt says so. No git.
