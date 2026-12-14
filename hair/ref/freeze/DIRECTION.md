# DIRECTION — shot by shot ("Why do you get brain freeze?")

Times come from `timing.CUT` / `timing.CUE` (audio/SHOTLIST.md lists every beat, word and sound cue). Beat cue
= `sNN_bK`, word cues `w_*`, sound cues `fx_sNN_*` (impact frames: fx_s03_bowling_peak, fx_s05_gust_peak,
fx_s08_blizzard_peak). Captions are LOWER-middle (y 1105-1330): faces and action in y 200-1080. Pace: hard cut on
every beat; inside a beat > 2.5 s add a zoom punch or a cut on a sound cue. Stiff, snappy poses (3-4 frame snaps,
small overshoot), then holds. Camera shake on every impact. Hero = Milo (toon `milo`), deadpan-manic; brows carry the
jokes. ESCALATION CONTRAST: warm before every freeze, bright cyan after.

## ACT A (shots_a.py): S01-S03 — the gas station
S01 b1 "You take one sip of a slushie" — FRAME 0 INTERESTING: medium-close on Milo at the glowing slushie machine,
  neon-blue cup already at his lips (props_fz.slushie_cup, toon drink), warm store behind. Slurp on fx_s01_slurp.
S01 b2 "and get a brain freeze" — snap closer: eyes SNAP wide (shocked), head_flash rises bright cyan, a crack of
  frost on the cup. b3 "so fucking sharp" — tighter, head vibrates, ping (fx_s01_ping).
S01 b4 "you see God" — ON fx_s01_choir the stiff golden HALO pops above him (props_fz.halo) with god-rays from above,
  his face blissed/blank; hold ≥ 0.6 s.
S02 b1 "So you, being a semigenius" — whoosh at the cut: snap-zoom onto ANGRY brows (\ /), face ≥ 420 px.
S02 b2 "chug the whole gallon" — jaw_unhinged, he hoists the oversized slushie jug (chug_overhead) and dumps it
  straight down his throat on fx_s02_glug; jug glugging, cheeks unchanged (rigid), small shake.
S02 b3 "to numb the nerve permanently" — jug empties; deadpan stare, faint frost creeping over his face.
S03 b1 "Your head hits absolute zero" — close: brow_icicles SNAP out of his eyebrows, frost ~0.4, crackle.
S03 b2 "You exhale and flash-freeze the entire gas station" — ON fx_s03_flashfreeze a spiky white frost_breath puff,
  then the store freeze WAVE (set_gas frozen 0->1 from his mouth) sweeping over shelves and the CASHIER (ice=1),
  warm look → cyan. Show it wide (freeze_wide) so the wave reads; hold the frozen store.
S03 b3 "SWAT kicks the door in" — door cam: glass door kicked on fx_s03_door, SWAT (swat1-4) step in and immediately
  go HORIZONTAL on the ice (stiff planks, toon.plank style) — b4 "and slides into" — low floor cam: they slide
  stiffly along the ice toward the soda pyramid — b5 "a fucking bowling strike" — ON fx_s03_bowling_peak they hit
  the pyramid: cans scatter like pins (soda_stack), shake. Hold ≥ 0.5 s.

## ACT B (shots_b.py): S04-S06 — flashbang, the UN, July
S04 b1 "They throw a flashbang" — a silver flashbang (props_fz.flashbang) arcs across the frozen store (pin on
  fx_s04_pin), Milo in frame. b2 "you blow on it" — one casual puff (frost_breath small) on fx_s04_puff.
S04 b3 "and turn it into an ice cube" — it freezes MID-AIR into a translucent blue cube (flashbang_ice k 0->1) and
  drops, clinking harmlessly on the tiles ON fx_s04_clink (bounce). b4 "Fuck." — close-up, WORRIED brows, dead still.
S05 b1 "Wait — I know" — cut lands on the record scratch: close-up, brows snap UP excited, zoom punch.
S05 b2 "The UN hires you to refreeze the ice caps" — ARCTIC wide: Milo alone on a tiny raft in open dark-blue water
  (optional: a UN-style official on a small boat handing him a coffee — no real emblem).
S05 b3 "One iced latte" — he sips an iced latte (props_fz.iced_latte), slurp.
S05 b4-b5 "big exhale — boom" — huge frost_breath; ON fx_s05_gust_peak a massive jagged white glacier slab bursts
  out across the water (set_arctic glacier 0->1), shake, ice shards.
S05 b6 "Glacier's back." — glacier_wide hold, Milo tiny on it/raft beside it.
S05 b7 "Polar bears are thriving." — three polar bears POP onto the slab and do stiff arm-flailing dances.
S05 b8 "Genius." — Milo smug on the raft, brass hit sparkle (fx_s05_brass).
S06 b1 "Wait, fuck" — close-up worried. b2 "it's July and it melts in ten minutes" — OVERHEAD: a bright yellow
  low-poly sun beams down, the glacier shrinks to a puddle (melt 0->1) on fx_s06_sizzle, ending with ONE annoyed
  polar bear on a tiny floe. b3 "Perfect." — snap to Milo's WIDE grin (grin_wide). b4 "Colder drink means bigger
  freeze" — slow push-in on the grin under the riser, face ≥ 450 px.

## ACT C (shots_c.py): S07-S09 — the freezer year, WHOOSH, Ice Age
S07 b1 "So you lock yourself in a meat freezer" — FREEZER wide: door slams, Milo inside among hanging meat.
S07 b2 "eating dry-ice smoothies" — he drinks a smoking smoothie from the blender (props_fz.blender), fog.
S07 b3 "for a fucking year" — TIMELAPSE: calendar pages fly (fx_s07_flips), Milo stands rigidly SHIVERING, frost
  building on everything, his whole model shifting skin-tone → solid frost-blue (frost/ice 0 -> 1 over S07).
S07 b4 "Your tongue freezes to the blender?" — close: tongue_out, the vibrating blender stuck straight to his pink
  tongue (blender_on_tongue), blender whir. b5 "Good — more surface area." — deadpan hold.
S08 b1 "One year later, record heatwave" — PACIFIC: hazy hot sky, steaming blue water, sweat-hot look.
S08 b2-b3 "They dangle you over the Pacific" — helicopter (chopper) with Milo (frozen, blender on tongue) dangling
  on the cable (toon dangle); two parka crew (parka1/2) on the platform/door.
S08 b4 "and crowbar the blender off" — ON fx_s08_crowbar the crew pry it off: POP, the blender flies.
S08 b5 "WHOOSH" — ON fx_s08_blizzard_peak: violent shake, a blinding CYAN shockwave ring blasts out from his mouth
  across the ocean; cut to SPACE b6 "One exhale turns the entire planet" — the cyan ring sweeps across Earth
  (set_ice_age.earth_freeze k 0->1), b7 "into a fucking cue ball" — Earth = smooth glossy white ball; hold ≥ 0.5 s.
S09 b1 "Welcome back, Ice Age." — FROZEN CITY street wide: two woolly mammoths stroll past ice-covered cars, snow.
S09 b2 "At least the headache's gone." — Milo seated stiffly on the ICE THRONE, deadpan; calm slushie sip in the gap
  (fx_s09_sip).
S09 b3 "Fucking genius." — push in to a medium-close: deadpan smile, slushie in hand, a mammoth passing behind;
  this is the FINAL FREEZE (cue `freeze`): face ≥ 400 px, high in frame, throne readable. Crowd cheer.
