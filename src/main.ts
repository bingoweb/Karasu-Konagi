import planVerisi from '../plan/konak.json' with { type: 'json' };
import { tr } from './metin/tr.ts';
import { oyunuBaslat } from './oyun.ts';
import { planOku } from './yuru/plan.ts';
import './style.css';

const canvas = document.querySelector<HTMLCanvasElement>('#scene');
if (!canvas) throw new Error('Scene canvas missing');

document.title = tr.title;
const cameraName = new URLSearchParams(globalThis.location.search).get('camera') ?? 'opening';
await oyunuBaslat(planOku(planVerisi), canvas, cameraName);
