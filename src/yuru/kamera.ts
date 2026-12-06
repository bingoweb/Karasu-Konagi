// The eye on the body: stair steps are smoothed like a person's knees take them, and walking
// gives a 10–15 mm rise and fall per step with a roll under half a degree (DESIGN §8). Reduced
// motion removes the sway and the roll; the smoothing that keeps stairs comfortable stays.
import type { Govde } from './govde.ts';

export interface Goz { x: number; y: number; z: number; yaw: number; pitch: number; roll: number }

const ADIM_BOYU = 0.72;
const SALINIM = 0.012;
const YUVARLANMA = (0.35 * Math.PI) / 180;

export class Kamera {
  private z: number;
  private genlik = 0;
  readonly goz: Goz;

  constructor(govde: Govde) {
    this.z = govde.konum.z + govde.gozYuksekligi;
    this.goz = { x: govde.konum.x, y: govde.konum.y, z: this.z, yaw: govde.yaw, pitch: govde.pitch, roll: 0 };
  }

  /** Jumps to the body's eye at once (spawning, teleports). */
  yerlestir(govde: Govde): void {
    this.z = govde.konum.z + govde.gozYuksekligi;
    this.guncelle(govde, 0, true);
  }

  guncelle(govde: Govde, dt: number, hareketiAzalt: boolean): Goz {
    const hedef = govde.konum.z + govde.gozYuksekligi;
    if (dt > 0) {
      // Exponential follow (0.07 s): a stair is felt as steps, never as a jolt; stable at any frame rate.
      this.z += (hedef - this.z) * (1 - Math.exp(-dt / 0.07));
      if (Math.abs(this.z - hedef) > 0.45) this.z = hedef;
    }
    // Never above the head room the body has.
    this.z = Math.min(this.z, govde.konum.z + govde.yukseklik - 0.08);
    const yurur = Math.hypot(govde.hiz.x, govde.hiz.y) > 0.2 && govde.yerde;
    this.genlik += ((yurur ? 1 : 0) - this.genlik) * (1 - Math.exp(-6 * dt));
    const faz = (govde.adimYolu / ADIM_BOYU) * Math.PI;
    const salinim = hareketiAzalt ? 0 : this.genlik * SALINIM * Math.abs(Math.sin(faz));
    const yuvarlanma = hareketiAzalt ? 0 : this.genlik * YUVARLANMA * Math.sin(faz);
    Object.assign(this.goz, { x: govde.konum.x, y: govde.konum.y, z: this.z + salinim, yaw: govde.yaw, pitch: govde.pitch, roll: yuvarlanma });
    return this.goz;
  }
}
