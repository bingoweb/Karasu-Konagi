// The forty graves as a way to be walked: beside the row and never into it, what light and fog each stretch of it has, and what comes to pass behind his back (docs/ODALAR.md, D6). Pure reckoning: nothing here draws.

export interface Mezar { n: number; yer: readonly [number, number, number]; u: readonly [number, number]; boy: number; en: number; derin: number }
/** The light of a stretch (An in kur.ts); banka, gezer: how much of the fog's banks and of the light that wanders in it; bankasi: by which grave the second bank stands, and how strongly. */
export interface Isik { watt: number; gece: number; uzakta: number; kuyuda: number; cukurda: number; alisir: number; bankada: number; gezerde: number; siradan: number; yigini: number }
type Nokta = readonly [number, number];

// each is the light of a saved view (kanit/MEZAR/ozet.md)
const ILK: Isik = { watt: 1100, gece: 3.5, uzakta: 85, kuyuda: 2, cukurda: 2, alisir: 1.2, bankada: 1, gezerde: 1, siradan: 7, yigini: 8 };
const KOSE: Isik = { watt: 800, gece: 3, uzakta: 85, kuyuda: 3, cukurda: 2, alisir: 1.2, bankada: 0.35, gezerde: 0.5, siradan: 31, yigini: 2.8 };
const SIRA: Isik = { watt: 800, gece: 2.9, uzakta: 190, kuyuda: 1, cukurda: 2, alisir: 1.2, bankada: 0.222, gezerde: 0.5, siradan: 31, yigini: 10 };
const DIP: Isik = { watt: 120, gece: 3.2, uzakta: 90, kuyuda: 0.5, cukurda: 1, alisir: 0, bankada: 0.6, gezerde: 0.7, siradan: 37, yigini: 6 };
const GERI: Isik = { watt: 1700, gece: 5.4, uzakta: 190, kuyuda: 1, cukurda: 2, alisir: 1.2, bankada: 0.139, gezerde: 0.25, siradan: 26, yigini: 8 };
export const ISIKLAR = { ILK, KOSE, SIRA, DIP, GERI } as const;

export const BASTA: Nokta = [-21.30, 136.21], BASTA_YON = 0.1885, BASTA_EGIM = -0.45;  // under the bridge, the smallest of them open before his feet
const EVLER = [[-10, 12, -2, 12], [12, 32, 0, 8], [-18, -7, -13, -2], [-14, -8, 15, 21]] as const, EV_YERI = [-87.3, -100] as const, EV_ACISI = -43.8 * Math.PI / 180;  // the house's walls in its own frame (araclar/mezar/duvar.py)
const YANI = 2.6, SONDA = 5.2, YAPI = 26.2;  // metres: so far from the way beside the row he may stray, so far round the last of them; how far east the yard goes there

const kis = (v: number): number => Math.min(Math.max(v, 0), 1);
const parcaya = (x: number, y: number, a: Nokta, b: Nokta): [number, number] => { const dx = b[0] - a[0], dy = b[1] - a[1], t = kis(((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy || 1)); return [Math.hypot(x - a[0] - dx * t, y - a[1] - dy * t), t]; };
const kutuya = (dx: number, dy: number): number => Math.hypot(Math.max(dx, 0), Math.max(dy, 0)) + Math.min(Math.max(dx, dy), 0);

/** What he sees: a pyramid from his eyes; ax, ay as in An. */
export interface Goz { x: number; y: number; z: number; arka: readonly [number, number, number]; ax: number; ay: number }
/** Whether a place may show in the picture, with a tenth of it to spare on every side. */
export function gorunur({ x, y, z, arka: [bx, by, bz], ax, ay }: Goz, px: number, py: number, pz: number): boolean {
  const w = Math.hypot(bx, by) || 1e-6, sx = -by / w, sy = bx / w, ux = -bz * sy, uy = bz * sx, uz = bx * sy - by * sx;  // to the right; up
  const dx = px - x, dy = py - y, dz = pz - z, d = -(dx * bx + dy * by + dz * bz);
  return d > 0.05 && Math.abs(dx * sx + dy * sy) < d * ax * 1.12 + 0.1 && Math.abs(dx * ux + dy * uy + dz * uz) < d * ay * 1.12 + 0.1;
}

export interface Kurulan { kapat: () => void; gitsin: () => void; mum: () => void; halka: (x: number, y: number) => void }

export function mezarlikKur(mezarlar: readonly Mezar[], mumYeri: readonly [number, number, number], kur: Kurulan) {
  const son = mezarlar.at(-1)!, otekiler = mezarlar.slice(0, -1), yer = ({ yer: [x, y], u: [a, b] }: Mezar, s: number, sol = 0): Nokta => [x + a * s - b * sol, y + b * s + a * sol];
  const baslar = mezarlar.map((m) => yer(m, -m.boy / 2 - 0.22));  // where the boards stand; from one to the next runs the cord
  const yol: Nokta[] = [BASTA, ...otekiler.map((m, i): Nokta => {
    const a = mezarlar[Math.max(i - 1, 0)]!.yer, b = mezarlar[i + 1]!.yer, w = Math.hypot(b[0] - a[0], b[1] - a[1]), sx = (b[1] - a[1]) / w, sy = -(b[0] - a[0]) / w, pay = Math.abs(sx * m.u[0] + sy * m.u[1]) * m.boy / 2 + Math.abs(sy * m.u[0] - sx * m.u[1]) * m.en / 2 + 0.85;
    return [m.yer[0] + sx * pay, m.yer[1] + sy * pay];
  }), yer(son, -0.9, -2.0), yer(son, 0.9, -2.1), yer(son, 1.95, -1.1), yer(son, 1.95, 0)];
  const uzun = [0]; for (let i = 1; i < yol.length; i++) uzun.push(uzun[i - 1]! + Math.hypot(yol[i]![0] - yol[i - 1]![0], yol[i]![1] - yol[i - 1]![1]));
  /** How far from the way, and how far along it. */
  const nerede = (x: number, y: number): [number, number] => { let en = Infinity, s = 0; for (let i = 1; i < yol.length; i++) { const [d, t] = parcaya(x, y, yol[i - 1]!, yol[i]!); if (d < en) { en = d; s = uzun[i - 1]! + t * (uzun[i]! - uzun[i - 1]!); } } return [en, s]; };
  const mezara = (m: Mezar, x: number, y: number): number => { const dx = x - m.yer[0], dy = y - m.yer[1]; return kutuya(Math.abs(dx * m.u[0] + dy * m.u[1]) - m.boy / 2, Math.abs(dy * m.u[0] - dx * m.u[1]) - m.en / 2); };
  const c = Math.cos(EV_ACISI), s_ = Math.sin(EV_ACISI), eve = (x: number, y: number): number => { const X = x * c - y * s_ + EV_YERI[0], Y = x * s_ + y * c + EV_YERI[1]; return Math.min(...EVLER.map(([a, b, p, q]) => kutuya(Math.abs(X - (a + b) / 2) - (b - a) / 2, Math.abs(Y - (p + q) / 2) - (q - p) / 2))); };

  const isik: Isik = { ...ILK }, obur = { x: 0, y: 0, yigin: 0 }, KOSEDE = uzun[36]!, SONA = uzun[39]!;
  let once = NaN, baktiSona = 0, baktiGeri = 0, hal: 'acik' | 'kapali' | 'gitti' = 'acik', mumYanar = true, adim = NaN, asagi = 0;
  const oburu = (): void => { const i = Math.min(Math.max(isik.siradan, 1), 39.999) - 1, k = Math.floor(i), a = mezarlar[k]!.yer, b = mezarlar[k + 1]!.yer; obur.x = a[0] + (b[0] - a[0]) * (i - k); obur.y = a[1] + (b[1] - a[1]) * (i - k); obur.yigin = isik.yigini; };
  oburu();
  /** Whether anything of a grave, its mound or its board may be seen. */
  const mezariGorur = (g: Goz, m: Mezar): boolean => { for (const s of [-m.boy / 2 - 0.4, 0, m.boy / 2 + 0.3]) for (const l of [-m.en / 2 - 0.35, m.en / 2 + 0.35]) { const [x, y] = yer(m, s, l); if (gorunur(g, x, y, m.yer[2]) || gorunur(g, x, y, m.yer[2] + 1.15)) return true; } return false; };
  return {
    isik, obur, yol, uzunluk: uzun.at(-1)!, nerede,
    get hal(): typeof hal { return hal; },
    /** Metres to the nearest thing he cannot walk through or must not fall into. */
    uzak(x: number, y: number): number {
      const [d] = nerede(x, y); let en = Math.min(Math.max(YANI - d, SONDA - Math.hypot(x - son.yer[0], y - son.yer[1])), YAPI - x, eve(x, y));
      for (const m of mezarlar) if (Math.abs(m.yer[0] - x) + Math.abs(m.yer[1] - y) < 9) en = Math.min(en, mezara(m, x, y));
      for (let i = 0; i < baslar.length; i++) { const b = baslar[i]!; if (Math.abs(b[0] - x) + Math.abs(b[1] - y) > 9) continue; en = Math.min(en, Math.hypot(b[0] - x, b[1] - y) - 0.14, hal === 'acik' && i > 0 ? parcaya(x, y, baslar[i - 1]!, b)[0] - 0.03 : Infinity); }
      return en;
    },
    /** One moment: what he sees, and how far his steps have come (times pi). */
    simdi(t: number, g: Goz, adimi: number): { s: number; bitti: boolean } {
      const dt = Number.isNaN(once) ? 0 : Math.min(Math.max(t - once, 0), 0.25); once = t;
      const [, s] = nerede(g.x, g.y), sona = Math.hypot(g.x - son.yer[0], g.y - son.yer[1]), sonuGorur = mezariGorur(g, son), geride = otekiler.some((m) => mezariGorur(g, m));
      // the rings in the black water begin half a step before his foot comes down
      const no = Math.floor(adimi / Math.PI + 0.5);
      if (no !== adim && !Number.isNaN(adim) && hal === 'acik') { let en: Mezar | null = null, d = 2.4; for (const m of otekiler) { const q = mezara(m, g.x, g.y); if (q < d) { d = q; en = m; } } if (en) { const [x, y] = yer(en, (no % 2 ? 0.18 : -0.12) * en.boy, 0.06 * en.en); kur.halka(x, y); } }
      adim = no;
      if (hal === 'acik') { if (sona < 3.2 && sonuGorur) baktiSona += dt; if (baktiSona > 1.2 && sona < 3.6 && !geride) { hal = 'kapali'; kur.kapat(); } }
      else if (hal === 'kapali') { if (geride) baktiGeri += dt; if (baktiGeri > 1 && !sonuGorur) { hal = 'gitti'; kur.gitsin(); } }
      if (hal === 'gitti' && mumYanar && !gorunur(g, ...mumYeri)) { mumYanar = false; kur.mum(); }
      // the light passes from one stretch into the next
      const u = kis((s - 4) / (KOSEDE - 4)), yolda: Isik = { ...ILK }; for (const a of Object.keys(yolda) as (keyof Isik)[]) yolda[a] = ILK[a] + (KOSE[a] - ILK[a]) * u;
      yolda.siradan = Math.min(7 + 37 * kis(s / SONA), 37); yolda.yigini = 8 - 3 * u;
      const egim = Math.asin(Math.min(Math.max(-g.arka[2], -1), 1)); asagi += ((sona < 2.6 && egim < -0.62 && hal !== 'gitti' ? 1 : 0) - asagi) * (1 - Math.exp(-dt / 0.6));
      const hedef = hal !== 'acik' && geride ? GERI : s > SONA - 1 ? SIRA : yolda, k = 1 - Math.exp(-dt / 1.6);
      for (const a of Object.keys(isik) as (keyof Isik)[]) { const v = hedef[a] + (DIP[a] - hedef[a]) * (a === 'siradan' || a === 'yigini' ? 0 : asagi); isik[a] += (v - isik[a]) * k; }
      oburu();
      return { s, bitti: hal === 'gitti' && sona > 3.4 && g.y < son.yer[1] - 1.5 };
    },
  };
}
