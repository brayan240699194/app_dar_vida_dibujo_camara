/* =============================================================================
   LÁMINA "LA MARIPOSA" — definición geométrica ÚNICA (fuente de verdad)
   -----------------------------------------------------------------------------
   Este archivo NO depende de Three.js. Lo usan:
     • tools/generar-lamina.html  → dibuja la lámina (PNG para imprimir y para el .mind)
     • ./index.js                 → construye el modelo 3D con las MISMAS formas
   Como el ala 3D se triangula a partir del mismo contorno que se imprime, cada
   vértice conoce su posición exacta en la hoja: el mapeo UV es perfecto por diseño.

   Sistema de coordenadas "hoja": x ∈ [0,1] (ancho), y ∈ [0,ASPECT] (alto),
   origen ARRIBA-IZQUIERDA, y hacia abajo (como un canvas).
   UV correspondiente (convención glTF): u = x, v = y / ASPECT.
   ============================================================================= */
import { drawFrame } from '../common/frame.js';

export const ASPECT = 1.414;           // A4 vertical (alto / ancho)
export const FRAME_OUT = 0.03;         // borde exterior del marco
export const FRAME_IN = 0.085;         // borde interior del marco
const BAND = (FRAME_OUT + FRAME_IN) / 2;

/* ----------------------------- utilidades ----------------------------- */
function cr(p0, p1, p2, p3, t) {
  const t2 = t * t, t3 = t2 * t;
  const f = (a, b, c, d) => 0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3);
  return [f(p0[0], p1[0], p2[0], p3[0]), f(p0[1], p1[1], p2[1], p3[1])];
}
/** Curva Catmull-Rom que pasa por los puntos de control (cerrada o abierta). */
export function spline(ctrl, closed = true, seg = 10) {
  const n = ctrl.length, out = [];
  const count = closed ? n : n - 1;
  for (let i = 0; i < count; i++) {
    const p0 = ctrl[closed ? (i - 1 + n) % n : Math.max(i - 1, 0)];
    const p1 = ctrl[i], p2 = ctrl[(i + 1) % n];
    const p3 = ctrl[closed ? (i + 2) % n : Math.min(i + 2, n - 1)];
    for (let k = 0; k < seg; k++) out.push(cr(p0, p1, p2, p3, k / seg));
  }
  if (!closed) out.push(ctrl[n - 1]);
  return out;
}
const mirror = (pts) => pts.map(([x, y]) => [1 - x, y]).reverse();
const centroid = (pts) => pts.reduce((a, p) => [a[0] + p[0] / pts.length, a[1] + p[1] / pts.length], [0, 0]);
const scaleAbout = (pts, c, k) => pts.map(([x, y]) => [c[0] + (x - c[0]) * k, c[1] + (y - c[1]) * k]);

/** Hoja/pétalo alargado de base→punta, ancho máx. w. */
function almond(base, tip, w, n = 18, sharp = 0.8) {
  const dx = tip[0] - base[0], dy = tip[1] - base[1];
  const len = Math.hypot(dx, dy), ux = dx / len, uy = dy / len, px = -uy, py = ux;
  const side = (sgn) => Array.from({ length: n + 1 }, (_, i) => {
    const t = i / n, hw = (w / 2) * Math.pow(Math.sin(Math.PI * t), sharp);
    return [base[0] + ux * len * t + px * hw * sgn, base[1] + uy * len * t + py * hw * sgn];
  });
  const a = side(1), b = side(-1).reverse();
  return [...a.slice(0, -1), ...b.slice(0, -1)];
}

/* ============================== MARIPOSA ============================== */
const foreR = spline([
  [0.517, 0.47], [0.53, 0.39], [0.58, 0.31], [0.67, 0.255], [0.78, 0.232], [0.865, 0.255],
  [0.878, 0.32], [0.845, 0.40], [0.77, 0.475], [0.66, 0.525], [0.56, 0.535], [0.518, 0.52],
], true, 10).map(([x, y]) => [Math.max(x, 0.5155), y]);
const hindR = spline([
  [0.518, 0.545], [0.58, 0.545], [0.68, 0.565], [0.77, 0.61], [0.80, 0.675], [0.775, 0.74],
  [0.71, 0.79], [0.63, 0.805], [0.575, 0.775], [0.54, 0.71], [0.52, 0.63],
], true, 10).map(([x, y]) => [Math.max(x, 0.5155), y]);

export const BUTTERFLY = {
  center: [0.5, 0.53],            // centro del cuerpo (pivote del modelo)
  hinge: 0.015,                   // distancia del eje de las alas al centro
  wings: { foreR, hindR, foreL: mirror(foreR), hindL: mirror(hindR) },
  body: { cx: 0.5, cy: 0.53, rx: 0.022, ry: 0.13 },
  head: { cx: 0.5, cy: 0.383, r: 0.027 },
  antennaR: spline([[0.508, 0.362], [0.522, 0.318], [0.545, 0.286], [0.566, 0.272]], false, 8),
  spotsR: [
    { cx: 0.76, cy: 0.33, r: 0.042, inner: 0.018 },
    { cx: 0.64, cy: 0.42, r: 0.022 },
    { cx: 0.70, cy: 0.46, r: 0.018 },
    { cx: 0.70, cy: 0.68, r: 0.035, inner: 0.015 },
    { cx: 0.60, cy: 0.63, r: 0.018 },
  ],
};
BUTTERFLY.antennaL = mirror(BUTTERFLY.antennaR).reverse();

/* ================================ FLOR ================================ */
const FC = [0.27, 0.975];
export const FLOWER = {
  center: FC,
  centerR: 0.04,
  petals: Array.from({ length: 6 }, (_, i) => {
    const a = (-90 + i * 60) * Math.PI / 180, r0 = 0.03, L = 0.105;
    const base = [FC[0] + Math.cos(a) * r0, FC[1] + Math.sin(a) * r0];
    const tip = [FC[0] + Math.cos(a) * (r0 + L), FC[1] + Math.sin(a) * (r0 + L)];
    return { angle: a, base, tip, points: almond(base, tip, 0.068, 16, 0.6) };
  }),
  stem: spline([[0.27, 1.015], [0.262, 1.07], [0.272, 1.14], [0.262, 1.205]], false, 10),
  leaves: [
    { base: [0.266, 1.10], tip: [0.175, 1.06], w: 0.045 },
    { base: [0.268, 1.15], tip: [0.36, 1.115], w: 0.045 },
  ].map((l) => ({ ...l, points: almond(l.base, l.tip, l.w, 14) })),
};

/* ============================ HOJA + ORUGA ============================ */
const LB = [0.47, 1.17], LT = [0.88, 1.0];
export const LEAF = { base: LB, tip: LT, w: 0.15, points: almond(LB, LT, 0.15, 24, 0.75) };
export const CATERPILLAR = (() => {
  const dx = LT[0] - LB[0], dy = LT[1] - LB[1], len = Math.hypot(dx, dy);
  const ux = dx / len, uy = dy / len, px = -uy, py = ux;
  const segs = Array.from({ length: 7 }, (_, i) => {
    const t = 0.22 + i * 0.095, off = -0.012 + Math.sin(i * 1.3) * 0.006;
    return { cx: LB[0] + ux * len * t + px * off, cy: LB[1] + uy * len * t + py * off, r: i === 6 ? 0.031 : 0.025 };
  });
  return { segs, dir: [ux, uy] };
})();

/* ========================= CICLO DE VIDA (iconos) ========================= */
const ROW_Y = 1.266;
export const LIFECYCLE = {
  y: ROW_Y,
  egg: { cx: 0.2, cy: ROW_Y, rx: 0.014, ry: 0.019 },
  larva: { cx: 0.4, cy: ROW_Y },
  chrysalis: { cx: 0.6, cy: ROW_Y, h: 0.05, w: 0.022 },
  adult: { cx: 0.8, cy: ROW_Y },
  labels: ['Huevo', 'Oruga', 'Crisálida', 'Mariposa'],
};
/** Perfil de la crisálida (lágrima) — usado en 2D y en el torno 3D. r(t), t: 0 arriba → 1 abajo */
export const chrysalisRadius = (t) => Math.max(0.0005, Math.sin(Math.PI * Math.pow(t, 0.75)) * (1 - 0.35 * t));

/* ===================== PUNTOS DE PAPEL BLANCO ===================== */
// Centro de cada lado del marco: zonas reservadas sin decoración ni color.
const WHITE_ZONES = [[BAND, ASPECT / 2], [1 - BAND, ASPECT / 2], [0.5, BAND], [0.5, ASPECT - BAND]];
/** En coordenadas (s,t) de la lámina: s 0→1 izq→der, t 0→1 abajo→arriba (las que usa el shader). */
export const PAPER_WHITE_POINTS = WHITE_ZONES.map(([x, y]) => [x, 1 - y / ASPECT]);

/* =============================================================================
   DIBUJO 2D DE LA LÁMINA
   ============================================================================= */
/**
 * Dibuja la lámina completa en un contexto 2D.
 * @param {CanvasRenderingContext2D} ctx
 * @param {number} W  ancho en píxeles (alto = W · ASPECT)
 */
export function drawSheet(ctx, W) {
  const H = W * ASPECT, S = (v) => v * W;
  ctx.save();
  ctx.fillStyle = '#fff';
  ctx.fillRect(0, 0, W, H);
  ctx.lineJoin = 'round';
  ctx.lineCap = 'round';
  ctx.strokeStyle = '#000';
  ctx.fillStyle = '#000';

  const poly = (pts, close = true) => {
    ctx.beginPath();
    pts.forEach(([x, y], i) => (i ? ctx.lineTo(S(x), S(y)) : ctx.moveTo(S(x), S(y))));
    if (close) ctx.closePath();
  };
  const circle = (cx, cy, r) => { ctx.beginPath(); ctx.arc(S(cx), S(cy), S(r), 0, Math.PI * 2); };
  const ellipse = (cx, cy, rx, ry, rot = 0) => { ctx.beginPath(); ctx.ellipse(S(cx), S(cy), S(rx), S(ry), rot, 0, Math.PI * 2); };
  const lw = (v) => (ctx.lineWidth = S(v));
  const strokeWhite = () => { ctx.fillStyle = '#fff'; ctx.fill(); ctx.fillStyle = '#000'; ctx.stroke(); };

  /* ---------- Marco y título (comunes: motivos en contorno, poca tinta) ---------- */
  drawFrame(ctx, W, { seed: 20261120, title: 'LA MARIPOSA', subtitle: 'Colorea · Escanea · ¡Dale vida!' });
  ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  ctx.fillStyle = '#000'; ctx.strokeStyle = '#000';

  /* ---------- Mariposa ---------- */
  const B = BUTTERFLY;
  for (const side of ['R', 'L']) {
    const fore = B.wings[`fore${side}`], hind = B.wings[`hind${side}`];
    const mx = side === 'R' ? (x) => x : (x) => 1 - x;
    for (const w of [hind, fore]) {
      lw(0.0045); poly(w); strokeWhite();
      lw(0.003); poly(scaleAbout(w, centroid(w), 0.7)); ctx.stroke();   // banda del borde
    }
    // venas
    lw(0.0025);
    const inner = scaleAbout(fore, centroid(fore), 0.7);
    for (const idx of [0.18, 0.32, 0.48]) {
      const p = inner[Math.floor(idx * inner.length)];
      ctx.beginPath(); ctx.moveTo(S(mx(0.522)), S(0.47)); ctx.quadraticCurveTo(S((mx(0.522) + p[0]) / 2), S(0.43), S(p[0]), S(p[1])); ctx.stroke();
    }
    for (const sp of B.spotsR) {
      lw(0.003); circle(mx(sp.cx), sp.cy, sp.r); ctx.stroke();
      if (sp.inner) { circle(mx(sp.cx), sp.cy, sp.inner); ctx.stroke(); }
    }
    // antena
    lw(0.0045); poly(side === 'R' ? B.antennaR : B.antennaL, false); ctx.stroke();
    const tip = (side === 'R' ? B.antennaR : B.antennaL).at(-1);
    circle(tip[0], tip[1], 0.011); ctx.fill();
  }
  lw(0.0045);
  ellipse(B.body.cx, B.body.cy, B.body.rx, B.body.ry); strokeWhite();
  lw(0.0025);
  for (let k = 1; k <= 6; k++) {               // anillos del abdomen
    const y = B.body.cy - B.body.ry + (k * 2 * B.body.ry) / 7;
    const half = B.body.rx * Math.sqrt(1 - ((y - B.body.cy) / B.body.ry) ** 2);
    ctx.beginPath(); ctx.moveTo(S(0.5 - half), S(y)); ctx.quadraticCurveTo(S(0.5), S(y + 0.008), S(0.5 + half), S(y)); ctx.stroke();
  }
  lw(0.0045); circle(B.head.cx, B.head.cy, B.head.r); strokeWhite();
  circle(0.49, 0.38, 0.006); ctx.fill(); circle(0.51, 0.38, 0.006); ctx.fill();

  /* ---------- Flor ---------- */
  const F = FLOWER;
  lw(0.0045);
  // tallo (doble línea)
  for (const off of [-0.006, 0.006]) { poly(F.stem.map(([x, y]) => [x + off, y]), false); ctx.stroke(); }
  for (const l of F.leaves) {
    poly(l.points); strokeWhite();
    lw(0.0025); ctx.beginPath(); ctx.moveTo(S(l.base[0]), S(l.base[1])); ctx.lineTo(S(l.tip[0]), S(l.tip[1])); ctx.stroke(); lw(0.0045);
  }
  for (const p of F.petals) {
    poly(p.points); strokeWhite();
    lw(0.0025);
    const mid = [p.base[0] + (p.tip[0] - p.base[0]) * 0.25, p.base[1] + (p.tip[1] - p.base[1]) * 0.25];
    const end = [p.base[0] + (p.tip[0] - p.base[0]) * 0.75, p.base[1] + (p.tip[1] - p.base[1]) * 0.75];
    ctx.beginPath(); ctx.moveTo(S(mid[0]), S(mid[1])); ctx.lineTo(S(end[0]), S(end[1])); ctx.stroke();
    lw(0.0045);
  }
  circle(F.center[0], F.center[1], F.centerR); strokeWhite();
  for (let k = 0; k < 8; k++) {
    const a = (k * Math.PI) / 4;
    circle(F.center[0] + Math.cos(a) * 0.022, F.center[1] + Math.sin(a) * 0.022, 0.004); ctx.fill();
  }
  circle(F.center[0], F.center[1], 0.004); ctx.fill();

  /* ---------- Hoja grande + oruga ---------- */
  lw(0.0045); poly(LEAF.points); strokeWhite();
  lw(0.0025);
  ctx.beginPath(); ctx.moveTo(S(LEAF.base[0]), S(LEAF.base[1])); ctx.lineTo(S(LEAF.tip[0]), S(LEAF.tip[1])); ctx.stroke();
  const C = CATERPILLAR, [dx, dy] = C.dir;
  C.segs.forEach((s, i) => {
    // patitas
    lw(0.003);
    ctx.beginPath(); ctx.moveTo(S(s.cx - dy * s.r * 0.9), S(s.cy + dx * s.r * 0.9)); ctx.lineTo(S(s.cx - dy * s.r * 1.25), S(s.cy + dx * s.r * 1.25)); ctx.stroke();
    lw(0.0045); circle(s.cx, s.cy, s.r); strokeWhite();
    if (i < 6) { // franja
      lw(0.0025); ctx.beginPath(); ctx.arc(S(s.cx), S(s.cy), S(s.r * 0.55), Math.atan2(dy, dx) - 1.2, Math.atan2(dy, dx) + 1.2); ctx.stroke();
    }
  });
  const h = C.segs[6];
  circle(h.cx + dx * 0.008 - dy * 0.009, h.cy + dy * 0.008 + dx * 0.009 - 0.004, 0.005); ctx.fill();
  circle(h.cx + dx * 0.008 + dy * 0.009, h.cy + dy * 0.008 - dx * 0.009 - 0.004, 0.005); ctx.fill();
  lw(0.003);
  ctx.beginPath(); ctx.arc(S(h.cx + dx * 0.012), S(h.cy + dy * 0.012), S(0.012), Math.atan2(dy, dx) - 0.9, Math.atan2(dy, dx) + 0.9); ctx.stroke();
  for (const sg of [-1, 1]) {
    ctx.beginPath(); ctx.moveTo(S(h.cx + dx * h.r * 0.6 + sg * -dy * 0.012), S(h.cy + dy * h.r * 0.6 + sg * dx * 0.012));
    ctx.lineTo(S(h.cx + dx * h.r * 1.5 + sg * -dy * 0.022), S(h.cy + dy * h.r * 1.5 + sg * dx * 0.022)); ctx.stroke();
  }

  /* ---------- Ciclo de vida ---------- */
  const L = LIFECYCLE;
  lw(0.0035);
  ellipse(L.egg.cx, L.egg.cy, L.egg.rx, L.egg.ry); strokeWhite();
  ellipse(L.egg.cx - 0.026, L.egg.cy + 0.008, 0.008, 0.011); strokeWhite();
  ellipse(L.egg.cx + 0.025, L.egg.cy + 0.01, 0.007, 0.01); strokeWhite();
  for (let k = 0; k < 4; k++) { circle(L.larva.cx - 0.027 + k * 0.018, L.larva.cy + Math.sin(k * 1.4) * 0.004, k === 3 ? 0.012 : 0.01); strokeWhite(); }
  const ch = L.chrysalis;
  ctx.beginPath(); ctx.moveTo(S(ch.cx), S(ch.cy - ch.h / 2 - 0.012)); ctx.lineTo(S(ch.cx), S(ch.cy - ch.h / 2)); ctx.stroke();
  const prof = [];
  for (let i = 0; i <= 20; i++) prof.push([ch.cx + chrysalisRadius(i / 20) * ch.w, ch.cy - ch.h / 2 + (i / 20) * ch.h]);
  for (let i = 20; i >= 0; i--) prof.push([ch.cx - chrysalisRadius(i / 20) * ch.w, ch.cy - ch.h / 2 + (i / 20) * ch.h]);
  poly(prof); strokeWhite();
  const a = L.adult;
  for (const sg of [-1, 1]) {
    ellipse(a.cx + sg * 0.016, a.cy - 0.008, 0.016, 0.011, sg * 0.5); strokeWhite();
    ellipse(a.cx + sg * 0.013, a.cy + 0.012, 0.011, 0.008, -sg * 0.5); strokeWhite();
  }
  ellipse(a.cx, a.cy, 0.004, 0.02); ctx.fill();
  // flechas
  lw(0.003);
  for (const x of [0.3, 0.5, 0.7]) {
    ctx.beginPath(); ctx.moveTo(S(x - 0.035), S(L.y)); ctx.lineTo(S(x + 0.035), S(L.y));
    ctx.moveTo(S(x + 0.022), S(L.y - 0.01)); ctx.lineTo(S(x + 0.035), S(L.y)); ctx.lineTo(S(x + 0.022), S(L.y + 0.01)); ctx.stroke();
  }
  ctx.font = `700 ${S(0.017)}px "Segoe UI", Arial, sans-serif`;
  L.labels.forEach((t, i) => ctx.fillText(t, S(0.2 + i * 0.2), S(1.317)));

  ctx.restore();
}
