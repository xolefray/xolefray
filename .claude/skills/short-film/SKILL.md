---
name: short-film
description: Use when the user uploads or pastes a script (.md) for a new vertical explainer short ("Now this one", "Lets do this one") to be made with the low-poly film pipeline in this repo (Milo films: sneeze, freeze, leg...). Runs the lean, parallel pipeline.
---

# Short film from a script

1. Read `/home/user/xolefray/PLAYBOOK.md` and follow it step by step. It holds the standing rules: Adam voice at 1.3x via atempo, no music, ElevenLabs SFX, low-poly faceted style, ALL CAPS censored captions, and a usage report at the end.
2. Before planning any asset, read `/home/user/xolefray/CATALOG.md`. Reuse and re-dress existing sets, props, cast styles and SFX.
3. Scaffold from the most recent film folder: `bash /home/user/xolefray/<latest>/tools/new_film.sh /home/user/xolefray/<name>`.
4. Keep the director's own context small:
   - Open only one review image per act and `out/qa_contact.png`.
   - Never read agent transcript files.
   - Run renders with `tools/make_film.sh` in the background.
5. Commit and push after each phase, to the session's branch, with the session's attribution lines.
