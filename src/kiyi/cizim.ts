// The picture, pass by pass: what stands there; the same once more on its head, as the lake mirrors it; the fog before both; all of it in the light of the scene; many pictures into one; the film.
// How finely it is drawn may change at any time (olcekle): its passes read their sizes, and only its sheets are cut anew. For a window of another size the whole of it is made anew (cizimKur) and the old one let go (birak).
import { DepthTexture, LinearMipmapLinearFilter, Matrix4, Mesh, NearestFilter, PerspectiveCamera, Plane, Scene, UnsignedByteType, Vector3, Vector4, type NodeMaterial, type QuadMesh, type RenderTarget, type WebGPURenderer } from 'three/webgpu';
import { If, abs, clamp, exp, exp2, float, floor, interleavedGradientNoise, ivec2, log2, max, min, mix, normalize, positionGeometry, screenCoordinate, screenUV, select, sqrt, tekil, texture, uniform, vec2, vec3, vec4 } from '../goruntu/tsl.ts';
import { sayi, sordu } from '../goruntu/deneme.ts';
import { filmKur, hedefKur, tam, tamIki, topla } from '../goruntu/film.ts';
import { UZAK } from '../goruntu/cizer.ts';
import { gozKur } from '../goruntu/goz.ts';
import { daginik } from '../goruntu/kesik.ts';
import { AYNA_EVRE, aynaSirasi, daginiklik } from '../goruntu/sira.ts';
import { taaKur } from '../goruntu/taa.ts';
import type { Sahne } from './sis.ts';

const GENIS = 1.15;       // the mirrored picture looks so much wider than the eye: ripples mirror what lies beside it, too
const SUZ = sayi('suz', 0.40), SUZGEC = sayi('suzgec', 7);  // neighbours in the fog's picture whose light differs by more than this share are left alone; how many of its points about it is levelled
const SARKMA = 1.25;      // by so many times the grain round it the past may differ from what is seen now
const SATRANC = !sordu('dolu');  // each picture looks into the fog at every other point only, as on a chessboard, and the next one at the others
const ALFA = sayi('alfa', 0.08), AYNALI = !sordu('aynasiz'), TAALI = !sordu('taasiz');

/** The window, how much finer or coarser than it things are drawn, and how fine the fog and the mirrored picture are against those. */
export interface Olculer { en: number; boy: number; olcek: number; sis: number; ayna: number }
/** An eye: where it is, its three axes (to the right, up, backwards), and how far it sees aside and up on every metre. */
export interface Bakan { yer: Vector3; sag: Vector3; yukari: Vector3; arka: Vector3; ax: number; ay: number }
type Secen = (kamera: PerspectiveCamera, boy: number) => void;

const golKadar = (w: number, h: number): RenderTarget => hedefKur(w, h, { minFilter: LinearMipmapLinearFilter, generateMipmaps: true });
const hamKadar = (w: number, h: number): RenderTarget => hedefKur(w, h, { minFilter: NearestFilter, magFilter: NearestFilter, depthBuffer: true });

/** What every wet thing asks of the mirrored picture. The things are made once; whichever picture is drawn now lays its sheets in here. `goz` is where he stood when it was drawn: it is one to three pictures old. */
export function aynaKur(gol: number) {
  return { oku: texture(golKadar(4, 4).texture), ham: texture(hamKadar(4, 4).texture), en: uniform(4), boy: uniform(4), duzlem: uniform(gol), genis: GENIS, goz: gozKur(), var: uniform(0) };
}
/** What he carries goes with him: how it has moved since the last picture, and how near a thing must be to be carried by him (nothing is, while it stands). */
export const tasinanKur = () => ({ once: new Matrix4(), nasil: uniform(new Matrix4()), yakin: uniform(0) });

export interface Parcalar {
  sahne: Sahne; sis: any; isik: any; fener: any; gokte: (yon: any) => any; agx: ArrayBuffer;
  ayna: ReturnType<typeof aynaKur>; tasinan: ReturnType<typeof tasinanKur>; poz: any; perde: any;
  aynasiz?: boolean;  // there is no lake: nothing is drawn once more on its head
  onde?: Scene;  // a flame, panes of glass, the skin of the lake: laid over the finished light, where things only write down what they are and are lit afterwards (isik.sonra)
  aynadaOnde?: Scene;  // the same in the mirrored picture
  kendi?: QuadMesh[];  // what reckons its own light where it wrote down only its place; visible: whether it is there now
}

/** From the mirror's eye only what stands over the mirror may be seen: its near plane is laid into the mirror itself (Lengyel's way). */
function aynadanKes(k: PerspectiveCamera, z: number): void {
  const d = new Plane().setFromNormalAndCoplanarPoint(new Vector3(0, 0, 1), new Vector3(0, 0, z)).applyMatrix4(k.matrixWorldInverse), c = new Vector4(d.normal.x, d.normal.y, d.normal.z, d.constant), m = k.projectionMatrix.elements;
  const q = new Vector4((Math.sign(c.x) + m[8]!) / m[0]!, (Math.sign(c.y) + m[9]!) / m[5]!, -1, (1 + m[10]!) / m[14]!);
  c.multiplyScalar(1 / c.dot(q));
  m[2] = c.x; m[6] = c.y; m[10] = c.z; m[14] = c.w;
}

/** The finished light keeps the depth of the things it lies on: what is laid over it afterwards is hidden by them. */
const derinligi = (r: RenderTarget): object => { r.depthTexture ??= new DepthTexture(r.width, r.height); return { depthBuffer: true, depthTexture: r.depthTexture }; };

function kur(cizer: WebGPURenderer, o: Olculer, p: Parcalar) {
  const { sahne, sis, isik, fener, gokte, ayna, tasinan, poz } = p, { en, boy } = o, aynali = AYNALI && !p.aynasiz;
  const ikinin = (n: number): number => 2 ** Math.round(Math.log2(n));  // its coarser levels are read: see film.ts
  /** So many points the picture has at a scale, the fog in it, and the mirrored one. */
  const boylar = (olcek: number): Record<'W' | 'H' | 'Sw' | 'Sh' | 'Aw' | 'Ah', number> => { const W = Math.round(en * olcek), H = Math.round(boy * olcek); return { W, H, Sw: Math.round(W * o.sis), Sh: Math.round(H * o.sis), Aw: aynali ? ikinin(W * o.ayna * GENIS) : 4, Ah: aynali ? ikinin(H * o.ayna * GENIS) : 4 }; };
  let B = boylar(o.olcek);
  const W = tekil(B.W), H = tekil(B.H), Sw = tekil(B.Sw), Sh = tekil(B.Sh), Aw = tekil(B.Aw), Ah = tekil(B.Ah), kesilir: (() => void)[] = [];  // what is cut anew for another scale
  const sonra = isik.sonra, ham = sonra ? hedefKur(B.W, B.H, { minFilter: NearestFilter, magFilter: NearestFilter, depthBuffer: true, count: 3 }) : hamKadar(B.W, B.H), aydin = sonra ? hedefKur(B.W, B.H, { minFilter: NearestFilter, magFilter: NearestFilter, ...derinligi(ham) }) : ham, aynaUc = sonra && aynali ? hedefKur(B.Aw, B.Ah, { minFilter: NearestFilter, magFilter: NearestFilter, depthBuffer: true, count: 3 }) : null, aynaHamlar = [0, 1].map(() => hedefKur(B.Aw, B.Ah, { minFilter: NearestFilter, magFilter: NearestFilter, ...(aynaUc ? derinligi(aynaUc) : { depthBuffer: true }) })) as [RenderTarget, RenderTarget], aynaHedef = golKadar(B.Aw, B.Ah), isikHedef = hedefKur(B.W, B.H);
  const aynaya = (): void => { ayna.oku.value = aynaHedef.texture; ayna.ham.value = aynaHamlar[1].texture; ayna.en.value = B.Aw; ayna.boy.value = B.Ah; };
  aynaya();
  const kamera = new PerspectiveCamera(), aynaKamera = new PerspectiveCamera();
  for (const k_ of [kamera, aynaKamera]) { k_.matrixAutoUpdate = false; k_.matrixWorldAutoUpdate = false; k_.near = 0.06; k_.far = 900; }

  // ---- the fog, half as fine; each picture is mixed into the last ones, which are moved to where they are seen now
  if (sonra) ham.textures[1]!.type = UnsignedByteType; if (aynaUc) aynaUc.textures[1]!.type = UnsignedByteType;
  const boyunca = (): void => { for (const r of [ham, aydin, ...(aynaUc ? [aynaUc] : []), ...aynaHamlar]) cizer.initRenderTarget(r); };  // the depth they share is cut once for all of them, before anything is drawn into it
  boyunca();
  const suzAn = tekil(0), sayac = () => ({ pay: tekil(1), sirada: tekil(0) }), asil = sayac(), aynanin = sayac(), on = gozKur(tekil), aynadaOn = gozKur(tekil);
  /** At which point of the last picture one saw what lies there. */
  const onceNerede = (q: any): any => on.nerede(q.sub(on.yer));
  const aydinCiz = sonra && tam(sonra.aydinlat), ustuneler = [p.onde ?? new Scene(), p.aynadaOnde ?? new Scene()] as const;
  // all that lights the picture goes over it in one pass: first the light of what was written down, then what reckons its own, then what is laid over it
  const ORTU = 'isik_ortusu', kendileri: [Mesh, QuadMesh][] = [];
  if (aydinCiz) for (const s of ustuneler) {
    for (const x of s.children.filter((y) => y.name === ORTU)) { s.remove(x); (x as Mesh).dispatchEvent({ type: 'dispose' } as never); }  // those of the last window
    for (const [i, q] of [aydinCiz, ...p.kendi ?? []].entries()) {
      const m = q.material as NodeMaterial, x = new Mesh(q.geometry, m);
      m.vertexNode ??= vec4(positionGeometry.xy, 0, 1); x.name = ORTU; x.frustumCulled = false; x.renderOrder = i - 1000; s.add(x);
      if (i) kendileri.push([x, q]);
    }
  }
  const hamOku = texture(aydin.texture), aynaHamOku = texture(aynaHamlar[1].texture);
  const ters = (u: any): any => vec2(u.x, float(1).sub(u.y));  // the mirrored picture is drawn upside down
  const suya = (d: any): any => ayna.duzlem.sub(ayna.goz.yer.z).div(d.z);
  /** How far one sees at a point of the picture: to what stands there, or to the skin of the lake over it. */
  const uzaklik = (u: any, d: any): any => min(exp2(hamOku.sample(u).level(0).a), select(d.z.lessThan(-1e-4), float(sahne.gol).sub(sis.yer.z).div(d.z), float(UZAK)));
  const katman = (w: any, h: any, isin: (u: any) => any, { pay, sirada }: ReturnType<typeof sayac>, yonu: () => any, once: (d: any, t: any) => any, uc?: (u: any) => any) => {
    const hedef = [0, 1].map(() => hedefKur(w.value, h.value, { count: 2 })), onceki = texture(hedef[1]!.textures[0]!), onceki2 = texture(hedef[1]!.textures[1]!);
    const yarisi = (): number => SATRANC ? Math.ceil(w.value / 2) : w.value, w2 = tekil(yarisi()), tek = hedefKur(w2.value, h.value, { count: 2 }), tekOku = texture(tek.textures[0]!), tekOku2 = texture(tek.textures[1]!);
    const cift = (v: any): any => v.sub(floor(v.div(2)).mul(2));  // 0 or 1
    const bakilan = tamIki((ikinci) => sis.yuru(() => {
      const q = floor(screenCoordinate.xy).toVar(), at = (SATRANC ? vec2(q.x.mul(2).add(cift(q.y.add(sirada))), q.y) : q).toVar();
      return { ...isin(at.add(0.5).div(vec2(w, h)).toVar()), at };
    }, { ikinci })());
    const biriken = tamIki((ikinci) => {
      const at = floor(screenCoordinate.xy).toVar(), bakildi = (SATRANC ? cift(at.x.add(at.y).add(sirada)).lessThan(0.5) : float(0).lessThan(1)).toVar();
      const al = (oku_: any, y: any): any => { const q = at.add(y); return oku_.load(ivec2(clamp(vec2(SATRANC ? floor(q.x.sub(cift(q.y.add(sirada))).div(2).add(0.25)) : q.x, q.y), vec2(0), vec2(w2, h).sub(1)))); };
      const s = vec4(0).toVar(), e = float(0).toVar(), sag_ = float(0).toVar(), m = vec4(0).toVar(), m2 = vec4(0).toVar(), n = float(0).toVar(), n2 = float(0).toVar(), ag = float(0).toVar();
      // how far a look went, as a power of two: a hand before the wall of fog and the wall beside it have nothing to tell each other
      const uzagi = (y: any): any => uc!(clamp(at.add(y).add(0.5).div(vec2(w, h)), 0, 1)), sonu = (uc ? uzagi(vec2(0)) : float(9)).toVar();
      // the nine nearest points one has looked at now: from one of them, and from a point between them
      const KENDI = SATRANC ? [[0, 0], [1, 1], [-1, 1], [1, -1], [-1, -1], [2, 0], [-2, 0], [0, 2], [0, -2]] as const : [[0, 0], [1, 0], [0, 1], [-1, 0], [0, -1], [2, 2], [-2, 2], [2, -2], [-2, -2]] as const;
      const ARADA = [[1, 0], [-1, 0], [0, 1], [0, -1], [2, 1], [-2, -1], [1, -2], [-1, 2], [-2, 1]] as const;
      for (const [i, a] of KENDI.entries()) {
        const y = (SATRANC ? select(bakildi, vec2(...a), vec2(...ARADA[i]!)) : vec2(...a)).toVar();
        const c = al(tekOku, y).toVar(), f = al(tekOku2, y).r.toVar(), g = (uc && (SATRANC || i) ? exp(abs(min(uzagi(y), 3).sub(min(sonu, 3))).mul(-8)) : float(1)).toVar();
        if (i < 4) { const b = select(bakildi, float(i ? 0 : 1), g.add(1e-4)).toVar(); s.addAssign(c.mul(b)); e.addAssign(f.mul(b)); sag_.addAssign(b); }  // what one sees at this very point, or between its four neighbours
        m.addAssign(c.mul(g)); m2.addAssign(c.mul(c).mul(g)); n.addAssign(f.mul(g)); n2.addAssign(f.mul(f).mul(g)); ag.addAssign(g);
      }
      ag.addAssign(1e-5); m.divAssign(ag); m2.divAssign(ag); n.divAssign(ag); n2.divAssign(ag); s.divAssign(sag_); e.divAssign(sag_);
      const d = yonu(), u = select(exp2(sonu).lessThan(tasinan.yakin), screenUV, once(d, exp2(m.b))).toVar(), icinde = u.x.greaterThan(0).and(u.x.lessThan(1)).and(u.y.greaterThan(0)).and(u.y.lessThan(1));
      const once_ = onceki.sample(u).level(0).toVar(), once2 = onceki2.sample(u).level(0).toVar(), yay = sqrt(max(m2.sub(m.mul(m)), 0)).mul(SARKMA).add(1e-5).toVar(), yay2 = sqrt(max(n2.sub(n.mul(n)), 0)).mul(SARKMA).add(1e-6).toVar();
      const tut = clamp(once_, m.sub(yay), m.add(yay)).toVar(), tut2 = clamp(once2.r, n.sub(yay2), n.add(yay2)).toVar();
      // how many pictures stand behind what was seen here; what had to be held back counts for less
      const tasan = abs(tut.r.sub(once_.r)).div(max(max(once_.r, m.r), 1e-4)), ayni = abs(min(once2.b, 3).sub(min(sonu, 3))).lessThan(0.25), kac = select(icinde.and(ayni), once2.g, float(0)).mul(float(1).sub(clamp(tasan.mul(2), 0, 1).mul(0.6))).toVar();
      const q = max(SATRANC ? pay.mul(select(bakildi, float(1.5), float(0.5))) : pay, float(1).div(kac.add(1))).toVar(), ince = clamp(kac.div(4), 0, 1).toVar();
      ikinci.assign(vec4(mix(tut2, mix(n, e, ince), q), min(kac.add(1), float(1).div(pay)), sonu, 1));
      return mix(tut, mix(m, s, ince), q);
    });
    const oku = texture(hedef[0]!.textures[0]!), oku2 = texture(hedef[0]!.textures[1]!);
    // the grain that is left lies between neighbours: they are levelled where they looked as far and saw about as much light; what the past keeps is not touched by it
    const temiz = uc && SUZ > 0 ? hedefKur(w.value, h.value, { count: 2 }) : null, simdi = texture(hedef[0]!.textures[0]!), simdi2 = texture(hedef[0]!.textures[1]!);
    const suz = temiz && tamIki((ikinci) => {
      const at = floor(screenCoordinate.xy).toVar(), al = (o_: any, x: number, y: number): any => o_.load(ivec2(clamp(at.add(vec2(x, y)), vec2(0), vec2(w, h).sub(1))));
      const c = al(simdi, 0, 0).toVar(), c2 = al(simdi2, 0, 0).toVar(), top = vec4(0).toVar(), top2 = float(0).toVar(), ag = float(0).toVar();
      const parlak = (s: any): any => s.r.mul(isik.renk.y).add(s.g.mul(0.3)), don = interleavedGradientNoise(at.add(suzAn.mul(5.588238))).mul(2 * Math.PI).toVar();
      // one point alone is no measure for its neighbours: it is grainy itself
      const olcut = parlak(c).mul(2).toVar();
      for (const [x, y] of [[1, 0], [-1, 0], [0, 1], [0, -1]] as const) olcut.addAssign(parlak(al(simdi, x, y)));
      olcut.divAssign(6);
      const olcu = olcut.mul(SUZ).add(1e-4).toVar();
      for (let j = 0; j < 15; j++) {
        const uz = SUZGEC * Math.sqrt(j / 14), aci = don.add(j * 2.399963), y_ = vec2(aci.cos(), aci.sin()).mul(uz).add(0.5).floor().toVar(), yeri = ivec2(clamp(at.add(y_), vec2(0), vec2(w, h).sub(1)));
        const s = simdi.load(yeri).toVar(), s2 = simdi2.load(yeri).toVar(), fark = parlak(s).sub(olcut).div(olcu).toVar();
        const g = exp(fark.mul(fark).negate()).mul(exp(abs(min(s2.b, 3).sub(min(c2.b, 3))).mul(-8))).mul(Math.exp(-1.1 * j / 14)).add(1e-6).toVar();
        top.addAssign(s.mul(g)); top2.addAssign(s2.r.mul(g)); ag.addAssign(g);
      }
      ikinci.assign(vec4(top2.div(ag), c2.g, c2.b, 1));
      return top.div(ag);
    });
    if (temiz) { oku.value = temiz.textures[0]!; oku2.value = temiz.textures[1]!; }
    kesilir.push(() => { w2.value = yarisi(); tek.setSize(w2.value, h.value); for (const h_ of temiz ? [...hedef, temiz] : hedef) h_.setSize(w.value, h.value); });
    return { hedef, oku, oku2, ciz: (sira_: number): void => {
      onceki.value = hedef[1 - sira_]!.textures[0]!; onceki2.value = hedef[1 - sira_]!.textures[1]!;
      cizer.setRenderTarget(tek); bakilan.render(cizer);
      cizer.setRenderTarget(hedef[sira_]!); biriken.render(cizer);
      if (temiz && suz) { simdi.value = hedef[sira_]!.textures[0]!; simdi2.value = hedef[sira_]!.textures[1]!; suzAn.value = (suzAn.value + 1) % 64; cizer.setRenderTarget(temiz); suz.render(cizer); }
      else { oku.value = hedef[sira_]!.textures[0]!; oku2.value = hedef[sira_]!.textures[1]!; }
    } };
  };
  const dogru = katman(Sw, Sh, (u) => { const d = sis.bakis(1, u).toVar(); return { koken: sis.yer, yon: d, son: uzaklik(u, d) }; }, asil, () => sis.bakis(), (d, t) => onceNerede(sis.yer.add(d.mul(t))), (u) => hamOku.sample(u).level(0).a);
  // the same fog once more, as it stands on its head in whatever is wet: from the mirror on, upwards
  const aynadaSon = (d: any, u: any = screenUV): any => max(exp2(aynaHamOku.sample(ters(u)).level(0).a).sub(suya(d)), 0);
  const aynada = aynali ? katman(Aw, Ah, (u) => {
    const d = ayna.goz.bakis(GENIS, u).toVar(), asagi = d.z.lessThan(-2e-3), o_ = ayna.goz.yer.add(d.mul(select(asagi, suya(d), float(1)))), k_ = vec3(o_.x, o_.y, ayna.duzlem).toVar();
    return { koken: k_, yon: vec3(d.x, d.y, d.z.negate()), son: select(asagi.and(o_.y.lessThan(40)), aynadaSon(d, u), float(0)) };
  }, aynanin, () => ayna.goz.bakis(GENIS), (d, t) => aynadaOn.nerede(ayna.goz.yer.add(d.mul(suya(d).add(t))).sub(aynadaOn.yer), GENIS)) : null;
  const GECE = sahne.gece_renk as [number, number, number], gece = tekil(new Vector3(...GECE));
  const aynaCiz = aynada && tam(() => {
    const d = ayna.goz.bakis(GENIS), s = aynada.oku.sample(screenUV).level(0).toVar(), L = aynaHamOku.sample(ters(screenUV)).level(0).toVar();
    If(L.a.greaterThan(Math.log2(UZAK) - 0.01), () => { L.xyz.assign(gokte(vec3(d.xy, abs(d.z))).mul(1.7).mul(isik.gece)); });  // ripples find the brightest of the sky (kiyi.py)
    const isikta = L.xyz.mul(s.a).add(fener.renk.mul(aynada.oku2.sample(screenUV).level(0).r)).add(isik.renk.mul(s.r)).add(vec3(...GECE).mul(s.g).mul(isik.gece));
    return vec4(select(d.z.lessThan(-2e-3), isikta, vec3(0)), min(s.b, log2(max(aynadaSon(d), 0.01))));
  });

  // ---- all of it together, in the light of the scene
  const OTESI = 5;  // beyond 32 metres, as a power of two, the wall of fog is over and only thin haze comes on: two trees of the wood behind it have nearly the same before them, however far apart they stand
  const isikCiz = tam(() => {
    const u = screenUV.toVar(), d = sis.bakis().toVar(), L = hamOku.sample(u).level(0).xyz.toVar(), uz = uzaklik(u, d).toVar(), lg = log2(max(uz, 0.01)).toVar();
    If(hamOku.sample(u).level(0).a.greaterThan(Math.log2(UZAK) - 0.01), () => { L.addAssign(gokte(d).mul(isik.gece)); });  // nothing stands there; what light there is comes from a pane of glass before the sky
    // the fog before it: from those of the four coarse points round it that looked as far
    const q = u.mul(vec2(Sw, Sh)).sub(0.5), i0 = floor(q).toVar(), f = q.sub(i0).toVar(), top = vec4(0).toVar(), top2 = float(0).toVar(), ag = float(0).toVar();
    for (const dx of [0, 1]) for (const dy of [0, 1]) {
      const uv_ = i0.add(vec2(dx + 0.5, dy + 0.5)).div(vec2(Sw, Sh)), s_ = dogru.oku.sample(uv_).level(0), kenar = abs(min(log2(max(uzaklik(uv_, sis.bakis()), 0.01)), OTESI).sub(min(lg, OTESI)));
      const w = (dx ? f.x : float(1).sub(f.x)).mul(dy ? f.y : float(1).sub(f.y)).add(0.001).mul(exp(kenar.mul(-20)).add(1e-5)).toVar();
      top.addAssign(s_.mul(w)); top2.addAssign(dogru.oku2.sample(uv_).level(0).r.mul(w)); ag.addAssign(w);
    }
    // none of them did: a wire before the wall of fog. A little farther about one has looked at what it belongs to
    If(ag.lessThan(0.04), () => {
      for (const r of [2, 5, 9]) for (let j = 0; j < 8; j++) {
        const a = (j + r * 0.37) * Math.PI / 4, uv_ = clamp(u.add(vec2(r * Math.cos(a), r * Math.sin(a)).div(vec2(Sw, Sh))), 0.001, 0.999).toVar(), kenar = abs(min(log2(max(uzaklik(uv_, sis.bakis()), 0.01)), OTESI).sub(min(lg, OTESI)));
        const w = exp(kenar.mul(-9)).mul(1 / r).toVar();
        top.addAssign(dogru.oku.sample(uv_).level(0).mul(w)); top2.addAssign(dogru.oku2.sample(uv_).level(0).r.mul(w)); ag.addAssign(w);
      }
    });
    const s = top.div(ag).toVar();
    return vec4(L.mul(s.a).add(fener.renk.mul(top2.div(ag))).add(isik.renk.mul(s.r)).add(gece.mul(isik.gece).mul(s.g)), select(s.a.lessThan(0.35), min(s.b, lg), lg));
  });
  const taa = taaKur(isikHedef.texture, B.W, B.H, en, boy, (u, t) => {
    const x = u.x.mul(2).sub(1).mul(sis.aci.x), y = float(1).sub(u.y.mul(2)).mul(sis.aci.y), q = sis.yer.add(normalize(sis.sag.mul(x).add(sis.yukari.mul(y)).sub(sis.arka)).mul(t)).toVar();
    return onceNerede(select(t.lessThan(tasinan.yakin), tasinan.nasil.mul(vec4(q, 1)).xyz, q));
  });
  const film = filmKur(cizer, en, boy, taa.hedef[0]!.texture, p.agx, poz, p.perde);

  let k = 0, taze = 0, sira = 0, yana: [number, number] = [0, 0];  // taze: so many pictures since its sheets were cut
  const DURUS = ['yer', 'sag', 'yukari', 'arka', 'aci'] as const, durus = Object.fromEntries(DURUS.map((a) => [a, new Vector3()])) as Record<(typeof DURUS)[number], Vector3>;
  const aynaAn = { k: 0, taze: 0, sira: 0, evre: 0, isi: false };  // the mirrored picture has a count of its own; evre: what of it is due (aynaSirasi); isi: it took its share of this picture
  /** Where he stands and looks: for the fog, for what is drawn, and for the eye that hangs as deep below the mirror as his is above it. */
  const bak = (g: Bakan): void => {
    for (const a of DURUS) (on[a].value as Vector3).copy(sis[a].value as Vector3);
    sis.yer.value.copy(g.yer); sis.sag.value.copy(g.sag); sis.yukari.value.copy(g.yukari); sis.arka.value.copy(g.arka); sis.aci.value.set(g.ax, g.ay, 0);
    if (k === 0) for (const a of DURUS) (on[a].value as Vector3).copy(sis[a].value as Vector3);
    daginik.value = daginiklik((on.arka.value as Vector3).dot(sis.arka.value as Vector3));
    kamera.matrixWorld.makeBasis(g.sag, g.yukari, g.arka).setPosition(g.yer);
    const z = ayna.duzlem.value as number, t = (v: Vector3, i: number): Vector3 => new Vector3(v.x * i, v.y * i, -v.z * i);
    aynaKamera.matrixWorld.makeBasis(t(g.sag, 1), t(g.yukari, -1), t(g.arka, 1)).setPosition(g.yer.x, g.yer.y, 2 * z - g.yer.z);
    yana = TAALI ? taa.kayma(k) : [0, 0];
    for (const [k_, genis] of [[kamera, 1], [aynaKamera, GENIS]] as const) {
      k_.fov = 2 * Math.atan(g.ay * genis) * 180 / Math.PI; k_.aspect = g.ax / g.ay; k_.updateProjectionMatrix();
      k_.projectionMatrix.elements[8]! += 2 * yana[0] / B.W; k_.projectionMatrix.elements[9]! -= 2 * yana[1] / B.H;
      k_.projectionMatrixInverse.copy(k_.projectionMatrix).invert(); k_.matrixWorldInverse.copy(k_.matrixWorld).invert();
    }
  };
  /** What was written down of a picture is lit, and what shines through is laid over it. */
  const aydinlat = (yazilan: RenderTarget, hedef_: RenderTarget, w: number, h: number, ustune: Scene, kimden: PerspectiveCamera, genis: number): void => {
    yazilan.textures.forEach((t, i) => { sonra.yuzeyler[i].value = t; }); sonra.kay.value.set(2 * yana[0] / B.W, -2 * yana[1] / B.H, w, h);
    kimden.matrixWorld.extractBasis(sonra.bakan.sag.value, sonra.bakan.yukari.value, sonra.bakan.arka.value); sonra.bakan.yer.value.setFromMatrixPosition(kimden.matrixWorld); sonra.bakan.aci.value.copy(sis.aci.value).multiplyScalar(genis);
    cizer.setRenderTarget(hedef_); const { autoClearDepth } = cizer; cizer.autoClearDepth = false; for (const [o_, q] of kendileri) o_.visible = q.visible;
    cizer.render(ustune, kimden); cizer.autoClearDepth = autoClearDepth;
  };
  /** The mirrored picture. It is made in two halves, each with a picture of his own, and then rests for one: what stands there, then the fog before it and the light. Whoever looks into it asks where he stood then (ayna.goz). */
  const aynadaki = (uzakDunya: Scene, aynada_: Secen): void => {
    if (!aynada || !aynaCiz) return;
    const { nesneler, isigi, sonraki } = aynaSirasi(aynaAn.evre, aynaAn.taze === 0, (sis.arka.value as Vector3).dot(ayna.goz.arka.value as Vector3)); aynaAn.isi = nesneler || isigi; aynaAn.evre = sonraki;
    if (nesneler) {
      ayna.var.value = 0; fener.tavan.value = 400; isik.camTavan.value = 0.6;  // whatever is dull mirrors the mean of this whole picture, and the flame shines on it as a lamp already
      aynada_(aynaKamera, B.Ah); aynadanKes(aynaKamera, (ayna.duzlem.value as number) - 0.004);
      cizer.setRenderTarget(aynaUc ?? aynaHamlar[0]); cizer.render(uzakDunya, aynaKamera); if (aynaUc) aydinlat(aynaUc, aynaHamlar[0], B.Aw, B.Ah, ustuneler[1], aynaKamera, GENIS);
      for (const a of DURUS) durus[a].copy(sis[a].value as Vector3);
      ayna.var.value = 1; fener.tavan.value = 6e4; isik.camTavan.value = 6e4;
    }
    if (isigi) {
      aynaHamlar.reverse(); ayna.ham.value = aynaHamOku.value = aynaHamlar[1].texture;
      for (const a of DURUS) { (aynadaOn[a].value as Vector3).copy(aynaAn.k ? ayna.goz[a].value as Vector3 : durus[a]); (ayna.goz[a].value as Vector3).copy(durus[a]); }
      aynanin.pay.value = Math.max(ALFA * AYNA_EVRE * 0.7, 1 / (aynaAn.taze + 1)); aynanin.sirada.value = aynaAn.k % 2;
      aynada.ciz(aynaAn.sira); cizer.setRenderTarget(aynaHedef); aynaCiz.render(cizer);
      aynaAn.sira = 1 - aynaAn.sira; aynaAn.k++; aynaAn.taze++;
    }
  };
  /** One picture, after `bak`: `aynada_` and `gozde` choose what of each world is drawn for its eye. */
  const ciz = (dunya: Scene, uzakDunya: Scene, aynada_: Secen, gozde: Secen): void => {
    asil.pay.value = Math.max(ALFA, 1 / (taze + 1)); asil.sirada.value = k % 2;
    // the first thing the card gets is the long one: while it draws what he sees, the script gathers what the lake mirrors
    const once = aynaAn.taze === 0; if (once) aynadaki(uzakDunya, aynada_);
    gozde(kamera, B.H);
    cizer.setRenderTarget(ham); cizer.render(dunya, kamera);
    if (!once) aynadaki(uzakDunya, aynada_);
    if (sonra) aydinlat(ham, aydin, B.W, B.H, ustuneler[0], kamera, 1);
    dogru.ciz(sira);
    cizer.setRenderTarget(isikHedef); isikCiz.render(cizer);
    film(k, taa.ciz(cizer, k, yana, 2 ** (poz.value as number) * 2), sis, aynaAn.isi, taze === 0);
    sira = 1 - sira; k++; taze++;
  };
  /** Finer or coarser from the next picture on. What the last ones have seen of the fog is let go; the smoothed picture itself is as large as the window and goes on, so nobody sees it change. */
  const olcekle = (olcek: number): void => {
    B = boylar(olcek); taze = aynaAn.taze = 0;
    for (const [u, v] of [[W, B.W], [H, B.H], [Sw, B.Sw], [Sh, B.Sh], [Aw, B.Aw], [Ah, B.Ah]] as const) u.value = v;
    ham.setSize(B.W, B.H); if (sonra) aydin.setSize(B.W, B.H); isikHedef.setSize(B.W, B.H); aynaUc?.setSize(B.Aw, B.Ah); for (const h of aynaHamlar) h.setSize(B.Aw, B.Ah); aynaHedef.setSize(B.Aw, B.Ah); taa.olcekle(B.W, B.H); aynaya();
    for (const kes of kesilir) kes(); boyunca();
  };
  return { olculer: o, olcekle, bak, ciz, kacinci: (): number => k, /** Whether its sheets hold a picture by now. */ dolu: (): boolean => taze > 0, /** What was seen before is forgotten. */ unut: (): void => { taze = aynaAn.taze = 0; }, hedef: (ad: string): RenderTarget => ({ ham: aydin, isik: isikHedef, ayna: aynaHedef, sis: dogru.hedef[1 - sira]! })[ad] ?? aydin };
}

export type Cizim = ReturnType<typeof kur> & { birak: () => void };
export function cizimKur(cizer: WebGPURenderer, o: Olculer, p: Parcalar): Cizim { const [c, birak] = topla(() => kur(cizer, o, p)); return { ...c, birak }; }
