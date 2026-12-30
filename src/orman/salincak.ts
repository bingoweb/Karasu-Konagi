// The empty swing on the hollow tree's limb (docs/ODALAR.md, D2). It swings as weight and rope make it swing; but as long as he is near and looks at it, it stays up where it had come to a stop, as if somebody held it. Pure reckoning: nothing here draws.

/** Where the limb carries it: its middle between the two ropes, metres; the road's direction there; how far along the road and to the left it hangs (araclar/orman/salincak: koy.py). */
export const SALINCAK = { x: 1.22, y: 27.722, z: 6.322, tx: -0.1488, ty: 0.9889, s: 38.6, sol: -1.95 } as const;
/** From the limb down to the seat, metres; half the seat's width. */
export const IPI = 3.77, YARISI = 0.28;
// a seat of three kilograms on two ropes that weigh one each: the simple pendulum that beats as fast is this long
const UZUN = (3 * IPI ** 2 + 2 * 3.5 ** 2 / 3) / (3 * IPI + 2 * 1.75), W2 = 9.81 / UZUN;
const UZAKTA = 0.15, YAKINDA = 0.36;     // radians to either side: when nobody is near, and as he comes up to it
const TUTAR = 4.6, BAKAR = 0.5, BIRAKIR = 0.8;  // metres: so near it is held; the cosine within which he has it before his eyes; seconds he must have looked elsewhere
/** One full swing to and fro, seconds. */
export const SURE = 2 * Math.PI / Math.sqrt(W2);

/** Where the seat is when the ropes stand so far (radians, ahead along the road) from hanging straight. */
export const oturak = (aci: number): { x: number; y: number; z: number } => { const u = IPI * Math.sin(aci); return { x: SALINCAK.x + SALINCAK.tx * u, y: SALINCAK.y + SALINCAK.ty * u, z: SALINCAK.z - IPI * Math.cos(aci) }; };
/** How much of the way to it is free, wherever in its path the seat may be. */
export const salincagaUzak = (x: number, y: number): number => {
  const dx = x - SALINCAK.x, dy = y - SALINCAK.y, u = dx * SALINCAK.tx + dy * SALINCAK.ty, v = dy * SALINCAK.tx - dx * SALINCAK.ty, en = IPI * Math.sin(YAKINDA) + 0.12;
  return Math.hypot(Math.max(Math.abs(u) - en, 0), Math.max(Math.abs(v) - YARISI, 0)) - 0.06;
};

export type SalincakSesi = 'gicir' | 'durur' | null;
export function salincakKur(aci = -UZAKTA, hiz = 0) {
  let tutulan = false, bakmadi = 0, tutuldu = 0;
  return {
    get aci(): number { return aci + (tutulan ? 0.004 * Math.sin(2 * Math.PI * tutuldu / 7) : 0); },
    /** Somebody holds it. */
    get tutulan(): boolean { return tutulan; },
    /** One moment: his eyes, what way they look (a unit vector on the ground plan). It creaks at the end of every swing, where the ropes give. */
    simdi(dt: number, x: number, y: number, bx: number, by: number): SalincakSesi {
      const o = oturak(aci), dx = o.x - x, dy = o.y - y, u = Math.hypot(dx, dy), bakar = u < 0.3 || (dx * bx + dy * by) / u > BAKAR, onde = dx * SALINCAK.tx + dy * SALINCAK.ty;
      bakmadi = bakar ? 0 : bakmadi + dt;
      if (tutulan) {
        tutuldu += dt; if (bakmadi < BIRAKIR && u < TUTAR + 1.5) return null;
        tutulan = false; hiz = 0; return 'gicir';
      }
      const yakin = Math.min(Math.max((14 - u) / 8, 0), 1), en = UZAKTA + (YAKINDA - UZAKTA) * yakin, hedef = 1 - Math.cos(en), n = Math.max(1, Math.ceil(dt / 0.008)), h = dt / n;
      let ses: SalincakSesi = null;
      for (let i = 0; i < n; i++) {
        // what the air and the ropes take from it somebody gives back, a little at every swing
        const guc = (1 - Math.cos(aci) + hiz * hiz / (2 * W2)) / hedef - 1, once = hiz;
        hiz += (-W2 * Math.sin(aci) - hiz * Math.min(Math.max(0.5 * guc, -0.4), 0.12)) * h; aci += hiz * h;
        if (once * hiz < 0) {  // the end of a swing
          ses = 'gicir';
          if (bakar && u < TUTAR && aci * onde > 0) { tutulan = true; tutuldu = 0; hiz = 0; return 'durur'; }  // away from him, up there, it stays
        }
      }
      return ses;
    },
  };
}
