import { test } from '@playwright/test';
import { ItemsPage } from '../pages/items.page';
import { check, rf } from '../support/evidence';

const SRC = 'Suite/items.robot';
const NAMES = ['apple', 'pear', 'plum'];

test.beforeEach(async ({ page }) => {
  await new ItemsPage(page).openAsDemo();
});

test('Add Several Items', rf(`${SRC}::Add Several Items`, ['items', 'ID-301']), async ({ page }) => {
  test.setTimeout(30_000);
  const items = new ItemsPage(page);
  for (const name of NAMES) await items.add(name);
  await check(`${SRC}/add-several-items#1`, async (expect) => {
    await expect(page.locator('#count')).toHaveText('3');
  });
  await check(`${SRC}/add-several-items#2`, async (expect) => {
    await expect(page.locator('.item .name')).toHaveText(NAMES);
  });
});

test('Delete Item', rf(`${SRC}::Delete Item`, ['items', 'ID-302']), async ({ page }) => {
  const items = new ItemsPage(page);
  const name = ItemsPage.uniqueName('temp');
  await items.add(name);
  await items.delete(name);
  await check(`${SRC}/delete-item#1`, async (expect) => {
    await expect(page.locator('#empty')).toBeVisible();
  });
});

test('Conditional Filter', rf(`${SRC}::Conditional Filter`, ['items', 'ID-303']), async ({ page }) => {
  if ((await page.locator('.item').count()) === 0) {
    await new ItemsPage(page).add('first');
  } else {
    throw new Error('A new session must start empty');
  }
  await page.locator('#filter').selectOption({ value: 'open' });
  await check(`${SRC}/conditional-filter#2`, async (expect) => {
    await expect(page.locator('#filter')).toHaveValue('open');
  });
  await page.locator('#confirm').check();
  await check(`${SRC}/conditional-filter#3`, async (expect) => {
    await expect(page.locator('#confirm')).toBeChecked();
  });
});
