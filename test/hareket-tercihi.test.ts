// The system's reduced-motion choice follows the visitor only while they have not chosen otherwise.
import { describe, expect, test } from 'vitest';
import { hareketTercihiDegisti, varsayilanAyarlar } from '../src/ayarlar.ts';

describe('reduced motion follows the system', () => {
  test('a setting that still equals the old system value takes the new one', () => {
    const acik = hareketTercihiDegisti(varsayilanAyarlar(false), false, true);
    expect(acik.hareketiAzalt).toBe(true);
    expect(hareketTercihiDegisti(acik, true, false).hareketiAzalt).toBe(false);
  });

  test('a choice the visitor made against the system stays', () => {
    const ayar = { ...varsayilanAyarlar(false), hareketiAzalt: true };
    expect(hareketTercihiDegisti(ayar, false, true)).toBe(ayar);
    expect(hareketTercihiDegisti({ ...ayar, hareketiAzalt: false }, true, false).hareketiAzalt).toBe(false);
  });

  test('the other settings are left as they are', () => {
    const ayar = { ses: 0.3, bakisHizi: 2, hareketiAzalt: false, kalite: 'yuksek' } as const;
    expect(hareketTercihiDegisti(ayar, false, true)).toEqual({ ...ayar, hareketiAzalt: true });
  });
});
