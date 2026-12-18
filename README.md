# claude-skills

My Claude skills, kept in one place so every surface gets the same version.

| Skill | What it does |
|---|---|
| [`token-saver`](skills/token-saver/SKILL.md) | Rules that keep tool output out of context, keep replies short and keep the prompt cache stable. `scripts/squeeze.py` digests long command output and big files. |
| [`trading-research`](skills/trading-research/SKILL.md) | Sourced research on stocks (KR/US), crypto and macro, adapted from [TradingAgents](https://github.com/TauricResearch/TradingAgents) (Apache-2.0, see [NOTICE](skills/trading-research/NOTICE)). `scripts/prices.py` downloads daily bars (Naver, Upbit, Yahoo); `scripts/quant.py` computes indicators and risk numbers from them. Research only, never places trades. |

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

`install.sh` copies every folder in `skills/` that has a `SKILL.md` into `~/.claude/skills` and adds one line to `~/.claude/CLAUDE.md` so token-saver applies in every session. Running it again is safe.

Never put API keys or other secrets in this repository: it is public.
