/* =============================================================================
   EXPERIENCIA "LA MARIPOSA Y SU CICLO DE VIDA"
   -----------------------------------------------------------------------------
   Todo el modelo 3D se construye a partir de las formas de ./sheet.js (las mismas
   que se imprimen). Cada vértice guarda como UV su posición en la hoja:
       uv = (x, y / ASPECT)      (convención glTF, v = 0 arriba)
   Por eso, cuando el motor sustituye la textura por la lámina capturada con la
   cámara, cada parte 3D aparece EXACTAMENTE con los colores que pintó el alumno.

   Espacio del ancla (MindAR): hoja centrada, X → derecha, Y → arriba de la hoja,
   Z → fuera del papel. 1 unidad = ancho de la hoja.
   ============================================================================= */
import * as THREE from 'three';
import * as S from './sheet.js';

const A = S.ASPECT;
const ax = (x) => x - 0.5;             // hoja → ancla
const ay = (y) => A / 2 - y;
const TAU = Math.PI * 2;
const ease = (t) => (t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2);
const easeOutBack = (t) => 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2;
const lerpAngle = (a, b, k) => a + (((b - a + Math.PI) % TAU + TAU) % TAU - Math.PI) * k;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

/* ---------------------------- geometría con UV de hoja ---------------------------- */
/** Asigna UV proyectando cada vértice a la hoja con fn(v) → [x, y] (coords de hoja). */
function setSheetUV(geo, fn) {
  const p = geo.attributes.position, uv = new Float32Array(p.count * 2), v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i);
    const [x, y] = fn(v);
    uv[i * 2] = x; uv[i * 2 + 1] = y / A;
  }
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  return geo;
}

/**
 * Polígono de la hoja → ShapeGeometry plana, con origen local en el punto de hoja (ox, oy).
 * inset: las UV se contraen hacia el centroide para que el borde 3D muestre la línea
 * negra del dibujo (y no el papel o la mesa) aunque el tracking tenga 1–2 % de error.
 */
function sheetShape(points, ox, oy, inset = 0.985) {
  const shape = new THREE.Shape(points.map(([x, y]) => new THREE.Vector2(x - ox, oy - y)));
  const cx = points.reduce((a, p) => a + p[0], 0) / points.length;
  const cy = points.reduce((a, p) => a + p[1], 0) / points.length;
  return setSheetUV(new THREE.ShapeGeometry(shape), (v) => {
    const x = v.x + ox, y = oy - v.y;
    return [cx + (x - cx) * inset, cy + (y - cy) * inset];
  });
}
/** UV de una esfera/elipsoide proyectada desde arriba sobre su círculo dibujado (k < 1 evita el contorno). */
const domeUV = (cx, cy, k = 0.8, oyLocal = 0) => (v) => [cx + v.x * k, cy - (v.y - oyLocal) * k];

/**
 * Forma de almendra (hoja/pétalo) como MALLA con vértices interiores, para poder
 * curvarla en 3D. Su borde coincide con almond() de sheet.js.
 * frame 'along': origen en la base y eje +X hacia la punta (para pivotar pétalos/hojas).
 * frame 'sheet': coordenadas de hoja relativas a (ox, oy).
 */
function almondMesh(base, tip, w, sharp, { frame = 'along', ox = 0, oy = 0, curl = 0, arch = 0, N = 18, M = 6 } = {}) {
  const dx = tip[0] - base[0], dy = tip[1] - base[1];
  const len = Math.hypot(dx, dy), ux = dx / len, uy = dy / len, px = -uy, py = ux;
  const pos = [], uv = [], idx = [];
  for (let i = 0; i <= N; i++) {
    const t = i / N, hw = (w / 2) * Math.pow(Math.sin(Math.PI * t), sharp);
    for (let j = 0; j <= M; j++) {
      const s = -1 + (2 * j) / M;
      const X = base[0] + ux * len * t + px * hw * s, Y = base[1] + uy * len * t + py * hw * s;
      const z = curl * hw * s * s + arch * len * Math.sin(Math.PI * t);
      if (frame === 'along') pos.push(len * t, -hw * s, z);
      else pos.push(X - ox, oy - Y, z);
      // UV ligeramente hacia dentro del contorno (ver sheetShape)
      const tu = 0.03 + t * 0.94, su = s * 0.88;
      const hwu = (w / 2) * Math.pow(Math.sin(Math.PI * tu), sharp);
      uv.push(base[0] + ux * len * tu + px * hwu * su, (base[1] + uy * len * tu + py * hwu * su) / A);
    }
  }
  for (let i = 0; i < N; i++) for (let j = 0; j < M; j++) {
    const a = i * (M + 1) + j, b = a + M + 1;
    idx.push(a, b, a + 1, b, b + 1, a + 1);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return { geometry: g, angle: Math.atan2(-uy, ux), len };   // angle: dirección en el plano local (y arriba)
}

/** Punto a lo largo de una polilínea por fracción de longitud. */
function alongPolyline(pts, f) {
  const segs = []; let total = 0;
  for (let i = 1; i < pts.length; i++) { const d = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); segs.push(d); total += d; }
  let target = clamp(f, 0, 1) * total;
  for (let i = 0; i < segs.length; i++) {
    if (target <= segs[i]) { const k = target / segs[i]; return [pts[i][0] + (pts[i + 1][0] - pts[i][0]) * k, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * k]; }
    target -= segs[i];
  }
  return pts.at(-1);
}

/* ================================== ESCENA ================================== */
class MariposaScene {
  constructor(ctx) {
    this.ctx = ctx;
    this.root = new THREE.Group();
    this.root.name = 'mariposa-root';
    this.dt = 0; this.time = 0;
    this.task = null; this.fx = [];
    this.emerged = false; this.busy = false;

    // Material compartido por todas las partes coloreables: su .map lo cambia el motor
    this.paint = new THREE.MeshStandardMaterial({ map: ctx.sheetTexture, side: THREE.DoubleSide, roughness: 0.75, metalness: 0 });
    this.dark = new THREE.MeshStandardMaterial({ color: 0x1f1b2e, roughness: 0.5 });
    this.colorMaterials = [this.paint];

    this.buildButterfly();
    this.buildFlower();
    this.buildLeafAndCaterpillar();
    this.buildLifecycleProps();
    this.buildShadows();

    this.hotspots = [
      { label: 'Antenas', object: this.bf.knobR, card: 'antenas' },
      { label: 'Alas', object: this.bf.wingSpot, card: 'alas' },
      { label: 'Néctar', object: this.fl.centerMesh, card: 'nectar' },
      { label: 'Oruga', object: this.cat.segs.at(-1), card: 'oruga' },
    ];
    // Plano invisible sobre el papel: tocar la hoja hace que la mariposa vuele allí
    this.paperHit = new THREE.Mesh(new THREE.PlaneGeometry(1, A), new THREE.MeshBasicMaterial({ visible: false }));
    this.root.add(this.paperHit);
    this.pickables = [
      { object: this.bf.g, onTap: () => this.tapButterfly() },
      { object: this.fl.g, onTap: () => this.tapFlower() },
      { object: this.cat.g, onTap: () => this.tapCaterpillar() },
      { object: this.paperHit, onTap: (p) => this.tapPaper(p) },
    ];
    this.actions = [
      { id: 'juego', label: 'Juego del néctar', icon: '🍯' },
      { id: 'ciclo', label: 'Ciclo de vida', icon: '🐛' },
      { id: 'volar', label: 'Volar', icon: '🦋' },
      { id: 'flor', label: 'Ir a la flor', icon: '🌸' },
      { id: 'pirueta', label: 'Pirueta', icon: '🌀' },
      { id: 'renacer', label: 'Volver a salir', icon: '✨' },
    ];
    this.timers = { munch: 5, pollen: 2 };
    this.game = null;
  }

  /* ------------------------------ MARIPOSA ------------------------------ */
  buildButterfly() {
    const B = S.BUTTERFLY, [cx, cy] = B.center, h = B.hinge;
    const g = new THREE.Group(), yaw = new THREE.Group(), tilt = new THREE.Group();
    g.add(yaw); yaw.add(tilt);
    const mk = (geo, mat = this.paint) => { const m = new THREE.Mesh(geo, mat); m.castShadow = true; return m; };

    // Alas: cada una en su pivote sobre el eje del cuerpo (aletean girando en Y)
    const piv = (side) => { const p = new THREE.Group(); p.position.x = side * h; tilt.add(p); return p; };
    const fR = piv(1), hR = piv(1), fL = piv(-1), hL = piv(-1);
    fR.add(mk(sheetShape(B.wings.foreR, cx + h, cy)));
    hR.add(mk(sheetShape(B.wings.hindR, cx + h, cy)));
    fL.add(mk(sheetShape(B.wings.foreL, cx - h, cy)));
    hL.add(mk(sheetShape(B.wings.hindL, cx - h, cy)));
    // punto de referencia para la etiqueta "Alas"
    const wingSpot = new THREE.Object3D();
    wingSpot.position.set(0.76 - cx - h, cy - 0.33, 0.01);
    fR.add(wingSpot);

    // Cuerpo: torno (elipsoide alargado) — UV proyectado desde arriba
    const prof = [];
    for (let i = 0; i <= 18; i++) {
      const y = -B.body.ry + (2 * B.body.ry * i) / 18;
      prof.push(new THREE.Vector2(Math.max(0.002, B.body.rx * Math.sqrt(Math.max(0, 1 - (y / B.body.ry) ** 2))), y));
    }
    const bodyGeo = setSheetUV(new THREE.LatheGeometry(prof, 18), (v) => [cx + v.x * 0.7, cy - v.y * 0.96]);
    tilt.add(mk(bodyGeo));
    const headGeo = new THREE.SphereGeometry(B.head.r, 22, 16).translate(0, cy - B.head.cy, 0);
    tilt.add(mk(setSheetUV(headGeo, domeUV(B.head.cx, B.head.cy, 0.8, cy - B.head.cy))));

    // Antenas (tubos oscuros con bolitas)
    const antenna = (pts) => {
      const curve = new THREE.CatmullRomCurve3(pts.map(([x, y], i) => new THREE.Vector3(x - cx, cy - y, 0.012 + (i / (pts.length - 1)) * 0.035)));
      const tube = mk(new THREE.TubeGeometry(curve, 16, 0.0032, 6), this.dark);
      const knob = mk(new THREE.SphereGeometry(0.009, 12, 8), this.dark);
      knob.position.copy(curve.getPoint(1));
      tilt.add(tube, knob);
      return knob;
    };
    const knobR = antenna(B.antennaR);
    antenna(B.antennaL);

    g.position.set(ax(cx), ay(cy), 0.004);       // ¡empieza pegada a su dibujo!
    this.root.add(g);
    this.bf = {
      g, yaw, tilt, fR, hR, fL, hL, knobR, wingSpot,
      drawn: new THREE.Vector3(ax(cx), ay(cy), 0.004),
      home: new THREE.Vector3(ax(cx), ay(cy) + 0.02, 0.22),
      last: g.position.clone(), extraPitch: 0, faceMotion: true, bob: 0,
      flap: { mode: 'manual', manual: 0, phase: 0, speed: 13, amp: 0.6, base: 0.45, t: { speed: 13, amp: 0.6, base: 0.45 } },
    };
  }

  setFlap(speed, amp, base) { Object.assign(this.bf.flap.t, { speed, amp, base }); this.bf.flap.mode = 'auto'; }

  /* -------------------------------- FLOR -------------------------------- */
  buildFlower() {
    const F = S.FLOWER, [cx, cy] = F.center, base = F.stem.at(-1);
    const g = new THREE.Group();
    g.position.set(ax(base[0]), ay(base[1]), 0);
    const headPos = new THREE.Vector3(cx - base[0], base[1] - cy, 0.30);

    // Tallo: UV a lo largo del tallo dibujado (de la base hacia arriba)
    const curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, 0, 0.12),
      new THREE.Vector3(headPos.x * 0.5, headPos.y * 0.5, 0.23), headPos.clone(),
    ]);
    const stemGeo = new THREE.TubeGeometry(curve, 30, 0.0075, 8);
    const suv = stemGeo.attributes.uv;
    for (let i = 0; i < suv.count; i++) {
      const [x, y] = alongPolyline(F.stem, 1 - suv.getX(i));
      suv.setXY(i, x, y / A);
    }
    const stem = new THREE.Mesh(stemGeo, this.paint); stem.castShadow = true;
    g.add(stem);

    // Hojas del tallo
    F.leaves.forEach((l, i) => {
      const { geometry, angle } = almondMesh(l.base, l.tip, l.w, 0.8, { curl: 0.5 });
      const piv = new THREE.Group();
      piv.position.copy(curve.getPoint(i === 0 ? 0.2 : 0.34));
      piv.rotation.z = angle;
      const tiltG = new THREE.Group(); tiltG.rotation.y = -0.55;   // punta hacia arriba
      const m = new THREE.Mesh(geometry, this.paint); m.castShadow = true;
      tiltG.add(m); piv.add(tiltG); g.add(piv);
    });

    // Cabeza: pétalos pivotando en su base (abrir/cerrar) + centro
    const head = new THREE.Group();
    head.position.copy(headPos);
    head.rotation.x = 0.45;                        // mira hacia el alumno
    const petals = F.petals.map((p) => {
      const { geometry, angle } = almondMesh(p.base, p.tip, 0.068, 0.6, { curl: 0.35 });
      const piv = new THREE.Group();
      piv.position.set(p.base[0] - cx, cy - p.base[1], 0);
      piv.rotation.z = angle;
      const cup = new THREE.Group();
      const m = new THREE.Mesh(geometry, this.paint); m.castShadow = true;
      cup.add(m); piv.add(cup); head.add(piv);
      return cup;
    });
    const cGeo = new THREE.SphereGeometry(F.centerR, 24, 12).scale(1, 1, 0.4);
    const centerMesh = new THREE.Mesh(setSheetUV(cGeo, domeUV(cx, cy, 0.88)), this.paint);
    centerMesh.position.z = 0.006; centerMesh.castShadow = true;
    head.add(centerMesh);
    g.add(head);

    g.scale.setScalar(0.001);                      // crece al aparecer
    this.root.add(g);
    this.fl = { g, head, petals, centerMesh, cup: 1.4, cupTarget: 1.4, sway: 0 };
  }

  flowerTop() {
    return this.root.worldToLocal(this.fl.centerMesh.getWorldPosition(new THREE.Vector3())).add(new THREE.Vector3(0, -0.02, 0.05));
  }

  /* --------------------------- HOJA + ORUGA --------------------------- */
  buildLeafAndCaterpillar() {
    const L = S.LEAF, C = S.CATERPILLAR;
    const ox = (L.base[0] + L.tip[0]) / 2, oy = (L.base[1] + L.tip[1]) / 2;
    const { geometry } = almondMesh(L.base, L.tip, L.w, 0.75, { frame: 'sheet', ox, oy, curl: 0.25, arch: 0.04, N: 24, M: 8 });
    const leaf = new THREE.Mesh(geometry, this.paint);
    leaf.receiveShadow = true; leaf.castShadow = true;
    leaf.position.set(ax(ox), ay(oy), 0.003);
    this.root.add(leaf);

    const g = new THREE.Group();
    g.position.copy(leaf.position);
    const segs = C.segs.map((s, i) => {
      const sg = new THREE.Group();
      const geo = setSheetUV(new THREE.SphereGeometry(s.r, 18, 12), domeUV(s.cx, s.cy, 0.78));
      const m = new THREE.Mesh(geo, this.paint); m.castShadow = true;
      sg.add(m);
      sg.position.set(s.cx - ox, oy - s.cy, s.r * 0.8);
      sg.userData.base = sg.position.clone();
      g.add(sg);
      return sg;
    });
    // ojitos y antenas en la cabeza (último segmento)
    const head = segs.at(-1), hr = C.segs.at(-1).r, [dx, dy] = C.dir;
    const fwd = new THREE.Vector3(dx, -dy, 0), side = new THREE.Vector3(dy, dx, 0);
    for (const sgn of [-1, 1]) {
      const eye = new THREE.Mesh(new THREE.SphereGeometry(0.006, 10, 8), this.dark);
      eye.position.copy(fwd).multiplyScalar(hr * 0.8).addScaledVector(side, sgn * 0.011).setZ(hr * 0.45);
      const ant = new THREE.Mesh(new THREE.CylinderGeometry(0.0025, 0.0025, 0.03, 6), this.dark);
      ant.position.copy(fwd).multiplyScalar(hr * 0.5).addScaledVector(side, sgn * 0.012).setZ(hr + 0.01);
      ant.rotation.x = Math.PI / 2 - 0.4; ant.rotation.z = sgn * 0.3;
      head.add(eye, ant);
    }
    g.scale.set(1, 1, 0.05);                       // "inflado" al aparecer
    this.root.add(g);
    this.cat = { g, segs, leaf, fwd, wiggle: 0, crawl: 1, ox, oy };
  }

  /* ----------------------- utilería del ciclo de vida ----------------------- */
  buildLifecycleProps() {
    const LC = S.LIFECYCLE;
    // Huevo: UV desde el icono "Huevo" (vista frontal)
    const e = LC.egg;
    const eggGeo = new THREE.SphereGeometry(0.016, 16, 12).scale(1, 1, 1.35);
    setSheetUV(eggGeo, (v) => [e.cx + v.x * (e.rx / 0.016), e.cy - v.z * (e.ry / (0.016 * 1.35))]);
    this.egg = new THREE.Mesh(eggGeo, this.paint);
    this.egg.castShadow = true;
    this.egg.visible = false;
    this.root.add(this.egg);

    // Crisálida: torno con el perfil del icono "Crisálida"
    const ch = LC.chrysalis, k = 1.7, prof = [];
    for (let i = 0; i <= 24; i++) {
      const t = i / 24;
      prof.push(new THREE.Vector2(Math.max(0.0008, S.chrysalisRadius(t) * ch.w * k), (0.5 - t) * ch.h * k));
    }
    const chGeo = setSheetUV(new THREE.LatheGeometry(prof, 18), (v) => [ch.cx + v.x / k, ch.cy - v.y / k]);
    chGeo.rotateX(Math.PI / 2);                    // vertical sobre la hoja
    this.chrysMat = this.paint.clone();            // clon para poder hacerla brillar
    this.colorMaterials.push(this.chrysMat);
    this.chrysalis = new THREE.Mesh(chGeo, this.chrysMat);
    this.chrysalis.castShadow = true;
    this.chrysalis.visible = false;
    this.root.add(this.chrysalis);
    this.chrysHalf = (ch.h * k) / 2;
  }

  /* ------------- Sombras "mancha" (mucho más baratas que shadow maps) ------------- */
  buildShadows() {
    const c = document.createElement('canvas');
    c.width = c.height = 64;
    const g = c.getContext('2d'), grd = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    grd.addColorStop(0, 'rgba(20,10,40,.55)'); grd.addColorStop(1, 'rgba(20,10,40,0)');
    g.fillStyle = grd; g.fillRect(0, 0, 64, 64);
    const tex = new THREE.CanvasTexture(c);
    const blob = (w, h, x, y, opacity = 1) => {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, opacity }));
      m.scale.set(w, h, 1); m.position.set(x, y, 0.0015); m.renderOrder = -1;
      this.root.add(m);
      return m;
    };
    this.bfShadow = blob(0.55, 0.32, 0, 0, 0);
    const [fx, fy] = S.FLOWER.center;
    this.flShadow = blob(0.26, 0.2, ax(fx), ay(fy) - 0.03, 0);
  }

  /* ============================ BUCLE POR FRAME ============================ */
  update(dt, time) {
    this.dt = dt; this.time = time;
    if (this.task && this.task.next().done) this.task = this.idle();
    this.fx = this.fx.filter((g) => !g.next().done);

    // --- Aleteo ---
    const bf = this.bf, f = bf.flap, k = Math.min(1, dt * 3);
    let th, thH;
    if (f.mode === 'auto') {
      f.speed += (f.t.speed - f.speed) * k; f.amp += (f.t.amp - f.amp) * k; f.base += (f.t.base - f.base) * k;
      f.phase += dt * f.speed;
      th = f.base + f.amp * Math.sin(f.phase);
      thH = f.base + f.amp * 0.9 * Math.sin(f.phase - 0.5);
    } else { th = thH = f.manual; }
    bf.fR.rotation.y = -th; bf.hR.rotation.y = -thH;
    bf.fL.rotation.y = th; bf.hL.rotation.y = thH;

    // --- Orientación según el movimiento ---
    const p = bf.g.position, v = p.clone().sub(bf.last);
    bf.last.copy(p);
    const sp = dt > 0 ? Math.hypot(v.x, v.y) / dt : 0;
    if (bf.faceMotion && sp > 0.03) bf.yaw.rotation.z = lerpAngle(bf.yaw.rotation.z, Math.atan2(v.y, v.x) - Math.PI / 2, Math.min(1, dt * 5));
    const climb = dt > 0 ? clamp((v.z / dt) * 1.2, -0.5, 0.5) : 0;
    bf.tilt.rotation.x = bf.extraPitch + climb;
    bf.tilt.position.z = Math.sin(time * 2.4) * 0.012 * bf.bob;
    // sombra: sigue a la mariposa, más pequeña y tenue cuanto más alto vuela
    const hgt = Math.max(0, p.z), vis = bf.g.visible ? bf.g.scale.x : 0;
    this.bfShadow.position.set(p.x + hgt * 0.25, p.y - hgt * 0.35, 0.0015);
    this.bfShadow.scale.set(0.5 / (1 + hgt * 1.5), 0.3 / (1 + hgt * 1.5), 1);
    this.bfShadow.material.opacity = (this.emerged ? 0.9 : 0) * vis / (1 + hgt * 3);
    this.flShadow.material.opacity = 0.7 * Math.min(1, this.fl.g.scale.x);

    // --- Flor: balanceo + pétalos que "respiran" ---
    const fl = this.fl;
    fl.cup += (fl.cupTarget - fl.cup) * Math.min(1, dt * 2.5);
    fl.petals.forEach((c, i) => { c.rotation.y = -(fl.cup + Math.sin(time * 1.5 + i) * 0.04); });
    fl.sway *= Math.max(0, 1 - dt * 1.5);
    fl.head.rotation.z = Math.sin(time * 0.8) * 0.05;
    fl.g.rotation.x = Math.sin(time * 6) * 0.12 * fl.sway;
    fl.g.rotation.y = Math.cos(time * 5) * 0.12 * fl.sway;

    // --- Oruga: onda de arrastre ---
    const cat = this.cat;
    cat.wiggle *= Math.max(0, 1 - dt * 1.2);
    cat.segs.forEach((s, i) => {
      const b = s.userData.base, ph = time * 5 - i * 0.9;
      s.position.z = b.z + Math.max(0, Math.sin(ph)) * 0.012 * cat.crawl;
      s.position.x = b.x + cat.fwd.x * Math.sin(ph) * 0.004 * cat.crawl + Math.sin(time * 14 - i) * 0.008 * cat.wiggle;
      s.position.y = b.y + cat.fwd.y * Math.sin(ph) * 0.004 * cat.crawl + Math.cos(time * 14 - i) * 0.008 * cat.wiggle;
    });
    cat.g.position.x = ax(cat.ox) + cat.fwd.x * Math.sin(time * 0.6) * 0.02 * cat.crawl;
    cat.g.position.y = ay(cat.oy) + cat.fwd.y * Math.sin(time * 0.6) * 0.02 * cat.crawl;

    // --- Vida ambiental: la oruga mordisquea su hoja y la flor suelta polen ---
    if (this.emerged) {
      this.timers.munch -= dt; this.timers.pollen -= dt;
      if (this.timers.munch <= 0 && cat.g.scale.x > 0.9) {
        this.timers.munch = 6 + Math.random() * 5;
        cat.wiggle = Math.max(cat.wiggle, 0.35);
        const head = this.root.worldToLocal(cat.segs.at(-1).getWorldPosition(new THREE.Vector3()));
        this.ctx.particles.emit(head, { count: 8, colors: [0x4ade80, 0x86efac], speed: 0.08, up: 0.06, gravity: -0.25, life: 0.8 });
      }
      if (this.timers.pollen <= 0 && fl.g.scale.x > 0.9) {
        this.timers.pollen = 1.5 + Math.random() * 1.5;
        this.ctx.particles.emit(this.flowerTop(), { count: 3, colors: [0xfde047, 0xfef9c3], speed: 0.04, up: 0.03, gravity: 0.02, life: 2.2 });
      }
    }
    if (this.game) this.updateDrops(dt, time);
  }

  /* ============================ CORRUTINAS ============================ */
  *wait(sec) { let t = 0; while (t < sec) { t += this.dt; yield; } }
  *tween(dur, fn, e = ease) { let t = 0; while (t < dur) { t += this.dt; fn(e(Math.min(1, t / dur))); yield; } fn(1); }
  *flyTo(target, speed = 0.25, arc = 0.06) {
    const p = this.bf.g.position, start = p.clone();
    const dur = Math.max(0.4, start.distanceTo(target) / speed);
    yield* this.tween(dur, (e) => { p.lerpVectors(start, target, e); p.z += Math.sin(Math.PI * e) * arc; });
  }
  /** Empieza a narrar YA y devuelve una corrutina que espera a que termine (para usar con yield*). */
  say(text, minSec = 0) {
    const h = this.ctx.say(text), self = this;
    const maxSec = 2 + text.length * 0.09;     // por si el TTS no avisa al terminar
    return (function* () {
      let t = 0;
      while ((!h.done || t < minSec) && t < maxSec) { t += self.dt; yield; }
    })();
  }
  run(gen) { this.task = gen; }
  spawn(gen) { this.fx.push(gen); }

  /* --- comportamientos --- */
  *idle() {
    const bf = this.bf;
    this.setFlap(13, 0.6, 0.45); bf.bob = 1; bf.faceMotion = true;
    for (let n = 1; ; n++) {
      const a = Math.random() * TAU, r = 0.04 + Math.random() * 0.08;
      const target = bf.home.clone().add(new THREE.Vector3(Math.cos(a) * r, Math.sin(a) * r * 0.6, (Math.random() - 0.5) * 0.08));
      yield* this.flyTo(target, 0.1, 0.02);
      yield* this.wait(0.4 + Math.random() * 1.2);
      // De vez en cuando, por su cuenta, va a beber néctar o da una vuelta
      if (n % 5 === 0) {
        if (Math.random() < 0.6) yield* this.visitFlower(true);
        else yield* this.flyTo(new THREE.Vector3((Math.random() - 0.5) * 0.6, (Math.random() - 0.5) * 0.8, 0.3), 0.18, 0.08);
      }
    }
  }

  /** Vuela hasta un punto del papel y se posa un momento. */
  *landAt(point) {
    const bf = this.bf;
    const target = new THREE.Vector3(clamp(point.x, -0.45, 0.45), clamp(point.y, -A / 2 + 0.05, A / 2 - 0.05), 0.012);
    this.setFlap(16, 0.6, 0.45);
    yield* this.flyTo(target.clone().setZ(0.08), 0.35, 0.06);
    bf.bob = 0;
    this.setFlap(3, 0.3, 0.95);
    yield* this.tween(0.5, (e) => { bf.g.position.z = 0.08 - e * (0.08 - target.z); });
    this.ctx.particles.emit(target.clone().setZ(0.02), { count: 10, colors: [0xffffff, 0xfde68a], speed: 0.1, up: 0.05 });
    yield* this.wait(2.5);
    this.setFlap(14, 0.6, 0.45);
  }

  /* ---------------------------- JUEGO DEL NÉCTAR ---------------------------- */
  makeDrop(gold) {
    const g = new THREE.Group();
    const r = gold ? 0.026 : 0.02;
    const mat = new THREE.MeshStandardMaterial({
      color: gold ? 0xfff3a3 : 0xfbbf24, emissive: gold ? 0xffd000 : 0xf59e0b,
      emissiveIntensity: gold ? 1.2 : 0.7, roughness: 0.15, metalness: 0.2,
    });
    const m = new THREE.Mesh(new THREE.SphereGeometry(r, 18, 14).scale(1, 1, 1.25), mat);
    m.castShadow = true;
    // esfera invisible más grande: más fácil de tocar con el dedo
    const hit = new THREE.Mesh(new THREE.SphereGeometry(0.055, 8, 6), new THREE.MeshBasicMaterial({ visible: false }));
    g.add(m, hit);
    g.position.set((Math.random() - 0.5) * 0.8, (Math.random() - 0.5) * A * 0.8, 0.08 + Math.random() * 0.25);
    g.scale.setScalar(0.001);
    const drop = { g, gold, life: gold ? 3 : 4.5, age: 0, base: g.position.clone() };
    const pick = { object: g, onTap: () => this.collectDrop(drop, pick) };
    drop.pick = pick;
    this.root.add(g);
    this.pickables.unshift(pick);
    this.game.drops.push(drop);
  }

  removeDrop(drop) {
    this.root.remove(drop.g);
    drop.g.traverse((o) => { if (o.isMesh) { o.geometry.dispose(); o.material.dispose(); } });
    this.pickables = this.pickables.filter((p) => p !== drop.pick);
    this.game.drops = this.game.drops.filter((d) => d !== drop);
  }

  collectDrop(drop) {
    const G = this.game;
    if (!G || G.over) return;
    const pts = drop.gold ? 3 : 1;
    G.score += pts;
    G.combo = performance.now() - G.lastHit < 1500 ? G.combo + 1 : 1;
    G.lastHit = performance.now();
    G.target = drop.g.position.clone();
    this.ctx.particles.emit(drop.g.position.clone(), {
      count: drop.gold ? 40 : 18, colors: drop.gold ? [0xfff3a3, 0xffffff, 0xffd000] : [0xfbbf24, 0xfde68a],
      speed: 0.3, up: 0.1,
    });
    drop.gold ? this.ctx.sfx.sparkle() : this.ctx.sfx.pop();
    if (G.combo >= 3 && G.combo % 3 === 0) this.ctx.toast(`¡Combo x${G.combo}! 🔥`, 900);
    this.ctx.hud.show(G.score, G.t);
    this.removeDrop(drop);
  }

  updateDrops(dt, time) {
    for (const d of [...this.game.drops]) {
      d.age += dt;
      const appear = Math.min(1, d.age / 0.3), fade = Math.min(1, (d.life - d.age) / 0.5);
      d.g.scale.setScalar(Math.max(0.001, Math.min(appear, fade) * (1 + Math.sin(time * 8 + d.base.x * 10) * 0.08)));
      d.g.position.z = d.base.z + Math.sin(time * 2 + d.base.y * 7) * 0.015;
      d.g.rotation.z += dt * 2;
      if (d.gold && Math.random() < dt * 8) this.ctx.particles.emit(d.g.position.clone(), { count: 1, colors: [0xfff3a3], speed: 0.03, up: 0.02, life: 0.6 });
      if (d.age >= d.life) this.removeDrop(d);
    }
  }

  *nectarGame() {
    const ctx = this.ctx, bf = this.bf;
    this.busy = true;
    this.game = { score: 0, t: 30, drops: [], combo: 0, lastHit: 0, target: null, over: false };
    ctx.say('¡Toca las gotas de néctar! Las doradas valen tres.');
    for (const n of ['3', '2', '1', '¡Ya! 🍯']) {
      ctx.toast(n, 800);
      n.length > 1 ? ctx.sfx.success() : ctx.sfx.pop();
      yield* this.wait(0.9);
    }
    ctx.hud.show(0, 30);
    this.setFlap(16, 0.65, 0.4); bf.bob = 0; bf.faceMotion = true;
    let spawn = 0;
    const G = this.game;
    while (G.t > 0) {
      G.t -= this.dt;
      ctx.hud.time(G.t);
      spawn -= this.dt;
      if (spawn <= 0 && G.drops.length < 5) {
        this.makeDrop(Math.random() < 0.15);
        spawn = Math.max(0.45, 1.1 - (30 - G.t) * 0.02) + Math.random() * 0.4;   // se acelera
      }
      // la mariposa vuela hacia la última gota atrapada
      const p = bf.g.position;
      if (G.target) {
        p.lerp(G.target, Math.min(1, this.dt * 4));
        if (p.distanceTo(G.target) < 0.01) G.target = null;
      } else {
        p.lerp(bf.home, Math.min(1, this.dt * 0.8));
      }
      yield;
    }
    G.over = true;
    for (const d of [...G.drops]) this.removeDrop(d);
    ctx.hud.hide();
    const score = G.score, best = ctx.best('nectar', score);
    this.game = null;
    this.busy = false;
    ctx.sfx.success();
    if (score >= 8) this.celebrate();
    const record = score > 0 && score >= best ? ' ¡Es tu nuevo récord!' : ` Tu récord es ${best}.`;
    yield* this.say(`¡Tiempo! La mariposa bebió ${score} gotas de néctar.${record}`);
  }

  *emerge() {
    const bf = this.bf, ctx = this.ctx;
    this.emerged = true; this.busy = true;
    bf.g.position.copy(bf.drawn); bf.last.copy(bf.drawn);
    bf.yaw.rotation.z = 0; bf.extraPitch = 0; bf.bob = 0; bf.faceMotion = false;
    bf.g.scale.setScalar(1);
    bf.flap.mode = 'manual'; bf.flap.manual = 0;
    ctx.sfx.sparkle();
    ctx.particles.emit(bf.drawn.clone().setZ(0.02), { count: 60, colors: [0xfff3b0, 0xffffff, 0xf9a8d4], speed: 0.4, up: 0.15 });
    this.spawn(this.growFlower());
    this.spawn(this.inflateCaterpillar());
    // La mariposa "se despega" del papel: las alas se levantan desde el dibujo
    yield* this.tween(1.1, (e) => { bf.flap.manual = e * 1.1; bf.g.position.z = bf.drawn.z + e * 0.05; });
    bf.flap.phase = Math.asin(clamp((1.1 - 0.45) / 0.6, -1, 1));
    this.setFlap(14, 0.6, 0.45);
    ctx.sfx.flutter();
    yield* this.flyTo(bf.home, 0.2, 0);
    bf.bob = 1; bf.faceMotion = true;
    this.busy = false;
    yield* this.say('¡Hola! Soy tu mariposa. ¡Gracias por darme tantos colores!', 0.5);
  }

  *growFlower() {
    const fl = this.fl;
    yield* this.wait(0.3);
    this.ctx.sfx.pop();
    yield* this.tween(1.2, (e) => fl.g.scale.setScalar(Math.max(0.001, e)), easeOutBack);
    fl.cupTarget = 0.35;                           // florece
  }

  *inflateCaterpillar() {
    yield* this.wait(0.6);
    this.ctx.sfx.boing();
    yield* this.tween(0.8, (e) => this.cat.g.scale.set(1, 1, Math.max(0.05, e)), easeOutBack);
  }

  *flyAround() {
    const bf = this.bf, c = new THREE.Vector3(0, -0.05, 0.32), r = 0.42;
    this.setFlap(16, 0.65, 0.4);
    const a0 = Math.atan2(bf.g.position.y - c.y, bf.g.position.x - c.x);
    yield* this.flyTo(new THREE.Vector3(c.x + Math.cos(a0) * r, c.y + Math.sin(a0) * r, c.z), 0.3);
    this.ctx.sfx.whoosh();
    yield* this.tween(7, (e) => {
      const a = a0 + e * TAU;
      bf.g.position.set(c.x + Math.cos(a) * r, c.y + Math.sin(a) * r * 0.9, c.z + Math.sin(e * TAU * 2) * 0.05);
    }, (t) => t);
    yield* this.flyTo(bf.home, 0.25);
  }

  *visitFlower(quiet = false) {
    const bf = this.bf;
    yield* this.flyTo(this.flowerTop(), 0.25, 0.1);
    this.setFlap(4, 0.35, 0.9); bf.bob = 0;
    if (!quiet) this.ctx.sfx.sparkle();
    for (let i = 0; i < (quiet ? 3 : 4); i++) {
      this.ctx.particles.emit(this.flowerTop(), { count: 12, colors: [0xfde047, 0xfacc15], speed: 0.12, up: 0.08, life: 1 });
      yield* this.wait(0.8);
    }
    this.setFlap(14, 0.6, 0.45); bf.bob = 1;
    yield* this.flyTo(bf.home, 0.2, 0.08);
  }

  *pirouette() {
    const bf = this.bf, z0 = bf.g.position.z;
    this.ctx.sfx.boing();
    this.setFlap(20, 0.7, 0.4);
    yield* this.tween(1.3, (e) => { bf.extraPitch = e * TAU; bf.g.position.z = z0 + Math.sin(e * Math.PI) * 0.15; });
    bf.extraPitch = 0;
    this.ctx.particles.emit(bf.g.position.clone(), { count: 30, colors: [0xa5b4fc, 0xf0abfc, 0xffffff] });
    this.ctx.sfx.sparkle();
  }

  *lifeCycle() {
    const bf = this.bf, cat = this.cat, ctx = this.ctx;
    this.busy = true;
    const tail = cat.segs[0], eggPos = this.root.worldToLocal(tail.getWorldPosition(new THREE.Vector3()));
    eggPos.z = 0.003 + 0.0216;

    yield* this.say('Este es el ciclo de vida de la mariposa. Tiene cuatro etapas: huevo, oruga, crisálida y mariposa.');
    // La oruga "se esconde" para empezar desde el huevo
    yield* this.tween(0.6, (e) => cat.g.scale.setScalar(Math.max(0.001, 1 - e)));
    // 1. Huevo
    yield* this.flyTo(eggPos.clone().add(new THREE.Vector3(0, 0, 0.08)), 0.25);
    this.setFlap(5, 0.3, 0.9);
    const s1 = this.say('Primero, la mariposa pone un huevo muy pequeño sobre una hoja.');
    yield* this.wait(1);
    this.egg.position.copy(eggPos); this.egg.visible = true; this.egg.scale.setScalar(0.001);
    ctx.sfx.pop();
    yield* this.tween(0.5, (e) => this.egg.scale.setScalar(Math.max(0.001, e)), easeOutBack);
    yield* s1;
    this.setFlap(14, 0.6, 0.45);
    yield* this.flyTo(this.flowerTop().add(new THREE.Vector3(0, 0, 0.08)), 0.25);
    this.setFlap(4, 0.35, 0.9);
    // 2. Oruga
    const s2 = this.say('Del huevo nace una pequeña oruga.');
    yield* this.wait(0.8);
    ctx.particles.emit(eggPos, { count: 25, colors: [0xffffff, 0xfef9c3], speed: 0.15, up: 0.1 });
    ctx.sfx.pop();
    yield* this.tween(0.3, (e) => this.egg.scale.setScalar(Math.max(0.001, 1 - e)));
    this.egg.visible = false;
    yield* this.tween(0.6, (e) => cat.g.scale.setScalar(Math.max(0.001, e * 0.4)), easeOutBack);
    yield* s2;
    const s3 = this.say('La oruga come hojas sin parar, y crece, y crece.');
    for (let i = 0; i < 3; i++) {
      ctx.sfx.munch();
      const from = 0.4 + i * 0.2;
      yield* this.tween(1.1, (e) => cat.g.scale.setScalar(from + e * 0.2), easeOutBack);
    }
    yield* s3;
    // 3. Crisálida
    bf.g.visible = false;
    const head = this.root.worldToLocal(cat.segs[3].getWorldPosition(new THREE.Vector3()));
    this.chrysalis.position.set(head.x, head.y, 0.003 + this.chrysHalf);
    this.chrysalis.visible = true; this.chrysalis.scale.setScalar(0.001);
    const s4 = this.say('Cuando es grande, forma una crisálida: un estuche donde se transforma.');
    yield* this.tween(1.2, (e) => {
      cat.g.scale.setScalar(Math.max(0.001, 1 - e));
      this.chrysalis.scale.setScalar(Math.max(0.001, e));
    });
    yield* s4;
    const s5 = this.say('Dentro de la crisálida ocurre un gran cambio llamado metamorfosis.');
    yield* this.tween(3.5, (e) => {
      this.chrysalis.rotation.z = Math.sin(e * 40) * 0.12 * e;
      this.chrysMat.emissive.setRGB(e * 0.5, e * 0.45, e * 0.2);
    }, (t) => t);
    yield* s5;
    // 4. Mariposa
    ctx.sfx.sparkle();
    ctx.particles.emit(this.chrysalis.position.clone(), { count: 80, colors: [0xfff3b0, 0xf9a8d4, 0xa5f3fc, 0xffffff], speed: 0.45, up: 0.2 });
    this.chrysalis.visible = false; this.chrysalis.rotation.z = 0; this.chrysMat.emissive.setRGB(0, 0, 0);
    bf.g.position.copy(this.chrysalis.position); bf.last.copy(bf.g.position);
    bf.g.visible = true; bf.g.scale.setScalar(0.001);
    this.setFlap(16, 0.6, 0.45);
    this.spawn(this.tween(1, (e) => bf.g.scale.setScalar(Math.max(0.001, e)), easeOutBack));
    const s6 = this.say('¡Y finalmente nace una mariposa adulta!');
    yield* this.flyTo(bf.home, 0.15, 0.1);
    yield* s6;
    this.spawn(this.tween(0.8, (e) => cat.g.scale.setScalar(Math.max(0.001, e)), easeOutBack));
    this.busy = false;
    yield* this.say('¿Lo recuerdas todo? ¡Pon a prueba lo que aprendiste en el Reto!');
  }

  /* ============================ API para el motor ============================ */
  onTargetFound() {
    if (!this.emerged) this._fallback = setTimeout(() => { if (!this.emerged) this.run(this.emerge()); }, 3500);
  }
  onTargetLost() {}
  onColorsApplied(first) {
    if (first && !this.emerged) { clearTimeout(this._fallback); this.run(this.emerge()); }
    else if (this.emerged) {
      this.ctx.particles.emit(this.bf.g.position.clone(), { count: 25, colors: [0xffffff, 0xfde68a] });
    }
  }
  runAction(id) {
    if (!this.emerged) { this.ctx.toast('Espera a que la mariposa salga de la lámina ✨'); return; }
    if (this.busy && id !== 'renacer') { this.ctx.toast('Un momento… 🦋'); return; }
    const then = (g) => { const self = this; return (function* () { yield* g; yield* self.idle(); })(); };
    if (id === 'volar') this.run(then(this.flyAround()));
    else if (id === 'flor') this.run(then(this.visitFlower()));
    else if (id === 'pirueta') this.run(then(this.pirouette()));
    else if (id === 'ciclo') this.run(then(this.lifeCycle()));
    else if (id === 'juego') this.run(then(this.nectarGame()));
    else if (id === 'renacer') {
      this.ctx.stopSpeech();
      if (this.game) { for (const d of [...this.game.drops]) this.removeDrop(d); this.game = null; this.ctx.hud.hide(); }
      this.egg.visible = false; this.chrysalis.visible = false; this.bf.g.visible = true;
      this.cat.g.scale.set(1, 1, 0.05); this.fl.g.scale.setScalar(0.001); this.fl.cup = this.fl.cupTarget = 1.4;
      this.busy = false;
      this.run(this.emerge());
    }
  }
  tapButterfly() { if (this.emerged && !this.busy) this.runAction('pirueta'); }
  tapPaper(point) {
    if (!this.emerged || this.busy) return;
    const self = this;
    this.run((function* () { yield* self.landAt(point); yield* self.idle(); })());
  }
  tapFlower() {
    this.fl.sway = 1;
    this.ctx.sfx.boing();
    this.ctx.particles.emit(this.flowerTop(), { count: 35, colors: [0xfde047, 0xfef08a, 0xffffff], speed: 0.25, up: 0.1, gravity: -0.1, life: 1.6 });
  }
  tapCaterpillar() { this.cat.wiggle = 1; this.ctx.sfx.giggle(); }
  celebrate() {
    this.ctx.particles.emit(this.bf.g.position.clone(), { count: 70, colors: [0xf87171, 0xfbbf24, 0x34d399, 0x60a5fa, 0xc084fc], speed: 0.5, up: 0.25 });
    if (this.emerged && !this.busy) this.runAction('pirueta');
  }
}

/* ============================== DEFINICIÓN ============================== */
export default {
  id: 'mariposa',
  title: 'La Mariposa',
  subtitle: 'Colorea la mariposa, la flor y la oruga. Luego escanea tu lámina y ¡míralas cobrar vida!',
  target: {
    src: 'assets/targets/mariposa.mind',
    image: 'assets/targets/mariposa-preview.webp',   // textura inicial (WebP liviano)
    print: 'assets/targets/mariposa-impresion.png',
    aspect: A,
  },
  paperWhitePoints: S.PAPER_WHITE_POINTS,
  drawSheet: S.drawSheet,
  intro: 'Las mariposas son insectos. Tienen seis patas, dos antenas y cuatro alas cubiertas de escamas diminutas de colores. Se alimentan del néctar de las flores y, al volar de flor en flor, ayudan a las plantas a polinizarse.',
  info: {
    title: 'Datos curiosos',
    cards: [
      { id: 'alas', icon: '🦋', title: 'Alas de escamas', text: 'Las alas de la mariposa están cubiertas por miles de escamas diminutas. ¡Por eso al tocarlas queda un polvillo en los dedos!' },
      { id: 'antenas', icon: '📡', title: 'Antenas', text: 'Con sus antenas las mariposas huelen y mantienen el equilibrio al volar.' },
      { id: 'nectar', icon: '🌸', title: 'Néctar y polinización', text: 'Beben el néctar de las flores con una trompa enrollada llamada probóscide. Al hacerlo transportan polen y ayudan a las plantas a tener semillas.' },
      { id: 'oruga', icon: '🐛', title: 'La oruga', text: 'La oruga es la etapa de crecimiento: come hojas sin parar y cambia de piel varias veces antes de formar la crisálida.' },
      { id: 'ciclo', icon: '🔄', title: 'Metamorfosis', text: 'Huevo → oruga → crisálida → mariposa. Este cambio completo de forma se llama metamorfosis.' },
    ],
  },
  quiz: [
    { q: '¿Qué nace del huevo de la mariposa?', options: ['Una mariposa pequeña', 'Una oruga', 'Una crisálida'], answer: 1, explain: 'Del huevo nace una oruga, que come mucho para crecer.' },
    { q: '¿Cómo se llama el estuche donde la oruga se transforma?', options: ['Crisálida', 'Nido', 'Semilla'], answer: 0, explain: 'En la crisálida ocurre la metamorfosis.' },
    { q: '¿Para qué visitan las mariposas las flores?', options: ['Para dormir', 'Para esconderse', 'Para beber néctar'], answer: 2, explain: 'Beben néctar y, de paso, ayudan a polinizar.' },
    { q: '¿Cuántas alas tiene una mariposa?', options: ['Dos', 'Cuatro', 'Seis'], answer: 1, explain: 'Tiene cuatro alas: dos delanteras y dos traseras.' },
  ],
  create(ctx) { return new MariposaScene(ctx); },
};
