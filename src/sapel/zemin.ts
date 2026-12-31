// The ground of the chapel path: a hollow way trodden by three generations of men under a load, cut down between two banks of earth, with water standing where it dips; and the wood's own floor on both sides of it.
// The look is blender/kaba/sapel_yolu.py once more.
import { ClampToEdgeWrapping, DoubleSide, NodeMaterial, RepeatWrapping, Vector3, type Mesh, type PerspectiveCamera, type Texture } from 'three/webgpu';
import { ayar } from '../goruntu/deneme.ts';
import { Discard, Fn, If, attribute, cross, dFdx, dFdy, dot, exp, float, int, length, max, min, mix, normalize, positionWorld, pow, select, sin, smoothstep, sqrt, step, texture, uniform, varying, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import { ikili, json } from '../kiyi/kok.ts';
import { hamResim } from '../kiyi/resim.ts';
import { karolar, type Karo } from '../mezar/karo.ts';

const YAPRAK = 0, CAMUR = 1, KIL = 2, KESIK = 3, TEK = 4, MOLOZ = 5, DOSEK = 8, BOY = 2048, KAT = 9;  // the scans in the stack: rotted leaves, trodden mud, dug earth, a cut bank, whole leaves lying one by one, a wall of rough stone; behind the tiles and boards, last years' bracken fallen over itself (araclar/sapel/dosek.py)
const METRE = [1.55, 1.3, 1.3, 1.0, 1.6, 3.0] as const, DOSEKTE = 1.8;  // over how many metres each of them repeats
const KABARIK = ayar('kabarik', 1.1), KOYU = ayar('koyu', 1), PARLAK = ayar('parlak', 1), ACIK = ayar('acik', 1), OYUK = ayar('oyuk', 1.1), YAPRAKTON = ayar('yaprakton', 1), CAMURTON = ayar('camurton', 1), BANKTON = ayar('bankton', 0.62), BULANIK = ayar('bulanik', 60), DALGALI = ayar('dalga', 0.02), AYNASU = ayar('aynasu', 2.4), TEKTE = ayar('tekte', 1), ISLAKTA = ayar('islakta', 0.36), IZDE = ayar('izde', 1), EVTON = ayar('evton', 0.12), DOSEKTON = ayar('dosekton', 0.42), SERILI = ayar('serili', 0.5), ASILI = ayar('asili', 0.68), ALTTA = ayar('altta', 0.5);
const IZ_EN = 3.6;  // metres one picture of footprints covers
/** A slow wandering between 0 and 1. */
const dalgali = (q: any): any => q.x.mul(1.7).add(q.y.mul(0.6)).sin().mul(q.y.mul(1.3).sub(q.x.mul(0.8)).add(1.3).sin()).mul(0.25).add(q.x.mul(3.1).sub(q.y.mul(2.3)).add(0.7).sin().mul(q.y.mul(3.7).add(q.x.mul(1.9)).sin()).mul(0.25)).add(0.5);
const ton = (x: any, dolu: number): any => mix(vec3(dot(x, vec3(0.3, 0.6, 0.1))), x, dolu);

/** `taslar`: where the seven stones stand; round each of them the bearers' bare feet are printed as long as a coffin stands on it. */
export async function zeminKur(isik: any, v: string, taslar: readonly { yer: readonly [number, number, number] }[]) {
  const [say, zemin, zeminHam, orman, ormanHam] = await Promise.all([json<{ en: number; boy: number; kose: [number, number]; adim: number }>(`${v}yer.json`), json<Karo[]>(`${v}zemin.json`), ikili(`${v}zemin.bin`), json<Karo[]>(`${v}orman.json`), ikili(`${v}orman.bin`)]);
  const [ev, tas_, tasHam, cati, catiHam, izler] = await Promise.all([json<{ don: [[number, number], [number, number]]; at: [number, number] }>(`${v}ev.json`), json<Karo[]>(`${v}tas_ev.json`), ikili(`${v}tas_ev.bin`), json<Karo[]>(`${v}cati.json`), ikili(`${v}cati.bin`), hamResim(`${v}iz.bin`, 4096, 2048, 1, false)]); izler.wrapS = izler.wrapT = ClampToEdgeWrapping; izler.anisotropy = 8;
  const levha = async (ad: string): Promise<Texture> => { const t = await hamResim(v + ad, say.en, say.boy, 1, false); t.wrapS = t.wrapT = ClampToEdgeWrapping; t.anisotropy = 16; return t; };
  const tarama = async (ad: string, renk: boolean): Promise<Texture> => { const t = await hamResim(v + ad, BOY, BOY, KAT, renk); t.wrapS = t.wrapT = RepeatWrapping; t.anisotropy = 16; return t; };
  const [a, b, renkler, bicimler] = await Promise.all([levha('yer_a.bin'), levha('yer_b.bin'), tarama('zemin_renk.bin', true), tarama('zemin_bicim.bin', false)]);
  const A = texture(a), B = texture(b), R = texture(renkler), S = texture(bicimler), Z = texture(izler), basili = taslar.map(() => uniform(0)), kare = uniform(0), saat = uniform(0), adimda = [uniform(new Vector3(0, 0, -99)), uniform(new Vector3(0, 0, -99))];
  /** One of the scans as it lies there: its colour, which way its grain faces, how high it stands, how dull it is. */
  const tara = (i: number, at: any): any => { const x = (R.sample(at) as any).depth(int(i)).xyz, y = (S.sample(at) as any).depth(int(i)).toVar(); return { renk: x, egim: y.xy.mul(2).sub(1), boy: y.z, mat: y.w }; };
  /** The same from the three sides, for what is too steep to be painted from above; egim is then a direction in the world. */
  const kutu = (i: number, p: any, n: any, m: number): any => {
    const w = pow(n.abs(), vec3(5)).toVar(); w.divAssign(w.x.add(w.y).add(w.z)); const q = p.div(m).toVar(), x = tara(i, q.yz), y = tara(i, q.xz.add(0.37)), z = tara(i, q.xy.add(0.71));
    return { renk: x.renk.mul(w.x).add(y.renk.mul(w.y)).add(z.renk.mul(w.z)), egim: vec3(0, x.egim.x, x.egim.y).mul(w.x).add(vec3(y.egim.x, 0, y.egim.y).mul(w.y)).add(vec3(z.egim, 0).mul(w.z)), boy: x.boy.mul(w.x).add(y.boy.mul(w.y)).add(z.boy.mul(w.z)), mat: x.mat.mul(w.x).add(y.mat.mul(w.y)).add(z.mat.mul(w.z)) };
  };
  /** Leaves, twice over each other, turned, so that no leaf is found again two metres on. */
  const yapraklar = (p: any): any => {
    const q = vec2(p.x.mul(0.788).sub(p.y.mul(0.616)), p.x.mul(0.616).add(p.y.mul(0.788))), s = tara(YAPRAK, p.div(METRE[YAPRAK])), t = tara(YAPRAK, q.div(METRE[YAPRAK] * 0.83).add(vec2(0.37, 0.61)));
    const w = smoothstep(0.42, 0.58, dalgali(p.mul(0.33)).add(s.boy.sub(t.boy).mul(-0.5))).toVar(), don = vec2(t.egim.x.mul(0.788).add(t.egim.y.mul(0.616)), t.egim.y.mul(0.788).sub(t.egim.x.mul(0.616)));
    return { renk: mix(s.renk, t.renk, w), egim: mix(s.egim, don, w), boy: mix(s.boy, t.boy, w), mat: mix(s.mat, t.mat, w) };
  };
  const yuzey = (): NodeMaterial => { const m = new NodeMaterial(); m.fog = false; m.lights = false; return m; };
  const ust = yuzey(), derinde = yuzey(); ust.side = DoubleSide; derinde.fragmentNode = vec4(0); derinde.colorWrite = false; derinde.side = DoubleSide;

  ust.fragmentNode = isik.cikti(Fn(() => {
    const p = positionWorld.toVar(), uv_ = varying(attribute('uv', 'vec2') as any).toVar(), disari = step(0.5, varying(attribute('ek', 'vec4') as any).x).toVar(), icte = disari.oneMinus().toVar(), x = A.sample(uv_).toVar(), y = B.sample(uv_).mul(icte).toVar(), nxy = x.xy.mul(2).sub(1).toVar();
    const duz = normalize(mix(vec3(nxy, sqrt(max(float(1).sub(dot(nxy, nxy)), 0.02))), varying(attribute('dik', 'vec4').xyz.mul(2).sub(1) as any), disari)).toVar(), acik = mix(x.z, float(0.9), disari).toVar(), kesit = x.w.mul(icte).toVar(), camurlu = y.x.toVar(), islak = y.y.toVar(), derin = y.z.mul(0.10).toVar();
    If(disari.greaterThan(0.5).and(min(p.xy.sub(vec2(...say.kose)), vec2(say.kose[0] + say.en * say.adim, say.kose[1] + say.boy * say.adim).sub(p.xy)).toVar().x.min(min(p.y.sub(say.kose[1]), float(say.kose[1] + say.boy * say.adim).sub(p.y))).greaterThan(0.25)), () => { Discard(); });  // the coarse floor ends where the fine one begins
    const yuz = normalize(cross(dFdx(p), dFdy(p))).toVar(), duzde = yapraklar(p.xy), yanda = kutu(DOSEK, p, yuz, DOSEKTE), serili = tara(DOSEK, vec2(p.x.mul(0.94).add(p.y.mul(0.34)), p.y.mul(0.94).sub(p.x.mul(0.34))).div(DOSEKTE)), yokus = smoothstep(0.95, 0.84, yuz.z.abs()).toVar();
    const yaprak = { renk: mix(duzde.renk, yanda.renk, yokus), egim: mix(vec3(duzde.egim, 0), yanda.egim, yokus), boy: mix(duzde.boy, yanda.boy, yokus), mat: mix(duzde.mat, yanda.mat, yokus) }, camurda = tara(CAMUR, p.xy.div(METRE[CAMUR]).mul(vec2(-1, 1))), camurYan = kutu(CAMUR, p, yuz, METRE[CAMUR]), kil_ = kutu(KIL, p, yuz, METRE[KIL]), kesik_ = kutu(KESIK, p.add(0.4), yuz, METRE[KESIK]), tek = tara(TEK, p.yx.div(METRE[TEK]).mul(vec2(1, -1)));
    const camur = { renk: mix(camurda.renk, camurYan.renk, yokus), egim: mix(vec3(camurda.egim.mul(vec2(-0.75, 0.75)), 0), camurYan.egim.mul(0.75), yokus), boy: mix(camurda.boy, camurYan.boy, yokus), mat: mix(camurda.mat, camurYan.mat, yokus) };
    // rotted leaves lie wherever nobody treads and the rain does not wash them off
    const renk = ton(yaprak.renk, 0.42).mul(vec3(0.30, 0.262, 0.205)).mul(dalgali(p.xy.mul(0.8)).mul(0.5).add(0.72)).mul(YAPRAKTON).toVar(), egim = vec3(yaprak.egim).toVar(), mat = yaprak.mat.toVar(), boyu = yaprak.boy.toVar();
    // under the bracken lies what was bracken last year and the year before; on the banks it hangs down over the earth
    const dosekli = smoothstep(0.62, 0.40, dalgali(p.xy.mul(0.55).add(5)).add(serili.boy.sub(0.5).mul(-0.35)).add(0.5).sub(SERILI)).max(yokus).mul(smoothstep(0.45, 0.2, camurlu)).toVar(), dyan = dosekli.mul(yokus).mul(taslar.slice(2).reduce((a: any, q) => a.min(smoothstep(1.1, 2.3, length(p.xy.sub(vec2(q.yer[0], q.yer[1]))))), float(1))).toVar();  // round the stones the bank is trodden bare
    renk.assign(mix(renk, mix(serili.renk, yanda.renk, yokus).mul(DOSEKTON).mul(mix(vec3(0.86, 0.95, 1.05), vec3(0.50, 0.62, 0.72), yokus)).mul(dalgali(p.xy.mul(0.6).add(3)).mul(0.6).add(0.65)), dosekli)); egim.assign(mix(egim, mix(vec3(serili.egim.x.mul(0.94).sub(serili.egim.y.mul(0.34)), serili.egim.y.mul(0.94).add(serili.egim.x.mul(0.34)), 0), yanda.egim, yokus), dosekli)); mat.assign(mix(mat, float(0.86), dosekli)); boyu.assign(mix(boyu, mix(serili.boy, yanda.boy, yokus), dosekli));
    // the cut bank: bare earth, darker where it broke off, with leaves caught on every ledge
    const dik = smoothstep(0.94, 0.78, yuz.z.abs()), t = smoothstep(0.34, 0.60, kesit.add(kil_.boy.sub(0.5).mul(0.35)).add(dalgali(p.xy.mul(3.1).add(2)).sub(0.5).mul(0.4)).sub(smoothstep(0.55, 0.62, yaprak.boy).mul(0.22).mul(dik.oneMinus()))).max(dik.mul(0.9)).mul(dyan.mul(smoothstep(0.66, 0.44, dalgali(p.xy.mul(1.3).add(p.z.mul(1.7)).add(4)).add(yanda.boy.sub(0.5).mul(-0.5)).add(0.5).sub(ASILI))).oneMinus()).toVar(), yarik = smoothstep(0.40, 0.65, dalgali(p.xy.mul(2.3).add(p.z.mul(4))).add(kesik_.boy.sub(0.5).mul(0.4))).mul(dik).toVar();
    renk.assign(mix(renk, mix(ton(kil_.renk, 0.7).mul(vec3(0.34, 0.30, 0.265)), ton(kesik_.renk, 0.65).mul(vec3(0.23, 0.20, 0.175)), yarik).mul(BANKTON), t)); egim.assign(mix(egim, mix(kil_.egim, kesik_.egim.mul(0.7), yarik), t)); mat.assign(mix(mat, mix(kil_.mat, kesik_.mat, yarik), t)); boyu.assign(mix(boyu, mix(kil_.boy, kesik_.boy, yarik), t));
    // where they trod: mud, packed, and trodden into it whatever fell
    const w = smoothstep(0.36, 0.62, camurlu.add(boyu.sub(camur.boy).mul(-0.4)).add(dalgali(p.xy.mul(2.7)).sub(0.5).mul(0.35))).toVar();
    renk.assign(mix(renk, ton(camur.renk, 0.75).mul(vec3(0.30, 0.265, 0.235)).mul(CAMURTON), w)); egim.assign(mix(egim, camur.egim, w)); mat.assign(mix(mat, camur.mat.mul(0.95), w)); boyu.assign(mix(boyu, camur.boy, w));
    // the bearers' bare feet, pressed in only since the coffin stands there
    const izi = vec4(0).toVar(), at = vec2(0).toVar(), var_ = float(0).toVar();
    taslar.forEach((q, i) => { const o = p.xy.sub(vec2(q.yer[0], q.yer[1])).div(IZ_EN).add(0.5).toVar(), ic_ = step(max(o.x.sub(0.5).abs(), o.y.sub(0.5).abs()), 0.49).mul(basili[i]!); var_.addAssign(ic_); at.addAssign(o.add(vec2(i % 4, Math.floor(i / 4))).div(vec2(4, 2)).mul(ic_)); });
    var_.mulAssign(smoothstep(0.86, 0.95, duz.z));  // no foot is set on the side of a bank
    const iz = Z.sample(at).toVar(), izx = (Z.sample(at.add(vec2(1 / 4096, 0))) as any).toVar(), izy = (Z.sample(at.add(vec2(0, 1 / 2048))) as any).toVar(); izi.assign(iz.mul(var_.clamp(0, 1)).mul(IZDE));
    // whole leaves lie on it one by one, where the wind has left them
    const l = smoothstep(0.55, 0.62, tek.boy).mul(smoothstep(0.40, 0.62, dalgali(p.xy.mul(1.1).add(9)))).mul(max(w, t.mul(0.5))).mul(smoothstep(0.75, 0.9, yuz.z.abs())).mul(TEKTE).mul(izi.y.mul(-1.6).add(1).max(0)).toVar();
    renk.assign(mix(renk, ton(tek.renk, 0.7).mul(vec3(0.34, 0.29, 0.25)), l)); egim.assign(mix(egim, vec3(tek.egim.y.negate(), tek.egim.x, 0), l)); mat.assign(mix(mat, tek.mat.mul(0.85), l));
    // it has rained for days: dark where it is soaked, and only standing water shines
    renk.mulAssign(smoothstep(0.05, 0.85, boyu).mul(OYUK).add(float(1.1).sub(OYUK.mul(0.5)))); const nem = smoothstep(0.15, 0.85, islak.add(boyu.oneMinus().sub(0.5).mul(0.35))).toVar(); renk.mulAssign(nem.mul(-0.58).add(1)); mat.assign(mix(mat, float(ISLAKTA), nem.mul(0.8)));
    const izde = smoothstep(0.05, 0.35, izi.x).toVar(), izEgim = vec3(izx.x.sub(iz.x).sub(izx.z.sub(iz.z)), izy.x.sub(iz.x).sub(izy.z.sub(iz.z)), 0).mul(var_.clamp(0, 1)).mul(11);  // four centimetres over three and a half millimetres
    renk.assign(mix(renk, ton(camur.renk, 0.75).mul(vec3(0.20, 0.175, 0.155)), izi.y.mul(0.92))); mat.assign(mix(mat, float(0.30), izi.y.mul(0.8))); egim.mulAssign(izde.mul(-0.8).add(1)); renk.mulAssign(izde.mul(-0.72).add(1)); islak.assign(max(islak, izi.y)); derin.addAssign(smoothstep(0.18, 0.55, izi.x).mul(0.009));  // black water has run into the deepest of them
    const su = smoothstep(0.0008, 0.005, derin.sub(boyu.sub(0.5).mul(0.006)).add(l.mul(-0.01))).toVar(); renk.mulAssign(exp(derin.mul(BULANIK).negate()).mul(su).add(su.oneMinus()));
    const halka = vec2(0).toVar();
    for (const h of adimda) { const d = p.xy.sub(h.xy).toVar(), r = length(d).max(1e-3).toVar(), g = saat.sub(h.z).toVar(), on = g.mul(0.26); halka.addAssign(d.div(r).mul(sin(r.sub(on).mul(105))).mul(smoothstep(on.add(0.02), on.sub(0.01), r)).mul(exp(r.sub(on).abs().div(-0.14))).mul(exp(g.max(0).mul(-0.9))).mul(select(g.greaterThan(0).and(g.lessThan(6)), 0.10, 0))); }
    // what hangs in the air keeps the sky off the ground below it
    const altta = (() => { const q = taslar.at(-1)!, d = p.xy.sub(vec2(q.yer[0], q.yer[1])).toVar(), u = d.x.mul(-0.972).add(d.y.mul(0.236)), k = d.x.mul(0.236).add(d.y.mul(0.972)); return exp(u.mul(u).div(-1.7).sub(k.mul(k).div(0.42))).mul(ALTTA).mul(basili.at(-1)!).oneMinus(); })();
    const titrek = vec2(dalgali(p.xy.mul(13).add(vec2(saat.mul(0.31), 3))).sub(0.5), dalgali(p.yx.mul(15).add(vec2(8, saat.mul(0.27)))).sub(0.5)).mul(DALGALI).add(halka).toVar();
    return isik.yere({ p, n: normalize(mix(duz.add(egim.mul(KABARIK)).add(izEgim), vec3(titrek, 1), su)), duz: normalize(mix(duz, vec3(0, 0, 1), su)), renk: renk.mul(KOYU), puruz: mix(mat.mul(PARLAK).clamp(0.34, 1), float(0.06), su), f0: vec3(0.024), gok: acik.mul(boyu.mul(0.5).add(0.6)).clamp(0, 1).pow(ACIK).mul(altta), su, ayna: AYNASU, dalgali: titrek, ay: float(1) }, [0.4, 0.9], su);
  })());

  // the house, black against the sky when he looks back: its walls of rough stone, its tiles and boards (src/mezar/zemin.ts draws them from near)
  const [[ca, sa]] = ev.don, evde = (n: any): any => vec3(n.x.mul(ca).add(n.y.mul(sa)), n.y.mul(ca).sub(n.x.mul(sa)), n.z), kiyida = (n: any): any => vec3(n.x.mul(ca).sub(n.y.mul(sa)), n.x.mul(sa).add(n.y.mul(ca)), n.z), duvar = yuzey(), dam = yuzey(); duvar.side = dam.side = DoubleSide;
  const ekte = (): any => varying(attribute('ek', 'vec4') as any), dikte = (): any => normalize(varying(attribute('dik', 'vec4').xyz.mul(2).sub(1) as any));
  duvar.fragmentNode = isik.cikti(Fn(() => {
    const p = positionWorld.toVar(), duz = dikte().toVar(), e = ekte().toVar(), q = evde(p).add(vec3(...ev.at, -5.62)).toVar(), s = kutu(MOLOZ, q, evde(duz), METRE[MOLOZ]), leke = dalgali(q.xy.add(q.z.mul(vec2(0.7, 0.4))).mul(0.7));
    const renk = ton(s.renk, 0.8).mul(vec3(0.34, 0.33, 0.32)).mul(leke.mul(0.45).add(0.6)).mul(smoothstep(0.06, 0.55, s.boy).mul(0.82).add(0.18)).mul(e.w.mul(-0.96).add(1)).mul(mix(EVTON, float(0.75), smoothstep(163, 167, p.y)));  // the garden wall is near enough to be stone
    return isik.yere({ p, n: normalize(duz.add(kiyida(s.egim).mul(1.7))), duz, renk, puruz: s.mat.mul(0.85).clamp(0.3, 1), f0: vec3(0.03), gok: e.y.mul(s.boy.mul(0.6).add(0.5)).clamp(0, 1), ay: float(1) }, [0.4, 0.4]);
  })());
  dam.fragmentNode = isik.cikti(Fn(() => {
    const p = positionWorld.toVar(), duz = dikte().toVar(), e = ekte().toVar(), uv_ = varying(attribute('uv', 'vec2') as any).sub(0.5).mul(32).toVar(), kat = e.x.mul(255 / 32).round().toInt(), kiremit = step(e.x.mul(255 / 32), 6.5), r = (R.sample(uv_) as any).depth(kat).xyz, b_ = (S.sample(uv_) as any).depth(kat).toVar();
    const renk = mix(ton(r, 0.7).mul(vec3(0.42, 0.41, 0.40)), ton(r, 0.55).mul(vec3(0.24, 0.25, 0.25)), kiremit).mul(smoothstep(0, 0.4, b_.z).mul(0.5).add(0.5)).mul(e.w.mul(-0.96).add(1)).mul(EVTON);
    return isik.yere({ p, n: duz, duz, renk, puruz: b_.w.clamp(0.3, 1), f0: vec3(0.03), gok: e.y.mul(b_.z.mul(0.5).add(0.6)).clamp(0, 1), ay: float(1) }, [0.4, 0.4]);
  })());

  const hepsi = [karolar(zemin, zeminHam, ust, derinde), karolar(orman, ormanHam, ust, derinde), karolar(tas_, tasHam, duvar, derinde), karolar(cati, catiHam, dam, derinde)];
  let sira = 0;
  return {
    nesneler: hepsi.flatMap((h) => h.nesneler) as Mesh[], golgelik: hepsi[0]!.golgelik, uzakta: [...hepsi[2]!.golgelik, ...hepsi[3]!.golgelik], ortalar: hepsi[0]!.parcalar.map((q) => q.orta), kare, saat,
    sec: (kamera: PerspectiveCamera, boy: number, arka: Vector3): void => { for (const h of hepsi) h.sec(kamera, boy, arka); },
    /** The feet of those who carried it are printed round these stones. */
    izler: (var__: readonly number[]): void => { basili.forEach((u, i) => { u.value = var__.includes(i + 1) ? 1 : 0; }); },
    /** His step in a puddle: rings run out from it. */
    halka: (x: number, y: number): void => { adimda[sira++ % 2]!.value.set(x, y, saat.value as number); },
  };
}
