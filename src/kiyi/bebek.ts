// His pupils: how bright on the average what he looks at is, the middle counting most. Sixteen places by eight, read back a moment later.
import { DataUtils, type Texture, type WebGPURenderer } from 'three/webgpu';
import { hedefKur, tam } from '../goruntu/film.ts';
import { dot, float, log2, max, screenUV, texture, vec2, vec3, vec4 } from '../goruntu/tsl.ts';

const EN = 16, BOY = 8, HER = 5;  // looked at in every fifth picture
// how wide they are, in stops: from what is seen, how sharply the bright stands against the dark, how low he squats, how deep he stands in the wall of fog (fitted to the told walk)
const A = [-1.47, 0.344, 0.813, 0.75, 0.70] as const, EN_DAR = -1.6, EN_GENIS = 0.25;
const PAY = Array.from({ length: EN * BOY }, (_, n) => Math.exp(-(((n % EN + 0.5) / EN - 0.5) ** 2 + ((Math.floor(n / EN) + 0.5) / BOY - 0.5) ** 2) / (2 * 0.24 ** 2)));

export function bebekKur(cizer: WebGPURenderer) {
  const hedef = hedefKur(EN, BOY), oku = texture(hedefKur(2, 2).texture), olcum = { parlak: NaN, sivri: 0 };
  let bekler = false, poz = -0.6, once = NaN;
  const ciz = tam(() => {
    const t = float(0).toVar();
    for (let i = 0; i < 4; i++) for (let j = 0; j < 3; j++) t.addAssign(log2(max(dot(oku.sample(screenUV.add(vec2((i - 1.5) / 64, (j - 1) / 24))).level(0).xyz, vec3(0.3, 0.6, 0.1)), 2e-5)));
    return vec4(t.div(12), 0, 0, 1);
  });
  return {
    olcum,
    /** Looks at the light of the k-th picture; what it finds is known a few pictures later. */
    olc(isik: Texture, k: number): void {
      if (bekler || k % HER) return;
      bekler = true; oku.value = isik; cizer.setRenderTarget(hedef); ciz.render(cizer);
      cizer.readRenderTargetPixelsAsync(hedef, 0, 0, EN, BOY).then((ham) => {
        const px = ham as unknown as Uint16Array, satir = px.length / BOY;
        let s = 0, w = 0, e = 0;
        PAY.forEach((a, n) => { const L = DataUtils.fromHalfFloat(px[Math.floor(n / EN) * satir + 4 * (n % EN)]!); s += a * L; e += a * 2 ** L; w += a; });
        olcum.parlak = s / w; olcum.sivri = Math.log2(e / w) - s / w; bekler = false;
      }, () => { bekler = false; });
    },
    /** How wide they are at a moment: quick to close, slow to open. egik: how far he has squatted; siste: how deep he stands in the wall of fog, both 0 to 1. */
    simdi(t: number, egik: number, siste: number): number {
      const istenen = Number.isNaN(olcum.parlak) ? poz : Math.min(Math.max(A[0] - A[1] * olcum.parlak - A[2] * olcum.sivri + A[3] * egik - A[4] * siste, EN_DAR), EN_GENIS);
      const dt = Number.isNaN(once) ? 10 : Math.min(Math.max(t - once, 0), 0.1);
      once = t; poz += (istenen - poz) * (1 - Math.exp(-dt / (istenen > poz ? 1.1 : 0.4)));
      return poz;
    },
  };
}
