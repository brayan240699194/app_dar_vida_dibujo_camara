/* =============================================================================
   CATÁLOGO: materias (paquetes) y láminas de la biblioteca
   -----------------------------------------------------------------------------
   Para publicar una lámina nueva:
     1. Crea js/experiences/<id>/sheet.js (+ index.js). Las láminas "pop-up" solo
        necesitan datos: formas, textos, narración y preguntas (ver figuras/).
     2. Añade el id a SHEET_IDS en tools/generar-lamina.html y ejecuta
        node tools/compilar-lamina.mjs <id>   (genera .mind, png y webp).
     3. Añádela aquí abajo.
   ============================================================================= */
/** Versión de las imágenes y marcadores de las láminas: súbela al regenerarlas, así el
 *  celular no se queda con el marcador viejo (la cámara no reconocería la hoja nueva). */
export const ASSETS_VERSION = 10;
export const fresh = (url) => `${url}?v=${ASSETS_VERSION}`;

const sheet = (id, title, desc, grade) => ({
  id, title, desc, grade, experience: id,
  thumb: fresh(`assets/targets/${id}-thumb.webp`),
  preview: fresh(`assets/targets/${id}-preview.webp`),
  print: fresh(`assets/targets/${id}-impresion.png`),
});

export const SHEETS = Object.fromEntries([
  sheet('mariposa', 'La Mariposa', 'El ciclo de vida de la mariposa: huevo, oruga, crisálida y mariposa. Incluye el juego del néctar.', '1.º – 4.º'),
  sheet('sistema-solar', 'El Sistema Solar', 'El Sol y los ocho planetas salen de la hoja y giran en sus órbitas. ¿Cuál es el más grande?', '2.º – 6.º'),
  sheet('figuras', 'Figuras geométricas', 'Círculo, cuadrado, triángulo, rectángulo, estrella y hexágono se vuelven cuerpos en 3D. ¡Cuenta sus lados!', 'Inicial – 3.º'),
  sheet('contemos', 'Contemos del 1 al 5', 'Las manzanas saltan mientras las cuentas. Números y cantidades del 1 al 5.', 'Inicial – 1.º'),
  sheet('vocales', 'Las vocales', 'A, E, I, O, U en letras gigantes 3D, con un dibujo que empieza por cada vocal.', 'Inicial – 1.º'),
  sheet('comunidad', 'Mi comunidad', 'La casa, la escuela, el parque, el hospital y la tienda se levantan como un libro pop-up.', '1.º – 3.º'),
  sheet('fruits', 'Fruits', 'Vocabulario de frutas en inglés con voz en inglés: apple, banana, grapes, orange…', '1.º – 4.º'),
  sheet('mandala', 'Mandala de colores', 'Colorea un mandala y míralo girar en capas como un caleidoscopio. Simetría y patrones.', 'Todos'),
].map((s) => [s.id, s]));

export const PACKS = [
  { id: 'ciencias-naturales', title: 'Ciencias Naturales', emoji: '🔬', color: 'from-emerald-500 to-teal-400', desc: 'Seres vivos, el espacio y la naturaleza.', sheets: ['mariposa', 'sistema-solar'] },
  { id: 'matematicas', title: 'Matemáticas', emoji: '➗', color: 'from-sky-500 to-indigo-500', desc: 'Números, conteo y figuras geométricas.', sheets: ['figuras', 'contemos'] },
  { id: 'lenguaje', title: 'Lenguaje', emoji: '📖', color: 'from-rose-500 to-orange-400', desc: 'Letras, sonidos y primeras palabras.', sheets: ['vocales'] },
  { id: 'ciencias-sociales', title: 'Ciencias Sociales', emoji: '🏘️', color: 'from-amber-500 to-yellow-400', desc: 'Mi comunidad y las personas que nos ayudan.', sheets: ['comunidad'] },
  { id: 'ingles', title: 'Inglés', emoji: '💬', color: 'from-blue-600 to-cyan-400', desc: 'Vocabulario en inglés con pronunciación.', sheets: ['fruits'] },
  { id: 'arte', title: 'Arte', emoji: '🎨', color: 'from-fuchsia-500 to-pink-400', desc: 'Color, simetría y patrones.', sheets: ['mandala'] },
].map((p) => ({ ...p, categories: [p.title], cover: SHEETS[p.sheets[0]].thumb }));

export const CATEGORIES = ['Todas', ...PACKS.map((p) => p.title)];
export const DEFAULT_SHEET = 'mariposa';

/* -----------------------------------------------------------------------------
   Láminas creadas con IMÁGENES (tools/crear-lamina.html): se registran solas en
   assets/laminas/catalogo.json. Aquí se agregan a su materia (o a una nueva).
   ----------------------------------------------------------------------------- */
const SUBJECT_STYLE = {
  'Ciencias Naturales': ['🔬', 'from-emerald-500 to-teal-400'], 'Matemáticas': ['➗', 'from-sky-500 to-indigo-500'],
  'Lenguaje': ['📖', 'from-rose-500 to-orange-400'], 'Ciencias Sociales': ['🏘️', 'from-amber-500 to-yellow-400'],
  'Inglés': ['💬', 'from-blue-600 to-cyan-400'], 'Arte': ['🎨', 'from-fuchsia-500 to-pink-400'],
};
const EXTRA_COLORS = ['from-violet-500 to-purple-400', 'from-lime-500 to-green-400', 'from-orange-500 to-red-400', 'from-teal-500 to-cyan-400'];
let extraLoaded = null;
export function loadExtraSheets() {
  return (extraLoaded ??= (async () => {
    try {
      const res = await fetch('assets/laminas/catalogo.json', { cache: 'no-cache' });
      if (!res.ok) return;
      const list = await res.json();
      for (const e of list) {
        SHEETS[e.id] = { ...sheet(e.id, e.title, e.desc || '', e.grade || ''), json: `assets/laminas/${e.id}.json` };
        let pack = PACKS.find((p) => p.title === e.subject);
        if (!pack) {
          const [emoji, color] = SUBJECT_STYLE[e.subject] || ['📚', EXTRA_COLORS[PACKS.length % EXTRA_COLORS.length]];
          pack = { id: e.subject.toLowerCase().normalize('NFD').replace(/[^\w]+/g, '-'), title: e.subject, emoji, color, desc: e.subjectDesc || 'Láminas creadas por la editorial.', sheets: [], categories: [e.subject] };
          PACKS.push(pack);
          CATEGORIES.push(e.subject);
        }
        if (!pack.sheets.includes(e.id)) pack.sheets.push(e.id);
        pack.cover = SHEETS[pack.sheets[0]].thumb;
      }
    } catch (err) { console.warn('[catálogo] sin láminas extra', err); }
  })());
}
