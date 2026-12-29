// Keyboard, mouse and touch input in Node: a fake page (an event target standing in for the
// window, a canvas that is one too, a document with the pointer lock) drives the real Girdiler.
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { Girdiler, cubukGirdisi } from '../../src/giris/girdi.ts';

class KlavyeOlayi extends Event {
  readonly code: string;
  readonly repeat: boolean;
  constructor(tur: 'keydown' | 'keyup', code: string, repeat = false) {
    super(tur, { cancelable: true });
    this.code = code;
    this.repeat = repeat;
  }
}

interface ImlecAyrinti { id?: number; tur?: string; x?: number; y?: number; zaman?: number; hareketX?: number; hareketY?: number; dugme?: number; basili?: number }

/** A PointerEvent or MouseEvent with the fields the input reads; `timeStamp` is set by the test. */
class ImlecOlayi extends Event {
  readonly pointerId: number;
  readonly pointerType: string;
  readonly clientX: number;
  readonly clientY: number;
  readonly movementX: number;
  readonly movementY: number;
  readonly button: number;
  readonly buttons: number;
  readonly zaman: number;
  constructor(tur: string, a: ImlecAyrinti = {}) {
    super(tur, { cancelable: true });
    this.pointerId = a.id ?? 1;
    this.pointerType = a.tur ?? 'touch';
    this.clientX = a.x ?? 0;
    this.clientY = a.y ?? 0;
    this.movementX = a.hareketX ?? 0;
    this.movementY = a.hareketY ?? 0;
    this.button = a.dugme ?? 0;
    this.buttons = a.basili ?? 0;
    this.zaman = a.zaman ?? 0;
  }
  override get timeStamp(): number { return this.zaman; }
}

class SahteTuval extends EventTarget {
  readonly requestPointerLock = vi.fn((): Promise<void> => Promise.resolve());
  getBoundingClientRect(): DOMRect { return { left: 0, top: 0, width: 1000, height: 600 } as DOMRect; }
}

const GENISLIK = 1000;

interface Sayfa {
  pencere: EventTarget;
  tuval: SahteTuval;
  belge: { pointerLockElement: unknown };
  girdiler: Girdiler;
  etkilesim: ReturnType<typeof vi.fn>;
  duraklat: ReturnType<typeof vi.fn>;
  suruklendi: ReturnType<typeof vi.fn>;
  basili: (code: string, repeat?: boolean) => void;
  birakildi: (code: string) => void;
  imlec: (tur: string, a?: ImlecAyrinti, hedef?: EventTarget) => void;
  dinleyici: () => number;
}

function sayfaKur(): Sayfa {
  const pencere = new EventTarget();
  let dinleyici = 0;
  const ekle = pencere.addEventListener.bind(pencere);
  const kaldir = pencere.removeEventListener.bind(pencere);
  vi.stubGlobal('addEventListener', (...a: Parameters<typeof ekle>) => { dinleyici++; ekle(...a); });
  vi.stubGlobal('removeEventListener', (...a: Parameters<typeof kaldir>) => { dinleyici--; kaldir(...a); });
  vi.stubGlobal('window', { innerWidth: GENISLIK, innerHeight: 600 });
  const belge = { pointerLockElement: null as unknown };
  vi.stubGlobal('document', belge);
  const tuval = new SahteTuval();
  const etkilesim = vi.fn();
  const duraklat = vi.fn();
  const suruklendi = vi.fn();
  const girdiler = new Girdiler(tuval as unknown as HTMLCanvasElement, { etkilesim, duraklat, suruklendi });
  girdiler.etkin = true;
  return {
    pencere, tuval, belge, girdiler, etkilesim, duraklat, suruklendi,
    basili: (code, repeat = false) => { pencere.dispatchEvent(new KlavyeOlayi('keydown', code, repeat)); },
    birakildi: (code) => { pencere.dispatchEvent(new KlavyeOlayi('keyup', code)); },
    imlec: (tur, a, hedef = pencere) => { hedef.dispatchEvent(new ImlecOlayi(tur, a)); },
    dinleyici: () => dinleyici,
  };
}

afterEach(() => { vi.unstubAllGlobals(); });

describe('the stick maths', () => {
  test('a dead zone of 12 % of the radius, then a straight line up to 1 at the radius', () => {
    expect(cubukGirdisi(0, 0)).toEqual({ ileri: 0, yan: 0 });
    expect(cubukGirdisi(4, -4)).toEqual({ ileri: 0, yan: 0 });
    const tam = cubukGirdisi(0, -56);
    expect(tam.ileri).toBeCloseTo(1, 9);
    expect(tam.yan).toBeCloseTo(0, 9);
    const sag = cubukGirdisi(200, 0);
    expect(sag.yan).toBeCloseTo(1, 9);
    expect(sag.ileri).toBeCloseTo(0, 9);
    // Pulled down, it walks backwards.
    expect(cubukGirdisi(0, 56).ileri).toBeCloseTo(-1, 9);
    // Half way between the dead zone and the radius is half speed.
    const yari = cubukGirdisi(0, -(56 * 0.12 + 56 * 0.88 / 2));
    expect(yari.ileri).toBeCloseTo(0.5, 9);
  });
});

describe('keyboard', () => {
  let s: Sayfa;
  beforeEach(() => { s = sayfaKur(); });

  test('W held walks forward; letting go of everything (focus lost) stops at once', () => {
    s.basili('KeyW');
    s.basili('KeyD');
    s.basili('ShiftLeft');
    expect(s.girdiler.durum).toEqual({ ileri: 1, yan: 1, egil: false, hizli: true });
    s.girdiler.birak();
    expect(s.girdiler.durum).toEqual({ ileri: 0, yan: 0, egil: false, hizli: false });
    s.basili('KeyW');
    s.pencere.dispatchEvent(new Event('blur'));
    expect(s.girdiler.durum.ileri).toBe(0);
  });

  test('opposite keys cancel, arrows work like letters, key up lets go', () => {
    s.basili('KeyW');
    s.basili('KeyS');
    expect(s.girdiler.durum.ileri).toBe(0);
    s.birakildi('KeyW');
    expect(s.girdiler.durum.ileri).toBe(-1);
    s.birakildi('KeyS');
    s.basili('ArrowUp');
    s.basili('ArrowLeft');
    expect(s.girdiler.durum).toMatchObject({ ileri: 1, yan: -1 });
  });

  test('C toggles the crouch, a held key repeat does not, and Ctrl is not a crouch key', () => {
    s.basili('KeyC');
    expect(s.girdiler.durum.egil).toBe(true);
    expect(s.girdiler.egikKilitli).toBe(true);
    s.basili('KeyC', true);
    expect(s.girdiler.durum.egil).toBe(true);
    s.basili('KeyC');
    expect(s.girdiler.durum.egil).toBe(false);
    s.basili('ControlLeft');
    s.basili('ControlRight');
    expect(s.girdiler.durum.egil).toBe(false);
    s.birakildi('ControlLeft');
    s.birakildi('ControlRight');
    expect(s.girdiler.durum.egil).toBe(false);
  });

  test('E acts, P pauses, neither walks; nothing counts while the input is not active', () => {
    s.basili('KeyE');
    expect(s.etkilesim).toHaveBeenCalledTimes(1);
    s.basili('KeyP');
    expect(s.duraklat).toHaveBeenCalledTimes(1);
    expect(s.girdiler.durum).toEqual({ ileri: 0, yan: 0, egil: false, hizli: false });
    s.girdiler.etkin = false;
    s.basili('KeyW');
    s.basili('KeyE');
    expect(s.girdiler.durum.ileri).toBe(0);
    expect(s.etkilesim).toHaveBeenCalledTimes(1);
  });
});

describe('mouse', () => {
  let s: Sayfa;
  beforeEach(() => { s = sayfaKur(); });

  test('the first click takes the pointer lock, a click while locked acts, other buttons do nothing', () => {
    s.imlec('mousedown', { tur: 'mouse' }, s.tuval);
    expect(s.tuval.requestPointerLock).toHaveBeenCalledTimes(1);
    expect(s.etkilesim).not.toHaveBeenCalled();
    s.belge.pointerLockElement = s.tuval;
    s.imlec('mousedown', { tur: 'mouse', dugme: 2 }, s.tuval);
    expect(s.etkilesim).not.toHaveBeenCalled();
    s.imlec('mousedown', { tur: 'mouse' }, s.tuval);
    expect(s.etkilesim).toHaveBeenCalledTimes(1);
  });

  test('mouse movement looks only under the pointer lock, scaled by the view speed', () => {
    s.imlec('mousemove', { tur: 'mouse', hareketX: 100, hareketY: -50 });
    expect(s.girdiler.bakisAl()).toEqual({ x: 0, y: 0 });
    s.belge.pointerLockElement = s.tuval;
    s.imlec('mousemove', { tur: 'mouse', hareketX: 100, hareketY: -50 });
    const b = s.girdiler.bakisAl();
    expect(b.x).toBeCloseTo(100 * 0.0022, 9);
    expect(b.y).toBeCloseTo(-50 * 0.0022, 9);
    s.girdiler.bakisHizi = 2;
    s.imlec('mousemove', { tur: 'mouse', hareketX: 100 });
    expect(s.girdiler.bakisAl().x).toBeCloseTo(100 * 0.0022 * 2, 9);
    expect(s.girdiler.bakisAl()).toEqual({ x: 0, y: 0 });
  });

  test('a mouse "pointer" event is not a touch', () => {
    s.imlec('pointerdown', { tur: 'mouse', x: 100, y: 300 }, s.tuval);
    s.imlec('pointermove', { tur: 'mouse', x: 100, y: 200 });
    expect(s.girdiler.durum.ileri).toBe(0);
  });
});

describe('touch', () => {
  let s: Sayfa;
  let gorsel: { goster: ReturnType<typeof vi.fn>; it: ReturnType<typeof vi.fn>; gizle: ReturnType<typeof vi.fn> };
  beforeEach(() => {
    s = sayfaKur();
    gorsel = { goster: vi.fn(), it: vi.fn(), gizle: vi.fn() };
    s.girdiler.cubukGorseli = gorsel;
  });

  test('a short, still tap on the right half acts and does not look', () => {
    s.imlec('pointerdown', { id: 7, x: 800, y: 300, zaman: 1000 }, s.tuval);
    s.imlec('pointermove', { id: 7, x: 803, y: 304, zaman: 1050 });
    s.imlec('pointerup', { id: 7, x: 803, y: 304, zaman: 1150 });
    expect(s.etkilesim).toHaveBeenCalledTimes(1);
    expect(s.girdiler.durum).toEqual({ ileri: 0, yan: 0, egil: false, hizli: false });
  });

  test('a touch that is held 300 ms or moves 12 px is not a tap', () => {
    s.imlec('pointerdown', { id: 1, x: 800, y: 300, zaman: 0 }, s.tuval);
    s.imlec('pointerup', { id: 1, x: 800, y: 300, zaman: 300 });
    expect(s.etkilesim).not.toHaveBeenCalled();
    s.imlec('pointerdown', { id: 2, x: 800, y: 300, zaman: 1000 }, s.tuval);
    s.imlec('pointermove', { id: 2, x: 812, y: 300, zaman: 1050 });
    s.imlec('pointerup', { id: 2, x: 812, y: 300, zaman: 1100 });
    expect(s.etkilesim).not.toHaveBeenCalled();
    s.imlec('pointerdown', { id: 3, x: 800, y: 300, zaman: 2000 }, s.tuval);
    s.imlec('pointermove', { id: 3, x: 811, y: 300, zaman: 2050 });
    s.imlec('pointerup', { id: 3, x: 811, y: 300, zaman: 2299 });
    expect(s.etkilesim).toHaveBeenCalledTimes(1);
  });

  test('a long drag on the right half looks, scaled by the view speed, and does not act', () => {
    s.imlec('pointerdown', { id: 1, x: 700, y: 300, zaman: 0 }, s.tuval);
    s.imlec('pointermove', { id: 1, x: 760, y: 280, zaman: 100 });
    s.imlec('pointermove', { id: 1, x: 820, y: 280, zaman: 200 });
    s.imlec('pointerup', { id: 1, x: 820, y: 280, zaman: 250 });
    expect(s.etkilesim).not.toHaveBeenCalled();
    const b = s.girdiler.bakisAl();
    expect(b.x).toBeCloseTo(120 * 0.0048, 9);
    expect(b.y).toBeCloseTo(-20 * 0.0048, 9);
    expect(s.girdiler.durum.ileri).toBe(0);
    s.girdiler.bakisHizi = 0.5;
    s.imlec('pointerdown', { id: 2, x: 700, y: 300, zaman: 1000 }, s.tuval);
    s.imlec('pointermove', { id: 2, x: 740, y: 300, zaman: 1100 });
    expect(s.girdiler.bakisAl().x).toBeCloseTo(40 * 0.0048 * 0.5, 9);
  });

  test('the left half is a floating stick: it walks, follows the thumb and lets go on up', () => {
    s.imlec('pointerdown', { id: 4, x: 100, y: 500, zaman: 0 }, s.tuval);
    expect(gorsel.goster).toHaveBeenCalledWith(100, 500);
    expect(s.girdiler.durum).toMatchObject({ ileri: 0, yan: 0 });
    s.imlec('pointermove', { id: 4, x: 100, y: 440, zaman: 50 });
    expect(s.girdiler.durum.ileri).toBeCloseTo(1, 9);
    expect(s.girdiler.durum.yan).toBeCloseTo(0, 9);
    s.imlec('pointermove', { id: 4, x: 128, y: 500, zaman: 100 });
    expect(s.girdiler.durum.ileri).toBeCloseTo(0, 9);
    expect(s.girdiler.durum.yan).toBeGreaterThan(0.4);
    // The visual stick is held inside the radius.
    s.imlec('pointermove', { id: 4, x: 300, y: 500, zaman: 120 });
    const [dx] = gorsel.it.mock.lastCall as [number, number];
    expect(dx).toBeCloseTo(56, 9);
    s.imlec('pointerup', { id: 4, x: 300, y: 500, zaman: 150 });
    expect(s.girdiler.durum).toMatchObject({ ileri: 0, yan: 0 });
    expect(gorsel.gizle).toHaveBeenCalledTimes(1);
    expect(s.etkilesim).not.toHaveBeenCalled();
  });

  test('a cancelled touch ends the stick, and a cancelled look touch is never a tap', () => {
    s.imlec('pointerdown', { id: 4, x: 100, y: 500 }, s.tuval);
    s.imlec('pointermove', { id: 4, x: 100, y: 440 });
    expect(s.girdiler.durum.ileri).toBeGreaterThan(0.9);
    s.imlec('pointercancel', { id: 4 });
    expect(s.girdiler.durum).toEqual({ ileri: 0, yan: 0, egil: false, hizli: false });
    expect(gorsel.gizle).toHaveBeenCalledTimes(1);
    s.imlec('pointermove', { id: 4, x: 100, y: 400 });
    expect(s.girdiler.durum.ileri).toBe(0);
    s.imlec('pointerdown', { id: 5, x: 800, y: 300, zaman: 0 }, s.tuval);
    s.imlec('pointercancel', { id: 5, x: 800, y: 300, zaman: 50 });
    expect(s.etkilesim).not.toHaveBeenCalled();
  });

  test('both thumbs at once: one stick, one look, each by its own pointer id', () => {
    s.imlec('pointerdown', { id: 1, x: 100, y: 500 }, s.tuval);
    s.imlec('pointerdown', { id: 2, x: 800, y: 300 }, s.tuval);
    s.imlec('pointerdown', { id: 3, x: 150, y: 500 }, s.tuval);
    s.imlec('pointermove', { id: 3, x: 150, y: 400 });
    expect(s.girdiler.durum.ileri).toBe(0);
    s.imlec('pointermove', { id: 1, x: 100, y: 440 });
    s.imlec('pointermove', { id: 2, x: 850, y: 300 });
    expect(s.girdiler.durum.ileri).toBeCloseTo(1, 9);
    expect(s.girdiler.bakisAl().x).toBeCloseTo(50 * 0.0048, 9);
    // Losing focus lets both go.
    s.girdiler.birak();
    expect(s.girdiler.durum.ileri).toBe(0);
    s.imlec('pointermove', { id: 2, x: 900, y: 300 });
    expect(s.girdiler.bakisAl()).toEqual({ x: 0, y: 0 });
    expect(gorsel.gizle).toHaveBeenCalled();
  });

  test('the split is at 45 % of the window width', () => {
    s.imlec('pointerdown', { id: 1, x: GENISLIK * 0.45 - 1, y: 500 }, s.tuval);
    s.imlec('pointermove', { id: 1, x: GENISLIK * 0.45 - 1, y: 440 });
    expect(s.girdiler.durum.ileri).toBeGreaterThan(0.9);
    s.imlec('pointerup', { id: 1 });
    s.imlec('pointerdown', { id: 2, x: GENISLIK * 0.45, y: 500, zaman: 0 }, s.tuval);
    s.imlec('pointerup', { id: 2, x: GENISLIK * 0.45, y: 500, zaman: 100 });
    expect(s.etkilesim).toHaveBeenCalledTimes(1);
  });
});

describe('closing', () => {
  test('kapat removes every listener, and nothing is heard after', () => {
    const s = sayfaKur();
    expect(s.dinleyici()).toBeGreaterThan(5);
    s.girdiler.kapat();
    expect(s.dinleyici()).toBe(0);
    s.basili('KeyW');
    s.basili('KeyE');
    s.imlec('pointerdown', { id: 1, x: 100, y: 500 }, s.tuval);
    s.imlec('pointermove', { id: 1, x: 100, y: 440 });
    s.imlec('pointerdown', { id: 2, x: 800, y: 300, zaman: 0 }, s.tuval);
    s.imlec('pointerup', { id: 2, x: 800, y: 300, zaman: 50 });
    expect(s.girdiler.durum).toEqual({ ileri: 0, yan: 0, egil: false, hizli: false });
    expect(s.etkilesim).not.toHaveBeenCalled();
  });
});

describe('a browser that keeps the mouse to itself', () => {
  const reddeden = async (): Promise<Sayfa> => {
    const s = sayfaKur(); s.tuval.requestPointerLock.mockImplementation(() => Promise.reject(new Error('refused')));
    s.imlec('mousedown', { tur: 'mouse', zaman: 100 }, s.tuval); await vi.waitFor(() => { expect(s.tuval.requestPointerLock).toHaveBeenCalledTimes(2); }); await Promise.resolve(); await Promise.resolve();
    return s;
  };

  test('dragging with the button held turns the view, moving without it does not', async () => {
    const s = await reddeden();
    s.imlec('mousemove', { tur: 'mouse', hareketX: 50, hareketY: -10, basili: 1 }, s.pencere);
    const b = s.girdiler.bakisAl(); expect(b.x).toBeCloseTo(50 * 0.0048); expect(b.y).toBeCloseTo(-10 * 0.0048);
    s.imlec('mousemove', { tur: 'mouse', hareketX: 50, basili: 0 }, s.pencere); expect(s.girdiler.bakisAl().x).toBe(0);
    s.imlec('mouseup', { tur: 'mouse', zaman: 200 }, s.pencere); expect(s.etkilesim).not.toHaveBeenCalled();
    s.imlec('mousemove', { tur: 'mouse', hareketX: 50, basili: 1 }, s.pencere); expect(s.girdiler.bakisAl().x).toBe(0);
    s.girdiler.kapat();
  });

  test('a short press that turned nothing acts, and only where the lock was refused', async () => {
    const s = await reddeden();
    s.imlec('mouseup', { tur: 'mouse', zaman: 220 }, s.pencere); expect(s.etkilesim).toHaveBeenCalledTimes(1); s.girdiler.kapat();
    const k = sayfaKur(); k.imlec('mousedown', { tur: 'mouse', zaman: 100 }, k.tuval); k.belge.pointerLockElement = k.tuval; await Promise.resolve(); await Promise.resolve();
    k.imlec('mouseup', { tur: 'mouse', zaman: 220 }, k.pencere); expect(k.etkilesim).not.toHaveBeenCalled(); k.girdiler.kapat();
  });

  test('it tells once a drag is under way, so that the hint can go', async () => {
    const s = await reddeden();
    for (let i = 0; i < 5; i++) s.imlec('mousemove', { tur: 'mouse', hareketX: 20, basili: 1 }, s.pencere);
    expect(s.suruklendi).toHaveBeenCalledTimes(1); s.girdiler.kapat();
  });
});
