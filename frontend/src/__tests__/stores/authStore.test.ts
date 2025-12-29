import { describe, it, expect, beforeEach, afterEach } from 'vitest'
import { act } from '@testing-library/react'
import { useAuthStore } from '@/stores/authStore'

describe('Auth Store', () => {
  beforeEach(() => {
    // Reset store before each test
    useAuthStore.setState({
      user: null,
      token: null,
      isAuthenticated: false,
      loading: false,
      error: null,
    })
  })

  afterEach(() => {
    // Cleanup after each test
    useAuthStore.setState({
      user: null,
      token: null,
      isAuthenticated: false,
      loading: false,
      error: null,
    })
  })

  it('initializes with default state', () => {
    const state = useAuthStore.getState()
    expect(state.user).toBeNull()
    expect(state.token).toBeNull()
    expect(state.isAuthenticated).toBe(false)
    expect(state.loading).toBe(false)
    expect(state.error).toBeNull()
  })

  it('sets user on login', () => {
    const mockUser = {
      id: 'user-1',
      email: 'test@example.com',
      username: 'testuser',
    }

    act(() => {
      useAuthStore.getState().login(mockUser, 'mock-token')
    })

    const state = useAuthStore.getState()
    expect(state.user).toEqual(mockUser)
    expect(state.token).toBe('mock-token')
    expect(state.isAuthenticated).toBe(true)
  })

  it('clears user on logout', () => {
    const mockUser = {
      id: 'user-1',
      email: 'test@example.com',
      username: 'testuser',
    }

    act(() => {
      useAuthStore.getState().login(mockUser, 'mock-token')
    })

    act(() => {
      useAuthStore.getState().logout()
    })

    const state = useAuthStore.getState()
    expect(state.user).toBeNull()
    expect(state.token).toBeNull()
    expect(state.isAuthenticated).toBe(false)
  })

  it('sets loading state', () => {
    act(() => {
      useAuthStore.getState().setLoading(true)
    })

    const state = useAuthStore.getState()
    expect(state.loading).toBe(true)

    act(() => {
      useAuthStore.getState().setLoading(false)
    })

    expect(useAuthStore.getState().loading).toBe(false)
  })

  it('sets error state', () => {
    const errorMessage = 'Authentication failed'

    act(() => {
      useAuthStore.getState().setError(errorMessage)
    })

    const state = useAuthStore.getState()
    expect(state.error).toBe(errorMessage)

    act(() => {
      useAuthStore.getState().clearError()
    })

    expect(useAuthStore.getState().error).toBeNull()
  })

  it('updates user information', () => {
    const mockUser = {
      id: 'user-1',
      email: 'test@example.com',
      username: 'testuser',
    }

    act(() => {
      useAuthStore.getState().login(mockUser, 'mock-token')
    })

    const updatedUser = {
      ...mockUser,
      username: 'updateduser',
    }

    act(() => {
      useAuthStore.getState().updateUser(updatedUser)
    })

    const state = useAuthStore.getState()
    expect(state.user).toEqual(updatedUser)
  })

  it('persists token to localStorage', () => {
    const mockToken = 'mock-jwt-token'

    act(() => {
      useAuthStore.getState().login(
        {
          id: 'user-1',
          email: 'test@example.com',
          username: 'testuser',
        },
        mockToken
      )
    })

    expect(localStorage.getItem('token')).toBe(mockToken)
  })

  it('removes token from localStorage on logout', () => {
    const mockToken = 'mock-jwt-token'

    act(() => {
      useAuthStore.getState().login(
        {
          id: 'user-1',
          email: 'test@example.com',
          username: 'testuser',
        },
        mockToken
      )
    })

    act(() => {
      useAuthStore.getState().logout()
    })

    expect(localStorage.getItem('token')).toBeNull()
  })

  it('checks authentication status correctly', () => {
    expect(useAuthStore.getState().isAuthenticated).toBe(false)

    act(() => {
      useAuthStore.getState().login(
        {
          id: 'user-1',
          email: 'test@example.com',
          username: 'testuser',
        },
        'mock-token'
      )
    })

    expect(useAuthStore.getState().isAuthenticated).toBe(true)
  })
})
