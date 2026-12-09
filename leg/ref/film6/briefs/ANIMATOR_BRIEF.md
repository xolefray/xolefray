# ANIMATOR brief (common to all five animator agents)

You are staging and animating one act of a ~1:57 vertical animated comedy short. Everything you need already
exists and has been approved: renderer, cast, Kevin, props, sets, overlays, audio timeline. Your job is the
direction of each shot: staging, camera, acting, timing to the sound, and comic clarity. The bar is a polished,
appealing animated short that reads instantly on a phone.

## Read, in this order
1. `/home/claude/film2/briefs/BRIEF.md` — film, continuity rules, safe zones, hard rules.
2. `/home/claude/film2/briefs/DIRECTION.md` — your shots, beat by beat (this is what you must put on screen).
3. `/home/claude/film2/briefs/API_NOTES.md` — recipes and gotchas for every module, performance budget.
4. `/home/claude/film2/audio/SHOTLIST.md` — every cut, beat cue and sound cue with times.
5. `/home/claude/film2/tests/director/lookdev.py` — a working example with the real cast in the real sets.
6. The docstrings of world.py, avatar.py, cast.py, creatures.py, props.py, set_town.py, set_bedroom.py,
   set_sky.py, overlay.py, engine.py. Do NOT edit any of those files. If one of them has a bug that blocks you,
   work around it in your own file and report it.
7. Look at the approved sheets so you know what things look like: `tests/cast/lineup.png`, `tests/cast/faces.png`,
   `tests/cast/poses.png`, `tests/creatures/kevin_states.png`, `tests/props/catalog.png`,
   `tests/town/town_views.png`, `tests/sky/island.png`, `tests/sky/mansion.png`, `tests/overlay/fx.png`.

You own exactly ONE file: `/home/claude/film2/shots_<act>.py`. Scratch only in `/home/claude/film2/tests/anim_<act>/`.

## Shot function contract
```python
# shots_a.py
from timing import CUT, CUE            # CUT['S04'] = (start, end) global seconds; CUE['s04_b2'] = global seconds
from world import look, blend, W

def s04(t, g):                         # t = seconds since the shot started, g = global seconds
    ...
    return {'cam': cam, 'items': items, **look('day', center=feet, radius=30), 'overlay': [...]}

SHOTS = {'S01': s01, 'S02': s02, ...}  # one entry per shot you own
```
- Frames are rendered independently from these PURE functions: no state between frames, no randomness that is
  not seeded from constants, everything a function of g (or t).
- All sync comes from `CUE[...]` / `CUT[...]` (e.g. `tb = g - CUE['s04_b2']`). Never type a time as a number.
- Structure each shot as beats -> setups: `if g < CUE['s04_b2']: return _s04_b1(g) ...`. Small helper
  functions per setup keep it readable.
- The caption is added by the pipeline in the band y 480-700. Do not draw captions.
- The final freeze (S18) is handled by the pipeline from `CUE['s18_freeze']`; just make the frame at that time
  the one you want held.

## Staging and camera rules
1. FRAMING (1080x1920): faces and key action inside y 740-1540 and x 60-950. Nothing important in the caption
   band (y 480-700), the top 160, the bottom 330 or the right 130 px. Use `engine.project(cam, xyz)` on
   `avatar.head_center` / `head_top` / feet to MEASURE where faces land and how tall they are; print it per setup.
   Close-up face >= 240 px tall, medium >= 130 px. The strip y 170-470 is for sky, background and the two hidden
   Easter eggs only.
2. ONE clear subject per setup, a readable silhouette against a simpler background, and an obvious place to look.
   If two things matter, stage them side by side or cut between them; never one behind the other.
3. PACE: something changes every 2-3 s: a new setup, a zoom punch (fov down 15-25% over 3-4 frames with a
   little overshoot), a whip, a shake. No setup shorter than 0.6 s. Deadpan beats (S07 "Did nothing.") are the
   exception and should be dead still.
4. CUES: the visual event lands ON its sound cue (impact frame = cue time, anticipation before it, reaction
   after it). A payoff must stay readable on screen for >= 0.5 s after it lands.
5. ACTING with rigid blocky bodies: clear poses, snappy changes (3-5 frames) with overshoot and settle, holds in
   between. Use faces (26 expressions, look, blink, mouth) and head tilts. Add secondary life: blinks every
   2-4 s, breathing bob, floaters drift and slowly rotate. Characters "say" quoted lines with face 'talk' and a
   mouth flap. Squash on landings, anticipation before launches.
6. CAMERA: always inside the world with a clear line of sight (a frame that is mostly one flat colour is a bug).
   Gentle drift or push-in on held setups so nothing is ever frozen (except deliberate deadpan holds).
   Hard cuts between setups unless DIRECTION says tilt/whip.
7. LOOK: use `world.look(...)` for every frame so all acts match; set the shadow centre to the subject. Anyone
   floating needs clear air under the feet and a ground shadow or blob shadow below, so "floating" reads.
8. CONTINUITY: use the standard placements in `world.W` and the same costume/boots/backpack state as the story
   requires (Vince has gold boots until S14 b3; Milo wears the backpack with Kevin from S09 on; `backpack:
   False` when he lies on his back).
9. PERFORMANCE: keep each setup <= 0.9 s per 1080x1920 frame; include only what the camera can see.

## Required working loop (this is where quality comes from)
For each shot:
 a. Block the setups with cameras and key poses; render ONE still per setup at half scale; OPEN it; fix framing.
 b. Animate; render a contact sheet with
    `python3 /home/claude/film2/tools/preview.py S04 --step 0.2 --scale 0.25 --cols 10 --out /home/claude/film2/tests/anim_<act>/s04_p1.png`
    (it composes overlays and captions exactly as the final film does), OPEN it with the Read tool and critique it
    like a film director: Is the subject big and clear? Is anything hidden, cropped, tiny, or inside the caption
    band? Does each beat read without the narration? Does the joke land on the cue? Is there dead time?
 c. Fix and repeat. At least 3 full passes per shot. On the last pass also render full-size stills
    (`python3 /home/claude/film2/tools/still.py <global_time> out.png`) at each major cue and check details
    (faces, props in hands, overlays, clipping, floating feet, z-fighting).
 d. Print for each setup: item count, warm render time, measured face height and head position in px.
Do not render video. Other animators share the 2 CPU cores.

## Final report
Per shot: the setups (with which cue starts each), what happens on each sound cue, measured face sizes, sheet
paths. Then an honest list of weak spots, ordered worst first, and anything you could not do as directed and why.
