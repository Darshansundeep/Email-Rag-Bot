import { describe, it, expect, beforeEach, afterEach } from 'vitest'
import { act } from '@testing-library/react'
import { useQueryStore } from '@/stores/queryStore'

describe('Query Store', () => {
  beforeEach(() => {
    // Reset store before each test
    useQueryStore.setState({
      query: '',
      results: [],
      loading: false,
      error: null,
      conversationId: null,
      history: [],
    })
  })

  afterEach(() => {
    // Cleanup after each test
    useQueryStore.setState({
      query: '',
      results: [],
      loading: false,
      error: null,
      conversationId: null,
      history: [],
    })
  })

  it('initializes with default state', () => {
    const state = useQueryStore.getState()
    expect(state.query).toBe('')
    expect(state.results).toEqual([])
    expect(state.loading).toBe(false)
    expect(state.error).toBeNull()
    expect(state.conversationId).toBeNull()
    expect(state.history).toEqual([])
  })

  it('sets query text', () => {
    const testQuery = 'Find emails about budget'

    act(() => {
      useQueryStore.getState().setQuery(testQuery)
    })

    const state = useQueryStore.getState()
    expect(state.query).toBe(testQuery)
  })

  it('sets loading state', () => {
    act(() => {
      useQueryStore.getState().setLoading(true)
    })

    const state = useQueryStore.getState()
    expect(state.loading).toBe(true)

    act(() => {
      useQueryStore.getState().setLoading(false)
    })

    expect(useQueryStore.getState().loading).toBe(false)
  })

  it('sets query results', () => {
    const mockResults = [
      {
        id: 'email-1',
        subject: 'Test Email 1',
        sender: 'John Doe',
        sender_email: 'john@example.com',
        received_date: '2024-01-15',
        snippet: 'This is a test email...',
      },
      {
        id: 'email-2',
        subject: 'Test Email 2',
        sender: 'Jane Doe',
        sender_email: 'jane@example.com',
        received_date: '2024-01-16',
        snippet: 'Another test email...',
      },
    ]

    act(() => {
      useQueryStore.getState().setResults(mockResults)
    })

    const state = useQueryStore.getState()
    expect(state.results).toEqual(mockResults)
    expect(state.results.length).toBe(2)
  })

  it('sets error state', () => {
    const errorMessage = 'Failed to process query'

    act(() => {
      useQueryStore.getState().setError(errorMessage)
    })

    const state = useQueryStore.getState()
    expect(state.error).toBe(errorMessage)

    act(() => {
      useQueryStore.getState().clearError()
    })

    expect(useQueryStore.getState().error).toBeNull()
  })

  it('sets conversation ID', () => {
    const conversationId = 'conv-123'

    act(() => {
      useQueryStore.getState().setConversationId(conversationId)
    })

    const state = useQueryStore.getState()
    expect(state.conversationId).toBe(conversationId)
  })

  it('adds query to history', () => {
    const historyItem = {
      id: 'query-1',
      query: 'Find emails about budget',
      timestamp: new Date().toISOString(),
      resultCount: 5,
    }

    act(() => {
      useQueryStore.getState().addToHistory(historyItem)
    })

    const state = useQueryStore.getState()
    expect(state.history).toHaveLength(1)
    expect(state.history[0]).toEqual(historyItem)
  })

  it('clears query results', () => {
    const mockResults = [
      {
        id: 'email-1',
        subject: 'Test Email',
        sender: 'John Doe',
        sender_email: 'john@example.com',
        received_date: '2024-01-15',
        snippet: 'Test...',
      },
    ]

    act(() => {
      useQueryStore.getState().setResults(mockResults)
    })

    expect(useQueryStore.getState().results).toHaveLength(1)

    act(() => {
      useQueryStore.getState().clearResults()
    })

    expect(useQueryStore.getState().results).toEqual([])
  })

  it('clears query history', () => {
    const historyItems = [
      {
        id: 'query-1',
        query: 'Query 1',
        timestamp: new Date().toISOString(),
        resultCount: 5,
      },
      {
        id: 'query-2',
        query: 'Query 2',
        timestamp: new Date().toISOString(),
        resultCount: 3,
      },
    ]

    act(() => {
      historyItems.forEach(item => {
        useQueryStore.getState().addToHistory(item)
      })
    })

    expect(useQueryStore.getState().history).toHaveLength(2)

    act(() => {
      useQueryStore.getState().clearHistory()
    })

    expect(useQueryStore.getState().history).toEqual([])
  })

  it('resets store to initial state', () => {
    // Set some state
    act(() => {
      useQueryStore.getState().setQuery('test query')
      useQueryStore.getState().setLoading(true)
      useQueryStore.getState().setResults([
        {
          id: 'email-1',
          subject: 'Test',
          sender: 'John',
          sender_email: 'john@example.com',
          received_date: '2024-01-15',
          snippet: 'Test...',
        },
      ])
    })

    // Reset
    act(() => {
      useQueryStore.getState().reset()
    })

    const state = useQueryStore.getState()
    expect(state.query).toBe('')
    expect(state.results).toEqual([])
    expect(state.loading).toBe(false)
    expect(state.error).toBeNull()
    expect(state.conversationId).toBeNull()
  })

  it('limits history size', () => {
    const maxHistorySize = 10

    // Add more items than max
    for (let i = 0; i < 15; i++) {
      act(() => {
        useQueryStore.getState().addToHistory({
          id: `query-${i}`,
          query: `Query ${i}`,
          timestamp: new Date().toISOString(),
          resultCount: i,
        })
      })
    }

    const state = useQueryStore.getState()
    expect(state.history.length).toBeLessThanOrEqual(maxHistorySize)
  })
})
