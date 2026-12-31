// A developer's window on the chapel path: any eye, any moment and any light by numbers in the page's address, and the hooks by which the tools take pictures of it. It is not a part of the game.
import { DataUtils, Vector3 } from 'three/webgpu';
import { cizerKur, yanYanaDerle } from '../goruntu/cizer.ts';
import { sayi, sayilar, sordu, soru, yenidenSor } from '../goruntu/deneme.ts';
import { eldeKur } from '../kiyi/elde.ts';
import { GOZ_BOYU } from '../kiyi/gezdir.ts';
import type { Tutus } from '../kiyi/gezi.ts';
import { json, SAPEL } from '../kiyi/kok.ts';
import { sapelYolunuKur, type An } from './kur.ts';

type Uc = [number, number, number];
const en = sayi('en', 1536), boy = sayi('boy', Math.round(en * 640 / 1536));
const tuval = document.querySelector<HTMLCanvasElement>('#tuval')!, yazi = document.querySelector<HTMLElement>('#yazi')!, durum = document.documentElement.dataset, pencere = window as unknown as Record<string, unknown>;
const cizer = await cizerKur(tuval, true);
cizer.setSize(en, boy, false); tuval.style.width = `min(100vw, ${en}px)`;
const K = await sapelYolunuKur(cizer, { en, boy, olcek: sayi('olcek', 0.75), sis: sayi('sis', 0.5), ayna: 0.33 });

const yol = (await json<{ yol: [number, number, number][] }>(`${SAPEL}yol.json`)).yol, uzun = yol.map(() => 0); for (let i = 1; i < yol.length; i++) uzun[i] = uzun[i - 1]! + Math.hypot(yol[i]![0] - yol[i - 1]![0], yol[i]![1] - yol[i - 1]![1]);
/** So many metres up the path, so many to its left. */
const yolda = (s: number, sol: number): [number, number] => { let i = 1; while (i < yol.length - 1 && uzun[i]! < s) i++; const [a, b] = [yol[i - 1]!, yol[i]!], d = uzun[i]! - uzun[i - 1]!, t = (s - uzun[i - 1]!) / d, tx = (b[0] - a[0]) / d, ty = (b[1] - a[1]) / d; return [a[0] + (b[0] - a[0]) * t - ty * sol, a[1] + (b[1] - a[1]) * t + tx * sol]; };
/** An eye by where it is and what it looks at (goz=x,y,z,tx,ty,tz,lens), or by the path: s=metres up it, metres to its left, height of the eyes; then the same three for what it looks at, and the lens. */
function anKur(): An {
  const g = sayilar('goz'), yer = new Vector3(), bak = new Vector3(); let mercek = 24;
  if (g) { yer.set(...(g.slice(0, 3) as Uc)); bak.set(...(g.slice(3, 6) as Uc)); mercek = g[6]!; } else {
    const [a, b, h, c, d, k, m] = (sayilar('s') ?? [6.5, 0, GOZ_BOYU, 16, 0, 0.6, 18]) as [number, number, number, number, number, number, number], [x, y] = yolda(a, b), [p, r] = yolda(c, d); yer.set(x, y, K.yerden(x, y) + h); bak.set(p, r, K.yerden(p, r) + k); mercek = m;
  }
  const ax = 18 / mercek, bank = sayilar('obur');
  return { yer, arka: yer.clone().sub(bak).normalize(), ax, ay: ax * boy / en, boy: GOZ_BOYU, adim: 0, pay: 0, salinim: 0, poz: sayi('poz', 0), watt: sayi('fener', 85), gece: sayi('gece', 0.65), uzakta: sayi('uzakta', 120), alevde: sayi('alevde', 0.14), yigin: sayi('yigin', 0), alisir: sayi('alisir', 0), ...(bank && { obur: { x: bank[0]!, y: bank[1]!, yigin: bank[2]! } }), elkis: sayi('elkis', 1), yaprakta: sayi('yaprakta', 1), mat: sayi('mat', 0), cekirdek: sayi('cekirdek', 0), cukurda: sayi('cukurda', 1), kor: sayi('kor', 0) };
}
const an = anKur(), tutusu = (): Tutus | null => (sordu('elde') ? (soru('elde') || '0.22,0.53,0.50').split(',').map(Number) as unknown as Tutus : null);
let ELDE = tutusu(), YERDE = sayilar('yerde');
const elde = eldeKur(K.fener, K.esya, K.kol, K.tasinan, K.golgesi, () => {});
/** Everything stands as the address says. */
function diz(): void { K.dursun(sordu('halkada') ? 'halkada' : sordu('sonuk') ? null : 'tasta'); K.tabut(sayilar('tabut') ?? []); K.isik.ayakta[0]!.value.set(...(YERDE ? [YERDE[0]!, YERDE[1]!, YERDE[2]!, 0.13] : [4000, 4000, 0, 0.3]) as [number, number, number, number]); if (YERDE) elde.dursun(YERDE); else if (!ELDE) K.birak(4000, 4000, 0); if (!ELDE) K.golgesi.value = 0; }
diz();
let sayac = 0, ilk = performance.now(), baslangic = ilk, dur = sordu('an') ? sayi('an', 0) : null;
function ciz(t: number): void {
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
  const kalan = yenidenSor(sorgu, ['goz', 'an', 'poz', 'fener', 'elde', 'yerde', 'gece', 'kendisiz', 'esinti', 'uzakta', 's', 'tabut', 'sonuk', 'halkada', 'kor', 'cukurda', 'alevde', 'yigin', 'obur', 'alisir', 'elkis', 'mat', 'cekirdek', 'yaprakta']);
  delete an.obur; Object.assign(an, anKur()); ELDE = tutusu(); YERDE = sayilar('yerde'); dur = sordu('an') ? sayi('an', 0) : null; baslangic = performance.now();
  K.kol.goster(false); K.golgesi.value = 0; K.tasinan.yakin.value = 0; diz(); K.yeniden(); durum.kare = '0';
  return kalan;
};
yazi.hidden = new URLSearchParams(location.search).has('yazisiz');
const derlenen = yanYanaDerle(cizer);
K.isin(dur ?? 0, an); await derlenen.bitsin(); K.tazele(); baslangic = performance.now();
void cizer.setAnimationLoop(() => {
  ciz(dur ?? (performance.now() - baslangic) / 1000);
  if (performance.now() - ilk > 1000) {
    const fps = 1000 * sayac / (performance.now() - ilk), { triangles, drawCalls } = cizer.info.render;
    sayac = 0; ilk = performance.now();
    void Promise.all([cizer.resolveTimestampsAsync('render'), cizer.resolveTimestampsAsync('compute')]).then(([r]) => { yazi.textContent = `${fps.toFixed(1)} kare/sn  çizim ${Number(r ?? 0).toFixed(1)} ms  üçgen ${triangles}  çağrı ${drawCalls}`; durum.hiz = yazi.textContent; });
  }
  durum.kare = String(K.kacinci());
});
