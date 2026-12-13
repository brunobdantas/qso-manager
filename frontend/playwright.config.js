import { defineConfig, devices } from '@playwright/test'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

// Smoke tests run the real FastAPI backend serving the built frontend
// (`npm run build` first), with an isolated, empty data directory so that
// no personal logbook data or credentials are ever touched.
const port = Number(process.env.E2E_PORT || 8765)
const python = process.env.PYTHON || 'python'
const dataDir =
  process.env.QSO_MANAGER_DATA_DIR || mkdtempSync(join(tmpdir(), 'qso-e2e-'))

export default defineConfig({
  testDir: './e2e',
  timeout: 60_000,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : 'list',
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    trace: 'retain-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: {
        ...devices['Desktop Chrome'],
        ...(process.env.PLAYWRIGHT_CHROME_CHANNEL
          ? { channel: process.env.PLAYWRIGHT_CHROME_CHANNEL }
          : {}),
      },
    },
  ],
  webServer: {
    command: `${python} -m uvicorn app.main:app --host 127.0.0.1 --port ${port}`,
    cwd: '../backend',
    url: `http://127.0.0.1:${port}/api/health`,
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
    env: { QSO_MANAGER_DATA_DIR: dataDir },
  },
})
