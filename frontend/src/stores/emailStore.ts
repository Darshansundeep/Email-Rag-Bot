import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export interface EmailConnection {
  id: string
  provider: 'gmail' | 'outlook' | 'local'
  email: string
  name: string
  status: 'connected' | 'syncing' | 'disconnected' | 'error'
  lastSync?: string
  emailCount: number
  isShared: boolean
}

export interface Email {
  id: string
  connectionId: string
  subject: string
  from: string
  to: string[]
  date: string
  body: string
  snippet: string
  hasAttachments: boolean
  labels?: string[]
}

export interface EmailState {
  connections: EmailConnection[]
  emails: Email[]
  selectedConnectionId: string | null
  isLoading: boolean
  error: string | null
  
  // Actions
  setConnections: (connections: EmailConnection[]) => void
  addConnection: (connection: EmailConnection) => void
  updateConnection: (id: string, updates: Partial<EmailConnection>) => void
  removeConnection: (id: string) => void
  setSelectedConnectionId: (id: string | null) => void
  setEmails: (emails: Email[]) => void
  addEmails: (emails: Email[]) => void
  setLoading: (isLoading: boolean) => void
  setError: (error: string | null) => void
  clearError: () => void
}

export const useEmailStore = create<EmailState>()(
  persist(
    (set) => ({
      connections: [],
      emails: [],
      selectedConnectionId: null,
      isLoading: false,
      error: null,
      
      setConnections: (connections) => set({ connections }),
      
      addConnection: (connection) => set((state) => ({
        connections: [...state.connections, connection]
      })),
      
      updateConnection: (id, updates) => set((state) => ({
        connections: state.connections.map((conn) =>
          conn.id === id ? { ...conn, ...updates } : conn
        )
      })),
      
      removeConnection: (id) => set((state) => ({
        connections: state.connections.filter((conn) => conn.id !== id),
        selectedConnectionId: state.selectedConnectionId === id ? null : state.selectedConnectionId
      })),
      
      setSelectedConnectionId: (id) => set({ selectedConnectionId: id }),
      
      setEmails: (emails) => set({ emails }),
      
      addEmails: (emails) => set((state) => ({
        emails: [...state.emails, ...emails]
      })),
      
      setLoading: (isLoading) => set({ isLoading }),
      
      setError: (error) => set({ error }),
      
      clearError: () => set({ error: null })
    }),
    {
      name: 'email-storage',
      partialize: (state) => ({
        connections: state.connections,
        selectedConnectionId: state.selectedConnectionId
      })
    }
  )
)
