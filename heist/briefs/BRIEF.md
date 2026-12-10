# BRIEF: "When you play way too much GTA 6" (Semigenius-style short)

Read this first. `briefs/DIRECTION.md` is the shot-by-shot direction. Project root: `/home/user/xolefray/heist`
(ALWAYS absolute paths). Previous film's worked examples: `ref/choke/`.

## The film
~42 s vertical comedy short, 1080x1920, 30 fps, narrated rapid-fire and deadpan-manic in second person ("you").
Milo, bloodshot after 90 hours of an open-world crime game, drops a glowing controller and whip-pans into a heist:
kicks open a jewelry store door in a LOPSIDED black ski mask holding a claw hammer. His hammer BOUNCES off the
reinforced glass case straight into his forehead (chunky red bump pops), alarm light spins, he grabs ONE cheap
watch off a "50% OFF" stand and bolts. Video-game WANTED STARS (2D HUD, top-right) blink on: two stars. He crouches
inside a minuscule bush behind a fast-food joint (red dumpster), butt sticking out; a helicopter SPOTLIGHT cone
snaps onto his denim backside, third star. He floors a beat-up silver hatchback into a car wash tunnel (spinning
blue brushes, foam), rolls out spotless with sparkles, smug grin -> pull-back: EIGHT police cruisers in a
semicircle, lights flashing. He dives out, gets tased (two yellow wires, zaps), locks rigid horizontal on the
asphalt, vibrating, shoving a brown candy bar in his mouth beside a floating red HP bar that stays EMPTY. Backseat
of a cruiser: cuffed, serene smile. SMASH CUT: a jail cell door CLANGS shut in his face; on a metal bunk, deadpan,
he frantically jabs an invisible controller with his cuffed thumbs. Hard cut to the end MID-CLICK (loops to frame 0).

Quality bar: polished, toy-like, reads instantly on a phone: big faces, saturated colour, readable silhouettes,
snappy stiff-but-punchy animation, big bright VFX. THE GAME HUD (blinking yellow wanted stars, red HP bar) carries
the premise: big, crisp, generic shapes in the top-right safe area.
NO MUSIC: narration (ElevenLabs Adam, sped up) + ElevenLabs SFX only. Mix: audio/final_mix.m4a.

## Continuity
1. HERO = Milo (toon). S01 opener: gamer at night (hoodie, bloodshot eyes, glowing screen). S01-S06: robber outfit
   = black hoodie, jeans, LOPSIDED black ski mask (eye holes askew; face features visible through the holes; mask
   can be pushed up/stay on). Forehead BUMP from S02 on. S07: cuffed; jail scene in an orange jumpsuit.
2. COPS: existing cop/swat styles. 8 identical cruisers.
3. WORLD: night city block: gamer bedroom corner, JEWELRY STORE (exterior door + interior glass cases, a cheap
   "50% OFF" watch stand), fast-food BACK LOT (red dumpster, tiny bush), CAR WASH tunnel + exit driveway, asphalt,
   cruiser backseat, JAIL CELL.

## Style (ORIGINAL designs; NOT Roblox / blocky)
LOW-POLY, FLAT-SHADED, FACETED people, props and sets (style ref `ref/style_ref_character.png`). NO real logos,
brand names or game branding on screen: the restaurant has no sign name, the car has no badge, the candy bar is a
plain brown wrapper, the HUD is generic (simple stars, plain bar). The narration names them; the picture never does.

## Units & frame
Y up, avatar ~5.3 tall, yaw 0 faces +Z. Frame 1080x1920; PHONE SAFE ZONE: key content out of the top 160 px,
bottom 330 px, right 130 px. CAPTION BAND y 1105-1330: no faces or key action there; subjects in y 200-1080,
x 60-950. Faces >= 240 px in close-ups, >= 130 px in mediums. HUD stars live at about x 600-930, y 180-280.

## Hard rules
- Only edit files you own; scratch in `tests/<your-name>/`. Kit modules are frozen for animators: work around bugs
  in your own file and report them.
- 4 CPU cores are shared: stills at 540x960 while iterating, no video renders.
- Determinism: frames are pure functions of time; seeded RNG per object; never hash(); no state between frames.
- Performance: a frame under ~0.9 s at 1080x1920.
- Never call ElevenLabs generation; no network downloads except where your prompt says so. No git.
