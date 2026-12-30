// What he hears on the forest road: wind high in the pines, wood that creaks on wood, his own steps in wet leaves; the dead, who breathe all together once in seven seconds; and one step more than he has made.
import { ara, db, type Calgi, type Tablo } from '../kiyi/calgi.ts';
import { KOK, YOL, ikili, json } from '../kiyi/kok.ts';
import { tr } from '../metin/tr.ts';
import { BASLIK, KALABALIK_METRE } from './gezi.ts';

/** All that the ears need to know of a moment. */
export interface Duyulan {
  dt: number; x: number; y: number; z: number; yon: number; zemin: number;  // his ears, which way he looks (from +y towards +x), how high the ground is under him
  s: number; adim: number; hiz: number; cok: number;                        // metres along the road, his steps (times pi), metres a second, how far he has squatted
  olu: { x: number; y: number }; yut: number;                               // where the one stands who stands nearest; how much of the lantern ahead the fog has taken
}
const SOLUK = 7;                                                             // seconds: so often they breathe (esya.ts)
const DILEK = [-6.6, 47.6, 5.6] as const, IZ = [-15.5, 63.6, 3.4] as const;  // where the ropes of the wish tree creak, where something has crept through the mud
const rasgele = (a: number, b: number): number => a + (b - a) * Math.random();

export type OrmanSesi = Awaited<ReturnType<typeof ormanSesiKur>>;
export async function ormanSesiKur(calgi: Calgi) {
  const oku = async (ad: string): Promise<AudioBuffer> => calgi.coz(await ikili(ad)), { ayar } = calgi;
  const [tablo, kiyida, esen, derin, tek, tekKiyi] = await Promise.all([json<Tablo>(`${YOL}ses/yol.json`), json<Tablo>(`${KOK}ses/ses.json`), oku(`${YOL}ses/ruzgar.m4a`), oku(`${KOK}ses/derin.m4a`), oku(`${YOL}ses/yol.m4a`), oku(`${KOK}ses/vurus.m4a`)]);
  const cal = calgi.sesler(tek, tablo), eski = calgi.sesler(tekKiyi, kiyida), R = calgi.suren(esen, 28, 0.10), D = calgi.suren(derin, 20, 0);
  const soylendi = new Set<string>(), soyle = (ne: keyof typeof tr.road.heard): void => { if (!soylendi.has(ne)) { soylendi.add(ne); calgi.yaz(tr.road.heard[ne]); } };  // each is written once
  const o = { adim: -1, yuruyor: 0, durdu: 0, fazla: rasgele(20, 35), agac: 2, dal: 26, ip: 3, gecen: 0, soluk: 1, al: true, bebek: 0.4, iz: false, esen: -40, esecek: -38, esme: 4, tut: 0, sus: 0 };

  const guncelle = (d: Duyulan): void => {
    if (calgi.baglam.state !== 'running') return;
    calgi.kulak(d, 0); o.gecen += d.dt;
    const son = KALABALIK_METRE - d.s, yakin = Math.min(Math.max((26 - son) / 20, 0), 1), dilekte = Math.hypot(d.x - DILEK[0], d.y - DILEK[1]);
    // while the fog takes the lantern the wind holds still, and before the last of them it dies
    o.tut += ((d.yut > 0.05 ? 1 : 0) - o.tut) * (1 - Math.exp(-d.dt / 0.7)); o.sus = Math.max(o.sus, yakin);
    if ((o.esme -= d.dt) < 0) { o.esme = rasgele(3, 8); o.esecek = rasgele(-44, -34); }
    o.esen += (o.esecek - o.esen) * (1 - Math.exp(-d.dt / 2.2));
    ayar(R.g.gain, db(o.esen + 26 + (dilekte < 9 ? 3 : 0) - 15 * o.tut - 20 * o.sus), 0.5); ayar(D.g.gain, db(ara(d.s, [16, 45, 60, 80, 94], [-52, -44, -42, -43, -36]) + 5 * o.tut + 20), 0.6);

    // his steps: leaves over mud; and when he stops there is one step more, behind him
    const no = Math.floor(d.adim / Math.PI);
    if (no !== o.adim && o.adim >= 0 && d.hiz > 0.12) {
      const it = 5 * Math.log2(Math.max(d.hiz, 0.2) / 0.8), yan = no % 2 ? 0.25 : -0.25;
      cal('yaprakta', -35 + it + rasgele(-2, 1.5), { yan, pay: 0.10, hiz: rasgele(0.86, 1.05), tavan: 5200 }); eski('camurda', -34 + it + rasgele(-2, 1.5), { yan, pay: 0.10, hiz: rasgele(0.9, 1.1) });
      if (no % 2 && d.hiz > 0.3) eski('gicir', -44 - rasgele(0, 5), { yan: -0.7, hiz: rasgele(1, 1.3), sonra: 0.1 });
    }
    o.adim = no;
    if (d.hiz > 0.5) { o.yuruyor += d.dt; o.durdu = 0; } else if (d.hiz < 0.08) o.durdu += d.dt;
    o.fazla -= d.dt;
    if (o.durdu > 0.55 && o.yuruyor > 4 && o.fazla < 0) {
      const g = [d.x - Math.sin(d.yon) * 2.6 + 0.5 * Math.cos(d.yon), d.y - Math.cos(d.yon) * 2.6 - 0.5 * Math.sin(d.yon), d.zemin + 0.1] as const;
      cal('yaprakta', -29, { yer: g, pay: 0.2, hiz: 0.8 }); eski('camurda', -28, { yer: g, pay: 0.2, hiz: 0.8 }); soyle('step'); o.fazla = rasgele(40, 70);
    }
    if (o.durdu > 0.5) o.yuruyor = 0;

    // wood on wood, high up; a twig that breaks where nobody is to be seen; the ropes of the wish tree
    const uzakta = (a: number, b: number, z: number): readonly [number, number, number] => { const u = rasgele(a, b), k = d.yon + (Math.random() < 0.5 ? 1 : -1) * rasgele(0.7, 2.6); return [d.x + Math.sin(k) * u, d.y + Math.cos(k) * u, d.zemin + z]; };
    if ((o.agac -= d.dt) < 0) { o.agac = rasgele(7, 17); if (o.sus < 0.5) { cal('agac', rasgele(-31, -25), { yer: uzakta(7, 15, 7), pay: 0.7, hiz: rasgele(0.55, 0.9) }); if (o.gecen < 20) soyle('night'); } }
    if ((o.dal -= d.dt * (1 + o.durdu)) < 0) { o.dal = rasgele(30, 60); if (o.sus < 0.3) cal('dal', -27, { yer: uzakta(9, 14, 0.3), pay: 0.6, hiz: rasgele(0.75, 0.95) }); }
    if (dilekte < 16 && (o.ip -= d.dt) < 0) { o.ip = rasgele(4, 9); cal('ip', -30, { yer: DILEK, pay: 0.35, hiz: rasgele(0.7, 1) }); }

    // the one who stands nearest breathes; before the last of them it is all of them at once
    if ((o.soluk -= d.dt) < 0) {
      const u = Math.hypot(d.olu.x - d.x, d.olu.y - d.y); o.soluk = SOLUK;
      if (yakin > 0) cal('nefes', -44 + 17 * yakin, { pay: 0.5, hiz: 0.9 }); else if (u < 7) cal('nefes', -30, { yer: [d.olu.x, d.olu.y, d.zemin + 1.5], pay: 0.25 });
      if (yakin > 0.25 || u < 5) soyle(yakin > 0.25 ? 'all' : 'breath');
    }
    // out of the empty bonnet comes a breath as he passes; when he stands still it holds, too
    if (Math.hypot(d.x - BASLIK[0], d.y - BASLIK[1]) < 2.6 && o.durdu < 0.7 && (o.bebek -= d.dt) < 0) { eski(o.al ? 'al' : 'ver', -25, { yer: [BASLIK[0], BASLIK[1], d.z], pay: 0.05, hiz: 1.12, tavan: 2600 }); o.bebek = o.al ? 0.95 : 1.5; o.al = !o.al; soyle('bonnet'); }
    if (!o.iz && d.s > 73) { o.iz = true; cal('surunme', -26, { yer: IZ, pay: 0.4, hiz: 0.85 }); soyle('crawl'); }
  };
  let karanlikta: AudioBufferSourceNode[] = [];
  return {
    guncelle,
    /** The dark between the lake and the wood: he walks on, from mud onto leaves, and hears nothing but that; far in, somebody breathes beside him. All of it is laid out at once: the page is busy meanwhile. */
    yurur: (): void => {
      calgi.yaz(tr.road.heard.dark); calgi.kulak({ x: 0, y: 0, z: 0, yon: 0 }, 0);  // the fog's wall no longer lies on his ears
      for (let i = 0, t = 0.2; i < 60; i++, t += rasgele(0.62, 0.70)) {
        const yan = i % 2 ? 0.3 : -0.3, orman = Math.min(i / 7, 1);
        karanlikta.push(eski('camurda', -29 - 4 * orman + rasgele(-2, 1), { yan, pay: 0.15, hiz: rasgele(0.9, 1.1), sonra: t }));
        if (orman > 0.2) karanlikta.push(cal('yaprakta', -38 + 6 * orman + rasgele(-2, 1), { yan, pay: 0.15, hiz: rasgele(0.86, 1.05), tavan: 5200, sonra: t }));
        if (i % 2) karanlikta.push(eski('gicir', -45 - rasgele(0, 4), { yan: -0.7, hiz: rasgele(1, 1.3), sonra: t + 0.1 }));
        if (i % 17 === 9) karanlikta.push(cal('agac', -30, { yan: rasgele(-0.8, 0.8), pay: 0.8, hiz: rasgele(0.55, 0.8), sonra: t }));
        if (i === 12) karanlikta.push(eski('al', -24, { yan: 0.9, pay: 0.02, sonra: t + 0.3 }), eski('ver', -23, { yan: 0.9, pay: 0.02, sonra: t + 1.5 }));
      }
    },
    /** There he stands. */
    varildi: (): void => { for (const k of karanlikta) k.stop(calgi.baglam.currentTime + 0.35); karanlikta = []; },
    /** What happens there and then. */
    olay: (ne: 'yutar' | 'boyun' | 'gitti', y: { x: number; y: number }, z: number): void => {
      if (ne === 'yutar') soyle('fog');
      else if (ne === 'boyun') { cal('boyun', -22, { yer: [y.x, y.y, z + 1.5], pay: 0.3, hiz: 0.9 }); soyle('neck'); }
      else cal('surunme', -34, { yer: [y.x, y.y, z + 0.3], pay: 0.3, hiz: 1.1 });
    },
    /** Somebody has come nearer behind him: a twig breaks there. */
    geldi: (x: number, y: number, z: number): void => { if (o.sus > 0.3) return; cal('dal', -21, { yer: [x, y, z + 0.1], pay: 0.45, hiz: rasgele(0.68, 0.8) }); soyle('behind'); o.dal = Math.max(o.dal, 20); },
    /** The ropes of the empty swing give at the end of every swing; when somebody holds it, they are silent. */
    salincak: (ne: 'gicir' | 'durur', y: { x: number; y: number; z: number }): void => {
      if (calgi.baglam.state !== 'running') return;
      cal('ip', ne === 'gicir' ? -25 : -22, { yer: [y.x, y.y, y.z + 2.4], pay: 0.3, hiz: ne === 'gicir' ? rasgele(0.72, 0.84) : 0.58, tavan: 5200 }); soyle(ne === 'gicir' ? 'swing' : 'held');
    },
    sus: (sure: number): void => { for (const x of [R, D]) ayar(x.g.gain, 0, sure / 3); },
  };
}
