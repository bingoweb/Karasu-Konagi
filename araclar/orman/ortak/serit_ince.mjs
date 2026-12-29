// node serit_ince.mjs <folder with y00_p.ham …> <out> : each tile of the road's strip in five finenesses, its rim turned down so that no gap shows between two of them.
import { readFileSync, writeFileSync } from 'node:fs';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
await Promise.all([MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const [kok, cikti] = process.argv.slice(2), oku = (ad, tur) => { const b = readFileSync(`${kok}/${ad}`); return new tur(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)); };
const liste = JSON.parse(readFileSync(`${kok}/parca.json`, 'utf8')), HATA = [0.0025, 0.008, 0.024, 0.07, 0.2], ETEK = [0.02, 0.03, 0.06, 0.15, 0.4], parca = [], dizin = []; let yer = 0, top = [0, 0, 0, 0, 0];
for (const r of liste) {
  const p = oku(`${r.ad}_p.ham`, Float32Array), n = oku(`${r.ad}_n.ham`, Float32Array), uv = oku(`${r.ad}_uv.ham`, Float32Array), ilk = oku(`${r.ad}_t.ham`, Uint32Array), N = p.length / 3;
  const lo = [0, 1, 2].map((k) => { let m = Infinity; for (let i = k; i < p.length; i += 3) m = Math.min(m, p[i]); return m; }), hi = [0, 1, 2].map((k) => { let m = -Infinity; for (let i = k; i < p.length; i += 3) m = Math.max(m, p[i]); return m; });
  lo[2] -= 0.45; const boy = hi.map((h, k) => h - lo[k]), duzeyler = []; let once = ilk;
  for (const [k, e] of HATA.entries()) {
    const [idx, hata] = MeshoptSimplifier.simplify(once, p, 3, 0, e, ['ErrorAbsolute']); once = new Uint32Array(idx);
    // the rim: every edge that belongs to one triangle only hangs a skirt
    const kenar = new Map(); for (let i = 0; i < idx.length; i += 3) for (let j = 0; j < 3; j++) { const a = idx[i + j], b = idx[i + (j + 1) % 3], ad = a < b ? a * N + b : b * N + a; if (kenar.has(ad)) kenar.delete(ad); else kenar.set(ad, [a, b]); }
    const P = Array.from(p), Q = Array.from(n), U = Array.from(uv), T = Array.from(idx), alt = new Map(), asagi = (a) => { let j = alt.get(a); if (j === undefined) { j = P.length / 3; alt.set(a, j); P.push(p[3 * a], p[3 * a + 1], p[3 * a + 2] - ETEK[k]); Q.push(n[3 * a], n[3 * a + 1], n[3 * a + 2]); U.push(uv[2 * a], uv[2 * a + 1]); } return j; };
    for (const [a, b] of kenar.values()) { const c = asagi(a), d = asagi(b); T.push(a, c, b, b, c, d); }
    const son = new Uint32Array(T), [yeni, kac] = MeshoptEncoder.reorderMesh(son, true, true), nokta = new Uint16Array(kac * 6);
    for (let i = 0; i < P.length / 3; i++) {
      const j = yeni[i]; if (j === undefined || j === 0xffffffff) continue;
      for (let c = 0; c < 3; c++) nokta[6 * j + c] = Math.round((P[3 * i + c] - lo[c]) / boy[c] * 65535);
      const t = Math.abs(Q[3 * i]) + Math.abs(Q[3 * i + 1]) + Math.abs(Q[3 * i + 2]) || 1;
      nokta[6 * j + 3] = Math.round((Q[3 * i] / t * 0.5 + 0.5) * 255) + 256 * Math.round((Q[3 * i + 1] / t * 0.5 + 0.5) * 255);
      nokta[6 * j + 4] = Math.round(U[2 * i] * 65535); nokta[6 * j + 5] = Math.round(U[2 * i + 1] * 65535);
    }
    const kisa = kac < 65536, ucgen = kisa ? new Uint16Array(son) : son, dolgu = (4 - (ucgen.byteLength % 4)) % 4;
    parca.push(Buffer.from(nokta.buffer), Buffer.from(ucgen.buffer), Buffer.alloc(dolgu));
    duzeyler.push({ nokta: kac, ucgen: son.length / 3, yer, kisa, hata: +hata.toFixed(5) }); top[k] += son.length / 3;
    yer += nokta.byteLength + ucgen.byteLength + dolgu;
  }
  dizin.push({ s: r.s, kose: lo, boy, duzeyler });
}
writeFileSync(`${cikti}/yol_serit.bin`, Buffer.concat(parca)); writeFileSync(`${cikti}/yol_serit.json`, JSON.stringify(dizin));
console.log('SERIT', liste.length, 'üçgen', top, `${(yer / 1e6).toFixed(1)} MB`, dizin[5].duzeyler);
