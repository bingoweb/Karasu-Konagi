// Whoever walks against something he cannot see in the fog is led round it, and nobody is moved who does not wish to go (docs/ODALAR.md, D1).
import { describe, expect, test } from 'vitest';
import { bedenKur } from '../../src/kiyi/beden.ts';
import { dolasKur, DURUR, kalir, ORMANDA, uzakliktanDunya } from '../../src/kiyi/duvar.ts';
import { DURAKLAR, ILK_METRE } from '../../src/orman/gezi.ts';

// two rows of shoes with a gap in the middle, too close to one another to step between them
const TANE = [1, 1.8].flatMap((y, k) => Array.from({ length: 17 }, (_, i) => [-3.6 + 0.45 * i + 0.2 * k, y] as const)).filter(([x]) => Math.abs(x) > 0.8);
const uzak = (x: number, y: number): number => Math.min(...TANE.map(([a, b]) => Math.hypot(x - a, y - b) - 0.1));

/** Walks from a place toward y = son; gives back how long it took (20: he never came), and how near he came to anything. */
function yuru(x: number, y: number, son: number, sapma: number, yardim: boolean) {
  const durum = { ileri: 0, yan: 0, egil: false, hizli: false }, dunya = uzakliktanDunya(() => 0, uzak);
  const b = bedenKur(dunya, { x, y, z: 0 }, (son > y ? 0 : Math.PI) + sapma, 0, { durum, bakisAl: () => ({ x: 0, y: 0 }) }, () => false, yardim ? dolasKur(dunya, () => true) : undefined), k = b.govde.konum;
  let t = 0, enaz = Infinity; b.simdi(0); durum.ileri = 1;
  while (t < 20 && (son > y ? k.y < son : k.y > son)) { t += 1 / 30; b.simdi(t); enaz = Math.min(enaz, uzak(k.x, k.y)); }
  return { t, enaz };
}
const GELIS = [[-0.5, 3.2], [3.4, -0.4]].flatMap(([y, son]) => [-3.3, -2.2, -1.35, 0.1, 1.2, 2.6].flatMap((x) => [-0.4, -0.1, 0, 0.25].map((s) => [x, y!, son!, s] as const)));

describe('what he does not see in the fog', () => {
  test('holds him for ever when nobody leads him', () => { expect(GELIS.some((g) => yuru(...g, false).t >= 20)).toBe(true); });
  test('is gone round from wherever he comes, and never trodden on', () => {
    for (const g of GELIS) { const { t, enaz } = yuru(...g, true); expect(t, g.join(' ')).toBeLessThan(16); expect(enaz, g.join(' ')).toBeGreaterThan(0.2); }
  });
  test('moves nobody who stands still, and nobody outside the fog', () => {
    const dunya = uzakliktanDunya(() => 0, uzak), siste = dolasKur(dunya, () => true), acikta = dolasKur(dunya, () => false);
    for (let i = 0; i < 90; i++) { expect(siste(-2.2, 0.65, 0, 0, 0, 1 / 30)).toBeNull(); expect(acikta(-2.2, 0.65, 0, 1, 0, 1 / 30)).toBeNull(); }
  });
  test('lets him go his own way as soon as he wishes to go elsewhere', () => {
    const d = dolasKur(uzakliktanDunya(() => 0, uzak), () => true); let yol = null; for (let i = 0; i < 20; i++) yol = d(-2.2, 0.65, 0, 1, 0, 1 / 30);
    expect(yol).not.toBeNull(); expect(d(-2.2, 0.65, 0, -1, 0.6, 1 / 30)).toBeNull();
  });
});

describe('the fog that sinks', () => {
  test('sinks behind him and stays before the wood', () => {
    expect(kalir(0, 2)).toBe(0); expect(kalir(0, DURUR[0])).toBe(0); expect(kalir(0, DURUR[1])).toBe(1); expect(kalir(0, 9)).toBe(1); expect(kalir(1, 2)).toBe(1); expect(kalir(0.4, 2)).toBeCloseTo(0.4);
    for (let y = 3; y < 8; y += 0.1) expect(kalir(0.2, y + 0.1)).toBeGreaterThanOrEqual(kalir(0.2, y));
  });
  test('hides the lantern that really stands first on the road', () => { const [s] = DURAKLAR[0]!.fener; expect(ORMANDA[1]).toBeCloseTo(s - 11.1, 1); expect(s).toBeGreaterThan(ILK_METRE); });
});
