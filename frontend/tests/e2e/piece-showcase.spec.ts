import { expect, test } from './fixtures';
import { adminSession, createPiece } from './support';

test('Mis joyas: buscar, filtrar, elegir varias, vista recordada, vender y deshacer', async ({ page, context, baseURL }) => {
  const piece = createPiece();
  const session = adminSession();
  await context.addCookies([{ name: session.name, value: session.value, url: baseURL! }]);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  const adminRoot = session.admin_url.split('/orders/')[0].replace(/\/?$/, '/');
  await page.goto(`${adminRoot}catalog/piece/`);
  await page.getByPlaceholder('Buscar por nombre o código').pressSequentially(piece.sku.toLowerCase());
  await expect(page.locator('[data-piece]')).toHaveCount(1);
  await expect(page).toHaveURL(/q=/);
  const card = page.locator('[data-piece]');
  await expect(card).toContainText(piece.sku);
  // The list comes back the way it was left.
  await card.getByRole('link', { name: /^Editar/ }).click();
  await page.locator('[data-panel-back]').click();
  await expect(page).toHaveURL(/q=/); await expect(card).toHaveCount(1);
  await page.getByRole('button', { name: 'Seleccionar varias' }).click();
  await card.getByRole('checkbox').check();
  await expect(page.locator('[data-bulk-count]')).toHaveText('1 joya elegida');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await page.getByRole('button', { name: 'Cancelar' }).click();
  await card.locator('summary').click();
  await card.getByRole('button', { name: 'Marcar como vendida' }).click();
  await page.getByRole('button', { name: 'Sí, ya la vendí' }).click();
  await expect(card.locator('[data-tags]')).toHaveText('Vendida');
  await page.locator('[data-toast]').getByRole('button', { name: 'Deshacer' }).click();
  await expect(card.locator('[data-tags]')).toHaveText('En la tienda');
  await page.getByRole('link', { name: /Vendidas/ }).click();
  await expect(page).toHaveURL(/sale_state__exact=sold/);
  await page.goto(`${adminRoot}catalog/piece/`);
  await page.getByRole('button', { name: 'Lista', exact: true }).click();
  await page.reload();
  await expect(page.getByRole('button', { name: 'Lista', exact: true })).toHaveAttribute('aria-pressed', 'true');
  expect(errors).toEqual([]);
});
