"""HTML Board Generators for v3.0 Arena Workbench:
1. anchor-board.html — 4-Up Visual Anchor Review Table (390x844 / 320x620 + WeChat Capsule & Thumb Zone)
2. arena-board.html  — 3-Phone Side-by-Side Live Interactive 5-Second Comparison Board
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any


def render_anchor_board(
    project_dir: Path,
    candidates: list[dict[str, Any]],
    workbench_script: Path,
    master_info: dict[str, Any] | None = None,
) -> Path:
    out_path = project_dir / "anchors" / "anchor-board.html"
    cards_html: list[str] = []
    for idx, c in enumerate(candidates, 1):
        name = html.escape(c["name"])
        rel = html.escape(c["rel"])
        dims = html.escape(c.get("dimensions", "unknown"))
        kb = c.get("kb", 0.0)
        cmd = f'python3 "{workbench_script}" lock-anchor "{project_dir}" --src "{c["rel"]}"'
        is_master = master_info and master_info.get("source") == c["rel"]
        badge = '<span class="badge pass">当前已锁定 Master</span>' if is_master else f'<span class="badge">候选 #{idx}</span>'
        cards_html.append(f"""
        <div class="card {'locked' if is_master else ''}">
          <div class="card-head">
            <div><strong>{name}</strong> <span class="meta">{dims} · {kb:.1f} KiB</span></div>
            {badge}
          </div>
          <div class="phone-wrap">
            <div class="phone">
              <img src="candidates/{name}" alt="{name}" />
              <div class="capsule-overlay">微信胶囊禁区</div>
              <div class="thumb-overlay"><span>单手拇指舒适热区</span></div>
            </div>
          </div>
          <div class="card-foot">
            <button class="copy-btn" data-cmd="{html.escape(cmd)}">复制锁定此图命令</button>
          </div>
        </div>""")

    empty_msg = '<div class="empty">请将 2~4 张定妆候选图（PNG/JPG/WebP）放入 <code>anchors/candidates/</code> 后重跑 <code>anchor-board</code>。</div>'
    body_grid = "\n".join(cards_html) if cards_html else empty_msg

    doc = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>定妆图 4 宫格验片台 · {html.escape(project_dir.name)}</title>
<style>
  :root {{ --bg:#141210; --panel:#1f1b18; --border:#362f29; --text:#f2ece4; --muted:#a69b8f; --accent:#d97736; --pw:273px; --ph:590.8px; }}
  body.narrow {{ --pw:224px; --ph:434px; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:20px; background:var(--bg); color:var(--text); font:14px/1.5 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif; }}
  header {{ display:flex; flex-wrap:wrap; gap:12px; align-items:center; justify-content:space-between; margin-bottom:18px; padding-bottom:14px; border-bottom:1px solid var(--border); }}
  h1 {{ margin:0; font-size:18px; }}
  .controls {{ display:flex; gap:8px; flex-wrap:wrap; }}
  button {{ background:#2b2520; color:var(--text); border:1px solid var(--border); border-radius:8px; padding:7px 12px; cursor:pointer; font-size:13px; }}
  button.active {{ background:var(--accent); border-color:var(--accent); color:#141210; font-weight:600; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(305px, 1fr)); gap:16px; }}
  .card {{ background:var(--panel); border:1px solid var(--border); border-radius:14px; padding:12px; display:flex; flex-direction:column; gap:10px; }}
  .card.locked {{ border-color:#4ade80; box-shadow:0 0 0 1px #4ade8055; }}
  .card-head {{ display:flex; justify-content:space-between; align-items:center; gap:8px; }}
  .meta {{ color:var(--muted); font-size:12px; margin-left:6px; }}
  .badge {{ font-size:11px; padding:2px 8px; border-radius:99px; background:#2f2822; color:var(--muted); }}
  .badge.pass {{ background:#14532d; color:#86efac; }}
  .phone-wrap {{ display:flex; justify-content:center; padding:6px 0; }}
  .phone {{ position:relative; width:var(--pw); height:var(--ph); border-radius:26px; overflow:hidden; border:5px solid #2e2924; background:#000; transition:all .18s ease; }}
  .phone img {{ width:100%; height:100%; object-fit:cover; display:block; }}
  .capsule-overlay {{ position:absolute; top:10px; right:8px; width:74px; height:24px; border-radius:12px; border:1.5px dashed #f87171; background:rgba(248,113,113,.22); color:#fecaca; font-size:10px; display:flex; align-items:center; justify-content:center; pointer-events:none; }}
  .thumb-overlay {{ position:absolute; left:0; right:0; bottom:0; height:32%; border-top:1.5px dashed #38bdf8; background:linear-gradient(to top, rgba(56,189,248,.22), rgba(56,189,248,.04)); color:#bae6fd; font-size:11px; display:flex; align-items:flex-end; justify-content:center; padding-bottom:10px; pointer-events:none; }}
  body.hide-capsule .capsule-overlay {{ display:none; }}
  body.hide-thumb .thumb-overlay {{ display:none; }}
  .card-foot {{ display:flex; justify-content:center; }}
  .copy-btn {{ width:100%; background:#312822; }}
  .empty {{ padding:36px; text-align:center; color:var(--muted); border:1px dashed var(--border); border-radius:12px; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>定妆图 4 宫格验片台 · {html.escape(project_dir.name)}</h1>
    <div class="meta">先锁视觉天花板，再写第一行 UI 代码（缩放比例 0.7× 真实移动端视口）</div>
  </div>
  <div class="controls">
    <button id="btn390" class="active" onclick="setMode(false)">390×844 标准竖屏</button>
    <button id="btn320" onclick="setMode(true)">320×620 窄屏</button>
    <button id="btnCap" class="active" onclick="toggleCls('hide-capsule', this)">微信胶囊禁区</button>
    <button id="btnThumb" class="active" onclick="toggleCls('hide-thumb', this)">单手拇指热区</button>
  </div>
</header>
<div class="grid">{body_grid}</div>
<script>
function setMode(narrow) {{
  document.body.classList.toggle('narrow', narrow);
  document.getElementById('btn390').classList.toggle('active', !narrow);
  document.getElementById('btn320').classList.toggle('active', narrow);
}}
function toggleCls(cls, btn) {{
  const hidden = document.body.classList.toggle(cls);
  btn.classList.toggle('active', !hidden);
}}
document.querySelectorAll('.copy-btn').forEach((b) => {{
  b.addEventListener('click', async () => {{
    await navigator.clipboard.writeText(b.dataset.cmd);
    const old = b.textContent;
    b.textContent = '已复制锁定命令，粘贴到终端执行';
    setTimeout(() => (b.textContent = old), 1800);
  }});
}});
</script>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding="utf-8")
    return out_path


ARENA_STYLE = """
  :root { --bg:#11100f; --panel:#1c1917; --border:#332d28; --text:#f4eee6; --muted:#a89e92; --fw:390px; --fh:844px; --sc:0.72; }
  body.narrow { --fw:320px; --fh:620px; --sc:0.86; }
  * { box-sizing:border-box; }
  body { margin:0; padding:18px; background:var(--bg); color:var(--text); font:13px/1.45 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif; }
  header { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:10px; padding-bottom:12px; margin-bottom:16px; border-bottom:1px solid var(--border); }
  h1 { margin:0; font-size:18px; } h2 { margin:0; font-size:16px; }
  .controls { display:flex; gap:8px; flex-wrap:wrap; }
  button { background:#292420; color:var(--text); border:1px solid var(--border); border-radius:8px; padding:7px 12px; cursor:pointer; font-size:12px; }
  button.active { background:#d97736; border-color:#d97736; color:#11100f; font-weight:700; }
  button:disabled { opacity:.42; cursor:not-allowed; }
  .arena-grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(330px, 1fr)); gap:16px; align-items:start; }
  .col { background:var(--panel); border:1px solid var(--border); border-radius:14px; padding:12px; display:flex; flex-direction:column; gap:10px; }
  .col.pass { border-color:#22c55e66; } .col.fail { border-color:#ef444488; }
  .col-head { display:flex; justify-content:space-between; align-items:flex-start; gap:8px; }
  .meta { color:var(--muted); font-size:12px; }
  .strategy { font-size:12px; color:#e7d8c5; background:#26211d; padding:6px 8px; border-radius:8px; }
  .badge { font-size:11px; padding:3px 9px; border-radius:99px; font-weight:600; white-space:nowrap; }
  .badge.pass { background:#14532d; color:#86efac; } .badge.fail { background:#7f1d1d; color:#fca5a5; } .badge.pending { background:#78350f; color:#fcd34d; }
  .metrics { display:flex; flex-wrap:wrap; gap:6px; }
  .metrics span { background:#27221e; border:1px solid #3a332d; border-radius:6px; padding:2px 7px; font-size:11px; color:#d6ccc0; }
  .fail-list { margin:0; padding-left:18px; color:#fca5a5; font-size:12px; }
  .stage { display:flex; justify-content:center; padding:6px 0; }
  .phone-shell { position:relative; width:calc(var(--fw) * var(--sc)); height:calc(var(--fh) * var(--sc)); border-radius:24px; overflow:hidden; border:5px solid #312b26; background:#000; }
  .live-frame { width:var(--fw); height:var(--fh); border:0; transform:scale(var(--sc)); transform-origin:0 0; background:#fff; }
  .capsule-overlay { position:absolute; top:calc(12px * var(--sc)); right:calc(8px * var(--sc)); width:calc(96px * var(--sc)); height:calc(32px * var(--sc)); border-radius:16px; border:1.5px dashed #f87171; background:rgba(248,113,113,.24); color:#fecaca; font-size:10px; display:flex; align-items:center; justify-content:center; pointer-events:none; }
  body.hide-capsule .capsule-overlay { display:none; }
  .frames { display:grid; grid-template-columns:repeat(4, 1fr); gap:6px; }
  .frames figure { margin:0; background:#141210; border:1px solid var(--border); border-radius:6px; overflow:hidden; text-align:center; }
  .frames img { width:100%; height:96px; object-fit:cover; display:block; cursor:zoom-in; }
  .frames figcaption { font-size:10px; color:var(--muted); padding:2px 0; }
  .pick-btn { width:100%; padding:9px; font-weight:600; background:#1f4d31; border-color:#22c55e77; }
  .col.fail .pick-btn { background:#3b1f1f; border-color:#ef444455; }
  #lightbox { position:fixed; inset:0; background:rgba(0,0,0,.86); display:none; align-items:center; justify-content:center; z-index:99; }
  #lightbox img { max-width:92vw; max-height:92vh; border-radius:10px; }
"""

ARENA_SCRIPT = """
const host = 'localhost';
function bindFrames() {
  document.querySelectorAll('.live-frame').forEach((f) => {
    const p = f.dataset.port;
    const e = f.dataset.entry || 'index.html';
    f.src = 'http://' + host + ':' + p + '/' + e + '?arena_t=' + Date.now();
  });
}
function reloadAll() { bindFrames(); }
function setNarrow(n) {
  document.body.classList.toggle('narrow', n);
  document.getElementById('b390').classList.toggle('active', !n);
  document.getElementById('b320').classList.toggle('active', n);
}
function toggleCap(btn) {
  const h = document.body.classList.toggle('hide-capsule');
  btn.classList.toggle('active', !h);
}
function zoom(src) {
  document.getElementById('lb-img').src = src;
  document.getElementById('lightbox').style.display = 'flex';
}
document.querySelectorAll('.pick-btn').forEach((b) => {
  b.addEventListener('click', async () => {
    if (b.disabled) return;
    await navigator.clipboard.writeText(b.dataset.cmd);
    const old = b.textContent;
    b.textContent = '已复制晋级命令，粘贴到终端完成合入与清场';
    setTimeout(() => (b.textContent = old), 2000);
  });
});
bindFrames();
"""


def render_arena_board(
    project_dir: Path,
    run_dir: Path,
    state: dict[str, Any],
    workbench_script: Path,
) -> Path:
    out_path = run_dir / "arena-board.html"
    run_id = state["run_id"]
    entry = state.get("entry", "index.html")
    cols_html: list[str] = []

    for c in state.get("candidates", []):
        cid = c["name"]
        port = c["port"]
        branch = c["branch"]
        strategy = c.get("strategy", "")
        vf = run_dir / "verdicts" / cid / "verdict.json"
        verdict = json.loads(vf.read_text(encoding="utf-8")) if vf.is_file() else None

        if verdict is None:
            status_cls, status_lbl = "pending", "待裁判核验"
            metrics_html = '<div class="meta">尚未运行 <code>arena-verify</code></div>'
            fail_html = ""
            frames_html = '<div class="meta">运行 <code>arena-verify</code> 后自动生成 0/40/120/300ms 连帧</div>'
            pick_disabled = "disabled"
        elif verdict.get("pass"):
            status_cls, status_lbl = "pass", "REFEREE PASS"
            m = verdict.get("metrics", {})
            metrics_html = (
                f'<div class="metrics">'
                f'<span>资产 {m.get("total_assets_kb", 0)} KiB</span>'
                f'<span>真图 {m.get("loaded_imgs", 0)} / 画布 {m.get("non_blank_canvases", 0)}</span>'
                f'<span>报错 {m.get("console_errors", 0)}</span>'
                f'<span>回归 {m.get("tests_run", 0)}</span>'
                f'</div>'
            )
            fail_html = ""
            shots = verdict.get("screenshots", {})
            frames = []
            for lbl, key in [("0ms", "frame_0"), ("40ms", "frame_40"), ("120ms", "frame_120"), ("300ms", "frame_300")]:
                fn = shots.get(key)
                if fn:
                    frames.append(
                        f'<figure><img src="verdicts/{html.escape(cid)}/{html.escape(fn)}" onclick="zoom(this.src)" />'
                        f'<figcaption>{lbl}</figcaption></figure>'
                    )
            frames_html = f'<div class="frames">{"".join(frames)}</div>' if frames else ""
            pick_disabled = ""
        else:
            status_cls, status_lbl = "fail", "REFEREE FAIL（禁止晋级）"
            m = verdict.get("metrics", {})
            metrics_html = (
                f'<div class="metrics"><span>报错 {m.get("console_errors", 0)}</span>'
                f'<span>资产 {m.get("total_assets_kb", 0)} KiB</span></div>'
            )
            items = "".join(f"<li>{html.escape(err)}</li>" for err in verdict.get("failures", []))
            fail_html = f'<ul class="fail-list">{items}</ul>'
            v390 = verdict.get("screenshots", {}).get("view_390")
            frames_html = (
                f'<div class="frames"><figure><img src="verdicts/{html.escape(cid)}/{html.escape(v390)}" onclick="zoom(this.src)" />'
                f'<figcaption>失败现场</figcaption></figure></div>'
                if v390 else ""
            )
            pick_disabled = "disabled"

        pick_cmd = f'python3 "{workbench_script}" arena-pick "{project_dir}" --run "{run_id}" --winner "{cid}" --reason "5秒横评胜出"'
        cols_html.append(f"""
        <section class="col {status_cls}">
          <div class="col-head">
            <div>
              <h2>{html.escape(cid)}</h2>
              <div class="meta">分支 <code>{html.escape(branch)}</code> · 端口 <code>:{port}</code></div>
            </div>
            <span class="badge {status_cls}">{status_lbl}</span>
          </div>
          {f'<div class="strategy">{html.escape(strategy)}</div>' if strategy else ''}
          {metrics_html}
          {fail_html}
          <div class="stage">
            <div class="phone-shell">
              <iframe class="live-frame" data-port="{port}" data-entry="{html.escape(entry)}" title="{html.escape(cid)}"></iframe>
              <div class="capsule-overlay">微信胶囊禁区</div>
            </div>
          </div>
          {frames_html}
          <div class="col-foot">
            <button class="pick-btn" {pick_disabled} data-cmd="{html.escape(pick_cmd)}">
              {'复制晋级此分支命令' if not pick_disabled else '未通过裁判，物理阻断晋级'}
            </button>
          </div>
        </section>""")

    doc = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>5 秒三机并排横评看板 · {html.escape(project_dir.name)} ({html.escape(run_id)})</title>
<style>{ARENA_STYLE}</style>
</head>
<body>
<header>
  <div>
    <h1>5 秒三机并排横评看板 · {html.escape(project_dir.name)}</h1>
    <div class="meta">Run: <code>{html.escape(run_id)}</code> · 基线提交: <code>{html.escape(state.get('base_commit', '')[:8])}</code> · 三台独立端口实机直连，点击即玩</div>
  </div>
  <div class="controls">
    <button id="b390" class="active" onclick="setNarrow(false)">390×844 标准竖屏</button>
    <button id="b320" onclick="setNarrow(true)">320×620 窄屏</button>
    <button id="bCap" class="active" onclick="toggleCap(this)">微信胶囊禁区</button>
    <button onclick="reloadAll()">刷新全部实机</button>
  </div>
</header>
<main class="arena-grid">{"".join(cols_html)}</main>
<div id="lightbox" onclick="this.style.display='none'"><img id="lb-img" alt="zoom" /></div>
<script>{ARENA_SCRIPT}</script>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding="utf-8")
    return out_path
