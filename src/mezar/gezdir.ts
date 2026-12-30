// Whoever walks past the forty graves: what he sees at each moment, and all that answers him (gezi.ts tells what comes to pass, and where).
import { Vector3 } from 'three/webgpu';
import type { Girdiler } from '../giris/girdi.ts';
import { bedenKur, yaklas, yumusak } from '../kiyi/beden.ts';
import { uzakliktanDunya } from '../kiyi/duvar.ts';
import { eldeKur } from '../kiyi/elde.ts';
import { GOZ_BOYU } from '../kiyi/gezdir.ts';
import type { Tutus } from '../kiyi/gezi.ts';
import { BASTA, BASTA_EGIM, BASTA_YON, mezarlikKur, type Goz } from './gezi.ts';
import { DUSER } from './dokulen.ts';
import { sayi } from '../goruntu/deneme.ts';
import type { An, Mezarlik } from './kur.ts';
import type { MezarSesi } from './ses.ts';

const YANDA: Tutus = [0.22, 0.53, 0.50], YERE: Tutus = [0.42, 0.40, 0.44];  // his fist: at his side, and held aside when he looks down into a grave
const SARKAC = Math.sqrt(9.81 / 0.86);  // radians a second: so slowly swings a lantern on 0.86 m of cord

/** sakin: he wishes less motion. */
export function mezarligiGez(K: Mezarlik, girdiler: Pick<Girdiler, 'durum' | 'bakisAl'>, mercek: { ax: number; ay: number }, sakin: () => boolean) {
  const olaylar: ('kapandi' | 'gitti' | 'mum' | 'halka' | 'ip' | 'toprak')[] = [];
  const yol = mezarlikKur(K.yerler.mezarlar, K.mum, {
    kapat: () => { K.kapat(true); olaylar.push('kapandi'); }, gitsin: () => { K.gitsin(); olaylar.push('gitti'); }, mum: () => { K.mumYansin(false); olaylar.push('mum'); }, halka: (x, y) => { K.halka(x, y); halkada = { x, y }; olaylar.push('halka'); },
  });
  const dunya = uzakliktanDunya((x, y) => K.yerden(x, y), yol.uzak), beden = bedenKur(dunya, { x: BASTA[0], y: BASTA[1], z: K.yerden(...BASTA) }, BASTA_YON, BASTA_EGIM, girdiler, sakin), { goz, bakis, el, govde } = beden;
  const elde = eldeKur(K.fener, K.esya, K.kol, K.tasinan, K.golgesi, () => {});
  const an: An = { yer: new Vector3(), arka: new Vector3(0, -1, 0), ...mercek, boy: GOZ_BOYU, adim: 0, pay: 0, salinim: 0, poz: 0, watt: yol.isik.watt, gece: yol.isik.gece, uzakta: yol.isik.uzakta, alevde: 0.3, yigin: 1, obur: yol.obur };
  let yere = 0, ses: MezarSesi | null = null, halkada: { x: number; y: number } | null = null;
  // the cord and the trickling earth keep their own time, never evenly
  const ip = { bas: -99, son: 0, sonra: 13 }, toprak = { bas: -99, sonra: 1.5, vurdu: true, x: 0, y: 0 }, { mezarlar } = K.yerler, sonu = mezarlar.at(-1)!, zar = (t: number): number => { const v = Math.sin(t * 91.7) * 43758.5; return v - Math.floor(v); };
  const kendiliginden = (t: number, dt: number): void => {
    if (yol.hal === 'acik' && (ip.sonra -= dt) < 0) {
      const u = mezarlar.map((m) => Math.hypot(m.yer[0] - goz.x, m.yer[1] - goz.y)); ip.son = Math.min(u.indexOf(Math.min(...u)) + 4, mezarlar.length - 2); ip.bas = t; ip.sonra = 11 + 8 * zar(t); olaylar.push('ip');
    }
    K.cekilsin(t - ip.bas, ip.son);
    if (Math.hypot(sonu.yer[0] - goz.x, sonu.yer[1] - goz.y) < 8 && (toprak.sonra -= dt) < 0) { toprak.bas = t; toprak.sonra = 4 + 4 * zar(t + 5); toprak.vurdu = false; Object.assign(toprak, K.dokulen.basla(0.75 * zar(t + 9) - 0.15, zar(t + 2) < 0.5 ? -1 : 1)); olaylar.push('toprak'); }
    K.dokulen.simdi(t - toprak.bas);
    if (!toprak.vurdu && t - toprak.bas > DUSER + 0.2) { toprak.vurdu = true; K.halka(toprak.x, toprak.y); }
  };
  return {
    an, govde, yol,
    /** From now on he hears it, too. */
    sesle: (s: MezarSesi | null): void => { ses = s; },
    /** What has come to pass since this was asked last; while he hears, his ears ask. */
    olanlar: (): typeof olaylar => olaylar.splice(0),
    /** One moment; `bitti`: he has gone from the graves. */
    simdi(t: number): { an: An; bitti: boolean; s: number } {
      const dt = beden.simdi(t), s = yumusak((el.hiz - 0.06) / 0.4);
      an.yer.copy(goz); an.arka.copy(bakis).negate(); an.adim = el.adim; an.pay = s; an.boy = goz.z - el.z;
      const g: Goz = { x: goz.x, y: goz.y, z: goz.z, arka: [an.arka.x, an.arka.y, an.arka.z], ax: an.ax, ay: an.ay }, y = yol.simdi(t, g, el.adim);
      yere = yaklas(yere, bakis.z < -0.5 ? 1 : 0, dt, 0.35);
      const fist = YANDA.map((q, i) => q + (YERE[i]! - q) * yumusak(yere)) as Tutus;
      fist[2] = Math.min(fist[2], goz.z - el.z - 0.36);  // never so low that the lantern touches the ground
      an.salinim = elde.simdi(t, K.kacinci(), an.yer, an.arka, fist, null).salinim;
      if (yol.hal !== 'gitti' && Math.hypot(sonu.yer[0] - goz.x, sonu.yer[1] - goz.y) < 25) { const c = 0.75 + 0.25 * Math.sin(t * 0.21); K.salla(0.045 * c * Math.sin(SARKAC * t), 0.026 * c * Math.sin(SARKAC * t * 0.985 + 1.1)); }  // slowly, along the grave more than across it, and never twice the same
      const { siradan: _s, yigini: _y, ...isik } = yol.isik; Object.assign(an, isik);
      an.alevde = sayi('yolalev', 0.12);
      if (yol.hal === 'gitti') an.uzakta = 0;
      kendiliginden(t, dt);
      ses?.guncelle({ dt, ipte: ip.son, toprakta: toprak, x: goz.x, y: goz.y, z: goz.z, yon: Math.atan2(bakis.x, bakis.y), zemin: el.z, adim: el.adim, hiz: el.hiz, hal: yol.hal, halka: halkada, olanlar: olaylar.splice(0) });
      return { an, bitti: y.bitti, s: y.s };
    },
  };
}
