// The shore's data as it is delivered: parts in which many files lie one after the other, and an index that says where each lies and how it is to be undone (araclar/paketle).
export type Yer = [parca: number, bas: number, boy: number];
export type Kayit = [...Yer, 'ham' | 'resim'] | [...Yer, 'sayi', ham: number, sozcuk: number, yanyana: number] | [...Yer, 'levha', ilki: number, en: number, boy: number, kat: number, yan: number];
export interface Dizin { parca: [ad: string, boy: number][]; dosya: Record<string, Kayit> }

/** Where in the one big picture sheet `i` begins: so many lie side by side, the next ones below them. */
export const levhaYeri = (i: number, yan: number, en: number, boy: number): [x: number, y: number] => [i % yan * en, Math.floor(i / yan) * boy];

/** Numbers were told as the difference from the one before them in their own channel, the channels one after the other, low bytes before high ones: `sozcuk` bytes each, so many of them together. */
export function topla(p: Uint8Array, sozcuk: number, yanyana: number): Uint8Array<ArrayBuffer> {
  if (sozcuk === 0) return new Uint8Array(p);
  const n = p.length / sozcuk, son = new Uint8Array(p.length);
  let j = 0;
  if (sozcuk === 1) {
    for (let k = 0; k < yanyana; k++) for (let i = k, v = 0; i < n; i += yanyana) { v = (v + p[j++]!) & 255; son[i] = v; }
    return son;
  }
  if (sozcuk === 2) {
    const o = new Uint16Array(son.buffer);
    for (let k = 0; k < yanyana; k++) for (let i = k, v = 0; i < n; i += yanyana, j++) { const z = p[j]! | p[n + j]! << 8; v = v + (z >>> 1 ^ -(z & 1)) & 65535; o[i] = v; }
    return son;
  }
  const o = new Uint32Array(son.buffer);
  for (let k = 0; k < yanyana; k++) for (let i = k, v = 0; i < n; i += yanyana, j++) { const z = p[j]! | p[n + j]! << 8 | p[2 * n + j]! << 16 | p[3 * n + j]! << 24; v = v + (z >>> 1 ^ -(z & 1)) | 0; o[i] = v; }
  return son;
}

export async function ac(p: Uint8Array<ArrayBuffer>, ham: number, sozcuk: number, yanyana: number): Promise<ArrayBuffer> {
  const y = new Uint8Array(await new Response(new Blob([p]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer());
  if (y.length !== ham) throw new Error(`${y.length} bytes instead of ${ham}`);
  return sozcuk === 0 ? y.buffer : topla(y, sozcuk, yanyana).buffer;
}
