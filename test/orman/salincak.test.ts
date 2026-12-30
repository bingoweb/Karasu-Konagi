// The empty swing: it beats as its weight and its ropes make it beat, it stays up where it is as long as he is near and looks at it, and nobody can walk through it (docs/ODALAR.md, D2).
import { describe, expect, it } from 'vitest';
import { IPI, oturak, SALINCAK, salincagaUzak, salincakKur, SURE, type SalincakSesi } from '../../src/orman/salincak.ts';

const ADIM = 1 / 30, { x, y, tx, ty } = SALINCAK;
/** Somebody stands so far along the road from it and so far to its left, and looks at it or away. */
function duran(boyuna: number, sola: number, bakar: boolean, S = salincakKur()) {
  const px = x + tx * boyuna - ty * sola, py = y + ty * boyuna + tx * sola, u = Math.hypot(x - px, y - py), k = (bakar ? 1 : -1) / u, acilar: number[] = [], sesler: [number, SalincakSesi][] = [];
  const gecsin = (sn: number): void => { for (let i = 0; i < sn / ADIM; i++) { const ne = S.simdi(ADIM, px, py, (x - px) * k, (y - py) * k); acilar.push(S.aci); if (ne) sesler.push([acilar.length * ADIM, ne]); } };
  return { S, acilar, sesler, gecsin };
}

describe('the empty swing', () => {
  it('beats like a pendulum of its length and goes on without end while nobody is near', () => {
    const { acilar, sesler, gecsin } = duran(-40, 0, true); gecsin(120);
    expect(SURE).toBeGreaterThan(3.5); expect(SURE).toBeLessThan(2 * Math.PI * Math.sqrt(IPI / 9.81));
    const ara = sesler.slice(1).map(([t], i) => t - sesler[i]![0]); expect(sesler.every(([, ne]) => ne === 'gicir')).toBe(true);
    for (const a of ara) expect(Math.abs(a - SURE / 2)).toBeLessThan(0.08);
    const son = acilar.slice(-Math.round(SURE / ADIM)); expect(Math.max(...son)).toBeGreaterThan(0.12); expect(Math.max(...son)).toBeLessThan(0.18);
  });

  it('swings higher as he comes near, but never beyond its path', () => {
    const { acilar, gecsin } = duran(-5.5, 1.5, true); gecsin(60);
    const en = Math.max(...acilar.slice(-Math.round(SURE / ADIM)).map(Math.abs)); expect(en).toBeGreaterThan(0.3); expect(en).toBeLessThan(0.39);
  });

  it.each([-1, 1])('stays up on the side away from him while he looks at it (he stands on side %i)', (yan) => {
    const { S, acilar, sesler, gecsin } = duran(3 * yan, 1.5, true); gecsin(30);
    expect(S.tutulan).toBe(true); expect(sesler.at(-1)![1]).toBe('durur'); expect(Math.sign(S.aci)).toBe(-yan);
    const son = acilar.slice(-150); expect(Math.max(...son) - Math.min(...son)).toBeLessThan(0.01);
  });

  it('never stops in the middle of its way: it comes to rest where it turns', () => {
    const { acilar, sesler, gecsin } = duran(-3, 1.5, true); gecsin(30);
    const i = Math.round(sesler.at(-1)![0] / ADIM) - 1, hiz = Math.abs(acilar[i - 1]! - acilar[i - 2]!) / ADIM; expect(hiz).toBeLessThan(0.08);
  });

  it('swings again once he has looked elsewhere for a moment', () => {
    const once = duran(-3, 1.5, true); once.gecsin(30); expect(once.S.tutulan).toBe(true);
    const sonra = duran(-3, 1.5, false, once.S); sonra.gecsin(0.6); expect(once.S.tutulan).toBe(true);
    sonra.gecsin(6); expect(once.S.tutulan).toBe(false); expect(sonra.sesler[0]![1]).toBe('gicir'); expect(Math.min(...sonra.acilar) * Math.max(...sonra.acilar)).toBeLessThan(0);
  });

  it('is nowhere within his reach', () => {
    for (let a = -0.36; a <= 0.36; a += 0.06) for (const sola of [-0.28, 0, 0.28]) { const o = oturak(a); expect(salincagaUzak(o.x - ty * sola, o.y + tx * sola)).toBeLessThan(0); }
    expect(salincagaUzak(x - ty * 1.95, y + tx * 1.95)).toBeGreaterThan(1.5);  // the middle of the road is free
  });
});
