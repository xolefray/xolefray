# BRIEF — "In This Town, Every Chest Has a 1-in-137,500 Pirate Token"

Read this first. The source bible is `briefs/BIBLE.md` (story, shot ideas, SFX table). This brief overrides it where
they differ. `briefs/DIRECTION.md` is the shot-by-shot direction.
Project root: `/home/user/xolefray/pirate-token` (ALWAYS use absolute paths).

## The film
~59 s vertical comedy short, 1080x1920, 30 fps, narrated by a fast deadpan kid storyteller (Milo). In a bright
blocky suburb, every treasure chest has a 1-in-137,500 chance of dropping the PIRATE TOKEN (a glowing golden skull
coin). Whoever finds it gets the whole item shop for free. A purple STORM WALL is closing in on the town, and nobody
cares: everyone just opens chests. A guy calmly smashes chests inside the storm while his squad gets jumped behind
him. Milo and his squad wear mining helmets and carry pickaxes like tired coal miners. Rich kids knock down a whole
tower to break chests faster. The neighbour opened 50,000 and now runs a conspiracy board ("paid actors"). Grandma
tried once, pulled a loading-screen picture, quit. Milo: four days, 40,000 chests, zero tokens, while his turtle
Kevin chewed rocks. Final Treasure Hour: the squad sprints, nothing; the squad gives up and LEAVES THE PARTY
(teleport beams). Three seconds later Kevin trips into one rusty leftover chest in the storm. POP: the Pirate Token.
Milo now owns the entire store, Kevin wears a golden bandana, and the squad blocked his number.

Quality bar: a polished, appealing toy-like animated short that reads instantly on a phone: big faces, rich
saturated colour, readable silhouettes, grounded shadows, clear staging, snappy animation.

## Continuity rules (every agent)
1. THE PIRATE TOKEN: a chunky golden coin with a skull-and-crossbones face, glowing (emit + bloom), about 1.6 across
   as a real object. It appears as a see-through HOLOGRAM (advert) in S01 and as the real thing in S09-S10.
2. CHESTS: glowing golden treasure chests are everywhere (kit prop `chest`). Opened ones are EMPTY (dark inside, no
   light). The S08/S09 chest is different on purpose: small, battered, RUSTY brown-orange, dull, no glow, until it
   pops.
3. THE STORM: a giant translucent swirling PURPLE wall crossing the main street at about x = +34 (everything with
   x > 34 is inside the storm: purple-tinted light). It is visible from the street as a looming purple curtain.
   Bright, saturated, toy-like purple (never dark or muddy).
4. CAST (existing kit styles; do not restyle):
   - Milo = `milo` (caramel messy hair, red/white varsity hoodie). Tired / deadpan faces.
   - Milo's squad (3) = `carry1` (green hoodie), `stu6` (orange 9 jersey), `stu10` (navy 4 jersey). In S02, S06, S07
     Milo and the squad wear yellow MINING HELMETS with a headlamp and carry PICKAXES.
   - "That guy" (S01) = `blondie` (blond, blue shirt; use face 'deadpan', never 'off'). His squad getting jumped =
     `stu1`, `stu5`, `stu8`.
   - Rich kid (S03) = `vince` (shades, gold boots).  Neighbour = `neighbor` + tin-foil hat.  Grandma = `grandma`.
   - Kevin = the TURTLE (`creatures.turtle_items`), blank unbothered stare. (NOT the human style `kevin`.)
   - Never use `town1`..`town8` (they wear iron boots from an older film).
5. LIGHT: S01-S05 bright sunny day (`look('day')`; purple-tinted inside the storm). S06 golden hour. S07-S09
   twilight near the storm edge (still readable and colourful, never dark). S10 bright shop interior.

## Style (ORIGINAL designs, not a copy of any real game)
- Generic blocky "R6-style" avatars: rectangular legs, torso, arms, rounded cylinder head, no neck/elbows/knees/
  fingers. Limbs are rigid blocks that pivot only at shoulders and hips.
- Flat 2D face decals, chunky low-poly hair, flat clothing colours. Matte plastic toy look, bevelled edges.
- Everything is an original design: no real game maps, UI skins, logos, brand names, default avatars or catalog
  items, no real phone/OS interface, no readable brand text. The storm, chests, pickaxes and token are generic.

## Units & conventions
- Y is up. 1 unit ~ 1 stud. Avatar height 5.2 (feet at y=0 when standing). Angles in degrees. Yaw 0 faces +Z.
- Frame 1080x1920. PHONE SAFE ZONE: keep key content out of the top 160 px, bottom 330 px and right 130 px.
- CAPTION BAND: y 480-700 px (upper-middle) is reserved for captions: no faces or key action there.
  SUBJECT ZONE: faces and key action live in y 715-1540, x 60-950. The strip y 170-470 (above the caption) may hold
  only sky / background / big set pieces (storm wall, shop sign, the token hologram is OK there if it is also
  readable).
- One big clear subject per setup. Faces >= 240 px tall in close-ups, >= 130 px in mediums. Something changes
  every 2-3 s (hard cut to a new setup, zoom punch, whip, shake).

## Town layout (existing `set_town.py`, read its docstring)
Main street along X (road z 3..11). Hero row of houses on the -Z side, fronts at z=-12, lots centred x = -40
(lavender), -20 (GRANDMA mint cottage), 0 (MILO sky-blue), +20 (NEIGHBOUR peach), +40 (pink, INSIDE THE STORM).
Cameras normally stand on the +Z side looking toward -Z. New pieces for this film:
- STORM WALL at x ~ +34 (set_storm.py).
- COLLAPSING TOWER (set_storm.py): a tall blocky apartment tower, placed by the STORM agent where it reads well
  from a street camera and hides no existing house (NOT in the park rectangle below).
- ITEM SHOP (set_shop.py): exterior in the small park behind Grandma's back fence (park rectangle x -42..2,
  z -54..-80, facing +Z toward the back road z -44..-52), plus a separate interior room.

## Code layout — each file has ONE owner
| File | Owner | What |
|---|---|---|
| `engine.py`, `avatar.py`, `cast.py`, `creatures.py`, `props.py`, `overlay.py`, `set_town.py`, `set_sky.py`, `set_bedroom.py`, `set_school.py`, `set_yard.py` | FROZEN (nobody edits) | the kit: renderer, rig, cast, Kevin, old props, overlays, sets |
| `set_storm.py` | STORM agent | storm wall + storm look, collapsing tower with chest rain |
| `set_shop.py` | SHOP agent | item shop exterior ($0 FREE sign) and interior (full / emptied) |
| `props_pt.py` | LOOT agent | pirate token, chest variants + chest pile, pickaxe, mining helmet, Kevin's gold bandana, Milo's golden haul, party-leave teleport beam, token pop fx |
| `props_misc.py` | MISC agent | tin-foil hat, conspiracy corkboard, loading-screen picture, trash can, bandage roll, spoon |
| `cards.py` | CARDS agent | 2D overlay cards: chest counter, sky timer, party-left toast, blocked-number popup, token banner |
| `audio/*` | AUDIO agent | narration edit, alignment, SFX, music, mix, cuts/cues/words json |
| `timing.py`, `frame.py`, `shots.py`, `world.py`, `render_film.py`, `tools/*`, `captions_data.py`, `briefs/*` | director | glue, do not edit |
| `shots_a.py` ... `shots_d.py` | animator agents (phase 2) | one act each |
`ref/film7/` and `ref/film6/` hold older films' shots and briefs as WORKING EXAMPLES (read-only).
`ref/sheets/*.jpg` show what already exists (cast, faces, poses, Kevin, props, town views, overlays). OPEN the ones
that touch your job before designing anything. `tests/<agent>/` = your scratch.

## Shared API contracts (fixed names; build against these even while another agent is still writing its side)
Existing APIs are documented in each module's docstring (engine.py, avatar.py, cast.py, props.py, creatures.py,
overlay.py, set_town.py, world.py) and are frozen. NEW for this film:

### set_storm.py (STORM agent)
```python
STORM_X = 34.0
storm_items(t, cam=None) -> [items]   # the wall: a towering translucent purple curtain along Z at x ~ STORM_X
                                      # (slightly curved / wavy), swirling slowly with t (pure function of t),
                                      # bright rim glow at the ground line, a few lightning-free swirl streaks and
                                      # drifting motes. Looks good from OUTSIDE (street cams looking toward +X) and
                                      # from INSIDE (cams at x > 34 looking toward -X or along the street).
storm_look(k=1.0, center=None, radius=30) -> look dict   # purple-tinted version of world.look('day') for cameras
                                      # inside the storm (k = 0..1 tint amount); faces stay bright and readable
twilight_look(center=None, radius=30) -> look dict       # S07-S09: soft twilight near the storm edge, purple
                                      # rim light from the wall, still colourful, faces readable
STORM     # landmarks (world xyz) + STORM['yaw'][name]: 'guy' (S01: the chest spot inside the storm on the
          # street, x ~ 38..40), 'guy_chest', 'jumped' (his squad's fight spot ~7 behind him), 'edge_street'
          # (S07: on the road just outside the wall, x ~ 27), 'edge_squad' (3 spots near it), 'alley'
          # (S08/S09: kerb spot at the wall's foot where the trash can + rusty chest sit, x ~ 31..33),
          # 'alley_milo', 'alley_kevin_from'
CAMS      # suggested cameras for each landmark (hook_guy, hook_wide, edge_medium, alley_low, alley_pop ...)
tower_items(k, t=0.0) -> [items]      # the apartment tower: k = 0 standing .. 1 collapsed (tilts, breaks into big
                                      # blocky chunks, deterministic), dust puffs; TOWER landmarks + CAMS['tower']
chest_rain(k, t, n=24, seed=5) -> [items]   # golden chests tumbling out of the collapsing tower onto the street
                                      # (one RNG per chest, deterministic paths)
TOWER     # {'pos', 'height', 'street_spot' (where the rich kid stands), 'cam' hints}
```
### set_shop.py (SHOP agent)
```python
shop_exterior(t=0.0) -> [items]       # toy-like ITEM SHOP building in the park (see layout), big rooftop sign with
                                      # a huge "$0 FREE" price tag (readable at 1080 px from the suggested cam),
                                      # striped awning, display window with loot silhouettes. Original design, no
                                      # brand names. Sign text may also say "ITEM SHOP".
shop_interior(stock=1.0, t=0.0) -> [items]   # separate enclosed bright room (own floor/walls, built far from the
                                      # town, e.g. around (0, 0, -300)): shelves along the back and side walls,
                                      # counter, "$0" price tags. stock 1.0 = shelves packed with colourful loot
                                      # (crowns, capes, pickaxes, hats, potions: generic), 0.0 = completely EMPTIED
                                      # shelves (a few price tags swinging, one lonely hanger, dust squares).
SHOP      # landmarks + SHOP['yaw']: 'sign' (xyz of the sign centre), 'token_spot' (where the hologram token floats
          # above the sign), 'front' (stand point outside), interior: 'milo' (hero stand point), 'kevin'
          # (beside him), 'shelf_back'
CAMS      # 'ext_hero' (S01 b2: sign + token spot big in frame), 'int_wide' (S10: Milo + Kevin + empty shelves),
          # 'int_medium', 'int_kevin'
SHOP_LOOK # look dict for the bright interior (director wires it as world.look('shop'))
```
### props_pt.py (LOOT agent)
```python
prop(name, m=None, pos=None, rot=(0,0,0), scale=1.0, t=0.0, **kw) -> [items]   # same convention as props.prop
names:
 'token'        the Pirate Token: thick golden coin r 0.8, raised rim, skull-and-crossbones relief on both faces
                (chunky, readable at 150 px), emit glow; origin = centre, face toward +Z. kw holo=False (True =
                translucent glowing hologram version with scan-line shimmer, for adverts), spin handled by caller
                via rot, glow=0..1 (halo strength), rays=0..1 (rotating light rays behind it)
 'chest_gold'   wrapper of the kit chest with kw open=0..1, glow, empty=False (True = opened and EMPTY: dark
                inside, no light)
 'chest_wood'   plain wooden chest (same size), open=0..1, empty=True default
 'chest_rusty'  the leftover chest: 0.8x size, battered, rust-orange/brown, dented lid slightly askew, one broken
                hinge; kw open=0..1, glow=0..1 (gold light leaking out when it pops), shake
 'pickaxe'      chunky toy pickaxe ~3.4 long, wooden handle, grey-steel double-pointed head; origin = grip at
                mid-handle, head up (+Y), like the kit 'shovel'. kw gold=False
 'helmet'       yellow mining hard-hat with a round headlamp on the front (kw lamp=0..1 emit) and a small brim;
                sits on an avatar head via props.on_head(style, pose): prop('helmet', m=P.on_head(style, pose)).
                Must fit milo, carry1, stu6, stu10 (different hair): give a `sink` recipe per style.
 'bandana'      tiny golden pirate bandana for Kevin's head (knot + two tails at the back, a small skull dot);
                helper kevin_bandana(pose) -> items placed on the turtle's head for any Kevin pose
 'crown_stack'  an absurd wobbling stack of 4-5 golden crowns for Milo's head (via P.on_head), kw n, wobble=t
 'cape'         golden cape hanging from an avatar's shoulders; helper cape_items(style, pose, t)
helpers:
 held_pickaxe(side='r') -> dict for pose['prop_r'] / ['prop_l']  (carried over the shoulder: recipe with arm
                angles; and a swing recipe: swing_pose(pose, phase) -> pose with the arm + pickaxe swinging down
                onto a chest in front of the avatar, impact at phase 0.5)
 chest_pile(seed, center, radius, n, height) -> [items]   a MOUNTAIN of opened empty chests (gold + wood mixed,
                lids open at random angles), deterministic (one RNG per chest), static -> cache it; returns
                also via pile_top(seed, center, ...) the stand/sit points: where Milo is buried waist-deep and
                where Kevin sits on a chest
 leave_beam(pos, t) -> [items]   party-leave teleport: bright blue vertical beam; t = seconds since the leave
                (0-0.15 flash in, body should be hidden by caller after 0.2, beam thins and fades by 0.7, a few
                rising square motes)
 token_pop(pos, t) -> [items]    the POP: column of dazzling gold light blasting up from pos + ring burst +
                sparkles; t = seconds since the pop (peaks 0.1, settles to a steady glowing column by 0.8)
```
### props_misc.py (MISC agent)
```python
prop(name, m=None, pos=None, rot=(0,0,0), scale=1.0, t=0.0, **kw) -> [items]   # same convention as props.prop
names: 'tinfoil_hat' (shiny crinkled silver cone-ish hat, sits on a head via props.on_head),
       'corkboard' (standing conspiracy board on two legs, ~4.5 wide x 3.4 tall, cork surface, 6-8 pinned photos of
                    treasure chests and gold coins, red yarn zig-zag between pins, a big hand-written red
                    "PAID ACTORS" strip across the top, a few "?" notes; front = +Z, origin bottom centre),
       'loading_pic' (framed picture ~1.5 x 1.1: a boring grey-blue "loading screen": progress bar ~60% + the
                    word LOADING... ; front = +Z, origin = bottom-centre edge, to be held up in one fist),
       'trash_can' (chunky grey-green street bin with lid, 1.5 wide x 2.3 tall, origin bottom centre),
       'bandage' (white bandage roll ~0.5), 'spoon' (white plastic spoon ~0.9 long)
```
### cards.py (CARDS agent) — 2D overlays in 1080x1920 px
```python
KINDS = ('counter', 'timer', 'toast', 'blocked', 'banner')
draw(img, ov, g=0.0) -> PIL RGB image     # ov = one overlay dict; pure function of the dict
{'kind':'counter','xy':(cx,cy),'t':t,'chests':40000,'tokens':0}   # chunky game-style tally card: chest icon +
        # "CHESTS OPENED" + big number counting up fast from 0 to chests over the first 0.9 s (comma separated),
        # then second row skull-coin icon + "TOKENS" + big red 0 that stamps in at t=1.1 with a little shake
{'kind':'timer','xy':(cx,cy),'t':t,'label':'FINAL','seconds':120.0}   # glowing gold sky timer "FINAL 02:00",
        # 'seconds' = remaining time shown as MM:SS, pulses on every whole second, turns red-orange under 10 s
{'kind':'toast','xy':(cx,cy),'t':t,'text':'3 Players Left the Party','icon':'leave','n':3}   # red party
        # notification: slides in from the left edge, one "left" row per player stacking up at 'gap' intervals if
        # 'rows': ['Player left the party', ...] is given
{'kind':'blocked','xy':(cx,cy),'t':t,'name':'THE BOYS','text':'blocked your number'}   # red error card: round
        # group-chat avatar dot, bold name, red "BLOCKED" stamp + crossed-out phone glyph; punches in with a
        # shake + buzz jitter for 0.3 s
{'kind':'banner','xy':(cx,cy),'t':t,'title':'PIRATE TOKEN','sub':'1 IN 137,500','mythic':True}   # big gold
        # loot banner with a skull coin icon, shine sweep; used in S01 (advert) and S09 (the pull, "PIRATE TOKEN!")
```
The director wires `frame.py` so overlay dicts whose kind is in `cards.KINDS` are drawn by `cards.draw`, in list
order with the kit overlays.

### Shot functions (animators, phase 2)
```python
def s04(t, g): return {'cam':..., 'items':[...], **look('day', ...), 'overlay':[...]}
```

## Hard rules for every agent
- Only edit files you own. Scratch output only in `/home/user/xolefray/pirate-token/tests/<your-name>/`.
- The kit modules are FROZEN. Import and reuse them (engine items, props.prop, props fx: glow, sparkle, puff, beam,
  burst; props.on_head, props.held_m; avatar hand/head matrices). ADD beside them in your own file.
- 4 CPU cores are shared by several agents: render stills at 540x960 while iterating; no video renders.
- Required loop: render stills, OPEN each PNG with the Read tool and really look at it, critique it like an art
  director, fix, repeat. At least 3 passes. Check one final still at 1080x1920.
- Determinism: everything is a pure function of its inputs. Random layouts use ONE RNG PER OBJECT seeded from
  (seed, index) with every draw unconditional; never seed from `hash()` of a string; no state between frames.
  Cache static item lists; never mutate a cached list you return (return a fresh list or document it).
- Performance: a full frame must stay under ~0.9 s at 1080x1920. Report item counts and render time.
- Final report: what you built, the API (exact signatures), sheet paths, recipes others need (how to stand at each
  landmark, camera hints, attach recipes), and an honest list of weak spots at the bottom, worst first.
- Never call ElevenLabs or any generation service. No network downloads for art or audio.
- Do not run git commands (the director commits). If you are denied permission for something, stop and report
  it; do not work around it.
