// A simulated visitor for the walks: it steers the real body with the same input a keyboard gives.
import type { Dunya } from '../../src/yuru/dunya.ts';
import { Govde, type Girdi } from '../../src/yuru/govde.ts';
import type { Denetci } from './denetci.ts';

export const BOS_GIRDI: Girdi = { ileri: 0, yan: 0, egil: false, hizli: false };

export interface Gezgin { dunya: Dunya; govde: Govde; denetci: Denetci; hz: number; zaman: number }

export function adimAt(g: Gezgin, girdi: Girdi, etiket: string): void {
  const dt = 1 / g.hz;
  g.govde.adim(dt, girdi);
  g.dunya.adim(dt, [g.govde]);
  g.denetci.adim(g.govde, dt, etiket);
  g.zaman += dt;
}

/** Faces (x, y) and walks to it; true when the body's centre is within 0.2 m. */
export function yuru(g: Gezgin, x: number, y: number, etiket: string, egil = false, sinir = 40): boolean {
  let enIyi = Infinity;
  let sonIlerleme = g.zaman;
  const bitis = g.zaman + sinir;
  while (g.zaman < bitis) {
    const dx = x - g.govde.konum.x;
    const dy = y - g.govde.konum.y;
    const d = Math.hypot(dx, dy);
    if (d < 0.2) return true;
    if (d < enIyi - 0.05) { enIyi = d; sonIlerleme = g.zaman; }
    if (g.zaman - sonIlerleme > 4) return false;
    g.govde.yaw = Math.atan2(dx, dy);
    adimAt(g, { ileri: Math.min(1, d / 0.6 + 0.25), yan: 0, egil, hizli: false }, etiket);
  }
  return false;
}

export function bekle(g: Gezgin, sure: number, etiket: string): void {
  const bitis = g.zaman + sure;
  while (g.zaman < bitis) adimAt(g, BOS_GIRDI, etiket);
}
