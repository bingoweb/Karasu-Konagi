// A developer's window on the forty graves: any eye, any moment and any light by numbers in the page's address, and the hooks by which the tools take pictures of it. It is not a part of the game.
import { DataUtils, Vector3 } from 'three/webgpu';
import { cizerKur, yanYanaDerle } from '../goruntu/cizer.ts';
import { sayi, sayilar, sordu, soru, yenidenSor } from '../goruntu/deneme.ts';
import { eldeKur } from '../kiyi/elde.ts';
import { GOZ_BOYU } from '../kiyi/gezdir.ts';
import type { Tutus } from '../kiyi/gezi.ts';
import { anlatKur } from './anlat.ts';
import { mezarligiGez } from './gezdir.ts';
import { mezarligiKur, type An } from './kur.ts';

type Uc = [number, number, number];
const en = sayi('en', 1536), boy = sayi('boy', Math.round(en * 640 / 1536));
const tuval = document.querySelector<HTMLCanvasElement>('#tuval')!, yazi = document.querySelector<HTMLElement>('#yazi')!, durum = document.documentElement.dataset, pencere = window as unknown as Record<string, unknown>;
const cizer = await cizerKur(tuval, true);
cizer.setSize(en, boy, false); tuval.style.width = `min(100vw, ${en}px)`;
const K = await mezarligiKur(cizer, { en, boy, olcek: sayi('olcek', 0.75), sis: sayi('sis', 0.5), ayna: 0.33 });

/** An eye by where it is and what it looks at (goz=x,y,z,tx,ty,tz,lens), or by a grave: m=its number, metres toward its feet from its middle, metres to the left of that way, height of the eyes; then the same three for what it looks at, and the lens. */
function anKur(): An {
  const g = sayilar('goz'), yer = new Vector3(), bak = new Vector3(); let mercek = 24;
  if (g) { yer.set(...(g.slice(0, 3) as Uc)); bak.set(...(g.slice(3, 6) as Uc)); mercek = g[6]!; } else {
    const [n, a, b, h, c, d, k, m] = (sayilar('m') ?? [40, 1.33, 0.1, GOZ_BOYU, -0.02, 0, 0, 14]) as [number, number, number, number, number, number, number, number], { yer: q, u } = K.yerler.mezarlar[n - 1]!, at = (s: number, l: number): [number, number] => [q[0] + u[0] * s - u[1] * l, q[1] + u[1] * s + u[0] * l];
    const [x, y] = at(a, b), [p, r] = at(c, d); yer.set(x, y, K.yerden(x, y) + h); bak.set(p, r, q[2] + k); mercek = m;
  }
  const ax = 18 / mercek, bank = sayilar('obur');
  return { yer, arka: yer.clone().sub(bak).normalize(), ax, ay: ax * boy / en, boy: GOZ_BOYU, adim: 0, pay: 0, salinim: 0, poz: sayi('poz', 0), watt: sayi('fener', 85), gece: sayi('gece', 0.65), uzakta: sayi('uzakta', 200), alevde: sayi('alevde', 0.14), yigin: sayi('yigin', 0), alisir: sayi('alisir', 0), ...(bank && { obur: { x: K.yerler.mezarlar[bank[0]! - 1]!.yer[0], y: K.yerler.mezarlar[bank[0]! - 1]!.yer[1], yigin: bank[1]! } }), elkis: sayi('elkis', 1), yaprakta: sayi('yaprakta', 1), mat: sayi('mat', 0), cekirdek: sayi('cekirdek', 0) };
}
const an = anKur(), tutusu = (): Tutus | null => (sordu('elde') ? (soru('elde') || '0.22,0.53,0.50').split(',').map(Number) as unknown as Tutus : null);
let ELDE = tutusu(), YERDE = sayilar('yerde');
const elde = eldeKur(K.fener, K.esya, K.kol, K.tasinan, K.golgesi, () => {});
/** gezi=seconds: he walks past the graves as the game has it, by a told walk, and there it is stopped; with `surer` it goes on from there. */
let gezen: ReturnType<typeof mezarligiGez> | null = null, anlat: ReturnType<typeof anlatKur> | null = null, gecen = 0;
function yurut(): void {
  gezen = anlat = null; gecen = 0; K.gitsin(false); K.mumYansin(true);
  if (!sordu('gezi')) return;
  K.kapat(false); const ax = 18 / sayi('mercek', 17), govde: { durum: any; bakisAl: any } = { durum: null, bakisAl: null };
  const G = mezarligiGez(K, { get durum() { return govde.durum; }, bakisAl: () => govde.bakisAl() }, { ax, ay: ax * boy / en }, () => false); anlat = anlatKur(G.yol, K.yerden); govde.durum = anlat.girdiler.durum; govde.bakisAl = anlat.girdiler.bakisAl;
  const olan: string[] = []; for (const S = sayi('gezi', 0); gecen < S; gecen += 1 / 30) { anlat.simdi(gecen, G.govde); G.simdi(gecen); for (const o of G.olanlar()) if (o !== 'halka') olan.push(`${o} ${gecen.toFixed(1)}`); }
  gezen = G; durum.olan = olan.join(', '); durum.nerede = `${G.govde.konum.x.toFixed(2)} ${G.govde.konum.y.toFixed(2)}`;
}
/** Everything stands as the address says. */
function diz(): void { K.kapat(sordu('kapali')); const [a, b] = sayilar('sallanti') ?? [0.03, 0.05]; K.salla(a!, b!); K.isik.ayakta[0]!.value.set(...(YERDE ? [YERDE[0]!, YERDE[1]!, YERDE[2]!, 0.13] : [4000, 4000, 0, 0.3]) as [number, number, number, number]); if (YERDE) elde.dursun(YERDE); else if (!ELDE) K.birak(4000, 4000, 0); if (!ELDE) K.golgesi.value = 0; }
diz(); yurut();
let sayac = 0, ilk = performance.now(), baslangic = ilk, dur = sordu('an') ? sayi('an', 0) : null;
function ciz(t: number): void {
  if (gezen && anlat) { const S = gecen + t; if (sordu('surer')) { anlat.simdi(S, gezen.govde); gezen.simdi(S); } K.ciz(S, gezen.an); sayac++; return; }
  if (ELDE && !YERDE) an.salinim = elde.simdi(t, K.kacinci(), an.yer, an.arka, ELDE, null).salinim; K.ciz(t, an); sayac++; }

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
  const kalan = yenidenSor(sorgu, ['goz', 'm', 'an', 'poz', 'fener', 'elde', 'yerde', 'gece', 'kendisiz', 'esinti', 'uzakta', 'alevde', 'yigin', 'obur', 'alisir', 'elkis', 'mat', 'cekirdek', 'yaprakta', 'sallanti', 'kapali', 'gezi', 'surer', 'mercek']);
  delete an.obur; Object.assign(an, anKur()); ELDE = tutusu(); YERDE = sayilar('yerde'); dur = sordu('an') ? sayi('an', 0) : null; baslangic = performance.now();
  K.kol.goster(false); K.golgesi.value = 0; K.tasinan.yakin.value = 0; diz(); yurut(); K.yeniden(); durum.kare = '0';
  return kalan;
};
yazi.hidden = new URLSearchParams(location.search).has('yazisiz');
const derlenen = yanYanaDerle(cizer);
const yuruyen = gezen as ReturnType<typeof mezarligiGez> | null; K.isin(yuruyen ? gecen : dur ?? 0, yuruyen ? yuruyen.an : an); await derlenen.bitsin(); K.tazele(); baslangic = performance.now();
void cizer.setAnimationLoop(() => {
  ciz(dur ?? (performance.now() - baslangic) / 1000);
  if (performance.now() - ilk > 1000) {
    const fps = 1000 * sayac / (performance.now() - ilk), { triangles, drawCalls } = cizer.info.render;
    sayac = 0; ilk = performance.now();
    void Promise.all([cizer.resolveTimestampsAsync('render'), cizer.resolveTimestampsAsync('compute')]).then(([r]) => { yazi.textContent = `${fps.toFixed(1)} kare/sn  çizim ${Number(r ?? 0).toFixed(1)} ms  üçgen ${triangles}  çağrı ${drawCalls}`; durum.hiz = yazi.textContent; });
  }
  durum.kare = String(K.kacinci());
});
