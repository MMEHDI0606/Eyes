import { expect, test, type Page } from '@playwright/test';

import { API, ARABIC, ENDED, gapUrl, LAG, RUNNING } from './fixtures';

const panel = (page: Page, name: string) => page.getByRole('region', { name, exact: true });
const rising = (page: Page) => panel(page, 'Rising now');
const cards = (page: Page) => rising(page).getByRole('list', { name: 'Rising topics' }).getByRole('listitem');
const card = (page: Page, display: string) =>
  cards(page).filter({ has: page.getByRole('heading', { level: 3, name: display, exact: true }) });
const chip = (page: Page, name: string, label: string) =>
  panel(page, name).getByRole('button', { name: label, exact: true });

/** Opens Live with every rising topic shown: it opens on the public affairs ones. */
async function openAll(page: Page) {
  await page.goto('/');
  await chip(page, 'Rising now', 'All').click();
}

/** Serves the fixture's answer for an endpoint with some fields replaced. */
async function change(page: Page, endpoint: string, fields: object) {
  await page.route(`${API}/api/${endpoint}*`, async (route) => {
    const response = await route.fetch();
    await route.fulfill({ response, json: { ...(await response.json()), ...fields } });
  });
}

test('13. Rising panel shows each topic with its news state, figures and class', async ({ page }) => {
  await openAll(page);
  await expect(cards(page)).toHaveCount(6);
  await expect(rising(page).getByText('6 topics', { exact: true })).toBeVisible();
  await expect(rising(page).getByText(/^Updated (just now|\d+ min ago)$/)).toBeVisible();
  for (const [display, state, people, topicClass] of [
    [RUNNING, 'Not in the news yet', '37 people so far this hour (Bluesky 31, Mastodon 6)', 'Public affairs'],
    ['#JardinDeLluvia', 'Not in the news yet', '22 people in the last full hour (Bluesky 18, Mastodon 4)', 'Other'],
    ['#طائرات_ورقية', 'News check pending', '19 people so far this hour (Bluesky 16, Mastodon 3)', 'Entertainment'],
    ['#TealCup', 'News check pending', '18 people so far this hour (Bluesky 15, Mastodon 3)', 'Sport'],
    ['#MintMonday', 'In the news', '22 people so far this hour (Bluesky 17, Mastodon 5)', 'Promotion'],
    ['#BridgeCounting', 'In the news', '29 people so far this hour (Bluesky 22, Mastodon 7)', null],
  ] as const) {
    await expect(card(page, display).getByText(state, { exact: true })).toBeVisible();
    await expect(card(page, display)).toContainText(`${people}. Usual for a full hour: 4.`);
    if (topicClass) await expect(card(page, display).getByText(topicClass, { exact: true })).toBeVisible();
  }
  await expect(card(page, '#BridgeCounting').getByText('12 publishers', { exact: true })).toBeVisible();
  await expect(card(page, '#BridgeCounting').getByText(/^News checked \d+ min ago$/)).toBeVisible();
  await expect(card(page, '#TealCup')).not.toContainText('publisher');
  await expect(card(page, '#TealCup')).not.toContainText('News checked');
});

test('13. Counts are described by window when windows are not one hour long', async ({ page }) => {
  await change(page, 'gaps', { window_seconds: 900 });
  await openAll(page);
  await expect(card(page, RUNNING)).toContainText('37 people so far in this window');
  await expect(card(page, '#JardinDeLluvia')).toContainText('22 people in the last full window');
});

test('13. Rising panel opens on public affairs and filters by news state', async ({ page }) => {
  await page.goto('/');
  await expect(chip(page, 'Rising now', 'Public affairs')).toHaveAttribute('aria-pressed', 'true');
  await expect(cards(page).getByRole('heading')).toHaveText([RUNNING]);
  await expect(rising(page).getByText('6 topics', { exact: true })).toBeVisible();
  await chip(page, 'Rising now', 'Not in the news yet').click();
  await expect(chip(page, 'Rising now', 'Not in the news yet')).toHaveAttribute('aria-pressed', 'true');
  await expect(chip(page, 'Rising now', 'Public affairs')).toHaveAttribute('aria-pressed', 'false');
  await expect(cards(page).getByRole('heading')).toHaveText([RUNNING, '#JardinDeLluvia']);
  await chip(page, 'Rising now', 'All').click();
  await expect(cards(page)).toHaveCount(6);
});

test('13. Every topic is shown, and no public affairs filter, when no topic has a class', async ({ page }) => {
  const { items } = await (await page.request.get(`${API}/api/live`)).json();
  await change(page, 'live', { items: items.map((i: object) => ({ ...i, topic_class: null })) });
  await page.goto('/');
  await expect(cards(page)).toHaveCount(6);
  await expect(chip(page, 'Rising now', 'All')).toHaveAttribute('aria-pressed', 'true');
  await expect(chip(page, 'Rising now', 'Not in the news yet')).toBeVisible();
  await expect(chip(page, 'Rising now', 'Public affairs')).toHaveCount(0);
});

test('13. Rising panel says so when no topic is about public affairs', async ({ page }) => {
  const { items } = await (await page.request.get(`${API}/api/live`)).json();
  await change(page, 'live', { items: items.slice(1) });
  await page.goto('/');
  await expect(cards(page)).toHaveCount(0);
  await expect(
    rising(page).getByText('No rising topic is about public affairs right now. Choose All to see what else is rising.'),
  ).toBeVisible();
  await chip(page, 'Rising now', 'All').click();
  await expect(cards(page)).toHaveCount(5);
});

test('13. Model-written text is labelled, and the brief is absent when there is none', async ({ page }) => {
  await page.goto('/');
  await expect(rising(page).getByRole('heading', { level: 3, name: 'Brief' })).toBeVisible();
  await expect(rising(page).getByText(/^People are posting about lanterns on a ferry/)).toBeVisible();
  const briefNote = 'Written by a language model from the posts below. It can be wrong.';
  await expect(rising(page).getByText(briefNote)).toBeVisible();

  const itemNote = 'Written by a language model. It can be wrong.';
  await expect(card(page, RUNNING).getByText('Posts describe paper lanterns on an evening ferry.')).toBeVisible();
  await expect(card(page, RUNNING).getByText(itemNote)).toBeVisible();
  await expect(rising(page).getByText(itemNote)).toHaveCount(1);

  await change(page, 'live', { brief: null });
  await page.reload();
  await expect(cards(page)).toHaveCount(1);
  await expect(rising(page).getByRole('heading', { name: 'Brief' })).toHaveCount(0);
  await expect(rising(page).getByText(briefNote)).toHaveCount(0);
});

test('14. Live posts are labelled unverified, link to the original and can all be shown', async ({ page }) => {
  await page.goto('/');
  const posts = card(page, RUNNING).getByRole('article');
  await expect(posts).toHaveCount(2);
  await card(page, RUNNING).getByRole('button', { name: `Show all 3 posts for ${RUNNING}` }).click();
  await expect(posts).toHaveCount(3);
  for (const post of await rising(page).getByRole('article').all()) {
    await expect(post.getByText('Unverified post', { exact: true })).toBeVisible();
  }
  await expect(posts.first()).toContainText(/Bluesky, rowan\.example\.org, \d+ min ago/);
  await expect(posts.first().getByRole('link', { name: /Original post/ })).toHaveAttribute(
    'href',
    'https://example.org/bluesky/rowan.example.org/paperlanternferry',
  );
});

test('14. A translation is shown with the original text', async ({ page }) => {
  await openAll(page);
  const post = card(page, '#طائرات_ورقية').getByRole('article');
  await expect(post.getByText('الطائرات الورقية فوق الشاطئ')).toHaveCSS('direction', 'rtl');
  await expect(post.getByText('English translation', { exact: true })).toBeVisible();
  await expect(post.getByText('Kites over the beach')).toHaveCSS('direction', 'ltr');
  await expect(card(page, '#TealCup').getByText('English translation')).toHaveCount(0);
});

test('14. The image of a post is shown undistorted, without a referrer', async ({ page }) => {
  const request = page.waitForRequest(`${API}/fixture/post.png`);
  await page.goto('/');
  const image = rising(page).getByRole('img', { name: 'Image attached to the post' });
  await expect(image).toHaveCount(1);
  await image.scrollIntoViewIfNeeded();
  await expect.poll(() => image.evaluate((el: HTMLImageElement) => el.naturalWidth)).toBeGreaterThan(0);
  await expect(image).toHaveCSS('object-fit', 'cover');
  await expect(image).toHaveAttribute('loading', 'lazy');
  expect(await (await request).headerValue('referer')).toBeNull();
});

test('14. An image that cannot be loaded is removed and its post stays', async ({ page }) => {
  await page.route(`${API}/fixture/post.png`, (route) => route.fulfill({ status: 404 }));
  const answer = page.waitForResponse(`${API}/fixture/post.png`);
  await page.goto('/');
  await card(page, RUNNING).getByRole('article').first().scrollIntoViewIfNeeded();
  await answer;
  await expect(page.locator('img')).toHaveCount(0);
  await expect(card(page, RUNNING).getByRole('article')).toHaveCount(2);
});

test('15. A rising topic with a recorded gap links to its evidence', async ({ page }) => {
  const url = await gapUrl(page, RUNNING);
  await page.goto('/');
  await expect(rising(page).getByRole('link', { name: /^Evidence for/ })).toHaveCount(1);
  await card(page, RUNNING).getByRole('link', { name: `Evidence for ${RUNNING}` }).click();
  await expect(page).toHaveURL(url);
  await expect(page.getByRole('heading', { level: 1, name: RUNNING })).toBeVisible();
});

test('16. Coverage gaps panel lists the open gaps and links to all of them', async ({ page }) => {
  await page.goto('/');
  const gaps = panel(page, 'Coverage gaps');
  await expect(gaps.getByText('3 open', { exact: true })).toBeVisible();
  const list = gaps.getByRole('list', { name: 'Open coverage gaps' });
  await expect(list.getByRole('link')).toHaveText([RUNNING, ARABIC, ENDED]);
  await expect(list.getByRole('listitem').first()).toContainText('73 authors (Bluesky 64, Mastodon 9), 1 publisher');
  await expect(list.getByRole('listitem').first()).toContainText(/Flagged 2 h \d+ min ago/);
  await gaps.getByRole('link', { name: 'All coverage gaps and lags' }).click();
  await expect(page).toHaveURL('/gaps');
  await expect(page.getByRole('link', { name: LAG })).toBeVisible();
});

test('17. News wire lists headlines with publisher, language and time', async ({ page }) => {
  await page.goto('/');
  const wire = panel(page, 'News wire');
  await expect(wire.getByText('5 headlines, 128 of 131 feeds', { exact: true })).toBeVisible();
  const items = wire.getByRole('listitem');
  await expect(items).toHaveCount(5);
  await expect(items.nth(0)).toContainText(/news\.example\.com, \d+ min ago/);
  await expect(items.nth(0).getByRole('link', { name: 'Town library extends its opening hours' })).toHaveAttribute(
    'href',
    'https://news.example.com/6',
  );
  await expect(items.nth(1)).toContainText(/journal\.example\.org, FR, \d+ min ago/);
  await expect(items.nth(1).getByRole('link')).toHaveAttribute('lang', 'fr');
  await expect(items.nth(2)).toContainText(', AR, ');
  await expect(items.nth(2).getByRole('link')).toHaveCSS('direction', 'rtl');
});

test('17. A translated headline is shown in English with its original and its language', async ({ page }) => {
  await page.goto('/');
  const item = panel(page, 'News wire').getByRole('listitem').nth(4);
  const link = item.getByRole('link', { name: 'A new garden opens near the harbour' });
  await expect(link).toHaveAttribute('href', 'https://akhbar.example.org/90');
  await expect(link).toHaveAttribute('lang', 'en');
  await expect(link).toHaveCSS('direction', 'ltr');
  const original = item.getByText('افتتاح حديقة جديدة قرب الميناء');
  await expect(original).toHaveAttribute('lang', 'ar');
  await expect(original).toHaveCSS('direction', 'rtl');
  await expect(item).toContainText(/akhbar\.example\.org, AR translated, 1 h \d+ min ago/);
});

test('18. World events are listed and filter by kind', async ({ page }) => {
  await page.goto('/');
  const events = panel(page, 'World events');
  const items = events.getByRole('listitem');
  await expect(items).toHaveCount(7);
  await expect(events.getByText('7 events', { exact: true })).toBeVisible();
  await expect(items.first().getByText('M 5.5', { exact: true })).toBeVisible();
  await expect(items.first()).toContainText(/Example Bay, \d+ min ago/);
  await expect(items.first().getByRole('link')).toHaveAttribute('href', 'https://example.org/usgs/earthquake');
  for (const [label, ...titles] of [
    ['Earthquakes', 'M 5.5 earthquake, 40 km off Example Bay'],
    ['Disasters', 'Flood in Example Valley'],
    ['Outbreaks', 'Measles in Example District'],
    ['Internet outages', 'Connectivity drop in Example Province'],
    ['Blocked apps', 'Example App failing in tests: Example Republic'],
    ['Fighting', 'Shelling reported: Example Town', 'Deaths in armed conflict in 2025: Colombia'],
  ]) {
    await chip(page, 'World events', label).click();
    await expect(chip(page, 'World events', label)).toHaveAttribute('aria-pressed', 'true');
    await expect(items.getByRole('link')).toHaveText(titles);
  }
  await chip(page, 'World events', 'All').click();
  await expect(items).toHaveCount(7);
});

test('18. Events with a position are marked on the map, and a pressed mark is named', async ({ page }) => {
  await page.goto('/');
  const events = panel(page, 'World events');
  await expect(events.getByRole('img', { name: 'World map with 3 events marked' })).toBeVisible();
  await expect(events.getByRole('link', { name: 'Flood in Example Valley' })).toHaveCount(1);
  await events.locator('svg circle').last().click();
  await expect(events.getByRole('link', { name: 'Flood in Example Valley' })).toHaveCount(2);
  await chip(page, 'World events', 'Outbreaks').click();
  await expect(events.getByRole('img', { name: 'World map with 0 events marked' })).toBeVisible();
  await expect(events.getByRole('link', { name: 'Flood in Example Valley' })).toHaveCount(0);
});

test('18. A pressed country lists its events, and the map zooms', async ({ page }) => {
  await page.goto('/');
  const events = panel(page, 'World events');
  const items = events.getByRole('listitem');
  const map = events.locator('svg').first();
  // Bangladesh has the flood by its position and the blocked app by its country code, and
  // Colombia has the count of deaths by its name. The outlines are in the order of the names.
  const [amber, sudan] = ['#fbbf24', '#ff6b6b'].map((tint) => map.locator(`path[fill="${tint}"]`));
  await expect(amber).toHaveCount(2);
  await expect(sudan).toHaveCount(1);
  await amber.last().click({ force: true });
  await expect(events.getByText('Colombia', { exact: true })).toBeVisible();
  await expect(items.getByRole('link')).toHaveText(['Deaths in armed conflict in 2025: Colombia']);
  await amber.first().click({ force: true });
  await expect(events.getByText('Bangladesh', { exact: true })).toBeVisible();
  await expect(items.getByRole('link')).toHaveText([
    'Flood in Example Valley',
    'Example App failing in tests: Example Republic',
  ]);
  await sudan.click({ force: true });
  await expect(items.getByRole('link')).toHaveText(['Shelling reported: Example Town']);
  await events.getByRole('button', { name: 'Show all countries' }).click();
  await expect(items).toHaveCount(7);

  await expect(map).toHaveAttribute('viewBox', '0 0 360 142');
  await events.getByRole('button', { name: 'Zoom out' }).click();
  await expect(map).toHaveAttribute('viewBox', '0 0 360 142');
  await events.getByRole('button', { name: 'Zoom in' }).click();
  await expect(map).toHaveAttribute('viewBox', '90 35.5 180 71');
  await events.getByRole('button', { name: 'Reset map' }).click();
  await expect(map).toHaveAttribute('viewBox', '0 0 360 142');
});

test('18. The overview counts what the panels hold', async ({ page }) => {
  await page.goto('/');
  const overview = page.locator('#overview');
  for (const text of ['6Topics rising', '3Open coverage gaps', '7World events', '128/131News feeds answering']) {
    await expect(overview.getByText(text.replace(/^[\d/]+/, ''), { exact: true }).locator('..')).toHaveText(text);
  }
});

test('19. Sources panel shows the state of every source', async ({ page }) => {
  await page.goto('/');
  const sources = panel(page, 'Sources');
  await expect(sources.getByText('9 of 10 OK', { exact: true })).toBeVisible();
  const row = (name: string) => sources.getByRole('listitem').filter({ hasText: name });
  await expect(sources.getByRole('listitem')).toHaveCount(10);
  for (const name of ['Bluesky', 'Mastodon', 'Publisher news feeds', 'Example earthquake feed']) {
    await expect(row(name).getByText('OK', { exact: true })).toBeVisible();
  }
  await expect(row('Bluesky')).toContainText('100.0% of the last 24 hours covered. Last data: window starting');
  await expect(row('Publisher news feeds')).toContainText('128 of 131 feeds answered');
  await expect(row('Example outage feed').getByText('Not OK', { exact: true })).toBeVisible();
  await expect(row('Example outage feed')).toContainText(/Updated 1 h \d+ min ago\. The newest update failed/);
});

test('19. A network with old data or no data is not shown as OK', async ({ page }) => {
  const { ingestion } = await (await page.request.get(`${API}/api/gaps`)).json();
  const old = new Date(Date.now() - 5 * 3600_000).toISOString();
  await change(page, 'gaps', {
    ingestion: [
      { ...ingestion[0], last_bucket: old },
      { ...ingestion[1], last_bucket: null, observed_fraction: 0 },
    ],
  });
  await page.goto('/');
  const row = (name: string) => panel(page, 'Sources').getByRole('listitem').filter({ hasText: name });
  await expect(row('Bluesky').getByText('Not OK', { exact: true })).toBeVisible();
  await expect(row('Mastodon').getByText('No data yet', { exact: true }).first()).toBeVisible();
});

for (const [endpoint, broken] of [
  ['live', 'Rising now'],
  ['gaps', 'Coverage gaps'],
  ['wire', 'News wire'],
  ['events', 'World events'],
]) {
  test(`20. When /api/${endpoint} fails, only its own panel shows an error`, async ({ page }) => {
    await page.route(`${API}/api/${endpoint}*`, (route) =>
      route.fulfill({ status: 500, headers: { 'access-control-allow-origin': '*' } }),
    );
    await page.goto('/');
    await expect(panel(page, broken).getByRole('alert')).toContainText('HTTP status 500');
    for (const name of ['Rising now', 'Coverage gaps', 'News wire', 'World events', 'Sources']) {
      if (name === broken) continue;
      await expect(panel(page, name).getByRole('listitem').first()).toBeVisible();
      await expect(panel(page, name).getByRole('alert')).toHaveCount(0);
    }
    await expect(panel(page, 'Sources').getByText(/the status could not be loaded/)).toHaveCount(
      endpoint === 'live' ? 0 : 1,
    );
  });
}

for (const [state, fields, text] of [
  ['starting up', { generated_at: null, window_started_at: null, baseline_windows: 0 }, 'Starting up.'],
  ['collecting history', { baseline_windows: 2 }, /2 of 3 hours collected/],
  ['quiet', {}, 'Nothing is rising right now.'],
] as const) {
  test(`21. Rising panel says so when it is ${state}`, async ({ page }) => {
    await change(page, 'live', { ...fields, items: [], brief: null });
    await page.goto('/');
    await expect(rising(page).getByText(text)).toBeVisible();
    await expect(cards(page)).toHaveCount(0);
    await expect(rising(page).getByRole('button')).toHaveCount(0);
  });
}

test('22. Panels refresh at their own intervals, keep old data, and stop when the page is left', async ({ page }) => {
  const calls: Record<string, number> = { live: 0, gaps: 0, wire: 0, events: 0 };
  page.on('request', (r) => {
    const name = /\/api\/(\w+)/.exec(r.url())?.[1];
    if (name && name in calls) calls[name]++;
  });
  await page.clock.install();
  await page.goto('/');
  await expect(cards(page)).toHaveCount(1);
  await expect(page.getByText('Loading…')).toHaveCount(0);
  expect(calls).toEqual({ live: 1, gaps: 1, wire: 1, events: 1 });

  await page.clock.runFor(31_000);
  await expect.poll(() => calls).toEqual({ live: 2, gaps: 1, wire: 1, events: 1 });
  await page.clock.runFor(30_000);
  await expect.poll(() => calls).toEqual({ live: 3, gaps: 2, wire: 1, events: 1 });

  // A refresh that has not been answered leaves the old data in place; so does one that fails.
  let answer = () => {};
  const held = new Promise<void>((resolve) => (answer = resolve));
  await page.route(`${API}/api/live`, async (route) => {
    await held;
    await route.abort();
  });
  await page.clock.runFor(30_000);
  await expect.poll(() => calls.live).toBe(4);
  await expect(cards(page)).toHaveCount(1);
  await expect(page.getByText('Loading…')).toHaveCount(0);
  answer();
  await expect(rising(page).getByText(/The last refresh failed\.$/)).toBeVisible();
  await expect(cards(page)).toHaveCount(1);

  await page.clock.runFor(215_000);
  await expect.poll(() => [calls.wire, calls.events]).toEqual([2, 2]);

  await page.getByRole('navigation').getByRole('link', { name: 'Method' }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Method' })).toBeVisible();
  const before = { ...calls };
  await page.clock.runFor(600_000);
  expect(calls).toEqual(before);
});
