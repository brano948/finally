/** Selection after a ticker is removed: keep it unless it was the removed one, then the first remaining. */
export function nextSelection(
  remaining: string[],
  removed: string,
  current: string | null,
): string | null {
  if (current !== removed) return current;
  return remaining[0] ?? null;
}
