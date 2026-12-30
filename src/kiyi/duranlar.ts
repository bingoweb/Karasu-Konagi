// Who stands in the headlight's beam: the shore's dead, who breathe, and he himself, wherever he walks. Their outlines were taken from the bodies as the lamp sees them.
import { DataTexture, LinearFilter, LinearMipmapLinearFilter, NoColorSpace, RedFormat, UnsignedByteType, Vector3 } from 'three/webgpu';
import { Fn, If, clamp, float, log2, max, min, mix, select, sin, texture, uniform, vec2, vec3 } from '../goruntu/tsl.ts';
import { sayi, sordu } from '../goruntu/deneme.ts';
import { adim } from './huzme.ts';
import { KOK, ikili, json } from './kok.ts';
import type { Maske, Sahne } from './sis.ts';

const FENERI = sayi('feneri', 1.7);
const GOBEK = sayi('gobek', 0.026);  // the bright heart of that mirror: it draws the edge of his own shadow, near as he stands to it

export async function duranKur(sahne: Sahne, lamba: Vector3, v = KOK, siraliMi = true) {
  const goz = sahne.goz.KAM_kiyi_su!, kendi_ = sahne.goz.KAM_kiyi_saf!;  // nobody in the beam but the dead; and his own outline
  const [egik_, kalkik_, kendi] = await Promise.all([goz.maske.egik![0]!, goz.maske.kalkik![0]!, kendi_.maske.egik![0]!].map((k) => ikili(`${v}sis/${k.dosya}`))) as [ArrayBuffer, ArrayBuffer, ArrayBuffer], nefes = uniform(24);
  const perde = (k: Maske, veri: ArrayBuffer): DataTexture => {
    const t = new DataTexture(new Uint8Array(veri), k.en, k.boy, RedFormat, UnsignedByteType);
    t.minFilter = LinearMipmapLinearFilter; t.magFilter = LinearFilter; t.generateMipmaps = true; t.unpackAlignment = 1; t.colorSpace = NoColorSpace; t.needsUpdate = true;
    return t;
  };
  const sira = goz.maske.egik![0]!, sirada = { egik: perde(sira, egik_), kalkik: perde(goz.maske.kalkik![0]!, kalkik_) }, siraOku = texture(sirada.egik), siraOlcu = uniform(new Vector3(sira.uzak, sira.genis, sira.yuksek));
  // his own shadow: the outline was taken where he stood 5.2 metres before the lamp; wherever he walks it is the same man, only nearer or farther
  const O = kendi_.maske.egik![0]!, oOku = texture(perde(O, kendi)), O_YER = new Vector3(kendi_.yer[0], kendi_.yer[1], kendi_.yer[2]), kendisi = uniform(new Vector3(0, 0, 0)), kendiVar = uniform(0);
  // the joints of his legs as he stands in that outline: metres from his eye, to his right and up; and where they are now: aside, up, how much larger than life
  const DURAN = [[[-0.125, -0.75], [-0.129, -1.18], [-0.114, -1.585], [-0.143, -1.68]], [[0.065, -0.75], [0.064, -1.18], [0.072, -1.585], [0.107, -1.68]]] as const, ORTA = -0.03;
  const bacaklar = DURAN.map((b) => b.map(([x, z]) => uniform(new Vector3(x, z, 1)))), belKayar = uniform(new Vector3(0, 1, 0)), elinde = uniform(1);  // belKayar: how far his hips are aside of his head, how much of his height is left when he squats, how far the lantern swings
  const adimlar = await json(`${v}sis/adim.json`) as { an: number; eklem: Record<string, [number, number, number][]> };
  const LEVEL = 1.5, BUTUN = sayi('butunce', 0.85), DUVARDA_Y = 1.7, YUMUSAR = siraliMi ? 0 : sayi('yumusar', 0.8), YAPISIR = siraliMi ? 0 : sayi('yapisir', 0.16);  // how far the shadows are held together along one look, and where in the wall they are read
  /** The share of the lamp that gets past everybody who stands before the place. */
  const gecenYer = Fn(([r, bir]: any) => {
    const out = float(1).toVar(), pay_ = mix(r.xz.div(max(r.y, 0.05)), bir.xy, bir.z).toVar();
    const perdeyle = (oku: any, uv_: any, uzak: any) => {
      const arkada = clamp(r.y.sub(uzak).add(0.1).div(0.22), 0, 1).toVar(), icinde = uv_.x.greaterThan(0).and(uv_.x.lessThan(1)).and(uv_.y.greaterThan(0)).and(uv_.y.lessThan(1));
      out.mulAssign(float(1).sub(arkada.mul(arkada).mul(float(3).sub(arkada.mul(2))).mul(float(1).sub(select(icinde, oku.sample(uv_).level(LEVEL).r, float(1))))));
    };
    if (siraliMi) If(r.y.greaterThan(siraOlcu.x.sub(0.1)), () => {
      // they breathe: from the feet up each leans a little, never two at the same time
      const ayak = max(pay_.y.mul(siraOlcu.x).add(lamba.z), 0).div(1.6), yana = pay_.x.mul(siraOlcu.x);
      const salin = sin(nefes.mul(0.95).add(yana.mul(2.1))).add(sin(nefes.mul(0.41).add(yana.mul(1.3))).mul(0.8)).mul(ayak.mul(ayak)).mul(0.011).div(siraOlcu.x);
      perdeyle(siraOku, vec2(pay_.x.add(salin), pay_.y).add(siraOlcu.yz).div(siraOlcu.yz.mul(2)).toVar(), siraOlcu.x);
    });
    If(kendiVar.greaterThan(0.5), () => {
      const D = kendisi.y.sub(lamba.y), one = O.uzak, at = pay_.mul(D).sub(vec2(kendisi.x.sub(lamba.x), kendisi.z.sub(lamba.z)));  // metres from his eye, where the light passes him
      // behind him the edge of his shadow is as soft as the mirror's bright heart seems from there, laid into the plane where he stands
      const seviye = log2(max(r.y.sub(D), 0).div(max(r.y, 0.1)).mul(GOBEK / (O.genis * 2 * O.uzak / O.en)).add(2.2)).add(YUMUSAR).toVar();
      const resimde = (q: any): any => oOku.sample(q.add(vec2(O_YER.x - lamba.x, O_YER.z - lamba.z)).div(one).add(vec2(O.genis, O.yuksek)).div(vec2(O.genis * 2, O.yuksek * 2))).level(seviye.sub(clamp(q.x.negate().sub(0.45).div(0.03), 0, 1).mul(FENERI))).r;  // his fist and the lantern, small as they are, keep a sharper edge
      const arkada = clamp(r.y.sub(D.sub(0.15)).add(0.1).div(0.22), 0, 1).toVar(), q = at.toVar(), acik = float(1).toVar();  // from his very eyes on
      If(arkada.greaterThan(0).and(q.x.greaterThan(-0.80)).and(q.x.lessThan(0.45)).and(q.y.lessThan(0.25)), () => {
        If(q.y.greaterThan(belKayar.y.mul(-0.93)), () => {  // head, body and arms: over his swaying hips; the lantern swings from his fist
          const z = q.y.div(belKayar.y).toVar(), fener_ = clamp(q.x.negate().sub(0.455).div(0.015), 0, 1).mul(clamp(z.add(0.385).div(-0.03), 0, 1));
          const oteki = elinde.lessThan(0.5).and(q.x.lessThan(-0.05)).and(z.lessThan(-0.20)), x_ = select(oteki, q.x.negate().mul(clamp(z.add(0.32).div(-0.35), 0, 1).mul(YAPISIR).add(1)).mul(float(1).sub(clamp(z.add(0.42).div(0.22), 0, 1).mul(0.078))), q.x.add(fener_.mul(belKayar.z).mul(z.add(0.33)))).toVar();
          acik.assign(resimde(vec2(x_.sub(belKayar.x.mul(clamp(z.div(-0.75), 0, 1))), z)));
        });
        If(q.y.lessThan(belKayar.y.mul(-0.74)), () => {
          for (const [i, b] of bacaklar.entries()) {
            const u1 = q.y.greaterThan(b[1]!.y), u2 = q.y.greaterThan(b[2]!.y), D_ = DURAN[i]!.map(([x, z]) => vec2(x, z)), sec = (v: any[]): any => select(u1, v[0], select(u2, v[1], v[2]));
            const ust = sec(b).toVar(), alt = sec(b.slice(1)).toVar(), t = q.y.sub(ust.y).div(alt.y.sub(ust.y)).toVar(), c = mix(ust, alt, t).toVar(), d = mix(sec(D_), sec(D_.slice(1)), t).toVar(), x = d.x.add(q.x.sub(c.x).div(c.z)).toVar();
            If(i ? x.greaterThan(ORTA) : x.lessThan(ORTA), () => { acik.assign(min(acik, resimde(vec2(x, d.y)))); });
          }
        });
        acik.assign(mix(acik, 1, max(adim(0.34, 0.45, q.x), adim(-0.72, -0.80, q.x))));
      });
      out.mulAssign(float(1).sub(arkada.mul(arkada).mul(float(3).sub(arkada.mul(2))).mul(float(1).sub(acik))));
    });
    return out;
  });
  /** bir: the direction from the lamp (x and z for one metre ahead) in which everybody's outline is read, and how much it counts. */
  const gecen = (r: any, bir: any = vec3(0)): any => gecenYer(r, bir);
  /** Where a look from o along d meets the wall, as seen from the lamp; from close before the wall, or along it, this counts no more. */
  const duvardaki = (o: any, d: any): any => {
    const t = float(DUVARDA_Y).sub(o.y).div(max(d.y, 1e-3)).toVar(), r0 = o.add(d.mul(t)).sub(vec3(lamba)).toVar();
    return vec3(r0.xz.div(max(r0.y, 0.05)), float(BUTUN).mul(adim(1.2, 2.6, float(DUVARDA_Y).sub(o.y))).mul(adim(0.12, 0.35, d.y)));
  };
  /** The light that wanders in the fog comes from the lit fog round about: in the middle of his broad shadow a good part of it is missing. The grid knows only the dead's shadows,
   *  so his is taken from his outline, as soft as such light spreads in the wall (a third of a metre). */
  const YAYILIR = 0.33, EKSIK = 0.70; let kendisiz = sordu('kendisiz');
  const golgede = (r: any, bir: any = vec3(0)): any => {
    const D = kendisi.y.sub(lamba.y), at = mix(r.xz.div(max(r.y, 0.05)), bir.xy, bir.z).mul(D).sub(vec2(kendisi.x.sub(lamba.x), kendisi.z.sub(lamba.z)));
    const uv_ = at.add(vec2(O_YER.x - lamba.x, O_YER.z - lamba.z)).div(O.uzak).add(vec2(O.genis, O.yuksek)).div(vec2(O.genis * 2, O.yuksek * 2)), seviye = log2(float(YAYILIR * O.en / (O.genis * 2)).div(max(r.y, 1)).mul(D.div(O.uzak)).add(1));
    return float(1).sub(float(1).sub(oOku.sample(uv_).level(seviye).r).mul(EKSIK).mul(clamp(r.y.sub(D).div(1.5), 0, 1)).mul(kendiVar));
  };
  /** They bow, or they have raised their heads. */
  const baslar = (kalkik: boolean): void => {
    const ad = kalkik ? 'kalkik' : 'egik', q = goz.maske[ad]![0]!;
    siraOku.value = sirada[ad]; siraOlcu.value.set(q.uzak, q.genis, q.yuksek);
  };
  /** He stands there, his eyes at `p`; out of the beam he throws no shadow. */
  /** Where he stands, for his own shadow: his eyes; how many steps he has gone (times pi), how much he walks (0 to 1), how high his eyes are over his soles, how far the lantern has swung aside. */
  const dur = (p: Vector3, adim_ = 0, yurur = 0, boy = 1.62, salinim = 0): void => {
    kendisi.value.copy(p); kendiVar.value = p.y > lamba.y + 0.4 && !kendisiz ? 1 : 0;
    const e = adimlar.eklem, n = adimlar.an, f = ((adim_ / (2 * Math.PI) + 0.5) % 1) * n, i = Math.floor(f), s = f - i, al = (ad: string): number[] => { const a = e[ad]![i % n]!, b = e[ad]![(i + 1) % n]!; return a.map((v, c) => v + (b[c]! - v) * s); };
    const D = Math.max(p.y - lamba.y, 0.4), ex = p.x - lamba.x, ez = p.z - lamba.z, cok = Math.min(boy / 1.62, 1), bas = al('head')[0]!, kalca = (al('hipL')[0]! + al('hipR')[0]!) / 2 - bas;
    belKayar.value.set(kalca * yurur, cok, salinim);
    for (const [j, yan_] of ['L', 'R'].entries()) for (const [m, ad] of ['hip', 'knee', 'ank', 'sol'].entries()) {
      const [x, y, z] = al(ad + yan_) as [number, number, number], d = DURAN[j]![m]!, dz = -0.75 * cok + (d[1] + 0.75) / 0.93 * (boy - 0.75 * cok);  // standing, his legs reach from his hips to the ground
      const X = d[0] + (ORTA + x - bas - d[0]) * yurur, Z = dz + (z * 0.935 - boy - dz) * yurur, k = D / (D + y * 0.985 * yurur);  // what is farther from the lamp is smaller
      bacaklar[j]![m]!.value.set((ex + X) * k - ex, (ez + Z) * k - ez, k);
    }
  };
  return { gecen, duvardaki, golgede, baslar, dur, elinde, nefes, golgesiz: (v_: boolean): void => { kendisiz = v_; } };
}
