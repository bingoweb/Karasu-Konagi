// Things that stand about more than once: few triangles far off, more near by, each kind drawn in one go. Their skins were baked by Blender out of its own materials.
import {
  AddEquation, BufferAttribute, ClampToEdgeWrapping, CustomBlending, DoubleSide, FrontSide, Frustum, InstancedBufferAttribute, InstancedBufferGeometry, Matrix4, Mesh, MirroredRepeatWrapping, NodeMaterial, OneFactor, OneMinusSrcAlphaFactor, RepeatWrapping, Vector3, ZeroFactor, type OrthographicCamera, type PerspectiveCamera, type Scene, type Texture,
} from 'three/webgpu';
import { kesik } from '../goruntu/kesik.ts';
import { abs, atan, attribute, cameraPosition, clamp, cos, cross, dFdx, dFdy, Discard, dot, exp, float, floor, Fn, fract, If, int, interleavedGradientNoise, inverseSqrt, length, max, min, mix, mod, normalize, positionWorld, pow, reflect, screenCoordinate, select, sin, smoothstep, sqrt, step, texture, uniform, varying, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import { LEVHANIN, levhaAgi, levhaMalzemesi } from './agac.ts';
import { suyunAynasi } from './isik.ts';
import { foto, hamResim, hamdan } from './resim.ts';
import { KOK, ikili, json } from './kok.ts';
import { ayar, sayi } from '../goruntu/deneme.ts';

const KABIN = sayi('kabin', 5);  // how much stronger the roof lamp is than it was baked
const SAPI = sayi('sapi', 0.62);  // half of a stalk's least width, in points of the picture
const SAPTA = sayi('sapta', 0.25);
const BUGU = sayi('bugu', 0.40);  // how much breath is left on a side pane where the water has run
const SISLI = sayi('sisli', 1.38);  // and how much where it has not, both against what the old car's glass was baked with
const TAVAN = [0.00023, -12.2627, 0.8246] as const;  // the little lamp in the car's roof (kiyi.py, roof_lamp)

export interface Kayit { kose: [number, number, number]; boy: [number, number, number]; duzeyler: { nokta: number; ucgen: number; yer: number; kisa: boolean; hata: number }[] }
/** How a kind looks: as Blender has baked it, in one colour, as a leaf of the scan, as reed, as a pane or as dead bracken; or as the glass that burns; whether a lamp that never moves lights it, or how it glows by itself; how it mirrors; whether it is to be seen from behind as well; whether the wind moves it;
 *  by how many points of the picture its shape may be wrong; whether parts of it are bare metal; whether it is the lantern itself; whether the scan's relief is only noise on it; whether it drips when he looks back; whose skin it wears; whether the draught of the stone mouth draws it in; whether it reaches into the passage behind that mouth;
 *  kadar: farther from the eye than so many metres its picture stands there instead (agac.ts); kabuk, gecis: the bark or the twigs its tree shares with others of its kind, and between which heights the scan of its foot goes over into that bark. */
const DERIDE = 0.25, DERIN_ = sayi('derin', 0.9);  // the leather's picture covers so many metres; how strongly its grain leans
const DAMARDA = 0.5, DAMARIN = sayi('damarin', 0.55);  // the sheet of the wood's grain is so many metres wide; how much of its relief is seen
const BEZDE = sayi('bezde', 1.55);  // how pale the shrouds have stayed
const IPLIKTE = sayi('iplikte', 0.9);  // how high the shrouds' threads stand
const YOSUNTAS = sayi('yosuntas', 1.7), YOSUNDA = sayi('yosunda', 1.4), TASTA = 1.6, TASIN = sayi('tasin', 0.8);  // over how many metres the granite's skin repeats, and how steep its grain stands
const MIP = sayi('mip', -0.7);  // the skins are read so much finer than one point of the picture asks for
const NEM = sayi('nem', 0.80);  // how soaked the shoes are when he comes; 1 when they have turned to him
/** egik: how much of the sheen a smooth thing would show from the side is left on this rough one, whose slopes lean to the eye. */
/** levha: how many points across the sheet is out of which a twig is cut; gecir: how much of the light goes through it. */
/** From the cord to the mouth (shares of the neck's height), how thick the tied neck is (m; nought or less: hair or cord, drawn in by so much), and 1e-9 for the cloth that ends inside the other. */
export type Burulur = [number, number, number, number?];
export interface Bicim { /** a coffin's box or its lid, whose baked skin is too coarse from near: scanned boards are laid on it, each on one of its own (tahta_*.bin) */ tahtali?: 'govde' | 'kapak'; /** what may stand on it, how much of the sky and the colour is left there */ ustunde?: (p: any, duz: any) => any; /** a baked stone whose own skin is too coarse from near: over how many metres the granite's fine skin and, where it is green, the moss's repeat on it */ yosunlu?: [number, number]; /** each of its points has four numbers of its own (e_*_orta.bin), and by them it is moved so far */ kipirdar?: () => any; /** broken crystal: every face of it is flat, though its corners are shared */ kesik?: boolean; /** in a lamp's shadow never finer than this level */ golgede?: number; /** not drawn where it is smaller than so many points (0.7) */ enaz?: number; /** loose grains: in each one's sheet place stand its own paleness and how deep in the heap it lies */ taneli?: boolean; /** how much of its skin's own hue wet cloth keeps, where that skin is linen already */ kendirengi?: any; /** the family in whose sheet of pictures it is found, for when it stands far off */ kart?: string; /** its cloth is matt: never smoother than this */ kuru?: any; /** strands of hair: they shine only where their photograph does, and so much */ telli?: number; /** the cloth's own hue, laid on after the lake has greyed it */ boyasi?: [number, number, number]; /** seen close: over so much of the turn away from it a lantern's light dies */ soner?: number; /** between these heights (shares of the neck's) the cloth is wrung when the head turns, and how thick the wrung neck is (m) */ burulur?: Burulur; /** its baked relief is drawn so many times as deep, and its rim is lit through by the fog behind it */ derin?: any; /** an open eye in its cloth, in its own frame: middle and radius; it is wet and keeps its own colours */ goz?: [number, number, number, number]; /** it hangs from a branch: a rag, a plait of hair or a bonnet */ asili?: 'bez' | 'sac' | 'baslik'; /** a hanging hollow: how far under the root its middle lies, how far to the mouth's side */ kovuk?: [number, number]; /** woven cloth: so many metres of it lie in the weave's picture */ dokuma?: number; levha?: number; gecir?: number; ardi?: any; sarar?: number; /** how far its creases give way to the mesh's own rounding */ duzgun?: any; /** washed linen: how far the dark that was baked into its folds is lifted, and how dull its threads are */ solgun?: any; olu?: boolean; egik?: number; tur?: 'pismis' | 'ot' | 'duz' | 'yaprak' | 'kamis' | 'cam' | 'egrelti' | 'yanan' | 'bitki' | 'govde' | 'igne'; resim?: string; isik?: boolean; parlar?: [number, number, number]; renk?: [number, number, number]; puruz?: number; f0?: number; cift?: boolean; yerde?: boolean; esner?: number; esik?: number; alevde?: boolean; golgesiz?: boolean; metal?: boolean; kendi?: boolean; islanir?: boolean; deri?: [number, number, number]; yumusak?: boolean; gibi?: string; akar?: boolean; icerde?: boolean; sulu?: boolean; nemli?: number; islak?: number; canli?: [number, number, number]; ezilir?: boolean; sunger?: boolean; ince?: boolean; damar?: boolean; ayakta?: number; yuz?: boolean; damlali?: boolean; kulp?: number; ton?: [number, number, number]; duzle?: number; kadar?: number; kabuk?: string; gecis?: [number, number] }
export type Gecis = string;  // 'goz', 'ayna'; every other one is a lamp's: golge the headlight's, ay the moon's, fener and fenerB the lanterns'

interface Liste { mesh: Mesh; satir: InstancedBufferAttribute[]; /** what they hold */ dizi: Float32Array[]; /** what stands in it, as one number: only what has changed goes to the card */ imza: number; yeniImza: number; sayi: number; yakini: number }
/** Those of a kind that lie within a few metres of each other: from `bas` to before `son`, within `r` round their middle; `buyuk`: the largest one's radius, endless where nothing is gained by asking. */
export interface Kume { bas: number; son: number; x: number; y: number; z: number; r: number; buyuk: number }
const KUME = 2.5;
/** kure: middle and radius of each; hucre: the cell each lies in, the same ones side by side. */
export const kumele = (kure: Float32Array, hucre: readonly number[]): Kume[] => {
  const out: Kume[] = [];
  for (let bas = 0; bas < hucre.length;) {
    let son = bas; while (son < hucre.length && hucre[son] === hucre[bas]) son++;
    const alt = [Infinity, Infinity, Infinity], ust = [-Infinity, -Infinity, -Infinity]; for (let j = bas; j < son; j++) for (let k = 0; k < 3; k++) { alt[k] = Math.min(alt[k]!, kure[4 * j + k]!); ust[k] = Math.max(ust[k]!, kure[4 * j + k]!); }
    const [x, y, z] = alt.map((a, k) => (a + ust[k]!) / 2) as [number, number, number]; let r = 0, buyuk = 0; for (let j = bas; j < son; j++) { const q = kure[4 * j + 3]!; r = Math.max(r, Math.hypot(kure[4 * j]! - x, kure[4 * j + 1]! - y, kure[4 * j + 2]! - z) + q); buyuk = Math.max(buyuk, q); }
    out.push({ bas, son, x, y, z, r, buyuk }); bas = son;
  }
  return out;
};
interface Takim { ad: string; bicim: Bicim; kayit: Kayit; yerler: Float32Array; hal: Uint8Array; ters: boolean; kac: number; kure: Float32Array; kumeler: Kume[]; listeler: Map<string, Liste[]>; geo: { yer: BufferAttribute; uv: BufferAttribute; idx: BufferAttribute; orta?: BufferAttribute }[]; malzeme: NodeMaterial; golgesi: NodeMaterial; /** which picture of its family's sheet is its own */ hangi?: number; /** which of them may stand as pictures */ esit?: Uint8Array }
interface Kart { olcu: { en: number; boy: number; yan: number; turler: { ad: string; r: number; z0: number; z1: number }[] }; malzeme: NodeMaterial; /** from how many metres on the picture stands there */ kacta: any; /** how many metres one point of it covers */ ince: number; simdi?: Liste }
const KARTTA = 0.8;  // a picture takes the thing's place where one point of the screen covers so much of one of its own

// the stone mouth as a drain (kiyi.py, AGIZ): the middle of its opening, the way into it, the draught (twice the metres a second at one metre), and from how near he sees it go in, for how long
const AGIZ = { orta: [9.51, -1.54], ice: [0.97437, 0.22495], cek: 0.10, yakin: 0.35, sure: 7 } as const;
/** A floating leaf on its way there: along the straight line as water runs to a drain, then into the dark. o: its leaf's middle, where on its way it began, how long the way lasts. */
const akan = (q: any, zaman: any): any => {
  const o = attribute('orta', 'vec4') as any, t = fract(zaman.div(o.w).add(o.z)).mul(o.w), M = vec2(...AGIZ.orta), d = o.xy.sub(M), r0 = length(d), r = sqrt(max(r0.mul(r0).sub(t.mul(AGIZ.cek)), AGIZ.yakin ** 2)), u = clamp(t.sub(o.w.sub(AGIZ.sure)).div(AGIZ.sure), 0, 1);
  const yeri = M.add(d.div(r0).mul(r).mul(float(1).sub(u))).add(vec2(...AGIZ.ice).mul(u.mul(1.5))), boy = smoothstep(0, 1.2, t).mul(float(1).sub(smoothstep(o.w.sub(1), o.w, t)));  // it comes up at one end of its way and is gone at the other
  const don = t.mul(fract(o.z.mul(17.3)).sub(0.5).mul(0.16)), c = cos(don), s = sin(don), y = q.xy.sub(o.xy).mul(boy);
  return vec3(yeri.x.add(y.x.mul(c)).sub(y.y.mul(s)), yeri.y.add(y.x.mul(s)).add(y.y.mul(c)), q.z.add(0.0015));
};

/** What stands in the grass and presses it down: x, y and how far round it; and the one who turns the head: x, y, by how much. */
const EZEN = 3, GOZDE = ayar('gozde', 2.9);
/** One of the dead, wrapped up: it breathes once in seven seconds, hardly to be seen, sways as one sleeps standing, and may turn its head on the tied neck (boyun: the neck's middle, metres in its own frame). */
const canlan = (q: any, i: any[], [nx, ny, nz]: [number, number, number], zaman: any, donen: any, burulur?: Burulur) => {
  const [d0, d1] = burulur ?? [0.965, 1.045];
  const evre = fract(i[0].w.mul(3.17).add(i[1].w.mul(1.93))), n = max(sin(zaman.div(7).add(evre).mul(2 * Math.PI)), -0.35).add(0.35).div(1.35), h = q.z.div(nz);
  const gogus = smoothstep(0.62, 0.80, h).mul(smoothstep(0.99, 0.88, h)), dis = q.xy.div(max(length(q.xy), 0.05)), omuz = smoothstep(0.78, 0.97, h);
  const sal = sin(zaman.mul(0.41).add(evre.mul(6.3))).mul(0.6).add(sin(zaman.mul(0.93).add(evre.mul(11))).mul(0.4)).mul(h.mul(h)), t = vec3(q.xy.add(dis.mul(gogus.mul(n).mul(0.011))).add(vec2(sal.mul(0.012), sal.mul(0.005))), q.z.add(omuz.mul(n).mul(0.006)));
  // the head goes round last and furthest, the tied cloth of the neck a little with it
  const o = vec2(i[0].w, i[1].w).sub(donen.xy), don = select(dot(o, o).lessThan(0.09), donen.z, float(0)), aci = burulur ? (burulur[2] > 0 ? don.mul(rampa(h.sub(d0).div(d1 - d0))) : float(0)) : don.mul(smoothstep(d0, d1, h)), c = cos(aci), s = sin(aci), r = t.xy.sub(vec2(nx, ny)), x = vec2(r.x.mul(c).sub(r.y.mul(s)), r.x.mul(s).add(r.y.mul(c)));
  if (!burulur) return { q: vec4(x.add(vec2(nx, ny)), t.z, 1), c, s };
  const yuk = h.sub(d0).div(d1 - d0), R = max(length(x), 0.02);
  if (burulur[2] <= 0) return { q: vec4(x.mul(float(1).add(smoothstep(-0.45, -0.05, yuk).mul(burulur[2]).div(R))).add(vec2(nx, ny)), t.z, 1), c, s };  // hair and cord only follow the cloth inwards
  const R2 = mix(R, boynu(yuk).add(burulur[2] - (burulur[3] ?? 0)).sub(burulur[3] ? smoothstep(0, 0.06, yuk).mul(0.012) : float(0)), sikilir(yuk, don)).add(burgu(atan(x.y, x.x), yuk, don)), y = x.mul(R2.div(R));
  return { q: vec4(y.add(vec2(nx, ny)), t.z, 1), c, s, burgu: vec4(y, yuk, don) };
};

const BURGUDA = ayar('burgu', 0.55);  // how far the wrung folds go round with the head: the threads go all the way, the folds across them less
/** Where the folds are, and only as far as the head is turned. */
const rampa = (t: any): any => clamp(t, 0, 1).mul(float(2).sub(clamp(t, 0, 1)));  // held fast by the cord, the cloth turns at once above it
const boynu = (t: any): any => smoothstep(0, 0.60, t).mul(0.026).add(smoothstep(0, -0.60, t).mul(0.045));  // how much wider than at the cord the drawn-in cloth is, above and below it (m)
const burguda = (t: any, don: any): any => smoothstep(-0.25, 0.02, t).mul(smoothstep(1.30, 0.80, t)).mul(smoothstep(0.35, 1.7, abs(don)));
const sikilir = (t: any, don: any): any => smoothstep(-0.65, -0.05, t).mul(max(smoothstep(0.55, 0.05, t), smoothstep(1.30, 0.80, t).mul(smoothstep(0.35, 1.7, abs(don))).mul(0.94)));  // the cord ties it always, the turn wrings it higher up
/** Cloth wrung between the cord and the chin: few folds, no two alike, running up slantwise, the neck drawn in between them. `ps` = angle round the neck, `t` = 0 at the cord, 1 where the head begins, `don` = how far the head is turned. Metres. */
const burgu = (ps: any, t: any, don: any): any => {
  const a = ps.sub(don.mul(rampa(t)).mul(BURGUDA)), b = a.add(sin(a.mul(2).add(1.3)).mul(0.30)).add(sin(a.mul(3).add(4.0)).mul(0.20)), k = sqrt(cos(b.mul(3.5)).pow2().add(0.035)), k2 = sqrt(cos(b.mul(6.5).add(t.mul(1.7))).pow2().add(0.05));
  return k.mul(sin(a.add(2.1)).mul(0.30).add(0.70)).mul(0.0125).add(k2.mul(0.0030)).sub(0.0075).sub(sin(clamp(t, 0, 1).mul(Math.PI)).mul(0.0070)).mul(smoothstep(0, 0.30, t).mul(0.5).add(0.5)).mul(burguda(t, don));
};
/** By this way one comes to the wish tree: leaning so were the things on it hung, against the wind. */
const GELIS = [0.27103, -0.96257] as const;
/** What hangs from a branch by one end: each swings in its own time, a wave running down it, and all are drawn toward whoever comes, and after him when he has gone by. A bonnet turns on its thread until its mouth looks at him.
 *  `orta` holds the root and one number (dilek_paket.mjs): a rag's dye, how far the plait is turned, which way the mouth looked. */
const asilan = (q: any, ne: 'bez' | 'sac' | 'baslik', zaman: any, gozu: any) => {
  const o = attribute('orta', 'vec4') as any, evre = fract(sin(o.x.mul(12.9898).add(o.y.mul(78.233))).mul(43758.5453)).mul(6.283), d = gozu.xy.sub(o.xy).add(vec2(1e-3, 0)), u = d.div(length(d)), yakin = smoothstep(0.05, 0.7, length(d));
  const c = ne === 'baslik' ? dot(u, vec2(cos(o.w), sin(o.w))) : float(1), s = ne === 'baslik' ? cos(o.w).mul(u.y).sub(sin(o.w).mul(u.x)) : float(0), r = q.xy.sub(o.xy), h = max(o.z.sub(q.z), 0), bez = ne === 'bez' ? 1 : 0.45;
  const ileri = sin(zaman.mul(1.9).sub(evre).sub(h.mul(1.7))).mul(0.040).add(sin(zaman.mul(4.7).sub(evre.mul(2.3)).sub(h.mul(5))).mul(ne === 'bez' ? 0.022 : 0)), yana = sin(zaman.mul(1.3).add(evre.mul(1.7)).sub(h.mul(1.2))).mul(0.045);
  const egim = u.mul(yakin).sub(vec2(...GELIS)).mul(0.17).add(u.mul(ileri)).add(vec2(u.y.negate(), u.x).mul(yana)).mul(bez), git = egim.mul(h.mul(h).div(h.add(0.08)));
  return { p: vec3(o.xy.add(vec2(r.x.mul(c).sub(r.y.mul(s)), r.x.mul(s).add(r.y.mul(c)))).add(git), q.z.add(dot(git, git).div(max(h, 0.05).mul(2)))), don: { c, s }, pisik: ne === 'sac' ? { c: cos(o.w), s: sin(o.w) } : { c: u.y.negate(), s: u.x }, w: o.w };
};

/** Where a point of the mesh lies in the world, by the three rows of its place. */
const yerlestir = (k: Kayit, b: Bicim, zaman: any, nokta: any, ezen: any[], donen: any, gozu: any): { y: any; i: any[]; p: any; don?: { c: any; s: any }; pisik?: { c: any; s: any; burgu?: any }; w?: any } => {
  const y = attribute('yer', 'vec4') as any, i = [attribute('i0', 'vec4'), attribute('i1', 'vec4'), attribute('i2', 'vec4')] as any[];
  const q = vec4(y.xyz.mul(vec3(...k.boy)).add(vec3(...k.kose)), 1);
  if (b.asili) return { y, i, ...asilan(q, b.asili, zaman, gozu) };
  if (b.canli) { const C = canlan(q, i, b.canli, zaman, donen, b.burulur); return { y, i, p: vec3(dot(i[0], C.q), dot(i[1], C.q), dot(i[2], C.q)), don: C, pisik: C }; }
  let p: any = vec3(dot(i[0], q), dot(i[1], q), dot(i[2], q));
  if (b.ezilir) for (const e of ezen) {  // the blades lie down round the foot, pointing away from it
    const o = p.xy.sub(e.xy), d = length(o), w = smoothstep(e.z, e.z.mul(0.45), d).mul(step(0.01, e.z)), yuk = p.z.sub(i[2].w);
    p = vec3(p.xy.add(o.div(max(d, 0.02)).mul(w.mul(yuk).mul(0.55))), i[2].w.add(yuk.mul(float(1).sub(w.mul(0.88)))));
  }
  if (b.akar) return { y, i, p: akan(p, zaman) };
  if (b.kipirdar) return { y, i, p: p.add(b.kipirdar()) };
  if (!b.esner) return { y, i, p };
  // the air that carries the fog leans on whatever is tall and thin: slowly, each a little later than its neighbour, and the higher up the further
  const evre = i[0].w.mul(0.9).add(i[1].w.mul(0.5)), h = max(q.z, 0).div(2.5), kac = h.mul(h).mul(b.esner);
  const sal = sin(zaman.mul(1.35).sub(evre)).mul(0.6).add(sin(zaman.mul(3.1).sub(evre.mul(2.3))).mul(0.25)).add(sin(zaman.mul(0.37).add(evre.mul(0.4))).mul(0.7));
  const yer = p.add(vec3(0.85, 0.35, 0).mul(sal.mul(kac)));
  if (b.tur !== 'kamis') return { y, i, p: yer };
  // a line thinner than a point of the picture breaks into dashes and is lost: a stalk is never drawn thinner than that
  const w = y.w.mul(65535), hi = floor(w.div(256)), e = vec2(w.sub(hi.mul(256)), hi).div(255).mul(2).sub(1), z = float(1).sub(abs(e.x)).sub(abs(e.y)), t = clamp(z.negate(), 0, 1), d = vec3(e.x.sub(select(e.x.greaterThanEqual(0), t, t.negate())), e.y.sub(select(e.y.greaterThanEqual(0), t, t.negate())), z);
  const yon = normalize(vec3(dot(i[0].xyz, d), dot(i[1].xyz, d), dot(i[2].xyz, d))), eksik = max(nokta.mul(length(cameraPosition.sub(yer))).mul(SAPI).sub(0.0016), 0).mul(1.25);
  return { y, i, p: yer.add(yon.mul(select((attribute('uv', 'vec2') as any).y.lessThan(0.25), eksik, float(0)))) };
};

/** arada: how much fog lies between two places. */
export async function esyaKur(isik: any, bicimler: Record<string, Bicim>, arada: ((a: Vector3, x: number, y: number, z: number) => number) | null = null, gol = -9, v = KOK, onde?: { goz: Scene; ayna?: Scene } | false) {
  const cikti: (isigi: any) => any = isik.cikti ?? ((x) => x);  // onde: where panes of glass are drawn, if not among the things
  const [dizin, yerler, isiklar] = await Promise.all([json(`${v}esya.json`) as Promise<Record<string, Kayit>>, json(`${v}yerler.json`) as Promise<Record<string, number[][]>>, json(`${v}isiklar.json`) as Promise<Record<string, number>>]);
  const takimlar: Takim[] = [], zaman = uniform(0), kare = uniform(0), duran = uniform(1), islak = uniform(0);  // duran: how bright the lamps that never move burn now; islak: whether the shoes drip
  const ezen = Array.from({ length: EZEN }, () => uniform(new Vector3())), donen = uniform(new Vector3(1e6, 0, 0)), gozu = uniform(new Vector3());  // gozu: where his eyes are, also while a lamp looks
  const nokta = uniform(0);  // how many metres a point of the picture covers, a metre away
  const kamisResim = async (): Promise<Texture> => {
    const t = await hamResim(`${v}kamis_resim.bin`, 512, 512, 4, true);
    t.wrapS = t.wrapT = MirroredRepeatWrapping; t.anisotropy = 8;
    return t;
  };
  let kamislar: Promise<Texture> | undefined;
  const damla_ = await hamResim(`${v}damla.bin`, 1024, 1024, 1, false);
  damla_.wrapS = damla_.wrapT = RepeatWrapping; damla_.anisotropy = 8;
  const damlalar = texture(damla_);
  // who looks out of the water in a shoe (yuz.ts); and when that water began to tremble
  const yuz = { yer: uniform(new Vector3(0, 0, 9)), sag: uniform(new Vector3(1, 0, 0)), alt: uniform(new Vector3(0, 1, 0)), acik: uniform(0), parlak: uniform(0), titre: uniform(-99) }, yuzOku = Object.values(bicimler).some((b) => b.yuz) ? texture(await foto(`${v}yuz.jpg`, true, false)) : null;
  // the fine skin of weathered granite (tas_ince.py): what a skin baked at two millimetres a point leaves out
  const kendi = (olur: boolean, ad: string, boy: number, yoksa: number[]): Promise<Texture> | Texture => (olur ? hamResim(v + ad, boy, boy, 1, false) : hamdan(new Uint8Array(yoksa), 1, 1, 1, false));
  const tasDoku = await kendi(Object.values(bicimler).some((b) => b.ince || b.yosunlu), 'tas_ince.bin', 2048, [128, 128, 147, 60]);
  tasDoku.wrapS = tasDoku.wrapT = RepeatWrapping; tasDoku.anisotropy = 4;
  const tasOku = texture(tasDoku);
  // moss from near by (yosun_ince.py)
  const yosunDoku = await kendi(Object.values(bicimler).some((b) => b.yosunlu), 'yosun_ince.bin', 1024, [128, 128, 147, 128]);
  yosunDoku.wrapS = yosunDoku.wrapT = MirroredRepeatWrapping; yosunDoku.anisotropy = 4;
  const yosunOku = texture(yosunDoku);
  // the threads of a real plain weave (kumas_ince.py), for the shrouds
  const bezDoku = Object.values(bicimler).some((b) => b.dokuma) ? await hamResim(`${KOK}kumas_ince.bin`, 1024, 1024, 1, false) : hamdan(new Uint8Array([128, 128, 147, 128]), 1, 1, 1, false);
  bezDoku.wrapS = bezDoku.wrapT = MirroredRepeatWrapping; bezDoku.anisotropy = 4;
  const bezOku = texture(bezDoku);
  // a real old leather's grain, creases and worn places, 25 cm of it (deri_ince.py)
  const deriDoku = await kendi(Object.values(bicimler).some((b) => b.deri), 'deri_ince.bin', 1024, [128, 128, 147, 128]);
  deriDoku.wrapS = deriDoku.wrapT = MirroredRepeatWrapping; deriDoku.anisotropy = 8;
  const deriOku = texture(deriDoku);
  // the finest grain of the rotten trunk, half a millimetre a point, wound round its own bent axis as its baked skin is (odun_ince.py, kutuk_giydir.py)
  const damarli = Object.values(bicimler).some((b) => b.damar), odunDoku = await kendi(damarli || Object.values(bicimler).some((b) => b.ayakta), 'odun_ince.bin', 1024, [128, 128, 147, 0]);
  // boards for the coffins (tahta.py)
  const tahtalar = await Promise.all([[96, 78, 66, 200], [128, 128, 255, 255]].map((y, q) => (Object.values(bicimler).some((b) => b.tahtali) ? hamResim(v + ['tahta_renk.bin', 'tahta_bicim.bin'][q]!, 2048, 2048, 1, false) : hamdan(new Uint8Array(y), 1, 1, 1, false))));
  for (const q of tahtalar) { q.wrapS = RepeatWrapping; q.wrapT = ClampToEdgeWrapping; q.anisotropy = 8; }
  const [tahtaRenk, tahtaBicim] = tahtalar.map((q) => texture(q)) as [any, any], TAHTAREF = ayar('tahtaref', 0.05), TAHTATON = ayar('tahtaton', 0.72), TAHTAGRI = ayar('tahtagri', 0.85), TAHTADERIN = sayi('tahtaderin', 0.9);
  odunDoku.wrapS = odunDoku.wrapT = MirroredRepeatWrapping; odunDoku.anisotropy = 8;
  const odunOku = texture(odunDoku), eksen = damarli ? await json(`${v}damar.json`) as { orta: number; yari: number; y: number[]; z: number[]; r: number[] } : null;
  const resimler = new Map<string, Promise<Texture>>();  // photographs that several kinds of plant share
  const bir = (ad: string, renk: boolean): Promise<Texture> => { let t = resimler.get(ad); if (!t) resimler.set(ad, t = foto(`${v}e_${ad}.jpg`, renk, false)); return t; };
  const ortak = (ad: string): Promise<Texture> => bir(ad, true);
  /** A square sheet of four numbers a point that several kinds share. */
  const kare_ = (ad: string, on: string, boy: number, renk: boolean): Promise<Texture> => { const kim = `${on}_${ad}`; let t = resimler.get(kim); if (!t) resimler.set(kim, t = hamResim(`${v}${kim}.bin`, boy, boy, 1, renk).then((x) => { x.wrapS = x.wrapT = RepeatWrapping; x.anisotropy = 8; return x; })); return t; };
  const taneli = (k: any): any => interleavedGradientNoise(screenCoordinate.xy.add(k.mul(5.588238))), tekil = (): any => varying(fract(sin((attribute('i0', 'vec4') as any).w.mul(12.9898).add((attribute('i1', 'vec4') as any).w.mul(78.233))).mul(43758.5453)));  // tekil: which of its kind it is, reckoned where it is the same for all of it
  /** A dead fern's rust as egrelti.py has it: rotted black, rust, straw, by a noise (u.x) and by which fern it is; u.y: how open its place in the plant lies. */
  const egreltiBoya = (b: Bicim, P: any, n: any, u: any, yer: any): any => {
    const t = u.x.add(tekil().mul(0.36)).sub(0.18), renk = mix(mix(vec3(0.018, 0.011, 0.007), vec3(0.066, 0.036, 0.018), clamp(t.sub(0.28).div(0.24), 0, 1)), vec3(0.15, 0.105, 0.060), clamp(t.sub(0.52).div(0.26), 0, 1)).toVar();
    // at the foot, where its stalks have stood in the wet litter, it is black and little of the sky comes down to it
    const dipte = b.ardi ? smoothstep(0.0, 0.42, P.z.sub(yer.z)).toVar() : float(1);
    if (b.ardi) renk.assign(mix(renk, vec3(dot(renk, vec3(0.3, 0.6, 0.1))), 0.2).mul(mix(float(0.16), float(1), dipte)));
    return isik.boya({ p: P, n, duz: n, renk, puruz: float(0.72), f0: vec3(0.02), gok: u.y.mul(0.75).add(0.1).mul(mix(float(0.35), float(1), dipte)), gecir: 0.32, ardi: b.ardi ? u.y.mul(1.1).add(0.08).mul(b.ardi) : undefined });
  };
  const igneBoya = (b: Bicim, P: any, n: any, duz: any, c: any, puruz: any, f0: any = vec3(0.03)): any => isik.boya({ p: P, n, duz, renk: c.mul(vec3(...(b.ton ?? [1, 1, 1]))), puruz, f0, gok: float(0.7), gecir: b.gecir ?? 0.30, egik: float(0.4), ardi: b.ardi, sarar: b.sarar });
  /** What stands farther off than a few metres is a picture of itself (araclar/orman/kart_cek.ts): one sheet and one mesh for a whole family. */
  const kartlar = new Map(await Promise.all([...new Set(Object.entries(bicimler).flatMap(([ad, b]) => (b.kart && yerler[ad] ? [b.kart] : [])))].map(async (aile): Promise<[string, Kart]> => {
    const o = await json<Kart['olcu']>(`${v}kart_${aile}.json`), b = Object.values(bicimler).find((x) => x.kart === aile)!, kacta = uniform(0), kat = o.yan * o.turler.length;
    const [A, B] = await Promise.all([hamResim(`${v}kart_${aile}_a.bin`, o.en, o.boy, kat, b.tur !== 'egrelti', true), hamResim(`${v}kart_${aile}_b.bin`, o.en, o.boy, kat, false, true)]);
    for (const t of [A, B]) { t.wrapS = t.wrapT = ClampToEdgeWrapping; t.anisotropy = 2; }
    const malzeme = levhaMalzemesi({
      yan: o.yan, boy: o.boy, A: texture(A), B: texture(B), kare, cikti, gurultu: taneli, gizli: () => float(0).greaterThan(1), gorunur: (_, ayak) => smoothstep(kacta.sub(2), kacta.sub(0.4), ayak),
      boya: ({ P, n, a, yer }) => (b.tur === 'egrelti' ? egreltiBoya(b, P, n, a.xy, yer) : igneBoya(b, P, n, n, a.xyz.mul(mix(float(0.55), float(0.85), tekil())), float(0.75))),
    });
    return [aile, { olcu: o, malzeme, kacta, ince: o.turler.reduce((t, x) => t + 2 * x.r / o.en, 0) / o.turler.length, }];
  })));
  await Promise.all(Object.entries(yerler).filter(([ad]) => dizin[ad] && bicimler[ad]).map(async ([ad, hepsi]) => {
    const k = dizin[ad]!, b = bicimler[ad]!, ham = await ikili(`${v}e_${ad}.bin`);
    const dokular: Texture[] = b.tur === 'duz' || b.tur === 'egrelti' || b.tur === 'yanan' ? [] : b.tur === 'govde' ? await Promise.all([kare_(ad.replace('_govde', ''), 'govde', 2048, true), kare_(`${ad.replace('_govde', '')}_b`, 'govde', 1024, false), kare_(b.kabuk!, 'kabuk', 1024, true), kare_(`${b.kabuk!}_b`, 'kabuk', 1024, false)]) : b.tur === 'igne' ? await Promise.all([kare_(b.kabuk!, 'dal', b.levha ?? 2048, true), kare_(`${b.kabuk!}_b`, 'dal', (b.levha ?? 2048) / 2, false)]) : b.tur === 'kamis' ? [await (kamislar ??= kamisResim())] : b.tur === 'ot' ? [await foto(`${v}e_${ad}_renk.jpg`, true, false)] : b.tur === 'bitki' ? [await ortak(b.resim!)] : await Promise.all([bir(`${b.gibi ?? ad}_renk`, true), bir(`${b.gibi ?? ad}_bicim`, false), bir(`${b.gibi ?? ad}_mat`, false), ...(b.isik && isiklar[ad] ? [bir(`${ad}_isik`, true)] : [])]);
    const bugu = ad === 'araba_cam' ? texture(await foto(`${v}cam_bugu.jpg`, false)) : null;
    const ortalar = b.akar || b.asili || b.kipirdar ? new Float32Array(await ikili(`${v}e_${ad}_orta.bin`)) : null; let kacinci_ = 0;
    const { y, i, p, don, pisik, w: boyasi } = yerlestir(k, b, zaman, nokta, ezen, donen, gozu), malzeme = new NodeMaterial(), golgesi = new NodeMaterial();
    for (const m of [malzeme, golgesi]) { m.fog = false; m.lights = false; m.positionNode = p; m.side = b.cift ? DoubleSide : FrontSide; }
    if (b.tur === 'cam') {  // a pane lies over what is behind it: its own light, and so much less of the other; how far one sees stays as it was
      malzeme.transparent = true; malzeme.depthWrite = false; malzeme.blending = CustomBlending; malzeme.blendEquation = AddEquation;
      malzeme.blendSrc = OneFactor; malzeme.blendDst = OneMinusSrcAlphaFactor; malzeme.blendSrcAlpha = ZeroFactor; malzeme.blendDstAlpha = OneFactor;
    }
    // the needles are cut out of a photograph of the twig: near by each to its own edge; far off, where one point of the picture covers many of them, so many of its looks go through as light does between them
    const oyuk = (d: Texture, u: any, tane: any): any => { const a = texture(d, u).a, w = max(length(dFdx(u)), length(dFdy(u))).mul(b.levha ?? 2048).max(1).log2(); return mix(a.sub(0.5).div(max(a.fwidth(), 0.02)).add(0.5), a.mul(1.2), clamp(w.sub(0.3), 0, 1)).lessThan(tane); };
    golgesi.fragmentNode = b.tur === 'igne' ? Fn(() => { If((texture(dokular[0]!, varying(attribute('uv', 'vec2') as any)) as any).a.lessThan(0.42), () => { Discard(); }); return vec4(0); })() : vec4(0); golgesi.colorWrite = false; golgesi.side = DoubleSide;
    const yuzu = Fn(() => {
      const satir = i.map((r) => varying(r.xyz)), uv_ = varying(attribute('uv', 'vec2') as any).toVar(), cevir = (n: any): any => normalize(vec3(dot(satir[0]!, n), dot(satir[1]!, n), dot(satir[2]!, n)));
      // its direction, out of two bytes
      const iki = y.w.mul(65535), hi = floor(iki.div(256)), e = vec2(iki.sub(hi.mul(256)), hi).div(255).mul(2).sub(1), z = float(1).sub(abs(e.x)).sub(abs(e.y)), t = clamp(z.negate(), 0, 1);
      const dik_ = vec3(e.x.sub(select(e.x.greaterThanEqual(0), t, t.negate())), e.y.sub(select(e.y.greaterThanEqual(0), t, t.negate())), z), dik = varying(don ? vec3(dik_.x.mul(don.c).sub(dik_.y.mul(don.s)), dik_.x.mul(don.s).add(dik_.y.mul(don.c)), dik_.z) : dik_);
      const duz = cevir(dik).toVar(), P = positionWorld;
      if (b.kesik) duz.assign(normalize(cross(dFdx(P), dFdy(P))));
      if (b.cift || b.kesik) duz.mulAssign(select(dot(duz, cameraPosition.sub(P)).lessThan(0), -1, 1));  // one looks at whichever side faces one
      const tur = b.tur ?? 'pismis', ucte = (w: any): any => { const k_ = vec3(mod(w, 256), mod(floor(w.div(256)), 256), floor(w.div(65536))).div(255); return varying(k_.mul(k_)); }, kalan = b.asili === 'bez' ? ucte(boyasi) : null;  // kalan: what is left of a rag's dye
      if (tur === 'duz' && b.yuz) {
        // someone unseen steps into one pair after the other: its water shivers, in waves of three centimetres, and is still again after a second
        const o = yuz.titre.sub(P.x.add(4).mul(0.22)).sub(P.y.sub(1).mul(0.35)).toVar(), boy = smoothstep(0, 0.05, o).mul(exp(max(o, 0).mul(-2.4))).mul(0.16).add(0.003), w = zaman.mul(52);
        const su = normalize(vec3(0, 0, 1).add(vec3(sin(P.x.mul(209).add(1.3)).mul(cos(w)).add(sin(P.y.mul(173)).mul(cos(w.mul(0.83).add(2)))), sin(P.y.mul(209)).mul(cos(w.add(1))).add(sin(P.x.mul(187).add(0.4)).mul(cos(w.mul(0.91)))), 0).mul(boy.mul(0.5)))).toVar();
        const c = isik.boya({ p: P, n: su, renk: vec3(...(b.renk ?? [0.004, 0.005, 0.005])), puruz: float(b.puruz ?? 0.03), f0: vec3(b.f0 ?? 0.02), gok: float(1), hemen: true }).toVar();
        If(yuz.parlak.greaterThan(1e-4), () => {
          const yol = normalize(P.sub(cameraPosition)).toVar(), r = reflect(yol, su).toVar(), N = cross(yuz.sag, yuz.alt), h = dot(yuz.yer.sub(P), N).div(dot(r, N)).toVar(), q = P.add(r.mul(h)).sub(yuz.yer).toVar(), u = vec2(dot(q, yuz.sag).div(0.125), dot(q, yuz.alt).div(0.179)).toVar();
          If(h.greaterThan(0).and(abs(u.x).lessThan(0.99)).and(abs(u.y).lessThan(0.99)), () => {
            const ten = yuzOku!.sample(vec2(u.x.mul(0.25).add(0.25).add(yuz.acik.mul(0.5)), u.y.mul(0.5).add(0.5))).level(1).xyz;
            c.xyz.addAssign(ten.mul(vec3(1.0, 0.74, 0.50)).mul(yuz.parlak).mul(suyunAynasi(clamp(dot(yol.negate(), su), 0, 1))));
          });
        });
        return c;
      }
      if (tur === 'duz') return isik.boya({ p: P, n: duz, renk: vec3(...(b.renk ?? [0.004, 0.005, 0.005])).mul(b.taneli ? uv_.x.mul(uv_.x).mul(1.15).add(0.45).mul(uv_.y.mul(0.72).add(0.40)) : 1), puruz: float(b.puruz ?? 0.03), f0: vec3(b.f0 ?? 0.02), gok: float(1) });
      if (tur === 'yanan') {  // when its wire is out it is a dark glass before a dull bowl
        const c = isik.cam(P).toVar();
        return vec4(c.xyz.add(isik.boya({ p: P, n: duz, renk: vec3(0.05, 0.047, 0.043), puruz: float(0.16), f0: vec3(0.06), gok: float(1), hemen: true }).xyz), c.w);
      }
      if (tur === 'ot') {  // blades of one photograph, dark and slimy (kiyi.py, weed); four tints lie side by side in u
        const u4 = uv_.x.mul(4), kac = floor(u4), c = texture(dokular[0]!, vec2(u4.sub(kac), uv_.y)).xyz;
        const renk = mix(vec3(max(c.x, max(c.y, c.z))), c, 0.45).mul(mix(vec3(0.11, 0.075, 0.035), vec3(0.10, 0.11, 0.045), kac.add(0.5).div(4)));
        return isik.boya({ p: P, n: duz, renk, puruz: float(0.2), f0: vec3(0.055), gok: float(0.8), gecir: 0.12 });
      }
      if (tur === 'egrelti') return egreltiBoya(b, P, duz, uv_, vec3(varying(i[0]!.w), varying(i[1]!.w), varying(i[2]!.w)));
      if (tur === 'bitki') {  // grass that has stood in the wet all winter: some of the light goes through its blades; at the foot of the tuft less of the sky comes in
        const tek = varying(fract(sin(i[0]!.w.mul(12.9898).add(i[1]!.w.mul(78.233))).mul(43758.5453))), dipte = smoothstep(0.02, 0.55, varying(y.z));
        return isik.boya({ p: P, n: duz, renk: texture(dokular[0]!, uv_).xyz.mul(mix(float(0.75), float(1.2), tek)).mul(mix(float(0.6), float(1), dipte)), puruz: float(0.55), f0: vec3(0.02), gok: mix(float(0.30), float(0.85), dipte), gecir: 0.22, ardi: b.ardi ? dipte.mul(b.ardi) : undefined });
      }
      if (tur === 'yaprak') {  // the relief leans along the picture's own ways: these are found from how the picture runs over the screen
        const s = texture(dokular[1]!, uv_).xy.mul(2).sub(1), a1 = dFdx(P), a2 = dFdy(P), u1 = dFdx(uv_), u2 = dFdy(uv_), c1 = cross(duz, a1), c2 = cross(a2, duz);
        const T = c2.mul(u1.x).add(c1.mul(u2.x)).toVar(), B = c2.mul(u1.y).add(c1.mul(u2.y)).toVar(), kat = inverseSqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
        const c = texture(dokular[0]!, uv_).xyz, renk = mix(vec3(max(c.x, max(c.y, c.z))), c, 0.7).mul(vec3(0.30, 0.28, 0.25));
        return isik.boya({ p: P, n: normalize(duz.sub(T.mul(kat).mul(s.x)).sub(B.mul(kat).mul(s.y))), duz, renk, puruz: texture(dokular[2]!, uv_).x.mul(0.55), f0: vec3(0.04), gok: float(0.95) });
      }
      /** The relief `s` of a picture, leaned along the picture's own ways over the surface. */
      const yaslan = (s: any, u: any, k: number): any => {
        const a1 = dFdx(P), a2 = dFdy(P), u1 = dFdx(u), u2 = dFdy(u), c1 = cross(duz, a1), c2 = cross(a2, duz), T = c2.mul(u1.x).add(c1.mul(u2.x)).toVar(), B = c2.mul(u1.y).add(c1.mul(u2.y)).toVar(), kat = inverseSqrt(max(max(dot(T, T), dot(B, B)), 1e-20));
        return normalize(duz.add(T.mul(kat).mul(s.x).add(B.mul(kat).mul(s.y)).mul(k)));
      };
      if (tur === 'igne') {
        If(oyuk(dokular[0]!, uv_, kesik(interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238))), 0.1, 0.9)), () => { Discard(); });
        const c = texture(dokular[0]!, uv_).xyz, s = texture(dokular[1]!, uv_).toVar(), tek = tekil();
        return igneBoya(b, P, yaslan(s.xy.mul(2).sub(1), uv_, 0.8), duz, c.mul(kalan ?? mix(float(0.55), float(0.85), tek)), s.z.mul(0.8).add(0.1), b.asili === 'baslik' ? vec3(c.y.mul(0.5).min(0.03)) : b.telli ? vec3(c.y.mul(b.telli).min(0.03)) : vec3(0.03));
      }
      if (tur === 'govde') {  // the scan of its foot, and over it its own bark, laid round the trunk from the side one looks at most squarely
        const q = varying(y.xyz.mul(vec3(...k.boy)).add(vec3(...k.kose))).toVar(), [z0, z1] = b.gecis ?? [1.4, 2.0], w = pow(abs(varying(dik)), vec3(4)).toVar(), r = interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238))).mul(w.x.add(w.y).add(w.z)).toVar();
        const yaydir = (a: any): any => select(r.lessThan(w.x), a.yz, select(r.lessThan(w.x.add(w.y)), a.xz, a.xy)).mul(vec2(1.4, 0.7)), at = yaydir(q).toVar(), g1 = yaydir(dFdx(q)).toVar(), g2 = yaydir(dFdy(q)).toVar();
        const kr = texture(dokular[2]!).sample(at).grad(g1, g2).toVar(), kb = texture(dokular[3]!).sample(at).grad(g1, g2).toVar(), gr = texture(dokular[0]!, uv_).toVar(), gb = texture(dokular[1]!, uv_).toVar();
        const kabukta = select(uv_.x.add(uv_.y).lessThan(1e-5), float(1), smoothstep(-0.12, 0.12, q.z.sub((z0 + z1) / 2).div(z1 - z0).mul(0.5).add(kb.z.sub(0.5).mul(0.35)))).toVar();
        const e = kb.xy.mul(2).sub(1).mul(0.9).toVar(), kn = normalize(cevir(varying(dik).add(select(r.lessThan(w.x), vec3(0, e.x, e.y), select(r.lessThan(w.x.add(w.y)), vec3(e.x, 0, e.y), vec3(e.x, e.y, 0))))));
        const nem = smoothstep(0.9, 0.0, q.z).mul(0.35).add(0.15), renk = mix(gr.xyz, kr.xyz, kabukta).mul(vec3(...(b.ton ?? [1, 1, 1]))).mul(float(1).sub(nem));
        return isik.boya({ p: P, n: normalize(mix(yaslan(gb.xy.mul(2).sub(1), uv_, 1), kn, kabukta)), duz, renk, puruz: clamp(mix(gr.w, kr.w, kabukta).mul(float(1).sub(nem.mul(0.5))), 0.3, 1), f0: vec3(0.03), gok: mix(float(0.55), float(1), smoothstep(0, 0.5, q.z)).mul(kb.z.mul(0.4).add(0.6)), egik: float(0.35), ardi: b.ardi === undefined ? undefined : smoothstep(1.0, 0.25, abs(dot(normalize(varying(dik)), normalize(cameraPosition.sub(P))))).mul(b.ardi) });
      }
      if (tur === 'kamis') {
        const ham_ = attribute('uv', 'vec2') as any, sabit = (n: any): any => { const v_ = varying(n) as any; v_.setInterpolation('flat', 'either'); return v_; };
        const yas = sabit(floor(ham_.x.mul(16))).toVar(), kat = sabit(floor(ham_.y.mul(4))).toVar(), u = vec2(uv_.x.mul(16).sub(yas).mul(16), uv_.y.mul(4).sub(kat)), eski = yas.div(15);
        const c = (texture(dokular[0]!, u) as any).depth(int(kat.add(0.5))).xyz.toVar(), gri = dot(c, vec3(0.2126, 0.7152, 0.0722));
        const renk = mix(c, vec3(0.92, 0.95, 0.90).mul(gri), eski.mul(0.75)).mul(mix(float(0.95), float(0.55), eski)).toVar(), bas = kat.greaterThan(1.5);
        renk.mulAssign(select(kat.lessThan(0.5), mix(float(1), float(SAPTA), smoothstep(4, 9, length(cameraPosition.sub(P)))), float(1)));  // far off a wet stalk stands dark before the fog
        return isik.boya({ p: P, n: duz, renk, puruz: select(bas, float(0.72), select(kat.greaterThan(0.5), float(0.50), float(0.42))), f0: vec3(0.04), gok: float(0.8), gecir: 0.24 });
      }
      const mat = texture(dokular[2]!, uv_).bias(MIP).xyz.toVar(), pd = pisik ? varying(vec2(pisik.c, pisik.s)) : null, cevirP = (m: any): any => cevir(pd ? vec3(m.x.mul(pd.x).sub(m.y.mul(pd.y)), m.x.mul(pd.y).add(m.y.mul(pd.x)), m.z) : m), n = cevirP(texture(dokular[1]!, uv_).bias(MIP).xyz.mul(2).sub(1)).toVar();
      if (b.yumusak) n.assign(duz);
      if (b.duzle) n.assign(normalize(mix(n, cevirP(texture(dokular[1]!, uv_).bias(2).xyz.mul(2).sub(1)), b.duzle)));  // the finest creases taken back so far
      if (b.cift) n.mulAssign(select(dot(n, duz).lessThan(0), -1, 1));
      if (b.duzgun !== undefined) n.assign(normalize(mix(n, duz, b.duzgun)));
      if (b.derin) n.assign(normalize(duz.add(n.sub(duz).mul(b.derin))));
      const kivrik = pisik?.burgu ? varying(pisik.burgu) : null, kivrikta = kivrik ? sikilir(kivrik.z, kivrik.w).toVar() : null;
      if (kivrik && kivrikta) {  // the wrung cloth's own folds, reckoned where one looks
        const ps = atan(kivrik.y, kivrik.x).toVar(), R = length(kivrik.xy).toVar(), h0 = burgu(ps, kivrik.z, kivrik.w).toVar(), dp = burgu(ps.add(0.02), kivrik.z, kivrik.w).sub(h0).div(0.02).div(R), dz = burgu(ps, kivrik.z.add(0.02), kivrik.w).add(boynu(kivrik.z.add(0.02))).sub(h0).sub(boynu(kivrik.z)).div(0.02).div((b.burulur![1] - b.burulur![0]) * b.canli![2]);
        const e = vec2(cos(ps), sin(ps)).toVar(), kn = vec3(e.x.add(e.y.mul(dp)), e.y.sub(e.x.mul(dp)), dz.negate());
        const kn_ = cevir(kn).toVar(); n.assign(normalize(mix(n, kn_, kivrikta))); duz.assign(normalize(mix(duz, kn_, kivrikta))); mat.y.assign(mix(mat.y, clamp(h0.add(0.0165).div(0.018), 0.25, 1), kivrikta).mul(exp(kivrik.z.div(0.10).pow2().negate()).mul(-0.75).add(1)));
      }
      // what stands in the mud sees less of the sky the nearer it is to it
      const yerden = b.yerde ? mix(float(0.45), float(1), smoothstep(-0.02, 0.10, P.z.sub(P.y.mul(0.052)))) : float(1);
      // an opening of 0.76 by 0.72 metres, seen from so far inside: that share of the night's light is left
      const ice = max(dot(P.xy.sub(vec2(...AGIZ.orta)), vec2(...AGIZ.ice)), 0), acik = b.icerde ? float(1).div(float(1).add(ice.div(0.30).pow2())) : float(1);
      const renk = texture(dokular[0]!, uv_).bias(kivrikta ? kivrikta.mul(4).add(MIP) : MIP).xyz.toVar(), f0 = vec3(b.f0 ?? 0.044).toVar();
      if (b.ton) renk.mulAssign(vec3(...b.ton));
      if (b.kovuk) {  // the empty bonnet: whatever faces away from its middle is seen through the mouth, and the farther in the darker
        const o = attribute('orta', 'vec4') as any, K = asilan(vec3(o.xy.sub(vec2(0, b.kovuk[1])), o.z.sub(b.kovuk[0])), 'baslik', zaman, gozu), r = P.sub(varying(K.p)).toVar(), agiz = varying(vec2(K.don.s, K.don.c.negate()));
        const icte = smoothstep(0.10, -0.30, dot(normalize(cameraPosition.sub(P)), normalize(r))).mul(smoothstep(-0.080, -0.066, r.z)).mul(smoothstep(0.094, 0.082, r.z)), dipte = smoothstep(0.055, -0.045, dot(r.xy, agiz));
        const kalir = mix(float(1), mix(float(0.42), float(0.035), dipte), icte).toVar(); renk.mulAssign(kalir); mat.y.mulAssign(kalir);
      }
      if (kalan) renk.mulAssign(kalan);
      if (b.ince) {  // laid on from the side one looks at most squarely; between two sides one point takes the one, its neighbour the other
        const w = pow(abs(duz), vec3(5)).toVar(), r = interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238))).mul(w.x.add(w.y).add(w.z)).toVar(), X = r.lessThan(w.x).toVar(), Y_ = r.lessThan(w.x.add(w.y)).toVar();
        const yaydir = (q: any): any => select(X, q.yz, select(Y_, q.xz, q.xy)).mul(vec2(1, -1)).div(TASTA), s = tasOku.sample(yaydir(P)).grad(yaydir(dFdx(P)), yaydir(dFdy(P))).toVar();
        const e = s.xy.sub(0.5).mul(3 * TASIN).toVar(), oran = s.z.mul(s.z).mul(3).toVar(), kuru = smoothstep(0.10, 0.55, P.z).toVar();  // near the water no lichen grows
        n.assign(normalize(n.add(select(X, vec3(0, e.x, e.y.negate()), select(Y_, vec3(e.x, 0, e.y.negate()), vec3(e.x, e.y.negate(), 0))))));
        renk.mulAssign(mix(float(1), oran, 0.85)).mulAssign(mix(vec3(1), mix(vec3(0.86, 0.98, 1.16), vec3(1.10, 1.07, 0.70), smoothstep(0.15, 0.75, s.w)), kuru.mul(0.8)));
      }
      if (b.yosunlu) {  // of the baked skin only what is broad stays, colour and relief; what one sees from near comes from the scans themselves, unstretched
        const genis = texture(dokular[0]!, uv_).bias(3.5).xyz.toVar(), yesil = smoothstep(0.98, 1.16, genis.y.div(max(genis.x, 1e-4))).mul(smoothstep(0.62, 0.45, genis.z.div(max(genis.y, 1e-4)))).toVar(), ton_ = vec3(...(b.ton ?? [1, 1, 1]));
        const w = pow(abs(duz), vec3(5)).toVar(), r = interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238))).mul(w.x.add(w.y).add(w.z)).toVar(), X = r.lessThan(w.x).toVar(), Y_ = r.lessThan(w.x.add(w.y)).toVar();
        const yaydir = (q: any): any => select(X, q.yz, select(Y_, q.xz, q.xy)).mul(vec2(1, -1)), at = yaydir(P).toVar(), ax = yaydir(dFdx(P)).toVar(), ay = yaydir(dFdy(P)).toVar(), [tm, ym] = b.yosunlu;
        const s = tasOku.sample(at.div(tm)).grad(ax.div(tm), ay.div(tm)).toVar(), m = yosunOku.sample(at.div(ym)).grad(ax.div(ym), ay.div(ym)).toVar(), ters = mod(floor(at.div(ym)), 2).mul(-2).add(1);
        // the moss stands highest in the middle of its cushions: at their edge only its tips cross over the stone
        const kat = smoothstep(0.35, 0.65, yesil.add(m.w.sub(0.5).mul(0.7)).add(s.z.sub(0.58).mul(-0.6))).toVar();
        const e = mix(s.xy.sub(0.5).mul(3 * YOSUNTAS), m.xy.sub(0.5).mul(3 * YOSUNDA).mul(ters), kat).toVar(), taban = cevirP(texture(dokular[1]!, uv_).bias(2.2).xyz.mul(2).sub(1)).toVar();
        n.assign(normalize(normalize(mix(n, taban, 0.7)).add(select(X, vec3(0, e.x, e.y.negate()), select(Y_, vec3(e.x, 0, e.y.negate()), vec3(e.x, e.y.negate(), 0))))));
        const tasli = mix(renk, genis.mul(ton_), 0.75).mul(pow(s.z.mul(s.z).mul(3), 1.5)), yosunlu_ = genis.mul(ton_).mul(vec3(0.88, 0.94, 0.86)).mul(pow(m.z.mul(m.z).mul(3), 1.35).mul(m.w.mul(1.2).add(0.4)));
        renk.assign(mix(tasli, yosunlu_, kat)); mat.y.mulAssign(mix(float(1), m.w.mul(0.6).add(0.55), kat).min(1)); mat.x.assign(mix(mat.x, float(0.85), kat));
      }
      if (b.tahtali) {
        const zar = (c: any): any => fract(sin(dot(c, vec2(12.9898, 78.233))).mul(43758.5453)), dalgali = (q: any): any => { const c = floor(q).toVar(), g = fract(q).toVar(), w = g.mul(g).mul(vec2(3).sub(g.mul(2))).toVar(); return mix(mix(zar(c), zar(c.add(vec2(1, 0))), w.x), mix(zar(c.add(vec2(0, 1))), zar(c.add(vec2(1, 1))), w.x), w.y); };  // in the coffin's own frame, so that the grain goes with it when it is moved; of the baked skin only damp, dirt and iron stay
        const D = P.sub(varying(vec3(i[0]!.w, i[1]!.w, i[2]!.w))).toVar(), sutun = (k: 'x' | 'y' | 'z'): any => vec3(satir[0]![k], satir[1]![k], satir[2]![k]), icte = (q: any): any => vec3(dot(sutun('x'), q), dot(sutun('y'), q), dot(sutun('z'), q)), L = icte(D).toVar(), bn = icte(duz).toVar(), dx = icte(dFdx(P)).toVar(), dy = icte(dFdy(P)).toVar(), uc = abs(bn.x).greaterThan(0.75).toVar();
        const kusak = abs(L.x.add(0.345)).lessThan(0.058).or(abs(L.x.sub(0.5325)).lessThan(0.056)).toVar(), sol = step(L.x, -0.345), taraf = step(0, L.y);
        // which way the board runs (e1), which way across it (e2), how far across (pay, 0..1) and which board it is (kim)
        const dik_ = abs(bn.z).greaterThan(0.6).toVar(), alt = L.z.lessThan(0.145), kapak = b.tahtali === 'kapak';
        const e1 = select(uc, vec3(0, 1, 0), select(kusak, kapak ? vec3(0, 1, 0) : vec3(0, 0, 1), vec3(1, 0, 0))).toVar(), e2 = select(uc, vec3(0, 0, 1), select(kusak, vec3(1, 0, 0), kapak ? vec3(0, 1, 0) : select(dik_, vec3(0, 1, 0), vec3(0, 0, 1)))).toVar();
        const yanda = kapak ? select(abs(L.y).lessThan(0.092), L.y.add(0.092).div(0.184), fract(abs(L.y).sub(0.092).div(0.128))) : select(dik_, fract(L.y.div(0.15)), select(alt, L.z.sub(0.02).div(0.125), L.z.sub(0.145).div(0.158)));
        const kacinci = kapak ? select(abs(L.y).lessThan(0.092), float(0), floor(abs(L.y).sub(0.092).div(0.128)).add(1).add(taraf.mul(3))) : select(dik_, floor(L.y.div(0.15)).add(4), select(alt, float(0), float(1)).add(taraf.mul(2)).add(sol.mul(3)));
        const pay = select(uc, kapak ? fract(L.z.div(0.13)) : select(alt, L.z.sub(0.02).div(0.125), L.z.sub(0.145).div(0.158)), select(kusak, fract(L.x.sub(select(L.x.lessThan(0), float(-0.403), float(0.4765))).div(0.115)), yanda)).clamp(0.02, 0.98), kim = floor(mod(select(uc, select(alt, float(2), float(5)).add(step(0, L.x)), select(kusak, taraf.mul(3).add(sol).add(1), kacinci)).add(kapak ? 3 : 0), 8)).toVar();
        const at = vec2(dot(L, e1).mul(0.5).add(kim.mul(0.377)), kim.add(pay).div(8)), gx = vec2(dot(dx, e1).mul(0.5), dot(dx, e2).div(0.14 * 8)), gy = vec2(dot(dy, e1).mul(0.5), dot(dy, e2).div(0.14 * 8));
        const t = tahtaRenk.sample(at).grad(gx, gy).toVar(), k = tahtaBicim.sample(at).grad(gx, gy).toVar(), odun = b.metal ? float(1).sub(smoothstep(0.3, 0.6, mat.z)).toVar() : float(1), koyuluk = pow(dot(renk, vec3(0.2126, 0.7152, 0.0722)).div(TAHTAREF).clamp(0.03, 0.85), 1.0).toVar();
        const tr = pow(t.xyz, vec3(2.2)).toVar(), gri = dot(tr, vec3(0.3, 0.5, 0.2)), eski = mix(tr, vec3(gri).mul(vec3(1.0, 0.97, 0.91)), TAHTAGRI).mul(TAHTATON).mul(k.z.mul(k.z)).mul(koyuluk);
        const sizan = smoothstep(0.50, 0.72, dalgali(vec2(L.x.mul(17).add(kim.mul(3)), L.z.mul(1.6)))).mul(kapak ? 0.35 : 0.8), islanan = clamp(sizan.add(kapak ? float(0.25) : smoothstep(0.15, 0.0, L.z.add(dalgali(L.xz.mul(vec2(9, 3))).sub(0.5).mul(0.10)))), 0, 1).mul(odun).toVar();  // water has run down the boards and stands in their lower edge
        const ipte = min(abs(L.x.add(0.655)), abs(L.x.sub(0.215))).sub(0.017).max(0), dibi = exp(ipte.div(-0.013)).mul(0.6).oneMinus().mul(kapak ? float(1) : smoothstep(0.0, 0.05, L.z).mul(0.65).add(0.35).mul(smoothstep(0.315, 0.255, L.z).mul(0.6).add(0.4))).toVar();  // beside the ropes, under the lid's edge and where it stands on its poles
        renk.assign(mix(renk, eski, odun)).mulAssign(islanan.mul(-0.68).add(1).mul(smoothstep(0.25, 0.75, dalgali(L.xz.mul(vec2(3.1, 5)).add(L.y.mul(4)))).mul(0.45).add(0.6)).mul(dibi.mul(0.5).add(0.5))); mat.y.mulAssign(dibi); mat.x.assign(mix(mix(mat.x, t.w.mul(0.95), odun), float(0.26), islanan.mul(0.8))); const e = k.xy.sub(0.5).mul(2 * TAHTADERIN).mul(odun).toVar();
        n.assign(normalize(mix(n, duz, odun.mul(0.5)).add(cevir(e1).mul(e.x)).add(cevir(e2).mul(e.y))));
      }
      if (b.ustunde) { const kalir = b.ustunde(P, duz).toVar(); mat.y.mulAssign(kalir); renk.mulAssign(kalir.mul(0.6).add(0.4)); }
      if (b.ayakta) {  // the same grain runs up a trunk that still stands; ayakta: how much of it is seen
        const X = interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238))).mul(pow(abs(duz.x), 4).add(pow(abs(duz.y), 4))).lessThan(pow(abs(duz.x), 4)).toVar(), yaydir = (q: any): any => vec2(q.z, select(X, q.y, q.x)).div(DAMARDA);
        const at = yaydir(P).add(vec2(0, sin(P.z.mul(5.1).add(P.x.mul(3))).mul(0.05))).toVar(), s = odunOku.sample(at).grad(yaydir(dFdx(P)), yaydir(dFdy(P))).toVar(), e = s.xy.sub(0.5).mul(3 * DAMARIN * b.ayakta).mul(mod(floor(at), 2).mul(-2).add(1)).toVar();
        n.assign(normalize(n.sub(select(X, vec3(0, e.y, e.x), vec3(e.y, 0, e.x))))); renk.mulAssign(mix(float(1), s.z.mul(s.z).mul(3), 0.7 * Math.min(b.ayakta, 1))).mulAssign(float(1).sub(s.w.mul(0.45)));
      }
      if (b.damar && eksen) {
        const t = clamp(P.x.sub(eksen.orta).div(eksen.yari), -1, 1).toVar(), kat = (c: number[]): any => c.slice(1).reduce((a: any, k) => a.mul(t).add(k), float(c[0]!)), turev = (c: number[]): any => { const n_ = c.length - 1, d = c.slice(0, -1).map((k, j) => k * (n_ - j) / eksen.yari); return d.slice(1).reduce((a: any, k) => a.mul(t).add(k), float(d[0]!)); };
        const cy = kat(eksen.y).toVar(), dy = turev(eksen.y).toVar(), dz = turev(eksen.z).toVar(), aci = atan(P.y.sub(cy), P.z.sub(kat(eksen.z))).toVar(), yan = aci.mul(clamp(kat(eksen.r), 0.12, 0.30)).toVar(), boyun = P.x.add(P.y.sub(cy).mul(dy).mul(0.9)).toVar();
        const at = vec2(boyun.add(sin(yan.mul(9).add(0.6)).mul(0.04)), yan.add(sin(boyun.mul(4.3)).mul(0.024)).add(sin(boyun.mul(11).add(1)).mul(0.012))).div(DAMARDA).toVar();
        const s = odunOku.sample(at).grad(dFdx(at), dFdy(at)).toVar(), ters = mod(floor(at), 2).mul(-2).add(1), disa = vec3(0, sin(aci), cos(aci)).toVar(), govdede = smoothstep(0.45, 0.75, dot(duz, disa)).mul(float(1).sub(smoothstep(1.18, 1.42, length(vec2(P.y.sub(cy), P.z.sub(kat(eksen.z)))).div(kat(eksen.r))))).toVar(), e = s.xy.sub(0.5).mul(3 * DAMARIN).mul(ters).mul(govdede).toVar();
        const boyuna = normalize(vec3(1, dy, dz).sub(duz.mul(dot(vec3(1, dy, dz), duz)))).toVar(), enine = cross(duz, boyuna).toVar(); enine.mulAssign(select(dot(enine, vec3(0, cos(aci), sin(aci).negate())).lessThan(0), -1, 1));
        n.assign(normalize(n.sub(boyuna.mul(e.x)).sub(enine.mul(e.y))));
        renk.mulAssign(mix(float(1), s.z.mul(s.z).mul(3), govdede.mul(0.70))).mulAssign(float(1).sub(s.w.mul(govdede).mul(0.45)));
      }
      let zar: any;  // a film of water fills the finest folds: what it mirrors comes from a smoother skin than the one under it, which is darker for being wet
      if (b.islanir) {  // the lake's silt on them never dries: dark and slippery. When they have turned they drip (drench, in ayakkabilar.py)
        const nem = mix(float(NEM), float(1), islak).toVar();
        // under the pale silt every kind has kept a leather of its own (deri), and no two pairs are of one shade: both feet of a pair stand in one row and in one part of it
        const cx = varying(i[0].w).toVar(), cy = varying(i[1].w).toVar(), kacinci = step(-3.3, cx).add(step(-1.72, cx)).add(step(0, cx)).add(step(1.6, cx)), sira = floor(cy.div(0.78).add(0.2));
        const kendi_ = (a: number, b_: number): any => fract(sin(kacinci.mul(a).add(sira.mul(b_))).mul(43758.5453));
        renk.mulAssign(mix(vec3(...(b.deri ?? [1, 1, 1])), vec3(1.15, 1.18, 1.22), smoothstep(0.055, 0.105, renk.y)).mul(kendi_(12.9898, 78.233).mul(0.7).add(0.65)));
        if (b.deri) {
          const w = pow(abs(duz), vec3(5)).toVar(), r = interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238))).mul(w.x.add(w.y).add(w.z)).toVar(), X = r.lessThan(w.x).toVar(), Y_ = r.lessThan(w.x.add(w.y)).toVar();
          const yaydir = (q: any): any => select(X, q.yz, select(Y_, q.xz, q.xy)).mul(vec2(1, -1)).div(DERIDE), at = yaydir(P).add(vec2(kendi_(5.17, 11.3), kendi_(9.71, 3.9)).mul(4)).toVar(), s = deriOku.sample(at).grad(yaydir(dFdx(P)), yaydir(dFdy(P))).toVar();
          const e = s.xy.sub(0.5).mul(3 * DERIN_).mul(mod(floor(at), 2).mul(-2).add(1)).toVar(), oran = s.z.mul(s.z).mul(3).toVar();
          n.assign(normalize(n.add(select(X, vec3(0, e.x, e.y.negate()), select(Y_, vec3(e.x, 0, e.y.negate()), vec3(e.x, e.y.negate(), 0))))));
          // as high as it has drunk it is dark; where the water stood the longest the silt has left a pale edge
          const boyu = P.z.sub(varying(i[2].w)).add(sin(P.x.mul(41).add(P.y.mul(23))).mul(0.0035)).add(sin(P.y.mul(67).sub(P.x.mul(31))).mul(0.0022)).add(oran.sub(1).mul(0.006)).sub(kendi_(3.7, 19.1).mul(0.030).add(0.040)).toVar();
          renk.mulAssign(mix(float(1), oran, 0.85)).mulAssign(smoothstep(-0.010, 0.004, boyu).mul(0.42).add(0.58));
          renk.addAssign(vec3(0.052, 0.047, 0.040).mul(exp(boyu.sub(0.003).div(0.0032).pow2().negate())).mul(clamp(oran, 0.3, 1.6)));
          mat.x.assign(clamp(mat.x.mul(s.w.sub(0.5).mul(0.9).add(1)), 0.05, 1));
        }
        renk.mulAssign(mix(vec3(1), vec3(0.58, 0.54, 0.49), nem));
        zar = normalize(mix(n, cevir(texture(dokular[1]!, uv_).bias(2.5).xyz.mul(2).sub(1)), nem.mul(0.5))).toVar();
        mat.x.assign(mix(mat.x, clamp(mat.x.mul(kendi_(7.13, 31.7).mul(0.30).add(0.32)), 0.13, 0.40), nem)); f0.assign(mix(f0, vec3(0.055), nem));
      }
      if (b.olu) {  // the drowned arm: peat has stained it as high as the lake has washed over it, and its nails have scraped earth
        const z_ = P.z.add(sin(P.x.mul(90).add(P.y.mul(40))).mul(0.004)).sub(gol).toVar(), leke = float(1).sub(smoothstep(0.004, 0.045, z_)).toVar(), kir = float(1).sub(smoothstep(0.03, 0.16, z_)).mul(0.45).toVar();
        renk.mulAssign(mix(vec3(1), vec3(0.30, 0.23, 0.16), leke)).mulAssign(mix(vec3(1), vec3(0.70, 0.62, 0.50), kir)); mat.x.mulAssign(mix(float(1), float(0.45), leke));
      }
      const gozde = b.goz ? smoothstep(1, 0.72, length((attribute('yer', 'vec4') as any).xyz.mul(vec3(...k.boy)).add(vec3(...k.kose)).sub(vec3(...(b.goz.slice(0, 3) as [number, number, number])))).div(b.goz[3])).toVar() : null, gozu_ = b.goz ? renk.toVar() : null;
      if (b.nemli) {
        // where it stands in the lake it has drunk water a hand's breadth up: darker and slippery
        const suda = float(1).sub(smoothstep(gol + 0.006, gol + 0.062, P.z.add(sin(P.x.mul(19).add(P.y.mul(7))).mul(0.007)).add(sin(P.y.mul(31).sub(P.x.mul(13))).mul(0.005)))).toVar();
        renk.mulAssign(mix(float(1), float(0.34), suda)); mat.x.mulAssign(mix(float(1), float(0.62), suda));
        const kabaca = (b.asili === 'bez' ? n : cevirP(texture(dokular[1]!, uv_).bias(2.5).xyz.mul(2).sub(1))).toVar();
        if (b.cift) kabaca.mulAssign(select(dot(kabaca, duz).lessThan(0), -1, 1));
        zar = normalize(mix(n, kabaca, b.damlali ? 0.35 : 0.15)).toVar();
        renk.mulAssign(mix(vec3(1), vec3(0.52, 0.49, 0.45), b.nemli));
        mat.x.assign(mix(mat.x, b.damlali ? clamp(mat.x.mul(0.45), 0.16, 0.42) : b.sunger ? clamp(mat.x.mul(1.75), 0.70, 0.92).mul(mix(float(1), float(0.55), suda)) : clamp(mat.x.mul(0.72), 0.40, 0.66), b.nemli)); f0.assign(vec3(b.sunger ? 0.022 : 0.03));
        if (b.islak) {  // soaked cloth: where it clings it is dark and carries a film of water, where it stands off it has begun to dry
          // a shroud is white linen: what the lake has left in it is grey-brown, never copper. Soaked threads shine broadly and weakly
          const gri = dot(renk, vec3(0.3, 0.6, 0.1)).toVar(), yapisik = smoothstep(0.16, 0.05, gri).toVar(); if (!b.asili) renk.assign(mix(vec3(gri).mul(vec3(1.02, 1, 0.93)), renk, b.kendirengi ?? (b.canli ? 0.22 : 0.38)).mul(BEZDE));
          mat.x.assign(mix(mat.x, mix(float(0.82), float(0.55), yapisik), b.islak)); f0.assign(vec3(0.021));
          if (b.solgun) { renk.mulAssign(clamp(pow(gri.div(0.16).max(0.02), float(b.solgun).negate()), 0.6, 2.4)); mat.x.assign(mix(mat.x, float(0.93), b.solgun)); f0.assign(vec3(0.016)); }
          if (b.canli) {  // in a company each cloth has its own age: one bleached, one brown from the ground (whoever is not of his model's own height belongs to one)
            const evre = varying(fract(i[0].w.mul(7.31).add(i[1].w.mul(4.77)))), baska = varying(smoothstep(0.002, 0.004, abs(length(vec3(i[0].x, i[1].x, i[2].x)).sub(1))));
            renk.mulAssign(mix(vec3(1), mix(vec3(0.60, 0.62, 0.66), vec3(1.34, 1.25, 1.10), evre), baska));
            // its hem lies in the puddle and has drunk its fill: mud up to a hand's breadth, above it water that has climbed the threads and runs back down
            const boyu = P.z.sub((attribute('i2', 'vec4') as any).w).add(sin(P.x.mul(23).add(P.y.mul(17))).mul(0.030)).add(sin(P.x.mul(61).sub(P.y.mul(47))).mul(0.014)).toVar(), etek = smoothstep(0.42, 0.10, boyu).toVar(), camurlu = smoothstep(0.13, 0.03, boyu).toVar();
            renk.mulAssign(mix(vec3(1), vec3(0.36, 0.35, 0.33), etek)).mulAssign(mix(vec3(1), vec3(0.50, 0.47, 0.42), camurlu)); mat.x.assign(mix(mat.x, float(0.50), etek.mul(0.85)));
          }
          if (b.dokuma) {  // each thread leans its own way, so the sheen breaks up over the weave
            const satir = [0, 1, 2].map((r) => (attribute(`i${r}`, 'vec4') as any).xyz), bicimde = (w: any): any => satir[0].mul(w.x).add(satir[1].mul(w.y)).add(satir[2].mul(w.z)), F = (attribute('yer', 'vec4') as any).xyz.mul(vec3(...k.boy)).toVar(), N = bicimde(duz).toVar();
            const w = pow(abs(N), vec3(5)).toVar(), r = interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238))).mul(w.x.add(w.y).add(w.z)).toVar(), X = r.lessThan(w.x).toVar(), Y_ = r.lessThan(w.x.add(w.y)).toVar(), yaydir = (q: any): any => select(X, q.yz, select(Y_, q.xz, q.xy)).div(b.dokuma!);
            const s = bezOku.sample(yaydir(F)).grad(yaydir(dFdx(F)), yaydir(dFdy(F))).toVar(), e = s.xy.sub(0.5).mul(3 * IPLIKTE).toVar(), v_ = select(X, vec3(0, e.x, e.y), select(Y_, vec3(e.x, 0, e.y), vec3(e.x, e.y, 0))).toVar(), eg = vec3(dot(satir[0], v_), dot(satir[1], v_), dot(satir[2], v_)).toVar();
            n.assign(normalize(n.sub(eg))); zar.assign(normalize(zar.sub(eg.mul(0.6)))); renk.mulAssign(mix(float(1), s.z.mul(s.z).mul(3), 0.55));
          }
        }
        if (b.boyasi) renk.mulAssign(vec3(...b.boyasi));
        if (b.kuru !== undefined) { mat.x.assign(max(mat.x, b.kuru)); f0.assign(vec3(b.tahtali ? 0.04 : 0.010)); }
        if (kivrik && kivrikta) {  // the photograph would be drawn out sideways there: the threads are laid on anew, slantwise, as the cloth now runs
          const F = vec3(kivrik.xy, kivrik.z.mul((b.burulur![1] - b.burulur![0]) * b.canli![2])).toVar(), w = pow(abs(normalize(vec3(kivrik.xy, 0))), vec3(4)).toVar(), X = interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238))).mul(w.x.add(w.y)).lessThan(w.x).toVar();
          const yaydir = (q: any): any => { const p_ = select(X, q.yz, q.xz); return vec2(p_.x.mul(0.82).sub(p_.y.mul(0.57)), p_.x.mul(0.57).add(p_.y.mul(0.82))).div(0.2); }, s = bezOku.sample(yaydir(F)).grad(yaydir(dFdx(F)), yaydir(dFdy(F))).toVar();
          renk.mulAssign(mix(float(1), s.z.mul(s.z).mul(3).mul(mat.y.mul(0.5).add(0.5)), kivrikta.mul(0.75)));
        }
        if (b.damlali) {  // the fog has settled on the cold metal: what faces up is beaded with drops, each a small mirror of everything round it (damla.py)
          const s = damlalar!.sample(P.xy.div(0.27)).toVar(), e_ = s.xy.mul(2).sub(1).toVar(), ust = smoothstep(0.45, 0.80, duz.z).mul(s.z).mul(0.7).toVar();
          zar.assign(normalize(mix(zar, normalize(duz.mul(sqrt(max(float(1).sub(dot(e_, e_)), 0.05))).add(vec3(e_, 0))), ust)));
          mat.x.assign(mix(mat.x, pow(clamp(s.w.sub(dot(e_, e_)), 0, 1).add(0.0016), 0.25), ust));
        }
      }
      if (gozde) { renk.assign(mix(renk, mix(vec3(dot(gozu_!, vec3(0.3, 0.6, 0.1))), gozu_!, 0.72).mul(vec3(0.80, 0.95, 1.15)).mul(GOZDE), gozde)); mat.x.assign(mix(mat.x, float(0.12), gozde)); f0.assign(mix(f0, vec3(0.03), gozde)); }
      const yatik = tur === 'cam' ? smoothstep(0.62, 0.30, abs(dot(duz, normalize(cameraPosition.sub(P))))).toVar() : null;  // a pane seen along its face: the breath on it runs together
      if (yatik) renk.assign(mix(renk, texture(dokular[0]!, uv_).bias(yatik.mul(5)).xyz, yatik));
      const pisen = b.isik && isiklar[ad] ? (yatik ? (texture(dokular[3]!, uv_) as any).bias(yatik.mul(5)) : texture(dokular[3]!, uv_)).xyz.mul(isiklar[ad]! * (ad === 'araba_cam' || ad === 'araba_ic' ? KABIN : 1)) : undefined;
      const parlar = pisen ? b.kendi ? isik.kendinde(P, n, renk, b.metal ? mat.z : float(0), mat.x, pisen) : pisen.mul(duran) : vec3(...(b.parlar ?? [0, 0, 0])).mul(b.kendi ? isik.yanar : 1);
      if (tur === 'cam') {  // a pane hides what is behind it only where it is blind or mirrors
        // on the side panes the breath has run down since the car slid in: straight down, not along the tilted car (cam_bugu.jpg covers 0.91 by 0.39 metres)
        const kalan = float(1).toVar();
        if (bugu) {
          const q = P.sub(vec3(0.04937, -12.16019, -0.388)), yuk = dot(q, vec3(-0.04119, -0.31098, 0.9495)).sub(0.855), boyu = dot(q, vec3(-0.00001, -0.95042, -0.3113));
          const iz = bugu.sample(vec2(boyu.add(yuk.mul(0.3278)).add(0.75).div(0.91), clamp(yuk.div(0.39), 0.01, 0.99))).x;
          // the windscreen is misted as they are; there the water has run down between his two hands' prints as well
          const onde = bugu.sample(vec2(dot(q, vec3(-0.99923, 0.01279, -0.0391)).div(1.3).add(0.37), clamp(yuk.div(0.42), 0.01, 0.99))).x, yanda = smoothstep(0.55, 0.85, abs(dot(duz, vec3(-0.99923, 0.01279, -0.0391))));
          mat.z.assign(max(mat.z, yanda.mul(0.55)));
          kalan.assign(mix(mix(float(0.35), float(1), smoothstep(0.03, 0.45, onde)), mix(float(BUGU), float(SISLI), smoothstep(0.03, 0.40, iz)), yanda));
          mat.z.mulAssign(kalan);
          const dogrudan = abs(dot(duz, normalize(cameraPosition.sub(P)))).toVar();
          mat.z.assign(float(1).sub(pow(clamp(float(1).sub(mat.z), 0.001, 1), float(1).div(max(dogrudan, 0.28)))));
          mat.z.assign(mix(mat.z, max(mat.z, 0.93), smoothstep(0.62, 0.30, dogrudan)));
        }
        const nv = clamp(abs(dot(n, normalize(cameraPosition.sub(P)))), 0, 1), pay = clamp(max(mat.z, pow(float(1).sub(nv), 5).mul(0.9).add(0.10)), 0, 1).toVar();
        const c = isik.boya({ p: P, n, duz, renk, puruz: mat.x.mul(0.35), f0: vec3(0.075), gok: float(1), fenersiz: b.kendi, hemen: true }).toVar();
        if (!b.kendi) {
          If(P.z.lessThan(gol), () => { Discard(); });  // what stands under the lake has no mist; the rest is laid over the lake, for it stands before it
          // the breath on it throws the little roof lamp's light on, hardly turned aside: round the lamp the pane is brightest (kiyi.py, breathed_on)
          const yol = normalize(P.sub(cameraPosition)), t_ = vec3(...TAVAN).sub(P).toVar(), t2 = dot(t_, t_).toVar();
          c.xyz.addAssign(vec3(1.0, 0.74, 0.44).mul(exp(dot(yol, t_).div(sqrt(t2)).sub(1).div(0.010))).mul(1.22 * (1 + (KABIN - 1) * 0.4)).div(t2).mul(mat.z).mul(duran));
        }
        return vec4(c.xyz.add(vec3(parlar).mul(kalan)), pay);
      }
      const c = isik.boya({ p: P, n: zar ?? n, nd: zar ? n : b.sulu ? mix(n, duz, mat.z) : undefined, duz, renk: b.metal ? renk.mul(float(1).sub(mat.z)) : renk, puruz: mat.x, f0: b.metal ? mix(f0, renk, mat.z) : f0, gok: mat.y.mul(yerden).mul(acik), fenersiz: b.kendi, hemen: !!(pisen || b.parlar || b.metal || b.goz), ...(b.egik === undefined ? {} : { egik: float(b.egik) }), ...(b.gecir === undefined ? {} : { gecir: b.gecir }), ...(b.ardi === undefined ? {} : { ardi: (b.derin ? smoothstep(1.0, 0.25, abs(dot(duz, normalize(cameraPosition.sub(P))))) : float(1)).mul(mat.y).mul(b.ardi) }), ...(b.soner ? { soner: b.soner } : {}), ...(b.sarar === undefined ? {} : { sarar: b.sarar }) }).toVar();
      return vec4(c.xyz.add(parlar), c.w);
    })();
    // glass is laid over the finished light, wherever nothing stands before it
    malzeme.fragmentNode = b.tur !== 'cam' ? cikti(yuzu) : isik.sonra?.arkada ? Fn(() => { If(isik.sonra.arkada(positionWorld), () => { Discard(); }); return yuzu; })() : yuzu;
    const geo = k.duzeyler.map((d) => {
      const nokta = new Uint16Array(ham, d.yer, d.nokta * 6), yer = new Uint16Array(d.nokta * 4), uv = new Uint16Array(d.nokta * 2);
      for (let j = 0; j < d.nokta; j++) { yer.set(nokta.subarray(6 * j, 6 * j + 4), 4 * j); uv.set(nokta.subarray(6 * j + 4, 6 * j + 6), 2 * j); }
      const basla = d.yer + d.nokta * 12, orta = ortalar ? new BufferAttribute(ortalar.slice(4 * kacinci_, 4 * (kacinci_ + d.nokta)), 4) : undefined; kacinci_ += d.nokta;
      return { ...(orta ? { orta } : {}), yer: new BufferAttribute(yer, 4, true), uv: new BufferAttribute(uv, 2, true), idx: new BufferAttribute(d.kisa ? new Uint16Array(ham.slice(basla, basla + d.ucgen * 6)) : new Uint32Array(ham.slice(basla, basla + d.ucgen * 12)), 1) };
    });
    // the other foot is the mirror picture of the one that was scanned: its triangles run the other way round
    const M = new Matrix4(), orta = new Vector3(...k.kose).addScaledVector(new Vector3(...k.boy), 0.5), yari = new Vector3(...k.boy).length() / 2;
    for (const ters of [false, true]) {
      const olan = (hepsi as unknown[][]).map((x) => (typeof x[0] === 'string' ? { kim: x[0], s: x.slice(1) as number[] } : { kim: '', s: x as number[] })).filter(({ s }) => { M.set(s[0]!, s[1]!, s[2]!, s[3]!, s[4]!, s[5]!, s[6]!, s[7]!, s[8]!, s[9]!, s[10]!, s[11]!, 0, 0, 0, 1); return (M.determinant() < 0) === ters; });
      if (!olan.length) continue;
      const kumede = olan.length > 400 && !b.kendi, hucre = (s: number[]): number => Math.floor(s[3]! / KUME) * 4096 + Math.floor(s[7]! / KUME); if (kumede) olan.sort((x, y) => hucre(x.s) - hucre(y.s));
      const yer = new Float32Array(olan.length * 12), kure = new Float32Array(olan.length * 4), hal = new Uint8Array(olan.length);  // hal: 1 as he comes, 2 as he finds it when he looks back, 0 always
      olan.forEach(({ kim, s }, j) => {
        yer.set(s, 12 * j); hal[j] = kim.startsWith('KIYI_don_') ? 2 : ad.startsWith('ayak_') ? 1 : 0;
        M.set(s[0]!, s[1]!, s[2]!, s[3]!, s[4]!, s[5]!, s[6]!, s[7]!, s[8]!, s[9]!, s[10]!, s[11]!, 0, 0, 0, 1);
        const c = orta.clone().applyMatrix4(M); kure.set([c.x, c.y, c.z, yari * M.getMaxScaleOnAxis()], 4 * j);
      });
      const kumeler: Kume[] = kumede ? kumele(kure, olan.map(({ s }) => hucre(s))) : [{ bas: 0, son: olan.length, x: 0, y: 0, z: 0, r: 0, buyuk: Infinity }];
      const g = ters ? geo.map((x) => { const d = x.idx.array.slice() as Uint16Array; for (let j = 0; j < d.length; j += 3) { const a = d[j]!; d[j] = d[j + 1]!; d[j + 1] = a; } return { ...x, idx: new BufferAttribute(d, 1) }; }) : geo;
      // a picture cannot be drawn out one way only: what is, stays a thing at every distance
      const hangi = b.kart ? kartlar.get(b.kart)!.olcu.turler.findIndex((x) => x.ad === ad) : -1, esit = hangi < 0 ? {} : { hangi, esit: Uint8Array.from(olan, (_, j) => { const u = [0, 1, 2].map((s) => Math.hypot(yer[12 * j + s]!, yer[12 * j + 4 + s]!, yer[12 * j + 8 + s]!)); return Math.max(...u) < 1.04 * Math.min(...u) ? 1 : 0; }) };
      takimlar.push({ ad, bicim: b, kayit: k, yerler: yer, hal, ters, kac: olan.length, kure, kumeler, listeler: new Map(), geo: g, malzeme, golgesi, ...esit });
    }
  }));

  const listeAl = (t: Takim, gecis: Gecis, d: number, sahne: Scene): Liste => {
    const ad = `${gecis}${d}`, g = new InstancedBufferGeometry(), satir = [0, 1, 2].map(() => new InstancedBufferAttribute(new Float32Array(t.kac * 4), 4)), x = t.geo[d]!;
    g.setAttribute('yer', x.yer); g.setAttribute('position', x.yer); g.setAttribute('uv', x.uv); if (x.orta) g.setAttribute('orta', x.orta); g.setIndex(x.idx);
    satir.forEach((s, j) => g.setAttribute(`i${j}`, s));
    const mesh = new Mesh(g, gecis === 'goz' || gecis === 'ayna' ? t.malzeme : t.golgesi);
    mesh.frustumCulled = false; mesh.visible = false; mesh.name = `${t.ad}_${ad}`; if (t.bicim.tur === 'cam') mesh.renderOrder = 11; ((onde && t.bicim.tur === 'cam' && (gecis === 'goz' || gecis === 'ayna') && onde[gecis]) || sahne).add(mesh);
    return { mesh, satir, dizi: satir.map((x) => x.array as Float32Array), imza: NaN, yeniImza: 0, sayi: 0, yakini: 0 };
  };
  const listeleri = (t: Takim, gecis: Gecis, sahne: Scene): Liste[] => {
    let L = t.listeler.get(gecis); if (!L) t.listeler.set(gecis, L = t.geo.map((_, d) => listeAl(t, gecis, d, sahne)));
    return L;
  };
  const yenile = (l: Liste): void => { if (l.imza === l.yeniImza) return; l.imza = l.yeniImza; for (const s of l.satir) { s.clearUpdateRanges(); if (l.sayi) { s.addUpdateRange(0, 4 * l.sayi); s.needsUpdate = true; } } };
  const kartAl = (k: Kart, aile: string, sahne: Scene): Liste => {
    if (k.simdi) return k.simdi;
    const g = levhaAgi(takimlar.reduce((n, t) => n + (t.bicim.kart === aile ? t.kac : 0), 0)), mesh = new Mesh(g, k.malzeme), satir = LEVHANIN.map((ad) => g.getAttribute(ad) as InstancedBufferAttribute);
    mesh.frustumCulled = false; mesh.name = `kart_${aile}`; sahne.add(mesh);
    return { mesh, satir, dizi: satir.map((x) => x.array as Float32Array), imza: NaN, yeniImza: 0, sayi: 0, yakini: 0 };
  };
  const HEPSI = takimlar.reduce((n, t) => n + (t.esit ? t.kac : 0), 0), KOVA = 400, kova = new Int32Array(KOVA + 1), kartUzak = new Float32Array(HEPSI), kartKim = new Int32Array(HEPSI), kartHangi = new Int32Array(HEPSI), kartSira = new Int32Array(HEPSI);
  const govde = new Frustum(), PV = new Matrix4();
  // what the wall of fog hides from the eye, for each pass that looks; reckoned anew when the eye has gone a quarter of a metre
  const sisli = new Map<Gecis, { yer: Vector3; duvar: number; kapali: Uint8Array[] }>(), GOZ_ = new Vector3(), OLCU = new Vector3(0, 0, 1.6);
  const kapanan = (gecis: Gecis, x: number, y: number, z: number): Uint8Array[] | null => {
    if (!arada) return null;
    const simdi = arada(OLCU, 0, 4, 1.6), var_ = sisli.get(gecis);
    GOZ_.set(x, y, z);
    if (var_ && var_.yer.distanceTo(GOZ_) < 0.25 && Math.abs(var_.duvar - simdi) < 0.05 * (simdi + 0.1)) return var_.kapali;
    const kapali = takimlar.map((t) => Uint8Array.from({ length: t.kac }, (_, j) => { const r = t.kure[4 * j + 3]!; return arada(GOZ_, t.kure[4 * j]!, t.kure[4 * j + 1]! - r, t.kure[4 * j + 2]! + 0.6 * r) > 8 ? 1 : 0; }));
    sisli.set(gecis, { yer: GOZ_.clone(), duvar: simdi, kapali });
    return kapali;
  };
  let isinir = false;  // everything is drawn once, wherever it stands, so that its program is ready before he comes to it
  const giden = new Set<string>();  // kinds that are not there any more
  let gorunen = 1, kacinci = 0;  // which of the two states he sees; how often anything was moved
  /** Chooses for one pass what is to be seen and how finely; yukseklik: how many points high the picture is. */
  const sec = (gecis: Gecis, sahne: Scene, kamera: PerspectiveCamera | OrthographicCamera, yukseklik: number): void => {
    nokta.value = 'isOrthographicCamera' in kamera ? 0 : 2 / (yukseklik * kamera.projectionMatrix.elements[5]!);
    PV.multiplyMatrices(kamera.projectionMatrix, kamera.matrixWorldInverse); govde.setFromProjectionMatrix(PV, kamera.coordinateSystem);
    const e = kamera.matrixWorld.elements, ex = e[12]!, ey = e[13]!, ez = e[14]!, olcu = yukseklik * kamera.projectionMatrix.elements[5]! / 2, uzaktan = 'isOrthographicCamera' in kamera;
    const kapali = gecis === 'goz' || gecis === 'ayna' ? kapanan(gecis, ex, ey, ez) : null, alevden = gecis.startsWith('fener'), kaba = alevden ? 1.6 : 1;
    const levhada = gecis === 'goz' && kartlar.size > 0; if (levhada) for (const k of kartlar.values()) k.kacta.value = Math.min(Math.max(k.ince * olcu * KARTTA, 5), 24);
    const yuzler = govde.planes, esikte = 6;  // farther off a lantern's light is weaker than the moon's
    let kartta = 0;
    for (const [sira, t] of takimlar.entries()) {
      if (alevden && t.bicim.alevde === false) continue;
      if (gecis !== 'goz' && gecis !== 'ayna' && (t.bicim.golgesiz && !(gecis === 'ay' && t.bicim.tur === 'cam') || t.bicim.kendi && gecis !== 'golge')) continue;  // the misted panes keep the moon out of the car
      const { kure, yerler, bicim } = t, L = listeleri(t, gecis, sahne), son = L.length - 1, gitti = giden.has(t.ad), sinir = (bicim.esik ?? 3) * kaba / 2, duzeyler = t.kayit.duzeyler, kapaliMi = kapali?.[sira], kadar = bicim.kadar, enaz = bicim.enaz ?? 0.7, ilk = alevden ? Math.min(bicim.golgede ?? 0, son) : 0, kartin = levhada && t.esit ? kartlar.get(bicim.kart!)! : null, kacta = kartin ? kartin.kacta.value as number : 0;
      for (const l of L) { l.sayi = 0; l.yakini = 150; l.yeniImza = bicim.kendi ? kacinci : 0; }
      if (!gitti) for (const q of t.kumeler) {
        let icinde = false;  // the whole heap lies in the picture: its own need not be asked
        if (q.buyuk < Infinity) {
          const uzak = Math.hypot(q.x - ex, q.y - ey, q.z - ez); if (alevden && uzak > esikte + q.r) continue;
          if (!uzaktan && q.buyuk / Math.max(uzak - q.r, 0.05) * olcu < enaz) continue;
          let en = Infinity; for (let k = 0; k < 6; k++) { const { normal: m, constant } = yuzler[k]!; en = Math.min(en, m.x * q.x + m.y * q.y + m.z * q.z + constant); }
          if (en < -q.r) continue; icinde = en > q.r;
        }
        for (let j = q.bas; j < q.son; j++) {
        const durum = t.hal[j]!; if (durum && durum !== gorunen || kapaliMi?.[j]) continue;
        const x = kure[4 * j]!, y = kure[4 * j + 1]!, z = kure[4 * j + 2]!, r = kure[4 * j + 3]!, dx = x - ex, dy = y - ey, dz = z - ez;
        if (alevden && dx * dx + dy * dy + dz * dz > (esikte + r) ** 2) continue;
        let disinda = false;
        if (!icinde) for (let k = 0; k < 6; k++) { const q = yuzler[k]!, m = q.normal; if (m.x * x + m.y * y + m.z * z + q.constant < -r) { disinda = true; break; } }
        if (disinda) continue;
        const ax = yerler[12 * j + 3]! - ex, ay = yerler[12 * j + 7]! - ey, ayak = kadar || kartin ? Math.sqrt(ax * ax + ay * ay) : 0, uz = kadar ? Math.max(ayak - 1, 0.5) : Math.sqrt(dx * dx + dy * dy + dz * dz) - r, px = r / (uzaktan ? 1 : Math.max(uz, 0.05)) * olcu;
        if (kadar && gecis === 'goz' && uz > kadar) continue;
        if (px < enaz) continue;
        if (kartin && t.esit![j]) {
          if (ayak > kacta - 2) { kartUzak[kartta] = ayak; kartKim[kartta] = sira; kartHangi[kartta++] = j; }
          if (ayak > kacta) continue;
        }
        let d = son; while (d > ilk && duzeyler[d]!.hata * px > sinir) d--;  // the coarsest shape whose fault one cannot see
        const l = L[d]!, n = 4 * l.sayi++, [a, b, c] = l.dizi;
        if (uz < l.yakini) l.yakini = uz;
        l.yeniImza = (l.yeniImza * 31 + j + 1) % 1e9;
        for (let s = 0; s < 4; s++) { a![n + s] = yerler[12 * j + s]!; b![n + s] = yerler[12 * j + 4 + s]!; c![n + s] = yerler[12 * j + 8 + s]!; }
        }
      }
      if (isinir && t.kac) for (const l of L) if (l.sayi === 0) { l.sayi = 1; l.yeniImza = -1; l.dizi.forEach((d, s) => { d.set(yerler.subarray(4 * s, 4 * s + 4)); }); }
      for (const l of L) {
        (l.mesh.geometry as InstancedBufferGeometry).instanceCount = l.sayi; l.mesh.visible = l.sayi > 0;
        if (bicim.tur !== 'cam') l.mesh.renderOrder = l.yakini - 200;
        yenile(l);
      }
    }
    if (!levhada) return;
    // the pictures, the nearest first: sorted by hands of eight to the metre
    kova.fill(0); for (let i = 0; i < kartta; i++) kova[Math.min(kartUzak[i]! * 8 | 0, KOVA - 1) + 1]!++;
    for (let i = 1; i <= KOVA; i++) kova[i]! += kova[i - 1]!;
    for (let i = 0; i < kartta; i++) kartSira[kova[Math.min(kartUzak[i]! * 8 | 0, KOVA - 1)]!++] = i;
    for (const [aile, k] of kartlar) { const l = kartAl(k, aile, sahne); l.sayi = 0; l.yeniImza = 0; k.simdi = l; }
    for (let i = 0; i < kartta; i++) {
      const q = kartSira[i]!, t = takimlar[kartKim[q]!]!, j = kartHangi[q]!, k = kartlar.get(t.bicim.kart!)!, l = k.simdi!, n = 4 * l.sayi++, o = k.olcu.turler[t.hangi!]!, [a, b, c, e4] = l.dizi, y = t.yerler;
      for (let s = 0; s < 4; s++) { a![n + s] = y[12 * j + s]!; b![n + s] = y[12 * j + 4 + s]!; c![n + s] = y[12 * j + 8 + s]!; }
      e4![n] = o.r; e4![n + 1] = o.z0; e4![n + 2] = o.z1; e4![n + 3] = t.hangi!;
      l.yeniImza = (l.yeniImza * 31 + j * 64 + t.hangi! + 1) % 1e9;
    }
    for (const k of kartlar.values()) { const l = k.simdi!; if (isinir && !l.sayi) l.sayi = 1; (l.mesh.geometry as InstancedBufferGeometry).instanceCount = l.sayi; l.mesh.visible = l.sayi > 0; l.mesh.renderOrder = (k.kacta.value as number) - 200; yenile(l); }
  };
  /** While it is on, each pass draws every kind at least once, at every one of its levels: a level sent to the card only on the way holds him up there. */
  const isit = (acik: boolean): void => { isinir = acik; };
  /** Where the first of a kind stands. */
  const yeri = (ad: string): Matrix4 | undefined => { const t = takimlar.find((x) => x.ad === ad), s = t?.yerler; return s && new Matrix4().set(s[0]!, s[1]!, s[2]!, s[3]!, s[4]!, s[5]!, s[6]!, s[7]!, s[8]!, s[9]!, s[10]!, s[11]!, 0, 0, 0, 1); };
  /** Which of the two states of the shore he sees from now on. */
  const hal = (sonra: boolean): void => { gorunen = sonra ? 2 : 1; islak.value = sonra ? 1 : 0; };
  /** From now on this kind is gone, or is there again. */
  const sakla = (ad: string, gitti = true): void => { if (gitti) giden.add(ad); else giden.delete(ad); };
  /** The lantern and its glass are carried to another place; its wire handle has fallen that far (radians about its ears, `kulp` metres over the foot). hangi: which one, where more than one burns. */
  const egik = new Matrix4(), kay = new Matrix4();
  const tasi = (duruyor: Matrix4, dusen = 0, hangi = 0): void => {
    const c = new Vector3();
    kacinci = kacinci % 9973 + 1;
    for (const t of takimlar) if (t.bicim.kendi) {
      const h = t.bicim.kulp, yeni = h === undefined ? duruyor : egik.copy(duruyor).multiply(kay.makeTranslation(0, 0, h)).multiply(kay.makeRotationX(dusen)).multiply(kay.makeTranslation(0, 0, -h)), e = yeni.elements;
      t.yerler.set([e[0]!, e[4]!, e[8]!, e[12]!, e[1]!, e[5]!, e[9]!, e[13]!, e[2]!, e[6]!, e[10]!, e[14]!], 12 * hangi);
      c.set(...t.kayit.kose).addScaledVector(new Vector3(...t.kayit.boy), 0.5).applyMatrix4(yeni); t.kure.set([c.x, c.y, c.z], 4 * hangi);
    }
  };
  /** The one of its kind that is called `hangi` stands there from now on. */
  const koy = (ad: string, hangi: number, yeni: Matrix4): void => {
    const t = takimlar.find((x) => x.ad === ad), e = yeni.elements, c = new Vector3(); if (!t || hangi >= t.kac) return;
    t.yerler.set([e[0]!, e[4]!, e[8]!, e[12]!, e[1]!, e[5]!, e[9]!, e[13]!, e[2]!, e[6]!, e[10]!, e[14]!], 12 * hangi); for (const L of t.listeler.values()) for (const l of L) l.imza = NaN;
    c.set(...t.kayit.kose).addScaledVector(new Vector3(...t.kayit.boy), 0.5).applyMatrix4(yeni); t.kure.set([c.x, c.y, c.z], 4 * hangi);
  };
  /** How many triangles each kind gives to each pass, the most first. */
  const say = (): Record<string, [string, number][]> => {
    const out: Record<string, Map<string, number>> = {};
    for (const t of takimlar) for (const [gecis, L] of t.listeler) for (const [d, l] of L.entries()) if (l.mesh.visible) { const ad = `${gecis}${d}`;
      const g = l.mesh.geometry as InstancedBufferGeometry, m = out[ad.replace(/[0-9]+$/, '')] ??= new Map(), kim = `${t.ad}:${ad.slice(-1)}`;
      m.set(kim, (m.get(kim) ?? 0) + g.instanceCount * g.index!.count / 3);
    }
    return Object.fromEntries(Object.entries(out).map(([ad, m]) => [ad, [['hepsi', [...m.values()].reduce((a, b) => a + b, 0)] as [string, number], ...[...m].sort((a, b) => b[1] - a[1]).slice(0, 14)]]));
  };
  return { ezen, donen, gozu, yuz, sec, takimlar, yeri, hal, tasi, koy, sakla, isit, zaman, kare, duran, say };
}
