// The headlight that still burns, on what is left of its battery (blender/kaba/kiyi.py, burns).

/** When it is out: from a moment to a moment; the last of them may never end. */
export type Sonuk = [number, number][];

/** What the headlight gives at a moment, against a full battery: the lake is emptying it, so it breathes, and now and then its wire lets go for a blink. With too little current it burns
 *  weaker and redder. Never more than three flashes in a second: more can harm. */
export function yanis(t: number, ampul: readonly number[], volt: number, sonuk: Sonuk): [number, number, number] {
  let v = volt * (1 - 0.025 * (Math.sin(7.1 * t) + Math.sin(11.3 * t + 1.7) + Math.sin(3.7 * t + 0.4)) / 3);
  for (const [a, b] of sonuk) {
    if (a <= t && t < b) v = 0;
    else if (b <= t && t < b + 0.45) v *= 0.8 + 0.18 * (t - b) / 0.45 + 0.04 * Math.sin(17 * (t - b));
    else if ((a - 0.62 < t && t < a - 0.54) || (a - 0.27 < t && t < a - 0.16)) v *= 0.86;
  }
  const kanal = (i: number, us: number): number => (v ? (ampul[i] ?? 0) * v ** (us + 3.4) : 0);
  return [kanal(0, 0), kanal(1, 0.9), kanal(2, 2.2)];
}
