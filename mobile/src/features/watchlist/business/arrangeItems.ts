import type { WatchlistItem } from './models';

export type SortMode = 'saved' | 'change';

/**
 * Returns a new array, so the saved order is never touched and switching back to it
 * needs no work. Items with no daily change go last, in their saved order: they are
 * unknown, not 0%.
 */
export function arrangeItems(items: WatchlistItem[], mode: SortMode): WatchlistItem[] {
  if (mode === 'saved') return items;
  return [...items].sort((a, b) => {
    if (a.changePercent === null || b.changePercent === null) {
      return Number(a.changePercent === null) - Number(b.changePercent === null);
    }
    return b.changePercent - a.changePercent;
  });
}

/** Moves one item up (-1) or down (+1). At either end nothing changes. */
export function moveItem(
  items: WatchlistItem[],
  itemId: number,
  step: -1 | 1,
): WatchlistItem[] {
  const from = items.findIndex((item) => item.id === itemId);
  const to = from + step;
  if (from === -1 || to < 0 || to >= items.length) return items;
  const moved = [...items];
  [moved[from], moved[to]] = [moved[to], moved[from]];
  return moved;
}

/** Null when nothing is missing. */
export function summarizeProblems(items: WatchlistItem[]): string | null {
  const affected = items.filter((item) => item.problem !== null);
  if (affected.length === 0) return null;
  const reasons = [...new Set(affected.map((item) => item.problem))].join(' ');
  return `Data is missing for ${affected.length} of ${items.length} items. ${reasons}`;
}
