// The floor lookup reads a grid of cells; it must answer exactly as a scan over every floor surface does,
// also on the borders of cells and of the surfaces' own boxes.
import { describe, expect, test } from 'vitest';
import { Dunya } from '../../src/yuru/dunya.ts';
import { noktaCokgende, type Cokgen } from '../../src/yuru/plan.ts';
import { plan } from '../plan-yukle.ts';

interface Yuzey { cokgen: Cokgen; z: number; oncelik: number; delikler: Cokgen[]; x0: number; y0: number; x1: number; y1: number }

/** The lookup as a plain scan over all surfaces: the reference the grid must equal. */
function dogrusal(yuzeyler: readonly Yuzey[], x: number, y: number, ust: number): number | null {
  const adaylar = yuzeyler.filter((s) =>
    x >= s.x0 - 1e-9 && x <= s.x1 + 1e-9 && y >= s.y0 - 1e-9 && y <= s.y1 + 1e-9
    && noktaCokgende(x, y, s.cokgen) && !s.delikler.some((d) => noktaCokgende(x, y, d)));
  let enIyi: number | null = null;
  for (const s of adaylar) {
    if (s.z > ust + 1e-9) continue;
    if (adaylar.some((o) => o.oncelik > s.oncelik && Math.abs(o.z - s.z) <= 0.6)) continue;
    if (enIyi === null || s.z > enIyi) enIyi = s.z;
  }
  return enIyi;
}

describe('floor grid', () => {
  const dunya = new Dunya(plan);
  const yuzeyler = (dunya as unknown as { yuzeyler: Yuzey[] }).yuzeyler;

  test('there are surfaces to look up', () => {
    expect(yuzeyler.length).toBeGreaterThan(50);
  });

  test('every point of a lattice, with cell and box borders, gives the scan\'s answer', () => {
    const noktalar: [number, number][] = [];
    // The lattice runs over the cell borders (multiples of the 2 m cell) and just beside them.
    for (let x = -20; x <= 60; x += 0.5) for (let y = -20; y <= 40; y += 0.5) noktalar.push([x, y]);
    for (const k of [-1e-10, 0, 1e-10, 1e-9, -1e-9, 2e-9, -2e-9]) {
      for (let x = -20; x <= 60; x += 2) for (let y = -20; y <= 40; y += 2) noktalar.push([x + k, y], [x, y + k], [x + k, y + k]);
    }
    // And on the boxes of the surfaces themselves.
    for (const s of yuzeyler) {
      for (const x of [s.x0, s.x1]) for (const y of [s.y0, s.y1]) {
        for (const k of [-2e-9, -1e-9, -1e-10, 0, 1e-10, 1e-9, 2e-9]) noktalar.push([x + k, y], [x, y + k], [x + k, y + k]);
      }
    }
    // One comparison for all: an `expect` at each of the many thousand points costs far more than the floor itself.
    const yanlis: string[] = [];
    let bulunan = 0;
    for (const [x, y] of noktalar) {
      for (const ust of [0.01, 3, 6]) {
        const beklenen = dogrusal(yuzeyler, x, y, ust);
        if (beklenen !== null) bulunan++;
        const verilen = dunya.zemin(x, y, ust);
        if (!Object.is(verilen, beklenen)) yanlis.push(`(${x}, ${y}) up to ${ust}: ${verilen}, not ${beklenen}`);
      }
    }
    expect(yanlis).toEqual([]);
    expect(bulunan).toBeGreaterThan(1000);
  });
});
