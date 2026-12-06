// The pure parts of the frame loop: how long a frame lasted and how it is cut into steps.

/** A frame never counts for more than this many seconds, so a stalled tab does not leap. */
export const DT_TAVANI = 0.1;
/** The walk advances in steps of at most this many seconds. */
export const ALT_ADIM_SURESI = 1 / 60;

/** Seconds between two frame timestamps (milliseconds), capped at `DT_TAVANI`. */
export function kareSuresi(simdi: number, onceki: number): number {
  return Math.min(DT_TAVANI, (simdi - onceki) / 1000);
}

/** How many equal steps a frame of `dt` seconds is cut into; each step, `dt / count`, is at most `ALT_ADIM_SURESI`. */
export function altAdimSayisi(dt: number): number {
  return Math.max(1, Math.ceil(dt / ALT_ADIM_SURESI));
}
