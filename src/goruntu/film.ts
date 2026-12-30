// The lens and the film: what is very bright lies as a veil over the glass; Blender's own AgX as a table; then the grade of blender/arac/film.py.
import { ClampToEdgeWrapping, Data3DTexture, DataUtils, HalfFloatType, LinearFilter, LinearMipmapLinearFilter, NearestFilter, NoColorSpace, NodeMaterial, QuadMesh, RenderTarget, RGBAFormat, Vector3, type Texture, type WebGPURenderer } from 'three/webgpu';
import { Fn, abs, clamp, dot, exp, exp2, float, floor, fract, log2, max, min, mix, outputStruct, pow, property, screenCoordinate, screenUV, sin, smoothstep, texture, texture3D, tekil, vec2, vec3, vec4 } from './tsl.ts';
import { sayi } from './deneme.ts';
import { seyrekKur } from './sira.ts';

interface Atilir { dispose: () => void }
let toplanan: Atilir[] | null = null;
const yaz = <T extends Atilir>(x: T): T => { toplanan?.push(x); return x; };
/** Makes something out of targets, tables and passes, and keeps count of them: with it comes what lets go of them all. */
export function topla<T>(kur: () => T): [T, () => void] {
  const disaridaki = toplanan, hepsi: Atilir[] = [];
  toplanan = hepsi;
  try { return [kur(), (): void => { for (const x of hepsi.splice(0)) x.dispose(); }]; } finally { toplanan = disaridaki; }
}

/** A picture reckoned point by point. */
export const tam = (f: () => any): QuadMesh => { const m = yaz(new NodeMaterial()); m.fragmentNode = Fn(f)(); m.depthTest = m.depthWrite = false; return new QuadMesh(m); };
/** The same for a picture of two sheets: what f gives back goes on the first, what it writes into `ikinci` on the second. */
export const tamIki = (f: (ikinci: any) => any): QuadMesh => {
  const m = yaz(new NodeMaterial()), ikinci = property('vec4', 'ikinciYaprak');
  m.fragmentNode = outputStruct(Fn(() => f(ikinci))(), ikinci); m.depthTest = m.depthWrite = false;
  return new QuadMesh(m);
};
export const hedefKur = (w: number, h: number, ek = {}): RenderTarget => yaz(new RenderTarget(w, h, { type: HalfFloatType, format: RGBAFormat, minFilter: LinearFilter, magFilter: LinearFilter, depthBuffer: false, ...ek }));

const SICAK = sayi('sicak', 1.10), SOGUK = sayi('soguk', 0.55), DIP = sayi('dip', 0.016), USTTE = sayi('yerelust', 0.36), ALTTA = sayi('yerelalt', 0.40), KESKINLIK = sayi('keskinlik', 0.8);  // how full the colours of the warm light and of the night are; how much of the darkest is let go to black
export function filmKur(cizer: WebGPURenderer, en: number, boy: number, isik: Texture, renkVeri: ArrayBuffer, poz: any, perde: any = float(0.6)) {
  const isikOku = texture(isik), isikOku2 = isikOku;
  // the veil, the glow and the exposure are soft and slow: they are gathered for every second or third picture, and looked up where that one showed what stands here now
  const kayan = [tekil(new Vector3(1, 0, 0)), tekil(new Vector3(0, 1, 0)), tekil(new Vector3(0, 0, 1))] as const, buYer = vec3(screenUV.x.mul(2).sub(1), float(1).sub(screenUV.y.mul(2)), 1), oYer = vec2(dot(kayan[0], buYer), dot(kayan[1], buYer).negate()).div(max(dot(kayan[2], buYer), 0.05)).mul(0.5).add(0.5);

  // the lens: a veil of all that is very bright, falling with the square of the angle (kiyi.py, lens)
  // a power of two broad and high: halving any other size weighs what stands in the middle many times over, and the veil would jump as the lamp moves through the picture
  const PEN = 1024, PBOY = 512, parHedef = hedefKur(PEN, PBOY, { minFilter: LinearMipmapLinearFilter, generateMipmaps: true });
  const parCiz = tam(() => { let t: any = vec3(0); for (const x of [-0.25, 0.25]) for (const y of [-0.25, 0.25]) t = t.add(max(isikOku.sample(screenUV.add(vec2(x / PEN, y / PBOY))).level(0).xyz.sub(3), 0)); return vec4(t.mul(0.25), 1); }), parOku = texture(parHedef.texture), HALE = perde.div(754);

  // the eye and a careful print hold a glowing wall of fog and the dark mud before it at once: each place gets an exposure of its own, by how bright it is round about on its own side of an edge
  const YEN = 128, YBOY = 64, enyakin = { minFilter: NearestFilter, magFilter: NearestFilter }, yerHedef = hedefKur(YEN, YBOY, enyakin), yayHedef = hedefKur(YEN, YBOY, enyakin), yerOku = texture(yerHedef.texture), yayOku = texture(yayHedef.texture);
  const kacDurak = (c: any): any => log2(max(dot(c, vec3(0.2126, 0.7152, 0.0722)).mul(pow(float(2), poz)), 1 / 2048));
  const yerCiz = tam(() => { let t: any = float(0); for (const x of [-0.375, -0.125, 0.125, 0.375]) for (const y of [-0.375, -0.125, 0.125, 0.375]) t = t.add(kacDurak(isikOku.sample(screenUV.add(vec2(x / YEN, y / YBOY))).level(0).xyz)); return vec4(t.div(16), 0, 0, 1); });
  const yayCiz = tam(() => {
    const m = yerOku.sample(screenUV).x.toVar(); let t: any = float(0), w: any = float(0);
    for (let i = -4; i <= 4; i++) for (let j = -4; j <= 4; j++) { const l = yerOku.sample(screenUV.add(vec2(i / YEN, j / YBOY))).x.toVar(), d = l.sub(m), k = exp(d.mul(d).div(-3.4)).mul(Math.exp(-(i * i + j * j) / 13.5)).toVar(); t = t.add(l.mul(k)); w = w.add(k); }
    return vec4(t.div(w), 0, 0, 1);
  });
  // how bright it is round about, as light of each strength would find it: one small sheet for every step of KADEME stops from the darkest on, so that a point of the window needs only two looks
  const KADEME = 0.75, KADEMELER = 24, YANA = 6, ALTTAN = -11, destek = hedefKur(YEN * YANA, YBOY * KADEMELER / YANA), destekOku = texture(destek.texture), destekCiz = tam(() => {
    const at = floor(screenCoordinate.xy).toVar(), kutu = floor(at.div(vec2(YEN, YBOY))).toVar(), g0 = at.sub(kutu.mul(vec2(YEN, YBOY))).toVar(), lp = kutu.y.mul(YANA).add(kutu.x).mul(KADEME).add(ALTTAN).toVar(); let t: any = float(0), w: any = float(0);
    for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) { const l = yayOku.sample(g0.add(vec2(i + 0.5, j + 0.5)).div(vec2(YEN, YBOY))).x.toVar(), d = l.sub(lp), k = exp(d.mul(d).div(-5)).add(0.03).mul(Math.exp((i * i + j * j) / -1.15)).toVar(); t = t.add(l.mul(k)); w = w.add(k); }
    return vec4(t.div(w), 0, 0, 1);
  });
  const yerel = (ham: any): any => {
    const k = clamp(kacDurak(ham).sub(ALTTAN).div(KADEME), 0, KADEMELER - 1.001).toVar(), k0 = floor(k).toVar(), yeri = clamp(oYer.mul(vec2(YEN, YBOY)), vec2(0.5), vec2(YEN - 0.5, YBOY - 0.5)).toVar();
    const al = (n: any): any => { const y = floor(n.div(YANA).add(1e-3)); return destekOku.sample(yeri.add(vec2(n.sub(y.mul(YANA)).mul(YEN), y.mul(YBOY))).div(vec2(YEN * YANA, YBOY * KADEMELER / YANA))).level(0).x; };
    const b = mix(al(k0), al(k0.add(1)), k.sub(k0)).toVar();
    return exp2(clamp(max(float(-2.9).sub(b), 0).mul(ALTTA).sub(max(b.sub(-1.9), 0).mul(USTTE)), -1.5, 1.2));
  };

  const N = 48, LO = -12.47393, HI = 4.026069, onalti = new Uint16Array(renkVeri), yarim = new Uint16Array(onalti.length);
  for (let i = 0; i < onalti.length; i++) yarim[i] = DataUtils.toHalfFloat(onalti[i]! / 65535);
  const tablo = yaz(new Data3DTexture(yarim, N, N, N));
  tablo.format = RGBAFormat; tablo.type = HalfFloatType; tablo.minFilter = tablo.magFilter = LinearFilter; tablo.wrapS = tablo.wrapT = tablo.wrapR = ClampToEdgeWrapping; tablo.colorSpace = NoColorSpace; tablo.needsUpdate = true;
  const tabloOku = texture3D(tablo);
  const agx = (c: any): any => tabloOku.sample(clamp(log2(max(c, 1e-9).div(0.18)).sub(LO).div(HI - LO), 0, 1).mul((N - 1) / N).add(0.5 / N)).level(0).xyz;

  // what is bright bleeds warm into the film round it, close by and far about
  const kucuk = (bol: number): RenderTarget => hedefKur(Math.round(en / bol), Math.round(boy / bol));
  const ortala = (oku: any, w: number, h: number): any => { let t: any = vec3(0); for (const x of [-1, 1]) for (const y of [-1, 1]) t = t.add(oku.sample(screenUV.add(vec2(x / w, y / h))).level(0).xyz.mul(0.25)); return t; };
  // the veil is nowhere finer than the sheet it is gathered from: it is gathered once for a coarse picture, not for every point of the window
  const perdeHedef = hedefKur(PEN / 2, PBOY / 2), perdeOku = texture(perdeHedef.texture), perdeCiz = tam(() => {
    let t: any = vec3(0);
    for (let k = 0; k < 8; k++) {
      const duzey = Math.log2(0.0016 * 2 ** k * PEN / 0.41), adim = 0.35 * 2 ** duzey / PEN;
      for (const [a, b] of [[1, 0.4], [-0.4, 1], [-1, -0.4], [0.4, -1]] as const) t = t.add(parOku.sample(screenUV.add(vec2(a * adim, b * adim * en / boy))).level(Math.max(duzey, 0)).xyz);
    }
    return vec4(t.mul(HALE.div(4)), 1);
  });
  const isler: [QuadMesh, RenderTarget][] = [[parCiz, parHedef], [perdeCiz, perdeHedef], [yerCiz, yerHedef], [yayCiz, yayHedef], [destekCiz, destek]];
  const sicak = (kaynak: any, w: number, h: number, bol: number, sapma: number, isle: (c: any) => any): [any, RenderTarget] => {
    const [ilk, yatay, dikey] = [kucuk(bol), kucuk(bol), kucuk(bol)] as const, n = Math.ceil(2.5 * sapma), pay = Array.from({ length: 2 * n + 1 }, (_, i) => Math.exp(-((i - n) ** 2) / (2 * sapma ** 2))), hepsi = pay.reduce((a, b) => a + b);
    const yay = (hedef: RenderTarget, x: number, y: number) => { const oku = texture(hedef.texture); return tam(() => { let t: any = vec3(0); pay.forEach((p, i) => { t = t.add(oku.sample(screenUV.add(vec2((i - n) * x / hedef.width, (i - n) * y / hedef.height))).level(0).xyz.mul(p / hepsi)); }); return vec4(t, 1); }); };
    isler.push([tam(() => vec4(isle(ortala(kaynak, w, h)), 1)), ilk], [yay(ilk, 1, 0), yatay], [yay(yatay, 0, 1), dikey]);
    return [texture(dikey.texture), ilk];
  };
  const [yakinSicak, yakinHam] = sicak(isikOku, en, boy, 4, en / 220 / 4, (c) => { const g = agx(c.mul(pow(float(2), poz))).toVar(); return vec3(clamp(max(g.x, max(g.y, g.z)).sub(0.42).div(0.5), 0, 1)); });
  const [uzakSicak] = sicak(texture(yakinHam.texture), en / 4, boy / 4, 16, en / 45 / 16, (c) => c);

  const kareNo = tekil(0), rasgele = (p: any): any => fract(sin(dot(p, vec2(12.9898, 78.233)).add(kareNo.mul(3.17))).mul(43758.5453));
  const film = (x_: any): any => {
    let x = x_.add(yakinSicak.sample(oYer).level(0).xyz.mul(vec3(0.125, 0.085, 0.035))).add(uzakSicak.sample(oYer).level(0).xyz.mul(vec3(0.080, 0.075, 0.055)));
    const gri = dot(x, vec3(0.3, 0.6, 0.1));
    x = clamp(x.add(vec3(-0.006, 0, 0.008).mul(float(1).sub(clamp(gri.mul(3.2), 0, 1)))), 0, 1);
    x = x.mul(0.59).add(x.mul(x).mul(vec3(3).sub(x.mul(2))).mul(0.45));
    x = max(mix(vec3(dot(x, vec3(0.2126, 0.7152, 0.0722))), x, mix(float(SOGUK), mix(float(SICAK), float(0.92), smoothstep(0.55, 0.92, x.x.sub(x.z).div(max(x.x, 0.02)))), smoothstep(-0.04, 0.10, x.x.sub(x.z)))).sub(DIP), 0).div(1 - DIP);
    const p = screenCoordinate.xy, tane = rasgele(p).add(rasgele(p.add(17.3))).add(rasgele(p.add(41.7))).sub(1.5).mul(2);
    return clamp(x.add(tane.mul(0.011).mul(float(1).sub(clamp(gri, 0, 1).mul(0.6)))), 0, 1);
  };
  // what the pass that carries pictures over in time has softened is taken back, point against its four neighbours, never past the brightest or darkest of them (AMD's robust sharpening); reckoned as bright as the eye takes it
  const e_ = pow(float(2), poz), en_ = (c: any): any => max(c.x, max(c.y, c.z)), bas = (c: any): any => c.mul(e_).div(float(1).add(en_(c).mul(e_))), ac = (c: any): any => c.div(max(float(1).sub(en_(c)), 1e-3)).div(e_);
  const keskin = (): any => {
    const al = (x: number, y: number): any => bas(max(isikOku.sample(screenUV.add(vec2(x / en, y / boy))).level(0).xyz, 0)).toVar(), c = al(0, 0), b = al(0, -1), d = al(-1, 0), f = al(1, 0), h = al(0, 1);
    const az = min(min(b, d), min(f, h)).toVar(), cok = max(max(b, d), max(f, h)).toVar(), a1 = min(az, c).div(max(cok.mul(4), 1e-4)), a2 = float(1).sub(max(cok, c)).div(min(az.mul(4).sub(4), -1e-4)), pay = max(a1.negate(), a2);
    const l = (q: any): any => dot(q, vec3(0.3, 0.6, 0.1)), dal = max(l(cok), l(c)).sub(min(l(az), l(c))), pus = clamp(abs(l(b.add(d).add(f).add(h)).mul(0.25).sub(l(c))).div(max(dal, 1e-4)), 0, 1).mul(-0.5).add(1);  // a single speck is not made louder
    const k = max(float(-0.1875), min(max(pay.x, max(pay.y, pay.z)), 0)).mul(KESKINLIK).mul(pus).toVar();
    return ac(clamp(b.add(d).add(f).add(h).mul(k).add(c).div(k.mul(4).add(1)), 0, 0.9995));
  };
  const sonCiz = tam(() => {
    const L = (KESKINLIK > 0 ? keskin() : max(isikOku.sample(screenUV).level(0).xyz, 0)).add(perdeOku.sample(oYer).level(0).xyz);
    const u = screenUV.mul(2).sub(1), kose = pow(float(1).sub(pow(clamp(u.x.mul(u.x).add(u.y.mul(u.y).mul(0.8)).div(1.8), 0, 1), 1.4).mul(0.42)), 2.0);  // the lens lets less light into the corners
    return vec4(film(agx(L.mul(pow(float(2), poz)).mul(kose).mul(yerel(max(isikOku.sample(screenUV).level(0).xyz, 0))))), 1);
  });
  const o = { sag: new Vector3(), yukari: new Vector3(), arka: new Vector3(), aci: new Vector3() }, seyrek = seyrekKur();  // how he stood when they were gathered
  /** simdi: how he looks now; yuklu: this picture has other work to do already; hemen: nothing of what was gathered holds any more. */
  return (k: number, isik_: Texture, simdi: Record<'sag' | 'yukari' | 'arka' | 'aci', { value: any }>, yuklu = false, hemen = false): void => {
    kareNo.value = k % 97; isikOku.value = isik_; isikOku2.value = isik_;
    if (seyrek(yuklu, hemen)) {
      for (const [is, hedef] of isler) { cizer.setRenderTarget(hedef); is.render(cizer); }
      for (const a of ['sag', 'yukari', 'arka', 'aci'] as const) o[a].copy(simdi[a].value as Vector3);
    }
    const { sag, yukari, arka, aci } = simdi;
    for (const [i, b, pay] of [[0, o.sag, 1 / o.aci.x], [1, o.yukari, 1 / o.aci.y], [2, o.arka, -1]] as const) kayan[i].value.set(b.dot(sag.value) * aci.value.x, b.dot(yukari.value) * aci.value.y, -b.dot(arka.value)).multiplyScalar(pay);
    cizer.setRenderTarget(null); sonCiz.render(cizer);
  };
}
