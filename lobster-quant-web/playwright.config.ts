import { defineConfig, devices } from '@playwright/test'
import { apiUrl, stateDir, webUrl } from './e2e/support/servers'

/**
 * Playwright configuration for Lobster Quant E2E tests.
 *
 * The tests drive the real application. The financial workflows additionally
 * need the real backend, so Playwright starts both servers and a developer and
 * CI exercise the same wiring.
 *
 * E2E_START_SERVERS  "0" reuses servers that are already running (default "1")
 * E2E_WEB_COMMAND    command that serves the web application (default npm run dev)
 * @see https://playwright.dev/docs/test-configuration
 */
const startServers = process.env.E2E_START_SERVERS !== '0'
const webPort = new URL(webUrl).port || '3000'
const apiPort = new URL(apiUrl).port || '8001'

export default defineConfig({
  testDir: './e2e',
  /* Run tests in files in parallel */
  fullyParallel: true,
  /* Fail the build on CI if you accidentally left test.only in the source code. */
  forbidOnly: !!process.env.CI,
  /* Avoid SQLite write contention between financial browser scenarios. */
  workers: process.env.CI ? 1 : undefined,
  /* Reporter to use. See https://playwright.dev/docs/test-reporters */
  reporter: process.env.CI ? [['line'], ['html', { open: 'never' }]] : [['html', { open: 'never' }]],
  /* Shared settings for all the projects below. See https://playwright.dev/docs/api/class-testoptions. */
  use: {
    /* Base URL to use in actions like `await page.goto('/')`. */
    baseURL: webUrl,

    trace: 'retain-on-failure',
  },

  /* Configure projects for major browsers */
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'firefox',
      use: { ...devices['Desktop Firefox'] },
    },
    {
      name: 'webkit',
      use: { ...devices['Desktop Safari'] },
    },
    /* Test against mobile viewports. */
    {
      name: 'Mobile Chrome',
      use: { ...devices['Pixel 5'] },
    },
    {
      name: 'Mobile Safari',
      use: { ...devices['iPhone 12'] },
    },
  ],

  /* Run the application and the API before starting the tests */
  webServer: startServers
    ? [
        {
          name: 'api',
          command: 'python tools/e2e/serve_api.py',
          cwd: '..',
          url: `${apiUrl}/api/health/ready`,
          env: { E2E_API_PORT: apiPort, E2E_DATA_DIR: stateDir },
          reuseExistingServer: false,
          timeout: 120_000,
        },
        {
          name: 'web',
          command: process.env.E2E_WEB_COMMAND || `npm run dev -- --port ${webPort}`,
          url: webUrl,
          env: { NEXT_PUBLIC_API_URL: apiUrl },
          reuseExistingServer: false,
          timeout: 120_000,
        },
      ]
    : undefined,
})
