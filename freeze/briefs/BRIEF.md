# BRIEF — "Why do you get brain freeze?" (Semigenius-style short)

Read this first. Source script: `briefs/BIBLE.md` (visual + SFX table). This brief overrides it where they differ.
`briefs/DIRECTION.md` is the shot-by-shot direction. Project root: `/home/user/xolefray/freeze` (ALWAYS absolute paths).

## The film
~50 s vertical comedy short, 1080x1920, 30 fps, narrated rapid-fire and deadpan-manic in second person ("you").
Milo sips a slushie in a gas station and gets a brain freeze so sharp he sees God (head flashes cyan, golden halo).
Being a semigenius he unhinges his jaw and chugs the whole gallon. His head hits absolute zero (icicles sprout off
his brows); one exhale flash-freezes the whole store (cashier + shelves become glossy blue ice). SWAT kicks the
door in, slips horizontal and slides into a soda pyramid like a bowling strike. A flashbang arcs in; one casual puff
freezes it into an ice cube that clinks on the tiles. New plan: the UN hires him to refreeze the ice caps — on a
tiny raft, one iced latte, big exhale: a glacier, three polar bears doing stiff flailing dances. But it's July: the
sun melts it to a puddle under one annoyed bear. So he locks himself in a meat freezer eating dry-ice smoothies for
a year (calendar pages fly, blender frozen to his tongue, he turns frost-blue). Record heatwave: a helicopter dangles
him over the steaming Pacific, parka crew crowbar the blender off — WHOOSH: a cyan shockwave sweeps the globe and
Earth becomes a white cue ball. Ice Age: mammoths stroll past frozen cars; Milo on an ice throne, deadpan smile,
calm slushie sip.

Quality bar: polished, toy-like, reads instantly on a phone: big faces, saturated colour, readable silhouettes,
snappy stiff-but-punchy animation, big bright VFX. ESCALATION CONTRAST: warm yellows/reds before each freeze, bright
cyan ice after. NO MUSIC: narration (ElevenLabs Adam, sped up) + ElevenLabs SFX only. Already mixed:
audio/final_mix.m4a.

## Continuity
1. HERO = Milo, toon `milo` (blue tee, jeans) throughout. S01 head_flash + halo; S02 jaw_unhinged chugging;
   S03-S04 brow_icicles on, slightly frosty (frost ~0.3). S05-S06 normal (light frost ok). S07 timelapse: frost /
   ice rising 0 -> 1, blender stuck to his tongue (tongue_out). S08 still frost-blue with the blender until it is
   crowbarred off. S09 normal-ish Milo (frost ~0.3) on the ice throne with a slushie.
2. WORLD: gas station (set_gas.py), Arctic raft + glacier + melt (set_arctic.py), meat freezer (set_freezer.py),
   Pacific helicopter + Earth freeze + frozen city/ice throne (set_ice_age.py). Creatures/props: props_fz.py.
3. CAST (toon.py): milo, cashier, swat1-4, parka1-2, extra p-styles. Creatures: polar bears, woolly mammoths.

## Style (ORIGINAL designs; NOT Roblox / blocky)
LOW-POLY, FLAT-SHADED, FACETED people, creatures and props (style ref `ref/style_ref_character.png`). No real logos
or brand names (generic "UN-style" blue is fine without the real emblem; "SWAT" lettering is fine).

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
- Never call ElevenLabs or any generation service; no network downloads. No git.
