// The thin layer over the scene (DESIGN §7): opening, pause and settings as quiet text menus on
// charcoal, the one-word action under the eye, and on touch a pause and a crouch button.
import type { Ayarlar, Kalite } from '../ayarlar.ts';
import { tr } from '../metin/tr.ts';

export interface ArayuzOlaylari {
  gir: () => void;
  devam: () => void;
  cik: () => void;
  ayarDegisti: (a: Ayarlar) => void;
  duraklat: () => void;
  egil: () => void;
}

const el = <K extends keyof HTMLElementTagNameMap>(ad: K, sinif?: string, metin?: string): HTMLElementTagNameMap[K] => {
  const e = document.createElement(ad);
  if (sinif) e.className = sinif;
  if (metin !== undefined) e.textContent = metin;
  return e;
};

const dugme = (metin: string, f: () => void, sinif = 'metin-dugme'): HTMLButtonElement => {
  const b = el('button', sinif, metin);
  b.type = 'button';
  b.addEventListener('click', f);
  return b;
};

export class Arayuz {
  readonly kok = el('div', 'arayuz');
  private readonly acilis = el('section', 'katman acilis');
  private readonly durak = el('section', 'katman durak');
  private readonly ayarPaneli = el('section', 'katman ayarlar');
  private readonly eylem = el('p', 'eylem');
  private readonly duyulan = el('p', 'duyulan');
  private duyulanSonu = 0;
  private readonly ipucu = el('p', 'kilit-ipucu', tr.controls.lockHint);
  private suruklemeyiBiliyor = false;
  private readonly dokunma = el('div', 'dokunma');
  private readonly egilDugmesi: HTMLButtonElement;
  readonly cubuk = el('div', 'cubuk');
  private readonly cubukTopu = el('div', 'cubuk-top');
  private ayarDonus: HTMLElement = this.acilis;
  private ayarlar: Ayarlar;
  private hareketKutusu: HTMLInputElement | undefined;
  private readonly olaylar: ArayuzOlaylari;
  readonly dokunmatik: boolean;

  /** soz: what the way in is called here, and how one moves about; kosede: the words of the opening stand in the picture's dark corner instead of before it. */
  constructor(ayarlar: Ayarlar, olaylar: ArayuzOlaylari, dokunmatik: boolean, soz: { gir: string; desktop: string; touch: string; kosede?: boolean } = { gir: tr.opening.enter, desktop: tr.controls.desktop, touch: tr.controls.touch }) {
    this.ayarlar = { ...ayarlar };
    this.olaylar = olaylar;
    this.dokunmatik = dokunmatik;
    this.kok.dataset.dokunmatik = String(dokunmatik);
    if (soz.kosede) { this.acilis.classList.add('kosede', 'ilk'); for (const son of ['animationend', 'animationcancel']) this.acilis.addEventListener(son, () => { this.acilis.classList.remove('ilk'); }); }  // it comes out of the dark once, not after every look at the settings

    // Opening: title, age warning, the way in.
    const baslik = el('h1', undefined, tr.title);
    baslik.id = 'title';
    this.acilis.append(
      baslik,
      el('p', 'uyari', tr.opening.warning),
      this.menu([dugme(soz.gir, () => olaylar.gir(), 'metin-dugme ana'), dugme(tr.opening.settings, () => this.ayarlariAc(this.acilis))]),
      el('p', 'kontroller', dokunmatik ? soz.touch : soz.desktop),
    );

    this.durak.append(
      el('h2', undefined, tr.pause.title),
      this.menu([dugme(tr.pause.resume, () => olaylar.devam(), 'metin-dugme ana'), dugme(tr.pause.settings, () => this.ayarlariAc(this.durak)), dugme(tr.pause.exit, () => olaylar.cik())]),
      el('p', 'kontroller', dokunmatik ? soz.touch : soz.desktop),
    );
    this.durak.setAttribute('role', 'dialog');
    this.durak.setAttribute('aria-modal', 'true');
    this.durak.setAttribute('aria-label', tr.pause.title);

    this.ayarPaneli.setAttribute('role', 'dialog');
    this.ayarPaneli.setAttribute('aria-modal', 'true');
    this.ayarPaneli.setAttribute('aria-label', tr.opening.settings);
    this.ayarlariKur();

    this.eylem.setAttribute('aria-live', 'polite');
    const durakDugmesi = dugme('', () => olaylar.duraklat(), 'dokunma-dugme duraklat');
    durakDugmesi.setAttribute('aria-label', tr.controls.pause);
    this.egilDugmesi = dugme(tr.controls.crouch, () => olaylar.egil(), 'dokunma-dugme egil');
    this.egilDugmesi.setAttribute('aria-pressed', 'false');
    this.cubuk.append(this.cubukTopu);
    this.dokunma.append(durakDugmesi, this.egilDugmesi, this.cubuk);

    for (const k of [this.durak, this.ayarPaneli, this.dokunma, this.ipucu]) k.hidden = true;
    this.kok.append(this.acilis, this.durak, this.ayarPaneli, this.eylem, this.duyulan, this.ipucu, this.dokunma);
    this.kok.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !this.ayarPaneli.hidden) { e.stopPropagation(); this.ayarlariKapat(); }
    });
  }

  private menu(dugmeler: HTMLButtonElement[]): HTMLElement {
    const n = el('nav', 'menu');
    n.append(...dugmeler);
    return n;
  }

  private ayarlariKur(): void {
    const a = this.ayarlar;
    const s = tr.settings;
    const baslik = el('h2', undefined, tr.opening.settings);
    const aralik = (etiket: string, deger: number, min: number, max: number, adim: number, f: (v: number) => void): HTMLElement => {
      const satir = el('label', 'satir');
      const girdi = el('input');
      Object.assign(girdi, { type: 'range', min: String(min), max: String(max), step: String(adim), value: String(deger) });
      girdi.addEventListener('input', () => { f(Number(girdi.value)); this.bildir(); });
      satir.append(el('span', undefined, etiket), girdi);
      return satir;
    };
    const kutu = (etiket: string, deger: boolean, f: (v: boolean) => void): [HTMLElement, HTMLInputElement] => {
      const satir = el('label', 'satir secim'), isaret = el('input');
      isaret.type = 'checkbox';
      isaret.checked = deger;
      isaret.addEventListener('change', () => { f(isaret.checked); this.bildir(); });
      satir.append(isaret, el('span', undefined, etiket));
      return [satir, isaret];
    };
    const [hareket, hareketKutusu] = kutu(s.reduceMotion, a.hareketiAzalt, (v) => { this.ayarlar.hareketiAzalt = v; }), [yazili] = kutu(s.captions, a.yaziliSes, (v) => { this.ayarlar.yaziliSes = v; });
    this.hareketKutusu = hareketKutusu;

    const kalite = el('fieldset', 'kalite');
    kalite.append(el('legend', undefined, s.quality));
    for (const [deger, ad] of [['dusuk', s.low], ['orta', s.medium], ['yuksek', s.high]] as const) {
      const l = el('label');
      const r = el('input');
      Object.assign(r, { type: 'radio', name: 'kalite', value: deger, checked: a.kalite === deger });
      r.addEventListener('change', () => { if (r.checked) { this.ayarlar.kalite = deger as Kalite; this.bildir(); } });
      l.append(r, el('span', undefined, ad));
      kalite.append(l);
    }
    this.ayarPaneli.append(
      baslik,
      aralik(s.sound, a.ses, 0, 1, 0.05, (v) => { this.ayarlar.ses = v; }),
      aralik(s.sensitivity, a.bakisHizi, 0.4, 2.5, 0.05, (v) => { this.ayarlar.bakisHizi = v; }),
      hareket,
      yazili,
      kalite,
      this.menu([dugme(s.close, () => this.ayarlariKapat(), 'metin-dugme ana')]),
    );
  }

  /** The system's reduced-motion choice moved the setting: the checkbox and the kept copy follow (nothing is stored). */
  hareketiAzaltYaz(deger: boolean): void {
    this.ayarlar.hareketiAzalt = deger;
    if (this.hareketKutusu) this.hareketKutusu.checked = deger;
  }

  private bildir(): void { this.olaylar.ayarDegisti({ ...this.ayarlar }); }

  private ayarlariAc(donus: HTMLElement): void {
    this.ayarDonus = donus;
    donus.hidden = true;
    this.ayarPaneli.hidden = false;
    this.ayarPaneli.querySelector<HTMLElement>('input')?.focus();
  }

  private ayarlariKapat(): void {
    this.ayarPaneli.hidden = true;
    this.ayarDonus.hidden = false;
    this.ayarDonus.querySelector<HTMLElement>('.ana')?.focus();
  }

  /** opening | walking | paused */
  durum(d: 'acilis' | 'gezi' | 'durak'): void {
    this.acilis.hidden = d !== 'acilis';
    this.durak.hidden = d !== 'durak';
    this.ayarPaneli.hidden = true;
    this.dokunma.hidden = !(d === 'gezi' && this.dokunmatik);
    const ilk = this.kok.dataset.durum === undefined;
    this.kok.dataset.durum = d;
    if (d !== 'gezi') { this.eylemYaz(null); this.duyulanYaz(''); this.kilitIpucu(false); }
    // on the very first screen nothing is framed before a key asks for it
    if (!ilk) (d === 'acilis' ? this.acilis : this.durak).querySelector<HTMLElement>('.ana')?.focus({ preventScroll: true });
  }

  /** The one word under the eye: "Aç", "Kapat" … or nothing. */
  eylemYaz(metin: string | null): void {
    const yeni = metin ?? '';
    if (this.eylem.textContent !== yeni) this.eylem.textContent = yeni;
    this.eylem.classList.toggle('gorunur', metin !== null);
  }

  /** What is heard, written: it stands as long as one needs to read it. An empty word takes it away. */
  duyulanYaz(metin: string): void {
    clearTimeout(this.duyulanSonu);
    this.duyulan.classList.toggle('gorunur', metin !== '');
    if (!metin) return;
    this.duyulan.textContent = metin;
    this.duyulanSonu = window.setTimeout(() => { this.duyulan.classList.remove('gorunur'); }, 2200 + 70 * metin.length);
  }

  /** How he looks about; `surukle`: the browser keeps the mouse to itself, so he drags. Once he has done so it is not said again. */
  kilitIpucu(goster: boolean, surukle = false): void {
    this.ipucu.textContent = surukle ? tr.controls.dragHint : tr.controls.lockHint;
    this.ipucu.hidden = !goster || (surukle && this.suruklemeyiBiliyor);
  }
  suruklendi(): void { this.suruklemeyiBiliyor = true; this.ipucu.hidden = true; }

  egik(egik: boolean): void {
    if (this.egilDugmesi.getAttribute('aria-pressed') === String(egik)) return;
    this.egilDugmesi.textContent = egik ? tr.controls.stand : tr.controls.crouch;
    this.egilDugmesi.setAttribute('aria-pressed', String(egik));
  }

  cubukGorseli(): { goster: (x: number, y: number) => void; it: (dx: number, dy: number) => void; gizle: () => void } {
    return {
      goster: (x, y) => { this.cubuk.style.translate = `${x}px ${y}px`; this.cubuk.classList.add('gorunur'); this.cubukTopu.style.translate = '0 0'; },
      it: (dx, dy) => { this.cubukTopu.style.translate = `${dx}px ${dy}px`; },
      gizle: () => { this.cubuk.classList.remove('gorunur'); },
    };
  }
}
