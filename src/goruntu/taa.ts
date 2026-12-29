// Many pictures into one: every picture is taken a part of a point aside, and what the last ones have seen is moved to where it is seen now. So a picture drawn smaller
// than it is shown becomes sharp, twigs and reeds do not flicker, and the grain of the fog is gone.
import { Vector2, type Texture, type WebGPURenderer } from 'three/webgpu';
import { If, clamp, dot, exp, exp2, float, floor, max, min, mix, screenUV, sqrt, texture, uniform, vec2, vec3, vec4 } from './tsl.ts';
import { hedefKur, tam } from './film.ts';

const halton = (i: number, b: number): number => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
const KAC = 16;  // so many places within a point

export function taaKur(kaynak: Texture, w: number, h: number, en: number, boy: number, once: (u: any, t: any) => any) {
  const hedef = [0, 1].map(() => hedefKur(en, boy)), onceki = texture(hedef[1]!.texture), simdi = texture(kaynak);
  const kay = uniform(new Vector2()), yeni = uniform(1), guc = uniform(1);  // how far aside this picture was taken, in points of its own; whether there is no picture before it; how bright the eye takes it
  const boyut = uniform(new Vector2(w, h)), kabaca = (w_: number): number => -2.3 * Math.min(Math.max(1, en / w_), 1.6), keskin = uniform(kabaca(w)), cikis = vec2(en, boy);  // how many points the drawn picture has; how near one of them must be to tell
  // weighed by how bright the eye sees it, one very bright point does not flicker through all the others
  const bas = (c: any): any => c.div(float(1).add(dot(c, vec3(0.3, 0.6, 0.1)).mul(guc))), ac = (c: any): any => c.div(max(float(1).sub(dot(c, vec3(0.3, 0.6, 0.1)).mul(guc)), 1e-3));
  const ycc = (c: any): any => vec3(dot(c, vec3(0.25, 0.5, 0.25)), dot(c, vec3(0.5, 0, -0.5)), dot(c, vec3(-0.25, 0.5, -0.25))), rgb = (c: any): any => vec3(c.x.add(c.y).sub(c.z), c.x.add(c.z), c.x.sub(c.y).sub(c.z));
  const ciz = tam(() => {
    const yer = screenUV.mul(boyut).toVar(), orta = floor(yer).toVar();
    const top = vec3(0).toVar(), ag = float(0).toVar(), m1 = vec3(0).toVar(), m2 = vec3(0).toVar(), lo = vec3(1e4).toVar(), hi = vec3(-1e4).toVar(), yakin = float(99).toVar(), kendi = float(0).toVar();
    for (const x of [-1, 0, 1]) for (const y of [-1, 0, 1]) {
      const at = orta.add(vec2(x + 0.5, y + 0.5)), s = simdi.sample(at.div(boyut)).level(0).toVar(), c = ycc(bas(max(s.xyz, 0))).toVar(), uzak = at.sub(kay).sub(yer).toVar(), a = exp(dot(uzak, uzak).mul(keskin)).toVar();
      top.addAssign(c.mul(a)); ag.addAssign(a); kendi.assign(max(kendi, a));
      m1.addAssign(c); m2.addAssign(c.mul(c)); lo.assign(min(lo, c)); hi.assign(max(hi, c));
      yakin.assign(min(yakin, s.a));  // the nearest thing about: an edge moves with what stands before
    }
    const bu = top.div(ag).toVar(), u = once(screenUV, exp2(yakin)).toVar(), icinde = u.x.greaterThan(0).and(u.x.lessThan(1)).and(u.y.greaterThan(0)).and(u.y.lessThan(1)).and(yeni.lessThan(0.5));
    const sonuc = bu.toVar();
    If(icinde, () => {
      // Catmull and Rom, in five looks: moved a little, the picture stays as sharp as it was
      const p = u.mul(cikis).sub(0.5).toVar(), i = floor(p).toVar(), s = p.sub(i).toVar();
      const w0 = s.mul(s.mul(float(1).sub(s.mul(0.5))).sub(0.5)), w1 = s.mul(s).mul(s.mul(1.5).sub(2.5)).add(1), w3 = s.mul(s).mul(s.mul(0.5).sub(0.5)), w2 = float(1).sub(w0).sub(w1).sub(w3), w12 = w1.add(w2);
      const a0 = i.sub(0.5).div(cikis), a12 = i.add(0.5).add(w2.div(w12)).div(cikis), a3 = i.add(2.5).div(cikis), al = (x: any, y: any, k: any): any => vec4(onceki.sample(vec2(x, y)).level(0).xyz, 1).mul(k);
      const bes = al(a12.x, a0.y, w12.x.mul(w0.y)).add(al(a0.x, a12.y, w0.x.mul(w12.y))).add(al(a12.x, a12.y, w12.x.mul(w12.y))).add(al(a3.x, a12.y, w3.x.mul(w12.y))).add(al(a12.x, a3.y, w12.x.mul(w3.y))).toVar();
      const eski = ycc(bas(max(bes.xyz.div(bes.w), 0))).toVar(), ort = m1.div(9).toVar(), yay = sqrt(max(m2.div(9).sub(ort.mul(ort)), 0)).toVar();
      // the past may not be anything that is not to be seen about here now
      const a = max(lo, ort.sub(yay.mul(1.25))), b = min(hi, ort.add(yay.mul(1.25)));
      const tutulan = clamp(eski, a, b).toVar();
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
      const h_ = hedef[sira]!; cizer.setRenderTarget(h_); ciz.render(cizer); sira = 1 - sira;
      return h_.texture;
    },
    /** The drawn picture has so many points from now on. */
    olcekle: (w_: number, h_: number): void => { boyut.value.set(w_, h_); keskin.value = kabaca(w_); },
    hedef,
  };
}
