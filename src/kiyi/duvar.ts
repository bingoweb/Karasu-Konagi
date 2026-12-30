// What stops a body where nothing has walls: out of the way to the nearest solid thing a wall is made across it, and along that he slides.
import { GOVDE, type Kutu } from '../yuru/dunya.ts';

const E = 0.07;  // metres: over so much the way to the nearest thing is compared to find where it lies

/** destek: how high the ground lies under a foot, or null where he does not go; uzak: metres to the nearest thing. The body is the house's own (src/yuru/govde.ts). */
export function uzakliktanDunya(destek: (x: number, y: number, ust: number) => number | null, uzak: (x: number, y: number) => number) {
  const duvar: Kutu = { cx: 0, cy: 0, c: 1, s: 0, hu: 0.5, hv: 0.5, alt: -5, ust: 5, basilir: false, kaynak: 'disari', tur: 'esya' };
  return {
    uzak, destek,
    basUstu: (): number => Infinity,
    yakinKutular: (x: number, y: number, r: number): readonly Kutu[] => {
      const d = uzak(x, y);
      if (d > r) return [];
      const gx = uzak(x + E, y) - uzak(x - E, y), gy = uzak(x, y + E) - uzak(x, y - E), g = Math.hypot(gx, gy) || 1;
      duvar.c = gx / g; duvar.s = gy / g; duvar.cx = x - duvar.c * (d + duvar.hu); duvar.cy = y - duvar.s * (d + duvar.hu);
      return [duvar];
    },
    engelMi: (): boolean => true,
    carpisir: (x: number, y: number, _z: number, r: number = GOVDE.yaricap): boolean => uzak(x, y) < r - 0.02,
  };
}
