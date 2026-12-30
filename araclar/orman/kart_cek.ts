// node araclar/orman/kart_cek.ts <address of araclar/kart.html> <out folder> [families…]: the plants' pictures from eight sides, for all that stands farther off than a few metres.
// Needs the page's server (VITE_ORMAN pointing to the road's data) and Chrome (CHROME, if it lies elsewhere). Can be run again; afterwards kart_doldur.py.
import { mkdirSync, writeFileSync } from 'node:fs';
import puppeteer from 'puppeteer-core';

interface Aile { en: number; boy: number; foto?: string; turler: string[] }
interface Cekim { r: number; z0: number; z1: number; a: string; b: string }
const sirayla = (ad: string, n: number): string[] => Array.from({ length: n }, (_, i) => `${ad}_${i}`);
const YAN = 8, AILE: Record<string, Aile> = {
  egrelti: { en: 192, boy: 128, turler: [0, 1, 2].flatMap((g) => sirayla(`egrelti_${g}`, 8)) },
  ot: { en: 192, boy: 96, foto: 'ot', turler: sirayla('ot', 9) },
  cali: { en: 160, boy: 128, foto: 'cali', turler: sirayla('cali', 4) },
};
const [adres, cikti, ...yalniz] = process.argv.slice(2);
if (!adres || !cikti) throw new Error('usage: node araclar/orman/kart_cek.ts <address of araclar/kart.html> <out folder> [families…]');
mkdirSync(cikti, { recursive: true });

const tarayici = await puppeteer.launch({ executablePath: process.env.CHROME ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--enable-unsafe-webgpu', '--enable-gpu', '--ignore-gpu-blocklist'], protocolTimeout: 120_000 });
try {
  const sayfa = await tarayici.newPage();
  sayfa.on('pageerror', (e) => { console.error('page:', e); });
  await sayfa.goto(adres); await sayfa.waitForFunction(() => 'cek' in window, { timeout: 40_000 });
  for (const [aile, { en, boy, foto, turler }] of Object.entries(AILE)) {
    if (yalniz.length > 0 && !yalniz.includes(aile)) continue;
    const say: { ad: string; r: number; z0: number; z1: number }[] = [], a: Buffer[] = [], b: Buffer[] = [], uc = (x: number): number => Number(x.toFixed(4));
    for (const ad of turler) {
      const c = await sayfa.evaluate(async (...x) => (window as unknown as { cek: (...y: unknown[]) => Promise<Cekim> }).cek(...x), ad, en, boy, YAN, foto);
      say.push({ ad, r: uc(c.r), z0: uc(c.z0), z1: uc(c.z1) }); a.push(Buffer.from(c.a, 'base64')); b.push(Buffer.from(c.b, 'base64'));
    }
    writeFileSync(`${cikti}/kart_${aile}_a.ham`, Buffer.concat(a)); writeFileSync(`${cikti}/kart_${aile}_b.ham`, Buffer.concat(b));
    writeFileSync(`${cikti}/kart_${aile}.json`, JSON.stringify({ en, boy, yan: YAN, turler: say })); console.log('KART', aile, turler.length);
  }
} finally { await tarayici.close(); }
