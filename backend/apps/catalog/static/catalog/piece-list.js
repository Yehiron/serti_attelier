/* «Mis joyas»: search while typing, quick price, quick sale and working on several at once. */
(() => {
  'use strict';
  const root = document.querySelector('[data-piece-list]');
  if (!root) return;
  const $ = (selector, scope = document) => scope.querySelector(selector), $$ = (selector, scope = document) => [...scope.querySelectorAll(selector)];
  const store = {get(key) { try { return localStorage.getItem(key); } catch { return null; } }, set(key, value) { try { localStorage.setItem(key, value); } catch { /* private window */ } }};

  /* Photos or rows, remembered on this device */
  function showView(view) { root.dataset.view = view; $$('[data-view]', root).forEach(button => button.setAttribute('aria-pressed', String(button.dataset.view === view))); }
  showView(store.get('serti:joyas-vista') === 'rows' ? 'rows' : 'cards');

  /* Results without leaving the page; the address always describes what is on screen */
  let request = null, timer = 0;
  async function load(url) {
    request?.abort(); request = new AbortController(); root.setAttribute('aria-busy', 'true');
    try {
      const response = await fetch(url, {signal: request.signal, credentials: 'same-origin'});
      if (!response.ok || response.redirected) { location.href = url; return; }
      const page = new DOMParser().parseFromString(await response.text(), 'text/html'), fresh = $('[data-results]', page);
      if (!fresh) { location.href = url; return; }
      $('[data-results]', root).replaceWith(document.adoptNode(fresh));
      history.replaceState(null, '', url); try { sessionStorage.setItem(`sp:list:${location.pathname}`, location.search); } catch { /* private window */ }
      showView(root.dataset.view); picking(false);
    } catch (error) { if (error.name !== 'AbortError') toast('No hay conexión. Inténtalo de nuevo.', 'bad'); }
    finally { root.removeAttribute('aria-busy'); }
  }
  const form = $('[data-list-form]', root);
  const address = () => { const query = new URLSearchParams(); new FormData(form).forEach((value, key) => { if (value) query.append(key, value); }); const text = query.toString(); return location.pathname + (text ? `?${text}` : ''); };
  form?.addEventListener('submit', event => { event.preventDefault(); clearTimeout(timer); load(address()); });
  $('#pl-q')?.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(() => load(address()), 280); });
  form?.addEventListener('change', event => { if (event.target.matches('select')) load(address()); });

  /* Several at once */
  function picking(on) {
    root.classList.toggle('pl-picking', on); $('[data-select]', root)?.setAttribute('aria-pressed', String(on));
    if (!on) $$('[name=_selected_action]', root).forEach(box => { box.checked = false; });
    count();
  }
  function count() {
    const bar = $('[data-bulk-bar]', root); if (!bar) return;
    const total = $$('[name=_selected_action]:checked', root).length, on = root.classList.contains('pl-picking');
    bar.hidden = !on; $('[data-bulk-count]', bar).textContent = total === 0 ? 'Toca las joyas que quieras' : total === 1 ? '1 joya elegida' : `${total} joyas elegidas`; $('.sp-btn-main', bar).disabled = !total;
    document.documentElement.classList.toggle('sp-has-actionbar', on);
  }
  root.addEventListener('change', event => { if (event.target.name === '_selected_action') count(); });

  /* Windows for price and sale */
  let card = null, trigger = null, target = '';
  const money = value => value.split(',')[0].replace(/\D/g, '').replace(/^0+(?=\d)/, '').replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  $$('[data-money]').forEach(input => input.addEventListener('input', () => { const fromEnd = input.value.length - input.selectionStart; input.value = money(input.value); const at = Math.max(0, input.value.length - fromEnd); input.setSelectionRange(at, at); }));
  function open(dialog, button, url) {
    card = button.closest('[data-piece]'); trigger = button; target = url;
    $$('[data-error]', dialog).forEach(el => { el.textContent = ''; }); $('[data-name]', dialog).textContent = card.dataset.name; dialog.showModal();
  }
  async function send(url, body) {
    let response;
    try { response = await fetch(url, {method: 'POST', body, credentials: 'same-origin', headers: {Accept: 'application/json', 'X-CSRFToken': $('[name=csrfmiddlewaretoken]').value}}); }
    catch { throw Object.assign(new Error('No hay conexión. No se guardó ningún cambio.'), {data: {}}); }
    const json = (response.headers.get('content-type') || '').includes('json');
    const data = json ? await response.json() : {};
    if (!response.ok || !json) throw Object.assign(new Error(data.error || (response.status >= 500 ? 'Algo falló de nuestro lado. Inténtalo de nuevo.' : 'Tu sesión se cerró o no tienes permiso. Entra de nuevo al panel.')), {data});
    return data;
  }
  function working(formElement, action) {
    formElement.addEventListener('submit', async event => {
      event.preventDefault(); const button = $('[type=submit]', formElement); if (button.disabled) return; button.disabled = true;
      $$('[data-error]', formElement).forEach(el => { el.textContent = ''; });
      try { await action(new FormData(formElement)); formElement.closest('dialog').close(); }
      catch (error) { const fields = error.data?.errors; if (fields) for (const [name, texts] of Object.entries(fields)) ($(`[data-error="${name}"]`, formElement) || $('[data-error=all]', formElement)).textContent = texts.join(' '); else $('[data-error=all]', formElement).textContent = error.message; }
      finally { button.disabled = false; }
    });
  }
  working($('[data-price-form]'), async body => {
    const data = await send(target, body), regular = $('#pl-regular').value, offer = $('#pl-offer').value;
    $$('[data-price]', card).forEach(button => { button.dataset.regular = regular; button.dataset.offer = offer; });
    const text = $('[data-price-text]', card); if (text) text.textContent = data.sale_price || data.price;
    toast(`Precio guardado: ${data.sale_price || data.price}`);
  });
  working($('[data-sell-form]'), async body => {
    const name = card.dataset.name, undo = trigger.dataset.unsell;
    await send(target, body); $('#pl-note').value = ''; await load(location.href);
    toast(`«${name}» quedó como vendida.`, '', 'Deshacer', async () => { try { await send(undo, new FormData()); await load(location.href); toast(`«${name}» vuelve a estar a la venta.`); } catch (error) { toast(error.message, 'bad'); } });
  });
  let hide = 0;
  function toast(text, tone = '', action = '', run = null) {
    const box = $('[data-toast]'); clearTimeout(hide); box.dataset.tone = tone; box.replaceChildren(document.createTextNode(text)); box.hidden = false;
    if (action) { const button = document.createElement('button'); button.type = 'button'; button.textContent = action; button.addEventListener('click', () => { button.disabled = true; run(); }); box.append(button); }
    hide = setTimeout(() => { box.hidden = true; }, action ? 12000 : 5000);
  }

  document.addEventListener('click', event => {
    const button = event.target.closest('button'); if (!button) return;
    if (button.matches('[data-close]')) button.closest('dialog').close();
    if (!root.contains(button)) return;
    if (button.matches('.pl-view [data-view]')) { store.set('serti:joyas-vista', button.dataset.view); showView(button.dataset.view); }
    else if (button.matches('[data-select]')) picking(!root.classList.contains('pl-picking'));
    else if (button.matches('[data-select-end]')) { picking(false); $('[data-select]', root)?.focus(); }
    else if (button.dataset.price) { open($('#pl-price'), button, button.dataset.price); $('#pl-regular').value = button.dataset.regular; $('#pl-offer').value = button.dataset.offer; $('#pl-regular').select(); }
    else if (button.dataset.sell) { button.closest('details')?.removeAttribute('open'); open($('#pl-sell'), button, button.dataset.sell); }
  });
})();
