// Whoever walks the forest road: what he sees at each moment, and all that answers him (gezi.ts tells what stands where).
import { Vector3 } from 'three/webgpu';
import type { Girdiler } from '../giris/girdi.ts';
import { bedenKur, yaklas, yumusak } from '../kiyi/beden.ts';
import { uzakliktanDunya } from '../kiyi/duvar.ts';
import { eldeKur } from '../kiyi/elde.ts';
import type { Sonuk } from '../kiyi/far.ts';
import { GOZ_BOYU } from '../kiyi/gezdir.ts';
import type { Tutus } from '../kiyi/gezi.ts';
import { DURAKLAR, ILK_METRE, ILK_SOL, yolKur, type Durak } from './gezi.ts';
import { donenlerKur, izleyenKur } from './izleyen.ts';
import { IZLEYEN, type An, type Orman } from './kur.ts';
import { DIKILENLER } from './dikilenler.ts';
import { KALABALIK } from './oluler.ts';
import { oturak, SALINCAK, salincakKur } from './salincak.ts';
import type { OrmanSesi } from './ses.ts';

const YANDA: Tutus = [0.22, 0.53, 0.50], YERE: Tutus = [0.48, 0.23, 0.42], KALKIK: Tutus = [0.71, 0.385, -0.07];  // his fist: at his side, held out when he looks to the ground, held up to the one who stands close
const FAR_BITER = 24.5;  // metres along the road: here the car's battery, which had rested, is empty for good
const kis = (v: number): number => Math.min(Math.max(v, 0), 1);

/** sakin: he wishes less motion; bitik: the car's battery died while he was still at the lake. */
export function yoluGez(K: Orman, girdiler: Pick<Girdiler, 'durum' | 'bakisAl'>, mercek: { ax: number; ay: number }, sakin: () => boolean, bitik = false) {
  const { cizgi } = K, ilk = cizgi.yeri([ILK_METRE, ILK_SOL]), sonuk: Sonuk = bitik ? [[-1, Infinity]] : [], simdiki = { x: 0, y: 0 };
  let ses: OrmanSesi | null = null;
  let burada: Durak = DURAKLAR[0]!;
  const dikilsin = (): void => { const { olu } = burada; if (!olu) return; const p = cizgi.yeri(olu.yer); K.dursun(olu.ad, 0, p.x, p.y, p.yon + (olu.don ?? 0), olu.boy); simdiki.x = p.x; simdiki.y = p.y; };
  const yol = yolKur(cizgi, {
    fener: (y) => { const f = cizgi.yeri(y); K.birak(K.uzakFener, 1, f.x, f.y, 1.2); },
    durak: (d) => {
      burada = d;
      if (d === DURAKLAR[0]) K.diz(DIKILENLER); else if (d.kalabalik) { K.diz([...DIKILENLER, ...KALABALIK]); for (const o of donenler.hepsi) K.dursun(o.ad, o.hangi, o.x, o.y, o.bakar, o.boy); }
      const f = cizgi.yeri(d.fener); K.birak(K.uzakFener, 1, f.x, f.y, 0.7); simdiki.x = f.x; simdiki.y = f.y;
      dikilsin(); if (d.olu) K.baksin(simdiki.x, simdiki.y, 0);
    },
    kalk: (o) => { K.dursun(o.ad, 0, 4000, 4000, 0); dikilsin(); },  // the grass lies down under one of them only: under whoever stands there now
    bas: (y, aci) => { K.baksin(y.x, y.y, aci); }, ses: (ne) => { ses?.olay(ne, simdiki, K.yerden(simdiki.x, simdiki.y)); },
  });
  const izleyen = izleyenKur(cizgi), donenler = donenlerKur(cizgi, DIKILENLER), dunya = uzakliktanDunya((x, y) => K.yerden(x, y), (x, y) => Math.min(yol.uzak(x, y), izleyen.uzak(x, y))), beden = bedenKur(dunya, { x: ilk.x, y: ilk.y, z: K.yerden(ilk.x, ilk.y) }, Math.PI / 2 - ilk.yon, -0.03, girdiler, sakin), { goz, bakis, el, govde } = beden;
  const elde = eldeKur(K.fener, K.esya, K.kol, K.tasinan, K.golgesi, () => {}), tut = { yere: 0, kalkik: 0 }, salincak = salincakKur();
  const an: An = { yer: new Vector3(), arka: new Vector3(0, -1, 0), ...mercek, boy: GOZ_BOYU, adim: 0, pay: 0, salinim: 0, poz: yol.isik.poz, watt: yol.isik.watt, volt: 1, sonuk, gece: yol.isik.gece, uzakta: yol.isik.uzakta, obur: yol.obur };
  return {
    an, govde, yol,
    /** From now on he hears it, too. */
    sesle: (s: OrmanSesi | null): void => { ses = s; },
    /** One moment; `bitti`: the last of them bar his way. */
    simdi(t: number): { an: An; bitti: boolean; s: number } {
      const dt = beden.simdi(t), yatay = Math.hypot(bakis.x, bakis.y) || 1, y = yol.simdi(t, goz.x, goz.y, bakis.x / yatay, bakis.y / yatay), s = kis((el.hiz - 0.06) / 0.4), d = DURAKLAR[yol.durak]!;
      an.yer.copy(goz); an.arka.copy(bakis).negate(); an.adim = el.adim; an.pay = s * s * (3 - 2 * s); an.boy = goz.z - el.z;
      if (sonuk.length === 0 && y.s > FAR_BITER) sonuk.push([t + 0.4, t + 0.52], [t + 1.1, t + 1.6], [t + 2.4, Infinity]);
      an.volt = 1 - 0.35 * kis((y.s - ILK_METRE) / (FAR_BITER - ILK_METRE));
      if (Math.abs(y.s - SALINCAK.s) < 30) { const ne = salincak.simdi(dt, goz.x, goz.y, bakis.x / yatay, bakis.y / yatay); K.salla(salincak.aci); if (ne) ses?.salincak(ne, oturak(salincak.aci)); }
      const gelen = izleyen.simdi(dt, y.s, goz.x, goz.y, bakis.x / yatay, bakis.y / yatay); if (gelen) { K.dursun(...IZLEYEN, gelen.x, gelen.y, gelen.bakar); dikilsin(); ses?.geldi(gelen.x, gelen.y, K.yerden(gelen.x, gelen.y)); }
      const donen = donenler.simdi(dt, goz.x, goz.y, bakis.x / yatay, bakis.y / yatay); if (donen) { K.dursun(donen.ad, donen.hangi, donen.x, donen.y, donen.bakar, donen.boy); dikilsin(); }
      tut.yere = yaklas(tut.yere, bakis.z < -0.42 ? 1 : 0, dt, 0.35);
      tut.kalkik = yaklas(tut.kalkik, d.olu?.ad === 'olu_yakin' && Math.hypot(simdiki.x - goz.x, simdiki.y - goz.y) < 4 && bakis.x * (simdiki.x - goz.x) + bakis.y * (simdiki.y - goz.y) > 0 ? 1 : 0, dt, 0.6);
      const fist = YANDA.map((q, i) => { const v = q + (YERE[i]! - q) * yumusak(tut.yere); return v + (KALKIK[i]! - v) * yumusak(tut.kalkik); }) as Tutus;
      fist[2] = Math.min(fist[2], goz.z - el.z - 0.36);  // never so low that the lantern touches the ground
      an.salinim = elde.simdi(t, K.kacinci(), an.yer, an.arka, fist, null).salinim;
      Object.assign(an, yol.isik);
      ses?.guncelle({ dt, x: goz.x, y: goz.y, z: goz.z, yon: Math.atan2(bakis.x, bakis.y), zemin: el.z, s: y.s, adim: el.adim, hiz: el.hiz, cok: el.cok, olu: simdiki, yut: yol.yut });
      return { an, bitti: y.bitti, s: y.s };
    },
  };
}
