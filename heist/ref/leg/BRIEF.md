# BRIEF — "Why does your leg fall asleep on the toilet?" (Semigenius-style short)

Read this first. Source script: `briefs/BIBLE.md` (visual + SFX table). This brief overrides it where they differ.
`briefs/DIRECTION.md` is the shot-by-shot direction. Project root: `/home/user/xolefray/leg` (ALWAYS absolute paths).

## The film
~50 s vertical comedy short, 1080x1920, 30 fps, narrated rapid-fire and deadpan-manic in second person ("you").
Milo scrolls on the toilet for forty minutes; his right leg falls asleep (dull grey, dead meat). He stands, the leg
folds like a noodle and he faceplants into the bathtub. Late for work, he dumps a quadruple espresso on his grey
kneecap. The leg doesn't just wake — it hits ENLIGHTENMENT: neon-white glow, vibrating, two angry floating eyebrows
sprout ON THE KNEECAP. It kicks the bathroom door off its hinges and marches into the street, dragging his limp torso
(boxers) face-down behind it. On the street his upper half scrapes the asphalt while the leg sprints; at a café the
leg slides a business card across the counter with its toes. By Thursday: a networking profile of just a knee in a
tiny tie, the leg jogging at sunrise, the sad left leg behind red caution tape. He tries to drug it with green
night-time cold medicine; the leg takes him to court (tiny glasses at the podium), the judge slams the gavel, Milo
gets cuffed, the leg wins custody of his pelvis. Now he's a passenger: high-rise apartment, standing desk, the leg
doing aggressive lunges at 4:00 AM while his upper half hangs limp shedding blue tear-cubes on the carpet. Ending:
narrowed scheming brows, he slides his glowing phone across the bathroom tiles toward the open toilet like bait.

Quality bar: polished, toy-like, reads instantly on a phone: big faces, saturated colour, readable silhouettes,
snappy stiff-but-punchy animation, big bright VFX. THE LEG IS THE STAR: it must always read instantly (neon-white
after the espresso, kneecap brows, later tiny tie / tiny glasses). RAGDOLL CONTRAST: once the leg is awake, the
rest of Milo's body is limp and dragged; only the right leg is alive. NO MUSIC: narration (ElevenLabs Adam, sped
up) + ElevenLabs SFX only (the script's "corporate synth music" is NOT used). Already mixed: audio/final_mix.m4a.

## Continuity
1. HERO = Milo, toon `milo`. In S01-S02 he wears a t-shirt + BOXERS (no jeans: bare legs, boxer shorts) — stays in
   boxers through S04 (the street drag). From S05 on, the LEG dresses itself (tiny tie / tiny glasses are on the
   KNEE); Milo's upper half stays in his tee + boxers (or a sad bathrobe is fine in S07-S08).
2. THE RIGHT LEG states: normal skin -> 'asleep' (dull grey, floppy, folds sideways) S01-S02 -> 'awake' (bright
   neon-white with glow, vibrating, kneecap brows) from S03 b1 onward. The left leg stays normal and limp.
3. WORLD: bathroom (toilet, tub, door, tiles), city street + café, phone-screen profile UI, sunrise jog path,
   courtroom, high-rise minimalist apartment at night (clock 4:00), bathroom again for the ending.
4. CAST: milo; barista, judge, bailiff/cop, a few street extras (toon styles).

## Style (ORIGINAL designs; NOT Roblox / blocky)
LOW-POLY, FLAT-SHADED, FACETED people, props and sets (style ref `ref/style_ref_character.png`). NO real logos or
brand names on screen: the profile app is a generic blue "networking" UI (no LinkedIn logo/name), the medicine bottle
is a generic glowing green bottle (no NyQuil branding), the phone app chime is generic.

## Units & frame
Y up, avatar ~5.3 tall, yaw 0 faces +Z. Frame 1080x1920; PHONE SAFE ZONE: key content out of the top 160 px,
bottom 330 px, right 130 px. CAPTION BAND y 1105-1330: no faces or key action there; subjects in y 200-1080,
x 60-950. Faces >= 240 px in close-ups, >= 130 px in mediums. The KNEECAP brows count as a face: >= 200 px when the
leg is the subject.

## Hard rules
- Only edit files you own; scratch in `tests/<your-name>/`. Kit modules are frozen for animators: work around bugs
  in your own file and report them.
- 4 CPU cores are shared: stills at 540x960 while iterating, no video renders.
- Determinism: frames are pure functions of time; seeded RNG per object; never hash(); no state between frames.
- Performance: a frame under ~0.9 s at 1080x1920.
- Never call ElevenLabs or any generation service; no network downloads. No git.
