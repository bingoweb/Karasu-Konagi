// K6 acceptance: an automatic walk passes every door, passage and stair of the plan in both
// directions at 30, 60 and 120 steps per second without getting stuck, falling or passing a
// wall, and a random walk finds no hole. The gate runs the short form; `pnpm run gezi:tam`
// runs the complete one (ten simulated minutes per rate and seed).
import { describe, expect, test } from 'vitest';
import { Dunya } from '../../src/yuru/dunya.ts';
import { Govde } from '../../src/yuru/govde.ts';
import type { Plan } from '../../src/yuru/plan.ts';
import { plan } from '../plan-yukle.ts';
import { adimAt, bekle, yuru, type Gezgin } from './bot.ts';
import { Denetci } from './denetci.ts';

const TAM = process.env.GEZI_TAM === '1';
const HIZLAR = [30, 60, 120] as const;

function gezgin(hz: number, x: number, y: number, z: number, yaw = 0): Gezgin {
  const dunya = new Dunya(plan);
  const govde = new Govde(dunya, { x, y, z }, yaw);
  return { dunya, govde, denetci: new Denetci(plan), hz, zaman: 0 };
}

describe('every passage, both ways', () => {
  const dunya = new Dunya(plan);
  const gecitler = dunya.gecitler.filter((g) => g.mekanlar.length === 2);
  test('the plan has passages to walk', () => expect(gecitler.length).toBeGreaterThan(20));

  for (const hz of HIZLAR) {
    test.each(gecitler.map((g) => [g.id, g] as const))(`%s at ${hz} Hz`, (_id, gecit) => {
      const [a, b] = dunya.gecitYanNoktalari(gecit.id);
      const etiket = `${gecit.id} @${hz}`;
      // A fresh world per crossing: the door starts shut and is opened by hand from whichever
      // side the body stands, at the exact point that is clear of the leaf's swing.
      for (const [bas, son] of [[a, b], [b, a]] as const) {
        const g = gezgin(hz, bas.x, bas.y, bas.z, 0);
        const kapi = g.dunya.kapilar.find((k) => k.aciklikId === gecit.id);
        if (kapi) {
          expect(kapi.acik, `${etiket}: kapı açık başladı`).toBe(false);
          g.govde.yaw = Math.atan2(gecit.merkez.x - bas.x, gecit.merkez.y - bas.y);
          bekle(g, 0.2, etiket);
          expect(g.dunya.etkilesimHedefi(g.govde)?.kapi, `${etiket}: kapı bakışla bulunamadı`).toBe(kapi);
          g.dunya.etkilesim(g.govde);
          bekle(g, 2.0, etiket);
          expect(kapi.aciklikOrani, `${etiket}: kapı açılmadı`).toBeGreaterThan(0.85);
        }
        for (const [n, ne] of [[bas.on, "kapı önüne"], [gecit.merkez, "eşiğe"], [son.on, "öbür yanın önüne"], [son, "öbür yana"]] as const) {
          expect(yuru(g, n.x, n.y, etiket, gecit.alcak), `${etiket}: ${ne} varamadı`).toBe(true);
        }
        expect(Math.abs(g.govde.konum.z - son.z), `${etiket}: yanlış katta`).toBeLessThan(0.02);
        expect(g.denetci.hatalar).toEqual([]);
      }
    });
  }
});

describe('every stair, up and down', () => {
  const dunya = new Dunya(plan);
  for (const hz of HIZLAR) {
    test.each(plan.merdivenler.map((m) => [m.id] as const))(`%s at ${hz} Hz`, (id) => {
      const [alt, ust] = dunya.merdivenUclari(id);
      const g = gezgin(hz, alt.x, alt.y, alt.z);
      for (const k of g.dunya.kapilar) k.ac(true);
      const merdiven = plan.merdivenler.find((m) => m.id === id)!;
      const etiket = `${id} @${hz}`;
      expect(yuru(g, ust.x, ust.y, etiket, merdiven.tavan_yolu), `${etiket}: çıkamadı`).toBe(true);
      expect(g.govde.konum.z).toBeCloseTo(ust.z, 2);
      expect(yuru(g, alt.x, alt.y, etiket, merdiven.tavan_yolu), `${etiket}: inemedi`).toBe(true);
      expect(g.govde.konum.z).toBeCloseTo(alt.z, 2);
      expect(g.denetci.hatalar).toEqual([]);
    });
  }
});

describe('every route of the plan, start to end', () => {
  for (const hz of HIZLAR) {
    test.each(plan.rotalar.map((r) => [r.id, r] as const))(`%s at ${hz} Hz`, (_id, rota) => {
      const dunya = new Dunya(plan);
      const yol = dunya.rotaNoktalari(rota.id);
      const ilk = yol[0]!;
      const g: Gezgin = { dunya, govde: new Govde(dunya, ilk, 0), denetci: new Denetci(plan), hz, zaman: 0 };
      for (const k of dunya.kapilar) k.ac(true);
      for (const n of yol.slice(1)) {
        expect(yuru(g, n.x, n.y, `${rota.id} @${hz}`, rota.tavan_yolu), `${rota.id} @${hz}: (${n.x}, ${n.y}) noktasına varamadı`).toBe(true);
      }
      expect(g.denetci.hatalar).toEqual([]);
    });
  }
});

/** Deterministic pseudo-random numbers (mulberry32). */
function rastgele(tohum: number): () => number {
  let a = tohum >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

describe('random walk finds no hole', () => {
  const sure = TAM ? 600 : 45;
  const tohumlar = TAM ? [1, 2, 3, 4] : [7];
  for (const hz of HIZLAR) {
    for (const tohum of tohumlar) {
      test(`${sure} simulated seconds at ${hz} Hz, seed ${tohum}`, () => {
        const r = rastgele(tohum * 7919 + hz);
        const dunya = new Dunya(plan);
        const noktalar = plan.rotalar.flatMap((rota) => dunya.rotaNoktalari(rota.id));
        for (const k of dunya.kapilar) if (r() < 0.6) k.ac(true);
        const g: Gezgin = { dunya, govde: new Govde(dunya, noktalar[0]!, 0), denetci: new Denetci(plan), hz, zaman: 0 };
        let girdi = { ileri: 0, yan: 0, egil: false, hizli: false };
        let degis = 0;
        let donus = 0;
        let tasin = 15;
        const mekanlar = new Set<string>();
        while (g.zaman < sure) {
          if (g.zaman >= tasin) {
            // A fresh start somewhere on the plan's routes keeps the walk spread over the konak.
            g.govde = new Govde(dunya, noktalar[Math.floor(r() * noktalar.length)]!, r() * Math.PI * 2);
            g.denetci.sifirla();
            tasin = g.zaman + 15;
          }
          if (g.zaman >= degis) {
            girdi = { ileri: r() < 0.8 ? 1 : r() * 2 - 1, yan: r() < 0.3 ? r() * 2 - 1 : 0, egil: r() < 0.1, hizli: r() < 0.3 };
            donus = (r() - 0.5) * 2.5;
            degis = g.zaman + 0.4 + r() * 2.5;
            if (r() < 0.5) dunya.etkilesim(g.govde);
          }
          g.govde.yaw += donus / hz;
          adimAt(g, girdi, `rastgele ${tohum} @${hz}`);
          const m = dunya.mekanBul(g.govde.konum.x, g.govde.konum.y, g.govde.konum.z);
          if (m) mekanlar.add(m.id);
          if (g.denetci.hatalar.length) break;
        }
        expect(g.denetci.hatalar).toEqual([]);
        expect(mekanlar.size, 'the random walk should cover several places').toBeGreaterThanOrEqual(3);
      }, TAM ? 180_000 : 30_000); // ten simulated minutes at 120 Hz take several real seconds
    }
  }
});

/** A small hand-made konak to prove the oracle itself: a hole, a wall with a doorway, a post, a chest. */
function dikdortgen(x0: number, y0: number, x1: number, y1: number): [number, number][] {
  return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
}

const deneme = {
  surum: 1,
  katlar: [{ id: 'zemin', ad: 'Zemin', sira: 1 }, { id: 'ust', ad: 'Üst', sira: 2 }],
  mekanlar: [
    { id: 'A1', ad: 'A1', kat: 'zemin', doseme: 0, tavan: 3, ic: true, cokgen: dikdortgen(0, 0, 10, 4.6) },
    { id: 'A2', ad: 'A2', kat: 'zemin', doseme: 0, tavan: 3, ic: true, cokgen: dikdortgen(0, 5.4, 10, 10) },
    { id: 'U', ad: 'U', kat: 'ust', doseme: 3, tavan: 6, ic: true, cokgen: dikdortgen(0, 5.5, 10, 10) },
  ],
  // One wall along y = 5, 1 m thick, with a 1 m doorway whose centre is at x = 5.
  duvarlar: [{ id: 'W', kat: 'zemin', a: [0, 5], b: [10, 5], kalinlik: 1, alt: 0, ust: 3, tur: 'tas' }],
  acikliklar: [{ id: 'K', tur: 'gecit', duvar: 'W', merkez: 5, genislik: 1, yukseklik: 2.2, esik: 0, mekanlar: ['A1', 'A2'] }],
  merdivenler: [],
  bosluklar: [{ id: 'V', kat: 'ust', cokgen: dikdortgen(7, 7, 9, 9) }],
  kirisler: [],
  direkler: [{ id: 'P', kat: 'zemin', merkez: [2, 8], boyut: 0.25 }],
  catilar: [],
  esyalar: [{ id: 'S', mekan: 'A2', ad: 'Sandık', cokgen: dikdortgen(3, 8, 4, 9), yukseklik: 0.9 }],
  rotalar: [],
  arazi: [],
} as unknown as Plan;

/** The oracle's verdict on a body standing still at (x, y, z). */
function hukum(x: number, y: number, z: number): string[] {
  const denetci = new Denetci(deneme);
  denetci.adim({ konum: { x, y, z }, yerde: true } as unknown as Govde, 1 / 60, 'deneme');
  return denetci.hatalar;
}

describe('the oracle sees what the plan forbids', () => {
  test('a foot over a stairwell hole has no floor, beside it has', () => {
    expect(hukum(8, 8, 3)).toEqual([expect.stringContaining('planda olmayan bir zeminde')]);
    expect(hukum(8, 6, 3)).toEqual([]);
  });

  test('the real stairwell V-ANA in place 12 at z = 3 is no floor', () => {
    const denetci = new Denetci(plan);
    denetci.adim({ konum: { x: 10.7, y: 7.15, z: 3 }, yerde: true } as unknown as Govde, 1 / 60, 'gerçek');
    expect(denetci.hatalar).toEqual([expect.stringContaining('planda olmayan bir zeminde')]);
  });

  test('a body whose edge, not its centre, touches a wall is a hit', () => {
    expect(hukum(2, 4.2, 0)).toEqual([]);
    expect(hukum(2, 4.35, 0)).toEqual([expect.stringContaining('W duvarına 0.15 m kaldı')]);
  });

  test('a body walks a doorway without a hit, until its edge reaches the jamb', () => {
    expect(hukum(5, 5, 0)).toEqual([]);
    expect(hukum(5.2, 5, 0)).toEqual([]);
    expect(hukum(5.3, 5, 0)).toEqual([expect.stringContaining('W duvarına 0.20 m kaldı')]);
  });

  test('a doorway footprint is a floor only near its own level', () => {
    expect(hukum(5, 5, 0.25)).toEqual([]);
    expect(hukum(5, 5, 3)).toEqual([expect.stringContaining('planda olmayan bir zeminde')]);
    expect(hukum(5, 5, 1)).toEqual([expect.stringContaining('planda olmayan bir zeminde')]);
  });

  test('posts and furniture count with the full radius too', () => {
    expect(hukum(2.3, 8, 0)).toEqual([expect.stringContaining('P engeline 0.17 m kaldı')]);
    expect(hukum(2.6, 8, 0)).toEqual([]);
    expect(hukum(4.15, 8.5, 0)).toEqual([expect.stringContaining('S engeline 0.15 m kaldı')]);
    expect(hukum(4.4, 8.5, 0)).toEqual([]);
    // Upstairs the chest below is not in the way.
    expect(hukum(4.15, 8.5, 3)).toEqual([]);
  });
});
