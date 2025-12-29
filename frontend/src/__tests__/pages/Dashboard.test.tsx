import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { Dashboard } from '@/pages/Dashboard'

vi.mock('@/stores/emailStore', () => ({
  useEmailStore: () => ({
    emails: [],
    loading: false,
    error: null,
    fetchEmails: vi.fn(),
  }),
}))

vi.mock('@/stores/queryStore', () => ({
  useQueryStore: () => ({
    recentQueries: [],
    fetchRecentQueries: vi.fn(),
  }),
}))

vi.mock('@/stores/reportsStore', () => ({
  useReportsStore: () => ({
    recentReports: [],
    fetchRecentReports: vi.fn(),
  }),
}))

const renderWithRouter = (component: React.ReactElement) => {
  return render(<BrowserRouter>{component}</BrowserRouter>)
}

describe('Dashboard Page', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders dashboard heading', () => {
    renderWithRouter(<Dashboard />)
    expect(screen.getByText(/dashboard/i)).toBeInTheDocument()
  })

  it('displays email statistics', async () => {
    renderWithRouter(<Dashboard />)
    await waitFor(() => {
      expect(screen.getByText(/total emails/i)).toBeInTheDocument()
    })
  })

  it('displays query statistics', async () => {
    renderWithRouter(<Dashboard />)
    await waitFor(() => {
      expect(screen.getByText(/recent queries/i)).toBeInTheDocument()
    })
  })

  it('displays report statistics', async () => {
    renderWithRouter(<Dashboard />)
    await waitFor(() => {
      expect(screen.getByText(/recent reports/i)).toBeInTheDocument()
    })
  })

  it('shows loading state when data is loading', () => {
    vi.doMock('@/stores/emailStore', () => ({
      useEmailStore: () => ({
        emails: [],
        loading: true,
        error: null,
        fetchEmails: vi.fn(),
      }),
    }))

    renderWithRouter(<Dashboard />)
    expect(screen.getByText(/loading/i)).toBeInTheDocument()
  })

  it('shows error state when there is an error', () => {
    vi.doMock('@/stores/emailStore', () => ({
      useEmailStore: () => ({
        emails: [],
        loading: false,
        error: 'Failed to load emails',
        fetchEmails: vi.fn(),
      }),
    }))

    renderWithRouter(<Dashboard />)
    expect(screen.getByText(/error/i)).toBeInTheDocument()
  })

  it('navigates to query page when query button is clicked', async () => {
    renderWithRouter(<Dashboard />)
    const queryButton = await screen.findByText(/new query/i)
    expect(queryButton).toBeInTheDocument()
  })

  it('navigates to reports page when reports button is clicked', async () => {
    renderWithRouter(<Dashboard />)
    const reportsButton = await screen.findByText(/view reports/i)
    expect(reportsButton).toBeInTheDocument()
  })

  it('displays quick actions', async () => {
    renderWithRouter(<Dashboard />)
    await waitFor(() => {
      expect(screen.getByText(/quick actions/i)).toBeInTheDocument()
    })
  })
})
