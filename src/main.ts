import { PerspectiveCamera, Scene, WebGLRenderer } from 'three';
import { tr } from './metin/tr.ts';
import './style.css';

const canvas = document.querySelector<HTMLCanvasElement>('#scene');
const title = document.querySelector<HTMLHeadingElement>('#title');
if (!canvas || !title) throw new Error('Opening markup missing');

const cameraName = new URLSearchParams(globalThis.location.search).get('camera') ?? 'opening';
if (cameraName !== 'opening') throw new Error(`Unknown camera: ${cameraName}`);

document.title = tr.title;
title.textContent = tr.title;
const renderer = new WebGLRenderer({ canvas, antialias: true });
const scene = new Scene();
const camera = new PerspectiveCamera(60, 1, 0.05, 200);
renderer.setClearColor(0x000000, 1);

function resize(): void {
  const width = Math.max(1, window.innerWidth);
  const height = Math.max(1, window.innerHeight);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.setSize(width, height, false);
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
  renderer.render(scene, camera);
}

resize();
window.addEventListener('resize', resize);
document.documentElement.dataset.camera = cameraName;
document.documentElement.dataset.sceneReady = 'true';
