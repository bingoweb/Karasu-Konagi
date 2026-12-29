// Ground that is cut into tiles, each in five finenesses, all in one file (serit_ince.mjs): the road's strip and the crawl trace.
import { BufferAttribute, BufferGeometry, Mesh, Sphere, Vector3, type Material, type PerspectiveCamera } from 'three/webgpu';

interface Duzey { nokta: number; ucgen: number; yer: number; kisa: boolean; hata: number }
export interface Parca { s: [number, number]; kose: [number, number, number]; boy: [number, number, number]; duzeyler: Duzey[] }
const HATA = [0.0025, 0.008, 0.024, 0.07, 0.2];

export function karolar(liste: Parca[], ham: ArrayBuffer, malzeme: Material) {
  const parcalar = liste.map((r) => ({ r, orta: new Sphere(new Vector3(r.kose[0] + r.boy[0] / 2, r.kose[1] + r.boy[1] / 2, r.kose[2] + r.boy[2] / 2), Math.hypot(...r.boy) / 2), orgu: r.duzeyler.map((d) => {
    const x = new Uint16Array(ham, d.yer, d.nokta * 6), yer = new Uint16Array(d.nokta * 4), uv = new Uint16Array(d.nokta * 2);
    for (let j = 0; j < d.nokta; j++) { yer.set(x.subarray(6 * j, 6 * j + 4), 4 * j); uv.set(x.subarray(6 * j + 4, 6 * j + 6), 2 * j); }
    const bas = d.yer + d.nokta * 12, g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(yer, 4, true)); g.setAttribute('uv', new BufferAttribute(uv, 2, true)); g.setIndex(new BufferAttribute(d.kisa ? new Uint16Array(ham.slice(bas, bas + d.ucgen * 6)) : new Uint32Array(ham.slice(bas, bas + d.ucgen * 12)), 1));
    const o = new Mesh(g, malzeme); o.position.fromArray(r.kose); o.scale.fromArray(r.boy.map((k) => k || 1)); o.frustumCulled = false; o.updateMatrixWorld(); o.visible = false; return o;
  }) }));
  /** Chooses how finely each tile is drawn, by how large its fault would be in the picture. */
  const sec = (kamera: PerspectiveCamera, yukseklik: number, on: Vector3): void => {
    const e = kamera.matrixWorld.elements, ex = e[12]!, ey = e[13]!, ez = e[14]!, olcu = yukseklik * kamera.projectionMatrix.elements[5]! / 2;
    for (const { orta: { center: m, radius: r }, orgu } of parcalar) {
      const dx = m.x - ex, dy = m.y - ey, dz = m.z - ez, uz = Math.max(Math.hypot(dx, dy, dz) - r, 0.4), onde = -(dx * on.x + dy * on.y + dz * on.z) > -r;
      let d = HATA.length - 1; while (d > 0 && HATA[d]! / uz * olcu > 2.2) d--;
      orgu.forEach((o, k) => { o.visible = onde && k === d; o.renderOrder = uz - 190; });
    }
  };
  return { parcalar, sec };
}
