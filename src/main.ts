import { arizaGoster } from './ariza.ts';
import { tr } from './metin/tr.ts';
import './style.css';

const canvas = document.querySelector<HTMLCanvasElement>('#scene');
if (!canvas) throw new Error('Scene canvas missing');

document.title = tr.title;
// The night begins at the lake. The house still stands as a grey model of its plan; a developer walks it by the name of a view (?camera=opening).
const cameraName = new URLSearchParams(globalThis.location.search).get('camera');
// The game, its renderer and its data load after the first screen (index.html already shows the loading line).
// Anything that fails on the way ends on the failure screen, never on the loading line.
try {
  if (cameraName === null) await (await import('./kiyi/oyun.ts')).kiyiyiBaslat(canvas);
  else {
    const [{ default: planVerisi }, { oyunuBaslat }, { planOku }] = await Promise.all([
      import('../plan/konak.json', { with: { type: 'json' } }),
      import('./oyun.ts'),
      import('./yuru/plan.ts'),
    ]);
    await oyunuBaslat(planOku(planVerisi), canvas, cameraName);
  }
} catch (hata) {
  arizaGoster(tr.startFailed, hata);
}
