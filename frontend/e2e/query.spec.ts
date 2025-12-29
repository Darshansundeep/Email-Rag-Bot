import { test, expect } from '@playwright/test'

test.describe('Query Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Login before each test
    await page.goto('http://localhost:3000/login')
    await page.fill('input[type="email"]', 'test@example.com')
    await page.fill('input[type="password"]', 'password123')
    await page.click('button[type="submit"]')
    await page.waitForURL('http://localhost:3000/dashboard')
  })

  test('should display query page', async ({ page }) => {
    await page.goto('http://localhost:3000/query')

    await expect(page.locator('h1')).toContainText('Query')
    await expect(page.locator('input[placeholder*="query"]')).toBeVisible()
    await expect(page.locator('button[type="submit"]')).toBeVisible()
  })

  test('should submit query and display results', async ({ page }) => {
    await page.goto('http://localhost:3000/query')

    await page.fill('input[placeholder*="query"]', 'Find emails about budget')
    await page.click('button[type="submit"]')

    // Wait for loading to complete
    await expect(page.locator('.loading')).not.toBeVisible()

    // Check for results
    await expect(page.locator('.email-result')).toHaveCount(5)
    await expect(page.locator('.email-result').first()).toContainText('budget')
  })

  test('should display loading state while processing', async ({ page }) => {
    await page.goto('http://localhost:3000/query')

    await page.fill('input[placeholder*="query"]', 'Test query')
    await page.click('button[type="submit"]')

    await expect(page.locator('.loading')).toBeVisible()
    await expect(page.locator('.loading')).toContainText('Processing query')
  })

  test('should display error message on failed query', async ({ page, context }) => {
    // Mock API to return error
    await context.route('**/api/query/process', route => {
      route.fulfill({
        status: 500,
        contentType: 'application/json',
        body: JSON.stringify({ error: 'Internal server error' }),
      })
    })

    await page.goto('http://localhost:3000/query')

    await page.fill('input[placeholder*="query"]', 'Test query')
    await page.click('button[type="submit"]')

    await expect(page.locator('.error')).toBeVisible()
    await expect(page.locator('.error')).toContainText('Failed to process query')
  })

  test('should filter results by date range', async ({ page }) => {
    await page.goto('http://localhost:3000/query')

    await page.fill('input[placeholder*="query"]', 'Test query')
    await page.fill('input[type="date"][placeholder*="from"]', '2024-01-01')
    await page.fill('input[type="date"][placeholder*="to"]', '2024-12-31')
    await page.click('button[type="submit"]')

    await expect(page.locator('.loading')).not.toBeVisible()
    await expect(page.locator('.email-result')).toHaveCount(3)
  })

  test('should filter results by sender', async ({ page }) => {
    await page.goto('http://localhost:3000/query')

    await page.fill('input[placeholder*="query"]', 'Test query')
    await page.fill('input[placeholder*="sender"]', 'john@example.com')
    await page.click('button[type="submit"]')

    await expect(page.locator('.loading')).not.toBeVisible()
    await expect(page.locator('.email-result')).toHaveCount(2)
  })

  test('should clear query results', async ({ page }) => {
    await page.goto('http://localhost:3000/query')

    await page.fill('input[placeholder*="query"]', 'Test query')
    await page.click('button[type="submit"]')

    await expect(page.locator('.loading')).not.toBeVisible()
    await expect(page.locator('.email-result')).toHaveCount(5)

    await page.click('button:has-text("Clear")')

    await expect(page.locator('.email-result')).toHaveCount(0)
  })

  test('should display email details when clicked', async ({ page }) => {
    await page.goto('http://localhost:3000/query')

    await page.fill('input[placeholder*="query"]', 'Test query')
    await page.click('button[type="submit"]')

    await expect(page.locator('.loading')).not.toBeVisible()

    // Click on first email result
    await page.click('.email-result:first-child')

    // Check for email details modal
    await expect(page.locator('.modal')).toBeVisible()
    await expect(page.locator('.modal')).toContainText('Email Details')
  })

  test('should save query to history', async ({ page }) => {
    await page.goto('http://localhost:3000/query')

    await page.fill('input[placeholder*="query"]', 'Find emails about budget')
    await page.click('button[type="submit"]')

    await expect(page.locator('.loading')).not.toBeVisible()

    // Navigate to history
    await page.click('[data-testid="history-button"]')

    // Check for saved query
    await expect(page.locator('.history-item')).toHaveCount(1)
    await expect(page.locator('.history-item')).toContainText('Find emails about budget')
  })
})

test.describe('Query History', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:3000/login')
    await page.fill('input[type="email"]', 'test@example.com')
    await page.fill('input[type="password"]', 'password123')
    await page.click('button[type="submit"]')
    await page.waitForURL('http://localhost:3000/dashboard')
  })

  test('should display query history', async ({ page }) => {
    await page.goto('http://localhost:3000/query')
    await page.click('[data-testid="history-button"]')

    await expect(page.locator('h2')).toContainText('Query History')
    await expect(page.locator('.history-item')).toBeVisible()
  })

  test('should allow rerunning previous queries', async ({ page }) => {
    await page.goto('http://localhost:3000/query')
    await page.click('[data-testid="history-button"]')

    // Click on history item
    await page.click('.history-item:first-child')

    // Check query is populated
    const queryInput = page.locator('input[placeholder*="query"]')
    await expect(queryInput).toHaveValue('Find emails about budget')
  })

  test('should allow clearing history', async ({ page }) => {
    await page.goto('http://localhost:3000/query')
    await page.click('[data-testid="history-button"]')

    await page.click('button:has-text("Clear History")')

    await expect(page.locator('.history-item')).toHaveCount(0)
  })
})
