// Browser check for the built site (dist/): serves it with `vite preview`, drives a desktop and a
// phone walk with real keyboard and touch input, and with --kareler writes the K6 evidence frames.
import { existsSync, mkdirSync, statSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { setTimeout as bekle } from 'node:timers/promises';

/** The game writes dataset.konum and dataset.yaw at 4 Hz; a read waits longer than one period. */
const DATASET_BEKLE = 400;
import puppeteer, { type Browser, type ElementHandle, type Page } from 'puppeteer-core';
import { preview } from 'vite';

const kok = resolve(import.meta.dirname, '..');
const kareModu = process.argv.includes('--kareler');
const GECICI = resolve(kok, 'var/k6-usta');
const KANIT = resolve(kok, 'kanit/K6');
const KAYNAK_LIMITI = 400 * 1024;

function chromeYolu(): string {
  const adaylar = [
    process.env.CHROME,
    'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
    '/usr/bin/google-chrome',
  ].filter((yol): yol is string => Boolean(yol));
  const bulunan = adaylar.find((yol) => existsSync(yol));
  if (!bulunan) {
    throw new Error(`Chrome bulunamadı. CHROME ortam değişkenini ayarlayın. Denenen yollar: ${adaylar.join(', ')}`);
  }
  return bulunan;
}


/** An open page and what it reported; leaving its scope closes the page. */
interface Oturum extends AsyncDisposable { page: Page; hatalar: string[] }

async function sayfaAc(
  tarayici: Browser,
  gorunum: { width: number; height: number; deviceScaleFactor?: number; isMobile?: boolean; hasTouch?: boolean },
): Promise<Oturum> {
  const page = await tarayici.newPage();
  const hatalar: string[] = [];
  page.on('pageerror', (hata) => hatalar.push(`pageerror: ${String(hata)}`));
  page.on('console', (ileti) => {
    if (ileti.type() === 'error') hatalar.push(`console.error: ${ileti.text()}`);
  });
  page.on('requestfailed', (istek) => {
    hatalar.push(`İstek başarısız: ${istek.url()} (${istek.failure()?.errorText ?? 'bilinmeyen hata'})`);
  });
  page.on('response', (yanit) => {
    if (yanit.status() >= 400) hatalar.push(`HTTP ${yanit.status()}: ${yanit.url()}`);
  });
  await page.setViewport({ deviceScaleFactor: 1, ...gorunum });
  return { page, hatalar, [Symbol.asyncDispose]: () => page[Symbol.asyncDispose]() };
}

interface Durum {
  hazir: string; kamera: string; durum: string; konum: [number, number, number]; yaw: number;
  mekan: string; katman: boolean;
}

async function oku(page: Page): Promise<Durum> {
  return page.evaluate(() => {
    const d = document.documentElement.dataset;
    const [x = 0, y = 0, z = 0] = (d.konum ?? '').split(' ').map(Number);
    return {
      hazir: d.sceneReady ?? '', kamera: d.camera ?? '', durum: d.durum ?? '', konum: [x, y, z] as [number, number, number],
      yaw: Number(d.yaw ?? 'NaN'), mekan: d.mekan ?? '',
      katman: document.getElementById('karasu-gelistirici-katmani') !== null,
    };
  });
}

function ozet(durum: Durum, hatalar: string[]): string {
  return [`dataset: ${JSON.stringify(durum)}`, ...hatalar.map((h) => `  ${h}`)].join('\n');
}

async function hataVarsaAt(oturum: Oturum, baglam: string): Promise<void> {
  if (oturum.hatalar.length > 0) throw new Error(`${baglam}: sayfa hataları\n${oturum.hatalar.join('\n')}`);
}

async function hazirBekle(oturum: Oturum, kamera?: string): Promise<void> {
  const { page } = oturum;
  try {
    const sonuc = await page.waitForFunction(() => {
      const d = document.documentElement.dataset.sceneReady;
      return d === 'true' || d === 'false' ? d : false;
    }, { timeout: 60000, polling: 100 });
    if ((await sonuc.jsonValue()) === 'false') throw new Error('GPU başlatılamadı');
    if (kamera !== undefined) {
      await page.waitForFunction((ad) => document.documentElement.dataset.camera === ad, { timeout: 10000, polling: 100 }, kamera);
    }
  } catch (hata) {
    const ileti = hata instanceof Error ? hata.message : String(hata);
    throw new Error(`Sahne hazır olmadı: ${ileti}\n${ozet(await oku(page).catch(() => ({} as Durum)), oturum.hatalar)}`, { cause: hata });
  }
}

async function durumBekle(oturum: Oturum, istenen: 'gezi' | 'durak' | 'acilis', zamanAsimi = 10000): Promise<void> {
  try {
    await oturum.page.waitForFunction((d) => document.documentElement.dataset.durum === d, { timeout: zamanAsimi, polling: 50 }, istenen);
  } catch (hata) {
    throw new Error(`durum "${istenen}" olmadı\n${ozet(await oku(oturum.page), oturum.hatalar)}`, { cause: hata });
  }
}

const yatayMesafe = (a: Durum, b: Durum): number => Math.hypot(b.konum[0] - a.konum[0], b.konum[1] - a.konum[1]);

async function dugmeBul(page: Page, metin: string): Promise<ElementHandle<HTMLButtonElement>> {
  const tutamac = await page.evaluateHandle((aranan) => {
    return [...document.querySelectorAll<HTMLButtonElement>('.acilis button.metin-dugme')]
      .find((b) => b.textContent.trim() === aranan) ?? null;
  }, metin);
  const oge = tutamac.asElement() as ElementHandle<HTMLButtonElement> | null;
  if (!oge) throw new Error(`"${metin}" düğmesi bulunamadı`);
  return oge;
}

async function hataEkraniKaydet(oturum: Oturum, ad: string): Promise<string | null> {
  try {
    mkdirSync(GECICI, { recursive: true });
    const yol = resolve(GECICI, `hata-${ad}.png`);
    writeFileSync(yol, await oturum.page.screenshot({ type: 'png' }));
    return yol;
  } catch {
    return null;
  }
}

/** The grey model of the house's plan; the site itself opens at the lake. */
const ev = (): string => `${anaAdres}/?camera=opening`;

// ---- a. desktop ----

async function masaustu(tarayici: Browser): Promise<void> {
  await using oturum = await sayfaAc(tarayici, { width: 1280, height: 800 });
  const { page } = oturum;
  try {
    await page.goto(ev(), { waitUntil: 'networkidle0' });
    await hazirBekle(oturum);
    const baslik = await page.$eval('h1', (e) => e.textContent);
    if (baslik !== 'Karasu Konağı') throw new Error(`h1 metni beklenen "Karasu Konağı" değil: ${JSON.stringify(baslik)}`);
    if ((await oku(page)).katman) throw new Error('Geliştirici katmanı üretim yapısında bulunmamalı');
    console.log('✓ Masaüstü: sahne hazır, başlık "Karasu Konağı", geliştirici katmanı yok');

    await (await dugmeBul(page, 'Konağa gir')).click();
    await durumBekle(oturum, 'gezi');
    const once = await oku(page);
    // Held until 1 m is walked: a software renderer on a CI machine draws few frames, and a long frame
    // advances the walk by at most 0.1 s, so wall time says nothing about distance there.
    await page.keyboard.down('KeyW');
    const baslangic = Date.now();
    let sonra = once;
    let yol = 0;
    while (yol < 1 && Date.now() - baslangic < 30_000) {
      await bekle(DATASET_BEKLE);
      sonra = await oku(page);
      yol = yatayMesafe(once, sonra);
    }
    await page.keyboard.up('KeyW');
    const sure = ((Date.now() - baslangic) / 1000).toFixed(1);
    if (yol < 1) throw new Error(`W tuşuyla 30 sn içinde yalnızca ${yol.toFixed(2)} m yürüdü (en az 1.0 m beklenir)\n${ozet(sonra, oturum.hatalar)}`);
    console.log(`✓ Masaüstü: W tuşuyla ${sure} sn içinde ${yol.toFixed(2)} m yürüdü`);

    await page.keyboard.press('Escape');
    let yontem = 'Escape';
    try {
      await durumBekle(oturum, 'durak', 2000);
    } catch {
      await page.keyboard.press('KeyP');
      await durumBekle(oturum, 'durak', 3000);
      yontem = 'KeyP (Escape işaretçi kilidi varken duraklatmaz)';
    }
    console.log(`✓ Masaüstü: duraklatma çalıştı (${yontem})`);
    await hataVarsaAt(oturum, 'Masaüstü');
  } catch (hata) {
    const yol = await hataEkraniKaydet(oturum, 'masaustu');
    if (yol) console.error(`Hata ekran görüntüsü: ${yol}`);
    throw hata;
  }
}

// ---- b. phone ----

const TELEFON = { width: 390, height: 844, deviceScaleFactor: 3, isMobile: true, hasTouch: true } as const;

async function dokunmatikMi(page: Page): Promise<boolean> {
  return page.evaluate(() => matchMedia('(pointer: coarse)').matches);
}

/** Opens the phone view in `oturum` and makes sure `(pointer: coarse)` is true; says which route did it. */
async function telefonAc(oturum: Oturum): Promise<string> {
  const { page } = oturum;
  await page.goto(ev(), { waitUntil: 'networkidle0' });
  if (await dokunmatikMi(page)) return 'setViewport(isMobile + hasTouch)';
  const cdp = await page.createCDPSession();
  await cdp.send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
  await cdp.send('Emulation.setEmitTouchEventsForMouse', { enabled: true, configuration: 'mobile' });
  await page.emulateMediaFeatures([{ name: 'pointer', value: 'coarse' }, { name: 'hover', value: 'none' }]);
  await page.reload({ waitUntil: 'networkidle0' });
  if (await dokunmatikMi(page)) return 'CDP Emulation.setTouchEmulationEnabled + emulateMediaFeatures';
  throw new Error('(pointer: coarse) telefon görünümünde doğru olmadı');
}

async function telefonaGir(oturum: Oturum): Promise<void> {
  await hazirBekle(oturum);
  await (await dugmeBul(oturum.page, 'Konağa gir')).tap();
  await durumBekle(oturum, 'gezi');
}

async function telefon(tarayici: Browser): Promise<void> {
  await using oturum = await sayfaAc(tarayici, TELEFON);
  const yontem = await telefonAc(oturum);
  const { page } = oturum;
  try {
    console.log(`✓ Telefon: (pointer: coarse) doğru, yöntem: ${yontem}`);
    await telefonaGir(oturum);
    console.log('✓ Telefon: "Konağa gir" dokunuşuyla gezi başladı');

    for (const sinif of ['duraklat', 'egil']) {
      const kutu = await (await page.$(`.dokunma-dugme.${sinif}`))?.boundingBox();
      if (!kutu) throw new Error(`.dokunma-dugme.${sinif} görünür değil`);
      if (kutu.width < 44 || kutu.height < 44) {
        throw new Error(`.dokunma-dugme.${sinif} ${kutu.width}×${kutu.height} px, en az 44×44 beklenir`);
      }
    }
    console.log('✓ Telefon: duraklat ve eğil düğmeleri görünür ve en az 44×44 px');

    // Left thumb: floating stick, 90 px up over ~2.5 s, then hold.
    const once = await oku(page);
    const sol = await page.touchscreen.touchStart(100, 650);
    for (let i = 1; i <= 25; i++) {
      await sol.move(100, 650 - (90 * i) / 25);
      await bekle(100);
    }
    // Held until 0.8 m is walked, for the same slow-renderer reason as the desktop walk.
    let arada = await oku(page);
    const tutma = Date.now();
    while (yatayMesafe(once, arada) < 0.8 && Date.now() - tutma < 30_000) {
      await bekle(DATASET_BEKLE);
      arada = await oku(page);
    }
    await sol.end();
    const yol = Math.max(yatayMesafe(once, arada), yatayMesafe(once, await oku(page)));
    if (yol < 0.8) throw new Error(`Sol başparmak çubuğu ile yalnızca ${yol.toFixed(2)} m yürüdü (en az 0.8 m beklenir)\n${ozet(arada, oturum.hatalar)}`);
    console.log(`✓ Telefon: sol başparmak çubuğu ${yol.toFixed(2)} m yürüttü`);

    // Right thumb: drag left looks around.
    const yawOnce = (await oku(page)).yaw;
    const sag = await page.touchscreen.touchStart(300, 400);
    for (let i = 1; i <= 10; i++) {
      await sag.move(300 - 10 * i, 400);
      await bekle(40);
    }
    await bekle(150);
    await sag.end();
    await bekle(DATASET_BEKLE);
    const yawSonra = (await oku(page)).yaw;
    const fark = Math.abs(Math.atan2(Math.sin(yawSonra - yawOnce), Math.cos(yawSonra - yawOnce)));
    if (!(fark > 0.1)) throw new Error(`Sağ sürükleme yaw'ı yalnızca ${fark.toFixed(3)} rad değiştirdi (0.1 üstü beklenir)`);
    console.log(`✓ Telefon: sağ sürükleme bakışı ${fark.toFixed(2)} rad döndürdü`);

    await (await page.$('.dokunma-dugme.duraklat'))!.tap();
    await durumBekle(oturum, 'durak');
    console.log('✓ Telefon: duraklat düğmesi duraklattı');
    await hataVarsaAt(oturum, 'Telefon');
  } catch (hata) {
    const yol = await hataEkraniKaydet(oturum, 'telefon');
    if (yol) console.error(`Hata ekran görüntüsü: ${yol}`);
    throw hata;
  }
}

async function darEkran(tarayici: Browser): Promise<void> {
  await using oturum = await sayfaAc(tarayici, { width: 320, height: 640, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  const { page } = oturum;
  try {
    await page.goto(ev(), { waitUntil: 'networkidle0' });
    await page.waitForSelector('.acilis button.metin-dugme', { visible: true, timeout: 30000 });
    const olcu = await page.evaluate(() => ({ kaydirma: document.documentElement.scrollWidth, genislik: window.innerWidth }));
    if (olcu.kaydirma > olcu.genislik) {
      throw new Error(`320 px genişlikte yatay kaydırma var: scrollWidth ${olcu.kaydirma} > innerWidth ${olcu.genislik}`);
    }
    console.log(`✓ 320 px genişlikte açılış ekranında yatay kaydırma yok (${olcu.kaydirma} ≤ ${olcu.genislik})`);
    await hataVarsaAt(oturum, '320 px');
  } catch (hata) {
    const yol = await hataEkraniKaydet(oturum, 'dar');
    if (yol) console.error(`Hata ekran görüntüsü: ${yol}`);
    throw hata;
  }
}

// ---- c. the lake ----

/** The site itself opens at the lake. Where its data or WebGPU is missing it has to say so and must not stay on its loading line; where both are there it has to open, and he has to get out of the car. */
async function kiyi(tarayici: Browser): Promise<void> {
  await using oturum = await sayfaAc(tarayici, { width: 960, height: 540 });
  const { page } = oturum;
  try {
    await page.goto(`${anaAdres}/`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(() => document.documentElement.dataset.sceneReady !== undefined, { timeout: 120_000, polling: 200 });
    const son = await page.evaluate(() => ({ hazir: document.documentElement.dataset.sceneReady, ariza: document.querySelector('.ariza')?.firstChild?.textContent ?? '', yukleniyor: document.querySelector('.yukleniyor') !== null }));
    if (son.yukleniyor) throw new Error('Kıyının açılışında yükleniyor satırı kaldı');
    if (son.hazir === 'true') {
      await (await dugmeBul(page, 'Arabadan in')).evaluate((b) => { b.click(); });
      await page.waitForFunction(() => document.documentElement.dataset.durum === 'gezi' && document.querySelector('.perde:not(.kapali)') !== null, { timeout: 60_000, polling: 200 });
      await hataVarsaAt(oturum, 'Kıyı');
      console.log('✓ Kıyı: göl açıldı, arabadan inildi');
    } else {
      if (!son.ariza) throw new Error('Kıyı açılamadı ama arıza ekranı da gelmedi');
      const acilmali = await page.evaluate(async () => {
        const kart = await (navigator as { gpu?: { requestAdapter: () => Promise<unknown> } }).gpu?.requestAdapter().catch(() => null), veri = await fetch('varlik/kiyi/dizin.json');
        return Boolean(kart) && veri.ok && !veri.headers.get('content-type')?.startsWith('text/html');
      });
      if (acilmali) throw new Error(`Kıyı açılmalıydı: ${son.ariza}`);
      console.log(`✓ Kıyı: açılamayınca arıza ekranı geldi ("${son.ariza}")`);
    }
  } catch (hata) {
    const yol = await hataEkraniKaydet(oturum, 'kiyi');
    if (yol) console.error(`Hata ekran görüntüsü: ${yol}`);
    throw hata;
  }
}

// ---- d. evidence frames ----

async function jpegKaydet(page: Page, dosya: string): Promise<void> {
  mkdirSync(KANIT, { recursive: true });
  const yol = resolve(KANIT, dosya);
  for (const kalite of [82, 76, 70, 64, 58, 52, 50]) {
    const resim = await page.screenshot({ type: 'jpeg', quality: kalite });
    if (resim.byteLength <= KAYNAK_LIMITI) {
      writeFileSync(yol, resim);
      console.log(`✓ ${yol} ${(statSync(yol).size / 1024).toFixed(0)} KB (kalite ${kalite})`);
      return;
    }
  }
  throw new Error(`${dosya} kalite 50'de bile 400 KB üstünde`);
}

async function kareler(tarayici: Browser): Promise<void> {
  for (const ad of ['avlu', 'taslik', 'sofa', 'tavan']) {
    await using oturum = await sayfaAc(tarayici, { width: 1920, height: 1080 });
    try {
      await oturum.page.goto(`${anaAdres}/?camera=${ad}`, { waitUntil: 'networkidle0' });
      await hazirBekle(oturum, ad);
      await bekle(500);
      await hataVarsaAt(oturum, ad);
      await jpegKaydet(oturum.page, `${ad}.jpg`);
    } catch (hata) {
      const yol = await hataEkraniKaydet(oturum, ad);
      if (yol) console.error(`Hata ekran görüntüsü: ${yol}`);
      throw hata;
    }
  }
  await using oturum = await sayfaAc(tarayici, TELEFON);
  await telefonAc(oturum);
  await hazirBekle(oturum);
  await bekle(500);
  await jpegKaydet(oturum.page, 'telefon-acilis.jpg');
  await telefonaGir(oturum);
  await bekle(500);
  await jpegKaydet(oturum.page, 'telefon-gezi.jpg');
  await hataVarsaAt(oturum, 'telefon kareleri');
}

// ---- main ----

if (!existsSync(resolve(kok, 'dist/index.html'))) throw new Error('dist/ yok: önce "pnpm run build" çalıştırın');

const sunucu = await preview({
  root: kok,
  logLevel: 'warn',
  preview: { host: '127.0.0.1', port: 0, strictPort: false, open: false },
});
const adres = sunucu.httpServer.address();
if (adres === null || typeof adres === 'string') throw new Error(`Önizleme sunucusunun adresi okunamadı: ${String(adres)}`);
const anaAdres = `http://127.0.0.1:${adres.port}`;

try {
  await using tarayici = await puppeteer.launch({
    browser: 'chrome',
    executablePath: chromeYolu(),
    headless: true,
    args: [
      '--use-angle=swiftshader',
      '--enable-unsafe-swiftshader',
      '--ignore-gpu-blocklist',
      ...(process.platform === 'linux' ? ['--no-sandbox'] : []),
    ],
  });
  await masaustu(tarayici);
  await telefon(tarayici);
  await darEkran(tarayici);
  await kiyi(tarayici);
  if (kareModu) await kareler(tarayici);
} catch (hata) {
  console.error(`✗ ${hata instanceof Error ? hata.message : String(hata)}`);
  process.exitCode = 1;
} finally {
  await sunucu.close();
}
