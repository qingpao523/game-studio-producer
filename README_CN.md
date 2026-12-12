[English](./README.md) | [简体中文](./README_CN.md) · [SKILL.md](./SKILL.md) · [llms.txt](./llms.txt)

# game-studio-producer

**别再让 AI 编程助手擅自删掉你的碰撞箱、拿纯色方块或大块 `<svg>` 糊弄美术，还信誓旦旦地汇报“测试已全部通过”。**

`game-studio-producer`（v3.0）是一套开源、零 npm 依赖、面向 **H5 与微信小游戏**的**质量优先竞技场工作台与 Agent Skill**，兼容 **Claude Code / Codex CLI / Gemini CLI / Cursor / Antigravity**（遵循 [agentskills.io](https://agentskills.io) 规范）。它不往写代码的 Agent 里塞厚重提示词，而是采用**外重内极简**架构：游戏仓库内只留 **4 条硬规则的极薄 [`AGENTS.md`](./templates/AGENTS.game.template.md)**，把所有重约束外置到工作台——写 UI 前先在 `anchor-board.html` 锁定唯一视觉真值图；重大节点用原生 **`git worktree` 拉起 3 路独立端口（`:4101` / `:4102` / `:4103`）** 在 **`390×844` `arena-board.html`** 中三机并排试玩；并由**零 npm 依赖的 Node.js 22+ CDP 外置裁判（`referee.mjs`）** 执行 **9 项运行态门禁**，未过审分支物理禁止合入，合入后二次终验失败自动 `git reset --hard` 回滚。

![game-studio-producer arena-board.html 示意图：三台 390x844 可玩竖屏手机并排运行在 4101、4102、4103 独立端口，下方展示 0ms/40ms/120ms/300ms 动作连帧与 referee.mjs CDP 9 项红绿灯门禁，未通过真图像素检测的候选分支被物理置灰禁止合入](./docs/assets/arena-preview.svg)

*注：上图为基于 v3.0 真实布局参数（三台 `390×844` 竖屏、`0/40/120/300ms` 动作连帧、未过审 `FAIL` 物理置灰）绘制的 UI 示意图。拿到你的实机跑图后，可按文末[3 步替换实机截图](#3-步替换实机截图)直接覆盖。*

---

## 3 分钟最小上手

**运行前置要求**：**Python 3.10+**（纯标准库）、**Node.js 22+**（原生 `WebSocket` 与 `node:test`，零 npm 依赖）、支持 `git worktree` 的 `git`，以及本机 Chrome / Chromium / Edge / `chrome-headless-shell`（找不到时设置 `CHROME_BIN`）。

### 作为 Agent Skill 安装（推荐）

```bash
git clone https://github.com/qingpao523/game-studio-producer.git ~/.agents/skills/game-studio-producer
```

也可克隆或软链到 `~/.claude/skills/`、`~/.codex/skills/` 等目录。装好后直接对 Agent 说，例如：*“用 game-studio-producer 帮我立项一个竖屏消除小游戏，先出 3 条机制不同的定妆图方案。”*

### 或直接手动运行 CLI

```bash
# 1. 初始化极薄游戏工作区（写入 4 条规则 AGENTS.md + anchors/ + spec/ + verify/）
python3 <skill_dir>/scripts/workbench.py init ./my-game --name "我的小游戏"

# 2. 写第一行 UI 代码前，先在 4 宫格验片台锁定唯一视觉真值图（含微信胶囊禁区与拇指热区）
python3 <skill_dir>/scripts/workbench.py anchor-board ./my-game
python3 <skill_dir>/scripts/workbench.py lock-anchor ./my-game --src anchors/candidates/winner.png

# 3. 跑通 10 秒核心切片并提交基线，再拉起 3 路原生 git worktree（:4101 / :4102 / :4103）打擂选冠
python3 <skill_dir>/scripts/workbench.py verify ./my-game --entry index.html
git -C ./my-game add . && git -C ./my-game commit -m "chore: 10s core slice"
python3 <skill_dir>/scripts/workbench.py arena-start ./my-game
python3 <skill_dir>/scripts/workbench.py arena-verify ./my-game
python3 <skill_dir>/scripts/workbench.py arena-pick ./my-game --winner cand-a --reason "120ms 打击停顿更干脆"
```

### 当 AI 拿纯色方块糊弄验收时，`referee.mjs` 会如何拦截

```text
$ python3 <skill_dir>/scripts/workbench.py arena-verify ./my-game
[referee.mjs] CDP -> chrome-headless-shell (Node 22+ native WebSocket, 0 npm deps)
[cand-a :4101] PASS  9/9 gates | 390x844 & 320x620 overflow=0 | capsule=OK | real-pixels=OK | bundle=2.4MB | verify=6/6
[cand-b :4102] FAIL  Gate 6 (real-pixels): <canvas> frame at 120ms matches solid-color fallback (variance=0.00)
               FAIL  Gate 4 (wechat-capsule): clickable element enters right > innerWidth - 108 && top < 84
               GATE  Promote button DISABLED in arena-board.html; CLI arena-pick blocked.
[cand-c :4103] PASS  9/9 gates | 390x844 & 320x620 overflow=0 | capsule=OK | real-pixels=OK | bundle=2.7MB | verify=6/6
```

即便候选分支通过初检，在 `arena-pick` 合入 `main`（`--no-ff`）后仍会自动执行一次终验；一旦出现回归，工作台自动执行 `git reset --hard` 退回干净基线。

---

## 常规重提示词方案 vs. `game-studio-producer` v3.0

| 对比维度 | 常规重提示词 Agent 方案 | `game-studio-producer` v3.0 |
| :--- | :--- | :--- |
| **仓库内规则侵入度** | 数百行规则与自定义命令，上下文一长就开始漂移遗忘 | 业务仓只留 **4 条硬规则**的极薄 [`AGENTS.md`](./templates/AGENTS.game.template.md)（锁真图、`spec/` 解耦、安全区与 `<= 4 MB` 红线、禁碰 `verify/`） |
| **前端视觉落地** | 靠文字盲画 CSS 或用大块 `<svg>` 冒充美术，极易撞微信胶囊 | 写 UI 前通过 `anchor-board.html`（内置 `390×844` / `320×620` 与微信胶囊安全区）锁定 `anchors/master_visual.png`，并拦截 `>= 90×90px` 代码 `<svg>` 美术 |
| **多方案并行探索** | 单分支串行反复改，改新手感顺手改坏旧逻辑 | **3 路原生 `git worktree`** 绑定 `:4101` / `:4102` / `:4103`，在 `arena-board.html` 三机同屏试玩并对比 `0/40/120/300ms` 连帧 |
| **像素与运行态验片** | 让模型自己评自己，极易拿色块占位或偷改测试断言敷衍 | 零 npm 依赖外置 `referee.mjs`（Node.js 22+ CDP）实测 **9 项运行态门禁**，并强制加载主干 `verify/` |
| **失败回滚机制** | 合坏了靠人工翻 git log 擦屁股 | 未过裁判的分支在看板与 CLI 层**物理禁合入**；合入后二次终验失败自动 `git reset --hard` 回滚 |

---

## 架构全貌与源码目录映射

![game-studio-producer v3.0 架构图：从 4 条规则极薄 AGENTS.md 到 anchor-board.html 视觉锁定、3 路 git worktree（4101-4103 端口）三机横评，再到零依赖 Node.js 22+ CDP 外置裁判 referee.mjs 9 项门禁与自动 git reset --hard 回滚](./docs/assets/architecture.svg)

```text
game-studio-producer/
├── SKILL.md                                 # 面向 Claude Code / Codex / Gemini CLI / Cursor 的 Skill 规范
├── scripts/workbench.py                     # CLI（init / anchor-board / lock-anchor / verify / arena-* / grab-cache）
├── scripts/boards.py                        # 生成 4 宫格定妆验片台 anchor-board.html 与三机横评 arena-board.html
├── scripts/referee.mjs                      # 零依赖 Node.js 22+ CDP 外置裁判（9 项门禁 + 主干锁定 verify/）
├── templates/AGENTS.game.template.md        # 放入每个游戏仓库的 4 条硬规则极薄契约
├── templates/verify_regression.template.mjs # 将人类打回固化为永久 node:test 回归测试的模板
└── llms.txt                                 # 面向 AI 搜索引擎与 Agent 的机器可读索引
```

---

## 常见问题（FAQ）

### 如何防止 Claude Code、Codex 或 Cursor 拿色块敷衍或偷改测试？

运行态裁判 `referee.mjs` 位于候选工作树之外，并且强制从锁定后的 `main` 主干加载 `verify/` 回归测试。写代码的 Agent 碰不到裁判脚本，也无权在候选分支上削弱测试。`referee.mjs` 通过 Node.js 22+ 原生 WebSocket 直连本机 Chrome CDP，执行 **9 项硬门禁**：(1) 存在锁定真值图 `anchors/master_visual.png`；(2) `assets/` 总体积 `<= 4.0 MB`；(3) `390×844` 与 `320×620` 双视口满足 `scrollWidth <= innerWidth + 2`；(4) 微信右上角胶囊禁区（`right > innerWidth - 108 && top < 84`）无碰撞；(5) 零控制台/运行时/网络加载报错；(6) 真实 `<img>`/CSS/`<canvas>` 像素渲染且无破损图；(7) 禁止可见 `<svg>` `>= 90×90px` 冒充游戏美术；(8) 自动点击主交互点后 `0/40/120/300ms` 连帧必须产生真实像素变化；(9) 运行 `tests/` 与主干 `verify/*.test.mjs`（含可选 `spec/` 解耦审计）。

### 如何用 `git worktree` 同时跑 3 路 AI 编程而不串文件、不撞端口？

`workbench.py arena-start` 会从同一个基线 commit 拉起 3 个物理隔离的 `git worktree` 目录（`cand-a`、`cand-b`、`cand-c`），并分别绑定独立本地端口（`:4101`、`:4102`、`:4103`）。3 路各自押注不同的核心手感或交互解法并在各自 worktree 内提交；`arena-verify` 并发跑完裁判后刷新 `arena-board.html`，让你在 5 秒内并排试玩三台竖屏手机直接挑出赢家。

### 人类玩 10 秒发现的硬伤，怎么确保以后永不回潮？

每次你在 10 秒试玩里发现客观硬伤（比如碰撞箱偏移、微信胶囊遮挡 HUD、点击无反馈），立刻按 [`templates/verify_regression.template.mjs`](./templates/verify_regression.template.mjs) 在 `verify/` 中补一条回归测试，确保“旧坏版报错、新好版通过”。因为每次 `arena-verify` 都会强制加载主干 `verify/`，修过的老毛病再也无法悄悄混回主干。

---

## 核心反常识设计（3 条工程事实）

1. **外重内极简**：把版本隔离、像素校验与回滚全部移出游戏仓库，业务仓内只留 4 条硬规则的 `AGENTS.md`，避免提示词越写越长导致模型失焦。
2. **物理裁判而非口头提醒**：靠 Prompt 劝模型“不要用占位图”在长上下文下必然失效；用零依赖 Node.js 22+ CDP 直接查真图像素与 `<svg>` 假美术、看板物理置灰禁止合入并在终验失败时自动 `git reset --hard`，从物理层面断掉糊弄路径。
3. **人类只做高杠杆拍板**：全链路人类只需做 3 件事——5 秒锁主视觉真值图、10 秒试玩纠偏核心动作、5 秒在三台竖屏手机里挑赢家；其余重复验收全部固化进 `verify/` 自动化门禁。

---

## 适用边界与实机截图替换

**适用边界**：面向可直接静态托管入口页（默认 `index.html`）的 **H5 与微信小游戏**（依赖构建步骤的项目请先产出静态目录再运行 `verify` / `arena-*`）。支持 macOS、Linux 与 CI 无头环境（`CHROME_BIN=/usr/bin/chromium`）。本仓库不放任何虚构跑分或注水数据，实际效果请直接以 `referee.mjs` 拦截日志与 `verify/` 测试为准。采用 [MIT](./LICENSE) 协议开源。

### 3 步替换实机截图

在你的真实游戏项目跑完一次三机横评后，用 3 步把首屏示意图替换为真实实机截图或 GIF：

```bash
# 1. 对你的游戏项目跑完 3 路并发校验
python3 <skill_dir>/scripts/workbench.py arena-verify ./my-game
# 2. 在 Chrome 打开 .arena/runs/<run_id>/arena-board.html，截取三机并排图或录 10 秒 GIF
# 3. 保存为 docs/assets/arena-preview.png，并更新 README.md 与 README_CN.md 中的图片路径
```
