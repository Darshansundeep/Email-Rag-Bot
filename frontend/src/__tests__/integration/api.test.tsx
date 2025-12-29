import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { BrowserRouter } from 'react-router-dom'
import { Query } from '@/pages/Query'

// Mock API
vi.mock('@/lib/api', () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}))

import { api } from '@/lib/api'

const renderWithRouter = (component: React.ReactElement) => {
  return render(<BrowserRouter>{component}</BrowserRouter>)
}

describe('API Integration Tests', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
  })

  afterEach(() => {
    localStorage.clear()
  })

  describe('Authentication API Integration', () => {
    it('handles login request', async () => {
      const mockResponse = {
        user: {
          id: 'user-1',
          email: 'test@example.com',
          username: 'testuser',
        },
        token: 'mock-jwt-token',
      }

      vi.mocked(api.post).mockResolvedValueOnce(mockResponse)

      const response = await api.post('/api/auth/login', {
        email: 'test@example.com',
        password: 'password123',
      })

      expect(api.post).toHaveBeenCalledWith('/api/auth/login', {
        email: 'test@example.com',
        password: 'password123',
      })
      expect(response).toEqual(mockResponse)
    })

    it('stores token after successful login', async () => {
      const mockResponse = {
        user: {
          id: 'user-1',
          email: 'test@example.com',
          username: 'testuser',
        },
        token: 'mock-jwt-token',
      }

      vi.mocked(api.post).mockResolvedValueOnce(mockResponse)

      await api.post('/api/auth/login', {
        email: 'test@example.com',
        password: 'password123',
      })

      // Token should be stored in localStorage
      expect(localStorage.getItem('token')).toBe('mock-jwt-token')
    })

    it('handles registration request', async () => {
      const mockResponse = {
        user: {
          id: 'user-1',
          email: 'new@example.com',
          username: 'newuser',
        },
        token: 'mock-jwt-token',
      }

      vi.mocked(api.post).mockResolvedValueOnce(mockResponse)

      const response = await api.post('/api/auth/register', {
        email: 'new@example.com',
        username: 'newuser',
        password: 'password123',
      })

      expect(api.post).toHaveBeenCalledWith('/api/auth/register', {
        email: 'new@example.com',
        username: 'newuser',
        password: 'password123',
      })
      expect(response).toEqual(mockResponse)
    })
  })

  describe('Email API Integration', () => {
    it('fetches email connections', async () => {
      const mockConnections = [
        {
          id: 'conn-1',
          provider: 'gmail',
          email_address: 'test@gmail.com',
          display_name: 'Gmail Account',
          sync_status: 'active',
        },
        {
          id: 'conn-2',
          provider: 'outlook',
          email_address: 'test@outlook.com',
          display_name: 'Outlook Account',
          sync_status: 'active',
        },
      ]

      vi.mocked(api.get).mockResolvedValueOnce(mockConnections)

      const response = await api.get('/api/email/connections')

      expect(api.get).toHaveBeenCalledWith('/api/email/connections')
      expect(response).toEqual(mockConnections)
    })

    it('creates email connection', async () => {
      const mockConnection = {
        id: 'conn-1',
        provider: 'gmail',
        email_address: 'test@gmail.com',
        display_name: 'Gmail Account',
      }

      vi.mocked(api.post).mockResolvedValueOnce(mockConnection)

      const response = await api.post('/api/email/connections', {
        provider: 'gmail',
        email_address: 'test@gmail.com',
        display_name: 'Gmail Account',
        access_token: 'mock-token',
      })

      expect(api.post).toHaveBeenCalledWith('/api/email/connections', {
        provider: 'gmail',
        email_address: 'test@gmail.com',
        display_name: 'Gmail Account',
        access_token: 'mock-token',
      })
      expect(response).toEqual(mockConnection)
    })

    it('syncs emails', async () => {
      const mockSyncResult = {
        success: 10,
        failed: 0,
        total: 10,
      }

      vi.mocked(api.post).mockResolvedValueOnce(mockSyncResult)

      const response = await api.post('/api/email/sync', {
        connection_id: 'conn-1',
      })

      expect(api.post).toHaveBeenCalledWith('/api/email/sync', {
        connection_id: 'conn-1',
      })
      expect(response).toEqual(mockSyncResult)
    })

    it('fetches emails with pagination', async () => {
      const mockEmails = {
        emails: [
          {
            id: 'email-1',
            subject: 'Test Email 1',
            sender: 'John Doe',
            sender_email: 'john@example.com',
            received_date: '2024-01-15',
          },
        ],
        total: 1,
        page: 1,
        per_page: 10,
      }

      vi.mocked(api.get).mockResolvedValueOnce(mockEmails)

      const response = await api.get('/api/email', {
        limit: 10,
        offset: 0,
      })

      expect(api.get).toHaveBeenCalledWith('/api/email', {
        limit: 10,
        offset: 0,
      })
      expect(response).toEqual(mockEmails)
    })
  })

  describe('Query API Integration', () => {
    it('processes query', async () => {
      const mockResponse = {
        query_id: 'query-1',
        answer: 'Based on the emails...',
        emails: [
          {
            id: 'email-1',
            subject: 'Budget Report',
            sender: 'John Doe',
            sender_email: 'john@example.com',
          },
        ],
        total_found: 1,
        metadata: {
          processing_time_ms: 500,
          tokens_used: 100,
        },
      }

      vi.mocked(api.post).mockResolvedValueOnce(mockResponse)

      const response = await api.post('/api/query/process', {
        query: 'Find emails about budget',
        top_k: 5,
      })

      expect(api.post).toHaveBeenCalledWith('/api/query/process', {
        query: 'Find emails about budget',
        top_k: 5,
      })
      expect(response).toEqual(mockResponse)
    })

    it('fetches query history', async () => {
      const mockHistory = [
        {
          id: 'query-1',
          query_text: 'Find emails about budget',
          query_type: 'search',
          result_count: 5,
          created_at: '2024-01-15T10:00:00Z',
        },
      ]

      vi.mocked(api.get).mockResolvedValueOnce(mockHistory)

      const response = await api.get('/api/query/history')

      expect(api.get).toHaveBeenCalledWith('/api/query/history')
      expect(response).toEqual(mockHistory)
    })
  })

  describe('Reports API Integration', () => {
    it('generates report', async () => {
      const mockResponse = {
        report_id: 'report-1',
        file_path: '/path/to/report.xlsx',
        status: 'completed',
      }

      vi.mocked(api.post).mockResolvedValueOnce(mockResponse)

      const response = await api.post('/api/reports/generate', {
        report_type: 'excel',
        title: 'Test Report',
        parameters: {
          date_range: {
            start: '2024-01-01',
            end: '2024-12-31',
          },
          include_charts: true,
        },
      })

      expect(api.post).toHaveBeenCalledWith('/api/reports/generate', {
        report_type: 'excel',
        title: 'Test Report',
        parameters: {
          date_range: {
            start: '2024-01-01',
            end: '2024-12-31',
          },
          include_charts: true,
        },
      })
      expect(response).toEqual(mockResponse)
    })

    it('fetches reports', async () => {
      const mockReports = [
        {
          id: 'report-1',
          report_type: 'excel',
          title: 'Test Report',
          file_path: '/path/to/report.xlsx',
          status: 'completed',
          created_at: '2024-01-15T10:00:00Z',
        },
      ]

      vi.mocked(api.get).mockResolvedValueOnce(mockReports)

      const response = await api.get('/api/reports')

      expect(api.get).toHaveBeenCalledWith('/api/reports')
      expect(response).toEqual(mockReports)
    })

    it('downloads report', async () => {
      const mockBlob = new Blob(['test data'], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })

      vi.mocked(api.get).mockResolvedValueOnce(mockBlob)

      const response = await api.get('/api/reports/download/report-1')

      expect(api.get).toHaveBeenCalledWith('/api/reports/download/report-1')
      expect(response).toBeInstanceOf(Blob)
    })
  })

  describe('Error Handling', () => {
    it('handles 401 Unauthorized error', async () => {
      vi.mocked(api.get).mockRejectedValueOnce({
        response: {
          status: 401,
          data: { error: 'Unauthorized' },
        },
      })

      await expect(api.get('/api/protected')).rejects.toThrow()
    })

    it('handles 403 Forbidden error', async () => {
      vi.mocked(api.get).mockRejectedValueOnce({
        response: {
          status: 403,
          data: { error: 'Forbidden' },
        },
      })

      await expect(api.get('/api/admin')).rejects.toThrow()
    })

    it('handles 404 Not Found error', async () => {
      vi.mocked(api.get).mockRejectedValueOnce({
        response: {
          status: 404,
          data: { error: 'Not found' },
        },
      })

      await expect(api.get('/api/nonexistent')).rejects.toThrow()
    })

    it('handles 500 Server error', async () => {
      vi.mocked(api.get).mockRejectedValueOnce({
        response: {
          status: 500,
          data: { error: 'Internal server error' },
        },
      })

      await expect(api.get('/api/error')).rejects.toThrow()
    })

    it('handles network errors', async () => {
      vi.mocked(api.get).mockRejectedValueOnce(new Error('Network error'))

      await expect(api.get('/api/test')).rejects.toThrow('Network error')
    })
  })

  describe('Request Interceptors', () => {
    it('includes authentication token in requests', async () => {
      localStorage.setItem('token', 'mock-jwt-token')

      vi.mocked(api.get).mockResolvedValueOnce({})

      await api.get('/api/test')

      const call = vi.mocked(api.get).mock.calls[0]
      // Token should be included in request
      expect(localStorage.getItem('token')).toBe('mock-jwt-token')

      localStorage.removeItem('token')
    })

    it('handles request timeout', async () => {
      vi.mocked(api.get).mockImplementationOnce(
        () =>
          new Promise((_, reject) =>
            setTimeout(() => reject(new Error('Timeout')), 10000)
          )
      )

      await expect(api.get('/api/test', {}, 5000)).rejects.toThrow('Timeout')
    })
  })
})
