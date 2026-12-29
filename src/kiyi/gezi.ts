// One way along the shore, told beforehand: where he goes and what he looks at, what he does with the lantern, and what answers him (docs/ODALAR.md, D1).
// A film is made of it. In the game his own steps and looks take its place; what answers him is the same.
import { Matrix4, Quaternion, Vector3 } from 'three/webgpu';
import { KOK, ikili, json } from './kok.ts';

/** How high the ground and the lake's bed lie under a foot. */
export async function araziKur(): Promise<(x: number, y: number) => number> {
  const m = await json(`${KOK}yukseklik.json`) as { x0: number; y0: number; her: number; en: number; boy: number; olcek: number }, v = new Int16Array(await ikili(`${KOK}yukseklik.bin`));
  const at = (i: number, j: number): number => v[Math.min(Math.max(j, 0), m.boy - 1) * m.en + Math.min(Math.max(i, 0), m.en - 1)]! / m.olcek;
  return (x, y) => {
    const a = (x - m.x0) / m.her, b = (y - m.y0) / m.her, i = Math.floor(a), j = Math.floor(b), f = a - i, g = b - j;
    return (at(i, j) * (1 - f) + at(i + 1, j) * f) * (1 - g) + (at(i, j + 1) * (1 - f) + at(i + 1, j + 1) * f) * g;
  };
}

/** Where he is at a moment and what he looks at; cok: how far he has squatted, 0 to 1; poz: how wide his pupils are, in stops. */
interface Durak { t: number; x: number; y: number; bak: [number, number, number]; cok?: number; poz: number }
type Elde = 'dal' | 'el' | [number, number, number];  // the lantern hangs on its branch, is in his hand, or stands on the mud (x, y, turned by so many degrees)
export interface Gezi {
  duraklar: Durak[];
  fener: { t: number; sure: number; nerede: Elde; watt: number }[];
  sonuk: [number, number][];                 // when the headlight is out
  tutus: [number, [number, number, number]][];  // where he holds his fist: metres ahead of his eyes, to the left, below them
  volt: [number, number][]; duvar: [number, number][];  // the battery and the wall of fog at so many moments; between them they change evenly
  kalkik: number; sonra: number;             // from when on their heads are raised; when all has turned behind his back
  boy: number;
}

/** The night's first minute: the lantern on the trunk, the way through the water, the bride's shoe, the raised heads, the empty place, and the look back. */
export const ILK: Gezi = {
  boy: 50,
  duraklar: [
    { t: 0, x: 3.55, y: -7.6, bak: [1.35, -10.7, 0.50], poz: -0.6 },
    { t: 4.6, x: 2.76, y: -8.95, bak: [2.16, -10.16, 0.33], cok: 0.45, poz: -0.7 },
    { t: 6.6, x: 2.73, y: -9.00, bak: [2.16, -10.16, 0.33], cok: 0.45, poz: -0.7 },
    { t: 8.6, x: 2.55, y: -8.40, bak: [0.2, -4.0, 0.9], cok: 0, poz: -1.1 },
    { t: 12, x: 1.15, y: -6.1, bak: [0.1, 1.0, 1.10], poz: -1.25 },
    { t: 14.4, x: 0.50, y: -4.75, bak: [0.05, 1.1, 1.14], poz: -1.2 },
    { t: 16.8, x: -0.10, y: -3.6, bak: [0.05, 1.1, 1.16], poz: -1.2 },
    { t: 19.4, x: -0.05, y: -0.25, bak: [0.05, 1.3, 1.27], poz: -1.0 },
    { t: 21.6, x: -0.02, y: 0.46, bak: [1.06, 0.74, 0.10], cok: 1, poz: -0.2 },
    { t: 25.6, x: 0.00, y: 0.48, bak: [1.06, 0.74, 0.12], cok: 1, poz: 0.0 },
    { t: 26.4, x: -0.05, y: -0.2, bak: [0.15, 1.3, 1.05], cok: 0.4, poz: -0.9 },
    { t: 28.4, x: -0.10, y: -3.55, bak: [0.15, 1.35, 1.10], cok: 0, poz: -1.0 },
    { t: 32.2, x: -0.08, y: -3.2, bak: [0.15, 1.35, 1.12], poz: -1.0 },
    { t: 34.2, x: -0.03, y: -1.2, bak: [-0.02, 1.20, 0.08], poz: -0.6 },
    { t: 35.6, x: 0.00, y: 0.30, bak: [-0.02, 2.0, 0.12], poz: -0.3 },
    { t: 37, x: 0.05, y: 1.8, bak: [0.05, 3.9, 0.35], poz: -0.3 },
    { t: 38.6, x: 0.16, y: 3.6, bak: [0.4, 7.0, 1.6], poz: -0.6 },
    { t: 39.8, x: 0.25, y: 5.1, bak: [2.6, 6.0, 1.5], poz: -0.3 },
    { t: 41.4, x: 0.25, y: 5.4, bak: [0.05, 0.4, 0.95], poz: 0.0 },
    { t: 47, x: 0.20, y: 4.75, bak: [0.05, 0.6, 0.80], poz: 0.0 },
    { t: 50, x: 0.20, y: 4.66, bak: [0.05, 0.6, 0.80], poz: 0.0 },
  ],
  fener: [
    { t: -1, sure: 0, nerede: 'dal', watt: 50 },
    { t: 7.7, sure: 0.9, nerede: 'el', watt: 240 },
    { t: 19.0, sure: 0.8, nerede: [1.41, 0.535, 93], watt: 42 },
    { t: 26.3, sure: 0.8, nerede: 'el', watt: 110 },
    { t: 42.8, sure: 0, nerede: 'el', watt: 260 },  // the wall has sunk: he turns the wick up to see what stands before him
  ],
  // his arm hangs with the elbow at his side as his shadow has it; to see his own prints he holds the lantern out before him
  tutus: [[0, [0.22, 0.53, 0.50]], [32.4, [0.22, 0.53, 0.50]], [34.0, [0.48, 0.23, 0.42]], [36.6, [0.48, 0.23, 0.42]], [38.2, [0.22, 0.53, 0.50]]],
  sonuk: [[23.4, 24.9], [46.0, 99]],
  volt: [[0, 1], [36, 1], [40, 0.52], [99, 0.45]],
  duvar: [[0, 1], [38.6, 1], [43.6, 0], [99, 0]],
  kalkik: 24.2, sonra: 37.4,
};

/** boy: how high his eyes are over the ground he stands on. */
export interface Durum { boy: number; goz: Vector3; arka: Vector3; poz: number; hiz: number; adim: number; volt: number; duvar: number; kalkik: boolean; sonra: boolean; kol?: boolean; iceri?: number }  // kol: whether the arm still holds the stone of the mouth; iceri: how long ago he looked back and it was gone
export type Tutus = [number, number, number];
const yumusak = (s: number): number => { const t = Math.min(Math.max(s, 0), 1); return t * t * (3 - 2 * t); };
const kirik = (v: [number, number][], t: number): number => { const i = v.findIndex(([a]) => a > t); if (i < 0) return v.at(-1)![1]; if (i === 0) return v[0]![1]; const [a, x] = v[i - 1]!, [b, y] = v[i]!; return x + (y - x) * (t - a) / (b - a); };

export function geziKur(G: Gezi, zemin: (x: number, y: number) => number, dal: Matrix4) {
  const D = G.duraklar, n = D.length, sutun = [(d: Durak) => d.x, (d: Durak) => d.y, (d: Durak) => d.bak[0], (d: Durak) => d.bak[1], (d: Durak) => d.bak[2], (d: Durak) => d.cok ?? 0, (d: Durak) => d.poz].map((f) => D.map(f));
  // from place to place without a jolt and without swinging past them (Fritsch and Carlson): where he stands still he does stand still
  const egim = sutun.map((v) => {
    const e = D.slice(1).map((d, i) => (v[i + 1]! - v[i]!) / (d.t - D[i]!.t)), m = Array.from({ length: n }, () => 0);
    for (let i = 1; i < n - 1; i++) { const a = e[i - 1]!, b = e[i]!, ha = D[i]!.t - D[i - 1]!.t, hb = D[i + 1]!.t - D[i]!.t; m[i] = a * b <= 0 ? 0 : 3 * (ha + hb) / ((2 * hb + ha) / a + (hb + 2 * ha) / b); }
    return m;
  });
  const al = (c: number, t: number): number => {
    const i = Math.min(Math.max(D.findIndex((d) => d.t > t) - 1, t >= D[n - 1]!.t ? n - 2 : 0), n - 2), h = D[i + 1]!.t - D[i]!.t, s = Math.min(Math.max((t - D[i]!.t) / h, 0), 1), v = sutun[c]!, m = egim[c]!;
    return v[i]! * (1 + 2 * s) * (1 - s) ** 2 + m[i]! * h * s * (1 - s) ** 2 + v[i + 1]! * s * s * (3 - 2 * s) + m[i + 1]! * h * s * s * (s - 1);
  };
  // the way he has gone, every thirtieth of a second: his steps are counted on it
  const HER = 1 / 30, yol = [0];
  for (let k = 1; k <= Math.ceil(G.boy / HER) + 1; k++) yol.push(yol[k - 1]! + Math.hypot(al(0, k * HER) - al(0, (k - 1) * HER), al(1, k * HER) - al(1, (k - 1) * HER)));
  const gitti = (t: number): number => { const a = Math.min(Math.max(t / HER, 0), yol.length - 1.001), i = Math.floor(a); return yol[i]! + (yol[i + 1]! - yol[i]!) * (a - i); };
  const zeminde = (x: number, y: number): number => (zemin(x, y) * 2 + zemin(x + 0.15, y) + zemin(x - 0.15, y) + zemin(x, y + 0.15) + zemin(x, y - 0.15)) / 6;

  const simdi = (t: number): Durum => {
    const x = al(0, t), y = al(1, t), hiz = (gitti(t + 0.1) - gitti(t - 0.1)) / 0.2, z = zeminde(x, y), suda = Math.min(Math.max(-z / 0.3, 0), 1);
    const adim = gitti(t) / 0.58 * Math.PI, el = (q: number): number => 0.55 * Math.sin(1.1 * t + q) + 0.30 * Math.sin(2.3 * t + 2.1 * q) + 0.15 * Math.sin(4.7 * t + 3.3 * q), g = Math.min(hiz, 1.1);
    const goz = new Vector3(x + 0.004 * el(0.3), y + 0.004 * el(1.9), z + 1.62 - 1.09 * al(5, t) + (0.010 + 0.006 * suda) * g * (Math.abs(Math.sin(adim)) * 2 - 1) + 0.004 * el(4));
    // his head rolls from foot to foot; wading, his whole body does
    goz.x += (0.010 + 0.012 * suda) * g * Math.sin(adim);
    const uz = Math.hypot(al(2, t) - x, al(3, t) - y, al(4, t) - goz.z), arka = new Vector3(goz.x - al(2, t) - 0.0026 * uz * el(5.2), goz.y - al(3, t) - 0.0022 * uz * el(2.6), goz.z - al(4, t) - 0.0022 * uz * (el(0.8) + 1.6 * g * Math.sin(2 * adim))).normalize();
    return { boy: goz.z - z, goz, arka, poz: al(6, t), hiz, adim, volt: kirik(G.volt, t), duvar: yumusak(kirik(G.duvar, t)), kalkik: t >= G.kalkik, sonra: t >= G.sonra };
  };

  const A = new Matrix4(), B = new Matrix4(), pa = new Vector3(), pb = new Vector3(), qa = new Quaternion(), qb = new Quaternion(), bir = new Vector3(1, 1, 1);
  /** The lantern at a moment: where its foot is and how it is turned, and what it burns; elinde: where it would hang from his fist. */
  const fener = (t: number, elinde: Matrix4): { yer: Matrix4; watt: number; yerde: boolean } => {
    const F = G.fener, i = Math.max(F.findLastIndex((f) => f.t <= t), 0), f = F[i]!, once = F[Math.max(i - 1, 0)]!, s = f.sure ? yumusak((t - f.t) / f.sure) : 1;
    const nerede = (e: Elde, m: Matrix4): Matrix4 => (e === 'dal' ? m.copy(dal) : e === 'el' ? m.copy(elinde) : m.makeRotationZ(e[2] * Math.PI / 180).setPosition(e[0], e[1], zemin(e[0], e[1])));
    nerede(once.nerede, A).decompose(pa, qa, bir); nerede(f.nerede, B).decompose(pb, qb, bir);
    pa.lerp(pb, s); pa.z += 0.10 * Math.sin(Math.PI * s) * (s < 1 ? 1 : 0); qa.slerp(qb, s);
    return { yer: new Matrix4().compose(pa, qa, new Vector3(1, 1, 1)), watt: once.watt + (f.watt - once.watt) * yumusak((t - f.t) / Math.max(f.sure + 1.2, 0.01)), yerde: typeof f.nerede !== 'string' && t >= f.t + f.sure };
  };
  /** Where he holds his fist at a moment. */
  const tutus = (t: number): Tutus => {
    const v = G.tutus, i = Math.max(v.findLastIndex(([a]) => a <= t), 0), [a, x] = v[i]!, [b, y] = v[Math.min(i + 1, v.length - 1)]!, s = b > a ? yumusak((t - a) / (b - a)) : 0;
    return x.map((q, c) => q + (y[c]! - q) * s) as Tutus;
  };
  /** Whether his hand is at the lantern: from when he reaches for it until it stands. */
  const elinde = (t: number): boolean => { const F = G.fener, i = Math.max(F.findLastIndex((f) => f.t <= t), 0), f = F[i]!; return f.nerede === 'el' || (t < f.t + f.sure && F[i - 1]?.nerede === 'el'); };
  return { simdi, fener, tutus, elinde, G };
}
