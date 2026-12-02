// Botones de Wallet con el texto de lanzamiento. En la demo no generan pases: explican qué harán.
(() => {
  'use strict';
  const message = {
    apple: 'Demo: al lanzamiento, este botón añade tu pase a Apple Wallet.',
    google: 'Demo: al lanzamiento, este botón añade tu pase a Google Wallet.'
  };
  document.addEventListener('click', event => {
    const button = event.target.closest('.wallet-add');
    if (!button) return;
    const note = button.closest('.wallet-buttons')?.nextElementSibling;
    if (note?.classList.contains('wallet-demo-note')) note.textContent = message[button.dataset.wallet];
  });
})();
