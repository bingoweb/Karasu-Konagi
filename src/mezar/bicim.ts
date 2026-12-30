// What stands and lies in the graveyard, and how each kind of it takes the light.
import { float } from 'three/tsl';
import { ayar } from '../goruntu/deneme.ts';
import type { Bicim } from '../kiyi/esya.ts';
import { ORTAK, YERDE } from '../orman/bitki.ts';
import { kalkis } from './ip.ts';

const IP: Bicim = { tur: 'igne', kabuk: 'oluip', cift: true, gecir: 0.02, ton: [ayar('ipr', 0.21), ayar('ipg', 0.033), ayar('ipb', 0.038)], esik: 1 };  // the photographed rope once more, dyed: wool that has hung in the wet for forty years
const YERDEKIIP: Bicim = { ...IP, gecir: 0, ton: [ayar('ipyr', 0.074), ayar('ipyg', 0.016), ayar('ipyb', 0.016)] };  // it has fallen into wet earth
const KESEK: Bicim = { nemli: 0.1, esik: 2, ton: [ayar('kesekton', 1), ayar('kesekton', 1), ayar('kesekton', 1)] }, TAS: Bicim = { nemli: 0.6, esik: 2 }, KOKLER: Bicim = { cift: true, nemli: 0.4, esik: 2 };
const SERPME: Bicim = { ...YERDE.find(([ad]) => ad === 'serpme_0')![1], golgesiz: false, esik: 1.5, nemli: 0.45 };  // without its shadow a leaf is a print on the ground
const TUZ: Bicim = { tur: 'duz', renk: [0.29, 0.262, 0.215], puruz: 0.32, f0: 0.045, esik: 1.2, taneli: true, kesik: true, golgede: 1 };  // broken rock salt, a little earth on it
const ESKITUZ: Bicim = { ...TUZ, renk: [0.105, 0.098, 0.085], puruz: 0.7 }, KILKOK: Bicim = { tur: 'duz', renk: [0.050, 0.034, 0.021], puruz: 0.75, f0: 0.03, cift: true, esik: 2 };
const ILKTUZ: Bicim = { ...ESKITUZ, renk: [0.044, 0.040, 0.034] }, ILKKOK: Bicim = { ...KILKOK, renk: [0.017, 0.011, 0.007] };  // by the first graves forty years of rain have greyed the salt, and the roots are wet
export const BICIMLER: Record<string, Bicim> = {
  ...ORTAK,
  ...Object.fromEntries(YERDE.filter(([ad]) => ad.startsWith('ot_') || ad.startsWith('cim_'))),
  ...Object.fromEntries(Array.from({ length: 40 }, (_, k) => [`serpme_${k}`, SERPME])),
  ...Object.fromEntries([0, 1, 2, 3, 4, 5, 6, 7].map((k) => [`ip_${k}`, { ...IP, kipirdar: kalkis }])),
  ...Object.fromEntries([0, 1, 2, 3, 4, 5, 6, 7].map((k) => [`ipk_${k}`, YERDEKIIP])), ...Object.fromEntries([0, 2, 4].map((k) => [`cukurkesek_${k}`, { ...KESEK, gibi: `kesek_${k}`, kuru: float(0.8), ton: [ayar('cukurkesek', 0.3), ayar('cukurkesek', 0.3).mul(0.86), ayar('cukurkesek', 0.3).mul(0.74)] }])), ...Object.fromEntries([0, 2, 4].map((k) => [`kapakkesek_${k}`, { ...KESEK, enaz: 1.4, gibi: `kesek_${k}`, kuru: float(0.94), ton: [ayar('tazekesek', 0.55), ayar('tazekesek', 0.55), ayar('tazekesek', 0.55)] }])),
  ipy_0: YERDEKIIP, kapakserpme_0: { ...SERPME, nemli: 0.12, esik: 1 },
  ...Object.fromEntries(Array.from({ length: 40 }, (_, k) => [`tuz_${k}`, k === 0 ? TUZ : k < 9 ? ILKTUZ : ESKITUZ])),
  ...Object.fromEntries([1, 2, 3, 4, 5, 6, 7, 8, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40].map((k) => [`kilkok_${k}`, k < 9 ? ILKKOK : KILKOK])),
  kurek: { nemli: 0.3, esik: 1, metal: true, ton: [ayar('kurekton', 1.3), ayar('kurekton', 1.3), ayar('kurekton', 1.3)] }, fener_ipi: { cift: true, nemli: 0.3, esik: 1 },
  kesek_0: KESEK, kesek_2: KESEK, kesek_4: KESEK, tas_0: { ...TAS, ton: [1.35, 1.4, 1.45] }, tas_1: { ...TAS, ton: [0.46, 0.60, 0.72] }, tas_2: { ...TAS, ton: [2.3, 3.0, 3.7] }, tas_3: { ...TAS, ton: [0.66, 1.0, 1.2] }, kok_0: KOKLER, kok_1: KOKLER, kok_2: KOKLER,
};
