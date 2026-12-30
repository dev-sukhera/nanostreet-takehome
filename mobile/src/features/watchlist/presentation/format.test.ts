import { formatChange, formatDay, formatPrice } from './format';

test.each([
  [885075, 'USD', '$885,075.00'],
  [1234567.891, 'USD', '$1,234,567.89'],
  [0.5, 'USD', '$0.50'],
  [0.99999, 'USD', '$1.00'],
  [0.000003865906458, 'USD', '$0.000003866'],
  [3e-15, 'USD', '< $0.000000000001'],
  [3627, 'JPY', '¥3,627'],
  [126.892, 'GBp', '126.89p'],
  [12.5, 'HKD', 'HKD 12.50'],
  [42, null, '42.00'],
])('price %p in %p reads %p', (value, currency, expected) => {
  expect(formatPrice(value, currency)).toBe(expected);
});

test('the sign of a change matches what is shown after rounding', () => {
  expect(formatChange(1.236)).toEqual({ text: '+1.24%', direction: 'up' });
  expect(formatChange(-1.236)).toEqual({ text: '-1.24%', direction: 'down' });
  expect(formatChange(-0.0001)).toEqual({ text: '0.00%', direction: 'flat' });
});

test('an old price shows its year', () => {
  const now = new Date(2027, 0, 2);
  expect(formatDay('2027-01-01', now)).toBe('1 Jan');
  expect(formatDay('2026-12-31', now)).toBe('31 Dec 2026');
});
