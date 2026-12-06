// A start-up failure never leaves the visitor on "preparing": the loading line goes, an alert with a
// reload button comes, the scene is marked not ready and the cause reaches the console.
import { readFileSync } from 'node:fs';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { arizaGoster } from '../src/ariza.ts';
import { tr } from '../src/metin/tr.ts';

class SahteOge {
  className = '';
  textContent = '';
  type = '';
  silindi = false;
  hidden = false;
  inert = false;
  readonly ozellikler = new Map<string, string>();
  readonly cocuklar: SahteOge[] = [];
  readonly dinleyiciler = new Map<string, () => void>();
  setAttribute(ad: string, deger: string): void { this.ozellikler.set(ad, deger); }
  append(...ogeler: SahteOge[]): void { this.cocuklar.push(...ogeler); }
  addEventListener(tur: string, f: () => void): void { this.dinleyiciler.set(tur, f); }
  remove(): void { this.silindi = true; }
  focus(): void { odak.o = this; }
}

/** The element that holds the focus. */
const odak: { o: SahteOge | null } = { o: null };

describe('start-up failure screen', () => {
  const yukleniyor = new SahteOge();
  const arayuz = new SahteOge();
  const govde = new SahteOge();
  const kok = { dataset: {} as Record<string, string> };
  const yenile = vi.fn();
  const kayit = vi.spyOn(console, 'error');

  beforeEach(() => {
    yukleniyor.silindi = false;
    arayuz.hidden = false;
    arayuz.inert = false;
    odak.o = null;
    govde.cocuklar.length = 0;
    delete kok.dataset.sceneReady;
    yenile.mockClear();
    kayit.mockClear().mockImplementation(() => {});
    vi.stubGlobal('document', {
      documentElement: kok,
      body: govde,
      createElement: () => new SahteOge(),
      querySelector: (secici: string) => secici === '.yukleniyor' ? yukleniyor : secici === '.arayuz' ? arayuz : govde.cocuklar.find((o) => `.${o.className}` === secici) ?? null,
    });
    vi.stubGlobal('location', { reload: yenile });
  });
  afterEach(() => { vi.unstubAllGlobals(); });

  test('the loading line goes and the alert with its reload button comes', () => {
    const neden = new Error('plan bozuk');
    arizaGoster(tr.startFailed, neden);
    expect(yukleniyor.silindi).toBe(true);
    const ariza = govde.cocuklar.find((o) => o.className === 'ariza')!;
    expect(ariza.textContent).toBe('Konak açılamadı. Sayfayı yenileyip yeniden dene.');
    expect(ariza.ozellikler.get('role')).toBe('alert');
    const dugme = ariza.cocuklar.find((o) => o.type === 'button')!;
    expect(dugme.textContent).toBe('Sayfayı yenile');
    dugme.dinleyiciler.get('click')!();
    expect(yenile).toHaveBeenCalledTimes(1);
    expect(kok.dataset.sceneReady).toBe('false');
    expect(kayit).toHaveBeenCalledWith(neden);
  });

  test('the live interface is hidden and inert, and the focus is on the reload button', () => {
    arizaGoster(tr.deviceLost, new Error('kayip'));
    expect(arayuz.hidden).toBe(true);
    expect(arayuz.inert).toBe(true);
    const dugme = govde.cocuklar.find((o) => o.className === 'ariza')!.cocuklar.find((o) => o.type === 'button')!;
    expect(odak.o).toBe(dugme);
  });

  test('a second failure does not stack a second message', () => {
    arizaGoster(tr.startFailed, new Error('a'));
    arizaGoster(tr.deviceLost, new Error('b'));
    expect(govde.cocuklar.filter((o) => o.className === 'ariza')).toHaveLength(1);
    expect(kayit).toHaveBeenCalledTimes(2);
  });
});

describe('the loading line is on the first screen', () => {
  test('index.html carries it, with the text of the strings file', () => {
    const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
    expect(html).toContain(`<p class="yukleniyor" role="status">${tr.loading}</p>`);
  });
});
