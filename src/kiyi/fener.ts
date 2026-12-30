// The lantern: one flame, as strong as such a flame really is. Its own tank and its two pipes stand in its light, so does whatever is near it, and the fog round it glows.
import {
  AdditiveBlending, BufferAttribute, BufferGeometry, ClampToEdgeWrapping, DataTexture, DepthTexture, DoubleSide, FloatType, LessEqualCompare, LinearFilter, Matrix4, Mesh, NoColorSpace, NodeMaterial, PerspectiveCamera, RedFormat, RenderTarget, RepeatWrapping,
  Scene, UnsignedByteType, Vector2, Vector3, WebGPUCoordinateSystem, type WebGPURenderer,
} from 'three/webgpu';
import { Fn, If, abs, asin, atan, attribute, cameraPosition, clamp, cos, dot, exp, float, floor, int, interleavedGradientNoise, ivec2, length, log, log2, max, min, mix, normalize, positionWorld, pow, screenCoordinate, select, sin, smoothstep, sqrt, texture, uniform, uniformlar, varying, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import { sayi } from '../goruntu/deneme.ts';
import { silenKur } from './golge.ts';
import { KOK, ikili } from './kok.ts';

const YAKIN = 0.05, UZAK = 22, AC = 1.02, ALEV_ENI = 0.011;  // from where to where its six views look; how far aside, per metre
const BIRDEN = sayi('birden', 2);  // so many of the six are drawn anew in one picture
const ALEV = 0.098;  // metres from its foot to the flame

/** A picture of all directions, spread by so many degrees and made smaller. */
function yay(a: Uint8Array, en: number, boy: number, w: number, h: number, derece: number): Uint8Array {
  const out = new Uint8Array(w * h), yon = (i: number, j: number, n: number, m: number): [number, number, number] => { const e = ((j + 0.5) / m - 0.5) * Math.PI, z = ((i + 0.5) / n - 0.5) * 2 * Math.PI; return [Math.sin(z) * Math.cos(e), Math.cos(z) * Math.cos(e), Math.sin(e)]; };
  const ks: [number, number, number, number, number][] = [];
  for (let j = 0; j < boy; j += 4) for (let i = 0; i < en; i += 4) { let t = 0; for (let v = 0; v < 4; v++) for (let u = 0; u < 4; u++) t += a[(j + v) * en + i + u]!; const d = yon(i / 4, j / 4, en / 4, boy / 4); ks.push([...d, t / 16, Math.hypot(d[0], d[1])]); }
  const sert = 1 / (2 * (derece * Math.PI / 180) ** 2);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const d = yon(i, j, w, h); let top = 0, pay = 0;
    for (const [x, y, z, t, c] of ks) { const g = c * Math.exp((d[0] * x + d[1] * y + d[2] * z - 1) * 2 * sert); top += g * t; pay += g; }
    out[j * w + i] = Math.round(top / Math.max(pay, 1e-6));
  }
  return out;
}

/** Which of the six views are drawn anew, by how far the flame has gone since each was drawn (NaN: never): all of them when it has come from elsewhere, for then the whole picture is wiped; else the oldest. */
export function yenilenecek(uzak: readonly number[]): { hepsi: boolean; sira: number[] } {
  const hepsi = uzak.some((d) => !(d < 0.5));
  return { hepsi, sira: uzak.map((_, k) => k).filter((k) => hepsi || uzak[k]! >= 0.002).toSorted((p, q) => uzak[q]! - uzak[p]!).slice(0, hepsi ? uzak.length : BIRDEN) };
}
/** `YUZ`: points along one side of each of its six views. */
export async function fenerKur(v = KOK, YUZ = 512) {
  const yer = uniform(new Vector3()), satir = [0, 1, 2].map(() => uniform(new Vector3())), guc = uniform(0), kare = uniform(0), zaman = uniform(0), yanar = uniform(1), tavan = uniform(6e4), zemin = uniform(new Vector2(-9, 0));  // tavan: brighter than this the flame is not drawn
  const renk = uniform(new Vector3(1.0, 0.62, 0.30));
  const resim = new DataTexture(new Uint8Array(await ikili(`${v}fener.bin`)), 256, 128, RedFormat, UnsignedByteType);
  resim.minFilter = resim.magFilter = LinearFilter; resim.wrapS = RepeatWrapping; resim.wrapT = ClampToEdgeWrapping; resim.unpackAlignment = 1; resim.colorSpace = NoColorSpace; resim.needsUpdate = true;
  const kendi = texture(resim);
  // the same as fog shows it: spread by about fifteen degrees, for the drops hand the light on sideways
  const yumusak = new DataTexture(yay(resim.image.data as Uint8Array, 256, 128, 64, 32, 15), 64, 32, RedFormat, UnsignedByteType);
  yumusak.minFilter = yumusak.magFilter = LinearFilter; yumusak.wrapS = RepeatWrapping; yumusak.wrapT = ClampToEdgeWrapping; yumusak.unpackAlignment = 1; yumusak.colorSpace = NoColorSpace; yumusak.needsUpdate = true;
  const siste = texture(yumusak);
  /** How much of the flame its own brass lets out to a side (a unit vector, away from it). */
  const bakis_ = (t: any) => (d: any): any => {
    const k = vec3(dot(satir[0]!, d), dot(satir[1]!, d), dot(satir[2]!, d));
    return t.sample(vec2(atan(k.x, k.y).div(2 * Math.PI).add(0.5), asin(clamp(k.z, -1, 1)).div(Math.PI).add(0.5))).level(0).r;
  };
  const acik = bakis_(kendi), acikSiste = bakis_(siste);

  // what stands round it, seen from the flame: six views side by side in one picture
  const derin = new DepthTexture(3 * YUZ, 2 * YUZ, FloatType);
  derin.compareFunction = LessEqualCompare; derin.minFilter = derin.magFilter = LinearFilter;
  const hedef = new RenderTarget(3 * YUZ, 2 * YUZ, { depthTexture: derin, generateMipmaps: false }), oku = texture(derin);
  const E = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)] as const;
  // a view that is drawn anew among the others first wipes its own part of the picture
  const cevresi = new Scene(); cevresi.add(silenKur());
  const yuzler = [0, 1, 2, 3, 4, 5].map(() => {
    const c = new PerspectiveCamera(), g = AC * YAKIN;
    c.matrixAutoUpdate = c.matrixWorldAutoUpdate = false; c.coordinateSystem = WebGPUCoordinateSystem;
    c.projectionMatrix.makePerspective(-g, g, g, -g, YAKIN, UZAK, WebGPUCoordinateSystem); c.projectionMatrixInverse.copy(c.projectionMatrix).invert();
    return { kamera: c, once: new Vector3(NaN, 0, 0) };
  });
  // while he walks only two of the six are drawn anew in each picture; every one is read from where the flame was when it was drawn
  const kaymis = [0, 1, 2, 3, 4, 5].map(() => new Vector3()), kaydi = uniformlar(kaymis);
  /** The share of its light that comes past all things to a place; r: the way there from the flame; looks: how many (more than four: for what is held a hand's breadth from it, where the edges of shadows are wide). */
  const golge = (r_: any, bakis = 4, yuzu?: any): any => {
    const simdi = r_.toVar(), a = abs(simdi).toVar(), en_ = max(a.x, max(a.y, a.z)).toVar(), x = a.x.greaterThanEqual(en_), y = a.y.greaterThanEqual(en_);
    const k = select(x, select(simdi.x.greaterThan(0), float(0), float(1)), select(y, select(simdi.y.greaterThan(0), float(2), float(3)), select(simdi.z.greaterThan(0), float(4), float(5)))).toVar(), r = simdi.add(kaydi.element(int(k))).toVar();
    const m = max(select(x, r.x.mul(simdi.x.sign()), select(y, r.y.mul(simdi.y.sign()), r.z.mul(simdi.z.sign()))), 0.001).toVar(), u = select(x, r.yz, select(y, r.xz, r.xy)).div(m.mul(AC)).toVar();
    const hucre = vec2(k.mod(3), floor(k.div(3))).toVar(), z = float(UZAK / (UZAK - YAKIN)).mul(float(1).sub(float(YAKIN).div(max(m.mul(0.99).sub(0.004), YAKIN)))).toVar();
    const bir = (kay: any): any => { const s = clamp(vec2(u.x.mul(0.5).add(0.5), float(0.5).sub(u.y.mul(0.5))).add(kay.div(YUZ)), 1.5 / YUZ, 1 - 1.5 / YUZ); return (oku.sample(hucre.add(s).div(vec2(3, 2))).level(0) as any).compare(z); };
    if (bakis === 1) return select(m.lessThan(YAKIN * 1.2), float(1), bir(vec2(0)));
    const w = interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588))).mul(Math.PI * 2).toVar();
    if (!yuzu) {
      const c = cos(w).mul(1.6), s = sin(w).mul(1.6);
      let top: any = float(0);
      for (const [i, j] of [[1, 0.35], [-0.35, 1], [-1, -0.35], [0.35, -1]] as const) top = top.add(bir(vec2(c.mul(i).sub(s.mul(j)), s.mul(i).add(c.mul(j)))).mul(0.25));
      return select(m.lessThan(YAKIN * 1.2), float(1), top);
    }
    // the flame is a centimetre and a half broad and three high: the farther from what casts it a shadow falls, the softer its edge. A surface must not take itself for something in the way: every look is held against its own plane
    // a finer map sees finer things: what stands a finger's breadth off throws its shadow too, and the search must see all that the look itself sees, or the edge is torn
    const kat = YUZ / 512, [ara, araPay, bak_, bakPay] = kat > 1 ? [0.990, 0.002, 0.990, 0.002] as const : [0.97, 0.004, 0.985, 0.004] as const;
    const n = yuzu.toVar(), ana = select(x, vec3(simdi.x.sign(), 0, 0), select(y, vec3(0, simdi.y.sign(), 0), vec3(0, 0, simdi.z.sign()))).toVar(), ea = select(x, vec3(0, 1, 0), vec3(1, 0, 0)).toVar(), eb = select(x.or(y), vec3(0, 0, 1), vec3(0, 1, 0)).toVar(), nr = dot(n, r).toVar();
    const duzlem = (kay: any): any => { const q = u.add(vec2(kay.x, kay.y.negate()).mul(2 / YUZ)), nd = dot(n, ana.add(ea.mul(q.x.mul(AC))).add(eb.mul(q.y.mul(AC)))); return clamp(select(nd.mul(nr).greaterThan(1e-7), nr.div(nd), m.mul(3)), m.mul(0.25), m.mul(3)); };
    const derinlik = (d: any): any => float(UZAK / (UZAK - YAKIN)).mul(float(1).sub(float(YAKIN).div(max(d, YAKIN))));
    const pay = (kay: any): any => clamp(vec2(u.x.mul(0.5).add(0.5), float(0.5).sub(u.y.mul(0.5))).add(kay.div(YUZ)), 1.5 / YUZ, 1 - 1.5 / YUZ);
    const engel = float(0).toVar(), kac = float(0).toVar(), genis_ = bakis > 4 ? 2.6 : 1, taneler = bakis > 4 ? 14 : 8;
    for (let i = 0; i < (bakis > 4 ? 9 : 6); i++) {
      const a = w.add(i * 2.39996), kay = vec2(cos(a), sin(a)).mul((3 + (bakis > 4 ? 7.6 : 4.5) * i) * kat).toVar(), d = (oku.load(ivec2(hucre.add(pay(kay)).mul(YUZ))) as any).r.toVar(), uzak = float(YAKIN).div(max(float(1).sub(d.mul((UZAK - YAKIN) / UZAK)), 1e-4)).toVar(), var_ = select(uzak.lessThan(min(duzlem(kay), m).mul(ara).sub(araPay)), float(1), float(0));
      engel.addAssign(uzak.mul(var_)); kac.addAssign(var_);
    }
    const out = float(1).toVar();
    If(kac.greaterThan(0), () => {
      const db = max(engel.div(kac), YAKIN), en = clamp(float(ALEV_ENI).mul(float(1).div(db).sub(float(1).div(m))).div(AC).mul(YUZ / 2), 1.3 * kat, 42 * kat * genis_).toVar(), top = float(0).toVar();
      for (let i = 0; i < taneler; i++) {
        const a = w.add(1.1 + i * 2.39996), kay = vec2(cos(a), sin(a).mul(1.35)).mul(en.mul(Math.sqrt((i + 0.5) / taneler))).toVar();
        top.addAssign((oku.sample(hucre.add(pay(kay)).div(vec2(3, 2))).level(0) as any).compare(derinlik(min(duzlem(kay), m.mul(1.6)).mul(bak_).sub(bakPay))).mul(1 / taneler));
      }
      out.assign(top);
    });
    return select(m.lessThan(YAKIN * 1.2), float(1), out);
  };

  // the flame itself: blue at the wick, white in the belly, orange where it ends (fener.py, burning)
  const N = 28, K = 24, konum = new Float32Array(N * K * 3), boyu = new Float32Array(N * K), kalin = new Float32Array(N * K), idx: number[] = [];
  const en = [[0, 0.0056], [0.07, 0.0064], [0.16, 0.0070], [0.30, 0.0068], [0.46, 0.0056], [0.62, 0.0039], [0.80, 0.0020], [0.93, 0.0008], [1, 0]] as const;
  const genis = (t: number): number => { let i = 0; while (i < en.length - 2 && en[i + 1]![0] < t) i++; const [a, b] = [en[i]!, en[i + 1]!]; const s = (t - a[0]) / (b[0] - a[0]); return a[1] + (b[1] - a[1]) * s; };
  for (let i = 0; i < N; i++) for (let k = 0; k < K; k++) {
    const t = i / (N - 1), a = 2 * Math.PI * k / K, w = 0.25 * genis(Math.max(t - 0.04, 0)) + 0.5 * genis(t) + 0.25 * genis(Math.min(t + 0.04, 1));
    konum.set([1.35 * 1.20 * w * Math.cos(a), 1.35 * (0.34 + 0.24 * Math.min(t / 0.3, 1)) * w * Math.sin(a), 0.074 + 1.35 * 0.035 * t], 3 * (i * K + k)); boyu[i * K + k] = t; kalin[i * K + k] = w / 0.0072;
    if (i < N - 1) { const b = i * K + k, c = i * K + (k + 1) % K; idx.push(b, c, c + K, b, c + K, b + K); }
  }
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(konum, 3)); g.setAttribute('boy', new BufferAttribute(boyu, 1)); g.setAttribute('kalin', new BufferAttribute(kalin, 1)); g.setIndex(idx); g.computeVertexNormals();
  const m = new NodeMaterial(), dunya = uniform(new Matrix4());
  m.fog = false; m.lights = false; m.side = DoubleSide;
  // it never stands quite still: its tip sways, and it is a little taller and a little shorter
  const b = attribute('boy', 'float') as any, ham = attribute('position', 'vec3') as any, uc_ = b.mul(b);
  const sal = vec3(sin(zaman.mul(3.7)).mul(0.6).add(sin(zaman.mul(8.3).add(1.3)).mul(0.4)), sin(zaman.mul(4.9).add(2.1)).mul(0.6).add(sin(zaman.mul(10.1)).mul(0.3)), 0).mul(uc_).mul(0.0028);
  m.positionNode = (dunya as any).mul(vec4(ham.x, ham.y, ham.z.sub(0.074).mul(sin(zaman.mul(2.3)).mul(0.05).add(sin(zaman.mul(6.1).add(0.7)).mul(0.03)).add(1)).add(0.074), 1).add(vec4(sal, 0))).xyz;
  m.fragmentNode = Fn(() => {
    // glowing soot is no lit skin: one sees as much light as there is flame behind the point, a white heart that runs out through yellow and orange; at the wick it burns blue and hardly shines
    const t = varying(b), yol = cameraPosition.sub(positionWorld).toVar(), dik = normalize(varying((dunya as any).mul(vec4(attribute('normal', 'vec3') as any, 0)).xyz)), nv = clamp(abs(dot(dik, normalize(yol))), 0, 1);
    const x = clamp(sqrt(float(1).sub(nv.mul(nv))).sub(0.25).div(0.75).add(float(1).sub(clamp(varying(attribute('kalin', 'float') as any), 0, 1)).mul(0.5)), 0, 1).toVar(), tam_ = guc.mul(4 * Math.PI / 5.1e-4).toVar();
    const parlak = tam_.mul(10).mul(exp(log(tam_.mul(16).add(1)).mul(pow(x, 0.62)).negate())).mul(exp(smoothstep(-0.09, 0.15, t).sub(1).mul(8)));
    const c = mix(mix(vec3(1.0, 0.66, 0.34), vec3(1.0, 0.52, 0.17), smoothstep(0.15, 0.55, x)), vec3(1.0, 0.27, 0.035), smoothstep(0.50, 1, x));
    return vec4(mix(vec3(0.16, 0.26, 0.95), c, smoothstep(0.0, 0.11, t)).mul(min(parlak, tavan)), log2(length(yol)));
  })();
  const alev = new Mesh(g, m), M = new Matrix4();
  alev.frustumCulled = false; alev.name = 'alev';
  void AdditiveBlending;

  return {
    yer, guc, renk, acik, acikSiste, golge, alev, kare, yanar, tavan, zemin,  // zemin: how high the ground lies under it, and how light it is
    /** Where it hangs or stands: its foot's place, turned as its three ways lie. */
    koy: (yeni: Matrix4): void => {
      M.copy(yeni); dunya.value.copy(M);
      yer.value.set(0, 0, ALEV).applyMatrix4(M);
      const e = M.elements;  // the world's directions as the lantern has them: its own three ways are the rows
      satir[0]!.value.set(e[0]!, e[1]!, e[2]!); satir[1]!.value.set(e[4]!, e[5]!, e[6]!); satir[2]!.value.set(e[8]!, e[9]!, e[10]!);
    },
    /** A flame behind glass hardly flickers; what is left is slow, and small. */
    yan: (watt: number, t: number): void => {
      const k = 1 + 0.035 * Math.sin(2.3 * t) + 0.025 * Math.sin(5.7 * t + 1.1) + 0.02 * Math.sin(11.3 * t + 0.4);
      zaman.value = t; yanar.value = watt > 0 ? k : 0; guc.value = watt * k / (4 * Math.PI) ** 2; alev.visible = watt > 0;
    },
    /** Something beside it has gone: its shadows are drawn anew; with places given only the views that look there, for what merely moves. */
    /** All of it has grown old, but nobody sees it now: one side after the other is drawn anew. */
    solsun: (): void => { for (const y of yuzler) y.once.x += 0.01; },
    eskit: (...nerede: Vector3[]): void => {
      if (!nerede.length) for (const y of yuzler) y.once.x = NaN;
      for (const q of nerede) { const d = q.clone().sub(yer.value).toArray(), eksen = d.reduce((en, v, i) => Math.abs(v) > Math.abs(d[en]!) ? i : en, 0); yuzler[2 * eksen + (d[eksen]! < 0 ? 1 : 0)]!.once.x += 0.01; }
    },
    /** Draws what stands round it, if it has moved: all of it when it has come from elsewhere, else the two views that are oldest; sec: chooses the things for one of the six views. */
    ciz: (cizer: WebGPURenderer, sec: (ad: string, sahne: Scene, kamera: PerspectiveCamera, boy: number) => void): boolean => {
      const { hepsi, sira } = yenilenecek(yuzler.map(({ once }) => once.distanceTo(yer.value)));
      for (const k of sira) yuzler[k]!.once.copy(yer.value);
      for (const [k, { once }] of yuzler.entries()) kaymis[k]!.subVectors(yer.value, once);
      if (!sira.length) return false;
      cizer.setRenderTarget(hedef);
      const kendiSiler = cizer.autoClear;
      for (const k of sira) {
        const { kamera, once } = yuzler[k]!;
        const eksen = k >> 1, ileri = E[eksen]!.clone().multiplyScalar(k & 1 ? -1 : 1), sag = E[eksen === 0 ? 1 : 0]!, ust = E[eksen === 2 ? 1 : 2]!;
        kamera.matrixWorld.makeBasis(sag, ust, ileri.negate()).setPosition(once); kamera.matrixWorldInverse.copy(kamera.matrixWorld).invert();
        sec('fener', cevresi, kamera, YUZ);
        hedef.viewport.set(k % 3 * YUZ, Math.floor(k / 3) * YUZ, YUZ, YUZ); hedef.scissor.set(k % 3 * YUZ, Math.floor(k / 3) * YUZ, YUZ, YUZ); hedef.scissorTest = true;
        cizer.autoClear = hepsi && k === sira[0];
        cizer.render(cevresi, kamera);
      }
      cizer.autoClear = kendiSiler;
      return true;
    },
  };
}
