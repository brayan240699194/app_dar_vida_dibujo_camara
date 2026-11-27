# Guía técnica de preparación de assets

Esta guía explica cómo preparar la **lámina**, el **modelo 3D** y el **marcador `.mind`** para que el efecto «Colorear en vivo» funcione con precisión.

> **Atajo:** la lámina «La Mariposa» se genera por código (`js/experiences/mariposa/sheet.js`) y su modelo 3D se construye con las mismas formas, así que no necesita Blender. Esta guía es para láminas con modelos propios (`?exp=glb`).

---

## 0. La regla de oro

> **Imagen de la lámina = espacio UV del modelo = imagen compilada en `.mind`.**

Los tres deben ser **el mismo archivo PNG**, con el mismo recorte y la misma proporción. La app «aplana» la hoja fotografiada a un cuadrado UV `[0,1]×[0,1]` que cubre **toda** esa imagen, de borde a borde:

```
 (0,1) ┌───────────────────────┐ (1,1)      UV en Blender
       │  marco decorativo     │            (v = 0 abajo)
       │   ┌───────────────┐   │
       │   │ isla UV frente│   │  ← el alumno colorea aquí
       │   │ isla UV lado  │   │
       │   └───────────────┘   │
 (0,0) └───────────────────────┘ (1,0)
```

Si un vértice tiene UV `(0.30, 0.62)` en Blender, tomará el color del punto situado al 30 % del ancho y al 62 % del alto de la hoja impresa (medido desde abajo a la izquierda).

---

## 1. Diseño de la lámina (PNG maestro)

| Parámetro | Valor recomendado |
|---|---|
| Formato | PNG, RGB, sin transparencia |
| Proporción | A4 vertical (1 : 1.414) o carta (1 : 1.294); fija una por colección |
| Resolución maestra | 2480 × 3508 px (A4 a 300 dpi) para imprimir |
| Resolución para compilar `.mind` | Reduce el maestro a **1000–1400 px de ancho** (mismo recorte) |
| Grosor de línea | ≥ 4 px a 300 dpi (≈ 0,35 mm), en negro puro |

**Rastreabilidad (lo más importante para MindAR):** el dibujo lineal en blanco y negro tiene pocos puntos característicos. Agrega elementos que **no se colorean** y que den textura a la imagen:

- Un **marco decorativo** de 8–12 % del ancho, con patrones **no repetitivos** (hojas, estrellas, iconos del tema y texto con el título de la lámina).
- Un **logo** de la editorial y un **número de lámina** en esquinas distintas.
- Escenario de fondo con trazos (rocas, plantas…) en las zonas que el modelo no usa.
- Evita las simetrías perfectas y las tramas repetidas (cuadrículas, rayas), porque confunden al tracker.

**Zonas de papel blanco:** deja libres de tinta y de color los 4 puntos que define `paperWhitePoints` de la experiencia (por defecto, el centro de cada margen, a un 3–4 % del borde). El shader los usa como referencia de «blanco» para corregir la luz amarilla o azulada del aula. Si tu marco cubre esos puntos, cambia sus coordenadas en `js/experiences/<id>/index.js`.

---

## 2. Mapeo UV en Blender (4.x)

Hay dos flujos. El **A** es el recomendado para material editorial nuevo.

### Flujo A: «del modelo a la lámina» (estilo Quiver)

1. **Modela y riggea** el personaje. Orientación: de frente mirando hacia **−Y** (vista *Front*, `Numpad 1`) y con los pies en `Z = 0`. Aplica las transformaciones: `Ctrl+A → All Transforms`.
2. **Una sola capa UV** llamada `UVMap`. La app solo usa `TEXCOORD_0`.
3. **Desenvuelve** con costuras pensadas para dibujar:
   - Marca costuras (`Ctrl+E → Mark Seam`) que separen **frente**, **lado** y **espalda**.
   - Para las partes que se ven desde el frente: entra en vista Front ortográfica (`Numpad 1` + `Numpad 5`), selecciona las caras y usa `U → Project From View (Bounds)`. Así la isla UV conserva la silueta que el niño reconoce.
   - **Truco Quiver:** la espalda y el lado oculto se **superponen** (espejados) sobre la isla del frente. En el UV Editor: selecciona la isla y usa `S X -1` para espejarla, luego muévela encima. Así la espalda hereda los colores del frente y el alumno no tiene que pintar lo que no ve.
   - Las partes pequeñas o internas (boca, plantas de los pies) se llevan a un área de color sólido o a una zona del marco.
4. **Encaja las islas en `[0,1]`.** Ninguna isla puede salir del cuadrado UV. No uses UDIM.
5. **Exporta el layout:** UV Editor → `UV → Export UV Layout` → PNG con **la misma resolución del PNG maestro** (por ejemplo, 2480×3508). Blender estira el cuadrado UV a la proporción de la imagen. Es correcto: la app hace lo mismo.
6. **El ilustrador dibuja sobre el layout** en Krita, GIMP o Inkscape (todos gratuitos). Cada isla se convierte en un dibujo reconocible: ojos, escamas, contornos. Después se añaden el marco y el fondo. Ese PNG final es la lámina.

### Flujo B: «de la lámina al modelo» (ya tienes el dibujo)

1. En el **UV Editor**, abre el PNG de la lámina (`Image → Open`). Blender lo muestra con su proporción real sobre el espacio `[0,1]`.
2. Material de prueba: en *Shading*, conecta `Image Texture (lámina.png)` a `Base Color`. Ver en modo *Material Preview*.
3. Selecciona las caras frontales, `U → Project From View`, y en el UV Editor **escala y mueve** la isla (`S`, `G`) hasta que coincida con el contorno dibujado.
4. Repite con cada parte y aplica el truco del espejo para la espalda.

### Reglas de precisión (para los dos flujos)

- **Margen de seguridad:** contrae cada isla un **1,5–3 %** hacia el interior del contorno negro. El tracking tiene un error de ±1–2 % y así la línea negra no «sangra» sobre el modelo.
- **Sangrado de color:** el ilustrador debe pedir que se pinte un poco por fuera de las zonas grandes. Las líneas gruesas ayudan.
- **Materiales:** pon todas las partes coloreables en un material llamado, por ejemplo, `Colorable`. Las partes que no deben cambiar (ojos brillantes, dientes) llevan otro material con su propia textura. Después pon `colorableMaterials: ['Colorable']` en `js/experiences/glb/index.js`.
- **Base Color** del material `Colorable`: blanco puro (1,1,1). La app sustituye su `map`.
- No uses *vertex colors* en las mallas coloreables.

### Animaciones

- Crea una **Action** por animación con nombres exactos: `Idle`, `Caminar`, `Rugir`, `Explicar`. Deben coincidir con `CONFIG.animations[].clip` de `js/experiences/glb/index.js`.
- Empuja cada acción al NLA (`Push Down`) o márcala con *Fake User* para que se exporte.
- Para que una etiqueta siga una parte del cuerpo, nombra los huesos `Head`, `Tail`, etc., y usa `node: 'Head'` en `CONFIG.hotspots`.

### Exportación glTF (`File → Export → glTF 2.0`)

| Opción | Valor |
|---|---|
| Format | **glTF Binary (.glb)** |
| Include | Selected Objects (modelo + armature) |
| Transform | **+Y Up ✔** |
| Mesh | UVs ✔ · Normals ✔ · Apply Modifiers ✔ · Vertex Colors ✘ |
| Material | Export · Images: *Automatic* (o *None* si todo es coloreable) |
| Compression | Draco ✔ (nivel 6) para reducir el peso de la descarga |
| Animation | ✔ · Mode: *Actions* · Always Sample ✔ |

**Presupuesto móvil:** ≤ 30 000 triángulos, ≤ 60 huesos, archivo `.glb` ≤ 5 MB y texturas no coloreables ≤ 1024 px.

Guárdalo como `assets/models/modelo.glb` (o cambia `CONFIG.model` en `js/experiences/glb/index.js`, y abre la app con `?exp=glb`).

> **Ejes:** la app rota el modelo +90° en X. Así, el +Y del glTF (arriba) apunta hacia fuera del papel y el frente del personaje (−Y en Blender, +Z en glTF) mira al alumno, hacia el borde inferior de la hoja.

---

## 3. Compilar el marcador `.mind` (gratis, en el navegador)

1. Abre el compilador oficial de MindAR: <https://hiukim.github.io/mind-ar-js-doc/tools/compile>
2. Arrastra el **PNG de la lámina** (versión de 1000–1400 px de ancho, el mismo recorte que el maestro).
3. Pulsa **Start** y espera. Se mostrarán los *feature points* detectados:
   - ✅ Bueno: muchos puntos repartidos por toda la hoja, sobre todo en el marco.
   - ❌ Malo: puntos concentrados en una sola zona o casi ninguno. En ese caso, añade detalle al marco y al fondo.
4. **Download compiled** → renómbralo como `lamina-01.mind` y colócalo en `assets/targets/`.
5. Copia también el PNG como `assets/targets/lamina-01.png`. Lo usa el modo de verificación `?uvtest=1`.

**Varias láminas en un mismo `.mind`:** arrastra varias imágenes en el compilador. El orden de carga es el índice que va en el orden de las imágenes (la app usa la primera, índice 0). Si se usa un `.mind` por lámina, la descarga inicial es más ligera.

---

## 4. Impresión

- Imprime al **100 %**, sin la opción «Ajustar a la página» si eso cambia la proporción. Si el PNG tiene la proporción del papel, el ajuste no la altera.
- Usa papel **mate** (75–90 g). El papel brillante produce reflejos que roban color y confunden el tracking.
- Prueba los colores con crayones, lápices y marcadores: los marcadores dan los colores más vivos en la cámara.

---

## 5. Verificación paso a paso

| Prueba | Cómo | Qué debes ver |
|---|---|---|
| Tracking | Abre la app y apunta a la lámina | El modelo aparece estable sobre la hoja |
| Homografía | Abre `index.html?debug=1` | Una capa semitransparente coincide **exactamente** con el dibujo real, sin desplazamiento ni rotación |
| Mapeo UV | Abre `index.html?uvtest=1` | El modelo muestra la lámina original y las líneas caen sobre sus aristas |
| Color | Pinta y pulsa 🎨 | Los colores aparecen en las zonas correctas del modelo |

Si en `?uvtest=1` el dibujo sale **invertido verticalmente**, la imagen que asignaste en Blender no es la misma, o se aplicó `flipY` en otra herramienta. Revisa que exportaste desde Blender sin modificar las UV.
