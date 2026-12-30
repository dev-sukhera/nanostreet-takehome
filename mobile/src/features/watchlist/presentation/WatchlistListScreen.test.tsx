import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';

import { WatchlistListScreen } from './WatchlistListScreen';

const fetchMock = jest.fn();
let queryClient: QueryClient;

const answer = (status: number, body?: unknown) =>
  Promise.resolve({
    ok: status < 400,
    status,
    text: async () => (body === undefined ? '' : JSON.stringify(body)),
  });

const tech = { id: 1, name: 'Tech', created_at: '2026-12-30T12:00:00Z' };

beforeEach(() => {
  fetchMock.mockReset();
  globalThis.fetch = fetchMock;
  queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false, gcTime: Infinity } },
  });
});
afterEach(() => queryClient.clear());

const show = () =>
  render(
    <QueryClientProvider client={queryClient}>
      <WatchlistListScreen onOpen={jest.fn()} />
    </QueryClientProvider>,
  );

test('an unreachable backend shows an error, never "no watchlists"', async () => {
  fetchMock.mockRejectedValue(new TypeError('Network request failed'));
  await show();

  expect(await screen.findByText(/Could not reach the server/)).toBeTruthy();
  expect(screen.queryByText('No watchlists yet')).toBeNull();

  // Trying again recovers, and a genuinely empty list looks different.
  fetchMock.mockImplementation(() => answer(200, { watchlists: [] }));
  await fireEvent.press(screen.getByLabelText('Try again'));
  expect(await screen.findByText('No watchlists yet')).toBeTruthy();
  expect(screen.queryByText(/Could not reach/)).toBeNull();
});

test('a rejected name shows the reason and keeps what was typed', async () => {
  fetchMock.mockImplementation((_url, { method }) =>
    method === 'POST'
      ? answer(409, { code: 'duplicate_watchlist_name', message: 'You already have that.' })
      : answer(200, { watchlists: [tech] }),
  );
  await show();
  const input = await screen.findByLabelText('New watchlist name');

  await fireEvent.changeText(input, 'tech');
  await fireEvent.press(screen.getByLabelText('Create'));

  expect(await screen.findByText('You already have that.')).toBeTruthy();
  expect(screen.getByLabelText('New watchlist name').props.value).toBe('tech');
});

test('deleting needs a confirmation', async () => {
  let watchlists = [tech];
  fetchMock.mockImplementation((_url, { method }) => {
    if (method === 'DELETE') {
      watchlists = [];
      return answer(204);
    }
    return answer(200, { watchlists });
  });
  await show();

  await fireEvent.press(await screen.findByLabelText('Delete Tech'));
  expect(watchlists).toEqual([tech]);

  await fireEvent.press(screen.getByLabelText('Confirm deleting Tech'));
  await waitFor(() => expect(screen.getByText('No watchlists yet')).toBeTruthy());
});
