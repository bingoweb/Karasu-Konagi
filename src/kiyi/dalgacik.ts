// The finest ripples of the lake, too short for the recording of the long ones: a square of real water, measured by the light it polarises (su_ince/dalgacik.py), taken apart into its waves.
// Each of them runs as the physics of water lets it, by its weight and its skin; once a picture they are put together again.
import { HalfFloatType, LinearFilter, LinearMipmapLinearFilter, RenderTarget, RepeatWrapping, RGBAFormat, StorageBufferAttribute, type WebGPURenderer } from 'three/webgpu';
import { Fn, cos, float, floor, instanceIndex, screenUV, sin, storage, texture, uint, uniform, vec2, vec4 } from '../goruntu/tsl.ts';
import { tam } from '../goruntu/film.ts';
import { KOK, ikili, json } from './kok.ts';

const AGIRLIK = 9.81, DERI = 7.28e-5;  // the pull of the earth, and that of the water's skin by its density

export async function dalgacikKur(gider: readonly [number, number]) {
  const olcu = await json(`${KOK}sis/dalgacik.json`) as { n: number; metre: number; encok: number; tepe: number; yon: number; dongu: number; egim: [number, number] };
  const pay = new Int16Array(await ikili(`${KOK}sis/dalgacik.bin`));
  const N = olcu.n, M = olcu.encok, k = 2 * Math.PI / olcu.metre, T = olcu.dongu, yon = olcu.yon * Math.PI / 180, bas = new Float32Array(N * N * 4);
  for (let x = -M; x <= M; x++) for (let y = 0; y <= M; y++) {
    if (!x && !y) continue;
    const at = ((x + M) * (M + 1) + y) * 2, re = pay[at]! / 32767 * olcu.tepe, im = pay[at + 1]! / 32767 * olcu.tepe;
    if (!re && !im) continue;
    for (const s of [1, -1]) {  // a wave and its mirror make one real wave
      const kx = k * s * x, ky = k * s * y, K = Math.hypot(kx, ky), om = Math.round(Math.sqrt(AGIRLIK * K + DERI * K ** 3) * T / (2 * Math.PI)) * 2 * Math.PI / T;
      bas.set([-ky * re - kx * s * im, kx * re - ky * s * im, kx * Math.cos(yon) + ky * Math.sin(yon) > 0 ? om : -om, 0], (((s * y) % N + N) % N * N + ((s * x) % N + N) % N) * 4);
    }
  }
  const dalga = storage(new StorageBufferAttribute(bas, 4), 'vec4', N * N), ikiyuz = [0, 1].map(() => new StorageBufferAttribute(new Float32Array(N * N * 2), 2)), yaz = ikiyuz.map((b) => storage(b, 'vec2', N * N)), an = uniform(0);
  const carp = (u: any, w: any): any => vec2(u.x.mul(w.x).sub(u.y.mul(w.y)), u.x.mul(w.y).add(u.y.mul(w.x)));
  const isler: any[] = [Fn(() => {
    const d = dalga.element(instanceIndex).toVar(), a = d.z.mul(an).toVar();
    yaz[0]!.element(instanceIndex).assign(carp(d.xy, vec2(cos(a), sin(a).negate())));
  })().compute(N * N)];
  // the waves put together: four by four, first along the rows, then along the columns
  let nereden = 0;
  for (const satir of [true, false]) for (let p = 1; p < N; p *= 4) {
    const kaynak = yaz[nereden]!, hedef = yaz[1 - nereden]!, C = N / 4;
    isler.push(Fn(() => {
      const i = instanceIndex.mod(uint(C)).toVar(), cizgi = instanceIndex.div(uint(C)).toVar(), j = i.mod(uint(p)).toVar(), a = float(j).mul(Math.PI / (2 * p)).toVar();
      const yer = (m: any): any => satir ? cizgi.mul(uint(N)).add(m) : m.mul(uint(N)).add(cizgi), oku = (m: number): any => kaynak.element(yer(i.add(uint(m * C)))), don = (m: number): any => carp(oku(m), vec2(cos(a.mul(m)), sin(a.mul(m))));
      const u0 = oku(0).toVar(), u1 = don(1).toVar(), u2 = don(2).toVar(), u3 = don(3).toVar(), v0 = u0.add(u2).toVar(), v1 = u0.sub(u2).toVar(), v2 = u1.add(u3).toVar(), d = u1.sub(u3).toVar(), v3 = vec2(d.y.negate(), d.x).toVar(), o = i.sub(j).mul(uint(4)).add(j).toVar();
      hedef.element(yer(o)).assign(v0.add(v2)); hedef.element(yer(o.add(uint(p)))).assign(v1.add(v3)); hedef.element(yer(o.add(uint(2 * p)))).assign(v0.sub(v2)); hedef.element(yer(o.add(uint(3 * p)))).assign(v1.sub(v3));
    })().compute(N * C));
    nereden = 1 - nereden;
  }
  const son = storage(ikiyuz[nereden]!, 'vec2', N * N).toReadOnly();
  const hedef = new RenderTarget(N, N, { type: HalfFloatType, format: RGBAFormat, minFilter: LinearMipmapLinearFilter, magFilter: LinearFilter, depthBuffer: false, generateMipmaps: true, wrapS: RepeatWrapping, wrapT: RepeatWrapping, anisotropy: 8 });
  const ciz = tam(() => { const c = floor(screenUV.mul(N)).toVar(); return vec4(son.element(uint(c.y).mul(uint(N)).add(uint(c.x))), 0, 1); }), oku = texture(hedef.texture);
  // it runs where the air goes; and once more turned and larger over itself, so that the square is not seen to repeat
  const don = Math.atan2(gider[1], gider[0]) - yon, kat = [[Math.cos(don), Math.sin(don), 1, 0, 0], [Math.cos(don + 0.61), Math.sin(don + 0.61), 1.37, 0.31, 0.77]] as const;
  return {
    egim: Math.hypot(...olcu.egim) / Math.SQRT2,
    /** How these ripples make the lake lean at a point; gx, gy: how far the point of the picture reaches there. */
    oku: (w: any, gx: any, gy: any): any => {
      let top: any = vec2(0);
      for (const [c, s, b, ox, oy] of kat) {
        const dondur = (v: any): any => vec2(v.x.mul(c).add(v.y.mul(s)), v.y.mul(c).sub(v.x.mul(s))).div(olcu.metre * b), e = oku.sample(dondur(w).add(vec2(ox, oy))).grad(dondur(gx), dondur(gy)).xy.toVar();
        top = top.add(vec2(e.x.mul(c).sub(e.y.mul(s)), e.x.mul(s).add(e.y.mul(c))).mul(Math.SQRT1_2));
      }
      return top;
    },
    hazirla: (cizer: WebGPURenderer, t: number): void => { an.value = ((t % T) + T) % T; (cizer as any).compute(isler); cizer.setRenderTarget(hedef); ciz.render(cizer); },
  };
}
