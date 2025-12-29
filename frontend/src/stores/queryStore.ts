import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export interface QueryMessage {
  role: 'user' | 'assistant'
  content: string
  timestamp: string
  sources?: string[]
}

export interface QueryHistory {
  id: string
  query: string
  response: string
  timestamp: string
  sources: string[]
  connectionIds: string[]
}

export interface QueryState {
  currentQuery: string
  messages: QueryMessage[]
  queryHistory: QueryHistory[]
  isStreaming: boolean
  isLoading: boolean
  error: string | null
  
  // Actions
  setCurrentQuery: (query: string) => void
  addMessage: (message: QueryMessage) => void
  updateLastMessage: (content: string) => void
  setMessages: (messages: QueryMessage[]) => void
  clearMessages: () => void
  setQueryHistory: (history: QueryHistory[]) => void
  addQueryToHistory: (query: QueryHistory) => void
  setStreaming: (isStreaming: boolean) => void
  setLoading: (isLoading: boolean) => void
  setError: (error: string | null) => void
  clearError: () => void
}

export const useQueryStore = create<QueryState>()(
  persist(
    (set) => ({
      currentQuery: '',
      messages: [],
      queryHistory: [],
      isStreaming: false,
      isLoading: false,
      error: null,
      
      setCurrentQuery: (query) => set({ currentQuery: query }),
      
      addMessage: (message) => set((state) => ({
        messages: [...state.messages, message]
      })),
      
      updateLastMessage: (content) => set((state) => ({
        messages: state.messages.map((msg, idx) =>
          idx === state.messages.length - 1 ? { ...msg, content } : msg
        )
      })),
      
      setMessages: (messages) => set({ messages }),
      
      clearMessages: () => set({ messages: [], currentQuery: '' }),
      
      setQueryHistory: (history) => set({ queryHistory: history }),
      
      addQueryToHistory: (query) => set((state) => ({
        queryHistory: [query, ...state.queryHistory]
      })),
      
      setStreaming: (isStreaming) => set({ isStreaming }),
      
      setLoading: (isLoading) => set({ isLoading }),
      
      setError: (error) => set({ error }),
      
      clearError: () => set({ error: null })
    }),
    {
      name: 'query-storage',
      partialize: (state) => ({
        queryHistory: state.queryHistory
      })
    }
  )
)
