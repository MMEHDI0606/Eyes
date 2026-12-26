import { expect, test, type Page } from '@playwright/test';

import { API, ARABIC, fact, gapUrl, LAG, RUNNING } from './fixtures';

const check = (page: Page, source: string) =>
  page
    .getByRole('heading', { level: 3, name: source, exact: true })
    .locator('..');

test('3. Clicking a gap opens its evidence page at a permanent address', async ({ page }) => {
  const url = await gapUrl(page, RUNNING);
  await page.goto('/gaps');
  await page.getByRole('link', { name: RUNNING, exact: true }).click();
  await expect(page).toHaveURL(url);
  await expect(page.getByRole('heading', { level: 1, name: RUNNING })).toBeVisible();
  await expect(page.getByRole('img', { name: /Distinct authors per window/ })).toBeVisible();
});

test('3. Evidence page loaded directly charts volume, baseline, flagged window and missing data', async ({
  page,
}) => {
  const url = await gapUrl(page, RUNNING);
  await page.goto(url);
  await expect(page.getByRole('heading', { level: 1, name: RUNNING })).toBeVisible();
  const { series, baseline_median } = await (
    await page.request.get(`${API}/api/gaps/${url.split('=')[1]}`)
  ).json();

  const chart = page.getByRole('img', { name: /Distinct authors per window/ });
  await expect(chart).toHaveAccessibleName(
    new RegExp(`Highest window: 73 authors\\. Baseline median: ${baseline_median}\\.`),
  );
  await expect(chart.getByText('Flagged window', { exact: true })).toBeVisible();
  await expect(page.getByText(/\(flagged window\): Bluesky 64, Mastodon 9$/)).toBeVisible();
  await expect(page.getByText(`Baseline median: ${baseline_median} authors`, { exact: true })).toBeVisible();
  await expect(page.getByText('Data missing', { exact: true })).toBeVisible();
  await expect(page.getByText(/was not observed, which is not the same as zero/)).toBeVisible();

  await page.getByRole('button', { name: 'Show the numbers as a table' }).click();
  const rows = page.getByRole('table', { name: 'Distinct authors per window' }).getByRole('row');
  await expect(rows).toHaveCount(series.length + 1);
  const cells = await rows.evaluateAll((all) =>
    all.slice(1).map((row) => Array.from(row.children).slice(1).map((cell) => cell.textContent)),
  );
  expect(cells).toEqual(
    series.map((p: { observed: string[]; authors: Record<string, number> }) =>
      ['bluesky', 'mastodon'].map((n) => (p.observed.includes(n) ? String(p.authors[n]) : 'not observed')),
    ),
  );
  expect(cells.filter(([, mastodon]) => mastodon === 'not observed')).toHaveLength(6);
  expect(cells.filter(([, mastodon]) => mastodon === '0').length).toBeGreaterThan(0);
});

test('4. Evidence page shows each coverage check and a link that repeats the search', async ({ page }) => {
  await page.goto(await gapUrl(page, RUNNING));
  const gdelt = check(page, 'GDELT');
  await expect(fact(gdelt, 'Query')).toHaveText('"Paper Lantern Ferry"');
  await expect(fact(gdelt, 'Publishers')).toHaveText('1');
  await expect(fact(gdelt, 'Time checked')).toHaveText(/^\d+ \w{3} \d{4}, \d\d:\d\d UTC$/);
  await expect(gdelt.getByRole('link', { name: /Repeat this search/ })).toHaveAttribute(
    'href',
    'https://example.org/search?q=Paper+Lantern+Ferry',
  );
  await expect(gdelt.getByRole('link', { name: 'Lantern ferry returns to the pier' })).toHaveAttribute(
    'href',
    'https://example.com/ferry',
  );

  const rss = check(page, 'Publisher RSS feeds');
  await expect(fact(rss, 'Query')).toHaveText('paper lantern ferry');
  await expect(fact(rss, 'Publishers')).toHaveText('0');
  await expect(fact(rss, 'Time checked')).toHaveText(/UTC$/);
  await expect(rss.getByText('No articles found.')).toBeVisible();
  await expect(rss.getByRole('link')).toHaveCount(0);
});

test('4. Evidence page lists every article found for a lag', async ({ page }) => {
  await page.goto(await gapUrl(page, LAG));
  const newest = check(page, 'GDELT').first();
  await expect(fact(newest, 'Publishers')).toHaveText('4');
  const articles = newest.getByRole('list', { name: 'Articles found' });
  await expect(articles.getByRole('link')).toHaveText([1, 2, 3, 4].map((i) => `Orchard fund report ${i - 1}`));
  for (const publisher of ['news.example.com', 'daily.example.com', 'post.example.org', 'wire.example.org']) {
    await expect(articles.getByText(publisher)).toBeVisible();
  }
  await expect(check(page, 'GDELT').nth(1).getByText('No articles found.')).toBeVisible();
});

test('5. Sample posts are labelled unverified and link to the original', async ({ page }) => {
  await page.goto(await gapUrl(page, RUNNING));
  const posts = page.getByRole('article');
  await expect(posts).toHaveCount(2);
  await expect(posts.nth(0).getByRole('img', { name: 'Image attached to the post' })).toBeVisible();
  await expect(posts.nth(1).getByRole('img')).toHaveCount(0);
  for (const [i, network, author] of [
    [0, 'Bluesky', 'rowan.example.org'],
    [1, 'Mastodon', 'wren@example.org'],
  ] as const) {
    await expect(posts.nth(i).getByText('Unverified post', { exact: true })).toBeVisible();
    await expect(posts.nth(i).getByText(`${network}, ${author}`)).toBeVisible();
    await expect(posts.nth(i).getByRole('link', { name: /Original post/ })).toHaveAttribute(
      'href',
      `https://example.org/${network.toLowerCase()}/${author}/paperlanternferry`,
    );
  }
});

test('5. Arabic and Urdu posts read right to left, with a translation only where one exists', async ({
  page,
}) => {
  await page.goto(await gapUrl(page, ARABIC));
  await expect(page.getByRole('article')).toHaveCount(3);
  for (const [text, lang, translation] of [
    ['الغيوم فوق الحديقة جميلة اليوم', 'ar', 'The clouds over the garden are beautiful today'],
    ['رسمنا الغيوم في الحديقة', 'ar', 'We drew the clouds in the garden'],
    ['باغ میں بادل بہت خوبصورت ہیں', 'ur', null],
  ] as const) {
    const post = page.getByRole('article').filter({ hasText: text });
    await expect(post.getByText('Unverified post', { exact: true })).toBeVisible();
    await expect(post.getByText(text)).toHaveCSS('direction', 'rtl');
    await expect(post.getByText(text)).toHaveAttribute('lang', lang);
    await expect(post.getByText('English translation')).toHaveCount(translation ? 1 : 0);
    if (translation) await expect(post.getByText(translation)).toHaveCSS('direction', 'ltr');
  }
});

test('6. Lag evidence page shows the state and the delay in hours', async ({ page }) => {
  await page.goto(await gapUrl(page, LAG));
  const main = page.getByRole('main');
  await expect(page.getByRole('heading', { level: 1, name: LAG })).toBeVisible();
  await expect(main.getByText('Lag', { exact: true }).first()).toBeVisible();
  await expect(fact(main, 'Lag')).toHaveText('3.5 h');
  await expect(fact(main, 'First article')).toHaveText(/UTC$/);
  await expect(fact(main, 'Spike ended')).toHaveText(/UTC$/);
});

test('12. An unknown gap id shows a not-found message', async ({ page }) => {
  for (const id of ['999', 'nonsense']) {
    await page.goto(`/gap?id=${id}`);
    await expect(page.getByRole('alert')).toContainText(`There is no coverage gap with the id ${id}.`);
  }
  await page.goto('/gap');
  await expect(page.getByRole('alert')).toContainText('This address has no gap id.');
});
