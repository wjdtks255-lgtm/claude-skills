#!/usr/bin/env bash
# Install every skill in ./skills into ~/.claude/skills and make token-saver
# apply in every session. Safe to run again; never fails the caller.
SRC="$(cd "$(dirname "$0")" && pwd)/skills"
DEST="$HOME/.claude/skills"
mkdir -p "$DEST" || exit 0
for d in "$SRC"/*/; do
  [ -f "$d/SKILL.md" ] || continue
  name="$(basename "$d")"
  rm -rf "${DEST:?}/$name" && cp -r "$d" "$DEST/$name" && echo "installed $name" \
    || echo "failed $name"
done
chmod +x "$DEST"/*/scripts/*.py 2>/dev/null
M="$HOME/.claude/CLAUDE.md"
L="Always load the token-saver skill first and follow its rules in every task."
grep -qxF "$L" "$M" 2>/dev/null || echo "$L" >> "$M"
exit 0
