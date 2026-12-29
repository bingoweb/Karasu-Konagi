// How the blocks of a packed picture lie in the buffer from which the card copies them, level by level.
import { describe, expect, test } from 'vitest';
import { bloklar, duzeySayisi } from '../../src/goruntu/doku.ts';

describe('the levels of a packed picture', () => {
  test.each([[1024, 1024, 11], [4096, 4096, 13], [2048, 512, 12], [1024, 732, 11], [4, 4, 3]])('%i × %i has %i, down to one point', (en, boy, kac) => {
    const d = bloklar(en, boy);
    expect(duzeySayisi(en, boy)).toBe(kac); expect(d).toHaveLength(kac);
    expect(d[0]).toMatchObject({ en, boy, yer: 0 }); expect(d.at(-1)).toMatchObject({ en: 1, boy: 1, sutun: 1 });
  });
  test('a row is as long as the card asks for, holds all its blocks, and no level lies on another', () => {
    for (const [en, boy] of [[2048, 512], [1024, 732], [384, 768], [100, 36]] as const) {
      let son = 0;
      for (const d of bloklar(en, boy)) {
        expect(d.satir * 16 % 256).toBe(0); expect(d.satir * 4).toBeGreaterThanOrEqual(d.en); expect(d.sutun * 4).toBeGreaterThanOrEqual(d.boy);
        expect(d.yer).toBe(son); son += d.satir * d.sutun;
      }
    }
  });
});
