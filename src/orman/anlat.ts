// A walk along the forest road that is told and not walked: where he goes, where he stands still and what he looks at there. For the developer's films of the road; it is not a part of the game.
import type { Girdiler } from '../giris/girdi.ts';
import type { Govde } from '../yuru/govde.ts';
import { BASLIK, type Cizgi, type Yer } from './gezi.ts';

/** Metres along, how many seconds he stands there, what he looks at (metres along, to the left, over the ground), and from how many metres before it. */
interface Durus { s: number; sn: number; bak: readonly [...Yer, number]; once?: number }
const kis = (v: number, en: number): number => Math.min(Math.max(v, -en), en), don = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));

export function anlatKur(cizgi: Cizgi, yerden: (x: number, y: number) => number) {
  const baslik = cizgi.nerede(...BASLIK), durum: Girdiler['durum'] = { ileri: 0, yan: 0, egil: false, hizli: false };
  const DURUSLAR: Durus[] = [
    { s: 16, sn: 2, bak: [26, 0, 1.2] }, { s: 35.6, sn: 4.5, bak: [39.2, -1.9, 1.0], once: 3 }, { s: 40.4, sn: 4, bak: [38.4, -1.95, 1.1] }, { s: 48.3, sn: 6.4, bak: [51, -0.32, 1.45], once: 5 }, { s: 48.35, sn: 1.6, bak: [49.4, -6, 1.2] }, { s: 48.4, sn: 1.2, bak: [56, 0, 1.3] },
    { s: baslik[0] - 1.5, sn: 3, bak: [...baslik, 1.5], once: 3 }, { s: 77, sn: 5, bak: [78.3, 7.6, 0.6], once: 2.5 }, { s: 93.2, sn: 5, bak: [84.6, 0.1, 1.2] },
  ];
  const SOLDAN: Yer[] = [[16, -0.55], [28, 0], [40, 0.1], [49, 0.62], [52.5, 0.62], [55, 0.2], [baslik[0] - 1.5, baslik[1]], [baslik[0], baslik[1] - 0.75], [baslik[0] + 1.5, 0], [74, 0.8], [80, 0.8], [88, 0.05]];
  const sol = (s: number): number => { const i = SOLDAN.findIndex(([a]) => a > s), a = SOLDAN[Math.max(i - 1, 0)]!, b = SOLDAN[i < 0 ? SOLDAN.length - 1 : i]!; return i < 1 ? (i ? SOLDAN.at(-1)![1] : a[1]) : a[1] + (b[1] - a[1]) * (s - a[0]) / (b[0] - a[0]); };
  let i = 0, kalan = DURUSLAR[0]!.sn, once = NaN, hy = 0, hp = 0;
  return {
    girdiler: { durum, bakisAl: () => ({ x: 0, y: 0 }) } satisfies Pick<Girdiler, 'durum' | 'bakisAl'>,
    /** One moment, before the walker himself has it. */
    simdi(t: number, govde: Govde): void {
      const dt = Number.isNaN(once) ? 0 : t - once, { x, y } = govde.konum, [s] = cizgi.nerede(x, y), d = DURUSLAR[i]; once = t;
      const durdu = d !== undefined && s >= d.s - 0.05;
      if (durdu) { kalan -= dt; if (kalan <= 0) { i++; kalan = DURUSLAR[i]?.sn ?? 0; } }
      const [bs, bl, bz] = d && s > d.s - (d.once ?? 0.05) ? d.bak : [s + 9, 0, 1.3], b = cizgi.yeri([bs, bl]), goz = yerden(x, y) + 1.62, yon = Math.atan2(b.x - x, b.y - y), egim = Math.atan2(yerden(b.x, b.y) + bz - goz, Math.hypot(b.x - x, b.y - y));
      // the head goes there as a head does: it starts slowly, and ends slowly
      hy += (kis(don(yon - govde.yaw) * 3.2, 1.9) - hy) * (1 - Math.exp(-dt * 6)); hp += (kis((egim - govde.pitch) * 3.2, 1.2) - hp) * (1 - Math.exp(-dt * 6));
      govde.yaw += hy * dt; govde.pitch += hp * dt;
      const h = cizgi.yeri([s + 1.2, sol(s + 1.2)]), a = Math.atan2(h.x - x, h.y - y) - govde.yaw, git = durdu ? 0 : 1;
      durum.ileri = Math.cos(a) * git; durum.yan = Math.sin(a) * git;
    },
  };
}
