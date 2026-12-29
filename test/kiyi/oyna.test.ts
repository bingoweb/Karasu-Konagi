// What answers him on the shore comes once, in its order, and never while he looks at it (docs/ODALAR.md, D1).
import { Matrix4 } from 'three/webgpu';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { yanis } from '../../src/kiyi/far.ts';
import type { Durum } from '../../src/kiyi/gezi.ts';
import { engelOku, oynaKur } from '../../src/kiyi/oyna.ts';

const DAL = new Matrix4().makeTranslation(2.269, -10.159, 0.201), ADIM = 1 / 60;
const zemin = (_x: number, y: number): number => Math.max(-0.6, 0.052 * y);

async function yuruyen(sakin = false) {
  const bakis = { x: 0, y: 0 }, durum = { ileri: 0, yan: 0, egil: false, hizli: false }, sozler: string[] = [];
  const o = oynaKur(zemin, DAL, await engelOku(), (y) => { sozler.push(y); }, { durum, bakisAl: () => { const b = { ...bakis }; bakis.x = bakis.y = 0; return b; } }, () => sakin);
  let t = 0, son: Durum = o.simdi(0);
  const gec = (sn: number, her?: (d: Durum, t: number) => void): Durum => { for (let i = 0; i < Math.round(sn / ADIM); i++) { t += ADIM; son = o.simdi(t); her?.(son, t); } return son; };
  /** Stands him somewhere and turns his head to a place. */
  const dur = (x: number, y: number, hx: number, hy: number, hz: number): void => {
    o.govde.konum.x = x; o.govde.konum.y = y; o.govde.konum.z = zemin(x, y);
    const goz = o.govde.konum.z + (durum.egil ? 0.53 : 1.62), d = Math.hypot(hx - x, hy - y);
    o.govde.yaw = Math.atan2(hx - x, hy - y); o.govde.pitch = Math.atan2(hz - goz, d);
  };
  return { o, durum, gec, dur, sozler, simdi: () => t, son: () => son };
}

beforeEach(() => {
  // a shore with nothing on it to walk against
  vi.stubGlobal('fetch', async (ad: string) => ad.endsWith('dizin.json') ? new Response(null, { status: 404 }) : new Response(ad.endsWith('.json') ? JSON.stringify({ x0: -21, y0: -14, her: 1, en: 43, boy: 40, olcek: 100 }) : new Int16Array(43 * 40).fill(900).buffer));
});
afterEach(() => { vi.unstubAllGlobals(); });

describe('the lantern', () => {
  test('is taken only from near and by a look at it', async () => {
    const y = await yuruyen();
    y.gec(0.2); y.o.yap(); expect(y.o.elinde(y.simdi() + 2)).toBe(false);  // three metres off
    y.dur(2.9, -9.1, 6, -5, 1); y.gec(0.2); y.o.yap(); expect(y.o.elinde(y.simdi() + 2)).toBe(false);  // near, but he looks away
    y.dur(2.9, -9.1, 2.27, -10.16, 0.32); y.gec(0.2); expect(y.sozler.at(-1)).toBe('Feneri al');
    y.o.yap(); y.gec(1.2); expect(y.o.elinde(y.simdi())).toBe(true); expect(y.sozler.at(-1)).toBe('');
  });
  test('stands between his own prints and her shoe when he sets it down at the empty place', async () => {
    const y = await yuruyen();
    y.dur(2.9, -9.1, 2.27, -10.16, 0.32); y.gec(0.2); y.o.yap(); y.gec(1.2);
    y.dur(-0.1, -0.2, 0.03, 1.0, 0.05); y.gec(0.3); expect(y.sozler.at(-1)).toBe('Feneri bırak');
    y.o.yap(); y.gec(1.2); expect(y.o.elinde(y.simdi())).toBe(false);
    expect(y.o.G.fener.at(-1)!.nerede).toEqual([0.50, 0.95, 140]);
  });
  test('never touches the ground from his hand', async () => {
    const y = await yuruyen();
    y.dur(2.9, -9.1, 2.27, -10.16, 0.32); y.gec(0.2); y.o.yap(); y.gec(1.2);
    y.durum.egil = true; y.dur(0.2, -0.5, 0.3, 1.2, 0);
    y.gec(2, (d) => { expect(d.goz.z - y.o.tutus()[2] - 0.29).toBeGreaterThan(zemin(d.goz.x, d.goz.y)); });  // the lantern hangs 29 cm from his fist
  });
});

describe('his eyes', () => {
  /** How far his eyes leave the even way while he walks two seconds inland, metres. */
  const oynar = async (sakin: boolean): Promise<number> => {
    const y = await yuruyen(sakin), X: number[] = [], Z: number[] = [];
    y.dur(0, 5, 0, 9, 1.6 + zemin(0, 5)); y.gec(0.5); y.durum.ileri = 1;
    y.gec(1); y.gec(2, (d) => { X.push(d.goz.x - y.o.govde.konum.x); Z.push(d.boy); });
    return Math.max(Math.max(...X) - Math.min(...X), Math.max(...Z) - Math.min(...Z));
  };
  test('go up and down with his steps, and not at all when he wishes less motion', async () => {
    expect(await oynar(false)).toBeGreaterThan(0.01);
    expect(await oynar(true)).toBeLessThan(1e-9);
  });
});

describe('what answers him', () => {
  test('they raise their heads while the headlight is out', async () => {
    const y = await yuruyen();
    y.dur(0, -3, 0, 1, 1); y.gec(2); expect(y.o.G.sonuk).toHaveLength(0); expect(y.son().kalkik).toBe(false);
    y.dur(0, 0.6, 0, 4, 1.2); y.gec(0.05);
    const [a, b] = y.o.G.sonuk[0]!;
    expect(y.o.G.kalkik).toBeGreaterThan(a); expect(y.o.G.kalkik).toBeLessThan(b);
    y.gec(3); expect(y.son().kalkik).toBe(true); expect(y.o.G.sonuk).toHaveLength(1);
  });
  test('the shoes turn behind his back only, then the fog sinks, and when he has seen it the headlight dies', async () => {
    const y = await yuruyen();
    y.dur(0, 0.6, 0, 4, 1.2); y.gec(4);
    y.dur(0.2, 3.1, 0, 0.4, 0.2); y.gec(2); expect(y.son().sonra).toBe(false);  // he looks at them: nothing moves
    y.dur(0.2, 3.1, 0.3, 8, 1.6); y.gec(0.1); expect(y.son().sonra).toBe(true); expect(y.son().duvar).toBe(1);
    y.dur(0.2, 4.0, 0.3, 8, 1.6); y.gec(6); expect(y.son().duvar).toBe(0);
    const once = y.o.G.sonuk.length;
    y.dur(0.2, 4.6, 0.05, 0.4, 0.6); y.gec(7);
    expect(y.o.G.sonuk).toHaveLength(once + 1); expect(y.o.G.sonuk.at(-1)![1]).toBe(Infinity);
  });
  test('the arm lets go of the stone when he looks away, not before', async () => {
    const y = await yuruyen();
    y.dur(7.2, -1.3, 9.36, -1.13, 0.3); y.gec(3); expect(y.son().kol).toBe(true);
    y.dur(7.2, -1.3, 2, -4, 1); y.gec(0.1); expect(y.son().kol).toBe(false);
    expect(Number.isNaN(y.son().iceri)).toBe(true);
    y.dur(7.2, -1.3, 9.36, -1.13, 0.3); y.gec(1); expect(y.son().iceri).toBeGreaterThan(0.9);
  });
  test('the headlight never flashes more than three times in a second', async () => {
    const y = await yuruyen(), L: number[] = [];
    const olc = (d: Durum, t: number): void => { const [r, g, b] = yanis(t, [0.955, 0.825, 0.6], d.volt, y.o.G.sonuk); L.push(0.2126 * r + 0.7152 * g + 0.0722 * b); };
    y.dur(0, 0.6, 0, 4, 1.2); y.gec(5, olc); y.dur(0.2, 3.1, 0.3, 8, 1.6); y.gec(2, olc); y.dur(0.2, 4, 0.3, 8, 1.6); y.gec(6, olc); y.dur(0.2, 4.6, 0.05, 0.4, 0.6); y.gec(8, olc);
    // a flash: the light falls by a tenth of its full strength and comes back by as much (WCAG 2.3.1)
    const donus: number[] = []; let uc = L[0]!, asagi = true;
    for (const [i, v] of L.entries()) { if (asagi ? v < uc : v > uc) uc = v; else if (Math.abs(v - uc) > 0.1 * L[0]!) { donus.push(i * ADIM); asagi = !asagi; uc = v; } }
    for (const a of donus) expect(donus.filter((b) => b >= a && b < a + 1).length / 2).toBeLessThanOrEqual(3);
    expect(donus.length).toBeGreaterThan(1);
  });
});
