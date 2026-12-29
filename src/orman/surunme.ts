// The crawl trace at the 77th metre: somebody has pulled a body out of the wood to the road, on its hands. A trough in the middle, beside it in turn left and right where the fingers dug in and raked back.
// Its ground is the fine mesh of blender/kaba/taban.py (crawled_mud); here it gets the wood's litter torn open to wet mud, and the water that has already seeped into the holes.
import { ClampToEdgeWrapping, Mesh, NodeMaterial, type Texture } from 'three/webgpu';
import { ayar } from '../goruntu/deneme.ts';
import { Fn, attribute, float, max, mix, normalize, positionWorld, smoothstep, sqrt, dot, texture, varying, vec3 } from '../goruntu/tsl.ts';
import { ikili, json } from '../kiyi/kok.ts';
import { hamResim } from '../kiyi/resim.ts';
import { karolar, type Parca } from './karo.ts';

/** What the road's ground lends it: the scans, and how the wood's floor looks at a place. */
export interface Odunc { tara: (i: number, at: any) => any; yerin: (p: any, dik: any) => any; benek: (p: any) => any; dalgali: (q: any) => any; ton: (x: any, dolu: number) => any; egil: (n: any, e: any, k: any) => any; camurda: number; derinde: NodeMaterial }

export async function surunmeKur(isik: any, v: string, o: Odunc) {
  const say = await json<{ en: number; boy: number; derin: number }>(`${v}surunme.json`), [liste, ham] = await Promise.all([json<Parca[]>(`${v}surunme_serit.json`), ikili(`${v}surunme_serit.bin`)]);
  const levha = async (ad: string): Promise<Texture> => { const t = await hamResim(v + ad, say.en, say.boy, 1, false, false, true); t.wrapS = t.wrapT = ClampToEdgeWrapping; t.anisotropy = 8; return t; };
  const [a, b] = await Promise.all([levha('surunme_a.bin'), levha('surunme_b.bin')]), A = texture(a), B = texture(b), DUZLUK = ayar('kaygan', 0.75), RENGI = ayar('balcik', 2.4), KABA = ayar('izkaba', 0.55);
  const m = new NodeMaterial(); m.fog = false; m.lights = false;
  m.fragmentNode = Fn(() => {
    const p = positionWorld.toVar(), uv_ = varying(attribute('uv', 'vec2') as any).toVar(), x = A.sample(uv_).toVar(), y = B.sample(uv_).toVar();
    const nxy = x.xy.mul(2).sub(1).toVar(), duz = normalize(vec3(nxy, sqrt(max(float(1).sub(dot(nxy, nxy)), 0.02)))).toVar();
    const Y = o.yerin(p, duz), camur = o.tara(1, p.xy.div(o.camurda));
    // torn open to its own ragged edge: leaves hang on wherever no hand and no hip has come
    const ciplak = smoothstep(0.30, 0.56, x.z.add(camur.boy.sub(0.5).mul(0.30)).add(o.dalgali(p.xy.mul(5.3)).sub(0.5).mul(0.22))).toVar();
    const derin = y.x.mul(say.derin).toVar(), su = smoothstep(0.0004, 0.0042, derin.sub(camur.boy.sub(0.5).mul(0.004))).mul(ciplak).toVar();
    const renk = mix(Y.renk, o.ton(camur.renk, 0.6).mul(vec3(0.20, 0.172, 0.142)).mul(RENGI), ciplak).mul(mix(vec3(1), vec3(0.42, 0.40, 0.34), su)).toVar();
    // what was dragged over it has smeared the bottom of the trough: it shines, the raked-up crumbs beside it do not
    const suruk = smoothstep(0.75, 0.98, x.z).mul(smoothstep(0.80, 0.93, duz.z)).toVar();
    const puruz = mix(mix(Y.puruz, camur.mat.mul(mix(float(0.78), DUZLUK.div(0.6), suruk)), ciplak), float(0.06), su).clamp(0.05, 1);
    const n = o.egil(duz, camur.egim, KABA.mul(mix(float(1), float(0.4), suruk)).mul(su.mul(-0.85).add(1)));
    return isik.boya({ p, n: normalize(mix(mix(Y.n, n, ciplak), vec3(0, 0, 1), su)), duz: normalize(mix(duz, vec3(0, 0, 1), su)), renk, puruz, f0: vec3(mix(float(0.02), float(0.034), ciplak)), gok: mix(Y.gok, float(1), ciplak.mul(0.5)).mul(x.w), ay: mix(mix(o.benek(p), float(0.05), ciplak), float(1), su), su, egik: mix(float(0.35), float(0.8), ciplak) });
  })();
  const { parcalar, sec } = karolar(liste, ham, m);
  // for the lamps the shape itself, a finger's breadth lower: so that each hole lies in its own shadow
  const golgelik = parcalar.map(({ orgu }) => { const g = new Mesh(orgu[1]!.geometry, o.derinde); g.position.copy(orgu[1]!.position); g.scale.copy(orgu[1]!.scale); g.position.z -= 0.014; g.frustumCulled = false; g.updateMatrixWorld(); return g; });
  return { nesneler: parcalar.flatMap((r) => r.orgu), golgelik, sec };
}
