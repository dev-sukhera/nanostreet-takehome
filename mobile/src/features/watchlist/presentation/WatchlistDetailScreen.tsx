import { EmptyView } from './StateViews';

export function WatchlistDetailScreen({ watchlistId }: { watchlistId: number }) {
  return <EmptyView title={`Watchlist ${watchlistId}`} detail="Prices come next." />;
}
