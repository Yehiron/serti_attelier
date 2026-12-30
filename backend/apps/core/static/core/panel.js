/* Shell behaviour shared by every panel screen: menu, "Volver", search and small popovers. */
(() => {
  'use strict';
  const root = document.documentElement;
  const nav = document.getElementById('nav-sidebar');
  const store = {
    get(key) { try { return sessionStorage.getItem(key); } catch { return null; } },
    set(key, value) { try { sessionStorage.setItem(key, value); } catch { /* private mode */ } },
  };

  /* A page left open keeps working after signing in again on another tab: its form tokens are renewed. */
  let renewing = null;
  window.SertiRenew = () => {
    const url = document.querySelector('[data-session-url]')?.dataset.sessionUrl;
    if (!url) return Promise.resolve(false);
    renewing ||= fetch(url, {credentials: 'same-origin', headers: {Accept: 'application/json'}})
      .then(response => response.ok && !response.redirected ? response.json() : null)
      .then(data => {
        if (!data?.token) return false;
        document.querySelectorAll('input[name=csrfmiddlewaretoken]').forEach(input => { input.value = data.token; });
        return true;
      })
      .catch(() => false)
      .finally(() => { renewing = null; });
    return renewing;
  };
  document.addEventListener('visibilitychange', () => { if (!document.hidden) window.SertiRenew(); });

  /* Menu drawer (tablet and phone) */
  const scrim = document.querySelector('.sp-scrim');
  let opener = null;
  function toggleMenu(open) {
    root.classList.toggle('sp-nav-is-open', open);
    if (scrim) scrim.hidden = !open;
    document.querySelectorAll('[data-nav-open]').forEach(el => el.setAttribute('aria-expanded', String(open)));
    if (open) nav.querySelector('.sp-nav-x').focus();
    else if (opener) { opener.focus(); opener = null; }
  }
  if (nav) {
    document.querySelectorAll('[data-nav-open]').forEach(el => el.addEventListener('click', () => { opener = el; toggleMenu(true); }));
    document.querySelectorAll('[data-nav-close]').forEach(el => el.addEventListener('click', () => toggleMenu(false)));
    nav.addEventListener('keydown', event => {
      if (!root.classList.contains('sp-nav-is-open') || event.key !== 'Tab') return;
      const items = [...nav.querySelectorAll('a,button,summary')].filter(el => el.getClientRects().length);
      const edge = event.shiftKey ? items[0] : items.at(-1);
      if (document.activeElement === edge) { event.preventDefault(); (event.shiftKey ? items.at(-1) : items[0]).focus(); }
    });
    nav.querySelectorAll('[data-nav-group]').forEach(group => {
      const key = `sp:group:${group.dataset.navGroup}`;
      if (store.get(key) === '1') group.open = true;
      group.addEventListener('toggle', () => store.set(key, group.open ? '1' : '0'));
    });
    nav.querySelector('[aria-current=page]')?.scrollIntoView({block: 'nearest'});
  }
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    if (root.classList.contains('sp-nav-is-open')) toggleMenu(false);
    document.querySelectorAll('[data-popover][open]').forEach(el => { el.open = false; el.querySelector('summary').focus(); });
  });
  document.addEventListener('click', event => {
    document.querySelectorAll('[data-popover][open]').forEach(el => { if (!el.contains(event.target)) el.open = false; });
  });

  /* "Volver" returns to the previous list exactly as it was: filters, page and position. */
  const here = location.pathname, back = document.querySelector('[data-panel-back]');
  const parts = here.split('/').filter(Boolean);
  const listKey = path => `sp:list:${path}`;
  if (back) {
    let target = null;
    const change = here.match(/^(.*\/)(?:\d+|add)\/(?:[\w-]+\/)*$/);
    if (change) target = change[1];
    else if (parts.length > 1) target = back.getAttribute('href');
    if (target) { back.href = target + (change ? store.get(listKey(target)) || '' : ''); back.hidden = false; }
  }
  if (document.querySelector('[data-keep-list], #changelist')) {
    store.set(listKey(here), location.search);
    const scrollKey = `sp:scroll:${here}${location.search}`;
    addEventListener('pagehide', () => store.set(scrollKey, String(scrollY)));
    const cameBack = document.referrer.startsWith(location.origin + here) && document.referrer !== location.href;
    if (cameBack && store.get(scrollKey)) requestAnimationFrame(() => scrollTo(0, Number(store.get(scrollKey))));
  }

  /* Global search: results while typing; Enter opens the full page without JavaScript tricks. */
  const form = document.querySelector('[data-panel-search]');
  if (form) {
    const input = form.querySelector('input'), box = form.querySelector('[data-search-results]');
    let timer, request;
    const close = () => { box.hidden = true; };
    async function run() {
      const term = input.value.trim();
      request?.abort();
      if (term.length < 2) { close(); return; }
      request = new AbortController();
      try {
        const response = await fetch(`${form.action}?${new URLSearchParams({q: term, fragment: '1'})}`, {signal: request.signal});
        if (!response.ok || response.redirected) throw Error();
        box.innerHTML = await response.text();
      } catch (error) {
        if (error.name === 'AbortError') return;
        box.textContent = 'No pudimos buscar. Revisa tu conexión e inténtalo de nuevo.';
      }
      box.hidden = false;
    }
    input.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(run, 220); });
    input.addEventListener('focus', () => { if (box.innerHTML && input.value.trim().length > 1) box.hidden = false; });
    form.addEventListener('keydown', event => {
      const links = [...box.querySelectorAll('a')];
      if (event.key === 'Escape') { close(); input.focus(); }
      if (!links.length || box.hidden || !['ArrowDown', 'ArrowUp'].includes(event.key)) return;
      event.preventDefault();
      const index = links.indexOf(document.activeElement) + (event.key === 'ArrowDown' ? 1 : -1);
      (links[index] || input).focus();
    });
    document.addEventListener('click', event => { if (!form.contains(event.target)) close(); });
  }

  /* One click, one submission. */
  document.addEventListener('submit', event => {
    const target = event.target;
    if (!target.matches('[data-once]')) return;
    if (target.dataset.sent) { event.preventDefault(); return; }
    target.dataset.sent = '1';
    setTimeout(() => target.querySelectorAll('[type=submit]').forEach(el => { el.disabled = true; }));
  });
  addEventListener('pageshow', event => {
    if (!event.persisted) return;
    document.querySelectorAll('[data-once][data-sent]').forEach(form => {
      delete form.dataset.sent; form.querySelectorAll('[type=submit]').forEach(el => { el.disabled = false; });
    });
  });
})();
