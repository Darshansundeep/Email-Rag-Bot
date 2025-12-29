import { test, expect } from '@playwright/test'

test.describe('Authentication Flow', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:3000')
  })

  test('should display login page', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('Login')
    await expect(page.locator('input[type="email"]')).toBeVisible()
    await expect(page.locator('input[type="password"]')).toBeVisible()
    await expect(page.locator('button[type="submit"]')).toBeVisible()
  })

  test('should show error with invalid credentials', async ({ page }) => {
    await page.fill('input[type="email"]', 'invalid@example.com')
    await page.fill('input[type="password"]', 'wrongpassword')
    await page.click('button[type="submit"]')

    await expect(page.locator('.error')).toBeVisible()
    await expect(page.locator('.error')).toContainText('Invalid credentials')
  })

  test('should navigate to dashboard on successful login', async ({ page }) => {
    await page.fill('input[type="email"]', 'test@example.com')
    await page.fill('input[type="password"]', 'password123')
    await page.click('button[type="submit"]')

    await expect(page).toHaveURL('http://localhost:3000/dashboard')
    await expect(page.locator('h1')).toContainText('Dashboard')
  })

  test('should store authentication token', async ({ page, context }) => {
    await page.fill('input[type="email"]', 'test@example.com')
    await page.fill('input[type="password"]', 'password123')
    await page.click('button[type="submit"]')

    await page.waitForURL('http://localhost:3000/dashboard')

    const cookies = await context.cookies()
    const tokenCookie = cookies.find(c => c.name === 'token')
    expect(tokenCookie).toBeDefined()
  })

  test('should redirect to login when accessing protected route without auth', async ({ page }) => {
    await page.goto('http://localhost:3000/dashboard')

    await expect(page).toHaveURL('http://localhost:3000/login')
  })
})

test.describe('Registration Flow', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:3000/register')
  })

  test('should display registration form', async ({ page }) => {
    await expect(page.locator('h1')).toContainText('Register')
    await expect(page.locator('input[type="email"]')).toBeVisible()
    await expect(page.locator('input[type="text"]')).toBeVisible()
    await expect(page.locator('input[type="password"]')).toBeVisible()
  })

  test('should show validation errors for empty fields', async ({ page }) => {
    await page.click('button[type="submit"]')

    await expect(page.locator('.error')).toHaveCount(3)
  })

  test('should show error for weak password', async ({ page }) => {
    await page.fill('input[type="email"]', 'new@example.com')
    await page.fill('input[type="text"]', 'newuser')
    await page.fill('input[type="password"]', '123')
    await page.click('button[type="submit"]')

    await expect(page.locator('.error')).toContainText('Password is too weak')
  })

  test('should create account and redirect to login', async ({ page }) => {
    await page.fill('input[type="email"]', `new${Date.now()}@example.com`)
    await page.fill('input[type="text"]', 'newuser')
    await page.fill('input[type="password"]', 'StrongPassword123!')
    await page.click('button[type="submit"]')

    await expect(page).toHaveURL('http://localhost:3000/login')
  })
})

test.describe('Logout Flow', () => {
  test('should logout and redirect to login', async ({ page }) => {
    // Login first
    await page.goto('http://localhost:3000/login')
    await page.fill('input[type="email"]', 'test@example.com')
    await page.fill('input[type="password"]', 'password123')
    await page.click('button[type="submit"]')

    await page.waitForURL('http://localhost:3000/dashboard')

    // Logout
    await page.click('[data-testid="logout-button"]')

    await expect(page).toHaveURL('http://localhost:3000/login')
    await expect(page.locator('input[type="email"]')).toBeVisible()
  })

  test('should clear authentication token on logout', async ({ page, context }) => {
    // Login first
    await page.goto('http://localhost:3000/login')
    await page.fill('input[type="email"]', 'test@example.com')
    await page.fill('input[type="password"]', 'password123')
    await page.click('button[type="submit"]')

    await page.waitForURL('http://localhost:3000/dashboard')

    // Logout
    await page.click('[data-testid="logout-button"]')

    await page.waitForURL('http://localhost:3000/login')

    const cookies = await context.cookies()
    const tokenCookie = cookies.find(c => c.name === 'token')
    expect(tokenCookie).toBeUndefined()
  })
})
