import { test, expect } from './support/offline'

test.describe('Analysis Page', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/analysis')
  })

  test('should display analysis title', async ({ page }) => {
    await expect(page.locator('h1')).toHaveText('Stock Analysis')
  })

  test('should have symbol input field', async ({ page }) => {
    await expect(
      page.getByPlaceholder(/^Enter stock symbol/)
    ).toBeVisible()
  })

  test('should have analyze button', async ({ page }) => {
    await expect(page.locator('button:has-text("Analyze")')).toBeVisible()
  })

  test('should navigate to stock analysis on submit', async ({ page }) => {
    // Fill in the symbol
    await page
      .getByPlaceholder(/^Enter stock symbol/)
      .fill('AAPL')
    
    // Click analyze button
    await page.click('button:has-text("Analyze")')
    
    // Should navigate to the stock analysis page
    await expect(page).toHaveURL(/\/analysis\/AAPL/)
  })
})

test.describe('Analysis Detail Page', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/analysis/AAPL')
  })

  test('should display stock symbol', async ({ page }) => {
    await expect(page.locator('h1')).toHaveText('AAPL')
  })

  test('should display price information', async ({ page }) => {
    // Should show price
    await expect(page.locator('text=$')).toBeVisible()
  })

  test('should have analysis tabs', async ({ page }) => {
    await expect(page.getByRole('tab', { name: 'Overview' })).toBeVisible()
    await expect(page.getByRole('tab', { name: 'Technical' })).toBeVisible()
    await expect(page.getByRole('tab', { name: 'Options' })).toBeVisible()
    await expect(page.getByRole('tab', { name: 'Signals' })).toBeVisible()
    await expect(page.getByRole('tab', { name: 'Risk' })).toBeVisible()
  })

  test('should switch between tabs', async ({ page }) => {
    // Click Technical tab
    await page.getByRole('tab', { name: 'Technical' }).click()
    
    // Should show technical indicators
    await expect(page.getByRole('tabpanel', { name: 'Technical' }).getByText('RSI (14)', { exact: true })).toBeVisible()
    await expect(page.getByText('MACD', { exact: true })).toBeVisible()
  })

  test('should display key metrics', async ({ page }) => {
    await expect(page.locator('div').getByText('Volume', { exact: true }).and(page.locator('div'))).toBeVisible()
    await expect(page.locator('div').getByText('RSI', { exact: true }).and(page.locator('div'))).toBeVisible()
    await expect(page.locator('div').getByText('ATR %', { exact: true }).and(page.locator('div'))).toBeVisible()
    await expect(page.locator('div').getByText('Signal Score', { exact: true }).and(page.locator('div'))).toBeVisible()
  })
})
