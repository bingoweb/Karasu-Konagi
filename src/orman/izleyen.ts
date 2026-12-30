// The one who comes after him on the forest road: the covered woman he has walked past first. He never sees her come. Whenever he has looked elsewhere and looks back again, she stands beside a tree nearer to him, her back turned, as all of them must (docs/ODALAR.md, D2).
import type { Cizgi, Yer } from './gezi.ts';
import type { Duran } from './oluler.ts';

/** Where she stands, metres along the road and to its left: beside one trunk after the other, and at last in the middle of the road he has come by. */
export const DURDUGU: readonly Yer[] = [[29.9, -4.25], [41.8, 5.3], [50.2, 7.6], [58.6, -6.1], [65.2, 9.2], [83.2, 8.8], [84.6, -0.25]];
/** She keeps so far behind him, metres along the road; and only when he has looked elsewhere for so long (s) has she come nearer. */
export const ARDINDA = 7.6, GOZDEN_IRAK = 0.7;
const GORUR = 0.2;  // the cosine of the widest angle at which something still stands in the corner of his eye
const ENI = 0.40;  // nobody gets nearer to her than this, metres

export function izleyenKur(cizgi: Cizgi) {
  const yerler = DURDUGU.map((y) => cizgi.yeri(y));
  let kacinci = -1, gormedi = 0;
  return {
    /** By which of her places she stands; −1: she has not come yet. */
    get kacinci(): number { return kacinci; },
    /** How much of the way to her is free. */
    uzak(x: number, y: number): number { const p = yerler[kacinci]; return p ? Math.hypot(x - p.x, y - p.y) - ENI : Infinity; },
    /** One moment: how far along the road he is, where his eyes are and what way they look (a unit vector on the ground plan). Where she stands from now on and what way she looks (radians from +x), if that is new. */
    simdi(dt: number, s: number, x: number, y: number, bx: number, by: number): { x: number; y: number; bakar: number } | null {
      const gorur = (i: number): boolean => { const p = yerler[i]; if (!p) return false; const dx = p.x - x, dy = p.y - y; return (dx * bx + dy * by) / (Math.hypot(dx, dy) || 1) > GORUR; };
      let yeni = kacinci; while (yeni + 1 < DURDUGU.length && DURDUGU[yeni + 1]![0] < s - ARDINDA) yeni++;
      gormedi = yeni > kacinci && !gorur(kacinci) && !gorur(yeni) ? gormedi + dt : 0;
      if (gormedi < GOZDEN_IRAK) return null;
      gormedi = 0; kacinci = yeni; const p = yerler[yeni]!; return { x: p.x, y: p.y, bakar: Math.atan2(p.y - y, p.x - x) };
    },
  };
}

const SAPAR = 0.35, ARALIK = 0.2;  // radians by which one's back may miss him before he or she is turned; seconds between two of them
/** Those who stand beside the trunks may not show him their faces either: once he has passed and looked elsewhere, each of them has turned her back to where he is now. None ever turns while he looks. */
export function donenlerKur(cizgi: Cizgi, duranlar: readonly Duran[]) {
  const kacinci: Record<string, number> = {}, hepsi = duranlar.map(([ad, s, sol, donuk, boy]) => { const p = cizgi.yeri([s, sol]); return { ad, hangi: kacinci[ad] = (kacinci[ad] ?? 0) + 1, x: p.x, y: p.y, boy, donuk, bakar: p.yon + donuk, gormedi: 0 }; });
  let bekler = 0;
  return {
    hepsi,
    /** One moment; who has turned round just now, if anybody has. */
    simdi(dt: number, x: number, y: number, bx: number, by: number): (typeof hepsi)[number] | null {
      bekler -= dt; let secilen = null;
      for (const o of hepsi) {
        const dx = o.x - x, dy = o.y - y, u = Math.hypot(dx, dy) || 1; o.gormedi = (dx * bx + dy * by) / u > GORUR ? 0 : o.gormedi + dt;
        if (secilen || bekler > 0 || o.gormedi < GOZDEN_IRAK || u > 45) continue;
        const yeni = Math.atan2(dy, dx) + o.donuk; if (Math.cos(yeni - o.bakar) < Math.cos(SAPAR)) { o.bakar = yeni; secilen = o; }
      }
      if (secilen) bekler = ARALIK;
      return secilen;
    },
  };
}
