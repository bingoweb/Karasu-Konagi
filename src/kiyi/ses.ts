// What he hears on the shore: real recordings (docs/KAYNAKLAR.md, cut by ses_ver.py), each from where it sounds and as loud as he stands to it. No music: a lake, dry reeds, a tired
// lamp, his own steps and breath; and when all is dark, from very far, somebody beats washing.
import { tr } from '../metin/tr.ts';
import { KOK, ikili, json } from './kok.ts';

/** All that the ears need to know of a moment. */
export interface Duyulan {
  t: number; dt: number; x: number; y: number; z: number; yon: number;  // his ears, and which way he looks (from +y towards +x)
  zemin: number; adim: number; hiz: number; cok: number;                // how high the ground is under him, his steps (times pi), metres a second, how far he has squatted
  far: number; duvar: number; elde: boolean;                            // what the headlight gives, the wall of fog, whether the lantern is in his hand
  korku: number; sondu: boolean;                                        // how frightened he breathes (0 to 1); the lamp is out for good
}
type Yer = readonly [number, number, number];
const db = (v: number): number => 10 ** (v / 20);
const ara = (x: number, X: readonly number[], Y: readonly number[]): number => { const i = X.findIndex((a) => a > x); if (i < 0) return Y.at(-1)!; if (i === 0) return Y[0]!; return Y[i - 1]! + (Y[i]! - Y[i - 1]!) * (x - X[i - 1]!) / (X[i]! - X[i - 1]!); };
const LAMBA: Yer = [-0.55, -10.5, 0.78], DAL: Yer = [2.27, -10.16, 0.4], KARSI: Yer = [46, -118, 1.5];
const DAMLALAR = [[2.284, -10.10, 0.55, 6], [0.62, -10.62, 1.9, 8], [3.07, -10.58, 3.1, 8], [9.365, -1.205, 0.55, 5]] as const;  // where drops fall into the lake, and when (gol.ts draws their rings)
const DUZEY = 9, DOSYA = -28;  // decibels: how loud the whole is; how loud each single sound lies in the file

export type Ses = Awaited<ReturnType<typeof sesKur>>;
export async function sesKur() {
  const B = new AudioContext({ latencyHint: 'interactive' }), oku = async (ad: string): Promise<AudioBuffer> => B.decodeAudioData(await ikili(`${KOK}ses/${ad}.m4a`));
  const [tablo, gol, saz, derin, far, vurus] = await Promise.all([json(`${KOK}ses/ses.json`) as Promise<Record<string, [number, number][]>>, oku('gol'), oku('saz'), oku('derin'), oku('far'), oku('vurus')]);
  const kazanc = (v = 1): GainNode => new GainNode(B, { gain: v });

  // the way out: open to the night, or through the wall of fog that lies on his ears; at the very end nothing may be too loud
  // up to a half everything passes as it is, over that it bends towards -1.2 dB: a splash is quicker than the compressor
  const egri = Float32Array.from({ length: 2049 }, (_, i) => { const x = i / 1024 - 1, a = Math.abs(x); return Math.sign(x) * (a < 0.5 ? a : 0.5 + 0.37 * Math.tanh((a - 0.5) / 0.37)); });
  const tavan_ = new WaveShaperNode(B, { curve: egri, oversample: '4x' });
  const son = new DynamicsCompressorNode(B, { threshold: -7, knee: 5, ratio: 12, attack: 0.002, release: 0.18 }), genel = kazanc(db(DUZEY)), hepsi = kazanc(), acik = kazanc(), bogul = kazanc(0);
  hepsi.connect(acik).connect(genel); hepsi.connect(new BiquadFilterNode(B, { type: 'lowpass', frequency: 700, Q: 0.5 })).connect(new BiquadFilterNode(B, { type: 'lowpass', frequency: 1000, Q: 0.5 })).connect(bogul).connect(genel); genel.connect(son).connect(tavan_).connect(B.destination);
  // what comes back from the far bank and out of the wood
  const n = Math.round(2.6 * B.sampleRate), oda = new AudioBuffer({ numberOfChannels: 2, length: n, sampleRate: B.sampleRate });
  for (const c of [0, 1]) {
    const v = oda.getChannelData(c), a = Math.exp(-2 * Math.PI * 2600 / B.sampleRate), b = Math.exp(-2 * Math.PI * 180 / B.sampleRate); let alt = 0, taban = 0, e = 0;
    for (let i = 0; i < n; i++) { const s = i / B.sampleRate, g = Math.exp(-s / 0.55) * Math.min(s / 0.045, 1); alt = alt * a + (Math.random() * 2 - 1) * (1 - a); taban = taban * b + alt * (1 - b); v[i] = (alt - taban) * g; e += v[i]! * v[i]!; }
    for (let i = 0; i < n; i++) v[i]! *= 0.9 / Math.sqrt(e);
  }
  const yanki = new ConvolverNode(B, { buffer: oda, disableNormalization: true }); yanki.connect(hepsi);
  const yolla = (kaynak: AudioNode, pay: number): void => { kaynak.connect(hepsi); if (pay > 0) { const g = kazanc(pay); kaynak.connect(g).connect(yanki); } };

  // the four that go on
  const suren = (b: AudioBuffer, sure: number, pay: number, ara_?: AudioNode[]): { g: GainNode; k: AudioBufferSourceNode } => {
    const k = new AudioBufferSourceNode(B, { buffer: b, loop: true, loopEnd: Math.min(sure, b.duration) }), g = kazanc(0); let s: AudioNode = k.connect(g);
    for (const f of ara_ ?? []) s = s.connect(f);
    yolla(s, pay); k.start(0, Math.random() * sure * 0.9);
    return { g, k };
  };
  const uzakta = new BiquadFilterNode(B, { type: 'lowpass', frequency: 6500, Q: 0.4 }), lambada = new PannerNode(B, { panningModel: 'HRTF', distanceModel: 'inverse', refDistance: 2.2, rolloffFactor: 0.85, positionX: LAMBA[0], positionY: LAMBA[1], positionZ: LAMBA[2] });
  const G = suren(gol, 24, 0.10), S = suren(saz, 24, 0.12), D = suren(derin, 20, 0), F = suren(far, 8, 0.22, [uzakta, lambada]);

  /** A sound that is heard once: how loud (decibels), from where in the night or from which of his sides, how much of it the night gives back, how much quicker. */
  const once: Record<string, number> = {};
  const cal = (ad: string, seviye: number, { yer = null as Yer | null, yan = 0, pay = 0.15, hiz = 1, sonra = 0, hangi = -1, tavan = 0 } = {}): void => {
    const L = tablo[ad]!; let i = hangi >= 0 ? hangi : Math.floor(Math.random() * L.length); if (hangi < 0 && L.length > 1 && i === once[ad]) i = (i + 1) % L.length; once[ad] = i;
    const k = new AudioBufferSourceNode(B, { buffer: vurus, playbackRate: hiz }), g = kazanc(db(seviye - DOSYA)); let s: AudioNode = k.connect(g);
    if (tavan) s = s.connect(new BiquadFilterNode(B, { type: 'lowpass', frequency: tavan, Q: 0.5 }));
    if (yer) s = s.connect(new PannerNode(B, { panningModel: 'HRTF', distanceModel: 'inverse', refDistance: 1.4, rolloffFactor: 0.85, positionX: yer[0], positionY: yer[1], positionZ: yer[2] }));
    else if (yan) s = s.connect(new StereoPannerNode(B, { pan: yan }));
    yolla(s, pay); k.start(B.currentTime + sonra, L[i]![0], L[i]![1]);
  };

  const ilki = () => ({ vurus: Infinity, adim: 0, damla: DAMLALAR.map(() => 0), blop: 1, gicir: 1.2, soluk: 0.6, al: true, far: 1, tuttu: 0, bitti: false, saz: -52, sazHedef: -50, sazSure: 3, ilk: true });
  let durum = ilki(), yazar: (yazi: string) => void = () => {};
  const ayar = (p: AudioParam, v: number, sure = 0.15): void => { p.setTargetAtTime(v, B.currentTime, sure); };
  /** The ears at a moment. */
  const guncelle = (d: Duyulan): void => {
    if (B.state !== 'running') return;
    const L = B.listener, sy = Math.sin(d.yon), cy = Math.cos(d.yon), kapali = Math.min(Math.max((d.y - 1.2) / 1.6, 0), 1) * d.duvar, karanlik = d.far < 0.004;
    for (const [p, v] of [[L.positionX, d.x], [L.positionY, d.y], [L.positionZ, d.z], [L.forwardX, sy], [L.forwardY, cy], [L.forwardZ, 0], [L.upX, 0], [L.upY, 0], [L.upZ, 1]] as const) ayar(p, v, 0.02);
    ayar(acik.gain, 1 - kapali, 0.2); ayar(bogul.gain, 1.15 * kapali, 0.2);
    // from the moment the lamp went out until he walks again the lake holds its breath
    if (karanlik && durum.far >= 0.004) { cal('tik', -34, { yer: LAMBA, pay: 0.5, hiz: 0.6 }); durum.tuttu = 9; if (!d.sondu) yazar(tr.shore.heard.out); }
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
    if (B.currentTime >= durum.vurus) { durum.vurus = Infinity; yazar(tr.shore.heard.washing); }  // by the sound's own clock: it stands still in a pause
    // the battery is empty: from far over the lake, three beats
    if (d.sondu && !durum.bitti) { durum.bitti = true; durum.vurus = B.currentTime + 3.2; for (const i of [0, 1, 2]) { cal('tokac', -37 - 0.8 * i, { yer: null, yan: 0.3, pay: 2.6, hangi: i, sonra: 3.2 + [0, 0.86, 1.74][i]!, tavan: 1300 }); cal('tokac', -46 - 0.8 * i, { yan: -0.45, pay: 1.6, hangi: i, sonra: 3.63 + [0, 0.86, 1.74][i]!, tavan: 900 }); } }
    durum.far = d.far; durum.ilk = false;
  };
  void KARSI;
  return { baglam: B, genel, son: tavan_, guncelle, /** Who writes down what is heard. */ yaz: (yazi: string): void => { yazar(yazi); }, yazdir: (y: (yazi: string) => void): void => { yazar = y; }, /** Another walk: nothing has been heard yet. */ bastan: (): void => { durum = ilki(); }, cal, duzey: (v: number, sure = 0.1): void => { ayar(genel.gain, v * db(DUZEY), sure); } };
}
