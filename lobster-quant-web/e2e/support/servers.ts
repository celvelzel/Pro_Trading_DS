import { resolve } from 'node:path'

export const webUrl = process.env.E2E_WEB_URL || 'http://localhost:3001'
export const apiUrl = process.env.E2E_API_URL || 'http://127.0.0.1:18001'

export const stateDir = resolve(process.env.E2E_DATA_DIR || '../backend/data/e2e')
export const portfolioDir = resolve(process.env.FINANCIAL_E2E_PORTFOLIO_DATA_DIR || resolve(stateDir, 'backend/data/portfolio'))
