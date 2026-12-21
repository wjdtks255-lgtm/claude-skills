#!/usr/bin/env bash
# Install every skill in ./skills into ~/.claude/skills and put the rules in
# claude/CLAUDE.md into ~/.claude/CLAUDE.md (inside a managed block that is
# replaced on every run). Safe to run again; never fails the caller.
ROOT="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/.claude/skills"
mkdir -p "$DEST" || exit 0
for d in "$ROOT"/skills/*/; do
  [ -f "$d/SKILL.md" ] || continue
  name="$(basename "$d")"
  rm -rf "${DEST:?}/$name" && cp -r "$d" "$DEST/$name" && echo "installed $name" \
    || echo "failed $name"
done
chmod +x "$DEST"/*/scripts/* 2>/dev/null

M="$HOME/.claude/CLAUDE.md"
B="<!-- claude-skills:begin (managed by install.sh, edit claude/CLAUDE.md in the repo) -->"
E="<!-- claude-skills:end -->"
if [ -f "$ROOT/claude/CLAUDE.md" ]; then
  touch "$M"
  T="$(mktemp)" || exit 0
  # drop the old managed block and the old one-line rule, keep everything else
  awk -v b="$B" -v e="$E" '
    $0==b {skip=1; next} $0==e {skip=0; next}
    skip {next}
    $0=="Always load the token-saver skill first and follow its rules in every task." {next}
    {print}' "$M" > "$T"
  { cat "$T"; echo "$B"; cat "$ROOT/claude/CLAUDE.md"; echo "$E"; } > "$M"
  rm -f "$T"
  echo "updated $M"
fi
exit 0
