// three's shader language without its types: they know only a part of what its nodes can do, and a shader is judged by the picture it draws.
import * as dil from 'three/tsl';
import { NodeUpdateType, type Matrix4, type Vector3, type Vector4 } from 'three/webgpu';

export const {
  Break, Discard, Fn, If, Loop, abs, acos, asin, atan, attribute, cameraPosition, ceil, clamp, cos, cross, dFdx, dFdy, dot, exp, exp2, float, floor,
  fract, instanceIndex, int, interleavedGradientNoise, inverseSqrt, ivec2, length, log, log2, max, min, mix, mod, normalize, outputStruct,
  positionGeometry, positionWorld, pow, property, reflect, screenCoordinate, screenUV, select, sign, sin, smoothstep, sqrt, step, storage, tan, texture, texture3D,
  textureStore, uint, uniformArray, uvec3, varying, varyingProperty, vec2, vec3, vec4, vertexIndex,
} = dil as unknown as Record<string, any>;

// ---- the numbers every surface reads. three keeps a copy of them for each thing it draws and compares them all at every one; here they lie in one table, which goes to the card once for each pass
const { buffer, mat4, sharedUniformGroup, uniform: kendi } = dil as unknown as Record<string, any>;
const YER = 1024, sayilar = new Float32Array(YER * 4), yazilir: (() => void)[] = [];
const tablo = buffer(sayilar, 'vec4', YER).setGroup(sharedUniformGroup('ortak', 0, NodeUpdateType.RENDER)).onRenderUpdate(() => { for (const yaz of yazilir) yaz(); });
let dolu = 0;
const ayir = (kac: number): number => {
  const i = dolu;
  if ((dolu += kac) > YER) throw new Error('The table of shared numbers is full');
  return i;
};

/** A number, a vector or a matrix that may change between two passes. It keeps its place in the table for good: whatever is made anew with the window takes `tekil`. */
export function uniform(ilk: any, tur?: string): any {
  if (tur || ilk?.isNode) return kendi(ilk, tur);
  const dortlu = ilk.isMatrix4 ? 4 : 1, i = ayir(dortlu); let deger = ilk;
  const kose = Array.from({ length: dortlu }, (_, k) => tablo.element(i + k));
  const oku = typeof ilk === 'number' ? kose[0].x : ilk.isMatrix4 ? mat4(...kose) : ilk.isVector2 ? kose[0].xy : ilk.isVector3 ? kose[0].xyz : kose[0].xyzw;
  yazilir.push(typeof ilk === 'number' ? () => { sayilar[i * 4] = deger; } : () => { (deger as Matrix4 | Vector4).toArray(sayilar, i * 4); });
  return Object.defineProperty(oku, 'value', { get: () => deger, set: (yeni) => { deger = yeni; } });
}
/** Several vectors in the same table, asked for by their number. */
export function uniformlar(hepsi: Vector3[]): { element: (kacinci: any) => any } {
  const i = ayir(hepsi.length);
  yazilir.push(() => { hepsi.forEach((v, k) => { v.toArray(sayilar, (i + k) * 4); }); });
  return { element: (kacinci) => tablo.element(kacinci.add(i)).xyz };
}
/** One of its own, that goes when its pass goes. */
export const tekil = kendi;
