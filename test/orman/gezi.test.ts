// The way along the forest road: the lantern ahead is never reached, nobody is walked through, and the one who stands close turns her head only once he has looked at her (docs/ODALAR.md, D2).
import { describe, expect, it } from 'vitest';
import { basi, BASLIK, cizgiKur, DONUS, DURAKLAR, ILK_METRE, ILK_SOL, SON_METRE, YOLDA, yolKur, type Isik } from '../../src/orman/gezi.ts';

// a road like the real one: it bends gently to the left
const N = 392, HER = 0.6, aci = (i: number): number => Math.PI / 2 + 0.0028 * i;
const C: [number, number][] = [[0, -11.1]], T: [number, number][] = [];
for (let i = 0; i < N; i++) { T.push([Math.cos(aci(i)), Math.sin(aci(i))]); if (i > 0) C.push([C[i - 1]![0] + T[i - 1]![0] * HER, C[i - 1]![1] + T[i - 1]![1] * HER]); }
const cizgi = cizgiKur(C, T, HER), ADIM = 1 / 30;

function yuruyen(s = ILK_METRE, sol = ILK_SOL) {
  const olaylar: string[] = [], giden: string[] = [], bas: number[] = [], yakilan: number[] = [], yol = yolKur(cizgi, { durak: () => { olaylar.push('durak'); }, fener: ([m]) => { yakilan.push(m); }, kalk: (o) => { giden.push(o.ad); }, bas: (_y, a) => { bas.push(a); }, ses: (ne) => { olaylar.push(ne); } }), yer = { s, sol };
  let t = 0, bitti = false;
  const bir = (hiz: number, donuk = 0): { fener: number; bos: number } => {
    t += ADIM; yer.s += hiz * ADIM;
    // whoever or whatever stands in his way he passes on its free side, half a metre off
    const { olu, fener } = DURAKLAR[yol.durak]!, onceki = DURAKLAR[yol.durak - 1]?.olu;
    for (const [q, r] of [[olu?.yer, 0.85], [onceki?.yer, 0.85], [fener, 0.6]] as const) if (q && Math.abs(q[0] - yer.s) < 2.4 && Math.abs(q[1] - yer.sol) < r) yer.sol += (q[1] > yer.sol ? -1 : 1) * 0.9 * ADIM;
    const p = cizgi.yeri([yer.s, yer.sol]), k = p.yon + donuk, f = cizgi.yeri(fener);
    bitti ||= yol.simdi(t, p.x, p.y, Math.cos(k), Math.sin(k)).bitti;
    return { fener: Math.hypot(f.x - p.x, f.y - p.y), bos: yol.uzak(p.x, p.y) };
  };
  return { yol, yer, olaylar, giden, bas, yakilan, bir, bitti: () => bitti };
}

describe('the line of the road', () => {
  it('knows for each place how far along and how far aside it lies', () => {
    for (const [s, sol] of [[16, -0.55], [51.3, 1.2], [90.05, -2]] as const) { const p = cizgi.yeri([s, sol]), [a, b] = cizgi.nerede(p.x, p.y); expect(a).toBeCloseTo(s, 1); expect(b).toBeCloseTo(sol, 1); }
  });
});

describe('the light of a place', () => {
  it('grows stronger only while he looks back at the swing, and passes over gently', () => {
    const y = yuruyen(); while (y.yer.s < 40) y.bir(1.3);
    for (let i = 0; i < 12 / ADIM; i++) y.bir(0);  // the fog has opened again
    const onde = { ...y.yol.isik }; let enCok = 0;
    for (let i = 0; i < 6 / ADIM; i++) { const once = y.yol.isik.gece; y.bir(0, Math.PI); enCok = Math.max(enCok, Math.abs(y.yol.isik.gece - once)); }
    expect(onde.gece).toBeCloseTo(1, 1); expect(y.yol.isik.gece).toBeCloseTo(1.35, 1); expect(y.yol.isik.poz).toBeCloseTo(0.9, 1); expect(enCok).toBeLessThan(0.02);
    for (let i = 0; i < 6 / ADIM; i++) y.bir(0);
    expect(y.yol.isik.gece).toBeCloseTo(1, 1);
  });
});

describe('his way', () => {
  it('leads past every lantern without his reaching one that burns, and ends before the crowd', () => {
    const y = yuruyen(); let yakin = Infinity, dar = Infinity, once = 0;
    for (let i = 0; i < 90 / ADIM && !y.bitti(); i++) {
      const o = y.bir(1.3), d = DURAKLAR[y.yol.durak]!;
      if (y.yol.durak === once && d.gecince === undefined && y.yol.isik.uzakta > 4) yakin = Math.min(yakin, o.fener);
      once = y.yol.durak; dar = Math.min(dar, o.bos);
    }
    expect(y.yol.durak).toBe(DURAKLAR.length - 1); expect(y.bitti()).toBe(true); expect(y.yer.s).toBeCloseTo(SON_METRE, 0);
    expect(yakin).toBeGreaterThan(2); expect(dar).toBeGreaterThan(0.2);
  });
  it('changes nothing while he stands', () => {
    const y = yuruyen(); for (let i = 0; i < 1800; i++) y.bir(0);
    expect(y.olaylar).toEqual(['durak']); expect(y.yol.yut).toBe(0);
  });
  it('lets no light jump', () => {
    const y = yuruyen(); let once: Isik = { ...y.yol.isik }; const en: Partial<Isik> = {}, olcu: Isik = { ...YOLDA, yigin: 6 };  // each measured by its usual value, the fog by how thick it gets
    for (let i = 0; i < 70 / ADIM; i++) {
      y.bir(1.3);
      for (const a of Object.keys(once) as (keyof Isik)[]) en[a] = Math.max(en[a] ?? 0, Math.abs(y.yol.isik[a] - once[a]) / Math.max(1, olcu[a]));
      once = { ...y.yol.isik };
    }
    for (const [a, v] of Object.entries(en)) expect(v, a).toBeLessThan(0.16);
  });
  it('lets him through nobody, and not through the lantern or the bonnet', () => {
    const y = yuruyen(), at = (x: { x: number; y: number }): number => y.yol.uzak(x.x, x.y);
    for (const d of DURAKLAR) {
      while (DURAKLAR[y.yol.durak] !== d) y.bir(1.3);
      expect(at(cizgi.yeri(d.fener))).toBeLessThan(0); if (d.olu) expect(at(cizgi.yeri(d.olu.yer))).toBeLessThan(0);
    }
    expect(at({ x: BASLIK[0], y: BASLIK[1] })).toBeLessThan(0);
  });
  it('takes the light from them, but nobody away before his eyes', () => {
    const y = yuruyen(), NO = 5; while (y.yol.durak <= NO) y.bir(1.3);  // the fog has just taken the lantern of the woman whose feet are bare
    const p = cizgi.yeri(DURAKLAR[NO]!.olu!.yer), kac = y.giden.length;
    expect(y.yer.s).toBeLessThan(DURAKLAR[NO]!.olu!.yer[0]); for (let i = 0; i < 120; i++) y.bir(0);
    expect(y.giden.length).toBe(kac); expect(y.yol.uzak(p.x, p.y)).toBeLessThan(0);
    y.bir(0, Math.PI); expect(y.giden.at(-1)).toBe('olu_kadin'); expect(y.yol.uzak(p.x, p.y)).toBeGreaterThan(0.5);
  });
  it('thickens and thins the fog by degrees at every place, wherever the lantern goes', () => {
    const y = yuruyen(), yogun = (x: { x: number; y: number }): number => { const f = cizgi.yeri(DURAKLAR[y.yol.durak]!.fener), o = y.yol.obur; return Math.max(Math.hypot(f.x - x.x, f.y - x.y) < 0.01 ? y.yol.isik.yigin : 0, Math.hypot(o.x - x.x, o.y - x.y) < 0.01 ? o.yigin : 0); };
    const yerler = DURAKLAR.map((d) => cizgi.yeri(d.fener)); let once = yerler.map(yogun), en = 0;
    for (let i = 0; i < 90 / ADIM && !y.bitti(); i++) { y.bir(1.3); const s = yerler.map(yogun); s.forEach((v, k) => { en = Math.max(en, Math.abs(v - once[k]!)); }); once = s; }
    expect(en).toBeLessThan(0.2);
  });
  it('keeps him on the road, and out of the lake', () => {
    const { yol } = yuruyen(), at = (s: number, sol: number): number => { const p = cizgi.yeri([s, sol]); return yol.uzak(p.x, p.y); };
    expect(at(30, 0)).toBeGreaterThan(1); expect(at(30, 2.8)).toBeLessThan(0.05); expect(at(30, -2.8)).toBeLessThan(0.05); expect(at(13, 0)).toBeLessThan(0);
  });
});

describe('the lantern at the end of the road', () => {
  const sonda = () => { const y = yuruyen(); while (y.yol.durak < DURAKLAR.length - 1) y.bir(1.3); while (y.yer.s < 93) y.bir(1.3); for (let i = 0; i < 90; i++) y.bir(0); return y; };
  it('burns behind her when he turns round, and before the crowd when he turns back', () => {
    const y = sonda(), once = y.yol.isik.uzakta; expect(once).toBeGreaterThan(20); expect(y.yakilan).toEqual([]);
    for (let i = 0; i < 60; i++) y.bir(0, Math.PI);
    expect(y.yakilan).toEqual([DURAKLAR.at(-1)!.donunce![0]]); expect(y.yol.isik.uzakta).toBeGreaterThan(once);
    for (let i = 0; i < 60; i++) y.bir(0);
    expect(y.yakilan.at(-1)).toBe(DURAKLAR.at(-1)!.fener[0]); expect(y.yol.isik.uzakta).toBeCloseTo(once, 1);
  });
  it('is dark while it is set down, and never before his eyes', () => {
    const y = sonda(); let kac = 0;
    for (let i = 0; i < 400; i++) { const k = i * 0.05; y.bir(0, k); if (y.yakilan.length === kac) continue; kac = y.yakilan.length; expect(y.yol.isik.uzakta).toBeLessThan(1); expect(Math.abs(Math.cos(k))).toBeLessThan(0.6); }
    expect(kac).toBeGreaterThan(3);
  });
});

describe('the one who stands close', () => {
  const NO = DURAKLAR.findIndex((d) => d.olu?.ad === 'olu_yakin');
  const varan = () => { const y = yuruyen(); while (y.yol.durak < NO) y.bir(1.3); while (y.yer.s < 48.2) y.bir(1.3); return y; };
  it('turns her head in jerks once his light has lain on her', () => {
    const y = varan(); for (let i = 0; i < (DONUS + 1.5) / ADIM; i++) y.bir(0);
    expect(y.olaylar.at(-1)).toBe('boyun'); expect(y.bas[0]).toBeLessThan(0.05); expect(y.bas.at(-1)).toBeCloseTo(2.435, 3);
    for (let i = 1; i < y.bas.length; i++) expect(y.bas[i]!).toBeGreaterThanOrEqual(y.bas[i - 1]!);
    expect(y.bas.filter((a, i) => i > 0 && a - y.bas[i - 1]! < 0.004).length).toBeGreaterThan(y.bas.length * 0.4);  // more than a third of the time she holds still
  });
  it('is gone when he looks back after he has looked away', () => {
    const y = varan(); for (let i = 0; i < (DONUS + 2) / ADIM; i++) y.bir(0);
    expect(y.yol.durak).toBe(NO); y.bir(0, Math.PI); expect(y.yol.durak).toBe(NO + 1); expect(y.olaylar.slice(-2)).toEqual(['gitti', 'durak']);
  });
  it('holds her head still before and after', () => { expect(basi(0)).toBe(0); expect(basi(-1)).toBe(0); expect(basi(99)).toBe(2.435); });
});
