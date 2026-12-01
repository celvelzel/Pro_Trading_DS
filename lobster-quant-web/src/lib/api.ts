/**
 * Lobster Quant - API Client
 * Centralized API client for communicating with the FastAPI backend.
 */

import { API_BASE_URL } from './constants'
import { fetchJson, HttpError } from './http'
import type { ApiError } from './types'

// ============================================================================
// Status Code Messages
// ============================================================================

/**
 * User-friendly error messages for common HTTP status codes.
 */
const STATUS_MESSAGES: Record<number, string> = {
  400: 'Invalid request',
  401: 'Unauthorized',
  403: 'Access denied',
  404: 'Resource not found',
  429: 'Rate limited. Please try again later.',
  500: 'Server error. Please try again later.',
  503: 'Service unavailable',
}

// ============================================================================
// API Client Class
// ============================================================================

class ApiClient {
  private baseUrl: string

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl
  }

  /**
   * Send a request and turn a failure into the ApiError the callers expect.
   */
  private async request<T>(path: string, init?: RequestInit): Promise<T> {
    try {
      return await fetchJson<T>(`${this.baseUrl}${path}`, init, {
        fallbackMessage: (status, statusText) =>
          STATUS_MESSAGES[status] ?? `API error: ${status} ${statusText}`,
      })
    } catch (cause) {
      if (cause instanceof HttpError) {
        const error: ApiError = { detail: cause.payload.message, status: cause.status }
        throw error
      }
      throw cause
    }
  }

  /**
   * Make a GET request to the API.
   */
  async get<T>(path: string): Promise<T> {
    return this.request<T>(path, { method: 'GET' })
  }

  /**
   * Make a POST request to the API.
   */
  async post<T>(path: string, body: unknown): Promise<T> {
    return this.request<T>(path, { method: 'POST', body: JSON.stringify(body) })
  }

  /**
   * Make a PUT request to the API.
   */
  async put<T>(path: string, body: unknown): Promise<T> {
    return this.request<T>(path, { method: 'PUT', body: JSON.stringify(body) })
  }

  /**
   * Make a DELETE request to the API.
   */
  async delete<T>(path: string): Promise<T> {
    return this.request<T>(path, { method: 'DELETE' })
  }
}

// ============================================================================
// Singleton Instance
// ============================================================================

export const api = new ApiClient(API_BASE_URL)
