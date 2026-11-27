/* Inglés · Fruits — vocabulario en inglés con voz en inglés */
import { ASPECT, drawPopupSheet, spline, almond } from '../common/frame.js';
export { ASPECT };

const D = Math.PI / 180;
const arcPts = (cx, cy, r, a0, a1, n = 24) => Array.from({ length: n + 1 }, (_, i) => { const a = (a0 + (a1 - a0) * (i / n)) * D; return [cx + Math.cos(a) * r, cy + Math.sin(a) * r]; });

const GRAPES = [[0.245, 0.665], [0.3, 0.665], [0.355, 0.665], [0.2725, 0.715], [0.3275, 0.715], [0.3, 0.765]];
const LABELS = [['APPLE', 0.3, 0.535], ['BANANA', 0.7, 0.515], ['GRAPES', 0.3, 0.845], ['ORANGE', 0.7, 0.855], ['STRAWBERRY', 0.3, 1.185], ['PEAR', 0.7, 1.19]];

const def = {
  id: 'fruits',
  title: 'Fruits',
  sheetTitle: 'FRUITS',
  subtitle: 'Color the fruits · Colorea las frutas',
  lang: 'en-US',
  greeting: 'Hello! Touch a fruit to hear its name in English.',
  intro: 'Fruits are healthy and delicious. Apple, banana, grapes, orange, strawberry and pear. Can you say them in English?',
  items: [
    { id: 'apple', label: 'Apple', circle: [0.3, 0.4, 0.09], lift: 0.04, anim: 'bounce', speed: 0.6, say: 'Apple! An apple is red or green.', card: 'apple' },
    { id: 'banana', label: 'Banana', pts: [...arcPts(0.7, 0.33, 0.14, 25, 155), ...arcPts(0.7, 0.29, 0.13, 150, 30)], depth: 0.04, lift: 0.05, anim: 'sway', say: 'Banana! A banana is yellow.', card: 'colors' },
    ...GRAPES.map(([x, y], i) => ({ id: `grape${i}`, label: i === 5 ? 'Grapes' : undefined, circle: [x, y, 0.03], lift: 0.06 + (0.765 - y) * 0.6, anim: 'float', say: 'Grapes! Grapes are purple or green.', card: 'colors' })),
    { id: 'orange', label: 'Orange', circle: [0.7, 0.72, 0.09], lift: 0.04, anim: 'bounce', speed: 0.5, say: 'Orange! An orange is orange.', card: 'colors' },
    { id: 'strawberry', label: 'Strawberry', pts: spline([[0.3, 0.96], [0.37, 0.975], [0.39, 1.03], [0.35, 1.1], [0.3, 1.14], [0.25, 1.1], [0.21, 1.03], [0.23, 0.975]], true, 8), depth: 0.05, lift: 0.04, anim: 'float', say: 'Strawberry! A strawberry is red.', card: 'healthy' },
    { id: 'pear', label: 'Pear', pts: spline([[0.7, 0.94], [0.73, 0.96], [0.74, 1.0], [0.79, 1.06], [0.78, 1.12], [0.7, 1.145], [0.62, 1.12], [0.61, 1.06], [0.66, 1.0], [0.67, 0.96]], true, 8), depth: 0.05, lift: 0.04, anim: 'sway', say: 'Pear! A pear is green or yellow.', card: 'healthy' },
  ],
  decorate(d) {
    for (const [t, x, y] of LABELS) d.text(t, x, y, t.length > 8 ? 0.026 : 0.032, { weight: 900 });
    // manzana
    d.line([[0.3, 0.315], [0.31, 0.285]], 0.005);
    d.shape(almond([0.308, 0.295], [0.355, 0.275], 0.024), [], 0.003);
    // naranja
    d.shape(almond([0.7, 0.632], [0.745, 0.61], 0.022), [], 0.003);
    for (const [dx, dy] of [[-0.04, -0.02], [0.03, 0.03], [-0.01, 0.045], [0.045, -0.01], [-0.045, 0.03]]) d.circle(0.7 + dx, 0.72 + dy, 0.003, { fill: true });
    // uvas
    d.line([[0.3, 0.632], [0.31, 0.6]], 0.005);
    d.shape(almond([0.31, 0.615], [0.36, 0.6], 0.022), [], 0.003);
    // fresa: hojitas y semillas
    for (const a of [-60, -30, 0, 30, 60]) d.shape(almond([0.3, 0.965], [0.3 + Math.sin(a * D) * 0.05, 0.965 - Math.cos(a * D) * 0.03], 0.014), [], 0.0025);
    for (const [x, y] of [[0.27, 1.01], [0.33, 1.01], [0.3, 1.04], [0.26, 1.06], [0.34, 1.06], [0.3, 1.09], [0.28, 1.115], [0.32, 1.115]]) d.circle(x, y, 0.0035, { fill: true });
    // pera
    d.line([[0.7, 0.942], [0.705, 0.91]], 0.005);
    // plátano: puntas
    d.circle(0.827, 0.389, 0.006, { fill: true }); d.circle(0.573, 0.389, 0.006, { fill: true });
  },
  info: {
    title: 'Fruits · Frutas',
    cards: [
      { id: 'apple', icon: '🍎', title: 'Apple · Manzana', text: '“An apple a day keeps the doctor away.” Una manzana al día te mantiene sano.' },
      { id: 'colors', icon: '🎨', title: 'Colors · Colores', text: 'Red = rojo, yellow = amarillo, green = verde, purple = morado, orange = anaranjado.' },
      { id: 'healthy', icon: '💪', title: 'Healthy food', text: 'Fruits have vitamins. Las frutas tienen vitaminas que nos ayudan a crecer.' },
    ],
  },
  quiz: [
    { q: 'Which fruit is yellow? (¿Qué fruta es amarilla?)', options: ['Banana', 'Strawberry', 'Grapes'], answer: 0, explain: 'The banana is yellow. ¡El plátano es amarillo!' },
    { q: 'How do you say «manzana» in English?', options: ['Pear', 'Apple', 'Orange'], answer: 1, explain: 'Manzana = Apple.' },
    { q: 'What color is a strawberry?', options: ['Red', 'Blue', 'Purple'], answer: 0, explain: 'A strawberry is red. La fresa es roja.' },
  ],
  storyLabel: 'Listen & learn',
  story: [
    { ids: ['apple'], text: 'This is an apple.' },
    { ids: ['banana'], text: 'This is a banana.' },
    { ids: ['grape0', 'grape1', 'grape2', 'grape3', 'grape4', 'grape5'], text: 'These are grapes.' },
    { ids: ['orange'], text: 'This is an orange.' },
    { ids: ['strawberry'], text: 'This is a strawberry.' },
    { ids: ['pear'], text: 'This is a pear. Great job!' },
  ],
};
export default def;
export const drawSheet = (ctx, W) => drawPopupSheet(def, ctx, W);
