/**
 * Lobster Quant - Constants
 * Application-wide constants and configuration.
 */

import type { AppSettings } from '@/lib/types'

// ============================================================================
// API Configuration
// ============================================================================

export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001'

// ============================================================================
// Stock Lists
// ============================================================================

// Default stock lists (users can customize via watchlist)
export const STOCK_LISTS: Record<string, string[]> = {
  US: [
    'AAPL', 'AMZN', 'COHR', 'GLW', 'GOOG', 'ICLN', 'LITE', 'MU',
    'QQQ', 'SPY', 'TSLA', 'URA', 'VTI', 'XLE', 'XLU'
  ],
  HK: [
    '0005.HK', '0700.HK', '1299.HK', '2318.HK', '3690.HK',
    '9988.HK', '1810.HK', '2269.HK', '2020.HK', '9618.HK'
  ],
  A: [
    '600519', '000001', '300308', '002594', '600036',
    '000333', '300750', '601318', '600276', '002415'
  ],
}

// ============================================================================
// Chart Configuration
// ============================================================================

export const TIMEFRAMES = ['1D', '1W', '1M', '3M', '1Y'] as const

export const CHART_COLORS = {
  light: {
    up: '#34A853',
    down: '#EA4335',
    neutral: '#9AA0A6',
    grid: '#F0F0F0',
    background: '#FFFFFF',
    text: '#202124',
  },
  dark: {
    up: '#81C995',
    down: '#F28B82',
    neutral: '#9AA0A6',
    grid: '#3C4043',
    background: '#202124',
    text: '#E8EAED',
  },
} as const

// ============================================================================
// Scoring Configuration
// ============================================================================

/**
/**
 * How far the scoring weights may deviate from a total of 1.0.
 *
 * Mirrors `SCORING_WEIGHT_SUM_TOLERANCE` in
 * `lobster_quant/src/config/scoring.py`.
 */
export const SCORING_WEIGHT_SUM_TOLERANCE = 0.05

/**
 * Absorbs the rounding error of a sum that sits exactly on the tolerance.
 *
 * Mirrors `SCORING_WEIGHT_SUM_EPSILON` in
 * `lobster_quant/src/config/scoring.py`.
 */
export const SCORING_WEIGHT_SUM_EPSILON = 1e-9

/**
 * The settings an installation starts from.
 *
 * Mirrors the field defaults of `lobster_quant/src/config/settings.py`, which
 * reads them from `lobster_quant/src/config/defaults.py`. The server stays
 * the authority; the contract test in
 * `backend/tests/test_settings_contract.py` keeps this copy honest.
 */
export const DEFAULT_APP_SETTINGS: AppSettings = {
  markets: {
    enableUS: true,
    enableHK: true,
    enableA: false,
  },
  data: {
    dataYears: 3,
    cacheTTL: 3600,
  },
  scoring: {
    trend: 0.40,
    momentum: 0.20,
    volume: 0.15,
    pattern: 0.25,
  },
  backtest: {
    holdingDays: 20,
    minScore: 20,
    lookbackDays: 500,
    slippagePct: 0.001,
    commissionPct: 0.001,
  },
  offFilter: {
    vixThreshold: 35.0,
    atrPctThreshold: 0.05,
    gapThreshold: 0.08,
    minVolumeRatio: 0.05,
    ma200RecoveryDays: 60,
  },
  indicators: {
    maShortPeriod: 20,
    maLongPeriod: 200,
    rsiPeriod: 14,
    atrPeriod: 14,
    macdFast: 12,
    macdSlow: 26,
    macdSignal: 9,
    bbPeriod: 20,
    bbStd: 2.0,
  },
  benchmarkSymbol: 'SPY',
}

/**
 * Default weight of each scoring factor, taken from the application defaults.
 */
export const DEFAULT_SCORING_WEIGHTS = DEFAULT_APP_SETTINGS.scoring

export const SCORE_THRESHOLDS = {
  bullish: 70,
  neutral: 40,
  bearish: 0,
} as const

// ============================================================================
// UI Configuration
// ============================================================================

export const SIDEBAR_WIDTH = 256  // 64 * 4 (w-64 in Tailwind)
export const HEADER_HEIGHT = 56   // 14 * 4 (h-14 in Tailwind)
export const MOBILE_NAV_HEIGHT = 64  // 16 * 4 (h-16 in Tailwind)

// ============================================================================
// Query Configuration (React Query)
// ============================================================================

export const QUERY_CONFIG = {
  staleTime: 5 * 60 * 1000,      // 5 minutes
  gcTime: 10 * 60 * 1000,        // 10 minutes (formerly cacheTime)
  retryCount: 3,
  refetchInterval: false,         // No auto-refetch by default
} as const

// ============================================================================
// Theme Configuration
// ============================================================================

export const THEMES = {
  light: 'light',
  dark: 'dark',
} as const

export type Theme = keyof typeof THEMES
