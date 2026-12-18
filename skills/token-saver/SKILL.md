---
name: token-saver
description: "Token-saving rules for ALL tasks: keep big tool output out of context (squeeze.py, ranged reads, grep first), short replies, stable cache, cheap models. Always apply; also 토큰 절약/짧게."
---

# Token Saver

Every token in context is paid for again on every later turn. Cut what goes IN (tool output) first, then what comes OUT (replies), and keep the cache warm.

## 1. Input: keep tool output out of context  (biggest saving)

- **Search before reading.** `grep -rn` / Glob to find the spot, then read only that range (Read with offset+limit, `sed -n 'A,Bp'`). Never read a whole file over ~300 lines to find one thing.
- **Big file of unknown shape:** `python3 <skill-dir>/scripts/squeeze.py peek FILE` → outline with line numbers, then `--lines A-B` or `--grep RE`.
- **Commands that can print a lot** (tests, builds, installs, logs, `git log`, `find`, `ls -R`, curl, data dumps): run through
  `python3 <skill-dir>/scripts/squeeze.py run [--grep RE] -- <command>`
  Small output is printed whole; big output is saved to a log and only exit code + error lines + head/tail come back. Query the log with `squeeze.py show LOG --grep RE`.
- **Code mode for data:** to answer a question about a big JSON/CSV/log/API response, write a short script that computes the answer and prints only the result. Never print the raw data to "look at it".
- **Cap by default:** add `| head -50`, `--oneline`, `-q`, `--stat`, `wc -l` first, `jq` with a filter.
- **No re-reads:** don't re-read a file you already read this session unless it changed; don't re-run a command to see output you already have.
- **Web pages:** ask the fetcher for the specific fact, not the page.
- **Batch:** independent tool calls go in one turn.
- **Subagents for sweeps:** a broad search across many files goes to a subagent (cheap model if available) that returns only the conclusion.

## 2. Output: short replies  (Caveman-style, but readable)

- Answer first. No preamble ("Great question", "I'll now…"), no restating the request, no closing recap of what was just shown.
- Lists and tables over paragraphs. One example, not three.
- Code: show only the changed lines/function, never re-print a whole file you edited. Don't echo file contents back.
- Don't narrate each tool call. One line of status at most.
- Explain more only when asked, or when a risk/trade-off would otherwise be missed.
- Keep the user's language; brevity never drops facts, numbers, file paths, or warnings.

## 3. Cache: keep the prefix stable and warm  (cache-tax idea)

The cached prefix (system prompt, tools, CLAUDE.md, earlier turns) is cheap to re-read and expensive to rewrite. It expires after 5 min (API key) or 1 h (subscription / `promptCacheTtl: "1h"`).
- Don't edit CLAUDE.md, settings, MCP servers or switch model mid-session unless needed; each change invalidates the cache from that point.
- If the user returns after a long break to a large session (≳50k tokens), say once: the next message re-writes the whole cache; suggest `/compact` or a fresh session with a handoff summary instead.
- Unrelated new task → suggest `/clear` (or a new chat) instead of carrying old context.
- Before a planned long break in a big session, offer to write a handoff summary (goal, decisions, files touched, next step) so the next session starts small.

## 4. Routing: cheapest model that can do it  (OmniRoute idea, safely)

- Searches, file sweeps, simple edits, summaries → subagent on a small model (e.g. `model: "haiku"`) when the tool allows it.
- Keep the main model for design, debugging hard bugs, final review.
- Never route a Claude subscription through third-party proxies or free-tier relays: it can break the terms of service and send code to unknown parties.

## 5. Long sessions: compact before it hurts

- When the context is large or the task changes phase, write a ≤15-line state block (goal · done · decisions · open issues · next step · key file:line refs) and suggest `/compact` with it.
