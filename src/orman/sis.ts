// The fog of the forest road: it creeps over the ground knee-high, fills every hollow to its brim, hangs thinly between the trunks, and is carried by the night's air. In it stand the beam of the
// headlight that he has left behind him, his own lantern, and the one that burns ahead. The same drops as at the shore (blender/kaba/sis.py), in the lie of the land there (blender/kaba/bakis.py).
import { ClampToEdgeWrapping, DataTexture, HalfFloatType, LinearFilter, NearestFilter, NoColorSpace, RedFormat, RepeatWrapping, RGBAFormat, Storage3DTexture, UnsignedByteType, Vector3, type Data3DTexture, type WebGPURenderer } from 'three/webgpu';
import { hacimYap } from '../goruntu/doku.ts';
import { gozKur } from '../goruntu/goz.ts';
import { ayar, sayi } from '../goruntu/deneme.ts';
import { Break, Fn, If, Loop, atan, clamp, dot, exp, float, floor, fract, instanceIndex, int, length, log2, max, min, mix, normalize, screenCoordinate, select, smoothstep, sqrt, texture, texture3D, textureStore, uniform, uvec3, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import { duranKur } from '../kiyi/duranlar.ts';
import { ONWARD, adim, huzmeKur } from '../kiyi/huzme.ts';
import { KOK, ikili, json } from '../kiyi/kok.ts';
import type { Hava, Sahne } from '../kiyi/sis.ts';

const TURN = 9, DRIFT = new Vector3(0.12, -0.24, 0);  // seconds after which a lump has turned over; the night's air runs down the road to the lake, metres a second
const YERDE = ayar('yerdeki', 0.03), GOLDE = ayar('goldeki', 0.14), DIZ = ayar('diz', 0.32), PUS = ayar('pus', 0.0045), PUSTA = 7;  // per metre: the fog that creeps, and by the lake; how high it reaches; the haze between the trunks, and over how many metres it thins to a third
const INCE = ayar('ince', 0.45), TOPAK = ayar('topak', 0.6), BANKA = ayar('banka', 0.018), GEZER = ayar('gezer', 0.02), GECEDE = ayar('gecede', 0.08), AYDA = ayar('ayda', 0.05), GOLDEN = ayar('golden', 5);
/** How much of his lantern's light hangs in the fog, where a place does not say otherwise. */
export const ALEVDE = 0.14;
const GOLYANI = ayar('golyani', 2.2);  // so many times as thick lie the banks by the lake, where the road begins
const YIRTIK = ayar('yirtik', 0.12), YIRTAR = ayar('yirtar', 13);  // so much is left of the fog right before him, and over so many metres it closes again
const ADIM = sayi('adim', 20), SON = 150;  // so many looks on every way; farther than this nobody sees
// The lumps drift slowly and are soft: they are reckoned on two grids that go with him, a fine one round him and a wide one, a small part of each anew for every picture, and looked up from there.
const KATTA = { alt: -0.6, boy: 5, kat: [{ n: [128, 128, 24], hucre: 0.24, kez: 16, ince: true }, { n: [128, 128, 16], hucre: 1.2, kez: 32, ince: false }] } as const;  // hucre: how wide a place is, metres; kez: in so many pictures all of it is new; ince: whether the finest wisps show in it
const KURUR = [0.60, 0.92] as const;  // a flame dries the fog within so many metres, by so much

export interface Yer { kose: [number, number]; adim: number; en: number; boy: number }

export async function sisKur(sahne: Sahne, hava: Hava, fenerler: readonly any[], v: string) {
  const goz = gozKur(), { yer, arka, bakis } = goz, { lamba, yon, huzme, damla } = huzmeKur(sahne), duran = await duranKur(sahne, lamba, KOK, false), { gecen } = duran;
  const [mavi, w, g, y, G] = await Promise.all([ikili(`${KOK}mavi.bin`), ikili(`${KOK}sis/girdap.bin`), ikili(`${KOK}sis/gurultu.bin`), ikili(`${v}yol_yer.bin`), json<Yer>(`${v}yol_yer.json`)]);
  const mavi_ = new DataTexture(new Uint8Array(mavi), 128, 128, RedFormat, UnsignedByteType);
  mavi_.minFilter = mavi_.magFilter = NearestFilter; mavi_.wrapS = mavi_.wrapT = RepeatWrapping; mavi_.unpackAlignment = 1; mavi_.colorSpace = NoColorSpace; mavi_.needsUpdate = true;
  const hacim = (veri: ArrayBuffer, n: number): Data3DTexture => { const t = hacimYap(new Uint8Array(veri), [n, n, n], 'rgba8unorm') as Data3DTexture; t.wrapS = t.wrapT = t.wrapR = RepeatWrapping; return t; };
  const gurultu = texture3D(hacim(g, hava.gurultu.n)), girdap = texture3D(hacim(w, hava.girdap.n)), T = hava.gurultu.tepe, kucuk = hava.girdap;
  // the lie of the land: how high the fog stands that has filled its hollows, how high the ground itself, how open the crowns are over it, how far off the road's middle it is
  const harita = new DataTexture(new Uint16Array(y), G.en, G.boy, RGBAFormat, HalfFloatType);
  harita.minFilter = harita.magFilter = LinearFilter; harita.wrapS = harita.wrapT = ClampToEdgeWrapping; harita.colorSpace = NoColorSpace; harita.needsUpdate = true;
  const haritaOku = texture(harita), yeri = (q: any): any => haritaOku.sample(q.xy.sub(vec2(...G.kose)).div(G.adim).div(vec2(G.en, G.boy))).level(0);

  const zaman = uniform(24), kare = uniform(0), renkler = uniform(new Vector3(1, 1, 0)), alevde = uniform(ALEVDE), ikincide = uniform(1), bankada = uniform(1), gezerde = uniform(1), cekirdek = uniform(0), yigin = uniform(1), obur = uniform(new Vector3()), alisir = uniform(0), elkis = uniform(1), yaprakta = uniform(1), pay = [uniform(1), uniform(0)], yas = [uniform(0), uniform(0)], sicra = [uniform(0), uniform(0)], ikisi = uniform(1), golgesi = { far: undefined as ((r: any) => any) | undefined };
  /** The lumps of the fog there, round nought: x those one sees, y the slow ones that raise and lower the whole of it. */
  const topaklar = (q: any, inceler = true): any => {
    const at = q.sub(vec3(DRIFT).mul(zaman)).toVar(), top = float(0).toVar();
    for (const k of [0, 1]) {
      const p = at.add(girdap.sample(at.add(sicra[k]!).div(kucuk.metre * 1.6).add(0.17 * k)).level(0).xyz.sub(0.5).mul(2 * kucuk.tepe * 1.6).mul(yas[k]!.mul(0.10).add(0.4))).toVar();
      const a = gurultu.sample(p.mul(vec3(1, 1, 2.0)).add(sicra[k]!).div(11)).level(0).x, b = gurultu.sample(vec3(p.x.mul(0.8).sub(p.y.mul(0.6)), p.x.mul(0.6).add(p.y.mul(0.8)), p.z.mul(2.0)).add(sicra[k]!.mul(1.7)).div(6.1)).level(0).y;
      top.addAssign(a.sub(0.5).mul(2 * T[0]!).add(b.sub(0.5).mul(2 * T[1]!)).mul(pay[k]!));
    }
    const ince = !inceler ? float(0) : gurultu.sample(vec3(at.x.mul(0.8).add(at.y.mul(0.6)), at.y.mul(0.8).sub(at.x.mul(0.6)), at.z.mul(1.6).sub(zaman.mul(0.05))).div(2.7).add(girdap.sample(at.div(kucuk.metre * 0.7)).level(0).xyz.mul(0.35))).level(0).x.sub(0.5).mul(2 * T[0]!);
    return vec2(top.div(ikisi).add(ince.mul(INCE)), gurultu.sample(at.mul(vec3(1, 1, 1.5)).div(47).add(0.31)).level(0).w.sub(0.5).mul(2 * T[3]!));
  };
  const katlar = KATTA.kat.map(({ n: [KX, KY, KZ], hucre: c, kez, ince }) => {
    const hedef = new Storage3DTexture(KX, KY, KZ), L = c * KX, kaydir = uniform(0, 'uint');
    hedef.format = RGBAFormat; hedef.type = HalfFloatType; hedef.minFilter = hedef.magFilter = LinearFilter; hedef.generateMipmaps = false; hedef.wrapS = hedef.wrapT = RepeatWrapping; hedef.wrapR = ClampToEdgeWrapping;
    const isle = Fn(() => {
      const i = instanceIndex.mod(KX), l = instanceIndex.div(KX).mod(KZ), j = instanceIndex.div(KX * KZ).mul(kez).add(l.mul(3).add(kaydir).mod(kez)), h = float(l).add(0.5).div(KZ).toVar();
      const at = vec2(float(i), float(j)).add(0.5).mul(c).toVar(); at.addAssign(floor(yer.xy.sub(at).div(L).add(0.5)).mul(L));  // every place of the grid stands for the one nearest to him
      textureStore(hedef, uvec3(i, j, l), vec4(topaklar(vec3(at, yeri(vec3(at, 0)).x.add(h.mul(h.add(1)).mul(KATTA.boy / 2)).add(KATTA.alt)), ince), 0, 1)).toWriteOnly();
    })().compute(KX * KY * KZ / kez);
    return { L, kez, kaydir, isle, oku: texture3D(hedef) };
  });
  /** The same lumps from the grids: `ust` is how high it is over the brim of the fog there. Far beyond them there are none. */
  const topakOku = (q: any, ust: any): any => {
    const h = sqrt(clamp(ust.sub(KATTA.alt).div(KATTA.boy), 0, 1).mul(8).add(1)).sub(1).div(2), uz = max(q.x.sub(yer.x).abs(), q.y.sub(yer.y).abs()).toVar(), out = vec2(0).toVar();
    const [ince, genis] = katlar as [typeof katlar[number], typeof katlar[number]], pay_ = smoothstep(ince.L * 0.40, ince.L * 0.48, uz).toVar();
    If(pay_.lessThan(1), () => { out.assign(ince.oku.sample(vec3(q.xy.div(ince.L), h)).level(0).xy); });
    If(pay_.greaterThan(0), () => { out.assign(mix(out, genis.oku.sample(vec3(q.xy.div(genis.L), h)).level(0).xy.mul(smoothstep(genis.L * 0.48, genis.L * 0.36, uz)), pay_)); });
    return out;
  };
  let taze = false, sirada = 0;
  /** Before every picture: some of the lumps anew, or all of them where nothing is known yet. */
  const hazirla = (cizer: WebGPURenderer, hepsi = false): void => { for (let i = hepsi || !taze ? 32 : 1; i > 0; i--) { sirada++; for (const k_ of katlar) k_.kaydir.value = sirada * 5 % k_.kez; void cizer.compute(katlar.map((k_) => k_.isle)); } taze = true; };
  const uzaktaki = fenerler[1], [bati, guney] = G.kose, dogu = bati + G.en * G.adim, kuzey = guney + G.boy * G.adim;
  /** How thick the fog is there, per metre: x all of it, y the part of it that is lumpy. */
  const kalinlik = Fn(([q, Y]: any) => {
    // where the known land ends there is only haze: a layer lying on it, cut off underneath, would draw a ruled line along the horizon
    const haritada = smoothstep(4, -10, max(max(q.x.negate().add(bati), q.x.sub(dogu)), max(q.y.negate().add(guney), q.y.sub(kuzey)))).toVar();
    const ust = q.z.sub(Y.x).toVar(), out = PUS.mul(exp(max(ust, 0).div(-PUSTA))).toVar();
    // away from the road the lake breathes into the wood: there the haze is so many times as thick again, and the far ground ends in it, not in a line
    out.mulAssign(max(smoothstep(16, 50, q.x.abs()), smoothstep(4, -25, q.y)).mul(smoothstep(62, 26, q.y)).mul(GOLDEN).add(1));
    If(ust.lessThan(4), () => {
      const t = topakOku(q, ust).toVar(), golde = float(1).sub(adim(6, 24, q.y.add(t.y.mul(4)))).mul(float(1).sub(adim(9, 24, q.x.abs().add(t.y.mul(5)))));  // the lake's own sheet reaches in by the road only: seen along its whole shore from afar it would lie on the horizon as a ruled line
      const tepe = max(DIZ.mul(t.y.mul(0.5).add(t.x.mul(0.25)).add(1)), 0.10).toVar(), golde2 = smoothstep(46, 18, q.y).toVar(), yatan = mix(YERDE.mul(golde2.mul(0.5).add(1)), GOLDE, golde).mul(float(1).sub(adim(0, 1, ust.div(tepe)))).toVar();
      if (uzaktaki) {  // a bank of it stands round the lantern that burns ahead, and a second one where the lantern has just been or is about to be
        const yaninda = (p: any): any => float(1).sub(adim(0.45, 1, length(q.xy.sub(p)).div(9.5).add(t.y.mul(0.16))));
        yatan.addAssign(BANKA.mul(bankada).mul(max(yigin.mul(yaninda(uzaktaki.yer.xy)), obur.z.mul(yaninda(obur.xy)))).mul(mix(float(1), GOLYANI, golde2)).mul(float(1).sub(adim(0.35, 1, ust.div(3.4).add(t.y.mul(0.22))))));
      }
      out.addAssign(yatan.mul(haritada)); out.mulAssign(exp(clamp(t.x, -2.5, 2).mul(TOPAK).sub(TOPAK.mul(TOPAK).mul(0.42))));
    });
    return out.mul(mix(float(1), adim(-0.12, 0, q.z.sub(Y.y)), haritada));
  });

  /** How much fog the headlight's light has gone through on its way there. */
  const gecilen = (r: any): any => length(r).mul(0.0035);
  /** The light that wanders in the fog there: x the headlight's, y the night's, z how much of the moon gets there, w how open the crowns are. */
  const gezen = (q: any): any => {
    const Y = yeri(q).toVar(), r = q.sub(vec3(lamba)).toVar(), i = max(dot(r, vec3(yon)), 0.5).toVar(), a = r.x.div(i), u = r.z.div(i).sub(0.02);
    return vec4(exp(a.mul(a).div(0.42 ** 2).add(u.mul(u).div(0.24 ** 2)).mul(-0.5)).div(i.mul(i).add(40)).mul(sahne.lamba.guc).mul(GEZER).mul(gezerde).mul(exp(i.mul(-0.006))), GECEDE.mul(Y.z), AYDA.mul(Y.z), Y.z);
  };
  /** Red: what the headlight's light in the fog sends to the eye; green: the night's; blue: from how far on the average, as a power of two; alpha: how much of what is behind comes through. Into `ikinci` goes what the lanterns' light in it sends. */
  const yuru = (isin: () => { koken: any; yon: any; son: any; at?: any }, { ikinci = undefined as any } = {}) => Fn(() => {
    const { koken, yon: d_, son: son_, at = floor(screenCoordinate.xy) } = isin(), o = koken.toVar(), d = normalize(d_.add(vec3(1e-5))).toVar(), son = min(son_, SON).toVar();
    const Tk = float(1).toVar(), far = float(0).toVar(), gece = float(0).toVar(), alev = float(0).toVar(), nereden = vec2(0, 1e-9).toVar();
    const titre = fract(texture(mavi_, at.add(0.5).div(128)).level(0).r.add(kare.mul(0.6180339887))).toVar(), ay = vec3(...(sahne.ay as [number, number, number])).normalize().negate(), bak = d.negate().toVar(), t = float(0).toVar();
    const F = fenerler.map((f) => { const k = f.yer.sub(o).toVar(), y_ = dot(k, d).toVar(); return { f, y: y_, a: sqrt(max(dot(k, k).sub(y_.mul(y_)), 1e-4).add(cekirdek.mul(cekirdek))).toVar() }; });
    Loop({ start: int(0), end: int(ADIM), type: 'int', condition: '<' }, ({ i }: any) => {
      If(Tk.lessThan(0.004), () => { Break(); });
      // close together before his feet, farther apart far off; none longer than the way itself
      const t1 = son.mul(float(i).add(1).div(ADIM).pow(1.75)).toVar(), dt = t1.sub(t).toVar(), s = t.add(dt.mul(fract(titre.add(float(i).mul(0.7548776662))))).toVar(), q = o.add(d.mul(s)).toVar(), Y = yeri(q).toVar(), k = kalinlik(q, Y).toVar();
      k.mulAssign(smoothstep(0.6, YIRTAR, s).mul(YIRTIK.negate().add(1)).add(YIRTIK));  // he has just walked through what hangs here: it is torn
      for (const { f } of F) { const l = length(q.sub(f.yer)); k.mulAssign(float(1).sub(exp(l.mul(l).div(-(KURUR[0] ** 2))).mul(KURUR[1]).mul(f.yanar))); }
      const G_ = gezen(q).toVar(), r = q.sub(vec3(lamba)).toVar(), dogrudan = huzme(r).mul(sahne.lamba.guc).mul(exp(gecilen(r).negate())).toVar();
      If(dogrudan.greaterThan(1e-6), () => { dogrudan.mulAssign(gecen(r)); if (golgesi.far) dogrudan.mulAssign(golgesi.far(q)); });
      const isik = k.mul(dogrudan.mul(damla(r, bak)).add(G_.x)).toVar(), soguk = k.mul(G_.z.mul(damla(ay, bak)).add(G_.y)).toVar();
      const kalan = exp(k.mul(dt).negate()).toVar(), w_ = Tk.mul(select(k.greaterThan(1e-5), float(1).sub(kalan).div(max(k, 1e-5)), dt)).toVar(), top = float(0).toVar();
      for (const [sira, { f, y: fy, a: fa }] of F.entries()) {
        const fr = q.sub(f.yer).toVar(), fd = length(fr).toVar(), fe = f.guc.mul(atan(t1.sub(fy).div(fa)).sub(atan(t.sub(fy).div(fa)))).div(fa.mul(dt)).toVar();
        If(fe.greaterThan(1e-5), () => { fe.mulAssign(k.mul(damla(fr, bak)).mul(f.acikSiste(fr.div(fd))).mul(f.golge(fr, 1)).add(k.mul(0.6)).mul(sira ? alevde.mul(ikincide) : alevde).mul(exp(k.mul(fd).mul(-0.5))).mul(w_)); top.addAssign(fe); });
      }
      alev.addAssign(top); far.addAssign(isik.mul(w_)); gece.addAssign(soguk.mul(w_));
      const ne = isik.mul(renkler.x).add(soguk.mul(renkler.y)).mul(w_).add(top.mul(renkler.z)).toVar();
      nereden.addAssign(vec2(ne.mul(s), ne));
      Tk.mulAssign(kalan); t.assign(t1);
    });
    if (ikinci) ikinci.assign(vec4(alev, 0, 0, 1));
    return vec4(far, gece, log2(clamp(select(nereden.y.greaterThan(1e-7), nereden.x.div(nereden.y), son), 0.05, 400)), Tk);
  });
  /** t: how long the air has blown; k: which picture this is; soluk: how long they have stood there. */
  const ilerle = (t: number, k: number, soluk = t): void => {
    zaman.value = t; duran.nefes.value = soluk; kare.value = k % 987;
    for (const i of [0, 1]) { const at = t / TURN + i / 2, tur = Math.floor(at), a = at - tur; yas[i]!.value = a * TURN; pay[i]!.value = 1 - Math.abs(2 * a - 1); sicra[i]!.value = 3.7 * ((2 * tur + i) % 40); }
    ikisi.value = Math.hypot(pay[0]!.value, pay[1]!.value);
  };
  return { ...goz, bakis, hazirla, yeri, gezen, gecilen, kalinlik, yuru, ilerle, dur: duran.dur, golgesiz: duran.golgesiz, elinde: duran.elinde, baslar: duran.baslar, huzme, gecen, lamba, yon, zaman, kare, renkler, alevde, ikincide, /** how much of its banks and of the light that wanders in it this place has */ bankada, gezerde, cekirdek, yigin, obur, alisir, elkis, yaprakta, golgesi, ONWARD, arka, yer };
}
