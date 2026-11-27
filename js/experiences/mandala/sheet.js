/* Arte · Mandala — cada anillo se eleva a una altura distinta y gira como un caleidoscopio */
import { ASPECT, drawPopupSheet, almond } from '../common/frame.js';
export { ASPECT };

const C = [0.5, 0.77];
const D = Math.PI / 180;
const at = (r, deg) => [C[0] + Math.cos(deg * D) * r, C[1] + Math.sin(deg * D) * r];

const items = [];
for (let i = 0; i < 16; i++) {
  const a = i * 22.5;
  items.push({ id: `p3-${i}`, pts: almond(at(0.25, a), at(0.365, a), 0.075, 14, 0.75), group: 'anillo3', depth: 0.012, lift: 0.02, say: 'Anillo exterior: dieciséis pétalos.', card: 'simetria' });
}
for (let i = 0; i < 12; i++) {
  const [x, y] = at(0.205, i * 30 + 15);
  items.push({ id: `c2-${i}`, circle: [x, y, 0.03], group: 'anillo2', lift: 0.035, say: 'Doce círculos forman el segundo anillo.', card: 'patrones' });
}
for (let i = 0; i < 8; i++) {
  const a = i * 45;
  items.push({ id: `p1-${i}`, pts: almond(at(0.05, a), at(0.162, a), 0.085, 14, 0.7), group: 'anillo1', depth: 0.015, lift: 0.09, say: 'Ocho pétalos alrededor del centro.', card: 'simetria' });
}
items.push({ id: 'centro', label: 'Centro', circle: [C[0], C[1], 0.045], lift: 0.12, anim: 'spin', say: 'El centro del mandala. ¡Todo gira a su alrededor!', card: 'mandala' });
items[0].label = 'Pétalos'; items[16].label = 'Círculos';

const def = {
  id: 'mandala',
  title: 'Mandala de colores',
  sheetTitle: 'MANDALA',
  subtitle: 'Colorea con tus colores favoritos',
  greeting: '¡Qué colores tan bonitos! Mira cómo gira tu mandala.',
  intro: 'Un mandala es un dibujo circular que se repite alrededor de un centro. Al colorearlo, practicamos la concentración y aprendemos sobre la simetría.',
  groups: {
    anillo3: { cx: C[0], cy: C[1], spin: 0.18 },
    anillo2: { cx: C[0], cy: C[1], spin: -0.3 },
    anillo1: { cx: C[0], cy: C[1], spin: 0.45 },
  },
  items,
  decorateBack(d) {
    // alrededor del mandala: puntos y flores en contorno (antes era un fondo negro sólido)
    d.circle(C[0], C[1], 0.385, { lw: 0.0045 });
    d.circle(C[0], C[1], 0.24, { lw: 0.003 });
    d.circle(C[0], C[1], 0.172, { lw: 0.003 });
    d.ctx.fillStyle = '#000'; d.ctx.strokeStyle = '#000'; d.ctx.lineWidth = d.S(0.0025);
    for (let i = 0; i < 32; i++) { const [x, y] = at(0.405, i * 11.25); d.ctx.beginPath(); d.ctx.arc(d.S(x), d.S(y), d.S(i % 2 ? 0.004 : 0.008), 0, Math.PI * 2); d.ctx.fill(); }
    for (const [x, y] of [[0.16, 0.3], [0.84, 0.3], [0.16, 1.25], [0.84, 1.25]]) {
      for (let k = 0; k < 6; k++) { const a = k * 60 * D; d.ctx.beginPath(); d.ctx.ellipse(d.S(x + Math.cos(a) * 0.022), d.S(y + Math.sin(a) * 0.022), d.S(0.02), d.S(0.008), a, 0, Math.PI * 2); d.ctx.stroke(); }
    }
  },
  decorate(d) {
    for (let i = 0; i < 16; i++) { const [x, y] = at(0.3, i * 22.5); d.circle(x, y, 0.008); }
    for (let i = 0; i < 12; i++) { const [x, y] = at(0.205, i * 30 + 15); d.circle(x, y, 0.012); }
    d.circle(C[0], C[1], 0.022);
    d.text('Simetría · Patrones · Color', 0.5, 1.255, 0.024, { weight: 800 });
  },
  info: {
    title: 'El arte del mandala',
    cards: [
      { id: 'mandala', icon: '🌀', title: '¿Qué es un mandala?', text: 'Es un diseño circular que se repite alrededor de un centro. Se usa en muchas culturas del mundo.' },
      { id: 'simetria', icon: '🪞', title: 'Simetría', text: 'Si giras el mandala, las formas se repiten iguales. ¡Eso es simetría radial!' },
      { id: 'patrones', icon: '🔁', title: 'Patrones', text: 'Un patrón es algo que se repite: rojo, azul, rojo, azul… Prueba a colorear con un patrón.' },
      { id: 'colores', icon: '🎨', title: 'Colores cálidos y fríos', text: 'Cálidos: rojo, naranja, amarillo. Fríos: azul, verde, morado.' },
    ],
  },
  quiz: [
    { q: '¿Cuántos pétalos tiene el anillo del centro?', options: ['6', '8', '12'], answer: 1, explain: 'Alrededor del centro hay 8 pétalos.' },
    { q: '¿Cuál es un color cálido?', options: ['Azul', 'Verde', 'Naranja'], answer: 2, explain: 'El naranja es cálido, como el fuego y el sol.' },
    { q: '¿Qué forma tiene un mandala?', options: ['Circular', 'Cuadrada', 'Triangular'], answer: 0, explain: 'El mandala se organiza en círculos alrededor de un centro.' },
  ],
  story: [
    { ids: ['centro'], text: 'Todo mandala empieza en el centro.' },
    { ids: Array.from({ length: 8 }, (_, i) => `p1-${i}`), text: 'Alrededor hay ocho pétalos iguales.' },
    { ids: Array.from({ length: 12 }, (_, i) => `c2-${i}`), text: 'Luego, doce círculos forman un anillo.' },
    { ids: Array.from({ length: 16 }, (_, i) => `p3-${i}`), text: 'Y al final, dieciséis pétalos. ¡Las formas se repiten: eso es simetría!' },
  ],
};
export default def;
export const drawSheet = (ctx, W) => drawPopupSheet(def, ctx, W);
