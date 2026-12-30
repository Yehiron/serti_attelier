import { randomBytes } from 'node:crypto';
import { expect, test } from './fixtures';
import { adminSession, manage } from './support';

test('entrar, sesión vencida a mitad de una joya, volver a entrar y salir', async ({ page, context, isMobile }) => {
  test.setTimeout(90_000);
  const root = adminSession().admin_url.split('/orders/')[0].replace(/\/?$/, '/');
  const id = randomBytes(16).toString('hex'), username = `e2e-${id}`, secret = randomBytes(15).toString('base64url') + 'aA1';
  manage('shell', '-c', `from django.contrib.auth.models import Group; from apps.accounts.models import User; u=User.objects.create_user('${username}', '${id}@e2e.invalid', '${secret}', is_staff=True); u.groups.add(Group.objects.get(name='Propietario'))`);
  const enter = async (target = page) => {
    await target.getByLabel('Usuario').fill(username);
    await target.getByLabel('Contraseña', { exact: true }).fill(secret);
    await target.getByRole('button', { name: 'Entrar' }).click();
    await expect(target.getByRole('heading', { level: 1, name: /Buen[oa]s/ })).toBeVisible();
  };
  await page.goto(`${root}login/`); await enter();

  const name = `Pieza E2E ${id.slice(0, 8)}`, saved = page.locator('[data-saved]');
  await page.goto(`${root}catalog/piece/add/#fotos`); await page.getByRole('button', { name: 'Continuar' }).click();
  await page.locator('[name=name_es]').fill(name);
  await expect(saved).toContainText('Borrador guardado');
  await context.clearCookies({ name: 'sessionid' });
  await page.locator('[name=short_description_es]').fill('Escrito después de que venció la sesión.');
  await expect(saved).toContainText('Tu sesión se cerró');
  // As the message says: sign in on another tab, come back, nothing typed is lost.
  const other = await context.newPage(); await other.goto(`${root}login/`); await enter(other); await other.close();
  await page.locator('[name=short_description_es]').press('End'); await page.keyboard.type(' Listo.');
  await expect(saved).toContainText('Borrador guardado', { timeout: 15_000 });
  await page.reload();
  await expect(page.locator('[name=short_description_es]')).toHaveValue('Escrito después de que venció la sesión. Listo.');
  manage('shell', '-c', `from apps.catalog.models import Piece; Piece.objects.filter(name_es='${name}', status='draft').delete()`);

  await page.goto(root);
  if (isMobile) await page.getByRole('button', { name: 'Menú' }).click();
  await page.locator('.sp-user summary, .sp-user button').first().click();
  await Promise.all([page.waitForResponse(r => r.url().includes('/logout/')), page.locator('#logout-form button').click()]);
  await page.waitForLoadState();
  await page.goto(root);
  await expect(page).toHaveURL(/login\/\?next=/);
});
