// The shore as the visitor finds it: the living lake behind the opening, the way in out of the dark, his walk, the pause, and the fog that takes him where the shore ends (docs/ODALAR.md, D1).
import { Vector3, type WebGPURenderer } from 'three/webgpu';
import { Arayuz } from '../arayuz/arayuz.ts';
import { arizaGoster } from '../ariza.ts';
import { ANAHTAR, ayarlariOku, hareketTercihiDegisti, pikselOrani, type Ayarlar } from '../ayarlar.ts';
import { Girdiler, isaretciKilidi } from '../giris/girdi.ts';
import { cizerKur, kartBitsin, yanYanaDerle } from '../goruntu/cizer.ts';
import { tr } from '../metin/tr.ts';
import { GOZ_BOYU, gezdirKur } from './gezdir.ts';
import { beklenenBayt, gelenBayt, parcalariBirak } from './kok.ts';
import { kiyiyiKur, type An } from './kur.ts';
import { gorus, olcekKur, HEDEF } from './olcek.ts';
import { engelOku, oynaKur } from './oyna.ts';
import { sesKur, type Ses } from './ses.ts';

type Durum = 'acilis' | 'gezi' | 'durak';
const ACILIS = { yer: [-2.2, -17.5, 1.9], hedef: [0.7, 0, 0.7], dar: 25 / 40 } as const;  // behind the opening one looks from over the drowned car along its light, through a longer lens
const SON = 9.6;                                          // metres inland: from here on the fog closes over him
const NOKTA = { dusuk: 1280 * 720, orta: 1600 * 900, yuksek: 1920 * 1080 };  // so many points a picture has at most; finer screens show it a little larger
const YOLDA = 3;                                          // so many pictures may wait for the card at once: behind the closed curtain nothing shows them, and unasked they would pile up for seconds
const SINIR = { karar: 0.9, dur: 0.7, ac: 2.6, son: 3.2, yazi: 5.5 } as const;  // seconds: into the dark, in the dark, out of it; into the fog at the end; how long its word stands

const bekle = (sn: number): Promise<void> => new Promise((r) => { setTimeout(r, sn * 1000); });

/** Opens the shore. A card that cannot draw it ends on its own message; any other failure is thrown to the caller (src/main.ts). */
export async function kiyiyiBaslat(tuval: HTMLCanvasElement): Promise<void> {
  let cizer: WebGPURenderer;
  try { cizer = await cizerKur(tuval); } catch (hata) { arizaGoster(tr.webglMissing, hata); return; }
  // Every listener hangs on this signal; a failed start or a lost device lets go of all of them.
  const kesici = new AbortController();
  try { await ac(tuval, cizer, kesici); } catch (hata) { kesici.abort(); void cizer.setAnimationLoop(null); throw hata; }
}

async function ac(tuval: HTMLCanvasElement, cizer: WebGPURenderer, kesici: AbortController): Promise<void> {
  const { signal } = kesici, kok = document.documentElement, yukleniyor = document.querySelector('.yukleniyor');
  const hareketSorgusu = matchMedia('(prefers-reduced-motion: reduce)'), dokunmatik = matchMedia('(pointer: coarse)').matches;
  let sistemHareketi = hareketSorgusu.matches, ayarlar: Ayarlar = ayarlariOku(localStorage.getItem(ANAHTAR), sistemHareketi);

  // Whatever fails from here on ends it: the loop stops, the visitor is told and can reload. A device can be lost while all is still coming, too.
  let ses: Ses | null = null, kayip = false;
  const dusur = (ileti: string, neden: unknown): void => {
    kayip = true; kesici.abort(); void cizer.setAnimationLoop(null); void ses?.baglam.suspend();
    if (document.pointerLockElement) document.exitPointerLock();
    arizaGoster(ileti, neden);
  };
  const varsayilanKayip = cizer.onDeviceLost;
  cizer.onDeviceLost = (bilgi) => { varsayilanKayip.call(cizer, bilgi); dusur(tr.deviceLost, new Error(`${bilgi.api} device lost: ${bilgi.message}`)); };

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
  const [K, engel] = await Promise.all([kiyiyiKur(cizer, o), engelOku()]);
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
    sesSozu ??= sesKur().then((s) => { parcalariBirak(); ses = s; s.duzey(0); s.yazdir((y) => { if (ayarlar.yaziliSes && durum === 'gezi') arayuz.duyulanYaz(y); }); }).catch((hata: unknown) => { sesSozu = null; console.error(hata); });
    if (!dokunmatik) void isaretciKilidi(tuval);
    await karart(SINIR.karar);
    if (kayip) return;
    yol = oynaKur(K.yerden, K.dal, engel, (y) => { arayuz.eylemYaz(y || null); }, girdiler, () => ayarlar.hareketiAzalt); olcek.bastan();
    gezen = gezdirKur(K, yol, bakisi, true); gezen.simdi(saat);  // so that a pause before the first picture has something to show
    if (import.meta.env.DEV) Object.assign(globalThis, { oyuncu: yol });  // for the tools that walk him
    durumYap('gezi');
    await Promise.all([bekle(SINIR.dur), Promise.race([sesSozu, bekle(4)]), cizilsin(16)]);
    if (kayip) return;
    if (ses) { gezen.sesle(ses); void (ses as Ses).baglam.resume(); (ses as Ses).duzey(ayarlar.ses, 1.2); }
    else void sesSozu.then(() => { if (ses && gezen) { gezen.sesle(ses); ses.duzey(ayarlar.ses, 1.2); } });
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
    yol = null; gezen = null; K.bastan(); olcek.bastan(); durumYap('acilis');
    if (girdiler.egikKilitli) girdiler.egilmeyiDegistir();
    arayuz.egik(false);
    await Promise.all([bekle(0.5), cizilsin(16)]);
    gecis = false; aydinlat(1.2);
  }

  document.addEventListener('pointerlockchange', () => {
    const kilitli = document.pointerLockElement === tuval;
    if (!kilitli && durum === 'gezi' && !gecis && !dokunmatik) durumYap('durak');
    arayuz.kilitIpucu(durum === 'gezi' && !kilitli && !dokunmatik);
  }, { signal });
  globalThis.addEventListener('keydown', (e) => { if (e.key === 'Escape' && durum === 'gezi' && !gecis && !document.pointerLockElement) durumYap('durak'); }, { signal });
  document.addEventListener('pointerlockerror', () => { arayuz.kilitIpucu(durum === 'gezi' && !dokunmatik, true); }, { signal });
  document.addEventListener('visibilitychange', () => { if (document.hidden && durum === 'gezi' && !gecis) durumYap('durak'); }, { signal });

  function boyutla(): void {
    const { en, boy } = o;
    o = olculer(); bakisi = gorus(o.en, o.boy);
    if (o.en !== en || o.boy !== boy) cizer.setSize(o.en, o.boy, false);
    K.boyutla(o);
    if (gezen) Object.assign(gezen.an, bakisi);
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

  // ---- what he meets only later is drawn once before he starts, in the dark: the first look at a thing makes its card's programs, and would hold him up on his way
  const bakarken = (yer: readonly [number, number, number], hedef: readonly [number, number, number], once?: () => void) => (): An => {
    once?.();
    const y = new Vector3(...yer);
    return { ...acilista, ...bakisi, yer: y, arka: y.clone().sub(new Vector3(...hedef)).normalize(), duvar: 1, adim: 0 };
  };
  const bakislar: (() => An)[] = [
    bakarken([3.55, -7.6, 1.4], [1.35, -10.7, 0.5]), bakarken([0, -3.9, 1.4], [0, 1, 1]), bakarken([0.6, 0.1, 0.4], [1.1, 0.75, 0.07], () => { K.kol.goster(true); }), bakarken([7.9, -1.9, 0.5], [9.5, -1.2, 0.3]),
    bakarken([0.2, 4.6, 1.8], [0, 0.4, 0.4], () => { K.baslar(true); K.hal(true); }), bakarken([-0.75, -0.9, 0.8], [-0.4, 1.1, 0.05]), bakarken([...ACILIS.yer], [...ACILIS.hedef], () => { K.bastan(); }),
  ];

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
    const an = gezen && durum !== 'acilis' ? durum === 'durak' ? gezen.an : gezen.simdi(saat) : acilisAni(saat);
    K.ciz(saat, an); cizilen++; sayilan++; yolda++;
    void kartBitsin(cizer).then(bitti, bitti);
    if (durum === 'gezi' && !gecis && an.yer.y > SON) void cik(tr.shore.more).catch(bozuldu);
    if (durum !== 'durak' && !gecis && olcek.kare(gecen, HEDEF[ayarlar.kalite]) !== null) boyutla();
    if (simdi - sonYazim >= 250) {
      kok.dataset.hiz = (1000 * sayilan / (simdi - sonYazim)).toFixed(1); sonYazim = simdi; sayilan = 0;
      kok.dataset.konum = `${an.yer.x.toFixed(2)} ${an.yer.y.toFixed(2)} ${an.yer.z.toFixed(2)}`; kok.dataset.yaw = Math.atan2(-an.arka.x, -an.arka.y).toFixed(3);
    }
  };

  durumYap('acilis'); kok.dataset.camera = 'kiyi'; kok.dataset.olcek = o.olcek.toFixed(2);
  // First every program is asked for, then all of them are made at once, then each look is drawn as it is.
  const derlenen = yanYanaDerle(cizer);
  for (const bir of bakislar) { K.unut(); K.ciz(0, bir()); await bekle(0); }
  await derlenen.bitsin();
  K.tazele();  // what was reckoned without its program is missing
  for (const bir of bakislar) { if (kayip) return; K.unut(); K.ciz(0, bir()); await kartBitsin(cizer); }
  if (kayip) return;
  void cizer.setAnimationLoop(kare);
  // Ready once its first pictures have settled; until then it stays dark.
  await cizilsin(8);
  if (kayip) return;
  parcalariBirak(); yukleniyor?.remove(); aydinlat(2); kok.dataset.sceneReady = 'true';
  window.addEventListener('pagehide', () => { if (durum === 'gezi') durumYap('durak'); void cizer.setAnimationLoop(null); }, { signal });
  window.addEventListener('pageshow', (e) => { if (!e.persisted || kayip) return; onceki = performance.now(); ciz = 1; void cizer.setAnimationLoop(kare); }, { signal });
}
