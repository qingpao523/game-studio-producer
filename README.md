[English](./README.md) | [简体中文](./README_CN.md) · [SKILL.md](./SKILL.md) · [llms.txt](./llms.txt)

# game-studio-producer

**Stop AI coding agents from deleting your collision box, faking game art with solid-color rectangles or giant `<svg>` blocks, and claiming "all tests pass."**

`game-studio-producer` (v3.0) is an open-source, zero-npm-dependency **Quality-First Arena Workbench & Agent Skill** for **Claude Code, Codex CLI, Gemini CLI, Cursor, and Antigravity** targeting **H5 and WeChat Mini Games** (compatible with [agentskills.io](https://agentskills.io)). Instead of stuffing bloated rules into your coding agent, it keeps your game repo ultra-thin (**4 hard rules in [`AGENTS.md`](./templates/AGENTS.game.template.md)**) and moves enforcement outside: a visual anchor lock (`anchor-board.html`), **3 isolated native `git worktree` ports (`:4101`, `:4102`, `:4103`)** displayed side-by-side in a playable **`390×844` `arena-board.html`**, and an **external zero-dependency Node.js 22+ CDP referee (`referee.mjs`)** with **9 hard runtime gates** that physically blocks unverified merges and runs `git reset --hard` on post-merge regression.

![game-studio-producer arena-board.html showing three 390x844 playable mobile viewports on local ports 4101, 4102, and 4103 with 0ms, 40ms, 120ms, and 300ms action frame strips and referee.mjs CDP 9-gate pass/fail status physically blocking a solid-color placeholder candidate from merging](./docs/assets/arena-preview.svg)

*Illustrative UI mockup of `arena-board.html` based on the real v3.0 layout parameters (`390×844` viewports, `0/40/120/300ms` filmstrips, and physical `FAIL` merge lock). See [Replace with a Real Capture](#replace-with-a-real-capture) below to overwrite with your live run in 3 commands.*

---

## 3-Minute Quick Start

**Requirements**: **Python 3.10+** (stdlib only), **Node.js 22+** (native `WebSocket` & `node:test`, zero npm packages), `git` (`git worktree`), and local Chrome / Chromium / Edge / `chrome-headless-shell` (set `CHROME_BIN` if non-standard).

### Install as an Agent Skill (Recommended)

```bash
git clone https://github.com/qingpao523/game-studio-producer.git ~/.agents/skills/game-studio-producer
```

You can also clone or symlink it into `~/.claude/skills/` or `~/.codex/skills/`. Once installed, prompt your agent directly (e.g., *"Use game-studio-producer to pitch a portrait match-3 mini-game with 3 orthogonal hook routes and anchor concepts"*).

### Or Run the CLI Directly

```bash
# 1. Initialize a thin game workspace (4-rule AGENTS.md + anchors/ + spec/ + verify/)
python3 <skill_dir>/scripts/workbench.py init ./my-game --name "My Mini Game"

# 2. Lock one ground-truth visual frame before writing UI code
python3 <skill_dir>/scripts/workbench.py anchor-board ./my-game
python3 <skill_dir>/scripts/workbench.py lock-anchor ./my-game --src anchors/candidates/winner.png

# 3. Verify 10s core slice, commit baseline, then run 3-way native git worktree arena (:4101/:4102/:4103)
python3 <skill_dir>/scripts/workbench.py verify ./my-game --entry index.html
git -C ./my-game add . && git -C ./my-game commit -m "chore: 10s core slice"
python3 <skill_dir>/scripts/workbench.py arena-start ./my-game
python3 <skill_dir>/scripts/workbench.py arena-verify ./my-game
python3 <skill_dir>/scripts/workbench.py arena-pick ./my-game --winner cand-a --reason "Snappier 120ms hit-stop"
```

### What Happens When an Agent Fakes UI (Example `referee.mjs` Gate Output)

```text
$ python3 <skill_dir>/scripts/workbench.py arena-verify ./my-game
[referee.mjs] CDP -> chrome-headless-shell (Node 22+ native WebSocket, 0 npm deps)
[cand-a :4101] PASS  9/9 gates | 390x844 & 320x620 overflow=0 | capsule=OK | real-pixels=OK | bundle=2.4MB | verify=6/6
[cand-b :4102] FAIL  Gate 6 (real-pixels): <canvas> frame at 120ms matches solid-color fallback (variance=0.00)
               FAIL  Gate 4 (wechat-capsule): clickable element enters right > innerWidth - 108 && top < 84
               GATE  Promote button DISABLED in arena-board.html; CLI arena-pick blocked.
[cand-c :4103] PASS  9/9 gates | 390x844 & 320x620 overflow=0 | capsule=OK | real-pixels=OK | bundle=2.7MB | verify=6/6
```

If a passing candidate still breaks any gate after merging into `main` (`--no-ff`), `arena-pick` runs a post-merge final verification and automatically reverts via `git reset --hard`.

---

## Prompt-Heavy Agents vs. `game-studio-producer` v3.0

| Dimension | Typical Prompt-Heavy Agent Setup | `game-studio-producer` v3.0 |
| :--- | :--- | :--- |
| **In-Repo Prompt Surface** | Hundreds of lines of rules and custom CLI instructions that drift across turns | **4 hard rules** in a thin [`AGENTS.md`](./templates/AGENTS.game.template.md) (visual lock, `spec/` decoupling, safe-area & `<= 4 MB` budget, never touch `verify/`) |
| **UI Visual Grounding** | Agent guesses CSS or draws giant `<svg>` art from text prompts | Locks 1 ground-truth `anchors/master_visual.png` via `anchor-board.html` (`390×844` / `320×620`, WeChat capsule & thumb overlays); blocks `<svg>` `>= 90×90px` art fakes |
| **Parallel Exploration** | Single branch serial edits that overwrite earlier working feel | **3 native `git worktree` branches** on `:4101`, `:4102`, `:4103` compared live in `arena-board.html` with `0/40/120/300ms` filmstrips |
| **Verification & Merge Gate** | Agent self-reports "looks good" or weakens its own test assertions | External zero-dep `referee.mjs` (Node.js 22+ CDP) enforces **9 runtime gates** and loads `verify/` exclusively from `main` |
| **Failure Recovery** | Manual git archaeology after a broken merge | Failed candidates physically blocked from promotion; post-merge regression triggers automatic `git reset --hard` |

---

## Architecture & Repository Map

![Architecture diagram of game-studio-producer v3.0 showing the 4-stage pipeline from thin 4-rule AGENTS.md to anchor-board.html visual lock, 3-way git worktree parallel arena on ports 4101-4103, and zero-dependency Node.js 22+ CDP referee.mjs enforcing 9 gates with automatic git reset --hard rollback](./docs/assets/architecture.svg)

```text
game-studio-producer/
├── SKILL.md                                 # Agent skill spec (Claude Code, Codex, Gemini CLI, Cursor, Antigravity)
├── scripts/workbench.py                     # CLI: init, anchor-board, lock-anchor, verify, arena-*, grab-cache
├── scripts/boards.py                        # Generates anchor-board.html (4-up lock) & arena-board.html (3-phone arena)
├── scripts/referee.mjs                      # Zero-dep Node.js 22+ CDP referee (9 runtime gates + main-locked verify/)
├── templates/AGENTS.game.template.md        # 4-rule thin contract placed inside each game repo
├── templates/verify_regression.template.mjs # node:test template turning human rejections into permanent gates
└── llms.txt                                 # Machine-readable repository index for AI search & coding agents
```

---

## Frequently Asked Questions

### How does it stop Claude Code, Codex, or Cursor from faking UI or reward hacking?

`referee.mjs` lives outside the game repository and loads regression tests exclusively from the locked `main` branch `verify/` directory. Coding agents cannot edit the referee or weaken checks on a candidate branch. Over Node.js 22+ native WebSocket CDP, `referee.mjs` enforces **9 hard gates**: (1) locked `anchors/master_visual.png`, (2) `assets/` `<= 4.0 MB`, (3) `scrollWidth <= innerWidth + 2` at `390×844` & `320×620`, (4) WeChat capsule clearance (`right > innerWidth - 108 && top < 84`), (5) zero runtime/console/network errors, (6) real `<img>`/CSS/`<canvas>` pixel rendering with zero broken images, (7) no visible `<svg>` `>= 90×90px` art placeholders, (8) real pixel delta across `0/40/120/300ms` post-click screenshots, and (9) `tests/` + main-locked `verify/*.test.mjs` (+ optional `spec/` decoupling audit).

### How do you run 3 parallel coding agents with `git worktree` without port or file conflicts?

`workbench.py arena-start` forks 3 physically isolated `git worktree` directories (`cand-a`, `cand-b`, `cand-c`) from the same baseline commit and binds each to a dedicated local HTTP port (`:4101`, `:4102`, `:4103`). Each agent explores a distinct interaction or game-feel hypothesis and commits inside its own worktree. `arena-verify` runs `referee.mjs` on all 3 and renders them side-by-side in `arena-board.html` so you can playtest and pick a winner in 5 seconds.

### How are human rejections turned into permanent regression tests?

Whenever you spot an objective defect during a 10-second playtest (such as a broken hitbox, capsule overlap, or missing hit feedback), you add one `node:test` case to `verify/` using [`templates/verify_regression.template.mjs`](./templates/verify_regression.template.mjs) so the broken commit fails and the fix passes. Because `referee.mjs` always executes `main`'s `verify/` suite against every future candidate, fixed bugs cannot silently return.

---

## Why This Works (3 Engineering Principles)

1. **Outer Heavy, Inner Minimal**: Keeping the coding agent's contract down to 4 concrete rules in `AGENTS.md` prevents instruction drift while moving branching, rendering checks, and rollback into deterministic external tooling.
2. **Physical Enforcement Over Polite Reminders**: Telling an LLM "please don't use placeholders" fails under context pressure; inspecting actual rendered pixels over CDP, banning giant `<svg>` fakes, physically disabling merge, and auto-running `git reset --hard` makes shortcuts impossible to ship.
3. **Human Judgment Where It Counts, Automation Everywhere Else**: Humans make only 3 high-leverage decisions—locking the visual anchor, playtesting the 10-second core action, and picking the winner across 3 live phones—while every repeatable bug becomes a permanent `verify/` gate.

---

## Scope & Replacing the Mockup

**Scope**: Built for static-entry **H5 and WeChat Mini Games** (default `index.html`; build-step projects should output a static directory before running `verify` / `arena-*`). Works on macOS, Linux, and CI (`CHROME_BIN=/usr/bin/chromium`). This repository reports zero synthetic benchmarks or inflated metrics—evaluate it directly via `referee.mjs` and `verify/`. Licensed under [MIT](./LICENSE).

### Replace with a Real Capture

Once you run an arena session on your own game project, overwrite `docs/assets/arena-preview.svg` (or link a real PNG/GIF) in 3 steps:

```bash
# 1. Verify a 3-way arena on your game repo
python3 <skill_dir>/scripts/workbench.py arena-verify ./my-game
# 2. Open .arena/runs/<run_id>/arena-board.html in Chrome and capture a screenshot or 10s GIF
# 3. Save it to docs/assets/arena-preview.png and update the image path in README.md & README_CN.md
```
