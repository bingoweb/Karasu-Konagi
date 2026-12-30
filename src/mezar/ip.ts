// The red cord that binds the forty boards: now and then somebody draws at its other end, and it rises from board to board, straight, trembling, and falls slack again.
import { attribute, float, select, sin, smoothstep, uniform, vec3 } from '../goruntu/tsl.ts';

/** From one board to the next the pull needs so long; over so many of them it is felt. */
export const GECIKME = 0.28, ONCE = 5;
export const cekilis = { sn: uniform(99), son: uniform(0) };  // seconds since it began; the board where it began, from there toward the first grave

/** How far a point of the cord is lifted (ip_bag.py: between which boards it hangs, and how far it is from straight). */
export const kalkis = (): any => {
  const o = attribute('orta', 'vec4') as any, kacinci = cekilis.son.sub(o.x), t = cekilis.sn.sub(kacinci.mul(GECIKME)), gergin = smoothstep(0, 0.16, t).mul(float(1).sub(smoothstep(1.3, 2.6, t))).mul(select(kacinci.lessThan(-0.5).or(kacinci.greaterThan(ONCE + 0.5)), float(0), float(1)));
  return vec3(0, 0, o.y.mul(gergin).mul(float(0.88).add(sin(t.mul(58)).mul(0.07).mul(smoothstep(1.1, 0.1, t)))));
};
