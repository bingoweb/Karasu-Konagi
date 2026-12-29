// Pictures as the graphics card wants them.
import { ClampToEdgeWrapping, DataArrayTexture, LinearFilter, LinearMipmapLinearFilter, NoColorSpace, RepeatWrapping, RGBAFormat, SRGBColorSpace, Texture, UnsignedByteType } from 'three/webgpu';
import { yigit } from './kok.ts';

/** A photograph, its first row at the top, as v = 0 at the bottom wants it. */
export async function foto(ad: string, renk: boolean, tekrar = true): Promise<Texture> {
  const t = new Texture(await createImageBitmap(await yigit(ad), { imageOrientation: 'flipY', colorSpaceConversion: 'none', premultiplyAlpha: 'none' }) as never);
  t.flipY = false; t.minFilter = LinearMipmapLinearFilter; t.magFilter = LinearFilter; t.generateMipmaps = true; t.anisotropy = 16;
  t.colorSpace = renk ? SRGBColorSpace : NoColorSpace; t.wrapS = t.wrapT = tekrar ? RepeatWrapping : ClampToEdgeWrapping; t.needsUpdate = true;
  return t;
}

/** Photographs of one size as the sheets of one texture (a card reads only so many textures at once); the fourth channel of each from another picture. */
export async function yigin(v: string, adlar: string[], renk: boolean, dorduncu?: string[]): Promise<DataArrayTexture> {
  const oku = async (ad: string): Promise<ImageData> => {
    const b = await createImageBitmap(await yigit(v + ad), { imageOrientation: 'flipY', colorSpaceConversion: 'none', premultiplyAlpha: 'none' }), c = new OffscreenCanvas(b.width, b.height).getContext('2d', { willReadFrequently: true })!;
    c.drawImage(b, 0, 0); b.close();
    return c.getImageData(0, 0, c.canvas.width, c.canvas.height);
  };
  const [bir, iki] = await Promise.all([Promise.all(adlar.map(oku)), Promise.all((dorduncu ?? []).map(oku))]), { width: w, height: h } = bir[0]!, veri = new Uint8Array(w * h * 4 * adlar.length);
  bir.forEach((r, i) => {
    veri.set(r.data, i * w * h * 4);
    const d = iki[i]?.data;
    if (d) for (let k = 0; k < w * h; k++) veri[(i * w * h + k) * 4 + 3] = d[4 * k]!;
  });
  const t = new DataArrayTexture(veri, w, h, adlar.length);
  t.format = RGBAFormat; t.type = UnsignedByteType; t.minFilter = LinearMipmapLinearFilter; t.magFilter = LinearFilter; t.generateMipmaps = true; t.anisotropy = 16;
  t.colorSpace = renk ? SRGBColorSpace : NoColorSpace; t.wrapS = t.wrapT = RepeatWrapping; t.needsUpdate = true;
  return t;
}
