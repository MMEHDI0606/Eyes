import type { Locator, Page } from '@playwright/test';

export const API = 'http://127.0.0.1:8100';

// Display names seeded by fixture_api.py, newest first.
export const RUNNING = '#PaperLanternFerry';
export const ARABIC = '#حديقة_الغيوم';
export const LAG = '#GlassOrchardFund';
export const ENDED = '#QuietHarborLoop';

export async function gapUrl(page: Page, display: string): Promise<string> {
  const { gaps } = await (await page.request.get(`${API}/api/gaps`)).json();
  return `/gap?id=${gaps.find((g: { display: string }) => g.display === display).id}`;
}

/** The labelled value inside a row, a check or a page. */
export function fact(scope: Locator, label: string): Locator {
  return scope
    .getByRole('listitem')
    .filter({ has: scope.page().getByText(label, { exact: true }) })
    .locator('> :nth-child(2)')
    .first();
}
