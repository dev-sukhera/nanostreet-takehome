import type { WatchlistDetailDto } from '../features/watchlist/service/watchlistApi';

type ItemDto = WatchlistDetailDto['items'][number];

export const ethereum: ItemDto = {
  id: 11,
  asset_id: 'crypto:ethereum',
  asset_type: 'crypto',
  symbol: 'ETH',
  name: 'Ethereum',
  exchange: null,
  status: 'ok',
  latest: { value: 1584.14, date: '2026-12-30', time: '2026-12-30T14:34:52Z' },
  previous: { value: 1556.87, date: '2026-12-29', time: '2026-12-29T14:34:52Z' },
  // Deliberately not what the two prices give, to prove the app does not recalculate.
  change_percent: 7.77,
  change_basis: '24h',
  currency: 'USD',
  problem: null,
};

export const apple: ItemDto = {
  id: 12,
  asset_id: 'stock:AAPL',
  asset_type: 'stock',
  symbol: 'AAPL',
  name: 'Apple Inc.',
  exchange: 'NASDAQ',
  status: 'unavailable',
  latest: null,
  previous: null,
  change_percent: null,
  change_basis: 'previous_close',
  currency: null,
  problem: { reason: 'timeout', message: 'Yahoo Finance took too long to respond.' },
};

export const newListing: ItemDto = {
  ...apple,
  id: 13,
  asset_id: 'stock:NEWCO',
  symbol: 'NEWCO',
  name: 'New Company',
  status: 'partial',
  latest: { value: 42, date: '2026-12-30', time: null },
  currency: 'USD',
  problem: { reason: 'no_data', message: 'There is no earlier price to compare with.' },
};

/** What the backend sends when Yahoo is failing for one stock. */
export const partialWatchlist: WatchlistDetailDto = {
  id: 1,
  name: 'Mixed',
  items: [apple, ethereum, newListing],
};
