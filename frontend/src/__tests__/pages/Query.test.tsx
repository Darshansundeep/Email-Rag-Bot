import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { Query } from '@/pages/Query'

vi.mock('@/stores/queryStore', () => ({
  useQueryStore: () => ({
    query: '',
    setQuery: vi.fn(),
    results: [],
    loading: false,
    error: null,
    processQuery: vi.fn(),
    clearResults: vi.fn(),
  }),
}))

vi.mock('@/stores/emailStore', () => ({
  useEmailStore: () => ({
    emails: [],
    fetchEmails: vi.fn(),
  }),
}))

const renderWithRouter = (component: React.ReactElement) => {
  return render(<BrowserRouter>{component}</BrowserRouter>)
}

describe('Query Page', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders query page heading', () => {
    renderWithRouter(<Query />)
    expect(screen.getByText(/query/i)).toBeInTheDocument()
  })

  it('renders query input field', () => {
    renderWithRouter(<Query />)
    const input = screen.getByPlaceholderText(/enter your query/i)
    expect(input).toBeInTheDocument()
  })

  it('renders submit button', () => {
    renderWithRouter(<Query />)
    const button = screen.getByRole('button', { name: /submit|search/i })
    expect(button).toBeInTheDocument()
  })

  it('calls processQuery when form is submitted', async () => {
    const { useQueryStore } = await import('@/stores/queryStore')
    const mockProcessQuery = vi.fn()
    
    vi.doMock('@/stores/queryStore', () => ({
      useQueryStore: () => ({
        query: 'test query',
        setQuery: vi.fn(),
        results: [],
        loading: false,
        error: null,
        processQuery: mockProcessQuery,
        clearResults: vi.fn(),
      }),
    }))

    renderWithRouter(<Query />)
    const button = screen.getByRole('button', { name: /submit|search/i })
    fireEvent.click(button)

    await waitFor(() => {
      expect(mockProcessQuery).toHaveBeenCalled()
    })
  })

  it('displays loading state when processing query', () => {
    vi.doMock('@/stores/queryStore', () => ({
      useQueryStore: () => ({
        query: 'test query',
        setQuery: vi.fn(),
        results: [],
        loading: true,
        error: null,
        processQuery: vi.fn(),
        clearResults: vi.fn(),
      }),
    }))

    renderWithRouter(<Query />)
    expect(screen.getByText(/loading|processing/i)).toBeInTheDocument()
  })

  it('displays error message when query fails', () => {
    vi.doMock('@/stores/queryStore', () => ({
      useQueryStore: () => ({
        query: 'test query',
        setQuery: vi.fn(),
        results: [],
        loading: false,
        error: 'Failed to process query',
        processQuery: vi.fn(),
        clearResults: vi.fn(),
      }),
    }))

    renderWithRouter(<Query />)
    expect(screen.getByText(/failed to process query/i)).toBeInTheDocument()
  })

  it('displays query results when available', async () => {
    const mockResults = [
      {
        id: 'email-1',
        subject: 'Test Email',
        sender: 'John Doe',
        sender_email: 'john@example.com',
        received_date: '2024-01-15',
        snippet: 'This is a test email...',
      },
    ]

    vi.doMock('@/stores/queryStore', () => ({
      useQueryStore: () => ({
        query: 'test query',
        setQuery: vi.fn(),
        results: mockResults,
        loading: false,
        error: null,
        processQuery: vi.fn(),
        clearResults: vi.fn(),
      }),
    }))

    renderWithRouter(<Query />)
    await waitFor(() => {
      expect(screen.getByText('Test Email')).toBeInTheDocument()
    })
  })

  it('clears results when clear button is clicked', async () => {
    const mockClearResults = vi.fn()
    
    vi.doMock('@/stores/queryStore', () => ({
      useQueryStore: () => ({
        query: 'test query',
        setQuery: vi.fn(),
        results: [
          {
            id: 'email-1',
            subject: 'Test Email',
            sender: 'John Doe',
            sender_email: 'john@example.com',
            received_date: '2024-01-15',
            snippet: 'This is a test email...',
          },
        ],
        loading: false,
        error: null,
        processQuery: vi.fn(),
        clearResults: mockClearResults,
      }),
    }))

    renderWithRouter(<Query />)
    const clearButton = screen.getByRole('button', { name: /clear/i })
    fireEvent.click(clearButton)

    expect(mockClearResults).toHaveBeenCalled()
  })

  it('updates query state when input changes', () => {
    const mockSetQuery = vi.fn()
    
    vi.doMock('@/stores/queryStore', () => ({
      useQueryStore: () => ({
        query: '',
        setQuery: mockSetQuery,
        results: [],
        loading: false,
        error: null,
        processQuery: vi.fn(),
        clearResults: vi.fn(),
      }),
    }))

    renderWithRouter(<Query />)
    const input = screen.getByPlaceholderText(/enter your query/i)
    fireEvent.change(input, { target: { value: 'new query' } })

    expect(mockSetQuery).toHaveBeenCalledWith('new query')
  })
})
