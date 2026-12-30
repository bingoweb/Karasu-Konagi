// Trees that stand far off: pictures of each kind from twelve sides, one put up where each tree stands and turned to whoever looks; every point is moved to where its leaf really hangs,
// so that a crown keeps its depth when one walks past it.
import { ClampToEdgeWrapping, DoubleSide, InstancedBufferAttribute, InstancedBufferGeometry, BufferAttribute, Mesh, NodeMaterial, type PerspectiveCamera, type Texture } from 'three/webgpu';
import { kesik } from '../goruntu/kesik.ts';
import { Discard, Fn, If, abs, atan, attribute, cameraPosition, clamp, dFdx, dFdy, dot, exp, float, floor, fract, int, length, log2, max, mix, normalize, positionWorld, select, smoothstep, sqrt, texture, uniform, varying, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import { KOK, json } from './kok.ts';
import { hamResim } from './resim.ts';

interface Say { en: number; boy: number; yan: number; turler: { ad: string; r: number; z0: number; z1: number }[]; yerler: number[][] }

/** Pictures of kinds of things from `yan` sides, one sheet each: A the colour and how much of the spot is thing, B which way it faces (aside, up), how far before its axis, and one number more. */
export interface Levha {
  yan: number; boy: number; A: any; B: any; kare: any; gurultu: (kare: any) => any; gizli: (p: any, goz: any) => any;
  /** How much of it is there yet: near by the thing itself stands in its place. uzak: from the eye to what one sees of it; ayak: from the eye to its foot, over the ground. */ gorunur: (uzak: any, ayak: any) => any;
  /** what a thing's shader gives besides its light (isik.cikti) */ cikti?: (isigi: any) => any;
  boya: (x: { P: any; n: any; a: any; b: any; /** where it stands */ yer: any }) => any;
}
/** What draws them: one picture for each thing, turned about its own axis to whoever looks. Asks for `i0`, `i1`, `i2` (the rows of its matrix; its size the same every way) and `olcu` (radius, foot and top of the kind, which kind). */
export function levhaMalzemesi(o: Levha): NodeMaterial {
  const [i0, i1, i2, olcu] = ['i0', 'i1', 'i2', 'olcu'].map((ad) => attribute(ad, 'vec4')) as [any, any, any, any], kose = attribute('position', 'vec3') as any;
  const yerel = (w: any, a: any, b: any, c: any): any => a.xyz.mul(w.x).add(b.xyz.mul(w.y)).add(c.xyz.mul(w.z)).div(dot(vec3(a.x, b.x, c.x), vec3(a.x, b.x, c.x))), evrende = (q: any, a: any, b: any, c: any): any => vec3(dot(a.xyz, q), dot(b.xyz, q), dot(c.xyz, q));
  const PAY = 1.06, m = new NodeMaterial(), { yan: YAN, boy: boy_, A, B, kare, gurultu, gizli, cikti = (x) => x } = o;
  m.fog = false; m.lights = false; m.side = DoubleSide;
  m.positionNode = Fn(() => {
    const yer = vec3(i0.w, i1.w, i2.w), u = normalize(yerel(cameraPosition.sub(yer), i0, i1, i2).xy.add(vec2(1e-4, 0)));
    return evrende(vec3(vec2(u.y.negate(), u.x).mul(kose.x.mul(olcu.x).mul(PAY)), mix(olcu.y, olcu.z.add(olcu.z.sub(olcu.y).mul(PAY - 1)), kose.y)), i0, i1, i2).add(yer);
  })();
  m.fragmentNode = cikti(Fn(() => {
    const boya = vec4(0, 0, 0, log2(length(positionWorld.sub(cameraPosition)))).toVar();
    If(gizli(positionWorld, cameraPosition).not(), () => {
    const [a0, a1, a2, O] = [i0, i1, i2, olcu].map((x) => varying(x).toVar()) as [any, any, any, any], yer = vec3(a0.w, a1.w, a2.w).toVar();
    const p = yerel(positionWorld.sub(yer), a0, a1, a2).toVar(), e = yerel(cameraPosition.sub(yer), a0, a1, a2).toVar(), isin = normalize(p.sub(e)).toVar(), g = gurultu(kare).toVar();
    // of the two sides between which one looks at it one is drawn, the other in the next picture: the eye sees both
    const f = atan(e.y, e.x).div(2 * Math.PI).mul(YAN).add(YAN).toVar(), k = floor(f.add(select(fract(g.mul(7.13).add(0.37)).lessThan(fract(f)), 1, 0))).toVar(), fi = k.mul(2 * Math.PI / YAN).toVar();
    const one = vec2(fi.cos(), fi.sin()).toVar(), sag = vec2(one.y.negate(), one.x).toVar(), kat = int(O.w.mul(YAN).add(k.mod(YAN)).add(0.5));
    const boy = O.z.sub(O.y), yeri = (q: any): any => vec2(dot(q.xy, sag).div(O.x).mul(0.5).add(0.5), O.z.sub(q.z).div(boy));
    const adim = max(length(dFdx(p)), length(dFdy(p))), duzey = clamp(log2(adim.mul(boy_).div(boy)).sub(0.35), 0, 6).toVar(), geri = dot(isin.xy, one).toVar();
    const q = p.toVar();
    for (let i = 0; i < 2; i++) {
      const d = (B.sample(clamp(yeri(q), 0.002, 0.998)) as any).depth(kat).level(max(duzey, 1)).z.mul(2).sub(1).mul(O.x);
      q.assign(p.add(isin.mul(clamp(d.sub(dot(p.xy, one)).div(select(abs(geri).lessThan(0.3), float(-0.3), geri)), -8, 8))));
    }
    const u = yeri(q).toVar(), icinde = u.x.greaterThan(0).and(u.x.lessThan(1)).and(u.y.greaterThan(0)).and(u.y.lessThan(1));
    const a_ = (A.sample(u) as any).depth(kat).level(duzey).toVar(), P = evrende(q, a0, a1, a2).add(yer).toVar();
    const uzak = length(P.sub(cameraPosition)).toVar(), gorunur = o.gorunur(uzak, length(yer.xy.sub(cameraPosition.xy)));
    If(icinde.not().or(a_.a.mul(gorunur).lessThan(kesik(g, 0.03, 0.97))), () => { Discard(); });
    const b_ = (B.sample(u) as any).depth(kat).level(duzey).toVar(), s = b_.xy.mul(2).sub(1).toVar(), on = sqrt(max(float(1).sub(dot(s, s)), 0.02));
    const n = normalize(evrende(vec3(sag.mul(s.x).add(one.mul(on)), s.y), a0, a1, a2)).toVar();
    boya.assign(o.boya({ P, n, a: a_, b: b_, yer }));
    });
    return boya;
  })());
  return m;
}
export const LEVHANIN = ['i0', 'i1', 'i2', 'olcu'] as const;
/** One picture stands on two triangles; `n` of them at most. */
export function levhaAgi(n: number): InstancedBufferGeometry {
  const g = new InstancedBufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  for (const ad of LEVHANIN) g.setAttribute(ad, new InstancedBufferAttribute(new Float32Array(n * 4), 4));
  return g;
}

/** v: where the list of the trees lies; resimler: where their pictures do. */
export async function agacKur(isik: any, gurultu: (kare: any) => any, gizli: (p: any, goz: any) => any, v = KOK, resimler = v) {
  const say = await json<Say>(`${v}agac.json`);
  const dizi = async (ad: string, renkli: boolean): Promise<Texture> => {
    const t = await hamResim(resimler + ad, say.en, say.boy, say.yan * say.turler.length, renkli, true);
    t.wrapS = t.wrapT = ClampToEdgeWrapping; t.anisotropy = 4;
    return t;
  };
  const [a, b] = await Promise.all([dizi('agac_a.bin', true), dizi('agac_b.bin', false)]), A = texture(a), B = texture(b), kare = uniform(0), yakin = uniform(0);
  const m = levhaMalzemesi({
    yan: say.yan, boy: say.boy, A, B, kare, gurultu, gizli, cikti: isik.cikti, gorunur: (uzak) => smoothstep(yakin.sub(2), yakin, uzak),
    boya: ({ P, n, a: a_, b: b_ }) => isik.boya({ p: P, n, duz: n, renk: a_.xyz, puruz: float(0.6), f0: vec3(0.035), gok: b_.w.div(n.z.mul(0.35).add(0.65)), gecir: 0.35, uzakta: true }),
  });
  const N = say.yerler.length, g = levhaAgi(N);
  const orman = (): Mesh => { const h = g.clone() as InstancedBufferGeometry, o = new Mesh(h, m); o.frustumCulled = false; o.name = 'uzak_agaclar'; o.renderOrder = 5; return o; };
  const uzakligi = new Float32Array(N), sirasi = Array.from({ length: N }, (_, i) => i);
  /** Puts in order what is to be seen, the nearest first: what stands behind it need not be reckoned. */
  const sec = (o: Mesh, kamera: PerspectiveCamera): void => {
    const e = kamera.matrixWorld.elements, ex = e[12]!, ey = e[13]!, bx = -e[8]!, by = -e[9]!, L = Math.hypot(bx, by) || 1, yari = Math.atan(1 / kamera.projectionMatrix.elements[0]!) + 0.05;
    let n = 0;
    for (let i = 0; i < N; i++) {
      const y = say.yerler[i]!, dx = y[0]! - ex, dy = y[1]! - ey, d = Math.hypot(dx, dy), r = say.turler[y[6]!]!.r * y[5]!;
      uzakligi[i] = d;
      if (d - r < (yakin.value as number) - 3) continue;
      if (d > r * 1.5 && Math.acos(Math.min(Math.max((dx * bx + dy * by) / (d * L), -1), 1)) > yari + Math.asin(Math.min(r * 1.1 / d, 1))) continue;
      sirasi[n++] = i;
    }
    const secilen = sirasi.slice(0, n).sort((p, q) => uzakligi[p]! - uzakligi[q]!), h = o.geometry as InstancedBufferGeometry, dort = LEVHANIN.map((ad) => h.getAttribute(ad) as InstancedBufferAttribute), koy = (hangi: number, j: number, x: number[]): void => { (dort[hangi]!.array as Float32Array).set(x, 4 * j); };
    secilen.forEach((i, j) => {
      const s = say.yerler[i]!, t = say.turler[s[6]!]!;
      const c = s[3]! * s[5]!, d = s[4]! * s[5]!;
      koy(0, j, [c, -d, 0, s[0]!]); koy(1, j, [d, c, 0, s[1]!]); koy(2, j, [0, 0, s[5]!, s[2]!]); koy(3, j, [t.r, t.z0, t.z1, s[6]!]);
    });
    for (const q of dort) q.needsUpdate = true;
    h.instanceCount = n; o.visible = n > 0;
  };
  void exp; void abs;
  return { orman, sec, kare, yakin };
}
