// node ince.mjs <folder with the baked things> <out folder> <recipes.json> : the coarser levels of every thing, and all of it packed small for the graphics card.
// Per point: x, y, z as sixteen bits over the box, its direction as two bytes (octahedron), then u, v as sixteen bits. The levels lie one behind the other.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
await Promise.all([MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const [kok, cikti, tarif, ...yalniz] = process.argv.slice(2), liste = JSON.parse(readFileSync(tarif, 'utf8')), dizin = existsSync(`${cikti}/esya.json`) ? JSON.parse(readFileSync(`${cikti}/esya.json`, 'utf8')) : {};
const oku = (ad, tur) => { const b = readFileSync(ad); return new tur(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength)); };
for (const r of liste) {
  const d = `${kok}/${r.ad}`;
  if ((yalniz.length && !yalniz.includes(r.ad)) || !existsSync(`${d}/ucgen.ham`)) continue;
  const p = oku(`${d}/nokta.ham`, Float32Array), n = oku(`${d}/dik.ham`, Float32Array), uv = oku(`${d}/uv.ham`, Float32Array), ilk = oku(`${d}/ucgen.ham`, Uint32Array), N = p.length / 3;
  const lo = [0, 1, 2].map((k) => { let m = Infinity; for (let i = k; i < p.length; i += 3) m = Math.min(m, p[i]); return m; }), hi = [0, 1, 2].map((k) => { let m = -Infinity; for (let i = k; i < p.length; i += 3) m = Math.max(m, p[i]); return m; });
  const boy = hi.map((h, k) => Math.max(h - lo[k], 1e-6)), ek = new Float32Array(N * 5);
  for (let i = 0; i < N; i++) ek.set([n[3 * i], n[3 * i + 1], n[3 * i + 2], uv[2 * i], uv[2 * i + 1]], 5 * i);
  const parca = [], duzeyler = []; let yer = 0;
  const hedefler = [ilk.length / 3 * (r.ilk ?? 1), ...(r.duzey ?? [0.24, 0.055])].map((h, i) => Math.round(i && h <= 1 ? h * ilk.length / 3 : h));
  for (const [k, hedef] of hedefler.entries()) {
    let idx = ilk, hata = 0;
    if (k || r.ilk) {
      [idx, hata] = MeshoptSimplifier.simplifyWithAttributes(ilk, p, 3, ek, 5, [0.5, 0.5, 0.5, 1, 1], null, hedef * 3, 0.12, ['Permissive']);
      if (idx.length > hedef * 3 * 1.6) { [idx, hata] = MeshoptSimplifier.simplifySloppy(ilk, p, 3, null, hedef * 3, 1); hata = Math.max(hata, 2.2 * duzeyler.at(-1).hata); }  // the rough way tells too small a fault
    }
    idx = new Uint32Array(idx);
    const [yeni, kac] = MeshoptEncoder.reorderMesh(idx, true, true), nokta = new Uint16Array(kac * 6);
    for (let i = 0; i < N; i++) {
      const j = yeni[i]; if (j === 0xffffffff) continue;
      for (let c = 0; c < 3; c++) nokta[6 * j + c] = Math.round((p[3 * i + c] - lo[c]) / boy[c] * 65535);
      const t = Math.abs(n[3 * i]) + Math.abs(n[3 * i + 1]) + Math.abs(n[3 * i + 2]) || 1; let a = n[3 * i] / t, b = n[3 * i + 1] / t;
      if (n[3 * i + 2] < 0) [a, b] = [(1 - Math.abs(b)) * (a >= 0 ? 1 : -1), (1 - Math.abs(a)) * (b >= 0 ? 1 : -1)];
      nokta[6 * j + 3] = Math.round((a * 0.5 + 0.5) * 255) + 256 * Math.round((b * 0.5 + 0.5) * 255);
      nokta[6 * j + 4] = Math.round(Math.min(Math.max(uv[2 * i], 0), 1) * 65535); nokta[6 * j + 5] = Math.round(Math.min(Math.max(uv[2 * i + 1], 0), 1) * 65535);
    }
    const kisa = kac < 65536, ucgen = kisa ? new Uint16Array(idx) : idx, dolgu = (4 - (ucgen.byteLength % 4)) % 4;
    parca.push(Buffer.from(nokta.buffer), Buffer.from(ucgen.buffer), Buffer.alloc(dolgu));
    duzeyler.push({ nokta: kac, ucgen: idx.length / 3, yer, kisa, hata: +hata.toFixed(5) });
    yer += nokta.byteLength + ucgen.byteLength + dolgu;
  }
  writeFileSync(`${cikti}/e_${r.ad}.bin`, Buffer.concat(parca));
  dizin[r.ad] = { kose: lo, boy, duzeyler };
  console.log('INCE', r.ad, duzeyler.map((x) => `${x.nokta}/${x.ucgen} (${x.hata})`).join('  '), `${(yer / 1024).toFixed(0)} KB`);
}
writeFileSync(`${cikti}/esya.json`, JSON.stringify(dizin));
