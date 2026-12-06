// The sway fades in over the same time at any frame rate.
import { describe, expect, test } from 'vitest';
import { Dunya } from '../../src/yuru/dunya.ts';
import { Govde } from '../../src/yuru/govde.ts';
import { Kamera } from '../../src/yuru/kamera.ts';
import { plan } from '../plan-yukle.ts';

/** The sway height after `sure` seconds of walking, drawn at `hz` frames a second. */
function salinim(hz: number, sure: number): number {
  const dunya = new Dunya(plan);
  const govde = new Govde(dunya, dunya.rotaNoktalari('R-GIRIS')[0]!, 0);
  const kamera = new Kamera(govde);
  const taban = govde.konum.z + govde.gozYuksekligi;
  govde.hiz.x = 1;
  // The step phase stands on the top of a step, where the sway is at its largest.
  govde.adimYolu = 0.36;
  let goz = kamera.goz;
  for (let i = 0; i < Math.round(sure * hz); i++) goz = kamera.guncelle(govde, 1 / hz, false);
  return goz.z - taban;
}

describe('eye sway build-up', () => {
  test('the same after 0.1 s at 30, 60 and 120 frames a second', () => {
    const referans = salinim(60, 0.1);
    expect(referans).toBeGreaterThan(0);
    expect(salinim(30, 0.1)).toBeCloseTo(referans, 6);
    expect(salinim(120, 0.1)).toBeCloseTo(referans, 6);
  });
});
