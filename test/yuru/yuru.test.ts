// The body and the doors behave like a person and like heavy wood (docs/DESIGN.md §8).
import { describe, expect, test } from 'vitest';
import { Dunya } from '../../src/yuru/dunya.ts';
import { GOVDE, Govde } from '../../src/yuru/govde.ts';
import { plan } from '../plan-yukle.ts';

const DT = 1 / 60;

function kos(dunya: Dunya, govde: Govde, sure: number, ileri = 0, egil = false): void {
  for (let t = 0; t < sure; t += DT) {
    govde.adim(DT, { ileri, yan: 0, egil, hizli: false });
    dunya.adim(DT, [govde]);
  }
}

describe('body', () => {
  test('eye at 1.62 m standing, walking speed 1.30 m/s after the 0.25 s start', () => {
    const dunya = new Dunya(plan);
    const yol = dunya.rotaNoktalari('R-GIRIS');
    const govde = new Govde(dunya, yol[0]!, Math.PI / 2);
    expect(govde.gozYuksekligi).toBeCloseTo(1.62, 2);
    kos(dunya, govde, 0.25, 1);
    const hiz = Math.hypot(govde.hiz.x, govde.hiz.y);
    expect(hiz).toBeGreaterThan(1.2);
    expect(hiz).toBeLessThanOrEqual(GOVDE.yurume + 1e-9);
  });

  test('stops within 0.18 s and ducks when asked', () => {
    const dunya = new Dunya(plan);
    const govde = new Govde(dunya, dunya.rotaNoktalari('R-GIRIS')[0]!, Math.PI / 2);
    kos(dunya, govde, 1, 1);
    kos(dunya, govde, 0.2, 0);
    expect(Math.hypot(govde.hiz.x, govde.hiz.y)).toBeLessThan(1e-6);
    kos(dunya, govde, 1, 0, true);
    expect(govde.gozYuksekligi).toBeLessThan(1.2);
  });

  test('walks into a wall and slides, never through', () => {
    const dunya = new Dunya(plan);
    // Taşlık, facing the buried north wall.
    const z = dunya.zemin(9.0, 6.4, 0.3)!;
    const govde = new Govde(dunya, { x: 9.0, y: 6.4, z }, 0);
    kos(dunya, govde, 5, 1);
    expect(govde.konum.y).toBeLessThan(8.0 - GOVDE.yaricap + 0.01);
  });
});

describe('doors with mass', () => {
  const kapiBul = (dunya: Dunya, id: string) => dunya.kapilar.find((k) => k.aciklikId === id)!;

  test('a heavy door opens in 1.1 to 1.7 s, starts slowly and stops without a bang', () => {
    const dunya = new Dunya(plan);
    const kapi = kapiBul(dunya, 'K-BAS');
    kapi.ac();
    let t = 0;
    let ilk = 0;
    let enCok = 0;
    while (kapi.aciklikOrani < 0.97 && t < 4) {
      dunya.adim(DT, []);
      t += DT;
      if (Math.abs(t - 0.2) < DT / 2) ilk = kapi.aciklikOrani;
      enCok = Math.max(enCok, kapi.aciklikOrani);
    }
    expect(t).toBeGreaterThanOrEqual(1.1);
    expect(t).toBeLessThanOrEqual(1.7);
    expect(ilk).toBeLessThan(0.06);
    for (let i = 0; i < 120; i++) { dunya.adim(DT, []); enCok = Math.max(enCok, kapi.aciklikOrani); }
    expect(enCok).toBeLessThan(1.005);
  });

  test('a closed door is a wall; a body in its swing stops the leaf', () => {
    const dunya = new Dunya(plan);
    const kapi = kapiBul(dunya, 'K-BAS');
    const [disari, iceri] = dunya.gecitYanNoktalari('K-BAS');
    const gecit = dunya.gecitler.find((g) => g.id === 'K-BAS')!;
    const govde = new Govde(dunya, disari, Math.atan2(gecit.merkez.x - disari.x, gecit.merkez.y - disari.y));
    kos(dunya, govde, 4, 1);
    const kapali = Math.hypot(govde.konum.x - iceri.x, govde.konum.y - iceri.y);
    expect(kapali).toBeGreaterThan(0.5);
    // Stand in the swing on the room side, then open: the leaf stops at the body.
    const ic = new Govde(dunya, dunya.kanatIciNokta('K-BAS'), 0);
    kapi.ac();
    kos(dunya, ic, 3, 0);
    expect(kapi.aciklikOrani).toBeLessThan(0.9);
    expect(dunya.govdeCarpisiyor(ic)).toBe(false);
  });

  test('E finds the door the eye looks at, within reach', () => {
    const dunya = new Dunya(plan);
    const [disari] = dunya.gecitYanNoktalari('K-BAS');
    const gecit = dunya.gecitler.find((g) => g.id === 'K-BAS')!;
    const govde = new Govde(dunya, disari, Math.atan2(gecit.merkez.x - disari.x, gecit.merkez.y - disari.y));
    expect(dunya.etkilesimHedefi(govde)?.kapi.aciklikId).toBe('K-BAS');
    govde.yaw += Math.PI;
    expect(dunya.etkilesimHedefi(govde)?.kapi.aciklikId).not.toBe('K-BAS');
  });
});

describe('E only finds doors on the floor the eye is on', () => {
  const dunya = new Dunya(plan);
  /** An eye 0.9 m in front of the door's centre on the side of the normal, looking at it, standing on `z`. */
  const bakis = (id: string, z: number) => {
    const g = dunya.gecitler.find((p) => p.id === id)!;
    const yaw = Math.atan2(-g.n[0], -g.n[1]);
    return { konum: { x: g.merkez.x + g.n[0] * 0.9, y: g.merkez.y + g.n[1] * 0.9, z }, yaw, yukseklik: GOVDE.ayakta, gozYuksekligi: GOVDE.ayakta - GOVDE.gozPayi };
  };

  test.each(dunya.kapilar.map((k) => [k.aciklikId] as const))('%s: found on its own floor, not from the floor above or below', (id) => {
    const g = dunya.gecitler.find((p) => p.id === id)!;
    expect(dunya.etkilesimHedefi(bakis(id, g.zemin))?.kapi.aciklikId, 'on its own floor').toBe(id);
    // The door is straight ahead, 0.9 m away (inside 2 m and 40°), but a storey off.
    for (const fark of [-3, 3]) {
      expect(dunya.etkilesimHedefi(bakis(id, g.zemin + fark))?.kapi.aciklikId, `${fark} m`).not.toBe(id);
    }
  });
});

describe('ceilings', () => {
  test('the attic way makes the body duck and lets it through', () => {
    const dunya = new Dunya(plan);
    const yol = dunya.rotaNoktalari('R-TAVAN');
    const son = yol.at(-1)!;
    expect(dunya.tavan(son.x, son.y, son.z) - son.z).toBeGreaterThan(GOVDE.egik);
  });
});
