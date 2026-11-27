/* Matemáticas · Contemos del 1 al 5 — las manzanas saltan mientras se cuentan */
import { ASPECT, drawPopupSheet, almond, starPts, spline } from '../common/frame.js';
export { ASPECT };

const NUM = ['uno', 'dos', 'tres', 'cuatro', 'cinco'];
const ROWS = [1, 2, 3, 4, 5].map((n, i) => ({ n, y: 0.33 + i * 0.205 }));
const apples = [];
for (const { n, y } of ROWS) for (let k = 0; k < n; k++) apples.push({ id: `m${n}-${k + 1}`, row: n, cx: 0.37 + k * 0.112, cy: y });

const def = {
  id: 'contemos',
  title: 'Contemos del 1 al 5',
  sheetTitle: 'CONTEMOS',
  subtitle: 'Colorea las manzanas y cuenta cuántas hay',
  greeting: '¡Vamos a contar! Toca las manzanas.',
  intro: 'Contar es decir los números en orden: uno, dos, tres, cuatro, cinco. Cada número dice cuántas cosas hay.',
  items: apples.map((a, i) => ({
    id: a.id, label: undefined, circle: [a.cx, a.cy, 0.042], fruit: 'apple', lift: 0.02, anim: 'bounce', speed: 0.7 + (i % 3) * 0.1,
    say: `${NUM[a.id.split('-')[1] - 1]}`, card: 'contar',
  })),
  decorateBack(d) {
    for (const { n, y } of ROWS) {
      d.circle(0.2, y, 0.062, { lw: 0.004 });                                    // insignia en contorno
      d.text(String(n), 0.2, y + 0.034, 0.095, { weight: 900, outline: true });   // número hueco: se puede colorear
      d.line([[0.12, y + 0.09], [0.88, y + 0.09]], 0.0015);
    }
    // siluetas ÚNICAS en contorno en los espacios libres (evitan que la lámina sea repetitiva)
    const fill = (pts) => d.shape(pts, [], 0.003);
    fill(starPts(0.66, 0.33, 0.06, 0.025, 5)); fill(starPts(0.82, 0.3, 0.032, 0.013, 6)); fill(starPts(0.79, 0.37, 0.018, 0.008, 4));
    fill(spline([[0.76, 0.51], [0.79, 0.485], [0.82, 0.505], [0.76, 0.575], [0.70, 0.505], [0.73, 0.485]], true, 8));   // corazón
    d.ctx.beginPath(); d.ctx.arc(d.S(0.83), d.S(0.725), d.S(0.04), 0, Math.PI * 2);                       // luna
    d.ctx.lineWidth = d.S(0.003); d.ctx.strokeStyle = '#000'; d.ctx.stroke();
    d.ctx.beginPath(); d.ctx.arc(d.S(0.847), d.S(0.715), d.S(0.034), 0, Math.PI * 2); d.ctx.fillStyle = '#fff'; d.ctx.fill(); d.ctx.stroke();
    for (let k = 0; k < 6; k++) { const a = (k * Math.PI) / 3; d.ctx.beginPath(); d.ctx.ellipse(d.S(0.845 + Math.cos(a) * 0.016), d.S(0.935 + Math.sin(a) * 0.016), d.S(0.014), d.S(0.006), a, 0, Math.PI * 2); d.ctx.stroke(); }
  },
  decorate(d) {
    for (const a of apples) {
      d.line([[a.cx, a.cy - 0.038], [a.cx + 0.006, a.cy - 0.06]], 0.004);                       // rabito
      d.shape(almond([a.cx + 0.006, a.cy - 0.052], [a.cx + 0.04, a.cy - 0.068], 0.018), [], 0.003);   // hoja
      d.line([[a.cx - 0.022, a.cy - 0.012], [a.cx - 0.014, a.cy - 0.024]], 0.0025);               // brillo
    }
  },
  info: {
    title: 'Los números',
    cards: [
      { id: 'contar', icon: '🔢', title: 'Contar', text: 'Para contar señalamos cada objeto una sola vez y decimos un número cada vez.' },
      { id: 'mas', icon: '➕', title: 'Uno más', text: 'Cada fila tiene una manzana más que la anterior: 1, 2, 3, 4, 5.' },
      { id: 'total', icon: '🍎', title: '¿Cuántas en total?', text: 'Si sumas todas las filas: 1 + 2 + 3 + 4 + 5 = 15 manzanas.' },
    ],
  },
  quiz: [
    { q: '¿Cuántas manzanas hay en la fila del 3?', options: ['2', '3', '5'], answer: 1, explain: 'La fila del 3 tiene tres manzanas.' },
    { q: '¿Qué número va después del 4?', options: ['5', '3', '6'], answer: 0, explain: 'Contamos 1, 2, 3, 4… ¡5!' },
    { q: '¿Qué fila tiene más manzanas?', options: ['La del 2', 'La del 5', 'La del 1'], answer: 1, explain: 'La fila del 5 tiene más manzanas que todas.' },
  ],
  story: ROWS.map(({ n }) => ({
    ids: apples.filter((a) => a.row === n).map((a) => a.id),
    text: `${NUM.slice(0, n).join(', ')}. ¡${n === 1 ? 'Una manzana' : `${NUM[n - 1]} manzanas`}!`,
  })),
};
export default def;
export const drawSheet = (ctx, W) => drawPopupSheet(def, ctx, W);
