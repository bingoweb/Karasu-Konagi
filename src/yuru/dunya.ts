// The walkable konak built from the measured plan: collision boxes, floor and ceiling lookups,
// passages, stairs and heavy doors. Pure logic, no three.js: the walks in test/gezi run on it.
import {
  catiAlti, merdivenYonu, noktaCokgende,
  type Aciklik, type Cokgen, type Mekan, type Merdiven, type Plan,
} from './plan.ts';

/** Body measures shared by the engine and its tests (docs/DESIGN.md §8). */
export const GOVDE = {
  yaricap: 0.25,
  ayakta: 1.75,
  egik: 1.25,
  gozPayi: 0.13,
  yurume: 1.3,
  hizli: 1.9,
  egikHiz: 0.75,
  hizlanma: 0.25,
  yavaslama: 0.18,
  basamak: 0.25,
  inis: 0.3,
  dusme: 0.55,
  yercekimi: 9.81,
} as const;

export interface Konum { x: number; y: number; z: number }

/** An oriented box: centre, unit axis u, half sizes along u and its normal, z range. */
export interface Kutu {
  cx: number; cy: number; c: number; s: number; hu: number; hv: number;
  alt: number; ust: number;
  /** A stair tread: a body may step onto it. */
  basilir: boolean;
  kaynak: string;
  tur: 'duvar' | 'lento' | 'esya' | 'direk' | 'kiris' | 'basamak' | 'kanat';
}

interface Yuzey { cokgen: Cokgen; z: number; oncelik: 0 | 1 | 2; delikler: Cokgen[]; kaynak: string; x0: number; y0: number; x1: number; y1: number }

export interface Gecit {
  id: string; tur: Aciklik['tur']; mekanlar: string[];
  merkez: Konum; u: readonly [number, number]; n: readonly [number, number];
  kalinlik: number; genislik: number; yukseklik: number; zemin: number; ust: number;
  /** Head room in the doorway is under standing height: the body ducks. */
  alcak: boolean;
}

const GECIT_TURLERI = new Set(['kapi', 'gecit', 'kemer']);
const HUCRE = 2;
/** One number per grid cell (cells reach ±65 km), so the per-frame lookups build no strings. */
const hucreAnahtari = (gx: number, gy: number): number => (gx + 32768) * 65536 + (gy + 32768);
/** Radius of the foot area that carries the body. */
export const AYAK = 0.15;
const BOS_GOVDELER: readonly GovdeDurumu[] = [];

export function diskKutu(k: Kutu, x: number, y: number, r: number): { nx: number; ny: number; derinlik: number } | null {
  const dx = x - k.cx;
  const dy = y - k.cy;
  const u = dx * k.c + dy * k.s;
  const v = -dx * k.s + dy * k.c;
  const cu = Math.max(-k.hu, Math.min(k.hu, u));
  const cv = Math.max(-k.hv, Math.min(k.hv, v));
  const du = u - cu;
  const dv = v - cv;
  const d2 = du * du + dv * dv;
  if (d2 >= r * r) return null;
  let nu: number;
  let nv: number;
  let derinlik: number;
  if (d2 > 1e-12) {
    const d = Math.sqrt(d2);
    nu = du / d; nv = dv / d; derinlik = r - d;
  } else {
    const pu = k.hu - Math.abs(u);
    const pv = k.hv - Math.abs(v);
    if (pu < pv) { nu = u < 0 ? -1 : 1; nv = 0; derinlik = pu + r; } else { nu = 0; nv = v < 0 ? -1 : 1; derinlik = pv + r; }
  }
  return { nx: nu * k.c - nv * k.s, ny: nu * k.s + nv * k.c, derinlik };
}

function kutuCokgen(k: Kutu): Cokgen {
  const ux = k.c * k.hu, uy = k.s * k.hu, vx = -k.s * k.hv, vy = k.c * k.hv;
  return [[k.cx - ux - vx, k.cy - uy - vy], [k.cx + ux - vx, k.cy + uy - vy], [k.cx + ux + vx, k.cy + uy + vy], [k.cx - ux + vx, k.cy - uy + vy]];
}

function yuzey(cokgen: Cokgen, z: number, oncelik: 0 | 1 | 2, kaynak: string, delikler: Cokgen[] = []): Yuzey {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const [x, y] of cokgen) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
  return { cokgen, z, oncelik, delikler, kaynak, x0, y0, x1, y1 };
}

function icindeDelikVar(s: Yuzey, x: number, y: number): boolean {
  for (const d of s.delikler) if (noktaCokgende(x, y, d)) return true;
  return false;
}

function maskelendi(adaylar: readonly Yuzey[], s: Yuzey): boolean {
  for (const o of adaylar) if (o.oncelik > s.oncelik && Math.abs(o.z - s.z) <= 0.6) return true;
  return false;
}

/** One leaf of a door, hinged on the face of the wall that looks into the place it swings into. */
export interface KanatParcasi { mx: number; my: number; kx: number; ky: number; nx: number; ny: number; uzunluk: number }

export class Kapi {
  /** 0 closed, 1 open (90°). */
  oran = 0;
  private hiz = 0;
  private hedef = 0;
  private itme = 1;
  readonly kutular: Kutu[];
  readonly aciklikId: string;
  readonly kanatlar: readonly KanatParcasi[];
  readonly alt: number;
  readonly ust: number;

  constructor(aciklikId: string, kanatlar: readonly KanatParcasi[], alt: number, ust: number) {
    this.aciklikId = aciklikId;
    this.kanatlar = kanatlar;
    this.alt = alt;
    this.ust = ust;
    this.kutular = kanatlar.map(() => ({ cx: 0, cy: 0, c: 1, s: 0, hu: 0, hv: 0.03, alt, ust, basilir: false, kaynak: aciklikId, tur: 'kanat' as const }));
    this.kutulariKur();
  }

  get acik(): boolean { return this.hedef === 1; }
  get aciklikOrani(): number { return this.oran; }
  /** Light and sight pass when the leaf is more than a hand's width open. */
  get gorusAcik(): boolean { return this.oran > 0.03; }

  ac(aninda = false): void { this.hedefle(1, aninda); }
  kapat(aninda = false): void { this.hedefle(0, aninda); }
  degistir(): void { this.hedefle(this.hedef === 1 ? 0 : 1, false); }

  private hedefle(hedef: number, aninda: boolean): void {
    if (aninda) { this.oran = hedef; this.hiz = 0; this.kutulariKur(); }
    if (this.hedef !== hedef) this.itme = 0;
    this.hedef = hedef;
  }

  /** Heavy wood: the push builds up over 0.45 s, a critically damped hinge brakes the end. */
  adim(dt: number, engel: (k: Kutu) => boolean): void {
    if (this.oran === this.hedef && this.hiz === 0) return;
    const w = 4.6;
    this.itme = Math.min(1, this.itme + dt / 0.45);
    const ivme = this.itme * w * w * (this.hedef - this.oran) - 2 * w * this.hiz;
    const oncekiOran = this.oran;
    this.hiz += ivme * dt;
    this.oran = Math.max(0, Math.min(1, this.oran + this.hiz * dt));
    if (Math.abs(this.hedef - this.oran) < 0.0005 && Math.abs(this.hiz) < 0.005) { this.oran = this.hedef; this.hiz = 0; }
    this.kutulariKur();
    if (this.kutular.some(engel)) {
      this.oran = oncekiOran;
      this.hiz = 0;
      this.itme = Math.min(this.itme, 0.3);
      this.kutulariKur();
    }
  }

  private kutulariKur(): void {
    const aci = (this.oran * Math.PI) / 2;
    const cs = Math.cos(aci), sn = Math.sin(aci);
    for (const [i, k] of this.kanatlar.entries()) {
      const dx = k.kx * cs + k.nx * sn;
      const dy = k.ky * cs + k.ny * sn;
      const kutu = this.kutular[i]!;
      const L = k.uzunluk - 0.01;
      // The leaf sits just off the wall face so a closed door never touches the jamb boxes.
      kutu.cx = k.mx + dx * (L / 2 + 0.005) + k.nx * 0.035 * cs;
      kutu.cy = k.my + dy * (L / 2 + 0.005) + k.ny * 0.035 * cs;
      kutu.c = dx; kutu.s = dy; kutu.hu = L / 2;
    }
  }
}

export interface GecitYani extends Konum { on: Konum }

export interface EtkilesimHedefi { kapi: Kapi; eylem: 'open' | 'close' }

export interface GovdeDurumu { konum: Konum; yukseklik: number; yaw: number; gozYuksekligi: number }

export class Dunya {
  readonly kutular: Kutu[] = [];
  readonly gecitler: Gecit[] = [];
  readonly kapilar: Kapi[] = [];
  private readonly yuzeyler: Yuzey[] = [];
  private readonly izgara = new Map<number, number[]>();
  private readonly yuzeyIzgarasi = new Map<number, Yuzey[]>();
  private readonly gecitHaritasi = new Map<string, Gecit>();
  /** Scratch lists of the per-frame queries: one answer lives until the next call. */
  private readonly yakinListe: Kutu[] = [];
  private readonly zeminAdaylari: Yuzey[] = [];
  private adimGovdeleri: readonly GovdeDurumu[] = [];
  private damga = 0;
  private readonly damgalar: number[] = [];
  private readonly mekanlar = new Map<string, Mekan>();
  private readonly katSira = new Map<string, number>();

  readonly plan: Plan;

  constructor(plan: Plan) {
    this.plan = plan;
    for (const m of plan.mekanlar) this.mekanlar.set(m.id, m);
    for (const k of plan.katlar) this.katSira.set(k.id, k.sira);
    this.duvarlariKur();
    this.merdivenleriKur();
    this.digerleriniKur();
    this.yuzeyleriKur();
    for (const [i, k] of this.kutular.entries()) this.izgarayaKoy(k, i);
    for (const y of this.yuzeyler) this.yuzeyiIzgarayaKoy(y);
  }

  // ---- building --------------------------------------------------------------------------

  private duvarlariKur(): void {
    const { plan } = this;
    for (const d of plan.duvarlar) {
      const L = Math.hypot(d.b[0] - d.a[0], d.b[1] - d.a[1]);
      const ux = (d.b[0] - d.a[0]) / L;
      const uy = (d.b[1] - d.a[1]) / L;
      const gecitler = plan.acikliklar.filter((a) => a.duvar === d.id && GECIT_TURLERI.has(a.tur)).sort((p, q) => p.merkez - q.merkez);
      const parca = (s0: number, s1: number, alt: number, ust: number, tur: Kutu['tur']): void => {
        if (s1 - s0 < 1e-6 || ust - alt < 1e-6) return;
        const m = (s0 + s1) / 2;
        this.kutular.push({ cx: d.a[0] + ux * m, cy: d.a[1] + uy * m, c: ux, s: uy, hu: (s1 - s0) / 2, hv: d.kalinlik / 2, alt, ust, basilir: false, kaynak: d.id, tur });
      };
      let s = -d.kalinlik / 2;
      for (const a of gecitler) {
        const k0 = a.merkez - a.genislik / 2;
        const k1 = a.merkez + a.genislik / 2;
        parca(s, k0, d.alt, d.ust, 'duvar');
        parca(k0, k1, a.esik + a.yukseklik, d.ust, 'lento');
        s = k1;
        this.gecitKur(a, d.a[0] + ux * a.merkez, d.a[1] + uy * a.merkez, [ux, uy], d.kalinlik, d.ust);
      }
      parca(s, L + d.kalinlik / 2, d.alt, d.ust, 'duvar');
    }
  }

  private gecitKur(a: Aciklik, x: number, y: number, u: readonly [number, number], t: number, duvarUst: number): void {
    const n: [number, number] = [-u[1], u[0]];
    const mekanlar = a.mekanlar.filter((m): m is string => m !== null);
    const zemin = this.gecitZemini(a, x, y, u, n, t, mekanlar);
    const gecit: Gecit = {
      id: a.id, tur: a.tur, mekanlar: mekanlar[0] === mekanlar[1] ? [mekanlar[0]!, mekanlar[0]!] : mekanlar,
      merkez: { x, y, z: zemin }, u, n, kalinlik: t, genislik: a.genislik, yukseklik: a.yukseklik, zemin,
      ust: Math.min(a.esik + a.yukseklik, duvarUst),
      alcak: a.esik + a.yukseklik - zemin < GOVDE.ayakta + 0.03,
    };
    this.gecitler.push(gecit);
    this.gecitHaritasi.set(gecit.id, gecit);
    const hu = a.genislik / 2, hv = t / 2;
    this.yuzeyler.push(yuzey(kutuCokgen({ cx: x, cy: y, c: u[0], s: u[1], hu, hv, alt: 0, ust: 0, basilir: false, kaynak: a.id, tur: 'duvar' }), zemin, 1, a.id));
    if (a.tur === 'kapi' && a.kanat) {
      const yonIsareti = this.yonIsareti(a.kanat.yon, x, y, n, t);
      const nx = n[0] * yonIsareti, ny = n[1] * yonIsareti;
      const yuz = (s: number): [number, number] => [x + u[0] * s + nx * (t / 2), y + u[1] * s + ny * (t / 2)];
      const kanatlar: KanatParcasi[] = [];
      if (a.kanat.sayi === 1) {
        const isaret = a.kanat.mentese === 'a' ? 1 : -1;
        const [mx, my] = yuz(-isaret * a.genislik / 2);
        kanatlar.push({ mx, my, kx: u[0] * isaret, ky: u[1] * isaret, nx, ny, uzunluk: a.genislik });
      } else {
        const [ax, ay] = yuz(-a.genislik / 2);
        const [bx, by] = yuz(a.genislik / 2);
        kanatlar.push({ mx: ax, my: ay, kx: u[0], ky: u[1], nx, ny, uzunluk: a.genislik / 2 });
        kanatlar.push({ mx: bx, my: by, kx: -u[0], ky: -u[1], nx, ny, uzunluk: a.genislik / 2 });
      }
      this.kapilar.push(new Kapi(a.id, kanatlar, zemin + 0.01, a.esik + a.yukseklik - 0.01));
    }
  }

  /** +1 when the place `yon` lies on the side of the normal n, otherwise -1. */
  private yonIsareti(yon: string, x: number, y: number, n: readonly [number, number], t: number): number {
    const m = this.mekanlar.get(yon);
    if (!m) throw new Error(`Kanat yönü bilinmeyen mekân: ${yon}`);
    const d = t / 2 + 0.05;
    if (noktaCokgende(x + n[0] * d, y + n[1] * d, m.cokgen)) return 1;
    if (noktaCokgende(x - n[0] * d, y - n[1] * d, m.cokgen)) return -1;
    throw new Error(`Kanat yönü ${yon} açıklığın iki yanında da değil`);
  }

  /** The floor in a doorway: SEMA's "floor under the lintel" (ROTA_BAS). */
  private gecitZemini(a: Aciklik, x: number, y: number, u: readonly [number, number], n: readonly [number, number], t: number, mekanlar: string[]): number {
    let z = a.esik;
    const gap = { cx: x, cy: y, c: u[0], s: u[1], hu: a.genislik / 2, hv: t / 2 };
    for (const m of this.plan.merdivenler) {
      const run = this.kosuKutusu(m);
      if (this.alanKesisir(gap, run)) z = Math.max(z, m.ust_kot);
    }
    const dosemeler = mekanlar.map((id) => this.mekanlar.get(id)!);
    const yuksek = dosemeler.reduce((p, q) => (q.doseme > p.doseme ? q : p));
    if (!this.merdivenDayanir(a, yuksek, x, y, u, n, t)) z = Math.max(z, yuksek.doseme);
    return z;
  }

  private merdivenDayanir(a: Aciklik, yuksek: Mekan, x: number, y: number, u: readonly [number, number], n: readonly [number, number], t: number): boolean {
    const d = t / 2 + 0.05;
    const isaret = noktaCokgende(x + n[0] * d, y + n[1] * d, yuksek.cokgen) ? 1 : -1;
    for (const m of this.plan.merdivenler) {
      if (Math.abs(m.alt_kot - a.esik) > 0.005) continue;
      const [dx, dy] = merdivenYonu(m.yon);
      if (dx * n[0] * isaret + dy * n[1] * isaret < 0.99) continue;
      const rx = m.baslangic[0] - x, ry = m.baslangic[1] - y;
      const normal = rx * n[0] * isaret + ry * n[1] * isaret;
      const yanal = Math.abs(rx * u[0] + ry * u[1]);
      if (Math.abs(normal - t / 2) <= 0.05 && yanal <= Math.max(0, m.genislik / 2 + a.genislik / 2 - Math.min(a.genislik, m.genislik) + 0.05)) return true;
    }
    return false;
  }

  private kosuKutusu(m: Merdiven): { cx: number; cy: number; c: number; s: number; hu: number; hv: number } {
    const [ux, uy] = merdivenYonu(m.yon);
    const kosu = (m.riht_sayisi - 1) * m.basamak;
    return { cx: m.baslangic[0] + ux * kosu / 2, cy: m.baslangic[1] + uy * kosu / 2, c: ux, s: uy, hu: kosu / 2, hv: m.genislik / 2 };
  }

  /** Positive-area overlap of two oriented rectangles (separating axis test). */
  private alanKesisir(p: { cx: number; cy: number; c: number; s: number; hu: number; hv: number }, q: typeof p): boolean {
    const eksenler = [[p.c, p.s], [-p.s, p.c], [q.c, q.s], [-q.s, q.c]] as const;
    const yaricap = (k: typeof p, ex: number, ey: number) => Math.abs(k.c * ex + k.s * ey) * k.hu + Math.abs(-k.s * ex + k.c * ey) * k.hv;
    for (const [ex, ey] of eksenler) {
      const uzak = Math.abs((q.cx - p.cx) * ex + (q.cy - p.cy) * ey);
      if (uzak >= yaricap(p, ex, ey) + yaricap(q, ex, ey) - 1e-6) return false;
    }
    return true;
  }

  private merdivenleriKur(): void {
    for (const m of this.plan.merdivenler) {
      const [ux, uy] = merdivenYonu(m.yon);
      for (let i = 1; i < m.riht_sayisi; i++) {
        const s = (i - 0.5) * m.basamak;
        const ust = m.alt_kot + i * m.riht;
        const kutu: Kutu = { cx: m.baslangic[0] + ux * s, cy: m.baslangic[1] + uy * s, c: ux, s: uy, hu: m.basamak / 2, hv: m.genislik / 2, alt: m.alt_kot - 0.05, ust, basilir: true, kaynak: m.id, tur: 'basamak' };
        this.kutular.push(kutu);
        this.yuzeyler.push(yuzey(kutuCokgen(kutu), ust, 2, m.id));
      }
    }
  }

  private digerleriniKur(): void {
    const { plan } = this;
    for (const e of plan.esyalar) {
      const m = this.mekanlar.get(e.mekan);
      if (!m) continue;
      this.kutular.push(this.cokgenKutusu(e.cokgen, m.doseme, m.doseme + e.yukseklik, e.id, 'esya'));
    }
    for (const p of plan.direkler) {
      const alt = Math.min(...plan.mekanlar.filter((m) => this.ayniZemin(m.kat, p.kat)).map((m) => m.doseme));
      const ust = Math.max(...plan.mekanlar.filter((m) => m.kat === p.kat && typeof m.tavan === 'number').map((m) => m.tavan as number), alt + 2.5);
      this.kutular.push({ cx: p.merkez[0], cy: p.merkez[1], c: 1, s: 0, hu: p.boyut / 2, hv: p.boyut / 2, alt, ust, basilir: false, kaynak: p.id, tur: 'direk' });
    }
    for (const k of plan.kirisler) {
      const L = Math.hypot(k.b[0] - k.a[0], k.b[1] - k.a[1]);
      const c = (k.b[0] - k.a[0]) / L, s = (k.b[1] - k.a[1]) / L;
      this.kutular.push({ cx: (k.a[0] + k.b[0]) / 2, cy: (k.a[1] + k.b[1]) / 2, c, s, hu: L / 2, hv: k.genislik / 2, alt: k.alt, ust: k.alt + 0.3, basilir: false, kaynak: k.id, tur: 'kiris' });
    }
  }

  /** Smallest oriented box around a convex polygon edge-aligned with its first edge. */
  private cokgenKutusu(cokgen: Cokgen, alt: number, ust: number, kaynak: string, tur: Kutu['tur']): Kutu {
    const [a, b] = [cokgen[0]!, cokgen[1]!];
    const L = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const c = (b[0] - a[0]) / L, s = (b[1] - a[1]) / L;
    let u0 = Infinity, u1 = -Infinity, v0 = Infinity, v1 = -Infinity;
    for (const [x, y] of cokgen) {
      const u = x * c + y * s, v = -x * s + y * c;
      u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, v); v1 = Math.max(v1, v);
    }
    const um = (u0 + u1) / 2, vm = (v0 + v1) / 2;
    return { cx: um * c - vm * s, cy: um * s + vm * c, c, s, hu: (u1 - u0) / 2, hv: (v1 - v0) / 2, alt, ust, basilir: false, kaynak, tur };
  }

  private ayniZemin(a: string, b: string): boolean {
    return a === b || ((a === 'dis' || a === 'zemin') && (b === 'dis' || b === 'zemin'));
  }

  private yuzeyleriKur(): void {
    for (const m of this.plan.mekanlar) {
      const delikler = this.plan.bosluklar.filter((b) => b.kat === m.kat).map((b) => b.cokgen);
      this.yuzeyler.push(yuzey(m.cokgen, m.doseme, 0, m.id, delikler));
    }
  }

  private izgarayaKoy(k: Kutu, i: number): void {
    const r = Math.hypot(k.hu, k.hv);
    for (let gx = Math.floor((k.cx - r) / HUCRE); gx <= Math.floor((k.cx + r) / HUCRE); gx++) {
      for (let gy = Math.floor((k.cy - r) / HUCRE); gy <= Math.floor((k.cy + r) / HUCRE); gy++) {
        const anahtar = hucreAnahtari(gx, gy);
        const liste = this.izgara.get(anahtar);
        if (liste) liste.push(i); else this.izgara.set(anahtar, [i]);
      }
    }
    this.damgalar.push(0);
  }

  /** A floor surface is listed in every cell its bounding box reaches (with the query's own tolerance). */
  private yuzeyiIzgarayaKoy(y: Yuzey): void {
    for (let gx = Math.floor((y.x0 - 1e-9) / HUCRE); gx <= Math.floor((y.x1 + 1e-9) / HUCRE); gx++) {
      for (let gy = Math.floor((y.y0 - 1e-9) / HUCRE); gy <= Math.floor((y.y1 + 1e-9) / HUCRE); gy++) {
        const anahtar = hucreAnahtari(gx, gy);
        const liste = this.yuzeyIzgarasi.get(anahtar);
        if (liste) liste.push(y); else this.yuzeyIzgarasi.set(anahtar, [y]);
      }
    }
  }

  // ---- queries ---------------------------------------------------------------------------

  /**
   * Every box (doors included) near a disc, each once. The list is reused: it holds this answer
   * until the next call, so a caller must finish with it (or copy it) before asking again.
   */
  yakinKutular(x: number, y: number, r: number): readonly Kutu[] {
    const sonuc = this.yakinListe;
    sonuc.length = 0;
    this.damga++;
    for (let gx = Math.floor((x - r) / HUCRE); gx <= Math.floor((x + r) / HUCRE); gx++) {
      for (let gy = Math.floor((y - r) / HUCRE); gy <= Math.floor((y + r) / HUCRE); gy++) {
        const liste = this.izgara.get(hucreAnahtari(gx, gy));
        if (!liste) continue;
        for (const i of liste) {
          if (this.damgalar[i] === this.damga) continue;
          this.damgalar[i] = this.damga;
          sonuc.push(this.kutular[i]!);
        }
      }
    }
    for (const kapi of this.kapilar) {
      for (const k of kapi.kutular) {
        if (Math.abs(k.cx - x) < k.hu + r + 0.1 && Math.abs(k.cy - y) < k.hu + r + 0.1) sonuc.push(k);
      }
    }
    return sonuc;
  }

  /** The passage of an opening by its id. */
  gecit(id: string): Gecit | undefined { return this.gecitHaritasi.get(id); }

  /** Does box k stop a body standing with its feet at z (it ducks to the crouch height)? */
  engelMi(k: Kutu, z: number): boolean {
    const alt = k.basilir ? z + GOVDE.basamak + 1e-6 : z + 0.02;
    return k.ust > alt && k.alt < z + GOVDE.egik;
  }

  /** The highest plan floor at (x, y) not above `ust`; null where there is none. */
  zemin(x: number, y: number, ust: number): number | null {
    const adaylar = this.zeminAdaylari;
    adaylar.length = 0;
    const liste = this.yuzeyIzgarasi.get(hucreAnahtari(Math.floor(x / HUCRE), Math.floor(y / HUCRE)));
    if (!liste) return null;
    for (const s of liste) {
      if (x < s.x0 - 1e-9 || x > s.x1 + 1e-9 || y < s.y0 - 1e-9 || y > s.y1 + 1e-9) continue;
      if (!noktaCokgende(x, y, s.cokgen) || icindeDelikVar(s, x, y)) continue;
      adaylar.push(s);
    }
    let enIyi: number | null = null;
    for (const s of adaylar) {
      if (s.z > ust + 1e-9) continue;
      // A tread or a doorway masks the plain floor of the same height band under it.
      if (maskelendi(adaylar, s)) continue;
      if (enIyi === null || s.z > enIyi) enIyi = s.z;
    }
    return enIyi;
  }

  /**
   * The floor the feet can stand on: the highest plan floor under the foot area (the centre and
   * eight points `AYAK` around it), not above `ust`. A foot reaches the next tread before the
   * body's centre does.
   */
  destek(x: number, y: number, ust: number): number | null {
    let enIyi = this.zemin(x, y, ust);
    for (let i = 0; i < 8; i++) {
      const a = (i * Math.PI) / 4;
      const z = this.zemin(x + Math.cos(a) * AYAK, y + Math.sin(a) * AYAK, ust);
      if (z !== null && (enIyi === null || z > enIyi)) enIyi = z;
    }
    return enIyi;
  }

  /** The place a body with feet at z stands in. */
  mekanBul(x: number, y: number, z: number): Mekan | undefined {
    let enIyi: Mekan | undefined;
    for (const m of this.plan.mekanlar) {
      if (m.doseme > z + 0.3 || !noktaCokgende(x, y, m.cokgen)) continue;
      if (!enIyi || m.doseme > enIyi.doseme + 0.001 || (Math.abs(m.doseme - enIyi.doseme) <= 0.001 && m.icinde === enIyi.id)) enIyi = m;
    }
    return enIyi;
  }

  /** The ceiling over (x, y) for a body with feet at z (SEMA: "Ceiling at (x, y) from level K"). */
  tavan(x: number, y: number, z: number): number {
    const m = this.mekanBul(x, y, z);
    if (!m) return Infinity;
    return this.mekanTavani(m, x, y);
  }

  private mekanTavani(m: Mekan, x: number, y: number): number {
    const sira = this.katSira.get(m.kat) ?? 0;
    if (m.kat !== 'dis') {
      const ustKat = this.plan.katlar.find((k) => k.sira === sira + 1);
      if (ustKat && this.plan.bosluklar.some((b) => b.kat === ustKat.id && noktaCokgende(x, y, b.cokgen))) {
        const ustMekan = this.plan.mekanlar
          .filter((o) => o.kat === ustKat.id && noktaCokgende(x, y, o.cokgen))
          .sort((p, q) => (p.icinde ? -1 : 0) - (q.icinde ? -1 : 0))[0];
        if (ustMekan) return this.mekanTavani(ustMekan, x, y);
      }
    }
    if (m.tavan === null) return Infinity;
    if (typeof m.tavan === 'number') return m.tavan;
    const id = m.tavan.replace(/^cati:/, '');
    const cati = this.plan.catilar.find((c) => c.id === id);
    if (!cati) throw new Error(`Mekân ${m.id}: bilinmeyen çatı ${id}`);
    return catiAlti(cati, x, y) ?? Infinity;
  }

  /** Free height over (x, y) for a body with feet at z: ceiling, beams and lintels above it. */
  basUstu(x: number, y: number, z: number, r: number): number {
    let ust = this.tavan(x, y, z);
    for (const k of this.yakinKutular(x, y, r)) {
      if (k.alt < z + GOVDE.egik - 1e-6 || k.alt >= ust) continue;
      if (diskKutu(k, x, y, r)) ust = k.alt;
    }
    return ust - z;
  }

  /** Does a disc at (x, y) with feet at z touch anything that stops it? */
  carpisir(x: number, y: number, z: number, r: number = GOVDE.yaricap): boolean {
    for (const k of this.yakinKutular(x, y, r)) {
      if (this.engelMi(k, z) && diskKutu(k, x, y, r - 1e-4)) return true;
    }
    return false;
  }

  govdeCarpisiyor(g: GovdeDurumu): boolean {
    return this.carpisir(g.konum.x, g.konum.y, g.konum.z);
  }

  // ---- doors and interaction -------------------------------------------------------------

  /** Is a door leaf blocked by one of the bodies of the current step? One function for every frame. */
  private readonly kapiEngeli = (k: Kutu): boolean => {
    for (const g of this.adimGovdeleri) {
      const z = g.konum.z;
      if (k.ust <= z + 0.02 || k.alt >= z + g.yukseklik) continue;
      if (diskKutu(k, g.konum.x, g.konum.y, GOVDE.yaricap + 0.01) !== null) return true;
    }
    return false;
  };

  adim(dt: number, govdeler: readonly GovdeDurumu[]): void {
    this.adimGovdeleri = govdeler;
    for (const kapi of this.kapilar) kapi.adim(dt, this.kapiEngeli);
    this.adimGovdeleri = BOS_GOVDELER;
  }

  /** The door the eye looks at within reach (E, click or tap acts on it). */
  etkilesimHedefi(g: GovdeDurumu): EtkilesimHedefi | null {
    const fx = Math.sin(g.yaw), fy = Math.cos(g.yaw);
    let enIyi: { kapi: Kapi; puan: number } | null = null;
    for (const kapi of this.kapilar) {
      const gecit = this.gecitHaritasi.get(kapi.aciklikId)!;
      const dx = gecit.merkez.x - g.konum.x, dy = gecit.merkez.y - g.konum.y;
      const d = Math.hypot(dx, dy);
      if (d > 2.0 || d < 1e-6) continue;
      const goz = g.konum.z + g.gozYuksekligi;
      if (goz < gecit.zemin - 0.2 || goz > gecit.ust + 1.0) continue;
      const kos = (dx * fx + dy * fy) / d;
      if (kos < Math.cos((40 * Math.PI) / 180)) continue;
      if (!this.gorusSerbest(g.konum.x, g.konum.y, gecit.merkez.x, gecit.merkez.y, gecit.zemin + 1.0, kapi.kutular)) continue;
      const puan = d * (2 - kos);
      if (!enIyi || puan < enIyi.puan) enIyi = { kapi, puan };
    }
    return enIyi ? { kapi: enIyi.kapi, eylem: enIyi.kapi.acik ? 'close' : 'open' } : null;
  }

  etkilesim(g: GovdeDurumu): EtkilesimHedefi | null {
    const hedef = this.etkilesimHedefi(g);
    hedef?.kapi.degistir();
    return hedef;
  }

  // ---- points for walks and spawning -----------------------------------------------------

  /**
   * A standing point on each side of a passage, ordered as the plan's `mekanlar`: on the floor of
   * that side's place (past any stair that leads to the doorway), clear of every leaf's swing, with
   * `on` the point just in front of the doorway on the passage axis.
   */
  gecitYanNoktalari(id: string): [GecitYani, GecitYani] {
    const g = this.gecitHaritasi.get(id);
    if (!g) throw new Error(`Bilinmeyen geçit: ${id}`);
    const kapi = this.kapilar.find((k) => k.aciklikId === id);
    const eskiOran = kapi?.aciklikOrani ?? 0;
    kapi?.ac(true);
    try {
      const yan = (isaret: number): GecitYani => {
        const nx = g.n[0] * isaret, ny = g.n[1] * isaret;
        const sonda = g.kalinlik / 2 + 0.05;
        const mekan = g.mekanlar.map((m) => this.mekanlar.get(m)!).filter((m) => noktaCokgende(g.merkez.x + nx * sonda, g.merkez.y + ny * sonda, m.cokgen))
          .sort((p, q) => Number(q.icinde !== undefined) - Number(p.icinde !== undefined))[0];
        if (!mekan) throw new Error(`${id}: ${isaret > 0 ? 'ön' : 'arka'} yanda mekân yok`);
        const onD = g.kalinlik / 2 + GOVDE.yaricap + 0.2;
        const on = { x: g.merkez.x + nx * onD, y: g.merkez.y + ny * onD, z: 0 };
        on.z = this.zemin(on.x, on.y, g.zemin + GOVDE.basamak + 0.01) ?? g.zemin;
        // Lateral offsets lean away from the hinges of a single leaf.
        const tek = kapi?.kanatlar.length === 1 ? kapi.kanatlar[0]! : null;
        const serbest = tek ? Math.sign(tek.kx * g.u[0] + tek.ky * g.u[1]) : 1;
        const yanlar = [0, 0.3, 0.6, 0.9, 1.2].flatMap((l) => (tek || l === 0 ? [l * serbest] : [l, -l]));
        for (let d = g.kalinlik / 2 + 0.6; d <= g.kalinlik / 2 + 6; d += 0.1) {
          for (const l of yanlar) {
            const x = g.merkez.x + nx * d + g.u[0] * l, y = g.merkez.y + ny * d + g.u[1] * l;
            if (!noktaCokgende(x, y, mekan.cokgen)) continue;
            const z = this.zemin(x, y, mekan.doseme + 0.01);
            if (z === null || Math.abs(z - mekan.doseme) > 0.005 || !this.duzZemin(x, y, mekan.doseme)) continue;
            if (this.carpisir(x, y, z, GOVDE.yaricap + 0.05)) continue;
            if (kapi?.kanatlar.some((k) => Math.hypot(x - k.mx, y - k.my) < k.uzunluk + GOVDE.yaricap + 0.1)) continue;
            if (l !== 0 && !this.yolSerbest(x, y, on.x, on.y, z)) continue;
            return { x, y, z, on };
          }
        }
        throw new Error(`${id}: ${isaret > 0 ? 'ön' : 'arka'} yanda duracak boş yer yok`);
      };
      const on = yan(1), arka = yan(-1);
      const m0 = g.mekanlar[0]!;
      const onMekan = this.mekanBul(on.x, on.y, on.z);
      return onMekan?.id === m0 || onMekan?.icinde === m0 ? [on, arka] : [arka, on];
    } finally {
      if (kapi && eskiOran === 0) kapi.kapat(true);
    }
  }

  /** No step up or down within 0.45 m of (x, y): a body there stands at z for sure. */
  private duzZemin(x: number, y: number, z: number): boolean {
    for (let i = 0; i < 8; i++) {
      const a = (i * Math.PI) / 4;
      if (this.destek(x + Math.cos(a) * 0.3, y + Math.sin(a) * 0.3, z + 1) !== z) return false;
    }
    return this.destek(x, y, z + 1) === z;
  }

  /** A sight line at height z meets no fixed body (the target door's own leaves aside): no door is worked through a wall. */
  private gorusSerbest(x0: number, y0: number, x1: number, y1: number, z: number, haric: readonly Kutu[]): boolean {
    const n = Math.ceil(Math.hypot(x1 - x0, y1 - y0) / 0.05);
    for (let i = 1; i < n; i++) {
      const x = x0 + ((x1 - x0) * i) / n, y = y0 + ((y1 - y0) * i) / n;
      for (const k of this.yakinKutular(x, y, 0.01)) {
        if (haric.includes(k) || k.alt > z || k.ust < z) continue;
        if (diskKutu(k, x, y, 0.001)) return false;
      }
    }
    return true;
  }

  /** A straight walk on one floor height meets nothing. */
  private yolSerbest(x0: number, y0: number, x1: number, y1: number, z: number): boolean {
    const n = Math.ceil(Math.hypot(x1 - x0, y1 - y0) / 0.05);
    for (let i = 0; i <= n; i++) {
      const x = x0 + ((x1 - x0) * i) / n, y = y0 + ((y1 - y0) * i) / n;
      if (this.carpisir(x, y, z)) return false;
    }
    return true;
  }

  /** A point inside the swing of a door's first leaf on the side it opens into. */
  kanatIciNokta(id: string): Konum {
    const kapi = this.kapilar.find((k) => k.aciklikId === id);
    if (!kapi) throw new Error(`Kanatsız açıklık: ${id}`);
    const k = kapi.kanatlar[0]!;
    const x = k.mx + k.kx * k.uzunluk * 0.5 + k.nx * k.uzunluk * 0.55;
    const y = k.my + k.ky * k.uzunluk * 0.5 + k.ny * k.uzunluk * 0.55;
    const z = this.zemin(x, y, kapi.alt + 0.3);
    if (z === null) throw new Error(`${id}: kanat önünde zemin yok`);
    return { x, y, z };
  }

  /** Standing points one metre before the first riser and one metre past the last. */
  merdivenUclari(id: string): [Konum, Konum] {
    const m = this.plan.merdivenler.find((p) => p.id === id);
    if (!m) throw new Error(`Bilinmeyen merdiven: ${id}`);
    const [ux, uy] = merdivenYonu(m.yon);
    const kosu = (m.riht_sayisi - 1) * m.basamak;
    const alt = { x: m.baslangic[0] - ux * 1.0, y: m.baslangic[1] - uy * 1.0, z: m.alt_kot };
    const ust = { x: m.baslangic[0] + ux * (kosu + 1.0), y: m.baslangic[1] + uy * (kosu + 1.0), z: m.ust_kot };
    for (const p of [alt, ust]) {
      const z = this.zemin(p.x, p.y, p.z + 0.01);
      if (z === null || Math.abs(z - p.z) > 0.005) throw new Error(`${id}: sahanlıkta zemin yok (${p.x}, ${p.y})`);
    }
    return [alt, ust];
  }

  /** The points of a plan route with their floor heights (stair items are skipped: the points around them are its ends). */
  rotaNoktalari(id: string): Konum[] {
    const r = this.plan.rotalar.find((p) => p.id === id);
    if (!r) throw new Error(`Bilinmeyen rota: ${id}`);
    const sonuc: Konum[] = [];
    for (const n of r.noktalar) {
      if (!('m' in n)) continue;
      const m = this.mekanlar.get(n.m)!;
      const z = this.zemin(n.p[0], n.p[1], m.doseme + 0.01);
      if (z === null) throw new Error(`${id}: (${n.p[0]}, ${n.p[1]}) noktasında zemin yok`);
      sonuc.push({ x: n.p[0], y: n.p[1], z });
    }
    return sonuc;
  }

  mekan(id: string): Mekan | undefined { return this.mekanlar.get(id); }
}
