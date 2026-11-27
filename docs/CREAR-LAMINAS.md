# Cómo crear una lámina nueva con imágenes

Con esta herramienta, un ilustrador agrega una lámina a la app sin programar. Solo necesita **un dibujo** y **un recorte por cada personaje** que debe salir en 3D.

**Herramienta:** abre la app → ⚙️ Ajustes → «✏️ Crear una lámina nueva». También puedes abrir directamente `tools/crear-lamina.html`. Usa **Chrome o Edge en una computadora**.

Hay un ejemplo completo en [docs/ejemplo-ilustracion/](ejemplo-ilustracion/): la lámina del océano y los recortes del pez y la tortuga.

---

## 1. Preparar las imágenes

### El dibujo para colorear

| Aspecto | Requisito |
|---|---|
| Formato | **PNG** (no JPG: pone borrosas las líneas) |
| Tamaño | Hoja A4 vertical, ideal **2480 × 3508 px** (300 ppp) |
| Estilo | Líneas **negras puras** sobre fondo **blanco**, sin sombras grises |
| Grosor de línea | Mínimo 4 px (unos 0,35 mm impresos) |
| Zonas para colorear | Figuras **cerradas** y no demasiado pequeñas |
| Marco y título | **No dibujarlos**: la herramienta los agrega |

**Para que la cámara la reconozca rápido** (muy importante):
- Incluye **zonas rellenas de negro** que el niño no vaya a pintar: suelo, rocas, cielo nocturno, etiquetas o siluetas.
- Llena la hoja de detalles distintos y evita espacios en blanco grandes.
- **No repitas** filas de dibujos idénticos. Si hay varios objetos iguales, añade detalles que los diferencien.

### Los recortes de personajes

| Aspecto | Requisito |
|---|---|
| Formato | **PNG con fondo transparente** |
| Tamaño | **Exactamente el mismo** que el dibujo (p. ej. 2480 × 3508) |
| Posición | El personaje en el **mismo lugar** que ocupa en el dibujo |
| Contenido | Solo el personaje; todo lo demás, transparente |
| Nombre del archivo | Se usa como nombre del personaje (p. ej. `Tortuga.png`) |

**Cómo hacer un recorte** en Photoshop, GIMP o Krita (gratis):
1. Abre el dibujo.
2. Selecciona el personaje con lazo o varita.
3. Copia y pega en una capa nueva, y oculta el fondo.
4. Exporta en PNG con el lienzo **completo**, sin recortar el tamaño.

Si no hay transparencia, la herramienta intenta separar el personaje del fondo blanco. Para eso su contorno debe estar cerrado.

---

## 2. Usar la herramienta

1. **Datos:**
   - Escribe el título, el subtítulo, la materia (o crea una nueva con «Otra…») y el grado.
   - Escribe la descripción y la explicación que se lee en voz alta.
   - Elige el idioma de la voz (español o inglés).
2. **Dibujo:** sube el PNG. Aparece en la vista previa con el marco (motivos en contorno, poca tinta) y el título. Evita las zonas negras grandes en tu dibujo: gastan mucha tinta.
3. **Personajes:** sube los recortes. Cada uno se marca con una línea punteada de color; comprueba que siga bien su contorno. Para cada personaje elige:
   - **Cómo sale:**
     - *De pie*: se levanta como un libro pop-up. Ideal para personajes.
     - *Con volumen*: sale y flota.
     - *Plano*: se eleva.
   - **Animación:** saltar, flotar, balancearse, girar, desplazarse o quieto.
   - **Qué dice al tocarlo:** una frase corta y educativa.
4. **Datos curiosos y Reto:** son opcionales. Cada pregunta lleva 3 opciones; marca la correcta.
5. **Generar** (unos 10–60 segundos). Mira el medidor de **reconocimiento**:
   - 🟢 **Muy buena:** similar a las láminas incluidas.
   - 🟠 **Aceptable** o 🔴 **Baja:** agrega zonas negras o detalles al dibujo y vuelve a generar.
6. **👀 Ver en 3D:** prueba la lámina en la computadora, sin cámara. Pulsa «Colorear al azar».
7. **💾 Guardar en el proyecto:** elige la carpeta del proyecto, la que contiene `index.html`. La lámina aparece sola en la **Biblioteca**, dentro de su materia.

Si el navegador no permite guardar en la carpeta, se descargan los archivos. Cópialos así:
- `<id>.mind`, `<id>.png`, `<id>-impresion.png`, `<id>-preview.webp` y `<id>-thumb.webp` → `assets/targets/`
- `<id>.json` y `catalogo.json` → `assets/laminas/`

---

## 3. Publicar

Sube los archivos nuevos al servidor (GitHub Pages o Vercel), igual que el resto del proyecto. No hay que tocar código.

- **Quitar una lámina:** borra su entrada en `assets/laminas/catalogo.json`.
- **Cambiarla:** vuelve a crearla con el **mismo título**. Se reemplazan sus archivos.

> ⚠️ Si cambias el dibujo de una lámina ya impresa, hay que **volver a imprimirla**: el reconocimiento se basa en el dibujo exacto.

---

## Alternativa para ilustradores que trabajan en vectores (SVG)

Así se crearon «Animales de la granja», «El tren de los números», «El abecedario», «Medios de transporte», «My Pets» y «Los colores del arcoíris». Úsalas como plantilla: están en `assets/ilustraciones/`.

1. **Dibuja** en Illustrator, Inkscape o Figma, en una hoja de 1240 × 1754 (A4 vertical).
2. **Pon cada personaje en su propio grupo** con un id que empiece por `p-`, por ejemplo `<g id="p-vaca">`. Todo lo demás es fondo.
3. **Exporta** como `assets/ilustraciones/<nombre>.svg`.
4. **Crea** `<nombre>.json` con los textos. Copia uno existente: título, materia, descripción, voz, lo que dice cada personaje (`chars`), datos curiosos y preguntas.
5. **Ejecuta** `node tools/importar-ilustraciones.mjs <nombre>` con el servidor local abierto.

La herramienta recorta cada grupo `p-…` por su cuenta, genera el 3D y el reconocimiento, y añade la lámina a la Biblioteca. Al terminar indica la calidad de reconocimiento de cada lámina.

**Estilo de las láminas incluidas** (para mantener la identidad visual):
- trazo negro de 8 px con puntas redondeadas;
- personajes de formas redondas, con ojos negros y un brillo blanco;
- personajes que hablan en primera persona;
- siempre una zona negra sólida (suelo, carretera, mar o etiquetas) con detalles blancos.
