'use client'

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { useWatchlistStore } from '@/stores/watchlistStore'

// ============================================================================
// Types
// ============================================================================

export interface WatchlistResponse {
  symbols: string[]
  groups: Record<string, string[]>
  tags: Record<string, string[]>
}

// ============================================================================
// Query Keys
// ============================================================================

export const watchlistKeys = {
  all: ['watchlist'] as const,
  detail: () => [...watchlistKeys.all, 'detail'] as const,
}

const EMPTY_SYMBOLS: string[] = []
const EMPTY_GROUPS: Record<string, string[]> = {}
const EMPTY_TAGS: Record<string, string[]> = {}

// ============================================================================
// Hooks
// ============================================================================

/**
 * Fetch watchlist data from backend.
 */
export function useWatchlistQuery() {
  return useQuery<WatchlistResponse>({
    queryKey: watchlistKeys.detail(),
    queryFn: () => api.get('/api/watchlist/'),
    staleTime: 30 * 1000, // 30 seconds
    gcTime: 5 * 60 * 1000, // 5 minutes
  })
}

/**
 * Add a symbol to watchlist.
 */
export function useAddWatchlistSymbol() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (symbol: string) => 
      api.post('/api/watchlist/symbols', { symbol }),
    onSuccess: (data) => {
      queryClient.setQueryData(watchlistKeys.detail(), data)
    },
  })
}

/**
 * Add multiple symbols to watchlist.
 */
export function useBulkAddWatchlistSymbols() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: ({ symbols, group }: { symbols: string[], group?: string }) => 
      api.post('/api/watchlist/symbols/bulk', { symbols, group }),
    onSuccess: (data) => {
      queryClient.setQueryData(watchlistKeys.detail(), data)
    },
  })
}

/**
 * Remove a symbol from watchlist.
 */
export function useRemoveWatchlistSymbol() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (symbol: string) => 
      api.delete(`/api/watchlist/symbols/${symbol}`),
    onSuccess: (data) => {
      queryClient.setQueryData(watchlistKeys.detail(), data)
    },
  })
}

/**
 * Update watchlist groups.
 */
export function useUpdateWatchlistGroups() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (groups: Record<string, string[]>) => 
      api.put('/api/watchlist/groups', { groups }),
    onSuccess: (data) => {
      queryClient.setQueryData(watchlistKeys.detail(), data)
    },
  })
}

/**
 * Update watchlist tags.
 */
export function useUpdateWatchlistTags() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: (tags: Record<string, string[]>) => 
      api.put('/api/watchlist/tags', { tags }),
    onSuccess: (data) => {
      queryClient.setQueryData(watchlistKeys.detail(), data)
    },
  })
}

/**
 * Clear entire watchlist.
 */
export function useClearWatchlist() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: () => api.delete('/api/watchlist/'),
    onSuccess: (data) => {
      queryClient.setQueryData(watchlistKeys.detail(), data)
    },
  })
}

/**
 * Read and change the watchlist.
 *
 * The server owns the watchlist, so the query cache is the only place the
 * symbols, groups and tags live. The returned selection state comes from the
 * watchlist store, which holds only what the server does not know.
 */
export function useWatchlist() {
  const { data, isLoading, error } = useWatchlistQuery()
  const addMutation = useAddWatchlistSymbol()
  const bulkAddMutation = useBulkAddWatchlistSymbols()
  const removeMutation = useRemoveWatchlistSymbol()
  const updateGroupsMutation = useUpdateWatchlistGroups()
  const updateTagsMutation = useUpdateWatchlistTags()
  const clearMutation = useClearWatchlist()

  const selectedSymbols = useWatchlistStore((state) => state.selectedSymbols)
  const setSelectedSymbols = useWatchlistStore((state) => state.setSelectedSymbols)
  const toggleSelect = useWatchlistStore((state) => state.toggleSelect)
  const selectAll = useWatchlistStore((state) => state.selectAll)
  const deselectAll = useWatchlistStore((state) => state.deselectAll)

  const symbols = data?.symbols ?? EMPTY_SYMBOLS
  const groups = data?.groups ?? EMPTY_GROUPS
  const tags = data?.tags ?? EMPTY_TAGS

  const removeSelected = async () => {
    const targets = useWatchlistStore.getState().selectedSymbols
    deselectAll()
    for (const symbol of targets) {
      await removeMutation.mutateAsync(symbol)
    }
  }

  const deleteGroup = (name: string) => {
    const remaining = { ...groups }
    delete remaining[name]
    updateGroupsMutation.mutate(remaining)
  }

  return {
    symbols,
    groups,
    tags,
    selectedSymbols,
    isLoading,
    error,
    addSymbol: (symbol: string) => addMutation.mutate(symbol),
    bulkAddSymbols: (newSymbols: string[], group?: string) =>
      bulkAddMutation.mutate({ symbols: newSymbols, group }),
    removeSymbol: (symbol: string) => removeMutation.mutate(symbol),
    updateGroups: (nextGroups: Record<string, string[]>) =>
      updateGroupsMutation.mutate(nextGroups),
    updateTags: (nextTags: Record<string, string[]>) => updateTagsMutation.mutate(nextTags),
    clearWatchlist: () => clearMutation.mutate(),
    toggleSelect,
    setSelectedSymbols,
    selectAll: () => selectAll(symbols),
    deselectAll,
    removeSelected,
    createGroup: (name: string) =>
      updateGroupsMutation.mutate({ ...groups, [name]: [] }),
    deleteGroup,
    addToGroup: (group: string, symbol: string) =>
      updateGroupsMutation.mutate({
        ...groups,
        [group]: [...(groups[group] ?? []), symbol],
      }),
    removeFromGroup: (group: string, symbol: string) =>
      updateGroupsMutation.mutate({
        ...groups,
        [group]: (groups[group] ?? []).filter((entry) => entry !== symbol),
      }),
    addTag: (symbol: string, tag: string) =>
      updateTagsMutation.mutate({
        ...tags,
        [symbol]: [...(tags[symbol] ?? []), tag],
      }),
    removeTag: (symbol: string, tag: string) =>
      updateTagsMutation.mutate({
        ...tags,
        [symbol]: (tags[symbol] ?? []).filter((entry) => entry !== tag),
      }),
  }
}
