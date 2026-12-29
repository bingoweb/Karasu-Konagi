// Trees that stand far off: pictures of each kind from twelve sides, one put up where each tree stands and turned to whoever looks; every point is moved to where its leaf really hangs,
// so that a crown keeps its depth when one walks past it.
import { ClampToEdgeWrapping, DataArrayTexture, DoubleSide, InstancedBufferAttribute, InstancedBufferGeometry, BufferAttribute, LinearFilter, LinearMipmapLinearFilter, Mesh, NoColorSpace, NodeMaterial, RGBAFormat, SRGBColorSpace, UnsignedByteType, type PerspectiveCamera } from 'three/webgpu';
import { Discard, Fn, If, abs, atan, attribute, cameraPosition, clamp, dFdx, dFdy, dot, exp, float, floor, fract, int, length, log2, max, mix, normalize, positionWorld, select, smoothstep, sqrt, texture, uniform, varying, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import { KOK, ikili, json } from './kok.ts';

interface Say { en: number; boy: number; yan: number; turler: { ad: string; r: number; z0: number; z1: number }[]; yerler: number[][] }

export async function agacKur(isik: any, gurultu: (kare: any) => any, gizli: (p: any, goz: any) => any, v = KOK) {
  const parca = async (ad: string): Promise<Uint8Array<ArrayBuffer>> => new Uint8Array(await ikili(v + ad));
  const [say, a, b] = await Promise.all([json<Say>(`${v}agac.json`), parca('agac_a.bin'), parca('agac_b.bin')]);
  const dizi = (veri: Uint8Array<ArrayBuffer>, renkli: boolean): DataArrayTexture => {
    const t = new DataArrayTexture(veri, say.en, say.boy, say.yan * say.turler.length);
    t.format = RGBAFormat; t.type = UnsignedByteType; t.colorSpace = renkli ? SRGBColorSpace : NoColorSpace; t.minFilter = LinearMipmapLinearFilter; t.magFilter = LinearFilter; t.generateMipmaps = true;
    t.wrapS = t.wrapT = ClampToEdgeWrapping; t.anisotropy = 4; t.needsUpdate = true;
    return t;
  };
  const A = texture(dizi(a, true)), B = texture(dizi(b, false)), kare = uniform(0), yakin = uniform(0);
  const yer = attribute('yer', 'vec4') as any, don = attribute('don', 'vec4') as any, olcu = attribute('olcu', 'vec3') as any, kose = attribute('position', 'vec3') as any;  // where and how large; how it is turned, its kind; radius, foot and top of the kind
  const PAY = 1.06, m = new NodeMaterial();
  m.fog = false; m.lights = false; m.side = DoubleSide;
  m.positionNode = Fn(() => {
    const d = cameraPosition.xy.sub(yer.xy), u = normalize(d.add(vec2(1e-4, 0)));
    const yan = vec2(u.y.negate(), u.x).mul(kose.x.mul(olcu.x).mul(PAY).mul(yer.w)), z = mix(olcu.y, olcu.z.add(olcu.z.sub(olcu.y).mul(PAY - 1)), kose.y).mul(yer.w);
    return vec3(yer.xy.add(yan), yer.z.add(z));
  })();
  const YAN = say.yan;
  m.fragmentNode = Fn(() => {
    const boya = vec4(0, 0, 0, log2(length(positionWorld.sub(cameraPosition)))).toVar();
    If(gizli(positionWorld, cameraPosition).not(), () => {
    const Y = varying(yer).toVar(), D = varying(don).toVar(), O = varying(olcu).toVar(), kendine = (w: any): any => vec3(w.x.mul(D.x).add(w.y.mul(D.y)), w.y.mul(D.x).sub(w.x.mul(D.y)), w.z);
    const p = kendine(positionWorld.sub(Y.xyz)).div(Y.w).toVar(), e = kendine(cameraPosition.sub(Y.xyz)).div(Y.w).toVar(), isin = normalize(p.sub(e)).toVar(), g = gurultu(kare).toVar();
    // of the two sides between which one looks at it one is drawn, the other in the next picture: the eye sees both
    const f = atan(e.y, e.x).div(2 * Math.PI).mul(YAN).add(YAN).toVar(), k = floor(f.add(select(fract(g.mul(7.13).add(0.37)).lessThan(fract(f)), 1, 0))).toVar(), fi = k.mul(2 * Math.PI / YAN).toVar();
    const one = vec2(fi.cos(), fi.sin()).toVar(), sag = vec2(one.y.negate(), one.x).toVar(), kat = int(D.z.mul(YAN).add(k.mod(YAN)).add(0.5));
    const boy = O.z.sub(O.y), yeri = (q: any): any => vec2(dot(q.xy, sag).div(O.x).mul(0.5).add(0.5), O.z.sub(q.z).div(boy));
    const adim = max(length(dFdx(p)), length(dFdy(p))), duzey = clamp(log2(adim.mul(say.boy).div(boy)).sub(0.35), 0, 6).toVar(), geri = dot(isin.xy, one).toVar();
    const q = p.toVar();
    for (let i = 0; i < 2; i++) {
      const d = (B.sample(clamp(yeri(q), 0.002, 0.998)) as any).depth(kat).level(max(duzey, 1)).z.mul(2).sub(1).mul(O.x);
      q.assign(p.add(isin.mul(clamp(d.sub(dot(p.xy, one)).div(select(abs(geri).lessThan(0.3), float(-0.3), geri)), -8, 8))));
    }
    const u = yeri(q).toVar(), icinde = u.x.greaterThan(0).and(u.x.lessThan(1)).and(u.y.greaterThan(0)).and(u.y.lessThan(1));
    const a_ = (A.sample(u) as any).depth(kat).level(duzey).toVar(), w = q.mul(Y.w).toVar(), P = vec3(w.x.mul(D.x).sub(w.y.mul(D.y)), w.x.mul(D.y).add(w.y.mul(D.x)), w.z).add(Y.xyz).toVar();
    const uzak = length(P.sub(cameraPosition)).toVar(), gorunur = smoothstep(yakin.sub(2), yakin, uzak);  // nearer than this it stands there in the flesh
    If(icinde.not().or(a_.a.mul(gorunur).lessThan(g.mul(0.94).add(0.03))), () => { Discard(); });
    const b_ = (B.sample(u) as any).depth(kat).level(duzey).toVar(), s = b_.xy.mul(2).sub(1).toVar(), on = sqrt(max(float(1).sub(dot(s, s)), 0.02));
    const nl = vec3(sag.mul(s.x).add(one.mul(on)), s.y), n = normalize(vec3(nl.x.mul(D.x).sub(nl.y.mul(D.y)), nl.x.mul(D.y).add(nl.y.mul(D.x)), nl.z)).toVar();
    boya.assign(isik.boya({ p: P, n, duz: n, renk: a_.xyz, puruz: float(0.6), f0: vec3(0.035), gok: b_.w.div(n.z.mul(0.35).add(0.65)), gecir: 0.35, uzakta: true }));
    });
    return boya;
  })();
  const g = new InstancedBufferGeometry(), N = say.yerler.length, Q = [yer, don, olcu].map((_, i) => new InstancedBufferAttribute(new Float32Array(N * (i === 2 ? 3 : 4)), i === 2 ? 3 : 4));
  g.setAttribute('position', new BufferAttribute(new Float32Array([-1, 0, 0, 1, 0, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]);
  g.setAttribute('yer', Q[0]!); g.setAttribute('don', Q[1]!); g.setAttribute('olcu', Q[2]!);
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
    const secilen = sirasi.slice(0, n).sort((p, q) => uzakligi[p]! - uzakligi[q]!), h = o.geometry as InstancedBufferGeometry, [y0, d0, o0] = ['yer', 'don', 'olcu'].map((ad) => h.getAttribute(ad) as InstancedBufferAttribute) as [InstancedBufferAttribute, InstancedBufferAttribute, InstancedBufferAttribute];
    secilen.forEach((i, j) => {
      const s = say.yerler[i]!, t = say.turler[s[6]!]!;
      (y0.array as Float32Array).set([s[0]!, s[1]!, s[2]!, s[5]!], 4 * j); (d0.array as Float32Array).set([s[3]!, s[4]!, s[6]!, i], 4 * j); (o0.array as Float32Array).set([t.r, t.z0, t.z1], 3 * j);
    });
    for (const q of [y0, d0, o0]) q.needsUpdate = true;
    h.instanceCount = n; o.visible = n > 0;
  };
  void exp; void abs;
  return { orman, sec, kare, yakin };
}
