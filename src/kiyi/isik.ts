// The light of the shore on whatever stands there: the headlight with everything it is kept from, the moon, the sky, the glow of the fog itself, and what wet things mirror.
import { Vector3 } from 'three/webgpu';
import { abs, asin, cameraPosition, clamp, cos, cross, dFdx, dFdy, dot, exp, exp2, float, length, log2, max, min, mix, normalize, pow, reflect, select, sin, smoothstep, sqrt, uniform, vec2, vec3, vec4, If } from '../goruntu/tsl.ts';
import type { Sahne } from './sis.ts';
import { sayi, sordu } from '../goruntu/deneme.ts';
import { sayisi, yaprakKur } from '../goruntu/yaprak.ts';

/** What a point of a surface is: where it lies, which way it faces (and which way without its finest relief), its colour, how dull it is, what it mirrors when one looks
 *  straight at it; how much of the sky it sees, how much of the headlight its own ground lets through to it, how much of it still water covers, and what share of the light
 *  comes through it to its other side (a dead leaf); how much of the moon gets to it past what is in no map;
 *  nd: which way the skin under a drop faces, when n is the drop's own face;
 *  kivilcim: the same as isilti, for the lantern close by; menis: water climbs the mud where it ends: which way is up the bank, and how much of this point that rim is;
 *  dolgu: the share of the lantern's light that comes back to it from whoever looks: his own coat hangs lit behind the lantern;
 *  banka: what the water on it shows of its own bank: the bank's colour, how much of the look goes free over it, which way it faces and how much of the headlight gets to it;
 *  how far off, the way it faces, the fog glows that lights it (metres; without it the glow comes from all sides alike). uzakta: it stands outside the reckoned fog and is dry. fenersiz: it belongs to the lantern itself. egik: how much more it mirrors when one looks along it. kat: how uneven it is within one point of the picture, when that is known. isilti: what the small round swellings of a wet thing throw back of a lamp, each from one point. */
export interface Yuzey { /** how the water's face leans here, over what the wind does to it */ dalgali?: any; /** how far its ripples scatter what it shows; how much of a bright sky's glare in it is held back */ dagil?: any; gokten?: any; dalga2?: any; /** how much stronger than still water it gives back what stands over it */ ayna?: any; p: any; n: any; nd?: any; duz?: any; renk: any; puruz: any; f0: any; gok?: any; far?: any; su?: any; gecir?: any; /** how much of the bright fog behind it a thin cloth lets through */ ardi?: any; ay?: any; yone?: number; uzakta?: any; yakin?: number; sarar?: any; /** a lantern's light dies away over so much of the turn (cosine), where otherwise it ends at the shape's own edge */ soner?: number; isilti?: any; fenersiz?: boolean; /** something is added to its light afterwards: it cannot be lit later */ hemen?: boolean; egik?: any; kat?: any; dolgu?: number; /** watts the carried lantern gives it at most */ encok?: number; banka?: { renk: any; acik: any; n: any; far: any; dar?: any }; kivilcim?: any; menis?: { yukari: any; guc: any } }
/** What everything wet mirrors: the shore on its head, its fog in it, the duller a thing the more smeared. */
export interface Ayna { oku: any; duzlem: any; genis: number; boy: any; var: any; goz: any }

const GOK_RENK = [0.62 * 0.66, 0.78 * 0.85, 1.0] as const;
/** How bright the sky is that way for whatever mirrors it dully: out of gok.bin, dark below the tops of the trees (gok_yayvan.py). */
const gokYayvan = (r: any): any => max(r.z.mul(1.1863).add(r.x.mul(0.0080)).add(r.y.mul(-0.0088)).add(r.x.mul(r.y).mul(0.0488)).add(r.x.mul(r.z).mul(0.1808)).add(r.y.mul(r.z).mul(0.0310)).add(r.x.mul(r.x).sub(r.y.mul(r.y)).mul(0.0093)).sub(r.z.mul(r.z).mul(0.89)).sub(0.0758), 0);
const YANKI = sayi('yanki', 0.075);  // the share of the lantern's light that comes back from round about
const FENERDE = sayi('fparla', 1), TELDE = sayi('telparla', 0.2), ZARDA = sayi('telzar', 0.20);  // how strongly wet things and wet hair mirror the lantern's flame, 1 as strongly as it burns
const GLASS = 0.07;  // metres: the radius of the headlight's glass, as whoever it shines on sees it
const KOLDA = [9.406, -1.173] as const;  // the arm in the mouth
const TURBA = [1.8, 4.0, 13.2] as const;  // what the lake swallows of red, green and blue on every metre (kiyi.py)
export const AY_RENK = [0.46, 0.68, 1.0] as const, GECE_RENK = [0.66, 0.85, 1.0] as const;

/** What the climbing rim of standing water throws back of a lamp: somewhere on it lies the slope that mirrors the lamp to the eye, if the rim climbs that way. */
const kenarda = (m: { yukari: any; guc: any }, v: any, l: any): any => {
  const h = normalize(l.add(v)).toVar(), uz = max(length(h.xy), 1e-3), dogru = dot(h.xy.div(uz), m.yukari).toVar();
  return vec3(m.guc.mul(smoothstep(0.35, 1, dogru).add(0.10)).mul(float(1).sub(smoothstep(1.0, 2.2, uz.div(max(h.z, 0.05))))).mul(float(0.02).add(pow(float(1).sub(clamp(dot(v, h), 0, 1)), 5).mul(0.98))));
};

/** How much of the light still water mirrors, by the cosine between the look and the way up out of it: Fresnel's own law. */
export const suyunAynasi = (c: any): any => {
  const g = sqrt(c.mul(c).add(1.33 * 1.33 - 1)).toVar(), dik = c.sub(g).div(c.add(g)), yatik = c.mul(1.33 * 1.33).sub(g).div(c.mul(1.33 * 1.33).add(g));
  return dik.mul(dik).add(yatik.mul(yatik)).mul(0.5);
};
/** One lamp's light on a surface, for a light of one that comes from `l` and seems as broad as `en`. */
export const yansit = (y: Yuzey, v: any, l: any, en: any): any => {
  const h = normalize(l.add(v)), nl = clamp(dot(y.n, l), 0, 1).toVar(), nv = clamp(abs(dot(y.n, v)), 0.02, 1).toVar(), nh = clamp(dot(y.n, h), 0, 1), vh = clamp(dot(v, h), 0, 1);
  // a surface whose finest folds are smaller than a point of the picture is duller than each of them
  const dx = dFdx(y.n), dy = dFdy(y.n), kat = y.kat ?? min(dot(dx, dx).add(dot(dy, dy)).mul(0.5), 0.18);
  const a0 = sqrt(clamp(y.puruz.mul(y.puruz).mul(y.puruz).mul(y.puruz).add(kat), 1e-5, 1)).toVar(), a = min(a0.add(en.mul(0.5)), 1).toVar(), a2 = a.mul(a);
  const d = nh.mul(nh).mul(a2.sub(1)).add(1), D = a2.div(d.mul(d).mul(Math.PI)).mul(a0.div(a).mul(a0.div(a)));
  const V = float(0.5).div(max(nl.mul(sqrt(nv.mul(nv).mul(float(1).sub(a2)).add(a2))).add(nv.mul(sqrt(nl.mul(nl).mul(float(1).sub(a2)).add(a2)))), 1e-4));
  const F = vec3(y.f0).add(vec3(1).sub(y.f0).mul(pow(float(1).sub(vh), 5)).mul(y.egik ?? float(1))).toVar();
  const isler = y.renk.div(Math.PI).mul(vec3(1).sub(F));
  return y.nd ? isler.mul(clamp(dot(y.nd, l), 0, 1)).add(F.mul(D).mul(V).mul(nl)) : isler.add(F.mul(D).mul(V)).mul(nl);
};
const TITRER = sayi('titrer', 0.006);  // how far the skin of a small water leans as it trembles
const BULANIK = sayi('bulanik', 0.2);  // how much of what a pool mirrors is only the mean of what stands round it

export function isikKur(sahne: Sahne, sis: any, ayna: Ayna, golge: { far?: (p: any, n: any) => any; ay?: (p: any, n: any) => any } = {}, fener?: any) {
  const lamba = sis.lamba as Vector3, aya = new Vector3(...(sahne.ay as [number, number, number])).normalize();
  const yon = new Vector3(...(sahne.lamba.yon as [number, number, number])).normalize(), yan = new Vector3().crossVectors(yon, new Vector3(0, 0, 1)).normalize(), dik = new Vector3().crossVectors(yan, yon);  // the way the headlight looks
  const duvarda = uniform(sayi('duvarda', 0.6)), camurda = uniform(sayi('camurda', 0.7)), suyunda = uniform(sayi('suyunda', 0.85)), isirda = uniform(sayi('isirda', 1));  // how bright the wall of lit fog is
  const gok = uniform(0.10), cevre = uniform(1.0), ayGuc = uniform(1.0); Object.assign((window as any).ayarlar ??= {}, { duvarda, camurda, suyunda, isirda });  // the sky over the wood, the fog's own glow on what stands in it, the moon: set against Blender's picture
  const kare = uniform(0);  // which of the pictures drawn one upon the other this is
  const renk = uniform(new Vector3(...(sahne.lamba.renk as [number, number, number]))), gece = uniform(1);  // what the lamp gives at this moment; the night, that a test may put out

  /** What one sees in a mirror that lies at `p`, looking away from it along `r`; dull: how far the looks spread, as the roughness squared. */
  const aynadan = (p: any, r_: any, dull: any): any => {
    const r = normalize(vec3(r_.x, r_.y, max(abs(r_.z), 0.004))).toVar(), basla = (d: any): any => clamp(ayna.goz.nerede(d, ayna.genis), 0.004, 0.996);
    const duzey = log2(max(dull.mul(ayna.boy).div(ayna.goz.aci.y.mul(ayna.genis)), 1)).toVar();
    const t = exp2(ayna.oku.sample(basla(vec3(r.x, r.y, r.z.negate()))).level(max(duzey, 3.5)).a);
    const giden = p.add(r.mul(t)), ters = vec3(giden.x, giden.y, ayna.duzlem.mul(2).sub(giden.z)), bak = normalize(ters.sub(ayna.goz.yer)).toVar();  // it lies so far off: from the eye it is seen there
    // what lies outside the mirrored picture is not known: there it mirrors what light there is on the average, of the fog, the moon and the sky
    const u = ayna.goz.nerede(bak, ayna.genis).toVar(), k = max(abs(u.x.sub(0.5)), abs(u.y.sub(0.5))), icinde = select(dot(bak, ayna.goz.arka).negate().greaterThan(0.02), smoothstep(0.5, 0.46, k), float(0)).toVar(), s = sis.gezenOku(p);
    // a clod that leans to the eye mirrors the lit wall of fog behind it, higher up than the mirrored picture reaches
    const o = max(float(2.7).sub(p.y), 0.02).div(max(r.y, 0.02)), dx_ = p.x.add(r.x.mul(o)), dz_ = p.z.add(r.z.mul(o)), orta_ = smoothstep(-2.4, -1.1, dx_).mul(float(1).sub(smoothstep(0.3, 1.6, dx_))), genis_ = smoothstep(-5.6, -3.6, dx_).mul(float(1).sub(smoothstep(3.2, 5.2, dx_)));
    const duvarda_ = max(orta_, genis_.mul(0.28)).mul(smoothstep(0.0, 0.35, dz_)).mul(float(1).sub(smoothstep(1.7, 2.8, dz_))).mul(smoothstep(0.02, 0.10, r.y)).mul(select(p.y.lessThan(2.6), float(1), float(0))).mul(smoothstep(-6, -2, p.y)).mul(duvarda).mul(sis.duvar);
    const yok = renk.mul(max(s.x, duvarda_)).add(vec3(...AY_RENK).mul(s.y).add(vec3(...GOK_RENK).mul(gokYayvan(r)).mul(1.7)).mul(gece));
    // a look that goes down meets the lake, a weak mirror itself, or the mud, a weaker one
    const iner = smoothstep(0.0, 0.06, r_.z.negate()), zayif = mix(float(0.06), float(0.02).add(pow(float(1).sub(r.z), 5).mul(0.98)), smoothstep(0.8, 0.0, p.y));
    return mix(yok, ayna.oku.sample(basla(bak)).level(duzey).xyz, icinde).mul(mix(float(1), zayif, iner));
  };

  /** What of the headlight reaches a place, on a card held square to it: r is the way there from the lamp, sis_ what the fog has taken of it. */
  const farGelen = (p: any, duz: any, r: any, sis_: any, pay?: any): any => {
    const guc = sis.huzme(r).mul(sahne.lamba.guc * 4 * Math.PI).mul(exp(sis_.negate())).mul(pay ?? float(1)).toVar();
    If(guc.greaterThan(1e-5), () => { guc.mulAssign(sis.gecen(r)); if (golge.far) guc.mulAssign(golge.far(p, duz)); });
    return guc;
  };
  const ayGelen = (p: any, duz: any, gelen: any): any => { const e = gelen.mul(4 * Math.PI).mul(ayGuc); return golge.ay ? e.mul(golge.ay(p, duz)) : e; };

  /** What the wall of lit fog throws back on whatever stands before it, as a share of a white card's light: three upright sheets of light, the middle one bright (Lambert's sum over their edges, with Heitz's fits).
   *  How bright they are was read from the picture itself, seen from the mud's side. */
  const DUVAR = { y: 2.3, z: [0.25, 2.3], parca: [[-1.7, 0.9, 1], [-4.6, -1.7, 0.28], [0.9, 4.2, 0.28]] } as const;
  const duvardan = (p: any, n: any): any => {
    let top: any = float(0);
    for (const [x0, x1, L] of DUVAR.parca) {
      const k = ([[x0, DUVAR.z[0]], [x0, DUVAR.z[1]], [x1, DUVAR.z[1]], [x1, DUVAR.z[0]]] as const).map(([x, z]) => normalize(vec3(x, DUVAR.y, z).sub(p)).toVar());
      let f: any = vec3(0);
      for (let i = 0; i < 4; i++) {
        const a = k[i]!, b = k[(i + 1) % 4]!, x = dot(a, b).toVar(), y = abs(x).toVar(), v = float(0.8543985).add(float(0.4965155).add(y.mul(0.0145206)).mul(y)).div(float(3.4175940).add(float(4.1616724).add(y).mul(y))).toVar();
        f = f.add(cross(a, b).mul(select(x.greaterThan(0), v, float(0.5).div(sqrt(max(float(1).sub(x.mul(x)), 1e-7))).sub(v))));
      }
      const F = f.toVar(), l = length(F).toVar();
      top = top.add(max(l.mul(l).add(dot(F, n)).div(l.add(1)), 0).mul(L));
    }
    return top.mul(duvarda).mul(sis.duvar);
  };

  /** Wet black hair that runs along `t`: it mirrors a lamp in a narrow cone round itself, and swallows what goes in. n is the way up from the mat it lies in, ort how much of the light the others leave it. */
  const tel = (p: any, t_: any, n: any, ort: any, tek: any = float(0), zar?: any, tutam?: any): any => {
    const t = normalize(t_).toVar(), s = sis.gezenOku(p).toVar(), v = normalize(cameraPosition.sub(p)).toVar(), r = p.sub(vec3(lamba)).toVar(), l = normalize(r).negate().toVar();
    const lob = (l_: any): any => {
      const si = dot(l_, t), sv = dot(v, t), ti = asin(clamp(si, -1, 1)), tv = asin(clamp(sv, -1, 1)), h = ti.add(tv).mul(0.5).add(0.035).add(tek), b = 0.060;  // its scales lean two degrees to the root
      const li = l_.sub(t.mul(si)), vi = v.sub(t.mul(sv)), cp = clamp(dot(li, vi).div(max(length(li).mul(length(vi)), 1e-3)), -1, 1), cd = max(cos(ti.sub(tv).mul(0.5)), 0.1);
      const ci = sqrt(clamp(cp.mul(0.5).add(0.5), 0, 1)).toVar(), f = float(0.0465).add(pow(float(1).sub(ci.mul(cd)), 5).mul(0.9535));
      return exp(h.mul(h).div(-2 * b * b)).div(b * Math.sqrt(2 * Math.PI) * 2).mul(ci.mul(0.25)).mul(f).div(cd.mul(cd)).mul(cos(ti));
    };
    // the water that holds a lock together lies round it as a skin of its own and shines along it
    const deri = (l_: any, en: any): any => zar ? yansit({ p, n: tutam, renk: vec3(0), puruz: float(ZARDA), f0: vec3(0.02), kat: float(0.0004) }, v, l_, en).mul(zar) : vec3(0);
    const sirt = vec3(0.0036, 0.0029, 0.0025).toVar(), far = sirt.mul(s.x).mul(cevre).toVar();
    If(r.y.greaterThan(0.02), () => {
      const g = farGelen(p, n, r, sis.gecilen(r, s.w)).mul(ort).toVar(), egik = clamp(dot(n, l).mul(3).add(0.25), 0, 1);
      far.addAssign(vec3(lob(l)).add(sirt.div(Math.PI)).mul(egik).add(deri(l, float(0.006))).mul(g));
    });
    const kalan = sirt.mul(vec3(...AY_RENK)).mul(s.y).add(sirt.mul(vec3(...GECE_RENK)).mul(gok)).add(vec3(lob(vec3(aya))).mul(vec3(...AY_RENK)).mul(ayGelen(p, n, s.z)).mul(ort)).toVar();
    // the lantern that stands close by: every strand mirrors its flame in the same narrow cone, and before the mud it lights the strands stand black
    const yakinda = vec3(0).toVar();
    if (fener) {
      const fr = p.sub(fener.yer).toVar(), f2 = dot(fr, fr).add(1e-4).toVar(), fl = fr.div(sqrt(f2)).negate().toVar(), guc = max(fener.guc.mul(4 * Math.PI).div(f2).sub(0.008), 0).toVar();
      If(guc.greaterThan(0), () => {
        guc.mulAssign(fener.acik(fl.negate()).mul(fener.golge(fr.add(n.mul(0.006)))).mul(ort));
        yakinda.addAssign(vec3(lob(fl).mul(TELDE)).add(sirt.div(5 * Math.PI)).mul(clamp(dot(n, fl).mul(3).add(0.35), 0, 1)).add(deri(fl, float(0.012).div(sqrt(f2)))).mul(guc));
      });
    }
    const out = far.mul(renk).add(kalan.mul(gece)).add(yakinda.mul(fener ? fener.renk : vec3(0))).toVar();
    // the lit fog all round shines on every hair: what stands across it is mirrored, a twentieth part of it
    If(ayna.var.greaterThan(0.5), () => {
      const k = normalize(cross(t, cross(n, t))), g = reflect(v.negate(), normalize(k.add(n))).toVar();
      out.addAssign(aynadan(p, vec3(g.x, g.y, abs(g.z)), float(0.05)).mul(float(0.0465).add(pow(float(1).sub(clamp(dot(v, k), 0, 1)), 5).mul(0.6))).mul(0.55).mul(ort));
    });
    return vec4(out, log2(length(cameraPosition.sub(p))));
  };

  /** How far off a place is, for the fog before it (log2 of metres): what lies under the lake only as far as the skin through which it is seen. */
  const uzaklik = (p: any, goz: any = cameraPosition): any => {
    const y = goz.z.sub(sahne.gol), altta = float(sahne.gol).sub(p.z);
    return log2(length(goz.sub(p)).mul(select(altta.greaterThan(0).and(y.greaterThan(0.01)), y.div(max(y.add(altta), 0.01)), float(1))));
  };
  /** The light a surface sends to the eye, wherever that is. */
  const isikla = (y: Yuzey, goz: any = cameraPosition): any => {
    const gecir = y.gecir === undefined ? undefined : float(y.gecir), uzakta = y.uzakta === undefined ? undefined : float(typeof y.uzakta === 'boolean' ? Number(y.uzakta) : y.uzakta);
    const p = y.p.toVar(), n = normalize(y.n).toVar(), duz = (y.duz ?? y.n).toVar(), acik = (y.gok ?? float(1)).toVar();
    const s = sis.gezenOku(p).toVar(), v = normalize(goz.sub(p)).toVar(), r = p.sub(vec3(lamba)).toVar(), uzak = length(r).toVar(), l = r.div(uzak).negate().toVar();
    // under the lake's skin: what light the skin lets down, and what the peat leaves of it on its way there and back; and water against mud or bark hardly mirrors
    const derin = max(float(sahne.gol).sub(p.z), 0).toVar(), suda = clamp(derin.div(0.004), 0, 1).toVar(), f0_ = vec3(y.f0).toVar();
    f0_.mulAssign(select(f0_.x.lessThan(0.08), float(1).sub(suda.mul(0.91)), float(1)));
    const Y: Yuzey = { p, n, nd: y.nd ? normalize(y.nd).toVar() : undefined, renk: y.renk.toVar(), puruz: y.puruz.toVar(), f0: f0_, egik: float(1).sub(suda.mul(0.97)).mul(y.egik ?? 1), ...(y.kat === undefined ? {} : { kat: y.kat }) };
    // the lake bends every light down: what comes in low over it falls on the bed steeply, thinned out over the larger place it covers there
    const kirik = (x: any): any => vec3(x.xy.div(1.33), sqrt(max(float(1).sub(dot(x.xy, x.xy).div(1.33 ** 2)), 0.05))), inen = (x: any): any => normalize(mix(x, kirik(x), suda)), seyrek = (x: any): any => mix(float(1), max(x.z, 0).div(kirik(x).z), suda), vw = inen(v).toVar();
    const iner = max(l.z, 0.01), kir = sqrt(float(1).sub(float(1).sub(iner.mul(iner)).div(1.33 ** 2))), giren = float(1).sub(float(0.02).add(pow(float(1).sub(iner), 5).mul(0.98)));
    const cikar = sqrt(float(1).sub(float(1).sub(v.z.mul(v.z)).div(1.33 ** 2))), kolda = p.xy.sub(vec2(...KOLDA)).toVar(), bulanik = exp(dot(kolda, kolda).div(-0.05)).mul(16).toVar(), turba = (yol: any): any => exp(vec3(...TURBA).add(bulanik).mul(yol).negate());  // the hand has stirred up the silt round it
    if (y.yone) s.xy.assign(sis.gezenOku(p.add(n.mul(y.yone))).xy);
    if (uzakta) {  // the fog's glow does not reach as far as its light
      const k = sahne.gezen, orta = vec3(...[0, 1, 2].map((i) => k.kose[i]! + k.boy[i]! * k.hucre[i]! / 2) as [number, number, number]), yari = vec3(...[0, 1, 2].map((i) => k.boy[i]! * k.hucre[i]! / 2) as [number, number, number]);
      s.xy.mulAssign(exp(length(max(abs(p.sub(orta)).sub(yari), 0)).mul(uzakta).div(-5)));
    }
    const suyla = mix(vec3(1), turba(derin.mul(1.25)).mul(0.93), suda).toVar();  // the light of the fog and the sky comes down through the peat from all sides
    const far = Y.renk.mul(s.x).mul(cevre).mul(y.menis ? isirda : float(1)).mul(acik).mul(suyla).toVar(), kartta = float(0).toVar();
    If(p.y.greaterThan(-3).and(p.y.lessThan(DUVAR.y - 0.12)).and(p.z.lessThan(2.5)), () => { far.addAssign(Y.renk.mul(duvardan(p, y.nd ?? Y.n)).mul(acik).mul(suyla).mul(smoothstep(-3, -1.5, p.y))); });
    const oteden = gecir ? gecir.greaterThan(0) : float(0).greaterThan(1);  // light comes through it: it is lit from its other side as well
    If(dot(duz, l).greaterThan(-0.08).or(oteden).and(r.y.greaterThan(0.02)), () => {
      const gelen = farGelen(p, duz, r, sis.gecilen(r, s.w), y.banka ? undefined : y.far).toVar();
      if (y.banka) { kartta.assign(gelen); gelen.mulAssign(y.far ?? 1); }
      If(gelen.greaterThan(1e-6), () => {
        let giden = yansit(Y, vw, inen(l), float(GLASS).div(uzak)).mul(seyrek(l));
        if (gecir) giden = giden.mul(float(1).sub(gecir)).add(Y.renk.mul(gecir.div(Math.PI)).mul(max(dot(n, l).negate(), 0)));
        if (y.isilti) giden = giden.add(y.isilti);
        if (y.menis) giden = giden.add(kenarda(y.menis, v, l));
        far.addAssign(giden.mul(gelen).mul(mix(vec3(1), turba(derin.div(kir)).mul(giren), suda)));
      });
    });
    const kalan = Y.renk.mul(vec3(...AY_RENK)).mul(s.y).mul(cevre).mul(acik).add(Y.renk.mul(vec3(...GECE_RENK)).mul(gok).mul(acik).mul(n.z.mul(0.35).add(0.65))).mul(suyla).toVar();
    let ayda = yansit(Y, vw, inen(vec3(aya)), float(0.0046)).mul(seyrek(vec3(aya))).mul(mix(vec3(1), turba(derin.div(kirik(vec3(aya)).z)).mul(0.94), suda));
    if (gecir) ayda = ayda.mul(float(1).sub(gecir)).add(Y.renk.mul(gecir.div(Math.PI)).mul(max(dot(n, vec3(aya)).negate(), 0)));
    kalan.addAssign(ayda.mul(ayGelen(p, duz, s.z)).mul(y.ay ?? float(1)).mul(vec3(...AY_RENK)));
    // the lantern: by the square of the distance, past its own brass and whatever stands round it, through the fog between
    const yakinda = vec3(0).toVar(), kiyida_ = float(0).toVar();
    if (fener && !y.fenersiz) {
      const fr = p.sub(fener.yer).toVar(), f2 = dot(fr, fr).add(1e-4).toVar(), fd = sqrt(f2).toVar(), fl = fr.div(fd).negate().toVar(), guc = max(fener.guc.mul(4 * Math.PI).div(y.yakin ? f2.add(y.yakin ** 2) : f2).sub(0.008), 0).toVar();
      // what the lit things and the damp air round it throw back reaches where the flame itself does not
      yakinda.addAssign(Y.renk.mul(YANKI / Math.PI).mul(max(fener.guc.mul(4 * Math.PI).div(f2.add(0.25)).sub(0.004), 0)).mul(max(dot(n, fl).mul(0.66).add(0.34), 0.03)).mul(acik).mul(suyla));
      if (y.banka) kiyida_.addAssign(max(fener.guc.mul(4 * Math.PI).div(f2.add(0.25)).sub(0.004), 0).mul(YANKI * 1.6).mul(max(dot(y.banka.n, fl).mul(0.66).add(0.34), 0.03)));
      if (y.dolgu) yakinda.addAssign(Y.renk.mul(y.dolgu / Math.PI).mul(max(fener.guc.mul(4 * Math.PI).div(f2.add(0.12)).sub(0.004), 0)).mul(pow(max(dot(n, v).mul(0.75).add(0.25), 0), 1.5)).mul(acik));
      If(guc.greaterThan(0).and(dot(duz, fl).greaterThan(float(-0.08).sub(y.sarar ?? 0)).or(oteden)), () => {
        guc.mulAssign(fener.acik(fl.negate()).mul(fener.golge(fr.add(duz.mul(0.004)), y.yakin ? 12 : 4, duz)).mul(exp(sis.kaba(p.add(fl.mul(min(fd, 0.5).mul(0.5))), float(0.5), float(100)).mul(fd).negate())));
        if (y.banka) kiyida_.addAssign(guc.mul(max(dot(y.banka.n, fl), 0.12)).mul(0.5));
        let giden = yansit({ ...Y, ...(y.sarar ? { n: normalize(n.add(fl.mul(y.sarar))) } : {}), f0: Y.f0.mul(FENERDE), egik: Y.egik.mul(0.25 + 0.75 * FENERDE) }, vw, inen(fl), float(0.012).div(fd)).mul(seyrek(fl));  // Blender's lamp is seen in wet things only as its small flame
        if (gecir) giden = giden.mul(float(1).sub(gecir)).add(Y.renk.mul(gecir.div(Math.PI)).mul(max(dot(n, fl).negate(), 0)));
        if (y.kivilcim ?? y.isilti) giden = giden.add(y.kivilcim ?? y.isilti.mul(0.35));
        if (y.menis) giden = giden.add(kenarda(y.menis, v, fl));
        const in_ = max(fl.z, 0.01);
        yakinda.addAssign(giden.mul(guc).mul(mix(vec3(1), turba(derin.div(sqrt(float(1).sub(float(1).sub(in_.mul(in_)).div(1.33 ** 2))))).mul(float(0.98).sub(pow(float(1).sub(in_), 5).mul(0.98))), suda)));
      });
    }
    const out = far.mul(renk).add(kalan.mul(gece)).add(yakinda.mul(fener ? fener.renk : vec3(0))).mul(turba(derin.div(cikar))).toVar();
    // what it mirrors: the lit fog above all
    const altta = select(derin.greaterThan(0), float(1), float(0)).toVar();  // under the lake it is its skin that mirrors, no longer the mud
    if (y.uzakta !== true) If(ayna.var.greaterThan(0.5).and(altta.lessThan(0.99)).and(uzakta ? uzakta.lessThan(0.5) : float(1).greaterThan(0)), () => {
      const nx = dFdx(n), ny = dFdy(n), nv = clamp(dot(n, v), 0, 1), dull = sqrt(Y.puruz.mul(Y.puruz).mul(Y.puruz).mul(Y.puruz).add(y.kat ?? min(dot(nx, nx).add(dot(ny, ny)).mul(0.5), 0.18))), F = Y.f0.add(max(vec3(float(1).sub(Y.puruz)), Y.f0).sub(Y.f0).mul(pow(float(1).sub(nv), 5)).mul(y.egik ?? 1));
      out.addAssign(aynadan(p, reflect(v.negate(), n), dull).mul(F).mul(acik).mul(y.menis ? camurda : float(1)).mul(float(1).sub(altta)).mul(y.su ? float(1).sub(y.su.mul(0.9)) : float(1)));
      if (y.su) If(y.su.greaterThan(0.003), () => {
        const f = suyunAynasi(clamp(v.z, 0, 1)).mul(y.su).toVar();
        const dar = y.banka?.dar ?? float(0), dalga = vec2(sin(p.x.mul(210).add(p.y.mul(90)).add(sis.zaman.mul(2.1))), sin(p.y.mul(170).sub(p.x.mul(60)).sub(sis.zaman.mul(1.7)))).mul(dar).mul(TITRER), bakan = vec3(v.x.negate().add(dalga.x), v.y.negate(), v.z.add(dalga.y)), gordu = mix(aynadan(p, bakan, mix(float(0.03), float(0.008), dar)), aynadan(p, bakan, float(0.45)), mix(float(BULANIK), float(0.12), dar)).toVar();  // its water is never still, and thick with peat: of the bank close behind it one sees no edge
        if (y.banka) gordu.assign(mix(y.banka.renk.mul(renk.mul(s.x.mul(0.6).add(kartta.mul(y.banka.far).mul(max(dot(y.banka.n, l), 0)).div(Math.PI))).add(vec3(...AY_RENK).mul(s.y).mul(0.6).add(vec3(...GECE_RENK).mul(gok).mul(0.6)).mul(gece)).add((fener ? fener.renk : vec3(0)).mul(kiyida_).div(Math.PI))), gordu, y.banka.acik));
        out.assign(mix(out, gordu.mul(y.menis ? suyunda : float(1)), f));
      });
    });
    return vec4(out, uzaklik(p, goz));
  };
  // ---- things only write down what they are, and what is seen of them is lit once (goruntu/yaprak.ts); what has water, drops or a lamp of its own on it is lit at once
  const { turu, yazdir, cikti: yapraga, okuyan, yeri } = yaprakKur(ayna.oku.value, (p) => log2(length(cameraPosition.sub(p))), kare), ILERI = sordu('ileri');  // ileri: everything is lit at once, to compare
  const boya = (y: Yuzey, goz?: any): any => {
    if (goz) return isikla(y, goz);
    if (ILERI || y.hemen || y.su || y.nd || y.far || y.ay || y.yone || y.yakin || y.dolgu || y.isilti || y.kivilcim || y.menis || y.banka || y.fenersiz || y.kat) return isikla(y);
    return yazdir(y, float(turu(sayisi(y.gecir, 0), sayisi(y.egik, 1), sayisi(y.sarar, 0), y.uzakta ? 1 : 0)), float(0), y.gok ?? float(1));
  };
  const { arkada: _, ...sonra } = okuyan(({ p, tur: t, n, duz, renk: renk_, puruz, f0, dortte }, goz) => isikla({ p, n, duz, renk: renk_, puruz, f0, gok: dortte, gecir: t.x, egik: t.y, sarar: t.z, uzakta: t.w, kat: float(0) }, goz));
  const cikti = (isigi: any): any => (ILERI ? isigi : yapraga(isigi));
  /** What the lantern's own brass and tank send of its flame: beyaz is what a white wall in their place would send, reckoned once with all their shadows. Fenerin kendi lambası üç vattır (fener.py). */
  const kendinde = (p: any, n: any, renk_: any, metal: any, puruz: any, beyaz: any): any => {
    const v = normalize(cameraPosition.sub(p)), r = fener.yer.sub(p).toVar(), d2 = max(dot(r, r), 4e-5).toVar(), l = r.div(sqrt(d2)).toVar(), E = float(3 / (4 * Math.PI)).div(d2).toVar();
    const pay = clamp(dot(beyaz, vec3(1 / 3)).mul(Math.PI / 0.61).div(E.mul(max(dot(n, l), 0.08))), 0, 1), f0 = mix(vec3(0.04), renk_, metal);
    const parla = yansit({ p, n, renk: vec3(0), puruz: max(puruz, 0.22), f0 }, v, l, float(0.010).div(sqrt(d2))).mul(E).mul(pay);
    // and it mirrors the ground round it, which its own light lights
    const bak = reflect(v.negate(), n).toVar(), yer_ = p.add(bak.mul(max(p.z.sub(fener.zemin.x), 0.002).div(max(bak.z.negate(), 0.03)))), g = yer_.sub(fener.yer).toVar(), g2 = dot(g, g).add(1e-4).toVar(), gd = sqrt(g2);
    const yerde = fener.guc.mul(4 * Math.PI).div(g2).mul(max(g.z.negate(), 0).div(gd)).mul(fener.acik(g.div(gd))).mul(fener.zemin.y.div(Math.PI)).mul(smoothstep(0.0, 0.10, bak.z.negate())), F = f0.add(vec3(1).sub(f0).mul(pow(float(1).sub(clamp(dot(n, v), 0, 1)), 5)));
    return parla.mul(fener.renk).add(renk_.mul(beyaz).mul(mix(float(1), float(0.12), metal))).mul(fener.yanar).add(vec3(1.0, 0.90, 0.77).mul(fener.renk).mul(yerde.mul(0.35)).mul(F));
  };
  /** The glass of the burning headlight: as bright to each eye as its beam is on the way to that eye. */
  const camTavan = uniform(60000);
  const cam = (p: any, goz: any = cameraPosition): any => {
    const yol = normalize(goz.sub(p)).toVar(), on = dot(yol, vec3(yon)), a = dot(yol, vec3(yan)).div(max(on, 0.05)).toVar(), u = dot(yol, vec3(dik)).div(max(on, 0.05)).toVar(), kanal = sin(p.x.sub(lamba.x).mul(620)).mul(0.28).add(0.72);
    return vec4(renk.mul(min(sahne.lamba.desen.map(([pay_, genis, yuksek]) => exp(a.mul(a).div(genis ** 2).add(u.mul(u).div(yuksek ** 2)).mul(-0.5)).mul(pay_)).reduce((x: any, y: any) => x.add(y)).add(0.012).mul(select(on.greaterThan(0.05), float(1), float(0))).mul(sahne.lamba.guc * 4 * Math.PI / (Math.PI * GLASS ** 2)).mul(kanal), camTavan)), log2(length(goz.sub(p))));
  };
  return { cam, camTavan, uzaklik, yon, lamba, GLASS, kendinde, yanar: fener ? fener.yanar : float(0), boya, cikti, ...(ILERI ? {} : { sonra: { ...sonra, yeri } }), tel, yansit, aynadan, gok, cevre, ayGuc, renk, gece, kare };
}
