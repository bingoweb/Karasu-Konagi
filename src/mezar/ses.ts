// What he hears past the forty graves: wind in the wood, his own steps; water that trembles before his foot comes down, the cord that gives, earth that trickles into the last of them; and behind his back, shovelfuls.
import { db, type Calgi, type Tablo } from '../kiyi/calgi.ts';
import { KOK, MEZAR, YOL, ikili, json } from '../kiyi/kok.ts';
import { tr } from '../metin/tr.ts';
import type { mezarligiGez } from './gezdir.ts';
import type { Mezar } from './gezi.ts';
import { GECIKME } from './ip.ts';

/** All that the ears need to know of a moment. */
export interface Duyulan { dt: number; x: number; y: number; z: number; yon: number; zemin: number; adim: number; hiz: number; hal: 'acik' | 'kapali' | 'gitti'; halka: { x: number; y: number } | null; /** the board where the cord was drawn */ ipte: number; toprakta: { x: number; y: number }; olanlar: ReturnType<ReturnType<typeof mezarligiGez>['olanlar']> }
const rasgele = (a: number, b: number): number => a + (b - a) * Math.random();

export type MezarSesi = Awaited<ReturnType<typeof mezarSesiKur>>;
export async function mezarSesiKur(calgi: Calgi, bilinen?: readonly Mezar[]) {
  const mezarlar = bilinen ?? (await json<{ mezarlar: Mezar[] }>(`${MEZAR}mezar.json`)).mezarlar;
  const oku = async (ad: string): Promise<AudioBuffer> => calgi.coz(await ikili(ad)), { ayar } = calgi;
  const [tablo, yolda, kiyida, esen, derin, tek, tekYol, tekKiyi] = await Promise.all([json<Tablo>(`${MEZAR}ses/mezar.json`), json<Tablo>(`${YOL}ses/yol.json`), json<Tablo>(`${KOK}ses/ses.json`), oku(`${YOL}ses/ruzgar.m4a`), oku(`${KOK}ses/derin.m4a`), oku(`${MEZAR}ses/mezar.m4a`), oku(`${YOL}ses/yol.m4a`), oku(`${KOK}ses/vurus.m4a`)]);
  const cal = calgi.sesler(tek, tablo), yol = calgi.sesler(tekYol, yolda), kiyi = calgi.sesler(tekKiyi, kiyida), R = calgi.suren(esen, 28, 0.10), D = calgi.suren(derin, 20, 0), sonu = mezarlar.at(-1)!;
  let karanlikta: ReturnType<typeof cal>[] = [];
  const soylendi = new Set<string>(), soyle = (ne: keyof typeof tr.graves.heard): void => { if (!soylendi.has(ne)) { soylendi.add(ne); calgi.yaz(tr.graves.heard[ne]); } };  // each is written once
  const o = { adim: -1, agac: 4, esen: -40, esecek: -38, esme: 4, gecen: 0 };
  return {
    guncelle: (d: Duyulan): void => {
      if (calgi.baglam.state !== 'running') return;
      calgi.kulak(d, 0); o.gecen += d.dt; if (o.gecen > 2) soyle('night');
      // the wind goes on while they lie open; when they are closed it has died, and there is only the deep note left
      if ((o.esme -= d.dt) < 0) { o.esme = rasgele(3, 8); o.esecek = rasgele(-45, -36); }
      o.esen += (o.esecek - o.esen) * (1 - Math.exp(-d.dt / 2.2));
      ayar(R.g.gain, db(o.esen + 26 - (d.hal === 'acik' ? 0 : 22)), d.hal === 'acik' ? 0.5 : 1.2); ayar(D.g.gain, db(d.hal === 'acik' ? -28 : -17), 1.5);
      const no = Math.floor(d.adim / Math.PI);
      if (no !== o.adim && o.adim >= 0 && d.hiz > 0.12) {
        const it = 5 * Math.log2(Math.max(d.hiz, 0.2) / 0.8), yan = no % 2 ? 0.25 : -0.25;
        yol('yaprakta', -34 + it + rasgele(-2, 1.5), { yan, pay: 0.10, hiz: rasgele(0.86, 1.05), tavan: 5200 }); kiyi('camurda', -37 + it + rasgele(-2, 1.5), { yan, pay: 0.10, hiz: rasgele(0.9, 1.1) });
        if (no % 2 && d.hiz > 0.3) kiyi('gicir', -44 - rasgele(0, 5), { yan: -0.7, hiz: rasgele(1, 1.3), sonra: 0.1 });
      }
      o.adim = no;
      for (const ne of d.olanlar) {
        if (ne === 'halka' && d.halka) { kiyi('damla', -33 - rasgele(0, 3), { yer: [d.halka.x, d.halka.y, d.zemin - 0.4], pay: 0.3, hiz: rasgele(0.62, 0.8), tavan: 3800 }); soyle('water'); }
        else if (ne === 'kapandi') {  // behind him, one after another, away from him: as if many shovels had waited for it
          for (const [i, n] of [38, 37, 35, 32, 28].entries()) { const { yer } = mezarlar[n]!; cal('kurek', -9 - 0.6 * i, { yer: [yer[0], yer[1], yer[2]], pay: 0.35 + 0.1 * i, hiz: rasgele(0.78, 0.9), sonra: 0.15 + 0.23 * i + rasgele(0, 0.06) }); }
          soyle('closed');
        } else if (ne === 'gitti') { cal('tas', -24, { yer: [sonu.yer[0], sonu.yer[1], 5.4], pay: 0.4, hiz: 0.8, sonra: 0.2 }); soyle('gone'); }
        else if (ne === 'ip') {  // it gives from board to board, toward the first of them: somebody draws at its other end
          for (let i = 0; i < 4 && d.ipte - i >= 0; i++) { const m = mezarlar[d.ipte - i]!; yol('ip', -26 + 0.7 * i, { yer: [m.yer[0] - m.u[0] * m.boy / 2, m.yer[1] - m.u[1] * m.boy / 2, m.yer[2] + 0.8], pay: 0.3, hiz: rasgele(0.8, 1), sonra: i * GECIKME, tavan: 5200 }); }
          soyle('cord');
        } else if (ne === 'toprak') { cal('akar', d.hal === 'gitti' ? -30 : -25, { yer: [d.toprakta.x, d.toprakta.y, 5.6], pay: 0.2, hiz: rasgele(0.8, 1.05), sonra: 0.3 }); if (Math.hypot(d.toprakta.x - d.x, d.toprakta.y - d.y) < 4.5) soyle('earth'); }
      }
      if ((o.agac -= d.dt) < 0) { o.agac = rasgele(9, 20); if (d.hal === 'acik') { const k = d.yon + (Math.random() < 0.5 ? 1 : -1) * rasgele(0.5, 2.4), u = rasgele(12, 20); yol('agac', rasgele(-31, -26), { yer: [d.x + Math.sin(k) * u, d.y + Math.cos(k) * u, d.zemin + 7], pay: 0.7, hiz: rasgele(0.55, 0.9) }); } }
    },
    /** The dark before the graves: through the house and out of its back door, from dry ground onto the wet; nothing but his steps and the lantern's handle. */
    yurur: (): void => {
      soyle('dark'); calgi.kulak({ x: 0, y: 0, z: 0, yon: 0 }, 0);
      for (let i = 0, t = 0.2; i < 60; i++, t += rasgele(0.64, 0.74)) {
        const yan = i % 2 ? 0.3 : -0.3;
        karanlikta.push(yol('yaprakta', -37 + rasgele(-2, 1), { yan, pay: 0.15, hiz: rasgele(0.86, 1.05), tavan: 5200, sonra: t }));
        if (i > 5) karanlikta.push(kiyi('camurda', -34 + rasgele(-2, 1), { yan, pay: 0.15, hiz: rasgele(0.9, 1.1), sonra: t }));
        if (i % 2) karanlikta.push(kiyi('gicir', -43 - rasgele(0, 4), { yan: -0.7, hiz: rasgele(1, 1.3), sonra: t + 0.1 }));
      }
    },
    /** There he stands. */
    varildi: (): void => { for (const k of karanlikta) k.stop(calgi.baglam.currentTime + 0.35); karanlikta = []; },
    sus: (sure: number): void => { for (const x of [R, D]) ayar(x.g.gain, 0, sure / 3); },
  };
}
