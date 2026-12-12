---
name: game-studio-producer
description: >-
  质量优先游戏生产工作台（Quality-First Arena Workbench v3.0）。
  当用户启动新游戏立项、制作主视觉定妆图验片台、打磨 10 秒核心动作切片、开启 3 路 git worktree 真并行三机横评（arena-board.html）、
  运行独立运行态裁判脚本（referee.mjs）或把人类打回沉淀为永久回归测试时触发。
  外重内极简：内层只留 4 条硬规则的薄 AGENTS.md，外层用真图定妆 + 3 路原生 git worktree 独立端口并行 + 不可篡改运行态裁判为 85 分精品质量买单。
---

# game-studio-producer (v3.0 · 质量优先竞技场工作台)

**北极星**：不以省算力或模拟大厂岗位为目标，唯一目标是**稳定产出 85 分以上精品 H5/微信小游戏**。
- **内层极简（给写代码的 Agent）**：只有 4 条硬规则的 `AGENTS.md` + `anchors/master_visual.png` + `spec/` + `engine/` + `assets/`。零元系统命令、零文档接力。
- **外层强工具（给人类与调度层）**：`<skill_dir>/scripts/workbench.py` + 独立裁判 `referee.mjs`（零 npm 依赖，直驱本机 Chrome / Chromium CDP）。注：`<skill_dir>` 默认为技能安装目录（如 `~/.agents/skills/game-studio-producer` 或仓库根目录 `./`）。

---

## 一、 钩子贯穿全链路（Hook-Driven Full-Loop）

钩子（Hook）不只是立项起名时的创意噱头，也不局限于“物理破坏 / 荒诞整活 / 盲盒消除”三种套路；**小游戏的钩子本质是“未闭环的张力与可立刻兑现的因果反馈”**，必须贯穿开发全链路：

1. **开局方向分叉（先分钩子再定妆，禁“同玩法换画风”伪并行）**：按题材与体验张力输出 **3 条机制/体验正交的钩子路线**（不写死单一三套模板），每条配 1 张带有“失衡/待解冲突/强动作前摇”的第一帧定妆图供人类 5 秒拍板，禁止出岁月静好连环画。
2. **10 秒核心动作（秒懂前馈 + 强因果咬合）**：玩家不用读说明就能看出“点/拖/划哪儿会立刻发生什么”，一次操作必须同时咬合视觉位移/形变、物理响应与即时音效，保留“差一点就成 / 反向整活 / 险中求稳”的悬念感。
3. **局内推进与破局（风险升级 + 道具/策略翻盘钩子）**：随推进制造“格子将满 / 耐心告急 / 局面失衡”的紧迫张力，让每次决策都有代价与翻盘空间，避免无脑平推或纯数值考试。
4. **结算与再开（战绩反差钩子 + 零摩擦再来一局）**：用“差毫厘失之交臂 / 荒诞翻车名场面 / 极限残血通关”制造“就差一把、再试一次”的执念与晒图/整活传播点，一键秒开下一局。
5. **多路并行横评（差异化探索，非同质换皮）**：3 路 `git worktree` 分别押注不同的手感/交互/反馈解法，先过外置 `referee.mjs` 独立裁判，再在 `arena-board.html` 三机并排让人类 5 秒挑赢家。

---

## 二、 人类只做全链路杠杆最高的 3 件事

### 1. 主视觉定妆图并发打样（Visual Anchor Arena）
写第一行正式 UI 代码前，先按 3 条正交钩子路线向最强生图管线（Nano Banana 3 / GPT Image）并发打样 **整页主视口定妆图**存入 `anchors/candidates/`，生成 4 宫格验片台：
```bash
python3 <skill_dir>/scripts/workbench.py init <project_dir> --name "<游戏名>"
python3 <skill_dir>/scripts/workbench.py anchor-board <project_dir>
```
在浏览器打开 `anchors/anchor-board.html`（内置 `390×844` / `320×620` 切换、微信胶囊禁区、单手拇指热区），5 秒拍板锁定唯一视觉真值：
```bash
python3 <skill_dir>/scripts/workbench.py lock-anchor <project_dir> --src anchors/candidates/<winner.png>
```
后续切图与写 UI/引擎的 Coding 模型必须直接看 `anchors/master_visual.png` 1:1 还原，严禁靠文字猜画风。

### 2. 10 秒核心单动作切片 + 主脑直觉纠偏（Core Feel Loop）
只做 1 屏、1 套核心单动作闭环，由**单个满血 Coding 主脑**一竿子写透（配合独立音效管线或 WebAudio），人类玩 10 秒直接给 Coding Agent 下大白话体感纠偏。每次改完跑独立运行态裁判：
```bash
python3 <skill_dir>/scripts/workbench.py verify <project_dir> --entry index.html
```
- 裁判自动启动无头 Chrome 验证：`390×844` & `320×620` 零横向溢出、零控制台/资源报错、不撞微信右上角胶囊禁区、真图实际像素渲染（拦截假占位）、模拟点击抓取 `0ms / 40ms / 120ms / 300ms` 动作连帧、资产 `<= 4 MB`、`spec/` 解耦与 `verify/` 锁定回归。
- **品味沉淀铁律**：人类每次指出的客观硬伤，立刻补写 1 条测试放入 `verify/`（须满足“旧坏版报错、新好版通过”），从此老毛病永不回潮。

### 3. Git Worktree 3 路真并行 + 5 秒三机横评看板（Parallel Arena）
在画风、核心手感、关卡节奏等重大升级节点，烧 3 路满血算力跑物理隔离的 `git worktree` 真并行（分别绑定独立端口 `:4101 / :4102 / :4103`）：
```bash
# 1) 从同一基线 commit 拉起 3 个独立 git worktree 与独立端口服务
python3 <skill_dir>/scripts/workbench.py arena-start <project_dir>

# 2) 3 路正交探索（按具体钩子与交互分叉）各自在 worktree 内开发并 git commit

# 3) 独立裁判并发核验 3 路（强制加载主干 verify/ 锁定测试，候选无权修改裁判）并刷新横评看板
python3 <skill_dir>/scripts/workbench.py arena-verify <project_dir>
```
打开 `.arena/runs/<run_id>/arena-board.html`：**三台 `390×844` 可直接点击试玩的竖屏手机并排展示**，下方附 `0/40/120/300ms` 动作连帧与裁判红绿灯。
- 未过裁判的分支在看板与 CLI 层**物理禁止晋级**；
- 5 秒挑出冠军，一键合入主干、自动执行**合入后二次终验**（失败自动 `git reset --hard` 回滚），并自动清理所有 worktree 与后台端口：
```bash
python3 <skill_dir>/scripts/workbench.py arena-pick <project_dir> --winner cand-a --reason "<5秒横评胜出依据>"
# 若 3 路均不满意，一键清场保留原基线：
python3 <skill_dir>/scripts/workbench.py arena-clean <project_dir> --reason "<弃用原因>"
```

---

## 三、 不可违背的 4 条质量底线

1. **未锁 `master_visual.png` 不写正式 UI**：禁止靠纯文字描述让模型盲画前端。
2. **手感未爽不扩量**：10 秒核心单动作切片未获人类认可前，禁止堆砌多关卡、商店与复杂局外。
3. **裁判外置且物理不可篡改**：写代码的 Agent 严禁改动 `verify/` 与外置 `referee.mjs`；未过裁判的候选分支物理阻断合入。
4. **绝不自造土制版本系统**：版本、并发隔离与回滚 100% 交给原生 `git worktree` 与 `git merge / reset`，杜绝串写与非原子拷文件破坏工作区。
