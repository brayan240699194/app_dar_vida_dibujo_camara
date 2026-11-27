/* =============================================================================
   EFECTOS DE SONIDO Y MÚSICA SINTETIZADOS (Web Audio API)
   Sin archivos de audio: todo se genera en tiempo real → cero peso de descarga.
   El AudioContext debe crearse/reanudarse dentro de un gesto del usuario (iOS).
   ============================================================================= */
let ctx = null, master = null, musicGain = null, musicTimer = 0;
let musicOn = false;

export function unlockAudio() {
  if (!ctx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    ctx = new AC();
    master = ctx.createGain(); master.gain.value = 0.6; master.connect(ctx.destination);
    musicGain = ctx.createGain(); musicGain.gain.value = 0.0; musicGain.connect(master);
  }
  if (ctx.state === 'suspended') ctx.resume();
}

function tone({ freq = 440, to = null, dur = 0.2, type = 'sine', vol = 0.3, delay = 0, out = master }) {
  if (!ctx) return;
  const t0 = ctx.currentTime + delay;
  const o = ctx.createOscillator(), g = ctx.createGain();
  o.type = type;
  o.frequency.setValueAtTime(freq, t0);
  if (to) o.frequency.exponentialRampToValueAtTime(to, t0 + dur);
  g.gain.setValueAtTime(0.0001, t0);
  g.gain.exponentialRampToValueAtTime(vol, t0 + 0.015);
  g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
  o.connect(g); g.connect(out);
  o.start(t0); o.stop(t0 + dur + 0.05);
}

function noise({ dur = 0.15, vol = 0.15, delay = 0, freq = 2000 }) {
  if (!ctx) return;
  const t0 = ctx.currentTime + delay;
  const buf = ctx.createBuffer(1, Math.ceil(ctx.sampleRate * dur), ctx.sampleRate);
  const d = buf.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / d.length);
  const src = ctx.createBufferSource(); src.buffer = buf;
  const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = freq; f.Q.value = 1.2;
  const g = ctx.createGain(); g.gain.value = vol;
  src.connect(f); f.connect(g); g.connect(master);
  src.start(t0);
}

export const sfx = {
  pop: () => tone({ freq: 300, to: 900, dur: 0.12, type: 'triangle', vol: 0.35 }),
  sparkle: () => [1318, 1568, 1976, 2637].forEach((f, i) => tone({ freq: f, dur: 0.25, vol: 0.12, delay: i * 0.06 })),
  whoosh: () => noise({ dur: 0.35, vol: 0.25, freq: 900 }),
  flutter: () => [0, 0.07, 0.14].forEach((d) => noise({ dur: 0.05, vol: 0.12, delay: d, freq: 3000 })),
  boing: () => tone({ freq: 180, to: 520, dur: 0.3, type: 'sine', vol: 0.3 }),
  giggle: () => [700, 900, 760, 980].forEach((f, i) => tone({ freq: f, to: f * 1.15, dur: 0.09, type: 'square', vol: 0.05, delay: i * 0.1 })),
  munch: () => [0, 0.18, 0.36].forEach((d) => noise({ dur: 0.08, vol: 0.2, delay: d, freq: 600 })),
  success: () => [523, 659, 784, 1046].forEach((f, i) => tone({ freq: f, dur: 0.3, type: 'triangle', vol: 0.2, delay: i * 0.09 })),
  error: () => tone({ freq: 300, to: 160, dur: 0.35, type: 'sawtooth', vol: 0.08 }),
  shutter: () => noise({ dur: 0.08, vol: 0.3, freq: 4000 }),
};

/* ---------- Música ambiental: arpegios pentatónicos aleatorios ---------- */
const SCALE = [392, 440, 523.25, 587.33, 659.25, 783.99, 880];
function scheduleMusic() {
  if (!musicOn || !ctx) return;
  const n = SCALE[Math.floor(Math.random() * SCALE.length)];
  tone({ freq: n, dur: 1.2, type: 'sine', vol: 0.5, out: musicGain });
  if (Math.random() < 0.35) tone({ freq: n / 2, dur: 1.8, type: 'triangle', vol: 0.35, out: musicGain });
  musicTimer = setTimeout(scheduleMusic, 380 + Math.random() * 420);
}
export function setMusic(on) {
  unlockAudio();
  if (!ctx) return false;
  musicOn = on;
  musicGain.gain.setTargetAtTime(on ? 0.12 : 0.0, ctx.currentTime, 0.4);
  clearTimeout(musicTimer);
  if (on) scheduleMusic();
  return on;
}
export const isMusicOn = () => musicOn;
