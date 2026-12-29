// The visitor's settings, kept on this device only (DESIGN §7): sound, view speed, reduced
// motion and picture quality. Nothing personal is stored.

export type Kalite = 'dusuk' | 'orta' | 'yuksek';

export interface Ayarlar {
  /** 0 … 1. */
  ses: number;
  /** View speed multiplier, 0.4 … 2.5. */
  bakisHizi: number;
  hareketiAzalt: boolean;
  /** What is heard and tells something also stands written. */
  yaziliSes: boolean;
  kalite: Kalite;
}

export const ANAHTAR = 'karasu-konagi.ayarlar';

export function varsayilanAyarlar(hareketAzaltIstegi = false): Ayarlar {
  return { ses: 0.8, bakisHizi: 1, hareketiAzalt: hareketAzaltIstegi, yaziliSes: false, kalite: 'orta' };
}

const sinirla = (v: unknown, alt: number, ust: number, yedek: number): number =>
  typeof v === 'number' && Number.isFinite(v) ? Math.min(ust, Math.max(alt, v)) : yedek;

/** Reads stored settings; anything missing or broken falls back to the default. */
export function ayarlariOku(metin: string | null, hareketAzaltIstegi = false): Ayarlar {
  const v = varsayilanAyarlar(hareketAzaltIstegi);
  if (!metin) return v;
  let kayit: unknown;
  try { kayit = JSON.parse(metin); } catch { return v; }
  if (typeof kayit !== 'object' || kayit === null) return v;
  const k = kayit as Record<string, unknown>;
  return {
    ses: sinirla(k.ses, 0, 1, v.ses),
    bakisHizi: sinirla(k.bakisHizi, 0.4, 2.5, v.bakisHizi),
    hareketiAzalt: typeof k.hareketiAzalt === 'boolean' ? k.hareketiAzalt : v.hareketiAzalt,
    yaziliSes: typeof k.yaziliSes === 'boolean' ? k.yaziliSes : v.yaziliSes,
    kalite: k.kalite === 'dusuk' || k.kalite === 'orta' || k.kalite === 'yuksek' ? k.kalite : v.kalite,
  };
}

/** Device pixel ratio cap per quality step. */
export function pikselOrani(kalite: Kalite, cihaz: number): number {
  const tavan = kalite === 'dusuk' ? 1 : kalite === 'orta' ? 1.5 : 2;
  return Math.min(cihaz, tavan);
}

/**
 * The system's reduced-motion choice went from `onceki` to `yeni`. The setting follows it only
 * while it still equals the old system value; a visitor who chose otherwise keeps their choice.
 */
export function hareketTercihiDegisti(ayarlar: Ayarlar, onceki: boolean, yeni: boolean): Ayarlar {
  return ayarlar.hareketiAzalt === onceki ? { ...ayarlar, hareketiAzalt: yeni } : ayarlar;
}
