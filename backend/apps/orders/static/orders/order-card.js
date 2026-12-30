(() => {
  'use strict';
  // Full order page (admin/orders/card_page.html): state change confirmation and in-place saves.
  function prepare(scope) {
    scope.querySelectorAll('[data-status-form]').forEach(form => {
      const sync = () => {
        const shipped = form.elements.target.value === 'shipped';
        form.querySelector('[data-shipping-fields]').hidden = !shipped;
        form.elements.carrier.required = shipped;
        const returned = form.elements.target.value === 'returned';
        form.querySelector('[data-return-notice]').hidden = !returned;
        const cancelNotice = form.querySelector('[data-cancel-notice]');
        if (cancelNotice) cancelNotice.hidden = form.elements.target.value !== 'cancelled';
        const emailMissing = !form.closest('[data-card-content]').querySelector('a[href^="mailto:"]')?.getAttribute('href').slice(7);
        form.elements.notify.disabled = returned || emailMissing;
        const card = form.closest('[data-card-content]');
        const label = form.elements.target.selectedOptions[0]?.textContent || '';
        form.querySelector('[data-confirm-question]').textContent = `¿Cambiar el pedido ${card.dataset.orderNumber} de «${card.dataset.status}» a «${label}»?`;
      };
      form.elements.target.addEventListener('change', sync);
      sync();
    });
  }
  document.addEventListener('click', event => {
    if (!(event.target instanceof Element)) return;
    const choice = event.target.closest('[data-choose-state]');
    if (choice) {
      const section = choice.closest('section'), form = section.querySelector('form');
      form.classList.toggle('oc-no-motion', event.detail === 0);
      form.hidden = false; section.querySelector('[data-state-choices]').hidden = true;
      form.elements.target.value = choice.dataset.chooseState;
      form.elements.target.dispatchEvent(new Event('change'));
      form.elements.target.focus(); return;
    }
    const cancel = event.target.closest('[data-cancel-state]');
    if (cancel) {
      const section = cancel.closest('section'); section.querySelector('form').hidden = true;
      section.querySelector('[data-state-choices]').hidden = false;
      section.querySelector('[data-choose-state]:not(:disabled)')?.focus();
    }
  });
  document.addEventListener('submit', async event => {
    const form = event.target.closest('[data-status-form], [data-note-form], [data-incident-form], [data-communication-form], [data-piece-form]'); if (!form) return;
    event.preventDefault(); if (form.dataset.sending) return;
    form.dataset.sending = '1';
    const data = new FormData(form, event.submitter), submit = form.querySelector('[type=submit]');
    const originalLabel = submit.textContent;
    submit.disabled = true; submit.textContent = 'Guardando…'; form.setAttribute('aria-busy', 'true');
    const container = form.closest('[data-card-content]');
    try {
      const response = await fetch(form.action, { method: 'POST', body: data, headers: { 'X-Order-Card': '1', 'X-Order-Page': container.dataset.fullPage || '0' } });
      if (response.redirected || (!response.ok && response.status !== 422)) throw new Error('save');
      const html = await response.text();
      if (!container.isConnected) return;
      container.outerHTML = html;
      prepare(document);
      const focus = document.querySelector('[role=alert], [data-update-success], #order-card-title');
      focus?.setAttribute('tabindex', '-1'); focus?.focus();
    } catch (_) {
      let error = form.querySelector('[data-network-error]');
      if (!error) { error = document.createElement('p'); error.dataset.networkError = ''; error.setAttribute('role', 'alert'); form.prepend(error); }
      error.textContent = 'No pudimos confirmar el resultado. Revisa el estado del pedido antes de volver a intentarlo.';
      submit.disabled = false; submit.textContent = originalLabel; delete form.dataset.sending; form.removeAttribute('aria-busy');
    }
  });
  prepare(document);
  // «Cancelar pedido» and «Registrar devolución» in the inbox open the matching step directly.
  const wanted = location.hash.match(/^#estado-(\w+)$/)?.[1];
  const step = wanted && document.querySelector(`[data-choose-state="${wanted}"]:not(:disabled)`);
  if (location.hash === '#order-incidents' && !document.querySelector('#order-incidents [name=incident_id]')) document.querySelector('[data-new-incident]')?.setAttribute('open', '');
  if (step) { step.click(); document.getElementById('order-state').scrollIntoView({ block: 'center' }); }
})();
