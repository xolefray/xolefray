# BRIEF: "Why does your eye randomly start twitching?" (Semigenius-style short)

Read this first. `briefs/DIRECTION.md` is the shot-by-shot direction. Project root: `/home/user/xolefray/twitch`
(ALWAYS absolute paths). Previous film's worked examples: `ref/leg/`.

## The film
~48 s vertical comedy short, 1080x1920, 30 fps, narrated rapid-fire and deadpan-manic in second person ("you").
Milo, on 2 hours of sleep and four neon-green energy drinks, gets a LEFT EYE TWITCH like a broken turn signal (the
eyelid squishes shut/pops open on a tight loop, a tiny ORANGE BLINKER ARROW flashes beside the eye, and a car
turn-signal CLICK plays on every twitch). At the grocery store he rapid-fire winks at a massive BIKER, who blushes
(pink square cheeks), drops his milk (splat) and whispers "Midnight." Panicking, he spasms at an undercover COP
(trench coat, fake blocky mustache, shirt reading NOT A COP) who takes it as the raid signal and spears a banana
shopper into the yogurt fridge. Riot. Milo bolts out the automatic doors, duct-tapes a black napkin over his eye
(= eyepatch), looks like a cartel boss; a black SUV skids up and suited arms yank him in. Warehouse: he's running
the mafia; each mobster question is answered by a twitch (yacht explodes / briefcase slaps a mayor's desk / a
maple-leaf flag swaps to a winking-eye flag). He owns three states and Toronto (glowing red wall map). He chugs a
blue water bottle and swallows a banana whole like a pelican; the twitch stops; dead silence. Forty mobsters stare;
nervous / \ brows, he opens his mouth to confess... the doors explode: the biker with roses and blush. Milo's
RIGHT eye twitches once (click). "Lock the door." Biker grins.

Quality bar: polished, toy-like, reads instantly on a phone: big faces, saturated colour, readable silhouettes,
snappy stiff-but-punchy animation, big bright VFX. THE TWITCH IS THE STAR: whenever the narration is about it,
Milo's eye is big on screen (face >= 300 px), the squish is a full shut on a 3-4 frame cycle, and the orange arrow
blinks beside it. NO MUSIC: narration (ElevenLabs Adam, sped up) + ElevenLabs SFX only (the "sax", "violin" are
short SFX stings, already in the mix). Mix: audio/final_mix.m4a.

## Continuity
1. HERO = Milo (toon `milo`, tired: under-eye bags; tee + jeans). LEFT eye twitches S01-S05; EYEPATCH (black napkin
   square + grey tape strip) on the LEFT eye from S04 b3 to the end. S06: the twitch stops (eye under the patch is
   hidden; the twitch read moves to the patch itself jumping + the blinker arrow; when it stops, the arrow is gone).
   S08: his RIGHT eye twitches once.
2. BIKER: massive (~1.35x), leather vest, bald + beard, pink blush squares from S02 b3 on, back in S08 with roses.
3. WORLD: bright supermarket (aisles, dairy/yogurt fridge, bananas, milk, cereal, automatic doors), the parking lot
   outside, dim mafia warehouse (long table, hanging lamp, double doors, wall map), flash-cut mini sets (yacht at
   sea, mayor's office desk, flagpole against sky).
4. CAST: milo, biker, cop_undercover, banana_guy, shoppers, mobsters (many, identical suits), mayor.

## Style (ORIGINAL designs; NOT Roblox / blocky)
LOW-POLY, FLAT-SHADED, FACETED people, props and sets (style ref `ref/style_ref_character.png`). NO real logos or
brand names on screen: generic neon-green energy cans (a lightning bolt, no brand), no Target logo, generic
supermarket signage ("GROCERY", aisle numbers). Flags: a generic maple-leaf flag is fine.

## Units & frame
Y up, avatar ~5.3 tall, yaw 0 faces +Z. Frame 1080x1920; PHONE SAFE ZONE: key content out of the top 160 px,
bottom 330 px, right 130 px. CAPTION BAND y 1105-1330: no faces or key action there; subjects in y 200-1080,
x 60-950. Faces >= 240 px in close-ups, >= 130 px in mediums; the twitching eye beats >= 300 px.

## Hard rules
- Only edit files you own; scratch in `tests/<your-name>/`. Kit modules are frozen for animators: work around bugs
  in your own file and report them.
- 4 CPU cores are shared: stills at 540x960 while iterating, no video renders.
- Determinism: frames are pure functions of time; seeded RNG per object; never hash(); no state between frames.
- Performance: a frame under ~0.9 s at 1080x1920 (40 mobsters: use the low-detail crowd path).
- Never call ElevenLabs or any generation service; no network downloads. No git.
