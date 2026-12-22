import { test } from '@playwright/test';
import { check, rf } from '../support/evidence';

const SRC = 'Suite/known_failure.robot';

test('Heading Has Old Text', rf(`${SRC}::Heading Has Old Text`, ['known-bug', 'ID-601']), async ({ page }) => {
  await page.goto('/login');
  await check(`${SRC}/heading-has-old-text#1`, async (expect) => {
    await expect(page).toHaveTitle('Login');
  });
  await check(`${SRC}/heading-has-old-text#2`, async (expect) => {
    await expect(page.locator('h1')).toHaveText('Log in to continue');
  });
  await check(`${SRC}/heading-has-old-text#3`, async (expect) => {
    await expect(page.locator('#error')).toHaveCount(0);
  });
});
