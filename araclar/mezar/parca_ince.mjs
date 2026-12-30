// node parca_ince.mjs <folder with parca.json, <name>_p.ham …> <out> : every piece of ground in five finenesses with its rim turned down, a second time as what the lamps see (drawn back under its own skin).
// A point: 3 uint16 where (between kose and kose + boy), 1 uint16 spare, 2 uint16 uv, 4 uint8 what the maker says of it, 4 uint8 its normal: 20 bytes.
import { readFileSync, writeFileSync } from 'node:fs';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
await Promise.all([MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const [kok, cikti] = process.argv.slice(2), oku = (ad, tur) => { const b = readFileSync(`${kok}/${ad}`); return new tur(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)); };
const HATA = [0.0025, 0.008, 0.024, 0.07, 0.2], ETEK = [0.02, 0.03, 0.05, 0.12, 0.3], liste = JSON.parse(readFileSync(`${kok}/parca.json`, 'utf8'));
for (const [aile, adlar] of Object.entries(liste)) {
  const tahta = aile === 'tahta', ince = tahta ? 0.16 : 1;  // a board is thin and seen from a hand's breadth
  const parca = [], dizin = []; let yer = 0; const top = [0, 0, 0, 0, 0, 0];
  for (const ad of adlar) {
    const p = oku(`${ad}_p.ham`, Float32Array), n = oku(`${ad}_n.ham`, Float32Array), uv = oku(`${ad}_uv.ham`, Float32Array), ek = oku(`${ad}_e.ham`, Uint8Array), ilk = oku(`${ad}_t.ham`, Uint32Array), N = p.length / 3;
    const uc = (f, b) => [0, 1, 2].map((k) => { let m = b; for (let i = k; i < p.length; i += 3) m = f(m, p[i]); return m; }), lo = uc(Math.min, Infinity).map((x) => x - 0.05), hi = uc(Math.max, -Infinity).map((x) => x + 0.05); lo[2] -= 0.35;
    const boy = hi.map((h, k) => h - lo[k]), duzeyler = []; let once = ilk;
    const yaz = (P, Q, U, E, T, hata, k) => {
      const son = new Uint32Array(T), [yeni, kac] = MeshoptEncoder.reorderMesh(son, true, true), b = Buffer.alloc(kac * 20), a16 = new Uint16Array(b.buffer, b.byteOffset, kac * 10), a8 = new Uint8Array(b.buffer, b.byteOffset, kac * 20);
      for (let i = 0; i < P.length / 3; i++) { const j = yeni[i]; if (j === undefined || j === 0xffffffff) continue;
        for (let c = 0; c < 3; c++) { a16[10 * j + c] = Math.round((P[3 * i + c] - lo[c]) / boy[c] * 65535); a8[20 * j + 16 + c] = Math.round((Q[3 * i + c] * 0.5 + 0.5) * 255); }
        a16[10 * j + 4] = Math.round(U[2 * i] * 65535); a16[10 * j + 5] = Math.round(U[2 * i + 1] * 65535); for (let c = 0; c < 4; c++) a8[20 * j + 12 + c] = E[4 * i + c]; }
      const kisa = kac < 65536, ucgen = kisa ? new Uint16Array(son) : son, dolgu = (4 - (ucgen.byteLength % 4)) % 4; parca.push(b, Buffer.from(ucgen.buffer), Buffer.alloc(dolgu));
      duzeyler.push({ nokta: kac, ucgen: son.length / 3, yer, kisa, hata: +hata.toFixed(5) }); top[k] += son.length / 3; yer += b.byteLength + ucgen.byteLength + dolgu;
    };
    for (const [k, e] of HATA.entries()) {
      const [idx, hata] = tahta ? MeshoptSimplifier.simplifyWithAttributes(once, p, 3, n, 3, [0.004, 0.004, 0.004], null, 0, [0.0011, 0.0022, 0.004, 0.007, 0.012][k], ['ErrorAbsolute']) : MeshoptSimplifier.simplify(once, p, 3, 0, aile === 'kil' && !k ? 0.0005 : e, ['ErrorAbsolute']); /* a board's worn arris keeps its shading */ once = new Uint32Array(idx); const kenar = new Map();
      for (let i = 0; i < idx.length; i += 3) for (let j = 0; j < 3; j++) { const a = idx[i + j], b = idx[i + (j + 1) % 3], ad_ = a < b ? a * N + b : b * N + a; if (kenar.has(ad_)) kenar.delete(ad_); else kenar.set(ad_, [a, b]); }
      if (k === 2) { const G = Float32Array.from(p, (x, i) => x - n[i] * 0.02 * ince); yaz(G, n, uv, ek, Array.from(idx), hata, 5); duzeyler.golge = duzeyler.pop(); }
      const P = Array.from(p), Q = Array.from(n), U = Array.from(uv), E = Array.from(ek), T = Array.from(idx), alt = new Map();
      const asagi = (a) => { let j = alt.get(a); if (j === undefined) { j = P.length / 3; alt.set(a, j); P.push(p[3 * a] - n[3 * a] * ETEK[k], p[3 * a + 1] - n[3 * a + 1] * ETEK[k], p[3 * a + 2] - n[3 * a + 2] * ETEK[k]); Q.push(n[3 * a], n[3 * a + 1], n[3 * a + 2]); U.push(uv[2 * a], uv[2 * a + 1]); E.push(ek[4 * a], ek[4 * a + 1], ek[4 * a + 2], ek[4 * a + 3]); } return j; };
      for (const [a, b] of kenar.values()) { if (aile === 'cati' && ek[4 * a] === 224) continue; /* a flat board opens no crack, and its skirt would lie on the next face */ const c = asagi(a), d = asagi(b); T.push(a, c, b, b, c, d); }
      yaz(P, Q, U, E, T, hata, k);
    }
    dizin.push({ ad, kose: lo, boy, duzeyler: [...duzeyler], golge: duzeyler.golge });
  }
  writeFileSync(`${cikti}/${aile}.bin`, Buffer.concat(parca)); writeFileSync(`${cikti}/${aile}.json`, JSON.stringify(dizin)); console.log('PARCA', aile, adlar.length, 'ucgen', top.join(' '), `${(yer / 1e6).toFixed(1)} MB`);
}
