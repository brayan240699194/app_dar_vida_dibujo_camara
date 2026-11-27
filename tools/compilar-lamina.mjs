/* =============================================================================
   Genera automáticamente la lámina (PNG) y compila el marcador .mind.
   Abre tools/generar-lamina.html en Chrome/Edge headless (vía DevTools Protocol)
   y guarda los resultados en assets/targets/.

   Uso (con el servidor local corriendo):
     npx serve -l 5173 .                          ← en otra terminal
     node tools/compilar-lamina.mjs               → todas las láminas
     node tools/compilar-lamina.mjs mariposa vocales   → solo esas

   Requiere Node 22+ (WebSocket nativo) y Chrome o Edge instalados.
   ============================================================================= */
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const BASE = process.env.BASE_URL || 'http://localhost:5173';
const ONLY = process.argv.slice(2);
const OUT = path.resolve(import.meta.dirname, '../assets/targets');
const PORT = 9333;

const CANDIDATES = [
  process.env.CHROME_PATH,
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
].filter(Boolean);
const browser = CANDIDATES.find((p) => existsSync(p));
if (!browser) { console.error('No se encontró Chrome/Edge. Define CHROME_PATH.'); process.exit(1); }

const profile = mkdtempSync(path.join(tmpdir(), 'lamina-'));
const proc = spawn(browser, [
  '--headless=new', `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`,
  '--no-first-run', '--no-default-browser-check', '--enable-unsafe-swiftshader', 'about:blank',
], { stdio: 'ignore' });

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function getPageWs() {
  for (let i = 0; i < 60; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
      const page = list.find((t) => t.type === 'page');
      if (page) return page.webSocketDebuggerUrl;
    } catch { /* aún arrancando */ }
    await sleep(500);
  }
  throw new Error('El navegador headless no respondió');
}

let ws, seq = 0;
const pending = new Map();
const send = (method, params = {}) => new Promise((resolve, reject) => {
  const id = ++seq;
  pending.set(id, { resolve, reject });
  ws.send(JSON.stringify({ id, method, params }));
});
const evaluate = async (expression, awaitPromise = false) => {
  const r = await send('Runtime.evaluate', { expression, awaitPromise, returnByValue: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
  return r.result.value;
};

try {
  ws = new WebSocket(await getPageWs());
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  ws.onmessage = (e) => {
    const msg = JSON.parse(e.data);
    const p = pending.get(msg.id);
    if (!p) return;
    pending.delete(msg.id);
    msg.error ? p.reject(new Error(msg.error.message)) : p.resolve(msg.result);
  };

  const url = `${BASE}/tools/generar-lamina.html`;
  console.log('Abriendo', url);
  await send('Page.navigate', { url });
  for (let i = 0; !(await evaluate('window.__ready === true').catch(() => false)); i++) {
    if (i > 60) throw new Error('La página del generador no cargó');
    await sleep(500);
  }

  // Láminas a generar: las indicadas en la línea de comandos o todas
  const ids = ONLY.length ? ONLY : await evaluate('window.SHEET_IDS');
  for (const id of ids) {
    console.log(`\n▶ ${id}: compilando .mind (≈1 min)…`);
    const timer = setInterval(async () => {
      const p = await evaluate('window.__progress || 0').catch(() => 0);
      process.stdout.write(`\r  progreso: ${Number(p).toFixed(0)} %   `);
    }, 2000);
    const res = await evaluate(`generateAll(${JSON.stringify(id)})`, true);
    clearInterval(timer);
    const out = (suffix, b64) => writeFileSync(path.join(OUT, `${id}${suffix}`), Buffer.from(b64, 'base64'));
    out('.png', res.target); out('-impresion.png', res.print); out('-preview.webp', res.preview);
    out('-thumb.webp', res.thumb); out('.mind', res.mind);
    const quality = res.points >= 2700 ? 'muy buena' : res.points >= 1800 ? 'aceptable' : 'BAJA';
    console.log(`  reconocimiento: ${res.points} puntos (${quality})`);
  }
  console.log('\nListo en', OUT);
} catch (err) {
  console.error('\nError:', err.message);
  process.exitCode = 1;
} finally {
  try { ws?.close(); } catch { /* */ }
  proc.kill();
  await sleep(500);
  try { rmSync(profile, { recursive: true, force: true }); } catch { /* */ }
}
