---
name: game-dev
description: "Make playable games: HTML5 canvas or Phaser web games, plus Unity/Godot help. Game loop, input, collision, juice, balance, playtest with screenshots. 게임 제작/게임 만들기."
---

# Game development

Default target: **one self-contained HTML file** (canvas + plain JS) that runs by opening it, on desktop and phone. Use Phaser 3 (CDN) only when the game needs physics, tilemaps or many scenes. For Unity (C#) or Godot (GDScript) follow the same design rules and the `coding` skill.

Build original games. A game "like X" borrows mechanics or genre only, never another game's name, characters, art, music or levels.

## Workflow
1. **One-paragraph design**: core loop (what the player does every few seconds), goal, fail state, controls (keyboard + touch), session length. Ask at most one question if the idea is vague; otherwise decide.
2. **Start from the template**: copy `templates/game-template.html`. It already has a fixed-timestep loop, DPR-aware resize, keyboard + touch/mouse input, scenes (title → play → game over), particles, screen shake, WebAudio beeps, pause on blur, and best score in localStorage.
3. **Make the core loop fun first** with rectangles and circles. Art, menus and extra content come after it plays well.
4. **Playtest every build**: `node scripts/playtest.js game.html --keys "Space,ArrowLeft" --seconds 4`. It fails on any console error, presses keys, and saves screenshots to look at. Fix errors before adding features.
5. Deliver: the HTML file (publish as an artifact if the user wants a link), controls, and what to tweak (the `TUNE` object at the top).

## Design rules that make games feel good
- **Juice**: hit-stop (40–80 ms), screen shake, particles, squash/stretch, sound on every action, number pop-ups. Cheap and they matter most.
- **Controls**: respond on the same frame; coyote time (~100 ms) and jump buffering (~100 ms) for platformers; variable jump height.
- **Difficulty**: ramp slowly from easy, by time or score; show the score; quick restart (one key/tap, < 1 s).
- **Readability**: player, hazards and pickups have distinct colours/shapes; high contrast; HUD in corners.
- **Tuning**: all magic numbers in one `TUNE` object.
- **Mobile**: big touch zones, `touch-action: none`, no hover-only controls, works in portrait unless the game needs landscape.

## Tech rules
- Fixed timestep update (1/60 s) with render interpolation-free draw; clamp frame dt (tab switches).
- Collision: AABB or circle tests; spatial grid only if > ~300 objects. Object pools for bullets/particles.
- Deterministic RNG (seeded) when replays or daily levels matter.
- Assets: draw procedurally or use emoji/SVG data URIs so the file stays self-contained; no hotlinked copyrighted assets.
- Save: `localStorage` with a versioned key; wrap in try/catch (private mode).
- Performance: avoid allocations per frame, batch draw calls, `ctx.setTransform` for camera.

## Genres quick notes
- **Platformer**: gravity ~2000 px/s², jump v ~ −700 px/s, tile collision resolve X then Y.
- **Shooter / bullet-hell**: pools, hitbox smaller than sprite, i-frames after hit.
- **Puzzle / match**: grid model separate from rendering, animate state changes, undo stack.
- **Idle / clicker**: big-number formatting, offline progress from saved timestamp, exponential costs (base × 1.15^n).
- **Card / roguelike**: data-driven content (JSON arrays), seeded runs, clear turn phases.
