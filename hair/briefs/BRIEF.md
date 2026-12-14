# BRIEF: "What happens if you sleep with wet hair?" (Semigenius-style short)

Read this first. `briefs/DIRECTION.md` is the shot-by-shot direction. Project root: `/home/user/xolefray/hair`
(ALWAYS absolute paths). Previous film's worked examples: `ref/heist/`.

## The film
~40 s vertical comedy short, 1080x1920, 30 fps, narrated rapid-fire and deadpan in second person ("you").
Milo wakes up with a COWLICK harder than rebar: one massive jagged faceted spike of hair standing straight up off
his forehead like a shark fin, with a metallic sheen. A comb SNAPS in half on it; a hammer head SHATTERS into shards
on it while his face stays blank. He opens a business: lifts a boxy silver sedan off the curb with his bangs while a
mechanic swaps a tyre; pries the front off an ATM with his forehead (green cash fountains out); marches up a
stairwell with a giant white fridge spinning on the tip of the cowlick ("Genius" — smug U-mouth). "Wait — f***":
his living-room ceiling SAGS with a brown water stain; his landlord (cheap suit) waves a $20 bill and nudges him
under it; a concrete chute dumps a block over his sneakers; the landlord drills four giant bolts through the cowlick
into the ceiling beam. He yanks: BOOM, the whole 6-storey building jerks sideways; drywall explodes and his upstairs
neighbour drops in, still sitting on a toilet holding his phone. A city inspector (hard hat, vest) taps the cowlick
with a tiny mallet (it rings like a bell) and slaps a green APPROVED permit sticker over his nose/mouth. Final
pull-back: concrete feet, hair bolted to the ceiling, neighbour on the toilet beside the couch; the landlord slides
a red RENT INCREASE notice into his shirt pocket and leaves. Slow zoom onto deadpan eyes above the sticker.

Quality bar: polished, toy-like, reads instantly on a phone: big faces, saturated colour, readable silhouettes,
snappy stiff-but-punchy animation (1.5-2 s cuts), big bright VFX. THE COWLICK IS THE STAR: a big readable faceted
steel-sheened spike, always in frame and clearly attached at the forehead.
NO MUSIC: narration (ElevenLabs Adam, sped up) + ElevenLabs SFX only. Mix: audio/final_mix.m4a.

## Continuity
1. HERO = Milo (toon) with the COWLICK the whole film. S01-S02 bedroom/bathroom: sleep tee + pyjama pants. S02 b2 on
   (business, apartment): plain tee + jeans + sneakers + a shirt with a chest pocket (for the RENT notice) — pick one
   outfit from S02 on and keep it. From S03 b3: concrete block on his feet; from S03 b4: 4 bolts through the cowlick
   into the beam; from S05: green APPROVED sticker over nose/mouth (eyes visible above it).
2. LANDLORD (cheap brown suit, combover), MECHANIC (overalls), NEIGHBOUR (tee, shorts, on a toilet, phone),
   INSPECTOR (yellow hard hat, orange reflective vest, clipboard).
3. WORLD: one apartment building: bedroom, bathroom mirror, living room (ceiling beam/joist, water stain, couch),
   stairwell, exterior (6 storeys) with a street curb (sedan) and an ATM in the wall.

## Style (ORIGINAL designs; NOT Roblox / blocky)
LOW-POLY, FLAT-SHADED, FACETED people, props and sets (style ref `ref/style_ref_character.png`). NO real logos or
brand names on screen: the sedan has no badge, the ATM has no bank name. The narration names a car brand; the picture
never shows one.

## Units & frame
Y up, avatar ~5.3 tall, yaw 0 faces +Z. Frame 1080x1920; PHONE SAFE ZONE: key content out of the top 160 px,
bottom 330 px, right 130 px. CAPTION BAND y 1105-1330: no faces or key action there; subjects in y 200-1080,
x 60-950. Faces >= 240 px in close-ups, >= 130 px in mediums. The cowlick is tall: frame Milo so the WHOLE spike fits.

## Hard rules
- Only edit files you own; scratch in `tests/<your-name>/`. Kit modules are frozen for animators: work around bugs
  in your own file and report them.
- 4 CPU cores are shared: stills at 540x960 while iterating, no video renders.
- Determinism: frames are pure functions of time; seeded RNG per object; never hash(); no state between frames.
- Performance: a frame under ~0.9 s at 1080x1920.
- Never call ElevenLabs generation; no network downloads except where your prompt says so. No git.
