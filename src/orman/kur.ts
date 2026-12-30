// The forest road: its data comes in, all that stands there is made, and one moment after another is drawn. The car, its headlight and those who stand before it are the shore's (kiyi/), a few steps behind him.
import { Scene, Matrix4, Vector3, type NodeMaterial, type WebGPURenderer } from 'three/webgpu';
import { Discard, Fn, If, float, interleavedGradientNoise, max, mix, positionWorld, screenCoordinate, smoothstep, texture, uniform, vec3 } from '../goruntu/tsl.ts';
import { ayar, sayi, sayilar, sordu } from '../goruntu/deneme.ts';
import { agacKur } from '../kiyi/agac.ts';
import { bebekKur } from '../kiyi/bebek.ts';
import { BICIM } from '../kiyi/bicim.ts';
import { aynaKur, cizimKur, tasinanKur, type Olculer } from '../kiyi/cizim.ts';
import { esyaKur, type Bicim, type Burulur } from '../kiyi/esya.ts';
import { yanis, type Sonuk } from '../kiyi/far.ts';
import { fenerKur } from '../kiyi/fener.ts';
import { gokKur } from '../kiyi/gok.ts';
import { ayKaroKur, golgeKur } from '../kiyi/golge.ts';
import { KOK, YOL, ikili, json } from '../kiyi/kok.ts';
import { kolKur } from '../kiyi/kol.ts';
import type { Hava, Sahne } from '../kiyi/sis.ts';
import { cizgiKur } from './gezi.ts';
import { isikKur } from './isik.ts';
import type { Duran } from './oluler.ts';
import { oturak, SALINCAK } from './salincak.ts';
import { ALEVDE, sisKur } from './sis.ts';
import { zeminKur } from './zemin.ts';

type Uc = [number, number, number];
/** One moment of the road: who looks from where, and how the lamps burn. */
export interface An {
  /** how much of his lantern's light hangs in the fog of this place */
  alevde?: number;
  elkis?: number;                                               // how much of its light his lantern lays on his own hand and sleeve: under its cap they stand in half shade (default 1)
  yaprakta?: number;                                            // how strongly the bright fog shines through leaves and thin cloth at this place (default 1)
  cekirdek?: number;                                            // within how many metres of the far lantern the fog's glow and the lit grass grow no brighter (default 0): or they wash the lantern itself away
  mat?: number;                                                 // how dull the wet mud between the puddles is at this place (0 to 1, default 0)
  alisir?: number;                                              // square metres: how far his eye has settled to what his own lantern lights at arm's length, so that the wood behind it is not lost
  yigin?: number;                                               // how thick the bank of fog stands round that lantern: 1, thinner when he is close to it
  obur?: { x: number; y: number; yigin: number };              // the second bank: where that lantern has just been, or is about to be
  yer: Vector3; arka: Vector3; ax: number; ay: number;          // his eyes, the way behind him, how far he sees aside and up on every metre
  boy: number; adim: number; pay: number; salinim: number;      // for his shadow, as at the shore
  poz: number; watt: number; volt: number; sonuk: Sonuk; gece: number;
  uzakta: number;                                               // what the lantern burns that stands ahead of him
}
const YAKINDA = 45;  // metres: as far as the trees stand there in the flesh; beyond them their pictures
const ESINTI = sayi('esinti', 1.8), GOKTE = ayar('gokte', 0.5);
const OTTA = ayar('otardi', 13), EGRELTIDE = ayar('egreltiardi', 18), CAPUTTA = ayar('caputardi', 8), GOVDEDE = ayar('govdeardi', 5);  // how much of the bright fog behind them shines through thin leaves, through thin rags
const parlaklik = (v: Vector3): number => 0.3 * v.x + 0.6 * v.y + 0.1 * v.z;
const agac = (kabuk: string, gecis: [number, number], ton: Uc): [Bicim, Bicim] => [{ tur: 'govde', kabuk, gecis, ton, ardi: GOVDEDE, esner: 0.0006, kadar: YAKINDA, esik: 3 }, { tur: 'igne', kabuk, cift: true, esner: 0.0006, kadar: YAKINDA, esik: 3 }];
const AGAC = { cam_a: agac('cam', [1.47, 2.0], [0.8, 0.8, 0.8]), cam_b: agac('cam', [1.25, 1.7], [0.8, 0.8, 0.8]), cam_c: agac('cam', [1.73, 2.39], [0.8, 0.8, 0.8]), goknar_a: agac('goknar', [1.46, 2.0], [0.8, 0.8, 0.8]), goknar_c: agac('goknar', [1.47, 2.48], [0.8, 0.8, 0.8]) };
/** What grows and lies on the ground: every family is cut out of one sheet of photographs (araclar: ot_ham.py). */
const otlar = (aile: string, kac: number, b: Bicim): [string, Bicim][] => Array.from({ length: kac }, (_, k) => [`${aile}_${k}`, { tur: 'igne', kabuk: aile, cift: true, esner: 0, ezilir: aile === 'ot' || aile === 'cim' || aile === 'cali', ...(aile === 'ot' || aile === 'cim' || aile === 'cali' ? { ardi: OTTA } : {}), ...b }]);
const YERDE = [...otlar('ot', 9, { kart: 'ot', kadar: 34, esik: 7, gecir: 0.45, ton: [0.54, 0.47, 0.50] }), ...otlar('cim', 6, { golgesiz: true, levha: 1024, kadar: 16, esik: 6, gecir: 0.3, ton: [0.60, 0.49, 0.46] }), ...otlar('cali', 4, { kart: 'cali', kadar: 34, esik: 7, ton: [0.6, 0.6, 0.6] }), ...otlar('yosun', 4, { golgesiz: true, levha: 1024, kadar: 14, esik: 6, gecir: 0.2, ton: [0.42, 0.40, 0.36] }),
  ...otlar('dalcik', 6, { golgesiz: true, kadar: 14, levha: 1024, cift: false, gecir: 0, ton: [0.42, 0.40, 0.38] }), ...otlar('ince', 3, { kadar: 20, levha: 1024, cift: false, gecir: 0, ton: [0.5, 0.48, 0.46] }), ...otlar('kok', 2, { cift: false, gecir: 0, ton: [0.6, 0.58, 0.55] }), ...otlar('devrik', 1, { cift: false, gecir: 0, ton: [0.55, 0.53, 0.5] }), ...otlar('serpme', 10, { golgesiz: true, levha: 1024, esik: 4, gecir: 0.12, ton: [0.36, 0.33, 0.30] }), ...otlar('kabukcuk', 3, { kadar: 12, golgesiz: true, levha: 1024, cift: false, gecir: 0, ton: [0.45, 0.43, 0.41] })];
const BOYUN = { iri: [-0.058, -0.136, 1.66], kadin: [0.009, -0.074, 1.51], kambur: [0.098, -0.201, 1.48], bagli: [-0.005, -0.09, 1.58], nine: [0.0, -0.10, 1.20] } satisfies Record<string, [number, number, number]>;  // where the cord ties each one's neck, metres in its own frame
/** The dried tree that closes over the road at the sixtieth metre, and all that the seven villages have tied to it. Its twigs are kept fine from afar: without them the rags would hang from nothing. */
const DILEK: Record<string, Bicim> = { iz_bez: { tur: 'igne', kabuk: 'keten', cift: true, gecir: 0.03, ton: [0.92, 0.94, 0.96], esik: 2 }, dilek_agac: { nemli: 0.4, esik: 0.4, derin: ayar('kabuk', 2.2), ardi: GOVDEDE, ton: [1.75, 1.78, 1.85] }, dilek_caput: { tur: 'igne', kabuk: 'caput', asili: 'bez', cift: true, gecir: 0.35, ardi: CAPUTTA, ton: [0.95, 0.97, 1.0], esik: 0.6 }, dilek_bez: { asili: 'bez', cift: true, yumusak: true, nemli: 0.5, islak: 1, dokuma: 0.35, gecir: 0.22, esik: 0.3 }, dilek_orgu: { asili: 'sac', nemli: 0.4, esik: 4 }, dilek_baslik: { tur: 'igne', kabuk: 'baslik', asili: 'baslik', cift: true, golgesiz: true, gecir: 0.4, sarar: 0.5, ardi: ayar('ardi', 14), ton: [0.50, 0.57, 0.68], esik: 2 } };
const OLU: Bicim = { cift: true, nemli: 0.55, ton: [0.78, 0.80, 0.80] };
const DUZGUN = ayar('kefenduz', 0.6), SOLGUN = ayar('solgun', 0.8);  // how soft the shrouds' folds lie, how far their baked dark is lifted
const kefenli = (canli: Uc): Bicim => ({ ...OLU, nemli: 0.55, islak: 1, canli, dokuma: 0.42, duzgun: DUZGUN, solgun: SOLGUN, sarar: 0.25, ton: [0.86, 0.92, 1.0] });
/** Shrouds whose skin has been made linen already (araclar/orman/olu/kefen_leke.py): stained, damp and evenly lit, so little is left to be done to them here. */
const ketenli = (canli: Uc): Bicim => ({ ...kefenli(canli), nemli: 0.3, solgun: ayar('ketensolgun', 0.15), kendirengi: ayar('kendirengi', 0.7), ton: [1.0, 1.04, 1.12] });
/** The washed dead; `_es` is the same body as in a mirror, so that no two in a company are alike. */
const KEFENLILER: Record<string, Bicim> = { olu_iri: ketenli(BOYUN.iri), olu_kadin: { ...kefenli(BOYUN.kadin), ton: [0.74, 0.79, 0.86] }, olu_kambur: ketenli(BOYUN.kambur), olu_bagli: ketenli(BOYUN.bagli), olu_nine: ketenli(BOYUN.nine) };
export const OLULER = Object.keys(KEFENLILER);
/** The one who comes after him (izleyen.ts), and which of her kind's sixteen places is kept for her. */
export const IZLEYEN = ['olu_kadin', 15] as const;
/** The one of the dead he can walk right up to, with what is her own: she stands where her place was measured for her. */
const YAKINLAR: ReadonlySet<string> = new Set(['olu_yakin', 'olu_bas', 'olu_sac', 'olu_ip']);
/** The covered woman once more, for the one who stands within reach: her head is a thing of its own, so finely made that it may be looked at closely (bas_yap.py, yakin_yap.py). */
const BURULUR: Burulur = [0.9955, 1.050, 0.060];  // between the cord and the mouth
const YAKINKI: Record<string, Bicim> = {
  olu_yakin: { ...KEFENLILER.olu_kadin!, dokuma: 0.2, duzgun: 0.15, solgun: ayar('yakinsolgun', 0.72), boyasi: [0.158, 0.180, 0.226], kuru: ayar('kuru', 0.92), derin: 1, ardi: ayar('kefenardi', 6), sarar: 0.12, burulur: [0.9955, 1.050, 0.060, 1e-9], soner: 0.30, esik: 1 },
  olu_bas: { ...KEFENLILER.olu_kadin!, cift: false, dokuma: 0.2, duzgun: 0, solgun: ayar('bassolgun', 0.45), sarar: 0.1, boyasi: [0.69, 0.92, 1.25], kuru: ayar('baskuru', 0.80), goz: [0.050, -0.142, 1.643, 0.016], burulur: BURULUR, soner: 0.35, esik: 1 },
  olu_ip: { canli: BOYUN.kadin, tur: 'igne', kabuk: 'oluip', cift: true, gecir: 0.02, ton: [0.058, 0.115, 0.30], burulur: [0.9955, 1.050, 0], esik: 1 },  // the rope round her neck, photographed
  olu_sac: { canli: BOYUN.kadin, tur: 'igne', kabuk: 'olusac', cift: true, ton: [0.42, 0.47, 0.56], ardi: ayar('sacardi', 12), gecir: 0.04, telli: ayar('telli', 0.22), burulur: [0.9955, 1.050, -0.020], esik: 1 },  // photographs of wet hair in strips along her back
  kadin_sac: { canli: BOYUN.kadin, tur: 'igne', kabuk: 'olusac', cift: true, ton: [1.1, 1.15, 1.25], ardi: ayar('kadinsacardi', 14), gecir: 0.04, telli: ayar('kadintelli', 0.22), esik: 1 },  // and over the one who comes after him, from the crown down
};
const BICIMLER: Record<string, Bicim> = {
  ...Object.fromEntries(Object.entries(BICIM).filter(([ad]) => ad.startsWith('egrelti_') || ad.startsWith('fener')).map(([ad, b]) => [ad, ad.startsWith('egrelti_') ? { ...b, kart: 'egrelti', ardi: EGRELTIDE, esik: 2, ton: (b.ton ?? [1, 1, 1]).map((v, i) => v * [0.72, 0.84, 0.98][i]!) as Uc } : b])), ...Object.fromEntries(Object.entries(AGAC).flatMap(([ad, [govde, igne]]) => [[`${ad}_govde`, govde], [`${ad}_igne`, igne]])),
  olu_agac: { nemli: 0.12, derin: 1.8, ayakta: 1.2, cift: true, esik: 2, ardi: GOVDEDE, ton: [2.1, 2.15, 2.25] }, salincak: { nemli: 0.35, esik: 1, ardi: 1, ton: [0.44, 0.57, 0.80] },
  ...Object.fromEntries(YERDE), ...DILEK, ...KEFENLILER, ...YAKINKI, ...Object.fromEntries(Object.entries(KEFENLILER).map(([ad, b]) => [`${ad}_es`, { ...b, gibi: ad }])),
};

export async function yoluKur(cizer: WebGPURenderer, olculer: Olculer) {
  const [ilk, hava, agx, harita] = await Promise.all([json<Sahne>(`${KOK}sis/sahne.json`), json<Hava>(`${KOK}sis/hava.json`), ikili(`${KOK}sis/agx.bin`), ikili(`${YOL}yol_yuk.bin`)]);
  const sahne: Sahne = { ...ilk, gol: -99 };  // no lake lies here
  const fener = await fenerKur(KOK, sayi('feneryuz', 1024)), uzakFener = await fenerKur(), fenerler = [fener, uzakFener], sis = await sisKur(sahne, hava, fenerler, YOL), ay = new Vector3(...(sahne.ay as Uc));
  const ayna = aynaKur(sahne.gol), tasinan = tasinanKur(), poz = uniform(0), perde = ayar('perde', 0.08), onceki = texture(ayna.oku.value);
  const golge = golgeKur(sis.lamba as Vector3, 4096, 2048, 150), aydan = ayKaroKur(ay), isik = isikKur(sahne, sis, { far: golge.far, ay: aydan.golge }, fenerler, onceki);
  const tane = (kare: any): any => interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238)));
  const onde = new Scene();
  const [gok_, uzaklar, zemin, esya, kol] = await Promise.all([gokKur(), agacKur(isik, tane, () => float(0).greaterThan(1), YOL, KOK), zeminKur(isik, YOL), esyaKur(isik, BICIMLER, () => 0, sahne.gol, YOL, isik.sonra && { goz: onde }), kolKur(isik, sis.lamba as Vector3, ay.clone().normalize())]);
  uzaklar.yakin.value = YAKINDA;
  const gokte = (d: any): any => gok_(vec3(d.xy, max(d.z, 0.035))).mul(mix(float(0.12), GOKTE, smoothstep(0.015, 0.20, d.z)));  // where the wood goes on behind what stands here no sky is to be seen

  // how high one stands there, on the road and beside it: every ten centimetres
  const yuk = new Int16Array(harita), Y = (await json<{ yuk: { kose: [number, number]; adim: number; en: number; boy: number } }>(`${YOL}yol_yuk.json`)).yuk;
  const yerden = (x: number, y: number): number => {
    const u = Math.min(Math.max((x - Y.kose[0]) / Y.adim, 0), Y.en - 1.001), v = Math.min(Math.max((y - Y.kose[1]) / Y.adim, 0), Y.boy - 1.001), i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j, z = (p: number, q: number): number => yuk[q * Y.en + p]! / 1000;
    return (z(i, j) * (1 - a) + z(i + 1, j) * a) * (1 - b) + (z(i, j + 1) * (1 - a) + z(i + 1, j + 1) * a) * b;
  };
  /** How deep a hem that is 0.26 m wide has to sink into sloping ground so that it hangs free on no side: two centimetres at least, five at most (over the edge of a rut the cloth hangs down). */
  const batar = (x: number, y: number): number => { const z = yerden(x, y); let d = 0.02; for (let i = 0; i < 8; i++) d = Math.max(d, z - yerden(x + 0.26 * Math.cos(i * Math.PI / 4), y + 0.26 * Math.sin(i * Math.PI / 4))); return Math.min(d, 0.05); };
  const cizgi = cizgiKur(zemin.C, zemin.T, zemin.her), { yolda } = cizgi;

  // the flames are laid over the finished light, wherever nothing stands before them
  if (isik.sonra) for (const f of fenerler) { const m = f.alev.material as NodeMaterial, ates = m.fragmentNode; m.fragmentNode = Fn(() => { If(isik.sonra!.arkada(positionWorld), () => { Discard(); }); return ates; })(); }
  const dunya = new Scene(), golgeler = new Scene(), aydaki = new Scene(), orman = uzaklar.orman(), bos = new Scene();
  dunya.add(...zemin.nesneler, orman, ...kol.goze); (isik.sonra ? onde : dunya).add(fener.alev, uzakFener.alev);
  golgeler.add(...zemin.golgelik);
  kol.goster(false);
  const M = new Matrix4(), sag = new Vector3();
  const birak = (f: typeof fener, hangi: number, x: number, y: number, aci: number, dusen = -2.801): void => { M.makeRotationZ(aci).setPosition(x, y, yerden(x, y)); f.koy(M); esya.tasi(M, dusen, hangi); esya.ezen[hangi]!.value.set(x, y, 0.30); };
  birak(uzakFener, 1, 0, 60, 0);
  /** One of the dead stands there, looking that way (radians from +x). */
  const nerede_ = new Map<string, Vector3>(), kipirdadi = (q: Vector3): void => { aydan.eskit(q, 1.3); for (const f of fenerler) if (f.yer.value.distanceTo(q) < 7) f.eskit(); };  // where each of them stands, and what light must be looked at anew when one has moved
  const dursun = (ad: string, hangi: number, x: number, y: number, bakar: number, boy = 1): void => { if (ad === 'olu_yakin') for (const o of YAKINLAR) if (o !== ad) dursun(o, hangi, x, y, bakar, boy); if (ad === IZLEYEN[0] && hangi === IZLEYEN[1]) dursun('kadin_sac', 0, x, y, bakar, boy); esya.koy(ad, hangi, M.makeRotationZ(bakar + Math.PI / 2).scale(sag.set(ad.endsWith('_es') ? -boy : boy, boy, boy)).setPosition(x, y, yerden(x, y) - (YAKINLAR.has(ad) ? 0.02 : batar(x, y)))); esya.ezen[2]!.value.set(x, y, 0.42); zemin.basan.value.set(x, y, 0.36 * boy);
    const eski_ = nerede_.get(`${ad}${hangi}`), simdi = new Vector3(x, y, yerden(x, y) + 0.95 * boy); if (eski_) kipirdadi(eski_); kipirdadi(simdi); nerede_.set(`${ad}${hangi}`, simdi);
  };
  /** A whole company of them stands on the road; none (an empty list) sends them away. */
  const diz = (kimler: Duran[]): void => {
    const kacinci: Record<string, number> = {};
    for (const [ad, s, sol, donuk, boy] of kimler) { const p = yolda(s), i = kacinci[ad] = (kacinci[ad] ?? 0) + 1; dursun(ad, i, p.x - p.ty * sol, p.y + p.tx * sol, Math.atan2(p.ty, p.tx) + donuk, boy); }
    for (const ad of OLULER.flatMap((x) => [x, `${x}_es`])) for (let i = (kacinci[ad] ?? 0) + 1; i < IZLEYEN[1]; i++) esya.koy(ad, i, M.makeTranslation(4000, 4000, -50));
  };
  /** The empty swing: its ropes stand so far (radians, ahead along the road) from hanging straight. The lanterns' and the moon's shadows of it go with it. */
  const sarkac = { fener: NaN, ay: NaN }, salla = (aci: number): void => {
    const { x, y, z, tx, ty } = SALINCAK, c = Math.cos(aci), s = Math.sin(aci);
    esya.koy('salincak', 0, M.set(-ty, -tx * c, -tx * s, x, tx, -ty * c, -ty * s, y, 0, -s, c, z, 0, 0, 0, 1));
    const o = oturak(aci), oturan = new Vector3(o.x, o.y, o.z), yari = new Vector3((o.x + x) / 2, (o.y + y) / 2, (o.z + z) / 2);
    if (!(Math.abs(aci - sarkac.fener) < 0.006)) { sarkac.fener = aci; for (const f of fenerler) if (f.yer.value.distanceTo(oturan) < 7) f.eskit(oturan, yari); }
    if (!(Math.abs(aci - sarkac.ay) < 0.02)) { sarkac.ay = aci; aydan.eskit(oturan, 0.6); aydan.eskit(yari, 0.6); }
  };
  /** Whoever stands there turns the head by so much (radians, to its left). */
  const baksin = (x: number, y: number, aci: number): void => { esya.donen.value.set(x, y, aci); aydan.eskit(new Vector3(x, y, yerden(x, y) + 1.5), 0.6); };

  const parcalar = { sahne, sis, isik, fener, gokte, agx, ayna, tasinan, poz, perde, aynasiz: true, onde }, gece = new Vector3(...(sahne.gece_renk as Uc)), yukari = new Vector3(), bakilan = new Vector3();
  let ampul = sayilar('ampul') ?? sahne.lamba.renk, farla = sayi('far', 1), esinti = ESINTI, cizim = cizimKur(cizer, olculer, parcalar), eski = true;
  const bebek = bebekKur(cizer);

  const ciz = (t: number, a: An): void => {
    const k = cizim.kacinci(), kare = k % 61;
    sag.set(0, 0, 1).cross(a.arka).normalize(); yukari.copy(a.arka).cross(sag);
    poz.value = a.poz; onceki.value = cizim.hedef('isik').texture;
    cizim.bak({ yer: a.yer, sag, yukari, arka: a.arka, ax: a.ax, ay: a.ay }); sis.dur(a.yer, a.adim, a.pay, a.boy, a.salinim); sis.ilerle(24 + esinti * t, k, 24 + t);
    const far = (isik.renk.value as Vector3).fromArray(yanis(t, ampul, a.volt, a.sonuk)).multiplyScalar(farla);
    isik.gece.value = a.gece; fener.yan(a.watt, t); uzakFener.yan(a.uzakta, t + 3.7); uzakFener.tavan.value = 15000; fener.kare.value = uzakFener.kare.value = kare;
    sis.alevde.value = a.alevde ?? ALEVDE; sis.yigin.value = a.yigin ?? 1; if (a.obur) sis.obur.value.set(a.obur.x, a.obur.y, a.obur.yigin); sis.alisir.value = a.alisir ?? 0; sis.elkis.value = a.elkis ?? 1; sis.yaprakta.value = a.yaprakta ?? 1; isik.mat.value = a.mat ?? 0; sis.cekirdek.value = a.cekirdek ?? 0; sis.renkler.value.set(parlaklik(far), parlaklik(gece) * a.gece, parlaklik(fener.renk.value as Vector3));
    [...nerede_.values()].map((q) => [q.distanceTo(a.yer), q] as const).toSorted((q, w) => q[0] - w[0]).slice(0, isik.ayakta.length).forEach(([, q], i) => { isik.ayakta[i]!.value.set(q.x, q.y, yerden(q.x, q.y), 0.38); });
    for (const f of fenerler) f.alev.renderOrder = -a.yer.distanceTo(f.yer.value);  // the nearer flame over the farther
    cizer.info.reset(); sis.hazirla(cizer, k === 0 || eski);
    if (k === 0 || eski) { esya.sec('golge', golgeler, golge.kamera, golge.boy * 2); golge.ciz(cizer, golgeler); }
    bakilan.copy(a.yer).addScaledVector(a.arka, -9).setZ(a.yer.z - 1);
    aydan.ciz(cizer, aydaki, bakilan, a.yer, eski, (s, kam, boy) => { esya.sec('ay', s, kam, boy); });
    eski = false;
    fener.ciz(cizer, esya.sec); uzakFener.ciz(cizer, (_ad, s, kam, boy) => { esya.sec('fenerB', s, kam, boy); });
    isik.kare.value = golge.kare.value = aydan.kare.value = esya.kare.value = uzaklar.kare.value = zemin.kare.value = kare; esya.zaman.value = t; esya.gozu.value.copy(a.yer);
    cizim.ciz(dunya, bos, () => {}, (kamera, boy) => { esya.sec('goz', dunya, kamera, boy); uzaklar.sec(orman, kamera); zemin.sec(kamera, boy, a.arka); });
  };
  sis.golgesi.far = (q: any): any => golge.siste(q);
  return {
    sahne, sis, isik, fener, uzakFener, esya, kol, tasinan, dunya, yerden, cizgi, yolda, ciz,
    /** The first picture: everything is drawn once, wherever it stands, so that no program is left to be made while he walks; to be followed by `tazele`. */
    isin: (t: number, a: An): void => { esya.isit(true); ciz(t, a); esya.isit(false); }, birak, dursun, diz, baksin, salla, golgesi: sis.elinde,
    bebek: (t: number, egik: number, siste: number): number => { if (cizim.dolu()) bebek.olc(cizim.hedef('isik').texture, cizim.kacinci()); return bebek.simdi(t, egik, siste); }, olcum: bebek.olcum,
    boyutla: (o: Olculer): void => { const { en, boy } = cizim.olculer; if (o.en === en && o.boy === boy) cizim.olcekle(o.olcek); else { cizim.birak(); cizim = cizimKur(cizer, o, parcalar); } },
    tazele: (): void => { cizim.unut(); fener.eskit(); uzakFener.eskit(); eski = true; },
    /** For the developer's window: the address has been asked anew, and what was seen before is forgotten. */
    yeniden: (): void => {
      ampul = sayilar('ampul') ?? sahne.lamba.renk; farla = sayi('far', 1); esinti = sayi('esinti', ESINTI); sis.golgesiz(sordu('kendisiz'));
      cizim.birak(); cizim = cizimKur(cizer, olculer, parcalar); fener.eskit(); uzakFener.eskit(); eski = true;
    },
    kacinci: (): number => cizim.kacinci(), hedef: (ad: string) => cizim.hedef(ad),
  };
}
export type Orman = Awaited<ReturnType<typeof yoluKur>>;
