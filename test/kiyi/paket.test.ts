// What araclar/paketle has packed comes back number by number, and each part is fetched once.
import { deflateRawSync } from 'node:zlib';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { ac, levhaYeri, topla, type Dizin } from '../../src/kiyi/paket.ts';

/** The packer's way there (araclar/paketle/src/numbers.rs), in short. */
function yay(ham: Uint8Array, sozcuk: number, yanyana: number): Uint8Array<ArrayBuffer> {
  if (sozcuk === 0) return new Uint8Array(ham);
  const n = ham.length / sozcuk, son = new Uint8Array(ham.length), v = new DataView(ham.buffer, ham.byteOffset), oku = (i: number): number => (sozcuk === 1 ? v.getUint8(i) : sozcuk === 2 ? v.getUint16(2 * i, true) : v.getUint32(4 * i, true)), yana = 32 - 8 * sozcuk;
  let j = 0;
  for (let k = 0; k < yanyana; k++) for (let i = k, once = 0; i < n; i += yanyana, j++) {
    const d = oku(i) - once << yana >> yana, z = sozcuk === 1 ? d : d << 1 ^ d >> 31;
    once = oku(i);
    for (let b = 0; b < sozcuk; b++) son[b * n + j] = z >>> 8 * b;
  }
  return son;
}
const gurultu = (n: number): Uint8Array<ArrayBuffer> => { let t = 7; return Uint8Array.from({ length: n }, () => { t = Math.imul(t, 1_664_525) + 1_013_904_223 | 0; return t >>> 24; }); };

describe('numbers', () => {
  test('the same bytes as in the packer\'s own test', () => {
    expect([...topla(Uint8Array.of(20, 5, 1, 2, 0, 0, 0, 2), 2, 2)]).toEqual([10, 0, 255, 255, 7, 0, 0, 1]);
  });
  test.each([[0, 0], [1, 1], [1, 4], [1, 5], [2, 1], [2, 4], [2, 6], [4, 1], [4, 3]])('%i bytes, %i together: every number comes back', async (sozcuk, yanyana) => {
    const ham = gurultu(4800);
    expect(new Uint8Array(await ac(new Uint8Array(deflateRawSync(yay(ham, sozcuk, yanyana))), ham.length, sozcuk, yanyana))).toEqual(ham);
  });
  test('one that has lost its end is not taken for whole', async () => {
    await expect(ac(new Uint8Array(deflateRawSync(gurultu(100))), 101, 0, 0)).rejects.toThrow('100 bytes instead of 101');
  });
});

test('the sheets lie as the packer lays them: side by side, then below', () => {
  // its own test (main.rs): three sheets of 2 × 1, two of them side by side
  expect([0, 1, 2].map((i) => levhaYeri(i, 2, 2, 1))).toEqual([[0, 0], [2, 0], [0, 1]]);
  expect(levhaYeri(59, 10, 384, 768)).toEqual([9 * 384, 5 * 768]);
});

describe('the parts', () => {
  const sayilar = gurultu(64), paketli = new Uint8Array(deflateRawSync(yay(sayilar, 2, 1))), yazi = new Uint8Array(deflateRawSync(new TextEncoder().encode('{"a":"ışık"}')));
  const parcaBir = Uint8Array.of(...paketli, 1, 2, 3, 4, 5), dizin: Dizin = {
    parca: [['00-a.paket', parcaBir.length], ['01-b.paket', yazi.length], ['02-c.paket', 3]],
    dosya: { 'ses/a.m4a': [2, 0, 3, 'ham'], 'x.bin': [0, 0, paketli.length, 'sayi', 64, 2, 1], 'y.bin': [0, paketli.length, 5, 'levha', 3, 8, 4, 6, 2], 'z.json': [1, 0, yazi.length, 'sayi', 15, 0, 0] },
  };
  const dizinYazi = JSON.stringify(dizin), veren = async (ad: string, _nasil?: RequestInit): Promise<Response> => {
    const v = ad.endsWith('dizin.json') ? dizinYazi : ad.endsWith('00-a.paket') ? parcaBir : ad.endsWith('01-b.paket') ? yazi : ad.endsWith('02-c.paket') ? Uint8Array.of(7, 8, 9) : null;
    return new Response(v, { status: v ? 200 : 404 });
  };
  const getir = vi.fn(veren), istenen = (son: string): number => getir.mock.calls.filter(([ad]) => ad.endsWith(son)).length;
  beforeEach(() => { vi.resetModules(); vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] }); getir.mockReset().mockImplementation(veren); vi.stubGlobal('fetch', getir); });
  afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); vi.unstubAllEnvs(); });

  test('files are found in them, and each part comes once', async () => {
    const { KOK, beklenenBayt, gelenBayt, ikili, json, levhalar } = await import('../../src/kiyi/kok.ts');
    const [x, y, z] = await Promise.all([ikili(`${KOK}x.bin`), levhalar(`${KOK}y.bin`), json(`${KOK}z.json`)]);
    expect(new Uint8Array(x)).toEqual(sayilar); expect(z).toEqual({ a: 'ışık' });
    expect(y).toMatchObject({ en: 8, boy: 4, kat: 6, yan: 2 });
    expect([...new Uint8Array(await y!.uc.arrayBuffer())]).toEqual([1, 2, 3]); expect([...new Uint8Array(await y!.dorduncu!.arrayBuffer())]).toEqual([4, 5]);
    expect(getir).toHaveBeenCalledTimes(3); expect(getir.mock.calls[0]).toMatchObject([`${KOK}dizin.json`, { cache: 'no-cache' }]);
    // the sound comes later and is not waited for
    expect(gelenBayt()).toBe(dizinYazi.length + parcaBir.length + yazi.length); expect(beklenenBayt()).toBe(gelenBayt());
  });
  test('a name that is not in the index is a fault and no empty file', async () => {
    const { KOK, ikili } = await import('../../src/kiyi/kok.ts');
    await expect(ikili(`${KOK}yok.bin`)).rejects.toThrow('not in the index');
  });
  test('a picture is not handed out as numbers, nor numbers as a picture', async () => {
    const { KOK, ikili, levhalar, yigit } = await import('../../src/kiyi/kok.ts');
    await expect(ikili(`${KOK}y.bin`)).rejects.toThrow('no numbers'); await expect(yigit(`${KOK}x.bin`)).rejects.toThrow('no picture'); await expect(levhalar(`${KOK}x.bin`)).rejects.toThrow('no sheets');
    expect(new Uint8Array(await ikili(`${KOK}ses/a.m4a`))).toEqual(Uint8Array.of(7, 8, 9));
  });
  test('parts that were let go are fetched again', async () => {
    const { KOK, ikili, parcalariBirak } = await import('../../src/kiyi/kok.ts');
    await ikili(`${KOK}x.bin`); await ikili(`${KOK}x.bin`); expect(istenen('00-a.paket')).toBe(1);
    parcalariBirak(); await ikili(`${KOK}x.bin`); expect(istenen('00-a.paket')).toBe(2);
  });
  test('what breaks off is asked for again, past the store of the browser, and counted once', async () => {
    let kez = 0;
    getir.mockImplementation(async (ad, nasil) => {
      if (!ad.endsWith('00-a.paket') || ++kez === 3) return veren(ad, nasil);
      if (kez === 1) throw new TypeError('Failed to fetch');
      return new Response(parcaBir.slice(0, 9));  // cut short
    });
    const { KOK, gelenBayt, ikili } = await import('../../src/kiyi/kok.ts'), x = ikili(`${KOK}x.bin`);
    await vi.waitFor(async () => { await vi.advanceTimersByTimeAsync(1000); expect(kez).toBe(3); });
    expect(new Uint8Array(await x)).toEqual(sayilar); expect(gelenBayt()).toBe(dizinYazi.length + parcaBir.length);
    expect(getir.mock.calls.filter(([ad]) => ad.endsWith('00-a.paket')).map(([, nasil]) => nasil?.cache)).toEqual(['default', 'reload', 'reload']);
  });
  test('a line that says nothing more is given up, and three times is enough', async () => {
    getir.mockImplementation(async (ad, nasil) => ad.endsWith('dizin.json') ? veren(ad) : new Response(new ReadableStream({ start(c) { c.enqueue(Uint8Array.of(1)); nasil?.signal?.addEventListener('abort', () => { c.error(nasil.signal!.reason); }); } })));
    const { KOK, ikili } = await import('../../src/kiyi/kok.ts'), x = expect(ikili(`${KOK}x.bin`)).rejects.toThrow('nothing came for 20 s');
    await vi.waitFor(async () => { await vi.advanceTimersByTimeAsync(5000); expect(istenen('00-a.paket')).toBe(3); });
    await vi.advanceTimersByTimeAsync(20_000); await x;
  });
  test('a part that is not there is a fault at once', async () => {
    getir.mockImplementation(async (ad) => ad.endsWith('dizin.json') ? veren(ad) : new Response(null, { status: 404 }));
    const { KOK, ikili } = await import('../../src/kiyi/kok.ts');
    await expect(ikili(`${KOK}x.bin`)).rejects.toThrow('00-a.paket: 404'); expect(istenen('00-a.paket')).toBe(1);
  });
  test('on the finished site a start page in place of the index is a fault', async () => {
    vi.stubEnv('DEV', false);
    getir.mockImplementation(async () => new Response('<!doctype html>', { headers: { 'content-type': 'text/html; charset=utf-8' } }));
    const { KOK, ikili } = await import('../../src/kiyi/kok.ts');
    await expect(ikili(`${KOK}x.bin`)).rejects.toThrow('dizin.json: 200');
  });
  test('while the site is made, data without an index is read file by file', async () => {
    getir.mockImplementation(async (ad: string) => new Response(ad.endsWith('x.bin') ? sayilar : null, { status: ad.endsWith('x.bin') ? 200 : 404 }));
    const { KOK, ikili, levhalar } = await import('../../src/kiyi/kok.ts');
    expect(new Uint8Array(await ikili(`${KOK}x.bin`))).toEqual(sayilar); expect(await levhalar(`${KOK}x.bin`)).toBeNull();
  });
});
