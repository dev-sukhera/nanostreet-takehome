import type {
  SearchOutcome,
  SearchResult,
  Watchlist,
  WatchlistDetail,
  WatchlistItem,
} from '../business/models';
import type {
  SearchResponseDto,
  WatchlistDetailDto,
  WatchlistListDto,
} from '../service/watchlistApi';

export function toWatchlists(dto: WatchlistListDto): Watchlist[] {
  return dto.watchlists.map(({ id, name }) => ({ id, name }));
}

export function toWatchlistDetail(dto: WatchlistDetailDto): WatchlistDetail {
  return { id: dto.id, name: dto.name, items: dto.items.map(toItem) };
}

function toItem(dto: WatchlistDetailDto['items'][number]): WatchlistItem {
  return {
    id: dto.id,
    assetId: dto.asset_id,
    assetType: dto.asset_type,
    symbol: dto.symbol,
    name: dto.name,
    currency: dto.currency,
    latest: dto.latest,
    previous: dto.previous,
    changePercent: dto.change_percent,
    problem: dto.problem?.message ?? null,
  };
}

export function toSearchOutcome(dto: SearchResponseDto): SearchOutcome {
  return {
    results: dto.results.map(toSearchResult),
    problems: dto.failures.map((failure) => failure.message),
  };
}

function toSearchResult(dto: SearchResponseDto['results'][number]): SearchResult {
  const rank = dto.market_cap_rank === null ? 'unranked' : `rank #${dto.market_cap_rank}`;
  return {
    assetId: dto.asset_id,
    assetType: dto.asset_type,
    symbol: dto.symbol,
    name: dto.name,
    detail:
      dto.asset_type === 'stock'
        ? (dto.exchange ?? 'Unknown exchange')
        : `${dto.provider_id} · ${rank}`,
  };
}
