// The lake: the slopes that a camera has measured on real water, run as they ran; rings where the fog drips from the car and the trunk; and the dark below.
import {
  AddEquation, ByteType, ClampToEdgeWrapping, CustomBlending, DataArrayTexture, DataTexture, HalfFloatType, LinearFilter, LinearMipmapLinearFilter, Mesh, NearestFilter, NoColorSpace, NodeMaterial, OneFactor, OneMinusSrcAlphaFactor, PlaneGeometry, RedFormat,
  RenderTarget, RepeatWrapping, RGBAFormat, RGFormat, UnsignedByteType, ZeroFactor, type WebGPURenderer,
} from 'three/webgpu';
import { Discard, Fn, If, Loop, abs, cameraPosition, clamp, cos, dFdx, dFdy, dot, exp, exp2, float, floor, fract, int, ivec2, length, log, log2, max, min, mix, normalize, positionWorld, pow, reflect, screenCoordinate, screenUV, select, sin, smoothstep, sqrt, texture, uniform, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import { dalgacikKur } from './dalgacik.ts';
import { tam } from '../goruntu/film.ts';
import { GECE_RENK, suyunAynasi } from './isik.ts';
import type { Sahne } from './sis.ts';
import { KOK, ikili, json } from './kok.ts';
import { sayi } from '../goruntu/deneme.ts';

const CIZGIDE = sayi('cizgide', 1), HALE_ = sayi('hale', 0.05);  // how bright the rim of the lake is round what stands in it, and how steep the waves that run back from it
const CAMI = 0.097;  // metres: how large the headlight's own glass is, from its middle to its ring

const DURGUN = 0.30;  // how much of the measured waves is left on a pond that the wood keeps the wind from (kiyi.py, SAKIN)
const SUT = [0.0030, 0.0013, 0.0004] as const;  // the share of the light from above that its fine silt sends back out of it (kiyi.py)
const EN = 1024;
const ESEN = { metre: 25, yel: [0.03, -0.16], az: 0.9, cok: 2.6 } as const;  // breaths of air on it: how wide the picture of them, how they drift (m/s), how much stiller and how much rougher they leave the water
const INCE = sayi('ince', 0.8), INCE_AZ = sayi('inceaz', 0.55);  // how much of the short ripples of a windy sea a breath of air raises here, and what is left of that where the air stands still

/** Three octaves of soft noise that repeats at its border, its middle at 0.5 and its spread 0.1, like Blender's. */
function esintiResmi(n = 256): DataTexture {
  let tohum = 7;
  const at = (): number => { tohum = (Math.imul(tohum, 1664525) + 1013904223) >>> 0; return tohum / 4294967296; }, top = new Float32Array(n * n);
  [8, 16, 32].forEach((kare, k) => {
    const tas = Float32Array.from({ length: kare * kare }, at), yumusak = (s: number): number => s * s * s * (s * (s * 6 - 15) + 10);
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const u = x / n * kare, v = y / n * kare, i = Math.floor(u), j = Math.floor(v), a = yumusak(u - i), b = yumusak(v - j), g = (p: number, q: number): number => tas[(q % kare) * kare + p % kare]!;
      top[y * n + x]! += 0.5 ** k * ((g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b);
    }
  });
  const orta = top.reduce((a, b) => a + b, 0) / top.length, yayik = Math.sqrt(top.reduce((a, b) => a + (b - orta) ** 2, 0) / top.length);
  const im = new DataTexture(Uint8Array.from(top, (d) => Math.min(Math.max(0.5 + 0.1 * (d - orta) / yayik, 0), 1) * 255), n, n, RedFormat);
  im.wrapS = im.wrapT = RepeatWrapping; im.minFilter = LinearMipmapLinearFilter; im.magFilter = LinearFilter; im.generateMipmaps = true; im.colorSpace = NoColorSpace; im.unpackAlignment = 1; im.needsUpdate = true;
  return im;
}

const KIVRIK = sayi('kivrik', 2);  // so many levels coarser than reckoned the bent mirror is read
export async function golKur(sahne: Sahne, sis: any, isik: any, ayna: { oku: any; ham: any; en: any; boy: any; duzlem: any; genis: number }, kiyiSoz: Promise<any>, BAK = 5) {
  const kiyi = await kiyiSoz;
  const [olcu, veri, halkaOlcu, halkaVeri, cizgi, cizgiVeri] = await Promise.all([json(`${KOK}sis/su.json`), ikili(`${KOK}sis/su.bin`), json(`${KOK}sis/halka.json`), ikili(`${KOK}sis/halka.bin`), json(`${KOK}su_cizgisi.json`), ikili(`${KOK}su_cizgisi.bin`)]);
  // how far a point of the lake is from what stands in it (su_cizgisi.py); read by its points, so that it needs no sampler
  const cizgiResmi = new DataTexture(new Uint8Array(cizgiVeri), cizgi.en, cizgi.boy, RGFormat, UnsignedByteType);
  cizgiResmi.minFilter = cizgiResmi.magFilter = NearestFilter; cizgiResmi.colorSpace = NoColorSpace; cizgiResmi.unpackAlignment = 1; cizgiResmi.needsUpdate = true;
  const cizgiOku = texture(cizgiResmi), kolVar = uniform(1);
  /** How the water leans at a point for what stands in it: it creeps up on it over a few millimetres, and the small waves that run against it come back. */
  const dayanan = (w: any, zaman: any): any => {
    const out = vec3(0).toVar(), p = w.sub(vec2(...(cizgi.kose as [number, number]))).div(cizgi.adim).sub(0.5).toVar(), i = floor(p).toVar(), f = p.sub(i).toVar();
    If(i.x.greaterThan(1).and(i.y.greaterThan(1)).and(i.x.lessThan(cizgi.en - 3)).and(i.y.lessThan(cizgi.boy - 3)), () => {
      const o = (x: number, y: number): any => { const v = (cizgiOku as any).load(ivec2(i.add(vec2(x, y)))); return min(v.x, mix(float(1), v.y, kolVar)).mul(cizgi.uzak).toVar(); }, a = o(0, 0), b = o(1, 0), c = o(0, 1), d = o(1, 1);
      const uzakta = mix(mix(a, b, f.x), mix(c, d, f.x), f.y).toVar(), yon = vec2(mix(b.sub(a), d.sub(c), f.y), mix(c.sub(a), d.sub(b), f.x)).div(cizgi.adim).toVar();
      If(uzakta.lessThan(0.22), () => { out.assign(vec3(yon.mul(exp(uzakta.div(-0.0055)).mul(-0.85).add(sin(uzakta.mul(150).sub(zaman.mul(9))).mul(exp(uzakta.div(-0.055))).mul(0.055)).add(sin(uzakta.mul(82).sub(zaman.mul(6.5)).add(p.x.mul(0.05))).mul(exp(uzakta.div(-0.10))).mul(HALE_).mul(float(1).sub(smoothstep(0.14, 0.22, uzakta))))), smoothstep(0, 0.002, uzakta).mul(float(1).sub(smoothstep(0.003, 0.0075, uzakta))))); });
    });
    return out;
  };
  const dalga = new DataArrayTexture(new Int8Array(veri), olcu.boy, olcu.boy, olcu.an);
  dalga.format = RGFormat; dalga.type = ByteType; dalga.wrapS = dalga.wrapT = RepeatWrapping; dalga.minFilter = dalga.magFilter = LinearFilter;
  dalga.unpackAlignment = 1; dalga.colorSpace = NoColorSpace; dalga.needsUpdate = true;
  const dalgaOku = texture(dalga), an = uniform(0);
  // once a picture: the water as it is now, between two moments and between the spots (Catmull and Rom, so that what was measured stays as it was)
  const hedef = new RenderTarget(EN, EN, { type: HalfFloatType, format: RGBAFormat, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, depthBuffer: false, generateMipmaps: true, wrapS: RepeatWrapping, wrapT: RepeatWrapping, anisotropy: 8 });
  const ciz = tam(() => {
    const pay = (s: any): any[] => [s.mul(-0.5).add(s.mul(s)).sub(s.mul(s).mul(s).mul(0.5)), float(1).sub(s.mul(s).mul(2.5)).add(s.mul(s).mul(s).mul(1.5)), s.mul(0.5).add(s.mul(s).mul(2)).sub(s.mul(s).mul(s).mul(1.5)), s.mul(s).mul(s).sub(s.mul(s)).mul(0.5)];
    const p = screenUV.mul(olcu.boy).sub(0.5).toVar(), i = floor(p).toVar(), s = p.sub(i).toVar(), a = floor(an).toVar(), wt = pay(an.sub(a)).map((w) => w.toVar());
    const wx = pay(s.x).map((w) => w.toVar()), wy = pay(s.y).map((w) => w.toVar()), ortax = wx[1].add(wx[2]).toVar(), ortay = wy[1].add(wy[2]).toVar();  // the two in the middle by one look between them
    const xs = [[i.x.sub(0.5), wx[0]], [i.x.add(0.5).add(wx[2].div(ortax)), ortax], [i.x.add(2.5), wx[3]]] as [any, any][], ys = [[i.y.sub(0.5), wy[0]], [i.y.add(0.5).add(wy[2].div(ortay)), ortay], [i.y.add(2.5), wy[3]]] as [any, any][];
    const top = vec2(0).toVar();
    for (let k = 0; k < 4; k++) {
      const kat = int(a.add(k - 1 + olcu.an).mod(olcu.an)), bu = vec2(0).toVar();
      for (const [x, b] of xs) for (const [y, c] of ys) bu.addAssign(dalgaOku.sample(vec2(x, y).div(olcu.boy)).depth(kat).level(0).xy.mul(b.mul(c)));
      top.addAssign(bu.mul(wt[k]));
    }
    return vec4(top.mul(olcu.tepe), 0, 1);
  });
  const oku = texture(hedef.texture);
  // fog drips from the car and the trunk into the lake, from three places, again and again (kiyi.py, DAMLALAR)
  const halka = new DataTexture(new Uint16Array(halkaVeri), halkaOlcu.en, halkaOlcu.boy, RedFormat, HalfFloatType);
  halka.minFilter = halka.magFilter = LinearFilter; halka.wrapS = halka.wrapT = ClampToEdgeWrapping; halka.colorSpace = NoColorSpace; halka.unpackAlignment = 1; halka.needsUpdate = true;
  const halkaOku = texture(halka), DAMLA = [[2.284, -10.10, 0.55, 0.009, 6], [0.62, -10.62, 1.9, 0.010, 8], [3.07, -10.58, 3.1, 0.010, 8], [9.365, -1.205, 0.55, 0.009, 5]] as const, yaslar = DAMLA.map(() => uniform(0.04));
  const KOLU = [9.406, -1.173] as const, kolYas = uniform(0.04), kolGuc = uniform(0);  // where the arm stood in the mouth: there rings run together
  /** How the rings make the lake lean at a point. */
  const halkalar = (w: any): any => {
    const top = vec2(0).toVar();
    const halka_ = (x: number, y: number, su: any, guc: any, kat = 1): void => {  // kat: how much wider than a drop's, and so much quicker
      const r = w.sub(vec2(x, y)).div(kat).toVar(), uzakta = max(length(r), 1e-4).toVar();
      If(uzakta.lessThan(2.3).and(float(guc).greaterThan(0)), () => {
        const sira = pow(su.div(halkaOlcu.son), 1 / halkaOlcu.us).mul(halkaOlcu.boy - 1).toVar(), j = floor(sira).toVar(), yas = (n: any) => pow(n.div(halkaOlcu.boy - 1), halkaOlcu.us).mul(halkaOlcu.son);
        // a ring runs: between two rows of the table it is looked for where it has come to
        const bul = (n: any) => halkaOku.sample(vec2(uzakta.sub(su.sub(yas(n)).mul(0.25)).div(halkaOlcu.adim * halkaOlcu.en), n.add(0.5).div(halkaOlcu.boy))).level(0).r;
        top.addAssign(r.div(uzakta).mul(mix(bul(j), bul(j.add(1)), sira.sub(j))).mul(guc));
      });
    };
    DAMLA.forEach(([x, y, , boyu], i) => halka_(x, y, yaslar[i], (boyu / halkaOlcu.boyu) ** 3));
    halka_(...KOLU, kolYas, kolGuc, 2.4);
    return top;
  };

  const esen = texture(esintiResmi()), gecen = uniform(0), kareNo = uniform(0), dalgacik = await dalgacikKur(ESEN.yel);
  /** How much the air breathes on a point of the lake: 0 where it stands still. */
  const hava = (w: any): any => {
    const y = w.sub(vec2(...ESEN.yel).mul(gecen)), bir = esen.sample(y.div(ESEN.metre)).r, iki = esen.sample(vec2(y.x.mul(0.8).sub(y.y.mul(0.6)), y.x.mul(0.6).add(y.y.mul(0.8))).div(ESEN.metre * 1.618)).r;
    return smoothstep(0.42, 0.64, bir.add(iki).sub(1).mul(0.707).add(0.5));
  };

  const su = new NodeMaterial();
  su.fog = false; su.lights = false; su.transparent = true; su.depthWrite = false;
  su.blending = CustomBlending; su.blendEquation = AddEquation; su.blendSrc = OneFactor; su.blendDst = OneMinusSrcAlphaFactor; su.blendSrcAlpha = ZeroFactor; su.blendDstAlpha = OneFactor;  // alpha keeps how far the bed is
  su.fragmentNode = Fn(() => {
    const q = positionWorld.toVar(), d = normalize(q.sub(cameraPosition)).toVar(), qx = dFdx(q.xy).toVar(), qy = dFdy(q.xy).toVar(), top = vec4(0).toVar();
    // it ends where the ground rises over it, point by point; there it creeps up the mud by its own tension, over three millimetres
    const alti = kiyi.golde(q.xy).toVar(), dibe = max(alti.x.negate(), 0).toVar(), kenarda = exp(dibe.div(max(length(alti.yz), 0.03)).div(-0.0027)).toVar();
    If(alti.x.greaterThan(0), () => { Discard(); });
    const bul = (o: any): any => clamp(sis.nerede(o, ayna.genis), 0.003, 0.997), t = exp2(ayna.oku.sample(bul(d)).level(3).a).toVar(), derin = mix(0.3, 1, smoothstep(0, 0.2, dibe)).toVar(), soluk = hava(q.xy).toVar(), sakin = derin.mul(DURGUN).mul(mix(float(ESEN.az), ESEN.cok, soluk)).toVar();  // shallow water lies stiller
    // the short ripples: those smaller than what one look covers are no longer seen one by one; each look then leans by chance as much as they do
    const ince = mix(0.15, 1, smoothstep(0, 0.03, dibe)).mul(mix(float(INCE * INCE_AZ), INCE, soluk)).toVar(), kaplar = max(length(qx), length(qy).div(BAK)).toVar(), kalan = float(1).sub(smoothstep(-6.3, -3.1, log2(max(kaplar, 1e-4)))).toVar(), sacik = ince.mul(dalgacik.egim).mul(sqrt(float(1).sub(kalan))).toVar();
    const dayali_ = dayanan(q.xy, gecen).toVar(), dayali = dayali_.xy;
    const tane = (a: number, b: number): any => fract(fract(dot(screenCoordinate.xy.add(kareNo.mul(a)), vec2(0.06711056, 0.00583715))).mul(52.9829189).add(b)), t1 = tane(5.588238, 0).toVar(), t2 = tane(3.713151, 0.37).toVar();
    // the headlight's glass is small and far brighter than all else: whether a look from the lake meets it is reckoned, not read out of the mirrored picture
    const N = vec3(isik.yon), L = vec3(isik.lamba).sub(N.mul(0.045)).toVar(), nokta = length(dFdx(d)).toVar(), uzak = length(q.sub(cameraPosition)).toVar();
    const acikta = (H: any): any => {  // the mirrored picture before the fog says how far each of its points is
      const m = vec3(H.x, H.y, ayna.duzlem.mul(2).sub(H.z)).sub(sis.yer).toVar(), o = sis.nerede(m, ayna.genis).toVar(), y = o.mul(vec2(ayna.en, ayna.boy)).sub(0.5).toVar(), f = floor(y).toVar(), k = y.sub(f), uz = length(m).sub(0.06).toVar();
      const bak = (a: number, b: number): any => select(exp2(ayna.ham.load(ivec2(clamp(f.add(vec2(a, b)), vec2(0), vec2(ayna.en, ayna.boy).sub(1)))).a).greaterThan(uz), float(1), float(0));
      return select(max(abs(o.x.sub(0.5)), abs(o.y.sub(0.5))).lessThan(0.495), mix(mix(bak(0, 0), bak(1, 0), k.x), mix(bak(0, 1), bak(1, 1), k.x), k.y), float(1));
    };
    // a far point of the picture covers a long strip of water: several looks along it, each with its own lean
    Loop({ start: int(0), end: int(BAK), type: 'int' }, ({ i }: any) => {
      const w = q.xy.add(qy.mul(float(i).add(0.5).div(BAK).sub(0.5))), e = oku.sample(w.div(olcu.metre)).grad(qx.div(olcu.metre), qy.div(olcu.metre * BAK)).xy.mul(sakin).add(halkalar(w)).add(dalgacik.oku(w, qx, qy.div(BAK)).mul(ince)).add(alti.yz.mul(kenarda)).add(dayali).toVar();
      // where the ripples bend the mirror quickly from one point to the next, a point sees a whole patch of what it mirrors: read point by point it would draw scribbles
      const kiv = max(length(dFdx(e)), length(dFdy(e)).div(BAK)).mul(ayna.boy).div(sis.aci.y.mul(ayna.genis)).mul(t.div(t.add(uzak))), duzey = clamp(log2(max(kiv, 1e-3)).add(KIVRIK), 0, 5).mul(float(1).sub(smoothstep(1.2, 4.5, uzak))).mul(smoothstep(1, 6, t)).toVar();
      const u1 = fract(t1.add(float(i).mul(0.7548776662))).mul(0.98).add(0.01), u2 = fract(t2.add(float(i).mul(0.5698402910))).mul(2 * Math.PI);
      e.addAssign(vec2(cos(u2), sin(u2)).mul(sqrt(log(u1).mul(-2))).mul(sacik));
      const n = normalize(vec3(e.x.negate(), e.y.negate(), 1)), r = reflect(d, n), giden = vec3(w, q.z).add(normalize(vec3(r.x, r.y, max(r.z, 0.002))).mul(t));
      const fr = suyunAynasi(clamp(dot(d.negate(), n), 0, 1)).toVar();
      const u_ = sis.nerede(normalize(vec3(giden.x, giden.y, ayna.duzlem.mul(2).sub(giden.z)).sub(sis.yer)), ayna.genis).toVar(), rim = smoothstep(0.42, 0.51, max(abs(u_.x.sub(0.5)), abs(u_.y.sub(0.5))));  // what lies beside it is only known by the mean of its rim
      top.addAssign(vec4(ayna.oku.sample(clamp(u_, 0.003, 0.997)).level(max(duzey, rim.mul(5.5))).xyz.mul(fr), fr));
      const rn = dot(r, N).toVar(), s = dot(L.sub(vec3(w, q.z)), N).div(min(rn, -0.02)).toVar();
      If(rn.lessThan(-0.05).and(r.z.greaterThan(0)).and(s.greaterThan(0)), () => {
        const H = vec3(w, q.z).add(r.mul(s)).toVar(), en = uzak.add(s).mul(nokta).div(max(rn.negate(), 0.4)).toVar(), pay = float(1).sub(smoothstep(max(float(CAMI).sub(en), 0), float(CAMI).add(en), length(H.sub(L)))).toVar();
        If(pay.greaterThan(0.002), () => { top.addAssign(vec4(isik.cam(H, vec3(w, q.z)).xyz.mul(pay).mul(acikta(H)).mul(fr), 0)); });
      });
    });
    // on the rim that climbs what stands in the lake lies every slope: it gathers the light of all that is round about into one thin line, broken by the ripples
    If(dayali_.z.greaterThan(0.01), () => {
      const kirik = esen.sample(q.xy.mul(1.9)).r.sub(0.5).mul(4).add(0.62).clamp(0.1, 1).toVar();
      top.addAssign(vec4(ayna.oku.sample(bul(d)).level(3.5).xyz.mul(0.42).add(vec3(...GECE_RENK).mul(isik.gece).mul(0.012)).mul(dayali_.z).mul(kirik).mul(CIZGIDE * BAK), 0));
    });
    return top.div(BAK);
  })();
  // where no bed is to be seen any more, the lake's own dark: what little light its silt sends back
  const dip = new NodeMaterial();
  dip.fog = false; dip.lights = false;
  dip.fragmentNode = Fn(() => vec4(isik.boya({ p: vec3(positionWorld.xy, sahne.gol), n: vec3(0, 0, 1), renk: vec3(...SUT), puruz: float(1), f0: vec3(0), gok: float(1) }).xyz, isik.uzaklik(positionWorld)))();
  const duzlem = (m: NodeMaterial, z: number, ad: string): Mesh => { const o = new Mesh(new PlaneGeometry(240, 124), m); o.position.set(0, -59, z); o.frustumCulled = false; o.name = ad; o.updateMatrixWorld(); return o; };
  const yuzey = duzlem(su, sahne.gol, 'gol'), alt = duzlem(dip, -1.1, 'gol_dibi');
  yuzey.renderOrder = 10; alt.renderOrder = 6;
  return {
    yuzey, alt,
    ilerle: (t: number): void => {
      an.value = (t * 10) % olcu.an; gecen.value = t;
      DAMLA.forEach(([, , once, , her], i) => { yaslar[i]!.value = Math.max((once + t) % her, 0.04); });
    },
    /** Whether the arm still stands in the mouth. */
    kol: (var_: boolean): void => { kolVar.value = var_ ? 1 : 0; },
    /** Where the arm stood the ring of a drop runs backwards, again and again and weaker; sn: how long ago he looked back at it (NaN: he has not). */
    iceri: (sn: number): void => {
      const boy = 3.3, s = sn + 1.3, i = Math.floor(s / boy), kalan = boy - (s - i * boy);
      kolGuc.value = sn >= 0 && i < 4 ? 4.5 * 0.7 ** i * Math.min(kalan / 0.35, 1) : 0; kolYas.value = Math.max(kalan, 0.04);
    },
    hazirla: (cizer: WebGPURenderer, k = 0): void => { kareNo.value = k % 64; dalgacik.hazirla(cizer, gecen.value); cizer.setRenderTarget(hedef); ciz.render(cizer); },
  };
}
