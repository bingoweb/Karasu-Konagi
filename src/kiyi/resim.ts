// Pictures as the graphics card wants them.
import { ClampToEdgeWrapping, RepeatWrapping, type Texture } from 'three/webgpu';
import { dokuYap } from '../goruntu/doku.ts';
import { ikili, yigit } from './kok.ts';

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
/** A picture's points, its first row the one at v = 0. */
const ac = (b: Blob): Promise<ImageBitmap> => createImageBitmap(b, { imageOrientation: 'flipY', colorSpaceConversion: 'none', premultiplyAlpha: 'none' });

/** A photograph, its first row at the top, as v = 0 at the bottom wants it. */
export async function foto(ad: string, renk: boolean, tekrar = true): Promise<Texture> {
  const dosya = await yigit(ad);
  return sirayla(async () => {
    const resim = await ac(dosya);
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
    const [a, b] = await Promise.all([bir, iki].map((d) => Promise.all(d.map(ac)))) as [ImageBitmap[], ImageBitmap[]];
    let t: Texture;
    try { t = dokuYap(a[0]!.width, a[0]!.height, a.map((resim, i) => ({ resim, ...(b[i] && { dorduncu: b[i] }) })), renk, true, tam); } finally { for (const r of [...a, ...b]) r.close(); }
    t.anisotropy = 16; t.wrapS = t.wrapT = RepeatWrapping;
    return t;
  });
}

/** Bare points, four bytes each, the first row at v = 0: one sheet, or several one after the other. */
export async function hamResim(ad: string, en: number, boy: number, kat: number, renk: boolean, dizi = kat > 1): Promise<Texture> {
  return hamdan(new Uint8Array(await ikili(ad)), en, boy, kat, renk, dizi);
}
export function hamdan(veri: Uint8Array<ArrayBuffer>, en: number, boy: number, kat: number, renk: boolean, dizi = kat > 1): Texture {
  return dokuYap(en, boy, Array.from({ length: kat }, (_, i) => ({ resim: veri.subarray(i * en * boy * 4, (i + 1) * en * boy * 4) })), renk, dizi);
}
