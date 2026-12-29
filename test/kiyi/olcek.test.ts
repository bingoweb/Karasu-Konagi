// How finely the shore is drawn follows what the card can do; how wide one sees follows the window.
import { describe, expect, test } from 'vitest';
import { ADIM, EN_AZ, EN_COK, gorus, HEDEF, olcekKur, yeniOlcek } from '../../src/kiyi/olcek.ts';

describe('the scale at which things are drawn', () => {
  test('stays where the pace is right', () => {
    expect(yeniOlcek(0.7, HEDEF.orta, HEDEF.orta)).toBe(0.7);
    expect(yeniOlcek(0.7, HEDEF.orta * 0.85, HEDEF.orta)).toBe(0.7);
  });
  test('falls where pictures come too slowly and rises where there is time left, at most by a quarter at once', () => {
    expect(yeniOlcek(0.8, HEDEF.orta * 1.4, HEDEF.orta)).toBeLessThan(0.8);
    expect(yeniOlcek(0.8, HEDEF.orta * 9, HEDEF.orta)).toBeGreaterThanOrEqual(0.8 * 0.75 - ADIM);
    expect(yeniOlcek(0.6, HEDEF.orta * 0.3, HEDEF.orta)).toBeGreaterThan(0.6);
    expect(yeniOlcek(0.6, HEDEF.orta * 0.01, HEDEF.orta)).toBeLessThanOrEqual(0.6 * 1.25 + ADIM);
  });
  test('never leaves its bounds', () => {
    let k = 1;
    for (let i = 0; i < 20; i++) k = yeniOlcek(k, 1, HEDEF.yuksek);
    expect(k).toBe(EN_AZ);
    for (let i = 0; i < 20; i++) k = yeniOlcek(k, 0.001, HEDEF.dusuk);
    expect(k).toBe(EN_COK);
  });
  test('finds a card its scale: one whose pictures cost by their points comes to rest near the wished pace', () => {
    const o = olcekKur(0.65), sure = (k: number): number => 0.006 + 0.05 * k * k;
    let kez = 0;
    for (let i = 0; i < 2000 && !o.bitti; i++) if (o.kare(sure(o.olcek), HEDEF.orta) !== null) kez++;
    expect(o.bitti).toBe(true);
    expect(sure(o.olcek)).toBeLessThan(HEDEF.orta * 1.06);
    expect(kez).toBeLessThan(6);
  });
  test.each(['dusuk', 'orta', 'yuksek'] as const)('comes to rest on a screen of 60 Hz, which shows a picture only every 16.7, 33.3 or 50 ms: %s', (kalite) => {
    for (const birim of [0.01, 0.03, 0.05, 0.08, 0.12]) {
      const o = olcekKur(0.65), sure = (k: number): number => Math.ceil((0.006 + birim * k * k) * 60 - 1e-9) / 60;
      let kez = 0;
      for (let i = 0; i < 2000 && !o.bitti; i++) if (o.kare(sure(o.olcek), HEDEF[kalite]) !== null) kez++;
      expect(o.bitti).toBe(true); expect(kez).toBeLessThan(7);
      if (o.olcek > EN_AZ + ADIM / 2) expect(sure(o.olcek)).toBeLessThan(HEDEF[kalite] * 1.06);
    }
  });
  test('follows him: coarser where much is to be seen, finer again where there is less', () => {
    const o = olcekKur(0.7), bak = (birim: number, kac: number): number => { for (let i = 0; i < kac; i++) o.kare(0.008 + birim * o.olcek ** 2, HEDEF.orta); return o.olcek; };
    const hafif = bak(0.03, 1200), agir = bak(0.09, 1200);
    expect(agir).toBeLessThan(hafif); expect(0.008 + 0.09 * agir ** 2).toBeLessThan(HEDEF.orta * 1.06);
    expect(bak(0.03, 6000)).toBeGreaterThan(agir);
  });
  test('one picture that got stuck changes nothing', () => {
    const o = olcekKur(0.7);
    for (let i = 0; i < 200; i++) expect(o.kare(i % 24 === 5 ? 0.8 : HEDEF.orta * 0.95, HEDEF.orta)).toBeNull();
  });
});

describe('how wide one sees', () => {
  test.each([[1920, 1080], [2560, 1080], [1366, 768], [1024, 768], [390, 844], [844, 390]])('%i × %i keeps its shape and is no slit', (en, boy) => {
    const { ax, ay } = gorus(en, boy);
    expect(ax / ay).toBeCloseTo(en / boy, 6);
    expect(Math.min(ax, ay)).toBeGreaterThanOrEqual(0.29);
    expect(Math.atan(ax) * 360 / Math.PI).toBeLessThan(80);
  });
});
