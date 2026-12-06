// The base for loading places one after another: what is seen loads first, then the nearest by
// link distance. Today a place is the grey geometry built from the plan; K7S swaps the loader for
// the packed models without touching the order.
import type { MekanAgi } from './gorunurluk.ts';

export type YukDurumu = 'bekliyor' | 'yukleniyor' | 'hazir' | 'hata';

export class Yukleyici {
  private readonly durumlar = new Map<string, YukDurumu>();
  /** One promise per place, settled once the place is `hazir` or `hata`. */
  private readonly sonuclar = new Map<string, PromiseWithResolvers<void>>();
  private sira: string[] = [];
  private calisiyor = false;
  private readonly ag: MekanAgi;
  private readonly yukle: (dugum: string) => Promise<void>;
  readonly hatalar: string[] = [];

  constructor(ag: MekanAgi, yukle: (dugum: string) => Promise<void>) {
    this.ag = ag;
    this.yukle = yukle;
    for (const d of ag.dugumler) {
      this.durumlar.set(d, 'bekliyor');
      this.sonuclar.set(d, Promise.withResolvers<void>());
    }
  }

  durum(dugum: string): YukDurumu { return this.durumlar.get(dugum) ?? 'bekliyor'; }
  hazir(dugum: string): boolean { return this.durum(dugum) === 'hazir'; }

  /**
   * Re-orders the queue: the seen places, then the rest nearest first from `merkez`. The promise
   * resolves when every seen place is built (or failed), also when a run was already going; the
   * rest of the queue keeps loading behind it.
   */
  async oncelikle(gorunen: ReadonlySet<string>, merkez: string): Promise<void> {
    const uzak = this.ag.uzakliklar(merkez);
    const bekleyen = [...this.durumlar].filter(([, d]) => d === 'bekliyor').map(([id]) => id);
    this.sira = bekleyen.sort((p, q) =>
      Number(gorunen.has(q)) - Number(gorunen.has(p)) || (uzak.get(p) ?? 1e9) - (uzak.get(q) ?? 1e9) || p.localeCompare(q));
    const bekleyenler = [...gorunen].flatMap((id) => this.sonuclar.get(id)?.promise ?? []);
    void this.isle();
    await Promise.all(bekleyenler);
  }

  /** Resolves when every place is built or failed. */
  async bitti(): Promise<void> {
    await Promise.all(this.sonuclar.values().map((s) => s.promise));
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
          const ileti = `${d}: ${hata instanceof Error ? hata.message : String(hata)}`;
          this.hatalar.push(ileti);
          console.error(`Place failed to load: ${ileti}`, hata);
        }
        this.sonuclar.get(d)?.resolve();
      }
    } finally {
      this.calisiyor = false;
    }
  }
}
