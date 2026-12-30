import { useQuery } from '@tanstack/react-query';
import { useEffect, useState } from 'react';

import { toSearchOutcome } from '../data/mappers';
import { watchlistApi } from '../service/watchlistApi';
import { toLoadState } from './loadState';

const TYPING_PAUSE_MS = 400;
const REUSE_MS = 60_000;

export function useSearch(text: string) {
  const query = useAfterPause(text.trim(), TYPING_PAUSE_MS);
  // Each query has its own key, so a slow answer to an older one is never shown.
  const result = useQuery({
    queryKey: ['search', query],
    queryFn: async ({ signal }) => toSearchOutcome(await watchlistApi.search(query, signal)),
    enabled: query !== '',
    // CoinGecko allows only a few searches a minute, so reuse complete answers.
    staleTime: ({ state }) => (state.data?.problems.length === 0 ? REUSE_MS : 0),
  });
  const isTyping = query !== text.trim();
  return {
    state: toLoadState(
      isTyping ? { data: undefined, error: null } : result,
      ({ results }) => results.length === 0,
    ),
    retry: result.refetch,
  };
}

function useAfterPause(value: string, milliseconds: number): string {
  const [settled, setSettled] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setSettled(value), milliseconds);
    return () => clearTimeout(timer);
  }, [value, milliseconds]);
  return settled;
}
