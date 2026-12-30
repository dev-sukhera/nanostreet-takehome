import { partialWatchlist } from '../../../testing/partialWatchlist';
import { arrangeItems, summarizeProblems } from '../business/arrangeItems';
import { toWatchlistDetail } from './mappers';

const { items } = toWatchlistDetail(partialWatchlist);
const ids = (list: typeof items) => list.map((item) => item.symbol);

test('a partial response keeps every item, with nulls and reasons instead of zeros', () => {
  const [apple, ethereum, newListing] = items;

  expect(apple).toMatchObject({
    symbol: 'AAPL',
    name: 'Apple Inc.',
    latest: null,
    changePercent: null,
    problem: 'Yahoo Finance took too long to respond.',
  });
  expect(ethereum).toMatchObject({ changePercent: 7.77, problem: null });
  expect(newListing).toMatchObject({ latest: { value: 42 }, changePercent: null });
  expect(summarizeProblems(items)).toMatch(/^Data is missing for 2 of 3 items\./);
});

test('sorting puts unknown changes last, below losses, and keeps the saved order', () => {
  const [apple, ethereum, newListing] = items;
  const loser = { ...ethereum, id: 14, symbol: 'LOSS', changePercent: -50 };
  const flat = { ...ethereum, id: 15, symbol: 'FLAT', changePercent: 0 };
  const saved = [apple, loser, newListing, flat, ethereum];

  const sorted = arrangeItems(saved, 'change');

  expect(ids(sorted)).toEqual(['ETH', 'FLAT', 'LOSS', 'AAPL', 'NEWCO']);
  expect(ids(arrangeItems(saved, 'saved'))).toEqual(['AAPL', 'LOSS', 'NEWCO', 'FLAT', 'ETH']);
});
