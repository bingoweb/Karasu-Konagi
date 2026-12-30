// The sound engine of every place: real recordings (docs/KAYNAKLAR.md), each from where it sounds and as loud as he stands to it, on one way out where nothing may ever be too loud.
type Yer = readonly [number, number, number];
export type Tablo = Record<string, [bas: number, sure: number][]>;
export interface Calinan { yer?: Yer | null; yan?: number; pay?: number; hiz?: number; sonra?: number; hangi?: number; tavan?: number }
export const db = (v: number): number => 10 ** (v / 20);
export const ara = (x: number, X: readonly number[], Y: readonly number[]): number => { const i = X.findIndex((a) => a > x); if (i < 0) return Y.at(-1)!; if (i === 0) return Y[0]!; return Y[i - 1]! + (Y[i]! - Y[i - 1]!) * (x - X[i - 1]!) / (X[i]! - X[i - 1]!); };
const DUZEY = 9, DOSYA = -28;  // decibels: how loud the whole is; how loud each single sound lies in the file

export type Calgi = ReturnType<typeof calgiKur>;
/** Only a touch or a key lets a page make a sound; what has once been let goes on in the next place. */
export function calgiKur() {
  const B = new AudioContext({ latencyHint: 'interactive' }), kazanc = (v = 1): GainNode => new GainNode(B, { gain: v });
  let yazar: (yazi: string) => void = () => {};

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

  /** One of those that go on. */
  const suren = (b: AudioBuffer, sure: number, pay: number, ara_?: AudioNode[]): { g: GainNode; k: AudioBufferSourceNode } => {
    const k = new AudioBufferSourceNode(B, { buffer: b, loop: true, loopEnd: Math.min(sure, b.duration) }), g = kazanc(0); let s: AudioNode = k.connect(g);
    for (const f of ara_ ?? []) s = s.connect(f);
    yolla(s, pay); k.start(0, Math.random() * sure * 0.9);
    return { g, k };
  };
  const ayar = (p: AudioParam, v: number, sure = 0.15): void => { p.setTargetAtTime(v, B.currentTime, sure); };
  /** All that sounds once in a place: one recording, and a table of where each lies in it. */
  const sesler = (vurus: AudioBuffer, tablo: Tablo) => {
    /** A sound that is heard once: how loud (decibels), from where in the night or from which of his sides, how much of it the night gives back, how much quicker. */
    const once: Record<string, number> = {};
    const cal = (ad: string, seviye: number, { yer = null, yan = 0, pay = 0.15, hiz = 1, sonra = 0, hangi = -1, tavan = 0 }: Calinan = {}): AudioBufferSourceNode => {
      const L = tablo[ad]!; let i = hangi >= 0 ? hangi : Math.floor(Math.random() * L.length); if (hangi < 0 && L.length > 1 && i === once[ad]) i = (i + 1) % L.length; once[ad] = i;
      const k = new AudioBufferSourceNode(B, { buffer: vurus, playbackRate: hiz }), g = kazanc(db(seviye - DOSYA)); let s: AudioNode = k.connect(g);
      if (tavan) s = s.connect(new BiquadFilterNode(B, { type: 'lowpass', frequency: tavan, Q: 0.5 }));
      if (yer) s = s.connect(new PannerNode(B, { panningModel: 'HRTF', distanceModel: 'inverse', refDistance: 1.4, rolloffFactor: 0.85, positionX: yer[0], positionY: yer[1], positionZ: yer[2] }));
      else if (yan) s = s.connect(new StereoPannerNode(B, { pan: yan }));
      yolla(s, pay); k.start(B.currentTime + sonra, L[i]![0], L[i]![1]);
      return k;
    };
    return cal;
  };
  /** Where his ears are and which way he looks (from +y towards +x); `kapali`: how thick the fog lies on them, 0 to 1. */
  const kulak = (d: { x: number; y: number; z: number; yon: number }, kapali: number): void => {
    const L = B.listener, sy = Math.sin(d.yon), cy = Math.cos(d.yon);
    for (const [p, v] of [[L.positionX, d.x], [L.positionY, d.y], [L.positionZ, d.z], [L.forwardX, sy], [L.forwardY, cy], [L.forwardZ, 0], [L.upX, 0], [L.upY, 0], [L.upZ, 1]] as const) ayar(p, v, 0.02);
    ayar(acik.gain, 1 - kapali, 0.2); ayar(bogul.gain, 1.15 * kapali, 0.2);
  };
  return {
    baglam: B, genel, son: tavan_, kazanc, suren, sesler, ayar, kulak, coz: (v: ArrayBuffer): Promise<AudioBuffer> => B.decodeAudioData(v),
    /** Who writes down what is heard. */
    yaz: (yazi: string): void => { yazar(yazi); }, yazdir: (y: (yazi: string) => void): void => { yazar = y; }, duzey: (v: number, sure = 0.1): void => { ayar(genel.gain, v * db(DUZEY), sure); },
  };
}
