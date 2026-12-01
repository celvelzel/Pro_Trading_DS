import { test, expect } from '@playwright/test'

test.describe('Backtest Page', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/backtest')
  })

  test('should display backtest title', async ({ page }) => {
    await expect(page.locator('h1')).toHaveText('Strategy Backtest')
  })

  test('should display backtest parameters card', async ({ page }) => {
    await expect(page.getByRole('button', { name: 'Advanced Parameters' })).toBeVisible()
  })

  test('should have symbol input field', async ({ page }) => {
    await expect(page.getByLabel('Stock Symbol', { exact: true })).toBeVisible()
  })

  test('should offer an advanced start date', async ({ page }) => {
    await page.getByRole('button', { name: 'Advanced Parameters' }).click()
    await expect(page.getByLabel('Start Date')).toBeVisible()
  })

  test('should offer an advanced end date', async ({ page }) => {
    await page.getByRole('button', { name: 'Advanced Parameters' }).click()
    await expect(page.getByLabel('End Date')).toBeVisible()
  })

  test('should have run backtest button', async ({ page }) => {
    await expect(page.locator('button:has-text("Run Backtest")')).toBeVisible()
  })

  test('should allow symbol input', async ({ page }) => {
    const input = page.getByLabel('Stock Symbol', { exact: true })
    await input.fill('AAPL')
    await expect(input).toHaveValue('AAPL')
  })

  test('should allow multi-symbol portfolio input', async ({ page }) => {
    await page.getByRole('tab', { name: 'Portfolio' }).click()
    await expect(page.getByLabel('Stock Symbols (comma-separated)')).toBeVisible()
  })
})
