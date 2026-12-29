// What he does himself: his own steps and looks take the place of the way told beforehand (gezi.ts); what answers him is the same (docs/ODALAR.md, D1).
import { Matrix4, Vector3 } from 'three/webgpu';
import type { Girdiler } from '../giris/girdi.ts';
import { tr } from '../metin/tr.ts';
import { GOVDE, type Dunya, type Kutu } from '../yuru/dunya.ts';
import { Govde } from '../yuru/govde.ts';
import { altAdimSayisi, DT_TAVANI } from '../yuru/zaman.ts';
import { geziKur, ILK, type Durum, type Gezi, type Tutus } from './gezi.ts';
import { KOK, ikili, json } from './kok.ts';

type Zemin = (x: number, y: number) => number;
const DERIN = 0.86;                                          // metres of water: farther out he does not wade
const SINIR = { x: 9.4, y0: -12.9, y1: 10.5 } as const;      // so far the shore is built for one who stands on it
const KOLU = new Vector3(9.364, -1.131, 0.30);                  // the arm that holds the left stone of the old mouth (kiyi.py, AGIZ)
const AGIZ = [9.5, -1.5] as const, GELIN = [1.17, 1.0] as const, YANI: [number, number, number] = [1.41, 0.535, 93];  // the bride's shoe, and where the lantern stands beside her hair
const BOS = [0.025, 1.0] as const, BOSTA: [number, number, number] = [0.50, 0.95, 140];  // the empty place, and where it stands there: between his own prints and her shoe
const yumusak = (s: number): number => { const t = Math.min(Math.max(s, 0), 1); return t * t * (3 - 2 * t); };
/** On the way from here to there: after `sure` seconds two thirds of it are done, however long a picture lasts. */
const yaklas = (v: number, hedef: number, dt: number, sure: number): number => v + (hedef - v) * (1 - Math.exp(-dt / sure));

interface Engel { m: { x0: number; y0: number; her: number; en: number; boy: number; olcek: number }; v: Int16Array }
/** The map of all that stops him. It comes with the rest of the shore: once he has climbed out of the car nothing more may be missing. */
export async function engelOku(): Promise<Engel> { const [m, v] = await Promise.all([json<Engel['m']>(`${KOK}engel.json`), ikili(`${KOK}engel.bin`)]); return { m, v: new Int16Array(v) }; }
/** What carries and what stops a body here: the ground and the lake's bed, and how far the nearest solid thing is (engel.py). The body is the house's own (src/yuru/govde.ts). */
function dunyaKur(zemin: Zemin, { m, v }: Engel) {
  const at = (i: number, j: number): number => v[Math.min(Math.max(j, 0), m.boy - 1) * m.en + Math.min(Math.max(i, 0), m.en - 1)]! / m.olcek;
  const uzak = (x: number, y: number): number => {
    const a = (x - m.x0) / m.her, b = (y - m.y0) / m.her, i = Math.floor(a), j = Math.floor(b), f = a - i, g = b - j;
    return (at(i, j) * (1 - f) + at(i + 1, j) * f) * (1 - g) + (at(i, j + 1) * (1 - f) + at(i + 1, j + 1) * f) * g;
  };
  // the nearest thing as a wall across the way to it: along that he slides
  const duvar: Kutu = { cx: 0, cy: 0, c: 1, s: 0, hu: 0.5, hv: 0.5, alt: -5, ust: 5, basilir: false, kaynak: 'kiyi', tur: 'esya' }, E = 0.07;
  return {
    uzak,
    destek: (x: number, y: number, ust: number): number | null => { const z = zemin(x, y); return Math.abs(x) > SINIR.x || y < SINIR.y0 || y > SINIR.y1 || z < 0.02 - DERIN || z > ust ? null : z; },
    basUstu: (): number => Infinity,
    yakinKutular: (x: number, y: number, r: number): readonly Kutu[] => {
      const d = uzak(x, y);
      if (d > r) return [];
      const gx = uzak(x + E, y) - uzak(x - E, y), gy = uzak(x, y + E) - uzak(x, y - E), g = Math.hypot(gx, gy) || 1;
      duvar.c = gx / g; duvar.s = gy / g; duvar.cx = x - duvar.c * (d + duvar.hu); duvar.cy = y - duvar.s * (d + duvar.hu);
      return [duvar];
    },
    engelMi: (): boolean => true,
    carpisir: (x: number, y: number, _z: number, r: number = GOVDE.yaricap): boolean => uzak(x, y) < r - 0.02,
  };
}

/** soyle: the one word under his eye, or nothing; girdiler: his keys, his mouse or his fingers. Whoever hears that he acts calls `yap`. sakin: he wishes less motion, so neither his steps nor his breath move the picture. */
export function oynaKur(zemin: Zemin, dal: Matrix4, engel: Engel, soyle: (yazi: string) => void, girdiler: Pick<Girdiler, 'durum' | 'bakisAl'>, sakin: () => boolean = () => false) {
  const dunya = dunyaKur(zemin, engel), G: Gezi = { ...ILK, fener: [{ t: -1, sure: 0, nerede: 'dal', watt: 50 }], sonuk: [], kalkik: Infinity, sonra: Infinity };
  const anlatilan = geziKur(G, zemin, dal), govde = new Govde(dunya as unknown as Dunya, { x: 3.55, y: -7.6, z: zemin(3.55, -7.6) }, Math.atan2(1.35 - 3.55, -10.7 + 7.6));
  govde.pitch = -0.22;
  const kol = { var: true, gordu: 0, geri: NaN }, olay = { bas: NaN, don: NaN, cok: NaN, son: NaN }, el = { cok: 0, z: govde.konum.z, hiz: 0, onde: 0, uzatir: 0, watt: 50, geri: 0 }, goz = new Vector3(), bakis = new Vector3();
  let once = NaN, simdiki = 0;
  const son = () => G.fener.at(-1)!, durdu = (): boolean => simdiki > son().t + son().sure;
  const fenerYeri = (): Vector3 => { const n = son().nerede; return n === 'dal' ? new Vector3().setFromMatrixPosition(dal).add(new Vector3(0, 0, 0.12)) : n === 'el' ? goz : new Vector3(n[0], n[1], zemin(n[0], n[1]) + 0.12); };
  const agizda = (): number => Math.hypot(goz.x - AGIZ[0], goz.y - AGIZ[1]);  // how far he is from the mouth
  const alinir = (): boolean => { if (son().nerede === 'el' || !durdu()) return false; const y = fenerYeri().sub(goz), d = y.length(); return d < 1.9 && y.dot(bakis) / d > 0.90; };
  /** Where the lantern would stand if he put it down now: where he looks, on firm mud, clear of every shoe. */
  const konacak = (): [number, number, number] | null => {
    if (son().nerede !== 'el' || !durdu() || bakis.z > -0.35) return null;
    for (let s = 0.3; s < 2.2; s += 0.04) {
      const x = goz.x + bakis.x * s, y = goz.y + bakis.y * s, z = zemin(x, y);
      if (goz.z + bakis.z * s > z) continue;
      if (Math.hypot(x - GELIN[0], y - GELIN[1]) < 0.9 && Math.hypot(YANI[0] - goz.x, YANI[1] - goz.y) < 1.45) return YANI;  // looking at her shoe or her hair, he sets it down behind the hair
      if (Math.hypot(x - BOS[0], y - BOS[1]) < 0.42 && Math.hypot(BOSTA[0] - goz.x, BOSTA[1] - goz.y) < 1.45) return BOSTA;
      if (Math.hypot(x - goz.x, y - goz.y) > 1.25) return null;
      return z < 0.03 || dunya.uzak(x, y) < 0.13 ? null : [x, y, Math.atan2(-bakis.y, -bakis.x) * 180 / Math.PI + 90];
    }
    return null;
  };
  /** His hand: it takes the lantern he looks at, or puts it down where he looks. */
  const yap = (): void => {
    if (alinir()) { G.fener.push({ t: simdiki, sure: 0.9, nerede: 'el', watt: 240 }); return; }
    const y = konacak();
    if (y) G.fener.push({ t: simdiki, sure: 0.9, nerede: y, watt: y === YANI ? 42 : y === BOSTA ? 36 : 60 });
  };

  /** What answers him: each answer comes once, by where he is and what he looks at. */
  const cevapla = (t: number, dt: number): void => {
    const { x, y } = govde.konum, f = son(), n = f.nerede, inland = bakis.y;
    if (Number.isNaN(olay.bas) && ((Array.isArray(n) && Math.hypot(n[0] - GELIN[0], n[1] - GELIN[1]) < 0.9 && t > f.t + 3.2) || (y > 0.45 && inland > 0.3 && bakis.z > -0.35) || y > 1.3)) { olay.bas = t; G.sonuk.push([t + 0.7, t + 2.2]); G.kalkik = t + 1.5; }  // the headlight blinks, and in the dark they raise their heads
    if (Number.isNaN(olay.don) && !Number.isNaN(olay.bas) && t > olay.bas + 3 && y > 3.0 && inland > 0.25) { olay.don = t; G.sonra = t; }  // behind his back all has turned to him
    if (Number.isNaN(olay.cok) && !Number.isNaN(olay.don) && y > 3.5) olay.cok = t;  // and the wall of fog sinks
    if (!Number.isNaN(olay.cok) && Number.isNaN(olay.son)) {
      const dx = 0.05 - goz.x, dy = 0.4 - goz.y, d = Math.hypot(dx, dy) || 1;
      if (t > olay.cok + 3 && (dx * bakis.x + dy * bakis.y) / d > 0.80) el.geri += dt;
      if (el.geri > 5.0) { olay.son = t; G.sonuk.push([t + 0.7, Infinity]); }  // he has seen it: the battery is empty
    }
    // the arm in the mouth: once he has seen it, it is gone as soon as he looks away
    const kx = KOLU.x - goz.x, ky = KOLU.y - goz.y, kz = KOLU.z - goz.z, kd = Math.hypot(kx, ky, kz), kb = (kx * bakis.x + ky * bakis.y + kz * bakis.z) / kd;
    if (kol.var) { if (kd < 5.5 && kb > 0.90) kol.gordu += dt; else if (kol.gordu > 0.9 && (kb < 0.62 || kd > 9)) kol.var = false; }
    else if (Number.isNaN(kol.geri) && kb > 0.84 && kd < 7) kol.geri = t;
    void x;
  };

  const simdi = (t: number): Durum => {
    const dt = Number.isNaN(once) ? 0 : Math.min(Math.max(t - once, 0), DT_TAVANI); once = t; simdiki = t;
    const d = girdiler.durum, b = girdiler.bakisAl(), ne = Math.max(1, Math.hypot(d.ileri, d.yan));
    govde.yaw += b.x; govde.pitch = Math.min(Math.max(govde.pitch - b.y, -1.42), 1.2);
    el.cok = Math.min(Math.max(el.cok + Math.min(Math.max((d.egil ? 1 : 0) - el.cok, -dt / 0.85), dt / 0.85), 0), 1);
    // water holds his legs, and squatting he creeps
    const su = Math.min(Math.max((0.02 - govde.konum.z) / 0.7, 0), 1), cok = yumusak(el.cok), pay = (1 - 0.55 * su) * (1 - 0.65 * cok) / ne, k = altAdimSayisi(dt);
    for (let i = 0; i < k; i++) govde.adim(dt / k, { ileri: d.ileri * pay, yan: d.yan * pay, egil: false, hizli: d.hizli && su < 0.15 });
    el.hiz = yaklas(el.hiz, Math.hypot(govde.hiz.x, govde.hiz.y), dt, 0.12); el.z = yaklas(el.z, govde.konum.z, dt, 0.08);
    const adim = govde.adimYolu / 0.58 * Math.PI, canli = sakin() ? 0 : 1, g = canli * Math.min(el.hiz, 1.1), suda = Math.min(Math.max(-govde.konum.z / 0.3, 0), 1), e = (q: number): number => canli * (0.55 * Math.sin(1.1 * t + q) + 0.30 * Math.sin(2.3 * t + 2.1 * q) + 0.15 * Math.sin(4.7 * t + 3.3 * q));
    const yanda = (0.010 + 0.012 * suda) * g * Math.sin(adim), yon = govde.yaw + 0.0026 * e(5.2), egim = govde.pitch + 0.0022 * (e(0.8) + 1.6 * g * Math.sin(2 * adim));
    goz.set(govde.konum.x + 0.004 * e(0.3) + Math.cos(yon) * yanda, govde.konum.y + 0.004 * e(1.9) - Math.sin(yon) * yanda, el.z + 1.62 - 1.09 * cok + (0.010 + 0.006 * suda) * g * (Math.abs(Math.sin(adim)) * 2 - 1) + 0.004 * e(4));
    bakis.set(Math.sin(yon) * Math.cos(egim), Math.cos(yon) * Math.cos(egim), Math.sin(egim));
    cevapla(t, dt);
    const gecti = Number.isNaN(olay.cok) ? 0 : (t - olay.cok) / 5, pil = Number.isNaN(olay.don) ? 0 : t - olay.don, duvar = 1 - yumusak(gecti);
    // in the thick of the fog he turns the wick down, or the lantern's own light blinds him; when it has sunk he turns it up
    el.watt = yaklas(el.watt, son().nerede === 'el' ? (agizda() < 3 ? 70 : duvar < 0.3 ? 260 : govde.konum.y > -4.4 && Math.abs(govde.konum.x) < 5 ? 110 : 240) : son().watt, dt, 1.0);
    el.onde = yaklas(el.onde, son().nerede === 'el' && bakis.z < -0.42 ? 1 : 0, dt, 0.35);
    // squatting before the mouth he holds it up and out to see what is in there
    el.uzatir = yaklas(el.uzatir, son().nerede === 'el' && cok > 0.5 && agizda() < 2.4 && (AGIZ[0] - goz.x) * bakis.x + (AGIZ[1] - goz.y) * bakis.y > 0.7 * agizda() ? 1 : 0, dt, 0.5);
    const buraya = konacak();
    soyle(alinir() ? tr.shore.take : buraya && (cok > 0.6 || buraya === YANI || buraya === BOSTA) ? tr.shore.put : '');
    return { boy: goz.z - el.z, goz: goz.clone(), arka: bakis.clone().negate(), poz: 0, hiz: el.hiz, adim, volt: pil < 4 ? 1 - 0.12 * pil : Math.max(0.52 - 0.0012 * (pil - 4), 0.45), duvar, kalkik: t >= G.kalkik, sonra: t >= G.sonra, kol: kol.var, iceri: t - kol.geri };
  };
  /** His fist: at his side as his shadow has it; held out before him when he looks to the ground; never so low that the lantern touches it. */
  const tutus = (_t?: number): Tutus => {
    // before the headlight he holds it up beside him, and so does his shadow
    const golgesi = yumusak((govde.konum.y + 10) / 1.5) * yumusak((3.2 - Math.abs(govde.konum.x + 0.3)) / 1.2) * yumusak((1 - govde.konum.y) / 1.5) * (Number.isNaN(olay.cok) ? 1 : 0);
    const yanda = [0.22, 0.53, 0.50], isikta = [0.25, 0.52, 0.33], yere = [0.48, 0.23, 0.42], ileri = [0.62, 0.33, -0.05];
    const v = yanda.map((q, i) => { const s = q + (isikta[i]! - q) * golgesi, y = s + (yere[i]! - s) * yumusak(el.onde); return y + (ileri[i]! - y) * yumusak(el.uzatir); }) as Tutus;
    v[2] = Math.min(v[2], goz.z - el.z - 0.36);
    return v;
  };
  const fener = (t: number, elinde: Matrix4): { yer: Matrix4; watt: number; yerde: boolean } => ({ ...anlatilan.fener(t, elinde), watt: el.watt });
  return { simdi, fener, tutus, elinde: anlatilan.elinde, G, govde, girdiler, yap, olay, kol };
}
