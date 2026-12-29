// The running walk: the plan becomes a world, the world a grey scene; input moves the body,
// the body moves the eye, visibility picks the places to draw, the loader builds them in order.
import {
  AmbientLight, Box3, Color, DirectionalLight, Frustum, HemisphereLight, Matrix4, NeutralToneMapping,
  PerspectiveCamera, Scene, Vector3, WebGPURenderer,
} from 'three/webgpu';
import { Arayuz } from './arayuz/arayuz.ts';
import { arizaGoster } from './ariza.ts';
import { ANAHTAR, ayarlariOku, hareketTercihiDegisti, pikselOrani, type Ayarlar } from './ayarlar.ts';
import { Girdiler, isaretciKilidi } from './giris/girdi.ts';
import { tr } from './metin/tr.ts';
import { ACIK_HAVA, MekanAgi, portalYakin, type Portal } from './oda/gorunurluk.ts';
import { Yukleyici } from './oda/yukleyici.ts';
import { griSahneKur } from './sahne/gri.ts';
import { Dunya, type Konum } from './yuru/dunya.ts';
import { Govde } from './yuru/govde.ts';
import { Kamera, type Goz } from './yuru/kamera.ts';
import type { Plan } from './yuru/plan.ts';
import { altAdimSayisi, kareSuresi } from './yuru/zaman.ts';

export interface Durus { konum: Konum; yaw: number; pitch: number; acikKapilar?: string[] }

/** Named eye positions: the opening view and the evidence frames (`?camera=`). */
export function duruslar(dunya: Dunya): Record<string, Durus> {
  const yon = (a: Konum, b: { x: number; y: number }) => Math.atan2(b.x - a.x, b.y - a.y);
  const giris = dunya.rotaNoktalari('R-GIRIS');
  const kapi = dunya.gecitler.find((g) => g.id === 'A-GIRIS')!.merkez;
  const avlu = giris[1]!;
  const taslik = giris.find((p) => p.z === 0 && p.y > 0.5) ?? giris[5]!;
  const [, ustUc] = dunya.merdivenUclari('M-ANA');
  const tavan = dunya.rotaNoktalari('R-TAVAN');
  const tavanNokta = tavan.find((p) => p.z > 6) ?? tavan.at(-1)!;
  const cihannuma = tavan.at(-1)!;
  const sahnisin = dunya.plan.acikliklar.some((a) => a.mekanlar[0] === '12' && a.tur === 'pencere');
  const sofaHedef = sahnisin ? { x: 10, y: -1 } : { x: 10, y: 0 };
  return {
    opening: { konum: avlu, yaw: yon(avlu, kapi), pitch: 0.12 },
    avlu: { konum: avlu, yaw: yon(avlu, kapi), pitch: 0.1, acikKapilar: ['A-AVLU'] },
    taslik: { konum: taslik, yaw: yon(taslik, { x: 13, y: 7.2 }), pitch: 0.05, acikKapilar: ['A-GIRIS'] },
    sofa: { konum: ustUc, yaw: yon(ustUc, sofaHedef), pitch: -0.02, acikKapilar: ['K-BAS', 'K-HAR'] },
    // From the attic's west end, looking down its length at the cihannuma stair.
    tavan: { konum: { x: 4, y: tavanNokta.y, z: tavanNokta.z }, yaw: yon({ x: 4, y: tavanNokta.y, z: 0 }, cihannuma), pitch: 0.12, acikKapilar: ['K-CIH'] },
  };
}

/**
 * Opens the walk. A renderer that cannot start ends on its own message; any other failure on the
 * way is thrown to the caller (src/main.ts), which shows the start-up failure screen.
 */
export async function oyunuBaslat(plan: Plan, tuval: HTMLCanvasElement, kamera: string): Promise<void> {
  const renderer = new WebGPURenderer({ canvas: tuval, antialias: true });
  renderer.toneMapping = NeutralToneMapping;
  renderer.toneMappingExposure = 1.05;
  try {
    await renderer.init();
  } catch (hata) {
    arizaGoster(tr.webglMissing, hata);
    return;
  }
  // Every listener of the walk hangs on this signal; a failed start or a lost device lets go of all of them.
  const kesici = new AbortController();
  try {
    await sahneyiKur(plan, tuval, kamera, renderer, kesici);
  } catch (hata) {
    kesici.abort();
    renderer.setAnimationLoop(null);
    void renderer.dispose().catch(console.error);
    throw hata;
  }
}

async function sahneyiKur(plan: Plan, tuval: HTMLCanvasElement, kamera: string, renderer: WebGPURenderer, kesici: AbortController): Promise<void> {
  const { signal } = kesici;
  const kok = document.documentElement;
  // The loading line is already on the page (index.html); it goes once the first frame is on screen.
  const yukleniyor = document.querySelector('.yukleniyor');
  const dunya = new Dunya(plan);
  const ag = new MekanAgi(dunya);
  const durus = duruslar(dunya);
  // An unknown `?camera=` falls back to the opening view instead of a blank page.
  if (!durus[kamera]) kamera = 'opening';
  const secili = durus[kamera]!;

  const hareketSorgusu = matchMedia('(prefers-reduced-motion: reduce)');
  let sistemHareketi = hareketSorgusu.matches;
  let ayarlar: Ayarlar = ayarlariOku(localStorage.getItem(ANAHTAR), sistemHareketi);
  const dokunmatik = matchMedia('(pointer: coarse)').matches;

  const sahne = new Scene();
  sahne.background = new Color('#2b3138');
  // A grey plan must read everywhere: soft sky fill, a neutral fill for rooms, a mild low sun.
  sahne.add(new HemisphereLight('#c3cbd5', '#5a554f', 1.5));
  sahne.add(new AmbientLight('#d8d4ce', 0.55));
  const gunes = new DirectionalLight('#f1dcc2', 1.25);
  // Low western sun (bearing 240°); raised to 14° so the grey plan reads.
  const yukseklik = (14 * Math.PI) / 180, kerteriz = (240 * Math.PI) / 180;
  gunes.position.set(Math.sin(kerteriz) * Math.cos(yukseklik) * 60, Math.sin(yukseklik) * 60, -Math.cos(kerteriz) * Math.cos(yukseklik) * 60);
  sahne.add(gunes);
  const kamera3 = new PerspectiveCamera(60, 1, 0.05, 400);
  kamera3.rotation.order = 'YXZ';
  const gri = griSahneKur(dunya, ag);
  sahne.add(gri.kok);

  let govde = new Govde(dunya, secili.konum, secili.yaw);
  govde.pitch = secili.pitch;
  for (const id of secili.acikKapilar ?? []) dunya.kapilar.find((k) => k.aciklikId === id)?.ac(true);
  const goz = new Kamera(govde);
  const yukleyici = new Yukleyici(ag, async (d) => {
    gri.dugumuKur(d);
    await new Promise((r) => setTimeout(r, 0));
  });

  let durum: 'acilis' | 'gezi' | 'durak' = 'acilis';
  // Paused or on the opening screen the world stands still; only a change of state or size draws again.
  let ciz = true;
  // The system's choice can change while the page is open: follow it unless the visitor chose otherwise.
  hareketSorgusu.addEventListener('change', (e) => {
    ayarlar = hareketTercihiDegisti(ayarlar, sistemHareketi, e.matches);
    sistemHareketi = e.matches;
    arayuz.hareketiAzaltYaz(ayarlar.hareketiAzalt);
  }, { signal });
  const arayuz = new Arayuz(ayarlar, {
    gir: () => gir(),
    devam: () => gir(),
    cik: () => { govde = new Govde(dunya, durus.opening!.konum, durus.opening!.yaw); govde.pitch = durus.opening!.pitch; goz.yerlestir(govde); durumYap('acilis'); },
    ayarDegisti: (a) => { ayarlar = a; localStorage.setItem(ANAHTAR, JSON.stringify(a)); uygula(); },
    duraklat: () => durumYap('durak'),
    egil: () => { girdiler.egilmeyiDegistir(); arayuz.egik(girdiler.egikKilitli); },
  }, dokunmatik);
  document.body.append(arayuz.kok);
  const girdiler = new Girdiler(tuval, { etkilesim: () => etkiles(), duraklat: () => durumYap('durak'), suruklendi: () => arayuz.suruklendi() });
  girdiler.cubukGorseli = arayuz.cubukGorseli();

  function durumYap(d: typeof durum): void {
    if (d !== 'gezi' && document.pointerLockElement) document.exitPointerLock();
    durum = d;
    girdiler.etkin = d === 'gezi';
    if (d !== 'gezi') girdiler.birak();
    arayuz.durum(d);
    kok.dataset.durum = d;
    ciz = true;
  }
  function gir(): void {
    durumYap('gezi');
    if (!dokunmatik) void isaretciKilidi(tuval);
  }
  function etkiles(): void {
    const h = dunya.etkilesim(govde);
    if (h) kok.dataset.sonEtkilesim = `${h.kapi.aciklikId}:${h.eylem}`;
  }
  document.addEventListener('pointerlockchange', () => {
    const kilitli = document.pointerLockElement === tuval;
    if (!kilitli && durum === 'gezi' && !dokunmatik) durumYap('durak');
    arayuz.kilitIpucu(durum === 'gezi' && !kilitli && !dokunmatik);
  }, { signal });
  globalThis.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && durum === 'gezi' && !document.pointerLockElement) durumYap('durak');
  }, { signal });
  document.addEventListener('pointerlockerror', () => arayuz.kilitIpucu(durum === 'gezi' && !dokunmatik, true), { signal });
  document.addEventListener('visibilitychange', () => { if (document.hidden && durum === 'gezi') durumYap('durak'); }, { signal });

  function uygula(): void {
    girdiler.bakisHizi = ayarlar.bakisHizi;
    boyutla();
  }
  function boyutla(): void {
    const w = Math.max(1, window.innerWidth), h = Math.max(1, window.innerHeight);
    renderer.setPixelRatio(pikselOrani(ayarlar.kalite, window.devicePixelRatio));
    renderer.setSize(w, h, false);
    kamera3.aspect = w / h;
    // 60° vertical on wide screens; on a portrait phone keep at least 60° across.
    const yatay = Math.tan(Math.PI / 6);
    kamera3.fov = (Math.min(Math.PI / 2, 2 * Math.atan(w >= h ? yatay : yatay / kamera3.aspect)) * 180) / Math.PI;
    kamera3.updateProjectionMatrix();
    ciz = true;
  }
  window.addEventListener('resize', boyutla, { signal });
  // A new pixel ratio (the window moved to another screen, browser zoom) fires no resize: watch for it.
  const oranIzle = (): void => {
    matchMedia(`(resolution: ${window.devicePixelRatio}dppx)`).addEventListener('change', () => { boyutla(); oranIzle(); }, { once: true, signal });
  };
  oranIzle();
  uygula();

  // ---- visibility ----
  const frustum = new Frustum();
  const kutu = new Box3();
  const nokta = new Vector3();
  const mat = new Matrix4();
  const portalGorulur = (p: Portal, g: Goz): boolean => {
    if (portalYakin(p, g.x, g.y)) return true;
    const k = p.koseler!;
    kutu.makeEmpty();
    for (const c of k) kutu.expandByPoint(nokta.set(c.x, c.z, -c.y));
    kutu.expandByScalar(0.05);
    return frustum.intersectsBox(kutu);
  };
  let sonMekan = '';
  const gorunenBul = (g: Goz): Set<string> => {
    mat.multiplyMatrices(kamera3.projectionMatrix, kamera3.matrixWorldInverse);
    frustum.setFromProjectionMatrix(mat);
    const m = dunya.mekanBul(g.x, g.y, govde.konum.z);
    const bas = m ? ag.dugum(m.id) : ACIK_HAVA;
    if (bas !== sonMekan) { sonMekan = bas; void yukleyici.oncelikle(ag.gorunenler(bas, () => true), bas); }
    if (kok.dataset.mekan !== (m?.id ?? '')) kok.dataset.mekan = m?.id ?? '';
    return ag.gorunenler(bas, (p) => portalGorulur(p, g));
  };

  // ---- the loop ----
  let onceki = performance.now();
  let sonYazim = -1;
  const govdeler: Govde[] = [govde];
  let gelistirici: ((dt: number, gorunen: number) => void) | null = null;
  if (import.meta.env.DEV) {
    const { gelistiriciKatmani } = await import('./gelistirici/katman.ts');
    gelistirici = gelistiriciKatmani(renderer, () => sonMekan, ag.dugumler.length);
  }
  const kare = (): void => {
    const simdi = performance.now();
    const dt = kareSuresi(simdi, onceki);
    onceki = simdi;
    if (durum !== 'gezi' && !ciz) return;
    ciz = false;
    if (durum === 'gezi') {
      const b = girdiler.bakisAl();
      govde.yaw += b.x;
      govde.pitch = Math.max(-1.45, Math.min(1.45, govde.pitch - b.y));
      const sayi = altAdimSayisi(dt);
      const sure = dt / sayi;
      govdeler[0] = govde;
      for (let i = 0; i < sayi; i++) {
        govde.adim(sure, girdiler.durum);
        dunya.adim(sure, govdeler);
      }
      const h = dunya.etkilesimHedefi(govde);
      arayuz.eylemYaz(h ? (h.eylem === 'open' ? tr.interaction.open : tr.interaction.close) : null);
      arayuz.egik(girdiler.egikKilitli);
    }
    gri.kapilariGuncelle();
    const g = goz.guncelle(govde, durum === 'gezi' ? dt : 0, ayarlar.hareketiAzalt);
    kamera3.position.set(g.x, g.z, -g.y);
    kamera3.rotation.set(g.pitch, -g.yaw, g.roll);
    kamera3.updateMatrixWorld();
    const gorunen = gorunenBul(g);
    gri.gorunur(gorunen);
    renderer.render(sahne, kamera3);
    // The state the checks read is written four times a second, not every frame.
    if (simdi - sonYazim >= 250) {
      sonYazim = simdi;
      kok.dataset.konum = `${govde.konum.x.toFixed(2)} ${govde.konum.y.toFixed(2)} ${govde.konum.z.toFixed(2)}`;
      kok.dataset.yaw = govde.yaw.toFixed(3);
      kok.dataset.gorunen = [...gorunen].toSorted().join(' ');
    }
    gelistirici?.(dt, gorunen.size);
  };

  // A lost GPU device ends the walk: the loop stops, the visitor is told and can reload.
  let kayip = false;
  const varsayilanKayip = renderer.onDeviceLost;
  renderer.onDeviceLost = (bilgi) => {
    varsayilanKayip.call(renderer, bilgi);
    kayip = true;
    kesici.abort();
    renderer.setAnimationLoop(null);
    // No pause screen: the failure screen is all the visitor gets. Walking input is switched off.
    if (document.pointerLockElement) document.exitPointerLock();
    girdiler.etkin = false;
    girdiler.birak();
    arizaGoster(tr.deviceLost, new Error(`${bilgi.api} device lost: ${bilgi.message}`));
  };

  // The places in view are built before the first picture.
  goz.yerlestir(govde);
  kamera3.position.set(goz.goz.x, goz.goz.z, -goz.goz.y);
  kamera3.rotation.set(goz.goz.pitch, -goz.goz.yaw, 0);
  kamera3.updateMatrixWorld();
  const ilk = gorunenBul(goz.goz);
  for (const d of ilk) gri.dugumuKur(d);
  await yukleyici.oncelikle(ilk, sonMekan);
  if (kayip) return;
  renderer.setAnimationLoop(kare);
  if (kamera === 'opening') durumYap('acilis');
  else { durumYap('gezi'); girdiler.etkin = false; arayuz.durum('gezi'); }
  kok.dataset.camera = kamera;
  // Ready once the places in view are built and one frame is on screen; the rest keeps loading behind it.
  await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  if (kayip) return;
  yukleniyor?.remove();
  kok.dataset.sceneReady = 'true';
  // Leaving the page pauses the walk; a page brought back from the back/forward cache draws again.
  window.addEventListener('pagehide', () => { if (durum === 'gezi') durumYap('durak'); renderer.setAnimationLoop(null); }, { signal });
  window.addEventListener('pageshow', (e) => {
    if (!e.persisted || kayip) return;
    onceki = performance.now();
    ciz = true;
    renderer.setAnimationLoop(kare);
  }, { signal });
}
