// The edge of what is cut out of a picture: leaves, needles, lace. A grain that is another one in every picture decides whether a point covered in part is there, and the pictures before even it out.
import { mix, uniform } from './tsl.ts';

/** How wide the grain is, 1 as a rule (sira.ts: `daginiklik`). */
export const daginik = uniform(1);
/** The share of a point that must be covered: by the grain (0 to 1) somewhere between `az` and `cok`. */
export const kesik = (tane: any, az: number, cok: number): any => mix((az + cok) / 2, tane.mul(cok - az).add(az), daginik);
