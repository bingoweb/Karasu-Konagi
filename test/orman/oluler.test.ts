// The company that closes the road: who stands there is written down once, and what is written must be able to stand.
import { describe, expect, test } from 'vitest';
import { OLULER } from '../../src/orman/kur.ts';
import { KALABALIK } from '../../src/orman/oluler.ts';

describe('the washed dead at the end of the road', () => {
  test('are all of a body the road knows, and never more of one than there are places for', () => {
    const kac: Record<string, number> = {};
    for (const [ad] of KALABALIK) { expect(OLULER).toContain(ad.replace(/_es$/, '')); kac[ad] = (kac[ad] ?? 0) + 1; }
    expect(Math.max(...Object.values(kac))).toBeLessThan(16);  // the first place of each kind belongs to the lone one
  });
  test('turn their backs to him, all but one', () => {
    const bakan = KALABALIK.filter(([, , , donuk]) => Math.cos(donuk) < 0);
    expect(bakan.map(([ad]) => ad)).toEqual(['olu_nine']);
  });
  const SIRALAR = [[0, 99.8], [99.8, 101], [101, 103]].map(([a, b]) => KALABALIK.filter(([, s]) => s >= a! && s < b!).toSorted((p, q) => p[2] - q[2]));
  test('stand shoulder to shoulder, but none in another', () => {
    expect(SIRALAR.flat()).toHaveLength(KALABALIK.length);
    for (const sira of SIRALAR) for (const [i, a] of sira.slice(1).entries()) expect(a[2] - sira[i]![2], `${sira[i]![0]} ile ${a[0]} arası`).toBeLessThan(1);  // nobody could pass between them
    for (const [i, a] of KALABALIK.entries()) for (const b of KALABALIK.slice(i + 1)) expect(Math.hypot(a[1] - b[1], a[2] - b[2]), `${a[0]} ve ${b[0]}`).toBeGreaterThan(0.4);
  });
  test('two alike never stand side by side', () => {
    for (const sira of SIRALAR) for (const [i, a] of sira.slice(1).entries()) expect(a[0]).not.toBe(sira[i]![0]);
  });
});
