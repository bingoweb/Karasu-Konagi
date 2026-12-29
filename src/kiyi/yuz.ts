// The face in the water of a shoe: when he bends over one, someone looks back at him out of it who does not stand there (docs/ODALAR.md, D1). The first time her eyes are closed.
import { Vector3 } from 'three/webgpu';

/** Where water stands in a shoe: its middle, its height, half its breadth and half its length. */
export type Havuz = [number, number, number, number, number];
/** What the water has to know: where the face hangs, which way it lies, whether its eyes are open, how bright it is. */
export interface Su { yer: { value: Vector3 }; sag: { value: Vector3 }; alt: { value: Vector3 }; acik: { value: number }; parlak: { value: number } }

const UZAK = 1.10, YAKIN = 1.05;            // metres: how far behind the water she is, and from how near one looks into a shoe
const BAKAR = 0.988, GITTI = 0.955;         // he looks into it within nine degrees, and has looked away beyond seventeen

export function yuzKur(su: Su, havuzlar: { once: Havuz[]; don: Havuz[] }) {
  const d = new Vector3(), S = new Vector3(), hal = { bakti: 0, kez: 0, acikta: 0, var: false, geri: 0, bekle: 0, t: NaN };
  /** She hangs where the water mirrors her straight into his eyes, her chin towards him. */
  const koy = (goz: Vector3, h: Havuz): void => {
    S.set(h[0], h[1], h[2]); d.copy(S).sub(goz).normalize(); d.z = -d.z;
    su.yer.value.copy(S).addScaledVector(d, UZAK);
    su.sag.value.set(d.y, -d.x, 0).normalize(); su.alt.value.crossVectors(su.sag.value, d).normalize(); if (su.alt.value.z > 0) su.alt.value.negate();
  };
  // the lantern lights her as it lights whatever stands there; but the water mirrors her thirteen times as strongly as it may
  const isikta = (fener: Vector3, watt: number): number => 6.5 / Math.PI * watt / (4 * Math.PI * Math.max(su.yer.value.distanceToSquared(fener), 0.12));
  /** cok: how far he has squatted; don: whether they have turned to him. Says 1 or 2 at the moment when she is there, for whoever wants to be heard then. */
  const guncelle = (t: number, goz: Vector3, bakis: Vector3, cok: number, don: boolean, fener: Vector3, watt: number): number => {
    const dt = Number.isNaN(hal.t) ? 0 : Math.min(Math.max(t - hal.t, 0), 0.1); hal.t = t; hal.bekle -= dt; let geldi = 0;
    if (hal.var) {
      d.copy(S).sub(goz).normalize(); hal.geri = d.dot(bakis) < GITTI || cok < 0.35 ? hal.geri + dt : 0;
      if (hal.geri > 0.12) { hal.var = false; hal.acikta = 0; hal.bakti = 0; hal.bekle = 1.4; } else hal.acikta = Math.min(hal.acikta + dt / (su.acik.value ? 0.30 : 1.3), 1);
    } else if (cok > 0.5 && hal.bekle <= 0 && hal.kez < (don ? 3 : 2)) {
      let en = BAKAR, bu: Havuz | null = null;
      for (const h of don ? havuzlar.don : havuzlar.once) { if (h[3] < 0.030 || Math.hypot(h[0] - goz.x, h[1] - goz.y) > YAKIN) continue; d.set(h[0], h[1], h[2]).sub(goz).normalize(); const c = d.dot(bakis); if (c > en) { en = c; bu = h; } }
      hal.bakti = bu ? hal.bakti + dt : 0;
      if (bu && hal.bakti > (hal.kez ? 0.35 : 0.9)) { koy(goz, bu); hal.kez = don ? 3 : hal.kez + 1; su.acik.value = hal.kez > 1 ? 1 : 0; hal.var = true; hal.geri = 0; geldi = hal.kez > 1 ? 2 : 1; }
    }
    const s = hal.acikta; su.parlak.value = s * s * (3 - 2 * s) * isikta(fener, watt);
    return geldi;
  };
  /** For a still: she is in the shoe nearest to a place. */
  const dur = (goz: Vector3, x: number, y: number, acik: boolean, don: boolean, fener: Vector3, watt: number): void => {
    const h = [...(don ? havuzlar.don : havuzlar.once)].sort((a, b) => Math.hypot(a[0] - x, a[1] - y) - Math.hypot(b[0] - x, b[1] - y))[0]!;
    koy(goz, h); su.acik.value = acik ? 1 : 0; su.parlak.value = isikta(fener, watt);
  };
  return { guncelle, dur, hal };
}
