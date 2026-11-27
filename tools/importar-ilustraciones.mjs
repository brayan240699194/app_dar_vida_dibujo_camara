/* =============================================================================
   Convierte ilustraciones SVG en láminas completas de la app.
   -----------------------------------------------------------------------------
   Entrada (assets/ilustraciones/):
     <id>.svg   dibujo en líneas negras. Cada personaje que sale en 3D va en un
                grupo con id="p-…" (p. ej. <g id="p-vaca">). El resto es fondo.
     <id>.json  textos: title, subtitle, subject, grade, desc, intro, lang,
                chars{ "p-…": {name, say, solid, anim} }, facts[], quiz[]
   Salida: lo mismo que «Crear lámina» (assets/targets/*, assets/laminas/*) y la
   lámina aparece en la Biblioteca.

   Uso (con el servidor local corriendo):
     node tools/importar-ilustraciones.mjs            → todas
     node tools/importar-ilustraciones.mjs granja     → solo esa
   ============================================================================= */
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync, readdirSync, writeFileSync, mkdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const ROOT = path.resolve(import.meta.dirname, '..');
const SRC = path.join(ROOT, 'assets/ilustraciones');
const BASE = process.env.BASE_URL || 'http://localhost:5173';
const ids = process.argv.slice(2).length ? process.argv.slice(2)
  : readdirSync(SRC).filter((f) => f.endsWith('.svg')).map((f) => f.slice(0, -4));

const browser = [process.env.CHROME_PATH, 'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome', '/usr/bin/chromium'].filter(Boolean).find((p) => existsSync(p));
if (!browser) { console.error('No se encontró Chrome/Edge (define CHROME_PATH).'); process.exit(1); }

const PORT = 9337;
const profile = mkdtempSync(path.join(tmpdir(), 'ilu-'));
const proc = spawn(browser, ['--headless=new', `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, '--no-first-run', '--enable-unsafe-swiftshader', 'about:blank'], { stdio: 'ignore' });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

let ws, seq = 0;
const pending = new Map();
const send = (method, params = {}) => new Promise((resolve, reject) => { const id = ++seq; pending.set(id, { resolve, reject }); ws.send(JSON.stringify({ id, method, params })); });
const evaluate = async (expression) => {
  const r = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
  return r.result.value;
};

// Código que corre DENTRO de tools/crear-lamina.html: SVG → PNG (lámina + recortes) → __crear.run
const IN_PAGE = async (svgText, meta, id) => {
  const render = async (text, W, H, bg) => {
    const url = URL.createObjectURL(new Blob([text], { type: 'image/svg+xml' }));
    const img = new Image(); img.src = url; await img.decode();
    const c = document.createElement('canvas'); c.width = W; c.height = H;
    const g = c.getContext('2d');
    if (bg) { g.fillStyle = bg; g.fillRect(0, 0, W, H); }
    g.drawImage(img, 0, 0, W, H);
    URL.revokeObjectURL(url);
    return c.toDataURL('image/png');
  };
  const doc = new DOMParser().parseFromString(svgText, 'image/svg+xml');
  const groups = [...doc.querySelectorAll('g[id^="p-"]')];
  const page = await render(svgText, 2480, 3508, '#fff');
  const cutouts = [], chars = [];
  for (const g of groups) {
    const d = doc.cloneNode(true), root = d.documentElement;
    for (const el of [...root.children]) if (el.tagName !== 'style' && el.tagName !== 'defs' && el.id !== g.id) el.remove();
    cutouts.push(await render(new XMLSerializer().serializeToString(d), 1240, 1754, null));
    chars.push({ solid: 'card', anim: 'bounce', ...(meta.chars?.[g.id] || {}), name: meta.chars?.[g.id]?.name || g.id.slice(2) });
  }
  const subjects = [...document.querySelectorAll('#f-subject option')].map((o) => o.value);
  const known = subjects.includes(meta.subject);
  const r = await window.__crear.run({
    id, page, cutouts, chars, quiz: meta.quiz || [], facts: meta.facts || [],
    fields: {
      'f-title': meta.title, 'f-subtitle': meta.subtitle || '', 'f-grade': meta.grade || '', 'f-desc': meta.desc || '',
      'f-intro': meta.intro || '', 'f-lang': meta.lang || 'es-ES',
      'f-subject': known ? meta.subject : '__otra', 'f-subject-other': known ? '' : meta.subject,
    },
  });
  return { ...r, names: chars.map((c) => c.name) };
};

try {
  for (let i = 0; i < 60 && !ws; i++) {
    try {
      const page = (await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json()).find((t) => t.type === 'page');
      if (page) ws = new WebSocket(page.webSocketDebuggerUrl);
    } catch { /* arrancando */ }
    if (!ws) await sleep(400);
  }
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  ws.onmessage = (e) => { const m = JSON.parse(e.data); const p = pending.get(m.id); if (p) { pending.delete(m.id); m.error ? p.reject(new Error(m.error.message)) : p.resolve(m.result); } };
  await send('Page.navigate', { url: `${BASE}/tools/crear-lamina.html` });
  for (let i = 0; !(await evaluate('!!window.__crear').catch(() => false)); i++) { if (i > 60) throw new Error('No cargó crear-lamina.html'); await sleep(400); }

  const catPath = path.join(ROOT, 'assets/laminas/catalogo.json');
  let catalog = existsSync(catPath) ? JSON.parse(readFileSync(catPath, 'utf8')) : [];
  for (const id of ids) {
    const svg = readFileSync(path.join(SRC, `${id}.svg`), 'utf8');
    const meta = JSON.parse(readFileSync(path.join(SRC, `${id}.json`), 'utf8'));
    process.stdout.write(`▶ ${id}: `);
    const res = await evaluate(`(${IN_PAGE})(${JSON.stringify(svg)}, ${JSON.stringify(meta)}, ${JSON.stringify(id)})`);
    for (const [p, b64] of Object.entries(res.files)) {
      const f = path.join(ROOT, p); mkdirSync(path.dirname(f), { recursive: true }); writeFileSync(f, Buffer.from(b64, 'base64'));
    }
    catalog = [...catalog.filter((e) => e.id !== res.entry.id), res.entry];
    const quality = res.points >= 2700 ? 'muy buena' : res.points >= 1800 ? 'aceptable' : 'BAJA';
    console.log(`${res.names.join(', ')} · contornos ${JSON.stringify(res.outline)} · reconocimiento ${res.points} (${quality})`);
  }
  writeFileSync(catPath, JSON.stringify(catalog, null, 2));
  console.log('Listo: las láminas ya aparecen en la Biblioteca.');
} catch (err) {
  console.error('\nError:', err.message);
  process.exitCode = 1;
} finally {
  try { ws?.close(); } catch { /* */ }
  proc.kill();
  await sleep(500);
  try { rmSync(profile, { recursive: true, force: true }); } catch { /* */ }
}
