// Leaves lie over leaves many deep, and only the foremost is seen: so each thing only writes down what it is, on three sheets, and what is left at the end is lit once.
// The sheets: (0) the light itself where a thing was lit at once; else its shape's direction, its kind and the finer part of the distance; always how far off. (1) colour, roughness; nothing: lit at once.
// (2) which way it faces, a place that each kind uses for its own and how it mirrors, how open it lies to the sky.
import { Vector4, type QuadMesh, type Texture } from 'three/webgpu';
import type { Yuzey } from '../kiyi/isik.ts';
import { UZAK } from './cizer.ts';
import { tam } from './film.ts';
import { gozKur } from './goz.ts';
import { Discard, Fn, abs, clamp, dFdx, dFdy, dot, floor, fract, float, int, interleavedGradientNoise, ivec2, max, min, normalize, outputStruct, positionWorld, property, screenCoordinate, select, sqrt, texture, uniform, uniformArray, vec2, vec3, vec4, exp2, If } from './tsl.ts';

type Dort = [number, number, number, number];
const isaret = (x: any): any => select(x.greaterThanEqual(0), 1, -1);
const katla = (n: any): any => { const q = n.div(abs(n.x).add(abs(n.y)).add(abs(n.z))).toVar(); return select(q.z.greaterThanEqual(0), q.xy, vec2(float(1).sub(abs(q.y)).mul(isaret(q.x)), float(1).sub(abs(q.x)).mul(isaret(q.y)))); };
const ac = (e: any): any => { const z = float(1).sub(abs(e.x)).sub(abs(e.y)).toVar(), t = clamp(z.negate(), 0, 1); return normalize(vec3(e.x.sub(isaret(e.x).mul(t)), e.y.sub(isaret(e.y).mul(t)), z)); };
/** A number that is the same for all of a kind, though it may be written as a node. */
export const sayisi = (e: any, yok: number): number => (e === undefined ? yok : typeof e === 'number' ? e : (e.value ?? e.node?.value) as number);

/** What one reads off the sheets: where the point lies, how far off (log2), what its kind says, and everything the light asks of it. `ucte` and `dortte` are as they were written. */
export interface Okunan { p: any; L: any; tur: any; n: any; duz: any; renk: any; puruz: any; f0: any; ucte: any; dortte: any }

/** uzagi: how far off a point is, as log2 of metres; kare: which of the pictures drawn one upon the other this is. */
export function yaprakKur(ilk: Texture, uzagi: (p: any) => any, kare: any) {
  const y1 = property('vec4', 'yuzeyBir'), y2 = property('vec4', 'yuzeyIki'), turler: string[] = [], tur = Array.from({ length: 32 }, () => new Vector4(0, 1, 0, 0)), turOku = uniformArray(tur, 'vec4');
  /** What is the same for all of a kind (what goes through it, how it mirrors aslant, how far its light reaches round) stands in a list; which line of it. */
  const turu = (...v: Dort): number => {
    const ad = v.join();
    if (v.some((x) => typeof x !== 'number')) throw new Error(`Not the same for all of a kind: ${ad}`);
    let i = turler.indexOf(ad); if (i < 0) { i = turler.push(ad) - 1; if (i > 30) throw new Error('Too many kinds of surface'); tur[i + 1]!.set(...v); }
    return i + 1;
  };
  const yazdir = (y: Yuzey, cinsi: any, ucte: any, dortte: any): any => {
    const n = normalize(y.n).toVar(), dx = dFdx(n), dy = dFdy(n), kat = min(dot(dx, dx).add(dot(dy, dy)).mul(0.5), 0.18), p4 = y.puruz.mul(y.puruz).mul(y.puruz).mul(y.puruz), tane = interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238))).toVar(), sapma = tane.sub(0.5);
    y1.assign(vec4(sqrt(max(y.renk, 0)).add(sapma.div(255)), clamp(sqrt(sqrt(p4.add(kat))), 0.02, 1)));
    y2.assign(vec4(katla(n), ucte.add(clamp(vec3(y.f0).y.mul(8), 0, 0.97)), dortte));
    const L = uzagi(y.p).mul(128).toVar();
    return vec4(katla(y.duz ?? n), fract(L).mul(0.97).add(cinsi), floor(L).div(128));
  };
  /** What a thing's shader gives, with the sheets beside it. */
  const cikti = (isigi: any): any => outputStruct(isigi, y1, y2);
  /** What reads the sheets again and lights them: for his own eye, and for the one that hangs under the lake. bakan: where that eye is and how it looks; kay: by how much the picture was shifted, for the smoothing over many, and how large it is. */
  const okuyan = (isikla: (o: Okunan, goz: any) => any) => {
    const yuzeyler = [0, 1, 2].map(() => texture(ilk)), kay = uniform(new Vector4()), bakan = gozKur();
    /** Where the point lies that is seen here, L being how far off it is. */
    const noktasi = (L: any): any => { const u = screenCoordinate.xy.div(kay.zw).toVar(); return bakan.yer.add(normalize(bakan.sag.mul(u.x.mul(2).sub(1).add(kay.x).mul(bakan.aci.x)).add(bakan.yukari.mul(float(1).sub(u.y.mul(2)).add(kay.y).mul(bakan.aci.y))).sub(bakan.arka)).mul(exp2(L))); };
    /** The light on what is foremost at each point of the picture. */
    const aydinlat = (): any => {
      const at = ivec2(screenCoordinate.xy), [a, b, c] = yuzeyler.map((s) => s.load(at).toVar()) as [any, any, any], out = a.toVar();
      If(b.w.greaterThan(0.01).and(a.w.lessThan(Math.log2(UZAK) - 0.01)), () => {
        const L = a.w.add(fract(a.z).div(0.97 * 128)).toVar(), t = turOku.element(int(floor(a.z))).toVar();
        out.assign(isikla({ p: noktasi(L), L, tur: t, n: ac(c.xy), duz: ac(a.xy), renk: b.xyz.mul(b.xyz), puruz: b.w, f0: vec3(fract(c.z).div(8)), ucte: floor(c.z).toVar(), dortte: c.w }, bakan.yer));
      });
      return out;
    };
    /** Whether something stands before that place: for what is laid over the finished light, a flame, a pane of glass. */
    const arkada = (p: any): any => {
      const at = ivec2(screenCoordinate.xy), a = yuzeyler[0]!.load(at).toVar(), L = a.a.add(select(yuzeyler[1]!.load(at).a.greaterThan(0.01), fract(a.z).div(0.97 * 128), 0)).toVar();
      return L.add(max(L, 0).mul(0.0005).add(0.001)).lessThan(uzagi(p));  // the sheets keep a far distance less exactly than a near one
    };
    /** The light of a thing that wrote down only its place (yeri): reckoned once at every point where it is seen. isigi: from where it lies and where the eye is. */
    const kendi = (kacinci: number, isigi: (p: any, goz: any) => any): QuadMesh => tam(() => {
      const at = ivec2(screenCoordinate.xy), a = yuzeyler[0]!.load(at).toVar(), b = yuzeyler[1]!.load(at).toVar(), out = vec4(0).toVar();
      // four points are always reckoned together, for how fast things change from one to the next: where one of them is seen, all four are
      const o = select(b.w.lessThan(0.01).and(abs(b.y.mul(255).sub(kacinci)).lessThan(0.5)), 1, 0).toVar(), yan = max(o, abs(dFdx(o)), abs(dFdy(o))).toVar(), biri = max(yan, abs(dFdx(yan)), abs(dFdy(yan))).toVar();
      If(o.lessThan(0.5), () => { Discard(); });
      If(biri.greaterThan(0.5), () => { out.assign(isigi(noktasi(a.w.add(fract(a.z).div(0.97 * 128))).toVar(), bakan.yer)); });
      return out;
    });
    return { aydinlat, arkada, kay, yuzeyler, bakan, kendi };
  };
  /** What a thing gives that is lit by a pass of its own (kendi): where it lies, and which it is (1 to 255; it may be another from place to place). */
  const yeri = (kacinci: any): any => cikti(Fn(() => {
    const L = uzagi(positionWorld).mul(128).toVar(); y1.assign(vec4(0, float(kacinci).div(255), 0, 0)); y2.assign(vec4(0));
    return vec4(0, 0, fract(L).mul(0.97), floor(L).div(128));
  })());
  return { turu, yazdir, cikti, okuyan, yeri };
}
