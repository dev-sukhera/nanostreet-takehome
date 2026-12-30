import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render } from '@testing-library/react-native';
import type { ReactElement } from 'react';

export type Answer = { status?: number; body?: unknown };
export type Handler = (method: string, path: string, body: any) => Answer;

/** Answers the app's requests. A handler that throws means "unreachable". */
export function setFakeBackend(handler: Handler) {
  globalThis.fetch = jest.fn(async (url: string, { method, body }: RequestInit) => {
    const path = url.replace('http://localhost:8000', '');
    const answer = handler(method!, path, body && JSON.parse(body as string));
    const status = answer.status ?? 200;
    return {
      ok: status < 400,
      status,
      text: async () => (answer.body === undefined ? '' : JSON.stringify(answer.body)),
    };
  }) as unknown as typeof fetch;
}

let queryClient: QueryClient;

export function renderScreen(element: ReactElement) {
  queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false, gcTime: Infinity } },
  });
  return render(<QueryClientProvider client={queryClient}>{element}</QueryClientProvider>);
}

afterEach(() => queryClient?.clear());
