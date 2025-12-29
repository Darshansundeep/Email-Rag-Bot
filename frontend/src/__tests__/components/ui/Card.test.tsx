import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { Card } from '@/components/ui'

describe('Card Component', () => {
  it('renders card with title and children', () => {
    render(
      <Card title="Test Card">
        <p>Card content</p>
      </Card>
    )
    expect(screen.getByText('Test Card')).toBeInTheDocument()
    expect(screen.getByText('Card content')).toBeInTheDocument()
  })

  it('applies variant classes correctly', () => {
    const { container } = render(
      <Card title="Test" variant="outlined">
        Content
      </Card>
    )
    const card = container.querySelector('.card')
    expect(card).toHaveClass('card-outlined')
  })

  it('renders footer when footer prop is provided', () => {
    render(
      <Card title="Test" footer="Footer content">
        Content
      </Card>
    )
    expect(screen.getByText('Footer content')).toBeInTheDocument()
  })

  it('calls onAction when action button is clicked', () => {
    const handleAction = vi.fn()
    render(
      <Card
        title="Test"
        actionLabel="Action"
        onAction={handleAction}
      >
        Content
      </Card>
    )
    fireEvent.click(screen.getByText('Action'))
    expect(handleAction).toHaveBeenCalledTimes(1)
  })

  it('is clickable when onClick is provided', () => {
    const handleClick = vi.fn()
    render(
      <Card title="Test" onClick={handleClick}>
        Content
      </Card>
    )
    const card = screen.getByText('Test').closest('.card')
    fireEvent.click(card!)
    expect(handleClick).toHaveBeenCalledTimes(1)
  })

  it('applies custom className', () => {
    const { container } = render(
      <Card title="Test" className="custom-class">
        Content
      </Card>
    )
    const card = container.querySelector('.card')
    expect(card).toHaveClass('custom-class')
  })

  it('shows loading state when loading is true', () => {
    const { container } = render(
      <Card title="Test" loading>
        Content
      </Card>
    )
    const card = container.querySelector('.card')
    expect(card).toHaveClass('card-loading')
  })

  it('renders icon when icon prop is provided', () => {
    render(
      <Card
        title="Test"
        icon={<span data-testid="icon">📧</span>}
      >
        Content
      </Card>
    )
    expect(screen.getByTestId('icon')).toBeInTheDocument()
  })

  it('displays badge when badge prop is provided', () => {
    render(
      <Card title="Test" badge="New">
        Content
      </Card>
    )
    expect(screen.getByText('New')).toBeInTheDocument()
  })
})
