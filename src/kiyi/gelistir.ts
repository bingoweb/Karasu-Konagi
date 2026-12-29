// A developer's window on the shore: any eye, any moment and any light by numbers in the page's address, and the hooks by which the tools take pictures, films and measurements of it.
// It is not a part of the game: araclar/kiyi.html opens it, and only while the site is being made.
import { DataUtils, Vector3 } from 'three/webgpu';
import { Girdiler } from '../giris/girdi.ts';
import { cizerKur, yanYanaDerle } from '../goruntu/cizer.ts';
import { sayi, sayilar, sordu, soru, yenidenSor } from '../goruntu/deneme.ts';
import { eldeKur } from './elde.ts';
import { yanis, type Sonuk } from './far.ts';
import { GOZ_BOYU, gezdirKur, type Yuruyen } from './gezdir.ts';
import { ILK, geziKur, type Tutus } from './gezi.ts';
import { kiyiyiKur, type An } from './kur.ts';
import { engelOku, oynaKur } from './oyna.ts';
import { sesKur } from './ses.ts';
import { yuzKur } from './yuz.ts';

type Uc = [number, number, number];
type Bes = [number, number, number, number, number];
const en = sayi('en', 1536), boy = sayi('boy', Math.round(en * 640 / 1536)), yuruyor = sordu('gezi') || sordu('oyna');
const tuval = document.querySelector<HTMLCanvasElement>('#tuval')!, yazi = document.querySelector<HTMLElement>('#yazi')!, durum = document.documentElement.dataset, pencere = window as unknown as Record<string, unknown>;
if (sordu('sade')) yazi.style.display = 'none';
const cizer = await cizerKur(tuval, !sordu('film') && !sordu('oyna'));
cizer.setSize(en, boy, false); tuval.style.width = `min(100vw, ${en}px)`;
const K = await kiyiyiKur(cizer, { en, boy, olcek: sayi('olcek', sordu('film') ? 1 : 0.75), sis: sayi('sis', 0.5), ayna: sayi('ayna', 0.33) });

// ---- an eye by its name, or by where it is and what it looks at: x,y,z,tx,ty,tz,lens
function anKur(): An {
  const ad = soru('goz') ?? 'KAM_kiyi_saf', yazili = ad.includes(',') ? ad.split(',').map(Number) as [...Uc, ...Uc, number] : null, adli = K.sahne.goz[yazili ? 'KAM_kiyi_saf' : ad];
  if (!adli) throw new Error(`goz=${ad}`);
  const yer = new Vector3(...(yazili ? yazili.slice(0, 3) : adli.yer) as Uc), arka = yazili ? yer.clone().sub(new Vector3(yazili[3], yazili[4], yazili[5])).normalize() : new Vector3(...adli.arka as Uc);
  const ax = (yazili ? 36 : adli.sensor) / 2 / sayi('mercek', yuruyor ? 25 : yazili ? yazili[6] : adli.mercek), sonuk = (soru('sonuk') ?? '').split(',').filter(Boolean).map((s) => s.split('-').map(Number)) as Sonuk;
  return { yer, arka, ax, ay: ax * boy / en, boy: GOZ_BOYU, adim: 0, pay: 0, salinim: 0, poz: sayi('poz', yazili ? -1.5 : adli.poz), watt: sayi('fener', 85), volt: 1, sonuk, duvar: sayi('duvar', adli.duvar), gece: sayi('gece', 0.65) };
}
const an = anKur(), { yer, arka } = an, mercek = { ax: an.ax, ay: an.ay };

/** A shot: where the eye is and what it looks at, at so many moments (t:x,y,z,tx,ty,tz;…). Between them it glides, and it is a hand that holds it. */
const CEKIM = soru('cekim')?.split(';').map((s) => { const [t, v] = s.split(':') as [string, string]; return { t: Number(t), v: v.split(',').map(Number) }; });
function gez(t: number): void {
  if (!CEKIM) return;
  const n = CEKIM.length, i = Math.min(Math.max(CEKIM.findIndex((c) => c.t > t) - 1, t >= CEKIM[n - 1]!.t ? n - 2 : 0), n - 2), a = CEKIM[i]!, b = CEKIM[i + 1]!, h = b.t - a.t, s = Math.min(Math.max((t - a.t) / h, 0), 1);
  const egim = (j: number, c: number): number => (j <= 0 || j >= n - 1 ? 0 : (CEKIM[j + 1]!.v[c]! - CEKIM[j - 1]!.v[c]!) / (CEKIM[j + 1]!.t - CEKIM[j - 1]!.t));  // at rest where it begins and ends
  const v = a.v.map((p, c) => p * (1 + 2 * s) * (1 - s) ** 2 + egim(i, c) * h * s * (1 - s) ** 2 + b.v[c]! * s * s * (3 - 2 * s) + egim(i + 1, c) * h * s * s * (s - 1)) as [...Uc, ...Uc];
  const el = (q: number): number => 0.55 * Math.sin(1.1 * t + q) + 0.30 * Math.sin(2.3 * t + 2.1 * q) + 0.15 * Math.sin(4.7 * t + 3.3 * q), uz = Math.hypot(v[3] - v[0], v[4] - v[1], v[5] - v[2]);
  yer.set(v[0] + 0.004 * el(0.3), v[1] + 0.004 * el(1.9), v[2] + 0.005 * el(4.0));
  arka.set(yer.x - v[3] - 0.0022 * uz * el(5.2), yer.y - v[4] - 0.0022 * uz * el(2.6), yer.z - v[5] - 0.0022 * uz * el(0.8)).normalize();
}
/** A walk for looking at: from here to there in so many seconds, his head swaying as he goes. */
const YOL = sayilar('yol') as Bes | null;
function yuru(t: number): void {
  if (!YOL) return;
  const [x0, y0, x1, y1, sure] = YOL, s = Math.min(Math.max(t / sure, 0), 1), e = s * s * (3 - 2 * s), adim = Math.hypot(x1 - x0, y1 - y0) * e / 0.68 * Math.PI, hiz = 6 * s * (1 - s) / 1.5;
  yer.x = x0 + (x1 - x0) * e + 0.012 * Math.sin(adim) * hiz; yer.y = y0 + (y1 - y0) * e;
  yer.z = Math.max(0.052 * yer.y, -0.6) + 1.66 + 0.018 * Math.cos(2 * adim) * hiz;
}

// ---- how things stand: the lantern on its branch, on the mud (yerde = x,y,z of its foot and how far it is turned) or in his hand (elde = metres ahead of his eyes, to the left, down to his fist)
const tutusu = (): Tutus | null => (sordu('elde') ? (soru('elde') || '0.22,0.53,0.50').split(',').map(Number) as unknown as Tutus : null);
let YERDE = sayilar('yerde'), ELDE = tutusu(), YUZ = sayilar('yuz');
const elde = eldeKur(K.fener, K.esya, K.kol, K.tasinan, K.golgesi, () => {}), suda = yuzKur(K.esya.yuz as never, K.havuzlar);
if (sordu('sonra')) K.hal(true);
if (sordu('kolsuz')) K.kolGitti();
if (sordu('iceri')) K.gol.iceri(sayi('iceri', 0));
if (YERDE) elde.dursun(YERDE);
K.esya.yuz.titre.value = sayi('titre', -99);

// ---- a way told beforehand, or his own steps
const soz = document.createElement('div');
soz.style.cssText = 'position:fixed;left:50%;bottom:9%;translate:-50% 0;color:#e6dfd3;font:400 17px/1 Georgia,serif;letter-spacing:.08em;text-shadow:0 0 8px #000;opacity:0;transition:opacity .35s';
document.body.append(soz);
const soyle = (y: string): void => { if (y) soz.textContent = y; soz.style.opacity = y ? '1' : '0'; };
let yurunen: ReturnType<typeof oynaKur> | null = null;
if (sordu('oyna')) {
  const girdiler = new Girdiler(tuval, { etkilesim: () => { yurunen?.yap(); }, duraklat: () => { document.exitPointerLock(); } });
  yurunen = oynaKur(K.yerden, K.dal, await engelOku(), soyle, girdiler); girdiler.etkin = true;
}
const yol: Yuruyen | null = yurunen ?? (sordu('gezi') ? geziKur(ILK, K.yerden, K.dal) : null);
const gezen = yol && gezdirKur(K, yol, mercek, sordu('oyna'));
if (gezen && (sordu('oyna') || sordu('ses'))) {  // before his first click or key no browser lets a page make a sound
  const basla = (): void => { removeEventListener('pointerdown', basla); removeEventListener('keydown', basla); void sesKur().then((s) => { gezen.sesle(s); pencere.ses = s; document.addEventListener('visibilitychange', () => { void (document.hidden ? s.baglam.suspend() : s.baglam.resume()); }); }); };
  addEventListener('pointerdown', basla); addEventListener('keydown', basla);
}

let sayac = 0, ilk = performance.now();
function ciz(t: number): void {
  if (gezen) { K.ciz(t, gezen.simdi(t)); if (sordu('oto')) K.bebek(t, 0, 0); } else {
    yuru(t); gez(t);
    if (ELDE && !YERDE) an.salinim = elde.simdi(t, K.kacinci(), yer, arka, ELDE, null).salinim;
    if (YUZ) suda.dur(yer, YUZ[0]!, YUZ[1]!, !!YUZ[2], sordu('sonra'), K.fener.yer.value as Vector3, an.watt);
    K.ciz(t, an);
  }
  sayac++;
}

// ---- for the tools
type Yaprak = 'ham' | 'isik' | 'ayna' | 'sis';
const ampul = sayilar('ampul') ?? K.sahne.lamba.renk, yuvarla = (v: number): number => Math.round(v * 1e4) / 1e4;
/** The light at some points of the picture, before the fog or after it: for comparing with Blender. */
pencere.oku = async (hangi: Yaprak, noktalar: [number, number][], r = 4): Promise<number[][]> => {
  const h = K.hedef(hangi), out: number[][] = [];
  for (const [x, y] of noktalar) {
    const px = await cizer.readRenderTargetPixelsAsync(h, Math.round(x * h.width) - r, Math.round(y * h.height) - r, 2 * r, 2 * r) as unknown as Uint16Array, t = [0, 0, 0, 0], satir = px.length / (2 * r);
    for (let j = 0; j < 2 * r; j++) for (let i = 0; i < 2 * r; i++) for (let c = 0; c < 4; c++) t[c]! += DataUtils.fromHalfFloat(px[j * satir + i * 4 + c]!) / (4 * r * r);
    out.push(t);
  }
  return out;
};
/** A whole sheet, in half numbers. */
pencere.tumu = async (hangi: Yaprak): Promise<{ en: number; boy: number; veri: string }> => {
  const h = K.hedef(hangi), px = await cizer.readRenderTargetPixelsAsync(h, 0, 0, h.width, h.height) as unknown as Uint16Array, satir = px.length / h.height, out = new Uint16Array(h.width * h.height * 4);
  for (let j = 0; j < h.height; j++) out.set(px.subarray(j * satir, j * satir + h.width * 4), j * h.width * 4);
  const b = new Uint8Array(out.buffer);
  let s = '';
  for (let i = 0; i < b.length; i += 32768) s += String.fromCharCode(...b.subarray(i, i + 32768));
  return { en: h.width, boy: h.height, veri: btoa(s) };
};
/** The way told beforehand, moment by moment: his eyes, where he looks (turned from +y towards +x), how high the ground is under him, his steps, and what the headlight gives. */
pencere.yolu = (her: number): unknown => {
  if (!yol) return null;
  const out: number[][] = [];
  for (let t = 0; t <= yol.G.boy; t += her) {
    const d = yol.simdi(t), [r, g, b] = yanis(t, ampul, d.volt, yol.G.sonuk);
    out.push([t, d.goz.x, d.goz.y, d.goz.z, Math.atan2(-d.arka.x, -d.arka.y), K.yerden(d.goz.x, d.goz.y), d.adim, d.hiz, 0.3 * r + 0.6 * g + 0.1 * b, d.duvar].map(yuvarla));
  }
  return { her, sutun: ['t', 'x', 'y', 'z', 'yon', 'zemin', 'adim', 'hiz', 'far', 'duvar'], yol: out, sonuk: yol.G.sonuk, fener: yol.G.fener, kalkik: yol.G.kalkik, sonra: yol.G.sonra };
};
/** One picture of a film: n looks into one, the last of them at the moment t; h: how long a picture lasts. */
pencere.kareCiz = (t: number, n: number, h: number): string => {
  for (let i = n - 1; i >= 0; i--) ciz(t - i * h / n);
  durum.kare = String(K.kacinci());
  return tuval.toDataURL('image/png');
};
pencere.parlaklik = (): [number, number] => [K.olcum.parlak, K.olcum.sivri]; pencere.oyuncu = yol; pencere.ic = { cizer, K };

let baslangic = performance.now(), dur = sordu('an') ? sayi('an', 0) : null;
/** Another eye, another moment, other lamps, without loading the page anew: the address' own names once more; what is not named is as it is without its name. Gives the names that would need a new page. */
pencere.bakisi = (sorgu: string): string[] => {
  const kalan = yenidenSor(sorgu, ['goz', 'mercek', 'an', 'poz', 'fener', 'elde', 'yerde', 'sonra', 'duvar', 'buhar', 'gece', 'ampul', 'sonuk', 'kendisiz', 'yuz', 'titre', 'far', 'esinti', 'perde', 'iceri']), yeni = anKur();
  yer.copy(yeni.yer); arka.copy(yeni.arka); Object.assign(an, yeni, { yer, arka });
  YERDE = sayilar('yerde'); ELDE = tutusu(); YUZ = sayilar('yuz'); dur = sordu('an') ? sayi('an', 0) : null; baslangic = performance.now();
  K.bastan(); if (sordu('sonra')) K.hal(true); if (sordu('iceri')) K.gol.iceri(sayi('iceri', 0)); if (YERDE) elde.dursun(YERDE);
  K.esya.yuz.titre.value = sayi('titre', -99); K.yeniden(); durum.kare = '0';
  return kalan;
};
if (sordu('film')) durum.kare = '1';
else {
  const derlenen = yanYanaDerle(cizer);
  ciz(dur ?? 0); await derlenen.bitsin(); K.tazele(); baslangic = performance.now();
  void cizer.setAnimationLoop(() => {
    ciz(dur ?? (performance.now() - baslangic) / 1000);
    if (performance.now() - ilk > 1000) {
      const fps = 1000 * sayac / (performance.now() - ilk), { triangles, drawCalls } = cizer.info.render;
      sayac = 0; ilk = performance.now();
      void Promise.all([cizer.resolveTimestampsAsync('render'), cizer.resolveTimestampsAsync('compute')]).then(([r, c]) => {
        if (sordu('say')) durum.sureler = JSON.stringify(K.esya.say());
        if (sordu('sureler')) durum.sureler = JSON.stringify([...((cizer.backend as unknown as { timestampQueryPool: Record<string, { timestamps: Map<string, number> } | undefined> }).timestampQueryPool.render?.timestamps ?? new Map()).entries()].slice(-16));
        yazi.textContent = `${fps.toFixed(1)} kare/sn  çizim ${Number(r ?? 0).toFixed(1)} ms  hava ${Number(c ?? 0).toFixed(1)} ms  üçgen ${triangles}  çağrı ${drawCalls}`;
        durum.hiz = yazi.textContent;
      });
    }
    durum.kare = String(K.kacinci());
  });
}
