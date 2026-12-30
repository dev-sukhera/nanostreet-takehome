import type { Watchlist } from '../business/models';
import type { WatchlistListDto } from '../service/watchlistApi';

export function toWatchlists(dto: WatchlistListDto): Watchlist[] {
  return dto.watchlists.map(({ id, name }) => ({ id, name }));
}
