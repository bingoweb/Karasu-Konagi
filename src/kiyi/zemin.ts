// The ground of the shore out of the new build: two real muds whose photographs are pushed aside so that no clod comes twice, silt, prints full of water, and a film of
// it in every hollow. The look is blender/sahne/ayakkabilar.py, mud_material, once more. The strip with the shoes comes in both of its states.
import {
  Box3, BufferAttribute, BufferGeometry, ClampToEdgeWrapping, DataTexture, HalfFloatType, Mesh, NearestFilter, NodeMaterial, NoColorSpace, RepeatWrapping, RGFormat, UnsignedByteType, Vector2, type Texture, type Vector3, type QuadMesh,
} from 'three/webgpu';
import { Fn, If, abs, cameraPosition, clamp, dFdx, dFdy, dot, exp, float, floor, fract, int, interleavedGradientNoise, ivec2, length, max, mix, normalize, positionWorld, pow, screenCoordinate, select, sin, smoothstep, sqrt, texture, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import { suyunAynasi } from './isik.ts';
import { hamResim, yigin } from './resim.ts';
import { KOK, ikili, json } from './kok.ts';
import { ayar, sayi } from '../goruntu/deneme.ts';

interface Parca { en: number; boy: number; kose: [number, number]; adim: number; kayma: { en: number; boy: number; her: number }; duzeyler: { nokta: number; ucgen: number; kose: number[]; boy: number[] }[] }

const SIG_ = 0.040;  // metres the pools of the shore stand lower than the mould of the ground has them
const PARLAK = ayar('parlak', 0.17), KABARIK = ayar('kabarik', 1.5), KARA = ayar('kara', 0.52), KESKIN = sayi('keskin', -1), KIYIDA = sayi('kiyida', 0.0024), DOLU = ayar('dolumu', 0.55), SIG = ayar('sig', SIG_), SIRILSIKLAM = sayi('sirilsiklam', 0.28), ISILTI = ayar('isilti', 0.03), DIKTE = ayar('dikte', 0.25), MENIS = ayar('menis', 0.06), TANE = ayar('tane', 0.1), TANEFAR = ayar('tanefar', 0.1), TANEALT = ayar('tanealt', 0.05), TANEKABA = ayar('tanekaba', 3), EGIK = ayar('egik', 0.7);  // soaked mud: how much of its dry roughness is left, how much more its clods stand out for whoever looks along them, how much darker it is


const resim = async (ad: string, en: number, boy: number, tekrar: boolean): Promise<Texture> => {
  const t = await hamResim(ad, en, boy, 1, false, false, true);
  t.anisotropy = 16; t.wrapS = t.wrapT = tekrar ? RepeatWrapping : ClampToEdgeWrapping;
  return t;
};
function itme(veri: ArrayBuffer, en: number, boy: number): DataTexture {
  const t = new DataTexture(new Uint16Array(veri), en, boy, RGFormat, HalfFloatType);
  t.minFilter = t.magFilter = NearestFilter; t.colorSpace = NoColorSpace; t.wrapS = t.wrapT = ClampToEdgeWrapping; t.needsUpdate = true;  // read by its points, so that it needs no sampler
  return t;
}

const BATAK = sayi('batak', 1), IZDE = sayi('izde', 0.72);  // how soft the shore is where he stands; how much duller the brims of his prints are than the mud round them
/** The prints of his boots (iz_bas.py): the middle of each, how far it is turned, and how high the water in it stands before and after he has gone into the wood (-1: none). */
const IZLER: readonly (readonly [number, number, number, number, number])[] = [
  [0.115, 0.995, 0.10, 0.0368, -1], [-0.065, 1.015, -0.13, 0.0416, -1], [-0.214, 1.52, 0.295, 0.0590, 0.0590], [-0.056, 2.12, -0.29, 0.0933, 0.0915], [-0.060, 2.72, 0.42, 0.1281, 0.1281]];
const KIYISI = sayi('kiyisi', 0.40);  // how clearly a wide pool shows its far bank; close to it one sees it wholly
export async function zeminKur(sahne: { gol: number; sis: { slope: number } }, isik: { boya: (y: any, goz?: any) => any; cikti: (isigi: any) => any; sonra?: { yeri: (kacinci: any) => any; kendi: (kacinci: number, isigi: (p: any, goz: any) => any) => QuadMesh }; uzaklik: (p: any, goz?: any) => any; kare: any }, gizli: (p: any, goz: any) => any, kiyiSoz: Promise<any>, v = KOK) {
  const kiyi = await kiyiSoz;
  const [say, doku, yerler, dizin] = await Promise.all(['zemin', 'doku', 'yerler', 'esya'].map((ad) => json(`${v}${ad}.json`)));
  const adlar = ['camur_ince', 'camur_kesek', 'yaprak'] as const;
  const [desen, renkler] = await Promise.all([resim(`${v}desen.bin`, 1024, 1024, true), yigin(v, adlar.map((a) => `${a}_renk.jpg`), true)]), bicimler = kiyi.bicimler;
  const renkOku = texture(renkler), bicimOku = texture(bicimler), desenOku = texture(desen);
  const yumusak = (a: number, b: number, x: any, lo: any = 0, hi: any = 1): any => mix(float(lo), float(hi), smoothstep(float(a), float(b), x));
  /** Hue kept, less or more colourful, darker or lighter. */
  const ton = (c: any, dolu: number, acik: number): any => mix(vec3(max(c.x, max(c.y, c.z))), c, dolu).mul(acik);

  const tarama = (i: number, at: any, kaba: any) => {
    const m = doku[adlar[i]!].metre as number, e = doku[adlar[i]!].egim as number;
    const uv_ = vec2(at.y.negate(), at.x).div(m), b = (bicimOku.sample(uv_) as any).depth(int(i)).bias(kaba).toVar();  // Blender's box lays a picture on a level floor with u = -y and v = x
    const l = b.xy.sub(0.5).mul(2 * e);
    return { renk: (renkOku.sample(uv_) as any).depth(int(i)).bias(kaba).xyz, mat: b.w, egim: vec2(l.y, l.x.negate()), boy: b.z };
  };

  // where a shoe stands less of the sky comes to the mud round it, and the mud it has pressed aside is wetter: a chart of both states, two centimetres a point
  const G = { x: -4.4, y: 0, en: 440, boy: 290, adim: 0.02 }, golgeler = new Uint8Array(G.en * G.boy * 2);
  for (const [ad, hepsi] of Object.entries(yerler as Record<string, [string, ...number[]][]>)) {
    if (!ad.startsWith('ayak_') || ad.startsWith('ayak_suyu')) continue;
    const { kose, boy } = dizin[ad] as { kose: number[]; boy: number[] };
    for (const [kim, ...m] of hepsi) {
      const a = boy[0]! / 2, b = boy[1]! / 2, ox = kose[0]! + a, oy = kose[1]! + b, mx = m[0]! * ox + m[1]! * oy + m[3]!, my = m[4]! * ox + m[5]! * oy + m[7]!, c = Math.hypot(m[1]!, m[5]!), dx = m[1]! / c, dy = m[5]! / c, hal_ = kim.startsWith('KIYI_don_') ? 1 : 0;
      for (let j = Math.max(Math.floor((my - 0.45 - G.y) / G.adim), 0); j <= Math.min(Math.ceil((my + 0.45 - G.y) / G.adim), G.boy - 1); j++) for (let i = Math.max(Math.floor((mx - 0.45 - G.x) / G.adim), 0); i <= Math.min(Math.ceil((mx + 0.45 - G.x) / G.adim), G.en - 1); i++) {
        const X = G.x + (i + 0.5) * G.adim - mx, Y = G.y + (j + 0.5) * G.adim - my, u = (X * dy - Y * dx) / a, v_ = (X * dx + Y * dy) / b, uzak = Math.max(Math.hypot(u, v_) - 1, 0) * a, k = (j * G.en + i) * 2 + hal_, acik = 1 - golgeler[k]! / 255;
        golgeler[k] = Math.round(255 * (1 - acik * (1 - 0.72 * Math.exp(-uzak / 0.045))));
      }
    }
  }
  const golgeResmi = new DataTexture(golgeler, G.en, G.boy, RGFormat, UnsignedByteType);
  golgeResmi.minFilter = golgeResmi.magFilter = NearestFilter; golgeResmi.unpackAlignment = 1; golgeResmi.colorSpace = NoColorSpace; golgeResmi.needsUpdate = true;
  const golgeOku = texture(golgeResmi);
  /** How much of the sky the shoes take from a place of the mud. */
  const dibinde = (at: any, hal_: 0 | 1): any => {
    const q = at.sub(vec2(G.x, G.y)).div(G.adim).sub(0.5), q0 = floor(q).toVar(), f = q.sub(q0).toVar(), oku = (dx: number, dy: number): any => { const o: any = golgeOku.load(ivec2(clamp(q0.x.add(dx), 0, G.en - 1), clamp(q0.y.add(dy), 0, G.boy - 1)) as any); return hal_ ? o.y : o.x; };
    return mix(mix(oku(0, 0), oku(1, 0), f.x), mix(oku(0, 1), oku(1, 1), f.x), f.y);
  };

  const PARCALAR = ['serit', 'serit_don', 'toprak', 'iz', 'iz_don'] as const, DIP = PARCALAR.length + 1, kendileri: Partial<Record<(typeof PARCALAR)[number], QuadMesh[]>> = {};
  const parca = async (ad: (typeof PARCALAR)[number]) => {
    const karada_ = ad === 'toprak';
    const s = say[ad] as Parca, [a, b, k_, ...ag] = await Promise.all([resim(`${v}${ad}_a.bin`, s.en, s.boy, false), resim(`${v}${ad}_b.bin`, s.en, s.boy, false), ikili(`${v}${ad}_k.bin`), ...s.duzeyler.map((_, k) => ikili(`${v}${ad}_${k}.bin`))]);
    const A = texture(a), B = texture(b), K = texture(itme(k_, s.kayma.en, s.kayma.boy));
    const m = new NodeMaterial();
    m.fog = false; m.lights = false;
    /** derinde: the bed of the lake, a hand deep and more: the peat leaves nothing of its glints and crumbs, and no still water stands on it. */
    const isigi = (yeri_: any, goz: any, derinde = false): any => {
      const boya = vec4(0, 0, 0, isik.uzaklik(yeri_, goz)).toVar();
      // of the bed the eye gets what the lake's skin lets through and what the peat leaves, down and up again (red, which it leaves most of)
      const bakis = abs(normalize(yeri_.sub(goz)).z).toVar(), dipte = max(float(sahne.gol).sub(yeri_.z), 0), kalir = float(1).sub(suyunAynasi(bakis)).mul(exp(dipte.mul(-1.8).mul(float(1).add(float(1).div(sqrt(float(1).sub(float(1).sub(bakis.mul(bakis)).div(1.33 ** 2))))))));
      If(gizli(yeri_, goz).not().and(dipte.lessThan(0.05).or(kalir.greaterThan(0.03))), () => {
      // the triangles lie under the true ground where the water ends, and a millimetre or two beside it elsewhere: the look is taken back to where it meets the true one
      const p = yeri_.toVar(), bakan = normalize(yeri_.sub(goz)).toVar(), yuzde = float(0).toVar();
      if (!derinde) If(p.y.lessThan(kiyi.sinir).and(bakan.z.lessThan(-0.02)), () => {
        for (let i = 0; i < 4; i++) { const h = kiyi.yuk(ad, p.xy).toVar(); p.subAssign(bakan.mul(clamp(h.x.add(sahne.gol).sub(p.z).div(max(bakan.z.negate().add(dot(h.yz, bakan.xy)), 0.07)), -0.04, 0.10))); }
        // where a wall turns away from the eye it does not come to rest: there it stays with the mesh
        yuzde.assign(float(1).sub(smoothstep(0.0025, 0.0060, abs(kiyi.yuk(ad, p.xy).x.add(sahne.gol).sub(p.z)))));
        p.assign(mix(yeri_, p, yuzde));
      });
      const tam_ = derinde ? vec4(0) : kiyi.tam(ad, p.xy).toVar();
      if (!derinde) p.z.assign(mix(p.z, tam_.x.add(sahne.gol), yuzde));
      const at = p.xy.toVar(), yeri = at.sub(vec2(...s.kose)).div(s.adim).add(0.5).toVar(), uv_ = yeri.div(new Vector2(s.en, s.boy)).toVar();
      const one = A.sample(uv_).toVar(), iki = B.sample(uv_).toVar(), d = desenOku.sample(at.div(4)).toVar();
      const q = yeri.div(s.kayma.her).sub(0.5), q0 = floor(q).toVar(), qf = q.sub(q0).toVar();
      const oku = (dx: number, dy: number): any => K.load(ivec2(clamp(q0.x.add(dx), 0, s.kayma.en - 1), clamp(q0.y.add(dy), 0, s.kayma.boy - 1)) as any).xy;
      const itik = at.add(mix(mix(oku(0, 0), oku(1, 0), qf.x), mix(oku(0, 1), oku(1, 1), qf.x), qf.y)).toVar();
      const nz = one.xy.mul(2).sub(1).toVar(), duz = normalize(vec3(nz, max(float(1).sub(nz.dot(nz)), 0.01).sqrt())).toVar(), kaba = smoothstep(0.30, 0.75, float(1).sub(duz.z)).mul(karada_ ? 4 : ad === 'iz' || ad === 'iz_don' ? 0.6 : 2).add(KESKIN).toVar(), duvar = vec3(duz).toVar();
      if (!karada_) {
        const cevre = (x: number, y: number): any => A.sample(uv_.add(vec2(x / s.en, y / s.boy))).xy, yassi = nz.toVar();  // which way a whole wall leans, not each of its crumbs
        if (ad === 'iz' || ad === 'iz_don') {
          const orta = cevre(5, 1).add(cevre(-1, 5)).add(cevre(-5, -1)).add(cevre(1, -5)).div(4).mul(2).sub(1).toVar(), boyunca = vec2(orta.y.negate(), orta.x).div(max(length(orta), 0.05)).div(new Vector2(s.en, s.boy)).toVar();
          const yanda = (k: number): any => A.sample(uv_.add(boyunca.mul(k))).xy;
          yassi.assign(orta.add(yanda(6).add(yanda(-6)).add(yanda(12)).add(yanda(-12)).add(yanda(18)).add(yanda(-18)).div(6).mul(2).sub(1).mul(2)).div(3));
          duvar.assign(normalize(mix(duz, normalize(vec3(yassi, sqrt(max(float(1).sub(yassi.dot(yassi)), 0.01)))), smoothstep(0.12, 0.42, float(1).sub(duz.z)).mul(0.85))));
        }
        itik.subAssign(yassi.mul(clamp(p.z.sub(p.y.mul(0.052)), -0.07, 0.07)).div(sqrt(max(float(1).sub(yassi.dot(yassi)), 0.01)).add(1)));
      }  // laid on from above, a wall would draw the photograph out into streaks: the picture runs on along the wall as far as the wall is long
      const ince = tarama(0, itik, kaba), kesek = tarama(1, itik, kaba), yaprak = tarama(2, at, kaba), nerede = iki.x;
      const batak = karada_ ? float(0) : smoothstep(0.95, 0.45, p.x).mul(BATAK).toVar();  // left of the bride's shoe the shore lies lower: trodden to slurry
      const islak = yumusak(-0.05, 0.50, iki.y.add(d.x.sub(0.5).mul(1.1)).add(smoothstep(4.6, 2.6, p.y).mul(ad === 'toprak' ? SIRILSIKLAM * 0.6 : SIRILSIKLAM))).toVar(), yuksek = p.z.sub(sahne.gol).toVar(), ustte = select(yuksek.greaterThan(0), float(1), float(0)).toVar();
      // where the lake licks the mud a film of water stands on it and mirrors most of the low lamp's light away
      const yalanan = yumusak(0, 0.030, yuksek.add(d.y.sub(0.5).mul(0.014)), 0.50, 1), karada = ad === 'toprak';
      const su = karada ? clamp(iki.z.sub(0.25).div(0.75), 0, 1) : iki.z, ince_su = karada ? clamp(iki.z.mul(4), 0, 1) : iki.w;
      const zar = yumusak(0.15, 0.75, max(ince_su, smoothstep(0.007, 0, yuksek)).add(d.z.sub(0.5).mul(0.5))).toVar();
      let renk: any = mix(ton(ince.renk, 0.60, 1), ton(kesek.renk, 0.60, 1), nerede).mul(mix(vec3(0.70, 0.67, 0.62), vec3(0.55, 0.52, 0.47).mul(KARA.mul(float(1).sub(batak.mul(0.23)))), islak)).mul(yalanan);
      const kuru = mix(ince.mat.mul(0.80), kesek.mat.mul(1.25), nerede);
      let puruz: any = clamp(mix(kuru.mul(mix(float(0.60), PARLAK.mul(float(1).sub(batak.mul(0.30))), islak)), float(0.07), zar), 0.03, 1), egim: any = mix(ince.egim, kesek.egim, nerede).mul(yumusak(0.4, 1, zar, KABARIK.mul(float(1).sub(batak.mul(0.46))), 0.35));
      if (!karada) puruz = max(puruz, smoothstep(0.30, 0.62, float(1).sub(duz.z)).mul(0.62));  // a wall of mud is torn: it glints from a hundred places, not from one
      if (karada) {
        const duser = smoothstep(0.44, 0.56, iki.w.add(yaprak.boy.sub(0.5).mul(0.9))).toVar();  // the highest leaves reach out furthest over the mud
        renk = mix(renk, ton(yaprak.renk, 0.55, 1).mul(vec3(0.34, 0.31, 0.28)), duser);
        puruz = mix(puruz, yaprak.mat.mul(0.70), duser);
        egim = mix(egim, yaprak.egim, duser);
      }
      const havuz = karada ? su.mul(smoothstep(0.98, 0.9, su)) : su;  // under the road the land lies deep: there is no pool
      const kiyida = float(1).sub(smoothstep(0.0003, KIYIDA, yuksek)).mul(ustte);  // where the lake has just been a film of it still stands on the mud
      // the shore has been trodden an hour ago and is full to the brim: in the lowest hollows of the clods themselves the water stands level, more of it nearer the lake
      const cukurda = float(1).sub(mix(ince.boy, kesek.boy, nerede)).add(d.y.sub(0.5).mul(0.34)).add(smoothstep(1.6, 0, p.y).mul(0.05)), golcuk = smoothstep(0, 0.07, cukurda.sub(DOLU.sub(batak.mul(0.19)))).mul(smoothstep(0.25, 0.75, islak)).mul(smoothstep(0.955, 0.985, duz.z)).mul(ustte).mul(karada ? smoothstep(0.35, 0.1, iki.w) : ad === 'serit' || ad === 'iz' ? smoothstep(0.30, 0.62, length(p.xy.sub(vec2(0.025, 1.0)).mul(vec2(0.9, 1)))).mul(0.8).add(0.2) : 1);  // round his two prints the hollows have run dry into them
      const izde = karada_ ? [] : IZLER.map(([x, y, don, once, sonra]) => {
        const c = Math.cos(don), q = Math.sin(don), P = p.x.sub(x), Q = p.y.sub(y), a = P.mul(c).add(Q.mul(q)), b = Q.mul(c).sub(P.mul(q)), icinde = smoothstep(1.3, 1.05, length(vec2(a, b).div(vec2(0.075, 0.170)))).toVar(), su_ = ad.endsWith('_don') ? sonra : once;
        return [icinde, su_ < 0 ? float(0) : smoothstep(0.0020, 0.0004, p.z.sub(su_)).mul(icinde), su_ < 0 ? float(0) : smoothstep(0.0145, 0.0080, p.z.sub(su_)).mul(icinde)] as const;
      });
      const izinde = izde.reduce((a: any, [b]) => max(a, b), float(0)).toVar(), izsu = izde.reduce((a: any, [, b]) => max(a, b), float(0)).toVar(), izalti = izde.reduce((a: any, [, , b]) => max(a, b), float(0)).mul(float(1).sub(izsu)).toVar();
      const sig = karada_ ? float(0) : SIG.mul(float(1).sub(izinde)).toVar();
      const dolu = karada ? smoothstep(0, 0.0130 / 0.04, havuz) : mix(smoothstep(0.0002, 0.0026, havuz.mul(0.04).sub(tam_.w).sub(sig)).mul(smoothstep(0, 0.03, havuz)), izsu, izinde);  // a pool ends where the grain of the ground itself rises out of it
      const kenar = max(max(dolu, kiyida), golcuk).toVar(), bankaIsik = float(0).toVar();
      // the photograph's relief is carried on the slope as it was folded up with it
      const duz_su = smoothstep(0.0, 0.15, izsu).toVar(); duvar.assign(normalize(mix(duvar, vec3(0, 0, 1), duz_su)));
      const izduvar = izalti.mul(smoothstep(0.06, 0.30, float(1).sub(duz.z))).toVar();  // the walls of a print: pressed smooth by the boot, wet and dark
      const m_ = normalize(vec3(egim.mul(float(1).sub(izduvar.mul(0.25))).mul(float(1).sub(kenar.mul(izinde.mul(0.38).add(0.6)))).negate(), 1)).toVar(), pay_ = dot(m_.xy, duvar.xy).div(duvar.z.add(1)).toVar();
      const n = normalize(vec3(m_.xy.sub(duvar.xy.mul(pay_)).add(duvar.xy.mul(m_.z)), m_.z.mul(duvar.z).sub(dot(m_.xy, duvar.xy)))).toVar();
      n.assign(normalize(mix(n, vec3(0, 0, 1), duz_su))); puruz = max(puruz, izalti.mul(0.66)); const agzi = izinde.mul(float(1).sub(izsu)).mul(smoothstep(0.015, 0.12, float(1).sub(duz.z))).mul(smoothstep(0.30, 0.58, ince.boy.mul(0.6).add(d.x.mul(0.4)))).toVar(); puruz = max(puruz, agzi.mul(0.92));  // the grain of the mud breaks the light along the brim of a print
      // every small round swelling of the wet mud throws a lamp back from one point of it: a dot no larger than the picture can show, one to a cell, most of them faint
      const qg = p.xy.div(vec2(0.021, 0.047)).toVar(), ig = floor(qg).toVar(), zar_ = (a: number, b_: number): any => fract(sin(dot(ig, vec2(a, b_))).mul(43758.5453));
      const sap = qg.sub(ig).sub(vec2(zar_(127.1, 311.7), zar_(269.5, 183.3)).mul(0.6).add(0.2)).toVar(), gx = dFdx(qg).toVar(), gy = dFdy(qg).toVar(), det = gx.x.mul(gy.y).sub(gx.y.mul(gy.x)).toVar();
      const sn = vec2(sap.x.mul(gy.y).sub(sap.y.mul(gy.x)), sap.y.mul(gx.x).sub(sap.x.mul(gx.y))).div(select(abs(det).lessThan(1e-9), float(1e-9), det)).toVar();
      const isilti = exp(dot(sn, sn).div(-0.5)).mul(pow(zar_(419.2, 371.9), 12)).mul(ISILTI).mul(smoothstep(0.42, 0.72, d.x.mul(0.6).add(d.z.mul(0.4)))).mul(smoothstep(0.9, 2.2, float(1).div(max(max(abs(gy.y), abs(gx.y)), 1e-4)))).mul(islak).mul(ustte).mul(float(1).sub(kenar)).mul(smoothstep(0.38, 0.66, mix(ince.boy, kesek.boy, nerede)));
      // and the crumbs of the photographed mud itself: whatever stands out over what lies round it throws a lamp back from its top, in the shape it has
      const sade = (i: number): any => (bicimOku.sample(vec2(itik.y.negate(), itik.x).div(doku[adlar[i]!].metre as number)) as any).depth(int(i)).bias(TANEKABA).z, tepe = mix(ince.boy.sub(sade(0)), kesek.boy.sub(sade(1)), nerede).toVar();
      const nemde = islak.mul(ustte).mul(float(1).sub(kenar)).toVar(), taneler = smoothstep(TANEALT, TANEALT.add(0.10), tepe.add(d.z.sub(0.5).mul(0.05))).mul(smoothstep(0.30, 0.62, d.y.mul(0.5).add(d.x.mul(0.5)))).mul(nemde).toVar();
      // the rim of standing water, by how far the point is from where it ends
      const dik = max(length(duvar.xy).div(max(duvar.z, 0.1)), 0.04).toVar(), icte = (karada ? float(1) : havuz.mul(0.04).sub(tam_.w).sub(sig)).div(dik).toVar(), dista = yuksek.div(dik).toVar();
      const serit_ = max(karada ? float(0) : smoothstep(0, 0.0006, icte).mul(float(1).sub(smoothstep(0.0009, 0.0026, icte))).mul(smoothstep(0, 0.03, havuz)), smoothstep(-0.0006, 0.0005, dista).mul(float(1).sub(smoothstep(0.0009, 0.0026, dista))).mul(ustte)).mul(smoothstep(0.3, 0.6, d.z.mul(0.7).add(d.x.mul(0.3))).mul(0.8).add(0.2)).toVar();
      const dibi = ad === 'toprak' ? float(0) : dibinde(at, ad.endsWith('_don') ? 1 : 0).toVar();
      // still water shows whatever stands over it that way: close to its far bank the bank, as the low lamp lights it
      const banka = vec4(0, 0, 0, 1).toVar(), bankaYon = vec3(0, 0, 1).toVar(), dar = float(izinde).toVar();
      if (!derinde) If(kenar.greaterThan(0.05).and(p.y.lessThan(kiyi.sinir)).and(bakan.z.lessThan(-0.02)), () => {
        const k = kiyi.kiyisinda(ad, p.xy, yuksek, bakan, interleavedGradientNoise(screenCoordinate.xy.add(isik.kare.mul(5.588238)))).toVar(), uvb = k.yz.sub(vec2(...s.kose)).div(s.adim).add(0.5).div(new Vector2(s.en, s.boy)), ob = (A.sample(uvb) as any).level(0).toVar(), nb = ob.xy.mul(2).sub(1).toVar();
        const yakinda = smoothstep(0.42, 0.16, length(k.yz.sub(p.xy))).toVar(); dar.assign(max(dar, yakinda.mul(float(1).sub(k.x))));
        bankaYon.assign(normalize(vec3(nb, max(float(1).sub(nb.dot(nb)), 0.01).sqrt()))); banka.assign(vec4(vec3(0.052, 0.045, 0.037), mix(float(1), k.x, mix(float(KIYISI), float(1), yakinda)))); bankaIsik.assign(ob.z);
      });
      const durgun = float(1).sub(kenar.mul(izinde)).toVar();
      boya.assign(isik.boya({
        p, n, duz: duvar, ...(derinde ? {} : { kivilcim: taneler.mul(TANE).mul(durgun), menis: { yukari: duvar.xy.negate().div(max(length(duvar.xy), 1e-3)), guc: serit_.mul(MENIS).mul(float(1).sub(izinde)) }, su: kenar, banka: { renk: banka.xyz, acik: banka.w, n: bankaYon, far: bankaIsik, dar }, isilti: isilti.mul(durgun).add(taneler.mul(TANEFAR).mul(float(1).sub(batak.mul(0.8)))) }), renk: renk.mul(float(1).sub(dibi.mul(0.40))).mul(karada ? float(1) : float(1).sub(smoothstep(0.10, 0.45, float(1).sub(duz.z)).mul(DIKTE)).mul(float(1).sub(izduvar.mul(0.62)))).mul(mix(vec3(1), vec3(0.62, 0.66, 0.60).mul(0.4), kenar)).mul(mix(float(1), float(0.55), kenar.mul(izinde))).mul(float(1).sub(izalti.mul(0.60))), puruz, f0: vec3(0.08).mul(mix(float(0.205), float(0.455), islak).mul(ustte).add(0.045)).mul(float(1).sub(izalti.mul(IZDE))), gok: one.w.mul(float(1).sub(dibi)), far: clamp(one.z, 0, 1), egik: mix(float(EGIK), float(1), kenar), /* of rough mud seen from the side one sees the slopes that lean to the eye: they mirror far less than a level pool */
      }, goz));
      boya.xyz.mulAssign(select(dipte.lessThan(0.05), float(1), smoothstep(0.03, 0.07, kalir)));
      });
      return boya;
    };
    // the dearest surface of all, and the finest net: it only says where it lies, and is reckoned once wherever it is seen
    const kacinci = PARCALAR.indexOf(ad) + 1;
    if (isik.sonra) { kendileri[ad] = [isik.sonra.kendi(kacinci, isigi)]; if (karada_) kendileri[ad].push(isik.sonra.kendi(DIP, (p, goz) => isigi(p, goz, true))); }
    m.fragmentNode = isik.sonra ? isik.sonra.yeri(karada_ ? select(positionWorld.z.lessThan(sahne.gol - 0.06), DIP, kacinci) : kacinci) : isik.cikti(Fn(() => isigi(positionWorld, cameraPosition))());
    return s.duzeyler.map((dz, k) => {
      const ham = ag[k]!, g = new BufferGeometry();
      g.setAttribute('position', new BufferAttribute(new Uint16Array(ham, 0, dz.nokta * 4), 4, true));
      g.setIndex(new BufferAttribute(new Uint32Array(ham.slice(dz.nokta * 8)), 1));
      const o = new Mesh(g, m);
      o.position.fromArray(dz.kose); o.scale.fromArray(dz.boy.map((x) => x || 1)); o.frustumCulled = false; o.name = `${ad}_${k}`; o.updateMatrixWorld();
      return o;
    });
  };
  const [serit, don, toprak, iz, izDon] = await Promise.all(PARCALAR.map(parca));
  // from far off, where its triangles would be smaller than a point of the picture, the strip is drawn with its coarse net: every point of it finds the true height by itself
  const uzaktan = [serit!, don!, iz!, izDon!].map((d, i) => { const o = new Mesh(d[1]!.geometry, d[1]!.material); o.position.copy(d[1]!.position); o.scale.copy(d[1]!.scale); o.frustumCulled = false; o.name = `${d[1]!.name}_uzaktan`; o.updateMatrixWorld(); const k = d[1]!.position; return { o, ince: d[0]!, kutu: new Box3(k.clone(), k.clone().add(d[1]!.scale)), sapma: i < 2 ? 0.006 : 0.003, uzakta: false }; });
  let sonra_ = false;
  const gor = (): void => { for (const [i, u] of uzaktan.entries()) { const var_ = (i % 2 === 1) === sonra_; u.ince.visible = var_ && !u.uzakta; u.o.visible = var_ && u.uzakta; } };
  const kendi = Object.values(kendileri).flat();
  /** Which of the two strips he sees: as he came, or as he finds it when he looks back. */
  const hal = (sonra: boolean): void => { sonra_ = sonra; for (const o of [serit, iz]) o![1]!.visible = !sonra; for (const o of [don, izDon]) o![1]!.visible = sonra; for (const [ad, qs] of Object.entries(kendileri)) for (const q of qs) q.visible = ad === 'toprak' || ad.endsWith('_don') === sonra; gor(); };
  hal(false);
  /** Before each picture: `kare` is how many points of it a metre has that lies a metre off. */
  const bak = (yer: Vector3, kare: number): void => { for (const u of uzaktan) { const e = u.sapma * kare / Math.max(u.kutu.distanceToPoint(yer), 0.1); u.uzakta = e < (u.uzakta ? 0.70 : 0.60); } gor(); };
  return { bak, kendi, yakin: [serit![0]!, don![0]!, toprak![0]!, iz![0]!, izDon![0]!, ...uzaktan.map(({ o }) => o)], uzak: [serit![1]!, don![1]!, toprak![1]!, iz![1]!, izDon![1]!], hal };
}
