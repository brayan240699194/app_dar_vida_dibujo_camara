/* Matemáticas · Figuras geométricas — cada figura plana se levanta como un cuerpo 3D */
import { ASPECT, drawPopupSheet, circlePts, polygonPts, starPts, rectPts, centerOf, bottomOf } from '../common/frame.js';
export { ASPECT };

const F = [
  { id: 'circulo', label: 'Círculo', pts: circlePts(0.30, 0.40, 0.1, 0.1, 64), sides: 'no tiene lados ni esquinas' },
  { id: 'cuadrado', label: 'Cuadrado', pts: rectPts(0.605, 0.305, 0.795, 0.495), sides: 'tiene 4 lados iguales y 4 esquinas' },
  { id: 'triangulo', label: 'Triángulo', pts: [[0.30, 0.61], [0.415, 0.82], [0.185, 0.82]], sides: 'tiene 3 lados y 3 esquinas' },
  { id: 'rectangulo', label: 'Rectángulo', pts: rectPts(0.57, 0.655, 0.83, 0.79), sides: 'tiene 4 lados: 2 largos y 2 cortos' },
  { id: 'estrella', label: 'Estrella', pts: starPts(0.30, 1.05, 0.115, 0.048, 5), sides: 'tiene 5 puntas' },
  { id: 'hexagono', label: 'Hexágono', pts: polygonPts(0.70, 1.05, 0.105, 6, 0), sides: 'tiene 6 lados y 6 esquinas' },
];

const def = {
  id: 'figuras',
  title: 'Figuras geométricas',
  sheetTitle: 'FIGURAS',
  subtitle: 'Colorea cada figura y cuenta sus lados',
  greeting: '¡Hola! Toca cada figura para saber cuántos lados tiene.',
  intro: 'Las figuras geométricas tienen lados y esquinas. Las figuras planas, como el cuadrado, se dibujan en el papel. Los cuerpos, como el cubo, tienen volumen.',
  items: F.map((f, i) => ({
    id: f.id, label: f.label, pts: f.pts, solid: 'extrude', depth: 0.05, lift: 0.04,
    anim: i % 2 ? 'float' : 'spin', speed: 0.6,
    say: `${f.label}: ${f.sides}.`, card: i < 3 ? 'lados' : 'cuerpos',
  })),
  decorate(d) {
    for (const f of F) {
      const [cx] = centerOf(f.pts), by = bottomOf(f.pts);
      d.text(f.label, cx, by + 0.035, 0.026);
      d.text('Lados: ____', cx, by + 0.065, 0.018, { weight: 700 });
    }
  },
  info: {
    title: 'Figuras y cuerpos',
    cards: [
      { id: 'lados', icon: '📐', title: 'Lados y esquinas', text: 'Los lados son las líneas que forman la figura. Las esquinas (vértices) son los puntos donde se juntan dos lados.' },
      { id: 'cuerpos', icon: '🧊', title: 'Figuras y cuerpos', text: 'Un cuadrado es plano; un cubo es un cuerpo con volumen. ¡Mira cómo cada figura se vuelve un cuerpo en 3D!' },
      { id: 'buscar', icon: '🔎', title: 'Búscalas a tu alrededor', text: 'Una ventana es un rectángulo, una moneda es un círculo y una señal de ceda el paso es un triángulo.' },
    ],
  },
  quiz: [
    { q: '¿Cuántos lados tiene un triángulo?', options: ['2', '3', '4'], answer: 1, explain: 'El triángulo tiene 3 lados y 3 esquinas.' },
    { q: '¿Qué figura no tiene lados?', options: ['El círculo', 'El cuadrado', 'El hexágono'], answer: 0, explain: 'El círculo es redondo: no tiene lados ni esquinas.' },
    { q: '¿Cuántos lados tiene un hexágono?', options: ['5', '8', '6'], answer: 2, explain: 'Hexágono viene de «hexa», que significa seis.' },
    { q: '¿Qué figura tiene 4 lados iguales?', options: ['El rectángulo', 'El cuadrado', 'La estrella'], answer: 1, explain: 'El cuadrado tiene sus 4 lados del mismo tamaño.' },
  ],
  story: F.map((f) => ({ ids: [f.id], text: `Este es el ${f.label.toLowerCase()}: ${f.sides}.` })),
};
export default def;
export const drawSheet = (ctx, W) => drawPopupSheet(def, ctx, W);
