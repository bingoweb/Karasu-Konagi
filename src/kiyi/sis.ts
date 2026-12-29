// The fog of the shore for an eye that walks: the same lumps, the same reckoned air and the same light as blender/kaba/sis.py, marched on the graphics card.
import {
  Data3DTexture, DataTexture, ByteType, HalfFloatType, LinearFilter, LinearMipmapLinearFilter, NearestFilter, RepeatWrapping, ClampToEdgeWrapping, RGBAFormat, RGFormat, RedFormat, Storage3DTexture,
  UnsignedByteType, Vector3, NoColorSpace, type Texture,
} from 'three/webgpu';
import { abs, acos, atan, Break, ceil, clamp, dot, exp, float, floor, Fn, fract, If, instanceIndex, int, length, log, log2, Loop, max, min, mix, normalize, pow, screenCoordinate, screenUV, select, sign, sin, sqrt, tan, texture, texture3D, textureStore, uint, uniform, uvec3, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import { KOK, ikili, json } from './kok.ts';
import { sayi, sordu } from '../goruntu/deneme.ts';

export interface Maske { dosya: string; uzak: number; genis: number; yuksek: number; en: number; boy: number }
export interface Goz { yer: number[]; sag: number[]; yukari: number[]; arka: number[]; mercek: number; sensor: number; duvar: number; poz: number; maske: Record<string, Maske[]> }
export interface Izgara { kose: number[]; hucre: number[]; boy: number[] }
export interface Sahne {
  lamba: { yer: number[]; yon: number[]; genis: number; yuksek: number; koni: number; guc: number; renk: number[]; desen: [number, number, number][] };
  gece_renk: number[]; buhar: [number, number, number]; gol: number; ay: number[]; goz: Record<string, Goz>; gezen: Izgara; pus: Izgara;
  sis: { slope: number; first: number; near: number; grows: number; most: number; hem: number[] };
}
export interface Hava { gurultu: { n: number; tepe: number[] }; girdap: { n: number; metre: number; tepe: number }; hava: { kare: number; boy: number[]; hiz: number; kose: number[]; her: number; dongu: number } }

const TURN = 8, DRIFT = new Vector3(0.09, -0.21, 0), LUMPS = sayi('lumps', 1.5), ONWARD = 0.864, RING = 5 * Math.PI / 180;
const HUZMEDE = sayi('huzmede', 12);  // so many looks at least on a way across the headlight's beam
const AGIZ_PAYI = sayi('agizbugu', 0.10);  // of the steam the mouth draws in: the black water under it must be seen
const TOPAKTA = sayi('topakta', 0.6);  // how far the steps follow the lumps themselves, not only the even fog
const BUHAR_BITER = [-6.5, -1.0] as const;  // the steam lies over the open water; towards the shore the air clears
const YAYAR = sayi('yayar', 0.019);  // how far the lake's steam spreads the headlight's beam, radians to a metre of way
const LAMBADA = sayi('lambada', 1.7);  // within so many metres of the headlight its warmth stirs the steam even: no lumps there, the beam begins smooth at its glass
const KURUR = [0.60, 0.92] as const, FENER_SISTE = 0.08;  // the lantern dries the fog within so many metres, by so much; how strong its halo is held
const MIRROR = 0.035, CAM = 0.0606;  // metres: how broad the beam is where it leaves the lamp's mirror, as the spread of a bell curve
const DIPTE = sayi('dipte', 2.5);  // how much more light wanders in the fog at the ground, from the lit mud
const FENERI = sayi('feneri', 1.7);
const GOBEK = sayi('gobek', 0.026);  // the bright heart of that mirror: it draws the edge of his own shadow, near as he stands to it
const OWN = { a: new Vector3(-13, -12, -0.3), c: 0.3, n: [87, 97, 26] as const };
// The shore's own fog lies in here; beyond is only the thin haze of the wood.
const KUTU = { a: new Vector3(-40, -13, -0.3), b: new Vector3(40, 17, 6.6) } as const;
const PAY = 0.42;  // how much fog one step may hold: a fresh look every time a third of the light is gone
const ENCOK = 44;  // steps
const KEZ = sayi('kez', 5);  // in so many pictures the whole grid of the lumps is new
const KIVRIM = sayi('kivrim', 0.85);  // how much darker the light that wanders in the fog is behind a lump
const INCELIR = sayi('incelir', 0.2);  // how far a thin place of the wall falls behind the mean, beside how far a thick one stands out
const TUY = sayi('tuy', 0.26);  // how strong the finest wisps are beside the lumps
const HEPSI = sordu('butun');  // the whole grids, also where nobody looks: only to measure what it costs

const uc = (v: number[]): Vector3 => new Vector3(v[0], v[1], v[2]);

function hacim(veri: ArrayBufferView, boy: readonly number[], bicim: typeof RGBAFormat | typeof RGFormat, tur: typeof ByteType | typeof HalfFloatType | typeof UnsignedByteType, tekrar = false): Data3DTexture {
  const t = new Data3DTexture(veri as never, boy[0], boy[1], boy[2]);
  t.format = bicim; t.type = tur; t.minFilter = t.magFilter = LinearFilter;
  t.wrapS = t.wrapT = tekrar ? RepeatWrapping : ClampToEdgeWrapping;
  t.wrapR = tekrar ? RepeatWrapping : ClampToEdgeWrapping;
  t.unpackAlignment = 1; t.colorSpace = NoColorSpace; t.needsUpdate = true;
  return t;
}

export async function sisKur(sahne: Sahne, hava: Hava, fener: any) {
  const DESEN = sahne.lamba.desen, STEAM = sahne.buhar;  // the headlight's pattern: shares of its brightest, and how wide and how high each is, per metre of way: the hot spot, its body, and what a dirty, wet glass throws about
  const goz = sahne.goz.KAM_kiyi_su!, kendi_ = sahne.goz.KAM_kiyi_saf!;  // the air with nobody in the beam but the dead; and his own outline
  const mavi_ = new DataTexture(new Uint8Array(await ikili(`${KOK}mavi.bin`)), 128, 128, RedFormat, UnsignedByteType);
  mavi_.minFilter = mavi_.magFilter = NearestFilter; mavi_.wrapS = mavi_.wrapT = RepeatWrapping; mavi_.unpackAlignment = 1; mavi_.colorSpace = NoColorSpace; mavi_.needsUpdate = true;
  const [w, g, h, p, ...m] = await Promise.all(['girdap.bin', 'gurultu.bin', 'hava.bin', 'pus.bin', 'gezen_egik.bin', 'gezen_kalkik.bin', goz.maske.egik![0]!.dosya, goz.maske.kalkik![0]!.dosya, kendi_.maske.egik![0]!.dosya].map((ad) => ikili(`${KOK}sis/${ad}`)));
  const n = hava.gurultu.n, [hx, hy, hz] = hava.hava.boy as [number, number, number];
  const gurultu = texture3D(hacim(new Uint8Array(g!), [n, n, n], RGBAFormat, UnsignedByteType, true));
  const kucuk = hava.girdap, girdap = texture3D(hacim(new Uint8Array(w!), [kucuk.n, kucuk.n, kucuk.n], RGBAFormat, UnsignedByteType, true));
  const esen = texture3D(hacim(new Int8Array(h!), [hx, hy, hz * hava.hava.kare], RGBAFormat, ByteType, true));
  const pus = texture3D(hacim(new Uint16Array(p!), sahne.pus.boy, RGFormat, HalfFloatType));
  const gezenler = [m[0]!, m[1]!].map((b) => hacim(new Uint16Array(b), sahne.gezen.boy, RGBAFormat, HalfFloatType));
  const gezen = texture3D(gezenler[0]!);
  // the sheets of mist that lie on the open lake, one over the other: how high each of them stands, and how dense it is (karsi.py)
  const ortu = (await json(`${KOK}karsi.json`)).sis as { en: number; boy: number; kose: [number, number]; adim: number; tepe: number[]; yogun: number[] };
  const ortuResim = new DataTexture(new Uint8Array(await ikili(`${KOK}gol_sisi.bin`)), ortu.en, ortu.boy, RGBAFormat, UnsignedByteType);
  ortuResim.minFilter = ortuResim.magFilter = LinearFilter; ortuResim.wrapS = ortuResim.wrapT = ClampToEdgeWrapping; ortuResim.colorSpace = NoColorSpace; ortuResim.needsUpdate = true;
  const ortuOku = texture(ortuResim);
  const ortuler = (q: any): any => {
    const T = ortuOku.sample(q.xy.sub(vec2(...ortu.kose)).div(ortu.adim).add(0.5).div(vec2(ortu.en, ortu.boy))).level(0).mul(vec4(...(ortu.tepe as [number, number, number, number]))).toVar();
    return dot(clamp(T.sub(q.z).div(T.mul(0.35).add(0.02)).add(0.5), 0, 1), vec4(...(ortu.yogun as [number, number, number, number]))).mul(select(q.y.lessThan(-13.2), float(1), float(0)));
  };
  const perde = (k: Maske, veri: ArrayBuffer): DataTexture => {
    const t = new DataTexture(new Uint8Array(veri), k.en, k.boy, RedFormat, UnsignedByteType);
    t.minFilter = LinearMipmapLinearFilter; t.magFilter = LinearFilter; t.generateMipmaps = true; t.unpackAlignment = 1; t.colorSpace = NoColorSpace; t.needsUpdate = true;
    return t;
  };
  const sira = goz.maske.egik![0]!, sirada = { egik: perde(sira, m[2]!), kalkik: perde(goz.maske.kalkik![0]!, m[3]!) }, siraOku = texture(sirada.egik), siraOlcu = uniform(new Vector3(sira.uzak, sira.genis, sira.yuksek));
  // his own shadow: the outline was taken where he stood 5.2 metres before the lamp; wherever he walks it is the same man, only nearer or farther
  const O = kendi_.maske.egik![0]!, oOku = texture(perde(O, m[4]!)), O_YER = new Vector3(kendi_.yer[0], kendi_.yer[1], kendi_.yer[2]), kendisi = uniform(new Vector3(0, 0, 0)), kendiVar = uniform(0);
  // the joints of his legs as he stands in that outline: metres from his eye, to his right and up; and where they are now: aside, up, how much larger than life
  const DURAN = [[[-0.125, -0.75], [-0.129, -1.18], [-0.114, -1.585], [-0.143, -1.68]], [[0.065, -0.75], [0.064, -1.18], [0.072, -1.585], [0.107, -1.68]]] as const, ORTA = -0.03;
  const bacaklar = DURAN.map((b) => b.map(([x, z]) => uniform(new Vector3(x, z, 1)))), belKayar = uniform(new Vector3(0, 1, 0)), elinde = uniform(1);  // belKayar: how far his hips are aside of his head, how much of his height is left when he squats, how far the lantern swings
  const adimlar = await json(`${KOK}sis/adim.json`) as { an: number; eklem: Record<string, [number, number, number][]> };

  const zaman = uniform(24), nefes = uniform(24), kare = uniform(0), duvar = uniform(goz.duvar), renkler = uniform(new Vector3(1, 1, 0));  // how bright the lamp's and the night's light are, for the eye
  const pay = [uniform(1), uniform(0)], yas = [uniform(0), uniform(0)], sicra = [uniform(0), uniform(0)], ikisi = uniform(1);
  const yer = uniform(uc(goz.yer)), sag = uniform(uc(goz.sag)), yukari = uniform(uc(goz.yukari)), arka = uniform(uc(goz.arka)), aci = uniform(new Vector3(goz.sensor / 2 / goz.mercek, 0.25, 0));

  const adim = (lo: number, hi: number, v: any) => { const t = clamp(v.sub(lo).div(hi - lo), 0, 1).toVar(); return t.mul(t).mul(float(3).sub(t.mul(2))); };

  // ---- the air carries the lumps: where was the air of this place a while ago?
  const eser = Fn(([q, t]: any) => {
    const at = t.div(hava.hava.her), i = floor(at), c = q.sub(uc(hava.hava.kose)).div(0.5);
    const z = clamp(c.z, 0.5, hz - 0.5), dilim = (k: any) => vec3(c.x.div(hx), c.y.div(hy), k.mod(hava.hava.kare).mul(hz).add(z).div(hz * hava.hava.kare));
    return mix(esen.sample(dilim(i)).level(0).xyz, esen.sample(dilim(i.add(1))).level(0).xyz, at.sub(i)).mul(hava.hava.hiz);
  });
  const tasinan = [0, 1].map(() => {
    const t = new Storage3DTexture(...OWN.n);
    t.format = RGBAFormat; t.type = HalfFloatType; t.minFilter = t.magFilter = LinearFilter; t.generateMipmaps = false;
    t.wrapS = t.wrapT = t.wrapR = ClampToEdgeWrapping;
    return t;
  });
  // the part of each grid that is looked at: from which place on, and how many places (x, y)
  const tasiPen = [uniform(0, 'uint'), uniform(OWN.n[0], 'uint'), uniform(0, 'uint'), uniform(OWN.n[1], 'uint')] as const;
  const tasi = tasinan.map((hedef, k) => Fn(() => {
    const a = tasiPen[1], b = tasiPen[3], i = instanceIndex.mod(a).add(tasiPen[0]), j = instanceIndex.div(a).mod(b).add(tasiPen[2]), l = instanceIndex.div(a.mul(b));
    const own = vec3(float(i), float(j), float(l)).add(0.5).mul(OWN.c).add(OWN.a).toVar();
    const q = own.toVar(), kez = max(1, ceil(yas[k]!.div(0.8))).toVar(), h_ = yas[k]!.div(kez).toVar();
    Loop({ start: int(0), end: int(10), type: 'int', condition: '<' }, ({ i: s }: any) => {
      If(float(s).lessThan(kez), () => {
        const t0 = zaman.sub(float(s).mul(h_)), v = eser(q, t0), orta = eser(q.sub(v.mul(h_).mul(0.5)), t0.sub(h_.mul(0.5)));
        q.subAssign(orta.mul(h_));
        q.z.assign(max(q.z, hava.hava.kose[2]!));
      });
    });
    textureStore(hedef, uvec3(i, j, l), vec4(q.sub(own).add(vec3(DRIFT).mul(yas[k]!)), 1)).toWriteOnly();
  })().compute(OWN.n[0] * OWN.n[1] * OWN.n[2]));
  const tasinanOku = tasinan.map((t) => texture3D(t));

  const topaklar = (q: any) => {
    const kendi = q.sub(OWN.a).div(vec3(OWN.n[0] * OWN.c, OWN.n[1] * OWN.c, OWN.n[2] * OWN.c));
    // where its air was, and there the whirls that are too small for the reckoned air
    const kaymis = tasinanOku.map((t, k) => {
      const at = q.add(t.sample(kendi).level(0).xyz).sub(vec3(DRIFT).mul(zaman)).toVar();
      return at.add(girdap.sample(at.add(sicra[k]!).div(kucuk.metre).add(0.5 / kucuk.n)).level(0).xyz.sub(0.5).mul(2 * kucuk.tepe)).toVar();
    });
    const oku = (metre: number, uzat: number, kay: number, at: any, sic: any) => gurultu.sample(at.mul(vec3(1, 1, uzat)).add(kay).add(sic).div(metre).add(0.5 / n)).level(0).sub(0.5).mul(2);
    const T = hava.gurultu.tepe;
    return {
      topak: () => kaymis.map((at, k) => oku(9, 1.9, 0, at, 0).x.mul(T[0]!).mul(pay[k]!).add(oku(9, 1.9, 0, at, sicra[k]!).y.mul(T[1]!).mul(pay[k]!.div(ikisi)))).reduce((a: any, b: any) => a.add(b)),
      yavas: () => kaymis.map((at, k) => oku(26, 1.5, 7.3, at, 0).w.mul(T[3]!).mul(pay[k]!)).reduce((a: any, b: any) => a.add(b)),
      tutam: () => kaymis.map((at, k) => oku(5, 0.7, 2.1, at, sicra[k]!).z.mul(T[2]!).mul(pay[k]!.div(ikisi))).reduce((a: any, b: any) => a.add(b)),
    };
  };

  // The lumps drift slowly and are soft: they are reckoned on a grid (nine centimetres aside, wider far off; ten high; along the lamp's way, where nobody sees them side by side, twenty-three),
  // some of its places anew for every picture, and looked up from there.
  const IZ = { n: [400, 128, 64] as const, a: 8, kez: KEZ }, genisi = Math.asinh(KUTU.b.x / IZ.a), izgara = new Storage3DTexture(...IZ.n), sirasi = uniform(0);
  izgara.format = RGBAFormat; izgara.type = HalfFloatType; izgara.minFilter = izgara.magFilter = LinearFilter; izgara.generateMipmaps = false; izgara.wrapS = izgara.wrapT = izgara.wrapR = ClampToEdgeWrapping;
  const izPen = [uniform(0, 'uint'), uniform(IZ.n[0] / IZ.kez, 'uint'), uniform(0, 'uint')] as const;
  const topakla = Fn(() => {
    const nx = izPen[1], i0 = instanceIndex.mod(nx).add(izPen[0]), l = instanceIndex.div(nx).mod(IZ.n[2]), j = instanceIndex.div(nx.mul(IZ.n[2])).add(izPen[2]);
    const i = i0.mul(IZ.kez).add(j.add(l.mul(2)).add(uint(sirasi)).mod(IZ.kez)), t = vec3(float(i), float(j), float(l)).add(0.5).div(vec3(...IZ.n)).toVar(), g = t.x.mul(2).sub(1).mul(genisi);
    const q = vec3(exp(g).sub(exp(g.negate())).mul(IZ.a / 2), t.y.mul(KUTU.b.y - KUTU.a.y).add(KUTU.a.y), t.z.mul(t.z.mul(0.4).add(0.6)).mul(KUTU.b.z - KUTU.a.z).add(KUTU.a.z)).toVar(), out = vec3(0).toVar();
    // before the wall there is only the lake's steam, low and between the banks; behind it no steam
    If(q.y.lessThan(-1).and(abs(q.x).lessThan(12.9)).and(q.z.lessThan(3.3)), () => { out.z.assign(topaklar(q).tutam()); });
    If(q.y.greaterThanEqual(-1).and(q.z.sub(max(q.y, 0).mul(sahne.sis.slope)).lessThan(5.8)), () => {
      const b = topaklar(q);
      out.xy.assign(vec2(b.topak(), b.yavas()));
      If(q.y.lessThan(1.1).and(q.z.lessThan(3.3)), () => { out.z.assign(b.tutam()); });
    });
    textureStore(izgara, uvec3(i, j, l), vec4(out, 1)).toWriteOnly();
  })().compute(IZ.n[0] * IZ.n[1] * IZ.n[2] / IZ.kez);
  const izOku = texture3D(izgara);
  const topagi = (q: any): any => {
    const x = q.x.div(IZ.a), z = clamp(q.z.sub(KUTU.a.z).div(KUTU.b.z - KUTU.a.z), 0, 1);
    return izOku.sample(vec3(log(x.add(sqrt(x.mul(x).add(1)))).div(2 * genisi).add(0.5), q.y.sub(KUTU.a.y).div(KUTU.b.y - KUTU.a.y), sqrt(z.mul(1.6).add(0.36)).sub(0.6).div(0.8))).level(0).xyz;
  };
  /** The finest of the lumps, too small for the grid: carried by the same air, from one of its two ages at a time, each as often as it counts. */
  const tuy = (q: any, sec: any): any => {
    const kendi = q.sub(OWN.a).div(vec3(OWN.n[0] * OWN.c, OWN.n[1] * OWN.c, OWN.n[2] * OWN.c)), at = q.sub(vec3(DRIFT).mul(zaman)).toVar();
    If(sec.lessThan(pay[0]!), () => { at.addAssign(tasinanOku[0]!.sample(kendi).level(0).xyz); at.addAssign(sicra[0]!); }).Else(() => { at.addAssign(tasinanOku[1]!.sample(kendi).level(0).xyz); at.addAssign(sicra[1]!); });
    return gurultu.sample(at.mul(vec3(1, 1, 1.4)).div(2.1)).level(0).z.sub(0.5).mul(2 * hava.gurultu.tepe[2]!);
  };
  const buharda = uniform(sayi('buhar', 1));  // how much of the lake's steam still stands
  /** How thick the fog is there, per metre; sec: a number that wanders from picture to picture; uzak: how far off the eye is. */
  const kalinligi = (ince: boolean): any => Fn(([q, sec, uzak]: any) => {
    const f = sahne.sis, t = topagi(q).toVar(), topak = t.x, yavas = t.y;
    const ust = q.z.sub(max(q.y, 0).mul(f.slope)).toVar();
    const tepe = float(1).sub(adim(0.6, 4.6, ust.add(yavas.mul(1.1))));
    const yatar = adim(4, 6, q.y.add(yavas.mul(0.5))).toVar();
    const perde_ = min(exp(clamp(q.y.add(yavas.mul(0.3)).sub(f.first).div(f.grows), -20, 8)).mul(f.near), f.most).mul(duvar).mul(tepe).mul(tepe)
      .mul(yatar.add(float(1).sub(yatar).mul(adim(f.hem[0]!, f.hem[1]!, ust.add(topak.mul(0.05))))));
    const surunen = yatar.mul(0.9).mul(float(1).sub(adim(0.02, 0.5, ust)));
    const out = perde_.add(surunen).mul(exp(topak.mul(select(topak.lessThan(0), float(LUMPS * INCELIR), float(LUMPS))).sub(LUMPS * LUMPS * 0.40))).mul(adim(-0.12, -0.02, ust)).toVar();
    const w = q.sub(vec3(...(sahne.lamba.yer as [number, number, number]))).toVar(), dingin = exp(dot(w, w).div(-(LAMBADA ** 2))).mul(0.88).toVar();
    If(q.y.lessThan(0.9), () => {
      const kiyi = float(1).sub(adim(BUHAR_BITER[0], BUHAR_BITER[1], q.y)).mul(adim(-12, -11, q.y)).mul(float(1).sub(adim(10, 12.8, abs(q.x))));
      out.addAssign(kiyi.mul(STEAM[0]).mul(buharda).mul(exp(max(q.z, 0).negate().div(STEAM[1]).add(t.z.mul(STEAM[2]).sub(STEAM[2] ** 2 / 2).mul(float(1).sub(dingin))))).mul(float(1).sub(adim(2.2, 3.2, q.z))).mul(adim(-0.02, 0.04, q.z)));
    });
    // the finest wisps only where there is enough of the fog to see them in: in the wall, and in the steam before the lamp
    const perdede = q.y.greaterThan(-0.5);
    if (ince) If(uzak.lessThan(26).and(out.greaterThan(select(perdede, float(0.03), float(0.004)))).and(perdede.or(abs(q.x.sub(sahne.lamba.yer[0]!)).lessThan(1.2))), () => {
      out.mulAssign(exp(tuy(q, sec).mul(select(perdede, float(TUY * LUMPS), float(TUY * STEAM[2] * 1.5))).mul(float(1).sub(dingin.mul(0.45))).mul(clamp(float(26).sub(uzak).div(8), 0, 1))));
    });
    return out;
  });
  const kalinlik = kalinligi(true), kaba = kalinligi(false);  // kaba: without the finest wisps, which want three more pictures

  // ---- the steam before the stone mouth: the house is warm, so it draws the night in through its lowest opening (blender/kaba/bugu.py). A table tells where the air of a place was
  // so many seconds ago and how much steam it has gathered on the way. `agizda`: whether he is near enough to see any of it
  const AG = await json(`${KOK}sis/agiz_yol.json`) as { kose: number[]; hucre: number[]; boy: number[]; an: number; adim: number; donus: number; kutu: [number, number][]; yer: number[]; yogun: number; incelir: number; engebe: number; topak: number; kurur: [number, number] };
  const agizYol = texture3D(hacim(new Uint16Array(await ikili(`${KOK}sis/agiz_yol.bin`)), [AG.boy[0]!, AG.boy[1]!, AG.boy[2]! * AG.an], RGBAFormat, HalfFloatType)), agizda = uniform(0), AGIZDA = new Vector3(AG.yer[3], AG.yer[7], AG.yer[11]);
  const agizAn = [0, 1].map(() => uniform(new Vector3())), agizKay = [uniform(0), uniform(0)];  // of each of the two ways: which block of the table, how much of it counts, how old it is; and where its lumps begin
  const agzaYon = (r: any): any => vec3(dot(r, vec3(AG.yer[0]!, AG.yer[4]!, AG.yer[8]!)), dot(r, vec3(AG.yer[1]!, AG.yer[5]!, AG.yer[9]!)), dot(r, vec3(AG.yer[2]!, AG.yer[6]!, AG.yer[10]!)));
  const buhar = Fn(([m, q]: any) => {
    const c = m.sub(uc(AG.kose)).div(uc(AG.hucre)).toVar(), nz = AG.boy[2]!, z = clamp(c.z, 0.5, nz - 0.5), yuksek = float(0).toVar(), topak = float(0).toVar(), toplanan = float(0).toVar();
    const oku = (k: any): any => agizYol.sample(vec3(c.x.div(AG.boy[0]!), c.y.div(AG.boy[1]!), k.mul(nz).add(z).div(nz * AG.an))).level(0);
    for (const [k, an] of agizAn.entries()) {
      const i = floor(an.x), d = mix(oku(i), oku(i.add(1)), an.x.sub(i)).toVar(), p = m.add(d.xyz).toVar();
      yuksek.addAssign(an.y.mul(max(p.z, 0))); toplanan.assign(d.w);
      p.addAssign(girdap.sample(p.div(kucuk.metre).add(0.17 * k + 0.5 / kucuk.n)).level(0).xyz.sub(0.5).mul(2 * kucuk.tepe).mul(an.z.mul(0.05).add(0.35)));
      topak.addAssign(dot(gurultu.sample(p.mul(vec3(1, 1, 1.6)).add(agizKay[k]!).div(AG.topak)).level(0).xy.sub(0.5).mul(2), vec2(hava.gurultu.tepe[0]!, hava.gurultu.tepe[1]!)).mul(an.y));
    }
    const l = q.sub(fener.yer), isinan = select(fener.guc.greaterThan(0), adim(AG.kurur[0], AG.kurur[1], length(vec3(l.xy, l.z.mul(select(l.z.greaterThan(0), 0.5, 1))))), float(1));  // its heat goes up
    const [[x0, x1], [y0, y1], [, z1]] = AG.kutu as [[number, number], [number, number], [number, number]];
    const uclar = adim(x0, x0 + 0.6, m.x).mul(adim(x1, x1 - 0.6, m.x)).mul(adim(y0, y0 + 0.4, m.y)).mul(adim(y1, y1 - 0.4, m.y)).mul(adim(z1, z1 - 0.2, m.z));
    return exp(yuksek.div(-AG.incelir).add(clamp(topak.div(length(vec2(agizAn[0]!.y, agizAn[1]!.y))), -3, 2).mul(AG.engebe)).sub(AG.engebe ** 2 / 2)).mul(AG.yogun * AGIZ_PAYI).mul(toplanan).mul(isinan).mul(uclar);
  });

  /** The wall and the mist that lies behind it, without their lumps: by this the steps of a look are chosen. Chosen by what the looks themselves find they would follow
   *  their noise and gather at two or three places: a shadow then stands in the fog twice. */
  const duz = (q: any): any => {
    const f = sahne.sis, ust = q.z.sub(max(q.y, 0).mul(f.slope)).toVar(), tepe = float(1).sub(adim(0.6, 4.6, ust)).toVar(), yatar = adim(4, 6, q.y).toVar();
    return min(exp(clamp(q.y.sub(f.first).div(f.grows), -20, 8)).mul(f.near), f.most).mul(duvar).mul(tepe).mul(tepe).mul(yatar.add(float(1).sub(yatar).mul(adim(f.hem[0]!, f.hem[1]!, ust))))
      .add(yatar.mul(0.9).mul(float(1).sub(adim(0.02, 0.5, ust)))).mul(adim(-0.12, -0.02, ust));
  };

  /** Whether the wall of fog lies so thick between his eye and a place behind it that nothing of the place comes through: by its shape without the lumps, and with plenty to spare. */
  const gizli = (p: any, goz_: any): any => {
    const f = sahne.sis, d = p.sub(goz_).toVar(), dy = max(d.y, 1e-3).toVar(), kat = float(0).toVar();
    for (const y of [1.8, 2.6, 3.4, 4.2]) {
      const z = goz_.z.add(d.z.div(dy).mul(float(y).sub(goz_.y))), ust = abs(z).sub(y * f.slope).toVar(), tepe = float(1).sub(adim(0.6, 4.6, ust.add(0.35))).toVar();
      kat.addAssign(tepe.mul(tepe).mul(adim(f.hem[0]!, f.hem[1]!, ust)));
    }
    return p.y.greaterThan(4.6).and(goz_.y.lessThan(1.4)).and(kat.mul(0.8 * f.most).mul(length(d).div(dy)).mul(duvar).greaterThan(9));
  };

  /** How much fog of the wall, without its lumps, lies on the straight way from one place to another: thicker than 7 and nothing comes through. */
  const arada = (a: Vector3, bx: number, by: number, bz: number): number => {
    const f = sahne.sis, D = duvar.value as number, ad = (lo: number, hi: number, v: number): number => { const t = Math.min(Math.max((v - lo) / (hi - lo), 0), 1); return t * t * (3 - 2 * t); };
    if (D < 0.02 || Math.max(a.y, by) < 1) return 0;
    const boy = Math.hypot(bx - a.x, by - a.y, bz - a.z), dy = by - a.y, s0 = a.y < 1 ? (1 - a.y) / dy : 0, s1 = by < 1 ? (1 - a.y) / dy : 1, n = 10;
    let out = 0;
    for (let i = 0; i < n; i++) {
      const s = s0 + (s1 - s0) * (i + 0.5) / n, y = a.y + dy * s, ust = Math.abs(a.z + (bz - a.z) * s) - Math.max(y, 0) * f.slope, tepe = 1 - ad(0.6, 4.6, ust), yatar = ad(4, 6, y);
      out += Math.min(Math.exp(Math.min(Math.max((y - f.first) / f.grows, -20), 8)) * f.near, f.most) * tepe * tepe * (yatar + (1 - yatar) * ad(f.hem[0]!, f.hem[1]!, ust));
    }
    return out * D * boy * (s1 - s0) / n;
  };

  const lamba = uc(sahne.lamba.yer), yon = uc(sahne.lamba.yon).normalize(), yan = new Vector3().crossVectors(yon, new Vector3(0, 0, 1)).normalize(), dik = new Vector3().crossVectors(yan, yon);
  // ---- the lumps stand in each other's light: how much fog the lamp's light has gone through on its way, along every one of its rays, a third of the rays anew for every picture.
  // Aside and up the grid lies by the angle (finer in the middle), along the way by metres, finest where the wall begins
  const HUZ = { n: [240, 96, 44] as const, orta: 0.35, genis: 1.0, alt: -0.10, ust: 0.42, on: 1.9, ince: 0.6, y0: -10.2, y1: 5.2, kez: 3 } as const, huzX = Math.asinh(HUZ.genis / HUZ.orta), huz0 = Math.asinh((HUZ.y0 - HUZ.on) / HUZ.ince), huz1 = Math.asinh((HUZ.y1 - HUZ.on) / HUZ.ince);
  const huz = new Storage3DTexture(...HUZ.n), huzSira = uniform(0);
  huz.format = RGBAFormat; huz.type = HalfFloatType; huz.minFilter = huz.magFilter = LinearFilter; huz.generateMipmaps = false; huz.wrapS = huz.wrapT = huz.wrapR = ClampToEdgeWrapping;
  /** Both ages of the finest wisps at once, each as often as it counts. */
  const tuyler = (q: any): any => {
    const kendi = q.sub(OWN.a).div(vec3(OWN.n[0] * OWN.c, OWN.n[1] * OWN.c, OWN.n[2] * OWN.c)), at = q.sub(vec3(DRIFT).mul(zaman)).toVar();
    return tasinanOku.map((t, k) => gurultu.sample(at.add(t.sample(kendi).level(0).xyz).add(sicra[k]!).mul(vec3(1, 1, 1.4)).div(2.1)).level(0).z.sub(0.5).mul(pay[k]!.div(ikisi))).reduce((a: any, b: any) => a.add(b)).mul(2 * hava.gurultu.tepe[2]!);
  };
  const isinla = Fn(() => {
    const nx = HUZ.n[0] / HUZ.kez, i0 = instanceIndex.mod(nx), j = instanceIndex.div(nx), i = i0.mul(HUZ.kez).add(j.add(uint(huzSira)).mod(HUZ.kez)), sinh = (x: any): any => exp(x).sub(exp(x.negate())).mul(0.5);
    const X = sinh(float(i).add(0.5).div(HUZ.n[0]).mul(2).sub(1).mul(huzX)).mul(HUZ.orta).toVar(), Z = mix(HUZ.alt, HUZ.ust, float(j).add(0.5).div(HUZ.n[1])).toVar(), boy = sqrt(X.mul(X).add(Z.mul(Z)).add(1)).toVar();
    const once = float(HUZ.y0).toVar(), eski = float(0).toVar(), top = float(0).toVar();
    Loop({ start: int(0), end: int(HUZ.n[2]), type: 'int', condition: '<' }, ({ i: k }: any) => {
      const y = sinh(mix(huz0, huz1, float(k).add(0.5).div(HUZ.n[2]))).mul(HUZ.ince).add(HUZ.on).toVar(), ry = y.sub(lamba.y).toVar(), q = vec3(X.mul(ry), ry, Z.mul(ry)).add(vec3(lamba)).toVar();
      const bu = kaba(q, float(0.5), float(100)).toVar();
      If(bu.greaterThan(0.004), () => { bu.mulAssign(exp(tuyler(q).mul(select(y.greaterThan(-0.5), float(TUY * LUMPS), float(TUY * STEAM[2]))))); });
      top.addAssign(bu.add(eski).mul(0.5).mul(y.sub(once)).mul(boy));
      textureStore(huz, uvec3(i, j, uint(k)), vec4(top.add(ry.mul(boy).mul(0.006)), bu, 0, 1)).toWriteOnly();
      once.assign(y); eski.assign(bu);
    });
  })().compute(HUZ.n[0] / HUZ.kez * HUZ.n[1]);
  const huzOku = texture3D(huz);
  /** How much fog lies between the lamp and a place, r being the way there from the lamp; yok: what is taken where the grid does not reach. */
  const gecilen = (r: any, yok: any): any => {
    const ters = (x: any): any => log(x.add(sqrt(x.mul(x).add(1)))), ry = max(r.y, 0.05).toVar();
    const u = ters(r.x.div(ry).div(HUZ.orta)).div(2 * huzX).add(0.5).toVar(), v = r.z.div(ry).sub(HUZ.alt).div(HUZ.ust - HUZ.alt).toVar(), w = ters(r.y.add(lamba.y - HUZ.on).div(HUZ.ince)).sub(huz0).div(huz1 - huz0).toVar();
    const ic = clamp(min(min(u, float(1).sub(u)).mul(24), min(v, float(1).sub(v)).mul(24)), 0, 1).mul(select(r.y.greaterThan(0.3), float(1), float(0)));
    return mix(yok, huzOku.sample(vec3(u, v, w)).level(0).x, ic);
  };
  /** Light as broad as the glass and evenly bright, every point of which spreads over a bell curve `yayil` wide: how strong it is `yanda` from the middle, all of it together 1.
   *  The error function by Polya's formula, good to half a hundredth. */
  const duzgun = (yanda: any, yayil: any): any => {
    const g = max(yayil, 0.004).mul(Math.SQRT2).toVar(), uc_ = (x: any): any => sign(x).mul(sqrt(float(1).sub(exp(x.mul(x).mul(-4 / Math.PI)))));
    return uc_(yanda.add(CAM).div(g)).sub(uc_(yanda.sub(CAM).div(g))).div(4 * CAM);
  };
  /** The headlight as its reflector sends it, by the square of the distance. */
  const huzmesi = (siste: boolean): any => Fn(([lambadan]: any) => {
    const r = lambadan.add(vec3(yon).mul(0.07)).toVar();  // the glass lies behind the place the lamp is reckoned from: the beam begins at it
    const uzak2 = dot(r, r).add(1e-6).toVar(), ileri = dot(r, vec3(yon)).toVar(), a = dot(r, vec3(yan)).toVar(), u = dot(r, vec3(dik)).toVar();
    const disi = max(sqrt(a.mul(a).add(u.mul(u))).sub(CAM), 0).toVar(), kenar = adim(sahne.lamba.koni, 1, ileri.div(sqrt(ileri.mul(ileri).add(disi.mul(disi)).add(1e-6)))), one2 = max(ileri, 0).mul(max(ileri, 0)).toVar();
    // on its way through the steam the light is thrown a little aside again and again: so much broader per metre of way
    const yayi = siste ? clamp(ileri, 0, 4.5).mul(YAYAR).mul(float(1).sub(adim(6, 9.5, ileri))).toVar() : null, eni = (k: number): any => yayi ? sqrt(yayi.mul(yayi).add(k * k)) : float(k);
    const parlak = float(0).toVar();
    If(ileri.lessThan(1.6), () => {  // farther off one cannot tell it from a bell curve as wide
      for (const [pay_, genis, yuksek] of DESEN) parlak.addAssign(duzgun(a, max(ileri, 0).mul(eni(genis))).mul(duzgun(u, max(ileri, 0).mul(eni(yuksek)))).mul(2 * Math.PI * genis * yuksek * pay_));
    }).Else(() => {
      for (const [pay_, genis, yuksek] of DESEN) {
        const en2 = one2.mul(eni(genis).pow(2)).add(MIRROR ** 2).toVar(), boy2 = one2.mul(eni(yuksek).pow(2)).add(MIRROR ** 2).toVar();
        parlak.addAssign(float(genis * yuksek * pay_).div(sqrt(en2.mul(boy2))).mul(exp(a.mul(a).div(en2).add(u.mul(u).div(boy2)).mul(-0.5))));
      }
    });
    return parlak.mul(one2.add(0.01)).div(uzak2.add(0.01)).add(float(0.012).div(max(uzak2, 4 * MIRROR ** 2))).mul(kenar);
  });
  const huzme = huzmesi(false), huzmeSiste = huzmesi(true);
  /** What the drops send to the eye of a light that goes the way `gider`, next to drops that send as much to every side. */
  const damla = Fn(([gider, bakan]: any) => {
    const g_ = 0.556, a = 22, c = clamp(dot(normalize(gider), normalize(bakan)), -1, 1).toVar();
    const govde = float(0.482 * (1 - g_ * g_)).div(pow(float(1 + g_ * g_).sub(c.mul(2 * g_)), 1.5)).mul(c.mul(c).mul(a).add(1)).div(1 + a * (1 + 2 * g_ * g_) / 3);
    const geri = acos(clamp(c.negate(), -1, 1)).div(RING);
    return govde.add(exp(geri.mul(geri).negate()).mul(4 * Math.PI / 18 - 0.16)).div(1 - ONWARD);
  });
  const LEVEL = 1.5, BUTUN = sayi('butunce', 0.85), DUVARDA_Y = 1.7;  // how far the shadows are held together along one look, and where in the wall they are read
  /** The share of the lamp that gets past everybody who stands before the place. */
  const gecenYer = Fn(([r, bir]: any) => {
    const out = float(1).toVar(), pay_ = mix(r.xz.div(max(r.y, 0.05)), bir.xy, bir.z).toVar();
    const perdeyle = (oku: any, uv_: any, uzak: any) => {
      const arkada = clamp(r.y.sub(uzak).add(0.1).div(0.22), 0, 1).toVar(), icinde = uv_.x.greaterThan(0).and(uv_.x.lessThan(1)).and(uv_.y.greaterThan(0)).and(uv_.y.lessThan(1));
      out.mulAssign(float(1).sub(arkada.mul(arkada).mul(float(3).sub(arkada.mul(2))).mul(float(1).sub(select(icinde, oku.sample(uv_).level(LEVEL).r, float(1))))));
    };
    If(r.y.greaterThan(siraOlcu.x.sub(0.1)), () => {
      // they breathe: from the feet up each leans a little, never two at the same time
      const ayak = max(pay_.y.mul(siraOlcu.x).add(lamba.z), 0).div(1.6), yana = pay_.x.mul(siraOlcu.x);
      const salin = sin(nefes.mul(0.95).add(yana.mul(2.1))).add(sin(nefes.mul(0.41).add(yana.mul(1.3))).mul(0.8)).mul(ayak.mul(ayak)).mul(0.011).div(siraOlcu.x);
      perdeyle(siraOku, vec2(pay_.x.add(salin), pay_.y).add(siraOlcu.yz).div(siraOlcu.yz.mul(2)).toVar(), siraOlcu.x);
    });
    If(kendiVar.greaterThan(0.5), () => {
      const D = kendisi.y.sub(lamba.y), one = O.uzak, at = pay_.mul(D).sub(vec2(kendisi.x.sub(lamba.x), kendisi.z.sub(lamba.z)));  // metres from his eye, where the light passes him
      // behind him the edge of his shadow is as soft as the mirror's bright heart seems from there, laid into the plane where he stands
      const seviye = log2(max(r.y.sub(D), 0).div(max(r.y, 0.1)).mul(GOBEK / (O.genis * 2 * O.uzak / O.en)).add(2.2)).toVar();
      const resimde = (q: any): any => oOku.sample(q.add(vec2(O_YER.x - lamba.x, O_YER.z - lamba.z)).div(one).add(vec2(O.genis, O.yuksek)).div(vec2(O.genis * 2, O.yuksek * 2))).level(seviye.sub(clamp(q.x.negate().sub(0.45).div(0.03), 0, 1).mul(FENERI))).r;  // his fist and the lantern, small as they are, keep a sharper edge
      const arkada = clamp(r.y.sub(D.sub(0.15)).add(0.1).div(0.22), 0, 1).toVar(), q = at.toVar(), acik = float(1).toVar();  // from his very eyes on
      If(arkada.greaterThan(0).and(q.x.greaterThan(-0.80)).and(q.x.lessThan(0.45)).and(q.y.lessThan(0.25)), () => {
        If(q.y.greaterThan(belKayar.y.mul(-0.93)), () => {  // head, body and arms: over his swaying hips; the lantern swings from his fist
          const z = q.y.div(belKayar.y).toVar(), fener_ = clamp(q.x.negate().sub(0.455).div(0.015), 0, 1).mul(clamp(z.add(0.385).div(-0.03), 0, 1));
          const oteki = elinde.lessThan(0.5).and(q.x.lessThan(-0.05)).and(z.lessThan(-0.20)), x_ = select(oteki, q.x.negate(), q.x.add(fener_.mul(belKayar.z).mul(z.add(0.33)))).toVar();
          acik.assign(resimde(vec2(x_.sub(belKayar.x.mul(clamp(z.div(-0.75), 0, 1))), z)));
        });
        If(q.y.lessThan(belKayar.y.mul(-0.74)), () => {
          for (const [i, b] of bacaklar.entries()) {
            const u1 = q.y.greaterThan(b[1]!.y), u2 = q.y.greaterThan(b[2]!.y), D_ = DURAN[i]!.map(([x, z]) => vec2(x, z)), sec = (v: any[]): any => select(u1, v[0], select(u2, v[1], v[2]));
            const ust = sec(b).toVar(), alt = sec(b.slice(1)).toVar(), t = q.y.sub(ust.y).div(alt.y.sub(ust.y)).toVar(), c = mix(ust, alt, t).toVar(), d = mix(sec(D_), sec(D_.slice(1)), t).toVar(), x = d.x.add(q.x.sub(c.x).div(c.z)).toVar();
            If(i ? x.greaterThan(ORTA) : x.lessThan(ORTA), () => { acik.assign(min(acik, resimde(vec2(x, d.y)))); });
          }
        });
        acik.assign(mix(acik, 1, max(adim(0.34, 0.45, q.x), adim(-0.72, -0.80, q.x))));
      });
      out.mulAssign(float(1).sub(arkada.mul(arkada).mul(float(3).sub(arkada.mul(2))).mul(float(1).sub(acik))));
    });
    return out;
  });
  /** bir: the direction from the lamp (x and z for one metre ahead) in which everybody's outline is read, and how much it counts. */
  const gecen = (r: any, bir: any = vec3(0)): any => gecenYer(r, bir);
  /** Where a look from o along d meets the wall, as seen from the lamp; from close before the wall, or along it, this counts no more. */
  const duvardaki = (o: any, d: any): any => {
    const t = float(DUVARDA_Y).sub(o.y).div(max(d.y, 1e-3)).toVar(), r0 = o.add(d.mul(t)).sub(vec3(lamba)).toVar();
    return vec3(r0.xz.div(max(r0.y, 0.05)), float(BUTUN).mul(adim(1.2, 2.6, float(DUVARDA_Y).sub(o.y))).mul(adim(0.12, 0.35, d.y)));
  };
  /** The light that wanders in the fog comes from the lit fog round about: in the middle of his broad shadow a good part of it is missing. The grid knows only the dead's shadows,
   *  so his is taken from his outline, as soft as such light spreads in the wall (a third of a metre). */
  const YAYILIR = 0.33, EKSIK = 0.70, GEZER = 0.70; let kendisiz = sordu('kendisiz');
  const golgede = (r: any, bir: any = vec3(0)): any => {
    const D = kendisi.y.sub(lamba.y), at = mix(r.xz.div(max(r.y, 0.05)), bir.xy, bir.z).mul(D).sub(vec2(kendisi.x.sub(lamba.x), kendisi.z.sub(lamba.z)));
    const uv_ = at.add(vec2(O_YER.x - lamba.x, O_YER.z - lamba.z)).div(O.uzak).add(vec2(O.genis, O.yuksek)).div(vec2(O.genis * 2, O.yuksek * 2)), seviye = log2(float(YAYILIR * O.en / (O.genis * 2)).div(max(r.y, 1)).mul(D.div(O.uzak)).add(1));
    return float(1).sub(float(1).sub(oOku.sample(uv_).level(seviye).r).mul(EKSIK).mul(clamp(r.y.sub(D).div(1.5), 0, 1)).mul(kendiVar));
  };
  const kutu = (z: Izgara, q: any) => q.sub(uc(z.kose)).div(vec3(z.boy[0]! * z.hucre[0]!, z.boy[1]! * z.hucre[1]!, z.boy[2]! * z.hucre[2]!));

  const gezenOku = (q: any): any => gezen.sample(kutu(sahne.gezen, q)).level(0);
  /** Where one looks through a point of the picture; genis: how much wider than the picture the view is taken. */
  const bakis = (genis = 1, u: any = screenUV): any => {
    const x = u.x.mul(2).sub(1).mul(aci.x).mul(genis), y = float(1).sub(u.y.mul(2)).mul(aci.y).mul(genis);
    return normalize(sag.mul(x).add(yukari.mul(y)).sub(arka));
  };
  /** And back: at which point of the picture one sees what lies that way. */
  const nerede = (d: any, genis = 1): any => {
    const z = max(dot(d, arka).negate(), 1e-3), x = dot(d, sag).div(z).div(aci.x).div(genis), y = dot(d, yukari).div(z).div(aci.y).div(genis);
    return vec2(x.mul(0.5).add(0.5), float(0.5).sub(y.mul(0.5)));
  };
  const kat = (hepsi: any, dt: any, kalan: any): any => select(hepsi.greaterThan(1e-5), float(1).sub(kalan).div(max(hepsi, 1e-5)), dt);
  /** Red: what the lamp's light in the fog sends to the eye; green: the night's; blue: from how far on the average it comes, as a power of two; alpha: how much of
   *  what is behind comes through. sakin: without the grain that wanders from picture to picture. Into `ikinci` goes what the lantern's light in the fog sends to the eye. */
  const yuru = (isin: () => { koken: any; yon: any; son: any; at?: any }, { sakin = false, ikinci = undefined as any } = {}) => Fn(() => {
    const fenerden = float(0).toVar();
    const { koken, yon: d_, son: son_, at = floor(screenCoordinate.xy) } = isin(), o = koken.toVar(), d = normalize(d_.add(vec3(1e-5, 1e-5, 1e-5))).toVar(), son = son_.toVar(), T = float(1).toVar(), far = float(0).toVar(), gece = float(0).toVar(), nereden = vec2(0, 1e-9).toVar();
    // blue noise that goes on by the golden ratio: neighbours in the picture and in time look at different places, and what is left of it the eye does not see
    const titre = sakin ? float(0.5) : fract(texture(mavi_, at.add(0.5).div(128)).level(0).r.add(kare.mul(0.6180339887))).toVar();
    const oran = sakin ? float(1) : mix(0.65, 1.35, fract(texture(mavi_, at.add(vec2(37.5, 71.5)).div(128)).level(0).r.add(kare.mul(0.7548776662)))).toVar();
    const ay = vec3(uc(sahne.ay).normalize().negate()), bak = d.negate().toVar();
    const x0 = vec3(KUTU.a).sub(o).div(d), x1 = vec3(KUTU.b).sub(o).div(d), az = min(x0, x1).toVar(), cok = max(x0, x1).toVar();
    const gir = max(max(az.x, az.y), max(az.z, 0)).toVar(), cik = min(min(cok.x, cok.y), min(cok.z, son)).toVar();
    // the haze ends where it was reckoned to end
    const P = sahne.pus, u0 = uc(P.kose), p0 = vec3(u0).sub(o).div(d), p1 = vec3(uc(P.boy.map((n, i) => P.kose[i]! + n * P.hucre[i]!) as [number, number, number])).sub(o).div(d), pusta = min(min(max(p0.x, p1.x), max(p0.y, p1.y)), max(p0.z, p1.z)).toVar();
    /** The haze of the wood on a piece of the way: it is so even that few looks do. */
    const pusla = (t0: any, t1: any, kez: number, golde = false) => {
      const boy = max(t1.sub(t0), 0).toVar();
      If(boy.greaterThan(0.01), () => {
        Loop({ start: int(0), end: int(kez), type: 'int', condition: '<' }, ({ i }: any) => {
          const a = float(i).div(kez), b = float(i).add(1).div(kez), ta = t0.add(boy.mul(a.mul(a))), dt = boy.mul(b.mul(b).sub(a.mul(a))).toVar();
          const tq = ta.add(dt.mul(titre)).toVar(), q = o.add(d.mul(tq)).toVar(), ince = pus.sample(kutu(sahne.pus, q)).level(0).xy.toVar();
          if (golde) {  // the sheets of mist over the lake, up to the trees of the far bank: the sky lights them from above, and the moon where the trees of this bank do not stand before it
            ince.mulAssign(select(tq.lessThan(pusta), float(1), float(0)));
            const y = ortuler(q).toVar();
            ince.addAssign(vec2(y, y.mul(0.48).mul(float(0.145).add(clamp(q.y.add(13).div(-21), 0, 1).mul(0.6).add(0.4).mul(0.119)))));
          }
          const kalan = exp(ince.r.mul(dt).negate()).toVar(), w = T.mul(kat(ince.r, dt, kalan)).toVar();
          gece.addAssign(ince.g.mul(w));
          T.mulAssign(kalan);
        });
      });
    };
    pusla(float(0), min(min(gir, son), pusta), 4);
    const bir = duvardaki(o, d).toVar();
    If(cik.greaterThan(gir), () => {
      const t = gir.toVar(), k = float(0.004).toVar(), buyur = max(max(d.y, 0).div(sahne.sis.grows), max(abs(d.z).div(0.3), 0.5)).toVar();
      // and the lantern: over each piece of the way the square of its distance is summed up exactly, by the angle under which it sees the piece
      const fk = fener.yer.sub(o).toVar(), fy = dot(fk, d).toVar(), fa = sqrt(max(dot(fk, fk).sub(fy.mul(fy)), 1e-4)).toVar();
      const agizGir = float(1e9).toVar(), agizCik = float(-1).toVar(), agizO = agzaYon(o.sub(vec3(AGIZDA))).toVar(), agizD = agzaYon(d).toVar();  // the piece of the way that lies in the steam before the mouth
      If(agizda.greaterThan(0.5), () => {
        const a = vec3(...(AG.kutu.map((v) => v[0]) as [number, number, number])).sub(agizO).div(agizD), b = vec3(...(AG.kutu.map((v) => v[1]) as [number, number, number])).sub(agizO).div(agizD), e = min(a, b).toVar(), c = max(a, b).toVar();
        const g0 = max(max(e.x, e.y), max(e.z, 0)).toVar(), g1 = min(min(c.x, c.y), min(c.z, cik)).toVar();
        If(g1.greaterThan(g0), () => { agizGir.assign(g0); agizCik.assign(g1); });
      });
      const enYakin = dot(vec3(lamba).sub(o), d).toVar(), aciklik = max(length(o.add(d.mul(enYakin)).sub(vec3(lamba))), 0.02).toVar();  // where the way passes the lamp, and how close
      // the headlight's beam is narrow near its lamp: where the way goes across it the looks lie close enough not to miss it
      const huzGir = float(1e9).toVar(), huzCik = float(-1).toVar();
      { const w0 = o.sub(vec3(lamba)).add(vec3(yon).mul(0.31)).toVar(), wa = dot(w0, vec3(yon)).toVar(), da = dot(d, vec3(yon)).toVar(), c2 = 1 / (1 + 0.55 ** 2), A = da.mul(da).sub(c2).toVar(), B = da.mul(wa).sub(dot(d, w0).mul(c2)).toVar(), C = wa.mul(wa).sub(dot(w0, w0).mul(c2)), D = B.mul(B).sub(A.mul(C)).toVar();
        If(A.lessThan(-0.02).and(D.greaterThan(0)), () => {
          const kok_ = sqrt(D), t0 = B.add(kok_).div(A.negate()), t1_ = B.sub(kok_).div(A.negate()), a_ = min(t0, t1_).toVar(), b_ = max(t0, t1_).toVar();
          If(wa.add(da.mul(a_.add(b_).mul(0.5))).greaterThan(0).and(b_.greaterThan(0)), () => { huzGir.assign(max(a_, 0)); huzCik.assign(min(b_, cik)); });
        }).ElseIf(da.greaterThan(0).and(D.greaterThan(0)), () => {  // it runs with the beam and stays in it: the first metres count, there it is narrow and bright
          const g_ = max(sqrt(D).sub(B).div(max(A, 0.02)), 0).toVar(); huzGir.assign(g_); huzCik.assign(min(g_.add(5), cik));
        }); }
      Loop({ start: int(0), end: int(ENCOK), type: 'int', condition: '<' }, ({ i }: any) => {
        If(t.greaterThanEqual(cik).or(T.lessThan(0.004)), () => { Break(); });
        // as far as this fog lets one step; the front of the wall is never leapt over, for it cannot grow faster than this
        const ti = fract(titre.add(float(i).mul(0.7548776662))).toVar(), duzu = duz(o.add(d.mul(t))).toVar(), on_ = max(duzu, k.sub(duzu).mul(TOPAKTA).add(duzu));
        const dt = min(clamp(log(float(1).add(float(PAY).mul(buyur).div(max(on_, 0.002)))).div(buyur), 0.05, t.mul(0.05).add(0.9)).mul(oran), cik.sub(t)).toVar();
        dt.assign(min(dt, select(t.lessThan(agizGir.sub(1e-3)), agizGir.sub(t), select(t.lessThan(agizCik), max(agizCik.sub(agizGir).div(16), 0.04).mul(oran), dt))));
        dt.assign(min(dt, select(t.lessThan(huzGir.sub(1e-3)), huzGir.sub(t), select(t.lessThan(huzCik), max(huzCik.sub(huzGir).div(HUZMEDE), 0.05).mul(oran), dt))));
        const son_dt = select(i.equal(int(ENCOK - 1)), cik.sub(t), dt).toVar(), t1 = t.add(son_dt).toVar();
        // near the lamp the light falls so steeply that the looks are spread by the angle under which it sees the way, not by metres
        const a0 = atan(t.sub(enYakin).div(aciklik)).toVar(), a1 = atan(t1.sub(enYakin).div(aciklik)).toVar(), yanda = aciklik.mul(tan(mix(a0, a1, ti))).toVar(), lambada = abs(enYakin.sub(t)).lessThan(5).toVar();
        const s_ = select(lambada, enYakin.add(yanda), t.add(son_dt.mul(ti))).toVar(), agir = select(lambada, a1.sub(a0).mul(aciklik.mul(aciklik).add(yanda.mul(yanda))).div(aciklik.mul(son_dt)), float(1)).toVar();
        const q = o.add(d.mul(s_)).toVar(), ince = pus.sample(kutu(sahne.pus, q)).level(0).toVar(), s = gezenOku(q).toVar(), r = q.sub(vec3(lamba)).toVar();
        k.assign(kalinlik(q, fract(titre.mul(5.31).add(float(i).mul(0.371))), s_));
        const bu = float(0).toVar(), buIc = float(0).toVar();
        If(s_.greaterThan(agizGir).and(s_.lessThan(agizCik)), () => { const m = agizO.add(agizD.mul(s_)).toVar(); bu.assign(buhar(m, q)); buIc.assign(adim(-0.10, 0.30, m.x)); });
        const yerden = exp(max(q.z.sub(max(q.y, 0).mul(sahne.sis.slope)), 0).div(-0.30)).mul(DIPTE).mul(adim(0.8, 1.8, q.y)).add(1).toVar();
        const karanlik = golgede(r, bir).toVar(), gecti = gecilen(r, s.w).toVar();  // what stands behind him there is darker than the night
        const isik = k.mul(huzmeSiste(r).mul(gecen(r, bir)).mul(exp(gecti.negate())).mul(sahne.lamba.guc).mul(damla(r.add(vec3(yon).mul(0.36)), bak)).mul(agir).add(s.x.mul(GEZER).mul(karanlik).mul(yerden).mul(exp(clamp(gecti.sub(s.w), -1.5, 3).mul(-KIVRIM))))).toVar();
        const soguk = ince.g.add(k.mul(s.z.mul(damla(ay, bak)).add(s.y).mul(karanlik))).add(bu.mul(buIc).mul(s.z.mul(damla(ay, bak)).mul(1 - ONWARD).add(s.y))).toVar();
        const hepsi = k.add(ince.r).add(bu).toVar(), kalan = exp(hepsi.mul(son_dt).negate()).toVar(), w = T.mul(kat(hepsi, son_dt, kalan)).toVar();
        far.addAssign(isik.mul(w));
        gece.addAssign(soguk.mul(w));
        const fr = q.sub(fener.yer).toVar(), fd = length(fr).toVar(), fe = fener.guc.mul(atan(t1.sub(fy).div(fa)).sub(atan(t.sub(fy).div(fa)))).div(fa.mul(son_dt)).toVar();
        If(fe.greaterThan(1e-4), () => {
          const dam = damla(fr, bak).toVar(), gelen = fener.acikSiste(fr.div(fd)).mul(fener.golge(fr, 1)).toVar();
          // the steam is no wall: his lantern shows it as strongly as it is, and what its own drops, the water and the lit stones throw on once more
          fe.mulAssign(k.add(ince.r).mul(dam).mul(gelen).mul(float(1).sub(exp(fd.mul(fd).div(-(KURUR[0] ** 2))).mul(KURUR[1]))).mul(FENER_SISTE).add(bu.mul(dam.mul(gelen).mul(1 - ONWARD).add(0.12))).mul(exp(k.add(bu).mul(fd).negate())).mul(w));
          fenerden.addAssign(fe);
        });
        const ne = isik.mul(renkler.x).add(soguk.mul(renkler.y)).mul(w).add(fe.mul(renkler.z)).toVar();
        nereden.addAssign(vec2(ne.mul(s_), ne));
        T.mulAssign(kalan);
        t.assign(t1);
      });
    });
    pusla(max(cik, 0), min(son, 175), 10, true);
    if (ikinci) ikinci.assign(vec4(fenerden, 0, 0, 1));
    return vec4(far, gece, log2(clamp(select(nereden.y.greaterThan(1e-7), nereden.x.div(nereden.y), son), 0.05, 400)), T);
  });

  /** t: how long the air has blown, in the seconds it was reckoned in; soluk: how long they have stood there. */
  const ilerle = (t: number, k: number, soluk = t): void => {
    zaman.value = t; huzSira.value = k % HUZ.kez; nefes.value = soluk; kare.value = k % 987; sirasi.value = k % IZ.kez;
    for (const i of [0, 1]) {
      const at = t + i * TURN / 2, tur = Math.floor(at / TURN), a = at - tur * TURN;
      yas[i]!.value = a; pay[i]!.value = 1 - Math.abs(2 * a / TURN - 1); sicra[i]!.value = 3.7 * (2 * tur + i);
    }
    ikisi.value = Math.hypot(pay[0]!.value, pay[1]!.value);
    for (const i of [0, 1]) {
      const at = soluk / AG.donus + i / 2, tur = Math.floor(at), a = (at - tur) * AG.donus;
      agizAn[i]!.value.set(Math.min(a / AG.adim, AG.an - 1.001), 1 - Math.abs(2 * a / AG.donus - 1), a); agizKay[i]!.value = 3.7 * ((2 * tur + i) % 40);
    }
  };
  const baslar = (kalkik: boolean): void => {
    const ad = kalkik ? 'kalkik' : 'egik', q = goz.maske[ad]![0]!;
    gezen.value = gezenler[kalkik ? 1 : 0] as Texture;
    siraOku.value = sirada[ad]; siraOlcu.value.set(q.uzak, q.genis, q.yuksek);
  };
  /** He stands there, his eyes at `p`; out of the beam he throws no shadow. */
  /** Where he stands, for his own shadow: his eyes; how many steps he has gone (times pi), how much he walks (0 to 1), how high his eyes are over his soles, how far the lantern has swung aside. */
  const dur = (p: Vector3, adim_ = 0, yurur = 0, boy = 1.62, salinim = 0): void => {
    kendisi.value.copy(p); kendiVar.value = p.y > lamba.y + 0.4 && !kendisiz ? 1 : 0;
    const e = adimlar.eklem, n = adimlar.an, f = ((adim_ / (2 * Math.PI) + 0.5) % 1) * n, i = Math.floor(f), s = f - i, al = (ad: string): number[] => { const a = e[ad]![i % n]!, b = e[ad]![(i + 1) % n]!; return a.map((v, c) => v + (b[c]! - v) * s); };
    const D = Math.max(p.y - lamba.y, 0.4), ex = p.x - lamba.x, ez = p.z - lamba.z, cok = Math.min(boy / 1.62, 1), bas = al('head')[0]!, kalca = (al('hipL')[0]! + al('hipR')[0]!) / 2 - bas;
    belKayar.value.set(kalca * yurur, cok, salinim);
    for (const [j, yan_] of ['L', 'R'].entries()) for (const [m, ad] of ['hip', 'knee', 'ank', 'sol'].entries()) {
      const [x, y, z] = al(ad + yan_) as [number, number, number], d = DURAN[j]![m]!, dz = -0.75 * cok + (d[1] + 0.75) / 0.93 * (boy - 0.75 * cok);  // standing, his legs reach from his hips to the ground
      const X = d[0] + (ORTA + x - bas - d[0]) * yurur, Z = dz + (z * 0.935 - boy - dz) * yurur, k = D / (D + y * 0.985 * yurur);  // what is farther from the lamp is smaller
      bacaklar[j]![m]!.value.set((ex + X) * k - ex, (ez + Z) * k - ez, k);
    }
  };
  /** Carries the air on; the first time the whole of it. */
  let hangisi = 0;
  /** What part of the shore he looks at, straight or in the water (metres: x from, to, y from, to). Deep in the wall nothing is seen. */
  const gorulen = (): [number, number, number, number] => {
    const p = yer.value as Vector3, u = sag.value as Vector3, v = yukari.value as Vector3, b = arka.value as Vector3, A = aci.value as Vector3, son = (duvar.value as number) > 0.4 && p.y < 2.5 ? 4.6 : KUTU.b.y;
    let x0 = p.x, x1 = p.x, y0 = p.y, y1 = p.y;
    for (let i = -4; i <= 4; i++) for (const k of [-1.2, 0, 1.2]) {
      const s = i / 4 * 1.2 * A.x, w = k * A.y, dx = u.x * s + v.x * w - b.x, dy = u.y * s + v.y * w - b.y, dz = u.z * s + v.z * w - b.z;
      const t = Math.min(dx > 0 ? (KUTU.b.x - p.x) / dx : (KUTU.a.x - p.x) / Math.min(dx, -1e-6), dy > 0 ? (son - p.y) / dy : (KUTU.a.y - p.y) / Math.min(dy, -1e-6), (Math.abs(p.z) + KUTU.b.z) / Math.max(Math.abs(dz), 1e-6));
      const x = p.x + dx * Math.max(t, 0), y = p.y + dy * Math.max(t, 0);
      x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
    }
    return [x0 - 1.2, x1 + 1.2, y0 - 0.8, y1 + 0.8];
  };
  const pencerele = (hepsi: boolean): void => {
    const [x0, x1, y0, y1] = hepsi ? [-1e3, 1e3, -1e3, 1e3] as const : gorulen(), sik = (v: number, n: number): number => Math.min(Math.max(v, 0), n);
    const [nx, ny, nz] = OWN.n, a = sik(Math.floor((x0 - OWN.a.x) / OWN.c) - 1, nx - 2), b = sik(Math.ceil((x1 - OWN.a.x) / OWN.c) + 1, nx), c = sik(Math.floor((y0 - OWN.a.y) / OWN.c) - 1, ny - 2), d = sik(Math.ceil((y1 - OWN.a.y) / OWN.c) + 1, ny);
    tasiPen[0].value = a; tasiPen[1].value = Math.max(b - a, 2); tasiPen[2].value = c; tasiPen[3].value = Math.max(d - c, 2);
    for (const t of tasi) (t as any).count = tasiPen[1].value * tasiPen[3].value * nz;
    const g = (x: number): number => (Math.asinh(x / IZ.a) / genisi + 1) / 2 * IZ.n[0] / IZ.kez, e = (y: number): number => (y - KUTU.a.y) / (KUTU.b.y - KUTU.a.y) * IZ.n[1];
    const i0 = sik(Math.floor(g(x0)), IZ.n[0] / IZ.kez - 2), i1 = sik(Math.ceil(g(x1)), IZ.n[0] / IZ.kez), j0 = sik(Math.floor(e(y0)), IZ.n[1] - 2), j1 = sik(Math.ceil(e(y1)), IZ.n[1]);
    izPen[0].value = i0; izPen[1].value = Math.max(i1 - i0, 2); izPen[2].value = j0;
    (topakla as any).count = izPen[1].value * Math.max(j1 - j0, 2) * IZ.n[2];
  };
  const hazirla = (cizer: { compute(x: any): void }, ilk: boolean): void => {
    { const p = yer.value as Vector3, b = arka.value as Vector3, dx = AGIZDA.x - p.x, dy = AGIZDA.y - p.y; agizda.value = Math.hypot(dx, dy) < 9 && -(dx * b.x + dy * b.y) > -1.5 ? 1 : 0; }
    pencerele(ilk || HEPSI);
    cizer.compute(ilk ? tasi : tasi[hangisi ^= 1]);  // the two airs by turns: from one picture to the next they drift a finger's breadth
    for (let i = 0; i < (ilk ? IZ.kez : 1); i++) { if (ilk) sirasi.value = i; cizer.compute(topakla); }
    for (let i = 0; i < (ilk ? HUZ.kez : 1); i++) { if (ilk) huzSira.value = i; cizer.compute(isinla); }
  };
  return { hazirla, arada, gizli, gecilen, yuru, kalinlik, kaba, ilerle, baslar, dur, bakis, nerede, huzme, gecen, gezenOku, lamba, yer, sag, yukari, arka, aci, zaman, duvar, buharda, renkler, golgesiz: (v: boolean): void => { kendisiz = v; }, elinde };
}
