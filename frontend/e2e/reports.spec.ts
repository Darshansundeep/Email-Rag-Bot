import { test, expect } from '@playwright/test'

test.describe('Reports Flow', () => {
  test.beforeEach(async ({ page }) => {
    // Login before each test
    await page.goto('http://localhost:3000/login')
    await page.fill('input[type="email"]', 'test@example.com')
    await page.fill('input[type="password"]', 'password123')
    await page.click('button[type="submit"]')
    await page.waitForURL('http://localhost:3000/dashboard')
  })

  test('should display reports page', async ({ page }) => {
    await page.goto('http://localhost:3000/reports')

    await expect(page.locator('h1')).toContainText('Reports')
    await expect(page.locator('button:has-text("Generate Report")')).toBeVisible()
  })

  test('should generate Excel report', async ({ page }) => {
    await page.goto('http://localhost:3000/reports')

    await page.click('button:has-text("Generate Report")')

    // Wait for modal
    await expect(page.locator('.modal')).toBeVisible()

    // Select report type
    await page.selectOption('select[name="report_type"]', 'excel')

    // Set date range
    await page.fill('input[name="date_from"]', '2024-01-01')
    await page.fill('input[name="date_to"]', '2024-12-31')

    // Submit
    await page.click('button:has-text("Generate")')

    // Wait for report generation
    await expect(page.locator('.loading')).not.toBeVisible()

    // Check for success message
    await expect(page.locator('.success')).toBeVisible()
    await expect(page.locator('.success')).toContainText('Report generated successfully')
  })

  test('should generate PDF report', async ({ page }) => {
    await page.goto('http://localhost:3000/reports')

    await page.click('button:has-text("Generate Report")')

    await expect(page.locator('.modal')).toBeVisible()

    await page.selectOption('select[name="report_type"]', 'pdf')
    await page.fill('input[name="date_from"]', '2024-01-01')
    await page.fill('input[name="date_to"]', '2024-12-31')
    await page.click('button:has-text("Generate")')

    await expect(page.locator('.loading')).not.toBeVisible()
    await expect(page.locator('.success')).toBeVisible()
  })

  test('should display list of reports', async ({ page }) => {
    await page.goto('http://localhost:3000/reports')

    await expect(page.locator('.report-card')).toHaveCount(3)

    const firstReport = page.locator('.report-card').first()
    await expect(firstReport.locator('.report-title')).toBeVisible()
    await expect(firstReport.locator('.report-type')).toBeVisible()
    await expect(firstReport.locator('.report-date')).toBeVisible()
  })

  test('should download report', async ({ page, context }) => {
    // Setup download handler
    const downloadPromise = page.waitForEvent('download')

    await page.goto('http://localhost:3000/reports')

    // Click download button on first report
    await page.click('.report-card:first-child .download-button')

    const download = await downloadPromise
    expect(download.suggestedFilename()).toMatch(/\.(xlsx|pdf|pptx)$/)
  })

  test('should delete report', async ({ page }) => {
    await page.goto('http://localhost:3000/reports')

    const initialCount = await page.locator('.report-card').count()

    // Click delete button on first report
    await page.click('.report-card:first-child .delete-button')

    // Confirm deletion
    await page.click('button:has-text("Confirm")')

    // Wait for deletion
    await expect(page.locator('.report-card')).toHaveCount(initialCount - 1)
  })

  test('should filter reports by type', async ({ page }) => {
    await page.goto('http://localhost:3000/reports')

    await page.selectOption('select[name="filter_type"]', 'excel')

    await expect(page.locator('.report-card')).toHaveCount(2)
  })

  test('should filter reports by date range', async ({ page }) => {
    await page.goto('http://localhost:3000/reports')

    await page.fill('input[name="filter_from"]', '2024-01-01')
    await page.fill('input[name="filter_to"]', '2024-06-30')
    await page.click('button:has-text("Apply Filter")')

    await expect(page.locator('.report-card')).toHaveCount(1)
  })

  test('should schedule report generation', async ({ page }) => {
    await page.goto('http://localhost:3000/reports')

    await page.click('button:has-text("Schedule Report")')

    await expect(page.locator('.modal')).toBeVisible()

    // Select report type
    await page.selectOption('select[name="report_type"]', 'excel')

    // Set frequency
    await page.selectOption('select[name="frequency"]', 'daily')

    // Set time
    await page.fill('input[type="time"]', '09:00')

    // Submit
    await page.click('button:has-text("Schedule")')

    await expect(page.locator('.success')).toBeVisible()
    await expect(page.locator('.success')).toContainText('Report scheduled successfully')
  })

  test('should display scheduled reports', async ({ page }) => {
    await page.goto('http://localhost:3000/reports')

    await page.click('button:has-text("Scheduled Reports")')

    await expect(page.locator('.scheduled-report')).toBeVisible()
    await expect(page.locator('.scheduled-report')).toHaveCount(2)
  })

  test('should cancel scheduled report', async ({ page }) => {
    await page.goto('http://localhost:3000/reports')

    await page.click('button:has-text("Scheduled Reports")')

    const initialCount = await page.locator('.scheduled-report').count()

    // Click cancel button
    await page.click('.scheduled-report:first-child .cancel-button')

    await expect(page.locator('.scheduled-report')).toHaveCount(initialCount - 1)
  })
})
