// The ground of the wood round the lake: seen only far off, over the water and through the mist, between the feet of the trees (kiyi.py, far_bank; orman.py).
import { BufferAttribute, BufferGeometry, DoubleSide, Mesh, NodeMaterial } from 'three/webgpu';
import { Fn, If, attribute, cameraPosition, dot, float, floor, fract, length, log2, mix, normalize, positionWorld, sin, smoothstep, varying, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import { KOK, ikili, json } from './kok.ts';

export async function karsiKur(isik: any, gizli: (p: any, goz: any) => any, v = KOK) {
  const [say, ham] = await Promise.all([json<{ nokta: number; ucgen: number }>(`${v}karsi.json`), ikili(`${v}karsi.bin`)]);
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array(ham, 0, say.nokta * 3), 3));
  g.setIndex(new BufferAttribute(new Uint32Array(ham, say.nokta * 12, say.ucgen * 3), 1));
  g.computeVertexNormals();
  const m = new NodeMaterial();
  m.fog = false; m.lights = false; m.side = DoubleSide;
  m.fragmentNode = isik.cikti(Fn(() => {
    const boya = vec4(0, 0, 0, log2(length(positionWorld.sub(cameraPosition)))).toVar();
    If(gizli(positionWorld, cameraPosition).not(), () => {
    const p = positionWorld, n = normalize(varying(attribute('normal', 'vec3') as any)).toVar(), benek = fract(sin(dot(floor(p.xy.mul(1.7)), vec2(12.9898, 78.233))).mul(43758.5453));
    // needles and rotting leaves, black where the lake has wetted them; under the crowns little of the moon and half of the sky
    const renk = vec3(0.099, 0.058, 0.028).mul(mix(float(0.35), float(0.8), smoothstep(0.0, 0.5, p.z))).mul(benek.mul(0.5).add(0.75));  // the mean of the scan forest_ground_05
    boya.assign(isik.boya({ p, n, duz: n, renk, puruz: float(0.9), f0: vec3(0.02), gok: float(0.5), ay: float(0.6), uzakta: true }));
    });
    return boya;
  })());
  const yap = (): Mesh => { const o = new Mesh(g, m); o.frustumCulled = false; o.name = 'karsi_toprak'; o.renderOrder = 4; o.updateMatrixWorld(); return o; };
  return { goze: yap(), aynaya: yap() };
}
