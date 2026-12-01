import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { DEFAULT_APP_SETTINGS } from '@/lib/constants'
import type {
  ScoringWeights,
  AppSettings,
} from '@/lib/types'

// ============================================================================
// Store Interface
// ============================================================================

interface SettingsState {
  // Market settings
  enableUS: boolean
  enableHK: boolean
  enableA: boolean

  // Data settings
  dataYears: number
  cacheTTL: number

  // Scoring weights
  trendWeight: number
  momentumWeight: number
  volumeWeight: number
  patternWeight: number

  // Backtest settings
  holdingDays: number
  minScore: number
  lookbackDays: number
  slippagePct: number
  commissionPct: number

  // OFF filter settings
  vixThreshold: number
  atrPctThreshold: number
  gapThreshold: number
  minVolumeRatio: number
  ma200RecoveryDays: number

  // Indicator settings
  maShortPeriod: number
  maLongPeriod: number
  rsiPeriod: number
  atrPeriod: number
  macdFast: number
  macdSlow: number
  macdSignal: number
  bbPeriod: number
  bbStd: number

  // Benchmark
  benchmarkSymbol: string

  // Actions
  setMarkets: (markets: Partial<AppSettings['markets']>) => void
  setDataSettings: (settings: Partial<AppSettings['data']>) => void
  setScoringWeights: (weights: Partial<ScoringWeights>) => void
  setBacktestSettings: (settings: Partial<AppSettings['backtest']>) => void
  setOFFFilter: (settings: Partial<AppSettings['offFilter']>) => void
  setIndicators: (settings: Partial<AppSettings['indicators']>) => void
  setBenchmark: (symbol: string) => void
  resetToDefaults: () => void

  /** Export current state as AppSettings for API sync. */
  toAppSettings: () => AppSettings

  /** Import AppSettings from API response. */
  fromAppSettings: (settings: AppSettings) => void
}

// ============================================================================
// Store Implementation
// ============================================================================

export const useSettingsStore = create<SettingsState>()(
  persist(
    (set, get) => ({
      // Market settings
      enableUS: DEFAULT_APP_SETTINGS.markets.enableUS,
      enableHK: DEFAULT_APP_SETTINGS.markets.enableHK,
      enableA: DEFAULT_APP_SETTINGS.markets.enableA,

      // Data settings
      dataYears: DEFAULT_APP_SETTINGS.data.dataYears,
      cacheTTL: DEFAULT_APP_SETTINGS.data.cacheTTL,

      // Scoring weights
      trendWeight: DEFAULT_APP_SETTINGS.scoring.trend,
      momentumWeight: DEFAULT_APP_SETTINGS.scoring.momentum,
      volumeWeight: DEFAULT_APP_SETTINGS.scoring.volume,
      patternWeight: DEFAULT_APP_SETTINGS.scoring.pattern,

      // Backtest settings
      holdingDays: DEFAULT_APP_SETTINGS.backtest.holdingDays,
      minScore: DEFAULT_APP_SETTINGS.backtest.minScore,
      lookbackDays: DEFAULT_APP_SETTINGS.backtest.lookbackDays,
      slippagePct: DEFAULT_APP_SETTINGS.backtest.slippagePct,
      commissionPct: DEFAULT_APP_SETTINGS.backtest.commissionPct,

      // OFF filter settings
      vixThreshold: DEFAULT_APP_SETTINGS.offFilter.vixThreshold,
      atrPctThreshold: DEFAULT_APP_SETTINGS.offFilter.atrPctThreshold,
      gapThreshold: DEFAULT_APP_SETTINGS.offFilter.gapThreshold,
      minVolumeRatio: DEFAULT_APP_SETTINGS.offFilter.minVolumeRatio,
      ma200RecoveryDays: DEFAULT_APP_SETTINGS.offFilter.ma200RecoveryDays,

      // Indicator settings
      maShortPeriod: DEFAULT_APP_SETTINGS.indicators.maShortPeriod,
      maLongPeriod: DEFAULT_APP_SETTINGS.indicators.maLongPeriod,
      rsiPeriod: DEFAULT_APP_SETTINGS.indicators.rsiPeriod,
      atrPeriod: DEFAULT_APP_SETTINGS.indicators.atrPeriod,
      macdFast: DEFAULT_APP_SETTINGS.indicators.macdFast,
      macdSlow: DEFAULT_APP_SETTINGS.indicators.macdSlow,
      macdSignal: DEFAULT_APP_SETTINGS.indicators.macdSignal,
      bbPeriod: DEFAULT_APP_SETTINGS.indicators.bbPeriod,
      bbStd: DEFAULT_APP_SETTINGS.indicators.bbStd,

      // Benchmark
      benchmarkSymbol: DEFAULT_APP_SETTINGS.benchmarkSymbol,

      // Actions
      setMarkets: (markets) => set((state) => ({ ...state, ...markets })),

      setDataSettings: (settings) => set((state) => ({ ...state, ...settings })),

      setScoringWeights: (weights) => set((state) => ({ ...state, ...weights })),

      setBacktestSettings: (settings) => set((state) => ({ ...state, ...settings })),

      setOFFFilter: (settings) => set((state) => ({ ...state, ...settings })),

      setIndicators: (settings) => set((state) => ({ ...state, ...settings })),

      setBenchmark: (symbol) => set({ benchmarkSymbol: symbol }),

      resetToDefaults: () => set({
        enableUS: DEFAULT_APP_SETTINGS.markets.enableUS,
        enableHK: DEFAULT_APP_SETTINGS.markets.enableHK,
        enableA: DEFAULT_APP_SETTINGS.markets.enableA,
        dataYears: DEFAULT_APP_SETTINGS.data.dataYears,
        cacheTTL: DEFAULT_APP_SETTINGS.data.cacheTTL,
        trendWeight: DEFAULT_APP_SETTINGS.scoring.trend,
        momentumWeight: DEFAULT_APP_SETTINGS.scoring.momentum,
        volumeWeight: DEFAULT_APP_SETTINGS.scoring.volume,
        patternWeight: DEFAULT_APP_SETTINGS.scoring.pattern,
        holdingDays: DEFAULT_APP_SETTINGS.backtest.holdingDays,
        minScore: DEFAULT_APP_SETTINGS.backtest.minScore,
        lookbackDays: DEFAULT_APP_SETTINGS.backtest.lookbackDays,
        slippagePct: DEFAULT_APP_SETTINGS.backtest.slippagePct,
        commissionPct: DEFAULT_APP_SETTINGS.backtest.commissionPct,
        vixThreshold: DEFAULT_APP_SETTINGS.offFilter.vixThreshold,
        atrPctThreshold: DEFAULT_APP_SETTINGS.offFilter.atrPctThreshold,
        gapThreshold: DEFAULT_APP_SETTINGS.offFilter.gapThreshold,
        minVolumeRatio: DEFAULT_APP_SETTINGS.offFilter.minVolumeRatio,
        ma200RecoveryDays: DEFAULT_APP_SETTINGS.offFilter.ma200RecoveryDays,
        maShortPeriod: DEFAULT_APP_SETTINGS.indicators.maShortPeriod,
        maLongPeriod: DEFAULT_APP_SETTINGS.indicators.maLongPeriod,
        rsiPeriod: DEFAULT_APP_SETTINGS.indicators.rsiPeriod,
        atrPeriod: DEFAULT_APP_SETTINGS.indicators.atrPeriod,
        macdFast: DEFAULT_APP_SETTINGS.indicators.macdFast,
        macdSlow: DEFAULT_APP_SETTINGS.indicators.macdSlow,
        macdSignal: DEFAULT_APP_SETTINGS.indicators.macdSignal,
        bbPeriod: DEFAULT_APP_SETTINGS.indicators.bbPeriod,
        bbStd: DEFAULT_APP_SETTINGS.indicators.bbStd,
        benchmarkSymbol: DEFAULT_APP_SETTINGS.benchmarkSymbol,
      }),

      toAppSettings: (): AppSettings => {
        const s = get()
        return {
          markets: { enableUS: s.enableUS, enableHK: s.enableHK, enableA: s.enableA },
          data: { dataYears: s.dataYears, cacheTTL: s.cacheTTL },
          scoring: { trend: s.trendWeight, momentum: s.momentumWeight, volume: s.volumeWeight, pattern: s.patternWeight },
          backtest: { holdingDays: s.holdingDays, minScore: s.minScore, lookbackDays: s.lookbackDays, slippagePct: s.slippagePct, commissionPct: s.commissionPct },
          offFilter: { vixThreshold: s.vixThreshold, atrPctThreshold: s.atrPctThreshold, gapThreshold: s.gapThreshold, minVolumeRatio: s.minVolumeRatio, ma200RecoveryDays: s.ma200RecoveryDays },
          indicators: { maShortPeriod: s.maShortPeriod, maLongPeriod: s.maLongPeriod, rsiPeriod: s.rsiPeriod, atrPeriod: s.atrPeriod, macdFast: s.macdFast, macdSlow: s.macdSlow, macdSignal: s.macdSignal, bbPeriod: s.bbPeriod, bbStd: s.bbStd },
          benchmarkSymbol: s.benchmarkSymbol,
        }
      },

      fromAppSettings: (settings: AppSettings) => set({
        enableUS: settings.markets.enableUS,
        enableHK: settings.markets.enableHK,
        enableA: settings.markets.enableA,
        dataYears: settings.data.dataYears,
        cacheTTL: settings.data.cacheTTL,
        trendWeight: settings.scoring.trend,
        momentumWeight: settings.scoring.momentum,
        volumeWeight: settings.scoring.volume,
        patternWeight: settings.scoring.pattern,
        holdingDays: settings.backtest.holdingDays,
        minScore: settings.backtest.minScore,
        lookbackDays: settings.backtest.lookbackDays,
        slippagePct: settings.backtest.slippagePct,
        commissionPct: settings.backtest.commissionPct,
        vixThreshold: settings.offFilter.vixThreshold,
        atrPctThreshold: settings.offFilter.atrPctThreshold,
        gapThreshold: settings.offFilter.gapThreshold,
        minVolumeRatio: settings.offFilter.minVolumeRatio,
        ma200RecoveryDays: settings.offFilter.ma200RecoveryDays,
        maShortPeriod: settings.indicators.maShortPeriod,
        maLongPeriod: settings.indicators.maLongPeriod,
        rsiPeriod: settings.indicators.rsiPeriod,
        atrPeriod: settings.indicators.atrPeriod,
        macdFast: settings.indicators.macdFast,
        macdSlow: settings.indicators.macdSlow,
        macdSignal: settings.indicators.macdSignal,
        bbPeriod: settings.indicators.bbPeriod,
        bbStd: settings.indicators.bbStd,
        benchmarkSymbol: settings.benchmarkSymbol,
      }),
    }),
    {
      name: 'settings-storage',
    }
  )
)
