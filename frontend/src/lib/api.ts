import type { paths } from '../api/schema'
import { onPhone, saveOnPhone } from './phone.ts'

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

function detailOf(payload: unknown, response: Response): string {
  const body = payload as { detail?: unknown; message?: unknown } | null
  const detail =
    (body && typeof body === 'object' && (body.detail || body.message)) ||
    payload ||
    `${response.status} ${response.statusText}`
  return typeof detail === 'string' ? detail : JSON.stringify(detail)
}

// JSON request against the local backend. `T` is the expected response shape
// (see src/types/domain.ts); errors carry the backend's `detail` message.
export async function api<T = any>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetch(path, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...((options.headers as Record<string, string>) || {}),
    },
  })
  const text = await response.text()
  let payload: unknown = null
  if (text) {
    try {
      payload = JSON.parse(text)
    } catch {
      payload = text
    }
  }
  if (!response.ok) {
    throw new ApiError(detailOf(payload, response), response.status)
  }
  return payload as T
}

// Paths the backend publishes in its OpenAPI schema. Using ApiPath in a call
// makes TypeScript reject a path that does not exist on the server.
export type ApiPath = keyof paths & string

type GetOf<P extends ApiPath> = paths[P] extends { get: infer G } ? G : never
type QueryOf<P extends ApiPath> =
  GetOf<P> extends { parameters: { query?: unknown } }
    ? NonNullable<GetOf<P>['parameters']['query']>
    : never

// Typed GET: the path must exist and the query keys must match the backend.
// Most product endpoints return untyped dictionaries, so state the expected
// shape at the call site: `apiGet('/api/product/log', {...}) as Promise<LogPage>`.
export function apiGet<P extends ApiPath>(
  path: P,
  query?: QueryOf<P>,
): Promise<unknown> {
  const params = new URLSearchParams()
  Object.entries((query || {}) as Record<string, unknown>).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') params.set(k, String(v))
  })
  const qs = params.toString()
  return api(qs ? `${path}?${qs}` : path)
}

export function downloadBlob(
  name: string,
  content: BlobPart | Blob,
  type = 'text/plain;charset=utf-8',
): void {
  const blob = content instanceof Blob ? content : new Blob([content], { type })
  if (onPhone()) {
    void saveOnPhone(name, blob)
    return
  }
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = name
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}
