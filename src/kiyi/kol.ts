// His own left arm, with which he carries the lantern: a scanned fist round its wire, and the sleeve of his parka that hangs on it. The arm bends as a real one does:
// from the shoulder over the elbow to the wire, with the lengths of a grown man.
import { BufferAttribute, BufferGeometry, DoubleSide, FrontSide, Matrix4, Mesh, MirroredRepeatWrapping, NodeMaterial, Vector2, Vector3 } from 'three/webgpu';
import { Fn, abs, attribute, cameraPosition, clamp, cross, dFdx, dFdy, dot, float, floor, interleavedGradientNoise, length, max, mix, normalize, positionWorld, screenCoordinate, select, smoothstep, texture, uniform, varying, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import type { Kayit } from './esya.ts';
import { foto, hamResim } from './resim.ts';
import { KOK, ikili, json } from './kok.ts';
import { sayi, sayilar } from '../goruntu/deneme.ts';

type Uc = [number, number, number];
/** The jacket as it hangs (metres; x to his right, y ahead, z up): shoulder, elbow, where the cuff ends; how long upper arm and forearm are; in the fist's own frame where its wrist is and which way the hand runs from it. */
interface Kemik { omuz: Uc; dirsek: Uc; manset: Uc; ust: number; on: number; el_bilek: Uc; el_yon: Uc }

export const TEL = 0.2898;             // metres from the lantern's foot to the middle of its wire
const OMUZ = [-0.185, -0.05, -0.19] as const;  // his shoulder, from between his eyes
const YAKINDA = sayi('kolyakin', 0.45);  // metres: nearer than this to the lantern his arm grows no brighter
/** A number that can be tried live on the developers' pages; in the built game it is fixed. */
const dene = (ad: string, yok: number): { value: number } => import.meta.env.DEV ? ((globalThis as any).ayarlar ??= {})[ad] ??= { value: sayi(ad, yok) } : { value: yok };
const SARKAR = [-0.55, -0.25, -0.80] as const, ACAR = ['x', 'y', 'z'].map((e, i) => dene(`dirsek${e}`, [-0.62, -0.38, -0.60][i]!)); // whither the elbow hangs
const BUKULUR = dene('bilek', 0.50), KALKAR = dene('elkalkar', 0.25);  // radians: his wrist gives toward the little finger, so that the wire lies across his view, and a little back: he sees the back of his hand and its knuckles
const BUKUK = sayi('bukuk', 0.20);  // an arm that holds a lantern out is never quite straight: so much shorter it reaches, and he leans after it
const GOVDE = [0.15, 0.24, 0.08] as const;     // his body as a post that keeps a far lamp from his arm: all dark within, all light beyond, and how far behind his eyes it stands

/** How the lantern lights his own arm in a place. watt: his eye is set for what the lantern shows him farther off, so the hand beside it takes no more than about so much; ten: the tone of his skin; dolgu, sarar: how much comes back to it and reaches round it. */
export interface Tende { watt?: number; ten: [number, number, number]; dolgu: number; sarar: number }
const KABARIR = sayi('kabarir', 0.08);  // worn soft: its threads are seen by their shade more than by their relief
const TUTAR = [0, 0, sayi('tutar', 0.013)] as const;  // where in his fist the wire lies, metres from the middle of its scan: between the thumb and the fingers, so that it comes out under the thumb
const KIRISIK = sayi('kirisik', 0.75), TENDE: Tende = { ten: (sayilar('teni') ?? [0.70, 1.10, 1.46]) as [number, number, number], dolgu: 0.10, sarar: 0.15 };
const BEZ = 0.25, IPLIK = sayi('iplik', 0.55);  // so many metres of cloth lie in its picture; how much of its threads is seen

const V = (a: readonly number[]): Vector3 => new Vector3(a[0], a[1], a[2]);

const pow4 = (a: any): any => a.mul(a).mul(a.mul(a));

export async function kolKur(isik: any, lamba: Vector3, aya: Vector3, v = KOK, tende = TENDE) {
  const [k, dizin] = await Promise.all([json(`${v}kol.json`) as Promise<Kemik>, json(`${v}esya.json`) as Promise<Record<string, Kayit>>]);
  const bez = await hamResim(`${v}kumas_ince.bin`, 1024, 1024, 1, false);
  bez.wrapS = bez.wrapT = MirroredRepeatWrapping; bez.anisotropy = 8;
  const bezOku = texture(bez), kare = uniform(0);
  const M = { el: uniform(new Matrix4()), kolda: uniform(new Matrix4()), ust: uniform(new Matrix4()), on: uniform(new Matrix4()) }, govde = uniform(new Vector2()), geride = uniform(new Vector3());
  const rS = V(k.omuz), rE = V(k.dirsek), rM = V(k.manset), ru = rE.clone().sub(rS).normalize(), rf = rM.clone().sub(rE).normalize(), rh = ru.clone().cross(rf).normalize(), kat = ru.clone().add(rf).normalize();

  /** How much of a far lamp's light gets past his own body to his arm. */
  const gecen = (p: any, kaynak: any): any => {
    const o = p.xy.sub(govde).toVar(), d = normalize(kaynak.xy.sub(p.xy)).toVar(), t = dot(o, d).negate().toVar();
    return select(t.greaterThan(0), smoothstep(GOVDE[0], GOVDE[1], length(o.add(d.mul(t)))), float(1));
  };
  const parca = async (ad: string, yen: boolean): Promise<{ geo: BufferGeometry[]; m: NodeMaterial }> => {
    const z = dizin[ad]!, ham = await ikili(`${v}e_${ad}.bin`), [renk, bicim, mat] = await Promise.all([foto(`${v}e_${ad}_renk.jpg`, true, false), foto(`${v}e_${ad}_bicim.jpg`, false, false), foto(`${v}e_${ad}_mat.jpg`, false, false)]);
    const geo = z.duzeyler.slice(0, 2).map((d) => {
      const nokta = new Uint16Array(ham, d.yer, d.nokta * 6), yer = new Uint16Array(d.nokta * 4), uv = new Uint16Array(d.nokta * 2), g = new BufferGeometry(), basla = d.yer + d.nokta * 12;
      for (let j = 0; j < d.nokta; j++) { yer.set(nokta.subarray(6 * j, 6 * j + 4), 4 * j); uv.set(nokta.subarray(6 * j + 4, 6 * j + 6), 2 * j); }
      g.setAttribute('yer', new BufferAttribute(yer, 4, true)); g.setAttribute('position', g.getAttribute('yer')); g.setAttribute('uv', new BufferAttribute(uv, 2, true));
      g.setIndex(new BufferAttribute(new Uint16Array(ham.slice(basla, basla + d.ucgen * 6)), 1));
      return g;
    });
    const m = new NodeMaterial(), y = attribute('yer', 'vec4') as any, q = y.xyz.mul(vec3(...z.boy)).add(vec3(...z.kose)).toVar();
    // the sleeve bends over fourteen centimetres round the elbow, his skin over five round the wrist
    const w = yen ? smoothstep(-0.07, 0.07, dot(q.sub(vec3(rE)), vec3(kat))).toVar() : smoothstep(0.030, -0.022, dot(q.sub(vec3(V(k.el_bilek))), vec3(V(k.el_yon)))).toVar(), a = yen ? M.ust : M.el, b = yen ? M.on : M.kolda;
    m.fog = false; m.lights = false; m.side = yen ? DoubleSide : FrontSide;
    const yerde = (a as any).mul(vec4(q, 1)).xyz;
    // where he bends over something the open end of the sleeve would come into sight: there the cloth goes on backwards, over the shoulder he does not see
    const omzunda = yen ? smoothstep(0.33, -0.03, dot(q.sub(vec3(rS)), vec3(ru))) : float(0);
    m.positionNode = mix(yerde, (b as any).mul(vec4(q, 1)).xyz, w).add((geride as any).mul(omzunda.mul(0.8)));
    const agirlik = varying(w), Q = varying(q), yanKat = rf.clone().cross(rh).normalize(), yon_ = V(k.el_yon).normalize();
    m.fragmentNode = (isik.cikti ?? ((x: any) => x))(Fn(() => {
      const cevir = (n: any): any => { const e = (a as any).mul(vec4(n, 0)).xyz; return normalize(mix(e, (b as any).mul(vec4(n, 0)).xyz, agirlik)); };
      const iki = y.w.mul(65535), hi = floor(iki.div(256)), e = vec2(iki.sub(hi.mul(256)), hi).div(255).mul(2).sub(1), z_ = float(1).sub(abs(e.x)).sub(abs(e.y)), t = clamp(z_.negate(), 0, 1);
      const dik = varying(vec3(e.x.sub(select(e.x.greaterThanEqual(0), t, t.negate())), e.y.sub(select(e.y.greaterThanEqual(0), t, t.negate())), z_));
      const uv_ = varying(attribute('uv', 'vec2') as any).toVar(), P = positionWorld, duz = cevir(dik).toVar(), ham_ = texture(bicim, uv_).xyz.mul(2).sub(1).toVar(), s = texture(mat, uv_).xyz.toVar(), boya_ = texture(renk, uv_).xyz.toVar();
      if (yen) {  // the threads run along the arm and round it; laid on from the two sides of the sleeve, between them one point takes the one side, its neighbour the other
        const boyuna = dot(Q, vec3(rf)).toVar(), a1 = pow4(dot(ham_, vec3(rh))), a2 = pow4(dot(ham_, vec3(yanKat))), ilk = interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238))).mul(a1.add(a2).add(1e-5)).lessThan(a1).toVar();
        const eni = select(ilk, dot(Q, vec3(yanKat)), dot(Q, vec3(rh))).toVar(), at = (b_: any, e_: any): any => vec2(b_, e_).div(BEZ), dx = select(ilk, at(dFdx(boyuna), dFdx(dot(Q, vec3(yanKat)))), at(dFdx(boyuna), dFdx(dot(Q, vec3(rh))))), dy = select(ilk, at(dFdy(boyuna), dFdy(dot(Q, vec3(yanKat)))), at(dFdy(boyuna), dFdy(dot(Q, vec3(rh)))));
        const b = bezOku.sample(at(boyuna, eni)).grad(dx, dy).toVar(), e_ = b.xy.sub(0.5).mul(3 * IPLIK * KABARIR).toVar();
        ham_.assign(normalize(ham_.sub(vec3(rf).mul(e_.x)).sub(select(ilk, vec3(yanKat), vec3(rh)).mul(e_.y))));
        boya_.mulAssign(mix(float(1), b.z.mul(2), IPLIK)).mulAssign(b.w.add(0.5));
      } else {  // between cuff and wrist lies shadow
        const acik_ = mix(float(0.16), float(1), smoothstep(0.012, 0.062, dot(Q.sub(vec3(V(k.el_bilek))), vec3(yon_)))).toVar(); boya_.mulAssign(acik_); s.y.mulAssign(acik_);
        const etraf = (texture(renk, uv_) as any).level(5.5).xyz.mul(acik_).toVar(); boya_.assign(mix(boya_, max(boya_, etraf.mul(0.80)), KIRISIK));  // the folds are deep by their relief and their shade, not by soot
      }
      const n = cevir(ham_).toVar();
      if (yen) { const yuzu = cross(dFdx(P), dFdy(P)).toVar(), ters = select(dot(duz, yuzu).mul(dot(yuzu, cameraPosition.sub(P))).lessThan(0), float(-1), float(1)); duz.mulAssign(ters); n.mulAssign(ters); boya_.mulAssign(select(ters.lessThan(0), float(0.25), float(1))); }  // one looks into the cuff as well; which side it is the triangle's own face says: on a fold's crest the smoothed normal looks away and left black dashes
      return isik.boya({ p: P, n, duz, renk: boya_.mul(yen ? vec3(1) : vec3(...tende.ten)), puruz: yen ? max(s.x, 0.86) : s.x, f0: vec3(yen ? 0.020 : 0.028), gok: s.y, far: gecen(P, vec3(lamba)), ay: gecen(P, P.add(vec3(aya).mul(10))), yone: 0.7, yakin: yen ? YAKINDA * 1.35 : YAKINDA, encok: tende.watt, sarar: yen ? 0.45 : tende.sarar, egik: yen ? 0.06 : 0.5, dolgu: yen ? 0.03 : tende.dolgu });
    })());
    return { geo, m };
  };
  const [el, yen] = await Promise.all([parca('kol_el', false), parca('kol_yen', true)]);
  const kur = (kaba: number): Mesh[] => [['kol_el', el], ['kol_yen', yen]].map(([ad, p]) => { const { geo, m } = p as typeof el, o = new Mesh(geo[kaba]!, m); o.frustumCulled = false; o.matrixAutoUpdate = false; o.name = ad as string; o.renderOrder = -210; return o; });
  const goze = kur(0), aynaya = kur(1);

  const G = new Vector3(), S0 = new Vector3(), W = new Vector3(), D = new Vector3(), n = new Vector3(), p = new Vector3(), E = new Vector3(), f = new Vector3(), h = new Vector3(), Xh = new Vector3(), Yh = new Vector3(), Zh = new Vector3(), u = new Vector3(), z = new Vector3(0, 0, 1);
  const bilek = V(k.el_bilek).addScaledVector(V(k.el_yon), 0.022).sub(V(TUTAR)), egik = Math.atan2(k.el_yon[2], k.el_yon[1]), dunya = new Matrix4(), ters = new Matrix4(), A = new Matrix4(), B = new Matrix4(), C = new Matrix4(), tel = new Matrix4();
  const taban = (x: Vector3, y: Vector3, m: Matrix4): Matrix4 => m.makeBasis(x, y, new Vector3().crossVectors(x, y));
  const durusT = taban(ru, rh, new Matrix4()).transpose(), onT = taban(rf, rh, new Matrix4()).transpose();
  /**
   * Bends the arm so that his fist holds the wire at a place. goz: between his eyes; bas: which way his body faces (from +x); tut: the wire's middle, in the world; yana: how far the lantern has swung aside.
   * Gives the frame in which the lantern hangs from the fist: x along the wire, z up, its middle at the wire.
   */
  const uzat = (goz: Vector3, bas: number, tut: Vector3, yana: number): Matrix4 => {
    kare.value = (kare.value + 1) % 64;
    const c = Math.cos(bas), s = Math.sin(bas);
    dunya.set(s, c, 0, goz.x, -c, s, 0, goz.y, 0, 0, 1, goz.z, 0, 0, 0, 1); ters.copy(dunya).invert(); G.copy(tut).applyMatrix4(ters);
    geride.value.set(-c, -s, 0.25); govde.value.set(goz.x - c * GOVDE[2], goz.y - s * GOVDE[2]);
    S0.set(...OMUZ); f.copy(G).sub(S0).normalize();
    for (let i = 0; i < 12; i++) {
      h.set(f.x, f.y, 0).normalize().applyAxisAngle(z, BUKULUR.value); Xh.set(h.y, -h.x, 0); const th = Math.asin(Math.min(Math.max(f.z, -1), 1)) - egik + KALKAR.value;
      Yh.copy(h).multiplyScalar(Math.cos(th)).addScaledVector(z, Math.sin(th)); Zh.copy(h).multiplyScalar(-Math.sin(th)).addScaledVector(z, Math.cos(th));
      W.copy(G).addScaledVector(Xh, bilek.x).addScaledVector(Yh, bilek.y).addScaledVector(Zh, bilek.z); S0.set(...OMUZ); D.copy(W).sub(S0);
      const boy = D.length(), kalkti = Math.min(Math.max((G.z + 0.45) / 0.25, 0), 1), uzakta = Math.min(Math.max((boy - 0.64) / 0.08, 0), 1), en = (0.995 - (BUKUK - (BUKUK - 0.03) * uzakta) * kalkti) * (k.ust + k.on); n.copy(D).divideScalar(boy);
      if (boy > en) S0.addScaledVector(n, boy - en);  // what is farther off he leans to, his arm all but straight
      const d = Math.min(boy, en), a = (k.ust ** 2 + d * d - k.on ** 2) / (2 * k.ust * d); p.set(...SARKAR).lerp(new Vector3(ACAR[0]!.value, ACAR[1]!.value, ACAR[2]!.value), kalkti); p.addScaledVector(n, -p.dot(n)).normalize();
      E.copy(S0).addScaledVector(n, k.ust * a).addScaledVector(p, k.ust * Math.sqrt(Math.max(1 - a * a, 0))); f.multiplyScalar(0.5).addScaledVector(D.copy(W).sub(E).normalize(), 0.5).normalize();
    }
    u.copy(E).sub(S0).normalize(); const mafsal = new Vector3().crossVectors(u, f).normalize();
    // the hand goes along with the lantern's sway
    tel.makeBasis(Xh, h, z).multiply(A.makeRotationY(yana)); A.makeBasis(Xh, Yh, Zh); B.makeBasis(Xh, h, z).transpose(); C.copy(tel).multiply(B).multiply(A).setPosition(0, 0, 0); C.setPosition(p.set(-TUTAR[0], -TUTAR[1], -TUTAR[2]).applyMatrix4(C).add(G));
    M.el.value.multiplyMatrices(dunya, C);
    // behind the wrist his skin goes with the forearm
    const th = Math.asin(Math.min(Math.max(f.z, -1), 1)) - egik; h.set(f.x, f.y, 0).normalize(); Xh.set(h.y, -h.x, 0); Yh.copy(h).multiplyScalar(Math.cos(th)).addScaledVector(z, Math.sin(th)); Zh.copy(h).multiplyScalar(-Math.sin(th)).addScaledVector(z, Math.cos(th));
    M.kolda.value.copy(dunya).multiply(C.makeTranslation(W)).multiply(A.makeBasis(Xh, Yh, Zh)).multiply(B.makeTranslation(-bilek.x - TUTAR[0], -bilek.y - TUTAR[1], -bilek.z - TUTAR[2]));
    A.copy(taban(u, mafsal, B)).multiply(durusT); B.makeTranslation(-rS.x, -rS.y, -rS.z); M.ust.value.copy(dunya).multiply(C.makeTranslation(S0)).multiply(A).multiply(B);
    D.copy(z).addScaledVector(f, -z.dot(f)).normalize().multiplyScalar(-0.010).add(W);  // the sleeve lies on his wrist from above
    A.copy(taban(f, mafsal, B)).multiply(onT); B.makeTranslation(-rM.x, -rM.y, -rM.z); M.on.value.copy(dunya).multiply(C.makeTranslation(D)).multiply(A).multiply(B);
    return tel.setPosition(G).premultiply(dunya);
  };
  const goster = (var_: boolean): void => { for (const o of [...goze, ...aynaya]) o.visible = var_; };
  return { goze, aynaya, uzat, goster };
}
