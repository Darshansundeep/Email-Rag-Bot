import { describe, it, expect, vi } from 'vitest'
import { render, screen, fireEvent } from '@testing-library/react'
import { Modal } from '@/components/ui'

describe('Modal Component', () => {
  it('does not render when isOpen is false', () => {
    render(
      <Modal isOpen={false} onClose={vi.fn()}>
        <p>Modal content</p>
      </Modal>
    )
    expect(screen.queryByText('Modal content')).not.toBeInTheDocument()
  })

  it('renders when isOpen is true', () => {
    render(
      <Modal isOpen={true} onClose={vi.fn()}>
        <p>Modal content</p>
      </Modal>
    )
    expect(screen.getByText('Modal content')).toBeInTheDocument()
  })

  it('calls onClose when backdrop is clicked', () => {
    const handleClose = vi.fn()
    render(
      <Modal isOpen={true} onClose={handleClose}>
        <p>Modal content</p>
      </Modal>
    )
    const backdrop = screen.getByText('Modal content').closest('.modal-backdrop')
    fireEvent.click(backdrop!)
    expect(handleClose).toHaveBeenCalledTimes(1)
  })

  it('calls onClose when Escape key is pressed', () => {
    const handleClose = vi.fn()
    render(
      <Modal isOpen={true} onClose={handleClose}>
        <p>Modal content</p>
      </Modal>
    )
    fireEvent.keyDown(document, { key: 'Escape' })
    expect(handleClose).toHaveBeenCalledTimes(1)
  })

  it('renders title when title prop is provided', () => {
    render(
      <Modal isOpen={true} onClose={vi.fn()} title="Modal Title">
        <p>Content</p>
      </Modal>
    )
    expect(screen.getByText('Modal Title')).toBeInTheDocument()
  })

  it('renders footer when footer prop is provided', () => {
    render(
      <Modal
        isOpen={true}
        onClose={vi.fn()}
        footer={<button>Close</button>}
      >
        <p>Content</p>
      </Modal>
    )
    expect(screen.getByText('Close')).toBeInTheDocument()
  })

  it('applies size classes correctly', () => {
    const { container } = render(
      <Modal isOpen={true} onClose={vi.fn()} size="large">
        <p>Content</p>
      </Modal>
    )
    const modal = container.querySelector('.modal')
    expect(modal).toHaveClass('modal-large')
  })

  it('does not close when closeOnBackdropClick is false', () => {
    const handleClose = vi.fn()
    render(
      <Modal
        isOpen={true}
        onClose={handleClose}
        closeOnBackdropClick={false}
      >
        <p>Modal content</p>
      </Modal>
    )
    const backdrop = screen.getByText('Modal content').closest('.modal-backdrop')
    fireEvent.click(backdrop!)
    expect(handleClose).not.toHaveBeenCalled()
  })

  it('applies custom className', () => {
    const { container } = render(
      <Modal isOpen={true} onClose={vi.fn()} className="custom-modal">
        <p>Content</p>
      </Modal>
    )
    const modal = container.querySelector('.modal')
    expect(modal).toHaveClass('custom-modal')
  })

  it('renders close button when showCloseButton is true', () => {
    render(
      <Modal isOpen={true} onClose={vi.fn()} showCloseButton={true}>
        <p>Content</p>
      </Modal>
    )
    const closeButton = screen.getByRole('button', { name: /close/i })
    expect(closeButton).toBeInTheDocument()
  })

  it('calls onClose when close button is clicked', () => {
    const handleClose = vi.fn()
    render(
      <Modal isOpen={true} onClose={handleClose} showCloseButton={true}>
        <p>Content</p>
      </Modal>
    )
    const closeButton = screen.getByRole('button', { name: /close/i })
    fireEvent.click(closeButton)
    expect(handleClose).toHaveBeenCalledTimes(1)
  })
})
