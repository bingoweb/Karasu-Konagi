// The headlight's beam, as its reflector sends it and as the drops of the fog hand it on; the shore and the road behind it stand in the same one.
import { Vector3 } from 'three/webgpu';
import { Fn, If, acos, clamp, dot, exp, float, max, normalize, pow, sign, sqrt, vec3 } from '../goruntu/tsl.ts';
import { sayi } from '../goruntu/deneme.ts';
import type { Sahne } from './sis.ts';

/** What the drops throw on in the way it came. */
export const ONWARD = 0.864;
const RING = 5 * Math.PI / 180;
const YAYAR = sayi('yayar', 0.019);  // how far the lake's steam spreads the headlight's beam, radians to a metre of way
const MIRROR = 0.035, CAM = 0.0606;  // metres: how broad the beam is where it leaves the lamp's mirror, as the spread of a bell curve

/** From 0 to 1 between two numbers, without a corner. */
export const adim = (lo: number, hi: number, v: any) => { const t = clamp(v.sub(lo).div(hi - lo), 0, 1).toVar(); return t.mul(t).mul(float(3).sub(t.mul(2))); };

export function huzmeKur(sahne: Sahne) {
  const DESEN = sahne.lamba.desen;  // the headlight's pattern: shares of its brightest, and how wide and how high each is, per metre of way: the hot spot, its body, and what a dirty, wet glass throws about
  const uc = (v: number[]): Vector3 => new Vector3(v[0], v[1], v[2]);
  const lamba = uc(sahne.lamba.yer), yon = uc(sahne.lamba.yon).normalize(), yan = new Vector3().crossVectors(yon, new Vector3(0, 0, 1)).normalize(), dik = new Vector3().crossVectors(yan, yon);
  /** Light as broad as the glass and evenly bright, every point of which spreads over a bell curve `yayil` wide: how strong it is `yanda` from the middle, all of it together 1.
   *  The error function by Polya's formula, good to half a hundredth. */
  const duzgun = (yanda: any, yayil: any): any => {
    const g = max(yayil, 0.004).mul(Math.SQRT2).toVar(), uc_ = (x: any): any => sign(x).mul(sqrt(float(1).sub(exp(x.mul(x).mul(-4 / Math.PI)))));
    return uc_(yanda.add(CAM).div(g)).sub(uc_(yanda.sub(CAM).div(g))).div(4 * CAM);
  };
  /** The headlight as its reflector sends it, by the square of the distance. */
  const huzmesi = (siste: boolean): any => Fn(([lambadan]: any) => {
    const r = lambadan.add(vec3(yon).mul(0.07)).toVar();  // the glass lies behind the place the lamp is reckoned from: the beam begins at it
    const uzak2 = dot(r, r).add(1e-6).toVar(), ileri = dot(r, vec3(yon)).toVar(), a = dot(r, vec3(yan)).toVar(), u = dot(r, vec3(dik)).toVar();
    const disi = max(sqrt(a.mul(a).add(u.mul(u))).sub(CAM), 0).toVar(), kenar = adim(sahne.lamba.koni, 1, ileri.div(sqrt(ileri.mul(ileri).add(disi.mul(disi)).add(1e-6)))), one2 = max(ileri, 0).mul(max(ileri, 0)).toVar();
    // on its way through the steam the light is thrown a little aside again and again: so much broader per metre of way
    const yayi = siste ? clamp(ileri, 0, 4.5).mul(YAYAR).mul(float(1).sub(adim(6, 9.5, ileri))).toVar() : null, eni = (k: number): any => yayi ? sqrt(yayi.mul(yayi).add(k * k)) : float(k);
    const parlak = float(0).toVar();
    If(ileri.lessThan(1.6), () => {  // farther off one cannot tell it from a bell curve as wide
      for (const [pay_, genis, yuksek] of DESEN) parlak.addAssign(duzgun(a, max(ileri, 0).mul(eni(genis))).mul(duzgun(u, max(ileri, 0).mul(eni(yuksek)))).mul(2 * Math.PI * genis * yuksek * pay_));
    }).Else(() => {
      for (const [pay_, genis, yuksek] of DESEN) {
        const en2 = one2.mul(eni(genis).pow2()).add(MIRROR ** 2).toVar(), boy2 = one2.mul(eni(yuksek).pow2()).add(MIRROR ** 2).toVar();
        parlak.addAssign(float(genis * yuksek * pay_).div(sqrt(en2.mul(boy2))).mul(exp(a.mul(a).div(en2).add(u.mul(u).div(boy2)).mul(-0.5))));
      }
    });
    return parlak.mul(one2.add(0.01)).div(uzak2.add(0.01)).add(float(0.012).div(max(uzak2, 4 * MIRROR ** 2))).mul(kenar);
  });
  const huzme = huzmesi(false), huzmeSiste = huzmesi(true);
  /** What the drops send to the eye of a light that goes the way `gider`, next to drops that send as much to every side. */
  const damla = Fn(([gider, bakan]: any) => {
    const g_ = 0.556, a = 22, c = clamp(dot(normalize(gider), normalize(bakan)), -1, 1).toVar();
    const govde = float(0.482 * (1 - g_ * g_)).div(pow(float(1 + g_ * g_).sub(c.mul(2 * g_)), 1.5)).mul(c.mul(c).mul(a).add(1)).div(1 + a * (1 + 2 * g_ * g_) / 3);
    const geri = acos(clamp(c.negate(), -1, 1)).div(RING);
    return govde.add(exp(geri.mul(geri).negate()).mul(4 * Math.PI / 18 - 0.16)).div(1 - ONWARD);
  });
  return { lamba, yon, huzme, huzmeSiste, damla };
}
