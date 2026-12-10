# BRIEF — "The Fog Horn" (Part 1)

Read this first. The source bible is `briefs/BIBLE.md` (blueprint + full script). This brief overrides it where they
differ: the narration was CUT to 368 words (`SCRIPT_CUT.md` is the exact spoken text). `briefs/DIRECTION.md` is the
shot-by-shot direction. Project root: `/home/user/xolefray/fog_horn` (ALWAYS use absolute paths).

## The film
~95 s vertical HORROR short, 1080x1920, 30 fps, first-person narration by Eli (17), fast and urgent (sped-up voice).
A cliffside harbour town. When the fog horn blows three times, the steel DRAWBRIDGE lifts in four minutes and
fire cannons flood it, because the things in the fog only need one person to cross. Eli and his best friend Marcus
are a mile out on a long straight concrete CAUSEWAY (crab traps at the far end) when the horn blows at 2 pm, fog
already rolling. Marcus's rule: if something calls your name from behind, don't look back. Flashback: Eli's
brother Caleb was left on the bridge edge and swallowed by fog. At home: Mom and little brother Toby (8, yellow rain
jacket, red flashlight) who waits at the yellow barrier every afternoon. The boys sprint. Wet, barefoot people step
out of the fog with heads tilted sideways: the MIMICS. One is Marcus's lost sister Tessa (yellow raincoat, striped
scarf). Her neck stretches above the streetlamps. Caleb's voice whispers "Eli. Wait for me." Eli looks back for
half a second: Caleb, smiling, staring into his eyes. Night falls fast (deep blue, spotlights). The bridge rises;
Marcus slips, a pale hand grabs his ankle, he shoves Eli: "Jump! Don't let it cross!" Eli makes it, fire roars.
Toby hugs his waist. The red alarm screams; Keeper Vance aims his rifle at Eli. Across the plaza Mom is holding
back the REAL Toby. The boy hugging Eli tilts his head 90 degrees (click), dead wide smile, Marcus's voice:
"You looked back." Freeze.

Quality bar: a polished, eerie animated short in a blocky toy style that reads instantly on a phone: big faces,
readable silhouettes, grounded shadows, clear staging, crisp stiff R6-style motion. CREEPY, not gory: no blood.

## Continuity rules (every agent)
1. FOG is the antagonist: dense white haze (engine fog + layered translucent fog-wall billboards). The causeway
   side is always fog-heavy; the town side is clearer. The "fog wall" is a near-solid white curtain that advances
   toward the town.
2. THE CAUSEWAY: one long, straight, narrow concrete pier running from the drawbridge out to sea (+Z), orange
   streetlamps on both sides at regular spacing, black-green water below. Wet: darker, slightly glossy concrete,
   puddles. Crab cages + rope coil at the far end.
3. THE DRAWBRIDGE: a heavy steel single-leaf bascule bridge, hinged on the TOWN side, between the causeway and the
   cliff-top plaza. Its far end (the "lip") rises. Giant gears + chains at the hinge. Fire cannons on both sides
   of the town end. Painted yellow safety line on the town side.
4. THE TOWER: a concrete control tower beside the town end of the bridge: the rusty FOG HORN on top, a railed
   balcony, a lit control cab with the steel lever. Red rotating alarm beacons. Amber floodlights.
5. THE PLAZA (town side): paved square at the top of the cliff, a YELLOW CHAIN BARRIER across it (posts + sagging
   yellow chain) a little back from the bridge, low-poly houses of the town on terraces behind.
6. CAST (new styles in cast.py; all original designs):
   - Eli = `eli`: teen, dark brown messy hair, freckles, DARK BLUE windbreaker, grey jeans. Hero.
   - Marcus = `marcus`: teen, ORANGE hoodie, BACKWARDS cap, darker skin.
   - Toby = `toby`: 8, small (scale ~0.68), YELLOW rain jacket with hood down, holds a RED FLASHLIGHT. The fake
     Toby is the SAME style (identical), only the face/head behaviour differs.
   - Mom = `mom`: cardigan, hair in a bun.
   - Keeper Vance = `vance_keeper` (the kit already has an unrelated `vance`; do not touch it): old, grey hair,
     olive coat, LEFT sleeve EMPTY and pinned flat (no left arm), cold flat mouth. Rifle in the right hand.
   - Caleb = `caleb`: older brother, 20ish, RED parka, dark hair like Eli's.
   - Tessa = `tessa`: teen girl, YELLOW raincoat, dark striped scarf, long wet hair. Always wet (a mimic).
   - Mimics: `halvorsen` (old woman, wet cardigan), `baker1`, `baker2` (identical twin men, wet work clothes).
     Mimics are barefoot, soaking wet (darker colours, drips), heads tilted 45 degrees.
7. LIGHT: S01-S04 + S06-S11 muted overcast daylight haze (grey-white sky, flat soft light: `look('overcast')`).
   S05 flashback: colder, desaturated (`look('flashback')`). S12-S15 deep dark blue night with harsh white
   spotlight cones, amber floodlights, red alarm flashes in S14-S15 (`look('night')`). Faces must stay readable in
   every look (fill light on faces).

## Style (ORIGINAL designs, not a copy of any real game)
- Generic blocky "R6-style" avatars: rectangular legs, torso, arms, rounded cylinder head, no elbows/knees/fingers.
  Limbs are rigid blocks pivoting at shoulders and hips. Flat 2D face decals, no lip-sync (mouth flaps only on
  quoted lines), decal swaps on sharp beats.
- Clean low-poly environments, straight sightlines, simple geometric props, high-contrast silhouettes, flat
  slightly stylised surfaces (no realistic textures). Everything original: no real game maps, UI skins, logos, brand
  names or readable brand text.
- Body horror by direct part manipulation (scale a neck block along one axis, drop a jaw mesh), not particles.

## Units & conventions
- Y is up. 1 unit ~ 1 stud. Avatar height 5.2 (feet at y=0). Angles in degrees. Yaw 0 faces +Z.
- WORLD LAYOUT (shared by both set agents):
  - Town / plaza on the cliff top at y = 0, z < 0. Sea level y = -14 below the cliff, the cliff face at z = 0..-2.
  - Drawbridge leaf hinged at z = 0 (x -5..5, deck top y = 0), 20 long: its lip is at z = +20 when down.
  - Causeway: deck top y = 0, x -4..4, from z = +20 (right after the lip) to z = +420 (far end), on piers;
    water at y = -6 around the causeway (the cliff drops lower behind). The far end z 400-420 has the crab cages.
  - Tower: footprint centred x = +11, z = -5; balcony rail at y ~ 15; horn on the roof ~ y 22.
  - Plaza: z -2 .. -60, x -30..30; yellow chain barrier across at z = -22; houses on terraces z < -50 rising.
- Frame 1080x1920. PHONE SAFE ZONE: keep key content out of the top 160 px, bottom 330 px and right 130 px.
- CAPTION BAND: y 480-700 px (upper-middle) reserved for captions: no faces or key action there. SUBJECT ZONE: faces
  and key action in y 715-1540, x 60-950. The strip y 170-470 may hold only sky / fog / big set pieces (the tower
  top, the horn, Tessa's stretched head in S09 is the ONE allowed exception: it rises through the band on purpose).
- One big clear subject per setup. Faces >= 240 px tall in close-ups, >= 130 px in mediums. Something changes every
  1.5-3 s (hard cut, zoom punch, whip, shake).

## Code layout — each file has ONE owner
| File | Owner | What |
|---|---|---|
| `engine.py`, `props.py`, `overlay.py`, `creatures.py`, `set_*.py` of the kit (town, sky, bedroom, school, yard, storm, shop), `props_pt.py`, `props_misc.py`, `cards.py` | FROZEN | the kit |
| `avatar.py`, `cast.py`, `horror.py` | CAST agent | ADDITIVE ONLY in avatar.py / cast.py (new pose keys, faces, styles; every existing call must render exactly as before); horror.py = mimic / body-horror helpers |
| `set_harbor.py` | CAUSEWAY agent | causeway, streetlamps (die in a line), water, fog wall + haze, crab cages area, the looks |
| `set_bridge.py` | BRIDGE agent | drawbridge (tilt), gears + chains, tower (horn, balcony, cab + lever), fire cannons + fire, spotlights, alarm beacons, plaza, barrier, town backdrop |
| `props_fog.py` | PROPS agent | crab cage, rope coil, red flashlight, rifle, lever, wooden trap crate |
| `audio/*` | AUDIO agent | narration edit, alignment, SFX, music, mix, cuts/cues/words json |
| `timing.py`, `frame.py`, `shots.py`, `world.py`, `render_film.py`, `tools/*`, `captions_data.py`, `briefs/*` | director | glue, do not edit |
| `shots_a.py` ... `shots_d.py` | animator agents (phase 2) | one act each |
`ref/film7/`, `ref/film6/`, `shots_a..d.py` (film 8) are WORKING EXAMPLES (read-only).
`/root/.claude/skills/synced/d3c23fb6-8b08-4830-8931-21c84bc50e07_1093e16e-d774-406e-a316-faabcbe06abf/blocky-story-shorts/kit/sheets/*.jpg`
show what the kit already has (cast, faces, poses, props, sets). `tests/<agent>/` = your scratch.

## Shared API contracts (fixed names; build against these even while another agent is still writing its side)
Existing APIs are documented in each module's docstring and are frozen.

### avatar.py additions + cast.py + horror.py (CAST agent)
```python
# NEW pose keys (all default to "no change"):
'head_roll'   deg, head tilts sideways about the neck (+ = toward the 'r' shoulder). Mimics use 45, fake Toby 90.
'neck'        0..N extra neck length in units: a blocky neck (skin-coloured or wet-pale) appears between
              shoulders and head and the head rides up on it. Tessa reaches ~8-9 (head above a 7-high lamp).
'jaw'         0..1 the jaw unhinges: a tall black rectangular mouth opening drops from the face down toward the
              chest (a jaw block hinged under the face), inside pitch black with 4-6 pale wet finger-prongs
              poking out. 1.0 = jaw down to the collarbone.
'limb_stretch' 1.0.. scales arms and legs along their length (Tessa's lanky charge).
'barefoot'    bool (shoes off: skin-coloured feet blocks).
'no_arm_l'    bool (or style key): no left arm, empty sleeve pinned flat to the torso side.
'fill'        0..1 extra flat light on the avatar (night shots keep faces readable).
# NEW faces (EXPRESSIONS): 'dread' (squiggly wavy mouth, wide eyes), 'gasp' (small round o), 'panic_furrow',
#   'flat_serious' (dead serious flat line, brows down), 'void' (hollow black face: eyes + mouth black holes),
#   'uncanny_grin' (unblinking wide dead grin, tiny pupils), 'deadpan_smile' (Caleb: blank eyes, wide thin smile),
#   'cry_open' (crying, open mouth, tear streaks), 'tilt_smile' (mimic gentle smile, Tessa/Halvorsen),
#   'blank_stare' (Baker twins), 'relieved_smile'. Blink can be drawn as a WHITE eyelid for mimics:
#   pose 'blink_white': True.
# cast.py: styles eli, marcus, toby, mom, vance_keeper, caleb, tessa, halvorsen, baker1, baker2
# horror.py:
mimic_pose(base, t, phase=0.0, tilt=45) -> pose     # stiff slow barefoot walk, head tilted, arms hanging, wet
tessa_transform(base, k) -> pose                     # k 0..1: 0 tilted girl .. 0.15 head snaps upright ..
                                                     # 0.2-0.8 neck stretches to ~9 .. 0.8-1 jaw drops; void face
jitter_run(base, t, speed=1.0) -> pose               # sped-up twitchy run cycle with stretched limbs
run_pose(base, t, speed=1.0) -> pose                 # classic stiff R6 sprint loop (arms+legs swing)
pale_hand_items(start, end, k, t=0.0) -> [items]     # an elongated pale-grey blocky arm+hand shooting from start
                                                     # (in the fog) toward end (an ankle), k 0..1 extension;
                                                     # long thin fingers clamp at k=1
drips_items(style, pose, t) -> [items]               # small falling water drips off a wet avatar (deterministic)
hug_waist(small_pose, big_pose) -> pose             # Toby hugging Eli's waist from the front
hold_back(adult_base, child_pose) -> pose           # Mom gripping a straining child from behind, both arms
aim_rifle(base) -> pose                              # one-armed rifle aim pointing down (Vance on the rail)
point_up(base, side='r') -> pose                     # rigid raised warning arm (Marcus's rule)
```
### set_harbor.py (CAUSEWAY agent)
```python
causeway_items(z0, z1, lamps_dead_from=None, t=0.0, wet=True) -> [items]
      # deck, kerbs, railings/bollards, piers, puddles and streetlamps for the z range (only build what a camera
      # sees). Lamp spacing 16, alternating or paired sides, orange bulbs (emit + glow billboard + a warm pool of
      # light on the deck). lamps_dead_from = z: every lamp with z >= that value is OFF (dark bulb, no glow)
lamp_z_list() -> [z...]                       # positions of all lamps (animators kill them one by one on cues)
lamp_snap_items(pos, t) -> [items]            # tiny spark/flash when a bulb dies (t = s since it died)
water_items(cam, t) -> [items]                # dark sea plane with slow moving low-poly swell around the pier
fog_wall_items(z_front, t, x_half=40, dense=1.0) -> [items]   # the near-solid white fog curtain whose front is
      # at z_front, stacked translucent billboards that swirl slowly (pure function of t); people can step out of
      # it (they fade in through its front layer)
haze_items(cam, t, density=1.0) -> [items]    # drifting mist sheets near the camera for depth
cages_items(t=0.0) -> [items]                 # the far-end work spot: 3-4 crab cages, rope coil, buckets, a cleat
HARBOR    # landmarks: 'trap_spot' (Eli at the far end), 'marcus_spot', 'mimic_line' (where the mimics emerge),
          # 'run_mid', 'bridge_approach' (z ~ 30)
CAMS      # suggested: 'aerial_far' (S02 b2: high angle down the causeway into the fog wall, boys tiny),
          # 'trap_medium', 'track_run', 'pov_back' (looking back down the empty pier toward the fog)
harbor_look(kind, center=None, radius=30, fog=1.0) -> look dict
      # kind 'overcast' | 'flashback' | 'night'. The director wires these as world.look('overcast'...).
      # overcast: grey-white sky, soft flat light, engine fog white, faces readable.
      # flashback: colder, more desaturated, blue-grey grade. night: deep dark blue sky, low ambient + fill so
      # faces read, fog dark blue-grey.
```
### set_bridge.py (BRIDGE agent)
```python
bridge_items(angle, t=0.0, fire=0.0, spot=0.0, alarm=0.0, cam=None) -> [items]
      # drawbridge leaf at angle 0 (flat) .. 90 (vertical), gears turning with angle, chains; fire 0..1 flame jets
      # from the cannons washing over the deck/lip area (bright orange emit + glow); spot 0..1 the spotlight
      # cones sweeping over the fog (sweep is a function of t); alarm 0..1 the red rotating beacons on the tower
bridge_lip(angle) -> xyz                      # world point at the centre of the leaf's far edge (Eli grabs it)
bridge_deck_m(angle) -> 4x4                   # leaf frame: stand characters on the tilted deck with it
tower_items(t=0.0, horn=0.0, alarm=0.0, cab_light=1.0) -> [items]
      # tower with balcony + rail, lit cab with the lever inside, rusty fog horn on the roof (horn 0..1 = blast:
      # vibrate + a ring of pushed air), red beacons
lever_items(k) -> [items]                     # the control lever close-up set piece (k 0 up .. 1 pulled down)
plaza_items(t=0.0, cam=None) -> [items]       # paved plaza, the yellow chain barrier at z -22, lamp posts,
                                              # benches, the terraced low-poly town behind with amber windows
fire_glow_items(t, k) -> [items]              # orange glow washing over the fog wall behind the raised bridge
BRIDGE    # landmarks: 'lip_down', 'hinge', 'yellow_line', 'barrier', 'mom_spot' (behind the barrier),
          # 'toby_wait', 'eli_land' (where Eli rolls onto the town side), 'tower_rail' (Vance), 'cab' (lever)
CAMS      # 'horn_low' (S01 b1), 'bridge_wide' (S01 b2: bridge + cliff town), 'gears_close', 'plaza_high',
          # 'barrier_medium', 'rail_up' (looking up at Vance), 'lip_side' (side profile of the jump)
```
### props_fog.py (PROPS agent)
```python
prop(name, m=None, pos=None, rot=(0,0,0), scale=1.0, t=0.0, **kw) -> [items]   # same convention as props.prop
names: 'crab_cage' (boxy wire-mesh trap ~1.6x1.0x1.0 on a wooden frame, rope tied, open=0..1 door),
       'rope_coil' (thick coiled rope ~1.2 across), 'red_flashlight' (chunky blocky torch, red body, glowing red
       lens; kw on=1, beam=0..1 a soft red cone forward; origin = grip; held via avatar prop_r),
       'rifle' (simple dark bolt-action rifle ~3.4 long, wooden stock; origin = grip; held one-handed),
       'lever' (steel lever on a base box, kw k 0..1), 'trap_crate' (wooden crate full of rope + floats)
```

## Hard rules (every agent)
- Edit ONLY your own files. Never leave a shared module broken: other agents import it while you work.
- No generation or network services (no ElevenLabs, no image or video APIs). Everything is code.
- Render half-scale stills into `tests/<you>/`, OPEN every PNG with the Read tool and critique it; at least 3 passes.
- Agents share 4 CPU cores: no video renders.
- Final report <= 25 lines: exact signatures, recipes (how to stand / run / hold each thing), sheet paths, honest
  weak spots worst first.
- If you are denied a permission, report it; do not work around it. Do not run git.
