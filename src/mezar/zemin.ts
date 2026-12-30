// The ground behind the house: rotted leaves over earth, trodden mud where she walks every year, raw clay where she dug, rock salt round every mouth; the walls and floors of the forty pits,
// the clay in the last one with the print of a body, and the black water that stands in the old ones. The look is blender/kaba/arka.py once more.
import { BufferAttribute, BufferGeometry, ClampToEdgeWrapping, DoubleSide, Mesh, NodeMaterial, RepeatWrapping, Vector2, Vector3, type Texture } from 'three/webgpu';
import { ayar } from '../goruntu/deneme.ts';
import { Discard, If, cameraPosition, min, sign, dFdx, dFdy, select, Fn, attribute, cross, dot, exp, sin, float, floor, fract, int, length, max, mix, normalize, positionWorld, pow, smoothstep, sqrt, step, texture, uniform, varying, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import { ikili, json } from '../kiyi/kok.ts';
import { hamResim } from '../kiyi/resim.ts';
import { dokulenKur, type DokulenIsi } from './dokulen.ts';
import { hucreKur } from './hucre.ts';
import { karolar, type Karo } from './karo.ts';

const YAPRAK = 0, CAMUR = 1, KIL = 2, KESIK = 3, TEK = 4, MOLOZ = 5, BOY = 2048, KAT = 8;  // the scans in the stack: rotted leaves, trodden mud, dug earth, a cut wall, whole leaves lying one by one, the rubble wall; then roof tiles and boards
const METRE = [2.0, 1.3, 1.3, 1.0, 2.0, 3.0] as const;  // over how many metres each of them repeats
const dalgali = (q: any): any => q.x.mul(1.7).add(q.y.mul(0.6)).sin().mul(q.y.mul(1.3).sub(q.x.mul(0.8)).add(1.3).sin()).mul(0.25).add(q.x.mul(3.1).sub(q.y.mul(2.3)).add(0.7).sin().mul(q.y.mul(3.7).add(q.x.mul(1.9)).sin()).mul(0.25)).add(0.5);
const ILKDALGA = ayar('ilkdalga', 0.05), DAGIL = ayar('dagil', 0.13), GOKTEN = ayar('gokten', 0.45);
/** The first graves' water, where it is lit: how far its ripples scatter what it shows, and how much of the fog's glare in it is held back. */
export const ilkSuda = (p: any, zaman: any): { dagil: any; gokten: any; dalga2: any } => { const ilk = smoothstep(4, -4, p.x); return { dagil: mix(float(0.004), DAGIL, ilk), gokten: ilk.mul(GOKTEN), dalga2: vec2(dalgali(p.xy.mul(13).add(vec2(zaman.mul(0.31), 3))).sub(0.5), dalgali(p.yx.mul(15).add(vec2(8, zaman.mul(0.27)))).sub(0.5)).mul(ilk).mul(ILKDALGA) }; };
const ILKBOYA = ayar('ilkboya', 0.85), DIKTE = ayar('dikte', 0.72), ILKMAT = ayar('ilkmat', 1), ILKTOPRAK = ayar('ilktoprak', 1), SUGOK = ayar('sugok', 0.55), KURUSU = ayar('kurusu', 1.1), TEKTON = ayar('tekton', 0.2), KIYISI = ayar('kiyisi', 1), KABARIK = ayar('kabarik', 1.2), PARLAK = ayar('parlak', 1), KOYU = ayar('koyu', 1), AYDA = ayar('ayli', 0.30), TUZ = ayar('tuz', 1.25), DILIM = ayar('dilim', 0.3), BULANIK = ayar('bulanik', 80), SUDUZ = ayar('suduz', 0), IZDE = ayar('izde', 0.5), DUVAR = ayar('duvarda', 0.75), HALKADA = ayar('halkada', 0.07), ADIMDA = ayar('adimda', 0.10), KILTON = ayar('kilton', 0.5), AYNASU = ayar('aynasu', 2.4), TITREK = ayar('titrek', 0.022), DUVARTON = ayar('duvarton', 0.75), BEL = ayar('bel', 1), KAYIK = ayar('kayik', 0), ISLAK = ayar('islak', 1), ACIK = ayar('acik', 1), TASTA = ayar('tasta', 1.7), OYUK = ayar('oyuk', 1.1);

const KUREK = { yer: [21.1137, 143.4125, 6.6287], uzun: [0.98216, -0.15321, -0.10904], yan: [0.1491, 0.9878, -0.04495] } as const;  // where the spade lies, along its shaft and across its blade
const HALKA = [[21.262, 144.06, 0.3], [21.05, 143.05, 1.9]] as const;  // where the seeping walls let their drops fall into the print: over the breast and by the left shin
export async function zeminKur(isik: any, v: string, sonuncu: DokulenIsi['mezar']) {
  const say = await json<{ en: number; boy: number; x0: number; y0: number; adim: number; don: [[number, number], [number, number]]; at: [number, number] }>(`${v}yer.json`);
  const [zemin, zeminHam, cukur, cukurHam, kil, kilHam, ev, evHam, cati, catiHam, orman, ormanHam, kalas, kalasHam, yatik, yatikHam, kapak, kapakHam, sular] = await Promise.all([json<Karo[]>(`${v}zemin.json`), ikili(`${v}zemin.bin`), json<Karo[]>(`${v}cukur.json`), ikili(`${v}cukur.bin`), json<Karo[]>(`${v}kil.json`), ikili(`${v}kil.bin`), json<Karo[]>(`${v}tas_ev.json`), ikili(`${v}tas_ev.bin`), json<Karo[]>(`${v}cati.json`), ikili(`${v}cati.bin`), json<Karo[]>(`${v}orman.json`), ikili(`${v}orman.bin`), json<Karo[]>(`${v}tahta.json`), ikili(`${v}tahta.bin`), json<Karo[]>(`${v}yatik.json`), ikili(`${v}yatik.bin`), json<Karo[]>(`${v}kapak.json`), ikili(`${v}kapak.bin`), json<{ su: [number, number, number, number, number, number, number][] }>(`${v}su.json`)]);
  const levha = async (ad: string): Promise<Texture> => { const t = await hamResim(v + ad, say.en, say.boy, 1, false); t.wrapS = t.wrapT = ClampToEdgeWrapping; t.anisotropy = 16; return t; };
  const tarama = async (ad: string, renk: boolean): Promise<Texture> => { const t = await hamResim(v + ad, BOY, BOY, KAT, renk); t.wrapS = t.wrapT = RepeatWrapping; t.anisotropy = 16; return t; };
  const [a, b, renkler, bicimler] = await Promise.all([levha('yer_a.bin'), levha('yer_b.bin'), tarama('zemin_renk.bin', true), tarama('zemin_bicim.bin', false)]);
  const A = texture(a), B = texture(b), R = texture(renkler), S = texture(bicimler), kare = uniform(0), saat = uniform(0), kurekte = uniform(1), adimda = [uniform(new Vector3(0, 0, -99)), uniform(new Vector3(0, 0, -99))];
  // a drop falls, and a train of rings four centimetres long runs out from it and dies
  const halka = (at: any, h: readonly [number, number, number]): any => { const d = at.sub(vec2(h[0], h[1])).toVar(), r = length(d).max(1e-3).toVar(), t = fract(saat.div(2.9).add(h[2] / 2.9)).mul(2.9).toVar(), on = t.mul(0.24); return d.div(r).mul(sin(r.sub(on).mul(157))).mul(smoothstep(on.add(0.012), on.sub(0.01), r)).mul(exp(r.sub(on).abs().div(-0.10))).mul(exp(t.mul(-0.75))).mul(HALKADA); };
  /** One of the scans as it lies there: its colour, which way its grain faces, how high it stands, how dull it is. */
  const tara = (i: number, at: any): any => { const x = (R.sample(at) as any).depth(int(i)).xyz, y = (S.sample(at) as any).depth(int(i)).toVar(); return { renk: x, egim: y.xy.mul(2).sub(1), boy: y.z, mat: y.w }; };
  /** The same from the three sides, for what is too steep to be painted from above; egim is then a direction in the world. */
  const kutu = (i: number, p: any, n: any, m: number): any => {
    const w = pow(n.abs(), vec3(5)).toVar(); w.divAssign(w.x.add(w.y).add(w.z)); const q = p.div(m).toVar(), x = tara(i, q.yz), y = tara(i, q.xz.add(0.37)), z = tara(i, q.xy.add(0.71));
    return { renk: x.renk.mul(w.x).add(y.renk.mul(w.y)).add(z.renk.mul(w.z)), egim: vec3(0, x.egim.x, x.egim.y).mul(w.x).add(vec3(y.egim.x, 0, y.egim.y).mul(w.y)).add(vec3(z.egim, 0).mul(w.z)), boy: x.boy.mul(w.x).add(y.boy.mul(w.y)).add(z.boy.mul(w.z)), mat: x.mat.mul(w.x).add(y.mat.mul(w.y)).add(z.mat.mul(w.z)) };
  };
  /** Which way the surface itself faces, whatever its shading says: only so does a picture laid on from the side not run down a wall. */
  const yuzu = (p: any): any => normalize(cross(dFdx(p), dFdy(p))).toVar();
  /** A slow wandering between 0 and 1. */
  const ton = (x: any, dolu: number): any => mix(vec3(dot(x, vec3(0.3, 0.6, 0.1))), x, dolu);
  const tane = (q: any): any => fract(dot(floor(q), vec2(127.1, 311.7)).sin().mul(43758.55));
  /** Rock salt, a few millimetres a grain, each there or not; and the pale film of what has gone into the earth. */
  const tuzlu = (p: any, kalin: any, boy: any): any => {
    const q = p.xy.mul(240), g = tane(q), yeri = fract(q).sub(0.5).add(vec2(tane(q.add(7)), tane(q.add(19))).sub(0.5).mul(0.42)).toVar(), iri = tane(q.add(43)).mul(0.30).add(0.36), yuvar = smoothstep(iri, iri.mul(0.55), max(length(yeri), yeri.x.abs().add(yeri.y.abs()).mul(0.78))), g2 = tane(p.xy.mul(170).add(31)), film = dalgali(p.xy.mul(9)).mul(0.5).add(dalgali(p.xy.mul(31).add(5)).mul(0.5)), k = max(kalin.sub(0.07), 0).mul(film.mul(0.75).add(0.70)).toVar();
    // thick or thin it is grains, never a coat of paint: where they lie close the earth still shows between them
    return max(step(g, k.mul(0.95)).mul(step(0.01, k)).mul(yuvar).mul(g2.mul(0.45).add(0.55)), smoothstep(0.16, 0.80, k.mul(1.35).sub(boy.mul(0.42)).sub(g2.mul(0.16))).mul(tane(p.xy.mul(330)).mul(0.62).add(0.22))).mul(TUZ).clamp(0, 1);
  };

  const YAPRAKALTI = ayar('yaprakalti', 0.35);  // where real leaves lie thick, the picture of leaves under them is only their dark bed
  const CIGTON = ayar('cigton', 0.5);
  const ILKPURUZ = ayar('ilkpuruz', 0.8), ILKTON = ayar('ilkton', 0.85), ILKKABA = ayar('ilkkaba', 1.2), ILKYARIK = ayar('ilkyarik', 0.35);
  const YARIK = ayar('yarik', 0.85);  // where the old walls broke away in slabs the clay shows its own face
  const ALTTA = ayar('altta', 0.55);  // what lies under the loose leaves has rotted dark
  const TAZEPURUZ = ayar('tazepuruz', 1.15);  // loose earth scatters the light, only trodden clay gleams
  const TAZETON = ayar('tazeton', 1);
  const TAHTADA = ayar('tahtaton', 0.75);
  const yuzey = (): NodeMaterial => { const m = new NodeMaterial(); m.fog = false; m.lights = false; return m; };
  const ust = yuzey(), duvar = yuzey(), dip = yuzey(), su = yuzey(), tas = yuzey(), dam = yuzey(), tahta = yuzey(), taze = yuzey(), derinde = yuzey();
  dam.side = DoubleSide; duvar.side = DoubleSide; ust.side = DoubleSide;  // where a lip has folded over itself one would look through the ground
  derinde.fragmentNode = vec4(0); derinde.colorWrite = false; derinde.side = DoubleSide;
  const diki = (): any => normalize(varying(attribute('dik', 'vec4').xyz.mul(2).sub(1) as any)), eki = (): any => varying(attribute('ek', 'vec4') as any).toVar();

  ust.fragmentNode = isik.cikti(Fn(() => {
    const p = positionWorld.toVar(), uv_ = varying(attribute('uv', 'vec2') as any).toVar(), x = A.sample(uv_).toVar(), yerli = float(1).sub(step(0.5, varying(attribute('ek', 'vec4') as any).x)), y = B.sample(uv_).mul(yerli).toVar(), var_ = x.w.toVar(), nxy = x.xy.mul(2).sub(1).toVar();
    const duz = normalize(mix(diki(), vec3(nxy, sqrt(max(float(1).sub(dot(nxy, nxy)), 0.02))), var_)).toVar(), camurlu = y.x, taze_ = y.y, tuzu = y.z.mul(1.2).mul(0.42).mul(smoothstep(4, -4, p.x).mul(-0.9).add(1));
    const yaprak = tara(YAPRAK, p.xy.div(METRE[YAPRAK])), camur = tara(CAMUR, p.xy.div(METRE[CAMUR]).mul(vec2(-1, 1))), yuz = yuzu(p), kil_ = kutu(KIL, p, yuz, METRE[KIL]), tek = tara(TEK, p.yx.div(METRE[TEK]).mul(vec2(1, -1)));
    const l0 = smoothstep(0.52, 0.60, tek.boy).mul(smoothstep(0.30, 0.55, dalgali(p.xy.mul(1.9).add(3)))).toVar();  // where many have walked the leaves lie thinner, there is no edge to it
    const w = smoothstep(0.42, 0.60, camurlu.add(yaprak.boy.sub(camur.boy).mul(-0.55)).add(dalgali(p.xy.mul(2.7)).sub(0.5).mul(0.75)).add(l0.mul(-0.5))).toVar(), t = smoothstep(0.30, 0.55, taze_.add(kil_.boy.sub(0.5).mul(0.35)).add(dalgali(p.xy.mul(4.1).add(2)).sub(0.5).mul(0.3))).max(smoothstep(0.86, 0.62, yuz.z.abs())).max(w.mul(smoothstep(4, -4, p.x)).mul(ILKTOPRAK)).toVar();  // what is too steep to be painted from above is bare earth; round the first graves no soft mud is left between the leaves, only grit
    const renk = mix(yaprak.renk.mul(vec3(0.21, 0.27, 0.31)), camur.renk.mul(vec3(0.30, 0.27, 0.24)), w).mul(mix(float(1), ALTTA, smoothstep(3, 5, length(p.xy.sub(vec2(21.2, 143.65)))))).mul(mix(float(1), YAPRAKALTI, smoothstep(4, -4, p.x).mul(w.oneMinus()))).toVar(), egim = vec3(mix(yaprak.egim, camur.egim.mul(vec2(-0.6, 0.6)), w), 0).toVar(), mat = mix(yaprak.mat, camur.mat.mul(0.92), w).toVar(), boyu = mix(yaprak.boy, camur.boy, w).toVar();
    // whole leaves lie on it one by one, where the wind has left them
    const l = smoothstep(0.55, 0.62, tek.boy).mul(smoothstep(0.42, 0.60, dalgali(p.xy.mul(1.1).add(9)))).mul(taze_.mul(-0.7).add(1)).toVar();
    renk.assign(mix(renk, ton(tek.renk, 0.62).mul(vec3(0.30, 0.27, 0.24)).mul(mix(vec3(1, 1, 1), vec3(1.12, 0.92, 0.72).mul(TEKTON), smoothstep(4, -4, p.x))), l)); egim.assign(mix(egim, vec3(tek.egim.y.negate(), tek.egim.x, 0), l)); mat.assign(mix(mat, tek.mat.mul(0.85), l));
    const eskide = smoothstep(4, -4, p.x).toVar();  // round the first graves it has been trodden and rained on for forty years: darker, and packed
    renk.assign(mix(renk, ton(kil_.renk, KILTON).mul(vec3(0.33, 0.30, 0.28)).mul(mix(float(1), CIGTON, eskide)), t)); egim.assign(mix(egim, kil_.egim.mul(mix(float(1), float(0.7), eskide)), t)); mat.assign(mix(mat, kil_.mat.mul(mix(float(1), KURUSU, eskide)), t)); boyu.assign(mix(boyu, kil_.boy, t));
    // between leaves that lie on each other it is dark, and their upper edges catch the light
    renk.mulAssign(mix(smoothstep(0.05, 0.85, boyu).mul(OYUK).add(float(1.1).sub(OYUK.mul(0.5))), float(1), t.mul(0.6)));
    // under the spade's blade and close round it no light comes in
    const kr = p.sub(vec3(...KUREK.yer)).toVar(), boyda = dot(kr, vec3(...KUREK.uzun)), ende = dot(kr, vec3(...KUREK.yan)).abs(), disi = length(vec2(max(max(boyda.sub(-0.24), float(-0.504).sub(boyda)), 0), max(ende.sub(0.0865), 0))), golgede = exp(disi.div(-0.016)).mul(0.78).mul(kurekte).oneMinus().toVar(); renk.mulAssign(golgede);
    const tuz = tuzlu(p, tuzu, boyu).toVar(); renk.assign(mix(renk, vec3(0.30, 0.29, 0.275), tuz)); mat.assign(mix(mat, float(0.85), tuz));
    return isik.yere({ p, n: normalize(duz.add(egim.mul(KABARIK))), duz, renk: renk.mul(KOYU), puruz: mat.mul(PARLAK).clamp(mix(float(0.3), ILKMAT, eskide), 1), f0: vec3(0.025), gok: mix(float(1), x.z, var_).mul(boyu.mul(0.5).add(0.6)).clamp(0, 1).pow(ACIK), ay: AYDA }, [0.4, 0.4]);
  })());

  duvar.fragmentNode = isik.cikti(Fn(() => {
    const p = positionWorld.toVar(), duz = diki().toVar(), e = eki(), derin = e.x.mul(1.6).toVar(), son = smoothstep(0.35, 0.45, e.z).mul(smoothstep(0.65, 0.55, e.z)).toVar(), taban = smoothstep(0.7, 0.9, e.z).toVar(), sulu = e.w.toVar();
    // an old wall is so lumpy that each lump would call for its own picture: there the wall as a whole says from which side it is laid on
    const yassi = yuzu(p), yuz = normalize(mix(vec3(duz.xy.div(length(duz.xy).max(0.02)), mix(yassi.z.mul(0.45), smoothstep(DIKTE, 0.97, yassi.z), smoothstep(4, -4, p.x))), yassi, max(son, taban))).toVar(), kum = kutu(KIL, p.add(vec3(0, KAYIK, KAYIK.mul(0.6))), yuz, 1.0), kesik_ = kutu(KESIK, p, yuz, METRE[KESIK]), camur = kutu(CAMUR, p, yuz, METRE[CAMUR]);
    // black topsoil a spade deep, then clay, then clay that never dries
    const katman = mix(mix(vec3(0.22, 0.20, 0.18), vec3(0.48, 0.42, 0.37), smoothstep(0.05, 0.30, derin)), vec3(0.33, 0.29, 0.26), smoothstep(0.30, 1.0, derin));
    const renk = ton(kum.renk, KILTON).mul(katman).toVar(), egim = kum.egim.toVar(), mat = kum.mat.toVar(), boyu = kum.boy.toVar();
    // the last one was dug tonight: under the crumbling topsoil damp clay, sliced clean
    const temiz = smoothstep(0.46, 0.60, derin.mul(0.62).add(0.70).sub(dalgali(p.xy.mul(3.3).add(p.z.mul(5.1))).mul(0.5).add(0.25).mul(0.72)).add(kesik_.boy.sub(0.5).mul(0.15))).mul(son).mul(DILIM).toVar();
    renk.assign(mix(renk, kum.renk.mul(vec3(0.24, 0.215, 0.19)), son)); renk.assign(mix(renk, ton(kesik_.renk, 0.72).mul(vec3(0.22, 0.20, 0.185)), temiz)); egim.assign(mix(egim, kesik_.egim.mul(DUVAR), temiz)); mat.assign(mix(mat, kesik_.mat.mul(0.66), temiz)); boyu.assign(mix(boyu, kesik_.boy, temiz));
    const eski = max(son, taban).oneMinus().mul(smoothstep(0.22, 0.48, dalgali(vec2(p.x.add(p.y).mul(5.3), p.z.mul(9))).add(kesik_.boy.sub(0.5).mul(0.5)))).mul(YARIK).mul(mix(float(1), ILKYARIK, smoothstep(4, -4, p.x))).toVar(); renk.assign(mix(renk, ton(kesik_.renk, 0.6).mul(vec3(0.17, 0.148, 0.128)), eski)); egim.assign(mix(egim, kesik_.egim.mul(0.45), eski)); mat.assign(mix(mat, kesik_.mat.mul(0.8), eski)); boyu.assign(mix(boyu, kesik_.boy, eski));
    renk.assign(mix(renk, camur.renk.mul(vec3(0.27, 0.215, 0.165)), taban)); egim.assign(mix(egim, camur.egim, taban)); mat.assign(mix(mat, camur.mat.mul(0.75), taban));
    // the spade went down a hand's length at a time: each cut leaves a face a palm wide, a little hollow, and a crumbling ledge where it broke off
    const boyunca = select(duz.x.abs().greaterThan(duz.y.abs()), p.y, p.x).toVar(), sira = derin.div(0.26).add(dalgali(vec2(boyunca.mul(4.3), p.z.mul(2.1))).mul(1.5).add(boyunca.mul(0.8))).toVar(), kat = floor(sira), icinde = fract(sira).toVar(), yan = fract(boyunca.div(0.19).add(fract(kat.mul(0.618)))).sub(0.5).toVar();
    const kirik = smoothstep(0.80, 0.97, icinde.add(boyu.sub(0.5).mul(0.35))).toVar(), diz = smoothstep(0.42, 0.5, yan.abs()).mul(dalgali(p.xy.mul(7).add(p.z.mul(11)))).mul(0.45).toVar(), kesim = max(kirik.mul(smoothstep(0.25, 0.65, dalgali(vec2(boyunca.mul(6.1), p.z.mul(8.3))))), diz.mul(son)).mul(BEL).mul(float(1).sub(taban)).toVar();
    renk.mulAssign(kesim.mul(-0.55).add(1)); renk.mulAssign(tane(vec2(kat, floor(boyunca.div(0.19).add(fract(kat.mul(0.618)))))).mul(0.34).add(0.80));
    egim.addAssign(vec3(0, 0, icinde.sub(0.45).mul(-0.30)).mul(BEL)); egim.addAssign(select(duz.x.abs().greaterThan(duz.y.abs()), vec3(0, 1, 0), vec3(1, 0, 0)).mul(yan.mul(0.42)).mul(BEL).mul(son));
    // and the ground water has climbed into the clay: the nearer the bottom, the darker and the wetter
    const cekti = smoothstep(mix(float(0.02), float(0.55), son), mix(float(0.55), float(1.45), son), derin.add(dalgali(p.xy.mul(4.3).add(p.z)).mul(0.25))).mul(ISLAK).toVar();
    renk.mulAssign(cekti.mul(-0.62).add(1)); mat.assign(mix(mat, mat.mul(0.66), cekti));
    const nemde = mix(pow(sulu, 0.55).mul(0.80), sulu.mul(0.55), son); renk.mulAssign(nemde.oneMinus()).mulAssign(son.oneMinus().mul(smoothstep(0.05, 0.14, derin)).mul(-0.62).add(1)); mat.assign(mix(mat, mat.mul(mix(float(0.92), float(0.62), son)), sulu)); renk.mulAssign(mix(float(1), mix(DUVARTON.mul(0.62), DUVARTON, smoothstep(0.16, 0.34, derin.add(dalgali(p.xy.mul(5).add(p.z.mul(3))).mul(0.12)))), son));
    const agiz = smoothstep(0.10, 0.02, derin.add(dalgali(p.xy.mul(11)).sub(0.5).mul(0.05)).sub(son.mul(dalgali(p.xy.mul(7).add(p.z.mul(6))).mul(0.24)))).toVar(); renk.assign(mix(renk, ton(kum.renk, KILTON).mul(vec3(0.33, 0.30, 0.28)).mul(son.mul(-0.62).add(1)), agiz)); egim.assign(mix(egim, kum.egim, agiz)); mat.assign(mix(mat, kum.mat, agiz));  // the brim is still the ground round about
    const basta = max(son, taban).oneMinus().mul(smoothstep(4, -4, p.x)).toVar();  // the first small graves: wet black earth; from a man's height finer relief than this turns to fur
    // there the picture of gravel turns to fur on so low a wall: it is the scan of a cut bank that shows, dark and soaked a hand's breadth above the water
    const kesik2 = kutu(KESIK, p.add(vec3(0.31, 0.17, 0.43)), yuz, 1.1), kesigi = ton(kesik2.renk, 0.38).mul(vec3(0.225, 0.205, 0.185)).mul(smoothstep(0.05, 0.75, kesik2.boy).mul(0.75).add(0.3)).mul(smoothstep(0.25, 0.8, sulu.add(dalgali(p.xy.mul(9).add(p.z.mul(4))).sub(0.5).mul(0.3))).mul(-0.72).add(1));
    renk.assign(mix(renk, kesigi, basta.mul(ILKBOYA))); egim.assign(mix(egim, kesik2.egim, basta.mul(ILKBOYA)));
    return isik.yere({ p, n: normalize(duz.add(egim.mul(KABARIK).mul(mix(float(1), ILKKABA, basta)))), duz, renk: renk.mul(KOYU).mul(mix(vec3(1), vec3(1.0, 0.92, 0.84).mul(ILKTON).mul(sulu.mul(-0.45).add(1)), basta)), puruz: mix(mat.clamp(0.25, 1), mat.clamp(ILKPURUZ, 1), basta), f0: vec3(mix(float(0.022), float(0.032), max(temiz, sulu.mul(son)))).mul(basta.mul(-0.5).add(1)), gok: e.y.mul(boyu.mul(0.5).add(0.6)).clamp(0, 1), ay: float(1) }, [0.4, 0.4]);
  })());

  dip.fragmentNode = isik.cikti(Fn(() => {
    const p = positionWorld.toVar(), duz = diki().toVar(), e = eki(), iz = e.x, derin = e.z.sub(0.5).mul(0.12).add(SUDUZ).max(0).toVar(), nemli = e.w, camur = kutu(CAMUR, p, duz, METRE[CAMUR]!), su_ = smoothstep(0.0006, 0.0035, derin).toVar(), islak = smoothstep(-0.012, 0.0006, e.z.sub(0.5).mul(0.12).add(SUDUZ)).toVar(), egri = smoothstep(0.0012, 0.0085, derin).toVar();  // islak: the clay just above the water has drunk of it; egri: how the water climbs its bank before it lies level
    const renk = ton(camur.renk, 0.62).mul(vec3(0.50, 0.44, 0.38)).mul(iz.mul(IZDE.negate()).add(1.15)).mul(nemli.mul(-0.45).add(1)).mul(derin.mul(BULANIK).negate().exp()).toVar();
    const mat = max(camur.mat.mul(0.80).add(0.16).sub(iz.mul(0.08)).sub(nemli.mul(0.16)), 0.45), n = normalize(duz.add(camur.egim.mul(iz.mul(-0.10).add(0.95)).mul(KABARIK)));
    renk.mulAssign(islak.mul(-0.35).add(1));
    const titrek = vec3(dalgali(p.xy.mul(38).add(3)).sub(0.5), dalgali(p.yx.mul(43).add(8)).sub(0.5), 0).mul(TITREK).add(vec3(0, 0, 1)).add(vec3(halka(p.xy, HALKA[0]!).add(halka(p.xy, HALKA[1]!)), 0));  // it never lies quite still
    return isik.yere({ p, n: normalize(mix(n, titrek, egri)), duz: normalize(mix(duz, vec3(0, 0, 1), egri)), renk, puruz: mix(mix(mat, float(0.30), islak), float(0.07), su_), f0: vec3(0.032), gok: e.y.mul(camur.boy.mul(0.4).add(0.7)).clamp(0, 1), su: su_, ayna: AYNASU, dalgali: titrek.xy, ay: float(1) }, [0.4, 0.9], su_);
  })());

  // black ground water: what goes into it is swallowed; what it gives back is its own bank, the sky between the crowns and whoever bends over it
  su.fragmentNode = isik.cikti(Fn(() => {
    // where the look goes on off the water: against the bank as long as it has not climbed over the brim
    const icinde = varying(attribute('icinde', 'vec4') as any), yonu = varying(attribute('yonu', 'vec3') as any), g_ = positionWorld.sub(cameraPosition).toVar(), rx = dot(g_.xy, yonu.xy).toVar(), ry = g_.y.mul(yonu.x).sub(g_.x.mul(yonu.y)).toVar();
    const yol = min(max(icinde.z.sub(icinde.x.mul(sign(rx))), 0).div(max(rx.abs(), 1e-4)), max(icinde.w.sub(icinde.y.mul(sign(ry))), 0).div(max(ry.abs(), 1e-4))).toVar(), kirik = dalgali(positionWorld.xy.mul(21)).sub(0.5).mul(0.05).add(dalgali(positionWorld.xy.mul(57).add(5)).sub(0.5).mul(0.03)), kiyi = smoothstep(0.012, -0.022, yol.mul(g_.z.negate()).sub(yonu.z).add(kirik)).mul(KIYISI).toVar();
    const p = positionWorld.toVar();
    const egik = vec2(dalgali(p.xy.mul(13).add(vec2(saat.mul(0.31), 3))).sub(0.5), dalgali(p.yx.mul(15).add(vec2(8, saat.mul(0.27)))).sub(0.5)).mul(TITREK.mul(9)).toVar();  // the drops from its walls never let it lie quite still
    for (const h of adimda) {  // his step: three rings run out from where nobody has touched it
      const d = p.xy.sub(h.xy).toVar(), r = length(d).max(1e-3).toVar(), t = saat.sub(h.z).toVar(), on = t.mul(0.26);
      egik.addAssign(d.div(r).mul(sin(r.sub(on).mul(105))).mul(smoothstep(on.add(0.02), on.sub(0.01), r)).mul(exp(r.sub(on).abs().div(-0.14))).mul(exp(t.max(0).mul(-0.9))).mul(select(t.greaterThan(0).and(t.lessThan(6)), ADIMDA, 0)));
    }
    return isik.yere({ p, n: normalize(vec3(egik, 1)), duz: vec3(0, 0, 1), renk: vec3(0.006, 0.006, 0.005), puruz: float(0.06), f0: vec3(0.02), gok: kiyi.mul(-0.94).add(1).mul(mix(float(0.85), SUGOK, smoothstep(4, -4, p.x))), su: kiyi.mul(-0.94).add(1), ayna: AYNASU.mul(2.5), dalgali: egik, ay: float(1) }, [0.4, 1], float(1));
  })());

  // the house: rubble walls out of one real wall's scan, whose stones stand out as far as it says; the pictures lie as the house stands, not as the shore does
  const [[ca, sa]] = say.don, evde = (n: any): any => vec3(n.x.mul(ca).add(n.y.mul(sa)), n.y.mul(ca).sub(n.x.mul(sa)), n.z), kiyida = (n: any): any => vec3(n.x.mul(ca).sub(n.y.mul(sa)), n.x.mul(sa).add(n.y.mul(ca)), n.z);
  /** Where a corner stone stands out of the wall by a hand's breadth its narrow sides are black with soot and moss: no moon draws a bright line there. 1 on such a side, 0 on what faces outward. */
  const EVLER = [[-10, 12, -2, 12], [12, 32, 0, 8], [-18, -7, -13, -2], [-14, -8, 15, 21], [18, 24, -14, -8]] as const;
  const yanda = (q: any, n: any): any => EVLER.reduce((top: any, [x0, x1, y0, y1]) => {
    const ox = max(float(x0).sub(q.x), q.x.sub(x1)).toVar(), oy = max(float(y0).sub(q.y), q.y.sub(y1)).toVar(), dx = step(-0.012, ox), dy = step(-0.012, oy), yakin = step(max(ox, oy), 0.16).mul(max(dx, dy));
    return max(top, yakin.mul(smoothstep(0.85, 0.45, max(n.x.abs().mul(dx), n.y.abs().mul(dy)))));
  }, float(0));
  tas.fragmentNode = isik.cikti(Fn(() => {
    const p = positionWorld.toVar(), duz = diki().toVar(), e = eki(), q = evde(p).add(vec3(...say.at, -5.62)).toVar(), s = kutu(MOLOZ, q, evde(duz), METRE[MOLOZ]), nemli = e.z.oneMinus().toVar(), dar = yanda(q, evde(duz)).toVar(), bahcede = step(0.75, e.x), sacak = smoothstep(3.7, 4.9, q.z).mul(step(12, q.x)).mul(-0.55).add(1).toVar();  // under the eaves neither sky nor moon comes in
     // dar: the narrow side of a stone that stands out
    const egim = kiyida(s.egim), leke = dalgali(q.xy.add(q.z.mul(vec2(0.7, 0.4))).mul(0.7)), renk = ton(s.renk, 0.8).mul(vec3(0.34, 0.33, 0.32)).mul(leke.mul(0.45).add(0.75)).mul(nemli.mul(-0.45).add(1)).mul(smoothstep(0.06, 0.55, s.boy).mul(0.82).add(0.18)).mul(e.w.mul(-0.96).add(1)).mul(dar.mul(-0.45).add(1)).mul(sacak).mul(smoothstep(0.55, 0.0, q.z.sub(1.0).sub(leke.mul(0.7))).mul(bahcede.oneMinus()).mul(-0.45).add(1)).toVar();  // the foot of the house drinks the ground
    return isik.yere({ p, n: normalize(duz.add(egim.mul(TASTA))), duz, renk, puruz: s.mat.mul(nemli.mul(-0.25).add(1)).clamp(0.3, 1), f0: vec3(0.03), gok: e.y.mul(s.boy.mul(0.6).add(0.5)).clamp(0, 1), ay: dar.mul(-0.88).add(1).sub(bahcede.mul(0.6)).mul(sacak) }, [0.4, 0.4]);
  })());
  // its tiles and its boards: their pictures lie along them
  dam.fragmentNode = isik.cikti(Fn(() => {
    const p = positionWorld.toVar(), duz = diki().toVar(), e = eki(), at = varying(attribute('uv', 'vec2') as any).sub(0.5).mul(32).toVar(), kat = e.x.mul(255 / 32).round().toInt(), kiremit = step(e.x.mul(255 / 32), 6.5).toVar();
    const r = (R.sample(at) as any).depth(kat).xyz, b_ = (S.sample(at) as any).depth(kat).toVar(), yan = vec3(duz.y.negate(), duz.x, 0).toVar(), uz = yan.length().toVar(), sag = mix(vec3(ca, sa, 0), yan.div(max(uz, 1e-3)), step(0.05, uz)).toVar(), ust_ = cross(duz, sag);
    const egim = sag.mul(b_.x.mul(2).sub(1)).add(ust_.mul(b_.y.mul(2).sub(1))), leke = dalgali(p.xy.mul(0.9));
    const renk = mix(ton(r, 0.7).mul(vec3(0.42, 0.41, 0.40)), ton(r, 0.55).mul(vec3(0.24, 0.25, 0.25)).mul(leke.mul(0.7).add(0.6)), kiremit).mul(smoothstep(0, 0.4, b_.z).mul(0.5).add(0.5)).mul(e.w.mul(-0.96).add(1));
    return isik.yere({ p, n: normalize(duz.add(egim.mul(TASTA))), duz, renk, puruz: b_.w.clamp(0.3, 1), f0: vec3(0.03), gok: e.y.mul(b_.z.mul(0.5).add(0.6)).clamp(0, 1), ay: float(1) }, [0.4, 0.4]);
  })());

  // the graves closed: earth that lay in the dark an hour ago, black and wet, broken by no foot; between its clods no light comes in
  taze.fragmentNode = isik.cikti(Fn(() => {
    const p = positionWorld.toVar(), duz = diki().toVar(), e = eki(), yuz = duz, kil_ = kutu(KIL, p, yuz, METRE[KIL]), iri = kutu(KIL, p.mul(1.9).add(1.7), yuz, METRE[KIL]), nemli = e.w.toVar(), ufak = kil_.boy.mul(0.6).add(tane(p.xy.mul(90)).mul(0.4)); If(e.x.lessThan(ufak.mul(0.85)), () => { Discard(); });  // it ends in crumbs, not in a line
    const kesik_ = kutu(CAMUR, p.mul(1.15).add(0.4), yuz, METRE[CAMUR]);  // spaded earth: slick where the blade went, crumbs between
    const leke = dalgali(p.xy.mul(2.3).add(p.z.mul(3))).toVar();
    const boyu = kesik_.boy.mul(0.65).add(iri.boy.mul(0.35)).toVar(), kilde = smoothstep(0.52, 0.70, leke.add(iri.boy.sub(0.5).mul(0.6))).toVar();  // what came up from below lies among the topsoil in lighter lumps
    const renk = mix(ton(kesik_.renk, 0.35).mul(vec3(0.27, 0.25, 0.235)), ton(kil_.renk, 0.2).mul(vec3(0.15, 0.135, 0.12)), kilde.mul(0.75)).mul(smoothstep(0.10, 0.75, boyu).mul(0.85).add(0.22)).mul(nemli.mul(-0.45).add(1.1)).mul(TAZETON).toVar();
    return isik.yere({ p, n: normalize(duz.add(mix(kesik_.egim, kil_.egim, kilde.mul(0.75)).mul(KABARIK)).add(iri.egim.mul(0.4))), duz, renk, puruz: mix(kesik_.mat, kil_.mat, kilde).mul(nemli.mul(-0.18).add(TAZEPURUZ)).clamp(0.82, 1), f0: vec3(0.010), gok: e.y.mul(boyu.mul(0.6).add(0.55)).clamp(0, 1), ay: AYDA.mul(1.6) }, [0.4, 0.4]);
  })());

  // the forty boards: one weathered plank of a real scan each, its grain up the board; where a year was cut out of the edge the wood is younger, and the foot has drunk the ground
  tahta.fragmentNode = isik.cikti(Fn(() => {
    const p = positionWorld.toVar(), duz = diki().toVar(), e = eki(), at = varying(attribute('uv', 'vec2') as any).sub(0.5).mul(32).toVar(), r = (R.sample(at) as any).depth(int(7)).xyz, b_ = (S.sample(at) as any).depth(int(7)).toVar();
    const uzun = normalize(vec3(0, 0, 1).sub(duz.mul(duz.z)).add(vec3(1e-3, 0, 0))).toVar(), enine = cross(duz, uzun), egim = uzun.mul(b_.x.mul(2).sub(1)).add(enine.mul(b_.y.mul(2).sub(1))), yuk = e.z.mul(0.8).toVar(), leke = dalgali(p.xz.mul(vec2(9, 4)).add(p.y.mul(7))).toVar();
    const camurlu = max(smoothstep(0.34, 0.03, yuk.add(leke.sub(0.5).mul(0.16))), smoothstep(6.86, 6.62, p.z.add(leke.sub(0.5).mul(0.22))).mul(smoothstep(4, -4, p.x))).toVar(), taze = e.w.mul(b_.z.mul(0.4).add(0.6)), renk = ton(r, 0.85).mul(vec3(1.05, 1.0, 0.93)).mul(leke.mul(0.5).add(0.72)).mul(smoothstep(0, 0.35, b_.z).mul(0.6).add(0.4)).mul(TAHTADA).toVar();
    renk.mulAssign(e.x.mul(255 / 224).min(1)); renk.assign(mix(renk, vec3(0.30, 0.21, 0.125).mul(b_.z.mul(0.5).add(0.6)).mul(TAHTADA), taze.mul(0.7))); renk.assign(mix(renk, mix(renk.mul(0.35).add(vec3(0.020, 0.015, 0.010)), renk.mul(0.26).add(vec3(0.0024, 0.0019, 0.0013)), smoothstep(4, -4, p.x)), camurlu));
    return isik.yere({ p, n: normalize(duz.add(egim.mul(TASTA))), duz, renk, puruz: b_.w.mul(camurlu.mul(-0.35).add(0.95)).clamp(0.3, 1), f0: vec3(0.035), gok: e.y.mul(b_.z.mul(0.4).add(0.7)).clamp(0, 1), ay: float(1) }, [0.4, 0.4]);
  })());

  const usttekiler = karolar(zemin, zeminHam, ust, derinde), cukurlar = karolar(cukur, cukurHam, duvar, derinde), killer = karolar(kil, kilHam, dip, derinde), hepsi = [usttekiler, cukurlar, killer, karolar(ev, evHam, tas, derinde), karolar(cati, catiHam, dam, derinde), karolar(orman, ormanHam, ust, derinde), karolar(kalas, kalasHam, tahta, derinde), karolar(yatik, yatikHam, tahta, derinde), karolar(kapak, kapakHam, taze, derinde)];
  /** Whether his thirty-nine graves are closed: then the mounds and the lying boards are there, else the standing ones; the fortieth board stands either way. */
  let kapandi = false; const acikken = hepsi[6]!, kapaliyken = hepsi.slice(7);
  const kapat = (evet: boolean): void => { kapandi = evet; }, gorunur = (h: typeof acikken): boolean => (h === acikken ? !kapandi : kapandi || !kapaliyken.includes(h));
  const nokta: number[] = [], icinde: number[] = [], yonu: number[] = [], PAY = 0.0847, ucgen: number[] = [], k = new Vector2();
  for (const [, x, y, z, aci, yu, yv] of sular.su) { const bas = nokta.length / 3; for (const [i, j] of [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const) { k.set(i * yu, j * yv).rotateAround(new Vector2(), aci); nokta.push(x + k.x, y + k.y, z); icinde.push(i * yu, j * yv, yu - PAY, yv - PAY); yonu.push(Math.cos(aci), Math.sin(aci), 6.62 - z); } ucgen.push(bas, bas + 1, bas + 2, bas, bas + 2, bas + 3); }
  const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(nokta), 3)); g.setAttribute('icinde', new BufferAttribute(new Float32Array(icinde), 4)); g.setAttribute('yonu', new BufferAttribute(new Float32Array(yonu), 3)); g.setIndex(ucgen); const suyu = new Mesh(g, su); suyu.frustumCulled = false; suyu.renderOrder = 2; suyu.name = 'su';
  const hucreler = hucreKur({ isik, kutu, evde: (n) => evde(n), at: say.at as unknown as [number, number], don: [ca, sa], saat, tas: MOLOZ, tahta: 7, metre: [...METRE, 1, 1] }), dokulen = dokulenKur({ isik, kutu, kil: KIL, mezar: sonuncu });
  return { nesneler: [...hepsi.flatMap((h) => h.nesneler), suyu, ...hucreler.nesneler, dokulen.nesne], dokulen, mum: hucreler.mum, mumYanar: hucreler.yanar, kurekte, adimda, kapat, var: hepsi.flatMap((h) => h.golgelik.map(() => () => gorunur(h))), golgelik: hepsi.flatMap((h) => h.golgelik), ortalar: hepsi.flatMap((h) => h.parcalar.map((x) => x.orta)), sec: (...q: Parameters<typeof usttekiler.sec>): void => { for (const h of hepsi) if (gorunur(h)) h.sec(...q); else for (const o of h.nesneler) o.visible = false; }, kare, saat };
}
