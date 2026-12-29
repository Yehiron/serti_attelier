import { expect, test } from './fixtures';
import { adminSession } from './support';

test('la guía de uso se busca, se abre por tema y se imprime completa', async ({ page, context, baseURL }, info) => {
  const session = adminSession();
  await context.addCookies([{ name: session.name, value: session.value, url: baseURL! }]);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  const root = session.admin_url.split('/orders/')[0].replace(/\/?$/, '/');
  await page.goto(`${root}guia/`);
  await expect(page.getByRole('heading', { level: 1, name: 'Guía de uso' }).last()).toBeVisible();

  // Search ignores accents and capitals, and says when nothing matches.
  const search = page.getByLabel('Buscar en la guía');
  await search.fill('TRANSFERENCIA banco');
  await expect(page.locator('#pago-manual')).toBeVisible();
  await expect(page.locator('#cupones')).toBeHidden();
  await search.fill('zzzz');
  await expect(page.getByText('No encontramos ese tema.')).toBeVisible();
  await search.fill('');

  // The index opens the topic; its screenshot loads and its button reaches the screen.
  await page.getByRole('navigation', { name: 'Temas de la guía' }).getByRole('link', { name: 'Preparar y enviar un pedido' }).click();
  const topic = page.locator('#preparar-enviar');
  await expect(topic).toHaveAttribute('open', '');
  await expect.poll(() => topic.locator('img').evaluate(image => (image as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);

  // Printing opens every topic and then leaves the page as it was.
  await page.evaluate(() => {
    const state = window as unknown as { openWhilePrinting: boolean };
    window.print = () => { state.openWhilePrinting = [...document.querySelectorAll<HTMLDetailsElement>('[data-guide-topic]')].every(item => item.open); };
  });
  await page.getByRole('button', { name: 'Imprimir o guardar en PDF' }).click();
  await expect.poll(() => page.evaluate(() => (window as unknown as { openWhilePrinting?: boolean }).openWhilePrinting)).toBe(true);
  await expect(page.locator('#cupones')).not.toHaveAttribute('open', '');
  await expect(topic).toHaveAttribute('open', '');

  await topic.getByRole('link', { name: /Ir a Pedidos/ }).click();
  await expect(page).toHaveURL(/orders\/order\/$/);
  if (info.project.name === 'desktop') await expect(page.locator('#nav-sidebar').getByText('Página de inicio')).toHaveCount(0);
  expect(errors).toEqual([]);
});
