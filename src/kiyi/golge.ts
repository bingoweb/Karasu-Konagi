// What keeps the headlight from what stands behind it: the shore once more, as the lamp sees it. Nothing there moves, so it is looked at once.
import { DepthTexture, FloatType, LessEqualCompare, LinearFilter, OrthographicCamera, PerspectiveCamera, RenderTarget, Vector3, WebGPUCoordinateSystem, type Scene, type WebGPURenderer } from 'three/webgpu';
import { cos, dot, float, interleavedGradientNoise, ivec2, max, screenCoordinate, select, sin, texture, uniform, vec2, vec3 } from '../goruntu/tsl.ts';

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
  const arka = ay.clone().normalize(), sag = new Vector3(0, 0, 1).cross(arka).normalize(), yukari = arka.clone().cross(sag), yer = uniform(orta.clone().addScaledVector(arka, UZ / 2)), yeri = yer.value as Vector3;
  const kamera = new OrthographicCamera(-yari[0], yari[0], yari[1], -yari[1], 0, UZ);
  kamera.matrixAutoUpdate = kamera.matrixWorldAutoUpdate = false; kamera.coordinateSystem = WebGPUCoordinateSystem;
  kamera.matrixWorld.makeBasis(sag, yukari, arka).setPosition(yeri); kamera.matrixWorldInverse.copy(kamera.matrixWorld).invert(); kamera.updateProjectionMatrix();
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
  /** Its picture is laid round another place. */
  const tasi = (q: Vector3): void => { yeri.copy(q).addScaledVector(arka, UZ / 2); kamera.matrixWorld.setPosition(yeri); kamera.matrixWorldInverse.copy(kamera.matrixWorld).invert(); };
  return { golge, kamera, kare, boy, tasi, ciz: (cizer: WebGPURenderer, sahne: Scene): void => { cizer.setRenderTarget(hedef); cizer.render(sahne, kamera); } };
}
