import { fireEvent, screen } from '@testing-library/react-native';

import { renderScreen, setFakeBackend } from '../../../testing/fakeBackend';
import { WatchlistListScreen } from './WatchlistListScreen';

const tech = { id: 1, name: 'Tech', created_at: '2026-12-30T12:00:00Z' };
const show = () => renderScreen(<WatchlistListScreen onOpen={jest.fn()} />);

test('an unreachable backend shows an error, never "no watchlists"', async () => {
  setFakeBackend(() => {
    throw new TypeError('Network request failed');
  });
  await show();

  expect(await screen.findByText(/Could not reach the server/)).toBeTruthy();
  expect(screen.queryByText('No watchlists yet')).toBeNull();

  // Trying again recovers, and a genuinely empty list looks different.
  setFakeBackend(() => ({ body: { watchlists: [] } }));
  await fireEvent.press(screen.getByLabelText('Try again'));
  expect(await screen.findByText('No watchlists yet')).toBeTruthy();
  expect(screen.queryByText(/Could not reach/)).toBeNull();
});

test('a rejected name shows the reason and keeps what was typed', async () => {
  const duplicate = { code: 'duplicate_watchlist_name', message: 'You already have that.' };
  setFakeBackend((method) =>
    method === 'POST' ? { status: 409, body: duplicate } : { body: { watchlists: [tech] } },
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
  setFakeBackend((method) => {
    if (method === 'DELETE') {
      watchlists = [];
      return { status: 204 };
    }
    return { body: { watchlists } };
  });
  await show();

  await fireEvent.press(await screen.findByLabelText('Delete Tech'));
  expect(watchlists).toEqual([tech]);

  await fireEvent.press(screen.getByLabelText('Confirm deleting Tech'));
  expect(await screen.findByText('No watchlists yet')).toBeTruthy();
});
