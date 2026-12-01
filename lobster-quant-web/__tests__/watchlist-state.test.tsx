import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { useWatchlist } from '@/hooks/useWatchlist'
import { useWatchlistStore } from '@/stores/watchlistStore'

vi.mock('@/lib/api', () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}))

interface WatchlistPayload {
  symbols: string[]
  groups: Record<string, string[]>
  tags: Record<string, string[]>
}

function WatchlistConsumer({ label }: { label: string }) {
  const { symbols, selectedSymbols, toggleSelect, removeSelected, addSymbol } =
    useWatchlist()

  return (
    <div>
      <span data-testid={`${label}-symbols`}>{symbols.join(',')}</span>
      <span data-testid={`${label}-selected`}>{selectedSymbols.join(',')}</span>
      <button onClick={() => toggleSelect('AAPL')}>toggle-{label}</button>
      <button onClick={() => removeSelected()}>remove-{label}</button>
      <button onClick={() => addSymbol('MSFT')}>add-{label}</button>
    </div>
  )
}

function renderConsumers() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })

  return render(
    <QueryClientProvider client={queryClient}>
      <WatchlistConsumer label="first" />
      <WatchlistConsumer label="second" />
    </QueryClientProvider>
  )
}

const emptyPayload: WatchlistPayload = { symbols: [], groups: {}, tags: {} }

beforeEach(() => {
  vi.clearAllMocks()
  useWatchlistStore.setState({ selectedSymbols: [] })
})

describe('watchlist state ownership', () => {
  it('shows the server snapshot to every mounted consumer', async () => {
    vi.mocked(api.get).mockResolvedValue({
      symbols: ['AAPL', 'MSFT'],
      groups: { Default: ['AAPL'] },
      tags: { AAPL: ['core'] },
    })

    renderConsumers()

    await waitFor(() => {
      expect(screen.getByTestId('first-symbols')).toHaveTextContent('AAPL,MSFT')
    })
    expect(screen.getByTestId('second-symbols')).toHaveTextContent('AAPL,MSFT')
  })

  it('keeps the server snapshot out of the client store', async () => {
    vi.mocked(api.get).mockResolvedValue(emptyPayload)

    renderConsumers()

    await waitFor(() => expect(api.get).toHaveBeenCalled())
    const state = useWatchlistStore.getState()
    expect(state).not.toHaveProperty('symbols')
    expect(state).not.toHaveProperty('groups')
    expect(state).not.toHaveProperty('tags')
  })

  it('shares selection changes between mounted consumers', async () => {
    vi.mocked(api.get).mockResolvedValue({
      symbols: ['AAPL', 'MSFT'],
      groups: {},
      tags: {},
    })

    renderConsumers()
    await waitFor(() => {
      expect(screen.getByTestId('first-symbols')).toHaveTextContent('AAPL,MSFT')
    })

    fireEvent.click(screen.getByText('toggle-first'))

    await waitFor(() => {
      expect(screen.getByTestId('first-selected')).toHaveTextContent('AAPL')
    })
    expect(screen.getByTestId('second-selected')).toHaveTextContent('AAPL')
  })

  it('publishes an added symbol to every mounted consumer', async () => {
    vi.mocked(api.get).mockResolvedValue({ symbols: ['AAPL'], groups: {}, tags: {} })
    vi.mocked(api.post).mockResolvedValue({
      symbols: ['AAPL', 'MSFT'],
      groups: {},
      tags: {},
    })

    renderConsumers()
    await waitFor(() => {
      expect(screen.getByTestId('first-symbols')).toHaveTextContent('AAPL')
    })

    fireEvent.click(screen.getByText('add-first'))

    await waitFor(() => {
      expect(screen.getByTestId('first-symbols')).toHaveTextContent('AAPL,MSFT')
    })
    expect(screen.getByTestId('second-symbols')).toHaveTextContent('AAPL,MSFT')
    expect(api.post).toHaveBeenCalledWith('/api/watchlist/symbols', { symbol: 'MSFT' })
  })

  it('removes every selected symbol and clears the selection', async () => {
    vi.mocked(api.get).mockResolvedValue({
      symbols: ['AAPL', 'MSFT'],
      groups: {},
      tags: {},
    })
    vi.mocked(api.delete).mockResolvedValue({ symbols: [], groups: {}, tags: {} })

    renderConsumers()
    await waitFor(() => {
      expect(screen.getByTestId('first-symbols')).toHaveTextContent('AAPL,MSFT')
    })

    fireEvent.click(screen.getByText('toggle-first'))
    await waitFor(() => {
      expect(screen.getByTestId('first-selected')).toHaveTextContent('AAPL')
    })

    fireEvent.click(screen.getByText('remove-first'))

    await waitFor(() => expect(api.delete).toHaveBeenCalled())
    expect(api.delete).toHaveBeenCalledWith('/api/watchlist/symbols/AAPL')
    await waitFor(() => {
      expect(screen.getByTestId('first-selected')).toHaveTextContent('')
    })
  })
})
