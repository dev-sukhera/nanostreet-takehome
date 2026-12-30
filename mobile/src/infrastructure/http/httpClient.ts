const BASE_URL = (process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000').replace(/\/+$/, '');

// Longer than the backend's own limit for slow providers (about 10 seconds), so a
// slow provider gives a partial list instead of an error here.
const TIMEOUT_MS = 15_000;

/**
 * - `unreachable`: no answer from our backend at all
 * - `timeout`: it did not answer in time
 * - `server`: it answered, but with an error
 */
export type HttpErrorKind = 'unreachable' | 'timeout' | 'server';

export class HttpError extends Error {
  constructor(
    readonly kind: HttpErrorKind,
    message: string,
    /** The backend's stable error code, such as `duplicate_asset`. */
    readonly code: string | null = null,
  ) {
    super(message);
    this.name = 'HttpError';
  }
}

type RequestOptions = {
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE';
  body?: unknown;
  /** Lets the caller cancel, for example when a newer search replaces this one. */
  signal?: AbortSignal;
};

export async function request<T>(
  path: string,
  { method = 'GET', body, signal }: RequestOptions = {},
): Promise<T> {
  const controller = new AbortController();
  const cancel = () => controller.abort();
  if (signal?.aborted) cancel();
  signal?.addEventListener('abort', cancel);
  let timedOut = false;
  const timer = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, TIMEOUT_MS);

  try {
    const response = await fetch(BASE_URL + path, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    });
    const text = await response.text();
    if (!response.ok) throw toServerError(text);
    return (text ? parseJson(text) : undefined) as T;
  } catch (error) {
    if (error instanceof HttpError || signal?.aborted) throw error;
    if (timedOut) {
      throw new HttpError('timeout', 'The server took too long to answer.');
    }
    throw new HttpError('unreachable', 'Could not reach the server. Check that it is running.');
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener('abort', cancel);
  }
}

function parseJson(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    throw new HttpError('server', 'The server sent an answer the app could not read.');
  }
}

/** Our backend sends `{ code, message }`. Anything else gets a general message. */
function toServerError(text: string): HttpError {
  try {
    const { code, message } = JSON.parse(text);
    if (typeof code === 'string' && typeof message === 'string') {
      return new HttpError('server', message, code);
    }
  } catch {
    // Not JSON, for example a proxy's HTML error page.
  }
  return new HttpError('server', 'Something went wrong on the server.');
}
