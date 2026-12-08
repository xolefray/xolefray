# BRIEF — "Why do I keep getting shocked when I touch metal?" (Semigenius-style short)

Read this first. The source is `briefs/BIBLE.md` section 3 (script table with visual + SFX cues). This brief
overrides it where they differ. `briefs/DIRECTION.md` (written later) is the shot-by-shot direction.
Project root: `/home/user/xolefray/static-shock` (ALWAYS use absolute paths).

## The film
~50 s vertical comedy short, 1080x1920, 30 fps, narrated rapid-fire and deadpan-manic in second person ("you").
Milo touches a doorknob and gets shocked so hard his SKELETON flashes. Being a "semigenius", he slaps a metal
streetlight to drain it all at once: a bolt of cyan lightning shoots across the street and the whole block goes
dark; a cop grabs him, goes stiff as a board and is launched into a hedge. SWAT arrives in yellow rubber suits; he
raises his hands and sparks fry their van black. New plan: the city hires him as its power plant. Wool socks +
shag rug + touch a wire = BOOM, the whole city lights up gold. The socks disintegrate to dust in ten seconds:
perfect, more friction. He puts carpet on a treadmill, wraps himself in twelve fleece blankets (a giant lumpy
cocoon) and shuffles for a year while calendar pages fly; his house catches fire ("good, drier air"). One year
later, global blackout: hazmat workers wheel him out in a glowing, vibrating GLASS BOX; one pinky pokes out,
taps the wire: BOOM, a lightning beam blasts off Earth and ricochets off the moon. Every phone on the planet
explodes from overcharging; he floats six feet off the ground, glowing blue, deadpan smile.

Quality bar: a polished, appealing toy-like animated short that reads instantly on a phone: big faces, rich
saturated colour, readable silhouettes, grounded shadows, snappy stiff-but-punchy animation, big bright VFX.
NO MUSIC in this film. Sound effects only, plus the narration.

## Continuity rules (every agent)
1. HERO = Milo, toon style `milo` (short brown hair, blue t-shirt, jeans). From S05 b2 to the end of S06 he
   wears thick white WOOL SOCKS (style `milo_socks`, no shoes). In S07 he is inside the blanket COCOON (only his
   face shows through a gap). In S08 he is inside the GLASS BOX (only a pinky pokes out of a hole). In S09 he is
   back in normal `milo`, hair spiked up, glowing blue, floating.
2. ELECTRICITY LOOK: chunky low-poly CYAN / electric-blue lightning (core near-white, cyan glow, emit + bloom),
   jagged segments that re-jag every 2 frames (deterministic). Sparks are small bright cyan-white shards.
3. WORLD: the existing town (`set_town.py`). Milo's house = the sky-blue house with the red door at lot x = 0.
   The streetlight he slaps = a town lamp post (or a new `streetlight` prop) on the sidewalk in front of his
   house. The cop flies into the town HEDGE. Day for S01-S02 b1; S02 b2-S03 day; after "kills power" the street
   becomes a BLACKOUT (dark blue night sky, every window dark). S04 is night (blackout continues; SWAT van has
   headlights). S05 power station interior (bright industrial), then the town at night with ALL windows lit gold.
   S07 living room (day, then fire glow) and Milo's house exterior on fire. S08 night blackout, substation; then
   space (Earth + moon). S09 the town by day / bright.
4. CAST (all in toon.py): `milo`, `milo_socks`, `cop`, `swat1`..`swat4`, `hazmat1`, `hazmat2`, townspeople `p1`..`p8`.

## Style (ORIGINAL designs; NOT a Roblox / blocky-avatar video)
- Characters use the NEW rig `toon.py` (drop-in for avatar.py): LOW-POLY, FLAT-SHADED, FACETED people (TABS /
  Synty low-poly look), hard polygon edges visible, flat solid colours, no textures. STYLE REFERENCE (Brian's):
  `ref/style_ref_character.png` — slim adult proportions, thin neck, elbows and knees, small painted face (small dark
  eyes, thin expressive eyebrows, small mouth line), flat brown hair cap.
  Do NOT use avatar.py / cast.py characters in this film.
- Hero `milo` (toon style): short brown hair, BLUE t-shirt, navy jeans, white sneakers (as in the reference).
- Sets and props: bright, saturated, low-poly / faceted where possible, unlit-ish daylight, minimal shadows.
- No real logos, brand names, phone OS interfaces or readable brand text. "SWAT" and "POLICE" lettering are fine.

## Units & conventions
- Y is up. 1 unit ~ 1 stud. Avatar height 5.2 (feet at y=0 standing). Angles in degrees. Yaw 0 faces +Z.
- Frame 1080x1920. PHONE SAFE ZONE: key content out of the top 160 px, bottom 330 px and right 130 px.
- CAPTION BAND (this film): LOWER-MIDDLE, y 1105-1330 px. No faces or key action there.
  SUBJECT ZONE: faces and key action live in y 200-1080, x 60-950. The strip y 1340-1590 may hold only
  ground / legs / feet / floor. (This is the opposite of the last two films: frame subjects HIGHER.)
- One big clear subject per setup. Faces >= 240 px tall in close-ups, >= 130 px in mediums.

## Code layout — each file has ONE owner
| File | Owner | What |
|---|---|---|
| `engine.py`, `avatar.py`, `creatures.py`, `props.py`, `props_pt.py`, `props_misc.py`, `cards.py`, `overlay.py`, `set_*.py` (existing) | FROZEN | the kit |
| `cast.py` | CAST agent (append new styles only; never change existing ones) | new characters |
| `fx_ss.py` | FX agent | lightning, sparks, x-ray skeleton, spiked hair, aura, flames, smoke, explosions, space scene |
| `set_ss.py` | SETS agent | power station interior, substation exterior, living room with carpeted treadmill + calendar |
| `props_ss.py` | PROPS agent | SWAT van, glass box on cart, sock dust piles, blanket cocoon, streetlight, exploding phone |
| `audio/*` | AUDIO agent | narration edit, alignment, synthesised SFX (NO music), mix, cuts/cues/words json |
| `timing.py`, `frame.py`, `shots.py`, `world.py`, `render_film.py`, `tools/*`, `captions_data.py`, `briefs/*` | director | glue |
| `shots_a.py`..`shots_c.py` | animator agents (phase 2) | one act each |
`ref/film6/`, `ref/film7/`, `ref/film8/` are older films (read-only examples). `ref/sheets/*.jpg` show what already
exists (cast, faces, poses, props, town views, overlays, fx). OPEN the ones that touch your job before designing.
`tests/<agent>/` = your scratch.

## Shared API contracts (fixed names; build against these even while another agent is still writing its side)
### fx_ss.py (FX agent)
```python
CYAN = (90, 230, 255); CORE = (235, 252, 255)
bolt(a, b, t, seed=0, width=0.22, jag=1.0, branches=2, color=CYAN, k=1.0) -> [items]
    # jagged low-poly lightning from world point a to b: chunky segments (boxes/prisms) with a white-hot core and
    # cyan additive glow billboards; re-jags on a 1/15 s step (quantise t), deterministic from (seed, step).
    # k = 0..1 intensity (fade). Readable at 1080 px from 20 units away.
arcs(pos, t, seed=0, n=5, radius=0.8, k=1.0) -> [items]     # small crackling arcs around a point (doorknob,
    # fingertips, the treadmill cocoon, glass box)
sparks(pos, t, seed=0, n=14, speed=6.0, dir=None, k=1.0) -> [items]   # t = seconds since emission; shards fly out
    # under gravity and fade by ~0.6 s
xray_items(style, pose, k=1.0, t=0.0) -> [items]
    # THE SKELETON FLASH: draw INSTEAD of avatar_items(style, pose): the body as a translucent electric-blue shell +
    # a glowing white low-poly skeleton inside (skull with dark eye sockets, spine, ribcage, pelvis, arm and leg
    # bones that follow the pose's limb angles). Must read instantly as "skeleton visible through his body" in a
    # medium shot. k blends (0 = normal avatar look is NOT required; the caller alternates frames for flicker).
spike_hair(style, pose, k=1.0) -> [items]   # Milo's hair standing straight up (electrocuted): replaces the hair;
    # pair with a style variant: spiked_style(style) -> style dict without its hair blocks
aura(style, pose, t, k=1.0, color=CYAN) -> [items]   # pulsing electric glow + a few crawling arcs around a body
puff(pos, t, seed=0, size=1.0, color=(240,240,240)) -> [items]   # bulbous low-poly cartoon smoke cloud, t since
    # spawn, grows then fades by ~1.2 s (white; grey/black via color for burnt van / phones)
flames(pos, size, t, seed=0) -> [items]       # cluster of low-poly flame tongues (orange-yellow, emit), flickering
house_fire(t, k=1.0, lot_x=0.0) -> [items]    # Milo's town house on fire: flames pouring from windows and the
    # roof edge, a dark smoke column, orange glow; designed to sit on set_town's house at lot x=0
shockwave(pos, t, radius=8.0) -> [items]      # flat ring expanding along the ground, t since impact
explode(pos, t, seed=0, size=1.0) -> [items]  # small cartoon explosion: flash + orange burst + grey puff (phones)
space_items(t, beam=0.0, bounce=0.0) -> [items]   # Earth (low-poly sphere, blocky green continents, blue ocean,
    # dark night side with a few city lights) + the moon (set_sky.moon_items ok) + a huge cyan lightning BEAM
    # blasting off Earth's surface (beam 0..1 = how far it has travelled) and ricocheting off the moon
    # (bounce 0..1). SPACE = landmarks, CAMS['space_wide'], CAMS['space_close'], SPACE_LOOK (look dict)
```
### set_ss.py (SETS agent) — every set built far from the town, in its own space
```python
power_items(t=0.0) -> [items]     # POWER STATION interior (around (0,0,-600)): bright industrial hall, big
    # chunky generators/turbines, warning stripes, a control panel with dials, a THICK COPPER CABLE coming down
    # to a terminal post at hand height (the "wire"), a fuzzy SHAG RUG (bright colour, tufted texture) on the floor
    # in front of it where Milo shuffles. POWER landmarks: 'rug' (stand point), 'wire_tip' (xyz the finger
    # touches), yaw dict; CAMS 'wide', 'medium', 'feet' (low, for the socks), 'touch'
substation_items(t=0.0) -> [items] # night SUBSTATION exterior (around (220,0,220) on the town ground): transformers,
    # insulator stacks, chain-link fence, a massive cable stub/terminal on a pedestal 'tap' at hand height, a path
    # for the cart to roll in, work lights. SUB landmarks 'tap', 'cart_stop', 'workers' (2 spots), CAMS
    living_items(t=0.0, fire=0.0) -> [items]   # LIVING ROOM (around (0,0,-900)): sofa, TV, rug, window(s) with
    # sky outside, a WALL CALENDAR, and the CARPETED TREADMILL (carpet belt texture scrolls with t) in the middle.
    # fire 0..1 = orange glow through the windows + flames at the window frame + smoke under the ceiling.
calendar_items(t, rate=12.0) -> [items]   # wall calendar whose pages tear off and fly across the room at `rate`
    # pages per second (deterministic per page). LIVING landmarks 'tread' (stand point on the belt), 'calendar',
    # CAMS 'wide', 'medium', 'calendar'
POWER_LOOK, SUB_LOOK, LIVING_LOOK         # look dicts (like set_shop.SHOP_LOOK)
```
### props_ss.py (PROPS agent)
```python
prop(name, m=None, pos=None, rot=(0,0,0), scale=1.0, t=0.0, **kw) -> [items]   # same convention as props.prop
names:
 'van'        black SWAT van (~6 long, 3 tall), yellow side stripe, "SWAT" lettering, light bar, headlights (emit);
              kw charred=0..1 (paint goes sooty black-grey, windows crack dark, light bar dead), doors_open=0..1
 'glass_box'  person-size glass cube (~2.6 x 5.8 x 2.6) on a wheeled steel cart with a push handle; translucent
              glass with bright edges; kw glow=0..1 (blue light filling it), shake (jitter amplitude, caller drives t)
              and a small HOLE in the front pane at hand height: glass_hole(pos, rot) -> world xyz of the hole
 'sock_dust'  a small smoking grey dust pile (where a sock was), kw k=0..1 (0 = flat, 1 = full pile)
 'wool_sock'  one thick white wool sock (for close-ups / disintegration), kw dissolve=0..1
 'cocoon'     a giant lumpy cocoon of 12 layered fleece blankets (assorted bright colours, plaid / stripes),
              ~3.2 wide x 6 tall, with a gap at face height; kw shuffle=t (bob/wiggle cycle). cocoon_face_m(pos, yaw)
              -> matrix where Milo's head goes so his face shows through the gap
 'streetlight' metal streetlight (~8 tall, grey steel pole, lamp head), kw lit=0..1; origin bottom centre
 'phone_boom' a phone (reuse props 'phone' look) at moment of exploding: kw k=0..1 (crack, swell, then pieces)
```
### cast.py (CAST agent) — append styles, change nothing existing
```
'cop'        navy police uniform, peaked cap, gold badge, belt, black shoes; moustache optional
'swat1'..'swat4'   bright YELLOW thick rubber suits (rubber gloves + boots in darker yellow/black), black
             helmet with a dark visor (face partly visible below), "SWAT" chest print; slight variations
'hazmat1','hazmat2'   white / lime hazmat suits with hood and round clear face window + gas-mask filter
'milo_socks' Milo, shoes replaced by chunky white wool socks (ribbed cuff)
```

### Shot functions (animators, phase 2)
```python
def s04(t, g): return {'cam':..., 'items':[...], **look('night', ...), 'overlay':[...]}
```

## Hard rules for every agent
- Only edit files you own. Scratch output only in `/home/user/xolefray/static-shock/tests/<your-name>/`.
- Kit modules are FROZEN. Import and reuse them (engine items, props.prop, props fx: glow, sparkle, puff, beam,
  burst; props.on_head, props.held_m; avatar hand/head matrices). ADD beside them in your own file.
- 4 CPU cores are shared by several agents: render stills at 540x960 while iterating; no video renders.
- Required loop: render stills, OPEN each PNG with the Read tool and really look at it, critique it like an art
  director, fix, repeat. At least 3 passes. Check one final still at 1080x1920.
- Determinism: everything is a pure function of its inputs. Random layouts use ONE RNG PER OBJECT seeded from
  (seed, index) with every draw unconditional; never seed from `hash()` of a string; no state between frames.
  Cache static item lists; never mutate a cached list you return.
- Performance: a full frame must stay under ~0.9 s at 1080x1920. Report item counts and render time.
- Final report (at most 25 lines): the API (exact signatures), sheet paths, recipes others need, and an honest
  list of weak spots at the bottom, worst first.
- Never call ElevenLabs or any generation service. No network downloads for art or audio.
- Do not run git commands (the director commits). If you are denied permission for something, stop and report it.
