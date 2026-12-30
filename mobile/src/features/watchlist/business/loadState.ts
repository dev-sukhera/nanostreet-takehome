/** Exactly one of these is on screen at a time, so an error can never look empty. */
export type LoadState<T> =
  | { kind: 'loading' }
  | { kind: 'error'; message: string }
  | { kind: 'empty'; data: T; refreshError: string | null }
  | { kind: 'ready'; data: T; refreshError: string | null };

type QueryLike<T> = { data: T | undefined; error: Error | null };

export function toLoadState<T>(
  { data, error }: QueryLike<T>,
  isEmpty: (data: T) => boolean,
): LoadState<T> {
  if (data !== undefined) {
    // A failed refresh keeps the last data on screen, but says so.
    return {
      kind: isEmpty(data) ? 'empty' : 'ready',
      data,
      refreshError: error?.message ?? null,
    };
  }
  return error ? { kind: 'error', message: error.message } : { kind: 'loading' };
}
