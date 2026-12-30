import { expect, test } from './fixtures';
import { adminSession } from './support';

test('panel del día en móvil', async ({ page, context, baseURL }) => {
  const session = adminSession();
  await context.addCookies([{ name: session.name, value: session.value, url: baseURL! }]);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/dashboard/');
  for (const label of ['Vendido hoy en la tienda', 'Este mes en la tienda', 'Joyas disponibles', 'Personalizaciones nuevas']) {
    await expect(page.getByText(label, { exact: true })).toBeVisible();
  }
  await expect(page.getByRole('heading', { name: /Necesita tu atención/ })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Últimos pedidos' })).toBeVisible();
  for (const label of ['Agregar una joya', 'Revisar pedidos', 'Registrar una venta física', 'Cambiar una fotografía', 'Editar mi página']) {
    await expect(page.getByRole('link', { name: label })).toBeVisible();
  }
  await page.screenshot({ path: test.info().outputPath('panel-del-dia-movil.png'), fullPage: true });
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  expect(errors).toEqual([]);
});
