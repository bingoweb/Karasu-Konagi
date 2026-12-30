// An eye for whoever reckons light along its looks: where it is, its three axes (to the right, up, backwards), how far it sees aside and up on every metre.
import { Vector3 } from 'three/webgpu';
import { dot, float, max, normalize, screenUV, uniform, vec2 } from './tsl.ts';

export function gozKur(sayi: (v: Vector3) => any = uniform) {
  const yer = sayi(new Vector3()), sag = sayi(new Vector3(1, 0, 0)), yukari = sayi(new Vector3(0, 0, 1)), arka = sayi(new Vector3(0, -1, 0)), aci = sayi(new Vector3(0.6, 0.25, 0));
  /** Where one looks through a point of the picture; genis: how much wider than the picture the view is taken. */
  const bakis = (genis = 1, u: any = screenUV): any => {
    const x = u.x.mul(2).sub(1).mul(aci.x).mul(genis), y = float(1).sub(u.y.mul(2)).mul(aci.y).mul(genis);
    return normalize(sag.mul(x).add(yukari.mul(y)).sub(arka));
  };
  /** And back: at which point of the picture one sees what lies that way. */
  const nerede = (d: any, genis = 1): any => {
    const z = max(dot(d, arka).negate(), 1e-3), x = dot(d, sag).div(z).div(aci.x).div(genis), y = dot(d, yukari).div(z).div(aci.y).div(genis);
    return vec2(x.mul(0.5).add(0.5), float(0.5).sub(y.mul(0.5)));
  };
  return { yer, sag, yukari, arka, aci, bakis, nerede };
}
