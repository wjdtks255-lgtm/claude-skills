---
name: skill-curator
description: "Keeps my skills lean and learning: records corrections and repeated work, runs the weekly review (prune, merge, add), opens a PR for approval. Use when asked to review/improve skills or 스킬 정리."
---

# Skill curator

The skills live in the public repo `wjdtks255-lgtm/claude-skills` (`skills/<name>/SKILL.md`, `claude/CLAUDE.md` for always-on rules). Cloud sessions install them from `main` at start.

## Core set (never remove; improve only)
`token-saver`, `trading-research` (stocks, crypto, trading, signal scoring), `coding`, `game-dev`, `web-deploy`, `jarvis`, `skill-curator`.
**Cap: 8 skills total.** A new skill must replace or merge before the cap is crossed.

## Learning during normal work (light, no extra tokens)
When the user corrects a preference ("더 짧게", "표로", "한국어로", "그렇게 하지 마") or asks for the same kind of work a second time, and it would apply to future sessions:
- If the repo is attached in this session: at the end of the task, say in one line what rule you would add and where; add it only if the user agrees.
- Otherwise: just mention it in one line; the weekly review will pick it up.

## Weekly review (run by the scheduled task, or when asked)
1. Attach the repo with push access (`add_repo` owner `wjdtks255-lgtm`, repo `claude-skills`, access `push`) and clone it.
2. Gather evidence from the last 7 days, cheaply:
   - `list_sessions` (mine: true, limit 50) → sessions updated in the last 7 days, skipping this one.
   - For each (max 15): `list_events` with kinds `["user"]`, limit 100 → the user's requests and corrections. Then kinds `["assistant"]` only if you need to know which skills were loaded (look for Skill tool calls).
   - Never copy message text into the repo; summarise patterns in your own words.
3. Decide, with a reason for each:
   - **Add/extend**: a task type requested ≥ 2 times with steps that would be the same next time → a rule in an existing skill, or a new skill if it fits none (respect the cap).
   - **Fix**: a correction the user gave ≥ 1 time that a skill or `claude/CLAUDE.md` contradicts or misses.
   - **Prune/merge**: a non-core skill unused for 30 days, or two skills with overlapping triggers.
   - **Nothing** is a valid result. Don't churn.
4. Edit on a branch `curator/YYYY-MM-DD`. Rules for every change:
   - `description` ≤ 200 chars, quoted, with Korean trigger words; validate with `python3 -c "import yaml"` on the frontmatter.
   - Keep each SKILL.md under ~120 lines; long material goes in `references/`.
   - No personal data, names, emails, account ids, API keys, prices the user paid, or conversation quotes: the repo is public.
   - Run the skill's scripts once if you changed them.
5. Open a **draft PR** to `main` (REST `gh api`, GraphQL is blocked) with a Korean body: what changed, why (pattern + count), what was pruned. The user merging the PR is the approval. If there is nothing to change, open nothing.
6. Report in ≤ 6 Korean lines: sessions reviewed, changes proposed (PR link) or "변경 없음", and any plugin/connector the user could turn off because it was never used.
