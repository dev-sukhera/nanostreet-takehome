const PREFIXES: Record<string, string> = { USD: '$', EUR: '€', GBP: '£', JPY: '¥' };
const MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');

// More zeros than this cannot be read or compared at a glance.
const MAX_DECIMALS = 12;
const SMALLEST = 10 ** -MAX_DECIMALS;

/** `$885,075.00`, `$0.000003866`, `¥3,627`, `126.89p`. Never `$0.00` or `3.9e-6`. */
export function formatPrice(value: number, currency: string | null): string {
  if (value < SMALLEST) return `< ${withCurrency(SMALLEST.toFixed(MAX_DECIMALS), currency)}`;
  return withCurrency(formatNumber(value, currency === 'JPY' ? 0 : 2), currency);
}

function formatNumber(value: number, minDecimals: number): string {
  // From 1 upwards two decimals are enough. Below 1, keep four meaningful digits.
  const decimals =
    value >= 1 ? 2 : Math.min(3 - Math.floor(Math.log10(value)), MAX_DECIMALS);
  const [whole, fraction] = value.toFixed(decimals).split('.');
  const trimmed = fraction.replace(/0+$/, '').padEnd(minDecimals, '0');
  return groupThousands(whole) + (trimmed && `.${trimmed}`);
}

function groupThousands(whole: string): string {
  return whole.replace(/\B(?=(\d{3})+$)/g, ',');
}

function withCurrency(text: string, currency: string | null): string {
  if (currency === null) return text;
  if (currency === 'GBp') return `${text}p`; // London quotes in pence, not pounds
  return currency in PREFIXES ? PREFIXES[currency] + text : `${currency} ${text}`;
}

export type Direction = 'up' | 'down' | 'flat';

/** The sign follows the rounded value, so a tiny loss never reads as "-0.00%". */
export function formatChange(percent: number): { text: string; direction: Direction } {
  const [whole, fraction] = Math.abs(percent).toFixed(2).split('.');
  const size = `${groupThousands(whole)}.${fraction}%`;
  if (size === '0.00%') return { text: size, direction: 'flat' };
  return percent > 0
    ? { text: `+${size}`, direction: 'up' }
    : { text: `-${size}`, direction: 'down' };
}

/** `2026-12-30` to `30 Dec`, plus the year when it is not the current one. */
export function formatDay(date: string, now: Date = new Date()): string {
  // Split by hand: `new Date('2026-12-30')` would show 29 Dec west of London.
  const [year, month, day] = date.split('-').map(Number);
  const suffix = year === now.getFullYear() ? '' : ` ${year}`;
  return `${day} ${MONTHS[month - 1]}${suffix}`;
}

/** The user's own local time: `30 Dec, 19:34`. */
export function formatMoment(time: string, now: Date = new Date()): string {
  const local = new Date(time);
  const pad = (part: number) => String(part).padStart(2, '0');
  const day = [local.getFullYear(), local.getMonth() + 1, local.getDate()].join('-');
  return `${formatDay(day, now)}, ${pad(local.getHours())}:${pad(local.getMinutes())}`;
}
