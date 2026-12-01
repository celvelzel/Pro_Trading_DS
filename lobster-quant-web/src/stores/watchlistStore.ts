import { create } from 'zustand'

interface WatchlistState {
  selectedSymbols: string[]
  setSelectedSymbols: (symbols: string[]) => void
  toggleSelect: (symbol: string) => void
  selectAll: (symbols: string[]) => void
  deselectAll: () => void
}

/**
 * UI-only selection state.
 *
 * The watchlist itself is owned by the server and read through the React
 * Query cache, so it is not mirrored here. This store holds only what the
 * server does not know about: which rows the user has picked.
 */
export const useWatchlistStore = create<WatchlistState>()((set) => ({
  selectedSymbols: [],
  setSelectedSymbols: (symbols) => set({ selectedSymbols: symbols }),
  toggleSelect: (symbol) =>
    set((state) => ({
      selectedSymbols: state.selectedSymbols.includes(symbol)
        ? state.selectedSymbols.filter((selected) => selected !== symbol)
        : [...state.selectedSymbols, symbol],
    })),
  selectAll: (symbols) => set({ selectedSymbols: [...symbols] }),
  deselectAll: () => set({ selectedSymbols: [] }),
}))
