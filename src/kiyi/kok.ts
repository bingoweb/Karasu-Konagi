// Where the shore's data lies and how it comes.
export const KOK: string = import.meta.env.VITE_KIYI ?? `${import.meta.env.BASE_URL}varlik/kiyi/`;

let gelen = 0;
/** How many bytes of the shore have arrived: for the line that says it is loading. */
export const gelenBayt = (): number => gelen;

async function al(ad: string): Promise<Response> {
  const y = await fetch(ad);
  // a page that is not there may come as the site's own start page: that is no data either
  if (!y.ok || y.headers.get('content-type')?.startsWith('text/html')) throw new Error(`${ad}: ${y.status}`);
  return y;
}
export async function ikili(ad: string): Promise<ArrayBuffer> { const v = await (await al(ad)).arrayBuffer(); gelen += v.byteLength; return v; }
export async function yigit(ad: string): Promise<Blob> { const v = await (await al(ad)).blob(); gelen += v.size; return v; }
export async function json<T = any>(ad: string): Promise<T> { return (await al(ad)).json() as Promise<T>; }
