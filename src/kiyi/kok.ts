// Where the shore's data lies and how it comes.
import { ac, type Dizin, type Kayit } from './paket.ts';

export const KOK: string = import.meta.env.VITE_KIYI ?? `${import.meta.env.BASE_URL}varlik/kiyi/`;

let gelen = 0, beklenen = 0;
/** How many bytes of the shore have arrived, and how many there will be before he sees it (0 as long as nobody knows): for the line that says it is loading. */
export const gelenBayt = (): number => gelen;
export const beklenenBayt = (): number => beklenen;

const DURGUN = 20_000, KEZ = 3;  // milliseconds after which a line that brings nothing is given up; how often a file is asked for
/** Asking again would not mend it. */
class Yok extends Error {}

/** One file to its last byte: what stalls or breaks off is asked for again. `boy`: how long it must be. */
async function al(ad: string, boy?: number, cache: RequestCache = 'default'): Promise<Uint8Array<ArrayBuffer>> {
  for (let kez = 1; ; kez++) {
    const kesici = new AbortController(), gelenler: Uint8Array<ArrayBuffer>[] = [];
    let geldi = 0, bekci: ReturnType<typeof setTimeout> | undefined;
    const bekle = (): void => { clearTimeout(bekci); bekci = setTimeout(() => { kesici.abort(new Error(`${ad}: nothing came for ${DURGUN / 1000} s`)); }, DURGUN); };
    try {
      bekle();
      const y = await fetch(ad, { signal: kesici.signal, cache: kez > 1 ? 'reload' : cache });
      // a page that is not there may come as the site's own start page: that is no data either
      if (y.status === 404 || y.headers.get('content-type')?.startsWith('text/html')) throw new Yok(`${ad}: ${y.status}`);
      if (!y.ok) throw new Error(`${ad}: ${y.status}`);
      const okur = y.body?.getReader();
      for (let p = await okur?.read(); p && !p.done; p = await okur!.read()) { bekle(); gelenler.push(p.value); geldi += p.value.length; gelen += p.value.length; }
      if (boy !== undefined && geldi !== boy) throw new Error(`${ad}: ${geldi} bytes instead of ${boy}`);
      return new Uint8Array(await new Blob(gelenler).arrayBuffer());
    } catch (hata) {
      gelen -= geldi;
      if (hata instanceof Yok || kez === KEZ) throw hata;
      await new Promise((r) => { setTimeout(r, 1000 * kez); });
    } finally { clearTimeout(bekci); }
  }
}

let dizin: Promise<Dizin | null> | null = null;
const parcalar = new Map<number, Promise<Uint8Array<ArrayBuffer>>>();
/** What he hears is asked for only when he enters: it lies in a part of its own. */
const SONRA = 'ses/';
/** The index is always asked for anew, the parts it names never change. While the site is being made its data may also lie there as it comes from the tools, each file by itself. */
const dizinAl = (): Promise<Dizin | null> => dizin ??= al(`${KOK}dizin.json`, undefined, 'no-cache').then((v) => {
  const d = JSON.parse(new TextDecoder().decode(v)) as Dizin, once = new Set(Object.entries(d.dosya).filter(([ad]) => !ad.startsWith(SONRA)).map(([, k]) => k[0]));
  beklenen = d.parca.reduce((t, [, boy], k) => t + (once.has(k) ? boy : 0), v.length);
  return d;
}).catch((hata: unknown) => { if (import.meta.env.DEV && hata instanceof Yok) return null; dizin = null; throw hata; });
const parca = (d: Dizin, k: number): Promise<Uint8Array<ArrayBuffer>> => {
  let p = parcalar.get(k);
  if (!p) {
    p = al(KOK + d.parca[k]![0], d.parca[k]![1]);
    parcalar.set(k, p); p.catch(() => { parcalar.delete(k); });
  }
  return p;
};
/** Everything has been unpacked: the parts are let go. What is asked for later comes out of the browser's own store. */
export const parcalariBirak = (): void => { parcalar.clear(); };

async function paketten(ad: string): Promise<{ kayit: Kayit; bayt: Uint8Array<ArrayBuffer> } | null> {
  if (import.meta.env.DEV && !ad.startsWith(KOK)) return null;  // another place's raw files, on its developer's page
  const d = await dizinAl();
  if (!d) return null;
  const kayit = d.dosya[ad.slice(KOK.length)];
  if (!kayit) throw new Error(`${ad}: not in the index`);
  return { kayit, bayt: (await parca(d, kayit[0])).subarray(kayit[1], kayit[1] + kayit[2]) };
}

export async function ikili(ad: string): Promise<ArrayBuffer> {
  const p = await paketten(ad);
  if (!p) return (await al(ad)).buffer;
  if (p.kayit[3] === 'sayi') return ac(p.bayt, p.kayit[4], p.kayit[5], p.kayit[6]);
  if (p.kayit[3] === 'ham') return p.bayt.slice().buffer;
  throw new Error(`${ad}: a picture and no numbers`);
}
export async function json<T = any>(ad: string): Promise<T> { return JSON.parse(new TextDecoder().decode(await ikili(ad))) as T; }
export async function yigit(ad: string): Promise<Blob> {
  const p = await paketten(ad);
  if (p && p.kayit[3] !== 'resim') throw new Error(`${ad}: no picture`);
  return p ? new Blob([p.bayt], { type: 'image/avif' }) : new Blob([await al(ad)]);
}
/** Sheets of four numbers a point as two pictures, the first three and the fourth (none where it is full everywhere), so many sheets side by side; nothing where the data still lies there bare. */
export async function levhalar(ad: string): Promise<{ uc: Blob; dorduncu: Blob | null; en: number; boy: number; kat: number; yan: number } | null> {
  const p = await paketten(ad);
  if (!p) return null;
  if (p.kayit[3] !== 'levha') throw new Error(`${ad}: no sheets`);
  const [, , , , ilki, en, boy, kat, yan] = p.kayit, resim = (b: Uint8Array<ArrayBuffer>): Blob => new Blob([b], { type: 'image/avif' });
  return { uc: resim(p.bayt.subarray(0, ilki)), dorduncu: ilki < p.bayt.length ? resim(p.bayt.subarray(ilki)) : null, en, boy, kat, yan };
}
