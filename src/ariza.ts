// The failure screen: whatever goes wrong while the konak opens or runs, the visitor sees why and
// can reload; the page never stays on the loading line.
import { tr } from './metin/tr.ts';

/** Everything the visitor could still press while the failure screen is up. */
const ETKILESIM_KATMANLARI = ['.arayuz', '#karasu-gelistirici-katmani'];

/**
 * Replaces the loading line with an alert and a reload button, switches the live interface off
 * (hidden and inert, so no menu or key reaches it), marks the scene not ready and logs the cause.
 */
export function arizaGoster(ileti: string, neden: unknown): void {
  console.error(neden);
  document.querySelector('.yukleniyor')?.remove();
  document.documentElement.dataset.sceneReady = 'false';
  for (const secici of ETKILESIM_KATMANLARI) {
    const katman = document.querySelector<HTMLElement>(secici);
    if (katman) Object.assign(katman, { hidden: true, inert: true });
  }
  // The first message is the cause; a later one (a lost device after a failed start) adds nothing.
  if (document.querySelector('.ariza')) return;
  const ariza = Object.assign(document.createElement('p'), { className: 'ariza', textContent: ileti });
  ariza.setAttribute('role', 'alert');
  const yenile = Object.assign(document.createElement('button'), { type: 'button', className: 'metin-dugme', textContent: tr.reload });
  yenile.addEventListener('click', () => { location.reload(); });
  ariza.append(yenile);
  document.body.append(ariza);
  yenile.focus();
}
