// The grey konak: every wall, floor, ceiling, stair, roof, post, beam, piece of furniture and
// door leaf of the measured plan as plain grey solids, batched per visibility node. World axes
// (x east, y north, z up) map to three.js as X = x, Y = z, Z = -y.
import {
  BoxGeometry, BufferAttribute, BufferGeometry, Color, EdgesGeometry, Group, LineBasicMaterial,
  LineSegments, Mesh, MeshStandardMaterial, Shape, ShapeGeometry, Vector2, type Material,
} from 'three/webgpu';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { ACIK_HAVA, type MekanAgi } from '../oda/gorunurluk.ts';
import type { Dunya, Kapi, Kutu } from '../yuru/dunya.ts';
import { catiAlti, catiUstu, noktaCokgende, type Cati, type Cokgen, type Duvar } from '../yuru/plan.ts';

const RENK = {
  // Near-neutral greys: stone a touch warm, timber a touch darker, sky-facing roofs cool.
  tas: '#9a9893', kerpic: '#a29d94', bolme: '#8e8a84', ahsap: '#86817a', avlu: '#93918b', istinat: '#85837e',
  zeminTas: '#6d6b67', zeminAhsap: '#77726b', disZemin: '#74726c', tavan: '#a7a49f', merdiven: '#807b74',
  esya: '#76726c', direk: '#6e6a64', kanat: '#5c5650', kepenk: '#57524c', catiUst: '#5d5b58', catiAlt: '#7c7873',
  toprakDam: '#75716a', yol: '#6b6862', yamac: '#5f5d56', gol: '#2e3a43', cizgi: '#1f1d1b',
} as const;
type RenkAdi = keyof typeof RENK;

export interface GriSahne {
  kok: Group;
  /** Shows exactly the batches whose visibility nodes are in `gorunen`. */
  gorunur(gorunen: ReadonlySet<string>): void;
  /** Builds the batches of one node (the loader's work for the grey plan). */
  dugumuKur(dugum: string): void;
  /** Moves the door leaves to their current angle. */
  kapilariGuncelle(): void;
  dugumHazir(dugum: string): boolean;
}

interface Parca { geo: BufferGeometry; renk: RenkAdi; dugumler: string[] }

/** A box in world terms as three.js geometry. */
function kutuGeo(k: Pick<Kutu, 'cx' | 'cy' | 'c' | 's' | 'hu' | 'hv' | 'alt' | 'ust'>): BufferGeometry {
  const g = new BoxGeometry(k.hu * 2, k.ust - k.alt, k.hv * 2);
  g.rotateY(Math.atan2(k.s, k.c));
  g.translate(k.cx, (k.alt + k.ust) / 2, -k.cy);
  return g;
}

function cokgenGeo(cokgen: Cokgen, z: number, asagi: boolean, delikler: readonly Cokgen[] = []): BufferGeometry {
  const isaret = asagi ? -1 : 1;
  const sekil = new Shape(cokgen.map(([x, y]) => new Vector2(x, y * isaret)));
  for (const d of delikler) sekil.holes.push(new Shape(d.map(([x, y]) => new Vector2(x, y * isaret))));
  const g = new ShapeGeometry(sekil);
  g.rotateX(asagi ? Math.PI / 2 : -Math.PI / 2);
  g.translate(0, z, 0);
  // ShapeGeometry winds by the outline's direction; make every face look up (floors) or down (ceilings).
  const n = g.getAttribute('normal') as BufferAttribute;
  for (let i = 0; i < n.count; i++) n.setXYZ(i, 0, asagi ? -1 : 1, 0);
  return ensureWinding(g, asagi ? -1 : 1);
}

/** Flips triangles whose geometric normal disagrees with the wanted vertical direction. */
function ensureWinding(g: BufferGeometry, yon: 1 | -1): BufferGeometry {
  const p = g.getAttribute('position') as BufferAttribute;
  const idx = g.getIndex();
  if (!idx) return g;
  const a = idx.array as Uint16Array | Uint32Array;
  for (let i = 0; i < a.length; i += 3) {
    const [i0, i1, i2] = [a[i]!, a[i + 1]!, a[i + 2]!];
    const ux = p.getX(i1) - p.getX(i0), uz = p.getZ(i1) - p.getZ(i0);
    const vx = p.getX(i2) - p.getX(i0), vz = p.getZ(i2) - p.getZ(i0);
    const ny = uz * vx - ux * vz;
    if (ny * yon < 0) { a[i + 1] = i2; a[i + 2] = i1; }
  }
  idx.needsUpdate = true;
  return g;
}

/** A roof surface as a height field on a grid aligned to the roof rectangle, holes left out. */
function catiGeo(cati: Cati, ust: boolean): BufferGeometry {
  const [x0, y0, x1, y1] = cati.dikdortgen;
  const adim = 0.5;
  const eksen = (a: number, b: number): number[] => {
    const v: number[] = [a - cati.sacak];
    for (let t = a - Math.floor(cati.sacak / adim) * adim; t < b + cati.sacak - 1e-6; t += adim) if (t > a - cati.sacak + 1e-6) v.push(t);
    v.push(b + cati.sacak);
    return v;
  };
  const xs = eksen(x0, x1), ys = eksen(y0, y1);
  const yuk = (x: number, y: number): number => (ust ? catiUstu(cati, x, y) : catiAlti(cati, x, y)) ?? NaN;
  const yukHam = (x: number, y: number): number => {
    // Height without holes, for the grid's own vertices.
    const c = { ...cati, delikler: [] };
    return (ust ? catiUstu(c, x, y) : catiAlti(c, x, y))!;
  };
  const konum: number[] = [];
  const ucgen = (a: number[], b: number[], c: number[]): void => {
    if (ust) konum.push(...a, ...b, ...c); else konum.push(...a, ...c, ...b);
  };
  for (let i = 0; i + 1 < xs.length; i++) {
    for (let j = 0; j + 1 < ys.length; j++) {
      const xa = xs[i]!, xb = xs[i + 1]!, ya = ys[j]!, yb = ys[j + 1]!;
      if (Number.isNaN(yuk((xa + xb) / 2, (ya + yb) / 2))) continue;
      const p = (x: number, y: number) => [x, yukHam(x, y), -y];
      const [A, B, C, D] = [p(xa, ya), p(xb, ya), p(xb, yb), p(xa, yb)];
      // Choose the diagonal along which the roof is linear (the hip and ridge creases).
      const orta = yukHam((xa + xb) / 2, (ya + yb) / 2);
      if (Math.abs((A[1]! + C[1]!) / 2 - orta) <= Math.abs((B[1]! + D[1]!) / 2 - orta)) { ucgen(A, B, C); ucgen(A, C, D); } else { ucgen(A, B, D); ucgen(B, C, D); }
    }
  }
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array(konum), 3));
  g.computeVertexNormals();
  return g;
}

export function griSahneKur(dunya: Dunya, ag: MekanAgi): GriSahne {
  const { plan } = dunya;
  const kok = new Group();
  kok.name = 'gri-konak';
  const malzemeler = new Map<RenkAdi, Material>();
  const malzeme = (r: RenkAdi): Material => {
    let m = malzemeler.get(r);
    if (!m) {
      m = new MeshStandardMaterial({ color: new Color(RENK[r]), roughness: r === 'gol' ? 0.35 : 0.92, metalness: 0, flatShading: r.startsWith('cati') });
      malzemeler.set(r, m);
    }
    return m;
  };
  const cizgiMalzeme = new LineBasicMaterial({ color: RENK.cizgi, transparent: true, opacity: 0.55 });

  const katlar = (kat: string): string[] => (kat === 'dis' || kat === 'zemin' ? ['dis', 'zemin'] : [kat]);
  /** Visibility nodes on both faces of a wall, sampled along it. */
  const duvarDugumleri = (d: Duvar): string[] => {
    const L = Math.hypot(d.b[0] - d.a[0], d.b[1] - d.a[1]);
    const ux = (d.b[0] - d.a[0]) / L, uy = (d.b[1] - d.a[1]) / L;
    const sonuc = new Set<string>();
    for (let s = 0.2; s < L; s += 0.5) {
      for (const isaret of [1, -1]) {
        const x = d.a[0] + ux * s - uy * isaret * (d.kalinlik / 2 + 0.06);
        const y = d.a[1] + uy * s + ux * isaret * (d.kalinlik / 2 + 0.06);
        const m = plan.mekanlar.filter((p) => katlar(d.kat).includes(p.kat) && noktaCokgende(x, y, p.cokgen) && p.doseme < d.ust && (typeof p.tavan !== 'number' || p.tavan > d.alt));
        if (m.length === 0) sonuc.add(ACIK_HAVA);
        for (const p of m) sonuc.add(ag.dugum(p.id));
      }
    }
    return [...sonuc];
  };

  // ---- all pieces, each with the nodes that see it ----
  const parcalar: Parca[] = [];
  const ekle = (geo: BufferGeometry, renk: RenkAdi, dugumler: string[]): void => { parcalar.push({ geo, renk, dugumler: [...new Set(dugumler)] }); };

  for (const d of plan.duvarlar) {
    const L = Math.hypot(d.b[0] - d.a[0], d.b[1] - d.a[1]);
    const c = (d.b[0] - d.a[0]) / L, s = (d.b[1] - d.a[1]) / L;
    const dugumler = duvarDugumleri(d);
    const renk: RenkAdi = d.tur in RENK ? (d.tur as RenkAdi) : 'tas';
    const kutu = (s0: number, s1: number, alt: number, ust: number): void => {
      if (s1 - s0 < 1e-4 || ust - alt < 1e-4) return;
      const m = (s0 + s1) / 2;
      ekle(kutuGeo({ cx: d.a[0] + c * m, cy: d.a[1] + s * m, c, s, hu: (s1 - s0) / 2, hv: d.kalinlik / 2, alt, ust }), renk, dugumler);
    };
    // Every opening is a hole you can see through; only passages are holes you can walk through.
    const acikliklar = plan.acikliklar.filter((a) => a.duvar === d.id).sort((p, q) => p.merkez - q.merkez);
    let bas = -d.kalinlik / 2;
    for (const a of acikliklar) {
      const k0 = a.merkez - a.genislik / 2, k1 = a.merkez + a.genislik / 2;
      kutu(bas, k0, d.alt, d.ust);
      kutu(k0, k1, d.alt, Math.max(d.alt, a.esik));
      kutu(k0, k1, Math.min(d.ust, a.esik + a.yukseklik), d.ust);
      if (a.kepenk === 'kapali' || a.kepenk === 'civili') {
        const m = a.merkez;
        ekle(kutuGeo({ cx: d.a[0] + c * m, cy: d.a[1] + s * m, c, s, hu: a.genislik / 2, hv: 0.03, alt: a.esik, ust: a.esik + a.yukseklik }), 'kepenk', dugumler);
      }
      bas = Math.max(bas, k1);
    }
    kutu(bas, L + d.kalinlik / 2, d.alt, d.ust);
  }

  for (const m of plan.mekanlar) {
    const dugum = ag.dugum(m.id);
    const delikler = plan.bosluklar.filter((b) => b.kat === m.kat).map((b) => b.cokgen);
    const zeminRengi: RenkAdi = m.kat === 'dis' ? (m.ic ? 'zeminTas' : 'disZemin') : m.kat === 'zemin' ? 'zeminTas' : 'zeminAhsap';
    ekle(cokgenGeo(m.cokgen, m.doseme, false, delikler), zeminRengi, [dugum]);
    if (typeof m.tavan === 'number') {
      const ustKat = plan.katlar.find((k) => k.sira === (plan.katlar.find((p) => p.id === m.kat)?.sira ?? 0) + 1);
      const tavanDelik = m.kat === 'dis' ? [] : plan.bosluklar.filter((b) => b.kat === ustKat?.id).map((b) => b.cokgen);
      ekle(cokgenGeo(m.cokgen, m.tavan, true, tavanDelik), 'tavan', [dugum]);
    }
  }

  // Doorway floors (thresholds) belong to both sides.
  for (const g of dunya.gecitler) {
    const k = { cx: g.merkez.x, cy: g.merkez.y, c: g.u[0], s: g.u[1], hu: g.genislik / 2, hv: g.kalinlik / 2, alt: g.zemin - 0.06, ust: g.zemin + 0.004 };
    // 4 mm proud of the floor so the two faces never fight for the same depth (drawing only; walking uses the plan).
    ekle(kutuGeo(k), g.zemin > 2.5 ? 'zeminAhsap' : 'zeminTas', g.mekanlar.map((id) => ag.dugum(id)));
  }

  for (const k of dunya.kutular) {
    if (k.tur === 'basamak') {
      const m = plan.merdivenler.find((p) => p.id === k.kaynak)!;
      ekle(kutuGeo(k), 'merdiven', [ag.dugum(m.alt_mekan), ag.dugum(m.ust_mekan)]);
    } else if (k.tur === 'esya') {
      const e = plan.esyalar.find((p) => p.id === k.kaynak)!;
      ekle(kutuGeo(k), 'esya', [ag.dugum(e.mekan)]);
    } else if (k.tur === 'direk' || k.tur === 'kiris') {
      const dugumler = plan.mekanlar.filter((m) => noktaCokgende(k.cx, k.cy, m.cokgen) && m.doseme <= k.alt + 0.01 && m.doseme > k.alt - 3.2).map((m) => ag.dugum(m.id));
      ekle(kutuGeo(k), 'direk', dugumler.length ? dugumler : [ACIK_HAVA]);
    }
  }

  for (const cati of plan.catilar) {
    const altta = plan.mekanlar.filter((m) => m.tavan === `cati:${cati.id}`).map((m) => ag.dugum(m.id));
    ekle(catiGeo(cati, true), cati.tur === 'duz' ? 'toprakDam' : 'catiUst', [ACIK_HAVA]);
    ekle(catiGeo(cati, false), 'catiAlt', altta.length ? [...altta, ACIK_HAVA] : [ACIK_HAVA]);
  }

  for (const a of plan.arazi) {
    const renk: RenkAdi = a.tur === 'gol' ? 'gol' : a.tur === 'yol' ? 'yol' : 'yamac';
    ekle(cokgenGeo(a.cokgen, a.kot, false), renk, [ACIK_HAVA]);
  }

  // ---- batching: one mesh (and one edge set) per node set and colour, built when a node loads ----
  interface Toplu { anahtar: string; dugumler: string[]; nesneler: (Mesh | LineSegments)[] }
  const gruplar = new Map<string, { renk: RenkAdi; dugumler: string[]; geo: BufferGeometry[] }>();
  for (const p of parcalar) {
    const anahtar = `${p.dugumler.toSorted().join('+')}|${p.renk}`;
    const g = gruplar.get(anahtar);
    if (g) g.geo.push(p.geo); else gruplar.set(anahtar, { renk: p.renk, dugumler: p.dugumler, geo: [p.geo] });
  }
  // The groups own the geometries now; the flat list would keep them alive after they are merged.
  parcalar.length = 0;
  const toplular: Toplu[] = [];
  const kurulan = new Set<string>();
  const hazirDugum = new Set<string>();

  const dugumuKur = (dugum: string): void => {
    for (const [anahtar, g] of gruplar) {
      if (kurulan.has(anahtar) || !g.dugumler.includes(dugum)) continue;
      kurulan.add(anahtar);
      const geo = mergeGeometries(g.geo.map((x) => (x.index ? x.toNonIndexed() : x)).map((x) => { x.deleteAttribute('uv'); return x; }), false);
      if (!geo) throw new Error(`Birleştirilemedi: ${anahtar}`);
      // The merged copy is the only one kept: the source pieces are released (nothing draws them).
      for (const x of g.geo) x.dispose();
      g.geo.length = 0;
      const mesh = new Mesh(geo, malzeme(g.renk));
      mesh.name = anahtar;
      mesh.matrixAutoUpdate = false;
      const nesneler: (Mesh | LineSegments)[] = [mesh];
      // Edges help read the grey solids; roofs and ground get none (their hidden faces would draw lines on the sky).
      if (!g.renk.startsWith('cati') && g.renk !== 'toprakDam' && g.renk !== 'gol' && g.renk !== 'yamac' && g.renk !== 'yol') {
        const kenar = new LineSegments(new EdgesGeometry(geo, 28), cizgiMalzeme);
        kenar.matrixAutoUpdate = false;
        nesneler.push(kenar);
      }
      kok.add(...nesneler);
      toplular.push({ anahtar, dugumler: g.dugumler, nesneler });
    }
    for (const kapiMesh of kapiMeshleri) if (kapiMesh.dugumler.includes(dugum) && !kapiMesh.mesh.parent) kok.add(kapiMesh.mesh);
    hazirDugum.add(dugum);
  };

  // ---- door leaves: live meshes moved every frame ----
  // One unit box serves every leaf; each mesh scales it.
  const kanatGeo = new BoxGeometry(1, 1, 1);
  const kapiMeshleri: { kapi: Kapi; mesh: Group; dugumler: string[] }[] = dunya.kapilar.map((kapi) => {
    const grup = new Group();
    grup.name = `kapi-${kapi.aciklikId}`;
    for (const k of kapi.kutular) {
      const m = new Mesh(kanatGeo, malzeme('kanat'));
      m.userData.kutu = k;
      grup.add(m);
    }
    const g = dunya.gecit(kapi.aciklikId)!;
    return { kapi, mesh: grup, dugumler: g.mekanlar.map((id) => ag.dugum(id)) };
  });
  const kapilariGuncelle = (): void => {
    for (const { mesh } of kapiMeshleri) {
      for (const m of mesh.children) {
        const k = m.userData.kutu as Kutu;
        m.scale.set(k.hu * 2, k.ust - k.alt, k.hv * 2 - 0.01);
        m.rotation.set(0, Math.atan2(k.s, k.c), 0);
        m.position.set(k.cx, (k.alt + k.ust) / 2, -k.cy);
      }
    }
  };
  kapilariGuncelle();

  const gorunur = (gorunen: ReadonlySet<string>): void => {
    for (const t of toplular) {
      const v = t.dugumler.some((d) => gorunen.has(d));
      for (const n of t.nesneler) n.visible = v;
    }
    for (const k of kapiMeshleri) k.mesh.visible = k.dugumler.some((d) => gorunen.has(d));
  };

  return { kok, gorunur, dugumuKur, kapilariGuncelle, dugumHazir: (d) => hazirDugum.has(d) };
}
