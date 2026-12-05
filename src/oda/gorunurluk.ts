// Visibility by place: places link through passages (open when their door is open), windows
// (open unless shuttered or nailed), stairs and nesting. From the camera's place only the places
// reached through portals inside the view are drawn. The open sky is one node.
import type { Dunya, Konum } from '../yuru/dunya.ts';
import { noktaCokgende } from '../yuru/plan.ts';

export const ACIK_HAVA = 'acik-hava';

export interface Portal {
  id: string;
  a: string;
  b: string;
  /** Four corners of the opening, or null for links that are always seen (stairs, nesting). */
  koseler: readonly [Konum, Konum, Konum, Konum] | null;
  acik: () => boolean;
}

/** An eye within 1.2 m of an opening's centre sees through it whatever the frustum says (the doorway itself). */
export function portalYakin(p: Portal, x: number, y: number): boolean {
  const k = p.koseler;
  if (!k) return true;
  return Math.hypot((k[0].x + k[2].x) / 2 - x, (k[0].y + k[2].y) / 2 - y) < 1.2;
}

export class MekanAgi {
  readonly portallar: Portal[] = [];
  readonly komsular = new Map<string, Portal[]>();
  private readonly dugumu = new Map<string, string>();

  constructor(dunya: Dunya) {
    const { plan } = dunya;
    for (const m of plan.mekanlar) this.dugumu.set(m.id, m.kat === 'dis' && m.tavan === null ? ACIK_HAVA : m.id);
    for (const g of dunya.gecitler) {
      if (g.mekanlar.length !== 2) continue;
      const kapi = dunya.kapilar.find((k) => k.aciklikId === g.id);
      this.ekle({ id: g.id, a: this.dugum(g.mekanlar[0]!), b: this.dugum(g.mekanlar[1]!), koseler: koseler(g.merkez, g.u, g.genislik, g.zemin, g.ust), acik: kapi ? () => kapi.gorusAcik : () => true });
    }
    for (const a of plan.acikliklar) {
      if (a.tur !== 'pencere' && a.tur !== 'mazgal' && a.tur !== 'acik') continue;
      const d = plan.duvarlar.find((w) => w.id === a.duvar)!;
      const L = Math.hypot(d.b[0] - d.a[0], d.b[1] - d.a[1]);
      const u = [(d.b[0] - d.a[0]) / L, (d.b[1] - d.a[1]) / L] as const;
      const n = [-u[1], u[0]] as const;
      const merkez = { x: d.a[0] + u[0] * a.merkez, y: d.a[1] + u[1] * a.merkez, z: a.esik };
      const ic = plan.mekanlar.find((m) => m.id === a.mekanlar[0])!;
      const sonda = d.kalinlik / 2 + 0.1;
      const isaret = noktaCokgende(merkez.x + n[0] * sonda, merkez.y + n[1] * sonda, ic.cokgen) ? -1 : 1;
      const px = merkez.x + n[0] * sonda * isaret, py = merkez.y + n[1] * sonda * isaret;
      const karsi = plan.mekanlar.find((m) => m.kat === ic.kat && m.ic && m.id !== ic.id && noktaCokgende(px, py, m.cokgen));
      const kapali = a.kepenk === 'kapali' || a.kepenk === 'civili';
      this.ekle({ id: a.id, a: this.dugum(ic.id), b: karsi ? this.dugum(karsi.id) : ACIK_HAVA, koseler: koseler(merkez, u, a.genislik, a.esik, a.esik + a.yukseklik), acik: () => !kapali });
    }
    for (const m of plan.merdivenler) {
      this.ekle({ id: m.id, a: this.dugum(m.alt_mekan), b: this.dugum(m.ust_mekan), koseler: null, acik: () => true });
    }
    for (const m of plan.mekanlar) {
      if (m.icinde) this.ekle({ id: `icinde-${m.id}`, a: this.dugum(m.id), b: this.dugum(m.icinde), koseler: null, acik: () => true });
    }
  }

  /** The graph node of a place: its own id, or the open sky. */
  dugum(mekan: string): string { return this.dugumu.get(mekan) ?? mekan; }

  get dugumler(): string[] { return [...new Set(this.dugumu.values())]; }

  private ekle(p: Portal): void {
    if (p.a === p.b) return;
    this.portallar.push(p);
    for (const d of [p.a, p.b]) {
      const liste = this.komsular.get(d);
      if (liste) liste.push(p); else this.komsular.set(d, [p]);
    }
  }

  /** Nodes reached from `bas` through open portals that `gorulur` accepts. */
  gorunenler(bas: string, gorulur: (p: Portal) => boolean): Set<string> {
    const sonuc = new Set([bas]);
    const kuyruk = [bas];
    for (let d = kuyruk.shift(); d !== undefined; d = kuyruk.shift()) {
      for (const p of this.komsular.get(d) ?? []) {
        const obur = p.a === d ? p.b : p.a;
        if (sonuc.has(obur) || !p.acik()) continue;
        if (p.koseler && !gorulur(p)) continue;
        sonuc.add(obur);
        kuyruk.push(obur);
      }
    }
    return sonuc;
  }

  /** Every node ordered by link distance from `bas`, regardless of doors. */
  uzakliklar(bas: string): Map<string, number> {
    const sonuc = new Map([[bas, 0]]);
    const kuyruk = [bas];
    for (let d = kuyruk.shift(); d !== undefined; d = kuyruk.shift()) {
      for (const p of this.komsular.get(d) ?? []) {
        const obur = p.a === d ? p.b : p.a;
        if (sonuc.has(obur)) continue;
        sonuc.set(obur, sonuc.get(d)! + 1);
        kuyruk.push(obur);
      }
    }
    return sonuc;
  }
}

function koseler(m: Konum, u: readonly [number, number], genislik: number, alt: number, ust: number): [Konum, Konum, Konum, Konum] {
  const h = genislik / 2;
  return [
    { x: m.x - u[0] * h, y: m.y - u[1] * h, z: alt },
    { x: m.x + u[0] * h, y: m.y + u[1] * h, z: alt },
    { x: m.x + u[0] * h, y: m.y + u[1] * h, z: ust },
    { x: m.x - u[0] * h, y: m.y - u[1] * h, z: ust },
  ];
}
