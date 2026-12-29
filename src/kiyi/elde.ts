// Where the lantern is and how it hangs: on its branch, on the mud, or in his left hand, where it swings with his steps as far as a pendulum of its length does.
import { Matrix4, Vector3 } from 'three/webgpu';
import type { tasinanKur } from './cizim.ts';
import type { Tutus } from './gezi.ts';
import { TEL } from './kol.ts';

const ADIM = 0.68;             // metres: one step
const SONU = 2.801, DIK = 0.06;  // radians: where the wire handle comes to rest against the tank; how he holds it

interface Kol { uzat: (goz: Vector3, bas: number, tut: Vector3, yana: number) => Matrix4; goster: (gorunur: boolean) => void }
interface Yol { tutus: (t: number) => Tutus; elinde: (t: number) => boolean; fener: (t: number, elinde: Matrix4) => { yer: Matrix4; watt: number; yerde: boolean } }

export function eldeKur(fener: { koy: (m: Matrix4) => void }, esya: { tasi: (m: Matrix4, dusen?: number) => void }, kol: Kol, tasinan: ReturnType<typeof tasinanKur>, golgesi: { value: number }, sapDustu: (yer: Vector3) => void) {
  const onun = new Matrix4(), sallan = new Matrix4(), yumruk = new Vector3(), sonYer = new Vector3(NaN, 0, 0), sap = { aci: DIK, hiz: 0, t: NaN };
  let adimda = 0, gidis = 0;
  /** The wire handle: how far it has fallen. Let go, it falls about its ears until it strikes the tank. */
  const sapDuser = (t: number, yerde: boolean): number => {
    const dt = Math.min(Math.max(t - sap.t, 0) || 0, 0.05); sap.t = t;
    if (!yerde) { sap.aci += (DIK - sap.aci) * Math.min(1, dt / 0.06); sap.hiz = 0; return sap.aci > DIK + 0.001 ? -sap.aci : 0; }  // his hand has it, or the branch
    sap.hiz += 98 * Math.sin(sap.aci) * dt; sap.aci += sap.hiz * dt;  // a hoop of wire about its ears: g over two thirds of its height
    if (sap.aci > SONU) { if (sap.hiz > 4) sapDustu(new Vector3().setFromMatrixPosition(onun)); sap.aci = SONU; sap.hiz *= -0.22; if (Math.abs(sap.hiz) < 0.8) sap.hiz = 0; }
    return -sap.aci;
  };
  return {
    /** It stands there: x, y, z of its foot, turned by so many degrees; its handle has long fallen. */
    dursun([x, y, z, aci]: readonly number[]): void { golgesi.value = 0; onun.makeRotationZ(aci! * Math.PI / 180).setPosition(x!, y!, z!); fener.koy(onun); esya.tasi(onun, -SONU); },
    /** One moment of it. yer, arka: his eyes; tut: where he holds his fist; yol: who walks, if anybody does. Gives back how bright it burns (null: as it did) and how far it has swung aside. */
    simdi(t: number, k: number, yer: Vector3, arka: Vector3, tut: Tutus, yol: Yol | null): { watt: number | null; salinim: number } {
      const [on, sol, alt] = tut, bas = Math.atan2(-arka.y, -arka.x), c = Math.cos(bas), s = Math.sin(bas), elinde = !yol || yol.elinde(t);
      const gitti = Number.isNaN(sonYer.x) ? 0 : Math.hypot(yer.x - sonYer.x, yer.y - sonYer.y); sonYer.copy(yer);
      adimda += gitti / ADIM * Math.PI; gidis += (Math.min(gitti * 60, 1.2) - gidis) * 0.05;
      const ileri = 0.075 * gidis * Math.sin(adimda + 0.6) + 0.010 * Math.sin(5.3 * t), yana = 0.030 * gidis * Math.sin(0.5 * adimda) + 0.006 * Math.sin(4.7 * t + 1);  // a stride forth, a stride back
      yumruk.set(yer.x + c * on - s * sol, yer.y + s * on + c * sol, yer.z - alt + 0.012 * gidis * Math.sin(2 * adimda + 0.8));
      onun.copy(kol.uzat(yer, bas, yumruk, yana)).multiply(sallan.makeRotationX(ileri)).multiply(sallan.makeTranslation(0, 0, -TEL));  // the wire turns in his fist
      let yerde = false, watt: number | null = null;
      if (yol) {
        const f = yol.fener(t, onun); onun.copy(f.yer); watt = f.watt; yerde = f.yerde;
        if (elinde) kol.uzat(yer, bas, yumruk.set(0, 0, TEL).applyMatrix4(onun), 0.4 * yana);  // on its way from the branch or the mud his hand is where the wire is
      }
      kol.goster(elinde); golgesi.value = elinde ? 1 : 0; tasinan.yakin.value = elinde && k > 0 ? 0.95 : 0;
      tasinan.nasil.value.copy(onun).invert().premultiply(tasinan.once); tasinan.once.copy(onun);
      fener.koy(onun); esya.tasi(onun, sapDuser(t, yerde));
      return { watt, salinim: elinde ? yana : 0 };
    },
  };
}
