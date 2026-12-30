// The graveyard's ground, its forty pits and the clay in the last one: pieces, each in five finenesses, and once more as the lamps see them (araclar/mezar/parca_ince.mjs).
import { BufferAttribute, BufferGeometry, Frustum, InterleavedBuffer, InterleavedBufferAttribute, Matrix4, Mesh, Sphere, Vector3, type Material, type PerspectiveCamera } from 'three/webgpu';

interface Duzey { nokta: number; ucgen: number; yer: number; kisa: boolean; hata: number }
export interface Karo { ad: string; kose: [number, number, number]; boy: [number, number, number]; duzeyler: Duzey[]; golge: Duzey }
const HATA = [0.0025, 0.008, 0.024, 0.07, 0.2], NOKTA = 20;  // metres a fineness may be wrong by; bytes a point takes

const orgu = (ham: ArrayBuffer, r: Karo, d: Duzey, malzeme: Material): Mesh => {
  const g = new BufferGeometry(), b = new Uint8Array(ham, d.yer, d.nokta * NOKTA), bas = d.yer + d.nokta * NOKTA;
  const yer = new InterleavedBuffer(new Uint16Array(b.buffer, b.byteOffset, d.nokta * NOKTA / 2), NOKTA / 2), ek = new InterleavedBuffer(b, NOKTA);
  g.setAttribute('position', new InterleavedBufferAttribute(yer, 4, 0, true)); g.setAttribute('uv', new InterleavedBufferAttribute(yer, 2, 4, true));
  g.setAttribute('ek', new InterleavedBufferAttribute(ek, 4, 12, true)); g.setAttribute('dik', new InterleavedBufferAttribute(ek, 4, 16, true));
  g.setIndex(new BufferAttribute(d.kisa ? new Uint16Array(ham.slice(bas, bas + d.ucgen * 6)) : new Uint32Array(ham.slice(bas, bas + d.ucgen * 12)), 1));
  const o = new Mesh(g, malzeme); o.position.fromArray(r.kose); o.scale.fromArray(r.boy); o.frustumCulled = false; o.updateMatrixWorld(); return o;
};

export function karolar(liste: Karo[], ham: ArrayBuffer, malzeme: Material, golgede: Material) {
  const parcalar = liste.map((r) => ({ r, orta: new Sphere(new Vector3(r.kose[0] + r.boy[0] / 2, r.kose[1] + r.boy[1] / 2, r.kose[2] + r.boy[2] / 2), Math.hypot(...r.boy) / 2), orgu: r.duzeyler.map((d) => { const o = orgu(ham, r, d, malzeme); o.visible = false; return o; }), golge: orgu(ham, r, r.golge, golgede) }));
  const cerceve = new Frustum(), M = new Matrix4();
  /** Chooses how finely each piece is drawn, by how large its fault would be in the picture. */
  const sec = (kamera: PerspectiveCamera, yukseklik: number, arka: Vector3): void => {
    cerceve.setFromProjectionMatrix(M.multiplyMatrices(kamera.projectionMatrix, kamera.matrixWorldInverse), kamera.coordinateSystem, kamera.reversedDepth);
    const e = kamera.matrixWorld.elements, olcu = yukseklik * kamera.projectionMatrix.elements[5]! / 2;
    for (const { orta, orgu: O } of parcalar) {
      const { center: m, radius: r } = orta;
      const dx = m.x - e[12]!, dy = m.y - e[13]!, dz = m.z - e[14]!, uz = Math.max(Math.hypot(dx, dy, dz) - r, 0.4), onde = -(dx * arka.x + dy * arka.y + dz * arka.z) > -r && cerceve.intersectsSphere(orta);
      let d = HATA.length - 1; while (d > 0 && HATA[d]! / uz * olcu > 2.2) d--;
      O.forEach((o, k) => { o.visible = onde && k === d; o.renderOrder = uz - 190; });
    }
  };
  return { parcalar, sec, nesneler: parcalar.flatMap((x) => x.orgu), golgelik: parcalar.map((x) => x.golge) };
}
