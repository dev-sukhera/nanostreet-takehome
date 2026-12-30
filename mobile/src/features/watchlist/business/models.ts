export type Watchlist = {
  id: number;
  name: string;
};

export type AssetType = 'stock' | 'crypto';

export type PricePoint = {
  value: number;
  /** The exchange's trading day for stocks, the UTC day for crypto: `2026-12-30`. */
  date: string;
  /** Null when only the day is known. */
  time: string | null;
};

/** `null` always means "we do not know". It is never replaced by 0. */
export type WatchlistItem = {
  id: number;
  assetId: string;
  assetType: AssetType;
  symbol: string;
  name: string;
  currency: string | null;
  latest: PricePoint | null;
  previous: PricePoint | null;
  /** Exactly what the backend sent. The app never calculates it. */
  changePercent: number | null;
  /** Why something is missing, in words for the user. */
  problem: string | null;
};

export type WatchlistDetail = {
  id: number;
  name: string;
  /** In the saved order. */
  items: WatchlistItem[];
};

export type SearchResult = {
  assetId: string;
  assetType: AssetType;
  symbol: string;
  name: string;
  /** Tells similar results apart: the exchange, or the coin's id and rank. */
  detail: string;
};

export type SearchOutcome = {
  results: SearchResult[];
  /** Why results may be missing. Only when empty is "no results" a real answer. */
  problems: string[];
};
