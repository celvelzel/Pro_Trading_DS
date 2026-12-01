import { test as base } from '@playwright/test'

export { expect } from '@playwright/test'

export const test = base.extend<{ noLiveOptions: void }>({
  noLiveOptions: [async ({ context }, use) => {
    // Options chains bypass the synthetic OHLCV provider.
    await context.route('**/api/stocks/*/options', route => route.abort())
    await use()
  }, { auto: true }],
})
