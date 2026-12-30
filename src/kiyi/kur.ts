// The whole shore: its data comes in, all that stands there is made, and one moment after another is drawn. Who walks there and what answers him is told from outside (gezdir.ts).
import { BoxGeometry, Mesh, NodeMaterial, Scene, Vector3, type WebGPURenderer } from 'three/webgpu';
import { cameraPosition, interleavedGradientNoise, length, log2, positionWorld, screenCoordinate, uniform, vec3, vec4 } from '../goruntu/tsl.ts';
import { sayi, sayilar, sordu, soru } from '../goruntu/deneme.ts';
import { agacKur } from './agac.ts';
import { bebekKur } from './bebek.ts';
import { BICIM } from './bicim.ts';
import { aynaKur, cizimKur, tasinanKur, type Olculer } from './cizim.ts';
import { esyaKur } from './esya.ts';
import { yanis, type Sonuk } from './far.ts';
import { fenerKur } from './fener.ts';
import { araziKur } from './gezi.ts';
import { gokKur } from './gok.ts';
import { golKur } from './gol.ts';
import { ayGolgeKur, golgeKur } from './golge.ts';
import { isikKur } from './isik.ts';
import { karsiKur } from './karsi.ts';
import { kiyiKur } from './kiyida.ts';
import { KOK, ikili, json } from './kok.ts';
import { kolKur } from './kol.ts';
import { sacKur } from './sac.ts';
import { sisKur, type Hava, type Sahne } from './sis.ts';
import { zeminKur } from './zemin.ts';

type Uc = [number, number, number];
/** One moment of the shore: who looks from where, and how all things stand. */
export interface An {
  yer: Vector3; arka: Vector3;                                  // his eyes, and the way behind him
  ax: number; ay: number;                                       // how far he sees aside and up on every metre
  boy: number; adim: number; pay: number; salinim: number;      // for his shadow: his eyes over his feet, his steps (times pi), how much he walks (0 to 1), how far the lantern swings aside
  poz: number; watt: number; volt: number; sonuk: Sonuk;        // how wide his pupils are (stops); what the lantern burns; what is left of the battery, and when the headlight is out
  duvar: number; gece: number;                                  // how thick the wall of fog stands; how strong the night is beside the lamps
}

const ESINTI = sayi('esinti', 1.8);       // how fast the air drifts, against the air that was reckoned (blender/kaba/esinti.py)
const TAVAN = [-0.07997, -0.00003, -0.00075, 0.00023, 0.00106, -0.03798, -0.00557, -12.2627, -0.0032, -0.0124, 0.0171, 0.8246, 0, 0, 0, 1] as const;  // the opal cover of the little lamp in the car's roof
const yumusak = (v: number): number => { const k = Math.min(Math.max(v, 0), 1); return k * k * (3 - 2 * k); };
const parlaklik = (v: Vector3): number => 0.3 * v.x + 0.6 * v.y + 0.1 * v.z;

export async function kiyiyiKur(cizer: WebGPURenderer, olculer: Olculer) {
  const [sahne, hava, agx] = await Promise.all([json<Sahne>(`${KOK}sis/sahne.json`), json<Hava>(`${KOK}sis/hava.json`), ikili(`${KOK}sis/agx.bin`)]);
  const fener = await fenerKur(), sis = await sisKur(sahne, hava, fener), ay = new Vector3(...(sahne.ay as Uc));
  const ayna = aynaKur(sahne.gol), tasinan = tasinanKur(), poz = uniform(0), perde = uniform(0.6);
  const golge = golgeKur(sis.lamba as Vector3), aydan = ayGolgeKur(ay, new Vector3(0, -5, 0.8)), isik = isikKur(sahne, sis, ayna, { far: golge.far, ay: aydan.golge }, fener);
  const bicim = { ...BICIM }, tane = (kare: any): any => interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238)));
  for (const ad of soru('gizle')?.split(',') ?? []) delete bicim[ad];  // for looking at what is behind them
  const kiyiSoz = kiyiKur(), onde = new Scene(), aynadaOnde = new Scene(), ustune = isik.sonra ? { goz: onde, ayna: aynadaOnde } : false;  // the lake's skin, the flame, the car's panes: laid over the finished light
  const [gokte, agac, zemin, gol, esya, sac, sacSonra, kiyi, karsi, kol, yerden, havuzlar] = await Promise.all([
    gokKur(), agacKur(isik, tane, sis.gizli), zeminKur(sahne, isik, sis.gizli, kiyiSoz), golKur(sahne, sis, isik, ayna, kiyiSoz, sayi('bak', 5)), esyaKur(isik, bicim, sis.arada, sahne.gol, KOK, ustune), sacKur(isik, tane), sacKur(isik, tane, `${KOK}sac_don/`), kiyiSoz,
    karsiKur(isik, sis.gizli), kolKur(isik, sis.lamba as Vector3, ay.clone().normalize()), araziKur(), json(`${KOK}su_yerleri.json`)]);

  const dunya = new Scene(), uzakDunya = new Scene(), golgeler = new Scene(), aydaki = new Scene(), orman = agac.orman(), aynadaOrman = agac.orman();
  for (const o of zemin.yakin) dunya.add(o);
  for (const o of zemin.uzak) uzakDunya.add(o);
  dunya.add(gol.alt, ...sac.nesneler, ...sacSonra.nesneler, orman, ...kol.goze, karsi.goze); (ustune ? onde : dunya).add(gol.yuzey, fener.alev);
  uzakDunya.add(aynadaOrman, ...kol.aynaya, karsi.aynaya); (ustune ? aynadaOnde : uzakDunya).add(fener.alev.clone());  // and all of it in the lake
  const dal = esya.yeri('fener')!;  // the branch of the drowned trunk on which the lantern hangs before he takes it
  kol.goster(false); fener.koy(dal);
  for (const yerde of [dunya, uzakDunya]) {
    const m = new NodeMaterial(), o = new Mesh(new BoxGeometry(1, 1, 1), m);
    m.fog = false; m.lights = false; m.fragmentNode = isik.cikti(vec4(vec3(1.0, 0.74, 0.44).mul(1567 * 9 / 63).mul(esya.duran), log2(length(cameraPosition.sub(positionWorld)))));  // 63 watts on eight by four centimetres (kiyi.py, roof_lamp)
    o.matrixAutoUpdate = false; o.matrix.set(...TAVAN); o.frustumCulled = false; o.name = 'tavan'; yerde.add(o); o.updateMatrixWorld(true);
  }

  const parcalar = { sahne, sis, isik, fener, gokte, agx, ayna, tasinan, poz, perde, kendi: zemin.kendi, ...(ustune ? { onde, aynadaOnde } : {}) }, gece = new Vector3(...(sahne.gece_renk as Uc));
  let ampul = sayilar('ampul') ?? sahne.lamba.renk, farla = sayi('far', 1), perdede = sayi('perde', NaN), esinti = ESINTI;
  const bebek = bebekKur(cizer), sag = new Vector3(), yukari = new Vector3();
  let cizim = cizimKur(cizer, olculer, parcalar), eski = true, dolacak = true;

  const ciz = (t: number, a: An): void => {
    const k = cizim.kacinci(), kare = k % 61;
    sag.set(0, 0, 1).cross(a.arka).normalize(); yukari.copy(a.arka).cross(sag);
    poz.value = a.poz; sis.duvar.value = a.duvar; sis.buharda.value = 0.3 + 0.7 * a.duvar;
    cizim.bak({ yer: a.yer, sag, yukari, arka: a.arka, ax: a.ax, ay: a.ay }); sis.dur(a.yer, a.adim, a.pay, a.boy, a.salinim);
    gol.ilerle(t); sis.ilerle(24 + esinti * t, k, 24 + t);
    const far = (isik.renk.value as Vector3).fromArray(yanis(t, ampul, a.volt, a.sonuk)).multiplyScalar(farla);
    isik.gece.value = a.gece; fener.yan(a.watt, t); fener.kare.value = kare;
    const f = fener.yer.value as Vector3, z = yerden(f.x, f.y);
    fener.zemin.value.set(Math.max(z, sahne.gol), z < sahne.gol - 0.01 ? 0.012 : 0.10);
    sis.renkler.value.set(parlaklik(far), parlaklik(gece), parlaklik(fener.renk.value as Vector3));
    // beside the car the lens looks into the lamp's own light (kiyi.py, lens)
    perde.value = Number.isNaN(perdede) ? 0.6 + 5.4 * yumusak((-5.5 - a.yer.y) / 2) * yumusak((Math.abs(a.yer.x + 0.55) - 0.75) / 0.9) * yumusak((a.yer.y + 13) / 1.5) : perdede;
    cizer.info.reset();
    if (k === 0 || eski) { eski = false; esya.sec('golge', golgeler, golge.kamera, golge.boy * 2); golge.ciz(cizer, golgeler); esya.sec('ay', aydaki, aydan.kamera, aydan.boy); aydan.ciz(cizer, aydaki); }
    fener.ciz(cizer, esya.sec);
    isik.kare.value = golge.kare.value = aydan.kare.value = sac.kare.value = sacSonra.kare.value = esya.kare.value = agac.kare.value = kare; esya.zaman.value = kiyi.zaman.value = t;
    sis.hazirla(cizer, k === 0 || dolacak); dolacak = false; gol.hazirla(cizer, k);
    cizim.ciz(dunya, uzakDunya, (kamera, boy) => { esya.sec('ayna', uzakDunya, kamera, boy); agac.sec(aynadaOrman, kamera); }, (kamera, boy) => { zemin.bak(a.yer, boy / 2 * kamera.projectionMatrix.elements[5]!); esya.sec('goz', dunya, kamera, boy); agac.sec(orman, kamera); sac.bak(kamera, boy); sacSonra.bak(kamera, boy); });
  };
  /** Behind his back it has all turned: the shoes to him, her hair after him, and in the empty place stand his own boots (ODALAR, D1). */
  const hal = (sonra: boolean): void => { zemin.hal(sonra); kiyi.hal.value = sonra ? 1 : 0; esya.hal(sonra); for (const o of sac.nesneler) o.visible = !sonra; for (const o of sacSonra.nesneler) o.visible = sonra; eski = true; };
  hal(false);
  return {
    sahne, sis, isik, fener, gol, esya, kol, yerden, havuzlar, tasinan, dunya, uzakDunya, dal, ciz, hal,
    /** They bow, or they have raised their heads. */
    baslar: (kalkik: boolean): void => { sis.baslar(kalkik); eski = true; },
    /** The arm in the mouth is gone. */
    kolGitti: (): void => { esya.sakla('agiz_el'); gol.kol(false); fener.eskit(); eski = true; },
    /** As it was before anybody came: the lantern on its branch, their heads bowed, the shoes' noses to the lake, the hand in the mouth. */
    bastan: (): void => {
      fener.koy(dal); esya.tasi(dal); tasinan.yakin.value = 0; kol.goster(false);
      esya.sakla('agiz_el', false); gol.kol(true); gol.iceri(NaN); esya.yuz.parlak.value = 0; esya.yuz.titre.value = -99;
      sis.baslar(false); sis.elinde.value = 0; hal(false); fener.eskit();
    },
    /** Looks at the picture just drawn, and says how wide his pupils are now. */
    bebek: (t: number, egik: number, siste: number): number => { if (cizim.dolu()) bebek.olc(cizim.hedef('isik').texture, cizim.kacinci()); return bebek.simdi(t, egik, siste); }, olcum: bebek.olcum,
    /** The window or how finely things are drawn has changed. */
    boyutla: (o: Olculer): void => { const { en, boy } = cizim.olculer; if (o.en === en && o.boy === boy) cizim.olcekle(o.olcek); else { cizim.birak(); cizim = cizimKur(cizer, o, parcalar); } },
    /** The next picture is reckoned as if it were the first: all of the air, all shadows, nothing seen before. */
    tazele: (): void => { dolacak = true; cizim.unut(); fener.eskit(); eski = true; },
    /** The next picture owes nothing to the last: what is else renewed by turns (the mirrored picture, the veil) is drawn whole in it. */
    unut: (): void => { cizim.unut(); },
    /** For the developer's window: the address has been asked anew, and what was seen before is forgotten. */
    yeniden: (): void => {
      ampul = sayilar('ampul') ?? sahne.lamba.renk; farla = sayi('far', 1); perdede = sayi('perde', NaN); esinti = sayi('esinti', ESINTI); sis.golgesiz(sordu('kendisiz'));
      cizim.birak(); cizim = cizimKur(cizer, olculer, parcalar); fener.eskit(); eski = true;
    },
    golgesi: sis.elinde, kacinci: (): number => cizim.kacinci(), hedef: (ad: string) => cizim.hedef(ad),
  };
}
export type Kiyi = Awaited<ReturnType<typeof kiyiyiKur>>;
