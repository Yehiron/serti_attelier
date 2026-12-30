import { randomBytes } from 'node:crypto';
import type { Page } from '@playwright/test';
import { expect, test } from './fixtures';
import { adminSession, manage } from './support';

test.beforeEach(async ({ context, baseURL }) => {
  const session = adminSession();
  await context.addCookies([{ name: session.name, value: session.value, url: baseURL! }]);
});
// A submitted form answers with a redirect to the list: wait for it before going elsewhere.
const saved = (page: Page) => expect(page).toHaveURL(/\/(coupon|user)\/(\d+\/change\/)?(\?.*)?$/);
const root = () => adminSession().admin_url.split('/orders/')[0].replace(/\/?$/, '/');

test('cupones: crear, corregir errores, apagar y eliminar', async ({ page }) => {
  const code = `E2E${Date.now()}`, base = root();
  await page.goto(`${base}promotions/coupon/`);
  await page.getByRole('link', { name: /Crear (un|mi primer) cupón/ }).first().click();
  await page.getByLabel('Código').fill(code);
  await page.getByLabel('¿Cuánto descuenta?').fill('95');
  await page.getByRole('button', { name: 'Crear cupón' }).click();
  await expect(page.getByText('Usa un porcentaje entero entre 1 y 90.')).toBeVisible();
  await expect(page.getByLabel('Código')).toHaveValue(code); // nothing typed is lost
  await page.getByLabel('¿Cuánto descuenta?').fill('10');
  await expect(page.getByLabel('Selecciona una opción')).toHaveCount(0); // only real categories
  await page.getByRole('button', { name: 'Crear cupón' }).click(); await saved(page);
  const row = page.getByRole('link', { name: new RegExp(code) }).last();
  await page.goto(`${base}promotions/coupon/?q=${code}`);
  await expect(row).toContainText('10 % de descuento'); await expect(row).toContainText('Funcionando');
  await row.click();
  // «50.000» is fifty thousand pesos, never fifty.
  await page.getByLabel('Tipo de descuento').selectOption({ label: 'Fijo' });
  await page.getByLabel('¿Cuánto descuenta?').fill('50.000');
  await page.getByRole('button', { name: 'Guardar cambios' }).click(); await expect(page).toHaveURL(/coupon\/(\?.*)?$/);
  await page.goto(`${base}promotions/coupon/?q=${code}`);
  await expect(row).toContainText('$50.000 de descuento');
  await row.click(); await expect(page.getByLabel('¿Cuánto descuenta?')).toHaveValue('50.000');
  await page.getByText('Cupón encendido').click();
  await page.getByRole('button', { name: 'Guardar cambios' }).click(); await expect(page).toHaveURL(/coupon\/(\?.*)?$/);
  await page.goto(`${base}promotions/coupon/?is_active__exact=0&q=${code}`);
  await expect(row).toContainText('Apagado');
  await row.click();
  await page.getByRole('link', { name: 'Eliminar cupón' }).click();
  await expect(page.getByText('Esto no se puede deshacer.')).toBeVisible();
  await page.getByRole('button', { name: 'Sí, eliminar' }).click(); await expect(page).toHaveURL(/coupon\/(\?.*)?$/);
  await page.goto(`${base}promotions/coupon/?q=${code}`);
  await expect(page.getByRole('heading', { name: 'No encontramos cupones así' })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});

test('personas con acceso: agregar, quitar el acceso y cambiar la contraseña', async ({ page }) => {
  const id = randomBytes(16).toString('hex'), username = `e2e-${id}`, base = root();
  const first = randomBytes(12).toString('base64url') + 'aA1', second = randomBytes(12).toString('base64url') + 'bB2';
  await page.goto(`${base}accounts/user/`);
  await page.getByRole('link', { name: 'Agregar persona' }).click();
  await page.getByLabel('Nombre', { exact: true }).fill('Ana');
  await page.getByLabel('Correo').fill(`${id}@e2e.invalid`);
  await page.getByLabel('Usuario para entrar').fill(username);
  await page.getByLabel('Rol').selectOption('Contenido');
  await page.getByLabel('Contraseña', { exact: true }).fill(first);
  await page.getByLabel('Escríbela otra vez').fill('otra cosa distinta');
  await page.getByRole('button', { name: 'Agregar persona' }).click();
  await expect(page.getByRole('alert').first()).toBeVisible();
  await page.getByLabel('Contraseña', { exact: true }).fill(first);
  await page.getByLabel('Escríbela otra vez').fill(first);
  await page.getByRole('button', { name: 'Agregar persona' }).click(); await saved(page);
  const row = page.locator('a.sp-row').filter({ hasText: username });
  await page.goto(`${base}accounts/user/?q=${username}`);
  await expect(row).toContainText('Contenido'); await expect(row).toContainText('Con acceso');
  await row.click();
  await page.getByRole('link', { name: 'Cambiar contraseña' }).click();
  await page.getByLabel('Contraseña nueva').fill(second);
  await page.getByLabel('Escríbela otra vez').fill(second);
  await page.getByRole('button', { name: 'Guardar contraseña' }).click(); await saved(page);
  await page.goto(`${base}accounts/user/?q=${username}`);
  await row.click();
  await page.getByText('Puede entrar al panel').click();
  await page.getByRole('button', { name: 'Guardar cambios' }).click(); await expect(page).toHaveURL(/user\/(\?.*)?$/);
  await page.goto(`${base}accounts/user/?is_active__exact=0&q=${username}`);
  await expect(row).toContainText('Sin acceso');
  const state = manage('shell', '-c', `from apps.accounts.models import User; u=User.objects.get(username='${username}'); print('E2E', u.check_password('${second}'), u.check_password('${first}'), u.is_active, u.is_superuser, [g.name for g in u.groups.all()])`);
  expect(state).toContain("E2E True False False False ['Contenido']");
});
