// The visitor's body: a 0.25 m disc that walks, steps, ducks and falls on the plan's floors.
import { diskKutu, GOVDE, type Dunya, type GovdeDurumu, type Konum } from './dunya.ts';

export { GOVDE } from './dunya.ts';

/** One frame of intent, the same from keyboard, touch or a test walker. */
export interface Girdi {
  /** -1 back … 1 forward. */
  ileri: number;
  /** -1 left … 1 right. */
  yan: number;
  egil: boolean;
  hizli: boolean;
}

const ALT_ADIM = 0.05;

export class Govde implements GovdeDurumu {
  readonly konum: Konum;
  /** Compass bearing of the view: 0 north (+y), π/2 east (+x). */
  yaw: number;
  /** Up and down look, radians. */
  pitch = 0;
  readonly hiz = { x: 0, y: 0 };
  yukseklik: number = GOVDE.ayakta;
  yerde = true;
  private dusmeHizi = 0;
  /** Distance walked on the ground, for the step rhythm of the camera. */
  adimYolu = 0;

  private readonly dunya: Dunya;

  constructor(dunya: Dunya, baslangic: Konum, yaw = 0) {
    this.dunya = dunya;
    this.konum = { ...baslangic };
    this.yaw = yaw;
    const z = dunya.destek(baslangic.x, baslangic.y, baslangic.z + GOVDE.basamak);
    if (z === null) throw new Error(`Başlangıçta zemin yok: (${baslangic.x}, ${baslangic.y}, ${baslangic.z})`);
    this.konum.z = z;
    this.yukseklik = Math.min(GOVDE.ayakta, dunya.basUstu(this.konum.x, this.konum.y, z, GOVDE.yaricap) - 0.03);
  }

  get gozYuksekligi(): number { return this.yukseklik - GOVDE.gozPayi; }

  adim(dt: number, girdi: Girdi): void {
    if (dt <= 0) return;
    const { dunya, konum } = this;

    // Height: stand or crouch, never through the ceiling.
    const bas = dunya.basUstu(konum.x, konum.y, konum.z, GOVDE.yaricap) - 0.03;
    const hedefYukseklik = Math.min(girdi.egil ? GOVDE.egik : GOVDE.ayakta, bas);
    const fark = hedefYukseklik - this.yukseklik;
    const adimH = 2.4 * dt;
    this.yukseklik = Math.min(bas, this.yukseklik + Math.max(-adimH, Math.min(adimH, fark)));
    this.yukseklik = Math.max(GOVDE.egik, this.yukseklik);

    // Walking speed with human start and stop (DESIGN §8: 0.25 s up, 0.18 s down).
    const egik = this.yukseklik < (GOVDE.egik + GOVDE.ayakta) / 2;
    const enHiz = egik ? GOVDE.egikHiz : girdi.hizli ? GOVDE.hizli : GOVDE.yurume;
    let ileri = girdi.ileri, yan = girdi.yan;
    const boy = Math.hypot(ileri, yan);
    if (boy > 1) { ileri /= boy; yan /= boy; }
    const fx = Math.sin(this.yaw), fy = Math.cos(this.yaw);
    const istenenX = (fx * ileri + fy * yan) * enHiz;
    const istenenY = (fy * ileri - fx * yan) * enHiz;
    const dx = istenenX - this.hiz.x, dy = istenenY - this.hiz.y;
    const hizlaniyor = Math.hypot(istenenX, istenenY) > Math.hypot(this.hiz.x, this.hiz.y);
    const sinir = (GOVDE.yurume / (hizlaniyor ? GOVDE.hizlanma : GOVDE.yavaslama)) * dt;
    const d = Math.hypot(dx, dy);
    if (d <= sinir) { this.hiz.x = istenenX; this.hiz.y = istenenY; } else { this.hiz.x += (dx / d) * sinir; this.hiz.y += (dy / d) * sinir; }

    // Move in small sub-steps so no wall is ever skipped.
    const yolX = this.hiz.x * dt, yolY = this.hiz.y * dt;
    const n = Math.max(1, Math.ceil(Math.hypot(yolX, yolY) / ALT_ADIM));
    const x0 = konum.x, y0 = konum.y;
    for (let i = 0; i < n; i++) {
      const sx = yolX / n, sy = yolY / n;
      if (this.kay(sx, sy)) continue;
      if (Math.abs(sx) > 1e-9 && this.kay(sx, 0)) continue;
      if (Math.abs(sy) > 1e-9) this.kay(0, sy);
    }
    // What was actually walked becomes the speed: no push builds up against a wall.
    this.hiz.x = (konum.x - x0) / dt;
    this.hiz.y = (konum.y - y0) / dt;

    // Vertical: snap down short steps, fall the rest.
    const zemin = dunya.destek(konum.x, konum.y, konum.z + 1e-6);
    if (zemin === null) {
      this.yerde = false;
    } else if (this.yerde && konum.z - zemin <= GOVDE.inis) {
      konum.z = zemin;
    } else if (konum.z > zemin) {
      this.yerde = false;
      this.dusmeHizi -= GOVDE.yercekimi * dt;
      konum.z = Math.max(zemin, konum.z + this.dusmeHizi * dt);
      if (konum.z === zemin) { this.yerde = true; this.dusmeHizi = 0; }
    } else {
      this.yerde = true;
      this.dusmeHizi = 0;
    }
    if (this.yerde) this.adimYolu += Math.hypot(konum.x - x0, konum.y - y0);
  }

  /** Tries one sub-step; slides off what it touches. True when the body moved. */
  private kay(dx: number, dy: number): boolean {
    const { dunya, konum } = this;
    const r = GOVDE.yaricap;
    let x = konum.x + dx, y = konum.y + dy;
    const yeniZ = dunya.destek(x, y, konum.z + GOVDE.basamak);
    if (yeniZ === null || yeniZ < konum.z - GOVDE.dusme) return false;
    const z = Math.max(konum.z, yeniZ);
    for (let tur = 0; tur < 4; tur++) {
      let itildi = false;
      for (const k of dunya.yakinKutular(x, y, r + 0.05)) {
        if (!dunya.engelMi(k, z)) continue;
        const temas = diskKutu(k, x, y, r);
        if (!temas) continue;
        x += temas.nx * (temas.derinlik + 1e-5);
        y += temas.ny * (temas.derinlik + 1e-5);
        itildi = true;
      }
      if (!itildi) break;
    }
    if (Math.hypot(x - konum.x, y - konum.y) < 1e-7) return false;
    if (Math.hypot(x - konum.x, y - konum.y) > Math.hypot(dx, dy) + 0.02) return false;
    if (dunya.carpisir(x, y, z)) return false;
    const sonZ = dunya.destek(x, y, konum.z + GOVDE.basamak);
    if (sonZ === null || sonZ < konum.z - GOVDE.dusme) return false;
    if (dunya.basUstu(x, y, Math.max(konum.z, sonZ), r) < GOVDE.egik + 0.03) return false;
    konum.x = x;
    konum.y = y;
    if (sonZ > konum.z) { konum.z = sonZ; this.yerde = true; this.dusmeHizi = 0; }
    return true;
  }
}
