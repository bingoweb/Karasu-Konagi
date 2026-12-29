// Input from keyboard and mouse (WASD or arrows, mouse look under pointer lock, E or click) and
// from touch (left thumb walks with a floating stick, right thumb looks, a tap acts). Both feed
// the same intent the body and the test walkers use.
import type { Girdi } from '../yuru/govde.ts';

/** Radians per CSS pixel at view speed 1. */
const FARE = 0.0022;
const DOKUNMA = 0.0048;
const CUBUK = 56;

/** Walking intent from a floating stick: offset in CSS px → forward/right in -1…1 with a dead zone. */
export function cubukGirdisi(dx: number, dy: number, yaricap = CUBUK): { ileri: number; yan: number } {
  const d = Math.hypot(dx, dy);
  if (d < yaricap * 0.12) return { ileri: 0, yan: 0 };
  const olcek = Math.min(1, (d - yaricap * 0.12) / (yaricap * 0.88)) / d;
  return { ileri: -dy * olcek, yan: dx * olcek };
}

export interface GirdiOlaylari {
  etkilesim: () => void;
  duraklat: () => void;
  /** He turns the view by dragging, for the browser keeps the mouse to itself: told once for each drag. */
  suruklendi?: () => void;
}

/** Pointer lock, raw movement first; a refusal is swallowed here and shown by the page's pointerlockerror hint. */
export async function isaretciKilidi(tuval: HTMLCanvasElement): Promise<boolean> {
  try {
    await tuval.requestPointerLock({ unadjustedMovement: true });
    return true;
  } catch {
    try {
      await tuval.requestPointerLock();
      return true;
    } catch {
      return false;
    }
  }
}

export class Girdiler {
  readonly durum: Girdi = { ileri: 0, yan: 0, egil: false, hizli: false };
  bakisX = 0;
  bakisY = 0;
  bakisHizi = 1;
  etkin = false;
  private readonly tuslar = new Set<string>();
  private egilKilit = false;
  private cubuk: { id: number; x0: number; y0: number; x: number; y: number } | null = null;
  private bakis: { id: number; x: number; y: number; t0: number; yol: number } | null = null;
  /** The button held down where the mouse is not locked: how far it was dragged, since when, and whether the lock was refused. */
  private surukle: { yol: number; t0: number; ret: boolean } | null = null;
  private readonly kaldir: (() => void)[] = [];
  readonly tuval: HTMLCanvasElement;
  private readonly olaylar: GirdiOlaylari;
  /** The visual stick, positioned by the touch handler. */
  cubukGorseli: { goster: (x: number, y: number) => void; it: (dx: number, dy: number) => void; gizle: () => void } | null = null;

  constructor(tuval: HTMLCanvasElement, olaylar: GirdiOlaylari) {
    this.tuval = tuval;
    this.olaylar = olaylar;
    const dinle = <K extends keyof WindowEventMap>(hedef: typeof globalThis | HTMLElement, ad: K, f: (e: WindowEventMap[K]) => void, secenek?: AddEventListenerOptions): void => {
      hedef.addEventListener(ad, f as EventListener, secenek);
      this.kaldir.push(() => hedef.removeEventListener(ad, f as EventListener, secenek));
    };
    dinle(globalThis, 'keydown', (e) => this.tus(e, true));
    dinle(globalThis, 'keyup', (e) => this.tus(e, false));
    dinle(globalThis, 'blur', () => this.birak());
    dinle(globalThis, 'mousemove', (e) => {
      const kilitli = document.pointerLockElement === tuval, s = kilitli ? null : this.surukle;
      if (!this.etkin || (!kilitli && !(s && e.buttons & 1))) return;
      const hiz = (kilitli ? FARE : DOKUNMA) * this.bakisHizi;
      this.bakisX += e.movementX * hiz;
      this.bakisY += e.movementY * hiz;
      if (!s) return;
      const once = s.yol;
      s.yol += Math.hypot(e.movementX, e.movementY);
      if (once < 40 && s.yol >= 40) this.olaylar.suruklendi?.();
    });
    dinle(tuval, 'mousedown', (e) => {
      if (!this.etkin || e.button !== 0) return;
      if (document.pointerLockElement === tuval) { this.olaylar.etkilesim(); return; }
      const s = { yol: 0, t0: e.timeStamp, ret: false };
      this.surukle = s;
      void isaretciKilidi(tuval).then((oldu) => { s.ret = !oldu; });
    });
    dinle(globalThis, 'mouseup', (e) => {
      const s = this.surukle;
      this.surukle = null;
      if (this.etkin && s?.ret && document.pointerLockElement !== tuval && s.yol < 6 && e.timeStamp - s.t0 < 300) this.olaylar.etkilesim();
    });
    dinle(tuval, 'pointerdown', (e) => this.dokunmaBasla(e), { passive: false });
    dinle(globalThis, 'pointermove', (e) => this.dokunmaHareket(e), { passive: false });
    dinle(globalThis, 'pointerup', (e) => this.dokunmaBitir(e));
    dinle(globalThis, 'pointercancel', (e) => this.dokunmaBitir(e));
  }

  /** Keys that are held when focus leaves the page are let go. */
  birak(): void {
    this.tuslar.clear();
    this.cubuk = null;
    this.bakis = null;
    this.surukle = null;
    this.cubukGorseli?.gizle();
    this.hesapla();
  }

  egilmeyiDegistir(): void { this.egilKilit = !this.egilKilit; this.hesapla(); }
  get egikKilitli(): boolean { return this.egilKilit; }

  private tus(e: KeyboardEvent, basili: boolean): void {
    if (!this.etkin) return;
    const k = e.code;
    if (basili && !e.repeat) {
      if (k === 'KeyE') { this.olaylar.etkilesim(); return; }
      if (k === 'KeyC') { this.egilmeyiDegistir(); return; }
      if (k === 'KeyP') { this.olaylar.duraklat(); return; }
    }
    const izlenen = ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ShiftLeft', 'ShiftRight'];
    if (!izlenen.includes(k)) return;
    if (k.startsWith('Arrow')) e.preventDefault();
    if (basili) this.tuslar.add(k); else this.tuslar.delete(k);
    this.hesapla();
  }

  private hesapla(): void {
    const t = this.tuslar;
    let ileri = (t.has('KeyW') || t.has('ArrowUp') ? 1 : 0) - (t.has('KeyS') || t.has('ArrowDown') ? 1 : 0);
    let yan = (t.has('KeyD') || t.has('ArrowRight') ? 1 : 0) - (t.has('KeyA') || t.has('ArrowLeft') ? 1 : 0);
    if (this.cubuk) ({ ileri, yan } = cubukGirdisi(this.cubuk.x - this.cubuk.x0, this.cubuk.y - this.cubuk.y0));
    this.durum.ileri = ileri;
    this.durum.yan = yan;
    this.durum.hizli = t.has('ShiftLeft') || t.has('ShiftRight');
    // Crouch is C only: Ctrl held with W would close the tab.
    this.durum.egil = this.egilKilit;
  }

  private dokunmaBasla(e: PointerEvent): void {
    if (!this.etkin || e.pointerType === 'mouse') return;
    e.preventDefault();
    const solda = e.clientX < window.innerWidth * 0.45;
    if (solda && !this.cubuk) {
      this.cubuk = { id: e.pointerId, x0: e.clientX, y0: e.clientY, x: e.clientX, y: e.clientY };
      this.cubukGorseli?.goster(e.clientX, e.clientY);
    } else if (!solda && !this.bakis) {
      this.bakis = { id: e.pointerId, x: e.clientX, y: e.clientY, t0: e.timeStamp, yol: 0 };
    }
    this.hesapla();
  }

  private dokunmaHareket(e: PointerEvent): void {
    if (e.pointerType === 'mouse') return;
    if (this.cubuk?.id === e.pointerId) {
      e.preventDefault();
      this.cubuk.x = e.clientX;
      this.cubuk.y = e.clientY;
      const dx = e.clientX - this.cubuk.x0, dy = e.clientY - this.cubuk.y0;
      const d = Math.hypot(dx, dy);
      const k = d > CUBUK ? CUBUK / d : 1;
      this.cubukGorseli?.it(dx * k, dy * k);
      this.hesapla();
    } else if (this.bakis?.id === e.pointerId) {
      e.preventDefault();
      const dx = e.clientX - this.bakis.x, dy = e.clientY - this.bakis.y;
      this.bakis.yol += Math.hypot(dx, dy);
      this.bakis.x = e.clientX;
      this.bakis.y = e.clientY;
      this.bakisX += dx * DOKUNMA * this.bakisHizi;
      this.bakisY += dy * DOKUNMA * this.bakisHizi;
    }
  }

  private dokunmaBitir(e: PointerEvent): void {
    if (this.cubuk?.id === e.pointerId) {
      this.cubuk = null;
      this.cubukGorseli?.gizle();
      this.hesapla();
    } else if (this.bakis?.id === e.pointerId) {
      // A short, still touch on the look side is a tap: act on what the eye looks at.
      if (e.type === 'pointerup' && this.bakis.yol < 12 && e.timeStamp - this.bakis.t0 < 300) this.olaylar.etkilesim();
      this.bakis = null;
    }
  }

  /** Takes the look movement gathered since the last frame. */
  bakisAl(): { x: number; y: number } {
    const b = { x: this.bakisX, y: this.bakisY };
    this.bakisX = 0;
    this.bakisY = 0;
    return b;
  }

  kapat(): void { for (const f of this.kaldir) f(); }
}
