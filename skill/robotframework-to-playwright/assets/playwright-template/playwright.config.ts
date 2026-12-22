import { defineConfig, devices } from '@playwright/test';
import { guardedUrl, optional } from './support/env';

export default defineConfig({
  testDir: './tests',
  forbidOnly: true,
  retries: 0,
  fullyParallel: false,
  reporter: [['list'], ['html', { open: 'never' }]],
  expect: { timeout: 5_000 },
  use: {
    baseURL: guardedUrl(optional('BASE_URL', 'http://127.0.0.1:8123')),
    actionTimeout: 5_000,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});
