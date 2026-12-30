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

/** The wall of fog sinks behind him only: before the wood it stays. Metres inland, from where on it does. */
/** The first of the lanterns on the road (src/orman/gezi.ts), in the shore's metres. */
export const ORMANDA = [0.40, 12.5, 1.55] as const;
export const DURUR = [4.9, 6.6] as const;
/** How much of the wall is left at a place, `duvar` being what is left of it over the shore. */
export const kalir = (duvar: number, y: number): number => { const s = Math.min(Math.max((y - DURUR[0]) / (DURUR[1] - DURUR[0]), 0), 1); return duvar + (1 - duvar) * s * s * (3 - 2 * s); };

const HER = 0.1, YARI = 60, EN = 2 * YARI + 1, KOMSU = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]] as const;
/** In the fog he does not see what holds him. Whoever has walked against something there for a third of a second is led round it, at an easy pace and by the shortest way, until what he wished lies open again.
 *  nerede: where this holds. Asked at every picture with where he is, where he wishes to go (1 = his full pace) and how fast he was; gives back where he is led, or null while he walks by himself. */
export function dolasKur({ uzak, destek }: Pick<ReturnType<typeof uzakliktanDunya>, 'uzak' | 'destek'>, nerede: (x: number, y: number) => boolean) {
  let yol: (readonly [number, number])[] = [], durdu = 0, ux = 0, uy = 0, yer = 0, bas = [NaN, NaN] as readonly [number, number];
  // where he stands he may be wedged in: the first steps out of there need no more room than he has
  const sigar = (x: number, y: number): boolean => (uzak(x, y) > yer || (Math.hypot(x - bas[0], y - bas[1]) < 0.35 && uzak(x, y) > uzak(...bas) - 0.004)) && destek(x, y, 1e3) !== null;
  const acik = (x: number, y: number, px: number, py: number): boolean => { const n = Math.ceil(Math.hypot(px - x, py - y) / 0.05); for (let i = 1; i <= n; i++) if (!sigar(x + (px - x) * i / n, y + (py - y) * i / n)) return false; return true; };
  /** The shortest way to where he has come 0.8 m on. */
  const bul = (x: number, y: number): (readonly [number, number])[] => {
    const once = new Int32Array(EN * EN).fill(-1), orta = YARI * EN + YARI, sira = [orta]; once[orta] = orta;
    for (let k = 0; k < sira.length; k++) {
      const s = sira[k]!, a = s % EN - YARI, b = Math.floor(s / EN) - YARI;
      if ((a * ux + b * uy) * HER > 0.8) { const geri = []; for (let q = s; q !== orta; q = once[q]!) geri.push([x + (q % EN - YARI) * HER, y + (Math.floor(q / EN) - YARI) * HER] as const); return geri.reverse(); }
      for (const [i, j] of KOMSU) { const p = s + j * EN + i; if (Math.abs(a + i) <= YARI && Math.abs(b + j) <= YARI && once[p] === -1 && sigar(x + (a + i) * HER, y + (b + j) * HER)) { once[p] = s; sira.push(p); } }
    }
    return [];
  };
  return (x: number, y: number, wx: number, wy: number, hiz: number, dt: number): readonly [number, number] | null => {
    const w = Math.hypot(wx, wy);
    if (w < 0.3 || !nerede(x, y)) { yol = []; durdu = 0; return null; }
    if (yol.length && (wx * ux + wy * uy) / w < 0.8) yol = [];
    if (!yol.length) {
      durdu = hiz < 0.35 * w ? durdu + dt : 0;
      if (durdu < 0.35) return null;
      durdu = -0.6; ux = wx / w; uy = wy / w; bas = [x, y];
      for (yer = GOVDE.yaricap + 0.005; yer > 0.2 && !yol.length; yer -= 0.02) yol = bul(x, y);  // and what he has squeezed in by lets him out
      yer += 0.02;  // no way at all: he may try again in a second
      if (!yol.length) return null;
    }
    let i = Math.min(yol.length, 15) - 1; while (i > 0 && !acik(x, y, ...yol[i]!)) i--;
    yol.splice(0, i); const [px, py] = yol[0]!, d = Math.hypot(px - x, py - y);
    if (d < 0.12) yol.shift();
    return d ? [(px - x) / d * 0.6, (py - y) / d * 0.6] : null;
  };
}
