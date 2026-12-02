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
    new MutationObserver(update).observe($('bag-list'), {childList:true});
    new MutationObserver(update).observe($('detailname'), {childList:true});
    addEventListener('aurum:selection-updated', update);
    addEventListener('storage', update);
    update();
  }
  start().catch(()=>{}); // El sitio estático conserva su vista previa cuando no hay servidor.
})();
