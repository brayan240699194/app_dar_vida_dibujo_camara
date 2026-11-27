/* =============================================================================
   UTILIDADES COMUNES DE LÁMINAS (sin Three.js: las usa también el generador)
   -----------------------------------------------------------------------------
   • Marco de motivos en CONTORNO (poca tinta): lo que la cámara usa para RECONOCER
     la lámina. Cada lámina usa su propia semilla → cada marco es único. Nada de
     zonas negras sólidas: se gastaba mucha tinta al imprimir.
   • Zonas blancas de referencia (balance de blancos), iguales en todas las láminas.
   • Dibujo de láminas "pop-up" a partir de una definición de datos.
   Coordenadas de hoja: x ∈ [0,1], y ∈ [0,ASPECT], origen arriba-izquierda.
   ============================================================================= */
export const ASPECT = 1.414;
export const FRAME_OUT = 0.03;
export const FRAME_IN = 0.085;
const BAND = (FRAME_OUT + FRAME_IN) / 2;
export const WHITE_ZONES = [[BAND, ASPECT / 2], [1 - BAND, ASPECT / 2], [0.5, BAND], [0.5, ASPECT - BAND]];
export const PAPER_WHITE_POINTS = WHITE_ZONES.map(([x, y]) => [x, 1 - y / ASPECT]);

/* ------------------------------ geometría 2D ------------------------------ */
export function mulberry32(a) {
  return () => {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export const seedOf = (s) => [...s].reduce((h, c) => (Math.imul(h ^ c.charCodeAt(0), 16777619) >>> 0), 2166136261);
const D = Math.PI / 180;
export const circlePts = (cx, cy, rx, ry = rx, n = 48, rot = 0) =>
  Array.from({ length: n }, (_, i) => { const a = rot + (i / n) * Math.PI * 2; return [cx + Math.cos(a) * rx, cy + Math.sin(a) * ry]; });
export const polygonPts = (cx, cy, r, sides, rotDeg = -90) => circlePts(cx, cy, r, r, sides, rotDeg * D);
export const starPts = (cx, cy, r1, r2, n = 5, rotDeg = -90) =>
  Array.from({ length: n * 2 }, (_, i) => { const r = i % 2 ? r2 : r1, a = rotDeg * D + (i * Math.PI) / n; return [cx + Math.cos(a) * r, cy + Math.sin(a) * r]; });
export const rectPts = (x0, y0, x1, y1) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
/** Unidad [0,1]² (y hacia abajo) → caja (x0,y0,w,h). Útil para letras y siluetas. */
export const fit = (pts, x0, y0, w, h) => pts.map(([x, y]) => [x0 + x * w, y0 + y * h]);
export function spline(ctrl, closed = true, seg = 10) {
  const n = ctrl.length, out = [];
  const f = (a, b, c, d, t) => 0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t * t * t);
  for (let i = 0; i < (closed ? n : n - 1); i++) {
    const p0 = ctrl[closed ? (i - 1 + n) % n : Math.max(i - 1, 0)], p1 = ctrl[i], p2 = ctrl[(i + 1) % n], p3 = ctrl[closed ? (i + 2) % n : Math.min(i + 2, n - 1)];
    for (let k = 0; k < seg; k++) { const t = k / seg; out.push([f(p0[0], p1[0], p2[0], p3[0], t), f(p0[1], p1[1], p2[1], p3[1], t)]); }
  }
  if (!closed) out.push(ctrl[n - 1]);
  return out;
}
export function almond(base, tip, w, n = 16, sharp = 0.7) {
  const dx = tip[0] - base[0], dy = tip[1] - base[1], len = Math.hypot(dx, dy), ux = dx / len, uy = dy / len;
  const side = (s) => Array.from({ length: n + 1 }, (_, i) => {
    const t = i / n, hw = (w / 2) * Math.pow(Math.sin(Math.PI * t), sharp);
    return [base[0] + ux * len * t - uy * hw * s, base[1] + uy * len * t + ux * hw * s];
  });
  return [...side(1).slice(0, -1), ...side(-1).reverse().slice(0, -1)];
}
export const centerOf = (pts) => {
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  return [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ys) + Math.max(...ys)) / 2];
};
export const bottomOf = (pts) => Math.max(...pts.map((p) => p[1]));

/* ------------------------------ dibujo ------------------------------ */
export function makeDrawer(ctx, W) {
  const S = (v) => v * W;
  const d = {
    S, ctx,
    lw: (v) => { ctx.lineWidth = S(v); },
    path(pts, close = true) { pts.forEach(([x, y], i) => (i ? ctx.lineTo(S(x), S(y)) : ctx.moveTo(S(x), S(y)))); if (close) ctx.closePath(); },
    /** Figura coloreable: relleno blanco + contorno negro (con agujeros opcionales). */
    shape(pts, holes = [], lw = 0.0045) {
      ctx.beginPath(); d.path(pts); holes.forEach((h) => d.path(h));
      ctx.fillStyle = '#fff'; ctx.fill('evenodd');
      ctx.lineWidth = S(lw); ctx.strokeStyle = '#000'; ctx.stroke();
    },
    line(pts, lw = 0.003) { ctx.beginPath(); d.path(pts, false); ctx.lineWidth = S(lw); ctx.strokeStyle = '#000'; ctx.stroke(); },
    circle(cx, cy, r, { fill = false, lw = 0.003 } = {}) {
      ctx.beginPath(); ctx.arc(S(cx), S(cy), S(r), 0, Math.PI * 2);
      if (fill) { ctx.fillStyle = '#000'; ctx.fill(); } else { ctx.lineWidth = S(lw); ctx.strokeStyle = '#000'; ctx.stroke(); }
    },
    text(str, x, y, size, { weight = 800, align = 'center', outline = false, color = '#000' } = {}) {
      ctx.textAlign = align;
      ctx.font = `${weight} ${S(size)}px "Arial Black", "Segoe UI", Arial, sans-serif`;
      if (outline) { ctx.lineWidth = S(0.003); ctx.strokeStyle = color; ctx.strokeText(str, S(x), S(y)); }
      else { ctx.fillStyle = color; ctx.fillText(str, S(x), S(y)); }
    },
    /** Rectángulo redondeado en contorno (antes era negro sólido: gastaba mucha tinta). */
    pill(x0, y0, x1, y1, r = 0.02, lw = 0.003) {
      ctx.beginPath(); ctx.roundRect(S(x0), S(y0), S(x1 - x0), S(y1 - y0), S(r));
      ctx.lineWidth = S(lw); ctx.strokeStyle = '#000'; ctx.stroke();
    },
    /** Cielo con estrellitas en contorno y puntos (semilla fija); sin fondo negro. */
    starfield(x0, y0, x1, y1, seed, count = 260) {
      const rnd = mulberry32(seed);
      ctx.fillStyle = '#000'; ctx.strokeStyle = '#000'; ctx.lineWidth = S(0.0018);
      for (let i = 0; i < count; i++) {
        const x = x0 + rnd() * (x1 - x0), y = y0 + rnd() * (y1 - y0), s = 0.002 + rnd() * 0.005;
        ctx.save(); ctx.translate(S(x), S(y)); ctx.rotate(rnd() * Math.PI); ctx.beginPath();
        if (rnd() < 0.7) { ctx.arc(0, 0, S(s * 0.45), 0, Math.PI * 2); ctx.fill(); }
        else { for (let k = 0; k < 8; k++) { const r = S(k % 2 ? s * 0.6 : s * 2.4), a = (k * Math.PI) / 4; ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r); } ctx.closePath(); ctx.stroke(); }
        ctx.restore();
      }
    },
  };
  return d;
}

/** Motivo del marco en contorno (círculo, óvalo, estrella, flor, triángulo o punto). */
export function frameMotif(ctx, S, kind, s) {
  ctx.lineWidth = S(0.0026); ctx.strokeStyle = '#000'; ctx.fillStyle = '#000';
  ctx.beginPath();
  if (kind === 0) { ctx.arc(0, 0, S(s * 0.8), 0, Math.PI * 2); ctx.stroke(); }
  else if (kind === 1) { ctx.ellipse(0, 0, S(s * 1.3), S(s * 0.55), 0, 0, Math.PI * 2); ctx.stroke(); }
  else if (kind === 2) { for (let k = 0; k < 10; k++) { const r = S(k % 2 ? s * 0.45 : s * 1.15), a = (k * Math.PI) / 5; ctx.lineTo(Math.cos(a) * r, Math.sin(a) * r); } ctx.closePath(); ctx.stroke(); }
  else if (kind === 3) {
    for (let k = 0; k < 5; k++) { const a = (k * 2 * Math.PI) / 5; ctx.moveTo(Math.cos(a) * S(s * 0.7) + S(s * 0.42), Math.sin(a) * S(s * 0.7)); ctx.arc(Math.cos(a) * S(s * 0.7), Math.sin(a) * S(s * 0.7), S(s * 0.42), 0, Math.PI * 2); }
    ctx.stroke(); ctx.beginPath(); ctx.arc(0, 0, S(s * 0.22), 0, Math.PI * 2); ctx.fill();
  } else if (kind === 4) { ctx.moveTo(0, -S(s)); ctx.lineTo(S(s * 0.9), S(s * 0.7)); ctx.lineTo(-S(s * 0.9), S(s * 0.7)); ctx.closePath(); ctx.stroke(); }
  else { ctx.arc(0, 0, S(s * 0.32), 0, Math.PI * 2); ctx.fill(); }
}


/** Fondo blanco + marco de motivos en contorno + título hueco (se puede colorear). */
export function drawFrame(ctx, W, { seed = 1, title = '', subtitle = '' } = {}) {
  const S = (v) => v * W, H = W * ASPECT;
  ctx.save();
  ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H);
  ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  // dos líneas finas delimitan la banda del marco
  ctx.strokeStyle = '#000';
  ctx.lineWidth = S(0.004);
  ctx.beginPath(); ctx.roundRect(S(FRAME_OUT), S(FRAME_OUT), S(1 - 2 * FRAME_OUT), S(ASPECT - 2 * FRAME_OUT), S(0.012)); ctx.stroke();
  ctx.lineWidth = S(0.0025);
  ctx.beginPath(); ctx.roundRect(S(FRAME_IN), S(FRAME_IN), S(1 - 2 * FRAME_IN), S(ASPECT - 2 * FRAME_IN), S(0.008)); ctx.stroke();

  const rnd = mulberry32(seed);
  const m = BAND, x1 = 1 - BAND, y1 = ASPECT - BAND;
  const corners = [[m, m], [x1, m], [x1, y1], [m, y1]];
  const edges = [[corners[0], corners[1]], [corners[1], corners[2]], [corners[2], corners[3]], [corners[3], corners[0]]];
  for (const [[ax, ay], [bx, by]] of edges) {
    const len = Math.hypot(bx - ax, by - ay), steps = Math.floor(len / 0.03);
    for (let i = 0; i <= steps; i++) {
      const t = i / steps, x = ax + (bx - ax) * t, y = ay + (by - ay) * t;
      if (corners.some(([cx, cy]) => Math.hypot(x - cx, y - cy) < 0.05)) continue;
      if (WHITE_ZONES.some(([wx, wy]) => Math.hypot(x - wx, y - wy) < 0.045)) continue;
      const kind = Math.floor(rnd() * 6), s = 0.008 + rnd() * 0.007, rot = rnd() * Math.PI * 2;
      ctx.save(); ctx.translate(S(x), S(y)); ctx.rotate(rot);
      frameMotif(ctx, S, kind, s);
      ctx.restore();
    }
  }
  // Esquinas: flor de 3, 4, 5 y 6 pétalos (orientación inequívoca)
  corners.forEach(([cx, cy], idx) => {
    ctx.lineWidth = S(0.0026); ctx.strokeStyle = '#000';
    const petals = 3 + idx;
    for (let k = 0; k < petals; k++) {
      const a = (k * 2 * Math.PI) / petals;
      ctx.beginPath(); ctx.ellipse(S(cx + Math.cos(a) * 0.011), S(cy + Math.sin(a) * 0.011), S(0.009), S(0.0045), a, 0, Math.PI * 2); ctx.stroke();
    }
    ctx.fillStyle = '#000'; ctx.beginPath(); ctx.arc(S(cx), S(cy), S(0.003), 0, Math.PI * 2); ctx.fill();
  });
  ctx.textAlign = 'center';
  let size = 0.074;                                   // el título se achica hasta caber en el marco
  do { ctx.font = `900 ${S(size)}px "Arial Black", "Segoe UI Black", Arial, sans-serif`; size -= 0.003; }
  while (ctx.measureText(title).width > S(0.8) && size > 0.03);
  ctx.lineWidth = S(0.0032); ctx.strokeStyle = '#000';
  ctx.strokeText(title, S(0.5), S(0.168));             // letras huecas: menos tinta y el niño las colorea
  ctx.fillStyle = '#000';
  ctx.font = `700 ${S(0.024)}px "Segoe UI", Arial, sans-serif`;
  ctx.fillText(subtitle, S(0.5), S(0.205));
  ctx.restore();
}

/** Dibuja una lámina "pop-up" completa a partir de su definición. */
export function drawPopupSheet(def, ctx, W) {
  drawFrame(ctx, W, { seed: seedOf(def.id), title: def.sheetTitle || def.title.toUpperCase(), subtitle: def.subtitle });
  const d = makeDrawer(ctx, W);
  ctx.save();
  ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  def.decorateBack?.(d);
  for (const it of def.items) {
    if (it.circle) { const [cx, cy, r] = it.circle; d.shape(circlePts(cx, cy, r, r, 64)); }
    else d.shape(it.pts, it.holes || []);
  }
  def.decorate?.(d);
  ctx.restore();
}
