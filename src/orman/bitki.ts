// What grows and lies in the wood, on the road and behind the house alike: how each kind of it takes the light.
import { ayar } from '../goruntu/deneme.ts';
import { BICIM } from '../kiyi/bicim.ts';
import type { Bicim } from '../kiyi/esya.ts';

type Uc = [number, number, number];
export const YAKINDA = 45;  // metres: as far as the trees stand there in the flesh; beyond them their pictures
export const GOVDEDE = ayar('govdeardi', 5);  // how much of the bright fog behind them shines through thin leaves, through thin rags
const OTTA = ayar('otardi', 13), EGRELTIDE = ayar('egreltiardi', 18);
const agac = (kabuk: string, gecis: [number, number], ton: Uc): [Bicim, Bicim] => [{ tur: 'govde', kabuk, gecis, ton, ardi: GOVDEDE, esner: 0.0006, kadar: YAKINDA, esik: 3 }, { tur: 'igne', kabuk, cift: true, esner: 0.0006, kadar: YAKINDA, esik: 3 }];
const AGAC = { cam_a: agac('cam', [1.47, 2.0], [0.8, 0.8, 0.8]), cam_b: agac('cam', [1.25, 1.7], [0.8, 0.8, 0.8]), cam_c: agac('cam', [1.73, 2.39], [0.8, 0.8, 0.8]), goknar_a: agac('goknar', [1.46, 2.0], [0.8, 0.8, 0.8]), goknar_c: agac('goknar', [1.47, 2.48], [0.8, 0.8, 0.8]) };
/** What grows and lies on the ground: every family is cut out of one sheet of photographs (araclar: ot_ham.py). */
const otlar = (aile: string, kac: number, b: Bicim): [string, Bicim][] => Array.from({ length: kac }, (_, k) => [`${aile}_${k}`, { tur: 'igne', kabuk: aile, cift: true, esner: 0, ezilir: aile === 'ot' || aile === 'cim' || aile === 'cali', ...(aile === 'ot' || aile === 'cim' || aile === 'cali' ? { ardi: OTTA } : {}), ...b }]);
export const YERDE = [...otlar('ot', 9, { kart: 'ot', kadar: 34, esik: 7, gecir: 0.45, ton: [0.54, 0.47, 0.50] }), ...otlar('cim', 6, { golgesiz: true, levha: 1024, kadar: 16, esik: 6, gecir: 0.3, ton: [0.60, 0.49, 0.46] }), ...otlar('cali', 4, { kart: 'cali', kadar: 34, esik: 7, ton: [0.6, 0.6, 0.6] }), ...otlar('yosun', 4, { golgesiz: true, levha: 1024, kadar: 14, esik: 6, gecir: 0.2, ton: [0.42, 0.40, 0.36] }),
  ...otlar('dalcik', 6, { golgesiz: true, kadar: 14, levha: 1024, cift: false, gecir: 0, ton: [0.42, 0.40, 0.38] }), ...otlar('ince', 3, { kadar: 20, levha: 1024, cift: false, gecir: 0, ton: [0.5, 0.48, 0.46] }), ...otlar('kok', 2, { cift: false, gecir: 0, ton: [0.6, 0.58, 0.55] }), ...otlar('devrik', 1, { cift: false, gecir: 0, ton: [0.55, 0.53, 0.5] }), ...otlar('serpme', 10, { golgesiz: true, levha: 1024, esik: 4, gecir: 0.12, ton: [0.36, 0.33, 0.30] }), ...otlar('kabukcuk', 3, { kadar: 12, golgesiz: true, levha: 1024, cift: false, gecir: 0, ton: [0.45, 0.43, 0.41] })];
/** Ferns, lanterns and trees. */
export const ORTAK: Record<string, Bicim> = { ...Object.fromEntries(Object.entries(BICIM).filter(([ad]) => ad.startsWith('egrelti_') || ad.startsWith('fener')).map(([ad, b]) => [ad, ad.startsWith('egrelti_') ? { ...b, kart: 'egrelti', ardi: EGRELTIDE, esik: 2, ton: (b.ton ?? [1, 1, 1]).map((v, i) => v * [0.72, 0.84, 0.98][i]!) as Uc } : b])), ...Object.fromEntries(Object.entries(AGAC).flatMap(([ad, [govde, igne]]) => [[`${ad}_govde`, govde], [`${ad}_igne`, igne]])) };
