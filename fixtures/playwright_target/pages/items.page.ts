import type { Page } from '@playwright/test';
import { check } from '../support/evidence';
import { optional, required } from '../support/env';

const SRC = 'Resources/items.resource';

export class ItemsPage {
  constructor(private readonly page: Page) {}

  async openAsDemo() {
    const user = optional('APP_USERNAME', 'demo');
    await this.page.goto('/login');
    await this.page.locator('#username').fill(user);
    await this.page.locator('#password').fill(required('APP_PASSWORD'));
    await this.page.locator('#submit').click();
    await check(`${SRC}/open-items-as-demo#1`, async (expect) => {
      await expect(this.page.locator('#greeting')).toHaveText(`Welcome, ${user}`);
    });
    await this.page.goto('/items');
  }

  item(name: string) {
    return this.page.locator(`css=.item[data-name="${name}"]`);
  }

  async add(name: string) {
    await this.page.locator('#new-item').fill(name);
    await this.page.locator('#add').click();
    await check(`${SRC}/add-item#1`, async (expect) => {
      await expect(this.item(name)).toHaveCount(1);
    });
  }

  async delete(name: string) {
    await this.item(name).locator('.delete').click();
    await check(`${SRC}/delete-item-name#1`, async (expect) => {
      await expect(this.item(name)).toHaveCount(0);
    });
  }

  static uniqueName(prefix: string) {
    return `${prefix}-${crypto.randomUUID().slice(0, 8)}`;
  }
}
