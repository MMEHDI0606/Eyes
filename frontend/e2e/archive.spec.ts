import { readFile } from 'node:fs/promises';

import { expect, test } from '@playwright/test';

import { API, ARABIC, ENDED, LAG, RUNNING } from './fixtures';

test('7. Archive lists every gap newest first', async ({ page }) => {
  await page.goto('/archive');
  const table = page.getByRole('table', { name: 'All flagged topics' });
  await expect(table.getByRole('link')).toHaveText([RUNNING, ARABIC, LAG, ENDED]);
  await expect(table.getByRole('row').filter({ hasText: LAG })).toContainText('3.5 h');
});

test('7. Archive downloads as CSV with a header and one row per gap', async ({ page }) => {
  await page.goto('/archive');
  const link = page.getByRole('link', { name: 'Download the archive as CSV' });
  await expect(link).toHaveAttribute('href', `${API}/api/archive.csv`);

  const downloading = page.waitForEvent('download');
  await link.click();
  const download = await downloading;
  expect(download.suggestedFilename()).toBe('eyes-gaps.csv');

  const [header, ...rows] = (await readFile(await download.path(), 'utf8')).trim().split('\r\n');
  expect(header).toBe(
    'id,topic,display,lang,state,flagged_at,updated_at,spike_ended_at,robust_z,authors,networks,publishers,covered_at,lag_hours,topic_class,summary',
  );
  expect(rows.map((row) => row.split(',')[2])).toEqual([RUNNING, ARABIC, LAG, ENDED]);
});
