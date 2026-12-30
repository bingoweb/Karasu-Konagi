// What keeps the headlight from what stands behind it: the shore once more, as the lamp sees it. Nothing there moves, so it is looked at once.
import { AlwaysDepth, DepthTexture, DoubleSide, FloatType, LessEqualCompare, LinearFilter, Mesh, NodeMaterial, OrthographicCamera, PerspectiveCamera, PlaneGeometry, RenderTarget, Vector2, Vector3, WebGPUCoordinateSystem, type Scene, type WebGPURenderer } from 'three/webgpu';
import { attribute, cos, dot, float, floor, int, interleavedGradientNoise, ivec2, max, mod, screenCoordinate, select, sin, texture, uint, uniform, uniformArray, vec2, vec3, vec4 } from '../goruntu/tsl.ts';

const X = [-0.75, 0.75] as const, Z = [-0.15, 0.50] as const, YAKIN = 0.3;  // how far aside and up the lamp looks, per metre; from where on

/** UZAK: how far its light is followed, in metres. */
export function golgeKur(lamba: Vector3, en = 4096, boy = 2048, UZAK = 45) {
  const derin = new DepthTexture(en, boy, FloatType);
  derin.compareFunction = LessEqualCompare; derin.minFilter = derin.magFilter = LinearFilter;
  const hedef = new RenderTarget(en, boy, { depthTexture: derin, generateMipmaps: false }), kare = uniform(0);
  const kamera = new PerspectiveCamera();
  kamera.matrixAutoUpdate = kamera.matrixWorldAutoUpdate = false; kamera.coordinateSystem = WebGPUCoordinateSystem;
  kamera.matrixWorld.makeBasis(new Vector3(1, 0, 0), new Vector3(0, 0, 1), new Vector3(0, -1, 0)).setPosition(lamba); kamera.matrixWorldInverse.copy(kamera.matrixWorld).invert();
  kamera.projectionMatrix.makePerspective(X[0] * YAKIN, X[1] * YAKIN, Z[1] * YAKIN, Z[0] * YAKIN, YAKIN, UZAK, WebGPUCoordinateSystem); kamera.projectionMatrixInverse.copy(kamera.projectionMatrix).invert();
  const oku = texture(derin);
  /** The share of the headlight that comes past all things to a place whose surface faces along n. */
  const far = (p: any, n: any): any => {
    const r = p.add(n.mul(0.004)).sub(vec3(lamba)).toVar(), y = max(r.y, YAKIN), u = vec2(r.x.div(y).sub(X[0]).div(X[1] - X[0]), float(Z[1]).sub(r.z.div(y)).div(Z[1] - Z[0])).toVar();
    const z = float(UZAK / (UZAK - YAKIN)).mul(float(1).sub(float(YAKIN).div(y.sub(0.006)))).toVar(), icinde = u.x.greaterThan(0).and(u.x.lessThan(1)).and(u.y.greaterThan(0)).and(u.y.lessThan(1));
    const a = interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588))).mul(Math.PI * 2).toVar(), c = cos(a).mul(1.3), s = sin(a).mul(1.3);
    let top: any = float(0);
    for (const [i, j] of [[1, 0.35], [-0.35, 1], [-1, -0.35], [0.35, -1]] as const) top = top.add((oku.sample(u.add(vec2(c.mul(i).sub(s.mul(j)).div(en), s.mul(i).add(c.mul(j)).div(boy)))) as any).compare(z).mul(0.25));
    return select(icinde, top, float(1));
  };
  /** The same for a place in the air, by one look. */
  const siste = (p: any): any => {
    const r = p.sub(vec3(lamba)).toVar(), y = max(r.y, YAKIN), u = vec2(r.x.div(y).sub(X[0]).div(X[1] - X[0]), float(Z[1]).sub(r.z.div(y)).div(Z[1] - Z[0])).toVar(), icinde = u.x.greaterThan(0).and(u.x.lessThan(1)).and(u.y.greaterThan(0)).and(u.y.lessThan(1));
    return select(icinde, (oku.sample(u).level(0) as any).compare(float(UZAK / (UZAK - YAKIN)).mul(float(1).sub(float(YAKIN).div(y)))), float(1));
  };
  return {
    far, siste, kamera, kare,
    ciz: (cizer: WebGPURenderer, sahne: Scene): void => { cizer.setRenderTarget(hedef); cizer.render(sahne, kamera); },
    boy,
  };
}

/** The same for the moon: the shore as it is seen from there, so far off that all its light runs one way. `yari`: half as wide and as high as the picture reaches, in metres.
 *  It is read point by point, so that it takes none of the sixteen samplers. */
export function ayGolgeKur(ay: Vector3, orta: Vector3, yari: [number, number] = [14, 8], en = 4096) {
  const boy = Math.round(en * yari[1] / yari[0]), nokta = 2 * yari[0] / en, UZ = 60;
  const derin = new DepthTexture(en, boy, FloatType), hedef = new RenderTarget(en, boy, { depthTexture: derin, generateMipmaps: false }), kare = uniform(0);
  const arka = ay.clone().normalize(), sag = new Vector3(0, 0, 1).cross(arka).normalize(), yukari = arka.clone().cross(sag), yer = uniform(orta.clone().addScaledVector(arka, UZ / 2));
  const kamera = new OrthographicCamera(-yari[0], yari[0], yari[1], -yari[1], 0, UZ);
  kamera.matrixAutoUpdate = kamera.matrixWorldAutoUpdate = false; kamera.coordinateSystem = WebGPUCoordinateSystem;
  kamera.matrixWorld.makeBasis(sag, yukari, arka).setPosition(yer.value as Vector3); kamera.matrixWorldInverse.copy(kamera.matrixWorld).invert(); kamera.updateProjectionMatrix();
  const oku = texture(derin);
  /** The share of the moon's light that comes past all things to a place whose surface faces along n. */
  const golge = (p: any, n: any): any => {
    const r = p.add(n.mul(1.5 * nokta)).sub(yer).toVar(), u = vec2(dot(r, vec3(sag)).div(2 * yari[0]).add(0.5).mul(en), float(0.5).sub(dot(r, vec3(yukari)).div(2 * yari[1])).mul(boy)).toVar();
    const z = dot(r, vec3(arka)).negate().sub(2 * nokta).div(UZ).toVar(), icinde = u.x.greaterThan(4).and(u.x.lessThan(en - 4)).and(u.y.greaterThan(4)).and(u.y.lessThan(boy - 4));
    const a = interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588))).mul(Math.PI * 2).toVar(), c = cos(a).mul(1.8), s = sin(a).mul(1.8);
    let top: any = float(0);
    for (const [i, j] of [[1, 0.35], [-0.35, 1], [-1, -0.35], [0.35, -1]] as const) top = top.add(select((oku.load(ivec2(u.add(vec2(c.mul(i).sub(s.mul(j)), s.mul(i).add(c.mul(j)))))) as any).x.greaterThanEqual(z), 0.25, 0));
    return select(icinde, top, float(1));
  };
  return { golge, kamera, kare, boy, ciz: (cizer: WebGPURenderer, sahne: Scene): void => { cizer.setRenderTarget(hedef); cizer.render(sahne, kamera); } };
}

/** Wipes the part of a depth picture that is drawn anew. */
export function silenKur(): Mesh {
  const m = new NodeMaterial(); m.vertexNode = vec4((attribute('position', 'vec3') as any).xy, 1, 1); m.fragmentNode = vec4(0); m.colorWrite = false; m.depthFunc = AlwaysDepth; m.fog = false; m.lights = false; m.side = DoubleSide;
  const o = new Mesh(new PlaneGeometry(2, 2), m); o.frustumCulled = false; o.renderOrder = -1e6; return o;
}

const KARODA = 256;  // points along one side of a tile
/**
 * The moon's shadows along a way too long for one picture: tiles of ground, each so many metres wide, lie in the picture as on a drum. When he walks on, only the tiles that come into reach are drawn, one after the other, over those that were left behind.
 * `en`, `boy`: tiles across and up; `alt`, `ust`: between which distances toward the moon all things stand.
 */
export function ayKaroKur(ay: Vector3, en = 16, boy = 10, karo = 3, alt = -60, ust = 240) {
  const nokta = karo / KARODA, UZ = ust - alt, derin = new DepthTexture(en * KARODA, boy * KARODA, FloatType), hedef = new RenderTarget(en * KARODA, boy * KARODA, { depthTexture: derin, generateMipmaps: false }), kare = uniform(0), oku = texture(derin);
  const arka = ay.clone().normalize(), sag = new Vector3(0, 0, 1).cross(arka).normalize(), yukari = arka.clone().cross(sag), kamera = new OrthographicCamera(-1, 1, 1, -1, 0, UZ), sil = silenKur();
  kamera.matrixAutoUpdate = kamera.matrixWorldAutoUpdate = false; kamera.coordinateSystem = WebGPUCoordinateSystem;
  const kose = uniform(new Vector2(1e6, 1e6)), dolu = Array.from({ length: boy }, () => 0), maske = uniformArray(dolu, 'uint') as any, sahip = Array.from({ length: en * boy }, () => ''), bayat = new Set<number>(), bas = kose.value as Vector2; let cok = false;
  /** The share of the moon's light that comes past all things to a place whose surface faces along n. */
  const golge = (p: any, n: any): any => {
    const r = p.add(n.mul(1.5 * nokta)).toVar(), u = vec2(dot(r, vec3(sag)), dot(r, vec3(yukari))).div(nokta).toVar(), k = floor(u.div(KARODA)).toVar(), i = k.sub(kose).toVar(), yuva = mod(k, vec2(en, boy)).toVar();
    const icinde = i.x.greaterThanEqual(0).and(i.x.lessThan(en)).and(i.y.greaterThanEqual(0)).and(i.y.lessThan(boy)).and(maske.element(int(yuva.y)).shiftRight(uint(yuva.x)).bitAnd(uint(1)).equal(uint(1)));
    const z = float(ust).sub(dot(r, vec3(arka))).sub(2 * nokta).div(UZ).toVar(), a = interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588))).mul(Math.PI * 2).toVar(), c = cos(a).mul(1.8), s = sin(a).mul(1.8);
    let top: any = float(0);
    for (const [e, f] of [[1, 0.35], [-0.35, 1], [-1, -0.35], [0.35, -1]] as const) { const q = mod(floor(u.add(vec2(c.mul(e).sub(s.mul(f)), s.mul(e).add(c.mul(f))))), vec2(en * KARODA, boy * KARODA)); top = top.add(select((oku.load(ivec2(q.x, float(boy * KARODA - 1).sub(q.y))) as any).x.greaterThanEqual(z), 0.25, 0)); }
    return select(icinde, top, float(1));
  };
  const kalan = (x: number, n: number): number => ((x % n) + n) % n, adi = (i: number, j: number): string => `${i},${j}`;
  type Sec = (sahne: Scene, kamera: OrthographicCamera, boy: number) => void;
  const parca = (cizer: WebGPURenderer, sahne: Scene, sec: Sec, i: number, j: number, w: number, h: number): void => {
    kamera.left = -w * karo / 2; kamera.right = w * karo / 2; kamera.top = h * karo / 2; kamera.bottom = -h * karo / 2; kamera.updateProjectionMatrix();
    kamera.matrixWorld.makeBasis(sag, yukari, arka).setPosition(new Vector3().addScaledVector(sag, (i + w / 2) * karo).addScaledVector(yukari, (j + h / 2) * karo).addScaledVector(arka, ust)); kamera.matrixWorldInverse.copy(kamera.matrixWorld).invert();
    sec(sahne, kamera, h * KARODA); if (sil.parent !== sahne) sahne.add(sil);
    const x = kalan(i, en) * KARODA, y = (boy - kalan(j, boy) - h) * KARODA; hedef.viewport.set(x, y, w * KARODA, h * KARODA); hedef.scissor.set(x, y, w * KARODA, h * KARODA); hedef.scissorTest = true;
    cizer.setRenderTarget(hedef); cizer.render(sahne, kamera);
    for (let b = j; b < j + h; b++) for (let a = i; a < i + w; a++) { const y = kalan(b, boy) * en + kalan(a, en); sahip[y] = adi(a, b); bayat.delete(y); }
  };
  /** Something has come or gone within `r` metres of `p`: the tiles it throws its shadow on are drawn anew, one after the other. */
  const eskit = (p: Vector3, r: number): void => { const x = p.dot(sag), y = p.dot(yukari); for (let j = Math.floor((y - r) / karo); j <= Math.floor((y + r) / karo); j++) for (let i = Math.floor((x - r) / karo); i <= Math.floor((x + r) / karo); i++) bayat.add(kalan(j, boy) * en + kalan(i, en)); };
  /** Lays the tiles round `orta`, those next to `yakin` first; `hepsi`: something has moved, all of them anew. */
  const ciz = (cizer: WebGPURenderer, sahne: Scene, orta: Vector3, yakin: Vector3, hepsi: boolean, sec: Sec): void => {
    const x = orta.dot(sag) / karo - en / 2, y = orta.dot(yukari) / karo - boy / 2; if (Math.abs(x - bas.x) > 0.75) bas.x = Math.round(x); if (Math.abs(y - bas.y) > 0.75) bas.y = Math.round(y);
    if (hepsi) sahip.fill('');
    const bos: [number, number, number][] = [], gx = yakin.dot(sag) / karo - 0.5, gy = yakin.dot(yukari) / karo - 0.5;
    for (let j = bas.y; j < bas.y + boy; j++) for (let i = bas.x; i < bas.x + en; i++) { const s = kalan(j, boy) * en + kalan(i, en); if (sahip[s] !== adi(i, j) || bayat.has(s)) bos.push([i, j, Math.hypot(i - gx, j - gy)]); }
    if (bos.length > 24) cok = true; else if (!bos.length) cok = false;  // he has turned round: until all is there they come faster
    const kendiSiler = cizer.autoClear;
    if (bos.length === en * boy) {  // all of it at once: in four parts, as the drum lies
      const a = en - kalan(bas.x, en), b = boy - kalan(bas.y, boy); cizer.autoClear = true; cok = false;
      for (const [i, w] of [[bas.x, a], [bas.x + a, en - a]] as const) for (const [j, h] of [[bas.y, b], [bas.y + b, boy - b]] as const) if (w && h) { parca(cizer, sahne, sec, i, j, w, h); cizer.autoClear = false; }
    } else if (bos.length) { cizer.autoClear = false; for (const [i, j] of bos.toSorted((p, q) => p[2] - q[2]).slice(0, cok ? 4 : 1)) parca(cizer, sahne, sec, i, j, 1, 1); }
    cizer.autoClear = kendiSiler; dolu.fill(0);
    for (let j = bas.y; j < bas.y + boy; j++) for (let i = bas.x; i < bas.x + en; i++) if (sahip[kalan(j, boy) * en + kalan(i, en)] === adi(i, j)) dolu[kalan(j, boy)]! |= 1 << kalan(i, en);
  };
  return { golge, kare, ciz, eskit };
}
