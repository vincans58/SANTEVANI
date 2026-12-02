// Botones de Wallet: con un pase real (data-url) lo abren; en la demo, sin pase, explican qué harán.
(() => {
  'use strict';
  const message = {
    apple: 'Demo: al lanzamiento, este botón añade tu pase a Apple Wallet.',
    google: 'Demo: al lanzamiento, este botón añade tu pase a Google Wallet.'
  };
  document.addEventListener('click', event => {
    const button = event.target.closest('.wallet-add');
    if (!button) return;
    if (button.dataset.url) { window.location.href = button.dataset.url; return; }
    const note = button.closest('.wallet-buttons')?.nextElementSibling;
    if (note?.classList.contains('wallet-demo-note')) note.textContent = message[button.dataset.wallet];
  });
})();
