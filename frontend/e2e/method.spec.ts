import { expect, test } from '@playwright/test';

import { API } from './fixtures';

test('8. Method page shows the rule, every parameter, every source, failure cases and credits', async ({
  page,
}) => {
  await page.goto('/method');
  const { parameters, sources } = await (await page.request.get(`${API}/api/method`)).json();
  const main = page.getByRole('main');

  await expect(main.getByText(/^A topic is flagged as a coverage gap when distinct authors on two or more networks/)).toBeVisible();
  await expect(main.getByText(/median absolute deviation \(MAD\)/)).toBeVisible();

  const parameterRows = page.getByRole('table', { name: 'Parameters in use' }).getByRole('row');
  await expect(parameterRows).toHaveCount(parameters.length + 1);
  for (const [i, p] of parameters.entries()) {
    const words = p.name.replace(/_/g, ' ');
    await expect(parameterRows.nth(i + 1).getByRole('cell')).toHaveText([
      words[0].toUpperCase() + words.slice(1),
      String(p.value),
      p.meaning,
    ]);
  }

  const sourceRows = page.getByRole('table', { name: 'Sources' }).getByRole('row');
  await expect(sourceRows).toHaveCount(sources.length + 1);
  for (const [i, s] of sources.entries()) {
    await expect(sourceRows.nth(i + 1).getByRole('link', { name: s.name })).toHaveAttribute('href', s.url);
    await expect(sourceRows.nth(i + 1)).toContainText(s.note);
  }

  await expect(main.getByRole('heading', { level: 2, name: 'Live feed' })).toBeVisible();
  await expect(main).toContainText('A topic on the live feed is rising; it is not yet a coverage gap.');

  await expect(main.getByRole('heading', { name: 'Known failure cases' })).toBeVisible();
  for (const limit of [
    'skew towards English-speaking and technical users',
    'Most social spikes are not news',
    'false, local, or simply slow to be reported',
    'can miss coverage that exists',
    'posts shown are unverified',
    'a set share of its authors marked their own posts as sensitive',
  ]) {
    await expect(main.getByRole('listitem').filter({ hasText: limit })).toBeVisible();
  }
  await expect(main).toContainText('the GDELT Project (gdeltproject.org)');
  await expect(main).toContainText('World Monitor');
});
