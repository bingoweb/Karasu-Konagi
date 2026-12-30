// What stands and lies on the chapel path, and how each kind of it takes the light.
import { ayar } from '../goruntu/deneme.ts';
import { attribute, cos, sin, uniform, vec3 } from '../goruntu/tsl.ts';
import type { Bicim } from '../kiyi/esya.ts';
import { ORTAK, YERDE } from '../orman/bitki.ts';

const TAS: Bicim = { nemli: 0.55, sunger: true, esik: 1.5, ton: [ayar('taston', 1), ayar('taston', 1), ayar('taston', 1)] };
const MUM: Bicim = { nemli: 0, esik: 1, sarar: 0.25, ton: [ayar('mumr', 0.32), ayar('mumg', 0.28), ayar('mumb', 0.22)] };  // wax: the light goes a little way round it
const TAHTA: Bicim = { nemli: 0.6, esik: 1, ton: [ayar('tabutr', 1.15), ayar('tabutg', 1.12), ayar('tabutb', 0.98)] };
const ip = (ad: string, t: number): Bicim => ({ cift: true, esik: 1, sarar: 0.2, ton: [ayar(`${ad}r`, t), ayar(`${ad}g`, 0.95 * t), ayar(`${ad}b`, 0.86 * t)] }), IP = ip('ip', 1), YERDEKI = ip('yerip', 2.6);  // what has lain in the leaves for years has gone grey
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
  ...Object.fromEntries(Object.entries({ ...ORTAK, ...Object.fromEntries(YERDE) }).map(([ad, b]) => [ad, ad.startsWith('ot_') ? { ...b, ton: (b.ton ?? [1, 1, 1]).map((v, i) => v * [0.62, 0.52, 0.42][i]!) as Bicim['ton'] } : b])),
  // the bracken of this slope has died back: ten fronds of one photograph (araclar/sapel/egrelti.py)
  ...Object.fromEntries([0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((k) => [`kuruegr_${k}`, { tur: 'igne', kabuk: 'kuruegr', cift: true, esner: 0, ezilir: true, ardi: ARDI, kadar: 60, esik: 3, gecir: 0.35, ton: ([[0.70, 0.74, 0.76], [0.50, 0.55, 0.60], [0.82, 0.80, 0.74], [0.58, 0.66, 0.74], [0.42, 0.46, 0.52]][k % 5]!.map((t, i) => ayar(`egr${'rgb'[i]}`, 1).mul(t))) as unknown as [number, number, number] } satisfies Bicim])),
  ...Object.fromEntries([0, 1, 2, 3, 4, 5, 6].map((k) => [`dikmum_${k}`, { tur: 'igne', kabuk: 'dikmum', levha: 1024, cift: true, esner: 0, esik: 1, gecir: 0.1, sarar: 0.3, kadar: 30, ton: [ayar('dmr', 0.46), ayar('dmg', 0.45), ayar('dmb', 0.44)] } satisfies Bicim])),
  ...Object.fromEntries([1, 2, 3, 4, 5].map((k) => [`dtas_${k}`, TAS])),
  ...Object.fromEntries([1, 2, 3, 4].map((k) => [`mum_${k}`, MUM])), ...Object.fromEntries([1, 2, 3, 4, 5, 6, 7].map((k) => [`mumlar_${k}`, MUM])), ...Object.fromEntries([1, 2, 3, 4, 5, 6, 7].map((k) => [`ipler_${k}`, YERDEKI])),
  tabut: { ...TAHTA, metal: true }, tabut_kapak: { ...TAHTA, metal: true }, tabut_sirik: { ...TAHTA, nemli: 0.25, kuru: 0.72, ton: [ayar('sirr', 0.62), ayar('sirg', 0.50), ayar('sirb', 0.38)] }, tabut_bag: IP, havada_ip: { ...IP, kipirdar: salinir }, yolkok: { cift: true, nemli: 0.4, esik: 2 },
};
