// The ground of the forest road: the old cart track with its two ruts, out of the scan of real tyre tracks, trodden mud and wet leaves; and the floor of the wood on both sides of it.
// The look is blender/kaba/yol.py and orman.py (layered_ground) once more.
import { BufferAttribute, BufferGeometry, ClampToEdgeWrapping, DataTexture, FloatType, Mesh, NearestFilter, NodeMaterial, RGBAFormat, RepeatWrapping, Vector3, type Texture } from 'three/webgpu';
import { ayar } from '../goruntu/deneme.ts';
import { kesik } from '../goruntu/kesik.ts';
import { Discard, Fn, If, abs, attribute, cameraPosition, clamp, dFdx, dFdy, dot, float, floor, length, select, sign, ivec2, min, interleavedGradientNoise, int, max, mix, normalize, positionWorld, screenCoordinate, smoothstep, sqrt, step, texture, uniform, varying, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import { hamResim } from '../kiyi/resim.ts';
import { ikili, json } from '../kiyi/kok.ts';
import { karolar, type Parca } from './karo.ts';
import { surunmeKur } from './surunme.ts';

const METRE = [4.0, 1.3, 8.0, 3.0] as const, IZDE = [0.715, 0.66 / 0.76] as const;  // over how many metres each scan repeats: leaves, mud, tracks, the wood's mud; where in the third the best pair of tracks lies, and how much narrower it is laid
const ORTADA = 0.8, ORMANDA = ayar('ormanda', 2.0), KIYIDA = ayar('kiyida', 0.022), YUZEN = ayar('yuzen', 0.3), DOLAR = ayar('dolar', 0.014), SIGDA = ayar('sigda', 0.027);  // how far the clods reach up through the shallow water, in metres; how many of the leaves swim
const KABARIK = ayar('kabarik', 0.9), KOYU = ayar('koyu', 1), PARLAK = ayar('parlak', 0.62), AYSIZ = ayar('aysiz', 0.97), YAPRAK = ayar('yaprak', 1), TACTA = ayar('tacta', 0.10);

export async function zeminKur(isik: any, v: string) {
  const [say, liste, ham, p_, n_, t_] = await Promise.all([json(`${v}yol_ham.json`), json<Parca[]>(`${v}yol_serit.json`), ikili(`${v}yol_serit.bin`), ikili(`${v}toprak_p.bin`), ikili(`${v}toprak_n.bin`), ikili(`${v}toprak_t.bin`)]);
  const [en, boy, satir] = [say.en, say.boy, say.satir] as [number, number, number];
  const levha = async (ad: string, tam = false): Promise<Texture> => { const t = await hamResim(v + ad, en, boy, 1, false, false, tam); t.wrapS = t.wrapT = ClampToEdgeWrapping; t.anisotropy = 16; return t; };
  const tarama = async (ad: string, renk: boolean): Promise<Texture> => { const t = await hamResim(v + ad, 2048, 2048, 4, renk); t.wrapS = t.wrapT = RepeatWrapping; t.anisotropy = 16; return t; };
  const [a, b, c, renkler, bicimler] = await Promise.all([levha('yol_a.bin'), levha('yol_b.bin'), levha('yol_c.bin'), tarama('zemin_renk.bin', true), tarama('zemin_bicim.bin', false)]);
  const A = texture(a), B = texture(b), C = texture(c), R = texture(renkler), S = texture(bicimler), kare = uniform(0);

  // the bearers' bare feet (iz_yap.py): what one print looks like, and where each lies: four files, a step every half metre
  const [izSay, izYer] = await Promise.all([json<{ n: number; adim: number; boy: [number, number] }>(`${v}iz.json`), ikili(`${v}iz_yer.bin`)]), izBir = await hamResim(`${v}iz_resim.bin`, 512, 256, 1, false), izListe = new DataTexture(new Float32Array(izYer), izSay.n, 8, RGBAFormat, FloatType);
  izBir.wrapS = izBir.wrapT = ClampToEdgeWrapping; izBir.anisotropy = 8; izListe.minFilter = izListe.magFilter = NearestFilter; izListe.needsUpdate = true;
  const izOku = texture(izBir), IZ = ayar('iz', 1);
  /** What a foot has done to the mud at p: egim its walls, ic how far inside it one is, z how deep, su water standing in it, golge how much of the lantern's light gets down there. */
  const basilan = (p: any, s: any, u: any): any => {
    const sira = select(u.lessThan(-0.825), 0, select(u.lessThan(0), 1, select(u.lessThan(0.825), 2, 3))), j = int(floor(s.div(izSay.adim))).clamp(0, izSay.n - 1), a = (texture(izListe) as any).load(ivec2(j, int(sira).mul(2))).toVar(), b = (texture(izListe) as any).load(ivec2(j, int(sira).mul(2).add(1))).toVar();
    const egim = vec2(0).toVar(), ic = float(0).toVar(), z = float(0).toVar(), su = float(0).toVar(), golge = float(1).toVar(), duz = float(0).toVar(), d = p.xy.sub(a.xy).toVar(), boy = vec2(...izSay.boy);
    const kaba = max(length(dFdx(p.xy)), length(dFdy(p.xy))).mul(512 / izSay.boy[0]).max(1).log2().toVar(), don = (q: any): any => vec2(q.x.mul(a.z).add(q.y.mul(a.w)), q.y.mul(a.z).sub(q.x.mul(a.w)).mul(sign(b.x)));  // the left foot is the right one's mirror
    If(b.w.greaterThan(0.5).and(length(d).lessThan(0.19)), () => {
      const q = don(d).div(abs(b.x)).toVar(), bak = cameraPosition.sub(p).toVar(), yatik = don(bak.xy).div(max(bak.z, 0.15)).clamp(-3, 3).toVar(), derinlik = (at: any): any => (izOku.sample(at.div(boy).add(0.5)) as any).level(kaba).z.sub(0.5).div(12.5).mul(b.y);
      const g = q.toVar(); for (let k = 0; k < 3; k++) g.assign(q.add(yatik.mul(min(derinlik(g), 0))));  // one looks down into it, past its near rim
      const x = (izOku.sample(g.div(boy).add(0.5)) as any).level(kaba).toVar(), h = x.z.sub(0.5).div(12.5).mul(b.y).toVar(), e_ = x.xy.mul(2).sub(1).mul(3).mul(b.y).toVar(), e = e_.div(length(e_).mul(0.9).add(1)).toVar(), en = e.y.mul(sign(b.x));
      egim.assign(vec2(e.x.mul(a.z).sub(en.mul(a.w)), e.x.mul(a.w).add(en.mul(a.z)))); ic.assign(x.w); z.assign(h);
      const seviye = b.y.mul(-0.0157).mul(float(1).sub(b.z)); su.assign(smoothstep(0.0012, -0.0004, h.sub(seviye)).mul(step(0.05, b.z)).mul(x.w));
      const L = isik.fenerler[0].yer.sub(p).toVar(), l = don(L.xy).toVar(), uz = max(length(l), 0.01).toVar(), dik = L.z.div(uz), yon = l.div(uz).toVar();
      duz.assign(smoothstep(0.19, 0.11, length(d)));
      for (const o of [0.012, 0.028, 0.055]) golge.assign(min(golge, smoothstep(0.004, -0.001, derinlik(g.add(yon.mul(o))).sub(max(h, seviye.mul(step(0.05, b.z)).sub(step(b.z, 0.05)))).sub(dik.mul(o)))));
      golge.assign(mix(float(1), golge, smoothstep(6, 3, uz).mul(smoothstep(0, 0.03, L.z))));
    });
    return { egim, duz: duz.mul(IZ), ic: ic.mul(IZ), z, su: su.mul(IZ), golge: mix(float(1), golge, IZ) };
  };

  const SIK = ayar('basik', 0.9), SIKTA = ayar('sikta', 0.30), YATAR = ayar('yatar', 0.88);
  /** Where so many have gone behind each other the mud is trodden flat: a file's path, a foot and a half wide (the same places as in iz_yap.py). */
  const yol = (s: any, u: any): any => {
    const k = select(u.lessThan(-0.825), float(0), select(u.lessThan(0), float(1), select(u.lessThan(0.825), float(2), float(3)))).toVar(), orta = select(abs(u).lessThan(0.825), float(0.46), float(1.19)), w = dalgali(vec2(s.mul(1.3), u.mul(4))).sub(0.5).mul(0.16);
    const gider = s.mul(0.75).add(k.mul(7)).sin().mul(0.5).add(s.mul(0.31).add(k.mul(3.1)).add(1).sin().mul(0.35)).add(s.mul(1.7).add(k).sin().mul(0.25));
    return smoothstep(0.34, 0.18, abs(abs(u).sub(orta)).add(w)).mul(max(smoothstep(-0.55, -0.2, gider), smoothstep(56, 61, s).mul(smoothstep(80, 75, s)))).mul(smoothstep(34, 46, s)).mul(SIK);
  };
  /** One of the scans as it lies there: its colour, which way it leans (metres up per metre east and north), how high its grains stand, how dull it is. */
  const tara = (i: number, at: any): any => { const x = (R.sample(at) as any).depth(int(i)).xyz, y = (S.sample(at) as any).depth(int(i)).toVar(); return { renk: x, egim: y.xy.mul(2).sub(1), boy: y.z, mat: y.w }; };
  /** Leaves, twice over each other, turned, so that no leaf is found again four metres on. */
  const yapraklar = (p: any): any => {
    const q = vec2(p.x.mul(0.788).sub(p.y.mul(0.616)), p.x.mul(0.616).add(p.y.mul(0.788))), s = tara(0, p.div(METRE[0])), t = tara(0, q.div(METRE[0] * 0.83).add(vec2(0.37, 0.61)));
    const w = smoothstep(0.42, 0.58, dalgali(p.mul(0.23)).add(s.boy.sub(t.boy).mul(-0.5))).toVar(), don = vec2(t.egim.x.mul(0.788).add(t.egim.y.mul(0.616)), t.egim.y.mul(0.788).sub(t.egim.x.mul(0.616)));
    return { renk: mix(s.renk, t.renk, w), egim: mix(s.egim, don, w), boy: mix(s.boy, t.boy, w), mat: mix(s.mat, t.mat, w) };
  };
  /** A slow wandering between 0 and 1. */
  const dalgali = (q: any): any => q.x.mul(1.7).add(q.y.mul(0.6)).sin().mul(q.y.mul(1.3).sub(q.x.mul(0.8)).add(1.3).sin()).mul(0.25).add(q.x.mul(3.1).sub(q.y.mul(2.3)).add(0.7).sin().mul(q.y.mul(3.7).add(q.x.mul(1.9)).sin()).mul(0.25)).add(0.5);
  const ton = (x: any, dolu: number): any => mix(vec3(max(x.x, max(x.y, x.z))), x, dolu);
  /** A relief that leans by `e` on a ground that faces `n`. */
  const egil = (n: any, e: any, k: any): any => normalize(n.sub(vec3(e.mul(k), 0)));

  const serit = new NodeMaterial(), toprak = new NodeMaterial(), derinde = new NodeMaterial();
  for (const m of [serit, toprak, derinde]) { m.fog = false; m.lights = false; }
  const basan = uniform(new Vector3(1e6, 0, 0.42));  // where one of the dead stands, and how wide the hem lies: water drips there, and little light gets under it
  serit.fragmentNode = isik.cikti(Fn(() => {
    const p = positionWorld.toVar(), uv_ = varying(attribute('uv', 'vec2') as any).toVar(), x = A.sample(uv_).toVar(), q = B.sample(uv_).toVar(), z = C.sample(uv_).toVar();
    const nxy = x.xy.mul(2).sub(1).toVar(), duz = normalize(vec3(nxy, sqrt(max(float(1).sub(dot(nxy, nxy)), 0.02)))).toVar();
    // where on the road: metres along it and to its left
    const px = uv_.x.mul(en), kol = step(304, px).toVar(), u = px.sub(kol.mul(304)).sub(1.5).mul(say.adim).sub(3), s = uv_.y.mul(boy).sub(0.5).add(kol.mul(satir)).mul(say.adim);
    const yaprak = yapraklar(p.xy), camur = tara(1, p.xy.div(METRE[1])), izde = tara(2, vec2(s.div(METRE[2]), float(IZDE[0]).add(u.mul(IZDE[1]).div(METRE[2]))));
    // leaves lie in the mud wherever nobody has trodden: each to its own edge, not as a haze
    const ciplak = smoothstep(0.36, 0.64, q.x.sub(smoothstep(0.40, 0.22, abs(u)).mul(0.55)).add(yaprak.boy.sub(camur.boy).mul(-0.45)).add(dalgali(p.xy.mul(2.1)).sub(0.5).mul(0.25))).toVar(), izli = q.y.toVar(), islak = q.z.toVar(), derin = q.w.mul(say.derin).toVar();
    derin.addAssign(smoothstep(6, 20, length(cameraPosition.sub(p))).mul(DOLAR));  // the tyres' small clods stand out of it near by; far off one sees the water whole
    If(z.x.lessThan(kesik(interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238))), 0, 0.5).add(yaprak.boy.oneMinus().mul(0.45)).add(0.02)), () => { Discard(); });
    const iz = basilan(p, s, u), basik = yol(s, u).toVar(), yatik = normalize(mix(duz, vec3(0, 0, 1), basik.mul(YATAR))).toVar(); ciplak.assign(max(max(ciplak, iz.ic), basik)); izli.mulAssign(float(1).sub(iz.ic)); islak.assign(max(islak, clamp(iz.z.div(-0.016), 0, 1)));  // a sole presses leaves and clods flat, and water seeps into it
    const etek = length(p.xy.sub(basan.xy)).div(basan.z).toVar(), altinda = smoothstep(0.75, 1.55, etek).toVar(); islak.assign(max(islak, smoothstep(2.4, 1.2, etek)));
    const renk = ton(mix(mix(yaprak.renk, camur.renk, ciplak), izde.renk.mul(1.15), izli), 0.55).mul(mix(vec3(0.36, 0.32, 0.27), vec3(0.17, 0.150, 0.127), islak)).mul(KOYU).toVar();
    const egim = mix(mix(yaprak.egim, camur.egim, ciplak), vec2(0), izli).toVar(), boyu = mix(yaprak.boy, camur.boy, ciplak), kuru = mix(mix(yaprak.mat, camur.mat, ciplak), izde.mat, izli);
    egim.assign(egim.mul(max(max(iz.ic.mul(0.8), iz.duz.mul(0.6)), basik).oneMinus()).add(iz.egim.mul(IZ)));
    // the bank has slid and been trodden into the ruts: the water's edge runs in and out with the clods and with every hand's breadth of the way
    const kiyi = boyu.sub(0.38).mul(KIYIDA).add(dalgali(p.xy.mul(3.1)).sub(0.42).mul(KIYIDA.mul(0.75))).add(dalgali(p.xy.mul(8.7).add(3)).sub(0.45).mul(KIYIDA.mul(0.35))).toVar();
    // round every edge a hand's breadth of mud has drunk itself full: dark and slippery, so that the water does not begin at a cut line
    const icmis = smoothstep(-0.016, 0.004, derin.sub(kiyi)).mul(smoothstep(0.04, 0.30, z.y)).toVar();
    const su = smoothstep(0.0, SIGDA, derin.sub(kiyi)).mul(smoothstep(0.30, 0.70, z.y.add(boyu.sub(0.5).mul(0.5)))).toVar();
    // leaves that swim on it, each to its own edge: the topmost ones of the litter's scan
    const yuzen = smoothstep(0.60, 0.66, yaprak.boy.add(dalgali(p.xy.mul(0.9).add(7)).sub(0.62).mul(0.5))).mul(su).mul(YUZEN).toVar(); su.mulAssign(float(1).sub(yuzen));
    // shallow water stands in the lowest places of the wet mud as well
    const orta = smoothstep(0.44, 0.26, abs(u)).toVar();  // the crown between the ruts: no wheel presses it, litter lies there and dulls it
    const golcuk = smoothstep(0.62, 0.9, islak).mul(smoothstep(0.42, 0.22, boyu)).mul(smoothstep(0.93, 0.985, duz.z)).mul(orta.mul(-0.9).add(0.9)).mul(iz.ic.oneMinus()).toVar(), ortulu = max(max(su, golcuk), iz.su).toVar();
    const puruz = mix(kuru.mul(mix(float(1), PARLAK, islak.mul(orta.mul(-ORTADA).add(1)))).mul(icmis.mul(-0.35).add(1)).max(basik.mul(SIKTA)).add(isik.mat.mul(0.5)), float(0.06), ortulu).clamp(0.05, 1), n = egil(yatik, egim, KABARIK.mul(isik.mat.mul(-0.4).add(1)).mul(float(1).sub(ortulu.mul(0.8))));
    renk.assign(mix(renk, ton(yaprak.renk, 0.7).mul(vec3(0.24, 0.20, 0.16)).mul(KOYU), yuzen)); egim.assign(mix(egim, yaprak.egim.mul(0.6), yuzen));
    renk.mulAssign(mix(vec3(1), vec3(0.62, 0.60, 0.56), icmis)).mulAssign(mix(vec3(1), vec3(0.42, 0.40, 0.34).mul(derin.mul(-26).exp()), ortulu));
    renk.mulAssign(iz.golge.mul(0.8).add(0.2)).mulAssign(altinda.mul(0.6).add(0.4));
    return isik.yere({ p, n: normalize(mix(n, vec3(0, 0, 1), smoothstep(0.15, 0.85, ortulu))), duz: normalize(mix(yatik, vec3(0, 0, 1), su)), renk, puruz, f0: vec3(mix(float(0.022), float(0.032), islak)).mul(iz.golge.mul(0.85).add(0.15)).mul(altinda.mul(0.75).add(0.25)), gok: x.w.mul(clamp(iz.z.mul(22).add(1), 0.45, 1)).mul(altinda.mul(0.8).add(0.2)), far: x.z, ay: mix(max(basik.mul(0.92), AYSIZ).oneMinus(), float(1), smoothstep(0.92, 1, ortulu)), su: ortulu }, [0.55, 1], ortulu, AYSIZ);
  })());
  const yerin = (p: any, dik: any): any => {
    const yaprak = yapraklar(p.xy), camur = tara(3, p.xy.div(METRE[3])), w = smoothstep(0.45, 0.55, dalgali(p.xy.mul(0.31)).add(camur.boy.sub(yaprak.boy).mul(0.35)).sub(0.14)).mul(YAPRAK).toVar(), tumsek = vec2(p.x.mul(2.9).add(p.y.mul(1.1)).sin(), p.y.mul(3.3).sub(p.x.mul(0.7)).sin()).mul(0.07);
    return { renk: ton(mix(yaprak.renk, camur.renk.mul(ORMANDA), w), 0.7).mul(vec3(0.27, 0.245, 0.21)).mul(KOYU), n: egil(dik, mix(yaprak.egim, camur.egim, w).add(tumsek), KABARIK), puruz: max(mix(yaprak.mat, camur.mat, w), 0.72), gok: mix(yaprak.boy, camur.boy, w).mul(0.5).add(0.5) };
  };
  /** So much of the moon comes down through the crowns: a fleck here and there. */
  const benek = (p: any): any => smoothstep(0.50, 0.74, dalgali(p.xy.mul(0.9))).mul(0.45).add(TACTA);
  toprak.fragmentNode = isik.cikti(Fn(() => {
    const p = positionWorld.toVar(), dik = normalize(varying(attribute('normal', 'vec3') as any)).toVar(), Y = yerin(p, dik);
    return isik.yere({ p, n: Y.n, duz: dik, renk: Y.renk, puruz: Y.puruz, f0: vec3(0.02), gok: Y.gok, ay: benek(p) }, [0.3, 0.3]);
  })());
  derinde.fragmentNode = vec4(0); derinde.colorWrite = false;

  // the strip in tiles of four metres, each in five finenesses; for the lamps only its shape, a hand lower, so that it does not stand in its own light
  const { parcalar, sec } = karolar(liste, ham, serit), surunme = await surunmeKur(isik, v, { tara, yerin, benek, dalgali, ton, egil, camurda: METRE[1], derinde });
  const g = new BufferGeometry(); g.setAttribute('position', new BufferAttribute(new Float32Array(p_), 3)); g.setAttribute('normal', new BufferAttribute(new Float32Array(n_), 3)); g.setIndex(new BufferAttribute(new Uint32Array(t_), 1));
  const yer = new Mesh(g, toprak); yer.frustumCulled = false; yer.renderOrder = 3; yer.name = 'toprak';
  const golgelik = [new Mesh(g, derinde), ...parcalar.map(({ orgu }) => new Mesh(orgu[2]!.geometry, derinde))];
  for (const [i, o] of golgelik.entries()) { if (i) { o.position.copy(parcalar[i - 1]!.orgu[2]!.position); o.scale.copy(parcalar[i - 1]!.orgu[2]!.scale); } o.position.z -= 0.07; o.frustumCulled = false; o.updateMatrixWorld(); }
  return { nesneler: [yer, ...parcalar.flatMap((x) => x.orgu), ...surunme.nesneler], golgelik: [...golgelik, ...surunme.golgelik], sec: (...k: Parameters<typeof sec>): void => { sec(...k); surunme.sec(...k); }, kare, basan, C: say.C as [number, number][], T: say.T as [number, number][], her: say.her as number };
}
