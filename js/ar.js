/* =============================================================================
   LÁMINA VIVA — MOTOR DE REALIDAD AUMENTADA
   -----------------------------------------------------------------------------
   Se carga bajo demanda desde main.js (export start / stop / prefetch).
   Cada lámina es una EXPERIENCIA (js/experiences/<id>/index.js) que aporta:
     target (.mind, png), paperWhitePoints, info, quiz, intro y
     create(ctx) → { root, colorMaterials, actions, pickables, hotspots,
                     update(dt,t), onTargetFound(), onTargetLost(),
                     onColorsApplied(first), runAction(id), celebrate() }

   OPTIMIZACIONES PARA MÓVIL
   • Resolución dividida: la cámara se abre en HD (imagen nítida y colores
     capturados nítidos), pero MindAR rastrea una copia reducida (≤ 640 px):
     el tracking va 2–4× más rápido y re-detecta la lámina antes.
   • Pixel ratio limitado (1.5): MindAR usa devicePixelRatio (3 en muchos
     celulares = 9× píxeles a dibujar).
   • Sin shadow maps (las sombras son "manchas" baratas de la experiencia).
   • Captura automática solo con el celular quieto (sin fotos movidas).
   ============================================================================= */
import * as THREE from 'three';
import { MindARThree } from 'mindar-image-three';
import { LiveColorizer } from './colorizer.js?v=10';
import { Particles } from './particles.js?v=10';
import { sfx, setMusic, isMusicOn } from './sfx.js?v=10';
import { fresh } from './catalog.js?v=10';

const PARAMS = new URLSearchParams(location.search);
const DEBUG = PARAMS.has('debug');               // capa de alineación + estado en window.__lv
const TRACK_OVERRIDE = PARAMS.has('track') ? Number(PARAMS.get('track')) : null;   // ?track=0 → sin reducir

const ENGINE = {
  coloring: {
    whiteBalance: 0.85, saturation: 1.4, contrast: 1.12,
    // 6 frames quietos (≈0.2 s) bastan; con el pulso de un niño 1.8 px casi nunca se cumplía
    stableFrames: 6, stableThresholdPx: 2.6, captureTimeoutMs: 2000,
    silentTimeoutMs: 4500,        // automática: si el pulso no se calma, captura igual
  },
  // warmupTolerance 1: las figuras aparecen en cuanto la lámina se reconoce (sin esperar frames extra).
  // filterBeta más alto: el modelo sigue al papel con menos retraso al mover el celular.
  tracking: { filterMinCF: 0.0005, filterBeta: 0.01, warmupTolerance: 1, missTolerance: 6 },
  quality: {
    normal: { camera: [640, 480], track: 640, dpr: 1.25, tex: 512 },
    hd: { camera: [1280, 720], track: 640, dpr: 1.5, tex: 1024 },
    alta: { camera: [1920, 1080], track: 800, dpr: 2, tex: 1024 },
  },
  autoCaptureEveryMs: 6000,     // re-captura automática (sigue lo que el niño va pintando)
  lang: 'es-ES',
};

/* ------------------------------ DOM ------------------------------ */
const $ = (id) => document.getElementById(id);
const ui = {
  container: $('ar-container'), hotspotLayer: $('hotspot-layer'),
  loading: $('screen-loading'), loadingText: $('loading-text'),
  error: $('screen-error'), errorText: $('error-text'), hud: $('hud'),
  scanGuide: $('scan-guide'), actionBar: $('action-bar'), captions: $('captions'),
  btnRetry: $('btn-retry'), hudTitle: $('hud-title'),
  btnLabels: $('btn-labels'), btnInfo: $('btn-info'), btnMusic: $('btn-music'),
  btnActions: $('btn-actions'), btnAudio: $('btn-audio'), btnCapture: $('btn-capture'),
  btnQuiz: $('btn-quiz'), btnPhoto: $('btn-photo'), btnResetView: $('btn-reset-view'),
  gameHud: $('game-hud'), gameScore: $('game-score'), gameTime: $('game-time'),
  infoSheet: $('info-sheet'), infoHandle: $('info-handle'), infoTitle: $('info-title'), infoCards: $('info-cards'),
  quiz: $('quiz-modal'), quizProgress: $('quiz-progress'), quizQ: $('quiz-question'), quizOpts: $('quiz-options'),
  quizFeedback: $('quiz-feedback'), quizNext: $('quiz-next'), quizClose: $('quiz-close'),
  quizCard: $('quiz-card'), quizDots: $('quiz-dots'), quizScore: $('quiz-score'), quizSay: $('quiz-say'), quizRetry: $('quiz-retry'),
  photoModal: $('photo-modal'), photoPreview: $('photo-preview'),
  btnPhotoShare: $('btn-photo-share'), btnPhotoClose: $('btn-photo-close'),
  flash: $('flash'), toast: $('toast'), colorStatus: $('color-status'),
};

const freshState = () => ({
  exp: null, inst: null, sheet: null, opts: {},
  mindar: null, renderer: null, scene: null, camera: null, anchor: null, stage: null,
  colorizer: null, particles: null,
  everFound: false, lastPose: new THREE.Matrix4(), lastGyro: new THREE.Quaternion(), recover: 0,
  targetVisible: false, liveMode: false, colorsApplied: false, firstColors: true, lastCapture: 0,
  capture: { pending: false, startedAt: 0, silent: false },
  hotspots: [], labelsOn: false, anchorScale: 1,
  quiz: { i: 0, score: 0, answered: false, done: false },
  speaking: null, photoBlob: null, photoUrl: null,
});
let state = freshState();
let session = 0;             // invalida arranques en curso si el usuario sale de la cámara

/* ------------------------------ utilidades ------------------------------ */
let toastTimer = 0;
function toast(msg, ms = 2200) {
  ui.toast.textContent = msg;
  ui.toast.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => ui.toast.classList.remove('show'), ms);
}
const show = (el) => el.classList.remove('hidden');
const hide = (el) => el.classList.add('hidden');
/** Carga con contexto: texto de la etapa + barra de progreso real. */
const setLoading = (t, pct) => {
  ui.loadingText.textContent = t;
  if (pct != null) document.getElementById('loading-bar').style.width = `${pct}%`;
};
/** Vibración breve calibrada a la importancia de la acción (si el celular lo permite). */
const buzz = (pattern) => { try { navigator.vibrate?.(pattern); } catch { /* */ } };
const flash = () => { ui.flash.classList.remove('go'); void ui.flash.offsetWidth; ui.flash.classList.add('go'); };
async function urlExists(url) {
  try { return (await fetch(url, { method: 'HEAD' })).ok; } catch { return false; }
}

/* =============================================================================
   NARRACIÓN (Text-to-Speech del navegador) + SUBTÍTULOS
   ============================================================================= */
function pickVoice(lang) {
  const voices = speechSynthesis.getVoices();
  const base = lang.slice(0, 2);
  return voices.find((v) => v.lang?.replace('_', '-') === lang) || voices.find((v) => v.lang?.startsWith(base)) || null;
}
function say(text) {
  stopSpeech();
  const h = { done: false };
  state.speaking = h;
  ui.captions.textContent = text;
  show(ui.captions);
  const finish = () => {
    h.done = true;
    if (state.speaking === h) { hide(ui.captions); state.speaking = null; setAudioBtn(false); }
  };
  if ('speechSynthesis' in window) {
    const u = new SpeechSynthesisUtterance(text);
    const lang = state.exp?.lang || ENGINE.lang;   // cada lámina puede tener su idioma (p. ej. inglés)
    u.lang = lang; u.voice = pickVoice(lang); u.rate = 0.98; u.pitch = 1.1;
    u.onend = finish; u.onerror = finish;
    speechSynthesis.speak(u);
  } else setTimeout(finish, 1500 + text.length * 60);
  return h;
}
function stopSpeech() {
  if ('speechSynthesis' in window) speechSynthesis.cancel();
  if (state.speaking) { state.speaking.done = true; state.speaking = null; }
  hide(ui.captions);
  setAudioBtn(false);
}
function setAudioBtn(on) {
  ui.btnAudio.setAttribute('aria-pressed', String(on));
  ui.btnAudio.querySelector('span').textContent = on ? '⏹️' : '🔊';
}

/* =============================================================================
   CÁMARA: permisos, resolución dividida y enfoque
   ============================================================================= */
async function preflightCamera() {
  if (!window.isSecureContext) { const e = new Error('insecure'); e.name = 'InsecureContext'; throw e; }
  if (!navigator.mediaDevices?.getUserMedia) { const e = new Error('unsupported'); e.name = 'Unsupported'; throw e; }
  const s = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: { ideal: 'environment' } } });
  s.getTracks().forEach((t) => t.stop());
}

/**
 * MindAR dimensiona su entrada con video.videoWidth/Height y dibuja el frame con
 * drawImage(video, 0, 0, video.width, video.height). Si para ESTE <video> esas
 * propiedades devuelven un tamaño reducido, MindAR rastrea una copia pequeña
 * mientras la pantalla y la captura de colores siguen usando el frame HD real.
 */
function scaleTrackingInput(video, maxSide) {
  const proto = HTMLVideoElement.prototype;
  const gw = Object.getOwnPropertyDescriptor(proto, 'videoWidth').get;
  const gh = Object.getOwnPropertyDescriptor(proto, 'videoHeight').get;
  const k = (v) => Math.min(1, maxSide / Math.max(gw.call(v), gh.call(v), 1));
  Object.defineProperty(video, 'videoWidth', { configurable: true, get() { return Math.round(gw.call(this) * k(this)); } });
  Object.defineProperty(video, 'videoHeight', { configurable: true, get() { return Math.round(gh.call(this) * k(this)); } });
  video.realSize = () => [gw.call(video), gh.call(video)];
}

/** Ejecuta mindar.start() interceptando su getUserMedia (HD + enfoque continuo). */
async function withCameraQuality(mindar, q, fn) {
  const md = navigator.mediaDevices;
  const original = md.getUserMedia.bind(md);
  const [w, h] = q.camera;
  md.getUserMedia = async (c) => {
    if (!c?.video || typeof c.video !== 'object') return original(c);
    const hq = { ...c, video: { ...c.video, width: { ideal: w }, height: { ideal: h }, frameRate: { ideal: 30 } } };
    let stream;
    try { stream = await original(hq); } catch { stream = await original(c); }
    await tuneTrack(stream.getVideoTracks()[0]);
    const track = TRACK_OVERRIDE ?? q.track;
    if (mindar.video && track > 0) scaleTrackingInput(mindar.video, track);
    return stream;
  };
  try { return await fn(); } finally { md.getUserMedia = original; }
}

async function tuneTrack(track) {
  try {
    const caps = track.getCapabilities?.() || {};
    const adv = {};
    if (caps.focusMode?.includes('continuous')) adv.focusMode = 'continuous';
    if (caps.exposureMode?.includes('continuous')) adv.exposureMode = 'continuous';
    if (caps.whiteBalanceMode?.includes('continuous')) adv.whiteBalanceMode = 'continuous';
    if (Object.keys(adv).length) await track.applyConstraints({ advanced: [adv] });
  } catch { /* se usa el automático del sistema */ }
}

/** Toque para enfocar (Android Chrome con pointsOfInterest). */
async function focusAt(x, y) {
  const track = state.mindar?.video?.srcObject?.getVideoTracks?.()[0];
  try {
    const caps = track?.getCapabilities?.() || {};
    if (!caps.focusMode) return;
    const adv = { pointsOfInterest: [{ x, y }] };
    if (caps.focusMode.includes('single-shot')) adv.focusMode = 'single-shot';
    await track.applyConstraints({ advanced: [adv] });
    if (caps.focusMode.includes('continuous')) setTimeout(() => track.applyConstraints({ advanced: [{ focusMode: 'continuous' }] }).catch(() => {}), 1500);
  } catch { /* */ }
}

function cameraErrorMessage(err) {
  const ua = navigator.userAgent;
  const isIOS = /iPad|iPhone|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  if (/FBAN|FBAV|Instagram|Line\/|Twitter|TikTok|Snapchat|WhatsApp/i.test(ua)) {
    return 'Estás dentro del navegador de una app (WhatsApp, Instagram, Facebook…). Abre el enlace en Chrome o Safari: menú «⋯ → Abrir en el navegador».';
  }
  switch (err?.name) {
    case 'MissingTarget': return err.message;
    case 'InsecureContext': return 'La cámara solo funciona en páginas seguras (https://).';
    case 'Unsupported': return isIOS ? 'Actualiza a iOS 15 o superior y usa Safari.' : 'Tu navegador no permite usar la cámara. Prueba con Chrome actualizado.';
    case 'NotAllowedError': case 'SecurityError':
      return isIOS
        ? 'Permiso denegado. Toca «aA» en la barra de direcciones → Configuración del sitio web → Cámara → Permitir.'
        : 'Permiso denegado. Toca el candado 🔒 junto a la dirección → Permisos → Cámara → Permitir.';
    case 'NotFoundError': case 'OverconstrainedError': return 'No encontramos una cámara en este dispositivo.';
    case 'NotReadableError': case 'AbortError': return 'Otra aplicación está usando la cámara. Ciérrala e inténtalo de nuevo.';
    default: return 'Ocurrió un problema al iniciar la realidad aumentada. Revisa tu conexión e inténtalo nuevamente.';
  }
}

/* =============================================================================
   PERSISTENCIA: las figuras siguen vivas aunque la cámara pierda la lámina
   -----------------------------------------------------------------------------
   Toda la escena vive en un "escenario" (stage) propio. Mientras MindAR ve la
   lámina, el escenario copia su pose. Al perderla, conserva la última pose y la
   corrige con el GIROSCOPIO: si giras el celular, las figuras se quedan en su
   sitio del mundo (rotación de 3 ejes). Al volver a ver la lámina, se re-ancla
   suavemente.
     punto en cámara(t) = R(t)⁻¹ · R(0) · punto en cámara(0)
   donde R es la orientación del celular (deviceorientation → cuaternión).
   ============================================================================= */
const gyro = { q: new THREE.Quaternion(), ok: false, listening: false };
const _euler = new THREE.Euler(), _qx = new THREE.Quaternion(-Math.SQRT1_2, 0, 0, Math.SQRT1_2), _qz = new THREE.Quaternion();
const _zee = new THREE.Vector3(0, 0, 1);
function onDeviceOrientation(e) {
  if (e.alpha == null) return;
  const d = THREE.MathUtils.DEG2RAD;
  const orient = (screen.orientation?.angle ?? window.orientation ?? 0) * d;
  _euler.set(e.beta * d, e.alpha * d, -e.gamma * d, 'YXZ');      // igual que DeviceOrientationControls
  gyro.q.setFromEuler(_euler).multiply(_qx).multiply(_qz.setFromAxisAngle(_zee, -orient));
  gyro.ok = true;
}
function listenGyro() {
  if (gyro.listening) return;
  gyro.listening = true;
  window.addEventListener('deviceorientation', onDeviceOrientation);
}

const _pose = { p: new THREE.Vector3(), q: new THREE.Quaternion(), s: new THREE.Vector3(), p2: new THREE.Vector3(), q2: new THREE.Quaternion(), s2: new THREE.Vector3() };
const _delta = new THREE.Quaternion(), _rot = new THREE.Matrix4();
function updateStage(dt) {
  const { stage, anchor } = state;
  if (state.targetVisible) {
    const target = anchor.group.matrix;
    if (state.recover > 0) {
      // re-anclaje suave tras haber estado "a ciegas"
      state.recover = Math.max(0, state.recover - dt);
      stage.matrix.decompose(_pose.p, _pose.q, _pose.s);
      target.decompose(_pose.p2, _pose.q2, _pose.s2);
      const k = Math.min(1, dt * 12);
      _pose.p.lerp(_pose.p2, k); _pose.q.slerp(_pose.q2, k); _pose.s.lerp(_pose.s2, k);
      stage.matrix.compose(_pose.p, _pose.q, _pose.s);
    } else stage.matrix.copy(target);
    state.lastPose.copy(target);
    state.lastGyro.copy(gyro.q);
    state.everFound = true;
  } else if (state.everFound && gyro.ok) {
    _delta.copy(gyro.q).invert().multiply(state.lastGyro);      // R(t)⁻¹ · R(0)
    stage.matrix.multiplyMatrices(_rot.makeRotationFromQuaternion(_delta), state.lastPose);
  }
  stage.visible = state.everFound;
  stage.matrixWorldNeedsUpdate = true;
}

/* =============================================================================
   COLORES
   ============================================================================= */
function applyColors(texture) {
  for (const m of state.inst.colorMaterials) { m.map = texture; m.needsUpdate = true; }
  const first = state.firstColors;
  state.firstColors = false;
  state.colorsApplied = true;
  state.lastCapture = performance.now();
  state.inst.onColorsApplied?.(first);
}

/** Indicador «leyendo tus colores»: solo en la primera captura y en las manuales (las periódicas son discretas). */
function setCaptureUI(on) {
  ui.btnCapture.classList.toggle('busy', on);
  ui.colorStatus.classList.toggle('show', on && (!state.capture.silent || !state.colorsApplied));
}

function requestCapture(silent = false) {
  if (!state.targetVisible) { if (!silent) toast('Primero apunta la cámara a tu lámina 📄'); return; }
  Object.assign(state.capture, { pending: true, startedAt: performance.now(), silent });
  setCaptureUI(true);
}

function handlePendingCapture() {
  const c = state.colorizer;
  // Se espera a que el celular esté quieto (evita texturas movidas); si el pulso no se
  // calma, se captura igual tras unos segundos (manual 2 s, automática 4.5 s).
  const limit = state.capture.silent ? ENGINE.coloring.silentTimeoutMs : ENGINE.coloring.captureTimeoutMs;
  const timedOut = performance.now() - state.capture.startedAt > limit;
  if (!c.isStable && !timedOut) return;
  const first = !state.colorsApplied;
  c.renderWarp();
  applyColors(c.texture);
  state.capture.pending = false;
  setCaptureUI(false);
  if (!state.capture.silent) { buzz([12, 40, 12]); flash(); sfx.sparkle(); toast('¡Colores actualizados! 🎉'); }
  else if (first) { buzz(15); toast('¡Tus colores ya están en 3D! 🎨', 1600); }
}
}

/* =============================================================================
   HOTSPOTS
   ============================================================================= */
function buildHotspots() {
  ui.hotspotLayer.innerHTML = '';
  state.hotspots = (state.inst.hotspots || []).map((h) => {
    const el = document.createElement('button');
    el.className = 'hotspot';
    el.innerHTML = '<span class="dot">+</span><span class="lbl"></span>';
    el.querySelector('.lbl').textContent = h.label;
    el.style.display = 'none';
    el.addEventListener('click', () => openInfo(h.card));
    ui.hotspotLayer.appendChild(el);
    return { el, object: h.object };
  });
}
const _hp = new THREE.Vector3();
function updateHotspots() {
  if (!state.labelsOn && !state.hotspots.some((h) => h.el.style.display !== 'none')) return;
  const cw = ui.container.clientWidth, ch = ui.container.clientHeight;
  for (const h of state.hotspots) {
    if (!state.everFound || !state.labelsOn) { h.el.style.display = 'none'; continue; }
    h.object.getWorldPosition(_hp).project(state.camera);
    const vis = _hp.z < 1 && Math.abs(_hp.x) < 1.1 && Math.abs(_hp.y) < 1.1;
    h.el.style.display = vis ? 'flex' : 'none';
    if (vis) h.el.style.transform = `translate(-50%, -120%) translate(${(_hp.x * 0.5 + 0.5) * cw}px, ${(1 - (_hp.y * 0.5 + 0.5)) * ch}px)`;
  }
}

/* =============================================================================
   APRENDER: datos de la lámina + escuchar + nombres en 3D (antes eran 3 botones sueltos)
   ============================================================================= */
function buildInfoSheet() {
  const info = state.exp.info;
  ui.infoTitle.textContent = info.title;
  ui.infoCards.innerHTML = '';
  for (const c of info.cards) {
    const d = document.createElement('details');
    d.className = 'info-card';
    d.id = `card-${c.id}`;
    d.innerHTML = `<summary><span class="info-ico"></span><b></b><span class="chev">▾</span></summary><p></p>`;
    d.querySelector('.info-ico').textContent = c.icon;
    d.querySelector('b').textContent = c.title;
    d.querySelector('p').textContent = c.text;
    d.addEventListener('toggle', () => { if (d.open) say(`${c.title}. ${c.text}`); });
    ui.infoCards.appendChild(d);
  }
}
function openInfo(cardId) {
  ui.infoSheet.classList.add('open');
  ui.infoSheet.setAttribute('aria-hidden', 'false');
  ui.btnInfo.setAttribute('aria-pressed', 'true');
  const el = cardId && document.getElementById(`card-${cardId}`);
  if (el) {
    el.open = true;
    el.classList.remove('highlight'); void el.offsetWidth; el.classList.add('highlight');
    el.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }
}
function closeInfo() {
  ui.infoSheet.classList.remove('open');
  ui.infoSheet.setAttribute('aria-hidden', 'true');
  ui.btnInfo.setAttribute('aria-pressed', 'false');
}
function setLabels(on) {
  state.labelsOn = on;
  ui.btnLabels.setAttribute('aria-pressed', String(on));
  ui.btnLabels.querySelector('b').textContent = on ? 'Ocultar nombres' : 'Ver nombres en 3D';
}

/* =============================================================================
   RETO: una pregunta a la vez, con voz, puntos de progreso y estrellas al final
   ============================================================================= */
const LETTERS = ['A', 'B', 'C', 'D', 'E'];
const shuffled = (n) => { const a = [...Array(n).keys()]; for (let i = n - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };

function openQuiz() {
  if (!state.exp.quiz?.length) return;
  closeInfo();
  if (state.quiz.done || !state.quiz.results) Object.assign(state.quiz, { i: 0, score: 0, done: false, results: [] });
  show(ui.quiz);
  renderQuestion();
}
function renderDots() {
  ui.quizDots.innerHTML = state.exp.quiz.map((_, i) => {
    const r = state.quiz.results[i];
    return `<i class="${r === true ? 'ok' : r === false ? 'bad' : i === state.quiz.i && !state.quiz.done ? 'now' : ''}"></i>`;
  }).join('');
}
function renderQuestion() {
  const q = state.exp.quiz[state.quiz.i];
  state.quiz.answered = false;
  ui.quizCard.classList.remove('result');
  ui.quizProgress.textContent = `Pregunta ${state.quiz.i + 1} de ${state.exp.quiz.length}`;
  ui.quizScore.textContent = `⭐ ${state.quiz.score}`;
  ui.quizQ.textContent = q.q;
  ui.quizFeedback.className = 'quiz-feedback';
  ui.quizFeedback.textContent = '';
  hide(ui.quizNext); hide(ui.quizRetry); show(ui.quizSay);
  ui.quizOpts.innerHTML = '';
  // las opciones cambian de orden cada vez: hay que leer, no memorizar la posición
  shuffled(q.options.length).forEach((idx, pos) => {
    const b = document.createElement('button');
    b.className = 'quiz-opt';
    b.style.setProperty('--d', `${pos * 60}ms`);
    b.innerHTML = '<span class="quiz-letter"></span><span class="quiz-text"></span><span class="quiz-mark" aria-hidden="true"></span>';
    b.querySelector('.quiz-letter').textContent = LETTERS[pos];
    b.querySelector('.quiz-text').textContent = q.options[idx];
    b.dataset.idx = idx;
    b.addEventListener('click', () => answer(idx, b));
    ui.quizOpts.appendChild(b);
  });
  renderDots();
  say(q.q);
}
function answer(idx, btn) {
  if (state.quiz.answered) return;
  state.quiz.answered = true;
  const q = state.exp.quiz[state.quiz.i];
  const ok = idx === q.answer;
  state.quiz.results[state.quiz.i] = ok;
  ui.quizOpts.querySelectorAll('button').forEach((b) => {
    b.disabled = true;
    if (Number(b.dataset.idx) === q.answer) { b.classList.add('correct'); b.querySelector('.quiz-mark').textContent = '✓'; }
  });
  if (!ok) { btn.classList.add('wrong'); btn.querySelector('.quiz-mark').textContent = '✗'; }
  if (ok) { state.quiz.score++; sfx.success(); buzz([10, 30, 10]); state.inst.celebrate?.(); } else { sfx.error(); buzz(40); }
  ui.quizScore.textContent = `⭐ ${state.quiz.score}`;
  ui.quizFeedback.className = `quiz-feedback ${ok ? 'ok' : 'bad'}`;
  ui.quizFeedback.textContent = `${ok ? '¡Correcto! 🎉' : 'Casi… 💪'} ${q.explain || ''}`.trim();
  say(ui.quizFeedback.textContent);
  ui.quizNext.textContent = state.quiz.i < state.exp.quiz.length - 1 ? 'Siguiente ➜' : 'Ver mis estrellas ⭐';
  show(ui.quizNext);
  renderDots();
}
function nextQuestion() {
  if (!state.quiz.done && state.quiz.i < state.exp.quiz.length - 1) { state.quiz.i++; renderQuestion(); return; }
  if (state.quiz.done) { hide(ui.quiz); stopSpeech(); return; }
  const n = state.exp.quiz.length, s = state.quiz.score;
  state.quiz.done = true;
  ui.quizCard.classList.add('result');
  ui.quizProgress.textContent = '¡Reto terminado!';
  ui.quizQ.innerHTML = `<span class="quiz-trophy">${s === n ? '🏆' : s >= n / 2 ? '🎉' : '💪'}</span>
    <span class="quiz-stars">${Array.from({ length: n }, (_, i) => `<i class="${i < s ? 'on' : ''}" style="--d:${i * 150}ms">★</i>`).join('')}</span>
    <span class="quiz-total">${s} de ${n} correctas</span>`;
  ui.quizOpts.innerHTML = '';
  hide(ui.quizSay);
  ui.quizFeedback.className = `quiz-feedback ${s === n ? 'ok' : ''}`;
  ui.quizFeedback.textContent = s === n ? '¡Perfecto! Tómate una foto como evidencia 📸' : '¡Buen trabajo! Inténtalo otra vez para ganar todas las estrellas.';
  say(ui.quizFeedback.textContent);
  ui.quizNext.textContent = 'Cerrar';
  show(ui.quizRetry);
  renderDots();
  if (s === n) { sfx.success(); state.inst.celebrate?.(); }
}

/* =============================================================================
   FOTO DE EVIDENCIA
   ============================================================================= */
async function takePhoto() {
  const { renderer, scene, camera, mindar } = state;
  if (!mindar) return;
  const video = mindar.video;
  const cw = ui.container.clientWidth, ch = ui.container.clientHeight;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const canvas = document.createElement('canvas');
  canvas.width = Math.round(cw * dpr); canvas.height = Math.round(ch * dpr);
  const ctx = canvas.getContext('2d');
  const scale = Math.max(cw / video.videoWidth, ch / video.videoHeight);
  const dw = video.videoWidth * scale, dh = video.videoHeight * scale;
  ctx.drawImage(video, ((cw - dw) / 2) * dpr, ((ch - dh) / 2) * dpr, dw * dpr, dh * dpr);
  renderer.render(scene, camera);
  ctx.drawImage(renderer.domElement, 0, 0, canvas.width, canvas.height);

  const name = state.opts.name || '';
  const date = new Date().toLocaleString('es', { dateStyle: 'medium', timeStyle: 'short' });
  const stars = state.quiz.done ? ` · Reto ${state.quiz.score}/${state.exp.quiz.length} ⭐` : '';
  const bandH = 64 * dpr;
  ctx.fillStyle = 'rgba(30,27,75,.78)';
  ctx.fillRect(0, canvas.height - bandH, canvas.width, bandH);
  ctx.fillStyle = '#fff';
  ctx.font = `bold ${18 * dpr}px system-ui, sans-serif`;
  ctx.fillText(`${name || 'Mi tarea'} · ${state.exp.title}`, 16 * dpr, canvas.height - bandH + 27 * dpr);
  ctx.font = `${13 * dpr}px system-ui, sans-serif`;
  ctx.fillStyle = '#fcd34d';
  ctx.fillText(`Lámina Viva · ${date}${stars}`, 16 * dpr, canvas.height - bandH + 50 * dpr);

  flash(); sfx.shutter(); buzz(12);
  const blob = await new Promise((res) => canvas.toBlob(res, 'image/jpeg', 0.9));
  if (state.photoUrl) URL.revokeObjectURL(state.photoUrl);
  state.photoBlob = blob;
  state.photoUrl = URL.createObjectURL(blob);
  ui.photoPreview.src = state.photoUrl;
  show(ui.photoModal);
}
async function savePhoto() {
  if (!state.photoBlob) return;
  const safe = (state.opts.name || 'tarea').replace(/[^\p{L}\p{N}_-]+/gu, '_');
  const fileName = `LaminaViva_${safe}_${Date.now()}.jpg`;
  const file = new File([state.photoBlob], fileName, { type: 'image/jpeg' });
  if (navigator.canShare?.({ files: [file] })) {
    try { await navigator.share({ files: [file], title: state.exp.title }); return; }
    catch (e) { if (e.name === 'AbortError') return; }
  }
  const a = document.createElement('a');
  a.href = state.photoUrl; a.download = fileName;
  document.body.appendChild(a); a.click(); a.remove();
}

/* =============================================================================
   GESTOS: toque (objetos/papel/enfoque) · 2 dedos (tamaño y giro)
   ============================================================================= */
const raycaster = new THREE.Raycaster();
function tapAt(clientX, clientY) {
  const r = ui.container.getBoundingClientRect();
  const nx = (clientX - r.left) / r.width, ny = (clientY - r.top) / r.height;
  focusAt(nx, ny);
  if (!state.everFound || !state.inst?.pickables) return;
  raycaster.setFromCamera(new THREE.Vector2(nx * 2 - 1, -ny * 2 + 1), state.camera);
  const hits = raycaster.intersectObjects(state.inst.pickables.map((p) => p.object), true);
  for (const hit of hits) {
    for (let o = hit.object; o; o = o.parent) {
      const p = state.inst.pickables.find((pk) => pk.object === o);
      if (p) { buzz(8); p.onTap(state.inst.root.worldToLocal(hit.point.clone())); return; }
    }
  }
}
const pointers = new Map();
let pinch = null, tapCandidate = null;
function onPointerDown(ev) {
  pointers.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });
  if (pointers.size === 1) tapCandidate = { x: ev.clientX, y: ev.clientY, t: performance.now() };
  if (pointers.size === 2 && state.inst) {
    tapCandidate = null;
    const [a, b] = [...pointers.values()];
    pinch = { d: Math.hypot(b.x - a.x, b.y - a.y), ang: Math.atan2(b.y - a.y, b.x - a.x), scale: state.inst.root.scale.x, rot: state.inst.root.rotation.z };
  }
}
function onPointerMove(ev) {
  if (!pointers.has(ev.pointerId)) return;
  pointers.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });
  if (pinch && pointers.size === 2 && state.inst) {
    const [a, b] = [...pointers.values()];
    state.inst.root.scale.setScalar(THREE.MathUtils.clamp(pinch.scale * Math.hypot(b.x - a.x, b.y - a.y) / pinch.d, 0.5, 2.5));
    state.inst.root.rotation.z = pinch.rot - (Math.atan2(b.y - a.y, b.x - a.x) - pinch.ang);
    show(ui.btnResetView);
  }
}
function onPointerUp(ev) {
  pointers.delete(ev.pointerId);
  if (pointers.size < 2) pinch = null;
  if (tapCandidate && pointers.size === 0) {
    if (Math.hypot(ev.clientX - tapCandidate.x, ev.clientY - tapCandidate.y) < 12 && performance.now() - tapCandidate.t < 500) tapAt(ev.clientX, ev.clientY);
    tapCandidate = null;
  }
}
function resetView() {
  if (!state.inst) return;
  state.inst.root.scale.setScalar(1);
  state.inst.root.rotation.z = 0;
  hide(ui.btnResetView);
}

/* =============================================================================
   TEXTURA INICIAL (lámina en blanco y negro antes de capturar)
   ============================================================================= */
async function loadSheetTexture(exp) {
  try {
    const tex = await new THREE.TextureLoader().loadAsync(fresh(exp.target.image));
    tex.flipY = false; tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
    return tex;
  } catch {
    const c = document.createElement('canvas');
    c.width = 1024; c.height = Math.round(1024 * exp.target.aspect);
    exp.drawSheet?.(c.getContext('2d'), 1024);
    const tex = new THREE.CanvasTexture(c);
    tex.flipY = false; tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }
}

function buildActions() {
  ui.actionBar.innerHTML = '';
  for (const a of state.inst.actions || []) {
    const b = document.createElement('button');
    b.className = 'anim-chip';
    b.textContent = `${a.icon} ${a.label}`;
    b.addEventListener('click', () => { sfx.pop(); state.inst.runAction(a.id); });
    ui.actionBar.appendChild(b);
  }
}

/* =============================================================================
   API PÚBLICA
   ============================================================================= */
const loadExperience = async (sheet) => {
  // Lámina creada desde imágenes: su definición es un JSON (formas trazadas + textos)
  if (sheet.json) {
    const [{ makePopupExperience }, def] = await Promise.all([
      import('./experiences/common/popup.js?v=10'),
      fetch(sheet.json, { cache: 'no-cache' }).then((r) => r.json()),
    ]);
    return makePopupExperience(def);
  }
  return (await import(`./experiences/${sheet.experience}/index.js?v=10`)).default;
};

/** Precarga (caché HTTP) el marcador y la experiencia de una lámina. */
export async function prefetch(sheet) {
  const exp = await loadExperience(sheet);
  await Promise.all([fetch(fresh(exp.target.src)), fetch(fresh(exp.target.image))].map((p) => p.catch(() => {})));
}

/**
 * Abre la cámara con una lámina.
 * @param {{experience:string,title:string}} sheet  entrada del catálogo
 * @param {{name?:string, quality?:'normal'|'hd'|'alta'}} opts
 */
export async function start(sheet, opts = {}) {
  await stop();
  const my = ++session;
  const alive = () => my === session;
  state.sheet = sheet; state.opts = opts;
  const q = ENGINE.quality[opts.quality] || ENGINE.quality.hd;
  hide(ui.error); hide(ui.hud); show(ui.loading);
  ui.scanGuide.classList.remove('hidden-soft');
  document.getElementById('scan-thumb').src = sheet.thumb || '';
  document.getElementById('scan-name').textContent = sheet.title || 'Lámina';
  try {
    setLoading('Abriendo la cámara…', 12);
    // Todo en paralelo: experiencia, permiso de cámara, marcador y textura inicial (antes iban en cadena)
    const expP = loadExperience(sheet);
    const markerP = expP.then((e) => urlExists(fresh(e.target.src)));
    const textureP = expP.then(loadSheetTexture);
    const [exp, , hasMarker] = await Promise.all([expP, preflightCamera(), markerP]);
    if (!alive()) return;
    state.exp = exp;
    ui.hudTitle.textContent = exp.title;
    if (!hasMarker) {
      const e = new Error(`Falta el marcador ${exp.target.src}. Genera la lámina con tools/compilar-lamina.mjs.`);
      e.name = 'MissingTarget'; throw e;
    }

    const mindar = new MindARThree({
      container: ui.container, imageTargetSrc: fresh(exp.target.src), maxTrack: 1,
      uiLoading: 'no', uiScanning: 'no', uiError: 'no', ...ENGINE.tracking,
    });
    const { renderer, scene, camera } = mindar;
    Object.assign(state, { mindar, renderer, scene, camera });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, q.dpr));
    const anchor = mindar.addAnchor(0);
    state.anchor = anchor;

    setLoading('Preparando tu lámina…', 45);
    await withCameraQuality(mindar, q, () => mindar.start());
    setLoading('Despertando a los personajes…', 80);
    if (!alive()) { await mindar.stop(); return; }
    const [rw, rh] = mindar.video.realSize?.() || [mindar.video.videoWidth, mindar.video.videoHeight];
    console.info(`[AR] cámara ${rw}x${rh} · tracking ${mindar.video.videoWidth}x${mindar.video.videoHeight} · dpr ${renderer.getPixelRatio()}`);

    const dims = mindar.controller?.markerDimensions?.[0];
    const aspect = dims ? dims[1] / dims[0] : exp.target.aspect;

    // Escenario persistente (ver updateStage): la escena NO desaparece al perder la lámina
    const stage = new THREE.Group();
    stage.matrixAutoUpdate = false;
    stage.visible = false;
    scene.add(stage);
    state.stage = stage;
    listenGyro();

    // Luz sin sombras dinámicas (más rápido en móvil)
    // luz lateral marcada: resalta el volumen de las figuras infladas
    stage.add(new THREE.HemisphereLight(0xffffff, 0x8f88b8, 1.35));
    const sun = new THREE.DirectionalLight(0xffffff, 2.0);
    sun.position.set(0.55, -0.7, 1.1);
    stage.add(sun, sun.target);

    state.colorizer = new LiveColorizer({
      renderer, camera, anchorGroup: anchor.group, video: mindar.video, container: ui.container, aspect,
      settings: { ...ENGINE.coloring, textureSize: q.tex, paperWhitePoints: exp.paperWhitePoints },
    });
    state.particles = new Particles(stage, 300);

    const sheetTexture = await textureP;
    if (!alive()) return;
    state.inst = await exp.create({
      THREE, anchorGroup: stage, aspect, sheetTexture, camera,   // camera: las figuras se orientan hacia el celular
      particles: state.particles, sfx, say, stopSpeech, toast,
      hud: {
        show(score, secs) {
          ui.gameHud.classList.remove('hidden');
          ui.gameScore.textContent = score;
          ui.gameTime.textContent = Math.max(0, Math.ceil(secs));
          const pill = ui.gameScore.parentElement;
          pill.classList.remove('bump'); void pill.offsetWidth; pill.classList.add('bump');
        },
        time(secs) { ui.gameTime.textContent = Math.max(0, Math.ceil(secs)); },
        hide() { ui.gameHud.classList.add('hidden'); },
      },
      best: (key, value) => {
        try {
          const k = `lv-best-${exp.id}-${key}`, prev = Number(localStorage.getItem(k) || 0);
          if (value > prev) localStorage.setItem(k, String(value));
          return Math.max(prev, value);
        } catch { return value; }
      },
    });
    if (!alive()) return;
    stage.add(state.inst.root);
    buildHotspots();
    buildActions();
    buildInfoSheet();

    if (DEBUG) {
      const g = new THREE.PlaneGeometry(1, aspect);
      const uv = g.attributes.uv;
      for (let i = 0; i < uv.count; i++) uv.setY(i, 1 - uv.getY(i));
      const overlay = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ map: state.colorizer.texture, transparent: true, opacity: 0.55, depthWrite: false }));
      overlay.position.z = 0.002;
      anchor.group.add(overlay);
      state.liveMode = true;
    }

    if (DEBUG) window.__lv = { get state() { return state; } };

    anchor.onTargetFound = () => {
      if (DEBUG) console.info('[AR] lámina detectada');
      if (state.everFound) state.recover = 0.5;      // re-anclaje suave
      state.targetVisible = true;
      ui.scanGuide.classList.add('hidden-soft');
      state.inst.onTargetFound?.();
      // Como en las apps de colorear: los colores se capturan solos (con el celular quieto)
      const stale = performance.now() - state.lastCapture > ENGINE.autoCaptureEveryMs;
      if (!state.liveMode && (!state.colorsApplied || stale)) requestCapture(true);
    };
    anchor.onTargetLost = () => {
      state.targetVisible = false;
      state.colorizer.resetStability();
      state.capture.pending = false;
      setCaptureUI(false);
      // Las figuras siguen en pantalla: solo se muestra la guía si nunca se vio la lámina
      if (!state.everFound) ui.scanGuide.classList.remove('hidden-soft');
      state.inst.onTargetLost?.();
    };

    [ui.btnCapture, ui.btnActions, ui.btnAudio].forEach((b) => { b.disabled = false; });
    ui.btnQuiz.disabled = !exp.quiz?.length;

    const clock = new THREE.Clock();
    renderer.setAnimationLoop(() => {
      const dt = Math.min(clock.getDelta(), 0.1);
      updateStage(dt);
      if (state.everFound) {
        const s = stage.matrix.getMaxScaleOnAxis();
        if (Math.abs(s - state.anchorScale) / s > 0.02) { state.anchorScale = s; state.particles.setScale(s); }
      }
      if (state.targetVisible) {
        if (state.colorizer.updatePose()) {
          if (state.liveMode) state.colorizer.renderWarp();
          if (state.capture.pending) handlePendingCapture();
          // Mientras la lámina siga a la vista, se re-capturan los colores cada pocos segundos:
          // lo que el niño pinta ahora aparece en el 3D sin tocar nada
          else if (!state.liveMode && state.colorsApplied && performance.now() - state.lastCapture > ENGINE.autoCaptureEveryMs) requestCapture(true);
        }
      }
      state.inst.update(dt, clock.elapsedTime);
      state.particles.update(dt);
      updateHotspots();
      renderer.render(scene, camera);
    });

    setLoading('¡Listo!', 100);
    hide(ui.loading); show(ui.hud);
    // Ayuda si la lámina no aparece (Design Craft: errores útiles, no silencio)
    for (const [ms, msg] of [
      [9000, `¿No aparece nada? Revisa que tengas impresa «${sheet.title}» y que se vea completa, con su marco.`],
      [22000, 'Consejo: acerca un poco el celular, evita reflejos y que haya buena luz. Si es otra lámina, toca «Cambiar».'],
    ]) setTimeout(() => { if (alive() && !state.everFound) toast(msg, 6500); }, ms);
  } catch (err) {
    if (!alive()) return;
    console.error('[AR] Error de inicio', err);
    await stop(false);
    hide(ui.loading);
    ui.errorText.textContent = cameraErrorMessage(err);
    show(ui.error);
  }
}

/** Apaga cámara, render y audio. */
export async function stop(invalidate = true) {
  if (invalidate) session++;
  const s = state;
  stopSpeech();
  if (isMusicOn()) { setMusic(false); ui.btnMusic.setAttribute('aria-pressed', 'false'); }
  try { s.renderer?.setAnimationLoop(null); } catch { /* */ }
  try { if (s.mindar?.video?.srcObject) await s.mindar.stop(); } catch { /* */ }
  s.colorizer?.dispose();
  s.renderer?.dispose();
  s.renderer?.forceContextLoss?.();
  if (s.photoUrl) URL.revokeObjectURL(s.photoUrl);
  ui.container.innerHTML = '';
  ui.hotspotLayer.innerHTML = '';
  ui.colorStatus.classList.remove('show');
  [ui.hud, ui.loading, ui.quiz, ui.photoModal, ui.actionBar, ui.gameHud, ui.btnResetView].forEach(hide);
  closeInfo();
  state = freshState();
  setLabels(false);
}

/* =============================================================================
   EVENTOS (una sola vez)
   ============================================================================= */
ui.btnRetry.addEventListener('click', () => state.sheet && start(state.sheet, state.opts));
ui.container.addEventListener('pointerdown', onPointerDown);
ui.container.addEventListener('pointermove', onPointerMove);
ui.container.addEventListener('pointerup', onPointerUp);
ui.container.addEventListener('pointercancel', onPointerUp);
ui.btnResetView.addEventListener('click', resetView);
document.getElementById('scan-change').addEventListener('click', () => window.dispatchEvent(new Event('lv:pick-sheet')));
ui.btnCapture.addEventListener('click', () => requestCapture(false));
ui.btnActions.addEventListener('click', () => {
  const open = ui.actionBar.classList.toggle('hidden') === false;
  ui.btnActions.setAttribute('aria-pressed', String(open));
});
ui.btnAudio.addEventListener('click', () => {
  if (state.speaking) { stopSpeech(); return; }
  if (state.exp) { say(state.exp.intro); setAudioBtn(true); }
});
ui.btnQuiz.addEventListener('click', openQuiz);
ui.quizClose.addEventListener('click', () => { hide(ui.quiz); stopSpeech(); });
ui.quizNext.addEventListener('click', nextQuestion);
ui.quizRetry.addEventListener('click', () => { Object.assign(state.quiz, { i: 0, score: 0, done: false, results: [] }); renderQuestion(); });
ui.quizSay.addEventListener('click', () => { const q = state.exp?.quiz?.[state.quiz.i]; if (q) say(q.q); });
ui.btnLabels.addEventListener('click', () => {
  setLabels(!state.labelsOn);
  if (state.labelsOn) { closeInfo(); toast('Toca un nombre para aprender más 🏷️'); }
});
ui.btnMusic.addEventListener('click', () => ui.btnMusic.setAttribute('aria-pressed', String(setMusic(!isMusicOn()))));
ui.btnInfo.addEventListener('click', () => (ui.infoSheet.classList.contains('open') ? closeInfo() : openInfo()));
ui.infoHandle.addEventListener('click', closeInfo);
ui.btnPhoto.addEventListener('click', takePhoto);
ui.btnPhotoShare.addEventListener('click', savePhoto);
ui.btnPhotoClose.addEventListener('click', () => hide(ui.photoModal));
document.addEventListener('visibilitychange', () => {
  if (document.hidden) { stopSpeech(); if (isMusicOn()) { setMusic(false); ui.btnMusic.setAttribute('aria-pressed', 'false'); } }
});
if ('speechSynthesis' in window) speechSynthesis.getVoices();
