// The night sky as an eye sees it: a real clouded sky, taken down to night by blender/kaba/gece.py, one number for every way one looks.
import { ClampToEdgeWrapping, DataTexture, HalfFloatType, LinearFilter, NoColorSpace, RedFormat, RepeatWrapping } from 'three/webgpu';
import { asin, atan, clamp, float, fract, pow, texture, vec2, vec3 } from '../goruntu/tsl.ts';
import { KOK, ikili } from './kok.ts';

const EN = 2048, BOY = 640, ALT = -3 * Math.PI / 180;  // from three degrees under the horizon up
const RENK = [0.62 * 0.66, 0.78 * 0.85, 1.0] as const;

export async function gokKur(v = KOK) {
  const t = new DataTexture(new Uint16Array(await ikili(`${v}gok.bin`)), EN, BOY, RedFormat, HalfFloatType);
  t.wrapS = RepeatWrapping; t.wrapT = ClampToEdgeWrapping; t.minFilter = t.magFilter = LinearFilter; t.unpackAlignment = 1; t.colorSpace = NoColorSpace; t.needsUpdate = true;
  const oku = texture(t);
  /** What one sees of it that way (a length of one). */
  return (d: any): any => {
    const el = asin(clamp(d.z, -1, 1)).sub(ALT).div(Math.PI / 2 - ALT);
    return vec3(...RENK).mul(oku.sample(vec2(fract(atan(d.y, d.x).div(2 * Math.PI)), pow(clamp(el, 0, 1), float(1 / 1.5)))).level(0).r);
  };
}
