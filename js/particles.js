/* =============================================================================
   PARTÍCULAS (destellos, polen, confeti) — un único THREE.Points reciclable.
   Nota: MindAR escala el ancla (1 unidad de lámina ≈ ancho del marcador en px),
   y el tamaño de los puntos NO hereda esa escala; por eso se corrige con setScale().
   ============================================================================= */
import * as THREE from 'three';

function spriteTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d');
  const grd = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  grd.addColorStop(0, 'rgba(255,255,255,1)');
  grd.addColorStop(0.35, 'rgba(255,255,255,.8)');
  grd.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = grd; g.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

export class Particles {
  constructor(parent, max = 500) {
    this.max = max;
    this.pos = new Float32Array(max * 3);
    this.col = new Float32Array(max * 3);
    this.vel = new Float32Array(max * 3);
    this.base = new Float32Array(max * 3);
    this.life = new Float32Array(max);
    this.maxLife = new Float32Array(max);
    this.grav = new Float32Array(max);
    this.cursor = 0;
    this.pos.fill(9999);

    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(this.pos, 3).setUsage(THREE.DynamicDrawUsage));
    geo.setAttribute('color', new THREE.BufferAttribute(this.col, 3).setUsage(THREE.DynamicDrawUsage));
    this.baseSize = 0.028;
    this.material = new THREE.PointsMaterial({
      size: this.baseSize, map: spriteTexture(), vertexColors: true, transparent: true,
      depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: true,
    });
    this.points = new THREE.Points(geo, this.material);
    this.points.frustumCulled = false;
    parent.add(this.points);
    this._c = new THREE.Color();
  }

  setScale(s) { this.material.size = this.baseSize * s; }

  /** @param {THREE.Vector3} at posición en el espacio del padre (espacio lámina) */
  emit(at, { count = 30, colors = [0xffffff], speed = 0.35, up = 0.25, life = 1.2, gravity = -0.35, spread = 0.01 } = {}) {
    for (let n = 0; n < count; n++) {
      const i = this.cursor; this.cursor = (this.cursor + 1) % this.max;
      const a = Math.random() * Math.PI * 2, e = Math.random() * Math.PI - Math.PI / 2;
      const sp = speed * (0.4 + Math.random() * 0.6);
      this.pos[i * 3] = at.x + (Math.random() - 0.5) * spread;
      this.pos[i * 3 + 1] = at.y + (Math.random() - 0.5) * spread;
      this.pos[i * 3 + 2] = at.z + (Math.random() - 0.5) * spread;
      this.vel[i * 3] = Math.cos(a) * Math.cos(e) * sp;
      this.vel[i * 3 + 1] = Math.sin(a) * Math.cos(e) * sp;
      this.vel[i * 3 + 2] = Math.abs(Math.sin(e)) * sp + up;
      this._c.set(colors[Math.floor(Math.random() * colors.length)]);
      this.base.set([this._c.r, this._c.g, this._c.b], i * 3);
      this.life[i] = this.maxLife[i] = life * (0.6 + Math.random() * 0.4);
      this.grav[i] = gravity;
    }
  }

  update(dt) {
    let any = false;
    for (let i = 0; i < this.max; i++) {
      if (this.life[i] <= 0) continue;
      any = true;
      this.life[i] -= dt;
      if (this.life[i] <= 0) { this.pos[i * 3 + 2] = 9999; this.col.fill(0, i * 3, i * 3 + 3); continue; }
      this.vel[i * 3 + 2] += this.grav[i] * dt;
      for (let k = 0; k < 3; k++) { this.vel[i * 3 + k] *= 1 - 1.2 * dt; this.pos[i * 3 + k] += this.vel[i * 3 + k] * dt; }
      const f = Math.min(1, this.life[i] / this.maxLife[i] * 1.5);   // desvanecer (blending aditivo)
      for (let k = 0; k < 3; k++) this.col[i * 3 + k] = this.base[i * 3 + k] * f;
    }
    if (any) {
      this.points.geometry.attributes.position.needsUpdate = true;
      this.points.geometry.attributes.color.needsUpdate = true;
    }
  }
}
