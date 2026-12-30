import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { HttpError } from '../../../infrastructure/http/httpClient';
import { toWatchlists } from '../data/mappers';
import { watchlistApi } from '../service/watchlistApi';
import { toLoadState } from './loadState';

export const queryKeys = {
  watchlists: ['watchlists'] as const,
  watchlist: (id: number) => ['watchlist', id] as const,
};

export function useWatchlists() {
  const query = useQuery({
    queryKey: queryKeys.watchlists,
    queryFn: async ({ signal }) => toWatchlists(await watchlistApi.list(signal)),
  });
  return {
    state: toLoadState(query, (watchlists) => watchlists.length === 0),
    refresh: query.refetch,
    isRefreshing: query.isFetching,
  };
}

export function useCreateWatchlist() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (name: string) => watchlistApi.create(name),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: queryKeys.watchlists }),
  });
}

export function useDeleteWatchlist() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: number) => {
      try {
        await watchlistApi.remove(id);
      } catch (error) {
        // Another phone deleted it first, which is what the user wanted anyway.
        if (error instanceof HttpError && error.code === 'watchlist_not_found') return;
        throw error;
      }
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: queryKeys.watchlists }),
  });
}
