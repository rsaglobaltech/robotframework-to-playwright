import { test, type Page } from '@playwright/test';
import { ItemsPage } from '../pages/items.page';
import { check, rf } from '../support/evidence';

// The original tests share one session and a suite variable, so they stay serial.
test.describe.configure({ mode: 'serial' });

const SRC = 'Suite/ordered.robot';
let page: Page;
let sharedItem: string;

test.beforeAll(async ({ browser }) => {
  page = await browser.newPage();
  await new ItemsPage(page).openAsDemo();
});

test.afterAll(async () => {
  await page.close();
});

test('Create Shared Item', rf(`${SRC}::Create Shared Item`, ['ID-501']), async () => {
  sharedItem = ItemsPage.uniqueName('shared');
  await new ItemsPage(page).add(sharedItem);
});

test('Remove Shared Item', rf(`${SRC}::Remove Shared Item`, ['ID-502']), async () => {
  await new ItemsPage(page).delete(sharedItem);
  await check(`${SRC}/remove-shared-item#1`, async (expect) => {
    await expect(page.locator('#count')).toHaveText('0');
  });
});
