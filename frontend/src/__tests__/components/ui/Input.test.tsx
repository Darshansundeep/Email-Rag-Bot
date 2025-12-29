import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { Input } from '@/components/ui'

describe('Input Component', () => {
  it('renders input with placeholder', () => {
    render(<Input placeholder="Enter text" />)
    const input = screen.getByPlaceholderText('Enter text')
    expect(input).toBeInTheDocument()
  })

  it('applies variant classes correctly', () => {
    const { container } = render(<Input variant="filled" />)
    const input = container.querySelector('input')
    expect(input).toHaveClass('input-filled')
  })

  it('applies size classes correctly', () => {
    const { container } = render(<Input size="large" />)
    const input = container.querySelector('input')
    expect(input).toHaveClass('input-large')
  })

  it('is disabled when disabled prop is true', () => {
    render(<Input disabled />)
    const input = screen.getByRole('textbox')
    expect(input).toBeDisabled()
  })

  it('calls onChange handler when value changes', () => {
    const handleChange = vi.fn()
    render(<Input onChange={handleChange} />)
    const input = screen.getByRole('textbox')
    fireEvent.change(input, { target: { value: 'test' } })
    expect(handleChange).toHaveBeenCalledTimes(1)
  })

  it('displays initial value', () => {
    render(<Input value="initial" />)
    const input = screen.getByRole('textbox') as HTMLInputElement
    expect(input.value).toBe('initial')
  })

  it('renders label when label prop is provided', () => {
    render(<Input label="Email Address" />)
    expect(screen.getByText('Email Address')).toBeInTheDocument()
  })

  it('shows error state when error prop is true', () => {
    const { container } = render(<Input error errorMessage="Required field" />)
    const input = container.querySelector('input')
    expect(input).toHaveClass('input-error')
    expect(screen.getByText('Required field')).toBeInTheDocument()
  })

  it('renders icon when icon prop is provided', () => {
    render(<Input icon={<span data-testid="icon">🔍</span>} />)
    expect(screen.getByTestId('icon')).toBeInTheDocument()
  })

  it('applies custom className', () => {
    const { container } = render(<Input className="custom-class" />)
    const input = container.querySelector('input')
    expect(input).toHaveClass('custom-class')
  })

  it('calls onFocus handler when focused', () => {
    const handleFocus = vi.fn()
    render(<Input onFocus={handleFocus} />)
    const input = screen.getByRole('textbox')
    fireEvent.focus(input)
    expect(handleFocus).toHaveBeenCalledTimes(1)
  })

  it('calls onBlur handler when blurred', () => {
    const handleBlur = vi.fn()
    render(<Input onBlur={handleBlur} />)
    const input = screen.getByRole('textbox')
    fireEvent.blur(input)
    expect(handleBlur).toHaveBeenCalledTimes(1)
  })

  it('renders helper text when helperText prop is provided', () => {
    render(<Input helperText="Enter your email address" />)
    expect(screen.getByText('Enter your email address')).toBeInTheDocument()
  })

  it('supports multiline when type is textarea', () => {
    render(<Input type="textarea" />)
    const textarea = screen.getByRole('textbox')
    expect(textarea.tagName).toBe('TEXTAREA')
  })
})
