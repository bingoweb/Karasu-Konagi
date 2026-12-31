// The path from the graves up to the chapel: its data comes in, all that stands there is made, and one moment after another is drawn. Fog, light, lanterns and plants are the forest road's and the shore's.
import { Matrix4, Mesh, Scene, Vector3, type NodeMaterial, type WebGPURenderer } from 'three/webgpu';
import { Discard, Fn, If, float, interleavedGradientNoise, max, mix, positionWorld, screenCoordinate, smoothstep, texture, uniform, vec3 } from '../goruntu/tsl.ts';
import { ayar, sayi, sordu } from '../goruntu/deneme.ts';
import { agacKur } from '../kiyi/agac.ts';
import { bebekKur } from '../kiyi/bebek.ts';
import { aynaKur, cizimKur, tasinanKur, type Olculer } from '../kiyi/cizim.ts';
import { esyaKur } from '../kiyi/esya.ts';
import { fenerKur } from '../kiyi/fener.ts';
import { gokKur } from '../kiyi/gok.ts';
import { ayKaroKur, golgeKur } from '../kiyi/golge.ts';
import { KOK, SAPEL, ikili, json } from '../kiyi/kok.ts';
import { kolKur } from '../kiyi/kol.ts';
import type { Hava, Sahne } from '../kiyi/sis.ts';
import type { An as YolAn } from '../orman/kur.ts';
import { isikKur } from '../orman/isik.ts';
import { ALEVDE, sisKur } from '../orman/sis.ts';
import { haleKur } from '../mezar/hale.ts';
import { BICIMLER, TABUT, salinan, YUKTE } from './bicim.ts';
import { dumanKur } from './duman.ts';
import { zeminKur } from './zemin.ts';

type Uc = [number, number, number];
/** One moment there. `uzakta` is what the lantern burns that the bearers have left on the first stone. */
export type An = Omit<YolAn, 'volt' | 'sonuk'> & { cukurda?: number; bankada?: number; gezerde?: number; /** how much the candles smoke, as if just blown out */ kor?: number };
const ESINTI = sayi('esinti', 1.8), GOKTE = ayar('gokte', 0.5), YAKINDA = 45;
const parlaklik = (v: Vector3): number => 0.3 * v.x + 0.6 * v.y + 0.1 * v.z;
/** The seven stones where a coffin was set down, from below; the lantern on the first of them (araclar/sapel/yer.py). */
export interface Yer { taslar: { yer: Uc; aci: number }[]; fener: Uc; /** the candles a coffin comes down on: on which stone, and which they are */ ezilen: [number, string, number][]; /** where the middle of the eighth hangs in the air */ havada: Uc }

const yeri_ = (esya: { takimlar: { ad: string; yerler: Float32Array }[] }, ad: string, i: number): Matrix4 => { const q = esya.takimlar.find((t) => t.ad === ad)?.yerler; return q ? new Matrix4().set(...([...q.slice(12 * i, 12 * i + 12), 0, 0, 0, 1] as unknown as Parameters<Matrix4['set']>)) : new Matrix4(); };

export async function sapelYolunuKur(cizer: WebGPURenderer, olculer: Olculer) {
  const [ilk, hava, agx, harita, Y, yerler] = await Promise.all([json<Sahne>(`${KOK}sis/sahne.json`), json<Hava>(`${KOK}sis/hava.json`), ikili(`${KOK}sis/agx.bin`), ikili(`${SAPEL}yuk.bin`), json<{ kose: [number, number]; adim: number; en: number; boy: number }>(`${SAPEL}yuk.json`), json<Yer>(`${SAPEL}sapel.json`)]);
  const sahne: Sahne = { ...ilk, gol: -99 };  // no lake lies here, and the car's headlight is a wood away
  const fener = await fenerKur(KOK, sayi('feneryuz', 1024)), asili = await fenerKur(KOK, sayi('asiliyuz', 1024)), fenerler = [fener, asili], sis = await sisKur(sahne, hava, fenerler, SAPEL), ay = new Vector3(...(sahne.ay as Uc));
  const ayna = aynaKur(sahne.gol), tasinan = tasinanKur(), poz = uniform(0), perde = ayar('perde', 0.08), onceki = texture(ayna.oku.value);
  const golge = golgeKur(sis.lamba as Vector3, 64, 64, 1), aydan = ayKaroKur(ay), isik = isikKur(sahne, sis, { far: golge.far, ay: aydan.golge }, fenerler, onceki);
  const tane = (kare: any): any => interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238))), onde = new Scene();
  const [gok_, uzaklar, zemin, esya, kol] = await Promise.all([gokKur(), agacKur(isik, tane, () => float(0).greaterThan(1), SAPEL, KOK), zeminKur(isik, SAPEL, [...yerler.taslar, { yer: yerler.havada }]), esyaKur(isik, BICIMLER, null, sahne.gol, SAPEL, isik.sonra && { goz: onde }), kolKur(isik, sis.lamba as Vector3, ay.clone().normalize(), undefined, { watt: 100, ten: [0.74, 0.98, 1.20], dolgu: 0.07, sarar: 0.10 })]);
  uzaklar.yakin.value = YAKINDA;
  const gokte = (d: any): any => gok_(vec3(d.xy, max(d.z, 0.035))).mul(mix(float(0.12), GOKTE, smoothstep(0.015, 0.20, d.z)));

  const yuk = new Int16Array(harita);
  /** How high one stands there. */
  const yerden = (x: number, y: number): number => {
    const u = Math.min(Math.max((x - Y.kose[0]) / Y.adim, 0), Y.en - 1.001), v = Math.min(Math.max((y - Y.kose[1]) / Y.adim, 0), Y.boy - 1.001), i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j, z = (p: number, q: number): number => yuk[q * Y.en + p]! / 1000;
    return (z(i, j) * (1 - a) + z(i + 1, j) * a) * (1 - b) + (z(i, j + 1) * (1 - a) + z(i + 1, j + 1) * a) * b;
  };

  if (isik.sonra) for (const f of fenerler) { const m = f.alev.material as NodeMaterial, ates = m.fragmentNode; m.fragmentNode = Fn(() => { If(isik.sonra!.arkada(positionWorld), () => { Discard(); }); return ates; })(); }
  const hale = haleKur(asili);
  if (isik.sonra) { const ates = (hale.levha.material as NodeMaterial).fragmentNode; (hale.levha.material as NodeMaterial).fragmentNode = Fn(() => { If(isik.sonra!.arkada(positionWorld), () => { Discard(); }); return ates; })(); }
  const duman = await dumanKur(SAPEL, fenerler, { value: new Vector3(...(sahne.gece_renk as Uc)) }, isik.sonra ? (p) => isik.sonra!.arkada(p) : undefined);
  const dunya = new Scene(), golgeler = new Scene(), aydaki = new Scene(), orman = uzaklar.orman(), bos = new Scene();
  dunya.add(...zemin.nesneler, orman, ...kol.goze); (isik.sonra ? onde : dunya).add(fener.alev, asili.alev, hale.levha, duman.nesne);
  kol.goster(false);
  const M = new Matrix4(), sag = new Vector3();
  const birak = (x: number, y: number, aci: number, dusen = -2.801): void => { M.makeRotationZ(aci).setPosition(x, y, yerden(x, y)); fener.koy(M); esya.tasi(M, dusen, 0); esya.ezen[0]!.value.set(x, y, 0.30); };
  /** The bearers' lantern stands on the first stone, or is gone out and is no longer there; when the eighth coffin hangs in the air it burns again, on the iron ring at that coffin's side. */
  const HALKA = new Matrix4().makeTranslation(0.532, -0.226, 0.188).multiply(new Matrix4().makeRotationX(-sayi('yaslan', 0.26))).multiply(new Matrix4().makeTranslation(0, 0, -0.294));  // its handle through the ring, its body leaning on the board
  const sekizinci = yeri_(esya, 'tabut', 7), dursun = (nerede: 'tasta' | 'halkada' | null): void => { const [x, y, z] = yerler.fener; if (nerede === 'tasta') M.makeRotationZ(0.7).setPosition(x, y, z); else if (nerede) M.copy(sekizinci).multiply(HALKA); else M.makeTranslation(4000, 4000, 0); asili.koy(M); esya.tasi(M, nerede === 'tasta' ? -2.801 : 0, 1); fener.solsun(); asili.solsun(); };
  dursun('tasta');
  const ipler = yeri_(esya, 'havada_ip', 0);
  /** So many stones, counted from below, carry a coffin, and the eighth hangs in the air: each of them stands there only since he passed it and looked back. */
  const yeri = (ad: string, i: number): Matrix4 => yeri_(esya, ad, i);
  const ezilen = yerler.ezilen.map(([tas, ad, i]) => [tas, ad, i, yeri(ad, i)] as const);
  const tabutlar: (readonly [string, number, Matrix4])[] = TABUT.flatMap((ad) => { const q = esya.takimlar.find((t) => t.ad === ad)?.yerler ?? new Float32Array(); return Array.from({ length: q.length / 12 }, (_, i) => [ad, i, yeri(ad, i)] as const); });
  let ilkIp: Matrix4 | null = null;
  const tabut = (var_: readonly number[]): void => { for (const [ad, i, m] of tabutlar) esya.koy(ad, i, var_.includes(i + 1) ? m : M.makeTranslation(4000, 4000, -50)); for (const [tas, ad, i, m] of ezilen) esya.koy(ad, i, var_.includes(tas) ? M.makeTranslation(4000, 4000, -50) : m); duman.dizil(var_.filter((i) => i < 8)); { const ip = yeri(`ipler_7`, 0); ilkIp ??= ip; esya.koy('ipler_7', 0, var_.includes(8) ? M.makeTranslation(4000, 4000, -50) : ilkIp); }  /* its own ropes are in the air with it */ esya.koy('havada_ip', 0, var_.includes(8) ? ipler : M.makeTranslation(4000, 4000, -50)); for (const [ad, i, m] of tabutlar) if (ad === 'tabut' && i < 7) { const e = m.elements, b = Math.hypot(e[0], e[1]); YUKTE[i]!.value.set(var_.includes(i + 1) ? e[12] : 4000, e[13], e[0] / b, e[1] / b); } zemin.izler(var_); fener.solsun(); asili.solsun(); };
  /** For each lantern the ground itself stands in the light's way: what burns in a grave lights nothing beside it but through its mouth. */
  const yerleri = new Map<Scene, Mesh[]>(), yerGolgesi = (s: Scene, f: Vector3): void => {
    let q = yerleri.get(s); if (!q) { q = zemin.golgelik.map((o) => { const c = new Mesh(o.geometry, o.material); c.position.copy(o.position); c.scale.copy(o.scale); c.frustumCulled = false; c.updateMatrixWorld(); return c; }); yerleri.set(s, q); s.add(...q); }
    for (const [i, c] of q.entries()) c.visible = isinir || zemin.ortalar[i]!.distanceToPoint(f) < 7;
  };

  const parcalar = { sahne, sis, isik, fener, gokte, agx, ayna, tasinan, poz, perde, aynasiz: true, onde }, gece = new Vector3(...(sahne.gece_renk as Uc)), yukari = new Vector3(), bakilan = new Vector3();
  let isinir = false, esinti = ESINTI, cizim = cizimKur(cizer, olculer, parcalar), eski = true;
  const bebek = bebekKur(cizer);

  const ciz = (t: number, a: An): void => {
    const k = cizim.kacinci(), kare = k % 61;
    sag.set(0, 0, 1).cross(a.arka).normalize(); yukari.copy(a.arka).cross(sag);
    poz.value = a.poz; onceki.value = cizim.hedef('isik').texture;
    cizim.bak({ yer: a.yer, sag, yukari, arka: a.arka, ax: a.ax, ay: a.ay }); sis.dur(a.yer, a.adim, a.pay, a.boy, a.salinim); sis.ilerle(24 + esinti * t, k, 24 + t);
    (isik.renk.value as Vector3).set(0, 0, 0); isik.gece.value = a.gece; fener.yan(a.watt, t); asili.yan(a.uzakta, t + 3.7); fener.kare.value = asili.kare.value = kare;
    sis.alevde.value = a.alevde ?? ALEVDE; sis.ikincide.value = a.cukurda ?? sayi('cukurda', 1); sis.bankada.value = a.bankada ?? 1; sis.gezerde.value = a.gezerde ?? 1; sis.yigin.value = a.yigin ?? 0; if (a.obur) sis.obur.value.set(a.obur.x, a.obur.y, a.obur.yigin); else sis.obur.value.set(0, 0, 0); sis.alisir.value = a.alisir ?? 0; sis.elkis.value = a.elkis ?? 1; sis.yaprakta.value = a.yaprakta ?? 1; isik.mat.value = a.mat ?? 0; sis.cekirdek.value = a.cekirdek ?? 0; sis.renkler.value.set(0, parlaklik(gece) * a.gece, parlaklik(fener.renk.value as Vector3));
    duman.simdi(t, a.kor ?? 0);
    for (const f of fenerler) f.alev.renderOrder = -a.yer.distanceTo(f.yer.value);
    cizer.info.reset(); sis.hazirla(cizer, k === 0 || eski);
    if (k === 0 || eski) golge.ciz(cizer, golgeler);
    bakilan.copy(a.yer).addScaledVector(a.arka, -9).setZ(a.yer.z - 1);
    aydan.ciz(cizer, aydaki, bakilan, a.yer, eski, (s, kam, boy) => { esya.sec('ay', s, kam, boy); });
    eski = false;
    fener.ciz(cizer, (_ad, s, kam, boy) => { esya.sec('fener', s, kam, boy); yerGolgesi(s, fener.yer.value); }); asili.ciz(cizer, (_ad, s, kam, boy) => { esya.sec('fenerB', s, kam, boy); yerGolgesi(s, asili.yer.value); });
    isik.kare.value = golge.kare.value = aydan.kare.value = esya.kare.value = uzaklar.kare.value = zemin.kare.value = kare; esya.zaman.value = zemin.saat.value = salinan.saat.value = t; esya.gozu.value.copy(a.yer);
    cizim.ciz(dunya, bos, () => {}, (kamera, boy) => { hale.bak(kamera); esya.sec('goz', dunya, kamera, boy); uzaklar.sec(orman, kamera); if (isinir) for (const o of zemin.nesneler) o.visible = true; else zemin.sec(kamera, boy, a.arka); });
  };
  sis.golgesi.far = (q: any): any => golge.siste(q);
  return {
    sahne, sis, isik, fener, asili, esya, kol, tasinan, dunya, yerden, yerler, ciz, birak, dursun, tabut, halka: zemin.halka, golgesi: sis.elinde,
    /** The first picture: everything is drawn once, wherever it stands, so that no program is left to be made while he walks; to be followed by `tazele`. */
    isin: (t: number, a: An): void => { esya.isit(isinir = true); ciz(t, a); esya.isit(isinir = false); },
    bebek: (t: number, egik: number, siste: number): number => { if (cizim.dolu()) bebek.olc(cizim.hedef('isik').texture, cizim.kacinci()); return bebek.simdi(t, egik, siste); }, olcum: bebek.olcum,
    boyutla: (o: Olculer): void => { const { en, boy } = cizim.olculer; if (o.en === en && o.boy === boy) cizim.olcekle(o.olcek); else { cizim.birak(); cizim = cizimKur(cizer, o, parcalar); } },
    tazele: (): void => { cizim.unut(); fener.eskit(); asili.eskit(); eski = true; },
    /** For the developer's window: the address has been asked anew, and what was seen before is forgotten. */
    yeniden: (): void => { esinti = sayi('esinti', ESINTI); sis.golgesiz(sordu('kendisiz')); cizim.birak(); cizim = cizimKur(cizer, olculer, parcalar); fener.eskit(); asili.eskit(); eski = true; },
    kacinci: (): number => cizim.kacinci(), hedef: (ad: string) => cizim.hedef(ad),
  };
}
export type SapelYolu = Awaited<ReturnType<typeof sapelYolunuKur>>;
