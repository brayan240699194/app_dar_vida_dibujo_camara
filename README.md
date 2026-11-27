# Lámina Viva

App web de realidad aumentada para **imprimir, colorear y dar vida** a láminas educativas. Usa solo herramientas libres: **MindAR.js + Three.js + Tailwind**. Funciona en el navegador del celular, sin instalar nada.

## Biblioteca (15 láminas listas para imprimir y escanear)

Además de las 8 de la tabla, hay 7 láminas ilustradas: granja, tren de los números, abecedario, transportes, *My Pets*, arcoíris y el océano. Sus fuentes están en `assets/ilustraciones/` y se generan con `node tools/importar-ilustraciones.mjs`.

| Materia | Lámina | Qué pasa en 3D |
|---|---|---|
| Ciencias Naturales | La Mariposa | Sale del papel y vuela. Tiene ciclo de vida narrado y el juego del néctar. |
| Ciencias Naturales | El Sistema Solar | Los planetas salen de la hoja y orbitan el Sol. La Luna gira alrededor de la Tierra. |
| Matemáticas | Figuras geométricas | Las figuras planas se vuelven cuerpos 3D que giran. «Cuenta sus lados». |
| Matemáticas | Contemos del 1 al 5 | Las manzanas saltan mientras se cuentan en voz alta. |
| Lenguaje | Las vocales | Letras gigantes 3D, cada una con un dibujo (árbol, estrella, iglú, oso, uvas). |
| Ciencias Sociales | Mi comunidad | Casa, escuela, parque, hospital y tienda se levantan como un libro pop-up. |
| Inglés | Fruits | Vocabulario en inglés con voz en inglés. |
| Arte | Mandala | Las capas del mandala se elevan y giran como un caleidoscopio. |

Todas incluyen narración con subtítulos, datos curiosos, etiquetas 3D, un reto de preguntas y foto de evidencia.

## Cómo funciona

- **Colores exactos:** la lámina y el modelo 3D salen de las mismas formas (`sheet.js`). Cada vértice 3D sabe qué punto del papel le corresponde, así que el color del niño cae en su sitio. El detalle está en [js/colorizer.js](js/colorizer.js).
- **Poca tinta y reconocimiento rápido:** cada lámina tiene un marco con motivos únicos **en contorno** (nada de zonas negras sólidas), y el título va en letras huecas. Las láminas gastan cerca del 9 % de tinta, y la cámara las reconoce con calificación «muy buena»: más de 2700 puntos (el puntaje sale al compilar).
- **Las figuras no desaparecen:** si la cámara pierde la lámina, la escena sigue viva y el giroscopio la mantiene en su sitio. Al volver a ver la hoja, se re-ancla sola.
- **Ligera:**
  - cámara en HD, pero rastreo sobre una copia reducida;
  - pixel ratio limitado;
  - sombras falsas en lugar de mapas de sombra;
  - CSS ya compilado (14 KB);
  - WebP para miniaturas;
  - el motor 3D se precarga mientras el usuario navega.

## Estructura

```
index.html · imprimir.html
css/app.css (Tailwind compilado) · css/styles.css
js/main.js            navegación: Inicio (todas las láminas) y Cámara
js/catalog.js         materias y láminas
js/ar.js              motor AR (cámara, persistencia, captura, voz, reto, foto)
js/colorizer.js       homografía: video → textura del modelo
js/experiences/
  common/frame.js     marco, dibujo de láminas (sin three.js)
  common/popup.js     motor "libro pop-up" para láminas definidas con datos
  <lámina>/sheet.js   formas + textos + reto        <lámina>/index.js
assets/targets/       <id>.mind · <id>-impresion.png · <id>-preview.webp · <id>-thumb.webp
tools/                generar-lamina.html · compilar-lamina.mjs · vista-previa.html
```

## Probar y publicar

```bash
npx serve -l 5173 .                     # local
node tools/compilar-lamina.mjs          # regenera todas las láminas (o: ... vocales)
```

- **Vista 3D en el PC, sin cámara:** abre `http://localhost:5173/tools/vista-previa?exp=<id>`.
- **En el celular:** la cámara exige HTTPS. Usa un túnel (por ejemplo `ssh -p 443 -R0:localhost:5173 a.pinggy.io`) o publica en GitHub Pages o Vercel.
- **Diagnóstico:** `/?debug` muestra la capa de alineación y deja el estado en `window.__lv`.

## Añadir una lámina nueva con imágenes (sin programar)

Abre la app → ⚙️ Ajustes → **«✏️ Crear una lámina nueva»** (o `tools/crear-lamina.html`) y sigue la guía [docs/CREAR-LAMINAS.md](docs/CREAR-LAMINAS.md):

- **Qué se sube:** el dibujo en PNG y un recorte PNG transparente por personaje.
- **Qué hace la herramienta:**
  - pone el marco y el título;
  - traza el contorno de cada personaje para que salga en 3D;
  - prepara la narración, los datos y el reto;
  - compila el reconocimiento y mide qué tan fácil será reconocer la lámina;
  - la guarda en la biblioteca.

Hay un ejemplo de imágenes en `docs/ejemplo-ilustracion/` (la lámina «El océano»).

## Añadir una lámina nueva con código

1. Copia `js/experiences/figuras/` y edita `sheet.js`: formas, textos, narración y preguntas.
2. Añade el id en `tools/generar-lamina.html` (SHEET_IDS) y ejecuta `node tools/compilar-lamina.mjs <id>`.
3. Regístrala en `js/catalog.js`.

Para modelos hechos en Blender, usa `js/experiences/glb/` y [docs/GUIA-ASSETS.md](docs/GUIA-ASSETS.md).

## Personajes 3D hechos en Blender

Los personajes de las láminas ilustradas son modelos `.glb` con **esqueleto y animaciones**. Se generan con scripts de Blender, sin abrir la interfaz:

```bash
blender --background --factory-startup --python tools/blender/granja_modelos.py
```

- **Biblioteca común:** [tools/blender/lv_blender.py](tools/blender/lv_blender.py). Cuerpo orgánico de una pieza (primitivas fundidas), huesos, pesos, animaciones y exportación.
- **Un script por lámina:** `tools/blender/<lámina>_modelos.py`. Usa las medidas del SVG y genera `assets/models/<lámina>/*.glb` y un `.blend` editable.
- **Animaciones:** cada modelo trae tres.
  - `Idle`: respira, parpadea y mira.
  - `Caminar`: el ciclo de paso, aleteo o ruedas.
  - `Accion`: su gesto, como mugir o picotear. Lo hace al tocarlo.
- **Color:** cada vértice toma el color de la **zona** del dibujo que le corresponde. Se busca rellenando la lámina sin colorear desde unas semillas. Por eso la forma 3D puede ser más natural que el dibujo y el color sigue cayendo en su sitio.
- **En la lámina:** cada personaje del JSON (`assets/ilustraciones/<id>.json`, en `chars`, o `assets/laminas/<id>.json`, en `items`) lleva estos campos:
  - `"model"`;
  - `"motion"`: `walk`, `fly`, `swim`, `drive` o `stay`;
  - `"walkSpeed"`;
  - `"height"`, para los que vuelan o nadan;
  - `"facing": "right"`, si está dibujado mirando a la derecha.
- **En la app** ([popup.js](js/experiences/common/popup.js)):
  - siempre están de pie;
  - salen del papel creciendo;
  - pasean girándose hacia donde van;
  - cuando están quietos, se vuelven hacia el celular.
