# BRIEF — "In This Town, Everything Stops at 99%"

Read this first. The source bible is `briefs/BIBLE_99.md` (story, shot ideas, SFX table). This brief overrides it
where they differ. `briefs/DIRECTION.md` is the shot-by-shot direction.
Project root: `/home/user/xolefray/stops-at-99` (ALWAYS use absolute paths).

## The film
~70 s vertical comedy short, 1080x1920, 30 fps, narrated by a fast deadpan storyteller (Milo). In a bright blocky
suburb, EVERYTHING stops at 99%: a baker's 10-tier wedding cake hangs one inch above the picnic table, downloads
freeze, every vending-machine snack hangs by one corner, a guy has been mid-sneeze since 2021 (cobwebs on him).
Finish one thing to 100% and the curse breaks. Rich kids drop their last toy brick down a drain. The neighbour has
been bench-pressing two stacked pickup trucks for four days, stuck one inch from the rack. Claw machines drop the
prize at 99%, so Grandma kicks the glass out, crawls in and walks home with forty giant teddy bears. Milo tries to
dunk on a three-foot toddler hoop: the ball spins on the rim and pops out; he collapses. Five seconds later his
turtle Kevin chomps the ball, belly-flops through the hoop and shatters the backboard: 100%. The curse explodes:
vending machines bury Main Street in chips, the sneeze guy unleashes a hurricane, the neighbour racks the trucks,
yells "lightweight" and both his arms pop off and roll down the driveway.
THREE TIMES a character on screen yells a supplied meme clip ("AH! Almost, almost, almost!", ~3.7 s) while the
narrator is silent and the music is muted: the Baker (S01), the Neighbour (S04), Milo (S06).

Quality bar: a polished, appealing toy-like animated short that reads instantly on a phone: big faces, rich
saturated colour, readable silhouettes, grounded shadows, clear staging, snappy animation.

## Continuity rules (every agent)
1. THE 99% BAR is the film's recurring symbol: a chunky game-style progress bar (dark rounded track, bright fill
   that stops a sliver short of the end, big "99%" beside/inside it). It floats over every stuck thing (small,
   `bar99.py` 2D overlay tracked to a world point) and hangs GIANT in the sky over the town (3D, `bar99.py`).
   At 99% the fill is amber/yellow-orange and flickers; at 100% it is bright green. Same design at every size.
2. "ONE INCH": stuck things hang a clearly visible small gap from done (cake base above the table, barbell below
   the rack hooks, ball on the rim, chip bag by one corner). Exaggerate the gap enough to read on a phone.
3. CAST (kit styles; the director adds the new ones to cast.py, see table):
   - Milo = `milo`. Deadpan. Grandma = `grandma`, stern, unbothered. Kevin = the TURTLE (`creatures.turtle_items`).
   - The Neighbour = `gymbro` (NEW style: brown hair, thick moustache, red sweatband, grey tank top, shorts).
   - Baker = `baker` (NEW: white chef hat, white apron). Sneeze guy = `sneezer` (NEW). Vending guy = `stu5`.
     Arcade worker = `worker` (NEW). Rich kids = `richkid1`, `richkid2` (NEW). Townspeople = `t1`..`t8` (the
     kit's town styles WITHOUT boots). Never use `town1`..`town8` (iron boots from an older film).
4. LIGHT: bright sunny day in every shot (`world.look('day', ...)`). Never dark, never muddy.

## Style (ORIGINAL designs, not a copy of any real game)
- Generic blocky "R6-style" avatars: rectangular legs, torso, arms, rounded cylinder head, no neck/elbows/knees/
  fingers. Limbs are rigid blocks that pivot only at shoulders and hips.
- Flat 2D face decals, chunky low-poly hair, flat clothing colours. Matte plastic toy look, bevelled edges.
- Everything is an original design: no real game maps, UI skins, logos, brand names, default avatars or catalog
  items, no real phone/OS interface, no readable brand text (the toy bricks are generic studded bricks, the
  vending machine says SNACKS, the arcade says ARCADE, the trucks have no badges).

## Units & conventions
- Y is up. 1 unit ~ 1 stud. Avatar height 5.2 (feet at y=0 when standing). Angles in degrees. Yaw 0 faces +Z.
- Frame 1080x1920. PHONE SAFE ZONE: keep key content out of the top 160 px, bottom 330 px and right 130 px.
- CAPTION BAND: y 480-700 px (upper-middle) is reserved for captions: no faces, key action or lettering there.
  SUBJECT ZONE: faces and key action live in y 715-1540, x 60-950. The strip y 170-470 (above the caption) may hold
  sky / background / big set pieces and the 99% bar.
- One big clear subject per setup. Faces >= 240 px tall in close-ups, >= 130 px in mediums. Something changes
  every 2-3 s (hard cut to a new setup, zoom punch, whip, shake).

## Town layout (existing `set_town.py`, read its docstring)
Main street along X (road z 3..11, sidewalks z 0.5..2.7 and 11.3..13.5). Hero row of houses on the -Z side, fronts
at z=-12, lots centred x = -40 (lavender), -20 (Grandma, mint), 0 (MILO, sky-blue), +20 (NEIGHBOUR, peach + garage),
+40 (pink). Cameras normally stand on the +Z side looking toward -Z. A small empty PARK lies behind Grandma's back
fence (x -42..2, z -54..-80, open sky behind, back road z -44..-52 in front of it).
Placements for this film (director's `world.py` will hold the final numbers; asset agents own the exact spot of
their set piece and report it):
- PICNIC (S01): in the park, around (-6, 0, -62). Cake + table + baker. Camera looks toward -Z (sky + trees).
- ARCADE (S05): in the park, facade centred x ~ -30, front at z ~ -56 facing +Z; the claw machine stands OUTSIDE
  on the pavement in front of it.
- VENDING MACHINE (S02, S10): hero sidewalk of Main Street around (-11, 0.08, 1.3), front facing +Z.
- SNEEZE GUY: on the same sidewalk ~5 units to the +X side of the machine.
- DRAIN (S04 b1): at the kerb of Main Street in front of the lavender lot (x ~ -40).
- BENCH PRESS (S04, S10): the Neighbour's front lawn (lot x=+20), beside his driveway.
- TODDLER HOOP (S06-S08): Milo's front lawn / path (lot x=0).
- SKY BAR (S03, S09): high over the hero row, readable from a street camera tilted up.

## Code layout — each file has ONE owner
| File | Owner | What |
|---|---|---|
| `engine.py`, `avatar.py`, `creatures.py`, `props.py`, `props_pt.py`, `props_misc.py`, `cards.py`, `overlay.py`, `set_*.py` | FROZEN (nobody edits; director patches only) | the kit |
| `cast.py`, `world.py`, `timing.py`, `frame.py`, `shots.py`, `render_film.py`, `tools/*`, `captions_data.py`, `briefs/*` | director | glue, new cast styles |
| `props_gym.py` | GYM agent | weight bench + rack, bent barbell, pickup trucks (stacked), DAY 4 sign, loose arms, toy-brick castle + last brick + storm drain |
| `props_food.py` | FOOD agent | 10-tier wedding cake (hang / wobble / tip / splat), picnic table, vending machine (stuck bag, burst), chip bags, chip flood + chip mountain, cobwebs, sneeze gust fx |
| `props_play.py` | PLAY agent | arcade facade, claw machine (intact / glass kicked out), giant teddy bears + carried bear stack, toddler hoop, basketball, backboard shatter |
| `bar99.py` | BAR agent | the 99% bar: 2D tracked bar overlay, title card, download card, 3D giant sky bar (99% flicker, 100% green, shatter) |
| `audio/*` | AUDIO agent | narration edit, alignment, meme drops, SFX, music, mix, cuts/cues/words json |
| `shots_a.py`, `shots_b.py`, `shots_c.py` | animator agents (phase 2) | one act each |
`ref/film7/`, `ref/film6/` and the kit's own `shots_a..d.py` (film 8) are WORKING EXAMPLES (read-only).
Reference sheets of what already exists: `/root/.claude/skills/synced/d3c23fb6-8b08-4830-8931-21c84bc50e07_1093e16e-d774-406e-a316-faabcbe06abf/blocky-story-shorts/kit/sheets/*.jpg`
(cast_lineup, cast_poses, props_catalog, town_views, kevin_states, film8_*). OPEN the ones that touch your job
before designing anything. `tests/<agent>/` = your scratch.

## Shared API contracts (fixed names; build against these even while another agent is still writing its side)
Existing APIs are documented in each module's docstring (engine.py, avatar.py, cast.py, props.py, creatures.py,
overlay.py, set_town.py, world.py) and are frozen. All new prop modules follow the kit convention
`prop(name, m=None, pos=None, rot=(0,0,0), scale=1.0, t=0.0, **kw) -> [items]` (see props.prop / props_pt.prop),
origin = the natural grip or ground-contact point, and a module docstring that is the reference: every name, its
kwargs, its size, and RECIPES (how an avatar stands at / holds / lies on it, suggested cameras, item counts).

### props_gym.py (GYM agent)
```python
prop names:
 'bench'        chunky gym weight bench + two tall rack uprights with J-hooks (red/black/steel, toy-like), sized so
                a 5.2-tall avatar lies flat on its back on it; origin = ground centre under the bench
 'barbell'      long steel bar, kw bend=0..1 (comically bowed under load), origin = bar centre
 'pickup'       blocky toy pickup truck ~11 long x 4.6 wide x 4.6 tall, kw color=(r,g,b) (film uses RED and BLUE),
                chunky wheels, windows, no badges; origin = ground centre
 'day_sign'     small cardboard sign on a wooden stake stuck in the grass, hand-written "DAY 4" (kw text),
                readable at 150 px wide; origin = ground point
 'loose_arm'    a detached avatar arm block (1 x 2 x 1, kw style='gymbro' for skin/sleeve colours) with a little
                round shoulder peg at one end; origin = centre (it will roll down a driveway)
 'brick'        ONE generic studded toy brick (2x4 studs), kw color, ~0.5 long at scale 1; origin = centre
 'brick_castle' a kid's toy-brick castle ~4 wide x 4.5 tall built of bright studded bricks, with ONE obvious
                missing brick (an empty slot at the top of the front tower, kw done=False; True fills it)
 'drain'        a kerbside storm drain: dark slotted grate + kerb opening, sized to the town kerb (see set_town
                KERB), origin = centre of the grate at road level
helpers:
 bench_rig(pos, yaw, k, t, shake=0.0) -> {'items': [...], 'pose': pose for the lifter, 'bar': xyz, 'hooks': xyz,
                'gap_point': xyz}   # the whole gag: bench + rack, the lifter's lying pose with both arms straight
                up gripping the bar, the bent barbell with TWO pickups stacked on it (red below, blue on top,
                absurd but stable-looking: sitting crosswise balanced on the bar), k = 0 bar hangs ONE INCH
                (exaggerated to ~0.35 units) below the hooks, k = 1 bar racked in the hooks; shake = tremble amount
 stand_after(pos, yaw) -> pose      # where the lifter stands up beside the racked bar (S10)
 arms_off(style, pose, t, slope_dir) -> [items]   # two loose arms: t = seconds since the pop: they jump off the
                shoulders (use avatar shoulder positions), drop, bounce once and ROLL along slope_dir (unit xz
                vector, e.g. down the driveway) with visible tumbling; deterministic. The director gives the
                avatar pose key 'no_arms': True (both arm blocks hidden) for the body.
GYM  # landmarks (world xyz + GYM['yaw']): 'bench' (bench spot on the neighbour's lawn, checked against set_town
     # so it does not intersect the house, garage, mailbox or trees), 'sign', 'driveway_top', 'driveway_dir',
     # 'drain' (kerb spot near x -40), 'castle' (pavement/lawn spot next to the drain), 'kids' (2 stand points)
CAMS # 'bench_wide' (whole stack + lifter + sign in the subject zone), 'bench_gap' (close on the hooks/bar gap),
     # 'bench_face' (close on the lifter's upside-down/sideways yelling face), 'after' (S10: standing lifter +
     # racked trucks + driveway), 'drain', 'castle'
```
### props_food.py (FOOD agent)
```python
prop names:
 'cake'         TEN-tier white wedding cake (tiers shrinking upward, piped frosting beads, pastel flowers, a
                topper), ~9 tall; kw tilt=deg, wobble=t (tiers wobble out of phase like jelly, pure function),
                origin = centre of the base. Reads instantly as a wedding cake at 400 px tall.
 'cake_splat'   the same cake after it tipped over: a collapsed smeared heap of tiers + frosting splats on the
                table/ground; kw k=0..1 progress of the collapse (0 = just tipping, 1 = settled), dir=(x,z)
 'cake_tray'    silver tray under the cake (the baker holds it with both fists)
 'picnic_table' wooden picnic table with benches + a white tablecloth with pastel bunting; origin ground centre
 'vending'      glowing RED snack vending machine ~3.4 wide x 6.2 tall: lit front window with rows of colourful
                snacks on spirals, "SNACKS" header, coin panel, dispenser flap; kw stuck=True puts ONE big chip
                bag hanging by one corner from the middle spiral, tilted, clearly visible (swing=t makes it sway),
                shake=t rattles the whole machine, burst=k 0..1 (front window blows out, door hanging)
 'chip_bag'     chunky foil chip bag ~0.9 tall, kw color index 0..5 (red, yellow, blue, green, orange, purple)
 'cobweb'       a grey-white cobweb patch to drape on a shoulder / between head and shoulder
helpers:
 cake_rig(pos, yaw, k, t) -> {'items', 'pose' (baker's pose: both arms forward gripping the tray), 'base': xyz,
                'table_top': xyz, 'gap_point': xyz}   # the hook: table + baker stand point + cake held ONE INCH
                (exaggerated ~0.3 units) above the table top; k: 0 hanging/wobbling, 0..1 tipping over sideways,
                1 = splat (cake_splat settled across the table and grass). Baker pose changes with k (lunge).
 cobwebbed(style, pose) -> [items]  # cobwebs draped on both shoulders + one strand from head to shoulder for an
                avatar in any pose (use avatar matrices), plus a tiny spider on a thread
 chip_burst(pos, t, n=60, seed=1) -> [items]     # chip bags blasting out of a machine front toward +Z (one RNG
                per bag, ballistic, tumbling), t = seconds since the burst
 chip_flood(x0, x1, k, t, seed=3) -> [items]     # Main Street (road z 3..11 between x0 and x1) buried in a
                mountain of colourful chip bags: k = 0 nothing .. 1 full (a wave rising and rolling toward the
                camera side), deterministic, <= 900 items at k=1, static part cached
 sneeze_gust(pos, dir, t) -> [items]             # cartoon hurricane sneeze: a big white-blue cone of wind lines /
                puffs / droplets blasting from pos along dir, t = seconds since the ACHOO (peaks 0.15, fades 1.6)
FOOD # landmarks: 'picnic' (table spot in the park), 'baker', 'vending' (hero sidewalk spot), 'vend_guy',
     # 'sneezer', 'vending2', 'vending3' (two more machine spots further along the street for S10)
CAMS # 'cake_wide' (frame 0: whole cake + baker + table, cake top below y 470 is NOT required: the cake may rise
     # through the caption band as long as the baker's face, the tray and the gap are in y 715-1540),
     # 'cake_gap' (close on the one-inch gap), 'cake_face', 'vend', 'vend_bag' (close on the stuck bag),
     # 'sneezer', 'flood' (S10: street view of the chip mountain)
```
### props_play.py (PLAY agent)
```python
prop names:
 'claw_machine' glowing PINK claw machine ~3.6 wide x 6.6 tall: glass box on a pink cabinet, joystick panel,
                prize chute, heap of plush prizes inside, a 3-prong claw on a gantry; kw claw=(x, drop 0..1,
                grip 0..1), prize=k (0 no prize in the claw, else a small teddy hanging in the claw), glass=1.0
                (0.0 = front glass kicked out: jagged edge + shards on the pavement), origin = ground centre
 'teddy'        giant brown low-poly teddy bear ~3 tall sitting (round ears, cream muzzle + belly, button eyes,
                bow), kw color variant 0..3, origin = bottom centre
 'hoop'         TINY toddler basketball hoop, rim at 3.0 units (waist height of a 5.2 avatar): chunky blue plastic
                base (water-filled look), red pole, small red-white-blue plastic backboard, orange rim, short net;
                kw shatter=None | t (seconds since the backboard shattered: backboard gone, only a jagged stub)
 'basketball'   orange ball r 0.42 with black seams, origin = centre (spin via rot)
 'arcade'       toy-like ARCADE shopfront facade ~18 wide x 9 tall for the park spot: big "ARCADE" sign with bulb
                dots, striped awning, open double doors with a dark-but-colourful interior hint (game cabinets
                silhouettes, neon), pavement slab in front; origin = ground centre of the front
helpers:
 bear_stack(n=40, seed=7) -> [items in a local frame, origin = bottom centre]   # an absurd tower/mountain of n
                teddies ~15 tall, slightly leaning, to be carried overhead; bear_carry(style, pose, t, n=40) ->
                {'items', 'pose'}: grandma's carry pose (both arms straight up) with the stack balanced on her
                fists, swaying with t (stack sway is a pure function)
 claw_demo(t_local, pos, yaw) -> [items]   # the b1 gag: claw carries a teddy toward the chute and lets go just
                short of it, t_local in seconds (drop at 1.0); 99% moment
 kick_glass(pos, yaw, t) -> [items]        # glass panel bursting inward/outward into shards, t = s since kick
 crawl_in(pos, yaw) -> pose                # grandma's pose half inside the machine (legs sticking out)
 rim_point(pos, yaw) -> xyz, ball_on_rim(pos, yaw, t, k) -> ball items (ball rolling round the rim, spinning;
                k = 0..1 how far it has tipped OUT), backboard_shatter(pos, yaw, t, seed=5) -> [items] (red/white/
                blue plastic shards + cartoon impact stars flying out, one RNG per shard)
PLAY # landmarks: 'arcade' (front centre), 'claw' (machine spot on the pavement outside), 'grandma_kick',
     # 'worker', 'walk_from' / 'walk_to' (grandma's walk line, ~14 units, clear of obstacles), 'hoop' (on Milo's
     # lot), 'milo_dunk', 'milo_flat' (where he lies face-down), 'kevin_from'
CAMS # 'claw' (machine big, prize + chute readable), 'kick', 'crawl', 'bears' (grandma + whole stack: tall
     # frame, stack may rise through the caption band, grandma's face in y 715-1540), 'hoop_wide' (Milo + hoop:
     # the height joke must read), 'rim' (close on the rim), 'flop' (low angle for Kevin's flight), 'flat'
```
### bar99.py (BAR agent)
```python
KINDS = ('bar', 'title', 'download')
draw(img, ov, g=0.0) -> PIL RGB image            # ov = one overlay dict; pure function of the dict
{'kind':'bar','xy':(cx,cy),'w':360,'pct':99,'t':t}          # the 99% bar as a 2D sticker: w = width px (120-700),
        # pct 0..100 (int or float; shows floor), amber fill < 100 with a flicker/"stuck" judder as a function of
        # t (the fill twitches 98.9-99 and the last sliver blinks), 100 = green + shine sweep + pop scale at
        # t=0..0.3 ('t' = seconds since it reached its value); 'tick_from': 98 makes the number tick up from that
        # value over the first 0.5 s. Optional 'label' (small caps text above, e.g. 'DAY 4'), 'pointer': (x, y)
        # draws a small tail toward the tracked thing.
track(cam, world_pos, w=360, dy=0) -> (cx, cy) | None       # project a world point to px for 'xy' (None when
        # behind the camera or outside the safe area by more than 60 px); keeps the bar out of the caption band
        # (y 480-700): if it would land there it is pushed above (y <= 440) or below (y >= 740), whichever is
        # nearer
{'kind':'title','t':t,'text':'EVERYTHING STOPS AT 99%','y':300}   # frame-0 title: bold white, thick black
        # outline, "99%" in amber, with the bar under it; fully visible at t=0 (no fade-in), small pulse
{'kind':'download','xy':(cx,cy),'t':t,'w':620}   # generic "download" window card: file icon, "DOWNLOADING...",
        # bar frozen at 99%, a spinning wait ring, "Time left: forever" ; original design, no OS look
sky_bar(pct=99.0, t=0.0, shatter=None) -> [items]   # GIANT 3D bar in the sky over the hero row (emit + bloom, a
        # slight translucency, readable "99%" >= 300 px tall from CAMS['sky']); pct 99 flickers with t; pct 100 =
        # blinding green; shatter = seconds since it exploded: the bar breaks into hundreds of glass-like shards
        # flying outward and raining down, with golden light rays from the centre (one RNG per shard)
SKY  # {'pos': centre xyz, 'size': (w, h)}; CAMS = {'sky': street cam tilted up with the town roofs along the
     # bottom of the frame and the bar in y 720-1300, 'sky_wide': further back, 'crowd': townspeople looking up}
```
The director wires `frame.py` so overlay dicts whose kind is in `bar99.KINDS` are drawn by `bar99.draw`.

### Director additions (exist before phase 2)
- `cast.py`: styles `gymbro`, `baker`, `sneezer`, `worker`, `richkid1`, `richkid2`, `t1`..`t8`.
- `avatar.py`: pose keys `no_arms` / `no_arm_l` / `no_arm_r` (True hides that arm block).
- `world.py`: `yell(g)` -> mouth-open amount 0..1 during the three meme drops (from the clip's loudness), and the
  final placements.

## Hard rules for every agent
- Only edit files you own. Scratch output only in `/home/user/xolefray/stops-at-99/tests/<your-name>/`.
- The kit modules are FROZEN. Import and reuse them (engine items, props.prop, props fx: glow, sparkle, puff, beam,
  burst; props.on_head, props.held_m; avatar hand/head matrices). ADD beside them in your own file.
- 4 CPU cores are shared by several agents: render stills at 540x960 while iterating; no video renders.
- Required loop: render stills, OPEN each PNG with the Read tool and really look at it, critique it like an art
  director, fix, repeat. At least 3 passes, 5 at most; build sheets (several views in one PNG) rather than many
  single stills. Check one final still at 1080x1920.
- Determinism: everything is a pure function of its inputs. Random layouts use ONE RNG PER OBJECT seeded from
  (seed, index) with every draw unconditional; never seed from `hash()` of a string; no state between frames.
  Cache static item lists; never mutate a cached list you return (return a fresh list or document it).
- Performance: a full frame must stay under ~0.9 s at 1080x1920. Report item counts and render time.
- Final report, AT MOST 30 LINES: exact signatures, landmark and camera names, recipes others need, sheet paths,
  and an honest list of weak spots, worst first. Everything else belongs in your module docstring.
- Never call ElevenLabs or any generation service. No network downloads for art or audio.
- Do not run git commands (the director commits). If you are denied permission for something, stop and report
  it; do not work around it.
