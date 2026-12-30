// How the blocks of a packed picture lie in the buffer from which the card copies them, level by level.
import type { WebGPURenderer } from 'three/webgpu';
import { describe, expect, test, vi } from 'vitest';
import { bloklar, dokuKarti, dokuYap, duzeySayisi } from '../../src/goruntu/doku.ts';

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

describe('sheets out of one big picture', () => {
  /** A card that does nothing and only remembers what it was told. */
  const kartYap = () => {
    const createTexture = vi.fn(() => ({ createView: () => ({}), destroy: vi.fn() })), copyExternalImageToTexture = vi.fn<(k: { source: unknown }, h: object, boy: number[]) => void>(), copyTextureToTexture = vi.fn<(k: { origin: number[] }) => void>();
    const gecis = { setPipeline: () => {}, setBindGroup: () => {}, dispatchWorkgroups: () => {}, end: () => {} };
    return {
      features: new Set(['texture-compression-bc']), limits: { maxTextureDimension2D: 64 }, copyTextureToTexture, createTexture, createBuffer: () => ({ destroy: () => {} }), createShaderModule: () => ({}), createBindGroup: () => ({}),
      createComputePipeline: () => ({ getBindGroupLayout: () => ({}) }), queue: { copyExternalImageToTexture, writeBuffer: () => {}, submit: () => {} },
      createCommandEncoder: () => ({ beginComputePass: () => gecis, copyBufferToTexture: () => {}, copyTextureToTexture, finish: () => ({}) }),
    };
  };
  test('the picture goes to the card once, each sheet is read where it lies, and one pair of helpers does for all', () => {
    const cihaz = kartYap(), resim = { width: 16, height: 8 } as ImageBitmap, dorduncu = { width: 16, height: 8 } as ImageBitmap, yerler = [[0, 0], [8, 0], [0, 4]] as const;
    dokuKarti({ backend: { device: cihaz } } as unknown as WebGPURenderer);
    const t = dokuYap(8, 4, yerler.map((bas) => ({ resim, dorduncu, bas })), false);
    expect(cihaz.queue.copyExternalImageToTexture.mock.calls.map(([k, , boy]) => [k.source, boy])).toEqual([[resim, [16, 8]], [dorduncu, [16, 8]]]);
    expect(cihaz.copyTextureToTexture.mock.calls.map(([k]) => k.origin)).toEqual(yerler.flatMap((o) => [[...o], [...o]]));
    expect(cihaz.createTexture).toHaveBeenCalledTimes(6);  // the texture itself, the sheet with its levels, the pair, and the two pictures
    const [sonuc, ...yardimci] = cihaz.createTexture.mock.results.map((r) => r.value as { destroy: () => void });
    for (const y of yardimci) expect(y.destroy).toHaveBeenCalledOnce();
    expect(sonuc!.destroy).not.toHaveBeenCalled(); t.dispose(); expect(sonuc!.destroy).toHaveBeenCalledOnce();
  });
  test('one that is larger than the card allows, or used only once, goes there piece by piece', () => {
    const cihaz = kartYap(), genis = { width: 128, height: 4 } as ImageBitmap, tekil = { width: 8, height: 4 } as ImageBitmap;
    dokuKarti({ backend: { device: cihaz } } as unknown as WebGPURenderer);
    dokuYap(8, 4, [{ resim: genis, bas: [0, 0] }, { resim: genis, bas: [8, 0] }], false); dokuYap(8, 4, [{ resim: tekil }], false);
    expect(cihaz.queue.copyExternalImageToTexture.mock.calls.map(([k]) => k)).toEqual([{ source: genis, origin: [0, 0] }, { source: genis, origin: [8, 0] }, { source: tekil, origin: [0, 0] }]);
    expect(cihaz.copyTextureToTexture).not.toHaveBeenCalled();
  });
});
