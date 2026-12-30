import { describe, expect, it } from 'vitest';
import { AYNA_EVRE, aynaSirasi, daginiklik, seyrekKur } from '../../src/goruntu/sira.ts';

const tur = (kac: number, donus: number, evre = 0): string[] => {
  const ne: string[] = [];
  for (let i = 0; i < kac; i++) { const s = aynaSirasi(evre, false, donus); ne.push(`${s.nesneler ? 'n' : ''}${s.isigi ? 'i' : ''}` || '-'); evre = s.sonraki; }
  return ne;
};

describe('aynadaki görüntünün sırası', () => {
  it('dururken önce nesneleri, sonra ışığı yeniler, sonra dinlenir', () => { expect(tur(2 * AYNA_EVRE, 1)).toEqual(['n', 'i', '-', 'n', 'i', '-']); });
  it('boşken hepsi bir resimde çizilir ve sıra baştan başlar', () => { expect(aynaSirasi(2, true, 1)).toEqual({ nesneler: true, isigi: true, sonraki: 0 }); });
  it('başını çevirirken dinlenmez, hızlı çevirirken her resimde bütündür', () => {
    expect(tur(4, Math.cos(4 * Math.PI / 180))).toEqual(['n', 'i', 'n', 'i']);
    expect(tur(3, Math.cos(8 * Math.PI / 180), 1)).toEqual(['ni', 'ni', 'ni']);
  });
});

describe('perde ve pozlamanın sırası', () => {
  it('ilk resimde ve istendiğinde hemen, sonra iki resimde bir toplanır', () => {
    const s = seyrekKur();
    expect([s(true, false), s(false, false), s(false, false), s(false, false), s(false, false)]).toEqual([true, false, true, false, true]);
    expect(s(false, true)).toBe(true);
  });
  it('ikinci resmin başka işi varsa üçüncüye kalır, daha fazla beklemez', () => {
    const s = seyrekKur(); s(false, true);
    expect([s(true, false), s(true, false), s(true, false), s(true, false)]).toEqual([false, false, true, false]);
  });
});

describe('yaprak kenarındaki tanenin genişliği', () => {
  it('dururken ve yavaş dönerken tamdır, hızlı dönüşte neredeyse kalkar', () => {
    expect(daginiklik(1)).toBe(1); expect(daginiklik(1.0000001)).toBe(1); expect(daginiklik(Math.cos(0.01))).toBe(1);
    expect(daginiklik(Math.cos(0.03))).toBeGreaterThan(0.3); expect(daginiklik(Math.cos(0.03))).toBeLessThan(0.8);
    expect(daginiklik(Math.cos(0.08))).toBeCloseTo(0.15); expect(daginiklik(-1)).toBeCloseTo(0.15);
  });
});
