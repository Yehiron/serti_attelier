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

test('el menú superior no empuja la portada al cambiar de color con el scroll', async ({ page }, info) => {
  test.skip(info.project.name !== 'desktop');
  await page.goto('/es', { waitUntil: 'networkidle' });
  const top = () => page.evaluate(() => document.querySelector('main')!.getBoundingClientRect().top + window.scrollY);
  const before = await top();
  await page.mouse.wheel(0, 300);
  await expect(page.locator('.site-header')).not.toHaveClass(/over-hero/);
  expect(await top()).toBe(before);
  await page.mouse.wheel(0, -300);
  await expect(page.locator('.site-header')).toHaveClass(/over-hero/);
  expect(await top()).toBe(before);
});

test('los enlaces usan la flecha fina y no el carácter ↗', async ({ page }) => {
  await page.goto('/es', { waitUntil: 'networkidle' });
  expect(await page.evaluate(() => document.body.innerText.includes('↗'))).toBe(false);
  await expect(page.locator('.rail-section .section-heading a svg.link-arrow').first()).toBeAttached();
});

test('celular: el menú no enfoca «Cerrar» al tocarlo y el carrusel muestra progreso', async ({ page }, info) => {
  test.skip(info.project.name !== 'mobile');
  await page.goto('/es', { waitUntil: 'networkidle' });
  await page.locator('.menu-trigger').click();
  await expect(page.locator('.menu-dialog')).toBeVisible();
  expect(await page.evaluate(() => document.activeElement?.classList.contains('menu-dialog'))).toBe(true);
  await page.locator('.menu-dialog .menu-top button').click();
  const rail = page.locator('.piece-rail').first();
  await rail.scrollIntoViewIfNeeded();
  await expect(page.locator('.rail-controls').first()).toBeHidden();
  await expect(page.locator('.rail-progress').first()).toBeVisible();
  // Cards inside a rail never wait for their own reveal (they faded in mid-swipe).
  await expect(rail.locator('.motion-pending')).toHaveCount(0);
  await rail.evaluate(node => node.scrollBy({ left: 600 }));
  await expect(page.locator('.rail-progress > span').first()).toHaveAttribute('style', /translateX\((?!0%)/);
});

test('los filtros se aplican sin recargar ni subir la página', async ({ page }, info) => {
  test.skip(info.project.name !== 'desktop');
  await page.goto('/es/joyeria', { waitUntil: 'networkidle' });
  await page.evaluate(() => { (window as unknown as { marker: string }).marker = 'misma-página'; });
  await page.locator('.filter-panel > summary').click();
  const stone = page.locator('.filter-panel input[name=stone]').first();
  const value = await stone.getAttribute('value');
  await stone.check();
  await page.evaluate(() => window.scrollTo(0, 200));
  const y = await page.evaluate(() => window.scrollY);
  await page.locator('.filter-panel button[type=submit]').click();
  await page.waitForURL(new RegExp(`stone=${value}`));
  await expect(page.locator('.listing-results')).not.toHaveAttribute('data-pending');
  expect(await page.evaluate(() => (window as unknown as { marker?: string }).marker)).toBe('misma-página');
  expect(await page.evaluate(() => window.scrollY)).toBe(y);
});

test('las cápsulas de piedra de la portada filtran sin mover la página', async ({ page }) => {
  await page.goto('/es/joyeria/anillos', { waitUntil: 'networkidle' });
  // By name: an active capsule's link drops its stone (tapping it again clears the filter).
  const stones = await page.locator('.listing-banner__chips a[href*="stone="]').evaluateAll(links => links.map(link => ({
    name: link.textContent!.trim(), slug: new URL((link as HTMLAnchorElement).href).searchParams.get('stone')!,
  })));
  expect(stones.length).toBeGreaterThan(1);
  await page.evaluate(() => {
    (window as unknown as { marker: string }).marker = 'misma-página';
    const top = document.querySelector('.listing-banner__chips')!.getBoundingClientRect().top;
    window.scrollTo({ top: window.scrollY + top - 170, behavior: 'instant' });
  });
  const y = await page.evaluate(() => window.scrollY);
  expect(y).toBeGreaterThan(50);
  for (const { name, slug } of stones.slice(0, 2)) {
    const chip = page.locator('.listing-banner__chips').getByRole('link', { name, exact: true });
    await chip.click();
    await expect(page).toHaveURL(new RegExp(`stone=${slug}(&|$)`));
    await expect(chip).toHaveAttribute('aria-current', 'true');
    await expect(page.locator('.listing-results')).not.toHaveAttribute('data-pending');
    await page.waitForTimeout(400); // A smooth scroll would still be moving here.
    expect(await page.evaluate(() => window.scrollY)).toBe(y);
  }
  expect(await page.evaluate(() => (window as unknown as { marker?: string }).marker)).toBe('misma-página');
});
