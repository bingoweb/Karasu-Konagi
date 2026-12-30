// The light of the forest road on whatever stands there: the headlight he has left behind him, with the shadows of all that stands in it; the moon through the crowns; two lanterns; and what the water in the ruts mirrors.
import { Vector3, Vector4 } from 'three/webgpu';
import { ayar, sordu } from '../goruntu/deneme.ts';
import { Fn, If, abs, cameraPosition, clamp, dot, exp, exp2, float, floor, fract, interleavedGradientNoise, length, log2, max, mix, normalize, pow, reflect, screenCoordinate, select, sin, smoothstep, sqrt, step, uniform, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import { AY_RENK, GECE_RENK, suyunAynasi, yansit, type Yuzey } from '../kiyi/isik.ts';
import type { Sahne } from '../kiyi/sis.ts';
import { sayisi, yaprakKur } from '../goruntu/yaprak.ts';

const GLASS = 0.07, YANKI = ayar('yanki', 0.075), GOK = ayar('gok', 0.10), CEVRE = ayar('cevre', 1), DALGA = ayar('dalga', 0.008), GOLGELI = ayar('golgeli', 1), AYNADA = ayar('aynada', 1), AYNASI = ayar('aynasi', 0.75), GOVDEDE = ayar('govdede', 0.45), DIBI = ayar('dibi', 0.17), SISTE = ayar('fenersis', 0.10);  // the radius of the headlight's glass; the share of a flame's light that comes back from round about; the sky over the wood; the fog's glow; how softly the light falls right at a lantern's foot, where the flame is no point (m²); what the fog takes of it on every metre
const ALEVI = ayar('alevi', 600), YANSIR = ayar('yansir', 0.3), DELEN = ayar('delen', 0.7), DIPTE = ayar('dipte', 0.25), DIBINDE = 6;  // so much of the sky still reaches the ground at the hem of one of the dead; for so many of them it is reckoned

/** onceki: the last picture in the light of the scene, with how far one saw in it: what lies in the water is looked up there. */
const DORT = [[0.31, 0.09], [-0.09, 0.31], [-0.31, -0.09], [0.09, -0.31]] as const;  // four looks beside each other, so that a blurred mirror does not go to grains

export function isikKur(sahne: Sahne, sis: any, golge: { far: (p: any, n: any) => any; ay: (p: any, n: any) => any }, fenerler: readonly any[], onceki: any, suda?: (p: any, zaman: any) => { dagil: any; gokten: any; dalga2: any }) {
  const mat = uniform(0) as any;  // how dull the wet mud between the puddles is at this place (0 to 1): seen against a lamp every crumb of it would shine like foil
  const ayakta = Array.from({ length: DIBINDE }, () => uniform(new Vector4(4000, 4000, 0, 0.3)) as any);  // the nearest of those who stand here: where their feet are, and how wide the hem is
  const lamba = sis.lamba as Vector3, aya = new Vector3(...(sahne.ay as [number, number, number])).normalize(), renk = uniform(new Vector3(...(sahne.lamba.renk as [number, number, number]))), gece = uniform(1), kare = uniform(0), camTavan = uniform(6e4);
  const kuyu = uniform(new Vector4(4000, 4000, -99, 1)) as any;  // a pit with a lantern hanging in it: where, how high its brim is, and how many times as much of the flame's light its near walls throw back as open ground does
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
    const yakinda = vec3(0).toVar(), cukurda = step(p.z, kuyu.z).mul(float(1).sub(smoothstep(1.3, 1.7, length(p.xy.sub(kuyu.xy))))).toVar();
    if (!y.fenersiz) for (const [i, f] of fenerler.entries()) {
      const fr = p.sub(f.yer).toVar(), f2 = dot(fr, fr).add(1e-4).toVar(), fd = sqrt(f2).toVar(), fl = fr.div(fd).negate().toVar(), bu = vec3(0).toVar(), gucu = y.encok && !i ? f.guc.div(sqrt(f.guc.mul((4 * Math.PI) ** 2).div(y.encok).pow(2).add(1))) : f.guc, guc = max(gucu.mul(4 * Math.PI).div(f2.add(y.yakin ? y.yakin ** 2 : DIBI).add(i ? sis.cekirdek.mul(sis.cekirdek).mul(1.5) : sis.alisir)).mul(exp(fd.mul(SISTE).negate())).sub(0.004), 0).toVar();
      bu.addAssign(Y.renk.mul(YANKI.div(Math.PI)).mul(i ? mix(float(1), kuyu.w, cukurda) : float(1)).mul(max(gucu.mul(4 * Math.PI).div(f2.add(0.25)).sub(0.004), 0)).mul(max(dot(n, fl).mul(0.66).add(0.34), 0.03)).mul(i ? mix(acik, float(0.8), cukurda) : acik));
      if (y.dolgu && !i) bu.addAssign(Y.renk.mul(y.dolgu / Math.PI).mul(sis.elkis.mul(sis.elkis)).mul(max(gucu.mul(4 * Math.PI).div(f2.add(0.12)).sub(0.004), 0)).mul(pow(max(dot(n, v).mul(0.75).add(0.25), 0), 1.5)).mul(acik));
      If(guc.greaterThan(0).and(gecer.or(dot(duz, fl).greaterThan(sari.negate().sub(0.08)))), () => {
        guc.mulAssign(i ? mix(f.acik(fl.negate()), max(f.acik(fl.negate()), DELEN), cukurda) : f.acik(fl.negate())).mulAssign(mix(float(1), i ? f.golge(fr.add(duz.mul(0.02))) : f.golge(fr.add(duz.mul(0.004)), y.yakin || y.soner ? 12 : 4, duz), GOLGELI)); if (y.yakin && !i) guc.mulAssign(sis.elkis);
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
      const m = normalize(vec3(y.dalgali ? dalga.add(y.dalgali) : y.dalga2 ? dalga.add(y.dalga2) : dalga, 1)), geri = reflect(v.negate(), m).toVar(), g = (y.dagil ? DORT.reduce((o, [a, b]) => o.add(gorunen(p.add(vec3(0, 0, 0.01)), geri.add(vec3(a, b, 0).mul(y.dagil)), float(y.dagil).mul(0.35).add(0.004))), vec4(0)).div(DORT.length) : gorunen(p.add(vec3(0, 0, 0.01)), geri, float(0.004))).toVar(), yok = vec3(...AY_RENK).mul(s.y.mul(0.5)).add(renk.mul(s.x.mul(0.5)).div(max(gece, 0.01))).mul(gece).toVar();
      // the water of the graves goes on showing the fog and the trees where the way back leaves the picture
      if (y.dalgali) { const uzakta = p.add(geri.mul(12)).sub(sis.yer).toVar(), u = clamp(sis.nerede(uzakta), 0.03, 0.97).toVar(); yok.assign(mix(yok, onceki.sample(u).level(0).xyz, select(dot(uzakta, sis.arka).lessThan(-0.05), float(1), float(0)).mul(cukurda.oneMinus()))); }
      const icte = fenerler[1];
      if (icte) If(cukurda.greaterThan(0.01), () => {  // down in the pit it shows the lit walls close by, and the flame itself where the way back passes it
        const yol = float(0.30).div(max(length(geri.xy), 0.12)).toVar(), duvar_ = p.add(geri.mul(yol)).toVar(), df = duvar_.sub(icte.yer).toVar(), kf = icte.yer.sub(p).toVar(), boyunca = max(dot(kf, geri), 0).toVar(), yan2 = dot(kf, kf).sub(boyunca.mul(boyunca)).toVar();
        const q_ = duvar_.xy.mul(vec2(17, 13)).add(duvar_.z.mul(vec2(9, 21))).toVar(), kesek_ = q_.x.sin().mul(q_.y.sin()).mul(0.5).add(q_.yx.mul(2.7).add(1.3).sin().x.mul(q_.x.mul(3.9).sin()).mul(0.35)).add(0.5).clamp(0, 1).toVar(), kararan = smoothstep(kuyu.z.sub(0.10), kuyu.z.sub(0.55), duvar_.z);  // broken clay, and dark earth towards the brim
        const duvari = kesek_.mul(kesek_).mul(1.5).add(0.10).mul(kararan.mul(0.85).add(0.15)).mul(YANSIR).mul(icte.renk.mul(vec3(0.34, 0.25, 0.18)).mul(icte.guc.mul(4).div(dot(df, df).add(0.17))).mul(step(duvar_.z, kuyu.z))), alevi = icte.renk.mul(icte.guc).mul(ALEVI).mul(exp(yan2.max(0).div(-0.0011)));
        yok.assign(mix(yok, yok.mul(0.3).add(duvari).add(alevi), cukurda)); g.assign(mix(g, vec4(0), cukurda));
      });
      out.assign(mix(out, mix(yok, g.xyz, g.w).mul(AYNASI).mul(y.gokten ? mix(float(1), float(0.12).div(dot(mix(yok, g.xyz, g.w), vec3(0.2126, 0.7152, 0.0722)).add(0.12)), y.gokten) : float(1)), suyunAynasi(clamp(dot(v, m), 0, 1)).mul(y.ayna ?? 1).clamp(0, 1).mul(y.su).mul(AYNADA)));
    });
    return vec4(out, uzagi ?? uzaklik(p));
  };
  // ---- things only write down what they are, and what is seen of them is lit once (goruntu/yaprak.ts). The third place of the last sheet: how much of the fog behind it shines through; for the ground how much of the moon or the headlight gets to it.
  const { turu: turuKur, yazdir, cikti: yapraga, okuyan } = yaprakKur(onceki.value, uzaklik, kare);
  const turu = (y: Yuzey, yerde = 0): number => turuKur(sayisi(y.gecir, 0), sayisi(y.egik, 1), sayisi(y.sarar, 0), yerde);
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
  /** Under each of the dead who stand nearest to him the ground is dark: their hems keep the sky off it. */
  const dip = (p: any): any => ayakta.reduce((o, a) => o.mul(mix(DIPTE, float(1), max(smoothstep(0.7, 2.1, length(p.xy.sub(a.xy)).div(a.w)), smoothstep(0.12, 0.45, abs(p.z.sub(a.z)))))), float(1) as any);
  const sonra = okuyan(({ p, L, tur: t, n, duz, renk: renk_, puruz, f0, ucte, dortte }, goz) => {
    const yerde = t.w.greaterThan(0.5).toVar(), yolda = t.w.greaterThan(1.5).toVar(), su = select(yerde, floor(dortte).div(15), 0).toVar();
    return isikla({ p, n, duz, renk: renk_, puruz, f0, gok: select(yerde, fract(dortte).div(0.97), dortte).mul(dip(p)), ardi: select(yerde, 0, ucte.div(ARDI)), gecir: select(yerde, 0, t.x), egik: t.y, sarar: t.z, kat: float(0), su, ...suda?.(p, sis.zaman), far: select(yolda, ucte.div(30), 1), ay: select(yolda, mix(float(1).sub(t.x), float(1), smoothstep(0.92, 1, su)), select(yerde, ucte.div(30), 1)) }, goz, L);
  });
  /** What a thing's shader gives, with the sheets beside it. */
  const cikti = (isigi: any): any => (ILERI ? isigi : yapraga(isigi));
  /** What a lantern's own brass and tank send of its flame; two of them burn here, and a point belongs to the nearer (see the shore's). */
  const kendinde = (p: any, n: any, renk_: any, metal: any, puruz: any, beyaz: any): any => {
    const [a, b] = fenerler, oteki = b ? length(p.sub(b.yer)).lessThan(length(p.sub(a.yer))) : float(0).greaterThan(1), v = normalize(cameraPosition.sub(p)), r = select(oteki, (b ?? a).yer, a.yer).sub(p).toVar(), d2 = max(dot(r, r), 4e-5).toVar(), l = r.div(sqrt(d2)).toVar(), E = float(3 / (4 * Math.PI)).div(d2).toVar();
    const pay = clamp(dot(beyaz, vec3(1 / 3)).mul(Math.PI / 0.61).div(E.mul(max(dot(n, l), 0.08))), 0, 1), f0 = mix(vec3(0.04), renk_, metal), yanar = select(oteki, (b ?? a).yanar, a.yanar);
    const ustte = yansit({ p, n, renk: vec3(0), puruz: max(puruz, 0.22), f0 }, v, l, float(0.010).div(sqrt(d2))).mul(E).mul(pay);
    return ustte.mul(a.renk).add(renk_.mul(beyaz).mul(mix(float(1), float(0.12), metal))).mul(yanar).mul(GOVDEDE);
  };
  const cam = (p: any): any => vec4(0, 0, 0, uzaklik(p));  // the burning glass of the headlight lies behind him, out of sight
  return { fenerler, ayakta, kuyu, mat, boya, yere, cikti, ...(ILERI ? {} : { sonra }), uzaklik, kendinde, cam, camTavan, yanar: fenerler[0].yanar, lamba, renk, gece, kare };
}
