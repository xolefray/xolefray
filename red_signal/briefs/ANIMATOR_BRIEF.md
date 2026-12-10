# ANIMATOR brief — "The Red Signal" (Blender, headless)

You stage and animate a few shots of a ~111 s vertical (1080x1920) Roblox-style HORROR short, rendered with Blender
EEVEE as a Python module. Renderer, rig, faces, cast, sets, FX, looks and the audio timeline already exist and are
approved. Your job: staging, camera, acting, timing to the sound, dread and clarity. It must read instantly on a
phone, even muted. Project root: `/home/user/xolefray/red_signal` (ALWAYS absolute paths; run from there).

## Read, in this order (point-reads; do not dump whole large files)
1. `briefs/DIRECTION.md` — your shots beat by beat (what must be on screen) + the named cues and looks.
2. `briefs/BIBLE.md` — story, cast looks, the breath tell, horror effects (skim; DIRECTION wins on conflicts).
3. `briefs/API_NOTES.md` — how to write a shot, names of every cast member / set / face / fx / look, render budget.
4. `audio/SHOTLIST.md` — your shots' cuts, beats and cue times (only your section + the header).
5. `shots/demo.py` (if present) — a working shot. Copy its structure.
6. Docstrings of `blk/*.py` as needed. Do NOT edit `blk/`, `timing.py`, `overlay.py`, `tools/` or `audio/`.
   If something in blk/ blocks you, work around it in your own file and report it.

You own exactly the files `shots/SNN.py` for your shots. Scratch only in `tests/anim_<you>/`. Do not run git.

## Shot module contract
```python
# shots/S04.py
NAME = 'S04'
from timing import CUT, CUE           # CUT['S04'] = (start, end) global s; CUE['s04_b2'] = global s
T0 = CUT['S04'][0]
FRAMES = round((CUT['S04'][1] - T0) * 30)     # exactly this; frame f renders local t = f/30
LOOK = 'dusk_red'                              # per API_NOTES
def build(): ...                               # create everything once (all setups of the shot)
def pose(t): g = T0 + t; ...                   # set EVERY transform/face/visibility/camera for time g
```
- `pose` is PURE: frames render in any order, each on its own. No state carried between calls, no unseeded
  randomness (numpy RNG seeded from constants), everything a function of g. Same g -> identical frame.
- All sync from `CUE[...]`/`CUT[...]`. Never type a time as a number. Beats -> setups:
  `if g < CUE['s04_b2']: _b1(g) else: _b2(g)` (hide what a setup does not use; switch camera per setup).
- A shot that changes look mid-shot (S05 b1 cab -> flashback, S06 b1 flashback -> station) switches lights /
  world in pose() per API_NOTES.
- Captions (ALL CAPS, yellow active word) are added later in the band y 480-700. Never draw narration text.
- The final freeze is done by the pipeline at `CUE['freeze']`: make that frame the one to hold (S15 only).

## Staging and camera rules
1. FRAMING: faces and key action inside y 715-1540, x 60-950. Nothing important in the caption band y 480-700,
   the top 160, the bottom 330 or the right 130 px. MEASURE with the projection helper in API_NOTES and print it.
   Close-up face >= 240 px tall, medium >= 130 px, wide >= 90 px.
2. THE NAMED THING IS ON SCREEN, BIG, WHEN THE NARRATOR NAMES IT (red signal, armored train, Graves's scar,
   Claire, the latch, Maya, the shovel, the mimics, Sam's dad's orange vest, the ear smoke, ribs, sparks, pale
   hands, the lock light, the bulkhead, the shotgun, the black eyes, DOOR OVERRIDE switch).
3. ONE clear subject per setup, readable silhouette against a simpler background.
4. PACE: something changes every 1.5-3 s (new setup, zoom punch: focal length up 15-25% over 3-4 frames with a
   little overshoot, whip, shake). No setup shorter than 0.6 s. Dread beats (the motionless silhouette, the ear
   smoke, "Graves had none", the final grin) are dead still or a very slow push: stillness is the scare.
5. CUES: the visual event lands ON its sound cue (impact frame = cue time; anticipation before, reaction after);
   it stays readable >= 0.5 s.
6. ACTING with rigid R6 bodies: clear poses, snappy changes (3-5 frames) with overshoot and settle, holds between.
   Faces carry emotion (swap decals per DIRECTION). Blinks every 2-4 s, breathing bob.
   THE BREATH TELL: every living character puffs white breath every ~1.4 s (own phase each); mimics (silhouette,
   pines people, Sam's dad, Graves in S14 b4 onward and S15) NEVER do. Mimics move WRONG: stiff, slow, head tilt,
   no blinks. Snow always drifts UPWARD outdoors.
7. CAMERA: inside the set with clear line of sight (a mostly flat-colour frame is a bug). Gentle drift or push-in
   on held setups. Hard cuts between setups.
8. PERFORMANCE: the render budget in API_NOTES is per frame for the WHOLE film (~3340 frames on 4 shared CPU
   cores). Build only what the camera sees; hide what a setup does not use; no volumetrics.

## Working loop (numbers first, one picture per pass)
Put cameras and placements in MODULE-LEVEL constants so the director can nudge a frame without you.
 a. Block setups; print measured face boxes / key props at each cut and cue (projection helper) and fix numbers
    until framing rules pass BEFORE rendering anything.
 b. One contact sheet per pass: render sampled frames at reduced size (API_NOTES: `--step`, `--pct 25`,
    `--samples 1`, a scratch `--out` under tests/anim_<you>/) and tile them with `tools/sheet.py`; open that ONE
    image and critique it like a director (subject big and clear? caption band clear? beat readable muted? lands
    on the cue? dead time?). 3 passes per shot is the norm, 4 the limit.
 c. Last pass: full-size composed stills at the 3-5 biggest cues of your shots, tiled in one image:
    `python3 tools/assemble.py --stills <g1> <g2> ... --out tests/anim_<you>/stills.png` (needs those frames
    rendered into out/frames/<SNN>/ at 100%: render just those frames with `--pct 100 --samples 2`, then DELETE
    them again so the final render redoes them). Check faces, props in hands, clipping, floating feet.
 d. One strip of 4-6 consecutive frames at each busy moment (snow, sparks, ribs, breath) to make sure nothing
    pops between frames.
 e. Report the warm s/frame of each shot at final settings (render 3 frames, `--samples 2 --pct 100`, into scratch).
Do not render the full shot or any video. Other animators share the 4 CPU cores: never run more than one render
process at a time yourself. Aim for about 80-100 tool calls.

## Final report (about 5 lines + one line per shot)
Per shot ONE line: setups with the cue that starts each, main face px, warm s/frame. Then the rules you could
NOT meet and why, weak spots worst first, the path of your final stills image. No history, no logs.
