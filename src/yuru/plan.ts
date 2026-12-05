// The measured plan (plan/konak.json, schema plan/SEMA.md) as the walking engine reads it.
// Only the keys the engine uses are typed; the checker (plan/denetle.py) proves the rest.

export type Nokta = readonly [number, number];
export type Cokgen = readonly Nokta[];

export interface Kat { id: string; ad: string; sira: number }
export interface Mekan {
  id: string; ad: string; kat: string; doseme: number;
  tavan: number | string | null; ic: boolean; cokgen: Cokgen; icinde?: string;
}
export interface Duvar { id: string; kat: string; a: Nokta; b: Nokta; kalinlik: number; alt: number; ust: number; tur: string }
export interface Kanat { sayi: 1 | 2; mentese: 'a' | 'b'; yon: string }
export interface Aciklik {
  id: string; tur: 'kapi' | 'gecit' | 'kemer' | 'pencere' | 'mazgal' | 'acik';
  duvar: string; merkez: number; genislik: number; yukseklik: number; esik: number;
  mekanlar: readonly (string | null)[]; kanat?: Kanat; kepenk?: string;
}
export interface Merdiven {
  id: string; ad: string; tur: string; alt_mekan: string; ust_mekan: string;
  baslangic: Nokta; yon: 'D' | 'B' | 'K' | 'G'; genislik: number; riht_sayisi: number;
  riht: number; basamak: number; alt_kot: number; ust_kot: number; tavan_yolu: boolean;
}
export interface Bosluk { id: string; kat: string; cokgen: Cokgen }
export interface Kiris { id: string; kat: string; a: Nokta; b: Nokta; genislik: number; alt: number }
export interface Direk { id: string; kat: string; merkez: Nokta; boyut: number }
export interface Cati {
  id: string; tur: 'kirma' | 'duz'; dikdortgen: readonly [number, number, number, number];
  oturma: number; egim: number; sacak: number; kalinlik: number; kaplama: number;
  delikler?: readonly (readonly [number, number, number, number])[];
}
export interface Esya { id: string; mekan: string; ad: string; cokgen: Cokgen; yukseklik: number }
export type RotaNoktasi = { m: string; p: Nokta } | { merdiven: string };
export interface Rota { id: string; ad: string; tavan_yolu: boolean; noktalar: readonly RotaNoktasi[] }
export interface Arazi { id: string; tur: string; cokgen: Cokgen; kot: number }

export interface Plan {
  surum: number;
  katlar: readonly Kat[];
  mekanlar: readonly Mekan[];
  duvarlar: readonly Duvar[];
  acikliklar: readonly Aciklik[];
  merdivenler: readonly Merdiven[];
  bosluklar: readonly Bosluk[];
  kirisler: readonly Kiris[];
  direkler: readonly Direk[];
  catilar: readonly Cati[];
  esyalar: readonly Esya[];
  rotalar: readonly Rota[];
  arazi: readonly Arazi[];
}

const LISTELER = ['katlar', 'mekanlar', 'duvarlar', 'acikliklar', 'merdivenler', 'bosluklar',
  'kirisler', 'direkler', 'catilar', 'esyalar', 'rotalar', 'arazi'] as const;

/** Checks the shape the engine relies on and returns the plan typed; throws on a broken file. */
export function planOku(veri: unknown): Plan {
  if (typeof veri !== 'object' || veri === null) throw new Error('Plan bir nesne değil');
  const kayit = veri as Record<string, unknown>;
  if (kayit.surum !== 1) throw new Error(`Plan sürümü 1 değil: ${String(kayit.surum)}`);
  for (const ad of LISTELER) {
    if (!Array.isArray(kayit[ad])) throw new Error(`Planda liste eksik: ${ad}`);
  }
  const plan = veri as Plan;
  const katlar = new Set(plan.katlar.map((k) => k.id));
  for (const m of plan.mekanlar) {
    if (!katlar.has(m.kat)) throw new Error(`Mekân ${m.id}: bilinmeyen kat ${m.kat}`);
    if (m.cokgen.length < 3) throw new Error(`Mekân ${m.id}: çokgen eksik`);
  }
  const duvarlar = new Set(plan.duvarlar.map((d) => d.id));
  for (const a of plan.acikliklar) {
    if (!duvarlar.has(a.duvar)) throw new Error(`Açıklık ${a.id}: bilinmeyen duvar ${a.duvar}`);
  }
  return plan;
}

/** Unit vector of a stair's travel direction going up. */
export function merdivenYonu(yon: Merdiven['yon']): Nokta {
  switch (yon) {
    case 'D': return [1, 0];
    case 'B': return [-1, 0];
    case 'K': return [0, 1];
    case 'G': return [0, -1];
  }
}

export function noktaCokgende(x: number, y: number, cokgen: Cokgen): boolean {
  let icinde = false;
  for (let i = 0, j = cokgen.length - 1; i < cokgen.length; j = i++) {
    const [xi, yi] = cokgen[i]!;
    const [xj, yj] = cokgen[j]!;
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) icinde = !icinde;
  }
  return icinde;
}

/** Underside z of a roof at (x, y) (SEMA, Roofs), or null where the roof is absent. */
export function catiAlti(cati: Cati, x: number, y: number): number | null {
  const [x0, y0, x1, y1] = cati.dikdortgen;
  if (x < x0 - cati.sacak || x > x1 + cati.sacak || y < y0 - cati.sacak || y > y1 + cati.sacak) return null;
  for (const [a0, b0, a1, b1] of cati.delikler ?? []) {
    if (x > a0 && x < a1 && y > b0 && y < b1) return null;
  }
  if (cati.tur === 'duz') return cati.oturma - cati.kalinlik;
  const dx = Math.min(x - x0, x1 - x);
  const dy = Math.min(y - y0, y1 - y);
  const d = dx < 0 && dy < 0 ? -Math.max(-dx, -dy) : Math.min(dx, dy);
  return cati.oturma + Math.tan((cati.egim * Math.PI) / 180) * d - cati.kalinlik;
}

/** Top z of a roof at (x, y), or null where it is absent. */
export function catiUstu(cati: Cati, x: number, y: number): number | null {
  const alt = catiAlti(cati, x, y);
  return alt === null ? null : alt + cati.kalinlik + cati.kaplama;
}
