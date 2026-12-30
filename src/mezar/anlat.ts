// A walk past the forty graves that is told and not walked: for the developer's window and its tools; it is not a part of the game.
import type { Girdiler } from '../giris/girdi.ts';
import type { Govde } from '../yuru/govde.ts';
import type { mezarlikKur } from './gezi.ts';

type Uc = readonly [number, number, number];
const kis = (v: number, en: number): number => Math.min(Math.max(v, -en), en), don = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));
const SONDA: readonly (readonly [number, Uc])[] = [[3.5, [21.2, 147, 7]], [5, [21.15, 143.5, 5.2]], [4, [21.8, 148, 6.9]], [3, [21, 130, 7]], [4, [21.2, 143.9, 6.2]]];  // at the foot of the last: how many seconds, and what he looks at

export function anlatKur(yol: Pick<ReturnType<typeof mezarlikKur>, 'yol' | 'nerede' | 'uzunluk'>, yerden: (x: number, y: number) => number) {
  const durum: Girdiler['durum'] = { ileri: 0, yan: 0, egil: false, hizli: false };
  let i = 1, once = NaN, hy = 0, hp = 0, son = -1, kalan = 2;
  return {
    girdiler: { durum, bakisAl: () => ({ x: 0, y: 0 }) } satisfies Pick<Girdiler, 'durum' | 'bakisAl'>,
    /** One moment, before the walker himself has it. */
    simdi(t: number, govde: Govde): void {
      const dt = Number.isNaN(once) ? 0 : t - once, { x, y } = govde.konum; once = t;
      if (son < 0 && kalan > 0) kalan -= dt; else if (son >= 0 && son < SONDA.length && (kalan -= dt) <= 0) { son++; kalan = SONDA[son]?.[0] ?? 0; }
      while (i < yol.yol.length - 1 && Math.hypot(yol.yol[i]![0] - x, yol.yol[i]![1] - y) < 0.7) i++;
      const h = yol.yol[i]!, vardi = i === yol.yol.length - 1 && Math.hypot(h[0] - x, h[1] - y) < 0.18;
      if (vardi && son < 0) { son = 0; kalan = SONDA[0]![0]; }
      const cikar = son >= SONDA.length, durur = son < 0 ? kalan > 0 && i < 3 : !cikar, git = cikar ? [h[0] - 0.6, h[1] - 6] as const : h, ileri = yol.yol[Math.min(i + 2, yol.yol.length - 1)]!;
      const [bx, by, bz] = son < 0 ? (kalan > 0 ? [-20.6, 140.5, 6.9] : i > 38 ? [21.2, 143.9, 6.8] : [ileri[0], ileri[1], yerden(...ileri) + 0.75]) as Uc : SONDA[son]?.[1] ?? [git[0], git[1], 7.6];
      const goz = yerden(x, y) + 1.62, yon = Math.atan2(bx - x, by - y), egim = Math.atan2(bz - goz, Math.hypot(bx - x, by - y));
      hy += (kis(don(yon - govde.yaw) * 3.2, 1.9) - hy) * (1 - Math.exp(-dt * 6)); hp += (kis((egim - govde.pitch) * 3.2, 1.2) - hp) * (1 - Math.exp(-dt * 6));
      govde.yaw += hy * dt; govde.pitch += hp * dt;
      const a = Math.atan2(git[0] - x, git[1] - y) - govde.yaw, w = durur ? 0 : 1;
      durum.ileri = Math.cos(a) * w; durum.yan = Math.sin(a) * w;
    },
  };
}
