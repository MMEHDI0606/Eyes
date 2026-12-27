import { expect, test, type Page } from '@playwright/test';

import { API, gapUrl, LAG, RUNNING } from './fixtures';

const BANNED =
  /suppression|suppressed|censor|hidden|buried|blackout|cover-up|truth|\bfake\b|intelligence|sovereign|terminal|oracle|signal|\btrue\b|(?<!un)verified/i;

const PAGES: [name: string, url: (page: Page) => Promise<string>][] = [
  ['Live', async () => '/'],
  ['Gaps', async () => '/gaps'],
  ['Evidence', (page) => gapUrl(page, RUNNING)],
  ['Archive', async () => '/archive'],
  ['Method', async () => '/method'],
];

async function open(page: Page, url: string) {
  await page.goto(url);
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await expect(page.getByText('Loading…')).toHaveCount(0);
}

for (const [name, url] of PAGES) {
  test(`9. ${name} page makes no claims about motive or accuracy`, async ({ page }) => {
    await open(page, await url(page));
    expect(await page.locator('body').innerText()).not.toMatch(BANNED);
    if (name === 'Evidence') {
      await open(page, await gapUrl(page, LAG));
      expect(await page.locator('body').innerText()).not.toMatch(BANNED);
    }
  });

  test(`10. ${name} page loads with no console error or failed request`, async ({ page }) => {
    const problems: string[] = [];
    page.on('console', (m) => m.type() === 'error' && problems.push(m.text()));
    page.on('pageerror', (e) => problems.push(e.message));
    page.on('requestfailed', (r) => problems.push(`${r.url()} ${r.failure()?.errorText}`));
    page.on('response', (r) => r.status() >= 400 && problems.push(`${r.status()} ${r.url()}`));
    await open(page, await url(page));
    await page.waitForLoadState('networkidle');
    expect(problems).toEqual([]);
  });

  test(`10. ${name} page names the address it tried when the API is unreachable, and retries`, async ({
    page,
  }) => {
    const address = await url(page);
    await page.route(`${API}/**`, (route) => route.abort());
    await page.goto(address);
    const alerts = page.getByRole('alert');
    await expect(alerts).toHaveCount(name === 'Live' ? 5 : 1);
    for (const alert of await alerts.all()) {
      await expect(alert).toContainText('The Eyes API could not be reached');
      await expect(alert).toContainText(`URL tried: ${API}/api/`);
    }
    await page.unroute(`${API}/**`);
    // The last panel is Sources, whose retry covers every endpoint except the rising feed.
    await alerts.last().getByRole('button', { name: 'Try again' }).click();
    if (name === 'Live') {
      await expect(alerts).toHaveCount(1);
      await alerts.getByRole('button', { name: 'Try again' }).click();
    }
    await expect(alerts).toHaveCount(0);
    await expect(page.getByText('Loading…')).toHaveCount(0);
  });

  test(`12. ${name} page links back to the portfolio in the same tab`, async ({ page }) => {
    await open(page, await url(page));
    for (const link of [
      page.getByRole('banner').getByRole('link', { name: 'Mehdi Alvi' }),
      page.getByRole('contentinfo').getByRole('link', { name: 'Back to the portfolio' }),
    ]) {
      await expect(link).toHaveAttribute('href', 'https://www.mehdisdone.dev');
      await expect(link).not.toHaveAttribute('target', '_blank');
    }
  });

  test(`11. ${name} page does not scroll sideways`, async ({ page }) => {
    await open(page, await url(page));
    // The page scrolls inside a container, so every wide element is checked, not just the document.
    const wide = await page.evaluate(() => {
      const insideTableScroller = (el: Element) => {
        const table = el.closest('[role=table]') ?? el.querySelector(':scope > * > [role=table]');
        return table !== null;
      };
      return [document.documentElement, ...Array.from(document.body.querySelectorAll('*'))]
        .filter((el) => el.scrollWidth > el.clientWidth + 1 && el.clientWidth > 0)
        .filter((el) => getComputedStyle(el).overflowX !== 'visible' || el === document.documentElement)
        .filter((el) => !insideTableScroller(el))
        .map((el) => el.outerHTML.slice(0, 200));
    });
    expect(wide).toEqual([]);
    const right = await page.getByRole('main').evaluate((el) => el.getBoundingClientRect().right);
    expect(right).toBeLessThanOrEqual(page.viewportSize()!.width);
  });

  test(`11. ${name} page: every link and button is reachable by Tab with visible focus`, async ({ page }) => {
    await open(page, await url(page));
    const total = await page.evaluate(() => {
      const controls = Array.from(document.querySelectorAll('a[href], button, [role=button]')).filter((el) =>
        el.checkVisibility(),
      );
      controls.forEach((el, i) => el.setAttribute('data-control', String(i)));
      return controls.length;
    });
    const reached = new Set<string>();
    for (let i = 0; i < total + 10 && reached.size < total; i++) {
      await page.keyboard.press('Tab');
      const { id, outline } = await page.evaluate(() => {
        const style = getComputedStyle(document.activeElement!);
        return {
          id: document.activeElement!.getAttribute('data-control'),
          outline: style.outlineStyle === 'none' ? 0 : parseFloat(style.outlineWidth),
        };
      });
      if (id === null) continue;
      reached.add(id);
      expect(outline, `focus outline on control ${id}`).toBeGreaterThanOrEqual(1);
    }
    expect(reached.size).toBe(total);
  });
}
