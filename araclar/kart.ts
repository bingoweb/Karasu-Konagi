// A developer's page: takes the pictures of the road's plants from eight sides, in the game's own engine and out of the game's own meshes (araclar/orman/kart_cek.ts asks for them and files them).
import { BufferAttribute, BufferGeometry, DoubleSide, Mesh, NodeMaterial, OrthographicCamera, RenderTarget, Scene, Vector3 } from 'three/webgpu';
import { cizerKur } from '../src/goruntu/cizer.ts';
import { Discard, Fn, If, abs, attribute, clamp, dot, float, floor, normalize, select, texture, uniform, varying, vec2, vec3, vec4 } from '../src/goruntu/tsl.ts';
import { ikili, json } from '../src/kiyi/kok.ts';
import { hamResim } from '../src/kiyi/resim.ts';

interface Duzey { yer: number; nokta: number; ucgen: number; kisa: boolean }
interface Kayit { kose: [number, number, number]; boy: [number, number, number]; duzeyler: Duzey[] }
const KAT = 4, YOL = import.meta.env.VITE_ORMAN as string;
const cizer = await cizerKur(document.querySelector<HTMLCanvasElement>('#tuval')!, false), dizin = await json<Record<string, Kayit>>(`${YOL}esya.json`);

/** One kind from every side: its measures, and both sheets of each side one under another. `aile` names the photographs its leaves are cut from (`levha` points broad); without one its uv holds the noise of its rust and how open it stands. */
async function cek(ad: string, en: number, boy: number, yan: number, aile?: string, levha = 2048): Promise<{ r: number; z0: number; z1: number; a: Uint8Array; b: Uint8Array }> {
  const k = dizin[ad]!, d = k.duzeyler[0]!, ham = await ikili(`${YOL}e_${ad}.bin`), g = new BufferGeometry(), yer = new Uint16Array(ham, d.yer, d.nokta * 6), dort = new Uint16Array(d.nokta * 4), iki = new Uint16Array(d.nokta * 2);
  let r = 0, z0 = 9, z1 = -9;
  for (let i = 0; i < d.nokta; i++) {
    dort.set(yer.subarray(6 * i, 6 * i + 4), 4 * i); iki.set(yer.subarray(6 * i + 4, 6 * i + 6), 2 * i);
    const [x, y, z] = [0, 1, 2].map((j) => k.kose[j]! + yer[6 * i + j]! / 65535 * k.boy[j]!) as [number, number, number];
    r = Math.max(r, Math.hypot(x, y)); z0 = Math.min(z0, z); z1 = Math.max(z1, z);
  }
  r *= 1.01; z0 -= 0.01; z1 += 0.01;
  g.setAttribute('position', new BufferAttribute(dort, 4, true)); g.setAttribute('uv', new BufferAttribute(iki, 2, true));
  const at = d.yer + d.nokta * 12; g.setIndex(new BufferAttribute(d.kisa ? new Uint16Array(ham.slice(at, at + d.ucgen * 6)) : new Uint32Array(ham.slice(at, at + d.ucgen * 12)), 1));
  const y = attribute('position', 'vec4') as any, p = y.xyz.mul(vec3(...k.boy)).add(vec3(...k.kose)), uv = varying(attribute('uv', 'vec2') as any), foto = aile ? texture(await hamResim(`${YOL}dal_${aile}.bin`, levha, levha, 1, false)) : null;
  const one = uniform(new Vector3()), sag = uniform(new Vector3()), hangi = uniform(0), m = new NodeMaterial();
  m.fog = false; m.lights = false; m.side = DoubleSide; m.positionNode = p;
  m.fragmentNode = Fn(() => {
    const c = foto ? foto.sample(uv).toVar() : vec4(uv.x, uv.y, 0, 1);
    if (foto) If(c.a.lessThan(0.5), () => { Discard(); });
    const w = y.w.mul(65535), hi = floor(w.div(256)), e = vec2(w.sub(hi.mul(256)), hi).div(255).mul(2).sub(1), z = float(1).sub(abs(e.x)).sub(abs(e.y)), t = clamp(z.negate(), 0, 1);
    const n = normalize(varying(vec3(e.x.sub(select(e.x.greaterThanEqual(0), t, t.negate())), e.y.sub(select(e.y.greaterThanEqual(0), t, t.negate())), z))).toVar(), b = n.mul(select(dot(n, one).lessThan(0), float(-1), float(1)));
    return select(hangi.lessThan(0.5), vec4(c.xyz, 1), vec4(dot(b, sag).mul(0.5).add(0.5), b.z.mul(0.5).add(0.5), dot(varying(p), one).div(r).mul(0.5).add(0.5), 1));
  })();
  const sahne = new Scene(), ag = new Mesh(g, m), W = en * KAT, H = boy * KAT, hedef = new RenderTarget(W, H), cam = new OrthographicCamera(-r, r, (z1 - z0) / 2, -(z1 - z0) / 2, 0.1, 40), cikan = [new Uint8Array(en * boy * 4 * yan), new Uint8Array(en * boy * 4 * yan)] as const;
  ag.frustumCulled = false; sahne.add(ag); cam.up.set(0, 0, 1); cizer.setClearColor(0x000000, 0);
  for (let i = 0; i < yan; i++) {
    const f = i * 2 * Math.PI / yan; one.value.set(Math.cos(f), Math.sin(f), 0); sag.value.set(-Math.sin(f), Math.cos(f), 0);
    cam.position.copy(one.value as Vector3).multiplyScalar(20).setZ((z0 + z1) / 2); cam.lookAt(0, 0, (z0 + z1) / 2); cam.updateMatrixWorld();
    for (const s of [0, 1] as const) {
      hangi.value = s; cizer.setRenderTarget(hedef); cizer.clear(); cizer.render(sahne, cam);
      const px = await cizer.readRenderTargetPixelsAsync(hedef, 0, 0, W, H) as Uint8Array, satir = px.length / H, o = cikan[s];
      for (let v = 0; v < boy; v++) for (let u = 0; u < en; u++) {
        const top = [0, 0, 0]; let n = 0;
        for (let q = 0; q < KAT; q++) for (let t = 0; t < KAT; t++) { const j = (v * KAT + q) * satir + (u * KAT + t) * 4; if (px[j + 3]! > 127) { n++; for (let c = 0; c < 3; c++) top[c]! += aile && !s ? (px[j + c]! / 255) ** 2.2 : px[j + c]! / 255; } }
        const j = ((i * boy + v) * en + u) * 4; for (let c = 0; c < 3; c++) o[j + c] = Math.round(255 * (n ? (aile && !s ? (top[c]! / n) ** (1 / 2.2) : top[c]! / n) : 0)); o[j + 3] = Math.round(255 * n / KAT ** 2);
      }
    }
  }
  cizer.setRenderTarget(null); hedef.dispose(); g.dispose(); m.dispose();
  return { r, z0, z1, a: cikan[0], b: cikan[1] };
}
const yazi = (v: Uint8Array): string => { let s = ''; for (let i = 0; i < v.length; i += 32768) s += String.fromCharCode(...v.subarray(i, i + 32768)); return btoa(s); };
(window as unknown as Record<string, unknown>).cek = async (...x: Parameters<typeof cek>) => { const c = await cek(...x); return { ...c, a: yazi(c.a), b: yazi(c.b) }; };
