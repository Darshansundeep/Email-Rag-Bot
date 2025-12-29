import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { Button } from '@/components/ui'

describe('Button Component', () => {
  it('renders button with text', () => {
    render(<Button>Click me</Button>)
    expect(screen.getByText('Click me')).toBeInTheDocument()
  })

  it('applies variant classes correctly', () => {
    const { container } = render(<Button variant="primary">Primary</Button>)
    const button = container.querySelector('button')
    expect(button).toHaveClass('btn-primary')
  })

  it('applies size classes correctly', () => {
    const { container } = render(<Button size="large">Large</Button>)
    const button = container.querySelector('button')
    expect(button).toHaveClass('btn-large')
  })

  it('is disabled when disabled prop is true', () => {
    render(<Button disabled>Disabled</Button>)
    const button = screen.getByText('Disabled')
    expect(button).toBeDisabled()
  })

  it('calls onClick handler when clicked', () => {
    const handleClick = vi.fn()
    render(<Button onClick={handleClick}>Click me</Button>)
    fireEvent.click(screen.getByText('Click me'))
    expect(handleClick).toHaveBeenCalledTimes(1)
  })

  it('renders as link when href is provided', () => {
    render(<Button href="/test">Link</Button>)
    const link = screen.getByText('Link')
    expect(link.tagName).toBe('A')
    expect(link).toHaveAttribute('href', '/test')
  })

  it('applies custom className', () => {
    const { container } = render(<Button className="custom-class">Custom</Button>)
    const button = container.querySelector('button')
    expect(button).toHaveClass('custom-class')
  })

  it('shows loading state when loading is true', () => {
    const { container } = render(<Button loading>Loading</Button>)
    const button = container.querySelector('button')
    expect(button).toHaveClass('btn-loading')
    expect(button).toBeDisabled()
  })

  it('renders icon when icon prop is provided', () => {
    const { container } = render(
      <Button icon={<span data-testid="icon">🔍</span>}>
        Search
      </Button>
    )
    expect(screen.getByTestId('icon')).toBeInTheDocument()
  })
})
