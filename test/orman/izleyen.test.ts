// The one who comes after him: she is never seen to come, always a tree nearer, and never so near that he could touch her (docs/ODALAR.md, D2).
import { describe, expect, it } from 'vitest';
import { cizgiKur, ILK_METRE, SON_METRE } from '../../src/orman/gezi.ts';
import { ARDINDA, DURDUGU, GOZDEN_IRAK, izleyenKur } from '../../src/orman/izleyen.ts';

const N = 392, HER = 0.6, C: [number, number][] = Array.from({ length: N }, (_, i) => [0, -11.1 + i * HER]), T: [number, number][] = Array.from({ length: N }, () => [0, 1]), ADIM = 1 / 30, cizgi = cizgiKur(C, T, HER);
/** He walks the whole road and looks where he is told to: 1 ahead, −1 back. */
function yuru(bakar: (s: number) => number) {
  const I = izleyenKur(cizgi), gelis: { s: number; kacinci: number; aci: number; eski: number }[] = [];
  for (let s = ILK_METRE; s <= SON_METRE; s += 1.3 * ADIM) {
    const p = cizgi.yeri([s, 0]), eski = I.kacinci, by = bakar(s), g = I.simdi(ADIM, s, p.x, p.y, 0, by);
    if (g) gelis.push({ s, kacinci: I.kacinci, aci: (g.y - p.y) * by / Math.hypot(g.x - p.x, g.y - p.y), eski });
  }
  return { I, gelis };
}

describe('the one who comes after him', () => {
  it('stands a tree nearer each time, and in the road behind him at the end', () => {
    const { I, gelis } = yuru(() => 1); expect(gelis.map((g) => g.kacinci)).toEqual(DURDUGU.map((_, i) => i)); expect(I.kacinci).toBe(DURDUGU.length - 1);
    for (const g of gelis) { expect(g.s - DURDUGU[g.kacinci]![0]).toBeGreaterThanOrEqual(ARDINDA); expect(g.aci).toBeLessThan(0.2); }
  });
  it('is not there yet when he looks back at the beginning', () => { expect(yuru(() => 1).gelis[0]!.s).toBeGreaterThan(DURDUGU[0]![0] + ARDINDA); expect(yuru((s) => (s < 38 ? 1 : -1)).I.kacinci).toBe(-1); });
  it('never moves as long as he looks back', () => { const { I } = yuru((s) => (s < 43 ? 1 : -1)); expect(I.kacinci).toBe(0); });
  it('moves only once he has looked elsewhere for a moment', () => {
    const { gelis } = yuru((s) => (s > 45 && s < 60 ? -1 : 1)), ilk = gelis.find((g) => g.s > 45)!; expect(ilk.s).toBeGreaterThan(60 + GOZDEN_IRAK * 1.3 - 0.1); expect(ilk.kacinci).toBeGreaterThan(gelis[0]!.kacinci);
  });
  it('cannot be walked through', () => { const { I } = yuru(() => 1), p = cizgi.yeri(DURDUGU.at(-1)!); expect(I.uzak(p.x, p.y)).toBeLessThan(0); expect(I.uzak(p.x, p.y + 1)).toBeCloseTo(0.6); expect(izleyenKur(cizgi).uzak(p.x, p.y)).toBe(Infinity); });
});
