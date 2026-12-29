// How wide one sees, and how finely the shore is drawn: as finely as this card can at the wished pace, wherever he looks.
import type { Kalite } from '../ayarlar.ts';

export const EN_AZ = 0.45, EN_COK = 1, ADIM = 0.05;
/** Seconds a picture may take. A screen of 60 Hz shows a new one after 16.7, 33.3 or 50 ms and nothing between: the middle one is right for 33.3. */
export const HEDEF: Record<Kalite, number> = { dusuk: 1 / 44, orta: 1 / 31, yuksek: 1 / 26 };
const OLCULEN = 24, ISINMA = 10, DENER = 12;  // so many pictures are timed; so many are let go by after a change; after so many quiet measures a finer one is tried again

/** From how long pictures take at one scale to the scale they should have: their cost grows with the points of the picture, and a part of it is always there. Never more than a quarter at once. */
export function yeniOlcek(olcek: number, sure: number, hedef: number): number {
  if (sure > hedef * 0.82 && sure < hedef * 1.06) return olcek;
  const istenen = olcek * Math.min(Math.max(Math.sqrt(hedef * 0.94 / sure), 0.75), 1.25);
  return Math.min(Math.max(Math.round(istenen / ADIM) * ADIM, EN_AZ), EN_COK);
}

const GENIS = 0.72;  // how far one sees aside on every metre: a 25 mm lens on a wide screen
/** How far one sees aside and up: as wide as a 25 mm lens where the screen is wide, and not through a slit where it stands upright. */
export function gorus(en: number, boy: number): { ax: number; ay: number } {
  const oran = en / boy;
  if (oran >= 1.5) { const ay = Math.max(GENIS / oran, 0.30); return { ax: ay * oran, ay }; }
  const ax = Math.max(GENIS * oran / 1.5, 0.40);
  return { ax, ay: ax / oran };
}
export function olcekKur(basla: number) {
  let olcek = basla, sureler: number[] = [], bekle = ISINMA, durgun = 0, tavan = EN_COK;
  return {
    get olcek(): number { return olcek; },
    /** Whether it has found its scale. */
    get bitti(): boolean { return durgun >= 2; },
    /** Something else is to be seen: the first pictures of it say nothing. */
    yeniden(): void { sureler = []; bekle = ISINMA; durgun = 0; },
    /** Another size or another wish: what was too slow may be right now. */
    bastan(): void { this.yeniden(); tavan = EN_COK; },
    /** One picture came `dt` seconds after the last one. Gives back the new scale if it should be another one. */
    kare(dt: number, hedef: number): number | null {
      if (bekle > 0) { bekle--; return null; }
      sureler.push(dt);
      if (sureler.length < OLCULEN) return null;
      const orta = sureler.toSorted((a, b) => a - b)[OLCULEN >> 1]!;
      sureler = [];
      // what was too slow is not tried again at once: or it would go up and down for ever between two scales, the one too slow and the other too quick
      if (orta > hedef * 1.06) tavan = Math.max(olcek - ADIM, EN_AZ);
      const yeni = Math.min(yeniOlcek(olcek, orta, hedef), tavan);
      if (Math.abs(yeni - olcek) < ADIM / 2) {
        durgun++;
        if (durgun % DENER === 0) tavan = Math.min(tavan + ADIM, EN_COK);  // he may look at something lighter by now
        return null;
      }
      olcek = yeni; bekle = ISINMA; durgun = 0;
      return olcek;
    },
  };
}
