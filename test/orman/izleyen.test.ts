// The one who comes after him: she is never seen to come, always a tree nearer, and never so near that he could touch her (docs/ODALAR.md, D2).
import { describe, expect, it } from 'vitest';
import { cizgiKur, ILK_METRE, SON_METRE, YANI } from '../../src/orman/gezi.ts';
import { DIKILENLER } from '../../src/orman/dikilenler.ts';
import { ARDINDA, donenlerKur, DURDUGU, GOZDEN_IRAK, izleyenKur } from '../../src/orman/izleyen.ts';
import { KALABALIK } from '../../src/orman/oluler.ts';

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

describe('those beside the trunks', () => {
  /** He walks on, looking ahead, and at last looks back. */
  const gez = (son: number, geri: number) => {
    const D = donenlerKur(cizgi, DIKILENLER), donduler: string[] = [];
    const bir = (s: number, by: number): void => { const p = cizgi.yeri([s, 0]), o = D.simdi(ADIM, p.x, p.y, 0, by); if (o) { donduler.push(o.ad); expect((o.y - p.y) * by / Math.hypot(o.x - p.x, o.y - p.y), o.ad).toBeLessThanOrEqual(0.2); } };
    for (let s = ILK_METRE; s <= son; s += 1.3 * ADIM) bir(s, 1);
    const once = donduler.length; for (let t = 0; t < geri; t += ADIM) bir(son, -1);
    return { D, donduler, once, p: cizgi.yeri([son, 0]) };
  };
  it('have turned their backs to him when he looks round', () => {
    const { D, p } = gez(SON_METRE, 0), ardinda = D.hepsi.filter((o) => o.y < p.y - 6 && Math.hypot(o.x - p.x, o.y - p.y) < 40); expect(ardinda.length).toBeGreaterThan(8);
    for (const o of ardinda) expect(Math.cos(o.bakar - Math.atan2(o.y - p.y, o.x - p.x)), o.ad).toBeGreaterThan(0.6);
  });
  it('stand still as long as he looks at them', () => { const { D, donduler, once } = gez(SON_METRE, 6); for (const ad of donduler.slice(once)) expect(D.hepsi.some((o) => o.ad === ad && o.y > SON_METRE - 11.1 - 6)).toBe(true); });
  it('keep off his way and off each other', () => {
    for (const [ad, , sol] of DIKILENLER) expect(Math.abs(sol), ad).toBeGreaterThan(YANI + 0.8);
    for (const [i, a] of DIKILENLER.entries()) for (const b of [...DIKILENLER.slice(i + 1), ...KALABALIK]) expect(Math.hypot(a[1] - b[1], a[2] - b[2]), `${a[0]} ve ${b[0]}`).toBeGreaterThan(1);
  });
});
