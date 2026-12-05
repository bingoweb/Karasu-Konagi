// An independent witness for the walks: it rebuilds wall bodies, passage gaps and stair treads
// straight from plan/konak.json (SEMA rules), without the engine's own code, and checks every
// step the body takes: no wall crossed, no floor that the plan does not have, no fall.
import type { Govde } from '../../src/yuru/govde.ts';
import { merdivenYonu, noktaCokgende, type Cokgen, type Plan } from '../../src/yuru/plan.ts';

interface Dikdortgen { cx: number; cy: number; ux: number; uy: number; hu: number; hv: number; alt: number; ust: number; ad: string }
/** A passage gap carries a floor only near the levels its own wall joins. */
interface GecitAlani extends Dikdortgen { seviyeler: readonly number[] }
/** A fixed solid with a convex footprint (a post or a piece of furniture). */
interface Engel { cokgen: Cokgen; alt: number; ust: number; ad: string }

/** The body's radius (docs/DESIGN.md §8) less a small tolerance: nearer than this to a solid is a hit. */
const YARICAP = 0.25;
const PAY = 0.02;
/** A doorway's footprint counts as floor this far above or below its own floor level. */
const ESIK_PAYI = 0.3;

const GECIT = new Set(['kapi', 'gecit', 'kemer']);

function icinde(r: Dikdortgen, x: number, y: number, pay: number): boolean {
  const dx = x - r.cx;
  const dy = y - r.cy;
  const u = dx * r.ux + dy * r.uy;
  const v = -dx * r.uy + dy * r.ux;
  return Math.abs(u) < r.hu - pay && Math.abs(v) < r.hv - pay;
}

/** Distance from (x, y) to the rectangle; 0 inside. */
function dikdortgenMesafesi(r: Dikdortgen, x: number, y: number): number {
  const dx = x - r.cx;
  const dy = y - r.cy;
  const u = dx * r.ux + dy * r.uy;
  const v = -dx * r.uy + dy * r.ux;
  return Math.hypot(Math.max(0, Math.abs(u) - r.hu), Math.max(0, Math.abs(v) - r.hv));
}

/** Distance from (x, y) to a convex polygon; 0 inside. */
function cokgenMesafesi(cokgen: Cokgen, x: number, y: number): number {
  if (noktaCokgende(x, y, cokgen)) return 0;
  let en = Infinity;
  for (let i = 0, j = cokgen.length - 1; i < cokgen.length; j = i++) {
    const [xi, yi] = cokgen[i]!;
    const [xj, yj] = cokgen[j]!;
    const ex = xj - xi, ey = yj - yi;
    const t = Math.max(0, Math.min(1, ((x - xi) * ex + (y - yi) * ey) / (ex * ex + ey * ey)));
    en = Math.min(en, Math.hypot(x - (xi + ex * t), y - (yi + ey * t)));
  }
  return en;
}

export class Denetci {
  readonly duvarlar: Dikdortgen[] = [];
  /** The passage gaps cut out of the walls. */
  readonly gecitAlanlari: GecitAlani[] = [];
  readonly engeller: Engel[] = [];
  readonly basamaklar: Dikdortgen[] = [];
  readonly hatalar: string[] = [];
  private onceki: { x: number; y: number; z: number } | null = null;
  private havada = 0;

  private readonly plan: Plan;

  constructor(plan: Plan) {
    this.plan = plan;
    for (const d of plan.duvarlar) {
      const L = Math.hypot(d.b[0] - d.a[0], d.b[1] - d.a[1]);
      const ux = (d.b[0] - d.a[0]) / L;
      const uy = (d.b[1] - d.a[1]) / L;
      const kesikler = plan.acikliklar
        .filter((a) => a.duvar === d.id && GECIT.has(a.tur))
        .map((a) => [a.merkez - a.genislik / 2, a.merkez + a.genislik / 2, a] as const)
        .toSorted((p, q) => p[0] - q[0]);
      let s = -d.kalinlik / 2;
      const parca = (s0: number, s1: number): void => {
        if (s1 - s0 < 1e-6) return;
        const m = (s0 + s1) / 2;
        this.duvarlar.push({ cx: d.a[0] + ux * m, cy: d.a[1] + uy * m, ux, uy, hu: (s1 - s0) / 2, hv: d.kalinlik / 2, alt: d.alt, ust: d.ust, ad: d.id });
      };
      for (const [k0, k1, a] of kesikler) {
        parca(s, k0);
        const m = (k0 + k1) / 2;
        const doseme = a.mekanlar.flatMap((id) => plan.mekanlar.filter((p) => p.id === id).map((p) => p.doseme));
        this.gecitAlanlari.push({ cx: d.a[0] + ux * m, cy: d.a[1] + uy * m, ux, uy, hu: (k1 - k0) / 2, hv: d.kalinlik / 2, alt: d.alt, ust: d.ust, ad: d.id, seviyeler: [a.esik, ...doseme] });
        s = k1;
      }
      parca(s, L + d.kalinlik / 2);
    }
    for (const m of plan.merdivenler) {
      const [ux, uy] = merdivenYonu(m.yon);
      for (let i = 1; i < m.riht_sayisi; i++) {
        const s = (i - 0.5) * m.basamak;
        const ust = m.alt_kot + i * m.riht;
        this.basamaklar.push({ cx: m.baslangic[0] + ux * s, cy: m.baslangic[1] + uy * s, ux, uy, hu: m.basamak / 2, hv: m.genislik / 2, alt: ust, ust, ad: m.id });
      }
    }
    for (const e of plan.esyalar) {
      const m = plan.mekanlar.find((p) => p.id === e.mekan);
      if (m) this.engeller.push({ cokgen: e.cokgen, alt: m.doseme, ust: m.doseme + e.yukseklik, ad: e.id });
    }
    // A post stands from the ground of its level to the highest ceiling of that level (at least 2.5 m).
    const ayniZemin = (a: string, b: string): boolean => a === b || (['dis', 'zemin'].includes(a) && ['dis', 'zemin'].includes(b));
    for (const p of plan.direkler) {
      const alt = Math.min(...plan.mekanlar.filter((m) => ayniZemin(m.kat, p.kat)).map((m) => m.doseme));
      const ust = Math.max(alt + 2.5, ...plan.mekanlar.filter((m) => m.kat === p.kat && typeof m.tavan === 'number').map((m) => m.tavan as number));
      const h = p.boyut / 2;
      const [cx, cy] = p.merkez;
      this.engeller.push({ cokgen: [[cx - h, cy - h], [cx + h, cy - h], [cx + h, cy + h], [cx - h, cy + h]], alt, ust, ad: p.id });
    }
  }

  /**
   * A plan floor at height z under the feet: within 0.17 m of the body's centre. A place's floor
   * does not exist inside a hole of its level (a stairwell); a doorway's footprint is a floor only
   * near the levels its own wall joins.
   */
  private zeminVar(x0: number, y0: number, z: number): boolean {
    const pay = 0.012;
    for (const [ox, oy] of [[0, 0], [0.17, 0], [-0.17, 0], [0, 0.17], [0, -0.17], [0.12, 0.12], [-0.12, 0.12], [0.12, -0.12], [-0.12, -0.12]] as const) {
      const x = x0 + ox, y = y0 + oy;
      if (this.plan.mekanlar.some((m) => Math.abs(m.doseme - z) < pay && noktaCokgende(x, y, m.cokgen)
        && !this.plan.bosluklar.some((h) => h.kat === m.kat && noktaCokgende(x, y, h.cokgen)))) return true;
      if (this.basamaklar.some((b) => Math.abs(b.ust - z) < pay && icinde(b, x, y, -0.02))) return true;
      if (this.gecitAlanlari.some((b) => b.seviyeler.some((s) => Math.abs(s - z) <= ESIK_PAYI) && icinde(b, x, y, -0.02))) return true;
    }
    return false;
  }

  /** Call after every simulation step. */
  adim(govde: Govde, dt: number, etiket: string): void {
    const { x, y, z } = govde.konum;
    const onceki = this.onceki;
    this.onceki = { x, y, z };
    const govdeAlt = z + 0.3;
    const govdeUst = z + 1.2;
    for (const w of this.duvarlar) {
      if (w.ust <= govdeAlt || w.alt >= govdeUst) continue;
      const uzak = dikdortgenMesafesi(w, x, y);
      if (uzak < YARICAP - PAY) { this.hata(`${etiket}: gövde ${w.ad} duvarına ${uzak.toFixed(2)} m kaldı (${x.toFixed(2)}, ${y.toFixed(2)}, ${z.toFixed(2)})`); break; }
      if (onceki && this.kesiyor(w, onceki.x, onceki.y, x, y)) { this.hata(`${etiket}: ${w.ad} duvarından geçti`); break; }
    }
    for (const e of this.engeller) {
      if (e.ust <= govdeAlt || e.alt >= govdeUst) continue;
      const uzak = cokgenMesafesi(e.cokgen, x, y);
      if (uzak < YARICAP - PAY) { this.hata(`${etiket}: gövde ${e.ad} engeline ${uzak.toFixed(2)} m kaldı (${x.toFixed(2)}, ${y.toFixed(2)}, ${z.toFixed(2)})`); break; }
    }
    if (onceki && onceki.z - z > 0.3) this.hata(`${etiket}: tek adımda ${(onceki.z - z).toFixed(2)} m düştü`);
    if (govde.yerde) {
      this.havada = 0;
      if (!this.zeminVar(x, y, z)) this.hata(`${etiket}: planda olmayan bir zeminde duruyor (${x.toFixed(2)}, ${y.toFixed(2)}, ${z.toFixed(3)})`);
    } else {
      this.havada += dt;
      if (this.havada > 0.6) this.hata(`${etiket}: 0,6 sn'den uzun havada (${x.toFixed(2)}, ${y.toFixed(2)}, ${z.toFixed(2)})`);
    }
  }

  sifirla(): void { this.onceki = null; this.havada = 0; }

  private kesiyor(w: Dikdortgen, x0: number, y0: number, x1: number, y1: number): boolean {
    for (let t = 0; t <= 1; t += 0.1) {
      if (icinde(w, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 0.02)) return true;
    }
    return false;
  }

  private hata(metin: string): void {
    if (this.hatalar.length < 20) this.hatalar.push(metin);
  }
}
