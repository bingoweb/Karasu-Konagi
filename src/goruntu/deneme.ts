import { float, uniform } from './tsl.ts';

// Numbers for which a developer may try another value in the page's address. The built game knows no such thing: there every one of them is what it is.
const sorgu = import.meta.env.DEV && typeof location === 'object' ? new URLSearchParams(location.search) : null;
export const sayi = (ad: string, yok: number): number => (sorgu ? Number(sorgu.get(ad) ?? yok) : yok);
export const sordu = (ad: string): boolean => sorgu?.has(ad) ?? false;
export const soru = (ad: string): string | null => sorgu?.get(ad) ?? null;
/** Numbers with a comma between them. */
export const sayilar = (ad: string): number[] | null => soru(ad)?.split(',').map(Number) ?? null;
/** The address asked anew without loading the page: of the names in `olur` only what `yeni` says is left. Gives the names that would need a new page. */
export function yenidenSor(yeni: string, olur: readonly string[]): string[] {
  if (!sorgu) return [];
  const kalan: string[] = [];
  for (const ad of olur) sorgu.delete(ad);
  for (const [ad, v] of new URLSearchParams(yeni)) { if (!olur.includes(ad)) { if (sorgu.get(ad) !== v) kalan.push(ad); } else if (!sorgu.has(ad)) sorgu.append(ad, v); }
  return kalan;
}
/** A number of a place's light or ground: fixed in the built game, turned by hand (`window.ayarlar`) on the page it is looked at with. */
export const ayar = (ad: string, yok: number): any => { if (!import.meta.env.DEV) return float(yok); const u = uniform(sayi(ad, yok)); ((globalThis as any).ayarlar ??= {})[ad] = u; return u; };
