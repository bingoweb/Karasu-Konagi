// Only so many pictures are unfolded at once, one that fails does not keep its place for ever, and one that could not be read for a moment is asked again.
import { afterEach, expect, test, vi } from 'vitest';
import { coz, sirali } from '../../src/kiyi/resim.ts';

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

afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });
test('a picture that cannot be read for a moment is asked again; one that never can be is named', async () => {
  vi.useFakeTimers();
  const uyari = vi.spyOn(console, 'warn').mockImplementation(() => {}), resim = {} as ImageBitmap, b = new Blob(['x'], { type: 'image/avif' });
  let kalan = 2;
  const ac = vi.fn(async () => { if (kalan-- > 0) throw new DOMException('The source image could not be decoded.', 'InvalidStateError'); return resim; });
  vi.stubGlobal('createImageBitmap', ac);
  const iyi = coz(b, {}, 'deri.jpg'); await vi.runAllTimersAsync();
  expect(await iyi).toBe(resim); expect(ac).toHaveBeenCalledTimes(3); expect(uyari).toHaveBeenCalledTimes(1);
  kalan = Infinity;
  const kotu = expect(coz(b, {}, 'deri.jpg')).rejects.toThrow('deri.jpg'), basla = Date.now(); await vi.runAllTimersAsync(); await kotu;
  expect(ac).toHaveBeenCalledTimes(9); expect(Date.now() - basla).toBeLessThan(4000);
});
