# BRIEF — "Everyone Can See Your Social Battery"

Read this first. The source bible is `briefs/BIBLE.md` (story, shot ideas, SFX table). This brief overrides it where
they differ. `briefs/DIRECTION.md` (when present) is the shot-by-shot direction.
Project root: `/home/user/xolefray/social-battery` (ALWAYS use absolute paths).

## The film
~54 s vertical comedy short, 1080x1920, 30 fps, narrated by a fast deadpan storyteller. In a bright blocky school,
everyone's SOCIAL BATTERY floats above their head as a badge (battery icon + percent). Hit 0% and you freeze
solid like a plastic statue; people carry you around like furniture. Milo is at 18% when Maya texts him to meet
at the bench outside, and the hallway is packed (eye contact costs 3%, small talk 10%). He goes full stealth:
army-crawls past a chatty teacher (12%), shuffles past the crowd inside a cardboard box (8%), and is three feet
from the exit doors when his best friend Kevin rips the box off and makes twenty kids sing happy birthday (it is
not his birthday): 6%, 3%, flashing red 1%. He sprints out, skids up to Maya's bench, says "Hey Maya, sorry
I'm—" and hits 0% mid-wave. Maya laughs, whispers "Honestly... same", her own hidden badge (1%) hits 0% and
she tips over stiff as a plank beside him. "Zero words spoken. Best hangout ever."

Quality bar: a polished, appealing toy-like animated short that reads instantly on a phone: big faces, rich
saturated colour, readable silhouettes, grounded shadows, clear staging, snappy animation.

## Continuity rules (every agent)
1. THE BADGE: every person always has a battery badge floating just above the head (a 2D overlay that tracks the
   head). Colour by level: GREEN 50-100, YELLOW-ORANGE 15-49, FLASHING RED with a shake 1-14, EMPTY RED OUTLINE
   (slow blink) at 0. Milo's countdown: 18 (S02) -> 15 (S03, eye contact) -> 12 (S05) -> 8 (S06) -> 7 (S08, box
   ripped off) -> 6 -> 3 -> 1 (S10, on the narrator's words) -> 0 (S12, on "Zero percent").
   Others: carried frozen kid 0; his two carriers 88 and 92; hallway crowd 85-99; teacher 96; Kevin 100;
   Maya's badge is NEVER visible in S11-S12 (kept out of frame or covered), revealed at 1 in S13, 0 in S14.
2. FROZEN = 0%: the body locks rigid in whatever pose it had (mid-wave, mid-word), eyes become blank grey
   "power-off" dots, colours go slightly grey/desaturated, it never moves again (it can be carried, tipped, fall
   as one rigid piece). The joke is that frozen people are handled like furniture.
3. CAST: Milo (existing `milo`: caramel messy hair, red/white varsity hoodie). Maya (the crush): shoulder-length
   dark-brown hair with a small pink hairpin, pastel-lavender cardigan over a white collared shirt, dark pleated
   skirt, warm friendly face. Kevin (HUMAN best friend, instigator; not the turtle from older films): spiky
   bright-orange hair, yellow-and-black graphic tee, dark shorts, smug wide grin. Teacher: glasses, brown
   sweater, clipboard, never stops talking. Carried kid: blond, blue shirt. Carriers: green hoodie, purple jacket.
   Crowd: cheerful students in mixed bright clothes.
4. LIGHT: bright, flat, sunny, cheerful. Hallway S01-S10 (bright interior, blue lockers, tiled floor, sunlit
   glass exit doors at the far end). Courtyard S11-S15 (sunny afternoon, green grass, blocky trees, wooden
   bench; S15 slightly warmer late-afternoon). Never dark or muddy. No bokeh, film grain or photorealism.
5. Nobody in this film wears iron boots or anchor ropes (that was the previous film).

## Style (ORIGINAL designs, not a copy of any real game)
- Generic blocky "R6-style" avatars: rectangular legs (1x2x1 each), torso (2x2x1), arms (1x2x1), rounded cylinder
  head, no neck/elbows/knees/fingers. Limbs are rigid blocks that pivot only at shoulders and hips.
- Flat 2D face decals with big readable comic eyes and mouths. Hair = chunky low-poly blocks. Flat clothing colours
  with simple printed details.
- Everything is an original design: no real game maps, UI skins, logos, brand names, default avatars or catalog
  items, no real phone/OS interface, no readable brand text.

## Units & conventions
- Y is up. 1 unit ~ 1 stud. Avatar height 5.2 (feet at y=0 when standing). Angles in degrees. Yaw 0 faces +Z.
- Frame 1080x1920. PHONE SAFE ZONE: keep key content out of the top 160 px, bottom 330 px and right 130 px.
- CAPTION BAND: y 480-700 px (upper-middle) is reserved for captions: no faces, badges or key action there.
  SUBJECT ZONE: badges, faces and key action live in y 715-1540 (badge directly above the head, head below it).
  The strip y 170-470 (above the caption) may hold only ceiling / sky / background.
- One big clear subject per setup. Faces >= 240 px tall in close-ups, >= 130 px in mediums. Something changes
  every 2-3 s (hard cut to a new setup, zoom punch, whip, shake).

## Code layout — each file has ONE owner
| File | Owner | What |
|---|---|---|
| `engine.py` | frozen (nobody edits) | moderngl renderer (EGL, llvmpipe) |
| `avatar.py`, `cast.py` | CAST agent | avatar rig, faces, pose helpers, styles |
| `props.py` | PROPS agent | objects (phone, cardboard box, clipboard, bird, confetti...), 3D fx billboards |
| `set_school.py` | HALL agent | school hallway interior (S01-S10) |
| `set_yard.py` | YARD agent | school courtyard exterior with bench (S11-S15) |
| `overlay.py` | OVERLAY agent | captions, battery badge, drain popups, text-message bubble, 2D fx |
| `audio/*` | AUDIO agent | narration edit, alignment, SFX, music, mix, cuts/cues/words json |
| `timing.py`, `frame.py`, `shots.py`, `world.py`, `render_film.py`, `tools/*`, `captions_data.py`, `briefs/*` | director | glue, do not edit |
| `shots_a.py` ... `shots_e.py` | animator agents (phase 2) | one act each |
| `creatures.py`, `set_town.py`, `set_bedroom.py`, `set_sky.py` | frozen | older films' assets (usable, not edited) |
`ref/film6/` holds the previous film's shots, briefs and look-dev script as WORKING EXAMPLES (read-only).
`ref/sheets/*.jpg` show what already exists (cast, faces, poses, props, overlays). `tests/<agent>/` = your scratch.

## Shared API contracts (fixed names; build against these even while another agent is still writing its side)
Existing APIs are documented in each module's docstring (engine.py, avatar.py, cast.py, props.py, overlay.py)
and stay backward compatible. NEW for this film:

### avatar.py / cast.py (CAST agent)
```python
STYLES new keys: 'maya', 'kevin', 'teacher', 'blondie' (the carried frozen kid), 'carry1' (green hoodie),
                 'carry2' (purple jacket), 'stu1' .. 'stu12' (students, no boots, varied hair/skin/clothes).
                 'milo' stays as is.
new faces:  'off' (blank grey power-off dot eyes; honours 'mouth' 0..1 so a frozen mouth can stay open),
            'squint' (narrowed spy eyes), 'hopeful' (wide sparkly eyes + smile), 'tired_laugh' (crinkled happy
            eyes, soft open smile), 'sing' (eyes closed happy, big open mouth), 'pinpoint' (tiny pupils, shock)
new pose keys: 'desat' 0..1 (greys/desaturates the whole character: the frozen look),
               'flush' 0..1 (face/head goes overheated red)
new helpers (all return pose dicts; signature (pose, ...) like the existing ones):
  plank(pose, pitch=90, roll=0, y=None)   rigid straight body (arms at sides, legs straight) carried/lying at
                                           any angle; with y the lowest point rests at that height
  carry_plank(style_a, pose_a, style_b, pose_b, ...) or simple recipes: two walkers holding a plank person
  crawl(pose, t)            prone army crawl (belly on the floor, alternating arms/legs), face visible from front-low
  crouch(pose, k=1)         low huddle (as low as a rigid R6 body can get), feet stay on the ground
  sit(pose, seat_y)         seated on a bench/ledge at seat height (legs forward), stable for long holds
  hide_face(pose)           both hands clamped over the face
  cup_shout(pose, side)     one hand cupped at the mouth, yelling
  point_at(pose, side, yaw=0, pitch=0)   stiff arm pointing
  clap(pose, t)             clapping loop;   sneak(pose, t)  exaggerated tiptoe;   skid(pose, k) braking lean
  hold_phone(pose, side)    arm raised holding a phone up to look at it (pairs with props 'phone')
  back_to_wall(pose)        flattened against a wall, arms spread, peeking sideways
head_top / head_center / hand_matrix etc. MUST stay correct for every new pose (badges and props use them).
```
### props.py (PROPS agent)
```python
prop names added: 'phone' (chunky smartphone, glowing screen, kw screen='msg'|'off'|'on'),
  'box' (wearable cardboard box, origin = bottom centre of the open bottom; covers an avatar's head and torso so
         only the legs show: about 3.0 wide x 3.9 tall x 2.4 deep; front (+Z) has two small jagged eye holes with a
         dark interior; kw eyes=(dx,dy)|None draws two white eyes peeking through the holes, blink 0..1,
         flaps=0..1, crumple 0..1),  BOX landmarks: box_top(pos, rot) -> world xyz of the top centre
  'clipboard', 'bird' (tiny blocky yellow bird, origin = feet; kw flap=phase|None, perched=True, hop, look),
  'backpack_school'(optional), 'party_horn'(optional)
fx: confetti(pos, t, n=40, seed=1, spread=3.0)   deterministic paper confetti burst (one RNG per piece)
    (existing: glow, sparkle, puff, trail, beam, burst)
```
### set_school.py (HALL agent)
```python
hall_items(doors=0.0) -> [items]     # static part cached; doors 0..1 = exit doors swing open
HALL      # landmarks (world xyz) + HALL['yaw'][name] + numbers (floor y=0, width, ceiling_y, locker depth ...)
          # required: milo_locker, corner_peek, hall_mid, teacher_spot, crawl_a, crawl_b, box_a, box_b,
          #           exit_stand (3 feet from the doors), ambush, crowd_spots (>= 24 points), singers (20-point
          #           semicircle around 'ambush'), carry_a, carry_b (path of the carried kid), door_center
CAMS      # suggested cameras: carry_front, locker_medium, corner_ots, floor_low, box_side, door_low,
          # ambush_medium, crowd_wide
HALL_LOOK # {'sky','light','post','shadows'} for bright flat interior lighting (director wires it as look('hall'))
```
### set_yard.py (YARD agent)
```python
yard_items(doors=0.0) -> [items]     # static part cached; doors 0..1 = school exit doors swing open (S11)
YARD      # landmarks + YARD['yaw'][name]: door_out, run_a, run_b (sprint path), skid_stop, bench_center,
          # bench_seat (Maya's sit point) + seat_y, bench_len, milo_stand (frozen spot beside the bench),
          # bird_from, bird_perch hints
CAMS      # door_burst, sprint_wide, bench_two_shot, maya_close, bench_wide, final_wide
```
### overlay.py (OVERLAY agent)
```python
{'kind':'battery','xy':(cx,cy),'pct':18,'t':t,'scale':1.0,'prev':21,'since':seconds_since_last_change}
        # cx,cy = centre of the badge. Self-explanatory: battery icon with fill level + big "18%".
        # colours/flash/shake/empty-outline follow continuity rule 1. 'since' animates the drop (number ticks
        # down from 'prev', the fill drains, a quick pulse). At 0: empty red outline, slow blink, optional
        # power-off glyph.
battery_badge(cam, style, pose, pct, t, prev=None, since=None, anchor=None, scale=None) -> overlay dict | None
        # anchors above the REAL head top (avatar.head_top + world-up offset, projected with engine.project);
        # size follows distance (clamped); kept inside the safe area and BELOW the caption band (centre y >= 760
        # when the head allows it); returns None when the head is off-screen or the badge cannot be placed
        # honestly. anchor=(x,y,z) overrides the head point (e.g. the top of the cardboard box).
{'kind':'drain','xy':(x,y),'t':t,'text':'-3%'}       # red "-3%" popup that punches in, floats up and fades
{'kind':'sms','xy':(cx,cy),'t':t,'name':'Maya','text':'Meet me at the bench?','icon':'smile'}
        # original chat-notification bubble (not a real OS look), pops in with a little bounce
fx names added: 'notes' (music notes floating up, looping), 'poweroff' (power glyph ring pulse, 0.5 s)
```
### Shot functions (animators, phase 2)
```python
def s04(t, g): return {'cam':..., 'items':[...], **look('hall'|'day', ...), 'overlay':[...]}
```

## Hard rules for every agent
- Only edit files you own. Scratch output only in `/home/user/xolefray/social-battery/tests/<your-name>/`.
- Never leave a shared module in a broken state: other agents import it while you work. Edit in small steps and
  re-run a smoke test after each. Keep every existing function working (backward compatible). Do not rewrite or
  restyle what already exists (Milo and the old cast/props are the client's recurring designs); ADD beside it.
- 4 CPU cores are shared by several agents: render stills at 540x960 while iterating; no video renders.
- Required loop: render stills, OPEN each PNG with the Read tool and really look at it, critique it like an art
  director, fix, repeat. At least 3 passes. Check one final still at 1080x1920.
- Determinism: everything is a pure function of its inputs. Random layouts use ONE RNG PER OBJECT seeded from
  (seed, index) with every draw unconditional; never seed from `hash()` of a string; no state between frames.
- Final report: what you built, the API (exact signatures), sheet paths, recipes others need (how to stand /
  sit / lie at each landmark, camera hints), and an honest list of weak spots at the bottom, worst first.
- Never call ElevenLabs or any generation service. No network downloads for art or audio.
- Do not run git commands (the director commits). If you are denied permission for something, stop and report
  it; do not work around it.
