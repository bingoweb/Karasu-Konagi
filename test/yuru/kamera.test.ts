// The eye: smooth on stairs, a small step rhythm, none of it under reduced motion; settings.
import { describe, expect, test } from 'vitest';
import { ayarlariOku, pikselOrani, varsayilanAyarlar } from '../../src/ayarlar.ts';
import { Dunya } from '../../src/yuru/dunya.ts';
import { Govde } from '../../src/yuru/govde.ts';
import { Kamera } from '../../src/yuru/kamera.ts';
import { plan } from '../plan-yukle.ts';

function yuruyus(hareketiAzalt: boolean, merdiven: boolean): { salinim: number; yuvarlanma: number; sicrama: number } {
  const dunya = new Dunya(plan);
  for (const k of dunya.kapilar) k.ac(true);
  const [alt, ust] = merdiven ? dunya.merdivenUclari('M-ANA') : dunya.gecitYanNoktalari('G-EYV').map((p) => p.on);
  const govde = new Govde(dunya, alt!, Math.atan2(ust!.x - alt!.x, ust!.y - alt!.y));
  const kamera = new Kamera(govde);
  let enAlt = Infinity, enUst = -Infinity, yuvarlanma = 0, sicrama = 0, onceki = kamera.goz.z;
  for (let t = 0; t < (merdiven ? 8 : 1.2); t += 1 / 60) {
    govde.adim(1 / 60, { ileri: 1, yan: 0, egil: false, hizli: false });
    const goz = kamera.guncelle(govde, 1 / 60, hareketiAzalt);
    if (t > 0.5) { enAlt = Math.min(enAlt, goz.z); enUst = Math.max(enUst, goz.z); }
    yuvarlanma = Math.max(yuvarlanma, Math.abs(goz.roll));
    sicrama = Math.max(sicrama, Math.abs(goz.z - onceki));
    onceki = goz.z;
  }
  return { salinim: enUst - enAlt, yuvarlanma, sicrama };
}

describe('eye', () => {
  test('climbing the main stair the eye never jumps a riser in one frame', () => {
    expect(yuruyus(false, true).sicrama).toBeLessThan(0.05);
  });

  test('walking on a level floor: a 10–15 mm rise and fall, roll under half a degree', () => {
    const r = yuruyus(false, false);
    expect(r.salinim).toBeGreaterThan(0.008);
    expect(r.salinim).toBeLessThanOrEqual(0.015);
    expect(r.yuvarlanma).toBeGreaterThan(0);
    expect(r.yuvarlanma).toBeLessThan((0.5 * Math.PI) / 180);
  });

  test('reduced motion: no sway, no roll', () => {
    const r = yuruyus(true, false);
    expect(r.yuvarlanma).toBe(0);
    expect(r.salinim).toBeLessThan(1e-9);
  });
});

describe('settings', () => {
  test('broken or missing values fall back, values are clamped', () => {
    expect(ayarlariOku(null)).toEqual(varsayilanAyarlar());
    expect(ayarlariOku('{bozuk')).toEqual(varsayilanAyarlar());
    expect(ayarlariOku(null, true).hareketiAzalt).toBe(true);
    expect(ayarlariOku(JSON.stringify({ ses: 4, bakisHizi: 0, hareketiAzalt: 'evet', kalite: 'ultra' })))
      .toEqual({ ses: 1, bakisHizi: 0.4, hareketiAzalt: false, kalite: 'orta', yaziliSes: false });
    expect(pikselOrani('dusuk', 3)).toBe(1);
    expect(pikselOrani('yuksek', 1.25)).toBe(1.25);
  });
});

describe('touch stick', () => {
  test('dead zone, full push at the rim, up is forward', async () => {
    const { cubukGirdisi } = await import('../../src/giris/girdi.ts');
    expect(cubukGirdisi(3, 3)).toEqual({ ileri: 0, yan: 0 });
    const ileri = cubukGirdisi(0, -80);
    expect(ileri.ileri).toBeCloseTo(1, 5);
    expect(Math.abs(ileri.yan)).toBeLessThan(1e-9);
    const sag = cubukGirdisi(28, 0);
    expect(sag.yan).toBeGreaterThan(0.3);
    expect(sag.yan).toBeLessThan(0.6);
  });
});
