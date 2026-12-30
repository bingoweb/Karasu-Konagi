import { describe, expect, it } from 'vitest';
import { kumele } from '../../src/kiyi/esya.ts';

describe('heaps of placed things', () => {
  const kure = new Float32Array([0, 0, 0, 0.1, 1, 0, 0, 0.3, 0, 2, 0, 0.2, 10, 10, 1, 0.5]), kumeler = kumele(kure, [4, 4, 4, 9]);

  it('takes neighbours of one cell together and leaves none out', () => {
    expect(kumeler.map(({ bas, son }) => [bas, son])).toEqual([[0, 3], [3, 4]]);
    expect(kumele(new Float32Array(), [])).toEqual([]);
  });

  it('holds every thing whole within its heap', () => {
    for (const q of kumeler) for (let j = q.bas; j < q.son; j++) {
      const [x, y, z, r] = kure.subarray(4 * j, 4 * j + 4) as unknown as [number, number, number, number];
      expect(Math.hypot(x - q.x, y - q.y, z - q.z) + r).toBeLessThanOrEqual(q.r + 1e-5);
      expect(q.buyuk).toBeGreaterThanOrEqual(r);
    }
  });
});
