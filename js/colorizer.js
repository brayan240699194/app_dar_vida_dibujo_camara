/* =============================================================================
   LIVE COLORIZER — del <video> de la cámara a la textura del modelo 3D
   -----------------------------------------------------------------------------
   1) La lámina impresa ES el atlas UV del modelo: el cuadrado UV [0,1]² cubre la
      imagen completa compilada en el .mind.
   2) MindAR entrega la POSE del papel (anchor.group.matrixWorld): en el espacio
      del ancla la hoja mide 1 de ancho y ASPECT de alto, centrada, en z = 0.
   3) Proyectamos sus 4 esquinas a la imagen del video y calculamos la HOMOGRAFÍA
      H (3x3) que lleva el cuadrado unitario de la hoja al cuadrilátero visto.
   4) Un shader recorre cada texel (s,t) de un render target 1024², aplica
      H·(s,t,1), divide por w (división perspectiva = corrección de perspectiva)
      y lee el color del video. Resultado: la hoja "escaneada" y plana, que se
      usa como material.map del modelo. Todo en GPU → apto para tiempo real.
   ============================================================================= */
import * as THREE from 'three';

/**
 * Homografía cuadrado unitario → cuadrilátero (Heckbert, 1989).
 * p0←(0,0) p1←(1,0) p2←(1,1) p3←(0,1).   x = (a·s+b·t+c)/(g·s+h·t+1), y = (d·s+e·t+f)/(g·s+h·t+1)
 * g y h producen la perspectiva (convergencia de paralelas); si valen 0 es afín.
 */
export function squareToQuad(p0, p1, p2, p3, out = new THREE.Matrix3()) {
  const sx = p0.x - p1.x + p2.x - p3.x;
  const sy = p0.y - p1.y + p2.y - p3.y;
  let a, b, c, d, e, f, g, h;
  if (Math.abs(sx) < 1e-10 && Math.abs(sy) < 1e-10) {
    a = p1.x - p0.x; b = p3.x - p0.x; c = p0.x;
    d = p1.y - p0.y; e = p3.y - p0.y; f = p0.y;
    g = 0; h = 0;
  } else {
    const dx1 = p1.x - p2.x, dx2 = p3.x - p2.x;
    const dy1 = p1.y - p2.y, dy2 = p3.y - p2.y;
    const den = dx1 * dy2 - dx2 * dy1;
    g = (sx * dy2 - dx2 * sy) / den;
    h = (dx1 * sy - sx * dy1) / den;
    a = p1.x - p0.x + g * p1.x; b = p3.x - p0.x + h * p3.x; c = p0.x;
    d = p1.y - p0.y + g * p1.y; e = p3.y - p0.y + h * p3.y; f = p0.y;
  }
  // Matrix3.set recibe FILAS; en GLSL "uH * vec3(s,t,1)" aplica exactamente esta matriz.
  return out.set(a, b, c, d, e, f, g, h, 1);
}

const WARP_VERTEX = /* glsl */ `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = vec4(position.xy, 0.0, 1.0);   // quad a pantalla completa
  }
`;

const WARP_FRAGMENT = /* glsl */ `
  uniform sampler2D uVideo;
  uniform mat3 uH;
  uniform vec2 uWhitePts[4];
  uniform float uWhiteBalance;
  uniform float uSaturation;
  uniform float uContrast;
  varying vec2 vUv;

  // Homografía + DIVISIÓN PERSPECTIVA: esto "endereza" el papel inclinado.
  vec2 sheetToVideo(vec2 s) {
    vec3 p = uH * vec3(s, 1.0);
    return p.xy / p.z;
  }

  void main() {
    // Convención glTF: v = 0 ARRIBA. La hoja usa t = 0 abajo → invertimos.
    vec2 sheet = vec2(vUv.x, 1.0 - vUv.y);
    vec2 v = sheetToVideo(sheet);
    if (v.x < 0.0 || v.x > 1.0 || v.y < 0.0 || v.y > 1.0) { gl_FragColor = vec4(1.0); return; }

    vec3 col = texture2D(uVideo, v).rgb;           // lineal (decodificación sRGB por hardware)

    // Balance de blancos con el propio papel (zonas que nunca se pintan)
    // (muestras desenrolladas: algunos móviles no admiten texture2D dentro de bucles)
    vec3 white = texture2D(uVideo, clamp(sheetToVideo(uWhitePts[0]), 0.0, 1.0)).rgb
               + texture2D(uVideo, clamp(sheetToVideo(uWhitePts[1]), 0.0, 1.0)).rgb
               + texture2D(uVideo, clamp(sheetToVideo(uWhitePts[2]), 0.0, 1.0)).rgb
               + texture2D(uVideo, clamp(sheetToVideo(uWhitePts[3]), 0.0, 1.0)).rgb;
    white = max(white * 0.25, vec3(0.04));
    col = clamp(mix(col, col / white, uWhiteBalance), 0.0, 1.0);

    // Saturación y contraste en espacio gamma (más perceptual)
    vec3 g = pow(col, vec3(1.0 / 2.2));
    float luma = dot(g, vec3(0.2126, 0.7152, 0.0722));
    g = mix(vec3(luma), g, uSaturation);
    g = (g - 0.5) * uContrast + 0.5;
    gl_FragColor = vec4(pow(clamp(g, 0.0, 1.0), vec3(2.2)), 1.0);
  }
`;

export class LiveColorizer {
  constructor({ renderer, camera, anchorGroup, video, container, aspect, settings }) {
    Object.assign(this, { renderer, camera, anchorGroup, video, container, aspect, settings });

    this.videoTexture = new THREE.VideoTexture(video);
    this.videoTexture.colorSpace = THREE.SRGBColorSpace;
    this.videoTexture.minFilter = THREE.LinearFilter;
    this.videoTexture.generateMipmaps = false;

    const size = settings.textureSize;
    // Mipmaps + filtrado anisotrópico: las alas vistas de lado se ven nítidas, no borrosas
    this.target = new THREE.WebGLRenderTarget(size, size, {
      depthBuffer: false, stencilBuffer: false, generateMipmaps: true,
      minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter,
    });
    this.target.texture.colorSpace = THREE.SRGBColorSpace;   // 8 bits sRGB: sin bandas en oscuros
    this.target.texture.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    this.target.texture.name = 'LiveColoringTexture';

    this.H = new THREE.Matrix3();
    this.material = new THREE.ShaderMaterial({
      vertexShader: WARP_VERTEX, fragmentShader: WARP_FRAGMENT,
      depthTest: false, depthWrite: false,
      uniforms: {
        uVideo: { value: this.videoTexture },
        uH: { value: this.H },
        uWhitePts: { value: settings.paperWhitePoints.map(([s, t]) => new THREE.Vector2(s, t)) },
        uWhiteBalance: { value: settings.whiteBalance },
        uSaturation: { value: settings.saturation },
        uContrast: { value: settings.contrast },
      },
    });
    this.warpScene = new THREE.Scene();
    this.warpScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), this.material));
    this.warpCamera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);

    const hw = 0.5, hh = aspect / 2;
    this.localCorners = [
      new THREE.Vector3(-hw, -hh, 0), new THREE.Vector3(hw, -hh, 0),
      new THREE.Vector3(hw, hh, 0), new THREE.Vector3(-hw, hh, 0),
    ];
    this.videoCorners = [new THREE.Vector2(), new THREE.Vector2(), new THREE.Vector2(), new THREE.Vector2()];
    this.prevPx = null;
    this.stableCount = 0;
    this._v = new THREE.Vector3();
  }

  get texture() { return this.target.texture; }
  get isStable() { return this.stableCount >= this.settings.stableFrames; }
  resetStability() { this.stableCount = 0; this.prevPx = null; }

  /** NDC (referidas al contenedor) → UV del video completo, deshaciendo el recorte "cover" de MindAR. */
  ndcToVideoUV(ndc, out) {
    const cw = this.container.clientWidth, ch = this.container.clientHeight;
    const vw0 = this.video.videoWidth, vh0 = this.video.videoHeight;
    const scale = Math.max(cw / vw0, ch / vh0);
    const dw = vw0 * scale, dh = vh0 * scale;
    const px = (ndc.x * 0.5 + 0.5) * cw;
    const py = (1 - (ndc.y * 0.5 + 0.5)) * ch;
    const u = (px + (dw - cw) / 2) / dw;
    const vTop = (py + (dh - ch) / 2) / dh;
    return out.set(u, 1 - vTop);                       // VideoTexture.flipY = true
  }

  /** Recalcula H con la pose actual. false si no hay video o la hoja queda detrás de la cámara. */
  updatePose() {
    if (!this.video.videoWidth) return false;
    this.anchorGroup.updateWorldMatrix(true, false);
    const px = [];
    for (let i = 0; i < 4; i++) {
      this._v.copy(this.localCorners[i]).applyMatrix4(this.anchorGroup.matrixWorld);
      if (this._v.z >= 0) return false;
      this._v.project(this.camera);
      this.ndcToVideoUV(this._v, this.videoCorners[i]);
      px.push(this.videoCorners[i].x * this.video.videoWidth, this.videoCorners[i].y * this.video.videoHeight);
    }
    squareToQuad(...this.videoCorners, this.H);
    if (this.prevPx) {
      let maxD = 0;
      for (let i = 0; i < 8; i++) maxD = Math.max(maxD, Math.abs(px[i] - this.prevPx[i]));
      this.stableCount = maxD < this.settings.stableThresholdPx ? this.stableCount + 1 : 0;
    }
    this.prevPx = px;
    return true;
  }

  /** Video en perspectiva → textura plana. */
  renderWarp() {
    const r = this.renderer;
    const prev = r.getRenderTarget();
    const shadowAuto = r.shadowMap.autoUpdate;
    r.shadowMap.autoUpdate = false;
    r.setRenderTarget(this.target);
    r.render(this.warpScene, this.warpCamera);
    r.setRenderTarget(prev);
    r.shadowMap.autoUpdate = shadowAuto;
  }

  dispose() {
    this.videoTexture.dispose();
    this.target.dispose();
    this.material.dispose();
  }
}
