/* Ciencias Naturales · El Sistema Solar — los planetas salen de la lámina y giran alrededor del Sol */
import { ASPECT, drawPopupSheet, circlePts } from '../common/frame.js';
export { ASPECT };

const SUN = [0.5, 0.43];
const P = [
  // id, nombre, cx, cy, r, velocidad de órbita
  ['mercurio', 'Mercurio', 0.20, 0.42, 0.028, 0.9],
  ['venus', 'Venus', 0.80, 0.41, 0.04, 0.7],
  ['tierra', 'Tierra', 0.24, 0.67, 0.045, 0.55],
  ['marte', 'Marte', 0.77, 0.67, 0.035, 0.45],
  ['jupiter', 'Júpiter', 0.29, 0.90, 0.085, 0.3],
  ['saturno', 'Saturno', 0.70, 0.92, 0.058, 0.25],
  ['urano', 'Urano', 0.28, 1.15, 0.05, 0.18],
  ['neptuno', 'Neptuno', 0.70, 1.16, 0.05, 0.14],
];
const SAY = {
  mercurio: 'Mercurio es el planeta más cercano al Sol y el más pequeño.',
  venus: 'Venus es el planeta más caliente. ¡Sus nubes atrapan el calor!',
  tierra: 'La Tierra es nuestro hogar. Tiene agua, aire y vida.',
  marte: 'Marte es el planeta rojo, por el óxido de su suelo.',
  jupiter: 'Júpiter es el planeta más grande. ¡Cabrían más de mil Tierras dentro!',
  saturno: 'Saturno tiene enormes anillos de hielo y roca.',
  urano: 'Urano gira acostado, ¡como una pelota rodando!',
  neptuno: 'Neptuno es el planeta más lejano y tiene vientos muy fuertes.',
};

const groups = {};
for (const [id, , , , , spin] of P) groups[`orb-${id}`] = { cx: SUN[0], cy: SUN[1], spin, shrink: 0.62 };
groups.luna = { cx: 0.24, cy: 0.67, parent: 'orb-tierra', spin: 1.6 };

const def = {
  id: 'sistema-solar',
  title: 'El Sistema Solar',
  sheetTitle: 'SISTEMA SOLAR',
  subtitle: 'Colorea el Sol y los planetas · ¡Míralos girar!',
  greeting: '¡Bienvenido al espacio! Toca cada planeta para conocerlo.',
  intro: 'El Sistema Solar está formado por el Sol y los ocho planetas que giran a su alrededor. El Sol es una estrella: nos da luz y calor.',
  groups,
  items: [
    { id: 'sol', label: 'Sol', circle: [SUN[0], SUN[1], 0.12], lift: 0.06, anim: 'spin', speed: 0.3, glow: 0x553300, say: 'El Sol es una estrella gigante. Nos da luz y calor.', card: 'sol' },
    ...P.map(([id, name, cx, cy, r]) => ({ id, label: name, circle: [cx, cy, r], group: `orb-${id}`, lift: 0.1 + r, anim: 'spin', say: SAY[id], card: id === 'tierra' ? 'tierra' : id === 'jupiter' ? 'jupiter' : id === 'saturno' ? 'saturno' : 'orden' })),
    { id: 'luna', label: 'Luna', circle: [0.33, 0.615, 0.014], group: 'luna', lift: 0.15, say: 'La Luna gira alrededor de la Tierra.' },
    {
      id: 'anillo', solid: 'flat', group: 'orb-saturno', center: [0.70, 0.92], tilt: 0.5, lift: 0.216,
      pts: circlePts(0.70, 0.92, 0.1, 0.034, 64), holes: [circlePts(0.70, 0.92, 0.068, 0.023, 64)],
    },
  ],
  decorateBack(d) {
    // espacio con estrellitas en contorno: muchos detalles para reconocer la lámina, poca tinta
    d.starfield(0.085, 0.222, 0.915, 1.329, 4242, 320);
    // órbitas punteadas
    d.ctx.setLineDash([d.S(0.008), d.S(0.012)]);
    d.ctx.strokeStyle = '#000'; d.ctx.lineWidth = d.S(0.0018);
    for (const [, , cx, cy] of P) { d.ctx.beginPath(); d.ctx.arc(d.S(SUN[0]), d.S(SUN[1]), d.S(Math.hypot(cx - SUN[0], cy - SUN[1])), 0, Math.PI * 2); d.ctx.stroke(); }
    d.ctx.setLineDash([]);
    // rayos del Sol
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2, a1 = a - 0.12, a2 = a + 0.12;
      d.shape([[SUN[0] + Math.cos(a1) * 0.128, SUN[1] + Math.sin(a1) * 0.128], [SUN[0] + Math.cos(a) * 0.165, SUN[1] + Math.sin(a) * 0.165], [SUN[0] + Math.cos(a2) * 0.128, SUN[1] + Math.sin(a2) * 0.128]], [], 0.0035);
    }
  },
  decorate(d) {
    for (const [, name, cx, cy, r] of P) d.text(name, cx, cy + r + 0.032, 0.022, { color: '#fff' });
    d.text('Luna', 0.33, 0.585, 0.016, { color: '#fff' });
    // detalles para colorear
    d.line([[0.21, 0.66], [0.235, 0.645], [0.26, 0.68]]);            // continente
    d.line([[0.235, 0.69], [0.255, 0.70]]);
    for (const dy of [-0.04, -0.015, 0.015, 0.045]) d.line([[0.215, 0.90 + dy], [0.365, 0.90 + dy]], 0.002);   // bandas de Júpiter
    d.circle(0.32, 0.93, 0.014, { lw: 0.0025 });                       // gran mancha roja
    d.circle(0.765, 0.66, 0.008, { lw: 0.002 }); d.circle(0.785, 0.68, 0.006, { lw: 0.002 });
  },
  info: {
    title: 'El Sistema Solar',
    cards: [
      { id: 'sol', icon: '☀️', title: 'El Sol', text: 'Es una estrella. Su luz tarda unos 8 minutos en llegar a la Tierra.' },
      { id: 'orden', icon: '🪐', title: 'Orden de los planetas', text: 'Mercurio, Venus, Tierra, Marte, Júpiter, Saturno, Urano y Neptuno.' },
      { id: 'tierra', icon: '🌍', title: 'La Tierra', text: 'Es el único planeta conocido con vida. Da una vuelta al Sol cada 365 días.' },
      { id: 'jupiter', icon: '🟠', title: 'Júpiter', text: 'Es el planeta más grande. Su «gran mancha roja» es una tormenta enorme.' },
      { id: 'saturno', icon: '💍', title: 'Saturno', text: 'Sus anillos están hechos de trozos de hielo y roca.' },
    ],
  },
  quiz: [
    { q: '¿Cuál es el planeta más grande?', options: ['Marte', 'Júpiter', 'Mercurio'], answer: 1, explain: 'Júpiter es el gigante del Sistema Solar.' },
    { q: '¿Qué es el Sol?', options: ['Un planeta', 'Una estrella', 'Una luna'], answer: 1, explain: 'El Sol es una estrella que nos da luz y calor.' },
    { q: '¿Qué planeta tiene anillos muy visibles?', options: ['Saturno', 'Venus', 'La Tierra'], answer: 0, explain: 'Saturno tiene anillos de hielo y roca.' },
    { q: '¿En qué planeta vivimos?', options: ['Neptuno', 'Marte', 'La Tierra'], answer: 2, explain: 'Vivimos en la Tierra, el tercer planeta desde el Sol.' },
  ],
  story: [
    { ids: ['sol'], text: 'En el centro está el Sol, una estrella que nos da luz y calor.' },
    { ids: ['mercurio', 'venus'], text: 'Los primeros planetas son Mercurio y Venus.' },
    { ids: ['tierra', 'luna'], text: 'Después viene la Tierra, nuestro hogar, con su Luna.' },
    { ids: ['marte'], text: 'Luego Marte, el planeta rojo.' },
    { ids: ['jupiter', 'saturno'], text: 'Siguen los gigantes: Júpiter y Saturno.' },
    { ids: ['urano', 'neptuno'], text: 'Y los más lejanos: Urano y Neptuno. ¡Ocho planetas en total!' },
  ],
};
export default def;
export const drawSheet = (ctx, W) => drawPopupSheet(def, ctx, W);
