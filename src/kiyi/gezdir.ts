// Whoever walks the shore, told beforehand (gezi.ts) or by his own steps (oyna.ts): what he sees at each moment, and all that answers him.
import { Vector3 } from 'three/webgpu';
import { sayi } from '../goruntu/deneme.ts';
import { tr } from '../metin/tr.ts';
import { kalir } from './duvar.ts';
import { eldeKur } from './elde.ts';
import type { Durum, Gezi, Tutus } from './gezi.ts';
import type { An, Kiyi } from './kur.ts';
import type { Ses } from './ses.ts';
import { yuzKur } from './yuz.ts';
import type { Matrix4 } from 'three/webgpu';

export interface Yuruyen { G: Gezi; simdi: (t: number) => Durum; fener: (t: number, elinde: Matrix4) => { yer: Matrix4; watt: number; yerde: boolean }; tutus: (t: number) => Tutus; elinde: (t: number) => boolean }
export const GOZ_BOYU = 1.62, COKUNCE = 1.09;  // metres: how high his eyes are when he stands, and how much lower when he squats
const SIRA = [-3.55, -2.78, -2.02, -1.38, 1.10, 1.86, 2.43, 3.25] as const;  // the shoes of the front row
const AGIZ = [9.5, -1.5] as const, GELIN = [1.17, 1.0] as const;
const GECE = sayi('gece', 0.65), AGIZDA = 0.35;  // the night against the lamps, in the open and before the mouth
const kis = (v: number): number => Math.min(Math.max(v, 0), 1);
const parlak = (v: Vector3): number => 0.3 * v.x + 0.6 * v.y + 0.1 * v.z;

/** oto: his pupils follow what he sees; otherwise the way tells how wide they are. */
export function gezdirKur(K: Kiyi, yol: Yuruyen, mercek: { ax: number; ay: number }, oto: boolean) {
  let ses: Ses | null = null, sonDuyulan = NaN, titredi = NaN, gece = GECE, sonT = NaN;
  const once = { kalkik: false, sonra: false, kol: true }, bakis = new Vector3(), an: An = { yer: new Vector3(), arka: new Vector3(0, -1, 0), ...mercek, boy: GOZ_BOYU, adim: 0, pay: 0, salinim: 0, poz: 0, watt: 85, volt: 1, sonuk: yol.G.sonuk, duvar: 1, gece };
  const elde = eldeKur(K.fener, K.esya, K.kol, K.tasinan, K.golgesi, (yer) => ses?.cal('gicir', -36, { yer: [yer.x, yer.y, yer.z], pay: 0.15, hiz: 1.7 })), suda = yuzKur(K.esya.yuz as never, K.havuzlar);

  const cevap = (t: number, d: Durum): void => {
    if (d.kalkik !== once.kalkik) { once.kalkik = d.kalkik; K.baslar(d.kalkik); }
    if (d.sonra !== once.sonra) { once.sonra = d.sonra; K.hal(d.sonra); }
    if (d.kol === false && once.kol) { once.kol = false; K.kolGitti(); ses?.yaz(tr.shore.heard.closes); ses?.cal('blop', -23, { yer: [9.41, -1.17, 0.05], pay: 0.4, hiz: 0.55, sonra: 0.35 }); }  // behind his back the water closes over it
    K.gol.iceri(d.iceri ?? NaN);
    // when the headlight comes back somebody steps from shoe to shoe along the row
    const geri = yol.G.sonuk.find(([, b]) => b < 90 && t >= b + 0.15)?.[1];
    if (geri !== undefined && Number.isNaN(titredi)) { titredi = geri + 0.15; ses?.yaz(tr.shore.heard.row); for (const [i, x] of SIRA.entries()) ses?.cal(i % 2 ? 'sigda' : 'camurda', -31, { yer: [x, 1, 0.1], pay: 0.3, hiz: 0.9, sonra: (x + 4) * 0.22 }); }
    K.esya.yuz.titre.value = Number.isNaN(titredi) ? -99 : t - titredi;
    // and in the water of a shoe somebody looks at him
    if (suda.guncelle(t, an.yer, bakis.copy(an.arka).negate(), (GOZ_BOYU - an.boy) / COKUNCE, once.sonra, K.fener.yer.value as Vector3, an.watt) === 2) { ses?.cal('damla', -20, { yer: [an.yer.x + 0.2, an.yer.y + 0.3, 0.1], pay: 0.3, hiz: 0.6 }); ses?.yaz(tr.shore.heard.drop); }
  };
  /** Beside a lantern on the ground the night may be stronger: warm against blue, one sees both. Before the mouth it is weaker: there his flame alone shall tell what holds the stone. */
  const geceleyin = (t: number, yerde: boolean): number => {
    const f = K.fener.yer.value as Vector3, hedef = yerde && Math.hypot(f.x - GELIN[0], f.y - GELIN[1]) < 0.9 && an.boy < 1.2 ? GECE + 0.95 : GECE - (GECE - AGIZDA) * kis((3.4 - Math.hypot(an.yer.x - AGIZ[0], an.yer.y - AGIZ[1])) / 1.2);
    gece += (hedef - gece) * (1 - Math.exp(-(Number.isNaN(sonT) ? 10 : kis(t - sonT)) / 1.2)); sonT = t;
    return gece;
  };
  return {
    an,
    /** From now on he hears it, too. */
    sesle: (s: Ses | null): void => { ses = s; sonDuyulan = NaN; s?.bastan(); },
    simdi(t: number): An {
      const d = yol.simdi(t), s = kis((d.hiz - 0.06) / 0.4);
      an.yer.copy(d.goz); an.arka.copy(d.arka); an.adim = d.adim; an.pay = s * s * (3 - 2 * s); an.boy = d.boy; an.volt = d.volt; an.duvar = d.duvar;
      const siste = kis((an.yer.y - 1.2) / 1.6) * kalir(d.duvar, an.yer.y);
      an.poz = (oto ? K.bebek(t, (GOZ_BOYU - d.boy) / COKUNCE, siste) : d.poz) + sayi('poz', 0);
      const e = elde.simdi(t, K.kacinci(), an.yer, an.arka, yol.tutus(t), yol);
      if (e.watt !== null) an.watt = e.watt;
      an.salinim = e.salinim; cevap(t, d); an.gece = geceleyin(t, !yol.elinde(t));
      if (ses) {
        ses.guncelle({ t, dt: Number.isNaN(sonDuyulan) ? 0 : Math.min(Math.max(t - sonDuyulan, 0), 0.2), x: an.yer.x, y: an.yer.y, z: an.yer.z, yon: Math.atan2(-an.arka.x, -an.arka.y), zemin: K.yerden(an.yer.x, an.yer.y), adim: d.adim, hiz: d.hiz, cok: kis((GOZ_BOYU - d.boy) / COKUNCE),
          far: parlak(K.isik.renk.value as Vector3), duvar: d.duvar, elde: yol.elinde(t), korku: kis(0.5 * kis((an.yer.y + 4.6) / 4.4) + (once.sonra ? 0.25 : once.kalkik ? 0.40 : 0)), sondu: yol.G.sonuk.some(([a, b]) => b >= 90 && t >= a) });
        sonDuyulan = t;
      }
      return an;
    },
  };
}
