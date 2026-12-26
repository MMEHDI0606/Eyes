import { expect, test } from '@playwright/test';

import { API, ARABIC, ENDED, fact, LAG, RUNNING } from './fixtures';

test('1. Gaps page lists open gaps first, then lags, with the figures for each', async ({ page }) => {
  await page.goto('/gaps');
  const links = page.getByRole('main').getByRole('link');
  await expect(links).toHaveText([RUNNING, ARABIC, ENDED, LAG]);

  const row = (display: string) =>
    page.getByRole('listitem').filter({ has: page.getByRole('link', { name: display, exact: true }) });
  for (const [display, state, authors, publishers, score] of [
    [RUNNING, 'Open coverage gap', '73 (Bluesky 64, Mastodon 9)', '1', '21.4'],
    [ARABIC, 'Open coverage gap', '45 (Bluesky 40, Mastodon 5)', '0', '12.6'],
    [ENDED, 'Open coverage gap', '37 (Bluesky 33, Mastodon 4)', '2', '8.8'],
    [LAG, 'Lag', '58 (Bluesky 51, Mastodon 7)', '4', '15.2'],
  ]) {
    await expect(row(display).getByText(state, { exact: true }).first()).toBeVisible();
    await expect(fact(row(display), 'Distinct authors')).toHaveText(authors);
    await expect(fact(row(display), 'Publishers found')).toHaveText(publishers);
    await expect(fact(row(display), 'Robust score')).toHaveText(score);
  }
  await expect(fact(row(RUNNING), 'Flagged')).toHaveText(/^2 h \d+ min ago$/);
  await expect(fact(row(LAG), 'Lag')).toHaveText('3.5 h');
  await expect(row(LAG).getByText('Public affairs', { exact: true })).toBeVisible();
  await expect(
    row(LAG).getByText('Posts discuss a fund for glass orchards opening to applicants.'),
  ).toBeVisible();
});

test('2. Gaps page shows data collection per network', async ({ page }) => {
  await page.goto('/gaps');
  const { ingestion } = await (await page.request.get(`${API}/api/gaps`)).json();
  expect(ingestion).toHaveLength(2);
  for (const { network, last_bucket, observed_fraction } of ingestion) {
    const name = network === 'bluesky' ? 'Bluesky' : 'Mastodon';
    const percent = (Math.floor(observed_fraction * 1000) / 10).toFixed(1);
    const status = fact(page.getByRole('main'), name);
    await expect(status).toContainText(`${percent}% of the last 24 hours covered`);
    await expect(status).toContainText(`${last_bucket.slice(11, 16)} UTC`);
  }
  await expect(fact(page.getByRole('main'), 'Bluesky')).toContainText('100.0%');
  await expect(fact(page.getByRole('main'), 'Mastodon')).not.toContainText('100.0%');
});
