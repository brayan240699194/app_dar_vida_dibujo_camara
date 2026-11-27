/* Ciencias Sociales · Mi comunidad — los lugares se levantan como un libro pop-up */
import { ASPECT, drawPopupSheet, rectPts } from '../common/frame.js';
export { ASPECT };

const D = Math.PI / 180;
const arcPts = (cx, cy, r, a0, a1, n = 30) => Array.from({ length: n + 1 }, (_, i) => { const a = (a0 + (a1 - a0) * (i / n)) * D; return [cx + Math.cos(a) * r, cy + Math.sin(a) * r]; });

// Modelos 3D hechos en Blender (tools/blender/comunidad_modelos.py): salen de la lámina de perfil
// con los colores del niño. Los edificios, el árbol y el semáforo se quedan en su sitio; el carro
// (dibujado mirando a la derecha) pasea por la calle con vida propia.
const M = (id) => `assets/models/comunidad/${id}.glb`;

const PLACES = [
  { id: 'casa', label: 'Casa', say: 'Mi casa: aquí vivo con mi familia.', card: 'casa', model: M('casa'), motion: 'stay',
    pts: [[0.15, 0.47], [0.27, 0.355], [0.39, 0.47], [0.37, 0.47], [0.37, 0.62], [0.17, 0.62], [0.17, 0.47]] },
  { id: 'escuela', label: 'Escuela', say: 'La escuela: aquí aprendemos y jugamos con amigos.', card: 'escuela', model: M('escuela'), motion: 'stay',
    pts: [[0.55, 0.45], [0.697, 0.367], [0.697, 0.295], [0.752, 0.312], [0.703, 0.329], [0.703, 0.368], [0.85, 0.45], [0.84, 0.45], [0.84, 0.62], [0.56, 0.62], [0.56, 0.45]] },
  { id: 'arbol', label: 'Parque', say: 'El parque: un lugar para jugar y cuidar la naturaleza.', anim: 'sway', card: 'cuidar', model: M('arbol'), motion: 'stay',
    pts: [[0.235, 1.0], [0.205, 1.0], ...arcPts(0.22, 0.83, 0.075, 101.5, 438.5)] },
  { id: 'carro', label: 'Carro', say: 'El carro nos lleva por la calle. ¡Hay que respetar el semáforo!', anim: 'drive', range: 0.12, card: 'seguridad',
    model: M('carro'), motion: 'drive', facing: 'right', walkSpeed: 0.06, alive: true,
    pts: [[0.43, 0.955], [0.465, 0.905], [0.6, 0.905], [0.635, 0.955], [0.68, 0.962], [0.68, 1.0], [0.43, 1.0]] },
  { id: 'semaforo', label: 'Semáforo', say: 'Semáforo: rojo es para detenerse, amarillo es precaución y verde es para avanzar.', card: 'seguridad',
    model: M('semaforo'), motion: 'stay',
    pts: [[0.83, 0.82], [0.89, 0.82], [0.89, 0.95], [0.869, 0.95], [0.869, 1.0], [0.851, 1.0], [0.851, 0.95], [0.83, 0.95]] },
  { id: 'hospital', label: 'Hospital', say: 'El hospital: aquí doctoras y enfermeros cuidan nuestra salud.', card: 'ayudantes',
    model: M('hospital'), motion: 'stay',
    pts: [[0.17, 1.14], [0.26, 1.14], [0.26, 1.112], [0.34, 1.112], [0.34, 1.14], [0.43, 1.14], [0.43, 1.27], [0.17, 1.27]] },
  { id: 'tienda', label: 'Tienda', say: 'La tienda: aquí compramos alimentos y cosas para la casa.', card: 'ayudantes',
    model: M('tienda'), motion: 'stay',
    pts: [[0.56, 1.12], [0.84, 1.12], [0.84, 1.165], [0.83, 1.165], [0.83, 1.27], [0.57, 1.27], [0.57, 1.165], [0.56, 1.165]] },
];

const def = {
  id: 'comunidad',
  title: 'Mi comunidad',
  sheetTitle: 'MI COMUNIDAD',
  subtitle: 'Colorea los lugares de tu barrio',
  greeting: '¡Bienvenido a tu comunidad! Toca cada lugar para conocerlo.',
  intro: 'La comunidad es el lugar donde vivimos junto a otras personas. En ella hay casas, escuelas, hospitales, tiendas y parques, y todos nos ayudamos.',
  items: [
    { id: 'sol', label: 'Sol', circle: [0.5, 0.29, 0.045], lift: 0.12, anim: 'float', say: '¡Qué lindo día en mi comunidad!', card: 'casa' },
    ...PLACES.map((p) => ({ ...p, solid: 'card' })),
  ],
  decorateBack(d) {
    for (const y of [0.62, 1.27]) d.line([[0.11, y], [0.89, y]], 0.004);
    // calle en contorno con la línea central discontinua (poca tinta)
    d.pill(0.1, 0.998, 0.9, 1.06, 0.01, 0.004);
    for (let x = 0.12; x < 0.88; x += 0.06) d.line([[x, 1.03], [x + 0.03, 1.03]], 0.004);
  },
  decorate(d) {
    const box = (x0, y0, x1, y1) => d.shape(rectPts(x0, y0, x1, y1), [], 0.003);
    // casa
    box(0.25, 0.54, 0.29, 0.62); box(0.19, 0.5, 0.23, 0.54); box(0.31, 0.5, 0.35, 0.54);
    // escuela
    box(0.68, 0.55, 0.72, 0.62); box(0.59, 0.49, 0.63, 0.53); box(0.77, 0.49, 0.81, 0.53);
    d.circle(0.7, 0.425, 0.018); d.line([[0.7, 0.425], [0.7, 0.413], [0.708, 0.425]], 0.0025);
    d.text('ESCUELA', 0.7, 0.522, 0.014, { weight: 900 });
    // carro
    box(0.48, 0.915, 0.53, 0.95); box(0.545, 0.915, 0.59, 0.95);
    d.shape(arcPts(0.475, 1.0, 0.02, 0, 359, 20), [], 0.003);
    d.shape(arcPts(0.635, 1.0, 0.02, 0, 359, 20), [], 0.003);
    // semáforo
    for (const y of [0.845, 0.885, 0.925]) d.circle(0.86, y, 0.011);
    // hospital
    d.shape([[0.29, 1.165], [0.31, 1.165], [0.31, 1.18], [0.325, 1.18], [0.325, 1.2], [0.31, 1.2], [0.31, 1.215], [0.29, 1.215], [0.29, 1.2], [0.275, 1.2], [0.275, 1.18], [0.29, 1.18]], [], 0.003);
    box(0.28, 1.23, 0.32, 1.27); box(0.19, 1.17, 0.24, 1.21); box(0.36, 1.17, 0.41, 1.21);
    // tienda
    for (let x = 0.6; x < 0.84; x += 0.04) d.line([[x, 1.12], [x, 1.165]], 0.0025);
    d.text('TIENDA', 0.7, 1.2, 0.016, { weight: 900 });
    box(0.68, 1.215, 0.72, 1.27); box(0.6, 1.215, 0.65, 1.25);
    // nombres
    for (const p of PLACES) {
      const xs = p.pts.map((q) => q[0]), yb = Math.max(...p.pts.map((q) => q[1]));
      const onRoad = Math.abs(yb - 1.0) < 0.01;
      d.text(p.label, (Math.min(...xs) + Math.max(...xs)) / 2, yb + (onRoad ? 0.052 : 0.03), 0.02);
    }
  },
  info: {
    title: 'Mi comunidad',
    cards: [
      { id: 'casa', icon: '🏠', title: 'Mi hogar', text: 'Es el lugar donde vivo con mi familia. Todos ayudamos con las tareas de casa.' },
      { id: 'escuela', icon: '🏫', title: 'La escuela', text: 'Allí aprendemos con nuestros maestros y compartimos con compañeros.' },
      { id: 'ayudantes', icon: '🩺', title: 'Personas que nos ayudan', text: 'Médicos, enfermeras, policías, bomberos, tenderos y maestros trabajan por la comunidad.' },
      { id: 'seguridad', icon: '🚦', title: 'Seguridad vial', text: 'Cruzamos la calle por el paso de cebra y con el semáforo en verde para el peatón.' },
      { id: 'cuidar', icon: '🌳', title: 'Cuidar los espacios', text: 'Botar la basura en su lugar y cuidar los parques es tarea de todos.' },
    ],
  },
  quiz: [
    { q: '¿Dónde aprendemos con nuestros maestros?', options: ['En la tienda', 'En la escuela', 'En el hospital'], answer: 1, explain: 'La escuela es el lugar para aprender.' },
    { q: '¿Qué color del semáforo indica detenerse?', options: ['Verde', 'Amarillo', 'Rojo'], answer: 2, explain: 'Con la luz roja, los carros se detienen.' },
    { q: '¿A dónde vamos si estamos enfermos?', options: ['Al hospital', 'Al parque', 'A la tienda'], answer: 0, explain: 'En el hospital nos cuidan médicos y enfermeras.' },
  ],
  story: [
    { ids: ['casa'], text: 'Esta es mi casa, donde vivo con mi familia.' },
    { ids: ['escuela'], text: 'Esta es mi escuela, donde aprendo cada día.' },
    { ids: ['arbol'], text: 'En el parque jugamos y cuidamos las plantas.' },
    { ids: ['carro', 'semaforo'], text: 'En la calle, el semáforo nos ayuda a cruzar con seguridad.' },
    { ids: ['hospital', 'tienda'], text: 'En el hospital nos cuidan, y en la tienda compramos lo que necesitamos.' },
  ],
};
export default def;
export const drawSheet = (ctx, W) => drawPopupSheet(def, ctx, W);
