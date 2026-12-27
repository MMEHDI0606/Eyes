import { expect, test } from '@playwright/test';

import { API } from './fixtures';

test('23. Signing up posts the address and asks the reader to confirm by email', async ({ page }) => {
  let sent: unknown;
  await page.route(`${API}/api/subscribe`, (route) => {
    sent = route.request().postDataJSON();
    return route.fulfill({ status: 202, headers: { 'access-control-allow-origin': '*' } });
  });
  await page.goto('/subscribe');
  await expect(page.getByRole('listitem')).toHaveCount(4);
  await page.getByRole('textbox', { name: 'Email address' }).fill('reader@example.org');
  await page.getByRole('button', { name: 'Subscribe' }).click();
  await expect(page.getByRole('status')).toContainText('Check your inbox');
  expect(sent).toEqual({ email: 'reader@example.org' });
  await expect(page.getByRole('textbox')).toHaveCount(0);
});

for (const [status, text] of [
  [422, 'That does not look like an email address.'],
  [429, 'Too many people signed up today. Try again tomorrow.'],
  [502, 'The sign-up could not be sent. Try again in a moment.'],
] as const) {
  test(`23. A sign-up the API answers with ${status} says why and keeps the form`, async ({ page }) => {
    await page.route(`${API}/api/subscribe`, (route) =>
      route.fulfill({ status, headers: { 'access-control-allow-origin': '*' } }),
    );
    await page.goto('/subscribe');
    await page.getByRole('textbox', { name: 'Email address' }).fill('reader');
    await page.getByRole('textbox', { name: 'Email address' }).press('Enter');
    await expect(page.getByRole('alert')).toHaveText(text);
    await expect(page.getByRole('textbox', { name: 'Email address' })).toHaveValue('reader');
  });
}

test('24. A confirmation link confirms the address, and an unknown one says so', async ({ page }) => {
  const posted: string[] = [];
  await page.route(`${API}/api/subscribe/confirm*`, (route) => {
    posted.push(`${route.request().method()} ${new URL(route.request().url()).search}`);
    const known = route.request().url().endsWith('token=good');
    return route.fulfill({ status: known ? 204 : 404, headers: { 'access-control-allow-origin': '*' } });
  });
  await page.goto('/subscribe?confirm=good');
  await expect(page.getByRole('status')).toContainText('You are subscribed.');
  await expect(page.getByRole('textbox')).toHaveCount(0);
  await page.goto('/subscribe?confirm=old');
  await expect(page.getByRole('alert')).toContainText('This link is no longer valid.');
  expect(posted).toEqual(['POST ?token=good', 'POST ?token=old']);
});

test('24. An unsubscribe link asks first, then unsubscribes', async ({ page }) => {
  const posted: string[] = [];
  await page.route(`${API}/api/unsubscribe*`, (route) => {
    posted.push(new URL(route.request().url()).search);
    return route.fulfill({ status: 204, headers: { 'access-control-allow-origin': '*' } });
  });
  await page.goto('/subscribe?unsubscribe=abc');
  await expect(page.getByText('Stop the daily issue for this address?')).toBeVisible();
  expect(posted).toEqual([]);
  await page.getByRole('button', { name: 'Unsubscribe' }).click();
  await expect(page.getByRole('status')).toContainText('You are unsubscribed.');
  expect(posted).toEqual(['?token=abc']);
});

test('24. The newsletter page is in the menu, fits the window and shows focus', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('navigation').getByRole('link', { name: 'Newsletter' }).click();
  await expect(page).toHaveURL('/subscribe');
  await expect(page.getByRole('heading', { level: 1, name: 'The daily issue' })).toBeVisible();
  const right = await page.getByRole('main').evaluate((el) => el.getBoundingClientRect().right);
  expect(right).toBeLessThanOrEqual(page.viewportSize()!.width);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
    page.viewportSize()!.width,
  );
  await page.getByRole('textbox', { name: 'Email address' }).focus();
  await page.keyboard.press('Tab');
  await page.keyboard.press('Shift+Tab');
  const outline = await page
    .getByRole('textbox', { name: 'Email address' })
    .evaluate((el) => getComputedStyle(el).outlineStyle);
  expect(outline).not.toBe('none');
});
