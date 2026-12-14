# ANIMATOR brief (common to all four animator agents)

You are staging and animating one act of a ~59 s vertical animated comedy short ("In This Town, Every Chest Has a
1-in-137,500 Pirate Token"). Everything you need already exists and has been approved: renderer, cast, props, sets, overlays, audio
timeline. Your job is the direction of each shot: staging, camera, acting, timing to the sound, comic clarity.
The bar is a polished, appealing animated short that reads instantly on a phone, even muted.

Project root: `/home/user/xolefray/pirate-token` (ALWAYS absolute paths).

## Read, in this order
1. `briefs/BRIEF.md` — film, continuity rules, cast, safe zones, hard rules.
2. `briefs/DIRECTION.md` — your shots, beat by beat (this is what you must put on screen) + the named cues.
3. `briefs/API_NOTES.md` — the director's digest: recipes and gotchas for every module, performance budget.
4. `audio/SHOTLIST.md` — every cut, beat cue and sound cue with times.
5. `tests/director/lookdev.py` — a WORKING example with the real cast, the new sets and props. Copy from it.
6. The docstrings of world.py, avatar.py, cast.py, creatures.py, props.py, props_pt.py, props_misc.py, cards.py,
   set_town.py, set_storm.py, set_shop.py, overlay.py, engine.py.
   Do NOT edit any of those files. If one has a bug that blocks you, work around it in your own file and report it.
7. Look at the approved sheets (Read tool) so you know what things look like: `ref/sheets/cast_lineup.jpg`,
   `ref/sheets/school_cast_lineup.jpg`, `ref/sheets/cast_faces.jpg`, `ref/sheets/cast_poses.jpg`,
   `ref/sheets/kevin_states.jpg`, `ref/sheets/town_views.jpg`, `ref/sheets/overlay_fx.jpg`, and the phase-1 sheets
   listed in API_NOTES.md (storm, shop, loot, misc props, cards) plus `tests/director/lookdev.png`.
8. `ref/film7/shots_a.py` and `ref/film6/shots_a.py` (previous films) are worked examples of the shot-function
   style: beats -> setups, cue sync, zoom punches, overlays. Skim one for technique only (its sets and cues are
   from another film).

You own exactly ONE file: `/home/user/xolefray/pirate-token/shots_<act>.py`. Scratch only in
`/home/user/xolefray/pirate-token/tests/anim_<act>/`. Do not run git.

## Shot function contract
```python
# shots_a.py
from timing import CUT, CUE            # CUT['S04'] = (start, end) global seconds; CUE['s04_b1'] = global seconds
from world import look

def s04(t, g):                         # t = seconds since the shot started, g = global seconds
    ...
    return {'cam': cam, 'items': items, **look('day', center=feet, radius=24), 'overlay': [...]}

SHOTS = {'S01': s01, 'S02': s02, ...}  # one entry per shot you own
```
- Frames are rendered independently from these PURE functions: no state between frames, no randomness that is
  not seeded from constants (one numpy RNG per object seeded from (seed, index), every draw unconditional; never
  `hash()`), everything a function of g (or t). The same g must always give the identical frame.
- All sync comes from `CUE[...]` / `CUT[...]` (e.g. `tb = g - CUE['s04_stealth']`). Never type a time as a number.
- Structure each shot as beats -> setups: `if g < CUE['s03_b2']: return _s03_b1(g) ...`. Small helper functions
  per setup keep it readable.
- The caption is added by the pipeline in the band y 480-700. Do not draw captions or any narration text.
- The final freeze is handled by the pipeline from `CUE['freeze']`; just make the frame at that time the one you
  want held.

## Staging and camera rules
1. FRAMING (1080x1920): faces and key action inside y 715-1540 and x 60-950. Nothing important in the caption
   band (y 480-700), the top 160, the bottom 330 or the right 130 px. Use `engine.project(cam, xyz)` on
   `avatar.head_center` / `head_top` / feet to MEASURE where faces land and how tall they are; print it per setup.
   Close-up face >= 240 px tall, medium >= 130 px. The strip y 170-470 is background (sky, storm wall, shop sign,
   the sky timer card).
2. THE NAMED THING MUST BE ON SCREEN, BIG, WHEN THE NARRATOR NAMES IT (token, storm, helmets, tower, corkboard,
   loading screen, chest mountain, Kevin, rusty chest, bandana, blocked card). Start big and close, then widen.
   Cards from `cards.py` and the kit `overlay.py` go in the frame's 'overlay' list with 't' = seconds since their cue.
3. ONE clear subject per setup, a readable silhouette against a simpler background, an obvious place to look.
   If two things matter, stage them side by side or cut between them; never one behind the other.
4. PACE: something changes every 2-3 s: a new setup, a zoom punch (fov down 15-25% over 3-4 frames with a little
   overshoot), a whip, a shake. No setup shorter than 0.6 s. Deadpan beats (S06 b3, the 0.2 s silence at the end of S08) should be dead still.
5. CUES: the visual event lands ON its sound cue (impact frame = cue time, anticipation before, reaction after).
   A payoff must stay readable on screen for >= 0.5 s after it lands.
6. ACTING with rigid blocky bodies: clear poses, snappy changes (3-5 frames) with overshoot and settle, holds in
   between. Use faces (expressions, look, blink, mouth) and head tilts. Secondary life: blinks every 2-4 s,
   breathing bob, crowd members each on their own phase. Characters "say" quoted lines with a mouth flap.
   Squash on landings, anticipation before launches. Kevin the turtle is the opposite of everyone: slow, blank,
   unbothered; his stare is the joke.
7. CAMERA: always inside the set with a clear line of sight (a frame that is mostly one flat colour is a bug).
   Gentle drift or push-in on held setups so nothing is ever frozen (except deliberate deadpan holds). Hard cuts
   between setups unless DIRECTION says otherwise.
8. LOOK: `world.look('day', center=feet, radius=..)` for sunny town shots (S01 b2, S02-S05), `look('storm', ...)`
   for cameras inside the purple storm (S01 b1/b3/b4), `look('gold', ...)` for S06, `look('twilight', ...)` for
   S07-S09, `look('shop', ...)` for S10, so all acts match. Shadow centre = the subject's feet.
9. CONTINUITY: use the set landmarks (`set_town.TOWN`, `set_storm.STORM` / `TOWER`, `set_shop.SHOP`) and the cast
   constants in `world.py` (GUY, GUY_SQUAD, SQUAD, RICH); each act prompt lists the state at its start and end.
10. PERFORMANCE: keep each setup <= 0.9 s per 1080x1920 frame; include only what the camera can see (the town is ~750 items, the storm wall and chest piles add more).

## Required working loop (this is where quality comes from; numbers first, pictures second)
Put every camera and placement in a MODULE-LEVEL constant (CAM_S04_A, MILO_S04, ...) so the director can nudge a
frame without resuming you. Put what you measure in `fr['_dbg']` (faces as `probe.face_px(cam, style, pose)`,
key props / cards as `(x, y, size_px)`); the renderer ignores that key.
For each shot:
 a. Block the setups with cameras and key poses, then run
    `python3 /home/user/xolefray/pirate-token/tools/probe.py S04`
    It prints, at the cut and at every cue, the item count and each measured face / prop with FLAGS (in the caption
    band, outside the safe area). It renders nothing and costs almost nothing to read: fix the numbers until the
    pre-flight list below passes BEFORE you open any picture.
 b. Animate; render ONE contact sheet per pass with
    `python3 /home/user/xolefray/pirate-token/tools/preview.py S04 --step 0.3 --scale 0.25 --cols 10 --out /home/user/xolefray/pirate-token/tests/anim_<act>/s04_p1.png`
    (it composes overlays and captions exactly as the final film does), OPEN it with the Read tool and critique it
    like a film director: Is the subject big and clear? Is anything hidden, cropped, tiny, or inside the caption
    band? Is every card readable and inside the safe zone? Does each beat read without the narration? Does the
    joke land on the cue? Is there dead time?
 c. Fix and repeat: 3 sheet passes per shot is the norm, 4 the limit. Do not open single stills while blocking
    (use probe). On the LAST pass only, render full-size stills
    (`python3 /home/user/xolefray/pirate-token/tools/still.py <global_time> out.png`) at the 3-5 biggest cues of
    the act, put them side by side in one half-scale image, and open that one image to check details (faces, props
    in hands, helmets on heads, clipping, floating feet, limbs through walls).
 d. One strip of 4-6 CONSECUTIVE frames (1/30 s apart) of each busy moment (fight cloud, chest rain, sparks, beams)
    to make sure nothing reshuffles or pops between frames. Also one strip across any pose change that is not on
    a sound cue (film 8 shipped a one-frame arm snap that only the stability audit found).
 e. `python3 tools/probe.py S04 --time` once at the end for warm render times.
Do not render video. Other animators share the 4 CPU cores. Aim to finish an act in about 100 tool calls.

## Pre-flight list (every item was a director fix note on an earlier film; pass it before you report)
 1. Frame 0 of the film and the first frame of every setup: the subject is big, low enough that the bottom third is
    not empty road or floor (feet around y 1500-1560 for a standing figure), and nothing pokes past x 60-950.
 2. Nothing but plain background in the caption band y 480-700: no face, no hair bun or hat top, no sign lettering,
    no price tag, no card. A character's hair top sits at y >= 730.
 3. Head block >= 180 px for whoever the line is about; >= 150 px for each member of a group; >= 120 px in a wide.
 4. A group of four does not fit side by side with big faces (four helmets fill the 9:16 width at ~118 px faces):
    stagger them in depth or split the beat into two setups. No body, arm, pickaxe or held prop across a face.
 5. The background says where we are: a sunny beat shows blue sky and houses, a golden-hour beat shows the gold
    sky; the storm wall fills the background only in storm beats.
 6. A beat longer than ~3 s gets a HARD change inside it (cut to a closer setup on a sound cue, zoom punch).
 7. No object or character is cut by the frame edge unless it is meant to be (no half trash can, no arm chunk).
 8. Cards sit low (centre y ~1390-1470, bottom <= 1600) and hide only legs, floor or chests, never the thing the
    line is about. Thrown or flying props travel through open frame, not behind bodies or through the band.
 9. Rays, glows and flashes sit behind or beside faces, never on them.
10. THE LAST FRAME OF THE FILM is the picture he posts under: main face >= 400 px, sidekick fully visible, card low.

## Final report (at most 25 lines; the director reads the weak spots, not the headline)
Per shot ONE line: the setups with the cue that starts each, and the probe line for the main face. Then the
pre-flight items you could NOT meet and why, then weak spots worst first, then the paths of your final sheet and
stills image. No step-by-step history.
