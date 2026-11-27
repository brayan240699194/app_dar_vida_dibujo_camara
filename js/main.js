/* =============================================================================
   LÁMINA VIVA — NAVEGACIÓN DE LA APP (ligera: sin three.js ni MindAR)
   -----------------------------------------------------------------------------
   Dos pantallas: Inicio (todas las láminas) y Cámara (AR).
   Rutas con hash (#/camara/<lámina>) para que el botón "atrás" del celular
   funcione. El motor AR (js/ar.js + three + MindAR, ~500 KB) se descarga EN
   SEGUNDO PLANO mientras el usuario mira las láminas, así la cámara abre casi
   al instante.
   ============================================================================= */
import { PACKS, SHEETS, CATEGORIES, DEFAULT_SHEET, loadExtraSheets } from './catalog.js?v=10';
import { unlockAudio } from './sfx.js?v=10';

const $ = (id) => document.getElementById(id);
const store = {
  get: (k, d) => { try { return JSON.parse(localStorage.getItem(`lv-${k}`)) ?? d; } catch { return d; } },
  set: (k, v) => { try { localStorage.setItem(`lv-${k}`, JSON.stringify(v)); } catch { /* modo privado */ } },
};

let arModule = null;
const loadAR = () => (arModule ??= import('./ar.js?v=11'));
let arRunning = false;
let currentCat = 'Todas';
let viewerSheet = null;

/* ------------------------------ utilidades ------------------------------ */
let toastTimer = 0;
function toast(msg) {
  const t = $('toast');
  t.textContent = msg; t.classList.add('show');
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove('show'), 2000);
}
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const go = (path) => { location.hash = path ? `#/${path}` : ''; };

/** iOS solo permite audio/voz si se "desbloquean" dentro del toque del usuario. */
function unlockMedia() {
  unlockAudio();
  // iOS 13+: el giroscopio (para que las figuras no desaparezcan) pide permiso dentro de un toque
  if (typeof DeviceOrientationEvent !== 'undefined' && typeof DeviceOrientationEvent.requestPermission === 'function') {
    DeviceOrientationEvent.requestPermission().catch(() => {});
  }
  if ('speechSynthesis' in window) { try { speechSynthesis.speak(new SpeechSynthesisUtterance(' ')); } catch { /* */ } }
}

/** Materia (paquete) de cada lámina, para la etiqueta de color de la tarjeta. */
const packOf = (sheetId) => PACKS.find((p) => p.sheets.includes(sheetId));

/* ------------------------------ inicio ------------------------------ */
function sheetCard(id, i = 0) {
  const s = SHEETS[id], p = packOf(id);
  return `<button class="sheet-card" data-sheet="${esc(id)}" style="--i:${Math.min(i, 12)}">
      <div class="sheet-thumb"><img src="${esc(s.thumb)}" alt="" loading="lazy" decoding="async"><span class="sheet-go">Ver ➜</span></div>
      ${p ? `<span class="sheet-subject bg-gradient-to-br ${p.color}">${p.emoji} ${esc(p.title)}</span>` : ''}
      <b>${esc(s.title)}</b>
      <small>${esc(s.grade)}</small>
    </button>`;
}

function renderHome() {
  $('cat-chips').innerHTML = CATEGORIES.map((c) => {
    const p = PACKS.find((x) => x.title === c);
    return `<button class="chip ${c === currentCat ? 'active' : ''}" data-cat="${esc(c)}">${p ? `${p.emoji} ` : ''}${esc(c)}</button>`;
  }).join('');
  const ids = Object.keys(SHEETS).filter((id) => currentCat === 'Todas' || packOf(id)?.title === currentCat);
  $('sheet-grid').innerHTML = ids.map((id, i) => sheetCard(id, i)).join('');

  const recent = store.get('recent-sheets', []).filter((id) => SHEETS[id]);
  $('recent-wrap').classList.toggle('hidden', !recent.length);
  $('recent-row').innerHTML = recent.map((id) => `<button class="recent-card" data-play="${esc(id)}">
      <img src="${esc(SHEETS[id].thumb)}" alt="" loading="lazy" decoding="async"><span>${esc(SHEETS[id].title)}</span>
    </button>`).join('');
}

function openViewer(id) {
  const s = SHEETS[id];
  viewerSheet = id;
  $('viewer-title').textContent = s.title;
  $('viewer-desc').textContent = s.desc;
  $('viewer-img').src = s.preview;
  $('viewer-print').href = `imprimir.html#${encodeURIComponent(s.id)}`;   // en el # (no se pierde en redirecciones)
  $('viewer').classList.remove('hidden');
  prefetchTarget(id);
}

function play(id) {
  unlockMedia();
  store.set('recent-sheets', [id, ...store.get('recent-sheets', []).filter((x) => x !== id)].slice(0, 8));
  go(`camara/${id}`);
}

/** Calienta la caché con el marcador de la lámina (solo con buena conexión). */
const prefetched = new Set();
function prefetchTarget(sheetId) {
  if (prefetched.has(sheetId) || navigator.connection?.saveData) return;
  prefetched.add(sheetId);
  loadAR().then((m) => m.prefetch(SHEETS[sheetId])).catch(() => {});
}

/* ------------------------------ elegir lámina para la cámara ------------------------------ */
// La cámara reconoce UNA lámina a la vez: el niño elige cuál tiene impresa.
function openPicker() {
  const last = store.get('last-sheet', DEFAULT_SHEET);
  prefetchTarget(last);                                 // lo más probable: que escanee la misma lámina
  const ids = [...new Set([last, ...store.get('recent-sheets', []), ...Object.keys(SHEETS)])].filter((id) => SHEETS[id]);
  $('picker-grid').innerHTML = ids.map((id) => `<button class="text-left" data-pick="${esc(id)}">
      <div class="sheet-thumb ${id === last ? 'picked' : ''}"><img src="${esc(SHEETS[id].thumb)}" alt="" loading="lazy" decoding="async"></div>
      <p class="mt-1 text-[11px] font-bold leading-tight">${esc(SHEETS[id].title)}</p>
    </button>`).join('');
  $('picker').classList.remove('hidden');
}
window.addEventListener('lv:pick-sheet', openPicker);

/* ------------------------------ router ------------------------------ */
async function route() {
  const [name = '', arg] = location.hash.replace(/^#\/?/, '').split('/');
  const camera = name === 'camara';

  if (!camera && arRunning) {
    arRunning = false;
    (await loadAR()).stop();
  }
  $('screen-home').classList.toggle('hidden', camera);
  $('screen-ar').classList.toggle('hidden', !camera);
  document.querySelectorAll('.modal').forEach((m) => m.classList.add('hidden'));

  if (!camera) {
    if (name) { go(''); return; }                       // rutas antiguas (#/biblioteca…) → inicio
    renderHome();
    return;
  }
  const sheet = SHEETS[arg] || SHEETS[store.get('last-sheet', DEFAULT_SHEET)] || SHEETS[DEFAULT_SHEET];
  store.set('last-sheet', sheet.id);
  arRunning = true;
  const ar = await loadAR();
  if (arRunning) ar.start(sheet, { name: store.get('name', ''), quality: store.get('quality', 'hd') });
}

/* ------------------------------ eventos ------------------------------ */
document.addEventListener('click', (e) => {
  const t = e.target;
  const card = t.closest('[data-sheet]');
  if (card) { openViewer(card.dataset.sheet); return; }
  const playBtn = t.closest('[data-play]');
  if (playBtn) { play(playBtn.dataset.play); return; }
  const pick = t.closest('[data-pick]');
  if (pick) { play(pick.dataset.pick); return; }
  if (t.closest('[data-scan]')) { openPicker(); return; }
  const cat = t.closest('[data-cat]');
  if (cat) { currentCat = cat.dataset.cat; renderHome(); return; }
  if (t.closest('[data-back]')) {
    if (history.length > 1) history.back(); else go('');
    return;
  }
  const open = t.closest('[data-open]');
  if (open) { $(open.dataset.open).classList.remove('hidden'); return; }
  const close = t.closest('[data-close]');
  if (close) { close.closest('.modal').classList.add('hidden'); return; }
  if (t.classList.contains('modal') && t.id !== 'quiz-modal') t.classList.add('hidden');
});
$('viewer-play').addEventListener('click', () => play(viewerSheet));

/* ------------------------------ errores visibles ------------------------------ */
// Si algo falla en el celular, se ve un aviso (en vez de "no pasa nada").
const showError = (msg) => {
  const t = $('toast');
  t.textContent = `⚠️ ${msg}`; t.classList.add('show', 'error');
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove('show', 'error'), 7000);
};
window.addEventListener('error', (e) => showError(`Algo falló: ${e.message || 'error desconocido'}`));
window.addEventListener('unhandledrejection', (e) => showError(`Algo falló: ${e.reason?.message || e.reason || 'error de carga'}`));

window.addEventListener('hashchange', route);
// primero se suman las láminas creadas con imágenes (assets/laminas/catalogo.json)
loadExtraSheets().finally(route);

// Precarga del motor AR cuando el navegador esté libre (no en "ahorro de datos")
if (!navigator.connection?.saveData) {
  (window.requestIdleCallback || ((f) => setTimeout(f, 1500)))(() => loadAR().catch(() => {}));
}
