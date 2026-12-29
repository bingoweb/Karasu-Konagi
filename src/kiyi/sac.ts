// The bride's hair: what has fallen on mud and water is a picture of all its strands as seen from above, on a skin that follows both; over it the strands on top, one by one.
import { BufferAttribute, BufferGeometry, ClampToEdgeWrapping, DataTexture, DoubleSide, InstancedBufferGeometry, LinearFilter, LinearMipmapLinearFilter, Mesh, NoColorSpace, NodeMaterial, RGBAFormat, StorageBufferAttribute, UnsignedByteType, Vector3, type PerspectiveCamera } from 'three/webgpu';
import { Discard, Fn, If, abs, cameraPosition, clamp, cross, dFdx, dFdy, dot, float, floor, fract, instanceIndex, length, max, min, mix, normalize, positionWorld, select, sin, smoothstep, sqrt, storage, texture, uint, uniform, varyingProperty, vec2, vec3, vec4, vertexIndex } from '../goruntu/tsl.ts';
import { KOK, ikili, json } from './kok.ts';
import { sayi } from '../goruntu/deneme.ts';

const ALTTA = sayi('altta', 0.3), TELTEK = sayi('teltek', 0.06);  // how much light gets down to the mass under the strands; how far the glints of neighbours lie apart
const HALATTA = sayi('halatta', 0.9);  // the same on a lock that lies as a rope
const ISLAK = sayi('islaktel', 1);  // how much of the film of water that holds a lock together shines on it

export async function sacKur(isik: any, gurultu: (kare: any) => any, v = `${KOK}sac/`) {
  const [tel_, telHam, say, resim, ham] = await Promise.all([json(`${v}tel.json`), ikili(`${v}tel.bin`), json(`${v}sac.json`), ikili(`${v}sac_resim.bin`), ikili(`${v}sac_ag.bin`)]);
  const t = new DataTexture(new Uint8Array(resim), say.en, say.boy, RGBAFormat, UnsignedByteType);
  t.minFilter = LinearMipmapLinearFilter; t.magFilter = LinearFilter; t.generateMipmaps = true; t.anisotropy = 16; t.colorSpace = NoColorSpace; t.wrapS = t.wrapT = ClampToEdgeWrapping; t.needsUpdate = true;
  const kare = uniform(0), oku = texture(t), boy = vec2(say.en, say.boy);
  const yatan = new NodeMaterial();
  yatan.fog = false; yatan.lights = false; yatan.side = DoubleSide;
  yatan.fragmentNode = Fn(() => {
    const p = positionWorld, u = p.xy.sub(vec2(...say.kose as [number, number])).div(say.adim).div(boy).toVar(), s = oku.sample(u).toVar();
    If(s.x.lessThan(gurultu(kare).mul(0.97).add(0.015)), () => { Discard(); });
    // the way it runs, kept as twice its angle, for a hair has no front and no back
    const iki = s.yz.mul(2).sub(1).toVar(), c2 = iki.x.div(max(sqrt(dot(iki, iki)), 1e-3)), c = sqrt(max(c2.mul(0.5).add(0.5), 0)), yon = vec2(c, sqrt(max(float(0.5).sub(c2.mul(0.5)), 0)).mul(select(iki.y.greaterThan(0), 1, -1))).toVar();
    const px = 1.5 / say.en, py = 1.5 / say.boy, hx = oku.sample(u.add(vec2(px, 0))).w.sub(oku.sample(u.sub(vec2(px, 0))).w), hy = oku.sample(u.add(vec2(0, py))).w.sub(oku.sample(u.sub(vec2(0, py))).w);
    const zemin = normalize(cross(dFdx(p), dFdy(p))).toVar(), ust = zemin.mul(select(zemin.z.lessThan(0), -1, 1)).toVar(), egim = vec2(hx, hy).mul(say.yuksek / (3 * say.adim)).clamp(-1.2, 1.2);
    const n = normalize(vec3(ust.xy.div(max(ust.z, 0.3)).sub(egim.mul(0.7)), 1)).toVar(), tan = normalize(vec3(yon, dot(yon, n.xy).div(n.z).negate()));
    // what lies low in the heap sees less of any lamp
    // the strands of a lock lie alike and glint together, each lock at its own place; a single strand only a little beside it
    const tutam = oku.sample(u).bias(3).toVar();
    return isik.tel(p, tan, n, mix(float(0.30), float(1), smoothstep(0.05, 0.42, s.w)).mul(ALTTA), sin(tutam.w.mul(38).add(tutam.y.mul(23))).mul(0.15).add(fract(s.w.mul(37).add(s.y.mul(11))).sub(0.5).mul(0.07)));
  })();
  let yer = 0;
  const al = <T,>(kur: new (b: ArrayBuffer, o: number, n: number) => T, n: number): T => { const a = new kur(ham, yer, n); yer += n * 4; return a; };
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(al(Float32Array, say.nokta * 3), 3)); g.setIndex(new BufferAttribute(al(Uint32Array, say.ucgen * 3), 1));
  const deri = new Mesh(g, yatan);
  deri.frustumCulled = false; deri.name = 'sac_yatan';

  // the strands on top, each a ribbon turned to the eye (sac_tel.py): where it runs, the way its wet lock is round there, how broad, how much light the others leave it
  const K = tel_.nokta as number, veri = storage(new StorageBufferAttribute(new Uint32Array(telHam), 1), 'uint', tel_.tel * K * 3).toReadOnly() as any;
  const kalin = uniform(1), piksel = uniform(0.001), yon = varyingProperty('vec3', 'telYon') as any, dik = varyingProperty('vec3', 'telDik') as any, ek = varyingProperty('vec4', 'telEk') as any, halat = varyingProperty('float', 'telHalat') as any;
  const teller = new InstancedBufferGeometry(), asili = new NodeMaterial(), sira: number[] = [];
  for (let i = 0; i < K - 1; i++) sira.push(2 * i, 2 * i + 1, 2 * i + 3, 2 * i, 2 * i + 3, 2 * i + 2);
  teller.setAttribute('position', new BufferAttribute(new Float32Array(K * 6), 3)); teller.setIndex(sira); teller.instanceCount = tel_.tel;
  asili.fog = false; asili.lights = false; asili.side = DoubleSide;
  asili.positionNode = (Fn(() => {
    const j = vertexIndex.div(uint(2)).toVar(), yan = float(vertexIndex.mod(uint(2))).mul(2).sub(1).toVar(), taban = instanceIndex.mul(uint(K)).toVar();
    const soz = (k: any, w: number): any => veri.element(taban.add(k).mul(uint(3)).add(uint(w)));
    const nokta = (k: any): any => { const a = soz(k, 0).toVar(), b = soz(k, 1).toVar(); return vec3(float(a.bitAnd(uint(65535))), float(a.shiftRight(uint(16))), float(b.bitAnd(uint(65535)))).div(65535).mul(vec3(...tel_.boy as [number, number, number])).add(vec3(...tel_.kose as [number, number, number])); };
    const p = nokta(j).toVar(), t = normalize(nokta(min(j.add(uint(1)), uint(K - 1))).sub(nokta(select(j.greaterThan(uint(0)), j.sub(uint(1)), uint(0))))).toVar();
    const b = soz(j, 1).toVar(), c = soz(j, 2).toVar(), sekiz = (w: any, n: number): any => float(w.shiftRight(uint(n)).bitAnd(uint(255))).div(255);
    const o = vec2(sekiz(c, 0), sekiz(c, 8)).mul(2).sub(1).toVar(), oz = float(1).sub(abs(o.x)).sub(abs(o.y)).toVar(), kat = max(oz.negate(), 0).toVar();
    dik.assign(normalize(vec3(o.x.sub(select(o.x.greaterThanEqual(0), kat, kat.negate())), o.y.sub(select(o.y.greaterThanEqual(0), kat, kat.negate())), oz)));
    yon.assign(t);
    const v = cameraPosition.sub(p).toVar(), uzak = length(v).toVar(), en = sekiz(c, 16).mul(tel_.en).mul(kalin).toVar(), cizilen = max(en, uzak.mul(piksel)).toVar();
    v.divAssign(uzak);
    halat.assign(smoothstep(0.0005, 0.0011, sekiz(c, 16).mul(tel_.en)));  // a whole wet lock, no single hair
    ek.assign(vec4(en.div(cizilen), sekiz(b, 16), sekiz(b, 24), yan));
    // what lies on the ground is brought a little nearer along the look, so that the browser's coarser mud does not swallow it
    return p.add(normalize(cross(t, v)).mul(yan.mul(cizilen).mul(0.5))).add(v.mul(sekiz(c, 24).mul(clamp(float(0.0028).div(max(v.z, 0.12)), 0, 0.02))));
  }) as any)();
  asili.fragmentNode = Fn(() => {
    If(ek.x.lessThan(fract(gurultu(kare).add(ek.z.mul(157.31)))), () => { Discard(); });  // each strand by a throw of its own: many thin ones hide what lies behind
    const p = positionWorld, t = normalize(yon).toVar(), v = normalize(cameraPosition.sub(p)), n = normalize(normalize(dik).add(normalize(cross(t, v)).mul(ek.w.mul(mix(float(0.45), float(1.5), halat))))).toVar();
    // a wet lock is still made of hairs: each lies a little otherwise and glints at its own place, so that the light on it falls into fine lines
    const lif = fract(sin(floor(ek.w.mul(0.5).add(0.5).mul(8.99)).mul(12.9898).add(floor(ek.z.mul(255.5)).mul(78.233))).mul(43758.5453)).toVar();
    return isik.tel(p, t, n, ek.y.mul(mix(float(1), lif.mul(0.75).add(0.45), halat)), mix(ek.z.sub(0.5).mul(TELTEK), lif.sub(0.5).mul(0.24).add(ek.z.sub(0.5).mul(0.05)), halat), float(ISLAK).mul(mix(ek.y, ek.y.mul(0.5).add(0.5).mul(HALATTA), halat)), normalize(mix(normalize(dik), n, halat)));
  })();
  const serit = new Mesh(teller, asili);
  serit.frustumCulled = false; serit.name = 'sac_teli';
  const orta = new Vector3(tel_.kose[0] + tel_.boy[0] * 0.62, tel_.kose[1] + tel_.boy[1] * 0.6, 0.05);
  /** Before a picture: how large its points are, and how many strands are worth drawing from there. */
  const bak = (kamera: PerspectiveCamera, yukseklik: number): void => {
    piksel.value = 1.15 * 2 * Math.tan(kamera.fov * Math.PI / 360) / yukseklik;
    const uzak = orta.distanceTo(new Vector3().setFromMatrixPosition(kamera.matrixWorld)), pay = Math.min(1, Math.max(1.5 / uzak, 0.12));
    teller.instanceCount = Math.ceil(tel_.tel * pay); kalin.value = pay ** -0.8;
  };
  return { nesneler: [deri, serit], kare, bak };
}
