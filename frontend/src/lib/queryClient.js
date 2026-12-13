import { QueryClient } from '@tanstack/react-query'

// Server data is local (127.0.0.1), so keep it fresh but avoid refetch storms
// when the window regains focus during long reconciliation sessions.
export function createQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        refetchOnWindowFocus: false,
        retry: 1,
      },
    },
  })
}
