// node dilek_paket.mjs <dilek folder> <out folder> <place.json>: everything that hangs on the wish tree, thinned kind by kind, then hung where it hangs and laid together: one mesh for the rags, one for the plaits, one for the bonnets.
// Beside every point stands the root it hangs from (metres, the shore's frame) and one number: the rag's dye (three bytes), the plait's turn, or which way the bonnet's mouth looks.
import { readFileSync, writeFileSync } from 'node:fs';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
await Promise.all([MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const [kok, cikti, yerde] = process.argv.slice(2), { sira, yer } = JSON.parse(readFileSync(`${kok}/yer.json`, 'utf8')), A = JSON.parse(readFileSync(yerde, 'utf8')), dizin = JSON.parse(readFileSync(`${cikti}/esya.json`, 'utf8'));
const oku = (ad, tur) => { const b = readFileSync(ad); return new tur(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)); };
const carp = (a, b) => { const o = []; for (let i = 0; i < 3; i++) for (let j = 0; j < 4; j++) o.push(a[4 * i] * b[j] + a[4 * i + 1] * b[4 + j] + a[4 * i + 2] * b[8 + j] + (j === 3 ? a[4 * i + 3] : 0)); return o; };
const PAY = { dilek_bez: [[0.16, 0.06, 0.02, 0.008], (n) => (n.includes('dugum') ? 0.5 : 1)], dilek_orgu: [[1, 0.4, 0.14, 0.05], () => 1], dilek_baslik: [[1, 0.4, 0.14, 0.05], () => 1] };
for (const [ad, [paylar, oran]] of Object.entries(PAY)) {
  const p = oku(`${kok}/pis/${ad}/nokta.ham`, Float32Array), n = oku(`${kok}/pis/${ad}/dik.ham`, Float32Array), uv = oku(`${kok}/pis/${ad}/uv.ham`, Float32Array), t = oku(`${kok}/pis/${ad}/ucgen.ham`, Uint32Array);
  const turler = Object.entries(sira).filter(([k, [a]]) => a === ad && !k.includes('caput')), parcalar = new Map(turler.map(([, [, i]]) => [i, []]));
  for (let j = 0; j < t.length; j += 3) parcalar.get(Math.round((p[3 * t[j]] + p[3 * t[j + 1]] + p[3 * t[j + 2]]) / 3))?.push(t[j], t[j + 1], t[j + 2]);
  const ek = new Float32Array(p.length / 3 * 5); for (let i = 0; i < p.length / 3; i++) ek.set([n[3 * i], n[3 * i + 1], n[3 * i + 2], uv[2 * i], uv[2 * i + 1]], 5 * i);
  const duzeyler = paylar.map(() => ({ P: [], N: [], U: [], O: [], T: [], hatalar: [] }));
  for (const [kim, [, i]] of turler) {
    const ilk = new Uint32Array(parcalar.get(i));
    // it keeps its own points only: the simplifier measures its fault by the size of what it is given
    const no = new Map(); for (const v of ilk) if (!no.has(v)) no.set(v, no.size);
    const say = no.size, q = new Float32Array(3 * say), e = new Float32Array(5 * say), eski = new Uint32Array(say); for (const [v, k] of no) { const z = p[3 * v + 2]; q.set([p[3 * v] - i, p[3 * v + 1], kim === 'DILEK_baslik_0' ? (z > -1.42 ? z * 0.72 : z + 0.40) : z], 3 * k); /* the first hangs as high as a grown man's eyes */  e.set(ek.subarray(5 * v, 5 * v + 5), 5 * k); eski[k] = v; }
    const kendi = ilk.map((v) => no.get(v)), buyuk = Math.max(...[0, 1, 2].map((c) => { let a = 9, b = -9; for (let k = c; k < q.length; k += 3) { a = Math.min(a, q[k]); b = Math.max(b, q[k]); } return b - a; }));
    paylar.forEach((pay, d) => {
      const hedef = Math.max(Math.round(kendi.length / 3 * pay * oran(kim)), 12) * 3; let idx = kendi, hata = 0;
      if (pay < 1) { [idx, hata] = MeshoptSimplifier.simplifyWithAttributes(kendi, q, 3, e, 5, [0.3, 0.3, 0.3, 0.5, 0.5], null, hedef, 0.5, ['Permissive']); if (idx.length > hedef * 1.7) [idx, hata] = MeshoptSimplifier.simplifySloppy(kendi, q, 3, null, hedef, 1); }
      const D = duzeyler[d];
      for (const [m_, renk] of yer[kim]) {
        const m = carp(A.yer, m_), kok_ = [m[3], m[7], m[11]], bak = Math.atan2(m[4], m[0]), yeni = new Map();
        const w = ad === 'dilek_bez' ? renk.reduce((a, c, k) => a + Math.round(Math.sqrt(Math.min(c, 1)) * 255) * 256 ** k, 0) : ad === 'dilek_orgu' ? bak : bak - Math.PI / 2;
        // directions go by the inverse of the place, turned over: a knot is squeezed along its branch
        const boy = [0, 1, 2].map((c) => m[c] ** 2 + m[4 + c] ** 2 + m[8 + c] ** 2);
        for (const v of idx) {
          if (!yeni.has(v)) {
            yeni.set(v, D.P.length / 3); const x = q[3 * v], y = q[3 * v + 1], z = q[3 * v + 2], g = [0, 1, 2].map((c) => e[5 * v + c] / boy[c]), h = [0, 1, 2].map((r) => m[4 * r] * g[0] + m[4 * r + 1] * g[1] + m[4 * r + 2] * g[2]), l = Math.hypot(...h) || 1;
            for (let r = 0; r < 3; r++) { D.P.push(m[4 * r] * x + m[4 * r + 1] * y + m[4 * r + 2] * z + m[4 * r + 3]); D.N.push(h[r] / l); } D.U.push(e[5 * v + 3], e[5 * v + 4]); D.O.push(...kok_, w);
          }
          D.T.push(yeni.get(v));
        }
        D.hatalar.push(hata * buyuk * Math.sqrt(boy[2]));
      }
    });
  }
  const lo = [9e9, 9e9, 9e9], hi = [-9e9, -9e9, -9e9]; for (const D of duzeyler) D.P.forEach((v, i) => { lo[i % 3] = Math.min(lo[i % 3], v); hi[i % 3] = Math.max(hi[i % 3], v); });
  const boy = hi.map((h, k) => h - lo[k]), cap = Math.hypot(...boy), parca = [], orta = [], cikan = []; let at = 0;
  for (const D of duzeyler) {
    const idx = new Uint32Array(D.T), [yeni, kac] = MeshoptEncoder.reorderMesh(idx, true, true), nokta = new Uint16Array(kac * 6), o = new Float32Array(kac * 4);
    for (let i = 0; i < D.P.length / 3; i++) {
      const j = yeni[i]; if (j === 0xffffffff) continue;
      for (let c = 0; c < 3; c++) nokta[6 * j + c] = Math.round((D.P[3 * i + c] - lo[c]) / boy[c] * 65535);
      const N = D.N.slice(3 * i, 3 * i + 3), s = Math.abs(N[0]) + Math.abs(N[1]) + Math.abs(N[2]) || 1; let a = N[0] / s, b = N[1] / s;
      if (N[2] < 0) [a, b] = [(1 - Math.abs(b)) * (a >= 0 ? 1 : -1), (1 - Math.abs(a)) * (b >= 0 ? 1 : -1)];
      nokta[6 * j + 3] = Math.round((a * 0.5 + 0.5) * 255) + 256 * Math.round((b * 0.5 + 0.5) * 255);
      nokta[6 * j + 4] = Math.round(Math.min(Math.max(D.U[2 * i], 0), 1) * 65535); nokta[6 * j + 5] = Math.round(Math.min(Math.max(D.U[2 * i + 1], 0), 1) * 65535); o.set(D.O.slice(4 * i, 4 * i + 4), 4 * j);
    }
    const kisa = kac < 65536, ucgen = kisa ? new Uint16Array(idx) : idx, dolgu = (4 - ucgen.byteLength % 4) % 4, H = D.hatalar.sort((a, b) => a - b);
    parca.push(Buffer.from(nokta.buffer), Buffer.from(ucgen.buffer), Buffer.alloc(dolgu)); orta.push(Buffer.from(o.buffer)); cikan.push({ nokta: kac, ucgen: idx.length / 3, yer: at, kisa, hata: +(H[Math.floor(H.length * 0.8)] / cap).toFixed(6) }); at += nokta.byteLength + ucgen.byteLength + dolgu;
  }
  writeFileSync(`${cikti}/e_${ad}.bin`, Buffer.concat(parca)); writeFileSync(`${cikti}/e_${ad}_orta.bin`, Buffer.concat(orta)); dizin[ad] = { kose: lo, boy, duzeyler: cikan };
  console.log('DILEK', ad, lo.map((v) => v.toFixed(2)).join(' '), '+', boy.map((v) => v.toFixed(2)).join(' '), cikan.map((x) => `${x.nokta}/${x.ucgen} (${x.hata})`).join('  '), `${(at / 1024).toFixed(0)} KB`);
}
writeFileSync(`${cikti}/esya.json`, JSON.stringify(dizin));
