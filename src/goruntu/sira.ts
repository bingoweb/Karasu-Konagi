// What need not be made anew for every picture takes turns; here stands whose turn it is.

/** So many pictures one round of the mirrored picture lasts: 0 its things are due, 1 its fog and its light, then it rests. */
export const AYNA_EVRE = 3;
/** Which half of the mirrored picture is due. bos: it holds nothing yet; donus: the cosine of how far he has turned since the one he looks into was drawn. Where he turns away from what it shows it does not rest, and is made whole when it would soon end. */
export function aynaSirasi(evre: number, bos: boolean, donus: number): { nesneler: boolean; isigi: boolean; sonraki: number } {
  if (bos || donus < 0.9945) return { nesneler: true, isigi: true, sonraki: 0 };
  return { nesneler: evre === 0, isigi: evre === 1, sonraki: evre === 1 && donus < 0.9986 ? 0 : (evre + 1) % AYNA_EVRE };
}

/** How wide the grain is at the edge of a leaf. donus: the cosine of how far he has turned since the last picture. Where he turns quickly, much comes into view that no picture before has shown: there the grain would stand bare, and the edge is cut almost hard. */
export function daginiklik(donus: number): number {
  const u = Math.min(Math.max((Math.acos(Math.min(Math.max(donus, -1), 1)) - 0.012) / 0.033, 0), 1);
  return 1 - 0.85 * u * u * (3 - 2 * u);
}

/** Whether something soft and slow is gathered now: for every second picture, or for the third if the second has other work to do already. */
export function seyrekKur(): (yuklu: boolean, hemen: boolean) => boolean {
  let gecen = Infinity;
  return (yuklu, hemen) => {
    const simdi = hemen || ++gecen > 2 || (gecen === 2 && !yuklu);
    if (simdi) gecen = 0;
    return simdi;
  };
}
