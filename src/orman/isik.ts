// The light of the forest road on whatever stands there: the headlight he has left behind him, with the shadows of all that stands in it; the moon through the crowns; two lanterns; and what the water in the ruts mirrors.
import { Vector3, Vector4 } from 'three/webgpu';
import { ayar, sordu } from '../goruntu/deneme.ts';
import { Fn, If, abs, dFdx, dFdy, cameraPosition, clamp, dot, exp, exp2, float, floor, fract, int, interleavedGradientNoise, ivec2, length, log2, max, min, mix, normalize, outputStruct, pow, property, reflect, screenCoordinate, select, sin, smoothstep, sqrt, texture, uniform, uniformArray, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import { AY_RENK, GECE_RENK, suyunAynasi, yansit, type Yuzey } from '../kiyi/isik.ts';
import type { Sahne } from '../kiyi/sis.ts';

const GLASS = 0.07, YANKI = ayar('yanki', 0.075), GOK = ayar('gok', 0.10), CEVRE = ayar('cevre', 1), DALGA = ayar('dalga', 0.008), GOLGELI = ayar('golgeli', 1), AYNADA = ayar('aynada', 1), AYNASI = ayar('aynasi', 0.75), GOVDEDE = ayar('govdede', 0.45), DIBI = ayar('dibi', 0.17), SISTE = ayar('fenersis', 0.10);  // the radius of the headlight's glass; the share of a flame's light that comes back from round about; the sky over the wood; the fog's glow; how softly the light falls right at a lantern's foot, where the flame is no point (m²); what the fog takes of it on every metre

/** onceki: the last picture in the light of the scene, with how far one saw in it: what lies in the water is looked up there. */
export function isikKur(sahne: Sahne, sis: any, golge: { far: (p: any, n: any) => any; ay: (p: any, n: any) => any }, fenerler: readonly any[], onceki: any) {
  const lamba = sis.lamba as Vector3, aya = new Vector3(...(sahne.ay as [number, number, number])).normalize(), renk = uniform(new Vector3(...(sahne.lamba.renk as [number, number, number]))), gece = uniform(1), kare = uniform(0), camTavan = uniform(6e4);
  const uzaklik = (p: any): any => log2(length(cameraPosition.sub(p)));
  /** What one sees from p along r, as far as it is in the last picture: the way is followed in ever longer steps until it runs behind something. Where nothing is met, what lies that way at the end. */
  const gorunen = Fn(([p, r_, dagilir]: any) => {
    const a = interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238))).toVar(), b = interleavedGradientNoise(screenCoordinate.yx.add(kare.mul(3.217)).add(31.7)).toVar(), r = normalize(r_.add(vec3(a.sub(0.5), b.sub(0.5), 0).mul(dagilir))).toVar();
    const t = a.mul(0.6).add(0.7).mul(0.16).toVar(), buldu = float(0).toVar(), out = vec3(0).toVar(), son = vec3(0).toVar(), sonda = float(0).toVar();
    for (let i = 0; i < 15; i++) {
      const d = p.add(r.mul(t)).sub(sis.yer).toVar(), u = sis.nerede(d).toVar(), k = max(u.x.sub(0.5).abs(), u.y.sub(0.5).abs()), icinde = select(dot(d, sis.arka).lessThan(-0.05), smoothstep(0.5, 0.46, k), float(0)).toVar();
      If(buldu.lessThan(0.5).and(icinde.greaterThan(0)), () => {
        const L = onceki.sample(u).level(0).toVar(), fark = length(d).sub(exp2(L.a)).toVar();
        son.assign(L.xyz); sonda.assign(icinde);
        If(fark.greaterThan(0).and(fark.lessThan(t.mul(0.7).add(0.15))), () => { out.assign(L.xyz.mul(icinde)); buldu.assign(1); sonda.assign(icinde); });
      });
      t.mulAssign(1.52);
    }
    return vec4(select(buldu.greaterThan(0.5), out, son.mul(sonda)), sonda);
  });
  const parla = (Y: any, vw: any, l: any, en: any, y: Yuzey, n: any): any => { const o = yansit(Y, vw, l, en), g = float(y.gecir ?? 0); return y.gecir ? o.mul(float(1).sub(g)).add(Y.renk.mul(g.div(Math.PI)).mul(max(dot(n, l).negate(), 0))) : o; };

  /** The light a surface sends to the eye. goz: where that is; uzagi: how far off as a power of two, where that is known better. */
  const isikla = (y: Yuzey, goz: any = cameraPosition, uzagi?: any): any => {
    const p = y.p.toVar(), n = normalize(y.n).toVar(), duz = (y.duz ?? y.n).toVar(), acik = (y.gok ?? float(1)).toVar(), s = sis.gezen(p).toVar(), v = normalize(goz.sub(p)).toVar(), gecer = y.gecir ? float(y.gecir).greaterThan(0) : float(0).greaterThan(1), sari = float(y.sarar ?? 0), r = p.sub(vec3(lamba)).toVar(), uzak = length(r).toVar(), l = r.div(uzak).negate().toVar();
    const Y: Yuzey = { p, n, nd: y.nd ? normalize(y.nd).toVar() : undefined, renk: y.renk.toVar(), puruz: y.puruz.toVar(), f0: vec3(y.f0).toVar(), egik: float(y.egik ?? 1), kat: y.kat };
    const far = Y.renk.mul(s.x).mul(CEVRE).mul(acik).toVar();
    If(r.y.greaterThan(0.02).and(gecer.or(dot(duz, l).greaterThan(-0.08))), () => {
      const gelen = sis.huzme(r).mul(sahne.lamba.guc * 4 * Math.PI).mul(exp(sis.gecilen(r).negate())).mul(y.far ?? float(1)).toVar();
      If(gelen.greaterThan(1e-5), () => { gelen.mulAssign(sis.gecen(r)).mulAssign(golge.far(p, duz)); far.addAssign(parla(Y, v, l, float(GLASS).div(uzak), y, n).add(y.isilti ?? float(0)).mul(gelen)); });
    });
    const kalan = Y.renk.mul(vec3(...AY_RENK).mul(s.y).add(vec3(...GECE_RENK).mul(GOK).mul(s.w.mul(0.7).add(0.3)).mul(n.z.mul(0.35).add(0.65)))).mul(acik).toVar();
    kalan.addAssign(parla(Y, v, vec3(aya), float(0.0046), y, n).mul(s.z.mul(4 * Math.PI)).mul(golge.ay(p, duz)).mul(y.ay ?? float(1)).mul(vec3(...AY_RENK)));
    // what of the bright fog stands behind a thin leaf: none where one looks down on it against the dark ground, less with the moon at one's back
    if (y.ardi) kalan.addAssign(Y.renk.mul(vec3(...AY_RENK)).mul(s.y).mul(y.ardi).mul(sis.yaprakta).mul(smoothstep(0.46, 0.06, v.z).mul(0.88).add(0.12)).mul(mix(float(0.35), float(1), pow(dot(v.xy, vec2(aya.x / Math.hypot(aya.x, aya.y), aya.y / Math.hypot(aya.x, aya.y))).mul(-0.5).add(0.5).max(0), 2))).mul(mix(float(0.40), float(1.15), pow(float(1).sub(abs(dot(n, v))).max(0), 2))));
    const yakinda = vec3(0).toVar();
    if (!y.fenersiz) for (const [i, f] of fenerler.entries()) {
      const fr = p.sub(f.yer).toVar(), f2 = dot(fr, fr).add(1e-4).toVar(), fd = sqrt(f2).toVar(), fl = fr.div(fd).negate().toVar(), bu = vec3(0).toVar(), guc = max(f.guc.mul(4 * Math.PI).div(f2.add(y.yakin ? y.yakin ** 2 : DIBI).add(i ? 0 : sis.alisir)).mul(exp(fd.mul(SISTE).negate())).sub(0.004), 0).toVar();
      bu.addAssign(Y.renk.mul(YANKI.div(Math.PI)).mul(max(f.guc.mul(4 * Math.PI).div(f2.add(0.25)).sub(0.004), 0)).mul(max(dot(n, fl).mul(0.66).add(0.34), 0.03)).mul(acik));
      if (y.dolgu && !i) bu.addAssign(Y.renk.mul(y.dolgu / Math.PI).mul(sis.elkis.mul(sis.elkis)).mul(max(f.guc.mul(4 * Math.PI).div(f2.add(0.12)).sub(0.004), 0)).mul(pow(max(dot(n, v).mul(0.75).add(0.25), 0), 1.5)).mul(acik));
      If(guc.greaterThan(0).and(gecer.or(dot(duz, fl).greaterThan(sari.negate().sub(0.08)))), () => {
        guc.mulAssign(f.acik(fl.negate())).mulAssign(mix(float(1), i ? f.golge(fr.add(duz.mul(0.02))) : f.golge(fr.add(duz.mul(0.004)), y.yakin || y.soner ? 12 : 4, duz), GOLGELI)); if (y.yakin && !i) guc.mulAssign(sis.elkis);
        if (y.soner) guc.mulAssign(smoothstep(-0.08 - ((y.sarar as number | undefined) ?? 0), y.soner, dot(duz, fl)));  // seen close, the light must die away round the edge, not stop at it
        const Z = y.sarar ? { ...Y, n: normalize(n.add(fl.mul(sari))) } : Y;
        bu.addAssign(parla(Z, v, fl, float(0.012).div(fd), y, n).add(y.isilti ? y.isilti.mul(0.35) : float(0)).mul(guc));
      });
      yakinda.addAssign(bu.mul(f.renk));
    }
    const out = far.mul(renk).add(kalan.mul(gece)).add(yakinda).toVar();
    if (y.su) If(y.su.greaterThan(0.01), () => {  // the ruts have filled with bog water: it shows the wood, the fog and whoever stands there, and trembles a little
      const ince = exp(length(goz.sub(p)).mul(-0.28)).toVar();  // what is finer than a picture point far off is not drawn there
      const dalga = vec2(sin(p.x.mul(5.3).add(p.y.mul(2.1)).add(sis.zaman.mul(0.7))).add(sin(p.x.mul(-31).add(p.y.mul(23)).add(sis.zaman.mul(1.9))).mul(ince)), sin(p.y.mul(4.7).sub(p.x.mul(1.9)).sub(sis.zaman.mul(0.6))).add(sin(p.y.mul(37).add(p.x.mul(19)).sub(sis.zaman.mul(1.6))).mul(ince))).mul(DALGA);
      const m = normalize(vec3(dalga, 1)), g = gorunen(p.add(vec3(0, 0, 0.01)), reflect(v.negate(), m), float(0.004)).toVar(), yok = vec3(...AY_RENK).mul(s.y.mul(0.5)).add(renk.mul(s.x.mul(0.5)).div(max(gece, 0.01))).mul(gece);
      out.assign(mix(out, mix(yok, g.xyz, g.w).mul(AYNASI), suyunAynasi(clamp(dot(v, m), 0, 1)).mul(y.su).mul(AYNADA)));
    });
    return vec4(out, uzagi ?? uzaklik(p));
  };
  // ---- Leaves lie over leaves many deep, and only the foremost is seen: so each of them only writes down what it is, on three sheets, and what is left at the end is lit once (aydinlat).
  // The sheets: (0) the light itself where a thing was lit at once; else its shape's direction, its kind and the finer part of the distance; always how far off. (1) colour, roughness; nothing: lit at once. (2) which way it faces, how much of the fog behind it shines through and how it mirrors, how open it lies to the sky.
  const y1 = property('vec4', 'yuzeyBir'), y2 = property('vec4', 'yuzeyIki'), turler: string[] = [], tur = Array.from({ length: 32 }, () => new Vector4(0, 1, 0, 0)), turOku = uniformArray(tur, 'vec4');
  /** What is the same for all of a kind (what goes through it, how it mirrors aslant, how far its light reaches round) stands in a list; which line of it. */
  const sayisi = (e: any, yok: number): number => (e === undefined ? yok : typeof e === 'number' ? e : (e.value ?? e.node?.value) as number);
  const turu = (y: Yuzey, yerde = 0): number => {
    const v = [sayisi(y.gecir, 0), sayisi(y.egik, 1), sayisi(y.sarar, 0), yerde] as [number, number, number, number], ad = v.join();
    if (v.some((x) => typeof x !== 'number')) throw new Error(`Not the same for all of a kind: ${ad}`);
    let i = turler.indexOf(ad); if (i < 0) { i = turler.push(ad) - 1; if (i > 30) throw new Error('Too many kinds of surface'); tur[i + 1]!.set(...v); }
    return i + 1;
  };
  const isaret = (x: any): any => select(x.greaterThanEqual(0), 1, -1);
  const katla = (n: any): any => { const q = n.div(abs(n.x).add(abs(n.y)).add(abs(n.z))).toVar(); return select(q.z.greaterThanEqual(0), q.xy, vec2(float(1).sub(abs(q.y)).mul(isaret(q.x)), float(1).sub(abs(q.x)).mul(isaret(q.y)))); };
  const ac = (e: any): any => { const z = float(1).sub(abs(e.x)).sub(abs(e.y)).toVar(), t = clamp(z.negate(), 0, 1); return normalize(vec3(e.x.sub(isaret(e.x).mul(t)), e.y.sub(isaret(e.y).mul(t)), z)); };
  const ILERI = sordu('ileri'), ARDI = 1.5;  // ileri: everything is lit at once, to compare
  /** The ground: wet or dry, with the moon only in flecks. It is written down as well; `su` and `ay` (or, on the road, `far`: there the moon lies on the water alone) share their places with what only leaves have.
   *  uclar: how it mirrors aslant where `pay` is 0 and where it is 1; kuruda: how much of the moon the dry road is without. */
  const yere = (y: Yuzey, uclar: [any, any], pay: any = float(0), kuruda?: any): any => {
    if (ILERI) return isikla({ ...y, egik: mix(float(uclar[0]), float(uclar[1]), pay) });
    const tane = interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238)).add(11.3)).toVar(), cins = kuruda === undefined ? 1 : 2, [a, b] = uclar.map((egik) => turu({ egik, gecir: kuruda ?? 0 } as Yuzey, cins)) as [number, number];
    return yazdir(y, select(float(pay).greaterThan(tane), float(b), float(a)), floor(clamp(float((cins === 2 ? y.far : y.ay) ?? 1), 0, 1).mul(30).add(tane)), floor(clamp(float(y.su ?? 0), 0, 1).mul(15).add(tane)).add(clamp(float(y.gok ?? 1), 0, 1).mul(0.97)));
  };
  const boya = (y: Yuzey): any => {
    if (ILERI || y.hemen || y.su || y.nd || y.far || y.ay || y.yone || y.yakin || y.soner || y.dolgu || y.isilti || y.fenersiz || y.kat) return isikla(y);
    return yazdir(y, float(turu(y)), y.ardi ? floor(clamp(float(y.ardi).mul(ARDI), 0, 30).add(interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238))))) : float(0), y.gok ?? float(1));
  };
  const yazdir = (y: Yuzey, cinsi: any, ucte: any, dortte: any): any => {
    const n = normalize(y.n).toVar(), dx = dFdx(n), dy = dFdy(n), kat = min(dot(dx, dx).add(dot(dy, dy)).mul(0.5), 0.18), p4 = y.puruz.mul(y.puruz).mul(y.puruz).mul(y.puruz), tane = interleavedGradientNoise(screenCoordinate.xy.add(kare.mul(5.588238))).toVar(), sapma = tane.sub(0.5);
    y1.assign(vec4(sqrt(max(y.renk, 0)).add(sapma.div(255)), clamp(sqrt(sqrt(p4.add(kat))), 0.02, 1)));
    y2.assign(vec4(katla(n), ucte.add(clamp(vec3(y.f0).y.mul(8), 0, 0.97)), dortte));
    const L = uzaklik(y.p).mul(128).toVar();
    return vec4(katla(y.duz ?? n), fract(L).mul(0.97).add(cinsi), floor(L).div(128));
  };
  const yuzeyler = [0, 1, 2].map(() => texture(onceki.value)), kay = uniform(new Vector4());  // kay: by how much this picture was shifted, for the smoothing over many
  /** The light on what is foremost at each point of the picture. */
  const aydinlat = (): any => {
    const at = ivec2(screenCoordinate.xy), [a, b, c] = yuzeyler.map((s) => s.load(at).toVar()) as [any, any, any], out = a.toVar();
    If(b.w.greaterThan(0.01).and(a.w.lessThan(9.5)), () => {
      const L = a.w.add(fract(a.z).div(0.97 * 128)).toVar(), t = turOku.element(int(floor(a.z))).toVar(), yerde = t.w.greaterThan(0.5).toVar(), yolda = t.w.greaterThan(1.5).toVar(), ucte = floor(c.z).toVar(), su = select(yerde, floor(c.w).div(15), 0).toVar(), u = screenCoordinate.xy.div(kay.zw).toVar();
      const isin = normalize(sis.sag.mul(u.x.mul(2).sub(1).add(kay.x).mul(sis.aci.x)).add(sis.yukari.mul(float(1).sub(u.y.mul(2)).add(kay.y).mul(sis.aci.y))).sub(sis.arka));
      out.assign(isikla({ p: sis.yer.add(isin.mul(exp2(L))), n: ac(c.xy), duz: ac(a.xy), renk: b.xyz.mul(b.xyz), puruz: b.w, f0: vec3(fract(c.z).div(8)), gok: select(yerde, fract(c.w).div(0.97), c.w), ardi: select(yerde, 0, ucte.div(ARDI)), gecir: select(yerde, 0, t.x), egik: t.y, sarar: t.z, kat: float(0), su, far: select(yolda, ucte.div(30), 1), ay: select(yolda, mix(float(1).sub(t.x), float(1), smoothstep(0.92, 1, su)), select(yerde, ucte.div(30), 1)) }, sis.yer, L));
    });
    return out;
  };
  /** What a thing's shader gives, with the sheets beside it. */
  const cikti = (isigi: any): any => (ILERI ? isigi : outputStruct(isigi, y1, y2));
  /** Whether something stands before that place: for what is laid over the finished light, a flame, a pane of glass. */
  const arkada = (p: any): any => {
    const at = ivec2(screenCoordinate.xy), a = yuzeyler[0]!.load(at).toVar(), L = a.a.add(select(yuzeyler[1]!.load(at).a.greaterThan(0.01), fract(a.z).div(0.97 * 128), 0)).toVar();
    return L.add(max(L, 0).mul(0.0005).add(0.001)).lessThan(uzaklik(p));  // the sheets keep a far distance less exactly than a near one
  };
  /** What a lantern's own brass and tank send of its flame; two of them burn here, and a point belongs to the nearer (see the shore's). */
  const kendinde = (p: any, n: any, renk_: any, metal: any, puruz: any, beyaz: any): any => {
    const [a, b] = fenerler, oteki = b ? length(p.sub(b.yer)).lessThan(length(p.sub(a.yer))) : float(0).greaterThan(1), v = normalize(cameraPosition.sub(p)), r = select(oteki, (b ?? a).yer, a.yer).sub(p).toVar(), d2 = max(dot(r, r), 4e-5).toVar(), l = r.div(sqrt(d2)).toVar(), E = float(3 / (4 * Math.PI)).div(d2).toVar();
    const pay = clamp(dot(beyaz, vec3(1 / 3)).mul(Math.PI / 0.61).div(E.mul(max(dot(n, l), 0.08))), 0, 1), f0 = mix(vec3(0.04), renk_, metal), yanar = select(oteki, (b ?? a).yanar, a.yanar);
    const ustte = yansit({ p, n, renk: vec3(0), puruz: max(puruz, 0.22), f0 }, v, l, float(0.010).div(sqrt(d2))).mul(E).mul(pay);
    return ustte.mul(a.renk).add(renk_.mul(beyaz).mul(mix(float(1), float(0.12), metal))).mul(yanar).mul(GOVDEDE);
  };
  const cam = (p: any): any => vec4(0, 0, 0, uzaklik(p));  // the burning glass of the headlight lies behind him, out of sight
  return { fenerler, boya, yere, cikti, ...(ILERI ? {} : { sonra: { aydinlat, arkada, kay, yuzeyler } }), uzaklik, kendinde, cam, camTavan, yanar: fenerler[0].yanar, lamba, renk, gece, kare };
}
