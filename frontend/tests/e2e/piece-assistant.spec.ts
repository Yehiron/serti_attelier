import sharp from 'sharp';
import { expect, test } from './fixtures';
import { adminSession, manage } from './support';

const picture = (background: string) => sharp({ create: { width: 1400, height: 1400, channels: 3, background } }).jpeg().toBuffer();

test('Agregar joya: borrador que se guarda solo, fotos, errores, publicar, cambiar y vender', async ({ page, context, baseURL }) => {
  test.setTimeout(150_000);
  const session = adminSession();
  await context.addCookies([{ name: session.name, value: session.value, url: baseURL! }]);
  const root = session.admin_url.split('/orders/')[0].replace(/\/?$/, '/');
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  const sku = `E2E-A${Date.now()}`, name = `Pieza E2E ${sku}`, photos = page.locator('[data-photos] li[data-id]'), saved = page.locator('[data-saved]');

  await page.goto(`${root}catalog/piece/add/`);
  await page.locator('[data-files]').setInputFiles([
    { name: 'uno.jpg', mimeType: 'image/jpeg', buffer: await picture('#b5a07a') },
    { name: 'dos.jpg', mimeType: 'image/jpeg', buffer: await picture('#40705a') },
    { name: 'nota.txt', mimeType: 'text/plain', buffer: Buffer.from('x') },
  ]);
  await expect(page.locator('[data-photo-error]')).toContainText('no es una fotografía');
  await expect(photos).toHaveCount(2, { timeout: 30_000 });
  await expect(page).toHaveURL(/piece\/\d+\/change\/#fotos/);
  await expect(page.locator('.pf-wait')).toHaveCount(0, { timeout: 60_000 });
  await photos.nth(1).getByRole('button', { name: 'Portada' }).click();
  await expect(photos.nth(1).locator('.pf-badge')).toHaveText('Portada');
  await photos.nth(1).getByRole('button', { name: /Mover antes/ }).click();
  await expect(photos.first().locator('.pf-badge')).toHaveText('Portada');

  await page.getByRole('button', { name: 'Continuar' }).click();
  await page.locator('[name=name_es]').fill(name);
  await page.locator('[name=category]').selectOption({ label: 'Anillos' });
  await page.locator('[name=short_description_es]').fill('Oro blanco con esmeralda.');
  await page.locator('summary').filter({ hasText: 'Código de referencia' }).click();
  await page.locator('[name=sku]').fill(sku);
  await expect(saved).toContainText('Borrador guardado');
  await page.reload();
  await expect(page.locator('[name=name_es]')).toHaveValue(name);

  await page.getByRole('button', { name: 'Continuar' }).click();
  await expect(page.locator('[data-features] [name=ring_size]')).toBeVisible();
  await expect(page.locator('[data-features] [name=length_mm]')).toHaveCount(0);
  await page.locator('[name=weight_g]').fill('-2');
  await expect(page.locator('[data-error=weight_g]')).toContainText('mayor que cero');
  await page.locator('[name=weight_g]').fill('3.2');
  await expect(page.locator('[data-error=weight_g]')).toBeEmpty();

  await page.getByRole('button', { name: 'Continuar' }).click();
  await page.getByRole('button', { name: 'Publicar en mi tienda' }).click();
  await expect(saved).toContainText('falta');
  await context.setOffline(true);
  await page.locator('[name=price_cents]').pressSequentially('2350000');
  await expect(page.locator('[name=price_cents]')).toHaveValue('2.350.000');
  await expect(saved).toContainText('Sin conexión');
  await context.setOffline(false);
  await expect(saved).toContainText('Borrador guardado', { timeout: 15_000 });
  await page.getByRole('button', { name: 'Publicar en mi tienda' }).dblclick();
  await expect(page.getByRole('heading', { name: 'Tu joya se publicó correctamente' })).toBeVisible();
  const row = manage('shell', '-c', `from apps.catalog.models import Piece; p=Piece.objects.get(sku='${sku}'); print(p.status, p.price_cents, p.images.count(), p.slug_es)`).trim().split('\n').pop()!.split(' ');
  expect(row.slice(0, 3)).toEqual(['published', '235000000', '2']);
  const store = await context.newPage();
  await store.goto(`/es/piezas/${row[3]}`);
  await expect(store.locator('body')).toContainText(/2[.,]350[.,]000/);
  await store.close();

  await page.goto('about:blank');
  await page.goto(`${root}catalog/piece/?q=${sku}`);
  await page.locator('[data-piece]').getByRole('link', { name: /^Editar/ }).click();
  await page.locator('[data-step=precio]').click();
  await page.locator('[name=price_cents]').fill('3000000');
  await page.getByRole('button', { name: 'Guardar cambios' }).click();
  await expect(page.locator('[name=price_cents]')).toHaveValue('3.000.000');
  await page.getByRole('button', { name: 'Marcar como vendida' }).click();
  await page.getByRole('button', { name: 'Sí, ya la vendí' }).click();
  await page.getByRole('button', { name: 'Deshacer la venta física' }).click();
  await page.locator('#pf-ask').getByRole('button', { name: 'Deshacer la venta' }).click();
  await expect(page.getByRole('button', { name: 'Marcar como vendida' })).toBeVisible();
  expect(errors).toEqual([]);
});
