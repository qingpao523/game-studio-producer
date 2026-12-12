# game-studio-producer v3.0 · AI 做 H5 / 微信小游戏的质量门禁工作台

**[English](./README.en.md)** · **[SKILL.md](./SKILL.md)** · **[llms.txt](./llms.txt)**

**AI 写 H5 / 微信小游戏，为什么总像“凑数模板”？**
因为常规 Vibe Coding 让模型靠纯文字猜画面、在同一目录里越改越碎，甚至在测试报错时直接改断言来“假通过”。

`game-studio-producer` 用三道锁解决：

- **先定真图再写代码**：`anchor-board` 4 宫格验片台锁定 `anchors/master_visual.png`，并拦截用大块 `<svg>` 冒充美术。
- **三路分叉真并行**：用原生 `git worktree` 从同一提交分出 3 个独立工作区和本地端口（`:4101/:4102/:4103`），在 `arena-board.html` 同屏点玩、选冠军。
- **外置裁判防作弊**：写代码的 Agent 只拿到 4 条硬规则的薄 [`AGENTS.md`](./templates/AGENTS.game.template.md)；验收由工作区外的零依赖 Chrome CDP 脚本 `referee.mjs` 完成，9 项门禁不过就不允许合入 `main`。

## 项目定义

**`game-studio-producer`（v3.0）** 是一个开源、零 npm 依赖的 **Agent Skill 与多分支竞技场工作台（Quality-First Arena Workbench）**，面向 AI 辅助开发 **HTML5（H5）与微信小游戏（WeChat Mini Game）**。遵循 [agentskills.io](https://agentskills.io) 的 `SKILL.md` 格式，可用于 Claude Code、Codex CLI、Gemini CLI、Cursor、Antigravity。

**适用边界**：被测项目需要能用静态服务器直接打开入口页（默认 `index.html`，无需构建）。依赖构建后才能运行的项目，请先产出静态目录再校验。

## 和常规做法的区别

| 维度 | 常规 AI Vibe Coding | 本工作台 |
| :--- | :--- | :--- |
| 视觉起点 | 文字 Prompt 盲画 CSS / 大块 `<svg>` | 先在 `anchor-board.html` 锁定 `master_visual.png`，按图 1:1 施工 |
| 多方案探索 | 单分支反复覆写，新手感改坏旧的 | 3 个 `git worktree` + 3 个独立端口同时存在 |
| 横向挑选 | 来回切分支、重启服务 | `arena-board.html` 并排 3 台 `390×844` 可点玩画面 + `0/40/120/300ms` 连帧 |
| 测试可信度 | 测试与业务代码同目录，Agent 可改断言 | `referee.mjs` 在候选工作树之外，并强制加载主干 `verify/` 回归 |
| 人类纠偏 | 口头重复“别挡胶囊”，下轮复发 | 每次打回按 [模板](./templates/verify_regression.template.mjs) 写进 `verify/` |
| 依赖 | `node_modules` / Playwright 等 | Python 3.10+ 标准库 + Node.js 22+ 原生 `WebSocket` 直驱本机 Chrome |

## 流程：人做 3 件事，其余交给 Agent 与脚本

```mermaid
flowchart LR
    A["init"] --> B["anchor-board<br/>人 5 秒选图 -> lock-anchor"]
    B --> C["Agent 写 10 秒核心切片<br/>verify"]
    C -->|"人试玩打回"| D["写入 verify/ 回归"]
    C --> E["arena-start<br/>3 路 worktree"]
    E --> F["arena-verify<br/>referee.mjs"]
    F -->|"FAIL"| G["回分支修复"]
    F -->|"PASS"| H["arena-board<br/>人 5 秒选冠军"]
    H --> I["arena-pick<br/>合入 + 二次终验"]
```

“钩子”在这里指：玩家点下第一下前就看懂的危机，加上松手瞬间立刻兑现的反馈。它被落到工程动作里：

1. **先拆机制再定妆**：3 条机制不同的路线（不是同玩法换皮），每张首屏图必须带失衡状态或动作前摇。
2. **先写透 10 秒单动作**：一次点击/拖拽同时触发位移形变与反馈，`referee.mjs` 用 `0/40/120/300ms` 连帧验证画面确实变化。
3. **局内逐步收紧**：格子将满、倒计时逼近，逼玩家取舍。
4. **结算后一键重开**：不加打断节奏的弹窗。
5. **三路打擂选冠军**：分别押注“还原定妆图 / 强化打击反馈 / 改交互手势”，同屏试玩后拍板。

## referee.mjs 的 9 项门禁

任一项失败即输出 `REFEREE FAIL`，`arena-pick` 拒绝合入：

| # | 门禁 | 判定 |
| :-: | :--- | :--- |
| 1 | 视觉真值 | 必须存在 `anchors/master_visual.png` |
| 2 | 资产体积 | `assets/` 图片与音频总计 ≤ 4.0 MB（`--budget-mb` 可调） |
| 3 | 双视口无横向溢出 | `390×844` 与 `320×620` 均满足 `scrollWidth ≤ innerWidth + 2` |
| 4 | 微信胶囊禁区 | 可点击元素不得落入 `right > innerWidth - 108 && top < 84` |
| 5 | 无报错 | 无 `Runtime.exceptionThrown`、`console.error`、`Log` error、网络加载失败 |
| 6 | 真图渲染 | `assets/` 有位图时，页面须渲染 `<img>`、CSS 背景图或像素有变化的非单色 `<canvas>`；无破损图片 |
| 7 | 禁大块代码美术 | 可见 `<svg>` ≥ 90×90px（`ring/progress/spinner/icon/hud` 类除外）即失败 |
| 8 | 动作连帧 | 自动点击主交互点，`0ms` 与 `120/300ms` 截图必须不同 |
| 9 | 回归与规格审计 | 运行 `tests/` 与主干 `verify/` 的 `*.test.mjs`；存在 `spec/*.spec.js` 时联动 `spec/` 解耦审计（需 `spec-driven-game` 技能或 `SPEC_AUDIT_SCRIPT`） |

## 快速开始

环境：Python 3.10+、Node.js 22+、Git、本机 Chrome / Chromium / Edge / `chrome-headless-shell`（找不到时设置 `CHROME_BIN`）。

### 作为 Agent Skill 使用（推荐）

```bash
git clone https://github.com/qingpao523/game-studio-producer.git ~/.agents/skills/game-studio-producer
```

也可克隆或软链到 `~/.claude/skills/`、`~/.codex/skills/` 等对应目录。装好后在 Agent 里直接说例如：

> “用 game-studio-producer 帮我立项一个竖屏消除小游戏，先出 3 条机制不同的定妆图方案。”

分工：**Agent** 负责 `init`、写代码、跑 `verify` / `arena-*` 命令；**你**只做三件事——从定妆图里选一张、试玩 10 秒说哪里不爽、在三机看板里选冠军。定妆候选图可由 Agent 调用你环境里的生图工具生成，也可自备后放入 `anchors/candidates/`（`grab-cache` 可从本机图片缓存目录抓取，默认 macOS Gemini 客户端缓存，可用 `--cache-dir` 指定）。

### 手动使用 CLI

`<skill_dir>` 为本仓库所在目录：

```bash
python3 <skill_dir>/scripts/workbench.py init ./my-game --name "我的新游戏"
python3 <skill_dir>/scripts/workbench.py anchor-board ./my-game      # 打开 anchors/anchor-board.html
python3 <skill_dir>/scripts/workbench.py lock-anchor ./my-game --src anchors/candidates/cand_01.png
python3 <skill_dir>/scripts/workbench.py verify ./my-game --entry index.html

git -C ./my-game add . && git -C ./my-game commit -m "chore: 10s core slice"
python3 <skill_dir>/scripts/workbench.py arena-start ./my-game       # 3 路 worktree + 端口
python3 <skill_dir>/scripts/workbench.py arena-verify ./my-game      # 打开 .arena/runs/<run_id>/arena-board.html
python3 <skill_dir>/scripts/workbench.py arena-pick ./my-game --winner cand-a --reason "手感最好"
python3 <skill_dir>/scripts/workbench.py arena-clean ./my-game --reason "全部弃用"   # 可选
```

## 仓库结构

```text
SKILL.md                      Agent Skill 指令
scripts/workbench.py          CLI（init / anchor-board / lock-anchor / verify / arena-* / grab-cache）
scripts/boards.py             定妆验片台与三机横评看板生成器
scripts/referee.mjs           零依赖 Chrome CDP 运行态裁判
templates/                    AGENTS.md 极简规则模板、回归测试模板
README.en.md · llms.txt       英文文档 · 机器可读索引
```

## FAQ

**如何防止 Coding Agent 改测试断言“假通过”？**
`referee.mjs` 放在候选工作树之外，`arena-verify` 强制加载主干 `verify/`；候选分支改不了裁判，也过不了就不能晋级。

**`arena-pick` 合入后出问题怎么办？**
合入后会再跑一次裁判，失败则自动 `git reset --hard` 回到合入前的提交。

**项目要 `npm run dev` 或打包后才能跑怎么办？**
本工具用 Python 静态服务器直接托管目录，请先产出免构建的静态入口目录，再对该目录执行 `verify` 与 `arena-*`。

**Linux / CI 无头环境？**
安装 Chromium，并设置 `CHROME_BIN=/usr/bin/chromium` 后运行即可。

**只能做微信小游戏吗？**
默认门禁针对竖屏 H5 与微信小游戏；`git worktree` 竞技场和 CDP 裁判也可用于其他静态 Web 小游戏。

## License

MIT
