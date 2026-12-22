import { test } from '@playwright/test';
import { LoginPage } from '../pages/login.page';
import { rf } from '../support/evidence';

const SRC = 'Suite/invalid_login.robot';
const REQUIRED = 'Username and password are required';
const CASES = [
  { name: 'Wrong Password', id: 'ID-201', rows: [['demo', 'wrong', 'Invalid credentials']] },
  { name: 'Unknown User', id: 'ID-202', rows: [['ghost', 'whatever', 'Invalid credentials']] },
  { name: 'Missing Fields', id: 'ID-203', rows: [['', 'x', REQUIRED], ['demo', '', REQUIRED]] },
] as const;

for (const { name, id, rows } of CASES) {
  test(name, rf(`${SRC}::${name}`, ['negative', id]), async ({ page }) => {
    for (const [user, password, message] of rows) {
      await new LoginPage(page).loginShouldFailWith(user, password, message);
    }
  });
}
