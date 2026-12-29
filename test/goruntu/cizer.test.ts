// The card's programs are made side by side while the curtain is closed. That leans on three's inner methods: here stands what it asks of them.
import { describe, expect, test, vi } from 'vitest';
import { WebGPUBackend, type WebGPURenderer } from 'three/webgpu';
import { yanYanaDerle } from '../../src/goruntu/cizer.ts';

type Sozler = Promise<void>[] | null;
function kur(hazir = new Set<object>()) {
  const olan: string[] = [], verilen: Sozler[] = [];
  const arka = {
    get: (o: object) => (hazir.has(o) ? { pipeline: {} } : {}),
    createRenderPipeline: vi.fn((_: unknown, s: Sozler) => { verilen.push(s); s?.push(Promise.resolve().then(() => { olan.push('resim'); })); }),
    createComputePipeline: vi.fn((boru: object, _: unknown, s: Sozler) => { verilen.push(s); s?.push(Promise.resolve().then(() => { hazir.add(boru); olan.push('hesap'); })); }),
    compute: vi.fn(),
  };
  return { arka, ilk: { ...arka }, olan, verilen, derlenen: yanYanaDerle({ backend: arka } as unknown as WebGPURenderer) };
}

describe('programs made side by side', () => {
  test('three still has the methods this puts itself before', () => {
    for (const ad of ['createRenderPipeline', 'createComputePipeline', 'compute', 'get']) expect((WebGPUBackend.prototype as unknown as Record<string, unknown>)[ad], ad).toBeTypeOf('function');
  });
  test('nothing is waited for while they are asked for, everything before it is over', async () => {
    const { arka, olan, verilen, derlenen } = kur();
    arka.createRenderPipeline({}, null); arka.createComputePipeline({}, {}, null);
    expect(olan).toEqual([]); expect(verilen.every(Array.isArray)).toBe(true);
    await derlenen.bitsin();
    expect(olan).toEqual(['resim', 'hesap']);
  });
  test('what has no program yet is not reckoned, and is reckoned once it has one', async () => {
    const { arka, ilk, derlenen } = kur(), boru = {};
    arka.createComputePipeline(boru, {}, null);
    arka.compute({}, {}, {}, boru, null); expect(ilk.compute).not.toHaveBeenCalled();
    await derlenen.bitsin();
    arka.compute({}, {}, {}, boru, null); expect(ilk.compute).toHaveBeenCalledOnce();
  });
  test('one asked for while the others are waited for is waited for too', async () => {
    const { arka, olan, derlenen } = kur();
    arka.createRenderPipeline({}, null);
    const son = derlenen.bitsin();
    arka.createRenderPipeline({}, null);
    await son;
    expect(olan).toEqual(['resim', 'resim']);
  });
  test('afterwards all is as it was: a program is there when it is asked for', async () => {
    const { arka, ilk, verilen, derlenen } = kur();
    await derlenen.bitsin();
    expect(arka).toEqual(ilk);
    arka.createRenderPipeline({}, null); expect(verilen).toEqual([null]);
  });
});
