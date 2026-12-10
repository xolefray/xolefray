# ANIMATOR brief (common to all four animator agents)

You are staging and animating one act of a ~42 s vertical animated comedy short ("When you play way too much GTA 6"). Everything you need already exists and has been approved: renderer, cast, props, sets, overlays, audio
timeline. Your job is the direction of each shot: staging, camera, acting, timing to the sound, comic clarity.
The bar is a polished, appealing animated short that reads instantly on a phone, even muted.

Project root: `/home/user/xolefray/heist` (ALWAYS absolute paths).

## Read, in this order (ONLY these; every extra doc or image you open costs the whole film tokens)
1. `briefs/BRIEF.md` (film, cast, hard rules) and YOUR act's section of `briefs/DIRECTION.md`.
2. Your shots' rows in `audio/SHOTLIST.md` (grep for your shot ids; don't read the whole file).
3. The `briefs/API_*.md` digests of the sets/props/rig features YOUR act uses (the act prompt names them).
   Use module docstrings only to look up a function you are about to call (grep `def name` + read that function).
4. ONE image per set you use: its `tests/<set>/views.png`, plus the cast sheet `tests/cast/*_lineup.png`.
   Don't open other sheets, ref images or the style reference: the sets are approved and already on-style.
5. Technique: copy patterns from the previous film's worked example `ref/<prevfilm>/shots_*.py` (one file,
   skim) and the lookdev scripts in `tests/<set>/`. Never edit shared modules; work around bugs in your file.

You own exactly ONE file: `/home/user/xolefray/heist/shots_<act>.py`. Scratch only in
`/home/user/xolefray/heist/tests/anim_<act>/`. Do not run git.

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
- The caption is added by the pipeline in the LOWER band y 1105-1330. Do not draw captions or any narration text.
- The final freeze is handled by the pipeline from `CUE['freeze']`; just make the frame at that time the one you
  want held.

## Staging and camera rules
1. FRAMING (1080x1920): faces and key action inside y 200-1080 and x 60-950. Nothing important in the caption
   band (y 1105-1330), the top 160, the bottom 330 or the right 130 px. Use `engine.project(cam, xyz)` on
   `avatar.head_center` / `head_top` / feet to MEASURE where faces land and how tall they are; print it per setup.
   Close-up face >= 240 px tall, medium >= 130 px. The strip y 1340-1590 is ground / legs / floor only.
2. THE NAMED THING MUST BE ON SCREEN, BIG, WHEN THE NARRATOR NAMES IT (falling glowing controller + bloodshot eyes, door kick + ski mask + claw hammer, hammer BOING off the glass, BONK + forehead bump, alarm light, one 50% OFF watch, wanted stars HUD (2 then 3), fast-food back lot + red dumpster, tiny bush, helicopter spotlight on his butt, silver hatchback into the car wash, sparkly exit + smug grin, EIGHT cruisers, taser wires, candy bar, empty HP bar, cruiser backseat serene, jail door CLANG, invisible-controller thumb mashing). Start big and close, then widen.
   Kit overlays (`overlay.py`, e.g. speed lines / flash) go in the frame's 'overlay' list with 't' = seconds since their cue.
3. ONE clear subject per setup, a readable silhouette against a simpler background, an obvious place to look.
   If two things matter, stage them side by side or cut between them; never one behind the other.
4. PACE: something changes every 2-3 s: a new setup, a zoom punch (fov down 15-25% over 3-4 frames with a little
   overshoot), a whip, a shake. No setup shorter than 0.6 s. Deadpan beats (S01 b3 "Not food. Just saliva.", S07 b1 "Six months later.", the final freeze) should be dead still.
5. CUES: the visual event lands ON its sound cue (impact frame = cue time, anticipation before, reaction after).
   A payoff must stay readable on screen for >= 0.5 s after it lands.
6. ACTING with rigid blocky bodies: clear poses, snappy changes (3-5 frames) with overshoot and settle, holds in
   between. Use faces (expressions, look, blink, mouth) and head tilts. Secondary life: blinks every 2-4 s,
   breathing bob, crowd members each on their own phase. Characters "say" quoted lines with a mouth flap.
   Squash on landings, anticipation before launches. Milo is stiff and deadpan-manic: his brows carry the jokes.
7. CAMERA: always inside the set with a clear line of sight (a frame that is mostly one flat colour is a bug).
   Gentle drift or push-in on held setups so nothing is ever frozen (except deliberate deadpan holds). Hard cuts
   between setups unless DIRECTION says otherwise.
8. LOOK: `world.look('day', ...)` for sunny town, the set LOOK
   helpers (see each set's API digest) for those sets, so all acts match. Shadow centre = the subject's feet.
9. CONTINUITY: use the set landmarks (the landmark dicts in set_heist and set_carwash — see their API digests); each
   act prompt lists the state at its start and end.
10. PERFORMANCE: keep each setup <= 0.9 s per 1080x1920 frame; include only what the camera can see (the town is ~750 items, the storm wall and chest piles add more).

## Required working loop (this is where quality comes from; numbers first, pictures second)
Put every camera and placement in a MODULE-LEVEL constant (CAM_S04_A, MILO_S04, ...) so the director can nudge a
frame without resuming you. Put what you measure in `fr['_dbg']` (faces as `probe.face_px(cam, style, pose)`,
key props / cards as `(x, y, size_px)`); the renderer ignores that key.
For each shot:
 a. Block the setups with cameras and key poses, then run
    `python3 /home/user/xolefray/heist/tools/probe.py S04`
    It prints, at the cut and at every cue, the item count and each measured face / prop with FLAGS (in the caption
    band, outside the safe area). It renders nothing and costs almost nothing to read: fix the numbers until the
    pre-flight list below passes BEFORE you open any picture.
 b. Animate; render ONE contact sheet per pass with
    `python3 /home/user/xolefray/heist/tools/preview.py S04 --step 0.3 --scale 0.25 --cols 10 --out /home/user/xolefray/heist/tests/anim_<act>/s04_p1.png`
    (it composes overlays and captions exactly as the final film does), OPEN it with the Read tool and critique it
    like a film director: Is the subject big and clear? Is anything hidden, cropped, tiny, or inside the caption
    band? Is every card readable and inside the safe zone? Does each beat read without the narration? Does the
    joke land on the cue? Is there dead time?
 c. Fix and repeat: 2 sheet passes per shot is the norm, 3 the limit. Do not open single stills while blocking
    (use probe). On the LAST pass only, render full-size stills
    (`python3 /home/user/xolefray/heist/tools/still.py <global_time> out.png`) at the 3-5 biggest cues of
    the act, put them side by side in one half-scale image, and open that one image to check details (faces, props
    in hands, helmets on heads, clipping, floating feet, limbs through walls).
 d. One strip of 4-6 CONSECUTIVE frames (1/30 s apart) of each busy moment (fight cloud, chest rain, sparks, beams)
    to make sure nothing reshuffles or pops between frames. Also one strip across any pose change that is not on
    a sound cue (film 8 shipped a one-frame arm snap that only the stability audit found).
 e. `python3 tools/probe.py S04 --time` once at the end for warm render times.
Do not render video. Other animators share the 4 CPU cores. Aim to finish an act in about 60-80 tool calls; probe numbers are cheap, pictures are expensive.

## Pre-flight list (every item was a director fix note on an earlier film; pass it before you report)
 1. Frame 0 of the film and the first frame of every setup: the subject is big and HIGH (faces in y 250-900; the
    lower band carries the caption), the bottom part shows ground/legs, and nothing pokes past x 60-950.
 2. Nothing but legs / ground / plain background in the caption band y 1105-1330: no face, no hand doing the
    action, no sign lettering, no "SWAT" lettering, no card. Chins sit at y <= 1080.
 3. Head block >= 180 px for whoever the line is about; >= 150 px for each member of a group; >= 120 px in a wide.
 4. A group of four does not fit side by side with big faces: stagger them in depth or split the beat into two
    setups. No body, arm or held prop across a face.
 5. The background says where we are: each set reads instantly: the
    gamer bedroom, jewelry store, fast-food back lot, car wash, cruiser barricade lot, cruiser backseat and jail cell are clearly different places.
 6. A beat longer than ~3 s gets a HARD change inside it (cut to a closer setup on a sound cue, zoom punch).
 7. No object or character is cut by the frame edge unless it is meant to be (no half trash can, no arm chunk).
 8. (No cards in this film.) Thrown or flying props travel through open frame, not behind bodies or through the band.
 9. Bolts, glows and flashes sit behind or beside faces, never on them (except tear cubes, which spray sideways from the eyes).
10. THE LAST FRAME OF THE FILM: tight on deadpan Milo (orange jumpsuit) on the jail bunk, thumbs mid-jab on an invisible controller, face >= 300 px; the film hard-cuts there mid-click (no freeze). It must loop into frame 0 (falling glowing controller).
11. GLOW WASH (hit every act of the leg film): a white / emissive / glowing subject on a bright background turns
    into a blob. Default recipe in your look for those setups: the subject's halo ~0.2x, bloom ~0.08, vignette
    ~0.55, ambient x0.72, and darken whatever sits directly behind the subject (x0.6-0.8). Faces/brows on it must
    read as crisp dark marks.
12. FACES TO THE LENS: the face the line is about must face the camera (yaw the head / turn the face decal toward
    the lens). Top of a head, back of a phone, edge-on face = fix. A dragged or lying character still shows his face.
13. DARK LOOKS (night, interiors): add your own key light / emissive on the subject; emissive subjects are exempt
    from the night tint. Keep fog, haze, sun shafts and bloom low so every set reads crisp, not misty.
14. The NAMED subject is >= 200 px when named; wides are for geography only and never carry the named thing.
15. When a set's wall blocks the angle you need, cut to another setup instead of shooting a small subject.

## Hand-off image (the director reviews ONLY this)
Make `tests/anim_<act>/review.png`: full-res stills at the 8-12 most important cue frames of your act, captions on,
scaled to 0.25 and tiled in one row or two (tools/still.py + PIL). Name the shot and time on each tile.

## Final report (at most 25 lines; the director reads the weak spots, not the headline)
Per shot ONE line: the setups with the cue that starts each, and the probe line for the main face. Then the
pre-flight items you could NOT meet and why, then weak spots worst first, then the paths of your final sheet and
`tests/anim_<act>/review.png`. No step-by-step history.
