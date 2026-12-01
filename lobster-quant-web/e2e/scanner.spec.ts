import { test, expect } from '@playwright/test'

test.describe('Scanner Page', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/scanner')
  })

  test('should display scanner title', async ({ page }) => {
    await expect(page.locator('h1')).toHaveText('Stock Scanner')
  })

  test('should display scan parameters card', async ({ page }) => {
    await expect(page.locator('text=Scan Parameters')).toBeVisible()
  })

  test('should have market selection dropdown', async ({ page }) => {
    await expect(page.getByRole('main').getByText('Market', { exact: true })).toBeVisible()
  })

  test('should have minimum score slider', async ({ page }) => {
    await expect(page.locator('text=Minimum Score')).toBeVisible()
  })

  test('should have scan button', async ({ page }) => {
    await expect(page.locator('button:has-text("Scan")')).toBeVisible()
  })

  test('should allow market selection', async ({ page }) => {
    // Click the market selector
    await page.getByRole('main').getByRole('combobox').click()
    
    // Check that options are visible
    await expect(page.getByRole('option', { name: 'US Stocks', exact: true })).toBeVisible()
    await expect(page.getByRole('option', { name: 'HK Stocks', exact: true })).toBeVisible()
    await expect(page.getByRole('option', { name: 'A-Shares', exact: true })).toBeVisible()
  })

  test('should allow score adjustment', async ({ page }) => {
    // The slider should be present
    const slider = page.getByRole('slider')
    await expect(slider).toBeVisible()
  })
})
