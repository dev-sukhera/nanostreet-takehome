import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { HttpError } from '../../../infrastructure/http/httpClient';
import { toWatchlistDetail } from '../data/mappers';
import { watchlistApi } from '../service/watchlistApi';
import { toLoadState } from './loadState';
import type { WatchlistDetail, WatchlistItem } from './models';
import { queryKeys } from './useWatchlists';

export function useWatchlist(watchlistId: number) {
  const query = useQuery({
    queryKey: queryKeys.watchlist(watchlistId),
    queryFn: async ({ signal }) =>
      toWatchlistDetail(await watchlistApi.detail(watchlistId, signal)),
  });
  return {
    state: toLoadState(query, (watchlist) => watchlist.items.length === 0),
    refresh: query.refetch,
    isRefreshing: query.isFetching,
  };
}

export function useAddItem(watchlistId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (assetId: string) => watchlistApi.addItem(watchlistId, assetId),
    // Also after a failure: "already added" means our list is out of date.
    onSettled: () =>
      queryClient.invalidateQueries({ queryKey: queryKeys.watchlist(watchlistId) }),
  });
}

export function useRemoveItem(watchlistId: number) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (itemId: number) => {
      try {
        await watchlistApi.removeItem(watchlistId, itemId);
      } catch (error) {
        // Another phone removed it first, which is what the user wanted anyway.
        if (error instanceof HttpError && error.code === 'item_not_found') return;
        throw error;
      }
    },
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: queryKeys.watchlist(watchlistId) }),
  });
}

/** Shows the new order at once, then saves it. */
export function useReorderItems(watchlistId: number) {
  const queryClient = useQueryClient();
  const queryKey = queryKeys.watchlist(watchlistId);
  const mutationKey = ['reorder', watchlistId];
  return useMutation({
    mutationKey,
    // One at a time: otherwise two quick moves could reach the backend swapped.
    scope: { id: `reorder-${watchlistId}` },
    mutationFn: async (items: WatchlistItem[]) => {
      try {
        await watchlistApi.reorder(
          watchlistId,
          items.map((item) => item.id),
        );
      } catch (error) {
        if (error instanceof HttpError && error.code === 'stale_order') {
          throw new Error(
            'This watchlist was changed on another device, so your move was not saved. ' +
              'Here is the latest version.',
          );
        }
        throw error;
      }
    },
    onMutate: async (items) => {
      // A refresh that is still running would bring the old order back.
      await queryClient.cancelQueries({ queryKey });
      queryClient.setQueryData<WatchlistDetail>(queryKey, (old) => old && { ...old, items });
    },
    onSettled: () => {
      // Load the backend's version once the last move is done, whatever happened.
      if (queryClient.isMutating({ mutationKey }) === 1) {
        return queryClient.invalidateQueries({ queryKey });
      }
    },
  });
}
