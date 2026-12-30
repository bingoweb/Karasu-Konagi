// The way past the forty graves: he never falls into one, always gets to the last, and what closes or is gone does so only while he does not see it (docs/ODALAR.md, D6).
import { describe, expect, it } from 'vitest';
import { uzakliktanDunya } from '../../src/kiyi/duvar.ts';
import { bedenKur } from '../../src/kiyi/beden.ts';
import { anlatKur } from '../../src/mezar/anlat.ts';
import { BASTA, BASTA_EGIM, BASTA_YON, gorunur, mezarlikKur, type Goz, type Mezar } from '../../src/mezar/gezi.ts';

// where they lie (varlik/mezar/mezar.json): x, y, the way of the feet, length, width
const YERLER = `-20.94,138,.1,.89,.42 -20.09,139.45,.01,1.01,.46 -19.12,141.07,.01,1.1,.48 -18.1,142.67,.07,1.17,.51 -17.1,144.12,.02,1.24,.53 -16.05,145.52,.04,1.3,.54 -15,146.86,.01,1.36,.56 -13.89,148.2,-.01,1.42,.58 -12.72,149.56,.01,1.47,.59 -11.56,150.85,.01,1.52,.61
-10.4,152.07,-.07,1.57,.62 -9.09,153.44,-.05,1.63,.64 -7.78,154.76,0,1.7,.66 -6.54,155.97,-.03,1.77,.68 -5.19,157.26,-.13,1.83,.7 -3.72,158.63,-.04,1.87,.71 -2.37,159.86,-.06,1.89,.72 -.98,161.06,.02,1.9,.72 .29,162.11,.02,1.9,.72 1.6,163.11,-.04,1.9,.72
2.96,164.05,-.01,1.9,.72 4.27,164.76,-.07,1.9,.72 5.63,165.25,-.13,1.9,.72 6.98,165.5,-.15,1.9,.72 8.33,165.49,-.09,1.9,.72 9.65,165.21,-.09,1.9,.72 10.93,164.65,-.08,1.9,.72 12.19,163.84,-.08,1.9,.72 13.44,162.81,-.13,1.9,.72 14.61,161.69,-.14,1.9,.72
15.77,160.56,-.13,1.9,.72 16.95,159.36,-.17,1.9,.72 18.07,158.19,-.08,1.9,.72 19.29,156.87,-.22,1.9,.72 20.35,155.61,-.09,1.9,.72 21.52,153.94,-.15,1.9,.72 22.55,151.88,-.1,1.9,.72 23.09,149.31,-.18,1.9,.72 22.68,146.83,-.19,1.9,.72 21.2,143.65,-.15,1.9,.72`;
const MEZARLAR: Mezar[] = YERLER.split(/\s+/).map((q, i) => { const [x, y, u, boy, en] = q.split(',').map(Number) as [number, number, number, number, number]; return { n: i + 1, yer: [x, y, 6.62], u: [u, -Math.sqrt(1 - u * u)], boy, en, derin: 1 }; });
const MUM = [6.6, 145, 8.6] as const, ADIM = 1 / 30, AX = 0.98, AY = 0.55;
const icinde = (m: Mezar, x: number, y: number): boolean => { const dx = x - m.yer[0], dy = y - m.yer[1]; return Math.abs(dx * m.u[0] + dy * m.u[1]) < m.boy / 2 && Math.abs(dy * m.u[0] - dx * m.u[1]) < m.en / 2; };

function yuru() {
  const olaylar: { ne: string; t: number; g: Goz; s: number }[] = [], halkalar: [number, number][] = []; let t = 0, g!: Goz, s = 0;
  const yaz = (ne: string) => (): void => { olaylar.push({ ne, t, g, s }); };
  const yol = mezarlikKur(MEZARLAR, MUM, { kapat: yaz('kapat'), gitsin: yaz('gitsin'), mum: yaz('mum'), halka: (x, y) => { halkalar.push([x, y]); } }), anlat = anlatKur(yol, () => 6.57);
  const beden = bedenKur(uzakliktanDunya(() => 6.57, yol.uzak), { x: BASTA[0], y: BASTA[1], z: 6.57 }, BASTA_YON, BASTA_EGIM, anlat.girdiler, () => true);
  let enAz = Infinity, dustu = false, bitti = false, sicrar = 0;
  while (t < 200 && !bitti) {
    t += ADIM; anlat.simdi(t, beden.govde); beden.simdi(t); const { goz: q, bakis: b } = beden; g = { x: q.x, y: q.y, z: q.z, arka: [-b.x, -b.y, -b.z], ax: AX, ay: AY };
    const gece = yol.isik.gece, { x, y } = beden.govde.konum; ({ s, bitti } = yol.simdi(t, g, beden.el.adim)); sicrar = Math.max(sicrar, Math.abs(yol.isik.gece - gece));
    enAz = Math.min(enAz, yol.uzak(x, y)); dustu ||= MEZARLAR.some((m) => icinde(m, x, y));
  }
  return { yol, olaylar, halkalar, enAz, dustu, bitti, sicrar, t };
}
const Y = yuru();

describe('the way past the graves', () => {
  it('leads from the bridge to the last of them and out again, into none of them', () => { expect(Y.bitti).toBe(true); expect(Y.dustu).toBe(false); expect(Y.enAz).toBeGreaterThan(0.2); });
  it('leaves room beside every one of them', () => { const { yol } = mezarlikKur(MEZARLAR, MUM, { kapat() {}, gitsin() {}, mum() {}, halka() {} }), u = Y.yol.uzak; for (const [x, y] of yol.slice(1, -1)) expect(u(x, y)).toBeGreaterThan(0.3); });
  it('closes the thirty-nine, then empties the last, then puts the candle out', () => { expect(Y.olaylar.map((o) => o.ne)).toEqual(['kapat', 'gitsin', 'mum']); });
  it('does so only while nothing of it is seen', () => {
    const [k, g, m] = Y.olaylar as [typeof Y.olaylar[number], typeof Y.olaylar[number], typeof Y.olaylar[number]];
    for (const q of MEZARLAR.slice(0, 39)) for (const z of [6.62, 7.7]) expect(gorunur(k.g, q.yer[0], q.yer[1], z)).toBe(false);
    for (const z of [5.2, 6.62, 7.4]) expect(gorunur(g.g, 21.2, 143.65, z)).toBe(false);
    expect(gorunur(m.g, ...MUM)).toBe(false);
  });
  it('lets the water tremble in the grave beside him only', () => { expect(Y.halkalar.length).toBeGreaterThan(40); for (const [x, y] of Y.halkalar) expect(MEZARLAR.some((m) => icinde(m, x, y))).toBe(true); });
  it('passes gently from one light into the next', () => { expect(Y.sicrar).toBeLessThan(0.08); });
});
