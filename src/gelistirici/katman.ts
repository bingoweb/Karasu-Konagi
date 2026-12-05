// Development overlay: frame time, triangles, draw calls and the places drawn. Loaded only under
// `import.meta.env.DEV`; the production build leaves this module out entirely.
import type { WebGPURenderer } from 'three/webgpu';

export const KATMAN_IMI = 'karasu-gelistirici-katmani';

export function gelistiriciKatmani(renderer: WebGPURenderer, mekan: () => string, toplam: number): (dt: number, gorunen: number) => void {
  const kutu = document.createElement('pre');
  kutu.id = KATMAN_IMI;
  kutu.style.cssText = 'position:fixed;top:8px;right:8px;z-index:50;margin:0;padding:6px 8px;font:12px/1.35 ui-monospace,Consolas,monospace;color:#d9d2c5;background:#000a;border-radius:4px;pointer-events:none;white-space:pre';
  document.body.append(kutu);
  let sure = 0, kareler = 0, enUzun = 0;
  return (dt, gorunen) => {
    sure += dt; kareler++; enUzun = Math.max(enUzun, dt);
    if (sure < 0.5) return;
    const r = renderer.info.render;
    kutu.textContent = [
      `kare  ${((sure / kareler) * 1000).toFixed(1)} ms  (en uzun ${(enUzun * 1000).toFixed(1)})`,
      `üçgen ${r.triangles.toLocaleString('tr-TR')}`,
      `çağrı ${r.calls}`,
      `mekân ${mekan() || '—'}  görünen ${gorunen}/${toplam}`,
      `arka uç ${(renderer.backend as { isWebGPUBackend?: boolean }).isWebGPUBackend ? 'WebGPU' : 'WebGL2'}`,
    ].join('\n');
    sure = 0; kareler = 0; enUzun = 0;
  };
}
