// Drop-in 2.5D enemy for three.js: a lit, normal-mapped, camera-facing (Y-axis) sprite driven by frames.json.
// const e = await Enemy2D.load(THREE, '../hordes2d/bone_file/grunt/', {height: 1.8}); scene.add(e.object); e.play('idle'); each frame: e.update(dt, camera)
export class Enemy2D {
  static async load(THREE, dir, opts = {}) {
    const meta = await (await fetch(dir + 'frames.json')).json();
    const tl = new THREE.TextureLoader();
    const tex = async (f, srgb) => { const t = await tl.loadAsync(dir + f); if (srgb) t.colorSpace = THREE.SRGBColorSpace;
      t.repeat.set(1 / meta.cols, 1 / meta.rows); t.anisotropy = 4; return t; };
    const [map, normalMap, emissiveMap] = await Promise.all([tex(meta.maps.albedo, true), tex(meta.maps.normal), tex(meta.maps.emissive, true)]);
    return new Enemy2D(THREE, meta, { map, normalMap, emissiveMap }, opts);
  }
  constructor(THREE, meta, T, opts) {
    this.THREE = THREE; this.meta = meta; this.T = T;
    const h = opts.height || 1.8, w = h * meta.cell[0] / meta.cell[1];
    const g = new THREE.PlaneGeometry(w, h); g.translate(0, h / 2, 0);
    this.mat = new THREE.MeshStandardMaterial({ map: T.map, normalMap: T.normalMap, normalScale: new THREE.Vector2(1.2, 1.2),
      emissiveMap: T.emissiveMap, emissive: new THREE.Color(opts.eye || '#ffffff'), emissiveIntensity: opts.glow ?? 2.5,
      roughness: 0.78, metalness: 0.15, alphaTest: 0.3, side: THREE.DoubleSide });
    this.object = new THREE.Mesh(g, this.mat); this.object.castShadow = true; this.object.receiveShadow = false;
    this.object.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: T.map, alphaTest: 0.3 });
    this.clip = 'idle'; this.t = 0; this.onEnd = null; this.setFrame(0);
  }
  play(clip, onEnd) { this.clip = clip; this.t = 0; this.onEnd = onEnd || null; }
  setFrame(i) {
    const { cols, rows } = this.meta, c = i % cols, r = Math.floor(i / cols);
    for (const k of ['map', 'normalMap', 'emissiveMap']) this.T[k].offset.set(c / cols, 1 - (r + 1) / rows);
    if (this.object.customDepthMaterial.map) this.object.customDepthMaterial.map = this.T.map;
  }
  update(dt, camera) {
    const C = this.meta.clips[this.clip]; this.t += dt; let f = Math.floor(this.t * C.fps);
    if (f >= C.count) { if (C.loop) f %= C.count; else { f = C.count - 1; if (this.onEnd) { const cb = this.onEnd; this.onEnd = null; cb(); } } }
    this.setFrame(C.start + f);
    if (camera) { const p = this.object.position; this.object.rotation.y = Math.atan2(camera.position.x - p.x, camera.position.z - p.z); }
  }
}
