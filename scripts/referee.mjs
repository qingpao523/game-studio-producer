#!/usr/bin/env node
// Independent Runtime Referee (v3.0) — zero external npm dependencies.
// Lives outside candidate worktrees so coding agents cannot weaken assertions.

import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import net from 'node:net';
import { spawn, spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SPEC_AUDIT =
  process.env.SPEC_AUDIT_SCRIPT ||
  path.resolve(__dirname, '..', '..', 'spec-driven-game', 'scripts', 'audit_spec_layer.mjs');
const RASTER_EXTS = new Set(['.png', '.jpg', '.jpeg', '.webp']);
const ASSET_EXTS = new Set([...RASTER_EXTS, '.svg', '.wav', '.mp3', '.ogg', '.m4a']);
const LOCAL_HOST = '127.0.0.1';

function parseArgs(argv) {
  const out = { budgetMb: 4.0, dir: '.', url: '', outDir: '', lockedVerifyDir: '' };
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i];
    if (k === '--dir') out.dir = argv[++i];
    else if (k === '--url') out.url = argv[++i];
    else if (k === '--out') out.outDir = argv[++i];
    else if (k === '--budget-mb') out.budgetMb = parseFloat(argv[++i]);
    else if (k === '--locked-verify-dir') out.lockedVerifyDir = argv[++i];
  }
  return out;
}

function findChromeBinary() {
  if (process.env.CHROME_BIN && fs.existsSync(process.env.CHROME_BIN)) {
    return process.env.CHROME_BIN;
  }
  const pathCmds = ['chrome-headless-shell', 'google-chrome', 'chromium', 'chromium-browser'];
  for (const cmd of pathCmds) {
    const res = spawnSync(process.platform === 'win32' ? 'where' : 'which', [cmd], { encoding: 'utf-8' });
    if (res.status === 0 && res.stdout) {
      const first = res.stdout.trim().split(/\r?\n/)[0];
      if (first && fs.existsSync(first)) return first;
    }
  }
  const candidates = [
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    '/usr/bin/google-chrome',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
  ];
  return candidates.find((c) => fs.existsSync(c)) || null;
}

function getFreePort() {
  return new Promise((resolve, reject) => {
    const srv = net.createServer();
    srv.listen(0, LOCAL_HOST, () => {
      const port = srv.address().port;
      srv.close(() => resolve(port));
    });
    srv.on('error', reject);
  });
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

class CDPClient {
  constructor(wsUrl) {
    this.wsUrl = wsUrl;
    this.id = 0;
    this.pending = new Map();
    this.listeners = new Map();
  }
  async connect() {
    this.ws = new WebSocket(this.wsUrl);
    await new Promise((resolve, reject) => {
      this.ws.addEventListener('open', resolve, { once: true });
      this.ws.addEventListener('error', reject, { once: true });
    });
    this.ws.addEventListener('message', (ev) => {
      const msg = JSON.parse(String(ev.data));
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message || JSON.stringify(msg.error)));
        else resolve(msg.result);
      } else if (msg.method) {
        for (const fn of (this.listeners.get(msg.method) || [])) fn(msg.params);
      }
    });
  }
  on(method, fn) {
    if (!this.listeners.has(method)) this.listeners.set(method, []);
    this.listeners.get(method).push(fn);
  }
  send(method, params = {}) {
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        if (this.pending.has(id)) {
          this.pending.delete(id);
          reject(new Error(`CDP timeout: ${method}`));
        }
      }, 15000);
      this.pending.set(id, {
        resolve: (v) => { clearTimeout(timer); resolve(v); },
        reject: (e) => { clearTimeout(timer); reject(e); },
      });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  close() {
    try { this.ws?.close(); } catch {}
  }
}

async function waitForDebuggerTarget(port, timeoutMs = 10000) {
  const deadline = Date.now() + timeoutMs;
  const listUrl = ['http:', '', `${LOCAL_HOST}:${port}`, 'json', 'list'].join('/');
  while (Date.now() < deadline) {
    try {
      const res = await fetch(listUrl);
      if (res.ok) {
        const list = await res.json();
        const page = list.find((t) => t.type === 'page' && t.webSocketDebuggerUrl);
        if (page) return page.webSocketDebuggerUrl;
      }
    } catch {}
    await sleep(120);
  }
  throw new Error('Timed out waiting for headless Chrome CDP target');
}

function walkFiles(dir, ignore = new Set(['.git', '.arena', 'node_modules', 'raw_art', 'dist'])) {
  const out = [];
  if (!fs.existsSync(dir)) return out;
  for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
    if (ignore.has(ent.name) || ent.name === '.DS_Store') continue;
    const fp = path.join(dir, ent.name);
    if (ent.isDirectory()) out.push(...walkFiles(fp, ignore));
    else out.push(fp);
  }
  return out;
}

async function runBrowserAudit(url, outDir) {
  const chromeBin = findChromeBinary();
  if (!chromeBin) {
    return { ok: false, errors: ['未找到 chrome-headless-shell 或 Chrome 可执行文件'], screenshots: {} };
  }
  const dbgPort = await getFreePort();
  const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'referee-cdp-'));
  const proc = spawn(
    chromeBin,
    [
      `--remote-debugging-port=${dbgPort}`,
      `--user-data-dir=${userDataDir}`,
      '--headless=new',
      '--no-sandbox',
      '--disable-gpu',
      '--disable-dev-shm-usage',
      '--window-size=390,844',
      'about:blank',
    ],
    { stdio: 'ignore' }
  );

  const consoleErrors = [];
  const networkFailures = [];
  const screenshots = {};
  let cdp = null;

  try {
    const wsUrl = await waitForDebuggerTarget(dbgPort);
    cdp = new CDPClient(wsUrl);
    await cdp.connect();
    await cdp.send('Page.enable');
    await cdp.send('Runtime.enable');
    await cdp.send('Network.enable');
    await cdp.send('Log.enable');

    cdp.on('Runtime.exceptionThrown', (p) => {
      consoleErrors.push(p?.exceptionDetails?.exception?.description || p?.exceptionDetails?.text || 'Runtime exception');
    });
    cdp.on('Runtime.consoleAPICalled', (p) => {
      if (p.type === 'error') {
        consoleErrors.push((p.args || []).map((a) => a.value ?? a.description ?? '').join(' ') || 'console.error');
      }
    });
    cdp.on('Log.entryAdded', (p) => {
      if (p?.entry?.level === 'error' && !String(p.entry.url || '').includes('favicon.ico')) {
        consoleErrors.push(p.entry.text || 'Log error');
      }
    });
    cdp.on('Network.loadingFailed', (p) => {
      if (!String(p.errorText || '').includes('ABORTED') && !String(p.type || '').includes('Favicon')) {
        networkFailures.push(`${p.type || 'req'}: ${p.errorText || 'failed'}`);
      }
    });

    const setViewport = (width, height) =>
      cdp.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 2, mobile: true });
    const snap = async (filename) => {
      const res = await cdp.send('Page.captureScreenshot', { format: 'png' });
      fs.writeFileSync(path.join(outDir, filename), Buffer.from(res.data, 'base64'));
      return filename;
    };
    const evalJson = async (expression) => {
      const res = await cdp.send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
      if (res.exceptionDetails) throw new Error(res.exceptionDetails.text || 'Eval error');
      return res.result?.value;
    };

    await setViewport(390, 844);
    await cdp.send('Page.navigate', { url });
    await sleep(700);
    screenshots.view_390 = await snap('view_390x844.png');

    const dom390 = await evalJson(`(() => {
      const imgs = Array.from(document.querySelectorAll('img'));
      const loadedImgs = imgs.filter((i) => i.complete && i.naturalWidth > 0).length;
      const brokenImgs = imgs.filter((i) => !i.complete || i.naturalWidth === 0).map((i) => i.getAttribute('src') || 'img');
      const cssBgUrls = Array.from(document.querySelectorAll('*')).filter((el) => {
        const bg = getComputedStyle(el).backgroundImage;
        return bg && bg !== 'none' && bg.includes('url(');
      }).length;
      const canvases = Array.from(document.querySelectorAll('canvas'));
      let nonBlankCanvases = 0;
      for (const c of canvases) {
        if (c.width > 0 && c.height > 0) {
          try {
            const ctx = c.getContext('2d');
            if (ctx) {
              const d = ctx.getImageData(0, 0, Math.min(c.width, 160), Math.min(c.height, 160)).data;
              let first = null, varied = false;
              for (let i = 0; i < d.length; i += 16) {
                const key = (d[i] << 16) | (d[i + 1] << 8) | d[i + 2];
                if (first === null) first = key;
                else if (key !== first) { varied = true; break; }
              }
              if (varied) nonBlankCanvases++;
            } else nonBlankCanvases++;
          } catch { nonBlankCanvases++; }
        }
      }
      const clickables = Array.from(document.querySelectorAll('button, [role="button"], a, .btn, [data-action]'));
      const capsuleHits = [];
      const utilityRe = /静音|声效|音效|设置|重开|mute|sound|audio|setting|reset/i;
      let explicitTap = null;
      let fallbackTap = null;
      for (const el of clickables) {
        if (el.disabled) continue;
        const r = el.getBoundingClientRect();
        if (r.width < 4 || r.height < 4) continue;
        const st = getComputedStyle(el);
        if (st.visibility === 'hidden' || st.display === 'none' || parseFloat(st.opacity) === 0) continue;
        const label = (el.textContent || el.id || el.className || 'btn').trim();
        if (r.right > window.innerWidth - 108 && r.top < 84) {
          capsuleHits.push(label.slice(0, 24));
        }
        if (r.top >= 84 && r.bottom <= window.innerHeight) {
          const pt = { x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2), label: label.slice(0, 24) };
          if (!explicitTap && el.hasAttribute('data-action')) explicitTap = pt;
          if (!fallbackTap && !utilityRe.test(label) && r.top > 180) fallbackTap = pt;
        }
      }
      let primaryTap = explicitTap || fallbackTap;
      if (!primaryTap && canvases[0]) {
        const r = canvases[0].getBoundingClientRect();
        if (r.width > 10 && r.height > 10) primaryTap = { x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2), label: 'canvas' };
      }
      const bigCodeSvgs = Array.from(document.querySelectorAll('svg')).filter((el) => {
        const cls = String(el.getAttribute('class') || '');
        if (/ring|progress|spinner|icon|hud/i.test(cls)) return false;
        const r = el.getBoundingClientRect();
        const st = getComputedStyle(el);
        if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) === 0) return false;
        return r.width >= 90 && r.height >= 90;
      }).length;
      return {
        overflowX: document.documentElement.scrollWidth > window.innerWidth + 2,
        scrollWidth: document.documentElement.scrollWidth,
        innerWidth: window.innerWidth,
        loadedImgs, brokenImgs, cssBgUrls,
        canvasCount: canvases.length, nonBlankCanvases, capsuleHits, primaryTap, bigCodeSvgs,
      };
    })()`);

    screenshots.frame_0 = await snap('frame_0ms.png');
    const tap = dom390.primaryTap || { x: 195, y: 520, label: 'center' };
    await cdp.send('Input.dispatchMouseEvent', { type: 'mousePressed', x: tap.x, y: tap.y, button: 'left', clickCount: 1 });
    await sleep(30);
    await cdp.send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: tap.x, y: tap.y, button: 'left', clickCount: 1 });
    await sleep(40);
    screenshots.frame_40 = await snap('frame_40ms.png');
    await sleep(80);
    screenshots.frame_120 = await snap('frame_120ms.png');
    await sleep(180);
    screenshots.frame_300 = await snap('frame_300ms.png');

    const b0 = fs.readFileSync(path.join(outDir, 'frame_0ms.png'));
    const b120 = fs.readFileSync(path.join(outDir, 'frame_120ms.png'));
    const b300 = fs.readFileSync(path.join(outDir, 'frame_300ms.png'));
    const actionChangedFrame = !b0.equals(b120) || !b0.equals(b300);

    await setViewport(320, 620);
    await sleep(250);
    screenshots.view_320 = await snap('view_320x620.png');
    const dom320 = await evalJson(`({
      overflowX: document.documentElement.scrollWidth > window.innerWidth + 2,
      scrollWidth: document.documentElement.scrollWidth,
      innerWidth: window.innerWidth
    })`);

    return { ok: true, errors: [], consoleErrors, networkFailures, dom390, dom320, screenshots, actionChangedFrame, tapTarget: tap };
  } finally {
    if (cdp) cdp.close();
    try { proc.kill('SIGKILL'); } catch {}
    try { fs.rmSync(userDataDir, { recursive: true, force: true }); } catch {}
  }
}

async function main() {
  const args = parseArgs(process.argv);
  const projectDir = path.resolve(args.dir);
  const outDir = path.resolve(args.outDir || path.join(projectDir, '.arena', 'last-verify'));
  fs.mkdirSync(outDir, { recursive: true });

  const failures = [];
  const warnings = [];

  const assetFiles = walkFiles(path.join(projectDir, 'assets')).filter((f) => ASSET_EXTS.has(path.extname(f).toLowerCase()));
  const rasterFiles = assetFiles.filter((f) => RASTER_EXTS.has(path.extname(f).toLowerCase()));
  const totalAssetBytes = assetFiles.reduce((acc, f) => acc + fs.statSync(f).size, 0);
  const totalMb = totalAssetBytes / (1024 * 1024);
  if (totalMb > args.budgetMb) {
    failures.push(`资产包体超红线: ${totalMb.toFixed(2)} MB > ${args.budgetMb.toFixed(2)} MB`);
  }
  const masterAnchor = path.join(projectDir, 'anchors', 'master_visual.png');
  if (!fs.existsSync(masterAnchor)) {
    failures.push('缺少锁定主视觉定妆图 anchors/master_visual.png（未定妆禁止交付）');
  }

  let runtime = null;
  if (args.url) {
    runtime = await runBrowserAudit(args.url, outDir);
    if (!runtime.ok) failures.push(...runtime.errors);
    if (runtime.consoleErrors?.length) failures.push(`控制台/运行时报错 (${runtime.consoleErrors.length}): ${runtime.consoleErrors[0]}`);
    if (runtime.networkFailures?.length) failures.push(`资源加载失败 (${runtime.networkFailures.length}): ${runtime.networkFailures[0]}`);
    if (runtime.dom390?.brokenImgs?.length) failures.push(`图片破损未加载: ${runtime.dom390.brokenImgs.slice(0, 4).join(', ')}`);
    if (runtime.dom390?.overflowX) failures.push(`390x844 横向溢出 (${runtime.dom390.scrollWidth}px > ${runtime.dom390.innerWidth}px)`);
    if (runtime.dom320?.overflowX) failures.push(`320x620 窄屏横向溢出 (${runtime.dom320.scrollWidth}px > ${runtime.dom320.innerWidth}px)`);
    if (runtime.dom390?.capsuleHits?.length) failures.push(`按钮侵入微信右上角胶囊禁区: ${runtime.dom390.capsuleHits.join(', ')}`);
    if (runtime.actionChangedFrame === false) failures.push(`点击主交互点(${runtime.tapTarget?.label || 'center'})后 0ms->300ms 画面零变化（疑似静态页面或交互无响应）`);
    if ((runtime.dom390?.bigCodeSvgs || 0) > 0) failures.push(`检测到 ${runtime.dom390.bigCodeSvgs} 个大尺寸代码拼图 <svg>（>=90px），禁止用矢量代码冒充手绘美术`);
    if (rasterFiles.length > 0) {
      const renderedVisuals = (runtime.dom390?.loadedImgs || 0) + (runtime.dom390?.cssBgUrls || 0) + (runtime.dom390?.nonBlankCanvases || 0);
      if (renderedVisuals === 0) {
        failures.push(`assets/ 存在 ${rasterFiles.length} 张位图，但实机屏幕未渲染任何真图或有效画布（疑似占位图假跑）`);
      }
    } else {
      warnings.push('assets/ 暂无位图贴图（完成定妆图后请接入真实贴图）');
    }
  }

  const testTargets = [];
  const projTests = path.join(projectDir, 'tests');
  if (fs.existsSync(projTests)) {
    for (const f of walkFiles(projTests)) {
      if (f.endsWith('.test.mjs') || f.endsWith('.test.js')) testTargets.push(f);
    }
  }
  const verifyDir = args.lockedVerifyDir ? path.resolve(args.lockedVerifyDir) : path.join(projectDir, 'verify');
  if (fs.existsSync(verifyDir)) {
    for (const f of walkFiles(verifyDir)) {
      if (f.endsWith('.test.mjs') || f.endsWith('.test.js')) testTargets.push(f);
    }
  }
  let testsPassed = null;
  if (testTargets.length > 0) {
    const res = spawnSync(process.execPath, ['--test', ...testTargets], {
      cwd: projectDir,
      encoding: 'utf-8',
      timeout: 60000,
    });
    testsPassed = res.status === 0;
    if (!testsPassed) {
      const tail = ((res.stdout || '') + '\n' + (res.stderr || '')).trim().split('\n').slice(-5).join(' | ');
      failures.push(`单测/锁定回归失败: ${tail}`);
    }
  }

  const specDir = path.join(projectDir, 'spec');
  const hasSpecJs = fs.existsSync(specDir) && walkFiles(specDir).some((f) => f.endsWith('.spec.js'));
  if (hasSpecJs && fs.existsSync(SPEC_AUDIT)) {
    const res = spawnSync(process.execPath, [SPEC_AUDIT, projectDir], { encoding: 'utf-8', timeout: 20000 });
    if (res.status !== 0) {
      const tail = ((res.stdout || '') + '\n' + (res.stderr || '')).trim().split('\n').slice(-3).join(' | ');
      failures.push(`spec/ 解耦审计失败: ${tail}`);
    }
  }

  const verdict = {
    pass: failures.length === 0,
    checked_at: new Date().toISOString(),
    dir: projectDir,
    url: args.url || null,
    failures,
    warnings,
    metrics: {
      raster_assets: rasterFiles.length,
      total_assets_kb: Math.round((totalAssetBytes / 1024) * 10) / 10,
      budget_mb: args.budgetMb,
      console_errors: runtime?.consoleErrors?.length || 0,
      loaded_imgs: runtime?.dom390?.loadedImgs || 0,
      non_blank_canvases: runtime?.dom390?.nonBlankCanvases || 0,
      overflow_390: Boolean(runtime?.dom390?.overflowX),
      overflow_320: Boolean(runtime?.dom320?.overflowX),
      capsule_hits: runtime?.dom390?.capsuleHits || [],
      tests_run: testTargets.length,
      tests_passed: testsPassed,
    },
    screenshots: runtime?.screenshots || {},
  };

  fs.writeFileSync(path.join(outDir, 'verdict.json'), JSON.stringify(verdict, null, 2) + '\n', 'utf-8');
  if (verdict.pass) {
    console.log(`[REFEREE PASS] assets=${verdict.metrics.total_assets_kb}KiB | imgs=${verdict.metrics.loaded_imgs} | canvas=${verdict.metrics.non_blank_canvases} | tests=${verdict.metrics.tests_run}`);
    process.exit(0);
  } else {
    console.error(`[REFEREE FAIL] ${failures.length} 项阻断:`);
    for (const f of failures) console.error(`  - ${f}`);
    process.exit(1);
  }
}

main().catch((err) => {
  console.error('[REFEREE CRASH]', err?.stack || err);
  process.exit(1);
});
