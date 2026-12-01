/**
 * Tests for the shared HTTP transport.
 *
 * The three browser clients send the same kind of request and read the same
 * error envelope, so the decoding of an error is pinned here.
 */
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { decodeApiError, fetchJson, HttpError } from '@/lib/http'

const mockFetch = vi.fn()
vi.stubGlobal('fetch', mockFetch)

describe('decodeApiError', () => {
  it('reads the unified error envelope', () => {
    const payload = decodeApiError(
      {
        error: {
          code: 'DATA_UNAVAILABLE',
          message: 'The provider is down',
          detail: 'The provider is down',
          source: 'yfinance',
        },
        detail: 'The provider is down',
        request_id: 'abc-123',
      },
      503
    )

    expect(payload.code).toBe('DATA_UNAVAILABLE')
    expect(payload.message).toBe('The provider is down')
    expect(payload.requestId).toBe('abc-123')
    expect(payload.source).toBe('yfinance')
  })

  it('reads the request identifier from the top level', () => {
    const payload = decodeApiError({ error: { code: 'X', message: 'm' }, request_id: 'r-1' }, 400)

    expect(payload.requestId).toBe('r-1')
  })

  it('reads an error that only carries a detail', () => {
    const payload = decodeApiError({ error: { code: 'X', detail: 'the detail' } }, 400)

    expect(payload.message).toBe('the detail')
  })

  it('reads a flat error body', () => {
    const payload = decodeApiError({ code: 'X', message: 'flat message' }, 400)

    expect(payload.code).toBe('X')
    expect(payload.message).toBe('flat message')
  })

  it('uses the fallback message when the body carries none', () => {
    const payload = decodeApiError({}, 404, 'Resource not found')

    expect(payload.message).toBe('Resource not found')
    expect(payload.code).toBe('HTTP_404')
  })

  it('survives a body that is not an object', () => {
    const payload = decodeApiError('oops', 500, 'Server error')

    expect(payload.message).toBe('Server error')
  })
})

describe('fetchJson', () => {
  beforeEach(() => {
    mockFetch.mockReset()
  })

  it('sends the JSON content type', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: () => Promise.resolve({ value: 1 }),
    })

    await fetchJson('http://api.test/thing', { method: 'POST', body: '{}' })

    expect(mockFetch).toHaveBeenCalledWith(
      'http://api.test/thing',
      expect.objectContaining({
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
      })
    )
  })

  it('raises the decoded error for a failed request', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: false,
      status: 503,
      statusText: 'Service Unavailable',
      json: () =>
        Promise.resolve({
          error: { code: 'DATA_UNAVAILABLE', message: 'The provider is down' },
          detail: 'The provider is down',
          request_id: 'abc-123',
        }),
    })

    let failure: unknown
    try {
      await fetchJson('http://api.test/thing')
      throw new Error('the request was expected to fail')
    } catch (cause) {
      failure = cause
    }

    expect(failure).toBeInstanceOf(HttpError)
    const error = failure as HttpError
    expect(error.status).toBe(503)
    expect(error.payload.code).toBe('DATA_UNAVAILABLE')
    expect(error.payload.message).toBe('The provider is down')
    expect(error.payload.requestId).toBe('abc-123')
  })

  it('returns nothing for a request that answers with 204', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      status: 204,
      json: () => Promise.reject(new Error('no body')),
    })

    const value = await fetchJson('http://api.test/thing')

    expect(value).toBeUndefined()
  })

  it('reports a success body that is not JSON', async () => {
    mockFetch.mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: () => Promise.reject(new Error('not json')),
    })

    await expect(fetchJson('http://api.test/thing')).rejects.toThrow(/JSON/)
  })
})
