// The collision queries run every frame: they return what is near without building new lists.
import { describe, expect, test } from 'vitest';
import { diskKutu, Dunya } from '../../src/yuru/dunya.ts';
import { plan } from '../plan-yukle.ts';

describe('near boxes', () => {
  const dunya = new Dunya(plan);
  for (const kapi of dunya.kapilar) kapi.ac(true);
  const noktalar = dunya.rotaNoktalari('R-GIRIS');

  test('every box the disc touches is listed, none twice', () => {
    for (const n of noktalar) {
      const yakin = dunya.yakinKutular(n.x, n.y, 0.4);
      expect(new Set(yakin).size, 'no box twice').toBe(yakin.length);
      const tumu = [...dunya.kutular, ...dunya.kapilar.flatMap((k) => k.kutular)];
      for (const k of tumu) if (diskKutu(k, n.x, n.y, 0.4)) expect(yakin, `${k.kaynak} near ${n.x},${n.y}`).toContain(k);
    }
  });

  test('the answer lives in one reused list, so a frame allocates no new one', () => {
    const [a, b] = noktalar as [typeof noktalar[0], typeof noktalar[0]];
    const ilk = dunya.yakinKutular(a.x, a.y, 0.3);
    expect(dunya.yakinKutular(b.x, b.y, 0.3)).toBe(ilk);
  });

  test('a door is found by its id', () => {
    const gecit = dunya.gecit('K-LOH');
    expect(gecit?.id).toBe('K-LOH');
    expect(dunya.gecit('yok')).toBeUndefined();
    for (const g of dunya.gecitler) expect(dunya.gecit(g.id)).toBe(g);
  });
});
