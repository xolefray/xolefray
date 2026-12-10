
# Blocky story shorts: lean production rules

Requested by the repo owner: fewest tokens and fastest turnaround, with no drop in quality.

1. Start a new film by copying `fog_horn/`, not an empty kit. It already has the caption builder, the caption
   fix in `frame.py`, 10 cast styles, harbor and bridge sets, horror poses, and an audio build that loads
   ElevenLabs sound effects.
2. Use these defaults without asking: voice Adam (`pNInz6obpgDQGcFmaJgB`, eleven_v4) pitched up 1.3x; a cut of
   about 85-95 s made of whole sentences from the script; ElevenLabs sound effects; a music score per rule 5;
   the same agent models as Fog Horn. Ask only when the script leaves a real choice open.
3. Sound effects: reuse `sfx_library/` first (see `sfx_library/index.json`). Generate only what it lacks, one
   take each, in one batch; wait about a minute, then poll once. Save new takes back into the library.
4. Audio build: copy `fog_horn/audio/build/build.py` and edit only the film-specific parts (beats, cues,
   placement list). Do not have an agent rewrite it.
5. Music: first try a spare take already paid for (`red_signal/audio/score/take1,2,4.mp3`) or the kit's
   royalty-free tracks. If new music is needed, give the owner the credit cost and wait for an OK, then make
   ONE ElevenLabs Music take (`generations_count: 1`), never the default 4. Fit it to the film with
   `red_signal/tools/add_score.py` (a hidden edit with `--jump`, per-section level rides, holds for silent
   beats) instead of generating more takes. Regenerate only a section that cannot be fitted.
6. Agents: point briefs at files, never paste file contents into them. One animator per 4 shots or so. Each
   agent returns a report of about 5 lines, not logs.
7. Look-dev and QA: prefer scripts that print numbers. When a picture is needed, look at one contact sheet
   (many frames tiled in one image), not single frames. Do not cut any check that guards quality.
8. Read large files in parts. Send long command output to a log file and search it.
9. End with one report: what was checked, credits used and credits left.
