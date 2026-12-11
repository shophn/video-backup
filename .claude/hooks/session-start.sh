#!/bin/bash
# SessionStart (cloud sessions only): put the film-production skills into ~/.claude/skills so every session has
# them without anyone running a command. Copies this repo's own skills (skills/*) and fetches the pinned
# third-party ones. Engines and models are not installed here: each skill's own install.sh does that the first
# time the skill is used (heavy: VieNeu ~3 GB, FLUX.2 klein ~9 GB).
set -euo pipefail
[ "${CLAUDE_CODE_REMOTE:-}" = "true" ] || exit 0
cd "${CLAUDE_PROJECT_DIR:-.}"

DEST="$HOME/.claude/skills"
CACHE="$HOME/.cache/film-skills"
BAK="$HOME/.claude/skills-backup"   # outside skills/, so a backup is never loaded as a second copy of a skill
mkdir -p "$DEST" "$CACHE"
STAMP=.session-start.sha256
failed=()

# Replace $DEST/$1 with the folder $2, marking it with hash $3. A folder there that this hook did not install
# (no stamp) is moved to ~/.claude/skills-backup/<name>-<time>, never deleted.
place() {
  local name=$1 src=$2 want=$3 d="$DEST/$1"
  [ -f "$d/$STAMP" ] && [ "$(cat "$d/$STAMP")" = "$want" ] && return 0
  if [ -d "$d" ] && [ ! -f "$d/$STAMP" ]; then mkdir -p "$BAK" && mv "$d" "$BAK/$name-$(date +%Y%m%d%H%M%S)"; fi
  rm -rf "$d.new" && cp -r "$src" "$d.new" && rm -rf "$d" && mv "$d.new" "$d" && echo "$want" > "$d/$STAMP"
  echo "installed skill $name"
}

# Shallow fetch of one pinned commit into $CACHE/$3 (reused when already there).
fetch() {
  local url=$1 sha=$2 dir="$CACHE/$3"
  [ -d "$dir/.git" ] && [ "$(git -C "$dir" rev-parse HEAD 2>/dev/null)" = "$sha" ] && return 0
  rm -rf "$dir" && git init -q "$dir" && git -C "$dir" fetch -q --depth 1 "$url" "$sha" && git -C "$dir" checkout -q FETCH_HEAD
}

# 1. This repository's own skills, hashed by content.
for src in skills/*/; do
  [ -f "$src/SKILL.md" ] || continue
  n=$(basename "$src")
  want=$(cd "$src" && find . -type f ! -name '*.pyc' ! -path '*/__pycache__/*' -print0 | sort -z | xargs -0 sha256sum | sha256sum | cut -d' ' -f1)
  place "$n" "$src" "$want" || failed+=("$n")
done

# 2. srt-whiteboard-animation (MIT), tag v1.0.0. Kept as a git checkout, unmodified, so it can be updated or
#    rolled back with git. Its .venv is made by its own scripts/prepare_env.py when first used.
WB_SHA=696a7243c0e6ffb6827676e539c2ca5ebae2bf6b
d="$DEST/srt-whiteboard-animation"
if [ "$(git -C "$d" rev-parse HEAD 2>/dev/null)" != "$WB_SHA" ]; then
  if fetch https://github.com/geeklee/srt-whiteboard-animation.git "$WB_SHA" srt-whiteboard-animation; then
    if [ -d "$d" ]; then mkdir -p "$BAK" && mv "$d" "$BAK/srt-whiteboard-animation-$(date +%Y%m%d%H%M%S)"; fi
    cp -r "$CACHE/srt-whiteboard-animation" "$d" && echo "installed skill srt-whiteboard-animation"
  else failed+=(srt-whiteboard-animation); fi
fi

# 3. Remotion skills (Remotion License: free for teams of up to 3 people), pinned commit, curated set.
#    Left out on purpose: remotion-upgrade (moves to Remotion 5 licence terms), remotion-license (checkout),
#    remotion-elements (installs third-party code), remotion-maps (needs map API keys), remotion-saas.
RM_SHA=95b307d6c8b2de01548b5c8f8a1e396c18c83bbd
RM_SET="remotion-best-practices remotion-captions remotion-create remotion-docs remotion-interactivity remotion-markup remotion-multimedia remotion-render remotion-studio"
need=0
for n in $RM_SET; do [ "$(cat "$DEST/$n/$STAMP" 2>/dev/null)" = "$RM_SHA" ] || need=1; done
if [ $need = 1 ]; then
  if fetch https://github.com/remotion-dev/skills.git "$RM_SHA" remotion-skills; then
    for n in $RM_SET; do place "$n" "$CACHE/remotion-skills/skills/$n" "$RM_SHA" || failed+=("$n"); done
  else failed+=(remotion-skills); fi
fi

# 4. 3D character skills (MIT), pinned commits, audited 2026-12-11 (report: reports/2026-12-11-blender-skills-audit.md).
#    3d-animator (studioigor): facial animation, lip sync, acting, IK, QA. Never run its fetch_library.py with
#    --accept-noncommercial (LAFAN1 and Bandai motion data are non-commercial).
#    blender (MartinRapcan): headless bpy patterns, Blender 5.x API gotchas, calibrated lighting presets.
AN_SHA=16919e10713107df981f8a45c5ac850de41ebab4
if [ "$(cat "$DEST/3d-animator/$STAMP" 2>/dev/null)" != "$AN_SHA" ]; then
  if fetch https://github.com/studioigor/3d-animator-skill.git "$AN_SHA" 3d-animator-skill; then
    place 3d-animator "$CACHE/3d-animator-skill" "$AN_SHA" || failed+=(3d-animator)
  else failed+=(3d-animator); fi
fi
BL_SHA=ae55304ca63c67cc6bce5c8ad447f8af8dc0e455
if [ "$(cat "$DEST/blender/$STAMP" 2>/dev/null)" != "$BL_SHA" ]; then
  if fetch https://github.com/MartinRapcan/blender-claude-skill.git "$BL_SHA" blender-claude-skill; then
    cp "$CACHE/blender-claude-skill/LICENSE" "$CACHE/blender-claude-skill/blender/LICENSE" 2>/dev/null || true
    place blender "$CACHE/blender-claude-skill/blender" "$BL_SHA" || failed+=(blender)
  else failed+=(blender); fi
fi

# 5. On-demand skills, audited 2026-12-11 (reports/2026-12-11-film-skills-audit-2.md). Kept in ~/.claude/skill-library,
#    not ~/.claude/skills, so their descriptions are not loaded into every session: film-studio's CATALOG.md says which
#    one to read for which job. Each is a sparse fetch of the audited commit; the repository's licence goes with it.
LIBR="$HOME/.claude/skill-library"
shelve() {   # name source-folder sha licence-file
  local name=$1 src=$2 want=$3 lic=$4 d="$LIBR/$1"
  [ -f "$d/$STAMP" ] && [ "$(cat "$d/$STAMP")" = "$want" ] && return 0
  mkdir -p "$LIBR" && rm -rf "$d.new" && cp -r "$src" "$d.new" && rm -f "$d.new/EVAL.md" \
    && { [ -f "$d.new/LICENSE" ] || cp "$lic" "$d.new/LICENSE"; } && rm -rf "$d" && mv "$d.new" "$d" && echo "$want" > "$d/$STAMP" \
    || { rm -rf "$d.new"; return 1; }
  echo "shelved skill $name"
}
fetch_sparse() {   # url sha dir paths...
  local url=$1 sha=$2 dir="$CACHE/$3"; shift 3
  [ -d "$dir/.git" ] && [ "$(git -C "$dir" rev-parse HEAD 2>/dev/null)" = "$sha" ] && return 0
  rm -rf "$dir" && git init -q "$dir" && git -C "$dir" sparse-checkout set --no-cone /LICENSE "$@" \
    && git -C "$dir" fetch -q --depth 1 --filter=blob:none "$url" "$sha" && git -C "$dir" checkout -q FETCH_HEAD
}
while read -r name url sha dir path; do
  [ "$(cat "$LIBR/$name/$STAMP" 2>/dev/null)" = "$sha" ] && continue
  if fetch_sparse "$url" "$sha" "$dir" "/$path/"; then shelve "$name" "$CACHE/$dir/$path" "$sha" "$CACHE/$dir/LICENSE" || failed+=("$name")
  else failed+=("$name"); fi
done <<'LIST'
director-agent https://github.com/62656456/ai-film-skills.git 5fda5740853969c3dcb690b5b386dd1acc4c5f02 ai-film-skills skills/director-agent
earshot https://github.com/Leonxlnx/earshot.git 7a7f7c5c70d4a763a1eca4b3666af7c77e313f97 earshot skills/earshot
retention-oracle https://github.com/qiyascc/ai-skills.git 828c3760da3185e5d21b177af1df1dc9bf7b8a03 qiyascc-ai-skills skills/retention-oracle
social-short-production https://github.com/calesthio/generative-media-skills.git 8c85352d5d75d4dcbe58480bd138e37b9742bab1 gms-social-short skills/production/content-formats/social-short-production
cinematic-shot-direction https://github.com/calesthio/generative-media-skills.git 8c85352d5d75d4dcbe58480bd138e37b9742bab1 gms-shot-direction skills/production/creative-direction/cinematic-shot-direction
LIST

if [ ${#failed[@]} -gt 0 ]; then
  echo "film skills: could not install ${failed[*]} (network?); the next session start tries again" >&2
  exit 1
fi
