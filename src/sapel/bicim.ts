// What stands and lies on the chapel path, and how each kind of it takes the light.
import { ayar } from '../goruntu/deneme.ts';
import { attribute, cos, float, sin, smoothstep, uniform, vec3 } from '../goruntu/tsl.ts';
import { Vector4 } from 'three/webgpu';
import type { Bicim } from '../kiyi/esya.ts';
import { ORTAK, YERDE } from '../orman/bitki.ts';

/** Where on the stones a coffin stands now (its middle, and which way it lies): under it the stone is dark and damp. */
export const YUKTE = Array.from({ length: 7 }, () => uniform(new Vector4(4000, 4000, 1, 0)));
const BASIK = ayar('basik', 0.8);
const yukAlti = (p: any, duz: any): any => YUKTE.reduce((a: any, y: any) => {
  const d = p.xy.sub(y.xy), u = d.x.mul(y.z).add(d.y.mul(y.w)).abs(), k = d.x.mul(y.w).sub(d.y.mul(y.z)).abs();
  return a.mul(smoothstep(1.35, 0.85, u).mul(smoothstep(0.62, 0.22, k)).mul(smoothstep(0.25, 0.7, duz.z)).mul(BASIK).oneMinus());
}, float(1));
const TAS: Bicim = { ustunde: yukAlti, nemli: 0.55, sunger: true, yosunlu: [0.8, 0.34], esik: 1.5, sarar: 0.25, ton: [ayar('taston', 1), ayar('taston', 1), ayar('taston', 1)] };
const MUM: Bicim = { ustunde: yukAlti, nemli: 0, esik: 1, sarar: 0.3, kuru: 0.5, ton: [ayar('mumr', 0.34), ayar('mumg', 0.32), ayar('mumb', 0.29)] };  // wax: the light goes a little way round it
const TAHTA: Bicim = { nemli: 0.6, kuru: 0.58, esik: 1, ton: [ayar('tabutr', 1.9), ayar('tabutg', 1.95), ayar('tabutb', 1.95)] };
const ip = (ad: string, t: number): Bicim => ({ cift: true, duzgun: 0.92, esik: 1, sarar: 0.2, kuru: 0.92, ton: [ayar(`${ad}r`, t), ayar(`${ad}g`, 0.95 * t), ayar(`${ad}b`, 0.86 * t)] }), YERDEKI = ip('yerip', 1.5);  // what has lain in the leaves for years has gone grey
const ARDI = ayar('sapelardi', 8);  // here the fog stands behind the bracken only far off
/** The hour by which the loose ends stir, and how much they do. */
export const salinan = { saat: uniform(0), ne: uniform(1) };
/** Slowly, as if it hung in still water: the knot holds, the further out the wider, and one wave after another runs to its end (araclar/sapel/ip_ucu.py). */
const salinir = (): any => {
  const o = attribute('orta', 'vec4') as any, t = salinan.saat, w = o.x.mul(o.x).mul(salinan.ne);
  return vec3(sin(t.mul(0.61).add(o.y).sub(o.x.mul(2.6))).mul(0.055), cos(t.mul(0.47).add(o.y.mul(1.7)).sub(o.x.mul(2.1))).mul(0.055), sin(t.mul(0.83).add(o.y.mul(2.3)).sub(o.x.mul(3.1))).mul(0.030)).mul(w);
};
/** The coffins: what is there, or not, as one. */
export const TABUT = ['tabut', 'tabut_kapak', 'tabut_sirik', 'tabut_bag'] as const;
export const BICIMLER: Record<string, Bicim> = {
  ...Object.fromEntries(Object.entries({ ...ORTAK, ...Object.fromEntries(YERDE) }).map(([ad, b]) => [ad, ad.startsWith('ot_') ? { ...b, ton: (b.ton ?? [1, 1, 1]).map((v, i) => v * [0.27, 0.26, 0.24][i]!) as Bicim['ton'] } : b])),
  // the bracken of this slope has died back: ten fronds of one photograph (araclar/sapel/egrelti.py)
  ...Object.fromEntries([0, 1, 2, 3, 4, 5].map((k) => [`guzyaprak_${k}`, { tur: 'igne', kabuk: 'guzyaprak', cift: true, esner: 0, kadar: 40, esik: 2, golgesiz: true, gecir: 0.15, ton: ([[0.17, 0.25, 0.33], [0.12, 0.17, 0.22], [0.25, 0.34, 0.40], [0.09, 0.13, 0.18], [0.14, 0.20, 0.24], [0.21, 0.31, 0.42]][k]!.map((t, i) => ayar(`yap${'rgb'[i]}`, 1).mul(t))) as unknown as [number, number, number] } satisfies Bicim])),
  ...Object.fromEntries([0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((k) => [`kuruegr_${k}`, { tur: 'igne', kabuk: 'kuruegr', cift: true, esner: 0, ezilir: true, ardi: ARDI, kadar: 125, esik: 3, gecir: 0.35, ton: ([[0.70, 0.74, 0.76], [0.50, 0.55, 0.60], [0.82, 0.80, 0.74], [0.58, 0.66, 0.74], [0.42, 0.46, 0.52]][k % 5]!.map((t, i) => ayar(`egr${'rgb'[i]}`, 1).mul(t))) as unknown as [number, number, number] } satisfies Bicim])),
  ...Object.fromEntries([0, 1, 2, 3, 4, 5, 6].map((k) => [`dikmum_${k}`, { tur: 'igne', kabuk: 'dikmum', levha: 1024, cift: true, esner: 0, esik: 1, gecir: 0.22, sarar: 0.35, kuru: 0.45, kadar: 30, ton: [ayar('dmr', 0.25), ayar('dmg', 0.235), ayar('dmb', 0.215)] } satisfies Bicim])),
  ...Object.fromEntries([1, 2, 3, 4, 5].map((k) => [`dtas_${k}`, TAS])),
  ...Object.fromEntries([1, 2, 3, 4].map((k) => [`mum_${k}`, MUM])), ...Object.fromEntries([1, 2, 3, 4, 5, 6, 7].map((k) => [`mumlar_${k}`, k === 1 ? MUM : { ...MUM, ton: [0.17, 0.155, 0.13] } satisfies Bicim])), ...Object.fromEntries([1, 2, 3, 4, 5, 6, 7].map((k) => [`ipler_${k}`, k === 7 ? { ...ip('yerip7', 0.17), kuru: 0.6, duzgun: 1 } satisfies Bicim : YERDEKI])),
  tabut: { ...TAHTA, metal: true, tahtali: 'govde' }, tabut_kapak: { ...TAHTA, metal: true, kuru: 0.24, tahtali: 'kapak', ton: [ayar('kapakr', 2.9), ayar('kapakg', 2.95), ayar('kapakb', 2.95)] }, tabut_sirik: { ...TAHTA, nemli: 0.25, kuru: 0.72, ton: [ayar('sirr', 0.62), ayar('sirg', 0.50), ayar('sirb', 0.38)] }, tabut_bag: { ...ip('bag', 0.20), kuru: 0.55, duzgun: 1, enaz: 0.25 }, havada_ip: { ...ip('bag', 0.20), kuru: 0.55, duzgun: 1, enaz: 0.3, kipirdar: salinir }, yolkok: { cift: true, nemli: 0.9, esik: 1, kuru: 0.5, ton: [ayar('kokr', 0.46), ayar('kokg', 0.40), ayar('kokb', 0.34)] },
};
