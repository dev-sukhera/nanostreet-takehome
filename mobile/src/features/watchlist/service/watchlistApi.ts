import type { components } from '../../../data/api/generated/schema';
import { request } from '../../../infrastructure/http/httpClient';

type Schemas = components['schemas'];
export type WatchlistListDto = Schemas['WatchlistListResponse'];
export type WatchlistSummaryDto = Schemas['WatchlistSummary'];
export type WatchlistDetailDto = Schemas['WatchlistDetail'];
export type SearchResponseDto = Schemas['SearchResponse'];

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

  addItem: (watchlistId: number, assetId: string) => {
    const body: Schemas['AddItemRequest'] = { asset_id: assetId };
    return request<Schemas['WatchlistItem']>(`/watchlists/${watchlistId}/items`, {
      method: 'POST',
      body,
    });
  },

  removeItem: (watchlistId: number, itemId: number) =>
    request<void>(`/watchlists/${watchlistId}/items/${itemId}`, { method: 'DELETE' }),

  reorder: (watchlistId: number, itemIds: number[]) => {
    const body: Schemas['ReorderRequest'] = { item_ids: itemIds };
    return request<void>(`/watchlists/${watchlistId}/order`, { method: 'PUT', body });
  },

  search: (query: string, signal?: AbortSignal) =>
    request<SearchResponseDto>(`/search?q=${encodeURIComponent(query)}`, { signal }),
};
