import AxeBuilder from '@axe-core/playwright';
import { expect, test } from './fixtures';
import { adminSession } from './support';

const root = () => adminSession().admin_url.split('/orders/')[0].replace(/\/?$/, '/');

test('la entrada al panel muestra la contraseña, avisa el error y es accesible', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  const base = root();
  await page.goto(`${base}login/`);
  await expect(page.getByRole('heading', { level: 1, name: 'Hola de nuevo' })).toBeVisible();
  const password = page.getByLabel('Contraseña', { exact: true });
  await page.getByLabel('Usuario').fill(`nadie-${Date.now()}`);
  await password.fill('incorrecta');
  await page.getByRole('button', { name: 'Mostrar' }).click();
  await expect(password).toHaveAttribute('type', 'text');
  await page.getByRole('button', { name: 'Entrar' }).click();
  await expect(page.getByRole('alert')).toContainText('no coinciden');
  await expect(password).toHaveAttribute('type', 'password');
  await page.waitForTimeout(1100); // The arch entrance fades in; measure contrast once it has ended.
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  await page.getByRole('link', { name: '¿Olvidaste tu contraseña?' }).click();
  await expect(page.getByRole('heading', { level: 1, name: 'Recupera tu contraseña' })).toBeVisible();
  expect(errors).toEqual([]);
});

test('«Nuestra historia» ya no está en la tienda y su enlace viejo lleva a la portada', async ({ page, request }) => {
  await page.goto('/es');
  await expect(page.locator('a[href="/es/historia"]')).toHaveCount(0);
  await expect(page.getByText('Nuestra historia')).toHaveCount(0);
  for (const [path, home] of [['/es/historia', '/es'], ['/en/story', '/en']]) {
    const response = await request.get(path, { maxRedirects: 0 });
    expect(response.status()).toBe(308);
    expect(new URL(response.headers().location, 'http://x').pathname).toBe(home);
  }
  expect(await (await request.get('/sitemap.xml')).text()).not.toMatch(/historia|\/story/);
});
