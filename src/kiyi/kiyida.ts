// Where the lake ends: how high the ground truly lies over it, finer than its triangles, with the grain of the mud's own photograph on top. The lake's skin and the mud ask the same.
import { ClampToEdgeWrapping, DataTexture, HalfFloatType, NearestFilter, NoColorSpace, RedFormat } from 'three/webgpu';
import { Fn, If, abs, clamp, cos, float, floor, ivec2, mix, pow, sin, smoothstep, texture, uniform, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import { yigin } from './resim.ts';
import { KOK, ikili, json } from './kok.ts';

export type Parca = 'serit' | 'serit_don' | 'toprak' | 'iz' | 'iz_don';  // iz: where his own boots have been, two millimetres a point
interface Olcu { en: number; yuksek: number; kose: [number, number]; adim: number }
const TANE = 0.010, TANE_METRE = 1.30;  // metres from the lowest to the highest place of the mud's photograph; how wide it is

export async function kiyiKur(v = KOK) {
  const say = await json<Record<Parca, Olcu>>(`${v}zemin.json`);
  const adlar = ['camur_ince', 'camur_kesek', 'yaprak'];
  const al = async (ad: Parca) => {
    const s = say[ad], y = await ikili(`${v}${ad}_h.bin`);
    const t = new DataTexture(new Uint16Array(y), s.en, s.yuksek, RedFormat, HalfFloatType);
    t.minFilter = t.magFilter = NearestFilter; t.wrapS = t.wrapT = ClampToEdgeWrapping; t.colorSpace = NoColorSpace; t.unpackAlignment = 1; t.needsUpdate = true;  // read by its points, so that it needs no sampler
    return { s, oku: texture(t) };
  };
  const [serit, serit_don, toprak, iz, iz_don, bicimler] = await Promise.all([al('serit'), al('serit_don'), al('toprak'), al('iz'), al('iz_don'), yigin(v, adlar.map((a) => `${a}_bicim.png`), false, adlar.map((a) => `${a}_mat.jpg`), true)]);  // whether a pebble stands out of its film of water is a matter of a tenth of a millimetre
  const hepsi = { serit, serit_don, toprak, iz, iz_don }, bicimOku = texture(bicimler), hal = uniform(0), zaman = uniform(0);
  /** How high the ground lies over the lake there, metres, and how it rises along x and along y. */
  const yuk = (ad: Parca, at: any): any => {
    const { s, oku } = hepsi[ad], q = at.sub(vec2(...s.kose)).div(s.adim).toVar(), i = clamp(floor(q), vec2(0), vec2(s.en - 2, s.yuksek - 2)).toVar(), f = clamp(q.sub(i), 0, 1).toVar();
    const o = (x: number, y: number): any => (oku as any).load(ivec2(i.add(vec2(x, y)))).r.toVar(), a = o(0, 0), b = o(1, 0), c = o(0, 1), d = o(1, 1);
    return vec3(mix(mix(a, b, f.x), mix(c, d, f.x), f.y), mix(b.sub(a), d.sub(c), f.y).div(s.adim), mix(c.sub(a), d.sub(b), f.x).div(s.adim));
  };
  /** How free the look is that a still pool throws back, before the bank itself stands in it: 1 all free, 0 none; and where it meets the bank. `v`: the way the eye looks, `z`: how high over the lake the water stands. */
  const kiyisinda = (ad: Parca, at: any, z: any, v: any, atis: any): any => {
    const ort = float(0).toVar(), nerede = vec2(at).toVar(), adim = float(0).toVar();
    for (let i = 0; i < 9; i++) {
      adim.assign(pow(float(i).add(atis).div(9), 1.7).mul(0.19).add(0.002));
      const q = at.add(v.xy.mul(adim)).toVar(), o = smoothstep(0, 0.0035, yuk(ad, q).x.sub(z).add(v.z.mul(adim))).toVar();
      If(o.greaterThan(ort), () => { If(ort.lessThan(0.5), () => { nerede.assign(q); }); ort.assign(o); });
    }
    return vec3(float(1).sub(ort), nerede);
  };
  // the grain of the mud that is finer than the points of the ground: what is left when its photograph is softened by three steps
  const tane = (at: any): any => { const uv_ = vec2(at.y.negate(), at.x).div(TANE_METRE), k = (b: number): any => (bicimOku.sample(uv_) as any).depth(0).bias(b).z; return k(0).sub(k(3)).mul(TANE); };
  /** The lake breathes: its edge comes and goes by half a millimetre. */
  const soluk = (at: any): any => sin(zaman.mul(1.9).add(at.x.mul(2.3)).add(at.y.mul(1.1))).mul(0.00032).add(cos(zaman.mul(1.13).sub(at.x.mul(4.1)).add(at.y.mul(3.3))).mul(0.00026));
  /** Where the lake's small waves lap at the mud they have worn its grain off. */
  const yipranmis = (h: any): any => smoothstep(0.002, 0.018, abs(h)).mul(0.72).add(0.28);
  /** The same with the grain, over the water as it stands at this moment; the fourth number is the grain alone. */
  const tam = (ad: Parca, at: any): any => { const h = yuk(ad, at).toVar(), g = tane(at).mul(yipranmis(h.x)).toVar(); return vec4(h.x.add(g).sub(soluk(at)), h.yz, g); };
  /** For the lake's skin: the ground under it, whichever part of the shore lies there; -1 where nothing is known. */
  const golde = (at: any): any => {
    const out = vec3(-1, 0, 0).toVar(), S = say.serit, T = say.toprak;
    const icinde = (s: Olcu, pay: number): any => at.x.greaterThan(s.kose[0] + pay).and(at.x.lessThan(s.kose[0] + (s.en - 1) * s.adim - pay)).and(at.y.greaterThan(s.kose[1] + pay)).and(at.y.lessThan(s.kose[1] + (s.yuksek - 1) * s.adim));
    If(icinde(S, 0.01), () => { If(hal.greaterThan(0.5), () => { out.assign(yuk('serit_don', at)); }).Else(() => { out.assign(yuk('serit', at)); }); }).ElseIf(icinde(T, 0.03), () => { out.assign(yuk('toprak', at)); });
    const g = tane(at).toVar();  // looked up outside of every condition: its softness follows the picture
    If(abs(out.x).lessThan(0.03), () => { out.x.addAssign(g.mul(yipranmis(out.x)).sub(soluk(at))); });
    return out;
  };
  return { yuk, tam, kiyisinda, golde: (at: any): any => (Fn(() => golde(at)) as any)(), bicimler, hal, zaman, sinir: float(3.0) };
}
