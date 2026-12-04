# ANIMATOR brief (common to all animator agents)

You are staging and animating one act of a ~1:50 vertical animated comedy short ("In This Town, Our Sun Is Your
Phone Battery"). Everything you need already exists and has been approved: renderer, cast, creatures, props, sets,
the battery sun and battery-driven lighting, 2D phone-UI overlays, the audio timeline. Your job is the direction of
each shot: staging, camera, acting, timing to the sound, comic clarity. The bar is a polished, appealing animated
short that reads instantly on a phone, even muted.

Project root: `/home/user/xolefray/phone-battery` (ALWAYS absolute paths).

## Read, in this order
1. `briefs/BRIEF.md` — film, continuity rules (battery level per shot!), safe zones, hard rules.
2. `briefs/DIRECTION.md` — your shots, beat by beat (this is what you must put on screen) + the named cues.
3. `briefs/API_NOTES.md` — the director's digest: recipes and gotchas for every module, performance budget.
4. `audio/SHOTLIST.md` — every cut, beat cue and sound cue with times.
5. `tests/director/lookdev.py` — a WORKING example with the real cast in the real sets, the battery sun and the
   overlays. Copy from it. Its output is in `tests/director/`.
6. The docstrings of set_phone.py, world.py, avatar.py, cast.py, props.py, props2.py, critters.py, set_town.py,
   set_extra.py, set_park.py, overlay.py, engine.py. Do NOT edit any of those files. If one has a bug that blocks
   you, work around it in your own file and report it.
7. Look at the approved sheets (Read tool) listed in API_NOTES.md so you know what things look like.
8. `ref/film7/shots_a.py` .. `shots_e.py` (the previous film) are worked examples of the shot-function style:
   beats -> setups, cue sync, zoom punches, overlays, crowds. Skim for technique only.

You own exactly ONE file: `/home/user/xolefray/phone-battery/shots_<act>.py`. Scratch only in
`/home/user/xolefray/phone-battery/tests/anim_<act>/`. Do not run git. No generation / network services.

## Shot function contract
```python
# shots_a.py
from timing import CUT, CUE            # CUT['S04'] = (start, end) global seconds; CUE['s04_b1'] = global seconds
import set_phone as SP

def s04(t, g):                         # t = seconds since the shot started, g = global seconds
    ...
    return {'cam': cam, 'items': items, **SP.phone_look(20, g, mode='alert', center=feet), 'overlay': [...]}

SHOTS = {'S01': s01, 'S02': s02, ...}  # one entry per shot you own
```
- Frames are rendered independently from these PURE functions: no state between frames, no randomness that is
  not seeded from constants (one numpy RNG per object seeded from (seed, index), every draw unconditional; never
  `hash()`), everything a function of g (or t). The same g must always give the identical frame.
- All sync comes from `CUE[...]` / `CUT[...]` (e.g. `tb = g - CUE['s04_red']`). Never type a time as a number.
- Structure each shot as beats -> setups: `if g < CUE['s03_b2']: return _s03_b1(g) ...`. Small helper functions
  per setup keep it readable.
- The caption (the narrator's words) is added by the pipeline in the band y 480-700. Do not draw captions or any
  narration text. On-screen UI text (alert card, pills) comes only from the overlay kinds.
- The final freeze is handled by the pipeline from `CUE['freeze']`; just make the frame at that time the one you
  want held.

## Staging and camera rules
1. FRAMING (1080x1920): faces and key action inside y 715-1540 and x 60-950. Nothing important in the caption
   band (y 480-700), the top 160, the bottom 330 or the right 130 px. Use `engine.project(cam, xyz)` on
   `avatar.head_center` / `head_top` / feet to MEASURE where faces land and how tall they are; print it per setup.
   Close-up face >= 240 px tall, medium >= 130 px.
2. THE BATTERY SUN IS A CHARACTER: it is in every exterior setup (unless the direction says otherwise), normally
   in the sky strip y 170-470 above the caption band, >= 380 px wide, over plain sky (not behind a roof or a
   tree), with the level BRIEF.md continuity rule 1 gives for your shot. Place it with
   `SP.battery_sun(cam, pct, g, dir=SP.aim_dir(cam, 540, 320), ...)` and light the world with
   `SP.phone_look(...)` at the same level. Drops land exactly on their cue (`prev=`, `since = g - CUE[...]`).
   If a setup is a tight close-up with no sky strip, either tilt the camera up a little so sky shows there, or
   leave the battery out for that setup; never let it sit behind the caption.
3. ONE clear subject per setup, a readable silhouette against a simpler background, an obvious place to look.
   If two things matter, stage them side by side or cut between them; never one behind the other.
4. PACE: something changes every 2-3 s: a new setup, a zoom punch (fov down 15-25% over 3-4 frames with a little
   overshoot), a whip, a shake. No setup shorter than 0.6 s. Deadpan beats should be dead still.
5. CUES: the visual event lands ON its sound cue (impact frame = cue time, anticipation before, reaction after).
   A payoff must stay readable on screen for >= 0.5 s after it lands.
6. ACTING with rigid blocky bodies: clear poses, snappy changes (3-5 frames) with overshoot and settle, holds in
   between. Use faces (expressions, look, blink, mouth) and head tilts. Secondary life: blinks every 2-4 s,
   breathing bob, crowd members each on their own phase. Milo is the narrator: when he is on screen talking to
   the viewer (S02, S13-S19) his mouth flaps with the narration and he looks INTO THE LENS. Squash on landings,
   anticipation before launches. Frozen things (the dog, the uncle, the slow-motion man) are the opposite:
   absolutely rigid.
7. CAMERA: always inside the set with a clear line of sight (a frame that is mostly one flat colour is a bug).
   The 9:16 frame is narrow: width is about 0.43 x distance at fov 42 (0.52 x at fov 50). Gentle drift or
   push-in on held setups so nothing is ever frozen (except deliberate deadpan holds). Hard cuts between setups
   unless DIRECTION says otherwise.
8. DARK FRAMES ('off' look, lights out): never empty. Always the `eyes` overlay (white cartoon eyes where the
   characters' heads are: project the head centres), the faint battery outline and anything self-lit.
9. CONTINUITY: use the set landmarks and the costume/battery state the story requires; each act prompt lists
   the state at its start and end.
10. PERFORMANCE: keep each setup <= 0.9 s per 1080x1920 frame; include only what the camera can see (each avatar
   is 14-28 items; crowds add up).

## Required working loop (this is where quality comes from)
For each shot:
 a. Block the setups with cameras and key poses; render ONE still per setup at half scale; OPEN it; fix framing.
 b. Animate; render a contact sheet with
    `python3 /home/user/xolefray/phone-battery/tools/preview.py S04 --step 0.2 --scale 0.25 --cols 10 --out /home/user/xolefray/phone-battery/tests/anim_<act>/s04_p1.png`
    (it composes overlays and captions exactly as the final film does), OPEN it with the Read tool and critique it
    like a film director: Is the subject big and clear? Is anything hidden, cropped, tiny, or inside the caption
    band? Is the battery sun readable and at the right level? Does each beat read without the narration? Does the
    joke land on the cue? Is there dead time?
 c. Fix and repeat. At least 3 full passes per shot. On the last pass also render full-size stills
    (`python3 /home/user/xolefray/phone-battery/tools/still.py <global_time> out.png`) at each major cue and check
    details (faces, props in hands, clipping, floating feet, z-fighting, limbs through walls).
 d. Look at 3-4 CONSECUTIVE frames (1/30 s apart) of any busy moment (crowd, confetti, birds, splashes) to make
    sure nothing reshuffles or pops between frames.
 e. Print for each setup: item count, warm render time, measured face height and head position in px, and the
    battery sun's pixel box.
Do not render video. Other animators share the 4 CPU cores.

## Final report
Per shot: the setups (with which cue starts each), what happens on each sound cue, measured face sizes, sheet
paths. Then an honest list of weak spots, ordered worst first, and anything you could not do as directed and why.
