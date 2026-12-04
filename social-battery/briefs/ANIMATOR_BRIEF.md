# ANIMATOR brief (common to all four animator agents)

You are staging and animating one act of a ~55 s vertical animated comedy short ("Everyone Can See Your Social
Battery"). Everything you need already exists and has been approved: renderer, cast, props, sets, overlays, audio
timeline. Your job is the direction of each shot: staging, camera, acting, timing to the sound, comic clarity.
The bar is a polished, appealing animated short that reads instantly on a phone, even muted.

Project root: `/home/user/xolefray/social-battery` (ALWAYS absolute paths).

## Read, in this order
1. `briefs/BRIEF.md` — film, continuity rules (badge levels!), safe zones, hard rules.
2. `briefs/DIRECTION.md` — your shots, beat by beat (this is what you must put on screen) + the named cues.
3. `briefs/API_NOTES.md` — the director's digest: recipes and gotchas for every module, performance budget.
4. `audio/SHOTLIST.md` — every cut, beat cue and sound cue with times.
5. `tests/director/lookdev.py` — a WORKING example with the real cast in the real sets and real badges. Copy it.
6. The docstrings of world.py, avatar.py, cast.py, props.py, set_school.py, set_yard.py, overlay.py, engine.py.
   Do NOT edit any of those files. If one has a bug that blocks you, work around it in your own file and report it.
7. Look at the approved sheets (Read tool) so you know what things look like: `tests/cast/lineup.png`,
   `tests/cast/faces.png`, `tests/cast/poses.png`, `tests/cast/frozen.png`, `tests/props/in_use.png`,
   `tests/hall/hall_views.png`, `tests/yard/yard_views.png`, `tests/overlay/badge_levels.png`,
   `tests/overlay/cards.png`, and `tests/director/lookdev.png`.
8. `ref/film6/shots_a.py` (previous film) is a worked example of the shot-function style: beats -> setups, cue
   sync, zoom punches, overlays. Skim it for technique only.

You own exactly ONE file: `/home/user/xolefray/social-battery/shots_<act>.py`. Scratch only in
`/home/user/xolefray/social-battery/tests/anim_<act>/`. Do not run git.

## Shot function contract
```python
# shots_a.py
from timing import CUT, CUE            # CUT['S04'] = (start, end) global seconds; CUE['s04_b1'] = global seconds
from world import look

def s04(t, g):                         # t = seconds since the shot started, g = global seconds
    ...
    return {'cam': cam, 'items': items, **look('hall', center=feet, radius=24), 'overlay': [...]}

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
1. FRAMING (1080x1920): badges, faces and key action inside y 715-1540 and x 60-950. Nothing important in the
   caption band (y 480-700), the top 160, the bottom 330 or the right 130 px. Use `engine.project(cam, xyz)` on
   `avatar.head_center` / `head_top` / feet to MEASURE where faces land and how tall they are; print it per setup.
   Close-up face >= 240 px tall, medium >= 130 px. Heads usually sit with the hair top at y >= 860 so the badge
   (about 110 px tall at scale 1) fits between the caption band and the hair. The strip y 170-470 is background.
2. THE BADGE IS A CHARACTER: every visible person has one, built with `overlay.battery_badge(cam, style, pose,
   pct, t, prev=..., since=...)` from the SAME pose dict you pass to `avatar_items` in that frame. Milo's badge
   must be readable (>= 0.8 scale) in every setup he is in; drops land exactly on their cue (`since = g - CUE`).
   Never fake a badge position with fixed pixels. In crowds, small green badges are fine (they are texture).
3. ONE clear subject per setup, a readable silhouette against a simpler background, an obvious place to look.
   If two things matter, stage them side by side or cut between them; never one behind the other.
4. PACE: something changes every 2-3 s: a new setup, a zoom punch (fov down 15-25% over 3-4 frames with a little
   overshoot), a whip, a shake. No setup shorter than 0.6 s. Deadpan beats (S09 b2, S15) should be dead still.
5. CUES: the visual event lands ON its sound cue (impact frame = cue time, anticipation before, reaction after).
   A payoff must stay readable on screen for >= 0.5 s after it lands.
6. ACTING with rigid blocky bodies: clear poses, snappy changes (3-5 frames) with overshoot and settle, holds in
   between. Use faces (expressions, look, blink, mouth) and head tilts. Secondary life: blinks every 2-4 s,
   breathing bob, crowd members each on their own phase. Characters "say" quoted lines with a mouth flap.
   Squash on landings, anticipation before launches. FROZEN (0%) characters are the opposite: absolutely rigid,
   `desat` 1, face 'off', no blinks, no breathing — they only move as one solid piece when pushed or carried.
7. CAMERA: always inside the set with a clear line of sight (a frame that is mostly one flat colour is a bug).
   Gentle drift or push-in on held setups so nothing is ever frozen (except deliberate deadpan holds). Hard cuts
   between setups unless DIRECTION says otherwise.
8. LOOK: `world.look('hall', center=feet, radius=..)` for the hallway (S01-S10), `look('yard', ...)` for the
   courtyard (S11-S14), `look('yard_late', ...)` for S15, so all acts match. Shadow centre = the subject's feet.
9. CONTINUITY: use the set landmarks (`set_school.HALL`, `set_yard.YARD`) and the costume/badge state the story
   requires; each act prompt lists the state at its start and end.
10. PERFORMANCE: keep each setup <= 0.9 s per 1080x1920 frame; include only what the camera can see (crowds are
   expensive: ~100-150 items per avatar).

## Required working loop (this is where quality comes from)
For each shot:
 a. Block the setups with cameras and key poses; render ONE still per setup at half scale; OPEN it; fix framing.
 b. Animate; render a contact sheet with
    `python3 /home/user/xolefray/social-battery/tools/preview.py S04 --step 0.2 --scale 0.25 --cols 10 --out /home/user/xolefray/social-battery/tests/anim_<act>/s04_p1.png`
    (it composes overlays and captions exactly as the final film does), OPEN it with the Read tool and critique it
    like a film director: Is the subject big and clear? Is anything hidden, cropped, tiny, or inside the caption
    band? Is every badge attached to its head and readable? Does each beat read without the narration? Does the
    joke land on the cue? Is there dead time?
 c. Fix and repeat. At least 3 full passes per shot. On the last pass also render full-size stills
    (`python3 /home/user/xolefray/social-battery/tools/still.py <global_time> out.png`) at each major cue and check
    details (faces, props in hands, badges, clipping, floating feet, z-fighting, limbs through walls/lockers).
 d. Look at 3-4 CONSECUTIVE frames (1/30 s apart) of any busy moment (crowd, confetti, dust) to make sure nothing
    reshuffles or pops between frames.
 e. Print for each setup: item count, warm render time, measured face height and head position in px.
Do not render video. Other animators share the 4 CPU cores.

## Final report
Per shot: the setups (with which cue starts each), what happens on each sound cue, measured face sizes, sheet
paths. Then an honest list of weak spots, ordered worst first, and anything you could not do as directed and why.
