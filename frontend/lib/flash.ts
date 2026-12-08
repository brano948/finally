export const FLASH_HOLD_MS = 100;
export const REDUCED_HOLD_MS = 500;

/** Flash class from the raw numeric change; empty when there is nothing to compare. */
export function flashClass(prev: number | undefined, next: number | undefined): string {
  if (prev === undefined || next === undefined || prev === next) return "";
  return next > prev ? "flash-up" : "flash-down";
}

/** How long a flash class stays applied, longer under reduced motion. */
export function flashHoldMs(reducedMotion: boolean): number {
  return reducedMotion ? REDUCED_HOLD_MS : FLASH_HOLD_MS;
}
