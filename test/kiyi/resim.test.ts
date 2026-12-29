// Only so many pictures are unfolded at once, and one that fails does not keep its place for ever.
import { expect, test } from 'vitest';
import { sirali } from '../../src/kiyi/resim.ts';

test('never more at once than allowed, all of them in their order, also after one has failed', async () => {
  const sirayla = sirali(2), baslayan: number[] = [];
  let suren = 0, encok = 0;
  const is = (i: number) => sirayla(async () => {
    baslayan.push(i); suren++; encok = Math.max(encok, suren);
    await new Promise((r) => { setTimeout(r, 1); });
    suren--;
    if (i % 3 === 0) throw new Error(`${i}`);
    return i;
  });
  const son = await Promise.allSettled(Array.from({ length: 9 }, (_, i) => is(i)));
  expect(encok).toBe(2); expect(baslayan).toEqual([0, 1, 2, 3, 4, 5, 6, 7, 8]);
  expect(son.map((s) => s.status === 'fulfilled')).toEqual([false, true, true, false, true, true, false, true, true]);
  expect(await is(1)).toBe(1);
});
