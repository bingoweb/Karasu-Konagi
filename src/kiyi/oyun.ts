// The game as the visitor finds it: the living lake behind the opening, the way in out of the dark, his walk along the shore (docs/ODALAR.md, D1), the dark in which he leaves the lake, the forest road (D2), and the forty graves behind the house (D6).
import { Vector3, type WebGPURenderer } from 'three/webgpu';
import { Arayuz } from '../arayuz/arayuz.ts';
import { arizaGoster } from '../ariza.ts';
import { ANAHTAR, ayarlariOku, hareketTercihiDegisti, pikselOrani, type Ayarlar } from '../ayarlar.ts';
import { Girdiler, isaretciKilidi } from '../giris/girdi.ts';
import { cizerKur, kartBitsin, yanYanaDerle } from '../goruntu/cizer.ts';
import { tr } from '../metin/tr.ts';
import { GOZ_BOYU, gezdirKur } from './gezdir.ts';
import { KOK, MEZAR, YOL, beklenenBayt, gelenBayt, onceden, parcalariBirak } from './kok.ts';
import { kiyiyiKur, type An, type Kiyi } from './kur.ts';
import { gorus, olcekKur, HEDEF } from './olcek.ts';
import { engelOku, oynaKur } from './oyna.ts';
import { sesKur, type Ses } from './ses.ts';

type Durum = 'acilis' | 'gezi' | 'durak';
/** A place behind the lake, as the loop knows it: `an` is what he sees now, `simdi` his next moment. */
interface Yer { ad: 'orman' | 'mezar'; an: Pick<An, 'yer' | 'arka' | 'ax' | 'ay'>; simdi: (t: number) => { bitti: boolean }; ciz: (t: number) => void; isin: (t: number) => void; tazele: () => void; boyutla: (o: Parameters<typeof kiyiyiKur>[1]) => void; sesle: () => void; oyuncu: unknown }
/** The sound of the dark before a place: his steps, until he stands there; `sus`: he has left it. */
interface Karanlik { yurur: () => void; varildi: () => void; sus: (sure: number) => void }
const ACILIS = { yer: [-2.2, -17.5, 1.9], hedef: [0.7, 0, 0.7], dar: 25 / 40 } as const;  // behind the opening one looks from over the drowned car along its light, through a longer lens
const SON = 7.0;                                          // metres inland: from here on the wood takes him; sooner beside the beam, where the fog shows him nothing
const NOKTA = { dusuk: 1280 * 720, orta: 1600 * 900, yuksek: 1920 * 1080 };  // so many points a picture has at most; finer screens show it a little larger
const YOLDA = 3;                                          // so many pictures may wait for the card at once: behind the closed curtain nothing shows them, and unasked they would pile up for seconds
const SINIR = { karar: 0.9, dur: 0.7, ac: 2.6, son: 3.2, yazi: 5.5, orman: 2.2, enaz: 7 } as const;  // seconds: into the dark, in the dark, out of it; into the dark at the end; how long its word stands; from the lake into the dark before the wood, and how long that lasts at least

const bekle = (sn: number): Promise<void> => new Promise((r) => { setTimeout(r, sn * 1000); });

/** Opens the shore. A card that cannot draw it ends on its own message; any other failure is thrown to the caller (src/main.ts). */
export async function kiyiyiBaslat(tuval: HTMLCanvasElement): Promise<void> {
  let cizer: WebGPURenderer;
  try { cizer = await cizerKur(tuval); } catch (hata) { arizaGoster(tr.webglMissing, hata); return; }
  // Every listener hangs on this signal; a failed start or a lost device lets go of all of them.
  const kesici = new AbortController();
  try { await ac(tuval, cizer, kesici); } catch (hata) { kesici.abort(); void cizer.setAnimationLoop(null); throw hata; }
}

async function ac(tuval: HTMLCanvasElement, ilkCizer: WebGPURenderer, kesici: AbortController): Promise<void> {
  let cizer = ilkCizer, birakilan = false;  // between two places there is none
  const { signal } = kesici, kok = document.documentElement, yukleniyor = document.querySelector('.yukleniyor');
  const hareketSorgusu = matchMedia('(prefers-reduced-motion: reduce)'), dokunmatik = matchMedia('(pointer: coarse)').matches;
  let sistemHareketi = hareketSorgusu.matches, ayarlar: Ayarlar = ayarlariOku(localStorage.getItem(ANAHTAR), sistemHareketi);

  // Whatever fails from here on ends it: the loop stops, the visitor is told and can reload. A device can be lost while all is still coming, too.
  let ses: Ses | null = null, kayip = false;
  const dusur = (ileti: string, neden: unknown): void => {
    kayip = true; kesici.abort(); if (!birakilan) void cizer.setAnimationLoop(null); void ses?.baglam.suspend();
    if (document.pointerLockElement) document.exitPointerLock();
    arizaGoster(ileti, neden);
  };
  const bekcile = (c: WebGPURenderer): void => {
    const varsayilan = c.onDeviceLost;
    c.onDeviceLost = (bilgi) => { if (c !== cizer || birakilan) return; varsayilan.call(c, bilgi); dusur(tr.deviceLost, new Error(`${bilgi.api} device lost: ${bilgi.message}`)); };
  };
  bekcile(cizer);

  // while it comes one sees that it comes
  const sayac = setInterval(() => { if (yukleniyor) yukleniyor.textContent = `${tr.shore.loading} ${[gelenBayt(), beklenenBayt()].filter((b, i) => i === 0 || b > 0).map((b) => Math.round(b / 1048576)).join(' / ')} MB`; }, 250);
  signal.addEventListener('abort', () => { clearInterval(sayac); });
  const olcek = olcekKur(dokunmatik ? 0.5 : 0.65);
  /** The picture's own points: the window's, as many as the wished quality and the card's patience allow. */
  const olculer = (): Parameters<typeof kiyiyiKur>[1] => {
    const w = Math.max(1, window.innerWidth), h = Math.max(1, window.innerHeight), oran = Math.min(pikselOrani(ayarlar.kalite, window.devicePixelRatio), Math.sqrt(NOKTA[ayarlar.kalite] / (w * h)));
    return { en: Math.max(2, Math.round(w * oran)), boy: Math.max(2, Math.round(h * oran)), olcek: olcek.olcek, sis: 0.5, ayna: 0.33 };
  };
  let o = olculer(), bakisi = gorus(o.en, o.boy);
  cizer.setSize(o.en, o.boy, false);
  let kiyi: Kiyi | null = null, orada: Yer | null = null, duyulan: Karanlik | null = null;  // where he is: only one of them is there at a time
  const engel = await Promise.all([kiyiyiKur(cizer, o).then((k) => { kiyi = k; }), engelOku()]).then(([, e]) => e);
  clearInterval(sayac);
  if (kayip) return;

  // ---- the dark between two places, and the word that stands in it at the end
  const perde = document.createElement('div'), soz = document.createElement('p');
  perde.className = 'perde kapali'; soz.className = 'perde-sozu'; soz.setAttribute('role', 'status'); perde.append(soz); document.body.append(perde);
  const karart = async (sn: number): Promise<void> => { perde.style.transitionDuration = `${sn}s`; perde.classList.add('kapali'); await bekle(sn); };
  /** So many more pictures have been drawn, and the card has finished all of them. In a hidden tab none is drawn: it waits until he looks again. */
  const cizilsin = async (kac: number): Promise<void> => {
    const son = cizilen + kac;
    await new Promise<void>((r) => { const bak = (): void => { if (cizilen >= son || kayip || durum === 'durak') r(); else requestAnimationFrame(bak); }; bak(); });
    if (!kayip) await kartBitsin(cizer);
  };
  const aydinlat = (sn: number): void => { soz.textContent = ''; perde.style.transitionDuration = `${sn}s`; perde.classList.remove('kapali'); };

  let durum: Durum = 'acilis', gecis = false, saat = 0, ciz = 0, cizilen = 0;  // ciz: so many pictures are still to be drawn although the world stands still; cizilen: so many have been drawn, whatever was cut anew meanwhile
  let sesSozu: Promise<void> | null = null, yol: ReturnType<typeof oynaKur> | null = null, gezen: ReturnType<typeof gezdirKur> | null = null;

  hareketSorgusu.addEventListener('change', (e) => {
    ayarlar = hareketTercihiDegisti(ayarlar, sistemHareketi, e.matches); sistemHareketi = e.matches; arayuz.hareketiAzaltYaz(ayarlar.hareketiAzalt);
  }, { signal });
  const arayuz = new Arayuz(ayarlar, {
    gir: () => { void gir().catch(bozuldu); },
    devam: () => { if (gecis) return; durumYap('gezi'); if (!dokunmatik) void isaretciKilidi(tuval); },
    cik: () => { void cik(null).catch(bozuldu); },
    ayarDegisti: (a) => { const eski = ayarlar.kalite; ayarlar = a; localStorage.setItem(ANAHTAR, JSON.stringify(a)); girdiler.bakisHizi = a.bakisHizi; ses?.duzey(a.ses); if (a.kalite !== eski) { olcek.bastan(); boyutla(); } },
    duraklat: () => { durumYap('durak'); },
    egil: () => { girdiler.egilmeyiDegistir(); arayuz.egik(girdiler.egikKilitli); },
  }, dokunmatik, { gir: tr.shore.enter, desktop: tr.shore.desktop, touch: tr.shore.touch, kosede: true });
  document.body.append(arayuz.kok);
  const girdiler = new Girdiler(tuval, { etkilesim: () => { yol?.yap(); }, duraklat: () => { durumYap('durak'); }, suruklendi: () => { arayuz.suruklendi(); } });
  girdiler.cubukGorseli = arayuz.cubukGorseli(); girdiler.bakisHizi = ayarlar.bakisHizi;
  signal.addEventListener('abort', () => { girdiler.kapat(); });

  function bozuldu(neden: unknown): void { dusur(tr.startFailed, neden); }
  function durumYap(d: Durum): void {
    if (d !== 'gezi' && document.pointerLockElement) document.exitPointerLock();
    durum = d; girdiler.etkin = d === 'gezi' && !gecis;
    if (d !== 'gezi') girdiler.birak();
    arayuz.durum(d); kok.dataset.durum = d; olcek.yeniden(); ciz = 1;
    void (d === 'gezi' ? ses?.baglam.resume() : ses?.baglam.suspend());
  }
  /** Out of the picture behind the opening into the dark, and there he stands in the water beside the car. */
  async function gir(): Promise<void> {
    if (gecis) return;
    gecis = true;
    // only a touch or a key lets a page make a sound: now is the moment
    const acilan = sesSozu ??= sesKur().then((s) => { parcalariBirak(); void onceden(YOL); ses = s; s.duzey(0); s.yazdir((y) => { if (ayarlar.yaziliSes && durum === 'gezi') arayuz.duyulanYaz(y); }); }).catch((hata: unknown) => { sesSozu = null; console.error(hata); });
    if (!dokunmatik) void isaretciKilidi(tuval);
    await karart(SINIR.karar);
    if (kayip) return;
    const K = kiyi!;
    yol = oynaKur(K.yerden, K.dal, engel, (y) => { arayuz.eylemYaz(y || null); }, girdiler, () => ayarlar.hareketiAzalt); olcek.bastan();
    gezen = gezdirKur(K, yol, bakisi, true); gezen.simdi(saat);  // so that a pause before the first picture has something to show
    if (import.meta.env.DEV) Object.assign(globalThis, { oyuncu: yol });  // for the tools that walk him
    durumYap('gezi');
    await Promise.all([bekle(SINIR.dur), Promise.race([acilan, bekle(4)]), cizilsin(16)]);
    if (kayip) return;
    if (ses) { gezen.sesle(ses); void (ses as Ses).baglam.resume(); (ses as Ses).duzey(ayarlar.ses, 1.2); }
    else void acilan.then(() => { if (ses && gezen) { gezen.sesle(ses); ses.duzey(ayarlar.ses, 1.2); } });
    gecis = false; girdiler.etkin = durum === 'gezi'; arayuz.kilitIpucu(durum === 'gezi' && !document.pointerLockElement && !dokunmatik);
    aydinlat(ayarlar.hareketiAzalt ? 0.8 : SINIR.ac);
    if (document.hidden) { durumYap('durak'); return; }  // he has turned to something else while it was dark
    await bekle(1.5); ses?.yaz(tr.shore.heard.night);
  }
  /** Back to the opening; `son`: the word that stands in the dark before it. */
  async function cik(son: string | null): Promise<void> {
    if (gecis) return;
    gecis = true; girdiler.etkin = false;
    ses?.duzey(0, son ? 1.1 : 0.25);
    await karart(son ? SINIR.son : 0.6);
    if (son) { soz.textContent = son; await bekle(SINIR.yazi); }
    if (kayip) return;
    if (!kiyi) { location.reload(); return; }  // the lake is gone: the page begins anew, its data are at hand
    yol = null; gezen = null; kiyi.bastan(); olcek.bastan(); durumYap('acilis');
    if (girdiler.egikKilitli) girdiler.egilmeyiDegistir();
    arayuz.egik(false);
    await Promise.all([bekle(0.5), cizilsin(16)]);
    gecis = false; aydinlat(1.2);
  }

  /** Out of the lake's mist into the wood. */
  async function yolaGec(): Promise<void> {
    if (gecis || !kiyi) return;
    const bitik = yol!.G.sonuk.some(([, b]) => b === Infinity);
    await gec(YOL, tr.road.dark, async (calgi) => {
      const [{ yoluKur }, { yoluGez: gezdir }, { ormanSesiKur }] = await Promise.all([import('../orman/kur.ts'), import('../orman/gezdir.ts'), import('../orman/ses.ts')]), s = calgi && ormanSesiKur(calgi);
      return { s, kur: async () => {
        const R = await yoluKur(cizer, o), g = gezdir(R, girdiler, bakisi, () => ayarlar.hareketiAzalt, bitik), duyar = await s?.catch(() => null) ?? null;
        return { ad: 'orman', an: g.an, simdi: g.simdi, ciz: (t) => { R.ciz(t, g.an); }, isin: (t) => { R.isin(t, g.simdi(t).an); }, tazele: R.tazele, boyutla: R.boyutla, sesle: () => { g.sesle(duyar); }, oyuncu: g };
      } };
    });
    void onceden(MEZAR);
  }

  /** From the end of the road, through the house he does not see yet, out of its back door to the graves. */
  const arkayaGec = (): Promise<void> => gec(MEZAR, tr.graves.dark, async (calgi) => {
    const [{ mezarligiKur }, { mezarligiGez: gezdir }, { mezarSesiKur }] = await Promise.all([import('../mezar/kur.ts'), import('../mezar/gezdir.ts'), import('../mezar/ses.ts')]), s = calgi && mezarSesiKur(calgi);
    return { s, kur: async () => {
      const K = await mezarligiKur(cizer, o), g = gezdir(K, girdiler, bakisi, () => ayarlar.hareketiAzalt), duyar = await s?.catch(() => null) ?? null;
      return { ad: 'mezar', an: g.an, simdi: g.simdi, ciz: (t) => { K.ciz(t, g.an); }, isin: (t) => { K.isin(t, g.simdi(t).an); }, tazele: K.tazele, boyutla: K.boyutla, sesle: () => { g.sesle(duyar); }, oyuncu: g };
    } };
  });

  /** From one place to the next. The one he leaves is let go before the other is made: no card need hold both. All he has in this dark are his own steps. */
  async function gec(kok_: string, karanlikta: string, al: (calgi: Ses['calgi'] | null) => Promise<{ s: Promise<Karanlik> | null; kur: () => Promise<Yer> }>): Promise<void> {
    if (gecis) return;
    gecis = true;
    const basla = performance.now();
    await karart(SINIR.orman);  // he walks on while it grows dark
    if (kayip) return;
    girdiler.etkin = false; girdiler.birak(); void cizer.setAnimationLoop(null); arayuz.eylemYaz(null);
    if (kiyi) ses?.sus(3); else duyulan?.sus(3);  // only now: each picture of a place sets its sounds anew
    const { s, kur } = await al(ses?.calgi ?? null);
    duyulan = await s?.catch((hata: unknown) => { console.error(hata); return null; }) ?? null;
    duyulan?.yurur(); soz.textContent = karanlikta;  // half a minute on a slow card: he must not take it for a dead page
    await kartBitsin(cizer);
    if (kayip) return;
    kiyi = null; yol = null; gezen = null; orada = null; birakilan = true; cizer.dispose();
    cizer = await cizerKur(tuval); bekcile(cizer); birakilan = false; yolda = 0;
    o = olculer(); bakisi = gorus(o.en, o.boy); cizer.setSize(o.en, o.boy, false);
    const yeni = await kur(), derlenen = yanYanaDerle(cizer);
    if (kayip) return;
    yeni.isin(saat);
    await derlenen.bitsin();
    yeni.tazele(); yeni.ciz(saat); await kartBitsin(cizer); for (const k of new Set([kok_, YOL, KOK])) parcalariBirak(k);  // each place has read things of those before it, too
    if (kayip) return;
    orada = yeni; olcek.bastan(); boyutla(); kok.dataset.camera = yeni.ad; onceki = performance.now();
    if (import.meta.env.DEV) Object.assign(globalThis, { oyuncu: yeni.oyuncu });
    void cizer.setAnimationLoop(kare);
    await Promise.all([cizilsin(24), bekle(SINIR.enaz - (performance.now() - basla) / 1000)]);
    if (kayip) return;
    duyulan?.varildi(); yeni.sesle();
    gecis = false; girdiler.etkin = durum === 'gezi'; arayuz.kilitIpucu(durum === 'gezi' && !document.pointerLockElement && !dokunmatik);
    aydinlat(ayarlar.hareketiAzalt ? 0.8 : SINIR.ac);
    if (document.hidden) durumYap('durak');
  }

  document.addEventListener('pointerlockchange', () => {
    const kilitli = document.pointerLockElement === tuval;
    if (!kilitli && durum === 'gezi' && !gecis && !dokunmatik) durumYap('durak');
    arayuz.kilitIpucu(durum === 'gezi' && !kilitli && !dokunmatik);
  }, { signal });
  globalThis.addEventListener('keydown', (e) => { if (e.key === 'Escape' && durum === 'gezi' && !gecis && !document.pointerLockElement) durumYap('durak'); }, { signal });
  document.addEventListener('pointerlockerror', () => { arayuz.kilitIpucu(durum === 'gezi' && !dokunmatik, true); }, { signal });
  document.addEventListener('visibilitychange', () => {
    if (gecis) void (document.hidden ? ses?.baglam.suspend() : ses?.baglam.resume());  // his steps in the dark wait for him
    else if (document.hidden && durum === 'gezi') durumYap('durak');
  }, { signal });

  function boyutla(): void {
    if (!kiyi && !orada) return;  // between two places: the next one asks for the window itself
    const { en, boy } = o;
    o = olculer(); bakisi = gorus(o.en, o.boy);
    if (o.en !== en || o.boy !== boy) cizer.setSize(o.en, o.boy, false);
    (orada ?? kiyi)!.boyutla(o);
    for (const g of [gezen, orada]) if (g) Object.assign(g.an, bakisi);
    kok.dataset.olcek = o.olcek.toFixed(2); ciz = 16;  // as many as its smoothing needs to be still
  }
  let bekleyen = 0;
  const boyDegisti = (): void => { clearTimeout(bekleyen); bekleyen = window.setTimeout(() => { olcek.bastan(); boyutla(); }, 160); };  // a window that is being drawn larger sends hundreds of these
  window.addEventListener('resize', boyDegisti, { signal });
  const oranIzle = (): void => { matchMedia(`(resolution: ${window.devicePixelRatio}dppx)`).addEventListener('change', () => { boyDegisti(); oranIzle(); }, { once: true, signal }); };
  oranIzle();

  // ---- what one sees behind the opening
  const goz = new Vector3(...ACILIS.yer), arka = new Vector3(), acilista: An = { yer: goz, arka, ax: 0, ay: 0, boy: GOZ_BOYU, adim: 0, pay: 0, salinim: 0, poz: -0.55, watt: 50, volt: 1, sonuk: [], duvar: 1, gece: 0.65 };
  const acilisAni = (t: number): An => {
    const s = ayarlar.hareketiAzalt ? 0 : 1, [x, y, z] = ACILIS.yer, [hx, hy, hz] = ACILIS.hedef;
    goz.set(x + s * (0.35 * Math.sin(0.043 * t) + 0.01 * Math.sin(0.9 * t)), y + s * 0.45 * Math.sin(0.031 * t + 1), z + s * (0.05 * Math.sin(0.057 * t) + 0.008 * Math.sin(1.1 * t + 2)));
    arka.set(goz.x - hx, goz.y - hy, goz.z - hz).normalize();
    acilista.ax = bakisi.ax * ACILIS.dar; acilista.ay = bakisi.ay * ACILIS.dar;
    return acilista;
  };

  /** What he meets only later is drawn once before he starts, in the dark: the first look at a thing makes its card's programs, and would hold him up on his way. Nothing that lives longer than this may hold the lake. */
  async function isit(K: Kiyi): Promise<void> {
    const bakarken = (yer: readonly [number, number, number], hedef: readonly [number, number, number], once?: () => void) => (): An => {
      once?.();
      const y = new Vector3(...yer);
      return { ...acilista, ...bakisi, yer: y, arka: y.clone().sub(new Vector3(...hedef)).normalize(), duvar: 1, adim: 0 };
    };
    const bakislar: (() => An)[] = [
      bakarken([3.55, -7.6, 1.4], [1.35, -10.7, 0.5]), bakarken([0, -3.9, 1.4], [0, 1, 1]), bakarken([0.6, 0.1, 0.4], [1.1, 0.75, 0.07], () => { K.kol.goster(true); }), bakarken([7.9, -1.9, 0.5], [9.5, -1.2, 0.3]),
      bakarken([0.2, 4.6, 1.8], [0, 0.4, 0.4], () => { K.baslar(true); K.hal(true); }), bakarken([-0.75, -0.9, 0.8], [-0.4, 1.1, 0.05]), bakarken([...ACILIS.yer], [...ACILIS.hedef], () => { K.bastan(); }),
    ];
    // First every program is asked for, then all of them are made at once, then each look is drawn as it is.
    const derlenen = yanYanaDerle(cizer);
    for (const bir of bakislar) { K.unut(); K.ciz(0, bir()); await bekle(0); }
    await derlenen.bitsin();
    K.tazele();  // what was reckoned without its program is missing
    for (const bir of bakislar) { if (kayip) return; K.unut(); K.ciz(0, bir()); await kartBitsin(cizer); }
  }

  // ---- the loop
  let onceki = performance.now(), sonYazim = 0, sayilan = 0, yolda = 0;
  const kare = (): void => { try { birKare(); } catch (hata) { bozuldu(hata); } };
  const bitti = (): void => { yolda--; };
  const birKare = (): void => {
    if (yolda >= YOLDA) return;
    const simdi = performance.now(), gecen = (simdi - onceki) / 1000, dt = Math.min(Math.max(gecen, 0), 0.25);
    onceki = simdi;
    if (durum === 'durak' && ciz <= 0) return;
    ciz--;
    if (durum !== 'durak') saat += dt;
    let an: Pick<An, 'yer' | 'arka'>, bitti_ = false;
    if (orada) {
      an = orada.an;
      if (durum !== 'durak') bitti_ = orada.simdi(saat).bitti;
      orada.ciz(saat);
    } else if (kiyi) {
      const a = gezen && durum !== 'acilis' ? durum === 'durak' ? gezen.an : gezen.simdi(saat) : acilisAni(saat); an = a;
      kiyi.ciz(saat, a);
    } else return;
    cizilen++; sayilan++; yolda++;
    void kartBitsin(cizer).then(bitti, bitti);
    if (durum === 'gezi' && !gecis) {
      if (bitti_) void (orada?.ad === 'orman' ? arkayaGec() : cik(tr.graves.more)).catch(bozuldu);
      else if (kiyi && an.yer.y > SON - Math.min(Math.max(Math.abs(an.yer.x) - 2.2, 0) * 0.6, 1.4) && yol?.elinde(saat)) void yolaGec().catch(bozuldu);
    }
    if (durum !== 'durak' && !gecis && olcek.kare(gecen, HEDEF[ayarlar.kalite]) !== null) boyutla();
    if (simdi - sonYazim >= 250) {
      kok.dataset.hiz = (1000 * sayilan / (simdi - sonYazim)).toFixed(1); sonYazim = simdi; sayilan = 0;
      kok.dataset.konum = `${an.yer.x.toFixed(2)} ${an.yer.y.toFixed(2)} ${an.yer.z.toFixed(2)}`; kok.dataset.yaw = Math.atan2(-an.arka.x, -an.arka.y).toFixed(3);
    }
  };

  durumYap('acilis'); kok.dataset.camera = 'kiyi'; kok.dataset.olcek = o.olcek.toFixed(2);
  await isit(kiyi!);
  if (kayip) return;
  void cizer.setAnimationLoop(kare);
  // Ready once its first pictures have settled; until then it stays dark.
  await cizilsin(8);
  if (kayip) return;
  parcalariBirak(); yukleniyor?.remove(); aydinlat(2); kok.dataset.sceneReady = 'true';
  window.addEventListener('pagehide', () => { if (durum === 'gezi') durumYap('durak'); void cizer.setAnimationLoop(null); }, { signal });
  window.addEventListener('pageshow', (e) => { if (!e.persisted || kayip) return; onceki = performance.now(); ciz = 1; void cizer.setAnimationLoop(kare); }, { signal });
}
