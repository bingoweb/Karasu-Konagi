// Visibility by place and the loading order.
import { describe, expect, test, vi } from 'vitest';
import { ACIK_HAVA, MekanAgi, portalYakin, type Portal } from '../../src/oda/gorunurluk.ts';
import { Yukleyici } from '../../src/oda/yukleyici.ts';
import { Dunya } from '../../src/yuru/dunya.ts';
import { plan } from '../plan-yukle.ts';

describe('places seen through portals', () => {
  test('every place is linked to the open sky', () => {
    const ag = new MekanAgi(new Dunya(plan));
    const uzak = ag.uzakliklar(ACIK_HAVA);
    for (const d of ag.dugumler) expect(uzak.has(d), d).toBe(true);
  });

  test('a closed door hides the room behind it; opening it shows the room', () => {
    const dunya = new Dunya(plan);
    const ag = new MekanAgi(dunya);
    const hepsi = () => true;
    const kapi = dunya.kapilar.find((k) => k.aciklikId === 'K-LOH')!;
    expect(ag.gorunenler(ag.dugum('16'), (p) => p.id === 'K-LOH').has('17')).toBe(false);
    kapi.ac(true);
    expect(ag.gorunenler(ag.dugum('16'), (p) => p.id === 'K-LOH').has('17')).toBe(true);
    // The open door out of view (only the sofa door seen): the room stays hidden.
    expect(ag.gorunenler(ag.dugum('16'), (p) => p.id === 'K-HAR').has('17')).toBe(false);
    expect(ag.gorunenler(ag.dugum('16'), hepsi).size).toBeGreaterThan(1);
  });

  test('nailed shutters block the view, open windows show the sky', () => {
    const dunya = new Dunya(plan);
    const ag = new MekanAgi(dunya);
    for (const p of ag.portallar) {
      const a = plan.acikliklar.find((x) => x.id === p.id);
      if (a?.kepenk === 'civili' || a?.kepenk === 'kapali') expect(p.acik(), p.id).toBe(false);
      if (a?.tur === 'pencere' && a.kepenk === 'acik') expect(p.acik(), p.id).toBe(true);
    }
  });
});

describe('the portal rule of gorunenler', () => {
  /** The rule src/oyun.ts asks first of every portal: the eye within 1.2 m of the opening's centre. */
  const yakin = (x: number, y: number) => (p: Portal): boolean => portalYakin(p, x, y);

  test('the predicate is asked about portals with corners only, and only when they are open', () => {
    const dunya = new Dunya(plan);
    const ag = new MekanAgi(dunya);
    const sorulan = new Set<string>();
    const sor = (p: Portal): boolean => { sorulan.add(p.id); return false; };
    ag.gorunenler(ag.dugum('16'), sor);
    expect(sorulan.size).toBeGreaterThan(0);
    for (const id of sorulan) expect(ag.portallar.find((p) => p.id === id)!.koseler, id).not.toBeNull();
    expect(sorulan.has('K-LOH'), 'a shut door is not asked about').toBe(false);
    dunya.kapilar.find((k) => k.aciklikId === 'K-LOH')!.ac(true);
    sorulan.clear();
    ag.gorunenler(ag.dugum('16'), sor);
    expect(sorulan.has('K-LOH')).toBe(true);
  });

  test('links without corners (stairs, nesting) are always seen, whatever the view says', () => {
    const dunya = new Dunya(plan);
    for (const k of dunya.kapilar) k.ac(true);
    const ag = new MekanAgi(dunya);
    for (const bas of ag.dugumler) {
      const beklenen = new Set([bas]);
      const kuyruk = [bas];
      for (let d = kuyruk.shift(); d !== undefined; d = kuyruk.shift()) {
        for (const p of ag.komsular.get(d) ?? []) {
          const obur = p.a === d ? p.b : p.a;
          if (p.koseler === null && !beklenen.has(obur)) { beklenen.add(obur); kuyruk.push(obur); }
        }
      }
      expect([...ag.gorunenler(bas, () => false)].toSorted(), bas).toEqual([...beklenen].toSorted());
    }
  });

  test('a passage portal has the opening corners, its first and third diagonal to each other', () => {
    const dunya = new Dunya(plan);
    const ag = new MekanAgi(dunya);
    let sayi = 0;
    for (const g of dunya.gecitler.filter((p) => p.mekanlar.length === 2)) {
      // Two places of the same node (the open sky) need no portal.
      if (ag.dugum(g.mekanlar[0]!) === ag.dugum(g.mekanlar[1]!)) continue;
      const k = ag.portallar.find((p) => p.id === g.id)!.koseler!;
      sayi++;
      expect((k[0].x + k[2].x) / 2, g.id).toBeCloseTo(g.merkez.x, 9);
      expect((k[0].y + k[2].y) / 2, g.id).toBeCloseTo(g.merkez.y, 9);
      expect(Math.hypot(k[1].x - k[0].x, k[1].y - k[0].y), g.id).toBeCloseTo(g.genislik, 9);
      expect(k[2].z, g.id).toBeGreaterThan(k[0].z);
    }
    expect(sayi).toBeGreaterThan(20);
  });

  test('the 1.2 m rule: an eye near the opening sees through the open door, one farther off does not', () => {
    const dunya = new Dunya(plan);
    const ag = new MekanAgi(dunya);
    dunya.kapilar.find((k) => k.aciklikId === 'K-LOH')!.ac(true);
    const g = dunya.gecitler.find((p) => p.id === 'K-LOH')!;
    expect(ag.gorunenler(ag.dugum('16'), yakin(g.merkez.x + 1.1, g.merkez.y)).has('17')).toBe(true);
    expect(ag.gorunenler(ag.dugum('16'), yakin(g.merkez.x + 1.3, g.merkez.y)).has('17')).toBe(false);
  });
});

describe('loading places one after another', () => {
  test('seen places first, then by distance, each once', async () => {
    const ag = new MekanAgi(new Dunya(plan));
    const sira: string[] = [];
    const y = new Yukleyici(ag, async (d) => { sira.push(d); });
    const bas = ag.dugum('16');
    await y.oncelikle(new Set([bas, ag.dugum('17')]), bas);
    // The call resolves with the seen places; the rest keeps loading behind it.
    await y.bitti();
    expect(sira.slice(0, 2).toSorted()).toEqual([bas, ag.dugum('17')].toSorted());
    const uzak = ag.uzakliklar(bas);
    const sonraki = sira.slice(2).map((d) => uzak.get(d)!);
    expect(sonraki).toEqual([...sonraki].toSorted((p, q) => p - q));
    expect(new Set(sira).size).toBe(ag.dugumler.length);
    for (const d of ag.dugumler) expect(y.hazir(d)).toBe(true);
  });

  test('a failed place is reported and the rest still load', async () => {
    const ag = new MekanAgi(new Dunya(plan));
    const y = new Yukleyici(ag, async (d) => { if (d === '13') throw new Error('bozuk'); });
    await y.oncelikle(new Set(), ag.dugum('12'));
    await y.bitti();
    expect(y.durum('13')).toBe('hata');
    expect(y.hatalar).toEqual(['13: bozuk']);
    expect(y.hazir(ag.dugum('12'))).toBe(true);
  });

  test('a place the network does not know is skipped and never blocks the call', async () => {
    const ag = new MekanAgi(new Dunya(plan));
    const y = new Yukleyici(ag, async () => {});
    const bas = ag.dugum('16');
    await y.oncelikle(new Set([bas, 'yok-boyle-mekan']), bas);
    expect(y.hazir(bas)).toBe(true);
    expect(y.durum('yok-boyle-mekan')).toBe('bekliyor');
  });

  test('a failure is logged when it happens', async () => {
    const ag = new MekanAgi(new Dunya(plan));
    const kayit = vi.spyOn(console, 'error').mockImplementation(() => {});
    try {
      const y = new Yukleyici(ag, async (d) => { if (d === '13') throw new Error('bozuk'); });
      await y.oncelikle(new Set([ag.dugum('13')]), ag.dugum('13'));
      expect(kayit).toHaveBeenCalledTimes(1);
      expect(String(kayit.mock.calls[0]![0])).toContain('13: bozuk');
    } finally {
      kayit.mockRestore();
    }
  });

  test('a call made while a run is going waits until its own places are loaded', async () => {
    const ag = new MekanAgi(new Dunya(plan));
    const kapilar = new Map<string, PromiseWithResolvers<void>>();
    const kapi = (d: string): PromiseWithResolvers<void> => {
      let k = kapilar.get(d);
      if (!k) { k = Promise.withResolvers<void>(); kapilar.set(d, k); }
      return k;
    };
    const yuklenen: string[] = [];
    const y = new Yukleyici(ag, async (d) => { yuklenen.push(d); await kapi(d).promise; });
    const bosluk = () => new Promise((r) => setTimeout(r, 0));
    const merkez = ag.dugum('16');
    void y.oncelikle(new Set(), merkez);
    await bosluk();
    const aktif = yuklenen[0]!;
    expect(y.durum(aktif)).toBe('yukleniyor');

    const istenen = [ag.dugum('13'), ag.dugum('17')].filter((d) => d !== aktif);
    let bitti = false;
    void y.oncelikle(new Set(istenen), merkez).then(() => { bitti = true; });
    kapi(aktif).resolve();
    await bosluk();
    // The asked places come next, one after the other; the call stays open until the last is loaded.
    for (const [i] of istenen.entries()) {
      expect(istenen, `place ${i + 1} loaded`).toContain(yuklenen[1 + i]);
      expect(bitti, 'not while its places are still loading').toBe(false);
      kapi(yuklenen[1 + i]!).resolve();
      await bosluk();
    }
    expect(bitti).toBe(true);
    expect(istenen.every((d) => y.hazir(d))).toBe(true);
    expect(y.hazir(ag.dugum('12')), 'the rest of the queue still waits').toBe(false);
  });
});
