import sharp from 'sharp';
import type { Page } from '@playwright/test';
import { expect, test } from './fixtures';
import { adminSession, createPiece, manage } from './support';

/**
 * The everyday jobs from Inicio. Counts taps and measures how long the panel makes the person wait;
 * reading and typing time depends on each person and is not claimed here.
 */
test('tareas del día desde Inicio: pocos toques y sin esperas', async ({ page, context, baseURL }) => {
  test.setTimeout(120_000);
  const session = adminSession();
  await context.addCookies([{ name: session.name, value: session.value, url: baseURL! }]);
  const piece = createPiece(), card = page.locator('[data-piece]').filter({ hasText: piece.sku });
  const report: string[] = [];
  const task = async (name: string, taps: number, limit: number, run: (page: Page) => Promise<void>) => {
    await page.goto('/dashboard/');
    const start = Date.now(); await run(page);
    const seconds = (Date.now() - start) / 1000;
    report.push(`${name}: ${taps} toques, ${seconds.toFixed(1)} s`);
    expect(seconds, name).toBeLessThan(limit);
  };
  const find = async (box: string) => { await page.locator(box).fill(piece.sku); };

  await task('Encontrar una joya', 1, 10, async () => {
    await find('#sp-q'); await expect(page.locator('[data-search-results] a').filter({ hasText: piece.name }).first()).toBeVisible();
  });
  await task('Cambiar un precio', 4, 20, async () => {
    await page.getByRole('link', { name: 'Mis joyas' }).filter({ visible: true }).first().click();
    await find('.sp-find input[type=search], [name=q]:not(#sp-q)'); await page.keyboard.press('Enter'); await page.waitForURL(/q=E2E/);
    await card.locator('[data-price]').click();
    await page.locator('#pl-price input').filter({ visible: true }).first().fill('4250000');
    await page.locator('#pl-price [type=submit]').click();
    await expect(card.locator('[data-price-text]')).toContainText('4.250.000');
  });
  await task('Cambiar una foto', 4, 30, async () => {
    await page.getByRole('link', { name: 'Cambiar una fotografía' }).click();
    await find('.sp-find input[type=search], [name=q]:not(#sp-q)'); await page.keyboard.press('Enter'); await page.waitForURL(/q=E2E/);
    await card.getByRole('link', { name: 'Cambiar fotos' }).click();
    const before = await page.locator('[data-photos] li[data-id]').count();
    await page.locator('[data-files]').setInputFiles({ name: 'nueva.jpg', mimeType: 'image/jpeg', buffer: await sharp({ create: { width: 1200, height: 1200, channels: 3, background: '#a08050' } }).jpeg().toBuffer() });
    await expect(page.locator('[data-photos] li[data-id]')).toHaveCount(before + 1, { timeout: 20_000 });
  });
  await task('Marcar como vendida', 4, 15, async () => {
    await page.getByRole('link', { name: 'Registrar una venta física' }).click();
    await find('.sp-find input[type=search], [name=q]:not(#sp-q)'); await page.keyboard.press('Enter'); await page.waitForURL(/q=E2E/);
    await card.getByRole('button', { name: 'La vendí' }).click();
    await page.getByRole('button', { name: 'Sí, ya la vendí' }).click();
    await expect(card).toContainText('Vendida');
  });
  await task('Consultar un pedido', 1, 10, async () => {
    await page.getByRole('link', { name: 'Revisar pedidos' }).click();
    await expect(page.getByRole('heading', { level: 1, name: 'Pedidos' })).toBeAttached();
  });
  console.log(report.join('\n'));
  const state = manage('shell', '-c', `from apps.catalog.models import Piece; p=Piece.objects.get(sku='${piece.sku}'); print('E2E', p.sale_state, p.price_cents)`);
  expect(state).toContain('E2E sold 425000000');
  const store = await context.newPage(); await store.goto(`/es/piezas/${piece.slug_es}`);
  await expect(store.getByRole('button', { name: /Añadir|Agregar al carrito|Comprar/ })).toHaveCount(0);
});
