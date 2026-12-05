import { mkdirSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import puppeteer from 'puppeteer-core';

const [url = 'http://127.0.0.1:4173/', camera = 'opening', output = 'var/agent/k1-opening.png'] = process.argv.slice(2);
const target = new URL(url);
target.searchParams.set('camera', camera);
const destination = resolve(output);
if (!destination.toLowerCase().endsWith('.png')) throw new Error('Screenshot output must be a PNG');

const browser = await puppeteer.launch({
  browser: 'chrome',
  executablePath: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  headless: true,
});
try {
  const page = await browser.newPage();
  const errors: string[] = [];
  page.on('pageerror', (error) => errors.push(String(error)));
  page.on('requestfailed', (request) => {
    errors.push(`Request failed: ${request.url()} (${request.failure()?.errorText ?? 'unknown error'})`);
  });
  page.on('response', (response) => {
    if (response.status() >= 400) errors.push(`HTTP ${response.status()}: ${response.url()}`);
  });
  await page.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
  try {
    await page.goto(target.href, { waitUntil: 'networkidle0' });
    await page.waitForFunction(
      (name) => document.documentElement.dataset.sceneReady === 'true' &&
        document.documentElement.dataset.camera === name,
      { timeout: 30000 },
      camera,
    );
  } catch (error) {
    const detail = error instanceof Error ? error.message : String(error);
    throw new Error([`Camera ${camera} not ready: ${detail}`, ...errors].join('\n'), { cause: error });
  }
  if (errors.length) throw new Error(errors.join('\n'));
  const title = await page.title();
  const heading = await page.$eval('h1', (element) => element.textContent);
  const image = await page.screenshot({ type: 'png' });
  if (errors.length) throw new Error(errors.join('\n'));
  mkdirSync(dirname(destination), { recursive: true });
  writeFileSync(destination, image);
  console.log(`Page title: ${title}`);
  console.log(`Visible heading: ${heading}`);
  console.log(`Camera: ${camera}`);
  console.log(`Screenshot: ${destination}`);
} finally {
  await browser.close();
}
