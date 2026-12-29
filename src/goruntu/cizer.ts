// The drawing board of a place whose light is reckoned in its true strength: three neither maps its tones nor smooths its edges; a picture's fourth number tells how far one sees.
import { Color, LinearSRGBColorSpace, NoToneMapping, WebGPURenderer } from 'three/webgpu';
import { dokuKarti } from './doku.ts';

export const UZAK = 400;  // metres: so far one sees where nothing stands
const DOKU = 32;          // so many pictures one surface may ask at once; every card that can draw this can give them, but only if asked

export async function cizerKur(tuval: HTMLCanvasElement, olc = false): Promise<WebGPURenderer> {
  const cizer = new WebGPURenderer({ canvas: tuval, antialias: false, trackTimestamp: olc, requiredLimits: { maxSampledTexturesPerShaderStage: DOKU } });
  await cizer.init();
  // three falls back to WebGL where there is no WebGPU; the air and the ripples are reckoned by the card itself, and that WebGL cannot do
  if (!(cizer.backend as { isWebGPUBackend?: boolean }).isWebGPUBackend) throw new Error('This browser gives no WebGPU');
  dokuKarti(cizer);
  cizer.outputColorSpace = LinearSRGBColorSpace; cizer.toneMapping = NoToneMapping;
  cizer.setPixelRatio(1); cizer.info.autoReset = false;
  cizer.setClearColor(new Color(0, 0, 0), Math.log2(UZAK));
  return cizer;
}

/** Settles when the card has done all it has been given so far; what it is given after a program had to be made waits for that program. */
export async function kartBitsin(cizer: WebGPURenderer): Promise<void> {
  await (cizer.backend as unknown as { device?: GPUDevice }).device?.queue.onSubmittedWorkDone();
}

interface Arka { get(o: object): { pipeline?: unknown }; createRenderPipeline(nesne: unknown, sozler: Promise<void>[] | null): void; createComputePipeline(boru: object, bag: unknown, sozler: Promise<void>[] | null): void; compute(grup: unknown, dugum: unknown, bag: unknown, boru: object, boy: unknown): void }
/** From now on the card's programs are made side by side and not one after the other, each while everything waits for it; what has none yet is left out of the picture. `bitsin` settles when all that were asked for are there and ends it. */
export function yanYanaDerle(cizer: WebGPURenderer): { bitsin: () => Promise<void> } {
  const arka = cizer.backend as unknown as Arka, sozler: Promise<void>[] = [], { createRenderPipeline: ciz, createComputePipeline: hesapla, compute } = arka;
  arka.createRenderPipeline = (nesne, s) => { ciz.call(arka, nesne, s ?? sozler); };
  arka.createComputePipeline = (boru, bag, s) => { hesapla.call(arka, boru, bag, s ?? sozler); };
  arka.compute = (grup, dugum, bag, boru, boy) => { if (arka.get(boru).pipeline) compute.call(arka, grup, dugum, bag, boru, boy); };
  return { bitsin: async () => {
    while (sozler.length > 0) await Promise.all(sozler.splice(0));
    Object.assign(arka, { createRenderPipeline: ciz, createComputePipeline: hesapla, compute });
  } };
}
