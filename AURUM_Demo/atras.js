// El botón «atrás» del teléfono cierra el panel o la ventana abierta en lugar de salir de la página.
(() => {
  'use strict';
  let pushed = false;
  const isOpen = () => Boolean(document.querySelector('dialog[open]')) || document.body.classList.contains('lock');
  function sync() {
    const open = isOpen();
    if (open && !pushed) {
      history.pushState({santevaniPanel: true}, '');
      pushed = true;
    } else if (!open && pushed) {
      // Se cerró con su propio botón: se retira la entrada que agregamos al historial.
      pushed = false;
      if (history.state?.santevaniPanel) history.back();
    }
  }
  addEventListener('popstate', () => {
    if (!pushed) return;
    pushed = false;
    const dialog = document.querySelector('dialog[open]');
    if (dialog) { dialog.close(); return; }
    // Los paneles (bebida, selección, menú) ya se cierran con Escape.
    document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
  });
  function watch() {
    const observer = new MutationObserver(sync);
    observer.observe(document.body, {attributes: true, attributeFilter: ['class']});
    for (const dialog of document.querySelectorAll('dialog')) observer.observe(dialog, {attributes: true, attributeFilter: ['open']});
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', watch); else watch();
})();
