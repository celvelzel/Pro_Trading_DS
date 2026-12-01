'use client'

import { useCallback } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { API_BASE_URL } from '@/lib/constants'

export interface KnowledgeDocument {
  id: string
  title: string
  document_type: string
  status: string
  current_version?: number | null
  failure_reason?: string | null
  content_hash: string
  embedding_model: string
  embedding_dimension: number
}

const DOCUMENTS_QUERY_KEY = 'knowledge-documents' as const

/**
 * Read and change the knowledge base.
 *
 * The list lives in the query cache, so an upload or a delete refreshes the
 * list that every page reads instead of keeping a second copy in a hook.
 */
export function useDocuments() {
  const queryClient = useQueryClient()

  const query = useQuery({
    queryKey: [DOCUMENTS_QUERY_KEY],
    queryFn: async () => {
      const response = await fetch(`${API_BASE_URL}/api/documents`)
      if (!response.ok) throw new Error('无法加载知识库')
      return response.json() as Promise<KnowledgeDocument[]>
    },
    retry: false,
  })

  const upload = useMutation({
    mutationFn: async (file: File) => {
      const form = new FormData()
      form.append('file', file)
      const response = await fetch(`${API_BASE_URL}/api/documents`, { method: 'POST', body: form })
      if (!response.ok) {
        const body = await response.json().catch(() => ({})) as { detail?: { message?: string } | string }
        throw new Error(typeof body.detail === 'string' ? body.detail : body.detail?.message ?? '上传失败')
      }
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: [DOCUMENTS_QUERY_KEY] }),
  })

  const remove = useMutation({
    mutationFn: async (id: string) => {
      const response = await fetch(`${API_BASE_URL}/api/documents/${id}`, { method: 'DELETE' })
      if (!response.ok) throw new Error('删除文档失败')
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: [DOCUMENTS_QUERY_KEY] }),
  })

  const refresh = useCallback(
    () => queryClient.invalidateQueries({ queryKey: [DOCUMENTS_QUERY_KEY] }),
    [queryClient]
  )

  const failure = query.error

  return {
    documents: query.data ?? [],
    loading: query.isLoading,
    error: failure instanceof Error ? failure.message : failure ? '无法加载知识库' : null,
    refresh,
    upload: upload.mutateAsync,
    remove: remove.mutateAsync,
  }
}
