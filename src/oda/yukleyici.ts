// The base for loading places one after another: what is seen loads first, then the nearest by
// link distance. Today a place is the grey geometry built from the plan; K7S swaps the loader for
// the packed models without touching the order.
import type { MekanAgi } from './gorunurluk.ts';

export type YukDurumu = 'bekliyor' | 'yukleniyor' | 'hazir' | 'hata';

export class Yukleyici {
  private readonly durumlar = new Map<string, YukDurumu>();
  private sira: string[] = [];
  private calisiyor = false;
  private readonly ag: MekanAgi;
  private readonly yukle: (dugum: string) => Promise<void>;
  readonly hatalar: string[] = [];

  constructor(ag: MekanAgi, yukle: (dugum: string) => Promise<void>) {
    this.ag = ag;
    this.yukle = yukle;
    for (const d of ag.dugumler) this.durumlar.set(d, 'bekliyor');
  }

  durum(dugum: string): YukDurumu { return this.durumlar.get(dugum) ?? 'bekliyor'; }
  hazir(dugum: string): boolean { return this.durum(dugum) === 'hazir'; }

  /** Re-orders the queue: the seen places, then the rest nearest first from `merkez`. */
  oncelikle(gorunen: ReadonlySet<string>, merkez: string): Promise<void> {
    const uzak = this.ag.uzakliklar(merkez);
    const bekleyen = [...this.durumlar].filter(([, d]) => d === 'bekliyor').map(([id]) => id);
    this.sira = bekleyen.sort((p, q) =>
      Number(gorunen.has(q)) - Number(gorunen.has(p)) || (uzak.get(p) ?? 1e9) - (uzak.get(q) ?? 1e9) || p.localeCompare(q));
    return this.isle();
  }

  private async isle(): Promise<void> {
    if (this.calisiyor) return;
    this.calisiyor = true;
    try {
      for (let d = this.sira.shift(); d !== undefined; d = this.sira.shift()) {
        if (this.durum(d) !== 'bekliyor') continue;
        this.durumlar.set(d, 'yukleniyor');
        try {
          await this.yukle(d);
          this.durumlar.set(d, 'hazir');
        } catch (hata) {
          this.durumlar.set(d, 'hata');
          this.hatalar.push(`${d}: ${hata instanceof Error ? hata.message : String(hata)}`);
        }
      }
    } finally {
      this.calisiyor = false;
    }
  }
}
