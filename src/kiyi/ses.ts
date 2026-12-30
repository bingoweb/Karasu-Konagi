// What he hears on the shore: real recordings (docs/KAYNAKLAR.md, cut by ses_ver.py), each from where it sounds and as loud as he stands to it. No music: a lake, dry reeds, a tired
// lamp, his own steps and breath; and when all is dark, from very far, somebody beats washing.
import { tr } from '../metin/tr.ts';
import { ara, calgiKur, db, type Tablo } from './calgi.ts';
import { kalir } from './duvar.ts';
import { KOK, ikili, json } from './kok.ts';

/** All that the ears need to know of a moment. */
export interface Duyulan {
  t: number; dt: number; x: number; y: number; z: number; yon: number;  // his ears, and which way he looks (from +y towards +x)
  zemin: number; adim: number; hiz: number; cok: number;                // how high the ground is under him, his steps (times pi), metres a second, how far he has squatted
  far: number; duvar: number; elde: boolean;                            // what the headlight gives, the wall of fog, whether the lantern is in his hand
  korku: number; sondu: boolean;                                        // how frightened he breathes (0 to 1); the lamp is out for good
}
type Yer = readonly [number, number, number];
const LAMBA: Yer = [-0.55, -10.5, 0.78], DAL: Yer = [2.27, -10.16, 0.4], KARSI: Yer = [46, -118, 1.5];
const DAMLALAR = [[2.284, -10.10, 0.55, 6], [0.62, -10.62, 1.9, 8], [3.07, -10.58, 3.1, 8], [9.365, -1.205, 0.55, 5]] as const;  // where drops fall into the lake, and when (gol.ts draws their rings)

export type Ses = Awaited<ReturnType<typeof sesKur>>;
export async function sesKur() {
  const calgi = calgiKur(), { baglam: B, suren, ayar } = calgi, oku = async (ad: string): Promise<AudioBuffer> => calgi.coz(await ikili(`${KOK}ses/${ad}.m4a`));
  const [tablo, gol, saz, derin, far, vurus] = await Promise.all([json<Tablo>(`${KOK}ses/ses.json`), oku('gol'), oku('saz'), oku('derin'), oku('far'), oku('vurus')]);

  // the four that go on
  const uzakta = new BiquadFilterNode(B, { type: 'lowpass', frequency: 6500, Q: 0.4 }), lambada = new PannerNode(B, { panningModel: 'HRTF', distanceModel: 'inverse', refDistance: 2.2, rolloffFactor: 0.85, positionX: LAMBA[0], positionY: LAMBA[1], positionZ: LAMBA[2] });
  const G = suren(gol, 24, 0.10), S = suren(saz, 24, 0.12), D = suren(derin, 20, 0), F = suren(far, 8, 0.22, [uzakta, lambada]);

  const cal = calgi.sesler(vurus, tablo);
  const ilki = () => ({ vurus: Infinity, adim: 0, damla: DAMLALAR.map(() => 0), blop: 1, gicir: 1.2, soluk: 0.6, al: true, far: 1, tuttu: 0, bitti: false, saz: -52, sazHedef: -50, sazSure: 3, ilk: true });
  let durum = ilki();
  /** The ears at a moment. */
  const guncelle = (d: Duyulan): void => {
    if (B.state !== 'running') return;
    const kapali = Math.min(Math.max((d.y - 1.2) / 1.6, 0), 1) * kalir(d.duvar, d.y), karanlik = d.far < 0.004;
    calgi.kulak(d, kapali);
    // from the moment the lamp went out until he walks again the lake holds its breath
    if (karanlik && durum.far >= 0.004) { cal('tik', -34, { yer: LAMBA, pay: 0.5, hiz: 0.6 }); durum.tuttu = 9; if (!d.sondu) calgi.yaz(tr.shore.heard.out); }
    if (!karanlik && durum.far < 0.004 && !durum.ilk) cal('tik', -36, { yer: LAMBA, pay: 0.5, hiz: 0.5 });
    durum.tuttu = d.sondu ? 9 : d.hiz > 0.3 && !karanlik ? Math.max(durum.tuttu - 4 * d.dt, 0) : Math.max(durum.tuttu - d.dt, 0);
    const tut = Math.min(durum.tuttu, 1), bitti = d.sondu ? 1 : 0;
    ayar(G.g.gain, db(ara(d.y, [-9, -6, -2, 0.5, 3, 6], [-41, -43, -37, -34, -40, -44]) - 13 * tut - 26 * bitti + 26), 0.3);
    durum.sazSure -= d.dt; if (durum.sazSure < 0) { durum.sazSure = 2.5 + 4 * Math.random(); durum.sazHedef = -58 + 15 * Math.random(); }  // they stir without a wind, and stop
    durum.saz += (durum.sazHedef - durum.saz) * (1 - Math.exp(-d.dt / 1.4)); ayar(S.g.gain, db(durum.saz - 8 * tut - 24 * bitti + 26), 0.4);
    ayar(D.g.gain, db(ara(d.y, [-9, -6, -3, 0, 2.5, 5], [-47, -43, -37, -33, -30, -36]) + 4 * d.korku - 30 * bitti - 5 + 20), 0.5);
    ayar(F.g.gain, Math.sqrt(Math.min(d.far / 0.85, 1)) * db(-31 + 24) * (1 - 0.6 * kapali), 0.012); ayar(F.k.playbackRate, 0.62 + 0.38 * Math.min(d.far / 0.8, 1) ** 0.35, 0.03);
    ayar(uzakta.frequency, ara(Math.hypot(d.x - LAMBA[0], d.y - LAMBA[1]), [3, 12], [6500, 1500]), 0.2);

    // his steps: through the lake, through the shallow, on the mud; and the lantern's wire creaks in his fist at every other one
    const no = Math.floor(d.adim / Math.PI);
    if (no !== durum.adim && !durum.ilk && d.hiz > 0.12) {
      const su = 0.02 - d.zemin, it = 5 * Math.log2(Math.max(d.hiz, 0.2) / 0.8), yan = no % 2 ? 0.3 : -0.3;
      for (const [ad, pay, v] of [['derinde', ara(su, [0.08, 0.17], [0, 1]), -25], ['sigda', ara(su, [0, 0.05, 0.12, 0.22], [0, 1, 1, 0.25]), -27], ['camurda', ara(su, [-0.03, 0.03], [1, 0]), -28]] as const) {
        if (pay > 0.05) cal(ad, v - 2.5 + it + 20 * Math.log10(pay) - 1.5 + 3 * Math.random() - 5 * kapali, { yan, pay: 0.12, hiz: 0.94 + 0.2 * Math.random(), tavan: kapali > 0.1 ? 6000 - 5000 * kapali : 0 });
      }
      if (d.elde && no % 2 && d.hiz > 0.3) cal('gicir', -43 - 5 * Math.random(), { yan: -0.7, hiz: 1 + 0.3 * Math.random(), sonra: 0.1 });
    }
    durum.adim = no;
    if (!d.elde && (durum.gicir -= d.dt) < 0 && d.y < -5) { durum.gicir = 1.8 + 2.4 * Math.random(); cal('gicir', -40, { yer: DAL, pay: 0.3, hiz: 1.1 + 0.25 * Math.random() }); }

    // drops from the trunk and the bumper, each into the ring one sees; and the water blops under the trunk
    for (const [i, [x, y, geri, her]] of DAMLALAR.entries()) { const k = Math.floor((d.t + geri) / her); if (k !== durum.damla[i] && !durum.ilk && !d.sondu) cal('damla', -31, { yer: [x, y, 0.02], pay: 0.4 }); durum.damla[i] = k; }
    if ((durum.blop -= d.dt) < 0) { durum.blop = 0.35 + 1.15 * Math.random(); if (!d.sondu) cal('blop', -30 - 8 * Math.random() - 13 * tut, { yer: Math.random() < 0.5 ? [1.1, -10.6, 0] : [-0.2, -9.6, 0], pay: 0.35, hiz: 0.9 + 0.8 * Math.random() }); }

    // his breath is heard when he is close to something, or afraid
    if ((durum.soluk -= d.dt * (1 + 0.5 * d.korku)) < 0) {
      if (d.korku > 0.05) cal(durum.al ? 'al' : 'ver', -39 + 8 * d.korku, { pay: 0.04 });
      durum.soluk = durum.al ? 1.05 : 2.1; durum.al = !durum.al;
    }
    if (karanlik && durum.far >= 0.004) { cal('al', -33, { pay: 0.05, hangi: 0, sonra: 0.18 }); durum.soluk = 1.9; durum.al = false; }
    if (B.currentTime >= durum.vurus) { durum.vurus = Infinity; calgi.yaz(tr.shore.heard.washing); }  // by the sound's own clock: it stands still in a pause
    // the battery is empty: from far over the lake, three beats
    if (d.sondu && !durum.bitti) { durum.bitti = true; durum.vurus = B.currentTime + 3.2; for (const i of [0, 1, 2]) { cal('tokac', -37 - 0.8 * i, { yer: null, yan: 0.3, pay: 2.6, hangi: i, sonra: 3.2 + [0, 0.86, 1.74][i]!, tavan: 1300 }); cal('tokac', -46 - 0.8 * i, { yan: -0.45, pay: 1.6, hangi: i, sonra: 3.63 + [0, 0.86, 1.74][i]!, tavan: 900 }); } }
    durum.far = d.far; durum.ilk = false;
  };
  void KARSI;
  return { ...calgi, calgi, guncelle, cal, /** Another walk: nothing has been heard yet. */ bastan: (): void => { durum = ilki(); }, /** He has left the lake: what goes on here goes no more. */ sus: (sure: number): void => { for (const x of [G, S, D, F]) { ayar(x.g.gain, 0, sure / 3); x.k.stop(B.currentTime + sure); } } };
}
