import type { Page } from '@playwright/test';
import { check } from '../support/evidence';

const SRC = 'Resources/login.resource';

export class LoginPage {
  constructor(private readonly page: Page) {}

  async open() {
    await this.page.goto('/login');
  }

  async submit(user: string, password: string) {
    await this.page.locator('#username').fill(user);
    await this.page.locator('#password').fill(password);
    await this.page.locator('#submit').click();
  }

  async logIn(user: string, password: string) {
    await this.submit(user, password);
    await this.greetingShouldName(user);
  }

  async greetingShouldName(user: string) {
    const greeting = this.page.locator('#greeting');
    await check(`${SRC}/greeting-should-name#1`, async (expect) => {
      await expect(greeting).toBeVisible();
    });
    await check(`${SRC}/greeting-should-name#2`, async (expect) => {
      await expect(greeting).toHaveText(`Welcome, ${user}`);
    });
  }

  async loginShouldFailWith(user: string, password: string, message: string) {
    await this.open();
    await this.submit(user, password);
    const error = this.page.locator("xpath=//p[@id='error']");
    await check(`${SRC}/login-should-fail-with#1`, async (expect) => {
      await expect(error).toBeVisible();
    });
    await check(`${SRC}/login-should-fail-with#2`, async (expect) => {
      await expect(error).toHaveText(message);
    });
    await check(`${SRC}/login-should-fail-with#3`, async (expect) => {
      await expect(this.page.locator('#greeting')).toHaveCount(0);
    });
  }
}
