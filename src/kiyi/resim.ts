// Pictures as the graphics card wants them.
import { ClampToEdgeWrapping, RepeatWrapping, type Texture } from 'three/webgpu';
import { dokuYap } from '../goruntu/doku.ts';
import { ikili, levhalar, yigit } from './kok.ts';
import { levhaYeri } from './paket.ts';

// So many are unfolded at once: each is four times its packed size until it lies on the card, and three hundred of them together fill the memory of a small machine.
const ELDE = 6;
/** Lets only so many of its jobs run at once; the others wait their turn. */
export function sirali(bos: number): <T>(is: () => Promise<T>) => Promise<T> {
  const bekleyen: (() => void)[] = [];
  return async (is) => {
    if (bos > 0) bos--; else await new Promise<void>((r) => { bekleyen.push(r); });
    try { return await is(); } finally { const s = bekleyen.shift(); if (s) s(); else bos++; }
  };
}
const sirayla = sirali(ELDE);
/** Unfolds a picture. A browser that is short of memory for a moment says that the picture cannot be read: it is asked again a little later, five times within four seconds. */
export async function coz(b: Blob, nasil: ImageBitmapOptions, ad: string): Promise<ImageBitmap> {
  for (let kez = 0; ; kez++) {
    try { return await createImageBitmap(b, { colorSpaceConversion: 'none', premultiplyAlpha: 'none', ...nasil }); } catch (hata) {
      if (kez === 5) throw new Error(`${ad}: the picture cannot be read (${b.size} bytes, ${b.type})`, { cause: hata });
      if (kez === 0) console.warn(`${ad}: the picture could not be read, asked again`);
      await new Promise<void>((r) => { setTimeout(r, 120 * 2 ** kez); });
    }
  }
}
/** A picture's points, its first row the one at v = 0. */
const ac = (b: Blob, ad: string): Promise<ImageBitmap> => coz(b, { imageOrientation: 'flipY' }, ad);

/** A photograph, its first row at the top, as v = 0 at the bottom wants it. */
export async function foto(ad: string, renk: boolean, tekrar = true): Promise<Texture> {
  const dosya = await yigit(ad);
  return sirayla(async () => {
    const resim = await ac(dosya, ad);
    let t: Texture;
    try { t = dokuYap(resim.width, resim.height, [{ resim }], renk); } finally { resim.close(); }
    t.anisotropy = 16; t.wrapS = t.wrapT = tekrar ? RepeatWrapping : ClampToEdgeWrapping;
    return t;
  });
}

/** Photographs of one size as the sheets of one texture (a card reads only so many textures at once); the fourth channel of each from another picture; `tam`: to the last number. */
export async function yigin(v: string, adlar: string[], renk: boolean, dorduncu?: string[], tam = false): Promise<Texture> {
  const [bir, iki] = await Promise.all([adlar, dorduncu ?? []].map((d) => Promise.all(d.map((ad) => yigit(v + ad))))) as [Blob[], Blob[]];
  return sirayla(async () => {
    const [a, b] = await Promise.all([bir, iki].map((d, k) => Promise.all(d.map((b, i) => ac(b, (k ? dorduncu! : adlar)[i]!))))) as [ImageBitmap[], ImageBitmap[]];
    let t: Texture;
    try { t = dokuYap(a[0]!.width, a[0]!.height, a.map((resim, i) => ({ resim, ...(b[i] && { dorduncu: b[i] }) })), renk, true, tam); } finally { for (const r of [...a, ...b]) r.close(); }
    t.anisotropy = 16; t.wrapS = t.wrapT = RepeatWrapping;
    return t;
  });
}

/** Sheets of four numbers a point, the first row at v = 0; `tam`: to the last number. */
export async function hamResim(ad: string, en: number, boy: number, kat: number, renk: boolean, dizi = kat > 1, tam = false): Promise<Texture> {
  const l = await levhalar(ad);
  if (!l) return sirayla(async () => hamdan(new Uint8Array(await ikili(ad)), en, boy, kat, renk, dizi, tam));
  if (l.en !== en || l.boy !== boy || l.kat !== kat) throw new Error(`${ad}: ${l.kat} × ${l.en} × ${l.boy}`);
  return sirayla(async () => {
    const [resim, dorduncu] = await Promise.all([l.uc, l.dorduncu].map((b) => b && coz(b, {}, ad))) as [ImageBitmap, ImageBitmap | null];
    try { return dokuYap(en, boy, Array.from({ length: kat }, (_, i) => ({ resim, ...(dorduncu && { dorduncu }), bas: levhaYeri(i, l.yan, en, boy) })), renk, dizi, tam); } finally { resim.close(); dorduncu?.close(); }
  });
}
export function hamdan(veri: Uint8Array<ArrayBuffer>, en: number, boy: number, kat: number, renk: boolean, dizi = kat > 1, tam = false): Texture {
  return dokuYap(en, boy, Array.from({ length: kat }, (_, i) => ({ resim: veri.subarray(i * en * boy * 4, (i + 1) * en * boy * 4) })), renk, dizi, tam);
}
