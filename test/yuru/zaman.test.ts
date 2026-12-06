// The pure parts of the frame loop: the time step is capped and cut into sub-steps of at most 1/60 s.
import { describe, expect, test } from 'vitest';
import { altAdimSayisi, ALT_ADIM_SURESI, DT_TAVANI, kareSuresi } from '../../src/yuru/zaman.ts';

describe('frame time', () => {
  test('seconds between two frames, capped at 0.1 s so a stalled tab does not leap', () => {
    expect(kareSuresi(1016, 1000)).toBeCloseTo(0.016, 9);
    expect(kareSuresi(1100, 1000)).toBeCloseTo(0.1, 9);
    expect(kareSuresi(61000, 1000)).toBe(DT_TAVANI);
    expect(DT_TAVANI).toBe(0.1);
  });
});

describe('sub-steps', () => {
  test('a normal frame is one step, a long frame is cut into equal steps of at most 1/60 s', () => {
    expect(altAdimSayisi(1 / 60)).toBe(1);
    expect(altAdimSayisi(1 / 144)).toBe(1);
    expect(altAdimSayisi(1 / 30)).toBe(2);
    for (const dt of [0.001, 1 / 60, 0.02, 0.033, 0.05, 0.0999, DT_TAVANI]) {
      const sayi = altAdimSayisi(dt);
      expect(Number.isInteger(sayi), `dt ${dt}`).toBe(true);
      // The caller's step is dt / sayi: never longer than a sixtieth of a second, and the steps add up to dt.
      expect(dt / sayi, `dt ${dt}`).toBeLessThanOrEqual(ALT_ADIM_SURESI + 1e-12);
      expect(sayi, `dt ${dt}`).toBeLessThan(dt / ALT_ADIM_SURESI + 1 + 1e-9);
    }
  });

  test('a zero frame still makes one (empty) step', () => {
    expect(altAdimSayisi(0)).toBe(1);
  });
});
