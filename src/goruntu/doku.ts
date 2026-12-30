// Pictures packed by the card itself, a quarter of their size and with all their coarser levels: a scan of a thousand points a side takes five megabytes as it comes, one and a third packed, and is read faster.
import { ExternalTexture, LinearFilter, LinearMipmapLinearFilter, NoColorSpace, SRGBColorSpace, type Texture, type WebGPURenderer } from 'three/webgpu';

/** One sheet: a picture or its bare bytes (red, green, blue, fourth), its first row the one at v = 0; the picture whose red becomes its fourth channel; and where in both it begins. */
export interface Kat { resim: ImageBitmap | Uint8Array<ArrayBuffer>; dorduncu?: ImageBitmap; bas?: readonly [number, number] }

const SATIR = 16;  // blocks: a row of a copied buffer is a multiple of 256 bytes

/** How many levels a picture has, down to a single point. */
export const duzeySayisi = (en: number, boy: number): number => Math.floor(Math.log2(Math.max(en, boy))) + 1;

/** Where in one buffer the blocks of each level lie: their first block, how many stand in a row and how many rows there are. */
export function bloklar(en: number, boy: number): { en: number; boy: number; yer: number; satir: number; sutun: number }[] {
  let yer = 0;
  return Array.from({ length: duzeySayisi(en, boy) }, (_, i) => {
    const w = Math.max(en >> i, 1), h = Math.max(boy >> i, 1), satir = Math.ceil(Math.ceil(w / 4) / SATIR) * SATIR, sutun = Math.ceil(h / 4), d = { en: w, boy: h, yer, satir, sutun };
    yer += satir * sutun;
    return d;
  });
}

// each coarser level is the mean of four points, colours by their light and not by their number; where a leaf is cut out, what is not there does not colour what is
const INCELT = /* wgsl */`
@group(0) @binding(0) var ust: texture_2d<f32>;
@group(0) @binding(1) var alt: texture_storage_2d<rgba8unorm, write>;
override RENK: bool = false;
fn ac(c: vec3f) -> vec3f { return select(pow((c + 0.055) / 1.055, vec3f(2.4)), c / 12.92, c <= vec3f(0.04045)); }
fn kapa(c: vec3f) -> vec3f { return select(1.055 * pow(c, vec3f(1.0 / 2.4)) - 0.055, c * 12.92, c <= vec3f(0.0031308)); }
@compute @workgroup_size(8, 8) fn incelt(@builtin(global_invocation_id) g: vec3u) {
  let n = textureDimensions(alt);
  if (any(g.xy >= n)) { return; }
  let son = vec2i(textureDimensions(ust)) - 1;
  var t = vec4f(0.0); var duz = vec3f(0.0);
  for (var i = 0; i < 4; i++) {
    var c = textureLoad(ust, min(vec2i(g.xy) * 2 + vec2i(i & 1, i >> 1), son), 0);
    if (RENK) { c = vec4f(ac(c.rgb), c.a); duz += c.rgb; t += vec4f(c.rgb * c.a, c.a); } else { t += c; }
  }
  if (RENK) { t = vec4f(kapa(select(duz * 0.25, t.rgb / max(t.a, 1e-4), t.a > 0.02)), t.a * 0.25); } else { t *= 0.25; }
  textureStore(alt, g.xy, t);
}`;

const DORDUNCU = /* wgsl */`
@group(0) @binding(0) var bir: texture_2d<f32>;
@group(0) @binding(1) var iki: texture_2d<f32>;
@group(0) @binding(2) var son: texture_storage_2d<rgba8unorm, write>;
@compute @workgroup_size(8, 8) fn kat(@builtin(global_invocation_id) g: vec3u) {
  if (any(g.xy >= textureDimensions(son))) { return; }
  textureStore(son, g.xy, vec4f(textureLoad(bir, g.xy, 0).rgb, textureLoad(iki, g.xy, 0).r));
}`;

// BC7, sixth mode: every four by four points become two colours of eight bits a channel and sixteen steps between them. The line on which the colours lie best is found first, then its ends by least squares.
const PAKETLE = /* wgsl */`
struct Olcu { yer: u32, satir: u32 }
@group(0) @binding(0) var resim: texture_2d<f32>;
@group(0) @binding(1) var<storage, read_write> blok: array<vec4u>;
@group(0) @binding(2) var<uniform> olcu: Olcu;
fn uc(e: vec4f, dolu: bool) -> vec4u {
  let a = clamp(round((e * 255.0) * 0.5), vec4f(0.0), vec4f(127.0)); let b = clamp(round((e * 255.0 - 1.0) * 0.5), vec4f(0.0), vec4f(127.0));
  let ha = a * 2.0 - e * 255.0; let hb = b * 2.0 + 1.0 - e * 255.0;
  return select(vec4u(a) * 2u, vec4u(b) * 2u + 1u, dolu || dot(hb, hb) < dot(ha, ha));
}
@compute @workgroup_size(8, 8) fn paketle(@builtin(global_invocation_id) g: vec3u) {
  let n = vec2i(textureDimensions(resim));
  if (any(vec2i(g.xy) * 4 >= n)) { return; }
  var p: array<vec4f, 16>; var orta = vec4f(0.0); var az = vec4f(1.0); var cok = vec4f(0.0);
  for (var i = 0; i < 16; i++) { p[i] = textureLoad(resim, min(vec2i(g.xy) * 4 + vec2i(i & 3, i >> 2), n - 1), 0); orta += p[i]; az = min(az, p[i]); cok = max(cok, p[i]); }
  orta /= 16.0;
  let dolu = az.a > 0.999;
  var k0 = vec4f(0.0); var k1 = vec4f(0.0); var k2 = vec4f(0.0); var k3 = vec4f(0.0);
  for (var i = 0; i < 16; i++) { let d = p[i] - orta; k0 += d * d.x; k1 += d * d.y; k2 += d * d.z; k3 += d * d.w; }
  // the row of the channel that changes most is a good first guess: its signs are right
  let s = vec4f(k0.x, k1.y, k2.z, k3.w); var yon = k0; var en = s.x;
  if (s.y > en) { yon = k1; en = s.y; } if (s.z > en) { yon = k2; en = s.z; } if (s.w > en) { yon = k3; en = s.w; }
  if (en < 1e-7) { yon = vec4f(0.5); }
  yon = normalize(yon);
  for (var j = 0; j < 4; j++) { let y = k0 * yon.x + k1 * yon.y + k2 * yon.z + k3 * yon.w; let l = length(y); if (l > 1e-9) { yon = y / l; } }
  var a = 1e9; var b = -1e9;
  for (var i = 0; i < 16; i++) { let t = dot(p[i] - orta, yon); a = min(a, t); b = max(b, t); }
  var e0 = clamp(orta + yon * a, vec4f(0.0), vec4f(1.0)); var e1 = clamp(orta + yon * b, vec4f(0.0), vec4f(1.0));
  if (b - a > 1e-3) {
    var aa = 0.0; var ab = 0.0; var bb = 0.0; var x = vec4f(0.0); var y = vec4f(0.0);
    for (var i = 0; i < 16; i++) { let w = round(clamp((dot(p[i] - orta, yon) - a) / (b - a), 0.0, 1.0) * 15.0) / 15.0; let v = 1.0 - w; aa += v * v; ab += v * w; bb += w * w; x += p[i] * v; y += p[i] * w; }
    let det = aa * bb - ab * ab;
    if (det > 1e-4) { e0 = clamp((x * bb - y * ab) / det, vec4f(0.0), vec4f(1.0)); e1 = clamp((y * aa - x * ab) / det, vec4f(0.0), vec4f(1.0)); }
  }
  var q0 = uc(e0, dolu); var q1 = uc(e1, dolu);
  let u0 = vec4f(q0) / 255.0; let d = vec4f(q1) / 255.0 - u0; let dd = max(dot(d, d), 1e-9);
  var adim: array<u32, 16>;
  for (var i = 0; i < 16; i++) { adim[i] = u32(round(clamp(dot(p[i] - u0, d) / dd, 0.0, 1.0) * 15.0)); }
  if (adim[0] > 7u) { let t = q0; q0 = q1; q1 = t; for (var i = 0; i < 16; i++) { adim[i] = 15u - adim[i]; } }  // the first step has only three bits
  let r = q0 >> vec4u(1u); let z = q1 >> vec4u(1u);
  var c = (q1.x & 1u) | (adim[0] << 1u); var f = 0u;
  for (var i = 1u; i < 8u; i++) { c |= adim[i] << (4u * i); }
  for (var i = 0u; i < 8u; i++) { f |= adim[i + 8u] << (4u * i); }
  blok[olcu.yer + g.y * olcu.satir + g.x] = vec4u(64u | (r.x << 7u) | (z.x << 14u) | (r.y << 21u) | (z.y << 28u), (z.y >> 4u) | (r.z << 3u) | (z.z << 10u) | (r.w << 17u) | (z.w << 24u) | ((q0.x & 1u) << 31u), c, f);
}`;

// WebGPU's own flags; the browser has them under these names as well, but their types do not come with three
const KULLANIM = { doku: { COPY_SRC: 1, COPY_DST: 2, TEXTURE_BINDING: 4, STORAGE_BINDING: 8, RENDER_ATTACHMENT: 16 }, blok: { COPY_SRC: 4, COPY_DST: 8, UNIFORM: 64, STORAGE: 128 } } as const;

interface Kart { cihaz: GPUDevice; paketler: boolean; incelt: [GPUComputePipeline, GPUComputePipeline]; dorduncu: GPUComputePipeline; paketle: GPUComputePipeline }
let kart: Kart | null = null;

/** Which card the pictures are for; to be said once, before the first is asked for. */
export function dokuKarti(cizer: WebGPURenderer): void {
  const cihaz = (cizer.backend as unknown as { device: GPUDevice }).device, paketler = cihaz.features.has('texture-compression-bc');
  const yap = (code: string, constants?: Record<string, number>): GPUComputePipeline => cihaz.createComputePipeline({ layout: 'auto', compute: { module: cihaz.createShaderModule({ code }), ...(constants && { constants }) } });
  kart = { cihaz, paketler, incelt: [yap(INCELT, { RENK: 0 }), yap(INCELT, { RENK: 1 })], dorduncu: yap(DORDUNCU), paketle: yap(PAKETLE) };
}

/** Lays pictures of one size on the card as one texture, with all their coarser levels, packed where the card can read that; `tam`: not packed, for heights that decide where water stands. */
export function dokuYap(en: number, boy: number, katlar: readonly Kat[], renk: boolean, dizi = katlar.length > 1, tam = false): Texture {
  if (!kart) throw new Error('dokuKarti() first');
  const { cihaz } = kart, paketler = kart.paketler && !tam && en % 4 === 0 && boy % 4 === 0, duzey = duzeySayisi(en, boy), U = KULLANIM.doku, B = KULLANIM.blok, yerler = bloklar(en, boy), toplam = yerler.reduce((t, d) => t + d.satir * d.sutun, 0);
  const sonuc = cihaz.createTexture({ size: [en, boy, katlar.length], mipLevelCount: duzey, format: `${paketler ? 'bc7-rgba-unorm' : 'rgba8unorm'}${renk ? '-srgb' : ''}`, usage: U.TEXTURE_BINDING | U.COPY_DST });
  const ara = cihaz.createTexture({ size: [en, boy], mipLevelCount: duzey, format: 'rgba8unorm', usage: U.TEXTURE_BINDING | U.STORAGE_BINDING | U.COPY_DST | U.COPY_SRC | U.RENDER_ATTACHMENT });
  const duz = (t: GPUTexture, i: number): GPUTextureView => t.createView({ baseMipLevel: i, mipLevelCount: 1 }), silinecek: (GPUTexture | GPUBuffer)[] = [ara];
  const gec = (k: GPUCommandEncoder, boru: GPUComputePipeline, bag: GPUBindingResource[], x: number, y: number): void => {
    const p = k.beginComputePass();
    p.setPipeline(boru); p.setBindGroup(0, cihaz.createBindGroup({ layout: boru.getBindGroupLayout(0), entries: bag.map((resource, binding) => ({ binding, resource })) }));
    p.dispatchWorkgroups(Math.ceil(x / 8), Math.ceil(y / 8)); p.end();
  };
  // one pair for all the sheets: a hundred and twenty of them would lie on the card at once
  const [uc, tek] = katlar.some((k) => k.dorduncu) ? [0, 1].map(() => cihaz.createTexture({ size: [en, boy], format: 'rgba8unorm', usage: U.TEXTURE_BINDING | U.COPY_DST | U.RENDER_ATTACHMENT })) : [];
  if (uc && tek) silinecek.push(uc, tek);
  // a picture out of which several sheets are cut goes to the card once: the browser sends the whole of it each time, whatever is asked of it
  const sefer = new Map<ImageBitmap, number>(), butun = new Map<ImageBitmap, GPUTexture>();
  for (const { resim, dorduncu } of katlar) for (const r of [resim, dorduncu]) if (r && !(r instanceof Uint8Array)) sefer.set(r, (sefer.get(r) ?? 0) + 1);
  for (const [r, kez] of sefer) {
    if (kez < 2 || Math.max(r.width, r.height) > cihaz.limits.maxTextureDimension2D) continue;
    const t = cihaz.createTexture({ size: [r.width, r.height], format: 'rgba8unorm', usage: U.COPY_SRC | U.COPY_DST | U.RENDER_ATTACHMENT });
    cihaz.queue.copyExternalImageToTexture({ source: r }, { texture: t }, [r.width, r.height]);
    butun.set(r, t); silinecek.push(t);
  }
  let blok: GPUBuffer | null = null, olcu: GPUBuffer | null = null;
  if (paketler) {
    blok = cihaz.createBuffer({ size: toplam * 16, usage: B.STORAGE | B.COPY_SRC });
    olcu = cihaz.createBuffer({ size: 256 * duzey, usage: B.UNIFORM | B.COPY_DST });
    const sayi = new Uint32Array(64 * duzey);
    yerler.forEach((d, i) => { sayi[64 * i] = d.yer; sayi[64 * i + 1] = d.satir; });
    cihaz.queue.writeBuffer(olcu, 0, sayi); silinecek.push(blok, olcu);
  }
  katlar.forEach((kat, z) => {
    const k = cihaz.createCommandEncoder();
    const koy = (t: GPUTexture, r: Kat['resim']): void => {
      const b = r instanceof Uint8Array ? undefined : butun.get(r);
      if (b) k.copyTextureToTexture({ texture: b, origin: [...(kat.bas ?? [0, 0])] }, { texture: t }, [en, boy]);
      else if (r instanceof Uint8Array) cihaz.queue.writeTexture({ texture: t }, r, { bytesPerRow: en * 4, rowsPerImage: boy }, [en, boy]);
      else cihaz.queue.copyExternalImageToTexture({ source: r, origin: [...(kat.bas ?? [0, 0])] }, { texture: t }, [en, boy]);
    };
    if (kat.dorduncu && uc && tek) {
      koy(uc, kat.resim); koy(tek, kat.dorduncu);
      gec(k, kart!.dorduncu, [uc.createView(), tek.createView(), duz(ara, 0)], en, boy);
    } else koy(ara, kat.resim);
    for (let i = 1; i < duzey; i++) gec(k, kart!.incelt[renk ? 1 : 0], [duz(ara, i - 1), duz(ara, i)], yerler[i]!.en, yerler[i]!.boy);
    yerler.forEach((d, i) => {
      if (!blok || !olcu) { k.copyTextureToTexture({ texture: ara, mipLevel: i }, { texture: sonuc, mipLevel: i, origin: [0, 0, z] }, [d.en, d.boy]); return; }
      gec(k, kart!.paketle, [duz(ara, i), { buffer: blok }, { buffer: olcu, offset: 256 * i, size: 16 }], Math.ceil(d.en / 4), d.sutun);
      k.copyBufferToTexture({ buffer: blok, offset: d.yer * 16, bytesPerRow: d.satir * 16, rowsPerImage: d.sutun }, { texture: sonuc, mipLevel: i, origin: [0, 0, z] }, [Math.ceil(d.en / 4) * 4, d.sutun * 4]);
    });
    cihaz.queue.submit([k.finish()]);
  });
  for (const s of silinecek) s.destroy();
  const t = new ExternalTexture(sonuc) as Texture & { isArrayTexture?: boolean };
  t.addEventListener('dispose', () => { sonuc.destroy(); });  // three leaves alone what it has not made
  t.image = { width: en, height: boy, depth: katlar.length }; t.isArrayTexture = dizi; t.generateMipmaps = false; t.flipY = false;
  t.minFilter = LinearMipmapLinearFilter; t.magFilter = LinearFilter; t.colorSpace = renk ? SRGBColorSpace : NoColorSpace;
  return t;
}

const TANE = { rgba8unorm: 4, rgba8snorm: 4, rg8snorm: 2, rg16float: 4, rgba16float: 8 } as const;
/** Bare numbers as a room of points, or as sheets one behind the other, in one go: three sends the whole of them once for every sheet, and that takes half a minute for the shore's air. */
export function hacimYap(veri: ArrayBufferView<ArrayBuffer>, [en, boy, derin]: readonly [number, number, number], format: keyof typeof TANE, dizi = false): Texture {
  if (!kart) throw new Error('dokuKarti() first');
  const t = kart.cihaz.createTexture({ size: [en, boy, derin], dimension: dizi ? '2d' : '3d', format, usage: KULLANIM.doku.TEXTURE_BINDING | KULLANIM.doku.COPY_DST });
  kart.cihaz.queue.writeTexture({ texture: t }, veri, { bytesPerRow: en * TANE[format], rowsPerImage: boy }, [en, boy, derin]);
  const d = new ExternalTexture(t) as Texture & { isArrayTexture?: boolean; isData3DTexture?: boolean };
  d.addEventListener('dispose', () => { t.destroy(); });
  d.image = { width: en, height: boy, depth: derin }; d.isArrayTexture = dizi; d.isData3DTexture = !dizi;
  d.generateMipmaps = false; d.flipY = false; d.minFilter = d.magFilter = LinearFilter; d.colorSpace = NoColorSpace;
  return d;
}
