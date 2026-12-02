(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const currency = new Intl.NumberFormat('es-US', {style:'currency',currency:'USD'});
  document.body.classList.add('customer-not-live');
  const invitation=document.createElement('a');
  invitation.className='customer-first-access club-join';invitation.href='#club';invitation.textContent='Descubrir Santevani CLUB ↗';
  document.querySelector('.aof-bottom').prepend(invitation);
  invitation.addEventListener('click',()=>$('closebag').click());
  async function start() {
    const mode = await fetch('/api/modo').then(r=>r.ok?r.json():{});
    if (!mode.recorrido) return;
    document.body.classList.remove('customer-not-live');invitation.remove();
    const catalog = await fetch('/api/experiencia/catalogo').then(r=>r.json());
    document.body.classList.add('customer-enabled');
    document.body.dataset.customerExperience = 'true';
    document.querySelector('.aurum-preview-availability').textContent = 'Prueba el recorrido · Importes ficticios, sin cobros';
    document.querySelector('.aps-disclaimer').textContent = 'PEDIDO DE PRUEBA · SIN COBROS';
    document.querySelector('.aof-notice').textContent = 'Revisa las cantidades antes de continuar. Esta prueba no realiza cobros.';
    document.querySelector('.aof-under').textContent = 'DEMO LOCAL · IMPORTES FICTICIOS';
    document.querySelector('.aof-kicker span:last-child').textContent = 'TU PEDIDO';
    document.querySelector('.footer-meta span:last-child').textContent = 'Experiencia local de prueba · Sin cobros.';
    const amount = document.createElement('div');
    amount.className = 'customer-bag-amount';
    amount.innerHTML = '<span>Total de prueba</span><strong></strong>';
    $('bag-total-row').after(amount);
    const price = document.createElement('p');
    price.className = 'customer-detail-price';
    document.querySelector('.aps-identity').append(price);
    const actions = document.createElement('div');
    actions.className = 'customer-cart-actions';
    const next = document.createElement('a');
    next.className = 'customer-primary';
    next.href = '/experiencia.html';
    next.textContent = 'Revisar mi pedido ↗';
    next.id = 'customer-review';
    actions.append(next);
    document.querySelector('.aof-bottom').prepend(actions);
    const current = document.createElement('a');
    current.className = 'customer-current-order';
    current.textContent = 'Ver mi pedido';
    current.href = '/experiencia.html';
    document.querySelector('.aurum-nav-actions').prepend(current);
    const mobileOrder=current.cloneNode(true);
    mobileOrder.className='customer-mobile-order';
    document.querySelector('#mobile-nav .links').append(mobileOrder);
    mobileOrder.addEventListener('click',()=>{
      $('mobile-nav').classList.remove('on');$('mobile-nav').inert=true;document.body.classList.remove('lock');
    });
    function update() {
      const rows = [...$('bag-list').querySelectorAll('.aof-item')];
      let total = 0;
      for (const row of rows) {
        const item = catalog[row.dataset.drink];
        if (!item) continue;
        const qty = Number(row.querySelector('output').textContent);
        total += item.precio * qty;
        row.querySelector('.aof-recipe').textContent = currency.format(item.precio * qty/100) + ' · RECETA ORIGINAL';
      }
      amount.querySelector('strong').textContent = currency.format(total/100);
      amount.hidden = actions.hidden = !rows.length;
      // La ficha muestra la combinación elegida (versión y tamaño): cada una tiene su precio.
      const id = window.AurumColeccion?.current?.();
      price.textContent = id && catalog[id] ? currency.format(catalog[id].precio/100) + ' USD · importe de prueba' : '';
      if(id && catalog[id]){
        $('detail-size').textContent=catalog[id].tamano||'Por definir';
        $('detail-ingredients').textContent=catalog[id].ingredientes||'Receta por confirmar';
        $('detail-allergens').textContent=catalog[id].alergenos ? catalog[id].alergenos + (catalog[id].alergenos_verificados ? '' : ' · en verificación') : 'Información por confirmar';
      }
      let last;
      try { last = localStorage.getItem('aurum.customer.last.v1'); } catch {}
      current.hidden = !last;
      mobileOrder.hidden=!last;
      if (last) current.href = mobileOrder.href = '/experiencia.html#pedido=' + encodeURIComponent(last);
    }
    // Cliente que vuelve en este dispositivo: saludo por su nombre y su último ritual a un toque.
    const Cliente = window.AurumCliente, banner = $('returning-ritual');
    function returning() {
      const ritual = Cliente?.ritual();
      let cartEmpty = true;
      try { cartEmpty = !Object.keys(JSON.parse(localStorage.getItem('aurum.customer.cart.v1') || '{}')).length; } catch {}
      banner.hidden = !(ritual && cartEmpty);
      if (banner.hidden) return;
      const name = document.createElement('span'); name.dataset.noTranslate = ''; name.textContent = Cliente.firstName(ritual.nombre);
      $('returning-greeting').replaceChildren(document.createTextNode('Hola de nuevo,'), document.createTextNode(' '), name, document.createTextNode('.'));
      // Su siguiente ritual lleva número, como las bebidas de la colección.
      let count = $('returning-count');
      if (!count) { count = document.createElement('p'); count.className = 'returning-count'; count.id = 'returning-count'; $('returning-greeting').before(count); }
      const next = (Cliente.rituals?.() || 0) + 1;
      count.textContent = `${t('Ritual nº')} ${String(next).padStart(2, '0')}`;
      // El pase de ejemplo del Club toma el nombre y el último ritual de quien vuelve.
      const passName = document.querySelector('.club-pass-name'), passFirst = document.querySelector('.club-pass-first');
      if (passName) passName.textContent = ritual.nombre;
      if (passFirst) passFirst.textContent = Cliente.firstName(ritual.nombre);
      const passRitual = document.querySelector('.club-pass-ritual');
      if (passRitual) passRitual.textContent = ritual.items.map(i => catalog[i.id]?.nombre || i.nombre).join(' · ');
      $('returning-items').textContent = ritual.items.map(i => `${i.cantidad} × ${catalog[i.id]?.nombre || i.nombre}`).join(' · ');
    }
    // Segundo momento de la opinión: si no respondió al recoger, se pregunta una sola vez en su siguiente visita.
    const LAST = 'aurum.customer.last.v1', SKIP = 'aurum.customer.feedback.skip.v1';
    async function askFeedback() {
      const box = $('returning-feedback'); box.hidden = true;
      let key = null, skipped = null;
      try { key = localStorage.getItem(LAST); skipped = localStorage.getItem(SKIP); } catch {}
      if (!key || skipped === key || banner.hidden) return;
      try {
        const response = await fetch('/api/experiencia/estado', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({clave: key})});
        if (!response.ok) return;
        const order = (await response.json()).pedido;
        if (order.delivered_at == null || order.feedback_value) return;
        const title = $('returning-feedback-title');
        if (order.items?.length === 1) {
          const drink = document.createElement('span'); drink.dataset.noTranslate = ''; drink.textContent = order.items[0].nombre;
          title.replaceChildren(document.createTextNode('¿Cómo estuvo tu'), document.createTextNode(' '), drink, document.createTextNode('?'));
        } else title.textContent = '¿Cómo estuvo tu ritual?';
        box.dataset.key = key; box.hidden = false;
      } catch {}
    }
    for (const button of document.querySelectorAll('#returning-feedback button')) {
      button.addEventListener('click', async () => {
        const box = $('returning-feedback'), key = box.dataset.key;
        try { localStorage.setItem(SKIP, key); } catch {}
        box.hidden = true;
        if (!button.dataset.valor) return;
        try {
          await fetch('/api/experiencia/opinion', {method: 'POST', headers: {'Content-Type': 'application/json'},
                                                   body: JSON.stringify({clave: key, valor: button.dataset.valor})});
        } catch {}
      });
    }
    $('returning-repeat').addEventListener('click', () => { if (Cliente.repeat()) location.href = '/experiencia.html'; });
    $('returning-forget').addEventListener('click', () => { Cliente.forget(); returning(); update(); });
    addEventListener('aurum:selection-updated', returning);
    addEventListener('aurum:sku-changed', update);
    returning();
    askFeedback();
    dock();
    new MutationObserver(update).observe($('bag-list'), {childList:true});
    new MutationObserver(update).observe($('detailname'), {childList:true});
    addEventListener('aurum:selection-updated', update);
    addEventListener('storage', update);
    update();
  }
  const t = value => window.AurumI18n?.t(value) || value;
  // Barra inferior: tus bebidas o el pedido en curso, siempre a un toque.
  let dockOrder = null, dockTimer = null;
  function dock() {
    let bar = $('v11-dock');
    if (!bar) {
      bar = document.createElement('div'); bar.id = 'v11-dock'; bar.dataset.show = 'false';
      bar.innerHTML = '<button type="button" class="v11-dock-item" data-kind="bag" hidden><span class="v11-dock-main"><b></b><small></small></span><span class="v11-dock-go"></span></button>'
        + '<a class="v11-dock-item" data-kind="order" hidden><span class="v11-dock-main"><b></b><small></small></span><span class="v11-dock-go"></span></a>';
      document.body.append(bar);
      bar.querySelector('[data-kind="bag"]').addEventListener('click', () => $('openbag')?.click());
      addEventListener('storage', paintDock); addEventListener('aurum:selection-updated', paintDock); addEventListener('aurum:language', paintDock);
      new MutationObserver(paintDock).observe($('bag-list'), {childList: true, subtree: true, characterData: true});
      document.addEventListener('visibilitychange', () => { if (!document.hidden) loadOrder(); });
    }
    loadOrder();
  }
  async function loadOrder() {
    clearTimeout(dockTimer);
    let key = null;
    try { key = localStorage.getItem('aurum.customer.last.v1'); } catch {}
    dockOrder = null;
    if (key) {
      try {
        const response = await fetch('/api/experiencia/estado', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({clave: key})});
        if (response.ok) {
          const order = (await response.json()).pedido;
          const finished = order.delivered_at != null || order.cancelled_at || order.refund_blocks_pickup || order.vencido
            || ['expirado', 'reembolsado'].includes(order.payment_state);
          if (!finished) dockOrder = {...order, clave: key};
        }
      } catch {}
    }
    paintDock();
    if (dockOrder && !document.hidden) dockTimer = setTimeout(loadOrder, 15000);
  }
  function paintDock() {
    const bar = $('v11-dock'); if (!bar) return;
    const bag = bar.querySelector('[data-kind="bag"]'), order = bar.querySelector('[data-kind="order"]');
    let cart = {};
    try { cart = JSON.parse(localStorage.getItem('aurum.customer.cart.v1') || '{}') || {}; } catch {}
    const drinks = Object.values(cart).reduce((sum, qty) => sum + (Number(qty) || 0), 0);
    bag.hidden = !drinks;
    if (drinks) {
      bag.querySelector('b').textContent = t('Tus bebidas');
      bag.querySelector('small').textContent = drinks === 1 ? t('1 bebida elegida') : `${drinks} ${t('bebidas elegidas')}`;
      bag.querySelector('.v11-dock-go').textContent = t('Revisar');
    }
    order.hidden = !dockOrder;
    if (dockOrder) {
      const state = dockOrder.payment_state === 'pendiente' ? 'Confirmando tu pago' : dockOrder.estado;
      order.dataset.state = dockOrder.estado;
      order.href = '/experiencia.html#pedido=' + encodeURIComponent(dockOrder.clave);
      order.querySelector('b').textContent = `${t('Tu pedido')} ${dockOrder.referencia || ''}`.trim();
      order.querySelector('small').textContent = t(state);
      order.querySelector('.v11-dock-go').textContent = t(dockOrder.estado === 'Listo' ? 'Ver mi código' : 'Ver');
    }
    const show = !bag.hidden || !order.hidden;
    bar.dataset.show = String(show);
    document.body.classList.toggle('v11-dock-on', show);
  }
  start().catch(()=>{}); // El sitio estático conserva su vista previa cuando no hay servidor.
})();
