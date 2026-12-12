# game-studio-producer v3.0 · Quality-First Game Arena Workbench

> **[中文版 README](./README.md)** | **[Agent Skill (`SKILL.md`)](./SKILL.md)** | **[AI Index (`llms.txt`)](./llms.txt)**

> **Why do most AI-coded H5 and WeChat Mini Games look like generic templates?**
> Because traditional vibe coding asks an LLM to hallucinate UI from text prompts, mutates a single branch until core feel breaks, and lets the coding agent silently weaken its own tests just to report "all green."
>
> **`game-studio-producer v3.0`** flips the stack—**Minimal Inside, Heavyweight Guardrails Outside**:
> - **Minimal Inside**: Only **4 hard rules** in [`AGENTS.md`](./templates/AGENTS.game.template.md) plus a single locked visual ground truth (`anchors/master_visual.png`).
> - **Heavyweight Outside**: A **4-Up Visual Anchor Review Table** + **3-Way Native `git worktree` Parallel Arena** + **Zero-npm External Headless Chrome CDP Referee**.

---

## Summary

**`game-studio-producer` (v3.0)** is an open-source, zero-dependency **Agent Skill and Quality-First Arena Workbench** for AI-assisted **HTML5 (H5) and WeChat Mini Game** development. Designed for **Claude Code, Codex CLI, Gemini CLI, Cursor, Antigravity**, and **[agentskills.io](https://agentskills.io)**-compatible workflows, it enforces visual anchoring before UI coding, runs 3 orthogonal gameplay candidates in parallel on isolated `git worktree` directories and local ports (`:4101/:4102/:4103`), and gates every merge behind an external headless Chrome DevTools Protocol (CDP) referee (`referee.mjs`).

---

## Traditional AI Vibe Coding vs. `game-studio-producer` v3.0

| Dimension | Traditional AI Vibe Coding | `game-studio-producer` v3.0 |
| :--- | :--- | :--- |
| **Visual Starting Point** | Models guess layouts from text or draw giant `<svg>` placeholders | **Visual Anchor First**: 5-second pick in `anchor-board.html` locks `anchors/master_visual.png` before UI code begins |
| **Parallel Exploration** | Overwriting a single branch or copying folders non-atomically | **3-Way Native `git worktree`**: 3 isolated branches & directories served simultaneously on `:4101 / :4102 / :4103` |
| **Side-by-Side Selection** | Switching branches, restarting servers, clearing caches manually | **`arena-board.html`**: 3 live playable `390×844` mobile frames side-by-side + `0/40/120/300ms` action filmstrips |
| **Verification Integrity** | Coding agent edits tests in the same workspace and can relax assertions | **External External Referee (`referee.mjs`)**: Lives outside candidate worktrees, mounts main's `verify/`, blocks failed merges |
| **Regression Memory** | Repeatedly telling AI "don't overlap the WeChat capsule" every session | **Taste-to-Regression Rule**: Every human rejection becomes a permanent `node:test` case in `verify/` |
| **Dependencies** | Heavy `node_modules` / Playwright / framework boilerplate | **Zero npm/pip dependencies**: Python 3.10+ stdlib + Node.js 22+ native `WebSocket` driving local Chrome CDP |

---

## End-to-End Workflow

```mermaid
flowchart LR
    A["1. Init Project & 3 Hook Branches<br/>workbench.py init"] --> B["2. 4-Up Visual Anchor Table<br/>anchor-board -> lock-anchor"]
    B --> C["3. 10s Core Feel Slice<br/>workbench.py verify"]
    C --> D["4. Human Rejections -> Permanent Tests<br/>verify/*.test.mjs"]
    C --> E["5. Major Upgrade: 3-Way Parallel Arena<br/>arena-start (:4101/:4102/:4103)"]
    E --> F["6. Independent CDP Referee<br/>arena-verify (referee.mjs)"]
    F -->|"REFEREE FAIL"| G["Merge Physically Blocked<br/>Fix on Branch"]
    F -->|"REFEREE PASS"| H["5-Second 3-Phone Comparison<br/>arena-board.html"]
    H --> I["7. Promote Winner + Post-Merge Verify<br/>arena-pick (auto git reset on fail)"]
```

---

## Hook-Driven Full-Loop Philosophy

In casual and mobile games, a **Hook** is not just a catchy title—it is **unresolved tension paired with immediate causal feedback** across the entire loop:

1. **Diverge Hooks First**: Never compare three reskins of the same mechanic. Split into 3 orthogonal hook directions, each anchored by a first-frame key visual showing active tension or anticipation.
2. **10-Second Core Action**: Nail one screen and one core interaction first. Every tap/drag must couple visual deformation, physics feedback, and crisp audio while keeping "almost made it / risk-reward" tension alive.
3. **Mid-Game Escalation & Comeback**: Introduce mounting pressure (filling board, shrinking margin, shifting balance) so choices carry real stakes.
4. **Result Contrast & Zero-Friction Retry**: Turn near-misses and chaotic wipeouts into instant "one more run" motivation.
5. **Differentiated Parallel Arena**: Pit 3 distinct feel/interaction bets against each other via `git worktree` and pick the winner in 5 seconds on `arena-board.html`.

---

## 9 Automated Runtime Gates (`referee.mjs`)

Every `verify`, `arena-verify`, and post-merge final check runs an external headless Chrome CDP audit enforcing 9 hard gates:

| # | Gate | Exact Enforcement |
| :-: | :--- | :--- |
| 1 | **Locked Visual Anchor** | Requires `anchors/master_visual.png` before delivery |
| 2 | **Asset Size Budget** | Total raster + audio assets under `assets/` must be `<= 4.0 MB` (configurable via `--budget-mb`) |
| 3 | **Dual-Viewport Zero Overflow** | Checks both `390×844` and `320×620` viewports (`scrollWidth <= innerWidth + 2`) |
| 4 | **WeChat Capsule Safe Area** | Blocks interactive elements colliding with the top-right WeChat capsule zone (`right > innerWidth - 108 && top < 84`) |
| 5 | **Zero Console / Network Errors** | Captures `Runtime.exceptionThrown`, `console.error`, `Log.entryAdded`, and `Network.loadingFailed` |
| 6 | **Real Pixel Rendering Check** | Ensures zero broken `<img>` elements; when `assets/` has bitmaps, requires rendered `<img>`, CSS backgrounds, or a `<canvas>` whose sampled pixels vary |
| 7 | **No Giant Code-Drawn SVGs** | Rejects visible `<svg>` elements `>= 90×90px` (excluding `ring/progress/spinner/icon/hud` classes) used to fake hand-crafted art |
| 8 | **0 / 40 / 120 / 300ms Action Burst** | Dispatches a click on the primary target (`[data-action]`, fallback button, or `<canvas>`) and requires visible pixel change from `0ms` to `120ms/300ms` |
| 9 | **Locked Regressions & Spec Audit** | Runs `node --test` on `tests/` and main's locked `verify/`, plus optional `spec/` decoupling checks if `.spec.js` files exist |

---

## Quickstart

### Prerequisites
- **Python 3.10+** (standard library only)
- **Node.js 22+** (uses built-in `WebSocket` and `node:test`, zero `npm install`)
- **Git** (with `git worktree`)
- Local **Chrome, Chromium, Microsoft Edge, or `chrome-headless-shell`** (override path via `CHROME_BIN` if needed)

### Install as an Agent Skill

```bash
git clone https://github.com/qingpao523/game-studio-producer.git ~/.agents/skills/game-studio-producer
```

Compatible with **Claude Code**, **Codex CLI**, **Cursor**, **Gemini CLI**, and **Antigravity**.

### CLI Workflow

Replace `<skill_dir>` with your installed path (e.g. `~/.agents/skills/game-studio-producer` or `.`):

```bash
# 1. Initialize a game project (AGENTS.md, anchors/, spec/, engine/, assets/, verify/, Git)
python3 <skill_dir>/scripts/workbench.py init ./my-game --name "My Game"

# 2. Place 2-4 visual candidates into ./my-game/anchors/candidates/ and build the 4-up board
python3 <skill_dir>/scripts/workbench.py anchor-board ./my-game

# 3. Lock the winning visual anchor
python3 <skill_dir>/scripts/workbench.py lock-anchor ./my-game --src anchors/candidates/cand_01.png

# 4. Run the external headless Chrome CDP referee after coding the 10-second core slice
python3 <skill_dir>/scripts/workbench.py verify ./my-game --entry index.html

# 5. Commit baseline, then spawn 3 isolated git worktree candidates on ports :4101/:4102/:4103
git -C ./my-game add . && git -C ./my-game commit -m "chore: playable 10s core slice"
python3 <skill_dir>/scripts/workbench.py arena-start ./my-game

# 6. Verify all 3 candidates concurrently and refresh the side-by-side arena board
python3 <skill_dir>/scripts/workbench.py arena-verify ./my-game

# 7. Promote the winner (merges, runs post-merge referee check with auto-rollback on fail, cleans worktrees)
python3 <skill_dir>/scripts/workbench.py arena-pick ./my-game --winner cand-a --reason "Best 10s core feel"

# Optional: discard all candidates and clean up worktrees/servers
python3 <skill_dir>/scripts/workbench.py arena-clean ./my-game --reason "Discarded all candidates"
```

---

## FAQ

**Why keep `referee.mjs` external to the game repo?**
When verification scripts live inside the editable workspace, coding agents often weaken assertions or skip checks to pass. Keeping `referee.mjs` outside candidate worktrees and mounting main's locked `verify/` tests ensures candidates cannot tamper with pass/fail criteria.

**What happens if `arena-pick` fails after merging?**
`arena-pick` runs `referee.mjs` again on the merged main worktree. If any gate fails, it automatically executes `git reset --hard <pre_merge_head>` to keep `main` clean and passing.

**Can I use this outside WeChat Mini Games?**
Yes. While the default checks target portrait mobile H5 and WeChat Mini Games (`390×844` / `320×620`, top-right capsule safe zone, `4 MB` asset budget), the `git worktree` parallel arena and CDP referee work cleanly for any static web game or interactive frontend prototype.

**Which projects work?** The entry page must be openable from a static server (default `index.html`, no build step). Set `CHROME_BIN` on Linux/CI. The `grab-cache` subcommand copies recent images from a local image-cache folder (`--cache-dir`; default is the macOS Gemini client cache) into `raw_art/cache_grab`.
