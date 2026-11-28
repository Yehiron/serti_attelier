import { expect, test } from '@playwright/test';
import { adminSession } from './support';

test('la portada hidrata sin diferencias y la animación sigue activa', async ({ page }) => {
  const errors: string[] = [];
  page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
  await page.goto('/es', { waitUntil: 'networkidle' });
  // Reveal classes are only added once React has committed the page.
  await expect.poll(() => page.evaluate(() => document.documentElement.classList.contains('motion-ready'))).toBe(true);
  expect(errors.filter(text => /hydrat/i.test(text))).toEqual([]);
});

test('la bandeja de pedidos no salta al cambiar de vista', async ({ page, context, baseURL }) => {
  const session = adminSession();
  await context.addCookies([{ name: session.name, value: session.value, url: baseURL! }]);
  await page.addInitScript(() => {
    const w = window as unknown as { __shift: number };
    w.__shift = 0;
    new PerformanceObserver(list => {
      for (const entry of list.getEntries() as unknown as { value: number }[]) w.__shift += entry.value;
    }).observe({ type: 'layout-shift', buffered: true });
  });
  const shift = () => page.evaluate(() => (window as unknown as { __shift: number }).__shift);
  await page.goto(session.admin_url);
  await page.waitForTimeout(800);
  expect(await shift()).toBeLessThan(0.0001);
  await page.locator('.ord-tabs a').nth(1).click();
  await page.waitForLoadState('load');
  await page.waitForTimeout(800);
  expect(await shift()).toBeLessThan(0.0001);
});
