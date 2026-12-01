/**
 * The HTTP transport the browser clients share.
 *
 * Every client sends the same kind of request and reads the same error
 * envelope, so building the URL, handling JSON and decoding an error live
 * here. Each client keeps its own error type for the callers that depend on
 * it.
 */

export interface ApiErrorPayload {
  /** Machine readable code, for example `NOT_FOUND`. */
  code: string
  /** Human readable message. */
  message: string
  /** Identifier of the request that failed, when the server sent one. */
  requestId?: string
  /** Which external source failed, when the failure came from one. */
  source?: string
  /** Whether the caller may try again. */
  retryable?: boolean
}

export class HttpError extends Error {
  readonly status: number
  readonly payload: ApiErrorPayload

  constructor(status: number, payload: ApiErrorPayload) {
    super(payload.message)
    this.name = 'HttpError'
    this.status = status
    this.payload = payload
  }
}

function asRecord(value: unknown): Record<string, unknown> | undefined {
  return typeof value === 'object' && value !== null
    ? (value as Record<string, unknown>)
    : undefined
}

function firstString(...values: unknown[]): string | undefined {
  for (const value of values) {
    if (typeof value === 'string' && value.length > 0) {
      return value
    }
  }
  return undefined
}

/**
 * Read the error out of a response body.
 *
 * The API returns one envelope: a machine readable `error` object plus a top
 * level `detail`. Both places are read so a body from an older endpoint is
 * still understood.
 */
export function decodeApiError(
  body: unknown,
  status: number,
  fallbackMessage?: string
): ApiErrorPayload {
  const record = asRecord(body)
  const nested = asRecord(record?.error)
  const message =
    firstString(nested?.message, nested?.detail, record?.detail, record?.message) ??
    (typeof record?.error === 'string' ? record.error : undefined) ??
    fallbackMessage

  return {
    code: firstString(nested?.code, record?.code) ?? `HTTP_${status}`,
    message: message ?? `HTTP ${status}`,
    requestId: firstString(record?.request_id, nested?.request_id),
    source: firstString(nested?.source),
    retryable: typeof nested?.retryable === 'boolean' ? nested.retryable : undefined,
  }
}

export interface FetchJsonOptions {
  /** Treat a body that is not JSON as an empty object instead of an error. */
  emptyAsObject?: boolean
  /** Message to use when the body carries none. */
  fallbackMessage?: (status: number, statusText: string) => string | undefined
}

/**
 * Send a request and read a JSON body.
 *
 * A failed request raises `HttpError` with the decoded error; a request that
 * answers with 204 has no body and returns nothing.
 */
export async function fetchJson<T>(
  url: string,
  init?: RequestInit,
  options: FetchJsonOptions = {}
): Promise<T> {
  const response = await fetch(url, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
  })

  const body = await response.json().catch(() => undefined)

  if (!response.ok) {
    throw new HttpError(
      response.status,
      decodeApiError(
        body,
        response.status,
        options.fallbackMessage?.(response.status, response.statusText)
      )
    )
  }
  if (response.status === 204) {
    return undefined as T
  }
  if (body === undefined) {
    if (options.emptyAsObject) {
      return {} as T
    }
    throw new Error(`响应不是有效的 JSON (${response.status})`)
  }
  return body as T
}
