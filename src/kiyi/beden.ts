// His body out of doors: what his keys, his mouse or his fingers wish becomes steps, a look, a squat and a breath. Shared by the shore and the road.
import { Vector3 } from 'three/webgpu';
import type { Girdiler } from '../giris/girdi.ts';
import type { Dunya, Konum } from '../yuru/dunya.ts';
import { Govde, GOVDE } from '../yuru/govde.ts';
import { altAdimSayisi, DT_TAVANI } from '../yuru/zaman.ts';
import type { dolasKur, uzakliktanDunya } from './duvar.ts';

export const yumusak = (s: number): number => { const t = Math.min(Math.max(s, 0), 1); return t * t * (3 - 2 * t); };
/** On the way from here to there: after `sure` seconds two thirds of it are done, however long a picture lasts. */
export const yaklas = (v: number, hedef: number, dt: number, sure: number): number => v + (hedef - v) * (1 - Math.exp(-dt / sure));

/** sakin: he wishes less motion, so neither his steps nor his breath move the picture. dolas: who leads him round what he does not see. */
export function bedenKur(dunya: ReturnType<typeof uzakliktanDunya>, bas: Konum, yaw: number, pitch: number, girdiler: Pick<Girdiler, 'durum' | 'bakisAl'>, sakin: () => boolean, dolas?: ReturnType<typeof dolasKur>) {
  const govde = new Govde(dunya as unknown as Dunya, bas, yaw), el = { egik: 0, cok: 0, z: govde.konum.z, hiz: 0, adim: 0 }, goz = new Vector3(), bakis = new Vector3();
  let once = NaN;
  govde.pitch = pitch;
  return {
    govde, goz, bakis,
    /** cok: how far he has squatted, 0 to 1; z: how high he stands; hiz: metres a second; adim: his steps, times pi. */
    el,
    /** One moment; gives back how many seconds went by. */
    simdi(t: number): number {
      const dt = Number.isNaN(once) ? 0 : Math.min(Math.max(t - once, 0), DT_TAVANI); once = t;
      const d = girdiler.durum, b = girdiler.bakisAl(), ne = Math.max(1, Math.hypot(d.ileri, d.yan));
      govde.yaw += b.x; govde.pitch = Math.min(Math.max(govde.pitch - b.y, -1.42), 1.2);
      el.egik = Math.min(Math.max(el.egik + Math.min(Math.max((d.egil ? 1 : 0) - el.egik, -dt / 0.85), dt / 0.85), 0), 1);
      // water holds his legs, and squatting he creeps
      const su = Math.min(Math.max((0.02 - govde.konum.z) / 0.7, 0), 1), cok = el.cok = yumusak(el.egik), pay = (1 - 0.55 * su) * (1 - 0.65 * cok) / ne, k = altAdimSayisi(dt), s = Math.sin(govde.yaw), c = Math.cos(govde.yaw);
      const onu = dolas?.(govde.konum.x, govde.konum.y, (d.ileri * s + d.yan * c) / ne, (d.ileri * c - d.yan * s) / ne, el.hiz / GOVDE.yurume, dt), ileri = onu ? (onu[0] * s + onu[1] * c) * ne : d.ileri, yan = onu ? (onu[0] * c - onu[1] * s) * ne : d.yan;
      for (let i = 0; i < k; i++) govde.adim(dt / k, { ileri: ileri * pay, yan: yan * pay, egil: false, hizli: !onu && d.hizli && su < 0.15 });
      el.hiz = yaklas(el.hiz, Math.hypot(govde.hiz.x, govde.hiz.y), dt, 0.12); el.z = yaklas(el.z, govde.konum.z, dt, 0.08);
      const adim = el.adim = govde.adimYolu / 0.58 * Math.PI, canli = sakin() ? 0 : 1, g = canli * Math.min(el.hiz, 1.1), suda = Math.min(Math.max(-govde.konum.z / 0.3, 0), 1), e = (q: number): number => canli * (0.55 * Math.sin(1.1 * t + q) + 0.30 * Math.sin(2.3 * t + 2.1 * q) + 0.15 * Math.sin(4.7 * t + 3.3 * q));
      const yanda = (0.010 + 0.012 * suda) * g * Math.sin(adim), yon = govde.yaw + 0.0026 * e(5.2), egim = govde.pitch + 0.0022 * (e(0.8) + 1.6 * g * Math.sin(2 * adim));
      goz.set(govde.konum.x + 0.004 * e(0.3) + Math.cos(yon) * yanda, govde.konum.y + 0.004 * e(1.9) - Math.sin(yon) * yanda, el.z + 1.62 - 1.09 * cok + (0.010 + 0.006 * suda) * g * (Math.abs(Math.sin(adim)) * 2 - 1) + 0.004 * e(4));
      bakis.set(Math.sin(yon) * Math.cos(egim), Math.cos(yon) * Math.cos(egim), Math.sin(egim));
      return dt;
    },
  };
}
