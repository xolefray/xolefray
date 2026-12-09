# Short-film playbook (lean + fast)

How to turn a script `.md` into a finished vertical short with the low-poly pipeline, at roughly half the
tokens and wall-clock of the leg film (~2.7M agent tokens, ~3 h) with the same quality bar.

**Standing rules for every film:**
- Voice: ElevenLabs "Adam" (`pNInz6obpgDQGcFmaJgB`, eleven_v4), sped up 1.3x with atempo only, so the pitch stays natural.
- No music. SFX come from ElevenLabs.
- Low-poly, flat-shaded and faceted, in the style of `ref/style_ref_character.png`. Not Roblox.
- Captions: lower third, ALL CAPS, F-words censored.
- Deliver the video plus a usage report (ElevenLabs credits and agent tokens) and a YouTube title idea.

## Where the tokens went on the leg film (and the fix)
| sink | cost | fix |
|---|---|---|
| Asset agents (rig, props, 5 new sets) | ~1.4M | `CATALOG.md` first; re-dress existing sets; fewer, bigger asset agents |
| Animators read ~15 images + every API doc each | ~0.3M | slim read list in `briefs/ANIMATOR_BRIEF.md` (1 image per set) |
| Notes passes (3 acts, same "glow wash" note each) | ~0.25M | lessons baked into pre-flight items 11-15 |
| Director reviewing many sheets + babysitting renders | big context, compaction | one `review.png` per act; `tools/make_film.sh` |

## Pipeline
0. **Scaffold (1 command):** `bash <latest film>/tools/new_film.sh /home/user/xolefray/<name>`.
   - It copies code, tools, briefs, approved sheets and the 80-file SFX library (`audio/sfx_lib`).
   - It archives the previous film's shots, DIRECTION, BRIEF and captions as worked examples in `ref/<prev>/`.
   - It leaves out the ~500 MB of renders and scratch.
1. **Plan in one sitting (director, no agents):**
   - Split the narration into shots S01-S09.
   - Write BRIEF.md and DIRECTION.md, using `ref/<prev>/` as the template.
   - Map every beat to a CATALOG set, prop or SFX. List only the truly new assets.
   - Aim for at most 2 new sets per film; re-dress the rest (new colours or props, a different look preset).
2. **Generate all audio in ONE message, in parallel:**
   - The narration plus only the SFX that `audio/sfx_lib` lacks. Copy reused ones into `audio/sfx_el/`.
   - Poll in batches of up to 20.
   - Download, then adapt `audio/build/build.py` (cue ids per shot), run it, and run `tools/build_captions.py`.
   - This step is mechanical: the director does it directly or hands it to a Sonnet agent.
3. **Assets, only the new ones, all launched in ONE message:**
   - Agents:
     - At most one rig/props agent for new poses, styles and props.
     - One agent per 1-2 new sets.
   - Each gets a tight spec: function names, cams, landmarks, the shots that use it.
   - Each delivers ONE sheet and a short `briefs/API_<FILM>_*.md`.
   - The director opens only that sheet. Approve, or send one notes message.
4. **Animators, pipelined:**
   - Launch an act's animator (Opus) as soon as ITS assets are approved; don't wait for all acts.
   - The prompt is about 20 lines: the act's beats, cues, which API digests and sets to use, plus the brief.
   - The brief already carries the read list, rules, pre-flight 1-15 and the `review.png` hand-off.
5. **Review:**
   - Open only `tests/anim_<act>/review.png`.
   - Send one notes message per act. Name the setup, what's wrong, and a measurable target (px, y-range, cue).
   - Tiny nudges (a camera constant, a px offset): edit the module-level constant yourself rather than resuming the agent. Resuming reloads its whole context.
6. **Render + QA (1 command, run in the background):**
   - Command: `bash tools/make_film.sh <name>_short` (`run_in_background: true`).
   - It renders on all cores, fills gaps, joins and muxes.
   - It encodes `out/<name>_short.mp4` and prints frames, black segments and LUFS.
   - It writes `out/qa_contact.png`. Open that one image.
7. **Deliver:**
   - Commit and push, then SendUserFile.
   - Report usage: `account_get_usage`, this film's credits (narration plus about 17 per new SFX), and agent tokens (sum the `subagent_tokens` from the task notifications).
   - Give a YouTube title idea.

## Speed rules
- Every independent step is launched in one message: audio gens, asset agents, animators.
- Never wait idle: while assets build, write the animator prompts; while animators work, prepare nothing that
  touches their files.
- Renders: `make_film.sh` in the background; never `sleep`-poll in the foreground.
- Frames must stay <= 0.9 s (animators check with `probe.py --time`), so a 50 s film renders in ~6-8 min on 4 cores.

## Quality bar (don't trade these away)
- Each act is reviewed at least once, at the cue frames.
- The named thing is big on its word, faces read, and nothing sits in the caption band.
- Every impact lands ON its SFX cue.
- The last frame loops to the first line.
