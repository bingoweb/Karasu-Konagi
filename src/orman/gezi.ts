// The forest road as a way to be walked: where the lantern ahead of him stands and who stands before it, what the fog hides and gives back, whom he must not walk through, and how the light of one place passes into that of the next (docs/ODALAR.md, D2). Pure reckoning: nothing here draws.

import { salincagaUzak } from './salincak.ts';

/** Metres along the road, and to the left of its middle. */
export type Yer = readonly [s: number, sol: number];
/** The light of a place: his own lantern (W), the night, his pupils, the lantern ahead (W), and how fog, leaves and his hand take it (An in kur.ts). */
export interface Isik { watt: number; gece: number; poz: number; uzakta: number; alevde: number; yigin: number; alisir: number; elkis: number; yaprakta: number; mat: number; cekirdek: number }
export interface Olu { ad: string; yer: Yer; don?: number; boy?: number }  // don: how far turned away from looking along the road
export interface Durak { fener: Yer; olu?: Olu; kalabalik?: true; gecince?: number; yakin?: number; isikta?: number; isik: Partial<Isik>; arkada?: Partial<Isik>; donunce?: Yer }  // arkada: the light while he looks back along the road; donunce: there the lantern burns as soon as he has turned round; isikta: until he has come so far the light of the place before it holds, but for the lantern ahead and the fog round that; yakin: from so many metres on the fog takes the lantern; gecince: it is left behind once he has come so far along the road, and not when he comes near

export const YOLDA: Isik = { watt: 130, gece: 0.65, poz: 0.4, uzakta: 55, alevde: 0.14, yigin: 1, alisir: 0, elkis: 1, yaprakta: 1, mat: 0, cekirdek: 0 };
/** One after another; each light is that of the place's saved view (kanit/YOL/ozet.md), where he carries the lantern as he walks. */
export const DURAKLAR: readonly Durak[] = [
  { fener: [23.6, 0.02], olu: { ad: 'olu_kadin', yer: [23.9, 0.62] }, isik: { watt: 45, gece: 0.46, poz: 0.1 } },
  { fener: [33.2, -0.55], olu: { ad: 'olu_iri', yer: [33.6, -1.15] }, isik: { gece: 0.6, poz: 0.3 } },
  { fener: [43.0, 0.5], olu: { ad: 'olu_kadin_es', yer: [43.5, 1.05] }, isikta: 34.6, isik: { watt: 420, gece: 1.0, poz: 0.65, alevde: 0.08, yigin: 0.4, alisir: 2.5, elkis: 0.5 }, arkada: { gece: 1.35, poz: 0.9 } },
  { fener: [54.0, -0.97], olu: { ad: 'olu_yakin', yer: [51.0, -0.32], don: 0.54 }, isikta: 44, isik: { watt: 420, gece: 0.95, poz: 0.15, uzakta: 26, alevde: 0.05, yigin: 0.3, alisir: 2, elkis: 0.5 } },
  { fener: [66.6, 0.05], olu: { ad: 'olu_bagli', yer: [67.4, -0.45] }, yakin: 7.4, isik: { watt: 300, gece: 0.5, poz: 0.45, uzakta: 32, yaprakta: 2.6 } },
  { fener: [69.8, -0.95], olu: { ad: 'olu_kadin', yer: [71.5, -0.75] }, yakin: 3.6, isik: { watt: 40, gece: 0.75, uzakta: 62 } },
  { fener: [78.6, 7.88], olu: { ad: 'olu_kambur', yer: [78.0, 8.27], don: 1.27 }, gecince: 80.5, isik: { watt: 260, gece: 1.0, poz: 0.6, uzakta: 95 } },
  { fener: [97.75, 0.02], kalabalik: true, isik: { watt: 60, gece: 0.7, uzakta: 56 }, donunce: [82.6, 0.42], arkada: { watt: 12, gece: 0.4, poz: 1.2, uzakta: 800, alevde: 0.03, mat: 1, cekirdek: 0.9 } },
];
export const ILK_METRE = 16, ILK_SOL = -0.55, KALABALIK_METRE = 99, SON_METRE = 93.4;  // where he comes out of the lake's fog; how near the last of them let him
const GERI = 13.4; export const YANI = 2.55;                      // metres: so far back, and so far aside, the road lets him walk
const YAKIN = 4.6, GOZDEN = 7.5;                     // metres from the lantern: from here on the fog takes it while he looks; from there on already when he does not
export const BASLIK = [-5.28, 47.55] as const;       // where the empty bonnet hangs (koy5.py)
const DONER = [[0, 0], [0.22, 0.36], [0.95, 0.40], [1.12, 0.98], [1.80, 1.02], [2.00, 1.66], [2.75, 1.70], [3.05, 2.435]] as const;  // the wrapped head: seconds, radians; it goes in jerks and stands still between them
export const DONUS = DONER.at(-1)![0];

export const yumusak = (s: number): number => { const t = Math.min(Math.max(s, 0), 1); return t * t * (3 - 2 * t); };
/** How far the head has turned so many seconds after it began. */
export const basi = (t: number): number => {
  if (!(t > 0)) return 0;
  const i = DONER.findIndex(([a]) => a > t);
  if (i < 0) return DONER.at(-1)![1];
  const [a, x] = DONER[i - 1]!, [b, y] = DONER[i]!;
  return x + (y - x) * yumusak((t - a) / (b - a));
};

/** The road's middle line: C its points, T the way it runs there, every `her` metres. */
export function cizgiKur(C: readonly (readonly [number, number])[], T: readonly (readonly [number, number])[], her: number) {
  const yolda = (s: number): { x: number; y: number; tx: number; ty: number } => {
    const u = Math.min(Math.max(s / her, 0), C.length - 1.001), i = Math.floor(u), a = u - i, p = C[i]!, q = C[i + 1]!, t = T[i]!, r = T[i + 1]!;
    return { x: p[0] + (q[0] - p[0]) * a, y: p[1] + (q[1] - p[1]) * a, tx: t[0] + (r[0] - t[0]) * a, ty: t[1] + (r[1] - t[1]) * a };
  };
  const nokta = (x: number, y: number): number => {
    let en = Infinity, at = 0;
    for (let i = 0; i < C.length; i++) { const d = (C[i]![0] - x) ** 2 + (C[i]![1] - y) ** 2; if (d < en) { en = d; at = i; } }
    return at;
  };
  /** Where a place lies by the road: metres along it, metres to the left of its middle. */
  const nerede = (x: number, y: number): [number, number] => {
    const at = nokta(x, y), c = C[at]!, t = T[at]!, dx = x - c[0], dy = y - c[1];
    return [at * her + dx * t[0] + dy * t[1], dy * t[0] - dx * t[1]];
  };
  /** The nearest of the line's own points, metres along. */
  const enyakin = (x: number, y: number): number => nokta(x, y) * her;
  const yeri = ([s, sol]: Yer): { x: number; y: number; yon: number } => { const p = yolda(s); return { x: p.x - p.ty * sol, y: p.y + p.tx * sol, yon: Math.atan2(p.ty, p.tx) }; };
  return { yolda, nerede, enyakin, yeri };
}
export type Cizgi = ReturnType<typeof cizgiKur>;

/** Something changes on the road: the lantern and who stands before it are set down anew, somebody is there no more, a head begins to turn. */
export interface Kurulan { durak: (d: Durak) => void; fener: (y: Yer) => void; kalk: (o: Olu) => void; bas: (yer: { x: number; y: number }, aci: number) => void; ses: (ne: 'yutar' | 'boyun' | 'gitti') => void }

export function yolKur(cizgi: Cizgi, kur: Kurulan) {
  let i = 0, yut = 0, yutar = false, dondu = NaN, bakti = 0, once = NaN, ardinda = false, yanar = 1;
  const isik: Isik = { ...YOLDA, ...DURAKLAR[0]!.isik };
  const yer = (d: Durak) => ({ fener: cizgi.yeri(d.fener), olu: d.olu ? cizgi.yeri(d.olu.yer) : null });
  let simdiki = yer(DURAKLAR[0]!), eskisi = simdiki.fener;
  const obur = { x: 0, y: 0, yigin: 0 };
  // whose lantern the fog has taken stands on in the dark; nobody is gone as long as he looks
  let kalan: { olu: Olu; x: number; y: number }[] = [];
  const sonraki = (): void => {
    const { olu } = DURAKLAR[i]!; if (olu && simdiki.olu) kalan.push({ olu, x: simdiki.olu.x, y: simdiki.olu.y });
    eskisi = simdiki.fener; i++; simdiki = yer(DURAKLAR[i]!); dondu = NaN; bakti = 0; yutar = false;
    kalan = kalan.filter((k) => k.olu.ad !== DURAKLAR[i]!.olu?.ad); kur.durak(DURAKLAR[i]!);
  };
  kur.durak(DURAKLAR[0]!);
  return {
    isik,
    /** The second bank of fog: it rises where the lantern will stand next and sinks where it stood, so that nothing appears or is gone in plain sight. */
    obur,
    get durak(): number { return i; },
    /** How much of the lantern ahead the fog has taken, 0 to 1. */
    get yut(): number { return yut; },
    /** How much of the way to the nearest thing is free: the edges of the road, whoever stands on it, the lantern, the bonnet. */
    uzak(x: number, y: number): number {
      const [s, sol] = cizgi.nerede(x, y), { fener, olu } = simdiki;
      let d = Math.min(YANI + 0.25 - Math.abs(sol), s - GERI);
      d = Math.min(d, Math.hypot(x - fener.x, y - fener.y) - 0.16, Math.hypot(x - BASLIK[0], y - BASLIK[1]) - 0.16);
      d = Math.min(d, salincagaUzak(x, y));
      if (olu) d = Math.min(d, Math.hypot(x - olu.x, y - olu.y) - 0.40);
      for (const k of kalan) d = Math.min(d, Math.hypot(x - k.x, y - k.y) - 0.40);
      return d;
    },
    /** One moment: where his eyes are and what way they look (a unit vector on the ground plan). */
    simdi(t: number, x: number, y: number, bx: number, by: number): { s: number; bitti: boolean } {
      const dt = Number.isNaN(once) ? 0 : Math.min(Math.max(t - once, 0), 0.25); once = t;
      const d = DURAKLAR[i]!, [s] = cizgi.nerede(x, y), son = i === DURAKLAR.length - 1, { fener, olu } = simdiki;
      const gozde = (p: { x: number; y: number }): number => { const dx = p.x - x, dy = p.y - y, u = Math.hypot(dx, dy) || 1; return (dx * bx + dy * by) / u; };
      const fu = Math.hypot(fener.x - x, fener.y - y), ou = olu ? Math.hypot(olu.x - x, olu.y - y) : Infinity, gorur = gozde(fener) > 0.45 || (olu !== null && gozde(olu) > 0.45);
      if (d.olu?.ad === 'olu_yakin' && olu) {
        // his lantern falls on her back: she turns her head as far as nobody can; and when he looks away she is gone
        if (Number.isNaN(dondu)) { bakti = ou < 3.1 && gozde(olu) > 0.86 ? bakti + dt : 0; if (bakti > 0.5) { dondu = t; kur.ses('boyun'); } }
        else kur.bas(olu, basi(t - dondu));
        if (!gorur && (s > d.olu.yer[0] + 0.4 || t > dondu + DONUS + 0.6)) { kur.ses('gitti'); sonraki(); }
        else if (!yutar && s > d.olu.yer[0] - 0.7 && gozde(olu) < 0.6) { yutar = true; kur.ses('yutar'); }  // he walks on past her and does not look back: then the fog takes them both
      } else if (!son && !yutar) {
        if (d.gecince === undefined && (fu < GOZDEN || s > d.fener[0]) && !gorur) sonraki();  // behind his back nobody needs the fog
        else if (d.gecince === undefined ? fu < (d.yakin ?? YAKIN) : s > d.gecince) { yutar = true; kur.ses('yutar'); }
      }
      kalan = kalan.filter((k) => { const kalir = gozde(k) > 0.35; if (!kalir) kur.kalk(k.olu); return kalir; });
      // the fog comes over the lantern, and when it opens again it stands as far ahead as before
      yut = yutar ? Math.min(yut + dt / 1.7, 1) : Math.max(yut - dt / 2.6, 0);
      if (yutar && yut === 1) { yutar = false; sonraki(); }
      const burasi = DURAKLAR[i]!, bekler = s < (burasi.isikta ?? -1), isiyan = bekler ? DURAKLAR[i - 1]! : burasi, { yon } = cizgi.yeri([s, 0]), ileri = bx * Math.cos(yon) + by * Math.sin(yon);
      // whichever way he turns the lantern burns before him: while he sees neither place it goes out here and kindles there
      if (burasi.donunce && (ileri < (ardinda ? 0.2 : -0.2)) !== ardinda) { yanar = Math.max(yanar - dt / 0.2, 0); if (yanar === 0) { ardinda = !ardinda; const oraya = ardinda ? burasi.donunce : burasi.fener; simdiki.fener = cizgi.yeri(oraya); kur.fener(oraya); } } else yanar = Math.min(yanar + dt / 0.9, 1);
      const geride = burasi.donunce ? ardinda : ileri < -0.2;
      const hedef: Isik = { ...YOLDA, ...isiyan.isik, ...(bekler && { uzakta: burasi.isik.uzakta ?? YOLDA.uzakta, yigin: burasi.isik.yigin ?? YOLDA.yigin }), ...(geride && isiyan.arkada) }, k = 1 - Math.exp(-dt / (yutar ? 0.7 : 1.4)), y_ = yumusak(yut);
      hedef.gece *= 1 - 0.6 * y_; hedef.poz -= 0.7 * y_;  // the fog that takes the lantern takes light: without this it would stand there as bright as day
      if (kalan.some((o) => Math.hypot(o.x - x, o.y - y) < 3.2)) hedef.alisir = Math.max(hedef.alisir, 1.6);  // close by somebody the lantern must not burn the cloth out
      for (const a of Object.keys(isik) as (keyof Isik)[]) if (a !== 'yigin' && a !== 'uzakta') isik[a] += (hedef[a] - isik[a]) * k;
      isik.yigin = hedef.yigin + (6 - hedef.yigin) * y_; const o = yutar ? cizgi.yeri(DURAKLAR[i + 1]!.fener) : eskisi; obur.x = o.x; obur.y = o.y; obur.yigin = 6 * y_; isik.uzakta = hedef.uzakta * (1 - y_) ** 2 * yumusak(yanar);
      return { s, bitti: son && s > SON_METRE };
    },
  };
}
