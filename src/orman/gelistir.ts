// A developer's window on the forest road: any eye, any moment and any light by numbers in the page's address, and the hooks by which the tools take pictures of it. It is not a part of the game.
import { DataUtils, Vector3 } from 'three/webgpu';
import { cizerKur, yanYanaDerle } from '../goruntu/cizer.ts';
import { sayi, sayilar, sordu, soru, yenidenSor } from '../goruntu/deneme.ts';
import { eldeKur } from '../kiyi/elde.ts';
import type { Sonuk } from '../kiyi/far.ts';
import { GOZ_BOYU } from '../kiyi/gezdir.ts';
import type { Tutus } from '../kiyi/gezi.ts';
import { anlatKur } from './anlat.ts';
import { yoluGez } from './gezdir.ts';
import { ALEVDE } from './sis.ts';
import { IZLEYEN, OLULER, yoluKur, type An } from './kur.ts';
import { DIKILENLER } from './dikilenler.ts';
import { donenlerKur } from './izleyen.ts';
import { KALABALIK } from './oluler.ts';

type Uc = [number, number, number];
const en = sayi('en', 1536), boy = sayi('boy', Math.round(en * 640 / 1536));
const tuval = document.querySelector<HTMLCanvasElement>('#tuval')!, yazi = document.querySelector<HTMLElement>('#yazi')!, durum = document.documentElement.dataset, pencere = window as unknown as Record<string, unknown>;
if (sordu('sade')) yazi.style.display = 'none';
const cizer = await cizerKur(tuval, true);
cizer.setSize(en, boy, false); tuval.style.width = `min(100vw, ${en}px)`;
const K = await yoluKur(cizer, { en, boy, olcek: sayi('olcek', 0.75), sis: sayi('sis', 0.5), ayna: 0.33 });

/** An eye by where it is and what it looks at (goz=x,y,z,tx,ty,tz,lens), or by the road: s=metres along it, metres to the left, height of the eyes, metres ahead at which it looks, how high over the ground there, lens. */
function anKur(yurudu = 0): An {
  const g = sayilar('goz'), s = sayilar('s') ?? [16, 0.2, GOZ_BOYU, 14, 1.15, 24], yer = new Vector3(), bak = new Vector3(); let mercek = 24;
  if (g) { yer.set(...(g.slice(0, 3) as Uc)); bak.set(...(g.slice(3, 6) as Uc)); mercek = g[6]!; } else {
    s[0]! += yurudu; const p = K.yolda(s[0]!), q = K.yolda(s[0]! + s[3]!), x = p.x - p.ty * s[1]!, y = p.y + p.tx * s[1]!;
    yer.set(x, y, K.yerden(x, y) + s[2]!); bak.set(q.x, q.y, K.yerden(q.x, q.y) + s[4]!); mercek = s[5] ?? 24;
  }
  const ax = 18 / mercek, sonuk = (soru('sonuk') ?? '').split(',').filter(Boolean).map((v) => v.split('-').map(Number)) as Sonuk;
  return { yer, arka: yer.clone().sub(bak).normalize(), ax, ay: ax * boy / en, boy: GOZ_BOYU, adim: 0, pay: 0, salinim: 0, poz: sayi('poz', 0), watt: sayi('fener', 85), volt: sayi('volt', 1), sonuk, gece: sayi('gece', 0.65), uzakta: sayi('uzakta', 85), alevde: sayi('alevde', ALEVDE), yigin: sayi('yigin', 1), alisir: sayi('alisir', 0), elkis: sayi('elkis', 1), yaprakta: sayi('yaprakta', 1), mat: sayi('mat', 0), cekirdek: sayi('cekirdek', 0) };
}
const an = anKur();
const tutusu = (): Tutus | null => (sordu('elde') ? (soru('elde') || '0.22,0.53,0.50').split(',').map(Number) as unknown as Tutus : null);
let ELDE = tutusu(), YERDE = sayilar('yerde');
const elde = eldeKur(K.fener, K.esya, K.kol, K.tasinan, K.golgesi, () => {});
/** The other lantern burns so far ahead of him, so far to the left of the road's middle; before it stands one of the dead, his back to him. */
function ileride(): void {
  K.salla(sayi('salincak', -0.15));
  const [once, sol, onde, yana] = (sayilar('ileride') ?? [18, 0.3, 1.6, -0.25]) as [number, number, number, number], s = K.cizgi.enyakin(an.yer.x, an.yer.y) + once, p = K.yolda(s), q = K.yolda(s - onde);
  K.birak(K.uzakFener, 1, p.x - p.ty * sol, p.y + p.tx * sol, 0.7); for (const ad of [...OLULER, 'olu_yakin']) if (ad !== (soru('kim') ?? 'olu_iri')) K.dursun(ad, 0, 4000, 4000, 0); K.dursun(soru('kim') ?? 'olu_iri', 0, q.x - q.ty * yana, q.y + q.tx * yana, Math.atan2(q.ty, q.tx)); K.baksin(q.x - q.ty * yana, q.y + q.tx * yana, sayi('bas', 0));
  const oteki = sayilar('oteki'); if (oteki) K.birak(K.uzakFener, 1, oteki[0]!, oteki[1]!, oteki[2] ?? 0.7);  // the other lantern has left the road: x, y, turn
  K.diz([...(sordu('issiz') ? [] : DIKILENLER), ...(sordu('kalabalik') ? KALABALIK : [])]); if (sordu('kalabalik')) K.dursun(soru('kim') ?? 'olu_iri', 0, 4000, 4000, 0);
  if (sordu('sirt')) for (const o of donenlerKur(K.cizgi, DIKILENLER).hepsi) K.dursun(o.ad, o.hangi, o.x, o.y, Math.atan2(o.y - an.yer.y, o.x - an.yer.x) + o.donuk, o.boy);  // he has passed them: all have turned their backs to him
  const gelen = sayilar('gelen') ?? [4000, 4000]; K.dursun(...IZLEYEN, gelen[0]!, gelen[1]!, gelen[2] ?? 0);  // the one who comes after him: x, y, where she looks
  const olu = sayilar('olu'); if (olu) { K.dursun(soru('kim') ?? 'olu_iri', 0, olu[0]!, olu[1]!, olu[2] ?? 0, olu[3] ?? 1); K.baksin(olu[0]!, olu[1]!, sayi('bas', 0)); }  // or free in the wood: x, y, where he looks
}
// gezi=metres along the road: from there on he walks it as the game has it, by a told walk; what lies before is gone through at once
const GEZI = sordu('gezi') ? sayi('gezi', 0) : null, anlat = GEZI === null ? null : anlatKur(K.cizgi, K.yerden), gezen = anlat && yoluGez(K, anlat.girdiler, { ax: an.ax, ay: an.ay }, () => false);
let gecen = 0;
if (gezen && anlat) for (let s = 0; s < GEZI!; gecen += 1 / 30) { anlat.simdi(gecen, gezen.govde); s = gezen.simdi(gecen).s; if (gecen > 200) break; }
if (!gezen) ileride();
if (YERDE) elde.dursun(YERDE); if (!ELDE && !gezen) K.golgesi.value = 0;  // no lantern in his hand, none in his shadow's

const YURU = sayi('yuru', 0);  // so many metres a second he walks along the road from there (with s=…)
let sayac = 0, ilk = performance.now(), baslangic = ilk, dur = sordu('an') ? sayi('an', 0) : null;
function ciz(t: number): void {
  if (gezen && anlat) {
    anlat.simdi(gecen + t, gezen.govde); const g = gezen.simdi(gecen + t); K.ciz(gecen + t, g.an); sayac++;
    durum.durak = `${g.s.toFixed(1)} ${gezen.yol.durak} ${gezen.yol.yut.toFixed(2)}`; return;
  }
  if (YURU) { const { yer, arka } = anKur(YURU * (performance.now() - baslangic) / 1000), adim = performance.now() / 1000 * 1.75 * Math.PI; an.yer.copy(yer).setZ(yer.z + 0.018 * Math.sin(2 * adim)); an.arka.copy(arka); }
  if (ELDE && !YERDE) an.salinim = elde.simdi(t, K.kacinci(), an.yer, an.arka, ELDE, null).salinim;
  K.ciz(t, an); sayac++;
}

/** The light at some points of the picture. */
pencere.oku = async (hangi: string, noktalar: [number, number][], r = 4): Promise<number[][]> => {
  const h = K.hedef(hangi), out: number[][] = [];
  for (const [x, y] of noktalar) {
    const px = await cizer.readRenderTargetPixelsAsync(h, Math.round(x * h.width) - r, Math.round(y * h.height) - r, 2 * r, 2 * r) as unknown as Uint16Array, t = [0, 0, 0, 0], satir = px.length / (2 * r);
    for (let j = 0; j < 2 * r; j++) for (let i = 0; i < 2 * r; i++) for (let c = 0; c < 4; c++) t[c]! += DataUtils.fromHalfFloat(px[j * satir + i * 4 + c]!) / (4 * r * r);
    out.push(t);
  }
  return out;
};
pencere.ic = { cizer, K };
pencere.bakisi = (sorgu: string): string[] => {
  const kalan = yenidenSor(sorgu, ['goz', 's', 'an', 'poz', 'fener', 'elde', 'yerde', 'gece', 'ampul', 'sonuk', 'volt', 'kendisiz', 'far', 'esinti', 'uzakta', 'ileride', 'oteki', 'gelen', 'issiz', 'sirt', 'olu', 'kalabalik', 'kim', 'bas', 'alevde', 'yigin', 'alisir', 'elkis', 'mat', 'cekirdek', 'yaprakta', 'salincak']);
  Object.assign(an, anKur()); ELDE = tutusu(); YERDE = sayilar('yerde'); dur = sordu('an') ? sayi('an', 0) : null; baslangic = performance.now();
  K.kol.goster(false); K.golgesi.value = 0; K.tasinan.yakin.value = 0; ileride(); if (YERDE) elde.dursun(YERDE); K.yeniden(); durum.kare = '0';
  return kalan;
};
const derlenen = yanYanaDerle(cizer);
K.isin(gezen ? gecen : dur ?? 0, gezen ? gezen.an : an); await derlenen.bitsin(); K.tazele(); baslangic = performance.now();
void cizer.setAnimationLoop(() => {
  ciz(dur ?? (performance.now() - baslangic) / 1000);
  if (performance.now() - ilk > 1000) {
    const fps = 1000 * sayac / (performance.now() - ilk), { triangles, drawCalls } = cizer.info.render;
    sayac = 0; ilk = performance.now();
    void Promise.all([cizer.resolveTimestampsAsync('render'), cizer.resolveTimestampsAsync('compute')]).then(([r]) => {
      if (sordu('say')) durum.sureler = JSON.stringify(K.esya.say());
      yazi.textContent = `${fps.toFixed(1)} kare/sn  çizim ${Number(r ?? 0).toFixed(1)} ms  üçgen ${triangles}  çağrı ${drawCalls}`; durum.hiz = yazi.textContent;
    });
  }
  durum.kare = String(K.kacinci());
});
