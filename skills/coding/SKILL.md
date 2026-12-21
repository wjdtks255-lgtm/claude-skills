---
name: coding
description: "Coding workflow for any language: plan small, make surgical changes, verify by running, keep diffs minimal, git hygiene. Use for writing, fixing, reviewing or refactoring code. 코딩/개발/버그."
---

# Coding

Works with token-saver: route long build/test output through `squeeze.py run`.

## Before writing code
- Restate the goal in one line and the check that proves it is done (a test, a command, a screenshot).
- Read only what the change touches: grep for the symbol, open the range, follow one call chain. No whole-repo tours.
- Unclear requirement that changes the design: ask one question. Otherwise pick the conventional default and say so.
- Match the project's existing style, libraries and layout; never add a dependency for something a few lines can do.

## While writing
- Smallest change that meets the goal. No drive-by refactors, renames, reformatting or "while I'm here" edits.
- Simple first: plain functions and data before classes, frameworks or abstractions. Three similar lines beat a premature helper.
- Handle the errors that can really happen at boundaries (input, I/O, network); don't wrap internal code in defensive noise.
- No secrets in code, logs or commits. Read keys from env or the platform's secret store.
- Comments only for the non-obvious *why*.

## Verify (never claim done without it)
1. Run it: the test, the script, the app. For UI, take a screenshot or run a headless check.
2. Bug fix: reproduce first, then show the same check passing.
3. Run the existing tests that cover the touched area (`squeeze.py run -- <test cmd>`), plus lint/typecheck if the project has them.
4. Report plainly: what changed, what was run, what passed, what was not verified.

## When stuck
- Two failed attempts on the same idea: stop, re-read the error and the code, form a new hypothesis. Don't loop.
- Print the actual values (state, inputs, response) instead of guessing.
- Root cause over symptom; no silencing errors, skipping tests or loosening types to get green.

## Git
- One logical change per commit, message says why. Never commit generated files, `.env`, credentials or large binaries.
- Don't push, force-push, rewrite history or delete branches unless asked.

## Review checklist (own diff or someone else's)
Correctness on edge cases (empty, null, huge, unicode, concurrency) → security (injection, authz, secrets) → error paths → tests cover the change → simplest possible version.
