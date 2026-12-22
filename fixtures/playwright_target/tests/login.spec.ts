import { test } from '@playwright/test';
import { LoginPage } from '../pages/login.page';
import { check, cleanup, rf } from '../support/evidence';
import { optional, required } from '../support/env';

const SRC = 'Suite/login.robot';

test.beforeEach(async ({ page }) => {
  await new LoginPage(page).open();
});

test.afterEach(async ({ page }) => {
  await cleanup(async () => {
    await page.locator('#logout').click();
  });
});

test('Valid Login Shows Greeting', rf(`${SRC}::Valid Login Shows Greeting`, ['login', 'smoke', 'ID-101']), async ({ page }) => {
  await new LoginPage(page).logIn(optional('APP_USERNAME', 'demo'), required('APP_PASSWORD'));
  await check(`${SRC}/valid-login-shows-greeting#1`, async (expect) => {
    await expect(page).toHaveTitle('Dashboard');
  });
  await check(`${SRC}/valid-login-shows-greeting#2`, async (expect) => {
    await expect(page.locator('#admin-link')).toHaveCount(0);
  });
});

test('Admin Sees Admin Link', rf(`${SRC}::Admin Sees Admin Link`, ['login', 'ID-102']), async ({ page }) => {
  await new LoginPage(page).logIn('admin', required('APP_ADMIN_PASSWORD'));
  await check(`${SRC}/admin-sees-admin-link#1`, async (expect) => {
    await expect(page.locator('#admin-link')).toBeAttached();
  });
  await check(`${SRC}/admin-sees-admin-link#2`, async (expect) => {
    await expect(page.locator('#greeting')).toContainText('admin');
  });
});
