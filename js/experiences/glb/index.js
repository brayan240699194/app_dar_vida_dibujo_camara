/* =============================================================================
   EXPERIENCIA GENÉRICA PARA MODELOS .GLB HECHOS EN BLENDER
   -----------------------------------------------------------------------------
   Úsala con ?exp=glb cuando tengas tu propio modelo con UV = lámina
   (ver docs/GUIA-ASSETS.md). Copia esta carpeta por cada lámina nueva.
   ============================================================================= */
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';

const ASPECT = 1.414;
const CONFIG = {
  model: 'assets/models/modelo.glb',
  fitSize: 0.75,                 // tamaño máx. relativo al ancho de la lámina
  offset: [0, 0, 0],             // en espacio lámina (x der., y arriba, z fuera del papel)
  rotationY: 0,                  // grados
  colorableMaterials: [],        // nombres de materiales de Blender; vacío = todos
  mainAnimation: 'Idle',
  animations: [
    { clip: 'Idle', label: 'Respirar', icon: '🫁', loop: true },
    { clip: 'Caminar', label: 'Caminar', icon: '🚶', loop: true },
    { clip: 'Rugir', label: 'Rugir', icon: '🦖', loop: false },
  ],
  hotspots: [ { label: 'Cabeza', node: 'Head', card: 'dato1' } ],
};

class GlbScene {
  constructor(ctx, gltf) {
    this.ctx = ctx;
    this.root = new THREE.Group();
    const model = gltf.scene;

    // Y-arriba (glTF) → Z-arriba (papel). Frente del modelo (+Z glTF) → hacia el alumno.
    const box = new THREE.Box3().setFromObject(model);
    const size = box.getSize(new THREE.Vector3()), center = box.getCenter(new THREE.Vector3());
    model.position.set(-center.x, -box.min.y, -center.z);
    const inner = new THREE.Group();
    inner.add(model);
    inner.scale.setScalar(CONFIG.fitSize / Math.max(size.x, size.y, size.z, 1e-6));
    inner.rotation.y = THREE.MathUtils.degToRad(CONFIG.rotationY);
    const up = new THREE.Group();
    up.rotation.x = Math.PI / 2;
    up.position.fromArray(CONFIG.offset);
    up.add(inner);
    this.root.add(up);

    // Materiales coloreables: clones con map = lámina; se asignan al capturar colores
    this.colorMaterials = [];
    this.swaps = [];
    const names = CONFIG.colorableMaterials;
    model.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = true;
      const orig = o.material;
      const colored = (Array.isArray(orig) ? orig : [orig]).map((m) => {
        if (names.length && !names.includes(m.name)) return m;
        const c = m.clone();
        c.map = ctx.sheetTexture; c.color?.set(0xffffff);
        if ('vertexColors' in c) c.vertexColors = false;
        this.colorMaterials.push(c);
        return c;
      });
      this.swaps.push({ mesh: o, orig, colored: Array.isArray(orig) ? colored : colored[0] });
    });

    // Animaciones
    this.mixer = new THREE.AnimationMixer(model);
    this.clips = new Map(gltf.animations.map((c) => [c.name, this.mixer.clipAction(c)]));
    let acts = CONFIG.animations.filter((a) => this.clips.has(a.clip));
    if (!acts.length) acts = gltf.animations.map((c) => ({ clip: c.name, label: c.name, icon: '▶️', loop: true }));
    this.animDefs = acts;
    this.actions = acts.map((a) => ({ id: a.clip, label: a.label, icon: a.icon }));
    this.mixer.addEventListener('finished', () => this.play(this.mainClip(), true));

    this.pickables = [{ object: model, onTap: () => this.nextAnimation() }];
    this.hotspots = CONFIG.hotspots
      .map((h) => ({ label: h.label, card: h.card, object: model.getObjectByName(h.node) }))
      .filter((h) => h.object);
  }

  mainClip() { return this.clips.has(CONFIG.mainAnimation) ? CONFIG.mainAnimation : this.clips.keys().next().value; }
  play(name, loop = true) {
    const next = this.clips.get(name);
    if (!next) return;
    next.reset();
    next.setLoop(loop ? THREE.LoopRepeat : THREE.LoopOnce, Infinity);
    next.clampWhenFinished = !loop;
    if (this.current && this.current !== next) next.crossFadeFrom(this.current, 0.35, false);
    next.play();
    this.current = next;
  }
  nextAnimation() {
    if (!this.animDefs.length) return;
    this._i = ((this._i ?? 0) + 1) % this.animDefs.length;
    const a = this.animDefs[this._i];
    this.play(a.clip, a.loop !== false);
    this.ctx.sfx.pop();
  }

  update(dt) { this.mixer.update(dt); }
  onTargetFound() { if (!this.current && this.clips.size) this.play(this.mainClip(), true); }
  onColorsApplied() { for (const s of this.swaps) s.mesh.material = s.colored; }
  runAction(id) { const a = this.animDefs.find((d) => d.clip === id); if (a) this.play(a.clip, a.loop !== false); }
  celebrate() { this.ctx.particles.emit(new THREE.Vector3(0, 0, 0.3), { count: 60, colors: [0xf87171, 0xfbbf24, 0x34d399, 0x60a5fa] }); }
}

export default {
  id: 'glb',
  title: 'Mi modelo 3D',
  subtitle: 'Colorea tu lámina, apúntala con la cámara y mira cómo cobra vida.',
  target: {
    src: 'assets/targets/lamina-02.mind',
    image: 'assets/targets/lamina-02.png',
    print: 'assets/targets/lamina-02.png',
    aspect: ASPECT,
  },
  // (s,t): s 0→1 izq→der, t 0→1 abajo→arriba. Deben caer en papel que nunca se pinta.
  paperWhitePoints: [[0.04, 0.5], [0.96, 0.5], [0.5, 0.03], [0.5, 0.97]],
  intro: 'Escribe aquí la explicación que se leerá en voz alta.',
  info: { title: 'Datos curiosos', cards: [{ id: 'dato1', icon: '💡', title: 'Dato curioso', text: 'Edita estos textos en js/experiences/glb/index.js.' }] },
  quiz: [],
  async create(ctx) {
    const loader = new GLTFLoader();
    const draco = new DRACOLoader();
    draco.setDecoderPath('https://www.gstatic.com/draco/versioned/decoders/1.5.6/');
    loader.setDRACOLoader(draco);
    return new GlbScene(ctx, await loader.loadAsync(CONFIG.model));
  },
};
