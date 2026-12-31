// The candles on the resting stones, as if someone had blown them out this very moment: an ember in each wick, and a thin thread of smoke that goes straight up in the windless air and comes undone.
import { AddEquation, CustomBlending, DoubleSide, InstancedBufferAttribute, InstancedBufferGeometry, Mesh, NodeMaterial, OneFactor, PlaneGeometry, ZeroFactor, type Vector3 } from 'three/webgpu';
import { ayar } from '../goruntu/deneme.ts';
import { Discard, Fn, If, attribute, cameraPosition, dot, exp, float, floor, fract, length, mix, normalize, positionWorld, sin, smoothstep, texture, uniform, varying, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import { hamResim } from '../kiyi/resim.ts';
import { json } from '../kiyi/kok.ts';

const BOY = 0.62, EN = 0.05, DUMAN = ayar('duman', 0.022), KOR = ayar('kor_', 0.9);  // how high a thread is seen, how wide its picture; how much light the smoke gives back; how bright an ember
type Isik = { guc: any; renk: any; yer: any };

export async function dumanKur(v: string, fenerler: readonly Isik[], gece: { value: Vector3 }, arkada?: (p: any) => any) {
  const [fitil, levha] = await Promise.all([json<[number, number, number, number][]>(`${v}fitil.json`), hamResim(`${v}duman.bin`, 1024, 1024, 1, false)]);
  const g = new InstancedBufferGeometry(), d = new PlaneGeometry(1, 1), yer = new Float32Array(4 * fitil.length), nitelik = new InstancedBufferAttribute(yer, 4), zaman = uniform(0), ne = uniform(0), sema = uniform(gece.value);
  g.index = d.index; g.setAttribute('position', d.getAttribute('position')); g.setAttribute('fitil', nitelik); g.instanceCount = 0;
  const m = new NodeMaterial(); m.fog = false; m.lights = false; m.transparent = true; m.depthWrite = false; m.side = DoubleSide;
  m.blending = CustomBlending; m.blendEquation = AddEquation; m.blendSrc = OneFactor; m.blendDst = OneFactor; m.blendSrcAlpha = ZeroFactor; m.blendDstAlpha = OneFactor;  // the fourth place holds how far one sees: it stays
  const f = attribute('fitil', 'vec4') as any, k = (attribute('position', 'vec3') as any).xy.add(vec2(0, 0.5)), bak = cameraPosition.sub(f.xyz), sag = normalize(vec3(bak.y.negate(), bak.x, 0.0001));
  m.positionNode = f.xyz.add(sag.mul(k.x.mul(EN * 2))).add(vec3(0, 0, k.y.mul(BOY).sub(0.004)));
  const at = varying(vec2(k.x.mul(EN * 2), k.y.mul(BOY).sub(0.004))), kim = varying(f.w), kok_ = varying(f.xyz);
  m.fragmentNode = Fn(() => {
    if (arkada) If(arkada(positionWorld), () => { Discard(); });
    const h = at.y.div(BOY).clamp(0, 1).toVar(), t = zaman.add(kim.mul(17));
    // it wavers as it rises: the bends travel up with the warm air, small at the wick and wide above
    const x = at.x.add(sin(h.mul(9).sub(t.mul(1.7)).add(kim.mul(40))).mul(0.010).add(sin(h.mul(21).sub(t.mul(3.1))).mul(0.0035)).mul(smoothstep(0.04, 0.7, h))).div(EN).toVar();
    const serit = (q: any): any => texture(levha, vec2(floor(fract(q).mul(8)).add(x.mul(0.5).add(0.5).clamp(0.02, 0.98)).div(8), h.mul(0.97).add(0.01))).x, gecis = smoothstep(0.3, 0.7, sin(t.mul(0.45)).mul(0.5).add(0.5)).mul(smoothstep(0.05, 0.4, h));
    const kalin = mix(serit(kim), serit(kim.add(0.375)), gecis).mul(smoothstep(1.0, 0.35, h)).mul(smoothstep(1.0, 0.9, x.abs())).pow(1.5).mul(smoothstep(0.25, 0.95, fract(kim.mul(7.31))).mul(0.95).add(0.05)).toVar();  // some wicks have almost gone cold
    let isik: any = sema.mul(0.35); for (const q of fenerler) { const u = q.yer.sub(positionWorld); isik = isik.add(q.renk.mul(q.guc).div(dot(u, u).add(0.02))); }
    const uzak = exp(length(cameraPosition.sub(kok_)).mul(-0.07)), r = length(at.sub(vec2(0, 0.0005))), yanar = sin(t.mul(1.3)).mul(0.2).add(sin(t.mul(0.37).add(kim.mul(9))).mul(0.25)).add(0.6);
    return vec4(isik.mul(kalin).mul(DUMAN).add(vec3(1, 0.20, 0.035).mul(KOR).mul(yanar).mul(exp(r.div(-0.0016)).add(exp(r.div(-0.008)).mul(0.05)))).mul(uzak).mul(ne), float(0));
  })();
  const nesne = new Mesh(g, m); nesne.name = 'duman'; nesne.frustumCulled = false; nesne.renderOrder = 8;
  /** Smoke rises where no coffin stands. */
  const dizil = (dolu: readonly number[]): void => { let n = 0; for (const [i, [tas, x, y, z]] of fitil.entries()) if (!dolu.includes(tas)) yer.set([x, y, z, (i * 0.618034) % 1], 4 * n++); g.instanceCount = n; nitelik.needsUpdate = true; };
  dizil([]);
  return { nesne, dizil, /** how much of it there is, 0..1, and when */ simdi: (t: number, kor: number): void => { zaman.value = t; ne.value = kor; nesne.visible = kor > 0; } };
}
