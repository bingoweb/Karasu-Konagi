// Many pictures into one: every picture is taken a part of a point aside, and what the last ones have seen is moved to where it is seen now. So a picture drawn smaller
// than it is shown becomes sharp, twigs and reeds do not flicker, and the grain of the fog is gone.
import { NearestFilter, Vector2, type Texture, type WebGPURenderer } from 'three/webgpu';
import { If, clamp, dot, exp, exp2, float, floor, ivec2, max, min, mix, screenCoordinate, screenUV, sqrt, texture, uniform, vec2, vec3, vec4 } from './tsl.ts';
import { hedefKur, tam, tamIki } from './film.ts';

const halton = (i: number, b: number): number => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
const KAC = 16;  // so many places within a point

export function taaKur(kaynak: Texture, w: number, h: number, en: number, boy: number, once: (u: any, t: any) => any) {
  const hedef = [0, 1].map(() => hedefKur(en, boy)), onceki = texture(hedef[1]!.texture), simdi = texture(kaynak);
  const kay = uniform(new Vector2()), yeni = uniform(1), guc = uniform(1);  // how far aside this picture was taken, in points of its own; whether there is no picture before it; how bright the eye takes it
  const boyut = uniform(new Vector2(w, h)), kabaca = (w_: number): number => -2.3 * Math.min(Math.max(1, en / w_), 1.6), keskin = uniform(kabaca(w)), cikis = vec2(en, boy);  // how many points the drawn picture has; how near one of them must be to tell
  // weighed by how bright the eye sees it, one very bright point does not flicker through all the others
  const bas = (c: any): any => c.div(float(1).add(dot(c, vec3(0.3, 0.6, 0.1)).mul(guc))), ac = (c: any): any => c.div(max(float(1).sub(dot(c, vec3(0.3, 0.6, 0.1)).mul(guc)), 1e-3));
  const ycc = (c: any): any => vec3(dot(c, vec3(0.25, 0.5, 0.25)), dot(c, vec3(0.5, 0, -0.5)), dot(c, vec3(-0.25, 0.5, -0.25))), rgb = (c: any): any => vec3(c.x.add(c.y).sub(c.z), c.x.add(c.z), c.x.sub(c.y).sub(c.z));
  // between which colours what lies about a point of the drawn picture keeps, and how near the nearest of it is (an edge moves with what stands before): the same for all points of the window that fall on it, so it is reckoned once
  const cevre = hedefKur(w, h, { count: 2, minFilter: NearestFilter, magFilter: NearestFilter }), alt = texture(cevre.textures[0]!), ust = texture(cevre.textures[1]!), al4 = (at: any): any => (simdi as any).load(ivec2(clamp(at, vec2(0), boyut.sub(1))));
  const cevreCiz = tamIki((ikinci) => {
    const at = floor(screenCoordinate.xy).toVar(), m1 = vec3(0).toVar(), m2 = vec3(0).toVar(), lo = vec3(1e4).toVar(), hi = vec3(-1e4).toVar(), yakin = float(99).toVar();
    for (const x of [-1, 0, 1]) for (const y of [-1, 0, 1]) {
      const s = al4(at.add(vec2(x, y))).toVar(), c = ycc(bas(max(s.xyz, 0))).toVar();
      m1.addAssign(c); m2.addAssign(c.mul(c)); lo.assign(min(lo, c)); hi.assign(max(hi, c)); yakin.assign(min(yakin, s.a));
    }
    const ort = m1.div(9).toVar(), yay = sqrt(max(m2.div(9).sub(ort.mul(ort)), 0)).toVar();
    ikinci.assign(vec4(min(hi, ort.add(yay.mul(1.25))), 1));
    return vec4(max(lo, ort.sub(yay.mul(1.25))), yakin);
  });
  const ciz = tam(() => {
    const yer = screenUV.mul(boyut).toVar(), A = (alt as any).load(ivec2(yer)).toVar(), yakin = A.a;
    // the four points one has looked at that lie round it, by how near each of them is
    const k0 = yer.add(kay).sub(0.5).toVar(), i0 = floor(k0).toVar(), f0 = k0.sub(i0).toVar(), f1 = float(1).sub(f0), a0_ = exp(f0.mul(f0).mul(keskin)).toVar(), a1_ = exp(f1.mul(f1).mul(keskin)).toVar(), kendi = max(a0_.x, a1_.x).mul(max(a0_.y, a1_.y)), top = vec3(0).toVar();
    for (const [x, y, a] of [[0, 0, a0_.x.mul(a0_.y)], [1, 0, a1_.x.mul(a0_.y)], [0, 1, a0_.x.mul(a1_.y)], [1, 1, a1_.x.mul(a1_.y)]] as const) top.addAssign(ycc(bas(max(al4(i0.add(vec2(x, y))).xyz, 0))).mul(a));
    const bu = top.div(a0_.x.add(a1_.x).mul(a0_.y.add(a1_.y))).toVar(), u = once(screenUV, exp2(yakin)).toVar(), icinde = u.x.greaterThan(0).and(u.x.lessThan(1)).and(u.y.greaterThan(0)).and(u.y.lessThan(1)).and(yeni.lessThan(0.5));
    const sonuc = bu.toVar();
    If(icinde, () => {
      // Catmull and Rom, in five looks: moved a little, the picture stays as sharp as it was
      const p = u.mul(cikis).sub(0.5).toVar(), i = floor(p).toVar(), s = p.sub(i).toVar();
      const w0 = s.mul(s.mul(float(1).sub(s.mul(0.5))).sub(0.5)), w1 = s.mul(s).mul(s.mul(1.5).sub(2.5)).add(1), w3 = s.mul(s).mul(s.mul(0.5).sub(0.5)), w2 = float(1).sub(w0).sub(w1).sub(w3), w12 = w1.add(w2);
      const a0 = i.sub(0.5).div(cikis), a12 = i.add(0.5).add(w2.div(w12)).div(cikis), a3 = i.add(2.5).div(cikis), al = (x: any, y: any, k: any): any => vec4(onceki.sample(vec2(x, y)).level(0).xyz, 1).mul(k);
      const bes = al(a12.x, a0.y, w12.x.mul(w0.y)).add(al(a0.x, a12.y, w0.x.mul(w12.y))).add(al(a12.x, a12.y, w12.x.mul(w12.y))).add(al(a3.x, a12.y, w3.x.mul(w12.y))).add(al(a12.x, a3.y, w12.x.mul(w3.y))).toVar();
      const eski = ycc(bas(max(bes.xyz.div(bes.w), 0))).toVar(), tutulan = clamp(eski, A.xyz, (ust as any).load(ivec2(yer)).xyz).toVar();  // the past may not be anything that is not to be seen about here now
      sonuc.assign(mix(tutulan, bu, kendi.mul(0.12).add(0.012)));
    });
    return vec4(ac(rgb(sonuc)), yakin);
  });
  let sira = 0;
  return {
    /** How far aside the k-th picture is to be taken, in points of the drawn picture. */
    kayma: (k: number): [number, number] => [halton((k % KAC) + 1, 2) - 0.5, halton((k % KAC) + 1, 3) - 0.5],
    ciz: (cizer: WebGPURenderer, k: number, aside: [number, number], parlak: number): Texture => {
      kay.value.set(...aside); yeni.value = k === 0 ? 1 : 0; guc.value = parlak; onceki.value = hedef[1 - sira]!.texture;
      cizer.setRenderTarget(cevre); cevreCiz.render(cizer);
      const h_ = hedef[sira]!; cizer.setRenderTarget(h_); ciz.render(cizer); sira = 1 - sira;
      return h_.texture;
    },
    /** The drawn picture has so many points from now on. */
    olcekle: (w_: number, h_: number): void => { boyut.value.set(w_, h_); cevre.setSize(w_, h_); keskin.value = kabaca(w_); },
    hedef,
  };
}
