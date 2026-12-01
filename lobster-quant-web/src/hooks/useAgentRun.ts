'use client'

import { useCallback, useMemo } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import type { AgentRunSnapshot } from '@/lib/agent-types'
import { agentApi, AgentRequestError } from '@/lib/agent-api'

const RUN_QUERY_KEY = 'agent-run' as const

/**
 * Read one agent run.
 *
 * The run lives in the query cache, so a snapshot the server just returned
 * and a snapshot read back from the server end up in the same place.
 */
export function useAgentRun(runId: string | null) {
  const queryClient = useQueryClient()

  const query = useQuery({
    queryKey: [RUN_QUERY_KEY, runId],
    queryFn: () => agentApi.getRun(runId as string),
    enabled: !!runId,
    retry: false,
  })

  const error = useMemo(() => {
    if (!query.error) return null
    if (query.error instanceof AgentRequestError) return query.error
    return new AgentRequestError(0, {
      code: 'NETWORK_ERROR',
      message: '无法连接 Agent 服务',
      retryable: true,
    })
  }, [query.error])

  /** Keep a snapshot the server just returned, filed under its own id. */
  const setRun = useCallback(
    (snapshot: AgentRunSnapshot) => {
      queryClient.setQueryData([RUN_QUERY_KEY, snapshot.id], snapshot)
    },
    [queryClient]
  )

  const refresh = useCallback(async () => {
    if (!runId) return null
    return queryClient.fetchQuery({
      queryKey: [RUN_QUERY_KEY, runId],
      queryFn: () => agentApi.getRun(runId),
    })
  }, [queryClient, runId])

  return {
    run: query.data ?? null,
    setRun,
    loading: query.isLoading,
    error,
    refresh,
  }
}
