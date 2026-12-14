# BRIEF — "In This Town, Every Lie Makes You Float Higher"

Read this first. The source bible is `briefs/BIBLE.md` (story, shot ideas, SFX table). This brief overrides it where
they differ. `briefs/DIRECTION.md` is the shot-by-shot direction. Project root: `/home/claude/film2` (always use
absolute paths; `~` is NOT this folder).

## The film
~1:58 vertical short, 1080x1920, 30 fps. A deadpan first-person narrated story ("My name is Milo...") in a bright
blocky-avatar town where every lie makes you float higher and everything valuable floats in the sky.
Milo is terrible at lying and is weighed down by Kevin, his 40-pound rock-eating pet turtle. A Mythic Cloud Vault
spawns at the edge of space; rich rival Vince steals it with a golden shovel and yells a huge lie; Kevin bites
through Vince's anchor strap and ten years of lies fire Vince into space; Milo tells one hard truth ("I'm
completely broke") and drops home with ten billion dollars. A "Toothbrush Kid" opens the film floating by the
clouds, is hidden small in two later shots (S09, S15), and closes the film asking "Did you spot him?".

Quality bar: this is the flagship film. It must look like a polished toy-like animated short on a phone: appealing
characters, rich saturated colour, readable silhouettes, grounded shadows, clear staging, snappy animation.

## Continuity rules (every agent)
1. PHYSICS OF THE WORLD: lying = you rise (gold "lift lines" rising around the feet, a soft gold glow); telling the
   truth = you drop (blue "gravity lines" falling). People who must stay down wear chunky grey IRON BOOTS and/or are
   tied by an ANCHOR ROPE to something heavy. Anyone floating has a visible ground shadow far below or clear air
   under the feet, so "floating" always reads.
2. KEVIN is a chunky green turtle with a brown hex shell and completely blank, unbothered dot eyes. He never emotes.
   He is always either chewing a grey rock, sitting like a boulder, or (S14) biting a strap. He rides in Milo's
   dark-blue backpack with his head poking out of the top.
3. VINCE always wears oversized glowing GOLD anchor boots with gold straps/chains until Kevin bites the strap (S14).
4. LIGHT: bright flat sunny day for S01-S09 and S17-S18; glowing golden-amber twilight S10-S12; golden cloud at the
   edge of starry space S12-S16. Never dark or muddy. No bokeh, no film grain, no photorealism.
5. TOOTHBRUSH KID: messy blond hair, blue-striped pajamas, bored face, chunky blue toothbrush. Appears in S01
   (featured), hidden small in S09 (upper-left) and S15 (upper-right), featured again in S18.

## Style (ORIGINAL designs, not a copy of any real game)
- Generic blocky "R6-style" avatars: rectangular legs (1x2x1 each), torso (2x2x1), arms (1x2x1), rounded cylinder
  head, no neck/elbows/knees/fingers. Limbs are rigid blocks that pivot only at shoulders and hips.
- Flat 2D face decals with big readable comic eyes and mouths. Hair = chunky low-poly blocks. Flat clothing colours
  with simple printed details.
- Everything is an original design: no real game maps, UI skins, logos, brand names, default avatars or catalog
  items. Generic blimp (no logos), generic houses, generic drone.

## Units & conventions
- Y is up. 1 unit ~ 1 stud. Avatar height 5.2 (feet at y=0 when standing). Angles in degrees. Yaw 0 faces +Z.
- Town ground is y=0, centred near the origin. Low clouds/loot y 25-90. Vince's floating mansion y~45.
  High sky y 150-300. The golden cloud island sits at y~400 ("edge of space").
- Frame 1080x1920. PHONE SAFE ZONE: keep key content out of the top 160 px, bottom 330 px and right 130 px.
- CAPTION BAND: y 480-700 px (upper-middle) is reserved for captions: no faces or key action there.
  SUBJECT ZONE: faces and key action live in y 740-1540. The strip y 170-470 (above the caption) may hold sky,
  background and the two hidden Easter eggs.
- One big clear subject per setup. Faces >= 240 px tall in close-ups, >= 130 px in mediums. Something changes
  every 2-3 s (hard cut to a new setup, zoom punch, whip, shake).

## Code layout (root `/home/claude/film2`) — each file has ONE owner
| File | Owner | What |
|---|---|---|
| `engine.py` | ENGINE agent | moderngl renderer (EGL, llvmpipe) |
| `avatar.py`, `cast.py` | CAST agent | avatar rig, faces, accessories, styles |
| `props.py` | PROPS agent | objects, loot, ropes/chains, 3D fx billboards |
| `creatures.py` | CREATURES agent | Kevin the turtle, seagulls |
| `set_town.py`, `set_bedroom.py` | TOWN agent | street, houses, yards, Milo's bedroom |
| `set_sky.py` | SKY agent | sky/light presets, clouds, mansion, blimp, storm cloud, gold cloud island, moon |
| `overlay.py` | OVERLAY agent | captions, arrow, label card, end card, 2D fx |
| `audio/*` | AUDIO agent | narration edit, alignment, SFX, music, mix, cuts/cues/words json |
| `timing.py`, `frame.py`, `shots.py`, `render_film.py`, `tools/*`, `captions_data.py` | director (Claude) | glue, do not edit |
| `shots_a.py` ... `shots_e.py` | animator agents (phase 2) | one act each |
`ref/` holds the previous film's code as working examples (read-only). `tests/<agent>/` is each agent's scratch.

## Shared API contracts (fixed names; build against these even while another agent is still writing its side)
### engine.py (existing API stays; see its docstring) + additions by the ENGINE agent
```python
frame = {
  'cam':  {'pos','target','fov','roll'},
  'items': [...],
  'sky':  (r,g,b)  OR  {'top':(r,g,b), 'horizon':(r,g,b), 'bottom':(r,g,b), 'stars':0..1,
                        'glow': {'dir':(x,y,z), 'color':(r,g,b), 'size':deg, 'strength':0..1}},   # by view-ray elevation
  'light': {'dir':(x,y,z), 'ambient':0.62, 'key':0.45, 'color':(r,g,b), 'ambient_color':(r,g,b)},
  'shadows': {'strength':0.0..1.0, 'center':(x,y,z), 'radius':units},   # directional shadow map; omit = off
  'fog':  {'color':(r,g,b), 'start':d0, 'end':d1, 'max':0..1},          # distance tint toward a colour
  'post': {'bloom':0..1, 'vignette':0..1, 'grade':(r,g,b), 'saturation':1.0},
}
item extras: 'emit':0..1 (self-lit, feeds bloom), 'blend':'add' (additive glow/beams), 'cast':False (no shadow),
             quad: 'billboard':True (faces camera; 'size' in world units; optional 'roll')
engine.blob_shadow(xyz_on_ground, radius, alpha=0.3) -> item     # cheap soft round shadow decal
```
### avatar.py / cast.py (CAST agent)
```python
items = avatar_items(style, pose)             # style = dict or cast key string
head_center(style, pose); head_top(style, pose)
hand_matrix(style, pose, 'r'|'l') -> 4x4      # world pose of the fist: origin at fist centre, +Y back up the arm
                                               #   toward the shoulder, +Z = character's forward when the arm hangs
foot_matrix(style, pose, 'r'|'l') -> 4x4      # world pose of the sole centre (rope / boot anchor)
back_matrix(style, pose) -> 4x4               # centre of the back (backpack mount)
pack_top(style, pose) -> 4x4                  # top opening of the backpack (where Kevin's head pokes out)
pose keys: pos, yaw, pitch, roll, lift, bend, head_yaw, head_pitch, arm_l/arm_r (fwd, side), leg_l/leg_r (fwd, side),
           face, blush, sweat, scale, prop_r/prop_l (props.py name or {'name','rot','offset','scale'}),
           boots (None|'iron'|'gold' — overrides style), backpack (bool — overrides style), shades (bool), glow (0..1 gold lie-glow)
STYLES keys: milo, milo_pack (with backpack), vince, grandma, tbkid (Toothbrush Kid), neighbor (bathrobe),
             town1..town8 (townspeople, mixed ages/colours, style['boots']='iron')
```
### props.py (PROPS agent)
```python
prop(name, m=None, pos=None, rot=(0,0,0), scale=1.0, t=0.0, **kw) -> [items]      # origin = grip/base point, +Y up
names: cash, coin, penny, diamond, chest, vault, shovel, bucket, rock, pebble, gravel, nugget, sandwich, sandwich_bag,
       toothbrush, drone, crown, teacup, mailbox_anchor, slipper, iron_boot, gold_boot, strap, scale_pad
rope(a, b, sag=0.0, color=..., thick=0.12, segments=8) -> [items];  chain(a, b, sag, gold=True) -> [items]
loot_field(seed, center, size, n, t) -> [items]        # floating cash / diamonds / chests bobbing & spinning
fx3d: glow(pos, radius, color, strength), sparkle(pos, size, t), puff(pos, size, t, color), trail(a, b, width, color),
      beam(pos, height, radius, color), burst(pos, t, n, color, speed)     # camera-facing additive billboards
```
### creatures.py (CREATURES agent)
```python
turtle_items(pose) -> [items];  turtle_mouth(pose) -> xyz;  turtle_head(pose) -> xyz;  turtle_top(pose) -> xyz
  pose: pos, yaw, pitch, roll, scale, head (0 tucked..1 out), head_yaw, head_pitch, jaw (0..1), chew (phase, cycles),
        walk (phase), blink (0..1), crown (bool), rock (None|'rock'|'gravel'|'nugget' held in the mouth)
turtle_in_pack(M_pack_top, **pose) -> [items]      # head + neck + front rim of shell poking out of a backpack
seagull_items(pose) -> [items]   # pos, yaw, pitch, roll, scale, flap (phase), angry (bool)
```
### set_*.py (TOWN / SKY agents)
```python
set_town.town_items(pond=False, time='day'|'gold'|'night') -> [items] (cached); set_town.TOWN (landmarks); set_town.CAMS
set_bedroom.bedroom_items() -> [items]; set_bedroom.ROOM; set_bedroom.mirror_pose(pose) -> reflected pose
set_sky.SKY_DAY / SKY_GOLD / SKY_NIGHT / SKY_SPACE (frame['sky'] dicts); LIGHT_DAY / LIGHT_GOLD / LIGHT_NIGHT / LIGHT_SPACE;
set_sky.mix(a, b, k) -> blended sky or light dict
set_sky.cloud(pos, size, seed, tint) -> [items]; cloud_layer(y, seed, area, n, tint) -> [items] (cached)
set_sky.mansion_items(pos, yaw) ; MANSION landmarks (balcony stand point, chain anchors)
set_sky.blimp_items(pos, yaw, t); storm_cloud_items(pos, t, zap=0..1); island_items(pos); ISLAND landmarks;
set_sky.moon_items(pos, radius, phase='full'|'crescent')
```
### overlay.py (OVERLAY agent)
```python
draw_caption(img, text) -> img         # words wrapped in *asterisks* are drawn in yellow
draw_overlays(img, overlays, g) -> img # overlays = list of dicts {'kind': 'arrow'|'label'|'endcard'|'fx', ...}
```
### Shot functions (animators, phase 2)
```python
def s04(t, g): return {'cam':..., 'items':[...], 'sky':..., 'light':..., 'shadows':..., 'fog':..., 'post':..., 'overlay':[...]}
```

## Hard rules for every agent
- Only edit files you own. Scratch output only in `/home/claude/film2/tests/<your-name>/`.
- Never leave a shared module in a broken state: other agents import it while you work. Edit in small steps and
  re-run a smoke test after each. Keep every existing function working (backward compatible).
- 2 CPU cores are shared by several agents: render stills at 540x960 while iterating; no video renders.
- Required loop: render stills, OPEN each PNG with the Read tool and really look at it, critique it like an art
  director, fix, repeat. At least 3 passes. Check one final still at 1080x1920.
- Final report: what you built, the API (exact signatures), sheet paths, recipes others need, and an honest list
  of weak spots at the bottom.
- Never call ElevenLabs or any generation service. No network downloads for art or audio.
- If you are denied permission for something, stop and report it; do not work around it.

## Notes added by the director
- Until the ENGINE agent lands gradient skies, `engine.py` already ACCEPTS a sky dict and clears to its 'horizon'
  colour, and ignores unknown frame/item keys ('shadows', 'fog', 'post', 'emit', 'blend', 'billboard'). So every
  agent can pass the new keys today; the look simply improves when the engine catches up.
- Boot and backpack geometry lives in avatar.py: `avatar.boot_items(kind, m)` and `avatar.backpack_items(m)` are
  public so loose boots / a fallen backpack match what characters wear. props.prop('iron_boot'|'gold_boot')
  delegates to avatar.boot_items.
- Optional engine extras (do not depend on them): item kinds 'cone' and 'prism'.
