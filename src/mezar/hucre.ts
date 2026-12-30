// The dead rooms behind the graves: eight cells in a row, a small window each. They are dark; in the fourth, counted from the corner of the house, a candle burns on the sill.
import { BufferAttribute, BufferGeometry, Mesh, NodeMaterial } from 'three/webgpu';
import { ayar } from '../goruntu/deneme.ts';
import { Fn, attribute, cameraPosition, dot, float, max, mix, normalize, positionWorld, sin, smoothstep, uniform, varying, vec3, vec4 } from '../goruntu/tsl.ts';

type Uc = readonly [number, number, number];
export interface HucreIsi { isik: any; kutu: (i: number, p: any, n: any, m: number) => any; evde: (n: any) => any; at: readonly [number, number]; don: readonly [number, number]; saat: any; tas: number; tahta: number; metre: readonly number[] }

const YER = 6.6, SOL = 12.5, HUCRE = 2.375, DIP = 5.9, ICI = 0.5, MUMDA = ayar('mumda', 6), KOR = ayar('mumkor', 60);  // metres, as the house stands; what the candle gives; how bright its flame is
const PENCERE = { en: 0.4, alt: 1.9, ust: 2.4 }, YANAN = 4, orta = (k: number): number => SOL + (k + 0.5) * HUCRE;
const MUM: Uc = [orta(YANAN) + 0.05, 0.30, YER + PENCERE.alt + 0.125];

/** `yanar`: whether the candle burns. */
export function hucreKur({ isik, kutu, evde, at, don: [ca, sa], saat, tas, tahta, metre }: HucreIsi): { nesneler: Mesh[]; yanar: { value: number }; mum: Uc } {
  const DUVAR = at[1];  // from the shore's turned frame to the house's own y
  const kiyida = (x: number, y: number, z: number): Uc => { const X = x - at[0], Y = y - at[1]; return [X * ca - Y * sa, X * sa + Y * ca, z]; };
  const orgu = (ad: string, m: NodeMaterial): { yuz: (a: Uc, u: Uc, v: Uc, n: Uc, yanar: number) => void; bitir: () => Mesh } => {
    const yer: number[] = [], yon: number[] = [], sira: number[] = [];
    return {
      yuz: (a, u, v, n, yanar) => { const b = yer.length / 3; for (const [i, j] of [[0, 0], [1, 0], [1, 1], [0, 1]] as const) { yer.push(...kiyida(a[0] + u[0] * i + v[0] * j, a[1] + u[1] * i + v[1] * j, a[2] + u[2] * i + v[2] * j)); yon.push(n[0] * ca - n[1] * sa, n[0] * sa + n[1] * ca, n[2], yanar); } sira.push(b, b + 1, b + 2, b, b + 2, b + 3); },
      bitir: () => { const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(yer), 3)); g.setAttribute('yon', new BufferAttribute(new Float32Array(yon), 4)); g.setIndex(sira); const o = new Mesh(g, m); o.name = ad; o.frustumCulled = false; return o; },
    };
  };
  const yuzey = (): NodeMaterial => { const m = new NodeMaterial(); m.fog = false; m.lights = false; m.side = 2; return m; };
  const yon = (): any => varying(attribute('yon', 'vec4') as any).toVar(), mum = vec3(...kiyida(...MUM)), yanar = uniform(1), titrer = sin(saat.mul(7.1)).mul(0.06).add(sin(saat.mul(11.3).add(sin(saat.mul(1.7)).mul(2))).mul(0.07)).add(0.90).mul(yanar);  // it leans in the draught, it never flashes
  const SARI = vec3(1, 0.47, 0.145);

  /** The mist stays out of doors: what is seen through a window has only the mist before the wall in front of it. */
  const disi = (p: any): any => { const g = evde(cameraPosition).y.add(DUVAR), q = evde(p).y.add(DUVAR); return isik.uzaklik(mix(cameraPosition, p, float(ICI - 0.35).sub(g).div(q.sub(g)).clamp(0, 1))); };
  const oda = yuzey(), kasa = yuzey(), alev = yuzey(), govde = yuzey();
  oda.fragmentNode = isik.cikti(Fn(() => {
    const p = positionWorld.toVar(), e = yon(), q = evde(p).toVar(), s = kutu(tas, q, evde(e.xyz), metre[tas]!), d = mum.sub(p).toVar(), d2 = dot(d, d).toVar(), dik = max(dot(e.xyz, d.div(d2.sqrt())), 0);
    const renk = s.renk.mul(vec3(0.40, 0.37, 0.33)).mul(smoothstep(0.06, 0.55, s.boy).mul(0.8).add(0.2));
    return vec4(renk.mul(SARI).mul(MUMDA).mul(titrer).mul(dik.div(d2.add(0.10)).add(0.05)).mul(e.w), disi(p));
  })());
  kasa.fragmentNode = isik.cikti(Fn(() => {
    const p = positionWorld.toVar(), e = yon(), s = kutu(tahta, evde(p), evde(e.xyz), metre[tahta] ?? 1);
    return isik.yere({ p, n: normalize(e.xyz.add(vec3(s.egim).mul(0.6))), duz: e.xyz, renk: s.renk.mul(vec3(0.42, 0.40, 0.37)).mul(s.boy.mul(0.6).add(0.4)), puruz: s.mat.clamp(0.4, 1), f0: vec3(0.03), gok: float(0.45), ay: float(1) }, [0.4, 0.4]);
  })());
  alev.fragmentNode = isik.cikti(Fn(() => { const p = positionWorld.toVar(), h = smoothstep(mum.z.sub(0.02), mum.z.add(0.022), p.z); return vec4(mix(vec3(0.75, 0.36, 0.12), vec3(1, 0.62, 0.26), h).mul(KOR).mul(titrer), disi(p)); })());
  govde.fragmentNode = isik.cikti(Fn(() => { const p = positionWorld.toVar(); return vec4(vec3(0.62, 0.34, 0.13).mul(MUMDA).mul(titrer).mul(smoothstep(-0.10, 0, p.z.sub(mum.z)).mul(2.4).add(0.25)), disi(p)); })());

  const odalar = orgu('hucreler', oda), kasalar = orgu('hucre_kasalari', kasa), alevi = orgu('hucre_alevi', alev), govdesi = orgu('hucre_mumu', govde), T = YER + 0.02, U = YER + 3.2, B = U - T;
  for (let k = 0; k < 8; k++) {
    const x0 = SOL + k * HUCRE + 0.06, x1 = SOL + (k + 1) * HUCRE - 0.06, w = k === YANAN ? 1 : 0, D = DIP - ICI, m = orta(k), h = PENCERE.en / 2, alt = YER + PENCERE.alt, bo = PENCERE.ust - PENCERE.alt;
    odalar.yuz([x0, DIP, T], [x1 - x0, 0, 0], [0, 0, B], [0, -1, 0], w); odalar.yuz([x0, ICI, T], [0, D, 0], [0, 0, B], [1, 0, 0], w); odalar.yuz([x1, ICI, T], [0, D, 0], [0, 0, B], [-1, 0, 0], w);
    odalar.yuz([x0, ICI, T], [x1 - x0, 0, 0], [0, D, 0], [0, 0, 1], w); odalar.yuz([x0, ICI, U], [x1 - x0, 0, 0], [0, D, 0], [0, 0, -1], w);
    if (w) {  // the reveal of its window, which the flame lights from close by
      const y = 0.19, i = 0.006, d = ICI - y;
      odalar.yuz([m - h + i, y, alt], [0, d, 0], [0, 0, bo], [1, 0, 0], 1); odalar.yuz([m + h - i, y, alt], [0, d, 0], [0, 0, bo], [-1, 0, 0], 1); odalar.yuz([m - h, y, alt + i], [h * 2, 0, 0], [0, d, 0], [0, 0, 1], 1); odalar.yuz([m - h, y, alt + bo - i], [h * 2, 0, 0], [0, d, 0], [0, 0, -1], 1);
    }
    // the frame: four boards and a cross, each a closed bar
    for (const [a, b, c, e] of [[-0.215, -0.165, -0.26, 0.26], [0.165, 0.215, -0.26, 0.26], [-0.2, 0.2, 0.205, 0.26], [-0.2, 0.2, -0.26, -0.205], [-0.013, 0.013, -0.24, 0.24], [-0.18, 0.18, 0.028, 0.054]] as const) {
      const X = m + a, Z = alt + bo / 2 + c, en = b - a, boy = e - c;
      for (const [y, n] of [[0.13, -1], [0.17, 1]] as const) kasalar.yuz([X, y, Z], [en, 0, 0], [0, 0, boy], [0, n, 0], 0);
      for (const [x, n] of [[X, -1], [X + en, 1]] as const) kasalar.yuz([x, 0.13, Z], [0, 0.04, 0], [0, 0, boy], [n, 0, 0], 0);
      for (const [z, n] of [[Z, -1], [Z + boy, 1]] as const) kasalar.yuz([X, 0.13, z], [en, 0, 0], [0, 0.04, 0], [0, 0, n], 0);
    }
  }
  const donel = (o: typeof odalar, kesit: readonly (readonly [number, number])[]): void => { for (let i = 0; i + 1 < kesit.length; i++) for (let j = 0; j < 8; j++) { const a = j * Math.PI / 4, b = a + Math.PI / 4, [r, z] = kesit[i]!, [r2, z2] = kesit[i + 1]!, c = Math.max(r, r2), P: Uc = [MUM[0] + Math.cos(a) * c, MUM[1] + Math.sin(a) * c, MUM[2] + z]; o.yuz(P, [(Math.cos(b) - Math.cos(a)) * c, (Math.sin(b) - Math.sin(a)) * c, 0], [0, 0, z2 - z], [Math.cos(a), Math.sin(a), 0], 1); } };
  donel(alevi, [[0.004, -0.018], [0.008, -0.006], [0.0075, 0.006], [0.005, 0.016], [0.002, 0.028]]); donel(govdesi, [[0.013, -0.125], [0.013, -0.028]]);
  return { nesneler: [odalar.bitir(), kasalar.bitir(), alevi.bitir(), govdesi.bitir()], yanar, mum: kiyida(...MUM) };
}
