(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  let available=false;
  async function api(path,data) {
    const response=await fetch('/api/interes/'+path,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{});
    if(!response.headers.get('Content-Type')?.startsWith('application/json'))throw new Error('Abre la demo local para probar este formulario.');
    const result=await response.json();
    if(!response.ok)throw Object.assign(new Error(result.mensaje||'No pudimos guardar tu consulta. Vuelve a intentar.'),{status:response.status});
    return result;
  }
  const club={form:$('club-form'),signup:$('club-signup'),success:$('club-welcome'),feedback:$('club-feedback'),link:$('club-open-runtime'),storage:'aurum.interes.club.v1'};
  const event={form:$('event-form'),signup:$('event-signup'),success:$('event-success'),feedback:$('waitlist-feedback'),link:$('event-open-runtime'),storage:'aurum.interes.evento.v1'};
  const states=[club,event];
  for(const state of states) {
    try{state.key=localStorage.getItem(state.storage);}catch{}
    state.form.addEventListener('submit',async e=>{
      e.preventDefault();
      const button=state.form.querySelector('[type="submit"]');
      if(button.disabled||!available)return;
      button.disabled=true;state.feedback.textContent=state===club?'Solicitando tu acceso…':'Guardando tu interés…';
      try{
        if(!state.key){state.key=crypto.randomUUID();try{localStorage.setItem(state.storage,state.key);}catch{}}
        const f=state.form.elements;
        const payload={clave:state.key,tipo:state===club?'club':f.tipo.value,nombre:f.nombre.value,email:f.email.value,sitio_web:f.sitio_web?.value||''};
        if(payload.tipo==='consulta')Object.assign(payload,{evento:f.evento.value,fecha:f.fecha.value,ciudad:f.ciudad.value,invitados:f.invitados.value===''?null:Number(f.invitados.value),nota:f.nota.value});
        success(state,await api('registrar',payload));
      }catch(failure){state.feedback.textContent=failure.message||'No pudimos guardar tu consulta. Vuelve a intentar.';}
      finally{button.disabled=!available;}
    });
  }
  function success(state,result) {
    state.signup.hidden=true;state.success.hidden=false;state.feedback.textContent='';
    if(state===event){
      const waiting=result.tipo==='espera';
      $('event-success-title').textContent=waiting?'Ya estás en la lista.':'Consulta guardada.';
      $('event-success-copy').textContent=waiting?'Tu interés en conocer la apertura quedó guardado en esta demo.':'Podrás verla en el panel interno de esta demo.';
      $('event-reference').textContent=result.referencia;
    }
    if(state===club)showMember(result);
    if(state.success.closest('dialog').open){state.success.tabIndex=-1;state.success.focus({preventScroll:true});}
  }
  function showMember(result) {
    const t=value=>window.AurumI18n?.t(value)||value;
    const member=result.miembro, passes=result.pase||{};
    $('club-member-number').hidden=!member;
    if(member)$('club-member-value').textContent=member.numero;
    let any=false;
    for(const button of document.querySelectorAll('#club-welcome .wallet-add')){
      const url=passes[button.dataset.wallet];
      if(url){button.dataset.url=url;any=true;}else delete button.dataset.url;
    }
    // Sin pase disponible (miembro ya registrado o Wallet sin configurar): no se ofrecen botones que no hacen nada.
    const live=window.AURUM_LIVE===true;
    $('club-wallet-group').hidden=live&&!any;
    $('club-wallet-later').hidden=!(live&&!any);
    if(!member)$('club-wallet-later').textContent=t('Si ya habías solicitado tu acceso, tu pase sigue en tu Wallet.');
  }
  function setPurpose(value) {
    if(value)$('event-purpose').value=value;
    const waiting=$('event-purpose').value==='espera';
    $('event-details').hidden=waiting;$('event-details').disabled=waiting;
    $('event-submit').textContent=waiting?'Guardar mi interés ↗':'Guardar consulta de prueba ↗';
  }
  $('event-purpose').addEventListener('change',()=>setPurpose());
  $('eventlink').addEventListener('click',()=>setPurpose('consulta'));
  $('event-waitlist-open').addEventListener('click',()=>{setPurpose('espera');$('waitlist-dialog').showModal();});
  $('event-another').addEventListener('click',()=>{
    event.key=null;try{localStorage.removeItem(event.storage);}catch{}
    event.form.reset();setPurpose();event.success.hidden=true;event.signup.hidden=false;
    $('event-purpose').focus();
  });
  $('event-done').addEventListener('click',()=>$('waitlist-dialog').close());
  $('club-open').addEventListener('click',()=>$('club-dialog').showModal());
  for(const id of ['club-close','club-welcome-done'])$(id).addEventListener('click',()=>$('club-dialog').close());
  $('club-dialog').addEventListener('close',()=>$('club-open').focus({preventScroll:true}));
  setPurpose();
  (async()=>{
    try{available=(await api('disponible')).simulado===true;}catch{}
    for(const state of states){
      state.form.querySelector('[type="submit"]').disabled=!available;state.link.hidden=available;
      if(!available)state.feedback.textContent='Abre la demo local para probar este formulario.';
      else if(state.key)try{success(state,await api('estado',{clave:state.key}));}catch{}
    }
  })();
})();
