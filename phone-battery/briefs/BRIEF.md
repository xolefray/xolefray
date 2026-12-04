# BRIEF — "In This Town, Our Sun Is Your Phone Battery"

Read this first. The source bible is `briefs/BIBLE.md` (story, shot ideas, SFX table). This brief overrides it where
they differ. `briefs/DIRECTION.md` is the shot-by-shot direction (19 shots, beats, named cues).
Project root: `/home/user/xolefray/phone-battery` (ALWAYS use absolute paths).

## The film
~1:50 vertical comedy short, 1080x1920, 30 fps, narrated by a fast deadpan kid (Milo, first person). In a bright
blocky suburb the SUN IS A GIANT BATTERY ICON hanging in the sky, and the whole world's brightness follows its
percentage: 100% = paradise, 20% = the sky flashes red and a low-battery warning pops over the clouds, 5% = dim,
1% = lights out mid-sentence. Low Power Mode makes people move in slow motion, Airplane Mode makes every bird
drop out of the sky, and every night the sky goes black for eight hours and wakes up at 100% with a giant white
cord plugged into the horizon. Milo looks past the battery with a telescope and finds a clock, a Wi-Fi symbol and
four signal bars. Then the town tilts sideways (someone turned their screen horizontal). The town lives inside a
phone: YOUR phone. Milo talks straight to the viewer: check the top corner of your screen; above 50% you get a
gold statue, under 20% please find a charger; do not lock your screen; comment your percentage. Then it drops to
1% and the sky goes out mid-sentence.

Quality bar: a polished, appealing toy-like animated short that reads instantly on a phone, even muted: big faces,
rich saturated colour, readable silhouettes, grounded shadows, clear staging, snappy animation.

## Continuity rules (every agent)
1. THE BATTERY SUN: a giant glowing battery ICON (fill level + big "NN%") hangs in the sky like a sun in every
   exterior shot. Colour by level: GREEN 21-100, RED 1-20 (flashing with a shake at <= 5), EMPTY RED OUTLINE at
   0, YELLOW in Low Power Mode, GREEN + lightning bolt while charging. The world's light follows it (rule 2).
   Level per shot: S01 42 -> 41 (frame 0) -> 40; flashback 1 -> off · S02 40 -> 39 · S03 100 · S04 21 -> 20 ·
   S05 20 · S06 yellow / low power (34) · S07 5 -> brightness forced back up · S08 77 · S09 off (night) -> 100
   charging · S10 100 -> 12 · S11 (telescope view) · S12 61 · S13 61 · S14 61 · S15 86 · S16 14 · S17 58 ·
   S18 3 · S19 3 -> 1 -> off.
2. BRIGHTNESS = BATTERY: bright flat sunny day at >= 21; at 20 the sky pulses red; <= 14 dusk-dim; 5 very dim
   (but faces still readable); "off" = the screen is asleep: deep navy darkness in which only white cartoon EYES,
   lit windows and the faint battery outline show. NEVER a pure black or empty frame: a dark frame always has
   bright readable elements in it.
3. THE SKY IS A PHONE SCREEN: phone-interface things (the battery, a low-battery alert, a Low Power Mode pill,
   an airplane icon, a brightness slider, a clock, Wi-Fi, signal bars) appear in the sky or over the picture.
   They are ORIGINAL generic designs (rounded friendly icons): do not copy any real phone OS, logo or font.
4. CAST: Milo (existing `milo`: caramel messy hair, red/white varsity hoodie). Grandma (existing `grandma`),
   the neighbour (existing `neighbor`), townspeople `cit1`..`cit8` (the old town1-8 WITHOUT iron boots), and new:
   `grocer` (green polo, panicked), `suit` (tired businessman), `mayor` (top hat, black suit, sash), `steve`
   (driver), `uncle` (Hawaiian shirt, khaki shorts), `statue` (solid gold figure). Milo's small brown-and-white
   blocky dog. Nobody wears iron boots or anchor ropes (that was an older film). Vince's floating mansion is not
   in this film (`world.town_sky(mansion=False)`).
5. LIGHT: never muddy. No bokeh, film grain or photorealism.

## Style (ORIGINAL designs, not a copy of any real game)
- Generic blocky "R6-style" avatars: rectangular legs (1x2x1 each), torso (2x2x1), arms (1x2x1), rounded cylinder
  head, no neck/elbows/knees/fingers. Limbs are rigid blocks that pivot only at shoulders and hips.
- Flat 2D face decals with big readable comic eyes and mouths. Hair = chunky low-poly blocks. Flat clothing colours
  with simple printed details. Props and sets: chunky, bevelled, saturated, toy-like.
- Everything is an original design: no real game maps, UI skins, logos, brand names, default avatars or catalog
  items, no real phone/OS interface, no readable brand text.

## Units & conventions
- Y is up. 1 unit ~ 1 stud. Avatar height 5.2 (feet at y=0 when standing). Angles in degrees. Yaw 0 faces +Z.
- Frame 1080x1920. PHONE SAFE ZONE: keep key content out of the top 160 px, bottom 330 px and right 130 px.
- CAPTION BAND: y 480-700 px (upper-middle) is reserved for captions: no faces or key action there.
  SUBJECT ZONE: faces and key action live in y 715-1540, x 60-950.
  SKY STRIP: y 170-470 (above the caption) is where the BATTERY SUN normally sits (centre about (540, 320),
  about 420 px wide), over plain sky.
- One big clear subject per setup. Faces >= 240 px tall in close-ups, >= 130 px in mediums. Something changes
  every 2-3 s (hard cut to a new setup, zoom punch, whip, shake).

## Code layout — each file has ONE owner
| File | Owner | What |
|---|---|---|
| `engine.py`, `avatar.py`, `props.py`, `creatures.py`, `set_town.py`, `set_sky.py`, `set_bedroom.py`, `set_school.py`, `set_yard.py` | frozen (nobody edits) | renderer, rig, older films' props and sets (all usable) |
| `set_phone.py` (new) | SKY agent | battery sun, sky status icons, airplane icon, giant charging cord, battery-driven looks |
| `overlay.py` | OVERLAY agent | captions (frozen part) + NEW 2D phone-UI overlays |
| `set_extra.py` (new) | SET-A agent | the neighbour's wall-less flashlight lot (S05), the cafe interior (S06) |
| `set_park.py` (new) | SET-B agent | lake + park + statue plaza (S15), the tilting street with loose houses (S12) |
| `critters.py` (new) | CRITTERS agent | Milo's dog, the car (with a driver seat), helmet birds + falling-bird motion, helmet crate |
| `cast.py` | CAST agent | new styles only (existing styles untouched) |
| `props2.py` (new) | PROPS agent | small props: grocery bag, flashlight, coffee pot, mug, cake, telescope, picnic table, puddle, cable plug |
| `audio/*` | AUDIO agent | narration edit, alignment, SFX, music, mix, cuts/cues/words json |
| `timing.py`, `frame.py`, `shots.py`, `world.py`, `render_film.py`, `tools/*`, `captions_data.py`, `briefs/*` | director | glue, do not edit |
| `shots_a.py` ... `shots_e.py` | animator agents (phase 2) | one act each |
`ref/film7/` and `ref/film6/` hold two previous films' shots, briefs and look-dev scripts as WORKING EXAMPLES
(read-only; they import the same shared modules). `ref/sheets/*.jpg` show what already exists (cast, faces, poses,
props, town views, sky, overlays, badges): LOOK AT THEM before designing. `tests/<agent>/` = your scratch.

## Shared API contracts (fixed names; build against these even while another agent is still writing its side)
Existing APIs are documented in each module's docstring and stay backward compatible. NEW for this film:

### set_phone.py (SKY agent)
```python
SUN_DIR                      # default unit direction (world) from any camera toward the battery sun
                             # (toward -Z, i.e. behind the hero row of houses as seen from the street, ~22 deg up)
aim_dir(cam, px, py) -> dir  # the world direction that puts the sun's centre at pixel (px, py) for this camera,
                             # so a shot can frame it exactly: dir = aim_dir(cam, 540, 320)
battery_sun(cam, pct, t, dir=None, size=1.0, state=None, prev=None, since=None, alpha=1.0) -> [items]
        # the giant glowing battery icon: placed far along `dir` from cam['pos'] (no parallax, like a real sun),
        # camera-facing, self-lit, with a bloom halo and soft rays. Fill level + big "NN%" digits readable on a
        # phone. size 1.0 = about 420 px wide at fov 42. Colours per continuity rule 1.
        # state: None | 'lowpower' (yellow) | 'charging' (green + bolt, gentle pulse) | 'off' (dim empty outline)
        #        | 'asleep' (faint outline with closed-eye "zzz" feel for the night)
        # prev / since: tick animation after a drop (digits roll from prev, squash-pop, flash), like the badge.
        # at <= 5 it flashes and shakes; at <= 20 red.
sun_px(cam, dir=None, size=1.0) -> (cx, cy, w_px, h_px)     # where it lands on screen
phone_look(pct, t=0.0, mode=None, center=None, radius=30, sun_dir=None) -> {'sky','light','post','fog','shadows'}
        # the whole world's light follows the battery (rule 2). mode None = by pct;
        # 'alert' (20%: sky pulses red with t), 'lowpower' (warm yellow tint, slightly dim), 'dim' (5%),
        # 'off' (screen asleep / lights out: deep navy, NOT black), 'charge' (crisp golden morning, 100%),
        # 'dusk' (under-20 evening with streetlights). Faces must stay readable in every mode.
        # The sky glow direction follows sun_dir.
look_mix(a, b, k) -> look    # blend two looks (for dimming / snapping back on a cue)
status_icon(cam, name, t, dir=None, at=None, size=1.0, alpha=1.0, color=None, **kw) -> [items]
        # giant phone status-bar glyphs IN THE SKY (far, camera-facing, self-lit, can sit faintly behind clouds):
        # 'clock' (kw text='4:20'), 'wifi' (kw bars=0..3 lit arcs), 'signal' (kw bars=0..4 lit), 'plane'
        # (orange airplane-mode glyph), 'bolt', 'rotate' (screen-rotation glyph), 'lock'. at=(px,py) places it
        # by pixel (uses aim_dir). size 1.0 = about 300 px tall at fov 42.
cord_items(t=0.0, plugged=1.0) -> [items];  CORD -> landmarks + cams
        # the colossal white charging cable: a skyscraper-thick cord that comes down out of the sky and is
        # PLUGGED INTO THE HORIZON (a plug head stuck into a green hill behind the town), with a small green
        # charging light. plugged 0..1 animates the last push-in (the CLUNK). CORD: 'plug', 'hill', 'near'
        # (a point where a person can stand dwarfed next to it), CAMS 'cord_wide', 'cord_reveal_a/b'.
```
### overlay.py (OVERLAY agent) — new kinds, all 2D, drawn by `draw_overlays`
```python
{'kind':'lowbatt','xy':(cx,cy),'t':t,'pct':20,'width':760}    # system alert card: yellow warning triangle,
        # "Low Battery", "20% battery remaining", a dismiss button. Pops in with a bounce. GIANT, over the clouds.
{'kind':'pill','xy':(cx,cy),'t':t,'text':'LOW POWER MODE','icon':'battery'|'plane'|'rotate'|'lock'|'bolt'|None,
 'color':(r,g,b),'scale':1.0}                                 # rounded status pill with an icon (yellow / orange)
{'kind':'slider','xy':(cx,cy),'t':t,'value':0.05,'width':720,'shake':0.0}   # brightness slider: sun glyph +
        # track + knob; value 0..1 (the animator animates it); shake = nervous jitter
{'kind':'scope','xy':(cx,cy),'r':430,'t':t}    # telescope view: everything outside the circle is dark navy
        # (NOT black) with a brass ring and faint crosshair ticks; captions are drawn on top afterwards
{'kind':'bezel','t':t,'k':1.0}                 # a phone frame around the whole picture (rounded dark bezel,
        # small camera dot); k 0..1 slides/scales it in. Must leave the subject zone and caption band clear.
{'kind':'tint','color':(r,g,b),'alpha':0.25}   # full-frame colour wash (red alert, yellow low power)
{'kind':'dim','k':0.6}                         # full-frame brightness multiply (1 = unchanged, 0.25 = very dim);
        # cheap screen-brightness flicker. Never below 0.12.
{'kind':'spinner','xy':(cx,cy),'t':t,'size':120,'color':(255,204,40)}   # rotating loading spinner
{'kind':'timelapse','xy':(cx,cy),'t':t,'hours':6,'k':0..1}   # small clock whose hands whirl + "+6 h" counter
{'kind':'comment','xy':(cx,cy),'t':t,'text':'my battery: __%','width':820}   # generic comment box with a
        # blinking cursor that types the text (original design, no real app look)
{'kind':'bigpct','xy':(cx,cy),'t':t,'pct':1,'scale':1.0}     # huge red flashing battery + "1%" alarm graphic
{'kind':'eyes','t':t,'pairs':[(x,y,size,seed),...]}          # white cartoon eyes blinking in the dark
existing kinds stay: arrow (use it, big and red, bouncing, for "the top corner of your screen"), endcard, fx...
```
### set_extra.py (SET-A agent)
```python
flash_lot_items(t=0.0, on=1.0) -> [items]; FLASH -> landmarks ('neighbor_stand', ...), FLASH_CAMS, flash_look()
        # the neighbour's lot: a bare concrete house foundation with NO walls and NO roof (one lonely door frame
        # still standing), covered in hundreds of chunky flashlights (towering stacks, piles, taped to posts and
        # chairs) all shining beams. Self-contained set (own ground, street edge, neighbours' houses behind).
cafe_items(t=0.0) -> [items]; CAFE -> landmarks ('pour_stand', 'counter_top', 'mug', 'customer_a/b', ...),
        CAFE_CAMS, cafe_look(lowpower=0..1)     # small cosy coffee-shop interior with a counter and a window
```
### set_park.py (SET-B agent)
```python
park_items(unveil=1.0, t=0.0) -> [items]; PARK -> landmarks ('statue_base', 'statue_feet' (top of the pedestal),
        'milo', 'crowd' (>= 10 points with yaws), 'lake_center', ...), PARK_CAMS, PARK['plaque'] text 'YOU'
        # sunny town park: lawn, paths, trees, benches, a lake, and a plaza with a marble pedestal for the gold
        # statue (the statue itself is an avatar in style 'statue' placed by the animator; cloth unveil 0..1)
tilt_items(slide=0.0, t=0.0) -> [items]; TILT -> landmarks + TILT_CAMS; tilt_cam(k) -> cam
        # S12: a compact street scene that can be seen sideways: ground, a row of 4-5 LOOSE houses, a lamp post
        # ('milo_post'), the lake at one end and the park at the other. slide 0..1 slides the houses (as rigid
        # pieces, staggered) along the fall direction into the lake. Splash points and times are landmarks.
```
### critters.py (CRITTERS agent)
```python
dog_items(pose) -> [items];  dog_head(pose) -> xyz (top of the head, for overlays);  DOG docs
        # pose: pos, yaw, scale, walk (phase|None), bark 0..1, wag (phase), sit 0..1, paw 0..1 (front paw raised),
        # head_yaw, head_pitch, frozen (bool: rigid, blank grey "loading" eyes), roll, pitch
car_items(pos, yaw=0, roll=0.0, pitch=0.0, color=(226,48,48), t=0.0, spin=0.0) -> [items]
car_driver_pose(pos, yaw=0, roll=0.0, pitch=0.0) -> pose dict for an avatar sitting in the driver seat (head and
        one waving arm visible through the open side window);  CAR docs (size, window, wheel radius)
helmet_bird(pos, rot=(0,0,0), t=0.0, flap=None, helmet=True, scale=1.0, squash=1.0, dizzy=0.0) -> [items]
bird_drop(t, start, ground_y=0.08, seed=0) -> dict(pos, rot, flap, squash, dizzy, landed)   # pure function:
        # t < 0 flying normally; at t = 0 it stalls, then drops like a rock, bonks, small bounce, sits dazed
helmet_crate(pos, yaw=0, n=12) -> [items]    # cardboard crate overflowing with tiny helmets;  helmet(m|pos)
```
### cast.py (CAST agent): STYLES new keys
`grocer`, `suit`, `mayor`, `steve`, `uncle`, `statue`, `cit1`..`cit8` (see continuity rule 4), `CITIZENS` list.
### props2.py (PROPS agent)
```python
prop2(name, m=None, pos=None, rot=(0,0,0), scale=1.0, t=0.0, **kw) -> [items]      # same calling style as props.prop
names: 'grocery_bag' (origin = bottom centre; paper bag overflowing with groceries; kw spill=0..1),
       'flashlight' (origin = grip centre, pointing +Z; kw on=True), 'coffee_pot' (origin = handle grip),
       'mug' (origin = bottom centre; kw fill=0..1), 'cake' (birthday cake with candles, origin = bottom centre;
       kw lit=True), 'telescope' (brass, on a tripod, origin = ground under the tripod; kw pitch=55, yaw via rot),
       'picnic_table' (origin = ground centre), 'puddle' (flat, origin = centre), 'cable' (charger cable end
       with a plug, origin = grip)
stream(a, b, t=0.0, frozen=True) -> [items]        # thin brown coffee stream from a to b with hanging droplets
telescope_eye(pos, rot, pitch) -> xyz              # world position of the eyepiece (where Milo puts his eye)
```
### Shot functions (animators, phase 2)
```python
def s04(t, g): return {'cam':..., 'items':[...], **phone_look(...), 'overlay':[...]}
```

## Hard rules for every agent
- Only edit files you own. Scratch output only in `/home/user/xolefray/phone-battery/tests/<your-name>/`.
- Never leave a shared module in a broken state: other agents import it while you work. Edit in small steps and
  re-run a smoke test after each. Keep every existing function working (backward compatible). Do not rewrite or
  restyle what already exists (Milo and the old cast/props are the client's recurring designs); ADD beside it.
- 4 CPU cores are shared by several agents: render stills at 540x960 while iterating; no video renders.
- Required loop: render stills, OPEN each PNG with the Read tool and really look at it, critique it like an art
  director, fix, repeat. At least 3 passes. Check one final still at 1080x1920.
- Determinism: everything is a pure function of its inputs. Random layouts use ONE RNG PER OBJECT seeded from
  (seed, index) with every draw unconditional; never seed from `hash()` of a string; no state between frames.
- Performance: a full 1080x1920 frame must render in <= 0.9 s on one core; say how many items each thing costs.
- Final report: what you built, the API (exact signatures), sheet paths, recipes others need (how to stand /
  sit at each landmark, camera hints that keep the subject out of the caption band), and an honest list of weak
  spots at the bottom, worst first.
- Never call ElevenLabs or any generation service. No network downloads for art or audio.
- Do not run git commands (the director commits). If you are denied permission for something, stop and report
  it; do not work around it.
