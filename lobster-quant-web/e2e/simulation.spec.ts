import { test, expect } from '@playwright/test'

test.describe('Simulation Page', () => {
  test.beforeEach(async ({ page }) => {
    await Promise.all([
      page.waitForResponse(response => response.url().endsWith('/api/strategy/strategies') && response.ok()),
      page.goto('/simulation'),
    ])
  })

  test('shows the empty state until a strategy is selected', async ({ page }) => {
    await expect(page.getByRole('heading', { name: 'Simulation Dashboard' })).toBeVisible()
    await expect(page.getByRole('button', { name: 'Run All' })).toBeEnabled()
    await expect(page.getByRole('button', { name: 'Run Selected' })).toBeDisabled()
    await expect(page.getByText('Select a strategy to view trades')).toBeVisible()
  })

  test('selecting a strategy enables simulation and reveals trades and journal', async ({ page }) => {
    const strategy = page.getByRole('main').getByRole('combobox').filter({ hasText: 'Select strategy' })
    await expect(strategy).toBeEnabled()
    await strategy.click()
    await page.getByRole('option', { name: /balanced/i }).click()
    await expect(page.getByRole('button', { name: 'Run Selected' })).toBeEnabled()
    await expect(page.getByRole('tab', { name: 'Trades' })).toHaveAttribute('aria-selected', 'true')
    await expect(page.getByRole('button', { name: 'Export CSV' })).toBeVisible()
    await page.getByRole('tab', { name: 'Journal' }).click()
    await expect(page.getByRole('tabpanel', { name: 'Journal' })).toBeVisible()
  })
})
