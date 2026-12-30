// Earth that trickles from the edge of the last grave: a few crumbs loosen by themselves, slide over the brim and fall down along its wall.
import { BufferAttribute, BufferGeometry, Mesh, NodeMaterial } from 'three/webgpu';
import { Fn, attribute, clamp, float, max, min, normalize, positionWorld, uniform, varying, vec3 } from '../goruntu/tsl.ts';

const SAY = 260, SURE = 1.7, KAYAR = 0.35, G = 9.81, DIP = 5.09;  // crumbs; seconds over which they loosen; for how long one slides on the slope; where the bottom lies
/** One of them has come down so many seconds after the first had loosened. */
export const DUSER = KAYAR + Math.sqrt(2 * 1.5 / G);
export interface DokulenIsi { isik: any; kutu: (i: number, p: any, n: any, m: number) => any; kil: number; mezar: { yer: readonly [number, number, number]; u: readonly [number, number]; en: number } }

export function dokulenKur({ isik, kutu, kil, mezar }: DokulenIsi) {
  const sn = uniform(99), nerede = uniform(0.3), yani = uniform(1), yer: number[] = [], tane: number[] = [], sira: number[] = [];  // seconds since they loosened; how far toward the feet from the middle; from which side
  const zar = (k: number): number => { const v = Math.sin(k * 127.1 + 3.7) * 43758.5453; return v - Math.floor(v); };
  for (let i = 0; i < SAY; i++) {  // a crumb: eight faces, no two alike
    const r = 0.0020 + 0.0075 * zar(i) ** 3, b = yer.length / 3;
    for (const [j, [x, y, z]] of ([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]] as const).entries()) { const q = r * (0.7 + 0.6 * zar(i * 6 + j + 900)); yer.push(x * q, y * q, z * q); tane.push(SURE * zar(i + 200) ** 1.6, (zar(i + 400) - 0.5) * 0.24, zar(i + 600), i); }
    for (let j = 0; j < 4; j++) { const k = (j + 1) % 4; sira.push(b + j, b + k, b + 4, b + k, b + j, b + 5); }
  }
  const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(yer), 3)); g.setAttribute('tane', new BufferAttribute(new Float32Array(tane), 4)); g.setIndex(sira);
  const m = new NodeMaterial(), o = attribute('position', 'vec3') as any, k = attribute('tane', 'vec4') as any, t = sn.sub(k.x), dusus = max(t.sub(KAYAR), 0), kayan = clamp(t.div(KAYAR), 0, 1);
  m.fog = false; m.lights = false; m.side = 2;
  const [ux, uy] = mezar.u, yan = float(mezar.en / 2 + 0.06).sub(kayan.mul(kayan).mul(k.z.mul(0.05).add(0.08))).sub(dusus.mul(k.z.mul(0.22).add(0.05))).mul(yani), boyu = nerede.add(k.y).add(dusus.mul(k.y).mul(0.4));
  const z = float(mezar.yer[2] + 0.012).sub(kayan.mul(kayan).mul(0.045)).sub(dusus.mul(dusus).mul(G / 2)), durur = t.greaterThan(0).and(z.greaterThan(DIP)).select(float(1), float(0));
  m.positionNode = vec3(float(mezar.yer[0]).add(boyu.mul(ux)).sub(yan.mul(uy)), float(mezar.yer[1]).add(boyu.mul(uy)).add(yan.mul(ux)), z).add(o.mul(durur));
  const yon = varying(normalize(o)) as any;
  m.fragmentNode = isik.cikti(Fn(() => {
    const p = positionWorld.toVar(), n = normalize(yon).toVar(), s = kutu(kil, p.add(vec3((varying(k.w) as any).mul(0.137))), n, 1);
    return isik.yere({ p, n, duz: n, renk: s.renk.mul(min(s.boy.add(0.6), 1)), puruz: float(0.8), f0: vec3(0.03), gok: float(0.5), ay: float(0.5) }, [0.4, 0.4]);
  })());
  const nesne = new Mesh(g, m); nesne.name = 'dokulen'; nesne.frustumCulled = false; nesne.visible = false;
  return {
    nesne,
    /** So many seconds ago they loosened. */
    simdi: (gecen: number): void => { sn.value = gecen; nesne.visible = gecen < SURE + DUSER + 0.1; },
    /** Where the next ones come from; what is given back is where they strike the bottom. */
    basla: (s: number, taraf: 1 | -1): { x: number; y: number } => { nerede.value = s; yani.value = taraf; const y = taraf * (mezar.en / 2 - 0.14); return { x: mezar.yer[0] + s * ux - y * uy, y: mezar.yer[1] + s * uy + y * ux }; },
  };
}
