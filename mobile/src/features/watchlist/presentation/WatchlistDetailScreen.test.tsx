import { fireEvent, screen, waitFor } from '@testing-library/react-native';

import { renderScreen, setFakeBackend } from '../../../testing/fakeBackend';
import { apple, ethereum, partialWatchlist } from '../../../testing/partialWatchlist';
import { WatchlistDetailScreen } from './WatchlistDetailScreen';

const show = () => renderScreen(<WatchlistDetailScreen watchlistId={1} />);
const names = () =>
  screen.getAllByText(/^(Apple Inc\.|Ethereum|New Company)$/).map((row) => row.props.children);

test('partial data shows the whole list, the reason and no made-up numbers', async () => {
  setFakeBackend(() => ({ body: partialWatchlist }));
  await show();

  expect(await screen.findByText(/Data is missing for 2 of 3 items/)).toBeTruthy();
  expect(names()).toEqual(['Apple Inc.', 'Ethereum', 'New Company']);
  expect(screen.getByText('+7.77%')).toBeTruthy(); // the backend's number, as sent
  expect(screen.getByText('No price')).toBeTruthy();
  expect(screen.getAllByText('No daily change')).toHaveLength(2);
  expect(screen.queryByText(/^\$?0(\.00)?%?$/)).toBeNull();
});

test('sorting by change and back returns to the saved order without saving', async () => {
  let writes = 0;
  setFakeBackend((method) => {
    if (method !== 'GET') writes += 1;
    return { body: partialWatchlist };
  });
  await show();

  await fireEvent.press(await screen.findByLabelText('Daily change'));
  expect(names()).toEqual(['Ethereum', 'Apple Inc.', 'New Company']);
  await fireEvent.press(screen.getByLabelText('My order'));
  expect(names()).toEqual(['Apple Inc.', 'Ethereum', 'New Company']);
  expect(writes).toBe(0);
});

test('a reorder based on an outdated list is explained and the list reloaded', async () => {
  let items = [apple, ethereum];
  setFakeBackend((method) => {
    if (method === 'PUT') {
      items = [ethereum]; // another phone removed Apple in the meantime
      return { status: 409, body: { code: 'stale_order', message: 'stale' } };
    }
    return { body: { id: 1, name: 'Mixed', items } };
  });
  await show();

  await fireEvent.press(await screen.findByLabelText('Edit'));
  await fireEvent.press(screen.getByLabelText('Move ETH, Ethereum up'));

  expect(await screen.findByText(/changed on another device/)).toBeTruthy();
  expect(names()).toEqual(['Ethereum']);

  await fireEvent.press(screen.getByLabelText('Refresh prices'));
  await waitFor(() =>
    expect(screen.queryByText(/changed on another device/)).toBeNull(),
  );
});

test('a search that could not look everywhere does not say "no matches"', async () => {
  const failure = {
    provider: 'yahoo',
    asset_type: 'stock',
    reason: 'unavailable',
    message: 'Yahoo Finance is unavailable right now.',
  };
  setFakeBackend((_method, path) =>
    path.startsWith('/search')
      ? { body: { results: [], failures: [failure] } }
      : { body: { id: 1, name: 'Empty', items: [] } },
  );
  await show();
  expect(await screen.findByText('Nothing here yet')).toBeTruthy();

  await fireEvent.changeText(
    screen.getByLabelText('Search for a stock or coin to add'),
    'apple',
  );

  expect(await screen.findByText('Search is incomplete')).toBeTruthy();
  expect(screen.queryByText('No matches')).toBeNull();
});
