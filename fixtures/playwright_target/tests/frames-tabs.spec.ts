import { test } from '@playwright/test';
import { check, rf } from '../support/evidence';

const SRC = 'Suite/frames_tabs.robot';

test.beforeEach(async ({ page }) => {
  await page.goto('/frames');
});

test('Text Inside Iframe', rf(`${SRC}::Text Inside Iframe`, ['ID-401']), async ({ page }) => {
  const frame = page.frameLocator('#inner');
  await check(`${SRC}/text-inside-iframe#1`, async (expect) => {
    await expect(frame.locator('#frame-text')).toHaveText('Inside the frame');
  });
  await frame.locator('#frame-button').click();
  await check(`${SRC}/text-inside-iframe#2`, async (expect) => {
    await expect(frame.locator('#frame-text')).toHaveText('Frame clicked');
  });
});

test('Link Opens New Tab', rf(`${SRC}::Link Opens New Tab`, ['ID-402']), async ({ page, context }) => {
  const opened = context.waitForEvent('page');
  await page.locator('#new-tab').click();
  const tab = await opened;
  await check(`${SRC}/link-opens-new-tab#1`, async (expect) => {
    await expect(tab.locator('#tab-title')).toBeVisible();
  });
  await check(`${SRC}/link-opens-new-tab#2`, async (expect) => {
    await expect(tab.locator('#tab-title')).toHaveText('Second tab');
  });
  await tab.close();
  await check(`${SRC}/link-opens-new-tab#3`, async (expect) => {
    await expect(page).toHaveTitle('Frames');
  });
});

test('Late Content', rf(`${SRC}::Late Content`, ['ID-403']), async ({ page }) => {
  const late = page.locator('#late');
  await check(`${SRC}/late-content#1`, async (expect) => {
    await expect(late).toBeHidden();
  });
  await check(`${SRC}/late-content#2`, async (expect) => {
    await expect(late).toBeVisible({ timeout: 3_000 });
  });
  await check(`${SRC}/late-content#3`, async (expect) => {
    await expect(late).toBeVisible();
  });
  const visible = await late.isVisible();
  await check(`${SRC}/late-content#4`, async (expect) => {
    expect(visible).toBe(true);
  });
});
