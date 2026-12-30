import type { components } from '../../../data/api/generated/schema';
import { request } from '../../../infrastructure/http/httpClient';

type Schemas = components['schemas'];
export type WatchlistListDto = Schemas['WatchlistListResponse'];
export type WatchlistSummaryDto = Schemas['WatchlistSummary'];
export type WatchlistDetailDto = Schemas['WatchlistDetail'];

export const watchlistApi = {
  list: (signal?: AbortSignal) => request<WatchlistListDto>('/watchlists', { signal }),

  create: (name: string) => {
    const body: Schemas['CreateWatchlistRequest'] = { name };
    return request<WatchlistSummaryDto>('/watchlists', { method: 'POST', body });
  },

  remove: (watchlistId: number) =>
    request<void>(`/watchlists/${watchlistId}`, { method: 'DELETE' }),

  detail: (watchlistId: number, signal?: AbortSignal) =>
    request<WatchlistDetailDto>(`/watchlists/${watchlistId}`, { signal }),
};
