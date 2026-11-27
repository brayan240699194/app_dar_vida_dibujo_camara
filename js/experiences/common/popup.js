/* =============================================================================
   MOTOR "LIBRO POP-UP": convierte una definición de lámina en una escena 3D viva
   -----------------------------------------------------------------------------
   Cada elemento (item) de la lámina se dibuja en papel y se construye en 3D con
   la MISMA forma; sus UV apuntan a su propio dibujo → toma los colores del niño.
     solid: 'sphere'  esfera que sale del círculo dibujado
            'extrude' figura con volumen (letras, figuras, frutas…)
            'card'    tarjeta que se levanta del papel como un libro pop-up
            'flat'    lámina plana flotante (p. ej. anillos de Saturno)
     anim:  'bounce' | 'float' | 'spin' | 'sway' | 'drive' | 'none'
     group: grupos que giran alrededor de un centro (órbitas, mandalas)
     fruit: 'apple' → la esfera es una manzana de verdad: forma con hundido, tallo y hojita
            (la hojita toma el color que el niño le dio en el dibujo)
     model: (opcional) .glb hecho en Blender, en coordenadas de HOJA y con UV = lámina
            (ver tools/blender/). Sustituye la figura inflada. Usa sus animaciones
            Idle / Caminar / Accion. Siempre se ve DE PERFIL, como en la lámina impresa,
            y se mueve según
     motion: 'walk' (pasea a los lados) | 'fly' / 'swim' (flota a `height` y pasea)
             | 'drive' (va y viene más lejos) | 'stay' (se queda en su sitio)
     facing: 'right' si el personaje está dibujado mirando a la derecha (frente = +X)
     turn:   false: nunca se da la vuelta (sol, nubes, tren)
   ============================================================================= */
import * as THREE from 'three';
import { ASPECT as A, PAPER_WHITE_POINTS, drawPopupSheet, centerOf, bottomOf, almond } from './frame.js';

const ax = (x) => x - 0.5, ay = (y) => A / 2 - y;
const clamp01 = (v) => Math.min(1, Math.max(0, v));
const easeOutBack = (t) => 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2;
const X_AXIS = new THREE.Vector3(1, 0, 0);
const angDiff = (a, b) => { const d = (a - b) % (2 * Math.PI); return d > Math.PI ? d - 2 * Math.PI : d < -Math.PI ? d + 2 * Math.PI : d; };

function setSheetUV(geo, fn) {
  const p = geo.attributes.position, uv = new Float32Array(p.count * 2), v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const [x, y] = fn(v); uv[i * 2] = x; uv[i * 2 + 1] = y / A; }
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  return geo;
}
/** Manzana: perfil de revolución más ancho arriba, con el hundido del tallo y el de abajo. */
function appleGeometry(r) {
  const prof = [], n = 24;
  for (let i = 0; i <= n; i++) {
    const phi = -Math.PI / 2 + (Math.PI * i) / n, t = i / n;
    const top = Math.max(0, (t - 0.82) / 0.18), bot = Math.max(0, (0.1 - t) / 0.1);
    prof.push(new THREE.Vector2(
      Math.max(0, r * Math.cos(phi) * (0.93 + 0.09 * Math.sin(phi))),
      r * Math.sin(phi) * 0.9 - r * 0.22 * top * top + r * 0.06 * bot,
    ));
  }
  prof[0].x = 0; prof[n].x = 0;
  return new THREE.LatheGeometry(prof, 32);
}

const toShape = (pts, ox, oy) => new THREE.Shape(pts.map(([x, y]) => new THREE.Vector2(x - ox, oy - y)));
const toPath = (pts, ox, oy) => new THREE.Path(pts.map(([x, y]) => new THREE.Vector2(x - ox, oy - y)));

/**
 * Figura "INFLADA" (como un peluche) a partir de un contorno de la lámina.
 * 1) triangula el contorno; 2) subdivide los triángulos para tener puntos interiores;
 * 3) eleva cada punto según su distancia al borde con un perfil circular
 *    z = H·√(1 − (1 − d/dmax)²) → bordes redondeados y centro abombado;
 * 4) duplica la cara hacia atrás (−z) para que tenga volumen por ambos lados.
 * Las UV siguen siendo la proyección de la lámina → toma los colores del niño.
 */
function inflateGeometry(pts, ox, oy, k, [ucx, ucy], { levels = 3, scale = 0.9, maxH = 0.075 } = {}) {
  let P = pts.map(([x, y]) => new THREE.Vector2(x - ox, oy - y));
  if (THREE.ShapeUtils.isClockWise(P)) P = P.reverse();
  const nb = P.length;
  const V = P.map((p) => [p.x, p.y]);
  let F = THREE.ShapeUtils.triangulateShape(P, []).map((f) => [...f]);
  for (let l = 0; l < levels; l++) {
    const cache = new Map(), NF = [];
    const mid = (a, b) => {
      const key = a < b ? `${a}_${b}` : `${b}_${a}`;
      let i = cache.get(key);
      if (i === undefined) { i = V.length; V.push([(V[a][0] + V[b][0]) / 2, (V[a][1] + V[b][1]) / 2]); cache.set(key, i); }
      return i;
    };
    for (const [a, b, c] of F) { const ab = mid(a, b), bc = mid(b, c), ca = mid(c, a); NF.push([a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]); }
    F = NF;
  }
  const D = V.map(([x, y]) => {
    let best = Infinity;
    for (let i = 0; i < nb; i++) {
      const a = P[i], b = P[(i + 1) % nb], ex = b.x - a.x, ey = b.y - a.y;
      const t = Math.max(0, Math.min(1, ((x - a.x) * ex + (y - a.y) * ey) / (ex * ex + ey * ey || 1)));
      best = Math.min(best, Math.hypot(x - a.x - ex * t, y - a.y - ey * t));
    }
    return best;
  });
  const dmax = Math.max(...D, 1e-4);
  const H = Math.min(dmax * scale, maxH);
  const n = V.length, pos = new Float32Array(n * 6), uv = new Float32Array(n * 4), idx = [];
  V.forEach(([x, y], i) => {
    const z = H * Math.sqrt(Math.max(0, 1 - (1 - D[i] / dmax) ** 2));
    pos.set([x, y, z], i * 3); pos.set([x, y, -z], (i + n) * 3);
    const sx = ox + x, sy = oy - y;
    const u = ucx + (sx - ucx) * k, v = (ucy + (sy - ucy) * k) / A;
    uv.set([u, v], i * 2); uv.set([u, v], (i + n) * 2);
  });
  for (const [a, b, c] of F) idx.push(a, b, c, a + n, c + n, b + n);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  geo.setIndex(idx);
  geo.computeVertexNormals();
  return { geometry: geo, H };
}

let blobTex = null;
function blobTexture() {
  if (blobTex) return blobTex;
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const g = c.getContext('2d'), grd = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  grd.addColorStop(0, 'rgba(20,10,40,.5)'); grd.addColorStop(1, 'rgba(20,10,40,0)');
  g.fillStyle = grd; g.fillRect(0, 0, 64, 64);
  return (blobTex = new THREE.CanvasTexture(c));
}

/** Carga los .glb de los personajes que tienen `model` (rutas relativas a la raíz de la app). */
const MODELS_VERSION = 9;                         // súbelo al regenerar los .glb (evita la caché del celular)
const modelUrl = (path) => `${new URL(`../../../${path}`, import.meta.url).href}?v=${MODELS_VERSION}`;
const modelFiles = new Map();                     // url → Promise<ArrayBuffer>

/** Empieza a DESCARGAR los .glb en cuanto se abre la lámina (en paralelo con la cámara),
 *  para que al reconocer la hoja los personajes ya estén listos. */
function fetchModels(def) {
  for (const it of def.items) {
    if (!it.model) continue;
    const url = modelUrl(it.model);
    if (!modelFiles.has(url)) {
      modelFiles.set(url, fetch(url).then((r) => { if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.arrayBuffer(); }));
    }
  }
}

async function loadModels(def) {
  const withModel = def.items.filter((it) => it.model);
  if (!withModel.length) return {};
  fetchModels(def);
  const { GLTFLoader } = await import('three/addons/loaders/GLTFLoader.js');
  const loader = new GLTFLoader();
  const entries = await Promise.all(withModel.map(async (it) => {
    const url = modelUrl(it.model);
    try { return [it.id, await loader.parseAsync(await modelFiles.get(url), '')]; }
    catch (err) {
      modelFiles.delete(url);                     // se reintenta la próxima vez
      console.warn(`[popup] no se pudo cargar ${it.model}; se usa la figura inflada`, err);
      return null;
    }
  }));
  return Object.fromEntries(entries.filter(Boolean));
}

class PopupScene {
  constructor(ctx, def, models = {}) {
    this.ctx = ctx; this.def = def; this.models = models;
    this._d = new THREE.Vector3();
    this.root = new THREE.Group();
    this.paint = new THREE.MeshStandardMaterial({ map: ctx.sheetTexture, side: THREE.DoubleSide, roughness: 0.7 });
    this.colorMaterials = [this.paint];
    this.items = []; this.groups = {};
    this.emerged = false; this.t0 = 0; this.time = 0; this.queue = [];

    // Grupos (órbitas / anillos que giran)
    for (const [name, g] of Object.entries(def.groups || {})) {
      const grp = new THREE.Group();
      const parent = g.parent ? this.groups[g.parent] : null;
      const pc = parent ? parent.userData.center : [0.5, A / 2];
      grp.position.set(ax(g.cx) - ax(pc[0]), ay(g.cy) - ay(pc[1]), 0);
      // shrink: tras aparecer, la órbita se encoge hacia el centro (todo queda a la vista)
      grp.userData = { center: [g.cx, g.cy], spin: g.spin || 0, shrink: g.shrink ?? 1, k: 1, home: grp.position.clone(), parentGrp: parent };
      (parent || this.root).add(grp);
      this.groups[name] = grp;
    }
    def.items.forEach((it, i) => this.items.push(this.buildItem(it, i)));

    this.pickables = this.items.map((o) => ({ object: o.pivot, onTap: () => this.tapItem(o) }));
    const firstCard = def.info?.cards?.[0]?.id;
    this.hotspots = this.items.filter((o) => o.def.label).map((o) => ({ label: o.def.label, object: o.inner, card: o.def.card || firstCard }));
    this.actions = [
      { id: 'narrar', label: def.storyLabel || 'Escuchar y aprender', icon: '📖' },
      { id: 'fiesta', label: '¡Fiesta!', icon: '🎉' },
      { id: 'girar', label: 'Dar vueltas', icon: '🌀' },
      { id: 'renacer', label: 'Volver a salir', icon: '✨' },
    ];
  }

  buildItem(it, index) {
    // Un modelo 3D se apoya por los pies como las figuras de pie ('card'), sea cual sea `solid`
    const solid = this.models[it.id] ? 'card' : it.solid || (it.circle ? 'sphere' : 'extrude');
    const pts = it.pts;
    let ox, oy;
    if (it.circle) [ox, oy] = it.circle;
    else if (solid === 'card') { ox = centerOf(pts)[0]; oy = bottomOf(pts); }
    else [ox, oy] = it.center || centerOf(pts);

    const parent = it.group ? this.groups[it.group] : this.root;
    const pc = it.group ? parent.userData.center : null;
    const pivot = new THREE.Group(), inner = new THREE.Group();
    pivot.add(inner);
    pivot.position.set(pc ? ax(ox) - ax(pc[0]) : ax(ox), pc ? ay(oy) - ay(pc[1]) : ay(oy), 0);
    parent.add(pivot);

    let mat = this.paint;
    if (it.glow) {
      mat = this.paint.clone();
      mat.emissive = new THREE.Color(it.glow);
      this.colorMaterials.push(mat);
    }
    let geo, lift = it.lift ?? 0, baseZ = 0;
    const k = it.uvInset ?? 0.95;
    const gltf = this.models[it.id];
    if (gltf) {
      // Modelo de Blender: ya está en coordenadas de hoja (x, −y, z hacia el alumno)
      // y sus UV apuntan a la lámina → solo se mueve al pivote del personaje.
      const model = gltf.scene;
      model.position.set(-ox, oy, 0);
      model.traverse((m) => {
        if (!m.isMesh) return;
        m.frustumCulled = false;                       // mallas con esqueleto: su caja no sigue a la animación
        if (m.material.name.startsWith('Colorable')) m.material = mat;
      });
      const box = new THREE.Box3().setFromObject(model);
      inner.userData.halfDepth = Math.max(-box.min.z, box.max.z);   // para apoyarlo delante de una hoja vertical
      inner.add(model);
      let mixer = null, clips = {};
      if (gltf.animations.length) {
        mixer = new THREE.AnimationMixer(model);
        clips = Object.fromEntries(gltf.animations.map((c) => [c.name, mixer.clipAction(c)]));
        // Idle / Caminar / Accion (tools/blender/lv_blender.py); un .glb sin ellas repite todo
        if (clips.Idle) clips.Idle.play();
        else Object.values(clips).forEach((a) => a.play());
      }
      return this.finishItem(it, index, { solid, pivot, inner, mesh: model, ox, oy, parent, pts, baseZ, lift, mixer, clips });
    }
    if (solid === 'sphere') {
      const r = it.circle[2];
      geo = it.fruit === 'apple' ? appleGeometry(r) : new THREE.SphereGeometry(r, 28, 18);
      setSheetUV(geo, (v) => [ox + v.x * 0.8, oy - v.y * 0.8]);
      baseZ = r;
    } else if (it.puffy && (solid === 'extrude' || solid === 'card')) {
      // Personaje inflado (volumen redondeado por delante y por detrás)
      const uvc = solid === 'card' ? centerOf(pts) : [ox, oy];
      const r = inflateGeometry(pts, ox, oy, k, uvc);
      geo = r.geometry;
      if (solid === 'extrude') baseZ = r.H;          // apoyado sobre el papel
    } else if (solid === 'extrude' || (solid === 'card' && it.thick)) {
      // 'card' + thick: figura de pie CON volumen (personajes recortados de una imagen)
      const shape = toShape(pts, ox, oy);
      (it.holes || []).forEach((h) => shape.holes.push(toPath(h, ox, oy)));
      const depth = it.depth ?? (solid === 'card' ? 0.018 : 0.035);
      geo = new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: true, bevelThickness: 0.004, bevelSize: 0.003, bevelSegments: 2, curveSegments: 8 });
      if (solid === 'card') geo.translate(0, 0, -depth / 2);
      // Tapas: proyección directa del dibujo. Paredes laterales: se muestrea un poco
      // HACIA DENTRO (k más pequeño) para que tomen el color del niño y no la línea negra.
      const [ucx, ucy] = solid === 'card' ? centerOf(pts) : [ox, oy];
      const n = geo.attributes.normal, p = geo.attributes.position, uv = new Float32Array(p.count * 2);
      for (let i = 0; i < p.count; i++) {
        const kk = Math.abs(n.getZ(i)) > 0.7 ? k : k * 0.84;
        const x = ox + p.getX(i), y = oy - p.getY(i);
        uv[i * 2] = ucx + (x - ucx) * kk; uv[i * 2 + 1] = (ucy + (y - ucy) * kk) / A;
      }
      geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    } else if (solid === 'flat') {
      const shape = toShape(pts, ox, oy);
      (it.holes || []).forEach((h) => shape.holes.push(toPath(h, ox, oy)));
      geo = setSheetUV(new THREE.ShapeGeometry(shape, 24), (v) => [ox + v.x, oy - v.y]);
    } else { // card
      geo = setSheetUV(new THREE.ShapeGeometry(toShape(pts, ox, oy), 12), (v) => {
        const [cx, cy] = centerOf(pts);
        const x = v.x + ox, y = oy - v.y;
        return [cx + (x - cx) * k, cy + (y - cy) * k];
      });
    }
    const mesh = new THREE.Mesh(geo, mat);
    inner.add(mesh);
    if (it.tilt) mesh.rotation.x = it.tilt;
    if (it.fruit === 'apple') this.addAppleParts(mesh, it.circle, mat);
    return this.finishItem(it, index, { solid, pivot, inner, mesh, ox, oy, parent, pts, baseZ, lift, mixer: null });
  }

  /** Tallo (marrón) y hojita (con el color del dibujo) en los mismos sitios que en la lámina. */
  addAppleParts(mesh, [cx, cy, r], mat) {
    const L = (x, y, z = 0) => new THREE.Vector3(x - cx, cy - y, z);          // hoja → local de la manzana
    const a = L(cx, cy - r * 0.72), b = L(cx + 0.006, cy - 0.062);
    this.stemMat ??= new THREE.MeshStandardMaterial({ color: 0x6b4423, roughness: 0.8 });
    const stem = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.08, r * 0.11, a.distanceTo(b), 8), this.stemMat);
    stem.position.copy(a).add(b).multiplyScalar(0.5);
    stem.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize());
    mesh.add(stem);

    const pts = almond([cx + 0.006, cy - 0.052], [cx + 0.04, cy - 0.068], 0.018);
    const geo = new THREE.ShapeGeometry(new THREE.Shape(pts.map(([x, y]) => new THREE.Vector2(x - cx, cy - y))), 6);
    const [lx, ly] = centerOf(pts);
    setSheetUV(geo, (v) => [lx + (v.x + cx - lx) * 0.8, ly + (cy - v.y - ly) * 0.8]);   // un poco hacia dentro: sin la línea negra
    const p = geo.attributes.position;                                       // hoja curvada, levantada del tallo
    for (let i = 0; i < p.count; i++) { const d = Math.hypot(p.getX(i) - 0.006, p.getY(i) - (0.052 - 0)); p.setZ(i, r * 0.25 + d * d * 6); }
    geo.computeVertexNormals();
    mesh.add(new THREE.Mesh(geo, mat));
  }

  /** Sombra, escala inicial y "cerebro" comunes a todos los personajes. */
  finishItem(it, index, { solid, pivot, inner, mesh, ox, oy, parent, pts, baseZ, lift, mixer, clips = {} }) {
    let shadow = null;
    if (solid !== 'flat' && !it.group && (solid !== 'card' || it.puffy || !mesh.isMesh)) {
      const size = solid === 'sphere' ? it.circle[2] * 2.6 : Math.max(0.05, (Math.max(...pts.map((p) => p[0])) - Math.min(...pts.map((p) => p[0]))) * 1.2);
      shadow = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: blobTexture(), transparent: true, depthWrite: false, opacity: 0 }));
      shadow.scale.set(size, size * (solid === 'card' ? 0.32 : 0.7), 1);
      shadow.position.set(ax(ox), ay(oy), 0.0015);
      shadow.renderOrder = -1;
      this.root.add(shadow);
    }
    pivot.scale.set(1, 1, 0.02);
    if (solid === 'card') pivot.scale.set(1, 1, 1);
    const alive = it.alive ?? this.def.alive ?? false;
    const brain = { act: null, k: 0, dur: 1, next: 1 + index * 0.8 + Math.random() * 2, from: new THREE.Vector2(), to: new THREE.Vector2(), off: new THREE.Vector2() };
    return { def: it, solid, pivot, inner, mesh, shadow, baseZ, lift, mixer, clips, clip: clips.Idle || null, yaw: 0, theta: 0, mirror: 1, spinAng: 0, model: !mesh.isMesh, delay: index * 0.07, jump: 0, spinLeft: 0, phase: index * 0.9, home: pivot.position.clone(), grp: it.group ? parent : null, alive, brain };
  }

  /* ------------------------------ por frame ------------------------------ */
  update(dt, t) {
    this.time = t;
    const since = this.emerged ? t - this.t0 : -1;
    for (const g of Object.values(this.groups)) {
      const u = g.userData;
      if (this.emerged) g.rotation.z += u.spin * dt;
      const target = this.emerged && since > 1.2 ? u.shrink : 1;
      u.k += (target - u.k) * Math.min(1, dt * 1.5);
      if (u.parentGrp) g.position.set(u.home.x * u.parentGrp.userData.k, u.home.y * u.parentGrp.userData.k, u.home.z);
    }

    for (const o of this.items) {
      const it = o.def;
      o.mixer?.update(dt);
      if (o.model) { this.updateModel(o, dt, since); continue; }
      // las manzanas también se ven de perfil (tallo y hojita arriba, como en el dibujo)
      if (it.fruit) { o.theta = (o.theta || 0) + (this.profileTilt(o) - (o.theta || 0)) * Math.min(1, dt * 4); o.mesh.rotation.x = o.theta; }
      if (o.grp && it.anim !== 'drive') o.pivot.position.set(o.home.x * o.grp.userData.k, o.home.y * o.grp.userData.k, o.pivot.position.z);
      const a = since < 0 ? 0 : clamp01((since - o.delay) / 0.7);
      const e = since < 0 ? 0 : easeOutBack(a);
      if (o.solid === 'card') {
        // Las figuras de pie miran hacia el celular: se inclinan si lo miras desde arriba
        // (si quedaran verticales se verían "acostadas", de canto) y giran un poco hacia ti.
        const [tilt, yaw] = this.facing(o);
        o.pivot.rotation.order = 'ZXY';
        o.pivot.rotation.z += (yaw - o.pivot.rotation.z) * Math.min(1, dt * 4);
        o.pivot.rotation.x = tilt * Math.min(1.08, e);
      } else {
        o.pivot.scale.set(1, 1, Math.max(0.02, e));
      }
      const z0 = (o.baseZ + o.lift) * Math.min(1, e);
      let z = z0, rz = 0, rx = 0;
      if (a >= 1) {
        const ph = t * (it.speed || 1) + o.phase;
        if (it.anim === 'bounce') z += Math.abs(Math.sin(ph * 3)) * 0.025;
        else if (it.anim === 'float') z += Math.sin(ph * 1.6) * 0.015;
        else if (it.anim === 'spin') o.inner.rotation[o.solid === 'card' ? 'y' : 'z'] += dt * 0.8 * (it.speed || 1);
        else if (it.anim === 'sway') rx = Math.sin(ph * 1.8) * 0.12;
        else if (it.anim === 'drive') {
          o.pivot.position.x = o.home.x + Math.sin(ph * 0.5) * (it.range || 0.15);
          o.inner.scale.x = Math.cos(ph * 0.5) >= 0 ? 1 : -1;
        }
      }
      if (o.jump > 0) {
        o.jump = Math.max(0, o.jump - dt * 1.6);
        z += Math.sin(Math.PI * (1 - o.jump)) * 0.09;
      }
      if (o.spinLeft > 0) {
        const step = Math.min(o.spinLeft, dt * 9);
        o.spinLeft -= step; rz += step;
        o.inner.rotation[o.solid === 'card' ? 'y' : 'z'] += step;   // las figuras de pie giran sobre su eje vertical
      }
      // ---- Vida propia: cada personaje decide qué hacer (pasear, saltar, menearse, girar) ----
      let hop = 0, squash = 0, wig = 0;
      if (o.alive && a >= 1) {
        const B = o.brain;
        if (!B.act && since > B.next && !this.queue.length) {
          const r = Math.random(), walks = it.anim !== 'drive' && !o.grp;
          B.act = walks && r < 0.4 ? 'walk' : r < 0.65 ? 'hop' : r < 0.85 ? 'wiggle' : 'spin';
          B.k = 0;
          B.dur = { walk: 1.8, hop: 0.75, wiggle: 1.1, spin: 1.2 }[B.act];
          if (B.act === 'walk') {
            B.from.copy(B.off);
            const ang = Math.random() * Math.PI * 2, rad = 0.03 + Math.random() * 0.09;
            B.to.set(Math.cos(ang) * rad, Math.sin(ang) * rad * 0.6);
          }
          if (B.act === 'spin') o.spinLeft = Math.PI * 2;
        }
        if (B.act) {
          B.k += dt / B.dur;
          const p = Math.min(1, B.k);
          if (B.act === 'walk') {
            const ep = p < 0.5 ? 2 * p * p : 1 - (-2 * p + 2) ** 2 / 2;
            B.off.lerpVectors(B.from, B.to, ep);
            hop = Math.abs(Math.sin(p * Math.PI * 5)) * 0.03;          // pasitos saltando
            squash = (hop < 0.006 ? 0.08 : -0.04);
          } else if (B.act === 'hop') {
            hop = Math.sin(Math.PI * p) * 0.09;
            squash = p < 0.15 ? 0.16 * (p / 0.15) : p > 0.85 ? 0.16 * ((1 - p) / 0.15) : -0.1;   // se aplasta, se estira, aterriza
          } else if (B.act === 'wiggle') {
            wig = Math.sin(p * Math.PI * 6) * 0.3 * (1 - p);
          }
          if (p >= 1) {
            if (B.act === 'hop' || B.act === 'walk') this.ctx.particles.emit(this.root.worldToLocal(o.pivot.getWorldPosition(new THREE.Vector3())).setZ(0.01), { count: 6, colors: [0xffffff], speed: 0.06, up: 0.02, gravity: 0, life: 0.5 });
            B.act = null; B.next = since + 1.5 + Math.random() * 3.5;
          }
        }
        if (!B.act) squash = Math.sin(t * 2.2 + o.phase) * 0.025;     // respira cuando está quieto
        if (it.anim !== 'drive' && !o.grp) o.pivot.position.set(o.home.x + B.off.x, o.home.y + B.off.y, o.pivot.position.z);
      }
      const flip = o.inner.scale.x < 0 ? -1 : 1;
      if (o.solid === 'card') {
        o.inner.position.y = 0; o.inner.position.z = 0; o.inner.rotation.x = rx; o.inner.rotation.z = wig;
        o.pivot.position.z = (z - z0) * 0.6 + hop;
        o.inner.scale.set(flip * (1 + squash * 0.5), 1 - squash, 1);
      } else {
        o.inner.position.z = z + hop; o.inner.rotation.x = rx;
        if (o.alive) { o.inner.rotation.y = wig; o.inner.scale.set(flip * (1 + squash * 0.5), 1 + squash * 0.5, 1 - squash); }
      }
      if (o.shadow) {
        const hz = (o.solid === 'card' ? o.pivot.position.z : z - z0) + hop;
        o.shadow.material.opacity = 0.8 * Math.min(1, e) / (1 + hz * 8);
        o.shadow.position.set(o.pivot.position.x, o.pivot.position.y, 0.0015);
      }
    }

    // Narración: cada paso hace saltar sus elementos mientras se escucha la frase
    if (this.queue.length) {
      const step = this.queue[0];
      if (!step.started) {
        step.started = true; step.t = 0;
        step.h = this.ctx.say(step.text);
        (step.ids || []).forEach((id, i) => setTimeout(() => this.jumpById(id), i * 220));
      }
      step.t += dt;
      if ((step.h.done && step.t > 0.6) || step.t > 2 + step.text.length * 0.09) this.queue.shift();
    }
  }

  /**
   * Personaje 3D de Blender: SIEMPRE de pie. Sale del papel creciendo y después vive
   * solo: pasea girándose hacia donde va (con su animación de caminar), hace su gesto
   * propio y, cuando está quieto, se vuelve hacia el celular.
   */
  updateModel(o, dt, since) {
    const it = o.def, B = o.brain;
    const motion = it.motion || 'walk';
    const a = since < 0 ? 0 : clamp01((since - o.delay) / 0.9);
    const grow = since < 0 ? 0 : easeOutBack(a);
    o.pivot.visible = grow > 0.001;
    // SIEMPRE DE PERFIL, como en la lámina impresa: se inclina para mostrarle su costado
    // a la cámara (mirando la hoja de frente queda igual que el dibujo; desde abajo, de pie).
    o.theta += (this.profileTilt(o) * (it.stand ?? 1) - o.theta) * Math.min(1, dt * 4);
    const theta = o.theta;
    o.pivot.rotation.order = 'XYZ';
    o.pivot.rotation.x = theta;

    // Pasea solo hacia los lados: así nunca se ve de frente ni de espaldas.
    let moving = false, flip = false;
    if (o.alive && a >= 1) {
      if (!B.act && since > B.next && !this.queue.length) {
        const r = Math.random();
        B.act = motion !== 'stay' && r < 0.6 ? 'walk' : r < 0.88 && o.clips.Accion ? 'gesture' : 'rest';
        B.k = 0;
        if (B.act === 'walk') {
          const range = Math.min(it.range ?? 0.06, motion === 'drive' ? 0.15 : 0.08);
          let x = (Math.random() * 2 - 1) * range;
          if (Math.abs(x - B.off.x) < 0.025) x = B.off.x > 0 ? -range / 2 : range / 2;
          B.from.copy(B.off);
          B.to.set(x, 0);
          B.dur = Math.max(0.8, B.from.distanceTo(B.to) / (it.walkSpeed ?? 0.06));
        } else if (B.act === 'gesture') B.dur = this.playClip(o, 'Accion', true);
        else B.dur = 1.5 + Math.random() * 1.5;
      }
      if (B.act === 'walk') {
        moving = true;
        // dibujado mirando a la izquierda (frente −X): para ir a la derecha se refleja como en
        // un espejo, así la cara sigue hacia el niño y se sigue viendo de perfil
        flip = it.turn !== false && (B.to.x > B.from.x) !== (it.facing === 'right');
        if (Math.abs((flip ? -1 : 1) - o.mirror) < 0.3) {               // primero se da la vuelta, luego avanza
          B.k += dt / B.dur;
          B.off.lerpVectors(B.from, B.to, Math.min(1, B.k));
        }
      } else if (B.act) B.k += dt / B.dur;
      if (B.act && B.k >= 1) { B.act = null; B.next = since + 1 + Math.random() * 3; }
    }
    o.mirror += ((flip ? -1 : 1) - o.mirror) * Math.min(1, dt * (moving ? 8 : 4));      // quieto: vuelve a la pose del dibujo
    const g = Math.max(0.001, grow);
    o.inner.scale.set(g * (Math.abs(o.mirror) < 0.05 ? 0.05 * Math.sign(o.mirror || 1) : o.mirror), g, g);
    if (o.spinLeft > 0) { const step = Math.min(o.spinLeft, dt * 7); o.spinLeft -= step; o.spinAng += step; } else o.spinAng = 0;
    o.pivot.rotation.y = o.spinAng;
    if (B.act !== 'gesture') this.playClip(o, moving ? 'Caminar' : 'Idle');

    // Altura: los que vuelan o nadan se separan del papel y se mecen en el aire
    const airborne = motion === 'fly' || motion === 'swim';
    let z = airborne ? (it.height ?? 0.08) * Math.min(1, grow) + Math.sin(this.time * 1.7 + o.phase) * 0.012 : 0;
    if (o.jump > 0) { o.jump = Math.max(0, o.jump - dt * 1.6); z += Math.sin(Math.PI * (1 - o.jump)) * 0.06; }
    // Desplazamiento en el marco del personaje (x, arriba, hacia la cámara) llevado a la hoja;
    // cuando se ve de frente, se apoya por delante de la hoja (no la atraviesa).
    const push = (o.inner.userData.halfDepth || 0) * Math.cos(theta) * Math.min(1, grow);
    this._d.set(B.off.x, z, push).applyAxisAngle(X_AXIS, theta);
    o.pivot.position.copy(o.home).add(this._d);
    if (o.shadow) {
      o.shadow.material.opacity = 0.8 * Math.min(1, grow) * Math.sin(theta) / (1 + z * 8);
      o.shadow.position.set(o.pivot.position.x, o.pivot.position.y, 0.0015);
    }
  }

  /** Inclinación (0 = en el plano de la hoja, π/2 = de pie sobre ella) con la que el costado
   *  del personaje queda mirando a la cámara. */
  profileTilt(o) {
    const cam = this.ctx.camera;
    if (!cam) return 0;
    this._v1 ??= new THREE.Vector3();
    const c = this.root.worldToLocal(cam.getWorldPosition(this._v1));
    const dy = c.y - o.home.y, dz = c.z - o.home.z;
    return dz <= 0 ? 0 : Math.min(Math.PI / 2, Math.max(0, Math.atan2(-dy, dz)));
  }

  /** Cambia de animación con un fundido; devuelve su duración (s). */
  playClip(o, name, once = false) {
    const next = o.clips[name];
    if (!next) return 0;
    if (next !== o.clip || once) {
      next.reset();
      next.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat, Infinity);
      next.clampWhenFinished = once;
      next.play();
      if (o.clip && o.clip !== next) next.crossFadeFrom(o.clip, 0.3, false);
      o.clip = next;
    }
    return next.getClip().duration;
  }

  /** Inclinación y giro para que una figura de pie dé la cara a la cámara. */
  facing(o) {
    const stand = (Math.PI / 2) * (o.def.stand ?? 1);
    const cam = this.ctx.camera;
    if (!cam) return [stand, 0];
    this._v1 ??= new THREE.Vector3(); this._v2 ??= new THREE.Vector3();
    const c = this.root.worldToLocal(cam.getWorldPosition(this._v1));
    const p = o.pivot.parent === this.root ? o.pivot.position : this.root.worldToLocal(o.pivot.getWorldPosition(this._v2));
    const dx = c.x - p.x, dy = c.y - p.y, dz = c.z - p.z, h = Math.hypot(dx, dy);
    if (dz <= 0) return [stand, 0];
    // inclinación: de pie (90°) si se mira de lado; hasta 50° si se mira desde arriba.
    const ideal = Math.atan2(h, dz);
    const tilt = Math.min(stand, Math.max(50 * Math.PI / 180, ideal * 0.6 + stand * 0.4));
    // giro suave hacia la cámara (máx. ±25°) para no verla de canto
    const yaw = h > 1e-3 ? Math.max(-0.45, Math.min(0.45, Math.atan2(dx, -dy))) : 0;
    return [tilt, yaw];
  }

  jumpById(id) {
    for (const o of this.items) if (o.def.id === id) { o.jump = 1; this.burst(o, 10); }
  }
  burst(o, count = 18) {
    const p = this.root.worldToLocal(o.inner.getWorldPosition(new THREE.Vector3()));
    this.ctx.particles.emit(p, { count, colors: [0xfde68a, 0xffffff, 0xf9a8d4, 0xa5f3fc], speed: 0.25, up: 0.12 });
  }

  /* ------------------------------ interacción ------------------------------ */
  tapItem(o) {
    if (!this.emerged) return;
    o.jump = 1;
    if (o.model && o.clips.Accion) {             // el animal hace su gesto (mugir, picotear…)
      Object.assign(o.brain, { act: 'gesture', k: 0, dur: this.playClip(o, 'Accion', true) });
    } else o.spinLeft = Math.PI * 2;
    this.burst(o);
    this.ctx.sfx.pop();
    const text = o.def.say || o.def.label;
    if (text) this.ctx.say(text);
  }
  emerge() {
    this.emerged = true; this.t0 = this.time;
    this.ctx.sfx.sparkle();
    this.ctx.particles.emit(new THREE.Vector3(0, 0, 0.05), { count: 60, colors: [0xfff3b0, 0xffffff, 0xf9a8d4], speed: 0.5, up: 0.2 });
    if (this.def.greeting) setTimeout(() => this.ctx.say(this.def.greeting), 900);
  }
  onTargetFound() {
    // Con modelos 3D no se espera a capturar los colores: salen enseguida y se pintan después
    const wait = this.items.some((o) => o.model) ? 900 : 3500;
    if (!this.emerged) this._fallback = setTimeout(() => { if (!this.emerged) this.emerge(); }, wait);
  }
  onColorsApplied(first) {
    if (first && !this.emerged) { clearTimeout(this._fallback); this.emerge(); }
  }
  runAction(id) {
    if (!this.emerged) { this.ctx.toast('Espera a que las figuras salgan de la lámina ✨'); return; }
    if (id === 'narrar') { this.ctx.stopSpeech(); this.queue = (this.def.story || []).map((s) => ({ ...s })); }
    else if (id === 'fiesta') this.celebrate();
    else if (id === 'girar') { this.items.forEach((o, i) => setTimeout(() => { o.spinLeft = Math.PI * 4; }, i * 60)); this.ctx.sfx.whoosh(); }
    else if (id === 'renacer') {
      this.ctx.stopSpeech(); this.queue = [];
      this.emerged = false;
      setTimeout(() => this.emerge(), 300);
    }
  }
  celebrate() {
    this.items.forEach((o, i) => setTimeout(() => { o.jump = 1; this.burst(o, 8); }, i * 70));
    this.ctx.sfx.success();
  }
}

/** Crea la experiencia completa (la usa el motor AR) a partir de la definición. */
export function makePopupExperience(def) {
  fetchModels(def);
  // Láminas ilustradas: personajes INFLADOS (volumen redondeado) y con VIDA PROPIA
  if (def.fromImage) {
    def = {
      ...def,
      alive: def.alive ?? true,
      items: def.items.map((it) => ({ ...it, puffy: it.puffy ?? (it.solid === 'card' || it.solid === 'extrude') })),
    };
  }
  return {
    id: def.id,
    title: def.title,
    subtitle: def.subtitle,
    lang: def.lang,
    target: {
      src: `assets/targets/${def.id}.mind`,
      image: `assets/targets/${def.id}-preview.webp`,
      print: `assets/targets/${def.id}-impresion.png`,
      aspect: A,
    },
    paperWhitePoints: PAPER_WHITE_POINTS,
    // Láminas creadas desde imágenes (tools/crear-lamina.html) no tienen dibujo vectorial:
    // su imagen de referencia es target.image.
    fromImage: !!def.fromImage,
    drawSheet: def.fromImage ? undefined : (c, W) => drawPopupSheet(def, c, W),
    intro: def.intro,
    info: def.info,
    quiz: def.quiz,
    async create(ctx) { return new PopupScene(ctx, def, await loadModels(def)); },
  };
}
