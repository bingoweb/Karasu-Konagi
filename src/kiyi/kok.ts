// Where each place's data lies and how it comes: the shore's, the forest road's, the graves'.
import { ac, type Dizin, type Kayit } from './paket.ts';

export const KOK: string = import.meta.env.VITE_KIYI ?? `${import.meta.env.BASE_URL}varlik/kiyi/`;
/** The forest road's own; what it shares with the shore comes from there. */
export const YOL: string = import.meta.env.VITE_ORMAN ?? `${import.meta.env.BASE_URL}varlik/orman/`;
/** The forty graves behind the house. */
export const MEZAR: string = import.meta.env.VITE_MEZAR ?? `${import.meta.env.BASE_URL}varlik/mezar/`;

/** The path from the graves up to the chapel, with the stones where a coffin is set down to rest. */
export const SAPEL: string = import.meta.env.VITE_SAPEL ?? `${import.meta.env.BASE_URL}varlik/sapel/`;

interface Paket { kok: string; gelen: number; beklenen: number; dizin: Promise<Dizin | null> | null; parcalar: Map<number, Promise<Uint8Array<ArrayBuffer>>> }
const paketKur = (kok: string): Paket => ({ kok, gelen: 0, beklenen: 0, dizin: null, parcalar: new Map() });
const KIYI = paketKur(KOK), ORMAN = paketKur(YOL), ARKA = paketKur(MEZAR), YUKARI = paketKur(SAPEL), HEPSI = [KIYI, ORMAN, ARKA, YUKARI], BASKA = paketKur('');  // the last: files that belong to no place
/** How many bytes of the shore have arrived, and how many there will be before he sees it (0 as long as nobody knows): for the line that says it is loading. */
export const gelenBayt = (): number => KIYI.gelen;
export const beklenenBayt = (): number => KIYI.beklenen;

const DURGUN = 20_000, KEZ = 3;  // milliseconds after which a line that brings nothing is given up; how often a file is asked for
/** Asking again would not mend it. */
class Yok extends Error {}

/** One file to its last byte: what stalls or breaks off is asked for again. `boy`: how long it must be. */
async function al(p: Paket, ad: string, boy?: number, cache: RequestCache = 'default'): Promise<Uint8Array<ArrayBuffer>> {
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
      for (let o = await okur?.read(); o && !o.done; o = await okur!.read()) { bekle(); gelenler.push(o.value); geldi += o.value.length; p.gelen += o.value.length; }
      if (boy !== undefined && geldi !== boy) throw new Error(`${ad}: ${geldi} bytes instead of ${boy}`);
      return new Uint8Array(await new Blob(gelenler).arrayBuffer());
    } catch (hata) {
      p.gelen -= geldi;
      if (hata instanceof Yok || kez === KEZ) throw hata;
      await new Promise((r) => { setTimeout(r, 1000 * kez); });
    } finally { clearTimeout(bekci); }
  }
}

/** What he hears is asked for only when he enters: it lies in a part of its own. */
const SONRA = 'ses/';
/** The index is always asked for anew, the parts it names never change. While the site is being made its data may also lie there as it comes from the tools, each file by itself. */
const dizinAl = (p: Paket): Promise<Dizin | null> => p.dizin ??= al(p, `${p.kok}dizin.json`, undefined, 'no-cache').then((v) => {
  const d = JSON.parse(new TextDecoder().decode(v)) as Dizin, once = new Set(Object.entries(d.dosya).filter(([ad]) => !ad.startsWith(SONRA)).map(([, k]) => k[0]));
  p.beklenen = d.parca.reduce((t, [, boy], k) => t + (once.has(k) ? boy : 0), v.length);
  return d;
}).catch((hata: unknown) => { if (import.meta.env.DEV && hata instanceof Yok) return null; p.dizin = null; throw hata; });
const parca = (p: Paket, d: Dizin, k: number): Promise<Uint8Array<ArrayBuffer>> => {
  let v = p.parcalar.get(k);
  if (!v) {
    v = al(p, p.kok + d.parca[k]![0], d.parca[k]![1]);
    p.parcalar.set(k, v); v.catch(() => { p.parcalar.delete(k); });
  }
  return v;
};
/** Everything has been unpacked: the parts are let go. What is asked for later comes out of the browser's own store. */
export const parcalariBirak = (kok = KOK): void => { HEPSI.find((p) => p.kok === kok)?.parcalar.clear(); };
/** What the next place needs comes while he is still here, one part after the other. A part that will not come now is asked for once more when he gets there. */
export async function onceden(kok: string): Promise<void> {
  const p = HEPSI.find((q) => q.kok === kok)!, d = await dizinAl(p).catch(() => null);
  for (let k = 0; d && k < d.parca.length; k++) await parca(p, d, k).catch(() => null);
}

async function paketten(ad: string): Promise<{ kayit: Kayit; bayt: Uint8Array<ArrayBuffer> } | null> {
  const p = HEPSI.find((q) => ad.startsWith(q.kok));
  if (!p) return null;
  const d = await dizinAl(p);
  if (!d) return null;
  const kayit = d.dosya[ad.slice(p.kok.length)];
  if (!kayit) throw new Error(`${ad}: not in the index`);
  return { kayit, bayt: (await parca(p, d, kayit[0])).subarray(kayit[1], kayit[1] + kayit[2]) };
}

export async function ikili(ad: string): Promise<ArrayBuffer> {
  const p = await paketten(ad);
  if (!p) return (await al(BASKA, ad)).buffer;
  if (p.kayit[3] === 'sayi') return ac(p.bayt, p.kayit[4], p.kayit[5], p.kayit[6]);
  if (p.kayit[3] === 'ham') return p.bayt.slice().buffer;
  throw new Error(`${ad}: a picture and no numbers`);
}
export async function json<T = any>(ad: string): Promise<T> { return JSON.parse(new TextDecoder().decode(await ikili(ad))) as T; }
export async function yigit(ad: string): Promise<Blob> {
  const p = await paketten(ad);
  if (p && p.kayit[3] !== 'resim') throw new Error(`${ad}: no picture`);
  return p ? new Blob([p.bayt], { type: 'image/avif' }) : new Blob([await al(BASKA, ad)]);
}
/** Sheets of four numbers a point as two pictures, the first three and the fourth (none where it is full everywhere), so many sheets side by side; nothing where the data still lies there bare. */
export async function levhalar(ad: string): Promise<{ uc: Blob; dorduncu: Blob | null; en: number; boy: number; kat: number; yan: number } | null> {
  const p = await paketten(ad);
  if (!p) return null;
  if (p.kayit[3] !== 'levha') throw new Error(`${ad}: no sheets`);
  const [, , , , ilki, en, boy, kat, yan] = p.kayit, resim = (b: Uint8Array<ArrayBuffer>): Blob => new Blob([b], { type: 'image/avif' });
  return { uc: resim(p.bayt.subarray(0, ilki)), dorduncu: ilki < p.bayt.length ? resim(p.bayt.subarray(ilki)) : null, en, boy, kat, yan };
}
