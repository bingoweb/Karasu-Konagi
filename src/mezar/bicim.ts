// What stands and lies in the graveyard, and how each kind of it takes the light.
import { ayar } from '../goruntu/deneme.ts';
import type { Bicim } from '../kiyi/esya.ts';
import { ORTAK, YERDE } from '../orman/bitki.ts';

const IP: Bicim = { tur: 'igne', kabuk: 'oluip', cift: true, gecir: 0.02, ton: [ayar('ipr', 0.21), ayar('ipg', 0.033), ayar('ipb', 0.038)], esik: 1 };  // the photographed rope once more, dyed: wool that has hung in the wet for forty years
const KESEK: Bicim = { nemli: 0.1, esik: 2, ton: [ayar('kesekton', 1), ayar('kesekton', 1), ayar('kesekton', 1)] }, TAS: Bicim = { nemli: 0.6, esik: 2 }, KOKLER: Bicim = { cift: true, nemli: 0.4, esik: 2 };
const SERPME: Bicim = YERDE.find(([ad]) => ad === 'serpme_0')![1];
const TUZ: Bicim = { tur: 'duz', renk: [0.29, 0.262, 0.215], puruz: 0.32, f0: 0.045, esik: 1.2, taneli: true };  // broken rock salt, a little earth on it
const ESKITUZ: Bicim = { ...TUZ, renk: [0.105, 0.098, 0.085], puruz: 0.7 }, KILKOK: Bicim = { tur: 'duz', renk: [0.050, 0.034, 0.021], puruz: 0.75, f0: 0.03, cift: true, esik: 2 };
const TAHTA: Bicim = { nemli: 0.5, esik: 1, ton: [ayar('tahtaton', 1.9).mul(1.15), ayar('tahtaton', 1.9).mul(0.96), ayar('tahtaton', 1.9).mul(0.74)] };
export const BICIMLER: Record<string, Bicim> = {
  ...ORTAK,
  ...Object.fromEntries(YERDE.filter(([ad]) => ad.startsWith('ot_') || ad.startsWith('cim_'))),
  ...Object.fromEntries(Array.from({ length: 40 }, (_, k) => [`serpme_${k}`, SERPME])),
  ...Object.fromEntries([0, 1, 2, 3, 4, 5, 6, 7].map((k) => [`ip_${k}`, IP])),
  ...Object.fromEntries(Array.from({ length: 40 }, (_, k) => [`tuz_${k}`, k ? ESKITUZ : TUZ])),
  ...Object.fromEntries(Array.from({ length: 10 }, (_, k) => [`kilkok_${k + 31}`, KILKOK])),
  tahta_a: TAHTA, tahta_b: TAHTA, kurek: { nemli: 0.3, esik: 1, metal: true, ton: [ayar('kurekton', 1.3), ayar('kurekton', 1.3), ayar('kurekton', 1.3)] }, fener_ipi: { cift: true, nemli: 0.3, esik: 1 },
  kesek_0: KESEK, kesek_2: KESEK, kesek_4: KESEK, tas_0: { ...TAS, ton: [1.35, 1.4, 1.45] }, tas_1: { ...TAS, ton: [0.62, 0.64, 0.68] }, tas_2: { ...TAS, ton: [3.4, 3.7, 4.1] }, tas_3: { ...TAS, ton: [0.95, 1.07, 1.15] }, kok_0: KOKLER, kok_1: KOKLER, kok_2: KOKLER,
};
