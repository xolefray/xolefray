#!/usr/bin/env bash
# Scaffold the next film from this one in seconds, without the 500 MB of renders/scratch.
#   bash tools/new_film.sh <newdir>        e.g.  bash tools/new_film.sh /home/user/xolefray/hiccup
# Copies: every module, tools/, ref/, briefs (API digests + ANIMATOR_BRIEF template), approved sheets and lookdev
# scripts, the SFX library, the audio build script. Archives this film's shots/direction/audio build into
# ref/<thisfilm>/ as the worked example. Does NOT copy out/, tests/anim_*, narration audio or work files.
set -euo pipefail
SRC="$(cd "$(dirname "$0")/.." && pwd)"; NEW="${1:?usage: new_film.sh <newdir>}"
PREV="$(basename "$SRC")"
[ -e "$NEW" ] && { echo "$NEW exists"; exit 1; }
mkdir -p "$NEW"/{audio/build,audio/sfx_el,briefs,out,tests,ref/"$PREV"}
cp "$SRC"/*.py "$SRC"/.gitignore "$NEW"/
rm -f "$NEW"/shots_a.py "$NEW"/shots_b.py "$NEW"/shots_c.py "$NEW"/captions_data.py
cp -r "$SRC"/tools "$SRC"/ref "$NEW"/
cp "$SRC"/shots_[abc].py "$SRC"/captions_data.py "$SRC"/briefs/DIRECTION.md "$SRC"/briefs/BRIEF.md "$SRC"/tools/build_captions.py "$NEW/ref/$PREV/"
cp "$SRC"/audio/build/build.py "$NEW/ref/$PREV/audio_build.py"
cp "$SRC"/audio/build/build.py "$NEW"/audio/build/build.py
cp "$SRC"/briefs/API_*.md "$SRC"/briefs/ANIMATOR_BRIEF.md "$NEW"/briefs/
# shared SFX library: everything generated so far (reuse before generating)
mkdir -p "$NEW"/audio/sfx_lib
for d in "$SRC"/audio/sfx_el "$SRC"/audio/sfx_lib "$SRC"/../*/audio/sfx_el; do [ -d "$d" ] && cp -n "$d"/*.mp3 "$NEW"/audio/sfx_lib/ 2>/dev/null || true; done
# approved sheets + lookdev/sheet scripts (no animator scratch)
(cd "$SRC" && find tests -path 'tests/anim_*' -prune -o -type f \( -name '*.py' -o -name 'views*.png' -o -name '*sheet*.png' \
   -o -name 'toon_*.png' -o -name "*_lineup.png" -o -name "*_states.png" -o -name "*_poses.png" -o -name "*_props.png" -o -name "*_fx.png" \) -print) |
  while read -r f; do mkdir -p "$NEW/$(dirname "$f")"; cp "$SRC/$f" "$NEW/$f"; done
rm -rf "$NEW"/__pycache__ "$NEW"/tools/__pycache__
sed -i "s#$SRC#$NEW#g" "$NEW"/briefs/ANIMATOR_BRIEF.md
echo "scaffolded $NEW from $PREV ($(du -sh "$NEW" | cut -f1)). Next: PLAYBOOK.md step 1."
