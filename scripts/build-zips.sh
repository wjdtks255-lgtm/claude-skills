#!/usr/bin/env bash
# Build one zip per skill in ./dist for upload to claude.ai (Plugins -> Add -> Upload).
# Each zip has the skill folder at its root, as claude.ai expects.
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/dist"
cd "$ROOT/skills"
for d in */; do
  n="${d%/}"
  [ -f "$n/SKILL.md" ] || continue
  rm -f "$ROOT/dist/$n.zip"
  zip -qr "$ROOT/dist/$n.zip" "$n" -x '*/__pycache__/*' '*.pyc'
  echo "dist/$n.zip"
done
