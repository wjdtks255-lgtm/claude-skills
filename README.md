# claude-skills

My Claude skills, kept in one place so every surface gets the same version.

| Skill | What it does |
|---|---|
| [`token-saver`](skills/token-saver/SKILL.md) | Rules that keep tool output out of context, keep replies short and keep the prompt cache stable. `scripts/squeeze.py` digests long command output and big files. |
| [`trading-research`](skills/trading-research/SKILL.md) | Stocks (KR/US), crypto and trading research, adapted from [TradingAgents](https://github.com/TauricResearch/TradingAgents) (Apache-2.0, see [NOTICE](skills/trading-research/NOTICE)). `scripts/prices.py` downloads daily bars (Naver, Upbit, Yahoo); `scripts/quant.py` computes indicators and risk numbers. Research only, never places trades. |
| [`coding`](skills/coding/SKILL.md) | Coding workflow: small plans, surgical changes, verify by running, git hygiene, review checklist. |
| [`game-dev`](skills/game-dev/SKILL.md) | Playable web games. `templates/game-template.html` is a working single-file game skeleton (fixed-timestep loop, touch + keys, scenes, juice, audio, save); `scripts/playtest.js` plays it headless, fails on errors and saves screenshots. |
| [`web-deploy`](skills/web-deploy/SKILL.md) | Deploy to Vercel or Cloudflare Pages (git-connected or CLI), keep secrets out of the bundle, then `scripts/smoke.js` checks the live site on desktop and phone. |
| [`jarvis`](skills/jarvis/SKILL.md) | Operations assistant: daily check of bots, workflows and sites (`scripts/ops_check.py`, targets in `config.json`), fixes proposed as pull requests, a journal issue for memory, weekly review. Never trades or moves money; every change needs a merge. |
| [`skill-curator`](skills/skill-curator/SKILL.md) | Keeps the set lean and learning: notes corrections and repeated work, and runs a weekly review that proposes changes as a pull request. Cap of 8 skills. |

`claude/CLAUDE.md` holds the always-on rules; `install.sh` writes them into `~/.claude/CLAUDE.md` inside a managed block (your own lines there are kept).

## Install

**Claude Code cloud sessions** install these automatically: the environment's setup script clones this repository and runs `install.sh`.

**Claude Code on your own computer** (macOS, Linux, or Git Bash on Windows):

```bash
git clone https://github.com/wjdtks255-lgtm/claude-skills ~/claude-skills && bash ~/claude-skills/install.sh
```

Update later with `git -C ~/claude-skills pull && bash ~/claude-skills/install.sh`.

**claude.ai (web and app):** download the zips from the [latest release](https://github.com/wjdtks255-lgtm/claude-skills/releases/tag/latest) and upload each one under Plugins → Add → Upload plugin (older layout: Customize → Skills → Upload a skill). Code execution must be on in Settings → Capabilities. Re-upload after a change.

## Change a skill

1. Edit files under `skills/<name>/`. Keep the `description` in `SKILL.md` at 200 characters or fewer and in quotes, or claude.ai rejects the upload.
2. Push to `main`. New cloud sessions pick it up, and GitHub Actions rebuilds the zips in the `latest` release.

`install.sh` copies every folder in `skills/` that has a `SKILL.md` into `~/.claude/skills` and refreshes the managed block in `~/.claude/CLAUDE.md` from `claude/CLAUDE.md`. Running it again is safe.

A weekly review (the `skill-curator` skill, run by a scheduled task) opens a draft pull request when it finds something to add, fix or prune. Merging it is the approval.

## claude.ai personal preferences

claude.ai chats don't read `CLAUDE.md`. Paste the lines of `claude/CLAUDE.md` into Settings → Profile → personal preferences to get the same rules there.

Never put API keys or other secrets in this repository: it is public.
