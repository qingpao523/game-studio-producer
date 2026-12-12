#!/usr/bin/env python3
"""Quality-First Arena Workbench (v3.0) for game-studio-producer.

Zero homemade snapshots/whitelists/regex. Built purely on:
  1. Visual Anchor 4-Up Review Board (anchor-board.html)
  2. Native git worktree 3-Way Parallel Arena with independent ports (4101/4102/4103)
  3. 3-Phone Side-by-Side 5-Second Live Comparison Board (arena-board.html)
  4. Independent Runtime Referee (referee.mjs via local headless Chrome CDP)
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import signal
import socket
import struct
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from boards import render_anchor_board, render_arena_board

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
TEMPLATES_DIR = SKILL_ROOT / "templates"
REFEREE_SCRIPT = SCRIPT_DIR / "referee.mjs"
BIND_ADDR = "127.0.0.1"
RASTER_EXTS = {".png", ".jpg", ".jpeg", ".webp"}

DEFAULT_STRATEGIES = {
    "cand-a": "A · 极致还原派（1:1 对照定妆图质感 + 稳健物理阻尼）",
    "cand-b": "B · 爽感表现派（强化前摇/爆点/微粒子 + 音画咬合）",
    "cand-c": "C · 交互解法派（异构探索：更顺手的单手手势与节奏反馈方案）",
}


def _now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


def _slug(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._-]+", "-", text.strip()).strip("-") or "run"


def _find_node() -> str:
    found = shutil.which("node") or next(
        (c for c in ("/opt/homebrew/bin/node", "/usr/local/bin/node") if Path(c).is_file()), None
    )
    if not found:
        raise RuntimeError("未找到 node 可执行文件（需要 Node 22+ 支持原生 WebSocket）")
    return found


def _git(cwd: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True)
    if check and proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} 失败:\n{proc.stderr.strip() or proc.stdout.strip()}")
    return proc


def _inspect_image(path: Path) -> tuple[bool, str, tuple[int, int] | None]:
    try:
        head = path.read_bytes()[:64]
    except Exception as exc:
        return False, str(exc), None
    if len(head) < 12:
        return False, "图片过小", None
    if head[:8] == b"\x89PNG\r\n\x1a\n" and len(head) >= 24:
        w, h = struct.unpack(">II", head[16:24])
        return True, "PNG", (w, h)
    if head[:2] == b"\xff\xd8":
        data = path.read_bytes()
        idx = 2
        while idx + 9 < len(data):
            if data[idx] != 0xFF:
                idx += 1
                continue
            m = data[idx + 1]
            if m in (0xC0, 0xC1, 0xC2, 0xC3):
                h, w = struct.unpack(">HH", data[idx + 5 : idx + 9])
                return True, "JPEG", (w, h)
            if m in (0xD8, 0xD9, 0x01) or 0xD0 <= m <= 0xD7:
                idx += 2
                continue
            if idx + 4 > len(data):
                break
            seg = struct.unpack(">H", data[idx + 2 : idx + 4])[0]
            if seg < 2:
                break
            idx += 2 + seg
        return True, "JPEG", None
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return True, "WEBP", None
    return False, "非合法 PNG/JPEG/WebP 图片", None


def _is_port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.25)
        return s.connect_ex((BIND_ADDR, port)) == 0


def _pick_free_port(preferred: int) -> int:
    for p in range(preferred, preferred + 50):
        if not _is_port_open(p):
            return p
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((BIND_ADDR, 0))
        return int(s.getsockname()[1])


def _start_http_server(directory: Path, port: int, log_file: Path) -> int:
    log_file.parent.mkdir(parents=True, exist_ok=True)
    lf = log_file.open("ab")
    proc = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind", BIND_ADDR, "--directory", str(directory)],
        stdout=lf,
        stderr=lf,
        start_new_session=True,
    )
    for _ in range(30):
        if _is_port_open(port):
            return proc.pid
        time.sleep(0.1)
    raise RuntimeError(f"静态服务启动超时: port={port}, dir={directory}")


def _stop_pid(pid: int | None) -> None:
    if not pid:
        return
    try:
        os.killpg(pid, signal.SIGTERM)
    except Exception:
        try:
            os.kill(pid, signal.SIGTERM)
        except Exception:
            pass


def _resolve_run_dir(project_dir: Path, run_id: str | None) -> Path:
    runs_root = project_dir / ".arena" / "runs"
    if run_id:
        rd = runs_root / run_id
        if not rd.is_dir():
            raise RuntimeError(f"未找到 Arena Run: {run_id}")
        return rd
    latest = project_dir / ".arena" / "latest_run"
    if latest.is_file():
        rid = latest.read_text(encoding="utf-8").strip()
        rd = runs_root / rid
        if rd.is_dir():
            return rd
    raise RuntimeError("未找到活跃 Arena Run，请先执行 `arena-start` 或传入 `--run`。")


def _run_referee(target_dir: Path, url: str, out_dir: Path, budget_mb: float, locked_verify_dir: Path) -> tuple[bool, dict[str, Any]]:
    node_bin = _find_node()
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        node_bin,
        str(REFEREE_SCRIPT),
        "--dir", str(target_dir),
        "--url", url,
        "--out", str(out_dir),
        "--budget-mb", str(budget_mb),
        "--locked-verify-dir", str(locked_verify_dir),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if proc.stdout.strip():
        print(proc.stdout.strip())
    if proc.stderr.strip():
        print(proc.stderr.strip(), file=sys.stderr)
    vf = out_dir / "verdict.json"
    verdict = json.loads(vf.read_text(encoding="utf-8")) if vf.is_file() else {"pass": False, "failures": ["裁判未生成 verdict.json"]}
    return proc.returncode == 0 and bool(verdict.get("pass")), verdict


def cmd_init(args: argparse.Namespace) -> int:
    proj = Path(args.project_dir).expanduser().resolve()
    for sub in ["anchors/candidates", "spec", "engine", "assets", "verify", "tests"]:
        (proj / sub).mkdir(parents=True, exist_ok=True)

    agents_path = proj / "AGENTS.md"
    if not agents_path.exists():
        tmpl = (TEMPLATES_DIR / "AGENTS.game.template.md").read_text(encoding="utf-8")
        agents_path.write_text(tmpl.replace("{{GAME_NAME}}", args.name), encoding="utf-8")

    gi = proj / ".gitignore"
    gi_lines = gi.read_text(encoding="utf-8").splitlines() if gi.is_file() else []
    for entry in [".arena/", ".DS_Store", "node_modules/"]:
        if entry not in gi_lines:
            gi_lines.append(entry)
    gi.write_text("\n".join(gi_lines).strip() + "\n", encoding="utf-8")

    if not (proj / ".git").exists():
        _git(proj, "init")
        print(f"[OK] 已初始化 Git 仓库: {proj}")
    print(f"[OK] 已按质量优先架构 v3.0 初始化项目: {proj}")
    print("  1) 将 2~4 张定妆图放入 anchors/candidates/ -> 运行 anchor-board")
    print("  2) 锁死 anchors/master_visual.png 后开发 10 秒核心切片并提交 Git 基线")
    print("  3) 重大升级时运行 arena-start 开 3 路 git worktree 真并行")
    return 0


def _scan_anchor_candidates(proj: Path) -> list[dict[str, Any]]:
    cand_dir = proj / "anchors" / "candidates"
    cand_dir.mkdir(parents=True, exist_ok=True)
    items = []
    for p in sorted(cand_dir.iterdir()):
        if not p.is_file() or p.suffix.lower() not in RASTER_EXTS:
            continue
        ok, fmt, dims = _inspect_image(p)
        if not ok:
            continue
        items.append({
            "name": p.name,
            "rel": f"anchors/candidates/{p.name}",
            "format": fmt,
            "dimensions": f"{dims[0]}x{dims[1]}" if dims else "unknown",
            "kb": p.stat().st_size / 1024.0,
        })
    return items


def cmd_anchor_board(args: argparse.Namespace) -> int:
    proj = Path(args.project_dir).expanduser().resolve()
    cands = _scan_anchor_candidates(proj)
    meta_p = proj / "anchors" / "master_meta.json"
    master_info = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.is_file() else None
    out = render_anchor_board(proj, cands, Path(__file__).resolve(), master_info)
    print(f"[PASS] 已生成定妆图 4 宫格验片台 ({len(cands)} 张候选): {out}")
    return 0


def cmd_lock_anchor(args: argparse.Namespace) -> int:
    proj = Path(args.project_dir).expanduser().resolve()
    src = Path(args.src)
    if not src.is_absolute():
        src = (proj / src).resolve()
    if not src.is_file():
        print(f"[BLOCKED] 定妆图不存在: {args.src}", file=sys.stderr)
        return 1
    ok, fmt, dims = _inspect_image(src)
    if not ok or src.stat().st_size < 1024 or (dims and (dims[0] < 256 or dims[1] < 256)):
        print(f"[BLOCKED] 定妆图校验不通过: fmt={fmt}, dims={dims}, size={src.stat().st_size}", file=sys.stderr)
        return 1

    dst = proj / "anchors" / "master_visual.png"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    rel_src = str(src.relative_to(proj)).replace("\\", "/") if str(src).startswith(str(proj)) else str(src)
    meta = {
        "locked_at": _now_iso(),
        "source": rel_src,
        "format": fmt,
        "dimensions": f"{dims[0]}x{dims[1]}" if dims else "unknown",
        "note": args.note or "人类已拍板锁定主视觉定妆图",
    }
    (proj / "anchors" / "master_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    render_anchor_board(proj, _scan_anchor_candidates(proj), Path(__file__).resolve(), meta)
    print(f"[PASS] 已锁定视觉唯一真值: anchors/master_visual.png ({fmt}, {meta['dimensions']})")
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    proj = Path(args.project_dir).expanduser().resolve()
    port = _pick_free_port(4301)
    log_f = proj / ".arena" / "verify-http.log"
    pid = _start_http_server(proj, port, log_f)
    try:
        url = f"http://localhost:{port}/{args.entry}"
        ok, _ = _run_referee(proj, url, proj / ".arena" / "last-verify", args.budget_mb, proj / "verify")
        return 0 if ok else 1
    finally:
        _stop_pid(pid)


def cmd_arena_start(args: argparse.Namespace) -> int:
    proj = Path(args.project_dir).expanduser().resolve()
    if not (proj / ".git").exists():
        print("[BLOCKED] 项目不是 Git 仓库，请先 git init 并提交一个基线 commit。", file=sys.stderr)
        return 1
    head_proc = _git(proj, "rev-parse", "HEAD", check=False)
    if head_proc.returncode != 0:
        print("[BLOCKED] 当前仓库尚无 commit，请先提交基线版本后再开启 3 路并行 Arena。", file=sys.stderr)
        return 1
    base_commit = head_proc.stdout.strip()
    dirty = _git(proj, "status", "--porcelain").stdout.strip()
    if dirty and not args.allow_dirty:
        print("[BLOCKED] 主工作区存在未提交改动，为防三路分支漂移，请先 git commit 再开启 arena-start。", file=sys.stderr)
        return 1

    run_id = _slug(args.run) if args.run else datetime.datetime.now().strftime("run-%Y%m%d-%H%M%S")
    run_dir = proj / ".arena" / "runs" / run_id
    if run_dir.exists():
        print(f"[BLOCKED] Arena Run 已存在: {run_id}", file=sys.stderr)
        return 1

    cand_names = [_slug(x) for x in args.candidates.split(",") if x.strip()]
    if len(cand_names) < 2:
        print("[BLOCKED] 至少需要 2 个并行候选（默认 cand-a,cand-b,cand-c）。", file=sys.stderr)
        return 1

    candidates: list[dict[str, Any]] = []
    next_port = args.base_port
    for cid in cand_names:
        wt_dir = run_dir / "worktrees" / cid
        wt_dir.parent.mkdir(parents=True, exist_ok=True)
        branch = f"arena/{run_id}/{cid}"
        _git(proj, "worktree", "add", "-b", branch, str(wt_dir), base_commit)
        port = _pick_free_port(next_port)
        next_port = port + 1
        pid = _start_http_server(wt_dir, port, run_dir / "logs" / f"{cid}.log")
        candidates.append({
            "name": cid,
            "branch": branch,
            "worktree": str(wt_dir),
            "port": port,
            "pid": pid,
            "strategy": DEFAULT_STRATEGIES.get(cid, f"独立并行候选 {cid}"),
        })

    state = {
        "schema_version": "3.0",
        "run_id": run_id,
        "created_at": _now_iso(),
        "base_commit": base_commit,
        "entry": args.entry,
        "candidates": candidates,
    }
    (run_dir / "state.json").write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (proj / ".arena" / "latest_run").write_text(run_id + "\n", encoding="utf-8")
    board = render_arena_board(proj, run_dir, state, Path(__file__).resolve())

    print(f"[PASS] 已开启 {len(candidates)} 路原生 Git Worktree 真并行 Arena ({run_id})：")
    for c in candidates:
        print(f"  - {c['name']}: port=:{c['port']} | branch={c['branch']} | worktree={c['worktree']}")
    print(f"5 秒三机横评看板: {board}")
    return 0


def _cleanup_run_worktrees(proj: Path, state: dict[str, Any]) -> None:
    for c in state.get("candidates", []):
        _stop_pid(c.get("pid"))
        wt = Path(c["worktree"])
        if wt.exists():
            _git(proj, "worktree", "remove", "--force", str(wt), check=False)
        _git(proj, "branch", "-D", c["branch"], check=False)
    _git(proj, "worktree", "prune", check=False)


def cmd_arena_verify(args: argparse.Namespace) -> int:
    proj = Path(args.project_dir).expanduser().resolve()
    run_dir = _resolve_run_dir(proj, args.run)
    state_p = run_dir / "state.json"
    state = json.loads(state_p.read_text(encoding="utf-8"))
    entry = state.get("entry", "index.html")
    passed_names, failed_names = [], []

    for c in state.get("candidates", []):
        cid = c["name"]
        wt = Path(c["worktree"])
        if not wt.is_dir():
            continue
        if not _is_port_open(int(c["port"])):
            c["pid"] = _start_http_server(wt, int(c["port"]), run_dir / "logs" / f"{cid}.log")
        head_sha = _git(wt, "rev-parse", "HEAD").stdout.strip()
        dirty = bool(_git(wt, "status", "--porcelain").stdout.strip())
        url = f"http://localhost:{c['port']}/{entry}"
        print(f"\n--- 独立裁判核验 [{cid}] ({url}) ---")
        ok, _ = _run_referee(wt, url, run_dir / "verdicts" / cid, args.budget_mb, proj / "verify")
        c["verified_head"] = head_sha
        c["verified_dirty"] = dirty
        c["referee_pass"] = ok
        (passed_names if ok else failed_names).append(cid)

    state["last_verified_at"] = _now_iso()
    state_p.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    board = render_arena_board(proj, run_dir, state, Path(__file__).resolve())
    print(f"\n=== Arena 裁判汇总 ({state['run_id']}) ===")
    print(f"通过: {passed_names or '(无)'} | 拦截: {failed_names or '(无)'}")
    print(f"5 秒横评看板: {board}")
    return 0 if passed_names else 1


def cmd_arena_pick(args: argparse.Namespace) -> int:
    proj = Path(args.project_dir).expanduser().resolve()
    run_dir = _resolve_run_dir(proj, args.run)
    state_p = run_dir / "state.json"
    state = json.loads(state_p.read_text(encoding="utf-8"))
    winner_id = _slug(args.winner)
    winner = next((c for c in state.get("candidates", []) if c["name"] == winner_id), None)
    if not winner:
        print(f"[BLOCKED] 候选 `{winner_id}` 不存在。", file=sys.stderr)
        return 1

    vf = run_dir / "verdicts" / winner_id / "verdict.json"
    if not vf.is_file():
        print(f"[BLOCKED] `{winner_id}` 尚未运行 arena-verify，禁止晋级。", file=sys.stderr)
        return 1
    verdict = json.loads(vf.read_text(encoding="utf-8"))
    if not verdict.get("pass"):
        print(f"[BLOCKED] `{winner_id}` 未通过独立裁判（REFEREE FAIL），物理禁止晋级！", file=sys.stderr)
        for f in verdict.get("failures", []):
            print(f"  - {f}", file=sys.stderr)
        return 1

    wt = Path(winner["worktree"])
    if _git(wt, "status", "--porcelain").stdout.strip():
        print(f"[BLOCKED] 胜出分支 `{winner_id}` 有未提交改动，请先 git commit 并重跑 arena-verify。", file=sys.stderr)
        return 1
    curr_wt_head = _git(wt, "rev-parse", "HEAD").stdout.strip()
    if winner.get("verified_head") and curr_wt_head != winner["verified_head"]:
        print(f"[BLOCKED] `{winner_id}` 核验后有新提交，请重跑 arena-verify。", file=sys.stderr)
        return 1
    if _git(proj, "status", "--porcelain").stdout.strip():
        print("[BLOCKED] 主工作区有未提交改动，请先提交或清理。", file=sys.stderr)
        return 1

    pre_merge_head = _git(proj, "rev-parse", "HEAD").stdout.strip()
    merge_proc = _git(proj, "merge", "--no-ff", winner["branch"], "-m", f"arena({state['run_id']}): promote {winner_id} - {args.reason}", check=False)
    if merge_proc.returncode != 0:
        _git(proj, "merge", "--abort", check=False)
        print(f"[BLOCKED] 合并冲突，已中止:\n{merge_proc.stderr.strip() or merge_proc.stdout.strip()}", file=sys.stderr)
        return 1

    port = _pick_free_port(4311)
    pid = _start_http_server(proj, port, run_dir / "logs" / "post-merge.log")
    try:
        url = f"http://localhost:{port}/{state.get('entry', 'index.html')}"
        print(f"\n--- 合入主干后二次终验 ({url}) ---")
        ok, _ = _run_referee(proj, url, run_dir / "verdicts" / "_post_merge", args.budget_mb, proj / "verify")
    finally:
        _stop_pid(pid)

    if not ok:
        _git(proj, "reset", "--hard", pre_merge_head)
        print("[BLOCKED] 合入主干后二次终验失败！已自动 git reset --hard 回滚。", file=sys.stderr)
        return 1

    losers = [c["name"] for c in state.get("candidates", []) if c["name"] != winner_id]
    (run_dir / "decision.md").write_text(
        f"# Arena Decision · {state['run_id']}\n\n- Time: {_now_iso()}\n- Winner: `{winner_id}` (`{curr_wt_head[:8]}`)\n"
        f"- Reason: {args.reason}\n- Discarded: {', '.join(losers) or '(none)'}\n",
        encoding="utf-8",
    )
    state.update({"winner": winner_id, "reason": args.reason, "closed_at": _now_iso()})
    state_p.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _cleanup_run_worktrees(proj, state)
    print(f"\n[PASS] `{winner_id}` 已合入主干并通过二次终验！全部 worktree 与服务已自动清场。")
    return 0



def cmd_grab_cache(args: argparse.Namespace) -> int:
    import hashlib
    proj = Path(args.project_dir).expanduser().resolve()
    cache_dir = (
        Path(args.cache_dir).expanduser().resolve()
        if args.cache_dir
        else Path.home() / "Library" / "Caches" / "com.google.GeminiMacOS" / "fsCachedData"
    )
    if not cache_dir.is_dir():
        print(f"[BLOCKED] 未找到图片缓存目录: {cache_dir}（可通过 --cache-dir 指定）", file=sys.stderr)
        return 1

    out_dir = proj / args.out
    out_dir.mkdir(parents=True, exist_ok=True)
    cutoff = time.time() - args.hours * 3600.0
    seen: set[str] = set()
    saved: list[tuple[Path, str, str, float]] = []

    files = sorted(cache_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True)
    for p in files:
        if not p.is_file():
            continue
        st = p.stat()
        if st.st_mtime < cutoff or st.st_size < 15_000:
            continue
        ok, fmt, dims = _inspect_image(p)
        if not ok:
            continue
        if dims and max(dims) < args.min_dim:
            continue
        h = hashlib.sha256(p.read_bytes()).hexdigest()[:10]
        if h in seen:
            continue
        seen.add(h)
        ext = ".jpg" if fmt == "JPEG" else (".webp" if fmt == "WEBP" else ".png")
        dim_tag = f"{dims[0]}x{dims[1]}" if dims else "img"
        dst = out_dir / f"gemini_{len(saved)+1:02d}_{dim_tag}_{h}{ext}"
        shutil.copy2(p, dst)
        saved.append((dst, fmt, dim_tag, st.st_size / 1024.0))
        if len(saved) >= args.limit:
            break

    print(f"[PASS] 已从缓存目录自动抓取 {len(saved)} 张最新生图 -> {out_dir}")
    for dst, fmt, dim_tag, kb in saved:
        print(f"  - {dst.name} ({fmt} {dim_tag}, {kb:.1f} KiB)")
    return 0

def cmd_arena_clean(args: argparse.Namespace) -> int:
    proj = Path(args.project_dir).expanduser().resolve()
    run_dir = _resolve_run_dir(proj, args.run)
    state_p = run_dir / "state.json"
    state = json.loads(state_p.read_text(encoding="utf-8"))
    _cleanup_run_worktrees(proj, state)
    state.update({"closed_at": _now_iso(), "reason": args.reason or "全部候选弃用，清理现场"})
    state_p.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] 已停止服务并清理 Arena ({state['run_id']}) 的全部 worktree 与分支。")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="game-studio-producer v3.0 质量优先竞技场工作台")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("project_dir")
    p_init.add_argument("--name", required=True)
    p_init.set_defaults(func=cmd_init)

    p_ab = sub.add_parser("anchor-board")
    p_ab.add_argument("project_dir")
    p_ab.set_defaults(func=cmd_anchor_board)

    p_la = sub.add_parser("lock-anchor")
    p_la.add_argument("project_dir")
    p_la.add_argument("--src", required=True)
    p_la.add_argument("--note", default="")
    p_la.set_defaults(func=cmd_lock_anchor)

    p_v = sub.add_parser("verify")
    p_v.add_argument("project_dir")
    p_v.add_argument("--entry", default="index.html")
    p_v.add_argument("--budget-mb", type=float, default=4.0)
    p_v.set_defaults(func=cmd_verify)

    p_as = sub.add_parser("arena-start")
    p_as.add_argument("project_dir")
    p_as.add_argument("--run", default="")
    p_as.add_argument("--candidates", default="cand-a,cand-b,cand-c")
    p_as.add_argument("--base-port", type=int, default=4101)
    p_as.add_argument("--entry", default="index.html")
    p_as.add_argument("--allow-dirty", action="store_true")
    p_as.set_defaults(func=cmd_arena_start)

    p_av = sub.add_parser("arena-verify")
    p_av.add_argument("project_dir")
    p_av.add_argument("--run", default="")
    p_av.add_argument("--budget-mb", type=float, default=4.0)
    p_av.set_defaults(func=cmd_arena_verify)

    p_ap = sub.add_parser("arena-pick")
    p_ap.add_argument("project_dir")
    p_ap.add_argument("--winner", required=True)
    p_ap.add_argument("--reason", required=True)
    p_ap.add_argument("--run", default="")
    p_ap.add_argument("--budget-mb", type=float, default=4.0)
    p_ap.set_defaults(func=cmd_arena_pick)

    p_gc = sub.add_parser("grab-cache")
    p_gc.add_argument("project_dir")
    p_gc.add_argument("--cache-dir", default="", help="可选：自定义图片缓存目录（默认使用 macOS Gemini 客户端缓存）")
    p_gc.add_argument("--hours", type=float, default=6.0)
    p_gc.add_argument("--limit", type=int, default=12)
    p_gc.add_argument("--min-dim", type=int, default=200)
    p_gc.add_argument("--out", default="raw_art/cache_grab")
    p_gc.set_defaults(func=cmd_grab_cache)

    p_ac = sub.add_parser("arena-clean")
    p_ac.add_argument("project_dir")
    p_ac.add_argument("--run", default="")
    p_ac.add_argument("--reason", default="")
    p_ac.set_defaults(func=cmd_arena_clean)

    args = p.parse_args()
    return args.func(args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)
