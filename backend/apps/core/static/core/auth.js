/* Entrada al panel: ver la contraseña y dejar solo números en el código. */
(() => {
  'use strict';
  for (const button of document.querySelectorAll('.ver')) {
    const input = document.getElementById(button.getAttribute('aria-controls'));
    if (!input) continue;
    button.hidden = false;
    button.addEventListener('click', () => {
      const show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      button.textContent = show ? button.dataset.hide : button.dataset.show;
      button.setAttribute('aria-pressed', String(show));
    });
    // Browsers and password managers must always submit a password field.
    input.form?.addEventListener('submit', () => { input.type = 'password'; });
  }
  const code = document.querySelector('.codigo input');
  code?.addEventListener('input', () => { code.value = code.value.replace(/\D/g, '').slice(0, 6); });
})();
