import { describe, expect, it } from 'vitest';
import { Scene, Vector3, type RenderTarget, type WebGPURenderer } from 'three/webgpu';
import { yenilenecek } from '../../src/kiyi/fener.ts';
import { ayKaroKur } from '../../src/kiyi/golge.ts';

const EN = 16, BOY = 10, KARO = 3, PX = 256, ay = new Vector3(-0.55, 0.685, 0.477), arka = ay.clone().normalize(), sag = new Vector3(0, 0, 1).cross(arka).normalize(), yukari = arka.clone().cross(sag);
/** The place whose shadow falls in the middle of tile i, j. */
const orta = (i: number, j: number): Vector3 => new Vector3().addScaledVector(sag, (i + 0.5) * KARO).addScaledVector(yukari, (j + 0.5) * KARO);

/** Lays the tiles, and says which part of the picture each drawing filled with which part of the ground. */
function deneme() {
  const kar = ayKaroKur(ay, EN, BOY, KARO), sahne = new Scene(), cizilen: { x: number; y: number; w: number; h: number; i: number; j: number; sildi: boolean }[] = []; let hedef: RenderTarget | null = null, i = 0, j = 0;
  const cizer = { autoClear: true, setRenderTarget: (h: RenderTarget) => { hedef = h; }, render: () => { const v = hedef!.viewport; cizilen.push({ x: v.x, y: v.y, w: v.width, h: v.height, i, j, sildi: cizer.autoClear }); } };
  const ciz = (p: Vector3, hepsi = false): typeof cizilen => {
    cizilen.length = 0;
    kar.ciz(cizer as unknown as WebGPURenderer, sahne, p, p, hepsi, (_s, kamera) => { const m = new Vector3().setFromMatrixPosition(kamera.matrixWorld); i = Math.round((m.dot(sag) + kamera.left) / KARO); j = Math.round((m.dot(yukari) + kamera.bottom) / KARO); });
    return [...cizilen];
  };
  return { ciz, eskit: kar.eskit, cizer };
}
const mod = (x: number, n: number): number => ((x % n) + n) % n;

describe('the moon\'s shadows in tiles', () => {
  it.each([[0, 0], [-37, -23], [5, -4], [123, 61]])('fills the whole picture once when it begins at tile %i, %i', (a, b) => {
    const d = deneme(), dolu = new Set<string>(), l = d.ciz(orta(a, b));
    expect(l.map((x) => x.sildi)).toEqual(l.map((_, k) => k === 0));
    for (const { x, y, w, h, i, j } of l) for (let v = 0; v < h / PX; v++) for (let u = 0; u < w / PX; u++) {
      const yer = `${x / PX + u},${y / PX + v}`; expect(dolu.has(yer)).toBe(false); dolu.add(yer);
      expect(x / PX + u).toBe(mod(i + u, EN)); expect(y / PX + v).toBe(BOY - 1 - mod(j + h / PX - 1 - v, BOY));  // where the shader looks for it
    }
    expect(dolu.size).toBe(EN * BOY); expect(d.cizer.autoClear).toBe(true); expect(d.ciz(orta(a, b))).toEqual([]);
  });

  it('draws only the row that comes into reach when he walks on, one tile a picture', () => {
    const d = deneme(); d.ciz(orta(-3.5, -2.5)); const l = Array.from({ length: 20 }, () => d.ciz(orta(-3.5, -1.5)));
    expect(l.filter((x) => x.length > 0)).toHaveLength(EN); expect(l.every((x) => x.length <= 1 && !x[0]?.sildi)).toBe(true);
    expect(new Set(l.flat().map((x) => x.j)).size).toBe(1); expect(new Set(l.flat().map((x) => x.i)).size).toBe(EN);
  });

  it('hurries when he has turned round, until nothing is missing', () => {
    const d = deneme(); d.ciz(orta(0, 0)); let kac = 0; while (d.ciz(orta(-1, 3)).length > 0) kac++;  // eighteen metres along the road
    expect(kac).toBeGreaterThan(1); expect(kac).toBeLessThanOrEqual(15);
  });

  it('draws anew where something has moved', () => {
    const d = deneme(); d.ciz(orta(0, 0)); d.eskit(orta(2, 1), 1);
    expect(d.ciz(orta(0, 0)).map(({ i, j }) => [i, j])).toEqual([[2, 1]]); expect(d.ciz(orta(0, 0))).toEqual([]);
  });
});

describe('the lantern\'s six views', () => {
  it('draws all of them at first, and when it has come from elsewhere, even those that would still do', () => {
    expect(yenilenecek([NaN, NaN, NaN, NaN, NaN, NaN]).sira).toHaveLength(6);
    expect(yenilenecek([0, 0.001, 0.6, 0.6, 0.6, 0.6])).toEqual({ hepsi: true, sira: [2, 3, 4, 5, 1, 0] });
  });
  it('draws the two oldest while he walks, and none when it hangs still', () => {
    expect(yenilenecek([0.04, 0.08, 0, 0.12, 0.04, 0.001])).toEqual({ hepsi: false, sira: [3, 1] });
    expect(yenilenecek([0, 0, 0.001, 0, 0, 0]).sira).toEqual([]);
  });
});
