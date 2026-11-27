/* Lenguaje · Las vocales — letras de bloque en 3D + un dibujo que empieza con cada vocal */
import { ASPECT, drawPopupSheet, circlePts, starPts, rectPts, fit, almond } from '../common/frame.js';
export { ASPECT };

// Letras en una caja unitaria (y hacia abajo)
const arc = (cx, cy, rx, ry, a0, a1, n = 16) => Array.from({ length: n + 1 }, (_, i) => { const a = a0 + (a1 - a0) * (i / n); return [cx + Math.cos(a) * rx, cy + Math.sin(a) * ry]; });
const LETTERS = {
  A: { pts: [[0.5, 0], [1, 1], [0.7, 1], [0.6, 0.74], [0.4, 0.74], [0.3, 1], [0, 1]], holes: [[[0.5, 0.3], [0.565, 0.56], [0.435, 0.56]]] },
  E: { pts: [[0, 0], [1, 0], [1, 0.2], [0.32, 0.2], [0.32, 0.4], [0.85, 0.4], [0.85, 0.6], [0.32, 0.6], [0.32, 0.8], [1, 0.8], [1, 1], [0, 1]] },
  I: { pts: [[0.15, 0], [0.85, 0], [0.85, 0.18], [0.62, 0.18], [0.62, 0.82], [0.85, 0.82], [0.85, 1], [0.15, 1], [0.15, 0.82], [0.38, 0.82], [0.38, 0.18], [0.15, 0.18]] },
  O: { pts: circlePts(0.5, 0.5, 0.5, 0.5, 48), holes: [circlePts(0.5, 0.5, 0.24, 0.3, 40)] },
  U: { pts: [[0, 0], [0.3, 0], [0.3, 0.62], ...arc(0.5, 0.62, 0.2, 0.2, Math.PI, 0), [0.7, 0], [1, 0], [1, 0.62], ...arc(0.5, 0.62, 0.5, 0.38, 0, Math.PI)] },
};
const ROWS = [
  { L: 'A', word: 'Árbol', say: 'A. A de árbol.' },
  { L: 'E', word: 'Estrella', say: 'E. E de estrella.' },
  { L: 'I', word: 'Iglú', say: 'I. I de iglú.' },
  { L: 'O', word: 'Oso', say: 'O. O de oso.' },
  { L: 'U', word: 'Uvas', say: 'U. U de uvas.' },
].map((r, i) => ({ ...r, y: 0.34 + i * 0.2 }));

const items = [];
for (const r of ROWS) {
  const L = LETTERS[r.L], box = (p) => fit(p, 0.17, r.y - 0.075, 0.15, 0.15);
  items.push({ id: `letra-${r.L}`, label: r.L, pts: box(L.pts), holes: (L.holes || []).map(box), depth: 0.05, lift: 0.03, anim: 'bounce', speed: 0.6, say: r.say, card: 'vocales' });
}
const [y0, y1, y2, y3, y4] = ROWS.map((r) => r.y);
const X = 0.74;
items.push(
  { id: 'arbol-copa', label: 'Árbol', circle: [X, y0 - 0.03, 0.055], lift: 0.06, anim: 'float', say: 'Árbol empieza con A.', card: 'palabras' },
  { id: 'arbol-tronco', pts: rectPts(X - 0.014, y0 + 0.02, X + 0.014, y0 + 0.08), depth: 0.03, lift: 0.01 },
  { id: 'estrella', label: 'Estrella', pts: starPts(X, y1, 0.075, 0.032), depth: 0.04, lift: 0.05, anim: 'spin', say: 'Estrella empieza con E.', card: 'palabras' },
  { id: 'iglu', label: 'Iglú', pts: arc(X, y2 + 0.05, 0.085, 0.085, Math.PI, 2 * Math.PI, 24), depth: 0.06, lift: 0.01, anim: 'sway', say: 'Iglú empieza con I.', card: 'palabras' },
  { id: 'oso-oreja1', circle: [X - 0.045, y3 - 0.045, 0.022], lift: 0.04 },
  { id: 'oso-oreja2', circle: [X + 0.045, y3 - 0.045, 0.022], lift: 0.04 },
  { id: 'oso', label: 'Oso', circle: [X, y3, 0.055], lift: 0.03, anim: 'float', say: 'Oso empieza con O.', card: 'palabras' },
  ...[[-0.04, -0.04], [0, -0.04], [0.04, -0.04], [-0.02, -0.005], [0.02, -0.005], [0, 0.03]].map(([dx, dy], i) => (
    { id: `uva${i}`, label: i === 5 ? 'Uvas' : undefined, circle: [X + dx, y4 + dy, 0.022], lift: 0.05 + (dy + 0.04) * 0.3, anim: 'float', say: 'Uvas empieza con U.', card: 'palabras' })),
);

const def = {
  id: 'vocales',
  title: 'Las vocales',
  sheetTitle: 'LAS VOCALES',
  subtitle: 'Colorea las letras y los dibujos',
  greeting: '¡Hola! Toca cada vocal para escuchar cómo suena.',
  intro: 'Las vocales son cinco: A, E, I, O, U. Están en casi todas las palabras. ¡Prueba a decirlas en voz alta!',
  items,
  decorateBack(d) {
    // etiquetas en contorno: dan a la lámina formas únicas para reconocerla
    for (const r of ROWS) d.pill(0.345, r.y - 0.03, 0.615, r.y + 0.03, 0.03);
    for (const r of ROWS) for (let k = 0; k < 3; k++) d.circle(0.13 + k * 0.0, r.y - 0.07 + k * 0.07, 0.008, { fill: true });
  },
  decorate(d) {
    for (const r of ROWS) d.text(`${r.L} de ${r.word}`, 0.48, r.y + 0.011, 0.028, { weight: 900 });
    // detalles: iglú, oso, uvas
    d.line(arc(X, y2 + 0.05, 0.03, 0.035, Math.PI, 2 * Math.PI, 10));
    d.line([[X - 0.075, y2 + 0.015], [X + 0.075, y2 + 0.015]], 0.0025);
    d.line([[X - 0.055, y2 - 0.015], [X + 0.055, y2 - 0.015]], 0.0025);
    d.circle(X - 0.02, y3 - 0.012, 0.006, { fill: true }); d.circle(X + 0.02, y3 - 0.012, 0.006, { fill: true });
    d.circle(X, y3 + 0.02, 0.018); d.circle(X, y3 + 0.012, 0.006, { fill: true });
    d.line([[X, y4 - 0.062], [X + 0.012, y4 - 0.09]], 0.004);
    d.shape(almond([X + 0.006, y4 - 0.075], [X + 0.05, y4 - 0.09], 0.02), [], 0.003);
  },
  info: {
    title: 'Las vocales',
    cards: [
      { id: 'vocales', icon: '🔤', title: 'Cinco vocales', text: 'A, E, I, O, U. Se pronuncian con la boca abierta y sin chocar la lengua.' },
      { id: 'palabras', icon: '🗣️', title: 'Palabras', text: 'Árbol, estrella, iglú, oso y uvas empiezan con una vocal. ¿Conoces otras?' },
      { id: 'juego', icon: '👄', title: 'Juego de la boca', text: 'Di las vocales frente a un espejo: ¡tu boca cambia de forma con cada una!' },
    ],
  },
  quiz: [
    { q: '¿Con qué vocal empieza «Oso»?', options: ['A', 'O', 'U'], answer: 1, explain: 'O de oso.' },
    { q: '¿Cuántas vocales hay?', options: ['Tres', 'Cinco', 'Siete'], answer: 1, explain: 'Son cinco: A, E, I, O, U.' },
    { q: '¿Qué palabra empieza con E?', options: ['Estrella', 'Uvas', 'Árbol'], answer: 0, explain: 'E de estrella.' },
  ],
  story: ROWS.map((r) => ({ ids: [`letra-${r.L}`], text: r.say })),
};
export default def;
export const drawSheet = (ctx, W) => drawPopupSheet(def, ctx, W);
