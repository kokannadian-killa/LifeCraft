// Drop-in 2.5D enemy for three.js: a lit, normal-mapped, camera-facing (Y-axis) sprite driven by frames.json.
// const e = await Enemy2D.load(THREE, '../hordes2d/bone_file/grunt/', {height: 1.8}); scene.add(e.object); e.play('idle'); each frame: e.update(dt, camera)
export class Enemy2D {
  static async load(THREE, dir, opts = {}) {
    const meta = await (await fetch(dir + 'frames.json')).json();
    const tl = new THREE.TextureLoader();
    const tex = async (f, srgb) => { const t = await tl.loadAsync(dir + f); t.userData.rep = 1; if (srgb) t.colorSpace = THREE.SRGBColorSpace;
      t.repeat.set(1 / meta.cols, 1 / meta.rows); t.anisotropy = 4; return t; };
    const set = async (m, base) => { const [map, normalMap, emissiveMap] = await Promise.all([tex(base + m.albedo, true), tex(base + m.normal), tex(base + m.emissive, true)]); return { map, normalMap, emissiveMap }; };
    if (!meta.views) return new Enemy2D(THREE, meta, await set(meta.maps, ''), opts);
    // per-angle views: each has its own frames.json + atlases; the runtime picks one from the camera direction
    const V = {};
    for (const [k, v] of Object.entries(meta.views)) { const vd = v.dir + (opts.phone ? 'phone/' : ''); const m = await (await fetch(dir + vd + 'frames.json')).json();
      const t = await set(Object.fromEntries(Object.entries(m.maps).map(([a, b]) => [a, b])), vd); V[k] = { meta: m, T: t }; }
    const e = new Enemy2D(THREE, V.front.meta, V.front.T, opts); e.V = V; return e;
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
  // facing = yaw of the enemy (radians, 0 = +Z). angle between facing and the camera direction picks front / 34 / back
  pickView(camera) {
    const p = this.object.position, a = Math.atan2(camera.position.x - p.x, camera.position.z - p.z) - (this.facing || 0);
    const d = Math.abs(Math.atan2(Math.sin(a), Math.cos(a))) * 180 / Math.PI;
    let v = d <= 60 ? 'front' : d >= 120 ? 'back' : '34'; if (!this.V[v]) v = d < 90 ? 'front' : (this.V.back ? 'back' : 'front');
    this.object.scale.x = (v === '34' && Math.sin(a) < 0) ? -1 : 1;
    if (v !== this.view) { this.view = v; const { meta, T } = this.V[v]; this.meta = meta; this.T = T;
      Object.assign(this.mat, { map: T.map, normalMap: T.normalMap, emissiveMap: T.emissiveMap }); this.mat.needsUpdate = true;
      this.object.customDepthMaterial.map = T.map; this.object.customDepthMaterial.needsUpdate = true; }
  }
  setFrame(i) {
    const { cols, rows } = this.meta, c = i % cols, r = Math.floor(i / cols);
    for (const k of ['map', 'normalMap', 'emissiveMap']) this.T[k].offset.set(c / cols, 1 - (r + 1) / rows);
    if (this.object.customDepthMaterial.map) this.object.customDepthMaterial.map = this.T.map;
  }
  update(dt, camera) {
    if (camera && this.V) this.pickView(camera);
    const C = this.meta.clips[this.clip]; this.t += dt; let f = Math.floor(this.t * C.fps);
    if (f >= C.count) { if (C.loop) f %= C.count; else { f = C.count - 1; if (this.onEnd) { const cb = this.onEnd; this.onEnd = null; cb(); } } }
    this.setFrame(C.start + f);
    if (camera) { const p = this.object.position; this.object.rotation.y = Math.atan2(camera.position.x - p.x, camera.position.z - p.z);
      if (this.V) this.pickView(camera); }
  }
}
